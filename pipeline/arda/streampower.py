"""Mountains carved by their rivers (stream-power incision, the "Fastscape" scheme).

Noise alone gives a range of scattered crags. Real ranges are organised by their
drainage: every crest throws off spurs, every spur has gullies on either flank,
and the gullies join into ever-larger valleys running out to the foothills. That
branching comes from rivers cutting down in proportion to the water they carry.

Each pass:
  1. routes every cell downhill to the foothills (priority flood over a filled
     copy, so water crosses hollows; the hollows themselves are left as they are);
  2. counts the cells draining through each cell (its catchment);
  3. lowers each cell towards the one it drains into, by K * A^m / distance
     (solved implicitly from the outlets upstream, so it is stable at any K);
  4. lets slopes steeper than a talus angle slump, which keeps valley sides
     straight and crests sharp, as in real "threshold" ranges.

Crests (catchment of one cell) barely move, so ranges keep the heights the
sources give them, while big valleys are cut deep. Only `weight` > 0 cells are
touched; the rest (plains, sea, lakes, river channels) are fixed base level.
"""
from __future__ import annotations

import numpy as np
from numba import njit, prange

_DR = np.array([-1, -1, -1, 0, 0, 1, 1, 1], np.int64)
_DC = np.array([-1, 0, 1, -1, 1, -1, 0, 1], np.int64)
_DD = np.array([1.41421356, 1.0, 1.41421356, 1.0, 1.0, 1.41421356, 1.0, 1.41421356])


@njit(cache=True)
def _push(keys, vals, n, k, v):
    i = n
    keys[i] = k
    vals[i] = v
    while i > 0:
        p = (i - 1) >> 1
        if keys[p] <= keys[i]:
            break
        keys[p], keys[i] = keys[i], keys[p]
        vals[p], vals[i] = vals[i], vals[p]
        i = p
    return n + 1


@njit(cache=True)
def _pop(keys, vals, n):
    k, v = keys[0], vals[0]
    n -= 1
    keys[0] = keys[n]
    vals[0] = vals[n]
    i = 0
    while True:
        a, b, m = 2 * i + 1, 2 * i + 2, i
        if a < n and keys[a] < keys[m]:
            m = a
        if b < n and keys[b] < keys[m]:
            m = b
        if m == i:
            break
        keys[m], keys[i] = keys[i], keys[m]
        vals[m], vals[i] = vals[i], vals[m]
        i = m
    return k, v, n


@njit(cache=True)
def _flood_seeds(active, W):
    """The fixed cells bordering the active ones, in index order: where _flood starts."""
    N = active.size
    H = N // W
    out = np.empty(N, np.int64)
    m = 0
    for i in range(N):
        if active[i]:
            continue
        r, c = i // W, i % W
        for k in range(8):
            rr, cc = r + _DR[k], c + _DC[k]
            if 0 <= rr < H and 0 <= cc < W and active[rr * W + cc]:
                out[m] = i
                m += 1
                break
    return out[:m]


@njit(cache=True)
def _flood(h, active, W, eps, seeds):
    """Priority flood from the fixed cells bordering the active ones (`seeds`, from _flood_seeds: the fixed cells
    never change height, so a carve finds them once). Fills hollows in `h` (in place, rising by eps per cell so water
    always has a way out) and returns the active cells in the order they were reached (downstream first) and each
    one's receiver."""
    N = h.size
    H = N // W
    closed = ~active
    recv = np.arange(N)
    dist = np.ones(N)
    cap = int(active.sum()) * 2 + 16
    keys = np.empty(cap)
    vals = np.empty(cap, np.int64)
    n = 0
    for i in seeds:
        n = _push(keys, vals, n, h[i], i)
    order = np.empty(int(active.sum()), np.int64)
    m = 0
    while n > 0:
        hc, c0, n = _pop(keys, vals, n)
        if active[c0]:
            order[m] = c0
            m += 1
        r, c = c0 // W, c0 % W
        for k in range(8):
            rr, cc = r + _DR[k], c + _DC[k]
            if rr < 0 or rr >= H or cc < 0 or cc >= W:
                continue
            j = rr * W + cc
            if closed[j]:
                continue
            closed[j] = True
            if h[j] <= hc + eps:
                h[j] = hc + eps
            recv[j] = c0
            dist[j] = _DD[k]
            if n >= keys.size:
                keys2 = np.empty(keys.size * 2)
                vals2 = np.empty(keys.size * 2, np.int64)
                keys2[:n] = keys[:n]
                vals2[:n] = vals[:n]
                keys, vals = keys2, vals2
            n = _push(keys, vals, n, h[j], j)
    return order[:m], recv, dist


