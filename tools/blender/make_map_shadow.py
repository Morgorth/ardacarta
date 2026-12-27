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


def iron_hills_hall(M):
    """The Hobbit ch. 17, LotR Appendix A III: Dáin's halls in the Iron Hills, where the Dwarves mined and smithed
    iron. A gate cut into a bay of the hills' southern face (original design): pilasters and a heavy lintel, the forge-
    light within; a stair down to a walled terrace with two forges and their smoking chimneys; mine-adits in the hill-
    sides above rust-red spoil heaps; a road going south. Worn grey hills behind, heath on their gentler slopes."""
    b = TintBuilder(211)
    rng = random.Random(211)
    ROCK = RGB(0.36, 0.37, 0.39)                                            # (grey, as the hills the map draws behind it)
    HEATH = RGB(0.3, 0.4, 0.15)                                            # (the map's own green about it)
    STONE = RGB(0.6, 0.58, 0.55)
    FZ = -30.0                                                               # the cliff's foot behind the terrace

    def bay(x):                                                              # the face swinging forward either side
        return FZ + 0.0016 * x * x + 6 * nz(x, 0, 0.03, 21.5)

    def hills(x, z):
        dz = bay(x) - z
        wx = x + 26 * nz(x, z, 0.011, 20.0)                                 # spurs and gullies wandering down the slope
        crest = 122 + 46 * nz(x, z, 0.0062, 21.0) + 40 * (0.5 - abs(nz(wx, z * 0.4, 0.013, 22.0))) + 14 * nz(x, z, 0.03, 22.8)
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
        if up > 0.7 + 0.22 * nz(c.x, c.z, 0.02, 24.5) and c.y > 2:
            return HEATH * (0.85 * var)
        return ROCK * ((0.6 + 0.4 * up ** 1.3) * var)
    xs = lin(-350, 350, 120)
    zs = sorted(set([round(z, 3) for z in lin(-300, -60, 34) + lin(-60, -20, 10) + lin(-20, 160, 12)]))
    field(b, xs, zs, hills, lambda c, n: "erebor_rock", shade_fn=shade)

    # The gate: the carved front of dwarf_halls.py in grey stone banded with iron, the forge-light within.
    import dwarf_halls
    T0 = 8.0
    dwarf_halls.iron_front(b, FZ, T0, RGB)
    obox(b, (0, T0 + 9, FZ + 5.4), (15, 18, 0.4), "fire_glow", 0.5)                         # the forges' light within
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
    dwarf_halls.iron_yard(b, FZ, 1.2, RGB)
    for sx in (-1, 1):
        for k in range(9):                                                                    # ingots and ore stacked by the forges
            obox(b, (sx * (58 + (k % 5) * 6), 1.9 + 1.4 * (k // 5), FZ + 82), (4.6, 1.4, 3), "map_paint", RGB(0.2, 0.18, 0.17) * (1 + 0.15 * (k % 2)))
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
    BX, BY, T0 = 103.0, 136.0, 6.0               # the bay round the gate; terrace level
    DW, DH = 19.0, 76.0                          # door half width, height
    ROCK = RGB(0.9, 0.84, 0.76)
    STONE = RGB(0.98, 0.95, 0.9)
    GULLY = (-182.0, -120.0, 116.0, 162.0, 214.0)  # clefts down the face
    BUTT = ((-212.0, 16.0), (-146.0, 20.0), (142.0, 18.0), (192.0, 15.0))   # buttresses (centre, half width)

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
    b.face([(-BX, T0 - 2, zp), (BX, T0 - 2, zp), (BX, BY, zp), (-BX, BY, zp)], "dwarf_stone", STONE * 0.5, d=(0, 0, 1))
    # the front the Dwarves cut (dwarf_halls.py): three stages between piers, the gate within nested jambs; a tunnel running back into the dark
    import dwarf_halls
    TD = 0.0
    dwarf_halls.erebor_front(b, zp + 1.0, T0, RGB, 0.96)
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


def ravenhill(M):
    """The Hobbit ch. 11 'On the Doorstep', ch. 15 'The Gathering of the Clouds': the high rocky hill at
    the end of the southern spur, with the Dwarves' old look-out post on its top: chambers cut in the
    rock, steps, and a small guard-house. The spur runs back north (-Z) toward the Mountain."""
    b = TintBuilder(241)
    rng = random.Random(241)
    E = 200.0
    LEDGE, CTOP, FZ = 58.0, 94.0, 14.0          # (low: the map's own peak gives the height)         # ledge before the chambers; crag top; the crag's south face
    ROCK = RGB(0.56, 0.54, 0.5)
    STONE = RGB(0.74, 0.7, 0.62)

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
# ============================================================ catalog
CAT = [
    # id, fn, culture, kind, hero_for, extra, notes
    ("orodruin", orodruin, "dark", "volcano", "place/mount-doom", None,
     "RotK VI-3 'Mount Doom': a huge base ~3000 ft above the plain and a central cone half as high again (~1370 m), "
     "broken at the top, ash slopes, fire in the crater and fissures; Sammath Naur entrance on the east side."),
    ("erebor-gate", erebor_gate, "dwarf", "delving", "place/erebor", None,
     "The Hobbit ch. 11 'On the Doorstep': the Front Gate at the head of the valley, the River Running pouring out "
     "of it, and the ruins of Dale in the valley below."),
    ("iron-hills-hall", iron_hills_hall, "dwarf", "delving", "place/iron-hills", None,
     "The Hobbit ch. 17, LotR Appendix A III: Dain's halls in the Iron Hills: a carved gate with the forge-light "
     "within in a cliff bay of worn heathy hills, a stair to a walled terrace with two forges and smoking chimneys, "
     "mine-adits over rust-red spoil heaps, a road south. Original design."),
    ("front-gate", front_gate, "dwarf", "delving", "place/front-gate", None,
     "The Hobbit ch. 1 (Thror's map), ch. 11 'On the Doorstep', ch. 13 'Not at Home': at the head of the valley "
     "between the Mountain's southern arms, a great dark opening in the cliff-wall with the River Running issuing "
     "from it. A cliff section (no mountain cone) to set into the terrain's south face, its back buried in the slope: "
     "ragged grey-brown rock, a carved front in three stages between banded piers, the gate within nested jambs, dark "
     "windows and galleries, an anvil under seven stars, the stone smirched by the Dragon about the mouth, a terrace and ledge split by the river's channel, a slab bridge and a stair; "
     "the river runs south in a rocky channel in pools and cascades with a paved path beside it. Rock and scree "
     "from CC0 Poly Haven rock_face_03 / rocks_ground_06 (re-toned). Original design."),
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
