"""Ardacarta vegetation + rock kit, built procedurally in headless Blender.

    blender -b --factory-startup -P tools/blender/make_vegetation.py -- \
        --out client/src/assets/models/veg --preview <png>

Everything is deterministic (fixed seeds) and generated here: no downloaded
assets. Leaf and needle textures are painted with numpy, then packed into
each .glb as PNG.

Conventions: 1 unit = 1 m, +Y up in glTF, origin at the base centre.
Trees use 2 materials:
  * bark: base colour 1.0 x COLOR_0, so the bark colour lives in the vertex colours;
  * foliage: texture x COLOR_0 (baked crown occlusion), alpha MASK 0.5, double-sided.
Rocks use 1 material (COLOR_0, flat shading). Leaf cards carry custom normals
bent outward from the crown centre, so crowns light softly, like a volume.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import sys

import bpy
import numpy as np
from mathutils import Vector, noise

TEX = 512


# ----------------------------------------------------------------- colours
def s2l(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hexc(h: str) -> np.ndarray:
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], np.float32)


def lin(h: str, k: float = 1.0):
    c = hexc(h)
    return tuple(min(1.0, s2l(float(v)) * k) for v in c)


# ------------------------------------------------------- texture painting
class Canvas:
    """RGBA painting in sRGB. Logical coordinates: x in [0, n], y in [0, n*aspect],
    y downwards; row 0 of the image is the top (v = 1 in Blender UVs)."""

    def __init__(self, n=TEX, aspect=1.0):
        self.n, self.aspect = n, aspect
        self.rgb = np.zeros((n, n, 3), np.float32)
        self.a = np.zeros((n, n), np.float32)

    def _win(self, x0, y0, x1, y1):
        n, asp = self.n, self.aspect
        c0, c1 = max(int(math.floor(x0)), 0), min(int(math.ceil(x1)) + 1, n)
        r0, r1 = max(int(math.floor(y0 / asp)), 0), min(int(math.ceil(y1 / asp)) + 1, n)
        if c1 <= c0 or r1 <= r0:
            return None
        X, Y = np.meshgrid(np.arange(c0, c1) + 0.5, (np.arange(r0, r1) + 0.5) * asp)
        return r0, r1, c0, c1, X.astype(np.float32), Y.astype(np.float32)

    def _over(self, w, alpha, rgb):
        r0, r1, c0, c1 = w[:4]
        a = np.clip(np.nan_to_num(alpha), 0, 1)[..., None]
        rgb = np.clip(np.nan_to_num(rgb), 0, 1)       # float32 sin(pi) < 0 -> NaN powers; never let them in
        self.rgb[r0:r1, c0:c1] = self.rgb[r0:r1, c0:c1] * (1 - a) + rgb * a
        self.a[r0:r1, c0:c1] = self.a[r0:r1, c0:c1] * (1 - a[..., 0]) + a[..., 0]

    def segment(self, a, b, r0, r1, c_a, c_b=None):
        """Tapered capsule from a to b, colour graded from c_a to c_b."""
        rmax = max(r0, r1) + 1.5
        w = self._win(min(a[0], b[0]) - rmax, min(a[1], b[1]) - rmax, max(a[0], b[0]) + rmax, max(a[1], b[1]) + rmax)
        if w is None:
            return
        X, Y = w[4], w[5]
        dx, dy = b[0] - a[0], b[1] - a[1]
        l2 = max(dx * dx + dy * dy, 1e-6)
        t = np.clip(((X - a[0]) * dx + (Y - a[1]) * dy) / l2, 0, 1)
        d = np.hypot(X - (a[0] + t * dx), Y - (a[1] + t * dy))
        r = r0 + (r1 - r0) * t
        alpha = np.clip(r - d + 0.6, 0, 1)
        ca = np.asarray(c_a, np.float32)
        cb = ca if c_b is None else np.asarray(c_b, np.float32)
        rgb = ca + (cb - ca) * t[..., None]
        self._over(w, alpha, rgb)

    def polyline(self, pts, r0, r1, c):
        n = len(pts) - 1
        for i in range(n):
            self.segment(pts[i], pts[i + 1], r0 + (r1 - r0) * i / n, r0 + (r1 - r0) * (i + 1) / n, c)

    def leaf(self, base, ang, length, width, shape, col, rng, vein=1.18):
        """A leaf from `base` pointing along angle `ang` (radians, 0 = +x, y down)."""
        dx, dy = math.cos(ang), math.sin(ang)
        tip = (base[0] + dx * length, base[1] + dy * length)
        pad = width + 2
        w = self._win(min(base[0], tip[0]) - pad, min(base[1], tip[1]) - pad,
                      max(base[0], tip[0]) + pad, max(base[1], tip[1]) + pad)
        if w is None:
            return
        X, Y = w[4], w[5]
        u = ((X - base[0]) * dx + (Y - base[1]) * dy) / length
        v = -(X - base[0]) * dy + (Y - base[1]) * dx
        uc = np.clip(u, 0, 1)
        if shape == "oak":        # obovate with rounded lobes
            prof = uc ** 0.75 * (1 - uc) ** 0.45 / 0.49
            prof *= 0.58 + 0.42 * np.abs(np.cos(math.pi * uc * 4.2 + 0.4))
        elif shape == "beech":    # oval, pointed, gently wavy edge
            prof = uc ** 0.6 * (1 - uc) ** 0.85 / 0.41
            prof *= 1 + 0.05 * np.sin(uc * 26)
        elif shape == "birch":    # ovate-triangular, toothed
            prof = uc ** 0.45 * (1 - uc) ** 1.15 / 0.39
            prof *= 1 + 0.09 * np.sin(uc * length * 1.25)
        elif shape == "willow":   # long, narrow, lanceolate
            prof = np.clip(np.sin(math.pi * uc), 0, 1) ** 1.2
        else:                     # "round": alder / hazel
            prof = np.clip(np.sin(math.pi * uc), 0, 1) ** 0.55 * (1 - 0.35 * np.clip((uc - 0.9) / 0.1, 0, 1))
        half = width * 0.5 * prof
        inside = (u >= 0) & (u <= 1)
        alpha = np.where(inside, np.clip(half - np.abs(v) + 0.6, 0, 1), 0)
        c = np.asarray(col, np.float32)
        shade = 0.92 + 0.12 * uc - 0.10 * np.clip(np.abs(v) / np.maximum(half, 1e-3), 0, 1) ** 2
        rgb = c * shade[..., None]
        # Midrib and lateral veins, slightly lighter than the blade.
        mid = np.clip(1.1 - np.abs(v) / (0.9 + 0.8 * (1 - uc)), 0, 1)
        spacing = max(length / (9 if shape != "willow" else 14), 3.0)
        phase = (u * length - np.abs(v) * 1.25) / spacing
        lat = np.clip(1 - np.abs(phase - np.round(phase)) * 9, 0, 1) * (np.abs(v) < half * 0.85)
        veins = np.maximum(mid, lat * 0.6)
        rgb = rgb * (1 + (vein - 1) * veins[..., None])
        self._over(w, alpha, rgb)

    def image(self, name):
        rgb, a = _bleed(self.rgb, self.a)
        px = np.concatenate([np.clip(rgb, 0, 1), a[..., None]], -1)[::-1].astype(np.float32)
        img = bpy.data.images.new(name, self.n, self.n, alpha=True)
        img.alpha_mode = "STRAIGHT"
        img.pixels.foreach_set(px.ravel())
        img.pack()
        return img


def _box3(x):
    p = np.pad(x, ((1, 1), (1, 1)) + ((0, 0),) * (x.ndim - 2), mode="edge")
    return sum(p[i:i + x.shape[0], j:j + x.shape[1]] for i in range(3) for j in range(3))


def _bleed(rgb, a, iters=40):
    """Spread leaf colour into the transparent pixels so mipmaps don't get dark halos."""
    known = a > 0.5
    out = rgb.copy()
    if known.any():
        mean = rgb[known].mean(0)
    else:
        return rgb, a
    cur = np.where(known[..., None], out, 0)
    for _ in range(iters):
        s_rgb, s_w = _box3(cur), _box3(known.astype(np.float32))
        new = (s_w > 0) & ~known
        if not new.any():
            break
        out[new] = s_rgb[new] / s_w[new][..., None]
        known = known | new
        cur = np.where(known[..., None], out, 0)
    out[~known] = mean
    return out, a


