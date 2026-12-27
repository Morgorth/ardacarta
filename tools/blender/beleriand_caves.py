"""The delved halls of the First Age's Elves: Menegroth, the Thousand Caves of Thingol, and Nargothrond, Finrod's
halls above the Narog. Listed in make_map_beleriand.py (which imports this module lazily); same conventions as
make_map_free.py: real metres, +Y up, origin at the ground centre, the gates facing +Z across the river, at most
4 materials. Original designs, worked out from the text only.
"""
import math

import city_kit as K

from mathutils import Vector

from make_map_free import (B, GOLD, PAINT, ROCK, TURF, beam, bole, cone, cyl, faded, fbm, field, Frame, GREENS, ico,
                           mul, obox, smooth, tree)

BEECH = [(0.52, 0.64, 0.28), (0.5, 0.66, 0.3), (0.46, 0.58, 0.26), (0.55, 0.68, 0.32)]
GOLDEN = [(0.78, 0.66, 0.3), (0.72, 0.6, 0.26)]          # beeches turning (yellow, not leaf()-deepened)
WATER = (0.28, 0.48, 0.54)                                # blue above green: settlements.js gives it the map's river
DARK = (0.04, 0.035, 0.03)


def river_strip(b, rz, wl, half, x0, x1, wob=6.0, per=70.0, step=20):
    pts = [(x, rz + wob * math.sin(x / per)) for x in range(int(x0), int(x1) + 1, step)]
    b.face([(x, wl, z - half) for x, z in pts] + [(x, wl, z + half) for x, z in pts[::-1]], PAINT, WATER, d=(0, 1, 0))


def lantern(b, x, y, z, s=1.0):
    """A golden lantern: a little cage with a pointed cap."""
    obox(b, Frame(x, y, z, 0), -1.1 * s, 1.1 * s, 0, 2.2 * s, -1.1 * s, 1.1 * s, GOLD, (1.0, 0.84, 0.45))
    cone(b, x, z, 1.5 * s, y + 2.2 * s, y + 3.6 * s, 4, GOLD, (0.95, 0.78, 0.4))


def beech_pillar(b, x, y0, z, h, r, col, spread=7.0, rng=None):
    """A pillar carved as a beech trunk: a smooth bole with a flared root, branching into the lintel above."""
    cyl(b, x, z, r * 1.5, y0 - 3, y0 + 2.5, 8, ROCK, mul(col, 0.92), top=False)                 # the root flare
    bole(b, (x, y0, z), (x, y0 + h * 0.72, z), r, r * 0.82, ROCK, col, n=8)
    top = Vector((x, y0 + h * 0.72, z))
    for dx in (-spread, -spread * 0.4, spread * 0.4, spread):
        bole(b, top, (x + dx, y0 + h, z + 0.5), r * 0.55, r * 0.32, ROCK, mul(col, 0.97), n=6)


def river_course(pts):
    """A river's course over a plate through [(x, z)] (rounded): the points, and the distance of (x, z) from them."""
    p = [Vector((x, z)) for x, z in pts]
    for _ in range(2):
        p = [p[0]] + [q for a, c in zip(p[:-1], p[1:]) for q in (a.lerp(c, 0.25), a.lerp(c, 0.75))] + [p[-1]]

    def dist(x, z):
        v, best = Vector((x, z)), 1e9
        for a, c in zip(p[:-1], p[1:]):
            e = c - a
            t = max(0.0, min(1.0, (v - a).dot(e) / max(e.length_squared, 1e-6)))
            best = min(best, (v - a - e * t).length)
        return best
    return p, dist


def course_strip(b, p, wl, rh, zmax):
    """The water along river_course's points."""
    L, R = [], []
    for i, q in enumerate(p):
        t = (p[min(i + 1, len(p) - 1)] - p[max(i - 1, 0)]).normalized()
        n = Vector((-t.y, t.x)) * rh
        L.append(q + n)
        R.append(q - n)
    cl = lambda v: (v.x, wl, min(v.y, zmax))                                  # noqa: E731
    for i in range(len(p) - 1):
        b.face([cl(L[i]), cl(L[i + 1]), cl(R[i + 1]), cl(R[i])], PAINT, WATER, d=(0, 1, 0))


