"""ArdaMap map-scale settlements of the Free Peoples (campaign-map pieces).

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
    return m


# ============================================================ builder
def _rgb(c):
    if isinstance(c, (int, float)):
        return (float(c),) * 3
    return tuple(float(v) for v in c)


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


def field(b, x0, x1, z0, z1, nx, nz, fn, paint_fn, skirt=-10.0, keep=None):
    """Heightfield y = fn(x, z) as flat-shaded triangles; paint_fn(x, z, y, nrm) -> (mat, col).
    Faces where keep(x, z) is False are skipped. A skirt hangs from the outer edge."""
    xs = [x0 + (x1 - x0) * i / nx for i in range(nx + 1)]
    zs = [z0 + (z1 - z0) * j / nz for j in range(nz + 1)]
    Y = [[fn(x, z) + LIFT for x in xs] for z in zs]
    for j in range(nz):
        for i in range(nx):
            cxm, czm = (xs[i] + xs[i + 1]) / 2, (zs[j] + zs[j + 1]) / 2
            if keep is not None and not keep(cxm, czm):
                continue
            p00 = (xs[i], Y[j][i], zs[j])
            p10 = (xs[i + 1], Y[j][i + 1], zs[j])
            p01 = (xs[i], Y[j + 1][i], zs[j + 1])
            p11 = (xs[i + 1], Y[j + 1][i + 1], zs[j + 1])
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


def radial(b, cx, cz, R, nr, na, fn, paint_fn, skirt=-10.0):
    """Disc heightfield; fn(x, z) -> y. Rings toward the rim, skirt below the rim."""
    rings = [R * (k / nr) ** 0.85 for k in range(nr + 1)]
    rows = []
    for rr in rings:
        if rr == 0:
            rows.append([(cx, fn(cx, cz) + LIFT, cz)] * na)
        else:
            rows.append([(cx + rr * math.sin(math.tau * a / na), fn(cx + rr * math.sin(math.tau * a / na),
                                                                    cz + rr * math.cos(math.tau * a / na)) + LIFT,
                          cz + rr * math.cos(math.tau * a / na)) for a in range(na)])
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


def ribbon(b, pts, width, y_fn, mat, col, lift=0.6):
    """A flat strip following [(x, z)] on the ground (streams, roads)."""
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
def minas_tirith():
    """RotK V-1: seven walled circles on the knee of Mindolluin, gates zig-zagging, the rock
    prow dividing all circles but the first, the white Tower of Ecthelion on the Citadel."""
    b = B(701)
    R = [480, 412, 346, 284, 226, 172, 120]
    Y = [6 + 40 * k for k in range(7)]           # terrace levels 1..7 (Citadel at Y[6]); heights exaggerated a little
    A = math.radians(152)
    gate_ang = [0.0, -0.75, 0.75, -0.75, 0.75, -0.75, 0.0]
    stone = WHITE_C
    # Terraces (annular sectors) and walls.
    for k in range(7):
        r_out = R[k]
        r_in = R[k + 1] if k < 6 else 0
        nseg = 36
        for i in range(nseg):
            t0, t1 = -A + 2 * A * i / nseg, -A + 2 * A * (i + 1) / nseg
            a0, a1 = P(t0, r_out - 4), P(t1, r_out - 4)
            if r_in > 0:
                c0, c1 = P(t1, r_in), P(t0, r_in)
                q = [(a0[0], Y[k], a0[1]), (a1[0], Y[k], a1[1]), (c0[0], Y[k], c0[1]), (c1[0], Y[k], c1[1])]
            else:
                q = [(a0[0], Y[k], a0[1]), (a1[0], Y[k], a1[1]), (0, Y[k], 0)]
            b.face(q, WHITE, (0.8, 0.8, 0.78), d=(0, 1, 0))
        y0 = -10 if k == 0 else Y[k - 1]
        top = Y[k] + (34 if k == 0 else 6)
        g = [(gate_ang[k], 16)]
        col = (0.6, 0.6, 0.63) if k == 0 else stone          # the outer wall of darker stone
        ring_wall(b, 0, 0, r_out, -A, A, y0, top, 14 if k == 0 else 7, WHITE, col, seg=22 if k else 18, gaps=g,
                  merlon=11 if k in (0, 6) else 0, inner_y0=Y[k], inner_col=mul(col, 0.8))
        # gatehouse towers flanking each gate
        for s in (-1, 1):
            gx, gz = P(gate_ang[k] + s * 20 / r_out, r_out + 2)
            obox(b, Frame(gx, y0, gz, gate_ang[k]), -7, 7, 0, top - y0 + 7, -8, 8, WHITE, mul(col, 1.02))
            crown(b, gx, gz, 8.5, top + 7, 8, 2.4, WHITE, col)
        lx, lz = P(gate_ang[k], r_out + 2)
        obox(b, Frame(lx, top - 8, lz, gate_ang[k]), -16, 16, 0, 8, -6, 6, WHITE, mul(col, 0.95))   # lintel over gate
        obox(b, Frame(lx, (Y[k - 1] if k else 0), lz, gate_ang[k]), -9, 9, 0, top - 9 - (Y[k - 1] if k else 0),
             -5.5, 5.5, WHITE, (0.12, 0.1, 0.09), top=False)                                       # dark gateway
    # The rock prow: from the Citadel east to the second circle, its top level with the Citadel.
    prow = [(-34, 70), (-22, R[1] - 70), (0, R[1] - 4), (22, R[1] - 70), (34, 70)]
    prism(b, prow, 0, Y[6], ROCK, (1.25, 1.24, 1.2), top_col=(1.2, 1.2, 1.18))
    path_wall(b, [(-30, 78), (-18, R[1] - 72), (0, R[1] - 8), (18, R[1] - 72), (30, 78)], lambda x, z: Y[6], 4, 2.4,
              WHITE, stone, merlon=9)
    # Houses on each level: tall, white, slate-roofed, facing outward.
    rng = b.rng
    for k in range(6):
        lo, hi = R[k + 1] + 18, R[k] - 18
        rows = max(1, int((hi - lo) / 22))
        for row in range(rows):
            rr = lo + (row + 0.5) * (hi - lo) / rows
            n = int(2 * A * rr / 24)
            for i in range(n):
                th = -A + 0.05 + (2 * A - 0.1) * (i + 0.5) / n + rng.uniform(-0.01, 0.01)
                x, z = P(th, rr)
                if abs(x) < 46 and z > 40:
                    continue                           # the prow
                if any(abs(th - g) * rr < 14 for g in (gate_ang[k], gate_ang[k + 1])):
                    continue                           # streets to the gates
                if rng.random() < 0.08:
                    continue
                w, d = rng.uniform(15, 21), rng.uniform(13, 18)
                h = rng.uniform(12, 22) + (8 if row == rows - 1 else 0)
                f = Frame(x, Y[k], z, th + math.pi / 2)
                if rng.random() < 0.35:
                    obox(b, f, -w / 2, w / 2, -4, h, -d / 2, d / 2, WHITE, mul(stone, rng.uniform(0.9, 1.0)), top=False)
                    hip(b, f, w, d, h, 32, SLATE, (0.95, 0.98, 1.1))
                else:
                    gable(b, f, w, d, h, rng.uniform(34, 44), WHITE, SLATE, mul(stone, rng.uniform(0.9, 1.0)),
                          (0.95, 0.98, 1.1))
    # The Citadel: Court of the Fountain, the White Tree, the Tower Hall and the Tower of Ecthelion.
    yc = Y[6]
    b.face([(x, yc + 0.3, z) for x, z in circle(0, 20, 34, 14)], PAINT, (0.42, 0.6, 0.3), d=(0, 1, 0))     # lawn
    b.face([(x, yc + 0.5, z) for x, z in circle(0, 20, 6, 10)], PAINT, (0.4, 0.62, 0.78), d=(0, 1, 0))     # fountain
    tx, tz = 16, 8
    cyl(b, tx, tz, 0.9, yc, yc + 7, 5, PAINT, (0.95, 0.95, 0.93), top=False)                            # the White Tree
    for k in range(5):
        a = math.tau * k / 5
        obox(b, Frame(tx, yc + 6, tz, a), -0.3, 0.3, 0, 5.5, 0, 3.2, PAINT, (0.95, 0.95, 0.93))
    hall = Frame(0, yc, -48, 0)
    gable(b, hall, 30, 52, 20, 30, WHITE, SLATE, stone, (0.7, 0.74, 0.84))
    TH = 125                                                                                         # 50 fathoms, and some
    cyl(b, 0, -86, 14, yc - 4, yc + TH, 16, WHITE, (1.1, 1.1, 1.08), top=False)
    cyl(b, 0, -86, 16.5, yc + TH, yc + TH + 7, 16, WHITE, (1.05, 1.05, 1.03), top=True)               # gallery
    crown(b, 0, -86, 16.5, yc + TH + 7, 24, 2.6, WHITE, (1.05, 1.05, 1.03))
    cyl(b, 0, -86, 9, yc + TH + 7, yc + TH + 22, 12, WHITE, (1.1, 1.1, 1.1), top=False)
    cone(b, 0, -86, 10.5, yc + TH + 22, yc + TH + 60, 12, PAINT, (1.05, 1.07, 1.12))                   # silver pinnacle
    obox(b, Frame(0, yc + TH + 60, -86, 0), -0.4, 0.4, 0, 14, -0.4, 0.4, PAINT, (0.2, 0.2, 0.22))
    fy = yc + TH + 68
    b.face([(0, fy, -86), (0, fy + 6, -86), (11, fy + 3, -86)], PAINT, (1.1, 1.1, 1.1), d=(0, 0, 1))
    b.face([(0, fy, -86), (11, fy + 3, -86), (0, fy + 6, -86)], PAINT, (1.1, 1.1, 1.1), d=(0, 0, -1))
    # Mindolluin's shoulder: rock behind the city, swallowing the back of every circle.
    def mtn(x, z):
        d = -z - 0.5 * abs(x)
        h = 300 * smooth(-30, 200, d) + 120 * smooth(200, 600, d)
        h += 150 * math.exp(-(x / 260) ** 2) * smooth(240, 620, d)               # Mindolluin rising behind
        ridges = 1 - abs(fbm(x, z, 200, 5, 3.0))
        h += 60 * (ridges - 0.5) * smooth(0, 120, h) + 22 * fbm(x, z, 60, 3, 7.0) * smooth(0, 60, h)
        h *= smooth(690, 470, abs(x)) * smooth(-860, -640, z)                   # fade out inside the patch
        return h - 12

    def mpaint(x, z, y, nrm):
        if nrm.y > 0.86 and y < 260:
            return PAINT, mul((0.48, 0.56, 0.34), 0.85 + 0.15 * fbm(x, z, 50))
        if y > 620 and nrm.y > 0.7:
            return ROCK, (1.25, 1.27, 1.32)
        return ROCK, mul((1.0, 0.98, 0.95), 0.62 + 0.42 * nrm.y)
    field(b, -780, 780, -900, -30, 40, 26, mtn, mpaint, skirt=None, keep=lambda x, z: mtn(x, z) > -4)
    return b, (1100, 960), 600


def edoras():
    """TT III-6: a green hill within a dike, a mighty wall and a thorny fence; houses; on a
    green terrace at the top the great hall Meduseld, its roof thatched (as it seemed) with gold."""
    b = B(702)
    rng = b.rng

    def hill(x, z):
        r = math.hypot(x, z)
        y = 72 * (1 - smooth(46, 236, r)) ** 1.05
        y -= 8 * math.exp(-((r - 248) / 6) ** 2)                 # the dike
        y += 6 * math.exp(-((r - 233) / 5) ** 2)                 # its bank
        if r < 46:
            y = 72.5
        return y + 1.6 * fbm(x, z, 40) - 1.0

    def paint_h(x, z, y, nrm):
        path = abs(x) < 6 and z > 40
        if path:
            return TURF, (0.75, 0.6, 0.42)
        v = 0.88 + 0.14 * fbm(x, z, 50)
        return TURF, (v, v * 1.02, v * 0.95)
    radial(b, 0, 0, 262, 14, 44, hill, paint_h)
    # The high wall and thorny fence: a timber palisade on the bank, a gate on the front.
    ring_wall(b, 0, 0, 230, -math.pi, math.pi, 0, 12, 2.4, TIMBER, (0.9, 0.76, 0.62), seg=12, gaps=[(0.0, 9)],
              inner_y0=0)
    for s in (-1, 1):
        gx, gz = P(s * 12 / 228, 230)
        obox(b, Frame(gx, -2, gz, 0), -4, 4, 0, 16, -4, 4, TIMBER, (0.8, 0.66, 0.52))
        gable(b, Frame(gx, 0, gz, 0), 8, 8, 16, 45, TIMBER, THATCH, (0.8, 0.66, 0.52), (0.9, 0.85, 0.75), base=12)
    # Houses on the slopes, ridges along the contours.
    placed = []
    for i in range(400):
        if len(placed) >= 95:
            break
        r = rng.uniform(64, 214)
        th = rng.uniform(-math.pi, math.pi)
        x, z = P(th, r)
        if (abs(x) < 16 and z > 30) or any(math.hypot(x - px, z - pz) < 21 for px, pz in placed):
            continue
        placed.append((x, z))
        w, d = rng.uniform(9, 12), rng.uniform(16, 26)
        f = Frame(x, hill(x, z) - 0.5, z, th + math.pi / 2)
        gable(b, f, w, d, rng.uniform(3.6, 4.6), rng.uniform(50, 58), TIMBER, THATCH, (0.82, 0.68, 0.52),
              mul((1.2, 1.12, 0.92), rng.uniform(0.85, 1.05)))
    # Meduseld: a great hall on the green terrace, golden roof, golden door posts, a porch.
    y0 = 72.5
    f = Frame(0, y0, -8, 0)
    obox(b, f, -19, 19, -3, 4, -50, 50, TIMBER, (0.55, 0.55, 0.53))                        # stone plinth
    gable(b, f, 30, 84, 15, 50, TIMBER, GOLD, (0.82, 0.64, 0.46), (1.0, 0.95, 0.8), base=4)
    pf = Frame(0, y0, 40, 0)
    gable(b, pf, 22, 12, 11, 42, TIMBER, GOLD, (0.82, 0.64, 0.46), (1.0, 0.95, 0.8), base=4)
    for x in (-8.5, -3, 3, 8.5):
        obox(b, Frame(x, y0 + 4, 47, 0), -0.8, 0.8, 0, 8, -0.8, 0.8, GOLD, (1, 0.9, 0.7))      # golden posts
    ridge = y0 + 15 + 15 * math.tan(math.radians(50))
    for zc in (-50.5, 34):                                                                  # gable finials
        for s in (-1, 1):
            obox(b, Frame(s * 3.2, ridge - 3, zc, 0), -0.7, 0.7, 0, 10, -0.4, 0.4, TIMBER, (0.6, 0.45, 0.3))
    # The stone stair down from the terrace, with a basin at its foot.
    for k in range(12):
        z = 50 + k * 3.4
        obox(b, Frame(0, hill(0, z + 1.7) - 0.6, z + 1.7, 0), -6, 6, -2, 1.2, -1.7, 1.7, TIMBER, (0.66, 0.66, 0.64))
    cyl(b, 0, 96, 5, hill(0, 96) - 1, hill(0, 96) + 1.4, 10, TIMBER, (0.66, 0.66, 0.64))
    return b, (524, 524), 120


def helms_deep():
    """TT III-7: the Hornburg on a spur of rock at the mouth of the gorge, the Deeping Wall
    across the coomb, the Deeping-stream through a culvert, Helm's Dike further out."""
    b = B(703)
    rng = b.rng

    def raw(x, z):
        gorge_w = 34 + max(0.0, z + 60) * 0.42                   # the gorge widens toward the coomb
        side = smooth(gorge_w, gorge_w + 70, abs(x + 10))
        cliff = (135 - max(0.0, z) * 0.34) * side
        y = max(cliff, 0) + 5 * fbm(x, z, 60, 4, 1.0) + 14 * (1 - abs(fbm(x, z, 90, 3, 9.0))) * side
        spur = 54 * math.exp(-(((x - 70) / 44) ** 2 + ((z - 4) / 38) ** 2))
        y = max(y, spur + 1)
        dike = 5 * math.exp(-((z - 230 - 0.0008 * x * x) / 6) ** 2)
        return y + dike
    ground = faded(raw, -300, 300, -380, 320, 150)

    def paint(x, z, y, nrm):
        if nrm.y < 0.72:
            return ROCK, mul((0.92, 0.9, 0.86), 0.66 + 0.36 * nrm.y)
        if y > 60:
            return TURF, mul((0.78, 0.82, 0.68), 0.85 + 0.15 * fbm(x, z, 40))
        return TURF, mul((0.95, 0.98, 0.82), 0.88 + 0.12 * fbm(x, z, 40))
    field(b, -300, 300, -380, 320, 42, 46, ground, paint)
    stream = [(-14 + 5 * math.sin(z / 40), z) for z in range(-380, 321, 20)]
    ribbon(b, stream, 7, ground, PAINT, (0.34, 0.52, 0.64))
    s_ = (0.86, 0.84, 0.8)
    sy = ground(70, 4)
    # The Hornburg: walls round the spur top, a lofty tower, a hall.
    hp = circle(70, 4, 40, 10, 0.2)
    path_wall(b, hp, lambda x, z: ground(x, z), 16, 5, STONE, s_, closed=True, merlon=6)
    tower(b, 82, -10, 13, sy, 58, STONE, col=s_, crenel=True, n=14)
    hf = Frame(56, sy, 14, 0.3)
    obox(b, hf, -12, 12, -4, 18, -9, 9, STONE, mul(s_, 0.95), top=False)
    hip(b, hf, 24, 18, 18, 35, STONE, (0.58, 0.58, 0.62))
    # Causeway ramp to the Hornburg gate.
    for k in range(9):
        z = 50 + k * 9
        obox(b, Frame(58, ground(58, z) - 1, z, 0.2), -5, 5, -2, 3 + (8 - k) * 2.2, -5, 5, STONE, mul(s_, 0.9))
    # The Deeping Wall: twenty feet high, four men abreast, across the mouth of the coomb.
    wall_pts = [(36, 8), (0, 2), (-40, 0), (-84, 4), (-118, 12)]
    path_wall(b, wall_pts, lambda x, z: ground(x, z), 10, 7, STONE, s_, merlon=5)
    obox(b, Frame(-14, ground(-14, 1) - 1, 1, 0), -4, 4, -1, 4.5, -4.5, 4.5, PAINT, (0.06, 0.05, 0.05), top=False)
    return b, (600, 700), 200