# ---------------------------------------------------------- leaf textures
PALETTES = {
    "oak": ["#46642a", "#557530", "#3d5a25", "#62803a"],
    "beech": ["#58792e", "#689036", "#4d6c29", "#77993f"],
    "birch": ["#6a8d35", "#7ba041", "#5c7e2f", "#8aac4c"],
    "willow": ["#6e8d4d", "#86a160", "#5f7c45", "#9bb072"],
    "alder": ["#4c6e2f", "#5a7d36", "#45652b", "#66893d"],
    "hazel": ["#587830", "#678a38", "#4d6b2a", "#759744"],
}
TWIG = hexc("#5b4a3a")


def leaf_colour(pal, rng):
    c = hexc(rng.choice(pal)) * rng.uniform(0.86, 1.1)
    return np.clip(c * (1 - (k := rng.uniform(0, 0.14))) + hexc("#8c8f3c") * k, 0, 1)


def broadleaf_texture(name, shape, seed):
    """A twig with ~40 leaves: one card shows a whole leafy spray."""
    rng = random.Random(seed)
    cv = Canvas()
    pal = PALETTES[shape if shape in PALETTES else "beech"]
    leaf_len = {"oak": (66, 92), "beech": (58, 82), "birch": (40, 56), "alder": (56, 74), "hazel": (60, 80)}[shape]
    ratio = {"oak": 0.62, "beech": 0.56, "birch": 0.66, "alder": 0.82, "hazel": 0.78}[shape]
    lshape = {"alder": "round", "hazel": "round"}.get(shape, shape)
    main = [(256 + rng.uniform(-10, 10), 508)]
    for i in range(1, 7):
        main.append((main[-1][0] + rng.uniform(-14, 14), 508 - i * 76))
    cv.polyline(main, 4.0, 1.6, TWIG)
    twigs = [main]
    for k in range(5):
        t = 0.18 + 0.14 * k + rng.uniform(-0.04, 0.04)
        i = min(int(t * 6), 5)
        p0 = main[i]
        side = -1 if k % 2 else 1
        ang = math.radians(-90 + side * rng.uniform(38, 58))
        L = rng.uniform(130, 190) * (1 - 0.35 * t)
        pts = [p0]
        for s in range(1, 4):
            ang += side * rng.uniform(-0.12, 0.05)
            pts.append((pts[-1][0] + math.cos(ang) * L / 3, pts[-1][1] + math.sin(ang) * L / 3))
        cv.polyline(pts, 2.4, 1.0, TWIG)
        twigs.append(pts)
    for pts in twigs:
        seglens = [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
        total = sum(seglens)
        step = rng.uniform(26, 32) if shape != "birch" else 20
        s, side = step * 0.6, 1
        while s < total:
            acc, i = 0.0, 0
            while i < len(seglens) - 1 and acc + seglens[i] < s:
                acc += seglens[i]
                i += 1
            f = (s - acc) / max(seglens[i], 1e-6)
            p = (pts[i][0] + (pts[i + 1][0] - pts[i][0]) * f, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * f)
            tang = math.atan2(pts[i + 1][1] - pts[i][1], pts[i + 1][0] - pts[i][0])
            ang = tang + side * math.radians(rng.uniform(42, 72))
            L = rng.uniform(*leaf_len)
            pet = rng.uniform(5, 9)
            b = (p[0] + math.cos(ang) * pet, p[1] + math.sin(ang) * pet)
            cv.segment(p, b, 1.2, 1.0, TWIG * 1.15)
            cv.leaf(b, ang + rng.uniform(-0.15, 0.15), L, L * ratio, lshape, leaf_colour(pal, rng), rng)
            side = -side
            s += step * rng.uniform(0.85, 1.15)
        # Terminal leaf.
        tang = math.atan2(pts[-1][1] - pts[-2][1], pts[-1][0] - pts[-2][0])
        L = rng.uniform(*leaf_len) * 1.05
        cv.leaf(pts[-1], tang, L, L * ratio, lshape, leaf_colour(pal, rng), rng)
    return cv.image(name)


def willow_texture(name, seed):
    """Hanging strands of narrow leaves; the card is ~4.5x taller than wide."""
    rng = random.Random(seed)
    asp = 4.5
    cv = Canvas(aspect=asp)
    H = TEX * asp
    for k in range(4):
        x = 90 + k * 110 + rng.uniform(-25, 25)
        pts = [(x, 2.0)]
        for i in range(1, 10):
            x += rng.uniform(-9, 9) + (k - 1.5) * 1.5
            pts.append((x, H * i / 9 * rng.uniform(0.93, 0.99)))
        cv.polyline(pts, 1.8, 1.0, TWIG * 1.25)
        for i in range(len(pts) - 1):
            for j in range(9):
                f = j / 9
                p = (pts[i][0] + (pts[i + 1][0] - pts[i][0]) * f, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * f)
                side = 1 if (i * 9 + j) % 2 else -1
                ang = math.radians(90 + side * rng.uniform(16, 34))
                L = rng.uniform(78, 118)
                cv.leaf(p, ang, L, L * 0.17, "willow", leaf_colour(PALETTES["willow"], rng), rng, vein=1.1)
    return cv.image(name)


def conifer_texture(name, seed, needle, tip, aspect=2.2, needle_len=(24, 32), density=2.4, branchlet=1.0):
    """A flat conifer frond: rachis, alternating branchlets, needles, pale new growth at the tips."""
    rng = random.Random(seed)
    cv = Canvas(aspect=aspect)
    H = TEX * aspect
    rach = [(256 + rng.uniform(-6, 6), H - 4)]
    for i in range(1, 8):
        rach.append((rach[-1][0] + rng.uniform(-10, 10), H - 4 - i * (H - 40) / 7))
    twig = hexc("#4d3c2c")
    branches = [(rach, 0)]
    nb = int(20 * branchlet)
    for k in range(nb):
        t = 0.06 + 0.88 * k / max(nb - 1, 1)
        i = min(int(t * 7), 6)
        f = t * 7 - i
        p0 = (rach[i][0] + (rach[i + 1][0] - rach[i][0]) * f, rach[i][1] + (rach[i + 1][1] - rach[i][1]) * f)
        side = 1 if k % 2 else -1
        ang = math.radians(-90 + side * rng.uniform(42, 55))
        L = (235 * (1 - 0.55 * t) + 50) * rng.uniform(0.85, 1.1)
        p1 = (p0[0] + math.cos(ang) * L * 0.5, p0[1] + math.sin(ang) * L * 0.5)
        ang2 = ang - side * 0.18
        p2 = (p1[0] + math.cos(ang2) * L * 0.5, p1[1] + math.sin(ang2) * L * 0.5)
        branches.append(([p0, p1, p2], 1))
    for pts, lvl in branches:
        cv.polyline(pts, 3.2 if lvl == 0 else 1.8, 1.0, twig)
    nc, tc = hexc(needle), hexc(tip)
    for pts, lvl in branches:
        seglens = [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
        total = sum(seglens)
        s = 2.0
        while s < total:
            acc, i = 0.0, 0
            while i < len(seglens) - 1 and acc + seglens[i] < s:
                acc += seglens[i]
                i += 1
            f = (s - acc) / max(seglens[i], 1e-6)
            p = (pts[i][0] + (pts[i + 1][0] - pts[i][0]) * f, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * f)
            tang = math.atan2(pts[i + 1][1] - pts[i][1], pts[i + 1][0] - pts[i][0])
            frac = s / total
            fresh = max(0.0, (frac - 0.72) / 0.28) if lvl == 1 else max(0.0, (frac - 0.9) / 0.1)
            base = nc * rng.uniform(0.85, 1.1)
            col = base * (1 - fresh) + tc * fresh
            for side in (-1, 1, -1, 1):
                ang = tang + side * math.radians(rng.uniform(35, 80))
                L = rng.uniform(*needle_len) * (0.75 + 0.25 * (1 - frac))
                q = (p[0] + math.cos(ang) * L, p[1] + math.sin(ang) * L)
                cv.segment(p, q, 1.8, 0.8, col * 0.8, col * 1.08)
            s += density * rng.uniform(0.85, 1.15)
    return cv.image(name)


def pine_texture(name, seed):
    """Scots pine: twigs ending in radiating tufts of long blue-green needles."""
    rng = random.Random(seed)
    cv = Canvas()
    twig = hexc("#6b5038")
    trunk = [(256, 508), (250, 380), (262, 250), (256, 120)]
    cv.polyline(trunk, 3.5, 2.0, twig)
    tufts = [trunk[-1]]
    for k, p0 in enumerate([trunk[1], trunk[2], trunk[1], trunk[2]]):
        side = 1 if k % 2 else -1
        ang = math.radians(-90 + side * rng.uniform(40, 62))
        L = rng.uniform(110, 160)
        p1 = (p0[0] + math.cos(ang) * L, p0[1] + math.sin(ang) * L)
        cv.segment(p0, p1, 2.4, 1.6, twig)
        tufts.append(p1)
    tufts.append(trunk[2])
    nc, tc = hexc("#3a5a40"), hexc("#6a8a5c")
    extra = [((trunk[i][0] + tufts[j][0]) / 2, (trunk[i][1] + tufts[j][1]) / 2) for i, j in ((1, 1), (2, 2), (1, 3), (2, 4))]
    for c in tufts + extra:
        for _ in range(90):
            ang = rng.uniform(0, 2 * math.pi)
            L = rng.uniform(70, 112) * (0.6 + 0.4 * abs(math.sin(ang)))
            q = (c[0] + math.cos(ang) * L, c[1] + math.sin(ang) * L * 0.85 - 10)
            col = nc * rng.uniform(0.8, 1.12)
            cv.segment(c, q, 1.7, 0.8, col * 0.8, col * 0.6 + tc * 0.4)
    return cv.image(name)


# --------------------------------------------------------- mesh building
class MB:
    """Accumulates faces with per-corner UV, colour and normal."""

    def __init__(self, seed):
        self.rng = random.Random(seed)
        self.seed = seed
        self.v, self.f, self.mat, self.uv, self.col, self.nrm = [], [], [], [], [], []

    def add(self, co):
        self.v.append(tuple(co))
        return len(self.v) - 1

    def face(self, idx, mat, uvs, cols, nrms):
        self.f.append(idx)
        self.mat.append(mat)
        self.uv.extend(uvs)
        self.col.extend(cols)
        self.nrm.extend(nrms)

    # A tapered tube along a path, with smooth radial normals.
    def tube(self, path, radii, sides, colfn, mat=0, close_top=False):
        frames = _frames(path)
        rings = []
        for p, r, (T, N, B) in zip(path, radii, frames):
            ring = []
            for s in range(sides):
                a = 2 * math.pi * s / sides
                d = N * math.cos(a) + B * math.sin(a)
                ring.append((self.add(p + d * r), d.normalized(), p + d * r))
            rings.append(ring)
        for i in range(len(rings) - 1):
            for s in range(sides):
                a, b = rings[i][s], rings[i][(s + 1) % sides]
                c, d = rings[i + 1][(s + 1) % sides], rings[i + 1][s]
                quad = [a, b, c, d]
                self.face([q[0] for q in quad], mat, [(0.0, 0.0)] * 4,
                          [colfn(q[2], q[1]) for q in quad], [tuple(q[1]) for q in quad])
        if close_top:
            ring = rings[-1]
            T = frames[-1][0]
            self.face([q[0] for q in ring][::-1] if False else [q[0] for q in ring], mat, [(0.0, 0.0)] * sides,
                      [colfn(q[2], T) for q in ring], [tuple(T)] * sides)
        return rings

    def card(self, centre, right, up, w, h, mat, normfn, colfn, flip_uv=False):
        """A quad; v = 0 at the attach end (centre - up*h/2)."""
        corners = [centre - right * (w / 2) - up * (h / 2), centre + right * (w / 2) - up * (h / 2),
                   centre + right * (w / 2) + up * (h / 2), centre - right * (w / 2) + up * (h / 2)]
        uvs = [(0, 0), (1, 0), (1, 1), (0, 1)]
        if flip_uv:
            uvs = [(u, 1 - v) for u, v in uvs]
        idx = [self.add(c) for c in corners]
        self.face(idx, mat, uvs, [colfn(c) for c in corners], [tuple(normfn(c)) for c in corners])

    def strip(self, spine, widths, mat, normfn, colfn, twist=0.0, v_from_top=False):
        """A bent card along a spine (list of points); width vector per point."""
        L = [0.0]
        for i in range(1, len(spine)):
            L.append(L[-1] + (spine[i] - spine[i - 1]).length)
        tot = max(L[-1], 1e-6)
        left, rightv = [], []
        for p, wv, l in zip(spine, widths, L):
            v = l / tot
            if v_from_top:
                v = 1 - v
            left.append((self.add(p - wv), p - wv, (0.0, v)))
            rightv.append((self.add(p + wv), p + wv, (1.0, v)))
        for i in range(len(spine) - 1):
            quad = [left[i], rightv[i], rightv[i + 1], left[i + 1]]
            self.face([q[0] for q in quad], mat, [q[2] for q in quad],
                      [colfn(q[1]) for q in quad], [tuple(normfn(q[1])) for q in quad])

    def to_object(self, name, materials, smooth=True):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        me.polygons.foreach_set("material_index", self.mat)
        if any(uv != (0.0, 0.0) for uv in self.uv[:4000]) or True:
            uvl = me.uv_layers.new(name="UVMap")
            uvl.data.foreach_set("uv", [c for uv in self.uv for c in uv])
        ca = me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
        ca.data.foreach_set("color", [c for col in self.col for c in col])
        me.color_attributes.active_color = ca
        if smooth:
            me.shade_smooth()
            me.normals_split_custom_set([Vector(n).normalized() for n in self.nrm])
        else:
            me.shade_flat()
        me.update()
        for m in materials:
            me.materials.append(m)
        obj = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(obj)
        return obj


def _frames(path):
    out = []
    N = None
    for i, p in enumerate(path):
        a = path[max(i - 1, 0)]
        b = path[min(i + 1, len(path) - 1)]
        T = (b - a).normalized()
        if N is None:
            N = T.orthogonal().normalized()
        N = (N - T * N.dot(T)).normalized()
        out.append((T, N, T.cross(N).normalized()))
    return out


def rgba(c, k=1.0):
    return (min(c[0] * k, 1.0), min(c[1] * k, 1.0), min(c[2] * k, 1.0), 1.0)


def bark_colfn(base_hex, ground_hex="#3b3128", ground_h=1.6, mottle=0.12, seed=0, marks=None):
    base, ground = lin(base_hex), lin(ground_hex)

    def f(p, n):
        z = p.z
        g = max(0.0, 1 - z / ground_h)
        c = [base[i] * (1 - g) + ground[i] * g for i in range(3)]
        m = 1 + mottle * noise.noise(Vector((p.x * 2.1, p.y * 2.1, p.z * 0.9 + seed)))
        if marks:
            c = marks(p, c)
        return rgba(c, m)
    return f


# Branch path with gravity, curl and noise.
def branch_path(start, direction, length, segs, droop, rng, curl=0.15, up_tip=0.0):
    pts = [start]
    d = direction.normalized()
    step = length / segs
    for i in range(segs):
        t = (i + 1) / segs
        d = (d + Vector((rng.uniform(-curl, curl), rng.uniform(-curl, curl), -droop * t + up_tip * t * t))).normalized()
        pts.append(pts[-1] + d * step)
    return pts


def crown_normal(centre, radii, card_n, bend=0.75):
    def f(p):
        o = Vector(((p.x - centre.x) / radii.x, (p.y - centre.y) / radii.y, (p.z - centre.z) / radii.z))
        if o.length < 1e-4:
            o = Vector((0, 0, 1))
        return (card_n * (1 - bend) + o.normalized() * bend).normalized()
    return f


def crown_ao(centre, radii, lo=0.42, hi=1.05, floor_z=None, tint=(1.0, 1.0, 1.0)):
    def f(p):
        o = Vector(((p.x - centre.x) / radii.x, (p.y - centre.y) / radii.y, (p.z - centre.z) / radii.z))
        r = min(o.length, 1.2)
        h = (p.z - (centre.z - radii.z)) / (2 * radii.z)
        k = lo + (hi - lo) * min(1.0, 0.55 * r ** 1.4 + 0.45 * max(0.0, min(1.0, h)))
        return (k * tint[0], k * tint[1], k * tint[2], 1.0)
    return f


def leaf_cards(mb, anchors, crown_c, crown_r, count, size, rng, mat=1, hang=0.0, flat=0.0, tint=(1, 1, 1), lo=0.42):
    """Scatter leaf cards around anchor points, flipped to face outward from the crown."""
    ao = crown_ao(crown_c, crown_r, lo=lo, tint=tint)
    for _ in range(count):
        a, spread = rng.choice(anchors)
        off = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 0.8))).normalized() * spread * rng.uniform(0.0, 0.75) ** 0.8
        c = a + off
        out = Vector(((c.x - crown_c.x) / crown_r.x, (c.y - crown_c.y) / crown_r.y, (c.z - crown_c.z) / crown_r.z))
        out = out.normalized() if out.length > 1e-4 else Vector((0, 0, 1))
        n = (out + Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))) * 1.1
             + Vector((0, 0, flat))).normalized()
        if n.dot(out) < 0:
            n = -n
        # The texture's twig runs along 'up': point it outward (and down for hanging twigs).
        up = (out + Vector((0, 0, 0.35 - hang)) + Vector((rng.uniform(-.5, .5), rng.uniform(-.5, .5), 0))).normalized()
        up = (up - n * up.dot(n)).normalized()
        if up.length < 1e-3:
            up = n.orthogonal().normalized()
        right = up.cross(n).normalized()
        s = size * rng.uniform(0.75, 1.2)
        mb.card(c + up * (s * 0.3), right, up, s, s, mat, crown_normal(crown_c, crown_r, n), ao)


