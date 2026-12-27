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
import ao_bake  # noqa: E402

COL = arch.COL
WHITE, STONE, SLATE, THATCH, TIMBER, GOLD, TURF, ROCK, PAINT = range(9)
ROCKP, GRASSP = 9, 10           # photo-scanned CC0 rock and grass (procedural fallback)
GLOW = 11                       # light itself (flowers of light, hoarded light): vertex-coloured; the client makes it shine
GROUND_TEX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "client", "src", "assets",
                          "textures", "ground")


NO_AO = bool(os.environ.get("NO_AO"))      # (a quick look at a shape without the shading baked in)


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

    ao = {}                         # (a piece may set its own reach and strength: b.ao = {"reach": 60})

    def shade(self):
        """Contact shading into the vertex colours (ao_bake.py), but for glass, water and light."""
        def skip(fi):
            f = self.F[fi]
            if self.M[fi] == GLOW:
                return True
            if self.M[fi] != PAINT:
                return False
            n = arch.newell([self.V[i] for i in f])
            return ao_bake.special(self.C[f[0]], n.y / max(n.length, 1e-9))
        self.C = ao_bake.bake(self.V, self.F, self.C, skip=skip, **self.ao)

    uv_k = 1.0                      # (a piece far bigger than the rest draws its textures wider)

    def finish(self, name, mats):
        if not NO_AO:
            self.shade()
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
            sc = mats[m].scale * self.uv_k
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

    HX, HZ = 46.0, 18.0                                            # the Hornburg's rock, at the end of the east cliff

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
        y = max(y, 46 * smooth(47, 34, r))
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
            return ROCK, mul((0.5, 0.51, 0.42), v * band)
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

    import strongholds
    strongholds.hornburg(b, ground, cxz, half, HX, HZ)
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