def rivendell():
    """FR II-1: Elrond's house above the river in a deep hidden valley; terraces, many
    windows, falls from the valley sides, trees and the sound of water."""
    b = B(704)
    rng = b.rng

    def raw(x, z):
        river = 18 * smooth(0, 38, abs(x + 30))
        east = 26 + 160 * smooth(120, 300, x)
        west = 180 * smooth(-90, -290, x)
        y = river + (east - 26) * (x > 0) + west + 10 * fbm(x, z, 60, 4, 2.0)
        terr = 28 + 12 * smooth(40, 170, x)
        if 30 < x < 200 and -120 < z < 110:
            y = max(min(y, terr), terr - 2)
        return y - 6
    ground = faded(raw, -320, 320, -320, 320, 70)

    def paint(x, z, y, nrm):
        if abs(x + 30) < 9 and y < 0:
            return PAINT, (0.38, 0.6, 0.72)
        if nrm.y < 0.6:
            return ROCK, mul((0.85, 0.84, 0.82), 0.7 + 0.3 * nrm.y)
        return PAINT, mul((0.40, 0.56, 0.28), 0.85 + 0.2 * fbm(x, z, 40))
    field(b, -320, 320, -320, 320, 40, 40, ground, paint)
    w = (0.96, 0.95, 0.9)
    roof = (0.62, 0.68, 0.74)
    halls = [(72, -40, 0.15, 32, 54, 15), (116, 34, -0.1, 28, 44, 13), (156, -76, 0.2, 24, 38, 12),
             (62, 66, 0.05, 26, 34, 12), (128, -8, -0.05, 22, 26, 18), (168, 76, -0.25, 24, 30, 11),
             (96, -100, 0.4, 20, 26, 10)]
    for x, z, yaw, wd, dp, h in halls:
        yb = ground(x, z)
        f = Frame(x, yb, z, yaw)
        obox(b, f, -wd / 2, wd / 2, -8, h, -dp / 2, dp / 2, WHITE, w, top=False)
        hip(b, f, wd, dp, h, 26, SLATE, roof, over=2.2)
        obox(b, f, -wd / 2 - 4, wd / 2 + 4, h * 0.45, h * 0.45 + 0.8, dp / 2, dp / 2 + 5, WHITE, w)     # balcony
        for u in (-wd / 2 - 3.5, wd / 2 + 3.5):
            obox(b, f, u - 0.4, u + 0.4, -2, h * 0.45, dp / 2 + 4, dp / 2 + 4.8, WHITE, w)
    for x, z, hgt in ((94, -2, 46), (142, 52, 38), (182, -40, 42), (48, 18, 34)):
        yb = ground(x, z)
        tower(b, x, z, 5.5, yb, hgt, WHITE, SLATE, w, roof, n=10, roof_h=20)
    # Terrace walls stepping down toward the river.
    for k, xr in enumerate((36, 52)):
        pts = [(xr, -130 + k * 20), (xr + 6, 0), (xr, 118 - k * 20)]
        path_wall(b, pts, lambda x, z: ground(x, z) - 8, 8, 3, WHITE, mul(w, 0.92))
    # Falls on the west side into pools.
    for z in (-150, 60, 200):
        pts = [(xx, z + 3 * math.sin(xx / 15)) for xx in range(-230, -39, 12)]
        ribbon(b, pts, 6, ground, PAINT, (0.88, 0.94, 0.98), lift=1.2)
    ribbon(b, [(-30 + 6 * math.sin(z / 50), z) for z in range(-320, 321, 20)], 12, ground, PAINT, (0.4, 0.6, 0.72))
    # Trees on the valley sides.
    for _ in range(170):
        x, z = rng.uniform(-290, 290), rng.uniform(-290, 290)
        if 30 < x < 200 and -130 < z < 120:
            continue
        y = ground(x, z)
        if abs(x + 30) < 16:
            continue
        kind = "cone" if y > 90 or rng.random() < 0.45 else "round"
        col = rng.choice(CONIFER) if kind == "cone" else rng.choice(GREENS)
        tree(b, x, y, z, rng.uniform(18, 28), rng.uniform(6, 10), col, kind=kind)
    return b, (640, 640), 190