# ---------------------------------------------------------------- species
def broadleaf_tree(name, seed, *, height, trunk_h, trunk_r, crown_r, crown_h, n_limbs, limb_up, limb_len,
                   cards, card_size, bark, gnarl=0.15, lean=0.0, hang=0.0, flat=0.0, sub=True, marks=None,
                   ground="#3b3128", tint=(1, 1, 1)):
    mb = MB(seed)
    rng = mb.rng
    top = Vector((lean * height * 0.3, 0, trunk_h))
    path = [Vector((0, 0, 0))]
    for i in range(1, 6):
        t = i / 5
        path.append(Vector((top.x * t + rng.uniform(-gnarl, gnarl) * 0.45, rng.uniform(-gnarl, gnarl) * 0.45, trunk_h * t)))
    # Leader continuing up through the crown.
    lead_top = Vector((top.x, 0, height - crown_h * 0.25))
    for i in range(1, 4):
        t = i / 3
        path.append(path[5] + (lead_top - path[5]) * t + Vector((rng.uniform(-gnarl, gnarl), rng.uniform(-gnarl, gnarl), 0)))
    radii = [trunk_r * (1 - 0.55 * (k / (len(path) - 1)) ** 0.8) for k in range(len(path))]
    radii[-1] = trunk_r * 0.18
    colfn = bark_colfn(bark, ground, seed=seed, marks=marks)
    mb.tube(path, radii, 8, colfn)
    crown_c = Vector((top.x, 0, height - crown_h / 2))
    crown_rv = Vector((crown_r, crown_r, crown_h / 2))
    anchors = []
    golden = math.radians(137.5)
    for k in range(n_limbs):
        t = 0.15 + 0.85 * k / max(n_limbs - 1, 1)
        idx = 5 + int(t * 2.99)
        start = path[min(idx, len(path) - 1)] + Vector((0, 0, rng.uniform(-0.6, 0.3)))
        az = k * golden + rng.uniform(-0.3, 0.3)
        up = limb_up + rng.uniform(-0.12, 0.12)
        d = Vector((math.cos(az) * math.cos(up), math.sin(az) * math.cos(up), math.sin(up)))
        L = limb_len * rng.uniform(0.8, 1.15) * (1.15 - 0.35 * t)
        bp = branch_path(start, d, L, 3, 0.18 + hang * 0.4, rng, curl=gnarl * 1.2)
        r0 = trunk_r * rng.uniform(0.32, 0.42)
        mb.tube(bp, [r0, r0 * 0.7, r0 * 0.42, r0 * 0.15], 5, colfn)
        anchors.append((bp[-1], crown_r * 0.55))
        anchors.append((bp[2], crown_r * 0.45))
        if sub:
            sb = branch_path(bp[1], (d + Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), 0.6))).normalized(),
                             L * 0.5, 2, 0.2, rng, curl=gnarl)
            mb.tube(sb, [r0 * 0.45, r0 * 0.28, r0 * 0.1], 4, colfn)
            anchors.append((sb[-1], crown_r * 0.4))
    anchors.append((Vector((top.x, 0, height - crown_h * 0.2)), crown_r * 0.45))
    leaf_cards(mb, anchors, crown_c, crown_rv, cards, card_size, rng, hang=hang, flat=flat, tint=tint)
    return mb