@njit(cache=True)
def _incise(h, order, recv, dist, kf, m_exp, area):
    for t in range(area.size):
        area[t] = 1.0
    for t in range(order.size - 1, -1, -1):
        i = order[t]
        area[recv[i]] += area[i]
    for t in range(order.size):
        i = order[t]
        r = recv[i]
        f = kf[i] * area[i] ** m_exp / dist[i]
        if f > 0.0 and h[i] > h[r]:
            h[i] = (h[i] + f * h[r]) / (1.0 + f)


@njit(cache=True)
def _talus(h, active, W, rise, rate, delta):
    """Slopes steeper than `rise` (m per cell) slump: each active cell gives part of its excess
    to its steepest lower neighbour (all cells at once, so no scan direction shows). Leaves
    straight, planar valley sides and sharp crests."""
    N = h.size
    H = N // W
    for i in range(N):
        delta[i] = 0.0
    for i in range(N):
        if not active[i]:
            continue
        r, c = i // W, i % W
        best, bj, bd = 0.0, -1, 1.0
        for k in range(8):
            rr, cc = r + _DR[k], c + _DC[k]
            if rr < 0 or rr >= H or cc < 0 or cc >= W:
                continue
            j = rr * W + cc
            s = (h[i] - h[j]) / _DD[k]
            if s > best:
                best, bj, bd = s, j, _DD[k]
        if bj >= 0 and best > rise:
            mv = rate * (best - rise) * bd * 0.25
            delta[i] -= mv
            if active[bj]:
                delta[bj] += mv
    for i in range(N):
        h[i] += delta[i]


@njit(parallel=True, cache=True)
def _talus_moves(h, active, W, rise, rate, to, mv):
    """_talus's first half, all cells at once: where each active cell sheds (to, -1 for nowhere) and how much."""
    N = h.size
    H = N // W
    for i in prange(N):
        to[i] = -1
        mv[i] = 0.0
        if not active[i]:
            continue
        r, c = i // W, i % W
        best, bj, bd = 0.0, -1, 1.0
        for k in range(8):
            rr, cc = r + _DR[k], c + _DC[k]
            if rr < 0 or rr >= H or cc < 0 or cc >= W:
                continue
            j = rr * W + cc
            s = (h[i] - h[j]) / _DD[k]
            if s > best:
                best, bj, bd = s, j, _DD[k]
        if bj >= 0 and best > rise:
            to[i] = bj
            mv[i] = rate * (best - rise) * bd * 0.25


@njit(parallel=True, cache=True)
def _talus_apply(h, active, W, to, mv):
    """_talus's second half: each cell's change summed as _talus sums it, in the order of the cells giving it (its
    neighbours before it, itself, its neighbours after), so the result is the same bit for bit."""
    N = h.size
    H = N // W
    for i in prange(N):
        d = 0.0
        r, c = i // W, i % W
        for k in range(9):
            if k == 4:                       # (itself, between its neighbours before and after it)
                if to[i] >= 0:
                    d -= mv[i]
                continue
            kk = k if k < 4 else k - 1
            rr, cc = r + _DR[kk], c + _DC[kk]
            if rr < 0 or rr >= H or cc < 0 or cc >= W:
                continue
            j = rr * W + cc
            if to[j] == i and active[i]:
                d += mv[j]
        h[i] += d