def caras_galadhon():
    """FR II-7: a green hill thronged with mallorn-trees, ringed by a fosse and a green wall;
    grey trunks, golden leaves, white flets; the greatest tree and its high hall."""
    b = B(705)
    rng = b.rng

    def hill(x, z):
        r = math.hypot(x, z)
        y = 34 * (1 - smooth(0, 270, r) ** 1.3)
        y += 9 * math.exp(-((r - 282) / 7) ** 2)                 # the green wall
        y -= 8 * math.exp(-((r - 300) / 8) ** 2)                 # the fosse
        return y + 1.5 * fbm(x, z, 50) - 1

    def paint(x, z, y, nrm):
        r = math.hypot(x, z)
        if 274 < r < 290:
            return TURF, (0.62, 0.82, 0.55)
        v = 0.92 + 0.12 * fbm(x, z, 40)
        return TURF, (v * 0.95, v * 1.05, v * 0.85)
    radial(b, 0, 0, 318, 16, 48, hill, paint)
    # A white bridge across the fosse to the gate.
    obox(b, Frame(0, hill(0, 300) + 2, 300, 0), -6, 6, -2, 1.5, -20, 20, WHITE, (0.97, 0.97, 0.94))
    gold_c = [(0.94, 0.75, 0.3), (0.98, 0.82, 0.36), (0.9, 0.68, 0.25), (1.0, 0.86, 0.45)]
    trunk = (0.72, 0.72, 0.7)
    trees = [(0, -10, 130, True)]
    for _ in range(26):
        for _ in range(40):
            r, th = rng.uniform(60, 250), rng.uniform(-math.pi, math.pi)
            x, z = P(th, r)
            if all(math.hypot(x - t[0], z - t[1]) > 50 for t in trees):
                trees.append((x, z, rng.uniform(90, 120), False))
                break
    for x, z, h, great in trees:
        y = hill(x, z)
        tr = 8.5 if great else rng.uniform(4.5, 6)
        cyl(b, x, z, tr, y - 4, y + h * 0.72, 7, PAINT, trunk, top=False)
        cyl(b, x, z, tr * 0.6, y + h * 0.72, y + h * 0.9, 6, PAINT, trunk, top=False)
        for k in range(4 if great else 3):
            ang = rng.uniform(0, math.tau)
            off = h * 0.12
            cy = y + h * rng.uniform(0.66, 0.9)
            ico(b, (x + off * math.cos(ang), cy, z + off * math.sin(ang)), h * (0.21 if not great else 0.24), PAINT,
                rng.choice(gold_c), squash=(1, 0.72, 1), sub=1)
        flets = (0.36, 0.5, 0.62) if great else ((0.48,) if rng.random() < 0.6 else (0.38, 0.56))
        for fl in flets:
            fy = y + h * fl
            fr = tr + (13 if great else 8)
            cyl(b, x, z, fr, fy - 0.8, fy, 10, WHITE, (0.98, 0.97, 0.93))
        if great:
            fy = y + h * 0.7
            gable(b, Frame(x + 4, fy, z, 0.4), 12, 16, 6, 35, WHITE, WHITE, (0.98, 0.97, 0.93), (0.9, 0.9, 0.86), base=0)
    # A white stair winding up the greatest tree.
    x, z, h, _ = trees[0]
    y = hill(x, z)
    for k in range(18):
        a = k * 0.9
        obox(b, Frame(x + 8 * math.cos(a), y + 2 + k * h * 0.021, z + 8 * math.sin(a), a), -1.4, 1.4, 0, 0.5, -2.2, 2.2,
             WHITE, (0.98, 0.97, 0.93))
    return b, (636, 636), 140


