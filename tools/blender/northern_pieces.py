"""Pieces of the North, round three: Beorn's house rebuilt, and the village of Men of the North (the Bree-land's
Staddle, Combe and Archet; the Edain of the First Age) rebuilt. Listed in make_map_free.py; same conventions: real
metres, +Y up, the front (gate, lane) toward +Z, a base below y=0, at most 4 materials a piece.

Every design is original and drawn from the text only (cited in each docstring and in the catalog notes).
"""
import math

from make_map_free import (B, Frame, GRASSP, LIFT, PAINT, STONE, THATCH, TIMBER, GREENS, P, _fdisc, beam, chaikin,
                           cone, cyl, faded, fbm, field, gable, ico, mul, obox, ribbon, smooth, tree)
from shire_villages import bank, hedge, loaf_roof

LOG = (0.5, 0.36, 0.24)
LOG_DARK = (0.38, 0.27, 0.18)
STRAW = (0.9, 0.76, 0.5)
OAK = [(0.3, 0.46, 0.2), (0.27, 0.42, 0.19), (0.34, 0.5, 0.22)]
THORN = (0.36, 0.5, 0.28)
LAMP = (0.98, 0.84, 0.48)


def log_hall(b, f, w, d, h, pitch, roof_col, wall_col=LOG, louvre=False, ends=True, base=-3.0):
    """A long building of unshaped logs (w across local X, d along local Z, the ridge along Z): log walls with the
    logs' ends crossing out at the corners, a steep thatched roof coming low, a smoke-louvre on the ridge."""
    obox(b, f, -w / 2, w / 2, base, h, -d / 2, d / 2, TIMBER, wall_col, top=False)
    for k in range(int(h / 1.1)):                                         # the courses' ends at the corners
        y = 0.55 + k * 1.1
        for sx in (-1, 1):
            for sz in (-1, 1):
                p = f(sx * w / 2, y, sz * d / 2)
                beam(b, tuple(f(sx * (w / 2 + 0.9), y, sz * d / 2)), tuple(f(sx * (w / 2 - 0.6), y, sz * d / 2)), 0.45,
                     TIMBER, mul(LOG_DARK, 1.0 + 0.1 * (k % 2)))
    t = math.tan(math.radians(pitch))
    over = 1.6
    ry = h + (w / 2 + over) * t - over * t
    ey = h - over * t
    for s in (-1, 1):
        b.face([f(s * (w / 2 + over), ey, -d / 2 - over), f(s * (w / 2 + over), ey, d / 2 + over),
                f(0, ry, d / 2 + over), f(0, ry, -d / 2 - over)], THATCH, mul(roof_col, 0.86 if s < 0 else 1.0),
               away=f(0, h - 2, 0))
    if ends:
        for s in (-1, 1):                                                 # the gable ends, of planks
            b.face([f(-w / 2, h, s * d / 2), f(w / 2, h, s * d / 2), f(0, ry - over * t, s * d / 2)], TIMBER,
                   mul(wall_col, 0.92), away=f(0, h, 0))
    if louvre:                                                            # the smoke-hole's little roof on the ridge
        lf = Frame(*f(0, ry - 0.4, 0), 0)
        lf.X, lf.Z = f.X, f.Z
        obox(b, lf, -1.8, 1.8, 0, 2.2, -4, 4, TIMBER, LOG_DARK, top=False)
        for s in (-1, 1):
            b.face([lf(s * 2.8, 1.8, -5), lf(s * 2.8, 1.8, 5), lf(0, 3.8, 5), lf(0, 3.8, -5)], THATCH,
                   mul(roof_col, 0.9 if s < 0 else 1.0), away=lf(0, 1, 0))
    return ry


def skep(b, x, y, z, s=1.0):
    """A bee-hive of straw, bell-shaped, on a little stand."""
    obox(b, Frame(x, y, z, 0.2), -1.3 * s, 1.3 * s, -0.5, 1.0 * s, -1.3 * s, 1.3 * s, TIMBER, LOG_DARK)
    prof = [(1.25, 1.0), (1.3, 1.8), (1.18, 2.6), (0.9, 3.3), (0.45, 3.75), (0.0, 3.9)]
    n = 8
    for (r0, y0), (r1, y1) in zip(prof[:-1], prof[1:]):
        for i in range(n):
            a0, a1 = math.tau * i / n, math.tau * (i + 1) / n
            q = [(x + r0 * s * math.cos(a0), y + y0 * s, z + r0 * s * math.sin(a0)),
                 (x + r0 * s * math.cos(a1), y + y0 * s, z + r0 * s * math.sin(a1))]
            if r1 > 0:
                q += [(x + r1 * s * math.cos(a1), y + y1 * s, z + r1 * s * math.sin(a1)),
                      (x + r1 * s * math.cos(a0), y + y1 * s, z + r1 * s * math.sin(a0))]
            else:
                q += [(x, y + y1 * s, z)]
            b.face(q, THATCH, mul(STRAW, 0.82 + 0.2 * max(0.0, math.cos(a0 - 0.8))), away=(x, y + 1.6 * s, z))


