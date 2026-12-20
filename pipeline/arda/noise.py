"""Deterministic fractal noise defined in WORLD coordinates (km).

The same place always gets the same noise, whatever grid it is sampled on.
A 1.2 km continental build and a 38 m regional build of the same area agree,
and the finer one simply adds the smaller octaves. Octaves stop automatically
when they get smaller than the grid can show.

Gradient (Perlin) noise with integer hashing. `fbm` and `ridged` run every octave of a
cell in one compiled, multi-threaded pass (numba): the same arithmetic, in the same order
and precision, as the numpy reference (`perlin`, `_fbm_np`, `_ridged_np`), so they give the
same values bit for bit (tests/test_noise.py) at a small fraction of the time and memory.
The numpy path built two float64 coordinate grids and a dozen full-size temporaries per
octave: on the widest sheet (19.5 M cells) the noise was 270 of terrain.build's 330 s.
"""
from __future__ import annotations

import numpy as np
from numba import njit, prange

MAX_OCTAVES = 18
_M32 = np.uint64(0xFFFFFFFF)


def _hash(ix: np.ndarray, iy: np.ndarray, seed: int) -> np.ndarray:
    """Integer lattice coords -> uint32 hash (numpy, wraps safely in uint64)."""
    h = (ix.astype(np.int64).astype(np.uint64) * np.uint64(374761393)
         + iy.astype(np.int64).astype(np.uint64) * np.uint64(668265263)
         + np.uint64((seed * 2246822519) & 0xFFFFFFFF)) & _M32
    h = ((h ^ (h >> np.uint64(13))) * np.uint64(1274126177)) & _M32
    return h ^ (h >> np.uint64(16))


def _grad_dot(ix, iy, dx, dy, seed):
    h = _hash(ix, iy, seed)
    ang = (h & np.uint64(0xFFFF)).astype(np.float32) * np.float32(2 * np.pi / 65536.0)
    return np.cos(ang) * dx + np.sin(ang) * dy


def _fade(t):
    return t * t * t * (t * (t * 6 - 15) + 10)


def perlin(x: np.ndarray, y: np.ndarray, seed: int) -> np.ndarray:
    """2D gradient noise at world positions (lattice units), roughly in [-1, 1]."""
    x0, y0 = np.floor(x), np.floor(y)
    fx, fy = (x - x0).astype(np.float32), (y - y0).astype(np.float32)
    ix, iy = x0.astype(np.int64), y0.astype(np.int64)
    n00 = _grad_dot(ix, iy, fx, fy, seed)
    n10 = _grad_dot(ix + 1, iy, fx - 1, fy, seed)
    n01 = _grad_dot(ix, iy + 1, fx, fy - 1, seed)
    n11 = _grad_dot(ix + 1, iy + 1, fx - 1, fy - 1, seed)
    u, v = _fade(fx), _fade(fy)
    nx0 = n00 + u * (n10 - n00)
    nx1 = n01 + u * (n11 - n01)
    return ((nx0 + v * (nx1 - nx0)) * np.float32(1.41)).astype(np.float32)


def _coords_km(grid):
    xs, ys = grid.px_centres_xy()
    return np.meshgrid(xs / 1000.0, ys / 1000.0)


def _octave_count(grid, cell_km: float, octaves: int | None, min_px: float) -> int:
    px_km = grid.res / 1000.0
    auto = int(np.floor(np.log2(max(cell_km / (min_px * px_km), 1.0)))) + 1
    return max(1, min(auto if octaves is None else min(octaves, auto), MAX_OCTAVES))


_ROT = [(np.cos(a), np.sin(a)) for a in np.linspace(0.0, 2.4, MAX_OCTAVES)]


def _octave_xy(X, Y, cell_km, k):
    """Rotate each octave a little so lattice axes don't line up between octaves."""
    c, s = _ROT[k]
    return (X * c - Y * s) / cell_km, (X * s + Y * c) / cell_km


# The gradient of a lattice point is one of 65,536 angles (its hash's low 16 bits): its cosine and sine come from a
# table made by numpy's own float32 cos and sin, so the compiled path reads exactly the values the numpy path computes.
_ANG = (np.arange(65536, dtype=np.uint64) & np.uint64(0xFFFF)).astype(np.float32) * np.float32(2 * np.pi / 65536.0)
_COS, _SIN = np.cos(_ANG), np.sin(_ANG)
_F = np.float32


@njit(inline="always")
def _hash1(ix, iy, sc):
    h = (np.uint64(ix) * np.uint64(374761393) + np.uint64(iy) * np.uint64(668265263) + sc) & np.uint64(0xFFFFFFFF)
    h = ((h ^ (h >> np.uint64(13))) * np.uint64(1274126177)) & np.uint64(0xFFFFFFFF)
    return (h ^ (h >> np.uint64(16))) & np.uint64(0xFFFF)


@njit(inline="always")
def _perlin1(x, y, sc, cos_t, sin_t):
    x0, y0 = np.floor(x), np.floor(y)
    fx, fy = np.float32(x - x0), np.float32(y - y0)
    ix, iy = np.int64(x0), np.int64(y0)
    one = np.float32(1.0)
    h = _hash1(ix, iy, sc)
    n00 = cos_t[h] * fx + sin_t[h] * fy
    h = _hash1(ix + 1, iy, sc)
    n10 = cos_t[h] * (fx - one) + sin_t[h] * fy
    h = _hash1(ix, iy + 1, sc)
    n01 = cos_t[h] * fx + sin_t[h] * (fy - one)
    h = _hash1(ix + 1, iy + 1, sc)
    n11 = cos_t[h] * (fx - one) + sin_t[h] * (fy - one)
    f6, f15, f10 = np.float32(6.0), np.float32(15.0), np.float32(10.0)
    u = fx * fx * fx * (fx * (fx * f6 - f15) + f10)
    v = fy * fy * fy * (fy * (fy * f6 - f15) + f10)
    nx0 = n00 + u * (n10 - n00)
    nx1 = n01 + u * (n11 - n01)
    return (nx0 + v * (nx1 - nx0)) * np.float32(1.41)


