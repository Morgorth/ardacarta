"""The delved halls of the First Age's Elves: Menegroth, the Thousand Caves of Thingol, and Nargothrond, Finrod's
halls above the Narog. Listed in make_map_beleriand.py (which imports this module lazily); same conventions as
make_map_free.py: real metres, +Y up, origin at the ground centre, the gates facing +Z across the river, at most
4 materials. Original designs, worked out from the text only.
"""
import math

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


def portal(b, x, y, z, w, h, col=DARK, n=12):
    """A dark arched opening on a face looking +Z (half-width w, springing at h - w)."""
    spring = h - w
    arc = [(x + w * math.cos(math.pi - math.pi * k / n), y + spring + w * math.sin(math.pi - math.pi * k / n))
           for k in range(n + 1)]
    b.face([(x - w, y, z)] + [(px, py, z) for px, py in arc] + [(x + w, y, z)], PAINT, col, d=(0, 0, 1))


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

    def raw(x, z):
        r = math.hypot(x / 1.25, (z + 70) / 1.0)
        hill = 132 * (1 - smooth(30, 270, r)) ** 1.15 + 6 * fbm(x, z, 40, 3, 1.0)
        front = smooth(zf(x) - 3, zf(x) + 3, z) * smooth(175, 95, abs(x))      # 1 in front of the face
        y = hill * (1 - front) + TY * front if hill > TY else hill
        y = max(y, 5 + 2 * fbm(x, z, 30, 2, 2.0))                                # the river's banks
        d = abs(z - RZ - 6 * math.sin(x / 70))
        return y + (WL - 5 - y) * (1 - smooth(RH - 6, RH + 14, d))              # the channel
    ground = faded(raw, -270, 270, -300, 230, 50)

    def paint(x, z, y, nrm):
        v = 0.9 + 0.12 * fbm(x, z, 30, 3, 3.0)
        if y < WL + 2.5 and abs(z - RZ - 6 * math.sin(x / 70)) < RH + 10:
            return PAINT, mul((0.4, 0.42, 0.3), v)                    # stony river bed and shore
        if abs(z - RZ - 6 * math.sin(x / 70)) < RH + 18:
            return TURF, mul((0.4, 0.46, 0.3), v * (0.75 + 0.25 * nrm.y))   # grassy banks
        if nrm.y < 0.6:
            return ROCK, mul((0.62, 0.6, 0.55), 0.72 + 0.28 * nrm.y)   # the carved face and crags
        if abs(x) < 120 and zf(x) < z < zf(x) + 40 and y < TY + 3:
            return ROCK, mul((0.8, 0.78, 0.72), v)                     # the paved terrace
        return TURF, mul((0.42, 0.52, 0.32), v)
    field(b, -270, 270, -300, 230, 76, 96, ground, paint, jitter=0.15)
    river_strip(b, RZ, WL, RH, -270, 270)

    gy = TY + 0.8
    PC = (0.86, 0.84, 0.78)                                             # pale carved stone
    # the face's carved frontispiece: a band of stone above the colonnade, the gate's tall arch in it
    obox(b, Frame(0, gy - 2, ZF + 1, 0), -76, 76, 0, 64, -6, 2.5, ROCK, mul(PC, 0.9))
    obox(b, Frame(0, gy + 64, ZF + 1, 0), -80, 80, 0, 5, -8, 4, ROCK, PC)                # cornice
    portal(b, 0, gy, ZF + 3.6, 15, 44)
    for s in (-1, 1):                                                     # the doors, standing open on darkness
        obox(b, Frame(s * 21, gy, ZF + 9, s * 0.55), -7.5, 7.5, 0, 36, -0.9, 0.9, ROCK, (0.7, 0.66, 0.58))
        for k, h in ((0, 28), (1, 18)):                                   # lesser doors into the halls either side
            portal(b, s * (44 + 18 * k), gy, ZF + 3.6, 5.5 - k, h)
    # the colonnade: pillars hewn as beech trunks, branching into the lintel (Silm ch. 10)
    for x in (-68, -52, -36, -22, 22, 36, 52, 68):
        beech_pillar(b, x, gy, ZF + 7, 58, 2.6, PC, spread=6.5)
    obox(b, Frame(0, gy + 57, ZF + 7, 0), -74, 74, 0, 4, -3, 3, ROCK, mul(PC, 1.02))
    # carved windows of the Thousand Caves, higher up the face and round the hill's shoulders
    for x, y, w in ((-100, 50, 3.5), (-88, 72, 3.0), (96, 46, 3.5), (108, 70, 3.0), (-40, 82, 3.0), (30, 86, 3.0),
                    (0, 92, 4.0)):
        z = zf(x) + (2.0 if abs(x) < 80 else 1.0)
        if abs(x) > 80:
            z = zf(x) + 4
        portal(b, x, gy + y, z + 1.2, w, w * 2.6)
        obox(b, Frame(x, gy + y - 1.4, z + 1.2, 0), -w - 1.5, w + 1.5, 0, 1.4, -1.0, 2.6, ROCK, PC)   # a sill
    # golden lanterns on posts along the terrace and hanging in the gate
    for x in (-60, -40, -20, 20, 40, 60):
        obox(b, Frame(x, gy, ZF + 30, 0), -0.6, 0.6, 0, 9, -0.6, 0.6, ROCK, mul(PC, 0.8))
        lantern(b, x, gy + 9, ZF + 30, 1.1)
    for x in (-8, 8):
        beam(b, (x, gy + 44, ZF + 6), (x, gy + 36, ZF + 6), 0.25, GOLD, (0.9, 0.75, 0.4))
        lantern(b, x, gy + 33, ZF + 6, 1.2)
    # the terrace's parapet, broken by the bridge
    for s in (-1, 1):
        obox(b, Frame(s * 64, gy, ZF + 40, 0), -54, 54, 0, 2.6, -1.2, 1.2, ROCK, PC)
    # the bridge over the Esgalduin: stone arches from the terrace to the far bank (Silm ch. 10)
    z0, z1 = ZF + 38, RZ + RH + 18
    n = 18
    for k in range(n):
        za, zb = z0 + (z1 - z0) * k / n, z0 + (z1 - z0) * (k + 1) / n
        t = (k + 0.5) / n
        y = gy - 1 + 3.5 * math.sin(math.pi * t) - 4 * t
        obox(b, Frame(0, y, za, 0), -7, 7, -2.2, 0.6, 0, zb - za + 0.2, ROCK, (0.84, 0.82, 0.77))
        for s in (-1, 1):
            obox(b, Frame(s * 6.4, y + 0.6, za, 0), -0.6, 0.6, 0, 2.2, 0, zb - za + 0.2, ROCK, PC)
    for zp in (RZ - 10, RZ + 10):                                          # piers in the stream
        obox(b, Frame(0, WL - 4, zp, 0), -5, 5, 0, gy - WL + 1, -3, 3, ROCK, (0.72, 0.7, 0.64))
    # beeches crowning the hill and lining the far bank, some turning gold
    placed = 0
    for _ in range(1400):
        if placed >= 230:
            break
        x, z = rng.uniform(-262, 262), rng.uniform(-292, 222)
        if abs(x) < 125 and zf(x) - 14 < z < RZ - RH:                   # the face, the terrace, the near bank
            continue
        if abs(z - RZ - 6 * math.sin(x / 70)) < RH + 6 or (abs(x) < 18 and z > RZ):   # the river, the bridge's way
            continue
        y = ground(x, z)
        col = rng.choice(GOLDEN) if rng.random() < 0.16 else rng.choice(BEECH + GREENS[:2])
        big = 1.35 if y > 80 and rng.random() < 0.3 else 1.0
        tree(b, x, y, z, rng.uniform(17, 25) * big, rng.uniform(6.5, 9.5) * big, col,
             kind=rng.choice(["round", "round", "tall"]))
        placed += 1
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
        if y < WL + 2.5 and abs(z - RZ - 5 * math.sin(x / 60)) < RH + 10:
            return PAINT, mul((0.4, 0.42, 0.3), v)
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
    # the great doors: a tall carved portal with pilasters and a stepped pediment, the doors swung inward
    fz = zf(0) + 3
    obox(b, Frame(0, ty - 2, fz - 4, 0), -30, 30, 0, 66, -4, 3, ROCK, mul(PC, 0.92))
    for s in (-1, 1):
        obox(b, Frame(s * 24, ty, fz + 1, 0), -3.4, 3.4, 0, 56, -1.5, 2.5, ROCK, PC)                  # pilasters
        obox(b, Frame(s * 24, ty + 56, fz + 1, 0), -4.4, 4.4, 0, 3, -2.5, 3.5, ROCK, mul(PC, 1.04))
    for k, (w, h) in enumerate(((34, 4), (26, 4), (16, 4))):                                        # stepped crown
        obox(b, Frame(0, ty + 59 + k * h, fz, 0), -w, w, 0, h, -3, 3.5 - k, ROCK, mul(PC, 1.0 + 0.02 * k))
    portal(b, 0, ty, fz + 3.2, 13, 48)
    for s in (-1, 1):
        obox(b, Frame(s * 10, ty, fz + 1, s * 0.25), -5.5, 5.5, 0, 34, -0.8, 0.8, ROCK, (0.62, 0.58, 0.5))
        lantern(b, s * 18, ty + 30, fz + 4, 1.2)
    # carved windows and balconies in rows along the face
    for row, (yy, xs) in enumerate(((52, (-150, -118, -86, -54, 54, 86, 118, 150)),
                                    (84, (-134, -102, -70, -38, 38, 70, 102, 134)),
                                    (112, (-110, -60, 0, 60, 110)))):
        for x in xs:
            z = zf(x) + 1.6
            w = 3.2 if row < 2 else 2.6
            portal(b, x, ty + yy, z, w, w * 2.8)
            if row < 2 and (x // 32) % 2 == 0:
                obox(b, Frame(x, ty + yy - 1.6, z - 1, 0), -w - 3, w + 3, 0, 1.6, 0, 5, ROCK, PC)          # a balcony
                obox(b, Frame(x, ty + yy, z + 3.6, 0), -w - 3, w + 3, 0, 1.6, 0, 0.8, ROCK, PC)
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
    return b, (500, 490), 200