def birch_marks(seed):
    dark, white = lin("#2a2724"), lin("#e8e3d6")

    def f(p, c):
        n = noise.noise(Vector((p.x * 4.0, p.y * 4.0, p.z * 2.6 + seed)))
        if p.z < 1.0 or n > 0.22:
            return list(dark) if p.z < 1.0 or n > 0.42 else [dark[i] * 0.5 + white[i] * 0.5 for i in range(3)]
        return list(white)
    return f


def pine_marks():
    lower, upper = lin("#5f554b"), lin("#c07a4a")

    def f(p, c):
        t = max(0.0, min(1.0, (p.z - 7.0) / 5.0))
        return [lower[i] * (1 - t) + upper[i] * t for i in range(3)]
    return f


def spruce_tree(name, seed, height=22.0, crown_base=1.8, max_len=3.3, whorl=0.86, per=6, droop=0.45,
                bark="#6b5a4a", tint=(1, 1, 1), young=False):
    mb = MB(seed)
    rng = mb.rng
    path = [Vector((rng.uniform(-0.05, 0.05), rng.uniform(-0.05, 0.05), height * k / 6)) for k in range(7)]
    path[0] = Vector((0, 0, 0))
    mb.tube(path, [0.32 * (height / 22) * (1 - 0.9 * k / 6) + 0.02 for k in range(7)], 7,
            bark_colfn(bark, "#2e2620", seed=seed))
    crown_c = Vector((0, 0, (height + crown_base) / 2))
    crown_r = Vector((max_len * 0.8, max_len * 0.8, (height - crown_base) / 2))
    z = crown_base
    golden = math.radians(137.5)
    k = 0
    while z < height - 0.6:
        h = (z - crown_base) / (height - crown_base)
        L = (max_len * (1 - h) ** 0.95 + 0.35) * rng.uniform(0.85, 1.12)
        n = per if h < 0.8 else max(3, per - 2)
        for j in range(n):
            az = 2 * math.pi * j / n + k * golden + rng.uniform(-0.25, 0.25)
            out = Vector((math.cos(az), math.sin(az), 0))
            p0 = Vector((0, 0, z)) + out * 0.12
            sag = droop * (0.6 + 0.6 * (1 - h)) * (0.5 if young else 1.0)
            mid = p0 + out * (L * 0.5) + Vector((0, 0, -sag * L * 0.32))
            tip = p0 + out * L + Vector((0, 0, -sag * L * 0.38 + 0.12 * L))
            spine = [p0, mid, tip]
            W = (0.78 * L + 0.55)
            ao = lambda p, h=h: (lambda d: (min(1.0, 0.42 + 0.55 * d + 0.12 * h) * tint[0],
                                            min(1.0, 0.42 + 0.55 * d + 0.12 * h) * tint[1],
                                            min(1.0, 0.42 + 0.55 * d + 0.12 * h) * tint[2], 1.0))(
                min(1.0, math.hypot(p.x, p.y) / max(L, 0.3)))
            for tilt in (-0.85, 0.85):          # a V of two fronds: reads from the side and from above
                side = out.cross(Vector((0, 0, 1))).normalized()
                wv = (side * math.cos(tilt) + Vector((0, 0, 1)) * math.sin(tilt)) * (W / 2)
                cn = side.cross(out).normalized() if side.cross(out).z > 0 else out.cross(side).normalized()
                normfn = lambda p, cn=cn: (cn * 0.35 + (Vector((p.x, p.y, 0)).normalized() * 0.65
                                                       + Vector((0, 0, 0.55)))).normalized()
                mb.strip(spine, [wv * 0.75, wv, wv * 0.8], 1, normfn, ao)
        z += whorl * rng.uniform(0.85, 1.15) * (0.85 if h > 0.7 else 1.0)
        k += 1
    # Leader tip.
    tip_out = Vector((1, 0, 0))
    spine = [Vector((0, 0, height - 1.2)), Vector((0, 0, height - 0.3)), Vector((0, 0, height + 0.2))]
    for a in (0.0, math.pi / 2):
        wv = Vector((math.cos(a), math.sin(a), 0)) * 0.35
        mb.strip(spine, [wv, wv * 0.8, wv * 0.3], 1, lambda p, a=a: Vector((math.cos(a), math.sin(a), 0.8)).normalized(),
                 lambda p: (0.95 * tint[0], 0.95 * tint[1], 0.95 * tint[2], 1.0))
    return mb


