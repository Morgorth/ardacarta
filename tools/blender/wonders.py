"""The wonders of the Third Age that are land or stone more than town: Mount Doom, the Pillars of the Kings. Listed in make_map_free.py (which imports this module lazily);
same conventions: real metres, +Y up, front +Z, at most 4 materials. Original designs, worked out from the text only; nothing is copied from films, games or paintings."""
import math

from mathutils import Vector

from landkit import Land, limb, loft
from make_map_free import B, GLOW, PAINT, ROCK, Frame, beam, fbm, ico, mul, obox, smooth

ASH = (0.15, 0.138, 0.136)                    # the ash of Gorgoroth
CLINKER = (0.078, 0.07, 0.074)              # burnt rock
FIRE = (1.0, 0.33, 0.045)


# ============================================================ Mount Doom
DOOM_R, SHOULDER, SUMMIT = 5300.0, 4260.0, 6490.0      # in the map's own relief: 4.74 times as tall as broad (3,000 ft of base and half as high again of cone, RotK VI-3)


def _doom_foot(a):
    return DOOM_R * (1 + 0.09 * math.sin(3 * a + 0.8) + 0.06 * math.sin(5 * a + 2.1) + 0.035 * math.sin(11 * a))


def _doom(x, z):
    r, a = math.hypot(x, z), math.atan2(z, x)
    ca, sa = math.cos(a), math.sin(a)
    rib = abs(fbm(2600 * ca, 2600 * sa, 420, 3, 3.0))                         # gullies down the slopes, the same from top to bottom
    if r < 330:                                                               # the crater, its floor of fire
        return SUMMIT - 760 + 420 * smooth(180, 330, r)
    if r < 1180:
        t = (r - 330) / 850
        h = SHOULDER - 160 + (SUMMIT - SHOULDER + 160) * (1 - t) ** 0.86
        jag = 1 - smooth(330, 600, r)                                         # the jagged rim, broken down on the south-west
        h += jag * (520 * fbm(900 * ca, 900 * sa, 210, 3, 8.0) - 900 * max(0.0, math.cos(a - 2.5)) ** 10)
        h -= 620 * (rib - 0.12) * smooth(360, 800, r)
    else:
        t = min(1.0, (r - 1180) / (_doom_foot(a) - 1180))                     # the great base, its shoulders confused and tumbled
        h = (SHOULDER - 160) * (1 - smooth(0.02, 1.02, t ** 0.78)) + 60 * (1 - t)
        lump = 1500 * fbm(x, z, 950, 3, 5.0) + 560 * fbm(x, z, 340, 2, 9.0)
        h += (lump - 700 * (rib - 0.12)) * smooth(0.0, 0.12, t) * (1 - smooth(0.55, 1.0, t)) + 0.3 * lump * smooth(0.5, 0.7, t) * (1 - t)
        h = max(h, -40 + 330 * (1 - t))
    return h - 420 * smooth(0.86, 1.0, r / _doom_foot(a))


