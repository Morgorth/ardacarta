"""Check that the pipeline's compiled kernels give the same numbers as their numpy references, bit for bit.

    python tools/check_kernels.py

The terrain's noise (pipeline/arda/noise.py), the droplet erosion (erosion.py) and the carving's slope slump and creep
(streampower.py) run as compiled, multi-threaded loops (numba) since 20 December 2026: the same arithmetic, in the same
order and precision, as the numpy code they replaced, kept beside them as the reference. Any map built before is
therefore built again the same. This runs both on small grids and fails on the first difference. A few seconds, most
of it compiling.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pipeline.arda import erosion, noise, streampower  # noqa: E402
from pipeline.arda.grid import domain_grid  # noqa: E402

failed = 0


def same(name, a, b):
    global failed
    ok = a.dtype == b.dtype and a.shape == b.shape and np.array_equal(a, b)
    if not ok:
        failed += 1
        n = int((a != b).sum()) if a.shape == b.shape else -1
        print(f"DIFFERS {name}: {n} cells")
    return ok


def main() -> int:
    g = domain_grid(7)
    # (windows east and west of the origin: the lattice's negative coordinates too)
    grids = [g.window(2000, 2240, 1500, 1820), g.window(0, 120, 0, 200), g.window(5000, 5100, 7000, 7300), domain_grid(4)]
    n = 0
    for w in grids:
        for args in [(45.0, 5, 0.55, 8), (250.0, 6, 0.55, 1), (18.0, None, 0.55, 4), (4.0, None, 0.6, 22),
                     (70.0, None, 0.6, 12), (350.0, 3, 0.5, 103)]:
            n += same(f"fbm{args} on {w.shape}", noise._fbm_np(w, *args), noise.fbm(w, *args))
        for args in [(60.0, None, 2), (3.0, None, 18), (8.4, None, 24)]:
            n += same(f"ridged{args} on {w.shape}", noise._ridged_np(w, *args), noise.ridged(w, *args))

    # A land with mountains, valleys and sea (the noise itself), to erode and to carve.
    w = g.window(2600, 2900, 3000, 3400)
    elev = (noise.fbm(w, 60.0, None, 0.55, 5) * 2600 + noise.ridged(w, 12.0, None, 9) * 3000 - 300).astype(np.float32)
    land = elev > 0
    for kw in [dict(droplets_per_px=0.5, strength=0.05, batch=30_000), dict(droplets_per_px=0.3, strength=0.012, batch=7_000)]:
        a = erosion._hydraulic_np(elev, w.res, mask=land, seed=3, verbose=False, **kw)
        b = erosion.hydraulic(elev, w.res, mask=land, seed=3, verbose=False, **kw)
        n += same(f"hydraulic {kw}", a, b)

    # The slope slump: the old single loop against its two parallel halves, over a few passes.
    H, W = elev.shape
    weight = streampower.range_weight(elev, land, np.zeros_like(land), w.res, (100.0, 600.0), 8.0).ravel().astype(np.float64)
    active = weight > 0
    active.reshape(H, W)[[0, -1], :] = False
    active.reshape(H, W)[:, [0, -1]] = False
    h1 = elev.astype(np.float64).ravel().copy()
    h2 = h1.copy()
    rise = np.tan(np.radians(11)) * w.res
    delta, to, mv = np.zeros(h1.size), np.empty(h1.size, np.int64), np.empty(h1.size)
    for _ in range(6):
        streampower._talus(h1, active, W, rise, 0.5, delta)
        streampower._talus_moves(h2, active, W, rise, 0.5, to, mv)
        streampower._talus_apply(h2, active, W, to, mv)
    n += same("talus", h1, h2)
    # The creep: numpy's laplacian against the loop.
    a2 = elev.astype(np.float64).copy()
    b2 = a2.copy()
    dw = (0.03 * weight * active).reshape(H, W)
    lap = np.zeros_like(b2)
    for _ in range(3):
        la = np.zeros_like(a2)
        la[1:-1, 1:-1] = (a2[:-2, 1:-1] + a2[2:, 1:-1] + a2[1:-1, :-2] + a2[1:-1, 2:]) - 4 * a2[1:-1, 1:-1]
        a2 += dw * la
        streampower._creep(b2, dw, lap)
    n += same("creep", a2, b2)

    print(f"{n} the same, {failed} differ")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
