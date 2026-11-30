"""Ardacarta architecture kit: Dale houses, hall, towers, town wall, bridge, rubble and
the Front Gate of Erebor, each as an intact / ruined pair. Original designs.

Run headless:
  "C:\\Program Files\\Blender Foundation\\Blender 5.3\\blender.exe" -b --factory-startup \\
      -P tools/blender/make_architecture.py -- --out client/src/assets/models/arch --preview <png>

Everything is procedural and deterministic (fixed seeds, no downloaded assets):
textures are generated with numpy, meshes are built vertex by vertex.

Conventions (glTF side): 1 unit = 1 m, +Y up, origin at the ground centre of the
footprint, every building has a plinth reaching 4 m below y=0 so it sits on sloped
terrain. Geometry is authored in a "game frame" (X right, Y up, Z toward the
viewer) and converted to Blender's Z-up on output; the glTF exporter converts back.

Materials (max 3 per model): stone (ashlar, with normal map), roof (slate, with
normal map), timber; the Front Gate uses large dressed stone + natural rock.
Vertex colours (COLOR_0) carry baked ambient occlusion and dragon-fire scorch.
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

COL = "Col"
STONE, ROOF, TIMBER, GSTONE, ROCK = range(5)


# ============================================================ textures (numpy)
def tile_noise(size, cells, rng, octaves=4, persistence=0.5, aspect=(1, 1)):
    """Tileable value noise in [0, 1] (periodic lattice, smoothstep interpolation)."""
    out = np.zeros((size, size), np.float32)
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        cx, cy = int(cells * aspect[0] * 2 ** o), int(cells * aspect[1] * 2 ** o)
        cx, cy = max(cx, 1), max(cy, 1)
        lat = rng.random((cy, cx)).astype(np.float32)
        xs = np.arange(size) * cx / size
        ys = np.arange(size) * cy / size
        x0, y0 = xs.astype(int), ys.astype(int)
        fx, fy = xs - x0, ys - y0
        sx, sy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
        x1, y1 = (x0 + 1) % cx, (y0 + 1) % cy
        a, b = lat[np.ix_(y0, x0)], lat[np.ix_(y0, x1)]
        c, d = lat[np.ix_(y1, x0)], lat[np.ix_(y1, x1)]
        top = a + (b - a) * sx[None, :]
        bot = c + (d - c) * sx[None, :]
        out += amp * (top + (bot - top) * sy[:, None])
        tot += amp
        amp *= persistence
    return out / tot


def normal_from_height(h, strength):
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 0.5 * strength
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 0.5 * strength   # row index = v (up)
    n = np.stack([-dx, -dy, np.ones_like(h)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return n * 0.5 + 0.5


def ashlar(size, rows, seed, base, mortar_px, len_range=(1.4, 2.8)):
    """Coursed ashlar: offset joints, per-block tone, bevelled edges, weathering."""
    rng = np.random.default_rng(seed)
    H = W = size
    rh = H // rows
    h = np.zeros((H, W), np.float32)
    tone = np.ones((H, W), np.float32)
    hue = np.zeros((H, W), np.float32)
    joint = np.zeros((H, W), bool)
    for r in range(rows):
        bounds = [0]
        while bounds[-1] < W:
            bounds.append(bounds[-1] + int(rh * rng.uniform(*len_range)))
        bounds = np.round(np.array(bounds, float) * W / bounds[-1]).astype(int)
        shift = int(rng.integers(0, W))
        xs = (np.arange(W) + shift) % W
        idx = np.searchsorted(bounds, xs, side="right") - 1
        idx = np.clip(idx, 0, len(bounds) - 2)
        dx = np.minimum(xs - bounds[idx], bounds[idx + 1] - 1 - xs).astype(np.float32)
        ys = np.arange(rh, dtype=np.float32)
        dy = np.minimum(ys, rh - 1 - ys)
        d = np.minimum(dy[:, None], dx[None, :])
        bevel = np.clip((d - mortar_px) / (rh * 0.14), 0, 1) ** 0.55
        sl = slice(r * rh, (r + 1) * rh)
        h[sl] = np.where(d < mortar_px, 0.0, 0.35 + 0.65 * bevel)
        joint[sl] = d < mortar_px
        t = rng.normal(1.0, 0.05, len(bounds))
        u = rng.normal(0.0, 0.008, len(bounds))
        tone[sl] = t[idx][None, :]
        hue[sl] = u[idx][None, :]
    grain = tile_noise(size, 12, rng, 5, 0.55)
    fine = tile_noise(size, 64, rng, 3, 0.5)
    streak = tile_noise(size, 4, rng, 4, 0.5, aspect=(8, 1))
    pits = tile_noise(size, 48, rng, 2, 0.5)
    col = np.empty((H, W, 3), np.float32)
    for k in range(3):
        col[..., k] = base[k] * tone
    col[..., 0] += hue
    col[..., 2] -= hue
    col *= (0.84 + 0.3 * grain)[..., None] * (0.93 + 0.14 * fine)[..., None]
    col *= (1 - 0.22 * np.clip(streak * 2.2 - 1.1, 0, 1))[..., None]          # rain streaks
    edge = (h > 0) & (h < 0.6)
    col[edge] *= 0.88                                                         # dirty arrises
    chip = (pits > 0.78) & (h > 0)
    col[chip] *= 0.8
    col[joint] = np.array(base, np.float32) * 0.78 * (0.9 + 0.2 * fine[joint])[:, None]
    h = h + 0.12 * fine - 0.25 * chip
    return np.clip(col, 0, 1), normal_from_height(h, 3.0)


def slate(size, seed):
    rng = np.random.default_rng(seed)
    H = W = size
    rows = 16
    rh = H // rows
    base = np.array([0.30, 0.31, 0.34], np.float32)
    col = np.zeros((H, W, 3), np.float32)
    h = np.zeros((H, W), np.float32)
    for r in range(rows):
        bounds = [0]
        while bounds[-1] < W:
            bounds.append(bounds[-1] + int(rh * rng.uniform(0.9, 1.5)))
        bounds = np.round(np.array(bounds, float) * W / bounds[-1]).astype(int)
        shift = int(rng.integers(0, W))
        xs = (np.arange(W) + shift) % W
        idx = np.clip(np.searchsorted(bounds, xs, side="right") - 1, 0, len(bounds) - 2)
        dx = np.minimum(xs - bounds[idx], bounds[idx + 1] - 1 - xs)
        ys = np.arange(rh, dtype=np.float32)
        ramp = 1.0 - ys / rh                                   # thick lower edge, thin top
        shade = np.clip((rh - 1 - ys) / (0.22 * rh), 0.5, 1.0)  # shadow under the next course
        t = rng.normal(1.0, 0.09, len(bounds))[idx]
        sl = slice(r * rh, (r + 1) * rh)
        gap = (dx < 2)[None, :]
        h[sl] = np.where(gap, 0.0, 0.3 + 0.7 * ramp[:, None])
        col[sl] = base[None, None, :] * (t[None, :, None]) * shade[:, None, None]
        col[sl] = np.where(gap[..., None], base * 0.35, col[sl])
    grain = tile_noise(size, 24, rng, 4, 0.5)
    lichen = tile_noise(size, 20, rng, 3, 0.5)
    col *= (0.88 + 0.24 * grain)[..., None]
    spot = lichen > 0.74
    col[spot] = col[spot] * 0.5 + np.array([0.42, 0.44, 0.24], np.float32) * 0.5
    return np.clip(col, 0, 1), normal_from_height(h + 0.1 * grain, 2.2)


def timber(size, seed):
    rng = np.random.default_rng(seed)
    H = W = size
    planks = 14
    pw = W // planks
    xs = np.arange(W)
    idx = xs // pw
    tone = rng.normal(1.0, 0.1, planks + 1)[idx]
    grain = tile_noise(size, 3, rng, 5, 0.6, aspect=(16, 1))
    knots = tile_noise(size, 10, rng, 2, 0.5)
    base = np.array([0.36, 0.26, 0.17], np.float32)
    col = base[None, None, :] * tone[None, :, None] * (0.75 + 0.5 * grain)[..., None]
    col[knots > 0.82] *= 0.6
    gap = (xs % pw) < 2
    col[:, gap] *= 0.35
    h = np.where(gap[None, :], 0.0, 0.8) + 0.2 * grain
    return np.clip(col, 0, 1), normal_from_height(h.astype(np.float32), 1.5)


def rock(size, seed):
    """Weathered mountain rock: warped strata, soft joints, low-contrast lichen."""
    rng = np.random.default_rng(seed)
    warp = tile_noise(size, 3, rng, 4, 0.55)
    n1 = tile_noise(size, 5, rng, 6, 0.55)
    n2 = tile_noise(size, 14, rng, 4, 0.5)
    v = np.arange(size, dtype=np.float32)[:, None] / size
    strata = 0.5 + 0.5 * np.sin((v * 9.0 + warp * 1.6) * math.tau)          # 9 layers per repeat
    joints = np.clip((np.abs(tile_noise(size, 4, rng, 3, 0.5, aspect=(3, 1)) * 2 - 1) - 0.9) / 0.1, 0, 1)
    base = np.array([0.44, 0.42, 0.39], np.float32)
    warm = np.array([0.50, 0.45, 0.39], np.float32)
    col = base + (warm - base) * (0.8 * n2 + 0.2 * strata)[..., None]
    col = col * (0.78 + 0.4 * n1)[..., None] * (0.96 + 0.05 * strata)[..., None]
    col *= (1 - 0.3 * joints)[..., None]
    lichen = tile_noise(size, 12, rng, 3, 0.5)
    m = np.clip((lichen - 0.68) / 0.12, 0, 1)[..., None] * 0.35
    col = col * (1 - m) + np.array([0.47, 0.48, 0.33], np.float32) * m
    h = n1 * 0.7 + strata * 0.1 + n2 * 0.25 - joints * 0.35
    return np.clip(col, 0, 1), normal_from_height(h.astype(np.float32), 4.0)


_TMP = None


def make_image(name, rgb, non_color=False):
    """numpy RGB (rows bottom-up) -> packed PNG image. Packing a generated image
    directly loses the pixels, so write a temporary PNG and pack that file."""
    global _TMP
    import tempfile
    if _TMP is None:
        _TMP = tempfile.mkdtemp(prefix="ardacarta_arch_")
    H, W, _ = rgb.shape
    img = bpy.data.images.new(name, W, H, alpha=False)
    px = np.ones((H, W, 4), np.float32)
    px[..., :3] = rgb
    img.pixels.foreach_set(px.ravel())
    img.update()                             # without this, save() writes the blank generated buffer
    # NB: never touch colorspace_settings on the generated image: that regenerates
    # (blanks) its buffer. Set it on the reloaded file image below instead.
    path = os.path.join(_TMP, name + ".png")
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    img2 = bpy.data.images.load(path)
    img2.name = name
    img2.colorspace_settings.name = "Non-Color" if non_color else "sRGB"
    img2.pack()
    bpy.data.images.remove(img)
    return img2


class Mat:
    def __init__(self, bmat, scale):
        self.bmat, self.scale = bmat, scale


def textured_material(name, base_img, normal_img, roughness, normal_strength=1.0):
    mat = bpy.data.materials.new(name)
    try:
        mat.use_nodes = True
    except Exception:
        pass
    mat.use_backface_culling = True          # all faces are oriented outward -> single-sided in glTF
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = 0.0
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = base_img
    attr = nt.nodes.new("ShaderNodeVertexColor")
    attr.layer_name = COL
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
    mix.inputs[0].default_value = 1.0
    nt.links.new(tex.outputs["Color"], mix.inputs[6])
    nt.links.new(attr.outputs["Color"], mix.inputs[7])
    nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    if normal_img is not None:
        ntex = nt.nodes.new("ShaderNodeTexImage")
        ntex.image = normal_img
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = normal_strength
        nt.links.new(ntex.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def build_materials(tex_size):
    s = tex_size
    a_rgb, a_n = ashlar(s, 8, 101, (0.63, 0.59, 0.52), 3 if s <= 512 else 5)
    g_rgb, g_n = ashlar(s, 5, 202, (0.58, 0.56, 0.52), 3 if s <= 512 else 5, (1.6, 3.4))
    sl_rgb, sl_n = slate(s, 303)
    t_rgb, t_n = timber(s, 404)
    r_rgb, r_n = rock(s, 505)
    m = {}
    m[STONE] = Mat(textured_material("dale_stone", make_image("dale_stone", a_rgb),
                                     make_image("dale_stone_n", a_n, True), 0.86), 3.5)
    m[ROOF] = Mat(textured_material("dale_slate", make_image("dale_slate", sl_rgb),
                                    make_image("dale_slate_n", sl_n, True), 0.72), 3.5)
    m[TIMBER] = Mat(textured_material("dale_timber", make_image("dale_timber", t_rgb),
                                      make_image("dale_timber_n", t_n, True), 0.82, 0.6), 3.5)
    m[GSTONE] = Mat(textured_material("dwarf_stone", make_image("dwarf_stone", g_rgb),
                                      make_image("dwarf_stone_n", g_n, True), 0.8), 6.0)
    m[ROCK] = Mat(textured_material("mountain_rock", make_image("mountain_rock", r_rgb),
                                    make_image("mountain_rock_n", r_n, True), 0.92, 1.2), 14.0)
    return m


# ============================================================ mesh builder
def newell(pts):
    nx = ny = nz = 0.0
    for i in range(len(pts)):
        a, b = pts[i], pts[(i + 1) % len(pts)]
        nx += (a[1] - b[1]) * (a[2] + b[2])
        ny += (a[2] - b[2]) * (a[0] + b[0])
        nz += (a[0] - b[0]) * (a[1] + b[1])
    return Vector((nx, ny, nz))


class Builder:
    """Collects faces in the game frame (X right, Y up, Z front). Every face gets
    its own vertices (flat shading, per-face UV projection)."""

    def __init__(self, seed, burn=0.0):
        self.rng = random.Random(seed)
        self.verts, self.faces, self.fmat, self.fuv, self.shade = [], [], [], [], []
        self.burn = burn
        self.burn_centre = None     # optional (point, radius) for radial scorch
        self.dark_fn = None         # optional extra darkening fn(p) -> factor
        self.uv_off = (self.rng.random() * 3, self.rng.random() * 3)

    # -- core
    def face(self, pts, mat, shade=1.0, away=None, to=None, d=None, uv=("box", None)):
        pts = [Vector(p) for p in pts]
        n = newell(pts)
        if n.length < 1e-7:
            return
        cen = sum(pts, Vector()) / len(pts)
        want = None
        if d is not None:
            want = Vector(d)
        elif away is not None:
            want = cen - Vector(away)
        elif to is not None:
            want = Vector(to) - cen
        if want is not None and n.dot(want) < 0:
            pts = pts[::-1]
        base = len(self.verts)
        for k, p in enumerate(pts):
            self.verts.append(p)
            self.shade.append(shade[k] if isinstance(shade, (list, tuple)) else shade)
        self.faces.append(list(range(base, base + len(pts))))
        self.fmat.append(mat)
        self.fuv.append(uv)

    def box(self, x0, x1, y0, y1, z0, z1, mat, shade=1.0, skip=()):
        c = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
        F = {
            "nx": [(x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)],
            "px": [(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)],
            "bottom": [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)],
            "top": [(x0, y1, z0), (x0, y1, z1), (x1, y1, z1), (x1, y1, z0)],
            "nz": [(x0, y0, z0), (x0, y1, z0), (x1, y1, z0), (x1, y0, z0)],
            "pz": [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)],
        }
        for k, pts in F.items():
            if k not in skip:
                self.face(pts, mat, shade, away=c)

    def obox(self, centre, axes, half, mat, shade=1.0):
        """Oriented box: axes = three unit Vectors, half = half sizes."""
        c = Vector(centre)
        a, b, cc = (Vector(v) * h for v, h in zip(axes, half))
        P = [c + sx * a + sy * b + sz * cc for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
        quads = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
        for q in quads:
            self.face([P[i] for i in q], mat, shade, away=c)

    def rubble(self, cx, cz, radius, count, y=0.0, mat=STONE, size=(0.3, 0.9), shade=0.8, ico=0):
        rng = self.rng
        for _ in range(count):
            r = radius * math.sqrt(rng.random())
            a = rng.random() * math.tau
            sx, sy, sz = (rng.uniform(*size) for _ in range(3))
            sy *= 0.6
            p = (cx + r * math.cos(a), y + sy * rng.uniform(0.1, 0.5), cz + r * math.sin(a))
            yaw, tilt = rng.random() * math.tau, rng.uniform(-0.5, 0.5)
            ax = Vector((math.cos(yaw), math.sin(tilt) * 0.3, math.sin(yaw))).normalized()
            az = Vector((-math.sin(yaw), 0, math.cos(yaw)))
            ay = az.cross(ax).normalized()
            az = ax.cross(ay).normalized()
            self.obox(p, (ax, ay, az), (sx / 2, sy / 2, sz / 2), mat, shade * rng.uniform(0.75, 1.0))
        for _ in range(ico):
            r = radius * 0.6 * math.sqrt(rng.random())
            a = rng.random() * math.tau
            self.boulder((cx + r * math.cos(a), y, cz + r * math.sin(a)), rng.uniform(*size) * 1.4, mat, shade)

    def boulder(self, c, rad, mat, shade):
        """Icosahedron chunk, randomly squashed."""
        t = (1 + 5 ** 0.5) / 2
        V = [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t),
             (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]
        Fc = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2),
              (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11),
              (6, 2, 10), (8, 6, 7), (9, 8, 1)]
        s = [self.rng.uniform(0.75, 1.25) for _ in range(3)]
        P = [Vector((c[0] + v[0] / 1.9 * rad * s[0], c[1] + (v[1] / 1.9 * rad * s[1]) * 0.6 + rad * 0.15,
                     c[2] + v[2] / 1.9 * rad * s[2])) for v in V]
        P = [p * 1.0 + Vector((self.rng.uniform(-.12, .12), self.rng.uniform(-.1, .1), self.rng.uniform(-.12, .12))) * rad
             for p in P]
        cen = Vector(c) + Vector((0, rad * 0.15, 0))
        for f in Fc:
            self.face([P[i] for i in f], mat, shade, away=cen)

    # -- finish
    def finish(self, name, mats):
        burn = self.burn
        cols = []
        ytop = max((v.y for v in self.verts), default=1.0)
        for p, s in zip(self.verts, self.shade):
            c = s
            if p.y < 1.5:                       # grime and contact shadow near the ground
                c *= 0.78 + 0.22 * max(p.y, 0) / 1.5
            if burn > 0:
                n = noise.noise(Vector((p.x * 0.11, p.y * 0.05, p.z * 0.11)))
                streak = noise.noise(Vector((p.x * 0.35, p.y * 0.02, p.z * 0.35)))
                sc = max(0.0, min(1.0, 0.3 + n * 1.7 + streak * 0.9 + 0.55 * p.y / max(ytop, 1)))
                if self.burn_centre is not None:
                    bc, br = self.burn_centre
                    sc = max(sc, max(0.0, 1 - (p - Vector(bc)).length / br))
                c *= 1 - 0.86 * burn * sc
            if self.dark_fn is not None:
                c *= self.dark_fn(p)
            cols.append(max(0.03, min(1.0, c)))
        me = bpy.data.meshes.new(name)
        me.from_pydata([(v.x, -v.z, v.y) for v in self.verts], [], self.faces)
        used = sorted(set(self.fmat))
        remap = {m: i for i, m in enumerate(used)}
        for m in used:
            me.materials.append(mats[m].bmat)
        mi = [remap[m] for m in self.fmat]
        me.polygons.foreach_set("material_index", mi)
        # UVs: per-face box (or cylindrical) projection at the material's texel density.
        uvs = [None] * len(self.verts)
        for f, m, (mode, cen) in zip(self.faces, self.fmat, self.fuv):
            sc = mats[m].scale
            pts = [self.verts[i] for i in f]
            n = newell(pts)
            if mode == "cyl":
                cx, cz, r = cen
                us = [math.atan2(p.z - cz, p.x - cx) * r for p in pts]
                if max(us) - min(us) > math.pi * r:
                    us = [u + math.tau * r if u < 0 else u for u in us]
                for i, p, u in zip(f, pts, us):
                    uvs[i] = (u / sc + self.uv_off[0], p.y / sc + self.uv_off[1])
                continue
            ax = max(range(3), key=lambda k: abs(n[k]))
            for i, p in zip(f, pts):
                if ax == 1:
                    u, v = p.x, -p.z
                elif ax == 0:
                    u, v = (-p.z if n.x > 0 else p.z), p.y
                else:
                    u, v = (p.x if n.z > 0 else -p.x), p.y
                uvs[i] = (u / sc + self.uv_off[0], v / sc + self.uv_off[1])
        uvl = me.uv_layers.new(name="UVMap")
        loop_v = [0] * len(me.loops)
        me.loops.foreach_get("vertex_index", loop_v)
        uvl.data.foreach_set("uv", [c for vi in loop_v for c in uvs[vi]])
        ca = me.color_attributes.new(COL, "BYTE_COLOR", "CORNER")
        ca.data.foreach_set("color", [c for vi in loop_v for c in (cols[vi], cols[vi], cols[vi], 1.0)])
        me.update()
        obj = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(obj)
        return obj


# ============================================================ shared parts
def arc(cx, spring, r, n, a0=math.pi, a1=0.0):
    return [(cx + r * math.cos(a0 + (a1 - a0) * k / n), spring + r * math.sin(a0 + (a1 - a0) * k / n))
            for k in range(n + 1)]


def arcade(b, x0, x1, y0, ytop, z0, z1, openings, mat, shade=1.0, n=10, floor=True, top=True, ends=True,
           tunnel_shade=None):
    """Solid block with arched openings running through it along Z.
    openings: list of (cx, r, spring_y); each opening runs from y0 to its arch."""
    ops = sorted(openings)
    # front and back faces
    for zc, dz in ((z1, 1), (z0, -1)):
        xa = x0
        for cx, r, sp in ops:
            b.face([(xa, y0, zc), (cx - r, y0, zc), (cx - r, ytop, zc), (xa, ytop, zc)], mat, shade, d=(0, 0, dz))
            pts = arc(cx, sp, r, n)
            for (ax, ay), (bx, by) in zip(pts[:-1], pts[1:]):
                b.face([(ax, ay, zc), (bx, by, zc), (bx, ytop, zc), (ax, ytop, zc)], mat, shade, d=(0, 0, dz))
            xa = cx + r
        b.face([(xa, y0, zc), (x1, y0, zc), (x1, ytop, zc), (xa, ytop, zc)], mat, shade, d=(0, 0, dz))
    ts = tunnel_shade if tunnel_shade is not None else shade
    for cx, r, sp in ops:
        b.face([(cx - r, y0, z0), (cx - r, sp, z0), (cx - r, sp, z1), (cx - r, y0, z1)], mat, ts, d=(1, 0, 0))
        b.face([(cx + r, y0, z0), (cx + r, sp, z0), (cx + r, sp, z1), (cx + r, y0, z1)], mat, ts, d=(-1, 0, 0))
        pts = arc(cx, sp, r, n)
        for (ax, ay), (bx, by) in zip(pts[:-1], pts[1:]):
            b.face([(ax, ay, z0), (bx, by, z0), (bx, by, z1), (ax, ay, z1)], mat, ts, to=(cx, sp, (z0 + z1) / 2))
        if floor:
            b.face([(cx - r, y0, z0), (cx + r, y0, z0), (cx + r, y0, z1), (cx - r, y0, z1)], mat, ts, d=(0, 1, 0))
    if top:
        b.face([(x0, ytop, z0), (x1, ytop, z0), (x1, ytop, z1), (x0, ytop, z1)], mat, shade, d=(0, 1, 0))
    if ends:
        b.face([(x0, y0, z0), (x0, ytop, z0), (x0, ytop, z1), (x0, y0, z1)], mat, shade, d=(-1, 0, 0))
        b.face([(x1, y0, z0), (x1, ytop, z0), (x1, ytop, z1), (x1, y0, z1)], mat, shade, d=(1, 0, 0))


def ring_wall(b, poly, thick, y0, heights_fn, mat, seg=0.9, shade=1.0, cyl=None):
    """Ruined wall around a closed convex footprint `poly` [(x, z)...] (centreline).
    heights_fn(s_norm, x, z) gives the wall height for each ~seg-long piece,
    producing stepped broken tops with vertical ends."""
    m = len(poly)
    cx = sum(p[0] for p in poly) / m
    cz = sum(p[1] for p in poly) / m
    centre = (cx, 0, cz)

    def offs(i, sgn):
        # mitred offset of corner i by sgn * thick / 2
        p0, p1, p2 = Vector(poly[i - 1] + (0,)), Vector(poly[i] + (0,)), Vector(poly[(i + 1) % m] + (0,))
        e1 = (p1 - p0).normalized()
        e2 = (p2 - p1).normalized()
        n1 = Vector((e1.y, -e1.x, 0))
        n2 = Vector((e2.y, -e2.x, 0))
        out = Vector((p1.x - cx, p1.y - cz, 0))
        if n1.dot(out) < 0:
            n1, n2 = -n1, -n2
        mt = (n1 + n2).normalized()
        k = (thick / 2) / max(mt.dot(n1), 0.3)
        q = p1 + mt * k * sgn
        return (q.x, q.y)

    outer = [offs(i, 1) for i in range(m)]
    inner = [offs(i, -1) for i in range(m)]
    perim = sum((Vector(poly[(i + 1) % m]) - Vector(poly[i])).length for i in range(m))
    pieces = []   # (Oa, Ob, Ia, Ib, H)
    s_acc = 0.0
    for i in range(m):
        j = (i + 1) % m
        L = (Vector(poly[j]) - Vector(poly[i])).length
        n = max(1, round(L / seg))
        for k in range(n):
            t0, t1 = k / n, (k + 1) / n
            lerp = lambda A, B, t: (A[0] + (B[0] - A[0]) * t, A[1] + (B[1] - A[1]) * t)
            Oa, Ob = lerp(outer[i], outer[j], t0), lerp(outer[i], outer[j], t1)
            Ia, Ib = lerp(inner[i], inner[j], t0), lerp(inner[i], inner[j], t1)
            mid = lerp(poly[i], poly[j], (t0 + t1) / 2)
            H = heights_fn((s_acc + L * (t0 + t1) / 2) / perim, mid[0], mid[1])
            pieces.append((Oa, Ob, Ia, Ib, H))
        s_acc += L
    uvo = ("cyl", cyl) if cyl else ("box", None)
    for idx, (Oa, Ob, Ia, Ib, H) in enumerate(pieces):
        if H <= y0 + 0.05:
            continue
        b.face([(Oa[0], y0, Oa[1]), (Ob[0], y0, Ob[1]), (Ob[0], H, Ob[1]), (Oa[0], H, Oa[1])], mat, shade,
               away=centre, uv=uvo)
        b.face([(Ia[0], y0, Ia[1]), (Ib[0], y0, Ib[1]), (Ib[0], H, Ib[1]), (Ia[0], H, Ia[1])], mat, shade * 0.85,
               to=centre, uv=uvo)
        b.face([(Oa[0], H, Oa[1]), (Ob[0], H, Ob[1]), (Ib[0], H, Ib[1]), (Ia[0], H, Ia[1])], mat, shade, d=(0, 1, 0))
    # vertical ends where neighbouring pieces differ in height
    for idx in range(len(pieces)):
        A = pieces[idx]
        Bp = pieces[(idx + 1) % len(pieces)]
        ha, hb = max(A[4], y0), max(Bp[4], y0)
        if abs(ha - hb) < 0.05:
            continue
        O, I = A[1], A[3]
        lo, hi = min(ha, hb), max(ha, hb)
        higher = A if ha > hb else Bp
        hc = ((higher[0][0] + higher[1][0]) / 2, (lo + hi) / 2, (higher[0][1] + higher[1][1]) / 2)
        b.face([(O[0], lo, O[1]), (I[0], lo, I[1]), (I[0], hi, I[1]), (O[0], hi, O[1])], mat, shade, away=hc)


def stepped_wall(b, xs, heights, z0, z1, y0, mat, shade=1.0, end_heights=None):
    """Straight solid wall along X with a stepped (broken) top. xs = boundaries."""
    for k in range(len(heights)):
        xa, xb, H = xs[k], xs[k + 1], heights[k]
        if H <= y0 + 0.05:
            continue
        b.face([(xa, y0, z1), (xb, y0, z1), (xb, H, z1), (xa, H, z1)], mat, shade, d=(0, 0, 1))
        b.face([(xa, y0, z0), (xb, y0, z0), (xb, H, z0), (xa, H, z0)], mat, shade, d=(0, 0, -1))
        b.face([(xa, H, z0), (xb, H, z0), (xb, H, z1), (xa, H, z1)], mat, shade, d=(0, 1, 0))
    for k in range(len(heights) - 1):
        ha, hb = max(heights[k], y0), max(heights[k + 1], y0)
        if abs(ha - hb) < 0.05:
            continue
        x = xs[k + 1]
        d = (1, 0, 0) if ha > hb else (-1, 0, 0)
        b.face([(x, min(ha, hb), z0), (x, max(ha, hb), z0), (x, max(ha, hb), z1), (x, min(ha, hb), z1)], mat, shade, d=d)
    if heights[0] > y0:
        b.face([(xs[0], y0, z0), (xs[0], heights[0], z0), (xs[0], heights[0], z1), (xs[0], y0, z1)], mat, shade,
               d=(-1, 0, 0))
    if heights[-1] > y0:
        b.face([(xs[-1], y0, z0), (xs[-1], heights[-1], z0), (xs[-1], heights[-1], z1), (xs[-1], y0, z1)], mat,
               shade, d=(1, 0, 0))


def broken_heights(rng, n, hmax, hmin, course=0.44, notches=1, notch_depth=0.4, keep_ends=False):
    """Jagged course-quantised heights for n pieces."""
    hs = []
    phase = rng.random() * 10
    for k in range(n):
        t = k / max(n - 1, 1)
        v = 0.55 + 0.45 * math.sin(t * 7.3 + phase) * math.cos(t * 3.1 + phase * 0.7)
        v += rng.uniform(-0.25, 0.25)
        hs.append(hmin + (hmax - hmin) * min(max(v, 0), 1))
    for _ in range(notches):
        c = rng.randrange(n)
        w = rng.randint(1, max(2, n // 6))
        for k in range(max(0, c - w), min(n, c + w + 1)):
            hs[k] = min(hs[k], hmin + (hmax - hmin) * notch_depth * rng.random())
    if keep_ends:
        hs[0] = hs[-1] = hmax
    return [max(round(h / course) * course, course) for h in hs]


def panel(b, plane, u0, u1, v0, v1, arch, mat, shade, off=0.04, n=6):
    """A flat (optionally round-topped) panel on a wall plane.
    plane = (axis, sign, const): e.g. ('z', 1, d/2) is the wall z = d/2 facing +z."""
    ax, sg, c = plane
    pts2 = [(u0, v0), (u1, v0), (u1, v1)]
    if arch:
        r = (u1 - u0) / 2
        pts2 += [p for p in arc((u0 + u1) / 2, v1, r, n, 0.0, math.pi)[1:-1]]
    pts2 += [(u0, v1)]
    P = [to3(ax, sg, c + sg * off, u, v) for u, v in pts2]
    b.face(P, mat, shade, d=axis_vec(ax, sg))


def to3(ax, sg, c, u, v):
    if ax == "z":
        return (u, v, c) if sg > 0 else (-u, v, c)
    return (c, v, -u) if sg > 0 else (c, v, u)


def axis_vec(ax, sg):
    return (0, 0, sg) if ax == "z" else (sg, 0, 0)


def pbox(b, plane, u0, u1, v0, v1, depth, mat, shade=1.0, base_off=0.0):
    """A box sticking out of a wall plane (sills, lintels, jambs, buttresses)."""
    ax, sg, c = plane
    a = to3(ax, sg, c + sg * base_off, u0, v0)
    bb = to3(ax, sg, c + sg * (base_off + depth), u1, v1)
    b.box(min(a[0], bb[0]), max(a[0], bb[0]), v0, v1, min(a[2], bb[2]), max(a[2], bb[2]), mat, shade)


def door(b, plane, u, w, h, ruined=False):
    """Round-arched door: timber leaf (missing when ruined) in a stone surround."""
    r = w / 2
    sp = h - r
    if not ruined:
        panel(b, plane, u - r, u + r, 0.35, sp, True, TIMBER, 0.75, off=0.05)
    else:
        panel(b, plane, u - r, u + r, 0.35, sp, True, TIMBER, 0.06, off=0.03)   # black opening
    pbox(b, plane, u - r - 0.4, u - r, 0.35, sp, 0.22, STONE, 0.95)
    pbox(b, plane, u + r, u + r + 0.4, 0.35, sp, 0.22, STONE, 0.95)
    ax, sg, c = plane
    pts = arc(u, sp, r, 7)
    pts_o = arc(u, sp, r + 0.42, 7)
    for (a1, b1), (a2, b2), (o1, p1), (o2, p2) in zip(pts[:-1], pts[1:], pts_o[:-1], pts_o[1:]):
        zf = c + sg * 0.22
        b.face([to3(ax, sg, zf, a1, b1), to3(ax, sg, zf, a2, b2), to3(ax, sg, zf, o2, p2), to3(ax, sg, zf, o1, p1)],
               STONE, 0.95, d=axis_vec(ax, sg))
        b.face([to3(ax, sg, c, o1, p1), to3(ax, sg, c, o2, p2), to3(ax, sg, zf, o2, p2), to3(ax, sg, zf, o1, p1)],
               STONE, 0.9, away=to3(ax, sg, c, u, sp))


def window(b, plane, u, v, w, h, arch=False, ruined=False):
    panel(b, plane, u - w / 2, u + w / 2, v, v + h, arch, TIMBER, 0.05 if ruined else 0.12, off=0.03)
    pbox(b, plane, u - w / 2 - 0.15, u + w / 2 + 0.15, v - 0.16, v, 0.2, STONE, 0.95)
    if not arch:
        pbox(b, plane, u - w / 2 - 0.12, u + w / 2 + 0.12, v + h, v + h + 0.22, 0.12, STONE, 0.92)


# ============================================================ buildings
def gable_roof(b, w2, d2, eave_y, pitch, over=0.6, thick=0.22):
    """Two thick slate slabs meeting at a ridge running along Z; returns ridge height."""
    t = math.tan(math.radians(pitch))
    ry = eave_y + w2 * t
    lo_y = eave_y - over * t
    zs = (-(d2 + over), d2 + over)
    for s in (-1, 1):
        e = Vector((s * (w2 + over), lo_y))            # eave edge (top surface)
        r = Vector((0.0, ry + thick * 0.5))            # ridge (top surface)
        dirv = (r - e).normalized()
        nrm = Vector((-dirv.y, dirv.x))
        if nrm.y < 0:
            nrm = -nrm                                 # outward = upward-facing
        e2, r2 = e - nrm * thick, r - nrm * thick
        P = {(nm, zi): (q.x, q.y, z) for nm, q in (("e", e), ("r", r), ("e2", e2), ("r2", r2))
             for zi, z in enumerate(zs)}
        cen = Vector(((e.x + r.x) / 2 - nrm.x * thick / 2, (e.y + r.y) / 2 - nrm.y * thick / 2, 0))
        b.face([P["e", 0], P["e", 1], P["r", 1], P["r", 0]], ROOF, 1.0, away=cen)          # slates
        b.face([P["e2", 0], P["e2", 1], P["r2", 1], P["r2", 0]], TIMBER, 0.45, away=cen)   # soffit boards
        b.face([P["e", 0], P["e", 1], P["e2", 1], P["e2", 0]], ROOF, 0.7, away=cen)        # eave edge
        b.face([P["e", 0], P["r", 0], P["r2", 0], P["e2", 0]], ROOF, 0.7, away=cen)        # verge
        b.face([P["e", 1], P["r", 1], P["r2", 1], P["e2", 1]], ROOF, 0.7, away=cen)
    b.box(-0.22, 0.22, ry + thick * 0.3, ry + thick * 0.3 + 0.22, zs[0], zs[1], ROOF, 0.6)   # ridge cap
    return ry


def gable_ends(b, w2, d2, eave_y, ridge_y, mat, shade=1.0):
    for s in (-1, 1):
        b.face([(-w2, eave_y, s * d2), (w2, eave_y, s * d2), (0, ridge_y, s * d2)], mat, shade, d=(0, 0, s))


def cone_roof(b, cx, cz, r, y0, apex, n=24, mat=ROOF, over=0.5):
    R = r + over
    pts = [(cx + R * math.cos(math.tau * k / n), cz + R * math.sin(math.tau * k / n)) for k in range(n)]
    ylow = y0 - over * 0.6
    for k in range(n):
        a, c = pts[k], pts[(k + 1) % n]
        b.face([(a[0], ylow, a[1]), (c[0], ylow, c[1]), (cx, apex, cz)], mat, 1.0, away=(cx, ylow + 0.5, cz),
               uv=("cyl", (cx, cz, R)))
    b.face([(p[0], ylow, p[1]) for p in pts], TIMBER, 0.4, d=(0, -1, 0))
    b.box(cx - 0.08, cx + 0.08, apex - 0.3, apex + 1.6, cz - 0.08, cz + 0.08, TIMBER, 0.4)   # finial


def tube(b, cx, cz, r, y0, y1, n, mat, shade=1.0):
    pts = [(cx + r * math.cos(math.tau * k / n), cz + r * math.sin(math.tau * k / n)) for k in range(n)]
    for k in range(n):
        a, c = pts[k], pts[(k + 1) % n]
        b.face([(a[0], y0, a[1]), (c[0], y0, c[1]), (c[0], y1, c[1]), (a[0], y1, a[1])], mat, shade,
               away=(cx, (y0 + y1) / 2, cz), uv=("cyl", (cx, cz, r)))
    return pts


def disc(b, cx, cz, r, y, n, mat, shade=1.0, up=True):
    pts = [(cx + r * math.cos(math.tau * k / n), y, cz + r * math.sin(math.tau * k / n)) for k in range(n)]
    b.face(pts, mat, shade, d=(0, 1 if up else -1, 0))


HOUSES = {
    "dale-house-a": dict(w=8.0, d=10.0, stone=1, timber=True, pitch=52, chimneys=[(2.0, -2.5)], turret=False, seed=11),
    "dale-house-b": dict(w=7.0, d=9.0, stone=2, timber=False, pitch=56, chimneys=[(0.0, -4.5)], turret=False, seed=12),
    "dale-house-c": dict(w=11.0, d=14.0, stone=2, timber=True, pitch=50, chimneys=[(-3.0, 3.0), (3.0, -4.0)],
                         turret=True, seed=13),
}
SH = 3.4


def house(spec, ruined):
    w, d = spec["w"], spec["d"]
    b = Builder(spec["seed"] + (100 if ruined else 0), burn=1.0 if ruined else 0.0)
    w2, d2 = w / 2, d / 2
    hs = 0.35 + spec["stone"] * SH
    ht = hs + (SH if spec["timber"] else 0)
    b.box(-w2 - 0.3, w2 + 0.3, -4, 0.35, -d2 - 0.3, d2 + 0.3, STONE, 0.8)            # plinth
    front = ("z", 1, d2)
    if not ruined:
        b.box(-w2, w2, 0.35, hs, -d2, d2, STONE, 1.0, skip=("top", "bottom"))
        b.box(-w2 - 0.12, w2 + 0.12, hs - 0.08, hs + 0.2, -d2 - 0.12, d2 + 0.12, STONE, 0.9)   # string course
        if spec["timber"]:
            tw2, td2 = w2 + 0.25, d2 + 0.25
            b.box(-tw2, tw2, hs + 0.2, ht, -td2, td2, TIMBER, 1.0, skip=("top", "bottom"))
            for x in (-tw2, tw2):                                                 # corner posts
                for z in (-td2, td2):
                    b.box(x - 0.18, x + 0.18, hs + 0.2, ht, z - 0.18, z + 0.18, TIMBER, 0.55)
            gw2, gd2 = tw2, td2
            gmat = TIMBER
        else:
            gw2, gd2, gmat = w2, d2, STONE
        ry = gable_roof(b, gw2, gd2, ht, spec["pitch"])
        gable_ends(b, gw2, gd2, ht, ry - 0.05, gmat, 0.95)
        for (cx, cz) in spec["chimneys"]:
            b.box(cx - 0.5, cx + 0.5, ht - 1.0, ry + 1.4, cz - 0.5, cz + 0.5, STONE, 0.95)
            b.box(cx - 0.62, cx + 0.62, ry + 1.4, ry + 1.6, cz - 0.62, cz + 0.62, STONE, 0.8)
        door(b, front, 0.0, 1.5, 2.9)
        for st in range(spec["stone"]):
            v = 0.35 + st * SH + 1.1
            for u in ([-w2 * 0.55, w2 * 0.55] if st == 0 else [-w2 * 0.5, 0.0, w2 * 0.5]):
                window(b, front, u, v, 0.8, 1.2, arch=(st == 0))
            for sg in (1, -1):
                for zz in (-d2 * 0.5, d2 * 0.5):
                    window(b, ("x", sg, w2), zz * sg, v, 0.8, 1.2)
            window(b, ("z", -1, d2), 0.0, v, 0.8, 1.2)
        if spec["timber"]:
            v = hs + 1.1
            for u in (-gw2 * 0.45, gw2 * 0.45):
                window(b, ("z", 1, gd2), u, v, 0.9, 1.1)
                window(b, ("z", -1, gd2), u, v, 0.9, 1.1)
        if spec["turret"]:
            tx, tz, tr = w2 + 0.6, d2 - 1.4, 1.7
            tube(b, tx, tz, tr, -4, ht + 1.6, 16, STONE)
            cone_roof(b, tx, tz, tr, ht + 1.6, ht + 6.2, 16)
            for v in (1.6, 4.8, 8.0):
                if v < ht:
                    b.face([(tx + tr * 0.96 + 0.04, v, tz - 0.25), (tx + tr * 0.96 + 0.04, v, tz + 0.25),
                            (tx + tr * 0.96 + 0.04, v + 1.0, tz + 0.25), (tx + tr * 0.96 + 0.04, v + 1.0, tz - 0.25)],
                           TIMBER, 0.08, d=(1, 0, 0))
        height = ry + 1.6
    else:
        rng = b.rng
        hmax = min(7.0, 1.5 + spec["stone"] * 2.6)
        door_u = 0.0

        def hfn(s, x, z):
            near_corner = abs(abs(x) - w2) < 1.0 and abs(abs(z) - d2) < 1.0
            if abs(z - d2) < 0.3 and abs(x - door_u) < 0.8:
                return 0.35
            v = hmax * (0.35 + 0.65 * (0.5 + 0.5 * math.sin(s * 17.0 + spec["seed"]) * math.cos(s * 7.0)))
            v += rng.uniform(-0.6, 0.6)
            if near_corner:
                v = max(v, hmax * 0.95)
            if 0.55 < s < 0.62:
                v = min(v, 1.2)                                        # collapsed stretch
            return max(0.8, round(v / 0.44) * 0.44)

        ring_wall(b, [(-w2, -d2), (w2, -d2), (w2, d2), (-w2, d2)], 0.7, 0.35, hfn, STONE, seg=0.85)
        # rubble mound inside, charred beams, fallen stones outside
        b.rubble(0, 0, min(w2, d2) * 0.8, 18, y=0.35, size=(0.4, 1.1), shade=0.7, ico=3)
        for k in range(3):
            ang = rng.uniform(-0.6, 0.6)
            L = w * rng.uniform(0.5, 0.8)
            p = (rng.uniform(-w2 * 0.4, w2 * 0.4), rng.uniform(0.8, 1.6), rng.uniform(-d2 * 0.5, d2 * 0.5))
            ax = Vector((math.cos(ang), rng.uniform(0.15, 0.35), math.sin(ang))).normalized()
            az = Vector((0, 0, 1)).cross(ax).normalized() if abs(ax.z) < 0.9 else Vector((1, 0, 0))
            ay = az.cross(ax).normalized()
            b.obox(p, (ax, ay, az), (L / 2, 0.14, 0.16), TIMBER, 0.25)
        for _ in range(3):
            side = rng.choice([-1, 1])
            b.rubble(side * (w2 + 1.0), rng.uniform(-d2, d2), 1.6, 6, y=0.0, size=(0.35, 0.8), shade=0.75)
        if spec["chimneys"]:
            cx, cz = spec["chimneys"][0]
            b.box(cx - 0.5, cx + 0.5, 0.35, hmax + 2.6, cz - 0.5, cz + 0.5, STONE, 0.9)   # chimneys survive fire
        if spec["turret"]:
            tx, tz, tr = w2 + 0.6, d2 - 1.4, 1.7
            ring_wall(b, [(tx + tr * math.cos(math.tau * k / 14), tz + tr * math.sin(math.tau * k / 14)) for k in range(14)],
                      0.6, -4, lambda s, x, z: max(1.0, round((hmax + 1.5 - 3.5 * (0.5 + 0.5 * math.sin(s * 9))) / 0.44) * 0.44),
                      STONE, seg=0.8, cyl=(tx, tz, tr))
        height = hmax + 2.6
    return b, (w + 0.6, d + 0.6), height


def hall(ruined):
    w, d = 16.0, 28.0
    w2, d2 = w / 2, d / 2
    b = Builder(21 + (100 if ruined else 0), burn=1.0 if ruined else 0.0)
    b.box(-w2 - 0.4, w2 + 0.4, -4, 0.45, -d2 - 0.4, d2 + 0.4, STONE, 0.8)
    hs = 0.45 + 2 * 4.2
    front = ("z", 1, d2)
    bxs = [-d2 + 2.0 + 4.0 * k for k in range(7)]
    if not ruined:
        b.box(-w2, w2, 0.45, hs, -d2, d2, STONE, 1.0, skip=("top", "bottom"))
        b.box(-w2 - 0.15, w2 + 0.15, hs - 0.1, hs + 0.25, -d2 - 0.15, d2 + 0.15, STONE, 0.9)
        ry = gable_roof(b, w2, d2, hs, 48, over=0.8, thick=0.28)
        gable_ends(b, w2, d2, hs, ry - 0.05, STONE, 0.95)
        for sg in (1, -1):
            for z in bxs:                                                   # buttresses
                b.box(sg * w2 - (0 if sg > 0 else 1.0), sg * w2 + (1.0 if sg > 0 else 0), 0.45, hs - 1.2,
                      z - 0.55, z + 0.55, STONE, 0.92)
                b.box(sg * w2 - (0 if sg > 0 else 0.6), sg * w2 + (0.6 if sg > 0 else 0), hs - 1.2, hs - 0.2,
                      z - 0.45, z + 0.45, STONE, 0.9)
            for z in [(bxs[k] + bxs[k + 1]) / 2 for k in range(len(bxs) - 1)]:
                window(b, ("x", sg, w2), z * sg, 2.4, 1.4, 4.0, arch=True)
        door(b, front, 0.0, 3.0, 5.4)
        for u in (-4.5, 4.5):
            window(b, front, u, 2.4, 1.3, 3.6, arch=True)
        window(b, front, 0.0, hs + 1.2, 1.6, 3.0, arch=True)
        window(b, ("z", -1, d2), 0.0, 3.0, 2.0, 5.0, arch=True)
        for cz in (-d2 + 5, d2 - 7):
            b.box(w2 * 0.45 - 0.6, w2 * 0.45 + 0.6, hs, ry + 1.6, cz - 0.6, cz + 0.6, STONE, 0.95)
            b.box(w2 * 0.45 - 0.75, w2 * 0.45 + 0.75, ry + 1.6, ry + 1.85, cz - 0.75, cz + 0.75, STONE, 0.8)
        # lantern on the ridge
        b.box(-1.1, 1.1, ry - 0.2, ry + 2.0, -1.1, 1.1, TIMBER, 0.8)
        for (x0, z0, x1, z1) in ((-1.1, -1.1, 1.1, -1.1), (1.1, -1.1, 1.1, 1.1), (1.1, 1.1, -1.1, 1.1), (-1.1, 1.1, -1.1, -1.1)):
            b.face([(x0 * 1.3, ry + 2.0, z0 * 1.3), (x1 * 1.3, ry + 2.0, z1 * 1.3), (0, ry + 4.0, 0)], ROOF, 1.0,
                   away=(0, ry + 2.5, 0))
        height = ry + 4.0
    else:
        rng = b.rng

        def hfn(s, x, z):
            if abs(z - d2) < 0.3 and abs(x) < 1.6:
                return 0.45
            gable = abs(abs(z) - d2) < 0.4
            v = 4.0 + 5.0 * (0.5 + 0.5 * math.sin(s * 23.0) * math.cos(s * 5.0)) + rng.uniform(-0.8, 0.8)
            if gable and z < 0:                                       # rear gable still stands, jagged
                v = max(v, hs + (w2 - abs(x)) * 0.9 - rng.uniform(0, 3.0) - (2.5 if rng.random() < 0.2 else 0))
            if 0.18 < s < 0.24:
                v = min(v, 1.6)
            return max(1.0, round(v / 0.44) * 0.44)

        ring_wall(b, [(-w2, -d2), (w2, -d2), (w2, d2), (-w2, d2)], 1.0, 0.45, hfn, STONE, seg=1.0)
        for sg in (1, -1):
            for z in bxs:
                hb = rng.uniform(1.5, hs - 1.5)
                b.box(sg * w2 - (0 if sg > 0 else 1.0), sg * w2 + (1.0 if sg > 0 else 0), 0.45, hb,
                      z - 0.55, z + 0.55, STONE, 0.9)
        b.rubble(0, 0, 9.0, 34, y=0.45, size=(0.5, 1.4), shade=0.7, ico=5)
        b.rubble(w2 + 2, 2, 3.0, 10, size=(0.4, 1.0))
        b.rubble(-w2 - 2, -6, 3.0, 10, size=(0.4, 1.0))
        for k in range(5):
            ang = rng.uniform(-1.4, 1.4)
            p = (rng.uniform(-5, 5), rng.uniform(0.9, 2.0), rng.uniform(-10, 10))
            ax = Vector((math.cos(ang), rng.uniform(0.1, 0.4), math.sin(ang))).normalized()
            az = Vector((0, 1, 0)).cross(ax).normalized()
            ay = ax.cross(az).normalized()
            b.obox(p, (ax, ay, az), (rng.uniform(3, 6), 0.18, 0.2), TIMBER, 0.22)
        height = hs + w2 * 0.9
    return b, (w + 0.8, d + 0.8), height


def tower_round(ruined):
    r = 4.0
    b = Builder(31 + (100 if ruined else 0), burn=1.0 if ruined else 0.0)
    tube(b, 0, 0, r + 0.35, -4, 0.6, 28, STONE, 0.8)
    disc(b, 0, 0, r + 0.35, 0.6, 28, STONE, 0.8)
    plane = ("z", 1, r)
    if not ruined:
        tube(b, 0, 0, r, 0.6, 16.6, 28, STONE)
        tube(b, 0, 0, r + 0.35, 16.6, 17.3, 28, STONE, 0.85)              # corbel band
        disc(b, 0, 0, r + 0.35, 16.6, 28, STONE, 0.6, up=False)
        cone_roof(b, 0, 0, r + 0.35, 17.3, 24.0, 28)
        door(b, ("z", 1, r - 0.15), 0.0, 1.6, 3.0)
        for k, v in enumerate((4.5, 8.5, 12.5)):
            a = math.radians(70 + k * 115)
            x, z = (r + 0.03) * math.cos(a), (r + 0.03) * math.sin(a)
            t = Vector((-math.sin(a), 0, math.cos(a))) * 0.3
            b.face([(x - t.x, v, z - t.z), (x + t.x, v, z + t.z), (x + t.x, v + 1.5, z + t.z), (x - t.x, v + 1.5, z - t.z)],
                   TIMBER, 0.08, d=(math.cos(a), 0, math.sin(a)))
        height = 25.6
    else:
        rng = b.rng
        poly = [(r * math.cos(math.tau * k / 28), r * math.sin(math.tau * k / 28)) for k in range(28)]

        def hfn(s, x, z):
            v = 12.0 + 3.0 * math.sin(s * 19.0) + rng.uniform(-1.0, 1.0)
            if 0.62 < s < 0.78:                                           # great breach
                v = 3.0 + rng.uniform(0, 1.5)
            if abs(z - r) < 0.6 and abs(x) < 0.8:
                return 0.6
            return max(1.0, round(v / 0.44) * 0.44)

        ring_wall(b, poly, 1.3, 0.6, hfn, STONE, seg=0.9, cyl=(0, 0, r))
        b.rubble(0, 0, 2.6, 14, y=0.6, size=(0.5, 1.2), shade=0.7, ico=2)
        b.rubble(r * 0.5, -r - 2.2, 3.0, 16, size=(0.5, 1.2), shade=0.8, ico=3)
        height = 15.0
    return b, (2 * r + 0.7, 2 * r + 0.7), height


def tower_watch(ruined):
    s2 = 3.0
    b = Builder(41 + (100 if ruined else 0), burn=1.0 if ruined else 0.0)
    b.box(-s2 - 0.4, s2 + 0.4, -4, 0.8, -s2 - 0.4, s2 + 0.4, STONE, 0.8)
    if not ruined:
        b.box(-s2, s2, 0.8, 13.8, -s2, s2, STONE, 1.0, skip=("bottom", "top"))
        b.box(-s2 - 0.35, s2 + 0.35, 13.5, 14.2, -s2 - 0.35, s2 + 0.35, STONE, 0.85)   # corbels
        p2 = s2 + 0.35
        # parapet ring with merlons
        for (x0, x1, z0, z1) in ((-p2, p2, p2 - 0.5, p2), (-p2, p2, -p2, -p2 + 0.5),
                                 (-p2, -p2 + 0.5, -p2 + 0.5, p2 - 0.5), (p2 - 0.5, p2, -p2 + 0.5, p2 - 0.5)):
            b.box(x0, x1, 14.2, 15.1, z0, z1, STONE, 0.95)
        for k in range(4):
            u = -p2 + 0.35 + k * (2 * p2 - 0.7) / 3
            for (x0, x1, z0, z1) in ((u - 0.4, u + 0.4, p2 - 0.5, p2), (u - 0.4, u + 0.4, -p2, -p2 + 0.5),
                                     (-p2, -p2 + 0.5, u - 0.4, u + 0.4), (p2 - 0.5, p2, u - 0.4, u + 0.4)):
                b.box(x0, x1, 15.1, 16.1, z0, z1, STONE, 0.95)
        b.face([(-p2 + 0.5, 14.2, -p2 + 0.5), (p2 - 0.5, 14.2, -p2 + 0.5), (p2 - 0.5, 14.2, p2 - 0.5), (-p2 + 0.5, 14.2, p2 - 0.5)],
               STONE, 0.7, d=(0, 1, 0))
        door(b, ("z", 1, s2), 0.0, 1.4, 2.8)
        for v in (5.0, 9.5):
            for pl in (("z", 1, s2), ("z", -1, s2), ("x", 1, s2), ("x", -1, s2)):
                b_u = 0.0
                panel(b, pl, b_u - 0.22, b_u + 0.22, v, v + 1.4, False, TIMBER, 0.08)
        height = 16.1
    else:
        rng = b.rng

        def hfn(s, x, z):
            v = 10.0 + 2.5 * math.sin(s * 13.0) + rng.uniform(-1.2, 1.2)
            if abs(x - s2) < 1.6 and abs(z - s2) < 1.6:                    # collapsed corner
                v = 4.0 + rng.uniform(0, 1.0)
            if abs(z - s2) < 0.3 and abs(x) < 0.7:
                return 0.8
            return max(1.2, round(v / 0.44) * 0.44)

        ring_wall(b, [(-s2, -s2), (s2, -s2), (s2, s2), (-s2, s2)], 1.0, 0.8, hfn, STONE, seg=0.8)
        b.rubble(s2 + 1.6, s2 + 1.6, 3.2, 20, size=(0.4, 1.1), shade=0.8, ico=3)
        b.rubble(0, 0, 1.8, 8, y=0.8, size=(0.4, 1.0), shade=0.7)
        height = 12.5
    return b, (2 * s2 + 0.8, 2 * s2 + 0.8), height


def wall_segment(ruined):
    b = Builder(51 + (100 if ruined else 0), burn=1.0 if ruined else 0.0)
    L2, T2, H = 10.0, 1.5, 7.0
    b.box(-L2, L2, -4, 0.6, -T2 - 0.3, T2 + 0.3, STONE, 0.8, skip=("nx", "px"))
    if not ruined:
        b.box(-L2, L2, 0.6, H, -T2, T2, STONE, 1.0, skip=("bottom",))
        b.box(-L2, L2, H - 0.45, H - 0.2, T2, T2 + 0.12, STONE, 0.9, skip=("nx", "px"))      # string course
        b.box(-L2, L2, H, H + 1.1, T2 - 0.6, T2, STONE, 0.95, skip=("nx", "px"))
        b.box(-L2, L2, H, H + 0.7, -T2, -T2 + 0.45, STONE, 0.95, skip=("nx", "px"))
        for k in range(10):
            x = -L2 + 1.0 + 2.0 * k
            b.box(x - 0.55, x + 0.55, H + 1.1, H + 2.1, T2 - 0.6, T2, STONE, 0.95)
        height = H + 2.1
    else:
        rng = b.rng
        xs = [-L2 + k for k in range(21)]
        hs = []
        for k in range(20):
            xm = xs[k] + 0.5
            v = H - rng.choice([0, 0, 0.44, 0.88, 1.32])
            if -3.5 < xm < 2.5:                                            # breach
                v = 1.3 + abs(xm + 0.5) * 0.9 + rng.uniform(-0.3, 0.5)
            if k in (0, 19):
                v = H
            hs.append(max(1.0, round(v / 0.44) * 0.44))
        stepped_wall(b, xs, hs, -T2, T2, 0.6, STONE)
        for k in range(20):                                                # parapet where the wall stands
            if hs[k] >= H - 0.01:
                b.box(xs[k], xs[k + 1], H, H + 1.1, T2 - 0.6, T2, STONE, 0.95, skip=() if 0 < k < 19 else ())
                if k % 2 == 0 and rng.random() < 0.6:
                    b.box(xs[k] + 0.45 - 0.55 + 0.5, xs[k] + 0.45 + 0.55 + 0.5, H + 1.1, H + 2.1, T2 - 0.6, T2,
                          STONE, 0.95)
        b.rubble(-0.5, T2 + 2.2, 3.4, 22, size=(0.5, 1.3), shade=0.8, ico=4)
        b.rubble(-0.5, -T2 - 2.0, 3.0, 16, size=(0.5, 1.2), shade=0.8, ico=2)
        height = H + 2.1
    return b, (20.0, 3.6), height


def wall_gate(ruined):
    b = Builder(61 + (100 if ruined else 0), burn=1.0 if ruined else 0.0)
    X2, Z2, H = 7.0, 4.0, 12.0
    b.box(-X2 - 0.3, X2 + 0.3, -4, 0.6, -Z2 - 0.3, Z2 + 0.3, STONE, 0.8)
    if not ruined:
        arcade(b, -X2, X2, 0.6, H, -Z2, Z2, [(0.0, 2.2, 3.8)], STONE, 1.0, n=9, tunnel_shade=0.55)
        b.box(-X2 - 0.2, X2 + 0.2, H - 0.6, H - 0.2, -Z2 - 0.2, Z2 + 0.2, STONE, 0.85)
        for zs in (1, -1):
            for k in range(6):
                x = -X2 + 0.6 + k * (2 * X2 - 1.2) / 5
                b.box(x - 0.5, x + 0.5, H, H + 1.2, zs * Z2 - (0.6 if zs > 0 else 0), zs * Z2 + (0 if zs > 0 else 0.6),
                      STONE, 0.95)
        # gate leaves (closed), a little inside the arch
        panel(b, ("z", 1, 1.0), -2.2, 2.2, 0.6, 3.8, True, TIMBER, 0.7, off=0.0, n=9)
        panel(b, ("z", -1, -1.0), -2.2, 2.2, 0.6, 3.8, True, TIMBER, 0.6, off=0.0, n=9)
        for sg in (1, -1):
            window(b, ("z", 1, Z2), sg * 4.2, 6.5, 0.5, 1.6)
            window(b, ("z", -1, Z2), sg * 4.2, 6.5, 0.5, 1.6)
        height = H + 1.2
    else:
        rng = b.rng
        arcade(b, -X2, X2, 0.6, 6.0, -Z2, Z2, [(0.0, 2.2, 3.8)], STONE, 1.0, n=9, tunnel_shade=0.45, top=False)
        # broken upper storey
        xs = [-X2 + k for k in range(15)]
        hs = [max(6.4, round((6.0 + 5.5 * (0.5 + 0.5 * math.sin(k * 0.9 + 1.3)) + rng.uniform(-1, 1)) / 0.44) * 0.44)
              for k in range(14)]
        for k in range(5, 9):
            hs[k] = 6.0 + 0.44 * rng.randint(0, 2)
        stepped_wall(b, xs, hs, -Z2, Z2, 6.0, STONE)
        b.face([(-X2, 6.0, -Z2), (X2, 6.0, -Z2), (X2, 6.0, Z2), (-X2, 6.0, Z2)], STONE, 0.8, d=(0, 1, 0))
        panel(b, ("z", 1, 1.0), -2.2, 0.2, 0.6, 3.2, False, TIMBER, 0.2, off=0.0)    # one charred leaf
        b.rubble(0, Z2 + 2.5, 3.0, 18, size=(0.5, 1.2), shade=0.8, ico=3)
        b.rubble(-1, -Z2 - 2.0, 2.4, 10, size=(0.5, 1.0), shade=0.8)
        height = 11.0
    return b, (14.6, 8.6), height


def bridge(ruined):
    b = Builder(71 + (100 if ruined else 0), burn=1.0 if ruined else 0.0)
    Z2, deck = 3.5, 7.2
    spans = [(-13.75, 5.75, 0.8), (0.0, 5.75, 0.8), (13.75, 5.75, 0.8)]
    if not ruined:
        arcade(b, -22.5, 22.5, -4.0, deck, -Z2, Z2, spans, STONE, 1.0, n=10, floor=False, tunnel_shade=0.6)
        parts = [(-22.5, 22.5)]
    else:
        arcade(b, -22.5, -8.0, -4.0, deck, -Z2, Z2, [spans[0]], STONE, 1.0, n=10, floor=False, tunnel_shade=0.6)
        arcade(b, 8.0, 22.5, -4.0, deck, -Z2, Z2, [spans[2]], STONE, 1.0, n=10, floor=False, tunnel_shade=0.6)
        rng = b.rng
        for sg in (-1, 1):                    # broken piers: high where they meet the standing span
            x0, x1 = (-8.0, -5.75) if sg < 0 else (5.75, 8.0)
            xs = [x0, x0 + 0.75, x0 + 1.5, x1]
            stepped = [deck - 0.44, 4.8 + rng.uniform(0, 0.9), 3.1 + rng.uniform(0, 0.9)]
            if sg > 0:
                stepped = stepped[::-1]
            stepped_wall(b, xs, stepped, -Z2, Z2, -4.0, STONE)
        b.rubble(0.0, 0.0, 5.0, 26, y=-0.2, size=(0.6, 1.5), shade=0.75, ico=5)
        parts = [(-22.5, -8.0), (8.0, 22.5)]
    for (xa, xb) in parts:                                                 # parapets
        for sg in (1, -1):
            z0, z1 = (Z2 - 0.45, Z2) if sg > 0 else (-Z2, -Z2 + 0.45)
            b.box(xa, xb, deck, deck + 1.0, z0, z1, STONE, 0.95)
        b.box(xa, xb, deck - 0.55, deck - 0.25, Z2, Z2 + 0.15, STONE, 0.85)   # string course
        b.box(xa, xb, deck - 0.55, deck - 0.25, -Z2 - 0.15, -Z2, STONE, 0.85)
    for px in (-6.875, 6.875):                                             # cutwaters on the piers
        for sg in (1, -1):
            zb = sg * Z2
            top = 4.2 if not ruined else 2.6
            P = [(px - 1.125, -4, zb), (px + 1.125, -4, zb), (px, -4, zb + sg * 2.0),
                 (px - 1.125, top, zb), (px + 1.125, top, zb), (px, top + 0.8, zb + sg * 0.2)]
            c = (px, 0, zb + sg * 0.6)
            b.face([P[0], P[2], P[5], P[3]], STONE, 0.9, away=c)
            b.face([P[1], P[4], P[5], P[2]], STONE, 0.9, away=c)
            b.face([P[3], P[5], P[4]], STONE, 0.9, away=c)
    return b, (45.0, 7.0), deck + 1.0


def rubble_pile(seed):
    b = Builder(seed, burn=0.7)
    b.rubble(0, 0, 2.6, 26, size=(0.4, 1.2), shade=0.85, ico=5)
    b.rubble(0.4, -0.3, 1.2, 8, y=0.5, size=(0.4, 1.0), shade=0.85)
    return b, (5.5, 5.5), 1.6


# ============================================================ the Front Gate
def front_gate(ruined):
    """Monumental Dwarvish gateway cut into the mountain. Origin = base of the arch
    centre, the gate faces +Z, the rock mass runs back to z = -30."""
    b = Builder(81 + (100 if ruined else 0), burn=1.0 if ruined else 0.0)
    rng = b.rng
    FW, FH, DEPTH = 20.0, 35.0, 16.0           # masonry block half-width, height, depth
    R, SPRING = 5.0, 11.0                      # arch: 10 m wide, crown at 16 m

    def tunnel_dark(p):
        if -DEPTH - 0.1 < p.z < 0.2 and abs(p.x) < R + 0.1 and p.y < SPRING + R + 0.1:
            return 0.15 + 0.85 * max(0.0, 1 + p.z / DEPTH) ** 2
        return 1.0

    b.dark_fn = tunnel_dark
    if ruined:
        b.burn_centre = ((0, 12, 1), 22.0)

    # ---- masonry block with the arched passage (no floor: the channel is cut in later)
    arcade(b, -FW, FW, 0.0, FH, -DEPTH, 0.0, [(0.0, R, SPRING)], GSTONE, 1.0, n=12, floor=False,
           top=True, ends=True)
    back =[(-R, 0.0, -DEPTH), (R, 0.0, -DEPTH)] + [(x, y, -DEPTH) for x, y in arc(0.0, SPRING, R, 12, 0.0, math.pi)]
    b.face(back, GSTONE, 0.12, d=(0, 0, 1))
    # passage floor with the river channel (x 1.5..4.5) running out to the terrace edge
    CH0, CH1, CHY = 1.0, 4.2, -1.3
    b.face([(-R, 0, -DEPTH), (CH0, 0, -DEPTH), (CH0, 0, 0), (-R, 0, 0)], GSTONE, 0.9, d=(0, 1, 0))
    b.face([(CH1, 0, -DEPTH), (R, 0, -DEPTH), (R, 0, 0), (CH1, 0, 0)], GSTONE, 0.9, d=(0, 1, 0))

    # ---- archivolt (projecting voussoir ring) and jamb pilasters
    ring_n = 13
    inner = arc(0.0, SPRING, R, ring_n)
    outer = arc(0.0, SPRING, R + 1.7, ring_n)
    for k in range(ring_n):
        if ruined and k in (5, 6, 9):
            continue                                                   # fallen voussoirs
        z = 0.9 + (0.25 if k % 2 else 0.0)
        a1, a2, o1, o2 = inner[k], inner[k + 1], outer[k], outer[k + 1]
        b.face([(a1[0], a1[1], z), (a2[0], a2[1], z), (o2[0], o2[1], z), (o1[0], o1[1], z)], GSTONE, 0.95, d=(0, 0, 1))
        b.face([(o1[0], o1[1], 0), (o2[0], o2[1], 0), (o2[0], o2[1], z), (o1[0], o1[1], z)], GSTONE, 0.85,
               away=(0, SPRING, z / 2))
        b.face([(a1[0], a1[1], 0), (a2[0], a2[1], 0), (a2[0], a2[1], z), (a1[0], a1[1], z)], GSTONE, 0.8,
               to=(0, SPRING, z / 2))
        for (p, q) in ((a1, o1), (a2, o2)):
            b.face([(p[0], p[1], 0), (q[0], q[1], 0), (q[0], q[1], z), (p[0], p[1], z)], GSTONE, 0.85,
                   away=((a1[0] + a2[0]) / 2, (a1[1] + a2[1]) / 2, 0) if (p is a1) else
                   ((a1[0] + a2[0]) / 2, (a1[1] + a2[1]) / 2, 0))
    for sg in (-1, 1):
        b.box(min(sg * R, sg * (R + 1.7)), max(sg * R, sg * (R + 1.7)), 0, SPRING, 0, 0.9, GSTONE, 0.95)
    # keystone
    if not ruined:
        b.box(-0.9, 0.9, SPRING + R - 0.2, SPRING + R + 2.6, 0, 1.5, GSTONE, 1.0)

    # ---- flanking pillars: stepped, fluted, with corbelled capitals (geometric Dwarvish work)
    for sg in (-1, 1):
        cx = sg * 11.0
        broken = ruined and sg > 0
        b.box(cx - 3.6, cx + 3.6, 0, 2.6, 0, 3.4, GSTONE, 0.9)
        b.box(cx - 3.1, cx + 3.1, 2.6, 3.4, 0, 2.9, GSTONE, 0.95)
        top = 21.0 if not broken else 12.0
        b.box(cx - 0.8, cx + 0.8, 3.4, top, 0, 2.6, GSTONE, 1.0)
        b.box(cx - 2.5, cx - 0.8, 3.4, top - (0 if not broken else 1.3), 0, 2.2, GSTONE, 0.95)
        b.box(cx + 0.8, cx + 2.5, 3.4, top + (0 if not broken else -2.6), 0, 2.2, GSTONE, 0.95)
        for k in range(3):                                             # bands
            y = 7.0 + k * 4.5
            if y < top - 0.5:
                b.box(cx - 2.65, cx + 2.65, y, y + 0.45, 0, 2.35, GSTONE, 0.85)
        if not broken:
            for (y0, y1, hw, dd) in ((21.0, 22.0, 3.0, 2.9), (22.0, 23.2, 3.5, 3.3), (23.2, 24.6, 4.0, 3.7),
                                     (24.6, 25.6, 3.4, 3.1)):
                b.box(cx - hw, cx + hw, y0, y1, 0, dd, GSTONE, 0.95)
            # stylised guardian face: a stepped mask of blocks (abstract, geometric)
            b.box(cx - 1.6, cx + 1.6, 15.5, 19.5, 2.2, 2.9, GSTONE, 0.92)
            b.box(cx - 1.1, cx + 1.1, 16.6, 17.4, 2.9, 3.3, GSTONE, 0.6)
            b.box(cx - 0.35, cx + 0.35, 15.2, 17.0, 2.9, 3.5, GSTONE, 0.95)
        else:
            b.rubble(cx + 2.0, 8.0, 3.6, 14, y=0.0, mat=GSTONE, size=(0.8, 2.0), shade=0.75, ico=3)
            b.obox((cx + 4.5, 1.1, 6.5), (Vector((0.9, 0.1, 0.4)).normalized(), Vector((0, 1, 0)),
                                         Vector((-0.4, 0, 0.9)).normalized()), (3.3, 1.1, 1.6), GSTONE, 0.8)

    # ---- frieze with chevrons, and a stepped cornice
    b.box(-15.0, 15.0, 18.6, 21.2, 0, 0.9, GSTONE, 0.95)
    for k in range(13):
        if ruined and k in (2, 3, 8, 11):
            continue
        x = -12.0 + 2.0 * k
        P = [(x - 0.85, 20.7, 0.9), (x, 19.1, 0.9), (x + 0.85, 20.7, 0.9)]
        Q = [(p[0], p[1], 1.4) for p in P]
        c = (x, 20.2, 1.0)
        b.face(Q, GSTONE, 0.9, d=(0, 0, 1))
        b.face([P[0], P[1], Q[1], Q[0]], GSTONE, 0.8, away=c)
        b.face([P[1], P[2], Q[2], Q[1]], GSTONE, 0.8, away=c)
        b.face([P[2], P[0], Q[0], Q[2]], GSTONE, 0.8, away=c)
    for (y0, y1, dz) in ((FH - 2.4, FH - 1.6, 0.7), (FH - 1.6, FH - 0.6, 1.4), (FH - 0.6, FH, 2.0)):
        if not ruined:
            b.box(-FW - 0.5, FW + 0.5, y0, y1, 0, dz, GSTONE, 0.9)
        else:
            xs = [-FW - 0.5 + k * 2.05 for k in range(21)]
            for k in range(20):
                if rng.random() < 0.6:
                    b.box(xs[k], xs[k + 1], y0, y1 - rng.uniform(0, 0.4), 0, dz, GSTONE, 0.85)

    # ---- terrace, steps and the river channel
    TZ, TW = 16.0, 24.0
    for (x0, x1) in ((-TW, CH0), (CH1, TW)):
        b.box(x0, x1, -4.0, 0.0, 0.0, TZ, GSTONE, 0.95, skip=("nz",))
        for k, (dy, z0) in enumerate(((-0.55, TZ), (-1.1, TZ + 1.1), (-1.65, TZ + 2.2))):
            xa, xb = max(x0, -14.0), min(x1, 14.0)
            if xb > xa:
                b.box(xa, xb, -4.0, dy, z0, z0 + 1.1, GSTONE, 0.9)
    b.box(CH0, CH1, -4.0, CHY, -DEPTH, TZ, GSTONE, 0.55, skip=("nz",))                 # channel bed
    for sg in (-1, 1):                                                                 # terrace side walls
        x = sg * TW
        b.box(x - (0.8 if sg > 0 else 0), x + (0 if sg > 0 else 0.8), 0.0, 1.1, 0.0, TZ, GSTONE, 0.9)

    # ---- the mountain: a rock mass with a recess for the masonry block
    GX, GY = 30, 20
    X0, X1, Y0, Y1 = -40.0, 40.0, -4.0, 50.0
    ZB = -30.0

    def front_z(x, y):
        n = (noise.noise(Vector((x * 0.05, y * 0.05, 3.3))) * 5.0
             + noise.noise(Vector((x * 0.16, y * 0.035, 9.1))) * 3.0          # vertical buttresses
             + noise.noise(Vector((x * 0.3, y * 0.3, 1.7))) * 0.9)
        z = 3.0 + n - max(0.0, y - 26.0) * 0.55 - abs(x) * 0.08 - max(0.0, abs(x) - 24.0) ** 2 * 0.06   # flanks curve back
        if abs(x) < FW + 1.0 and y < FH + 1.5:
            z = -DEPTH - 0.6                                    # carved recess, hidden behind the masonry
        return z

    def top_y(x, z):
        return Y1 + noise.noise(Vector((x * 0.05, z * 0.05, 7.7))) * 4.0 + (z - ZB) * -0.12

    grid = [[(X0 + (X1 - X0) * i / GX, Y0 + (Y1 - Y0) * j / GY) for i in range(GX + 1)] for j in range(GY + 1)]
    F = [[(x, y, front_z(x, y)) for (x, y) in row] for row in grid]
    for j in range(GY):
        for i in range(GX):
            P = [F[j][i], F[j][i + 1], F[j + 1][i + 1], F[j + 1][i]]
            P = [(p[0], min(p[1], top_y(p[0], p[2])), p[2]) for p in P]
            b.face(P, ROCK, 1.0, d=(0, 0, 1))
    # top surface from the front edge back to the buried back
    TZN = 8
    for i in range(GX):
        for k in range(TZN):
            xa, xb = grid[0][i][0], grid[0][i + 1][0]
            za0 = F[GY][i][2] + (ZB - F[GY][i][2]) * k / TZN
            za1 = F[GY][i][2] + (ZB - F[GY][i][2]) * (k + 1) / TZN
            zb0 = F[GY][i + 1][2] + (ZB - F[GY][i + 1][2]) * k / TZN
            zb1 = F[GY][i + 1][2] + (ZB - F[GY][i + 1][2]) * (k + 1) / TZN
            P = [(xa, top_y(xa, za0), za0), (xb, top_y(xb, zb0), zb0), (xb, top_y(xb, zb1), zb1), (xa, top_y(xa, za1), za1)]
            b.face(P, ROCK, 0.95, d=(0, 1, 0))
    # sides (buried in practice, but closed so the model is watertight from any view)
    for sgn, col in ((-1, 0), (1, GX)):
        x = grid[0][col][0]
        for j in range(GY):
            ya, yb = grid[j][col][1], grid[j + 1][col][1]
            za, zb = F[j][col][2], F[j + 1][col][2]
            b.face([(x, ya, za), (x, yb, zb), (x, min(yb, top_y(x, ZB)), ZB), (x, ya, ZB)], ROCK, 0.8, d=(sgn, 0, 0))
    if ruined:
        b.rubble(-6.0, 9.0, 6.0, 30, y=0.0, mat=GSTONE, size=(0.5, 1.8), shade=0.7, ico=6)
        b.rubble(7.5, 4.0, 3.0, 12, y=0.0, mat=GSTONE, size=(0.5, 1.4), shade=0.7, ico=2)
        b.rubble(-1.5, -6.0, 2.5, 8, y=0.0, mat=GSTONE, size=(0.5, 1.2), shade=0.4)
        for k in range(4):                                                    # splintered arch edge
            a = math.radians(rng.uniform(30, 150))
            p = (R * math.cos(a) * 0.98, SPRING + R * math.sin(a) * 0.98 - 0.3, 0.6)
            b.obox(p, (Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0)), Vector((0, 0, 1))),
                   (0.5, 0.9, 0.6), GSTONE, 0.5)
    return b, (80.0, 46.0), 54.0


# ============================================================ catalogue + export
CATALOG = [
    ("dale-house-a", "house", lambda r: house(HOUSES["dale-house-a"], r),
     "Stone ground floor with a jettied timber upper storey."),
    ("dale-house-b", "house", lambda r: house(HOUSES["dale-house-b"], r), "Narrow two-storey stone house, steep slate roof."),
    ("dale-house-c", "house", lambda r: house(HOUSES["dale-house-c"], r),
     "Large merchant's house with a timber gable floor and a stair turret."),
    ("dale-hall", "hall", hall, "Buttressed hall of the Lord of Dale, arched windows, ridge lantern."),
    ("tower-round", "tower", tower_round, "Round town tower with a conical slate roof."),
    ("tower-watch", "tower", tower_watch, "Square crenellated watchtower (spurs of Erebor, Ravenhill)."),
    ("wall-segment", "wall", wall_segment, "20 m of town wall along X; ends tile seamlessly."),
    ("wall-gate", "gate", wall_gate, "Gatehouse; its X ends meet wall segments (passage along Z)."),
    ("bridge", "bridge", bridge, "Three-arch stone bridge along X, deck at 7.2 m."),
    ("front-gate", "landmark", front_gate,
     "The Front Gate of Erebor: arch, pillars, terrace and the River Running's channel (x 1.0..4.2, bed -1.3 m)."),
]


def export_glb(obj, path, image_format):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    op = bpy.ops.export_scene.gltf
    avail = set(op.get_rna_type().properties.keys())
    want = {
        "filepath": path, "export_format": "GLB", "use_selection": True, "export_yup": True,
        "export_apply": True, "export_materials": "EXPORT", "export_normals": True,
        "export_texcoords": True, "export_tangents": False, "export_vertex_color": "MATERIAL",
        "export_colors": True, "export_all_vertex_colors": False, "export_image_format": image_format,
        "export_extras": False, "export_cameras": False, "export_lights": False, "export_animations": False,
        "export_skins": False, "export_morph": False,
    }
    op(**{k: v for k, v in want.items() if k in avail})


def check_glb(path):
    with open(path, "rb") as f:
        data = f.read()
    assert data[:4] == b"glTF", path
    jlen = int.from_bytes(data[12:16], "little")
    js = json.loads(data[20:20 + jlen])
    return {"materials": [m.get("name") for m in js.get("materials", [])],
            "images": len(js.get("images", [])),
            "color0": any("COLOR_0" in p["attributes"] for m in js["meshes"] for p in m["primitives"]),
            "bytes": len(data)}


# ============================================================ preview
def _rewire_vertex_colours(obj):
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
        attr = nt.nodes.new("ShaderNodeVertexColor")
        attr.layer_name = name
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
        mix.inputs[0].default_value = 1.0
        if src is not None:
            nt.links.new(src, mix.inputs[6])
        else:
            mix.inputs[6].default_value = tuple(sock.default_value)
        nt.links.new(attr.outputs["Color"], mix.inputs[7])
        nt.links.new(mix.outputs[2], sock)


def _scene_setup(cam_loc, cam_rot, lens, out_png, res=(1600, 800), samples=40):
    scene = bpy.context.scene
    bpy.ops.mesh.primitive_plane_add(size=600, location=(0, 0, -0.02))
    ground = bpy.context.active_object
    gm = bpy.data.materials.new("ground")
    try:
        gm.use_nodes = True
    except Exception:
        pass
    gb = next(n for n in gm.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    gb.inputs["Base Color"].default_value = (0.16, 0.21, 0.09, 1)
    gb.inputs["Roughness"].default_value = 1.0
    ground.data.materials.append(gm)
    sd = bpy.data.lights.new("sun", type="SUN")
    sd.energy = 4.5
    sd.angle = math.radians(2.5)
    sun = bpy.data.objects.new("sun", sd)
    sun.rotation_euler = (math.radians(52), math.radians(8), math.radians(-38))
    scene.collection.objects.link(sun)
    world = bpy.data.worlds.new("sky")
    scene.world = world
    try:
        world.use_nodes = True
    except Exception:
        pass
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (0.42, 0.58, 0.78, 1)
    bg.inputs["Strength"].default_value = 0.85
    cd = bpy.data.cameras.new("cam")
    cd.lens = lens
    cd.clip_end = 2000
    cam = bpy.data.objects.new("cam", cd)
    cam.location = cam_loc
    cam.rotation_euler = cam_rot
    scene.collection.objects.link(cam)
    scene.camera = cam
    try:
        scene.render.engine = "BLENDER_EEVEE"
    except Exception:
        scene.render.engine = "CYCLES"
    if scene.render.engine == "CYCLES":
        scene.cycles.samples = samples
        scene.cycles.use_denoising = True
    else:
        try:
            scene.eevee.taa_render_samples = 32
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
    except Exception as e:                       # EEVEE unavailable headless -> Cycles
        print(f"[arch] EEVEE render failed ({e}); using Cycles")
        scene.render.engine = "CYCLES"
        scene.cycles.samples = samples
        scene.cycles.use_denoising = True
        bpy.ops.render.render(write_still=True)


def _clear():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)


def _import(path, loc, rot_z=0.0):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    for o in set(bpy.data.objects) - before:
        if o.parent is None:
            o.location = Vector(loc) + o.location
            o.rotation_euler.z += rot_z
        if o.type == "MESH":
            _rewire_vertex_colours(o)


def preview(out_dir, png):
    base, ext = os.path.splitext(png)
    layout = [("dale-house-a", (-34, 0)), ("dale-house-b", (-22, 2)), ("dale-house-c", (-8, 0)),
              ("dale-hall", (12, 4)), ("tower-round", (32, 2)), ("tower-watch", (44, 2)),
              ("wall-segment", (-30, -26)), ("wall-gate", (-12.6, -26)), ("wall-segment", (4.8, -26)),
              ("bridge", (36, -26)), ("rubble-a", (-44, -10))]
    for state, suffix in (("intact", ""), ("ruined", "-ruin")):
        _clear()
        for mid, (x, y) in layout:
            name = mid if mid.startswith("rubble") else mid + suffix
            _import(os.path.join(out_dir, name + ".glb"), (x, y, 0))
        _scene_setup((4, -112, 58), (math.radians(64), 0, 0), 36, f"{base}-{state}{ext}")
    _clear()
    _import(os.path.join(out_dir, "front-gate.glb"), (-48, 0, 0))
    _import(os.path.join(out_dir, "front-gate-ruin.glb"), (48, 0, 0))
    _scene_setup((0, -150, 40), (math.radians(80), 0, 0), 38, f"{base}-frontgate{ext}")


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--preview", default=None)
    ap.add_argument("--tex", type=int, default=512, help="texture size (<= 1024)")
    ap.add_argument("--image-format", default="AUTO", choices=["AUTO", "JPEG", "WEBP"],
                    help="AUTO keeps PNG; WEBP/JPEG make much smaller files")
    a = ap.parse_args(argv)
    out = os.path.abspath(a.out)
    os.makedirs(out, exist_ok=True)
    _clear()
    random.seed(1)
    np.random.seed(1)
    mats = build_materials(min(a.tex, 1024))
    entries, report = [], []
    jobs = []
    for mid, kind, fn, note in CATALOG:
        jobs.append((mid, kind, fn, note, False))
        jobs.append((mid + "-ruin", kind, fn, note, True))
    for mid, kind, fn, note, ruined in jobs:
        b, fp, h = fn(ruined)
        obj = b.finish(mid, mats)
        path = os.path.join(out, mid + ".glb")
        export_glb(obj, path, a.image_format)
        tris = sum(len(p.vertices) - 2 for p in obj.data.polygons)
        info = check_glb(path)
        base_id = mid[:-5] if ruined else mid
        entries.append({"id": mid, "file": mid + ".glb", "kind": kind, "footprint_m": [round(fp[0], 1), round(fp[1], 1)],
                        "height_m": round(h, 1), "state": "ruined" if ruined else "intact",
                        "pair": base_id if ruined else base_id + "-ruin", "triangles": tris,
                        "notes": note + (" Burnt by Smaug: roofless, scorched, rubble." if ruined else "")})
        report.append((mid, tris, info))
        bpy.data.objects.remove(obj, do_unlink=True)
    for mid, seed in (("rubble-a", 91), ("rubble-b", 92)):
        b, fp, h = rubble_pile(seed)
        obj = b.finish(mid, mats)
        path = os.path.join(out, mid + ".glb")
        export_glb(obj, path, a.image_format)
        tris = sum(len(p.vertices) - 2 for p in obj.data.polygons)
        entries.append({"id": mid, "file": mid + ".glb", "kind": "rubble", "footprint_m": list(fp), "height_m": h,
                        "state": "ruined", "pair": None, "triangles": tris, "notes": "Pile of fallen dressed stone."})
        report.append((mid, tris, check_glb(path)))
        bpy.data.objects.remove(obj, do_unlink=True)
    with open(os.path.join(out, "catalog.json"), "w", encoding="utf-8") as f:
        json.dump(entries, f, indent=1)
    for mid, tris, info in report:
        print(f"[arch] {mid:22s} {tris:6d} tris  mats={info['materials']} images={info['images']} "
              f"color0={info['color0']} {info['bytes'] / 1e6:.2f} MB")
    if a.preview:
        preview(out, os.path.abspath(a.preview))
        print(f"[arch] previews -> {a.preview}")


if __name__ == "__main__":
    main()
