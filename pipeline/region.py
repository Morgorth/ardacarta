"""Build a high-resolution region for the 3D client, for one or more dates.

    python -m pipeline.region erebor

Reads data/regions/<id>.json and writes build/regions/<id>/:
  index.json                 the dates available, default date
  <date>/meta.json           sizes, height range, places, water, structures (local metres)
  <date>/height.u16          little-endian uint16 heights, (h - hmin)/(hmax - hmin)*65535, rows north→south
  <date>/normal.png          terrain normals (x east, y up, z south), 0..255
  <date>/masks.png           R forest, G farmland, B snow, A wetness
  <date>/masks2.png          R built-up, G burnt (blasted), B barren, A dry (desert)
  <date>/biome.png           biome index (data/reference/biomes.json); 255 = built-up, no vegetation
  <date>/context-*.{u16,png} the lower-resolution land around the region, out to the horizon
  <date>/preview.png         quick shaded preview

Local frame: x east, y up, z south, origin at the region centre (metres).
The eroded terrain is cached per terrain epoch: dates in the same epoch share it.
"""
from __future__ import annotations

import hashlib
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage
from shapely.geometry import LineString, Point, Polygon

from .arda import climate, erosion, render, streampower, terrain
from .arda.climate import BIOME_INDEX
from .arda.grid import HALF, Grid, domain_grid, geom_to_px, lonlat_to_xy, tile_span_m
from .arda.raster import polygon_mask
from .arda.sources import at, load_layer, of_kind
from .arda.timeline import exists_at, terrain_epoch_at
from .build import BUILD, build_snapshot, slug

ROOT = Path(__file__).resolve().parents[1]
MI = 1609.344
BUILT = 255


# ------------------------------------------------------------------ grids
def region_grid(spec: dict) -> Grid:
    anchor = next(f for f in load_layer("places") if f["properties"]["id"] == spec["anchor"])
    ax, ay = lonlat_to_xy(*anchor["geometry"]["coordinates"][:2])
    cx = float(ax) + spec["offset_miles"][0] * MI
    cy = float(ay) + spec["offset_miles"][1] * MI
    w_m, h_m = spec["size_miles"][0] * MI, spec["size_miles"][1] * MI
    res = tile_span_m(spec["zoom"]) / 256
    x0 = math.floor((cx - w_m / 2 + HALF) / res) * res - HALF
    y1 = HALF - math.floor((HALF - (cy + h_m / 2)) / res) * res
    return Grid(spec["zoom"], 256, x0, y1, int(round(w_m / res)), int(round(h_m / res)))


def context_grid(spec: dict, grid: Grid) -> Grid:
    c = spec.get("context", {"zoom": 9, "size_km": 400})
    res = tile_span_m(c["zoom"]) / 256
    cx, cy = grid.x0 + grid.width * grid.res / 2, grid.y1 - grid.height * grid.res / 2
    half = c["size_km"] * 500.0
    x0 = math.floor((cx - half + HALF) / res) * res - HALF
    y1 = HALF - math.floor((HALF - (cy + half)) / res) * res
    n = int(round(2 * half / res))
    return Grid(c["zoom"], 256, x0, y1, n, n)


def _sample_from(src: np.ndarray, src_grid: Grid, grid: Grid) -> np.ndarray:
    xs, ys = grid.px_centres_xy()
    cols = (xs - src_grid.x0) / src_grid.res - 0.5
    rows = (src_grid.y1 - ys) / src_grid.res - 0.5
    R, C = np.meshgrid(rows, cols, indexing="ij")
    return ndimage.map_coordinates(src, [R, C], order=1, mode="nearest").astype(np.float32)


def _local(grid: Grid, lon, lat):
    """lon/lat -> local metres (x east, z south) about the region centre."""
    x, y = lonlat_to_xy(lon, lat)
    cx = grid.x0 + grid.width * grid.res / 2
    cy = grid.y1 - grid.height * grid.res / 2
    return float(x - cx), float(cy - y)


