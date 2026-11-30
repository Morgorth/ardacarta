"""Aerial terrain texture sets for the Ardacarta atlas (campaign map).

    python -I tools/textures/make_terrain_textures.py [--only id1,id2] [--preview sheet.png]

Every set is seamlessly tileable (periodic spectral noise, periodic Voronoi with
wrap-around distances, warps sampled with wrap) and deterministic (fixed seeds).
Seen from high above: forest canopy, field patchworks, crags, dunes. Each repeat
covers `tile_km` kilometres.

Per set, in client/src/assets/textures/terrain/:
  <id>_albedo.webp   sRGB colour, 1024 x 1024
  <id>_normal.webp   tangent-space normal, OpenGL convention (+Y = image up), from a height field
  <id>_rough.webp    linear roughness, greyscale
and catalog.json listing them.

Albedos are natural but fairly neutral; the atlas shader tints them with the
regional colour map. Average sRGB brightness sits around 0.4-0.55 (snow and sand brighter).
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage
from scipy.spatial import cKDTree

N = 1024
ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "client" / "src" / "assets" / "textures" / "terrain"

# ----------------------------------------------------------------- noise kit
_RC = None


def coords(n=N):
    """Pixel-centre coordinates (x = column, y = row)."""
    global _RC
    if _RC is None or _RC[0].shape[0] != n:
        r, c = np.mgrid[0:n, 0:n].astype(np.float32)
        _RC = (c + 0.5, r + 0.5)
    return _RC


def spectral(seed, beta=2.0, kmin=1.0, kmax=None, aniso=None, n=N):
    """Periodic noise with power ~ k^-beta, band-limited to [kmin, kmax] cycles per tile.
    aniso=(angle, ratio): features elongated along `angle`. Returns zero-mean, unit-std."""
    w = np.random.default_rng(seed).standard_normal((n, n))
    F = np.fft.fft2(w)
    f = np.fft.fftfreq(n) * n
    KX, KY = f[None, :], f[:, None]
    if aniso:
        a, ratio = aniso
        u = KX * math.cos(a) + KY * math.sin(a)          # along the features
        v = -KX * math.sin(a) + KY * math.cos(a)
        K = np.sqrt((u * ratio) ** 2 + v ** 2)
    else:
        K = np.sqrt(KX ** 2 + KY ** 2)
    amp = np.zeros_like(K)
    ok = K > 0
    amp[ok] = K[ok] ** (-beta / 2.0)
    amp[K < kmin] = 0
    if kmax is not None:
        amp *= np.clip((kmax * 1.25 - K) / (kmax * 0.25), 0, 1)   # soft upper cut
    out = np.real(np.fft.ifft2(F * amp))
    out -= out.mean()
    return (out / (out.std() + 1e-9)).astype(np.float32)


def band(seed, f, width=1.6, n=N):
    """Smooth noise with features around `f` cycles per tile (white noise in a band)."""
    return spectral(seed, beta=0.0, kmin=f / width, kmax=f * width, n=n)


def ridged(seed, f0, octaves=5, warp=0.0, gain=0.5, n=N):
    """Ridged multifractal from periodic bands: sharp crests, branching valleys."""
    x, y = coords(n)
    if warp:
        wx = band(seed + 900, f0 * 0.7) * warp
        wy = band(seed + 901, f0 * 0.7) * warp
    total = np.zeros((n, n), np.float32)
    weight = np.ones((n, n), np.float32)
    amp, norm, f = 1.0, 0.0, f0
    for o in range(octaves):
        b = band(seed + o * 17, f)
        if warp:
            b = sample(b, wx, wy)
        r = 1.0 - np.abs(b) / 2.2
        r = np.clip(r, 0, 1) ** 2 * weight
        weight = np.clip(r * 1.8, 0, 1)
        total += amp * r
        norm += amp
        amp *= gain
        f *= 2
    return total / norm


def sample(f, dx, dy):
    """Sample a periodic field at (x + dx, y + dy), wrapping around."""
    n = f.shape[0]
    r, c = np.mgrid[0:n, 0:n].astype(np.float32)
    return ndimage.map_coordinates(f, [r + dy, c + dx], order=1, mode="grid-wrap").astype(np.float32)


def scatter(seed, spacing, jitter=0.45, n=N):
    """Jittered-grid points on the torus (even, natural spacing)."""
    g = int(round(n / spacing))
    s = n / g
    rng = np.random.default_rng(seed)
    gx, gy = np.meshgrid(np.arange(g), np.arange(g))
    px = (gx.ravel() + 0.5 + rng.uniform(-jitter, jitter, g * g)) * s
    py = (gy.ravel() + 0.5 + rng.uniform(-jitter, jitter, g * g)) * s
    return np.stack([px % n, py % n], 1)


def nearest(points, k=1, qx=None, qy=None, scale=(1.0, 1.0), n=N):
    """Periodic nearest-neighbour query. Returns distances (n, n, k), indices (n, n, k),
    and wrapped offsets from each pixel to its k seeds: dx, dy (n, n, k)."""
    sx, sy = scale
    x, y = coords(n)
    qx = x if qx is None else qx % n
    qy = y if qy is None else qy % n
    tree = cKDTree(np.stack([points[:, 0] * sx, points[:, 1] * sy], 1) % [n * sx, n * sy], boxsize=[n * sx, n * sy])
    d, i = tree.query(np.stack([qx.ravel() * sx, qy.ravel() * sy], 1), k=k, workers=-1)
    d = d.reshape(n, n, k) if k > 1 else d.reshape(n, n, 1)
    i = i.reshape(n, n, k) if k > 1 else i.reshape(n, n, 1)
    dx = (qx[..., None] - points[i, 0] + n / 2) % n - n / 2
    dy = (qy[..., None] - points[i, 1] + n / 2) % n - n / 2
    return d.astype(np.float32), i, dx.astype(np.float32), dy.astype(np.float32)


def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    t = np.asarray(t, np.float32)
    colourish = lambda v: np.ndim(v) in (1, 3)   # an RGB triple or an RGB image
    if t.ndim == 2 and (colourish(a) or colourish(b)):
        t = t[..., None]
    return a * (1 - t) + b * t


def hexc(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], np.float32)


def cavity(h, sigma=3.0):
    """Positive in hollows, negative on crests (for baked occlusion and dust)."""
    return ndimage.gaussian_filter(h, sigma, mode="wrap") - h


def blur(a, s):
    if a.ndim == 3:
        return np.stack([ndimage.gaussian_filter(a[..., i], s, mode="wrap") for i in range(a.shape[2])], -1)
    return ndimage.gaussian_filter(a, s, mode="wrap")


# ---------------------------------------------------------------- texture sets
def canopy_broadleaf(seed):
    pts = scatter(seed, 10.0, 0.48)
    clump = spectral(seed + 1, beta=3.2, kmin=1, kmax=48)
    pts = pts[sample_at(clump, pts) > -1.45]                       # a few small clearings
    rng = np.random.default_rng(seed + 2)
    rad = rng.uniform(4.0, 8.0, len(pts)).astype(np.float32)
    d, i, dx, dy = nearest(pts, k=4)
    r = rad[i]
    dome = np.sqrt(np.clip(1 - (d / r) ** 2, 0, 1)) * r            # overlapping crowns
    k = np.argmax(dome, axis=2)
    h_crown = np.take_along_axis(dome, k[..., None], 2)[..., 0]
    tree = np.take_along_axis(i, k[..., None], 2)[..., 0]
    leaf = band(seed + 3, 170, 2.0) * 0.5 + band(seed + 4, 90) * 0.35
    h = h_crown + leaf * (h_crown > 0.3) + spectral(seed + 5, 2.6, 1, 60) * 0.8
    # Groves of similar trees: tone follows a smooth field plus per-tree jitter.
    grove = smooth(-1.2, 1.2, sample_at(spectral(seed + 6, 2.8, 2, 40), pts))
    base = hexc("#4b6a30") * (1 - grove[:, None]) + hexc("#6f8a3f") * grove[:, None]
    base = base * rng.uniform(0.82, 1.15, len(pts))[:, None]
    odd = rng.uniform(0, 1, len(pts)) < 0.08                         # a few yellower crowns
    base[odd] = base[odd] * np.array([1.12, 1.05, 0.7])
    base = base[tree]
    top = np.clip(h_crown / rad[tree], 0, 1)
    alb = base * (0.6 + 0.52 * top ** 0.75)[..., None]
    ground = mix(hexc("#55602f"), hexc("#6d7239"), smooth(-1, 1, band(seed + 7, 40)))
    open_ = smooth(0.6, 2.5, ndimage.distance_transform_edt(h_crown < 0.3))
    gap = smooth(0.25, 0.0, h_crown)
    gap = blur(gap, 0.8)
    alb = mix(alb, mix(alb * 0.62, ground, open_), gap)              # crevices shaded, clearings grassy
    alb *= (1 - np.clip(cavity(h, 2.5) * 0.08, 0, 0.4))[..., None]
    rough = 0.86 + 0.06 * gap
    return alb, h, rough, 0.55


def sample_at(field, pts):
    n = field.shape[0]
    return field[(pts[:, 1].astype(int)) % n, (pts[:, 0].astype(int)) % n]


def canopy_conifer(seed):
    pts = scatter(seed, 7.4, 0.48)
    clump = spectral(seed + 1, beta=3.0, kmin=1, kmax=56)
    pts = pts[sample_at(clump, pts) > -1.6]
    rng = np.random.default_rng(seed + 2)
    rad = rng.uniform(3.2, 5.2, len(pts)).astype(np.float32)
    phase = rng.uniform(0, 2 * np.pi, len(pts)).astype(np.float32)
    d, i, dx, dy = nearest(pts, k=4)
    ang = np.arctan2(dy, dx)
    rr = rad[i] * (1 + 0.24 * np.cos(5 * ang + phase[i]) + 0.1 * np.cos(9 * ang + 2 * phase[i]))
    cone = np.clip(1 - d / rr, 0, 1) * rad[i] * 1.6                # pointed crowns
    k = np.argmax(cone, axis=2)
    hc = np.take_along_axis(cone, k[..., None], 2)[..., 0]
    tree = np.take_along_axis(i, k[..., None], 2)[..., 0]
    h = hc + band(seed + 3, 200, 2.0) * 0.3 * (hc > 0.2) + spectral(seed + 4, 2.6, 1, 50) * 0.7
    grove = smooth(-1.2, 1.2, sample_at(spectral(seed + 5, 2.8, 2, 40), pts))
    base = hexc("#2f4a35") * (1 - grove[:, None]) + hexc("#466042") * grove[:, None]
    base = (base * rng.uniform(0.85, 1.18, len(pts))[:, None])[tree]
    top = np.clip(hc / (rad[tree] * 1.6), 0, 1)
    alb = base * (0.5 + 0.75 * top ** 0.85)[..., None]
    floor_ = mix(hexc("#2b3024"), hexc("#4a4734"), smooth(-1, 1.5, band(seed + 6, 30)))
    gap = smooth(0.4, 0.0, hc)
    alb = mix(alb, floor_, gap)
    alb *= (1 - np.clip(cavity(h, 2.0) * 0.1, 0, 0.4))[..., None]
    return alb, h, 0.88 + 0.06 * gap, 0.7


def grassland(seed):
    wx, wy = band(seed + 1, 4) * 12, band(seed + 2, 4) * 12
    low = sample(spectral(seed + 3, 3.0, 1, 24), wx, wy)            # field-scale patches
    mid = spectral(seed + 4, 2.2, 8, 160)                           # unwarped variation
    dry = smooth(0.7, 1.6, spectral(seed + 12, 3.0, 2, 40))
    alb = mix(hexc("#5b6f30"), hexc("#7a8740"), smooth(-1.3, 1.3, low * 0.8 + mid * 0.35))
    alb = mix(alb, hexc("#8f8a4f"), dry * 0.7)
    alb = mix(alb, hexc("#4c622c"), smooth(-0.8, -1.9, low) * 0.6)
    # Drainage lines: a thin branching network of darker, greener grass.
    rid = sample(band(seed + 5, 7), wx, wy)
    rid2 = sample(band(seed + 6, 16), wx * 0.5, wy * 0.5)
    drain = smooth(0.08, 0.0, np.abs(rid)) * 0.8 + smooth(0.05, 0.0, np.abs(rid2)) * 0.45
    alb = mix(alb, hexc("#3f5527"), np.clip(drain, 0, 1) * 0.6)
    # Occasional bushes and small copses.
    pts = scatter(seed + 7, 26, 0.5)
    pts = pts[sample_at(spectral(seed + 8, 3, 1, 30), pts) > 0.2]
    rad = np.random.default_rng(seed + 9).uniform(1.3, 3.2, len(pts)).astype(np.float32)
    d, i, _, _ = nearest(pts, k=1)
    bush = np.clip(1 - (d[..., 0] / rad[i[..., 0]]) ** 2, 0, 1)
    alb = mix(alb, hexc("#33452a"), bush * 0.85)
    fine = band(seed + 10, 260, 2.0) * 0.6 + band(seed + 11, 120) * 0.4
    alb *= (0.94 + 0.06 * fine)[..., None]
    h = low * 2.5 + mid * 0.6 - drain * 2.5 + bush * 2.5 + fine * 0.25
    return alb, h, 0.92 - 0.04 * bush, 0.35


def steppe(seed):
    streak = spectral(seed + 1, 1.8, 3, 260, aniso=(0.55, 7.0))
    wx, wy = band(seed + 3, 3) * 10, band(seed + 4, 3) * 10
    big = sample(spectral(seed + 2, 2.8, 1, 40), wx, wy)
    alb = mix(hexc("#8d8a54"), hexc("#a49d63"), smooth(-1.4, 1.4, big))
    alb = mix(alb, hexc("#7e8250"), smooth(-0.5, -1.8, big) * 0.6)
    alb *= (0.91 + 0.09 * np.tanh(streak))[..., None]
    bare = smooth(1.0, 1.7, spectral(seed + 5, 2.6, 2, 60)) * smooth(-0.6, 0.6, streak + 0.4)
    alb = mix(alb, hexc("#b09e7a"), bare * 0.85)
    pts = scatter(seed + 6, 14, 0.5)
    d, i, _, _ = nearest(pts, k=1)
    tuft = np.clip(1 - (d[..., 0] / 1.6) ** 2, 0, 1) * (sample_at(big, pts)[i[..., 0]] < 0.5)
    alb = mix(alb, hexc("#5f6338"), tuft * 0.55)
    fine = band(seed + 7, 280, 2.0)
    alb *= (0.95 + 0.05 * fine)[..., None]
    h = big * 1.5 + streak * 0.35 - bare * 0.8 + tuft + fine * 0.2
    return alb, h, 0.93, 0.3


def farmland(seed):
    x, y = coords()
    # Gentle large-scale bending plus a little jitter: fields are polygons, not blobs.
    wx = band(seed + 1, 2) * 16 + band(seed + 12, 14) * 1.5
    wy = band(seed + 2, 2) * 16 + band(seed + 13, 14) * 1.5
    qx, qy = x + wx, y + wy
    rng = np.random.default_rng(seed + 3)
    # Two field systems: strips running one way in some areas, the other way elsewhere.
    pa = scatter(seed + 4, 74, 0.5)
    pb = scatter(seed + 5, 74, 0.5)
    da, ia, dxa, dya = nearest(pa, 2, qx, qy, scale=(1.0, 0.5))
    db, ib, dxb, dyb = nearest(pb, 2, qx, qy, scale=(0.5, 1.0))
    region = smooth(-0.3, 0.3, spectral(seed + 6, 3.0, 1, 6))
    use_b = region > 0.5
    cell = np.where(use_b, ib[..., 0] + len(pa), ia[..., 0])
    edge = np.where(use_b, db[..., 1] - db[..., 0], da[..., 1] - da[..., 0])
    dxs = np.where(use_b, dxb[..., 0], dxa[..., 0])
    dys = np.where(use_b, dyb[..., 0], dya[..., 0])
    ncell = len(pa) + len(pb)
    kind = rng.choice(5, ncell, p=[0.26, 0.22, 0.2, 0.2, 0.12])   # plough, wheat, green crop, pasture, fallow
    cols = np.stack([hexc("#77644a"), hexc("#a9995e"), hexc("#73843f"), hexc("#7d8a49"), hexc("#918860")])
    var = rng.uniform(0.9, 1.08, ncell)
    alb = cols[kind][cell] * var[cell][..., None]
    # Furrows and crop rows: per-field direction, continuous across the tile seam.
    theta = rng.uniform(0, np.pi, ncell)[cell]
    period = np.array([2.6, 3.4, 3.0, 9.0, 9.0])[kind][cell]
    rows = np.sin((dxs * np.cos(theta) + dys * np.sin(theta)) / period * 2 * np.pi)
    rowamp = np.array([0.16, 0.07, 0.1, 0.03, 0.04])[kind][cell]
    alb *= (1 + rows * rowamp)[..., None]
    alb = mix(alb, alb.mean((0, 1)), 0.22)                     # calmer from afar
    patch = band(seed + 7, 70)
    alb *= (0.95 + 0.06 * patch)[..., None]
    # Hedgerows with gaps and trees; light tracks along some of them.
    gaps = band(seed + 8, 40) > -0.9
    hedge = smooth(2.6, 1.0, edge) * gaps
    trees = scatter(seed + 9, 11, 0.5)
    dt, it, _, _ = nearest(trees, 1)
    tree_on = smooth(4.5, 1.5, edge[(trees[:, 1].astype(int)) % N, (trees[:, 0].astype(int)) % N])
    tdisc = np.clip(1 - (dt[..., 0] / 2.6) ** 2, 0, 1) * tree_on[it[..., 0]]
    alb = mix(alb, hexc("#34452a"), np.clip(hedge * 0.85 + tdisc, 0, 1))
    track = smooth(0.035, 0.0, np.abs(sample(band(seed + 10, 4), wx * 0.5, wy * 0.5))) * smooth(-0.2, 0.4, band(seed + 11, 3))
    alb = mix(alb, hexc("#b5a789"), track * 0.8)
    h = rows * rowamp * 2 + hedge * 1.6 + tdisc * 3 - track * 0.5 + patch * 0.3
    rough = 0.9 - 0.05 * (kind[cell] == 2)
    return alb, h, rough, 0.4


def rock_crag(seed):
    r = ridged(seed, 3, octaves=6, warp=22, gain=0.5)
    base = spectral(seed + 1, 2.6, 1, 40)
    h = r * 32 + base * 5
    hs = ndimage.gaussian_filter(h, 3.0, mode="wrap")
    gy, gx = np.gradient(hs)
    steep = smooth(0.8, 2.6, np.hypot(gx, gy))
    cav = cavity(h, 8.0)
    tone = smooth(-1.5, 1.5, spectral(seed + 2, 2.8, 1, 30))
    face = mix(hexc("#5a544e"), hexc("#736b61"), tone)                 # bare rock faces
    debris = mix(hexc("#968c7d"), hexc("#ab a08f".replace(" ", "")), smooth(-1, 1, band(seed + 3, 40)))
    alb = mix(debris, face, steep)
    alb = mix(alb, hexc("#6d5c48"), smooth(0.8, 1.8, spectral(seed + 4, 2.8, 1, 24)) * 0.35)   # iron stains
    crest = smooth(0.72, 0.95, r)
    alb = mix(alb, hexc("#bfb6a6"), crest * 0.4)                          # pale, weathered crests
    alb *= (1 - np.clip(cav * 0.05, -0.15, 0.6))[..., None]               # dark gullies
    lichen = smooth(0.8, 1.0, band(seed + 6, 90)) * (1 - steep)
    alb = mix(alb, hexc("#6a6a4c"), lichen * 0.3)
    grit = band(seed + 7, 300, 2.0)
    alb *= (0.96 + 0.04 * grit)[..., None]
    return alb, h + grit * 0.3, 0.8 + 0.06 * (1 - steep), 0.75


def cliff(seed):
    x, y = coords()
    layers = 9
    warp_y = band(seed + 1, 2) * 7 + band(seed + 2, 8) * 2.5
    t = (y + warp_y) / N * layers
    li = np.floor(t).astype(int) % layers
    fr = t - np.floor(t)
    rng = np.random.default_rng(seed + 3)
    offs = rng.uniform(0, 1, layers)
    # Each stratum: a face with a ledge on top; fine laminations inside.
    lam = np.sin(2 * np.pi * (y + warp_y) * 41 / N) * 0.5 + 0.5
    prof = smooth(0.0, 0.08, fr) * 0.9 + offs[li] * 0.6 + lam * 0.12
    # Vertical joints: few, straight, broken by the strata.
    joints = np.abs(spectral(seed + 4, 0.6, 5, 40, aniso=(np.pi / 2, 24.0)))
    jbreak = smooth(-0.2, 0.5, band(seed + 5, 6)) * (offs[li] > 0.25)
    crack = smooth(0.07, 0.0, joints) * jbreak
    rough_n = spectral(seed + 6, 2.4, 2, 220)
    h = prof * 10 - crack * 5 + rough_n * 1.0 + ridged(seed + 7, 6, 4) * 2.5
    pal = np.stack([hexc("#8b8170"), hexc("#a39684"), hexc("#7f7566"), hexc("#958670"), hexc("#766e64"), hexc("#a8997f")])
    lc = pal[rng.integers(0, len(pal), layers)][li]
    alb = lc * (0.9 + 0.07 * rough_n + 0.06 * lam)[..., None]
    ledge = smooth(0.06, 0.0, fr)
    alb = mix(alb, hexc("#bcb09a"), ledge * 0.5)                  # dust on ledges
    shadow = smooth(0.0, 0.05, 1 - fr) * 0 + smooth(0.97, 1.0, fr)  # shade under each ledge
    alb = mix(alb, alb * 0.6, shadow)
    alb = mix(alb, hexc("#3e3832"), blur(crack, 0.7) * 0.7)
    alb *= (1 - np.clip(cavity(h, 3.0) * 0.05, -0.1, 0.4))[..., None]
    streak = spectral(seed + 8, 1.6, 4, 200, aniso=(np.pi / 2, 8.0))
    alb *= (0.94 + 0.06 * np.tanh(streak))[..., None]             # water streaks down the face
    return alb, h, 0.84, 0.8


def scree(seed):
    x, y = coords()
    fan = sample(spectral(seed + 1, 3.0, 1, 12), band(seed + 2, 3) * 50, band(seed + 3, 3) * 50)
    fine_area = smooth(-0.4, 0.6, fan)
    stones = scatter(seed + 4, 4.6, 0.5)
    rng = np.random.default_rng(seed + 5)
    rad = rng.uniform(1.4, 3.0, len(stones)).astype(np.float32)
    rad *= (1.25 - 0.55 * sample_at(fine_area, stones))
    d, i, _, _ = nearest(stones, k=3)
    dome = np.sqrt(np.clip(1 - (d / rad[i]) ** 2, 0, 1)) * rad[i]
    k = np.argmax(dome, 2)
    hs = np.take_along_axis(dome, k[..., None], 2)[..., 0]
    sid = np.take_along_axis(i, k[..., None], 2)[..., 0]
    boulders = scatter(seed + 6, 40, 0.5)
    brad = rng.uniform(4, 10, len(boulders)).astype(np.float32) * (sample_at(fine_area, boulders) < 0.5)
    db, ib, _, _ = nearest(boulders, 1)
    hb = np.sqrt(np.clip(1 - (db[..., 0] / np.maximum(brad[ib[..., 0]], 1e-3)) ** 2, 0, 1)) * brad[ib[..., 0]]
    h = np.maximum(hs, hb) + fan * 2
    stone_tone = rng.uniform(0.82, 1.15, len(stones))[sid]
    alb = mix(hexc("#7b766e"), hexc("#9a948a"), fine_area) * stone_tone[..., None]
    alb = mix(alb, hexc("#857c70"), smooth(0.5, 1.0, hb / np.maximum(brad[ib[..., 0]], 1e-3)) * 0.6)
    gaps = smooth(0.5, 0.0, np.maximum(hs, hb))
    alb = mix(alb, hexc("#3e3a35"), gaps * 0.6)
    alb *= (1 - np.clip(cavity(h, 2.0) * 0.06, -0.1, 0.4))[..., None]
    return alb, h, 0.86, 0.6


def snow(seed):
    a = 0.5
    sastrugi = ridged(seed, 10, octaves=4) * 0 + spectral(seed + 1, 2.2, 6, 220, aniso=(a, 6.0))
    ridges = np.abs(spectral(seed + 2, 1.4, 10, 160, aniso=(a, 5.0)))
    ridges = 1 - np.clip(ridges / 2.0, 0, 1)
    swell = spectral(seed + 3, 3.0, 1, 30)
    h = swell * 6 + sastrugi * 1.2 + ridges ** 4 * 2.5
    cav = cavity(h, 6.0)
    alb = mix(hexc("#e9eef3"), hexc("#f7f9fb"), smooth(-1.5, 1.5, swell))
    alb = mix(alb, hexc("#c9d6e6"), smooth(0.0, 0.9, cav) * 0.8)         # blue in the hollows
    alb = mix(alb, hexc("#fdfdfc"), ridges ** 6 * 0.5)
    rock = smooth(2.35, 2.6, spectral(seed + 4, 2.6, 2, 90)) * smooth(0.5, 1.5, swell)
    alb = mix(alb, hexc("#5a5550"), rock)
    rough = 0.5 + 0.12 * smooth(-1, 1, sastrugi) + 0.3 * rock
    return alb, h + rock * 3, rough, 0.35


def sand(seed):
    x, y = coords()
    wx, wy = band(seed + 1, 2.5) * 70, band(seed + 2, 2.5) * 70
    def dunes(fx, fy, sharp, s):
        ph = ((fx * (x + wx) + fy * (y + wy)) / N + band(s, 3) * 0.12) % 1.0
        windward = (ph / 0.72) ** 1.7
        lee = ((1 - ph) / 0.28) ** 1.2
        return np.where(ph < 0.72, windward, lee) ** sharp
    d1 = dunes(5, 2, 1.0, seed + 3)
    d2 = dunes(9, 4, 1.2, seed + 4) * 0.35
    rip = np.sin(2 * np.pi * ((70 * (x + wx * 0.2) + 28 * (y + wy * 0.2)) / N)) * 0.06 * (0.5 + 0.5 * smooth(-1, 1, band(seed + 7, 8)))
    h = d1 * 14 + d2 * 6 + rip * 2 + spectral(seed + 5, 2.6, 1, 30) * 1.5
    crest = smooth(0.82, 1.0, d1)
    trough = smooth(0.25, 0.0, d1)
    alb = mix(hexc("#d5bb88"), hexc("#e2cc9c"), smooth(-1.2, 1.2, band(seed + 6, 6)))
    alb = mix(alb, hexc("#efdfb5"), crest * 0.5)
    alb = mix(alb, hexc("#b98f62"), trough * 0.55)
    alb *= (1 + rip * 0.25)[..., None]
    return alb, h, 0.92, 0.32


def marsh(seed):
    wx, wy = band(seed + 1, 3) * 12, band(seed + 2, 3) * 12
    wet = sample(spectral(seed + 3, 2.8, 2, 90), wx, wy)
    chan = smooth(0.05, 0.0, np.abs(sample(band(seed + 4, 6), wx, wy))) * smooth(-0.6, 0.2, wet)
    pool = smooth(0.8, 1.0, wet)
    water = np.clip(pool + chan, 0, 1)
    mud = smooth(0.4, 0.8, wet) * (1 - water)
    reed_n = spectral(seed + 5, 1.6, 20, 320, aniso=(1.1, 3.0))
    tus = spectral(seed + 7, 2.4, 6, 120)
    reeds = mix(hexc("#5f6436"), hexc("#7b7546"), smooth(-1.2, 1.2, reed_n * 0.5 + tus * 0.7))
    reeds = mix(reeds, hexc("#4b5a2e"), smooth(-0.5, -1.5, wet) * 0.6)
    alb = mix(reeds, hexc("#5b4c36"), mud * 0.8)
    alb = mix(alb, hexc("#2f3d36"), water)
    alb = mix(alb, hexc("#4c5a48"), smooth(0.0, 0.5, water) * smooth(1.0, 0.5, water) * 0.6)  # shallow edges
    h = -water * 3 + reed_n * 0.6 * (1 - water) - mud * 0.8 + tus * 0.5 + spectral(seed + 6, 2.6, 1, 40) * 0.8
    rough = 0.9 - 0.78 * water - 0.15 * mud
    return alb, h, rough, 0.45


def ash(seed):
    x, y = coords()
    plates = scatter(seed + 1, 30, 0.5)
    wx, wy = band(seed + 2, 6) * 10, band(seed + 3, 6) * 10
    d, i, _, _ = nearest(plates, 2, x + wx, y + wy)
    crack = smooth(2.0, 0.3, d[..., 1] - d[..., 0])
    lava_area = smooth(-0.2, 0.5, sample(spectral(seed + 4, 2.8, 1, 16), wx * 3, wy * 3))
    rng = np.random.default_rng(seed + 5)
    plate_h = rng.uniform(0, 1, len(plates))[i[..., 0]]
    drift = spectral(seed + 6, 2.4, 2, 160)
    alb = mix(hexc("#3a3735"), hexc("#55504c"), smooth(-1.5, 1.5, drift))
    lava = mix(hexc("#2b2928"), hexc("#3f3a37"), plate_h)
    alb = mix(alb, lava, lava_area)
    rust = smooth(0.8, 1.8, spectral(seed + 7, 2.8, 1, 50)) * 0.7
    alb = mix(alb, hexc("#6a4330"), rust)
    alb = mix(alb, hexc("#1a1716"), crack * lava_area * 0.85)
    alb = mix(alb, hexc("#6b6660"), smooth(0.6, 1.6, cavity(drift * 2, 6)) * 0.3)   # pale ash in hollows
    h = lava_area * (plate_h * 2 + 2 - crack * 3) + drift * 0.8
    return alb, h, 0.95, 0.5


def heath(seed):
    wx, wy = band(seed + 1, 3) * 10, band(seed + 2, 3) * 10
    t = sample(spectral(seed + 3, 2.8, 2, 60), wx, wy)             # heather vs. grass areas
    t2 = spectral(seed + 4, 2.2, 8, 260)                            # unwarped texture
    heather = mix(hexc("#5e4552"), hexc("#7a5d62"), smooth(-1, 1, t2))
    grass = mix(hexc("#7d7650"), hexc("#958c5c"), smooth(-1, 1, t2))
    alb = mix(grass, heather, smooth(-0.35, 0.35, t + band(seed + 9, 40) * 0.35))
    peat = smooth(1.3, 2.1, spectral(seed + 5, 2.6, 2, 60))
    alb = mix(alb, hexc("#3a3126"), peat * 0.8)
    out = ridged(seed + 6, 6, 4, warp=8)
    outcrop = smooth(0.72, 0.85, out) * smooth(0.0, 0.8, spectral(seed + 7, 2.8, 1, 20))
    alb = mix(alb, mix(hexc("#77736b"), hexc("#9c978c"), smooth(0.85, 1.0, out)), outcrop)
    speck = band(seed + 8, 280, 2.0)
    alb *= (0.93 + 0.07 * speck)[..., None]
    h = t * 1.5 + outcrop * (out * 8) - peat + speck * 0.3 + t2 * 0.3
    return alb, h, 0.9 - 0.08 * outcrop, 0.45


SETS = [
    ("canopy-broadleaf", canopy_broadleaf, 1.5, "Deciduous crowns from above with grassy clearings. Tint lightly: already green."),
    ("canopy-conifer", canopy_conifer, 1.2, "Pointed, star-shadowed conifer crowns, dense and dark. For Mirkwood and mountain forests."),
    ("grassland", grassland, 3.0, "Aerial meadow with drainage lines and bushes. The main land layer; takes regional tint well."),
    ("steppe", steppe, 4.0, "Dry streaked grassland with bare patches (Rohan, Rhûn, the Brown Lands)."),
    ("farmland", farmland, 2.5, "Patchwork of irregular fields, hedgerows and tracks (the Shire, Pelennor, Dale)."),
    ("rock-crag", rock_crag, 2.0, "Mountain rock from above: bare faces, debris slopes, dark gullies. Neutral grey-buff; tint for local rock colour."),
    ("cliff", cliff, 0.8, "Stratified wall for steep faces. Side view: project on XY/ZY planes (triplanar), strata run along image X."),
    ("scree", scree, 1.5, "Gravel and boulder fans below cliffs."),
    ("snow", snow, 2.0, "Snowfield with wind ridges and blue hollows. Do not tint (or barely)."),
    ("sand", sand, 4.0, "Desert dunes (Harad) with ripples."),
    ("marsh", marsh, 2.0, "Pools, channels, reed beds and mud. Low roughness where there is water."),
    ("ash", ash, 2.5, "Volcanic ash and cracked lava plates with rust (Gorgoroth, the Desolation's heart)."),
    ("heath", heath, 3.0, "Moorland: heather, dry grass, peat and rocky outcrops."),
]


# ------------------------------------------------------------------ output
def normal_map(h, strength):
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 0.5
    drow = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 0.5
    # OpenGL convention: +Y points up the image (towards row 0), so ny = +dh/drow.
    n = np.stack([-dx * strength, drow * strength, np.ones_like(h)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return n


def to8(a):
    return np.clip(np.round(a * 255), 0, 255).astype(np.uint8)


def seam_ratio(img):
    """Edge discontinuity vs. typical neighbour difference (≈1 means seamless)."""
    L = img.mean(-1) if img.ndim == 3 else img
    edge = np.abs(L[:, 0] - L[:, -1]).mean() + np.abs(L[0, :] - L[-1, :]).mean()
    inner = np.abs(L[:, 1] - L[:, 0]).mean() + np.abs(L[1, :] - L[0, :]).mean()
    return edge / max(inner, 1e-6)


def build(only=None):
    OUT.mkdir(parents=True, exist_ok=True)
    catalog, results = [], {}
    for k, (sid, fn, tile_km, notes) in enumerate(SETS):
        entry = {"id": sid, "albedo": f"{sid}_albedo.webp", "normal": f"{sid}_normal.webp",
                 "rough": f"{sid}_rough.webp", "tile_km": tile_km, "notes": notes}
        catalog.append(entry)
        if only and sid not in only:
            continue
        t0 = time.time()
        alb, h, rough, strength = fn(1000 + 37 * k)
        alb = np.clip(alb, 0, 1).astype(np.float32)
        rough = np.clip(np.broadcast_to(rough, h.shape), 0, 1).astype(np.float32)
        h = (h - h.mean()).astype(np.float32)
        n = normal_map(h, strength)
        Image.fromarray(to8(alb), "RGB").save(OUT / entry["albedo"], "WEBP", quality=90, method=6)
        Image.fromarray(to8(n * 0.5 + 0.5), "RGB").save(OUT / entry["normal"], "WEBP", quality=92, method=6)
        Image.fromarray(to8(rough), "L").save(OUT / entry["rough"], "WEBP", quality=90, method=6)
        sr = (seam_ratio(alb), seam_ratio(n))
        results[sid] = (alb, n, tile_km)
        print(f"  {sid:18s} {time.time() - t0:5.1f}s  mean sRGB {alb.mean():.2f}  seam ratio albedo {sr[0]:.2f}, normal {sr[1]:.2f}")
    (OUT / "catalog.json").write_text(json.dumps(catalog, indent=1), encoding="utf-8")
    return catalog, results


def contact_sheet(path, cell=192, cols=4):
    """Each set tiled 2x2, lit by its normal map from the north-west, labelled."""
    entries = json.loads((OUT / "catalog.json").read_text(encoding="utf-8"))
    rows = math.ceil(len(entries) / cols)
    pad, lab = 10, 26
    W = cols * (2 * cell + pad) + pad
    H = rows * (2 * cell + pad + lab) + pad
    sheet = Image.new("RGB", (W, H), (236, 228, 210))
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("arial.ttf", 17)
    except OSError:
        font = ImageFont.load_default()
    L = np.array([-0.55, 0.55, 0.63], np.float32)
    L /= np.linalg.norm(L)
    for k, e in enumerate(entries):
        alb = np.asarray(Image.open(OUT / e["albedo"]).convert("RGB"), np.float32) / 255
        nrm = np.asarray(Image.open(OUT / e["normal"]).convert("RGB"), np.float32) / 255 * 2 - 1
        shade = np.clip((nrm * L).sum(-1), 0, 1)
        lit = alb * (0.45 + 0.75 * shade)[..., None]
        tile = Image.fromarray(to8(lit)).resize((cell, cell), Image.LANCZOS)
        r, c = divmod(k, cols)
        x0, y0 = pad + c * (2 * cell + pad), pad + r * (2 * cell + pad + lab)
        for a in range(2):
            for b in range(2):
                sheet.paste(tile, (x0 + a * cell, y0 + lab + b * cell))
        draw.text((x0, y0 + 3), f"{e['id']}  ({e['tile_km']} km)", fill=(50, 38, 24), font=font)
    sheet.save(path)
    return path


def detail_sheet(path, size=320, cols=5):
    """Full-resolution crops (1:1), unlit albedo, to judge fine detail."""
    entries = json.loads((OUT / "catalog.json").read_text(encoding="utf-8"))
    rows = math.ceil(len(entries) / cols)
    sheet = Image.new("RGB", (cols * (size + 8) + 8, rows * (size + 8) + 8), (236, 228, 210))
    for k, e in enumerate(entries):
        im = Image.open(OUT / e["albedo"]).convert("RGB").crop((0, 0, size, size))
        r, c = divmod(k, cols)
        sheet.paste(im, (8 + c * (size + 8), 8 + r * (size + 8)))
    sheet.save(path)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    ap.add_argument("--preview", default="")
    a = ap.parse_args()
    only = set(s for s in a.only.split(",") if s) or None
    print("Building aerial terrain textures ->", OUT)
    build(only)
    if a.preview:
        contact_sheet(a.preview)
        detail_sheet(a.preview.replace(".png", "_detail.png"))
        print("preview:", a.preview)
    sys.exit(0)