def pine_tree(name, seed, height=20.0):
    mb = MB(seed)
    rng = mb.rng
    lean = Vector((rng.uniform(-0.6, 0.6), rng.uniform(-0.6, 0.6), 0))
    path = []
    for k in range(7):
        t = k / 6
        path.append(Vector((lean.x * t * t + rng.uniform(-0.12, 0.12) * t, lean.y * t * t + rng.uniform(-0.12, 0.12) * t,
                            height * 0.82 * t)))
    colfn = bark_colfn("#ffffff", "#3a3129", seed=seed, mottle=0.1, marks=pine_marks())
    mb.tube(path, [0.36 * (1 - 0.75 * k / 6) + 0.03 for k in range(7)], 7, colfn)
    top = path[-1]
    crown_c = top + Vector((0, 0, 0.6))
    crown_r = Vector((4.6, 4.6, 2.4))
    anchors = []
    golden = math.radians(137.5)
    for k in range(9):
        t = k / 8
        start = path[4] + (path[6] - path[4]) * t
        az = k * golden + rng.uniform(-0.4, 0.4)
        up = math.radians(rng.uniform(12, 40))
        d = Vector((math.cos(az) * math.cos(up), math.sin(az) * math.cos(up), math.sin(up)))
        L = rng.uniform(2.6, 4.6) * (1.1 - 0.4 * t)
        bp = branch_path(start, d, L, 3, 0.05, rng, curl=0.25, up_tip=0.35)
        mb.tube(bp, [0.13, 0.09, 0.05, 0.02], 4, colfn)
        anchors.append((bp[-1] + Vector((0, 0, 0.3)), 1.7))
        anchors.append((bp[2], 1.3))
        anchors.append((bp[1], 1.0))
    # Dead lower branch stubs.
    for z in (5.5, 8.0, 10.5):
        az = rng.uniform(0, 2 * math.pi)
        p0 = Vector((path[0].x, path[0].y, z))
        for p in path:
            if abs(p.z - z) < height * 0.07:
                p0 = Vector((p.x, p.y, z))
        mb.tube([p0, p0 + Vector((math.cos(az), math.sin(az), 0.1)) * 0.9], [0.05, 0.015], 3, colfn)
    ao = crown_ao(crown_c, crown_r, lo=0.55)
    for _ in range(235):
        a, spread = rng.choice(anchors)
        c = a + Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 0.5))).normalized() * spread * rng.uniform(0.1, 1)
        n = (Vector((rng.uniform(-0.6, 0.6), rng.uniform(-0.6, 0.6), 1.0))).normalized()
        up = (Vector(((c - crown_c).x, (c - crown_c).y, 0)).normalized() + Vector((rng.uniform(-.6, .6), rng.uniform(-.6, .6), 0)))
        up = (up - n * up.dot(n)).normalized() if up.length > 1e-3 else n.orthogonal().normalized()
        right = up.cross(n).normalized()
        s = rng.uniform(2.1, 3.0)
        mb.card(c, right, up, s, s, 1, crown_normal(crown_c, crown_r, n, 0.65), ao)
    return mb


def willow_tree(name, seed, height=11.0):
    mb = MB(seed)
    rng = mb.rng
    path = [Vector((0, 0, 0)), Vector((0.3, 0.1, 1.4)), Vector((0.6, 0.15, 2.8)), Vector((0.75, 0.2, 3.4))]
    colfn = bark_colfn("#5a5046", "#3a322a", seed=seed, mottle=0.18)
    mb.tube(path, [0.5, 0.42, 0.36, 0.3], 8, colfn)
    crown_c = Vector((0.6, 0.1, 6.5))
    crown_r = Vector((5.6, 5.6, 4.6))
    tips = []
    golden = math.radians(137.5)
    for k in range(6):
        az = k * golden + rng.uniform(-0.3, 0.3)
        d = Vector((math.cos(az) * 0.55, math.sin(az) * 0.55, 1.25))
        bp = branch_path(path[-1], d, rng.uniform(7.0, 8.6), 4, 0.32, rng, curl=0.12)
        mb.tube(bp, [0.17, 0.12, 0.08, 0.05, 0.02], 5, colfn)
        tips.extend(bp[2:])
    ao = crown_ao(crown_c, crown_r, lo=0.55)
    for _ in range(235):
        a = rng.choice(tips) + Vector((rng.uniform(-1.4, 1.4), rng.uniform(-1.4, 1.4), rng.uniform(-0.4, 0.8)))
        out = Vector((a.x - crown_c.x, a.y - crown_c.y, 0)).normalized()
        hang_len = rng.uniform(3.2, 5.4) * min(1.0, max(0.45, (a.z - 1.0) / 6.5))
        bend = out * rng.uniform(0.3, 0.8)
        spine = [a, a + bend * 0.6 + Vector((0, 0, -hang_len * 0.5)), a + bend + Vector((0, 0, -hang_len))]
        side = Vector((-out.y, out.x, 0))
        twist = rng.uniform(-0.8, 0.8)
        wv = (side * math.cos(twist) + out * math.sin(twist)) * rng.uniform(0.42, 0.6)
        normfn = lambda p, out=out: (out * 0.8 + Vector((0, 0, 0.35))).normalized()
        mb.strip(spine, [wv * 0.7, wv, wv * 0.85], 1, normfn, ao, v_from_top=True)
    return mb


def shrub(name, seed, *, height, stems, spread, cards, card_size, bark, conifer=False, tint=(1, 1, 1)):
    mb = MB(seed)
    rng = mb.rng
    colfn = bark_colfn(bark, "#3b3128", ground_h=0.4, seed=seed)
    anchors = []
    crown_c = Vector((0, 0, height * 0.55))
    crown_r = Vector((spread, spread, height * 0.55))
    for k in range(stems):
        az = 2 * math.pi * k / stems + rng.uniform(-0.3, 0.3)
        lean = rng.uniform(0.15, 0.45) if not conifer else rng.uniform(0.05, 0.2)
        d = Vector((math.cos(az) * lean, math.sin(az) * lean, 1.0))
        bp = branch_path(Vector((rng.uniform(-.1, .1), rng.uniform(-.1, .1), 0)), d, height * rng.uniform(0.75, 1.0),
                         3, 0.08, rng, curl=0.12)
        r0 = 0.05 if not conifer else 0.07
        mb.tube(bp, [r0, r0 * 0.75, r0 * 0.5, r0 * 0.2], 4, colfn)
        anchors.extend((p, spread * 0.5) for p in bp[1:])
    leaf_cards(mb, anchors, crown_c, crown_r, cards, card_size, rng, tint=tint, lo=0.62)
    return mb


def dead_snag(name, seed, height=12.0):
    mb = MB(seed)
    rng = mb.rng
    grey = bark_colfn("#8d877f", "#4a433b", ground_h=1.2, seed=seed, mottle=0.22)
    path = [Vector((rng.uniform(-.15, .15) * k / 5, rng.uniform(-.15, .15) * k / 5, height * k / 5)) for k in range(6)]
    path[0] = Vector((0, 0, 0))
    rings = mb.tube(path, [0.36, 0.3, 0.24, 0.17, 0.11, 0.07], 6, grey)
    golden = math.radians(137.5)
    for k in range(9):
        t = 0.3 + 0.65 * k / 8
        start = path[0] + (path[-1] - path[0]) * t
        az = k * golden
        d = Vector((math.cos(az), math.sin(az), rng.uniform(0.3, 1.0)))
        bp = branch_path(start, d, rng.uniform(1.5, 3.6) * (1.1 - t * 0.5), 2, 0.1, rng, curl=0.35)
        mb.tube(bp, [0.08, 0.05, 0.015], 4, grey)
        if rng.random() < 0.7:
            tb = branch_path(bp[1], (d + Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), 0.8))).normalized(),
                             rng.uniform(0.8, 1.6), 1, 0.0, rng, curl=0.3)
            mb.tube(tb, [0.03, 0.008], 3, grey)
    return mb