# ---------------------------------------------------------- terrain cache
def _terrain_key(spec, grid, epoch_id, kind) -> str:
    h = hashlib.sha1()
    for layer in ("land", "relief"):
        for p in sorted((ROOT / "data" / "sources" / layer).glob("*.geojson")):
            h.update(p.read_bytes())
    # Rivers as the terrain sees them (natural courses, pinned by nearby places): a place added
    # far from any river leaves the terrain as it was.
    from .arda.sources import load_layer
    h.update(json.dumps([f["geometry"] for f in load_layer("hydro")], sort_keys=True).encode())
    for p in ("pipeline/arda/terrain.py", "pipeline/arda/erosion.py", "pipeline/arda/noise.py",
              "pipeline/arda/courses.py") + (("pipeline/arda/streampower.py",) if spec.get("carve") else ()):
        h.update((ROOT / p).read_bytes())
    h.update(json.dumps([grid.x0, grid.y1, grid.width, grid.height, grid.zoom, spec.get("erosion"), kind, epoch_id] + ([spec["carve"]] if spec.get("carve") else [])
                        + ([spec["plains"]] if spec.get("plains", 1.0) != 1.0 else [])).encode())
    return h.hexdigest()[:12]


def _cached_terrain(spec, grid, when, seed, out_root, kind):
    epoch = terrain_epoch_at(when)["id"]
    path = out_root / f"terrain-{kind}-{epoch}-{_terrain_key(spec, grid, epoch, kind)}.npz"
    if path.exists():
        d = np.load(path)
        return d["elev"], d["land"], d["water"], d["river"], True
    tr = terrain.build(grid, when, seed, plains=spec.get("plains", 1.0))
    elev = tr.elevation
    if kind != "context" and spec.get("erosion"):
        lake = tr.water & tr.land & ~tr.river
        er = spec.get("erosion", {})
        if spec.get("carve"):
            # Ranges carved by their drainage first (spurs, gullies, valleys); droplets then
            # weather the result.
            elev = streampower.carve_ranges(elev, grid.res, tr.land, lake | tr.river, spec["carve"], seed=seed)
        elev = erosion.hydraulic(elev, grid.res, mask=tr.land & ~lake, seed=seed,
                                 droplets_per_px=er.get("droplets_per_px", 0.6), strength=er.get("strength", 0.012),
                                 batch=er.get("batch", 250_000))
        elev = ndimage.gaussian_filter(elev, 0.6)
        elev[lake] = tr.elevation[lake]
        elev[tr.river] = np.minimum(elev[tr.river], tr.elevation[tr.river])
        elev = erosion.hold_lakes(elev, lake, tr.river, tr.land)
    for old in out_root.glob(f"terrain-{kind}-{epoch}-*.npz"):
        old.unlink()
    np.savez_compressed(path, elev=elev, land=tr.land, water=tr.water, river=tr.river)
    return elev, tr.land, tr.water, tr.river, False