def grey_havens():
    """RotK VI-9 (and LotR Appendix A): the Havens in the Gulf of Lhûn; white quays and halls
    of Círdan, white ships waiting."""
    b = B(706)
    rng = b.rng

    def raw(x, z):
        y = 14 * smooth(10, -160, z) + 3 + 8 * smooth(-160, -320, z) + 3 * fbm(x, z, 60)
        return y if z < 6 else -10
    ground = faded(raw, -260, 260, -340, 1000, 60)

    def paint(x, z, y, nrm):
        if nrm.y < 0.7:
            return ROCK, mul((0.9, 0.9, 0.9), 0.7 + 0.3 * nrm.y)
        return PAINT, mul((0.48, 0.62, 0.34), 0.88 + 0.15 * fbm(x, z, 40))
    field(b, -260, 260, -340, 6, 26, 18, ground, paint)
    w = (0.97, 0.97, 0.95)
    # Quays: a long white quay along the shore and three piers.
    obox(b, Frame(0, -10, 2, 0), -240, 240, 0, 13, -8, 8, WHITE, w)
    for x in (-150, -10, 130):
        obox(b, Frame(x, -10, 70, 0), -9, 9, 0, 12.5, -60, 60, WHITE, w)
        ship(b, x + 24, 0, 85, 0.0, 46, swan=True)
    obox(b, Frame(-10, -10, 145, 0), -11, 11, 0, 12.5, -12, 12, WHITE, w)
    tower(b, -10, 145, 6, 2.5, 34, WHITE, SLATE, w, (0.62, 0.68, 0.74), n=12, roof_h=14)
    # Halls of the Havens.
    for x, z, wd, dp, h in ((-170, -50, 30, 24, 13), (-110, -40, 26, 40, 15), (-40, -45, 30, 26, 12),
                            (40, -60, 38, 26, 16), (110, -45, 26, 32, 13), (175, -50, 24, 30, 12),
                            (-60, -120, 34, 26, 14), (60, -130, 44, 30, 18), (-150, -130, 26, 22, 11)):
        f = Frame(x, ground(x, z), z, rng.uniform(-0.1, 0.1))
        obox(b, f, -wd / 2, wd / 2, -6, h, -dp / 2, dp / 2, WHITE, w, top=False)
        hip(b, f, wd, dp, h, 24, SLATE, (0.62, 0.68, 0.74), over=2)
    tower(b, 0, -170, 7, ground(0, -170), 44, WHITE, SLATE, w, (0.62, 0.68, 0.74), n=12, roof_h=18)
    for _ in range(40):
        x, z = rng.uniform(-250, 250), rng.uniform(-330, -100)
        tree(b, x, ground(x, z), z, rng.uniform(12, 18), rng.uniform(4, 6), rng.choice(GREENS + CONIFER),
             kind=rng.choice(["round", "tall", "cone"]))
    return b, (520, 520), 50


def hobbiton():
    """FR I-1: the Hill with Bag End under it (round green door, garden), the hobbit-holes
    of Bagshot Row, gardens and hedges, the mill by the Pool, the Party Field's great tree."""
    b = B(707)
    rng = b.rng

    def bell(r):
        return 46 * math.exp(-(r / 88) ** 2)

    def hill(x, z):
        r = math.hypot(x, z + 20)
        y = bell(r) + 1.2 * fbm(x, z, 30)
        if -30 < x < 30 and 12 < z < 32:
            y = max(y, bell(34))                                 # Bag End's garden terrace
        return y - 0.6

    def paint(x, z, y, nrm):
        v = 0.95 + 0.12 * fbm(x, z, 25)
        if 150 < z < 190 and -170 < x < -60:
            return TURF, (0.7, 0.85, 1.05)
        return TURF, (v, v * 1.04, v * 0.9)
    field(b, -230, 230, -220, 230, 34, 34, hill, paint)
    # Round doors and windows set into the hill's flanks.
    doors = [(0, 13, 1.25, (0.18, 0.42, 0.2))]                    # Bag End: the round green door
    for th in (-1.25, -0.95, -0.65, -0.35, 0.35, 0.65, 0.95, 1.25, 1.9, -1.9, 2.4, -2.4):
        doors.append((th, None, 0.75, rng.choice([(0.6, 0.18, 0.12), (0.85, 0.7, 0.2), (0.2, 0.32, 0.6), (0.2, 0.45, 0.25)])))
    for th, rr, sc, col in doors:
        if rr is None:
            x, z = P(th, 66, 0, -20)
        else:
            x, z = 0, rr
            th = 0.0
        y = hill(*P(th, math.hypot(x, z + 20) + 4, 0, -20)) - 0.5
        f = Frame(x, y, z, th)
        rad = 2.6 * sc * 2.2
        ring = [f(rad * math.cos(a), rad + rad * math.sin(a), 0.5) for a in [math.tau * k / 14 for k in range(14)]]
        b.face(ring, PAINT, col, away=f(0, rad, -3))
        frame = [f(rad * 1.3 * math.cos(a), rad + rad * 1.3 * math.sin(a), 0.2) for a in [math.tau * k / 14 for k in range(14)]]
        b.face(frame, TIMBER, (0.75, 0.6, 0.45), away=f(0, rad, -3))
        for s in (-1, 1):
            wx = s * rad * 2.4
            win = [f(wx + rad * 0.55 * math.cos(a), rad * 1.2 + rad * 0.55 * math.sin(a), 0.5)
                   for a in [math.tau * k / 10 for k in range(10)]]
            b.face(win, PAINT, (0.95, 0.85, 0.5), away=f(0, rad, -3))
        # Garden patch and a hedge in front of each door.
        g = Frame(x, hill(x, z + 11) + LIFT + 0.3, z + 11, th)
        b.face([g(-10, 0, -5), g(10, 0, -5), g(10, 0, 5), g(-10, 0, 5)], PAINT, rng.choice([(0.55, 0.62, 0.3), (0.75, 0.55, 0.6),
                                                                                         (0.85, 0.8, 0.45)]), d=(0, 1, 0))
        obox(b, g, -12, 12, -1, 2.6, 6, 8, TURF, (0.55, 0.72, 0.45))
    # Bag End's garden terrace hedge and path.
    ty = bell(34) - 0.6 + LIFT
    obox(b, Frame(0, ty, 31, 0), -31, 31, -2, 2.4, 0, 1.6, TURF, (0.5, 0.68, 0.42))
    for k in range(12):
        z = 34 + k * 6
        obox(b, Frame(0, hill(0, z) + LIFT - 0.3, z, 0), -2.4, 2.4, -1, 0.5, -3, 3, PAINT, (0.72, 0.62, 0.46))
    # Hobbit houses on the lower ground, thatched, with round windows.
    for x, z, yaw in ((-120, 90, 0.4), (-60, 140, 0.1), (60, 150, -0.2), (120, 100, -0.5), (150, 30, -1.2),
                      (-150, 20, 1.1), (-30, 175, 0.0), (95, 185, -0.3), (175, 120, -0.8), (-180, 120, 0.7),
                      (185, -40, -1.4), (-190, -60, 1.5)):
        f = Frame(x, hill(x, z), z, yaw)
        gable(b, f, 11, 15, 3.4, 52, PAINT, THATCH, (0.9, 0.84, 0.72), (1.05, 0.98, 0.84))
        b.face([f(1.8 * math.cos(a), 1.8 + 1.4 * math.sin(a), 6.6) for a in [math.tau * k / 10 for k in range(10)]],
               PAINT, (0.2, 0.45, 0.25), away=f(0, 2, 0))
    # The mill by the Pool, with its wheel.
    b.face([(x, 0.4, z) for x, z in circle(-115, 170, 36, 16)], PAINT, (0.36, 0.58, 0.7), d=(0, 1, 0))
    mf = Frame(-62, hill(-62, 150), 150, -0.5)
    gable(b, mf, 12, 16, 7, 45, TIMBER, THATCH, (0.8, 0.68, 0.55), (0.92, 0.86, 0.72))
    wheel = Frame(*mf(-7.5, 0, 0), -0.5 + math.pi / 2)
    b.face([wheel(4.5 * math.cos(a), 4 + 4.5 * math.sin(a), 0) for a in [math.tau * k / 12 for k in range(12)]],
           TIMBER, (0.55, 0.42, 0.3), away=mf(0, 4, 0))
    # The Party Field's great tree.
    tree(b, 150, hill(150, -120), -120, 26, 13, (0.32, 0.5, 0.24))
    for _ in range(26):
        x, z = rng.uniform(-220, 220), rng.uniform(-210, 220)
        if math.hypot(x, z + 20) < 130:
            continue
        tree(b, x, hill(x, z), z, rng.uniform(9, 15), rng.uniform(4, 6), rng.choice(GREENS))
    for k in range(10):                                         # hedgerows
        a = rng.uniform(0, math.tau)
        x, z = P(a, rng.uniform(150, 210))
        obox(b, Frame(x, hill(x, z), z, a), -18, 18, -1, 2.6, -1.4, 1.4, TURF, (0.5, 0.66, 0.4))
    return b, (460, 450), 40