def oak(b, x, y, z, rng, h=None):
    """A great old oak: a short thick bole, low spreading limbs, a broad crown of several masses."""
    h = h or rng.uniform(26, 34)
    r = h * 0.42
    cyl(b, x, z, 1.6, y - 2, y + h * 0.42, 7, PAINT, (0.34, 0.26, 0.18), top=False)
    col = rng.choice(OAK)
    ico(b, (x, y + h * 0.66, z), r, PAINT, col, squash=(1.1, 0.7, 1.1), jitter=0.14)
    for k in range(3):
        a = rng.uniform(0, math.tau)
        ico(b, (x + r * 0.62 * math.cos(a), y + h * (0.56 + 0.18 * rng.random()), z + r * 0.62 * math.sin(a)),
            r * rng.uniform(0.5, 0.66), PAINT, mul(col, rng.uniform(0.92, 1.1)), squash=(1, 0.78, 1), jitter=0.14)


def beorns_hall():
    """Hobbit ch. 7 'Queer Lodgings': a belt of tall and very old oaks, and inside it a great thorn-hedge through which
    there is a wide gate of wood; within, a wide garden and a group of long low wooden buildings, some thatched and made
    of unshaped logs: barns, stables, sheds, and a long low wooden house, its great hall with a hearth in the middle
    and its smoke going up through the roof, its roof held on pillars of single tree-trunks; rows and rows of
    bee-hives with bell-shaped tops of straw inside the hedge on the south side; the meadows of flowers about it,
    clover and heather, for the bees. Drawn larger than life inside its hedge, so it reads on the map. Original design."""
    b = B(714)
    rng = b.rng
    E = 220.0

    def raw(x, z):
        return 1.0 * fbm(x, z, 50, 3, 2.0) - 0.4
    ground = faded(raw, -E, E, -E, E, 30)

    def paint(x, z, y, n):
        v = 0.9 + 0.12 * fbm(x, z, 30, 3, 4.0)
        return GRASSP, mul((0.62, 0.72, 0.4), v)
    field(b, -E, E, -E, E, 36, 36, ground, paint)

    def gy(x, z):
        return ground(x, z) + LIFT
    RH = 165.0                                                            # the hedge's ring
    # the great thorn-hedge, ragged and high, the wide wooden gate at the front (+Z)
    ring = [P(math.tau * k / 48, RH * (1 + 0.03 * math.sin(k * 1.9))) for k in range(49)]
    hedge(b, ring, ground, h=9.5, wd=13.0, col=THORN, gaps=[(0, RH, 12)], step=10.0)
    gf = Frame(0, gy(0, RH), RH, 0)
    for s in (-1, 1):
        beam(b, tuple(gf(s * 11, -1, 0)), tuple(gf(s * 11, 10, 0)), 1.1, TIMBER, LOG_DARK)
    beam(b, tuple(gf(-12.5, 9.5, 0)), tuple(gf(12.5, 9.5, 0)), 0.9, TIMBER, LOG_DARK)
    for s in (-1, 1):                                                     # the two leaves of the gate, standing open
        lf = Frame(*gf(s * 10.5, 0, 0), s * 1.1)
        obox(b, lf, -0.3, 0.3, 0, 7.5, 0 if s > 0 else -10, 10 if s > 0 else 0, TIMBER, LOG)
    # the belt of old oaks outside it
    for k in range(34):
        a = math.tau * (k + rng.uniform(-0.3, 0.3)) / 34
        if abs(math.atan2(math.sin(a), math.cos(a))) < 0.16:              # (the way in from the gate)
            continue
        x, z = P(a, rng.uniform(186, 204))
        oak(b, x, gy(x, z), z, rng)
    # the yard before the house, beaten earth, and the way to the gate
    ribbon(b, [(0, RH), (0, 112), (0, 60)], 10, ground, PAINT, (0.56, 0.46, 0.32), lift=0.5, step=6)
    b.face([(x, gy(0, 30) + 0.45, z) for x, z in [P(math.tau * k / 16, 34, 0, 34) for k in range(16)]], PAINT,
           (0.56, 0.47, 0.33), d=(0, 1, 0))
    # the long low house: the great hall along X at the yard's back, wings either side making three sides of a court
    HY = gy(0, -10)
    hall = Frame(0, HY, -10, math.pi / 2)                                  # (its ridge along world X)
    log_hall(b, hall, 26, 92, 7.5, 44, (0.86, 0.7, 0.45), louvre=True)
    for s in (-1, 1):
        wing = Frame(s * 58, gy(s * 58, 30), 30, 0)
        log_hall(b, wing, 18, 62, 6, 46, (0.82, 0.66, 0.42))
    # the porch along the hall's front on pillars of single tree-trunks, under a lean-to of thatch
    for k in range(9):
        u = -40 + k * 10
        p0 = (u, HY - 1, 6.5)
        beam(b, p0, (u, HY + 6.2, 6.5), 0.85, TIMBER, (0.46, 0.34, 0.22))
    b.face([(-45, HY + 6.4, 7.8), (45, HY + 6.4, 7.8), (45, HY + 8.6, 3.0), (-45, HY + 8.6, 3.0)], THATCH,
           (0.84, 0.7, 0.46), d=(0, 1, 0.3))
    for u in (-30, -14, 14, 30):                                          # windows lit, the door between
        obox(b, Frame(u, HY, 3.05, 0), -1.4, 1.4, 2.6, 4.4, -0.05, 0.05, PAINT, LAMP)
    obox(b, Frame(0, HY, 3.05, 0), -3, 3, 0, 5.2, -0.05, 0.05, PAINT, (0.2, 0.14, 0.1))
    # barns, stables and sheds of unshaped logs beyond, thatched
    for x, z, yaw, w, d, h in ((-108, -72, 0.25, 16, 40, 6.0), (102, -80, -0.3, 16, 44, 6.0), (-120, 30, 1.45, 14, 32, 5.0),
                               (118, 24, -1.5, 14, 30, 5.0), (-62, -110, 1.6, 12, 24, 4.5), (40, -118, 1.5, 12, 22, 4.5)):
        log_hall(b, Frame(x, gy(x, z), z, yaw), w, d, h, 46, mul((0.84, 0.68, 0.44), rng.uniform(0.92, 1.05)))
    for x, z in ((-140, -30), (-146, -8), (138, -40), (-84, -136)):       # haystacks
        cone(b, x, z, 4.5, gy(x, z) - 0.5, gy(x, z) + 9, 9, THATCH, (0.9, 0.74, 0.42))
    # rows and rows of bee-hives inside the hedge on the south (+Z) side, either side of the way
    for s in (-1, 1):
        for row in range(4):
            for k in range(7):
                x = s * (40 + k * 9 + (row % 2) * 4.5)
                z = 96 + row * 10
                if math.hypot(x, z) > RH - 16:
                    continue
                skep(b, x, gy(x, z), z, s=1.15)
    # the garden: beds of flowers for the bees about the hives, and herbs by the wings
    FLOWERS = [(0.86, 0.5, 0.62), (0.7, 0.46, 0.72), (0.96, 0.92, 0.86), (0.98, 0.84, 0.32), (0.62, 0.4, 0.66)]
    for s in (-1, 1):
        for k in range(6):
            x0 = s * (30 + k * 14)
            for j in range(2):
                z0 = 66 + j * 14
                if math.hypot(x0, z0) > RH - 20:
                    continue
                col = rng.choice(FLOWERS)
                b.face([(x0, gy(x0, z0) + 0.5, z0), (x0 + s * 11, gy(x0, z0) + 0.5, z0), (x0 + s * 11, gy(x0, z0) + 0.5, z0 + 10),
                        (x0, gy(x0, z0) + 0.5, z0 + 10)], PAINT, col, d=(0, 1, 0))
    # the meadows of clover and heather outside the hedge, for the bees
    for k in range(14):
        a = rng.uniform(-1.2, 1.2) + (0 if k % 2 else math.pi)
        r0 = rng.uniform(176, 205)
        cx, cz = P(a, r0)
        col = rng.choice([(0.74, 0.46, 0.62), (0.62, 0.42, 0.6), (0.9, 0.86, 0.8)])
        pts = [(cx + rng.uniform(10, 16) * math.cos(t), cz + rng.uniform(7, 12) * math.sin(t))
               for t in [math.tau * i / 9 for i in range(9)]]
        b.face([(x, gy(x, z) + 0.6, z) for x, z in pts], PAINT, col, d=(0, 1, 0))
    # a few trees in the garth, and a paddock fence with the horses' shelter
    for x, z in ((-86, 66), (86, 70), (-30, -80), (60, -60)):
        tree(b, x, gy(x, z), z, rng.uniform(14, 18), rng.uniform(6, 8), rng.choice(GREENS))
    pad = [(-150, -60), (-100, -142), (-30, -152)]
    for (ax, az), (bx, bz) in zip(pad[:-1], pad[1:]):
        for t in range(0, 11):
            x, z = ax + (bx - ax) * t / 10, az + (bz - az) * t / 10
            beam(b, (x, gy(x, z) - 1, z), (x, gy(x, z) + 2.4, z), 0.35, TIMBER, LOG_DARK)
        beam(b, (ax, gy(ax, az) + 1.9, az), (bx, gy(bx, bz) + 1.9, bz), 0.28, TIMBER, LOG)
    return b, (440, 440), 30