# ------------------------------------------------------------------ layers
def _export_layers(prefix, out, grid, when, elev, land, water, cgrid, ctx_dir, seed, structures_px=None, relief=True):
    """`relief`: also write the heights and normals (prefix + height.u16, normal.png); the atlas's land masks
    (prefix "m7-") need neither."""
    temp = climate.temperature(grid, elev, land)
    precip = _sample_from(np.load(ctx_dir / "precipitation.npy"), cgrid, grid)
    slope = climate.slope_degrees(elev, grid.res)
    biome = climate.derive_biome(temp, precip, elev, land, water, slope)
    biome = climate.apply_cover_overrides(grid, when, biome, land, seed=seed,
                                          edge_km=1.2 if prefix == "" else 14.0)
    built = structures_px if structures_px is not None else np.zeros(biome.shape, bool)
    biome_out = biome.copy()
    biome_out[built] = BUILT

    hmin, hmax = float(elev.min()), float(elev.max())
    if relief:
        q = np.round((elev - hmin) / max(hmax - hmin, 1e-6) * 65535).astype("<u2")
        q.tofile(out / f"{prefix}height.u16")
        gz, gx = np.gradient(elev.astype(np.float32), grid.res)
        n = np.stack([-gx, np.ones_like(gx), -gz], axis=-1)
        n /= np.linalg.norm(n, axis=-1, keepdims=True)
        Image.fromarray(np.round((n * 0.5 + 0.5) * 255).astype(np.uint8)).save(out / f"{prefix}normal.png", optimize=True)

    def m(ids):
        a = np.zeros(biome.shape, np.float32)
        for b, v in ids.items():
            a[biome == BIOME_INDEX[b]] = v
        return a
    forest = ndimage.gaussian_filter(m({"conifer-forest": 1, "broadleaf-forest": 1, "ancient-forest": 1,
                                        "taiga": .9, "woodland": .55}), 1.5)
    farm = ndimage.gaussian_filter(m({"farmland": 1}), 1.5)
    snow = np.clip((-temp - 1.0) / 4.0, 0, 1) * np.clip((elev - 900) / 300, 0, 1)
    near_water = ndimage.distance_transform_edt(~water) * grid.res
    wet = np.clip(np.clip(1 - near_water / 250.0, 0, 1) * land + m({"wetland": 1}), 0, 1)
    forest[built] = 0
    farm[built] = 0
    masks = np.stack([forest, farm, snow, wet], axis=-1)
    Image.fromarray(np.round(masks * 255).astype(np.uint8), "RGBA").save(out / f"{prefix}masks.png", optimize=True)
    burnt = ndimage.gaussian_filter(m({"blasted": 1}), 2.0)
    barren = ndimage.gaussian_filter(m({"barren": 1, "heath": .6}), 2.0)
    builtm = ndimage.gaussian_filter(built.astype(np.float32), 1.0)
    dry = ndimage.gaussian_filter(m({"desert": 1, "semi-desert": .75, "mediterranean": .3}), 2.0)
    masks2 = np.stack([builtm, burnt, barren, dry], axis=-1)
    Image.fromarray(np.round(np.clip(masks2, 0, 1) * 255).astype(np.uint8), "RGBA").save(out / f"{prefix}masks2.png", optimize=True)
    Image.fromarray(biome_out).save(out / f"{prefix}biome.png", optimize=True)
    if prefix == "":
        # Opaque RGB copy for CPU-side vegetation scattering in the client (browsers
        # destroy colour where alpha is 0, so the RGBA masks can't be read back).
        veg = np.stack([biome_out, np.round(forest * 255), np.round(wet * 255)], axis=-1).astype(np.uint8)
        Image.fromarray(veg, "RGB").save(out / "veg.png", optimize=True)
    return {"hmin": hmin, "hmax": hmax, "biome": biome, "temp": temp, "slope": slope}


# -------------------------------------------------------------- structures
def _stable_seed(s: str) -> int:
    return int(hashlib.sha1(s.encode()).hexdigest()[:8], 16)


def _rot_facing(dx, dz):
    """Rotation about Y turning a model's front (+Z) toward local direction (dx, dz)."""
    return math.atan2(dx, dz)


def _rot_axis(tx, tz):
    """Rotation about Y turning a model's long axis (+X) along local direction (tx, tz)."""
    return math.atan2(-tz, tx)


def _structures(grid, when, elev, region_px_mask):
    """Instances [{model, x, y, z, rot, scale, id}] for every structure standing at `when`."""
    W_m, H_m = grid.width * grid.res, grid.height * grid.res

    def hgt(x, z):
        c = int(np.clip((x + W_m / 2) / grid.res, 0, grid.width - 1))
        r = int(np.clip((z + H_m / 2) / grid.res, 0, grid.height - 1))
        return float(elev[r, c])

    out, footprints = [], []
    for f in at(load_layer("structures"), when):
        p = f["properties"]
        ruined = exists_at(p.get("ruined"), when) if p.get("ruined") else False
        sfx = "-ruin" if ruined else ""
        if p["kind"] == "building":
            x, z = _local(grid, *f["geometry"]["coordinates"][:2])
            if abs(x) > W_m / 2 or abs(z) > H_m / 2:
                continue
            b = math.radians(p.get("heading_deg", 180))
            model = p["model"]
            if model.startswith(("bridge", "wall")):
                rot = _rot_axis(math.sin(b), -math.cos(b))
                y = min(hgt(x + math.sin(b) * d, z - math.cos(b) * d) for d in (-22, 0, 22)) - 1.0
            else:
                rot = _rot_facing(math.sin(b), -math.cos(b))
                y = hgt(x, z) - (6.0 if model == "front-gate" else 0.5)
            out.append({"model": model + sfx, "x": x, "y": y, "z": z, "rot": rot, "scale": p.get("scale", 1.0),
                        "id": p["id"]})
            footprints.append(Point(x, z).buffer(30 if model != "front-gate" else 60))
        elif p["kind"] == "settlement":
            ring = [_local(grid, *pt[:2]) for pt in f["geometry"]["coordinates"][0]]
            poly = Polygon(ring).buffer(0)
            footprints.append(poly.buffer(15))
            out += _layout_settlement(p, poly, ruined, hgt)
    return out, footprints


