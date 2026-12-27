"""The Meneltarma, the Pillar of Heaven, in the midst of Númenor: a terrain-scale piece (settlements.js SCALE_OVERRIDE 0.009 km/m all ways, the map's 9x relief). Its height is the
mountain's own (3,000 ft above the plain, NoME XIII); its breadth is drawn about a ninth of life, so the whole reads at the relief's exaggeration as the terrain's own peaks do.
Listed in make_map_numenor.py. Drawn from the text only: UT 'A Description of Númenor', NoME XIII, the Akallabêth."""
import math

from mathutils import Vector
from mathutils.bvhtree import BVHTree

from make_map_free import B, GRASSP, PAINT, ROCK, WHITE, Frame, circle, fbm, ico, mul, obox, prism, smooth, tree

H, RIM = 914.0, 1750.0
# the five roots, the Tarmasundar, toward the five regions (UT): model +X east, +Z south
ROOTS = [(-0.05, -1.0, 1.0), (-0.98, -0.2, 0.95), (-0.72, 0.7, 0.9), (0.7, 0.72, 0.9), (0.96, -0.28, 0.95)]
CLIFF = 452.0                                                                 # Noirinan's head: how far from the middle the rock is cut down for the tombs
GREY = (0.33, 0.315, 0.29)
PALE = (0.62, 0.6, 0.54)
OAKS = [(0.2, 0.225, 0.018), (0.24, 0.265, 0.02), (0.17, 0.19, 0.016)]


def _vale(a):
    """How far the direction `a` lies inside the Valley of the Tombs, between the south-west and south-east roots: 1 .. 0."""
    return 1 - smooth(0.34, 0.5, abs(math.atan2(math.sin(a - math.pi / 2), math.cos(a - math.pi / 2))))


def shape(x, z):
    r, a = math.hypot(x, z), math.atan2(z, x)
    wob = 1 + 0.05 * math.sin(5 * a + 0.7) + 0.05 * fbm(x, z, 260, 3, 3.0)
    ribs = smooth(125, 210, r) * (1 - smooth(430, 640, r))                    # the bare rock of the pillar: ribs and gullies
    wob += ribs * (0.3 * (abs(fbm(330 * math.cos(a), 330 * math.sin(a), 85, 3, 7.0)) - 0.14) + 0.12 * fbm(x, z, 60, 2, 9.0))
    rr = r / wob
    if rr < 120:                                                              # the Hallow: broad, flattened, a little sunken (UT)
        h = H - 18 * (1 - (rr / 120) ** 2) + 3 * smooth(100, 120, rr)
    elif rr < 430:                                                            # toward the top the sides grow steep (UT)
        h = H + 3 - 520 * ((rr - 120) / 310) ** 1.1
    else:                                                                     # the gentle base
        h = (H - 517) * math.exp(-((rr - 430) / 250) ** 1.1)
    h += ribs * 9 * math.sin(h / 17 + 2 * fbm(x, z, 200, 2, 2.0))             # ledges
    for dx, dz, k in ROOTS:
        L = math.hypot(dx, dz)
        d, p = (x * dx + z * dz) / L, abs(-x * dz + z * dx) / L
        if d > 0:
            h = max(h, k * 520 * math.exp(-(d / 900) ** 1.4) * math.exp(-(p / (60 + 0.12 * d)) ** 2))
    h += 12 * fbm(x, z, 120, 3, 5.0) * smooth(1700, 600, r) * smooth(125, 300, r)
    v = _vale(a)
    if v and r > CLIFF - 14:                                                  # the head of Noirinan, cut down sheer
        floor = 188 - 0.1 * (r - CLIFF) + 2 * fbm(x, z, 60, 2, 1.0)
        h -= v * smooth(CLIFF - 14, CLIFF + 2, r) * max(0.0, h - floor)
    return h * smooth(RIM, RIM * 0.8, r) - 120 * smooth(RIM * 0.55, RIM * 0.95, r)      # the rim goes under the plain