def orodruin():
    """RotK VI-3 'Mount Doom': the confused and tumbled shoulders of its great base rose maybe three thousand feet above the plain, and above them, half as high again, its tall
    central cone, like a vast oast or chimney capped with a jagged crater. Slopes of ash and clinker, fires welling from its sides. Sauron's Road comes from Barad-dûr by a long
    sloping causeway up on to the Mountain's eastern side, then turning and encircling all its wide girth from south to north climbs, high in the upper cone but still far from the
    summit, to a dark entrance that gazes back east: the Sammath Naur, the Chambers of Fire. The model's +X is that east. Drawn in the map's own relief. Original design."""
    b = B(9901)
    rng = b.rng
    b.uv_k = 26.0

    def paint(m, n):
        r = math.hypot(m.x, m.z)
        if r < 250:
            return GLOW, mul(FIRE, rng.uniform(0.75, 1.1))
        v = 0.86 + 0.3 * n.y + 0.14 * n.x + 0.5 * fbm(m.x + m.y * 0.4, m.z - m.y * 0.4, 520, 3, 4.0)
        ash = n.y > 0.55 + 0.3 * fbm(m.x, m.z, 500, 2, 6.0)
        if r < 520:                                                           # the rim, scorched
            return ROCK, mul((0.11, 0.06, 0.05), v)
        return ROCK, mul(ASH if ash else CLINKER, v * (1.0 + 0.1 * math.sin(m.y / 95)))
    rings = [0, 120, 240, 300, 345, 400, 470, 550, 640, 730, 820, 910, 1000, 1090, 1180, 1290, 1420, 1560] + [("t", k / 21) for k in range(1, 22)]
    # (the base's rings follow its uneven foot: a share of the way from the cone's root out to it)
    Rm = 1560.0
    span = DOOM_R - Rm

    def shape(x, z):                                                          # rings laid out on a true circle, read on the uneven one
        return _doom(x, z)
    land = Land(b, shape, [r if not isinstance(r, tuple) else Rm + span * 1.17 * r[1] for r in rings], 150, paint, jitter=0.014)
    at = land.at

    # ---- the road: the causeway from the east, round by south, west and north, to the door in the east again
    door_y = 5330.0
    way = land.spiral(0.16, math.tau - 0.02, 1500.0, door_y, 230, 84.0, (0.2, 0.175, 0.16), (0.12, 0.11, 0.11), 420.0, 5000.0, rise=0.95, over=230, road_mat=ROCK, dig=60.0, seek=22.0, calm=26)
    x0, y0, z0 = way[0]
    n = 34                                                                    # the causeway on its long embankment
    L = [(6500 + (x0 - 6500) * k / n, -60 + (y0 + 60) * smooth(0, 1, k / n) ** 1.0, 120 + (z0 - 120) * smooth(0.2, 1, k / n)) for k in range(n + 1)]
    L = [(x, max(y, at(x, z) + 26), z) for x, y, z in L]
    for p, q in zip(L, L[1:]):
        w = 46
        b.face([(p[0], p[1], p[2] - w), (p[0], p[1], p[2] + w), (q[0], q[1], q[2] + w), (q[0], q[1], q[2] - w)], ROCK, mul((0.2, 0.175, 0.16), rng.uniform(0.92, 1.05)), d=(0, 1, 0))
        for s in (-1, 1):
            foot = lambda c: min(c[1] - 10, at(c[0], c[2] + s * w * 2.2)) - 60           # noqa: E731, B023
            b.face([(p[0], p[1], p[2] + s * w), (q[0], q[1], q[2] + s * w), (q[0], foot(q), q[2] + s * w * 2.2), (p[0], foot(p), p[2] + s * w * 2.2)], ROCK, mul((0.115, 0.105, 0.105), rng.uniform(0.88, 1.1)), d=(0, 0.4, s))
    # ---- the Sammath Naur: a gulf of a doorway in the side of the cone, fire far within
    ex, ey, ez = way[-1]
    r = 0
    while at(r + 420, ez) > ey + 60 and r < 1400:
        r += 14
    fx = r + 420
    f = Frame(fx - 30, ey, ez, math.pi / 2)
    obox(b, f, -230, 230, -160, 0, -60, 170, ROCK, (0.12, 0.11, 0.11))        # the threshold
    D = (0.075, 0.068, 0.072)
    for s in (-1, 1):
        loft(b, [[f(s * u, y, w) for u, w in ((96 - 6 * t, 118 - 40 * t), (210 - 40 * t, 90 - 30 * t), (240 - 50 * t, -120), (80, -120))] for y, t in ((-60, 0), (170, 0.4), (400, 1.0))], ROCK, D)
        loft(b, [[f(s * u, y, w) for u, w in ((190, 150), (300, 110), (320, -60), (180, -60))] for y in (-90, 60)] + [[f(s * u, 330, w) for u, w in ((230, 60), (262, 40), (262, 0), (226, 0))]], ROCK, mul(D, 1.2))
    loft(b, [[f(u, y, w) for y, w in ((330, 105), (430, 60), (520, -120), (330, -120))] for u in (-190, 0, 190)], ROCK, mul(D, 1.15))
    b.face([f(-92, -10, 6), f(92, -10, 6), f(84, 340, 6), f(-84, 340, 6)], GLOW, (0.85, 0.2, 0.02), d=(1, 0, 0))
    for s in (-1, 1):                                                         # the dark walls of the passage, the glow between them
        b.face([f(s * 94, -10, 9), f(s * 38, -10, 8), f(s * 60, 340, 8), f(s * 94, 340, 9)], ROCK, (0.03, 0.02, 0.02), d=(1, 0, 0))
    b.face([f(-94, 340, 9), f(94, 340, 9), f(60, 250, 8.5), f(-60, 250, 8.5)], ROCK, (0.03, 0.02, 0.02), d=(1, 0, 0))
    # ---- the fires: rivers down from the broken rim and from rents in the sides; cracks among the shoulders
    for a, r, n, w in ((2.5, 385, 74, 150), (2.02, 560, 46, 96), (3.05, 700, 60, 110), (4.3, 620, 40, 92), (5.4, 1300, 40, 96), (1.0, 900, 52, 100), (0.45, 1500, 24, 84)):
        p = land.fall(r * math.cos(a), r * math.sin(a), 62, n, stop=60)
        w0 = lambda t, w=w: w * (0.55 + 0.75 * t) * (1 - smooth(0.86, 1.0, t) * 0.8)     # noqa: E731
        land.lay(p, w0, GLOW, FIRE, 24, step=36, across=2, sunk=8, vary=0.16, clear=4)
    for _ in range(26):
        a, r = rng.uniform(0, math.tau), rng.uniform(1700, 4700)
        x, z = r * math.cos(a), r * math.sin(a)
        if abs(math.atan2(math.sin(a), math.cos(a))) < 0.2 and r > 2200:
            continue
        d = rng.uniform(0, math.tau)
        line = [(x, z)]
        for _k in range(rng.randint(3, 6)):
            d += rng.uniform(-0.7, 0.7)
            line.append((line[-1][0] + 130 * math.cos(d), line[-1][1] + 130 * math.sin(d)))
        land.lay(line, lambda t: 16 + 60 * math.sin(math.pi * min(1, max(0, t))), GLOW, mul(FIRE, 0.9), 16, step=40, across=1, soften=1, sunk=30, clear=2)
    # ---- blocks fallen from the cone, spires of clinker about the rim
    for _ in range(170):
        a, r = rng.uniform(0, math.tau), rng.uniform(1200, 5000)
        x, z = r * math.cos(a), r * math.sin(a)
        if at(x, z) < 20 or (abs(z) < 260 and x > 0):
            continue
        s = rng.uniform(45, 125) * (1.2 if r < 2600 else 0.9)
        ico(b, (x, at(x, z) + s * 0.1, z), s, ROCK, mul(CLINKER, rng.uniform(0.8, 1.5)), squash=(1, rng.uniform(0.7, 1.5), 1), jitter=0.3)
    for k in range(15):
        a = math.tau * k / 15 + rng.uniform(-0.12, 0.12)
        if math.cos(a - 2.5) > 0.86:
            continue
        x, z = 372 * math.cos(a), 372 * math.sin(a)
        ico(b, (x, at(x, z) + 40, z), rng.uniform(60, 100), ROCK, mul((0.09, 0.055, 0.05), rng.uniform(0.8, 1.2)), squash=(0.8, rng.uniform(1.6, 2.8), 0.8), jitter=0.26)
    b.ao = {"reach": 420}
    return b, (2 * DOOM_R, 2 * DOOM_R), 1370