# ============================================================ Menegroth
def menegroth():
    """Silm ch. 10 'Of the Sindar', ch. 19: Menegroth, the Thousand Caves, delved with the Dwarves' help in a rocky
    hill in the forest of Region beside the Esgalduin; the only way in a stone bridge over the river to its great
    gates; within, pillars hewn like the beeches of Oromë, and lanterns of gold. A broad beech-crowned hill with a
    sheer carved face, a colonnade of beech-trunk pillars about the gates, a terrace, the bridge over the river.
    The gates face +Z, across the Esgalduin. Original design."""
    b = B(9201)
    rng = b.rng
    WL, RZ, RH = 3.0, 112.0, 24.0                     # the Esgalduin: water level, centre line, half-width
    ZF = 34.0                                         # the carved face (at x = 0; it bows back at the sides)
    TY = 10.0                                         # the terrace before the gates

    def zf(x):
        return ZF - 0.0016 * x * x
    COURSE = [(270, 111), (150, 113), (40, 111), (6, 112), (-24, 130), (-58, 168), (-88, 198), (-117, 224), (-130, 236)]    # the Esgalduin as the map draws it
    course, rd = river_course(COURSE)

    def raw(x, z):
        r = math.hypot(x / 1.25, (z + 70) / 1.0)
        hill = 132 * (1 - smooth(30, 270, r)) ** 1.15 + 6 * fbm(x, z, 40, 3, 1.0)
        front = smooth(zf(x) - 3, zf(x) + 3, z) * smooth(175, 95, abs(x))      # 1 in front of the face
        y = hill * (1 - front) + TY * front if hill > TY else hill
        y = max(y, 5 + 2 * fbm(x, z, 30, 2, 2.0))                                # the river's banks
        d = rd(x, z)
        return y + (WL - 5 - y) * (1 - smooth(RH - 6, RH + 14, d))              # the channel
    ground = faded(raw, -270, 270, -300, 230, 50)

    def paint(x, z, y, nrm):
        v = 0.9 + 0.12 * fbm(x, z, 30, 3, 3.0)
        if y < WL + 2.5 and rd(x, z) < RH + 3:
            return PAINT, mul((0.16, 0.17, 0.09), v)                    # stony river bed and shore
        if rd(x, z) < RH + 18:
            return TURF, mul((0.4, 0.46, 0.3), v * (0.75 + 0.25 * nrm.y))   # grassy banks
        if nrm.y < 0.6:
            return ROCK, mul((0.62, 0.6, 0.55), 0.72 + 0.28 * nrm.y)   # the carved face and crags
        if abs(x) < 120 and zf(x) < z < zf(x) + 40 and y < TY + 3:
            return ROCK, mul((0.8, 0.78, 0.72), v)                     # the paved terrace
        return TURF, mul((0.42, 0.52, 0.32), v)
    field(b, -270, 270, -300, 230, 76, 96, ground, paint, jitter=0.15)
    course_strip(b, course, WL, RH, 228)

    gy = TY + 0.8
    PC = (0.86, 0.84, 0.78)                                             # pale carved stone
    # the face's carved frontispiece: the Noldor's and the Dwarves' work together (Silm ch. 10): two storeys of galleries stepping back above the
    # colonnade, a gabled bay about the gates in the midst, windows lit within
    LIT, SH = (0.98, 0.86, 0.5), (0.13, 0.16, 0.21)

    def win(x, y, z, w, h, lit):
        K.pane(b, lambda s, v, o: Vector((x + s, y + v, z + o)), 0, 0, w + 1.8, h + 1.4, "arch", 0.25, mul(PC, 1.06), ROCK)
        K.pane(b, lambda s, v, o: Vector((x + s, y + v, z + o)), 0, 0.3, w, h, "arch", 0.45, LIT if lit else SH)
    for w, y0, y1, d in ((112, -2, 34, 3.5), (92, 34, 62, 1.0), (62, 62, 84, -3.0)):
        obox(b, Frame(0, gy, ZF, 0), -w, w, y0, y1, -16, d, ROCK, mul(PC, 0.92))
        obox(b, Frame(0, gy, ZF, 0), -w - 1.2, w + 1.2, y1, y1 + 2.4, -16, d + 1.8, ROCK, mul(PC, 1.08))
        for k in range(int(w / 3.2)):                                       # a carved band of leaves under each cornice
            for s in (-1, 1):
                x = s * (1.6 + 3.2 * k)
                b.face([(x - 1.1, gy + y1 - 2.6, ZF + d + 0.3), (x, gy + y1 - 4.2, ZF + d + 0.3), (x + 1.1, gy + y1 - 2.6, ZF + d + 0.3), (x, gy + y1 - 0.6, ZF + d + 0.3)], ROCK, mul(PC, 1.12), d=(0, 0, 1))
    for row, (y0, h, xs, d) in enumerate(((8, 16, (86, 98), 3.5), (38, 15, (26, 38, 50, 62, 74, 85), 1.0), (66, 11, (26, 38, 50), -3.0))):
        for i, x in enumerate(xs):
            for s in (-1, 1):
                win(s * x, gy + y0, ZF + d, 4.4, h, (i + row + (s > 0)) % 3 > 0)
    # the gates' own bay, gabled, its arch deep-cut in four orders, a star-window above
    obox(b, Frame(0, gy, ZF, 0), -20, 20, -2, 74, -10, 7.0, ROCK, PC)
    for z, d in ((ZF + 7.0, 1), (ZF - 10, -1)):
        b.face([(-22, gy + 74, z), (22, gy + 74, z), (0, gy + 100, z)], ROCK, mul(PC, 1.04), d=(0, 0, d))
    for s in (-1, 1):
        b.face([(s * 23, gy + 73, ZF + 8.4), (0, gy + 101.5, ZF + 8.4), (0, gy + 101.5, ZF - 11), (s * 23, gy + 73, ZF - 11)], ROCK, mul(PC, 0.8), d=(s, 1, 0))
        beam(b, (s * 23, gy + 73, ZF + 8), (0, gy + 101, ZF + 8), 1.2, ROCK, mul(PC, 1.12))
    K.deep_gate(b, Frame(0, gy, ZF + 7.0, 0), 8.5, 40, "arch", 4, 2.2, 4.6, ROCK, PC, (0.05, 0.045, 0.04))
    for k in range(8):                                                       # the star-window
        a0, a1 = math.tau * k / 8, math.tau * (k + 1) / 8
        for m, col in ((0, (0.98, 0.86, 0.5)),):
            p = [(0, gy + 66, ZF + 7.5), (7.0 * math.sin(a0), gy + 66 + 7.0 * math.cos(a0), ZF + 7.5), (3.4 * math.sin((a0 + a1) / 2), gy + 66 + 3.4 * math.cos((a0 + a1) / 2), ZF + 7.5)]
            b.face(p, PAINT, col, d=(0, 0, 1))
            p = [(0, gy + 66, ZF + 7.5), (3.4 * math.sin((a0 + a1) / 2), gy + 66 + 3.4 * math.cos((a0 + a1) / 2), ZF + 7.5), (7.0 * math.sin(a1), gy + 66 + 7.0 * math.cos(a1), ZF + 7.5)]
            b.face(p, PAINT, col, d=(0, 0, 1))
    for s in (-1, 1):                                                        # lesser doors in the gallery
        for x in (44, 60):
            K.deep_gate(b, Frame(s * x, gy, ZF + 3.5, 0), 3.4, 15, "arch", 2, 1.4, 1.6, ROCK, PC, (0.05, 0.045, 0.04))
    # the colonnade: pillars hewn as beech trunks, branching into the gallery's edge (Silm ch. 10)
    for x in (-108, -94, -80, -66, -52, -38, -26, 26, 38, 52, 66, 80, 94, 108):
        beech_pillar(b, x, gy, ZF + 12, 31, 1.9, PC, spread=5.0)
    for s in (-1, 1):
        obox(b, Frame(s * 67, gy + 31, ZF + 7.5, 0), -46, 46, 0, 3.4, -5, 7.5, ROCK, mul(PC, 1.02), bottom=True)
        obox(b, Frame(s * 67, gy + 34.4, ZF + 14.4, 0), -46, 46, 0, 2.6, -0.5, 0.6, ROCK, mul(PC, 1.08))
        for x in range(26, 112, 12):                                        # lamps hanging in the colonnade
            lantern(b, s * (x + 6 if x < 110 else x), gy + 25, ZF + 11, 0.7)
    # carved windows of the Thousand Caves, higher in the face and round the hill's shoulders
    for x, y, w in ((-104, 50, 3.2), (-96, 74, 2.8), (102, 47, 3.2), (100, 72, 2.8), (-46, 96, 2.8), (42, 98, 2.8), (-74, 92, 2.6), (72, 90, 2.6)):
        z = zf(x) + (2.0 if abs(x) < 80 else 4.0)
        win(x, gy + y, z, w, w * 2.4, True)
        obox(b, Frame(x, gy + y - 1.4, z, 0), -w - 1.5, w + 1.5, 0, 1.4, -1.0, 3.2, ROCK, PC)
    # golden lanterns on posts along the terrace and hanging in the gate
    for x in (-100, -80, -60, -40, -20, 20, 40, 60, 80, 100):
        obox(b, Frame(x, gy, ZF + 32, 0), -0.5, 0.5, 0, 7, -0.5, 0.5, ROCK, mul(PC, 0.8))
        lantern(b, x, gy + 7, ZF + 32, 0.9)
    for s in (-1, 1):                                                         # fountains before the gates (Silm ch. 10: 'fountains of silver')
        K.fountain_(b, s * 34, gy, ZF + 24, 5, None, mul(PC, 1.05), ROCK)
    # the terrace's parapet, broken by the bridge
    for s in (-1, 1):
        obox(b, Frame(s * 62, gy, ZF + 39, 0), -54, 54, -6, 2.4, -1.0, 1.0, ROCK, PC)
    # the bridge over the Esgalduin: stone arches from the terrace to the far bank (Silm ch. 10)
    z0, z1 = ZF + 38, RZ + RH + 18
    def deck(z):
        t = (z - z0) / (z1 - z0)
        return gy - 0.4 + 4.0 * math.sin(math.pi * t) - 4 * t
    piers = [z0, RZ - 12, RZ + 12, z1]
    for za, zb in zip(piers[:-1], piers[1:]):
        m = 8
        for j in range(m):
            w0, w1 = za + (zb - za) * j / m, za + (zb - za) * (j + 1) / m
            h0, h1 = deck(w0), deck(w1)
            c0, c1 = (h - 2.4 - (gy - WL) * 0.9 * (abs(q - 0.5) * 2) ** 2.4 for h, q in ((h0, j / m), (h1, (j + 1) / m)))
            b.face([(-7, h0, w0), (7, h0, w0), (7, h1, w1), (-7, h1, w1)], ROCK, (0.84, 0.82, 0.77), d=(0, 1, 0))
            b.face([(-7, c0, w0), (7, c0, w0), (7, c1, w1), (-7, c1, w1)], ROCK, mul(PC, 0.45), d=(0, -1, 0))
            for s in (-1, 1):
                b.face([(s * 7, c0, w0), (s * 7, c1, w1), (s * 7, h1 + 2.2, w1), (s * 7, h0 + 2.2, w0)], ROCK, PC, d=(s, 0, 0))
                b.face([(s * 6.2, h0, w0), (s * 6.2, h1, w1), (s * 6.2, h1 + 2.2, w1), (s * 6.2, h0 + 2.2, w0)], ROCK, mul(PC, 0.82), d=(-s, 0, 0))
    for zp in piers[1:3]:
        obox(b, Frame(0, WL - 5, zp, 0), -8.5, 8.5, 0, deck(zp) - WL + 3, -3, 3, ROCK, (0.78, 0.76, 0.7))
    for zp in piers:
        for s in (-1, 1):
            obox(b, Frame(s * 6.8, deck(zp), zp, 0), -0.8, 0.8, 0, 5.4, -0.8, 0.8, ROCK, PC)
            lantern(b, s * 6.8, deck(zp) + 5.4, zp, 0.8)
    # beeches crowning the hill and lining the far bank, some turning gold
    placed = 0
    for _ in range(1400):
        if placed >= 230:
            break
        x, z = rng.uniform(-262, 262), rng.uniform(-292, 222)
        if abs(x) < 125 and zf(x) - 14 < z < RZ - RH:                   # the face, the terrace, the near bank
            continue
        if rd(x, z) < RH + 6 or (abs(x) < 18 and z > RZ):   # the river, the bridge's way
            continue
        y = ground(x, z)
        col = rng.choice(GOLDEN) if rng.random() < 0.16 else rng.choice(BEECH + GREENS[:2])
        big = 1.35 if y > 80 and rng.random() < 0.3 else 1.0
        tree(b, x, y, z, rng.uniform(17, 25) * big, rng.uniform(6.5, 9.5) * big, col,
             kind=rng.choice(["round", "round", "tall"]))
        placed += 1
    b.ao = {"reach": 22}
    return b, (540, 530), 160