def burnt_stump(name, seed):
    mb = MB(seed)
    rng = mb.rng
    char, ember, ash = lin("#1b1714"), lin("#4a2817"), lin("#5a5550")

    def colfn(p, n):
        k = noise.noise(Vector((p.x * 3.2, p.y * 3.2, p.z * 1.7 + seed)))
        if k > 0.35:
            c = ember
        elif k < -0.4:
            c = ash
        else:
            c = char
        return rgba(c, 0.85 + 0.3 * (k + 1) / 2)
    h = rng.uniform(2.6, 3.6)
    path = [Vector((0, 0, -0.2)), Vector((0.05, 0, 0.6)), Vector((0.1, 0.05, 1.6)), Vector((0.12, 0.05, h))]
    rings = mb.tube(path, [0.78, 0.5, 0.44, 0.38], 9, colfn)
    # Root flare: push alternating base vertices outward.
    for i, (vi, d, p) in enumerate(rings[0]):
        if i % 2 == 0:
            mb.v[vi] = tuple(Vector(mb.v[vi]) + d * 0.35)
    # Splintered top: jagged spikes from the last ring.
    top = rings[-1]
    centre = path[-1]
    for i in range(len(top)):
        a, b = top[i], top[(i + 1) % len(top)]
        spike = (Vector(mb.v[a[0]]) + Vector(mb.v[b[0]])) / 2 * 0.65 + centre * 0.35 + Vector((0, 0, rng.uniform(0.2, 1.4)))
        s = mb.add(spike)
        mb.face([a[0], b[0], s], 0, [(0, 0)] * 3, [colfn(Vector(mb.v[a[0]]), a[1]), colfn(Vector(mb.v[b[0]]), b[1]),
                                                     rgba(char, 0.7)], [tuple(a[1]), tuple(b[1]), tuple(((a[1] + b[1]) / 2 + Vector((0, 0, .5))).normalized())])
        # inner face so the hollow top isn't see-through
        mb.face([b[0], a[0], s], 0, [(0, 0)] * 3, [rgba(char, 0.5)] * 3, [(0, 0, 1)] * 3)
    for k in range(3):
        az = rng.uniform(0, 2 * math.pi)
        z = rng.uniform(0.9, h - 0.5)
        p0 = Vector((0.1, 0.03, z))
        d = Vector((math.cos(az), math.sin(az), rng.uniform(-0.1, 0.5)))
        mb.tube([p0, p0 + d * rng.uniform(0.5, 1.1)], [0.14, 0.05], 5, colfn)
    return mb


# ------------------------------------------------------------------- rocks
def _hull_rock(mb, centre, size, seed, flat=1.0, n=46, lichen=True, mat=0):
    """Angular rock: convex hull of jittered ellipsoid points, dented with noise."""
    import bmesh
    rng = random.Random(seed)
    bm = bmesh.new()
    for _ in range(n):
        d = Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1))).normalized()
        d = Vector((d.x * size.x, d.y * size.y, d.z * size.z * flat))
        d *= rng.uniform(0.7, 1.0)
        if d.z > size.z * flat * 0.55:
            d.z = size.z * flat * (0.55 + 0.2 * (d.z / (size.z * flat) - 0.55))   # flattish top
        bm.verts.new(d)
    bmesh.ops.convex_hull(bm, input=bm.verts)
    for v in list(bm.verts):
        if not v.link_faces:
            bm.verts.remove(v)
    bm.verts.ensure_lookup_table()
    zmin = min(v.co.z for v in bm.verts)
    zmax = max(v.co.z for v in bm.verts)
    for v in bm.verts:
        k = noise.noise(v.co * (1.4 / max(size.x, 0.5)) + Vector((seed, 0, 0)))
        v.co += v.co.normalized() * k * 0.12 * size.length / 1.7
    granite = [lin("#8c877e"), lin("#a29a89"), lin("#6f6b65")]
    lichen_c = [lin("#9a9a58"), lin("#b48c4c"), lin("#c9c4a8")]
    soil = lin("#544b40")
    for f in bm.faces:
        c = f.calc_center_median()
        h = (c.z - zmin) / max(zmax - zmin, 1e-3)
        g = granite[int((noise.noise(c * 0.9 + Vector((0, seed, 0))) + 1) * 1.5) % 3]
        col = list(g)
        if lichen and f.normal.z > 0.45 and noise.noise(c * 1.7 + Vector((seed, seed, 0))) > 0.15:
            l = lichen_c[int(abs(noise.noise(c * 3.1)) * 3) % 3]
            col = [col[i] * 0.35 + l[i] * 0.65 for i in range(3)]
        if h < 0.18:
            t = 1 - h / 0.18
            col = [col[i] * (1 - 0.6 * t) + soil[i] * 0.6 * t for i in range(3)]
        shade = 0.82 + 0.25 * h
        idx = [mb.add(centre + v.co - Vector((0, 0, zmin))) for v in f.verts]
        mb.face(idx, mat, [(0.0, 0.0)] * len(idx), [rgba(col, shade)] * len(idx), [tuple(f.normal)] * len(idx))
    bm.free()


def boulder(name, seed, size):
    mb = MB(seed)
    _hull_rock(mb, Vector((0, 0, 0)), size, seed)
    return mb


def rock_slab(name, seed):
    mb = MB(seed)
    _hull_rock(mb, Vector((0, 0, 0)), Vector((4.0, 2.6, 1.3)), seed, flat=0.55, n=60)
    return mb


def scree(name, seed):
    mb = MB(seed)
    rng = random.Random(seed)
    for k in range(12):
        c = Vector((rng.gauss(0, 1.2), rng.gauss(0, 0.9), 0))
        s = rng.uniform(0.2, 0.55)
        _hull_rock(mb, c, Vector((s * rng.uniform(0.8, 1.4), s, s * 0.7)), seed + k * 7, n=12, lichen=False)
    return mb


# ----------------------------------------------------------- materials
def _nodes(mat):
    try:
        mat.use_nodes = True
    except Exception:
        pass
    return mat.node_tree


def bark_material(name, roughness=0.92):
    mat = bpy.data.materials.new(name)
    nt = _nodes(mat)
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = 0.0
    mat.use_backface_culling = True
    attr = nt.nodes.new("ShaderNodeVertexColor")
    attr.layer_name = "Col"
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
    mix.inputs[0].default_value = 1.0
    mix.inputs[6].default_value = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(attr.outputs["Color"], mix.inputs[7])
    nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    return mat


def foliage_material(name, image, roughness=0.78):
    mat = bpy.data.materials.new(name)
    nt = _nodes(mat)
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = 0.0
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = image
    tex.interpolation = "Linear"
    attr = nt.nodes.new("ShaderNodeVertexColor")
    attr.layer_name = "Col"
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
    mix.inputs[0].default_value = 1.0
    nt.links.new(tex.outputs["Color"], mix.inputs[6])
    nt.links.new(attr.outputs["Color"], mix.inputs[7])
    nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    rnd = nt.nodes.new("ShaderNodeMath")
    rnd.operation = "ROUND"                 # glTF exporter: alphaMode MASK, cutoff 0.5
    nt.links.new(tex.outputs["Alpha"], rnd.inputs[0])
    nt.links.new(rnd.outputs[0], bsdf.inputs["Alpha"])
    mat.use_backface_culling = False        # -> doubleSided
    try:
        mat.surface_render_method = "DITHERED"
    except Exception:
        pass
    return mat


