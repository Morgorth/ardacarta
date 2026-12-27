"""Tirion upon Túna, the city of the Noldor in the Years of the Trees: the atlas's showpiece, built apart from the other
cities so that it can be carried further than the common kit (city_kit.py) goes.

From the text only (nothing is copied from maps, films, games or paintings; every shape and measure is ours):
- Silm ch. 5: in the Calacirya 'the Eldar raised a high green hill: Túna it was called. From the west the light of the
  Trees fell upon it, and its shadow lay ever eastward; and to the east it looked towards the Bay of Elvenhome';
  'upon the crown of Túna the city of the Elves was built, the white walls and terraces of Tirion; and the highest of
  the towers of that city was the Tower of Ingwë, Mindon Eldaliéva, whose silver lamp shone far out into the mists of
  the sea'; Galathilion the White Tree 'planted in the courts beneath the Mindon'; the Noldor 'delighted in the
  building of high towers'.
- Silm ch. 7, 9: the house of Finwë and 'the great place beneath the Mindon'; 'the high court of the King upon the
  summit of Túna'; 'the hill and all the stairs and streets that climbed upon it were lit with the light of many
  torches'; the gates of Tirion.
- Silm ch. 24: 'he climbed the green hill of Túna'; 'the dust upon his raiment and his shoes was a dust of diamonds,
  and he shone and glistened as he climbed the long white stairs'. The stairs of crystal are the Lost Tales' (Kôr).
- FR II-1 (Bilbo's song): 'a-glimmer in a valley sheer the lamplit towers of Tirion are mirrored on the Shadowmere'.

What is ours: five terraces stepping 14 m each, their walls arcaded and crowned with balustrades (no battlements: the
city was never besieged); the crown set west of the hill's midst, so the terraces are broad gardens toward the sea and
a cliff of white walls toward the Trees; the stair of crystal on the seaward spur; the Shadowmere at the hill's foot
in its eastward shadow; silver-blue roofs, domes of pearl, a little gold.

How it differs from the kit's pieces (docs/MINIATURES.md, Tirion):
- its own stone, `tirion_marble` (white, fine-jointed, polished), not the common white stone the map tones to tan;
- round things are round: towers, domes, spires and the hill carry smooth normals (TB.face(..., nrm=)), flat things
  stay faceted;
- two bakes of contact shading, a broad one (the city's own bulk shades its lower streets) and a close one.

Conventions of make_map_free.py: real metres, +Y up, the front (the sea, the stair) toward +Z, at most 4 materials.
"""
import math

import bpy
import numpy as np
from mathutils import Vector

import ao_bake
import make_architecture as arch
import make_map_free as F
from make_map_free import B, Frame, LIFT, PAINT, fbm, mul, obox, smooth

MARBLE, CRYSTAL = 12, 13                                       # (materials of this piece alone: see materials())
# What gives light is crystal too, in a colour near white (red 0.9 or more): the map's own "glow" material sleeps with
# its Tree and stands dark grey then, where a lamp of the Noldor never goes dark (settlements.js, "vc-crystal").
GLOW = CRYSTAL
# Túna's own slopes, in a paint of their own (the same images as the map's paint): each atlas draws its ground in its
# own green, and the client tints this one material to it (settlements.js: "meadow"), so the hill's foot shows no seam.
SLOPES = 14
GLASS, LIT = ao_bake.GLASS, ao_bake.PANE                        # dark panes and lit ones (settlements.js lights both at dusk)

# ---------------------------------------------------------------- colours (linear; the map's light is strong)
W0 = (0.83, 0.83, 0.82)                                         # marble in the sun
W1 = (0.76, 0.765, 0.77)                                        # a shade cooler: walls that stand behind others
PAVE = (0.62, 0.61, 0.59)                                       # streets and courts: a warm grey, so the white houses stand on them
PAVE2 = (0.71, 0.70, 0.675)
ROOFS = [(0.27, 0.43, 0.64), (0.35, 0.50, 0.68), (0.22, 0.37, 0.58), (0.44, 0.57, 0.72)]      # azure slate, pale
PEARL = [(0.78, 0.81, 0.84), (0.84, 0.84, 0.82), (0.72, 0.77, 0.82)]                          # domes
SILVER = (0.66, 0.70, 0.74)
GILT = (0.82, 0.56, 0.14)
CRY_T, CRY_R, CRY_S = (0.84, 0.93, 0.97), (0.56, 0.77, 0.90), (0.42, 0.66, 0.84)              # crystal: treads, risers, sides
LAMP_S, LAMP_G = (0.93, 0.97, 1.0), (1.0, 0.78, 0.32)
MEADOW = (0.17, 0.235, 0.04)                                    # Valinor's meadow as the map draws it about Túna, in paint
GARDEN = (0.2, 0.33, 0.065)                                     # a watered lawn
LEAF = [(0.15, 0.26, 0.07), (0.12, 0.22, 0.06), (0.18, 0.29, 0.08), (0.11, 0.2, 0.08)]       # (as make_map_free.leaf() leaves them)
CYPRESS = (0.075, 0.15, 0.06)
BLOSSOM = [(0.97, 0.96, 0.93), (0.96, 0.70, 0.78), (0.98, 0.86, 0.88), (0.97, 0.93, 0.80)]
WATER = (0.16, 0.34, 0.50)

# ---------------------------------------------------------------- the plan
E = 470.0                                                       # the piece's bounds (the map fades a piece's low edge and its water by them)
BROW, FOOT = 96.0, 316.0                                        # the hill's brow under the city wall; its foot
# the terraces' rims from the city wall inward: (radius, the floor within it, its centre's z)
LV = [(186.0, 112.0, 0.0), (152.0, 126.0, -8.0), (118.0, 140.0, -16.0), (84.0, 154.0, -23.0), (52.0, 170.0, -30.0)]
NA = 144                                                        # bearings sampled round each rim
PAR = 1.35                                                      # a parapet's height
SEA, WEST = 0.0, math.pi                                        # the two gates: the stair of crystal; the road to Valmar
AXES = (1.18, 2.24, -2.24, -1.18)                               # the lesser stairs
BAST = [                                                        # belvederes swelling each rim: (bearing, reach m, half-width rad)
    [(0.56, 7, 0.10), (-0.56, 7, 0.10), (1.62, 8, 0.12), (-1.62, 8, 0.12), (2.66, 6, 0.10), (-2.66, 6, 0.10)],
    [(0.62, 6, 0.13), (-0.62, 6, 0.13), (1.75, 6, 0.13), (-1.75, 6, 0.13)],
    [(0.70, 5, 0.15), (-0.70, 5, 0.15), (2.75, 4, 0.16), (-2.75, 4, 0.16)],
    [(1.70, 4, 0.2), (-1.70, 4, 0.2)],
    [],
]


def _wrap(a):
    return math.atan2(math.sin(a), math.cos(a))


def rim_r(i, a):
    """The radius of rim i at the bearing a (from +Z toward +X), about its own centre."""
    R = LV[i][0]
    r = R * (1 + 0.012 * math.sin(3 * a + 0.7 + i) + 0.008 * math.sin(5 * a + 2.1 * i))
    for a0, reach, w in BAST[i]:
        d = _wrap(a - a0) / w
        if abs(d) < 2.5:
            r += reach * math.exp(-d * d)
    return r


def rim_pt(i, a, off=0.0):
    r = rim_r(i, a) + off
    return r * math.sin(a), LV[i][2] + r * math.cos(a)


def rim_frame(i, a, y, off=0.0):
    """A frame on rim i at the bearing a: +w outward along the rim's normal, +u along the rim (toward greater a)."""
    x, z = rim_pt(i, a, off)
    e = 0.004
    (x0, z0), (x1, z1) = rim_pt(i, a - e, off), rim_pt(i, a + e, off)
    tx, tz = x1 - x0, z1 - z0
    return Frame(x, y, z, math.atan2(tz, -tx) + math.pi)        # (normal = tangent turned outward)


def level_of(x, z):
    """Which terrace a point stands on: -1 the hill, 0..3 the terraces, 4 the court; and its floor."""
    lv = -1
    for i, (_R, _y, cz) in enumerate(LV):
        a = math.atan2(x, z - cz)
        if math.hypot(x, z - cz) < rim_r(i, a):
            lv = i
    return lv


def margins(i, x, z):
    """On terrace i: how far a point lies within its rim, and how far outside the next rim's wall."""
    cz = LV[i][2]
    out = rim_r(i, math.atan2(x, z - cz)) - math.hypot(x, z - cz)
    if i + 1 >= len(LV):
        return out, 1e9
    c2 = LV[i + 1][2]
    return out, math.hypot(x, z - c2) - rim_r(i + 1, math.atan2(x, z - c2))


def foot_r(a):
    """The hill's foot: lobed (long ridges, hollows between), and drawn in on the north-east where the Shadowmere lies."""
    r = FOOT * (1 + 0.075 * math.sin(2 * a + 0.6) + 0.05 * math.sin(3 * a + 2.0) + 0.025 * math.sin(5 * a + 1.0))
    d = _wrap(a - MERE_A) / 0.3
    return r - 34 * math.exp(-d * d)


MERE_A, MERE_R = 0.62, 340.0                                    # the Shadowmere: its bearing and its midst's distance
STAIR_HW = 7.0                                                  # the stair of crystal: half its width



def hill(x, z):
    """Túna's green sides below the city wall: a round shoulder under the wall, steepest halfway down, easing into the
    plain (and going on under it: the hill's foot is where the two cross); folds and gullies; the spur that carries the
    stair of crystal; the shoulder that carries the road out of the west gate."""
    a = math.atan2(x, z)
    r = math.hypot(x, z)
    r0 = rim_r(0, a)
    run = foot_r(a) - r0
    u = (r - r0) / run
    uc = min(1.0, max(0.0, u))
    s = 1 - uc * uc * (3 - 2 * uc)
    y = BROW * (0.45 * (1 - uc) + 0.55 * s)
    y += (10.0 * fbm(x, z, 70, 3, 3.0) + 16.0 * fbm(x, z, 150, 2, 8.0)) * math.sin(math.pi * uc) ** 0.8     # (fbm: about -0.6..0.6)
    g = math.sin(7 * a + 3.0 * fbm(x, z, 120, 2, 5.0))                        # gullies between low ribs
    y -= 4.5 * smooth(0.2, 1.0, g) * math.sin(math.pi * min(1.0, uc * 1.15))
    if u > 1.0:
        y -= (u - 1.0) * run * 0.3
    if z > 0 and abs(x) < SPUR_HW + 44:
        sp = spur_y(z)
        if sp > y:
            y += (sp - y) * (1 - smooth(SPUR_HW, SPUR_HW + 40, abs(x)))
    if z < 0 and abs(x) < 46:
        d = max(-z - rim_r(0, WEST), 0.0)
        sh = LV[0][1] - 0.8 - 0.5 * d - 0.022 * d * d
        if sh > y:
            y += (sh - y) * (1 - smooth(12, 44, abs(x)))
    return y + LIFT


def ground(x, z):
    """The ground to stand on: the hill, or the plain about it."""
    return max(hill(x, z), LIFT)


# ---------------------------------------------------------------- the builder
class TB(B):
    """make_map_free's builder, with a normal a vertex where a surface is round (`nrm`), and a colour a vertex (`cols`)."""

    def __init__(self, seed):
        super().__init__(seed)
        self.N = []
        self.leafy = False                                         # (True: greens in paint go through make_map_free.leaf())

    def face(self, pts, mat, col=1.0, d=None, away=None, to=None, nrm=None, cols=None):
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
            nrm = nrm[::-1] if nrm is not None else None
            cols = cols[::-1] if cols is not None else None
        base = len(self.V)
        for k, p in enumerate(pts):
            c = F._rgb(cols[k] if cols is not None else col)
            self.V.append(p)
            self.C.append(F.leaf(c) if mat == PAINT and self.leafy else c)
            self.N.append(Vector(nrm[k]).normalized() if nrm is not None else None)
        self.F.append(list(range(base, base + len(pts))))
        self.M.append(mat)

    def shade(self):
        def skip(fi):
            f = self.F[fi]
            if self.M[fi] == CRYSTAL:
                return self.C[f[0]][0] >= 0.9                          # (a lamp is not shaded)
            if self.M[fi] != PAINT:
                return False
            n = arch.newell([self.V[i] for i in f])
            return ao_bake.special(self.C[f[0]], n.y / max(n.length, 1e-9))
        # the city's own bulk over its lower streets, then walls, eaves and neighbours close by
        self.C = ao_bake.bake(self.V, self.F, self.C, skip=skip, reach=85.0, strength=0.42, rays=24)
        self.C = ao_bake.bake(self.V, self.F, self.C, skip=skip, reach=15.0, strength=0.62, rays=24)

    def finish(self, name, mats):
        obj = super().finish(name, mats)
        me = obj.data
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        nn = [None] * len(self.V)
        for f in self.F:
            fn = None
            for i in f:
                n = self.N[i]
                if n is None:
                    if fn is None:
                        fn = arch.newell([self.V[j] for j in f]).normalized()
                    n = fn
                nn[i] = (n.x, -n.z, n.y)
        me.normals_split_custom_set_from_vertices(nn)
        me.update()
        return obj