@njit(parallel=True, cache=True)
def _octaves(xs, ys, cs, ss, cells, scs, amps, ridged, cos_t, sin_t, out):
    """Sum the octaves at every cell (out is zeroed float32). xs, ys: cell centres in km."""
    H, W, n = ys.size, xs.size, cs.size
    one, k16 = np.float32(1.0), np.float32(1.6)
    zero = np.float32(0.0)
    for r in prange(H):
        Y = ys[r]
        for c in range(W):
            X = xs[c]
            total = zero
            weight = one
            for k in range(n):
                x = (X * cs[k] - Y * ss[k]) / cells[k]
                y = (X * ss[k] + Y * cs[k]) / cells[k]
                p = _perlin1(x, y, scs[k], cos_t, sin_t)
                if ridged:
                    q = one - abs(p)
                    q = q * q * weight
                    weight = min(max(q * k16, zero), one)
                    total += amps[k] * q
                else:
                    total += amps[k] * p
            out[r, c] = total
    return out


def _run(grid, cell_km, n, persistence, seeds, ridged):
    xs, ys = grid.px_centres_xy()
    cs = np.array([_ROT[k][0] for k in range(n)], np.float64)
    ss = np.array([_ROT[k][1] for k in range(n)], np.float64)
    cells, amps, amp, cell = [], [], 1.0, float(cell_km)
    for _ in range(n):
        cells.append(cell)
        amps.append(np.float32(amp))
        amp *= persistence
        cell /= 2.0
    scs = np.array([(s * 2246822519) & 0xFFFFFFFF for s in seeds], np.uint64)
    out = np.zeros(grid.shape, np.float32)
    return _octaves(xs / 1000.0, ys / 1000.0, cs, ss, np.array(cells), scs, np.array(amps, np.float32), ridged,
                    _COS, _SIN, out)


def fbm(grid, cell_km: float, octaves: int | None = None, persistence: float = 0.5,
        seed: int = 0, min_px: float = 2.0) -> np.ndarray:
    """Fractal Brownian motion, roughly in [-1, 1].

    Normalised as if all MAX_OCTAVES were present, so coarse and fine grids
    produce the same values at the same place (fine grids just add detail)."""
    n = _octave_count(grid, cell_km, octaves, min_px)
    total = _run(grid, cell_km, n, persistence, [seed * 131 + k for k in range(n)], False)
    norm = (1 - persistence ** MAX_OCTAVES) / (1 - persistence)
    return total / np.float32(norm)


def ridged(grid, cell_km: float, octaves: int | None = None, seed: int = 0,
           min_px: float = 2.0) -> np.ndarray:
    """Ridged multifractal in [0, 1]: sharp crests, like eroded mountain ridges."""
    n = _octave_count(grid, cell_km, octaves, min_px)
    total = _run(grid, cell_km, n, 0.5, [seed * 131 + 7 + k for k in range(n)], True)
    norm = (1 - 0.5 ** MAX_OCTAVES) / 0.5
    return total / np.float32(norm)


# ------------------------------------------------------------- numpy reference (tests/test_noise.py)
def _fbm_np(grid, cell_km: float, octaves: int | None = None, persistence: float = 0.5,
            seed: int = 0, min_px: float = 2.0) -> np.ndarray:
    """Fractal Brownian motion, roughly in [-1, 1].

    Normalised as if all MAX_OCTAVES were present, so coarse and fine grids
    produce the same values at the same place (fine grids just add detail)."""
    X, Y = _coords_km(grid)
    n = _octave_count(grid, cell_km, octaves, min_px)
    total = np.zeros(X.shape, dtype=np.float32)
    amp, cell = 1.0, float(cell_km)
    for k in range(n):
        x, y = _octave_xy(X, Y, cell, k)
        total += np.float32(amp) * perlin(x, y, seed * 131 + k)
        amp *= persistence
        cell /= 2.0
    norm = (1 - persistence ** MAX_OCTAVES) / (1 - persistence)
    return total / np.float32(norm)


def _ridged_np(grid, cell_km: float, octaves: int | None = None, seed: int = 0,
               min_px: float = 2.0) -> np.ndarray:
    X, Y = _coords_km(grid)
    n = _octave_count(grid, cell_km, octaves, min_px)
    total = np.zeros(X.shape, dtype=np.float32)
    weight = np.ones(X.shape, dtype=np.float32)
    amp, cell = 1.0, float(cell_km)
    for k in range(n):
        x, y = _octave_xy(X, Y, cell, k)
        r = 1.0 - np.abs(perlin(x, y, seed * 131 + 7 + k))
        r = r * r * weight
        weight = np.clip(r * 1.6, 0.0, 1.0)
        total += np.float32(amp) * r
        amp *= 0.5
        cell /= 2.0
    norm = (1 - 0.5 ** MAX_OCTAVES) / 0.5
    return total / np.float32(norm)
