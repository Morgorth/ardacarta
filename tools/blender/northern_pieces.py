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
STRAW = (0.62, 0.47, 0.22)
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
    n, L = max(3, int(d / 7)), d + 2 * over                               # the thatch: laid in courses, thick at the eaves, no two bundles alike
    for s in (-1, 1):
        for r in range(4):
            for k in range(n):
                q = []
                for t, z in ((r, k), (r, k + 1), (r + 1, k + 1), (r + 1, k)):
                    low = t == r and r                                    # (each course's foot lies over the one below)
                    u = 1 - t / 4 + (0.035 if low else 0)
                    q.append(f(s * (w / 2 + over) * u, ey + (ry - ey) * (1 - u) + (0.45 if low else 0), -L / 2 + L * z / n))
                b.face(q, THATCH, mul(roof_col, (0.84 if s < 0 else 1.0) * (0.88 + 0.045 * r) * b.rng.uniform(0.86, 1.12)), away=f(0, h - 2, 0))
        e = [f(s * (w / 2 + over), ey, -L / 2), f(s * (w / 2 + over), ey, L / 2), f(s * (w / 2 + over - 0.5), ey - 1.0, L / 2), f(s * (w / 2 + over - 0.5), ey - 1.0, -L / 2)]
        b.face(e, THATCH, mul(roof_col, 0.6), away=f(0, h - 2, 0))
        for q in (-1, 1):                                                 # gable-boards crossing at the peak, horned
            z = q * (L / 2 + 0.1)
            beam(b, tuple(f(s * (w / 2 + over), ey - 0.5, z)), tuple(f(-s * w * 0.09, ry + w * 0.09 * t + 0.3, z)), 0.55 + w * 0.012, TIMBER, LOG_DARK)
    beam(b, tuple(f(0, ry + 0.2, -L / 2)), tuple(f(0, ry + 0.2, L / 2)), 0.9, TIMBER, LOG_DARK)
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
    log_hall(b, hall, 34, 104, 12, 46, (0.5, 0.38, 0.19), wall_col=(0.3, 0.2, 0.12), louvre=True)
    for s in (-1, 1):
        wing = Frame(s * 58, gy(s * 58, 30), 30, 0)
        log_hall(b, wing, 22, 66, 9, 47, (0.46, 0.35, 0.18), wall_col=(0.3, 0.2, 0.12))
    # the porch along the hall's front on pillars of single tree-trunks, under a lean-to of thatch
    for m in range(11):
        u = -45 + m * 9
        if abs(u) > 4:
            beam(b, (u, HY - 1, 16.5), (u, HY + 7.6, 16.5), 1.5, TIMBER, (0.24, 0.16, 0.095))
    b.face([(-49, HY + 7.4, 18.4), (49, HY + 7.4, 18.4), (49, HY + 11.6, 6.5), (-49, HY + 11.6, 6.5)], THATCH, (0.44, 0.335, 0.17), d=(0, 1, 0.3))
    b.face([(-49, HY + 7.4, 18.4), (49, HY + 7.4, 18.4), (49, HY + 6.5, 18.2), (-49, HY + 6.5, 18.2)], THATCH, (0.28, 0.21, 0.11), d=(0, 0, 1))
    for u in (-34, -20, 20, 34):                                         # windows lit, the door between
        obox(b, Frame(u, HY, 7.05, 0), -2.2, 2.2, 3.0, 6.2, -0.05, 0.3, PAINT, LAMP)
    obox(b, Frame(0, HY, 7.05, 0), -4, 4, 0, 7.4, -0.05, 0.4, PAINT, (0.06, 0.04, 0.03))
    # Beorn himself by the woodpile with his great axe, black-bearded; a huge black bear on the way beyond the gate; his horses
    # and ponies, his long-bodied grey dogs, his snow-white sheep
    from vales import horse
    def bear(x, z, yaw, s_):
        f = Frame(x, gy(x, z), z, yaw)
        FUR = (0.045, 0.035, 0.03)
        for q in (-1, 1):
            for w_ in (-3.2, 3.0):
                beam(b, f(q * 1.7 * s_, -0.5, w_ * s_), f(q * 1.5 * s_, 4 * s_, w_ * s_), 2.0 * s_, PAINT, FUR)
        ico(b, f(0, 5.6 * s_, -0.4 * s_), 3.3 * s_, PAINT, FUR, squash=(0.95, 0.95, 1.6), jitter=0.12)
        ico(b, f(0, 7.0 * s_, 3.2 * s_), 2.7 * s_, PAINT, mul(FUR, 1.2), squash=(1, 0.95, 1.1), jitter=0.12)
        ico(b, f(0, 6.8 * s_, 6.4 * s_), 1.8 * s_, PAINT, FUR, jitter=0.08)
        ico(b, f(0, 6.3 * s_, 8.0 * s_), 0.95 * s_, PAINT, (0.16, 0.1, 0.06), squash=(0.9, 0.8, 1.2), jitter=0.05)
        for q in (-1, 1):
            ico(b, f(q * 1.3 * s_, 8.3 * s_, 6.0 * s_), 0.6 * s_, PAINT, FUR, jitter=0)
    bear(26, 205, 0.7, 1.9)
    bear(-16, 214, 2.4, 1.4)
    by = gy(-24, 36)
    cone(b, -24, 36, 3.6, by, by + 8.5, 8, PAINT, (0.27, 0.17, 0.09))
    ico(b, (-24, by + 8.2, 36), 2.9, PAINT, (0.27, 0.17, 0.09), squash=(1.25, 0.8, 0.8), jitter=0.05)
    ico(b, (-24, by + 11.6, 36), 1.8, PAINT, (0.55, 0.36, 0.24), jitter=0.04)
    ico(b, (-24, by + 12.3, 35.6), 2.1, PAINT, (0.04, 0.03, 0.025), squash=(1, 0.8, 1), jitter=0.1)
    ico(b, (-24, by + 9.9, 37.3), 1.6, PAINT, (0.04, 0.03, 0.025), squash=(1, 1.4, 0.6), jitter=0.1)
    beam(b, (-19.4, by, 38), (-19.4, by + 10, 38), 0.6, PAINT, (0.2, 0.13, 0.07))
    obox(b, Frame(-18, by + 8, 38, 0), -1.6, 1.8, 0, 3, -0.3, 0.3, PAINT, (0.4, 0.41, 0.43))
    for m in range(14):                                                   # the great oak-log he is lopping, and the wood stacked
        beam(b, (-40 + (m % 5) * 2.4 + (m // 5) * 1.2, by + 1.1 + (m // 5) * 2.0, 30), (-40 + (m % 5) * 2.4 + (m // 5) * 1.2, by + 1.1 + (m // 5) * 2.0, 44), 2.1, TIMBER, mul((0.32, 0.22, 0.13), rng.uniform(0.8, 1.2)))
    for x, z, yaw, c in ((-120, -100, 0.6, (0.7, 0.68, 0.62)), (-106, -112, 2.2, (0.2, 0.12, 0.06)), (-92, -98, 1.2, (0.3, 0.17, 0.07)), (-74, -126, 4.0, (0.08, 0.07, 0.065)), (14, 48, 1.9, (0.34, 0.2, 0.09)), (92, 0, 2.6, (0.16, 0.1, 0.055))):
        horse(b, x, gy(x, z), z, yaw, 4.6, c)
    for m in range(16):
        x, z = 74 + 34 * rng.random(), -52 + 46 * rng.random()
        ico(b, (x, gy(x, z) + 2.4, z), 1.9, PAINT, (0.75, 0.73, 0.68), squash=(0.9, 0.85, 1.35), jitter=0.15)
        ico(b, (x + 0.4, gy(x, z) + 3.0, z + 2.6), 0.8, PAINT, (0.12, 0.1, 0.09), jitter=0.05)
    # barns, stables and sheds of unshaped logs beyond, thatched
    for x, z, yaw, w, d, h in ((-108, -72, 0.25, 16, 40, 6.0), (102, -80, -0.3, 16, 44, 6.0), (-120, 30, 1.45, 14, 32, 5.0),
                               (118, 24, -1.5, 14, 30, 5.0), (-62, -110, 1.6, 12, 24, 4.5), (40, -118, 1.5, 12, 22, 4.5)):
        log_hall(b, Frame(x, gy(x, z), z, yaw), w * 1.15, d * 1.1, h * 1.25, 46, mul((0.46, 0.35, 0.18), rng.uniform(0.85, 1.1)), wall_col=(0.28, 0.19, 0.115))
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
    from shire_halls import beds
    for s in (-1, 1):
        for k in range(6):
            x0 = s * (36 + k * 14)
            for j in range(3):
                z0 = 64 + j * 9
                if math.hypot(x0, z0) > RH - 20:
                    continue
                beds(b, Frame(x0, gy(x0, z0), z0, 0), -5.5, 5.5, 0, 5.5, step=3.6)
    # the meadows of clover and heather outside the hedge, for the bees: low clumps in drifts
    for k in range(14):
        a = rng.uniform(-1.2, 1.2) + (0 if k % 2 else math.pi)
        cx, cz = P(a, rng.uniform(176, 205))
        col = rng.choice([(0.42, 0.17, 0.32), (0.34, 0.16, 0.36), (0.62, 0.56, 0.46)])
        for _ in range(16):
            t, r = rng.uniform(0, math.tau), 13 * math.sqrt(rng.random())
            x, z = cx + r * math.cos(t), cz + 0.7 * r * math.sin(t)
            cone(b, x, z, rng.uniform(0.9, 1.6), gy(x, z) - 0.2, gy(x, z) + rng.uniform(0.9, 1.5), 5, PAINT, mul(col, rng.uniform(0.8, 1.15)))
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
