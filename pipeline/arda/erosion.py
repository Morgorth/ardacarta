"""Hydraulic erosion by simulated rain droplets (vectorised with numpy).

Each droplet starts at a random spot, runs downhill with some inertia, and
picks up sediment while it is fast and on a slope, dropping it where it slows
or climbs. Hundreds of thousands of droplets run in parallel per batch.
Seeded, so the result is deterministic.

Heights are handled in "pixel units" (metres / resolution), so slope equals
the per-step height change whatever the grid resolution. `strength` scales
how much material each droplet can move.
"""
from __future__ import annotations

import numpy as np


def hydraulic(elev: np.ndarray, res_m: float, mask: np.ndarray | None = None, droplets_per_px: float = 0.6,
              seed: int = 1, batch: int = 250_000, lifetime: int = 56, inertia: float = 0.12,
              capacity: float = 4.0, strength: float = 0.012, erode: float = 0.35, deposit: float = 0.2,
              evaporate: float = 0.02, gravity: float = 6.0, min_slope: float = 0.01,
              verbose: bool = True) -> np.ndarray:
    H, W = elev.shape
    h = (elev.astype(np.float64) / res_m).ravel().copy()
    rng = np.random.default_rng(seed)
    total = int(H * W * droplets_per_px)
    # Spawn droplets only where erosion is allowed (land, not lakes).
    spawn = np.flatnonzero(mask.ravel()) if mask is not None else None
    # 3x3 erosion brush (weights sum to 1) to avoid pitting.
    brush = [(-1, -1, .0625), (0, -1, .125), (1, -1, .0625), (-1, 0, .125), (0, 0, .25), (1, 0, .125),
             (-1, 1, .0625), (0, 1, .125), (1, 1, .0625)]
    for start in range(0, total, batch):
        n = min(batch, total - start)
        if spawn is not None:
            pick = spawn[rng.integers(0, spawn.size, n)]
            x = (pick % W) + rng.uniform(0, 1, n)
            y = (pick // W) + rng.uniform(0, 1, n)
            x, y = np.clip(x, 1, W - 2.01), np.clip(y, 1, H - 2.01)
        else:
            x, y = rng.uniform(1, W - 2.01, n), rng.uniform(1, H - 2.01, n)
        dx, dy = np.zeros(n), np.zeros(n)
        v, w, s = np.ones(n), np.ones(n), np.zeros(n)
        alive = np.arange(n)
        for _ in range(lifetime):
            if alive.size == 0:
                break
            xi, yi = x[alive], y[alive]
            ix, iy = xi.astype(np.int64), yi.astype(np.int64)
            fx, fy = xi - ix, yi - iy
            i00 = iy * W + ix
            h00, h10, h01, h11 = h[i00], h[i00 + 1], h[i00 + W], h[i00 + W + 1]
            gx = (h10 - h00) * (1 - fy) + (h11 - h01) * fy
            gy = (h01 - h00) * (1 - fx) + (h11 - h10) * fx
            hcur = h00 * (1 - fx) * (1 - fy) + h10 * fx * (1 - fy) + h01 * (1 - fx) * fy + h11 * fx * fy
            ndx = dx[alive] * inertia - gx * (1 - inertia)
            ndy = dy[alive] * inertia - gy * (1 - inertia)
            L = np.hypot(ndx, ndy)
            flat = L < 1e-9
            if flat.any():
                a = rng.uniform(0, 2 * np.pi, flat.sum())
                ndx[flat], ndy[flat], L[flat] = np.cos(a), np.sin(a), 1.0
            ndx /= L
            ndy /= L
            nx, ny = xi + ndx, yi + ndy
            out = (nx < 1) | (nx >= W - 2.01) | (ny < 1) | (ny >= H - 2.01)
            jx, jy = np.clip(nx, 1, W - 2.01), np.clip(ny, 1, H - 2.01)
            jix, jiy = jx.astype(np.int64), jy.astype(np.int64)
            gfx, gfy = jx - jix, jy - jiy
            j00 = jiy * W + jix
            hnew = (h[j00] * (1 - gfx) * (1 - gfy) + h[j00 + 1] * gfx * (1 - gfy)
                    + h[j00 + W] * (1 - gfx) * gfy + h[j00 + W + 1] * gfx * gfy)
            dh = hnew - hcur
            sed, vel, wat = s[alive], v[alive], w[alive]
            cap = np.maximum(-dh, min_slope) * vel * wat * capacity * strength
            dep = (sed > cap) | (dh > 0)
            amt_dep = np.where(dh > 0, np.minimum(dh, sed), (sed - cap) * deposit)
            amt_ero = np.minimum((cap - sed) * erode, np.maximum(-dh, 0))
            amt_dep = np.where(dep & ~out, np.maximum(amt_dep, 0), 0.0)
            amt_ero = np.where(~dep & ~out, np.maximum(amt_ero, 0), 0.0)
            s[alive] = sed - amt_dep + amt_ero
            # Deposit bilinearly at the 4 corners; erode with the 3x3 brush.
            idx = [i00, i00 + 1, i00 + W, i00 + W + 1]
            wts = [amt_dep * (1 - fx) * (1 - fy), amt_dep * fx * (1 - fy), amt_dep * (1 - fx) * fy, amt_dep * fx * fy]
            cx = np.clip(np.rint(xi).astype(np.int64), 1, W - 2)
            cy = np.clip(np.rint(yi).astype(np.int64), 1, H - 2)
            for ox, oy, bw in brush:
                idx.append((cy + oy) * W + (cx + ox))
                wts.append(-amt_ero * bw)
            h += np.bincount(np.concatenate(idx), np.concatenate(wts), minlength=H * W)
            v[alive] = np.sqrt(np.maximum(vel * vel - dh * gravity, 0.0))
            w[alive] = wat * (1 - evaporate)
            x[alive], y[alive], dx[alive], dy[alive] = nx, ny, ndx, ndy
            alive = alive[~out & (w[alive] > 0.05)]
        if verbose:
            done = min(start + batch, total)
            print(f"    erosion {done / total:5.0%}", end="\r", flush=True)
    if verbose:
        print()
    out = (h.reshape(H, W) * res_m).astype(np.float32)
    if mask is not None:
        out = np.where(mask, out, elev)
    return out


# A small lake's bed lies this far below its surface (and its surface is its bed + this): deep enough
# that the close-up ground relief (terrain-cdlod.js detailHeight) never pokes through its water.
SMALL_LAKE_CELLS = 60
LAKE_BED_M = 15.0


def hold_lakes(elev: np.ndarray, lake: np.ndarray, river: np.ndarray, land: np.ndarray, sill_m: float = 3.0) -> np.ndarray:
    """A lake holds its water: no shore cell lies below its surface. Its level is set from the raw
    terrain, so where the carving has since cut its dale down around it, a lake would stand perched
    above its own shore: it settles to the shore's low tenth percentile instead. Then a one-cell
    sill `sill_m` above the surface is raised where the shore is still lower (a lake drawn on
    sloping ground); river channels (the outlet) stay open."""
    from scipy import ndimage
    out = elev.copy()
    lab, n = ndimage.label(lake)
    for i, sl in enumerate(ndimage.find_objects(lab)):
        sl = tuple(slice(max(s.start - 1, 0), s.stop + 1) for s in sl)
        m = lab[sl] == i + 1
        level = float(out[sl][m].max())
        ring = ndimage.binary_dilation(m, structure=np.ones((3, 3), bool)) & ~m & land[sl] & ~river[sl] & ~lake[sl]
        sub = out[sl]
        if ring.any():
            low = float(np.percentile(sub[ring], 10))
            if low < level - sill_m:
                level = low
                sub[m] = level
        sub[ring] = np.maximum(sub[ring], level + sill_m)
        if m.sum() <= SMALL_LAKE_CELLS:
            sub[m] = level - LAKE_BED_M
    return out
