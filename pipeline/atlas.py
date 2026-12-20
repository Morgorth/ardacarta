"""Build the illustrated atlas (overview map) for the 3D client.

    python -m pipeline.atlas third-age
    python -m pipeline.atlas all          # every atlas in data/atlas/

Reads data/atlas/<id>.json, crops the continental snapshots and writes
build/atlas/<id>/<date>/:
  meta.json     size, height range, places, portals to detailed regions
  height.u16    uint16 heights (land only; sea = 0), rows north→south (tools/earth_world.py; the site leaves it out)
  terrain.u16   uint16 heights of the eroded relief at terrain_zoom (what the 3D client draws)
  paint.png     the atlas palette per land type, softly painted
  sdf.png       R coast (signed, + land), G forest edge (signed, + inside), B river distance, A snow
  trees.bin     float32 [x, z, type, scale] forest tokens (km); type 0 conifer, 1 broadleaf, 2 dark, 3 mallorn
Local frame: kilometres, x east, z south, origin at the centre of the atlas.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

from .arda.climate import BIOME_INDEX, BIOMES
from .arda.grid import Grid, domain_grid, geom_to_px, lonlat_to_xy, xy_to_lonlat
from .arda.raster import line_mask, polygon_mask
from .arda.sources import SOURCES, at, load_layer, of_kind
from .arda.composite import is_all, shown_when
from .arda.timeline import exists_at
from .battles import battles_for
from .realms import realms_for
from .build import BUILD, build_snapshot, slug, snapshot_current

ROOT = Path(__file__).resolve().parents[1]
MI = 1609.344
HOBBITON = (-300_000.0, 1_000_000.0)

# A colourful, warm "campaign map" palette (sRGB). Water is drawn by the shader.
PALETTE = {
    "ocean": "#6fa6b6", "lake": "#6fa6b6", "ice": "#f2f2ec", "tundra": "#cfcbb0", "taiga": "#5a8a5c",
    "conifer-forest": "#55875a", "broadleaf-forest": "#79a44f", "ancient-forest": "#3e6e4c",
    "woodland": "#97b85c", "grassland": "#c2c96f", "heath": "#b39a8c", "farmland": "#dccb7c",
    "wetland": "#93b39a", "mediterranean": "#b5b06a", "semi-desert": "#e3c88e", "desert": "#efd8a0",
    "alpine": "#b2a993", "bare-rock": "#a39886", "barren": "#c9ac80", "blasted": "#7a6358",
}
FORESTS = {"conifer-forest", "broadleaf-forest", "ancient-forest", "woodland", "taiga"}
# Lands the client draws with a look of their own, by the cover features that outline them (meta["outlines"]).
OUTLINES = {"mordor": ["cover/mordor-wastes", "cover/gorgoroth", "cover/lithlad"], "gorgoroth": ["cover/gorgoroth"],
            "nurn": ["cover/fields-of-nurn"]}


def _hex(c):
    c = c.lstrip("#")
    return [int(c[i:i + 2], 16) for i in (0, 2, 4)]


def atlas_window(spec):
    g = domain_grid(spec.get("zoom", 7))
    x0m, y0m, x1m, y1m = spec["bounds_miles"]
    c0, r0 = g.xy_to_px(HOBBITON[0] + x0m * MI, HOBBITON[1] + y1m * MI)
    c1, r1 = g.xy_to_px(HOBBITON[0] + x1m * MI, HOBBITON[1] + y0m * MI)
    r0, r1, c0, c1 = int(r0), int(np.ceil(r1)), int(c0), int(np.ceil(c1))
    return g, (r0, r1, c0, c1), g.window(r0, r1, c0, c1)


# Named lands, woods and hills that have no place of their own: written across the map
# as on the old maps (Brown Lands, Emyn Muil, the Downs...). Sub-parts and near-duplicates skipped.
AREA_SKIP = ("erebor", "ered-luin", "white-mountains", "misty-mountains", "ephel-duath", "ered-lithui",
             "grey-mountains", "weathertop", "orodruin", "caradhras", "gundabad", "ravenhill", "gorgoroth",
             "desolation-heart", "greenwood", "eriador-old-forests", "rohan", "shire", "lothlorien", "mirkwood",
             "fangorn", "old-forest", "dead-marshes", "northern-ice", "forodwaith", "mordor-wastes",
             "barad-dur-spur", "udun-west-spur", "udun-east-spur", "white-mountains-north-arm",
             "fields-of-nurn", "minhiriath-enedwaith")


NAME_FIX = {"Udun": "Udûn", "Amon Din": "Amon Dîn"}            # source names kept ASCII where the terrain cache hashes them


def _named_areas(when, local, wkm, hkm, taken):
    out = []
    # (relief first: where a hill country and a land share a name, the hills keep their outline)
    for layer, kinds in (("relief", {"hills", "ridge", "plateau", "peak"}), ("cover", None)):
        for f in at(load_layer(layer), when):
            p = f["properties"]
            fid, name = p.get("id", ""), p.get("name")
            if not name or (kinds and p.get("kind") not in kinds) or any(k in fid.split("/")[-1] for k in AREA_SKIP):
                continue
            name = name.split(" (")[0].split(",")[0].split(" and the ")[0].strip()
            name = NAME_FIX.get(name, name)
            if name in taken:
                continue
            g = f["geometry"]
            if g["type"] == "Polygon":
                ring = np.array(g["coordinates"][0], float)
                pts = np.array([local(*c[:2]) for c in ring])
                x, z = pts[:, 0], pts[:, 1]
                a = 0.5 * (np.dot(x, np.roll(z, 1)) - np.dot(z, np.roll(x, 1)))
                if abs(a) < 1e-6:
                    continue
                cx = float(np.sum((x + np.roll(x, 1)) * (x * np.roll(z, 1) - np.roll(x, 1) * z)) / (6 * a))
                cz = float(np.sum((z + np.roll(z, 1)) * (x * np.roll(z, 1) - np.roll(x, 1) * z)) / (6 * a))
                size = float(np.sqrt(abs(a)))
            elif g["type"] == "LineString":
                pts = np.array([local(*c[:2]) for c in g["coordinates"]])
                seg = np.hypot(*np.diff(pts, axis=0).T)
                half, i = seg.sum() / 2, 0
                while i < len(seg) - 1 and half > seg[i]:
                    half -= seg[i]
                    i += 1
                t = half / seg[i] if seg[i] else 0
                cx, cz = (pts[i] + (pts[i + 1] - pts[i]) * t).tolist()
                size = float(seg.sum())
            elif g["type"] == "Point":
                cx, cz = local(*g["coordinates"][:2])
                size = 10.0
            else:
                continue
            if abs(cx) > wkm / 2 - 10 or abs(cz) > hkm / 2 - 10:
                continue
            taken.add(name)
            a = {"id": fid, "label": name, "kind": p.get("biome") or p.get("kind"), "x": cx, "z": cz,
                 "size_km": round(size, 1), "sources": p.get("sources", [])}
            # Hill country keeps its outline (or crest line) for the map's hill pieces.
            if layer == "relief" and p.get("kind") == "hills" and g["type"] == "Polygon":
                a["ring"] = [[round(u, 2), round(v, 2)] for u, v in pts.tolist()]
                a["style"] = p.get("style", "rolling")
            elif layer == "relief" and p.get("kind") == "ridge" and p.get("style") in ("hills", "worn") and g["type"] == "LineString":
                a["line"] = [[round(u, 2), round(v, 2)] for u, v in pts.tolist()]
                a["width_km"] = float(p.get("width_km", 15))
                a["style"] = "rolling" if p.get("style") == "hills" else "rugged"
            out.append(a)
    return out


def build_atlas(aid: str, only: str | None = None) -> None:
    spec = json.loads((ROOT / "data" / "atlas" / f"{aid}.json").read_text(encoding="utf-8"))
    root = BUILD / "atlas" / aid
    for when in [only] if only else spec["dates"]:
        t0 = time.time()
        snap = BUILD / slug(when)
        g, (r0, r1, c0, c1), w = atlas_window(spec)
        # (rebuilt when its sources or the pipeline's code changed: build.snapshot_key; about two minutes)
        if not snapshot_current(when):
            build_snapshot(when, None, tiles=False, seed=1)
        out = root / slug(when)
        out.mkdir(parents=True, exist_ok=True)
        elev = np.array(np.load(snap / "elevation.npy", mmap_mode="r")[r0:r1, c0:c1])
        biome = np.array(np.load(snap / "biome.npy", mmap_mode="r")[r0:r1, c0:c1])
        temp = np.array(np.load(snap / "temperature.npy", mmap_mode="r")[r0:r1, c0:c1])
        km = w.res / 1000.0
        H, W = elev.shape
        water = (biome == BIOME_INDEX["ocean"]) | (biome == BIOME_INDEX["lake"])
        land = ~water

        # Height (land only) and normals of the exaggerated relief.
        h = np.where(land, np.maximum(elev, 0), 0).astype(np.float32)
        hmax = float(h.max())
        (np.round(h / max(hmax, 1) * 65535).astype("<u2")).tofile(out / "height.u16")    # (for tools/earth_world.py)
        ex = spec.get("exaggeration", 9)
        # (no normal map: the client works out its own from terrain.u16, normals.js; the 15 MB normal.png it once
        # had was never read)
        (out / "normal.png").unlink(missing_ok=True)

        # Paint: palette per land type, softly blended like watercolour.
        pal = np.array([_hex(PALETTE.get(b["id"], "#c2c96f")) for b in BIOMES], np.float32)
        # High ground reads as rock, not ice: only the far north is an ice sheet.
        biome = np.where((biome == BIOME_INDEX["ice"]) & (h > 600), BIOME_INDEX["alpine"], biome)
        paint = pal[biome]
        # The climate on the open land, not only at the land types' borders: grass duller and greyer toward the cold
        # north (the cold of Morgoth, Appendix A I: north Eriador, Angmar), yellower in the hot dry south.
        open_land = np.isin(biome, [BIOME_INDEX[b] for b in ("grassland", "heath", "woodland", "farmland", "wetland")])[..., None]
        cool = np.clip((10.6 - temp) / 6.0, 0, 1)[..., None] * open_land
        warm = np.clip((temp - 15.0) / 6.0, 0, 1)[..., None] * open_land
        paint = paint * (1 - 0.62 * cool) + np.array(_hex("#a3a888"), np.float32) * 0.62 * cool
        paint = paint * (1 - 0.35 * warm) + np.array(_hex("#cdbf72"), np.float32) * 0.35 * warm
        paint = np.stack([ndimage.gaussian_filter(paint[..., i], 1.3) for i in range(3)], -1)
        Image.fromarray(np.clip(paint, 0, 255).astype(np.uint8)).save(out / "paint.png", optimize=True)

        # Distance fields (km) for crisp ink lines at any zoom.
        def signed(mask):
            return (ndimage.distance_transform_edt(mask) - ndimage.distance_transform_edt(~mask)) * km
        forest = np.isin(biome, [BIOME_INDEX[b] for b in FORESTS])
        forest = ndimage.binary_opening(forest, iterations=1)
        rivers = [geom_to_px(f["geometry"], w) for f in of_kind(at(load_layer("hydro"), when), "river")]
        rmask = line_mask(rivers, (H, W), 1) & land
        rdist = ndimage.distance_transform_edt(~rmask) * km
        snow = np.clip((-temp - 6) / 5, 0, 1) * np.clip((h - 1700) / 500, 0, 1)   # caps on the high peaks only
        sdf = np.stack([np.clip(128 + signed(land) * 4, 0, 255), np.clip(128 + signed(forest) * 4, 0, 255),
                        np.clip(rdist * 16, 0, 255), snow * 255], -1)
        Image.fromarray(np.round(sdf).astype(np.uint8), "RGBA").save(out / "sdf.png", optimize=True)

        # Forest tokens: Mirkwood dark, Lothlórien golden, others by forest type.
        chars = {"mallorn": 3, "dark": 2, "old-forest": 2, "ent-forest": 2}
        char = np.full((H, W), -1, np.int8)
        for f in of_kind(at(load_layer("cover"), when), "cover"):
            c = f["properties"].get("character")
            if c in chars:
                char[polygon_mask([geom_to_px(f["geometry"], w)], (H, W))] = chars[c]
        rng = np.random.default_rng(7)
        step_km = spec.get("tree_step_km", 3.5)
        xs = np.arange(step_km / 2, W * km, step_km)
        zs = np.arange(step_km / 2, H * km, step_km)
        X, Z = np.meshgrid(xs, zs)
        X = X.ravel() + rng.uniform(-0.45, 0.45, X.size) * step_km
        Z = Z.ravel() + rng.uniform(-0.45, 0.45, Z.size) * step_km
        ci = np.clip((X / km).astype(int), 0, W - 1)
        ri = np.clip((Z / km).astype(int), 0, H - 1)
        keep = forest[ri, ci] & (rng.uniform(0, 1, X.size) < 0.85)
        X, Z, ri, ci = X[keep], Z[keep], ri[keep], ci[keep]
        b = biome[ri, ci]
        t = np.where(np.isin(b, [BIOME_INDEX["conifer-forest"], BIOME_INDEX["taiga"]]), 0, 1)
        t = np.where(b == BIOME_INDEX["ancient-forest"], 2, t)
        t = np.where(char[ri, ci] >= 0, char[ri, ci], t)
        mixed = (t == 1) & (rng.uniform(0, 1, t.size) < 0.25)
        t = np.where(mixed, 0, t)
        scale = rng.uniform(0.8, 1.25, X.size)
        trees = np.stack([X - W * km / 2, Z - H * km / 2, t.astype(np.float32), scale], 1).astype("<f4")
        trees.tofile(out / "trees.bin")

        cx, cy = w.x0 + W * w.res / 2, w.y1 - H * w.res / 2

        # High-resolution eroded relief for the 3D atlas (cached per terrain epoch).
        from .region import _cached_terrain, _export_layers
        hspec = dict(spec, zoom=spec.get("terrain_zoom", 8))
        _, _, w8 = atlas_window(hspec)
        e8, land8, water8, river8, hit = _cached_terrain(hspec, w8, when, 1, root, "atlas")
        # Mountain tarns in the hollows the carving left, and lakes too small for the land-cover grid.
        from .arda.streampower import find_tarns
        tarns = find_tarns(e8, land8, water8, water8 & land8 & ~river8, spec.get("tarns", {})) if spec.get("tarns") else []
        h8min, h8max = float(e8.min()), float(e8.max())
        (np.round((e8 - h8min) / (h8max - h8min) * 65535).astype("<u2")).tofile(out / "terrain.u16")
        print(f"  terrain z{hspec['zoom']} {w8.width}x{w8.height} {'(cached)' if hit else '(built, eroded)'}")
        # Land masks at the atlas resolution (forest, farm, snow, wet / built, burnt, barren).
        ctx = BUILD / slug(when)
        cg7 = domain_grid(json.loads((ctx / "manifest.json").read_text(encoding="utf-8"))["maxzoom"])
        _export_layers("m7-", out, w, when, elev.astype(np.float32), land, water, cg7, ctx, 1, relief=False)

        def local(lon, lat):
            x, y = lonlat_to_xy(lon, lat)
            return float((x - cx) / 1000), float((cy - y) / 1000)

        places = []
        for f in at(load_layer("places"), when):
            if f["geometry"]["type"] != "Point":
                continue
            x, z = local(*f["geometry"]["coordinates"][:2])
            if abs(x) > W * km / 2 or abs(z) > H * km / 2:
                continue
            p = f["properties"]
            names = p.get("names", [])
            # (on the map of all the Ages each place is named and built as it was at its own region's moment)
            pwhen = shown_when(f) if is_all(when) else when
            cur = [nm for nm in names if exists_at(nm.get("valid"), pwhen)] or names
            # The map uses the name children know from the books: one flagged "common", else the
            # first not given in an Elvish or Dwarvish tongue (Rivendell, not Imladris).
            pick = next((nm for nm in cur if nm.get("common")), None) or next((nm for nm in cur if not nm.get("lang")), cur[0])
            places.append({"id": p["id"], "label": pick["name"], "type": p["type"], "x": x, "z": z,
                           "featured": bool(p.get("featured")), "culture": p.get("culture"),
                           "names": [nm["name"] for nm in names],
                           "links": p.get("links", {}), "sources": p.get("sources", []),
                           "confidence": p.get("confidence", {}),
                           **({"when": pwhen} if is_all(when) else {})})

        areas = _named_areas(when, local, W * km, H * km, {pl["label"] for pl in places})

        portals = []
        for rid in spec.get("regions", []):
            ridx = BUILD / "regions" / rid / "index.json"
            if not ridx.exists():
                continue
            rindex = json.loads(ridx.read_text(encoding="utf-8"))
            if not any(d["when"] == when for d in rindex["dates"]):
                continue
            rmeta = json.loads((BUILD / "regions" / rid / slug(when) / "meta.json").read_text(encoding="utf-8"))
            rspec = json.loads((ROOT / "data" / "regions" / f"{rid}.json").read_text(encoding="utf-8"))
            from .region import region_grid
            rg = region_grid(rspec)
            rx0, ry1 = rg.x0, rg.y1
            corners = [((rx0 - cx) / 1000, (cy - ry1) / 1000),
                       ((rx0 + rg.width * rg.res - cx) / 1000, (cy - (ry1 - rg.height * rg.res)) / 1000)]
            anchor = next(p for p in places if p["id"] == rspec["anchor"])
            portals.append({"region": rid, "label": rmeta["label"], "when_slug": slug(when), "anchor": rspec["anchor"],
                            "x": anchor["x"], "z": anchor["z"], "bounds": corners})

        # Outlines of lands drawn with a look of their own (the client's ground shader and trees): Mordor within its
        # mountains, the cinder plain of Gorgoroth, the slave-fields of Nurn. Polygons in local km, [x, z] points.
        outlines = {}
        for key, ids in OUTLINES.items():
            polys = []
            for f in of_kind(at(load_layer("cover"), when), "cover"):
                if f["properties"]["id"] not in ids:
                    continue
                g = f["geometry"]
                for poly in ([g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]):
                    polys.append([list(local(*c[:2])) for c in poly[0]])
            if polys:
                outlines[key] = polys

        rivers_out = []
        for f in of_kind(at(load_layer("hydro"), when), "river"):
            pts = [local(*c[:2]) for c in f["geometry"]["coordinates"]]
            rivers_out.append({"id": f["properties"]["id"], "name": f["properties"].get("name"), "points": pts})
        roads_out = []
        for f in of_kind(at(load_layer("routes"), when), "road"):
            g = f["geometry"]
            for coords in ([g["coordinates"]] if g["type"] == "LineString" else g["coordinates"]):
                roads_out.append({"id": f["properties"]["id"], "name": f["properties"].get("name"),
                                  "points": [local(*c[:2]) for c in coords]})
        # Journeys through the stories (data/journeys): stops that exist on this date's map.
        journeys_out = []
        ids = {p["id"] for p in places} | {a["id"] for a in areas}      # (a stop may be a named land: the Emyn Muil)
        for jf in sorted((SOURCES.parent / "journeys").glob("*.json")):
            for j in json.loads(jf.read_text(encoding="utf-8")).get("journeys", []):
                if when not in j.get("when", []) and not is_all(when):     # (all the Ages: every journey told)
                    continue
                # A stop is a place, or a point on the road that has no name (`at`: miles from Hobbiton, with a
                # `label`); `via` (miles) bends the way to it round a sea or a forest.
                def mi(q):
                    return [round(v, 2) for v in ((HOBBITON[0] + q[0] * MI - cx) / 1000, (cy - (HOBBITON[1] + q[1] * MI)) / 1000)]
                stops = []
                for n, s in enumerate(j["stops"]):
                    s = dict(s)
                    if "at" in s:
                        x, z = mi(s.pop("at"))
                        if abs(x) > W * km / 2 or abs(z) > H * km / 2:
                            continue
                        s.update(place=f"way/{j['id'].split('/')[-1]}/{n}", x=x, z=z)
                    elif s["place"] not in ids:
                        continue
                    if "via" in s:
                        s["via"] = [mi(q) for q in s["via"]]
                    stops.append(s)
                if len(stops) >= 2:
                    journeys_out.append({**{k: j[k] for k in ("id", "title", "subtitle", "colour") if k in j}, "stops": stops})
        # The great battles as a military map (data/battles): phases of arrows, marks and burning land.
        battles_out = battles_for(aid, is_all(when), places, cx, cy)
        # The realms through the age as a political map (data/realms): moments of realms, arrows and marks.
        history = None if is_all(when) else realms_for(aid, cx, cy)
        meta = {"id": aid, "label": spec["label"], "subtitle": spec.get("subtitle", "of Middle-earth"),
                "age": spec.get("age", "Third Age"), "when": when, "era": spec["eras"].get(when, ""),
                **({"start": spec["start"]} if spec.get("start") else {}),      # (the place the map opens on)
                "origin_km": [cx / 1000, cy / 1000],
                "rivers": rivers_out, "roads": roads_out, "journeys": journeys_out, "battles": battles_out,
                **({"history": history} if history else {}),
                "width": W, "height": H, "res_km": km, "size_km": [W * km, H * km], "hmax": hmax,
                "exaggeration": ex, "places": places, "areas": areas, "portals": portals, "outlines": outlines,
                "biomes": [b["id"] for b in BIOMES],
                "terrain": {"width": w8.width, "height": w8.height, "res_km": w8.res / 1000, "hmin": h8min, "hmax": h8max,
                            "offset_km": [((w8.x0 + w8.width * w8.res / 2) - cx) / 1000, (cy - (w8.y1 - w8.height * w8.res / 2)) / 1000]},
                "trees": int(len(trees)), "dates": spec["dates"], "tarns": tarns}
        (out / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"[atlas {aid} @ {when}] {W}x{H} @ {km:.2f} km, {len(places)} places, {len(trees)} tree tokens, "
              f"{len(portals)} portals ({time.time() - t0:.0f}s)")
    # Every age shares the Arda Grid: the window's centre (km) lets the client carry the camera
    # from one age's atlas to another's.
    g, _, w = atlas_window(spec)
    index = {"id": aid, "label": spec["label"], "age": spec.get("age", "Third Age"), "default": spec["default"],
             "origin_km": [(w.x0 + w.width * w.res / 2) / 1000, (w.y1 - w.height * w.res / 2) / 1000],
             "dates": [{"when": d, "slug": slug(d), "era": spec["eras"].get(d, "")} for d in spec["dates"]
                       if (root / slug(d) / "meta.json").exists()]}
    (root / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    aid = sys.argv[1] if len(sys.argv) > 1 else "third-age"
    if aid == "all":                    # every map, every date (about 20 minutes from nothing; cached terrains are reused)
        t0 = time.time()
        for f in sorted((ROOT / "data" / "atlas").glob("*.json")):
            build_atlas(f.stem)
        print(f"every atlas built in {(time.time() - t0) / 60:.1f} min")
    else:
        build_atlas(aid, sys.argv[2] if len(sys.argv) > 2 else None)