@njit(parallel=True, cache=True)
def _creep(h2, dw, lap):
    """One step of hillslope diffusion, as h2 += dw * laplacian(h2) with numpy's order of operations."""
    H, W = h2.shape
    for r in prange(1, H - 1):
        for c in range(1, W - 1):
            lap[r, c] = (h2[r - 1, c] + h2[r + 1, c] + h2[r, c - 1] + h2[r, c + 1]) - 4 * h2[r, c]
    for r in prange(H):
        for c in range(W):
            h2[r, c] += dw[r, c] * lap[r, c]


def carve(elev: np.ndarray, res_m: float, weight: np.ndarray, k: float = 0.06, m: float = 0.5,
          iterations: int = 25, diffusion: float = 0.0, diffusion_steps: int = 1, jitter_m: float = 3.0,
          talus_deg: float = 0.0, talus_steps: int = 4, talus_rate: float = 0.5,
          seed: int = 1, verbose: bool = True) -> tuple[np.ndarray, np.ndarray]:
    """Cut drainage valleys into `elev` (metres) where `weight` > 0 (0..1, scales the
    erodibility). `k`: incision per pass for a one-cell catchment, as a fraction of the step to
    the receiver; it grows as catchment^m. `diffusion` (per step, cells², stable below 0.25)
    creeps the hillslopes after each pass: it widens the cuts into V-shaped valleys and sets
    how far apart the gullies lie. `jitter_m` roughens the routing so channels don't run in
    straight grid rays. Returns (elevation, catchment in cells)."""
    H, W = elev.shape
    h = elev.astype(np.float64).ravel().copy()
    w = np.asarray(weight, np.float64).ravel()
    active = w > 0
    active.reshape(H, W)[[0, -1], :] = False
    active.reshape(H, W)[:, [0, -1]] = False
    kf = k * w
    dw = (diffusion * w * active).reshape(H, W)
    area = np.ones(h.size)
    eps = 1e-3 * res_m / 600.0
    rng = np.random.default_rng(seed)
    h2 = h.reshape(H, W)
    ai = np.flatnonzero(active)
    wa = w[ai]
    seeds = _flood_seeds(active, W)
    to, mvs = np.empty(h.size, np.int64), np.empty(h.size)
    lap = np.zeros_like(h2)
    for it in range(iterations):
        if jitter_m > 0:
            h[ai] += rng.uniform(-jitter_m, jitter_m, ai.size) * wa
        # Route over a filled copy, cut the real surface: hollows stay hollows (cirques, tarn
        # basins) until the cuts reach back through their rims, instead of filling to plateaus.
        hf = h.copy()
        order, recv, dist = _flood(hf, active, W, eps, seeds)
        _incise(h, order, recv, dist, kf, m, area)
        if talus_deg > 0:
            # (_talus in two parallel halves: the same result; tools/check_kernels.py)
            for _ in range(talus_steps):
                _talus_moves(h, active, W, np.tan(np.radians(talus_deg)) * res_m, talus_rate, to, mvs)
                _talus_apply(h, active, W, to, mvs)
        for _ in range(diffusion_steps if diffusion > 0 else 0):
            _creep(h2, dw, lap)
        if verbose:
            print(f"    stream power {it + 1}/{iterations}", end="\r", flush=True)
    if verbose:
        print()
    return h.reshape(H, W).astype(np.float32), area.reshape(H, W).astype(np.float32)


def range_weight(elev: np.ndarray, land: np.ndarray, fixed: np.ndarray, res_m: float,
                 relief_m: tuple[float, float] = (200.0, 900.0), window_km: float = 20.0) -> np.ndarray:
    """Where the land stands well above the country about it (mountains, not high plains):
    0..1 from the local relief over `window_km`. `fixed` cells (lakes, river channels) stay 0."""
    from scipy import ndimage
    relief = elev - ndimage.minimum_filter(elev, size=int(round(window_km * 1000 / res_m)) | 1)
    t = np.clip((relief - relief_m[0]) / (relief_m[1] - relief_m[0]), 0, 1)
    w = ndimage.gaussian_filter(t * t * (3 - 2 * t), 2.0)
    w[~land | fixed] = 0
    return w.astype(np.float32)