def _layout_settlement(p, poly: Polygon, ruined: bool, hgt):
    rng = np.random.default_rng(_stable_seed(p["id"]))
    L = p.get("layout", {})
    sfx = "-ruin" if ruined else ""
    items = []
    cx, cz = poly.centroid.x, poly.centroid.y
    # Gates face north (toward the Front Gate road) and north-west (toward the bridge).
    gate_dirs = [(0.0, -1.0), (-0.7, -0.7), (0.2, 1.0)]
    ext = poly.exterior
    length = ext.length
    if L.get("wall", True):
        n = max(8, int(length // 20))
        step = length / n
        gate_at = set()
        for gx, gz in gate_dirs:
            far = Point(cx + gx * 5000, cz + gz * 5000)
            hit = ext.project(ext.interpolate(ext.project(far)))
            gate_at.add(int(hit // step) % n)
        tower_every = max(2, int(L.get("tower_every_m", 130) // step))
        for i in range(n):
            d = (i + 0.5) * step
            pt, a, b = ext.interpolate(d), ext.interpolate(d - 1), ext.interpolate(d + 1)
            tx, tz = b.x - a.x, b.y - a.y
            ln = math.hypot(tx, tz) or 1
            model = "wall-gate" if i in gate_at else "wall-segment"
            if ruined and model == "wall-segment" and rng.uniform() < 0.25:
                model = "rubble-" + ("a" if rng.uniform() < 0.5 else "b")
                items.append({"model": model, "x": pt.x, "y": hgt(pt.x, pt.y) - 0.3, "z": pt.y,
                              "rot": float(rng.uniform(0, 6.283)), "scale": 1.0})
                continue
            items.append({"model": model + sfx, "x": pt.x, "y": hgt(pt.x, pt.y) - 0.5, "z": pt.y,
                          "rot": _rot_axis(tx / ln, tz / ln), "scale": step / 20.0 if model == "wall-segment" else 1.0})
            if i % tower_every == 0 and i not in gate_at:
                q = ext.interpolate(i * step)
                items.append({"model": "tower-round" + sfx, "x": q.x, "y": hgt(q.x, q.y) - 0.5, "z": q.y,
                              "rot": float(rng.uniform(0, 6.283)), "scale": 1.0})
    # The hall in the middle, houses along streets to the gates.
    if L.get("hall", True):
        items.append({"model": "dale-hall" + sfx, "x": cx, "y": hgt(cx, cz) - 0.5, "z": cz,
                      "rot": _rot_facing(0, -1), "scale": 1.0})
    # Streets: radial ones toward the gates (plus two more), and rings around the square.
    inner = poly.buffer(-26)
    reach = 3000
    angles = [math.atan2(gz, gx) for gx, gz in gate_dirs] + [rng.uniform(0, 6.283) for _ in range(2)]
    streets = [LineString([(cx + math.cos(a) * 28, cz + math.sin(a) * 28),
                           (cx + math.cos(a) * reach, cz + math.sin(a) * reach)]).intersection(inner) for a in angles]
    rmax = max(Point(cx, cz).distance(Point(c)) for c in inner.exterior.coords) if not inner.is_empty else 0
    for rad in np.arange(80, rmax, 85):
        ring = Point(cx, cz).buffer(rad + rng.uniform(-10, 10), quad_segs=24).exterior.intersection(inner)
        streets.append(ring)
    lines = []
    for s in streets:
        if s.is_empty:
            continue
        lines += list(s.geoms) if hasattr(s, "geoms") else [s]
    placed = []
    centre = Point(cx, cz)
    for line in lines:
        if line.length < 20:
            continue
        d = rng.uniform(0, 8)
        while d < line.length:
            a, b = line.interpolate(max(d - 1, 0)), line.interpolate(min(d + 1, line.length))
            tx, tz = b.x - a.x, b.y - a.y
            ln = math.hypot(tx, tz) or 1
            tx, tz = tx / ln, tz / ln
            mid = line.interpolate(d)
            for side in (-1, 1):
                off = 11.0 + rng.uniform(-1, 2)
                x, z = mid.x - tz * off * side, mid.y + tx * off * side
                pt = Point(x, z)
                r = pt.distance(centre)
                # Denser at the heart of the town, gardens and gaps toward the walls.
                if not inner.contains(pt) or r < 30 or rng.uniform() < 0.08 + 0.45 * (r / max(rmax, 1)) ** 2:
                    continue
                if any(abs(px - x) < 12 and abs(pz - z) < 12 for px, pz in placed[-400:]):
                    continue
                placed.append((x, z))
                rot = _rot_facing(tz * side, -tx * side)      # front door onto the street
                if ruined and rng.uniform() < 0.28:
                    items.append({"model": "rubble-" + "ab"[int(rng.integers(0, 2))], "x": x, "y": hgt(x, z) - 0.3,
                                  "z": z, "rot": float(rng.uniform(0, 6.283)), "scale": float(rng.uniform(0.8, 1.3))})
                    continue
                model = "dale-house-" + "abc"[int(rng.choice(3, p=[0.42, 0.38, 0.2]))]
                items.append({"model": model + sfx, "x": x, "y": hgt(x, z) - 0.5, "z": z, "rot": rot,
                              "scale": float(rng.uniform(0.92, 1.08))})
            d += rng.uniform(15, 22)
    for it in items:
        it["id"] = p["id"]
    return items


# ------------------------------------------------------------- places/water
def _places(grid, when):
    out = []
    W_m, H_m = grid.width * grid.res, grid.height * grid.res
    for f in at(load_layer("places"), when):
        if f["geometry"]["type"] != "Point":
            continue
        x, z = _local(grid, *f["geometry"]["coordinates"][:2])
        if abs(x) > W_m / 2 or abs(z) > H_m / 2:
            continue
        p = f["properties"]
        names = p.get("names", [])
        cur = [n for n in names if exists_at(n.get("valid"), when)] or names
        out.append({"id": p["id"], "label": cur[0]["name"], "type": p["type"], "x": x, "z": z,
                    "names": [n["name"] for n in names], "links": p.get("links", {}),
                    "valid": p.get("valid"), "sources": p.get("sources", []),
                    "confidence": p.get("confidence", {})})
    return out


def _water(grid, when, elev):
    hyd = at(load_layer("hydro"), when)
    lakes, rivers = [], []
    W_m, H_m = grid.width * grid.res, grid.height * grid.res
    for f in of_kind(hyd, "lake"):
        g = geom_to_px(f["geometry"], grid)
        ring = [_local(grid, *pt[:2]) for pt in f["geometry"]["coordinates"][0]]
        if not any(abs(x) < W_m / 2 and abs(z) < H_m / 2 for x, z in ring):
            continue
        cols = np.clip([int(p[0]) for p in g["coordinates"][0]], 0, grid.width - 1)
        rows = np.clip([int(p[1]) for p in g["coordinates"][0]], 0, grid.height - 1)
        surface = f["properties"].get("surface_m")
        lakes.append({"id": f["properties"]["id"], "name": f["properties"].get("name"), "ring": ring,
                      "surface": float(surface) if surface is not None else float(np.median(elev[rows, cols]))})
    for f in of_kind(hyd, "river"):
        pts = [_local(grid, *pt[:2]) for pt in f["geometry"]["coordinates"]]
        rivers.append({"id": f["properties"]["id"], "name": f["properties"].get("name"), "points": pts,
                       "width_m": f["properties"].get("width_m", 45)})
    return {"lakes": lakes, "rivers": rivers}


# --------------------------------------------------------------------- main
def build_region(rid: str, seed: int = 1, only: str | None = None) -> None:
    spec = json.loads((ROOT / "data" / "regions" / f"{rid}.json").read_text(encoding="utf-8"))
    dates = spec.get("dates") or [spec["when"]]
    root = BUILD / "regions" / rid
    root.mkdir(parents=True, exist_ok=True)
    grid = region_grid(spec)
    cg = context_grid(spec, grid)
    for when in dates if only is None else [only]:
        t0 = time.time()
        out = root / slug(when)
        out.mkdir(parents=True, exist_ok=True)
        print(f"[{rid} @ {when}] {grid.width}x{grid.height} px @ {grid.res:.1f} m")
        ctx_dir = BUILD / slug(when)
        if not (ctx_dir / "precipitation.npy").exists():
            build_snapshot(when, None, tiles=False, seed=seed)
        cgrid = domain_grid(json.loads((ctx_dir / "manifest.json").read_text(encoding="utf-8"))["maxzoom"])

        elev, land, water, river, hit = _cached_terrain(spec, grid, when, seed, root, "region")
        print(f"  terrain   {time.time() - t0:6.1f}s  {'(cached)' if hit else '(built, eroded)'}")

        structures, footprints = _structures(grid, when, elev, None)
        built = np.zeros(elev.shape, bool)
        if footprints:
            W_m, H_m = grid.width * grid.res, grid.height * grid.res
            px = [{"type": "Polygon", "coordinates": [[[(x + W_m / 2) / grid.res, (z + H_m / 2) / grid.res]
                                                       for x, z in fp.exterior.coords]]} for fp in footprints]
            built = polygon_mask(px, elev.shape)
        lay = _export_layers("", out, grid, when, elev, land, water, cgrid, ctx_dir, seed, built)

        celev, cland, cwater, _, chit = _cached_terrain(spec, cg, when, seed, root, "context")
        clay = _export_layers("context-", out, cg, when, celev, cland, cwater, cgrid, ctx_dir, seed)
        ccx, ccy = cg.x0 + cg.width * cg.res / 2, cg.y1 - cg.height * cg.res / 2
        rcx, rcy = grid.x0 + grid.width * grid.res / 2, grid.y1 - grid.height * grid.res / 2
        print(f"  layers    {time.time() - t0:6.1f}s  context {'(cached)' if chit else '(built)'}")

        natural = render.natural_color(elev, lay["biome"], lay["slope"], lay["temp"], water, land, grid.res, grid)
        render.save_preview(natural, out / "preview.png", 1600)

        meta = {
            "id": rid, "label": spec["label"], "when": when, "era": spec.get("eras", {}).get(when, ""),
            "width": grid.width, "height": grid.height, "res_m": grid.res,
            "size_m": [grid.width * grid.res, grid.height * grid.res],
            "hmin": lay["hmin"], "hmax": lay["hmax"],
            "places": _places(grid, when),
            "water": _water(grid, when, elev),
            "structures": structures,
            "biomes": [b["id"] for b in climate.BIOMES],
            "context": {"width": cg.width, "height": cg.height, "res_m": cg.res,
                        "size_m": [cg.width * cg.res, cg.height * cg.res],
                        "offset": [ccx - rcx, rcy - ccy], "hmin": clay["hmin"], "hmax": clay["hmax"]},
            "camera": spec.get("camera", {}),
            "sources": "Ardacarta sources (CC BY-SA 4.0); built by pipeline/region.py",
        }
        (out / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"  done      {time.time() - t0:6.1f}s  {len(structures)} structures, {len(meta['places'])} places")

    index = {"id": rid, "label": spec["label"], "default": spec.get("default", dates[-1]),
             "dates": [{"when": d, "slug": slug(d), "era": spec.get("eras", {}).get(d, "")} for d in dates
                       if (root / slug(d) / "meta.json").exists()]}
    (root / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    build_region(sys.argv[1] if len(sys.argv) > 1 else "erebor", only=sys.argv[2] if len(sys.argv) > 2 else None)