def bree():
    """FR I-9: about a hundred stone houses of the Big Folk on the hill's western side, a
    deep dike with a thick hedge running in more than half a circle from the hill and back,
    gates where the Road crosses, and the big inn of the Prancing Pony."""
    b = B(708)
    rng = b.rng

    def raw(x, z):
        y = 55 * smooth(60, -240, z) + 6 * fbm(x, z, 60, 4, 4.0)
        r = math.hypot(x, z - 10)
        y -= 6 * math.exp(-((r - 232) / 6) ** 2) * (z > -80)        # the dike
        if abs(z - 120) < 8:
            y = min(y, 1.0)                                          # the Road
        return y - 1
    hill = faded(raw, -270, 270, -300, 270, 60)

    def paint(x, z, y, nrm):
        if abs(z - 120) < 8:
            return TURF, (0.72, 0.6, 0.45)
        if nrm.y < 0.7:
            return TURF, (0.7, 0.68, 0.55)
        v = 0.9 + 0.12 * fbm(x, z, 40)
        return TURF, (v, v * 1.03, v * 0.9)
    field(b, -270, 270, -300, 270, 32, 32, hill, paint)
    # The hedge on the inner side of the dike, more than half a circle from the hill and back.
    ring_wall(b, 0, 10, 222, -1.95, 1.95, -2, 6, 5, TURF, (0.45, 0.6, 0.34), seg=14, gaps=[(-1.25, 8), (1.25, 8)])
    for th in (-1.25, 1.25):                                          # gates where the Road passes the hedge
        gx, gz = P(th, 222, 0, 10)
        for s in (-1, 1):
            obox(b, Frame(gx + s * 6, hill(gx, gz), gz, th), -1.2, 1.2, -2, 8, -1.2, 1.2, STONE, (0.75, 0.66, 0.55))
        obox(b, Frame(gx, hill(gx, gz) + 6, gz, th), -7, 7, 0, 1.2, -0.8, 0.8, STONE, (0.75, 0.66, 0.55))
    # Houses on the hillside, windows looking west.
    n = 0
    for _ in range(600):
        if n >= 100:
            break
        x, z = rng.uniform(-190, 190), rng.uniform(-200, 100)
        if math.hypot(x, z - 10) > 205 or (abs(x - 20) < 30 and abs(z - 95) < 25):
            continue
        y = hill(x, z)
        f = Frame(x, y, z, rng.uniform(-0.25, 0.25))
        w, d = rng.uniform(8, 12), rng.uniform(7, 10)
        roof, rc = (SLATE, (0.72, 0.74, 0.8)) if rng.random() < 0.5 else (THATCH, (0.95, 0.88, 0.72))
        gable(b, f, w, d, rng.uniform(4.5, 6.5), rng.uniform(42, 52), STONE, roof, mul((0.95, 0.92, 0.88), rng.uniform(0.85, 1.05)),
              rc)
        n += 1
    # The Prancing Pony: a big three-storey inn with wings, by the Road.
    f = Frame(20, hill(20, 95), 95, 0)
    gable(b, f, 16, 34, 11, 42, STONE, SLATE, (0.92, 0.88, 0.82), (0.7, 0.72, 0.78))
    for s in (-1, 1):
        wf = Frame(*f(s * 16, 0, -10), math.pi / 2)
        gable(b, wf, 10, 18, 8, 45, STONE, SLATE, (0.9, 0.86, 0.8), (0.7, 0.72, 0.78))
    obox(b, Frame(20, hill(20, 95) + 13, 108, 0), -2, 2, 0, 2.5, -0.3, 0.3, SLATE, (1.3, 1.25, 1.1))     # the sign
    for _ in range(30):
        x, z = rng.uniform(-260, 260), rng.uniform(-290, -150)
        tree(b, x, hill(x, z), z, rng.uniform(10, 16), rng.uniform(4, 6.5), mul(rng.choice(GREENS), 1.6), mat=TURF,
             trunk_mat=STONE, trunk_col=(0.5, 0.4, 0.3))
    return b, (540, 570), 70