# ============================================================ the Argonath
KING = (0.72, 0.7, 0.65)                     # (they face north, and stand always in the shade)


def _king(b, f, H, turn):
    """A king of Númenor in stone, `H` tall on the frame `f` (facing +w): long robe and mantle, mail and surcoat, helm and crown; his left hand raised, palm outward, in warning,
    in his right an axe. `turn`: -1 or 1, small differences between the brothers."""
    rng = b.rng
    n = 22

    def tone(p):
        q = p - f.o
        return (0.8 + 0.26 * min(1.0, max(0.0, q.y / H))) * (0.95 + 0.34 * fbm(p.x * 1.3 + p.y, p.y * 0.7 - p.z, 13, 3, 3.0 + turn)) * (1 - 0.2 * smooth(0.12, 0.3, fbm(p.x * 2.2, p.y * 0.28 + 40 * turn, 9, 2, 14.0)))
    up = lambda x, y, z: f(x * H, y * H, z * H)                               # noqa: E731

    def ring(y, rx, rz, z=0.0, x=0.0, fold=0.0, k=9, ph=0.0, sq=1.0):
        P = []
        for i in range(n):
            a = math.tau * i / n
            c, s = math.cos(a), math.sin(a)
            e = 1 + fold * (0.5 + 0.5 * math.cos(k * a + ph))
            P.append(up(x + rx * e * math.copysign(abs(c) ** sq, c), y, z + rz * e * math.copysign(abs(s) ** sq, s)))
        return P
    S, M = ROCK, KING
    # the robe in deep folds, a girdle, the mail over the breast, broad shoulders
    loft(b, [ring(0.0, 0.142, 0.118, 0.01, fold=0.16, k=11), ring(0.14, 0.128, 0.106, 0.006, fold=0.15, k=11, ph=0.2), ring(0.32, 0.112, 0.092, 0.0, fold=0.11, k=11, ph=0.3), ring(0.47, 0.094, 0.076, fold=0.05, k=11)],
         S, M, tone=tone)
    loft(b, [ring(0.465, 0.1, 0.083), ring(0.475, 0.106, 0.089), ring(0.498, 0.106, 0.089), ring(0.508, 0.099, 0.082)], S, mul(M, 1.2), tone=tone)
    loft(b, [ring(0.5, 0.094, 0.078), ring(0.6, 0.108, 0.086, 0.004), ring(0.7, 0.128, 0.09, 0.0), ring(0.765, 0.135, 0.076, -0.004), ring(0.8, 0.09, 0.06, -0.006), ring(0.825, 0.045, 0.043, 0.0)], S, mul(M, 1.04), tone=tone)
    # the surcoat's front, falling from the breast to the knee, the White Tree's stem and boughs upon it (seven stars above)
    P = [(-0.052, 0.735, 0.092), (0.052, 0.735, 0.092), (0.056, 0.5, 0.103), (0.072, 0.17, 0.142), (0.0, 0.125, 0.15), (-0.072, 0.17, 0.142), (-0.056, 0.5, 0.103)]
    mid = [(0, 0.735, 0.102), (0, 0.5, 0.114), (0, 0.125, 0.156)]
    for s in (-1, 1):
        b.face([up(0, 0.735, 0.102), up(s * 0.052, 0.735, 0.09), up(s * 0.056, 0.5, 0.1), up(0, 0.5, 0.114)], S, mul(M, 1.16), d=f(0, 0.1, 1) - f(0, 0, 0))
        b.face([up(0, 0.5, 0.114), up(s * 0.056, 0.5, 0.1), up(s * 0.072, 0.17, 0.138), up(0, 0.125, 0.158)], S, mul(M, 1.12), d=f(0, 0, 1) - f(0, 0, 0))
        b.face([up(s * 0.052, 0.735, 0.09), up(s * 0.056, 0.5, 0.1), up(s * 0.056, 0.5, 0.06), up(s * 0.052, 0.735, 0.06)], S, mul(M, 0.7), d=f(s, 0, 0) - f(0, 0, 0))
        b.face([up(s * 0.056, 0.5, 0.1), up(s * 0.072, 0.17, 0.138), up(s * 0.072, 0.17, 0.08), up(s * 0.056, 0.5, 0.06)], S, mul(M, 0.7), d=f(s, 0, 0) - f(0, 0, 0))
    del P, mid
    T = mul(M, 0.62)
    beam(b, up(0, 0.525, 0.117), up(0, 0.66, 0.109), 0.0055 * H, S, T)
    for s in (-1, 1):
        for y0, x1, y1 in ((0.575, 0.034, 0.625), (0.605, 0.028, 0.665), (0.64, 0.016, 0.69)):
            beam(b, up(0, y0, 0.114), up(s * x1, y1, 0.106 - 0.1 * x1), 0.0038 * H, S, T)
    # the mantle, open before, falling from the shoulders behind to the ground
    A0, A1, m = math.pi * 0.93, math.pi * 2.07, 16
    rows = []
    for y, rx, rz, z in ((0.79, 0.118, 0.07, -0.012), (0.72, 0.15, 0.1, -0.012), (0.5, 0.15, 0.112, -0.02), (0.25, 0.172, 0.142, -0.03), (0.0, 0.2, 0.178, -0.04)):
        fd = 0.03 + 0.12 * (1 - y / 0.8)
        rows.append([up(rx * (1 + fd * math.cos(k * 2.6)) * math.cos(A0 + (A1 - A0) * k / m), y, z + rz * (1 + fd * math.cos(k * 2.6)) * math.sin(A0 + (A1 - A0) * k / m)) for k in range(m + 1)])
    for r0, r1 in zip(rows, rows[1:]):
        for k in range(m):
            q = [r0[k], r0[k + 1], r1[k + 1], r1[k]]
            c = sum((Vector(p) for p in q), Vector()) / 4
            axis = f(0, c.y - f.o.y, 0)
            for tri in ((q[0], q[1], q[2]), (q[0], q[2], q[3])):
                b.face(tri, S, mul(M, 0.86 * tone(c)), away=axis)
                b.face(tri, S, mul(M, 0.42), to=axis)
    # shoulder-pieces
    for s in (-1, 1):
        loft(b, [ring(0.738, 0.04, 0.052, -0.004, s * 0.13), ring(0.766, 0.047, 0.057, -0.004, s * 0.13), ring(0.79, 0.034, 0.042, -0.004, s * 0.118), ring(0.8, 0.012, 0.016, -0.004, s * 0.11)], S, mul(M, 1.14), tone=tone)
    # ---- the left arm (the viewer's right as he faces us), lifted, palm out
    el, wr = (0.196, 0.66, 0.075), (0.182, 0.815, 0.142)
    limb(b, [up(0.138, 0.752, 0.0), up(0.175, 0.7, 0.035), up(*el)], [0.043 * H, 0.044 * H, 0.043 * H], S, M, tone=tone)
    limb(b, [up(*el), up(0.19, 0.735, 0.108), up(*wr)], [0.044 * H, 0.038 * H, 0.026 * H], S, M, tone=tone)
    loft(b, [[up(el[0] + 0.05 * math.cos(a) * k, el[1] - 0.012 - d, el[2] + 0.05 * math.sin(a) * k) for a in [math.tau * i / 8 for i in range(8)]] for k, d in ((0.9, 0.0), (0.8, 0.06), (0.35, 0.13))], S, mul(M, 0.92), tone=tone)     # the sleeve's fall
    px, py, pz = wr
    loft(b, [[up(px + u * w, py + v, pz + 0.004 + t) for u, t in ((-1, 0.013), (1, 0.013), (1, -0.013), (-1, -0.013))] for v, w in ((0.0, 0.021), (0.03, 0.031), (0.062, 0.034), (0.07, 0.032))], S, mul(M, 1.18))
    for k in range(4):
        x = px - 0.0245 + 0.0163 * k
        t = (0.052, 0.062, 0.058, 0.044)[k if turn > 0 else 3 - k]
        loft(b, [[up(x + u * 0.0068, py + 0.066 + v, pz + 0.004 + w) for u, w in ((-1, 0.0095), (1, 0.0095), (1, -0.0085), (-1, -0.0085))] for v in (0.0, t * 0.6, t)], S, mul(M, 1.22))
    limb(b, [up(px - 0.026, py + 0.018, pz + 0.006), up(px - 0.047, py + 0.044, pz + 0.01), up(px - 0.053, py + 0.066, pz + 0.01)], [0.009 * H, 0.009 * H, 0.006 * H], S, mul(M, 1.2), n=5)
    # ---- the right arm, bent, the hand on the axe's haft, its head by his shoulder
    ax, az = -0.205, 0.118
    limb(b, [up(-0.138, 0.752, 0.0), up(-0.182, 0.66, 0.0), up(-0.2, 0.565, 0.03)], [0.043 * H, 0.044 * H, 0.04 * H], S, M, tone=tone)
    limb(b, [up(-0.2, 0.565, 0.03), up(-0.205, 0.572, 0.075), up(ax, 0.58, az)], [0.041 * H, 0.034 * H, 0.025 * H], S, M, tone=tone)
    ico(b, up(ax, 0.583, az), 0.029 * H, S, mul(M, 1.16), squash=(1, 1.15, 1), jitter=0.08)
    limb(b, [up(ax, -0.0, az + 0.01), up(ax, 0.5, az), up(ax, 0.93, az)], [0.0115 * H, 0.0115 * H, 0.0115 * H], S, mul(M, 0.82), n=6, tone=tone)
    blade = [(-0.012, 0.9), (-0.05, 0.935), (-0.092, 0.945), (-0.112, 0.885), (-0.112, 0.82), (-0.09, 0.752), (-0.05, 0.768), (-0.012, 0.8)]
    for t in (1, -1):
        for k in range(len(blade) - 1):
            p, q = blade[k], blade[k + 1]
            edge = lambda c: 0.002 if c[0] < -0.085 else 0.011                # noqa: E731
            b.face([up(ax + p[0], p[1], az + t * edge(p)), up(ax + q[0], q[1], az + t * edge(q)), up(ax - 0.004, 0.85, az + t * 0.014)], S, mul(M, 1.24 if t > 0 else 0.95), d=f(0, 0, t) - f(0, 0, 0))
    for k in range(len(blade) - 1):
        p, q = blade[k], blade[k + 1]
        b.face([up(ax + p[0], p[1], az + 0.011), up(ax + q[0], q[1], az + 0.011), up(ax + q[0], q[1], az - 0.011), up(ax + p[0], p[1], az - 0.011)], S, mul(M, 0.9), away=up(ax - 0.05, 0.85, az))
    loft(b, [[up(ax + 0.01 + u, 0.85 + y, az + w) for y, w in ((-0.022 * k, -0.012 * k), (0.022 * k, -0.012 * k), (0.022 * k, 0.012 * k), (-0.022 * k, 0.012 * k))] for u, k in ((0, 1.0), (0.055, 0.12))], S, mul(M, 1.05))    # its spike behind
    # ---- the head: a long grave face, no beard (none of Elros' line wore one, UT), eyes blurred with the years, brows crannied
    hz = 0.012

    def head(y, rx, rz, z=0.0, chin=0.0):
        P = []
        for i in range(n):
            a = math.tau * i / n
            c, s = math.cos(a), math.sin(a)
            P.append(up(rx * c * (1 - chin * max(0, s)), y, hz + z + rz * s))
        return P
    F_ = mul(M, 1.18)
    loft(b, [head(0.81, 0.034, 0.034, -0.006), head(0.842, 0.036, 0.036, -0.002)], S, mul(M, 0.8), tone=tone)
    loft(b, [head(0.834, 0.022, 0.03, 0.012, 0.3), head(0.845, 0.034, 0.043, 0.008, 0.22), head(0.866, 0.043, 0.049, 0.004, 0.12), head(0.892, 0.047, 0.05, 0.0, 0.06), head(0.915, 0.047, 0.05), head(0.935, 0.044, 0.046)], S, F_, tone=tone)
    fz = hz + 0.049
    b.face([up(-0.009, 0.875, fz - 0.002), up(0.009, 0.875, fz - 0.002), up(0, 0.873, fz + 0.016)], S, mul(M, 0.75), d=f(0, -1, 0.2) - f(0, 0, 0))
    for s in (-1, 1):
        b.face([up(s * 0.01, 0.875, fz - 0.003), up(0, 0.873, fz + 0.016), up(0, 0.907, fz + 0.004)], S, mul(M, 1.24), d=f(s, 0.1, 0.8) - f(0, 0, 0))
        b.face([up(s * 0.009, 0.904, fz + 0.0015), up(s * 0.031, 0.902, fz - 0.011), up(s * 0.029, 0.893, fz - 0.0105), up(s * 0.012, 0.892, fz + 0.001)], S, mul(M, 0.3), d=f(0, 0, 1) - f(0, 0, 0))
        limb(b, [up(s * 0.005, 0.908, fz + 0.004), up(s * 0.022, 0.911, fz - 0.003), up(s * 0.037, 0.905, fz - 0.018)], [0.0055 * H, 0.006 * H, 0.004 * H], S, mul(M, 1.12), n=5)
        limb(b, [up(s * 0.042, 0.925, hz + 0.012), up(s * 0.047, 0.88, hz + 0.014), up(s * 0.04, 0.845, hz + 0.018)], [0.014 * H, 0.013 * H, 0.006 * H], S, mul(M, 0.98), n=6, tone=tone)     # the helm's cheek-guards
        limb(b, [up(s * 0.03, 0.9, hz - 0.03), up(s * 0.044, 0.83, hz - 0.03), up(s * 0.05, 0.775, hz - 0.018)], [0.02 * H, 0.02 * H, 0.012 * H], S, mul(M, 0.8), n=6, tone=tone)            # his hair on his shoulders
    b.face([up(-0.014, 0.861, fz - 0.0005), up(0.014, 0.861, fz - 0.0005), up(0.011, 0.857, fz), up(-0.011, 0.857, fz)], S, mul(M, 0.42), d=f(0, 0, 1) - f(0, 0, 0))
    loft(b, [head(0.918, 0.052, 0.055), head(0.93, 0.054, 0.057), head(0.955, 0.05, 0.053), head(0.978, 0.036, 0.038), head(0.992, 0.012, 0.013)], S, mul(M, 1.0), tone=tone)     # the helm
    loft(b, [head(0.92, 0.056, 0.059), head(0.936, 0.058, 0.061)], S, mul(M, 1.25), tone=tone)                                                                                  # the crown, some of its points gone
    gone = {2, 7, 8} if turn > 0 else {4, 5, 10}
    for k in range(13):
        a = math.pi / 2 + math.tau * k / 13
        if k in gone:
            continue
        h = (0.052 if k == 0 else 0.034) * rng.uniform(0.85, 1.05)
        P = [up(0.057 * math.cos(a + d), 0.934, hz + 0.06 * math.sin(a + d)) for d in (-0.17, 0.17)]
        t = up(0.062 * math.cos(a), 0.934 + h, hz + 0.065 * math.sin(a))
        i = up(0.048 * math.cos(a), 0.936, hz + 0.051 * math.sin(a))
        b.face([P[0], P[1], t], S, mul(M, 1.28), away=up(0, 0.93, hz))
        b.face([P[0], t, i], S, mul(M, 0.9), away=up(0.05 * math.cos(a + 0.4), 0.94, hz + 0.05 * math.sin(a + 0.4)))
        b.face([P[1], t, i], S, mul(M, 0.9), away=up(0.05 * math.cos(a - 0.4), 0.94, hz + 0.05 * math.sin(a - 0.4)))
    # his feet
    for s in (-1, 1):
        loft(b, [[up(s * 0.05 + u, y, 0.09 + w) for u, w in ((-0.024 * k, -0.02), (0.024 * k, -0.02), (0.028 * k, 0.05), (0.012 * k, 0.08), (-0.012 * k, 0.08), (-0.028 * k, 0.05))] for y, k in ((-0.004, 1.1), (0.016, 1.0), (0.032, 0.6))], S, mul(M, 0.95))


