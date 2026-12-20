"""Build one map snapshot from the source layers.

    python -m pipeline.build --when "TA 3018"
    python -m pipeline.build --when "TA 3018" --zoom 6     # quick, coarser build
    python -m pipeline.build --all                          # every epoch snapshot

Writes build/<slug>/ (gitignored): layers as .npy, preview PNGs, web tiles,
places.geojson and manifest.json. build/index.json lists all built snapshots.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import time
from pathlib import Path

import numpy as np

from .arda import climate, render, terrain
from .arda.grid import crs, domain_grid, xy_to_lonlat
from .arda.sources import at, load_layer
from .arda.timeline import epochs, terrain_epoch_at, to_ys

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build"


def slug(when: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", when.lower()).strip("-")


def snapshot_key(zoom: int | None = None, seed: int = 1) -> str:
    """What a snapshot is made from: every source layer, the reference tables and the pipeline's code. A snapshot
    whose manifest carries another key was built from something else, and the atlas rebuilds it (pipeline/atlas.py).
    (Before 20 December 2026 the atlas used any snapshot of the right shape, however old: a change to the land types
    or the climate reached the painted map only after a `pipeline.build` by hand.)"""
    h = hashlib.sha1()
    for d in (ROOT / "data" / "sources", ROOT / "data" / "reference", ROOT / "pipeline" / "arda"):
        for f in sorted(d.rglob("*")):
            if f.is_file() and f.suffix in (".geojson", ".json", ".py"):
                h.update(f.relative_to(ROOT).as_posix().encode())
                h.update(f.read_bytes())
    h.update((ROOT / "pipeline" / "build.py").read_bytes())
    h.update(json.dumps([zoom, seed]).encode())
    return h.hexdigest()[:12]


def snapshot_current(when: str, zoom: int | None = None, seed: int = 1) -> bool:
    """Whether build/<slug>/ holds the snapshot the sources and code make now."""
    m = BUILD / slug(when) / "manifest.json"
    return m.exists() and json.loads(m.read_text(encoding="utf-8")).get("key") == snapshot_key(zoom, seed)


def build_snapshot(when: str, zoom: int | None, tiles: bool, seed: int) -> dict:
    t0 = time.time()
    grid = domain_grid(zoom)
    epoch = terrain_epoch_at(when)
    out = BUILD / slug(when)
    out.mkdir(parents=True, exist_ok=True)
    print(f"[{when}] epoch={epoch['id']} grid={grid.width}x{grid.height} @ {grid.res:.0f} m")

    tr = terrain.build(grid, when, seed)
    print(f"  terrain      {time.time() - t0:5.1f}s  max {tr.stats['max_elevation_m']:.0f} m")
    slope = climate.slope_degrees(tr.elevation, grid.res)
    temp = climate.temperature(grid, tr.elevation, tr.land)
    precip = climate.precipitation(grid, tr.elevation, tr.land)
    # River channels are drawn as rivers, not as lakes: they keep the land type around them.
    derived = climate.derive_biome(temp, precip, tr.elevation, tr.land, tr.water & ~(tr.river & ~tr.lake), slope)
    biome = climate.apply_cover_overrides(grid, when, derived, tr.land)
    print(f"  climate      {time.time() - t0:5.1f}s")

    for name, arr in {"elevation": tr.elevation, "temperature": temp, "precipitation": precip,
                      "biome": biome, "biome_derived": derived}.items():
        np.save(out / f"{name}.npy", arr)

    natural = render.natural_color(tr.elevation, biome, slope, temp, tr.water, tr.land, grid.res, grid)
    thematic = render.thematic_biome(biome, tr.elevation, tr.land, grid.res)
    render.save_preview(natural, out / "preview-natural.png")
    render.save_preview(thematic, out / "preview-biome.png")
    render.save_preview(_scale(precip, 0, 1600), out / "preview-precipitation.png")
    render.save_preview(_scale(temp, -15, 25), out / "preview-temperature.png")

    c = crs()
    zooms = range(c["domain"]["zoom"], grid.zoom + 1)
    n_tiles = 0
    if tiles:
        corr_full = render.mercator_height_correction(grid)
        surface = np.where(tr.land, tr.elevation, 0.0).astype(np.float32)

        def enc(level, f):
            corr = corr_full[f // 2 :: f][: level.shape[0]]
            return render.terrarium(level * corr)

        n_tiles += render.write_tiles(surface, grid, out / "tiles" / "terrain", zooms, "png", "mean", enc)
        n_tiles += render.write_tiles(natural, grid, out / "tiles" / "natural", zooms, "jpg")
        n_tiles += render.write_tiles(thematic, grid, out / "tiles" / "biome", zooms, "jpg")
        print(f"  tiles        {time.time() - t0:5.1f}s  ({n_tiles} tiles)")

    places = [_place_out(f, when) for f in at(load_layer("places"), when)]
    (out / "places.geojson").write_text(json.dumps(
        {"type": "FeatureCollection", "features": places}, ensure_ascii=False), encoding="utf-8")

    west, south = xy_to_lonlat(grid.x0, grid.y1 - grid.height * grid.res)
    east, north = xy_to_lonlat(grid.x0 + grid.width * grid.res, grid.y1)
    manifest = {
        "when": when, "ys": None if when == "ALL" else to_ys(when), "slug": slug(when), "epoch": epoch,
        "bounds": [float(west), float(south), float(east), float(north)],
        "minzoom": zooms.start, "maxzoom": zooms.stop - 1,
        "layers": ["terrain", "natural", "biome"], "places": len(places),
        "stats": tr.stats, "build_seconds": round(time.time() - t0, 1), "key": snapshot_key(zoom, seed),
    }
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"  done         {time.time() - t0:5.1f}s  {len(places)} places -> {out}")
    return manifest


def _place_out(f: dict, when: str) -> dict:
    p = dict(f["properties"])
    p.pop("_file", None)
    # Pick the name in use at this date (names can change: Minas Anor -> Minas Tirith).
    names = p.get("names") or []
    from .arda.timeline import exists_at
    current = [n for n in names if exists_at(n.get("valid"), when)]
    p["label"] = (current or names or [{"name": p.get("id", "?")}])[0]["name"]
    p["names_json"] = json.dumps(names, ensure_ascii=False)
    p["links_json"] = json.dumps(p.get("links", {}), ensure_ascii=False)
    p["sources_json"] = json.dumps(p.get("sources", []), ensure_ascii=False)
    return {"type": "Feature", "geometry": f["geometry"], "properties": p}


def _scale(a, lo, hi):
    v = np.clip((a - lo) / (hi - lo), 0, 1)
    return (np.stack([v, v, v], -1) * 255).astype(np.uint8)


def write_index() -> None:
    snaps = []
    for m in sorted(BUILD.glob("*/manifest.json")):
        snaps.append(json.loads(m.read_text(encoding="utf-8")))
    snaps.sort(key=lambda s: (s["ys"] is None, s["ys"] or 0))      # (all the Ages, with no year, last)
    (BUILD / "index.json").write_text(json.dumps({"snapshots": snaps}, indent=2, ensure_ascii=False),
                                      encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--when", help="snapshot date, e.g. 'TA 3018'")
    ap.add_argument("--all", action="store_true", help="build every terrain epoch's snapshot")
    ap.add_argument("--zoom", type=int, default=None, help="raster zoom (default: crs.json base_zoom)")
    ap.add_argument("--no-tiles", action="store_true")
    ap.add_argument("--seed", type=int, default=1)
    a = ap.parse_args()
    whens = [e["snapshot"] for e in epochs()["terrain"]] if a.all else [a.when or "TA 3018"]
    for w in whens:
        build_snapshot(w, a.zoom, not a.no_tiles, a.seed)
    write_index()


if __name__ == "__main__":
    main()