def lake_town():
    """Hobbit ch. 10: a town on great piles in the lake, joined to the shore by a long wooden
    bridge; a market-pool in the middle; the Master's great house."""
    b = B(709)
    rng = b.rng
    deck_y = 2.2
    W2, D2 = 140, 105

    def inside(x, z):
        return (x / W2) ** 2 + (z / D2) ** 2 < 1 and not (abs(x) < 34 and abs(z) < 24)
    for j in range(16):
        for i in range(20):
            x0, x1 = -W2 + 2 * W2 * i / 20, -W2 + 2 * W2 * (i + 1) / 20
            z0, z1 = -D2 + 2 * D2 * j / 16, -D2 + 2 * D2 * (j + 1) / 16
            if not inside((x0 + x1) / 2, (z0 + z1) / 2):
                continue
            b.face([(x0, deck_y, z0), (x1, deck_y, z0), (x1, deck_y, z1), (x0, deck_y, z1)], TIMBER,
                   mul((0.85, 0.75, 0.62), 0.9 + 0.15 * rng.random()), d=(0, 1, 0))
    for k in range(64):                                               # piles round the edge
        a = math.tau * k / 64
        x, z = W2 * 0.985 * math.sin(a), D2 * 0.985 * math.cos(a)
        cyl(b, x, z, 1.3, -10, deck_y + 1.2, 5, TIMBER, (0.45, 0.36, 0.28))
    for x in (-34, 34):                                               # piles round the market-pool
        for z in (-24, -8, 8, 24):
            cyl(b, x, z, 1.1, -10, deck_y + 0.8, 5, TIMBER, (0.45, 0.36, 0.28))
    # Houses packed on the deck; the Master's great house by the pool.
    placed = []
    for _ in range(400):
        if len(placed) >= 72:
            break
        x, z = rng.uniform(-W2 + 12, W2 - 12), rng.uniform(-D2 + 12, D2 - 12)
        if not inside(x, z) or (x / (W2 - 14)) ** 2 + (z / (D2 - 14)) ** 2 > 1:
            continue
        if abs(x) < 46 and abs(z) < 36:
            continue
        if any(abs(x - px) < 13 and abs(z - pz) < 13 for px, pz in placed):
            continue
        placed.append((x, z))
        yaw = round(rng.uniform(-1, 1)) * math.pi / 2 + rng.uniform(-0.06, 0.06)
        f = Frame(x, deck_y, z, yaw)
        roof, rc = (THATCH, (0.92, 0.84, 0.66)) if rng.random() < 0.6 else (TIMBER, (0.6, 0.46, 0.34))
        gable(b, f, rng.uniform(7, 10), rng.uniform(9, 13), rng.uniform(4, 7), rng.uniform(42, 52), TIMBER, roof,
              mul((0.82, 0.68, 0.52), rng.uniform(0.85, 1.05)), rc, base=-1)
    mf = Frame(0, deck_y, -40, 0)
    gable(b, mf, 24, 18, 10, 40, TIMBER, SLATE, (0.85, 0.72, 0.58), (0.68, 0.7, 0.76), base=-1)
    obox(b, Frame(0, deck_y, -40, 0), -3, 3, 10, 18, -3, 3, TIMBER, (0.8, 0.68, 0.55))
    # The long bridge to the shore.
    for k in range(40):
        z = -D2 - 4 - k * 8
        obox(b, Frame(0, deck_y, z, 0), -3.5, 3.5, -0.6, 0, -4, 4, TIMBER, (0.75, 0.62, 0.48))
        if k % 2 == 0:
            for s in (-1, 1):
                cyl(b, s * 3.2, z, 0.9, -10, deck_y, 4, TIMBER, (0.45, 0.36, 0.28))
    for x, z, yaw in ((-60, 130, 0.3), (40, 140, -0.4), (110, 115, 0.9)):                       # boats
        ship(b, x, -0.5, z, yaw, 14, hull_col=(0.55, 0.42, 0.3), sail_col=(0.85, 0.78, 0.62), mat=PAINT)
    return b, (290, 540), 25


def dol_amroth():
    """RotK V-1, V-9: the castle of the Prince on its promontory over the Bay of Belfalas,
    with a haven and ships below."""
    b = B(710)
    rng = b.rng

    def ground(x, z):
        width = 130 - 0.2 * max(0.0, z) + 18 * fbm(x, z, 80, 3, 4.0)
        land = smooth(width + 12, width - 26, abs(x)) * smooth(330 + 20 * fbm(x, z, 60), 250, z)
        y = 64 * land + 10 * fbm(x, z, 40, 4, 5.0) * land
        y *= smooth(-260, -170, z)
        return y - 10 * (1 - land) - 2

    def paint(x, z, y, nrm):
        if nrm.y < 0.7:
            return ROCK, mul((0.9, 0.88, 0.85), 0.7 + 0.3 * nrm.y)
        return PAINT, mul((0.5, 0.62, 0.36), 0.88 + 0.14 * fbm(x, z, 40))
    field(b, -260, 260, -260, 360, 30, 34, ground, paint, keep=lambda x, z: ground(x, z) > -9.5)
    w = (0.94, 0.94, 0.92)
    cz = 160
    wall = [(-58, cz - 70), (58, cz - 70), (78, cz + 10), (40, cz + 90), (-40, cz + 90), (-78, cz + 10)]
    path_wall(b, wall, lambda x, z: ground(x, z), 14, 5, WHITE, w, closed=True, merlon=7)
    for x, z in wall:
        tower(b, x, z, 9, ground(x, z), 26, WHITE, SLATE, w, (0.6, 0.66, 0.76), n=10, roof_h=18)
    kf = Frame(0, ground(0, cz), cz, 0)
    obox(b, kf, -18, 18, -6, 42, -16, 16, WHITE, w, top=False)
    hip(b, kf, 36, 32, 42, 38, SLATE, (0.6, 0.66, 0.76))
    tower(b, 0, cz + 60, 7, ground(0, cz + 60), 50, WHITE, SLATE, w, (0.6, 0.66, 0.76), n=12, roof_h=20)
    for _ in range(14):
        x, z = rng.uniform(-45, 45), rng.uniform(cz - 55, cz + 75)
        if abs(x) < 26 and abs(z - cz) < 24:
            continue
        gable(b, Frame(x, ground(x, z), z, rng.choice([0, math.pi / 2])), 10, 14, 9, 40, WHITE, SLATE, w,
              (0.62, 0.68, 0.78))
    # The haven on the western side: quay, mole and ships.
    obox(b, Frame(-150, -10, 40, 0), -10, 10, 0, 12, -90, 90, WHITE, mul(w, 0.92))
    obox(b, Frame(-200, -10, 130, 0.5), -8, 8, 0, 12, -60, 60, WHITE, mul(w, 0.92))
    for z in (-20, 30, 80):
        ship(b, -176, 0, z, math.pi / 2, 36, swan=True)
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

    def ground(x, z):
        return (6 + 3 * fbm(x, z, 70)) * smooth(80, 30, z) - 8 * smooth(40, 90, z) - 1

    def paint(x, z, y, nrm):
        return PAINT, mul((0.52, 0.62, 0.36), 0.88 + 0.12 * fbm(x, z, 40))
    field(b, -280, 280, -280, 60, 28, 18, ground, paint)
    w = (0.92, 0.91, 0.88)
    poly = [P(math.tau * k / 8 + math.pi / 8, 210, 0, -90) for k in range(8)]
    path_wall(b, poly, lambda x, z: ground(x, z), 14, 6, WHITE, w, closed=True, merlon=8)
    for x, z in poly:
        tower(b, x, z, 9, ground(x, z), 24, WHITE, SLATE, w, (0.6, 0.65, 0.74), n=10, roof_h=14)
    tower(b, 0, -110, 12, ground(0, -110), 46, WHITE, SLATE, w, (0.6, 0.65, 0.74), n=12, roof_h=22)
    for _ in range(300):
        x, z = rng.uniform(-180, 180), rng.uniform(-280, 90)
        if math.hypot(x, z + 90) > 180 or math.hypot(x, z + 110) < 26:
            continue
        gable(b, Frame(x, ground(x, z), z, rng.choice([0, math.pi / 2]) + rng.uniform(-0.1, 0.1)),
              rng.uniform(9, 13), rng.uniform(10, 15), rng.uniform(7, 12), 38, WHITE, SLATE,
              mul(w, rng.uniform(0.88, 1.0)), (0.62, 0.66, 0.76))
    obox(b, Frame(0, -10, 72, 0), -250, 250, 0, 12, -10, 10, TIMBER, (0.7, 0.6, 0.5))           # the quay
    for x in (-160, -40, 80, 190):
        obox(b, Frame(x, -10, 110, 0), -6, 6, 0, 11.5, -30, 30, TIMBER, (0.7, 0.6, 0.5))
        ship(b, x + 18, 0, 118, 0.0, 34, dark=rng.random() < 0.5)
    return b, (560, 400), 70


