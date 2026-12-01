"""Tune the range carving (pipeline/arda/streampower.py) on a few crops of an atlas, in seconds.

    python tools/carve_preview.py third-age place/moria place/minas-morgul
    python tools/carve_preview.py third-age place/moria --radius-km 120 --date "TA 3018" k=0.08 talus_deg=12

For each place: builds the raw terrain (sources and noise, before any erosion) for a square
around it, carves it with the atlas's `carve` block (overridden by any key=value given), and
writes a hillshade, before | after, to build/carve-preview/<atlas>/<place>.png. The raw
crops are cached there, so trying new settings only re-runs the carving.

A crop is a preview: the full build sees the country beyond its edges, so the ranges' weights
differ a little near them. Always check the settings in 3D as well, where the 9x vertical
exaggeration magnifies every gully (see docs/TERRAIN.md).
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from pipeline.arda import streampower, terrain  # noqa: E402
from pipeline.arda.grid import domain_grid  # noqa: E402


def shade(h: np.ndarray, res_m: float, ex: float = 3.0) -> np.ndarray:
    """Hillshade lit from the north-west, green lowlands to pale heights."""
    gz, gx = np.gradient(h * ex, res_m)
    az, alt = np.radians(315), np.radians(35)
    lx, ly, lz = np.cos(alt) * np.sin(az), np.sin(alt), -np.cos(alt) * np.cos(az)
    n = np.stack([-gx, np.ones_like(gx), gz], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    s = np.clip(n[..., 0] * lx + n[..., 1] * ly + n[..., 2] * lz, 0, 1)
    t = np.clip(h / 3500, 0, 1)[..., None]
    base = (1 - t) * np.array([120, 150, 90]) + t * np.array([215, 210, 200])
    return np.clip(base * (0.25 + 0.95 * s[..., None]), 0, 255).astype(np.uint8)


def place_lonlat(pid: str) -> tuple[float, float]:
    for f in (ROOT / "data/sources/places").glob("*.geojson"):
        for ft in json.loads(f.read_text(encoding="utf-8"))["features"]:
            if ft["properties"].get("id") == pid and ft["geometry"]["type"] == "Point":
                return tuple(ft["geometry"]["coordinates"][:2])
    raise SystemExit(f"no point place with id {pid!r} in data/sources/places")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("atlas", help="atlas id: data/atlas/<id>.json")
    ap.add_argument("items", nargs="+", help="place ids (place/moria ...) and carve overrides (k=0.08 ...)")
    ap.add_argument("--radius-km", type=float, default=160.0)
    ap.add_argument("--date", help="date to build (default: the atlas's default date)")
    a = ap.parse_args()

    spec = json.loads((ROOT / "data/atlas" / f"{a.atlas}.json").read_text(encoding="utf-8"))
    opts = dict(spec.get("carve", {}))
    places = []
    for it in a.items:
        if "=" in it:
            k, v = it.split("=", 1)
            opts[k] = float(v)
        else:
            places.append(it)
    date = a.date or spec["default"]
    g = domain_grid(spec.get("terrain_zoom", spec.get("zoom", 7)))
    out_dir = ROOT / "build/carve-preview" / a.atlas
    out_dir.mkdir(parents=True, exist_ok=True)
    print("carve settings:", opts)
    for pid in places:
        c, r = g.lonlat_to_px(*place_lonlat(pid))
        R = int(a.radius_km * 1000 / g.res)
        win = g.window(int(r) - R, int(r) + R, int(c) - R, int(c) + R)
        name = pid.split("/")[-1]
        raw = out_dir / f"raw-{name}-{date.replace(' ', '')}-{R}.npz"
        if not raw.exists():
            t0 = time.time()
            tr = terrain.build(win, date, 1)
            np.savez(raw, elev=tr.elevation, land=tr.land, water=tr.water, river=tr.river)
            print(f"{name}: raw terrain built in {time.time() - t0:.0f} s")
        d = np.load(raw)
        e, land, water, river = d["elev"], d["land"], d["water"], d["river"]
        t0 = time.time()
        carved = streampower.carve_ranges(e, win.res, land, (water & land & ~river) | river, opts, verbose=False)
        img = np.concatenate([shade(e, win.res), np.full((e.shape[0], 6, 3), 255, np.uint8), shade(carved, win.res)], 1)
        path = out_dir / f"{name}.png"
        Image.fromarray(img).save(path)
        print(f"{name}: carved in {time.time() - t0:.1f} s, highest {e.max():.0f} -> {carved.max():.0f} m: {path}")


if __name__ == "__main__":
    main()