def argonath():
    """FR II-9 'The Great River': upon great pedestals founded in the deep waters stood two great kings of stone: still with blurred eyes and crannied brows they frowned upon the
    North. The left hand of each was raised palm outwards in gesture of warning; in each right hand there was an axe; upon each head there was a crumbling helm and crown. Isildur and
    Anárion, wrought by Rómendacil II. They look up the river (+Z). The river, its pool and the chasm are the map's own (landforms.js, argonathGates). Original design."""
    b = B(9902)
    rng = b.rng
    TOP, H = 60.0, 112.0
    for side in (-1, 1):
        cx = side * 86.0
        # the pedestal: the living rock below, ribbed and split by the river, dressed square above in two steps
        n = 26
        rows = []
        for y, r in ((-46, 1.34), (-8, 1.24), (6, 1.17), (22, 1.1), (36, 1.03), (43, 1.0)):
            row = []
            for i in range(n):
                a = math.tau * i / n
                c, s = math.cos(a), math.sin(a)
                q = 33 * r / max(abs(c), abs(s)) ** 0.62
                q *= 1 + (0.2 * abs(fbm(60 * c + side * 90, 60 * s, 17, 2, 5.0)) + 0.05 * math.sin(i * 5.1 + y)) * smooth(44, 20, y)
                row.append((cx + q * c, y, q * s))
            rows.append(row)
        wet = lambda p: (0.55 + 0.45 * smooth(0, 16, p.y)) * (0.92 + 0.4 * fbm(p.x + p.y, p.z - p.y, 15, 2, 7.0))      # noqa: E731
        loft(b, rows, ROCK, (0.46, 0.445, 0.41), tone=wet, caps=(False, True))
        f0 = Frame(cx, 0, 0, 0)
        for y0, y1, w in ((41, 50, 35.5), (50, 53, 37.0), (53, TOP, 32.0)):
            obox(b, f0, -w, w, y0, y1, -w, w, ROCK, mul(KING, 0.92 if w < 36 else 1.08))
        for k in range(9):                                                    # worn runes and a crack or two on its front
            x = -20 + 5 * k
            obox(b, f0, x - 0.7, x + 0.7, 43.5, 48, 35.5, 35.8, ROCK, (0.2, 0.2, 0.19), top=False)
        _king(b, Frame(cx, TOP, 0, -side * 0.07), H, side)
        for _ in range(46):                                                   # what the years have brought down, and the bushes that have taken hold in the clefts
            a = rng.uniform(0, math.tau)
            y = rng.choice([rng.uniform(-6, 4), rng.uniform(8, 40)])
            q = 33 * 1.17 / max(abs(math.cos(a)), abs(math.sin(a))) ** 0.62
            if y < 5:
                ico(b, (cx + (q + 6) * math.cos(a), y - 2, (q + 6) * math.sin(a)), rng.uniform(4, 9), ROCK, mul((0.38, 0.37, 0.345), rng.uniform(0.7, 1.2)), jitter=0.3)
            elif rng.random() < 0.55:
                ico(b, (cx + q * 0.97 * math.cos(a), y, q * 0.97 * math.sin(a)), rng.uniform(1.8, 3.6), PAINT, mul((0.2, 0.225, 0.035), rng.uniform(0.7, 1.2)), squash=(1.1, 0.8, 1.1), jitter=0.24)
        for _ in range(7):
            u, w = rng.choice([(rng.uniform(-30, 30), -29), (-29, rng.uniform(-28, 20)), (29, rng.uniform(-28, 20))])
            ico(b, (cx + u, TOP + 1.4, w), rng.uniform(2.2, 4.2), PAINT, mul((0.21, 0.235, 0.04), rng.uniform(0.7, 1.15)), squash=(1.1, 0.8, 1.1), jitter=0.24)
    b.ao = {"reach": 13}
    return b, (260, 170), TOP + H