# ============================================================ the Men of the North
def stone_house(b, x, y, z, yaw, rng, w=None, d=None, h=None, roof=None):
    """A house of the Bree-folk (FR I-9): grey stone walls, a steep thatch, a chimney at the gable, lit windows."""
    w = w or rng.uniform(8, 10)
    d = d or rng.uniform(13, 18)
    h = h or rng.uniform(4.5, 6.5)
    f = Frame(x, y, z, yaw)
    wall = mul((0.78, 0.74, 0.68), rng.uniform(0.9, 1.05))
    roof = roof or mul(rng.choice([(0.86, 0.72, 0.46), (0.78, 0.64, 0.42), (0.7, 0.58, 0.4)]), rng.uniform(0.92, 1.04))
    gable(b, f, w, d, h, rng.uniform(48, 54), STONE, THATCH, wall, roof, over=1.0)
    s = rng.choice((-1, 1))
    t = math.tan(math.radians(50))
    obox(b, f, -1.0, 1.0, h, h + w / 2 * t + 1.6, s * d / 2 - 1.8, s * d / 2, STONE, mul(wall, 0.9))
    for k in range(max(1, int(d / 6))):                                    # windows along the eaves' side (+X)
        wz = -d / 2 + (k + 0.5) * d / max(1, int(d / 6))
        obox(b, f, w / 2, w / 2 + 0.06, 1.6, 3.0, wz - 0.7, wz + 0.7, PAINT, LAMP if rng.random() < 0.4 else (0.12, 0.1, 0.09))
    return f, w, d


