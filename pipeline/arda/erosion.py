"""Hydraulic erosion by simulated rain droplets (vectorised with numpy).

Each droplet starts at a random spot, runs downhill with some inertia, and
picks up sediment while it is fast and on a slope, dropping it where it slows
or climbs. Hundreds of thousands of droplets run in parallel per batch.
Seeded, so the result is deterministic.

`hydraulic` runs each step of a batch in compiled, multi-threaded kernels (numba): every
droplet reads the land as it was at the start of the step, then their cuts and deposits are
summed in the same order as the numpy reference (`_hydraulic_np`, one np.bincount over the
whole grid per step), so the two give the same land bit for bit (tools/check_kernels.py).
The reference took ~7 minutes on the widest sheet; most of it was a full-grid array made and
added at every step for a few hundred thousand droplets' worth of change.

Heights are handled in "pixel units" (metres / resolution), so slope equals
the per-step height change whatever the grid resolution. `strength` scales
how much material each droplet can move.
"""
from __future__ import annotations

import numpy as np
from numba import njit, prange

_BRUSH = np.array([(-1, -1, .0625), (0, -1, .125), (1, -1, .0625), (-1, 0, .125), (0, 0, .25), (1, 0, .125),
                   (-1, 1, .0625), (0, 1, .125), (1, 1, .0625)])


@njit(parallel=True, cache=True)
def _drop_dir(h, W, x, y, dx, dy, alive, inertia, ndx, ndy, L, hcur):
    """Each living droplet's new heading (not yet normalised), its length, and the height under it."""
    for t in prange(alive.size):
        a = alive[t]
        xi, yi = x[a], y[a]
        ix, iy = np.int64(xi), np.int64(yi)
        fx, fy = xi - ix, yi - iy
        i00 = iy * W + ix
        h00, h10, h01, h11 = h[i00], h[i00 + 1], h[i00 + W], h[i00 + W + 1]
        gx = (h10 - h00) * (1 - fy) + (h11 - h01) * fy
        gy = (h01 - h00) * (1 - fx) + (h11 - h10) * fx
        hcur[t] = h00 * (1 - fx) * (1 - fy) + h10 * fx * (1 - fy) + h01 * (1 - fx) * fy + h11 * fx * fy
        a_ = dx[a] * inertia - gx * (1 - inertia)
        b_ = dy[a] * inertia - gy * (1 - inertia)
        ndx[t], ndy[t] = a_, b_
        L[t] = np.hypot(a_, b_)


@njit(parallel=True, cache=True)
def _drop_move(h, W, H, x, y, dx, dy, s, v, w, alive, ndx, ndy, L, hcur, capacity, strength, erode, deposit,
               evaporate_keep, gravity, min_slope, idx, wts, keep):
    """Move each living droplet one cell along its heading; the cells it cuts or fills and by how much go to
    idx/wts in np.bincount's order (13 lists of n: four deposit corners, then the 3x3 erosion brush)."""
    n = alive.size
    for t in prange(n):
        a = alive[t]
        xi, yi = x[a], y[a]
        ix, iy = np.int64(xi), np.int64(yi)
        fx, fy = xi - ix, yi - iy
        i00 = iy * W + ix
        ux, uy = ndx[t] / L[t], ndy[t] / L[t]
        nx, ny = xi + ux, yi + uy
        out = (nx < 1) | (nx >= W - 2.01) | (ny < 1) | (ny >= H - 2.01)
        jx = min(max(nx, 1.0), W - 2.01)
        jy = min(max(ny, 1.0), H - 2.01)
        jix, jiy = np.int64(jx), np.int64(jy)
        gfx, gfy = jx - jix, jy - jiy
        j00 = jiy * W + jix
        hnew = (h[j00] * (1 - gfx) * (1 - gfy) + h[j00 + 1] * gfx * (1 - gfy)
                + h[j00 + W] * (1 - gfx) * gfy + h[j00 + W + 1] * gfx * gfy)
        dh = hnew - hcur[t]
        sed, vel, wat = s[a], v[a], w[a]
        cap = max(-dh, min_slope) * vel * wat * capacity * strength
        dep = (sed > cap) | (dh > 0)
        amt_dep = min(dh, sed) if dh > 0 else (sed - cap) * deposit
        amt_ero = min((cap - sed) * erode, max(-dh, 0.0))
        amt_dep = max(amt_dep, 0.0) if (dep and not out) else 0.0
        amt_ero = max(amt_ero, 0.0) if (not dep and not out) else 0.0
        s[a] = sed - amt_dep + amt_ero
        idx[t], wts[t] = i00, amt_dep * (1 - fx) * (1 - fy)
        idx[n + t], wts[n + t] = i00 + 1, amt_dep * fx * (1 - fy)
        idx[2 * n + t], wts[2 * n + t] = i00 + W, amt_dep * (1 - fx) * fy
        idx[3 * n + t], wts[3 * n + t] = i00 + W + 1, amt_dep * fx * fy
        cx = min(max(np.int64(np.rint(xi)), 1), W - 2)
        cy = min(max(np.int64(np.rint(yi)), 1), H - 2)
        for k in range(9):
            idx[(4 + k) * n + t] = (cy + np.int64(_BRUSH[k, 1])) * W + (cx + np.int64(_BRUSH[k, 0]))
            wts[(4 + k) * n + t] = -amt_ero * _BRUSH[k, 2]
        v[a] = np.sqrt(max(vel * vel - dh * gravity, 0.0))
        w[a] = wat * evaporate_keep
        x[a], y[a], dx[a], dy[a] = nx, ny, ux, uy
        keep[t] = (not out) and (w[a] > 0.05)