def meneltarma():
    """UT 'A Description of Númenor'; NoME XIII; Akallabêth: tall, at the centre of the island, sacred to the worship of Eru. Its lower slopes gentle and partly grass-covered, spreading
    in five long low ridges, the Tarmasundar, toward the five regions; toward the summit steep and hard to scale, but a winding spiral road was made upon it, from its foot in the
    south to the summit's lip upon the north. The summit flattened and depressed, able to contain a great multitude: no building, no raised altar, not so much as a pile of undressed
    stones; and none came near it but the eagles, three of which, the Witnesses of Manwë, appeared when the King went up. In the valley between the south-west and south-east ridges
    the tombs of the Kings and Queens, in chambers cut in the rock of the mountain's base: Noirinan; and at its head the spring of the Siril. Original design. The eagles are the living ones the app flies there."""
    b = B(9601)
    rng = b.rng
    # ---- the mountain, on rings that close up where the rock is
    rings = [0, 45, 85, 108, 122, 138] + list(range(156, 440, 17)) + [441, 449, 456, 468, 490, 515, 545, 580, 620, 665, 715, 775, 845, 925, 1015, 1115, 1225, 1345, 1480, RIM]
    na, V = 168, []
    for j, r in enumerate(rings):
        row = []
        for i in range(na):
            a = math.tau * (i + (0.5 if j % 2 else 0)) / na
            rj = r * (1 + (0.0 if 440 < r < 457 else 0.012) * math.sin(i * 7.1 + j * 3.3))
            x, z = rj * math.cos(a), rj * math.sin(a)
            row.append(Vector((x, shape(x, z), z)))
        V.append(row)
    tris = []
    for j in range(len(rings) - 1):
        for i in range(na):
            e = (i + 1) % na
            p, q, s, u = V[j][i], V[j][e], V[j + 1][i], V[j + 1][e]
            for t in (((p, s, q), (q, s, u)) if j % 2 == 0 else ((p, s, u), (p, u, q))):
                n = (t[1] - t[0]).cross(t[2] - t[0])
                if n.length < 1e-4:
                    continue
                n = n.normalized() if n.y >= 0 else -n.normalized()
                m = (t[0] + t[1] + t[2]) / 3
                tris.append([tuple(c) for c in t])
                v = 0.92 + 0.13 * n.x + 0.06 * n.z + 0.22 * fbm(m.x + m.y, m.z - m.y, 70, 2, 4.0)
                if n.y < 0.62 + 0.2 * fbm(m.x, m.z, 60, 2, 8.0) - 0.5 * smooth(520, 680, math.hypot(m.x, m.z)):
                    b.face(t, ROCK, mul(GREY, (0.78 + 0.4 * n.y) * v + 0.07 * math.sin(m.y / 11)), d=tuple(n))
                else:                                                         # the turf: the plain's green at the foot, short and pale on high
                    k = smooth(150, 850, m.y)
                    dry = 0.5 + 0.9 * fbm(m.x, m.z, 210, 3, 6.0)
                    g = [(1 - k) * lo + k * hi for lo, hi in zip((0.68, 0.63, 0.15), (0.9, 0.84, 0.36))]
                    b.face(t, GRASSP, mul((g[0] * (0.99 + 0.16 * max(0, dry)), g[1], g[2]), v * (0.9 + 0.2 * dry)), d=tuple(n))
    tree_ = BVHTree.FromPolygons([c for t in tris for c in t], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(tris))])

    def at(x, z):
        hit = tree_.ray_cast(Vector((x, 2000, z)), Vector((0, -1, 0)))
        return hit[0].y if hit[0] else shape(x, z)

    def lay(line, w, mat, col, lift, step=16, across=3):
        """A road or a water laid on the mountain's own faces, cut small enough to follow them."""
        pts = []
        for (x0, z0), (x1, z1) in zip(line, line[1:]):
            m = max(1, int(math.hypot(x1 - x0, z1 - z0) / step))
            pts += [(x0 + (x1 - x0) * i / m, z0 + (z1 - z0) * i / m) for i in range(m)]
        for _ in range(3):
            pts = [pts[0]] + [tuple((p[c] + 2 * q[c] + s[c]) / 4 for c in (0, 1)) for p, q, s in zip(pts, pts[1:], pts[2:])] + [pts[-1]]
        rows = []
        for i, (x, z) in enumerate(pts):
            (xa, za), (xb, zb) = pts[max(0, i - 1)], pts[min(len(pts) - 1, i + 1)]
            L = math.hypot(xb - xa, zb - za) or 1
            nx, nz = -(zb - za) / L, (xb - xa) / L
            row = [(x + nx * w * (k / across - 0.5), z + nz * w * (k / across - 0.5)) for k in range(across + 1)]
            top = max(at(*p) for p in row)
            rows.append([(p[0], max(at(*p), top - 3) + lift, p[1]) for p in row])
        for r0, r1 in zip(rows, rows[1:]):
            for k in range(across):
                b.face([r0[k], r0[k + 1], r1[k + 1], r1[k]], mat, mul(col, rng.uniform(0.93, 1.07)), d=(0, 1, 0))
        return pts

    # ---- Noirinan: nine tombs in the rock, the oldest in the middle and the greatest; before them a paved court and its steps
    for k in range(9):
        a = math.pi / 2 + (k - 4) * 0.083
        big = 1.0 - 0.09 * abs(k - 4)
        f = Frame((CLIFF + 6) * math.cos(a), 184, (CLIFF + 6) * math.sin(a), math.pi / 2 - a)
        w, h = 17.0 * big, 54 * big
        obox(b, f, -w, w, -14, h, -46, 0, WHITE, PALE)
        obox(b, f, -w - 2.5, w + 2.5, h, h + 6, -46, 5, WHITE, mul(PALE, 1.1))
        tri = [(-w - 2.5, h + 6), (w + 2.5, h + 6), (0, h + 6 + 15 * big)]                    # its gable
        b.face([f(x, y, 4) for x, y in tri], WHITE, mul(PALE, 1.04), d=(math.cos(a), 0, math.sin(a)))
        for i in (0, 1):
            x0 = (-w - 2.5) if i == 0 else 0
            x1 = 0 if i == 0 else w + 2.5
            y0, y1 = (h + 6, h + 6 + 15 * big) if i == 0 else (h + 6 + 15 * big, h + 6)
            b.face([f(x0, y0, 4), f(x1, y1, 4), f(x1, y1, -46), f(x0, y0, -46)], WHITE, (0.3, 0.31, 0.33), d=(0, 1, 0))
        obox(b, f, -w * 0.44, w * 0.44, 0, h * 0.7, 0.2, 1.0, PAINT, (0.018, 0.017, 0.02), top=False)
        for s in (-1, 1):
            for q in (0.55, 0.86):
                obox(b, f, s * w * q - 1.7, s * w * q + 1.7, 0, h, 0, 4.2, WHITE, mul(PALE, 1.14))
        obox(b, f, -w - 1, w + 1, -14, 3, 0, 13, WHITE, mul(PALE, 0.94))
    court = [((CLIFF + 12) * math.cos(a), (CLIFF + 12) * math.sin(a)) for a in [math.pi / 2 + 0.39 * (1 - k / 6) for k in range(13)]]
    court += [(570 * math.cos(a), 570 * math.sin(a)) for a in [math.pi / 2 - 0.27 * (1 - k / 5) for k in range(11)]]
    prism(b, court, 168, 187, WHITE, mul(PALE, 0.86), top=True)
    # ---- the spring of the Siril, in a round basin beside the court, and its brook down the vale
    sx, sz = 118.0, 640.0
    sy = max(at(sx + dx, sz + dz) for dx in (-30, 0, 30) for dz in (-30, 0, 30))
    prism(b, circle(sx, sz, 40, 14), sy - 25, sy + 4, WHITE, mul(PALE, 0.9), top=True)
    prism(b, circle(sx, sz, 33, 14), sy, sy + 5, PAINT, (0.05, 0.17, 0.24), top=True)
    lay([(sx + 6, sz + 34)] + [(sx + 14 + 22 * math.sin(k * 0.9), sz + 40 + 75 * k) for k in range(1, 14)], 17, PAINT, (0.05, 0.17, 0.24), 2.2)

    # ---- the kings' road: up the vale to the court, and from its west side in a spiral about the pillar to the north lip
    th0, th1, n = math.pi / 2 + 0.66, 1.5 * math.pi + math.tau, 220
    y0 = shape(584 * math.cos(th0), 584 * math.sin(th0)) + 2
    Y = [y0 + (H + 3 - y0) * (k / n) ** 0.78 for k in range(n + 1)]
    Rr = []
    for k in range(n + 1):                                                    # where the mountain stands at the road's height
        th = th0 + (th1 - th0) * k / n
        r = 112.0
        while r < 1100 and at(r * math.cos(th), r * math.sin(th)) > Y[k]:
            r += 5
        Rr.append(r)
    for _ in range(14):
        Rr = [max(Rr[k] - 1.5, (Rr[max(0, k - 1)] + Rr[k] + Rr[min(n, k + 1)]) / 3) for k in range(n + 1)]
    Rr = [min(q, 575 + 0.6 * k) for k, q in enumerate(Rr)]
    for k in range(60):                                                       # and over the south-west root, not through it
        th = th0 + (th1 - th0) * k / n
        Y[k] = max(Y[k], max(at((Rr[k] + q) * math.cos(th), (Rr[k] + q) * math.sin(th)) for q in (-6, 6, 18)) + 2)
    for _ in range(3):
        Y[1:60] = [(Y[k - 1] + 2 * Y[k] + Y[k + 1]) / 4 for k in range(1, 60)]
    at_ = lambda th, r, y: (r * math.cos(th), y, r * math.sin(th))            # noqa: E731
    W = 21.0
    for k in range(n):
        ta, tb = (th0 + (th1 - th0) * q / n for q in (k, k + 1))
        ra, rb, ya, yb = Rr[k], Rr[k + 1], Y[k], Y[k + 1]
        b.face([at_(ta, ra - 14, ya), at_(ta, ra + W, ya), at_(tb, rb + W, yb), at_(tb, rb - 14, yb)], WHITE, mul(PALE, rng.uniform(0.92, 1.0)), d=(0, 1, 0))
        out = (math.cos((ta + tb) / 2), 0, math.sin((ta + tb) / 2))
        o0, o1 = at_(ta, ra + W, ya), at_(tb, rb + W, yb)
        g0, g1 = min(at(o0[0], o0[2]), ya) - 8, min(at(o1[0], o1[2]), yb) - 8
        b.face([o0, o1, (o1[0], g1, o1[2]), (o0[0], g0, o0[2])], ROCK, mul((0.62, 0.59, 0.52), rng.uniform(0.9, 1.1)), d=out)      # the wall that bears it
        i0, i1 = at_(ta, ra + W - 3, ya + 6), at_(tb, rb + W - 3, yb + 6)      # its parapet
        u0, u1 = (o0[0], ya + 6, o0[2]), (o1[0], yb + 6, o1[2])
        b.face([i0, u0, u1, i1], WHITE, mul(PALE, 1.12), d=(0, 1, 0))
        b.face([u0, u1, o1, o0], WHITE, mul(PALE, 0.98), d=out)
        b.face([i0, i1, at_(tb, rb + W - 3, yb), at_(ta, ra + W - 3, ya)], WHITE, mul(PALE, 0.9), d=tuple(-c for c in out))
    r0 = Rr[0] + W / 2 - 4
    foot = (r0 * math.cos(th0), r0 * math.sin(th0))
    lay([(-40, 1640), (-34, 1450), (-58, 1250), (-40, 1060), (-62, 880), (-44, 740), (-20, 640), (0, 560)], 24, WHITE, mul(PALE, 0.92), 2.6)
    lay([(-44, 740), (-110, 690), (-200, 640), foot, ((r0 - 4) * math.cos(th0 + 0.1), (r0 - 4) * math.sin(th0 + 0.1))], 21, WHITE, mul(PALE, 0.92), 2.8)
    # stones standing two by two along the road up the vale
    for z in range(800, 1420, 88):
        for s in (-1, 1):
            x = -50 + s * 36
            obox(b, Frame(x, at(x, z), z, 0.1 * s), -4, 4, -8, 24, -4, 4, WHITE, mul(PALE, rng.uniform(0.85, 1.0)))
    # ---- fallen rock under the steeps, and few trees, low down: the Mittalmar was grassland (UT)
    for _ in range(150):
        a, r = rng.uniform(0, math.tau), rng.uniform(400, 620)
        x, z = r * math.cos(a), r * math.sin(a)
        if _vale(a) > 0 and r > 380 or abs(a - th0) < 0.25:
            continue
        s = rng.uniform(6, 17)
        ico(b, (x, at(x, z), z), s, ROCK, mul(GREY, rng.uniform(0.85, 1.25)), squash=(1, 0.75, 1), jitter=0.28)
    for _ in range(26):
        a, r = rng.uniform(0, math.tau), rng.uniform(760, 1240)
        for _k in range(rng.randint(1, 4)):
            x, z = r * math.cos(a) + rng.uniform(-45, 45), r * math.sin(a) + rng.uniform(-45, 45)
            if (abs(x) < 210 and z > 0) or at(x, z) < 8:
                continue
            tree(b, x, at(x, z), z, rng.uniform(32, 48), rng.uniform(14, 19), rng.choice(OAKS))
    return b, (2 * RIM, 2 * RIM), H
