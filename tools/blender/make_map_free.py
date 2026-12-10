"""Ardacarta map-scale settlements of the Free Peoples (campaign-map pieces).

Run headless:
  "C:\\Program Files\\Blender Foundation\\Blender 5.3\\blender.exe" -b --factory-startup \\
      -P tools/blender/make_map_free.py -- --out client/src/assets/models/map/free --preview <dir>

Hero pieces (Minas Tirith, Edoras, Helm's Deep, Rivendell, Caras Galadhon, the Grey Havens,
Hobbiton, Bree, Lake-town, Dol Amroth, Pelargir, the Elvenking's halls, Beorn's hall) and
generic culture kits. Designs are original, worked out from Tolkien's text only (chapter
references in catalog.json); no film, game or painting designs are copied.

Conventions (glTF side): real-world metres, +Y up, origin at the ground centre, the front
or main gate facing +Z, a base reaching 10 m below y=0 so pieces sit on slopes.
One mesh per glb, at most 4 materials. Textures are generated with numpy (deterministic,
no downloads); vertex colours (COLOR_0, RGB) carry tints and baked shading and are
multiplied into the base colour.
"""
import argparse
import json
import math
import os
import random
import sys

import bpy
import numpy as np
from mathutils import Vector, noise

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_architecture as arch  # noqa: E402  (texture generators, export helpers)

COL = arch.COL
WHITE, STONE, SLATE, THATCH, TIMBER, GOLD, TURF, ROCK, PAINT = range(9)
ROCKP, GRASSP = 9, 10           # photo-scanned CC0 rock and grass (procedural fallback)
GLOW = 11                       # light itself (flowers of light, hoarded light): vertex-coloured; the client makes it shine
GROUND_TEX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "client", "src", "assets",
                          "textures", "ground")


def cc0(tid, size, tone, contrast=1.0, sat=0.35):
    """A CC0 photo-scanned set from the ground-texture catalogue (Poly Haven / ambientCG, sources in its
    catalog.json), resized to `size` and re-toned to the mean colour `tone`, keeping its detail.
    Returns (rgb, normal) or None when the catalogue or the set is missing."""
    cpath = os.path.join(GROUND_TEX, "catalog.json")
    if not os.path.exists(cpath):
        return None
    e = next((x for x in json.load(open(cpath, encoding="utf-8")) if x["id"] == tid), None)
    if e is None:
        return None
    px = []
    for key in ("albedo", "normal"):
        fp = os.path.join(GROUND_TEX, e[key])
        if not os.path.exists(fp):
            return None
        img = bpy.data.images.load(fp)
        img.scale(size, size)
        a = np.empty(size * size * 4, np.float32)
        img.pixels.foreach_get(a)
        bpy.data.images.remove(img)
        px.append(a.reshape(size, size, 4)[..., :3].copy())
    rgb, nrm = px
    lum = rgb.mean(-1, keepdims=True)
    detail = lum / max(float(lum.mean()), 1e-4)
    chroma = rgb / np.maximum(lum, 1e-4)
    chroma = 1 + (chroma - chroma.reshape(-1, 3).mean(0)) * sat
    out = np.array(tone, np.float32) * (1 + (detail - 1) * contrast) * chroma
    return np.clip(out, 0, 1).astype(np.float32), nrm


# ============================================================ textures
def thatch(size, seed, base=(0.68, 0.57, 0.35)):
    rng = np.random.default_rng(seed)
    fib = arch.tile_noise(size, 6, rng, 5, 0.6, aspect=(10, 1))          # long straw fibres (along u)
    fib2 = arch.tile_noise(size, 12, rng, 4, 0.55, aspect=(14, 1))
    blot = arch.tile_noise(size, 5, rng, 4, 0.5)
    v = np.arange(size, dtype=np.float32)[:, None] / size
    course = (v * 10.0) % 1.0                                             # 10 courses per repeat
    edge = np.clip((course - 0.82) / 0.18, 0, 1)                         # shadow at each course butt
    b = np.array(base, np.float32)
    col = b * (0.72 + 0.5 * fib)[..., None] * (0.9 + 0.2 * fib2)[..., None]
    col *= (1 - 0.35 * edge)[..., None]
    moss = np.clip((blot - 0.62) / 0.2, 0, 1)[..., None] * 0.35
    col = col * (1 - moss) + np.array([0.33, 0.36, 0.18], np.float32) * moss
    h = 0.55 * fib + 0.25 * fib2 - 0.35 * edge
    return np.clip(col, 0, 1), arch.normal_from_height(h.astype(np.float32), 2.5)


def turf(size, seed):
    rng = np.random.default_rng(seed)
    n1 = arch.tile_noise(size, 6, rng, 6, 0.55)
    n2 = arch.tile_noise(size, 40, rng, 3, 0.5)
    n3 = arch.tile_noise(size, 3, rng, 3, 0.5)
    g = np.array([0.29, 0.40, 0.17], np.float32)
    dry = np.array([0.46, 0.45, 0.24], np.float32)
    col = g + (dry - g) * np.clip(n3 * 1.6 - 0.5, 0, 1)[..., None] * 0.55
    col = col * (0.78 + 0.42 * n1)[..., None] * (0.9 + 0.2 * n2)[..., None]
    return np.clip(col, 0, 1), arch.normal_from_height((0.6 * n1 + 0.4 * n2).astype(np.float32), 1.4)


def paint(size, seed):
    """Neutral light surface that takes its colour from vertex tints."""
    rng = np.random.default_rng(seed)
    n1 = arch.tile_noise(size, 8, rng, 5, 0.55)
    n2 = arch.tile_noise(size, 48, rng, 3, 0.5)
    v = 0.82 * (0.9 + 0.16 * n1) * (0.95 + 0.08 * n2)
    col = np.repeat(v[..., None], 3, -1)
    return np.clip(col, 0, 1).astype(np.float32), arch.normal_from_height((0.5 * n1 + 0.5 * n2).astype(np.float32), 0.8)


def gold(size, seed):
    col, n = thatch(size, seed, base=(0.86, 0.62, 0.22))
    return np.clip(col * 1.08, 0, 1), n


class Mat:
    def __init__(self, bmat, scale):
        self.bmat, self.scale = bmat, scale


def build_materials(s):
    w_rgb, w_n = arch.ashlar(s, 7, 611, (0.86, 0.85, 0.80), 3 if s <= 512 else 5, (1.6, 3.2))
    st_rgb, st_n = arch.ashlar(s, 8, 612, (0.62, 0.58, 0.51), 3 if s <= 512 else 5)
    sl_rgb, sl_n = arch.slate(s, 613)
    sl_rgb = np.clip(sl_rgb * np.array([1.46, 1.4, 1.32], np.float32), 0, 1)   # lighter, warmer: dark slate under the blue sky read navy
    th_rgb, th_n = thatch(s, 614)
    ti_rgb, ti_n = arch.timber(s, 615)
    go_rgb, go_n = gold(s, 616)
    tu_rgb, tu_n = turf(s, 617)
    ro_rgb, ro_n = arch.rock(s, 618)
    pa_rgb, pa_n = paint(s, 619)
    img = arch.make_image
    tm = arch.textured_material
    m = {
        WHITE: Mat(tm("free_white_stone", img("free_white_stone", w_rgb), img("free_white_stone_n", w_n, True), 0.8), 7.0),
        STONE: Mat(tm("free_stone", img("free_stone", st_rgb), img("free_stone_n", st_n, True), 0.85), 6.0),
        SLATE: Mat(tm("free_slate", img("free_slate", sl_rgb), img("free_slate_n", sl_n, True), 0.7), 5.0),
        THATCH: Mat(tm("free_thatch", img("free_thatch", th_rgb), img("free_thatch_n", th_n, True), 0.95), 5.0),
        TIMBER: Mat(tm("free_timber", img("free_timber", ti_rgb), img("free_timber_n", ti_n, True), 0.85, 0.6), 5.0),
        GOLD: Mat(tm("free_gold", img("free_gold", go_rgb), img("free_gold_n", go_n, True), 0.38), 4.0),
        TURF: Mat(tm("free_turf", img("free_turf", tu_rgb), img("free_turf_n", tu_n, True), 0.97), 40.0),
        ROCK: Mat(tm("free_rock", img("free_rock", ro_rgb), img("free_rock_n", ro_n, True), 0.92, 1.2), 32.0),
        PAINT: Mat(tm("free_paint", img("free_paint", pa_rgb), img("free_paint_n", pa_n, True), 0.8, 0.5), 24.0),
    }
    bsdf = next(n for n in m[GOLD].bmat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Metallic"].default_value = 0.7
    # Hero materials from photo-scanned CC0 sets: pale granite (rock-granite, Poly Haven rock_face_03)
    # and grass (grass-lush, ambientCG Grass004), re-toned; procedural fallback if they are missing.
    rp = cc0("rock-granite", s, (0.76, 0.74, 0.7), contrast=1.15) or (np.clip(ro_rgb * 1.72, 0, 1), ro_n)
    gp = cc0("grass-lush", s, (0.36, 0.47, 0.2), contrast=0.85, sat=0.5) or (tu_rgb, tu_n)
    m[ROCKP] = Mat(tm("free_rock_pale", img("free_rock_pale", rp[0]), img("free_rock_pale_n", rp[1], True), 0.9), 36.0)
    m[GRASSP] = Mat(tm("free_grass", img("free_grass", gp[0]), img("free_grass_n", gp[1], True), 0.97), 30.0)
    # light: a plain pale surface; its vertex colour is the colour of its light (settlements.js: the "vc-glow" kind)
    m[GLOW] = Mat(tm("free_glow", img("free_glow", np.full((8, 8, 3), 0.92, np.float32)), None, 0.55), 24.0)
    return m


# ============================================================ builder
def _rgb(c):
    if isinstance(c, (int, float)):
        return (float(c),) * 3
    return tuple(float(v) for v in c)


def leaf(c):
    """Foliage in paint takes the deep, saturated greens of the map's own trees (forest.js): the
    palettes below were written pale, and lit by the blue sky they read as teal. Clearly green colours
    only - not pale lights, dead reeds or yellow."""
    r, g, b = c
    if g > r * 1.15 and g > b + 0.06 and g < 0.75:
        return (r * 0.3, g * 0.38, b * 0.17)
    return c


def mul(c, k):
    c = _rgb(c)
    return (c[0] * k, c[1] * k, c[2] * k)


class B:
    """Faces in the game frame (X right, Y up, Z front); flat shading, per-face colour."""

    def __init__(self, seed):
        self.rng = random.Random(seed)
        self.V, self.F, self.M, self.C = [], [], [], []

    def face(self, pts, mat, col=1.0, d=None, away=None, to=None):
        pts = [Vector(p) for p in pts]
        n = arch.newell(pts)
        if n.length < 1e-9:
            return
        want = None
        if d is not None:
            want = Vector(d)
        else:
            cen = sum(pts, Vector()) / len(pts)
            if away is not None:
                want = cen - Vector(away)
            elif to is not None:
                want = Vector(to) - cen
        if want is not None and n.dot(want) < 0:
            pts = pts[::-1]
        base = len(self.V)
        c = _rgb(col)
        if mat == PAINT:
            c = leaf(c)
        for p in pts:
            self.V.append(p)
            self.C.append(c)
        self.F.append(list(range(base, base + len(pts))))
        self.M.append(mat)

    def tris(self):
        return sum(len(f) - 2 for f in self.F)

    def finish(self, name, mats):
        me = bpy.data.meshes.new(name)
        me.from_pydata([(v.x, -v.z, v.y) for v in self.V], [], self.F)
        used = sorted(set(self.M))
        assert len(used) <= 4, (name, used)
        remap = {m: i for i, m in enumerate(used)}
        for m in used:
            me.materials.append(mats[m].bmat)
        me.polygons.foreach_set("material_index", [remap[m] for m in self.M])
        uvs = [None] * len(self.V)
        for f, m in zip(self.F, self.M):
            sc = mats[m].scale
            pts = [self.V[i] for i in f]
            n = arch.newell(pts)
            ax = max(range(3), key=lambda k: abs(n[k]))
            for i, p in zip(f, pts):
                if ax == 1:
                    u, v = p.x, -p.z
                elif ax == 0:
                    u, v = (-p.z if n.x > 0 else p.z), p.y
                else:
                    u, v = (p.x if n.z > 0 else -p.x), p.y
                uvs[i] = (u / sc, v / sc)
        uvl = me.uv_layers.new(name="UVMap")
        loop_v = [0] * len(me.loops)
        me.loops.foreach_get("vertex_index", loop_v)
        uvl.data.foreach_set("uv", [c for vi in loop_v for c in uvs[vi]])
        ca = me.color_attributes.new(COL, "BYTE_COLOR", "CORNER")
        flat = []
        for vi in loop_v:
            r, g, bb = self.C[vi]
            flat += [min(1.0, max(0.02, r)), min(1.0, max(0.02, g)), min(1.0, max(0.02, bb)), 1.0]
        ca.data.foreach_set("color", flat)
        me.update()
        obj = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(obj)
        return obj


# ============================================================ primitives
def P(theta, r, cx=0.0, cz=0.0):
    """Polar point: theta measured from +Z toward +X."""
    return (cx + r * math.sin(theta), cz + r * math.cos(theta))


class Frame:
    """Local frame: yaw turns local +Z (front) to world (sin yaw, 0, cos yaw)."""

    def __init__(self, x, y, z, yaw):
        self.o = Vector((x, y, z))
        self.X = Vector((math.cos(yaw), 0, -math.sin(yaw)))
        self.Z = Vector((math.sin(yaw), 0, math.cos(yaw)))

    def __call__(self, u, v, w):
        return self.o + self.X * u + Vector((0, v, 0)) + self.Z * w


def obox(b, f, u0, u1, v0, v1, w0, w1, mat, col=1.0, top=True, bottom=False, sides=(True, True, True, True)):
    c = f((u0 + u1) / 2, (v0 + v1) / 2, (w0 + w1) / 2)
    q = [f(u0, v0, w0), f(u1, v0, w0), f(u1, v0, w1), f(u0, v0, w1),
         f(u0, v1, w0), f(u1, v1, w0), f(u1, v1, w1), f(u0, v1, w1)]
    sf = [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    for on, s in zip(sides, sf):
        if on:
            b.face([q[i] for i in s], mat, col, away=c)
    if top:
        b.face([q[4], q[5], q[6], q[7]], mat, mul(col, 1.05), d=(0, 1, 0))
    if bottom:
        b.face([q[0], q[1], q[2], q[3]], mat, mul(col, 0.6), d=(0, -1, 0))


def box(b, x0, x1, y0, y1, z0, z1, mat, col=1.0, top=True):
    obox(b, Frame(0, 0, 0, 0), x0, x1, y0, y1, z0, z1, mat, col, top)


def gable(b, f, w, d, h, pitch, wall_mat, roof_mat, wall_col=1.0, roof_col=1.0, over=0.7, base=-4.0,
          gable_mat=None, gable_col=None):
    """House: walls (w along local X, d along local Z) from `base` to h, ridge along local Z."""
    obox(b, f, -w / 2, w / 2, base, h, -d / 2, d / 2, wall_mat, wall_col, top=False)
    t = math.tan(math.radians(pitch))
    ry = h + w / 2 * t
    ey = h - over * t
    for s in (-1, 1):
        q = [f(s * (w / 2 + over), ey, -d / 2 - over), f(s * (w / 2 + over), ey, d / 2 + over),
             f(0, ry, d / 2 + over), f(0, ry, -d / 2 - over)]
        b.face(q, roof_mat, mul(roof_col, 0.92 if s < 0 else 1.0), away=f(0, h - 2, 0))
        b.face(q[::-1], roof_mat, mul(roof_col, 0.35), to=f(0, h - 2, 0))           # underside / eaves
    gm = gable_mat if gable_mat is not None else wall_mat
    gc = gable_col if gable_col is not None else wall_col
    for s in (-1, 1):
        b.face([f(-w / 2, h, s * d / 2), f(w / 2, h, s * d / 2), f(0, ry, s * d / 2)], gm, gc, away=f(0, h, 0))
    return ry


def hip(b, f, w, d, h, pitch, roof_mat, roof_col=1.0, over=0.6):
    """Hipped roof on a w x d block whose walls end at h."""
    t = math.tan(math.radians(pitch))
    hw, hd = w / 2 + over, d / 2 + over
    rise = min(hw, hd) * t
    ey = h - over * t
    ry = ey + rise
    rl = max(hd - hw, 0)
    rw = max(hw - hd, 0)
    corners = [f(-hw, ey, -hd), f(hw, ey, -hd), f(hw, ey, hd), f(-hw, ey, hd)]
    if rl > 0:
        r0, r1 = f(0, ry, -rl), f(0, ry, rl)
        faces = [[corners[0], corners[1], r0], [corners[1], corners[2], r1, r0],
                 [corners[2], corners[3], r1], [corners[3], corners[0], r0, r1]]
    else:
        r0, r1 = f(-rw, ry, 0), f(rw, ry, 0)
        faces = [[corners[0], corners[1], r1, r0], [corners[1], corners[2], r1],
                 [corners[2], corners[3], r0, r1], [corners[3], corners[0], r0]]
    cen = f(0, ey - 1, 0)
    for k, q in enumerate(faces):
        b.face(q, roof_mat, mul(roof_col, (0.88, 1.0, 0.95, 0.92)[k]), away=cen)
    b.face(corners, roof_mat, mul(roof_col, 0.3), d=(0, -1, 0))
    return ry


def prism(b, poly, y0, y1, mat, col=1.0, top=True, top_col=None, centre=None):
    """Vertical prism over a 2D polygon [(x, z)]."""
    n = len(poly)
    cx = sum(p[0] for p in poly) / n
    cz = sum(p[1] for p in poly) / n
    c = centre or (cx, (y0 + y1) / 2, cz)
    for i in range(n):
        a, e = poly[i], poly[(i + 1) % n]
        b.face([(a[0], y0, a[1]), (e[0], y0, e[1]), (e[0], y1, e[1]), (a[0], y1, a[1])], mat, col, away=c)
    if top:
        b.face([(p[0], y1, p[1]) for p in poly], mat, top_col if top_col is not None else mul(col, 1.05), d=(0, 1, 0))


def circle(cx, cz, r, n, phase=0.0):
    return [(cx + r * math.cos(phase + math.tau * k / n), cz + r * math.sin(phase + math.tau * k / n)) for k in range(n)]


def cyl(b, cx, cz, r, y0, y1, n, mat, col=1.0, top=True):
    prism(b, circle(cx, cz, r, n), y0, y1, mat, col, top)


def cone(b, cx, cz, r, y0, y1, n, mat, col=1.0):
    pts = circle(cx, cz, r, n)
    for i in range(n):
        a, e = pts[i], pts[(i + 1) % n]
        b.face([(a[0], y0, a[1]), (e[0], y0, e[1]), (cx, y1, cz)], mat, mul(col, 0.85 + 0.15 * math.cos(i)),
               away=(cx, y0, cz))
    b.face([(p[0], y0, p[1]) for p in pts], mat, mul(col, 0.3), d=(0, -1, 0))


def crown(b, cx, cz, r, y, n, h, mat, col, every=2):
    """Merlons around a circle top (tower crenellation)."""
    pts = circle(cx, cz, r, n)
    for i in range(0, n, every):
        a, e = pts[i], pts[(i + 1) % n]
        mx, mz = (a[0] + e[0]) / 2, (a[1] + e[1]) / 2
        yaw = math.atan2(mx - cx, mz - cz)
        L = math.hypot(e[0] - a[0], e[1] - a[1])
        obox(b, Frame(mx, y, mz, yaw), -L * 0.42, L * 0.42, 0, h, -0.9, 0.9, mat, col)


def tower(b, cx, cz, r, y0, h, wall_mat, roof_mat=None, col=1.0, roof_col=1.0, n=10, roof_h=None, crenel=False):
    cyl(b, cx, cz, r, y0, y0 + h, n, wall_mat, col, top=roof_mat is None)
    if roof_mat is not None:
        cone(b, cx, cz, r * 1.18, y0 + h, y0 + h + (roof_h or r * 2.2), n, roof_mat, roof_col)
    elif crenel:
        crown(b, cx, cz, r, y0 + h, n * 2, 2.4, wall_mat, col)


def ico(b, c, r, mat, col, squash=(1, 1, 1), sub=0, jitter=0.12):
    t = (1 + 5 ** 0.5) / 2
    V = [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t),
         (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]
    F = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2),
         (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11),
         (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    V = [Vector(v).normalized() for v in V]
    for _ in range(sub):
        cache, nf = {}, []

        def mid(i, j):
            k = (min(i, j), max(i, j))
            if k not in cache:
                V.append(((V[i] + V[j]) / 2).normalized())
                cache[k] = len(V) - 1
            return cache[k]
        for a, e, cc in F:
            ab, bc, ca = mid(a, e), mid(e, cc), mid(cc, a)
            nf += [(a, ab, ca), (e, bc, ab), (cc, ca, bc), (ab, bc, ca)]
        F = nf
    rng = b.rng
    pts = [Vector((c[0] + v.x * r * squash[0] * (1 + rng.uniform(-jitter, jitter)),
                   c[1] + v.y * r * squash[1] * (1 + rng.uniform(-jitter, jitter)),
                   c[2] + v.z * r * squash[2] * (1 + rng.uniform(-jitter, jitter)))) for v in V]
    for f in F:
        q = [pts[i] for i in f]
        nrm = arch.newell(q).normalized()
        light = 0.72 + 0.28 * max(0.0, nrm.y) + 0.08 * nrm.x
        b.face(q, mat, mul(col, light), away=c)


def tree(b, x, y, z, h, r, crown_col, trunk_col=(0.32, 0.24, 0.17), kind="round", mat=PAINT, trunk_mat=None):
    tm = trunk_mat if trunk_mat is not None else mat
    rng = b.rng
    cyl(b, x, z, max(0.4, r * 0.13), y - 2, y + h * (0.5 if kind != "cone" else 0.3), 5, tm, trunk_col, top=False)
    if kind == "cone":
        cone(b, x, z, r, y + h * 0.18, y + h, 7, mat, crown_col)
        cone(b, x, z, r * 0.72, y + h * 0.5, y + h * 1.06, 7, mat, mul(crown_col, 1.08))
    elif kind == "tall":
        ico(b, (x, y + h * 0.62, z), r, mat, crown_col, squash=(0.62, 1.5, 0.62))
    else:
        ico(b, (x, y + h * 0.66, z), r, mat, crown_col, squash=(1, 0.82, 1))
        ico(b, (x + r * rng.uniform(-0.5, 0.5), y + h * 0.8, z + r * rng.uniform(-0.5, 0.5)), r * 0.68, mat,
            mul(crown_col, 1.1), squash=(1, 0.85, 1))


def ring_wall(b, cx, cz, r, a0, a1, y0, y1, thick, mat, col=1.0, seg=18.0, gaps=(), merlon=0.0,
              inner_y0=None, inner_col=None):
    """Curved wall along a circle between angles a0..a1 (from +Z toward +X).
    gaps: list of (angle, half_width_m). merlon: spacing (m) of merlons on the outer edge."""
    n = max(2, int(abs(a1 - a0) * r / seg))
    iy0 = y0 if inner_y0 is None else inner_y0
    ic = inner_col if inner_col is not None else mul(col, 0.82)
    ro, ri = r + thick / 2, r - thick / 2
    on = []
    for i in range(n):
        t0 = a0 + (a1 - a0) * i / n
        t1 = a0 + (a1 - a0) * (i + 1) / n
        tm = (t0 + t1) / 2
        blocked = any(abs(math.atan2(math.sin(tm - g), math.cos(tm - g))) * r < hw for g, hw in gaps)
        on.append((t0, t1, not blocked))
    centre = (cx, (y0 + y1) / 2, cz)
    for i, (t0, t1, ok) in enumerate(on):
        if not ok:
            continue
        oa, ob = P(t0, ro, cx, cz), P(t1, ro, cx, cz)
        ia, ib = P(t0, ri, cx, cz), P(t1, ri, cx, cz)
        b.face([(oa[0], y0, oa[1]), (ob[0], y0, ob[1]), (ob[0], y1, ob[1]), (oa[0], y1, oa[1])], mat, col, away=centre)
        if y1 > iy0 + 0.1:
            b.face([(ia[0], iy0, ia[1]), (ib[0], iy0, ib[1]), (ib[0], y1, ib[1]), (ia[0], y1, ia[1])], mat, ic,
                   to=centre)
        b.face([(oa[0], y1, oa[1]), (ob[0], y1, ob[1]), (ib[0], y1, ib[1]), (ia[0], y1, ia[1])], mat, mul(col, 1.06),
               d=(0, 1, 0))
        prev_ok = on[i - 1][2] if i > 0 else False
        next_ok = on[i + 1][2] if i + 1 < len(on) else False
        for edge_t, ok2 in ((t0, prev_ok), (t1, next_ok)):
            if not ok2:
                o, ii = P(edge_t, ro, cx, cz), P(edge_t, ri, cx, cz)
                mid_t = (t0 + t1) / 2
                pm = P(mid_t, r, cx, cz)
                b.face([(o[0], y0, o[1]), (ii[0], y0, ii[1]), (ii[0], y1, ii[1]), (o[0], y1, o[1])], mat,
                       mul(col, 0.9), away=(pm[0], (y0 + y1) / 2, pm[1]))
        if merlon > 0:
            L = abs(t1 - t0) * ro
            k = max(1, int(L / merlon))
            for j in range(k):
                tt = t0 + (t1 - t0) * (j + 0.5) / k
                pm = P(tt, ro - 0.9, cx, cz)
                obox(b, Frame(pm[0], y1, pm[1], tt), -merlon * 0.28, merlon * 0.28, 0, 2.6, -0.9, 0.9, mat, col)
    return on


def path_wall(b, pts, y0_fn, h, thick, mat, col=1.0, closed=False, merlon=0.0, skip=()):
    """Straight-segment wall following [(x, z)], base from y0_fn(x, z), height h above it."""
    n = len(pts)
    m = n if closed else n - 1
    for i in range(m):
        if i in skip:
            continue
        a, e = pts[i], pts[(i + 1) % n]
        L = math.hypot(e[0] - a[0], e[1] - a[1])
        yaw = math.atan2(e[0] - a[0], e[1] - a[1])          # local +Z along the wall
        mx, mz = (a[0] + e[0]) / 2, (a[1] + e[1]) / 2
        yb = min(y0_fn(a[0], a[1]), y0_fn(e[0], e[1]), y0_fn(mx, mz))
        f = Frame(mx, yb, mz, yaw)
        obox(b, f, -thick / 2, thick / 2, -6, h + (y0_fn(mx, mz) - yb), -L / 2 - thick / 2, L / 2 + thick / 2, mat, col)
        if merlon > 0:
            k = max(1, int(L / merlon))
            top = h + (y0_fn(mx, mz) - yb)
            for j in range(k):
                w = -L / 2 + (j + 0.5) * L / k
                for s in (-1, 1):
                    obox(b, f, s * thick / 2 - 0.5, s * thick / 2 + 0.5, top, top + 2.4, w - merlon * 0.26,
                         w + merlon * 0.26, mat, col)


def field(b, x0, x1, z0, z1, nx, nz, fn, paint_fn, skirt=-10.0, keep=None, jitter=0.0):
    """Heightfield y = fn(x, z) as flat-shaded triangles; paint_fn(x, z, y, nrm) -> (mat, col).
    Faces where keep(x, z) is False are skipped. A skirt hangs from the outer edge. `jitter`
    (fraction of a cell) moves inner vertices off the grid so rock does not facet in diamonds."""
    xs = [x0 + (x1 - x0) * i / nx for i in range(nx + 1)]
    zs = [z0 + (z1 - z0) * j / nz for j in range(nz + 1)]
    dx, dz = (x1 - x0) / nx, (z1 - z0) / nz

    def vert(i, j):
        x, z = xs[i], zs[j]
        if jitter and 0 < i < nx and 0 < j < nz:
            x += dx * jitter * math.sin(i * 12.9898 + j * 78.233) * math.cos(i * 4.1 + j * 1.7)
            z += dz * jitter * math.sin(i * 39.346 + j * 11.135) * math.cos(i * 2.3 + j * 5.9)
        return x, z
    PV = [[vert(i, j) for i in range(nx + 1)] for j in range(nz + 1)]
    Y = [[fn(*PV[j][i]) + LIFT for i in range(nx + 1)] for j in range(nz + 1)]
    for j in range(nz):
        for i in range(nx):
            cxm, czm = (xs[i] + xs[i + 1]) / 2, (zs[j] + zs[j + 1]) / 2
            if keep is not None and not keep(cxm, czm):
                continue
            p00 = (PV[j][i][0], Y[j][i], PV[j][i][1])
            p10 = (PV[j][i + 1][0], Y[j][i + 1], PV[j][i + 1][1])
            p01 = (PV[j + 1][i][0], Y[j + 1][i], PV[j + 1][i][1])
            p11 = (PV[j + 1][i + 1][0], Y[j + 1][i + 1], PV[j + 1][i + 1][1])
            for tri in ((p00, p01, p11), (p00, p11, p10)):
                nrm = arch.newell([Vector(q) for q in tri]).normalized()
                if nrm.y < 0:
                    nrm = -nrm
                c = Vector(tri[0]) / 3 + Vector(tri[1]) / 3 + Vector(tri[2]) / 3
                mat, col = paint_fn(c.x, c.z, c.y, nrm)
                b.face(tri, mat, col, d=(0, 1, 0))
    if keep is None and skirt is not None:
        edges = [[(xs[i], Y[0][i], zs[0]) for i in range(nx + 1)], [(xs[nx], Y[j][nx], zs[j]) for j in range(nz + 1)],
                 [(xs[i], Y[nz][i], zs[nz]) for i in range(nx, -1, -1)], [(xs[0], Y[j][0], zs[j]) for j in range(nz, -1, -1)]]
        cen = ((x0 + x1) / 2, 0, (z0 + z1) / 2)
        for e in edges:
            for a, c in zip(e[:-1], e[1:]):
                mat, col = paint_fn(a[0], a[2], a[1], Vector((0, 1, 0)))
                b.face([a, c, (c[0], skirt, c[2]), (a[0], skirt, a[2])], mat, mul(col, 0.7), away=cen)


def radial(b, cx, cz, R, nr, na, fn, paint_fn, skirt=-10.0, rings=None, warp=None):
    """Disc heightfield; fn(x, z) -> y. Rings toward the rim (or at the given radii, starting at 0,
    each scaled by warp(theta, r) when given), skirt below the rim."""
    if rings is None:
        rings = [R * (k / nr) ** 0.85 for k in range(nr + 1)]
    nr = len(rings) - 1
    rows = []
    for rr in rings:
        if rr == 0:
            rows.append([(cx, fn(cx, cz) + LIFT, cz)] * na)
        else:
            row = []
            for a in range(na):
                th = math.tau * a / na
                r2 = rr * (warp(th, rr) if warp else 1.0)
                x, z = cx + r2 * math.sin(th), cz + r2 * math.cos(th)
                row.append((x, fn(x, z) + LIFT, z))
            rows.append(row)
    for k in range(nr):
        for a in range(na):
            a2 = (a + 1) % na
            quad = [rows[k][a], rows[k][a2], rows[k + 1][a2], rows[k + 1][a]]
            tris = [(quad[0], quad[2], quad[3])] if k == 0 else [(quad[0], quad[1], quad[2]), (quad[0], quad[2], quad[3])]
            for tri in tris:
                nrm = arch.newell([Vector(q) for q in tri]).normalized()
                if nrm.y < 0:
                    nrm = -nrm
                c = (Vector(tri[0]) + Vector(tri[1]) + Vector(tri[2])) / 3
                mat, col = paint_fn(c.x, c.z, c.y, nrm)
                b.face(tri, mat, col, d=(0, 1, 0))
    if skirt is not None:
        for a in range(na):
            p, q = rows[-1][a], rows[-1][(a + 1) % na]
            mat, col = paint_fn(p[0], p[2], p[1], Vector((0, 1, 0)))
            b.face([p, q, (q[0], skirt, q[2]), (p[0], skirt, p[2])], mat, mul(col, 0.7), away=(cx, 0, cz))


LIFT = 0.8          # built-in ground sits a little above y=0 so it never z-fights with the map terrain


def faded(fn, x0, x1, z0, z1, margin):
    """Blend a heightfield down to 0 over `margin` metres at the border of its patch."""
    def g(x, z):
        d = min(x - x0, x1 - x, z - z0, z1 - z)
        return fn(x, z) * smooth(0, margin, d)
    return g


def ribbon(b, pts, width, y_fn, mat, col, lift=0.6, step=None):
    """A flat strip following [(x, z)] on the ground (streams, roads), `lift` above the built-in
    ground (which sits LIFT above y_fn); `step` resamples the path so it hugs convex ground."""
    if step:
        dense = [pts[0]]
        for (ax, az), (bx, bz) in zip(pts[:-1], pts[1:]):
            n = max(1, int(math.hypot(bx - ax, bz - az) / step))
            dense += [(ax + (bx - ax) * k / n, az + (bz - az) * k / n) for k in range(1, n + 1)]
        pts = dense
    lift += LIFT
    for (ax, az), (bx, bz) in zip(pts[:-1], pts[1:]):
        L = math.hypot(bx - ax, bz - az) or 1
        nx, nz = -(bz - az) / L * width / 2, (bx - ax) / L * width / 2
        q = [(ax + nx, y_fn(ax + nx, az + nz) + lift, az + nz), (bx + nx, y_fn(bx + nx, bz + nz) + lift, bz + nz),
             (bx - nx, y_fn(bx - nx, bz - nz) + lift, bz - nz), (ax - nx, y_fn(ax - nx, az - nz) + lift, az - nz)]
        b.face(q, mat, col, d=(0, 1, 0))


def fbm(x, z, s, oct=4, seed=0.0):
    tot, amp, norm = 0.0, 1.0, 0.0
    for o in range(oct):
        tot += amp * noise.noise(Vector((x / s * 2 ** o + seed, z / s * 2 ** o - seed * 0.7, seed * 1.3)))
        norm += amp
        amp *= 0.5
    return tot / norm


def smooth(a, e, x):
    t = min(max((x - a) / (e - a), 0.0), 1.0)
    return t * t * (3 - 2 * t)


def ship(b, x, y, z, yaw, L, hull_col=(0.92, 0.92, 0.9), sail_col=(0.96, 0.95, 0.9), swan=False, mat=PAINT,
         dark=False):
    f = Frame(x, y, z, yaw)
    B_ = L * 0.2
    st = [(-L / 2, 0.15), (-L * 0.3, 0.42), (0, 0.5), (L * 0.25, 0.42), (L * 0.45, 0.18), (L / 2, 0.0)]
    deck = [f(-B_ * k, 2.6, w) for w, k in st] + [f(B_ * k, 2.6, w) for w, k in st[::-1][1:-1]]
    keel = [f(-B_ * k * 0.55, -1.6, w * 0.9) for w, k in st] + [f(B_ * k * 0.55, -1.6, w * 0.9) for w, k in st[::-1][1:-1]]
    n = len(deck)
    hc = mul(hull_col, 0.45) if dark else hull_col
    cen = f(0, 0.5, 0)
    for i in range(n):
        b.face([keel[i], keel[(i + 1) % n], deck[(i + 1) % n], deck[i]], mat, mul(hc, 0.85), away=cen)
    b.face(deck, mat, (0.55, 0.42, 0.28), d=(0, 1, 0))
    obox(b, f, -0.5, 0.5, 2.6, 2.6 + L * 0.62, -0.5, 0.5, mat, (0.35, 0.27, 0.2))           # mast
    sw, sh = L * 0.36, L * 0.38
    sail = [f(-sw / 2, 2.6 + L * 0.2, 1.0), f(sw / 2, 2.6 + L * 0.2, 1.0), f(sw / 2 * 0.86, 2.6 + L * 0.2 + sh, 1.6),
            f(-sw / 2 * 0.86, 2.6 + L * 0.2 + sh, 1.6)]
    b.face(sail, mat, sail_col, away=f(0, 2.6 + L * 0.4, -3))
    b.face(sail[::-1], mat, mul(sail_col, 0.8), to=f(0, 2.6 + L * 0.4, -3))
    if swan:
        pts = [(L / 2 - 1, 2.6), (L / 2 + 0.8, 4.5), (L / 2 + 1.0, 7.0), (L / 2 + 0.2, 9.2), (L / 2 - 1.2, 10.2)]
        for (w0, y0), (w1, y1) in zip(pts[:-1], pts[1:]):
            obox(b, Frame(*f(0, 0, (w0 + w1) / 2), yaw), -0.55, 0.55, min(y0, y1) - 0.3, max(y0, y1) + 0.3,
                 -0.7, 0.7, mat, hull_col)
        obox(b, f, -0.5, 0.5, 9.8, 10.8, L / 2 - 2.8, L / 2 - 0.9, mat, hull_col)
        obox(b, f, -0.25, 0.25, 10.0, 10.5, L / 2 - 3.8, L / 2 - 2.8, mat, (0.15, 0.12, 0.1))


# ============================================================ palettes
WHITE_C = (1.0, 1.0, 0.98)
GREENS = [(0.36, 0.52, 0.24), (0.30, 0.46, 0.22), (0.42, 0.56, 0.26), (0.27, 0.42, 0.25), (0.48, 0.58, 0.3)]
CONIFER = [(0.20, 0.34, 0.22), (0.24, 0.38, 0.24), (0.18, 0.31, 0.2)]


def grass_paint(x, z, y, nrm, rock_slope=0.62, tint=1.0):
    if nrm.y < rock_slope:
        return ROCK, mul((0.95, 0.93, 0.9), 0.75 + 0.3 * nrm.y)
    v = 0.86 + 0.14 * fbm(x, z, 60)
    return TURF, mul((v, v, v), tint)


# ============================================================ heroes
def house2(b, f, w, d, h, pitch, wall_mat, roof_mat, wall_col, roof_col, base=-4.0, hipped=False, over=0.6):
    """A house with no hidden faces (no eave undersides): walls base..h, gable (ridge along
    local Z) or hipped roof. Cheaper than gable()/hip() and reads the same from above."""
    obox(b, f, -w / 2, w / 2, base, h, -d / 2, d / 2, wall_mat, wall_col, top=False)
    t = math.tan(math.radians(pitch))
    if hipped:
        hw, hd = w / 2 + over, d / 2 + over
        ey = h - over * t
        ry = ey + min(hw, hd) * t
        rl, rw = max(hd - hw, 0), max(hw - hd, 0)
        c = [f(-hw, ey, -hd), f(hw, ey, -hd), f(hw, ey, hd), f(-hw, ey, hd)]
        if rl > 0:
            r0, r1 = f(0, ry, -rl), f(0, ry, rl)
            fs = [[c[0], c[1], r0], [c[1], c[2], r1, r0], [c[2], c[3], r1], [c[3], c[0], r0, r1]]
        else:
            r0, r1 = f(-rw, ry, 0), f(rw, ry, 0)
            fs = [[c[0], c[1], r1, r0], [c[1], c[2], r1], [c[2], c[3], r0, r1], [c[3], c[0], r0]]
        cen = f(0, ey - 1, 0)
        for k, q in enumerate(fs):
            b.face(q, roof_mat, mul(roof_col, (0.86, 1.0, 0.94, 0.9)[k]), away=cen)
        return ry
    ry = h + w / 2 * t
    ey = h - over * t
    for sgn in (-1, 1):
        q = [f(sgn * (w / 2 + over), ey, -d / 2 - over), f(sgn * (w / 2 + over), ey, d / 2 + over),
             f(0, ry, d / 2 + over), f(0, ry, -d / 2 - over)]
        b.face(q, roof_mat, mul(roof_col, 0.84 if sgn < 0 else 1.0), away=f(0, h - 2, 0))
    for sgn in (-1, 1):
        b.face([f(-w / 2, h, sgn * d / 2), f(w / 2, h, sgn * d / 2), f(0, ry, sgn * d / 2)], wall_mat, wall_col,
               away=f(0, h, 0))
    return ry


def bole(b, p0, p1, r0, r1, mat, col, n=7):
    """A tapered, many-sided limb or bough between two points (round, where a beam is square)."""
    p0, p1 = Vector(p0), Vector(p1)
    ax = p1 - p0
    if ax.length < 1e-6:
        return
    ax.normalize()
    ref = Vector((0, 1, 0)) if abs(ax.y) < 0.9 else Vector((1, 0, 0))
    u = ax.cross(ref).normalized()
    v = ax.cross(u).normalized()
    R0 = [p0 + (u * math.cos(math.tau * i / n) + v * math.sin(math.tau * i / n)) * r0 for i in range(n)]
    R1 = [p1 + (u * math.cos(math.tau * i / n + 0.3) + v * math.sin(math.tau * i / n + 0.3)) * r1 for i in range(n)]
    mid = (p0 + p1) / 2
    for i in range(n):
        j = (i + 1) % n
        b.face([R0[i], R0[j], R1[j], R1[i]], mat, col, away=mid)
    b.face(R1, mat, col, d=ax)


def beam(b, p0, p1, r, mat, col):
    """A square timber or bar between two points."""
    p0, p1 = Vector(p0), Vector(p1)
    ax = p1 - p0
    if ax.length < 1e-6:
        return
    ax.normalize()
    ref = Vector((0, 1, 0)) if abs(ax.y) < 0.9 else Vector((1, 0, 0))
    u = ax.cross(ref).normalized() * r
    v = ax.cross(u).normalized() * r
    R0 = [p0 + u + v, p0 - u + v, p0 - u - v, p0 + u - v]
    R1 = [p1 + u + v, p1 - u + v, p1 - u - v, p1 + u - v]
    mid = (p0 + p1) / 2
    for i in range(4):
        j = (i + 1) % 4
        b.face([R0[i], R0[j], R1[j], R1[i]], mat, col, away=mid)
    b.face(R1, mat, col, d=ax)


def wall_towers(b, cx, cz, r, a0, a1, y0, y1, spacing, rad, mat, col, avoid, roof_mat=None, roof_col=None,
                roof_every=0, n=8, skip=None):
    """Round towers astride a curved wall every `spacing` metres, skipping angles in `avoid`
    [(angle, half_width_m)] and positions where skip(x, z) is true."""
    cnt = max(1, int(abs(a1 - a0) * r / spacing))
    for i in range(1, cnt):
        th = a0 + (a1 - a0) * i / cnt
        if any(abs(math.atan2(math.sin(th - g), math.cos(th - g))) * r < hw for g, hw in avoid):
            continue
        x, z = P(th, r + rad * 0.45, cx, cz)
        if skip is not None and skip(x, z):
            continue
        cyl(b, x, z, rad, y0, y1, n, mat, col, top=False)
        prism(b, circle(x, z, rad * 1.2, n), y1, y1 + 3.2, mat, mul(col, 1.04))                      # crown
        if roof_mat is not None and roof_every and (i % roof_every == 0):
            cone(b, x, z, rad * 1.05, y1 + 3.2, y1 + 3.2 + rad * 2.6, n, roof_mat, roof_col)


def minas_tirith():
    """RotK V-1: seven walled circles delved into the knee of Mindolluin, each wall with a gate,
    the gates set to and fro; the outer wall of great height, its face of dark stone; the rock
    pier like a ship's keel splitting every circle but the first, its top level with the
    Citadel; the Citadel with the Court of the Fountain, the withered White Tree and the white
    Tower of Ecthelion, fifty fathoms high, with the banner of the Stewards."""
    b = B(701)
    rng = b.rng
    R = [480, 414, 350, 288, 230, 176, 124]
    Y = [6 + 40 * k for k in range(7)]
    A = math.radians(150)
    gate_ang = [0.0, -0.62, 0.62, -0.62, 0.62, -0.62, 0.0]
    WHITE_S = (0.97, 0.96, 0.93)
    DARK_S = (0.5, 0.5, 0.54)                         # the black outer face of the first wall
    PROW_W = 40

    # Mindolluin's shoulder, defined first so that nothing is built inside the rock.
    def mtn(x, z):
        dd = -z - 0.45 * abs(x)
        h = 300 * smooth(-40, 210, dd) + 140 * smooth(200, 620, dd)
        h += 170 * math.exp(-(x / 280) ** 2) * smooth(240, 640, dd)
        ridges = 1 - abs(fbm(x, z, 180, 5, 3.0))
        h += 70 * (ridges - 0.5) * smooth(0, 120, h) + 26 * fbm(x, z, 55, 3, 7.0) * smooth(0, 60, h)
        h += 15 * math.sin(h / 19.0 + 2 * fbm(x, z, 120, 2, 1.0)) * smooth(30, 120, h)              # stepped strata
        h *= smooth(700, 480, abs(x)) * smooth(-880, -650, z)
        return h - 12

    def buried(x, z, y):
        return mtn(x, z) > y + 4

    # The keel's crest outline (half-width along z) and its battered sides, wider at the foot.
    KZ = [20, 120, 230, R[3], R[2], 392, R[1] - 4, R[1] + 8]
    KW = [PROW_W, PROW_W * 0.94, PROW_W * 0.84, PROW_W * 0.74, PROW_W * 0.5, 17, 9, 0]
    K_BOT, K_TOP = Y[0] - 8, Y[6]

    def kw(z):
        if z <= KZ[0]:
            return KW[0]
        for (z0, w0), (z1, w1) in zip(zip(KZ, KW), zip(KZ[1:], KW[1:])):
            if z <= z1:
                return w0 + (w1 - w0) * (z - z0) / (z1 - z0)
        return 0.0

    def kscale(y):
        return 1.5 - 0.55 * (y - K_BOT) / (K_TOP - K_BOT)

    def in_prow(x, z, k):
        return k >= 1 and z > 14 and abs(x) < kw(z - 14) * kscale(Y[k]) + 9

    # ---- terraces
    for k in range(7):
        r_out, r_in = R[k] - 4, (R[k + 1] if k < 6 else 0)
        nseg = 40
        for i in range(nseg):
            t0, t1 = -A + 2 * A * i / nseg, -A + 2 * A * (i + 1) / nseg
            a0, a1 = P(t0, r_out), P(t1, r_out)
            mx, mz = P((t0 + t1) / 2, (r_out + r_in) / 2)
            if buried(mx, mz, Y[k] + 30):
                continue
            tone = mul((0.84, 0.83, 0.79), 0.94 + 0.08 * rng.random())
            if r_in > 0:
                c0, c1 = P(t1, r_in), P(t0, r_in)
                b.face([(a0[0], Y[k], a0[1]), (a1[0], Y[k], a1[1]), (c0[0], Y[k], c0[1]), (c1[0], Y[k], c1[1])],
                       WHITE, tone, d=(0, 1, 0))
            else:
                b.face([(a0[0], Y[k], a0[1]), (a1[0], Y[k], a1[1]), (0, Y[k], 0)], WHITE, tone, d=(0, 1, 0))
    # ---- walls, battlements, towers and gatehouses
    for k in range(7):
        r = R[k]
        y0 = -10 if k == 0 else Y[k - 1] - 2
        top = Y[k] + (36 if k == 0 else 9)
        thick = 16 if k == 0 else 8
        col = DARK_S if k == 0 else WHITE_S
        khw = kw(r) * kscale(top) if k >= 1 else 0.0          # the keel's half-width where it cuts this wall
        gaps = [(gate_ang[k], 15)] + ([(0.0, khw - 10)] if khw > 14 else [])
        ring_wall(b, 0, 0, r, -A, A, y0, top, thick, WHITE, col, seg=24, gaps=gaps,
                  merlon=13 if k else 11, inner_y0=Y[k], inner_col=mul(col, 0.82))
        avoid = [(gate_ang[k], 40)] + ([(0.0, kw(r) * kscale(y0) + 16)] if k >= 1 else [])
        wall_towers(b, 0, 0, r, -A, A, y0, top + (10 if k == 0 else 7), 66 if k == 0 else 90,
                    9.5 if k == 0 else 7.5, WHITE, mul(col, 1.03), avoid, SLATE, (0.72, 0.76, 0.86),
                    roof_every=0 if k == 0 else 2, skip=lambda x, z, t=top: buried(x, z, t))
        gtop = top + (20 if k == 0 else 12)
        for sgn in (-1, 1):
            gx, gz = P(gate_ang[k] + sgn * 23 / r, r + 4)
            gr = 13 if k == 0 else 10
            cyl(b, gx, gz, gr, y0, gtop, 10, WHITE, mul(col, 1.04), top=False)
            prism(b, circle(gx, gz, gr * 1.18, 10), gtop, gtop + 3.5, WHITE, mul(col, 1.06))
            crown(b, gx, gz, gr * 1.1, gtop + 3.5, 10, 2.6, WHITE, mul(col, 1.06), every=2)
        lx, lz = P(gate_ang[k], r + 3)
        yb = Y[k - 1] if k else 0
        obox(b, Frame(lx, top - 10, lz, gate_ang[k]), -17, 17, 0, 10, -thick / 2 - 2, thick / 2 + 2, WHITE,
             mul(col, 0.96))
        obox(b, Frame(lx, yb, lz, gate_ang[k]), -10, 10, 0, top - 10 - yb, -thick / 2 - 0.5, thick / 2 + 0.5, WHITE,
             (0.1, 0.09, 0.08), top=False)
    # ---- the rock keel: from the Citadel east across every circle but the first
    # Pale rock in strata, its sides battered and stepped back at every layer, the prow edge sharp.
    bands = 8

    def outline(y, j, inset=0.0):
        s = kscale(y)
        tip = KZ[-1] + 26 * (1 - (y - K_BOT) / (K_TOP - K_BOT))
        side = []
        for i, z in enumerate(KZ[:-1]):
            jit = 1 + 0.06 * math.sin(j * 2.3 + i * 1.7) + 0.03 * math.sin(j * 5.1 + i * 3.1)
            side.append((max(1.5, KW[i] * s * jit - inset), z + (tip - KZ[-1]) * (i / (len(KZ) - 1)) ** 3))
        return [(-x, z) for x, z in side] + [(0.0, tip - inset)] + [(x, z) for x, z in side[::-1]]

    def keel_band(o0, o1, y0, y1, col):
        n = len(o0)
        for i in range(n):
            i2 = (i + 1) % n
            ex, ez = o0[i2][0] - o0[i][0], o0[i2][1] - o0[i][1]
            q = [(o0[i][0], y0, o0[i][1]), (o0[i2][0], y0, o0[i2][1]), (o1[i2][0], y1, o1[i2][1]), (o1[i][0], y1, o1[i][1])]
            out = (-ez, 0.3, ex)                              # outward: left of the run along the outline
            shade = 0.84 + 0.1 * math.sin(i * 2.1 + y0 * 0.05) + 0.08 * math.sin(i * 5.3 + y0 * 0.13)
            b.face(q, ROCKP, mul(col, shade), d=out)

    ys = [K_BOT + (K_TOP - K_BOT) * j / bands for j in range(bands + 1)]
    for j in range(bands):
        # (the mountain's own grey stone, not the city's white: near-white strata read as a masonry wall)
        col = (0.66, 0.64, 0.6) if j % 2 else (0.55, 0.53, 0.5)
        lo = outline(ys[j], j, inset=4.0 if j else 0.0)
        hi = outline(ys[j + 1] - 3.5, j, inset=1.5)
        keel_band(lo, hi, ys[j], ys[j + 1] - 3.5, col)
        cap = outline(ys[j + 1] - 3.5, j, inset=1.5)
        nxt = outline(ys[j + 1], j + 1, inset=4.0) if j < bands - 1 else outline(ys[j + 1], j, inset=3.0)
        keel_band(cap, nxt, ys[j + 1] - 3.5, ys[j + 1], (0.74, 0.72, 0.68))  # the paler step back to the next layer
    crest = outline(K_TOP, bands - 1, inset=3.0)
    b.face([(x, K_TOP, z) for x, z in crest], ROCKP, (0.7, 0.68, 0.64), d=(0, 1, 0))
    path_wall(b, [(-kw(z) * kscale(K_TOP) + 5, z) for z in (30, R[3], R[2], 392)] + [(0, KZ[-1] - 2)] +
              [(kw(z) * kscale(K_TOP) - 5, z) for z in (392, R[2], R[3], 30)],
              lambda x, z: K_TOP, 4, 2.6, WHITE, WHITE_S, merlon=8)
    # ---- houses in rows along every terrace (streets between), house-towers among them
    for k in range(6):
        lo = R[k + 1] + 6
        hi = R[k] - (10 if k == 0 else 6)
        width = hi - lo
        rows = [lo + 9, hi - 9] + ([lo + width / 2] if width > 58 else [])
        for ri, rr in enumerate(rows):
            th = -A + 0.03
            while th < A - 0.03:
                w = rng.uniform(13, 20)
                dth = (w + rng.uniform(2.5, 5)) / rr
                tc = th + dth / 2
                th += dth
                x, z = P(tc, rr)
                if in_prow(x, z, k) or any(abs(tc - g) * rr < 14 for g in (gate_ang[k], gate_ang[k + 1])):
                    continue
                if buried(x, z, Y[k] + 6) or rng.random() < 0.05:
                    continue
                d = rng.uniform(12, 17)
                h = rng.uniform(10, 18) + (7 if ri == 1 else 0) + rng.choice([0, 0, 0, 6])
                f = Frame(x, Y[k], z, tc + math.pi / 2)
                wc = mul(WHITE_S, rng.uniform(0.9, 1.0))
                rc = rng.choice([(0.7, 0.74, 0.86), (0.62, 0.66, 0.78), (0.78, 0.8, 0.88), (0.55, 0.58, 0.68)])
                r_ = rng.random()
                if r_ < 0.07:
                    cyl(b, x, z, 5.5, Y[k] - 3, Y[k] + h + 16, 8, WHITE, wc, top=False)
                    cone(b, x, z, 6.4, Y[k] + h + 16, Y[k] + h + 32, 8, SLATE, rc)
                elif r_ < 0.4:
                    house2(b, f, w, d, h, 30, WHITE, SLATE, wc, rc, hipped=True)
                else:
                    house2(b, f, w, d, h, rng.uniform(34, 44), WHITE, SLATE, wc, rc)
    # ---- the Citadel
    yc = Y[6]
    b.face([(x, yc + 0.3, z) for x, z in circle(0, 18, 30, 16)], PAINT, (0.42, 0.6, 0.3), d=(0, 1, 0))      # lawn
    b.face([(x, yc + 0.5, z) for x, z in circle(0, 18, 7, 12)], PAINT, (0.45, 0.66, 0.82), d=(0, 1, 0))      # fountain
    tx, tz = 0, 30
    cyl(b, tx, tz, 1.1, yc, yc + 9, 6, PAINT, (0.95, 0.95, 0.93), top=False)                               # White Tree
    for kk in range(6):
        a = math.tau * kk / 6
        beam(b, (tx, yc + 8, tz), (tx + 5 * math.sin(a), yc + 12 + (kk % 2) * 2, tz + 5 * math.cos(a)), 0.4, PAINT,
             (0.95, 0.95, 0.93))
    for x, z, w, d, h in ((-64, -14, 26, 40, 22), (64, -14, 26, 40, 22), (-46, 56, 22, 20, 18), (46, 56, 22, 20, 18)):
        house2(b, Frame(x, yc, z, 0), w, d, h, 32, WHITE, SLATE, WHITE_S, (0.7, 0.74, 0.86), hipped=True)
    house2(b, Frame(0, yc, -40, 0), 32, 50, 24, 30, WHITE, SLATE, WHITE_S, (0.66, 0.7, 0.82))              # Tower Hall
    TH, tzz = 132, -80
    cyl(b, 0, tzz, 15, yc - 4, yc + TH, 16, WHITE, (1.0, 1.0, 0.99), top=False)
    prism(b, circle(0, tzz, 17.5, 16), yc + TH * 0.45, yc + TH * 0.45 + 4, WHITE, (1.0, 1.0, 0.98))
    prism(b, circle(0, tzz, 18.5, 16), yc + TH, yc + TH + 4, WHITE, (1.0, 1.0, 0.98))
    crown(b, 0, tzz, 18, yc + TH + 4, 24, 2.8, WHITE, (1.0, 1.0, 0.98))
    cyl(b, 0, tzz, 10, yc + TH + 4, yc + TH + 26, 14, WHITE, (1.0, 1.0, 1.0), top=False)
    cone(b, 0, tzz, 11.5, yc + TH + 26, yc + TH + 72, 14, PAINT, (1.0, 1.0, 1.0))                        # silver pinnacle
    obox(b, Frame(0, yc + TH + 72, tzz, 0), -0.45, 0.45, 0, 16, -0.45, 0.45, PAINT, (0.2, 0.2, 0.22))
    fy = yc + TH + 81
    b.face([(0, fy, tzz), (0, fy + 7, tzz), (13, fy + 3.5, tzz)], PAINT, (1.0, 1.0, 1.0), d=(0, 0, 1))
    b.face([(0, fy, tzz), (13, fy + 3.5, tzz), (0, fy + 7, tzz)], PAINT, (1.0, 1.0, 1.0), d=(0, 0, -1))

    def mpaint(x, z, y, nrm):
        if nrm.y > 0.88 and y < 240:
            return PAINT, mul((0.46, 0.55, 0.32), 0.82 + 0.18 * fbm(x, z, 50))
        if y > 560 and nrm.y > 0.55:
            return PAINT, (1.0, 1.0, 1.0)                                                  # snow on the heights
        band = 0.5 + 0.5 * math.sin(y / 11.0 + 1.6 * fbm(x, z, 160, 2, 4.0))
        band = band * band * (3 - 2 * band)
        warm = (0.6 + 0.14 * band, 0.57 + 0.12 * band, 0.58 + 0.08 * band)                   # grey layers, purple shade
        return ROCKP, mul(warm, (0.78 + 0.22 * nrm.y) * (0.84 + 0.24 * band))
    field(b, -790, 790, -910, -24, 60, 36, mtn, mpaint, skirt=None, keep=lambda x, z: mtn(x, z) > -4, jitter=0.38)
    return b, (1120, 980), 640


def edoras():
    """TT III-6: a green hill girdled by a dike, a mighty wall and a thorny fence; within, the
    roofs of houses; a broad way paved with hewn stones winding up in short flights of steps
    past many wooden houses, a stream in a stone channel beside it; at the crown a green
    terrace under a high platform, a spring in a horse's-head stone falling into a basin at its
    foot, a high broad stair with stone-hewn seats at the top step; on the platform the great
    hall Meduseld, its roof seeming thatched with gold, its door-posts gilded, gables carved."""
    b = B(702)
    rng = b.rng
    TOP = 96.0
    # Terraced profile (radius, height): the platform, the green terrace, house ledges and steep
    # banks between them, the wall's bank, the dike and the plain.
    PR = [(0, TOP), (52, TOP), (60, TOP - 12), (74, TOP - 24), (100, TOP - 29), (110, TOP - 38), (120, TOP - 47),
          (148, TOP - 52), (158, TOP - 60), (168, TOP - 68), (196, TOP - 72), (205, TOP - 79), (214, TOP - 85),
          (230, TOP - 88), (237, 14), (246, 5), (254, -7), (262, 1), (272, 0)]
    LEDGES = [(74, 100), (120, 148), (168, 196), (214, 230)]

    def prof(r):
        for (r0, y0), (r1, y1) in zip(PR[:-1], PR[1:]):
            if r <= r1:
                return y0 + (y1 - y0) * (r - r0) / (r1 - r0)
        return 0.0

    def wob(th, r):                    # the ledges wander a little; the platform and the wall stay round
        k = (0.09 * math.sin(2 * th + 0.7) + 0.05 * math.sin(3 * th + 2.1) + 0.03 * math.sin(5 * th + 0.3)
             + 0.02 * math.sin(7 * th + 1.9))
        return 1 + k * smooth(52, 80, r) * (1 - smooth(196, 226, r))

    def hill(x, z):
        r, th = math.hypot(x, z), math.atan2(x, z)
        r = r / wob(th, r / wob(th, r))
        return prof(r) + (1.2 * fbm(x, z, 40) - 0.6 if 52 < r < 250 else 0.0)

    def on_ledge(r):
        return any(a + 3 < r < c - 3 for a, c in LEDGES)

    # The paved way: up from the gate, winding across the ledges, climbing the banks in flights.
    road = [(0.0, 270.0), (0.0, 236.0), (10.0, 222.0), (24.0, 205.0), (20.0, 182.0), (-6.0, 162.0), (-20.0, 140.0),
            (-14.0, 116.0), (4.0, 96.0), (0.0, 80.0)]

    def seg_dist(x, z, pts):
        best = 1e9
        for (ax, az), (bx, bz) in zip(pts[:-1], pts[1:]):
            dx, dz = bx - ax, bz - az
            t = max(0.0, min(1.0, ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz)))
            best = min(best, math.hypot(x - ax - t * dx, z - az - t * dz))
        return best

    def paint_h(x, z, y, nrm):
        r = math.hypot(x, z)
        if 246 < r < 262:
            return GRASSP, (0.8, 0.86, 0.7)                       # the dike
        if r < 51:
            return PAINT, mul((0.8, 0.78, 0.72), 0.94 + 0.08 * fbm(x, z, 20))     # the paved platform
        steep = nrm.y < 0.86
        v = 0.92 + 0.12 * fbm(x, z, 45)
        return GRASSP, mul((1.0, 1.0, 0.94), v * (0.8 if steep else 1.04))
    rings = sorted({r for r, _ in PR} | {26, 87, 134, 182, 222})
    radial(b, 0, 0, 272, 0, 64, hill, paint_h, rings=rings, warp=wob)
    # The green wall: a turf rampart on the bank, the thorn fence of stakes on its crest.
    wall_y = prof(237)
    ring_wall(b, 0, 0, 236, -math.pi, math.pi, wall_y - 8, wall_y + 9, 10, GRASSP, (0.82, 0.9, 0.74), seg=14,
              gaps=[(0.0, 12)], inner_y0=wall_y - 2, inner_col=(0.7, 0.8, 0.62))
    for k in range(132):
        a = math.tau * (k + 0.5) / 132
        if abs(math.atan2(math.sin(a), math.cos(a))) * 236 < 16:
            continue
        x, z = P(a, 239)
        obox(b, Frame(x, wall_y + 8.5, z, a), -1.4, 1.4, 0, 4.6 + 1.2 * (k % 2), -0.7, 0.7, PAINT, (0.36, 0.27, 0.2),
             top=False)
    # The gate: two timber towers and a roofed gatehouse over the way.
    TIMB = (0.52, 0.38, 0.27)
    for sgn in (-1, 1):
        gx, gz = P(sgn * 16 / 236, 239)
        obox(b, Frame(gx, wall_y - 4, gz, 0), -6, 6, 0, 24, -6, 6, PAINT, TIMB, top=False)
        house2(b, Frame(gx, wall_y + 20, gz, 0), 13, 13, 0.2, 52, PAINT, THATCH, TIMB, (1.0, 0.92, 0.8), base=0)
    house2(b, Frame(0, wall_y + 12, 239, math.pi / 2), 11, 38, 5, 50, PAINT, THATCH, TIMB, (1.0, 0.92, 0.8), base=0)
    obox(b, Frame(0, wall_y - 2, 239, 0), -10, 10, 0, 14, -5.4, 5.4, PAINT, (0.12, 0.09, 0.07), top=False)  # gate doors
    # The way (hewn stone) and the stream in its stone channel beside it; flights of steps on the banks.
    ribbon(b, road, 9, hill, PAINT, (0.74, 0.7, 0.63), lift=0.3, step=4)
    stream = [(x + 9, z) for x, z in road[2:]] + [(17, 78)]
    ribbon(b, stream, 4.2, hill, PAINT, (0.66, 0.64, 0.6), lift=0.5, step=4)
    ribbon(b, stream, 2.4, hill, PAINT, (0.36, 0.6, 0.82), lift=0.7, step=4)
    for (ax, az), (bx, bz) in zip(road[:-1], road[1:]):
        L = math.hypot(bx - ax, bz - az)
        for k in range(int(L / 3.4)):
            t = (k + 0.5) * 3.4 / L
            x, z = ax + (bx - ax) * t, az + (bz - az) * t
            rr_ = math.hypot(x, z) / wob(math.atan2(x, z), math.hypot(x, z))
            if not on_ledge(rr_) and 76 < rr_ < 232:
                obox(b, Frame(x, hill(x, z) + 0.2, z, math.atan2(bx - ax, bz - az)), -4.8, 4.8, -2.4, 1.4, -1.6, 1.6,
                     PAINT, (0.8, 0.77, 0.7))
    # Houses of timber, thatched or turfed, ridges along the ledges, the dark doors to the way.
    placed = []
    for lo, hi in LEDGES:
        rows = [lo + 7, hi - 7] if hi - lo > 20 else [(lo + hi) / 2]
        for ri, rr in enumerate(rows):
            th = rng.uniform(0, 0.2)
            while th < math.tau - 0.05:
                d = rng.uniform(16, 28)
                dth = (d + rng.uniform(3, 9)) / rr
                tc = th + dth / 2
                th += dth
                x, z = P(tc, (rr + rng.uniform(-1.5, 1.5)) * wob(tc, rr))
                if seg_dist(x, z, road) < 15 or seg_dist(x, z, stream) < 9 or rng.random() < 0.06:
                    continue
                if any(math.hypot(x - px, z - pz) < 13 for px, pz in placed):
                    continue
                placed.append((x, z))
                w = rng.uniform(10, 13)
                f = Frame(x, hill(x, z) - 0.3, z, tc + math.pi / 2)
                turfroof = rng.random() < 0.28
                # thatch golden, new or weathered grey-brown; some roofs turfed green
                rc = (mul((0.62, 0.8, 0.42), rng.uniform(0.85, 1.05)) if turfroof
                      else mul(rng.choice([(0.92, 0.72, 0.4), (0.86, 0.64, 0.34), (0.66, 0.56, 0.42), (0.78, 0.6, 0.36)]),
                               rng.uniform(0.85, 1.05)))
                house2(b, f, w, d, rng.uniform(4.6, 6.0), rng.uniform(48, 56), PAINT, GRASSP if turfroof else THATCH,
                       mul(TIMB, rng.uniform(0.85, 1.15)), rc, base=-4)
                g = Frame(*f(0, 0, 0), tc)
                obox(b, g, -1.8, 1.8, 0, 3.4, w / 2 - 0.2 if ri == 0 else -w / 2 - 0.4,
                     w / 2 + 0.4 if ri == 0 else -w / 2 + 0.2, PAINT, (0.08, 0.06, 0.05), top=False)  # dark door
                if rng.random() < 0.22:                                              # a byre beside it
                    gg = Frame(*f(0, 0, d / 2 + 6), tc + math.pi / 2)
                    house2(b, gg, 7, 8, 3.0, 52, PAINT, THATCH, mul(TIMB, 0.9), (0.74, 0.58, 0.36), base=-3)
    # The crown: the platform walled in stone above the green terrace; Meduseld upon it.
    yt = TOP + LIFT
    prism(b, circle(0, 0, 52, 28), TOP - 14, yt + 1.4, PAINT, (0.8, 0.78, 0.72), top=False)
    hall = Frame(0, yt, -6, 0)
    obox(b, hall, -25, 25, -3, 4.5, -54, 54, PAINT, (0.7, 0.68, 0.63))                                      # plinth
    house2(b, hall, 30, 88, 17, 50, PAINT, GOLD, (0.5, 0.36, 0.25), (1.0, 0.94, 0.72), base=4.5)
    for sgn in (-1, 1):                                                                                    # low aisles
        obox(b, Frame(sgn * 19.5, yt, -6, 0), -4.5, 4.5, 4.5, 11.5, -40, 40, PAINT, (0.46, 0.33, 0.23), top=False)
        b.face([hall(sgn * 15, 17.5, -40), hall(sgn * 15, 17.5, 40), hall(sgn * 24.5, 11, 40),
                hall(sgn * 24.5, 11, -40)], GOLD, (0.95, 0.86, 0.62), away=hall(0, 4, 0))
    ridge = yt + 17 + 15 * math.tan(math.radians(50))
    for zc in (-50.6, 38.6):                                                                               # carved gables
        for sgn in (-1, 1):                                                                                # crossed horns
            beam(b, (sgn * 12, ridge - 12, zc), (-sgn * 4.5, ridge + 10, zc), 0.85, GOLD, (1.0, 0.85, 0.55))
        b.face([(-11, yt + 17.2, zc + math.copysign(0.3, zc)), (11, yt + 17.2, zc + math.copysign(0.3, zc)),
                (0, ridge - 2, zc + math.copysign(0.3, zc))], GOLD, (0.86, 0.66, 0.4), d=(0, 0, math.copysign(1, zc)))
    porch = Frame(0, yt, 44, 0)
    house2(b, porch, 22, 12, 12, 42, PAINT, GOLD, (0.5, 0.36, 0.25), (1.0, 0.94, 0.72), base=4.5)
    for x in (-9, -3.2, 3.2, 9):
        obox(b, Frame(x, yt + 4.5, 50.5, 0), -0.9, 0.9, 0, 8, -0.9, 0.9, GOLD, (1.0, 0.88, 0.62))           # golden posts
    # The stair up the green terrace, stone seats either side of its topmost step.
    for k in range(8):
        z = 52.5 + k * 3.0
        obox(b, Frame(0, hill(0, z + 1.5) - 0.2, z + 1.5, 0), -10, 10, -3.0, 1.2, -1.5, 1.5, PAINT, (0.84, 0.82, 0.77))
    for sgn in (-1, 1):
        obox(b, Frame(sgn * 13, yt, 51, 0), -2.5, 2.5, 0, 2.6, -2, 2, PAINT, (0.78, 0.76, 0.7))
        beam(b, (sgn * 11.2, hill(0, 54) + 1.2, 52), (sgn * 11.2, hill(0, 76) + 1.4, 76.5), 0.9, PAINT, (0.8, 0.78, 0.72))
    # The spring in the horse's-head stone and the wide basin at the terrace's foot.
    bx, bz = 17, 78
    by = hill(bx, bz)
    cyl(b, bx, bz, 7, by - 1, by + 1.8, 12, PAINT, (0.8, 0.78, 0.72), top=False)
    b.face([(x, by + 1.9, z) for x, z in circle(bx, bz, 6.4, 12)], PAINT, (0.42, 0.66, 0.86), d=(0, 1, 0))
    obox(b, Frame(bx, by, bz - 8, 0), -1.6, 1.6, 0, 6, -1.6, 1.6, PAINT, (0.8, 0.78, 0.72))
    for _ in range(80):
        if len(placed) > 400:
            break
        x, z = rng.uniform(-235, 235), rng.uniform(-235, 235)
        r = math.hypot(x, z)
        r = r / wob(math.atan2(x, z), r)
        if (on_ledge(r) or 228 < r < 233) and seg_dist(x, z, road) > 12 and all(
                math.hypot(x - px, z - pz) > 15 for px, pz in placed):
            placed.append((x, z))
            tree(b, x, hill(x, z), z, rng.uniform(9, 13), rng.uniform(3.8, 5.2), rng.choice(GREENS), mat=PAINT)
    # The barrows of the kings beside the way below the hill (TT III-6): many mounds, high and green, nine on one
    # side of the road and seven on the other; on their western sides the grass white as with drifted snow, the
    # small flowers of simbelmynë like countless stars in the turf.
    for side, n in ((-1, 9), (1, 7)):
        for k in range(n):
            mz = 300 + k * (230 / (n - 1)) + (10 if side > 0 else 0)
            mx = side * (48 + 6 * math.sin(k * 1.7))
            r = rng.uniform(19, 23)
            h = rng.uniform(14, 18)
            rings = []
            for i_r, (rr, yy) in enumerate([(0, h), (0.45, h * 0.86), (0.75, h * 0.55), (1.0, 0.0), (1.08, -8.0)]):
                rings.append([(mx + r * rr * math.cos(t), yy, mz + r * rr * math.sin(t)) for t in [math.tau * q / 14 for q in range(14)]])
            for ra, rb in zip(rings[:-1], rings[1:]):
                for q in range(14):
                    q2 = (q + 1) % 14
                    quad = [ra[q], ra[q2], rb[q2], rb[q]]
                    if ra[q] == ra[q2]:
                        quad = [ra[q], rb[q2], rb[q]]
                    b.face(quad, PAINT, mul((0.15, 0.29, 0.085), rng.uniform(0.92, 1.06)), away=(mx, -20, mz))
            for _ in range(70):                                    # simbelmynë on the western side
                t = rng.uniform(-math.pi * 0.45, math.pi * 0.45)       # (Edoras faces south: the model's -X is west)
                rr = rng.uniform(0.25, 0.95)
                yy = h * (1 - rr * rr) ** 0.6 + 0.25
                fx_, fz_ = mx - r * rr * abs(math.cos(t)), mz + r * rr * math.sin(t)
                b.face([(fx_ - 1.1, yy, fz_), (fx_, yy, fz_ - 1.1), (fx_ + 1.1, yy, fz_), (fx_, yy, fz_ + 1.1)], PAINT,
                       (0.95, 0.96, 0.98), d=(0, 1, 0))
    return b, (540, 540), 130


def helms_deep():
    """TT III-7: the Hornburg on a spur of rock thrust out from the gorge's cliff at its mouth (Helm's Gate), the
    Deeping Wall from it across to the other cliff, the Deeping-stream through a culvert under the wall, the gorge
    running back into the mountains under the Thrihyrne's three horns to the Glittering Caves, the Deeping-coomb
    before it and Helm's Dike, a ditch and rampart, across the coomb further out."""
    b = B(703)
    rng = b.rng

    def cxz(z):                                                    # the gorge's middle line
        return -14 + 7 * math.sin((z + 40) / 60)

    def half(z):                                                   # its half-width: narrow at the caves, wider at the mouth
        return 22 + 0.075 * max(0.0, z + 300) + 1.4 * max(0.0, z + 5)

    HX, HZ = 34.0, 16.0                                            # the Hornburg's rock, at the end of the east cliff

    def raw(x, z):
        zf = -14 + 0.0017 * x * x + 26 * fbm(x, 0, 70, 2, 4.0) * smooth(50, 110, abs(x))   # the mountains' front, bowing round the coomb
        rise = smooth(zf + 30, zf - 120, z)
        crag = 1 - abs(fbm(x, z, 64, 3, 9.0))
        H = 150 * (0.8 + 0.35 * crag) * (1 + 0.25 * smooth(110, 290, abs(x)))   # (rising on to the map's own walls)
        y = H * rise
        for px, pz, ph, pr in ((-100, -226, 205, 96), (-8, -322, 228, 100), (90, -236, 210, 92)):   # the Thrihyrne
            q = math.hypot(x - px, z - pz) / pr
            y = max(y, ph * max(0.0, 1 - q * q) ** 0.9 * (0.9 + 0.2 * crag))
        d = abs(x - cxz(z)) - half(z)                              # the gorge cut back into it
        cut = smooth(-2, 26, d) if z < 40 else 1.0
        y = y * cut + 3 * fbm(x, z, 60, 3, 1.0)
        y += 7 * smooth(260, -20, z) * (1 - smooth(-30, -60, z))    # the coomb rising gently to the Gate
        y += 6 * smooth(-20, -300, z) * smooth(10, -10, d)          # the gorge's floor climbing to the caves
        r = math.hypot((x - HX) * 1.0, (z - HZ) * 1.2)
        y = max(y, 46 * smooth(34, 22, r) + 1.2 * fbm(x, z, 10, 2, 7.0) * smooth(24, 16, r))
        u = z - 196 - 0.0009 * x * x                               # Helm's Dike: rampart, its ditch in front
        dike = 5.5 * math.exp(-(u / 6) ** 2) - 3.2 * math.exp(-((u - 12) / 5) ** 2)
        breach = smooth(9, 16, abs(x - cxz(z)))                    # the stream through a gap
        return y + dike * breach

    def ground(x, z):
        # only the coomb fades out in front: at the sides and back the piece's mountains run on into the map's walls
        # (faded there, its gorge walls stood alone in the map's valley as two blades)
        return raw(x, z) * smooth(0, 150, 320 - z)

    def paint(x, z, y, nrm):
        if y > 172 + 10 * fbm(x, z, 30) and nrm.y > 0.4:
            return PAINT, mul((0.95, 0.96, 0.96), 0.95 + 0.05 * fbm(x, z, 20))                # snow on the horns
        if nrm.y < 0.74:
            v = (0.64 + 0.36 * nrm.y) * (0.88 + 0.24 * fbm(x, z, 26, 2, 4.0))
            band = 0.94 + 0.08 * math.sin(y / 7 + 2 * fbm(x, z, 50))                        # bedding in the rock
            return ROCK, mul((0.56, 0.54, 0.5), v * band)
        if y > 70:
            return TURF, mul((0.74, 0.78, 0.6), 0.86 + 0.14 * fbm(x, z, 40))                # thin turf high up
        dry = fbm(x, z, 90, 2, 3.0)
        return TURF, mul((0.94 + 0.08 * dry, 0.97, 0.78 - 0.05 * dry), 0.88 + 0.12 * fbm(x, z, 40))
    field(b, -300, 300, -380, 320, 88, 96, ground, paint)

    # The Deeping-stream: out of the caves, down the gorge, under the wall, across the coomb.
    stream = [(cxz(z) - 4 + 3 * math.sin(z / 23), z) for z in range(-300, 321, 10)]
    ribbon(b, stream, 6, ground, PAINT, (0.36, 0.55, 0.66), step=5)
    # The Glittering Caves: a dark mouth at the gorge's head, the stream coming out of it.
    gx, gz = cxz(-318), -318
    gy = ground(gx, gz + 4)
    mouth = [(-11, 0), (11, 0), (10, 9), (6, 15), (0, 17), (-6, 15), (-10, 9)]
    b.face([(gx + u, gy + v - 1, gz + 6 - 0.2 * v) for u, v in mouth], PAINT, (0.05, 0.05, 0.06), d=(0, 0.2, 1))
    for u, v in ((-6, 4), (5, 7), (1, 11), (-3, 9)):                                         # a glint of the caves' stone
        b.face([(gx + u - 0.9, gy + v, gz + 6.4), (gx + u + 0.9, gy + v, gz + 6.4), (gx + u, gy + v + 2.2, gz + 6.4)],
               PAINT, (0.82, 0.78, 0.92), d=(0, 0, 1))

    s_ = (0.84, 0.82, 0.77)
    dark = (0.07, 0.06, 0.06)
    hx, hz = HX, HZ
    sy = ground(hx, hz)
    # The Hornburg: a curtain round the rock's top, a great tower at its back against the cliff, a hall in the court.
    hp = [(hx + 20.5 * math.cos(a), hz + 17 * math.sin(a)) for a in [math.tau * k / 12 + 0.1 for k in range(12)]]
    path_wall(b, hp, lambda x, z: min(ground(x, z), sy) - 1, 9, 3.6, STONE, s_, closed=True, merlon=4)
    for x, z in hp[1::3]:
        tower(b, x, z, 3.8, min(ground(x, z), sy) - 3, 14, STONE, col=mul(s_, 0.97), crenel=True, n=10)
    tx_, tz_ = hx + 7, hz - 6
    tower(b, tx_, tz_, 7.5, sy - 2, 40, STONE, col=s_, crenel=True, n=14)                   # the Tower, Helm's own
    cyl(b, tx_, tz_, 8.4, sy + 29, sy + 30.5, 14, STONE, mul(s_, 0.92))                    # a string course
    for k in range(6):                                                                      # its high windows
        a = math.tau * k / 6 + 0.3
        wx, wz = tx_ + 7.55 * math.cos(a), tz_ + 7.55 * math.sin(a)
        obox(b, Frame(wx, sy + 32, wz, math.atan2(math.cos(a), math.sin(a))), -0.8, 0.8, 0, 3.6, -0.1, 0.1, PAINT, dark)
    hf = Frame(hx - 5, sy, hz + 3, 0.25)                                                    # the hall in the court
    obox(b, hf, -5.5, 5.5, -4, 7, -8, 8, STONE, mul(s_, 0.95), top=False)
    hip(b, hf, 11, 16, 7, 38, PAINT, (0.44, 0.42, 0.4))
    # The gate looks out east, over the causeway; the causeway climbs to it along the rock's foot.
    gx_, gz_ = hx - 9, hz + 15
    gfr = Frame(gx_, sy - 1, gz_, math.radians(-20))
    obox(b, gfr, -5.5, 5.5, -2, 13, -3.5, 3.5, STONE, s_)
    obox(b, gfr, -2, 2, 0, 6, 3.45, 3.7, PAINT, dark, top=False)
    for s in (-1, 1):
        p_ = gfr(s * 5.5, 0, 0)
        cyl(b, p_.x, p_.z, 2.8, sy - 3, sy + 15, 8, STONE, mul(s_, 0.95))
    cw = [(gx_ - 2, gz_ + 4), (gx_ - 8, gz_ + 20), (gx_ - 8, gz_ + 42), (gx_ + 0, gz_ + 66)]
    for (ax, az), (bx, bz) in zip(cw[:-1], cw[1:]):                                        # the causeway, walled
        n_ = 6
        for k in range(n_):
            t0, t1 = k / n_, (k + 1) / n_
            x0, z0 = ax + (bx - ax) * t0, az + (bz - az) * t0
            x1, z1 = ax + (bx - ax) * t1, az + (bz - az) * t1
            mx, mz = (x0 + x1) / 2, (z0 + z1) / 2
            top = max(ground(mx, mz), sy - 2 - (mz - gz_) * 0.66) + 0.5
            L = math.hypot(x1 - x0, z1 - z0)
            by = ground(mx, mz) - 2
            fr = Frame(mx, by, mz, math.atan2(x1 - x0, z1 - z0))
            hh = top - by + 2
            obox(b, fr, -4.2, 4.2, 0, hh, -L / 2 - 0.3, L / 2 + 0.3, STONE, mul(s_, 0.9))
            for s in (-1, 1):
                obox(b, fr, s * 3.9 - 0.4, s * 3.9 + 0.4, hh, hh + 1.4, -L / 2, L / 2, STONE, s_)
            b.face([fr(-3.5, hh + 0.05, -L / 2), fr(3.5, hh + 0.05, -L / 2),
                    fr(3.5, hh + 0.05, L / 2), fr(-3.5, hh + 0.05, L / 2)], PAINT, (0.6, 0.57, 0.52),
                   d=(0, 1, 0))
    # The Deeping Wall: twenty feet high, four men abreast on its top, from the Hornburg's rock across to the
    # southern cliff; the stream through a culvert under it; steps up to it from behind.
    wall_pts = [(hx - 19, hz - 6), (cxz(6) + 12, 6), (cxz(4) - 14, 4), (cxz(0) - half(0) - 8, 0)]
    path_wall(b, wall_pts, lambda x, z: ground(x, z) - 0.5, 11, 7, STONE, s_, merlon=4.5)
    cx0 = cxz(3)
    cfr = Frame(cx0 - 2, ground(cx0 - 2, 3) - 1, 3.2, math.atan2(-26, 2))
    obox(b, cfr, -4.3, 4.3, -1, 5, -3.6, 3.6, PAINT, dark, top=False)                     # the culvert's mouth
    for x in (-52, -30, 6):                                                                # stairs at the wall's back
        z = -6
        fr = Frame(x, ground(x, z) - 1, z, math.atan2(1, 0))
        for j in range(5):
            obox(b, fr, -2, 2, 0, 2.4 * (j + 1), -12 + j * 2.4, -9.6 + j * 2.4, STONE, mul(s_, 0.9))
    # Helm's Dike: a rampart of earth along its ditch, broken where the stream goes through.
    for x in range(-220, 221, 18):
        if abs(x - cxz(196)) < 18:
            continue
        z = 196 + 0.0009 * x * x
        if rng.random() < 0.4:
            obox(b, Frame(x, ground(x, z) + 3.6, z, math.atan2(1, 0.0012 * x)), -1.2, 1.2, 0, 1.6, -0.8, 0.8,
                 PAINT, (0.5, 0.4, 0.3))                                                    # stakes along its crest
    # A little turf and scrub in the coomb, a few boulders under the cliffs.
    for _ in range(60):
        x, z = rng.uniform(-260, 260), rng.uniform(40, 300)
        if abs(x - cxz(z)) < 14 or abs(z - 196 - 0.0009 * x * x) < 16:
            continue
        y = ground(x, z)
        d = abs(x - cxz(z)) - half(z)
        if d < 10 and y < 12 and rng.random() < 0.5:
            ico(b, (x, y + 0.6, z), rng.uniform(1.4, 3.0), ROCK, (0.52, 0.5, 0.47), squash=(1.2, 0.7, 1))
        elif y < 30 and rng.random() < 0.3:
            ico(b, (x, y + 1.4, z), rng.uniform(2.2, 3.4), PAINT, mul((0.34, 0.42, 0.22), rng.uniform(0.85, 1.1)),
                squash=(1, 0.7, 1))
    return b, (600, 700), 200


def fall(b, top, bottom, width, out, col=(0.9, 0.95, 1.0), foam=(1.0, 1.0, 1.0)):
    """A waterfall: a vertical sheet from `top` (x, y, z at the lip) down to `bottom` (y), facing
    the horizontal direction `out`, widening and bowing outward as it falls; a foam pool below."""
    ox, oz = out
    L = math.hypot(ox, oz)
    ox, oz = ox / L, oz / L
    tx, tz = -oz, ox
    x0, y0, z0 = top
    n = 4
    prev = None
    for k in range(n + 1):
        t = k / n
        y = y0 + (bottom - y0) * t
        hw = width / 2 * (1 + 0.35 * t)
        bow = 2.0 + 6.0 * t * (1 - t) + 3 * t
        cx, cz = x0 + ox * bow, z0 + oz * bow
        row = [(cx - tx * hw, y, cz - tz * hw), (cx + tx * hw, y, cz + tz * hw)]
        if prev is not None:
            c = mul(col, 1.0 + 0.1 * t) if t < 0.99 else foam
            b.face([prev[0], prev[1], row[1], row[0]], PAINT, c, d=(ox, 0, oz))
        prev = row
    px, pz = x0 + ox * (5 + width * 0.6), z0 + oz * (5 + width * 0.6)
    b.face([(x, bottom + 0.6, z) for x, z in circle(px, pz, width * 0.9, 10)], PAINT, foam, d=(0, 1, 0))


# ============================================================ elven kit
# The Eldar's houses, worked out from the texts' few words (fair halls with many windows, white towers, terraces,
# gardens, the sound of falling water, white ships) in a style of our own: steep roofs whose eaves sweep out, tall
# pointed windows, slender round towers with a balcony and a flared needle spire, open round pavilions under
# leaf-shaped domes, arcades of pointed arches, garden terraces with curving walls, arched bridges, swan ships.
# Faceted and flat-shaded like the map's other pieces; nothing copied from films, games or paintings.
class Elf:
    """One elven place's palette: walls, roofs, the gold of the finials, window glass in shadow."""

    def __init__(self, wall_col=(0.88, 0.84, 0.75), roof_col=(0.11, 0.27, 0.22), trim_col=(1.0, 0.86, 0.56),
                 glass_col=(0.13, 0.16, 0.21), terrace_col=(0.72, 0.69, 0.61), trim=GOLD):
        # (roofs in paint, which takes its colour whole from the tint: slate's dark texture made them navy. Keep a
        # roof's blue no higher than its green, or settlements.js takes flat faces of it for water.)
        self.wall, self.roof, self.trim, self.glass = WHITE, PAINT, trim, PAINT
        self.wall_col, self.roof_col, self.trim_col, self.glass_col = wall_col, roof_col, trim_col, glass_col
        self.terrace_col = terrace_col


def revolve(b, cx, cy, cz, prof, n, mat, col, phase=0.0, shade=0.1):
    """A faceted solid of revolution about the vertical through (cx, cz): prof [(r, y)] from the bottom up, y above
    cy; a radius of 0 closes it to a point. Faces point away from the solid (the profile has it on its left)."""
    rings = []
    for r, y in prof:
        rings.append([(cx + r * math.cos(phase + math.tau * k / n), cy + y, cz + r * math.sin(phase + math.tau * k / n))
                      for k in range(n)])
    for i in range(len(prof) - 1):
        (ra, ya), (rb, yb) = prof[i], prof[i + 1]
        nr, ny = yb - ya, -(rb - ra)                                   # outward normal in the (r, y) plane
        for k in range(n):
            k2 = (k + 1) % n
            a = phase + math.tau * (k + 0.5) / n
            d = (math.cos(a) * nr, ny, math.sin(a) * nr)
            c = mul(col, 1 - shade + shade * math.cos(a - 0.9))
            if rb < 1e-6:
                q = [rings[i][k], rings[i][k2], rings[i + 1][0]]
            elif ra < 1e-6:
                q = [rings[i][0], rings[i + 1][k2], rings[i + 1][k]]
            else:
                q = [rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k]]
            b.face(q, mat, c, d=d)


def arch_pts(s0, s1, ys, f=0.75, n=4):
    """A pointed arch over s0..s1 springing at ys, as points from (s1, ys) over the apex to (s0, ys).
    f: each arc's radius as a fraction of the span (0.5 round, 1 equilateral)."""
    span = s1 - s0
    R = max(f, 0.5) * span
    mid = (s0 + s1) / 2
    c = s1 - R
    a1 = math.acos(min(1.0, (mid - c) / R))
    right = [(c + R * math.cos(a1 * k / n), ys + R * math.sin(a1 * k / n)) for k in range(n + 1)]
    return right + [(2 * mid - u, y) for u, y in reversed(right[:-1])]


def win(b, at, s0, s1, y0, ys, K, d, f=0.8):
    """A tall pointed window of dark glass on a wall; at(s, y) is the point on the wall's face."""
    pts = [(s0, y0), (s1, y0)] + arch_pts(s0, s1, ys, f, 3)
    b.face([at(s, y) for s, y in pts], K.glass, K.glass_col, d=d)


def rose(b, at, cs, cy, r, K, d, n=8):
    """A round window."""
    b.face([at(cs + r * math.cos(math.tau * k / n), cy + r * math.sin(math.tau * k / n)) for k in range(n)],
           K.glass, K.glass_col, d=d)


def finial(b, x, y, z, h, K, r=0.45):
    """A gold spike with a small knop."""
    cone(b, x, z, r, y, y + h, 5, K.trim, K.trim_col)
    revolve(b, x, y + h * 0.3, z, [(0, -r * 1.2), (r * 1.6, 0), (0, r * 1.2)], 5, K.trim, K.trim_col)


def swept_gable(b, f, w, d, h, rise, K, over=1.5):
    """A steep roof over a w x d block (ridge along local Z) whose eaves sweep out: a shallow lower pitch under a steep
    upper one. Gables of wall, a round window high in each, gold finials on the ridge. Returns the ridge height."""
    kn, ky = w * 0.3, h + rise * 0.36
    eu, ey = w / 2 + over, h - over * 0.3
    ry = h + rise
    L = d / 2 + over
    yw = ey + (ky - ey) * over / (eu - kn)               # where the lower pitch passes over the wall line
    cen = f(0, h - 3, 0)
    for s in (-1, 1):
        b.face([f(s * eu, ey, -L), f(s * eu, ey, L), f(s * kn, ky, L), f(s * kn, ky, -L)], K.roof,
               mul(K.roof_col, 0.9 if s < 0 else 1.0), away=cen)
        b.face([f(s * kn, ky, -L), f(s * kn, ky, L), f(0, ry, L), f(0, ry, -L)], K.roof,
               mul(K.roof_col, 0.82 if s < 0 else 0.95), away=cen)
    for s in (-1, 1):
        z = s * d / 2
        b.face([f(-w / 2, h, z), f(w / 2, h, z), f(w / 2, yw, z), f(kn, ky, z), f(-kn, ky, z), f(-w / 2, yw, z)],
               K.wall, K.wall_col, d=f.Z * s)
        b.face([f(kn, ky, z), f(0, ry, z), f(-kn, ky, z)], K.wall, mul(K.wall_col, 0.97), d=f.Z * s)
        rose(b, lambda u, y, z=z, s=s: f(u, y, z + s * 0.12), 0, ky + (ry - ky) * 0.3, min(w * 0.09, 2.6), K, f.Z * s)
        p = f(0, ry, s * L)
        finial(b, p.x, p.y - 0.3, p.z, 3.2 + w * 0.06, K)
    beam(b, f(0, ry + 0.15, -L), f(0, ry + 0.15, L), 0.3, K.trim, K.trim_col)           # a gold ridge line
    return ry


def elf_hall(b, f, w, d, h, K, rise=None, base=-6.0, side_wins=True, gables=(True, True)):
    """A tall hall (w across local X, d along local Z): corner pilasters, a row of long pointed windows down each
    side, a great window in each gable end, the steep sweeping roof."""
    rise = rise or w * 0.95
    obox(b, f, -w / 2, w / 2, base, h, -d / 2, d / 2, K.wall, K.wall_col, top=False)
    for su in (-1, 1):
        for sz in (-1, 1):
            obox(b, f, su * w / 2 - 0.8, su * w / 2 + 0.8, base, h + 0.4, sz * d / 2 - 0.8, sz * d / 2 + 0.8, K.wall,
                 mul(K.wall_col, 1.03))
    obox(b, f, -w / 2 - 0.4, w / 2 + 0.4, h - 1.0, h, -d / 2 - 0.4, d / 2 + 0.4, K.wall, mul(K.wall_col, 1.04),
         top=False)                                                                     # a cornice
    if side_wins:
        n = max(2, int(d / 5.5))
        ww = min(1.9, d / n * 0.42)
        for su in (-1, 1):
            for k in range(n):
                zc = -d / 2 + (k + 0.5) * d / n
                win(b, lambda s, y, su=su: f(su * (w / 2 + 0.1), y, s), zc - ww / 2, zc + ww / 2, h * 0.24, h * 0.66,
                    K, f.X * su)
    for sz, on in zip((-1, 1), gables):
        if on:
            gw = min(w * 0.24, 6.5)
            win(b, lambda u, y, sz=sz: f(u, y, sz * (d / 2 + 0.1)), -gw / 2, gw / 2, h * 0.14, h * 0.7, K, f.Z * sz,
                f=0.9)
            for k in (-1, 1):
                win(b, lambda u, y, sz=sz: f(u, y, sz * (d / 2 + 0.1)), k * w * 0.3 - 0.8, k * w * 0.3 + 0.8,
                    h * 0.24, h * 0.62, K, f.Z * sz)
    return swept_gable(b, f, w, d, h, rise, K)


def elf_tower(b, x, z, y0, r, h, K, n=8, spire=None, balcony=True, base=-6.0):
    """A slender round tower: a tapering shaft with slit windows, a balcony on a flared corbel high up, a lantern of
    tall arched lights, then a needle spire whose foot sweeps out, and a gold finial. Returns the tip's height."""
    r1 = r * 0.88
    yt = y0 + h
    frustum(b, circle(x, z, r * 1.05, n), circle(x, z, r, n), y0 + base, y0, K.wall, K.wall_col, top=False)
    frustum(b, circle(x, z, r, n), circle(x, z, r1, n), y0, yt, K.wall, K.wall_col, top=False)

    def rad(y):
        return r + (r1 - r) * (y - y0) / h
    ap = math.cos(math.pi / n)
    for k in range(n):
        if k % 2:
            continue
        a = math.tau * (k + 0.5) / n
        o, t = Vector((math.cos(a), 0, math.sin(a))), Vector((-math.sin(a), 0, math.cos(a)))
        for frac in (0.3, 0.55):
            yy = y0 + h * frac

            def at(s, y, o=o, t=t):
                return Vector((x, y, z)) + o * (rad(y) * ap + 0.12) + t * s
            win(b, at, -0.45, 0.45, yy, yy + h * 0.09, K, o)
    if balcony:
        yb = y0 + h * 0.74
        rb = rad(yb)
        revolve(b, x, yb, z, [(rb, -r * 0.7), (rb * 1.42, 0), (rb * 1.42, 0.8), (rb * 1.42 - 0.45, 1.9),
                              (rb * 1.42 - 0.9, 1.9), (rb * 1.42 - 0.9, 0.8), (rb, 0.8)], n, K.wall, mul(K.wall_col, 1.02))
    revolve(b, x, yt, z, [(r1, 0), (r1 * 1.16, 0.9), (r1 * 1.16, 1.6), (r1 * 0.86, 1.6)], n, K.wall, mul(K.wall_col, 1.03))
    lh = r * 1.5
    yl = yt + 1.6
    cyl(b, x, z, r1 * 0.86, yl, yl + lh, n, K.wall, K.wall_col, top=False)
    for k in range(n):
        a = math.tau * (k + 0.5) / n
        o, t = Vector((math.cos(a), 0, math.sin(a))), Vector((-math.sin(a), 0, math.cos(a)))
        hw = r1 * 0.86 * math.sin(math.pi / n) * 0.55

        def at(s, y, o=o, t=t):
            return Vector((x, y, z)) + o * (r1 * 0.86 * ap + 0.1) + t * s
        win(b, at, -hw, hw, yl + 0.5, yl + lh * 0.62, K, o, f=0.7)
    sh = spire or r * 5.0
    ys = yl + lh
    rs = r1 * 1.12
    revolve(b, x, ys, z, [(r1 * 0.86, 0), (rs, 0.2), (rs * 0.6, sh * 0.12), (rs * 0.34, sh * 0.36), (rs * 0.14, sh * 0.7),
                          (0, sh)], n, K.roof, K.roof_col, shade=0.16)
    finial(b, x, ys + sh - 0.6, z, r * 1.1 + 1.5, K, r=0.35)
    return ys + sh


def swept_hip(b, f, w, d, h, rise, K, over=1.6):
    """A hipped roof over a w x d block whose four slopes sweep out at the eaves (two pitches each); a gold finial
    at each end of the ridge, or at the apex."""
    eu, ed, ey = w / 2 + over, d / 2 + over, h - over * 0.3
    ku, kd, ky = w * 0.3, d / 2 - w * 0.2, h + rise * 0.36
    rl, ry = max(d / 2 - w / 2, 0.0), h + rise
    E = [f(-eu, ey, -ed), f(eu, ey, -ed), f(eu, ey, ed), f(-eu, ey, ed)]
    Q = [f(-ku, ky, -kd), f(ku, ky, -kd), f(ku, ky, kd), f(-ku, ky, kd)]
    r0, r1 = f(0, ry, -rl), f(0, ry, rl)
    cen = f(0, h - 3, 0)
    for i in range(4):
        j = (i + 1) % 4
        b.face([E[i], E[j], Q[j], Q[i]], K.roof, mul(K.roof_col, (0.92, 1.0, 0.96, 0.88)[i]), away=cen)
    for q, k in (([Q[0], Q[1], r0], 0), ([Q[1], Q[2], r1, r0], 1), ([Q[2], Q[3], r1], 2), ([Q[3], Q[0], r0, r1], 3)):
        b.face(q, K.roof, mul(K.roof_col, (0.84, 0.95, 0.9, 0.8)[k]), away=cen)
    for p in ((r0, r1) if rl > 0 else (r0,)):
        finial(b, p.x, p.y - 0.3, p.z, 2.6 + w * 0.06, K)
    if rl > 0:
        beam(b, r0 + Vector((0, 0.15, 0)), r1 + Vector((0, 0.15, 0)), 0.3, K.trim, K.trim_col)
    return ry


def elf_house(b, f, w, d, h, K, rise=None, turret=1, balcony=True, base=-6.0):
    """A house of the Eldar: tall walls with two rows of long pointed windows, a sweeping hipped roof, a balcony on
    its front (+Z), a slender turret with a needle spire at a front corner (turret: +1 right, -1 left, 0 none)."""
    rise = rise or w * 0.85
    obox(b, f, -w / 2, w / 2, base, h, -d / 2, d / 2, K.wall, K.wall_col, top=False)
    obox(b, f, -w / 2 - 0.35, w / 2 + 0.35, h - 0.9, h, -d / 2 - 0.35, d / 2 + 0.35, K.wall, mul(K.wall_col, 1.04),
         top=False)
    rows = ((0.12, 0.42), (0.55, 0.84)) if h > 8.5 else ((0.2, 0.7),)
    for y0f, y1f in rows:
        for su in (-1, 1):
            n = max(2, int(d / 5.0))
            for k in range(n):
                zc = -d / 2 + (k + 0.5) * d / n
                win(b, lambda s, y, su=su: f(su * (w / 2 + 0.1), y, s), zc - 0.8, zc + 0.8, h * y0f, h * y1f, K, f.X * su)
        for sz in (-1, 1):
            n = max(2, int(w / 5.0))
            for k in range(n):
                uc = -w / 2 + (k + 0.5) * w / n
                win(b, lambda u, y, sz=sz: f(u, y, sz * (d / 2 + 0.1)), uc - 0.8, uc + 0.8, h * y0f, h * y1f, K, f.Z * sz)
    if balcony:
        yb = h * 0.5
        obox(b, f, -w * 0.28, w * 0.28, yb - 0.5, yb, d / 2, d / 2 + 2.2, K.wall, mul(K.wall_col, 1.02))
        obox(b, f, -w * 0.28, w * 0.28, yb, yb + 1.1, d / 2 + 1.8, d / 2 + 2.2, K.wall, mul(K.wall_col, 1.05))
    swept_hip(b, f, w, d, h, rise, K)
    if turret:
        r = max(1.8, min(w, d) * 0.16)
        p = f(turret * (w / 2 + r * 0.4), 0, d / 2 + r * 0.4)
        elf_tower(b, p.x, p.z, f.o.y, r, h * 1.45, K, n=6, spire=r * 4.2, balcony=False, base=base)


def elf_rotunda(b, x, z, y0, r, h, K, n=10, base=-6.0):
    """A round hall: a drum of tall pointed windows ringed by a colonnade under a sloping roof, then a high leaf-shaped
    dome with a small lantern and a gold finial."""
    frustum(b, circle(x, z, r, n), circle(x, z, r, n), y0 + base, y0 + h, K.wall, K.wall_col, top=False)
    ap = math.cos(math.pi / n)
    for k in range(n):
        a = math.tau * (k + 0.5) / n
        o, t = Vector((math.cos(a), 0, math.sin(a))), Vector((-math.sin(a), 0, math.cos(a)))
        hw = r * math.sin(math.pi / n) * 0.42

        def at(s, y, o=o, t=t):
            return Vector((x, y, z)) + o * (r * ap + 0.12) + t * s
        win(b, at, -hw, hw, y0 + h * 0.6, y0 + h * 0.86, K, o)
    rc, hc = r + 3.4, h * 0.42
    for k in range(n * 2):
        a = math.tau * (k + 0.5) / (n * 2)
        cyl(b, x + rc * math.cos(a), z + rc * math.sin(a), 0.5, y0, y0 + hc, 6, K.wall, K.wall_col, top=False)
    revolve(b, x, y0 + hc, z, [(r, -0.01), (rc + 1.4, 0), (rc + 1.4, 0.9), (r, 3.2)], n * 2, K.roof, K.roof_col)
    revolve(b, x, y0 + h, z, [(r, 0), (r * 1.08, 0.8), (r * 1.08, 1.5), (r * 1.0, 1.5)], n, K.wall, mul(K.wall_col, 1.04))
    yd = y0 + h + 1.5
    revolve(b, x, yd, z, [(r * 1.0, 0), (r * 0.97, r * 0.3), (r * 0.8, r * 0.68), (r * 0.5, r * 1.02), (r * 0.22, r * 1.3),
                          (r * 0.1, r * 1.42)], n, K.roof, K.roof_col, shade=0.15)
    yl = yd + r * 1.42
    cyl(b, x, z, r * 0.1 + 0.6, yl, yl + r * 0.3, 6, K.wall, K.wall_col, top=False)
    cone(b, x, z, r * 0.1 + 1.0, yl + r * 0.3, yl + r * 0.3 + r * 0.55, 6, K.roof, K.roof_col)
    finial(b, x, yl + r * 0.85 - 0.4, z, 2.5 + r * 0.25, K, r=0.35)


def elf_pavilion(b, x, z, y0, r, h, K, n=8, plinth=3.0):
    """An open round pavilion: a stepped plinth, a ring of slender columns, a deep band, and a leaf-shaped dome
    sweeping up to a point; a gold finial."""
    revolve(b, x, y0 - plinth - 4, z, [(r * 1.3, 0), (r * 1.3, plinth + 3.4), (r * 1.14, plinth + 3.4),
                                       (r * 1.14, plinth + 4.2), (0, plinth + 4.2)], n, K.wall, mul(K.wall_col, 0.96))
    yb = y0 + 0.2
    for k in range(n):
        a = math.tau * (k + 0.5) / n
        cyl(b, x + r * math.cos(a), z + r * math.sin(a), 0.42 + r * 0.02, yb, yb + h, 6, K.wall, K.wall_col, top=False)
    yt = yb + h
    revolve(b, x, yt, z, [(0, 0), (r * 1.08, 0), (r * 1.08, 1.4)], n, K.wall, mul(K.wall_col, 1.03))
    revolve(b, x, yt + 1.4, z, [(r * 1.08, 0), (r * 1.3, 0.1), (r * 1.14, r * 0.38), (r * 0.82, r * 0.9),
                                (r * 0.42, r * 1.38), (r * 0.15, r * 1.85), (0, r * 2.3)], n, K.roof, K.roof_col, shade=0.15)
    finial(b, x, yt + 1.4 + r * 2.3 - 0.4, z, 2.2 + r * 0.3, K, r=0.3)


def elf_arcade(b, f, u0, u1, bays, y0, hc, K, depth=2.2, base=-6.0, f_arch=0.72):
    """An arcade of pointed arches on slender columns along local X (u0..u1), its depth across local Z: a gallery
    before a hall, a covered walk, or a pier's arches standing in the water."""
    span = (u1 - u0) / bays
    cr = min(0.85, span * 0.1)
    ys = y0 + hc
    apex_y = max(y for _, y in arch_pts(0, span - 2 * cr, ys, f_arch, 4))
    yt = apex_y + max(1.2, span * 0.12)
    hd = depth / 2
    for k in range(bays + 1):
        u = u0 + k * span
        poly = [(p.x, p.z) for p in (f(u + cr * math.cos(math.tau * j / 6), 0, cr * math.sin(math.tau * j / 6) * hd / cr * 0.98)
                                     for j in range(6))]
        prism(b, poly, y0 + base, ys, K.wall, mul(K.wall_col, 1.02), top=False)
    for k in range(bays):
        ua, ub = u0 + k * span, u0 + (k + 1) * span
        ap = arch_pts(ua + cr, ub - cr, ys, f_arch, 4)                       # from the right springer to the left
        half = len(ap) // 2
        right = [(ub, ys)] + ap[:half + 1]                                    # right springer up to the apex
        left = ap[half:] + [(ua, ys)]                                         # apex down to the left springer
        for w, s in ((hd, 1), (-hd, -1)):
            d = f.Z * s
            for corner, chain in (((ub, yt), right + [((ua + ub) / 2, yt)]), ((ua, yt), [((ua + ub) / 2, yt)] + left)):
                for (pa, pb) in zip(chain[:-1], chain[1:]):
                    b.face([f(corner[0], corner[1], w), f(pa[0], pa[1], w), f(pb[0], pb[1], w)], K.wall, K.wall_col, d=d)
        mid = f((ua + ub) / 2, ys, 0)
        for pa, pb in zip(ap[:-1], ap[1:]):
            b.face([f(pa[0], pa[1], hd), f(pb[0], pb[1], hd), f(pb[0], pb[1], -hd), f(pa[0], pa[1], -hd)], K.wall,
                   mul(K.wall_col, 0.8), to=mid)
    obox(b, f, u0 - cr - 0.6, u1 + cr + 0.6, yt, yt + 0.9, -hd - 0.5, hd + 0.5, K.wall, mul(K.wall_col, 1.05))
    for s in (-1, 1):                                                          # the ends above the end columns
        u = u0 - cr if s < 0 else u1 + cr
        b.face([f(u, ys, -hd), f(u, ys, hd), f(u, yt, hd), f(u, yt, -hd)], K.wall, K.wall_col, d=f.X * s)
    return yt + 0.9


def elf_bridge(b, p0, p1, y0, y1, width, rise, K, thick=1.2, n=12, rail=0.0, col=None):
    """A slender arched bridge from p0 to p1 (x, z): the deck rising `rise` at mid-span, deepening toward the
    springers; optional low parapets."""
    col = col or K.wall_col
    dx, dz = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dz)
    nx, nz = -dz / L * width / 2, dx / L * width / 2
    top, bot = [], []
    for k in range(n + 1):
        t = k / n
        x, z = p0[0] + dx * t, p0[1] + dz * t
        yd = y0 + (y1 - y0) * t + rise * math.sin(math.pi * t)
        top.append((x, yd, z))
        bot.append((x, yd - thick - (1 - math.sin(math.pi * t)) ** 2 * max(rise, 2.0) * 1.4, z))
    side = Vector((nx, 0, nz)).normalized()
    for k in range(n):
        (xa, ya, za), (xb, yb, zb) = top[k], top[k + 1]
        (_, ua, _), (_, ub, _) = bot[k], bot[k + 1]
        b.face([(xa + nx, ya, za + nz), (xb + nx, yb, zb + nz), (xb - nx, yb, zb - nz), (xa - nx, ya, za - nz)],
               K.wall, mul(col, 1.04), d=(0, 1, 0))
        b.face([(xa + nx, ua, za + nz), (xb + nx, ub, zb + nz), (xb - nx, ub, zb - nz), (xa - nx, ua, za - nz)],
               K.wall, mul(col, 0.7), d=(0, -1, 0))
        for s in (-1, 1):
            hy = rail if rail else 0.0
            b.face([(xa + s * nx, ua, za + s * nz), (xb + s * nx, ub, zb + s * nz), (xb + s * nx, yb + hy, zb + s * nz),
                    (xa + s * nx, ya + hy, za + s * nz)], K.wall, mul(col, 0.94), d=side * s)
            if rail:
                ix, iz = s * (nx - nx / abs(width / 2) * 0.45), s * (nz - nz / abs(width / 2) * 0.45)
                b.face([(xa + ix, ya, za + iz), (xb + ix, yb, zb + iz), (xb + ix, yb + rail, zb + iz),
                        (xa + ix, ya + rail, za + iz)], K.wall, mul(col, 0.9), d=side * -s)
                b.face([(xa + s * nx, ya + rail, za + s * nz), (xb + s * nx, yb + rail, zb + s * nz),
                        (xb + ix, yb + rail, zb + iz), (xa + ix, ya + rail, za + iz)], K.wall, mul(col, 1.05), d=(0, 1, 0))


def elf_terrace(b, front, za, zb, xback, top, base, K, lawn, n=34, parapet=1.1, gaps=(), swap=False, niches=13.0,
                below=0.0):
    """A garden terrace along Z (za..zb) backing onto xback: its retaining wall follows front(z) (where front meets
    xback the terrace ends), a white parapet along its edge but at the gaps [(z, half_width)], a lawn on top; tall
    arched windows every `niches` metres along the wall (rooms in the terrace) where it stands well above `below`.
    swap: built turned a quarter (x, z) -> (z, -x), the edge facing +Z (toward the sea in the havens)."""
    def face(pts, mat, col, d):
        if swap:
            pts, d = [(p[2], p[1], -p[0]) for p in pts], (d[2], d[1], -d[0])
        b.face(pts, mat, col, d=d)
    run = niches / 2
    zs = [za + (zb - za) * k / n for k in range(n + 1)]
    for g, hw in gaps:                                         # sample the gaps' edges exactly
        zs += [g - hw, g + hw]
    zs = sorted(z for z in set(zs) if za <= z <= zb)
    xs = [front(z) for z in zs]
    for i in range(len(zs) - 1):
        z0, z1, x0, x1 = zs[i], zs[i + 1], xs[i], xs[i + 1]
        face([(x0, top, z0), (x1, top, z1), (xback, top, z1), (xback, top, z0)], PAINT, lawn, d=(0, 1, 0))
        out = (-(z1 - z0), 0, (x1 - x0))
        zm = (z0 + z1) / 2
        gap = any(abs(zm - g) < hw for g, hw in gaps)
        ytop = top if gap else top + parapet
        face([(x0, base, z0), (x1, base, z1), (x1, ytop, z1), (x0, ytop, z0)], K.wall, K.terrace_col, d=out)
        seg = math.hypot(x1 - x0, z1 - z0)
        run += seg
        if niches and not gap and run >= niches and seg > 2.6 and top - below > 7.5:
            run = 0.0
            tx, tz = (x1 - x0) / seg, (z1 - z0) / seg
            ox, oz = -tz * 0.12, tx * 0.12                               # (out of the wall: its normal is (-dz, dx))
            mx, mz = (x0 + x1) / 2 + ox, (z0 + z1) / 2 + oz
            yb, ys = max(below + 1.2, top - 7.2), top - 3.4
            pts = [(-0.85, yb), (0.85, yb)] + arch_pts(-0.85, 0.85, ys, 0.8, 3)
            face([(mx + tx * s, y, mz + tz * s) for s, y in pts], K.glass, K.glass_col, d=out)
        if not gap and parapet:
            L = math.hypot(x1 - x0, z1 - z0) or 1
            ix, iz = (z1 - z0) / L * 0.7, -(x1 - x0) / L * 0.7          # inward, toward the terrace
            face([(x0, ytop, z0), (x1, ytop, z1), (x1 + ix, ytop, z1 + iz), (x0 + ix, ytop, z0 + iz)], K.wall,
                   mul(K.terrace_col, 1.1), d=(0, 1, 0))
            face([(x0 + ix, top, z0 + iz), (x1 + ix, top, z1 + iz), (x1 + ix, ytop, z1 + iz), (x0 + ix, ytop, z0 + iz)],
                   K.wall, mul(K.terrace_col, 0.92), d=(-out[0], 0, -out[2]))


def rounded_front(xf, za, zb, xback, p=3.0, lobes=()):
    """A terrace edge: xf(z) bent back to xback at both ends (a superellipse), with round bastions [(z, R)] standing
    out from it."""
    zc, hz = (za + zb) / 2, (zb - za) / 2

    def front(z):
        u = min(1.0, abs(z - zc) / hz)
        env = (1 - u ** p) ** (1 / p)
        x = xf(z)
        for lz, R in lobes:
            if abs(z - lz) < R:
                x -= math.sqrt(R * R - (z - lz) ** 2)
        return xback - (xback - x) * env
    return front


def elf_stair(b, x0, z, y_top, y_bot, width, K, step=1.25, run=1.9, dirx=-1):
    """A straight flight from (x0, y_top) down toward dirx to y_bot, `width` across Z."""
    k = 0
    y = y_top
    while y > y_bot + 0.2:
        y -= step
        xa = x0 + dirx * k * run
        xb = xa + dirx * run
        obox(b, Frame(0, 0, 0, 0), min(xa, xb), max(xa, xb), y_bot - 4, max(y, y_bot) + 0.05, z - width / 2, z + width / 2,
             K.wall, mul(K.terrace_col, 1.06 if k % 2 else 1.0))
        k += 1
    return x0 + dirx * k * run


def swan_ship(b, x, y, z, yaw, L, K, sail=True, hull_col=(0.96, 0.96, 0.95), sail_col=(0.98, 0.98, 0.96)):
    """A white ship of the Eldar: a long low hull whose sheer sweeps up into a swan's neck and head at the prow and a
    tail at the stern, one mast with a full, curved sail (or none, furled)."""
    f = Frame(x, y, z, yaw)
    Bm = L * 0.11
    st = [(-0.5, 0.0, 5.2), (-0.42, 0.45, 3.4), (-0.25, 0.85, 2.5), (0.0, 1.0, 2.2), (0.25, 0.88, 2.5),
          (0.4, 0.55, 3.6), (0.5, 0.0, 5.6)]                                   # (along, half-beam, sheer above water)
    rows = []
    for a, hb, sheer in st:
        w = a * L
        rows.append([f(-Bm * hb, sheer, w), f(-Bm * hb * 0.8, -0.2, w), f(0, -1.4 * max(hb, 0.15), w),
                     f(Bm * hb * 0.8, -0.2, w), f(Bm * hb, sheer, w)])
    cen = f(0, 0.5, 0)
    for i in range(len(rows) - 1):
        for j in range(4):
            q = [rows[i][j], rows[i][j + 1], rows[i + 1][j + 1], rows[i + 1][j]]
            b.face(q, PAINT, mul(hull_col, 0.9 + 0.08 * (j in (0, 3))), away=cen)
        b.face([rows[i][0], rows[i + 1][0], rows[i + 1][4], rows[i][4]], PAINT, (0.62, 0.5, 0.36), d=(0, 1, 0))  # deck
        for j in (0, 4):                                                    # a gold strake along the sheer
            beam(b, rows[i][j] + Vector((0, 0.1, 0)), rows[i + 1][j] + Vector((0, 0.1, 0)), 0.3, K.trim, K.trim_col)
    # the swan's neck: rising from the stem, bowing forward then back, the head and a gold beak looking ahead
    s = L / 50
    neck = [(0.5 * L - 0.5, 5.0 / s), (0.5 * L + 1.6 * s, 7.5), (0.5 * L + 2.4 * s, 10.5), (0.5 * L + 1.2 * s, 13.4),
            (0.5 * L - 0.8 * s, 14.8)]
    for (w0, y0), (w1, y1) in zip(neck[:-1], neck[1:]):
        bole(b, f(0, y0 * s, w0), f(0, y1 * s, w1), 1.3 * s + 0.3, 0.9 * s + 0.25, PAINT, hull_col, n=6)
    hw, hy = neck[-1]
    ico(b, tuple(f(0, hy * s + 0.3, hw + 0.4)), 1.1 * s + 0.4, PAINT, hull_col, squash=(0.8, 0.8, 1.2), jitter=0.02)
    bole(b, f(0, hy * s + 0.2, hw + 1.2 * s + 0.6), f(0, hy * s - 0.2, hw + 2.8 * s + 1.0), 0.35 * s + 0.15, 0.05, K.trim,
         K.trim_col, n=4)
    bole(b, f(0, 5.0, -0.5 * L + 0.5), f(0, 9.0 * s + 2.4, -0.5 * L - 3.0 * s), 0.9 * s + 0.3, 0.1, PAINT, hull_col, n=5)
    mh = L * 0.62
    cyl(b, *tuple(f(0, 0, 0.04 * L))[::2], 0.35 + L * 0.006, y + 1.0, y + mh, 6, PAINT, (0.82, 0.78, 0.7), top=False)
    finial(b, *tuple(f(0, mh, 0.04 * L)), 2.0 + L * 0.02, K, r=0.25)
    if sail:
        sw, y_lo, y_hi = L * 0.42, L * 0.16, mh * 0.94
        grid = []
        for i in range(4):
            v = i / 3
            yy = y_lo + (y_hi - y_lo) * v
            ww = sw * (1.0 - 0.18 * v)
            grid.append([f(ww * (u - 0.5), yy, 0.04 * L + 1.0 + L * 0.06 * math.sin(math.pi * u) * math.sin(math.pi * (0.15 + 0.7 * v)))
                         for u in (0.0, 0.25, 0.5, 0.75, 1.0)])
        for i in range(3):
            for j in range(4):
                q = [grid[i][j], grid[i][j + 1], grid[i + 1][j + 1], grid[i + 1][j]]
                b.face(q, PAINT, mul(sail_col, 0.94 + 0.06 * math.sin(j)), d=tuple(f.Z))
                b.face(q[::-1], PAINT, mul(sail_col, 0.82), d=tuple(-f.Z))
        beam(b, f(-sw / 2, y_hi, 0.04 * L + 0.8), f(sw / 2, y_hi, 0.04 * L + 0.8), 0.25, PAINT, (0.82, 0.78, 0.7))


def elf_tree(b, x, y, z, rng, autumn=0.0, scale=1.0, kind=None):
    """A garden tree for an elven place: tall slender beeches and limes, round oaks, the odd pine; some turning gold."""
    k = kind or rng.choice(["tall", "tall", "round", "round", "cone"])
    if k == "cone":
        tree(b, x, y, z, rng.uniform(18, 26) * scale, rng.uniform(5, 7) * scale, rng.choice(CONIFER), kind="cone")
        return
    col = rng.choice(AUTUMN) if rng.random() < autumn else rng.choice(GREENS)
    if k == "tall":
        tree(b, x, y, z, rng.uniform(16, 24) * scale, rng.uniform(4.2, 5.8) * scale, col, kind="tall")
    else:
        tree(b, x, y, z, rng.uniform(13, 18) * scale, rng.uniform(5.5, 7.5) * scale, col, kind="round")


AUTUMN = [(0.75, 0.3, 0.03), (0.6, 0.17, 0.02), (0.8, 0.45, 0.04), (0.5, 0.12, 0.02), (0.7, 0.38, 0.05)]   # (linear)


def surface_fall(b, ground, z, x_top, dirx, width, bottom=None, lip=18.0, step=2.5):
    """A waterfall down a valley wall at fixed z, laid on the map's own surface (ground: the surveyed land): from the
    brink at x_top it runs toward dirx (+1/-1, into the valley) a little proud of the slope, widening as it falls,
    until it lands (at `bottom`, or where the slope levels out); a short stream above the brink and foam below.
    Returns the landing point (x, y)."""
    pts = []
    x = x_top
    prev = None
    while abs(x - x_top) < 200:
        y = ground(x, z)
        if bottom is not None and y <= bottom:
            pts.append((x + dirx * 1.0, bottom + 0.4))
            break
        if prev is not None and prev - y < 0.35 * step and len(pts) > 3:
            break
        pts.append((x + dirx * 6.5, y + 3.0))       # (clear of the gullies and spurs terrain-cdlod.js adds on steep ground)
        prev = y
        x += dirx * step
    n = len(pts) - 1
    for k in range(n):
        (xa, ya), (xb, yb) = pts[k], pts[k + 1]
        wa, wb = width * (0.65 + 0.5 * k / n), width * (0.65 + 0.5 * (k + 1) / n)
        b.face([(xa, ya, z - wa / 2), (xa, ya, z + wa / 2), (xb, yb, z + wb / 2), (xb, yb, z - wb / 2)], PAINT,
               (0.9, 0.95, 1.0), d=(dirx, 0.4, 0))
    # A ravine for it: dark boulders along both edges (white water on the pale green slope read as a plank), and
    # foaming ledges where it drops.
    rng = b.rng
    drop = 0.0
    for k in range(n):
        (xa, ya), (xb, yb) = pts[k], pts[k + 1]
        drop += ya - yb
        wa = width * (0.65 + 0.5 * k / n)
        for s in (-1, 1):
            if rng.random() < 0.5:
                ico(b, (xa + dirx * rng.uniform(-2, 2), ya - rng.uniform(0.3, 1.2), z + s * (wa / 2 + rng.uniform(1.2, 3.4))),
                    rng.uniform(2.4, 3.6), PAINT, mul((0.15, 0.14, 0.13), rng.uniform(0.8, 1.2)), squash=(1.1, 0.75, 1.0))
        if drop > 24 and k < n - 2:
            drop = 0.0
            wb = width * (0.65 + 0.5 * (k + 1) / n)
            ico(b, (xb + dirx * 0.6, yb + 0.3, z), wb * 0.55, PAINT, (0.95, 0.98, 1.0), squash=(0.9, 0.32, 1.25))
    ribbon(b, [(x_top - dirx * lip, z), (x_top + dirx * 1.0, z)], width * 0.55, lambda xx, zz: ground(xx, zz) + 0.3, PAINT,
           (0.36, 0.58, 0.74), lift=0.3, step=3.0)
    fx, fy = pts[-1][0] + dirx * 4, pts[-1][1]
    ico(b, (fx, fy, z), width * 0.85, PAINT, (0.95, 0.98, 1.0), squash=(1.3, 0.3, 1.2))
    return fx, fy


def rivendell():
    """FR II-1 'Many Meetings', II-3, Hobbit ch. 3 'A Short Rest': the Last Homely House in the deep hidden valley
    of the Bruinen. Original design in the elven kit above: the house on garden terraces stepping up the valley's
    southern side to the foot of its wall; a tall hall whose gable looks over the valley, wings, a round hall, galleries
    between them, the porch on the east side, a tall white tower; a stream falling from the valley wall into a pool and
    down the terraces under little bridges; falls down the far wall; pines on the heights, trees in the gardens (some
    turning gold: Frodo woke there in late October); the narrow stone bridge without a parapet. Laid on the atlas's own
    valley (tools/blender/sites/rivendell.json)."""
    b = B(704)
    rng = b.rng
    K = Elf()
    ground, _sea = site("rivendell")

    def xr(z):                                                         # the stream's course (landforms.js follows it)
        return -40 + 10 * math.sin(z / 90)

    XB = 222.0                                                         # the terraces run back into the south wall
    S_Z = 66.0                                                         # the stream down the terraces
    AX = -6.0                                                          # the axis: the great stair and the great hall
    T1 = rounded_front(lambda z: 12 + 4 * math.sin(z / 23), -136, 124, XB, lobes=((-104, 15), (96, 13)))
    T2 = rounded_front(lambda z: 74 + 3 * math.sin(z / 19), -116, 108, XB, lobes=((-90, 13), (22, 14)))
    T3 = rounded_front(lambda z: 130 + 2 * math.sin(z / 17), -100, 96, XB, lobes=((-74, 11),))
    lawn = (0.42, 0.6, 0.3)
    water = (0.36, 0.58, 0.74)
    gaps = ((AX, 6.0), (S_Z, 4.0))
    elf_terrace(b, T1, -136, 124, XB, 9.0, -6.0, K, lawn, gaps=gaps, below=0.0)
    elf_terrace(b, T2, -116, 108, XB, 21.0, 3.0, K, lawn, gaps=gaps, below=9.0)
    elf_terrace(b, T3, -100, 96, XB, 34.0, 15.0, K, lawn, gaps=gaps, below=21.0)

    def terrace_at(x, z):
        """The terrace top under (x, z), or None on the valley floor."""
        for T, top, za, zz in ((T3, 34.0, -100, 96), (T2, 21.0, -116, 108), (T1, 9.0, -136, 124)):
            if za < z < zz and x > T(z) and x < XB:
                return top
        return None

    def floor(x, z):
        t = terrace_at(x, z)
        return t if t is not None else ground(x, z)
    # the great stair up the axis, flight by flight
    for xf, yt, yb in ((T3(AX), 34.0, 21.0), (T2(AX), 21.0, 9.0), (T1(AX), 9.0, ground(T1(AX), AX))):
        elf_stair(b, xf, AX, yt, yb, 10.0, K)
    # The stream: down the south wall into a pool on the upper terrace, along each terrace in a stone rill, over its
    # edge, and across the valley floor to the Bruinen.
    xt = next(x for x in range(300, 120, -2) if ground(x, S_Z) < 112)
    lx, _ly = surface_fall(b, ground, S_Z, xt, -1, 8.0, bottom=34.6)
    px = min(lx - 4, 204.0)
    revolve(b, px, 30.0, S_Z, [(11, 0), (11, 5.2), (9.6, 5.2), (9.6, 4.6), (0, 4.6)], 12, K.wall, K.terrace_col)
    revolve(b, px, 34.7, S_Z, [(9.6, 0), (0, 0)], 12, PAINT, water)
    for xa, xb, y, ylow in ((px - 9.6, T3(S_Z), 34.0, 21.0), (T3(S_Z), T2(S_Z), 21.0, 9.0),
                            (T2(S_Z), T1(S_Z), 9.0, ground(T1(S_Z) - 4, S_Z))):
        for s in (-1, 1):
            obox(b, Frame(0, 0, 0, 0), xb, xa, y - 1, y + 0.9, S_Z + s * 2.6, S_Z + s * 3.3, K.wall, K.terrace_col)
        b.face([(xb, y + 0.5, S_Z - 2.6), (xb, y + 0.5, S_Z + 2.6), (xa, y + 0.5, S_Z + 2.6), (xa, y + 0.5, S_Z - 2.6)],
               PAINT, water, d=(0, 1, 0))
        fall(b, (xb + 0.5, y + 0.5, S_Z), ylow + 0.4, 4.2, (-1, 0))
        xm = (xa + xb) / 2
        elf_bridge(b, (xm, S_Z - 5.5), (xm, S_Z + 5.5), y + 0.4, y + 0.4, 3.0, 1.6, K, thick=0.6, n=6, rail=0.9)
    xs = T1(S_Z) - 6
    ribbon(b, [(xs, S_Z), (xs - 14, S_Z - 3), (xs - 30, S_Z + 2), (xr(S_Z) + 6, S_Z - 2)], 4.0,
           lambda x, z: ground(x, z), PAINT, water, lift=0.5, step=3.0)
    # Falls down the far (north) wall, where the house can hear them, and their streams across the floor.
    for z, w in ((-150, 9.0), (-30, 6.0), (150, 8.0)):
        xt = next(x for x in range(-300, 0, 2) if ground(x, z) < ground(-300, z) - 4)
        fx, _fy = surface_fall(b, ground, z, xt, 1, w)
        ribbon(b, [(fx, z), (fx + 18, z + 5), (xr(z) - 7, z + 3)], 3.0, lambda x, zz: ground(x, zz), PAINT, water,
               lift=0.5, step=3.0)

    # The upper terrace: the great hall, its gable and a gallery looking down the stair over the valley; wings and a
    # round hall either side, a gallery between them; the east porch on the upstream (eastern) end; the tall tower.
    W = -math.pi / 2                                                    # local +Z toward the river (-X)
    elf_hall(b, Frame(172, 34, AX, W), 28, 54, 17, K, rise=26)
    elf_arcade(b, Frame(140.5, 0, AX, W), -17, 17, 5, 34, 8.5, K, depth=2.4)
    elf_hall(b, Frame(180, 34, -60, 0), 18, 36, 13, K, rise=17)
    elf_arcade(b, Frame(172, 0, -31, 0), -22, 18, 5, 34, 7.0, K, depth=2.4)
    elf_house(b, Frame(184, 34, 40, W), 16, 28, 12, K, turret=-1, rise=13)
    elf_rotunda(b, 150, 40, 34, 8.0, 12, K)
    elf_arcade(b, Frame(178, 0, -88, math.pi), -32, 16, 6, 34, 7.5, K, depth=2.4)          # the porch, facing east
    elf_tower(b, 162, -66, 34, 5.4, 50, K, spire=27)
    elf_tower(b, 150, 16, 34, 3.4, 30, K, spire=17)
    elf_tower(b, 204, 22, 34, 3.0, 24, K, spire=15, balcony=False)
    elf_pavilion(b, T3(-74) + 9, -74, 34, 6.5, 8, K)                        # a belvedere on the east bastion
    # The middle terrace: a long range with a gallery toward the river, a house, pavilions on the bastions.
    elf_hall(b, Frame(104, 21, -42, 0), 16, 50, 12, K, rise=15)
    elf_arcade(b, Frame(89, 0, -42, W), -24, 24, 7, 21, 7.0, K, depth=2.2)
    elf_house(b, Frame(110, 21, 36, W), 14, 24, 11, K, turret=1)
    elf_tower(b, 92, 58, 21, 2.8, 22, K, spire=13, balcony=False)
    elf_pavilion(b, T2(-90) + 8, -90, 21, 5.5, 7, K)
    elf_pavilion(b, T2(22) + 9, 22, 21, 6.0, 7.5, K)
    # The lower terrace: gardens, two houses, pavilions on its bastions.
    elf_house(b, Frame(44, 9, -56, W), 12, 18, 9, K, turret=1)
    elf_house(b, Frame(46, 9, 34, W), 11, 16, 8, K, turret=-1, balcony=False)
    elf_pavilion(b, T1(-104) + 9, -104, 9, 5.0, 6.5, K)
    elf_pavilion(b, T1(96) + 8, 96, 9, 4.5, 6, K)
    # The narrow stone bridge without a parapet over the Bruinen, and the paths to it and up to the stair.
    zb = 40
    xa, xb = xr(zb) - 22, xr(zb) + 20
    elf_bridge(b, (xa, zb), (xb, zb), ground(xa, zb) + 0.6, ground(xb, zb) + 0.6, 3.4, 5.5, K, thick=1.0, n=12,
               col=K.terrace_col)
    path = (0.66, 0.6, 0.48)
    ribbon(b, [(xb, zb), (-6, 24), (T1(AX) - 22, AX + 4), (T1(AX) - 18, AX)], 4.0, ground, PAINT, path, lift=0.4, step=3.0)
    ribbon(b, [(xa, zb), (-80, 58), (-98, 92), (-104, 140), (-100, 200), (-96, 260)], 4.0, ground, PAINT, path, lift=0.4,
           step=3.0)

    # Trees: pines on the heights, gardens on the terraces and the valley floor (some gold), none on the paths.
    keep_out = [(172, AX, 32), (180, -60, 22), (184, 40, 18), (150, 40, 13), (104, -42, 28), (110, 36, 16), (44, -56, 12),
                (46, 34, 11), (162, -66, 9), (150, 16, 6), (204, 22, 5), (px, S_Z, 14), (186, -88, 8), (170, -88, 8),
                (170, -31, 6), (150, -31, 6), (190, -31, 6),
                (T3(-74) + 9, -74, 9), (T2(-90) + 8, -90, 8), (T2(22) + 9, 22, 8), (T1(-104) + 9, -104, 7),
                (T1(96) + 8, 96, 7), (92, 58, 4)]

    def clear(x, z, r=4):
        if abs(z - AX) < 9 or abs(z - S_Z) < 6:
            return False
        return all(math.hypot(x - a, z - c) > rr + r for a, c, rr in keep_out)

    def flat(x, z, d=8):
        return max(abs(ground(x + d, z) - ground(x - d, z)), abs(ground(x, z + d) - ground(x, z - d))) < 5
    placed = 0
    for _ in range(3000):                                               # the terrace gardens first
        if placed >= 70:
            break
        x, z = rng.uniform(0, XB), rng.uniform(-136, 124)
        y = terrace_at(x, z)
        if y is None:
            continue
        for T, za, zz in ((T3, -100, 96), (T2, -116, 108), (T1, -136, 124)):
            if za < z < zz and x > T(z):
                ok = x > T(z) + 3 and za + 8 < z < zz - 8
                break
        if ok and clear(x, z, 3):
            elf_tree(b, x, y, z, rng, autumn=0.35, scale=0.75, kind=rng.choice(["tall", "tall", "round"]))
            placed += 1
    placed = 0
    for _ in range(4000):
        if placed >= 200:
            break
        x, z = rng.uniform(-300, 300), rng.uniform(-290, 290)
        if abs(x - xr(z)) < 14 or abs(z - zb) < 8 and xa - 6 < x < xb + 6:
            continue
        y = terrace_at(x, z)
        if y is None:
            g = ground(x, z)
            if not flat(x, z):
                continue                                                # (none on the walls' faces)
            if g > 60:                                                  # the heights: pines
                if abs(z) < 270 and rng.random() < 0.75:
                    tree(b, x, g, z, rng.uniform(20, 28), rng.uniform(6, 8), rng.choice(CONIFER), kind="cone")
                    placed += 1
                continue
            if -136 < z < 124 and T1(z) - 5 < x < XB:
                continue                                                # (against a terrace wall)
            y = g
        else:
            for T, za, zz in ((T3, -100, 96), (T2, -116, 108), (T1, -136, 124)):
                if za < z < zz and x > T(z):
                    if x < T(z) + 3 or z < za + 8 or z > zz - 8:
                        y = None
                    break
            if y is None:
                continue
        if not clear(x, z):
            continue
        elf_tree(b, x, y, z, rng, autumn=0.3, scale=1.0 if y < 5 else 0.8)
        placed += 1
    return b, (640, 640), 190


def mallorn(b, x, y, z, h, rng, flets=(0.34, 0.5), stair=True, great=False, crown=0.0):
    """A mallorn: a tall smooth silver-grey trunk, golden leaves in wide tiers, white flets in
    its branches and a white stair winding up to them."""
    tr = h * (0.062 if great else 0.05)
    bark = (0.44, 0.42, 0.37)            # (linear: a warm silver-grey under the blue sky, not ice)
    cyl(b, x, z, tr, y - 4, y + h * 0.42, 8, PAINT, bark, top=False)
    cyl(b, x, z, tr * 0.68, y + h * 0.42, y + h * 0.8, 7, PAINT, mul(bark, 1.03), top=False)
    for k in range(4):                                                     # boughs under the first flet
        a = k * math.pi / 2 + rng.uniform(-0.3, 0.3)
        beam(b, (x, y + h * 0.3, z), (x + h * 0.16 * math.cos(a), y + h * 0.4, z + h * 0.16 * math.sin(a)), tr * 0.25,
             PAINT, bark)
    # (linear values: the deep gold of the map's own mallorns, tree-kit.js; the pale golds read lemon-white)
    golds = [(0.86, 0.46, 0.04), (0.74, 0.37, 0.03), (0.92, 0.55, 0.07), (0.68, 0.42, 0.04), (0.84, 0.42, 0.05)]
    for k, (fy, fr, sq) in enumerate(((0.56, 0.3, 0.34), (0.7, 0.25, 0.36), (0.84, 0.18, 0.42), (0.95, 0.1, 0.6))):
        ox, oz = rng.uniform(-0.05, 0.05) * h, rng.uniform(-0.05, 0.05) * h
        ico(b, (x + ox, y + h * (fy + crown * (1 - 0.5 * k / 3)), z + oz), h * fr * rng.uniform(0.88, 1.08), PAINT,
            mul(rng.choice(golds), 0.92 + 0.05 * k), squash=(1, sq, 1), sub=1 if k == 0 else 0, jitter=0.2)
    for k in range(2):                                                     # side clusters on the long boughs
        a = rng.uniform(0, math.tau)
        ico(b, (x + h * 0.2 * math.cos(a), y + h * (0.64 + crown + 0.06 * k), z + h * 0.2 * math.sin(a)), h * 0.12, PAINT,
            rng.choice(golds), squash=(1, 0.6, 1), jitter=0.2)
    for i, fl in enumerate(flets):                                         # white flets
        fy = y + h * fl
        fr = tr + h * (0.09 - 0.015 * i)
        prism(b, circle(x, z, fr, 12, phase=0.2 * i), fy - 0.9, fy, WHITE, (0.98, 0.97, 0.94))
        for k in range(0, 12, 2 if great else 3):                          # a light rail
            px_, pz_ = P(math.tau * k / 12 + 0.2 * i, fr - 0.5, x, z)
            obox(b, Frame(px_, fy, pz_, math.tau * k / 12), -0.25, 0.25, 0, 1.6, -0.25, 0.25, WHITE, (0.98, 0.97, 0.94),
                 top=False)
    if stair:
        top = y + h * flets[0]
        n = int((top - y) / 4.0)
        for k in range(n):
            a = k * 0.7
            sx, sz = P(a, tr + 2.4, x, z)
            obox(b, Frame(sx, y + k * 4.0, sz, a), -1.6, 1.6, 0, 0.6, -1.2, 1.2, WHITE, (0.98, 0.97, 0.94))


def caras_galadhon():
    """FR II-7: beyond a deep fosse and a white bridge, a green wall encircling a green hill
    thronged with mallorn-trees taller than any in the land, standing like living towers, with
    many-tiered branches; the gates where the ends of the wall overlap; white paths and stairs
    up to flets on many levels; on the hill-top a lawn with a fountain in a silver basin, and on
    its south side the mightiest tree, a wide white ladder beside it, the high flet and the hall."""
    b = B(705)
    rng = b.rng
    RW, RF = 282, 302                                                        # the green wall, the fosse

    def hill(x, z):
        r = math.hypot(x, z)
        y = 52 * (1 - smooth(20, 268, r) ** 1.25)
        y += 12 * math.exp(-((r - RW) / 8) ** 2)                             # the green wall's bank
        y -= 11 * math.exp(-((r - RF) / 8) ** 2)                             # the fosse
        return y + 1.5 * fbm(x, z, 50) - 1

    def paint(x, z, y, nrm):
        r = math.hypot(x, z)
        if r < 34:
            return GRASSP, (1.05, 1.08, 0.9)                                  # the lawn
        if RF - 7 < r < RF + 7:
            return GRASSP, (0.6, 0.7, 0.55)
        v = 0.9 + 0.12 * fbm(x, z, 40)
        return GRASSP, (v * 0.95, v * 1.02, v * 0.85)
    radial(b, 0, 0, 330, 18, 56, hill, paint)
    # The green wall, its two ends overlapping at the gate; the white bridge over the fosse.
    wy = hill(0, RW) - 6
    ring_wall(b, 0, 0, RW, 0.16, math.tau - 0.02, wy, wy + 20, 10, GRASSP, (0.75, 0.88, 0.62), seg=16,
              inner_y0=wy + 8, inner_col=(0.66, 0.8, 0.56))
    ring_wall(b, 0, 0, RW + 16, -0.24, 0.1, wy - 2, wy + 20, 10, GRASSP, (0.75, 0.88, 0.62), seg=16,
              inner_y0=wy + 6, inner_col=(0.66, 0.8, 0.56))
    bx, bz = P(0.13, RF)
    bridge = Frame(bx, 0, bz, 0.13)
    for k in range(8):
        t0, t1 = k / 8, (k + 1) / 8
        p0 = bridge(0, hill(*P(0.13, RF - 22)) + 2.2 + 3 * math.sin(math.pi * t0), -22 + 44 * t0)
        p1 = bridge(0, hill(*P(0.13, RF - 22)) + 2.2 + 3 * math.sin(math.pi * t1), -22 + 44 * t1)
        beam(b, p0, p1, 3.4, WHITE, (0.97, 0.97, 0.94))
    # The white paved way up through the overlapping gate to the lawn; a fountain in a silver basin.
    way = [P(0.13, RF + 26), P(0.13, RF - 26), P(0.04, RW + 8), P(-0.1, RW), P(-0.16, RW - 14), P(-0.02, 230),
           P(0.25, 180), P(0.35, 130), P(0.18, 90), P(0.0, 52), P(0.0, 36)]
    ribbon(b, way, 6, hill, WHITE, (0.96, 0.95, 0.9), lift=0.3, step=6)
    wayd = [(ax + (ex - ax) * t / 6, az + (ez - az) * t / 6) for (ax, az), (ex, ez) in zip(way[:-1], way[1:])
            for t in range(6)]
    fy = hill(0, 0)
    cyl(b, 0, -8, 7, fy - 1, fy + 2.4, 14, WHITE, (0.9, 0.92, 0.95), top=False)
    b.face([(x, fy + 2.0, z) for x, z in circle(0, -8, 6.4, 14)], PAINT, (0.6, 0.76, 0.9), d=(0, 1, 0))
    # The mallorns: few and very great, standing like towers; flets on many levels.
    trees = [(0.0, 64.0, 240.0)]
    for _ in range(600):
        if len(trees) >= 15:
            break
        r, th = rng.uniform(70, 250), rng.uniform(-math.pi, math.pi)
        x, z = P(th, r)
        if min(math.hypot(x - px, z - pz) for px, pz in wayd) < 24:
            continue
        # (the greatest of the mallorns stood in the city: taller than the Golden Wood's trees around it, which the
        # map draws at their own scale; at 120-150 m the city's crowns sat below the wood's)
        if all(math.hypot(x - t[0], z - t[1]) > 86 for t in trees):
            trees.append((x, z, rng.uniform(165, 205)))
    for i, (x, z, h) in enumerate(trees):
        y = hill(x, z)
        if i == 0:
            mallorn(b, x, y, z, h, rng, flets=(0.22, 0.34, 0.48), stair=False, great=True, crown=0.09)
        else:
            mallorn(b, x, y, z, h, rng, flets=(0.3, 0.44) if rng.random() < 0.6 else (0.26, 0.38, 0.5))
    # The mightiest tree: the wide white ladder to its first flet, the hall on the high flet.
    x, z, h = trees[0]
    y = hill(x, z)
    tr = h * 0.062
    for s in (-1, 1):
        beam(b, (x + s * 3.2, y, z - tr - 2), (x + s * 3.2, y + h * 0.22, z - tr - 0.6), 0.6, WHITE, (0.98, 0.97, 0.94))
    for k in range(int(h * 0.22 / 4)):
        obox(b, Frame(x, y + 2 + k * 4, z - tr - 1.6, 0), -3.2, 3.2, -0.3, 0.3, -0.4, 0.4, WHITE, (0.98, 0.97, 0.94),
             top=False)
    hy = y + h * 0.48
    house2(b, Frame(x + 3, hy, z + 2, 0.3), 16, 22, 7, 32, WHITE, WHITE, (0.98, 0.97, 0.93), (0.9, 0.92, 0.86),
           base=0, hipped=True)
    return b, (660, 660), 200


def site(name):
    """A surveyed site (tools/blender/sites/<name>.json): the atlas's land under a piece, in the piece's frame.
    Returns height(x, z) (bilinear; the sea counts as 0) and sea(x, z)."""
    d = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "sites", name + ".json"), encoding="utf-8"))
    x0, z0, nx, nz = d["x0"], d["z0"], d["nx"], d["nz"]
    sx, sz = d.get("dx", d.get("step")), d.get("dz", d.get("step"))
    if "hex" in d:                                      # rows of hex pairs, each the height plus an offset
        H = [[int(r[k:k + 2], 16) - d["offset"] for k in range(0, len(r), 2)] for r in d["hex"]]
    else:
        H = d["h"]

    def cell(i, j):
        v = H[min(max(j, 0), nz - 1)][min(max(i, 0), nx - 1)]
        return 0.0 if v is None else v

    def height(x, z):
        u, v = (x - x0) / sx, (z - z0) / sz
        i, j = int(math.floor(u)), int(math.floor(v))
        fu, fv = u - i, v - j
        return ((cell(i, j) * (1 - fu) + cell(i + 1, j) * fu) * (1 - fv) +
                (cell(i, j + 1) * (1 - fu) + cell(i + 1, j + 1) * fu) * fv)

    def sea(x, z):
        i, j = int(round((x - x0) / sx)), int(round((z - z0) / sz))
        return H[min(max(j, 0), nz - 1)][min(max(i, 0), nx - 1)] is None
    return height, sea


def quay(b, front, depth, y, K, base=-6.0, col=None, parapet=0.0, steps=()):
    """A stone quay or mole along the polyline `front` [(x, z)]: paved `depth` metres to its left (looking along the
    line), walls down into the water, an optional parapet on the front edge; stairs down to the water at the
    given indices."""
    col = col or K.terrace_col
    for i, ((ax, az), (bx, bz)) in enumerate(zip(front[:-1], front[1:])):
        L = math.hypot(bx - ax, bz - az) or 1
        lx, lz = -(bz - az) / L, (bx - ax) / L                 # left of the line
        q = [(ax, y, az), (bx, y, bz), (bx + lx * depth, y, bz + lz * depth), (ax + lx * depth, y, az + lz * depth)]
        b.face(q, K.wall, mul(col, 1.05), d=(0, 1, 0))
        b.face([(ax, base, az), (bx, base, bz), (bx, y + parapet, bz), (ax, y + parapet, az)], K.wall, col, d=(-lx, 0, -lz))
        if parapet:
            ix, iz = lx * 0.8, lz * 0.8
            b.face([(ax, y + parapet, az), (bx, y + parapet, bz), (bx + ix, y + parapet, bz + iz),
                    (ax + ix, y + parapet, az + iz)], K.wall, mul(col, 1.1), d=(0, 1, 0))
            b.face([(ax + ix, y, az + iz), (bx + ix, y, bz + iz), (bx + ix, y + parapet, bz + iz),
                    (ax + ix, y + parapet, az + iz)], K.wall, mul(col, 0.92), d=(lx, 0, lz))
        if depth < 30:                                          # a mole: its back wall too
            b.face([(ax + lx * depth, base, az + lz * depth), (bx + lx * depth, base, bz + lz * depth),
                    (bx + lx * depth, y, bz + lz * depth), (ax + lx * depth, y, az + lz * depth)], K.wall, mul(col, 0.95),
                   d=(lx, 0, lz))
        if i in steps:
            mx, mz = (ax + bx) / 2, (az + bz) / 2
            yaw = math.atan2(-lx, -lz)                          # local +Z out over the water
            for k in range(4):
                obox(b, Frame(mx, 0, mz, yaw), -3.5, 3.5, -2.5, y - 0.8 * (k + 1), 0.6 + 1.4 * k, 2.0 + 1.4 * k, K.wall,
                     mul(col, 1.0 if k % 2 else 0.94))
    for (ax, az), (bx, bz) in ((front[0], front[1]), (front[-1], front[-2])):   # the ends
        L = math.hypot(bx - ax, bz - az) or 1
        lx, lz = -(bz - az) / L, (bx - ax) / L
        if (ax, az) == front[-1]:
            lx, lz = -lx, -lz
        b.face([(ax, base, az), (ax + lx * depth, base, az + lz * depth), (ax + lx * depth, y, az + lz * depth), (ax, y, az)],
               K.wall, mul(col, 0.9), d=(-(bx - ax), 0, -(bz - az)))


def bastion(b, x, z, r, y, K, base=-6.0, n=12):
    """A round platform with a parapet: the foot of a lighthouse at a mole's end, a terrace's bastion."""
    revolve(b, x, base, z, [(r, 0), (r, y - base + 1.1), (r - 0.8, y - base + 1.1), (r - 0.8, y - base), (0, y - base)], n,
            K.wall, K.terrace_col)


def grey_havens():
    """RotK VI-9 'The Grey Havens', Appendix A and B: Mithlond at the head of the Gulf of Lune, where Círdan the
    Shipwright dwelt and the white ships waited. Original design in the elven kit: the haven a broad basin held
    between a long curving mole and a shorter one from the headland, slender lighthouses at its mouth; a white
    quay with an arcade along the shore, arcaded piers, swan ships moored and one standing out to sea; the halls of
    the Havens on two terraces above the quay, Círdan's hall at their head, tall towers, pavilions, houses on the
    slopes, a tower on the headland. Laid out on the atlas's own shore (tools/blender/sites/grey-havens.json)."""
    b = B(706)
    rng = b.rng
    K = Elf(wall_col=(0.84, 0.84, 0.83), roof_col=(0.12, 0.16, 0.22), terrace_col=(0.7, 0.71, 0.71))
    gh, sea = site("grey-havens")
    Y = 3.4                                                             # the quays' and moles' paving
    # The quay along the shore (front a few metres out from the map's coast) and the moles.
    qf = chaikin([(-122, 2), (-96, 12), (-30, 14), (36, 15), (58, 22)], 2)
    quay(b, qf[::-1], 34, Y, K, steps=(3, 9))
    qh = chaikin([(54, 20), (72, 36), (100, 66), (132, 98), (160, 124)], 2)
    quay(b, qh[::-1], 9, Y, K, steps=(5,))
    m1 = chaikin([(-124, 4), (-140, 62), (-120, 124), (-72, 170), (-8, 196), (52, 204)], 3)
    quay(b, m1[::-1], 11, Y + 0.6, K, parapet=1.5)
    m2 = chaikin([(158, 124), (134, 152), (102, 178)], 2)
    quay(b, m2, 10, Y + 0.6, K, parapet=1.5)
    for (x, z), h in ((m1[-1], 30), (m2[-1], 24)):                      # lighthouses at the haven's mouth
        bastion(b, x, z, 9, Y + 0.6, K)
        elf_tower(b, x, z, Y + 1.7, 4.2, h, K, spire=15, base=-2)
    mx, mz = m1[len(m1) // 2]
    bastion(b, mx - 4, mz, 8, Y + 0.6, K)
    elf_pavilion(b, mx - 4, mz, Y + 1.7, 5, 6.5, K, plinth=1.0)
    # Arcaded piers into the basin, the water seen through their arches.
    for x, z1 in ((-58, 92), (10, 118)):
        elf_arcade(b, Frame(x, 0, 14, -math.pi / 2), 0, z1 - 14, max(3, int((z1 - 14) / 11)), -4.2, 1.6, K,
                   depth=7.0, f_arch=0.56)
    # The white ships.
    swan_ship(b, 30, 0, 78, 0.0, 70, K, sail=True)                       # the ship that waits (RotK VI-9)
    swan_ship(b, -38, 0, 66, 0.08, 44, K, sail=False)
    swan_ship(b, -82, 0, 74, -0.1, 40, K, sail=False)
    swan_ship(b, 74, 0, 248, 0.12, 52, K, sail=True)                     # one standing out into the Gulf
    # The seafront arcade along the back of the quay.
    elf_arcade(b, Frame(-36, 0, -5, 0), -68, 68, 11, Y, 7.5, K, depth=3.0)
    # The lower terrace (the court of the Havens) and the upper, with a stair up the axis between them.
    lawn = (0.42, 0.6, 0.3)
    AX = -36.0

    # (the kit's terraces face -X; turned a quarter so their edges face the sea: model z = -(terrace x))
    lower = rounded_front(lambda x: 22 + 3 * math.sin(x / 21), -118, 70, 150, p=5, lobes=((-96, 12), (48, 12)))
    upper = rounded_front(lambda x: 148 + 2 * math.sin(x / 17), -104, 86, 262, p=5)
    elf_terrace(b, lower, -118, 70, 150, 9.5, -6.0, K, lawn, gaps=((AX, 6.0),), swap=True, below=Y)
    elf_terrace(b, upper, -104, 86, 262, 18.0, 3.0, K, lawn, gaps=((AX, 6.0),), swap=True, below=9.5)
    # stairs from the quay to the lower terrace, and from it to the upper
    for zf, yt, yb in ((-lower(AX), 9.5, Y), (-upper(AX), 18.0, 9.5)):
        k, y = 0, yt
        while y > yb + 0.2:
            y -= 1.25
            obox(b, Frame(AX, 0, zf + k * 1.9, 0), -5, 5, yb - 4, max(y, yb) + 0.05, 0, 1.9, K.wall,
                 mul(K.terrace_col, 1.06 if k % 2 else 1.0))
            k += 1
    # Halls: Círdan's at the head of the upper terrace, looking down the stair to the haven; others about the courts.
    elf_hall(b, Frame(AX, 18, -205, 0), 30, 48, 19, K, rise=30)
    elf_arcade(b, Frame(AX, 0, -177, 0), -18, 18, 5, 18, 8.5, K, depth=2.4)
    elf_hall(b, Frame(-86, 18, -200, 0), 18, 34, 13, K, rise=17)
    elf_house(b, Frame(22, 18, -196, 0), 18, 28, 13, K, turret=1)
    elf_house(b, Frame(-92, 9.5, -64, 0), 16, 26, 12, K, turret=1)
    elf_house(b, Frame(22, 9.5, -62, 0), 16, 26, 12, K, turret=-1)
    elf_rotunda(b, AX, -90, 9.5, 9.0, 12, K)                           # a round hall on the court's axis
    elf_tower(b, 52, -232, 18, 6.4, 58, K, spire=30)                     # the tall tower over the Havens
    bastion(b, -130, -176, 8, gh(-130, -176) + 1.0, K)
    elf_tower(b, -130, -176, gh(-130, -176) + 2.1, 4.4, 38, K, spire=20, base=-4)
    elf_tower(b, -6, -96, 9.5, 3.4, 26, K, spire=15)
    elf_tower(b, -66, -96, 9.5, 3.4, 26, K, spire=15)
    for xx in (-96, 48):
        elf_pavilion(b, xx, -lower(xx) - 8, 9.5, 6.0, 7.5, K)
    # The headland's tower and a pavilion looking out over the Gulf.
    hx, hz = 214, 172
    bastion(b, hx, hz, 11, gh(hx, hz) + 2.5, K)
    elf_tower(b, hx, hz, gh(hx, hz) + 3.6, 5.2, 40, K, spire=22)
    elf_pavilion(b, 182, 112, gh(182, 112) + 1.5, 5, 6.5, K)
    # Houses of the Havens on the slopes either side, each on a little stone footing.
    houses = [(-170, -96, 0.3), (-200, -150, 0.1), (-150, -228, -0.2), (-214, -214, 0.4), (-244, -110, 0.2),
              (100, -70, -0.3), (138, -120, -0.1), (96, -150, 0.2), (170, -60, -0.5), (150, -200, 0.1), (196, -136, -0.3)]
    for x, z, yaw in houses:
        y = gh(x, z)
        w, d = rng.uniform(11, 14), rng.uniform(16, 22)
        elf_house(b, Frame(x, y + 1.0, z, yaw), w, d, rng.uniform(8.5, 10.5), K, turret=rng.choice((-1, 1, 0)),
                  base=-7)
    # Trees on the slopes behind and about the houses (the green land of Lindon).
    keep = [(AX, -205, 34), (-86, -200, 22), (22, -196, 20), (-92, -64, 18), (22, -62, 18), (AX, -90, 14),
            (52, -232, 10), (-130, -176, 9), (hx, hz, 14), (182, 112, 9)] + [(x, z, 14) for x, z, _ in houses]
    placed = 0
    for _ in range(2000):                                               # the courts' gardens
        if placed >= 34:
            break
        x, z = rng.uniform(-118, 86), rng.uniform(-262, -20)
        lo, up = -lower(x) if -118 < x < 70 else 1e9, -upper(x) if -104 < x < 86 else 1e9
        if z < up - 4 and -100 < x < 82 and z > -256:
            y = 18.0
        elif up + 4 < z < lo - 4 and -112 < x < 64 and z < -30 and z > -144:
            y = 9.5
        else:
            continue
        if abs(x - AX) < 9 or any(math.hypot(x - a, z - c) < r + 4 for a, c, r in keep):
            continue
        elf_tree(b, x, y, z, rng, scale=0.75, kind=rng.choice(["tall", "round"]))
        placed += 1
    placed = 0
    for _ in range(2500):
        if placed >= 90:
            break
        x, z = rng.uniform(-290, 290), rng.uniform(-310, 160)
        if sea(x, z) or gh(x, z) < 0.5 and z > -40:
            continue
        if -122 < x < 90 and z > -270 or seg_dist(x, z, qf) < 40 or seg_dist(x, z, qh) < 16:
            continue                                                    # the terraces and the quays
        if any(math.hypot(x - a, z - c) < r + 5 for a, c, r in keep):
            continue
        elf_tree(b, x, gh(x, z), z, rng, autumn=0.0)
        placed += 1
    return b, (520, 520), 60


def hobbit_hole(b, x, z, yaw, yb, w, door_r, door_col, wins, garden=True, rng=None, face=(0.86, 0.8, 0.68)):
    """A hobbit-hole: a whitewashed face cut into the hillside with a perfectly round door
    (brass knob in the middle) and deep-set round windows; flower beds and a hedge before it.
    wins: list of window offsets (local x) on the face."""
    f = Frame(x, yb, z, yaw)
    h = door_r * 2 + 3.2
    # the face, into the hill: arched over the top, a warm whitewash (a stark white box read as a board on the hill)
    h1 = h * 0.5
    outline = [(-w / 2, -3.0), (w / 2, -3.0)] + [(w / 2 * math.cos(a), h1 + (h - h1) * math.sin(a))
                                                 for a in [math.pi * k / 12 for k in range(13)]]
    FACE = face
    b.face([f(u, v, 0.6) for u, v in outline], PAINT, FACE, d=f(0, 0, 1) - f(0, 0, 0))
    for (u0, v0), (u1, v1) in zip(outline[1:], outline[2:] + outline[:1]):
        b.face([f(u0, v0, 0.6), f(u1, v1, 0.6), f(u1, v1, -6), f(u0, v0, -6)], PAINT, mul(FACE, 0.9),
               d=f(u0 + u1, v0 + v1 - h1 * 2, 0) - f(0, 0, 0))
    ico(b, f(0, h * 0.25, -w * 0.42), w * 0.56, GRASSP, (0.95, 1.0, 0.9), squash=(1, 0.62, 0.78), jitter=0.06)  # turf
    ring = [f(door_r * 1.22 * math.cos(a), 0.4 + door_r + door_r * 1.22 * math.sin(a), 0.7) for a in
            [math.tau * k / 14 for k in range(14)]]
    b.face(ring, TIMBER, (0.72, 0.55, 0.38), d=f(0, 0, 1) - f(0, 0, 0))
    door = [f(door_r * math.cos(a), 0.4 + door_r + door_r * math.sin(a), 0.85) for a in
            [math.tau * k / 14 for k in range(14)]]
    b.face(door, PAINT, door_col, d=f(0, 0, 1) - f(0, 0, 0))
    kr = max(0.35, door_r * 0.12)
    b.face([f(-kr, 0.4 + door_r - kr, 0.95), f(kr, 0.4 + door_r - kr, 0.95), f(kr, 0.4 + door_r + kr, 0.95),
            f(-kr, 0.4 + door_r + kr, 0.95)], PAINT, (1.0, 0.86, 0.3), d=f(0, 0, 1) - f(0, 0, 0))     # brass knob
    wr = door_r * 0.55
    for wx in wins:
        win = [f(wx + wr * 1.2 * math.cos(a), 0.4 + door_r * 1.15 + wr * 1.2 * math.sin(a), 0.7) for a in
               [math.tau * k / 10 for k in range(10)]]
        b.face(win, TIMBER, (0.7, 0.54, 0.38), d=f(0, 0, 1) - f(0, 0, 0))
        win = [f(wx + wr * math.cos(a), 0.4 + door_r * 1.15 + wr * math.sin(a), 0.85) for a in
               [math.tau * k / 10 for k in range(10)]]
        b.face(win, PAINT, (0.98, 0.86, 0.5), d=f(0, 0, 1) - f(0, 0, 0))
    if garden:
        cols = [(0.95, 0.3, 0.32), (1.0, 0.85, 0.3), (0.7, 0.42, 0.85), (1.0, 1.0, 0.95), (1.0, 0.55, 0.25)]
        d = 10 + w * 0.2
        b.face([f(-1.6, 0.35, 0.8), f(1.6, 0.35, 0.8), f(1.6, 0.35, d), f(-1.6, 0.35, d)], PAINT, (0.8, 0.72, 0.56),
               d=(0, 1, 0))                                                                         # the path
        for s in (-1, 1):
            for k in range(2):
                c = rng.choice(cols)
                u0 = s * (2.6 + k * (w / 4))
                u1 = u0 + s * (w / 4 - 1)
                b.face([f(u0, 0.4, 2.5), f(u1, 0.4, 2.5), f(u1, 0.4, d - 2), f(u0, 0.4, d - 2)], PAINT, c, d=(0, 1, 0))
            obox(b, f, s * 2.2, s * (w / 2 + 2), -1, 2.2, d, d + 1.8, PAINT, (0.3, 0.46, 0.22))       # hedge
    return f


def hobbiton():
    """FR I-1, Hobbit ch. 1, Prologue: the Hill with Bag End under its brow, the perfectly round
    green door with a brass knob in the middle and deep-set round windows on the left-hand side
    looking over the garden and the meadows sloping to the Water; the holes of Bagshot Row below;
    the Party Field with the Party Tree (RotK VI-9); the mill by the Water and the bridge; long low
    thatched houses with round windows; gardens, hedges and fields."""
    b = B(707)
    rng = b.rng
    HC = (0, -70)

    def bell(r):
        return 72 * math.exp(-(r / 92) ** 2)

    def wz(x):                                                       # the Water's course
        return 170 + 12 * math.sin(x / 60) + 5 * math.sin(x / 23)

    BE = (0, -14)                                                    # Bag End's door
    be_y = bell(math.hypot(BE[0] - HC[0], BE[1] - HC[1]))

    def hill(x, z):
        # (not one smooth bell: longer east-west, its outline wandering, a knoll on the crown behind Bag End)
        dx, dz = x - HC[0], z - HC[1]
        th = math.atan2(dx, dz)
        r = math.hypot(dx / 1.18, dz) / (1 + 0.1 * math.sin(2 * th + 0.8) + 0.05 * math.sin(3 * th + 2.0))
        y = bell(r) + 9 * math.exp(-(math.hypot(x + 18, z + 92) / 34) ** 2) + 0.9 * fbm(x, z, 30) + 1.6 * fbm(x, z, 70, 2, 6.0)
        if -34 < x < 34 and BE[1] - 2 < z < BE[1] + 30:                 # Bag End's garden, levelled
            t = smooth(34, 25, abs(x)) * smooth(BE[1] + 30, BE[1] + 20, z)
            y = y + (be_y - 1.2 - y) * t
        y -= 4.5 * math.exp(-((z - wz(x)) / 7) ** 2)
        return y - 0.6

    def paint(x, z, y, nrm):
        if abs(z - wz(x)) < 6:
            return PAINT, (0.36, 0.56, 0.68)
        v = 0.95 + 0.12 * fbm(x, z, 25)
        # pasture and hay in patches over the Hill, as the fields round it (one even green read as plastic)
        pk = fbm(x, z, 48, 2, 7.0)
        tint = (1.06, 1.0, 0.72) if pk > 0.28 else (0.84, 0.96, 0.78) if pk < -0.25 else (1.0, 1.02, 0.86)
        return GRASSP, (v * tint[0], v * tint[1], v * tint[2])
    field(b, -230, 230, -225, 225, 44, 44, hill, paint, jitter=0.25)
    # The Water, the bridge, the mill and its wheel.
    ribbon(b, [(x, wz(x)) for x in range(-230, 231, 10)], 13, hill, PAINT, (0.34, 0.56, 0.72), lift=0.3)
    bx = 22
    for k in range(6):
        t0, t1 = k / 6, (k + 1) / 6
        z0, z1 = wz(bx) - 14 + 28 * t0, wz(bx) - 14 + 28 * t1
        beam(b, (bx, hill(bx, wz(bx) - 14) + 1.2 + 2.6 * math.sin(math.pi * t0), z0),
             (bx, hill(bx, wz(bx) - 14) + 1.2 + 2.6 * math.sin(math.pi * t1), z1), 3.0, PAINT, (0.78, 0.74, 0.66))
    mx, mz = -64, wz(-64) - 14
    mf = Frame(mx, hill(mx, mz), mz, 0.08)
    house2(b, mf, 15, 20, 8, 48, TIMBER, THATCH, (0.86, 0.72, 0.56), (0.98, 0.9, 0.76), base=-3)
    wheel = Frame(*mf(0, 0, 13.5), math.pi / 2 + 0.08)
    b.face([wheel(5.5 * math.cos(a), 5 + 5.5 * math.sin(a), 0) for a in [math.tau * k / 12 for k in range(12)]],
           TIMBER, (0.5, 0.38, 0.27), d=(1, 0, 0))
    b.face([wheel(5.5 * math.cos(a), 5 + 5.5 * math.sin(a), 0) for a in [math.tau * k / 12 for k in range(12)]],
           TIMBER, (0.5, 0.38, 0.27), d=(-1, 0, 0))
    # Lanes: from Bag End down the Hill past Bagshot Row to the bridge, and along the Water.
    lane = [(0, BE[1] + 28), (0, 58), (8, 90), (16, 120), (22, 150)]
    ribbon(b, lane, 4.5, hill, PAINT, (0.78, 0.68, 0.5), lift=0.3, step=4)
    ribbon(b, [P(t / 10, 128, *HC) for t in range(-7, 8)], 4, hill, PAINT, (0.78, 0.68, 0.5), lift=0.3, step=4)  # the Row
    ribbon(b, [(x, wz(x) - 20 + 4 * math.sin(x / 40)) for x in range(-220, 221, 10)], 4, hill, PAINT,
           (0.78, 0.68, 0.5), lift=0.3)
    # Bag End: the great round green door and the round windows on its left-hand side.
    hobbit_hole(b, BE[0], BE[1], 0.0, be_y - 1.2, 48, 6.2, (0.16, 0.46, 0.22), (-13.0, -21.0), rng=rng)
    # Bagshot Row and other holes on the Hill's flanks.
    cols = [(0.62, 0.16, 0.12), (0.86, 0.68, 0.16), (0.16, 0.3, 0.6), (0.2, 0.45, 0.24), (0.5, 0.24, 0.5)]
    for th, rr in ((-0.5, 108), (-0.3, 104), (-0.12, 110), (0.12, 106), (0.3, 110), (0.5, 104), (-0.85, 84),
                   (0.85, 86), (-1.2, 76), (1.2, 78), (-1.6, 72), (1.6, 70), (-2.2, 74), (2.2, 72)):
        x, z = P(th, rr, *HC)
        if abs(x) < 40 and z < 22:
            continue
        yb = hill(*P(th, rr + 3, *HC)) - 0.4
        hobbit_hole(b, x, z, th, yb, rng.uniform(19, 23), 3.6, rng.choice(cols),
                    rng.choice([(-8.0,), (8.0,), (-8.0, 8.0)]), rng=rng)
    # Long low thatched houses with round windows and doors along the lane and the Water.
    for x, z, yaw in ((-46, 128, 0.15), (54, 118, -0.2), (-96, 120, 0.35), (90, 142, -0.1), (-130, 150, 0.0),
                      (130, 120, -0.3), (64, 205, 0.1), (-30, 210, -0.05), (-110, 205, 0.2), (150, 198, -0.15),
                      (-170, 110, 0.6), (172, 88, -0.6)):
        y = hill(x, z)
        f = Frame(x, y, z, yaw)
        # (walls taller and the roof lower than a tent's: from afar the steep roofs over low walls read as tents)
        house2(b, f, 15, 26, 6.4, 40, PAINT, THATCH, (0.9, 0.84, 0.72), (1.0, 0.93, 0.8), base=-3)
        for (u0, v0, u1, v1) in ((-9, -16, 26, -16), (26, -16, 26, 16), (26, 16, -9, 16)):      # its garden's hedge
            cx_, cz_ = (u0 + u1) / 2, (v0 + v1) / 2
            L_ = math.hypot(u1 - u0, v1 - v0)
            hf = Frame(*f(cx_, 0, cz_), yaw + math.atan2(u1 - u0, v1 - v0))
            obox(b, hf, -1.2, 1.2, -1, 2.6, -L_ / 2, L_ / 2, PAINT, (0.28, 0.42, 0.2))
        for zc in (-8.0, 8.0):                                                              # round windows
            b.face([f(7.6, 3.2 + 2.0 * math.sin(a), zc + 2.0 * math.cos(a)) for a in [math.tau * k / 8 for k in range(8)]],
                   PAINT, (0.98, 0.86, 0.5), d=f(1, 0, 0) - f(0, 0, 0))
        b.face([f(7.6, 2.3 + 2.3 * math.sin(a), 2.3 * math.cos(a)) for a in [math.tau * k / 10 for k in range(10)]],
               PAINT, rng.choice(cols), d=f(1, 0, 0) - f(0, 0, 0))
        g = Frame(*f(16, 0, 0), yaw)                                                       # a garden plot
        b.face([g(-5, 0.4 + LIFT, -10), g(5, 0.4 + LIFT, -10), g(5, 0.4 + LIFT, 10), g(-5, 0.4 + LIFT, 10)], PAINT,
               rng.choice([(0.95, 0.4, 0.35), (1.0, 0.85, 0.35), (0.75, 0.5, 0.85), (0.55, 0.72, 0.3)]), d=(0, 1, 0))
    # The Party Field and the Party Tree, a broad tree standing alone.
    px, pz = 112, 58
    py = hill(px, pz)
    cyl(b, px, pz, 4.0, py - 2, py + 22, 7, TIMBER, (0.5, 0.4, 0.3), top=False)
    for k in range(7):
        a = math.tau * k / 7
        rr = 0 if k == 0 else 15
        ico(b, (px + rr * math.cos(a), py + 31 + (6 if k == 0 else rng.uniform(-3, 3)), pz + rr * math.sin(a)),
            17 if k == 0 else 13, PAINT, rng.choice([(0.34, 0.54, 0.24), (0.3, 0.5, 0.22), (0.4, 0.58, 0.28)]),
            squash=(1, 0.75, 1), sub=1 if k == 0 else 0)
    for s in (-1, 1):                                                                       # the field's hedges
        obox(b, Frame(px + s * 42, hill(px + s * 42, pz), pz, 0), -1.4, 1.4, -1, 3, -34, 34, PAINT, (0.3, 0.46, 0.22))
        obox(b, Frame(px, hill(px, pz + s * 34), pz + s * 34, 0), -42, 42, -1, 3, -1.4, 1.4, PAINT, (0.3, 0.46, 0.22))
    # Hedgerows across the Hill's back and flanks (the front, with Bag End and Bagshot Row, stays open), and big trees
    # on its crown behind Bag End.
    for th0 in (1.5, 1.95, 2.45, 2.95, 3.45, 3.95, 4.45, 4.8):
        if abs(math.atan2(math.sin(th0), math.cos(th0))) < 1.2:
            continue
        for k in range(12):
            r0 = 58 + k * 8
            x0, z0 = P(th0 + 0.04 * math.sin(k), r0, *HC)
            x1, z1 = P(th0 + 0.04 * math.sin(k + 1), r0 + 8, *HC)
            yy = min(hill(x0, z0), hill(x1, z1))
            obox(b, Frame((x0 + x1) / 2, yy, (z0 + z1) / 2, math.atan2(x1 - x0, z1 - z0)), -1.3, 1.3, -1.5, 3.0,
                 -4.6, 4.6, PAINT, (0.28, 0.42, 0.2))
    tspots = []
    for k in range(200):
        if len(tspots) >= 34:
            break
        a_ = rng.uniform(1.3, 5.0)
        x, z = P(a_, rng.uniform(8, 120), *HC)
        if any(math.hypot(x - tx, z - tz) < 13 for tx, tz in tspots):
            continue
        tspots.append((x, z))
        tree(b, x, hill(x, z), z, rng.uniform(14, 21), rng.uniform(6, 9), rng.choice(GREENS[:4]),
             kind=rng.choice(["round", "round", "tall"]))
    # Fields beyond the Water: a patchwork of crops and pasture, with hedgerows.
    crops = [(0.86, 0.74, 0.36), (0.64, 0.72, 0.3), (0.9, 0.82, 0.48), (0.5, 0.66, 0.3), (0.76, 0.6, 0.36)]
    for i in range(6):
        x0, x1 = -220 + i * 74, -220 + (i + 1) * 74 - 6
        z0, z1 = 194 + (6 if i % 2 else 0), 222
        q = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
        b.face([(x, hill(x, z) + LIFT + 0.35, z) for x, z in q], PAINT, rng.choice(crops), d=(0, 1, 0))
    for zz in (-150, -110):
        for i in range(5):
            x0 = -200 + i * 84
            q = [(x0, zz), (x0 + 70, zz), (x0 + 70, zz + 34), (x0, zz + 34)]
            if abs(x0 + 35) < 110:
                continue
            b.face([(x, hill(x, z) + LIFT + 0.35, z) for x, z in q], PAINT, rng.choice(crops), d=(0, 1, 0))
    # Orchards and hedgerow trees.
    n = 0
    for _ in range(300):
        if n >= 30:
            break
        x, z = rng.uniform(-220, 220), rng.uniform(-215, 215)
        if abs(z - wz(x)) < 12 or math.hypot(x - px, z - pz) < 44 or (abs(x) < 40 and -30 < z < 160):
            continue
        if math.hypot(x - HC[0], z - HC[1]) < 70:
            continue
        tree(b, x, hill(x, z), z, rng.uniform(9, 14), rng.uniform(4, 6), rng.choice(GREENS))
        n += 1
    return b, (460, 450), 60


def bree():
    """FR I-9: about a hundred stone houses of the Big Folk on the hill's western side, a
    deep dike with a thick hedge running in more than half a circle from the hill and back,
    gates where the Road crosses, and the big inn of the Prancing Pony."""
    b = B(708)
    rng = b.rng

    def raw(x, z):
        # A rounded hill rising to the east (-Z), the town on its western side: an oval that falls
        # away well inside the plate on every side, so it never ends square.
        d = math.hypot(x / 215.0, (z + 150) / 185.0)
        y = 60 * (1 - smooth(0.1, 1.05, d)) ** 1.15 + 6 * fbm(x, z, 60, 4, 4.0) * (1 - smooth(0.9, 1.25, d))
        r = math.hypot(x, z - 10)
        y -= 6 * math.exp(-((r - 232) / 6) ** 2) * (z > -80)        # the dike
        if abs(z - 120) < 8:
            y = min(y, 1.0)                                          # the Road
        return y - 1
    hill = faded(raw, -270, 270, -300, 270, 140)    # a long fall: the hill must not end in a wall at the edge

    def paint(x, z, y, nrm):
        if abs(z - 120) < 8:
            return TURF, (0.72, 0.6, 0.45)
        if nrm.y < 0.7:
            return TURF, (0.7, 0.68, 0.55)
        v = 0.9 + 0.12 * fbm(x, z, 40)
        return TURF, (v, v * 1.03, v * 0.9)
    field(b, -270, 270, -300, 270, 32, 32, hill, paint)
    # The hedge on the inner side of the dike, more than half a circle from the hill and back: thick and dark, so it
    # draws the village's bound on the map (a thin low ring read as a pencil line).
    # (hedge and trees in thatch, a "hard" material: the atlas lets every softer one of this piece give way to the
    # map's own Bree-hill, settlements.js GROUND_ALL; the straw's grain tinted green reads as leaves)
    ring_wall(b, 0, 10, 222, -1.95, 1.95, -2, 9, 8, THATCH, (0.2, 0.32, 0.12), seg=12, gaps=[(-1.25, 9), (1.25, 9)])
    for th in (-1.25, 1.25):                                          # gates where the Road passes the hedge
        gx, gz = P(th, 222, 0, 10)
        for s in (-1, 1):
            obox(b, Frame(gx + s * 7, hill(gx, gz), gz, th), -1.6, 1.6, -2, 11, -1.6, 1.6, STONE, (0.75, 0.66, 0.55))
        obox(b, Frame(gx, hill(gx, gz) + 9, gz, th), -8.6, 8.6, 0, 1.6, -1.1, 1.1, STONE, (0.75, 0.66, 0.55))
        obox(b, Frame(gx, hill(gx, gz), gz, th), -5.4, 5.4, -1, 7.5, -0.3, 0.3, THATCH, (0.34, 0.24, 0.16))   # the gate
    # About a hundred stone houses of the Big Folk on the hillside, windows looking west: in rows along lanes that
    # follow the hill's contours, up from the Road, and along the Road itself by the inn.
    def contour(dd, t0, t1, n=14):
        return [(215 * dd * math.sin(t), -150 + 185 * dd * math.cos(t)) for t in
                [t0 + (t1 - t0) * k / (n - 1) for k in range(n)]]
    # (in clusters along the lanes, not unbroken terraces: long even rows read as an amphitheatre or a camp)
    lanes = [contour(0.96, -0.9, 0.9), contour(0.72, -1.05, 1.05), contour(0.48, -1.1, 1.1),
             [(4, 96), (0, 40), (-8, -30), (0, -80)]]
    placed = _street_town(b, rng, lanes, STONE, SLATE, (0.92, 0.88, 0.82), [(0.66, 0.64, 0.66), (0.56, 0.55, 0.58)],
                          size=(9, 13), h=(6, 8.5), pitch=(42, 52), half=4.0, setback=(0.5, 5.0), gap=(2.0, 14.0),
                          R=214, skip=0.45, avoid=((20, 70, 46),), ground=hill, turn=0.16)
    more = _street_town(b, rng, lanes[:3] + [contour(0.84, -1.0, 1.0), contour(0.6, -1.1, 1.1)], STONE, THATCH,
                        (0.88, 0.8, 0.7), [(0.82, 0.72, 0.55), (0.72, 0.62, 0.48), (0.66, 0.58, 0.48)], size=(8, 12),
                        h=(5, 7), pitch=(46, 54), half=3.5, setback=(0.5, 5.0), gap=(2, 8), R=214, skip=0.12,
                        avoid=[(20, 70, 46)] + placed, ground=hill, turn=0.2)
    # below the Road, fewer: cottages in their gardens toward the hedge
    more += _street_town(b, rng, [chaikin([(-170, 150), (-60, 170), (60, 168), (170, 148)], 2)], STONE, THATCH,
                         (0.88, 0.8, 0.7), [(0.82, 0.72, 0.55), (0.72, 0.62, 0.48)], size=(8, 11), h=(4.5, 6),
                         pitch=(46, 54), half=3.0, setback=(1.0, 8.0), gap=(6, 22), R=212, skip=0.3,
                         avoid=[(20, 70, 46)] + placed + more, ground=hill, turn=0.3)
    # The Prancing Pony (FR I-9): a big inn, its front on the Road, two wings running back on land partly cut out of
    # the hill's lower slopes, so that at the rear the second-floor windows were level with the ground; a wide arch
    # into the courtyard between the wings; its sign over the door.
    iy = hill(20, 96)
    PONY_W, PONY_R = (0.94, 0.9, 0.82), (0.5, 0.5, 0.55)
    gable(b, Frame(20, iy, 96, math.pi / 2), 15, 50, 12, 42, STONE, SLATE, PONY_W, PONY_R)              # the front
    for s in (-1, 1):
        gable(b, Frame(20 + s * 19, iy, 70, 0), 13, 40, 11, 44, STONE, SLATE, mul(PONY_W, 0.97), PONY_R)   # the wings
    obox(b, Frame(20, iy, 103.4, 0), -5, 5, -1, 8.5, -0.3, 0.3, SLATE, (0.12, 0.1, 0.09))               # the arch
    for u in (-19, -12, -5, 5, 12, 19):                                                                 # lit windows
        for v in (3.0, 7.0):
            obox(b, Frame(20 + u, iy + v, 103.6, 0), -1.1, 1.1, 0, 1.8, -0.2, 0.2, THATCH, (1.0, 0.8, 0.4))
    obox(b, Frame(20, iy + 10, 106, 0), -2.6, 2.6, 0, 3.2, -0.3, 0.3, SLATE, (1.3, 1.25, 1.1))             # the sign
    obox(b, Frame(20, iy + 9.4, 104.5, 0), -0.3, 0.3, 0, 0.6, -1.6, 1.6, STONE, (0.4, 0.3, 0.22))
    # gardens and trees up on the hill behind the houses, and along the hedge
    for _ in range(90):
        x, z = rng.uniform(-210, 210), rng.uniform(-300, 225)
        r_ = math.hypot(x, z - 10)
        if any(math.hypot(x - px, z - pz) < pr + 5 for px, pz, pr in placed + more) or abs(z - 120) < 16:
            continue
        if r_ < 205 and z > -120 and rng.random() < 0.35:
            continue
        tree(b, x, hill(x, z), z, rng.uniform(11, 17), rng.uniform(4.5, 7), mul(rng.choice(GREENS), 0.9), mat=THATCH,
             trunk_mat=STONE, trunk_col=(0.5, 0.4, 0.3), kind=rng.choice(["round", "round", "tall"]))
    return b, (540, 570), 70


def lake_town():
    """Hobbit ch. 10 and 14: Esgaroth, built out on the lake on huge piles of forest trees in a
    calm bay, joined to the shore by a great wooden bridge with a gate at the town's end; in the
    middle the market-pool, a wide circle of quiet water ringed by tall piles bearing the greater
    houses and by long wooden quays with steps and ladders down to the water; the Master's great
    house; boats. Timber decks over canals, houses crowded together, piles everywhere."""
    b = B(709)
    rng = b.rng
    DY = 6.0                                                         # deck top
    RP = 36.0                                                        # the market-pool
    NS = 7
    CAN = [math.tau * k / NS + 0.22 for k in range(NS)]              # radial canals between the quarters
    WOOD, DARK = (0.78, 0.64, 0.5), (0.42, 0.33, 0.25)

    def r_out(th):
        return 116 + 13 * math.sin(3 * th + 1.0) + 7 * math.sin(5 * th + 0.4)

    def canal_dist(x, z):
        best = 1e9
        for c in CAN:
            ux, uz = math.sin(c), math.cos(c)
            t = x * ux + z * uz
            if t > 0:
                best = min(best, abs(x * uz - z * ux))
        return best

    # The quarters: timber decks on piles, a skirt of planking, piles along every edge.
    for k in range(NS):
        a0, a1 = CAN[k], CAN[(k + 1) % NS] + (math.tau if k == NS - 1 else 0)
        inner = [P(a0 + 4.5 / RP + (a1 - a0 - 9 / RP) * i / 8, RP) for i in range(9)]
        outer = []
        for i in range(13):
            th = a0 + 4.5 / 110 + (a1 - a0 - 9 / 110) * (12 - i) / 12
            outer.append(P(th, r_out(th)))
        poly = inner + outer
        b.face([(x, DY, z) for x, z in poly], TIMBER, mul(WOOD, rng.uniform(0.92, 1.04)), d=(0, 1, 0))
        n = len(poly)
        cx = sum(p[0] for p in poly) / n
        cz = sum(p[1] for p in poly) / n
        for i in range(n):
            p0, p1 = poly[i], poly[(i + 1) % n]
            b.face([(p0[0], DY - 1.4, p0[1]), (p1[0], DY - 1.4, p1[1]), (p1[0], DY, p1[1]), (p0[0], DY, p0[1])], TIMBER,
                   mul(WOOD, 0.8), away=(cx, DY, cz))
            L = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
            for j in range(max(1, int(L / 6.5))):
                t = (j + 0.5) / max(1, int(L / 6.5))
                x, z = p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t
                obox(b, Frame(x, 0, z, 0), -0.8, 0.8, -10, DY - 1.4, -0.8, 0.8, TIMBER, DARK, top=False)
    # Walkways over the canals: at the quay ring and further out.
    for c in CAN:
        for r in (RP + 5, 78):
            x, z = P(c, r)
            obox(b, Frame(x, DY - 0.5, z, c + math.pi / 2), -2.2, 2.2, -0.6, 0.5, -6.5, 6.5, TIMBER, mul(WOOD, 0.95))
            for s in (-1, 1):
                obox(b, Frame(x, DY - 0.5, z, c + math.pi / 2), s * 2.2 - 0.25, s * 2.2 + 0.25, 0.5, 1.6, -6.5, 6.5,
                     TIMBER, DARK, top=False)
    # The quays round the pool: steps and ladders down to the water.
    for k in range(14):
        th = math.tau * (k + 0.5) / 14
        if min(abs(math.atan2(math.sin(th - c), math.cos(th - c))) for c in CAN) * RP < 9:
            continue
        x, z = P(th, RP - 2)
        f = Frame(x, 0, z, th)
        for s in range(3):
            obox(b, f, -2.4, 2.4, LIFT, DY - 1.5 - s * 1.6, -s * 1.6 - 1.6, -s * 1.6, TIMBER, mul(WOOD, 0.9))
    # The greater houses on tall piles round the market-pool.
    big = []
    for k in range(NS):
        th = (CAN[k] + CAN[(k + 1) % NS] + (math.tau if k == NS - 1 else 0)) / 2
        if abs(math.atan2(math.sin(th - math.pi), math.cos(th - math.pi))) < 0.5:
            continue                                                  # the Master's side
        x, z = P(th, RP + 13)
        big.append((x, z))
        f = Frame(x, DY + 4, z, th)
        for u, w in ((-6, -7), (6, -7), (-6, 7), (6, 7)):
            obox(b, f, u - 0.9, u + 0.9, -(DY + 14), 0, w - 0.9, w + 0.9, TIMBER, DARK, top=False)
        obox(b, f, -7.5, 7.5, -0.8, 0, -8.5, 8.5, TIMBER, mul(WOOD, 0.9))
        house2(b, Frame(x, DY + 4, z, th + math.pi / 2), 13, 16, 7.5, 46, TIMBER, SLATE,
               mul(WOOD, rng.uniform(0.9, 1.05)), (0.62, 0.54, 0.46), base=-0.5)
    # The Master's great house on the landward side of the pool, its porch on the quay.
    mx, mz = P(math.pi, RP + 22)
    mf = Frame(mx, DY, mz, 0)
    house2(b, mf, 30, 22, 11, 44, TIMBER, SLATE, (0.84, 0.7, 0.56), (0.56, 0.5, 0.46), base=-1)
    house2(b, Frame(mx, DY + 11, mz - 2, math.pi / 2), 10, 16, 5, 48, TIMBER, SLATE, (0.84, 0.7, 0.56),
           (0.6, 0.53, 0.48), base=0)
    house2(b, Frame(mx, DY, mz + 14, math.pi / 2), 8, 18, 6, 30, TIMBER, SLATE, (0.84, 0.7, 0.56), (0.56, 0.5, 0.46),
           base=-1)
    # Houses crowded on the quarters, ridges along the lanes, thatch and shingles.
    placed = [(mx, mz, 22)] + [(x, z, 13) for x, z in big]
    for ring_r in (55, 68, 81, 94, 107, 120, 132):
        th = rng.uniform(0, 0.3)
        while th < math.tau:
            w, d = rng.uniform(9, 12), rng.uniform(11, 16)
            th += (w + rng.uniform(2.0, 4.0)) / ring_r
            x, z = P(th, ring_r + rng.uniform(-1.5, 1.5))
            if ring_r > r_out(th) - 8 or canal_dist(x, z) < 9.5:
                continue
            if any(math.hypot(x - px, z - pz) < pr + 5.5 for px, pz, pr in placed):
                continue
            placed.append((x, z, 6))
            thatch = rng.random() < 0.55
            house2(b, Frame(x, DY, z, th + (0 if rng.random() < 0.7 else math.pi / 2)), w, d, rng.uniform(5.5, 9.0),
                   rng.uniform(44, 54), TIMBER, THATCH if thatch else SLATE, mul(WOOD, rng.uniform(0.82, 1.06)),
                   mul((0.98, 0.88, 0.7), rng.uniform(0.85, 1.05)) if thatch else
                   mul((0.62, 0.52, 0.44), rng.uniform(0.85, 1.1)), base=-0.5)
    # The great bridge to the shore, the gate at the town's end.
    z0 = -r_out(math.pi) + 2
    for k in range(42):                                                  # out to the shore, as long as v1's
        z = z0 - 4 - k * 8
        obox(b, Frame(0, DY - 0.6, z, 0), -4, 4, -0.8, 0, -4, 4, TIMBER, mul(WOOD, 0.92))
        if k % 2 == 0:
            for s in (-1, 1):
                obox(b, Frame(s * 3.6, 0, z, 0), -0.8, 0.8, -10, DY - 1.4, -0.8, 0.8, TIMBER, DARK, top=False)
    for s in (-1, 1):
        obox(b, Frame(s * 8.5, DY, z0 - 6, 0), -3.5, 3.5, -1, 12, -3.5, 3.5, TIMBER, mul(WOOD, 0.85), top=False)
        house2(b, Frame(s * 8.5, DY + 12, z0 - 6, 0), 7, 7, 0.2, 50, TIMBER, SLATE, WOOD, (0.6, 0.52, 0.46), base=0)
    house2(b, Frame(0, DY + 8, z0 - 6, math.pi / 2), 6, 22, 3, 45, TIMBER, SLATE, WOOD, (0.6, 0.52, 0.46), base=0)
    # Boats on the pool and about the town.
    for x, z, yaw, L in ((10, 6, 0.6, 12), (-14, -8, 2.2, 10), (150, 40, 0.4, 16), (-120, 120, 1.0, 14),
                         (60, 150, -0.3, 15), (-150, -30, 1.8, 13), (40, -150, 2.6, 12)):
        ship(b, x, LIFT - 0.6, z, yaw, L, hull_col=(0.5, 0.38, 0.28), sail_col=(0.86, 0.8, 0.64), mat=PAINT)
    return b, (360, 640), 30


def dol_amroth():
    """RotK V-1, V-9: the castle of the Prince on its promontory over the Bay of Belfalas,
    with a haven and ships below."""
    b = B(710)
    rng = b.rng

    # A promontory into the bay (+Z): tapering seaward, with coves in its cliffs and a rounded tip,
    # its top rising toward the castle near the point (not a box with a flat lid).
    def ground(x, z):
        t = smooth(-200, 320, z)
        width = 150 - 72 * t + 22 * fbm(x * 0.3, z, 70, 3, 4.0) + 14 * math.sin(z / 31.0) + 8 * math.sin(z / 13.0)
        width = max(width, 30.0)
        tip = 300 + 22 * fbm(x, 0, 60, 2, 7.0)
        w_eff = width * math.sqrt(max(0.0, 1 - (max(0.0, z - (tip - width)) / width) ** 2))
        fall = 42 + 170 * smooth(80, -160, z)     # sheer over the sea; landward its sides fall gently into the land
        land = smooth(w_eff + 8, w_eff + 8 - fall, abs(x)) if w_eff > 0 else 0.0
        top = 46 + 24 * smooth(-120, 170, z) * (1 - smooth(240, 300, z)) + 8 * fbm(x, z, 50, 3, 5.0)
        gully = 7 * (1 - abs(fbm(x, z, 22, 2, 9.0))) * (1 - land) * smooth(0.0, 0.4, land + 0.2)
        y = top * land - gully
        y *= smooth(-260, -20, z) ** 0.8          # (rising gently from the land behind: a short step read as a block)
        return y - 10 * (1 - land) - 2

    def paint(x, z, y, nrm):
        if nrm.y < 0.7:
            return ROCK, mul((0.7, 0.67, 0.62), (0.66 + 0.34 * nrm.y) * (0.9 + 0.2 * fbm(x, z, 30, 2, 3.0)))
        return PAINT, mul((0.5, 0.62, 0.36), 0.88 + 0.14 * fbm(x, z, 40))
    field(b, -260, 260, -260, 360, 64, 72, ground, paint, keep=lambda x, z: ground(x, z) > -9.5)
    w = (0.94, 0.94, 0.92)
    cz = 160
    wall = [(-58, cz - 70), (58, cz - 70), (78, cz + 10), (40, cz + 90), (-40, cz + 90), (-78, cz + 10)]
    path_wall(b, wall, lambda x, z: ground(x, z), 14, 5, WHITE, w, closed=True, merlon=7)
    for x, z in wall:
        tower(b, x, z, 9, ground(x, z), 26, WHITE, SLATE, w, (0.6, 0.66, 0.76), n=10, roof_h=18)
    SL = (0.6, 0.66, 0.76)
    GLOW = (0.98, 0.86, 0.5)
    SWAN = (0.2, 0.32, 0.62)                                   # the Prince's banner: blue, a white swan-ship on it

    def banner(x, y, z, h=10, yaw=0.0):
        beam(b, (x, y, z), (x, y + h, z), 0.35, PAINT, (0.85, 0.85, 0.82))
        f_ = Frame(x, y + h - 0.6, z, yaw)
        b.face([f_(0, 0, 0), f_(7.5, -0.8, 0), f_(7.0, -4.2, 0), f_(0, -4.6, 0)], PAINT, SWAN, away=f_(3.5, -2.3, -1))
        b.face([f_(0, 0, 0), f_(7.5, -0.8, 0), f_(7.0, -4.2, 0), f_(0, -4.6, 0)], PAINT, SWAN, away=f_(3.5, -2.3, 1))
        b.face([f_(2.2, -1.6, 0.06), f_(5.2, -1.9, 0.06), f_(4.4, -3.2, 0.06), f_(2.6, -3.1, 0.06)], PAINT,
               (0.95, 0.95, 0.95), d=f_.Z)
        b.face([f_(2.2, -1.6, -0.06), f_(5.2, -1.9, -0.06), f_(4.4, -3.2, -0.06), f_(2.6, -3.1, -0.06)], PAINT,
               (0.95, 0.95, 0.95), d=tuple(-c for c in f_.Z))
    # the keep: a great square hall-keep, stepped, turrets at its corners, crenellated, lit windows; the Prince's
    # tall tower rising from its seaward side
    ky = ground(0, cz)
    kf = Frame(0, ky, cz, 0)
    obox(b, kf, -24, 24, -8, 10, -20, 20, WHITE, mul(w, 0.92), top=True)                  # its terrace
    obox(b, kf, -18, 18, 10, 40, -15, 15, WHITE, w, top=False)
    for s in (-1, 1):
        for u in (-12, -4, 4, 12):                                                           # two rows of windows
            for v in (20, 31):
                obox(b, kf, u - 1.2, u + 1.2, v, v + 4.2, s * 15 - 0.2, s * 15 + 0.2, PAINT, GLOW)
    for i in range(10):                                                                     # merlons round the top
        for (u, s_) in ((-18 + 4 * i, -15), (-18 + 4 * i, 15)):
            if u < 17:
                obox(b, kf, u, u + 2.2, 40, 42.6, s_ - 1, s_ + 1, WHITE, w)
    for i in range(8):
        for s_ in (-18, 18):
            v = -15 + 4 * i
            if v < 14:
                obox(b, kf, s_ - 1, s_ + 1, 40, 42.6, v, v + 2.2, WHITE, w)
    hip(b, Frame(0, ky + 36, cz, 0), 28, 22, 8, 36, SLATE, SL)                              # a low roof within
    for su in (-1, 1):
        for sv in (-1, 1):
            tower(b, su * 18, cz + sv * 15, 4.6, ky + 8, 42, WHITE, SLATE, w, SL, n=10, roof_h=12)
    tx, tz = 0, cz + 22
    tower(b, tx, tz, 8.5, ky - 2, 78, WHITE, None, w, n=12, crenel=True)                      # the Prince's tower
    cyl(b, tx, tz, 5.6, ky + 76, ky + 86, 10, WHITE, mul(w, 1.02))
    for k in range(5):
        a = math.tau * k / 5 + 0.3
        rr = 5.7
        b.face([(tx + rr * math.sin(a - 0.22), ky + 78, tz + rr * math.cos(a - 0.22)),
                (tx + rr * math.sin(a + 0.22), ky + 78, tz + rr * math.cos(a + 0.22)),
                (tx + rr * math.sin(a + 0.22), ky + 83.5, tz + rr * math.cos(a + 0.22)),
                (tx + rr * math.sin(a - 0.22), ky + 83.5, tz + rr * math.cos(a - 0.22))], PAINT, GLOW, away=(tx, ky + 80, tz))
    cone(b, tx, tz, 7.4, ky + 86, ky + 104, 12, SLATE, SL)
    banner(tx, ky + 104, tz, 12, 0.4)
    banner(-18, ky + 60, cz - 15, 9, -0.3)
    banner(18, ky + 60, cz + 15, 9, 0.6)
    # the gatehouse in the landward wall, and the town climbing the road below it
    gz = cz - 70
    for s in (-1, 1):
        tower(b, s * 12, gz, 8, ground(s * 12, gz) - 2, 32, WHITE, SLATE, w, SL, n=10, roof_h=13)
    obox(b, Frame(0, ground(0, gz), gz, 0), -8, 8, -2, 22, -5, 5, WHITE, mul(w, 0.96))
    b.face([(-4.5, ground(0, gz) + 0.5, gz - 5.1), (4.5, ground(0, gz) + 0.5, gz - 5.1), (4.5, ground(0, gz) + 9, gz - 5.1),
            (0, ground(0, gz) + 12.5, gz - 5.1), (-4.5, ground(0, gz) + 9, gz - 5.1)], PAINT, (0.1, 0.09, 0.08), d=(0, 0, -1))
    road = [(0, gz - 6), (8, gz - 30), (-6, gz - 60), (10, gz - 95), (-4, gz - 130), (6, gz - 170), (0, gz - 210)]
    ribbon(b, road, 7, ground, PAINT, (0.56, 0.52, 0.44), step=5)
    ROOFS = [SL, (0.56, 0.6, 0.68), (0.66, 0.42, 0.32), (0.62, 0.64, 0.66)]
    for (ax, az), (bx, bz) in zip(road[:-1], road[1:]):
        for k in range(3):
            u = (k + 0.5) / 3
            px, pz = ax + (bx - ax) * u, az + (bz - az) * u
            for s in (-1, 1):
                if rng.random() < 0.25:
                    continue
                hx, hz = px + s * rng.uniform(12, 15), pz + rng.uniform(-3, 3)
                if ground(hx, hz) < 20:
                    continue
                gable(b, Frame(hx, ground(hx, hz), hz, rng.uniform(-0.15, 0.15)), 9, 12, 7 + rng.uniform(0, 3), 40,
                      WHITE, SLATE, mul(w, rng.uniform(0.92, 1.0)), rng.choice(ROOFS))
    for _ in range(12):                                                                     # houses within the walls
        x, z = rng.uniform(-50, 50), rng.uniform(cz - 58, cz + 80)
        if abs(x) < 30 and abs(z - cz) < 30 or abs(x) < 10:
            continue
        gable(b, Frame(x, ground(x, z), z, rng.choice([0, math.pi / 2])), 10, 14, 9, 40, WHITE, SLATE, w,
              rng.choice(ROOFS))
    # The haven on the western side: quay, mole and ships.
    # (at the tip, past the castle: on the map the sea lies only beyond it - the haven drawn on the flank stood on land)
    obox(b, Frame(-96, -10, 262, 0.35), -7, 7, 0, 12, -40, 40, WHITE, mul(w, 0.92))
    obox(b, Frame(-150, -10, 318, 1.2), -7, 7, 0, 12, -46, 46, WHITE, mul(w, 0.92))
    for x, z, yaw in ((-128, 258, 0.35), (-150, 286, 0.5), (-110, 300, 0.9)):
        ship(b, x, 0, z, yaw, 32, swan=True)
    for _ in range(30):
        x, z = rng.uniform(-110, 110), rng.uniform(-250, 40)
        if ground(x, z) > 30:
            tree(b, x, ground(x, z), z, rng.uniform(10, 15), rng.uniform(4, 6), rng.choice(GREENS + CONIFER),
                 kind=rng.choice(["round", "cone"]))
    return b, (520, 620), 120


def pelargir():
    """RotK V-9: the great walled haven of Gondor on the Anduin, its quays and ships."""
    b = B(711)
    rng = b.rng

    # The city stands at the land's own level: its ground gives way to the map's (settlements.js GROUND_ALL), only
    # the bank down to the quays kept. (Raised 6 m, its green plate stood out as a square round the walls.)
    def ground(x, z):
        return (0.6 + 0.6 * fbm(x, z, 70)) * smooth(80, 30, z) - 8 * smooth(40, 90, z) - 1

    def paint(x, z, y, nrm):
        return PAINT, mul((0.4, 0.46, 0.2), 0.88 + 0.12 * fbm(x, z, 40))
    field(b, -280, 280, -280, 60, 28, 18, ground, paint)
    w = (0.92, 0.91, 0.88)
    poly = [P(math.tau * k / 8 + math.pi / 8, 210, 0, -90) for k in range(8)]
    path_wall(b, poly, lambda x, z: ground(x, z), 14, 6, WHITE, w, closed=True, merlon=8)
    for x, z in poly:
        tower(b, x, z, 9, ground(x, z), 24, WHITE, SLATE, w, (0.8, 0.76, 0.72), n=10, roof_h=14)
    tower(b, 0, -110, 12, ground(0, -110), 46, WHITE, SLATE, w, (0.8, 0.76, 0.72), n=12, roof_h=22)
    # Streets: the main way from the landward gate down to the quays, two cross streets; houses along them in
    # rows, not heaped at random (overlapping, they read as one white mass from afar). Roofs of red tile and of slate.
    def street_d(x, z):
        return min(abs(x - 6 * math.sin(z / 60)), abs(z + 160) + 0.0 * x, abs(z + 30))
    ROOFS = [(0.66, 0.36, 0.26), (0.62, 0.32, 0.22), (0.72, 0.44, 0.3), (0.56, 0.58, 0.62), (0.8, 0.76, 0.7)]
    spots = []
    for _ in range(1400):
        x, z = rng.uniform(-185, 185), rng.uniform(-285, 70)
        if math.hypot(x, z + 90) > 186 or math.hypot(x, z + 110) < 28 or street_d(x, z) < 9:
            continue
        if any(abs(x - px) < 12.5 and abs(z - pz) < 12.5 for px, pz in spots):
            continue
        spots.append((x, z))
        big = rng.random() < 0.06
        gable(b, Frame(x, ground(x, z), z, rng.choice([0, math.pi / 2]) + rng.uniform(-0.06, 0.06)),
              rng.uniform(11, 13) * (1.5 if big else 1), rng.uniform(12, 15) * (1.4 if big else 1),
              rng.uniform(7, 12) * (1.3 if big else 1), 34, WHITE, SLATE,
              mul(w, rng.uniform(0.84, 1.0)), mul(rng.choice(ROOFS), rng.uniform(0.9, 1.08)))
    # the streets paved in grey stone
    for z0 in (-160, -30):
        xs_ = [xx for xx in range(-190, 191, 10) if math.hypot(xx, z0 + 90) < 186]
        for x0, x1 in zip(xs_[:-1], xs_[1:]):
            obox(b, Frame((x0 + x1) / 2, ground((x0 + x1) / 2, z0) + 0.2, z0, 0), -5.4, 5.4, -1, 0.5, -7, 7, WHITE,
                 (0.7, 0.68, 0.64))
    for z0 in range(-272, 66, 10):
        x0 = 6 * math.sin(z0 / 60)
        obox(b, Frame(x0, ground(x0, z0) + 0.2, z0 + 5, 0), -7, 7, -1, 0.5, -5.4, 5.4, WHITE, (0.7, 0.68, 0.64))
    for _ in range(26):                                           # trees in the yards and gardens
        x, z = rng.uniform(-175, 175), rng.uniform(-270, 50)
        if math.hypot(x, z + 90) > 170 or street_d(x, z) < 8 or any(math.hypot(x - px, z - pz) < 9 for px, pz in spots):
            continue
        tree(b, x, ground(x, z), z, rng.uniform(10, 15), rng.uniform(3.5, 5), rng.choice(GREENS),
             kind=rng.choice(["round", "tall"]))
    obox(b, Frame(0, -10, 72, 0), -250, 250, 0, 12, -10, 10, TIMBER, (0.7, 0.6, 0.5))           # the quay
    for x in (-160, -40, 80, 190):
        obox(b, Frame(x, -10, 110, 0), -6, 6, 0, 11.5, -30, 30, TIMBER, (0.7, 0.6, 0.5))
        ship(b, x + 18, 0, 118, 0.0, 34, dark=rng.random() < 0.5, mat=TIMBER)   # (hard: the soft ground gives way)
    return b, (560, 400), 70


def elvenking_halls():
    """Hobbit ch. 8-9: the Elvenking's halls, a great cave in a hill at the forest's eastern edge, its
    gates of stone at the hill's foot; the Forest River runs out of the wood past the gates, and a
    bridge crosses it to them. Beeches crown the hill. The gate faces +Z, across the river."""
    b = B(712)
    rng = b.rng
    WL, RZ = 3.0, 78.0                                   # the river: water level, centre line

    def raw(x, z):
        r = math.hypot(x / 1.15, z + 70)
        y = 104 * (1 - smooth(30, 235, r)) ** 1.1 + 5 * fbm(x, z, 40, 3, 1.0)
        # crags and shoulders: grey rock breaking through the beechwood on the hill's flanks
        y += 18 * max(0.0, fbm(x, z, 48, 3, 4.0)) * smooth(30, 110, r) * (1 - smooth(150, 225, r))
        face = 66 * smooth(30, 18, z) * smooth(70, 36, abs(x))       # a sheer rock face, the gates at its foot
        bank = 7 + 2 * fbm(x, z, 30, 2, 2.0)
        y = max(y, face, bank)
        d = abs(z - RZ - 6 * math.sin(x / 70))
        return y + (WL - 5 - y) * (1 - smooth(16, 26, d))             # the river channel
    ground = faded(raw, -240, 240, -260, 200, 60)

    def paint(x, z, y, nrm):
        v = 0.9 + 0.12 * fbm(x, z, 30, 3, 3.0)
        if y < WL + 1.5:
            return PAINT, mul((0.62, 0.6, 0.5), v)                    # stony river bed and shore
        if nrm.y < 0.7:
            return ROCK, mul((0.5, 0.48, 0.43), 0.7 + 0.3 * nrm.y)
        return TURF, mul((0.3, 0.38, 0.24), v)                     # (mossy, in the beeches' shade)
    field(b, -240, 240, -260, 200, 48, 46, ground, paint)
    # the Forest River, running past the gates
    pts = [(x, RZ + 6 * math.sin(x / 70)) for x in range(-240, 241, 20)]
    b.face([(x, WL, z - 19) for x, z in pts] + [(x, WL, z + 19) for x, z in pts[::-1]], PAINT, (0.28, 0.48, 0.52), d=(0, 1, 0))
    # the gates: a great arched portal cut in the rock face, its jambs stepped back in three orders under a carved
    # lintel, the two stone doors standing open on darkness (Hobbit ch. 8: "great doors of stone")
    gy = ground(0, 34)
    obox(b, Frame(0, gy - 4, 16, 0), -34, 34, 0, 54, -16, 6, ROCK, (0.6, 0.58, 0.53))
    for k, (hw, ht, dz) in enumerate(((22, 44, 22.6), (18.5, 40, 23.6), (15.5, 36, 24.6))):
        for s_ in (-1, 1):
            obox(b, Frame(s_ * (hw - 1.6), gy - 2, dz - 0.6, 0), -1.6, 1.6, 0, ht - 8, -0.6, 0.6, ROCK,
                 mul((0.86, 0.84, 0.8), 1 - 0.06 * k))
        arc = [(hw * math.cos(math.pi * q / 12), ht - 8 + (hw * 0.55) * math.sin(math.pi * q / 12)) for q in range(13)]
        for (x0, y0), (x1, y1) in zip(arc[:-1], arc[1:]):
            b.face([(x0, gy + y0, dz), (x1, gy + y1, dz), (x1 * 0.86, gy + y1 * 0.97, dz), (x0 * 0.86, gy + y0 * 0.97, dz)],
                   ROCK, mul((0.88, 0.86, 0.82), 1 - 0.06 * k), d=(0, 0, 1))
    arch = [(13 * math.cos(math.pi - math.pi * k / 14), 26 + 9 * math.sin(math.pi - math.pi * k / 14)) for k in range(15)]
    b.face([(-13, gy, 25.4)] + [(x, gy + y, 25.4) for x, y in arch] + [(13, gy, 25.4)], PAINT, (0.04, 0.035, 0.03), d=(0, 0, 1))
    obox(b, Frame(0, gy + 40, 22, 0), -26, 26, 0, 4, -1, 3, ROCK, (0.9, 0.88, 0.84))                         # the lintel
    for s_ in (-1, 1):
        obox(b, Frame(s_ * 17, gy - 2, 27, s_ * 0.55), -6, 6, 0, 30, -0.9, 0.9, ROCK, (0.66, 0.64, 0.6))      # the doors
        obox(b, Frame(s_ * 27, gy - 2, 25, 0), -2.6, 2.6, 0, 42, -2.2, 2.2, ROCK, (0.92, 0.9, 0.86))           # pillars
        tree(b, s_ * 44, ground(s_ * 44, 36), 36, 26, 9, (0.34, 0.5, 0.2), kind="round")                   # gate beeches
    # steps down from the gates to the bridge, and the bridge over the river
    for k in range(5):
        obox(b, Frame(0, gy - 1 - k * 1.2, 26 + k * 4, 0), -14, 14, -1, 0.6, 0, 4, ROCK, (0.8, 0.78, 0.74))
    by = WL + 5
    for k in range(13):
        z = 46 + k * 5
        arch_y = by + 3 * math.sin(math.pi * k / 12)
        obox(b, Frame(0, arch_y, z, 0), -6, 6, -1.6, 0.8, 0, 5.2, ROCK, (0.84, 0.82, 0.78))
    # beeches on the hill and along the river, golden-green
    # (all clearly green, so leaf() deepens them to the map's greens: paler ones read near-white)
    BEECH = [(0.3, 0.46, 0.16), (0.26, 0.42, 0.15), (0.22, 0.38, 0.14), (0.34, 0.5, 0.18)]
    placed, spots = 0, []
    for _ in range(1400):
        if placed >= 150:
            break
        x, z = rng.uniform(-235, 235), rng.uniform(-255, 195)
        if abs(x) < 40 and -10 < z < 120:
            continue
        if abs(z - RZ - 6 * math.sin(x / 70)) < 28:
            continue
        if abs(x) < 60 and -10 < z < 40:
            continue                                                      # keep the rock face over the gates clear
        g_ = ground(x, z)
        if g_ < WL + 3:
            continue
        if any(math.hypot(x - px, z - pz) < 22 for px, pz in spots):
            continue
        spots.append((x, z))
        tree(b, x, g_, z, rng.uniform(28, 38), rng.uniform(11, 15), rng.choice(BEECH),
             kind=rng.choice(["round", "round", "round", "tall"]))
        placed += 1
    return b, (480, 460), 110


def beorns_hall():
    """Hobbit ch. 7: a belt of tall oaks and a great thorn hedge round a wide garden; a long
    low wooden house with outbuildings, thatched barns, sheds, and many straw bee-hives."""
    b = B(713)
    rng = b.rng

    def ground(x, z):
        return 1.2 * fbm(x, z, 40) - 0.6

    def paint(x, z, y, nrm):
        if math.hypot(x - 40, z + 30) < 50:
            return PAINT, (0.82, 0.7, 0.4) if fbm(x, z, 6) > 0 else (0.75, 0.5, 0.58)    # flowers
        v = 0.92 + 0.1 * fbm(x, z, 30)
        return TURF, (v, v * 1.04, v * 0.9)
    radial(b, 0, 0, 150, 8, 40, ground, paint)
    # (drawn larger than life inside its hedge, so the hall reads on the map)
    ring_wall(b, 0, 0, 120, -math.pi, math.pi, -1, 9, 7, TURF, (0.42, 0.55, 0.3), seg=12, gaps=[(0.0, 8)])
    for k in range(26):
        th = math.tau * k / 26
        x, z = P(th, 136)
        tree(b, x, ground(x, z), z, rng.uniform(24, 32), rng.uniform(9, 12), rng.choice(GREENS[:3]))
    f = Frame(-24, 0, -4, 0)
    gable(b, f, 28, 80, 9, 48, TIMBER, THATCH, (0.75, 0.6, 0.45), (0.92, 0.85, 0.7))           # the long low hall
    gable(b, Frame(-24, 0, 42, 0), 16, 10, 7, 45, TIMBER, THATCH, (0.75, 0.6, 0.45), (0.92, 0.85, 0.7))
    for x, z, yaw, wd, dp in ((36, 46, 0.3, 16, 28), (56, -66, -0.2, 14, 22), (-78, -56, 1.4, 13, 24), (-70, 58, 1.6, 13, 20)):
        gable(b, Frame(x, 0, z, yaw), wd, dp, 6, 48, TIMBER, THATCH, (0.72, 0.58, 0.44), (0.9, 0.82, 0.66))
    for k in range(30):                                                # straw bee-hives
        x, z = 56 + (k % 6) * 8, -20 + (k // 6) * 8
        ico(b, (x, 1.6, z), 2.6, THATCH, (0.95, 0.85, 0.62), squash=(1, 1.15, 1), jitter=0.04)
    return b, (300, 300), 30


# ============================================================ culture kits
def _ground_disc(b, R, tint=(0.92, 0.98, 0.85), mat=TURF, bumps=1.0):
    def fn(x, z):
        return bumps * fbm(x, z, 40) - 0.5

    def paint(x, z, y, nrm):
        v = 0.9 + 0.12 * fbm(x, z, 30)
        return mat, mul(tint, v)
    radial(b, 0, 0, R, 6, 32, fn, paint)
    return fn


def _fields(b, R0, R1, n, mat, rng, cols):
    for _ in range(n):
        a = rng.uniform(0, math.tau)
        r = rng.uniform(R0, R1)
        x, z = P(a, r)
        f = Frame(x, 0.25, z, a)
        w, d = rng.uniform(20, 40), rng.uniform(30, 60)
        b.face([f(-w / 2, 0, -d / 2), f(w / 2, 0, -d / 2), f(w / 2, 0, d / 2), f(-w / 2, 0, d / 2)], mat, rng.choice(cols),
               d=(0, 1, 0))


def _town(b, rng, R, n, wall_mat, roof_mat, wall_col, roof_col, size=(9, 14), h=(5, 9), pitch=(38, 48),
          avoid=((0, 0, 24),), yaw_mode="grid"):
    placed = []
    for _ in range(n * 12):
        if len(placed) >= n:
            break
        x, z = rng.uniform(-R, R), rng.uniform(-R, R)
        if math.hypot(x, z) > R or any(math.hypot(x - ax, z - az) < ar for ax, az, ar in avoid):
            continue
        if any(abs(x - px) < size[1] + 2 and abs(z - pz) < size[1] + 2 for px, pz in placed):
            continue
        placed.append((x, z))
        yaw = (round(rng.uniform(-1, 1)) * math.pi / 2 if yaw_mode == "grid" else math.atan2(x, z)) + rng.uniform(-0.08, 0.08)
        gable(b, Frame(x, 0, z, yaw), rng.uniform(size[0], size[0] + 3),
              rng.uniform(size[1] - 3, size[1] + 3), rng.uniform(*h), rng.uniform(*pitch), wall_mat, roof_mat,
              mul(wall_col, rng.uniform(0.88, 1.03)), mul(roof_col, rng.uniform(0.9, 1.05)))
    return placed


def _street_town(b, rng, streets, wall_mat, roof_mat, wall_col, roof_cols, size=(9, 14), h=(5, 9), pitch=(38, 48),
                 half=5.0, setback=(1.5, 4.0), gap=(1.5, 5.0), avoid=(), R=None, skip=0.12, pave=None, ground=None,
                 turn=0.04):
    """Houses in rows along streets, facing them, their ridges along the way (a town of streets and lanes, not a
    scatter of boxes). streets: polylines [(x, z)], or (polyline, sides) to build on one side only (-1: the left of
    the way, looking along it); roof_cols: a list, one picked per house; pave: a colour to lay the streets in (PAINT).
    Returns the houses' centres and radii."""
    gy = ground or (lambda x, z: 0.0)
    placed = []
    for poly in streets:
        sides = (-1, 1)
        if isinstance(poly, tuple):
            poly, sides = poly
        if pave is not None:
            ribbon(b, poly, half * 2, lambda x, z: gy(x, z), PAINT, pave, lift=0.9, step=6)
        for (ax, az), (cx_, cz_) in zip(poly[:-1], poly[1:]):
            L = math.hypot(cx_ - ax, cz_ - az)
            if L < 1e-6:
                continue
            tx, tz = (cx_ - ax) / L, (cz_ - az) / L
            nx_, nz_ = tz, -tx
            for side in sides:
                s_ = rng.uniform(0, 4)
                while s_ < L - 4:
                    front = rng.uniform(size[1] - 3, size[1] + 3)          # frontage, along the street
                    depth = rng.uniform(size[0], size[0] + 3)             # back from the street
                    s_c = s_ + front / 2
                    off = half + rng.uniform(*setback) + depth / 2
                    x, z = ax + tx * s_c + nx_ * side * off, az + tz * s_c + nz_ * side * off
                    s_ += front + rng.uniform(*gap)
                    r = math.hypot(front, depth) / 2
                    if rng.random() < skip or (R is not None and math.hypot(x, z) > R - r):
                        continue
                    if any(math.hypot(x - qx, z - qz) < qr + r for qx, qz, qr in avoid):
                        continue
                    if any(math.hypot(x - px, z - pz) < (pr + r) * 0.82 for px, pz, pr in placed):
                        continue
                    placed.append((x, z, r))
                    yaw = math.atan2(tx, tz) + rng.uniform(-turn, turn)
                    gable(b, Frame(x, gy(x, z), z, yaw), depth, front, rng.uniform(*h), rng.uniform(*pitch), wall_mat,
                          roof_mat, mul(wall_col, rng.uniform(0.88, 1.03)), mul(rng.choice(roof_cols), rng.uniform(0.9, 1.06)))
    return placed


def town_gondor():
    b = B(801)
    rng = b.rng
    _ground_disc(b, 190, (0.85, 0.95, 0.8), mat=PAINT)
    w, rc = (0.94, 0.93, 0.9), (0.62, 0.66, 0.76)
    ring_wall(b, 0, 0, 150, -math.pi, math.pi, -6, 14, 6, WHITE, w, seg=16, gaps=[(0.0, 9)], merlon=8)
    for k in range(6):
        x, z = P(math.tau * k / 6 + 0.26, 150)
        tower(b, x, z, 8, -4, 24, WHITE, SLATE, w, rc, roof_h=15)
    for s in (-1, 1):
        tower(b, s * 13, 150, 6.5, -4, 22, WHITE, SLATE, w, rc, roof_h=12)
    obox(b, Frame(0, 0, 0, 0), -14, 14, -4, 30, -14, 14, WHITE, w, top=False)
    hip(b, Frame(0, 0, 0, 0), 28, 28, 30, 40, SLATE, rc)
    # streets: the way from the gate up to the hall, a cross street, a lane round inside the wall
    ring_ = [P(math.tau * k / 24, 100) for k in range(25)]
    ROOFS = [rc, mul(rc, 0.8), (0.66, 0.38, 0.28), (0.6, 0.34, 0.24)]
    placed = _street_town(b, rng, [[(0, 146), (0, 20)], [(-132, 8), (-20, 0)], [(20, 0), (132, -8)], ring_],
                          WHITE, SLATE, w, ROOFS, size=(9, 13), h=(6, 10), half=4.5, avoid=((0, 0, 24),), R=138,
                          pave=(0.72, 0.7, 0.64))
    for _ in range(18):                                                     # gardens behind the houses
        x, z = P(rng.uniform(0, math.tau), rng.uniform(40, 130))
        if all(math.hypot(x - px, z - pz) > pr + 4 for px, pz, pr in placed) and abs(x) > 8:
            tree(b, x, 0, z, rng.uniform(9, 13), rng.uniform(3.5, 5), rng.choice(GREENS), kind=rng.choice(["round", "tall"]))
    return b, (380, 380), 50


def village_gondor():
    b = B(802)
    rng = b.rng
    _ground_disc(b, 130, (0.9, 0.98, 0.8), mat=PAINT)
    _fields(b, 70, 120, 10, PAINT, rng, [(0.78, 0.74, 0.42), (0.58, 0.66, 0.34), (0.72, 0.6, 0.42)])
    w, rc = (0.93, 0.92, 0.88), (0.62, 0.66, 0.76)
    ROOFS = [rc, mul(rc, 0.82), (0.66, 0.38, 0.28)]
    _street_town(b, rng, [[(-95, 40), (-30, 14), (30, 10), (95, -30)], [(10, 10), (-6, -60)]], WHITE, SLATE, w, ROOFS,
                 size=(8, 11), h=(4, 7), half=3.5, avoid=((10, -30, 10),), R=100, pave=(0.62, 0.55, 0.42))
    tower(b, 10, -30, 6, 0, 18, WHITE, SLATE, w, rc, roof_h=10)
    for _ in range(14):
        x, z = P(rng.uniform(0, math.tau), rng.uniform(72, 120))
        tree(b, x, 0, z, rng.uniform(9, 14), rng.uniform(4, 6), rng.choice(GREENS))
    return b, (260, 260), 30


def fort_gondor():
    b = B(803)
    rng = b.rng
    _ground_disc(b, 110, (0.85, 0.92, 0.78), mat=PAINT)
    w, rc = (0.92, 0.91, 0.88), (0.6, 0.64, 0.74)
    sq = [(-55, -55), (55, -55), (55, 55), (-55, 55)]
    path_wall(b, sq, lambda x, z: 0.0, 14, 6, WHITE, w, closed=True, merlon=7)
    for x, z in sq:
        tower(b, x, z, 10, -4, 22, WHITE, None, w, crenel=True, n=12)
    gf = Frame(0, 0, 57, 0)
    obox(b, gf, -12, 12, -4, 20, -6, 6, WHITE, w)
    obox(b, gf, -5, 5, -1, 11, 5.9, 6.2, PAINT, (0.08, 0.07, 0.06), top=False)
    obox(b, Frame(0, 0, -10, 0), -16, 16, -4, 34, -16, 16, WHITE, w, top=False)
    hip(b, Frame(0, 0, -10, 0), 32, 32, 34, 40, SLATE, rc)
    for x, z in ((-30, 25), (30, 25)):
        gable(b, Frame(x, 0, z, 0), 12, 26, 6, 38, WHITE, SLATE, w, rc)
    return b, (220, 220), 55


def town_rohan():
    b = B(804)
    rng = b.rng

    def hill(x, z):
        return 14 * (1 - smooth(0, 150, math.hypot(x, z))) + fbm(x, z, 40) - 0.5
    radial(b, 0, 0, 175, 8, 36, hill, lambda x, z, y, n: (TURF, mul((0.95, 1.0, 0.85), 0.9 + 0.1 * fbm(x, z, 30))))
    ring_wall(b, 0, 0, 150, -math.pi, math.pi, -2, 7, 1.8, TIMBER, (0.82, 0.68, 0.54), seg=10, gaps=[(0.0, 7)])
    for _ in range(42):
        for _ in range(30):
            r, th = rng.uniform(30, 132), rng.uniform(-math.pi, math.pi)
            x, z = P(th, r)
            if not (abs(x) < 10 and z > 20):
                break
        gable(b, Frame(x, hill(x, z) - 0.3, z, th + math.pi / 2), rng.uniform(7, 9), rng.uniform(12, 18),
              rng.uniform(3.2, 4.2), rng.uniform(48, 55), TIMBER, THATCH, (0.78, 0.64, 0.5),
              mul((0.95, 0.88, 0.72), rng.uniform(0.85, 1.05)))
    gable(b, Frame(0, hill(0, 0), -6, 0), 14, 38, 8, 50, TIMBER, THATCH, (0.8, 0.64, 0.48), (1.0, 0.9, 0.62))
    return b, (350, 350), 40


def village_rohan():
    b = B(805)
    rng = b.rng
    _ground_disc(b, 120, (0.98, 1.0, 0.85))
    _fields(b, 70, 115, 6, TURF, rng, [(1.25, 1.1, 0.6), (1.1, 1.05, 0.7)])
    for _ in range(18):
        r, th = rng.uniform(10, 64), rng.uniform(-math.pi, math.pi)
        x, z = P(th, r)
        gable(b, Frame(x, 0, z, th + math.pi / 2), rng.uniform(7, 9), rng.uniform(11, 16), rng.uniform(3, 4),
              rng.uniform(48, 55), TIMBER, THATCH, (0.78, 0.64, 0.5), mul((0.95, 0.88, 0.72), rng.uniform(0.85, 1.05)))
    ring_wall(b, 0, 0, 75, -math.pi, math.pi, -1, 2.2, 0.8, TIMBER, (0.7, 0.56, 0.42), seg=10, gaps=[(0.0, 5)])
    return b, (240, 240), 18


def town_northmen():
    b = B(806)
    rng = b.rng
    _ground_disc(b, 180, (0.92, 0.98, 0.84))
    s = (0.86, 0.82, 0.76)
    ring_wall(b, 0, 0, 145, -math.pi, math.pi, -4, 10, 5, STONE, s, seg=16, gaps=[(0.0, 8), (2.4, 8)], merlon=7)
    for k in range(5):
        x, z = P(math.tau * k / 5 + 0.6, 145)
        tower(b, x, z, 7, -3, 20, STONE, SLATE, s, (0.7, 0.72, 0.78), roof_h=13)
    gable(b, Frame(0, 0, 0, 0), 18, 30, 10, 45, STONE, SLATE, s, (0.68, 0.7, 0.76))
    placed = _town(b, rng, 128, 20, STONE, SLATE, s, (0.7, 0.72, 0.78), size=(8, 11), h=(5, 8), pitch=(48, 56),
                   avoid=((0, 0, 24),))
    _town(b, rng, 128, 16, STONE, THATCH, (0.78, 0.7, 0.6), (0.95, 0.88, 0.72), size=(7, 10), h=(4, 6),
          pitch=(48, 56), avoid=[(0, 0, 24)] + [(x, z, 14) for x, z in placed])
    return b, (360, 360), 42


def village_northmen():
    """A village of Men of the North (Bree-land: Staddle, Combe, Archet): stone and timber houses under thatch and
    slate along a winding lane, a green with a great tree, hedged gardens and the fields beyond."""
    b = B(807)
    rng = b.rng
    _ground_disc(b, 130, (0.94, 1.0, 0.85))
    _fields(b, 75, 125, 9, TURF, rng, [(1.2, 1.1, 0.62), (0.95, 1.05, 0.7), (1.05, 0.85, 0.65)])
    lane = [(-120, 30), (-70, 18), (-30, 22), (10, 8), (50, -12), (115, -20)]
    side = [(-10, 14), (-14, -40), (-4, -90)]
    ROOFS = [(0.8, 0.62, 0.36), (0.7, 0.54, 0.32), (0.62, 0.52, 0.4)]
    placed = _street_town(b, rng, [lane, side], STONE, THATCH, (0.84, 0.78, 0.68), ROOFS, size=(8, 12),
                          h=(3.5, 5.5), pitch=(48, 56), half=3.0, avoid=((30, 50, 16),), R=112, skip=0.25,
                          pave=(0.5, 0.42, 0.3))
    _town(b, rng, 100, 6, STONE, THATCH, (0.86, 0.82, 0.76), (0.72, 0.62, 0.48), size=(7, 10), h=(4, 6),
          avoid=[(30, 50, 16)] + [(x, z, r + 4) for x, z, r in placed])
    tree(b, 30, 0, 50, 20, 9, (0.3, 0.46, 0.2))                                # the green's great tree
    for x, z, r in placed[::3]:                                                 # a hedge behind some of the houses
        a_ = math.atan2(x, z)
        obox(b, Frame(x + 10 * math.sin(a_), 0, z + 10 * math.cos(a_), a_ + math.pi / 2), -9, 9, -1, 2, -0.9, 0.9, PAINT,
             (0.3, 0.46, 0.22))
    for _ in range(12):
        x, z = P(rng.uniform(0, math.tau), rng.uniform(60, 120))
        if all(math.hypot(x - px, z - pz) > pr + 5 for px, pz, pr in placed):
            tree(b, x, 0, z, rng.uniform(9, 14), rng.uniform(4, 6), rng.choice(GREENS))
    return b, (260, 260), 18


def hobbit_cottage(b, x, y, z, yaw, rng, w=None, d=None):
    """A hobbit's house above ground (Prologue: long, low and comfortable, thatched, with round windows and often a
    round door): walls of whitewash, brick or stone, a thatched roof, a round coloured door and round windows on
    the front (+Z local), a chimney, and a vegetable plot beside it in rows."""
    w = w or rng.uniform(10, 13)
    d = d or rng.uniform(14, 18)
    f = Frame(x, y, z, yaw)
    wall = rng.choice([(0.9, 0.86, 0.76), (0.9, 0.86, 0.76), (0.66, 0.36, 0.26), (0.72, 0.68, 0.6)])
    roof = rng.choice([(0.8, 0.6, 0.3), (0.72, 0.52, 0.26), (0.6, 0.5, 0.36)])
    house2(b, f, d, w, 3.6, 50, PAINT, THATCH, wall, roof, base=-3)
    door_c = rng.choice([(0.2, 0.45, 0.25), (0.65, 0.2, 0.14), (0.85, 0.7, 0.2), (0.22, 0.32, 0.6)])
    n = f(0, 0, 1) - f(0, 0, 0)
    for u, r, col in ((0.0, 1.5, door_c), (-d * 0.28, 0.9, (0.98, 0.86, 0.5)), (d * 0.28, 0.9, (0.98, 0.86, 0.5))):
        cy = 1.6 if r > 1 else 2.2
        b.face([f(u + r * math.cos(t), cy + r * math.sin(t), w / 2 + 0.12) for t in [math.tau * k / 10 for k in range(10)]],
               PAINT, col, d=n)
    cx_ = d * rng.choice((-0.3, 0.3))
    obox(b, Frame(*f(cx_, 0, -w * 0.15), yaw), -0.9, 0.9, 3, 8.4, -0.9, 0.9, PAINT, (0.5, 0.3, 0.2))      # chimney
    if rng.random() < 0.8:                                                 # the vegetable plot beside it, in rows
        side = rng.choice((-1, 1))
        for k in range(5):
            u0 = side * (d / 2 + 2 + k * 1.6)
            b.face([f(u0, 0.35, -w / 2), f(u0 + side * 1.4, 0.35, -w / 2), f(u0 + side * 1.4, 0.35, w / 2),
                    f(u0, 0.35, w / 2)], PAINT, (0.32, 0.5, 0.2) if k % 2 else (0.42, 0.3, 0.18), d=(0, 1, 0))
    return f


def village_hobbit():
    b = B(808)
    rng = b.rng

    def hill(x, z):
        # a lobed knoll with a lesser hump behind it, not one smooth dome
        dx, dz = x + 20, z + 30
        th = math.atan2(dx, dz)
        r = math.hypot(dx, dz) / (1 + 0.16 * math.sin(2 * th + 0.5) + 0.08 * math.sin(3 * th + 1.7))
        y = 32 * math.exp(-(r / 60) ** 2.3) + 14 * math.exp(-(math.hypot(x - 35, z + 85) / 40) ** 2)
        return y + 1.2 * fbm(x, z, 30) + 0.8 * fbm(x, z, 12, 2, 3.0) - 0.6
    field(b, -140, 140, -140, 140, 30, 30, hill,
          lambda x, z, y, n: (GRASSP, mul((0.56, 0.68, 0.38), (0.9 + 0.14 * fbm(x, z, 25)) * (0.86 + 0.14 * n.y))))
    # hobbit-holes round the knoll's sunny side, as at Hobbiton (whitewashed faces, round doors and
    # windows, gardens and hedges before them), in place of bare coloured discs
    DOORS = [(0.2, 0.45, 0.25), (0.65, 0.2, 0.14), (0.85, 0.7, 0.2), (0.22, 0.32, 0.6), (0.5, 0.25, 0.4)]
    for th in (-1.2, -0.8, -0.4, 0.0, 0.4, 0.8, 1.2):
        x, z = P(th, 47, -20, -30)
        hobbit_hole(b, x, z, th, hill(*P(th, 52, -20, -30)) - 0.3, 13, 3.6, rng.choice(DOORS), [-4.6, 4.6], rng=rng)
    for k in range(5):                                                       # chimneys on the knoll, over the holes
        th = -1.0 + 0.5 * k + rng.uniform(-0.1, 0.1)
        x, z = P(th, 28 + rng.uniform(-4, 4), -20, -30)
        obox(b, Frame(x, hill(x, z) - 1, z, th), -1.3, 1.3, 0, 6.5, -1.3, 1.3, PAINT, (0.42, 0.26, 0.18))
        obox(b, Frame(x, hill(x, z) + 5.5, z, th), -1.6, 1.6, 0, 0.8, -1.6, 1.6, PAINT, (0.5, 0.33, 0.24))
    for x, z, yaw in ((60, 60, -0.4), (20, 95, 0.1), (-60, 80, 0.5), (90, -10, -1.1), (100, 90, -0.7),
                      (-100, 40, 0.9), (-20, 120, 0.0), (-110, -60, 1.4)):
        hobbit_cottage(b, x, hill(x, z), z, yaw, rng)
    for _ in range(30):
        x, z = rng.uniform(-130, 130), rng.uniform(-130, 130)
        if math.hypot(x + 20, z + 30) < 70 and not (z < -60):                 # (trees crown the knoll's back)
            continue
        tree(b, x, hill(x, z), z, rng.uniform(9, 15), rng.uniform(4, 6), rng.choice(GREENS),
             kind=rng.choice(["round", "round", "tall"]))
    for k in range(6):
        a = rng.uniform(0, math.tau)
        x, z = P(a, rng.uniform(100, 130))
        obox(b, Frame(x, hill(x, z), z, a), -14, 14, -1, 2.2, -1.2, 1.2, PAINT, (0.3, 0.46, 0.22))
    return b, (280, 280), 25


def _elven_halls(b, rng, spots, w=(0.97, 0.96, 0.92), rc=(0.62, 0.68, 0.74), ground=lambda x, z: 0.0):
    for x, z, yaw, wd, dp, h in spots:
        f = Frame(x, ground(x, z), z, yaw)
        obox(b, f, -wd / 2, wd / 2, -6, h, -dp / 2, dp / 2, WHITE, w, top=False)
        hip(b, f, wd, dp, h, 24, SLATE, rc, over=2.0)


def haven_elven():
    """A lesser haven of the Eldar (Forlond, Harlond): a quay with a curving mole and a lighthouse, an arcaded
    pier and a swan ship, a hall on a terrace above the quay, a tower and a pavilion. Original design."""
    b = B(809)
    rng = b.rng
    K = Elf(wall_col=(0.84, 0.84, 0.83), roof_col=(0.12, 0.16, 0.22), terrace_col=(0.7, 0.71, 0.71))
    Y = 3.0
    quay(b, [(150, 2), (40, 4), (-60, 4), (-150, 2)], 34, Y, K, steps=(1,))
    mole = chaikin([(-150, 2), (-160, 60), (-120, 112), (-60, 132)], 2)
    quay(b, mole[::-1], 9, Y + 0.6, K, parapet=1.4)
    bastion(b, *mole[-1], 8, Y + 0.6, K)
    elf_tower(b, *mole[-1], Y + 1.7, 3.8, 24, K, spire=13, base=-2)
    elf_arcade(b, Frame(-40, 0, 4, -math.pi / 2), 0, 70, 6, -4.2, 1.6, K, depth=6.5, f_arch=0.56)
    swan_ship(b, -18, 0, 50, 0.05, 50, K, sail=True)
    swan_ship(b, -82, 0, 60, -0.1, 34, K, sail=False)
    elf_arcade(b, Frame(-10, 0, -16, 0), -50, 50, 9, Y, 6.5, K, depth=2.6)
    front = rounded_front(lambda x: 30 + 2 * math.sin(x / 15), -110, 90, 170, p=5, lobes=((60, 11),))
    elf_terrace(b, front, -110, 90, 170, 9.0, -6.0, K, (0.42, 0.6, 0.3), gaps=((-10, 5.0),), swap=True)
    k, y = 0, 9.0
    while y > Y + 0.2:
        y -= 1.25
        obox(b, Frame(-10, 0, -front(-10) + k * 1.9, 0), -4, 4, Y - 4, max(y, Y) + 0.05, 0, 1.9, K.wall, K.terrace_col)
        k += 1
    elf_hall(b, Frame(-10, 9.0, -92, 0), 24, 38, 15, K, rise=24)
    elf_house(b, Frame(-78, 9.0, -70, 0.0), 14, 24, 10, K, turret=1)
    elf_tower(b, 44, -112, 9.0, 4.8, 40, K, spire=22)
    elf_pavilion(b, 60, -front(60) - 8, 9.0, 5.5, 7, K)
    for x, z, yaw in ((96, -40, -0.3), (124, -110, 0.2), (-128, -60, 0.3), (-120, -140, -0.1)):
        w = rng.uniform(10, 13)
        elf_house(b, Frame(x, 0.5, z, yaw), w, rng.uniform(15, 19), rng.uniform(8, 9.5), K, turret=rng.choice((-1, 1)),
                  base=-7)
    for _ in range(40):
        x, z = rng.uniform(-165, 165), rng.uniform(-195, -20)
        if -112 < x < 92 and z > -175 or any(math.hypot(x - a, z - c) < 14 for a, c in
                                             ((96, -40), (124, -110), (-128, -60), (-120, -140))):
            continue
        elf_tree(b, x, 0.0, z, rng)
    return b, (340, 340), 50


def town_elven():
    b = B(810)
    rng = b.rng
    gfn = _ground_disc(b, 170, (0.5, 0.64, 0.36), mat=PAINT, bumps=2.0)
    _elven_halls(b, rng, [(-40, -30, 0.2, 24, 34, 11), (40, -10, -0.15, 20, 28, 10), (0, 50, 0.0, 30, 20, 12),
                          (-60, 60, 0.4, 16, 22, 9)])
    w, rc = (0.97, 0.96, 0.92), (0.62, 0.68, 0.74)
    for x, z, h in ((10, -60, 34), (-10, 10, 40), (70, 40, 28)):
        tower(b, x, z, 4, 0, h, WHITE, SLATE, w, rc, n=10, roof_h=15)
    for _ in range(55):
        x, z = rng.uniform(-160, 160), rng.uniform(-160, 160)
        if math.hypot(x, z) > 165 or math.hypot(x, z) < 90 and rng.random() < 0.7:
            continue
        tree(b, x, gfn(x, z), z, rng.uniform(16, 26), rng.uniform(5, 8), rng.choice(GREENS[:4]),
             kind=rng.choice(["round", "tall", "tall"]))
    return b, (340, 340), 55


def haven_gondor():
    b = B(811)
    rng = b.rng

    def g0(x, z):
        return (5 + 2 * fbm(x, z, 40)) if z < 0 else -10
    g = faded(g0, -190, 190, -200, 1000, 40)
    # (grass, so the atlas hands the low ground to the map's own: in paint it stood out as a pale plate)
    field(b, -190, 190, -200, 4, 19, 10, g, lambda x, z, y, n: (GRASSP, mul((0.6, 0.68, 0.42), 0.9 + 0.1 * fbm(x, z, 30))))
    w, rc = (0.92, 0.91, 0.88), (0.62, 0.66, 0.76)
    obox(b, Frame(0, -10, 2, 0), -180, 180, 0, 14, -8, 8, WHITE, w)
    for x in (-110, 0, 110):                                    # piers (short: a river haven's as well as the sea's)
        obox(b, Frame(x, -10, 34, 0), -6, 6, 0, 13, -30, 30, WHITE, w)
        ship(b, x + 17, 0, 40, 0.0, 30, dark=rng.random() < 0.3)
    tower(b, 0, 110, 7, 3, 32, WHITE, SLATE, w, rc, n=12, roof_h=14)
    # houses along the quay street and two streets running inland from it, under slate and red tile
    ROOFS = [rc, mul(rc, 0.8), (0.66, 0.38, 0.28), (0.6, 0.34, 0.24)]
    _street_town(b, rng, [([(-175, -16), (175, -16)], (1,)), chaikin([(-70, -26), (-84, -90), (-58, -175)], 2),
                          chaikin([(70, -26), (54, -100), (74, -175)], 2)], WHITE, SLATE, w, ROOFS, size=(9, 13),
                 h=(5, 11), half=4.0, gap=(1.5, 9.0), avoid=((0, -10, 8),), R=185, ground=g, pave=(0.7, 0.68, 0.62),
                 skip=0.15)
    return b, (380, 380), 40


# ============================================================ C2 heroes
def grid_xy(b, xs, zs, fn, paint_fn, floor=-10.0):
    """Heightfield y = fn(x, z) + LIFT over explicit sample lists (dense only where detail is needed),
    flat-shaded; each cell is split along its flatter diagonal so shelves and ridges stay crisp.
    paint_fn(x, z, y, nrm) -> (mat, col). A skirt hangs from the outer edge down to `floor`."""
    Y = [[fn(x, z) + LIFT for x in xs] for z in zs]
    nx, nz_ = len(xs) - 1, len(zs) - 1
    for j in range(nz_):
        for i in range(nx):
            p00, p10 = (xs[i], Y[j][i], zs[j]), (xs[i + 1], Y[j][i + 1], zs[j])
            p01, p11 = (xs[i], Y[j + 1][i], zs[j + 1]), (xs[i + 1], Y[j + 1][i + 1], zs[j + 1])
            if abs(p00[1] - p11[1]) <= abs(p10[1] - p01[1]):
                tris = ((p00, p01, p11), (p00, p11, p10))
            else:
                tris = ((p00, p01, p10), (p10, p01, p11))
            for tri in tris:
                nrm = arch.newell([Vector(q) for q in tri])
                if nrm.length < 1e-9:
                    continue
                nrm = nrm.normalized()
                if nrm.y < 0:
                    nrm = -nrm
                c = (Vector(tri[0]) + Vector(tri[1]) + Vector(tri[2])) / 3
                mat, col = paint_fn(c.x, c.z, c.y, nrm)
                b.face(tri, mat, col, d=(0, 1, 0))
    if floor is not None:
        edges = [[(xs[i], Y[0][i], zs[0]) for i in range(nx + 1)], [(xs[nx], Y[j][nx], zs[j]) for j in range(nz_ + 1)],
                 [(xs[i], Y[nz_][i], zs[nz_]) for i in range(nx, -1, -1)],
                 [(xs[0], Y[j][0], zs[j]) for j in range(nz_, -1, -1)]]
        cen = ((xs[0] + xs[-1]) / 2, floor, (zs[0] + zs[-1]) / 2)
        for e in edges:
            for a, c in zip(e[:-1], e[1:]):
                b.face([a, c, (c[0], floor, c[2]), (a[0], floor, a[2])], ROCKP, (0.42, 0.41, 0.4), away=cen)
    return Y


def pine(b, x, y, z, h, r, col, n=6):
    """A cheap dark conifer: two stacked open cones (no trunk, no undersides)."""
    for (r0, y0, y1, k) in ((r, 0.12, 0.72, 1.0), (r * 0.68, 0.45, 1.0, 1.1)):
        pts = circle(x, z, r0, n, 0.3)
        for i in range(n):
            a, e = pts[i], pts[(i + 1) % n]
            b.face([(a[0], y + h * y0, a[1]), (e[0], y + h * y0, e[1]), (x, y + h * y1, z)], PAINT,
                   mul(col, k * (0.86 + 0.16 * math.cos(i * 2.1))), away=(x, y + h * y0, z))
    cyl(b, x, z, max(0.5, r * 0.12), y - 1.5, y + h * 0.14, 4, PAINT, (0.28, 0.2, 0.15), top=False)


def ridge_tent(b, x, y, z, yaw, w, d, h, col, mat=PAINT):
    f = Frame(x, y, z, yaw)
    c = f(0, h * 0.3, 0)
    for s in (-1, 1):
        b.face([f(s * w / 2, -0.5, -d / 2), f(s * w / 2, -0.5, d / 2), f(0, h, d / 2), f(0, h, -d / 2)], mat,
               mul(col, 0.84 if s < 0 else 1.0), away=c)
        b.face([f(-w / 2, -0.5, s * d / 2), f(w / 2, -0.5, s * d / 2), f(0, h, s * d / 2)], mat, mul(col, 0.92), away=c)


def pukel(b, x, y, z, yaw, s=1.0, mat=ROCKP, col=(0.74, 0.7, 0.64)):
    """A Púkel-man (RotK V-3): a squat carved figure sitting cross-legged, stumpy arms folded on a fat
    belly, a round head with dark eye-holes. Faces local +Z. Original stylisation."""
    f = Frame(x, y, z, yaw)
    obox(b, f, -4.4 * s, 4.4 * s, -1.5, 2.2 * s, -2.8 * s, 3.6 * s, mat, mul(col, 0.88))          # crossed legs
    ring0 = [(3.5 * s * math.cos(a), 3.2 * s * math.sin(a) + 0.4 * s) for a in [math.tau * k / 8 + 0.39 for k in range(8)]]
    ring1 = [(2.5 * s * math.cos(a), 2.3 * s * math.sin(a) + 0.2 * s) for a in [math.tau * k / 8 + 0.39 for k in range(8)]]
    c = f(0, 4.6 * s, 0)
    for i in range(8):
        j = (i + 1) % 8
        b.face([f(ring0[i][0], 2.0 * s, ring0[i][1]), f(ring0[j][0], 2.0 * s, ring0[j][1]),
                f(ring1[j][0], 7.4 * s, ring1[j][1]), f(ring1[i][0], 7.4 * s, ring1[i][1])], mat,
               mul(col, 0.8 + 0.2 * max(0.0, math.sin(math.tau * (i + 0.5) / 8 + 0.39))), away=c)      # fat belly
    b.face([f(px, 7.4 * s, pz) for px, pz in ring1], mat, col, d=(0, 1, 0))
    obox(b, f, -3.7 * s, 3.7 * s, 4.2 * s, 5.6 * s, 1.6 * s, 3.9 * s, mat, mul(col, 0.95))          # folded arms
    ico(b, f(0, 9.2 * s, 0.3 * s), 2.4 * s, mat, col, squash=(1.0, 0.92, 1.0), jitter=0.05)          # head
    for sx in (-1, 1):
        obox(b, f, sx * 0.95 * s - 0.4 * s, sx * 0.95 * s + 0.4 * s, 9.3 * s, 9.9 * s, 1.9 * s, 2.7 * s, PAINT,
             (0.06, 0.05, 0.05))                                                                     # eye-holes


def dunharrow():
    """RotK V-3 'The Muster of Rohan': at the head of Harrowdale the road climbs the cliff in zig-zags,
    now on the left hand, now on the right; at every turn a squat carved man (the Púkel-men). Above,
    the Firienfeld, a high green upland on the lap of the mountains, divided by a double line of
    unshapen standing stones that dwindle into the dark Dimholt under the black wall of the
    Dwimorberg, the Dark Door at its foot with the pillar before it; the camp's tents and booths in
    rows on the field. Front (+Z) is the valley; the field sits at the origin."""
    b = B(721)
    rng = b.rng
    NL, ZF, ZT, Y0, XT = 7, 200.0, 102.0, -96.0, 92.0
    D, DY = (ZF - ZT) / NL, -Y0 / NL

    def leg_y(k, x):
        s = 1 if k % 2 == 0 else -1
        return Y0 + DY * (k + (max(-XT, min(XT, x)) * s + XT) / (2 * XT))

    def top_w(x):                                                    # the Dwimorberg's ragged crest
        # highest over the Dark Door, falling away to the sides so the piece doesn't end in a cut wall
        return 40 + 150 * (1 - smooth(90, 280, abs(x))) + 30 * fbm(x, 0, 60, 3, 4.0) + 22 * abs(fbm(x, 9, 20, 2, 5.0))

    def zw(x):                                                       # its foot, buttressed and gullied
        return -290 - 7 * fbm(x, 0, 30, 2, 5.5) - 5 * math.sin(x / 13.0)

    def field_h(x, z):
        return 0.035 * (ZT - z) + 1.6 * fbm(x, z, 60, 3, 1.0) + 30 * smooth(200, 300, abs(x))

    def fn(x, z):
        if z >= ZF:                                                  # Harrowdale's floor
            return Y0 + 1.2 * fbm(x, z, 50, 3, 2.0)
        if z > ZT:                                                   # the cliff and its road
            plain = Y0 + (field_h(x, ZT) - Y0) * smooth(ZF + 4, ZT - 4, z) + 5 * fbm(x, z, 26, 3, 3.0)
            k = min(NL - 1, int((ZF - z) / D))
            t = (ZF - z) / D - k
            y0 = leg_y(k, x)
            nxt = leg_y(k + 1, x) if k < NL - 1 else field_h(x, ZT)
            shelf = y0 if t <= 0.5 else y0 + (nxt - y0) * smooth(0.5, 1.0, t)
            w = smooth(100, 114, abs(x))
            return shelf * (1 - w) + plain * w
        y = field_h(x, z)
        z0 = zw(x)
        if z < z0:                                                   # the Dwimorberg, rising on behind its wall
            y += (top_w(x) - y) * smooth(z0, z0 - 52, z) ** 0.7 + 8 * fbm(x, z, 16, 2, 6.0) * smooth(z0, z0 - 14, z)
            y -= (y - field_h(x, z) - 20) * smooth(z0 - 40, -380, z) ** 1.3 * 0.75     # its shoulders fall away behind
        return y

    def paint(x, z, y, n):
        v = 0.9 + 0.14 * fbm(x, z, 40, 3, 7.0)
        if z > ZF + 1:
            return GRASSP, mul((0.95, 1.0, 0.84), v)
        if z > ZT - 1:
            if n.y > 0.95 and abs(x) < 104:
                return PAINT, mul((0.9, 0.8, 0.58), v)                      # the road on its shelves
            if abs(x) > 112 and n.y > 0.45:                                 # (the grassy slopes either side, not a rock block)
                return GRASSP, mul((0.86, 0.94, 0.74), v)
            return ROCKP, mul((0.66, 0.65, 0.63), (0.62 + 0.38 * max(n.y, 0)) * v)
        if z < zw(x) - 2 or (z < -286 and n.y < 0.8):
            return ROCKP, mul((0.34, 0.34, 0.38), (0.7 + 0.3 * max(n.y, 0)) * v)   # black wall of the Dwimorberg
        if n.y < 0.72:
            return ROCKP, mul((0.8, 0.79, 0.76), 0.65 + 0.35 * n.y)
        if z < -226:
            return GRASSP, mul((0.52, 0.56, 0.42), v)                       # the Dimholt's floor
        heather = smooth(0.25, 0.55, fbm(x, z, 45, 2, 8.0))
        return GRASSP, mul((1.0 - 0.06 * heather, 1.0 - 0.22 * heather, 0.82 + 0.1 * heather), v)
    xs = [-300, -262, -226, -192, -162, -136, -114, -104] + [-96 + 8 * i for i in range(25)] + [104, 114, 136, 162, 192,
                                                                                              226, 262, 300]
    zs = [-380, -366, -352, -340, -328, -316, -304, -296, -288] + [-268 + 26 * i for i in range(14)] + [ZT]
    for k in range(NL):
        zs += [ZF - (NL - 1 - k) * D - 0.5 * D, ZF - (NL - 1 - k) * D]
    zs = sorted(set(round(v, 3) for v in zs + [ZF + 6, 222, 244, 262, 280, 300]))
    grid_xy(b, xs, zs, fn, paint, floor=Y0 - 30)

    def gy(x, z):
        return fn(x, z) + LIFT
    # kerbs along the outer edge of each leg, and the Púkel-men at the turns
    for k in range(NL):
        ze = ZF - k * D - 0.6
        for q in range(8):
            xa, xb = -XT + 2 * XT * q / 8, -XT + 2 * XT * (q + 1) / 8
            beam(b, (xa, leg_y(k, xa) + LIFT + 0.9, ze), (xb, leg_y(k, xb) + LIFT + 0.9, ze), 0.8, ROCKP,
                 (0.7, 0.68, 0.64))
    spots = [(-XT - 5, ZF - 0.3 * D)] + [((1 if k % 2 == 0 else -1) * (XT + 5), ZF - (k + 1) * D + 0.5)
                                       for k in range(NL - 1)] + [(XT + 5, ZT + 1.5)]
    for x, z in spots:
        pukel(b, x, gy(min(max(x, -XT), XT), z) - 0.3, z, math.copysign(0.45, x), s=1.7)
    # the road on: across the valley floor to the cliff foot, and on the field into the avenue of stones
    ribbon(b, [(-150, 300), (-130, 262), (-112, 226), (-XT - 2, ZF + 2)], 9, fn, PAINT, (0.76, 0.68, 0.52), lift=0.4,
           step=8)
    obox(b, Frame(-130, fn(-130, 262) + LIFT, 262, 0.35), -6, 6, 0, 1.6, -9, 9, ROCKP, (0.8, 0.78, 0.74))   # a bridge
    ribbon(b, [(-300, 256), (-210, 262), (-120, 262), (-30, 258), (60, 266), (160, 262), (300, 268)], 12, fn, PAINT,
           (0.36, 0.58, 0.76), lift=0.3, step=10)                                                            # Snowbourn
    ribbon(b, [(XT + 4, ZT - 2), (70, 86), (28, 70), (0, 56), (0, -286)], 9, fn, PAINT, (0.78, 0.7, 0.54), lift=0.35,
           step=10)
    for side in (-1, 1):                                            # the double line of unshapen standing stones
        for q in range(22):
            z = 50 - q * 15.5
            x = side * 12 + rng.uniform(-1.2, 1.2)
            h = rng.uniform(5.5, 9.0) * (1 - 0.25 * q / 22)
            obox(b, Frame(x, gy(x, z) - 1, z, rng.uniform(-0.5, 0.5)), -rng.uniform(1.2, 1.9), rng.uniform(1.2, 1.9), 0,
                 h, -rng.uniform(1.0, 1.6), rng.uniform(1.0, 1.6), ROCKP, mul((0.62, 0.61, 0.6), rng.uniform(0.85, 1.05)))
    # the camp: tents and booths in rows on both halves of the field; the king's pavilion and banner
    TENTS = [(0.96, 0.94, 0.86), (0.93, 0.9, 0.8), (0.5, 0.68, 0.42), (0.86, 0.8, 0.62), (0.96, 0.94, 0.86)]
    for side in (-1, 1):
        for r_ in range(7):
            z = 56 - r_ * 34
            for c_ in range(7):
                x = side * (52 + c_ * 27) + rng.uniform(-3, 3)
                if rng.random() < 0.22 or abs(x) > 236:
                    continue
                if (r_ + c_) % 5 == 0:
                    house2(b, Frame(x, gy(x, z), z, 0), 10, 13, 3.2, 40, PAINT, THATCH, (0.56, 0.42, 0.3),
                           (0.98, 0.86, 0.6), base=-2)                                               # a booth
                else:
                    ridge_tent(b, x, gy(x, z), z, rng.uniform(-0.12, 0.12), 8, 11, 6.5, rng.choice(TENTS))
    kx, kz = 40, 18
    ridge_tent(b, kx, gy(kx, kz), kz, math.pi / 2, 16, 26, 12.5, (0.34, 0.58, 0.32))
    beam(b, (kx + 15, gy(kx, kz), kz), (kx + 15, gy(kx, kz) + 26, kz), 0.5, PAINT, (0.4, 0.3, 0.22))
    b.face([(kx + 15, gy(kx, kz) + 25.5, kz), (kx + 15, gy(kx, kz) + 17.5, kz), (kx + 29, gy(kx, kz) + 18.5, kz + 1.5),
            (kx + 29, gy(kx, kz) + 25.0, kz + 1.5)], PAINT, (0.2, 0.52, 0.26), d=(0, 0, 1))                  # green banner
    b.face([(kx + 19, gy(kx, kz) + 23.6, kz + 0.45), (kx + 19, gy(kx, kz) + 19.6, kz + 0.45),
            (kx + 25, gy(kx, kz) + 20.2, kz + 1.1), (kx + 25, gy(kx, kz) + 23.2, kz + 1.1)], PAINT, (0.98, 0.98, 0.96),
           d=(0, 0, 1))                                                                                  # its white horse
    # the Dimholt: dark pines under the Dwimorberg, the stone lines vanishing into it
    for _ in range(260):
        x, z = rng.uniform(-286, 286), rng.uniform(-290, -224)
        if abs(x) < 15 or rng.random() < 0.35:
            continue
        pine(b, x, gy(x, z) - 0.5, z, rng.uniform(17, 26), rng.uniform(5.5, 7.5), mul(rng.choice(CONIFER), 0.62))
    # the Dark Door in the mountain wall at the avenue's end, and the pillar of stone before it
    zd0, zd1 = -297.0, -306.0
    q = [(-10, gy(-10, zd0) + 1.0, zd0 + 1.2), (10, gy(10, zd0) + 1.0, zd0 + 1.2), (10, gy(10, zd1) + 22, zd1 + 1.2),
         (-10, gy(-10, zd1) + 22, zd1 + 1.2)]
    b.face(q, PAINT, (0.04, 0.035, 0.035), d=(0, 0.3, 1))
    obox(b, Frame(0, gy(0, -282) - 1, -282, 0.2), -2.2, 2.2, 0, 17, -2.0, 2.0, ROCKP, (0.5, 0.5, 0.52))
    return b, (600, 680), 220


def chaikin(pts, n=3):
    for _ in range(n):
        pts = [pts[0]] + [q for a, c in zip(pts[:-1], pts[1:]) for q in
                          ((0.75 * a[0] + 0.25 * c[0], 0.75 * a[1] + 0.25 * c[1]),
                           (0.25 * a[0] + 0.75 * c[0], 0.25 * a[1] + 0.75 * c[1]))] + [pts[-1]]
    return pts


def seg_dist(x, z, pts):
    best = 1e9
    for (ax, az), (bx, bz) in zip(pts[:-1], pts[1:]):
        dx, dz = bx - ax, bz - az
        t = max(0.0, min(1.0, ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz or 1)))
        best = min(best, math.hypot(x - ax - t * dx, z - az - t * dz))
    return best


def frustum(b, poly0, poly1, y0, y1, mat, col, top=True, top_col=None):
    """Sides between two matching rings (a tapering, jittered rock tier); optional flat top."""
    n = len(poly0)
    cx = sum(p[0] for p in poly0) / n
    cz = sum(p[1] for p in poly0) / n
    for i in range(n):
        j = (i + 1) % n
        a, c = poly0[i], poly0[j]
        a1, c1 = poly1[i], poly1[j]
        sh = 0.8 + 0.2 * math.cos(math.atan2(a[1] + c[1] - 2 * cz, a[0] + c[0] - 2 * cx) + 2.2)
        b.face([(a[0], y0, a[1]), (c[0], y0, c[1]), (c1[0], y1, c1[1]), (a1[0], y1, a1[1])], mat, mul(col, sh),
               away=(cx, (y0 + y1) / 2, cz))
    if top:
        b.face([(p[0], y1, p[1]) for p in poly1], mat, top_col if top_col is not None else col, d=(0, 1, 0))


def erech():
    """RotK V-2 'The Passing of the Grey Company': the Hill of Erech in the vale at the mountains' foot;
    on its top the black Stone, round as a great globe, the height of a man though half buried in the
    ground, brought out of Númenor by Isildur; the Morthond springing from a dark cleft in the rock
    behind and running down the vale past the hill; the empty houses of the folk who fled."""
    b = B(722)
    rng = b.rng
    E, HC = 260.0, (-10.0, 22.0)
    stream = chaikin([(78, -226), (88, -186), (112, -140), (130, -84), (124, -16), (138, 54), (124, 126),
                      (146, 196), (136, 262)])

    def raw(x, z):
        y = 1.5 + 0.7 * fbm(x, z, 50, 3, 1.0)
        r = math.hypot(x - HC[0], (z - HC[1]) * 1.12)
        y += 60 * math.cos(min(r / 132, 1.0) * math.pi / 2) ** 1.25 + 1.5 * fbm(x, z, 30, 2, 2.0) * smooth(20, 60, r)
        back = (24 + 46 * smooth(-150, -240, z) + 16 * fbm(x, z, 38, 3, 3.0)) * smooth(-110, -235, z) ** 1.3
        back *= 1 - smooth(40, 170, abs(x - 85))                         # a rocky knoll about the Morthond's cleft
        y = max(y, back)
        d = seg_dist(x, z, stream)
        return y - 2.2 * (1 - smooth(5, 18, d)) * (1 - smooth(-150, -200, z)) - 9 * (1 - smooth(6, 24, d)) * smooth(-150, -200, z)
    ground = faded(raw, -E, E, -E, E, 48)

    def paint(x, z, y, n):
        r = math.hypot(x - HC[0], z - HC[1])
        v = 0.9 + 0.14 * fbm(x, z, 40, 3, 4.0)
        if r < 21 and y > 50:
            return PAINT, mul((0.74, 0.68, 0.54), v)                    # worn bare ground about the Stone
        if seg_dist(x, z, stream) < 16 and z > -160:
            return GRASSP, mul((0.8, 0.92, 0.7), v)
        if z < -158 + 14 * fbm(x, z, 60, 2, 3.5) or n.y < 0.7:
            return ROCKP, mul((0.62, 0.61, 0.6), (0.62 + 0.38 * n.y) * v)
        if z < -130:
            return GRASSP, mul((0.8, 0.86, 0.66), v)
        return GRASSP, mul((0.95, 1.0, 0.82), v * (1.04 if r < 125 else 1.0))
    field(b, -E, E, -E, E, 40, 40, ground, paint, jitter=0.25)
    # the Stone of Erech: a black globe, half buried in the hill-top
    top = ground(*HC) + LIFT
    ico(b, (HC[0], top - 1.0, HC[1]), 12.5, PAINT, (0.1, 0.1, 0.13), squash=(1, 1, 1), sub=2, jitter=0.0)
    # a path winding up the hill from the vale
    path = [(HC[0] + 10 + (132 - 108 * t) * math.sin(-0.4 + 4.2 * t), HC[1] + (132 - 108 * t) * math.cos(-0.4 + 4.2 * t) * 0.9)
            for t in [k / 24 for k in range(25)]]
    ribbon(b, [(30, 262), (24, 190)] + path, 6, ground, PAINT, (0.8, 0.72, 0.56), lift=0.4, step=6)
    # the Morthond: springing from a dark cleft in the mountains' foot, falling, running down the vale
    sx, sz = stream[0]
    obox(b, Frame(sx, ground(sx, sz - 6), sz - 6, 0.25), -7, 7, -2, 18, -1.5, 1.5, PAINT, (0.05, 0.045, 0.045))
    # (the river springs from the cleft and runs down its channel: no tall fall, which read as a blue bar)
    # (a deep teal near the map's own water: where the stream runs steeply down from the cleft, the atlas does not
    # take it for water, and a bright blue read as a bar)
    ribbon(b, stream, 12, ground, PAINT, (0.1, 0.26, 0.32), lift=0.5, step=6)
    for k in range(12):
        x, z = rng.uniform(-200, 200), rng.uniform(-200, -150)
        if seg_dist(x, z, stream) < 18:
            continue
        ico(b, (x, ground(x, z) + 1, z), rng.uniform(4, 9), ROCKP, mul((0.72, 0.71, 0.68), rng.uniform(0.85, 1.0)),
            squash=(1, 0.7, 1))
    # the empty houses of the vale-folk, and trees
    for (x, z, yaw) in ((-180, 120, 0.3), (-206, 84, 0.2), (-160, 170, -0.4), (-214, 150, 0.5), (196, -40, -0.2),
                        (214, 10, 0.1), (60, 196, 1.2)):
        house2(b, Frame(x, ground(x, z), z, yaw), 10, 15, 5.5, 44, PAINT, SLATE, (0.9, 0.88, 0.82), (0.56, 0.6, 0.68))
    placed = 0
    for _ in range(300):
        if placed >= 44:
            break
        x, z = rng.uniform(-235, 235), rng.uniform(-150, 235)
        r = math.hypot(x - HC[0], z - HC[1])
        if r < 145 or seg_dist(x, z, stream) < 16 or seg_dist(x, z, [(30, 262), (24, 190)]) < 10:
            continue
        tree(b, x, ground(x, z) + LIFT, z, rng.uniform(13, 19), rng.uniform(4.5, 6.5), rng.choice(GREENS),
             kind=rng.choice(["round", "tall"]))
        placed += 1
    return b, (520, 520), 60


def cair_andros():
    """Cair Andros, 'ship of long foam': the fortified isle in the Anduin, shaped like a great ship with a
    high prow pointing north (-Z, upstream), the white foam breaking on sharp rocks at its point; its
    walls, towers and fort (RotK V-1, V-10; LotR Appendix A; the ship-shape and foam in Unfinished
    Tales, 'Cirion and Eorl')."""
    b = B(723)
    rng = b.rng
    WL, Z0, Z1 = 8.5, -560.0, 470.0                  # water level (just above the map's Anduin); prow tip; stern

    def half_w(z):
        t = (z - Z0) / (Z1 - Z0)
        if t < 0.34:
            return 122 * math.sin(t / 0.34 * math.pi / 2) ** 0.85
        if t < 0.84:
            return 122 - 14 * (t - 0.34) / 0.5
        return 108 * max(0.0, math.cos((t - 0.84) / 0.16 * math.pi / 2)) ** 0.45

    def deck(z):
        t = (z - Z0) / (Z1 - Z0)
        return WL + 12 + 70 * (1 - smooth(0.0, 0.6, t)) ** 1.7

    S = [-1.0, -0.97, -0.9, -0.82, -0.6, -0.3, 0.0, 0.3, 0.6, 0.82, 0.9, 0.97, 1.0]

    def surf(s, z):
        w = half_w(z)
        top = deck(z) + 3.5 * (1 - s * s) + 1.2 * fbm(s * w, z, 40, 2, 3.0)
        return WL - 5 + (top - (WL - 5)) * smooth(1.0, 0.86, abs(s)) + 2.5 * fbm(s * w, z, 18, 2, 4.0) * smooth(1.0, 0.9, abs(s)) * smooth(0.82, 0.9, abs(s))
    # the Anduin about the isle: its own water, broad around the hull (the land's channel is cut to match)
    wz = [Z0 - 90 + (Z1 + 90 - (Z0 - 90)) * k / 40 for k in range(41)]
    ww = [max(half_w(min(max(z, Z0 + 1), Z1 - 1)), 30) + 80 for z in wz]
    for (za, wa), (zb, wb) in zip(zip(wz[:-1], ww[:-1]), zip(wz[1:], ww[1:])):
        b.face([(-wa, WL - 1.2, za), (wa, WL - 1.2, za), (wb, WL - 1.2, zb), (-wb, WL - 1.2, zb)], PAINT, (0.3, 0.52, 0.66),
               d=(0, 1, 0))
    zs = [Z0 + 4] + [Z0 + 4 + (Z1 - 4 - Z0 - 4) * (k / 52) ** 1.0 for k in range(1, 53)]
    rows = [[(s * half_w(z), surf(s, z), z) for s in S] for z in zs]
    for j in range(len(rows) - 1):
        for i in range(len(S) - 1):
            for tri in ((rows[j][i], rows[j + 1][i], rows[j + 1][i + 1]), (rows[j][i], rows[j + 1][i + 1], rows[j][i + 1])):
                nrm = arch.newell([Vector(q) for q in tri])
                if nrm.length < 1e-6:
                    continue
                nrm = nrm.normalized()
                if nrm.y < 0:
                    nrm = -nrm
                c = (Vector(tri[0]) + Vector(tri[1]) + Vector(tri[2])) / 3
                if nrm.y < 0.7:                                          # the isle's cliffs: painted grey rock
                    m, col = PAINT, mul((0.5, 0.48, 0.45), (0.62 + 0.38 * nrm.y) * (0.9 + 0.2 * fbm(c.x, c.z, 20, 2, 6.0)))
                else:                                                    # turf: garrison fields and pasture, in patches
                    patch = fbm(c.x, c.z, 70, 2, 8.0)
                    base = (0.78, 0.86, 0.62) if patch < -0.15 else ((0.95, 0.92, 0.7) if patch > 0.25 else (0.86, 0.9, 0.66))
                    m, col = GRASSP, mul(base, 0.9 + 0.14 * fbm(c.x, c.z, 30, 2, 5.0))
                b.face(tri, m, col, d=(0, 1, 0))
    for e in (rows[0], rows[-1]):                                        # close the ends
        c = Vector((0, WL, e[0][2]))
        for a, q in zip(e[:-1], e[1:]):
            b.face([a, q, (q[0], WL - 6, q[2]), (a[0], WL - 6, a[2])], PAINT, (0.42, 0.4, 0.38), away=(0, WL, 0))
    # the river: broad water about the isle, foam breaking on the sharp rocks at the prow and trailing
    # long along both sides
    wpoly = ([(290 + 8 * math.sin(z / 90), z) for z in range(-420, 421, 60)] +
             [(290 * math.cos(a), 420 + 280 * math.sin(a)) for a in [math.pi * k / 8 for k in range(1, 8)]] +
             [(-290 - 8 * math.sin(z / 70), z) for z in range(420, -421, -60)] +
             [(-290 * math.cos(a), -420 - 280 * math.sin(a)) for a in [math.pi * k / 8 for k in range(1, 8)]])
    b.face([(x, WL, z) for x, z in wpoly], PAINT, (0.32, 0.54, 0.68), d=(0, 1, 0))
    for k in range(9):
        a = math.pi * (0.15 + 0.7 * k / 8)
        x, z = 26 * math.cos(a) * (1 if k % 2 else 1.3), Z0 - 6 - 22 * math.sin(a)
        cone(b, x, z, rng.uniform(4, 7), WL - 3, WL + rng.uniform(6, 14), 5, PAINT, (0.46, 0.44, 0.42))
    FOAM = (0.97, 0.98, 1.0)
    b.face([(0, WL + 0.4, Z0 - 46), (34, WL + 0.4, Z0 - 10), (0, WL + 0.4, Z0 + 2), (-34, WL + 0.4, Z0 - 10)], PAINT, FOAM,
           d=(0, 1, 0))
    for side in (-1, 1):
        prev = None
        for k in range(26):
            z = Z0 + 2 + k * 26
            off = half_w(z) + 4 + 10 * smooth(Z0, Z0 + 300, z)
            wdt = 18 * (1 - k / 26) + 4 + 3 * math.sin(k * 1.7)
            cur = ((side * off, z), (side * (off + wdt), z))
            if prev is not None and (k < 15 or k % 2):
                b.face([(prev[0][0], WL + 0.35, prev[0][1]), (cur[0][0], WL + 0.35, cur[0][1]),
                        (cur[1][0], WL + 0.35, cur[1][1]), (prev[1][0], WL + 0.35, prev[1][1])], PAINT,
                       mul(FOAM, 0.96 if k % 2 else 1.0), d=(0, 1, 0))
            prev = cur
    # the walls along the cliff-tops, towers on them, the fort at the prow, barracks, the water-gate
    W_ = (0.94, 0.93, 0.89)
    RC = (0.56, 0.6, 0.7)
    loop = ([(0.8 * half_w(z), z) for z in range(int(Z0) + 110, int(Z1) - 30, 38)] +
            [(0.8 * half_w(z), z) for z in (Z1 - 20,)] + [(0.0, Z1 - 6)] + [(-0.8 * half_w(z), z) for z in (Z1 - 20,)] +
            [(-0.8 * half_w(z), z) for z in range(int(Z1) - 30, int(Z0) + 110, -38)][::1] + [(0.0, Z0 + 70)])
    loop = [(x, z) for x, z in loop]

    def ground(x, z):
        w = max(half_w(z), 1.0)
        return surf(max(-1.0, min(1.0, x / w)), z) + 0.0
    yb = lambda x, z: ground(x, z)
    path_wall(b, loop, yb, 9, 4.5, WHITE, W_, closed=True)
    for k, (x, z) in enumerate(loop):
        mx, mz = (x + loop[(k + 1) % len(loop)][0]) / 2, (z + loop[(k + 1) % len(loop)][1]) / 2
        L = math.hypot(loop[(k + 1) % len(loop)][0] - x, loop[(k + 1) % len(loop)][1] - z)
        yaw = math.atan2(loop[(k + 1) % len(loop)][0] - x, loop[(k + 1) % len(loop)][1] - z)
        f = Frame(mx, ground(mx, mz) + 9, mz, yaw)
        sgn = 1 if (mx * math.cos(yaw)) >= 0 else -1                  # merlons on the outer edge only
        for q in range(max(1, int(L / 10))):
            w0 = -L / 2 + (q + 0.5) * L / max(1, int(L / 10))
            obox(b, f, sgn * 2.25 - 0.6, sgn * 2.25 + 0.6, 0, 2.6, w0 - 1.6, w0 + 1.6, WHITE, W_)
        if k % 3 == 0:
            tower(b, x, z, 7.5, ground(x, z) - 4, 21, WHITE, SLATE, W_, RC, n=10, roof_h=15)
    kz = Z0 + 150                                                     # the keep and inner ward at the prow
    ky = ground(0, kz)
    path_wall(b, [(-46, kz - 62), (46, kz - 62), (56, kz + 40), (-56, kz + 40)], lambda x, z: ground(x, z), 11, 5,
              WHITE, W_, closed=True, merlon=9)
    obox(b, Frame(0, ky - 4, kz - 14, 0), -17, 17, 0, 58, -17, 17, WHITE, W_, top=False)
    hip(b, Frame(0, ky - 4, kz - 14, 0), 34, 34, 58, 52, SLATE, RC)
    house2(b, Frame(-24, ky, kz + 18, 0), 16, 30, 9, 45, WHITE, SLATE, W_, RC)
    beam(b, (0, ky + 70, kz - 14), (0, ky + 92, kz - 14), 0.6, PAINT, (0.4, 0.32, 0.25))
    b.face([(0, ky + 91.5, kz - 14), (0, ky + 83.5, kz - 14), (15, ky + 84.5, kz - 12.5), (15, ky + 91, kz - 12.5)],
           PAINT, (0.96, 0.96, 0.95), d=(1, 0, 0))                                                        # a white flag
    for (x, z, yaw) in ((-40, 40, 0.0), (40, 60, 0.0), (-38, 150, 0.0), (38, 170, 0.0), (0, 250, math.pi / 2),
                        (-36, 300, 0.0), (36, 320, 0.0)):
        house2(b, Frame(x, ground(x, z), z, yaw), 12, 26, 6.5, 42, WHITE, SLATE, mul(W_, 0.96), RC)
    houses = [(-40, 40), (40, 60), (-38, 150), (38, 170), (0, 250), (-36, 300), (36, 320)]
    for (x, z) in ((-50, -90), (50, -60), (-20, 100), (20, 380), (-50, 230), (55, 260), (-10, 420)):
        tree(b, x, ground(x, z) + 0.5, z, rng.uniform(12, 16), rng.uniform(4.5, 6), rng.choice(GREENS))
    # Groves among the fields, clear of the houses and the ward at the prow.
    for _ in range(140):
        z = rng.uniform(Z0 + 250, Z1 - 70)
        x = rng.uniform(-0.62, 0.62) * half_w(z)
        if any(math.hypot(x - hx, z - hz) < 24 for hx, hz in houses):
            continue
        if fbm(x, z, 60, 2, 12.0) < 0.05:                             # trees in clumps, not scattered evenly
            continue
        tree(b, x, ground(x, z) + 0.5, z, rng.uniform(15, 22), rng.uniform(6, 9), rng.choice(GREENS))
    qz = Z1 - 30                                                         # the water-gate and quay at the stern
    obox(b, Frame(-70, WL - 3, qz, 0.0), -30, 6, 0, 6.5, -20, 20, WHITE, mul(W_, 0.9))
    ship(b, -122, WL - 0.2, qz - 8, 0.0, 30)
    ship(b, -124, WL - 0.2, qz + 30, 0.15, 26)
    return b, (600, 1400), 80


def rauros():
    """FR II-9 'The Great River', II-10 'The Breaking of the Fellowship': the southern end of Nen
    Hithoel; Tol Brandir, a tall island-rock with sheer sides, trees clinging to its cliffs and a spire
    on its crown; the falls of Rauros below it; on the west shore the green lawn of Parth Galen at the
    feet of Amon Hen, the Hill of Sight, with the paved circle on its top and the high seat upon four
    pillars reached by a stair; Amon Lhaw, the Hill of Hearing, opposite; the North Stair beside the
    falls. Origin at the foot of the falls; the lake and hills lie north (-Z)."""
    b = B(724)
    rng = b.rng
    LAKE, RIV = 50.0, 9.0
    AH, AL, PG, TB = (-470.0, -390.0), (470.0, -340.0), (-372.0, -670.0), (0.0, -190.0)

    def xc(z):
        return 18 * math.sin(z / 260) if z > 0 else 0.0

    def hw(z):
        if z < 0:
            return 170 + 140 * smooth(-200, -560, z)
        return 150 - 55 * smooth(20, 170, z)

    def raw(x, z):
        land = 70 + 6 * fbm(x, z, 130, 3, 1.0) - 26 * smooth(480, 800, abs(x))
        d = abs(x - xc(z)) - hw(z)
        if z < 0:
            y = land + (LAKE - 9 - land) * (1 - smooth(-22, 46, d))
        else:
            y = land + (RIV - 7 - land) * (1 - smooth(-12, 22, d))
        for k_, ((cx, cz), R, H) in enumerate(((AH, 330.0, 196.0), (AL, 300.0, 168.0))):
            r = math.hypot(x - cx, z - cz)
            if r < R * 1.3:
                # not cones: lobed spurs with gullies between them, a steeper crown, crags on the upper slopes
                a_ = math.atan2(z - cz, x - cx)
                lobes = 1 + 0.16 * math.sin(5 * a_ + 1.1 + k_ * 2) + 0.09 * math.sin(9 * a_ + 0.3 + k_)                     + 0.12 * fbm(math.cos(a_) * 90, math.sin(a_) * 90, 120, 2, 11.0 + k_)
                rr = r / (R * lobes)
                prof = (1 - smooth(0.0, 1.0, rr)) ** 1.25 * (1 - 0.18 * smooth(0.25, 0.55, rr) * (1 - smooth(0.55, 0.8, rr)))
                gully = 1 - 0.16 * abs(math.sin(a_ * 7 + 2 * fbm(x, z, 80, 2, 12.0 + k_))) ** 3 * smooth(0.3, 0.7, rr)
                crag = 0.09 * H * (1 - abs(fbm(x, z, 26, 3, 13.0 + k_))) ** 3 * smooth(0.2, 0.35, rr) * (1 - smooth(0.55, 0.8, rr))
                hill = H * prof * gully + crag + 4 * fbm(x, z, 40, 2, 2.0) * smooth(30, 90, r)
                top = (70 + H) * (1 - smooth(34, 40, r))
                y = max(y, land + hill if r > 38 else max(land + hill, top))
        pr = math.hypot((x - PG[0]) / 1.25, z - PG[1])                       # Parth Galen, a lawn down to the water
        if pr < 130 and z < 0:
            lawn = LAKE - 3 + 0.16 * max(d + 10, 0.0) + 0.02 * max(0.0, -(x - PG[0]) + 40)
            y = y + (min(lawn, y + 6) - y) * (1 - smooth(80, 130, pr))
        return y

    def paint(x, z, y, n):
        v = 0.9 + 0.14 * fbm(x, z, 50, 3, 5.0)
        if n.y < 0.62:
            return ROCKP, mul((0.6, 0.59, 0.57), 0.62 + 0.38 * max(n.y, 0))
        if math.hypot((x - PG[0]) / 1.25, z - PG[1]) < 105 and LAKE - 1 < y < LAKE + 18:
            return GRASSP, mul((1.25, 1.3, 0.72), v)                      # the bright lawn of Parth Galen
        for (cx, cz), R in ((AH, 330.0), (AL, 300.0)):
            if math.hypot(x - cx, z - cz) < R:
                if n.y < 0.6 and y > 70 + 100:                               # crags breaking the woods high up
                    return ROCKP, mul((0.5, 0.5, 0.48), 0.66 + 0.34 * max(n.y, 0))
                return GRASSP, mul((0.46, 0.6, 0.38), v)                  # wooded hill-sides, dark under the trees
        if y < LAKE - 2 and z < 0 or y < RIV + 2:
            return ROCKP, mul((0.6, 0.6, 0.58), v)
        return GRASSP, mul((0.92, 0.96, 0.76), v)
    xs = sorted(set([-800 + 40 * i for i in range(41)] + [-176, -156, -136, -116, 116, 136, 156, 176]))
    zs = sorted(set([-1100 + 40 * i for i in range(41)] + [-14, -6, 6, 14]))
    grid_xy(b, xs, zs, raw, paint, floor=-30.0)
    gy = lambda x, z: raw(x, z) + LIFT
    # the water: the lake above the falls, the river below; edges hidden by the banks, closed at the ends
    WC = (0.3, 0.55, 0.72)
    b.face([(-330, LAKE, -1100), (330, LAKE, -1100), (330, LAKE, -4), (-330, LAKE, -4)], PAINT, WC, d=(0, 1, 0))
    b.face([(-170, RIV, -8), (170, RIV, -8), (170, RIV, 500), (-170, RIV, 500)], PAINT, mul(WC, 0.92), d=(0, 1, 0))
    b.face([(-300, LAKE, -1100), (300, LAKE, -1100), (300, -30, -1100), (-300, -30, -1100)], PAINT, mul(WC, 0.7),
           d=(0, 0, -1))
    b.face([(-140, RIV, 500), (140, RIV, 500), (140, -30, 500), (-140, -30, 500)], PAINT, mul(WC, 0.7), d=(0, 0, 1))
    # Rauros: the river pouring over its lip in a broad cascade, foam and spray below
    for k in range(5):
        x = -128 + k * 64
        fall(b, (x, LAKE + 0.4, -4), RIV + 0.5, 52, (0, 1), col=(0.86, 0.93, 1.0))
    for k in range(4):
        x = -96 + k * 64
        cone(b, x, -6, 7, RIV, LAKE + 4, 5, ROCKP, (0.62, 0.6, 0.58))
    for k, (x, z, r) in enumerate(((-70, 34, 30), (10, 40, 36), (88, 30, 28), (-20, 70, 22), (56, 74, 20))):
        ico(b, (x, RIV + r * 0.35, z), r, PAINT, (0.95, 0.97, 1.0), squash=(1.3, 0.55, 1.0), jitter=0.08)
    for k in range(12):                                                  # foam and eddies below the falls
        z = 70 + k * 30 + rng.uniform(-8, 8)
        x = xc(z) + rng.uniform(-60, 60) * (1 - k / 16)
        r = rng.uniform(9, 16) * (1.2 - k / 14)
        pts = [(x + r * math.cos(a) * rng.uniform(0.7, 1.3) * 1.6, z + r * math.sin(a) * rng.uniform(0.7, 1.2))
               for a in [math.tau * q / 7 for q in range(7)]]
        b.face([(px, RIV + 0.3, pz) for px, pz in pts], PAINT, (0.92, 0.95, 0.98), d=(0, 1, 0))
    # Tol Brandir: a tall island-rock, sheer-sided, trees in its clefts, a spire on its crown
    tiers = [(LAKE - 6, LAKE + 58, 1.0, 0.94, (0, 0)), (LAKE + 58, LAKE + 112, 0.84, 0.78, (6, -8)),
             (LAKE + 112, LAKE + 160, 0.68, 0.6, (-4, -12)), (LAKE + 160, LAKE + 196, 0.5, 0.42, (2, -6))]
    base = [(TB[0] + 62 * math.cos(a) * (1 + rng.uniform(-0.2, 0.2)), TB[1] + 104 * math.sin(a) * (1 + rng.uniform(-0.15, 0.15)))
            for a in [math.tau * k / 14 for k in range(14)]]
    for k, (y0, y1, s0, s1, (ox, oz)) in enumerate(tiers):
        p0 = [(TB[0] + ox + (x - TB[0]) * s0, TB[1] + oz + (z - TB[1]) * s0) for x, z in base]
        p1 = [(TB[0] + ox + (x - TB[0]) * s1 + rng.uniform(-4, 4), TB[1] + oz + (z - TB[1]) * s1 + rng.uniform(-4, 4))
              for x, z in base]
        frustum(b, p0, p1, y0, y1, ROCKP, (0.78, 0.76, 0.73), top_col=(0.5, 0.66, 0.4))
        for q in range(5 if k < 3 else 2):
            i = rng.randrange(14)
            px, pz = p1[i]
            px, pz = TB[0] + (px - TB[0]) * 0.93, TB[1] + (pz - TB[1]) * 0.93
            pine(b, px, y1, pz, rng.uniform(16, 22), rng.uniform(5, 7), rng.choice(CONIFER))
    spire = [(TB[0] + 2 + (x - TB[0]) * 0.3, TB[1] - 6 + (z - TB[1]) * 0.24) for x, z in base[::2]]
    for i in range(len(spire)):
        a, c = spire[i], spire[(i + 1) % len(spire)]
        b.face([(a[0], LAKE + 194, a[1]), (c[0], LAKE + 194, c[1]), (TB[0] + 5, LAKE + 280, TB[1] - 2)], ROCKP,
               mul((0.82, 0.8, 0.77), 0.85 + 0.15 * math.cos(i * 1.3)), away=(TB[0], LAKE + 210, TB[1] - 6))
    # the hills' crowns: on Amon Hen the paved circle and the high seat on four pillars with its stair;
    # on Amon Lhaw a lesser seat
    W_ = (0.95, 0.94, 0.9)
    for (cx, cz), H, big in ((AH, 196.0, True), (AL, 168.0, False)):
        ty = 70 + H + LIFT
        prism(b, circle(cx, cz, 38, 20), ty - 3, ty + 0.4, WHITE, mul(W_, 0.92))
        ph = 24 if big else 13
        sq = 9.0 if big else 6.5
        for sx in (-1, 1):
            for sz in (-1, 1):
                obox(b, Frame(cx + sx * sq, ty, cz + sz * sq, 0), -2.2, 2.2, 0, ph, -2.2, 2.2, WHITE, W_)
        obox(b, Frame(cx, ty + ph, cz, 0), -sq - 3, sq + 3, 0, 2.4, -sq - 3, sq + 3, WHITE, W_)
        obox(b, Frame(cx, ty + ph + 2.4, cz - sq + 1, 0), -6, 6, 0, 4.4, -2, 2, WHITE, W_)                    # the seat
        obox(b, Frame(cx, ty + ph + 2.4, cz - sq - 1.2, 0), -6.5, 6.5, 0, 12, -1.1, 1.1, WHITE, W_)          # its back
        if big:
            for k in range(12):                                                                             # the stair
                obox(b, Frame(cx, ty, cz + sq + 3 + k * 2.8, 0), -4, 4, 0, ph + 2.4 - (k + 1) * (ph + 2.4) / 12.5,
                     -1.4, 1.4, WHITE, mul(W_, 0.96))
    # the path up from Parth Galen; three grey boats drawn up on its shore
    ribbon(b, [(PG[0] + 30, PG[1] + 20), (-400, -560), (-436, -486), (-452, -436), (AH[0], AH[1] - 38)], 7, raw, PAINT,
           (0.82, 0.76, 0.6), lift=0.6, step=8)
    for k in range(3):
        z = PG[1] - 36 + k * 30
        x = -hw(z) - 2
        obox(b, Frame(x, LAKE - 0.4, z, math.pi / 2 + 0.15 * (k - 1)), -3.4, 3.4, 0, 3.0, -15, 15, PAINT, (0.7, 0.74, 0.76))
    # the North Stair: down the west bank beside the falls to the river below
    for k in range(16):
        z = -36 + k * 6.5
        x = -166 - 4 + (k * 1.2)
        obox(b, Frame(x, 0, z, 0.0), -6, 6, RIV, LAKE + 14 - k * (LAKE + 10 - RIV) / 16, -3.3, 3.3, WHITE, mul(W_, 0.88))
    # woods on the hills and along the shores
    placed = 0
    for _ in range(900):
        if placed >= 165:
            break
        x, z = rng.uniform(-780, 780), rng.uniform(-1080, 480)
        y = raw(x, z)
        nearh = [math.hypot(x - cx, z - cz) for cx, cz in (AH, AL)]
        if min(nearh) < 48 or abs(x - xc(z)) < hw(z) + 30 or math.hypot((x - PG[0]) / 1.25, z - PG[1]) < 100:
            continue
        if min(nearh) > 300 and rng.random() < 0.8:
            continue
        if seg_dist(x, z, [(PG[0] + 30, PG[1] + 20), (-400, -560), (-436, -486), (-452, -436), (AH[0], AH[1] - 38)]) < 12:
            continue
        if rng.random() < 0.5:
            pine(b, x, y + LIFT, z, rng.uniform(26, 36), rng.uniform(8, 11), rng.choice(CONIFER))
        else:
            tree(b, x, y + LIFT, z, rng.uniform(24, 32), rng.uniform(9, 12), rng.choice(GREENS), kind="tall")
        placed += 1
    return b, (1600, 1600), 330


def carrock():
    """Hobbit ch. 7 'Queer Lodgings': the Carrock, a great rock, almost a hill of stone, standing up out
    of the Great River like a last outpost of the mountains; steps cut in its side lead up to a flat top;
    below it a ford of great flat stones crosses the shallow river to the eastern bank, where the land
    runs on towards Beorn's house. The river runs along Z (north -Z, upstream)."""
    b = B(731)
    rng = b.rng
    E, WL = 260.0, 8.5
    bank = lambda z: 150 + 16 * math.sin(z / 70.0) + 8 * math.sin(z / 31.0 + 1.3)   # river half-width
    RC = (-8.0, -10.0)                                                                # the rock's centre

    def rock(x, z):
        r = math.hypot((x - RC[0]) / 1.0, (z - RC[1]) / 1.35)
        prof = 74 * (1 - smooth(46, 68, r)) + 10 * fbm(x, z, 22, 3, 2.0) * (1 - smooth(40, 70, r))
        return WL - 3 + prof if r < 72 else -1e9

    def raw(x, z):
        d = abs(x - 6 * math.sin(z / 90.0)) - bank(z)
        y = WL - 5 + (14 + 3 * fbm(x, z, 40, 3, 1.0) - (WL - 5)) * smooth(-10, 24, d)
        return max(y, rock(x, z))
    ground = faded(raw, -E, E, -E, E, 40)

    def paint(x, z, y, n):
        v = 0.9 + 0.14 * fbm(x, z, 40, 3, 4.0)
        r = math.hypot(x - RC[0], (z - RC[1]) / 1.35)
        if r < 76 and y > WL + 0.5:                                       # (to its foot: the shore colour made pale teeth)
            if n.y > 0.86 and y > WL + 60:
                return GRASSP, mul((0.62, 0.72, 0.46), v)                 # the flat, turfed top
            return ROCKP, mul((0.66, 0.63, 0.6), (0.6 + 0.4 * n.y) * v)
        if y < WL + 0.5:
            return PAINT, mul((0.46, 0.42, 0.34), v)                      # river bed under the water
        if y < WL + 4:
            return PAINT, mul((0.76, 0.72, 0.6), v)                       # pebbly shore
        return GRASSP, mul((0.92, 1.0, 0.78), v)
    field(b, -E, E, -E, E, 44, 44, ground, paint, jitter=0.2)
    # the river surface, closed at the ends
    WC = (0.3, 0.55, 0.72)
    poly = [(bank(z) + 6 * math.sin(z / 90.0) + 4, z) for z in range(-250, 251, 25)]
    poly += [(-bank(z) + 6 * math.sin(z / 90.0) - 4, z) for z in range(250, -251, -25)]
    b.face([(x, WL, z) for x, z in poly], PAINT, WC, d=(0, 1, 0))
    # steps cut in the rock, climbing its eastern side in two legs
    top = ground(*RC)
    leg1 = [(RC[0] + 52, RC[1] + 62), (RC[0] + 44, RC[1] + 18), (RC[0] + 36, RC[1] - 22)]
    leg2 = [(RC[0] + 36, RC[1] - 22), (RC[0] + 18, RC[1] - 14), (RC[0] + 6, RC[1] - 2)]
    for leg, (y0, y1) in ((leg1, (WL + 2, WL + 40)), (leg2, (WL + 40, top - 1))):
        n = 12
        for k in range(n):
            t0, t1 = k / n, (k + 1) / n
            ax, az = leg[0][0] + (leg[-1][0] - leg[0][0]) * t0, leg[0][1] + (leg[-1][1] - leg[0][1]) * t0
            yk = y0 + (y1 - y0) * t0 + LIFT + 1.5
            dx, dz = leg[-1][0] - leg[0][0], leg[-1][1] - leg[0][1]
            L = math.hypot(dx, dz)
            f = Frame(ax, yk, az, math.atan2(dx, dz))
            obox(b, f, -4, 4, -2.5, 0, 0, L / n + 0.6, PAINT, (0.78, 0.74, 0.66))
    # the ford: great flat stones from the foot of the steps to the eastern bank
    for k in range(9):
        x = RC[0] + 62 + k * 14 + rng.uniform(-2, 2)
        z = RC[1] + 66 + 8 * math.sin(k * 0.9) + rng.uniform(-2, 2)
        cyl(b, x, z, rng.uniform(5.5, 7.5), WL - 2, WL + 1.4, 7, ROCKP, (0.74, 0.72, 0.68))
    # alders and willows on the banks, oaks beyond
    placed = 0
    for _ in range(400):
        if placed >= 46:
            break
        x, z = rng.uniform(-E + 10, E - 10), rng.uniform(-E + 10, E - 10)
        d = abs(x - 6 * math.sin(z / 90.0)) - bank(z)
        if d < 18 or math.hypot(x - RC[0], z - RC[1]) < 90:
            continue
        tree(b, x, ground(x, z) + LIFT, z, rng.uniform(12, 18), rng.uniform(4.5, 6.5), rng.choice(GREENS),
             kind=rng.choice(["round", "tall"]))
        placed += 1
    return b, (520, 520), 90


def stone_trolls():
    """Hobbit ch. 2 'Roast Mutton': three great trolls - Bert, Tom and William - sitting round a fire of
    beech logs, roasting mutton on long spits, turned to stone at dawn as they quarrelled; their cave
    near by with a door of stone. FR I-12: still there years later in a clearing on the hill above the
    Road, an old bird's nest behind one's ear. Drawn about ten times life so they read on the map."""
    b = B(732)
    rng = b.rng
    E = 190.0
    FIRE = (0.0, 10.0)
    K = 3.4                                                   # the trolls and their fire, enlarged together

    def raw(x, z):
        y = 2.0 + 1.0 * fbm(x, z, 40, 3, 1.0)
        y += 16 * smooth(-40, -170, z) + 5 * fbm(x, z, 55, 2, 2.0) * smooth(-60, -170, z)   # the hill behind, gentle
        r = math.hypot(x - FIRE[0], z - FIRE[1])
        return y * smooth(110, 150, r) + 2.0 * (1 - smooth(110, 150, r))                     # the level clearing
    ground = faded(raw, -E, E, -E, E, 36)

    def paint(x, z, y, n):
        v = 0.9 + 0.14 * fbm(x, z, 30, 3, 4.0)
        r = math.hypot(x - FIRE[0], z - FIRE[1])
        if r < 12 * K:
            return PAINT, mul((0.17, 0.12, 0.08), v)                        # the old fire's black ring (warm: dark greys read blue)
        if n.y < 0.72:
            return ROCKP, mul((0.62, 0.6, 0.57), (0.6 + 0.4 * n.y) * v)
        if r < 80:
            return GRASSP, mul((0.86, 0.9, 0.66), v)                        # trampled clearing
        return GRASSP, mul((0.74, 0.86, 0.6), v)
    field(b, -E, E, -E, E, 36, 36, ground, paint, jitter=0.25)
    g0 = ground(*FIRE) + LIFT
    STONE = (0.6, 0.6, 0.57)
    LICHEN = (0.55, 0.6, 0.45)

    def troll(cx, cz, yaw, pose, s, seed):
        """A hunched troll of grey stone: legs, body, arms and a lumpy head (all from rough lumps)."""
        f = Frame(cx, g0, cz, yaw)
        col = lambda k: mul(STONE if (seed + k) % 3 else LICHEN, 0.86 + 0.1 * ((seed * 7 + k) % 3))
        crouch = pose == "crouch"
        hip_y = (5.5 if crouch else 9.0) * s
        for side in (-1, 1):                                       # legs: thick, bent at the knee
            knee = f(side * 3.2 * s, (3.6 if crouch else 5.0) * s, 2.6 * s if crouch else 0.6 * s)
            beam(b, f(side * 2.6 * s, hip_y, 0), knee, 2.2 * s, ROCKP, col(side))
            beam(b, knee, f(side * 3.4 * s, 0.4 * s, 1.2 * s), 1.9 * s, ROCKP, col(side + 2))
            ico(b, f(side * 3.4 * s, 0.6 * s, 2.4 * s), 2.0 * s, ROCKP, col(side + 4), squash=(1, 0.5, 1.4))
        body_c = f(0, hip_y + 5.5 * s, (1.8 if crouch else 0.6) * s)
        ico(b, body_c, 6.2 * s, ROCKP, col(5), squash=(1.05, 1.15, 0.85), sub=1, jitter=0.14)
        head = f(0, hip_y + 12.6 * s, (4.2 if crouch else 2.0) * s)
        ico(b, head, 3.1 * s, ROCKP, col(6), squash=(1.0, 0.9, 1.1), sub=1, jitter=0.18)
        ico(b, f(0, hip_y + 12.0 * s, (6.8 if crouch else 4.6) * s), 1.1 * s, ROCKP, col(7))          # nose
        for side in (-1, 1):                                       # long arms
            sh = f(side * 5.2 * s, hip_y + 9.0 * s, 1.0 * s)
            if pose == "reach" and side > 0:
                hand = f(side * 3.0 * s, hip_y + 6.0 * s, 12.0 * s)          # reaching for the spit
            elif pose == "argue":
                hand = f(side * 9.5 * s, hip_y + 13.5 * s, 3.0 * s)          # fists raised in the quarrel
            else:
                hand = f(side * 6.5 * s, hip_y + 1.0 * s, 5.0 * s)
            elbow = f(side * 7.4 * s, hip_y + 5.0 * s, 3.2 * s)
            beam(b, sh, elbow, 1.6 * s, ROCKP, col(side + 8))
            beam(b, elbow, hand, 1.4 * s, ROCKP, col(side + 9))
            ico(b, hand, 1.7 * s, ROCKP, col(side + 10))
        return head
    s = K
    troll(-26 * K, 4, 1.25, "reach", s, 1)                        # Bert, reaching for the spit
    troll(22 * K, -6 * K + 10, -1.05, "argue", s, 2)              # Tom, fists up
    head = troll(4 * K, 34 * K - 20, 3.1, "crouch", s, 3)         # William, crouched by the fire
    # the bird's nest behind William's ear, with a small bird
    ico(b, (head.x + 2.4 * K, head.y + 2.2 * K, head.z - 1.0 * K), 1.4 * K, PAINT, (0.5, 0.38, 0.24), squash=(1, 0.45, 1))
    ico(b, (head.x + 2.4 * K, head.y + 3.0 * K, head.z - 1.0 * K), 0.6 * K, PAINT, (0.3, 0.26, 0.22))
    # the fire: beech logs and the long spits on forked sticks
    for k in range(6):
        a = k * math.tau / 6
        beam(b, (FIRE[0] + 7 * K * math.cos(a), g0 + 0.8 * K, FIRE[1] + 7 * K * math.sin(a)),
             (FIRE[0] + 1.5 * K * math.cos(a), g0 + 2.2 * K, FIRE[1] + 1.5 * K * math.sin(a)), 0.7 * K, PAINT, (0.34, 0.25, 0.18))
    for zz in (-2.0 * K, 2.0 * K):
        for xx in (-10.0 * K, 10.0 * K):
            beam(b, (FIRE[0] + xx, g0, FIRE[1] + zz), (FIRE[0] + xx, g0 + 6.5 * K, FIRE[1] + zz), 0.4 * K, PAINT, (0.38, 0.28, 0.2))
        beam(b, (FIRE[0] - 11 * K, g0 + 6.2 * K, FIRE[1] + zz), (FIRE[0] + 11 * K, g0 + 6.2 * K, FIRE[1] + zz), 0.3 * K, PAINT, (0.3, 0.3, 0.32))
    # the trolls' cave in the hill-side behind, its door of stone standing ajar
    cz = -160.0
    cy = ground(30, cz + 14)
    ico(b, (30, cy + 4, cz - 14), 24, ROCKP, (0.6, 0.58, 0.55), squash=(1.25, 0.85, 0.9), sub=1, jitter=0.16)   # the cave's rock
    obox(b, Frame(30, cy - 2, cz + 6, 0.0), -9, 9, -2, 16, -4, 4, PAINT, (0.07, 0.065, 0.06))
    obox(b, Frame(41, cy - 2, cz + 11, -0.6), -0.5, 8.5, -2, 15, -1.2, 1.2, ROCKP, (0.6, 0.58, 0.55))
    # beeches and oaks round the clearing, thicker up the hill
    placed = 0
    for _ in range(500):
        if placed >= 70:
            break
        x, z = rng.uniform(-E + 8, E - 8), rng.uniform(-E + 8, E - 8)
        if math.hypot(x - FIRE[0], z - FIRE[1]) < 130 or (abs(x - 30) < 26 and abs(z - cz) < 34):
            continue
        tree(b, x, ground(x, z) + LIFT, z, rng.uniform(14, 21), rng.uniform(5, 7.5), rng.choice(GREENS),
             kind=rng.choice(["round", "round", "tall"]))
        placed += 1
    return b, (380, 380), 70


def front_porch():
    """Hobbit ch. 4 'Over Hill and Under Hill': near the top of the High Pass, beside the narrow path, a dry
    cave in the cliff where the company sheltered from the thunder-battle of the stone-giants - the goblins'
    'Front Porch' - with a crack at its back through which the goblins came. A compact cliff face set into
    the mountainside (it faces +Z), the path running along the ledge before it."""
    b = B(733)
    rng = b.rng
    E = 150.0

    def raw(x, z):
        y = 2.0 + 1.2 * fbm(x, z, 30, 3, 1.0)
        # A sheer cliff face just behind the cave (one grid cell: near vertical), its crest falling
        # back towards the edge so the mountain behind it can swallow the rest.
        crest = (54 + 10 * fbm(x, z, 22, 3, 2.0)) * (1 - smooth(-60, -140, z)) * (1 - smooth(60, 130, abs(x)))
        return max(y, crest * smooth(-10, -18, z))
    ground = faded(raw, -E, E, -E, E, 24)

    def paint(x, z, y, n):
        v = 0.88 + 0.16 * fbm(x, z, 30, 3, 4.0)
        # (no path painted of its own: it floated as a pale strip; the High Pass is the map's road, the cairns mark it)
        if n.y < 0.8 or y > 12:
            return ROCKP, mul((0.6, 0.59, 0.58), (0.58 + 0.42 * n.y) * v)
        return GRASSP, mul((0.66, 0.72, 0.56), v)                         # thin mountain turf
    field(b, -E, E, -E, E, 36, 36, ground, paint, jitter=0.15)
    # the cave mouth: a rough arch in a buttress of rock standing out from the cliff, deep reveals, a dim
    # floor, and the crack at its back
    gy = ground(0, 0) + LIFT - 0.4                                          # (its floor on the ledge, not below it)
    ZF, ZB, XW, TOP = -1.6, -8.1, 30.0, gy + 38.0           # (ZB before the field's first cliff row, z = -8.33)
    HH, NS = 25.0, 10
    ys = [gy + HH * k / NS for k in range(NS + 1)]
    ws = [(17.5 + rng.uniform(-1.2, 1.2) * (k > 0 and k < NS)) * math.sqrt(max(0.0, 1 - (k / NS) ** 2.3))
          for k in range(NS + 1)]
    ws[-1] = 0.0
    RC = (0.43, 0.42, 0.41)
    for k in range(NS):                                                     # the buttress's front, around the arch
        y0_, y1_, w0, w1 = ys[k], ys[k + 1], ws[k], ws[k + 1]
        c = mul(RC, 0.9 + 0.08 * math.sin(k * 1.7))
        b.face([(-XW, y0_, ZF), (-w0, y0_, ZF), (-w1, y1_, ZF), (-XW, y1_, ZF)], ROCKP, c, d=(0, 0, 1))
        b.face([(w0, y0_, ZF), (XW, y0_, ZF), (XW, y1_, ZF), (w1, y1_, ZF)], ROCKP, c, d=(0, 0, 1))
        for s in (-1, 1):                                                   # the reveals, shadowed
            b.face([(s * w0, y0_, ZF), (s * w1, y1_, ZF), (s * w1 * 0.86, y1_, ZB), (s * w0 * 0.86, y0_, ZB)],
                   ROCKP, mul(RC, 0.42), to=(0, (y0_ + y1_) / 2, (ZF + ZB) / 2))
    crest = [(-XW, ys[-1]), (-16, TOP - 2), (-6, TOP + 1.5), (4, TOP - 1), (13, TOP + 2), (XW, TOP - 3)]
    pts = [(-XW, ys[-1], ZF)] + [(x, y, ZF) for x, y in crest[1:-1]] + [(XW, crest[-1][1], ZF), (XW, ys[-1], ZF)]
    b.face(pts, ROCKP, mul(RC, 0.96), d=(0, 0, 1))
    for (xa, ya), (xb, yb) in zip(crest[:-1], crest[1:]):                   # its broken top, stepping back
        b.face([(xa, ya, ZF), (xb, yb, ZF), (xb, yb + 2, ZB - 2), (xa, ya + 2, ZB - 2)], ROCKP, mul(RC, 1.06),
               away=(0, gy, ZF - 10))
    for s in (-1, 1):
        yt = crest[0][1] if s < 0 else crest[-1][1]
        b.face([(s * XW, gy - 1, ZF), (s * XW, yt, ZF), (s * XW, yt + 2, ZB - 2), (s * XW, gy - 1, ZB - 2)], ROCKP,
               mul(RC, 0.82), d=(s, 0, 0))
    b.face([(-ws[k] * 0.86, ys[k], ZB) for k in range(NS + 1)] + [(ws[k] * 0.86, ys[k], ZB) for k in range(NS, -1, -1)][1:],
           PAINT, (0.09, 0.08, 0.075), d=(0, 0, 1))                         # the dark within
    b.face([(-17.5, gy + 0.15, ZF), (17.5, gy + 0.15, ZF), (15.0, gy + 0.15, ZB), (-15.0, gy + 0.15, ZB)], PAINT,
           (0.2, 0.18, 0.16), d=(0, 1, 0))                                  # the dry sandy floor
    b.face([(4.2, gy + 0.2, ZB + 0.1), (5.6, gy + 0.2, ZB + 0.1), (5.2, gy + 11, ZB + 0.1), (4.8, gy + 12, ZB + 0.1)],
           PAINT, (0.0, 0.0, 0.0), d=(0, 0, 1))                             # the crack at its back
    for k, x_ in enumerate((-17, -6, 5, 16)):                               # an overhanging brow of broken strata
        ico(b, (x_ * 1.2, gy + HH + 4.5 + 1.2 * (k % 2), ZF - 0.8), 6.0, ROCKP, mul(RC, 1.1 + 0.06 * (k % 2)),
            squash=(1.3, 0.42, 0.8), jitter=0.16)
    for x_, s_ in ((-21, 1.0), (20, 0.9), (-9, 0.8)):                       # fallen blocks by the mouth
        ico(b, (x_, gy + 2.5 * s_, ZF + 4 + rng.uniform(0, 3)), 3.4 * s_, ROCKP, mul(RC, rng.uniform(0.85, 1.0)),
            squash=(1.2, 0.75, 1.0))
    # the path: cairns along it, boulders and scree below
    for x in (-110, -40, 60, 120):
        cone(b, x, 22, 2.4, ground(x, 22) + LIFT, ground(x, 22) + LIFT + 5, 5, ROCKP, (0.7, 0.68, 0.64))
    for k in range(18):
        x, z = rng.uniform(-E + 10, E - 10), rng.uniform(30, E - 10)
        ico(b, (x, ground(x, z) + 1, z), rng.uniform(3, 7), ROCKP, mul((0.62, 0.61, 0.6), rng.uniform(0.85, 1.0)),
            squash=(1, 0.7, 1))
    for k in range(8):
        x, z = rng.uniform(-130, 130), rng.uniform(60, 140)
        pine(b, x, ground(x, z) + LIFT, z, rng.uniform(10, 14), rng.uniform(3.5, 5), rng.choice(CONIFER))
    return b, (300, 300), 80


# ============================================================ new pieces (C3): crossings, towers and gates
def cross_roads():
    """TT IV-7 'Journey to the Cross-roads': where the road from Osgiliath to Minas Morgul crosses the road
    running south from the Black Gate, a ring of great ancient trees open to the sky. At the crossing sits
    the huge figure of a king of old, defaced by Orcs: his head knocked off and a round rough-hewn stone set
    in its place, daubed with a leering face and one large red eye; the king's head lies by the roadside,
    crowned with a trailing plant of small white and yellow flowers. Drawn several times life. Original design."""
    b = B(741)
    rng = b.rng
    E, R = 170.0, 98.0

    def raw(x, z):
        return 1.2 + 1.0 * fbm(x, z, 50, 3, 2.0)
    ground = faded(raw, -E, E, -E, E, 30)

    def paint(x, z, y, n):
        v = 0.9 + 0.14 * fbm(x, z, 30, 3, 4.0)
        return GRASSP, mul((0.78, 0.86, 0.6), v)
    field(b, -E, E, -E, E, 40, 40, ground, paint)
    ROAD = (0.6, 0.54, 0.44)
    ribbon(b, [(3 * math.sin(z / 55), z) for z in range(-int(E) + 8, int(E) - 7, 10)], 15, ground, PAINT, ROAD)
    ribbon(b, [(x, 3 * math.sin(x / 65)) for x in range(-int(E) + 8, int(E) - 7, 10)], 15, ground, PAINT, ROAD, lift=0.7)
    # the ring of great trees, their crowns meeting overhead, gaps where the roads pass
    for k in range(34):
        a = math.tau * k / 34 + rng.uniform(-0.04, 0.04)
        if min(abs(math.sin(a)), abs(math.cos(a))) < 0.13:
            continue
        x, z = R * math.sin(a), R * math.cos(a)
        tree(b, x, ground(x, z) + LIFT, z, rng.uniform(56, 70), rng.uniform(14, 18), rng.choice(GREENS + CONIFER[:1]))
    # the seated king, by the crossing, looking toward it
    sx, sz = -36.0, -34.0
    K = 1.8
    STONE_C = (0.66, 0.64, 0.6)
    f = Frame(sx, ground(sx, sz) + LIFT, sz, math.atan2(-sx, -sz))
    obox(b, f, -9 * K, 9 * K, 0, 3 * K, -8 * K, 9 * K, ROCKP, mul(STONE_C, 0.85))            # plinth
    obox(b, f, -7 * K, 7 * K, 3 * K, 9 * K, -6 * K, 4 * K, ROCKP, STONE_C)                    # seat
    obox(b, f, -7 * K, 7 * K, 9 * K, 21 * K, -6 * K, -3.5 * K, ROCKP, mul(STONE_C, 0.92))       # throne back
    for s in (-1, 1):
        obox(b, f, s * 1.2 * K, s * 5.2 * K, 9 * K, 12 * K, -2 * K, 7 * K, ROCKP, STONE_C)      # thighs
        obox(b, f, s * 1.4 * K, s * 5.0 * K, 3 * K, 9 * K, 4.5 * K, 7.5 * K, ROCKP, STONE_C)    # shins
        obox(b, f, s * 1.2 * K, s * 5.2 * K, 3 * K, 4.4 * K, 6 * K, 10 * K, ROCKP, mul(STONE_C, 0.95))   # feet
        obox(b, f, s * 5.4 * K, s * 7.4 * K, 12 * K, 14 * K, -3 * K, 7 * K, ROCKP, mul(STONE_C, 0.96))  # forearms on the knees
        obox(b, f, s * 5.6 * K, s * 7.6 * K, 14 * K, 23 * K, -3.5 * K, -0.5 * K, ROCKP, mul(STONE_C, 0.9))  # upper arms
    obox(b, f, -5.4 * K, 5.4 * K, 12 * K, 23 * K, -4.2 * K, 1.2 * K, ROCKP, STONE_C)             # body
    obox(b, f, -6.8 * K, 6.8 * K, 22 * K, 25 * K, -4.2 * K, 1.2 * K, ROCKP, mul(STONE_C, 1.04))  # shoulders
    hc = f(0, 28.5 * K, -1.4 * K)                                                              # the Orcs' head-stone
    ico(b, hc, 3.6 * K, ROCKP, (0.5, 0.48, 0.44), squash=(1.05, 0.95, 1.0), sub=1, jitter=0.2)
    obox(b, Frame(*f(1.2 * K, 29.2 * K, 2.0 * K), math.atan2(-sx, -sz)), -0.9 * K, 0.9 * K, -0.9 * K, 0.9 * K, 0, 0.6 * K,
         PAINT, (0.85, 0.08, 0.05))                                                           # one large red eye
    obox(b, Frame(*f(0, 26.6 * K, 2.2 * K), math.atan2(-sx, -sz)), -2.2 * K, 2.2 * K, -0.3 * K, 0.3 * K, 0, 0.4 * K,
         PAINT, (0.92, 0.9, 0.86))                                                            # the daubed grin
    # the king's own head, rolled aside, crowned with white and yellow flowers
    kh = f(12 * K, 3.4 * K, 9 * K)
    ico(b, kh, 3.2 * K, ROCKP, STONE_C, squash=(1, 0.92, 1.05), sub=1, jitter=0.1)
    for q in range(16):
        a = math.tau * q / 16
        ico(b, (kh.x + 3.0 * K * math.cos(a), kh.y + 2.0 * K + 0.4 * K * math.sin(3 * a), kh.z + 3.0 * K * math.sin(a)),
            0.75 * K, PAINT, (0.97, 0.96, 0.9) if q % 2 else (0.95, 0.82, 0.2))
    # the Ithilien wood beyond the ring
    for _ in range(160):
        x, z = rng.uniform(-E + 10, E - 10), rng.uniform(-E + 10, E - 10)
        r = math.hypot(x, z)
        if r < R + 22 or min(abs(x), abs(z)) < 14:
            continue
        tree(b, x, ground(x, z) + LIFT, z, rng.uniform(16, 24), rng.uniform(6, 8), rng.choice(GREENS),
             kind=rng.choice(["round", "round", "cone"]))
    return b, (340, 340), 120


def henneth_annun():
    """TT IV-5 'The Window on the West': in the wooded hills of North Ithilien a stream falls over a rocky
    lip in a thin curtain before a wide cave; through the water the setting sun shines as through a window
    of the West. A basin below; the stream runs on westward among the trees. The face looks west (+Z).
    Original design."""
    b = B(742)
    rng = b.rng
    E, CZ = 170.0, -18.0
    WATER = (0.32, 0.52, 0.62)

    def sx(z):
        return 6 * math.sin(z / 30)

    def raw(x, z):
        # a wooded hill whose face is steep only over the cave; its sides and back fall away gently
        ax = abs(x)                                              # the cliff only over the cave; gentle wooded sides
        behind = smooth(CZ + 6 + 0.15 * ax, CZ - 30 - 0.9 * ax, z) * (1 - smooth(60, 165, ax)) * smooth(-E + 10, -E + 120, z)
        y = 3 + 66 * behind + 14 * fbm(x, z, 60, 3, 2.0) * behind + 2 * fbm(x, z, 40, 3, 3.0)
        d = abs(x - sx(z))
        y -= 8 * (1 - smooth(5, 13, d)) * smooth(CZ - 8, CZ - 30, z)             # the stream's bed above
        y -= 0.8 * (1 - smooth(6, 18, d)) * smooth(CZ + 24, CZ + 60, z)          # and below (shallow: its banks
        y -= 1.6 * (1 - smooth(12, 30, math.hypot(x, z - (CZ + 24))))            # stay flat, the map's ground) the basin
        return y
    ground = faded(raw, -E, E, -E, E, 34)

    def paint(x, z, y, n):
        v = 0.9 + 0.14 * fbm(x, z, 30, 3, 4.0)
        if n.y < 0.72:
            return ROCKP, mul((0.5, 0.46, 0.4), (0.62 + 0.38 * n.y) * v)
        return GRASSP, mul((0.56, 0.7, 0.44), v)                    # (a wooded hill: under the trees, not pale downs)
    field(b, -E, E, -E, E, 52, 52, ground, paint, jitter=0.2)
    gy = ground(0, CZ + 14) + LIFT
    obox(b, Frame(0, gy - 2, CZ - 2, 0), -17, 17, 0, 24, -8, 2, PAINT, (0.05, 0.05, 0.06))   # the cave mouth
    top = ground(0, CZ - 12) + LIFT
    # the thin curtain of falling water: strands with the dark cave showing between them (the Window)
    bot = ground(0, CZ + 20) + LIFT
    u = -15.0
    while u < 15.0:
        w = rng.uniform(0.7, 2.8) * (1 - 0.5 * smooth(9, 15, abs(u)))        # thinner strands toward the edges
        col = mul((0.76, 0.85, 0.9), rng.uniform(0.92, 1.1))
        t0 = rng.uniform(0, 4) * smooth(6, 14, abs(u))                       # the lip is uneven
        pts = []
        for m_ in range(4):
            tt = m_ / 3
            pts.append((u * (1 + 0.15 * tt), top - t0 + (bot - top + t0) * tt, CZ - 3 + 2 + 7 * tt * (1 - tt) + 3 * tt))
        u += w + rng.uniform(0.6, 2.4)
        for (ux, uy, uz), (vx, vy, vz) in zip(pts[:-1], pts[1:]):
            b.face([(ux - w / 2, uy, uz), (ux + w / 2, uy, uz), (vx + w / 2, vy, vz), (vx - w / 2, vy, vz)], PAINT, col, d=(0, 0, 1))
    wy = ground(0, CZ + 24) + LIFT + 1.2
    # the basin: a rough-edged pool, not a disc
    pool = []
    for k in range(24):
        a = math.tau * k / 24
        r = 17 * (1 + 0.16 * math.sin(3 * a + 1.0) + 0.1 * math.sin(5 * a + 2.3) + 0.06 * math.sin(7 * a + 0.4))
        pool.append((r * math.sin(a), CZ + 24 + 1.25 * r * math.cos(a)))
    b.face([(x, wy, z) for x, z in pool], PAINT, WATER, d=(0, 1, 0))
    # the stream on westward among the trees, narrowing and ending before the plate's edge (no ragged fade)
    for (z0, z1, w) in ((CZ + 40, 72, 6.0), (72, 92, 4.6), (92, 106, 3.2), (106, 116, 1.8)):
        ribbon(b, [(sx(z), z) for z in range(int(z0), int(z1) + 1, 4)], w, ground, PAINT, WATER, lift=1.6, step=4)
    ribbon(b, [(sx(z), z) for z in range(-int(E) + 12, int(CZ - 8), 12)], 5, ground, PAINT, WATER, lift=1.6, step=4)
    # grey crags breaking out of the wooded hill (the rocky lip runs on a little either side of the falls)
    for _ in range(26):
        x, z = rng.uniform(-120, 120), rng.uniform(CZ - 90, CZ - 6)
        if abs(x) < 24 and z > CZ - 30:
            continue
        y = ground(x, z)
        if y < 20:
            continue
        ico(b, (x, y + 1, z), rng.uniform(6, 13), ROCKP, mul((0.34, 0.32, 0.29), rng.uniform(0.85, 1.1)),
            squash=(rng.uniform(0.8, 1.4), rng.uniform(0.6, 1.1), rng.uniform(0.8, 1.4)), sub=1, jitter=0.18)
    # the woods of Ithilien: at the map's trees' size (at life size they read as shrubs beside the map's woods)
    spots = []
    for _ in range(500):
        x, z = rng.uniform(-E + 10, E - 10), rng.uniform(-E + 10, E - 10)
        if abs(x - sx(z)) < 20 or (abs(x) < 46 and CZ - 34 < z < CZ + 54):
            continue
        if any(math.hypot(x - px, z - pz) < 19 for px, pz in spots):
            continue
        spots.append((x, z))
        tree(b, x, ground(x, z) + LIFT, z, rng.uniform(22, 32), rng.uniform(7.5, 11), rng.choice(GREENS + CONIFER),
             kind=rng.choice(["round", "round", "cone", "cone", "tall"]))
    return b, (340, 340), 80


def _elf_tower(b, x, z, y, h, r, W, glow_band=False):
    """A slender white Elf-tower: a stepped foot, a shaft flaring at the base and tapering upward, a corbelled
    gallery with a light railing, an upper chamber with a ring of lit windows, and a needle spire."""
    g0, g1 = 0.78 * h, 0.82 * h
    prof = [(r * 2.0, 0), (r * 2.0, 2.4), (r * 1.7, 2.4), (r * 1.7, 4.8), (r * 1.3, 4.8), (r * 1.08, 0.1 * h),
            (r * 0.96, 0.4 * h), (r * 0.84, g0), (r * 1.3, g1), (r * 1.3, g1 + 1.0), (r * 0.72, g1 + 1.0),
            (r * 0.72, 0.95 * h), (r * 1.12, 0.95 * h), (r * 1.12, 0.965 * h), (r * 0.62, 1.04 * h), (r * 0.2, 1.13 * h),
            (0, 1.15 * h)]
    revolve(b, x, y, z, prof, 16, WHITE, W)
    beam(b, (x, y + 1.14 * h, z), (x, y + 1.22 * h, z), 0.25, WHITE, mul(W, 1.02))         # finial
    gy = y + g1 + 1.0
    n = 16
    pts = [(x + r * 1.22 * math.cos(math.tau * k / n), z + r * 1.22 * math.sin(math.tau * k / n)) for k in range(n)]
    for k in range(n):                                                                    # the gallery railing
        (ax, az), (bx, bz) = pts[k], pts[(k + 1) % n]
        beam(b, (ax, gy, az), (ax, gy + 2.2, az), 0.18, WHITE, mul(W, 0.95))
        beam(b, (ax, gy + 2.2, az), (bx, gy + 2.2, bz), 0.2, WHITE, W)

    def rad(f):                                                                           # shaft radius at height f*h
        pr = [(0.1, 1.08), (0.4, 0.96), (0.78, 0.84)]
        for (fa, ra), (fb, rb) in zip(pr[:-1], pr[1:]):
            if fa <= f <= fb:
                return r * (ra + (rb - ra) * (f - fa) / (fb - fa))
        return r * 0.84
    for row, f in enumerate((0.22, 0.42, 0.62)):                                          # slit windows, staggered
        for k in range(3):
            a0 = math.tau * (k / 3 + row * 0.17)
            rr = rad(f) + 0.08
            wa, wb = a0 - 0.07, a0 + 0.07
            y0_, y1_ = y + f * h, y + f * h + 0.07 * h
            b.face([(x + rr * math.cos(wa), y0_, z + rr * math.sin(wa)), (x + rr * math.cos(wb), y0_, z + rr * math.sin(wb)),
                    (x + rr * math.cos(wb), y1_, z + rr * math.sin(wb)), (x + rr * math.cos(wa), y1_, z + rr * math.sin(wa))],
                   PAINT, (0.98, 0.86, 0.5), away=(x, (y0_ + y1_) / 2, z))
    nw = 8 if glow_band else 4                                                            # the high chamber's windows
    for k in range(nw):
        a0 = math.tau * k / nw + 0.2
        rr = r * 0.72 + 0.08
        wa, wb = a0 - 0.16, a0 + 0.16
        y0_, y1_ = y + (g1 + 1.0) + 0.25 * (0.95 * h - g1 - 1.0), y + 0.95 * h - 0.25 * (0.95 * h - g1 - 1.0)
        b.face([(x + rr * math.cos(wa), y0_, z + rr * math.sin(wa)), (x + rr * math.cos(wb), y0_, z + rr * math.sin(wb)),
                (x + rr * math.cos(wb), y1_, z + rr * math.sin(wb)), (x + rr * math.cos(wa), y1_, z + rr * math.sin(wa))],
               PAINT, (0.98, 0.86, 0.5), away=(x, (y0_ + y1_) / 2, z))


def white_towers():
    """FR Prologue and 'The Grey Havens': the three white Elf-towers on the Tower Hills (Emyn Beraid),
    west of the Shire; from the tallest, Elostirion, the westernmost, the Sea could be seen, and the
    palantir was kept there. Three green knolls along a ridge, a tower on each, a path climbing between
    them. Original design."""
    b = B(743)
    rng = b.rng
    E = 190.0
    KN = ((-80, -6, 56, 42), (0, 2, 42, 38), (80, 10, 34, 36))                         # x, z, height, radius

    def raw(x, z):
        ridge = 14 * math.exp(-((z - 0.1 * x) / 46) ** 2) * (1 - smooth(100, 170, abs(x)))
        hills = max(h_ * math.exp(-((x - kx) ** 2 + (z - kz) ** 2) / (2 * r_ * r_)) for kx, kz, h_, r_ in KN)
        return 2 + max(ridge, hills) + 0.6 * min(ridge, hills) * 0.3 + 4 * fbm(x, z, 40, 3, 2.0)
    ground = faded(raw, -E, E, -E, E, 44)

    def paint(x, z, y, n):
        v = 0.9 + 0.14 * fbm(x, z, 30, 3, 4.0)
        if n.y < 0.6 + 0.1 * fbm(x, z, 22, 2, 5.0):
            return ROCKP, mul((0.7, 0.68, 0.62), (0.64 + 0.36 * n.y) * v)
        return GRASSP, mul((0.8, 0.88, 0.62), v)
    field(b, -E, E, -E, E, 56, 56, ground, paint, jitter=0.2)
    W = (0.97, 0.97, 0.95)
    for i, (x, z, h, r) in enumerate(((-80, -6, 118, 7.2), (0, 2, 92, 6.2), (80, 10, 82, 5.8))):  # Elostirion first
        y = min(ground(x + dx, z + dz) for dx in (-r * 2, 0, r * 2) for dz in (-r * 2, 0, r * 2)) + LIFT - 1.0
        _elf_tower(b, x, z, y, h, r, W, glow_band=(i == 0))
    PATH = (0.64, 0.58, 0.46)
    ribbon(b, [(30, -175), (24, -120), (8, -70), (2, -26), (0, -10)], 5, ground, PAINT, PATH, step=5)
    ribbon(b, [(-12, 0), (-40, -10), (-62, -12), (-72, -8)], 4, ground, PAINT, PATH, step=5)
    ribbon(b, [(12, 2), (40, 4), (62, 8), (72, 9)], 4, ground, PAINT, PATH, step=5)
    for _ in range(140):
        x, z = rng.uniform(-E + 12, E - 12), rng.uniform(-E + 12, E - 12)
        if raw(x, z) > 16 or rng.random() < 0.35:
            continue
        tree(b, x, ground(x, z) + LIFT, z, rng.uniform(13, 19), rng.uniform(5, 7), rng.choice(GREENS))
    return b, (380, 380), 140


def fords_of_isen():
    """TT III-8 'The Road to Isengard' and UT 'The Battles of the Fords of Isen': the Isen runs wide and
    shallow over stones at the Fords, an eyot in the midst; on the eyot a mound ringed with stones and
    set about with many spears, where the Riders who fell there were laid. The roads come down from both
    banks. The river runs along +Z. Original design."""
    b = B(744)
    rng = b.rng
    E = 180.0
    WATER = (0.33, 0.52, 0.62)

    EX = 74.0                                                                         # the eyot's centre, off the river line

    def raw(x, z):
        # (no banks of its own: the river bends at the Fords, and the map's own valley and meadow lie about them)
        # the eyot, drawn large to read, beside the map's river line (its one ribbon cannot part round it)
        return max(1.2, 1.6 + 7 * (1 - smooth(32, 62, math.hypot(x - EX, z / 1.4))))
    ground = faded(raw, -E, E, -E, E, 30)

    def paint(x, z, y, n):
        v = 0.9 + 0.14 * fbm(x, z, 30, 3, 4.0)
        return GRASSP, mul((0.8, 0.88, 0.62), v)
    field(b, -E, E, -E, E, 44, 44, ground, paint)
    wy = 1.2 + LIFT + 1.0
    for z0 in range(-int(E) + 10, int(E) - 10, 20):                                  # the water, round the eyot
        for side in (-1, 1):
            x_in = 0 if abs(z0 + 10) > 58 else side * 30 * math.sqrt(max(0.0, 1 - ((z0 + 10) / 58) ** 2))
            xa, xb = sorted((x_in, side * 56))
            b.face([(xa, wy, z0), (xb, wy, z0), (xb, wy, z0 + 20), (xa, wy, z0 + 20)], PAINT, WATER, d=(0, 1, 0))
    # (the roads down to the Fords are the map's own)
    # the mound on the eyot, ringed with stones and set about with many spears
    my = ground(EX, 0) + LIFT
    K = 2.6                                                                           # (drawn large, to read)
    ico(b, (EX, my + 1.0 * K, 0), 13 * K, GRASSP, (0.68, 0.8, 0.52), squash=(1, 0.55, 1), sub=1, jitter=0.05)
    for q in range(20):
        a = math.tau * q / 20
        obox(b, Frame(EX + 16.5 * K * math.cos(a), my - 0.5, 16.5 * K * math.sin(a), a), -1.6 * K, 1.6 * K, 0, 2.4 * K, -1.2 * K, 1.2 * K,
             ROCKP, (0.72, 0.7, 0.66))
    for q in range(30):
        a = math.tau * q / 30 + 0.1
        rr = (9.5 + (q % 3) * 1.6) * K
        x, z = rr * math.cos(a), rr * math.sin(a)
        y0 = my + K * (1.0 + 5.5 * (1 - (rr / (13 * K)) ** 2) * 0.55)
        beam(b, (EX + x, y0, z), (EX + x * 1.08, y0 + 11 * K, z * 1.08), 0.28 * K, PAINT, (0.36, 0.28, 0.2))
        beam(b, (EX + x * 1.08, y0 + 11 * K, z * 1.08), (EX + x * 1.1, y0 + 12.8 * K, z * 1.1), 0.36 * K, PAINT, (0.82, 0.82, 0.86))
    return b, (360, 360), 30


def _sloped_wall(b, xa, ya, xb, yb, z, thick, h, mat, col):
    """A thin wall whose foot runs straight from (xa, ya) to (xb, yb) at depth z, h high (ramp parapets)."""
    z0, z1 = z - thick / 2, z + thick / 2
    for zz, s in ((z0, -1), (z1, 1)):
        b.face([(xa, ya, zz), (xb, yb, zz), (xb, yb + h, zz), (xa, ya + h, zz)], mat, mul(col, 0.94), d=(0, 0, s))
    b.face([(xa, ya + h, z0), (xb, yb + h, z0), (xb, yb + h, z1), (xa, ya + h, z1)], mat, mul(col, 1.08), d=(0, 1, 0))
    for x, y, s in ((xa, ya, -1 if xa < xb else 1), (xb, yb, 1 if xa < xb else -1)):
        b.face([(x, y, z0), (x, y + h, z0), (x, y + h, z1), (x, y, z1)], mat, col, d=(s, 0, 0))


def _arched_bridge(b, x0, x1, deck_y, spring_y, piers, width, stone, col, road=None, refuges=True):
    """A stone bridge along X from x0 to x1: smooth spandrel walls over round arches, a ring of voussoirs
    round each arch, pointed cutwaters with refuges above them, a string course and coped parapets."""
    f = Frame(0, 0, 0, 0)
    hw, PH = width / 2, 3.2
    base = spring_y - 16
    under = deck_y - 2.4
    sup = [x0] + list(piers) + [x1]
    spans = []
    for a, c in zip(sup[:-1], sup[1:]):
        xa, xb = a + (PH if a in piers else 0), c - (PH if c in piers else 0)
        spans.append((xa, xb, (xb - xa) / 2, (xa + xb) / 2, min((xb - xa) / 2, under - spring_y)))
    for xa, xb, half, xm, rise in spans:
        n = max(12, int((xb - xa) / 1.6))
        us = [xa + (xb - xa) * k / n for k in range(n + 1)]
        so = [spring_y + rise * math.sqrt(max(0.0, 1 - ((u - xm) / half) ** 2)) for u in us]
        for k in range(n):
            u0, u1, s0, s1 = us[k], us[k + 1], so[k], so[k + 1]
            for s in (-1, 1):                                            # spandrel faces
                b.face([(u0, s0, s * hw), (u1, s1, s * hw), (u1, deck_y, s * hw), (u0, deck_y, s * hw)],
                       stone, col, d=(0, 0, s))
            b.face([(u0, s0, -hw), (u1, s1, -hw), (u1, s1, hw), (u0, s0, hw)], stone, mul(col, 0.7),
                   to=(xm, spring_y, 0))                                 # the arch's shadowed barrel
        R = 1.9                                                          # voussoir ring, a little proud
        m = max(9, int(math.pi * (half + rise) / 2 / 2.2)) | 1
        for k in range(m):
            t0, t1 = math.pi * k / m, math.pi * (k + 1) / m
            pin = [(xm + half * math.cos(t), spring_y + rise * math.sin(t)) for t in (t0, t1)]
            pout = [(xm + (half + R) * math.cos(t), spring_y + (rise + R) * math.sin(t)) for t in (t0, t1)]
            c = mul(col, 1.1 if k % 2 else 0.98)
            for s in (-1, 1):
                z = s * (hw + 0.3)
                b.face([(pin[0][0], pin[0][1], z), (pin[1][0], pin[1][1], z), (pout[1][0], pout[1][1], z),
                        (pout[0][0], pout[0][1], z)], stone, c, d=(0, 0, s))
                b.face([(pout[0][0], pout[0][1], z), (pout[1][0], pout[1][1], z), (pout[1][0], pout[1][1], s * hw),
                        (pout[0][0], pout[0][1], s * hw)], stone, mul(c, 1.05), away=(xm, spring_y, 0))
    for p in piers:                                                      # piers down into the water
        obox(b, f, p - PH, p + PH, base, under, -hw, hw, stone, mul(col, 0.92), top=False)
        for s in (-1, 1):                                                # pointed cutwaters, capped
            nose = s * (hw + 4.6)
            top_y = deck_y - 1.0 if refuges else spring_y + 5
            prism(b, [(p - PH, s * hw), (p + PH, s * hw), (p, nose)], base, top_y, stone, mul(col, 0.88),
                  top=refuges)
            if refuges:                                                  # a refuge in the parapet above
                pts = [(p - PH, s * hw), (p, nose), (p + PH, s * hw)]
                for (ax, az), (bx, bz) in zip(pts[:-1], pts[1:]):
                    b.face([(ax, deck_y - 1.0, az), (bx, deck_y - 1.0, bz), (bx, deck_y + 1.7, bz),
                            (ax, deck_y + 1.7, az)], stone, mul(col, 0.96), away=(p, deck_y, 0))
                    beam(b, (ax, deck_y + 1.95, az), (bx, deck_y + 1.95, bz), 0.6, stone, mul(col, 1.14))
            else:
                cap = s * hw
                for (ax, az), (bx, bz) in (((p - PH, cap), (p, nose)), ((p, nose), (p + PH, cap))):
                    b.face([(ax, top_y, az), (bx, top_y, bz), (p, top_y + 3.4, cap)], stone, mul(col, 1.0),
                           away=(p, top_y, 0))
    for xe, s in ((x0, -1), (x1, 1)):                                    # abutment ends
        b.face([(xe, base, -hw), (xe, base, hw), (xe, deck_y, hw), (xe, deck_y, -hw)], stone, mul(col, 0.9),
               d=(s, 0, 0))
    deck_col = road or mul(col, 0.95)
    b.face([(x0, deck_y, -hw), (x1, deck_y, -hw), (x1, deck_y, hw), (x0, deck_y, hw)], PAINT if road else stone,
           deck_col, d=(0, 1, 0))
    for s in (-1, 1):
        obox(b, f, x0, x1, deck_y - 1.1, deck_y - 0.3, s * hw - 0.2 * s, s * (hw + 0.45), stone, mul(col, 1.06),
             top=True)                                                   # string course
        obox(b, f, x0, x1, deck_y, deck_y + 1.7, s * hw - 1.4 * s, s * hw, stone, mul(col, 1.0))
        obox(b, f, x0 - 0.3, x1 + 0.3, deck_y + 1.7, deck_y + 2.2, s * hw - 1.6 * s, s * (hw + 0.2), stone,
             mul(col, 1.14))                                             # coping


def _bridge_ramp(b, xe, dirn, deck_y, ground_y, length, width, stone, col, road):
    """A sloping approach from a bridge end at xe running `dirn` (+1/-1) along X down to the ground,
    with walled sides, coped parapets and squat newel posts at the foot."""
    xf = xe + dirn * length
    hw = width / 2
    gy = ground_y - 2.0
    for s in (-1, 1):
        b.face([(xe, gy, s * hw), (xf, gy, s * hw), (xf, ground_y + 0.4, s * hw), (xe, deck_y, s * hw)], stone,
               mul(col, 0.92), d=(0, 0, s))
        _sloped_wall(b, xe, deck_y, xf, ground_y + 0.4, s * (hw - 0.7), 1.4, 1.7, stone, col)
        obox(b, Frame(xf, 0, s * (hw - 0.7), 0), -1.4, 1.4, ground_y - 1, ground_y + 3.4, -1.4, 1.4, stone,
             mul(col, 1.06))
        cone(b, xf, s * (hw - 0.7), 1.9, ground_y + 3.4, ground_y + 5.0, 4, stone, mul(col, 1.12))
    b.face([(xe, deck_y, -hw), (xf, ground_y + 0.4, -hw), (xf, ground_y + 0.4, hw), (xe, deck_y, hw)], PAINT,
           road, d=(0, 1, 0))


def last_bridge():
    """FR I-12 'Flight to the Ford': the East Road crosses the Hoarwell (Mitheithel) by the Last Bridge, a
    bridge of three stone arches, the river running in a rocky channel between wooded banks. The river
    runs along +Z. Original design."""
    b = B(745)
    rng = b.rng
    E = 170.0
    WATER = (0.32, 0.5, 0.6)

    def raw(x, z):
        return 1.0 + 22 * smooth(24, 70, abs(x)) + 4 * fbm(x, z, 50, 3, 2.0) * smooth(30, 70, abs(x))
    ground = faded(raw, -E, E, -E, E, 34)

    def paint(x, z, y, n):
        v = 0.9 + 0.14 * fbm(x, z, 30, 3, 4.0)
        if n.y < 0.74:
            return ROCKP, mul((0.62, 0.6, 0.56), (0.62 + 0.38 * n.y) * v)
        return GRASSP, mul((0.76, 0.86, 0.58), v)
    field(b, -E, E, -E, E, 48, 48, ground, paint, jitter=0.2)
    wy = 1.0 + LIFT + 1.2
    b.face([(-26, wy, -E + 8), (26, wy, -E + 8), (26, wy, E - 8), (-26, wy, E - 8)], PAINT, WATER, d=(0, 1, 0))
    deck = ground(70, 0) + LIFT + 1.0
    ROAD = (0.6, 0.53, 0.43)
    _arched_bridge(b, -72, 72, deck, wy + 1.0, (-24, 24), 22, STONE, (0.8, 0.77, 0.72), road=ROAD)
    ribbon(b, [(-E + 8, -10), (-120, -4), (-72, 0)], 10, ground, PAINT, ROAD)
    ribbon(b, [(72, 0), (120, 6), (E - 8, 16)], 10, ground, PAINT, ROAD)
    for _ in range(260):
        x, z = rng.uniform(-E + 10, E - 10), rng.uniform(-E + 10, E - 10)
        if abs(x) < 34 or (abs(z) < 16 and abs(x) < 150):
            continue
        if rng.random() < 0.4:
            continue
        tree(b, x, ground(x, z) + LIFT, z, rng.uniform(13, 20), rng.uniform(5, 7), rng.choice(GREENS + CONIFER),
             kind=rng.choice(["round", "round", "cone"]))
    return b, (340, 340), 40


def brandywine_bridge():
    """FR Prologue: the Bridge of Stonebows over the Brandywine, by which the East Road leaves the Shire:
    a long bridge of five stone arches over the broad slow river, the low green Shire on the west bank.
    The river runs along +Z. Original design."""
    b = B(746)
    rng = b.rng
    E = 180.0
    WATER = (0.33, 0.52, 0.6)

    def raw(x, z):
        return 1.0 + 7 * smooth(46, 90, abs(x)) + 2 * fbm(x, z, 60, 3, 2.0) * smooth(50, 90, abs(x))
    ground = faded(raw, -E, E, -E, E, 34)

    def paint(x, z, y, n):
        v = 0.9 + 0.14 * fbm(x, z, 30, 3, 4.0)
        if abs(x) < 52 and y < 2.6:
            return PAINT, mul((0.5, 0.52, 0.42), v)                                   # muddy margins
        return GRASSP, mul((0.8, 0.9, 0.62), v)
    field(b, -E, E, -E, E, 48, 48, ground, paint)
    wy = 1.0 + LIFT + 1.1
    b.face([(-46, wy, -E + 8), (46, wy, -E + 8), (46, wy, E - 8), (-46, wy, E - 8)], PAINT, WATER, d=(0, 1, 0))
    deck = wy + 22.0                                                                  # drawn high and broad, to read
    ROAD = (0.54, 0.48, 0.39)
    SC = (0.8, 0.76, 0.68)
    _arched_bridge(b, -94, 94, deck, wy + 0.6, (-56, -19, 19, 56), 24, STONE, SC, road=ROAD)
    for s_ in (-1, 1):                                                                # ramps down to the banks
        _bridge_ramp(b, s_ * 94, s_, deck, ground(s_ * 134, 0) + LIFT, 40, 22, STONE, mul(SC, 0.95), ROAD)
    ribbon(b, [(-E + 8, 8), (-150, 3), (-133, 0)], 12, ground, PAINT, ROAD)
    ribbon(b, [(133, 0), (150, -4), (E - 8, -12)], 12, ground, PAINT, ROAD)
    REED = [(0.62, 0.68, 0.36), (0.7, 0.68, 0.42), (0.56, 0.64, 0.32)]
    for side in (-1, 1):                                                              # reed beds at the margins
        for _ in range(34):
            z = rng.uniform(-E + 16, E - 16)
            if abs(z) < 20:
                continue
            x = side * rng.uniform(40, 50)
            for _k in range(rng.randint(3, 5)):
                rx, rz = x + rng.uniform(-2.2, 2.2), z + rng.uniform(-2.2, 2.2)
                cone(b, rx, rz, rng.uniform(0.7, 1.1), wy - 0.2, wy + rng.uniform(3.5, 6.0), 3, PAINT,
                     rng.choice(REED))
    WILLOW = (0.5, 0.62, 0.34)

    def willow(x, z, h):
        y = ground(x, z) + LIFT
        lean = 1.0 if x < 0 else -1.0                                                 # lean out over the water
        top = (x + lean * h * 0.16, y + h * 0.7, z)
        beam(b, (x, y - 1.5, z), top, 0.8, PAINT, (0.36, 0.3, 0.22))
        cx = top[0]
        ico(b, (cx, y + h * 0.8, z), h * 0.3, PAINT, mul(WILLOW, 1.06), squash=(1.0, 0.55, 1.0), jitter=0.14)
        n = 10                                                                        # a fringed weeping skirt
        for ring, (rk, hk) in enumerate(((1.0, 0.0), (0.8, 0.06))):
            for i in range(n):
                a0 = 2 * math.pi * (i + 0.5 * ring) / n
                a1 = a0 + 2 * math.pi / n * 0.94
                am = (a0 + a1) / 2
                r0, r1 = h * 0.3 * rk, h * 0.34 * rk
                hi, lo = y + h * (0.8 - hk), y + h * (rng.uniform(0.16, 0.34) + hk)
                dl = (a1 - a0) * 0.3
                b.face([(cx + r0 * math.sin(a0), hi, z + r0 * math.cos(a0)), (cx + r0 * math.sin(a1), hi, z + r0 * math.cos(a1)),
                        (cx + r1 * math.sin(am + dl), lo, z + r1 * math.cos(am + dl)),
                        (cx + r1 * math.sin(am - dl), lo, z + r1 * math.cos(am - dl))],
                       PAINT, mul(WILLOW, rng.uniform(0.8, 0.98) * (0.9 if ring else 1.0)), away=(cx, hi - h * 0.2, z))
    for x, z in ((-62, -74), (-60, 118), (64, -128), (61, 70), (-66, 42), (66, 140)):
        willow(x, z, rng.uniform(17, 21))
    for _ in range(160):
        x, z = rng.uniform(-E + 10, E - 10), rng.uniform(-E + 10, E - 10)
        if abs(x) < 70 or (abs(z) < 18 and abs(x) < 170):
            continue
        if rng.random() < 0.55:
            continue
        tree(b, x, ground(x, z) + LIFT, z, rng.uniform(11, 17), rng.uniform(4.5, 6.5), rng.choice(GREENS))
    return b, (360, 360), 30


def dimrill_gate():
    """FR II-6 'Lothlorien': the Great Gates of Moria open east onto the Dimrill Dale; the Dimrill Stair
    runs down beside a falling stream; below lies the long oval Mirrormere, Kheled-zaram, with Durin's
    Stone, a broken column, at its head; the stream, the Silverlode, runs on east out of the dale. The gate
    faces +Z. Original design."""
    b = B(747)
    rng = b.rng
    W, Z0, Z1 = 220.0, -220.0, 320.0
    LAKE = (0.16, 0.26, 0.4)
    WATER = (0.32, 0.5, 0.62)

    def face_z(x):                                       # the cliff's foot, ribbed but for the gate's bay
        rib = 6 * abs(math.sin(x / 11.0 + 2 * fbm(x, 0, 40, 2, 3.0))) + 5 * fbm(x, 0, 60, 2, 3.5)
        return -38 - rib * smooth(26, 44, abs(x)) + 0.0016 * x * x

    def raw(x, z):
        # a cliff over the gate, the mountain-side climbing on behind it in crags and tapering at the sides into the
        # map's own mountains (a flat-topped block with sheer sides, it stood in the dale like a box)
        dz = face_z(x) - z
        side = 1 - smooth(60, 205, abs(x)) ** 0.85
        crag = 1 - abs(fbm(x, z, 46, 3, 7.0))
        mtn = side * (86 * smooth(-3, 4, dz) + 110 * smooth(8, 170, dz) + 36 * crag * smooth(10, 50, dz))
        mtn *= smooth(Z0, Z0 + 60, z)
        mtn += 36 * smooth(130, 215, abs(x)) * (1 - smooth(100, 260, z))
        dale = 46 * (1 - smooth(-30, 50, z))                                  # down from the gate, then level
        y = dale + mtn + 6 * fbm(x, z, 40, 3, 2.0)
        lr = math.hypot((x + 10) / 46, (z - 130) / 82)
        return y - 9 * (1 - smooth(0.82, 1.06, lr))
    ground = faded(raw, -W, W, Z0, Z1, 40)

    def paint(x, z, y, n):
        v = 0.9 + 0.14 * fbm(x, z, 30, 3, 4.0)
        if n.y < 0.72:                                   # (dark rock, like the mountains': pale, it read as holes)
            return ROCKP, mul((0.36, 0.35, 0.33), (0.62 + 0.38 * n.y) * v)
        if y > 100:                                      # thin mountain turf and scree above the cliff
            return GRASSP, mul((0.5, 0.54, 0.42), v)
        return GRASSP, mul((0.72, 0.8, 0.56), v)
    field(b, -W, W, Z0, Z1, 72, 72, ground, paint, jitter=0.2)
    # the Great Gates: a dark doorway between pillars under a lintel, cut in the cliff at the dale's head
    gz = -31.0
    gy = ground(0, gz + 19) + LIFT
    f = Frame(0, gy - 2, gz, 0)
    obox(b, f, -26, 26, -2, 48, -6, 0.5, STONE, (0.6, 0.58, 0.55))                   # the dressed bay
    obox(b, f, -14, 14, 0, 32, -10, 1.2, PAINT, (0.04, 0.04, 0.05))                  # the gates stand open, dark
    for s in (-1, 1):
        obox(b, f, s * 14, s * 20, 0, 34, -2, 3, STONE, (0.74, 0.72, 0.68))          # pillars
        obox(b, f, s * 13, s * 21, 34, 37, -2.5, 3.5, STONE, (0.78, 0.76, 0.72))
    obox(b, f, -24, 24, 37, 43, -2, 3.8, STONE, (0.8, 0.78, 0.74))                   # the lintel
    for k, w in enumerate((16, 10, 4)):                                              # a stepped gable over it
        obox(b, f, -w, w, 43 + k * 3.5, 46.5 + k * 3.5, -1.5, 3, STONE, (0.76, 0.74, 0.7))
    # the stream from springs beside the gate, down the stair, through the lake and on east
    sxz = [(24, gz + 12), (26, 10), (22, 46), (-10, 60), (-12, 120), (-6, 200), (4, 260), (8, Z1 - 12)]
    ribbon(b, sxz, 7, ground, PAINT, WATER, step=6)
    for k in range(14):                                                              # the Dimrill Stair
        z = gz + 16 + k * 5.5
        x = 40
        y = ground(x, z) + LIFT
        obox(b, Frame(x, y - 1.2, z, 0), -5, 5, 0, 1.4, -2.6, 2.6, STONE, (0.7, 0.68, 0.64))
    wl = ground(-10, 130) + LIFT + 6.5                                                # the lake fills its basin
    lake = [(-10 + 44 * math.cos(a), 130 + 80 * math.sin(a)) for a in [math.tau * k / 24 for k in range(24)]]
    b.face([(x, wl, z) for x, z in lake], PAINT, LAKE, d=(0, 1, 0))
    dy = ground(-12, 40) + LIFT                                                       # Durin's Stone
    cyl(b, -12, 40, 3.2, dy - 1, dy + 14, 8, STONE, (0.7, 0.68, 0.64))
    obox(b, Frame(-12, dy + 14, 40, 0.5), -2.5, 2.0, 0, 2.5, -2, 2.2, STONE, (0.66, 0.64, 0.6))
    for _ in range(120):
        x, z = rng.uniform(-W + 14, W - 14), rng.uniform(120, Z1 - 14)
        if math.hypot((x + 10) / 52, (z - 130) / 90) < 1.0 or abs(x - 4) < 14:
            continue
        if rng.random() < 0.5:
            continue
        tree(b, x, ground(x, z) + LIFT, z, rng.uniform(12, 18), rng.uniform(4, 6), rng.choice(CONIFER + GREENS[:2]),
             kind=rng.choice(["cone", "cone", "round"]))
    return b, (440, 540), 210


def ford_of_bruinen():
    """FR I-12 'Flight to the Ford': the Road runs down a steep bank to the Ford of Bruinen, the river shallow
    and stony, the far bank steep where the path climbs; and the flood Elrond loosed upon the Black Riders -
    plumed waves like white riders upon white horses with frothing manes, charging down the river. The river
    runs along +Z; the flood comes from upstream (-Z). Original design."""
    b = B(748)
    rng = b.rng
    E = 170.0
    WATER = (0.32, 0.5, 0.62)
    FOAM = (0.97, 0.98, 1.0)

    def raw(x, z):
        bank = smooth(22, 50, abs(x))
        return 1.0 + 26 * bank + 6 * fbm(x, z, 50, 3, 2.0) * bank
    ground = faded(raw, -E, E, -E, E, 34)

    def paint(x, z, y, n):
        v = 0.9 + 0.14 * fbm(x, z, 30, 3, 4.0)
        if n.y < 0.72:
            return ROCKP, mul((0.62, 0.6, 0.56), (0.62 + 0.38 * n.y) * v)
        if abs(x) < 26 and y < 3.5:
            return PAINT, mul((0.56, 0.54, 0.5), v)                             # the stony bed
        return GRASSP, mul((0.76, 0.86, 0.58), v)
    field(b, -E, E, -E, E, 48, 48, ground, paint, jitter=0.2)
    wy = 1.0 + LIFT + 1.1
    b.face([(-24, wy, -E + 8), (24, wy, -E + 8), (24, wy, E - 8), (-24, wy, E - 8)], PAINT, WATER, d=(0, 1, 0))
    ROAD = (0.6, 0.53, 0.43)
    ribbon(b, [(-E + 8, -14), (-80, -8), (-46, -3), (-24, 0)], 9, ground, PAINT, ROAD, step=6)
    ribbon(b, [(24, 0), (46, 4), (80, 10), (E - 8, 22)], 9, ground, PAINT, ROAD, step=6)
    for x in range(-21, 22, 6):                                                   # the stones of the ford
        obox(b, Frame(x, wy - 0.8, rng.uniform(-2, 2), rng.uniform(-0.3, 0.3)), -2.4, 2.4, 0, 1.5, -2.6, 2.6, ROCKP, (0.66, 0.64, 0.6))
    # the flood: a crest of foam, and white horses with plumed manes charging downstream
    for k in range(9):
        x = -20 + k * 5.0
        ico(b, (x, wy + 1.2, -22 + rng.uniform(-2, 2)), 4.2, PAINT, FOAM, squash=(1.0, 0.45, 1.3))
    for k in range(6):
        x, z = -15 + k * 6.0 + rng.uniform(-1, 1), -40 - (k % 2) * 9 + rng.uniform(-2, 2)
        s = 1.0 + 0.15 * (k % 3)
        body = (x, wy + 4.0 * s, z)
        ico(b, body, 3.6 * s, PAINT, FOAM, squash=(0.75, 0.75, 1.5), sub=1, jitter=0.05)
        neck0, head = (x, wy + 6.5 * s, z + 4.0 * s), (x, wy + 10.5 * s, z + 7.5 * s)
        beam(b, neck0, head, 1.4 * s, PAINT, FOAM)
        ico(b, head, 1.8 * s, PAINT, FOAM, squash=(0.8, 0.85, 1.4))
        for q in range(4):                                                        # the frothing mane
            t = q / 3
            ico(b, (x, wy + (6.8 + 4.2 * t) * s + 1.2, z + (3.4 + 3.6 * t) * s - 1.4), 1.3 * s, PAINT, (0.92, 0.95, 1.0))
        for q in range(3):                                                        # spray where the legs would be
            ico(b, (x + rng.uniform(-2, 2), wy + 0.8, z + rng.uniform(-3, 4)), 2.2 * s, PAINT, FOAM, squash=(1, 0.5, 1))
    for _ in range(220):
        x, z = rng.uniform(-E + 10, E - 10), rng.uniform(-E + 10, E - 10)
        if abs(x) < 32 or (abs(z) < 20 and abs(x) < 150):
            continue
        if rng.random() < 0.5:
            continue
        tree(b, x, ground(x, z) + LIFT, z, rng.uniform(13, 20), rng.uniform(4.5, 6.5), rng.choice(CONIFER + GREENS[:2]),
             kind=rng.choice(["cone", "cone", "round"]))
    return b, (340, 340), 40


def shelobs_lair():
    """TT IV-9 'Shelob's Lair': at the head of the long Stairs of Cirith Ungol a great dark hole opens in a
    grey-black cliff - Torech Ungol - breathing a reek of decay; within hang the great webs, grey and thick. Bones lie
    on the ledge before it. The face looks +Z. Original design."""
    b = B(749)
    rng = b.rng
    E = 100.0
    MW, MH = 21.0, 34.0                                   # the mouth's half-width and height

    def raw(x, z):
        # a sheer face rising straight behind the ledge, ribbed and fissured, then the mountain going on up, falling
        # away toward the plate's sides into the map's own slopes
        z = z + 26 * (1 - smooth(MW * 0.75, MW * 1.35, abs(x)))   # (set back behind the mouth: the tunnel runs into a notch)
        face = 78 * smooth(-1, -9, z) + 34 * smooth(-12, -70, z)
        ribs = 10 * abs(math.sin(x / 7.0 + fbm(x, z, 30, 2, 5.0) * 2.5)) * smooth(-2, -10, z) * (1 - smooth(-30, -70, z))
        crag = (face + ribs + 18 * fbm(x, z, 40, 3, 2.0) * smooth(-10, -60, z)) * (1 - smooth(50, 92, abs(x)))
        spurs = 26 * smooth(60, 95, abs(x)) * (1 - smooth(0, 80, z))
        return 5 + crag + spurs + 2.5 * fbm(x, z, 25, 3, 3.0)
    ground = faded(raw, -E, E, -E, E, 22)

    def paint(x, z, y, n):
        # grey-black rock, as dark as the map's own Ephel Duath about it (a pale loaf stood out of the mountainside)
        v = 0.78 + 0.34 * fbm(x, z, 18, 3, 4.0) - 0.22 * max(0.0, fbm(x * 3, z * 0.4, 12, 2, 7.0))   # (mottled, streaked)
        if n.y < 0.74:
            return ROCKP, mul((0.15, 0.145, 0.15), (0.55 + 0.45 * n.y) * v)
        return ROCKP, mul((0.21, 0.2, 0.195), v)
    field(b, -E, E, -E, E, 44, 44, ground, paint, jitter=0.25)
    gy = ground(0, 8) + LIFT
    # the mouth: a ragged arch, the cliff's own stone round it, a deep black throat
    arch_pts = []
    for k in range(15):
        t = math.pi * k / 14
        rr = 1 + 0.1 * math.sin(k * 2.7)
        arch_pts.append((-MW * math.cos(t) * rr, gy + MH * 0.42 + MH * 0.58 * math.sin(t) * rr if 0 < k < 14 else gy - 1))
    ring = [(-MW, gy - 1)] + arch_pts[1:-1] + [(MW, gy - 1)]
    for (x0, y0), (x1, y1) in zip(ring, ring[1:]):        # the jamb and lintel of rock, a deep reveal
        b.face([(x0, y0, -2), (x1, y1, -2), (x1 * 0.86, y1 - (y1 - gy) * 0.08, -26), (x0 * 0.86, y0 - (y0 - gy) * 0.08, -26)],
               ROCKP, (0.12, 0.115, 0.12), away=(0, gy + MH * 0.4, -14))
    b.face([(x * 0.86, y - (y - gy) * 0.08, -26) for x, y in ring], PAINT, (0.004, 0.004, 0.005), d=(0, 0, 1))   # the throat
    b.face([(-MW, gy - 0.6, -2), (MW, gy - 0.6, -2), (MW * 0.86, gy - 0.6, -26), (-MW * 0.86, gy - 0.6, -26)],
           ROCKP, (0.1, 0.095, 0.095), d=(0, 1, 0))
    # the cliff over and about the mouth: a brow of rock jutting out, buttresses either side
    for s_ in (-1, 1):
        for k in range(3):
            x = s_ * (MW + 6 + k * 11)
            h = 60 - k * 12 + rng.uniform(-6, 6)
            ico(b, (x, gy + h * 0.45, -6 - k * 4), 9 + k * 1.5, ROCKP, (0.16, 0.155, 0.16), squash=(0.55, h / 18, 0.7), sub=0, jitter=0.25)
    ico(b, (0, gy + MH + 7, -13), 24, ROCKP, (0.18, 0.175, 0.18), squash=(1.45, 0.5, 0.85), sub=1, jitter=0.2)
    # the webs: thick grey strands from the jambs and the lintel, in fans across the dark
    WEB = (0.62, 0.62, 0.6)
    anchors = [ring[k] for k in range(1, len(ring) - 1, 2)]
    for (ax, ay) in anchors:
        for _ in range(3):
            tx, ty = rng.uniform(-MW * 0.6, MW * 0.6), gy + rng.uniform(4, MH * 0.75)
            beam(b, (ax * 0.95, ay - 1, -3), (tx, ty, -6 - rng.uniform(0, 10)), 0.32, PAINT, mul(WEB, rng.uniform(0.85, 1.1)))
    for k in range(4):                                     # a sagging sheet in the throat
        y = gy + 8 + k * 6
        pts = [(-MW * 0.8 + j * MW * 0.4, y - 3 * math.sin(math.pi * j / 4), -12 - k * 2) for j in range(5)]
        for p0, p1 in zip(pts, pts[1:]):
            beam(b, p0, p1, 0.28, PAINT, WEB)
    for k in range(14):                                    # bones on the ledge
        x, z = rng.uniform(-28, 28), rng.uniform(2, 30)
        y = ground(x, z) + LIFT + 0.3
        a = rng.uniform(0, math.pi)
        beam(b, (x, y, z), (x + 3.4 * math.cos(a), y, z + 3.4 * math.sin(a)), 0.45, PAINT, (0.86, 0.84, 0.76))
    for k in range(3):                                     # and a skull or two
        x, z = rng.uniform(-20, 20), rng.uniform(6, 24)
        ico(b, (x, ground(x, z) + LIFT + 1.2, z), 1.5, PAINT, (0.86, 0.84, 0.76), squash=(1, 0.85, 1.1))
    for k in range(11):                                    # the last of the Stairs
        z, x = 86 - k * 6.5, -40 + k * 2.2
        y = ground(x, z) + LIFT
        obox(b, Frame(x, y - 1.0, z, 0.35), -5, 5, 0, 1.3, -2.5, 2.5, ROCKP, (0.22, 0.21, 0.2))
    return b, (200, 200), 110


def field_of_cormallen():
    """RotK VI-4 'The Field of Cormallen': a wide green field among the woods of North Ithilien near the Anduin,
    where the host of the West was gathered - pavilions in rows, the banners of Gondor, Rohan and Dol Amroth -
    and on a green mound the high seats where the Ring-bearers were honoured. Original design."""
    b = B(750)
    rng = b.rng
    E = 170.0

    def raw(x, z):
        mound = 9 * (1 - smooth(10, 26, math.hypot(x, z + 52)))
        return 1.4 + 1.0 * fbm(x, z, 50, 3, 2.0) + mound
    ground = faded(raw, -E, E, -E, E, 30)

    def paint(x, z, y, n):
        v = 0.9 + 0.14 * fbm(x, z, 30, 3, 4.0)
        return GRASSP, mul((0.8, 0.9, 0.62), v)
    field(b, -E, E, -E, E, 40, 40, ground, paint)
    # pavilions in a horseshoe round the field, opening south (+Z) toward the river
    TENTS = [(0.95, 0.94, 0.9), (0.95, 0.94, 0.9), (0.2, 0.22, 0.25), (0.3, 0.5, 0.3), (0.3, 0.4, 0.62)]
    for ring_r in (88, 108):
        for k in range(22):
            a = math.pi * 0.15 + (math.pi * 1.7) * k / 21                             # from SE round by N to SW
            x, z = ring_r * math.sin(a + math.pi), ring_r * math.cos(a + math.pi)
            ridge_tent(b, x, ground(x, z) + LIFT, z, -a, 9, 12, 7, rng.choice(TENTS))
    # the high seats on the mound
    sy = ground(0, -52) + LIFT
    for x, col in ((-9, (0.96, 0.95, 0.9)), (0, (0.9, 0.78, 0.3)), (9, (0.96, 0.95, 0.9))):
        obox(b, Frame(x, sy, -56, 0), -3, 3, 0, 4, -2.5, 2.5, PAINT, col)
        obox(b, Frame(x, sy, -56, 0), -3, 3, 4, 10, -2.5, -1.5, PAINT, col)
    # the banners: Gondor (the White Tree and seven stars on black), Rohan (a white horse on green), Dol Amroth
    # (a white swan-ship on blue) - simple silhouettes, drawn on both faces of the cloth (u 0..26, v 0..17)
    def star(u, v, r):
        return [(u, v + r), (u + r * 0.8, v), (u, v - r), (u - r * 0.8, v)]
    import_tree = [[(12.3, 2), (13.7, 2), (13.6, 9.6), (12.4, 9.6)],
                   [(12.4, 6.6), (12.9, 7.6), (8.0, 12.0), (7.4, 11.2)], [(13.6, 6.6), (13.1, 7.6), (18.0, 12.0), (18.6, 11.2)],
                   [(12.5, 8.8), (13.0, 9.6), (10.2, 13.6), (9.6, 13.0)], [(13.5, 8.8), (13.0, 9.6), (15.8, 13.6), (16.4, 13.0)],
                   [(12.6, 9.4), (13.4, 9.4), (13.3, 14.0), (12.7, 14.0)]]
    import_tree += [star(13 + 6.4 * math.cos(a_), 9.6 + 6.4 * math.sin(a_), 0.75)
                    for a_ in [math.radians(28 + 124 * k / 6) for k in range(7)]]
    horse = [[(8, 6), (16, 6.3), (17.5, 8), (16, 9.6), (9, 9.6), (7.5, 8)],
             [(7.4, 8.4), (8.8, 9.4), (6.8, 12.2), (5.6, 11.6)], [(5.6, 11.6), (6.8, 12.2), (5.4, 13.0), (3.8, 12.0), (4.0, 11.4)],
             [(8.2, 6.4), (9.0, 6.4), (6.9, 2.6), (6.2, 2.9)], [(9.6, 6.2), (10.4, 6.2), (10.8, 2.2), (10.0, 2.2)],
             [(14.4, 6.3), (15.2, 6.3), (14.0, 2.4), (13.3, 2.5)], [(15.6, 6.5), (16.4, 6.6), (18.2, 3.5), (17.5, 3.2)],
             [(17.2, 8.8), (17.6, 7.8), (20.2, 6.6), (20.4, 7.4)]]
    swan = [[(6, 5), (19, 5), (21, 7.5), (5, 7.5)],
            [(5.6, 7.4), (6.8, 7.5), (6.0, 11.6), (4.8, 11.2)], [(4.8, 11.2), (6.0, 11.6), (7.4, 12.6), (6.6, 13.2), (5.2, 13.0)],
            [(11.5, 8.0), (17.0, 8.0), (16.4, 13.6), (12.0, 13.6)], [(14.0, 7.5), (14.6, 7.5), (14.6, 15.2), (14.0, 15.2)]]
    for x, cloth, marks in ((-40, (0.045, 0.04, 0.034), import_tree), (0, (0.18, 0.42, 0.2), horse),
                            (40, (0.16, 0.26, 0.6), swan)):
        y0 = ground(x, -30) + LIFT
        v0 = y0 + 34
        beam(b, (x, y0, -30), (x, y0 + 53, -30), 0.8, PAINT, (0.4, 0.32, 0.22))
        b.face([(x, v0 + 17, -30), (x + 26, v0 + 17, -30), (x + 26, v0, -30), (x, v0, -30)], PAINT, cloth, d=(0, 0, 1))
        b.face([(x, v0 + 17, -30.05), (x + 26, v0 + 17, -30.05), (x + 26, v0, -30.05), (x, v0, -30.05)], PAINT, cloth,
               d=(0, 0, -1))
        for poly in marks:
            b.face([(x + u, v0 + v, -29.85) for u, v in poly], PAINT, (0.96, 0.96, 0.94), d=(0, 0, 1))
            b.face([(x + 26 - u, v0 + v, -30.2) for u, v in poly], PAINT, (0.96, 0.96, 0.94), d=(0, 0, -1))
    # the woods round about; some culumalda, yellow-flowered
    for _ in range(260):
        x, z = rng.uniform(-E + 10, E - 10), rng.uniform(-E + 10, E - 10)
        if math.hypot(x, z) < 126:
            continue
        if rng.random() < 0.45:
            continue
        crown_c = (0.78, 0.72, 0.26) if rng.random() < 0.18 else rng.choice(GREENS)
        tree(b, x, ground(x, z) + LIFT, z, rng.uniform(15, 22), rng.uniform(5.5, 8), crown_c)
    return b, (340, 340), 50


def rhosgobel():
    """FR II-2, II-3; The Hobbit ch. 7: Rhosgobel, the dwelling of Radagast the Brown near the western eaves of
    Mirkwood. Little is told of it: an original, modest design - a low round house of timber and thatch with a
    smaller store, in a garden ringed by a thorn hedge among great trees, birds on the roof."""
    b = B(751)
    rng = b.rng
    E = 130.0

    def raw(x, z):
        return 1.4 + 1.2 * fbm(x, z, 40, 3, 2.0)
    ground = faded(raw, -E, E, -E, E, 30)

    def paint(x, z, y, n):
        v = 0.9 + 0.14 * fbm(x, z, 30, 3, 4.0)
        if math.hypot(x - 14, z + 18) < 12:
            return PAINT, mul((0.42, 0.33, 0.22), v)                                   # the garden beds
        return GRASSP, mul((0.74, 0.86, 0.56), v)
    field(b, -E, E, -E, E, 32, 32, ground, paint)
    y = ground(0, 0) + LIFT
    cyl(b, 0, 0, 10, y - 1, y + 6.5, 12, TIMBER, (0.6, 0.45, 0.3), top=False)
    cone(b, 0, 0, 13, y + 6.5, y + 17, 12, THATCH, (0.8, 0.68, 0.45))
    obox(b, Frame(0, y, 10, 0), -1.6, 1.6, 0, 4.2, 0, 0.5, PAINT, (0.28, 0.2, 0.14))      # the door
    cyl(b, -22, 8, 5, y - 1, y + 4, 10, TIMBER, (0.56, 0.42, 0.28), top=False)
    cone(b, -22, 8, 6.6, y + 4, y + 10, 10, THATCH, (0.76, 0.64, 0.42))
    for k in range(7):                                                                      # birds on the roofs
        a = rng.uniform(0, math.tau)
        ico(b, (6 * math.cos(a), y + 12 + rng.uniform(-2, 3), 6 * math.sin(a)), 0.9, PAINT, (0.22, 0.2, 0.2), squash=(1.4, 0.8, 0.8))
    for k in range(40):                                                                     # the thorn hedge ring
        a = math.tau * k / 40
        if abs(math.sin(a / 2 - math.pi / 2)) < 0.06:
            continue
        r = 46 + rng.uniform(-2, 2)
        x, z = r * math.sin(a), r * math.cos(a)
        tree(b, x, ground(x, z) + LIFT, z, rng.uniform(5, 7), rng.uniform(3, 4), (0.3, 0.42, 0.22))
    for _ in range(200):
        x, z = rng.uniform(-E + 10, E - 10), rng.uniform(-E + 10, E - 10)
        if math.hypot(x, z) < 60:
            continue
        if rng.random() < 0.4:
            continue
        tree(b, x, ground(x, z) + LIFT, z, rng.uniform(18, 28), rng.uniform(6, 9), rng.choice(GREENS + CONIFER),
             kind=rng.choice(["round", "round", "tall", "cone"]))
    return b, (260, 260), 30


def bucklebury_ferry():
    """FR I-5 'A Conspiracy Unmasked': the Bucklebury Ferry, a flat raft worked across the Brandywine between two
    landing stages with lamps on posts; on the east bank the land of Buckland rises toward Buck Hill. On the far
    (west) stage a Black Rider stands, too late. River along +Z, Buckland on +X. Original design."""
    b = B(752)
    rng = b.rng
    E = 160.0
    WATER = (0.33, 0.52, 0.6)
    TIMB = (0.5, 0.38, 0.26)

    def raw(x, z):
        bank = smooth(44, 80, abs(x))
        rise = 18 * smooth(80, 160, x)                                               # Buckland rising east
        return 1.0 + 6 * bank + rise + 2 * fbm(x, z, 50, 3, 2.0) * bank
    ground = faded(raw, -E, E, -E, E, 30)

    def paint(x, z, y, n):
        v = 0.9 + 0.14 * fbm(x, z, 30, 3, 4.0)
        return GRASSP, mul((0.8, 0.9, 0.62), v)
    field(b, -E, E, -E, E, 40, 40, ground, paint)
    wy = 1.0 + LIFT + 1.0
    b.face([(-44, wy, -E + 8), (44, wy, -E + 8), (44, wy, E - 8), (-44, wy, E - 8)], PAINT, WATER, d=(0, 1, 0))
    PLANK = (0.46, 0.35, 0.24)
    for s in (-1, 1):                                                                # the landing stages, planked
        x0 = s * 46
        f = Frame(x0 - s * 8, wy - 1, 0, 0)
        obox(b, f, -10, 10, 0, 4.4, -14, 14, TIMBER, TIMB)
        for k in range(10):                                                          # the planks across them
            w = -13.5 + 3 * k
            obox(b, f, -9.6, 9.6, 4.4, 4.9, w, w + 2.6, TIMBER, mul(PLANK, 0.92 + 0.08 * (k % 3) / 2))
        for (u, w) in ((-9, -13), (9, -13), (-9, 13), (9, 13), (-9, 0), (9, 0)):   # piles at its corners
            beam(b, f(u, -3, w), f(u, 7, w), 0.8, TIMBER, mul(TIMB, 0.8))
        for zz in (-12, 12):                                                         # the lamps on posts (lit at night)
            px = x0 - s * 16
            beam(b, (px, wy - 2, zz), (px, wy + 16, zz), 0.9, TIMBER, TIMB)
            beam(b, (px, wy + 15.5, zz), (px + s * 2.6, wy + 15.5, zz), 0.4, TIMBER, TIMB)
            obox(b, Frame(px + s * 2.6, wy + 12.2, zz, 0), -1.2, 1.2, 0, 2.8, -1.2, 1.2, PAINT, (0.98, 0.86, 0.5))
            cone(b, px + s * 2.6, zz, 1.7, wy + 15.0, wy + 16.6, 4, PAINT, (0.16, 0.14, 0.12))
    # the raft, mid-stream: a deck of logs, a rail along each side, the ferryman's long pole
    rf = Frame(2, wy - 0.6, 3, 0.05)
    obox(b, rf, -13, 13, 0, 2.6, -10, 10, TIMBER, (0.56, 0.42, 0.28))
    for k in range(7):
        w = -9 + 3 * k
        obox(b, rf, -13.4, 13.4, 2.6, 3.4, w, w + 2.4, TIMBER, mul(PLANK, 0.96 + 0.06 * (k % 2)))
    for zz in (-9, 9):
        for u in (-11, -3.7, 3.7, 11):
            beam(b, rf(u, 3.2, zz), rf(u, 7.4, zz), 0.35, TIMBER, TIMB)
        beam(b, rf(-11, 7.2, zz), rf(11, 7.2, zz), 0.45, TIMBER, TIMB)
    beam(b, rf(10, 3.4, 4), rf(19, 26, 12), 0.35, TIMBER, (0.62, 0.5, 0.34))
    # reeds along both banks, willows leaning over the water
    for k in range(60):
        s_ = rng.choice((-1, 1))
        x, z = s_ * rng.uniform(40, 48), rng.uniform(-E + 12, E - 12)
        if abs(z) < 20:
            continue
        for j in range(3):
            cone(b, x + rng.uniform(-2, 2), z + rng.uniform(-2, 2), rng.uniform(0.5, 0.8), wy - 1, wy + rng.uniform(3.5, 6),
                 3, PAINT, mul((0.5, 0.52, 0.24), rng.uniform(0.85, 1.1)))
    for k in range(8):
        s_ = rng.choice((-1, 1))
        x, z = s_ * rng.uniform(52, 60), rng.uniform(-E + 20, E - 20)
        if abs(z) < 30:
            continue
        tree(b, x, ground(x, z) + LIFT, z, rng.uniform(15, 19), rng.uniform(7, 9), (0.4, 0.5, 0.24), kind="round")
    # the Black Rider on the west stage: a black horse and its cloaked rider (drawn large, to read)
    K = 2.6
    rx, ry = -38, wy + 4
    ico(b, (rx, ry + 4.2 * K, 0), 2.4 * K, PAINT, (0.06, 0.06, 0.07), squash=(0.7, 0.75, 1.4), sub=1, jitter=0.05)
    beam(b, (rx, ry + 5 * K, 2.4 * K), (rx, ry + 7.5 * K, 4.8 * K), 0.8 * K, PAINT, (0.06, 0.06, 0.07))
    for lx, lz in ((-0.9, -2), (0.9, -2), (-0.9, 2), (0.9, 2)):
        beam(b, (rx + lx * K, ry, lz * K), (rx + lx * K, ry + 3.4 * K, lz * K), 0.45 * K, PAINT, (0.05, 0.05, 0.06))
    cone(b, rx, -0.3 * K, 1.6 * K, ry + 5.6 * K, ry + 10.5 * K, 8, PAINT, (0.04, 0.04, 0.05))
    ROAD = (0.62, 0.55, 0.44)
    ribbon(b, [(-E + 8, -18), (-90, -6), (-56, 0)], 9, ground, PAINT, ROAD)
    ribbon(b, [(56, 0), (100, 4), (E - 8, 10)], 9, ground, PAINT, ROAD)
    for _ in range(150):
        x, z = rng.uniform(-E + 10, E - 10), rng.uniform(-E + 10, E - 10)
        if abs(x) < 52 or (abs(z) < 14 and abs(x) < 140):
            continue
        if rng.random() < 0.55:
            continue
        tree(b, x, ground(x, z) + LIFT, z, rng.uniform(11, 17), rng.uniform(4.5, 6.5), rng.choice(GREENS))
    return b, (320, 320), 30


def sarn_gebir():
    """FR II-9 'The Great River': the rapids of Sarn Gebir, where the Anduin runs fast over rocks and stony eyots
    between steep hills of the Emyn Muil; on the west bank the old portage-way the Company carried its boats along.
    River along +Z, the west bank on -X. Original design."""
    b = B(753)
    rng = b.rng
    E = 170.0
    FOAM = (0.96, 0.97, 1.0)

    def raw(x, z):
        bank = smooth(26, 80, abs(x))
        return 1.0 + 44 * bank + 12 * fbm(x, z, 40, 3, 2.0) * bank
    ground = faded(raw, -E, E, -E, E, 34)

    def paint(x, z, y, n):
        v = 0.88 + 0.16 * fbm(x, z, 25, 3, 4.0)
        if n.y < 0.74:
            return ROCKP, mul((0.56, 0.54, 0.5), (0.62 + 0.38 * n.y) * v)
        return GRASSP, mul((0.7, 0.8, 0.54), v)
    field(b, -E, E, -E, E, 48, 48, ground, paint, jitter=0.25)
    wy = 1.0 + LIFT + 1.0
    for _ in range(70):                                                              # rocks and stony eyots, bank to bank
        x, z = rng.uniform(-58, 58), rng.uniform(-E + 20, E - 20)
        r = rng.uniform(3.5, 9.0)
        ico(b, (x, wy + r * 0.35, z), r, ROCKP, (0.52, 0.5, 0.47), squash=(1, 0.7, 1.3), sub=1, jitter=0.2)
        ico(b, (x + rng.uniform(-1, 1), wy + 0.8, z + r * 1.5), r * 1.1, PAINT, FOAM, squash=(1.1, 0.3, 2.0))   # foam behind it
    path = [(-60 + 4 * math.sin(z / 40), z) for z in range(-int(E) + 10, int(E) - 9, 12)]
    ribbon(b, path, 7, ground, PAINT, (0.6, 0.53, 0.42), step=6)
    for _ in range(120):
        x, z = rng.uniform(-E + 10, E - 10), rng.uniform(-E + 10, E - 10)
        if abs(x) < 40 or abs(x + 60) < 10:
            continue
        if rng.random() < 0.6:
            continue
        tree(b, x, ground(x, z) + LIFT, z, rng.uniform(10, 16), rng.uniform(4, 6), rng.choice(CONIFER + GREENS[:2]),
             kind=rng.choice(["cone", "round"]))
    return b, (340, 340), 60


def old_ford():
    """The Hobbit ch. 7; UT 'The Disaster of the Gladden Fields': the Old Ford, where the Old Forest Road crossed
    the Anduin; the old bridge long fallen, its broken piers still standing in the stream beside the ford's line of
    stones. River along +Z. Original design."""
    b = B(754)
    rng = b.rng
    E = 160.0

    def raw(x, z):
        bank = smooth(50, 90, abs(x))
        return 1.0 + 5 * bank + 2 * fbm(x, z, 50, 3, 2.0) * bank
    ground = faded(raw, -E, E, -E, E, 30)

    def paint(x, z, y, n):
        v = 0.9 + 0.14 * fbm(x, z, 30, 3, 4.0)
        return GRASSP, mul((0.8, 0.9, 0.62), v)
    field(b, -E, E, -E, E, 40, 40, ground, paint)
    wy = 1.0 + LIFT + 1.0
    SC = (0.68, 0.65, 0.6)
    for k in range(17):                                                              # the ford's stones, worn and uneven
        x = -64 + 8 * k + rng.uniform(-1.5, 1.5)
        ico(b, (x, wy + 0.6, 16 + rng.uniform(-2.5, 2.5)), rng.uniform(3.4, 4.6), ROCKP, mul((0.66, 0.64, 0.6),
            rng.uniform(0.92, 1.06)), squash=(1.1, 0.42, 1.0), jitter=0.18)

    def pier(x, h, broken):
        """A pier of the fallen bridge: a tapering shaft with a cutwater pointed upstream (-Z), coursed, its head
        broken away in steps."""
        f = Frame(x, wy - 3, -16, 0)
        foot = [(-7.5, 8), (7.5, 8), (7.5, -6), (0, -16), (-7.5, -6)]
        head = [(-6.2, 7), (6.2, 7), (6.2, -5), (0, -13), (-6.2, -5)]
        hh = h * (0.7 if broken else 1.0)
        frustum(b, [tuple(f(u, 0, w))[::2] for u, w in foot], [tuple(f(u, 0, w))[::2] for u, w in head], wy - 3,
                wy - 3 + hh, STONE, SC, top=True)
        for fr in (0.3, 0.62):                                                      # a coursed band
            yy = wy - 3 + hh * fr
            ring_ = [(u * (1.02 - 0.12 * fr), w * (1.02 - 0.12 * fr)) for u, w in foot]
            frustum(b, [tuple(f(u, 0, w))[::2] for u, w in ring_], [tuple(f(u, 0, w))[::2] for u, w in ring_], yy,
                    yy + 1.2, STONE, mul(SC, 0.82), top=False)
        if broken:                                                                  # the broken head, in ragged steps
            y = wy - 3 + hh
            for k in range(3):
                u0 = rng.uniform(-6, -1)
                obox(b, f, u0, u0 + rng.uniform(4, 8), y, y + rng.uniform(2.5, 5), -4 + k * 3, 1 + k * 3, STONE,
                     mul(SC, rng.uniform(0.94, 1.06)))
        else:                                                                       # a stub of the arch springing west
            y = wy - 3 + hh
            pts = [(-6.2 - 12 * (1 - math.cos(t)), 9 * math.sin(t)) for t in (math.pi / 2 * j / 4 for j in range(5))]
            for (ua, va), (ub, vb) in zip(pts[:-1], pts[1:]):
                obox(b, f, min(ua, ub) - 0.5, max(ua, ub) + 0.5, y - 9 + va, y - 9 + vb + 3, -6, 6, STONE, mul(SC, 1.02))
    for x, h, br in ((-38, 26, False), (-13, 18, True), (13, 24, True), (38, 12, True)):
        pier(x, h, br)
    obox(b, Frame(-62, wy - 2, -16, 0), -10, 6, 0, 28, -10, 10, STONE, SC)               # the western abutment
    obox(b, Frame(-62, wy + 26, -16, 0), -10, 6, 0, 2.5, -10.5, 10.5, STONE, mul(SC, 1.06))
    obox(b, Frame(62, wy - 2, -16, 0), -6, 10, 0, 16, -10, 10, STONE, SC)                # the eastern, more broken
    for k in range(12):                                                              # the fallen arch-stones in the stream
        x, z = rng.uniform(-40, 40), -16 + rng.uniform(4, 40)
        obox(b, Frame(x, wy - 2.5, z, rng.uniform(0, math.pi)), -3, 3, 0, rng.uniform(2.6, 4), -2, 2, STONE,
             mul(SC, rng.uniform(0.86, 1.0)))
    for k in range(18):                                                              # the water breaking over the ford
        b.face([(xx, wy + 0.2, zz) for xx, zz in circle(rng.uniform(-58, 58), 21 + rng.uniform(-1, 3), rng.uniform(2, 3.5), 6)],
               PAINT, (0.92, 0.95, 0.96), d=(0, 1, 0))
    ROAD = (0.6, 0.53, 0.43)
    ribbon(b, [(-E + 8, 14), (-90, 12), (-52, 12)], 9, ground, PAINT, ROAD)
    ribbon(b, [(52, 12), (90, 13), (E - 8, 16)], 9, ground, PAINT, ROAD)
    for _ in range(120):
        x, z = rng.uniform(-E + 10, E - 10), rng.uniform(-E + 10, E - 10)
        if abs(x) < 56 or abs(z - 12) < 14:
            continue
        if rng.random() < 0.55:
            continue
        tree(b, x, ground(x, z) + LIFT, z, rng.uniform(12, 18), rng.uniform(4.5, 6.5), rng.choice(GREENS))
    return b, (320, 320), 30


def forsaken_inn():
    """FR I-11: the Forsaken Inn, the last inn on the East Road, a day's journey east of
    Bree, standing lonely in the empty Lone-lands: an old stone house with a sagging roof, a walled yard, a well,
    a few wind-bent trees. Original design."""
    b = B(755)
    rng = b.rng
    E = 120.0

    def raw(x, z):
        return 1.4 + 3 * fbm(x, z, 60, 3, 2.0)
    ground = faded(raw, -E, E, -E, E, 30)

    def paint(x, z, y, n):
        v = 0.9 + 0.14 * fbm(x, z, 30, 3, 4.0)
        return GRASSP, mul((0.86, 0.84, 0.6), v)                                   # dry, tired grass
    field(b, -E, E, -E, E, 32, 32, ground, paint)
    # (no road of its own: the atlas's East Road runs through the place along the piece's X axis, before the door;
    # the house and its yard stand back from it on the north side, -Z)
    y = ground(0, -34) + LIFT
    f = Frame(0, y, -34, 0.0)
    # the inn: two storeys of old stone under a long slate roof, its gable end to the Road, a chimney at each end
    ry = gable(b, f, 34, 18, 13, 38, STONE, SLATE, (0.7, 0.66, 0.6), (0.42, 0.44, 0.48))
    for sz in (-1, 1):
        obox(b, f, -2.2, 2.2, -2, ry + 4, sz * 9 - 1.2 + sz * 1.0, sz * 9 + 1.2 + sz * 1.0, STONE, (0.56, 0.52, 0.47))
        obox(b, f, -2.6, 2.6, ry + 4, ry + 5, sz * 9 - 2.6, sz * 9 + 2.6, STONE, (0.48, 0.45, 0.41))
    PANE = (0.98, 0.86, 0.5)                                                              # (lit at dusk: settlements.js)
    for (u, v) in ((-11, 3.2), (-4.5, 3.2), (11, 3.2), (-11, 8.8), (-4, 8.8), (4, 8.8), (11, 8.8)):
        b.face([f(u - 1.4, v, 9.05), f(u + 1.4, v, 9.05), f(u + 1.4, v + 2.6, 9.05), f(u - 1.4, v + 2.6, 9.05)],
               PAINT, PANE, d=f(0, 0, 1) - f(0, 0, 0))
    b.face([f(3.6, 0, 9.05), f(7.2, 0, 9.05), f(7.2, 4.4, 9.05), f(3.6, 4.4, 9.05)], PAINT, (0.16, 0.1, 0.06),
           d=f(0, 0, 1) - f(0, 0, 0))                                                    # the door
    obox(b, f, 2.6, 8.2, 4.4, 5.0, 9, 11.2, PAINT, (0.26, 0.18, 0.11))                  # its little porch roof
    # the stable along the yard's west side, its doors open dark onto the yard
    fs = Frame(-24, y, -42, math.pi / 2)
    gable(b, fs, 11, 26, 6, 40, STONE, SLATE, (0.64, 0.6, 0.54), (0.4, 0.42, 0.46))
    for v in (-8, 0, 8):
        b.face([fs(5.55, 0, v - 2), fs(5.55, 0, v + 2), fs(5.55, 4.2, v + 2), fs(5.55, 4.2, v - 2)], PAINT, (0.03, 0.025, 0.02),
               d=fs(1, 0, 0) - fs(0, 0, 0))
    # the sign by the Road: a post, an arm, a hanging board
    sx_, sz_ = 13.0, -16.0
    sy = ground(sx_, sz_) + LIFT
    beam(b, (sx_, sy - 1, sz_), (sx_, sy + 9, sz_), 0.35, PAINT, (0.2, 0.14, 0.09))
    beam(b, (sx_, sy + 8.6, sz_), (sx_ + 4, sy + 8.6, sz_), 0.25, PAINT, (0.2, 0.14, 0.09))
    obox(b, Frame(sx_ + 2.6, sy + 5.2, sz_, 0.0), -1.6, 1.6, 0, 3.0, -0.15, 0.15, PAINT, (0.32, 0.18, 0.08))
    for (x0, z0, x1, z1) in ((-36, -58, 30, -58), (30, -58, 30, -18), (-36, -58, -36, -18)):     # the yard wall
        L = math.hypot(x1 - x0, z1 - z0)
        yaw = math.atan2(x1 - x0, z1 - z0)
        obox(b, Frame((x0 + x1) / 2, ground((x0 + x1) / 2, (z0 + z1) / 2) + LIFT - 1, (z0 + z1) / 2, yaw), -0.8, 0.8, 0, 2.6,
             -L / 2, L / 2, STONE, (0.62, 0.58, 0.52))
    cyl(b, 16, -48, 2.0, y - 1, y + 1.6, 8, STONE, (0.6, 0.57, 0.52))                       # the well
    for _ in range(18):
        x, z = rng.uniform(-E + 12, E - 12), rng.uniform(-E + 12, E - 12)
        if (abs(x) < 46 and -68 < z < 6) or abs(z) < 14:                                   # (the yard; the road)
            continue
        # wind-bent and sparse, in the Lone-lands' dull greens (the map's own greens: a pale tint read as frost)
        tree(b, x, ground(x, z) + LIFT, z, rng.uniform(9, 14), rng.uniform(3.5, 5), mul(rng.choice(GREENS), 0.9))
    return b, (240, 240), 20


def three_farthing_stone():
    """RotK VI-8, VI-9; the Prologue: the Three-Farthing Stone, by the East Road where the East, West and South
    Farthings meet, near the middle of the Shire: a grey standing stone on a low green knoll just off the road, three
    faces to it for the three farthings; a few boundary stones in the grass and an old tree for shade. The atlas's East
    Road runs along the piece's X axis through its origin; the knoll is north of it (-Z). Drawn several times life.
    Original design."""
    b = B(802)
    rng = b.rng
    E = 110.0
    KX, KZ = 0.0, -30.0                                                         # the knoll's crown

    def raw(x, z):
        return 0.8 + 6.0 * (1 - smooth(10, 46, math.hypot(x - KX, (z - KZ) * 1.2))) + 0.8 * fbm(x, z, 40, 3, 7.0)
    ground = faded(raw, -E, E, -E, E, 30)

    def paint(x, z, y, n):
        v = 0.9 + 0.14 * fbm(x, z, 26, 3, 4.0)
        return GRASSP, mul((0.78, 0.9, 0.56), v)
    field(b, -E, E, -E, E, 36, 36, ground, paint)
    # the Stone: a tapering, three-faced block of grey rock, its top worn round
    STONE_C = (0.6, 0.6, 0.57)
    y0 = ground(KX, KZ) + LIFT - 2.0
    H = 30.0

    def ring(r, y, twist):
        return [(KX + r * (1 + 0.12 * math.sin(3.7 * k)) * math.sin(math.tau * k / 3 + twist),
                 y, KZ + r * (1 + 0.12 * math.sin(3.7 * k)) * math.cos(math.tau * k / 3 + twist)) for k in range(3)]
    rings = [ring(9.5, y0, 0.0), ring(8.9, y0 + H * 0.25, 0.03), ring(8.1, y0 + H * 0.55, 0.06),
             ring(6.8, y0 + H * 0.82, 0.1)]
    for i, (lo, hi) in enumerate(zip(rings, rings[1:])):
        for k in range(3):
            a_, e_, c_, d_ = lo[k], lo[(k + 1) % 3], hi[(k + 1) % 3], hi[k]
            lichen = 1.0 + 0.08 * math.sin(7.3 * k + 3.1 * i)                     # weathered, patchy grey
            col = mul(STONE_C, (0.88 + 0.1 * math.cos(k * 2.1)) * lichen)
            if (k + i) % 3 == 1:
                col = (col[0] * 0.95, col[1] * 1.04, col[2] * 0.88)                # a greenish lichen course
            b.face([a_, e_, c_, d_], ROCKP, col, away=(KX, y0 + H * 0.4, KZ))
    top = rings[-1]
    cap = (KX + 0.6, y0 + H, KZ - 0.4)
    for k in range(3):
        b.face([top[k], top[(k + 1) % 3], cap], ROCKP, mul(STONE_C, 1.05), away=(KX, y0, KZ))
    for k in range(3):                                                         # a worn mark on each farthing's face
        lo, hi = rings[1], rings[2]
        p0, p1 = Vector(lo[k]), Vector(lo[(k + 1) % 3])
        q0, q1 = Vector(hi[k]), Vector(hi[(k + 1) % 3])
        mid0, mid1 = (p0 + p1) / 2, (q0 + q1) / 2
        out = (mid0 - Vector((KX, mid0.y, KZ))).normalized() * 0.25
        side = (p1 - p0).normalized() * 1.6
        c0, c1 = mid0.lerp(mid1, 0.15) + out, mid0.lerp(mid1, 0.85) + out
        b.face([c0 - side, c0 + side, c1 + side * 0.8, c1 - side * 0.8], ROCKP, mul(STONE_C, 0.72),
               away=(KX, c0.y, KZ))
    for k in range(13):                                                        # a ring of set flat stones at its foot
        a_ = math.tau * k / 13 + 0.2
        r_ = 13.5 + rng.uniform(-0.8, 0.8)
        x, z = KX + r_ * math.sin(a_), KZ + r_ * math.cos(a_)
        obox(b, Frame(x, ground(x, z) + LIFT - 0.5, z, a_ + rng.uniform(-0.2, 0.2)), -2.4, 2.4, 0, 1.6, -1.5, 1.5,
             ROCKP, mul(STONE_C, rng.uniform(0.9, 1.06)))
    # the farthings' borders running off from it: a boundary stone or two, then a hedgerow
    HEDGE = [(0.3, 0.44, 0.2), (0.34, 0.48, 0.22), (0.28, 0.4, 0.2)]
    for a_ in (math.pi * 0.95, math.pi * 1.62, math.pi * 0.28):
        for k in (1, 2):
            x, z = KX + 24 * k * math.sin(a_), KZ + 24 * k * math.cos(a_)
            if abs(z) < 10:
                continue
            obox(b, Frame(x, ground(x, z) + LIFT - 0.6, z, a_), -1.6, 1.6, 0, 4.2, -1.2, 1.2, ROCKP, mul(STONE_C, 0.95))
        d = 60.0
        while d < 150:
            x, z = KX + d * math.sin(a_), KZ + d * math.cos(a_)
            d += 4.2
            if abs(z) < 12 or abs(x) > E - 14 or abs(z) > E - 14:
                continue
            ico(b, (x, ground(x, z) + LIFT + 2.2, z), rng.uniform(3.0, 3.8), PAINT, rng.choice(HEDGE),
                squash=(1.0, 0.85, 1.0), jitter=0.18)
    PATH = (0.62, 0.55, 0.42)                                                  # a footpath up from the Road
    ribbon(b, [(-14, -2), (-12, -10), (-7, -16), (-4, -19)], 3.5, ground, PAINT, PATH, step=3)
    # an old oak for shade beside the knoll, its limbs spread wide
    ox, oz = KX + 32, KZ - 14
    oy = ground(ox, oz) + LIFT
    BARK = (0.34, 0.27, 0.19)
    beam(b, (ox, oy - 2, oz), (ox, oy + 11, oz), 1.8, PAINT, BARK)
    for k, (dx, dz, dy) in enumerate(((-9, 3, 9), (8, -4, 10), (2, 9, 12), (3, -9, 8))):
        tip = (ox + dx, oy + 11 + dy, oz + dz)
        beam(b, (ox, oy + 10, oz), tip, 0.9, PAINT, BARK)
        ico(b, (tip[0], tip[1] + 3, tip[2]), rng.uniform(7.5, 9), PAINT, mul(GREENS[k % len(GREENS)], 0.95),
            squash=(1.0, 0.72, 1.0), jitter=0.16)
    ico(b, (ox, oy + 25, oz), 9, PAINT, GREENS[1], squash=(1.1, 0.7, 1.1), jitter=0.16)
    for _ in range(10):
        x, z = rng.uniform(-E + 12, E - 12), rng.uniform(-E + 12, E - 12)
        if abs(z) < 14 or math.hypot(x - KX, z - KZ) < 52:
            continue
        tree(b, x, ground(x, z) + LIFT, z, rng.uniform(12, 18), rng.uniform(4.5, 6.5), rng.choice(GREENS))
    return b, (220, 220), 32


def dead_marshes():
    """TT IV-2 'The Passage of the Marshes': an endless network of pools, soft mires and winding half-strangled
    water-courses, rotting reeds and grasses; at night the candles of corpses, pale lights flickering over the
    pools - and in the dark water the faces of the dead of an old battle. A narrow way of tussocks winds through.
    Original design."""
    b = B(756)
    rng = b.rng
    E = 170.0
    POOL = (0.085, 0.11, 0.085)                   # (murky, half-strangled water: dark olive, not the rivers' blue)

    def raw(x, z):
        return 1.3 + 0.8 * fbm(x, z, 30, 3, 2.0)
    ground = faded(raw, -E, E, -E, E, 30)

    def paint(x, z, y, n):
        v = 0.85 + 0.2 * fbm(x, z, 20, 3, 4.0)
        return GRASSP, mul((0.56, 0.6, 0.4), v)                                   # sodden ground (gives way to the map's wetland)
    field(b, -E, E, -E, E, 40, 40, ground, paint)
    pools = []
    for _ in range(46):                                                            # the pools, dark and still
        x, z = rng.uniform(-E + 24, E - 24), rng.uniform(-E + 24, E - 24)
        r = rng.uniform(8, 22)
        if any(math.hypot(x - px, z - pz) < r + pr + 3 for px, pz, pr in pools):
            continue
        pools.append((x, z, r))
        yy = ground(x, z) + LIFT + 0.3
        pts = [(x + r * (1 + 0.25 * math.sin(3 * a + x)) * math.cos(a), z + r * (1 + 0.25 * math.sin(2 * a + z)) * math.sin(a))
               for a in [math.tau * k / 20 for k in range(20)]]
        b.face([(px, yy, pz) for px, pz in pts], PAINT, POOL, d=(0, 1, 0))
    for _ in range(900):                                                           # reeds and rotting grass
        x, z = rng.uniform(-E + 10, E - 10), rng.uniform(-E + 10, E - 10)
        if any(math.hypot(x - px, z - pz) < pr for px, pz, pr in pools):
            continue
        if rng.random() < 0.55:
            continue
        y = ground(x, z) + LIFT
        h = rng.uniform(3, 7)
        beam(b, (x, y, z), (x + rng.uniform(-0.8, 0.8), y + h, z + rng.uniform(-0.8, 0.8)), 0.35, PAINT,
             rng.choice([(0.16, 0.13, 0.07), (0.13, 0.14, 0.07), (0.19, 0.16, 0.08)]))
    for px, pz, pr in pools:                                                       # the candles of the dead
        for _ in range(rng.randint(1, 3)):
            a, rr = rng.uniform(0, math.tau), rng.uniform(0, pr * 0.7)
            ico(b, (px + rr * math.cos(a), ground(px, pz) + LIFT + rng.uniform(4, 9), pz + rr * math.sin(a)), 1.9, PAINT,
                (0.85, 1.0, 0.55))
    path = [(-E + 12 + k * 22, 18 * math.sin(k * 0.9)) for k in range(int(2 * E / 22))]
    for x, z in path:                                                               # the way of tussocks
        if any(math.hypot(x - px, z - pz) < pr + 2 for px, pz, pr in pools):
            continue
        ico(b, (x, ground(x, z) + LIFT + 0.6, z), 3.2, PAINT, (0.44, 0.46, 0.3), squash=(1, 0.45, 1))
    return b, (340, 340), 12


def back_door():
    """The Hobbit ch. 11 'On the Doorstep': on the Mountain's western side a narrow ledge along the cliff leads to
    a little bay, grassy and quiet, its back a smooth flat wall - the hidden door, 'five feet high, three may walk
    abreast'; the grey stone where the thrush knocked a snail, and on Durin's Day the last light showing the keyhole.
    The bay looks +Z. Drawn large so it reads. Original design."""
    b = B(757)
    rng = b.rng
    E = 150.0
    BAY_Z = -34.0

    def raw(x, z):
        # (only the bay's floor and a short scarp about it: the Mountain's own flank, the atlas's land, is the cliff
        # above; a scarp of the piece's own stood out on the flank as a lump)
        cliff = 16 * smooth(-4, -22, z) * (1 - smooth(30, 46, abs(x))) * (1 - smooth(-50, -64, z))
        y = 2 + cliff + 3 * fbm(x, z, 30, 3, 2.0) * smooth(-8, -30, z) * (1 - smooth(-50, -64, z))
        if abs(x) < 24 and BAY_Z < z < -4:                                          # the little bay, cut into the cliff
            y = 2 + 1.5 * fbm(x, z, 12, 2, 3.0)
        return y
    ground = faded(raw, -E, E, -E, E, 34)

    def paint(x, z, y, n):
        v = 0.9 + 0.14 * fbm(x, z, 25, 3, 4.0)
        if abs(x) < 24 and BAY_Z < z < -4 and n.y > 0.8:
            return GRASSP, mul((0.62, 0.84, 0.42), v)                                # the bay's grass, green against the grey
        if y < 12 and n.y > 0.93:
            return GRASSP, mul((0.66, 0.74, 0.52), v)                                # the floor below (hidden: the map's)
        return ROCKP, mul((0.38, 0.36, 0.34), (0.62 + 0.38 * n.y) * v)              # the Mountain's bare flank
    field(b, -E, E, -E, E, 52, 52, ground, paint, jitter=0.2)
    y0 = 2 + LIFT
    f = Frame(0, y0, BAY_Z, 0)
    obox(b, f, -14, 14, 0, 26, -2, 0.5, ROCKP, (0.56, 0.54, 0.5))                     # the smooth wall, the Mountain's grey
    for u0, u1, v0, v1 in ((-7.5, -6.7, 0, 13), (6.7, 7.5, 0, 13), (-7.5, 7.5, 12.2, 13)):  # the door's outline
        obox(b, f, u0, u1, v0, v1, 0.5, 0.9, PAINT, (0.24, 0.22, 0.2))
    obox(b, f, 3.6, 4.6, 6.0, 7.6, 0.5, 1.0, PAINT, (0.98, 0.86, 0.5))               # the keyhole, lit by the last light
    ico(b, (10, y0 + 2.4, BAY_Z + 12), 4.2, ROCKP, (0.6, 0.6, 0.58), squash=(1, 0.65, 1), sub=1, jitter=0.15)   # the grey stone
    ico(b, (10, y0 + 6.6, BAY_Z + 12), 1.9, PAINT, (0.3, 0.24, 0.17), squash=(1.4, 0.9, 0.9))              # the thrush
    ico(b, (12.3, y0 + 7.8, BAY_Z + 12), 0.9, PAINT, (0.3, 0.24, 0.17))
    cone(b, 13.4, BAY_Z + 12, 0.35, y0 + 7.6, y0 + 7.9, 4, PAINT, (0.85, 0.7, 0.3))
    ledge = [(24, -10), (46, -6), (74, -4), (104, 2), (132, 12)]                     # the narrow ledge-path
    ribbon(b, ledge, 3.5, ground, PAINT, (0.4, 0.37, 0.33), step=4)
    return b, (300, 300), 150


def greenfields():
    """The Hobbit ch. 1: the Battle of Greenfields in the Northfarthing, where Bandobras Took, the Bullroarer, so
    large he could ride a horse, charged the goblins of Mount Gram and knocked their king Golfimbul's head clean off
    with a wooden club; it sailed a hundred yards and went down a rabbit-hole - and so the battle was won and the
    game of golf invented. Drawn several times life. Original design."""
    b = B(758)
    rng = b.rng
    E = 150.0

    def raw(x, z):
        knoll = 9 * (1 - smooth(10, 30, math.hypot(x - 70, z + 40)))
        return 1.5 + 2.5 * fbm(x, z, 70, 3, 2.0) + knoll
    ground = faded(raw, -E, E, -E, E, 30)

    def paint(x, z, y, n):
        v = 0.9 + 0.14 * fbm(x, z, 30, 3, 4.0)
        return GRASSP, mul((0.8, 0.92, 0.62), v)
    field(b, -E, E, -E, E, 40, 40, ground, paint)
    for k in range(-2, 3):                                                           # hedgerows of the fields
        z0 = k * 52 + 10
        pts = [(x, z0 + 6 * math.sin(x / 37 + k)) for x in range(-int(E) + 12, int(E) - 11, 10)]
        for (ax, az), (bx, bz) in zip(pts[:-1], pts[1:]):
            if math.hypot((ax + bx) / 2 - 70, (az + bz) / 2 + 40) < 40 or math.hypot((ax + bx) / 2 + 20, (az + bz) / 2) < 30:
                continue
            for t in (0.0, 0.5):                                                     # a hedge: a line of low bushes
                hx_, hz_ = ax + (bx - ax) * t, az + (bz - az) * t
                ico(b, (hx_, ground(hx_, hz_) + LIFT + 1.6, hz_), 3.0, PAINT, (0.2, 0.32, 0.14), squash=(1.2, 0.7, 1.2))
    # the rabbit-hole in the knoll, and the goblin-king's head going down it
    hx, hz = 62, -34
    hy = ground(hx, hz) + LIFT
    obox(b, Frame(hx, hy - 1, hz, -0.9), -3.2, 3.2, 0, 4.2, -1.5, 1.5, PAINT, (0.06, 0.05, 0.04))
    ico(b, (hx - 6, hy + 2.6, hz + 5), 3.0, PAINT, (0.32, 0.38, 0.26), sub=1, jitter=0.1)
    for s in (-1, 1):                                                                # its pointed ears
        cone(b, hx - 6 + s * 2.6, hz + 5, 0.9, hy + 3.2, hy + 6.4, 5, PAINT, (0.3, 0.36, 0.24))
    # the Bullroarer on his horse, the club swung up
    K = 2.6
    rx, rz = -20.0, 0.0
    ry = ground(rx, rz) + LIFT
    ico(b, (rx, ry + 4.4 * K, rz), 2.3 * K, PAINT, (0.42, 0.3, 0.2), squash=(0.7, 0.75, 1.45), sub=1, jitter=0.05)
    beam(b, (rx, ry + 5.2 * K, rz + 2.6 * K), (rx, ry + 7.6 * K, rz + 4.6 * K), 0.8 * K, PAINT, (0.42, 0.3, 0.2))
    ico(b, (rx, ry + 7.9 * K, rz + 5.2 * K), 1.0 * K, PAINT, (0.4, 0.29, 0.19), squash=(0.8, 0.8, 1.4))
    for lx, lz in ((-0.9, -2), (0.9, -2), (-0.9, 2), (0.9, 2)):
        beam(b, (rx + lx * K, ry, rz + lz * K), (rx + lx * K, ry + 3.6 * K, rz + lz * K), 0.4 * K, PAINT, (0.36, 0.26, 0.18))
    ico(b, (rx, ry + 8.0 * K, rz - 0.2 * K), 1.3 * K, PAINT, (0.3, 0.45, 0.25), squash=(1, 1.2, 0.9))       # the rider, green-coated
    ico(b, (rx, ry + 10.0 * K, rz), 0.8 * K, PAINT, (0.9, 0.72, 0.56))                                        # his head
    beam(b, (rx + 1.2 * K, ry + 8.8 * K, rz), (rx + 3.5 * K, ry + 12.5 * K, rz + 1.5 * K), 0.35 * K, PAINT, (0.45, 0.32, 0.2))  # the club
    for _ in range(40):
        x, z = rng.uniform(-E + 12, E - 12), rng.uniform(-E + 12, E - 12)
        if math.hypot(x - 70, z + 40) < 40 or math.hypot(x + 20, z) < 30:
            continue
        if rng.random() < 0.5:
            continue
        tree(b, x, ground(x, z) + LIFT, z, rng.uniform(11, 16), rng.uniform(4.5, 6.5), rng.choice(GREENS))
    return b, (300, 300), 40


def isenmouthe():
    """RotK VI-2 'The Land of Shadow': the Isenmouthe, Carach Angren, the narrow pass from Udun into Gorgoroth
    between spurs of the Ephel Duath and the Ered Lithui. Both spurs carry forts and towers; across the passage
    runs a rampart of earth before a deep ditch spanned by a single bridge. The map's own ranges make the pass:
    the piece is only the works across its saddle, the forts on rock knolls at either end. The rampart faces +Z.
    Original design."""
    b = B(759)
    rng = b.rng
    E = 170.0
    DARK = (0.1, 0.092, 0.088)
    IRON = (0.06, 0.055, 0.055)
    KNOLLS = ((-124, -6), (126, -2))

    def raw(x, z):
        # rock knolls at either end of the works: the spur-ends, rising out of the map's ground (hidden below
        # the lawn line) and trailing outward toward the ranges
        y = 2.0
        for cx, cz in KNOLLS:
            dx = (x - cx) * (0.55 if (x - cx) * cx > 0 else 1.0)
            d = math.hypot(dx, (z - cz) * 1.15)
            y += 38 * (1 - smooth(8, 44, d)) * (0.82 + 0.3 * fbm(x, z, 14, 3, 7.0))
        return y
    ground = faded(raw, -E, E, -E, E, 26)

    def paint(x, z, y, n):
        v = 0.84 + 0.2 * fbm(x, z, 12, 3, 4.0)
        return ROCKP, mul((0.17, 0.155, 0.145), (0.6 + 0.4 * n.y) * v)                   # dark, scorched rock
    field(b, -E, E, -E, E, 56, 40, ground, paint, jitter=0.2)
    y0 = 2 + LIFT
    f = Frame(0, y0, 0, 0)
    obox(b, f, -104, 104, -0.6, 0.0, 10, 34, STONE, (0.03, 0.028, 0.026))           # the deep ditch, in shadow
    obox(b, f, -104, 104, -1, 15, -6, 8, STONE, mul(DARK, 1.25))                    # the rampart of earth
    for x in range(-101, 102, 6):                                                    # its breastwork
        if abs(x) > 12:
            obox(b, f, x - 1.6, x + 1.6, 15, 18.5, 5, 8, STONE, mul(DARK, 1.15))
    obox(b, f, -11, 11, -1, 27, -9, 11, STONE, DARK)                                 # the gate-tower over the way
    for x in range(-10, 11, 5):
        obox(b, f, x - 1.4, x + 1.4, 27, 30.5, 8, 11, STONE, DARK)
    obox(b, f, -3.5, 3.5, 0, 10, 10.9, 11.4, PAINT, (0.04, 0.04, 0.04))              # the gate
    obox(b, f, -4, 4, 0, 1.6, 11, 36, STONE, mul(DARK, 1.1))                         # the single bridge over the ditch
    for x in (-56, 56):                                                              # towers along the rampart
        tower(b, x, 1, 7.5, y0 - 1, 27, STONE, PAINT, DARK, IRON, 8, 9)
    for cx, cz in KNOLLS:                                                            # forts and towers on the spurs
        top = ground(cx, cz) + LIFT
        cyl(b, cx, cz, 15, top - 8, top + 7, 10, STONE, mul(DARK, 1.1))
        crown(b, cx, cz, 15, top + 7, 20, 2.6, STONE, mul(DARK, 1.1))
        tower(b, cx + 3, cz - 3, 6.5, top + 6, 30, STONE, PAINT, DARK, IRON, 8, 11)
    for _ in range(26):                                                              # orc-huts behind the rampart
        x, z = rng.uniform(-90, 90), rng.uniform(-100, -22)
        if abs(x) < 8:
            continue
        obox(b, Frame(x, y0 - 1, z, rng.uniform(0, 3)), -4, 4, 0, 4.5, -3, 3, STONE, (0.11, 0.1, 0.09))
    ribbon(b, [(0, 120), (0, 36)], 7, ground, STONE, (0.09, 0.08, 0.075), lift=0.3)   # the road to the bridge
    ribbon(b, [(0, -9), (0, -150)], 7, ground, STONE, (0.09, 0.08, 0.075), lift=0.3)  # and on into Gorgoroth
    return b, (340, 340), 190


def _disc(b, cx, cy, z, r, col, n=12, mat=None):
    """A round door or window set in a wall facing +Z."""
    b.face([(cx + r * math.cos(a), cy + r * math.sin(a), z) for a in [math.tau * k / n for k in range(n)]],
           mat if mat is not None else PAINT, col, d=(0, 0, 1))


def brandy_hall():
    """FR I-5 'A Conspiracy Unmasked' and the Prologue: Brandy Hall, the great mansion the Oldbucks delved into
    Buck Hill on the east bank of the Brandywine - three large front-doors, many side-doors and about a hundred
    windows - with Bucklebury on the slopes about it. Here drawn as terraces stepping up the hill's west face,
    turf on every terrace, gardens and lawns falling toward the River. The front looks west (+Z). Original design."""
    b = B(760)
    rng = b.rng
    E = 120.0
    CREAM = (0.9, 0.86, 0.76)
    WOOD = (0.42, 0.3, 0.2)
    TIERS = [(-4.0, 2.0, 8.5, 66.0), (-16.0, 10.5, 8.0, 58.0), (-27.0, 18.5, 7.5, 49.0), (-37.0, 26.0, 7.0, 38.0)]

    def raw(x, z):
        # Buck Hill, a rounded down rising behind the Hall, wooded on its crown; the Hall delved into its west
        # face as terraces in a notch, level lawns before it
        r = math.hypot(x / 1.25, z + 52)
        y = 2 + 54 * (1 - smooth(14, 128, r)) ** 1.1 + 3 * fbm(x, z, 40, 3, 2.0) * smooth(0, -40, z)
        if z > TIERS[0][0] and abs(x) < TIERS[0][3] + 6:
            return min(y, 2.0 + 0.6 * fbm(x, z, 30, 2, 2.0))
        for k, (fz, y0, h, L) in enumerate(TIERS):
            nxt = TIERS[k + 1][0] if k + 1 < len(TIERS) else -1e9
            if nxt < z <= fz and abs(x) < L + 2 and k + 1 < len(TIERS):
                return min(y, y0 + h - 0.6)
        return y
    ground = faded(raw, -E, E, -E, E, 28)

    def paint(x, z, y, n):
        v = 0.9 + 0.12 * fbm(x, z, 30, 3, 4.0)
        return GRASSP, mul((0.78, 0.9, 0.6), v)
    field(b, -E, E, -E, E, 64, 64, ground, paint)
    doors = []
    for k, (fz, y0, h, L) in enumerate(TIERS):
        f = Frame(0, y0, fz, 0)
        obox(b, f, -L, L, -1.5, h + 0.4, -46, -0.6, GRASSP, (0.76, 0.88, 0.58))     # the terrace, turfed on top
        obox(b, f, -L, L, 0, h - 0.4, -1.2, 0, WHITE, CREAM)                          # its front wall
        for x in range(-int(L) + 5, int(L) - 4, 9):                                     # flower beds along its edge
            if rng.random() < 0.55:
                obox(b, Frame(x + rng.uniform(-2, 2), y0 + h + 0.4, fz - 2.2, 0), -2.6, 2.6, 0, 1.0, -0.9, 0.9, PAINT,
                     rng.choice([(0.85, 0.3, 0.3), (0.9, 0.8, 0.3), (0.75, 0.45, 0.8), (0.95, 0.95, 0.9)]))
        dy = y0 + h * 0.42
        if k == 0:                                                                       # the three great front-doors
            for x, col in ((-30.0, (0.16, 0.36, 0.18)), (0.0, (0.82, 0.62, 0.18)), (30.0, (0.2, 0.3, 0.55))):
                _disc(b, x, y0 + 3.4, fz + 0.05, 3.9, WOOD)
                _disc(b, x, y0 + 3.4, fz + 0.12, 3.3, col)
                ico(b, (x, y0 + 3.4, fz + 0.5), 0.45, PAINT, (0.85, 0.65, 0.25))
                doors.append(x)
        for sx in (-1, 1):                                                               # side-doors at the terrace ends
            _disc(b, sx * (L - 4.5), y0 + 2.6, fz + 0.05, 2.5, WOOD)
            _disc(b, sx * (L - 4.5), y0 + 2.6, fz + 0.12, 2.0, rng.choice([(0.5, 0.2, 0.15), (0.2, 0.36, 0.2), (0.6, 0.5, 0.2)]))
        x = -L + 9.5
        while x < L - 9:                                                                 # the windows, round
            if k == 0 and any(abs(x - d) < 6.5 for d in doors):
                x += 4.6
                continue
            lit = rng.random() < 0.3
            _disc(b, x, dy + (1.2 if k == 0 else 0.6), fz + 0.05, 1.55, WOOD, n=10)
            _disc(b, x, dy + (1.2 if k == 0 else 0.6), fz + 0.12, 1.15, (0.95, 0.78, 0.4) if lit else (0.1, 0.09, 0.08), n=10)
            x += 4.6
    # Bucklebury about the Hall: smials in the hill's flanks and little houses by the lanes
    for sx in (-1, 1):
        for j in range(3):
            x, z = sx * (80 + 12 * j), -10 - 22 * j
            yy = ground(x, z) + LIFT
            obox(b, Frame(x, yy - 1, z + 3, 0), -6, 6, 0, 6.5, -6, 0, WHITE, CREAM)
            _disc(b, x, yy + 2.6, z + 3.05, 2.2, WOOD)
            _disc(b, x, yy + 2.6, z + 3.12, 1.8, rng.choice([(0.2, 0.36, 0.2), (0.55, 0.2, 0.15), (0.75, 0.6, 0.2)]))
        for j in range(2):
            x, z = sx * (94 + 10 * j), 34 + 26 * j
            gable(b, Frame(x, ground(x, z) + LIFT, z, rng.uniform(-0.2, 0.2)), 12, 16, 5.5, 40, WHITE, THATCH,
                  CREAM, (0.9, 0.78, 0.55))
    # the lawn and the path from the middle door down toward the River, hedged
    ribbon(b, [(0, 0), (0, 30), (4, 60), (0, 90), (-4, 116)], 5, ground, PAINT, (0.76, 0.66, 0.5), step=5)
    for sx in (-1, 1):
        for z in range(10, 110, 6):
            ico(b, (sx * 8 + 0.5 * math.sin(z), ground(sx * 8, z) + LIFT + 1.4, z), 2.4, PAINT, (0.2, 0.32, 0.14),
                squash=(1.1, 0.75, 1.1))
    for _ in range(140):                                                                 # trees on Buck Hill and about
        x, z = rng.uniform(-E + 10, E - 10), rng.uniform(-E + 10, E - 10)
        if (abs(x) < 72 and -60 < z < 6) or abs(x) < 14 or rng.random() < 0.4:
            continue
        if z > 6 and rng.random() < 0.7:
            continue                                                                     # the lawns kept open
        tree(b, x, ground(x, z) + LIFT, z, rng.uniform(12, 17), rng.uniform(4.5, 6.5), rng.choice(GREENS))
    return b, (240, 240), 60


def crickhollow():
    """FR I-5 'A Conspiracy Unmasked': the house at Crickhollow that Frodo took in Buckland, standing back from
    a lane behind a hedge with a narrow gate: an old-fashioned countrified house, as like a hobbit-hole as could
    be - long and low with no upper storey, a roof of turf, round windows and a large round door. Drawn several
    times life. The front looks +Z. Original design."""
    b = B(761)
    rng = b.rng
    E = 80.0
    CREAM = (0.88, 0.84, 0.74)
    WOOD = (0.42, 0.3, 0.2)

    def raw(x, z):
        return 2 + 1.5 * fbm(x, z, 40, 3, 2.0)
    ground = faded(raw, -E, E, -E, E, 20)

    def paint(x, z, y, n):
        return GRASSP, mul((0.78, 0.9, 0.6), 0.9 + 0.12 * fbm(x, z, 30, 3, 4.0))
    field(b, -E, E, -E, E, 32, 32, ground, paint)
    y0 = 2 + LIFT
    HL, HD, WH = 30.0, 9.0, 6.0                                                         # half-length, half-depth, wall height
    obox(b, Frame(0, y0, -8, 0), -HL, HL, -2, WH, -HD, HD, WHITE, CREAM, top=False)
    ry = WH + 4.2                                                                         # the turf roof, low and rounded
    for side in (-1, 1):
        prof = [(HD + 1.2, WH - 0.4), (HD * 0.55, WH + 2.8), (0.0, ry)]
        for (a0, h0), (a1, h1) in zip(prof[:-1], prof[1:]):
            b.face([(-HL - 1.2, y0 + h0, -8 + side * a0), (HL + 1.2, y0 + h0, -8 + side * a0),
                    (HL + 1.2, y0 + h1, -8 + side * a1), (-HL - 1.2, y0 + h1, -8 + side * a1)], GRASSP,
                   (0.62, 0.78, 0.46), away=(0, y0, -8))
    for sx in (-1, 1):                                                                   # turf over the gable ends
        prof = [(-HD - 1.2, WH - 0.4), (-HD * 0.55, WH + 2.8), (0.0, ry), (HD * 0.55, WH + 2.8), (HD + 1.2, WH - 0.4)]
        b.face([(sx * (HL + 1.2), y0 + h, -8 + a) for a, h in prof], GRASSP, (0.58, 0.74, 0.44), d=(sx, 0, 0))
    fz = -8 + HD
    _disc(b, 0, y0 + 2.9, fz + 0.05, 3.4, WOOD)                                          # the large round door
    _disc(b, 0, y0 + 2.9, fz + 0.12, 2.9, (0.18, 0.34, 0.2))
    ico(b, (0, y0 + 2.9, fz + 0.45), 0.4, PAINT, (0.85, 0.65, 0.25))
    for x in (-24.0, -17.0, -10.0, 10.0, 17.0, 24.0):                                   # round windows
        _disc(b, x, y0 + 3.4, fz + 0.05, 1.7, WOOD, n=10)
        _disc(b, x, y0 + 3.4, fz + 0.12, 1.25, (0.95, 0.78, 0.4) if rng.random() < 0.35 else (0.1, 0.09, 0.08), n=10)
    obox(b, Frame(0, y0, fz, 0), -3, 3, -0.6, 0.0, 0, 4, WHITE, (0.75, 0.72, 0.66))      # the doorstep
    # the garden hedge, with a narrow gate onto the lane
    HZ = 30.0
    pts = [(x, HZ) for x in range(-56, 57, 4) if abs(x) > 3] + [(sx * 56, z) for sx in (-1, 1) for z in range(-40, int(HZ), 4)]
    for x, z in pts:
        ico(b, (x, ground(x, z) + LIFT + 1.6, z), 2.4, PAINT, (0.2, 0.32, 0.14), squash=(1.1, 0.8, 1.1))
    for sx in (-1, 1):
        obox(b, Frame(sx * 2.6, y0 - 0.5, HZ, 0), -0.35, 0.35, 0, 4.2, -0.35, 0.35, PAINT, WOOD)
    obox(b, Frame(0.4, y0, HZ + 0.2, 0.5), -2.2, 0.2, 0.6, 3.4, -0.12, 0.12, PAINT, (0.55, 0.42, 0.28))   # the gate, ajar
    ribbon(b, [(0, fz + 4), (0, HZ)], 3, ground, PAINT, (0.74, 0.66, 0.52))               # the path to the door
    ribbon(b, [(-E + 6, HZ + 12), (-20, HZ + 10), (20, HZ + 11), (E - 6, HZ + 14)], 6, ground, PAINT,
           (0.66, 0.58, 0.44), step=6)                                                    # the lane
    for _ in range(36):
        x, z = rng.uniform(-E + 8, E - 8), rng.uniform(-E + 8, E - 8)
        if -60 < x < 60 and -44 < z < HZ + 18:
            continue
        tree(b, x, ground(x, z) + LIFT, z, rng.uniform(11, 15), rng.uniform(4, 5.5), rng.choice(GREENS))
    for x, z in ((-36, 14), (40, 18), (-44, -30)):                                       # garden trees
        tree(b, x, ground(x, z) + LIFT, z, rng.uniform(10, 13), rng.uniform(4, 5), rng.choice(GREENS))
    return b, (160, 160), 20


def _fdisc(b, f, u, v, w, r, col, n=12, mat=None):
    """A round door or window on a frame's front (+w) face."""
    b.face([f(u + r * math.cos(a), v + r * math.sin(a), w) for a in [math.tau * k / n for k in range(n)]],
           mat if mat is not None else PAINT, col, d=f(0, 0, 1) - f(0, 0, 0))


def bywater():
    """FR I-1, I-2 and RotK VI-8: Bywater, the village on the Water a little east of Hobbiton - the Pool of
    Bywater where the Water widens, the Green Dragon inn by the road with its painted sign, hobbit houses
    along the lane and holes in the bank behind, gardens and hedges, fields about. The Pool lies on the map's
    own river (+Z); the road runs along X toward Hobbiton. Original design."""
    b = B(762)
    rng = b.rng
    E = 150.0
    CREAM = (0.9, 0.86, 0.76)
    WOOD = (0.42, 0.3, 0.2)
    DOORS = [(0.16, 0.36, 0.18), (0.55, 0.2, 0.15), (0.75, 0.6, 0.2), (0.2, 0.3, 0.55)]

    def raw(x, z):
        # level fields by the Water, a bank rising to the south where the holes are dug
        return 2 + 1.0 * fbm(x, z, 60, 3, 2.0) + 16 * smooth(-50, -125, z) * (1 - smooth(110, 148, abs(x)))
    ground = faded(raw, -E, E, -E, E, 26)

    def paint(x, z, y, n):
        v = 0.9 + 0.12 * fbm(x, z, 30, 3, 4.0)
        return GRASSP, mul((0.8, 0.9, 0.62), v)
    field(b, -E, E, -E, E, 44, 44, ground, paint)
    # the Pool of Bywater: the Water widening, laid on the map's own river
    pool = [(76 * math.cos(a) * (1 + 0.08 * math.sin(3 * a)), 88 + 34 * math.sin(a) * (1 + 0.1 * math.cos(2 * a)))
            for a in [math.tau * k / 24 for k in range(24)]]
    b.face([(x, 1.1, z) for x, z in pool], PAINT, (0.3, 0.52, 0.66), d=(0, 1, 0))
    for k in range(5):                                                                    # reeds along its edge
        a = rng.uniform(0, math.tau)
        x, z = 80 * math.cos(a), 88 + 38 * math.sin(a)
        for _ in range(6):
            beam(b, (x + rng.uniform(-3, 3), 1.2, z + rng.uniform(-3, 3)), (x + rng.uniform(-3, 3), 5.5, z + rng.uniform(-3, 3)),
                 0.3, PAINT, (0.5, 0.56, 0.3))
    # the road through the village, toward Hobbiton (-X) and on east (+X)
    road = [(-148, 30), (-90, 22), (-30, 18), (30, 21), (90, 28), (148, 32)]
    ribbon(b, road, 7, ground, PAINT, (0.78, 0.7, 0.54), step=5)

    def road_z(x):
        for (ax, az), (cx_, cz_) in zip(road[:-1], road[1:]):
            if ax <= x <= cx_:
                return az + (cz_ - az) * (x - ax) / (cx_ - ax)
        return road[-1][1]
    # the Green Dragon: a long inn with a thatched roof, round windows, a round door to the road, its sign
    iy = ground(-14, 0) + LIFT
    f = Frame(-14, iy, 0, 0)
    gable(b, Frame(-14, iy, 0, math.pi / 2), 18, 34, 10, 40, PAINT, THATCH, CREAM, (0.9, 0.78, 0.55))
    _fdisc(b, f, 0, 3.6, 9.06, 3.4, WOOD)
    _fdisc(b, f, 0, 3.6, 9.12, 2.9, (0.16, 0.36, 0.18))
    for u in (-12.5, -7.5, 7.5, 12.5):
        _fdisc(b, f, u, 5.2, 9.06, 1.7, WOOD, n=10)
        _fdisc(b, f, u, 5.2, 9.12, 1.25, (0.95, 0.78, 0.4), n=10)
    for sx in (-1, 1):                                                                    # chimneys
        obox(b, Frame(-14 + sx * 12, iy, 0, 0), -1.4, 1.4, 12, 21, -1.4, 1.4, PAINT, (0.6, 0.5, 0.42))
    sx_, sz_ = 6.0, road_z(6.0) - 6.5                                                     # the sign by the road
    sy_ = ground(sx_, sz_) + LIFT
    beam(b, (sx_, sy_, sz_), (sx_, sy_ + 14, sz_), 0.5, TIMBER, WOOD)
    sf = Frame(sx_ + 4.6, sy_ + 8, sz_, 0)
    obox(b, sf, -4.2, 4.2, 0, 5.6, -0.15, 0.15, PAINT, CREAM)
    for poly in ([(-3.0, 2.0), (1.6, 2.2), (2.4, 3.0), (-2.2, 3.1)],                      # the green dragon: body,
                 [(1.6, 2.4), (2.6, 4.2), (3.4, 4.6), (3.6, 4.0), (2.6, 3.6), (2.3, 2.6)],  # neck and head,
                 [(-1.4, 3.0), (0.6, 3.0), (-0.6, 5.0)],                                  # wing,
                 [(-2.8, 2.2), (-2.4, 2.8), (-3.9, 3.6), (-3.8, 3.1)]):                   # tail
        for side in (1, -1):
            b.face([sf(u if side > 0 else -u, v, side * 0.17) for u, v in poly], PAINT, (0.16, 0.42, 0.2), d=sf(0, 0, side) - sf(0, 0, 0))
    # hobbit houses along the lane, their round doors to the road
    xs = [-128, -104, -80, -56, 30, 54, 78, 102, 126]
    for k, x in enumerate(xs):
        for side in (-1, 1):
            if rng.random() < 0.3:
                continue
            z = road_z(x) + side * rng.uniform(17, 24)
            if side > 0 and z > 46:
                z = 46
            yy = ground(x, z) + LIFT
            yaw = math.pi if side > 0 else 0.0
            hf = Frame(x, yy, z, yaw)
            w, d = rng.uniform(14, 20), rng.uniform(9, 12)
            gable(b, Frame(x, yy, z, yaw + math.pi / 2), d, w, 5.5, 38, PAINT, THATCH, CREAM, mul((0.9, 0.78, 0.55), rng.uniform(0.9, 1.05)))
            _fdisc(b, hf, 0, 2.6, d / 2 + 0.06, 2.3, WOOD)
            _fdisc(b, hf, 0, 2.6, d / 2 + 0.12, 1.9, rng.choice(DOORS))
            for u in (-w / 2 + 3, w / 2 - 3):
                _fdisc(b, hf, u, 3.2, d / 2 + 0.06, 1.2, WOOD, n=10)
                _fdisc(b, hf, u, 3.2, d / 2 + 0.12, 0.85, (0.95, 0.78, 0.4) if rng.random() < 0.3 else (0.1, 0.09, 0.08), n=10)
            for u in range(int(-w / 2) - 2, int(w / 2) + 3, 4):                         # a hedge before the garden
                if abs(u) > 2:
                    ico(b, hf(u, 1.3, d / 2 + 7), 1.9, PAINT, (0.2, 0.32, 0.14), squash=(1.1, 0.8, 1.1))
    # holes in the bank behind the village
    for k, x in enumerate((-96, -62, -28, 6, 40, 74, 108)):
        z = -96 + 6 * math.sin(k * 1.7)
        hobbit_hole(b, x, z + 20, 0.0, ground(x, z + 20) - 1.0, 13, 2.4, rng.choice(DOORS), [-4.4, 4.4], garden=True, rng=rng)
    for _ in range(90):                                                                   # trees by the lanes and the Pool
        x, z = rng.uniform(-E + 10, E - 10), rng.uniform(-E + 10, E - 10)
        if abs(z - road_z(x)) < 32 and abs(x) < 140 or math.hypot(x / 82, (z - 88) / 40) < 1.1 or rng.random() < 0.45:
            continue
        tree(b, x, ground(x, z) + LIFT, z, rng.uniform(11, 16), rng.uniform(4.2, 6), rng.choice(GREENS))
    return b, (300, 300), 30


def beacon():
    """RotK V-1, V-3: a beacon of Gondor on its hill-top, one of the seven from Amon Dîn to the Halifirien that
    called Rohan to the war: on a round dry-stone platform a great crib of logs and brushwood stands ready to be
    kindled, the beacon-wardens' hut of stone beside it with its stack of wood. (The fire and smoke, in the War of
    the Ring, are the atlas's own: effects.js.) Drawn ~1.6x so it reads on its hill. Original design."""
    b = B(771)
    rng = b.rng
    K = 1.6
    STONE_C = (0.66, 0.63, 0.58)
    LOG = (0.42, 0.3, 0.2)
    # the platform: a low drum of dry stone with a parapet, steps up from the hut's side
    cyl(b, 0, 0, 14 * K, -8 * K, 3.5 * K, 22, STONE, STONE_C)
    for k in range(22):
        a = math.tau * k / 22
        if abs(math.atan2(math.sin(a - 0.6), math.cos(a - 0.6))) < 0.25:
            continue                                                          # (the gap for the steps)
        f = Frame(13.2 * K * math.cos(a), 3.5 * K, 13.2 * K * math.sin(a), -a)
        obox(b, f, -2.1 * K, 2.1 * K, 0, (1.6 + 0.4 * rng.random()) * K, -0.9 * K, 0.9 * K, STONE,
             mul(STONE_C, rng.uniform(0.9, 1.05)))
    for k in range(5):
        r = (14.5 + k * 1.6) * K
        f = Frame(r * math.cos(0.6), (3.5 - (k + 1) * 0.75) * K, r * math.sin(0.6), -0.6)
        obox(b, f, -1.0 * K, 1.0 * K, -6 * K, 0, -3 * K, 3 * K, STONE, mul(STONE_C, 0.95))
    # the crib of logs, layer upon layer crosswise and narrowing as it climbs, a tall stack of brushwood and faggots
    # on top: a pyre taller than it is wide, so it reads as a beacon on its hill from afar
    y = 3.5 * K
    LOGS = (0.58, 0.43, 0.28)                                               # (paint: timber's grain made them black)
    for layer in range(10):
        along = layer % 2 == 0
        L = (8.2 - layer * 0.22) * K
        for k in range(4):
            o = -L * 0.8 + k * L * 0.533
            p0, p1 = ((-L, y + 0.8 * K, o), (L, y + 0.8 * K, o)) if along else ((o, y + 0.8 * K, -L), (o, y + 0.8 * K, L))
            beam(b, p0, p1, 0.72 * K, PAINT, mul(LOGS, rng.uniform(0.8, 1.1)))
        y += 1.45 * K
    # the heap of brushwood and faggots on the crib, rough and tall
    for (dx, dy, dz, r, sq) in ((0, 2.2, 0, 7.4, 0.7), (-2.4, 6.2, 1.2, 5.2, 0.9), (2.0, 7.0, -1.4, 4.6, 0.95),
                                (0.2, 10.6, 0.3, 3.4, 1.15)):
        ico(b, (dx * K, y + dy * K, dz * K), r * K, PAINT, mul((0.5, 0.39, 0.26), rng.uniform(0.88, 1.08)),
            squash=(1, sq, 1), jitter=0.2)
    for k in range(14):                                                    # brushwood bristling from the heap
        a = rng.uniform(0, math.tau)
        h0 = y + rng.uniform(1, 9) * K
        r0 = max(1.5, 7.0 - (h0 - y) / K * 0.55) * K
        beam(b, (r0 * 0.5 * math.cos(a), h0, r0 * 0.5 * math.sin(a)), (r0 * 1.2 * math.cos(a), h0 + rng.uniform(-1.5, 2.5) * K,
             r0 * 1.2 * math.sin(a)), 0.28 * K, PAINT, (0.42, 0.32, 0.21))
    # the hill's bare crown about the platform: rocks breaking through the turf
    for k in range(18):
        a = math.tau * k / 18 + rng.uniform(-0.1, 0.1)
        r = rng.uniform(17, 30) * K
        if abs(math.atan2(math.sin(a - 0.6), math.cos(a - 0.6))) < 0.35:
            continue
        ico(b, (r * math.cos(a), -1.5 * K, r * math.sin(a)), rng.uniform(2.2, 4.4) * K, STONE,
            mul((0.6, 0.58, 0.54), rng.uniform(0.85, 1.05)), squash=(1.2, 0.6, 1.0))
    # the wardens' hut of stone and thatch, its door to the beacon; a stack of cut wood
    hf = Frame(25 * K, 0, 15 * K, -0.6 + math.pi)
    house2(b, hf, 12 * K, 9 * K, 5.5 * K, 40, STONE, THATCH, STONE_C, (0.72, 0.6, 0.4), base=-5 * K)
    obox(b, hf, -1.4 * K, 1.4 * K, 0, 3.4 * K, 4.45 * K, 4.7 * K, PAINT, (0.2, 0.14, 0.1), top=False)
    for k in range(4):
        for j in range(3 - (k > 1)):
            z0 = (-24 + j * 2.0 + (k % 2)) * K
            beam(b, (-26 * K, (0.9 + k * 1.6) * K, z0), (-16 * K, (0.9 + k * 1.6) * K, z0 + 0.6 * K), 0.75 * K, TIMBER,
                 mul(LOG, rng.uniform(0.9, 1.1)))
    return b, (74 * K, 74 * K), 30 * K


def barrow_downs():
    """FR I-7, I-8 'Fog on the Barrow-downs': on the crown of the downs (the downs themselves are the atlas's
    landform), green barrows, the greater ones ringed with standing stones; the great barrow with a dark door of
    stone in its side, where the wight lay; a single stone standing tall like a pointing finger; and on the way
    north two great stones leaning like the pillars of a headless door. Drawn ~1.6x. Original design."""
    b = B(781)
    rng = b.rng
    K = 1.6
    E = 175.0 * K
    MOUNDS = [(0, 0, 40, 20, 16), (-92, 58, 20, 10, 0), (86, -50, 24, 12, 10), (-62, -92, 17, 8, 0),
              (104, 84, 18, 9, 0), (-118, -14, 15, 7, 0), (30, 118, 14, 6, 0)]     # x, z, radius, height, ring stones

    def raw(x, z):
        y = 1.0 + 1.5 * fbm(x, z, 60, 3, 2.0)
        for (mx, mz, r, h, _) in MOUNDS:
            d = math.hypot(x - mx * K, z - mz * K) / (r * K)
            if d < 1.15:
                y += h * K * max(0.0, 1 - d * d) ** 0.6 + 1.2 * K * (1 - smooth(0.9, 1.15, d))
        return y
    ground = faded(raw, -E, E, -E, E, 40 * K)

    def paint(x, z, y, n):
        v = 0.88 + 0.14 * fbm(x, z, 30, 3, 5.0)
        return GRASSP, mul((0.8, 0.9, 0.64), v * (0.92 if n.y < 0.9 else 1.0))
    field(b, -E, E, -E, E, 88, 88, ground, paint)
    GREY = (0.6, 0.6, 0.57)

    def stone(x, z, h, w, lean=0.0, col=GREY):
        y = ground(x, z) - 2.0
        ico(b, (x, y + h / 2, z), w, STONE, mul(col, rng.uniform(0.85, 1.05)), squash=(0.55, h / w / 1.6, 0.42))
    # rings of standing stones about the greater barrows
    for (mx, mz, r, h, nring) in MOUNDS:
        for k in range(nring):
            a = math.tau * k / nring + rng.uniform(-0.08, 0.08)
            rr = r * K * 1.12
            stone(mx * K + rr * math.cos(a), mz * K + rr * math.sin(a), rng.uniform(13, 19) * K, rng.uniform(3.6, 5.0) * K)
    # the great barrow's door: two upright slabs, a lintel, the dark way in (facing south, +Z)
    dz = 40 * K * 0.82
    gy = ground(0, dz) - 1
    f = Frame(0, gy, dz, 0)
    for u in (-5.2 * K, 5.2 * K):
        obox(b, f, u - 1.4 * K, u + 1.4 * K, -2, 11 * K, -1.5 * K, 1.5 * K, STONE, mul(GREY, 0.95))
    obox(b, f, -7 * K, 7 * K, 11 * K, 13.4 * K, -1.8 * K, 1.8 * K, STONE, mul(GREY, 1.02))
    obox(b, f, -3.8 * K, 3.8 * K, -1, 10.6 * K, -1.0 * K, 0.6 * K, PAINT, (0.04, 0.04, 0.05), top=False)
    # the single standing stone like a finger, on its own knoll
    stone(104 * K, 84 * K - 4, 34 * K, 5.5 * K)
    # two great stones like the pillars of a headless door, on the way north (-Z)
    for u in (-7, 7):
        stone(-24 * K + u * 1.6 * K, -150 * K, 28 * K, 5.6 * K)
    # a few fallen and lesser stones about the crown
    for _ in range(10):
        x, z = rng.uniform(-150, 150) * K, rng.uniform(-150, 150) * K
        if any(math.hypot(x - mx * K, z - mz * K) < r * K * 1.4 for (mx, mz, r, _, _) in MOUNDS):
            continue
        stone(x, z, rng.uniform(5, 9) * K, rng.uniform(2.6, 3.8) * K)
    return b, (2 * E, 2 * E), 60 * K


def old_man_willow():
    """FR I-6 'The Old Forest': deep in the Forest, where the Withywindle winds slow and brown between ancient
    willows, a huge willow-tree, old and hoary, enormous: its sprawling branches go up like reaching arms with
    many long-fingered hands, its knotted and twisted trunk gapes in wide fissures, its roots sprawl into the
    water. Drawn many times life so that it stands above the Forest's own trees. Original design."""
    b = B(791)
    rng = b.rng
    E = 130.0

    def stream_x(z):
        return -30 + 34 * math.sin(z / 70.0 + 0.4)

    def raw(x, z):
        d = abs(x - stream_x(z))
        return 3 + 1.5 * fbm(x, z, 40, 3, 2.0) - 4.5 * (1 - smooth(6, 16, d)) + 2.5 * smooth(16, 60, d)
    ground = faded(raw, -E, E, -E, E, 30)

    def paint(x, z, y, n):
        v = 0.85 + 0.15 * fbm(x, z, 25, 3, 4.0)
        return GRASSP, mul((0.62, 0.74, 0.46), v)
    field(b, -E, E, -E, E, 44, 44, ground, paint)
    # the Withywindle: slow, dark brown water, winding through the glade
    ribbon(b, [(stream_x(z), z) for z in range(-130, 131, 8)], 16, ground, PAINT, (0.055, 0.04, 0.022), lift=0.5)
    BARK = (0.13, 0.11, 0.085)                   # (linear: a grey-brown, hoary)
    # (hoary greens: leaf() deepens them to the map trees' tone, these a little greyer than the Forest round about; a
    # pale grey-green kept out of leaf() caught the sky's sheen and stood on the map as a white ghost)
    # (and with room to spare: leaf() wants green over blue by 0.06, and a face shaded to 0.6 of a colour that only just
    # passed it stayed pale, so the dome's lower faces and the fronds' backs stood out as a white band)
    LEAF = (0.2, 0.29, 0.11)
    FROND = (0.24, 0.335, 0.14)

    def gnarl(pts, radii, col, n=8, seed=0.0):
        """A knotted limb: rings round a path, each pushed in and out by noise, joined with faces."""
        rings = []
        for i, p in enumerate(pts):
            p = Vector(p)
            t = (Vector(pts[min(i + 1, len(pts) - 1)]) - Vector(pts[max(i - 1, 0)])).normalized()
            ref = Vector((0, 1, 0)) if abs(t.y) < 0.9 else Vector((1, 0, 0))
            u = t.cross(ref).normalized()
            v = t.cross(u).normalized()
            ring = []
            for j in range(n):
                a_ = math.tau * j / n
                k = 1 + 0.22 * fbm(i * 1.7 + seed, j * 0.9, 1, 2, 1.0)
                ring.append(p + (u * math.cos(a_) + v * math.sin(a_)) * radii[i] * k)
            rings.append(ring)
        for i in range(len(rings) - 1):
            mid = (Vector(pts[i]) + Vector(pts[i + 1])) / 2
            for j in range(n):
                jj = (j + 1) % n
                q = [rings[i][j], rings[i][jj], rings[i + 1][jj], rings[i + 1][j]]
                nrm = arch.newell(q).normalized()
                b.face(q, PAINT, mul(col, 0.8 + 0.25 * max(0.0, nrm.y) + 0.1 * nrm.x), away=mid)
        b.face(rings[-1], PAINT, col, d=Vector(pts[-1]) - Vector(pts[-2]))
    # the great willow on the near bank: a huge knotted trunk, leaning, split by dark fissures, limbs like arms
    tx, tz = stream_x(10) + 34, 10.0
    ty = ground(tx, tz) - 3
    gnarl([(tx, ty, tz), (tx + 2, ty + 16, tz - 1), (tx + 5, ty + 34, tz - 2), (tx + 4, ty + 52, tz - 1)],
          [24, 19, 17, 18], BARK, n=10, seed=1.0)
    for (fx, fz, h0, h1) in ((-0.9, 0.45, 6, 44), (0.5, 0.86, 10, 38)):          # the fissures (one where Merry was caught)
        r_ = 20
        b.face([(tx + fx * r_ - 2.2 * fz, ty + h0, tz + fz * r_ + 2.2 * fx), (tx + fx * r_ + 2.2 * fz, ty + h0, tz + fz * r_ - 2.2 * fx),
                (tx + fx * (r_ - 2) + 1.2 * fz, ty + h1, tz + fz * (r_ - 2) - 1.2 * fx),
                (tx + fx * (r_ - 2) - 1.2 * fz, ty + h1, tz + fz * (r_ - 2) + 1.2 * fx)], PAINT, (0.01, 0.008, 0.006), d=(fx, 0, fz))
    for k in range(7):                                                     # roots, sprawling, some into the water
        a = math.tau * k / 7 + 0.4
        ex, ez = tx + 46 * math.cos(a), tz + 46 * math.sin(a)
        if k in (3, 4):
            ex, ez = stream_x(tz + 24 * math.sin(a)) + 2, tz + 30 * math.sin(a)
        mx, mz = tx + 26 * math.cos(a), tz + 26 * math.sin(a)
        gnarl([(tx + 14 * math.cos(a), ty + 10, tz + 14 * math.sin(a)), (mx, ground(mx, mz) + 5, mz),
               (ex, ground(ex, ez) + 0.5, ez)], [8, 5, 2.5], mul(BARK, 0.92), n=6, seed=k)
    tips = []
    for k in range(5):                                                     # the reaching limbs and their hands
        a = math.tau * k / 5 + rng.uniform(-0.2, 0.2)
        p1 = (tx + 4 + 30 * math.cos(a), ty + 92 + rng.uniform(-8, 10), tz + 30 * math.sin(a))
        p2 = (tx + 4 + 50 * math.cos(a + 0.12), ty + 124 + rng.uniform(-10, 12), tz + 50 * math.sin(a + 0.12))
        gnarl([(tx + 4, ty + 50, tz - 1), p1, p2], [11, 7, 4.5], BARK, n=7, seed=k + 3)
        for f in (-0.35, 0.0, 0.35):                                       # the long fingers
            e = (p2[0] + 22 * math.cos(a + f), p2[1] + rng.uniform(8, 22), p2[2] + 22 * math.sin(a + f))
            gnarl([p2, e], [3.2, 1.6], mul(BARK, 1.05), n=5, seed=k + f)
            tips.append(e)
        tips.append(p2)
    def willow_crown(CX, CY, CZ, CR, SQ, rings, fw, drop, sub=2):
        """A willow's crown: a dome (its underside dropped: the fronds hide it, and seen from above it caught the sky's
        sheen as a pale band) and the curtain of fronds streaming from all round it toward the ground."""
        f0 = len(b.F)
        ico(b, (CX, CY, CZ), CR, PAINT, LEAF, squash=(1.0, SQ, 1.0), sub=sub, jitter=0.06)
        keep = [i for i in range(f0, len(b.F)) if sum(b.V[j].y for j in b.F[i]) / len(b.F[i]) > CY + CR * SQ * 0.3]
        drop_ = set(range(f0, len(b.F))) - set(keep)
        b.F = [f for i, f in enumerate(b.F) if i not in drop_]
        b.M = [m for i, m in enumerate(b.M) if i not in drop_]
        for ring_k, (ra, n_) in enumerate(rings):
            for k in range(n_):
                a_ = math.tau * k / n_ + rng.uniform(-0.04, 0.04) + ring_k * 0.05
                r0 = CR * ra * 1.02
                x0, z0 = CX + r0 * math.cos(a_), CZ + r0 * math.sin(a_)
                y0 = CY + CR * SQ * math.sqrt(max(0.0, 1 - ra * ra)) - 3
                y1 = max(ground(x0, z0) + rng.uniform(4, 22) * drop[1], y0 - rng.uniform(*drop[0]))
                out = rng.uniform(0.08, 0.14) * CR
                w = rng.uniform(*fw)
                ox, oz = math.cos(a_), math.sin(a_)
                sx, sz = -oz, ox
                top = Vector((x0, y0, z0))
                midp = Vector((x0 + ox * out * 0.45, y0 - (y0 - y1) * 0.45, z0 + oz * out * 0.45))   # (hanging, not a sloping skirt that
                bot = Vector((x0 + ox * out, y1, z0 + oz * out))                                      # catches the sky like a roof)
                col = mul(LEAF if ring_k == 0 else FROND, rng.uniform(0.8, 1.0))
                for (pa, pb, wa, wb) in ((top, midp, w, w * 0.75), (midp, bot, w * 0.75, 0.5)):
                    qa = [pa + Vector((sx * wa, 0, sz * wa)), pa - Vector((sx * wa, 0, sz * wa))]
                    qb = [pb - Vector((sx * wb, 0, sz * wb)), pb + Vector((sx * wb, 0, sz * wb))]
                    b.face(qa + qb, PAINT, col, d=(ox, 0, oz))
                    b.face(qa + qb, PAINT, mul(col, 0.7), d=(-ox, 0, -oz))
    # the crown: one broad hoary dome over the limbs, its top lumpy with the limbs' hands, and its long curtain
    CX, CY, CZ, CR, SQ = tx + 4, ty + 128, tz, 86, 0.72
    for (lx, ly, lz) in tips[::2]:
        d = math.hypot(lx - CX, lz - CZ) / CR
        if d < 0.55:
            ico(b, (lx, CY + CR * SQ * math.sqrt(max(0.0, 1 - d * d)) - 6, lz), rng.uniform(16, 22), PAINT,
                mul(LEAF, rng.uniform(1.0, 1.12)), squash=(1.3, 0.5, 1.3), sub=1)
    willow_crown(CX, CY, CZ, CR, SQ, ((0.93, 76), (0.8, 56), (0.64, 40)), (4.5, 7.0), ((85, 125), 1.0))
    # lesser willows along both banks
    for k in range(9):
        z = -110 + k * 27 + rng.uniform(-6, 6)
        if abs(z - tz) < 45:
            continue
        side = 1 if k % 2 else -1
        x = stream_x(z) + side * rng.uniform(18, 28)
        y = ground(x, z) - 1
        h = rng.uniform(55, 80)
        lean = rng.uniform(-6, 6)
        gnarl([(x, y, z), (x + lean * 0.5, y + h * 0.3, z), (x + lean, y + h * 0.58, z)], [5.5, 4.2, 3.6], BARK, n=6, seed=k)
        willow_crown(x + lean, y + h * 0.62, z, h * 0.34, 0.75, ((0.93, 24), (0.75, 14)), (2.6, 4.2), ((h * 0.45, h * 0.6), 0.3), sub=1)
    return b, (2 * E, 2 * E), 240


def treebeard_hill():
    """TT III-4 'Treebeard': in Fangorn, a steep hill-side of rock rising from the trees, a great stair of broken
    shelves up its face, and on a ledge there Treebeard: tall as a tree, with a tall head and hardly any neck,
    clad in grey-green bark, long arms with seven-fingered hands, great feet; a sweeping grey beard, twiggy at the
    roots and mossy at the ends; deep eyes with a green light in them. Drawn many times life to stand above the
    Forest. Original design."""
    b = B(801)
    rng = b.rng
    E = 140.0

    def raw(x, z):
        # a steep hill of rock with a flat-topped shoulder (the ledge) on its front (+Z)
        d = math.hypot(x / 1.1, z + 20)
        hill = 120 * (1 - smooth(30, 120, d)) ** 0.8
        ledge = 70 * (1 - smooth(34, 52, math.hypot(x, z - 34)))
        return 3 + max(hill, ledge) + 6 * fbm(x, z, 30, 3, 2.0) * smooth(20, 80, d)
    ground = faded(raw, -E, E, -E, E, 30)

    def paint(x, z, y, n):
        if n.y < 0.75:
            return ROCKP, mul((0.42, 0.4, 0.37), 0.75 + 0.25 * n.y)
        return GRASSP, mul((0.55, 0.68, 0.42), 0.9 + 0.12 * fbm(x, z, 20, 3, 3.0))
    field(b, -E, E, -E, E, 56, 56, ground, paint)
    # the great stair: broken shelves up the front of the ledge
    for k in range(9):
        x = -18 + 4 * math.sin(k * 1.3)
        z = 92 - k * 6.4
        y = ground(x, z)
        obox(b, Frame(x, y - 3, z, 0.15), -9, 9, 0, 3.4, -3.2, 3.2, ROCKP, (0.4, 0.38, 0.35))
    # Treebeard on the ledge, built of knobbly faceted lumps like the map's trees (not smooth drums):
    # a living bole of green-and-grey bark, ridged and mossy, knotted at the joints.
    BARK = (0.085, 0.1, 0.055)                    # grey-green bark (linear: dark, or it reads pale)
    RIDGE = (0.05, 0.055, 0.035)
    SKIN = (0.08, 0.062, 0.04)
    BEARD = (0.15, 0.14, 0.1)
    MOSS = (0.045, 0.09, 0.03)
    LEAF = (0.2, 0.32, 0.12)                     # (leaf() deepens it to the map trees' green)
    fx, fz = 4.0, 34.0
    fy = ground(fx, fz) - 2

    def bark(k):
        return mul(BARK, rng.uniform(0.85, 1.15) * k)

    for sx in (-1, 1):                                                      # great feet, seven toes
        ico(b, (fx + sx * 16, fy + 4, fz + 6), 13, PAINT, SKIN, squash=(1.0, 0.45, 1.5), jitter=0.2)
        for t in range(7):
            a = -0.9 + t * 0.3
            ico(b, (fx + sx * 16 + 11 * math.sin(a), fy + 2, fz + 16 + 6 * math.cos(a)), 3.4, PAINT, SKIN,
                squash=(0.8, 0.6, 1.4), jitter=0.25)
        # legs like boles, knotted at the knee, the bark running down them
        hip, knee, ankle = (fx + sx * 13, fy + 86, fz), (fx + sx * 15, fy + 46, fz + 3), (fx + sx * 16, fy + 8, fz + 5)
        bole(b, hip, knee, 13, 11, PAINT, bark(1.0))
        bole(b, knee, ankle, 11, 12, PAINT, bark(0.95))
        ico(b, knee, 14, PAINT, bark(1.05), squash=(1, 0.9, 1), jitter=0.25)
        for q in range(5):
            a = math.tau * q / 5 + sx
            beam(b, (hip[0] + 11.5 * math.cos(a), hip[1], hip[2] + 11.5 * math.sin(a)),
                 (ankle[0] + 10 * math.cos(a), ankle[1] + 6, ankle[2] + 10 * math.sin(a)), 1.8, PAINT, RIDGE)
    # the body: a tall bole of knobbly lumps, ridged, tapering to the shoulders
    for k, (y, r) in enumerate([(92, 31), (122, 30), (150, 28), (178, 26), (204, 24)]):
        ico(b, (fx + rng.uniform(-2, 2), fy + y, fz + rng.uniform(-2, 2)), r, PAINT, bark(1.0 + 0.04 * k),
            squash=(1.0, 0.75, 0.82), sub=1, jitter=0.16)
    for q in range(14):                                                     # bark ridges, twisting a little
        a = math.tau * q / 14
        beam(b, (fx + 30 * math.cos(a), fy + 82, fz + 25 * math.sin(a)),
             (fx + 23 * math.cos(a + 0.35), fy + 214, fz + 19 * math.sin(a + 0.35)), 2.2, PAINT, RIDGE)
    for _ in range(10):                                                     # moss on the shoulders and the bole
        a = rng.uniform(0, math.tau)
        y = rng.uniform(100, 215)
        rr = 27 - (y - 100) * 0.04
        ico(b, (fx + rr * math.cos(a), fy + y, fz + rr * 0.85 * math.sin(a)), rng.uniform(4, 7), PAINT,
            mul(MOSS, rng.uniform(0.9, 1.25)), squash=(1, 0.6, 1), jitter=0.3)
    # the tall head, hardly any neck; a crown of twigs, a few leaves on them
    ico(b, (fx, fy + 242, fz - 1), 19, PAINT, bark(1.12), squash=(0.85, 1.45, 0.85), sub=1, jitter=0.12)
    ico(b, (fx, fy + 252, fz + 9), 12, PAINT, bark(1.0), squash=(1.5, 0.45, 0.7), jitter=0.15)   # the brow
    for _ in range(11):
        a = rng.uniform(0, math.tau)
        base = (fx + 9 * math.cos(a), fy + 262, fz - 1 + 8 * math.sin(a))
        tip = (base[0] + 14 * math.cos(a) * rng.uniform(0.5, 1), base[1] + rng.uniform(12, 24), base[2] + 14 * math.sin(a) * rng.uniform(0.5, 1))
        beam(b, base, tip, 1.6, PAINT, bark(0.9))
        ico(b, tip, rng.uniform(4, 6.5), PAINT, mul(LEAF, rng.uniform(0.85, 1.25)), jitter=0.25)
    for sx in (-1, 1):                                                      # deep eyes, a green light in them
        ico(b, (fx + sx * 6.5, fy + 246, fz + 14.2), 3.4, PAINT, (0.55, 0.65, 0.1))
        ico(b, (fx + sx * 6.5, fy + 246, fz + 15.4), 1.5, PAINT, (0.02, 0.02, 0.01))
    ico(b, (fx, fy + 236, fz + 16.5), 4.8, PAINT, bark(1.2), squash=(0.7, 1.5, 0.8), jitter=0.2)          # nose
    # the beard: sweeping grey, twiggy at the roots, mossy at the ends
    for k in range(22):
        u = (k - 10.5) / 10.5
        top = (fx + u * 12, fy + 231 - 4 * abs(u), fz + 15)
        mid = (fx + u * 15 + rng.uniform(-2, 2), fy + 196 + 8 * abs(u), fz + 24 + rng.uniform(0, 3))
        low = (fx + u * 16 + rng.uniform(-3, 3), fy + 146 + 26 * abs(u) + rng.uniform(-10, 6), fz + 28 + rng.uniform(0, 4))
        bole(b, top, mid, 2.8, 2.2, PAINT, mul(BEARD, rng.uniform(0.85, 1.1)), n=5)
        bole(b, mid, low, 2.2, 1.2, PAINT, mul(BEARD, rng.uniform(0.8, 1.0)), n=5)
        ico(b, low, 4.0, PAINT, mul(MOSS, rng.uniform(0.9, 1.3)), squash=(0.9, 1.5, 0.9), jitter=0.25)
    # long arms, knotted at elbow and wrist; the hands with seven fingers, one raised in greeting
    for sx in (-1, 1):
        sh = (fx + sx * 27, fy + 202, fz)
        el = (fx + sx * 46, fy + 150 + (44 if sx > 0 else 0), fz + 14)
        ha = (fx + sx * 54, fy + 110 + (104 if sx > 0 else 0), fz + 22)
        ico(b, sh, 12, PAINT, bark(1.05), jitter=0.2)
        bole(b, sh, el, 9, 7.5, PAINT, bark(1.0))
        ico(b, el, 10, PAINT, bark(1.1), jitter=0.25)
        bole(b, el, ha, 7.5, 6, PAINT, bark(0.95))
        ico(b, ha, 8.5, PAINT, bark(1.15), squash=(1, 1, 0.8), jitter=0.2)
        for t in range(7):
            a = (t - 3) * 0.28
            tip = (ha[0] + sx * 9 * math.cos(a), ha[1] + (16 if sx > 0 else -16) * math.cos(a), ha[2] + 15 * math.sin(a))
            beam(b, ha, tip, 1.9, PAINT, bark(1.15))
            ico(b, tip, 1.8, PAINT, bark(1.2))
    return b, (2 * E, 2 * E), 290


def eagles_eyrie():
    """The Hobbit ch. 6, 7: the eyrie of the Lord of the Eagles high on a mountain-side east of the Misty
    Mountains: a wide shelf of rock jutting from the slope, a sheer drop below it, the great eagles' nests of
    stick and branch upon it and the eagles at rest there; the morning view far over the lands below. Drawn
    many times life. Original design."""
    b = B(811)
    rng = b.rng
    E = 120.0

    def raw(x, z):
        # a crag thrust out from the mountain-side (behind, -Z), its top a broad flat shelf, its front a sheer face
        a = math.atan2(z + 10, x)
        lobes = 1 + 0.16 * math.sin(5 * a + 0.7) + 0.08 * math.sin(11 * a + 2.0)
        d = math.hypot(x / 1.25, (z + 10)) / lobes
        crag = 150 * (1 - smooth(40, 96, d)) ** 0.7                           # tapering, buttressed sides
        back = 150 * smooth(20, -100, z) * (1 - smooth(60, 118, abs(x)))      # running back into the mountain-side
        rough = 12 * fbm(x, z, 22, 3, 2.0) * smooth(36, 80, d)
        return max(crag, back) + rough + 2
    ground = faded(raw, -E, E, -E, E, 28)

    def paint(x, z, y, n):
        if n.y < 0.8:
            return ROCKP, mul((0.34, 0.32, 0.3), 0.7 + 0.3 * n.y)
        return ROCKP, mul((0.44, 0.42, 0.38), 0.95 + 0.08 * fbm(x, z, 15, 3, 3.0))
    field(b, -E, E, -E, E, 56, 56, ground, paint)
    STICK = (0.16, 0.11, 0.065)
    # the nests: great rings of woven branches on the shelf
    for (nx, nz, nr) in ((-24, 6, 15), (20, -4, 13), (0, 32, 11)):
        ny = ground(nx, nz)
        for k in range(26):
            a = math.tau * k / 26
            a2 = a + rng.uniform(0.35, 0.6)
            r1, r2 = nr * rng.uniform(0.85, 1.05), nr * rng.uniform(0.85, 1.05)
            beam(b, (nx + r1 * math.cos(a), ny + rng.uniform(0.5, 3.5), nz + r1 * math.sin(a)),
                 (nx + r2 * math.cos(a2), ny + rng.uniform(0.5, 3.5), nz + r2 * math.sin(a2)), 1.1, TIMBER, mul(STICK, rng.uniform(0.8, 1.2)))
        cyl(b, nx, nz, nr * 0.82, ny - 1, ny + 1.6, 12, PAINT, mul(STICK, 0.6))
    # the eagles at rest on the shelf's edge, looking out over the lands below
    for (ex, ez, yaw) in ((-12, 26, 0.2), (26, 18, -0.3)):
        ey = ground(ex, ez)
        f0 = Frame(ex, ey, ez, yaw)
        K2 = 2.0

        def f(u, v, w, f0=f0):
            return f0(u * K2, v * K2, w * K2)
        ico(b, f(0, 9, 0), 7 * K2, PAINT, (0.13, 0.085, 0.045), squash=(0.85, 1.25, 1.1))               # body
        ico(b, f(0, 18.5, 3), 3.6 * K2, PAINT, (0.42, 0.33, 0.18), squash=(1, 1, 1.15))                   # head, gold-brown
        ico(b, f(0, 18, 7), 1.5 * K2, PAINT, (0.55, 0.45, 0.1), squash=(0.6, 0.6, 1.6))                  # beak
        for sx in (-1, 1):                                                                               # folded wings
            ico(b, f(sx * 5.5, 9, -2), 5 * K2, PAINT, (0.1, 0.065, 0.035), squash=(0.35, 1.3, 1.4))
        ico(b, f(0, 2.5, -9), 3.5 * K2, PAINT, (0.1, 0.065, 0.035), squash=(0.8, 0.3, 1.6))              # tail
    return b, (2 * E, 2 * E), 170


def mirkwood_spiders():
    """The Hobbit ch. 8 'Flies and Spiders': deep in Mirkwood off the elf-path, a glade among great dark trees
    whose boughs are strung with the spiders' grey webs; the dwarves hang bound in silk from a high branch; the
    great spiders crouch on the webs and in the boughs. Drawn many times life to stand above the Forest's own
    trees. Original design."""
    b = B(821)
    rng = b.rng
    E = 120.0

    def raw(x, z):
        return 2 + 2 * fbm(x, z, 30, 3, 2.0)
    ground = faded(raw, -E, E, -E, E, 26)

    def paint(x, z, y, n):
        return GRASSP, mul((0.3, 0.36, 0.22), 0.85 + 0.15 * fbm(x, z, 20, 3, 4.0))
    field(b, -E, E, -E, E, 30, 30, ground, paint)
    BARK = (0.045, 0.04, 0.035)
    LEAF = (0.03, 0.06, 0.03)
    SILK = (0.6, 0.62, 0.64)
    # the great dark trees about the glade
    trees = []
    for k in range(9):
        a = math.tau * k / 9 + rng.uniform(-0.15, 0.15)
        r = rng.uniform(62, 86)
        x, z = r * math.cos(a), r * math.sin(a)
        h = rng.uniform(150, 190)
        y = ground(x, z) - 3
        cyl(b, x, z, rng.uniform(7, 9), y, y + h * 0.75, 9, PAINT, mul(BARK, rng.uniform(0.9, 1.15)))
        for q in range(4):                                                  # boughs
            qa = rng.uniform(0, math.tau)
            beam(b, (x, y + h * rng.uniform(0.45, 0.7), z), (x + 34 * math.cos(qa), y + h * rng.uniform(0.6, 0.78), z + 34 * math.sin(qa)),
                 2.6, PAINT, BARK)
        ox, oz = x / r, z / r                                               # crowns lean outward: the glade stays open
        for q in range(3):
            qa, qr = rng.uniform(-0.9, 0.9), rng.uniform(10, 26)
            cxo, czo = ox * math.cos(qa) - oz * math.sin(qa), oz * math.cos(qa) + ox * math.sin(qa)
            ico(b, (x + qr * cxo, y + h * rng.uniform(0.78, 0.95), z + qr * czo), rng.uniform(16, 21), PAINT,
                mul(LEAF, rng.uniform(0.85, 1.2)), squash=(1.2, 0.7, 1.2))
        trees.append((x, y, z, h))

    # webs: radial threads and a spiral, slung between neighbouring trees
    def web(p0, p1, sag, rings=6, spokes=12):
        cx, cy, cz = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2 - sag, (p0[2] + p1[2]) / 2
        span = math.dist(p0, p1) / 2
        ux, uz = (p1[0] - p0[0]) / (2 * span), (p1[2] - p0[2]) / (2 * span)

        def pt(r, t):
            return (cx + ux * r * math.cos(t), cy + r * 0.8 * math.sin(t), cz + uz * r * math.cos(t))
        for q in range(spokes):
            t = math.tau * q / spokes
            beam(b, (cx, cy, cz), pt(span, t), 0.35, PAINT, SILK)
        for k in range(1, rings + 1):
            r = span * k / rings
            for q in range(spokes):
                t0, t1 = math.tau * q / spokes, math.tau * (q + 1) / spokes
                beam(b, pt(r, t0), pt(r, t1), 0.25, PAINT, mul(SILK, 0.9))
    for k in range(len(trees)):
        if k % 3 == 2:
            continue
        (x0, y0, z0, h0), (x1, y1, z1, h1) = trees[k], trees[(k + 1) % len(trees)]
        hh = min(h0, h1) * 0.55
        web((x0, y0 + hh, z0), (x1, y1 + hh, z1), 6)
    # the dwarves hanging bound in silk from a high bough across the glade
    (xa, ya, za, ha), (xb, yb, zb, hb) = trees[1], trees[5]
    by = min(ya + ha * 0.68, yb + hb * 0.68)
    beam(b, (xa, by, za), (xb, by, zb), 3.0, PAINT, BARK)
    for k in range(6):
        t = (k + 1) / 7
        x, z = xa + (xb - xa) * t, za + (zb - za) * t
        drop = rng.uniform(22, 34)
        beam(b, (x, by, z), (x, by - drop, z), 0.35, PAINT, SILK)
        ico(b, (x, by - drop - 7, z), 5.5, PAINT, mul(SILK, rng.uniform(0.85, 1.0)), squash=(0.7, 1.6, 0.7))
    # the spiders: black bodies, long bent legs, on the webs and the glade floor
    for (sx, sz, onweb) in ((10, -14, False), (-26, 18, False), (34, 30, False)):
        sy = ground(sx, sz)
        ico(b, (sx, sy + 9, sz), 8, PAINT, (0.02, 0.018, 0.016), squash=(1.0, 0.75, 1.3))              # body
        ico(b, (sx, sy + 9, sz + 10), 4.5, PAINT, (0.025, 0.02, 0.018))                                # head
        for q in range(8):
            side = 1 if q < 4 else -1
            fz = (q % 4 - 1.5) * 5
            knee = (sx + side * 14, sy + 16, sz + fz * 1.4)
            foot = (sx + side * 24, sy + 0.5, sz + fz * 2.2)
            beam(b, (sx + side * 4, sy + 9, sz + fz * 0.5), knee, 1.0, PAINT, (0.025, 0.022, 0.02))
            beam(b, knee, foot, 0.9, PAINT, (0.025, 0.022, 0.02))
    return b, (2 * E, 2 * E), 200


def great_smials():
    """Prologue 'Concerning Hobbits' (and The Hobbit ch. 1, the Old Took): the Great Smials of Tuckborough in the
    Green Hill Country, the Tooks' ancestral home, a vast many-tunnelled smial delved into a long green ridge:
    tier upon tier of round windows along its face, many round doors, a great round door at the head of
    terraced steps, gardens and a wide lawn before it, hedges and trees about. The front looks south (+Z).
    Original design."""
    b = B(831)
    rng = b.rng
    E = 130.0
    WOOD = (0.42, 0.3, 0.2)
    GLASS = (0.95, 0.8, 0.45)
    DOORS = [(0.16, 0.36, 0.18), (0.55, 0.2, 0.15), (0.75, 0.6, 0.2), (0.2, 0.3, 0.55)]

    def ridge_face(x):                                   # where the ridge's face stands (its line bows forward)
        return -18 + 10 * (1 - (x / 110) ** 2)

    # the face is three terraces stepped back into the hill, each a whitewashed wall under a turf ledge
    TOP = (12, 22, 32)
    WIDE = (94, 76, 56)

    def terraces(x, z, fz):
        h, d = 0.0, fz - z
        for t in range(3):
            d0 = 8 * t + 4.1                            # (the step lies just behind the wall's line; a turf cap bridges it)
            if d > d0:
                h = max(h, TOP[t] * (1 - smooth(WIDE[t] - 4, WIDE[t] + 8, abs(x))) * (1 - smooth(d0 + 12, d0 + 40, d)))
        return h

    def raw(x, z):
        fz = ridge_face(x)
        # (the ridge's back is no loaf: knolls and hollows along it, its ends falling away in spurs)
        ends = 1 - smooth(48 + 14 * math.sin(z / 23), 126, abs(x))
        crest = 46 * ends * smooth(fz + 2, fz - 46, z) * (1 - smooth(-110, -150, z) * 0.4)
        crest *= 1 + 0.22 * fbm(x, z, 55, 3, 7.0) * smooth(fz - 12, fz - 40, z)
        lawn = 2 + 0.8 * fbm(x, z, 30, 2, 2.0)
        return max(lawn, crest, terraces(x, z, fz)) + 4 * fbm(x, z, 24, 3, 3.0) * smooth(fz - 28, fz - 44, z)
    ground = faded(raw, -E, E, -E, E, 26)

    def paint(x, z, y, n):
        v = 0.88 + 0.14 * fbm(x, z, 30, 3, 4.0)
        return GRASSP, mul((0.78, 0.9, 0.6), v * (0.92 if n.y < 0.85 else 1.0))
    field(b, -E, E, -E, E, 64, 64, ground, paint)

    def disc(x, y, z, r, col, n=12, mat=PAINT):
        b.face([(x + r * math.cos(t), y + r * math.sin(t), z) for t in [math.tau * k / n for k in range(n)]],
               mat, col, d=(0, 0, 1))
    # the face of the smial: three tiers of whitewashed wall stepping back into the hill, turf over each,
    # round windows along every tier, round doors on the lower two
    def wall_z(x, t):
        return ridge_face(x) - 8 * t + 0.4
    DOOR_X = (-64, -36, 36, 64)
    for t in range(3):
        W, y0, y1 = WIDE[t], (-1 if t == 0 else TOP[t - 1] - 0.5), TOP[t] + 0.25
        n = math.ceil(2 * W / 8)
        for k in range(n):
            x0, x1 = -W + 2 * W * k / n, -W + 2 * W * (k + 1) / n
            z0, z1 = wall_z(x0, t), wall_z(x1, t)
            b.face([(x0, y0, z0), (x1, y0, z1), (x1, y1, z1), (x0, y1, z0)], WHITE,
                   mul((0.74, 0.68, 0.56), rng.uniform(0.9, 1.04)), d=(0, 0, 1))
            b.face([(x0, y1, z0), (x0, y1, z0 - 5.2), (x1, y1, z1 - 5.2), (x1, y1, z1)], GRASSP,
                   mul((0.72, 0.84, 0.55), rng.uniform(0.92, 1.05)), d=(0, 1, 0))
        wy = (TOP[t - 1] if t else 0) + (7.5 if t == 0 else 5.2)
        step = (9, 10, 11)[t]
        for x in range(-W + 8, W - 6, step):
            if t == 0 and (abs(x) < 13 or any(abs(x - dx) < 6.5 for dx in DOOR_X)):
                continue
            if t == 1 and any(abs(x - dx) < 6.5 for dx in (-22, 22)):
                continue
            zf = wall_z(x, t) + 0.3
            disc(x, wy, zf, 2.4, WOOD, 12)
            disc(x, wy, zf + 0.06, 1.95, GLASS if rng.random() < 0.35 else (0.12, 0.1, 0.08), 12)
    for t, xs in ((0, DOOR_X), (1, (-22, 22))):                         # side doors
        for x in xs:
            zf = wall_z(x, t) + 0.3
            yb = TOP[t - 1] if t else 0
            disc(x, yb + 3.6, zf, 3.4, WOOD, 14)
            disc(x, yb + 3.6, zf + 0.06, 2.9, rng.choice(DOORS), 14)
    # the great round door at the head of three steps, a porch on posts before it
    zf = wall_z(0, 0) + 0.3
    disc(0, 6.9, zf, 4.9, WOOD, 18)
    disc(0, 6.9, zf + 0.06, 4.3, (0.16, 0.36, 0.18), 18)
    ico(b, (0, 6.9, zf + 0.5), 0.5, PAINT, (0.85, 0.7, 0.25))        # the brass knob
    for k in range(3):
        obox(b, Frame(0, 0, zf + 1.6 + k * 2.4, 0), -7 - k * 1.5, 7 + k * 1.5, -2, 0.8 * (3 - k), -1.2, 1.2, WHITE,
             (0.8, 0.76, 0.68))
    for sx in (-1, 1):
        obox(b, Frame(sx * 10, 0, zf + 5, 0), -0.7, 0.7, 0, 12.5, -0.7, 0.7, PAINT, WOOD)
    gable(b, Frame(0, 12.5, zf + 3, math.pi / 2), 8, 24, 0.5, 30, PAINT, THATCH, WOOD, (0.9, 0.78, 0.55))
    # gardens: flower beds in front of the face, a lawn, hedges, trees about
    for x in range(-90, 91, 12):
        if abs(x) < 16:
            continue
        zf = ridge_face(x) + 6
        obox(b, Frame(x, 1.5, zf, 0), -4.5, 4.5, 0, 1.2, -2, 2, PAINT,
             rng.choice([(0.85, 0.3, 0.3), (0.9, 0.8, 0.3), (0.75, 0.45, 0.8), (0.95, 0.95, 0.9)]))
    for x in range(-110, 111, 6):                                      # the hedge along the lawn's edge
        if abs(x) < 14:
            continue
        ico(b, (x, 3.2, 62 + 4 * math.sin(x / 17)), 3.0, PAINT, (0.08, 0.16, 0.05), squash=(1.2, 0.85, 1.2))
    for _ in range(22):                                                # trees along the ridge's back
        x = rng.uniform(-100, 100)
        z = ridge_face(x) - rng.uniform(42, 90)
        tree(b, x, ground(x, z) + LIFT, z, rng.uniform(12, 17), rng.uniform(4.5, 6.5), rng.choice(GREENS))
    for _ in range(26):
        x, z = rng.uniform(-125, 125), rng.uniform(-125, 125)
        if -40 < z - ridge_face(x) < 70 and abs(x) < 112:
            continue
        tree(b, x, ground(x, z) + LIFT, z, rng.uniform(12, 18), rng.uniform(4.5, 6.5), rng.choice(GREENS))
    return b, (2 * E, 2 * E), 70


def michel_delving():
    """FR Prologue 'Concerning Hobbits' and 'Of the Ordering of the Shire'; RotK Appendix B: Michel Delving on the
    White Downs, the chief township of the Shire, where the Mayor dwelt; the Mathom-house; the Free Fair on the White
    Downs at Lithe. The East Road runs through the town along X (the map's own road); the downs rise behind it (-Z),
    their white chalk showing where the holes are delved; houses along the road, a market by it, the fair-field
    below (+Z). Original design."""
    b = B(851)
    rng = b.rng
    E = 200.0
    CHALK = (0.86, 0.84, 0.77)
    DOORS = [(0.16, 0.36, 0.18), (0.55, 0.2, 0.15), (0.75, 0.6, 0.2), (0.2, 0.3, 0.55), (0.45, 0.25, 0.45)]
    WOOD = (0.42, 0.3, 0.2)

    def face_z(x):                                    # where the downs' face stands, wandering
        return -44 + 10 * math.sin(x / 70 + 0.6) + 5 * math.sin(x / 27)
    HOLES = [x for x in range(-162, 163, 36) if abs(x) > 30]           # (green bank between: each its own delving)
    NOTCH = [(x, 8.5, 12.0) for x in HOLES] + [(0.0, 19.0, 17.0)]      # (x, half width, depth): the Town Hole wider

    def raw(x, z):
        fz = face_z(x)
        # (rolling downs, higher and lower along their length, not one flat-topped bank)
        down = (42 * smooth(fz + 6, fz - 70, z) * (1 + 0.3 * fbm(x, z, 70, 3, 5.0) + 0.12 * math.sin(x / 45 + 1.3))
                * (1 - 0.25 * smooth(-130, -195, z)) * (1 - 0.35 * smooth(80, 190, x)))
        lawn = 2 + 0.8 * fbm(x, z, 40, 2, 2.0)
        y = max(lawn, down)
        for (hx, hw, hd) in NOTCH:                    # the delvings: notches cut back into the chalk
            if abs(x - hx) < hw + 4 and z > fz - hd - 4:
                t = smooth(hw + 4, hw, abs(x - hx)) * smooth(fz - hd - 4, fz - hd, z)
                y = y + (lawn - y) * t
        return y
    ground = faded(raw, -E, E, -E, E, 30)

    def paint(x, z, y, n):
        v = 0.9 + 0.14 * fbm(x, z, 30, 3, 4.0)
        fz = face_z(x)
        cut = any(abs(x - hx) < hw + 3 and z > fz - hd - 5 for (hx, hw, hd) in NOTCH)
        if y > 2.6 and ((cut and n.y < 0.86) or n.y < 0.45):
            return WHITE, mul(CHALK, v)                         # the white chalk, where the holes are delved
        if y > 30 and n.y > 0.8 and fbm(x, z, 22, 2, 9.0) > 0.42:
            return WHITE, mul(CHALK, v * 0.95)                  # the chalk showing through the thin turf on the crest
        return GRASSP, mul((0.64, 0.74, 0.46), v * (0.86 + 0.14 * n.y))
    field(b, -E, E, -E, E, 80, 80, ground, paint, jitter=0.15)

    def disc(x, y, z, r, col, n=12):
        b.face([(x + r * math.cos(t), y + r * math.sin(t), z) for t in [math.tau * k / n for k in range(n)]],
               PAINT, col, d=(0, 0, 1))
    # the holes: a round door at the back of each notch, round windows beside it, a chimney on the down above
    for hx in HOLES:
        zb = face_z(hx) - 12 + 0.6
        disc(hx, 4.6, zb, 4.2, WOOD, 14)
        disc(hx, 4.6, zb + 0.06, 3.6, rng.choice(DOORS), 14)
        for sx in (-1, 1):
            disc(hx + sx * 6.6, 6.4, zb, 1.9, WOOD, 10)
            disc(hx + sx * 6.6, 6.4, zb + 0.06, 1.5, (0.95, 0.8, 0.45) if rng.random() < 0.4 else (0.12, 0.1, 0.08), 10)
        cx, cz = hx + rng.uniform(-4, 4), face_z(hx) - 24
        cy = ground(cx, cz)
        obox(b, Frame(cx, cy - 1, cz, 0), -1.4, 1.4, 0, 6, -1.4, 1.4, PAINT, (0.55, 0.42, 0.34))
    # the Town Hole: the Mayor's great round door under a pillared porch, the Shire's flag over it
    zb = face_z(0) - 17 + 0.6
    disc(0, 7.0, zb, 6.6, WOOD, 18)
    disc(0, 7.0, zb + 0.06, 5.8, (0.14, 0.34, 0.16), 18)
    ico(b, (0, 7.0, zb + 0.6), 0.6, PAINT, (0.85, 0.7, 0.25))
    for sx in (-1, 1):
        disc(sx * 11, 8, zb, 2.4, WOOD, 10)
        disc(sx * 11, 8, zb + 0.06, 1.9, (0.95, 0.8, 0.45), 10)
        obox(b, Frame(sx * 9, 0, zb + 9, 0), -0.9, 0.9, 0, 14, -0.9, 0.9, PAINT, (0.9, 0.88, 0.82))
    gable(b, Frame(0, 14, zb + 6, math.pi / 2), 10, 22, 0.5, 30, PAINT, THATCH, WOOD, (0.9, 0.78, 0.55))
    py = ground(0, face_z(0) - 30)
    obox(b, Frame(0, py, face_z(0) - 30, 0), -0.5, 0.5, 0, 22, -0.5, 0.5, PAINT, (0.4, 0.3, 0.22))
    obox(b, Frame(5.5, py + 16, face_z(0) - 30, 0), -5, 5, 0, 6, -0.2, 0.2, PAINT, (0.85, 0.72, 0.2))
    obox(b, Frame(5.5, py + 18, face_z(0) - 29.7, 0), -1.6, 1.6, 0, 2, -0.2, 0.2, PAINT, (0.55, 0.18, 0.12))
    # the Mathom-house: long and low, whitewashed under a deep thatch, its sign by the door
    house2(b, Frame(-78, 0, 30, math.pi / 2), 16, 48, 9, 46, WHITE, THATCH, (0.92, 0.9, 0.84), (0.9, 0.78, 0.55), base=-3)
    obox(b, Frame(-78, 0, 30 - 10, 0), -0.4, 0.4, 0, 12, 8.6, 9.4, PAINT, (0.4, 0.3, 0.22))
    obox(b, Frame(-78, 0, 30 - 10, 0), -4.5, 4.5, 9, 13, 9.0, 9.6, PAINT, (0.75, 0.6, 0.3))
    # houses along the road, in gardens behind hedges
    for x in range(-176, 177, 19):
        if abs(x) < 30 or -98 < x < -58 or 40 < x < 86:
            continue
        for side in (-1, 1):
            if rng.random() < 0.35 or (side < 0 and face_z(x) > -40):
                continue
            z = side * rng.uniform(15, 22)
            house2(b, Frame(x + rng.uniform(-3, 3), 0, z, rng.uniform(-0.15, 0.15)), rng.uniform(10, 13), rng.uniform(13, 17),
                   rng.uniform(5, 6.5), rng.uniform(40, 48), WHITE, THATCH, (0.9, 0.86, 0.78), mul((0.9, 0.78, 0.55), rng.uniform(0.85, 1.05)),
                   base=-3)
            for k in range(-2, 3):
                ico(b, (x + k * 4, 2.6, z - side * 9), 2.3, PAINT, (0.1, 0.17, 0.06), squash=(1.2, 0.85, 1.2))
    # the market by the road: stalls under striped awnings
    AWN = [(0.8, 0.25, 0.2), (0.9, 0.75, 0.25), (0.25, 0.42, 0.7), (0.3, 0.55, 0.3), (0.92, 0.9, 0.84)]
    for k in range(6):
        sx, sz = 50 + (k % 3) * 13, 22 + (k // 3) * 14
        for (px, pz) in ((-4, -3), (4, -3), (-4, 3), (4, 3)):
            obox(b, Frame(sx + px, 0, sz + pz, 0), -0.4, 0.4, 0, 6, -0.4, 0.4, PAINT, WOOD)
        gable(b, Frame(sx, 6, sz, 0), 9, 7, 0.2, 22, PAINT, PAINT, AWN[k % 5], AWN[(k + 2) % 5], base=-0.2)
    # the Free Fair below the town: a tall pole with streamers, booths and pavilions round a green
    fx, fz = 112, 118
    obox(b, Frame(fx, 0, fz, 0), -0.6, 0.6, 0, 30, -0.6, 0.6, PAINT, (0.9, 0.88, 0.8))
    for k in range(6):
        a = math.tau * k / 6
        beam(b, (fx, 29, fz), (fx + 14 * math.cos(a), 6, fz + 14 * math.sin(a)), 0.35, PAINT, AWN[k % 5])
    for k in range(9):
        a = math.tau * k / 9 + 0.3
        tx, tz = fx + 40 * math.cos(a), fz + 30 * math.sin(a)
        if k % 3 == 0:
            cone(b, tx, tz, 7, 0, 14, 10, PAINT, AWN[k % 5])
        else:
            gable(b, Frame(tx, 5, tz, a), 8, 10, 0.2, 30, PAINT, PAINT, AWN[(k + 1) % 5], AWN[k % 5], base=-5)
    # trees about the town and on the downs
    for _ in range(140):
        x, z = rng.uniform(-E + 12, E - 12), rng.uniform(-E + 12, E - 12)
        if abs(z) < 30 or (z > face_z(x) - 30 and z < 0) or math.hypot(x - fx, z - fz) < 52 or (40 < x < 90 and z < 46):
            continue
        if rng.random() < 0.55:
            continue
        tree(b, x, ground(x, z) + LIFT, z, rng.uniform(11, 17), rng.uniform(4, 6.5), rng.choice(GREENS))
    return b, (2 * E, 2 * E), 60


def _late(mod, name):
    """A piece built in a module of its own (which imports this one's helpers): looked up when it is built."""
    def fn():
        return getattr(__import__(mod), name)()
    fn.__name__ = name
    return fn


CATALOG = [
    # id, fn, culture, kind, hero_for, notes
    ("minas-tirith", minas_tirith, "gondor", "city", "place/minas-tirith",
     "v2. RotK V-1: seven circles delved into the knee of Mindolluin, each wall with a gate set to and fro (staggered "
     "south and north), round towers on the walls, the first wall's face black; the rock pier like a ship's keel "
     "dividing every circle but the first, its top level with the Citadel and crowned with a battlement (drawn as "
     "pale stepped strata); houses in rows on every terrace; the Citadel with the Court of the Fountain, the withered "
     "White Tree, the Tower Hall and the white Tower of Ecthelion (fifty fathoms) with its silver pinnacle and the "
     "Stewards' banner; Mindolluin's layered shoulder behind, snow above. Rock texture from CC0 Poly Haven "
     "rock_face_03 (re-toned). Original layout."),
    ("edoras", edoras, "rohan", "city", "place/edoras",
     "v2. TT III-6: a green hill girdled by a dike, a mighty green wall and a thorny fence, the gate between timber "
     "towers; a broad way paved with hewn stones winding up past many wooden houses in short flights of steps, a "
     "stream in a stone channel beside it; at the crown a green terrace under a high platform, the spring and basin "
     "at its foot, a high broad stair with stone seats at the top; Meduseld on the platform, its roof seeming "
     "thatched with gold, gilded door-posts, carved gables. Terraced hill with house rows on the ledges. Grass from "
     "CC0 ambientCG Grass004 (re-toned). Original design."),
    ("helms-deep", helms_deep, "rohan", "fortress", "place/helms-deep",
     "TT III-7: the gorge cut back into the mountains under the Thrihyrne's three horns to the Glittering Caves, the "
     "Hornburg on its rock at the end of the east cliff (curtain, towers, the great tower, a hall, the gate and its "
     "walled causeway), the Deeping Wall from it across the mouth with the stream's culvert and stairs behind, the "
     "Deeping-coomb before it and Helm's Dike with its ditch. Its mountains run on into the map's walls at the sides "
     "and back. Original design."),
    ("rivendell", rivendell, "elf", "town", "place/rivendell",
     "v3. FR II-1 'Many Meetings', Hobbit ch. 3 'A Short Rest': the Last Homely House in the deep hidden valley of "
     "the Bruinen, built from the elven kit: garden terraces with curving walls and arched windows stepping up the "
     "valley's southern side; a tall hall whose gable looks over the valley, wings, a round hall, galleries, the porch "
     "on the east side, a tall white tower and turrets with needle spires, pavilions on the bastions; a stream falling "
     "from the valley wall into a pool and down the terraces under little bridges, falls down the far wall; pines on "
     "the heights, garden trees some turning gold; the narrow stone bridge without a parapet. Laid on the atlas's "
     "own valley (sites/rivendell.json). Original design."),
    ("caras-galadhon", caras_galadhon, "elf", "city", "place/caras-galadhon",
     "v2. FR II-7 'The Mirror of Galadriel': beyond a fosse and a white bridge a green wall whose ends overlap at the "
     "gate, round a green hill thronged with mallorns standing like living towers: few and very great, silver-grey "
     "trunks, golden leaves in many tiers, white flets on several levels with white stairs; a white paved way up to "
     "the lawn and its fountain; on the lawn's south side the mightiest tree, a wide white ladder beside it, the high "
     "flet and the hall. Grass from CC0 ambientCG Grass004. Original design."),
    ("grey-havens", grey_havens, "elf", "haven", "place/grey-havens",
     "v2. RotK VI-9, Appendices A and B: Mithlond, built from the elven kit: a haven held between a long curving mole "
     "and a shorter one, lighthouses at its mouth; a white quay with an arcade along the shore, arcaded piers, swan "
     "ships moored and one standing out to sea; the halls of the Havens on two terraces, Círdan's at their head, a "
     "round hall, tall towers, houses on the slopes, a tower on the headland. Laid on the atlas's own shore "
     "(sites/grey-havens.json). Original design."),
    ("hobbiton", hobbiton, "hobbit", "village", "place/hobbiton",
     "v2. Hobbit ch. 1, FR I-1, Prologue, RotK VI-9: the Hill with Bag End under its brow, the perfectly round green "
     "door with a brass knob in the middle and deep-set round windows on the left-hand side over the garden; the "
     "holes of Bagshot Row along their lane, coloured round doors, flower beds and hedges; the Party Field and the "
     "Party Tree; long low thatched houses with round windows; the Water with the mill and its wheel and the bridge; "
     "fields beyond. Grass from CC0 ambientCG Grass004. Original design."),
    ("bree", bree, "northmen", "town", "place/bree",
     "FR I-9: about a hundred stone houses on the hill's western side, a deep dike with a thick hedge round more than "
     "half a circle, gates on the Road, the three-storey Prancing Pony. Original design."),
    ("lake-town", lake_town, "northmen", "town", "place/lake-town",
     "v2. Hobbit ch. 10 'A Warm Welcome', ch. 14: Esgaroth out on the lake on great piles of forest trees, quarters of "
     "timber decking parted by canals and joined by walkways, piles along every edge; the market-pool in the middle, "
     "ringed by the greater houses on tall piles and by quays with steps down to the water; the Master's great house; "
     "the great wooden bridge to the shore with a gate at the town's end; boats. No water surface in the model: it "
     "stands in the map's lake. Original design."),
    ("dol-amroth", dol_amroth, "gondor", "fortress", "place/dol-amroth",
     "v2. RotK V-1, V-9: the Prince's castle on a promontory over the sea: white walls and towers, a stepped great "
     "keep with corner turrets and lit windows, the Prince's tall tower, blue swan banners; a gatehouse and a little "
     "town up the road to it; the haven with swan-prowed ships at the seaward tip (on the map the sea lies only "
     "there). Original design."),
    ("pelargir", pelargir, "gondor", "haven", "place/pelargir",
     "RotK V-9: the walled haven of Gondor on the Anduin with quays and ships. Original design."),
    ("elvenking-halls", elvenking_halls, "elf", "hall", "place/elvenking-halls",
     "Hobbit ch. 8-9: a great cave-gate in a wooded hill, a river at its foot and a bridge to the gates. Original design."),
    ("beorns-hall", _late("northern_pieces", "beorns_hall"), "beorning", "hall", "place/beorns-hall",
     "v2. Hobbit ch. 7 'Queer Lodgings': a belt of tall old oaks and a great thorn-hedge with a wide wooden gate; "
     "within, the long low wooden house of unshaped logs, its great hall with a smoke-louvre over the hearth and a "
     "porch on pillars of single tree-trunks, wings round three sides of the yard; thatched barns, stables and sheds, "
     "ricks, a paddock; rows and rows of straw bee-hives inside the hedge on the south side among flower-beds; meadows "
     "of clover and heather outside. Original design."),
    ("town-gondor", town_gondor, "gondor", "town", None, "Walled white town with round towers, keep and slate roofs."),
    ("village-gondor", village_gondor, "gondor", "village", None, "White houses, a watch-tower and fields."),
    ("fort-gondor", fort_gondor, "gondor", "fortress", None, "Square fort with corner towers, gatehouse and keep."),
    ("rammas-gate", _late("gondor_pieces", "rammas_gate"), "gondor", "fortress", ["place/forannest", "place/causeway-forts"],
     "RotK V-1, V-4: a gate in the Rammas Echor, the out-wall of the Pelennor: the wall's battlements and square towers, "
     "the gate-house between two great round towers, the arch and its dark doors, the Stewards' white banner; within, "
     "the fort that guards it, a square keep under slate, barracks and stables, a walled yard. Forannest, the North "
     "Gate, and the Causeway Forts on the road from Osgiliath. The wall runs on as the map's own. Original design."),
    # The realms in their days of power (arnor_pieces.py): whole cities the political map of the Third Age shows in
    # place of their ruins (client/src/atlas/period.js); no place of their own (the place keeps its ruin).
    ("annuminas-whole", _late("arnor_pieces", "annuminas_whole"), "arnor", "city", None,
     "LotR Appendix A I(ii)-(iii); UT 'The Palantíri': Annúminas, the city of the Kings of Arnor at the foot of Lake "
     "Evendim, as it stood until the realm was divided (TA 861): quays and two moles on the lake, a beacon-tower; a "
     "ring of walls with many towers and the great south gate; on a raised court the King's House with its colonnade "
     "and the Tower of the chief palantír of the North; streets of houses under slate. The ruin's layout, whole. "
     "Original design."),
    ("fornost-whole", _late("arnor_pieces", "fornost_whole"), "arnor", "city", None,
     "LotR Appendix A I(iii)-(iv), Prologue: Fornost Erain, Norbury of the Kings, on the North Downs, the seat of the "
     "kings of Arthedain (TA 861-1974): the ring wall about the crown of the down, its gate to the south, towers under "
     "slate, the kings' hall, the keep and a tall tower with the kings' banner, the city's houses. The ruin's layout, "
     "whole. Original design."),
    ("amon-sul", _late("arnor_pieces", "amon_sul"), "arnor", "fortress", None,
     "FR I-11, LotR Appendix A I(iii): the great watch-tower of Amon Sûl on Weathertop, where the chief palantír of the "
     "North was kept, before it was burned and broken (TA 1409): the ring of walls about the hill's top with seven "
     "towers, a hall within, the great round tower with the stone's chamber under its crown. Original design."),
    ("tharbad-whole", _late("arnor_pieces", "tharbad_whole"), "arnor", "town", None,
     "UT 'The History of Galadriel and Celeborn', LotR Appendix A: Tharbad, the fortified town and river-port at the "
     "crossing of the Greyflood, kept by Arnor and Gondor together, before the floods ruined it (TA 2912): the long "
     "bridge of many arches, the causeways over the fens, the bridge-towers, the walled towns on both banks with their "
     "quays and boats. The ruin's layout, whole. Original design."),
    ("osgiliath-whole", _late("arnor_pieces", "osgiliath_whole"), "gondor", "city", None,
     "LotR Appendix A I(iv), RotK V-4: Osgiliath, the Citadel of the Stars, chief city of Gondor, on both banks of the "
     "Anduin before the Kin-strife burned it (TA 1437): the great bridge with its towers and mid-stream gate, the "
     "quays, walled quarters of streets, towers and domed halls, colonnades from the bridge-heads, and the Dome of "
     "Stars where the palantír was kept. The ruin's layout, whole. Original design."),
    ("town-rohan", town_rohan, "rohan", "town", None, "Palisaded hill town of timber halls with thatch and a chief's hall."),
    ("village-rohan", village_rohan, "rohan", "village", None, "Timber and thatch steading with a fence and fields."),
    ("town-northmen", town_northmen, "northmen", "town", None, "Dale-like walled town of stone and timber with towers."),
    ("village-northmen", _late("northern_pieces", "village_northmen"), "northmen", "village", None,
     "v2. FR I-9, I-11: a village of the Bree-land (Staddle, Combe, Archet; the Edain's in the First Age): grey stone "
     "houses under steep thatch along a winding lane, garden walls and hedges, the green with its great tree and "
     "well, a smithy, a barn and ricks, a few hobbit-holes in the bank above, hedged fields. Original design."),
    ("village-hobbit", _late("shire_villages", "village_hobbit"), "hobbit", "village", None,
     "v3. Prologue, FR I-1: the hill village: a long bank with two rows of hobbit-holes, chimneys through its turf; "
     "a lane of long low thatched houses with round doors and windows, gardens and hedges; a green with a great tree, "
     "an orchard, hedged fields. Original design."),
    ("village-hobbit-lane", _late("shire_villages", "village_hobbit_lane"), "hobbit", "village", None,
     "Prologue, FR I-4, RotK VI-8: the lane village on a road: thatched houses both sides behind gardens and hedges, "
     "the inn on the green with its sign, the pond, a bank of holes, orchards, hedged fields. Original design."),
    ("village-hobbit-water", _late("shire_villages", "village_hobbit_water"), "hobbit", "village", None,
     "Prologue, FR I-1: the mill-pond village: the pond with willows and reeds, the stone mill and its wheel on the "
     "leat, a little bridge, houses round the pond and along the lane, a bank of holes, hedged fields. Original design."),
    ("haven-elven", haven_elven, "elf", "haven", None,
     "v2. From the elven kit: a quay and a curving mole with a lighthouse, an arcaded pier, swan ships, a hall and "
     "houses on a terrace, a tower and a pavilion."),
    ("town-elven", town_elven, "elf", "town", None, "White halls and slender towers among tall trees."),
    ("haven-gondor", haven_gondor, "gondor", "haven", None, "Harbour of Gondor: quays, ships, tower and houses."),
    ("dunharrow", dunharrow, "rohan", "fortress", "place/dunharrow",
     "RotK V-3 'The Muster of Rohan': at the head of Harrowdale the road climbs the cliff in seven zig-zag legs, now "
     "on the left hand, now on the right, with a low kerb; at every turn a squat carved Púkel-man sitting "
     "cross-legged, stumpy arms folded on a fat belly, dark eye-holes. Above, the Firienfeld, a high green field "
     "with heather, divided by a double line of unshapen standing stones that dwindle into the dark pines of the "
     "Dimholt under the black wall of the Dwimorberg, with the Dark Door at its foot and the pillar of stone before "
     "it; the muster's tents and booths in rows on both halves of the field, the king's pavilion with a green "
     "banner; the Snowbourn on the valley floor. The field is at the origin, the valley floor ~96 m below. Rock and "
     "grass from CC0 Poly Haven rock_face_03 / ambientCG Grass004 (re-toned). Original design."),
    ("erech", erech, "gondor", "landmark", "place/erech",
     "RotK V-2 'The Passing of the Grey Company': the Hill of Erech, a rounded green hill in the vale at the "
     "mountains' foot, and on its top the black Stone, round as a great globe, the height of a man though half "
     "buried (drawn about four times life so it reads), with a ring of worn ground about it and a path winding up; "
     "the Morthond springing from a dark cleft in the rocky foot of the mountains behind and running down the vale "
     "past the hill; the empty houses of the folk who fled, and trees. Grass and rock from CC0 ambientCG Grass004 / "
     "Poly Haven rock_face_03 (re-toned). Original design."),
    ("cair-andros", cair_andros, "gondor", "fortress", "place/cair-andros",
     "RotK V-1, V-10 'The Black Gate Opens'; LotR Appendix A (refortified by Túrin II); the ship-shape from "
     "Unfinished Tales, 'Cirion and Eorl': the isle in the Anduin shaped like a great ship, its high rocky prow "
     "pointing north (-Z, upstream) and the white foam breaking on sharp rocks at its point and trailing long down "
     "both sides; white walls with merlons along the cliff-tops and towers under slate cones, a fort at the prow "
     "with an inner ward, a tall keep and a white flag, barracks along the deck, a water-gate and quay with boats "
     "at the stern. River water about the isle at 8.5 m, just above the map's own river ribbon. Rock from CC0 Poly "
     "Haven rock_face_03 (re-toned). Original design."),
    ("rauros", rauros, "gondor", "landmark", "place/rauros",
     "FR II-9 'The Great River', II-10 'The Breaking of the Fellowship': the southern end of Nen Hithoel and Tol "
     "Brandir, a tall sheer-sided island-rock with trees in its clefts and a stone spire on its crown; below it the "
     "falls of Rauros, a broad cascade with foam and spray, the river running on south in a gorge; on the west shore "
     "the bright lawn of Parth Galen with three grey boats drawn up, a path climbing the wooded Amon Hen (Hill of "
     "Sight) to the paved circle on its top and the high seat upon four pillars reached by a stair; Amon Lhaw (Hill "
     "of Hearing) opposite with a lesser seat; the North Stair down the west bank beside the falls. Origin at the "
     "foot of the falls; the lake lies 41 m higher, north (-Z). Rock and grass from CC0 Poly Haven rock_face_03 / "
     "ambientCG Grass004 (re-toned). Original design."),
    ("carrock", carrock, None, "landmark", "place/carrock",
     "Hobbit ch. 7 'Queer Lodgings': a great rock, almost a hill of stone, standing out of the Great River like a "
     "last outpost of the mountains; steps cut in its eastern side climbing to a flat, turfed top; a ford of great "
     "flat stones from the foot of the steps to the eastern bank; alders and oaks on the banks. River along Z, "
     "upstream -Z, water at 8.5 m. Rock and grass from CC0 Poly Haven rock_face_03 / ambientCG Grass004 (re-toned). "
     "Original design."),
    ("stone-trolls", stone_trolls, None, "landmark", "place/stone-trolls",
     "Hobbit ch. 2 'Roast Mutton'; FR I-12 'Flight to the Ford': the three trolls turned to stone round their fire "
     "of beech logs - one reaching for the spit, one with fists raised in the quarrel, one crouched by the fire with "
     "an old bird's nest behind his ear - in a clearing on a wooded hill-side, their cave with its stone door ajar "
     "in the hill behind. Drawn about three times life so they read. Original design."),
    ("front-porch", front_porch, None, "landmark", "place/front-porch",
     "Hobbit ch. 4 'Over Hill and Under Hill': the narrow path up the High Pass between a cliff and a fall, and the "
     "dry cave beside it - the goblins' Front Porch - its rough arch in a buttress of rock with deep reveals, a dry "
     "floor, the crack at its back and a brow of broken strata; grey crags, scree and cairns, a few wind-bent pines "
     "below. Original design."),
    ("cross-roads", cross_roads, "gondor", "landmark", "place/cross-roads",
     "TT IV-7 'Journey to the Cross-roads': the ring of great trees about the crossing of the roads in Ithilien; the "
     "seated king of old, defaced by Orcs - a rough stone with a daubed face and one red eye set in place of his "
     "head - and the king's head by the roadside crowned with small white and yellow flowers. Roads along X and Z. "
     "Drawn several times life. Original design."),
    ("henneth-annun", henneth_annun, "gondor", "landmark", "place/henneth-annun",
     "TT IV-5 'The Window on the West': a stream falling in a thin curtain over a rocky lip before a wide cave in the "
     "wooded hills of North Ithilien; a basin below, the stream running on west. The face looks +Z (west). Original design."),
    ("white-towers", white_towers, "elf", "landmark", "place/white-towers",
     "v2. FR Prologue, 'The Grey Havens': the three white Elf-towers on three green knolls of the Tower Hills, "
     "Elostirion the westernmost and tallest: flared feet, a corbelled gallery, a high chamber of lit windows, a "
     "spire; a path climbing between them. Original design."),
    ("fords-of-isen", fords_of_isen, "rohan", "landmark", "place/fords-of-isen",
     "TT III-8, UT 'The Battles of the Fords of Isen': the wide stony shallows of the Isen with an eyot in the midst; "
     "on it the mound ringed with stones and set about with many spears; the roads down to the fords from both banks. "
     "River along +Z. Original design."),
    ("last-bridge", last_bridge, None, "landmark", "place/last-bridge",
     "FR I-12 'Flight to the Ford': the Last Bridge, three stone arches carrying the East Road over the Hoarwell in a "
     "rocky channel between wooded banks; voussoir rings, cutwaters and refuges, coped parapets. River along +Z. "
     "Original design."),
    ("brandywine-bridge", brandywine_bridge, "hobbit", "landmark", "place/brandywine-bridge",
     "v2. FR Prologue: the Bridge of Stonebows, five stone arches carrying the East Road over the broad Brandywine: "
     "voussoir rings, cutwaters with refuges above, coped parapets, sloping approaches with newel posts; reed beds and "
     "willows along the banks. River along +Z. Original design."),
    ("dimrill-gate", dimrill_gate, None, "landmark", "place/east-gate",
     "FR II-6 'Lothlorien': the Great Gates of Moria opening east on the Dimrill Dale; the Dimrill Stair beside a "
     "falling stream; the long oval Mirrormere with Durin's Stone, a broken column, at its head; the Silverlode "
     "running on east. Gate faces +Z. Original design."),
    ("ford-of-bruinen", ford_of_bruinen, "elf", "landmark", "place/ford-of-bruinen",
     "FR I-12 'Flight to the Ford': the Road down a steep bank to the stony Ford, the far bank steep; the flood "
     "Elrond loosed, its plumed waves white horses with frothing manes charging downstream. River along +Z. Original design."),
    ("shelobs-lair", shelobs_lair, None, "landmark", "place/shelobs-lair",
     "TT IV-9 'Shelob's Lair': the dark tunnel mouth of Torech Ungol in a grey-black cliff at the head of the Stairs, "
     "webs across it, bones on the ledge. Face +Z. Original design."),
    ("field-of-cormallen", field_of_cormallen, "gondor", "landmark", "place/field-of-cormallen",
     "RotK VI-4: the green field among the woods of North Ithilien, pavilions in rows, the banners of Gondor, Rohan "
     "and Dol Amroth, the high seats on a green mound; yellow-flowered culumalda among the trees. Original design."),
    ("rhosgobel", rhosgobel, None, "dwelling", "place/rhosgobel",
     "FR II-2, II-3; Hobbit ch. 7: Radagast's dwelling near the western eaves of Mirkwood - a low round house of "
     "timber and thatch, a store, a garden ringed by a thorn hedge, birds on the roofs. Little is told: a modest, "
     "original design."),
    ("bucklebury-ferry", bucklebury_ferry, "hobbit", "landmark", "place/bucklebury-ferry",
     "FR I-5 'A Conspiracy Unmasked': the flat ferry-raft between two lamp-lit landing stages on the Brandywine, "
     "Buckland rising on the east bank; a Black Rider on the far stage. River along +Z, Buckland +X. Original design."),
    # (sarn-gebir: built but not placed - the Emyn Muil gorge's river steps hide or strand it; see sarn_gebir())
    ("old-ford", old_ford, None, "landmark", "place/old-ford",
     "The Hobbit ch. 7; UT 'The Disaster of the Gladden Fields': the ford of the Old Forest Road over the Anduin, "
     "its line of stones beside the broken piers of the fallen bridge. River along +Z. Original design."),
    ("forsaken-inn", forsaken_inn, None, "dwelling", "place/forsaken-inn",
     "v2. FR I-11: the last inn on the East Road, lonely in the Lone-lands: an old two-storey stone house under a "
     "long slate roof, a chimney at each gable, its windows lit at dusk, a porch over the door; a stable on the walled "
     "yard, a well, the sign by the Road, a few wind-bent trees. Original design."),
    ("three-farthing-stone", three_farthing_stone, "hobbit", "landmark", "place/three-farthing-stone",
     "RotK VI-8, VI-9; Prologue: the grey standing stone by the East Road where the East, West and South Farthings "
     "meet, on a low knoll north of the road: a ring of set stones at its foot, a worn mark on each farthing's face, "
     "boundary stones and hedgerows along the borders, a footpath up from the road and an old oak. Drawn several "
     "times life. Original design."),
    ("dead-marshes", dead_marshes, None, "landmark", "place/dead-marshes",
     "TT IV-2 'The Passage of the Marshes': dark pools among rotting reeds and sodden ground, the pale candles of "
     "the dead flickering over the water, a winding way of tussocks. Original design."),
    ("back-door", back_door, "dwarf", "landmark", "place/back-door",
     "The Hobbit ch. 11 'On the Doorstep': the narrow ledge to the little grassy bay on the Mountain's west side, the "
     "smooth grey wall of the hidden door with its keyhole lit by the last light, the grey stone and the thrush. Bay "
     "faces +Z. Drawn large. Original design."),
    ("greenfields", greenfields, "hobbit", "landmark", "place/greenfields",
     "The Hobbit ch. 1: the Battle of Greenfields - the Bullroarer on his horse, club swung up, and the goblin-king "
     "Golfimbul's head by the rabbit-hole it went down; hedged Northfarthing fields. Original design."),
    ("isenmouthe", isenmouthe, "dark", "landmark", "place/isenmouthe",
     "RotK VI-2: Carach Angren, the pass from Udun into Gorgoroth - the works across its saddle (the map's ranges "
     "make the pass): a rampart of earth with its gate-tower and towers, the deep ditch and its single bridge, "
     "forts on rock knolls at the spur-ends, orc-huts behind. Rampart faces +Z. Original design."),
    ("brandy-hall", brandy_hall, "hobbit", "dwelling", "place/brandy-hall",
     "FR I-5 and the Prologue: the Brandybucks' great mansion delved into Buck Hill - three large front-doors, many "
     "side-doors and about a hundred round windows on terraces up the hill's west face - with Bucklebury's smials and "
     "houses about it and lawns falling toward the River. Front faces +Z. Original design."),
    ("crickhollow", crickhollow, "hobbit", "dwelling", "place/crickhollow",
     "FR I-5: the house at Crickhollow - long and low with no upper storey, a roof of turf, round windows and a large "
     "round door - behind a hedge with a narrow gate on a lane. Drawn several times life. Original design."),
    ("bywater", bywater, "hobbit", "village", "place/bywater",
     "FR I-1, I-2; RotK VI-8: Bywater on the Water - the Pool, the Green Dragon inn by the road with its painted "
     "sign, hobbit houses with round doors along the lane, holes in the bank behind, hedges and gardens. The Pool "
     "lies on the map's own river (+Z). Original design."),
    ("beacon", beacon, "gondor", "landmark", ["relief/amon-din", "relief/eilenach", "relief/nardol", "relief/erelas",
                                              "relief/min-rimmon", "relief/calenhad", "relief/halifirien"],
     "RotK V-1, V-3: a beacon of Gondor on its hill-top: a round dry-stone platform on the hill's rocky crown, a "
     "tall crib of logs with a heap of brushwood on it ready to be kindled, the beacon-wardens' stone hut and its "
     "wood-stack. Original design."),
    ("barrow-downs", barrow_downs, "numenorean", "landmark", "relief/barrow-downs",
     "FR I-7, I-8 'Fog on the Barrow-downs': green barrows on the crown of the downs, the greater ringed with "
     "standing stones; the great barrow's dark door of stone; a lone stone like a finger; two great stones like the "
     "pillars of a headless door. Original design."),
    ("old-man-willow", old_man_willow, "wild", "landmark", "place/old-forest",
     "FR I-6 'The Old Forest': the huge, hoary willow by the slow brown Withywindle, its limbs like reaching arms "
     "with long-fingered hands, its trunk split by wide fissures, its roots in the water; lesser willows along the "
     "banks. Drawn many times life to stand above the Forest's trees. Original design."),
    ("treebeard-hill", treebeard_hill, "wild", "landmark", "place/fangorn",
     "TT III-4 'Treebeard': a steep hill of rock in Fangorn with a great stair of broken shelves, and on its ledge "
     "Treebeard - tall as a tree, hardly any neck, grey-green bark, seven-toed feet, seven-fingered hands, a sweeping "
     "grey beard mossy at the ends, deep eyes with a green light. Drawn many times life. Original design."),
    ("eagles-eyrie", eagles_eyrie, "wild", "landmark", "relief/eagles-eyrie",
     "The Hobbit ch. 6, 7: the Eagles' eyrie, a wide shelf of rock jutting from a mountain-side east of the Misty "
     "Mountains, a sheer drop below, the great nests of woven branches and the eagles at rest. Original design."),
    ("mirkwood-spiders", mirkwood_spiders, "wild", "landmark", "place/mirkwood",
     "The Hobbit ch. 8 'Flies and Spiders': a glade among great dark trees of Mirkwood strung with grey webs, the "
     "dwarves hanging bound in silk from a bough, the great spiders on the glade floor. Drawn many times life. "
     "Original design."),
    ("great-smials", great_smials, "hobbit", "dwelling", "place/tuckborough",
     "Prologue, Hobbit ch. 1: the Great Smials of Tuckborough, the Tooks' many-tunnelled smial in a long green ridge - "
     "tiers of round windows, many round doors, a great round door at the head of terraced steps, gardens, a lawn "
     "and hedges before it. Faces south. Original design."),
    ("michel-delving", michel_delving, "hobbit", "town", "place/michel-delving",
     "FR Prologue, RotK Appendix B: Michel Delving on the White Downs, the Shire's chief township - holes delved "
     "into the white chalk of the downs, the Town Hole with the Mayor's flag, the Mathom-house, houses and a market "
     "along the East Road, the Free Fair's pole and booths below. Faces south. Original design."),
]


# ============================================================ preview
def render_one(path, out_png, res=(640, 400), az_deg=-38.0, el_deg=38.0, dist_k=2.25, dusk=False, glow=2.5):
    """A preview of one exported piece. `dusk`: a dim blue light, so what is made of light shows; `glow`: how brightly
    the "glow" material shines in the preview (the client has its own say: settlements.js)."""
    arch._clear()
    arch._import(path, (0, 0, 0))
    objs = [o for o in bpy.data.objects if o.type == "MESH"]
    for mat in bpy.data.materials:
        if "glow" in mat.name and mat.node_tree:
            bsdf = next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            base = bsdf.inputs["Base Color"] if bsdf else None
            if base is not None and base.links:
                mat.node_tree.links.new(base.links[0].from_socket, bsdf.inputs["Emission Color"])
                bsdf.inputs["Emission Strength"].default_value = glow * (1.6 if dusk else 0.5)
    mins = Vector((1e9, 1e9, 1e9))
    maxs = Vector((-1e9, -1e9, -1e9))
    for o in objs:
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            mins = Vector(map(min, mins, w))
            maxs = Vector(map(max, maxs, w))
    mins.z = max(mins.z, -2)
    cen = (mins + maxs) / 2
    rad = (maxs - mins).length / 2
    az, el = math.radians(az_deg), math.radians(el_deg)
    dist = rad * dist_k
    # Blender frame: game +Z (front) is -Y; look from front-right, above.
    loc = cen + Vector((math.sin(az) * -1 * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el))) * dist
    d = (cen - loc).normalized()
    rot = d.to_track_quat("-Z", "Y").to_euler()
    scene = bpy.context.scene
    bpy.ops.mesh.primitive_plane_add(size=max(4000, rad * 8), location=(cen.x, cen.y, -0.3))
    ground = bpy.context.active_object
    gm = bpy.data.materials.new("ground")
    gm.use_nodes = True
    gb = next(n for n in gm.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    gb.inputs["Base Color"].default_value = (0.13, 0.2, 0.08, 1)
    gb.inputs["Roughness"].default_value = 1.0
    ground.data.materials.append(gm)
    sd = bpy.data.lights.new("sun", type="SUN")
    sd.energy = 0.5 if dusk else 4.2
    sd.angle = math.radians(3)
    sun = bpy.data.objects.new("sun", sd)
    sun.rotation_euler = (math.radians(48), math.radians(10), math.radians(-30))
    scene.collection.objects.link(sun)
    world = bpy.data.worlds.new("sky")
    scene.world = world
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (0.12, 0.17, 0.32, 1) if dusk else (0.45, 0.6, 0.8, 1)
    bg.inputs["Strength"].default_value = 0.35 if dusk else 0.9
    cd = bpy.data.cameras.new("cam")
    cd.lens = 50
    cd.clip_start = 1
    cd.clip_end = dist * 6
    cam = bpy.data.objects.new("cam", cd)
    cam.location = loc
    cam.rotation_euler = rot
    scene.collection.objects.link(cam)
    scene.camera = cam
    scene.render.engine = "BLENDER_EEVEE"
    try:
        scene.eevee.taa_render_samples = 24
    except Exception:
        pass
    scene.render.resolution_x, scene.render.resolution_y = res
    try:
        scene.eevee.use_bloom = True
    except Exception:
        pass
    try:
        scene.view_settings.view_transform = "AgX"
    except Exception:
        pass
    scene.render.filepath = out_png
    try:
        bpy.ops.render.render(write_still=True)
    except Exception as e:
        print("[free] EEVEE failed, Cycles:", e)
        scene.render.engine = "CYCLES"
        scene.cycles.samples = 24
        bpy.ops.render.render(write_still=True)


def contact_sheets(pngs, labels, out_base, cols=3, per=6):
    sheets = []
    for s in range(0, len(pngs), per):
        group = pngs[s:s + per]
        imgs = []
        for p in group:
            im = bpy.data.images.load(p)
            w, h = im.size
            a = np.array(im.pixels[:], np.float32).reshape(h, w, 4)
            imgs.append(a)
            bpy.data.images.remove(im)
        h, w = imgs[0].shape[:2]
        rows = (len(imgs) + cols - 1) // cols
        sheet = np.ones((rows * h, cols * w, 4), np.float32)
        for k, a in enumerate(imgs):
            r, c = k // cols, k % cols
            sheet[(rows - 1 - r) * h:(rows - r) * h, c * w:(c + 1) * w] = a
        name = f"sheet-{s // per + 1}"
        img = bpy.data.images.new(name, cols * w, rows * h, alpha=True)
        img.pixels.foreach_set(sheet.ravel())
        img.update()
        path = f"{out_base}-{s // per + 1}.png"
        img.filepath_raw = path
        img.file_format = "PNG"
        img.save()
        sheets.append((path, labels[s:s + per]))
    return sheets


# ============================================================ main
def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--preview", default=None, help="directory for preview renders and contact sheets")
    ap.add_argument("--only", default=None, help="comma-separated ids")
    ap.add_argument("--tex", type=int, default=512)
    ap.add_argument("--image-format", default="WEBP", choices=["AUTO", "JPEG", "WEBP"])
    a = ap.parse_args(argv)
    out = os.path.abspath(a.out)
    os.makedirs(out, exist_ok=True)
    arch._clear()
    random.seed(1)
    np.random.seed(1)
    mats = build_materials(min(a.tex, 1024))
    only = set(a.only.split(",")) if a.only else None
    cat_path = os.path.join(out, "catalog.json")
    entries = {}
    if only and os.path.exists(cat_path):
        entries = {e["id"]: e for e in json.load(open(cat_path, encoding="utf-8"))}
    report = []
    for mid, fn, culture, kind, hero, note in CATALOG:
        if only and mid not in only:
            continue
        b, _size, _h = fn()
        tris = b.tris()
        above = [v for v in b.V if v.y > LIFT + 0.2]          # measured extent of what stands above the ground
        size = [round(max(v.x for v in above) - min(v.x for v in above)), round(max(v.z for v in above) - min(v.z for v in above))]
        h = round(max(v.y for v in above), 1)
        obj = b.finish(mid, mats)
        path = os.path.join(out, mid + ".glb")
        arch.export_glb(obj, path, a.image_format)
        info = arch.check_glb(path)
        entries[mid] = {"id": mid, "file": mid + ".glb", "culture": culture, "kind": kind, "hero_for": hero,
                        "size_m": [size[0], size[1]], "height_m": h, "tris": tris, "notes": note}
        if getattr(fn, "extra", None):                          # (measures the client needs: where a piece's lights are)
            entries[mid]["extra"] = fn.extra
        report.append((mid, tris, info))
        bpy.data.objects.remove(obj, do_unlink=True)
    order = [c[0] for c in CATALOG]
    with open(cat_path, "w", encoding="utf-8") as f:
        json.dump([entries[k] for k in order if k in entries], f, indent=1)
    for mid, tris, info in report:
        print(f"[free] {mid:18s} {tris:6d} tris  mats={info['materials']} images={info['images']} "
              f"color0={info['color0']} {info['bytes'] / 1e6:.2f} MB")
    if a.preview:
        pdir = os.path.abspath(a.preview)
        os.makedirs(pdir, exist_ok=True)
        pngs, labels = [], []
        for mid, *_ in CATALOG:
            if only and mid not in only:
                continue
            p = os.path.join(pdir, f"free-{mid}.png")
            render_one(os.path.join(out, mid + ".glb"), p)
            pngs.append(p)
            labels.append(mid)
        sheets = contact_sheets(pngs, labels, os.path.join(pdir, "free-sheet"))
        for p, labs in sheets:
            print(f"[free] sheet {p}: {', '.join(labs)}")


if __name__ == "__main__":
    main()