@njit(parallel=True, cache=True)
def _scatter(h, idx, wts, acc, touched, sidx, swts, bands, chunks):
    """h += np.bincount(idx, wts, minlength=h.size), each cell's sum taken in the same order (the order of idx).

    The writes are spread over the whole grid, and one thread doing them was nine tenths of the erosion's time. So
    they are first sorted by band of the grid (a stable counting sort: within a band they keep idx's order), then
    each band is summed by its own thread."""
    n, N = idx.size, h.size
    per = (N + bands - 1) // bands
    step = (n + chunks - 1) // chunks
    count = np.zeros((chunks, bands), np.int64)
    for c in prange(chunks):
        for q in range(c * step, min(n, (c + 1) * step)):
            count[c, idx[q] // per] += 1
    start = np.zeros(bands + 1, np.int64)
    for b in range(bands):
        tot = 0
        for c in range(chunks):
            k = count[c, b]
            count[c, b] = start[b] + tot
            tot += k
        start[b + 1] = start[b] + tot
    for c in prange(chunks):
        for q in range(c * step, min(n, (c + 1) * step)):
            b = idx[q] // per
            at = count[c, b]
            sidx[at], swts[at] = idx[q], wts[q]
            count[c, b] = at + 1
    for b in prange(bands):
        for q in range(start[b], start[b + 1]):
            i = sidx[q]
            if not touched[i]:
                touched[i] = True
                acc[i] = 0.0
            acc[i] += swts[q]
        for q in range(start[b], start[b + 1]):
            i = sidx[q]
            if touched[i]:
                h[i] += acc[i]
                touched[i] = False


def hydraulic(elev: np.ndarray, res_m: float, mask: np.ndarray | None = None, droplets_per_px: float = 0.6,
              seed: int = 1, batch: int = 250_000, lifetime: int = 56, inertia: float = 0.12,
              capacity: float = 4.0, strength: float = 0.012, erode: float = 0.35, deposit: float = 0.2,
              evaporate: float = 0.02, gravity: float = 6.0, min_slope: float = 0.01,
              verbose: bool = True) -> np.ndarray:
    H, W = elev.shape
    h = (elev.astype(np.float64) / res_m).ravel().copy()
    rng = np.random.default_rng(seed)
    total = int(H * W * droplets_per_px)
    spawn = np.flatnonzero(mask.ravel()) if mask is not None else None
    acc = np.zeros(H * W)
    touched = np.zeros(H * W, bool)
    keep_w = 1 - evaporate
    for start in range(0, total, batch):
        n = min(batch, total - start)
        # (the random numbers drawn exactly as the reference draws them, so both see the same droplets)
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
        ndx, ndy, L, hcur = np.empty(n), np.empty(n), np.empty(n), np.empty(n)
        idx, wts, keep = np.empty(13 * n, np.int64), np.empty(13 * n), np.empty(n, bool)
        sidx, swts = np.empty(13 * n, np.int64), np.empty(13 * n)
        for _ in range(lifetime):
            m = alive.size
            if m == 0:
                break
            _drop_dir(h, W, x, y, dx, dy, alive, inertia, ndx[:m], ndy[:m], L[:m], hcur[:m])
            flat = L[:m] < 1e-9
            if flat.any():
                a = rng.uniform(0, 2 * np.pi, flat.sum())
                ndx[:m][flat], ndy[:m][flat], L[:m][flat] = np.cos(a), np.sin(a), 1.0
            _drop_move(h, W, H, x, y, dx, dy, s, v, w, alive, ndx[:m], ndy[:m], L[:m], hcur[:m], capacity, strength,
                       erode, deposit, keep_w, gravity, min_slope, idx[:13 * m], wts[:13 * m], keep[:m])
            _scatter(h, idx[:13 * m], wts[:13 * m], acc, touched, sidx, swts, 512, 256)
            alive = alive[keep[:m]]
        if verbose:
            done = min(start + batch, total)
            print(f"    erosion {done / total:5.0%}", end="\r", flush=True)
    if verbose:
        print()
    out = (h.reshape(H, W) * res_m).astype(np.float32)
    if mask is not None:
        out = np.where(mask, out, elev)
    return out


def _hydraulic_np(elev: np.ndarray, res_m: float, mask: np.ndarray | None = None, droplets_per_px: float = 0.6,
                  seed: int = 1, batch: int = 250_000, lifetime: int = 56, inertia: float = 0.12,
                  capacity: float = 4.0, strength: float = 0.012, erode: float = 0.35, deposit: float = 0.2,
                  evaporate: float = 0.02, gravity: float = 6.0, min_slope: float = 0.01,
                  verbose: bool = True) -> np.ndarray:
    """The numpy reference for `hydraulic` (tools/check_kernels.py)."""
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