def village_northmen():
    """A village of Men of the North (FR I-9, I-11: the Bree-land's Staddle, Combe and Archet; and the Edain's
    villages of the First Age): grey stone houses under steep thatch along a winding lane, their gardens behind dry
    stone walls and hedges, the green with its great tree and well, a smithy, barns and ricks, a few hobbit-holes in the
    bank above (Staddle's hobbits), fields and paddocks beyond hedges. Original design."""
    b = B(857)
    rng = b.rng
    E = 150.0

    def raw(x, z):
        return 1.0 * fbm(x, z, 50, 3, 2.0) + bank(x, z, -62, -40, 90, H=12, back=40)
    ground = faded(raw, -E, E, -E, E, 30)

    def paint(x, z, y, n):
        v = 0.9 + 0.12 * fbm(x, z, 30, 3, 4.0)
        return GRASSP, mul((0.56, 0.64, 0.36), v * (0.86 + 0.14 * n.y))
    field(b, -E, E, -E, E, 32, 32, ground, paint)

    def gy(x, z):
        return ground(x, z) + LIFT
    lane = chaikin([(-150, 34), (-96, 22), (-44, 26), (0, 10), (50, -6), (100, -2), (150, -16)], 2)
    ribbon(b, lane, 7, ground, PAINT, (0.4, 0.33, 0.24), lift=0.6, step=5)
    up = chaikin([(4, 10), (12, -30), (2, -70)], 2)
    ribbon(b, up, 4.5, ground, PAINT, (0.4, 0.33, 0.24), lift=0.55, step=5)
    # the green, its great tree and the well
    tree(b, -20, gy(-20, 54), 54, 22, 10, (0.3, 0.46, 0.2))
    cyl(b, 6, 46, 2.2, gy(6, 46) - 1, gy(6, 46) + 1.2, 10, STONE, (0.7, 0.66, 0.6))
    for s in (-1, 1):
        beam(b, (6 + s * 2, gy(6, 46), 46), (6 + s * 2, gy(6, 46) + 4.2, 46), 0.25, PAINT, (0.36, 0.26, 0.18))
    b.face([(-2, gy(6, 46) + 4.6, 46), (14, gy(6, 46) + 4.6, 46), (6, gy(6, 46) + 6.4, 43), (6, gy(6, 46) + 6.4, 49)][:3],
           THATCH, (0.8, 0.66, 0.42), d=(0, 1, 0))
    placed = [(-20, 54, 14), (6, 46, 6)]
    # houses along the lane, gable or eaves to it, gardens behind walls
    for poly, sides in ((lane, (-1, 1)), (up, (-1, 1))):
        carry = rng.uniform(0, 8)
        for (ax, az), (cx_, cz_) in zip(poly[:-1], poly[1:]):
            L = math.hypot(cx_ - ax, cz_ - az)
            if L < 1e-6:
                continue
            tx, tz = (cx_ - ax) / L, (cz_ - az) / L
            s = carry
            while s < L:
                for side in sides:
                    if rng.random() < 0.2:
                        continue
                    o = rng.uniform(13, 17)
                    x, z = ax + tx * s + tz * side * o, az + tz * s - tx * side * o
                    if abs(x) > 128 or abs(z) > 128 or any(math.hypot(x - px, z - pz) < pr + 9 for px, pz, pr in placed):
                        continue
                    yaw = math.atan2(-tz * side, tx * side) + (math.pi / 2 if rng.random() < 0.5 else 0)
                    f, w, d = stone_house(b, x, gy(x, z), z, yaw + rng.uniform(-0.06, 0.06), rng)
                    placed.append((x, z, max(w, d) / 2 + 1))
                    bx_, bz_ = x + tz * side * 14, z - tx * side * 14            # the garden wall behind
                    hedge(b, [(bx_ - tx * 9, bz_ - tz * 9), (bx_ + tx * 9, bz_ + tz * 9)], ground, h=2.2, wd=2.0)
                s += rng.uniform(16, 24)
            carry = s - L
    # the smithy by the green, a barn and ricks
    sf, _, _ = stone_house(b, -58, gy(-58, 66), 66, 0.3, rng, w=10, d=14, h=4.5, roof=(0.42, 0.4, 0.4))
    cyl(b, -52, 66, 1.2, gy(-52, 66) + 4, gy(-52, 66) + 12, 6, STONE, (0.5, 0.48, 0.46))
    gable(b, Frame(80, gy(80, 52), 52, 0.2), 12, 26, 5, 48, PAINT, THATCH, (0.46, 0.34, 0.24), (0.84, 0.7, 0.44))
    for x, z in ((100, 70), (108, 58), (-96, 78)):
        cone(b, x, z, 3.6, gy(x, z) - 0.5, gy(x, z) + 7.5, 8, THATCH, (0.88, 0.74, 0.44))
    placed += [(-58, 66, 12), (80, 52, 16), (100, 66, 12)]
    # Staddle's hobbit-holes in the bank above: round doors in faces of stone, gardens before them
    for x in (-70, -46, -22, 2):
        zf = -63 - 3 * math.sin(x * 0.045)
        yb = gy(x, zf) - 0.6
        f = Frame(x, yb, zf, 0)
        outline = [(-6, -3), (6, -3)] + [(6 * math.cos(a), 3.5 + 3.5 * math.sin(a)) for a in [math.pi * k / 8 for k in range(9)]]
        b.face([f(u, v, 0.4) for u, v in outline], PAINT, (0.68, 0.62, 0.5), d=f(0, 0, 1) - f(0, 0, 0))
        _fdisc(b, f, 0, 2.2, 0.5, 2.0, rng.choice([(0.16, 0.38, 0.18), (0.6, 0.18, 0.13), (0.2, 0.3, 0.56)]))
        for u in (-3.9, 3.9):
            _fdisc(b, f, u, 2.8, 0.5, 0.8, LAMP, n=8)
    # trees about the village and fields beyond hedges
    for k in range(7):
        a = rng.uniform(0, math.tau)
        r0 = rng.uniform(100, 118)
        hedge(b, [P(a, r0), P(a + rng.uniform(0.25, 0.45), r0 + rng.uniform(-8, 8))], ground, rng=rng)
    for _ in range(46):
        x, z = rng.uniform(-140, 140), rng.uniform(-140, 140)
        if any(math.hypot(x - px, z - pz) < pr + 6 for px, pz, pr in placed) or rng.random() < 0.3:
            continue
        if min(math.hypot(x - lx, z - lz) for lx, lz in lane) < 10:
            continue
        tree(b, x, gy(x, z), z, rng.uniform(10, 16), rng.uniform(4.2, 6.2), rng.choice(GREENS),
             kind=rng.choice(["round", "round", "tall"]))
    return b, (300, 300), 22
