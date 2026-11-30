"""Natural river courses from sketched lines.

Rivers in data/sources/hydro are sketched with a handful of vertices, so long reaches are
ruler-straight. Here each river is given a meandering course: the sketch is densified,
gently smoothed, and swung from side to side by a slow, seeded wave whose size grows with
the river. The swing fades to nothing near anything the river must still touch: places on
its banks (bridges, fords, towns, the Carrock), its source and mouth, and the points where
tributaries join it. So the sketch stays the authority; the course only adds the bends
any real river has.

Applied when the hydro layer is loaded (sources.load_layer), so terrain carving, the
snapshots and the atlas all see the same course.
"""
from __future__ import annotations

import hashlib

import numpy as np

from .grid import lonlat_to_xy, xy_to_lonlat

STEP_M = 1500.0          # densified vertex spacing
PIN_IN_M = 3000.0        # no swing within this distance of a pin
PIN_OUT_M = 22000.0      # full swing beyond this
NEAR_PLACE_M = 25000.0   # places this close to the sketched line pin it (at the nearest point of the
                         # line: towns, fords and the levelled ground under map models stay true)


def _seed(fid: str) -> int:
    return int(hashlib.sha1(fid.encode()).hexdigest()[:8], 16)


def _densify(xy: np.ndarray, step: float) -> np.ndarray:
    out = [xy[0]]
    for a, b in zip(xy[:-1], xy[1:]):
        n = max(1, int(np.ceil(np.hypot(*(b - a)) / step)))
        for k in range(1, n + 1):
            out.append(a + (b - a) * k / n)
    return np.array(out)


def _dist_to_line(pts: np.ndarray, line: np.ndarray) -> np.ndarray:
    """Distance from each of pts (N,2) to the polyline (M,2)."""
    a, b = line[:-1], line[1:]
    ab = b - a
    L2 = np.maximum((ab ** 2).sum(1), 1e-9)
    ap = pts[:, None, :] - a[None, :, :]
    t = np.clip((ap * ab[None]).sum(2) / L2[None], 0, 1)
    proj = a[None] + t[..., None] * ab[None]
    return np.sqrt(((pts[:, None, :] - proj) ** 2).sum(2)).min(1)


def _inside(pts: np.ndarray, ring: np.ndarray) -> np.ndarray:
    """Even-odd point-in-polygon for many points."""
    x, y = pts[:, 0][:, None], pts[:, 1][:, None]
    x0, y0, x1, y1 = ring[:-1, 0][None], ring[:-1, 1][None], ring[1:, 0][None], ring[1:, 1][None]
    cross = ((y0 > y) != (y1 > y)) & (x < (x1 - x0) * (y - y0) / np.where(y1 == y0, 1e-9, y1 - y0) + x0)
    return cross.sum(1) % 2 == 1


def _sines(s: np.ndarray, rng: np.random.Generator, wavelength: float, n: int = 3) -> np.ndarray:
    """A smooth, irregular wave along arc length s, roughly unit amplitude."""
    w = np.zeros_like(s)
    for _ in range(n):
        lam = wavelength * rng.uniform(0.7, 1.4)
        w += np.sin(2 * np.pi * s / lam + rng.uniform(0, 2 * np.pi))
    return w / np.sqrt(n)


def _swing(s: np.ndarray, rng: np.random.Generator, length: float) -> np.ndarray:
    """Sideways offset (m): broad bends along the whole river, plus reaches of tighter
    meanders that come and go (a river is straighter in some stretches than others)."""
    lam1 = float(np.clip(length * 0.12, 30e3, 110e3))
    amp1 = float(np.clip(length * 0.006, 1.5e3, 6e3))
    lam2 = float(np.clip(length * 0.012, 5e3, 16e3))
    amp2 = lam2 * 0.16
    reach = np.clip(_sines(s, rng, lam1 * 1.7, 2) * 0.9 + 0.2, 0, 1)
    return amp1 * _sines(s, rng, lam1) + amp2 * reach * _sines(s, rng, lam2, 2)


def natural_courses(hydro: list[dict], places: list[dict]) -> list[dict]:
    rivers = [f for f in hydro if f["properties"].get("kind") == "river" and f["geometry"]["type"] == "LineString"]
    if not rivers:
        return hydro
    xy = {id(f): np.stack(lonlat_to_xy(*np.array(f["geometry"]["coordinates"], float)[:, :2].T), 1) for f in rivers}
    ends = [p for f in rivers for p in (xy[id(f)][0], xy[id(f)][-1])]
    place_xy = np.array([np.stack(lonlat_to_xy(*f["geometry"]["coordinates"][:2]))
                         for f in places if f.get("geometry", {}).get("type") == "Point"] or np.zeros((0, 2)))
    lakes = [np.stack(lonlat_to_xy(*np.array(f["geometry"]["coordinates"][0], float)[:, :2].T), 1)
             for f in hydro if f["properties"].get("kind") == "lake" and f["geometry"]["type"] == "Polygon"]
    for f in rivers:
        sk = xy[id(f)]
        dense = _densify(sk, STEP_M)
        if len(dense) < 6:
            continue
        seg = np.hypot(*np.diff(dense, axis=0).T)
        s = np.concatenate([[0], np.cumsum(seg)])
        length = s[-1]
        # Pins: both ends, other rivers' ends lying on this one, and places beside it.
        pins = [dense[0], dense[-1]]
        pins += [e for e in ends if _dist_to_line(e[None], sk)[0] < 2500.0]
        if len(place_xy):
            near = _dist_to_line(place_xy, sk) < NEAR_PLACE_M
            for q in place_xy[near]:
                pins.append(dense[np.argmin(np.hypot(*(dense - q).T))])     # the river's closest point to it
        # ...and wherever it runs through a lake, so it still enters and leaves at the same shores.
        for poly in lakes:
            inside = _inside(dense, poly)
            pins += list(dense[inside][::2])
        pins = np.array(pins)
        dp = np.sqrt(((dense[:, None, :] - pins[None]) ** 2).sum(2)).min(1)
        fade = np.clip((dp - PIN_IN_M) / (PIN_OUT_M - PIN_IN_M), 0, 1)
        fade = fade * fade * (3 - 2 * fade)
        # Smooth the corners of the sketch a little (Laplacian, ends fixed).
        sm = dense.copy()
        for _ in range(12):
            sm[1:-1] = (sm[:-2] + 2 * sm[1:-1] + sm[2:]) / 4
        # Swing across the course: bigger rivers make bigger, longer bends.
        tang = np.gradient(sm, axis=0)
        tang /= np.maximum(np.hypot(*tang.T), 1e-9)[:, None]
        normal = np.stack([-tang[:, 1], tang[:, 0]], 1)
        rng = np.random.default_rng(_seed(f["properties"].get("id", "")))
        course = sm + normal * _swing(s, rng, length)[:, None]
        out = dense + (course - dense) * fade[:, None]
        lon, lat = xy_to_lonlat(out[:, 0], out[:, 1])
        f["geometry"] = {"type": "LineString", "coordinates": [[round(float(a), 6), round(float(b), 6)] for a, b in zip(lon, lat)]}
        f["properties"]["_course"] = "natural"
    return hydro
