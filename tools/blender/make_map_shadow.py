"""Ardacarta map-scale models: dwarves, the Shadow, ruins and landmarks for the atlas.

Run headless:
  "C:\\Program Files\\Blender Foundation\\Blender 5.3\\blender.exe" -b --factory-startup \\
      -P tools/blender/make_map_shadow.py -- --out client/src/assets/models/map/shadow --preview <dir>

Pieces are built at REAL scale in metres (the atlas client enlarges them ~6-10x so
they read as campaign-map miniatures). Conventions (glTF side): +Y up, origin at the
ground centre, front facing +Z, a foundation reaching 10 m below y=0. One mesh per
file, at most 4 materials, textures generated with numpy and embedded as WebP.

Every design is original and drawn from Tolkien's text only (chapters cited in the
catalog notes); nothing is copied from films, games or paintings.

Reuses the Builder / texture helpers of make_architecture.py.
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
import make_architecture as A  # noqa: E402

TAU = math.tau
FOUND = -10.0           # foundation depth


# ============================================================ textures (numpy)
def _n(size, cells, rng, octaves=4, p=0.5, aspect=(1, 1)):
    return A.tile_noise(size, cells, rng, octaves, p, aspect)


def tex_iron(s, seed):
    rng = np.random.default_rng(seed)
    base = np.array([0.15, 0.145, 0.14], np.float32)
    n1, n2 = _n(s, 6, rng, 5, 0.55), _n(s, 30, rng, 3)
    streak = _n(s, 4, rng, 4, 0.5, aspect=(1, 10))
    col = base * (0.8 + 0.4 * n1)[..., None]
    rust = np.clip((streak - 0.55) / 0.25, 0, 1)[..., None] * 0.55
    col = col * (1 - rust) + np.array([0.33, 0.17, 0.09], np.float32) * rust
    plates = 4
    pw = s // plates
    xs = np.arange(s)
    seam = ((xs % pw) < 3)
    h = np.ones((s, s), np.float32) * 0.8 + 0.15 * n2
    h[:, seam] = 0.2
    h[seam, :] = 0.2
    col[:, seam] *= 0.55
    col[seam, :] *= 0.55
    # rivets
    rv = ((xs % (pw // 4)) == pw // 8)
    rr = rv[:, None] & ((xs % pw) < 10)[None, :]
    h[rr] = 1.0
    return np.clip(col, 0, 1), A.normal_from_height(h, 3.0)


def tex_obsidian(s, seed):
    rng = np.random.default_rng(seed)
    facets = _n(s, 2, rng, 3, 0.5, aspect=(10, 1))
    fine = _n(s, 40, rng, 2)
    veins = np.clip((np.abs(_n(s, 5, rng, 4, 0.5) * 2 - 1) - 0.94) / 0.06, 0, 1)
    base = np.array([0.035, 0.038, 0.045], np.float32)
    col = base * (0.75 + 0.6 * facets)[..., None] + veins[..., None] * np.array([0.10, 0.11, 0.13], np.float32)
    h = facets * 0.6 + fine * 0.1
    return np.clip(col, 0, 1), A.normal_from_height(h.astype(np.float32), 2.0)


def tex_ash(s, seed, dark=False):
    rng = np.random.default_rng(seed)
    n1, n2 = _n(s, 5, rng, 6, 0.55), _n(s, 18, rng, 4)
    streak = _n(s, 3, rng, 4, 0.5, aspect=(1, 6))
    # (dark: the ground of Gorgoroth about these pieces is black cinder, and a pale piece on it reads as a plaster cast)
    base = np.array([0.075, 0.07, 0.068] if dark else [0.12, 0.11, 0.102], np.float32)
    ash = np.array([0.22, 0.21, 0.198], np.float32)
    a = np.clip((n2 * 0.6 + streak * 0.6 - 0.62) / 0.3, 0, 1)[..., None] * (0.35 if dark else 0.6)
    col = base * (0.75 + 0.5 * n1)[..., None]
    col = col * (1 - a) + ash * a
    h = n1 * 0.8 + n2 * 0.3
    return np.clip(col, 0, 1), A.normal_from_height(h.astype(np.float32), 3.5)


def tex_lava(s, seed):
    rng = np.random.default_rng(seed)
    c1 = np.abs(_n(s, 6, rng, 4, 0.5) * 2 - 1)
    c2 = np.abs(_n(s, 13, rng, 3, 0.5) * 2 - 1)
    crack = np.clip(1 - np.minimum(c1 * 9, c2 * 6), 0, 1) ** 1.5
    heat = _n(s, 3, rng, 3)
    hot = np.array([1.0, 0.62, 0.16], np.float32)
    white = np.array([1.0, 0.86, 0.45], np.float32)
    crust = np.array([0.09, 0.05, 0.035], np.float32)
    glow = hot * (1 - crack[..., None] * 0.4) + white * (crack[..., None] * 0.4)
    m = np.clip(crack * 0.85 + heat * 0.55, 0, 1)[..., None]
    col = crust * (1 - m) + glow * m
    return np.clip(col, 0, 1), None


def tex_heath(s, seed):
    rng = np.random.default_rng(seed)
    n1, n2, n3 = _n(s, 4, rng, 6, 0.55), _n(s, 16, rng, 4), _n(s, 48, rng, 2)
    g = np.array([0.30, 0.34, 0.17], np.float32)
    b = np.array([0.42, 0.37, 0.24], np.float32)
    col = g * (1 - n1[..., None]) + b * n1[..., None]
    col *= (0.82 + 0.3 * n2)[..., None] * (0.92 + 0.15 * n3)[..., None]
    return np.clip(col, 0, 1), A.normal_from_height((n2 * 0.6 + n3 * 0.4).astype(np.float32), 2.0)


def tex_flat(s, seed, colour, var=0.12, cells=8):
    rng = np.random.default_rng(seed)
    n1, n2 = _n(s, cells, rng, 5, 0.55), _n(s, cells * 5, rng, 3)
    col = np.array(colour, np.float32) * (1 - var + 2 * var * (0.7 * n1 + 0.3 * n2))[..., None]
    return np.clip(col, 0, 1), A.normal_from_height((n1 * 0.5 + n2 * 0.5).astype(np.float32), 1.5)


def tex_snow(s, seed):
    rng = np.random.default_rng(seed)
    n1, n2 = _n(s, 6, rng, 5, 0.55), _n(s, 30, rng, 3)
    col = np.array([0.86, 0.88, 0.92], np.float32) * (0.92 + 0.1 * n1)[..., None]
    return np.clip(col, 0, 1), A.normal_from_height((n1 * 0.7 + n2 * 0.3).astype(np.float32), 1.5)


def tex_wood(s, seed, tint=(0.16, 0.11, 0.08)):
    col, nrm = A.timber(s, seed)
    col = col * (np.array(tint, np.float32) / np.array([0.36, 0.26, 0.17], np.float32))
    return np.clip(col, 0, 1), nrm


# ============================================================ materials
def make_mat(name, rgb, nrm, rough, scale, metal=0.0, nstr=1.0, emit=None, estr=0.0):
    img = A.make_image(name, rgb)
    nimg = A.make_image(name + "_n", nrm, True) if nrm is not None else None
    m = A.textured_material(name, img, nimg, rough, nstr)
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Metallic"].default_value = metal
    if emit is not None:
        if emit == "tex":
            tex = next(n for n in nt.nodes if n.type == "TEX_IMAGE" and n.image == img)
            nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
        else:
            bsdf.inputs["Emission Color"].default_value = (*emit, 1.0)
        bsdf.inputs["Emission Strength"].default_value = estr
    return A.Mat(m, scale)


def build_materials(s):
    M = {}

    def ash(*a, **k):
        return tex_ash(*a, **k)
    M["shadow_basalt"] = make_mat("shadow_basalt", *A.ashlar(s, 6, 1101, (0.135, 0.13, 0.125), 3, (1.2, 2.4)), 0.78, 26.0)
    M["shadow_iron"] = make_mat("shadow_iron", *tex_iron(s, 1102), 0.42, 20.0, metal=0.85)
    M["orthanc_black"] = make_mat("orthanc_black", *tex_obsidian(s, 1103), 0.16, 40.0, metal=0.15, nstr=0.6)
    M["isengard_rock"] = make_mat("isengard_rock", *(lambda c, n: (c * 0.52, n))(*A.rock(s, 1104)), 0.88, 36.0, nstr=1.5)
    M["pavement"] = make_mat("pavement", *A.ashlar(s, 10, 1105, (0.36, 0.355, 0.35), 3, (1.0, 1.6)), 0.84, 24.0)
    M["ash_rock"] = make_mat("ash_rock", *ash(s, 1106), 0.93, 45.0, nstr=1.4)
    M["dark_rock"] = make_mat("dark_rock", *ash(s, 1107, dark=True), 0.86, 40.0, nstr=1.5)
    M["lava_glow"] = make_mat("lava_glow", *tex_lava(s, 1108), 0.55, 110.0, emit="tex", estr=6.0)
    M["eye_glow"] = make_mat("eye_glow", *tex_flat(s, 1109, (0.9, 0.35, 0.12), 0.25), 0.5, 10.0,
                             emit=(1.0, 0.36, 0.1), estr=3.0)
    M["morgul_stone"] = make_mat("morgul_stone", *A.ashlar(s, 7, 1110, (0.47, 0.51, 0.48), 3), 0.8, 22.0)
    M["morgul_glow"] = make_mat("morgul_glow", *tex_flat(s, 1111, (0.6, 0.95, 0.7), 0.15), 0.5, 10.0,
                                emit=(0.55, 1.0, 0.65), estr=2.5)
    M["mountain_rock"] = make_mat("mountain_rock", *(lambda c, n: (c * np.array([0.7, 0.69, 0.68], np.float32), n))(*A.rock(s, 1112)), 0.9, 34.0, nstr=1.5)
    M["dwarf_stone"] = make_mat("dwarf_stone", *A.ashlar(s, 5, 1113, (0.58, 0.55, 0.5), 3, (1.6, 3.4)), 0.8, 18.0)
    M["ruin_stone"] = make_mat("ruin_stone", *A.ashlar(s, 7, 1114, (0.66, 0.64, 0.6), 3), 0.86, 16.0)
    M["argonath_stone"] = make_mat("argonath_stone", *(lambda c, n: (c * np.array([0.92, 0.93, 0.9], np.float32), n))(
        *A.rock(s, 1115)), 0.88, 26.0, nstr=1.0)
    M["water"] = make_mat("water", *tex_flat(s, 1116, (0.05, 0.11, 0.14), 0.08), 0.06, 60.0, nstr=0.2)
    M["grass_heath"] = make_mat("grass_heath", *tex_heath(s, 1117), 0.95, 60.0)
    M["snow"] = make_mat("snow", *tex_snow(s, 1118), 0.5, 60.0)
    M["holly"] = make_mat("holly", *tex_flat(s, 1119, (0.07, 0.17, 0.08), 0.25, 14), 0.7, 8.0)
    M["fire_glow"] = make_mat("fire_glow", *tex_flat(s, 1120, (1.0, 0.5, 0.12), 0.2), 0.5, 8.0,
                              emit=(1.0, 0.45, 0.1), estr=5.0)
    M["smoke"] = make_mat("smoke", *tex_flat(s, 1121, (0.35, 0.34, 0.34), 0.18), 1.0, 30.0)
    M["wood_dark"] = make_mat("wood_dark", *tex_wood(s, 1122), 0.8, 8.0)
    M["sail_black"] = make_mat("sail_black", *tex_flat(s, 1123, (0.085, 0.08, 0.085), 0.2, 20), 0.9, 12.0)
    M["corsair_stone"] = make_mat("corsair_stone", *A.ashlar(s, 7, 1124, (0.7, 0.6, 0.45), 3), 0.84, 18.0)
    M["hide"] = make_mat("hide", *tex_flat(s, 1125, (0.29, 0.21, 0.15), 0.2, 10), 0.92, 10.0)
    M["roof_dark"] = make_mat("roof_dark", *A.slate(s, 1126), 0.7, 14.0)
    # C2 (the Erebor set): CC0 photo-scanned sets from textures/ground (sources in its catalog.json),
    # re-toned with make_map_free.cc0, plus a neutral paint and light stone / roof slate that take
    # vertex tints. Appended last and used only by the C2 pieces, so older pieces are unchanged.
    from make_map_free import cc0, paint as _paint

    def photo(tid, tone, fallback, contrast=1.0, sat=0.35):
        return cc0(tid, s, tone, contrast, sat) or fallback
    rk = A.rock(s, 1127)
    M["erebor_rock"] = make_mat("erebor_rock", *photo("rock-granite", (0.55, 0.5, 0.45), (rk[0] * 1.2, rk[1]), 1.2),
                                0.9, 38.0, nstr=1.3)
    M["erebor_scree"] = make_mat("erebor_scree", *photo("scree", (0.47, 0.45, 0.41), (rk[0], rk[1]), 0.8), 0.95, 64.0)
    M["map_heath"] = make_mat("map_heath", *photo("grass-dry", (0.44, 0.43, 0.27), tex_heath(s, 1128), 0.9, 0.45),
                              0.96, 28.0)
    M["map_grass"] = make_mat("map_grass", *photo("grass-lush", (0.4, 0.5, 0.24), tex_heath(s, 1129), 0.85, 0.5),
                              0.97, 30.0)
    M["dale_ash"] = make_mat("dale_ash", *photo("ash", (0.3, 0.28, 0.26), tex_ash(s, 1130), 0.5, 0.2), 0.95, 58.0)
    M["map_paint"] = make_mat("map_paint", *_paint(s, 1131), 0.8, 24.0, nstr=0.5)
    M["dale_stone"] = make_mat("dale_stone", *A.ashlar(s, 7, 1132, (0.8, 0.76, 0.68), 3, (1.3, 2.6)), 0.84, 9.0)
    sl = A.slate(s, 1133)
    M["dale_roof"] = make_mat("dale_roof", np.clip(sl[0] * 2.3, 0, 1), sl[1], 0.66, 7.0)
    M["ithil_glow"] = make_mat("ithil_glow", *tex_flat(s, 1134, (0.86, 0.9, 0.98), 0.1), 0.5, 10.0,
                               emit=(0.8, 0.86, 1.0), estr=2.0)
    return M


# ============================================================ geometry helpers
def ngon(cx, cz, r, n, a0=0.0, rz=None, jitter=0.0, rng=None):
    rz = r if rz is None else rz
    pts = []
    for i in range(n):
        a = a0 + TAU * i / n
        j = 1.0 + (rng.uniform(-jitter, jitter) if (rng and jitter) else 0.0)
        pts.append((cx + r * j * math.cos(a), cz + rz * j * math.sin(a)))
    return pts


def centroid(poly):
    return (sum(p[0] for p in poly) / len(poly), sum(p[1] for p in poly) / len(poly))


def prism(b, poly, y0, y1, mat, shade=1.0, top=True, bottom=False, poly_top=None, top_mat=None, top_shade=None):
    pt = poly_top or poly
    n = len(poly)
    c = centroid(poly)
    for i in range(n):
        a, bb = poly[i], poly[(i + 1) % n]
        at, bt = pt[i], pt[(i + 1) % n]
        out = ((a[0] + bb[0]) / 2 - c[0], 0.0, (a[1] + bb[1]) / 2 - c[1])
        b.face([(a[0], y0, a[1]), (bb[0], y0, bb[1]), (bt[0], y1, bt[1]), (at[0], y1, at[1])], mat, shade, d=out)
    if top:
        b.face([(p[0], y1, p[1]) for p in pt], top_mat or mat, shade if top_shade is None else top_shade, d=(0, 1, 0))
    if bottom:
        b.face([(p[0], y0, p[1]) for p in poly], mat, shade, d=(0, -1, 0))


def pyramid(b, poly, y0, apex, mat, shade=1.0):
    c = centroid(poly)
    n = len(poly)
    for i in range(n):
        a, bb = poly[i], poly[(i + 1) % n]
        out = ((a[0] + bb[0]) / 2 - c[0], 0.3, (a[1] + bb[1]) / 2 - c[1])
        b.face([(a[0], y0, a[1]), (bb[0], y0, bb[1]), apex], mat, shade, d=out)


def spike(b, x, y, z, r, h, mat, n=4, lean=(0.0, 0.0), shade=1.0, a0=0.0):
    pyramid(b, ngon(x, z, r, n, a0), y, (x + lean[0], y + h, z + lean[1]), mat, shade)


def tube(b, p0, p1, r0, r1, n, mat, shade=1.0, caps=True):
    p0, p1 = Vector(p0), Vector(p1)
    ax = (p1 - p0)
    L = ax.length
    if L < 1e-6:
        return
    ax.normalize()
    ref = Vector((0, 1, 0)) if abs(ax.y) < 0.9 else Vector((1, 0, 0))
    u = ax.cross(ref).normalized()
    v = ax.cross(u).normalized()
    R0 = [p0 + (u * math.cos(TAU * i / n) + v * math.sin(TAU * i / n)) * r0 for i in range(n)]
    R1 = [p1 + (u * math.cos(TAU * i / n) + v * math.sin(TAU * i / n)) * r1 for i in range(n)]
    mid = (p0 + p1) / 2
    for i in range(n):
        j = (i + 1) % n
        b.face([R0[i], R0[j], R1[j], R1[i]], mat, shade, away=mid)
    if caps:
        b.face(R0, mat, shade, d=-ax)
        b.face(R1, mat, shade, d=ax)


def obox(b, c, size, mat, shade=1.0, yaw=0.0, pitch=0.0, roll=0.0):
    """Box centred at c with size (sx, sy, sz), rotated yaw (about Y), then pitch/roll."""
    cy, sy_ = math.cos(yaw), math.sin(yaw)
    ax = Vector((cy, 0, -sy_))
    az = Vector((sy_, 0, cy))
    ay = Vector((0, 1, 0))
    if pitch:
        ay, az = (ay * math.cos(pitch) + az * math.sin(pitch)), (az * math.cos(pitch) - ay * math.sin(pitch))
    if roll:
        ax, ay = (ax * math.cos(roll) + ay * math.sin(roll)), (ay * math.cos(roll) - ax * math.sin(roll))
    b.obox(c, (ax, ay, az), (size[0] / 2, size[1] / 2, size[2] / 2), mat, shade)


def offset_poly(poly, d):
    """Offset a convex-ish polygon outward by d (negative = inward) with mitred corners."""
    m = len(poly)
    c = centroid(poly)
    out = []
    for i in range(m):
        p0, p1, p2 = Vector(poly[i - 1]), Vector(poly[i]), Vector(poly[(i + 1) % m])
        e1, e2 = (p1 - p0).normalized(), (p2 - p1).normalized()
        n1, n2 = Vector((e1.y, -e1.x)), Vector((e2.y, -e2.x))
        if n1.dot(p1 - Vector(c)) < 0:
            n1, n2 = -n1, -n2
        mt = (n1 + n2).normalized()
        k = d / max(mt.dot(n1), 0.35)
        q = p1 + mt * k
        out.append((q.x, q.y))
    return out


def curtain(b, poly, thick, y0, y1, mat, merlon=None, heights=None, shade=1.0, seg=None):
    """Thick wall along a closed footprint (centreline poly). heights: fn(s, x, z) for
    broken ruins (uses make_architecture.ring_wall); merlon=(w, h) adds battlements."""
    if heights is not None:
        A.ring_wall(b, poly, thick, y0, heights, mat, seg=seg or thick * 2.5, shade=shade)
        return
    outer, inner = offset_poly(poly, thick / 2), offset_poly(poly, -thick / 2)
    n = len(poly)
    c = centroid(poly)
    for i in range(n):
        j = (i + 1) % n
        Oa, Ob, Ia, Ib = outer[i], outer[j], inner[i], inner[j]
        out = ((Oa[0] + Ob[0]) / 2 - c[0], 0, (Oa[1] + Ob[1]) / 2 - c[1])
        b.face([(Oa[0], y0, Oa[1]), (Ob[0], y0, Ob[1]), (Ob[0], y1, Ob[1]), (Oa[0], y1, Oa[1])], mat, shade, d=out)
        b.face([(Ia[0], y0, Ia[1]), (Ib[0], y0, Ib[1]), (Ib[0], y1, Ib[1]), (Ia[0], y1, Ia[1])], mat, shade * 0.8,
               d=(-out[0], 0, -out[2]))
        b.face([(Oa[0], y1, Oa[1]), (Ob[0], y1, Ob[1]), (Ib[0], y1, Ib[1]), (Ia[0], y1, Ia[1])], mat, shade, d=(0, 1, 0))
        if merlon:
            mw, mh = merlon
            e = Vector(Ob) - Vector(Oa)
            L = e.length
            k = max(1, int(L / (mw * 2)))
            yaw = math.atan2(-e.y, e.x)
            for q in range(k):
                t = (q + 0.5) / k
                px = Oa[0] + (Ob[0] - Oa[0]) * t
                pz = Oa[1] + (Ob[1] - Oa[1]) * t
                nx, nz = out[0], out[2]
                ln = math.hypot(nx, nz) or 1
                px -= nx / ln * mw * 0.35
                pz -= nz / ln * mw * 0.35
                obox(b, (px, y1 + mh / 2, pz), (mw, mh, mw * 0.7), mat, shade, yaw=yaw)


def grid_field(b, x0, x1, z0, z1, nx, nz, hfn, matfn, skirt=FOUND, shade_fn=None, sides=("n", "s", "e", "w")):
    """Heightfield over a rectangle with a skirt down to the foundation."""
    xs = [x0 + (x1 - x0) * i / nx for i in range(nx + 1)]
    zs = [z0 + (z1 - z0) * j / nz for j in range(nz + 1)]
    P = [[Vector((x, hfn(x, z), z)) for x in xs] for z in zs]
    for j in range(nz):
        for i in range(nx):
            q = [P[j][i], P[j + 1][i], P[j + 1][i + 1], P[j][i + 1]]
            n = A.newell(q)
            if n.y < 0:
                n = -n
            cen = sum(q, Vector()) / 4
            mat = matfn(cen, n.normalized())
            sh = shade_fn(cen, n.normalized()) if shade_fn else 1.0
            b.face(q, mat, sh, d=(0, 1, 0) if n.normalized().y > 0.2 else n)
    cen = Vector(((x0 + x1) / 2, 0, (z0 + z1) / 2))
    edges = {"n": [P[0][i] for i in range(nx + 1)], "s": [P[nz][i] for i in range(nx + 1)],
             "w": [P[j][0] for j in range(nz + 1)], "e": [P[j][nx] for j in range(nz + 1)]}
    for k in sides:
        e = edges[k]
        for a, c in zip(e[:-1], e[1:]):
            b.face([a, c, Vector((c.x, skirt, c.z)), Vector((a.x, skirt, a.z))], matfn(a, Vector((0, 0, 1))), 0.7,
                   away=cen)
    return P


def polar_field(b, cx, cz, radii, na, hfn, matfn, skirt=FOUND, shade_fn=None, a0=0.0, centre_h=None, skip_flat=False,
                inner_r=None, jitter=None, tris=False):
    """Heightfield on rings of given radii (radii[0] may be 0 -> fan). skip_flat: faces flush with the ground
    (all corners below 0.05) are left to the map's own land. inner_r: steep faces nearer the centre than this
    face inward (a ring-wall's inner cliff), not outward. jitter(r) -> a fraction of a segment by which the
    ring's vertices wander round (0: none), and tris: each quad as two triangles with alternating diagonals, so a
    long slope reads as crags, not as a fan of stripes."""
    rings = []
    for i_r, r in enumerate(radii):
        ring = []
        jit = jitter(r) if jitter else 0.0
        for j in range(na):
            a = a0 + TAU * (j + (jit * math.sin(j * 12.9898 + i_r * 78.233) * 1.0 if jit else 0.0)) / na
            ring.append(Vector((cx + r * math.cos(a), hfn(r, a), cz + r * math.sin(a))))
        rings.append(ring)
    cen0 = Vector((cx, 0, cz))

    def put(q):
        if skip_flat and max(v.y for v in q) < 0.05:
            return
        n = A.newell(q)
        c = sum(q, Vector()) / len(q)
        nn = n.normalized() if n.length > 1e-9 else Vector((0, 1, 0))
        if nn.y < 0:
            nn = -nn
        mat = matfn(c, nn)
        sh = shade_fn(c, nn) if shade_fn else 1.0
        out = c - cen0
        if inner_r is not None and math.hypot(out.x, out.z) < inner_r:
            out = -out
        b.face(q, mat, sh, d=(0, 1, 0) if nn.y > 0.15 else out)
    start = 0
    if radii[0] == 0:
        top = Vector((cx, centre_h if centre_h is not None else hfn(0, 0), cz))
        for j in range(na):
            put([top, rings[1][(j + 1) % na], rings[1][j]])
        start = 1
    for i in range(start, len(radii) - 1):
        for j in range(na):
            k = (j + 1) % na
            a_, b_, c_, d_ = rings[i][j], rings[i + 1][j], rings[i + 1][k], rings[i][k]
            if tris and (i + j) % 2:
                put([a_, b_, c_])
                put([a_, c_, d_])
            elif tris:
                put([a_, b_, d_])
                put([b_, c_, d_])
            else:
                put([a_, b_, c_, d_])
    if skirt is not None:
        last = rings[-1]
        for j in range(na):
            k = (j + 1) % na
            a, c = last[j], last[k]
            b.face([a, c, Vector((c.x, skirt, c.z)), Vector((a.x, skirt, a.z))], matfn(a, Vector((1, 0, 0))), 0.7,
                   away=cen0)
    return rings


def front_wall(b, x0, x1, y_top_fn, zfn, nx, ny, mat, shade=0.85, y0=FOUND, matfn=None):
    """Near-vertical rock face facing +Z: x from x0..x1, y from y0..y_top(x), z = zfn(x, y)."""
    for i in range(nx):
        xa, xb = x0 + (x1 - x0) * i / nx, x0 + (x1 - x0) * (i + 1) / nx
        ta, tb = y_top_fn(xa), y_top_fn(xb)
        for j in range(ny):
            fa0, fa1 = j / ny, (j + 1) / ny
            ya0, ya1 = y0 + (ta - y0) * fa0, y0 + (ta - y0) * fa1
            yb0, yb1 = y0 + (tb - y0) * fa0, y0 + (tb - y0) * fa1
            q = [Vector((xa, ya0, zfn(xa, ya0))), Vector((xb, yb0, zfn(xb, yb0))),
                 Vector((xb, yb1, zfn(xb, yb1))), Vector((xa, ya1, zfn(xa, ya1)))]
            c = sum(q, Vector()) / 4
            m = matfn(c) if matfn else mat
            b.face(q, m, shade * (0.85 + 0.15 * fa1), d=(0, 0.15, 1))


def fbm(x, y, z=0.0, octaves=3):
    return noise.fractal(Vector((x, y, z)), 1.0, 2.0, octaves) if hasattr(noise, "fractal") else noise.noise(Vector((x, y, z)))


def nz(x, z, s, seed=0.0):
    return noise.noise(Vector((x * s, z * s, seed)))


def dome(b, cx, cy, cz, r, nlat, nlon, mat, shade=1.0, skip=None, cap=0.0):
    """Hemisphere; skip(lat_i, lon_j) -> True drops that facet (broken domes)."""
    rings = []
    for i in range(nlat + 1):
        th = (math.pi / 2) * i / nlat
        y = cy + r * math.sin(th)
        rr = r * math.cos(th)
        rings.append([Vector((cx + rr * math.cos(TAU * j / nlon), y, cz + rr * math.sin(TAU * j / nlon)))
                      for j in range(nlon)])
    c = Vector((cx, cy, cz))
    for i in range(nlat):
        for j in range(nlon):
            if skip and skip(i, j):
                continue
            k = (j + 1) % nlon
            q = [rings[i][j], rings[i][k], rings[i + 1][k], rings[i + 1][j]]
            if i == nlat - 1:
                q = [rings[i][j], rings[i][k], rings[i + 1][k]]
            b.face(q, mat, shade, away=c)


def tower(b, cx, cz, r, y0, y1, mat, n=8, taper=0.85, roof=None, roof_h=0.0, crown=None, merlon=None,
          shade=1.0, a0=0.0, spikes=0, spike_mat=None):
    base = ngon(cx, cz, r, n, a0)
    topp = ngon(cx, cz, r * taper, n, a0)
    prism(b, base, y0, y1, mat, shade, poly_top=topp, top=roof is None)
    if crown:
        cw, ch = crown
        cpol = ngon(cx, cz, r * taper + cw, n, a0)
        prism(b, cpol, y1 - ch, y1, mat, shade, top=roof is None)
    if merlon:
        mw, mh = merlon
        for q in range(n):
            a = a0 + TAU * (q + 0.5) / n
            rr = r * taper + (crown[0] if crown else 0) - mw * 0.3
            obox(b, (cx + rr * math.cos(a), y1 + mh / 2, cz + rr * math.sin(a)), (mw, mh, mw * 0.6), mat, shade,
                 yaw=-a + math.pi / 2)
    if roof is not None:
        rpol = ngon(cx, cz, r * taper + (crown[0] if crown else 0) + 0.6, n, a0)
        pyramid(b, rpol, y1, (cx, y1 + roof_h, cz), roof, shade)
    if spikes:
        rr = r * taper + (crown[0] if crown else 0)
        for q in range(spikes):
            a = a0 + TAU * (q + 0.5) / spikes
            spike(b, cx + rr * math.cos(a), y1, cz + rr * math.sin(a), rr * 0.12, rr * 0.9, spike_mat or mat,
                  lean=(rr * 0.25 * math.cos(a), rr * 0.25 * math.sin(a)))


def ruin_block(b, cx, cz, w, d, h, mat, rng, yaw=0.0, thick=None, shade=1.0, rubble=True, y=0.0):
    """Roofless broken building: four broken walls (standing on ground at height y)."""
    th = thick or max(1.0, min(w, d) * 0.08)
    cy, sy = math.cos(yaw), math.sin(yaw)

    def P(x, z):
        return (cx + x * cy + z * sy, cz - x * sy + z * cy)
    poly = [P(-w / 2, -d / 2), P(w / 2, -d / 2), P(w / 2, d / 2), P(-w / 2, d / 2)]
    phase = rng.random() * 10

    def hf(s, x, z):
        v = 0.55 + 0.45 * math.sin(s * 19 + phase) * math.cos(s * 7 + phase)
        v += rng.uniform(-0.2, 0.2)
        return y + max(0.6, h * min(max(v, 0.1), 1.0))
    A.ring_wall(b, poly, th, y + FOUND * 0.3, hf, mat, seg=max(w, d) / 5, shade=shade)
    if rubble:
        b.rubble(cx, cz, max(w, d) * 0.5, 4, y, mat, (th * 0.8, th * 2.2), shade * 0.8)


def ship(b, x, z, yaw, L, hull, sail, shade=1.0, sail_shade=None):
    """A long black-sailed ship: tapered hull, deck, mast, square sail."""
    cy, sy = math.cos(yaw), math.sin(yaw)

    def P(u, v, y):          # u along ship, v across
        return (x + u * cy + v * sy, y, z - u * sy + v * cy)
    w = L * 0.17
    hull_pts = [(-L / 2, -w * 0.35), (-L * 0.3, -w / 2), (L * 0.25, -w / 2), (L / 2, 0), (L * 0.25, w / 2),
                (-L * 0.3, w / 2), (-L / 2, w * 0.35)]
    low = [(u * 0.85, v * 0.6) for u, v in hull_pts]
    bot = [P(u, v, -1.0) for u, v in low]
    top = [P(u, v, L * 0.07) for u, v in hull_pts]
    c = Vector((x, L * 0.03, z))
    n = len(hull_pts)
    for i in range(n):
        j = (i + 1) % n
        b.face([bot[i], bot[j], top[j], top[i]], hull, shade, away=c)
    b.face(top, hull, shade * 1.05, d=(0, 1, 0))
    b.face(bot, hull, shade * 0.6, d=(0, -1, 0))
    # stern castle
    sc = [(-L / 2, -w * 0.32), (-L * 0.32, -w * 0.45), (-L * 0.32, w * 0.45), (-L / 2, w * 0.32)]
    prism(b, [(P(u, v, 0)[0], P(u, v, 0)[2]) for u, v in sc], L * 0.07, L * 0.14, hull, shade)
    mx, _, mz = P(0, 0, 0)
    tube(b, (mx, L * 0.07, mz), (mx, L * 0.62, mz), L * 0.012, L * 0.008, 4, hull, shade)
    obox(b, (mx, L * 0.4, mz), (L * 0.02, L * 0.42, L * 0.5), sail, shade if sail_shade is None else sail_shade,
         yaw=yaw + math.pi / 2)


def chain(b, p0, p1, mat, r=0.35):
    tube(b, p0, p1, r, r, 3, mat, 0.8, caps=False)


# ============================================================ more helpers
def smooth(e0, e1, x):
    t = (x - e0) / (e1 - e0) if e1 != e0 else 0.0
    t = 0.0 if t < 0 else (1.0 if t > 1 else t)
    return t * t * (3 - 2 * t)


def lin(a, b, n):
    return [a + (b - a) * i / n for i in range(n + 1)]


def field(b, xs, zs, hfn, matfn, skirt=FOUND, shade_fn=None, sides=("n", "s", "e", "w")):
    """Heightfield on arbitrary (sorted) x / z sample lists, with a skirt."""
    P = [[Vector((x, hfn(x, z), z)) for x in xs] for z in zs]
    nx, nz_ = len(xs) - 1, len(zs) - 1
    for j in range(nz_):
        for i in range(nx):
            q = [P[j][i], P[j + 1][i], P[j + 1][i + 1], P[j][i + 1]]
            if max(v.y for v in q) < 0.05 and skirt is not None:
                continue                                    # flush with the terrain: leave it out
            n = A.newell(q)
            nn = n.normalized() if n.length > 1e-9 else Vector((0, 1, 0))
            if nn.y < 0:
                nn = -nn
            cen = sum(q, Vector()) / 4
            b.face(q, matfn(cen, nn), shade_fn(cen, nn) if shade_fn else 1.0, d=(0, 1, 0) if nn.y > 0.2 else nn)
    if skirt is not None:
        cen = Vector(((xs[0] + xs[-1]) / 2, 0, (zs[0] + zs[-1]) / 2))
        edges = {"n": [P[0][i] for i in range(nx + 1)], "s": [P[nz_][i] for i in range(nx + 1)],
                 "w": [P[j][0] for j in range(nz_ + 1)], "e": [P[j][nx] for j in range(nz_ + 1)]}
        for k in sides:
            e = edges[k]
            for a, c in zip(e[:-1], e[1:]):
                if max(a.y, c.y) < 0.05:
                    continue
                b.face([a, c, Vector((c.x, skirt, c.z)), Vector((a.x, skirt, a.z))], matfn(a, Vector((0, 0, 1))), 0.6,
                       away=cen)
    return P


def rock_shell(b, cx, front_z, w, depth, height, cliff_h, seed, mat="mountain_rock", nx=34, snow_mat=None,
               snow_y=1e9, wall=False):
    """Mountainside behind the line z = front_z: a cluster of ridged peaks and buttresses,
    with a sheer cliff of cliff_h around the centre of the front (where gates are cut).
    Everything fades to zero at the footprint edge so the piece melts into the terrain. wall: a broad sheer wall the
    whole width instead (a cliff in a mountain's flank, as the Walls of Moria), with low peaks behind, not a lone peak
    standing out in front of the map's own mountainside."""
    rng = random.Random(int(seed * 1000))
    peaks = [(cx + rng.uniform(-0.05, 0.05) * w, front_z - depth * 0.42, height, w * 0.2, depth * 0.3)]
    for k in range(5):
        side = -1 if k % 2 else 1
        peaks.append((cx + side * rng.uniform(0.12, 0.36) * w, front_z - rng.uniform(0.25, 0.72) * depth,
                       height * rng.uniform(0.42, 0.78), w * rng.uniform(0.08, 0.15), depth * rng.uniform(0.16, 0.3)))
    xs = lin(cx - w / 2, cx + w / 2, nx)
    zs = sorted(set([round(z, 3) for z in lin(front_z - depth, front_z - 50, 12) + lin(front_z - 50, front_z - 12, 5)
                     + lin(front_z - 12, front_z + 6, 6) + [front_z + 26]]))

    def h(x, z):
        dz = front_z - z
        if dz < -4:
            return 0.0
        m = 0.0
        for (px, pz, ph, rx, rz) in peaks:
            m = max(m, ph * math.exp(-((x - px) / rx) ** 2 - ((z - pz) / rz) ** 2))
        jag = 18 * nz(0, z, 0.02, seed + 0.3)
        face = smooth(-3, 12, dz)
        if wall:
            cl = cliff_h * (0.88 + 0.24 * nz(x, 0, 0.015, seed + 0.7)) * face * (1 - smooth(w * 0.3, w * 0.47, abs(x - cx) + jag))
            cl += 1.3 * cliff_h * smooth(20, depth * 0.8, dz) * (1 - smooth(w * 0.25, w * 0.46, abs(x - cx)))
            m *= 0.45
        else:
            cl = cliff_h * (0.85 + 0.3 * nz(x, 0, 0.02, seed + 0.7)) * face *             (1 - smooth(w * 0.14, w * 0.3, abs(x - cx) + jag)) * (1 - smooth(depth * 0.45, depth * 0.85, dz))
        v = max(m * smooth(-2, 20, dz), cl)
        ridge = (1 - abs(nz(x, z, 0.012, seed + 1.1))) ** 2
        v += v * (0.28 * ridge + 0.1 * nz(x, z, 0.035, seed + 1.9))
        v *= (1 - smooth(w * 0.4, w * 0.5, abs(x - cx))) * (1 - smooth(depth * 0.8, depth, dz))
        return max(0.0, v - 4.0)                    # no flat apron: near-zero ground is left to the terrain

    def m_(c, n):
        if snow_mat and c.y > snow_y and n.y > 0.55 + 0.2 * nz(c.x, c.z, 0.02, seed + 3.0):
            return snow_mat
        return mat
    field(b, xs, zs, h, m_, shade_fn=(lambda c, n: 0.3 + 0.45 * max(n.y, 0) ** 0.9) if wall else
          (lambda c, n: 0.38 + 0.62 * max(n.y, 0) ** 0.9))
    return h


def ground_patch(b, cx, cz, rx, rz, mat, seed, y=0.4, n=18, shade=0.8):
    rng = random.Random(seed)
    pts = ngon(cx, cz, rx, n, rng.random(), rz=rz, jitter=0.18, rng=rng)
    prism(b, pts, FOUND * 0.2, y, mat, shade, top_shade=shade)


def drape_ribbon(b, path, width_fn, hfn, mat, lift=6.0, shade=1.0):
    """A strip lying on a surface y = hfn(x, z) along path [(x, z)...]."""
    L = []
    for i, (x, z) in enumerate(path):
        xa, za = path[max(i - 1, 0)]
        xb, zb = path[min(i + 1, len(path) - 1)]
        tx, tz = xb - xa, zb - za
        ln = math.hypot(tx, tz) or 1
        nx_, nz_ = -tz / ln, tx / ln
        w = width_fn(i / max(len(path) - 1, 1)) / 2
        pl = (x + nx_ * w, z + nz_ * w)
        pr = (x - nx_ * w, z - nz_ * w)
        L.append((Vector((pl[0], hfn(*pl) + lift, pl[1])), Vector((pr[0], hfn(*pr) + lift, pr[1]))))
    for (a0, b0), (a1, b1) in zip(L[:-1], L[1:]):
        b.face([a0, b0, b1, a1], mat, shade, d=(0, 1, 0))


# ============================================================ HERO PIECES
def orthanc_isengard(M):
    """TT III-8, III-10. Drawn ~2x the 500 ft of the text, and broad, so the tower reads on the map above its ring.
    The ring-wall stands like towering cliffs, but well below the tower: at 150 m it rose as high as Orthanc's own
    500 ft and hid it, the piece reading from afar as a black ring (the vale and the mountain-side behind it are the
    atlas's landform, nanCurunir)."""
    b = A.Builder(201)
    rng = random.Random(201)
    R_in, R_out = 760.0, 820.0
    gate_a = math.pi / 2                        # the southern arch faces the front (+Z)

    def top_at(a):
        return 92 + 18 * nz(math.cos(a) * 3, math.sin(a) * 3, 1.0) + 8 * nz(a * 11, 0, 2.0)

    def wall_h(r, a):
        da = abs((a - gate_a + math.pi) % TAU - math.pi)
        top = top_at(a)
        if da < 0.03:
            top = 0.4
        if r <= R_in - 6:
            return 0.4
        if r >= R_out + 120:
            return 0.0
        if r > R_out + 6:
            return top * (1 - (r - R_out - 6) / 114) ** 1.6 * 0.8 * (1 + 0.12 * nz(a * 30, r * 0.05, 3.0))   # outer talus
        if r > R_in:                                                                # rough, ribbed cliff faces
            return top * (1 + 0.06 * nz(a * 60, r * 0.1, 4.0))
        return top
    polar_field(b, 0, 0, [R_in - 6, R_in, R_in + 3, R_in + 10, R_out - 12, R_out - 3, R_out + 6, R_out + 30, R_out + 60,
                          R_out + 90, R_out + 120], 260, wall_h,
                lambda c, n: "isengard_rock" if c.y > 1.0 else "pavement",
                shade_fn=lambda c, n: (0.42 + 0.58 * min(c.y / 92, 1)) * (0.7 + 0.3 * max(n.y, 0)),
                inner_r=(R_in + R_out) / 2)                                # (its inner cliff faces the plain)
    # Chambers and halls tunnelled into the inner face: countless windows and dark doors.
    for row, (yw, hh, ww, step) in enumerate(((4.0, 10.0, 7.0, 46.0), (22.0, 6.0, 3.6, 30.0), (40.0, 6.0, 3.6, 30.0),
                                              (60.0, 5.0, 3.2, 34.0), (82.0, 5.0, 3.2, 38.0), (106.0, 4.0, 3.0, 46.0))):
        n_ = int(TAU * R_in / step)
        for k in range(n_):
            a = TAU * (k + 0.5 * (row % 2)) / n_
            if abs((a - gate_a + math.pi) % TAU - math.pi) < 0.06:
                continue
            top = top_at(a)
            if yw + hh > top - 6:
                continue
            ym = yw + hh / 2
            r = R_in - 6 + 6 * (ym - 0.4) / (top - 0.4) - 1.2
            ca, sa = math.cos(a), math.sin(a)
            tx, tz = -sa * ww / 2, ca * ww / 2
            cx, cz = r * ca, r * sa
            b.face([(cx - tx, yw, cz - tz), (cx + tx, yw, cz + tz), (cx + tx, yw + hh, cz + tz), (cx - tx, yw + hh, cz - tz)],
                   "shadow_iron", 0.12, d=(-ca, 0, -sa))
    # The plain: dark hard flags, roads to the centre between lines of pillars joined by chains.
    polar_field(b, 0, 0, [0, 140, 420, R_in - 6], 72, lambda r, a: 0.4, lambda c, n: "pavement", skirt=None,
                centre_h=0.4, shade_fn=lambda c, n: 0.66)
    spokes = 8
    for s_ in range(spokes):
        a = TAU * s_ / spokes + math.pi / 2
        ca, sa = math.cos(a), math.sin(a)
        obox(b, (400 * ca, 0.6, 400 * sa), (24, 0.6, 520), "pavement", 1.2, yaw=-a + math.pi / 2)
        for side in (-1, 1):
            for k in range(12):
                rr = 130 + k * 50
                px, pz = rr * ca - side * 16 * sa, rr * sa + side * 16 * ca
                marble = (k + s_) % 3 == 0
                prism(b, ngon(px, pz, 2.8, 5, a), 0.4, 19.0, "pavement" if marble else "shadow_iron",
                      1.5 if marble else 0.95)
                if k:
                    q = rr - 50
                    qx, qz = q * ca - side * 16 * sa, q * sa + side * 16 * ca
                    chain(b, (qx, 16.0, qz), (px, 16.0, pz), "shadow_iron", 0.5)
    # Shafts bored in the plain under low mounds and domes of stone; iron wheels; dark vents.
    spots = []
    for _ in range(400):
        if len(spots) >= 26:
            break
        a, r = rng.uniform(0, TAU), rng.uniform(200, 700)
        if min(abs((a - TAU * s / 8 - math.pi / 2 + math.pi) % TAU - math.pi) for s in range(8)) * r < 40:
            continue
        x, z = r * math.cos(a), r * math.sin(a)
        if any(math.hypot(x - p, z - q) < 70 for p, q in spots):
            continue
        spots.append((x, z))
        rad = rng.uniform(12, 22)
        if len(spots) % 3:
            dome(b, x, 0.2, z, rad, 2, 9, "isengard_rock", 0.55)
            prism(b, ngon(x, z, rad * 0.28, 6, rng.random()), rad * 0.62, rad * 0.62 + 2.0, "shadow_iron", 0.3,
                  top_shade=0.04)
        else:
            prism(b, ngon(x, z, rad, 10, rng.random()), 0.2, 2.6, "isengard_rock", 0.6, top=False)
            prism(b, ngon(x, z, rad * 0.8, 10, rng.random()), 0.2, 0.6, "shadow_iron", 0.05)     # an open pit
            if len(spots) % 2:                                                                  # a wheel over it
                wn = 10
                for i in range(wn):
                    a0_, a1_ = TAU * i / wn, TAU * (i + 1) / wn
                    tube(b, (x + rad * 0.7 * math.cos(a0_), 2 + rad * 0.7 * (1 + math.sin(a0_)), z),
                         (x + rad * 0.7 * math.cos(a1_), 2 + rad * 0.7 * (1 + math.sin(a1_)), z), 1.2, 1.2, 4,
                         "shadow_iron", 0.6, caps=False)
    # The great arch in the southern wall: a long tunnel with iron doors at either end.
    gz = (R_in + R_out) / 2
    for x0, x1 in ((-48, -17), (17, 48)):
        prism(b, [(x0, gz - 40), (x1, gz - 40), (x1, gz + 40), (x0, gz + 40)], 0, 95, "isengard_rock", 0.7)
    obox(b, (0, 66, gz), (36, 58, 80), "isengard_rock", 0.62)
    for zz in (gz + 38.5, gz - 38.5):
        obox(b, (0, 19, zz), (32, 38, 3), "shadow_iron", 0.5)
    # ORTHANC: four many-sided piers welded into one, opening near the summit into horns with
    # knife-edged pinnacles; between them a floor of polished stone; the stair of 27 steps.
    n_orthanc = len(b.verts)
    for k, (r, h) in enumerate([(78, 4), (66, 9), (54, 14)]):
        prism(b, ngon(0, 0, r, 16, 0.1), 0, h, "orthanc_black", 0.62 + 0.08 * k)
    for k in range(27):
        obox(b, (0, 0.5 + k * 0.5, 78 - k * 0.9), (18, 1.0, 1.4), "orthanc_black", 0.78)
    H1, TOP = 206.0, 246.0
    prism(b, ngon(0, 0, 25, 16, 0.2), 14, H1 + 14, "orthanc_black", 0.9, top=False)                 # the welded core
    piers = [(16, 16), (-16, 16), (-16, -16), (16, -16)]
    for i, (px, pz) in enumerate(piers):
        a0 = 0.15 + i * 0.4
        out = Vector((px, 0, pz)).normalized()
        tang = Vector((-out.z, 0, out.x))
        prism(b, ngon(px, pz, 21, 12, a0), 14, H1, "orthanc_black", 1.0, top=False,
              poly_top=ngon(px * 0.94, pz * 0.94, 18, 12, a0))
        segs = [(H1, 18.0, -1.0), (TOP, 15.0, 9.0), (TOP + 20, 11.0, 17.0), (TOP + 38, 7.5, 25.0), (TOP + 52, 4.6, 32.0)]
        for (ya, ra, oa), (yb, rb, ob) in zip(segs[:-1], segs[1:]):
            prism(b, ngon(px * 0.94 + out.x * oa, pz * 0.94 + out.z * oa, ra, 12, a0), ya, yb, "orthanc_black",
                  1.0 + 0.04 * (yb > TOP), top=False,
                  poly_top=ngon(px * 0.94 + out.x * ob, pz * 0.94 + out.z * ob, rb, 12, a0))
        cx_, cz_ = px * 0.94 + out.x * 32, pz * 0.94 + out.z * 32                                 # the knife-edged pinnacle
        blade = [(cx_ + out.x * 6, cz_ + out.z * 6), (cx_ + tang.x * 2.2, cz_ + tang.z * 2.2),
                 (cx_ - out.x * 6, cz_ - out.z * 6), (cx_ - tang.x * 2.2, cz_ - tang.z * 2.2)]
        pyramid(b, blade, TOP + 52, (cx_ + out.x * 9, TOP + 92, cz_ + out.z * 9), "orthanc_black", 1.1)
        b.face([(p[0], TOP + 52, p[1]) for p in ngon(px * 0.94 + out.x * 32, pz * 0.94 + out.z * 32, 4.6, 12, a0)],
               "orthanc_black", 1.0, d=(0, 1, 0))
        for f_ in range(3):                                                    # many-sided: knife ridges on each pier
            a = math.atan2(out.z, out.x) + (f_ - 1) * 0.75
            rx, rz = px + 20.5 * math.cos(a), pz + 20.5 * math.sin(a)
            obox(b, (rx, (14 + H1) / 2, rz), (2.2, H1 - 14, 6.5), "orthanc_black", 0.86, yaw=-a + math.pi / 2)
    prism(b, ngon(0, 0, 30, 16), TOP - 8, TOP - 2, "orthanc_black", 0.95, top_shade=1.25)          # the polished floor
    obox(b, (0, 29, 25.6), (13, 30, 2.5), "shadow_iron", 0.4)                                     # the door
    obox(b, (0, 70, 28.0), (22, 1.4, 6), "orthanc_black", 0.9)                                    # the balcony
    obox(b, (0, 72.5, 30.7), (22, 3.4, 0.6), "shadow_iron", 0.6)                                  # its iron rail
    obox(b, (0, 79, 25.3), (6, 14, 1.0), "shadow_iron", 0.2)                                      # the window
    for k in range(6):                                                                            # high windows
        obox(b, (0, 104 + k * 18, 25.3), (4, 8, 1.0), "shadow_iron", 0.25)
    OS_XZ, OS_Y = 1.6, 1.35                     # the tower made bolder than the plain about it (see the docstring)
    for v in b.verts[n_orthanc:]:
        v.x *= OS_XZ; v.z *= OS_XZ; v.y *= OS_Y
    b.dark_fn = lambda p: 0.72 + 0.28 * min(max(p.y, 0) / 400, 1) if abs(p.x) < 150 and abs(p.z) < 150 else 1.0
    return b, [2 * (R_out + 120), 2 * (R_out + 120)], (TOP + 92) * OS_Y


def barad_dur(M):
    """RotK VI-3, VI-2 (and the vision in VI-3): on a spur of the Ash Mountains, a mountain-throne
    above immeasurable pits; tower upon tower, battlement upon battlement, great courts and gates
    of steel and adamant; the cruel pinnacles and iron crown of the topmost tower, and the window."""
    b = A.Builder(202)
    rng = random.Random(202)
    gate_a = math.pi / 2                                                   # the gate faces the front (+Z)

    def spur(r, a):
        x, z = r * math.cos(a), r * math.sin(a)
        rad = 700 + 90 * nz(math.cos(a) * 2, math.sin(a) * 2, 3.3)
        t = r / rad
        h = 165 * max(0.0, 1 - t ** 2.2)
        h += 120 * max(0.0, min(1.0, -z / 700)) * max(0.0, 1 - t ** 1.6)       # the spur runs back to the mountains
        # crags and gullies (ridged noise, not radial stripes: those read as a fan of slabs round the foot)
        ridges = 46 * (1 - abs(nz(x, z, 0.005, 3.1))) ** 2.5 * min(t * 2, 1) * max(0.0, 1 - t)
        n = 18 * nz(x, z, 0.008, 3.0) + 8 * nz(x, z, 0.03, 4.0)
        v = h + ridges + n * min(t * 1.5, 1)
        da = abs((a - gate_a + math.pi) % TAU - math.pi)
        if 428 < r < 478 and da > 0.06:                                        # the pits about the throne
            return 2.0 + 6 * nz(x, z, 0.02, 6.0)
        return min(v, 168) if r < 420 else max(v, 0.0)
    polar_field(b, 0, 0, [0, 220, 420, 428, 440, 466, 478, 505, 535, 570, 610, 655, 705, 760, 815, 860], 132, spur,
                lambda c, n: "ash_rock", jitter=lambda r: 0.42 if r > 480 else 0.0, tris=True,
                shade_fn=lambda c, n: (0.2 if c.y < 12 and 425 < math.hypot(c.x, c.z) < 482 else 1.0) *
                (0.5 + 0.5 * max(n.y, 0) ** 1.5), centre_h=168)
    Y0 = 166.0
    # The causeway over the pits to the gates of steel.
    obox(b, (0, Y0 - 6, 520), (46, 16, 190), "shadow_basalt", 0.7)
    for k in range(5):
        obox(b, (0, Y0 - 60, 450 + k * 22), (40, 100, 8), "shadow_basalt", 0.55)             # its piers
    # Outer and middle curtains with spiked towers; the court between them.
    for (rad, n_, h, tr, th, jit, merl) in [(400, 16, 40, 20, 78, 0.04, (10, 10)), (300, 12, 72, 28, 128, 0.03, (12, 12))]:
        poly = ngon(0, 0, rad, n_, 0.25 if n_ == 16 else 0.1, jitter=jit, rng=rng)
        curtain(b, poly, 16 if rad > 350 else 22, Y0 - 30, Y0 + h, "shadow_basalt", merlon=merl)
        for (x, z) in poly:
            tower(b, x, z, tr, Y0 - 30, Y0 + th + rng.uniform(-8, 14), "shadow_basalt", n=8, taper=0.8, crown=(3, 9),
                  roof="shadow_iron", roof_h=th * 0.6, spikes=4, spike_mat="shadow_iron", a0=rng.random())
    prism(b, ngon(0, 0, 392, 16, 0.25), Y0 - 2, Y0 + 1, "shadow_basalt", 0.42)                 # the great court
    # The gate-house: twin towers, the gates of steel.
    obox(b, (0, Y0 + 46, 402), (100, 92, 44), "shadow_basalt", 0.78)
    for s in (-1, 1):
        tower(b, s * 62, 410, 30, Y0 - 30, Y0 + 150, "shadow_basalt", n=8, taper=0.78, crown=(4, 10),
              roof="shadow_iron", roof_h=90, spikes=6, spike_mat="shadow_iron")
    obox(b, (0, Y0 + 26, 424.6), (36, 52, 2.4), "shadow_iron", 0.55)
    obox(b, (0, Y0 + 54, 425.2), (40, 4, 2.0), "eye_glow", 0.4)
    # The keep: five stepped tiers, buttressed and battlemented, slit windows faintly lit.
    tiers = [(250, 0, 150), (196, 150, 290), (150, 290, 420), (112, 420, 540), (88, 540, 640)]
    for k, (r, ya, yb) in enumerate(tiers):
        ya, yb = Y0 + ya, Y0 + yb
        pol = ngon(0, 0, r, 8, math.pi / 8)
        prism(b, pol, ya, yb, "shadow_basalt", 0.66 + 0.06 * k, poly_top=ngon(0, 0, r * 0.95, 8, math.pi / 8))
        for q in range(8):
            a = math.pi / 4 + TAU * q / 8
            bx, bz = r * 0.92 * math.cos(a), r * 0.92 * math.sin(a)
            obox(b, (bx, (ya + yb) / 2 - 8, bz), (22, yb - ya + 16, 44), "shadow_basalt", 0.58, yaw=-a + math.pi / 2)
            spike(b, bx * 1.06, yb + 8, bz * 1.06, 6, 56, "shadow_iron", lean=(bx * 0.05, bz * 0.05))
        for q in range(16):
            a = TAU * (q + 0.5) / 16
            rr = r * 0.95 - 5
            obox(b, (rr * math.cos(a), yb + 7, rr * math.sin(a)), (16, 14, 9), "shadow_basalt", 0.8, yaw=-a + math.pi / 2)
        for q in range(8):
            a = math.pi / 2 + TAU * q / 8
            ap = r * 0.95 * math.cos(math.pi / 8) + 0.8
            for row in range(2 if yb - ya > 110 else 1):
                obox(b, (ap * math.cos(a), ya + (yb - ya) * (0.35 + 0.3 * row), ap * math.sin(a)), (4, 16, 1.4),
                     "eye_glow", 0.28, yaw=-a + math.pi / 2)
    # Tower upon tower: rings of lesser towers rising from the tiers, of many heights.
    for (rr, n_, r_t, y_a, y_b, ph) in ((222, 8, 30, 150, 560, 0.0), (172, 6, 24, 290, 700, 0.5), (130, 4, 20, 420, 820, 0.2)):
        for q in range(n_):
            a = ph + math.pi / 4 + TAU * q / n_
            tx, tz = rr * math.cos(a), rr * math.sin(a)
            top = Y0 + y_b * rng.uniform(0.82, 1.0)
            tower(b, tx, tz, r_t, Y0 + y_a, top, "shadow_basalt", n=6, taper=0.7, crown=(4, 12), roof="shadow_iron",
                  roof_h=r_t * 3.2, spikes=6, spike_mat="shadow_iron", a0=a)
            if q % 2 == 0:                                                 # a bridge from the tower to the keep
                yb_ = top - 70
                inner = [tr_ for tr_ in tiers if Y0 + tr_[1] < yb_ < Y0 + tr_[2]]
                if inner:
                    ri = inner[0][0] * 0.9
                    p0 = (tx * (1 - r_t * 0.7 / rr), yb_, tz * (1 - r_t * 0.7 / rr))
                    p1 = (ri * math.cos(a), yb_ - 20, ri * math.sin(a))
                    obox(b, ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2, (p0[2] + p1[2]) / 2),
                         (10, 8, math.hypot(p1[0] - p0[0], p1[2] - p0[2]) + 6), "shadow_basalt", 0.7,
                         yaw=math.pi / 2 - a, pitch=-math.atan2(20, math.hypot(p1[0] - p0[0], p1[2] - p0[2])))
    # The topmost tower: setbacks and galleries, flying ribs, the iron crown, the window.
    ys = Y0 + 640
    stages = [(76, ys, ys + 150), (62, ys + 150, ys + 290), (48, ys + 290, ys + 410)]
    for k, (r, ya, yb) in enumerate(stages):
        prism(b, ngon(0, 0, r, 8, math.pi / 8), ya, yb, "shadow_basalt", 0.84 + 0.04 * k,
              poly_top=ngon(0, 0, r * 0.9, 8, math.pi / 8))
        prism(b, ngon(0, 0, r * 0.9 + 6, 8, math.pi / 8), yb - 10, yb, "shadow_basalt", 0.92)        # a gallery
        for q in range(8):
            a = TAU * q / 8
            spike(b, (r * 0.9 + 4) * math.cos(a), yb, (r * 0.9 + 4) * math.sin(a), 4, 34, "shadow_iron",
                  lean=(8 * math.cos(a), 8 * math.sin(a)))
    for q in range(8):
        a = TAU * q / 8 + math.pi / 8
        tube(b, (150 * math.cos(a), ys - 80, 150 * math.sin(a)), (50 * math.cos(a), ys + 330, 50 * math.sin(a)), 10, 5, 4,
             "shadow_basalt", 0.72)
    ye = ys + 410
    prism(b, ngon(0, 0, 58, 8, math.pi / 8), ye - 6, ye + 22, "shadow_iron", 0.85)               # the iron crown
    for q in range(14):
        a = TAU * q / 14
        spike(b, 54 * math.cos(a), ye + 22, 54 * math.sin(a), 6.5, 120 + 50 * (q % 2), "shadow_iron",
              lean=(26 * math.cos(a), 26 * math.sin(a)))
    pyramid(b, ngon(0, 0, 40, 8, math.pi / 8), ye + 22, (0, ye + 190, 0), "shadow_basalt", 0.9)
    wy = ye - 60
    rw = 48 * 0.9 * math.cos(math.pi / 8) + 1.0
    obox(b, (0, wy, rw + 1.5), (34, 54, 3), "shadow_iron", 0.6)                                   # the window
    obox(b, (0, wy, rw + 3.2), (16, 36, 1.5), "eye_glow", 1.0)
    obox(b, (0, wy, rw + 4.2), (5, 30, 1.0), "shadow_iron", 0.08)                                 # its slit
    b.dark_fn = lambda p: 0.6 + 0.4 * min(max((p.y - 120) / 1000, 0), 1)
    return b, [1760, 1760], ye + 190



def barad_dur_ruins(M):
    """The ruin of Barad-dûr between its overthrow (SA 3441) and Sauron's rebuilding (TA 2951, Appendix B): "the Dark
    Tower was levelled, but its foundations remained" (Silm, Of the Rings of Power). The same spur and pits as the
    tower's piece (barad_dur), so it stands where the tower will rise again: the broken stump of the great base, the
    curtains thrown down to jagged stretches, tower stumps, the causeway broken mid-span, rubble and slag everywhere.
    No keep, no crown, no Eye."""
    b = A.Builder(203)
    rng = random.Random(203)
    gate_a = math.pi / 2

    def spur(r, a):
        x, z = r * math.cos(a), r * math.sin(a)
        rad = 700 + 90 * nz(math.cos(a) * 2, math.sin(a) * 2, 3.3)
        t = r / rad
        h = 165 * max(0.0, 1 - t ** 2.2)
        h += 120 * max(0.0, min(1.0, -z / 700)) * max(0.0, 1 - t ** 1.6)
        ridges = 46 * (1 - abs(nz(x, z, 0.005, 3.1))) ** 2.5 * min(t * 2, 1) * max(0.0, 1 - t)
        n = 18 * nz(x, z, 0.008, 3.0) + 8 * nz(x, z, 0.03, 4.0)
        v = h + ridges + n * min(t * 1.5, 1)
        da = abs((a - gate_a + math.pi) % TAU - math.pi)
        if 428 < r < 478 and da > 0.06:                      # the pits, half filled with the fallen stone
            return 30.0 + 22 * nz(x, z, 0.02, 6.0)
        return min(v, 168) if r < 420 else max(v, 0.0)
    polar_field(b, 0, 0, [0, 220, 420, 428, 440, 466, 478, 505, 535, 570, 610, 655, 705, 760, 815, 860], 132, spur,
                lambda c, n: "ash_rock", jitter=lambda r: 0.42 if r > 480 else 0.0, tris=True,
                shade_fn=lambda c, n: (0.35 if c.y < 40 and 425 < math.hypot(c.x, c.z) < 482 else 1.0) *
                (0.5 + 0.5 * max(n.y, 0) ** 1.5), centre_h=168)
    Y0 = 166.0
    # The causeway: its near end and two piers stand; the middle is down in the pit.
    obox(b, (0, Y0 - 6, 560), (46, 16, 110), "shadow_basalt", 0.62)
    for k in (0, 4):
        obox(b, (0, Y0 - 60, 450 + k * 22), (40, 100 - 30 * (k == 4), 8), "shadow_basalt", 0.5)
    b.rubble(0, 470, 40, 14, 40, "shadow_basalt", (6, 18), 0.5)

    def broken(lo, hi, seed):
        """Heights for a thrown-down wall: jagged, gapped, here and there a tall stretch still standing."""
        def hf(sv, x, z):
            v = 0.5 + 0.5 * math.sin(sv * 23 + seed) * math.cos(sv * 9 + seed * 1.7) + rng.uniform(-0.25, 0.25)
            if math.sin(sv * 5 + seed * 3) > 0.55:
                return Y0 - 30 + 2                                   # a gap: down to the footing
            return Y0 + lo + (hi - lo) * min(max(v, 0.0), 1.0)
        return hf
    for (rad, n_, lo, hi, tr, seed) in [(400, 16, 4, 34, 20, 1.3), (300, 12, 8, 56, 28, 2.9)]:
        poly = ngon(0, 0, rad, n_, 0.25 if n_ == 16 else 0.1, jitter=0.04, rng=rng)
        curtain(b, poly, 16 if rad > 350 else 22, Y0 - 30, None, "shadow_basalt", heights=broken(lo, hi, seed), seg=26)
        for (x, z) in poly:                                          # tower stumps, a few still tall and shattered
            top = Y0 + (rng.uniform(10, 40) if rng.random() < 0.75 else rng.uniform(60, 110))
            tower(b, x, z, tr, Y0 - 30, top, "shadow_basalt", n=8, taper=0.9)
            b.rubble(x * 1.04, z * 1.04, tr * 2.2, 5, Y0 - 4, "shadow_basalt", (5, 14), 0.55)
    prism(b, ngon(0, 0, 392, 16, 0.25), Y0 - 2, Y0 + 1, "shadow_basalt", 0.4)                  # the great court
    # The foundations of the keep: the first tier's stump, broken off unevenly, and a shard of the second.
    pol = ngon(0, 0, 250, 8, math.pi / 8)
    tops = [Y0 + rng.uniform(26, 70) for _ in pol]
    for i in range(len(pol)):
        a0, a1 = pol[i], pol[(i + 1) % len(pol)]
        quad = [(0, 0), a0, a1]
        prism(b, quad, Y0, (tops[i] + tops[(i + 1) % len(pol)]) / 2, "shadow_basalt", 0.6)
    for q in range(8):
        a = math.pi / 4 + TAU * q / 8
        if rng.random() < 0.6:                                        # a buttress here and there, broken
            bx, bz = 250 * 0.92 * math.cos(a), 250 * 0.92 * math.sin(a)
            obox(b, (bx, Y0 + 20, bz), (22, rng.uniform(30, 90), 44), "shadow_basalt", 0.55, yaw=-a + math.pi / 2)
    shard = ngon(-40, 30, 120, 5, 0.3, jitter=0.2, rng=rng)
    prism(b, shard, Y0 + 50, Y0 + 150, "shadow_basalt", 0.66)
    # Fallen masonry across the court and down the spur's flanks.
    for _ in range(18):
        r = rng.uniform(60, 380)
        a = rng.random() * TAU
        b.rubble(r * math.cos(a), r * math.sin(a), rng.uniform(18, 45), 6, Y0, "shadow_basalt", (6, 22), 0.5)
    for _ in range(10):
        r = rng.uniform(480, 700)
        a = rng.random() * TAU
        b.rubble(r * math.cos(a), r * math.sin(a), 30, 5, 0, "ash_rock", (8, 20), 0.5)
    b.dark_fn = lambda p: 0.55 + 0.35 * min(max((p.y - 120) / 300, 0), 1)
    return b, [1760, 1760], Y0 + 150


def minas_morgul(M, ithil=False):
    """TT IV-8 'The Stairs of Cirith Ungol': the city at the head of the Morgul Vale, high on a rocky seat (the
    atlas's landform, imladMorgul: the seat's top is y = 0, the vale floor before it 130 m below); walls and
    towers, a pale light from within, the tower turning as it rises; from the gate the road runs out and down
    over the long white bridge, carved, crossing the stream at the seat's foot. +Z: down the vale. Original design."""
    b = A.Builder(203)
    rng = random.Random(203)
    Y = 0.0
    FLOOR = -130.0                                                            # the vale floor before the seat
    # the Morgulduin: out of the hills north of the seat, across the vale's head under the bridge, then down the vale
    stream = [(-205, 395), (-150, 420), (-90, 452), (-30, 478), (25, 500), (62, 530), (78, 570), (82, 620)]
    drape_ribbon(b, stream, lambda t: 22 + 10 * t, lambda x, z: FLOOR, "water", lift=4.5)   # (clear of the terrain's fine relief)
    MS, MG, HOLE = "morgul_stone", "morgul_glow", "shadow_basalt"
    MR = MS                                                                   # (the roofs: the walls' stone)
    if ithil:                     # Minas Ithil, the Tower of the Moon: white stone, slate roofs, windows of silver light
        MS, MG, HOLE, MR = "dale_stone", "ithil_glow", "dale_roof", "dale_roof"
    EZ = 190 / 225                                                            # (the seat's oval: z over x)

    def oval(r, n=28, a0=0.2):
        return [(r * math.cos(a0 + TAU * k / n), r * EZ * math.sin(a0 + TAU * k / n)) for k in range(n)]
    # the outer wall and its towers, slender under steep pointed roofs
    wall = ngon(0, 0, 225, 10, 0.2, rz=190, jitter=0.04, rng=rng)
    curtain(b, wall, 10, Y - 14, Y + 30, MS, merlon=(4.5, 4.5))
    for (x, z) in wall:
        tower(b, x, z, 11, Y - 14, Y + 58, MS, n=8, taper=0.86, crown=(1.6, 4), roof=MR, roof_h=30, shade=0.92)
        ang = math.atan2(z, x)
        obox(b, (x + 10.2 * math.cos(ang), Y + 44, z + 10.2 * math.sin(ang)), (2.2, 6, 0.6), HOLE, 0.5, yaw=-ang + math.pi / 2)
    # the gate, shaped as a mouth: two towers, a pale-lit maw, a row of teeth hanging over it
    for s_ in (-1, 1):
        tower(b, s_ * 26, 190, 13, Y - 14, Y + 64, MS, n=8, taper=0.86, crown=(1.6, 4), roof=MR, roof_h=34, shade=0.95)
    obox(b, (0, Y + 20, 190), (40, 44, 18), MS, 0.85)
    obox(b, (0, Y + 10, 199.4), (16, 22, 1.4), MG, 0.95)
    for q in range(0 if ithil else 7):
        x = -7 + q * 2.33
        pyramid(b, ngon(x, 200.2, 1.0, 4, math.pi / 4), Y + 21.5, (x, Y + 15.5 - 2.5 * (q % 2), 200.2), MS, 1.0)
    # two terraces within: the inner wall, and the citadel's about the tower
    for rr, ya, yb in ((118, Y - 14, Y + 16), (56, Y + 16, Y + 34)):
        ring = oval(rr)
        prism(b, ring, ya, yb, MS, 0.8)
        curtain(b, oval(rr - 2), 5, yb, yb + 7, MS, merlon=(3.0, 3.0), shade=0.88)
        for k in range(0, 28, 4):
            x, z = ring[k]
            tower(b, x, z, 7.5, yb - 6, yb + 22 + (14 if rr < 60 else 0), MS, n=6, taper=0.86, roof=MR, roof_h=18, shade=0.9)
        obox(b, (0, (ya + yb) / 2, rr * EZ + 2), (14, yb - ya, 10), MS, 0.75)           # the ramp up to the next gate
    # streets of tall stone houses on rings about the hill, steep-roofed, a way left clear toward the gate and across

    def houses(rr, y0, hmin, hmax):
        a = rng.uniform(0, 0.2)
        while a < TAU:
            w = rng.uniform(11, 16)
            gap = min(abs(((a - g + math.pi) % TAU) - math.pi) for g in (math.pi / 2, -math.pi / 2, 0, math.pi))
            if gap > (0.14 if rr > 100 else 0.24):
                x, z = rr * math.cos(a), rr * EZ * math.sin(a)
                yaw = math.atan2(math.cos(a), math.sin(a) / EZ)
                if rng.random() < 0.18:                                            # a tower-house
                    hh = rng.uniform(hmax + 6, hmax + 18)
                    prism(b, ngon(x, z, 6.5, 4, -yaw + math.pi / 4), y0 - 4, y0 + hh, MS, rng.uniform(0.78, 0.92), top=False)
                    pyramid(b, ngon(x, z, 7.2, 4, -yaw + math.pi / 4), y0 + hh, (x, y0 + hh + 11, z), MR, 0.55 if not ithil else 0.9)
                    obox(b, (x + 4.7 * math.cos(a), y0 + hh - 6, z + 4.7 * EZ * math.sin(a)), (2, 4.5, 0.6), HOLE, 0.5, yaw=-a + math.pi / 2)
                else:
                    gable_house(b, x, z, y0, w, rng.uniform(14, 20), rng.uniform(hmin, hmax), 58, yaw,
                                rng.uniform(0.76, 0.92), rng.uniform(0.44, 0.58) * (1.6 if ithil else 1.0), wall_mat=MS, roof_mat=MR)
            a += (w + rng.uniform(2.5, 5)) / rr
    houses(190, Y, 10, 16)
    houses(160, Y, 11, 18)
    houses(134, Y, 12, 20)
    houses(98, Y + 16, 12, 20)
    houses(76, Y + 16, 13, 22)
    # the tower of the moon, now the Morgul tower: eight-sided, buttressed, its windows black holes looking inward into
    # emptiness, its topmost course a crown that turns (TT IV-8)
    T0 = Y + 34
    shaft = [_ring(0, T0 + y, 0, r, r, 8, a0=math.pi / 8) for y, r in ((0, 24), (40, 21), (90, 18.5), (140, 16.5), (176, 15.5))]
    loft(b, shaft, MS, lambda i: 0.94 + 0.015 * i, cap_top=False)
    for k in range(4):                                                            # corner buttresses
        a = math.pi / 4 + k * math.pi / 2
        x, z = 24 * math.cos(a), 24 * math.sin(a)
        prism(b, ngon(x, z, 5.5, 4, a + math.pi / 4), T0 - 2, T0 + 70, MS, 0.86,
              poly_top=ngon(x * 0.82, z * 0.82, 3.0, 4, a + math.pi / 4), top=False)
        pyramid(b, ngon(x * 0.82, z * 0.82, 3.0, 4, a + math.pi / 4), T0 + 70, (x * 0.74, T0 + 84, z * 0.74), MS, 0.95)
    for y, r in ((40, 21), (90, 18.5), (140, 16.5)):                             # string-courses
        prism(b, ngon(0, 0, r + 1.4, 8, math.pi / 8), T0 + y - 1.2, T0 + y + 1.2, MS, 0.72, top=False)
    for row in range(7):                                                          # the black windows
        y = T0 + 18 + row * 22
        r = 24 - (y - T0) * 0.052 + 0.35
        for f in range(8):
            a = TAU * f / 8
            obox(b, (r * math.cos(a), y, r * math.sin(a)), (2.6, 8, 0.6), MG if ithil else HOLE, 0.9 if ithil else 0.5,
                 yaw=-a + math.pi / 2)
    CY = T0 + 176                                                                 # the crown
    prism(b, ngon(0, 0, 15.5, 8, math.pi / 8), CY, CY + 4, MS, 0.8, poly_top=ngon(0, 0, 21, 8, math.pi / 8), top=False)
    prism(b, ngon(0, 0, 21, 8, math.pi / 8), CY + 4, CY + 22, MS, 1.0, top=False)
    for f in range(8):
        a = TAU * f / 8
        obox(b, (21.3 * math.cos(a), CY + 13, 21.3 * math.sin(a)), (5, 9, 0.8), MG, 1.0, yaw=-a + math.pi / 2)
        for s_ in (-1, 1):                                                        # moon-horns about the crown
            aa = a + s_ * 0.11
            spike(b, 20 * math.cos(aa), CY + 22, 20 * math.sin(aa), 1.6, 9, MS,
                  lean=(3.2 * math.cos(aa) + s_ * 2.2 * -math.sin(a), 3.2 * math.sin(aa) + s_ * 2.2 * math.cos(a)), shade=1.0)
    pyramid(b, ngon(0, 0, 17, 8, math.pi / 8), CY + 22, (0, CY + 92, 0), MS, 1.0)
    # the road from the gate over the seat to its edge, then the long white bridge down to the vale floor
    Z0, Z1, Z2 = 198.0, 262.0, 590.0

    def deck_y(z):
        return Y if z <= Z1 else Y + (FLOOR - Y) * (z - Z1) / (Z2 - Z1)
    obox(b, (0, Y - 2, (Z0 + Z1) / 2), (22, 4, Z1 - Z0), MS, 0.9)
    n = 12
    for k in range(n):
        za, zb = Z1 + (Z2 - Z1) * k / n, Z1 + (Z2 - Z1) * (k + 1) / n
        ya, yb = deck_y(za), deck_y(zb)
        for side in (-1, 1):                                                  # deck and parapets
            b.face([(side * 11, ya, za), (side * 11, yb, zb), (side * 11, yb + 6, zb), (side * 11, ya + 6, za)],
                   MS, 0.88, d=(side, 0, 0))
            b.face([(side * 11, ya - 4, za), (side * 11, yb - 4, zb), (side * 11, yb, zb), (side * 11, ya, za)],
                   MS, 0.72, d=(side, 0, 0))
        b.face([(-11, ya, za), (11, ya, za), (11, yb, zb), (-11, yb, zb)], MS, 0.95, d=(0, 1, 0))
        zm = (za + zb) / 2                                                    # a pier under each span
        if zm > Z1 + 25:
            yp = deck_y(zm) - 4
            obox(b, (0, (yp + FLOOR - 10) / 2, zm), (17, yp - FLOOR + 10, 7), MS, 0.74)
        for side in (-1, 1):                                                  # carved figures on the parapets
            if k % 2 == 0:
                obox(b, (side * 11, (ya + yb) / 2 + 9, zm), (3, 7, 3), MS, 0.98)
    for side in (-1, 1):                                                      # gate-posts at the bridge's foot
        obox(b, (side * 13, FLOOR + 10, Z2 + 4), (6, 28, 6), MS, 0.9)
        obox(b, (side * 13, FLOOR + 26, Z2 + 4), (3, 3, 3), MG, 0.9)
    b.dark_fn = lambda p: 0.72 + 0.28 * min(max((p.y + 60) / 300, 0), 1)
    return b, [520, 900], 270


def minas_ithil(M):
    """LotR Appendix A I(iv); TT IV-8: Minas Ithil, the Tower of the Rising Moon, Isildur's city on its seat in the
    Ephel Dúath, before the Nazgûl took it (TA 2002) and it became Minas Morgul: the same walls, towers, terraces and
    tower over the long white bridge, in white stone under slate, its windows lit silver as the moon. Original design."""
    return minas_morgul(M, ithil=True)


def durthang(M):
    """RotK VI-2 'The Land of Shadow': the old castle of Durthang, high in the hills of the Ered Lithui above Udun,
    held by orcs; the road from it runs down toward the Isenmouthe. A dark crag thrust out from the mountainside (its
    back is meant to be buried in the atlas's own slope); on its flat top an old curtain wall with round towers and
    a tall square keep, a gatehouse looking down into Udun (+Z), orc-fires on the battlements, the road winding down
    the crag's face. Original design."""
    b = A.Builder(240)
    rng = random.Random(240)

    def crag(dx, dz):
        # longer toward the front, a broad flat top for the castle, ribbed sheer sides falling to a talus foot
        a = math.atan2(dz, dx)
        ribs = 1 + 0.1 * math.sin(7 * a + 0.4) + 0.05 * math.sin(17 * a + 1.3) + 0.04 * nz(dx, dz, 0.06, 7.0)
        rr = math.hypot(dx / 112, (dz - 8) / (150 if dz > 8 else 125)) / ribs
        top = 84 + 5 * nz(dx, dz, 0.05, 3.0) * smooth(0.45, 0.7, rr)
        # (a crag, not a plug: sheer only near the top, its flanks spreading out into the mountainside)
        return max(0.0, top * (1 - smooth(0.56, 1.0, rr) ** 0.8) * (1 - 0.35 * smooth(0.6, 0.9, rr))
                   + 22 * (1 - smooth(0.85, 1.45, rr)))

    def prof(r, a):
        return crag(r * math.cos(a), r * math.sin(a))
    radii = [0, 20, 40, 56, 68, 78, 88, 98, 108, 118, 128, 140, 154, 170, 188, 206, 222]
    polar_field(b, 0, 0, radii, 72, prof, lambda c, n: "mountain_rock",
                shade_fn=lambda c, n: 0.5 + 0.5 * max(n.y, 0) ** 1.3, centre_h=84, skip_flat=True, skirt=None)
    TOP = 84.0
    STONE = 0.36                                                       # old work, blackened by the smokes of Mordor
    # the curtain wall about the crag's top, round towers at its angles
    wall = [(-56, -44), (0, -56), (56, -44), (66, 18), (40, 74), (-40, 74), (-66, 18)]
    curtain(b, wall, 7, TOP - 4, TOP + 30, "ruin_stone", merlon=(3.6, 3.6), shade=STONE)
    for (x, z) in wall:
        tower(b, x, z, 9.5, TOP - 4, TOP + 46, "ruin_stone", n=10, taper=0.92, crown=(1.6, 4), merlon=(2.6, 3.2),
              shade=STONE * 0.95, spikes=5, spike_mat="shadow_basalt")
        obox(b, (x, TOP + 49, z), (3.2, 4, 3.2), "fire_glow", 0.8)                     # the orcs' watch-fires
    # the keep: a tall square tower at the back of the court, battlemented, a fire on its top
    prism(b, ngon(0, -22, 22, 4, math.pi / 4), TOP - 4, TOP + 92, "ruin_stone", STONE * 0.9,
          poly_top=ngon(0, -22, 20, 4, math.pi / 4))
    for q in range(12):
        side, k = q // 3, q % 3
        u = -12 + 12 * k
        x, z = [(u, -36), (14, -22 + u), (u, -8), (-14, -22 + u)][side]
        obox(b, (x, TOP + 95, z), (4.2, 6, 4.2), "ruin_stone", STONE)
    for q in range(4):                                                  # lit slits down its faces
        obox(b, (-8 + 5.3 * q, TOP + 40 + 9 * (q % 2), -7.6), (1.6, 7, 0.8), "fire_glow", 0.5)
    obox(b, (0, TOP + 97, -22), (6, 5, 6), "fire_glow", 0.9)
    # a hall along the court, and the black work of the orcs: a crude tower of black stone on the old wall
    obox(b, (-26, TOP + 10, 22), (30, 28, 18), "ruin_stone", STONE * 0.85)
    obox(b, (24, TOP + 8, 30), (22, 24, 16), "ruin_stone", STONE * 0.8)
    tower(b, 56, -44, 6.5, TOP + 46, TOP + 72, "shadow_basalt", n=6, taper=0.7, roof="shadow_basalt", roof_h=14,
          spikes=4, spike_mat="shadow_basalt")
    # the gatehouse looking down into Udun: two towers, the dark gate, a fire within
    for sx in (-1, 1):
        tower(b, sx * 15, 76, 9, TOP - 6, TOP + 52, "ruin_stone", n=10, taper=0.9, crown=(1.6, 4), merlon=(2.6, 3.2),
              shade=STONE, spikes=5, spike_mat="shadow_basalt")
    obox(b, (0, TOP + 34, 76), (22, 14, 12), "ruin_stone", STONE)
    obox(b, (0, TOP + 12, 81.5), (12, 22, 1.2), "shadow_basalt", 0.25)
    obox(b, (0, TOP + 6, 81.0), (8, 8, 1.4), "fire_glow", 0.6)
    # the road from the gate down the crag's face, winding, and on toward the Isenmouthe
    road = [(0, 86), (26, 104), (-18, 124), (30, 146), (-6, 168), (14, 196), (4, 206)]
    pts = []
    for (ax, az), (bx_, bz) in zip(road[:-1], road[1:]):
        n = max(1, int(math.hypot(bx_ - ax, bz - az) / 6))
        for k in range(n):
            t = k / n
            pts.append((ax + (bx_ - ax) * t, az + (bz - az) * t))
    pts.append(road[-1])
    strip(b, pts, 9, lambda x, z: max(crag(x, z), 0.0), "ruin_stone", 0.42, lift=0.8)
    # boulders fallen from the crag about its foot
    for k in range(34):
        a = rng.uniform(0, TAU)
        r = rng.uniform(118, 170)
        x, z = r * math.cos(a), r * math.sin(a) * 1.2
        y = crag(x, z)
        if y < 1:
            continue
        obox(b, (x, y + 2, z), (rng.uniform(6, 14), rng.uniform(5, 10), rng.uniform(6, 14)), "mountain_rock",
             rng.uniform(0.5, 0.8), yaw=rng.uniform(0, TAU))
    return b, [440, 460], TOP + 110


def cirith_ungol(M):
    """RotK VI-1 'The Tower of Cirith Ungol': built by Gondor, set against the mountain's eastern shoulder below the
    cleft, its back to a great cliff, out from which it jutted in pointed bastions one above the other, diminishing as
    they rose, their sheer sides looking north-east and south-east; the topmost tier a turret with a horn of stone.
    About the lowest tier a battlemented wall enclosing a narrow court, its gate on the south-east, where the Two
    Watchers sat, each with three joined bodies and three heads facing outward, inward and across the gateway. A red
    light in its windows. Here +Z is east (into Mordor), +X north. Original design."""
    b = A.Builder(204)
    rng = random.Random(204)
    B, G = "shadow_basalt", "eye_glow"

    def prow(w, zb, zs, zt):
        return [(-w / 2, zb), (w / 2, zb), (w / 2, zs), (0, zt), (-w / 2, zs)]
    # the rock spur the court stands on, a jagged crag falling down the slope in front (no plate hangs over the fall);
    # its back is the map's own mountainside
    court = [(-92, -40), (92, -40), (96, 48), (0, 118), (-96, 48)]
    spur_top = offset_poly(court, 5)
    dense = []                                                     # (the outline every ~14 m, so the crag is not a prism)
    for i in range(len(spur_top)):
        (x0_, z0_), (x1_, z1_) = spur_top[i], spur_top[(i + 1) % len(spur_top)]
        k = max(1, int(math.hypot(x1_ - x0_, z1_ - z0_) / 14))
        dense += [(x0_ + (x1_ - x0_) * t / k, z0_ + (z1_ - z0_) * t / k) for t in range(k)]
    ccx, ccz = centroid(dense)
    rings = [[(x, 0.0, z) for x, z in dense]]
    for k, (grow, dy, fwd) in enumerate(((5, -14, 6), (12, -46, 24), (22, -96, 50), (34, -160, 80))):
        ring = []
        for j, (x, z) in enumerate(dense):
            dx, dz = x - ccx, z - ccz
            ln = math.hypot(dx, dz) or 1
            g = grow * (0.4 + 1.2 * (0.5 + 0.5 * math.sin(j * 1.7 + k * 2.3))) * rng.uniform(0.7, 1.3)
            ring.append((x + dx / ln * g, dy + rng.uniform(-10, 10), z + dz / ln * g + max(dz / ln, 0) * fwd * rng.uniform(0.5, 1.1)))
        rings.append(ring)
    # (in the photo scree, not a "rock" material: the client darkens the Shadow's rock to cinder, and this crag is
    # the Ephel Duath's own grey stone, as the map draws it about the tower)
    loft(b, rings[::-1], "erebor_scree", lambda i: 0.46 + 0.06 * i, cap_top=False)
    prism(b, spur_top, -2, 0.6, "ash_rock", 0.62)
    # three pointed bastions, the lowest the broadest
    tiers = [(108, -66, 6, 52, 0, 62), (80, -66, -8, 26, 62, 108), (54, -66, -20, 2, 108, 146)]
    for k, (w, zb, zs, zt, ya, yb) in enumerate(tiers):
        poly = prow(w, zb, zs, zt)
        y_lo = FOUND if k == 0 else ya
        prism(b, poly, y_lo, yb, B, 0.72 + 0.06 * k, top=False)
        prism(b, offset_poly(poly, -1.5), yb - 0.01, yb, "ash_rock", 0.6)                           # the roof walk
        curtain(b, offset_poly(poly, -1.4), 2.6, yb, yb + 3.2, B, merlon=(2.6, 2.8), shade=0.85)
        # a string-course, and red-lit slit windows in the faces that look north-east and south-east
        prism(b, offset_poly(poly, 1.0), ya + (yb - ya) * 0.86, ya + (yb - ya) * 0.86 + 1.6, B, 0.62, top=False)
        for s_ in (-1, 1):
            p0, p1 = (s_ * w / 2, zs), (0, zt)
            for q in range(3 - k // 2):
                t = (q + 1) / (4 - k // 2)
                x, zz = p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t
                yaw = math.atan2(-(p1[1] - p0[1]), p1[0] - p0[0])
                nx_, nz_ = (p1[1] - p0[1]), -(p1[0] - p0[0])
                ln = math.hypot(nx_, nz_)
                if nz_ < 0:
                    nx_, nz_ = -nx_, -nz_
                obox(b, (x + nx_ / ln * 0.6, ya + (yb - ya) * 0.52, zz + nz_ / ln * 0.6), (2.2, 7.5, 0.6), G, 0.55, yaw=yaw)
    # the turret on the topmost tier, and its horn of stone
    tower(b, 0, -44, 12, 146, 188, B, n=8, taper=0.86, shade=0.88, merlon=(2.4, 3.0))
    obox(b, (0, 172, -33.8), (2.6, 7, 0.6), G, 0.6)
    rings = [_ring(0, 188 + 9 * i, -44 + 0.8 * i * i, 9.6 * (1 - i / 6.5), 9.6 * (1 - i / 6.5), 8) for i in range(6)]
    loft(b, rings, B, lambda i: 0.86 + 0.02 * i, cap_top=False)
    tip = rings[-1]
    pyramid(b, [(q[0], q[2]) for q in tip], tip[0][1], (0, 252, -44 + 34), B, 0.95)     # the horn curving east
    # the court's battlemented wall, its gate in the south-east face (-X, +Z)
    curtain(b, court, 5, 0, 20, B, merlon=(3.0, 3.0), shade=0.8)
    for x, z in court:
        tower(b, x, z, 6.5, 0, 26, B, n=6, taper=0.92, shade=0.78, merlon=(2.0, 2.4))
    (gx0, gz0), (gx1, gz1) = court[3], court[4]
    gx, gz = (gx0 + gx1) / 2, (gz0 + gz1) / 2
    yaw = math.atan2(-(gz1 - gz0), gx1 - gx0)
    ox, oz = -(gz1 - gz0), (gx1 - gx0)
    ln = math.hypot(ox, oz)
    ox, oz = (ox / ln, oz / ln) if oz < 0 or ox < 0 else (-ox / ln, -oz / ln)
    obox(b, (gx, 15, gz), (22, 30, 12), B, 0.74, yaw=yaw)                              # the gate-house
    obox(b, (gx + ox * 6.2, 8, gz + oz * 6.2), (8.5, 15, 0.8), "ash_rock", 0.18, yaw=yaw)   # the dark gateway
    ex, ez = (gx1 - gx0) / math.hypot(gx1 - gx0, gz1 - gz0), (gz1 - gz0) / math.hypot(gx1 - gx0, gz1 - gz0)
    for s_ in (-1, 1):                                                                 # the Two Watchers, seated
        wx, wz = gx + ex * s_ * 9.5 + ox * 9, gz + ez * s_ * 9.5 + oz * 9
        obox(b, (wx, 2.5, wz), (6.5, 5, 6.5), B, 0.7, yaw=yaw)
        obox(b, (wx, 8.5, wz), (5.2, 7, 4.6), B, 0.82, yaw=yaw)
        for h in range(3):
            a = yaw + h * TAU / 3
            obox(b, (wx + 2.0 * math.sin(a), 13.6, wz + 2.0 * math.cos(a)), (2.2, 2.6, 2.2), B, 0.9, yaw=a)
            obox(b, (wx + 3.0 * math.sin(a), 13.8, wz + 3.0 * math.cos(a)), (0.9, 0.6, 0.3), G, 0.5, yaw=a)
    # the path down from the gate to the Morgul road's descent
    drape = [(gx + ox * 20, gz + oz * 20), (gx + ox * 60 - 30, gz + oz * 60), (gx + ox * 110 - 70, gz + oz * 100)]
    for (x0_, z0_), (x1_, z1_) in zip(drape, drape[1:]):
        L = math.hypot(x1_ - x0_, z1_ - z0_)
        obox(b, ((x0_ + x1_) / 2, 0.8, (z0_ + z1_) / 2), (7, 1.0, L + 6), "ash_rock", 0.5,
             yaw=math.atan2(x1_ - x0_, z1_ - z0_))
    b.dark_fn = lambda p: 0.78 + 0.22 * min(max(p.y / 200, 0), 1)
    return b, [520, 500], 300


def morannon(M):
    """TT IV-3 'The Black Gate is Closed', TT IV-2, RotK V-10. The mouth of Cirith Gorgor: the cliffs of the two
    ranges are the atlas's own landform (landforms.js); across the mouth, from cliff to cliff, the rampart of
    stone with its single gate of iron and sentinels' battlements; thrust forward from the mouth two sheer
    hills, black-boned and bare, bored into caves and maggot-holes, the Towers of the Teeth upon them; before
    it the Desolation's slag-heaps and ash-choked pools, and the two great hills of blasted stone and earth
    piled by orc-labour. +Z faces out of the pass. Original design."""
    b = A.Builder(205)
    rng = random.Random(205)
    # ---- the two hills, thrust forward from the cliffs on either side of the mouth
    HX, HZ, HR, HH = 262.0, 96.0, 104.0, 150.0

    def hill_fn(side):
        cx = side * HX

        bx, bz = side * 0.55, -1.0                                    # back, and out toward its cliff
        bl = math.hypot(bx, bz)
        bx, bz = bx / bl, bz / bl

        def prof(r, a):
            # black-boned: sheer ribbed faces, buttresses like great bones; a broken, rocky crown. The hill runs
            # back as a spur into the cliffs of its range, thrust forward from the mouth of the pass.
            ribs = 1 + 0.13 * math.sin(7 * a + side) + 0.06 * math.sin(19 * a + 2 * side) + 0.05 * nz(a * 40, side, 0.5, 3.0)
            dx, dz = r * math.cos(a), r * math.sin(a)
            along, across = dx * bx + dz * bz, -dx * bz + dz * bx
            rr = math.hypot(along / (HR * (1.75 if along > 0 else 1.0)), across / HR) / ribs
            x, z = cx + dx, HZ + dz
            top = HH + 12 * nz(x, z, 0.05, 4.0) - 22 * smooth(0.0, 0.7, rr) + 26 * smooth(0.3, 1.0, along / (HR * 1.75))
            return max(0.0, top * (1 - smooth(0.74, 0.98, rr)) + 16 * (1 - smooth(0.9, 1.12, rr)))   # (and a talus foot)
        return cx, prof
    for side in (-1, 1):
        cx, prof = hill_fn(side)
        radii = [0, 24, 46, 62, 72, 80, 88, 96, 104, 112, 122, 134, 148, 164, 180, 196, 212]
        polar_field(b, cx, HZ, radii, 72, prof, lambda c, n: "dark_rock",
                    shade_fn=lambda c, n: 0.3 + 0.7 * max(n.y, 0) ** 1.3, centre_h=HH, skip_flat=True, skirt=None)
        # a hundred caves and maggot-holes in its feet
        for k in range(80):
            a = rng.uniform(0, TAU)
            y = rng.uniform(4, 110)
            r = 214.0
            while r > 5 and prof(r, a) < y:
                r -= 1.5
            if r <= 5:
                continue
            ox, oz = math.cos(a), math.sin(a)
            px, pz = cx + (r + 1.2) * ox, HZ + (r + 1.2) * oz
            w, hh = rng.uniform(3.5, 8), rng.uniform(4, 9)
            tx, tz = -oz, ox
            b.face([(px - tx * w / 2, y, pz - tz * w / 2), (px + tx * w / 2, y, pz + tz * w / 2),
                    (px + tx * w * 0.4, y + hh, pz + tz * w * 0.4), (px - tx * w * 0.4, y + hh, pz - tz * w * 0.4)],
                   "dark_rock", 0.05, d=(ox, 0.2, oz))
        # the Tooth: a tall square tower, its windows full of sleepless eyes, staring north and east and west
        ty = HH - 16
        tower(b, cx, HZ, 27, ty - 10, ty + 176, "shadow_basalt", n=4, taper=0.8, a0=math.pi / 4, crown=(3.5, 12),
              merlon=(5, 7))
        tower(b, cx, HZ, 12, ty + 176, ty + 214, "shadow_basalt", n=4, taper=0.85, a0=math.pi / 4, merlon=(3, 4))
        for face in range(4):
            fa = face * math.pi / 2                                   # each face of the square tower
            nx_, nz_ = math.sin(fa), math.cos(fa)
            for q in range(4):
                yy = ty + 50 + q * 30
                half = 27 * (1 - (yy - ty + 10) / 186 * 0.2) * 0.707
                for col in (-1, 0, 1):
                    if q % 2 and col == 0:
                        continue
                    wx = cx + nx_ * (half + 0.6) + nz_ * col * 9
                    wz = HZ + nz_ * (half + 0.6) - nx_ * col * 9
                    obox(b, (wx, yy, wz), (2.8, 7, 2.8), "eye_glow", 0.55)
    # ---- the rampart across the mouth, from cliff to cliff (its ends run into the map's cliffs)
    WALL_X, WT, WH = 246.0, 28.0, 66.0
    for side in (-1, 1):
        x0, x1 = (-WALL_X, -46.0) if side < 0 else (46.0, WALL_X)
        obox(b, ((x0 + x1) / 2, (FOUND + WH) / 2, 0), (x1 - x0, WH - FOUND, WT), "shadow_basalt", 0.8)
        obox(b, ((x0 + x1) / 2, WH + 1.2, -4), (x1 - x0, 2.4, WT - 10), "shadow_basalt", 0.62)     # the sentinels' walk
        for q in range(int((x1 - x0) // 10)):
            obox(b, (x0 + 5 + q * 10, WH + 4, WT / 2 - 2), (6, 8, 4), "shadow_basalt", 0.9)
        for q in range(6):                                               # buttresses, iron-spiked
            bx = x0 + 16 + q * (x1 - x0 - 32) / 5
            prism(b, [(bx - 6, WT / 2), (bx + 6, WT / 2), (bx + 5, WT / 2 + 9), (bx - 5, WT / 2 + 9)], FOUND, WH - 6,
                  "shadow_basalt", 0.7,
                  poly_top=[(bx - 5, WT / 2), (bx + 5, WT / 2), (bx + 4, WT / 2 + 3), (bx - 4, WT / 2 + 3)])
            spike(b, bx, WH + 2, WT / 2 + 1, 3.0, 22, "shadow_iron", lean=(0, 6))
        for q in range(3):                                               # braziers on the walk
            obox(b, (x0 + 40 + q * (x1 - x0 - 80) / 2, WH + 3.5, -6), (3, 3, 3), "eye_glow", 0.9)
    # ---- the gate: a gatehouse between two towers, one gate of iron in two leaves
    obox(b, (0, (FOUND + 84) / 2, -2), (92, 84 - FOUND, 40), "shadow_basalt", 0.85)
    for q in range(9):
        obox(b, (-40 + q * 10, 88, 16), (6, 8, 4), "shadow_basalt", 0.9)
    for x in (-50, 50):
        tower(b, x, 0, 13, FOUND, 118, "shadow_basalt", n=4, taper=0.86, a0=math.pi / 4, crown=(2.5, 8), merlon=(4, 5))
        spike(b, x, 118, 0, 6, 34, "shadow_iron")
        obox(b, (x, 100, 12.4), (3, 7, 1.2), "eye_glow", 0.8)
    obox(b, (0, 30, 18.2), (52, 64, 1.4), "shadow_basalt", 0.3)            # the deep arch the gate stands in
    for x in (-12.6, 12.6):
        obox(b, (x, 28, 19.4), (24.6, 56, 2.6), "shadow_iron", 0.8)
        for q in range(6):
            obox(b, (x, 4 + q * 9.6, 21), (24.6, 1.6, 1.4), "shadow_iron", 1.0)
        for q in range(3):
            obox(b, (x + (q - 1) * 7.5, 28, 21.2), (1.4, 54, 1.4), "shadow_iron", 1.0)
    for q in range(5):                                                   # spikes over the gate
        spike(b, -24 + q * 12, 84, 17, 2.6, 18, "shadow_iron", lean=(0, 5))
    # ---- the Desolation before the gate: slag-heaps, cones of fire-blasted earth, ash-choked pools
    for (x, z, r, h) in [(-150, 300, 58, 36), (142, 326, 52, 30)]:       # the two hills of blasted stone and earth

        def mound(rr, a, r=r, h=h, x=x, z=z):
            k = rr / (r * (1 + 0.12 * math.sin(5 * a + x)))
            return max(0.0, h * (1 - smooth(0.25, 1.0, k)) + 2 * nz(rr * math.cos(a) + x, rr * math.sin(a) + z, 0.08, 6.0)
                       * (1 - smooth(0.7, 1.0, k)))
        polar_field(b, x, z, [0, 14, 28, 40, 50, r * 1.13], 24, mound, lambda c, n: "dark_rock",
                    shade_fn=lambda c, n: 0.36 + 0.5 * max(n.y, 0), centre_h=h, skip_flat=True, skirt=None)
    placed = 0
    tries = 0
    while placed < 16 and tries < 400:
        tries += 1
        x, z = rng.uniform(-340, 340), rng.uniform(180, 370)
        if abs(x) < 46 or any(math.hypot(x - px, z - pz) < pr + 26 for (px, pz, pr) in
                              [(-HX, HZ, 125), (HX, HZ, 125), (-HX * 1.25, HZ - 120, 120), (HX * 1.25, HZ - 120, 120),
                               (-150, 300, 58), (142, 326, 52)]):
            continue
        r, h = rng.uniform(9, 22), rng.uniform(7, 24)
        pyramid(b, ngon(x, z, r, 9, rng.random(), jitter=0.2, rng=rng), FOUND * 0.2,
                (x + rng.uniform(-3, 3), h, z + rng.uniform(-3, 3)), "dark_rock", rng.uniform(0.4, 0.62))
        placed += 1
    for k in range(7):
        x, z = rng.choice((-1, 1)) * rng.uniform(70, 330), rng.uniform(170, 360)
        b.face([(px, 0.5, pz) for (px, pz) in ngon(x, z, rng.uniform(10, 22), 10, rng.random(), jitter=0.25, rng=rng)],
               "dark_rock", 0.16, d=(0, 1, 0))
    return b, [760, 760], 400


def dol_guldur(M):
    """The Hobbit ch. 7, LotR Appendix A/B, UT: the fortress on the summit of Amon Lanc, the Naked Hill of southern
    Mirkwood. The hill itself is the atlas's landform (landforms.js amonLanc): the summit's level top is y = 0.
    Walls and towers of black stone about a great keep and its tower; bare broken rock and scree about the walls."""
    b = A.Builder(206)
    rng = random.Random(206)
    Y = 0.0
    # the naked rock of the summit: crags and scree outside the walls, half-buried in the hilltop
    for k in range(26):
        a = rng.uniform(0, TAU)
        r = rng.uniform(172, 215)
        x, z = r * math.cos(a), r * math.sin(a)
        if abs(x) < 26 and z > 120:
            continue                                                      # (the way to the gate)
        rr, hh = rng.uniform(7, 16), rng.uniform(6, 20)
        pyramid(b, ngon(x, z, rr, 6, rng.random(), jitter=0.3, rng=rng), FOUND,
                (x + rng.uniform(-4, 4), Y + hh, z + rng.uniform(-4, 4)), "ash_rock", rng.uniform(0.5, 0.75))
    b.rubble(0, 0, 210, 40, Y, "ash_rock", (2, 6), 0.6)
    poly = ngon(0, 0, 150, 8, 0.4, jitter=0.07, rng=rng)
    curtain(b, poly, 11, Y - 20, Y + 34, "shadow_basalt", merlon=(5, 5))
    for (x, z) in poly:
        tower(b, x, z, 14, Y - 20, Y + 62, "shadow_basalt", n=6, taper=0.8, roof="shadow_iron", roof_h=34, spikes=3,
              spike_mat="shadow_iron")
    # an inner ring of walls and towers about the keep
    inner = ngon(0, 0, 96, 6, 0.1, jitter=0.05, rng=rng)
    curtain(b, inner, 9, Y - 10, Y + 52, "shadow_basalt", merlon=(4, 4))
    for (x, z) in inner:
        tower(b, x, z, 11, Y - 10, Y + 84 + rng.uniform(-6, 10), "shadow_basalt", n=6, taper=0.78, roof="shadow_iron",
              roof_h=30, spikes=3, spike_mat="shadow_iron", a0=rng.random())
    # the keep in three stepped tiers, lesser spires about it, the tall tower crowned with iron
    tower(b, 0, 0, 52, Y - 10, Y + 96, "shadow_basalt", n=8, taper=0.86, crown=(4, 9), merlon=(6, 7))
    tower(b, 0, 0, 36, Y + 96, Y + 150, "shadow_basalt", n=8, taper=0.88, crown=(3, 7), merlon=(5, 6), shade=0.92)
    for q in range(4):
        a = math.pi / 4 + TAU * q / 4
        tx, tz = 34 * math.cos(a), 34 * math.sin(a)
        tower(b, tx, tz, 9, Y + 96, Y + 150 + rng.uniform(14, 34), "shadow_basalt", n=6, taper=0.7, roof="shadow_iron",
              roof_h=28, spikes=2, spike_mat="shadow_iron", a0=a)
    tower(b, 4, -4, 22, Y + 150, Y + 236, "shadow_basalt", n=6, taper=0.7, roof="shadow_iron", roof_h=72, spikes=6,
          spike_mat="shadow_iron")
    obox(b, (4, Y + 206, 13.6), (6, 14, 1.2), "eye_glow", 0.9)
    for q in range(8):                                                   # slit windows, faintly lit
        a = math.pi / 2 + TAU * q / 8
        for yy in (Y + 40, Y + 70):
            rr = 52 * 0.9 * math.cos(math.pi / 8) + 0.6
            obox(b, (rr * math.cos(a), yy, rr * math.sin(a)), (3, 10, 1.0), "eye_glow", 0.3, yaw=-a + math.pi / 2)
    # the gate-house between two towers, on the way up from the south
    obox(b, (0, Y + 12, 150), (34, 50, 18), "shadow_basalt", 0.8)
    for sx in (-1, 1):
        tower(b, sx * 24, 152, 12, Y - 10, Y + 74, "shadow_basalt", n=6, taper=0.8, roof="shadow_iron", roof_h=30,
              spikes=3, spike_mat="shadow_iron")
    obox(b, (0, Y + 10, 159.4), (14, 22, 1.0), "shadow_iron", 0.4)
    b.dark_fn = lambda p: 0.66 + 0.34 * min(max((p.y + 28) / 200, 0), 1)
    return b, [440, 440], Y + 310


def carn_dum(M):
    b = A.Builder(207)
    rng = random.Random(207)
    rock_shell(b, 0, -150, 1000, 560, 460, 160, 15.0, "mountain_rock", nx=36, snow_mat="snow", snow_y=280)
    polar_field(b, 0, 0, [0, 170, 230, 300, 380], 40,
                lambda r, a: 96 * (1 - smooth(200, 380, r)) + 5 * nz(r * math.cos(a), r * math.sin(a), 0.03, 16.0),
                lambda c, n: "mountain_rock", centre_h=96, shade_fn=lambda c, n: 0.45 + 0.55 * max(n.y, 0))
    Y = 96
    poly = [(-170, -120), (170, -120), (205, 50), (95, 150), (-95, 150), (-205, 50)]
    curtain(b, poly, 12, Y - 16, None, "shadow_basalt",
            heights=lambda s, x, z: Y + (8 if 0.35 < s < 0.52 else rng.uniform(22, 38)), shade=0.85)
    for k, (x, z) in enumerate(poly):
        broken = k in (2, 4)
        tower(b, x, z, 17, Y - 16, Y + (32 if broken else 70), "shadow_basalt", n=6, taper=0.82,
              merlon=None if broken else (4.5, 6))
        if broken:
            b.rubble(x + 22, z + 10, 24, 8, Y, "shadow_basalt", (3, 9), 0.75)
    tower(b, 0, -40, 50, Y - 12, Y + 110, "shadow_basalt", n=8, taper=0.85, crown=(3, 9), merlon=(5.5, 7))
    tower(b, 0, -40, 21, Y + 110, Y + 175, "shadow_basalt", n=6, taper=0.6)
    b.rubble(46, -6, 34, 7, Y, "shadow_basalt", (4, 10), 0.7)
    return b, [1000, 1000], 430


def orodruin(M):
    b = A.Builder(208)
    rng = random.Random(208)
    breach = 2.5                                     # the broken side of the cone

    def prof(r, a):
        x, z = r * math.cos(a), r * math.sin(a)
        rough = 1 + 0.07 * nz(x, z, 0.0018, 21.0) + 0.04 * nz(x, z, 0.006, 22.0)
        gully = 0.018 * math.sin(a * 29 + 3 * nz(x, z, 0.001, 23.0)) * smooth(400, 1400, r)
        if r >= 1800:                               # the huge base, ~900 m high
            t = (r - 1800) / 2400
            h = 900 * (1 - t) ** 1.25 * (0.92 + 0.08 * math.cos(a * 3 + 1))
        elif r >= 380:                              # the cone, half as high again
            t = (r - 380) / 1420
            h = 900 + 470 * (1 - t) ** 0.8
            h -= 170 * max(0.0, math.cos(a - breach)) ** 8 * (1 - t) ** 0.5
        else:                                       # the crater
            rim = 1370 - 170 * max(0.0, math.cos(a - breach)) ** 8
            h = rim - 150 * (1 - r / 380) ** 0.6
        return max(0.0, h * (rough + gully))

    def matf(c, n):
        r = math.hypot(c.x, c.z)
        if r < 330:
            return "lava_glow"
        return "dark_rock" if (r < 1800 and n.y < 0.85) or r < 520 else "ash_rock"
    radii = [0, 150, 280, 350, 400, 470, 560, 680, 820, 980, 1160, 1360, 1580, 1780, 1920, 2150, 2450, 2800, 3200,
             3650, 4200]
    polar_field(b, 0, 0, radii, 128, prof, matf, shade_fn=lambda c, n: 0.35 + 0.65 * max(n.y, 0) ** 1.3,
                centre_h=1080)

    def hxz(x, z):
        return prof(math.hypot(x, z), math.atan2(z, x))
    # rivers of fire running down from the breach and from fissures in the cone
    for k, (a0, r0, r1, w0) in enumerate([(breach, 380, 3300, 90), (breach + 0.5, 700, 2600, 50),
                                          (breach - 0.6, 900, 2400, 46), (0.4, 1000, 2100, 36), (4.3, 800, 2900, 44)]):
        path, steps = [], 26
        for i in range(steps + 1):
            r = r0 + (r1 - r0) * i / steps
            a = a0 + 0.12 * math.sin(r / 380.0 + k) + 0.05 * nz(r, k, 0.004, 24.0)
            path.append((r * math.cos(a), r * math.sin(a)))
        drape_ribbon(b, path, lambda t, w0=w0: w0 * (1.0 - 0.75 * t) + 6, hxz, "lava_glow", lift=14.0)
    # Sammath Naur: a doorway on the east side of the cone with fire within
    r = 1000
    yy = prof(r, 0.0)
    obox(b, (r - 10, yy + 12, 0), (60, 50, 80), "dark_rock", 0.4)
    obox(b, (r + 20.5, yy + 6, 0), (2, 24, 16), "lava_glow", 1.0)
    # the dark plume over the crater
    for k in range(7):
        c = Vector((-40 + k * 30 + 20 * math.sin(k), 1420 + k * 70, -20 * k))
        b.boulder(c, 120 + k * 22, "smoke", 0.22 + 0.05 * k)
    return b, [8400, 8400], 1370


def erebor_gate(M):
    b = A.Builder(209)
    rng = random.Random(209)
    rock_shell(b, 0, -30, 640, 520, 380, 150, 32.0, "mountain_rock", nx=32)
    # the gate: dressed stone, a great dark arch, pillars, terrace, the stream pouring out
    obox(b, (0, 46, -26), (130, 100, 18), "dwarf_stone", 0.9)
    obox(b, (0, 28, -16.6), (42, 56, 1.2), "mountain_rock", 0.06)
    for x in (-32, 32):
        obox(b, (x, 40, -14), (16, 92, 12), "dwarf_stone", 1.0)
    obox(b, (0, 92, -14), (100, 12, 14), "dwarf_stone", 0.95)
    for x in (-58, 58):
        obox(b, (x, 34, -12), (12, 80, 10), "dwarf_stone", 0.85)
    obox(b, (0, 0.8, 26), (160, 3.6, 76), "dwarf_stone", 0.85)
    pts = [(0, -16), (8, 70), (-20, 190), (16, 320), (44, 450), (24, 560)]
    for (xa, za), (xb, zb) in zip(pts[:-1], pts[1:]):
        L = math.hypot(xb - xa, zb - za)
        obox(b, ((xa + xb) / 2, 1.4, (za + zb) / 2), (16, 1.2, L + 8), "water", 1.0, yaw=math.atan2(xb - xa, zb - za))
    # ruined Dale in the valley ahead
    for k in range(18):
        a = rng.uniform(0, TAU)
        rr = 120 * math.sqrt(rng.random())
        cx, cz = 70 + rr * math.cos(a), 560 + rr * math.sin(a) * 0.8
        ruin_block(b, cx, cz, rng.uniform(18, 32), rng.uniform(14, 22), rng.uniform(7, 18), "dwarf_stone", rng,
                   yaw=rng.uniform(0, 1), rubble=k % 3 == 0)
    for k in range(5):
        a = TAU * k / 5 + 0.3
        A.ring_wall(b, ngon(70 + 150 * math.cos(a), 560 + 118 * math.sin(a), 11, 10), 3, 0,
                    lambda s, x, z: rng.uniform(8, 28), "dwarf_stone", seg=5)
    return b, [800, 1300], 480


def moria_gate(M):
    """FR II-4: the Walls of Moria, sheer cliffs in the mountains' flank, the dark still lake of the dammed Sirannon
    before them, two great holly trees at the cliff's foot where the Doors stand: a smooth face of grey stone without
    mark or line until it is named, then the silver tracery of ithildin, an arch of letters over two pillars, two trees
    with crescent moons, a crown of seven stars, the star of the House of Fëanor (drawn faint and simple here). Out of
    the water the Watcher's pale arms reach for the Doors."""
    b = A.Builder(210)
    rng = random.Random(210)
    FZ = -14.0                                                               # the cliff's foot, where the Doors are

    def front(x):                                                            # the face, ribbed, dressed flat at the Doors
        rib = 5.5 * abs(math.sin(x / 10.0 + 2.2 * nz(x, 0, 0.02, 41.3))) + 6 * nz(x, 0, 0.012, 41.9)
        return FZ - rib * smooth(30, 46, abs(x))

    def cliff(x, z):
        dz = front(x) - z
        if dz < -2.5:
            return 0.0
        H = 128 * (0.86 + 0.28 * nz(x, 0, 0.011, 42.4)) * (1 - smooth(90, 250, abs(x)) ** 0.8)
        sheer = smooth(-2.5, 2.5, dz)
        y = H * (0.78 * sheer + 0.6 * smooth(6, 170, dz))                     # sheer, then climbing on into the mountain
        y += (14 * nz(x, z, 0.03, 43.1) + 22 * (1 - abs(nz(x, z, 0.012, 43.7)))) * smooth(4, 30, dz)   # crags on top
        return max(0.0, y)
    xs = lin(-260, 260, 104)
    zs = sorted(set([round(z, 3) for z in lin(-190, -50, 14) + lin(-50, -24, 8) + lin(-24, -6, 12) + lin(-6, 30, 6)]))
    field(b, xs, zs, cliff, lambda c, n: "mountain_rock",
          # (tops no brighter than the map's own grey mountains about it: lit full, they stood out as a pale mound)
          shade_fn=lambda c, n: (0.6 + 0.22 * max(n.y, 0) ** 1.4) * (0.88 + 0.24 * nz(c.x, c.y, 0.05, 44.0)))
    # The Doors: a smooth face (no frame: they cannot be seen until named), and on it the ithildin, faint.
    obox(b, (0, 30, FZ + 0.4), (34, 60, 1.0), "dwarf_stone", 0.62)
    SIL = "dwarf_stone"                                                     # (pale against the darker face)

    def line(p0, p1, w=0.7):
        tube(b, (p0[0], p0[1], FZ + 1.05), (p1[0], p1[1], FZ + 1.05), w * 0.5, w * 0.5, 4, SIL, 1.25)
    for s in (-1, 1):                                                        # two pillars with capitals
        line((s * 11, 2), (s * 11, 38))
        line((s * 13.5, 38.5), (s * 8.5, 38.5))
    arc = [(14 * math.cos(math.pi * k / 10), 40 + 16 * math.sin(math.pi * k / 10)) for k in range(11)]
    for p0, p1 in zip(arc[:-1], arc[1:]):                                    # the arch of letters
        line(p0, p1)
    arc2 = [(11.5 * math.cos(math.pi * k / 10), 40 + 13 * math.sin(math.pi * k / 10)) for k in range(11)]
    for p0, p1 in zip(arc2[:-1], arc2[1:]):
        line(p0, p1, 0.4)
    for s in (-1, 1):                                                        # the two trees, their boughs
        line((s * 7, 2), (s * 7, 30), 0.6)
        for k in range(4):
            y = 14 + k * 5
            line((s * 7, y), (s * 7 + s * (3.6 - k * 0.6), y + 3), 0.45)
            line((s * 7, y), (s * 7 - s * (3.6 - k * 0.6), y + 3), 0.45)
    for k in range(8):                                                       # the star
        a = math.tau * k / 8
        line((0, 31), (4.2 * math.cos(a), 31 + 4.2 * math.sin(a)), 0.45)
    for k in range(7):                                                       # the crown of seven stars
        a = math.pi * (0.2 + 0.6 * k / 6)
        obox(b, (8.5 * math.cos(a), 41 + 5.5 * math.sin(a), FZ + 1.05), (0.9, 0.9, 0.3), SIL, 0.85)
    line((-2.4, 19), (2.4, 19), 1.0)                                         # the anvil and hammer
    line((0, 17), (0, 19))
    # the shelf before the Doors, a few broken steps down to the water
    obox(b, (0, 1.2, FZ + 9), (56, 2.4, 18), "dwarf_stone", 0.78)
    for k in range(4):
        obox(b, (0, 0.6 - k * 0.7, FZ + 19 + k * 3.2), (30 - k * 3, 1.4, 3.4), "dwarf_stone", 0.72 - k * 0.03)
    for x in (-34, 34):                                                      # the two holly trees, their roots in the lake
        tube(b, (x, 0, FZ + 12), (x, 16, FZ + 12), 1.6, 1.1, 6, "holly", 0.4)
        for k, (r, y) in enumerate([(11, 8), (9.5, 15), (7.5, 22), (5, 29)]):
            pyramid(b, ngon(x, FZ + 12, r, 8, k * 0.45, jitter=0.12, rng=rng), y, (x, y + 10, FZ + 12), "holly",
                    0.72 + 0.09 * k)
    # The dark still lake before the Doors where the Sirannon was dammed (FR II-4): a rough-edged black water, and out
    # of it the Watcher's arms, long and sinuous, pale-green and glowing, reaching for the Doors.
    rim = []
    for k in range(32):
        a = TAU * k / 32
        r = 80 * (1 + 0.13 * math.sin(3 * a + 1.0) + 0.08 * math.sin(5 * a + 2.2) + 0.05 * math.sin(9 * a + 0.4))
        rim.append((6 + r * 1.5 * math.cos(a), 0.7, 112 + r * 0.92 * math.sin(a)))
    for k in range(len(rim)):
        b.face([(6, 0.7, 112), rim[(k + 1) % len(rim)], rim[k]], "mountain_rock", 0.07, d=(0, 1, 0))
    for q in range(9):
        x0, z0 = rng.uniform(-50, 60), rng.uniform(70, 140)
        h = rng.uniform(18, 34)
        tx, tz = rng.uniform(-24, 24), rng.uniform(-6, 30)                 # where it reaches, toward the Doors
        pts = []
        for k in range(9):
            t = k / 8
            lift = math.sin(math.pi * min(t * 1.3, 1.0)) * h                 # up out of the water, over, and down
            curl = 9 * math.sin(t * 7 + q)
            pts.append((x0 + (tx - x0) * t + curl * 0.4, 0.4 + lift, z0 + (tz - z0) * t + curl * 0.3))
        for k in range(8):
            r0, r1 = 2.0 * (1 - k / 9) + 0.35, 2.0 * (1 - (k + 1) / 9) + 0.35
            tube(b, pts[k], pts[k + 1], r0, r1, 6, "morgul_glow", 0.42)
    # boulders fallen from the walls along the strip of land at their foot
    for _ in range(26):
        x = rng.uniform(-220, 220)
        if abs(x) < 50:
            continue
        z = front(x) + rng.uniform(4, 22)
        b.boulder(Vector((x, 1, z)), rng.uniform(2.5, 6.5), "mountain_rock", rng.uniform(0.55, 0.8))
    return b, [520, 380], 250


def iron_hills_hall(M):
    """The Hobbit ch. 17, LotR Appendix A III: Dáin's halls in the Iron Hills, where the Dwarves mined and smithed
    iron. A gate cut into a bay of the hills' southern face (original design): pilasters and a heavy lintel, the forge-
    light within; a stair down to a walled terrace with two forges and their smoking chimneys; mine-adits in the hill-
    sides above rust-red spoil heaps; a road going south. Worn grey hills behind, heath on their gentler slopes."""
    b = TintBuilder(211)
    rng = random.Random(211)
    ROCK = RGB(0.86, 0.82, 0.76)
    HEATH = RGB(0.5, 0.62, 0.36)                                            # (the map's own green about it)
    STONE = RGB(0.92, 0.88, 0.82)
    FZ = -30.0                                                               # the cliff's foot behind the terrace

    def bay(x):                                                              # the face swinging forward either side
        return FZ + 0.0016 * x * x + 6 * nz(x, 0, 0.03, 21.5)

    def hills(x, z):
        dz = bay(x) - z
        crest = 132 + 34 * nz(x, z, 0.006, 21.0) + 18 * (1 - abs(nz(x, z, 0.018, 22.0)))
        y = crest * smooth(-4, 150, dz) ** 0.75
        face = (1 - smooth(60, 150, abs(x))) * smooth(-3, 3, dz)             # the steep face over the gate
        y = max(y, (96 + 10 * nz(x, 0, 0.05, 22.5)) * face + 0.3 * y)
        # (fading wide at the sides and back into the map's own low green hills: cut short, the piece stood as a loaf)
        y *= (1 - smooth(90, 348, abs(x))) * (1 - smooth(-170, -298, z))
        y += 4 * nz(x, z, 0.05, 23.0) * smooth(0, 30, y)
        return max(0.0, y)

    def shade(c, n):
        up = max(n.y, 0.0)
        var = 0.86 + 0.24 * nz(c.x, c.z, 0.02, 24.0)
        if up > 0.6 + 0.1 * nz(c.x, c.z, 0.03, 24.5) and c.y > 2:
            return HEATH * (0.85 * var)
        return ROCK * ((0.6 + 0.4 * up ** 1.3) * var)
    xs = lin(-350, 350, 96)
    zs = sorted(set([round(z, 3) for z in lin(-300, -60, 18) + lin(-60, -20, 10) + lin(-20, 160, 12)]))
    field(b, xs, zs, hills, lambda c, n: "erebor_rock", shade_fn=shade)

    # The gate: a dark doorway with the forge-light deep inside, square pilasters, a heavy lintel and a stepped gable.
    T0, DW, DH = 8.0, 13.0, 40.0
    obox(b, (0, T0 + 30, FZ + 1), (84, 64, 6), "dwarf_stone", STONE * 0.8)                 # the dressed face
    obox(b, (0, T0 + DH / 2, FZ + 4.1), (2 * DW, DH, 0.6), "map_paint", DARK_C)
    obox(b, (0, T0 + DH * 0.3, FZ + 4.3), (2 * DW - 8, DH * 0.5, 0.4), "fire_glow", 0.5)    # the forges' light within
    for sx in (-1, 1):
        obox(b, (sx * (DW + 4.5), T0 + 22, FZ + 5.5), (9, 44, 5), "dwarf_stone", STONE)
        obox(b, (sx * (DW + 4.5), T0 + 45.5, FZ + 6), (12, 3.5, 6), "dwarf_stone", STONE * 1.03)
        obox(b, (sx * 32, T0 + 26, FZ + 4.3), (2.4, 20, 0.6), "map_paint", DARK_C)          # slit windows
        obox(b, (sx * 32, T0 + 50, FZ + 4.3), (2.4, 8, 0.6), "fire_glow", 0.45)
    obox(b, (0, T0 + 49, FZ + 6), (50, 7, 6.5), "dwarf_stone", STONE * 1.04)                # the lintel
    for k, w in enumerate((40, 28, 16)):                                                     # a stepped gable
        obox(b, (0, T0 + 55.5 + k * 6, FZ + 5), (w, 6, 4.5), "dwarf_stone", STONE * (1.0 - 0.04 * k))
    for k in range(9):                                                                       # runes on the lintel
        obox(b, (-18 + k * 4.5, T0 + 49, FZ + 9.3), (1.6, 3.2, 0.3), "map_paint", DARK_C * 3)
    # The stair down and the terrace with its parapet; two forges either side, chimneys smoking.
    ZT0, ZT1, XT = FZ + 6, FZ + 96, 108.0
    for k in range(6):
        obox(b, (0, T0 - 1 - k * 1.2, FZ + 9 + k * 3), (34 + k * 2, 2.4, 3.2), "dwarf_stone", STONE * (0.9 - 0.02 * k))
    prism(b, [(-XT, ZT0), (XT, ZT0), (XT, ZT1), (-XT, ZT1)], FOUND, 1.2, "dwarf_stone", STONE * 0.72,
          top_shade=STONE * 0.86)
    for (x0, z0, x1, z1) in ((-XT, ZT1, -14, ZT1), (14, ZT1, XT, ZT1), (-XT, ZT0, -XT, ZT1), (XT, ZT0, XT, ZT1)):
        L = math.hypot(x1 - x0, z1 - z0)
        obox(b, ((x0 + x1) / 2, 2.8, (z0 + z1) / 2), (L + 2.6 if z0 == z1 else 2.6, 3.2, 2.6 if z0 == z1 else L),
             "dwarf_stone", STONE * 0.94)
    for sx in (-1, 1):
        x, z = sx * 70, FZ + 50
        obox(b, (x, 9, z), (38, 16, 28), "dwarf_stone", STONE * 0.86)
        prism(b, [(x - 21, z - 16), (x + 21, z - 16), (x + 21, z + 16), (x - 21, z + 16)], 17, 18, "map_paint",
              RGB(0.3, 0.29, 0.3), top=False)
        for s2 in (-1, 1):                                                                   # a pitched roof of slate
            b.face([(x - 21, 17, z + s2 * 16), (x + 21, 17, z + s2 * 16), (x + 21, 28, z), (x - 21, 28, z)], "map_paint",
                   RGB(0.34, 0.33, 0.34) * (0.85 if s2 < 0 else 1.0), d=(0, 0.8, s2))
        for s2 in (-1, 1):
            b.face([(x + s2 * 21, 17, z - 16), (x + s2 * 21, 17, z + 16), (x + s2 * 21, 28, z)], "dwarf_stone",
                   STONE * 0.8, d=(s2, 0, 0))
        obox(b, (x - sx * 6, 6, z + 14.2), (10, 11, 0.6), "fire_glow", 0.95)                 # the forge's open door
        obox(b, (x + sx * 9, 6.5, z + 14.2), (4, 4, 0.6), "fire_glow", 0.7)
        cx = x + sx * 12
        obox(b, (cx, 26, z - 6), (6, 30, 6), "dwarf_stone", STONE * 0.9)                     # the chimney
        for q in range(4):
            b.boulder(Vector((cx + q * 3.5 * sx, 46 + q * 12, z - 6 - q * 3)), 5 + q * 3, "map_paint",
                      RGB(0.42, 0.41, 0.41) * (1.05 - 0.08 * q))
        for k in range(5):                                                                    # ingots and ore stacked
            obox(b, (x - 14 + k * 7, 1.9, z + 22), (5, 1.4, 3), "map_paint", RGB(0.36, 0.33, 0.32))
    # Mine-adits in the hills, each over a spoil heap of rust-red ore and waste, a track down from it.
    for (x, h) in ((-190, 0.55), (172, 0.62), (-260, 0.4)):
        z = bay(x) - 2
        y = hills(x, z + 6)
        fz = z + 4
        obox(b, (x, y + 7, fz), (13, 15, 4), "dwarf_stone", STONE * 0.82)
        obox(b, (x, y + 5, fz + 2.1), (7, 10, 0.4), "map_paint", DARK_C)
        for k in range(5):
            r = 10 - k * 1.3
            b.boulder(Vector((x + rng.uniform(-4, 4), y - 2 + k * 0.2, fz + 10 + k * 7)), r, "erebor_rock",
                      RGB(0.72, 0.42, 0.3) * rng.uniform(0.85, 1.05))
        strip(b, resample([(x, fz + 40), (x * 0.8, fz + 110), (x * 0.45, ZT1 + 40), (0, ZT1 + 70)], 10), 5,
              lambda a, c: max(hills(a, c), 0.0), "map_paint", RGB(0.5, 0.45, 0.38), lift=0.5)
    # The road south from the terrace.
    strip(b, resample([(0, ZT1), (0, ZT1 + 40), (-12, 150), (-6, 230)], 8), 11, lambda a, c: max(hills(a, c), 0.0),
          "map_paint", RGB(0.55, 0.5, 0.42), lift=0.4)
    return b, [700, 460], 300


def loft(b, rings, mat, shade=1.0, cap_top=True, cap_bottom=False, centre=None):
    """Join closed rings of points (each the same count, in order) with quads; `shade` a number or fn(ring_index)."""
    n = len(rings[0])
    sh = shade if callable(shade) else (lambda i: shade)
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        mid = centre or (sum((Vector(p) for p in r0 + r1), Vector()) / (2 * n))
        for j in range(n):
            k = (j + 1) % n
            b.face([r0[j], r0[k], r1[k], r1[j]], mat, sh(i), away=(mid.x, r0[j][1] * 0.5 + r1[j][1] * 0.5, mid.z))
    if cap_top:
        b.face(rings[-1], mat, sh(len(rings) - 1), d=(0, 1, 0))
    if cap_bottom:
        b.face(rings[0], mat, sh(0), d=(0, -1, 0))


def _ring(cx, y, cz, rx, rz, n=12, fn=None, a0=0.0):
    """An ellipse ring at height y; fn(a) -> radius factor (folds, a flat back)."""
    out = []
    for j in range(n):
        a = a0 + TAU * j / n
        k = fn(a) if fn else 1.0
        out.append((cx + rx * k * math.cos(a), y, cz + rz * k * math.sin(a)))
    return out


def _limb(b, pts, radii, mat, shade, n=7):
    """A tapering limb through points (Vectors), one ring per point, square to the limb."""
    rings = []
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        ref = Vector((0, 1, 0)) if abs(t.y) < 0.9 else Vector((1, 0, 0))
        u = t.cross(ref).normalized()
        v = t.cross(u).normalized()
        rings.append([tuple(p + (u * math.cos(TAU * j / n) + v * math.sin(TAU * j / n)) * radii[i]) for j in range(n)])
    loft(b, rings, mat, shade, cap_top=True, cap_bottom=True, centre=None)


def _figure(b, cx, cz, y0, rng):
    """A colossal king (~105 m), facing +Z: a long robe falling in folds over a carved plinth, a belt, a mailed chest
    and broad shoulders, a cloak hanging behind; the left hand (+X: facing +Z, his left is +X) raised palm outward
    in warning, the right holding a great axe upright; a helm with a cheek-guard and a crumbling crown, a beard,
    dim eyes and a crannied brow (FR II-9). Stylised, original."""
    S = "argonath_stone"
    # the plinth carved from the pinnacle's top
    prism(b, ngon(cx, cz, 17.5, 10, 0.1), y0 - 1, y0 + 4, S, 0.7)
    prism(b, ngon(cx, cz, 16, 10, 0.1), y0 + 4, y0 + 6, S, 0.82)
    # the robe, its folds deeper in front, its back flatter under the cloak; feet peeping out in front
    def folds(k):
        return lambda a: 1.0 + (0.07 + 0.04 * math.sin(a)) * math.cos(9 * a + 0.4) * k
    ys = [6, 14, 24, 34, 43, 49]
    rx = [14.6, 13.8, 12.8, 11.9, 11.2, 11.0]
    rz = [11.0, 10.2, 9.4, 8.6, 8.0, 7.8]
    rings = [_ring(cx, y0 + y, cz + 0.6, rx[i], rz[i], 18, folds(1.0 - i / 7)) for i, y in enumerate(ys)]
    loft(b, rings, S, lambda i: 0.76 + 0.03 * i, cap_top=False)
    for s in (-1, 1):
        obox(b, (cx + s * 4.2, y0 + 7.5, cz + 10.5), (5.2, 3, 7.5), S, 0.8)
    # belt
    loft(b, [_ring(cx, y0 + 48.5, cz + 0.6, 11.7, 8.3, 18), _ring(cx, y0 + 52, cz + 0.6, 11.6, 8.2, 18)], S, 0.66, cap_top=False)
    obox(b, (cx, y0 + 50.2, cz + 9.0), (4.2, 4.6, 1.2), S, 0.95)                    # the buckle
    # chest and shoulders: a mailed coat (bands), widening to the shoulders
    ys = [52, 57, 62, 66, 69.5]
    rx = [11.2, 12.0, 13.2, 14.4, 13.6]
    rz = [7.8, 8.4, 8.8, 8.2, 6.8]
    rings = [_ring(cx, y0 + y, cz + 0.6, rx[i], rz[i], 18) for i, y in enumerate(ys)]
    loft(b, rings, S, lambda i: 0.84 + (0.08 if i % 2 else 0.0), cap_top=True)
    for s in (-1, 1):                                                                # shoulder-guards
        dome(b, cx + s * 12.6, y0 + 66.5, cz + 0.6, 5.6, 3, 8, S, 0.92)
    # the cloak behind, from the shoulders to the plinth, in long folds
    cl = []
    for i, y in enumerate([68, 50, 30, 8]):
        w = 14.5 + i * 1.6
        row = []
        for j in range(9):
            t = j / 8
            x = cx - w + 2 * w * t
            dz = -(7.6 + i * 1.4) - 1.6 * math.sin(t * math.pi * 4) * min(i, 1)
            row.append(Vector((x, y0 + y, cz + dz * (1 - 0.35 * (2 * t - 1) ** 2))))
        cl.append(row)
    for i in range(3):
        for j in range(8):
            b.face([cl[i][j], cl[i][j + 1], cl[i + 1][j + 1], cl[i + 1][j]], S, 0.72, d=(0, 0, -1))
    # neck, head and helm
    loft(b, [_ring(cx, y0 + 69, cz + 1, 4.2, 4.0, 8), _ring(cx, y0 + 73, cz + 1.2, 3.9, 3.8, 8)], S, 0.8, cap_top=False)
    hy = [72.5, 75, 79, 83, 86.5, 88.5]
    hr = [5.0, 5.9, 6.2, 6.1, 5.4, 4.2]
    rings = [_ring(cx, y0 + y, cz + 1.2, hr[i], hr[i] * 1.05, 10) for i, y in enumerate(hy)]
    loft(b, rings, S, lambda i: 0.88 + 0.02 * i, cap_top=False)
    pyramid(b, [(q[0], q[2]) for q in rings[-1]], y0 + 88.5, (cx, y0 + 93.5, cz + 1.2), S, 1.0)           # the helm's crown
    obox(b, (cx, y0 + 80.8, cz + 7.2), (6.4, 1.6, 1.6), S, 0.62)                    # brow-guard over dim eyes
    obox(b, (cx, y0 + 78.6, cz + 7.0), (5.0, 1.6, 0.8), S, 0.48)                    # the eyes' shadow
    b.face([(cx - 0.9, y0 + 79.5, cz + 7.0), (cx + 0.9, y0 + 79.5, cz + 7.0), (cx, y0 + 76.2, cz + 8.6)], S, 0.9, d=(0, 0.2, 1))
    b.face([(cx - 0.9, y0 + 79.5, cz + 7.0), (cx, y0 + 76.2, cz + 8.6), (cx, y0 + 76.2, cz + 7.0)], S, 0.7, d=(-1, 0, 0.3))
    b.face([(cx + 0.9, y0 + 79.5, cz + 7.0), (cx, y0 + 76.2, cz + 7.0), (cx, y0 + 76.2, cz + 8.6)], S, 0.7, d=(1, 0, 0.3))
    for s in (-1, 1):                                                                # cheek-guards
        obox(b, (cx + s * 5.4, y0 + 77.5, cz + 4.0), (1.4, 8, 5.5), S, 0.8, yaw=-s * 0.25)
    # the beard, broad at the chin, falling to the chest in a point
    bd = [Vector((cx - 4.4, y0 + 76, cz + 6.6)), Vector((cx + 4.4, y0 + 76, cz + 6.6)),
          Vector((cx + 3.2, y0 + 68, cz + 8.6)), Vector((cx, y0 + 62.5, cz + 9.4)), Vector((cx - 3.2, y0 + 68, cz + 8.6))]
    b.face(bd, S, 0.86, d=(0, 0, 1))
    for i in range(5):
        p, q = bd[i], bd[(i + 1) % 5]
        b.face([p, q, q + Vector((0, 0, -3.2)), p + Vector((0, 0, -3.2))], S, 0.7, away=(cx, y0 + 70, cz + 4))
    # a crumbling crown about the helm: a band and points, two of them broken off
    loft(b, [_ring(cx, y0 + 84.5, cz + 1.2, 6.5, 6.8, 12), _ring(cx, y0 + 86.8, cz + 1.2, 6.5, 6.8, 12)], S, 0.95, cap_top=False)
    for q in range(12):
        if q in (2, 7):
            continue
        a = TAU * q / 12
        h = 4.8 if q % 2 == 0 else 3.0
        if q == 9:
            h = 1.6
        spike(b, cx + 6.4 * math.cos(a), y0 + 86.6, cz + 1.2 + 6.7 * math.sin(a), 1.25, h, S,
              lean=(0.5 * math.cos(a), 0.5 * math.sin(a)), shade=0.98)
    # the left arm raised (+X), the palm outward to the north (+Z)
    sh, el, wr = Vector((cx + 13.2, y0 + 66, cz + 0.6)), Vector((cx + 19.5, y0 + 75, cz + 3.5)), Vector((cx + 20.5, y0 + 92, cz + 6.5))
    _limb(b, [sh, el, wr], [4.4, 3.5, 2.7], S, 0.9)
    loft(b, [_ring(wr.x, wr.y - 2.5, wr.z, 3.5, 3.3, 8), _ring(wr.x, wr.y + 0.5, wr.z, 3.6, 3.4, 8)], S, 0.8)   # the cuff
    obox(b, (wr.x, wr.y + 5.2, wr.z + 0.4), (7.6, 8.4, 2.6), S, 1.0)                  # the palm
    for f in range(4):                                                                # fingers together, upright
        obox(b, (wr.x - 2.8 + f * 1.87, wr.y + 11.4 - abs(f - 1.5) * 0.6, wr.z + 0.4), (1.7, 5.6 - abs(f - 1.5) * 0.9, 2.2), S, 0.98)
    _limb(b, [Vector((wr.x - 3.6, wr.y + 4, wr.z + 0.6)), Vector((wr.x - 5.6, wr.y + 7.5, wr.z + 1.2))], [1.2, 1.0], S, 0.92, n=5)
    # the right arm (-X), the hand at the hip gripping the axe's haft
    sh2, el2, hd = Vector((cx - 13.2, y0 + 66, cz + 0.6)), Vector((cx - 16.6, y0 + 54, cz + 3.6)), Vector((cx - 16.4, y0 + 52, cz + 12.6))
    _limb(b, [sh2, el2, hd], [4.4, 3.6, 2.8], S, 0.88)
    _limb(b, [hd + Vector((0, -2.2, 0)), hd + Vector((0, 2.2, 0))], [3.1, 3.1], S, 0.95, n=8)   # the fist
    hx, hz = hd.x - 0.4, hd.z + 0.3
    tube(b, (hx, y0 + 6, hz), (hx, y0 + 96, hz), 1.25, 1.1, 6, S, 0.84)            # the haft, its butt on the plinth
    # the axe head: a broad bearded blade outward (-X), a spike behind it, a collar
    edge = [(-1.0, 82.5), (-5.5, 81.5), (-10.5, 77.5), (-15.0, 73.5), (-17.6, 77.5), (-18.8, 84.5), (-17.8, 91.5),
            (-15.2, 96.5), (-10.5, 92.0), (-5.5, 88.5), (-1.0, 88.0)]
    for zz, dd in ((hz + 0.9, 1), (hz - 0.9, -1)):
        b.face([(hx + ex, y0 + ey, zz) for ex, ey in edge], S, 0.98 if dd > 0 else 0.78, d=(0, 0, dd))
    for i in range(len(edge) - 1):
        (x0, y_0), (x1, y_1) = edge[i], edge[i + 1]
        b.face([(hx + x0, y0 + y_0, hz + 0.9), (hx + x1, y0 + y_1, hz + 0.9), (hx + x1, y0 + y_1, hz - 0.9),
                (hx + x0, y0 + y_0, hz - 0.9)], S, 0.9, away=(hx - 9, y0 + 85, hz))
    obox(b, (hx + 3.2, y0 + 85, hz), (6.4, 2.6, 1.8), S, 0.9)                     # the back-spike
    loft(b, [_ring(hx, y0 + 78, hz, 1.9, 1.9, 6), _ring(hx, y0 + 80, hz, 1.9, 1.9, 6)], S, 0.8)
    pyramid(b, ngon(hx, hz, 1.2, 6), y0 + 96, (hx, y0 + 101, hz), S, 0.95)         # the haft's point


def _pinnacle(b, cx, cz, top, rng):
    """A pedestal of living rock founded in the deep water: a craggy pillar, faceted and fissured, its top dressed
    square for the king's plinth."""
    rows = []
    for i, (y, r) in enumerate([(FOUND, 34), (0, 31), (10, 27), (26, 24.5), (40, 23), (top - 6, 22), (top, 21)]):
        jit = 0.14 if i < 5 else 0.05
        rows.append([(cx + r * (1 + rng.uniform(-jit, jit)) * math.cos(TAU * j / 14 + 0.2),
                      y + (rng.uniform(-2.5, 2.5) if 0 < i < 5 else 0.0),
                      cz + r * 0.9 * (1 + rng.uniform(-jit, jit)) * math.sin(TAU * j / 14 + 0.2)) for j in range(14)])
    loft(b, rows, "mountain_rock", lambda i: 0.5 + 0.07 * i, cap_top=True)
    for k in range(9):                                                               # fallen blocks at the foot
        a = rng.uniform(0, TAU)
        r = rng.uniform(31, 40)
        obox(b, (cx + r * math.cos(a), rng.uniform(-1, 3), cz + r * 0.9 * math.sin(a)),
             (rng.uniform(4, 9), rng.uniform(3, 7), rng.uniform(4, 8)), "mountain_rock", 0.55,
             yaw=rng.uniform(0, 3), pitch=rng.uniform(-0.3, 0.3))


def argonath(M):
    """FR II-9 'The Great River': the Pillars of the Kings, two great kings of stone on pedestals founded in the deep
    waters, each with his left hand raised palm outward in warning and an axe in his right, a crumbling helm and crown
    on each head. The river's gate, its pool and the chasm beyond are the atlas's landform (landforms.js
    argonathGates). Original design."""
    b = A.Builder(212)
    rng = random.Random(212)
    obox(b, (0, -0.6, 0), (260, 1.2, 160), "water", 1.0)                     # the deep pool at the gate
    for side in (-1, 1):
        cx = side * 90
        _pinnacle(b, cx, 0, 58, rng)
        _figure(b, cx, 0, 58, rng)
    b.dark_fn = lambda p: 0.72 + 0.28 * min(max(p.y / 150, 0), 1)
    return b, [260, 170], 160


def weathertop(M):
    """FR I-11 'A Knife in the Dark': on the flattened top of Weathertop (the hill itself is the atlas's landform,
    landforms.js amonSul: its summit is y = 0), a wide ring of ancient stonework, crumbling or covered with
    age-long grass; in the middle a cairn of broken stones, and on the topmost stone the marks Gandalf left;
    the path winding up from the dell on the hill's western side. Original design."""
    b = A.Builder(213)
    rng = random.Random(213)
    # the ring: the old watch-tower's walls, broken to low courses and stumps, a gap toward the path
    A.ring_wall(b, ngon(0, 0, 52, 26, 0.1, jitter=0.03, rng=rng), 7, -6,
                lambda s_, x, z: (0.6 if -0.5 < math.atan2(z, x) < 0.0 else
                                  1 + max(0.0, 9 * abs(math.sin(s_ * 17)) ** 2 + rng.uniform(-3, 3))),
                "ruin_stone", seg=6, shade=0.7)
    for k in range(7):                                                     # stumps of its towers
        a = TAU * k / 7 + 0.3
        tower(b, 52 * math.cos(a), 52 * math.sin(a), rng.uniform(5, 7), -6, rng.uniform(5, 12), "ruin_stone", n=7,
              taper=0.9, shade=rng.uniform(0.62, 0.78))
    # the age-long grass: a bank heaped against the old courses inside and out, burying them in places, the stone
    # showing through where it stands higher; open where the path comes in
    prof_r = [36, 42, 47, 52, 57, 62, 68]
    prof_y = [-1.5, 1.4, 4.2, 6.0, 4.2, 1.4, -1.5]
    na = 60
    secs = []
    for i in range(na + 1):
        a_ = TAU * i / na
        ang = math.atan2(math.sin(a_), math.cos(a_))
        k = 0.55 + 0.6 * (0.5 + 0.5 * math.sin(a_ * 5 + 1.3)) * (0.5 + 0.5 * math.sin(a_ * 3 - 0.4))
        k *= 1 - 0.85 * smooth(0.5, 0.0, abs(ang + 0.25) * 2.0)            # (low across the path's gap)
        secs.append([(r * math.cos(a_), y * k if y > 0 else y, r * math.sin(a_)) for r, y in zip(prof_r, prof_y)])
    for i in range(na):
        for j in range(len(prof_r) - 1):
            q = [secs[i][j], secs[i][j + 1], secs[i + 1][j + 1], secs[i + 1][j]]
            b.face(q, "map_grass", 0.8 + 0.12 * (j % 2), d=(0, 1, 0))
    # the cairn of broken stones in the middle, blackened as if with fire; the topmost flat stone with Gandalf's marks
    for k in range(14):
        a = rng.uniform(0, TAU)
        r = rng.uniform(0, 7)
        obox(b, (r * math.cos(a), 1.2 + rng.uniform(0, 3.5), r * math.sin(a)),
             (rng.uniform(3, 6), rng.uniform(2, 3.5), rng.uniform(3, 5)), "ruin_stone", rng.uniform(0.3, 0.45),
             yaw=rng.uniform(0, 3), pitch=rng.uniform(-0.3, 0.3))
    obox(b, (0, 6.6, 0), (6, 1.6, 5), "ruin_stone", 0.62, yaw=0.4)
    b.rubble(8, 6, 46, 18, 0, "ruin_stone", (2, 5), 0.75)
    for k in range(8):                                                     # fallen blocks down the crown's edge
        a = rng.uniform(0, TAU)
        r = rng.uniform(60, 78)
        obox(b, (r * math.cos(a), 0.5, r * math.sin(a)), (rng.uniform(4, 8), 3, rng.uniform(3, 5)), "ruin_stone",
             0.75, yaw=a, pitch=rng.uniform(-0.3, 0.3))
    return b, [170, 170], 24


def osgiliath(M):
    b = A.Builder(214)
    rng = random.Random(214)
    obox(b, (0, -1.0, 0), (230, 2.0, 420), "water", 1.0)
    # (the quays only either side of the bridge: the atlas lays the piece on the map's Anduin, which bends
    # within a few miles; long straight quays ran out across its banks)
    for side in (-1, 1):
        obox(b, (side * 118, 2.0, 0), (10, 16, 320), "ruin_stone", 0.75)        # broken quays
        ground_patch(b, side * 400, 0, 290, 420, "grass_heath", 140 + side, y=0.6, shade=0.75)
    for k in range(-5, 6):                                                    # the great bridge, broken
        x = k * 23
        if abs(k) <= 1:
            continue
        obox(b, (x, 6, 0), (9, 26, 26), "ruin_stone", 0.8)
        if abs(k) < 5:
            obox(b, (x + (11.5 if k > 0 else -11.5), 19, 0), (23, 5, 24), "ruin_stone", 0.9)
    for k in range(7):
        obox(b, (rng.uniform(-30, 30), 0.6, rng.uniform(-16, 16)), (rng.uniform(6, 14), 4, rng.uniform(5, 10)),
             "ruin_stone", 0.7, yaw=rng.uniform(0, 3), pitch=rng.uniform(-0.4, 0.4))
    for side in (-1, 1):
        for k in range(24):
            x = side * rng.uniform(150, 640)
            z = rng.uniform(-400, 400)
            ruin_block(b, x, z, rng.uniform(26, 56), rng.uniform(20, 40), rng.uniform(10, 34), "ruin_stone", rng,
                       yaw=rng.uniform(-0.2, 0.2), rubble=k % 2 == 0)
        for k in range(3):
            x, z = side * rng.uniform(220, 540), rng.uniform(-320, 320)
            prism(b, ngon(x, z, 32, 16), 0, 28, "ruin_stone", 0.85, top=False)
            dome(b, x, 28, z, 32, 5, 16, "ruin_stone", 0.95,
                 skip=lambda i, j, s=rng.randrange(16): (j - s) % 16 < 6 and i > 0)
        for k in range(2):
            x, z = side * rng.uniform(250, 560), rng.uniform(-300, 300)
            tower(b, x, z, 12, 0, rng.uniform(40, 70), "ruin_stone", n=10, taper=0.94)
            b.rubble(x + 18, z, 26, 8, 0, "ruin_stone", (4, 9), 0.75)
        tube(b, (side * 300, 9, -60), (side * 370, 9, -40), 11, 11, 10, "ruin_stone", 0.8)   # a fallen tower
        for k in range(12):                                                      # more fallen houses
            x, z = side * rng.uniform(160, 620), rng.uniform(-380, 380)
            ruin_block(b, x, z, rng.uniform(16, 30), rng.uniform(14, 24), rng.uniform(6, 18), "ruin_stone", rng,
                       yaw=rng.uniform(-0.2, 0.2), rubble=True)
        # a broken colonnade along the street up from the bridge-head: columns standing, some snapped short
        for row in (-22, 22):
            for k in range(10):
                x = side * (170 + k * 26)
                h = 30 if rng.random() < 0.55 else rng.uniform(6, 20)
                tube(b, (x, -1, row), (x, h, row), 2.6, 2.3, 8, "ruin_stone", 0.92)
                if h > 25 and k % 3 != 2:
                    obox(b, (x + side * 13, h + 2, row), (28, 4, 6), "ruin_stone", 0.95)
        # trees and scrub grown up in the ruins and the empty streets
        for k in range(46):
            x, z = side * rng.uniform(150, 640), rng.uniform(-400, 400)
            r = rng.uniform(5, 11)
            tube(b, (x, -1, z), (x, r * 1.1, z), 0.9, 0.6, 5, "holly", 0.35)
            dome(b, x, r * 0.8, z, r, 3, 7, "holly", rng.uniform(0.75, 1.1))
    prism(b, ngon(220, 30, 52, 20), 0, 44, "ruin_stone", 0.9, top=False)       # the Dome of Stars, half fallen
    dome(b, 220, 44, 30, 52, 6, 20, "ruin_stone", 1.0, skip=lambda i, j: 4 <= j <= 11 and i >= 1)
    return b, [1320, 1000], 100


def ruin_town(seed, mat, cx=0.0, cz=0.0, n=14, spread=200, hmax=14, wmin=18, wmax=36):
    b = A.Builder(seed)
    rng = random.Random(seed)
    for k in range(n):
        a = rng.uniform(0, TAU)
        r = spread * math.sqrt(rng.random())
        ruin_block(b, cx + r * math.cos(a), cz + r * math.sin(a) * 0.8, rng.uniform(wmin, wmax), rng.uniform(wmin * 0.7, wmax * 0.7),
                   rng.uniform(5, hmax), mat, rng, yaw=rng.uniform(0, 1.2), rubble=k % 2 == 0)
    return b, rng


def wall_run(b, pts, thick, y0, hfn, mat, rng, seg=10.0, breach=0.12, shade=1.0):
    """A broken wall along the open polyline pts [(x, z)]: blocks ~seg long, each of height hfn(x, z) above y0, some
    fallen to a stump or gone (breaches)."""
    for (ax, az), (bx, bz) in zip(pts[:-1], pts[1:]):
        L = math.hypot(bx - ax, bz - az)
        n = max(1, int(L / seg))
        yaw = math.atan2(bx - ax, bz - az) - math.pi / 2
        for k in range(n):
            t = (k + 0.5) / n
            x, z = ax + (bx - ax) * t, az + (bz - az) * t
            r = rng.random()
            if r < breach * 0.5:
                continue
            top = hfn(x, z)
            if r < breach:
                top = y0 + (top - y0) * 0.15                                # (fallen to a stump)
            obox(b, (x, (y0 + top) / 2, z), (L / n + 0.3, top - y0, thick), mat, shade * (0.92 + 0.08 * math.sin(k * 1.7)),
                 yaw=yaw)


def annuminas(M):
    """LotR Appendix A I(ii)-(iii); UT 'The Palantíri': Annúminas, the city of the Kings of Arnor at the foot of Lake
    Evendim, long deserted in the Third Age (its people gone to Fornost): the broken quays and two moles on the lake,
    a beacon-tower's stump on the longer; a ring of broken walls with many towers, some standing tall and some fallen
    to stumps, and the great south gate between two towers; within, on a raised court, the roofless King's House with
    its colonnade, and the Tower where the chief palantír of the North was kept, the tallest thing left standing;
    streets of roofless houses down to the shore. The lake is the map's own (+Z). Original design."""
    b = A.Builder(215)
    rng = random.Random(215)
    S = "ruin_stone"
    # the low ground: the map's own (flush grass gives way), with a gentle rise inland to the court
    def h(x, z):
        return 3.0 * smooth(40, -60, z) * (1 - smooth(180, 260, abs(x))) + 1.2 * nz(x, z, 0.02, 21.0)
    xs = lin(-300, 300, 31)
    zs = lin(-280, 96, 20)
    field(b, xs, zs, h, lambda c, n: "map_grass", shade_fn=lambda c, n: 0.82 + 0.18 * n.y)
    # the quays along the shore: a stone face from the water up, broken in places, steps down to the lake
    shore = [(-290, 96), (-200, 100), (-100, 104), (0, 106), (100, 104), (200, 100), (290, 96)]
    wall_run(b, shore, 9, -8, lambda x, z: 3.5 + rng.uniform(-0.5, 0.6), S, rng, seg=14, breach=0.08, shade=0.85)
    for x in (-150, -40, 70, 180):                                         # stairs down to the water
        for k in range(4):
            obox(b, (x, 1.5 - k * 1.6, 112 + k * 3.2), (12, 1.6, 3.2), S, 0.9)
    # two moles out into the lake, the longer with a beacon-tower's stump at its end
    for (x0, x1, L, tw) in ((-120, -140, 120, True), (150, 160, 80, False)):
        pts = [(x0, 104), (x0 + (x1 - x0) * 0.5, 104 + L * 0.55), (x1, 104 + L)]
        wall_run(b, pts, 14, -8, lambda x, z: 2.8 + rng.uniform(-0.3, 0.4), S, rng, seg=16, breach=0.1, shade=0.88)
        if tw:
            tower(b, x1, 104 + L, 11, -8, 22, S, n=10, taper=0.95)
            b.rubble(x1 + 6, 104 + L - 8, 14, 7, 0, S, (2.0, 4.0), 0.8)
    # the ring of walls inland of the shore, round towers at the turns, the great south gate
    R = [(-280, 92), (-292, 0), (-268, -110), (-200, -200), (-100, -250), (0, -262), (100, -250), (200, -200),
         (268, -110), (292, 0), (280, 92)]
    def wh(x, z):
        return h(x, z) + rng.choice([6, 10, 14, 16, 18, 18])
    for (ax, az), (bx, bz) in zip(R[:-1], R[1:]):
        if abs(ax) < 60 and abs(bx) < 110 and az < -240:
            continue                                                       # (the gate's own stretch, below)
        wall_run(b, [(ax, az), (bx, bz)], 8, -6, wh, S, rng, seg=12, breach=0.16, shade=0.92)
    wall_run(b, [(-100, -250), (-16, -262)], 8, -6, wh, S, rng, seg=12, breach=0.05)
    wall_run(b, [(16, -262), (100, -250)], 8, -6, wh, S, rng, seg=12, breach=0.05)
    for k, (x, z) in enumerate(R):
        tall = k in (2, 8, 4)
        top = h(x, z) + (rng.uniform(34, 46) if tall else rng.uniform(8, 24))
        tower(b, x, z, 12 if tall else 10, -6, top, S, n=10, taper=0.94)
        if not tall:
            b.rubble(x + rng.uniform(-10, 10), z + rng.uniform(-10, 10), 12, 6, h(x, z), S, (1.5, 3.5), 0.8)
    for sx in (-1, 1):                                                     # the gate-towers
        tower(b, sx * 22, -262, 14, -6, h(0, -262) + (40 if sx < 0 else 26), S, n=12, taper=0.95, crown=(1.5, 3))
    obox(b, (0, h(0, -262) + 17, -262), (30, 8, 10), S, 0.9)                 # the arch's lintel, still spanning
    # the raised court, its stair, the King's House and its colonnade, the Tower of the Stone
    court = [(-90, -20), (90, -20), (96, -120), (-96, -120)]
    cy0 = h(0, -70) + 7.0
    prism(b, court, -6, cy0, S, 0.82, top_mat="map_grass", top_shade=0.9)
    for k in range(6):                                                     # the broad stair up from the city
        obox(b, (0, cy0 - 1.1 - k * 1.15, -14 + k * 3.0), (36, 1.2, 3.0), S, 0.95)
    ruin_block(b, -18, -82, 110, 52, 30, S, rng, y=cy0, rubble=True)       # the King's House, roofless
    ruin_block(b, -18, -82, 70, 30, 40, S, rng, y=cy0, rubble=False)        # its great hall within, higher
    for k in range(12):                                                    # the colonnade along its front
        x = -68 + k * 9
        top = cy0 + rng.choice([4, 10, 16, 16, 16, 7])
        tube(b, (x, cy0, -46), (x, top, -46), 1.6, 1.4, 8, S, 0.96)
        if top > cy0 + 15 and k % 3 != 1:
            obox(b, (x + 4.5, top + 0.8, -46), (10, 1.6, 3.4), S, 0.95)
    tower(b, 62, -96, 15, cy0 - 2, cy0 + 96, S, n=12, taper=0.86, crown=(2.0, 4.0))   # the Tower of the Stone
    for k in range(5):                                                     # its broken crown
        a = TAU * k / 5
        obox(b, (62 + 12.6 * math.cos(a), cy0 + 99 + rng.uniform(0, 6), -96 + 12.6 * math.sin(a)), (5, 7, 4), S, 0.95,
             yaw=-a)
    # the city's ways and its roofless houses in rows along them
    ways = [[(0, 100), (0, 30), (0, -14)], [(0, -126), (0, -258)], [(-280, 50), (-90, 40), (90, 40), (280, 50)],
            [(-250, -60), (-100, -150), (100, -150), (250, -60)]]
    for w in ways:
        for (ax, az), (bx, bz) in zip(w[:-1], w[1:]):
            L = math.hypot(bx - ax, bz - az)
            yaw = math.atan2(bx - ax, bz - az)
            obox(b, ((ax + bx) / 2, h((ax + bx) / 2, (az + bz) / 2) + 0.45, (az + bz) / 2), (9, 0.9, L), S, 0.78,
                 yaw=yaw)
    placed = [(0, -70, 110), (62, -96, 22)]
    for w in ways:
        for (ax, az), (bx, bz) in zip(w[:-1], w[1:]):
            L = math.hypot(bx - ax, bz - az)
            tx, tz = (bx - ax) / L, (bz - az) / L
            s_ = 8.0
            while s_ < L - 8:
                for side in (-1, 1):
                    if rng.random() < 0.28:
                        continue
                    wd, dp = rng.uniform(14, 24), rng.uniform(11, 16)
                    off = 6 + dp / 2 + rng.uniform(0, 3)
                    x, z = ax + tx * s_ + tz * side * off, az + tz * s_ - tx * side * off
                    if math.hypot(x / 285, (z + 80) / 180) > 1.0 or z > 92:
                        continue
                    if any(math.hypot(x - px, z - pz) < pr + max(wd, dp) * 0.55 for px, pz, pr in placed):
                        continue
                    placed.append((x, z, max(wd, dp) * 0.55))
                    ruin_block(b, x, z, wd, dp, rng.uniform(4, 11), S, rng, yaw=math.atan2(tx, tz), y=h(x, z) - 1,
                               rubble=rng.random() < 0.4)
                s_ += rng.uniform(18, 26)
    return b, [600, 520], 110


def fornost(M):
    b = A.Builder(216)
    rng = random.Random(216)
    # The hill of Fornost at the southern end of the North Downs: a broad, uneven down, not a dome.
    def down(r, a):
        x, z = r * math.cos(a), r * math.sin(a)
        lobes = 1 + 0.14 * math.sin(3 * a + 0.7) + 0.07 * math.sin(7 * a + 2.1)
        return (70 * (1 - smooth(110, 430 * lobes / 1.14, r))
                + (5 * nz(x, z, 0.02, 91.0) + 2.5 * nz(x, z, 0.06, 92.0)) * (1 - smooth(300, 425, r)))   # no lip at the rim
    polar_field(b, 0, 0, [0, 30, 60, 90, 120] + list(range(140, 431, 16)), 96, down,
                lambda c, n: "map_grass", shade_fn=lambda c, n: 0.78 + 0.22 * n.y, centre_h=70)   # the map's own grass
    hill = lambda x, z: down(math.hypot(x, z), math.atan2(z, x))
    # Fornost Erain, Norbury of the Kings, long a ruin (FR I-11, App. A): the broken ring wall with its gate
    # toward the road from the south (+Z), tower stumps along it, the kings' hall on the crown, the houses
    # of the city roofless within.
    ring = ngon(0, 0, 150, 20, 0.0)
    A.ring_wall(b, ring, 8, 40, lambda s, x, z: 41.0 if abs(x) < 15 and z > 0
                else 66 + max(1.5, rng.uniform(0, 16) * abs(math.sin(s * 9))), "ruin_stone", seg=10)
    for sx in (-1, 1):
        tower(b, sx * 20, 149, 10, 58, 58 + (30 if sx < 0 else 19), "ruin_stone", n=10, taper=0.95)
    for k, (x, z) in enumerate(ring):
        if k % 4 == 1:
            tower(b, x, z, 9, 58, 58 + rng.uniform(10, 26), "ruin_stone", n=8, taper=0.95)
    ruin_block(b, 0, -10, 70, 46, 30, "ruin_stone", rng, yaw=0.2, y=hill(0, -10) - 3)
    tower(b, 56, -54, 13, 60, 108, "ruin_stone", n=10, taper=0.95)
    tower(b, -70, 60, 11, 60, 86, "ruin_stone", n=10, taper=0.95)
    placed = [(0, -10, 48)]
    for k in range(60):
        x, z = rng.uniform(-125, 125), rng.uniform(-125, 125)
        w, d = rng.uniform(14, 26), rng.uniform(11, 18)
        if math.hypot(x, z) > 128 or any(math.hypot(x - px, z - pz) < pr + max(w, d) * 0.6 for px, pz, pr in placed):
            continue
        if abs(x) < 12 and z > 40:
            continue                                                       # the way up from the gate
        placed.append((x, z, max(w, d) * 0.6))
        ruin_block(b, x, z, w, d, rng.uniform(5, 12), "ruin_stone", rng, yaw=rng.uniform(-0.3, 0.5), y=hill(x, z) - 2)
    return b, [860, 860], 108


def tharbad(M):
    """UT 'The History of Galadriel and Celeborn' (and its notes on Tharbad), FR II-3, LotR Appendix A/B: Tharbad,
    where the old North-South Road crossed the Greyflood: a long bridge of many arches with raised causeways out over
    the fens on either side, and a fortified town and river-port on both banks; ruined and deserted after the floods
    of the Fell Winter, the bridge broken - Boromir crossed at the ford there and lost his horse. The river runs along
    X, the bridge along Z. Original design."""
    b = A.Builder(217)
    rng = random.Random(217)
    S = "ruin_stone"
    RW = 70.0                                                                # the river's half-width
    SK = 0.284                    # the map's Greyflood crosses the piece 16 degrees off its X axis (FACING 159)
    QW = 38.0                     # the map's river is narrower: the quays at its edge, the outer arches over the flood-plain

    def zr(x, z):                                                            # across the river, from its mid-line
        return z + SK * x
    obox(b, (0, -0.8, 0), (1000, 1.6, 2 * RW), "water", 1.0, yaw=-math.atan(SK))   # the Greyflood

    def h(x, z):                                                             # low banks, the towns on a gentle rise
        az = abs(zr(x, z))
        bank = 2.6 * smooth(RW - 4, RW + 18, az) + 3.0 * smooth(110, 200, az) * (1 - smooth(260, 330, az))
        return max(0.0, bank + 1.4 * nz(x, z, 0.015, 31.0) * smooth(RW, RW + 30, az)) * (1 - smooth(330, 340, az))
    field(b, lin(-450, 450, 72), lin(-340, 340, 56), h, lambda c, n: "grass_heath",
          shade_fn=lambda c, n: 0.7 + 0.12 * nz(c.x, c.z, 0.03, 32.0) + 0.1 * n.y)
    # the bridge: piers with pointed cutwaters, round arches between, the deck and its parapets; three spans gone
    DECK, SPR, W = 15.0, 4.0, 16.0
    piers = [k * 20.0 for k in range(-4, 5)]
    broken = {(-20.0, 0.0), (0.0, 20.0), (40.0, 60.0)}
    for pz in piers:
        top = DECK if pz not in (0.0,) else 9.0                              # the midmost pier stands as a stump
        obox(b, (0, (top - 3) / 2, pz), (W, top + 3, 6.0), S, 0.82)
        for s in (-1, 1):                                                    # cutwaters up- and downstream
            prism(b, [(s * W / 2, pz - 3), (s * (W / 2 + 5.5), pz), (s * W / 2, pz + 3)], -3, SPR + 3, S, 0.76)
            pyramid(b, [(s * W / 2, pz - 3), (s * (W / 2 + 5.5), pz), (s * W / 2, pz + 3)], SPR + 3,
                    (s * W / 2, SPR + 6.5, pz), S, 0.86)
    spans = list(zip([-RW - 10] + piers, piers + [RW + 10]))
    for za, zb in spans:
        if (za, zb) in broken:
            for zz, sgn in ((za + 3, 1), (zb - 3, -1)):                       # a jagged stub from each pier
                L = rng.uniform(2.5, 5.0)
                obox(b, (0, DECK - 1.6, zz + sgn * L / 2), (W, 3.2, L), S, 0.88)
            b.rubble(0, (za + zb) / 2, 7, 6, -0.6, S, (2.0, 4.5), 0.7)        # fallen blocks in the stream
            continue
        z0, z1 = za + 3, zb - 3
        half, zm = (z1 - z0) / 2, (z0 + z1) / 2
        n = 7
        for i in range(n):                                                   # the arch's soffit in steps
            u0, u1 = z0 + (z1 - z0) * i / n, z0 + (z1 - z0) * (i + 1) / n
            tt = ((u0 + u1) / 2 - zm) / half
            soff = SPR + min(half, DECK - 3 - SPR) * math.sqrt(max(0.0, 1 - tt * tt))
            obox(b, (0, (soff + DECK) / 2, (u0 + u1) / 2), (W, DECK - soff, u1 - u0), S, 0.9)
        for s in (-1, 1):                                                    # parapets, here and there broken
            if rng.random() < 0.75:
                obox(b, (s * (W / 2 - 0.6), DECK + 1.1, zm), (1.2, 2.2, (z1 - z0) + 6 * rng.uniform(0.5, 1.0)), S, 0.95)
    # the causeways, raised over the fens beyond the banks, breached by the floods
    for s in (-1, 1):
        for k in range(14):
            z0 = s * (RW + 10 + k * 18)
            if k in (5, 9) or (s > 0 and k == 11):
                b.rubble(0, z0 + s * 9, 8, 4, 0.5, S, (2.0, 4.0), 0.7)
                continue
            hh = DECK - k * 0.75
            obox(b, (0, hh / 2, z0 + s * 9), (18, hh, 18.4), S, 0.78 + 0.05 * math.sin(k * 1.3))
            if k % 3 != 1:
                for xs_ in (-8.4, 8.4):
                    obox(b, (xs_, hh + 0.8, z0 + s * 9), (1.2, 1.6, 15), S, 0.92)
    # the bridge-towers at either head, roofless, one fallen to a stump
    for s, hh in ((-1, 34.0), (1, 15.0)):
        for xs_ in (-15, 15):
            tower(b, xs_, s * (RW + 16), 7.5, -2, hh + rng.uniform(-4, 3), S, n=8, taper=0.92, shade=0.86)
        if hh < 20:
            b.rubble(26, s * (RW + 22), 12, 6, 0.4, S, (2.5, 5.0), 0.72)
    # the towns on both banks: broken walls and roofless houses, the quays along the water
    for s in (-1, 1):
        wall = [(-250, s * (RW + 22)), (-300, s * 200), (-260, s * 300), (-60, s * 318), (60, s * 318), (260, s * 300),
                (300, s * 200), (250, s * (RW + 22))]                       # (landward: the quays face the river)
        wall = [(x, z - SK * x) for x, z in wall]
        wall_run(b, wall, 5.0, -2, lambda x, z: h(x, z) + rng.uniform(7, 12), S, rng, seg=14, breach=0.28, shade=0.84)
        for x in range(-240, 250, 40):                                       # broken quays
            if abs(x) < 30 or rng.random() < 0.3:
                continue
            obox(b, (x, 0.6, s * (QW + 1.5) - SK * x), (36, 4.4, 4), S, 0.74, yaw=-math.atan(SK))
        for k in range(20):
            x, z = rng.uniform(-240, 240), s * rng.uniform(RW + 34, 290)
            z -= SK * x
            if abs(x) < 26:
                continue
            ruin_block(b, x, z, rng.uniform(16, 30), rng.uniform(12, 22), rng.uniform(5, 13), S, rng,
                       yaw=rng.uniform(-0.15, 0.15), rubble=k % 3 == 0, y=h(x, z))
        for k in range(55):                                                  # scrub and alder grown up in the ruins
            x, z = rng.uniform(-420, 420), s * rng.uniform(RW + 8, 330)
            z -= SK * x
            if abs(z) > 335:
                continue
            r = rng.uniform(4, 8)
            y = h(x, z)
            tube(b, (x, y - 1, z), (x, y + r, z), 0.7, 0.5, 5, "holly", 0.35)
            dome(b, x, y + r * 0.7, z, r, 3, 7, "holly", rng.uniform(0.85, 1.25))
    # the ford, downstream: a line of shoal-stones across the river
    for k in range(13):
        z = -QW + 4 + k * (2 * QW - 8) / 12
        x = 190 + 10 * math.sin(k * 0.9)
        z -= SK * x
        prism(b, ngon(x, z, rng.uniform(3.5, 5.5), 6, rng.uniform(0, 1)), -1, rng.uniform(0.8, 1.6), S, 0.7)
    return b, [900, 680], 24


def umbar(M):
    """LotR Appendix A I(iv), RotK V-9: the great fortified haven of the Corsairs. The Númenóreans' stone
    citadel and moles; below it a southern city of plastered houses with flat roof terraces, domes and
    awnings, palms in the yards, and the black-sailed ships in the harbour."""
    b = TintBuilder(218)
    rng = random.Random(218)
    WATER = RGB(0.1, 0.3, 0.5)                    # (blue paint, lying flat: the atlas draws it as its own water)
    obox(b, (0, -1.0, 150), (1100, 2.0, 600), "map_paint", WATER)
    def hdl(x, z):
        # (the waterfront low, a quay's height over the water, the ground rising inland: a plate standing 14 m
        # above the sea cast a dark straight shadow along the whole shore)
        rise = smooth(-32, -130, z)
        h = max(0.0, (4 + 10 * rise + max(0.0, (-z - 40) * 0.1) + 6 * nz(x, z, 0.01, 111.0) * (0.3 + 0.7 * rise)
                      + 46 * (1 - smooth(80, 150, math.hypot(x - 280, z + 230)))) * (1 - smooth(420, 560, abs(x)))
                 * (1 - smooth(430, 560, -z)))
        # the land falls to the water along a ragged line outside the city, so the map's own coast shows (a straight
        # plate edge ran along the shore)
        e = -42 + 16 * nz(x, 0.0, 0.012, 121.0)
        return h * (1 - smooth(e - 26, e + 4, z) * (0 if abs(x) < 170 and z < -36 else 1))
    STONE = RGB(1.0, 0.97, 0.92)

    def city(x, z):
        rag = 0.16 * nz(x, z, 0.012, 117.0) + 0.07 * nz(x, z, 0.04, 118.0)         # a ragged, built-up edge
        return math.hypot((x + 160) / 340.0, (z + 280) / 230.0) + rag < 1.0 or math.hypot(x - 280, z + 230) + 60 * rag < 140

    def g_shade(c, n):
        if city(c.x, c.z) and n.y > 0.8:
            return STONE * (0.78 + 0.1 * nz(c.x, c.z, 0.05, 119.0))
        v = 0.9 + 0.14 * nz(c.x, c.z, 0.02, 120.0)
        return RGB(1.0, 0.94, 0.8) * v * (0.6 + 0.4 * n.y)
    field(b, lin(-560, 560, 64), lin(-560, -30, 32), hdl,
          lambda c, n: "corsair_stone" if city(c.x, c.z) and n.y > 0.8 else "grass_heath", shade_fn=g_shade,
          sides=("n", "e", "w"))
    xs_ = lin(-560, 560, 64)                                 # the harbour's quay wall along the city's waterfront
    for x0, x1 in zip(xs_[:-1], xs_[1:]):
        y0_, y1_ = hdl(x0, -30), hdl(x1, -30)
        if max(y0_, y1_) > 0.5:
            b.face([(x0, -4, -30), (x1, -4, -30), (x1, y1_, -30), (x0, y0_, -30)], "corsair_stone", STONE * 0.86,
                   d=(0, 0, 1))
    for side in (-1, 1):                                                     # harbour moles
        prev = None
        for k in range(10):
            a = math.pi / 2 + side * (0.25 + k * 0.12)
            px, pz = side * 140 + 340 * math.cos(a), -40 + 260 * math.sin(a)
            if prev:
                L = math.hypot(px - prev[0], pz - prev[1])
                obox(b, ((px + prev[0]) / 2, 4, (pz + prev[1]) / 2), (16, 14, L + 4), "corsair_stone", STONE * 0.8,
                     yaw=math.atan2(px - prev[0], pz - prev[1]))
            prev = (px, pz)
        tower(b, prev[0], prev[1], 14, 0, 44, "corsair_stone", n=10, taper=0.9, crown=(2, 4), merlon=(4, 4), shade=STONE)
        cone_ = ngon(prev[0], prev[1], 9, 10)
        prism(b, cone_, 44, 50, "map_paint", RGB(0.9, 0.86, 0.78))                # the beacon's lantern
        b.face([(x, 50, z) for x, z in cone_][::-1], "map_paint", RGB(1.0, 0.7, 0.3), d=(0, 1, 0))
    cpos = (280, -230)
    curtain(b, ngon(*cpos, 110, 8, 0.3), 12, 50, 84, "corsair_stone", merlon=(5, 5), shade=STONE * 0.92)
    for (x, z) in ngon(*cpos, 110, 8, 0.3):
        tower(b, x, z, 14, 50, 104, "corsair_stone", n=8, taper=0.9, crown=(2, 5), merlon=(4, 4), shade=STONE)
    tower(b, *cpos, 34, 60, 150, "corsair_stone", n=10, taper=0.88, shade=STONE)
    dome(b, cpos[0], 150, cpos[1], 29, 4, 12, "map_paint", RGB(0.12, 0.42, 0.4))      # a green-copper dome
    spike(b, cpos[0], 150 + 29, cpos[1], 1.6, 14, "map_paint", n=6, shade=RGB(0.8, 0.55, 0.15))
    # halls round the citadel's court, under red tile
    for k in range(4):
        a = 0.3 + k * TAU / 4 + TAU / 8
        hx, hz = cpos[0] + 66 * math.cos(a), cpos[1] + 66 * math.sin(a)
        g = hdl(hx, hz)
        obox(b, (hx, g + 8, hz), (34, 26, 16), "corsair_stone", STONE * 0.95, yaw=-a)
        roof_hip(b, hx, g + 21, hz, 36, 18, 7, -a, RGB(0.5, 0.17, 0.09))
    # The city: plastered houses of many colours with flat roof terraces behind parapets, packed street by street
    # from the harbour up toward the citadel; some with a roof-room, a dome, or an awning over the street; yards
    # with palms; two avenues kept open (harbour to citadel gate, harbour inland), and squares on them.
    WALLS = [RGB(0.78, 0.72, 0.6), RGB(0.7, 0.52, 0.28), RGB(0.6, 0.3, 0.1), RGB(0.66, 0.42, 0.22),
             RGB(0.6, 0.3, 0.22), RGB(0.46, 0.18, 0.09), RGB(0.74, 0.6, 0.4), RGB(0.4, 0.5, 0.6)]
    TILE = RGB(0.44, 0.14, 0.065)
    DOMES = [RGB(0.95, 0.93, 0.88), RGB(0.12, 0.42, 0.4), RGB(0.8, 0.55, 0.15), RGB(0.18, 0.3, 0.55)]
    CLOTH = [RGB(0.55, 0.08, 0.05), RGB(0.08, 0.16, 0.42), RGB(0.82, 0.6, 0.12), RGB(0.95, 0.92, 0.85)]
    DARK = RGB(0.07, 0.06, 0.06)

    def seg_d(x, z, a, c):
        dx, dz = c[0] - a[0], c[1] - a[1]
        t = max(0.0, min(1.0, ((x - a[0]) * dx + (z - a[1]) * dz) / (dx * dx + dz * dz)))
        return math.hypot(x - a[0] - dx * t, z - a[1] - dz * t)
    avenues = [((-160, -40), (190, -215)), ((-160, -40), (-170, -500))]
    squares = [(-160, -60, 34), (20, -130, 26), (-168, -300, 28)]

    def palm(x, z, g, h):
        lean = (rng.uniform(-2, 2), rng.uniform(-2, 2))
        top = (x + lean[0], g + h, z + lean[1])
        tube(b, (x, g - 1, z), top, 1.1, 0.7, 5, "map_paint", RGB(0.32, 0.22, 0.13))
        a0 = rng.uniform(0, TAU)
        for q in range(7):
            a = a0 + TAU * q / 7
            ca, sa = math.cos(a), math.sin(a)
            L = rng.uniform(7, 9)
            mid = (top[0] + ca * L * 0.55, top[1] + 1.4, top[2] + sa * L * 0.55)
            tip = (top[0] + ca * L, top[1] - 2.8, top[2] + sa * L)
            px, pz = -sa * 1.6, ca * 1.6
            col = RGB(0.13, 0.32, 0.08) * rng.uniform(0.8, 1.15)
            b.face([top, (mid[0] + px, mid[1], mid[2] + pz), tip, (mid[0] - px, mid[1], mid[2] - pz)], "map_paint",
                   col, d=(0, 1, 0))
            b.face([top, (mid[0] - px, mid[1], mid[2] - pz), tip, (mid[0] + px, mid[1], mid[2] + pz)], "map_paint",
                   col * 0.7, d=(0, -1, 0))

    placed = 0
    for gx in range(-520, 200, 21):
        for gz in range(-520, -44, 19):
            x, z = gx + rng.uniform(-3, 3), gz + rng.uniform(-2.5, 2.5)
            if not city(x, z) or math.hypot(x - 280, z + 230) < 128 or any(seg_d(x, z, *av) < 15 for av in avenues):
                continue
            if any(math.hypot(x - sx, z - sz) < sr for sx, sz, sr in squares):
                continue
            g = hdl(x, z)
            if ((gz + 520) // 19) % 5 == 2 and rng.random() < 0.85:
                continue                                                          # a cross street
            if rng.random() < 0.1:                                                # a yard with a palm
                if rng.random() < 0.7:
                    palm(x, z, g, rng.uniform(13, 18))
                continue
            w, d = rng.uniform(17, 21.5), rng.uniform(13, 18)                   # houses close up along alleys
            storeys = rng.choice((1, 2, 2, 2, 3)) + (1 if -z > 260 and rng.random() < 0.3 else 0)
            h = 5.2 * storeys + rng.uniform(0, 1.5)
            yaw = rng.uniform(-0.04, 0.04)
            wc = rng.choice(WALLS) * rng.uniform(0.88, 1.05)
            obox(b, (x, g + h / 2 - 3, z), (w, h + 6, d), "map_paint", wc, yaw=yaw)
            cy_, sy_ = math.cos(yaw), math.sin(yaw)
            if rng.random() < 0.35:                                               # windows on the street side
                for k in range(storeys):
                    for u in (-w * 0.25, w * 0.25):
                        ox, oz = u * cy_ + (d / 2 + 0.15) * sy_, -u * sy_ + (d / 2 + 0.15) * cy_
                        obox(b, (x + ox, g + 2.6 + 5.2 * k, z + oz), (1.6, 2.4, 0.4), "map_paint", DARK, yaw=yaw)
            if rng.random() < 0.33:                                               # a low roof of red tile
                roof_hip(b, x, g + h, z, w + 1.2, d + 1.2, min(w, d) * 0.28, yaw, TILE * rng.uniform(0.8, 1.2))
                placed += 1
                continue
            rc = RGB(0.5, 0.4, 0.28) * rng.uniform(0.85, 1.1)                  # the roof terrace and its parapet
            obox(b, (x, g + h + 0.6, z), (w + 0.6, 1.2, d + 0.6), "map_paint", rc, yaw=yaw)
            r_ = rng.random()
            if r_ < 0.07:
                dome(b, x, g + h + 1.2, z, min(w, d) * 0.4, 3, 8, "map_paint", rng.choice(DOMES))
            elif r_ < 0.34:
                ux, uz = rng.uniform(-w / 5, w / 5), rng.uniform(-d / 5, d / 5)
                rw, rd = w * rng.uniform(0.35, 0.5), d * rng.uniform(0.35, 0.5)
                obox(b, (x + ux, g + h + 2.8, z + uz), (rw, 5.6, rd), "map_paint", rc * 1.08, yaw=yaw)
                obox(b, (x + ux, g + h + 5.9, z + uz), (rw + 0.5, 0.8, rd + 0.5), "map_paint", rc * 0.9, yaw=yaw)
            elif r_ < 0.46:                                                       # a cloth awning on the terrace
                obox(b, (x, g + h + 3.8, z), (w * 0.55, 0.5, d * 0.5), "map_paint", rng.choice(CLOTH), yaw=yaw,
                     pitch=0.12)
                for su in (-1, 1):
                    for sv in (-1, 1):
                        obox(b, (x + su * w * 0.25, g + h + 2.2, z + sv * d * 0.22), (0.5, 3.2, 0.5), "map_paint",
                             RGB(0.3, 0.2, 0.12), yaw=yaw)
            placed += 1
    # squares: a fountain and a ring of stalls under coloured cloth
    for sx, sz, sr in squares:
        g = hdl(sx, sz)
        cyl_ = ngon(sx, sz, 6, 10)
        prism(b, cyl_, g - 1, g + 1.6, "corsair_stone", STONE)
        b.face([(x, g + 1.7, z) for x, z in ngon(sx, sz, 5.2, 10)][::-1], "map_paint", WATER, d=(0, 1, 0))
        for k in range(9):
            a = TAU * k / 9 + 0.2
            if rng.random() < 0.3:
                continue
            px, pz = sx + (sr - 8) * math.cos(a), sz + (sr - 8) * math.sin(a)
            obox(b, (px, g + 1.2, pz), (5, 2.4, 4), "map_paint", RGB(0.45, 0.3, 0.18), yaw=-a)
            obox(b, (px, g + 4.2, pz), (6.4, 0.4, 5.4), "map_paint", rng.choice(CLOTH), yaw=-a, roll=0.15)
        for k in range(3):
            a = rng.uniform(0, TAU)
            palm(sx + (sr - 3) * math.cos(a), sz + (sr - 3) * math.sin(a), g, rng.uniform(14, 19))
    # the landward wall with its towers
    ts = [2.2 + (2 * math.pi - 2.2) * k / 22 for k in range(23)]
    wall = [(-160 + 360 * math.cos(t_), -280 + 248 * math.sin(t_)) for t_ in ts]
    for k, ((ax, az), (cx_, cz_)) in enumerate(zip(wall[:-1], wall[1:])):
        L = math.hypot(cx_ - ax, cz_ - az)
        mx, mz = (ax + cx_) / 2, (az + cz_) / 2
        g = min(hdl(ax, az), hdl(cx_, cz_))
        obox(b, (mx, g + 9, mz), (8, 26, L + 4), "corsair_stone", STONE * 0.82, yaw=math.atan2(cx_ - ax, cz_ - az))
        if k % 3 == 0:
            tower(b, ax, az, 11, g - 2, g + 30, "corsair_stone", n=8, taper=0.92, crown=(2, 4), merlon=(4, 4),
                  shade=STONE * 0.9)
    # palms outside the walls, along the shore
    for _ in range(26):
        x, z = rng.uniform(-500, 420), rng.uniform(-120, -40)
        if not city(x, z) and hdl(x, z) > 2:
            palm(x, z, hdl(x, z), rng.uniform(12, 17))
    # timber jetties and the black-sailed fleet
    for k in range(5):
        obox(b, (-300 + k * 120, 2, -10), (16, 3.4, 80), "map_paint", RGB(0.3, 0.2, 0.12))
    for k, (x, z, yaw) in enumerate([(-90, 400, 0.1), (-190, 110, -0.2), (-50, 170, 0.3), (100, 130, -0.1),
                                     (230, 250, 0.6), (150, 430, -0.4), (20, 320, 0.2)]):
        ship(b, x, z, yaw + math.pi / 2, 130, "map_paint", "sail_black", RGB(0.2, 0.13, 0.08), sail_shade=RGB(0.9, 0.9, 0.9))
    return b, [1100, 1050], 180


def roof_hip(b, cx, y, cz, w, d, h, yaw, shade):
    """A low hipped roof of tile over a w x d block (w along the yaw's X)."""
    cy, sy = math.cos(yaw), math.sin(yaw)

    def P(u, v, yy):
        return (cx + u * cy + v * sy, yy, cz - u * sy + v * cy)
    r = min(w, d) / 2
    a, b_, c, d_ = P(-w / 2, -d / 2, y), P(w / 2, -d / 2, y), P(w / 2, d / 2, y), P(-w / 2, d / 2, y)
    if w >= d:
        r0, r1 = P(-w / 2 + r, 0, y + h), P(w / 2 - r, 0, y + h)
        quads = [[a, b_, r1, r0], [c, d_, r0, r1]]
        tris = [[b_, c, r1], [d_, a, r0]]
    else:
        r0, r1 = P(0, -d / 2 + r, y + h), P(0, d / 2 - r, y + h)
        quads = [[b_, c, r1, r0], [d_, a, r0, r1]]
        tris = [[a, b_, r0], [c, d_, r1]]
    ctr = Vector((cx, y - 5, cz))
    for q in quads + tris:
        b.face(q, "map_paint", shade, away=ctr)


# ============================================================ C2: the Erebor set
class RGB(tuple):
    """An RGB vertex tint that scales like A.Builder's grey shade factors (k * RGB, RGB * RGB)."""

    def __new__(cls, r, g=None, b=None):
        if g is None:
            g = b = r
        return super().__new__(cls, (float(r), float(g), float(b)))

    def __mul__(self, k):
        if isinstance(k, tuple):
            return RGB(self[0] * k[0], self[1] * k[1], self[2] * k[2])
        return RGB(self[0] * k, self[1] * k, self[2] * k)
    __rmul__ = __mul__

    def __add__(self, o):
        return RGB(self[0] + o[0], self[1] + o[1], self[2] + o[2])


class TintBuilder(A.Builder):
    """A.Builder whose shade may also be an RGB tint, so one textured material serves several
    colours (roofs, water, banners) within the 4-material budget. No automatic ground grime:
    the C2 pieces stand on their own ground plates and are tinted explicitly."""

    def face(self, pts, mat, shade=1.0, away=None, to=None, d=None, uv=("box", None)):
        n0 = len(self.verts)
        super().face(pts, mat, 1.0, away=away, to=to, d=d, uv=uv)
        c = shade if isinstance(shade, RGB) else RGB(shade)
        for i in range(n0, len(self.verts)):
            self.shade[i] = c

    def finish(self, name, mats):
        rgb, dark = self.shade, self.dark_fn
        self.shade, self.dark_fn = [1.0] * len(rgb), None
        obj = A.Builder.finish(self, name, mats)            # geometry, materials and UVs
        self.shade, self.dark_fn = rgb, dark
        cols = []
        for p, c in zip(self.verts, rgb):
            k = dark(p) if dark is not None else 1.0
            cols.append((max(0.03, min(1.0, c[0] * k)), max(0.03, min(1.0, c[1] * k)), max(0.03, min(1.0, c[2] * k))))
        me = obj.data
        loop_v = [0] * len(me.loops)
        me.loops.foreach_get("vertex_index", loop_v)
        me.color_attributes[A.COL].data.foreach_set("color", [x for vi in loop_v for x in (*cols[vi], 1.0)])
        me.update()
        return obj


def sheet(b, rows, matfn, shade_fn, dfn, skip=None):
    """Quads over a grid of points rows[j][i] (Vectors); dfn(i, j) is the outward direction."""
    for j in range(len(rows) - 1):
        for i in range(len(rows[0]) - 1):
            if skip is not None and skip(i, j):
                continue
            q = [rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]]
            n = A.newell(q)
            if n.length < 1e-9:
                continue
            want = Vector(dfn(i, j))
            n = n.normalized()
            if n.dot(want) < 0:
                n = -n
            c = sum(q, Vector()) / 4
            b.face(q, matfn(c, n), shade_fn(c, n), d=want)


def seg_dist(x, z, pts):
    best = 1e9
    for (ax, az), (bx, bz) in zip(pts[:-1], pts[1:]):
        dx, dz = bx - ax, bz - az
        t = max(0.0, min(1.0, ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz)))
        best = min(best, math.hypot(x - ax - t * dx, z - az - t * dz))
    return best


def resample(pts, step):
    out = [pts[0]]
    for (ax, az), (bx, bz) in zip(pts[:-1], pts[1:]):
        n = max(1, int(math.hypot(bx - ax, bz - az) / step))
        out += [(ax + (bx - ax) * k / n, az + (bz - az) * k / n) for k in range(1, n + 1)]
    return out


def strip(b, pts, width, yfn, mat, shade, lift=0.4):
    """A flat strip (water, road) following [(x, z)] at height yfn(x, z) + lift, mitred at the bends."""
    side = []
    for i, (x, z) in enumerate(pts):
        (ax, az), (bx, bz) = pts[max(i - 1, 0)], pts[min(i + 1, len(pts) - 1)]
        L = math.hypot(bx - ax, bz - az) or 1
        nx_, nz_ = -(bz - az) / L * width / 2, (bx - ax) / L * width / 2
        side.append(((x + nx_, z + nz_), (x - nx_, z - nz_)))
    for (l0, r0), (l1, r1) in zip(side[:-1], side[1:]):
        q = [(l0[0], yfn(*l0) + lift, l0[1]), (l1[0], yfn(*l1) + lift, l1[1]), (r1[0], yfn(*r1) + lift, r1[1]),
             (r0[0], yfn(*r0) + lift, r0[1])]
        b.face(q, mat, shade, d=(0, 1, 0))


WATER_C = RGB(0.36, 0.56, 0.66)
FOAM_C = RGB(0.95, 0.97, 1.0)
DARK_C = RGB(0.05, 0.045, 0.045)


def front_gate(M):
    """The Hobbit ch. 11 'On the Doorstep', ch. 13 'Not at Home', Thror's map (ch. 1): at the head of
    the valley between the Mountain's southern arms, a great dark opening in the cliff-wall, the
    River Running issuing from it and running south. A section of cliff to set into the terrain's
    Mountain (its back is meant to be buried); a dressed bay with a plain doorway (original design)."""
    b = TintBuilder(221)
    rng = random.Random(221)
    W2, ZB = 250.0, -215.0                       # half width; the back edge, buried in the Mountain
    BX, BY, T0 = 52.0, 142.0, 6.0                # the bay round the gate; terrace level
    DW, DH = 19.0, 76.0                          # door half width, height
    ROCK = RGB(0.9, 0.84, 0.76)
    STONE = RGB(0.98, 0.95, 0.9)
    GULLY = (-178.0, -96.0, 88.0, 162.0, 214.0)  # clefts down the face
    BUTT = ((-212.0, 16.0), (-134.0, 22.0), (126.0, 20.0), (192.0, 15.0))   # buttresses (centre, half width)

    def gully(x):
        return max(max(0.0, 1 - abs(x - g) / 10.0) for g in GULLY)

    def butt(x):
        return max(max(0.0, 1 - abs(x - c) / w) ** 0.5 for c, w in BUTT)

    def zf(x):                                   # cliff foot: a shallow bay, the arms swinging forward
        t = x / W2
        return -46 + 30 * t * t + 4 * nz(x, 0, 0.03, 3.0) + 12 * butt(x) - 7 * gully(x)

    def top(x):
        ax = abs(x)
        base = 226 - 36 * smooth(96, 160, ax) - 74 * smooth(168, 214, ax) - 116 * smooth(214, 250, ax)
        rag = 13 * (1 - 2 * abs(nz(x, 0, 0.024, 5.0))) + 7 * nz(x, 0, 0.09, 6.0) - 30 * gully(x)
        return max(2.0, base + rag * (1 - smooth(214, 250, ax)))

    def face_z(x, y):
        t = max(y, 0.0) / max(top(x), 1.0)
        rough = 4.5 * nz(x, y, 0.045, 7.0) + 2.4 * math.sin(x * 0.31 + 3 * nz(x, y, 0.012, 8.0))
        return zf(x) - 0.05 * max(y, 0.0) - 9 * butt(x) * t + rough * smooth(-10, 8, y)

    xs = sorted(set([round(v, 3) for v in lin(-W2, W2, 64)] + [-BX, BX]))
    NV = 9
    cols = []
    for x in xs:
        t = top(x)
        ys = (lin(FOUND, BY, NV) + lin(BY, t, NV)[1:]) if t > BY + 30 else lin(FOUND, t, 2 * NV)
        cols.append([Vector((x, y, face_z(x, y))) for y in ys])
    # the crown behind the face: rising a little, ragged, then the back skirt
    S = [0.05, 0.12, 0.22, 0.36, 0.52, 0.7, 0.86, 1.0]
    for x, col in zip(xs, cols):
        f = col[-1]
        for s_ in S:
            z = f.z + (ZB - f.z) * s_
            fade = 1 - smooth(150, 250, abs(x))
            y = f.y + (14 * s_ ** 0.7 + 7 * nz(x, z, 0.03, 9.0) + (5 if s_ < 0.1 else 0)) * fade
            col.append(Vector((x, max(y, 1.0), z)))
    rows = [[cols[i][j] for i in range(len(xs))] for j in range(len(cols[0]))]
    nface = 2 * NV

    def shade(c, n):
        up = max(n.y, 0.0)
        var = 0.84 + 0.22 * nz(c.x, c.y + c.z, 0.011, 10.0) + 0.06 * nz(c.x, c.y, 0.05, 10.5)
        return ROCK * ((0.64 + 0.36 * up ** 1.4) * (0.78 + 0.22 * smooth(0, 90, c.y)) * var * (1 - 0.25 * gully(c.x)))
    sheet(b, rows, lambda c, n: "erebor_rock", shade, lambda i, j: (0, 0.15, 1) if j < nface else (0, 1, 0.1),
          skip=lambda i, j: j < NV and -BX <= xs[i] and xs[i + 1] <= BX)
    for j in range(len(rows) - 1):                                         # sides and back down to the foundation
        for e, sx in ((0, -1), (len(xs) - 1, 1)):
            a, c = rows[j][e], rows[j + 1][e]
            if j >= nface:
                b.face([a, c, Vector((c.x, FOUND, c.z)), Vector((a.x, FOUND, a.z))], "erebor_rock", ROCK * 0.6, d=(sx, 0, 0))
    for i in range(len(xs) - 1):
        a, c = rows[-1][i], rows[-1][i + 1]
        b.face([a, c, Vector((c.x, FOUND, c.z)), Vector((a.x, FOUND, a.z))], "erebor_rock", ROCK * 0.55, d=(0, 0, -1))
    # The dressed bay cut into the cliff: jambs, soffit and the panel the doorway is set in.
    ib = [xs.index(-BX), xs.index(BX)]
    zp = min(cols[i][j].z for i in ib for j in range(NV + 1)) - 7.0
    for i, sx in zip(ib, (-1, 1)):
        for j in range(NV):
            a, c = cols[i][j], cols[i][j + 1]
            b.face([(a.x, a.y, zp), (c.x, c.y, zp), c, a], "dwarf_stone", STONE * 0.72, d=(-sx, 0, 0))
    for i in range(ib[0], ib[1]):
        a, c = cols[i][NV], cols[i + 1][NV]
        b.face([(a.x, BY, zp), (c.x, BY, zp), c, a], "dwarf_stone", STONE * 0.5, d=(0, -1, 0))
    PAN = STONE * 0.86
    for (x0, x1, y0, y1) in ((-BX, -DW, T0 - 2, BY), (DW, BX, T0 - 2, BY), (-DW, DW, T0 + DH, BY)):
        b.face([(x0, y0, zp), (x1, y0, zp), (x1, y1, zp), (x0, y1, zp)], "dwarf_stone", PAN, d=(0, 0, 1))
    for sx in (-1, 1):                                                     # border bands of the bay
        obox(b, (sx * (BX - 2.5), (T0 + BY) / 2, zp + 1.2), (5, BY - T0, 2.4), "dwarf_stone", STONE * 0.95)
    obox(b, (0, BY - 2.5, zp + 1.2), (2 * BX, 5, 2.4), "dwarf_stone", STONE * 0.95)
    # The doorway: tall, plain and dark, between square pilasters under a massive lintel, a stepped
    # mountain carved above it; a tunnel running back into the dark.
    TD = 48.0
    b.face([(-DW, T0, zp - TD), (DW, T0, zp - TD), (DW, T0 + DH, zp - TD), (-DW, T0 + DH, zp - TD)], "map_paint", DARK_C,
           d=(0, 0, 1))
    for sx in (-1, 1):
        b.face([(sx * DW, T0 - 3, zp), (sx * DW, T0 - 3, zp - TD), (sx * DW, T0 + DH, zp - TD), (sx * DW, T0 + DH, zp)],
               "map_paint", DARK_C * 2.2, d=(-sx, 0, 0))
    b.face([(-DW, T0 + DH, zp), (DW, T0 + DH, zp), (DW, T0 + DH, zp - TD), (-DW, T0 + DH, zp - TD)], "map_paint",
           DARK_C, d=(0, -1, 0))
    for sx in (-1, 1):
        obox(b, (sx * (DW + 6), T0 + 37, zp + 3), (12, 74, 6), "dwarf_stone", STONE)                 # pilasters
        obox(b, (sx * (DW + 6), T0 + 77, zp + 3.6), (16, 6, 7.2), "dwarf_stone", STONE * 1.02)        # capitals
        obox(b, (sx * 36.5, T0 + 46, zp + 0.3), (3.2, 34, 0.8), "map_paint", DARK_C)                  # slits
    obox(b, (0, T0 + 86, zp + 3.4), (64, 12, 6.8), "dwarf_stone", STONE * 1.04)                       # lintel
    for k, w in enumerate((50, 34, 18)):                                                            # the stepped mountain
        obox(b, (0, T0 + 96 + k * 8, zp + 2.4), (w, 8, 4.8), "dwarf_stone", STONE * (1.0 - 0.04 * k))
    # The terrace and its ledge, split by the river's channel; a slab bridge; a stair down.
    ZT = zp + 92
    CX0, CX1 = 3.0, 15.0
    WL = T0 - 2.2
    prism(b, [(-94, zp - TD), (CX0, zp - TD), (CX0, ZT), (-94, ZT)], FOUND, T0, "dwarf_stone", STONE * 0.8,
          top_shade=STONE * 0.92)
    prism(b, [(CX1, zp - 2), (94, zp - 2), (94, ZT), (CX1, ZT)], FOUND, T0, "dwarf_stone", STONE * 0.8,
          top_shade=STONE * 0.92)
    b.face([(CX0, WL, zp - TD), (CX1, WL, zp - TD), (CX1, WL, ZT), (CX0, WL, ZT)], "map_paint", WATER_C * 0.8, d=(0, 1, 0))
    obox(b, (9, T0 + 0.5, zp + 34), (CX1 - CX0 + 6, 1.8, 11), "dwarf_stone", STONE)
    for (x0, x1) in ((-94, -62), (-34, CX0), (CX1, 94)):
        obox(b, ((x0 + x1) / 2, T0 + 1.3, ZT - 1.3), (x1 - x0, 2.6, 2.6), "dwarf_stone", STONE * 0.95)
    for sx in (-1, 1):
        obox(b, (sx * 92.7, T0 + 1.3, (zp + ZT) / 2), (2.6, 2.6, ZT - zp), "dwarf_stone", STONE * 0.95)

    # The valley floor falling away south; the river in a rocky channel, cascading; a path beside it.
    # (only the foot of the valley: below it the map's own land, river and road run on down to Dale)
    ZA = ZT + 30
    river = [q for q in resample([((CX0 + CX1) / 2, ZT), (10, ZT + 26), (4, 92), (-12, 132), (-15, 172), (-5, 215)], 8)
             if q[1] <= ZA]
    path = [q for q in resample([(-48, ZT + 15), (-36, 66), (-34, 100), (-44, 138), (-42, 176), (-30, 215)], 8)
            if q[1] <= ZA]

    def apron(x, z):
        y = 0.8 - 34 * smooth(70, 215, z) - 14 * smooth(110, 250, abs(x)) * smooth(-30, 90, z)
        y += (3 * nz(x, z, 0.02, 11.0) + 1.2 * nz(x, z, 0.08, 12.0)) * (0.4 + 0.6 * smooth(30, 120, z))
        d = seg_dist(x, z, river)
        return y - 5.5 * (1 - smooth(5, 17, d)) - 1.5 * (1 - smooth(4, 10, seg_dist(x, z, path)))

    axs = lin(-W2, W2, 40)
    azs = lin(-62, ZA, 14)

    def ap_mat(c, n):
        return "erebor_rock" if n.y < 0.72 else "erebor_scree"

    def ap_shade(c, n):
        if n.y < 0.72:
            return ROCK * (0.55 + 0.4 * n.y)
        g = smooth(-0.25, 0.35, nz(c.x, c.z, 0.014, 13.0))          # heathy patches among the stones
        v = 0.84 + 0.16 * nz(c.x, c.z, 0.05, 14.0)
        return (RGB(0.84, 0.8, 0.74) * (1 - g) + RGB(0.7, 0.78, 0.5) * g) * (v * (0.9 + 0.1 * n.y))
    P = [[Vector((x, apron(x, z), z)) for x in axs] for z in azs]
    for j in range(len(azs) - 1):
        for i in range(len(axs) - 1):
            q = [P[j][i], P[j + 1][i], P[j + 1][i + 1], P[j][i + 1]]
            c = sum(q, Vector()) / 4
            if c.z < zf(c.x) - 14:
                continue
            n = A.newell(q).normalized()
            if n.y < 0:
                n = -n
            b.face(q, ap_mat(c, n), ap_shade(c, n), d=(0, 1, 0))
    for e, d_ in ((P[-1], (0, 0, 1)),):
        for a, c in zip(e[:-1], e[1:]):
            b.face([a, c, Vector((c.x, a.y - 40, c.z)), Vector((a.x, a.y - 40, a.z))], "erebor_rock", ROCK * 0.5, d=d_)
    for j in range(len(azs) - 1):
        for i, sx in ((0, -1), (len(axs) - 1, 1)):
            a, c = P[j][i], P[j + 1][i]
            b.face([a, c, Vector((c.x, c.y - 40, c.z)), Vector((a.x, a.y - 40, a.z))], "erebor_rock", ROCK * 0.5,
                   d=(sx, 0, 0))
    # the water: down the channel in pools and cascades
    prev = None
    for k, (x, z) in enumerate(river):
        y = apron(x, z) + 2.6
        if prev is not None:
            px, py, pz = prev
            L = math.hypot(x - px, z - pz) or 1
            nx_, nz_ = -(z - pz) / L * 6.5, (x - px) / L * 6.5
            steep = (py - y) / L > 0.18
            b.face([(px + nx_, py, pz + nz_), (x + nx_, y, z + nz_), (x - nx_, y, z - nz_), (px - nx_, py, pz - nz_)],
                   "map_paint", FOAM_C * 0.92 if steep else WATER_C, d=(0, 1, 0))
        prev = (x, y, z)
    b.face([(CX0, WL, ZT), (CX1, WL, ZT), (CX1 + 1, apron(CX1, ZT + 4) + 2.6, ZT + 6),
            (CX0 - 1, apron(CX0, ZT + 4) + 2.6, ZT + 6)], "map_paint", FOAM_C, d=(0, 0.4, 1))
    strip(b, path, 9, lambda x, z: apron(x, z), "dwarf_stone", RGB(1.0, 0.93, 0.8), lift=0.6)
    for k in range(4, len(path) - 1, 3):                                  # steps where it drops
        (ax, az), (bx_, bz) = path[k], path[k + 1]
        if apron(ax, az) - apron(bx_, bz) > 1.4:
            obox(b, (ax, apron(ax, az) + 0.4, az), (10, 1.6, 1.4), "dwarf_stone", RGB(0.9, 0.84, 0.72),
                 yaw=math.atan2(bx_ - ax, bz - az))
    for k in range(5):                                                     # the stair from the terrace
        y1 = T0 - 1.2 * (k + 1) + 1.2
        obox(b, (-48, (FOUND + y1) / 2, ZT + 1.6 + 3.2 * k), (24, y1 - FOUND, 3.2), "dwarf_stone", STONE * 0.9)
    # talus at the cliff foot, boulders along the banks, crags on the crest
    for k in range(30):
        x = rng.uniform(-235, 235)
        if abs(x) < 104:
            continue
        z = zf(x) + rng.uniform(2, 22)
        b.boulder((x, apron(x, z) - 3, z), rng.uniform(7, 17), "erebor_rock", ROCK * rng.uniform(0.7, 0.92))
    for k in range(46):                                                   # stones strewn over the valley floor
        x, z = rng.uniform(-235, 235), rng.uniform(40, ZA - 6)
        if (abs(x) < 100 and z < ZT + 22) or seg_dist(x, z, river) < 16 or seg_dist(x, z, path) < 9:
            continue
        b.boulder((x, apron(x, z) - 1.5, z), rng.uniform(3, 9), "erebor_rock", ROCK * rng.uniform(0.72, 0.95))
    for k in range(9):
        x = rng.uniform(-170, 170)
        col = cols[min(range(len(xs)), key=lambda i: abs(xs[i] - x))]
        p = col[2 * NV + 2]
        b.boulder((p.x, p.y - 4, p.z), rng.uniform(14, 24), "erebor_rock", ROCK * rng.uniform(0.85, 1.0))
    return b, [2 * W2, 215 - ZB], max(v.y for v in b.verts)


def gable_house(b, x, z, y0, w, d, h, pitch, yaw, wall_c, roof_c, wall_mat="dale_stone", roof_mat="dale_roof",
                over=0.8):
    """A stone house with a steep gabled roof, ridge along local z (length d). Returns the ridge height."""
    cy, sy = math.cos(yaw), math.sin(yaw)

    def P(u, y, v):
        return (x + u * cy + v * sy, y, z - u * sy + v * cy)
    c = P(0, h / 2, 0)
    for (ua, va), (ub, vb) in (((-w / 2, -d / 2), (w / 2, -d / 2)), ((w / 2, -d / 2), (w / 2, d / 2)),
                               ((w / 2, d / 2), (-w / 2, d / 2)), ((-w / 2, d / 2), (-w / 2, -d / 2))):
        b.face([P(ua, y0 - 4, va), P(ub, y0 - 4, vb), P(ub, y0 + h, vb), P(ua, y0 + h, va)], wall_mat,
               wall_c * (0.86 if abs(va - vb) > 0.1 else 1.0), away=c)
    t = math.tan(math.radians(pitch))
    ry = y0 + h + w / 2 * t
    for s in (-1, 1):
        b.face([P(-w / 2, y0 + h, s * d / 2), P(w / 2, y0 + h, s * d / 2), P(0, ry, s * d / 2)], wall_mat, wall_c * 0.95,
               away=c)
    ey = y0 + h - over * t
    for s in (-1, 1):
        b.face([P(s * (w / 2 + over), ey, -d / 2 - over), P(s * (w / 2 + over), ey, d / 2 + over),
                P(0, ry, d / 2 + over), P(0, ry, -d / 2 - over)], roof_mat, roof_c * (0.84 if s < 0 else 1.0), away=c)
    return ry


def broken_house(b, rng, x, z, y0, w, d, h, yaw, c, gable=False, pitch=55):
    """A roofless shell: four broken walls, perhaps one gable end still standing."""
    cy, sy = math.cos(yaw), math.sin(yaw)

    def P(u, v):
        return (x + u * cy + v * sy, z - u * sy + v * cy)
    poly = [P(-w / 2, -d / 2), P(w / 2, -d / 2), P(w / 2, d / 2), P(-w / 2, d / 2)]
    ph = rng.random() * 10
    lo = rng.uniform(0.15, 0.45)

    def hf(s, px, pz):
        v = 0.55 + 0.45 * math.sin(s * 17 + ph) * math.cos(s * 6 + ph) + rng.uniform(-0.15, 0.15)
        return y0 + max(1.2, h * min(max(v, lo), 1.0))
    A.ring_wall(b, poly, 0.9, y0 - 3, hf, "dale_stone", seg=max(w, d) / 2.2, shade=c)
    if gable:
        s = rng.choice((-1, 1))
        t = math.tan(math.radians(pitch))
        ry = y0 + h + w / 2 * t

        def Q(u, y, v):
            return (x + u * cy + v * sy, y, z - u * sy + v * cy)
        for k, off in enumerate((0.45, -0.45)):
            pts = [Q(-w / 2, y0 + h * 0.6, s * d / 2 + off), Q(w / 2, y0 + h * 0.6, s * d / 2 + off),
                   Q(w / 2, y0 + h, s * d / 2 + off), Q(w * 0.1, ry - 1.5, s * d / 2 + off), Q(-w / 2, y0 + h, s * d / 2 + off)]
            b.face(pts, "dale_stone", c * (1.0 if k == 0 else 0.8), away=Q(0, y0 + h, 0))


def dale(M, ruined=False):
    """Dale in the valley between the Mountain's southern arms, inside the eastward loop of the River
    Running: walls and towers, a stone bridge, steep roofs, the market square and a great house.
    The same streets and houses serve the town whole (TA 3018) and ruined (TA 2941)."""
    b = TintBuilder(232 if ruined else 231)
    L = random.Random(230)                       # the layout: identical whole or ruined
    R = random.Random(233)                       # how each piece is broken
    E, MARGIN = 225.0, 50.0
    river = [(28, -232), (90, -180), (146, -106), (170, -14), (158, 76), (114, 146), (36, 190), (-72, 232)]
    for _ in range(3):                                                    # round the bends (Chaikin)
        river = [river[0]] + [q for a_, c_ in zip(river[:-1], river[1:]) for q in
                              ((0.75 * a_[0] + 0.25 * c_[0], 0.75 * a_[1] + 0.25 * c_[1]),
                               (0.25 * a_[0] + 0.75 * c_[0], 0.25 * a_[1] + 0.75 * c_[1]))] + [river[-1]]
    TC = (-16.0, 4.0)
    NW = 16
    wall = []
    for k in range(NW):
        a = TAU * (k + 0.5) / NW
        wall.append((TC[0] + 128 * math.cos(a) * (1 + 0.04 * math.sin(3 * a + 1.0)),
                     TC[1] + 116 * math.sin(a) * (1 + 0.04 * math.cos(2 * a + 0.4))))

    def wmid(k):
        (ax, az), (bx_, bz) = wall[k], wall[(k + 1) % NW]
        return ((ax + bx_) / 2, (az + bz) / 2)
    GATES = {NW - 1: wmid(NW - 1), 11: wmid(11)}  # east (to the bridge) and north (to the Mountain)
    EG, NG = GATES[NW - 1], GATES[11]
    SQX, SQZ, SQW, SQD = -8.0, 16.0, 30.0, 23.0   # the market square
    HALL = (-60.0, 14.0, 24.0, 50.0)              # the great house: centre, width (x), length (z)
    TWR = (-50.0, -28.0)                          # its tower
    streets = [resample([NG, (NG[0] + 3, -50), (SQX - 6, SQZ - SQD)], 6),
               resample([EG, (74, 8), (SQX + SQW, SQZ + 2)], 6),
               resample([(SQX + 4, SQZ + SQD), (0, 76), (12, TC[1] + 108)], 6)]
    BZ = EG[1] + 1                                # the bridge line, across the river east of the gate
    BX0, BX1, DY = 142.0, 194.0, 8.6
    roads = [resample([NG, (NG[0] - 4, -172), (NG[0] - 18, -E)], 10),
             resample([(EG[0], EG[1]), (BX0 - 6, BZ)], 10), resample([(BX1 + 6, BZ), (E, BZ + 6)], 10)]

    def edge(x, z):
        return smooth(0, MARGIN, min(E - abs(x), E - abs(z)))

    def town_r(x, z):
        return math.hypot((x - TC[0]) / 1.1, z - TC[1])

    def ground(x, z):
        lvl = 2.7 + 0.9 * (1 - smooth(96, 150, town_r(x, z))) + 0.45 * nz(x, z, 0.02, 21.0)
        lvl -= 2.0 * (1 - smooth(11, 21, seg_dist(x, z, river)))
        return lvl * edge(x, z)

    def wy(x, z):
        return 2.0 * edge(x, z)

    # ---- the ground plate, tapering to the base level at its edges
    def g_mat(c, n):
        return "dale_ash" if ruined else "map_grass"

    def g_shade(c, n):
        v = 0.9 + 0.12 * nz(c.x, c.z, 0.03, 22.0)
        ins = 1 - smooth(100, 150, town_r(c.x, c.z))
        if ruined:                         # the Desolation of the Dragon: burnt black in the town, grey-brown beyond
            far = smooth(-0.3, 0.4, nz(c.x, c.z, 0.012, 23.0)) * (1 - ins)
            return (RGB(1.0, 0.95, 0.86) * (1 - far) + RGB(1.0, 1.0, 0.8) * 1.25 * far) * v * (1.12 - 0.42 * ins)
        return (RGB(0.95, 1.0, 0.82) * (1 - ins) + RGB(0.88, 0.88, 0.7) * ins) * v
    gx = lin(-E, E, 30)
    field(b, gx, gx, ground, g_mat, shade_fn=g_shade)
    # (blue enough, ruined or whole, for the atlas to know it for water and hand it to the map's own river)
    strip(b, river, 26, wy, "map_paint", RGB(0.26, 0.36, 0.45) if ruined else WATER_C, lift=0.0)
    PAVE = RGB(0.86, 0.84, 0.8) * (0.56 if ruined else 1.0)
    for st in streets:
        strip(b, st, 8, ground, "dale_stone", PAVE, lift=0.3)
    for rd in roads:
        strip(b, rd, 7, ground, "dale_stone", PAVE * 0.92, lift=0.3)
    sq = [(SQX - SQW, SQZ - SQD), (SQX + SQW, SQZ - SQD), (SQX + SQW, SQZ + SQD), (SQX - SQW, SQZ + SQD)]
    b.face([(px, ground(SQX, SQZ) + 0.35, pz) for px, pz in sq], "dale_stone", PAVE * 1.04, d=(0, 1, 0))
    gy = ground(SQX, SQZ)

    # ---- the town wall, its towers and two gates
    STONE_W = RGB(0.93, 0.9, 0.84)
    ROOF_B = RGB(0.5, 0.57, 0.7)
    for k in range(NW):
        a, c = wall[k], wall[(k + 1) % NW]
        pieces = [(a, c)]
        if k in GATES:
            g = GATES[k]
            L_ = math.hypot(c[0] - a[0], c[1] - a[1])
            ux, uz = (c[0] - a[0]) / L_, (c[1] - a[1]) / L_
            pieces = [(a, (g[0] - ux * 9, g[1] - uz * 9)), ((g[0] + ux * 9, g[1] + uz * 9), c)]
        for (pa, pc) in pieces:
            L_ = math.hypot(pc[0] - pa[0], pc[1] - pa[1])
            yaw = math.atan2(pc[0] - pa[0], pc[1] - pa[1])
            yb = min(ground(*pa), ground(*pc)) - 4
            if not ruined:
                obox(b, ((pa[0] + pc[0]) / 2, (yb + 18) / 2, (pa[1] + pc[1]) / 2), (5, 18 - yb, L_ + 2.5), "dale_stone",
                     STONE_W, yaw=yaw)
                nm = max(1, int(L_ / 7.5))
                ox, oz = math.cos(yaw), -math.sin(yaw)               # local +x: outward or inward
                cx_, cz_ = (pa[0] + pc[0]) / 2, (pa[1] + pc[1]) / 2
                if (cx_ - TC[0]) * ox + (cz_ - TC[1]) * oz < 0:
                    ox, oz = -ox, -oz
                for q in range(nm):
                    t = (q + 0.5) / nm
                    mx, mz = pa[0] + (pc[0] - pa[0]) * t + ox * 1.6, pa[1] + (pc[1] - pa[1]) * t + oz * 1.6
                    obox(b, (mx, 19.6, mz), (1.8, 3.2, 3.4), "dale_stone", STONE_W, yaw=yaw)
            else:
                nps = max(1, int(L_ / 7))
                for q in range(nps):
                    t0, t1 = q / nps, (q + 1) / nps
                    hh = R.random()
                    if hh < 0.16:
                        continue                                   # a breach
                    top = max(ground(*pa), ground(*pc)) + 1.0 + 13 * min(1.0, hh * 1.2) * R.uniform(0.5, 1.0)
                    qa = (pa[0] + (pc[0] - pa[0]) * t0, pa[1] + (pc[1] - pa[1]) * t0)
                    qc = (pa[0] + (pc[0] - pa[0]) * t1, pa[1] + (pc[1] - pa[1]) * t1)
                    obox(b, ((qa[0] + qc[0]) / 2, (yb + top) / 2, (qa[1] + qc[1]) / 2), (5, top - yb, L_ / nps + 0.2),
                         "dale_stone", RGB(0.62, 0.6, 0.57) * R.uniform(0.45, 0.95), yaw=yaw)
                    if hh < 0.3:
                        b.rubble((qa[0] + qc[0]) / 2, (qa[1] + qc[1]) / 2, 7, 3, ground(*qa), "dale_stone", (2, 4.5),
                                 RGB(0.6, 0.58, 0.55))
    towers = [wall[k] for k in range(0, NW, 2)]
    for g_k, g in GATES.items():
        a, c = wall[g_k], wall[(g_k + 1) % NW]
        L_ = math.hypot(c[0] - a[0], c[1] - a[1])
        for s in (-1, 1):
            towers.append((g[0] + s * (c[0] - a[0]) / L_ * 11, g[1] + s * (c[1] - a[1]) / L_ * 11))
    for i, (tx, tz) in enumerate(towers):
        ty = ground(tx, tz)
        r = 7.5 if i < NW // 2 else 6.5
        if not ruined:
            prism(b, ngon(tx, tz, r, 10, 0.2), ty - 6, ty + 25, "dale_stone", STONE_W * 1.02, top=False)
            prism(b, ngon(tx, tz, r + 1.0, 10, 0.2), ty + 23, ty + 26, "dale_stone", STONE_W, top=False)
            pyramid(b, ngon(tx, tz, r + 1.6, 10, 0.2), ty + 26, (tx, ty + 26 + r * 2.6, tz), "dale_roof", ROOF_B)
        else:
            ph = R.random() * 9
            hgt = R.uniform(9, 24)
            A.ring_wall(b, ngon(tx, tz, r, 10, 0.2), 2.2, ty - 5,
                        lambda s, x_, z_, ph=ph, hgt=hgt: ty + max(3.0, hgt * (0.55 + 0.45 * math.sin(s * 11 + ph))),
                        "dale_stone", seg=r * 0.7, shade=RGB(0.62, 0.6, 0.56) * R.uniform(0.55, 0.95))
            b.rubble(tx + R.uniform(-8, 8), tz + R.uniform(-8, 8), 9, 4, ty, "dale_stone", (2, 5), RGB(0.6, 0.58, 0.55))
    for g in GATES.values():                                                # gate arches / their broken stumps
        k = [kk for kk, gg in GATES.items() if gg == g][0]
        a, c = wall[k], wall[(k + 1) % NW]
        yaw = math.atan2(c[0] - a[0], c[1] - a[1])
        if not ruined:
            obox(b, (g[0], ground(*g) + 17, g[1]), (8, 6, 20), "dale_stone", STONE_W, yaw=yaw)
            obox(b, (g[0], ground(*g) + 6, g[1]), (5.6, 11, 9.5), "map_paint", RGB(0.42, 0.28, 0.18), yaw=yaw)

    # ---- the bridge over the river east of the gate (the middle arch fallen in the ruin)
    spans = [(BX0, BX0 + 17.3), (BX0 + 17.3, BX0 + 34.7), (BX0 + 34.7, BX1)]
    BC = RGB(0.9, 0.87, 0.8) if not ruined else RGB(0.62, 0.6, 0.56)
    for k, (xa, xb) in enumerate(spans):
        if ruined and k == 1:
            continue
        obox(b, ((xa + xb) / 2, DY - 1.3, BZ), (xb - xa + 0.6, 2.6, 10), "dale_stone", BC * 1.05)
        for sz in (-1, 1):
            if not (ruined and R.random() < 0.5):
                obox(b, ((xa + xb) / 2, DY + 0.8, BZ + sz * 4.4), (xb - xa, 1.6, 1.0), "dale_stone", BC)
            arc = [(xa + (xb - xa) * i / 8, 2.4 + 3.2 * math.sin(math.pi * i / 8)) for i in range(9)]
            for (u0, v0), (u1, v1) in zip(arc[:-1], arc[1:]):
                b.face([(u0, v0, BZ + sz * 5), (u1, v1, BZ + sz * 5), (u1, DY - 2.6, BZ + sz * 5),
                        (u0, DY - 2.6, BZ + sz * 5)], "dale_stone", BC * 0.86, d=(0, 0, sz))
    for k, px in enumerate((BX0 + 17.3, BX0 + 34.7)):
        top = DY - 2.6 if not ruined else DY - R.uniform(4.5, 6.0)
        obox(b, (px, (top - 2) / 2, BZ), (4.2, top + 2, 11), "dale_stone", BC * 0.92)
        prism(b, [(px - 2.1, BZ - 5.5), (px + 2.1, BZ - 5.5), (px, BZ - 9.5)], -2, top - 1.5, "dale_stone", BC * 0.9)
    for xe in (BX0 - 5, BX1 + 5):
        obox(b, (xe, (ground(xe, BZ) - 4 + DY) / 2, BZ), (10, DY - ground(xe, BZ) + 4, 11), "dale_stone", BC)
    if ruined:
        for k in range(6):
            obox(b, (BX0 + 26 + R.uniform(-7, 7), 1.2, BZ + R.uniform(-6, 6)), (R.uniform(3, 6), 2.6, R.uniform(3, 6)),
                 "dale_stone", BC * 0.8, yaw=R.uniform(0, 3), pitch=R.uniform(-0.4, 0.4))

    # ---- the market square: fountain and stalls; the great house and its tower
    prism(b, ngon(SQX, SQZ, 6.5, 12), gy - 1, gy + 1.6, "dale_stone", PAVE * 0.95, top=False)
    b.face([(px, gy + 1.3, pz) for px, pz in ngon(SQX, SQZ, 5.6, 12)], "map_paint",
           WATER_C if not ruined else RGB(0.3, 0.3, 0.3), d=(0, 1, 0))
    if not ruined:
        tube(b, (SQX, gy, SQZ), (SQX, gy + 6, SQZ), 1.0, 0.8, 6, "dale_stone", PAVE)
        AWN = [RGB(0.85, 0.25, 0.2), RGB(0.95, 0.78, 0.25), RGB(0.25, 0.45, 0.8), RGB(0.3, 0.62, 0.3), RGB(0.95, 0.94, 0.9)]
        k = 0
        for side, (ax, az, bx_, bz, nx_, nz_) in enumerate(((SQX - SQW + 4, SQZ - SQD + 4, SQX + SQW - 4, SQZ - SQD + 4, 0, 1),
                                                            (SQX - SQW + 4, SQZ + SQD - 4, SQX + SQW - 4, SQZ + SQD - 4, 0, -1),
                                                            (SQX + SQW - 4, SQZ - SQD + 10, SQX + SQW - 4, SQZ + SQD - 10, -1, 0))):
            n_ = 6 if side < 2 else 3
            for q in range(n_):
                t = (q + 0.5) / n_
                x_, z_ = ax + (bx_ - ax) * t, az + (bz - az) * t
                if any(seg_dist(x_, z_, st) < 7 for st in streets):
                    continue
                yaw = math.atan2(nx_, nz_)
                obox(b, (x_, gy + 1.4, z_), (5.6, 2.8, 3.2), "map_paint", RGB(0.55, 0.4, 0.28), yaw=yaw)
                cyw, syw = math.cos(yaw), math.sin(yaw)
                pts = [(-3.4, 5.4, -2.8), (3.4, 5.4, -2.8), (3.4, 3.6, 2.6), (-3.4, 3.6, 2.6)]
                b.face([(x_ + u * cyw + v * syw, gy + yy, z_ - u * syw + v * cyw) for u, yy, v in pts], "map_paint",
                       AWN[k % len(AWN)], d=(0, 1, 0))
                k += 1
    hx, hz, hw, hd = HALL
    hy = ground(hx, hz)
    if not ruined:
        prism(b, [(hx - hw / 2 - 2, hz - hd / 2 - 2), (hx + hw / 2 + 2, hz - hd / 2 - 2), (hx + hw / 2 + 2, hz + hd / 2 + 2),
                  (hx - hw / 2 - 2, hz + hd / 2 + 2)], hy - 3, hy + 1.2, "dale_stone", PAVE * 0.95)
        ry = gable_house(b, hx, hz, hy + 1.2, hw, hd, 15, 56, 0.0, RGB(1.0, 0.96, 0.88), RGB(0.78, 0.3, 0.22))
        obox(b, (hx, ry + 0.4, hz), (1.4, 1.2, hd + 1.6), "map_paint", RGB(0.95, 0.75, 0.3))           # gilded ridge
        gable_house(b, hx + hw / 2 + 5, hz + 4, hy + 1.2, 12, 14, 9, 50, math.pi / 2, RGB(1.0, 0.96, 0.88),
                    RGB(0.78, 0.3, 0.22))                                                                # porch
        tx, tz = TWR
        obox(b, (tx, hy + 22, tz), (15, 48, 15), "dale_stone", RGB(0.97, 0.93, 0.86))
        obox(b, (tx, hy + 45.5, tz), (17.5, 3, 17.5), "dale_stone", RGB(0.97, 0.93, 0.86))
        pyramid(b, [(tx - 9, tz - 9), (tx + 9, tz - 9), (tx + 9, tz + 9), (tx - 9, tz + 9)], hy + 47,
                (tx, hy + 74, tz), "dale_roof", RGB(0.78, 0.3, 0.22))
        for s in (-1, 1):
            obox(b, (tx + s * 7.6, hy + 34, tz), (0.6, 7, 2.2), "map_paint", DARK_C)
            obox(b, (tx, hy + 34, tz + s * 7.6), (2.2, 7, 0.6), "map_paint", DARK_C)
    else:
        broken_house(b, R, hx, hz, hy, hw, hd, 13, 0.0, RGB(0.6, 0.58, 0.55), gable=True, pitch=56)
        tx, tz = TWR
        A.ring_wall(b, [(tx - 7, tz - 7), (tx + 7, tz - 7), (tx + 7, tz + 7), (tx - 7, tz + 7)], 2.4, hy - 4,
                    lambda s, x_, z_: hy + 14 + 18 * abs(math.sin(s * 9 + 1.3)), "dale_stone", seg=3.5,
                    shade=RGB(0.55, 0.53, 0.5))
        b.rubble(tx + 14, tz + 6, 14, 7, hy, "dale_stone", (3, 6), RGB(0.6, 0.58, 0.55))

    # ---- houses: steep roofs along the streets, a few outside the walls by the roads
    def inside(x, z, inset):
        a = math.atan2(z - TC[1], (x - TC[0]))
        rr = math.hypot(x - TC[0], z - TC[1])
        lim = math.hypot(128 * math.cos(a), 116 * math.sin(a))
        return rr < lim - inset

    def free(x, z, rad):
        if abs(x - SQX) < SQW + rad and abs(z - SQZ) < SQD + rad:
            return False
        if abs(x - hx) < hw / 2 + rad + 3 and abs(z - hz) < hd / 2 + rad + 2:
            return False
        if math.hypot(x - TWR[0], z - TWR[1]) < 12 + rad:
            return False
        if any(seg_dist(x, z, st) < rad + 4 for st in streets):
            return False
        return all(math.hypot(x - tx, z - tz) > rad + 8 for tx, tz in towers)
    houses = []
    for _ in range(4000):
        if len(houses) >= 104:
            break
        x, z = L.uniform(-150, 120), L.uniform(-115, 125)
        if not inside(x, z, 14) or not free(x, z, 6):
            continue
        if any(math.hypot(x - px, z - pz) < 15.5 for px, pz, *_ in houses):
            continue
        near = min(streets, key=lambda st: seg_dist(x, z, st))
        k = min(range(len(near) - 1), key=lambda i: seg_dist(x, z, near[i:i + 2]))
        yaw = math.atan2(near[k + 1][0] - near[k][0], near[k + 1][1] - near[k][1])
        if seg_dist(x, z, near) > 34:
            yaw = math.atan2(x - TC[0], z - TC[1]) + math.pi / 2
        houses.append((x, z, L.uniform(9, 11.5), L.uniform(12, 17), L.uniform(6.5, 9.5), L.uniform(52, 58),
                       yaw + L.uniform(-0.06, 0.06), L.random()))
    for rd in roads:
        for p in rd[2:-2:2]:
            x, z = p[0] + L.choice((-1, 1)) * L.uniform(13, 17), p[1] + L.uniform(-4, 4)
            if inside(x, z, -16) or seg_dist(x, z, river) < 24 or abs(x) > E - 30 or abs(z) > E - 30:
                continue
            if any(math.hypot(x - px, z - pz) < 15 for px, pz, *_ in houses):
                continue
            houses.append((x, z, L.uniform(9, 11), L.uniform(12, 15), L.uniform(5.5, 7.5), L.uniform(52, 58),
                           math.atan2(rd[-1][0] - rd[0][0], rd[-1][1] - rd[0][1]), L.random()))
    ROOFS = [RGB(0.5, 0.57, 0.7), RGB(0.8, 0.4, 0.28), RGB(0.62, 0.45, 0.32), RGB(0.5, 0.57, 0.7)]
    for (x, z, w, d, h, pitch, yaw, u) in houses:
        y0 = ground(x, z)
        if not ruined:
            gable_house(b, x, z, y0, w, d, h, pitch, yaw, RGB(1.0, 0.95, 0.86) * (0.92 + 0.08 * u),
                        ROOFS[int(u * 4) % 4] * (0.92 + 0.1 * u))
        else:
            fate = R.random()
            sc = RGB(0.6, 0.58, 0.55) * R.uniform(0.38, 0.9)
            if fate < 0.6:
                broken_house(b, R, x, z, y0, w, d, h, yaw, sc, gable=R.random() < 0.3, pitch=pitch)
            elif fate < 0.88:
                broken_house(b, R, x, z, y0, w, d, h * 0.35, yaw, sc)
                b.rubble(x, z, 7, 2, y0, "dale_stone", (2, 4), sc)
            else:
                b.rubble(x, z, 8, 4, y0, "dale_stone", (2.5, 5), sc)
            if R.random() < 0.35:                                          # a charred beam
                obox(b, (x + R.uniform(-4, 4), y0 + 0.8, z + R.uniform(-4, 4)), (0.9, 0.9, R.uniform(7, 12)),
                     "map_paint", RGB(0.1, 0.08, 0.07), yaw=R.uniform(0, 3), pitch=R.uniform(-0.25, 0.25))
    # ---- outside the walls: fields and orchards in the loop (whole), weeds and dead trees (ruined)
    if not ruined:
        FIELDS = [RGB(0.86, 0.76, 0.42), RGB(0.62, 0.7, 0.36), RGB(0.78, 0.66, 0.4), RGB(0.7, 0.74, 0.38)]
        k = 0
        for _ in range(300):
            if k >= 14:
                break
            x, z = L.uniform(-205, 205), L.uniform(-205, 205)
            if inside(x, z, -20) or seg_dist(x, z, river) < 34 or any(seg_dist(x, z, rd) < 22 for rd in roads):
                continue
            if abs(x) > E - 60 or abs(z) > E - 60:
                continue
            yaw = L.uniform(-0.4, 0.4)
            w, d = L.uniform(26, 40), L.uniform(40, 60)
            cyw, syw = math.cos(yaw), math.sin(yaw)
            pts = [(x + u * cyw + v * syw, z - u * syw + v * cyw) for u, v in ((-w / 2, -d / 2), (w / 2, -d / 2),
                                                                               (w / 2, d / 2), (-w / 2, d / 2))]
            b.face([(px, ground(px, pz) + 0.9, pz) for px, pz in pts], "map_paint", FIELDS[k % 4], d=(0, 1, 0))
            k += 1
    for _ in range(400 if not ruined else 120):
        x, z = L.uniform(-210, 210), L.uniform(-210, 210)
        if inside(x, z, -14) or seg_dist(x, z, river) < 20 or any(seg_dist(x, z, rd) < 10 for rd in roads):
            continue
        if abs(x) > E - 22 or abs(z) > E - 22 or L.random() < 0.55:
            continue
        y = ground(x, z)
        hgt = L.uniform(8, 12)
        if not ruined:
            tube(b, (x, y - 1, z), (x, y + hgt * 0.5, z), 0.9, 0.7, 4, "map_paint", RGB(0.4, 0.3, 0.22), caps=False)
            # (deep greens: vertex colours are linear, and a mid green read pale blue under the haze)
            b.boulder((x, y + hgt * 0.55, z), hgt * 0.62, "map_paint", RGB(0.11, 0.17, 0.075) * L.uniform(0.85, 1.15))
        elif L.random() < 0.5:
            tube(b, (x, y - 1, z), (x + L.uniform(-1, 1), y + hgt * 0.7, z), 0.8, 0.3, 4, "map_paint",
                 RGB(0.16, 0.13, 0.11), caps=False)
    return b, [2 * E, 2 * E], max(v.y for v in b.verts)


def dale_town(M):
    return dale(M, ruined=False)


def dale_ruins(M):
    return dale(M, ruined=True)


def ravenhill(M):
    """The Hobbit ch. 11 'On the Doorstep', ch. 15 'The Gathering of the Clouds': the high rocky hill at
    the end of the southern spur, with the Dwarves' old look-out post on its top: chambers cut in the
    rock, steps, and a small guard-house. The spur runs back north (-Z) toward the Mountain."""
    b = TintBuilder(241)
    rng = random.Random(241)
    E = 200.0
    LEDGE, CTOP, FZ = 58.0, 94.0, 14.0          # (low: the map's own peak gives the height)         # ledge before the chambers; crag top; the crag's south face
    ROCK = RGB(0.88, 0.83, 0.76)
    STONE = RGB(0.97, 0.93, 0.86)

    def hill(x, z):
        r = math.hypot(x * 1.04, z)
        u = min(r / 100.0, 1.0)                  # a steep summit on the map's own peak (the land falls ~300 m around)
        h = 34 * (1 - u) ** 1.2 + 24 * (1 - smooth(10, 82, r))
        dx_, dz_ = max(0.0, abs(x) - 38), max(0.0, FZ - z, z - (FZ + 18))      # the shelf before the chambers
        h = max(h, LEDGE - 1.1 * math.hypot(dx_, dz_)) if z > FZ - 30 else h
        spur = 26 * math.exp(-((x + 0.1 * z) / 46) ** 2) * smooth(-10, -70, z) * (1 - smooth(60, 98, -z))
        h = max(h, spur)
        h += (1 - abs(nz(x, z, 0.014, 31.0))) ** 3 * 13 * smooth(36, 60, r) * (1 - smooth(80, 98, r))
        h += 2.5 * nz(x, z, 0.045, 32.0) * (1 - smooth(90, 99, r))
        return max(0.0, h) * (1 - smooth(96, 100, r))

    def h_mat(c, n):
        r = math.hypot(c.x, c.z)
        return "erebor_rock" if n.y < 0.8 - 0.08 * nz(c.x, c.z, 0.03, 34.0) or r < 50 else "map_heath"

    def h_shade(c, n):
        if h_mat(c, n) == "erebor_rock":
            return ROCK * (0.6 + 0.4 * max(n.y, 0) ** 1.2)
        v = 0.88 + 0.14 * nz(c.x, c.z, 0.03, 33.0)
        return RGB(0.96, 0.96, 0.84) * v * (0.82 + 0.18 * n.y)
    radii = [0, 12, 24, 34, 44, 54, 64, 72, 80, 88, 94, 100, 106]
    polar_field(b, 0, 0, radii, 56, lambda r, a: hill(r * math.cos(a), r * math.sin(a)), h_mat, shade_fn=h_shade,
                centre_h=hill(0, 0))
    # The summit crag: a knob of rock on the hill top, its south face cut sheer for the chambers.
    foot, topp = [], []
    for k in range(16):
        a = TAU * k / 16
        rr = 44 * (1 + rng.uniform(-0.12, 0.12))
        x, z = rr * math.cos(a) * 1.1, rr * math.sin(a) * 0.82
        foot.append((x, min(z, FZ)))
        topp.append((x * 0.78 + rng.uniform(-2, 2), min(z * 0.78 + rng.uniform(-2, 2), FZ)))
    prism(b, foot, LEDGE - 14, CTOP - 12, "erebor_rock", ROCK * 0.82, poly_top=[(x * 0.94, z if z >= FZ else z * 0.94)
                                                                                  for x, z in topp], top=False)
    prism(b, [(x * 0.94, z if z >= FZ else z * 0.94) for x, z in topp], CTOP - 12, CTOP, "erebor_rock", ROCK * 0.9,
          poly_top=[(x * 0.86, z if z >= FZ else z * 0.86) for x, z in topp], top_shade=ROCK * 1.0)
    for k in range(10):
        a = rng.uniform(math.pi * 1.05, math.pi * 1.95)
        b.boulder((52 * math.cos(a), hill(52 * math.cos(a), 44 * math.sin(a)) - 2, 44 * math.sin(a)),
                  rng.uniform(7, 13), "erebor_rock", ROCK * rng.uniform(0.75, 0.92))
    # the paved ledge before the chambers, and a low parapet along its edge
    b.face([(-37, LEDGE + 0.5, FZ), (37, LEDGE + 0.5, FZ), (37, LEDGE + 0.5, FZ + 17), (-37, LEDGE + 0.5, FZ + 17)],
           "dwarf_stone", STONE * 0.9, d=(0, 1, 0))
    for (x0, x1) in ((-37, -9), (9, 37)):
        obox(b, ((x0 + x1) / 2, LEDGE + 1.4, FZ + 16.4), (x1 - x0, 2.4, 1.6), "dwarf_stone", STONE * 0.9)
    # chambers cut in the rock: three doorways under lintels, windows above
    for x, w, h in ((-21, 7, 11), (0, 9, 15), (21, 7, 11)):
        obox(b, (x, LEDGE + h / 2, FZ + 0.2), (w, h, 0.6), "map_paint", DARK_C)
        for sx in (-1, 1):
            obox(b, (x + sx * (w / 2 + 1.2), LEDGE + h / 2 + 0.5, FZ + 0.8), (2.4, h + 1, 1.6), "dwarf_stone", STONE)
        obox(b, (x, LEDGE + h + 1.6, FZ + 0.9), (w + 6, 2.4, 1.8), "dwarf_stone", STONE * 1.03)
    for x in (-29, -10.5, 10.5, 29):
        obox(b, (x, LEDGE + 21, FZ + 0.2), (2.2, 3.2, 0.6), "map_paint", DARK_C)
    # the stair cut up the crag's east flank to the top
    for k in range(14):
        y1 = LEDGE + (k + 1) * (CTOP - LEDGE) / 14
        obox(b, (44, (LEDGE - 4 + y1) / 2, FZ - 1 - k * 2.6), (8, y1 - LEDGE + 4, 2.6), "dwarf_stone", STONE * 0.88)
    # the guard-house on top: square, stone, a parapet, a dark door; a low wall round the look-out
    gx_, gz_ = -6.0, -8.0
    obox(b, (gx_, CTOP + 5.5, gz_), (24, 11, 19), "dwarf_stone", STONE)
    for px, pz in ([(gx_ + u, gz_ + sz * 8.4) for u in (-10.6, -5.3, 0.0, 5.3, 10.6) for sz in (-1, 1)]
                   + [(gx_ + sx * 10.6, gz_ + v) for v in (-4.2, 0.0, 4.2) for sx in (-1, 1)]):
        obox(b, (px, CTOP + 12.2, pz), (2.6, 2.6, 2.6), "dwarf_stone", STONE * 0.96)
    obox(b, (gx_, CTOP + 3.8, gz_ + 9.6), (4.4, 7.6, 0.6), "map_paint", DARK_C)
    for sx in (-1, 1):
        obox(b, (gx_ + sx * 12.1, CTOP + 6.5, gz_), (0.6, 3.2, 1.8), "map_paint", DARK_C)
    rim = offset_poly([(x * 0.86, z if z >= FZ else z * 0.86) for x, z in topp], -2.0)
    for (ax, az), (cx_, cz_) in zip(rim, rim[1:] + rim[:1]):
        L_ = math.hypot(cx_ - ax, cz_ - az)
        if L_ > 0.5:
            obox(b, ((ax + cx_) / 2, CTOP + 1.0, (az + cz_) / 2), (1.6, 2.0, L_ + 0.8), "dwarf_stone", STONE * 0.9,
                 yaw=math.atan2(cx_ - ax, cz_ - az))
    # the climbing path with steps, up the south-west slope to the ledge
    path = resample([(-66, 72), (-40, 62), (-58, 46), (-30, 42), (-12, FZ + 22)], 5)
    strip(b, path, 7, hill, "dwarf_stone", STONE * 0.85, lift=2.2)
    for (ax, az), (cx_, cz_) in zip(path[:-1], path[1:]):
        if hill(ax, az) - hill(cx_, cz_) < -2.5:
            obox(b, (cx_, hill(cx_, cz_) + 2.2, cz_), (8, 1.6, 1.6), "dwarf_stone", STONE * 0.95,
                 yaw=math.atan2(cx_ - ax, cz_ - az))
    for k in range(40):
        a, r = rng.uniform(0, TAU), rng.uniform(58, 94)
        x, z = r * math.cos(a), r * math.sin(a)
        if seg_dist(x, z, path) < 10:
            continue
        b.boulder((x, hill(x, z) - 2, z), rng.uniform(4, 11), "erebor_rock", ROCK * rng.uniform(0.75, 0.95))
    return b, [212, 212], max(v.y for v in b.verts)


# ============================================================ generic kits
def delving_dwarf(M):
    b = A.Builder(301)
    rock_shell(b, 0, -8, 260, 200, 130, 80, 121.0, "mountain_rock", nx=22)
    obox(b, (0, 22, -6), (52, 48, 7), "dwarf_stone", 0.9)
    obox(b, (0, 17, -2.2), (20, 32, 0.8), "mountain_rock", 0.1)
    for x in (-18, 18):
        obox(b, (x, 22, -1.5), (7, 44, 5), "dwarf_stone", 1.0)
    obox(b, (0, 45, -1.5), (48, 6, 6), "dwarf_stone", 0.95)
    for k in range(6):
        obox(b, (0, 1.3 * k - 2, 4 + 5 * (6 - k)), (26 - k * 1.5, 2.6, 5), "dwarf_stone", 0.85)
    return b, [300, 260], 150


def fortress_dark(M):
    b = A.Builder(302)
    rng = random.Random(302)
    polar_field(b, 0, 0, [0, 100, 150, 200, 240], 32,
                lambda r, a: 20 * (1 - smooth(90, 240, r)) + 2.5 * nz(r * math.cos(a), r * math.sin(a), 0.05, 131.0),
                lambda c, n: "ash_rock", centre_h=20, shade_fn=lambda c, n: 0.5 + 0.5 * n.y)
    poly = ngon(0, 0, 95, 8, 0.2, jitter=0.1, rng=rng)
    curtain(b, poly, 8, 6, 34, "shadow_basalt", merlon=(3.5, 4.5))
    for (x, z) in poly[::2]:
        tower(b, x, z, 11, 6, 56, "shadow_basalt", n=6, taper=0.8, roof="shadow_iron", roof_h=20, spikes=4,
              spike_mat="shadow_iron")
    tower(b, 0, 0, 26, 12, 84, "shadow_basalt", n=8, taper=0.82, crown=(2.5, 6), merlon=(4.5, 5))
    for q in range(8):
        a = TAU * q / 8
        spike(b, 27 * math.cos(a), 89, 27 * math.sin(a), 3, 20, "shadow_iron", lean=(5 * math.cos(a), 5 * math.sin(a)))
    obox(b, (0, 20, 97), (22, 30, 12), "shadow_basalt", 0.8)
    return b, [480, 480], 109


def tower_dark(M):
    b = A.Builder(303)
    polar_field(b, 0, 0, [0, 30, 60, 90, 110], 24,
                lambda r, a: 12 * (1 - smooth(25, 110, r)) + 2 * nz(r * math.cos(a), r * math.sin(a), 0.06, 141.0),
                lambda c, n: "ash_rock", centre_h=12)
    tower(b, 0, 0, 17, 6, 92, "shadow_basalt", n=8, taper=0.72, crown=(2.5, 7), merlon=(3, 4))
    tower(b, 0, 0, 7.5, 92, 114, "shadow_basalt", n=8, taper=0.8, roof="shadow_iron", roof_h=34, spikes=8,
          spike_mat="shadow_iron")
    obox(b, (0, 76, 13.2), (3.5, 9, 1.2), "eye_glow", 0.85)
    obox(b, (0, 9, 16.4), (7, 13, 1.2), "shadow_iron", 0.55)
    return b, [220, 220], 148


def camp_orc(M):
    b = A.Builder(304)
    rng = random.Random(304)
    ground_patch(b, 0, 0, 100, 100, "hide", 304, y=0.4, shade=0.45)
    for k in range(64):
        a = TAU * k / 64
        x, z = 86 * math.cos(a), 86 * math.sin(a)
        if abs(a - math.pi / 2) < 0.12:
            continue
        spike(b, x, -1, z, 1.5, rng.uniform(8, 12), "wood_dark", n=4, a0=a)
    for k in range(16):
        a, r = rng.uniform(0, TAU), rng.uniform(20, 70)
        x, z = r * math.cos(a), r * math.sin(a)
        pyramid(b, ngon(x, z, rng.uniform(6, 9), 6, rng.random()), 0, (x, rng.uniform(7, 10), z), "hide",
                rng.uniform(0.7, 0.9))
    for k in range(5):
        a = TAU * k / 5 + 0.4
        x, z = 42 * math.cos(a), 42 * math.sin(a)
        pyramid(b, ngon(x, z, 3, 5), 0, (x, 5.5, z), "fire_glow", 1.0)
        b.rubble(x, z, 5, 4, 0, "wood_dark", (0.7, 1.6), 0.5)
    obox(b, (0, 9, -30), (11, 18, 11), "wood_dark", 0.8)
    pyramid(b, ngon(0, -30, 9, 4, math.pi / 4), 18, (0, 25, -30), "hide", 0.8)
    return b, [200, 200], 25


def ruin_tower(M):
    b = A.Builder(305)
    rng = random.Random(305)
    A.ring_wall(b, ngon(0, 0, 12, 16), 3.2, FOUND * 0.3,
                lambda s, x, z: max(3.0, 34 * abs(math.sin(s * 3.3 + 0.4)) + rng.uniform(-3, 3)), "ruin_stone", seg=4)
    b.rubble(15, 7, 18, 12, 0, "ruin_stone", (1.8, 5), 0.8)
    ground_patch(b, 0, 0, 40, 36, "grass_heath", 305, y=0.4, shade=0.75)
    return b, [80, 72], 36


def ruin_town_kit(M):
    b, rng = ruin_town(306, "ruin_stone", 0, 0, 16, 140, 18)
    for k in range(4):
        x, z = rng.uniform(-110, 110), rng.uniform(-90, 90)
        tube(b, (x, 0, z), (x, rng.choice([10, 14, 20]), z), 2.8, 2.5, 6, "ruin_stone", 0.9)
    ground_patch(b, 0, 0, 180, 150, "grass_heath", 306, y=0.4, shade=0.75)
    return b, [360, 300], 20


def fortress_numenorean(M):
    b = A.Builder(307)
    poly = [(-70, -70), (70, -70), (70, 70), (-70, 70)]
    curtain(b, poly, 7, FOUND, 22, "ruin_stone", merlon=(3, 3))
    for (x, z) in poly:
        tower(b, x, z, 12, FOUND, 34, "ruin_stone", n=12, taper=0.95, crown=(1.2, 3), merlon=(2.5, 3))
    obox(b, (0, 15, 70), (26, 30, 16), "ruin_stone", 0.9)
    obox(b, (0, 9, 78.2), (9, 14, 0.6), "roof_dark", 0.4)
    obox(b, (0, (FOUND + 58) / 2, 0), (40, 58 - FOUND, 40), "ruin_stone", 0.95)
    for q in range(8):
        for s in (-1, 1):
            obox(b, (-17.5 + q * 5, 60, s * 18.5), (3, 4, 2.5), "ruin_stone", 1.0)
            obox(b, (s * 18.5, 60, -17.5 + q * 5), (2.5, 4, 3), "ruin_stone", 1.0)
    ground_patch(b, 0, 0, 90, 90, "grass_heath", 307, y=0.3, shade=0.8)
    return b, [180, 180], 62


# ============================================================ catalog
CAT = [
    # id, fn, culture, kind, hero_for, extra, notes
    ("orthanc-isengard", orthanc_isengard, "isengard", "fortress", "place/isengard", None,
     "v2. TT III-8 'The Road to Isengard', III-10 'The Voice of Saruman': a ring-wall like towering cliffs about a "
     "mile across, one entrance, a long tunnel through the southern wall with iron doors at either end; chambers "
     "cut into its inner face, countless windows and dark doors; the plain paved with dark hard flags, roads to the "
     "centre between lines of pillars of marble and iron joined by chains; shafts under low mounds and domes of "
     "stone, open pits, iron wheels; at the centre Orthanc, black and gleaming, four many-sided piers welded into "
     "one, opening near the summit into horns with knife-edged pinnacles, a polished floor between them, a stair of "
     "27 steps to the door, a railed balcony above it. Tower drawn ~2x the text's 500 ft and broad, the ring-wall about 90 m, so the tower stands well above its ring and reads on the map."),
    ("barad-dur", barad_dur, "dark", "fortress", "place/barad-dur", None,
     "v2. RotK VI-2 'The Land of Shadow', VI-3 'Mount Doom': the Dark Tower on a spur of the Ash Mountains, a "
     "mountain-throne above pits; tower upon tower and battlement upon battlement: two curtains with spiked towers "
     "about a great court, a gate-house with gates of steel over a causeway across the pits, five stepped buttressed "
     "tiers with lit slit windows, rings of lesser towers rising from the tiers with bridges to the keep, and the "
     "topmost tower with galleries and flying ribs under the iron crown of cruel pinnacles, the glowing window high "
     "below it. Original design."),
    ("barad-dur-ruins", barad_dur_ruins, "dark", "ruin", "place/barad-dur-ruins", None,
     "The Hobbit's time (TA 2941): the ruin of the Dark Tower between its overthrow (SA 3441) and Sauron's rebuilding "
     "(TA 2951, LotR Appendix B); 'the Dark Tower was levelled, but its foundations remained' (Silm, Of the Rings of "
     "Power). The tower's own spur and pits (half filled with fallen stone), the broken stump of the great base, the "
     "curtains thrown down to jagged gapped stretches, tower stumps, the causeway broken mid-span, rubble everywhere. "
     "No keep, no crown, no Eye. Original design."),
    ("minas-morgul", minas_morgul, "dark", "city", "place/minas-morgul", None,
     "v2. TT IV-8 'The Stairs of Cirith Ungol': the walled city high on a rocky seat at the head of the Morgul Vale "
     "(the seat and the vale are the atlas's landform), its pale stone glimmering; slender wall towers under steep "
     "roofs, the gate a pale-lit maw hung with teeth; two terraces rising to the citadel, ring streets of tall "
     "steep-roofed stone houses and tower-houses; the eight-sided buttressed tower, its windows black holes looking "
     "inward into emptiness, its topmost course a crown with moon-horns that turned slowly; the long white bridge "
     "down from the gate over the stream to the vale floor, carved figures on its parapets. Original design."),
    ("minas-ithil", minas_ithil, "gondor", "city", None, None,
     "LotR Appendix A I(iv); TT IV-8: Minas Ithil, the Tower of the Rising Moon, before the Nazgûl took it (TA 2002) "
     "and it became Minas Morgul: the walled city on its rocky seat at the head of the vale, wall towers under slate, "
     "two terraces to the citadel, ring streets of tall houses, the eight-sided buttressed tower with its crown, its "
     "windows lit silver; the long white bridge over the stream. Minas Morgul's layout in white stone. Shown by the "
     "political map of the Third Age (client/src/atlas/period.js). Original design."),
    ("durthang", durthang, "dark", "fortress", "place/durthang", None,
     "RotK VI-2 'The Land of Shadow': the old castle of Durthang high in the hills above Udun, held by orcs: a dark "
     "crag thrust out from the mountainside, an old curtain wall with round towers and a tall square keep on its top, "
     "the gatehouse looking down into Udun, watch-fires on the battlements, the road winding down the crag's face. "
     "Original design."),
    ("cirith-ungol", cirith_ungol, "dark", "tower", "place/cirith-ungol", None,
     "v2. RotK VI-1 'The Tower of Cirith Ungol': built by Gondor against the cliff below the cleft; three pointed "
     "bastions jutting east one above the other, diminishing as they rise, red-lit slits in their north-east and "
     "south-east faces; the turret on top with its horn of stone; the battlemented court on its rock spur, the gate "
     "on the south-east with the Two Watchers (three bodies, three heads each). Original design."),
    ("morannon", morannon, "dark", "fortress", "place/morannon", None,
     "TT IV-3 'The Black Gate is Closed', TT IV-2, RotK V-10: the rampart across the mouth of Cirith Gorgor from "
     "cliff to cliff (the cliffs are the atlas's landform), its single gate of iron; two sheer black-boned hills "
     "thrust forward from the mouth, bored with caves, the Towers of the Teeth upon them; slag-heaps and ash pools "
     "of the Desolation before it. +Z faces out of the pass. Original design."),
    ("dol-guldur", dol_guldur, "dark", "fortress", "place/dol-guldur", None,
     "The Hobbit ch. 7, LotR Appendix A/B, UT: a dark fortress on the summit of Amon Lanc, the Naked Hill of "
     "southern Mirkwood (the hill is the atlas's landform); bare rock and scree about its walls. Original design."),
    ("carn-dum", carn_dum, "dark", "fortress", "place/carn-dum", None,
     "LotR Appendix A I(iv): the chief fortress of Angmar at the north end of the Misty Mountains; shown partly ruined."),
    ("orodruin", orodruin, "dark", "volcano", "place/mount-doom", None,
     "RotK VI-3 'Mount Doom': a huge base ~3000 ft above the plain and a central cone half as high again (~1370 m), "
     "broken at the top, ash slopes, fire in the crater and fissures; Sammath Naur entrance on the east side."),
    ("erebor-gate", erebor_gate, "dwarf", "delving", "place/erebor", None,
     "The Hobbit ch. 11 'On the Doorstep': the Front Gate at the head of the valley, the River Running pouring out "
     "of it, and the ruins of Dale in the valley below."),
    ("moria-gate", moria_gate, "dwarf", "delving", "place/moria", None,
     "FR II-4 'A Journey in the Dark': the Walls of Moria, a sheer ribbed cliff climbing on into the mountain; the "
     "Doors a smooth face with the ithildin drawn faint and simple (arch, pillars, two trees, crown of stars, the "
     "star); two holly trees, a shelf and broken steps, the dark lake of the dammed Sirannon and the Watcher's arms. "
     "Original design."),
    ("iron-hills-hall", iron_hills_hall, "dwarf", "delving", "place/iron-hills", None,
     "The Hobbit ch. 17, LotR Appendix A III: Dain's halls in the Iron Hills: a carved gate with the forge-light "
     "within in a cliff bay of worn heathy hills, a stair to a walled terrace with two forges and smoking chimneys, "
     "mine-adits over rust-red spoil heaps, a road south. Original design."),
    ("front-gate", front_gate, "dwarf", "delving", "place/front-gate", None,
     "The Hobbit ch. 1 (Thror's map), ch. 11 'On the Doorstep', ch. 13 'Not at Home': at the head of the valley "
     "between the Mountain's southern arms, a great dark opening in the cliff-wall with the River Running issuing "
     "from it. A cliff section (no mountain cone) to set into the terrain's south face, its back buried in the slope: "
     "ragged grey-brown rock, a dressed bay with a tall plain doorway between square pilasters under a heavy lintel "
     "and a carved stepped mountain, a terrace and ledge split by the river's channel, a slab bridge and a stair; "
     "the river runs south in a rocky channel in pools and cascades with a paved path beside it. Rock and scree "
     "from CC0 Poly Haven rock_face_03 / rocks_ground_06 (re-toned). Original design."),
    ("dale-town", dale_town, "northmen", "town", "place/dale", None,
     "The Hobbit ch. 1 (the merry town of Dale, its toy-market), ch. 11 'On the Doorstep', ch. 17, ch. 19; LotR "
     "Appendix A III, Appendix B (rebuilt by Bard from TA 2944): Dale in the valley between the Mountain's southern "
     "arms, inside the eastward loop of the River Running. A stone ring-wall with round towers under steep blue-grey "
     "roofs, a north gate on the road to the Mountain and an east gate to a three-arched stone bridge; stone houses "
     "with steep gabled roofs (slate and red tile) along paved streets; the market square with a fountain and "
     "bright stalls; the great house with a gilded ridge and its tall square tower; fields and orchards in the loop. "
     "Grass from CC0 ambientCG Grass004 (re-toned). Original design."),
    ("dale-ruins", dale_ruins, "northmen", "ruin", "place/dale-ruins", None,
     "The Hobbit ch. 11 'On the Doorstep' (TA 2941): the ruins of Dale as the Dwarves saw them, grey and broken in "
     "the Desolation of the Dragon. The same layout as dale-town: the ring-wall breached and broken, towers reduced "
     "to jagged shells, houses roofless or fallen to rubble with a few gable ends standing, charred beams, the great "
     "house gutted and its tower broken, the bridge's middle arch fallen into the river, the ground scorched. Burnt "
     "ground from CC0 Poly Haven burned_ground_01 (re-toned). Original design."),
    ("ravenhill", ravenhill, "dwarf", "landmark", "place/ravenhill", None,
     "The Hobbit ch. 11 'On the Doorstep', ch. 15 'The Gathering of the Clouds', ch. 17: the high rocky hill at the "
     "end of the Mountain's southern spur, with the Dwarves' old look-out post on its top: a summit crag with "
     "chambers cut into its sheer south face (doorways under lintels, windows), a ledge with a parapet before them, "
     "steps cut up the crag to the top, a small square guard-house with a parapet and a low wall round the "
     "look-out; a stepped path climbing the heathy slope; the spur running back north toward the Mountain. Rock "
     "and heath from CC0 Poly Haven rock_face_03 / grass_ground (re-toned). Original design."),
    ("argonath", argonath, "numenorean", "landmark", "place/argonath", None,
     "FR II-9 'The Great River': two colossal stone kings on pinnacles either side of the Anduin, helmed, left hand "
     "raised palm outward, an axe in the right. Stylised original figures facing upstream (+Z), ~90 m tall."),
    ("weathertop", weathertop, "numenorean", "ruin", "place/weathertop", None,
     "FR I-11 'A Knife in the Dark': the ring of ancient stonework on Weathertop's flattened top, crumbling, a cairn "
     "of broken stones in the middle (the hill itself is the atlas's landform). Original design."),
    ("osgiliath", osgiliath, "numenorean", "ruin", "place/osgiliath-ruins", ["place/osgiliath"],
     "RotK V-4 'The Siege of Gondor' and Appendix A: the ruined city on both banks of the Anduin, its great bridge "
     "broken, domes and towers fallen."),
    ("annuminas", annuminas, "numenorean", "ruin", "place/annuminas", None,
     "v2. LotR Appendix A I, UT 'The Palantíri': Annúminas at the foot of Lake Evendim, long deserted: broken quays "
     "and two moles on the lake, a beacon-tower's stump; a broken ring of walls with many towers, tall and fallen, the "
     "great south gate; on a raised court the roofless King's House with its colonnade and the Tower of the chief "
     "palantír of the North, the tallest thing left standing; streets of roofless houses. The lake is the map's own. "
     "Original design."),
    ("fornost", fornost, "numenorean", "ruin", "place/fornost", None,
     "LotR Appendix A I, Prologue: Fornost Erain on the North Downs, ruined: broken ring-wall, keep and tower."),
    ("tharbad", tharbad, "numenorean", "ruin", "place/tharbad", None,
     "UT 'The History of Galadriel and Celeborn', LotR Appendix A/B: Tharbad at the crossing of the Greyflood, ruined "
     "v2: the long bridge of many arches with cutwater piers, three spans washed away; breached causeways over the "
     "fens; roofless bridge-towers; broken walls, quays and houses of the towns on both banks, scrub grown up in them; "
     "the ford downstream (FR II-3). Original design."),
    ("umbar", umbar, "corsair", "city", "place/umbar", None,
     "LotR Appendix A I(iv), RotK V-9: the fortified haven of the Corsairs with black-sailed ships."),
    ("delving-dwarf", delving_dwarf, "dwarf", "delving", None, None,
     "Generic Dwarf mountain gate with stair (kit)."),
    ("fortress-dark", fortress_dark, "dark", "fortress", None, None, "Generic orc fortress (kit)."),
    ("tower-dark", tower_dark, "dark", "tower", None, None, "Generic dark tower (kit)."),
    ("camp-orc", camp_orc, "dark", "fortress", None, None, "Generic orc camp: palisade, tents, fires (kit)."),
    ("ruin-tower", ruin_tower, "numenorean", "ruin", None, None, "Generic ruined round tower (kit)."),
    ("ruin-town", ruin_town_kit, "numenorean", "ruin", None, None, "Generic ruined town (kit)."),
    ("fortress-numenorean", fortress_numenorean, "numenorean", "fortress", None, None,
     "Generic Númenórean keep with round corner towers (kit)."),
]


# ============================================================ preview
def _render_thumb(path, out_png, res=(560, 400)):
    A._clear()
    for blk in (bpy.data.meshes, bpy.data.lights, bpy.data.cameras):
        for x in list(blk):
            if x.users == 0:
                blk.remove(x)
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    objs = [o for o in set(bpy.data.objects) - before if o.type == "MESH"]
    for o in objs:
        A._rewire_vertex_colours(o)
    lo = Vector((1e18, 1e18, 1e18))
    hi = -lo
    for o in objs:
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            lo = Vector(map(min, lo, w))
            hi = Vector(map(max, hi, w))
    ctr = (lo + hi) / 2
    size = (hi - lo)
    rad = max(size.x, size.y, size.z * 1.5) * 0.62
    scene = bpy.context.scene
    bpy.ops.mesh.primitive_plane_add(size=rad * 8, location=(ctr.x, ctr.y, -0.5))
    g = bpy.context.active_object
    gm = bpy.data.materials.new("ground")
    try:
        gm.use_nodes = True
    except Exception:
        pass
    gb = next(n for n in gm.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    gb.inputs["Base Color"].default_value = (0.20, 0.22, 0.13, 1)
    gb.inputs["Roughness"].default_value = 1.0
    g.data.materials.append(gm)
    sd = bpy.data.lights.new("sun", type="SUN")
    sd.energy = 4.0
    sd.angle = math.radians(4)
    sun = bpy.data.objects.new("sun", sd)
    sun.rotation_euler = (math.radians(50), math.radians(12), math.radians(-30))
    scene.collection.objects.link(sun)
    world = scene.world or bpy.data.worlds.new("sky")
    scene.world = world
    try:
        world.use_nodes = True
    except Exception:
        pass
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (0.5, 0.62, 0.78, 1)
    bg.inputs["Strength"].default_value = 0.9
    cd = bpy.data.cameras.new("cam")
    cd.lens = 50
    cd.clip_start = rad * 0.01
    cd.clip_end = rad * 40
    cam = bpy.data.objects.new("cam", cd)
    el, az = math.radians(34), math.radians(-32)
    dist = rad * 2.55
    look = Vector((ctr.x, ctr.y, lo.z + size.z * 0.35))
    cam.location = look + Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el))) * dist
    cam.rotation_euler = (look - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(cam)
    scene.camera = cam
    try:
        scene.render.engine = "BLENDER_EEVEE"
    except Exception:
        scene.render.engine = "CYCLES"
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
    bpy.ops.render.render(write_still=True)


def _sheet(pngs, out_png, cols=4):
    imgs = []
    for p in pngs:
        im = bpy.data.images.load(p)
        w, h = im.size
        px = np.array(im.pixels[:], np.float32).reshape(h, w, 4)
        imgs.append(px)
        bpy.data.images.remove(im)
    h, w = imgs[0].shape[:2]
    rows = (len(imgs) + cols - 1) // cols
    sheet = np.ones((rows * h, cols * w, 4), np.float32)
    for k, px in enumerate(imgs):
        r, c = k // cols, k % cols
        sheet[(rows - 1 - r) * h:(rows - r) * h, c * w:(c + 1) * w] = px
    img = bpy.data.images.new("sheet", cols * w, rows * h, alpha=False)
    img.pixels.foreach_set(sheet.ravel())
    img.update()
    img.filepath_raw = out_png
    img.file_format = "PNG"
    img.save()


def preview(out_dir, pdir, ids):
    os.makedirs(pdir, exist_ok=True)
    thumbs = []
    for mid in ids:
        p = os.path.join(pdir, f"thumb-{mid}.png")
        _render_thumb(os.path.join(out_dir, mid + ".glb"), p)
        thumbs.append(p)
    for k in range(0, len(thumbs), 8):
        _sheet(thumbs[k:k + 8], os.path.join(pdir, f"shadow-sheet-{k // 8 + 1}.png"))


# ============================================================ main
def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--preview", default=None, help="directory for thumbnails / contact sheets")
    ap.add_argument("--only", default=None, help="comma-separated ids")
    ap.add_argument("--tex", type=int, default=512)
    ap.add_argument("--image-format", default="WEBP", choices=["AUTO", "JPEG", "WEBP"])
    a = ap.parse_args(argv)
    out = os.path.abspath(a.out)
    os.makedirs(out, exist_ok=True)
    A._clear()
    random.seed(1)
    np.random.seed(1)
    M = build_materials(min(a.tex, 1024))
    only = set(a.only.split(",")) if a.only else None
    cat_path = os.path.join(out, "catalog.json")
    old = {}
    if only and os.path.exists(cat_path):
        old = {e["id"]: e for e in json.load(open(cat_path, encoding="utf-8"))}
    entries, report, built = [], [], []
    for mid, fn, culture, kind, hero, also, note in CAT:
        if only and mid not in only:
            if mid in old:
                entries.append(old[mid])
            continue
        b, size, h = fn(M)
        obj = b.finish(mid, M)
        mats = sorted({M[m].bmat.name for m in set(b.fmat)})
        assert len(mats) <= 4, (mid, mats)
        path = os.path.join(out, mid + ".glb")
        A.export_glb(obj, path, a.image_format)
        tris = sum(len(p.vertices) - 2 for p in obj.data.polygons)
        info = A.check_glb(path)
        e = {"id": mid, "file": mid + ".glb", "culture": culture, "kind": kind, "hero_for": hero,
             "size_m": [round(size[0]), round(size[1])], "height_m": round(h), "tris": tris, "notes": note}
        if also:
            e["also_for"] = also
        entries.append(e)
        report.append((mid, tris, info))
        built.append(mid)
        bpy.data.objects.remove(obj, do_unlink=True)
    order = [c[0] for c in CAT]
    entries.sort(key=lambda e: order.index(e["id"]))
    with open(cat_path, "w", encoding="utf-8") as f:
        json.dump(entries, f, indent=1, ensure_ascii=False)
    for mid, tris, info in report:
        print(f"[shadow] {mid:22s} {tris:6d} tris  mats={info['materials']} images={info['images']} "
              f"{info['bytes'] / 1e6:.2f} MB")
    if a.preview:
        preview(out, os.path.abspath(a.preview), built)
        print(f"[shadow] previews -> {a.preview}")


if __name__ == "__main__":
    main()