def marble(size, seed):
    """White marble in great fine-jointed blocks: clouded, faintly veined, a hairline joint (pale, never a dark line)."""
    rng = np.random.default_rng(seed)
    cloud = arch.tile_noise(size, 3, rng, 5, 0.55)
    mid = arch.tile_noise(size, 10, rng, 4, 0.5)
    grain = arch.tile_noise(size, 56, rng, 3, 0.5)
    warp = arch.tile_noise(size, 2, rng, 5, 0.6)
    v = np.abs(((warp * 5.0 + mid * 0.7) % 1.0) - 0.5) * 2                     # 0 along a vein
    vein = np.clip(1 - v / 0.05, 0, 1) ** 1.6 * np.clip((cloud - 0.38) * 3.0, 0, 1)
    rows = 6
    rh = size // rows
    joint = np.zeros((size, size), np.float32)
    tone = np.ones((size, size), np.float32)
    px = max(1, size // 256)
    for r in range(rows):
        sl = slice(r * rh, (r + 1) * rh)
        joint[r * rh:r * rh + px] = 1.0
        n = int(rng.integers(3, 5))
        cuts = np.sort((rng.random(n) * size).astype(int))
        for c in cuts:
            joint[sl, c:c + px] = 1.0
        idx = np.searchsorted(cuts, np.arange(size)) % n
        tone[sl] = (1.0 + rng.normal(0.0, 0.018, n))[idx][None, :]
    base = (0.90 + 0.07 * (cloud - 0.5) + 0.03 * (mid - 0.5) + 0.025 * (grain - 0.5)) * tone
    col = base[..., None] * np.array([1.0, 0.995, 0.985], np.float32)
    col = col - vein[..., None] * np.array([0.085, 0.075, 0.06], np.float32)
    col = col * (1 - 0.11 * joint[..., None])
    h = 0.5 - 0.5 * joint + 0.05 * grain + 0.04 * mid - 0.1 * vein
    return np.clip(col, 0, 1).astype(np.float32), arch.normal_from_height(h.astype(np.float32), 1.6)


def crystal(size, seed):
    """Clear crystal: pale and a little clouded, cut in small facets (they are in its normal map: each catches the light)."""
    rng = np.random.default_rng(seed)
    cloud = arch.tile_noise(size, 4, rng, 4, 0.55)
    cells = arch.tile_noise(size, 14, rng, 1, 0.5)
    facet = np.floor(cells * 7.0) / 7.0 + 0.35 * arch.tile_noise(size, 30, rng, 1, 0.5)
    base = 0.93 + 0.07 * (cloud - 0.5)
    col = base[..., None] * np.array([0.97, 1.0, 1.0], np.float32)
    return np.clip(col, 0, 1).astype(np.float32), arch.normal_from_height(facet.astype(np.float32), 2.2)


def materials(s):
    """The piece's own stone and crystal, to be added to make_map_free's materials (make_map_aman.py does)."""
    img = arch.make_image
    rgb, nrm = marble(s, 9801)
    crgb, cnrm = crystal(min(s, 256), 9802)
    slopes = bpy.data.materials["free_paint"].copy()                # (make_map_free's materials are built before these)
    slopes.name = "tirion_meadow_paint"
    return {SLOPES: F.Mat(slopes, 24.0),
            MARBLE: F.Mat(arch.textured_material("tirion_marble", img("tirion_marble", rgb), img("tirion_marble_n", nrm, True), 0.42, 0.8), 9.0),
            CRYSTAL: F.Mat(arch.textured_material("tirion_crystal", img("tirion_crystal", crgb), img("tirion_crystal_n", cnrm, True), 0.14, 0.7), 5.0)}


# ---------------------------------------------------------------- shapes
def P(a, r, cx=0.0, cz=0.0):
    return cx + r * math.sin(a), cz + r * math.cos(a)


def lathe(b, cx, cy, cz, prof, n, mat, col, phase=0.0, crease=0.6, cols=None, k0=0, k1=None):
    """A solid of revolution with round shading: prof [(r, y)] from the bottom up (y above cy). Where the profile
    turns by more than `crease` (radians) the edge stays sharp. `cols`: a colour for each point of the profile.
    k0..k1: only those sides (an apse, a half-round)."""
    m = len(prof)
    seg = []
    for i in range(m - 1):
        (ra, ya), (rb, yb) = prof[i], prof[i + 1]
        L = math.hypot(rb - ra, yb - ya) or 1.0
        seg.append(((yb - ya) / L, -(rb - ra) / L))
    def vn(i, j):                                                  # the normal of segment i at the profile point j
        s = seg[i]
        o = i - 1 if j == i else i + 1
        if 0 <= o < m - 1:
            t = seg[o]
            if s[0] * t[0] + s[1] * t[1] > math.cos(crease):
                s = (s[0] + t[0], s[1] + t[1])
        L = math.hypot(*s) or 1.0
        return s[0] / L, s[1] / L
    k1 = n if k1 is None else k1
    for i in range(m - 1):
        (ra, ya), (rb, yb) = prof[i], prof[i + 1]
        na, nb = vn(i, i), vn(i, i + 1)
        ca = cols[i] if cols is not None else col
        cb = cols[i + 1] if cols is not None else col
        for k in range(k0, k1):
            a0, a1 = phase + math.tau * k / n, phase + math.tau * (k + 1) / n
            am = (a0 + a1) / 2
            def pt(r, y, a):
                return (cx + r * math.sin(a), cy + y, cz + r * math.cos(a))
            def nr(nv, a):
                return (math.sin(a) * nv[0], nv[1], math.cos(a) * nv[0])
            d = (math.sin(am) * seg[i][0], seg[i][1], math.cos(am) * seg[i][0])
            if rb < 1e-6:
                b.face([pt(ra, ya, a0), pt(ra, ya, a1), pt(0, yb, am)], mat, d=d, nrm=[nr(na, a0), nr(na, a1), nr(nb, am)], cols=[ca, ca, cb])
            elif ra < 1e-6:
                b.face([pt(0, ya, am), pt(rb, yb, a1), pt(rb, yb, a0)], mat, d=d, nrm=[nr(na, am), nr(nb, a1), nr(nb, a0)], cols=[ca, cb, cb])
            else:
                b.face([pt(ra, ya, a0), pt(ra, ya, a1), pt(rb, yb, a1), pt(rb, yb, a0)], mat, d=d,
                       nrm=[nr(na, a0), nr(na, a1), nr(nb, a1), nr(nb, a0)], cols=[ca, ca, cb, cb])


def disc(b, x, y, z, r, n, mat, col, phase=0.0, up=True):
    b.face([(x + r * math.sin(phase + math.tau * k / n), y, z + r * math.cos(phase + math.tau * k / n)) for k in range(n)], mat, col, d=(0, 1 if up else -1, 0))


def ring(b, x, y, z, ro, ri, h, n, ph, col=W0):
    """A gallery: its floor, and the balustrade round it."""
    disc(b, x, y, z, ro, n, MARBLE, mul(PAVE2, 1.05), ph)
    lathe(b, x, y, z, [(ro, 0.0), (ro, h), (ri, h), (ri, 0.0)], n, MARBLE, col, ph, crease=0.3, cols=[mul(col, 1.02), mul(col, 1.06), mul(col, 1.06), mul(col, 0.86)])


def dome_prof(r, rise=1.0, n=5, r_top=0.0):
    """A dome's profile from its springing (r, 0) to its crown."""
    out = []
    for k in range(n + 1):
        t = math.pi / 2 * k / n
        rr = r * math.cos(t)
        if k == n:
            rr = r_top
        out.append((max(rr, r_top), r * rise * math.sin(t)))
    return out


def lancet(b, at, s, y, w, h, col=GLASS, out=0.3, mat=PAINT, n=2, f=0.9):
    """A pointed window or door on a wall: `at(s, y, out)` is a point of the wall, `s` along it and `out` before it."""
    hw = w / 2
    ys = y + max(h - w * 0.95, h * 0.45)
    pts = [(s - hw, y), (s + hw, y)] + F.arch_pts(s - hw, s + hw, ys, f, n)
    top = max(p[1] for p in pts)
    k = (y + h - ys) / max(top - ys, 1e-6)
    pts = [(u, v if v <= ys else ys + (v - ys) * k) for u, v in pts]
    nn = at(s, y, 1.0) - at(s, y, 0.0)
    b.face([at(u, v, out) for u, v in pts], mat, col, d=nn)


def pane(b, at, s, y, w, h, col=GLASS, out=0.3, mat=PAINT):
    hw = w / 2
    nn = at(s, y, 1.0) - at(s, y, 0.0)
    b.face([at(s - hw, y, out), at(s + hw, y, out), at(s + hw, y + h, out), at(s - hw, y + h, out)], mat, col, d=nn)


def glass(b, lit=0.5):
    return LIT if b.rng.random() < lit else GLASS


def side(f, k, W, D):
    """The wall k of a W x D block as at(s, y, out), and its length: 0 the front (+w), 1 the back, 2 right, 3 left."""
    if k == 0:
        return (lambda s, y, o: f(s, y, D / 2 + o)), W
    if k == 1:
        return (lambda s, y, o: f(-s, y, -D / 2 - o)), W
    if k == 2:
        return (lambda s, y, o: f(W / 2 + o, y, -s)), D
    return (lambda s, y, o: f(-W / 2 - o, y, s)), D


def yaw_of(f):
    return math.atan2(f.Z.x, f.Z.z)


def band(b, f, W, D, y0, y1, out, mat, col, under=True):
    """A cornice or a plinth standing `out` proud of a W x D block between y0 and y1 (above the frame's own height)."""
    w, d = W / 2 + out, D / 2 + out
    c = f(0, (y0 + y1) / 2, 0)
    lo = [f(-w, y0, -d), f(w, y0, -d), f(w, y0, d), f(-w, y0, d)]
    hi = [f(-w, y1, -d), f(w, y1, -d), f(w, y1, d), f(-w, y1, d)]
    for k in range(4):
        k2 = (k + 1) % 4
        b.face([lo[k], lo[k2], hi[k2], hi[k]], mat, col, away=c)
    b.face(hi, mat, mul(col, 1.04), d=(0, 1, 0))
    if under:
        b.face(lo, mat, mul(col, 0.8), d=(0, -1, 0))


def parapet(b, f, W, D, y0, y1, t=0.5, col=W0, out=0.3, floor=None):
    """A low wall round the top of a W x D block (y0 to y1 above the frame, `t` thick, `out` proud of the walls), and
    the roof within it (`floor`: its colour)."""
    w, d = W / 2 + out, D / 2 + out
    c = f(0, (y0 + y1) / 2, 0)

    def rect(k, y):
        return [f(-w + k, y, -d + k), f(w - k, y, -d + k), f(w - k, y, d - k), f(-w + k, y, d - k)]
    lo, hi, hi2, lo2 = rect(0, y0), rect(0, y1), rect(t, y1), rect(t, y0)
    for k in range(4):
        k2 = (k + 1) % 4
        b.face([lo[k], lo[k2], hi[k2], hi[k]], MARBLE, col, away=c)
        b.face([hi[k], hi[k2], hi2[k2], hi2[k]], MARBLE, mul(col, 1.05), d=(0, 1, 0))
        b.face([lo2[k], lo2[k2], hi2[k2], hi2[k]], MARBLE, mul(col, 0.9), to=c)
    if floor is not None:
        b.face(rect(t, y0 + 0.45), MARBLE, floor, d=(0, 1, 0))


def hip_roof(b, f, W, D, h, pitch, col, over=1.0, mat=PAINT):
    """A hipped roof on a W x D block whose walls end at h; returns the ridge's height."""
    t = math.tan(math.radians(max(pitch, 28.0)))                     # (flatter, and the map's paint takes blue slate for water)
    hw, hd = W / 2 + over, D / 2 + over
    ey = h - 0.15
    ry = ey + min(hw, hd) * t
    ru, rw = max(hw - hd, 0.0), max(hd - hw, 0.0)
    c = [f(-hw, ey, -hd), f(hw, ey, -hd), f(hw, ey, hd), f(-hw, ey, hd)]
    r0, r1 = f(-ru, ry, -rw), f(ru, ry, rw)
    cen = f(0, ey - 2, 0)
    if ru >= rw:
        fs = [([c[0], c[1], r1, r0], 0.9), ([c[1], c[2], r1], 0.96), ([c[2], c[3], r0, r1], 1.0), ([c[3], c[0], r0], 0.93)]
    else:
        fs = [([c[0], c[1], r0], 0.9), ([c[1], c[2], r1, r0], 0.96), ([c[2], c[3], r1], 1.0), ([c[3], c[0], r0, r1], 0.93)]
    for q, k in fs:
        pts = [q[0]]
        for p in q[1:]:
            if (p - pts[-1]).length > 1e-3:
                pts.append(p)
        if (pts[-1] - pts[0]).length < 1e-3:
            pts.pop()
        if len(pts) > 2:
            b.face(pts, mat, mul(col, k), away=cen)
    return ry


def gable_roof(b, f, W, D, h, pitch, col, wc, over=0.9, mat=PAINT):
    """A roof with its ridge along w (front to back), a gable to the street; returns the ridge's height."""
    t = math.tan(math.radians(pitch))
    ry, ey = h + W / 2 * t, h - over * t
    for s in (-1, 1):
        q = [f(s * (W / 2 + over), ey, -D / 2 - over), f(s * (W / 2 + over), ey, D / 2 + over), f(0, ry, D / 2 + over), f(0, ry, -D / 2 - over)]
        b.face(q, mat, mul(col, 1.0 if s > 0 else 0.9), away=f(0, h - 3, 0))
    for s in (-1, 1):
        b.face([f(-W / 2, h, s * D / 2), f(W / 2, h, s * D / 2), f(0, ry, s * D / 2)], MARBLE, wc, away=f(0, h, 0))
    return ry


def spire(b, x, y, z, r, h, col, n=8, mat=PAINT, tip=None, phase=0.0):
    """A needle roof, its eaves kicking out a little; a finial (`tip`: gilt, or a light: (colour, GLOW))."""
    lathe(b, x, y, z, [(r * 1.12, -0.3), (r * 0.74, h * 0.2), (r * 0.36, h * 0.56), (0.0, h)], n, mat, col, phase, crease=0.5,
          cols=[mul(col, 0.86), col, mul(col, 1.06), mul(col, 1.12)])
    disc(b, x, y - 0.3, z, r * 1.12, n, MARBLE, mul(W1, 0.7), phase)
    if tip is not None:
        tc, tm = tip
        rr = max(0.55, r * 0.11)
        lathe(b, x, y + h - rr, z, [(0.0, 0.0), (rr, rr * 1.2), (0.0, rr * 4.2)], 4, tm, tc)
        if tm == GLOW:
            LIGHTS.append((x, y + h + rr, z, 1.6))


def needle(b, x, y, z, r, h, col, n=8, mat=PAINT, tip=None, phase=0.0):
    """A needle roof: its eaves kick out, its sides draw in hollow to a long point; a finial (`tip`: gilt, or a light:
    (colour, GLOW))."""
    lathe(b, x, y, z, [(r * 1.14, -0.3), (r * 0.7, h * 0.12), (r * 0.4, h * 0.36), (r * 0.17, h * 0.7), (0.0, h)], n, mat, col, phase, crease=0.6,
          cols=[mul(col, 0.84), mul(col, 0.96), col, mul(col, 1.08), mul(col, 1.14)])
    disc(b, x, y - 0.3, z, r * 1.14, n, MARBLE, mul(W1, 0.7), phase, up=False)
    if tip is not None:
        tc, tm = tip
        rr = max(0.5, r * 0.12)
        lathe(b, x, y + h - rr * 1.5, z, [(0.0, 0.0), (rr, rr * 1.3), (0.0, rr * 4.6)], 4, tm, tc)
        if tm == GLOW:
            LIGHTS.append((x, y + h + rr, z, 1.6))


def tower(b, x, z, y0, r, h, n=10, roof=None, base=-8.0, lit=0.5, kind="needle", tip=None, wc=W0, spire_k=5.0):
    """One of the high towers of the Noldor: a slender white shaft drawing in as it climbs from a spreading foot, a
    string course two thirds up, lancets up its sides, a gallery on a swelling cornice; and at its head, by `kind`:
    "needle" a lantern of tall openings under a long needle of silver-blue; "dome" an open belvedere of slim pillars
    under a dome of pearl; "lamp" a cup of stone holding a great crystal; "plain" (a house's turret) the needle alone.
    Returns its top."""
    rng = b.rng
    roof = roof or rng.choice(ROOFS + [SILVER, PEARL[0]])
    ph = rng.uniform(0, math.tau)
    rt = r * 0.72
    gal = rt * 1.26
    ysh = h - r * 0.9
    plain = kind == "plain"
    prof = [(r * 1.34, base), (r * 1.2, 1.8), (r, 5.6), (rt, ysh)]
    cols = [mul(wc, 0.9), mul(wc, 0.95), wc, mul(wc, 1.03), mul(wc, 1.02), mul(wc, 1.05)]
    prof += [(rt * 1.12, h - 0.4), (rt * 1.12, h)] if plain else [(gal, h - 0.8), (gal, h + 0.2)]
    lathe(b, x, y0, z, prof, n, MARBLE, wc, ph, cols=cols)

    def rad(yy):
        return r + (rt - r) * min(1.0, max(0.0, (yy - 5.6) / max(1.0, ysh - 5.6)))
    if h > 30:
        ys = h * 0.6
        rs = rad(ys)
        lathe(b, x, y0 + ys, z, [(rs, -0.5), (rs * 1.08, 0.0), (rs * 0.99, 0.5)], n, MARBLE, mul(wc, 1.04), ph)
    ap = math.cos(math.pi / n)
    rows = max(2, int((h - 10) / 11))
    for j in range(rows):
        for k in range(3):
            a = ph + math.tau * (round(n * (k / 3 + j * 0.21)) + 0.5) / n
            yy = 8 + (h - 15 - r) * j / max(1, rows - 1)
            px, pz = P(a, rad(yy + 2) * ap, x, z)
            fr = Frame(px, y0 + yy, pz, a)
            lancet(b, lambda s, v, o, fr=fr: fr(s, v, o), 0, 0, max(1.1, r * 0.3), max(3.4, r * 0.85), glass(b, lit), 0.14)
    y = y0 + h + 0.2
    if plain:
        needle(b, x, y - 0.2, z, rt * 1.16, r * spire_k, roof, n, tip=tip or (GILT, PAINT), phase=ph)
        return y + r * spire_k
    ring(b, x, y, z, gal, gal - 0.6, 1.15, n, ph, wc)
    if kind == "dome":
        m, lh, lr = (6 if n < 12 else 8), max(4.6, r * 1.5), rt * 0.9
        for k in range(m):
            px, pz = P(ph + math.tau * k / m, lr, x, z)
            lathe(b, px, y, pz, [(0.36, 0.0), (0.27, lh)], 4, MARBLE, wc)
        lathe(b, x, y + lh, z, [(lr + 0.55, 0.0), (lr + 0.55, 0.7), (lr + 0.3, 0.9)], n, MARBLE, wc, ph, crease=0.3)
        disc(b, x, y + lh, z, lr + 0.55, n, MARBLE, mul(W1, 0.72), ph, up=False)
        dc = rng.choice(PEARL)
        pd = dome_prof(lr + 0.3, 1.05, 4)
        lathe(b, x, y + lh + 0.9, z, pd, n, PAINT, dc, ph, crease=1.3, cols=[mul(dc, 0.86 + 0.05 * k_) for k_ in range(len(pd))])
        yt = y + lh + 0.9 + (lr + 0.3) * 1.05
        if tip is not None:                                                    # a light within the belvedere
            lathe(b, x, y + 1.0, z, [(0.0, 0.0), (lr * 0.34, lr * 0.5), (0.0, lr * 1.3)], 5, GLOW, tip[0])
            LIGHTS.append((x, y + 1.0 + lr * 0.6, z, 2.2))
        lathe(b, x, yt - 0.15, z, [(0.0, 0.0), (0.42, 0.6), (0.0, 2.6)], 4, PAINT, GILT)
        return yt + 2.4
    if kind == "lamp":
        lathe(b, x, y, z, [(rt * 0.78, 0.0), (rt * 0.64, 1.6), (rt * 1.1, 3.6), (rt * 1.16, 4.3), (rt * 0.92, 4.3)], n, MARBLE, wc, ph, crease=0.5)
        disc(b, x, y + 4.1, z, rt * 0.95, n, MARBLE, mul(wc, 0.9), ph)
        cr = rt * 0.7
        lathe(b, x, y + 4.1, z, [(0.0, 0.0), (cr, cr * 1.1), (cr * 0.78, cr * 2.3), (0.0, cr * 4.4)], 6, GLOW, (tip or (LAMP_S, GLOW))[0], ph, crease=0.2)
        LIGHTS.append((x, y + 4.1 + cr * 2.0, z, 3.0))
        return y + 4.1 + cr * 4.4
    lr, lh = rt * 0.82, max(4.6, r * 1.6)
    lathe(b, x, y, z, [(lr, 0), (lr, lh), (lr * 1.15, lh + 0.5), (lr * 1.15, lh + 1.0)], n, MARBLE, wc, ph)
    m = 4 if n % 4 == 0 else 5 if n % 5 == 0 else 3
    for k in range(m):
        a = ph + math.tau * (round(n * k / m) + 0.5) / n
        px, pz = P(a, lr * ap, x, z)
        fr = Frame(px, y + 0.9, pz, a)
        lancet(b, lambda s, v, o, fr=fr: fr(s, v, o), 0, 0, lr * 0.62, lh - 1.4, glass(b, 0.8), 0.12)
    y += lh + 1.0
    needle(b, x, y, z, lr * 1.17, r * spire_k, roof, n, tip=tip or (GILT, PAINT), phase=ph)
    return y + r * spire_k


def column(b, x, y0, z, r, h, col=W0, n=6, simple=False):
    if simple:
        lathe(b, x, y0, z, [(r * 1.15, -0.6), (r * 0.9, h - 0.5), (r * 1.3, h)], 4, MARBLE, col, math.pi / 4, crease=0.9)
    else:
        lathe(b, x, y0, z, [(r * 1.5, -1.0), (r * 1.5, 0.5), (r, 0.9), (r * 0.9, h - 0.8), (r * 1.4, h - 0.2), (r * 1.4, h)], n, MARBLE, col, crease=0.9)


def colonnade(b, f, L, H, n, r=0.75, deep=3.0, col=W0, roof=None, back=True, simple=False):
    """A loggia: `n` columns along u carrying a beam, a floor behind them and (if `roof`) a lean-to of slate."""
    for i in range(n):
        p = f((i - (n - 1) / 2) * (L - 2 * r) / max(1, n - 1), 0, 0)
        column(b, p.x, p.y, p.z, r, H, col, simple=simple)
    obox(b, f, -L / 2, L / 2, H, H + 1.5, -r * 1.3, r * 1.3, MARBLE, mul(col, 1.02), bottom=True)
    if roof is not None:
        top = H + 1.5 + 0.6 * (r * 1.6 + deep)                             # (steep enough not to be taken for water)
        b.face([f(-L / 2 - 0.4, H + 1.5, r * 1.6), f(L / 2 + 0.4, H + 1.5, r * 1.6), f(L / 2 + 0.4, top, -deep), f(-L / 2 - 0.4, top, -deep)], PAINT, roof,
               d=(0, 1, 0))


LIGHTS = []                                                     # where lights of crystal stand: [x, y, z, size] (the client hangs a glow on each)


def lamp(b, x, y, z, h=7.0, r=1.2, col=LAMP_S):
    """A lamp of the Noldor on a slim white post: a crystal that holds light."""
    LIGHTS.append((x, y + h + r * 0.9, z, r))
    lathe(b, x, y, z, [(0.5, -1.0), (0.24, h)], 3, MARBLE, W0)
    lathe(b, x, y + h, z, [(0.0, -0.2), (r * 0.62, r * 0.75), (0.0, r * 2.1)], 5, GLOW, col)


def cypress(b, x, y, z, h, col=CYPRESS):
    r = h * 0.15
    lathe(b, x, y - 1, z, [(r * 0.55, 0), (r, h * 0.28), (r * 0.72, h * 0.66), (0.0, h + 1)], 4, PAINT, col, b.rng.uniform(0, 1),
          cols=[mul(col, 0.8), mul(col, 0.92), col, mul(col, 1.2)])


def tree(b, x, y, z, h, r=None, col=None, blossom=0.0):
    """A tree in few faces: a slim bole, one crown (two on the greater ones); some in white or rose blossom."""
    rng = b.rng
    r = r or h * 0.36
    col = rng.choice(BLOSSOM) if rng.random() < blossom else (col or rng.choice(LEAF))
    F.cyl(b, x, z, max(0.35, r * 0.11), y - 2, y + h * 0.5, 3, PAINT, (0.3, 0.24, 0.2), top=False)
    tall = col not in BLOSSOM and rng.random() < 0.25
    F.ico(b, (x, y + h * 0.66, z), r, PAINT, col, squash=(0.66, 1.4, 0.66) if tall else (1.16, 0.76, 1.16))
    if h > 16.4 and not tall:
        F.ico(b, (x + r * rng.uniform(-0.5, 0.5), y + h * 0.84, z + r * rng.uniform(-0.5, 0.5)), r * 0.64, PAINT, mul(col, 1.08), squash=(1, 0.85, 1))


def fountain(b, x, y, z, r, jet=True):
    """A round basin of marble, a bowl on a stem in its midst, water in both and a plume of it rising."""
    lathe(b, x, y, z, [(r * 1.3, -1.0), (r * 1.3, 0.45), (r * 1.08, 1.5), (r * 0.94, 1.5), (r * 0.94, 0.9)], 10, MARBLE, W0, crease=0.5)
    disc(b, x, y + 1.25, z, r * 0.95, 10, PAINT, WATER)
    lathe(b, x, y, z, [(r * 0.16, 0.9), (r * 0.11, r * 0.75 + 1.0), (r * 0.46, r * 0.98 + 1.0), (r * 0.5, r * 1.04 + 1.0)], 6, MARBLE, W0)
    disc(b, x, y + r * 1.0 + 1.0, z, r * 0.44, 6, PAINT, mul(WATER, 1.2))
    if jet:
        lathe(b, x, y + r * 1.0 + 1.0, z, [(r * 0.07, 0), (r * 0.05, r * 0.8), (0.0, r * 1.1)], 4, GLOW, LAMP_S)


# ---------------------------------------------------------------- the hill and the terraces
A_K = [math.tau * k / NA for k in range(NA)]


def open_at(i, a, pad=0.0):
    """Where a rim's parapet stands open: the stair of crystal, the west gate, the heads of the lesser stairs."""
    r = rim_r(i, a)
    if abs(_wrap(a - SEA)) * r < STAIR_HW + 1.2 + pad:
        return True
    if i == 0:
        return abs(_wrap(a - WEST)) * r < 6.5 + pad
    return any(abs(_wrap(a - ax)) * r < 3.0 + pad for ax in AXES)


def hill_mesh(b):
    """Túna's sides from the city wall's foot down into the plain, in round shading and in the map's own meadow: the
    hill goes on under the level ground about it, so its foot is where the two cross; toward the foot it takes the
    plain's own green and its upright shading, so no line shows where it ends."""
    U = [0.0, 0.04, 0.12, 0.23, 0.35, 0.48, 0.61, 0.74, 0.86, 0.96, 1.03, 1.1]
    na = NA * 4 // 3
    up = Vector((0.0, 1.0, 0.0))

    def vert(k, j):
        a = math.tau * k / na
        r0 = rim_r(0, a) - 0.6
        r = r0 + (foot_r(a) - r0) * U[j]
        x, z = r * math.sin(a), r * math.cos(a)
        y = hill(x, z)
        e = 2.5
        n = Vector((-(hill(x + e, z) - hill(x - e, z)) / (2 * e), 1.0, -(hill(x, z + e) - hill(x, z - e)) / (2 * e))).normalized()
        low = smooth(0.7, 1.0, U[j])
        n = (n * (1 - low) + up * low).normalized()
        v = 1.0 + (0.34 * fbm(x, z, 46, 3, 4.0) - 0.02) * (1 - low)
        fl = smooth(0.08, 0.34, fbm(x, z, 60, 2, 21.0)) * (1 - low)             # drifts of flowers on the open slopes
        c = mul(MEADOW, v * (0.86 + 0.14 * n.y))
        c = (c[0] * (1 + 0.62 * fl), c[1] * (1 + 0.4 * fl), c[2] * (1 + 0.25 * fl))
        return (x, y, z), n, c
    grid = [[vert(k, j) for j in range(len(U))] for k in range(na)]
    for k in range(na):
        k2 = (k + 1) % na
        for j in range(len(U) - 1):
            q = [grid[k][j], grid[k2][j], grid[k2][j + 1], grid[k][j + 1]]
            b.face([p[0] for p in q], SLOPES, d=(0, 1, 0), nrm=[p[1] for p in q], cols=[p[2] for p in q])
    m = 16                                                                      # (under the ground, out to the piece's bounds)
    for k in range(m):
        q = []
        for kk, r in ((k, 1.0), (k + 1, 1.0), (k + 1, 0.0), (k, 0.0)):
            a = math.tau * kk / m
            rr = E if r else foot_r(a) * 1.08
            q.append((rr * math.sin(a), -8.0, rr * math.cos(a)))
        b.face(q, SLOPES, mul(MEADOW, 0.8), d=(0, 1, 0))


# The hanging gardens: (from, to: bearings; the lawn's height above the plain; its breadth at its midst)
GARDENS = [
    (0.42, 1.30, 70.0, 12.0), (-1.30, -0.42, 70.0, 12.0), (1.80, 2.80, 71.0, 11.0), (-2.15, -1.62, 71.0, 10.0),
    (0.80, 2.00, 44.0, 14.0), (-2.05, -0.80, 44.0, 14.0),
]


def contour_r(a, y):
    """How far out along the bearing a the hill's side stands at the height y."""
    lo, hi = rim_r(0, a) + 2.0, foot_r(a) + 20.0
    for _ in range(22):
        m = (lo + hi) / 2
        if hill(m * math.sin(a), m * math.cos(a)) > y:
            lo = m
        else:
            hi = m
    return (lo + hi) / 2


def hanging_gardens(b, plots):
    """Gardens hung on Túna's green sides below the city wall: crescents of level lawn built out from the slope on
    white walls, following the hill's own folds; an orchard in blossom along each, a walk by the parapet, cypresses at
    the piers and a pavilion at its midst."""
    rng = b.rng
    for a0, a1, hgt, wide in GARDENS:
        y = LIFT + hgt
        n = max(6, round((a1 - a0) / math.radians(2.5)))
        A = [a0 + (a1 - a0) * k / n for k in range(n + 1)]
        rc = [contour_r(a, y - 0.5) for a in A]
        for _ in range(2):                                                      # (the folds, a little eased)
            rc = [rc[0]] + [(rc[k - 1] + 2 * rc[k] + rc[k + 1]) / 4 for k in range(1, n)] + [rc[n]]
        wd = [wide * math.sin(math.pi * k / n) ** 0.55 for k in range(n + 1)]

        def pt(k, t, yy=None, off=0.0):                                         # t: 0 against the slope .. 1 at the wall's face
            r = rc[k] - 1.5 + (wd[k] + 1.5) * t + off
            return (r * math.sin(A[k]), y if yy is None else yy, r * math.cos(A[k]))

        def foot(k):
            p = pt(k, 1.0)
            return min(hill(p[0], p[2]), y) - 3.0
        for k in range(n):
            T = (0.0, 0.62, 1.0)
            for j in range(2):
                q = [pt(k, T[j]), pt(k + 1, T[j]), pt(k + 1, T[j + 1]), pt(k, T[j + 1])]
                mx, mz = (q[0][0] + q[2][0]) / 2, (q[0][2] + q[2][2]) / 2
                if j == 0:
                    b.face(q, PAINT, mul(GARDEN, 1.0 + 0.3 * fbm(mx, mz, 20, 2, 3.0)), d=(0, 1, 0))
                else:
                    b.face(q, MARBLE, mul(PAVE2, 0.95 + 0.08 * (k % 2)), d=(0, 1, 0))
                    plots.add(mx, mz, 9, wide, A[k])
            cen = pt(k, 0.3)
            c = mul(W0, 0.98 + 0.05 * fbm(cen[0] * 3, cen[2] * 3, 30, 2, 9.0))
            b.face([pt(k, 1.0, foot(k)), pt(k + 1, 1.0, foot(k + 1)), pt(k + 1, 1.0, y + PAR), pt(k, 1.0, y + PAR)], MARBLE, away=cen,
                   cols=[mul(c, 0.86), mul(c, 0.86), c, c])
            b.face([pt(k, 1.0, y + PAR), pt(k + 1, 1.0, y + PAR), pt(k + 1, 1.0, y + PAR, -0.7), pt(k, 1.0, y + PAR, -0.7)], MARBLE, mul(W0, 1.04), d=(0, 1, 0))
            b.face([pt(k, 1.0, y - 0.1, -0.7), pt(k + 1, 1.0, y - 0.1, -0.7), pt(k + 1, 1.0, y + PAR, -0.7), pt(k, 1.0, y + PAR, -0.7)], MARBLE, mul(W1, 0.96), to=cen)
        for k in range(n):                                                      # green trailing down over the walls
            if min(wd[k], wd[k + 1]) < 4.0 or rng.random() < 0.35:
                continue
            p0, p1 = Vector(pt(k, 1.0, y + PAR + 0.12, 0.18)), Vector(pt(k + 1, 1.0, y + PAR + 0.12, 0.18))
            t0, t1 = rng.uniform(0.0, 0.3), rng.uniform(0.6, 1.0)
            a_, b_, m_ = p0.lerp(p1, t0), p0.lerp(p1, t1), p0.lerp(p1, (t0 + t1) / 2 + rng.uniform(-0.08, 0.08))
            c_, d_, e_ = p0.lerp(p1, t1 - 0.06), p0.lerp(p1, t0 + 0.06), m_.copy()
            drop = rng.uniform(1.3, 3.2)                                        # (a rounded fall of leaves, not a pennant)
            c_.y -= drop * rng.uniform(0.5, 0.75)
            d_.y -= drop * rng.uniform(0.5, 0.75)
            e_.y -= drop
            col = mul(GARDEN, rng.uniform(0.78, 1.02))
            b.face([a_, m_, e_, d_], PAINT, col, away=pt(k, 0.3))
            b.face([m_, b_, c_, e_], PAINT, mul(col, 0.94), away=pt(k, 0.3))
        for k in range(1, n):
            deep = wd[k]
            p = pt(k, 1.0)
            if k % 3 == 0 and deep > 5.0:                                       # piers against the wall, a cypress above each
                f = Frame(p[0], 0.0, p[2], A[k])
                obox(b, f, -0.9, 0.9, foot(k), y - 0.9, 0.0, 1.0, MARBLE, mul(W0, 1.03), bottom=False, sides=(False, True, True, True))
                obox(b, f, -1.2, 1.2, y - 0.9, y - 0.2, 0.0, 1.3, MARBLE, mul(W0, 1.05), bottom=True, sides=(False, True, True, True))
                q = pt(k, 0.82)
                cypress(b, q[0], y, q[2], rng.uniform(8.5, 11.5))
            if deep > 6.0:                                                      # the orchard
                q = pt(k, 0.3 + rng.uniform(-0.06, 0.06))
                tree(b, q[0], y, q[2], rng.uniform(7.5, 10.0), blossom=0.72)
        q = pt(n // 2, 0.84)
        kiosk(b, q[0], y, q[2], 3.0, 4.2)


def rock(b, x, z, r):
    """A boss of pale rock breaking the turf."""
    rng = b.rng
    y = hill(x, z)
    c = mul((0.56, 0.56, 0.54), rng.uniform(0.9, 1.08))
    F.ico(b, (x, y + r * 0.12, z), r, PAINT, c, squash=(rng.uniform(0.9, 1.3), rng.uniform(0.5, 0.75), rng.uniform(0.8, 1.2)))
    if r > 3.2:
        F.ico(b, (x + r * rng.uniform(0.6, 0.9), y - r * 0.1, z + r * rng.uniform(-0.6, 0.6)), r * 0.55, PAINT, mul(c, 0.94), squash=(1.1, 0.6, 0.9))


def terraces(b):
    """The five rims: their walls with a parapet, the floors between (a garden under each wall, the paved street, a
    walk along the parapet), the court on the crown."""
    rng = b.rng
    RP = [[rim_pt(i, a) for a in A_K] for i in range(len(LV))]
    T = [0.0, 0.15, 0.42, 0.6, 1.0]
    for i in range(len(LV)):
        y1 = LV[i][1]
        for k in range(NA):
            k2 = (k + 1) % NA
            p, q = RP[i][k], RP[i][k2]
            am = (A_K[k] + A_K[k] + math.tau / NA) / 2
            if i == 0:
                ya, yb = hill(*p) - 6.0, hill(*q) - 6.0
            else:
                ya = yb = LV[i - 1][1] - 0.6
            op = open_at(i, am)
            top = y1 + (0.0 if op else PAR)
            c = mul(W0, 0.97 + 0.05 * fbm(p[0] * 3, p[1] * 3, 30, 2, 7.0 + i))
            cx, cz = 0.0, LV[i][2]
            b.face([(p[0], ya, p[1]), (q[0], yb, q[1]), (q[0], top, q[1]), (p[0], top, p[1])], MARBLE, away=(cx, y1, cz),
                   cols=[mul(c, 0.92), mul(c, 0.92), c, c])
            if not op:                                                          # the parapet's cap and its inner face
                pi, qi = rim_pt(i, A_K[k], -0.8), rim_pt(i, A_K[k2], -0.8)
                b.face([(p[0], top, p[1]), (q[0], top, q[1]), (qi[0], top, qi[1]), (pi[0], top, pi[1])], MARBLE, mul(W0, 1.04), d=(0, 1, 0))
                b.face([(pi[0], y1 - 0.2, pi[1]), (qi[0], y1 - 0.2, qi[1]), (qi[0], top, qi[1]), (pi[0], top, pi[1])], MARBLE, mul(W1, 0.96), to=(cx, y1, cz))
        if i == len(LV) - 1:
            break
        for k in range(0, NA, 2):                                               # the floor out to this rim from the next one's wall
            k2 = (k + 2) % NA
            am = A_K[k] + math.tau / NA
            for j in range(len(T) - 1):
                def pt(kk, t):
                    a, e = RP[i + 1][kk], RP[i][kk]
                    return (a[0] + (e[0] - a[0]) * t, y1 + 0.02, a[1] + (e[1] - a[1]) * t)
                q = [pt(k, T[j]), pt(k2, T[j]), pt(k2, T[j + 1]), pt(k, T[j + 1])]
                mx, mz = (q[0][0] + q[2][0]) / 2, (q[0][2] + q[2][2]) / 2
                axis = abs(_wrap(am - SEA)) * LV[i][0] < 16 or any(abs(_wrap(am - ax)) * LV[i][0] < 9 for ax in AXES)
                if j == 0 and not axis:
                    b.face(q, PAINT, mul(GARDEN, 1.0 + 0.3 * fbm(mx, mz, 20, 2, 3.0)), d=(0, 1, 0))
                elif j == 2:
                    b.face(q, MARBLE, mul(PAVE, 0.95 + 0.1 * ((k // 2 * 7) % 3) / 2), d=(0, 1, 0))
                elif j == 3 and not axis and fbm(mx, mz, 34, 2, 11.0 + i) > 0.08:
                    b.face(q, PAINT, mul(GARDEN, 1.0 + 0.3 * fbm(mx, mz, 20, 2, 3.0)), d=(0, 1, 0))
                else:
                    b.face(q, MARBLE, mul(PAVE2, 0.96 + 0.08 * rng.random()), d=(0, 1, 0))
    # the court: rings of two marbles about its midst
    i = len(LV) - 1
    y1, cz = LV[i][1] + 0.02, LV[i][2]
    RR = [0.0, 0.2, 0.42, 0.66, 0.86, 1.0]
    for j in range(len(RR) - 1):
        for k in range(NA // 2):
            ka, kb = 2 * k, (2 * k + 2) % NA
            def pt(kk, t):
                e = RP[i][kk]
                return (e[0] * t, y1, cz + (e[1] - cz) * t)
            q = [pt(ka, RR[j]), pt(kb, RR[j]), pt(kb, RR[j + 1]), pt(ka, RR[j + 1])] if j else [pt(ka, 0), pt(kb, RR[1]), pt(ka, RR[1])]
            two = ((k // 3) + j) % 2
            b.face(q, MARBLE, mul(PAVE2 if two else W1, 0.97 + 0.05 * rng.random()) if j != 3 else mul(PAVE, 1.0 + 0.04 * (k % 2)), d=(0, 1, 0))


def arcade(b, i, bay=9.0, pw=1.5, pd=1.0, arc_n=3, lit=0.34):
    """The wall of rim i as an arcade: piers standing proud of it, pointed arches sprung between them, a cornice under
    the parapet; a lancet in the depth of some bays (the terraces' undercrofts, lit by night)."""
    rng = b.rng
    y1 = LV[i][1]
    n = max(8, round(math.tau * LV[i][0] / bay))
    for j in range(n):
        a0, a1 = math.tau * j / n, math.tau * (j + 1) / n
        am = (a0 + a1) / 2
        if open_at(i, am, pad=bay * 0.5) or open_at(i, a0, pad=1.0):
            continue
        f0, f1 = rim_frame(i, a0, 0.0), rim_frame(i, a1, 0.0)
        if i == 0:
            yl = min(hill(f0.o.x, f0.o.z), hill(f1.o.x, f1.o.z)) - 0.5
        else:
            yl = LV[i - 1][1]
        yc0, yc1 = y1 - 1.9, y1 - 0.7
        H = yc0 - yl
        c = mul(W0, 1.02)
        obox(b, f0, -pw / 2, pw / 2, yl - 3.0, yc0, 0.0, pd, MARBLE, c, top=False, sides=(False, True, True, True))
        if open_at(i, a1, pad=1.0) or open_at(i, a1 + math.tau / n / 2, pad=bay * 0.5):    # the last pier of a run
            obox(b, f1, -pw / 2, pw / 2, yl - 3.0, yc0, 0.0, pd, MARBLE, c, top=False, sides=(False, True, True, True))
        A, Z = f0(pw / 2, 0, pd), f1(-pw / 2, 0, pd)
        span = (Z - A).length
        nrm = (f0.Z + f1.Z).normalized()

        def pt(s, y):
            p = A + (Z - A) * s
            return (p.x, y, p.z)
        ys = yl + H * 0.52
        rise = min(yc0 - 0.6 - ys, span * 0.72)
        fr = 0.25 + (rise / span) ** 2                                         # (the arcs' radius for this rise: sqrt(f - 1/4) span)
        arcp = []
        for m in range(arc_n + 1):
            s = 0.5 * m / arc_n
            arcp.append((s, ys + span * math.sqrt(max(0.0, fr * fr - (fr - s) ** 2))))
        for sgn in (0, 1):
            def P2(s, y):
                return pt(1 - s if sgn else s, y)
            corner = P2(0.0, yc0)
            for m in range(arc_n):
                b.face([corner, P2(*arcp[m]), P2(*arcp[m + 1])], MARBLE, mul(c, 0.99), d=nrm)
            b.face([corner, P2(*arcp[arc_n]), P2(0.5, yc0)], MARBLE, mul(c, 0.99), d=nrm)
        # the cornice: its face and the ledge on it
        C0, C1 = f0(0, 0, pd + 0.35), f1(0, 0, pd + 0.35)
        W0_, W1_ = f0(0, 0, 0), f1(0, 0, 0)
        b.face([(C0.x, yc0, C0.z), (C1.x, yc0, C1.z), (C1.x, yc1, C1.z), (C0.x, yc1, C0.z)], MARBLE, mul(c, 1.03), d=nrm)
        b.face([(C0.x, yc1, C0.z), (C1.x, yc1, C1.z), (W1_.x, yc1, W1_.z), (W0_.x, yc1, W0_.z)], MARBLE, mul(c, 1.06), d=(0, 1, 0))
        b.face([(C0.x, yc0, C0.z), (C1.x, yc0, C1.z), (Z.x, yc0, Z.z), (A.x, yc0, A.z)], MARBLE, mul(c, 0.8), d=(0, -1, 0))
        if i > 0 and rng.random() < lit:
            fm = rim_frame(i, am, yl)
            lancet(b, lambda s, y, o, fm=fm: fm(s, y, o), 0, 0.2, span * 0.34, H * 0.5, glass(b, 0.6), 0.12)


def stair_run(z0, y0, z1, y1, steps):
    """The treads of a straight flight from (z0, y0) down to (z1, y1): [(za, zb, y)]."""
    run, rise = (z1 - z0) / steps, (y0 - y1) / steps
    return [(z0 + run * k, z0 + run * (k + 1), y0 - rise * (k + 1)) for k in range(steps)]


GATE_Z = rim_r(0, SEA) + 2.0
STAIR_Z1, STAIR_Y1 = 350.0, 2.4                                                 # the stair's foot on the plain
TIERS = 6                                                                      # the stair's lozenges, one below another
SPUR_HW = 26.0                                                                 # half the breadth of the spur's level back
SLOPE = (LV[0][1] - STAIR_Y1) / (STAIR_Z1 - GATE_Z)


def spur_y(z):                                                                 # noqa: F811  (the spur: one even fall from the gate's sill to the plain)
    return LV[0][1] - 0.6 - SLOPE * max(z - GATE_Z, 0.0)


def crystal_obelisk(b, x, y, z, h, r=1.5):
    """A standing crystal with a light in its point."""
    lathe(b, x, y, z, [(r, -2.0), (r * 0.82, h * 0.62), (r * 0.3, h * 0.93)], 5, CRYSTAL, CRY_S, 0.3, crease=0.2,
          cols=[mul(CRY_S, 0.8), CRY_R, CRY_T])
    lathe(b, x, y + h * 0.93, z, [(r * 0.3, 0.0), (r * 0.42, r * 0.5), (0.0, r * 1.9)], 5, GLOW, LAMP_S, 0.3)


def crystal_steps(b, steps, hw, x=0.0, floor=None, rail=1.2, tw=1.0):
    """Treads and risers of crystal along +Z, a wall of marble each side, and a rail of crystal on each wall."""
    for k, (za, zb, y) in enumerate(steps):
        yn = steps[k + 1][2] if k + 1 < len(steps) else (floor if floor is not None else y - 1.5)
        b.face([(x - hw, y, za), (x + hw, y, za), (x + hw, y, zb), (x - hw, y, zb)], CRYSTAL, mul(CRY_T, 1.0 if k % 2 else 0.95), d=(0, 1, 0))
        b.face([(x - hw, yn, zb), (x + hw, yn, zb), (x + hw, y, zb), (x - hw, y, zb)], CRYSTAL, CRY_R, d=(0, 0, 1))
    for s in (-1, 1):
        xi, xo = x + s * hw, x + s * (hw + tw)
        for k, (za, zb, y) in enumerate(steps):
            yp = steps[k - 1][2] if k else y
            lo = (floor if floor is not None else spur_y((za + zb) / 2) - 5.0)
            ta, tb = yp + rail, y + rail
            b.face([(xo, lo, za), (xo, lo, zb), (xo, tb, zb), (xo, ta, za)], MARBLE, d=(s, 0, 0), cols=[mul(W0, 0.9), mul(W0, 0.9), W0, W0])
            b.face([(xi, y, za), (xi, y, zb), (xi, tb, zb), (xi, ta, za)], MARBLE, mul(W1, 0.96), d=(-s, 0, 0))
            b.face([(xi, ta, za), (xo, ta, za), (xo, tb, zb), (xi, tb, zb)], CRYSTAL, CRY_R, d=(0, 1, 0))
        za, zb, y = steps[-1]
        lo = floor if floor is not None else y - 6.0
        b.face([(xi, lo, zb), (xo, lo, zb), (xo, y + rail, zb), (xi, y + rail, zb)], MARBLE, W0, d=(0, 0, 1))


def flight(b, p0, p1, wide, n, treads=CRY_T, risers=CRY_R, mat=CRYSTAL, deep=2.6):
    """A flight of `n` steps from p0 (x, y, z) down to p1, each a block set square to its way."""
    (x0, y0, z0), (x1, y1, z1) = p0, p1
    yaw = math.atan2(x1 - x0, z1 - z0)
    L = math.hypot(x1 - x0, z1 - z0)
    for k in range(n):
        t = (k + 0.5) / n
        y = y0 + (y1 - y0) * (k + 1) / n
        f = Frame(x0 + (x1 - x0) * t, y, z0 + (z1 - z0) * t, yaw)
        tr = L / n / 2
        c = f(0, -deep / 2, 0)
        q = [f(-wide / 2, 0, -tr), f(wide / 2, 0, -tr), f(wide / 2, 0, tr), f(-wide / 2, 0, tr)]
        b.face(q, mat, mul(treads, 1.0 if k % 2 else 0.94), d=(0, 1, 0))
        lo = [Vector((p.x, p.y - deep, p.z)) for p in q]
        b.face([lo[3], lo[2], q[2], q[3]], mat, risers, away=c)
        b.face([lo[0], lo[3], q[3], q[0]], mat, mul(risers, 0.82), away=c)
        b.face([lo[2], lo[1], q[1], q[2]], mat, mul(risers, 0.82), away=c)


def platform(b, x, y, z, r, n=8, col=CRY_T, side=CRY_S, mat=CRYSTAL, deep=3.0, phase=None):
    ph = math.pi / n if phase is None else phase
    lathe(b, x, y, z, [(r, -deep), (r, 0.0)], n, mat, side, ph, cols=[mul(side, 0.75), side], crease=0.0)
    disc(b, x, y, z, r, n, mat, col, ph)


def crystal_stair(b):
    """The stair of crystal. On the seaward spur it climbs in six lozenges: from each landing two flights part and
    come together again at the next, a light of crystal at every turning, a lawn within; then through the gate and on
    through the city, a straight flight up each terrace wall to the court."""
    d = (STAIR_Z1 - GATE_Z) / TIERS
    out, fw = SPUR_HW - 5.5, 5.4
    for t in range(TIERS):
        za = GATE_Z + d * t
        zm, zb = za + d / 2, za + d
        ya, ym, yb = spur_y(za) + 1.0, spur_y(zm) + 1.0, spur_y(zb) + 1.0
        platform(b, 0, ya, za, 6.2 if t else 7.0)
        for s in (-1, 1):
            flight(b, (s * 4.4, ya, za + 2.6), (s * (out - 2.2), ym, zm - 2.6), fw, 7)
            flight(b, (s * (out - 2.2), ym, zm + 2.6), (s * 4.4, yb, zb - 2.6), fw, 7)
            platform(b, s * out, ym, zm, 4.6, n=6)
            crystal_obelisk(b, s * (out + 2.6), ym - 0.5, zm, 9.5)
        if t:
            crystal_obelisk(b, 0, ya, za, 7.0, r=1.3)
        # within the lozenge: a bed of flowers about a white tree, or a basin
        if t % 2 == 0:
            fountain(b, 0, ym + 0.2, zm, 3.4)
        else:
            lathe(b, 0, ym, zm, [(5.2, -2.0), (5.2, 1.0), (4.6, 1.0)], 8, MARBLE, W0, crease=0.3)
            disc(b, 0, ym + 0.9, zm, 4.6, 8, PAINT, GARDEN)
            tree(b, 0, ym + 0.9, zm, 11.0, 4.2, blossom=1.0)
    y = spur_y(STAIR_Z1) + 1.0
    platform(b, 0, y, STAIR_Z1, 9.0, n=10)
    for s in (-1, 1):
        crystal_obelisk(b, s * 10.5, y - 0.5, STAIR_Z1 + 1.0, 15.0, r=2.1)
    for i in range(len(LV) - 1):                                              # through the city
        zt = LV[i + 1][2] + rim_r(i + 1, SEA)
        yt, yb = LV[i + 1][1], LV[i][1]
        st = stair_run(zt - 0.4, yt, zt + (yt - yb) / 0.66, yb, 10)
        hw = 5.4 if i < 3 else 6.2
        crystal_steps(b, st, hw, floor=yb - 0.4)
        for s in (-1, 1):
            crystal_obelisk(b, s * (hw + 2.4), yb, st[-1][1] + 0.6, 8.0, r=1.2)


def lesser_stairs(b):
    """Twin flights of marble laid along each terrace wall, meeting at a landing where the parapet opens."""
    wide, n = 3.6, 6
    for ax in AXES:
        for i in range(1, len(LV)):
            y0, y1 = LV[i - 1][1], LV[i][1]
            R = rim_r(i, ax)
            half = 3.0 / R                                                     # the landing's half-width, as a bearing
            run = (y1 - y0) / 0.72 / R
            fm = rim_frame(i, ax, 0.0)
            obox(b, fm, -3.0, 3.0, y0 - 0.4, y1, 0.0, wide, MARBLE, W0, sides=(False, True, True, True))
            for s in (-1, 1):
                for k in range(n):
                    a0 = ax + s * (half + run * (n - k) / n)
                    a1 = ax + s * (half + run * (n - k - 1) / n)
                    y = y0 + (y1 - y0) * (k + 1) / n
                    f0, f1 = rim_frame(i, a0, 0.0), rim_frame(i, a1, 0.0)
                    q = [f0(0, 0, 0.1), f1(0, 0, 0.1), f1(0, 0, wide), f0(0, 0, wide)]
                    b.face([(p.x, y, p.z) for p in q], MARBLE, mul(PAVE2, 1.08), d=(0, 1, 0))
                    b.face([(q[0].x, y - (y1 - y0) / n, q[0].z), (q[3].x, y - (y1 - y0) / n, q[3].z), (q[3].x, y, q[3].z), (q[0].x, y, q[0].z)], MARBLE, mul(W0, 0.96),
                           d=f0.X * (-s))
                    b.face([(q[3].x, y0 - 0.4, q[3].z), (q[2].x, y0 - 0.4, q[2].z), (q[2].x, y + 1.0, q[2].z), (q[3].x, y + 1.0, q[3].z)], MARBLE, W0, d=fm.Z)
                    b.face([(q[3].x, y, q[3].z), (q[2].x, y, q[2].z), (q[2].x, y + 1.0, q[2].z), (q[3].x, y + 1.0, q[3].z)], MARBLE, mul(W1, 0.95), d=-fm.Z)


def gate(b, i, a, half, h_arch, h_top, deep=5.0, towers=(5.0, 44.0), roof=None, lit=0.7):
    """A gate standing on a rim: two slender towers, a high pointed arch sprung between them, a gable over it."""
    y0 = LV[i][1]
    f = rim_frame(i, a, y0)
    tr, th = towers
    roof = roof or ROOFS[0]
    for s in (-1, 1):
        p = f(s * (half + tr * 0.9), 0, -deep * 0.3)
        tower(b, p.x, p.z, y0, tr, th, n=10, roof=roof, base=-30.0, tip=(LAMP_S, GLOW), lit=lit)
    ys, n = h_arch * 0.5, 4
    span = 2 * half
    rise = h_arch - ys
    fr = 0.25 + (rise / span) ** 2
    arcp = [(0.5 * m / n, ys + span * math.sqrt(max(0.0, fr * fr - (fr - 0.5 * m / n) ** 2))) for m in range(n + 1)]
    for w, sg in ((0.0, 1), (-deep, -1)):
        for side_ in (0, 1):
            def P2(s, y):
                return f((s if side_ == 0 else 1 - s) * span - half, y, w)
            corner = P2(0.0, h_top)
            b.face([corner, P2(0.0, ys), P2(*arcp[0])], MARBLE, W0, d=f.Z * sg)
            for m in range(n):
                b.face([corner, P2(*arcp[m]), P2(*arcp[m + 1])], MARBLE, W0, d=f.Z * sg)
            b.face([corner, P2(*arcp[n]), P2(0.5, h_top)], MARBLE, W0, d=f.Z * sg)
        b.face([f(-half, h_top, w), f(half, h_top, w), f(0, h_top + half * 0.55, w)], MARBLE, W0, d=f.Z * sg)   # the gable
    for side_ in (0, 1):                                                       # the arch's soffit
        for m in range(n):
            s0, yA = arcp[m]
            s1, yB = arcp[m + 1]
            u0 = (s0 if side_ == 0 else 1 - s0) * span - half
            u1 = (s1 if side_ == 0 else 1 - s1) * span - half
            b.face([f(u0, yA, 0), f(u1, yB, 0), f(u1, yB, -deep), f(u0, yA, -deep)], MARBLE, mul(W1, 0.86), d=(0, -1, 0))
    for s in (-1, 1):                                                          # its roof, two slopes of slate
        b.face([f(s * (half + 0.8), h_top - 0.3, 0.6), f(0, h_top + half * 0.55 + 0.4, 0.6), f(0, h_top + half * 0.55 + 0.4, -deep - 0.6), f(s * (half + 0.8), h_top - 0.3, -deep - 0.6)],
               PAINT, mul(roof, 1.0 if s > 0 else 0.9), d=(s * 0.5, 1, 0))
    lancet(b, lambda s, y, o: f(s, y, o), 0, h_arch + 1.2, half * 0.5, (h_top - h_arch) * 0.8 + half * 0.2, LIT, 0.15)
    return f


# ---------------------------------------------------------------- houses, halls, the Mindon
DOOR = (0.2, 0.14, 0.1)
GOLD_DOOR = (0.55, 0.36, 0.1)


def pier(b, at, s, y0, y1, w=1.4, d=1.5, col=W0):
    """A buttress against a wall, its head sloped back into it."""
    c = at(s, (y0 + y1) / 2, -1.0)
    b.face([at(s - w / 2, y0, d), at(s + w / 2, y0, d), at(s + w / 2, y1, d), at(s - w / 2, y1, d)], MARBLE, col, away=c)
    for sg in (-1, 1):
        b.face([at(s + sg * w / 2, y0, 0), at(s + sg * w / 2, y0, d), at(s + sg * w / 2, y1, d), at(s + sg * w / 2, y1 + d * 0.9, 0)], MARBLE, mul(col, 0.95), away=c)
    b.face([at(s - w / 2, y1, d), at(s + w / 2, y1, d), at(s + w / 2, y1 + d * 0.9, 0), at(s - w / 2, y1 + d * 0.9, 0)], MARBLE, mul(col, 1.04), d=(0, 1, 0))


def windows(b, f, W, D, H, lit=0.5, door=True, sides=(1.0, 0.6, 0.7, 0.7), n_arc=1, y0=0.5):
    """Lancets in the walls of a W x D block H high: two rows where it is tall enough, a door in the front."""
    rng = b.rng
    rows = 2 if H >= 9.5 else 1
    for kk in range(4):
        if rng.random() > sides[kk] and kk:
            continue
        at, L = side(f, kk, W, D)
        n = max(1, int((L - 1.2) / 3.3))
        for r in range(rows):
            for c in range(n):
                s = (c - (n - 1) / 2) * (L - 1.2) / n
                if kk == 0 and r == 0 and c == n // 2 and door:
                    lancet(b, at, s, -0.3, 2.1, 4.4, DOOR, 0.14, n=n_arc)
                    continue
                if rng.random() > 0.85:
                    continue
                hh = min(4.5, (H - 1.2) / rows * 0.7)
                y = y0 + (H - 1.0) * r / rows + ((H - 1.0) / rows - hh) * 0.5
                lancet(b, at, s, y, 1.35, hh, glass(b, lit), 0.12, n=n_arc)


def kiosk(b, x, y, z, r=2.6, h=3.6, col=None, lite=False):
    """A little domed pavilion: slim columns under a cap of pearl (`lite`: the few faces a roof's pavilion needs)."""
    col = col or PEARL[0]
    m, n = (4, 6) if lite else (6, 8)
    for k in range(m):
        px, pz = P(math.tau * (k + 0.5) / m, r * 0.86, x, z)
        lathe(b, px, y, pz, [(0.3, -0.6), (0.24, h)], 3 if lite else 4, MARBLE, W0)
    lathe(b, x, y + h, z, [(r, 0.0), (r, 0.5)], n, MARBLE, W0)
    if not lite:
        disc(b, x, y + h, z, r, n, MARBLE, mul(W1, 0.75), up=False)
    pd = dome_prof(r * 0.92, 0.8, 2 if lite else 3)
    lathe(b, x, y + h + 0.5, z, pd, n, PAINT, col, crease=1.3)
    lathe(b, x, y + h + 0.5 + r * 0.92 * 0.8, z, [(0.0, -0.1), (0.3, 0.5), (0.0, 1.6)], 3 if lite else 4, PAINT, GILT)


def block(b, f, W, D, H, wc, rc, kind, door=True, lit=0.5):
    """One body of a house: white walls on a plinth, lancets, and by `kind` a low hipped roof of silver-blue slate
    ("hip"), a gable to the street ("gable"), a flat roof within a parapet with a pavilion or a tree on it ("flat"),
    a dome of pearl on it ("dome"), or a smaller storey set back on it ("upper")."""
    rng = b.rng
    yaw = yaw_of(f)
    obox(b, f, -W / 2, W / 2, -4.0, H, -D / 2, D / 2, MARBLE, wc, top=False)
    if kind == "hip":
        band(b, f, W, D, H - 0.7, H, 0.45, MARBLE, mul(wc, 1.04), under=False)
        hip_roof(b, f, W, D, H, rng.uniform(25, 33), rc, over=0.9)
    elif kind == "gable":
        band(b, f, W, D, H - 0.7, H, 0.45, MARBLE, mul(wc, 1.04), under=False)
        ry = gable_roof(b, f, W, D, H, rng.uniform(44, 50), rc, wc)
        at, _L = side(f, 0, W, D)
        lancet(b, at, 0, H + 0.8, 1.6, min(4.2, (ry - H) * 0.55), glass(b), 0.12, n=1)
    else:
        parapet(b, f, W, D, H - 0.5, H + 1.0, 0.5, mul(wc, 1.03), floor=mul(PAVE2, 0.95))
        yt = H - 0.05
        if kind == "dome":
            r = min(W, D) * 0.36
            c = f(0, yt, 0)
            ph = yaw + math.pi / 8
            lathe(b, c.x, c.y, c.z, [(r * 1.08, 0.0), (r * 1.08, 1.4), (r, 1.4)], 8, MARBLE, wc, ph, crease=0.3)
            dc = rng.choice(PEARL)
            pd = dome_prof(r, 0.9, 4)
            lathe(b, c.x, c.y + 1.4, c.z, pd, 8, PAINT, dc, ph, crease=1.3, cols=[mul(dc, 0.86 + 0.05 * k_) for k_ in range(len(pd))])
            lathe(b, c.x, c.y + 1.3 + r * 0.9, c.z, [(0.0, 0.0), (0.32, 0.5), (0.0, 1.9)], 4, PAINT, GILT)
        elif kind == "upper":
            s = rng.choice((-1, 1))
            g = Frame(*f(s * W * 0.14, yt, -D * 0.12), yaw)
            block(b, g, W * 0.6, D * 0.62, max(4.2, H * 0.46), wc, rc, "hip", door=False, lit=lit)
        else:
            k = rng.random()
            p = f(rng.uniform(-0.18, 0.18) * W, yt + 0.45, rng.uniform(-0.15, 0.15) * D)
            if k < 0.4:
                kiosk(b, p.x, p.y, p.z, min(W, D) * 0.24, 3.2, rng.choice(PEARL), lite=True)
            elif k < 0.78:
                tree(b, p.x, p.y, p.z, 6.5, 2.4, blossom=0.5)
    windows(b, f, W, D, H, lit=lit, door=door)


def villa(b, f, W, D, H, S=None):
    """A house of the Noldor on its plot: one body, or a high one and a lower wing with a terrace on its roof; now
    and then a loggia before the door, or a turret at a corner."""
    rng = b.rng
    k = rng.random()
    kind = "hip" if k < 0.42 else "flat" if k < 0.62 else "upper" if k < 0.76 else "dome" if k < 0.87 else "gable"
    wc = mul(W0, rng.uniform(0.96, 1.02))
    rc = mul(rng.choice(ROOFS), rng.uniform(0.92, 1.08))
    yaw = yaw_of(f)
    if W > 11.5 and rng.random() < 0.4:
        s = rng.choice((-1, 1))
        Ww = W * rng.uniform(0.34, 0.42)
        Wm = W - Ww
        block(b, Frame(*f(s * Wm / 2, 0, -D * 0.04), yaw), Ww, D * 0.9, H * rng.uniform(0.5, 0.64), wc, rc, "flat", door=False)
        f = Frame(*f(-s * Ww / 2, 0, 0), yaw)
        W = Wm
    block(b, f, W, D, H, wc, rc, kind)
    if kind == "hip" and W > 10.5 and rng.random() < 0.3:
        colonnade(b, Frame(*f(0, 0, D / 2 + 2.4), yaw), W * 0.82, 4.4, 4, r=0.5, deep=2.4, roof=mul(rc, 1.05), simple=True)
    if rng.random() < 0.08:
        p = f(rng.choice((-1, 1)) * (W / 2 - 0.4), 0, D / 2 - 0.4)
        tower(b, p.x, p.z, p.y, 2.1, H + 7.0, n=8, roof=rc, base=-5.0, kind="plain", spire_k=4.6)


def great_house(b, f, W, D, H, turret=True):
    """A house of the princes: a broad front between two end pavilions, a loggia along it, a tower at its back."""
    rng = b.rng
    wc, rc = W0, mul(rng.choice(ROOFS[:3]), 1.0)
    yaw = yaw_of(f)
    obox(b, f, -W / 2, W / 2, -5.0, H, -D / 2, D / 2, MARBLE, wc, top=False)
    band(b, f, W, D, H - 0.7, H, 0.5, MARBLE, mul(wc, 1.04))
    hip_roof(b, f, W, D, H, 36, rc)
    windows(b, f, W, D, H, lit=0.7, n_arc=2)
    for s in (-1, 1):
        e = Frame(*f(s * (W / 2 - 3.2), 0, 1.4), yaw)
        obox(b, e, -3.8, 3.8, -5.0, H + 2.6, -D / 2 - 0.6, D / 2 + 0.6, MARBLE, mul(wc, 1.01), top=False)
        band(b, e, 7.6, D + 1.2, H + 1.9, H + 2.6, 0.45, MARBLE, mul(wc, 1.04))
        hip_roof(b, e, 7.6, D + 1.2, H + 2.6, 46, rc)
        at, _L = side(e, 0, 7.6, D + 1.2)
        lancet(b, at, 0, H * 0.45, 2.0, H * 0.5, glass(b, 0.8), 0.12, n=2)
    colonnade(b, Frame(*f(0, 0, D / 2 + 2.8), yaw), W - 9.5, 5.0, 5, r=0.55, deep=2.8, roof=mul(rc, 1.06), simple=True)
    if turret:
        p = f(rng.choice((-1, 1)) * W * 0.2, 0, -D / 2 - 2.0)
        tower(b, p.x, p.z, p.y, 2.9, H + 15.0, n=8, roof=rc, base=-5.0, kind="dome")


def hall(b, f, W, D, H, roof=None, fleche=True, lit=0.75):
    """A hall of the loremasters: a long nave under a steep roof, buttressed, tall lancets between the buttresses, a
    great window and a door in its gable, a flèche on the ridge."""
    wc, rc = W0, roof or ROOFS[2]
    obox(b, f, -W / 2, W / 2, -5.0, H, -D / 2, D / 2, MARBLE, wc, top=False)
    ry = gable_roof(b, f, W, D, H, 56, rc, wc, over=0.8)
    n = max(3, int(D / 6.5))
    for kk in (2, 3):
        at, L = side(f, kk, W, D)
        for i in range(n + 1):
            pier(b, at, (i - n / 2) * (L - 1.4) / n, -5.0, H * 0.82)
        for i in range(n):
            lancet(b, at, (i - (n - 1) / 2) * (L - 1.4) / n, H * 0.2, 2.3, H * 0.64, glass(b, lit), 0.12)
    for kk in (0, 1):
        at, L = side(f, kk, W, D)
        if kk == 0:
            lancet(b, at, 0, -0.3, W * 0.28, H * 0.5, DOOR, 0.16)
        lancet(b, at, 0, H * 0.6, W * 0.36, (ry - H) * 0.55 + H * 0.36, LIT, 0.14, n=3)
        for s in (-1, 1):
            pier(b, at, s * (W / 2 - 0.7), -5.0, H * 0.9)
    if fleche:
        q = f(0, ry, 0)
        lathe(b, q.x, q.y - 1.0, q.z, [(W * 0.09, 0.0), (W * 0.09, 3.4)], 6, MARBLE, wc)
        spire(b, q.x, q.y + 2.4, q.z, W * 0.1, W * 0.62, rc, 6, tip=(GILT, PAINT))
    return ry


def rotunda(b, x, z, y0, r, h, n=12, dome_col=None, lit=0.7, base=-5.0):
    """A round hall under a dome of pearl: a drum of lancets on a spreading foot, a cornice, the dome, a lantern."""
    rng = b.rng
    ph = rng.uniform(0, 1.0)
    wc = W0
    lathe(b, x, y0, z, [(r * 1.12, base), (r * 1.12, 1.2), (r, 1.7), (r, h - 1.3), (r * 1.1, h - 0.5), (r * 1.1, h)], n, MARBLE, wc, ph, crease=0.5)
    ap = math.cos(math.pi / n)
    for k in range(0, n, 2):
        a = ph + math.tau * (k + 0.5) / n
        px, pz = P(a, r * ap, x, z)
        fr = Frame(px, y0, pz, a)
        lancet(b, lambda s, y, o, fr=fr: fr(s, y, o), 0, h * 0.2, r * 0.27, h * 0.58, glass(b, lit), 0.14)
    disc(b, x, y0 + h, z, r * 1.1, n, MARBLE, mul(wc, 1.03), ph)
    dc = dome_col or rng.choice(PEARL)
    prof = dome_prof(r * 0.95, 0.92, 5, r_top=r * 0.15)
    lathe(b, x, y0 + h, z, prof, n, PAINT, dc, ph, crease=1.3, cols=[mul(dc, 0.86 + 0.05 * k_) for k_ in range(len(prof))])
    yl = y0 + h + r * 0.95 * 0.92
    lathe(b, x, yl, z, [(r * 0.17, -0.4), (r * 0.17, r * 0.3), (r * 0.23, r * 0.36)], 6, MARBLE, wc, ph)
    spire(b, x, yl + r * 0.36, z, r * 0.2, r * 0.75, SILVER, 6, tip=(GILT, PAINT), phase=ph)
    return yl + r * 1.1


def banner(b, x, y, z, h, w, col, yaw=0.6, band_=LAMP_G):
    """A long banner on a white staff, a band of another colour along its head."""
    lathe(b, x, y, z, [(0.32, 0.0), (0.22, h)], 4, MARBLE, W0)
    f = Frame(x, 0, z, yaw)
    fh = w * 0.6
    a0, a1 = f(0, y + h, 0.3), f(0, y + h - fh * 0.3, 0.3)
    e0, e1 = f(1.0, y + h - 0.06 * w, 0.3 + w), f(1.0, y + h - fh * 0.3 - 0.05 * w, 0.3 + w)
    c1, g1 = f(0, y + h - fh, 0.3), f(1.4, y + h - fh - 0.03 * w, 0.3 + w * 0.94)
    for q, c in (([a0, e0, e1, a1], band_), ([a1, e1, g1, c1], col)):
        b.face(q, PAINT, c)
        b.face(q[::-1], PAINT, mul(c, 0.78))


def mindon(b, x, z, y0):
    """The Mindon Eldaliéva, the Tower of Ingwë (Silm ch. 5): the highest tower of Tirion, a white shaft in three
    lessening stages on a stepped foot held by eight buttresses, ribbed from stage to stage, a gallery at each; at its
    head, within a ring of slender pillars under a needle of silver, the great silver lamp that shone far out into the
    mists of the sea. Returns the lamp's height and its radius."""
    n = 16
    w = mul(W0, 1.03)
    lathe(b, x, y0, z, [(18.5, -4.0), (18.5, 1.6), (16.4, 1.6), (16.4, 3.2), (14.4, 3.2), (14.4, 4.8), (12.6, 4.8)], n, MARBLE, w, crease=0.3,
          cols=[mul(PAVE2, 0.95)] * 2 + [PAVE2] * 2 + [mul(PAVE2, 1.05)] * 2 + [w])
    for k in range(8):                                                       # the buttresses: fins sweeping up into the shaft
        f = Frame(x, y0, z, math.tau * (k + 0.5) / 8)
        ri, ro, yb, yt, hw = 9.9, 17.2, 4.8, 46.0, 0.9
        prof = [(ro, yb), (ro - 0.8, yb + 9.0), (ri + 3.0, yb + 22.0), (ri + 1.0, yt - 7.0), (ri - 0.8, yt)]
        for (r0, h0), (r1, h1) in zip(prof[:-1], prof[1:]):
            b.face([f(-hw, h0, r0), f(hw, h0, r0), f(hw, h1, r1), f(-hw, h1, r1)], MARBLE, mul(w, 1.02), d=f.Z + Vector((0, 0.4, 0)))
            for s in (-1, 1):
                b.face([f(s * hw, h0, ri - 2.2), f(s * hw, h0, r0), f(s * hw, h1, r1), f(s * hw, h1, ri - 2.2)], MARBLE, mul(w, 0.96), d=f.X * s)
    y = y0 + 4.8
    ap = math.cos(math.pi / n)
    for st, (ra, rb, h) in enumerate(((10.4, 8.6, 60.0), (7.7, 6.4, 46.0), (5.6, 4.6, 34.0))):
        rm = ra + (rb - ra) * 0.42                                               # (a little entasis)
        rc = rb * 1.3
        lathe(b, x, y, z, [(ra * 1.06, 0.0), (ra, 2.2), (rm, h * 0.5), (rb, h - rb * 0.9), (rc, h - 0.9), (rc, h + 0.2)], n, MARBLE, w,
              cols=[mul(w, 0.95), mul(w, 0.97), w, mul(w, 1.02), mul(w, 1.03), mul(w, 1.05)])
        if st < 2:                                                             # ribs up the stage, on its corners
            for k in range(8):
                fr = Frame(x, y, z, math.tau * k / 8)
                r0r, r1r, y0r, y1r, hw = ra + 0.45, rb + 0.45, 2.2, h - rb * 0.9, 0.55
                b.face([fr(-hw, y0r, r0r), fr(hw, y0r, r0r), fr(hw, y1r, r1r), fr(-hw, y1r, r1r)], MARBLE, mul(w, 1.05), d=fr.Z)
                for s in (-1, 1):
                    b.face([fr(s * hw, y0r, r0r - 1.3), fr(s * hw, y0r, r0r), fr(s * hw, y1r, r1r), fr(s * hw, y1r, r1r - 1.3)], MARBLE, mul(w, 0.93), d=fr.X * s)
        rows = (5, 4, 3)[st]
        for j in range(rows):
            for k in range(4):
                a = math.tau * (round(n * (k / 4 + j * 0.125 + st * 0.06)) + 0.5) / n
                yy = y + 5.0 + (h - 14.0 - rb) * j / max(1, rows - 1)
                rr = (ra + (rb - ra) * (yy - y) / h + 0.14) * ap
                px, pz = P(a, rr, x, z)
                fr = Frame(px, yy, pz, a)
                lancet(b, lambda s, v, o, fr=fr: fr(s, v, o), 0, 0, max(1.3, ra * 0.2), max(4.0, ra * 0.62), glass(b, 0.7), 0.16)
        y += h + 0.2
        ring(b, x, y, z, rc, rc - 0.7, 1.3, n, 0.0, w)
    # the lamp's house: a ring of pillars, the lamp within, a needle of silver and a star on its point
    R, hl = 5.2, 11.5
    lathe(b, x, y, z, [(3.2, 0.0), (3.2, 1.6), (2.0, 2.2)], 8, MARBLE, w, crease=0.3)
    for k in range(8):
        px, pz = P(math.tau * k / 8, R, x, z)
        lathe(b, px, y, pz, [(0.62, 0.0), (0.42, 1.2), (0.36, hl - 0.8), (0.6, hl)], 5, MARBLE, w)
    yl = y + 2.2 + 4.6
    lr = 4.0
    lathe(b, x, yl, z, [(0.0, -lr), (lr * 0.72, -lr * 0.66), (lr, 0.0), (lr * 0.72, lr * 0.66), (0.0, lr)], 10, GLOW, LAMP_S, crease=2.0)
    yc = y + hl
    lathe(b, x, yc, z, [(R + 1.3, 0.0), (R + 1.3, 1.0), (R + 0.6, 1.4)], n, MARBLE, w, crease=0.3)
    disc(b, x, yc, z, R + 1.3, n, MARBLE, mul(W1, 0.9), 0.0, up=False)
    needle(b, x, yc + 1.4, z, (R + 0.7) / 1.14, 26.0, SILVER, n, tip=(LAMP_S, GLOW))
    return yl, lr


def palace(b, f):
    """The house of Finwë on the great court (Silm ch. 7: 'the door of the king's house'): a long range between two
    domed pavilions, its midst standing forward under a gable with doors of gold behind a porch of pillars; the
    King's tower at its back."""
    yaw = yaw_of(f)
    W, D, H = 38.0, 12.0, 13.5
    rc = ROOFS[0]
    obox(b, f, -W / 2, W / 2, -5.0, H, -D / 2, D / 2, MARBLE, W0, top=False)
    band(b, f, W, D, H - 0.7, H, 0.5, MARBLE, mul(W0, 1.04))
    hip_roof(b, f, W, D, H, 36, rc)
    windows(b, f, W, D, H, lit=0.85, door=False, n_arc=2)
    g = Frame(*f(0, 0, D / 2 + 2.6), yaw)
    PW, PD, PH = 12.5, 8.0, 18.0
    obox(b, g, -PW / 2, PW / 2, -5.0, PH, -PD / 2, PD / 2, MARBLE, mul(W0, 1.02), top=False)
    band(b, g, PW, PD, PH - 0.8, PH, 0.5, MARBLE, mul(W0, 1.05))
    ry = gable_roof(b, g, PW, PD, PH, 42, rc, W0)
    at, _L = side(g, 0, PW, PD)
    HW = 19.0                                                                # the hall of the king in its midst, under the great dome
    hf = Frame(*f(0, 0, -0.5), yaw)
    obox(b, hf, -HW / 2, HW / 2, -5.0, H + 2.2, -HW / 2, HW / 2, MARBLE, mul(W0, 1.01), top=True)
    band(b, hf, HW, HW, H + 1.4, H + 2.2, 0.5, MARBLE, mul(W0, 1.05))
    for kk in (1, 2, 3):
        at_h, L_h = side(hf, kk, HW, HW)
        for s_ in (-1, 0, 1):
            lancet(b, at_h, s_ * 5.2, H * 0.3, 2.0, H * 0.62, LIT, 0.14)
    c = f(0, H + 2.2, -0.5)
    dr, da = 8.4, 0.26
    lathe(b, c.x, c.y, c.z, [(dr, -0.2), (dr, 4.4), (dr + 0.6, 5.0), (dr + 0.6, 5.7)], 12, MARBLE, mul(W0, 1.03), da, crease=0.4)
    for k in range(12):
        a = da + math.tau * (k + 0.5) / 12
        px, pz = P(a, dr * math.cos(math.pi / 12), c.x, c.z)
        fr = Frame(px, c.y, pz, a)
        lancet(b, lambda s, v, o, fr=fr: fr(s, v, o), 0, 0.6, 1.7, 3.2, LIT, 0.14)
    prof = dome_prof(dr + 0.3, 0.98, 6, r_top=1.1)
    lathe(b, c.x, c.y + 5.7, c.z, prof, 12, MARBLE, PEARL[1], da, crease=1.3, cols=[mul(PEARL[1], 0.9 + 0.035 * k) for k in range(len(prof))])
    yd = c.y + 5.7 + (dr + 0.3) * 0.98
    lathe(b, c.x, yd, c.z, [(1.3, -0.5), (1.3, 2.2), (1.7, 2.6)], 6, MARBLE, W0, da)
    spire(b, c.x, yd + 2.6, c.z, 1.5, 7.5, GILT, 6, tip=(LAMP_G, GLOW), phase=da)
    lancet(b, at, 0, -0.2, 4.4, 9.6, GOLD_DOOR, 0.16, n=3)
    lancet(b, at, 0, 11.4, 3.0, 5.6, LIT, 0.14, n=3)
    for s in (-1, 1):
        lancet(b, at, s * 4.3, 2.0, 1.5, 6.0, LIT, 0.14)
    colonnade(b, Frame(*g(0, 0, PD / 2 + 3.4), yaw), PW + 2.5, 9.0, 4, r=0.85, deep=3.4)
    for k in range(3):                                                       # the steps before the porch
        obox(b, g, -PW / 2 - 3.0 - k * 1.0, PW / 2 + 3.0 + k * 1.0, -2.0, 1.2 - 0.4 * k, PD / 2, PD / 2 + 5.4 + 1.1 * k, MARBLE, mul(PAVE2, 1.08))
    for s in (-1, 1):
        e = Frame(*f(s * (W / 2 - 3.6), 0, 1.0), yaw)
        obox(b, e, -4.6, 4.6, -5.0, H + 3.0, -D / 2 - 1.0, D / 2 + 1.0, MARBLE, mul(W0, 1.01), top=False)
        band(b, e, 9.2, D + 2.0, H + 2.2, H + 3.0, 0.5, MARBLE, mul(W0, 1.05))
        c = e(0, H + 3.0, 0)
        prof = dome_prof(4.3, 0.95, 4, r_top=0.6)
        lathe(b, c.x, c.y, c.z, prof, 10, PAINT, PEARL[0], crease=1.3, cols=[mul(PEARL[0], 0.86 + 0.05 * k) for k in range(len(prof))])
        lathe(b, c.x, c.y + 4.3 * 0.95, c.z, [(0.0, -0.2), (0.55, 0.8), (0.0, 3.2)], 4, PAINT, GILT)
        at2, _L = side(e, 0, 9.2, D + 2.0)
        lancet(b, at2, 0, H * 0.4, 2.2, H * 0.6, LIT, 0.14)
    p = f(-W / 2 + 7.0, 0, -D / 2 - 5.2)
    top = tower(b, p.x, p.z, p.y, 4.6, 46.0, n=12, roof=rc, tip=(LAMP_G, GLOW), lit=0.8)
    q = g(0, ry, 0)
    banner(b, q.x, q.y - 0.5, q.z, 9.0, 6.0, (0.14, 0.22, 0.5), yaw + 0.7)
    return top


# ---------------------------------------------------------------- the city
def _mid(i, a, t=0.51):
    """A point of terrace i at the bearing a, `t` of the way from the next rim's wall out to its own rim."""
    p, q = rim_pt(i + 1, a), rim_pt(i, a)
    return p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t


def west_road(b):
    """The road to Valmar: out of the west gate, down along the city wall and across the hill's side in two long
    traverses, borne on a white wall with a parapet on its outer edge; a round standing where it turns, lamps along
    it. Returns points along its midst, [(x, z)]."""
    w, par = 7.0, 1.1
    A1, A2 = 0.86, 0.1                                                         # (bearings from the gate: out to the turn, and back)
    y_top = LV[0][1] - 0.4
    sweep = A1 + (A1 - A2)
    n = 110
    raw = []
    for i in range(n + 1):
        t = i / n
        s = t * sweep
        a = WEST + (s if s <= A1 else 2 * A1 - s)
        y = y_top - (y_top - 1.8) * t ** 0.9

        def over(r, a=a, y=y):                                                 # is the hill above the road's inner edge here?
            return hill((r - w / 2) * math.sin(a), (r - w / 2) * math.cos(a)) > y - 0.8
        r = rim_r(0, a) + 0.5 + w / 2
        if over(r):
            hi = foot_r(a) + 40.0
            while r < hi and over(r):
                r += 2.0
            lo, hi = r - 2.0, r
            for _ in range(8):
                m = (lo + hi) / 2
                if over(m):
                    lo = m
                else:
                    hi = m
            r = hi + 0.5
        raw.append([a, r, y])
    for _ in range(2):
        rs = [p[1] for p in raw]
        for i in range(1, n):
            raw[i][1] = max(rs[i], (rs[i - 1] + 2 * rs[i] + rs[i + 1]) / 4)

    def pt(a, r):
        return r * math.sin(a), r * math.cos(a)
    mid = []
    for i in range(n):
        (a0, r0, y0), (a1, r1, y1) = raw[i], raw[i + 1]
        i0, o0, i1, o1 = pt(a0, r0 - w / 2), pt(a0, r0 + w / 2), pt(a1, r1 - w / 2), pt(a1, r1 + w / 2)
        c = ((i0[0] + o1[0]) / 2, y0, (i0[1] + o1[1]) / 2)
        b.face([(i0[0], y0, i0[1]), (o0[0], y0, o0[1]), (o1[0], y1, o1[1]), (i1[0], y1, i1[1])], MARBLE, mul(PAVE2, 1.0 if i % 2 else 0.95), d=(0, 1, 0))
        g0, g1 = hill(*o0) - 3.0, hill(*o1) - 3.0
        b.face([(o0[0], g0, o0[1]), (o1[0], g1, o1[1]), (o1[0], y1 + par, o1[1]), (o0[0], y0 + par, o0[1])], MARBLE, away=c,
               cols=[mul(W0, 0.9), mul(W0, 0.9), W0, W0])
        p0, p1 = pt(a0, r0 + w / 2 - 0.6), pt(a1, r1 + w / 2 - 0.6)
        b.face([(o0[0], y0 + par, o0[1]), (o1[0], y1 + par, o1[1]), (p1[0], y1 + par, p1[1]), (p0[0], y0 + par, p0[1])], MARBLE, mul(W0, 1.05), d=(0, 1, 0))
        b.face([(p0[0], y0, p0[1]), (p1[0], y1, p1[1]), (p1[0], y1 + par, p1[1]), (p0[0], y0 + par, p0[1])], MARBLE, mul(W1, 0.95), to=c)
        h0, h1 = hill(*i0), hill(*i1)
        if min(h0, h1) < min(y0, y1) - 1.5:                                    # (the ramp along the city wall stands free on its inner side too)
            b.face([(i0[0], h0 - 3.0, i0[1]), (i1[0], h1 - 3.0, i1[1]), (i1[0], y1, i1[1]), (i0[0], y0, i0[1])], MARBLE, mul(W0, 0.92), away=c)
        mid.append(((i0[0] + o0[0]) / 2, (i0[1] + o0[1]) / 2))
        if i % 9 == 4:
            lamp(b, p0[0], y0 + par, p0[1], 5.0, 1.0)
    a, r, y = raw[round(n * A1 / sweep)]                                       # the turn: a round standing, a pavilion on it
    cx, cz = pt(a + 0.035, r + 1.0)
    lathe(b, cx, 0.0, cz, [(9.0, hill(cx, cz) - 12.0), (9.0, y - 0.05)], 14, MARBLE, W0, crease=0.3, cols=[mul(W0, 0.88), W0])
    disc(b, cx, y - 0.05, cz, 9.0, 14, MARBLE, PAVE2)
    lathe(b, cx, y - 0.05, cz, [(9.0, 0.0), (9.0, par), (8.3, par), (8.3, 0.0)], 14, MARBLE, W0, a - math.pi / 2 + 0.75, crease=0.3, k1=9)
    kiosk(b, cx, y, cz, 3.2, 4.4)
    mid.append((cx, cz))
    a, r, y = raw[-1]
    for s in (-1, 1):
        px, pz = pt(a, r + s * (w / 2 + 1.5))
        crystal_obelisk(b, px, ground(px, pz), pz, 9.0, r=1.3)
    return mid


def shadowmere(b, plots):
    """The Shadowmere (FR II-1): a mere at the hill's foot where its shadow falls, a green bank about it and a quay of
    white stone on the hill's side, a pavilion and lights of crystal there; trees lean over it, and streaks of light
    lie on it (the lamplit towers, mirrored)."""
    rng = b.rng
    cx, cz = P(MERE_A, MERE_R)
    y = LIFT + 0.9
    ra, rb, n = 46.0, 22.0, 24
    f = Frame(cx, 0, cz, MERE_A)

    def shore(k):
        out = []
        for j in range(n):
            t = math.tau * j / n
            out.append(f(k * ra * (1 + 0.1 * math.sin(3 * t + 1.0)) * math.cos(t), 0, k * rb * (1 + 0.14 * math.sin(2 * t + 0.4)) * math.sin(t)))
        return out
    inner, outer = shore(1.0), shore(1.13)
    b.face([(p.x, y, p.z) for p in inner], PAINT, WATER, d=(0, 1, 0))
    for j in range(n):
        j2 = (j + 1) % n
        a, e, g, h = inner[j], inner[j2], outer[j2], outer[j]
        quay = n * 0.56 < j < n * 0.94                                           # (the side toward the hill)
        mat, col, top = (MARBLE, W0, y + 0.8) if quay else (PAINT, mul(MEADOW, 0.9), y + 0.55)
        b.face([(a.x, top, a.z), (e.x, top, e.z), (g.x, top, g.z), (h.x, top, h.z)], mat, mul(col, 1.0 if j % 2 else 0.95), d=(0, 1, 0))
        b.face([(a.x, y - 0.6, a.z), (e.x, y - 0.6, e.z), (e.x, top, e.z), (a.x, top, a.z)], mat, mul(col, 0.85), to=(cx, y, cz))
        b.face([(h.x, y - 2.5, h.z), (g.x, y - 2.5, g.z), (g.x, top, g.z), (h.x, top, h.z)], mat, col, away=(cx, y, cz))
    for k in (-1, 1):                                                        # lights on the quay, and their like on the water
        p = f(k * ra * 0.5, 0, -rb * 1.02)
        crystal_obelisk(b, p.x, y + 0.8, p.z, 8.0, r=1.2)
    for u, w, L in ((-14, -4, 13), (-3, 2, 17), (9, -3, 12), (19, 3, 9), (-24, 4, 8)):
        q = [f(u - 0.7, 0, w - L / 2), f(u + 0.7, 0, w - L / 2), f(u + 0.45, 0, w + L / 2), f(u - 0.45, 0, w + L / 2)]
        b.face([(p.x, y + 0.06, p.z) for p in q], GLOW, LAMP_S, d=(0, 1, 0))
    p = f(0, 0, -rb * 1.42)
    kiosk(b, p.x, ground(p.x, p.z) + 0.3, p.z, 4.2, 5.2)
    for j in range(11):                                                      # trees about the mere
        t = math.tau * (j + rng.uniform(-0.3, 0.3)) / 11
        if abs(_wrap(t + math.pi / 2)) < 0.75:
            continue
        p = f(1.28 * ra * math.cos(t), 0, 1.5 * rb * math.sin(t))
        if j % 3 == 0:
            cypress(b, p.x, ground(p.x, p.z), p.z, rng.uniform(13, 17))
        else:
            tree(b, p.x, ground(p.x, p.z) - 0.4, p.z, rng.uniform(12, 16), blossom=0.2)
    plots.add(cx, cz, ra * 2.7, rb * 3.2, MERE_A + math.pi / 2)


def tirion():
    import city_kit as K
    import aman_eldar as A
    b = TB(9801)
    rng = b.rng
    count, last = {}, [0]
    del LIGHTS[:]

    def mark(name):
        t = b.tris()
        count[name] = count.get(name, 0) + t - last[0]
        last[0] = t
    hill_mesh(b)
    mark("hill")
    terraces(b)
    for i, bay in enumerate((12.5, 11.0, 10.0, 9.5, 9.0)):
        arcade(b, i, bay=bay, arc_n=2)
    mark("terraces")
    crystal_stair(b)
    lesser_stairs(b)
    mark("stairs")
    gate(b, 0, SEA, STAIR_HW + 1.5, 17.0, 23.0, towers=(4.8, 58.0))
    gate(b, 0, WEST, 6.0, 13.0, 18.0, towers=(3.8, 38.0), roof=ROOFS[1])
    road = west_road(b)
    mark("gates, road")
    plots = K.Plots()
    plots.add(0, 104, 24, 176, 0)                                            # the way of the stair of crystal
    plots.add(0, -174, 18, 34, 0)                                            # within the west gate
    for ax in AXES:
        for i in range(1, len(LV)):
            fm = rim_frame(i, ax, 0.0)
            p = fm(0, 0, -5.0)
            plots.add(p.x, p.z, 9, 9, ax)
            p = fm(0, 0, 4.0)
            plots.add(p.x, p.z, 2 * (LV[i][1] - LV[i - 1][1]) / 0.72 + 8, 6.0, yaw_of(fm) + math.pi / 2)
    # ---- the belvederes: watch-pavilions on the city wall, slim towers on the next, pavilions, fountains
    for i, bs in enumerate(BAST):
        for (a0, reach, _w) in bs:
            y0 = LV[i][1]
            if i == 0:
                x, z = rim_pt(0, a0, -5.6)
                tower(b, x, z, y0, 4.3, rng.uniform(19, 24), n=8, base=-26.0, kind="dome", tip=(LAMP_S, GLOW))
                plots.add(x, z, 12, 12, a0)
            elif i == 1:
                x, z = rim_pt(1, a0, -4.8)
                tower(b, x, z, y0, 3.2, rng.uniform(29, 34), n=8, base=-16.0)
                plots.add(x, z, 10, 10, a0)
            elif i == 2:
                x, z = rim_pt(2, a0, -5.0)
                kiosk(b, x, y0, z, 3.4, 4.6)
                plots.add(x, z, 9, 9, a0)
            else:
                x, z = rim_pt(i, a0, -5.0)
                fountain(b, x, y0, z, 2.6)
                plots.add(x, z, 9, 9, a0)
    # ---- the crown of towers about the court, the houses of the princes between them
    i = 3
    for a, hh, kind in ((0.6, 80, "needle"), (1.28, 56, "dome"), (2.02, 72, "needle"), (2.72, 56, "lamp"), (-2.72, 66, "needle"), (-2.02, 54, "dome"),
                        (-1.28, 76, "needle"), (-0.6, 62, "lamp")):
        x, z = _mid(i, a, 0.56)
        if plots.take(x, z, 11, 11, a):
            tower(b, x, z, LV[i][1], 4.2, hh + rng.uniform(-2, 2), n=12, kind=kind, tip=(LAMP_S, GLOW), lit=0.7, spire_k=5.6)
    for a in (0.95, -0.95, 1.66, -1.66):
        x, z = _mid(i, a, 0.55)
        if plots.take(x, z, 24, 13, a):
            great_house(b, Frame(x, LV[i][1], z, a), 22.0, 10.0, 11.5)
    mark("towers")
    # ---- the terraces' own landmarks
    marks = [
        (0, 0.95, "rotunda", 10.0), (0, -0.95, "rotunda", 10.0), (0, 2.02, "hall", 0), (0, -2.02, "hall", 0),
        (0, 1.38, "square", 0), (0, -1.38, "square", 0), (0, 2.42, "square", 0), (0, -2.42, "square", 0), (0, 2.9, "great", 0), (0, -2.9, "great", 0),
        (0, 0.3, "needle", 34), (0, -0.3, "needle", 34),
        (1, 0.36, "dome", 38), (1, -0.36, "dome", 38), (1, 1.02, "square", 0), (1, -1.02, "square", 0), (1, 1.5, "hall", 0), (1, -1.5, "hall", 0),
        (1, 2.28, "rotunda", 8.5), (1, -2.28, "rotunda", 8.5), (1, 2.85, "lamp", 38), (1, -2.85, "lamp", 38),
        (2, 0.42, "needle", 56), (2, -0.42, "needle", 56), (2, 1.1, "great", 0), (2, -1.1, "great", 0), (2, 1.52, "square", 0), (2, -1.52, "square", 0),
        (2, 2.05, "rotunda", 7.5), (2, -2.05, "rotunda", 7.5), (2, 3.0, "dome", 46), (2, -3.0, "dome", 46),
    ]
    for i, a, kind, v in marks:
        y0 = LV[i][1]
        x, z = _mid(i, a, 0.5)
        mo, mi = margins(i, x, z)
        wide = mo + mi
        if kind in ("needle", "dome", "lamp"):
            x, z = _mid(i, a, 0.3)
            if plots.take(x, z, 10, 10, a):
                tower(b, x, z, y0, 3.4, v + rng.uniform(-2, 2), n=10 if v > 36 else 8, kind=kind, tip=(LAMP_S, GLOW) if v > 36 or kind != "needle" else None)
        elif kind == "rotunda":
            r = min(v, wide * 0.5 - 5.0)
            if r > 5.5 and plots.take(x, z, 2 * r + 4, 2 * r + 4, a):
                rotunda(b, x, z, y0, r, r * 1.15)
        elif kind == "hall":
            D = min(26.0, wide - 12.0)
            if D > 15 and plots.take(x, z, 15, D + 3, a):
                hall(b, Frame(x, y0, z, a), 12.5, D, 13.0)
        elif kind == "great":
            if wide > 28 and plots.take(x, z, 25, 15, a):
                great_house(b, Frame(x, y0, z, a), 22.0, 10.5, 11.0)
        elif kind == "square":
            r = min(11.0, wide * 0.5 - 4.5)
            if r > 6 and plots.take(x, z, 2 * r, 2 * r, a):
                disc(b, x, y0 + 0.25, z, r, 16, MARBLE, mul(W1, 1.04))
                fountain(b, x, y0 + 0.25, z, r * 0.36)
                for j in range(6):
                    px, pz = P(a + math.tau * (j + 0.5) / 6, r * 0.82, x, z)
                    (cypress if j % 2 else tree)(b, px, y0, pz, 9.5)
    mark("landmarks")
    # ---- the streets: houses shoulder to shoulder along each terrace's way
    houses = 0
    for i in range(4):
        y0 = LV[i][1]

        def ok(x, z, i=i):
            mo, mi = margins(i, x, z)
            return mo > 6.3 and mi > 5.6
        pts = [_mid(i, math.tau * k / 96) for k in range(97)]
        houses += K.street(b, pts, None, plots, lambda x, z, y0=y0: y0 + 0.02, width=6.4, W=(9.5, 14.5), D=(8.0, 10.0), H=((7.5, 11.5), (8.5, 13.0), (9.5, 14.5), (11.0, 16.5))[i], ok=ok,
                           miss=0.03, gap=(0.5, 2.6), paving=None, build=villa)
        mark("houses")
        L = sum(math.hypot(q[0] - p[0], q[1] - p[1]) for p, q in zip(pts[:-1], pts[1:]))
        nl = int(L / 26)
        for k in range(nl):                                                  # silver lamps along the way
            a = math.tau * (k + 0.5) / nl
            x, z = _mid(i, a, 0.51 + (0.085 if k % 2 else -0.085) * 42 / max(20.0, sum(margins(i, *_mid(i, a)))))
            if abs(x) > 13 or z < 0:
                lamp(b, x, y0, z, 6.5, 1.1)
        mark("lamps")
    # ---- gardens: trees under the terrace walls and along the walks
    k = 0
    for _ in range(2600):
        if k >= 210:
            break
        i = rng.randrange(4)
        a = rng.uniform(0, math.tau)
        t = rng.choice((rng.uniform(0.03, 0.14), rng.uniform(0.03, 0.14), rng.uniform(0.2, 0.9)))
        x, z = _mid(i, a, t)
        mo, mi = margins(i, x, z)
        if mo < 2.6 or mi < 2.0 or not plots.take(x, z, 5.0, 5.0, 0):
            continue
        if rng.random() < 0.3:
            cypress(b, x, LV[i][1], z, rng.uniform(9, 13))
        else:
            tree(b, x, LV[i][1], z, rng.uniform(7.5, 11), blossom=0.3)
        k += 1
    mark("trees")
    # ---- the crown: the great court, the Mindon, Galathilion beneath it, the house of Finwë
    Y, cz = LV[4][1] + 0.05, LV[4][2]
    mx, mz = 0.0, cz - 21.0
    lamp_y, lamp_r = mindon(b, mx, mz, Y)
    mark("mindon")
    gx, gz = 0.0, cz + 17.0
    lathe(b, gx, Y, gz, [(10.4, -1.0), (10.4, 1.3), (9.2, 1.3), (9.2, 0.9)], 16, MARBLE, W0, crease=0.3)
    disc(b, gx, Y + 0.9, gz, 9.2, 16, PAINT, GARDEN)
    b.leafy = True
    A.great_white_tree(b, gx, Y + 0.9, gz, 30, rng)
    b.leafy = False
    palace(b, Frame(-33.0, Y, cz + 1.0, math.pi / 2))
    hall(b, Frame(35.0, Y, cz - 4.0, -math.pi / 2), 12.0, 24.0, 13.0, roof=ROOFS[1])
    rotunda(b, 30.0, cz + 25.0, Y, 6.5, 8.0, dome_col=PEARL[1])
    for s in (-1, 1):
        fountain(b, s * 15.0, Y, cz + 37.0, 2.8)
        px, pz = s * 9.5, cz + rim_r(4, SEA) - 3.0
        crystal_obelisk(b, px, Y, pz, 10.0, r=1.3)
    for k in range(12):
        a = math.radians(24 + 312 * k / 11)
        x, z = rim_pt(4, a, -2.6)
        if abs(_wrap(a - 4.4)) > 0.5 and abs(_wrap(a - 1.72)) > 0.5:
            lamp(b, x, Y, z, 7.5, 1.3)
    mark("court")
    # ---- the mere, and groves on the hill's green sides
    shadowmere(b, plots)
    hanging_gardens(b, plots)
    mark("gardens")
    for k, (x, z) in enumerate(road[:-1]):                                   # an avenue along the road to Valmar
        if k % 4 != 2:
            continue
        r, a = math.hypot(x, z), math.atan2(x, z)
        for s, off in ((1, 9.0), (-1, 8.0)):
            rr = r + s * off
            if s < 0 and rr < rim_r(0, a) + 9:                               # (no room between the road and the city's wall)
                continue
            px, pz = rr * x / r, rr * z / r
            if any((px - rx) ** 2 + (pz - rz) ** 2 < 49 for rx, rz in road) or not plots.take(px, pz, 4.0, 4.0, 0):
                continue
            if (k // 4 + (s > 0)) % 2:
                cypress(b, px, hill(px, pz) - 0.4, pz, rng.uniform(11.0, 14.5))
            else:
                h = rng.uniform(10.0, 13.0)
                tree(b, px, hill(px, pz) - 0.4, pz, h, h * 0.36, blossom=0.6)
    placed = 0
    for _ in range(9000):
        if placed >= 320:
            break
        a = rng.uniform(0, math.tau)
        r = rng.uniform(rim_r(0, a) + 12, foot_r(a) - 3)
        x, z = r * math.sin(a), r * math.cos(a)
        if (abs(x) < SPUR_HW + 24 and z > 0) or fbm(x, z, 80, 2, 12.0) < (-0.01 if z > -30 else -0.1):   # (thicker on the west, the road's side)
            continue
        if any((x - rx) ** 2 + (z - rz) ** 2 < 144 for rx, rz in road) or not plots.take(x, z, 5.5, 5.5, 0):
            continue
        if placed % 21 == 20:
            rock(b, x, z, rng.uniform(2.4, 4.4))
            placed += 1
            continue
        h = rng.uniform(10.5, 17.5)
        tree(b, x, hill(x, z) - 0.4, z, h, h * 0.36, blossom=0.22)
        placed += 1
    for t in range(TIERS):                                                   # cypresses by the stair's turnings
        zm = GATE_Z + (STAIR_Z1 - GATE_Z) * (t + 0.5) / TIERS
        for s in (-1, 1):
            cypress(b, s * (SPUR_HW + 3.0), spur_y(zm) + 0.5, zm + 5.0, 13.0)
            cypress(b, s * (SPUR_HW + 3.0), spur_y(zm) + 0.5, zm - 5.0, 13.0)
    mark("mere, groves")
    print("[tirion] tris by part:", ", ".join(f"{k} {v}" for k, v in count.items()), "| houses", houses)
    tirion.extra = {"lamp": [round(mx, 1), round(lamp_y, 1), round(mz, 1), round(lamp_r, 1)],
                    "lights": [round(v * (1 if k < 3 else 10)) for p in LIGHTS for k, v in enumerate(p)]}       # (x, y, z in metres, size in tenths)
    tirion.houses = houses
    return b, (2 * E, 2 * E), lamp_y + 30