# ---------------------------------------------------------------- catalog
def species_list():
    T = lambda shape, seed: ("broad", shape, seed)
    return [
        # id, builder, foliage texture spec, kind, habitats, notes
        ("spruce-a", lambda: spruce_tree("spruce-a", 101), ("conifer", "#2b4228", "#4f6d3a", 2.2), "tree",
         ["mirkwood", "conifer", "slope"], "Norway spruce, narrow and drooping"),
        ("spruce-b", lambda: spruce_tree("spruce-b", 102, height=19.5, max_len=2.8, per=5, droop=0.45,
                                         tint=(0.92, 0.95, 0.92)),
         ("conifer", "#2d4429", "#52703c", 2.2), "tree", ["mirkwood", "conifer", "slope"], "Older spruce, more droop"),
        ("fir", lambda: spruce_tree("fir", 103, height=12.0, crown_base=0.6, max_len=2.3, whorl=0.55, per=6,
                                    droop=0.12, bark="#5b5048", young=True),
         ("conifer", "#30502f", "#5a7f45", 2.0), "tree", ["conifer", "slope", "mirkwood"], "Young fir, dense and regular"),
        ("pine-a", lambda: pine_tree("pine-a", 104), ("pine",), "tree", ["conifer", "hills", "slope"],
         "Scots pine: bare orange upper trunk, flat crown"),
        ("pine-b", lambda: pine_tree("pine-b", 105, height=17.5), ("pine",), "tree", ["conifer", "hills", "slope"],
         "Scots pine, shorter and leaning"),
        ("oak-a", lambda: broadleaf_tree("oak-a", 106, height=16, trunk_h=3.8, trunk_r=0.55, crown_r=7.2, crown_h=11,
                                         n_limbs=6, limb_up=math.radians(28), limb_len=6.8, cards=250, card_size=2.3,
                                         bark="#5e554b", gnarl=0.35), T("oak", 106), "tree",
         ["broadleaf", "mirkwood", "grassland"], "Broad, gnarled oak"),
        ("oak-b", lambda: broadleaf_tree("oak-b", 107, height=14, trunk_h=3.0, trunk_r=0.5, crown_r=6.4, crown_h=10,
                                         n_limbs=5, limb_up=math.radians(34), limb_len=6.0, cards=230, card_size=2.2,
                                         bark="#5a5148", gnarl=0.4, lean=0.15), T("oak", 107), "tree",
         ["broadleaf", "mirkwood", "grassland"], "Lower, leaning oak"),
        ("beech-a", lambda: broadleaf_tree("beech-a", 108, height=18, trunk_h=5.5, trunk_r=0.42, crown_r=6.0,
                                           crown_h=12.5, n_limbs=8, limb_up=math.radians(52), limb_len=5.5, cards=270,
                                           card_size=2.2, bark="#8e8c86", gnarl=0.08, ground="#5c5a55"),
         T("beech", 108), "tree", ["broadleaf", "mirkwood"], "Smooth grey beech, dome crown"),
        ("beech-b", lambda: broadleaf_tree("beech-b", 109, height=16, trunk_h=4.6, trunk_r=0.38, crown_r=5.4,
                                           crown_h=11, n_limbs=7, limb_up=math.radians(55), limb_len=5.0, cards=240,
                                           card_size=2.1, bark="#8a8882", gnarl=0.1, ground="#5c5a55",
                                           tint=(1.0, 1.0, 0.95)),
         T("beech", 109), "tree", ["broadleaf", "mirkwood"], "Beech, slimmer"),
        ("birch-a", lambda: broadleaf_tree("birch-a", 110, height=14, trunk_h=6.5, trunk_r=0.2, crown_r=3.2, crown_h=9,
                                           n_limbs=7, limb_up=math.radians(58), limb_len=3.6, cards=190, card_size=1.6,
                                           bark="#ffffff", gnarl=0.06, hang=0.6, sub=False, marks=birch_marks(110),
                                           ground="#3a3632"), T("birch", 110), "tree",
         ["broadleaf", "hills", "grassland", "riverside"], "Silver birch, airy, drooping twigs"),
        ("birch-b", lambda: broadleaf_tree("birch-b", 111, height=12.5, trunk_h=5.2, trunk_r=0.17, crown_r=2.8,
                                           crown_h=8.5, n_limbs=6, limb_up=math.radians(62), limb_len=3.2, cards=170,
                                           card_size=1.5, bark="#ffffff", gnarl=0.08, hang=0.7, lean=0.12, sub=False,
                                           marks=birch_marks(111), ground="#3a3632"), T("birch", 111), "tree",
         ["broadleaf", "hills", "grassland", "riverside"], "Young birch, leaning"),
        ("willow", lambda: willow_tree("willow", 112), ("willow",), "tree", ["riverside"],
         "Weeping willow: arching limbs, hanging leaf strands"),
        ("alder", lambda: broadleaf_tree("alder", 113, height=13, trunk_h=3.5, trunk_r=0.3, crown_r=3.6, crown_h=10,
                                         n_limbs=8, limb_up=math.radians(42), limb_len=3.6, cards=230, card_size=1.9,
                                         bark="#4e4944", gnarl=0.1, ground="#35302b"), T("alder", 113), "tree",
         ["riverside", "broadleaf"], "Alder, ovoid crown, dark round leaves"),
        ("hazel", lambda: shrub("hazel", 114, height=2.6, stems=6, spread=1.9, cards=118, card_size=1.3, bark="#6a5646"),
         T("hazel", 114), "bush", ["broadleaf", "grassland", "riverside"], "Multi-stemmed hazel"),
        ("juniper", lambda: shrub("juniper", 115, height=1.45, stems=4, spread=0.8, cards=125, card_size=0.95,
                                  bark="#5a4a3c", conifer=True),
         ("conifer", "#3f5a4d", "#6c8a74", 1.0), "bush", ["hills", "slope", "grassland"], "Common juniper"),
        ("dead-snag", lambda: dead_snag("dead-snag", 116), None, "dead", ["desolation", "mirkwood"],
         "Bare, weathered dead tree"),
        ("burnt-stump", lambda: burnt_stump("burnt-stump", 117), None, "dead", ["desolation"],
         "Charred, splintered stump (Desolation of Smaug)"),
        ("boulder-a", lambda: boulder("boulder-a", 118, Vector((1.6, 1.3, 1.1))), None, "rock",
         ["slope", "scree", "hills", "grassland"], "Boulder ~3 m"),
        ("boulder-b", lambda: boulder("boulder-b", 119, Vector((3.0, 2.2, 1.9))), None, "rock",
         ["slope", "scree", "hills"], "Large boulder ~6 m"),
        ("boulder-c", lambda: boulder("boulder-c", 120, Vector((0.85, 0.7, 0.6))), None, "rock",
         ["slope", "scree", "hills", "grassland"], "Small boulder ~1.5 m"),
        ("rock-slab", lambda: rock_slab("rock-slab", 121), None, "rock", ["hills", "slope", "grassland"],
         "Low flat outcrop ~8 m"),
        ("scree", lambda: scree("scree", 122), None, "rock", ["scree", "slope"], "Cluster of small stones ~4 m"),
    ]


_TEX_CACHE: dict = {}


def foliage_image(spec, model_id):
    if spec[0] == "broad":
        key = ("broad", spec[1], spec[2] % 2)
        if key not in _TEX_CACHE:
            _TEX_CACHE[key] = broadleaf_texture(f"leaves_{spec[1]}_{spec[2] % 2}", spec[1], 1000 + spec[2] % 2)
    elif spec[0] == "conifer":
        key = spec
        if key not in _TEX_CACHE:
            nl = (14, 19) if spec[3] < 1.5 else (18, 24)
            _TEX_CACHE[key] = conifer_texture(f"needles_{model_id}", 2000 + len(_TEX_CACHE), spec[1], spec[2],
                                              aspect=spec[3], needle_len=nl, branchlet=0.8 if spec[3] < 1.5 else 1.0)
    elif spec[0] == "pine":
        key = spec
        if key not in _TEX_CACHE:
            _TEX_CACHE[key] = pine_texture("needles_pine", 3001)
    else:
        key = spec
        if key not in _TEX_CACHE:
            _TEX_CACHE[key] = willow_texture("leaves_willow", 4001)
    return _TEX_CACHE[key]


# ------------------------------------------------------------------ export
def export_glb(obj, path):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    op = bpy.ops.export_scene.gltf
    avail = set(op.get_rna_type().properties.keys())
    want = {
        "filepath": path, "export_format": "GLB", "use_selection": True, "export_yup": True,
        "export_apply": True, "export_materials": "EXPORT", "export_normals": True, "export_tangents": False,
        "export_texcoords": True, "export_vertex_color": "MATERIAL", "export_all_vertex_colors": False,
        "export_image_format": "AUTO", "export_extras": False, "export_cameras": False, "export_lights": False,
        "export_animations": False, "export_skins": False, "export_morph": False,
    }
    op(**{k: v for k, v in want.items() if k in avail})