# ============================================================ Nargothrond
def nargothrond():
    """Silm ch. 13 'Of the Return of the Noldor', ch. 21; CH ch. 9: Nargothrond, the halls Finrod delved after the
    manner of Menegroth in the steep eastern face of Taur-en-Faroth, on the west bank of the Narog; its great doors
    open on a terrace above the river (the bridge before them came later, after FA 490, and is left out). A high cliff,
    wooded along its crest, with tall carved doors, rows of carved windows and balconies in the face, a stair and a
    walk along the cliff's foot to the doors. The doors face +Z (east), across the Narog. Original design."""
    b = B(9202)
    rng = b.rng
    WL, RZ, RH = 3.0, 102.0, 22.0                     # the Narog
    ZF = 18.0                                         # the cliff's face line
    TY = 26.0                                         # the terrace before the doors, above the river

    def zf(x):
        return ZF + 10 * math.sin(x / 85) + 0.0009 * x * x

    def raw(x, z):
        behind = 150 + 26 * fbm(x, z, 70, 3, 1.0) + 18 * math.exp(-(x + 40) ** 2 / 9000) * (1 - smooth(-200, -60, z))
        # Taur-en-Faroth falling away westward and the bluff ending in wooded slopes, down to the map's own hills at
        # the piece's rim (a sheer drop there stood like the side of a box)
        hills = behind * (1 - smooth(-90, -250, z)) ** 0.8
        hills *= (1 - smooth(95, 238, abs(x))) ** 0.9
        wall = smooth(zf(x) + 2, zf(x) - 4, z)                               # 1 behind the face
        ledge = TY * smooth(zf(x) + 48, zf(x) + 36, z)                       # the terrace, then the bank
        bank = 6 + 2 * fbm(x, z, 30, 2, 2.0)
        y = hills * wall + max(ledge, bank) * (1 - wall)
        d = abs(z - RZ - 5 * math.sin(x / 60))
        if z > RZ:                                                           # the low eastern bank
            y = min(y, 6 + 3 * fbm(x, z, 40, 2, 5.0) + 0.05 * max(0.0, z - RZ - RH))
        return y + (WL - 5 - y) * (1 - smooth(RH - 6, RH + 12, d))
    ground = faded(raw, -250, 250, -270, 220, 50)

    def paint(x, z, y, nrm):
        v = 0.9 + 0.12 * fbm(x, z, 30, 3, 3.0)
        if y < WL + 2.5 and abs(z - RZ - 5 * math.sin(x / 60)) < RH + 3:
            return PAINT, mul((0.16, 0.17, 0.09), v)
        if z > zf(x) + 30 and abs(z - RZ - 5 * math.sin(x / 60)) < RH + 16:
            return TURF, mul((0.4, 0.46, 0.3), v * (0.75 + 0.25 * nrm.y))   # grassy banks
        if nrm.y < 0.62 and z > zf(x) - 30 and abs(x) < 200:
            return ROCK, mul((0.66, 0.62, 0.56), (0.7 + 0.3 * nrm.y) * (0.92 + 0.12 * fbm(x, z, 14, 2, 7.0)))
        if nrm.y < 0.62:                                                     # the bluff's ends and back: wooded slopes
            return TURF, mul((0.3, 0.38, 0.24), v * (0.7 + 0.3 * nrm.y))
        if zf(x) < z < zf(x) + 40 and abs(y - TY) < 2.5:
            return ROCK, mul((0.8, 0.77, 0.7), v)                             # the paved terrace
        return TURF, mul((0.44, 0.54, 0.32), v)
    field(b, -250, 250, -270, 220, 74, 100, ground, paint, jitter=0.12)
    river_strip(b, RZ, WL, RH, -250, 250, wob=5.0, per=60.0)

    PC = (0.84, 0.8, 0.72)
    ty = TY + 0.8
    # the Doors of Felagund: three great pointed doors in a carved front of three bays, pilasters between, a high gable over the midmost
    LIT, SH = (0.98, 0.86, 0.5), (0.13, 0.16, 0.21)
    fz = zf(0) + 3

    def win(x, y, z, w, h, lit, balcony=False):
        K.pane(b, lambda s, v, o: Vector((x + s, y + v, z + o)), 0, 0, w + 2.0, h + 1.6, "arch", 0.35, mul(PC, 1.06), ROCK)
        K.pane(b, lambda s, v, o: Vector((x + s, y + v, z + o)), 0, 0.3, w, h, "arch", 0.6, LIT if lit else SH)
        if balcony:
            obox(b, Frame(x, y - 1.6, z - 1, 0), -w / 2 - 3, w / 2 + 3, 0, 1.6, 0, 5.6, ROCK, PC, bottom=True)
            obox(b, Frame(x, y, z + 4, 0), -w / 2 - 3, w / 2 + 3, 0, 1.8, 0, 0.6, ROCK, mul(PC, 1.08))
    for x, w, h, d in ((0, 21, 74, 3.0), (-41, 19, 56, 0.5), (41, 19, 56, 0.5)):
        obox(b, Frame(x, ty - 2, fz, 0), -w, w, 0, h, -22, d, ROCK, mul(PC, 0.95))
        g = h * 0.3
        zz = fz + d
        b.face([(x - w - 1.5, ty - 2 + h, zz), (x + w + 1.5, ty - 2 + h, zz), (x, ty - 2 + h + g, zz)], ROCK, mul(PC, 1.05), d=(0, 0, 1))
        for s in (-1, 1):
            b.face([(x + s * (w + 2), ty - 2.6 + h, zz + 1.2), (x, ty - 0.8 + h + g, zz + 1.2), (x, ty - 0.8 + h + g, fz - 22), (x + s * (w + 2), ty - 2.6 + h, fz - 22)], ROCK, mul(PC, 0.78), d=(s, 1, 0))
            beam(b, (x + s * (w + 2), ty - 2.4 + h, zz + 0.8), (x, ty - 1 + h + g, zz + 0.8), 1.0, ROCK, mul(PC, 1.14))
            for k, (y0, y1, r) in enumerate(((0, 6, 2.6), (6, h - 6, 1.9), (h - 6, h, 2.7))):
                obox(b, Frame(x + s * (w - 1.6), ty - 2, zz, 0), -r, r, y0, y1, -1, r * 1.1, ROCK, mul(PC, 1.0 + 0.05 * (k % 2)))
    K.deep_gate(b, Frame(0, ty, fz + 3.0, 0), 9.5, 44, "arch", 3, 2.4, 4.0, ROCK, PC, (0.05, 0.045, 0.04))
    for s in (-1, 1):
        K.deep_gate(b, Frame(s * 41, ty, fz + 0.5, 0), 7.5, 32, "arch", 3, 2.0, 3.0, ROCK, PC, (0.05, 0.045, 0.04))
        lantern(b, s * 20.5, ty + 26, fz + 7, 1.2)
        lantern(b, s * 62, ty + 20, fz + 5, 1.2)
        win(s * 41, ty + 40, fz + 0.5, 4, 10, True)
    win(0, ty + 56, fz + 3.0, 6, 13, True)
    # galleries and tiers of windows all along the face, lit within
    for row, (yy, xs, h) in enumerate(((10, (76, 92, 108, 124, 140, 156), 9), (34, (72, 88, 104, 120, 136, 152, 168), 11), (62, (70, 86, 102, 118, 134, 150), 11), (90, (30, 46, 62, 80, 98, 116, 134), 10), (114, (14, 40, 66, 92), 9))):
        for i, x in enumerate(xs):
            for s in (-1, 1):
                win(s * x, ty + yy, zf(s * x) + (1.8 if row else 2.4), 4.6 - 0.4 * row, h, (i * 2 + row + (s > 0)) % 3 > 0, row in (1, 2) and i % 2 == 0)
    for s in (-1, 1):                                                         # a covered gallery at the terrace's level, on pillars
        for k in range(8):
            x = s * (70 + 13 * k)
            z = zf(x) + 11
            cyl(b, x, z, 1.1, ty - 2, ty + 20, 6, ROCK, PC, top=False)
            if k < 7:
                x1 = s * (83 + 13 * k)
                z1 = zf(x1) + 11
                f = Frame((x + x1) / 2, ty + 20, (z + z1) / 2, -math.atan2(z1 - z, x1 - x))
                L = math.hypot(x1 - x, z1 - z) / 2
                obox(b, f, -L - 0.3, L + 0.3, 0, 2.4, *((-13, 1.6) if s > 0 else (-13, 1.6)), ROCK, mul(PC, 1.03), bottom=True)
    # the terrace's parapet over the river, and stairs down to the water's edge
    obox(b, Frame(-70, ty, zf(-70) + 40, 0), -80, 50, 0, 2.4, -1.1, 1.1, ROCK, PC)
    obox(b, Frame(110, ty, zf(110) + 40, 0), -40, 40, 0, 2.4, -1.1, 1.1, ROCK, PC)
    for k in range(10):                                                                         # the water-stair
        y = ty - 2 - k * 2.0
        obox(b, Frame(50, y, zf(50) + 40 + k * 3.2, 0), -9, 9, -2, 0.6, 0, 3.4, ROCK, mul(PC, 0.95))
    # the walk climbing along the cliff's foot from the south (the road from the Crossings of Teiglin)
    for k in range(26):
        x = 236 - k * 7.5
        y = 8 + (ty - 8) * min(1.0, k / 22)
        z = zf(x) + 9
        obox(b, Frame(x, y - 3, z, 0), -4.2, 4.2, 0, 3.2, -6, 6, ROCK, mul(PC, 0.9))
        if k % 2 == 0:
            obox(b, Frame(x, y + 0.2, z + 6, 0), -4.2, 4.2, 0, 1.6, -0.6, 0.6, ROCK, PC)
    # woods along the crest of Taur-en-Faroth and down its back; willows and alders on the eastern bank
    placed = 0
    for _ in range(1600):
        if placed >= 240:
            break
        x, z = rng.uniform(-244, 244), rng.uniform(-264, 214)
        if abs(z - RZ - 5 * math.sin(x / 60)) < RH + 5:
            continue
        if zf(x) - 18 < z < RZ - RH:                                       # the face, the terrace, the bank
            continue
        y = ground(x, z)
        if z > RZ:
            if rng.random() < 0.6:
                continue
            tree(b, x, y, z, rng.uniform(12, 17), rng.uniform(5, 7), rng.choice(GREENS), kind="round")
        else:
            tree(b, x, y, z, rng.uniform(17, 25), rng.uniform(6, 9), rng.choice(BEECH + GREENS[:3]),
                 kind=rng.choice(["round", "tall", "tall"]))
        placed += 1
    b.ao = {"reach": 22}
    return b, (500, 490), 200