def hobbit_hole(b, x, z, yaw, yb, w, door_r, door_col, wins, garden=True, rng=None, face=(0.74, 0.68, 0.54)):
    """A hobbit-hole: a whitewashed front let into the hillside with a round door in a timber ring (brass knob in the middle) and deep-set round
    windows, turf brought down over it (strongholds.delving). wins: window offsets (local x) on the face."""
    import strongholds
    return strongholds.delving(b, x, yb + 0.4, z, w, door_r * 2 + 4.4, w * 0.7, [(0, door_r, door_col)], [(u, door_r * 1.35, door_r * 0.5) for u in wins],
                               yaw=yaw, garden=garden, rng=rng, face=face, wing=w * 0.28)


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
    def ground(x, z):
        w = max(half_w(z), 1.0)
        return surf(max(-1.0, min(1.0, x / w)), z) + 0.0
    import gondor_forts
    gondor_forts.cair_town(b, ground, half_w, Z0, Z1, WL)
    return b, (600, 1400), 110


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
    ROAD = (0.27, 0.22, 0.15)
    SC = (0.5, 0.46, 0.39)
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
    import dwarf_halls
    dwarf_halls.dimrill_front(b, gz, gy)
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
    SC = (0.44, 0.42, 0.37)
    for k in range(17):                                                              # the ford's stones, worn and uneven
        x = -64 + 8 * k + rng.uniform(-1.5, 1.5)
        ico(b, (x, wy + 0.6, 16 + rng.uniform(-2.5, 2.5)), rng.uniform(3.4, 4.6), ROCKP, mul((0.42, 0.41, 0.38),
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
    for _ in range(120):
        x, z = rng.uniform(-E + 10, E - 10), rng.uniform(-E + 10, E - 10)
        if abs(x) < 56 or abs(z - 12) < 14:
            continue
        if rng.random() < 0.55:
            continue
        tree(b, x, ground(x, z) + LIFT, z, rng.uniform(22, 32), rng.uniform(8, 11), rng.choice(GREENS))
    return b, (320, 320), 30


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
    POOL = (0.012, 0.045, 0.065)                  # (dark and still, near the map's own meres beside them)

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


def _fdisc(b, f, u, v, w, r, col, n=12, mat=None):
    """A round door or window on a frame's front (+w) face."""
    b.face([f(u + r * math.cos(a), v + r * math.sin(a), w) for a in [math.tau * k / n for k in range(n)]],
           mat if mat is not None else PAINT, col, d=f(0, 0, 1) - f(0, 0, 0))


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
        return 3 + max(hill, ledge) + (6 * fbm(x, z, 30, 3, 2.0) + 15 * abs(fbm(x * 1.6, z * 1.6, 34, 2, 6.0))) * smooth(34, 74, d) * (1 - smooth(110, 135, d))
    ground = faded(raw, -E, E, -E, E, 30)

    def paint(x, z, y, n):
        if n.y < 0.75:
            return ROCKP, mul((0.2, 0.19, 0.165), 0.75 + 0.35 * n.y + 0.3 * fbm(x, y + z, 22, 3, 8.0))
        return PAINT, mul((0.1, 0.105, 0.03), 0.9 + 0.12 * fbm(x, z, 20, 3, 3.0))
    field(b, -E, E, -E, E, 56, 56, ground, paint)
    for _ in range(150):                                                    # crags, bushes and small trees clinging to the hill's sides
        a, q = rng.uniform(0, math.tau), rng.uniform(52, 112)
        x, z = q * 1.05 * math.cos(a), q * math.sin(a) - 12
        if abs(x + 14) < 16 and z > 26:
            continue
        y, t = ground(x, z), rng.random()
        if t < 0.5:
            ico(b, (x, y + 1, z), rng.uniform(5, 11), ROCKP, mul((0.24, 0.23, 0.2), rng.uniform(0.75, 1.2)), squash=(1, 1.15, 0.9), jitter=0.28)
        elif t < 0.8:
            ico(b, (x, y + 2, z), rng.uniform(4, 7), PAINT, rng.choice([(0.1, 0.17, 0.045), (0.15, 0.2, 0.05), (0.24, 0.24, 0.05)]), squash=(1.2, 0.8, 1.2), jitter=0.22)
        else:
            tree(b, x, y, z, rng.uniform(20, 30), rng.uniform(7, 10), rng.choice(GREENS))
    # the great stair: broken shelves up the front of the ledge
    for k in range(9):
        x = -18 + 4 * math.sin(k * 1.3)
        z = 92 - k * 6.4
        y = ground(x, z)
        obox(b, Frame(x, y - 3, z, 0.15), -9, 9, 0, 3.4, -3.2, 3.2, ROCKP, (0.24, 0.23, 0.2))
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


def _late(mod, name):
    """A piece built in a module of its own (which imports this one's helpers): looked up when it is built."""
    def fn():
        return getattr(__import__(mod), name)()
    fn.__name__ = name
    return fn


CATALOG = [
    # id, fn, culture, kind, hero_for, notes
    ("minas-tirith", _late("gondor_cities", "minas_tirith"), "gondor", "city", "place/minas-tirith",
     "v2. RotK V-1: seven circles delved into the knee of Mindolluin, each wall with a gate set to and fro (staggered "
     "south and north), round towers on the walls, the first wall's face black; the rock pier like a ship's keel "
     "dividing every circle but the first, its top level with the Citadel and crowned with a battlement (drawn as "
     "pale stepped strata); houses in rows on every terrace; the Citadel with the Court of the Fountain, the withered "
     "White Tree, the Tower Hall and the white Tower of Ecthelion (fifty fathoms) with its silver pinnacle and the "
     "Stewards' banner; Mindolluin's layered shoulder behind, snow above. Rock texture from CC0 Poly Haven "
     "rock_face_03 (re-toned). Original layout."),
    ("edoras", _late("western_towns", "edoras"), "rohan", "city", "place/edoras",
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
    ("caras-galadhon", _late("elven_towns", "caras_galadhon"), "elf", "city", "place/caras-galadhon",
     "v2. FR II-7 'The Mirror of Galadriel': beyond a fosse and a white bridge a green wall whose ends overlap at the "
     "gate, round a green hill thronged with mallorns standing like living towers: few and very great, silver-grey "
     "trunks, golden leaves in many tiers, white flets on several levels with white stairs; a white paved way up to "
     "the lawn and its fountain; on the lawn's south side the mightiest tree, a wide white ladder beside it, the high "
     "flet and the hall. Grass from CC0 ambientCG Grass004. Original design."),
    ("grey-havens", _late("elven_towns", "grey_havens"), "elf", "haven", "place/grey-havens",
     "v2. RotK VI-9, Appendices A and B: Mithlond, built from the elven kit: a haven held between a long curving mole "
     "and a shorter one, lighthouses at its mouth; a white quay with an arcade along the shore, arcaded piers, swan "
     "ships moored and one standing out to sea; the halls of the Havens on two terraces, Círdan's at their head, a "
     "round hall, tall towers, houses on the slopes, a tower on the headland. Laid on the atlas's own shore "
     "(sites/grey-havens.json). Original design."),
    ("hobbiton", _late("shire_halls", "hobbiton"), "hobbit", "village", "place/hobbiton",
     "v2. Hobbit ch. 1, FR I-1, Prologue, RotK VI-9: the Hill with Bag End under its brow, the perfectly round green "
     "door with a brass knob in the middle and deep-set round windows on the left-hand side over the garden; the "
     "holes of Bagshot Row along their lane, coloured round doors, flower beds and hedges; the Party Field and the "
     "Party Tree; long low thatched houses with round windows; the Water with the mill and its wheel and the bridge; "
     "fields beyond. Grass from CC0 ambientCG Grass004. Original design."),
    ("bree", _late("western_towns", "bree"), "northmen", "town", "place/bree",
     "FR I-9: about a hundred stone houses on the hill's western side, a deep dike with a thick hedge round more than "
     "half a circle, gates on the Road, the three-storey Prancing Pony. Original design."),
    ("lake-town", _late("western_towns", "lake_town"), "northmen", "town", "place/lake-town",
     "v2. Hobbit ch. 10 'A Warm Welcome', ch. 14: Esgaroth out on the lake on great piles of forest trees, quarters of "
     "timber decking parted by canals and joined by walkways, piles along every edge; the market-pool in the middle, "
     "ringed by the greater houses on tall piles and by quays with steps down to the water; the Master's great house; "
     "the great wooden bridge to the shore with a gate at the town's end; boats. No water surface in the model: it "
     "stands in the map's lake. Original design."),
    ("dol-amroth", _late("gondor_cities", "dol_amroth"), "gondor", "fortress", "place/dol-amroth",
     "v2. RotK V-1, V-9: the Prince's castle on a promontory over the sea: white walls and towers, a stepped great "
     "keep with corner turrets and lit windows, the Prince's tall tower, blue swan banners; a gatehouse and a little "
     "town up the road to it; the haven with swan-prowed ships at the seaward tip (on the map the sea lies only "
     "there). Original design."),
    ("pelargir", _late("gondor_cities", "pelargir"), "gondor", "haven", "place/pelargir",
     "RotK V-9: the walled haven of Gondor on the Anduin with quays and ships. Original design."),
    ("elvenking-halls", _late("woodland_halls", "elvenking_halls"), "elf", "hall", "place/elvenking-halls",
     "v2. Hobbit ch. 8, 9: the halls of the king of the Wood-elves within a hill of the forest: the great gates across a bridge, 'huge doors of "
     "stone', in a carved front between pillars wrought as beeches, lit windows in the rock; the forest river running at the hill's foot, the water-gate "
     "with its portcullis where the barrels go out; beeches over the hill, turning; a feasting ring in a clearing across the stream. Original design."),
    ("beorns-hall", _late("northern_pieces", "beorns_hall"), "beorning", "hall", "place/beorns-hall",
     "v2. Hobbit ch. 7 'Queer Lodgings': a belt of tall old oaks and a great thorn-hedge with a wide wooden gate; "
     "within, the long low wooden house of unshaped logs, its great hall with a smoke-louvre over the hearth and a "
     "porch on pillars of single tree-trunks, wings round three sides of the yard; thatched barns, stables and sheds, "
     "ricks, a paddock; rows and rows of straw bee-hives inside the hedge on the south side among flower-beds; meadows "
     "of clover and heather outside. Original design."),
    ("town-gondor", _late("western_towns", "town_gondor"), "gondor", "town", None, "Walled white town with round towers, keep and slate roofs."),
    ("village-gondor", _late("western_towns", "village_gondor"), "gondor", "village", None, "White houses, a watch-tower and fields."),
    ("fort-gondor", _late("gondor_forts", "fort_gondor"), "gondor", "fortress", None, "Square fort with corner towers, gatehouse and keep."),
    ("rammas-gate", _late("gondor_forts", "rammas_gate"), "gondor", "fortress", ["place/forannest", "place/causeway-forts"],
     "RotK V-1, V-4: a gate in the Rammas Echor, the out-wall of the Pelennor: the wall's battlements and square towers, "
     "the gate-house between two great round towers, the arch and its dark doors, the Stewards' white banner; within, "
     "the fort that guards it, a square keep under slate, barracks and stables, a walled yard. Forannest, the North "
     "Gate, and the Causeway Forts on the road from Osgiliath. The wall runs on as the map's own. Original design."),
    ("minas-morgul", _late("gondor_forts", "minas_morgul"), "dark", "city", "place/minas-morgul",
     "v3. TT IV-8 'The Stairs of Cirith Ungol': the city at the head of the Morgul Vale on its rocky seat (the atlas's landform): walls and "
     "towers and three rings of dead streets lit from within with a corpse-light, windows like black holes looking inward into emptiness, "
     "the topmost course of the tower turning, the gate shaped as an open mouth with gleaming teeth; the long white bridge on its arches, "
     "carven figures along it, the silent stream and the meads of pale luminous flowers. Original design."),
    ("minas-ithil", _late("gondor_forts", "minas_ithil"), "gondor", "city", None,
     "v2. LotR Appendix A I(iv), TT IV-8, FR II-2: Minas Ithil, the Tower of the Rising Moon, Isildur's city before the Nazgul took it (TA "
     "2002): the walls, terraces, tower and bridge of Minas Morgul, living: white marble, slate roofs, gardens, windows silver as the "
     "moon. Shown by the political map of the Third Age. Original design."),
    ("fortress-numenorean", _late("gondor_forts", "fortress_numenorean"), "numenorean", "fortress", None,
     "A Numenorean fortress on the shores of Middle-earth: great smooth walls, round towers, a tall keep, half forsaken (kit)."),
    # The Shadow's strong places (shadow_forts.py)
    ("dol-guldur", _late("shadow_forts", "dol_guldur"), "dark", "fortress", "place/dol-guldur",
     "v2. The Hobbit ch. 7, LotR Appendix A and B, UT: the Necromancer's fortress on the summit of Amon Lanc, the Naked Hill of southern "
     "Mirkwood (the hill is the atlas's landform): two rings of walls and clawed towers, dens and fires between them, the great keep "
     "propped by black fins, its crowned tower over the forest. Original design."),
    ("carn-dum", _late("shadow_forts", "carn_dum"), "dark", "fortress", "place/carn-dum",
     "v2. LotR Appendix A I(iv), App. B: Carn Dum, the Witch-king's chief fortress at the north end of the Misty Mountains: three wards "
     "climbing a shelf of the mountain to a clawed keep under snowy crags; cast down in TA 1975, its outworks breached. Original design."),
    ("cirith-ungol", _late("shadow_forts", "cirith_ungol"), "dark", "tower", "place/cirith-ungol",
     "v3. RotK VI-1 'The Tower of Cirith Ungol': built by Gondor against the cliff below the cleft; three pointed bastions jutting east one "
     "above the other, diminishing as they rise, red-lit slits in their north-east and south-east faces; the turret on top with its "
     "horns; the battlemented court on its rock spur, the gate on the south-east with the Two Watchers (three bodies, three heads "
     "each). Original design."),
    ("durthang", _late("shadow_forts", "durthang"), "dark", "fortress", "place/durthang",
     "v2. RotK VI-2 'The Land of Shadow': the old castle of Durthang high in the hills above Udun, held by orcs: a dark crag thrust out "
     "from the mountainside, Gondor's old curtain wall with round towers and a tall square keep on its top, the gate-house looking down "
     "into Udun, watch-fires on the battlements, a crude black tower and dens, the road winding down. Original design."),
    ("morannon", _late("shadow_forts", "morannon"), "dark", "fortress", "place/morannon",
     "v2. TT IV-3 'The Black Gate is Closed', TT IV-2, RotK V-10: the rampart across the mouth of Cirith Gorgor from cliff to cliff (the "
     "cliffs are the atlas's landform), its single gate of iron in two leaves; two sheer black-boned hills thrust forward from the "
     "mouth, bored with caves, the Towers of the Teeth upon them, full of sleepless eyes; slag-heaps and ash pools of the Desolation "
     "before it. +Z faces out of the pass. Original design."),
    ("barad-dur", _late("shadow_forts", "barad_dur"), "dark", "fortress", "place/barad-dur",
     "v3. RotK VI-2 'The Land of Shadow', VI-3 'Mount Doom', FR II-10: the Dark Tower on a spur of the Ash Mountains, a mountain-throne above "
     "pits; wall upon wall, battlement upon battlement: two curtains with clawed towers about a great court, the gate of steel at the end "
     "of the vast bridge over the pit, five finned tiers full of red-lit slits, rings of lesser towers with bridges to the keep, and the "
     "topmost tower with flying ribs under the iron crown of cruel pinnacles, the Window of the Eye below it. Original design."),
    ("fortress-dark", _late("shadow_forts", "fortress_dark"), "dark", "fortress", None, "An orc-hold of the Shadow: black walls, clawed towers, a finned keep, dens and fires (kit)."),
    ("tower-dark", _late("shadow_forts", "tower_dark"), "dark", "tower", None, "A lone watch-tower of the Shadow on its crag (kit)."),
    ("camp-orc", _late("shadow_forts", "camp_orc"), "dark", "fortress", None, "An orc-camp: palisade, hide tents about their fires, watch-towers, the captain's pavilion (kit)."),
    ("barad-dur-ruins", _late("shadow_forts", "barad_dur_ruins"), "dark", "ruin", "place/barad-dur-ruins",
     "v2. The Hobbit's time (TA 2941): the ruin of the Dark Tower between its overthrow (SA 3441) and Sauron's rebuilding (TA 2951, LotR "
     "Appendix B); 'the Dark Tower was levelled, but its foundations remained' (Silm, Of the Rings of Power): the spur and its cold pits, "
     "the bridge broken mid-span, the curtains thrown down, the great base torn open about a mountain of fallen stone and iron. "
     "No keep, no crown, no Eye. Original design."),
    ("ruin-tower", _late("shadow_forts", "ruin_tower"), "numenorean", "ruin", None, "A ruined watch-tower of the Dunedain (kit)."),
    ("ruin-town", _late("shadow_forts", "ruin_town"), "numenorean", "ruin", None, "A town long forsaken: roofless houses, a broken wall, the shell of a hall (kit)."),
    # The realms in their days of power (arnor_pieces.py): whole cities the political map of the Third Age shows in
    # place of their ruins (client/src/atlas/period.js); no place of their own (the place keeps its ruin).
    ("annuminas-whole", _late("arnor_cities", "annuminas_whole"), "arnor", "city", None,
     "v2. LotR Appendix A I(ii)-(iii); UT 'The Palantíri': Annúminas, the city of the Kings of Arnor at the foot of Lake Evendim, as it "
     "stood until the realm was divided (TA 861): quays, two moles and a beacon on the lake; walls with many towers and the great south "
     "gate; on a raised court the King's House and its throne-hall behind a colonnade and the Tower of the chief palantír of the "
     "North; streets of slate-roofed houses, courts, domed halls and gardens down to the shore. Original design."),
    ("annuminas", _late("arnor_cities", "annuminas_ruins"), "numenorean", "ruin", "place/annuminas",
     "v3. LotR Appendix A I, UT 'The Palantíri': Annúminas long deserted, the whole city's own streets (annuminas-whole) fallen in: broken "
     "quays and moles, breached walls, roofless houses gone to scrub, on its court the shell of the King's House and the Tower of the "
     "Stone, the tallest thing left standing. The lake is the map's own. Original design."),
    ("fornost-whole", _late("arnor_cities", "fornost_whole"), "arnor", "city", None,
     "v2. LotR Appendix A I(iii)-(iv), Prologue: Fornost Erain, Norbury of the Kings, on the North Downs, the seat of the kings of "
     "Arthedain (TA 861-1974): the ring wall about the crown of the down, its towers and south gate; on a walled court at the summit the "
     "kings' hall, the keep and the tall tower with their banner; rings of steep-roofed houses about it. Original design."),
    ("fornost", _late("arnor_cities", "fornost_ruins"), "numenorean", "ruin", "place/fornost",
     "v2. LotR Appendix A I, RotK VI-7: Deadmen's Dike, Fornost Erain in ruin on the North Downs, the whole city's own streets "
     "(fornost-whole) fallen in: the ring wall breached, the kings' hall roofless, its tower broken off. Original design."),
    ("amon-sul", _late("arnor_cities", "amon_sul"), "arnor", "fortress", None,
     "FR I-11, LotR Appendix A I(iii): the great watch-tower of Amon Sûl on Weathertop, where the chief palantír of the "
     "North was kept, before it was burned and broken (TA 1409): the ring of walls about the hill's top with seven "
     "towers, a hall within, the great round tower with the stone's chamber under its crown. Original design."),
    ("tharbad-whole", _late("arnor_cities", "tharbad_whole"), "arnor", "town", None,
     "v2. UT 'The History of Galadriel and Celeborn', LotR Appendix A: Tharbad, the fortified town and river-port at the crossing of the "
     "Greyflood, kept by Arnor and Gondor together, before the floods ruined it (TA 2912): the long bridge of many arches between its "
     "gate-towers, the causeways over the fens, on both banks a walled town with its quays, market, hall and streets. Original design."),
    ("tharbad", _late("arnor_cities", "tharbad_ruins"), "numenorean", "ruin", "place/tharbad",
     "v3. UT 'The History of Galadriel and Celeborn', LotR Appendix A/B: Tharbad ruined and deserted, the whole town's own streets "
     "(tharbad-whole) fallen in: three spans of the bridge washed away, the causeways breached, walls, quays and houses broken, scrub and "
     "alder grown up in them; the ford downstream (FR II-3). Original design."),
    ("osgiliath-whole", _late("gondor_cities", "osgiliath_whole"), "gondor", "city", None,
     "LotR Appendix A I(iv), RotK V-4: Osgiliath, the Citadel of the Stars, chief city of Gondor, on both banks of the "
     "Anduin before the Kin-strife burned it (TA 1437): the great bridge with its towers and mid-stream gate, the "
     "quays, walled quarters of streets, towers and domed halls, colonnades from the bridge-heads, and the Dome of "
     "Stars where the palantír was kept. The ruin's layout, whole. Original design."),
    ("dale-town", _late("eastern_cities", "dale_town"), "northmen", "town", "place/dale",
     "v3. FR II-1, The Hobbit ch. 1, 'The Return of the King' App. A III: Dale in the loop of the River Running under the Mountain, rebuilt by Bard: "
     "walls and steep-roofed towers, three gates, the ring-canal and its bridges ('the waterways of Dale'), the great pool and fountain in "
     "the market, 'stone-paved roads of many colours', the lord's hall, the bell-tower, the bridge over the river. Original design."),
    ("dale-ruins", _late("eastern_cities", "dale_ruins"), "northmen", "ruin", "place/dale-ruins",
     "v3. The Hobbit ch. 11: Dale as the Dragon left it (TA 2770-2943), the whole town's own streets (dale-town) burnt and fallen in: "
     "sooty walls, the canal dry, the hall roofless, the bridge broken, charred snags. Original design."),
    ("umbar", _late("eastern_cities", "umbar"), "corsair", "city", "place/umbar",
     "v3. LotR Appendix A I(iv), RotK V-6, V-9, 'Akallabêth': the great haven of Umbar: the Númenóreans' citadel of pale stone on its hill with its "
     "domed tower, two moles with their lights closing the haven, the Corsairs' black-sailed ships and long sheds; a hot southern city of "
     "plastered houses and roof-terraces in curving streets, domed halls, squares, palms, a landward wall. Original design."),
    ("osgiliath", _late("gondor_cities", "osgiliath_ruins"), "numenorean", "ruin", ["place/osgiliath-ruins", "place/osgiliath"],
     "v2. RotK V-1, V-4 and Appendix A: the ruins of the Citadel of the Stars on both banks of the Anduin, the whole city's own "
     "streets (osgiliath-whole) fallen in: the great bridge broken at the middle, roofless houses, walls breached, the Dome of "
     "Stars open to the sky, towers snapped, scrub in the squares. Original design."),
    ("town-rohan", _late("western_towns", "town_rohan"), "rohan", "town", None, "Palisaded hill town of timber halls with thatch and a chief's hall."),
    ("village-rohan", _late("western_towns", "village_rohan"), "rohan", "village", None, "Timber and thatch steading with a fence and fields."),
    ("town-northmen", _late("western_towns", "town_northmen"), "northmen", "town", None, "Dale-like walled town of stone and timber with towers."),
    ("village-northmen", _late("wayside", "village_northmen"), "northmen", "village", None,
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
    ("haven-elven", _late("elven_towns", "haven_elven"), "elf", "haven", None,
     "v2. From the elven kit: a quay and a curving mole with a lighthouse, an arcaded pier, swan ships, a hall and "
     "houses on a terrace, a tower and a pavilion."),
    ("town-elven", _late("elven_towns", "town_elven"), "elf", "town", None, "White halls and slender towers among tall trees."),
    ("haven-gondor", _late("western_towns", "haven_gondor"), "gondor", "haven", None, "Harbour of Gondor: quays, ships, tower and houses."),
    ("dunharrow", _late("vales", "dunharrow"), "rohan", "fortress", "place/dunharrow",
     "v2. RotK V-3 'The Muster of Rohan': Dunharrow, the road climbing the cliff in zig-zags with a Púkel-man at every turn, the Firienfeld with its double line of standing stones, the Dimholt's firs and the Dwimorberg's black wall with the Dark Door. Original design."),
    ("dunharrow-muster", _late("vales", "dunharrow_muster"), "rohan", "fortress", None,
     "RotK V-3: Dunharrow at the Muster of Rohan, March TA 3019: the tents of the companies, the horses' lines and the king's pavilion upon the Firienfeld. From TA 3018 (heroes.js, DATED). Original design."),
    ("erech", _late("vales", "erech"), "gondor", "landmark", "place/erech",
     "v2. RotK V-2 'The Passing of the Grey Company': the Hill of Erech, bare and round, worn turf and ribs of grey rock paling to dry grass; on its top the black Stone, round as a great globe, half sunk in a ring of bare earth (drawn about five times life), a winding path, thorns bent by the wind; at its foot the hamlets of the vale with their walled fields, their doors shut. Rock from CC0 Poly Haven rock_face_03 (re-toned). Original design."),
    ("cair-andros", cair_andros, "gondor", "fortress", "place/cair-andros",
     "RotK V-1, V-10 'The Black Gate Opens'; LotR Appendix A (refortified by Túrin II); the ship-shape from "
     "Unfinished Tales, 'Cirion and Eorl': the isle in the Anduin shaped like a great ship, its high rocky prow "
     "pointing north (-Z, upstream) and the white foam breaking on sharp rocks at its point and trailing long down "
     "both sides; white walls with merlons along the cliff-tops and towers under slate cones, a fort at the prow "
     "with an inner ward, a tall keep and a white flag, barracks along the deck, a water-gate and quay with boats "
     "at the stern. River water about the isle at 8.5 m, just above the map's own river ribbon. Rock from CC0 Poly "
     "Haven rock_face_03 (re-toned). Original design."),
    ("rauros", _late("waters", "rauros"), "gondor", "landmark", "place/rauros",
     "v2. FR II-9, II-10: the southern end of Nen Hithoel: Tol Brandir springing sheer out of the water, trees climbing its steep slopes, grey faces and a great spire of stone above; Amon Hen with its summit paved with mighty flags within a crumbling battlement, the high seat upon four carved pillars and its stair, and Amon Lhaw across the water, both wooded; the falls of Rauros between shoulders of rock, the North Stair cut down the western one. Origin at the foot of the falls; the lake lies 41 m higher, north (-Z). Rock and stone from CC0 Poly Haven textures (re-toned). Original design."),
    ("carrock", _late("waters", "carrock"), None, "landmark", "place/carrock",
     "v2. The Hobbit ch. 7 'Queer Lodgings': a great rock, almost a hill of stone, standing in the River; a flat space on its top, a worn path with many steps winding down its side, a little cave at their foot, and a ford of huge flat stones to the grass-land beyond; the river breaking on its northern side. River along Z, water at 8.5 m. Rock and stone from CC0 Poly Haven textures (re-toned). Original design."),
    ("stone-trolls", _late("landmarks", "stone_trolls"), None, "landmark", "place/stone-trolls",
     "v2. The Hobbit ch. 2 'Roast Mutton', FR I-12: Bert, Tom and William about their fire of beech-logs, turned to stone at dawn in the midst of their quarrel: one stooping over the spit, one with his fists up, one sitting on a log with an old bird's nest behind his ear; moss upon them, the black ring of the fire, the spit and its mutton, their barrel, the cave with its stone door ajar, beeches about the clearing. Drawn about ten times life. Original design."),
    ("front-porch", front_porch, None, "landmark", "place/front-porch",
     "Hobbit ch. 4 'Over Hill and Under Hill': the narrow path up the High Pass between a cliff and a fall, and the "
     "dry cave beside it - the goblins' Front Porch - its rough arch in a buttress of rock with deep reveals, a dry "
     "floor, the crack at its back and a brow of broken strata; grey crags, scree and cairns, a few wind-bent pines "
     "below. Original design."),
    ("cross-roads", _late("waters", "cross_roads"), "gondor", "landmark", "place/cross-roads",
     "v2. TT IV-7 'Journey to the Cross-roads': the great ring of old trees, some with gaunt broken tops, about the meeting of the four ways; the huge seated king gnawed by years, a rough-hewn stone with a grinning face and one red eye set in mockery in place of his head, and the old king's head by the roadside, crowned with white and yellow flowers. The roads are the map's. Drawn several times life. Original design."),
    ("henneth-annun", henneth_annun, "gondor", "landmark", "place/henneth-annun",
     "TT IV-5 'The Window on the West': a stream falling in a thin curtain over a rocky lip before a wide cave in the "
     "wooded hills of North Ithilien; a basin below, the stream running on west. The face looks +Z (west). Original design."),
    ("white-towers", _late("tall_towers", "white_towers"), "elf", "landmark", "place/white-towers",
     "v2. FR Prologue, 'The Grey Havens': the three white Elf-towers on three green knolls of the Tower Hills, "
     "Elostirion the westernmost and tallest: flared feet, a corbelled gallery, a high chamber of lit windows, a "
     "spire; a path climbing between them. Original design."),
    ("fords-of-isen", _late("vales", "fords_of_isen"), "rohan", "landmark", "place/fords-of-isen",
     "v2. UT 'The Battles of the Fords of Isen', TT III-8: the river spread in stony shoals about a long eyot, worn stones over both arms, waymarks, willows and alders. River along Z, the eyot in a second arm of it. Drawn some three times life. Original design."),
    ("fords-of-isen-mound", _late("vales", "fords_of_isen_mound"), "rohan", "landmark", None,
     "TT III-8 'The Road to Isengard': the Fords after the battles of TA 3019: on the eyot the mound of the fallen Riders, ringed with stones and set about with spears. From TA 3018 (heroes.js, DATED). Original design."),
    ("last-bridge", _late("landmarks", "last_bridge"), None, "landmark", "place/last-bridge",
     "v2. FR I-12 'Flight to the Ford': the Last Bridge, three great arches of old grey stone over the Hoarwell, ramps down to the East Road, the elf-stone lying green in its midst, rocks and pines at the water's edge. River along +Z; land, road and water are the map's. Original design."),
    ("brandywine-bridge", brandywine_bridge, "hobbit", "landmark", "place/brandywine-bridge",
     "v2. FR Prologue: the Bridge of Stonebows, five stone arches carrying the East Road over the broad Brandywine: "
     "voussoir rings, cutwaters with refuges above, coped parapets, sloping approaches with newel posts; reed beds and "
     "willows along the banks. River along +Z. Original design."),
    ("dimrill-gate", dimrill_gate, None, "landmark", "place/east-gate",
     "FR II-6 'Lothlorien': the Great Gates of Moria opening east on the Dimrill Dale; the Dimrill Stair beside a "
     "falling stream; the long oval Mirrormere with Durin's Stone, a broken column, at its head; the Silverlode "
     "running on east. Gate faces +Z. Original design."),
    ("ford-of-bruinen", _late("waters", "ford_of_bruinen"), "elf", "landmark", "place/ford-of-bruinen",
     "v2. FR I-12 'Flight to the Ford': the Ford of Bruinen, worn stones and shingle, the steep brown bank threaded by its path beyond, pines about the cutting on the hither side. River along +Z. Drawn some four times life. Original design."),
    ("ford-of-bruinen-flood", _late("waters", "ford_of_bruinen_flood"), "elf", "landmark", None,
     "FR I-12 'Flight to the Ford', II-1: the Ford on the day of the flood, 20 October TA 3018: the plumed cavalry of waves, white riders on white horses with frothing manes, great boulders rolling with them, upon the Black Riders in the stream. From TA 3018 (heroes.js, DATED). Original design."),
    ("shelobs-lair", shelobs_lair, None, "landmark", "place/shelobs-lair",
     "TT IV-9 'Shelob's Lair': the dark tunnel mouth of Torech Ungol in a grey-black cliff at the head of the Stairs, "
     "webs across it, bones on the ledge. Face +Z. Original design."),
    ("field-of-cormallen", _late("vales", "field_of_cormallen"), "gondor", "landmark", "place/field-of-cormallen",
     "v2. RotK VI-4 'The Field of Cormallen': the wide green land bordered by stately dark-leaved trees laden with scarlet blossom, some golden (culumalda), an aisle of lofty trees for the way in. Original design."),
    ("field-of-cormallen-host", _late("vales", "field_of_cormallen_host"), "gondor", "landmark", None,
     "RotK VI-4: the Field on the day of praise, 8 April TA 3019: the high-seats of green turves under the three banners, the host in ranks and companies, the captains' pavilions. From TA 3018 (heroes.js, DATED). Original design."),
    ("rhosgobel", _late("landmarks", "rhosgobel"), None, "dwelling", "place/rhosgobel",
     "v2. FR II-2; Hobbit ch. 7; UT 'The Istari': Radagast's dwelling near the western eaves of Mirkwood, 'the brown hay': a russet thorn hedge about a "
     "clearing, a low round house of timber and deep thatch built about a living oak, herb-beds, bee-skeps, a well, a byre, houses for birds, deer. "
     "Little is told: the design is ours. Original design."),
    ("moria-gate", _late("landmarks", "west_gate"), "dwarf", "delving", "place/moria",
     "v3. FR II-4 'A Journey in the Dark': the Walls of Moria, great grim cliffs over the dark lake of the dammed Sirannon; two huge holly trees, and between "
     "them the Doors of Durin in ithildin: the arch of letters, the pillars and the trees with their crescent moons, hammer, anvil and crown with seven stars, "
     "the star of the House of Fëanor; paving, broken steps, the old road under the water, drowned hollies, the Watcher's arms. Original design."),
    ("weathertop", _late("landmarks", "weathertop"), "numenorean", "ruin", "place/weathertop",
     "v2. FR I-11 'A Knife in the Dark': the wide ring of ancient stonework on the flattened top, crumbling or covered with age-long grass, the stumps of its "
     "towers, flagstones in the turf; in the middle the cairn of broken stones blackened as if with fire, Gandalf's marks on the topmost (the hill itself is the "
     "atlas's landform). Original design."),
    ("bucklebury-ferry", bucklebury_ferry, "hobbit", "landmark", "place/bucklebury-ferry",
     "FR I-5 'A Conspiracy Unmasked': the flat ferry-raft between two lamp-lit landing stages on the Brandywine, "
     "Buckland rising on the east bank; a Black Rider on the far stage. River along +Z, Buckland +X. Original design."),
    # (sarn-gebir: built but not placed - the Emyn Muil gorge's river steps hide or strand it; see sarn_gebir())
    ("old-ford", old_ford, None, "landmark", "place/old-ford",
     "The Hobbit ch. 7; UT 'The Disaster of the Gladden Fields': the ford of the Old Forest Road over the Anduin, "
     "its line of stones beside the broken piers of the fallen bridge. River along +Z. Original design."),
    ("forsaken-inn", _late("wayside", "forsaken_inn"), None, "dwelling", "place/forsaken-inn",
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
    ("back-door", _late("landmarks", "back_door"), "dwarf", "landmark", "place/back-door",
     "v2. The Hobbit ch. 11 'On the Doorstep': high on the Mountain's west side the narrow ledge to the little steep-walled bay, grassy-floored and quiet, its back smooth and upright, the grey stone and the old thrush. Bay faces +Z. Drawn large. Original design."),
    ("back-door-dwarves", _late("landmarks", "back_door_dwarves"), "dwarf", "landmark", None,
     "The Hobbit ch. 11: the hidden bay in TA 2941: Bilbo sitting on the doorstep, dwarves about their fire, the last light at the keyhole. In TA 2941 only (heroes.js, DATED). Original design."),
    ("greenfields", _late("landmarks", "greenfields"), "hobbit", "landmark", "place/greenfields",
     "v2. The Hobbit ch. 1: the Battle of Green Fields - the Bullroarer on his horse, club swung through, King Golfimbul's crowned head sailing through the air toward the rabbit-hole it went down, the goblins of Mount Gram breaking, the Shire's folk running up behind; hedged fields about. Several times life. Original design."),
    ("isenmouthe", _late("strongholds", "isenmouthe"), "dark", "landmark", "place/isenmouthe",
     "RotK VI-2: Carach Angren, the pass from Udun into Gorgoroth - the works across its saddle (the map's ranges "
     "make the pass): a rampart of earth with its gate-tower and towers, the deep ditch and its single bridge, "
     "forts on rock knolls at the spur-ends, orc-huts behind. Rampart faces +Z. Original design."),
    ("brandy-hall", _late("shire_halls", "brandy_hall"), "hobbit", "dwelling", "place/brandy-hall",
     "FR I-5 and the Prologue: the Brandybucks' great mansion delved into Buck Hill - three large front-doors, many "
     "side-doors and about a hundred round windows on terraces up the hill's west face - with Bucklebury's smials and "
     "houses about it and lawns falling toward the River. Front faces +Z. Original design."),
    ("crickhollow", _late("shire_halls", "crickhollow"), "hobbit", "dwelling", "place/crickhollow",
     "FR I-5: the house at Crickhollow - long and low with no upper storey, a roof of turf, round windows and a large "
     "round door - behind a hedge with a narrow gate on a lane. Drawn several times life. Original design."),
    ("bywater", _late("shire_halls", "bywater"), "hobbit", "village", "place/bywater",
     "FR I-1, I-2; RotK VI-8: Bywater on the Water - the Pool, the Green Dragon inn by the road with its painted "
     "sign, hobbit houses with round doors along the lane, holes in the bank behind, hedges and gardens. The Pool "
     "lies on the map's own river (+Z). Original design."),
    ("beacon", beacon, "gondor", "landmark", ["relief/amon-din", "relief/eilenach", "relief/nardol", "relief/erelas",
                                              "relief/min-rimmon", "relief/calenhad", "relief/halifirien"],
     "RotK V-1, V-3: a beacon of Gondor on its hill-top: a round dry-stone platform on the hill's rocky crown, a "
     "tall crib of logs with a heap of brushwood on it ready to be kindled, the beacon-wardens' stone hut and its "
     "wood-stack. Original design."),
    ("barrow-downs", _late("landmarks", "barrow_downs"), "numenorean", "landmark", "relief/barrow-downs",
     "v2. FR I-7, I-8 'Fog on the Barrow-downs': fourteen green barrows on the crown of the downs, the greater ringed with standing stones like jagged teeth; the great barrow's low door between its slabs, a pale gleam within; a lone stone like a finger; two great stones like the pillars of a headless door. Original design."),
    ("old-man-willow", _late("landmarks", "old_man_willow"), "wild", "landmark", "place/old-forest",
     "v2. FR I-6 'The Old Forest': Old Man Willow by the slow brown Withywindle, a bole of twisted strands gaping in wide fissures, limbs like reaching arms with long-fingered hands of leaves, roots in the water; lesser willows along the banks. Drawn many times life to stand above the Forest's trees. Original design."),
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
    ("great-smials", _late("shire_halls", "great_smials"), "hobbit", "dwelling", "place/tuckborough",
     "Prologue, Hobbit ch. 1: the Great Smials of Tuckborough, the Tooks' many-tunnelled smial in a long green ridge - "
     "tiers of round windows, many round doors, a great round door at the head of terraced steps, gardens, a lawn "
     "and hedges before it. Faces south. Original design."),
    ("orthanc-isengard", _late("isengard", "orthanc_isengard"), "isengard", "fortress", "place/isengard",
     "v3. TT III-8, III-10: a ring-wall like towering cliffs about a mile across, one arch in its southern side with iron doors at either end of the "
     "tunnel; halls cut into its inner face between piers and ledges, countless windows and dark doors; eight roads to the centre between chained "
     "pillars of marble, copper and iron; furnace-halls with great stacks, barracks, felled timber, shafts under low domes lit from beneath red, blue "
     "and green, iron wheels; at the centre Orthanc, black and gleaming, four many-sided piers opening into horns, a stair of 27 steps, the door, the "
     "railed balcony. Tower drawn ~2x the text's 500 ft and broad, so it reads on the map. Arch faces +Z. Original design."),
    ("delving-dwarf", _late("dwarf_halls", "delving_dwarf"), "dwarf", "delving", None,
     "A delving of the Dwarves (kit): the mountain's foot cut to a carved front in three stages, the gate within nested jambs, tiers of lit windows, a "
     "paved terrace with towers, forges and stone houses, a broad stair to the road. Original design."),
    ("michel-delving", _late("strongholds", "michel_delving"), "hobbit", "town", "place/michel-delving",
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