def inspect_glb(path):
    import struct
    data = open(path, "rb").read()
    magic, ver, total = struct.unpack_from("<4sII", data, 0)
    jlen, jtype = struct.unpack_from("<II", data, 12)
    js = json.loads(data[20:20 + jlen])
    tris = 0
    attrs = set()
    for m in js["meshes"]:
        for p in m["primitives"]:
            acc = js["accessors"][p["indices"]]
            tris += acc["count"] // 3
            attrs |= set(p["attributes"].keys())
    mats = [(m.get("name"), m.get("alphaMode", "OPAQUE"), m.get("alphaCutoff"), m.get("doubleSided", False),
             "baseColorTexture" in m.get("pbrMetallicRoughness", {})) for m in js.get("materials", [])]
    tex_sizes = []
    for img in js.get("images", []):
        bv = js["bufferViews"][img["bufferView"]]
        off = 20 + jlen + 8 + bv.get("byteOffset", 0)
        w, h = struct.unpack_from(">II", data, off + 16)
        tex_sizes.append(f"{w}x{h}")
    return {"magic": magic.decode(), "version": ver, "tris": tris, "attributes": sorted(attrs), "materials": mats,
            "textures": tex_sizes, "bytes": total, "meshes": len(js["meshes"]), "nodes": len(js["nodes"])}


# ------------------------------------------------------------------ preview
def _rewire_vertex_colours(obj):
    """Blender's importer keeps COLOR_0 but doesn't wire it; three.js multiplies it in."""
    attrs = obj.data.color_attributes
    if not len(attrs):
        return
    name = attrs[0].name
    for mat in obj.data.materials:
        nt = mat.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf is None:
            continue
        sock = bsdf.inputs["Base Color"]
        src = sock.links[0].from_socket if sock.links else None
        base = tuple(sock.default_value)
        attr = nt.nodes.new("ShaderNodeVertexColor")
        attr.layer_name = name
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
        mix.inputs[0].default_value = 1.0
        if src is not None:
            nt.links.new(src, mix.inputs[6])
        else:
            mix.inputs[6].default_value = base
        nt.links.new(attr.outputs["Color"], mix.inputs[7])
        nt.links.new(mix.outputs[2], sock)
        try:
            mat.surface_render_method = "DITHERED"
        except Exception:
            pass


def _clear():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)


def _setup_scene(res, cam_loc, cam_rot, lens, ortho=None):
    scene = bpy.context.scene
    bpy.ops.mesh.primitive_plane_add(size=600, location=(0, 0, 0))
    ground = bpy.context.active_object
    gm = bpy.data.materials.new("ground")
    gb = next(n for n in _nodes(gm).nodes if n.type == "BSDF_PRINCIPLED")
    gb.inputs["Base Color"].default_value = lin("#6f7a4c") + (1.0,)
    gb.inputs["Roughness"].default_value = 1.0
    ground.data.materials.append(gm)
    sun_data = bpy.data.lights.new("sun", type="SUN")
    sun_data.energy = 4.5
    sun_data.angle = math.radians(2.5)
    sun = bpy.data.objects.new("sun", sun_data)
    sun.rotation_euler = (math.radians(48), math.radians(-12), math.radians(-38))
    scene.collection.objects.link(sun)
    world = bpy.data.worlds.new("sky")
    scene.world = world
    wt = _nodes(world)
    bg = next(n for n in wt.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = lin("#a8c8e6") + (1.0,)
    bg.inputs["Strength"].default_value = 1.0
    cam_data = bpy.data.cameras.new("cam")
    cam_data.lens = lens
    if ortho:
        cam_data.type = "ORTHO"
        cam_data.ortho_scale = ortho
    cam = bpy.data.objects.new("cam", cam_data)
    cam.location = cam_loc
    cam.rotation_euler = cam_rot
    scene.collection.objects.link(cam)
    scene.camera = cam
    scene.render.engine = "BLENDER_EEVEE"
    try:
        scene.eevee.taa_render_samples = 48
        scene.eevee.use_shadows = True
    except Exception:
        pass
    scene.render.resolution_x, scene.render.resolution_y = res
    try:
        scene.view_settings.view_transform = "AgX"
    except Exception:
        pass


def _import_at(path, x, y=0.0):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    for o in set(bpy.data.objects) - before:
        if o.parent is None:
            o.location.x += x
            o.location.y += y
        if o.type == "MESH":
            _rewire_vertex_colours(o)


def preview(entries, out_png, closeup_png):
    _clear()
    trees = [e for e in entries if e["kind"] == "tree"]
    others = [e for e in entries if e["kind"] != "tree"]
    x = 0.0
    for e in trees:
        x += e["radius_m"] + 1.0
        _import_at(e["path"], x, 0.0)
        x += e["radius_m"] + 1.0
    width = x
    x2 = 0.0
    for e in others:
        x2 += e["radius_m"] + 1.5
        _import_at(e["path"], x2 + (width - 70) / 2, -45.0)
        x2 += e["radius_m"] + 1.5
    _setup_scene((2600, 1100), (width / 2, -200.0, 62.0), (math.radians(76), 0, 0), 50, ortho=width * 1.02)
    bpy.context.scene.render.filepath = out_png
    bpy.ops.render.render(write_still=True)

    _clear()
    for w in list(bpy.data.worlds):
        bpy.data.worlds.remove(w)
    order = ["spruce-a", "oak-a", "pine-a", "willow"]
    close = sorted([e for e in entries if e["id"] in order], key=lambda e: order.index(e["id"]))
    xs = [-6.0, 10.0, 28.0, 44.0]
    for e, xx in zip(close, xs):
        _import_at(e["path"], xx)
    _setup_scene((1800, 900), (19.0, -46.0, 10.0), (math.radians(86), 0, 0), 32)
    bpy.context.scene.render.filepath = closeup_png
    bpy.ops.render.render(write_still=True)


# --------------------------------------------------------------------- main
def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--preview", default=None)
    ap.add_argument("--only", default=None, help="comma-separated ids")
    a = ap.parse_args(argv)
    out = os.path.abspath(a.out)
    os.makedirs(out, exist_ok=True)
    _clear()
    random.seed(1)
    only = set(a.only.split(",")) if a.only else None
    catalog, entries = [], []
    for sid, build, tex, kind, habitats, notes in species_list():
        if only and sid not in only:
            continue
        mb = build()
        if tex is None:
            mats = [bark_material(f"{sid}_bark" if kind != "rock" else f"{sid}_stone",
                                  0.9 if kind == "rock" else 0.95)]
            for i in range(len(mb.mat)):
                mb.mat[i] = 0
        else:
            img = foliage_image(tex, sid)
            mats = [bark_material(f"{sid}_bark"), foliage_material(f"{sid}_foliage", img)]
        obj = mb.to_object(sid, mats, smooth=(kind != "rock"))
        path = os.path.join(out, f"{sid}.glb")
        export_glb(obj, path)
        info = inspect_glb(path)
        xs = [v[0] for v in mb.v]
        ys = [v[1] for v in mb.v]
        zs = [v[2] for v in mb.v]
        height = max(zs)
        radius = max(max(abs(min(xs)), abs(max(xs))), max(abs(min(ys)), abs(max(ys))))
        print(f"[veg] {sid:12s} {info['tris']:5d} tris  h={height:5.1f} r={radius:4.1f}  {info['materials']} "
              f"tex={info['textures']} attrs={info['attributes']}")
        catalog.append({"id": sid, "file": f"{sid}.glb", "kind": kind, "height_m": round(height, 2),
                        "radius_m": round(radius, 2), "habitats": habitats, "notes": notes})
        entries.append({"id": sid, "path": path, "kind": kind, "radius_m": radius, "info": info})
        bpy.data.objects.remove(obj, do_unlink=True)
    if not only:
        with open(os.path.join(out, "catalog.json"), "w", encoding="utf-8") as fh:
            json.dump(catalog, fh, indent=1)
    if a.preview:
        p = os.path.abspath(a.preview)
        preview(entries, p, p.replace(".png", "_closeup.png"))
        print(f"[veg] preview -> {p}")


if __name__ == "__main__":
    main()