def elvenking_halls():
    """Hobbit ch. 8-9: a great cave in a hill at the forest's eastern edge; a river ran out of
    the forest at its foot and a bridge crossed it to the gates."""
    b = B(712)
    rng = b.rng

    def raw(x, z):
        r = math.hypot(x, z + 60)
        y = 78 * (1 - smooth(20, 210, r)) ** 1.1
        river = 9 * math.exp(-((z - 70) / 14) ** 2)
        face = 46 * smooth(16, 4, z) * smooth(60, 28, abs(x))        # a steep rock face for the gate
        return max(y, face) - river - 1 + 4 * fbm(x, z, 40)
    ground = faded(raw, -240, 240, -260, 170, 50)

    def paint(x, z, y, nrm):
        if abs(z - 70) < 12 and y < 0:
            return PAINT, (0.32, 0.5, 0.58)
        if nrm.y < 0.62:
            return ROCK, mul((0.85, 0.84, 0.82), 0.7 + 0.3 * nrm.y)
        return TURF, mul((0.7, 0.8, 0.65), 0.9 + 0.12 * fbm(x, z, 30))
    field(b, -240, 240, -260, 170, 30, 28, ground, paint)
    # The gate: a dark arch in a rock face in the hill's southern flank.
    gy = ground(0, 30)
    obox(b, Frame(0, gy - 4, 12, 0), -26, 26, 0, 40, -14, 6, ROCK, (0.8, 0.78, 0.74))
    for s_ in (-1, 1):
        obox(b, Frame(s_ * 17, gy - 2, 18, 0), -4, 4, 0, 30, -2, 2, ROCK, (0.9, 0.88, 0.84))
    arch_top = [(11 * math.cos(math.pi - math.pi * k / 12), 18 + 11 * math.sin(math.pi - math.pi * k / 12)) for k in range(13)]
    b.face([(-11, gy, 18.2)] + [(x, gy + y, 18.2) for x, y in arch_top] + [(11, gy, 18.2)], PAINT, (0.05, 0.04, 0.04),
           d=(0, 0, 1))
    # The bridge over the river to the gates.
    for k in range(9):
        z = 34 + k * 8
        obox(b, Frame(0, gy - 2, z, 0), -4, 4, -1, 1.2, -4, 4, ROCK, (0.78, 0.76, 0.72))
    for _ in range(140):
        x, z = rng.uniform(-235, 235), rng.uniform(-255, 160)
        if abs(x) < 34 and -10 < z < 110:
            continue
        if abs(z - 70) < 14:
            continue
        y = ground(x, z)
        tree(b, x, y, z, rng.uniform(16, 24), rng.uniform(6, 9), rng.choice(GREENS[:4] + CONIFER),
             kind=rng.choice(["round", "round", "cone"]))
    return b, (480, 430), 100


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
    ring_wall(b, 0, 0, 120, -math.pi, math.pi, -1, 5, 5, TURF, (0.42, 0.55, 0.3), seg=12, gaps=[(0.0, 6)])
    for k in range(26):
        th = math.tau * k / 26
        x, z = P(th, 134)
        tree(b, x, ground(x, z), z, rng.uniform(18, 24), rng.uniform(7, 9), rng.choice(GREENS[:3]))
    f = Frame(-20, 0, 0, 0)
    gable(b, f, 14, 46, 5, 45, TIMBER, THATCH, (0.75, 0.6, 0.45), (0.92, 0.85, 0.7))
    gable(b, Frame(-20, 0, 26, 0), 10, 6, 4, 45, TIMBER, THATCH, (0.75, 0.6, 0.45), (0.92, 0.85, 0.7))
    for x, z, yaw, wd, dp in ((30, 40, 0.3, 10, 18), (50, -60, -0.2, 9, 14), (-70, -50, 1.4, 8, 16), (-60, 50, 1.6, 8, 12)):
        gable(b, Frame(x, 0, z, yaw), wd, dp, 4, 48, TIMBER, THATCH, (0.72, 0.58, 0.44), (0.9, 0.82, 0.66))
    for k in range(24):                                                # straw bee-hives
        x, z = 60 + (k % 6) * 6, -10 + (k // 6) * 6
        ico(b, (x, 0.9, z), 1.5, THATCH, (0.95, 0.85, 0.62), squash=(1, 1.1, 1), jitter=0.04)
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
    _town(b, rng, 132, 46, WHITE, SLATE, w, rc, avoid=((0, 0, 28), (0, 140, 14)))
    return b, (380, 380), 50


def village_gondor():
    b = B(802)
    rng = b.rng
    _ground_disc(b, 130, (0.9, 0.98, 0.8), mat=PAINT)
    _fields(b, 70, 120, 10, PAINT, rng, [(0.78, 0.74, 0.42), (0.58, 0.66, 0.34), (0.72, 0.6, 0.42)])
    w, rc = (0.93, 0.92, 0.88), (0.62, 0.66, 0.76)
    _town(b, rng, 66, 26, WHITE, SLATE, w, rc, size=(8, 11), h=(4, 7))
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
    b = B(807)
    rng = b.rng
    _ground_disc(b, 130, (0.94, 1.0, 0.85))
    _fields(b, 70, 125, 9, TURF, rng, [(1.2, 1.1, 0.62), (0.95, 1.05, 0.7), (1.05, 0.85, 0.65)])
    placed = _town(b, rng, 66, 13, STONE, SLATE, (0.86, 0.82, 0.76), (0.7, 0.72, 0.78), size=(7, 10), h=(4, 6))
    _town(b, rng, 66, 12, STONE, THATCH, (0.78, 0.7, 0.6), (0.95, 0.88, 0.72), size=(7, 10), h=(3.5, 5),
          avoid=[(0, 0, 0)] + [(x, z, 13) for x, z in placed])
    return b, (260, 260), 18


def village_hobbit():
    b = B(808)
    rng = b.rng

    def hill(x, z):
        return 34 * math.exp(-(math.hypot(x + 20, z + 30) / 58) ** 2) + fbm(x, z, 30) - 0.5
    field(b, -140, 140, -140, 140, 20, 20, hill, lambda x, z, y, n: (TURF, mul((0.98, 1.04, 0.9), 0.92 + 0.12 * fbm(x, z, 25))))
    for th in (-1.2, -0.8, -0.4, 0.0, 0.4, 0.8, 1.2):
        x, z = P(th, 46, -20, -30)
        f = Frame(x, hill(*P(th, 50, -20, -30)) - 0.5, z, th)
        rad = 5.0
        b.face([f(rad * math.cos(a), rad + rad * math.sin(a), 0.5) for a in [math.tau * k / 12 for k in range(12)]],
               PAINT, rng.choice([(0.2, 0.45, 0.25), (0.65, 0.2, 0.14), (0.85, 0.7, 0.2), (0.22, 0.32, 0.6)]),
               away=f(0, rad, -3))
        g = Frame(x, hill(x, z + 8) + 0.3, z + 8, th)
        b.face([g(-6, 0, -3), g(6, 0, -3), g(6, 0, 3), g(-6, 0, 3)], PAINT, (0.72, 0.6, 0.5), d=(0, 1, 0))
    for x, z, yaw in ((60, 60, -0.4), (20, 95, 0.1), (-60, 80, 0.5), (90, -10, -1.1), (100, 90, -0.7),
                      (-100, 40, 0.9), (-20, 120, 0.0)):
        gable(b, Frame(x, hill(x, z), z, yaw), 10, 13, 3.2, 52, PAINT, THATCH, (0.9, 0.84, 0.72), (1.05, 0.98, 0.84))
    for _ in range(14):
        x, z = rng.uniform(-130, 130), rng.uniform(-130, 130)
        if math.hypot(x + 20, z + 30) < 70:
            continue
        tree(b, x, hill(x, z), z, rng.uniform(8, 13), rng.uniform(3.5, 5), rng.choice(GREENS))
    for k in range(6):
        a = rng.uniform(0, math.tau)
        x, z = P(a, rng.uniform(100, 130))
        obox(b, Frame(x, hill(x, z), z, a), -14, 14, -1, 2.2, -1.2, 1.2, TURF, (0.5, 0.66, 0.4))
    return b, (280, 280), 25


def _elven_halls(b, rng, spots, w=(0.97, 0.96, 0.92), rc=(0.62, 0.68, 0.74), ground=lambda x, z: 0.0):
    for x, z, yaw, wd, dp, h in spots:
        f = Frame(x, ground(x, z), z, yaw)
        obox(b, f, -wd / 2, wd / 2, -6, h, -dp / 2, dp / 2, WHITE, w, top=False)
        hip(b, f, wd, dp, h, 24, SLATE, rc, over=2.0)


def haven_elven():
    b = B(809)
    rng = b.rng

    def g0(x, z):
        return (4 + 2 * fbm(x, z, 40)) if z < 0 else -10
    g = faded(g0, -170, 170, -200, 1000, 40)
    field(b, -170, 170, -200, 4, 17, 10, g, lambda x, z, y, n: (PAINT, mul((0.5, 0.64, 0.36), 0.9 + 0.1 * fbm(x, z, 30))))
    w = (0.97, 0.97, 0.95)
    obox(b, Frame(0, -10, 2, 0), -160, 160, 0, 13, -7, 7, WHITE, w)
    for x in (-80, 60):
        obox(b, Frame(x, -10, 50, 0), -7, 7, 0, 12.5, -45, 45, WHITE, w)
    ship(b, -56, 0, 60, 0.0, 40, swan=True)
    tower(b, 60, 95, 5, 2.5, 26, WHITE, SLATE, w, (0.62, 0.68, 0.74), n=12, roof_h=12)
    _elven_halls(b, rng, [(-100, -50, 0, 30, 22, 12), (-30, -60, 0.1, 34, 26, 14), (45, -55, -0.1, 28, 22, 12),
                          (110, -60, 0.15, 26, 20, 11), (0, -130, 0.0, 40, 26, 15)], ground=g)
    for _ in range(22):
        x, z = rng.uniform(-160, 160), rng.uniform(-195, -110)
        tree(b, x, g(x, z), z, rng.uniform(10, 16), rng.uniform(3.5, 5.5), rng.choice(GREENS), kind=rng.choice(["round", "tall"]))
    return b, (340, 340), 40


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
    field(b, -190, 190, -200, 4, 19, 10, g, lambda x, z, y, n: (PAINT, mul((0.55, 0.64, 0.38), 0.9 + 0.1 * fbm(x, z, 30))))
    w, rc = (0.92, 0.91, 0.88), (0.62, 0.66, 0.76)
    obox(b, Frame(0, -10, 2, 0), -180, 180, 0, 14, -8, 8, WHITE, w)
    for x in (-110, 0, 110):
        obox(b, Frame(x, -10, 55, 0), -7, 7, 0, 13, -50, 50, WHITE, w)
        ship(b, x + 20, 0, 70, 0.0, 32, dark=rng.random() < 0.3)
    tower(b, 0, 110, 7, 3, 32, WHITE, SLATE, w, rc, n=12, roof_h=14)
    placed = []
    for _ in range(300):
        if len(placed) >= 40:
            break
        x, z = rng.uniform(-170, 170), rng.uniform(-170, -20)
        if any(abs(x - px) < 17 and abs(z - pz) < 19 for px, pz in placed):
            continue
        placed.append((x, z))
        gable(b, Frame(x, g(x, z), z, rng.choice([0, math.pi / 2])), rng.uniform(9, 13), rng.uniform(12, 18),
              rng.uniform(6, 10), 38, WHITE, SLATE, mul(w, rng.uniform(0.9, 1.0)), rc)
    return b, (380, 380), 40


# ============================================================ catalogue
CATALOG = [
    # id, fn, culture, kind, hero_for, notes
    ("minas-tirith", minas_tirith, "gondor", "city", "place/minas-tirith",
     "RotK V-1: seven circles on the knee of Mindolluin, each with a wall and a gate set to and fro; the rock pier "
     "dividing all circles but the first; the Citadel with the Court of the Fountain, the withered White Tree and the "
     "white Tower of Ecthelion (fifty fathoms). Outer wall in darker stone. Original layout."),
    ("edoras", edoras, "rohan", "city", "place/edoras",
     "TT III-6: green hill, dike, high wall and thorny fence, houses, and on a green terrace the hall Meduseld, its roof "
     "seemingly thatched with gold; golden door-posts, porch and stone stair. Original design."),
    ("helms-deep", helms_deep, "rohan", "fortress", "place/helms-deep",
     "TT III-7: the Hornburg on a spur at the mouth of the gorge with a lofty tower, the Deeping Wall across the coomb "
     "with the Deeping-stream culvert, Helm's Dike further out. Original design."),
    ("rivendell", rivendell, "elf", "town", "place/rivendell",
     "FR II-1: Elrond's house above the river in a deep valley: halls with many windows, terraces, balconies, slender "
     "towers, falls and trees. Original design."),
    ("caras-galadhon", caras_galadhon, "elf", "city", "place/caras-galadhon",
     "FR II-7: a hill of mallorn-trees (grey trunks, golden leaves) within a green wall and fosse; white flets; the "
     "greatest tree with its hall and a white stair. Original design."),
    ("grey-havens", grey_havens, "elf", "haven", "place/grey-havens",
     "RotK VI-9: white quays, halls and a tower at the Havens; white ships with swan prows waiting. Original design."),
    ("hobbiton", hobbiton, "hobbit", "village", "place/hobbiton",
     "FR I-1: the Hill with Bag End (round green door, garden terrace), hobbit-holes with round doors and windows, "
     "gardens and hedges, the mill by the Pool, the Party Field's great tree. Original design."),
    ("bree", bree, "northmen", "town", "place/bree",
     "FR I-9: about a hundred stone houses on the hill's western side, a deep dike with a thick hedge round more than "
     "half a circle, gates on the Road, the three-storey Prancing Pony. Original design."),
    ("lake-town", lake_town, "northmen", "town", "place/lake-town",
     "Hobbit ch. 10: a town on piles in the lake, a long wooden bridge to the shore, the market-pool in the middle and "
     "the Master's great house; boats. Original design."),
    ("dol-amroth", dol_amroth, "gondor", "fortress", "place/dol-amroth",
     "RotK V-1, V-9: the Prince's castle on a promontory over the sea, white walls and towers, a haven with swan-prowed "
     "ships below. Original design."),
    ("pelargir", pelargir, "gondor", "haven", "place/pelargir",
     "RotK V-9: the walled haven of Gondor on the Anduin with quays and ships. Original design."),
    ("elvenking-halls", elvenking_halls, "elf", "hall", "place/elvenking-halls",
     "Hobbit ch. 8-9: a great cave-gate in a wooded hill, a river at its foot and a bridge to the gates. Original design."),
    ("beorns-hall", beorns_hall, "beorning", "hall", "place/beorns-hall",
     "Hobbit ch. 7: a long low wooden house with thatched barns and sheds, many straw bee-hives, gardens, a thorn "
     "hedge and a ring of oaks. Original design."),
    ("town-gondor", town_gondor, "gondor", "town", None, "Walled white town with round towers, keep and slate roofs."),
    ("village-gondor", village_gondor, "gondor", "village", None, "White houses, a watch-tower and fields."),
    ("fort-gondor", fort_gondor, "gondor", "fortress", None, "Square fort with corner towers, gatehouse and keep."),
    ("town-rohan", town_rohan, "rohan", "town", None, "Palisaded hill town of timber halls with thatch and a chief's hall."),
    ("village-rohan", village_rohan, "rohan", "village", None, "Timber and thatch steading with a fence and fields."),
    ("town-northmen", town_northmen, "northmen", "town", None, "Dale-like walled town of stone and timber with towers."),
    ("village-northmen", village_northmen, "northmen", "village", None, "Stone and timber village with fields."),
    ("village-hobbit", village_hobbit, "hobbit", "village", None, "Hill with round doors, thatched cottages, gardens, hedges."),
    ("haven-elven", haven_elven, "elf", "haven", None, "White quays, elven halls, a tower and a swan-prowed ship."),
    ("town-elven", town_elven, "elf", "town", None, "White halls and slender towers among tall trees."),
    ("haven-gondor", haven_gondor, "gondor", "haven", None, "Harbour of Gondor: quays, ships, tower and houses."),
]


# ============================================================ preview
def render_one(path, out_png, res=(640, 400)):
    arch._clear()
    arch._import(path, (0, 0, 0))
    objs = [o for o in bpy.data.objects if o.type == "MESH"]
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
    az, el = math.radians(-38), math.radians(38)
    dist = rad * 2.25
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
    sd.energy = 4.2
    sd.angle = math.radians(3)
    sun = bpy.data.objects.new("sun", sd)
    sun.rotation_euler = (math.radians(48), math.radians(10), math.radians(-30))
    scene.collection.objects.link(sun)
    world = bpy.data.worlds.new("sky")
    scene.world = world
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (0.45, 0.6, 0.8, 1)
    bg.inputs["Strength"].default_value = 0.9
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