def carve_ranges(elev: np.ndarray, res_m: float, land: np.ndarray, fixed: np.ndarray, opts: dict,
                 seed: int = 1, verbose: bool = True) -> np.ndarray:
    """The atlas pass: carve the ranges, then lift each one back so its crests keep the heights
    the sources give (carving and slumping wear the summits down a little)."""
    from scipy import ndimage
    w = range_weight(elev, land, fixed, res_m)
    out, _ = carve(elev, res_m, w, k=opts.get("k", 0.06), m=opts.get("m", 0.5),
                   iterations=int(opts.get("iterations", 30)), diffusion=opts.get("diffusion", 0.03),
                   diffusion_steps=1, talus_deg=opts.get("talus_deg", 11), talus_steps=int(opts.get("talus_steps", 6)),
                   seed=seed, verbose=verbose)
    lo = ndimage.gaussian_filter(ndimage.minimum_filter(elev, size=int(20_000 / res_m) | 1), 8)
    win = int(opts.get("crest_km", 8) * 1000 / res_m) | 1
    hi0 = ndimage.gaussian_filter(ndimage.maximum_filter(elev, size=win), 4)
    hi1 = ndimage.gaussian_filter(ndimage.maximum_filter(out, size=win), 4)
    lifted = lo + (out - lo) * np.clip((hi0 - lo) / np.maximum(hi1 - lo, 1), 1, opts.get("lift_max", 1.25))
    out = out + (lifted - out) * np.clip(w * 3, 0, 1)
    return np.where(w > 0, out, elev).astype(np.float32)


def find_tarns(elev: np.ndarray, land: np.ndarray, water: np.ndarray, lake: np.ndarray, opts: dict) -> list[dict]:
    """Mountain tarns: the closed hollows the carving left high in the ranges (cirques), filled to
    the lip they spill over, plus the source lakes too small for the atlas's land-cover grid to
    show (the Mirrormere). Each is {"level_m", "cells": [[col, row], ...]} on the terrain grid.

    Only hollows between `min_m` and `max_m` (above it a hollow holds ice, not water), at least
    `min_depth_m` deep and at most `max_cells` across: a large basin would be an invented lake,
    not a tarn."""
    from scipy import ndimage
    H, W = elev.shape
    active = (land & ~water).ravel()
    hf = elev.astype(np.float64).ravel().copy()
    _flood(hf, active.copy(), W, 0.0, _flood_seeds(active, W))
    depth = hf.reshape(H, W) - elev
    lab, n = ndimage.label(depth > 0.5)
    out = []
    if n:
        idx = np.arange(1, n + 1)
        size = ndimage.sum(np.ones_like(depth), lab, idx)
        deep = ndimage.maximum(depth, lab, idx)
        level = ndimage.maximum(hf.reshape(H, W), lab, idx)
        keep = ((deep >= opts.get("min_depth_m", 4)) & (size <= opts.get("max_cells", 30))
                & (level >= opts.get("min_m", 1800)) & (level <= opts.get("max_m", 3400)))
        objs = ndimage.find_objects(lab)
        for i in np.where(keep)[0]:
            sl = objs[i]
            rr, cc = np.nonzero(lab[sl] == i + 1)
            out.append({"level_m": round(float(level[i]), 1),
                        "cells": [[int(c + sl[1].start), int(r + sl[0].start)] for r, c in zip(rr, cc)]})
    # Small source lakes: flat water at their surface.
    lab, n = ndimage.label(lake)
    for i, sl in enumerate(ndimage.find_objects(lab)):
        rr, cc = np.nonzero(lab[sl] == i + 1)
        if 0 < rr.size <= opts.get("max_cells", 30):
            r0, c0 = rr + sl[0].start, cc + sl[1].start
            from .erosion import LAKE_BED_M   # (hold_lakes sank its bed this far below its surface)
            out.append({"level_m": round(float(elev[r0, c0].max()) + LAKE_BED_M, 1), "source": True,
                        "cells": [[int(c), int(r)] for r, c in zip(r0, c0)]})
    return out
