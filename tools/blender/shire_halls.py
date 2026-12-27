"""The Shire's great places, built with city_kit.py's yard and the hole-fronts of strongholds.py: Hobbiton under the Hill, Bywater, the
Great Smials, Brandy Hall, Crickhollow. Designs of our own from the text (cited in each docstring and in the catalog); nothing is
copied from films, games or paintings."""
import math

import city_kit as K
import make_map_free as F
from make_map_free import B, Frame, GRASSP, LIFT, P, PAINT, THATCH, WHITE, beam, chaikin, cone, cyl, faded, fbm, field, ico, mul, obox, ribbon, smooth, tree  # noqa: F401
from strongholds import BLOOM, CHALK, DOORS, MEAD, SHIRE, WOOD, _rdisc, _ring, delving

LANE = (0.52, 0.45, 0.32)
HEDGE = (0.16, 0.29, 0.08)
BRICK = (0.56, 0.32, 0.22)
CREAM = (0.76, 0.7, 0.58)
PANE = (0.98, 0.86, 0.5)
DGREEN = (0.09, 0.27, 0.1)
GREENS = F.GREENS
TAU = math.tau


def round_window(b, f, u, v, r, lit=True, out=0.0, n=10):
    _ring(b, f, u, v, r * 1.36, r, WOOD, out, out + 0.6, n=n)
    _rdisc(b, f, u, v, r, PANE if lit else (0.13, 0.16, 0.21), out + 0.15, n)
    obox(b, f, u - 0.13, u + 0.13, v - r, v + r, out + 0.15, out + 0.4, PAINT, WOOD)
    obox(b, f, u - r, u + r, v - 0.13, v + 0.13, out + 0.15, out + 0.4, PAINT, WOOD)


def round_door(b, f, u, v, r, col, out=0.0, n=16):
    _ring(b, f, u, v, r * 1.28, r, WOOD, out, out + 0.9, n=n)
    _rdisc(b, f, u, v, r, mul(col, 0.55), out + 0.2, n)
    for k in range(-2, 3):
        hw = math.sqrt(max(0.0, (r * 0.94) ** 2 - (k * r * 0.36) ** 2))
        a, c = u + k * r * 0.36 - r * 0.165, u + k * r * 0.36 + r * 0.165
        b.face([f(a, v - hw, out + 0.36), f(c, v - hw, out + 0.36), f(c, v + hw, out + 0.36), f(a, v + hw, out + 0.36)], PAINT, col, d=f(0, 0, 1) - f(0, 0, 0))
    ico(b, f(u, v, out + 0.6), max(0.38, r * 0.14), PAINT, (0.9, 0.62, 0.14))


def beds(b, f, u0, u1, w0, w1, y=0.5, step=3.0):
    """A flower bed: a low bank of leaves with clumps of bloom standing in it."""
    rng = b.rng
    if u0 > u1:
        u0, u1 = u1, u0
    if w0 > w1:
        w0, w1 = w1, w0
    obox(b, f, u0, u1, y - 1.5, y + 0.25, w0, w1, PAINT, mul((0.2, 0.34, 0.09), rng.uniform(0.85, 1.1)))
    n = max(1, int((u1 - u0) / (step * 0.62)))
    c = rng.choice(BLOOM)
    for i in range(n):
        u = u0 + (u1 - u0) * (i + 0.5) / n
        if rng.random() < 0.4:
            c = rng.choice(BLOOM)
        if rng.random() < 0.85:
            r = min((w1 - w0) * 0.42, step * 0.34)
            K.cone(b, *(lambda q: (q.x, q.z))(f(u, 0, (w0 + w1) / 2 + rng.uniform(-0.2, 0.2) * (w1 - w0))), r, f(0, y, 0).y + 0.1, f(0, y, 0).y + 0.4 + r * 0.8, 5, PAINT, mul(c, rng.uniform(0.85, 1.1)))


def hedge(b, f, u0, u1, w, y=0.0, h=2.4, t=0.9, col=HEDGE):
    """A clipped hedge, its top a little ragged."""
    n = max(1, int(abs(u1 - u0) / 6))
    for i in range(n):
        a, c = u0 + (u1 - u0) * i / n, u0 + (u1 - u0) * (i + 1) / n
        obox(b, f, min(a, c), max(a, c), y - 2.0, y + h * b.rng.uniform(0.86, 1.1), w - t, w + t, PAINT, mul(col, b.rng.uniform(0.86, 1.12)))


def chimney(b, x, y, z, h=6.0, w=1.2, pots=1):
    obox(b, Frame(x, y, z, 0.15), -w * (1 + 0.5 * (pots - 1)), w * (1 + 0.5 * (pots - 1)), -3, h, -w, w, WHITE, BRICK)
    obox(b, Frame(x, y, z, 0.15), -w * (1.2 + 0.5 * (pots - 1)), w * (1.2 + 0.5 * (pots - 1)), h, h + 0.7, -w * 1.25, w * 1.25, WHITE, mul(BRICK, 0.8), bottom=True)
    for i in range(pots):
        cyl(b, x + (i - (pots - 1) / 2) * w * 1.3, z, w * 0.5, y + h + 0.7, y + h + 2.6, 6, PAINT, (0.42, 0.19, 0.11))


def shire_house(b, x, y, z, yaw, W, D, H=5.6, garden=True, lit=0.45, back=0.0, pitch=None):
    """A hobbits' house above ground: long and low, whitewash or ochre under a deep thatch, a round door in a timber ring in its midst
    and round windows either side, a brick chimney, flower beds, a clipped hedge with a gap for the path."""
    rng = b.rng
    f = Frame(x, y, z, yaw)
    ry = K.house(b, f, W, D, H, SHIRE, base=-4, door=False, wins=(False, True, True, True), chim=False, dorm=False, gable_front=False, pitch=pitch or rng.uniform(42, 48))
    zf = D / 2
    r = min(2.3, H * 0.4)
    round_door(b, f, 0, r + 0.35, r, rng.choice(DOORS), zf)
    for s in (-1, 1):
        for u in ((W * 0.3,) if W < 19 else (W * 0.2 + 0.6, W * 0.37)):
            round_window(b, f, s * u, H * 0.52, min(1.35, H * 0.24), rng.random() < lit, zf, n=8)
    obox(b, f, -r, r, -2, 0.45, zf, zf + 1.8, WHITE, mul(CREAM, 0.9))
    c = f(rng.choice((-1, 1)) * W * 0.3, 0, -D * 0.1)
    chimney(b, c.x, ry - 2.6, c.z, 5.2, 1.0)
    if garden:
        g = zf + 9
        b.face([f(-1.2, 0.5, zf + 1.6), f(1.2, 0.5, zf + 1.6), f(1.2, 0.5, g), f(-1.2, 0.5, g)], PAINT, LANE, d=(0, 1, 0))
        for s in (-1, 1):
            beds(b, f, s * 2.4, s * (W / 2 - 0.5), zf + 1.6, zf + 4.2)
            hedge(b, f, s * 2.0, s * (W / 2 + 2.5), g)
            obox(b, f, s * (W / 2 + 2.5) - 0.8, s * (W / 2 + 2.5) + 0.8, -2, 2.2, -D / 2 - back, g, PAINT, mul(HEDGE, 0.95))
    return ry


def frontage(b, line, y0, h, doors=(), wins=(), pier=17.0, turf=5.5, face=CREAM, base=4.0, gmat=PAINT, gcol=MEAD, coping=True):
    """A long wall of a many-tunnelled smial, following `line` [(x, z)] (left to right, its face toward +Z): whitewashed, buttressed, coped, turf
    laid over it back into the hill. doors: [(s, r, colour)], wins: [(s, v, r, lit)], s along the wall from its left end."""
    Ls = [0.0]
    for (ax, az), (bx, bz) in zip(line[:-1], line[1:]):
        Ls.append(Ls[-1] + math.hypot(bx - ax, bz - az))

    def at(s):
        i = max(0, min(len(Ls) - 2, next((k for k in range(len(Ls) - 1) if s <= Ls[k + 1]), len(Ls) - 2)))
        t = (s - Ls[i]) / (Ls[i + 1] - Ls[i])
        (ax, az), (bx, bz) = line[i], line[i + 1]
        return Frame(ax + (bx - ax) * t, y0, az + (bz - az) * t, math.atan2(-(bz - az), bx - ax))
    for i, ((ax, az), (bx, bz)) in enumerate(zip(line[:-1], line[1:])):
        L = Ls[i + 1] - Ls[i]
        f = at((Ls[i] + Ls[i + 1]) / 2)
        c = mul(face, b.rng.uniform(0.94, 1.05))
        b.face([f(-L / 2, -base, 0), f(L / 2, -base, 0), f(L / 2, h, 0), f(-L / 2, h, 0)], WHITE, c, d=f(0, 0, 1) - f(0, 0, 0))
        b.face([f(-L / 2, h, 0.8), f(L / 2, h, 0.8), f(L / 2, h + 0.9, 0.8), f(-L / 2, h + 0.9, 0.8)], WHITE, mul(face, 1.12), d=f(0, 0, 1) - f(0, 0, 0))
        b.face([f(-L / 2, h, 0.8), f(L / 2, h, 0.8), f(L / 2, h, 0), f(-L / 2, h, 0)], WHITE, mul(face, 0.6), d=(0, -1, 0))
        b.face([f(-L / 2, h + 0.9, 0.8), f(L / 2, h + 0.9, 0.8), f(L / 2, h + 0.9, -0.6), f(-L / 2, h + 0.9, -0.6)], WHITE, face, d=(0, 1, 0))
        b.face([f(-L / 2 - 0.1, h + 0.85, -0.6), f(L / 2 + 0.1, h + 0.85, -0.6), f(L / 2 + 0.1, h + 1.5, -turf), f(-L / 2 - 0.1, h + 1.5, -turf)], gmat, mul(gcol, b.rng.uniform(0.94, 1.06)), d=(0, 1, 0.2))
    for s in (0, 1):                                                           # the ends, turned into the hill
        f = at(Ls[-1] * s)
        b.face([f(0, -base, 0.8), f(0, h + 0.9, 0.8), f(0, h + 0.9, -turf - 3), f(0, -base, -turf - 3)], WHITE, mul(face, 0.9), d=f(1 if s else -1, 0, 0) - f(0, 0, 0))
    taken = [s for s, *_ in doors]
    n = int(Ls[-1] / pier)
    for k in range(n + 1):
        s = Ls[-1] * k / max(1, n)
        if any(abs(s - d) < 4.6 for d in taken) or any(abs(s - w[0]) < w[2] * 1.4 + 1.1 for w in wins):
            continue
        f = at(s)
        obox(b, f, -1.1, 1.1, -base, h * 0.62, 0, 2.2, WHITE, mul(face, 1.06))
        b.face([f(-1.1, h * 0.62, 2.2), f(1.1, h * 0.62, 2.2), f(1.1, h * 0.86, 0), f(-1.1, h * 0.86, 0)], WHITE, mul(face, 0.92), d=f(0, 1, 1) - f(0, 0, 0))
        for sg in (-1, 1):
            b.face([f(sg * 1.1, h * 0.62, 2.2), f(sg * 1.1, h * 0.86, 0), f(sg * 1.1, h * 0.62, 0)], WHITE, mul(face, 0.9), d=f(sg, 0, 0) - f(0, 0, 0))
    for (s, r, col) in doors:
        f = at(s)
        round_door(b, f, 0, r + 0.5, r, col)
        obox(b, f, -r * 1.1, r * 1.1, -2, 0.5, 0, 2.2, WHITE, mul(face, 0.95))
        for sg in (-1, 1):
            ico(b, f(sg * (r + 1.6), 1.1, 1.6), 1.1, PAINT, b.rng.choice(BLOOM), squash=(1, 0.9, 1))
    for (s, v, r, lit) in wins:
        round_window(b, at(s), 0, v, r, lit)
    return at, Ls[-1]


def wins_between(L, doors, step, v, r, rng, lit=0.5, edge=5.0, clear=5.5):
    n = int((L - 2 * edge) / step)
    out = []
    for k in range(n + 1):
        s = edge + (L - 2 * edge) * k / n
        if all(abs(s - d[0]) > d[1] + clear - 2.4 + r for d in doors):
            out.append((s, v, r, rng.random() < lit))
    return out


def _meadow(x, z, k=1.0):
    return PAINT, mul(MEAD, k * (0.9 + 0.14 * fbm(x, z, 34, 3, 4.0)))


def grand_door(b, f, r, w, h, col=DGREEN, steps=4, porch=True):
    """A family's great front door: a gabled front of brick-coped whitewash standing out from the hill, the round door under a thatched porch on
    turned posts, round windows either side and three above, lamps, broad steps."""
    n = 12
    pts = [(-w / 2, 0)] + [(w / 2 * math.sin(a), h * 0.62 + h * 0.38 * math.cos(a)) for a in [-math.pi / 2 + math.pi * k / n for k in range(n + 1)]] + [(w / 2, 0)]
    out = f(0, 0, 1) - f(0, 0, 0)
    b.face([f(-w / 2, -5, 5)] + [f(u, v, 5) for u, v in pts[1:-1]] + [f(w / 2, -5, 5)], WHITE, mul(CREAM, 1.06), d=out)
    for (u0, v0), (u1, v1) in zip(pts[1:-2], pts[2:-1]):                       # coping and the turf over it
        for a, c, g0, g1, m, col_ in ((0.0, 1.0, 5.8, 5.8, WHITE, mul(CREAM, 1.2)),):
            e = lambda u, v, k: (u * (1 + k / (w / 2)), v + k * 0.9)                                      # noqa: E731
            b.face([f(*e(u0, v0, 0), g0), f(*e(u1, v1, 0), g0), f(*e(u1, v1, c), g1), f(*e(u0, v0, c), g1)], m, col_, d=out)
            b.face([f(*e(u0, v0, c), g1), f(*e(u1, v1, c), g1), f(*e(u1, v1, c), 4), f(*e(u0, v0, c), 4)], m, mul(col_, 0.92), away=f(0, 0, 4))
            b.face([f(*e(u0, v0, c), 4), f(*e(u1, v1, c), 4), f(*e(u1, v1, c * 0.6), -16), f(*e(u0, v0, c * 0.6), -16)], PAINT, MEAD, away=f(0, 0, -6))
    for s in (-1, 1):
        b.face([f(s * w / 2, -5, 5), f(s * w / 2, h * 0.62, 5), f(s * w / 2, h * 0.62, -10), f(s * w / 2, -5, -10)], WHITE, CREAM, d=f(s, 0, 0) - f(0, 0, 0))
    g = Frame(*f(0, 0, 5), K._yaw(f))
    round_door(b, g, 0, r + 0.6, r, col, 0, n=20)
    for s in (-1, 1):
        round_window(b, g, s * (r + (w / 2 - r) * 0.52), r + 0.8, r * 0.36, True, n=12)
        round_window(b, g, s * w * 0.2, h * 0.72, r * 0.27, True)
    round_window(b, g, 0, h * 0.82, r * 0.32, True)
    for k in range(steps):
        obox(b, g, -r * 1.3 - k * 1.2, r * 1.3 + k * 1.2, -4, 0.5 - 0.7 * k, 1.8 * k, 1.8 * k + 2.2, WHITE, mul(CREAM, 0.95 if k % 2 else 1.05))
    if porch:
        for s in (-1, 1):
            for wz in (1.2, 6.2):
                q = g(s * r * 1.45, 0, wz)
                cyl(b, q.x, q.z, 0.55, q.y - 3, q.y + r * 2.1, 6, PAINT, WOOD, top=False)
            q = g(s * r * 1.45, r * 1.5, 7.2)
            ico(b, q, 0.7, PAINT, (1.0, 0.8, 0.35))
        K.roof_gable(b, Frame(*g(0, r * 2.1, 3.4), K._yaw(f)), r * 3.2, 7.4, 0.2, 34, THATCH, SHIRE.roofs[0], WHITE, CREAM, 0.9, along=False)


def great_smials():
    """Prologue 'Concerning Hobbits' and The Hobbit ch. 1: the Great Smials of Tuckborough in the Green Hill Country, the Tooks' ancestral home, many-tunnelled,
    delved into a long green ridge: four tiers of whitewashed, buttressed wall bowing along the hill, a great front door at the head of terraced
    steps, many round doors and windows, chimneys in the turf, gardens on every tier and a wide lawn before it. The front looks south (+Z)."""
    b = B(831)
    rng = b.rng
    E = 132.0
    TI = [(0.0, 100.0, 11.0, 2.0), (11.5, 84.0, 10.0, -13.0), (22.0, 64.0, 9.5, -26.0), (32.0, 42.0, 9.0, -38.0)]     # (sill, half length, height, z at the middle)
    zf = lambda x, t: TI[t][3] - 12 * (x / 100) ** 2 + 2.2 * math.sin(x / 19 + t)                                 # noqa: E731

    def raw(x, z):
        y = 0.0
        ends = 1 - smooth(60 + 10 * math.sin(z / 23), 128, abs(x))
        crest = 50 * ends * smooth(-10, -62, z) * (1 - 0.45 * smooth(-100, -150, z)) * (1 + 0.2 * fbm(x, z, 55, 3, 7.0))
        for t, (y0, W, h, _) in enumerate(TI):
            d = zf(x, t) - z
            k = 1 - smooth(W - 1, W + 16, abs(x))
            if d > 3.2:
                y = max(y, (y0 + h) * k)
        inside = any(zf(x, t) - z < 3.2 and abs(x) < TI[t][1] + 3 for t in range(1, 4))
        lim = min([TI[t - 1][0] + TI[t - 1][2] if t else 0.0 for t in range(4) if zf(x, t) - z < 3.2 and abs(x) < TI[t][1] + 2] or [1e9])
        return 2 + min(max(y, crest), lim) + (0 if inside or lim < 1e8 else 1.4 * fbm(x, z, 24, 3, 3.0) * smooth(4, 20, crest))
    ground = faded(raw, -E, E, -E, E, 26)
    field(b, -E, E, -E, E, 76, 76, ground, lambda x, z, y, n: _meadow(x, z, 0.8 + 0.2 * n.y), jitter=0.0)
    for t, (y0, W, h, _) in enumerate(TI):
        m = 14 - 2 * t
        line = [(-W + 2 * W * k / m, zf(-W + 2 * W * k / m, t)) for k in range(m + 1)]
        L = 2 * W * 1.01
        D = [(L * p, 2.9, rng.choice(DOORS)) for p in ((0.12, 0.27, 0.73, 0.88), (0.18, 0.36, 0.64, 0.82), (0.25, 0.75), (0.5,))[t]]
        block = [(L / 2, 13.0, None)] if t == 0 else [(L / 2, 8.0, None)] if t == 1 else []
        W_ = wins_between(L, D + block, 7.4, h * 0.56, 1.75, rng)
        at, _ = frontage(b, line, 2.6 + y0, h, D, W_, pier=22, turf=6)
        for k in range(m * 2):                                                 # beds and box along each terrace's edge
            s = L * (k + 0.5) / (2 * m)
            f = at(s)
            if t < 3 and rng.random() < 0.75:
                g = Frame(*f(0, h + 1.4, -3.0), K._yaw(f))
                beds(b, g, -4.4, 4.4, -1.1, 1.1, 0.2, step=2.9)
        for k in range(max(2, 5 - t)):
            x = -W * 0.8 + 1.6 * W * (k + rng.uniform(0.2, 0.8)) / max(2, 5 - t)
            z = zf(x, t) - 6.5
            if t == 3 or abs(x) > TI[t + 1][1] + 4:
                chimney(b, x, ground(x, z) + LIFT, z, rng.uniform(5, 8), 1.3, rng.choice((1, 2, 3)))
    for k in range(7):
        x = -36 + 12 * k + rng.uniform(-3, 3)
        z = -58 - rng.uniform(0, 14)
        chimney(b, x, ground(x, z), z, rng.uniform(5, 8), 1.3, rng.choice((1, 2)))
    grand_door(b, Frame(0, 3.4, zf(0, 0) - 1.0, 0), 5.4, 36, 20, DGREEN, steps=5)
    for s in (-1, 1):                                                          # stairs from terrace to terrace
        for t, x in ((0, 20), (1, 34), (2, 14)):
            y0, _, h, _ = TI[t]
            n = 9
            for k in range(n):
                xx = s * (x + 1.9 * k)
                f = Frame(xx, 2.6 + y0, zf(xx, t), 0)
                obox(b, f, -1.0, 1.0, -3, (h + 1.2) * (k + 1) / n, 0.2, 4.4, WHITE, mul(CREAM, 0.9 if k % 2 else 1.02))
    # the lawn, its walks and knots of flowers, a sundial; hedges, an orchard, the wood on the ridge
    f0 = Frame(0, 2.4, 0, 0)
    K.disc(b, 0, 3.5, 44, 13, LANE, 20)
    ribbon(b, [(0, 14), (0, 32)], 9, ground, PAINT, LANE, lift=0.7)
    ribbon(b, [(0, 56), (0, 128)], 8, ground, PAINT, LANE, lift=0.7)
    ribbon(b, [(-92, 40), (-13, 44)], 5, ground, PAINT, LANE, lift=0.6)
    ribbon(b, [(13, 44), (92, 40)], 5, ground, PAINT, LANE, lift=0.6)
    cyl(b, 0, 44, 3.0, 2, 4.6, 8, WHITE, CREAM)
    cyl(b, 0, 44, 0.8, 4.6, 7.4, 8, WHITE, CREAM)
    for s in (-1, 1):
        for (u, w) in ((26, 26), (54, 26), (26, 58), (54, 58)):
            for q in range(3):
                beds(b, Frame(s * u, 2.8, w + (q - 1) * 4.2, 0), -9, 9, -1.4, 1.4, 0.4)
        hedge(b, f0, s * 6, s * 112, 78, h=3.0, t=1.2)
        hedge(b, Frame(s * 112, 2.4, 48, math.pi / 2), -30, 30, 0, h=3.0, t=1.2)
        for i in range(4):
            for j in range(3):
                x, z = s * (30 + 19 * i), 92 + 13 * j
                tree(b, x, ground(x, z) + LIFT, z, 9.5, 4.6, rng.choice(GREENS))
        for x in (14, 24):
            tree(b, s * x, 2.6, 30, 9, 2.6, HEDGE, kind="cone")
    n = 0
    for _ in range(400):
        x, z = rng.uniform(-E + 10, E - 10), rng.uniform(-E + 10, -52)
        if n < 46 and (abs(x) > 60 or z < -76):
            n += 1
            tree(b, x, ground(x, z) + LIFT, z, rng.uniform(12, 18), rng.uniform(4.5, 6.8), rng.choice(GREENS))
    return b, (2 * E, 2 * E), 70


def brandy_hall():
    """FR I-5 'A Conspiracy Unmasked' and the Prologue: Brandy Hall, delved by the Oldbucks into Buck Hill on the Brandywine's east bank: three large
    front-doors, many side-doors and about a hundred windows in five tiers of wall round the hill's west face, turf and flowers on every terrace, stairs between them;
    Bucklebury's houses about it, lawns and an avenue falling toward the River. The front looks west (+Z)."""
    b = B(760)
    rng = b.rng
    E = 122.0
    CX, CZ = 0.0, -64.0
    TI = [(0.0, 70.0, 1.02, 9.0), (9.5, 59.0, 0.98, 8.5), (18.5, 48.5, 0.94, 8.5), (27.5, 38.5, 0.9, 8.0), (36.0, 29.0, 0.84, 8.0)]       # (sill, radius, half angle, height)
    SX = 1.14

    def ang(x, z):
        return math.atan2((x - CX) / SX, z - CZ)

    def raw(x, z):
        r = math.hypot((x - CX) / SX, z - CZ)
        a = abs(ang(x, z))
        hill = 52 * (1 - smooth(10, 96, r)) ** 0.9 * (1 + 0.1 * fbm(x, z, 40, 3, 2.0)) + 5 * math.exp(-(r / 20) ** 2)
        y, lim = 0.0, 1e9
        for k, (y0, R, A, h) in enumerate(TI):
            kA = 1 - smooth(A, A + 0.24, a)
            if r < R - 3.0:
                y = max(y, (y0 + h) * kA)
            elif a < A + 0.03:
                lim = min(lim, y0)
        return 2 + min(max(hill, y), lim)
    ground = faded(raw, -E, E, -E, E, 26)
    field(b, -E, E, -E, E, 72, 72, ground, lambda x, z, y, n: _meadow(x, z, 0.8 + 0.2 * n.y), jitter=0.0)
    p = lambda a, R: (CX + SX * R * math.sin(a), CZ + R * math.cos(a))                                              # noqa: E731
    for t, (y0, R, A, h) in enumerate(TI):
        m = 14 - t
        line = [p(-A + 2 * A * k / m, R) for k in range(m + 1)]
        L = sum(math.hypot(q[0] - o[0], q[1] - o[1]) for o, q in zip(line[:-1], line[1:]))
        big = [(L * u, 4.0, c) for u, c in ((0.24, (0.42, 0.1, 0.07)), (0.76, (0.1, 0.2, 0.42)))] if t == 0 else []
        side = [(L * u, 2.4, rng.choice(DOORS)) for u in ((0.07, 0.93), (0.1, 0.5, 0.9), (0.16, 0.84), (0.5,), (0.2, 0.8))[t]]
        block = [(L / 2, 11.0, None)] if t == 0 else []
        at, _ = frontage(b, line, 2.6 + y0, h, big + side, wins_between(L, big + side + block, 5.7, h * 0.56, 1.5, rng, edge=3.6, clear=4.6), pier=17, turf=5)
        for k in range(m * 2):
            if t < 4 and rng.random() < 0.8:
                f = at(L * (k + 0.5) / (2 * m))
                beds(b, Frame(*f(0, h + 1.4, -2.6), K._yaw(f)), -3.4, 3.4, -1.0, 1.0, 0.2, step=2.3)
        if t < 4:
            for s in (-1, 1):                                                  # stairs up the walls
                for k in range(8):
                    f = at(L * (0.5 + s * (0.33 - 0.03 * t)) + s * 1.7 * k)
                    obox(b, f, -0.9, 0.9, -3, (h + 1.2) * (k + 1) / 8, 0.2, 3.8, WHITE, mul(CREAM, 0.9 if k % 2 else 1.02))
    grand_door(b, Frame(*(lambda q: (q[0], 3.4, q[1] - 1.0))(p(0, TI[0][1])), 0), 4.6, 28, 16.5, (0.62, 0.4, 0.07), steps=5)
    for k in range(13):
        a = rng.uniform(-2.6, 2.6)
        x, z = p(a, rng.uniform(4, 22))
        chimney(b, x, ground(x, z) + LIFT, z, rng.uniform(5, 8), 1.2, rng.choice((1, 2, 3)))
    # Bucklebury about the Hall
    for s in (-1, 1):
        for (x, z, yaw, W) in ((92, -28, -s * 1.1, 17), (100, 2, -s * 1.2, 15), (84, 26, -s * 0.8, 18), (100, 44, -s * 0.9, 16), (70, 48, -s * 0.5, 16)):
            shire_house(b, s * x, ground(s * x, z) + LIFT, z, yaw, W, 11)
        ribbon(b, [(s * 7, 40), (s * 40, 34), (s * 80, 12), (s * 92, -10), (s * 96, -60)], 5, ground, PAINT, LANE, lift=0.7, step=5)
    ribbon(b, [(0, 20), (0, 60), (2, 90), (0, 118)], 8, ground, PAINT, LANE, step=5, lift=0.7)
    for s in (-1, 1):
        for z in range(34, 116, 11):                                           # the avenue down toward the River
            tree(b, s * 10, ground(s * 10, z) + LIFT, z, 12, 4.2, GREENS[z % 3])
        for q in range(3):
            beds(b, Frame(s * 26, 2.8, 22 + 4.4 * q, 0), -11, 11, -1.4, 1.4, 0.4)
        hedge(b, Frame(s * 40, 2.4, 64, 0), -24, 24, 0, h=2.6)
    n = 0
    for _ in range(600):
        x, z = rng.uniform(-E + 10, E - 10), rng.uniform(-E + 10, E - 10)
        r, a = math.hypot((x - CX) / SX, z - CZ), abs(ang(x, z))
        if n < 62 and not (r < 80 and a < 1.3) and r > 26 and not (z > -45 and abs(x) > 56) and not (z > 0 and abs(x) < 66):
            n += 1
            tree(b, x, ground(x, z) + LIFT, z, rng.uniform(12, 17), rng.uniform(4.5, 6.5), rng.choice(GREENS))
    return b, (2 * E, 2 * E), 66


def crickhollow():
    """FR I-5: the house at Crickhollow that Frodo took in Buckland: an old-fashioned countrified house, as like a hobbit-hole as could be, long and low with no upper
    storey, a roof of turf, round windows and a large round door; standing back from the lane in the middle of a wide lawn within a belt of low trees inside
    the outer hedge, a narrow gate. Drawn several times life. The front looks +Z."""
    b = B(761)
    rng = b.rng
    E = 80.0
    ground = faded(lambda x, z: 2 + 0.6 * fbm(x, z, 40, 3, 2.0), -E, E, -E, E, 20)
    field(b, -E, E, -E, E, 30, 30, ground, lambda x, z, y, n: _meadow(x, z))
    y0 = 3.2
    HL, HD, WH = 32.0, 10.0, 6.6
    f = Frame(0, y0, -10, 0)
    for s in (-1, 1):                                                          # the walls, front and back, and rounded ends
        b.face([f(-HL, -3, s * HD), f(HL, -3, s * HD), f(HL, WH, s * HD), f(-HL, WH, s * HD)], WHITE, mul(CREAM, 1.05), d=(0, 0, s))
    n = 8
    prof = [(HD + 1.6, WH - 0.7), (HD * 0.86, WH + 1.9), (HD * 0.55, WH + 3.9), (0.0, WH + 5.0)]
    for s in (-1, 1):
        A = [math.pi * k / n for k in range(n + 1)]
        for a, c in zip(A[:-1], A[1:]):
            e = lambda r, t, y: f(s * (HL + r * math.sin(t)), y, r * math.cos(t))                         # noqa: E731, B023
            b.face([e(HD, a, -3), e(HD, c, -3), e(HD, c, WH), e(HD, a, WH)], WHITE, CREAM, away=f(s * HL, 0, 0))
            for (r0, h0), (r1, h1) in zip(prof[:-1], prof[1:]):
                b.face([e(r0, a, h0), e(r0, c, h0), e(r1, c, h1), e(r1, a, h1)], PAINT, mul(MEAD, rng.uniform(0.86, 1.02)), away=f(s * HL, 0, 0))
        for (r0, h0), (r1, h1) in zip(prof[:-1], prof[1:]):
            m = 8
            for k in range(m):
                xa, xb = -HL + 2 * HL * k / m, -HL + 2 * HL * (k + 1) / m
                b.face([f(xa, h0, s * r0), f(xb, h0, s * r0), f(xb, h1, s * r1), f(xa, h1, s * r1)], PAINT, mul(MEAD, rng.uniform(0.86, 1.04)), away=f(0, 0, 0))
        b.face([f(-HL, WH - 0.7, s * (HD + 1.6)), f(HL, WH - 0.7, s * (HD + 1.6)), f(HL, WH - 0.4, s * HD), f(-HL, WH - 0.4, s * HD)], PAINT, mul(MEAD, 0.4), d=(0, -1, 0))
    g = Frame(0, y0, -10 + HD, 0)
    round_door(b, g, 0, 3.1, 2.7, DGREEN, 0, n=18)
    for u in (8.5, 15.5, 22.5, 29.5):
        for s in (-1, 1):
            round_window(b, g, s * u, 3.5, 1.45, (u + s) % 3 > 0.8)
            if u < 29:
                obox(b, g, s * u - 1.9, s * u + 1.9, 0.9, 1.7, 0, 1.0, PAINT, rng.choice(BLOOM))
    obox(b, g, -3.4, 3.4, -2, 0.4, 0, 3, WHITE, CREAM)
    for x in (-24, 2, 21):
        chimney(b, x, y0 + WH + 3.6, -12, 4.4, 1.1, 2 if x == 2 else 1)
    HZ = 40.0
    for s in (-1, 1):                                                          # the garden, the belt of low trees, the hedge and its gate
        beds(b, g, s * 4.5, s * 32, 1.6, 4.4)
        beds(b, g, s * 3.4, s * 14, 12, 15)
        hedge(b, Frame(0, 2.4, 0, 0), s * 3.4, s * 62, HZ, h=3.6, t=1.4)
        hedge(b, Frame(s * 62, 2.4, -6, math.pi / 2), -46, 46, 0, h=3.6, t=1.4)
        hedge(b, Frame(0, 2.4, 0, 0), s * 0.5, s * 62, -52, h=3.6, t=1.4)
        obox(b, Frame(s * 2.8, 2, HZ, 0), -0.45, 0.45, 0, 5.4, -0.45, 0.45, PAINT, WOOD)
    beam(b, (-2.8, 7.2, HZ), (2.8, 7.2, HZ), 0.4, PAINT, WOOD)
    obox(b, Frame(-2.4, 2.6, HZ, -0.6), 0, 4.6, 0.6, 3.8, -0.15, 0.15, PAINT, mul(WOOD, 1.3))
    ribbon(b, [(0, 4), (1.5, 20), (0, HZ)], 3.4, ground, PAINT, LANE, lift=0.6)
    ribbon(b, [(-E + 6, HZ + 14), (-20, HZ + 11), (20, HZ + 12), (E - 6, HZ + 15)], 6, ground, PAINT, LANE, step=6, lift=0.6)
    K.house(b, Frame(-44, 3, -34, 0.3), 13, 9, 5, SHIRE, chim=False, dorm=False, hipped=False)
    for _ in range(300):
        x, z = rng.uniform(-57, 57), rng.uniform(-48, 35)
        if abs(x) < 47 and -36 < z < 24 or abs(x) < 7 or (x < -34 and z < -24):
            continue
        if rng.random() < 0.3:
            tree(b, x, ground(x, z) + LIFT, z, rng.uniform(8, 11), rng.uniform(3.4, 4.6), rng.choice(GREENS))
    return b, (160, 160), 22


def mill(b, x, y, z, yaw, R=7.0):
    """The Old Mill: a stone foot in the stream, plank storeys under thatch with a hoist, a great undershot wheel with paddles."""
    f = Frame(x, y, z, yaw)
    obox(b, f, -9, 9, -6, 6, -11, 11, WHITE, mul(CREAM, 0.72))
    obox(b, f, -8.4, 8.4, 6, 14, -10.4, 10.4, PAINT, (0.42, 0.28, 0.16), top=False)
    for s in (-1, 1):
        for v in range(-9, 10, 3):
            obox(b, f, s * 8.4 - 0.25, s * 8.4 + 0.25, 6, 14, v - 0.25, v + 0.25, PAINT, mul(WOOD, 0.7), top=False)
        for v in (-5, 5):
            K.pane(b, lambda q, w, o: f(s * (8.6 + o), w, q), v, 8.4, 2.2, 3.2, "square", 0.1, PANE)
            K.pane(b, lambda q, w, o: f(s * (9 + o), w, q), v, 1.6, 2.2, 3.0, "arch", 0.1, (0.13, 0.16, 0.21))
    K.roof_gable(b, f, 16.8, 20.8, 14, 48, THATCH, SHIRE.roofs[1], PAINT, (0.42, 0.28, 0.16), 1.3, along=False)
    obox(b, f, -1.3, 1.3, 17.5, 20, 10, 14.5, PAINT, mul(WOOD, 0.8), bottom=True)
    w = lambda t, r, o: f(-10.8 - o, 1.5 + r * math.sin(t), r * math.cos(t))                                     # noqa: E731
    n = 14
    for o in (0.0, 3.2):
        for k in range(n):
            a, c = TAU * k / n, TAU * (k + 1) / n
            b.face([w(a, R, o), w(c, R, o), w(c, R * 0.82, o), w(a, R * 0.82, o)], PAINT, mul(WOOD, 1.1), d=f(-1 if o else 1, 0, 0) - f(0, 0, 0))
        for k in range(3):
            beam(b, w(math.pi * k / 3, R * 0.9, o), w(math.pi * k / 3 + math.pi, R * 0.9, o), 0.35, PAINT, WOOD)
    for k in range(n):
        a = TAU * k / n
        for sg in (1, -1):
            b.face([w(a, R * 0.8, 0), w(a, R * 1.12, 0), w(a, R * 1.12, 3.2), w(a, R * 0.8, 3.2)], PAINT, mul(WOOD, 0.85), d=[sg * q for q in (w(a + 0.1, R, 0) - w(a, R, 0))])
    beam(b, f(-7, 1.5, 0), f(-15, 1.5, 0), 0.6, PAINT, mul(WOOD, 0.8))


def stone_bridge(b, p, q, y0, y1, rise, w=4.0, arches=2, base=-4.0, col=mul(CREAM, 0.8)):
    """A humped bridge of old stone on low arches, parapets on either hand."""
    n = 12
    L = math.hypot(q[0] - p[0], q[1] - p[1])
    f = Frame(p[0], 0, p[1], math.atan2(q[0] - p[0], q[1] - p[1]))
    top = lambda t: y0 + (y1 - y0) * t + rise * math.sin(math.pi * t)                                           # noqa: E731
    und = lambda t: max(base, top(t) - 1.6 - (rise + 5) * (abs(((t * arches) % 1) - 0.5) * 2) ** 2.6)            # noqa: E731
    for k in range(n * arches):
        a, c = k / (n * arches), (k + 1) / (n * arches)
        b.face([f(-w, top(a), a * L), f(w, top(a), a * L), f(w, top(c), c * L), f(-w, top(c), c * L)], PAINT, LANE, d=(0, 1, 0))
        b.face([f(-w, und(a), a * L), f(w, und(a), a * L), f(w, und(c), c * L), f(-w, und(c), c * L)], WHITE, mul(col, 0.5), d=(0, -1, 0))
        for s in (-1, 1):
            o = f(s, 0, 0) - f(0, 0, 0)
            b.face([f(s * (w + 0.7), und(a), a * L), f(s * (w + 0.7), und(c), c * L), f(s * (w + 0.7), top(c) + 2, c * L), f(s * (w + 0.7), top(a) + 2, a * L)], WHITE, col, d=o)
            b.face([f(s * w, top(a), a * L), f(s * w, top(c), c * L), f(s * w, top(c) + 2, c * L), f(s * w, top(a) + 2, a * L)], WHITE, mul(col, 0.86), d=-o)
            b.face([f(s * w, top(a) + 2, a * L), f(s * w, top(c) + 2, c * L), f(s * (w + 0.7), top(c) + 2, c * L), f(s * (w + 0.7), top(a) + 2, a * L)], WHITE, mul(col, 1.12), d=(0, 1, 0))


def hobbiton():
    """FR I-1, Hobbit ch. 1, Prologue: the Hill with Bag End under its brow, its perfectly round green door with the brass knob in the exact middle, and on the left-hand side
    (going in) the best rooms, the only ones with windows, deep-set round windows looking over the garden and the meadows sloping to the Water; the holes
    of Bagshot Row below; the Party Field with the Party Tree; the old mill by the Water and the bridge; long low houses under thatch, gardens and hedges, the old
    Grange over the Water, fields and orchards. Front toward the Water (+Z)."""
    b = B(707)
    rng = b.rng
    HC = (0, -70)
    BE = (0, -16)
    bell = lambda r: 76 * math.exp(-(r / 90) ** 2)                               # noqa: E731
    wz = lambda x: 170 + 12 * math.sin(x / 60) + 5 * math.sin(x / 23)            # noqa: E731
    be_y = bell(54) - 1.0
    ROW = [(-0.58, 118), (-0.38, 117), (-0.18, 116), (0.18, 116), (0.38, 117), (0.58, 118)]
    FLANK = [(-0.86, 88), (0.86, 88), (-1.2, 78), (1.2, 78), (-1.62, 76), (1.62, 76), (-2.2, 78), (2.2, 78)]

    def slope(x, z):
        dx, dz = x - HC[0], z - HC[1]
        th = math.atan2(dx, dz)
        r = math.hypot(dx / 1.18, dz) / (1 + 0.1 * math.sin(2 * th + 0.8) + 0.05 * math.sin(3 * th + 2.0))
        return bell(r) + 9 * math.exp(-(math.hypot(x + 18, z + 92) / 34) ** 2) + 0.8 * fbm(x, z, 30) + 1.4 * fbm(x, z, 70, 2, 6.0)
    pads = []
    for th, rr in ROW + FLANK:
        x, z = P(th, rr, *HC)
        pads.append((x, z, th, slope(*P(th, rr + 5, *HC))))

    def hill(x, z):
        y = slope(x, z)
        t = smooth(40, 30, abs(x)) * smooth(BE[1] + 36, BE[1] + 25, z) * smooth(BE[1] - 6, BE[1] - 2, z)      # Bag End's garden, levelled
        y += (be_y - y) * t
        for (px, pz, th, py) in pads:                                          # and a doorstep for every hole
            u = (x - px) * math.cos(th) - (z - pz) * math.sin(th)
            w = (x - px) * math.sin(th) + (z - pz) * math.cos(th)
            if abs(u) < 18 and -5 < w < 18:
                y += (py - y) * smooth(17, 11, abs(u)) * smooth(17, 11, w) * smooth(-5, -1, w)
        y += 1.4 - 6.5 * math.exp(-((z - wz(x)) / 8) ** 2)
        return y

    def paint(x, z, y, n):
        pk = fbm(x, z, 48, 2, 7.0)
        t = (1.1, 1.04, 0.9) if pk > 0.28 else (0.84, 0.96, 1.0) if pk < -0.25 else (1.0, 1.0, 1.0)
        c = mul(MEAD, (0.93 + 0.12 * fbm(x, z, 25)) * (0.82 + 0.18 * n.y))
        return PAINT, tuple(p * q for p, q in zip(c, t))
    field(b, -230, 230, -225, 225, 72, 72, hill, paint, jitter=0.12)
    ribbon(b, [(x, wz(x)) for x in range(-230, 231, 10)], 14, lambda x, z: -1.2, PAINT, (0.2, 0.4, 0.5), lift=0.3)
    y = lambda x, z: hill(x, z) + LIFT                                         # noqa: E731
    # ---- Bag End
    f = delving(b, BE[0], be_y + 1.5, BE[1], 62, 17.5, 26, [(0, 5.0, DGREEN)], [(-10.6, 7.4, 2.35), (-17.6, 7.2, 2.3), (-24.4, 6.6, 2.0)], garden=False, wing=11, face=mul(CREAM, 1.08))
    g = Frame(*f(0, 0.4, 0), 0)
    for s in (-1, 1):
        beds(b, g, s * 7, s * 29, 2, 5, 0.5)
        beds(b, g, s * 4.5, s * 26, 12, 14.6, 0.5)
        beds(b, g, s * 4.5, s * 26, 17, 19.6, 0.5)
        hedge(b, g, s * 3.6, s * 31, 25, h=2.8, t=1.1)
        hedge(b, Frame(*g(s * 31, 0, 13), math.pi / 2), -12, 12, 0, h=2.8, t=1.1)
        obox(b, g, s * 3.0 - 0.5, s * 3.0 + 0.5, -2, 4.6, 24.5, 25.5, PAINT, WOOD)
        tree(b, *g(s * 27, 0, 9.5), 6.5, 2.4, HEDGE, kind="cone")
    obox(b, Frame(*g(-2.6, 0, 25), -0.7), 0, 4.8, 0.5, 3.4, -0.15, 0.15, PAINT, DGREEN)                      # the garden gate
    obox(b, g, 9.5, 15.5, 0.9, 1.5, 6.2, 8.0, PAINT, mul(WOOD, 1.2), bottom=True)                            # the bench by the door
    for u in (10, 15):
        obox(b, g, u - 0.3, u + 0.3, -1, 1, 6.4, 7.8, PAINT, WOOD)
    for (u, w, p) in ((-20, -13, 2), (-6, -17, 3), (9, -15, 2), (22, -11, 1)):
        q = f(u, 0, w)
        chimney(b, q.x, q.y + 17.5, q.z, 5.2, 1.3, p)
    for k in range(8):                                                         # the steps down from the gate
        z = BE[1] + 27 + 2.6 * k
        obox(b, Frame(0, y(0, z), z, 0), -3, 3, -2, 0.5, -1.4, 1.4, WHITE, mul(CREAM, 0.9))
    # ---- Bagshot Row, and the holes round the Hill
    for i, (x, z, th, py) in enumerate(pads):
        row = i < len(ROW)
        w = 21 if row else rng.uniform(18, 22)
        s = rng.choice((-1, 1))
        delving(b, x, py + 1.5, z, w, 10.2, 15, [(s * (2.0 if row else 1.0), 3.0, DOORS[(i * 2 + 1) % 5])], [(-7.2, 4.2, 1.4), (7.2, 4.2, 1.4)] if row or i % 2 else [(-s * 6.5, 4.2, 1.5)],
                yaw=th, garden=True, wing=6)
        q = Frame(x, py + 1.5, z, th)(rng.uniform(-4, 4), 10.4, -7)
        chimney(b, q.x, q.y, q.z, 4.6, 1.0)
    # ---- lanes: from Bag End down past the Row to the bridge, along the Water, up to the Grange
    bx = 22.0
    lane = [(0, BE[1] + 46), (0, 52), (7, 76), (12, 110), (bx - 2, 140), (bx, wz(bx) - 13)]
    ribbon(b, chaikin(lane, 2), 6, hill, PAINT, LANE, lift=0.9, step=4)
    ribbon(b, [P(t / 10, 140, *HC) for t in range(-8, 9)], 5, hill, PAINT, LANE, lift=0.9, step=4)
    lower = [(x, wz(x) - 24 + 4 * math.sin(x / 40)) for x in range(-220, 221, 10)]
    ribbon(b, lower, 6, hill, PAINT, LANE, lift=0.9, step=6)
    stone_bridge(b, (bx, wz(bx) - 15), (bx, wz(bx) + 15), y(bx, wz(bx) - 15) + 0.4, y(bx, wz(bx) + 15) + 0.4, 3.2, 3.6, 2, base=-3)
    mx = -40
    mill(b, mx, 2.4, wz(mx) - 15.5, math.pi / 2 + 0.05)
    # ---- the village: long low houses along the lower lane, the Ivy-bush-like inn at the corner
    plots = K.Plots()
    plots.add(mx, wz(mx) - 14, 40, 26, 0)
    plots.add(bx, wz(bx), 16, 60, 0)
    plots.add(8, 100, 18, 90, 0.05)
    PX, PZ = 106.0, 74.0
    plots.add(PX, PZ, 74, 58, 0)
    for (px, pz, th, _) in pads:
        plots.add(*P(th, math.hypot(px - HC[0], pz - HC[1]) + 2, *HC), 30, 34, th)
    for x in range(-206, 214, 26):
        i = min(range(len(lower)), key=lambda k: abs(lower[k][0] - x))
        lz = lower[i][1]
        for s, off in ((-1, 25), (1, 0)):
            if s > 0:
                continue
            zz = lz - off + rng.uniform(-2, 2)
            W = rng.uniform(16, 21)
            if plots.take(x, zz + 3, W + 5, 24, 0):
                shire_house(b, x, y(x, zz), zz, rng.uniform(-0.1, 0.1), W, 11.5)
    for x, z, yaw in ((-150, 112, 0.5), (-176, 80, 0.7), (160, 106, -0.5), (184, 66, -0.8), (-112, 98, 0.35)):
        if plots.take(x, z, 24, 26, yaw):
            shire_house(b, x, y(x, z), z, yaw, rng.uniform(15, 19), 11)
    for x, z, yaw, W in ((66, 208, math.pi, 22), (-22, 207, math.pi, 18), (-116, 203, math.pi, 19), (152, 200, math.pi, 18)):       # the Grange and farms over the Water
        plots.add(x, z, W + 6, 26, 0)
        K.wing_house(b, Frame(x, y(x, z), z, yaw), W + 6, 12, 6.4, SHIRE)
    # ---- the Party Field and its Tree, lanterns on the boughs, tables under them
    py = y(PX, PZ)
    cyl(b, PX, PZ, 3.6, py - 3, py + 17, 8, PAINT, (0.3, 0.2, 0.12), top=False)
    for k in range(5):
        a = TAU * k / 5
        beam(b, (PX, py + 12, PZ), (PX + 11 * math.cos(a), py + 23, PZ + 11 * math.sin(a)), 1.1, PAINT, (0.3, 0.2, 0.12))
    for k in range(9):
        a, rr = TAU * k / 8, 0 if k == 8 else 14.5
        ico(b, (PX + rr * math.cos(a), py + (34 if k == 8 else 25 + rng.uniform(-2.5, 2.5)), PZ + rr * math.sin(a)), 14 if k == 8 else 9.5, PAINT, rng.choice(GREENS[:4]), squash=(1, 0.78, 1))
    AWN = [(0.62, 0.1, 0.07), (0.85, 0.55, 0.08), (0.1, 0.22, 0.5), (0.12, 0.34, 0.12)]
    for k in range(10):
        a = TAU * k / 10 + 0.2
        ico(b, (PX + 19 * math.cos(a), py + 13.5, PZ + 19 * math.sin(a)), 0.9, PAINT, AWN[k % 4], squash=(1, 1.2, 1))
    for s in (-1, 1):
        hedge(b, Frame(PX + s * 36, py - 1, PZ, math.pi / 2), -27, 27, 0, h=3, t=1.2)
        hedge(b, Frame(PX, py - 1, PZ, 0), -36, 36 if s > 0 else 26, s * 27, h=3, t=1.2)
        obox(b, Frame(PX + s * 22, py, PZ + 14, 0.1 * s), -6, 6, 1.6, 2.1, -1.5, 1.5, PAINT, mul(WOOD, 1.4), bottom=True)
        obox(b, Frame(PX + s * 22, py, PZ + 14, 0.1 * s), -5, 5, -1, 1.7, -0.4, 0.4, PAINT, WOOD)
    # ---- hedgerows and tilled fields on the Hill's back and over the Water, orchards, trees on the crown
    for th0 in (1.95, 2.45, 2.95, 3.45, 3.95, 4.4):
        for k in range(8):
            r0 = 74 + k * 9
            (x0, z0), (x1, z1) = P(th0 + 0.04 * math.sin(k), r0, *HC), P(th0 + 0.04 * math.sin(k + 1), r0 + 9, *HC)
            obox(b, Frame((x0 + x1) / 2, min(hill(x0, z0), hill(x1, z1)), (z0 + z1) / 2, math.atan2(x1 - x0, z1 - z0)), -1.3, 1.3, -2, rng.uniform(3, 4), -4.9, 4.9, PAINT, mul(HEDGE, rng.uniform(0.85, 1.1)))
    CROP = [(0.56, 0.43, 0.13), (0.3, 0.38, 0.1), (0.5, 0.42, 0.18), (0.24, 0.16, 0.09)]
    for (x0, z0, x1, z1) in ((-222, -10, -178, 40), (186, -20, 224, 34), (-220, 196, -150, 220), (-86, 196, -44, 222), (92, 196, 132, 222), (178, 196, 222, 222)):
        n, c = 8, rng.choice(CROP)
        for k in range(n):
            xa, xb = x0 + (x1 - x0) * k / n, x0 + (x1 - x0) * (k + 0.7) / n
            q = [(xa, z0), (xb, z0), (xb, z1), (xa, z1)]
            b.face([(u, hill(u, w) + LIFT + 0.6, w) for u, w in q], PAINT, mul(c, rng.uniform(0.86, 1.1)), d=(0, 1, 0))
    k = 0
    for _ in range(300):
        x, z = P(rng.uniform(1.75, 4.55), rng.uniform(6, 62), *HC)
        if k < 22 and plots.take(x, z, 12, 12, 0):
            tree(b, x, hill(x, z), z, rng.uniform(14, 21), rng.uniform(6, 8.6), rng.choice(GREENS[:4]), kind=rng.choice(["round", "round", "tall"]))
            k += 1
    k = 0
    for _ in range(900):
        x, z = rng.uniform(-220, 220), rng.uniform(-215, 215)
        if k < 60 and abs(z - wz(x)) > 14 and not (abs(x) < 46 and -30 < z < 60) and abs(z - wz(x) + 24) > 6 and not (z > 194 and abs(x) > 40 and plots.free(x, z, 8, 8, 0) and rng.random() < 0.8) and plots.take(x, z, 9, 9, 0):
            tree(b, x, hill(x, z), z, rng.uniform(9, 15), rng.uniform(4, 6.4), rng.choice(GREENS))
            k += 1
    b.ao = {"reach": 14}
    return b, (460, 450), 66


def bywater():
    """FR I-1, I-2 and RotK VI-8: Bywater on the Water, a little east of Hobbiton: the wide Pool; the Green Dragon by the road, its painted sign out; hobbit houses along the
    lane, holes in the bank behind, gardens and hedges, a boat-stage. The Pool lies on the map's own river (+Z); the road runs along X."""
    b = B(762)
    rng = b.rng
    E = 150.0
    HX = [-114, -80, -46, -12, 22, 56, 90, 122]
    fz = lambda x: -74 + 6 * math.sin(x / 34)                                    # noqa: E731

    def raw(x, z):
        d = fz(x) - z
        return 2 + 0.5 * fbm(x, z, 60, 3, 2.0) * smooth(-60, -40, z) + 22 * smooth(4, 56, d) * (1 - smooth(112, 148, abs(x))) * (1 + 0.2 * fbm(x, z, 40, 2, 5.0)) * (1 - 0.6 * smooth(-120, -150, z))
    ground = faded(raw, -E, E, -E, E, 26)
    field(b, -E, E, -E, E, 52, 52, ground, lambda x, z, y, n: _meadow(x, z, 0.82 + 0.18 * n.y))
    y = lambda x, z: ground(x, z) + LIFT                                       # noqa: E731
    pool = [(76 * math.cos(a) * (1 + 0.08 * math.sin(3 * a)), 88 + 34 * math.sin(a) * (1 + 0.1 * math.cos(2 * a))) for a in [TAU * k / 24 for k in range(24)]]
    b.face([(x * 1.05, 3.1, 88 + (z - 88) * 1.08) for x, z in pool], PAINT, mul(MEAD, 0.72), d=(0, 1, 0))
    b.face([(x, 3.4, z) for x, z in pool], PAINT, (0.18, 0.38, 0.48), d=(0, 1, 0))
    for k in range(9):                                                         # reeds, a stage and two boats
        a = rng.uniform(0, TAU)
        x, z = 74 * math.cos(a), 88 + 34 * math.sin(a)
        for _ in range(6):
            u, w = x + rng.uniform(-4, 4), z + rng.uniform(-3, 3)
            beam(b, (u, 3, w), (u + rng.uniform(-1, 1), rng.uniform(6, 8.5), w), 0.3, PAINT, (0.36, 0.42, 0.12))
    obox(b, Frame(30, 0, 58, 0.15), -2.4, 2.4, 4.2, 5.0, -8, 14, PAINT, mul(WOOD, 1.2), bottom=True)
    for (x, z, yaw) in ((38, 66, 0.4), (20, 78, -0.9)):
        f = Frame(x, 3.4, z, yaw)
        for s in (-1, 1):
            b.face([f(0, 0, 6), f(s * 1.9, 0, 0), f(s * 2.3, 1.6, 0), f(0, 2.2, 7)], PAINT, (0.36, 0.2, 0.1), d=f(s, 0, 0.3) - f(0, 0, 0))
            b.face([f(0, 0, -5), f(s * 1.9, 0, 0), f(s * 2.3, 1.6, 0), f(0, 1.8, -6)], PAINT, (0.36, 0.2, 0.1), d=f(s, 0, -0.3) - f(0, 0, 0))
        b.face([f(0, 1.2, 6), f(2.0, 1.2, 0), f(0, 1.2, -5), f(-2.0, 1.2, 0)], PAINT, (0.2, 0.12, 0.07), d=(0, 1, 0))
    road = [(-148, 30), (-90, 22), (-30, 18), (30, 21), (90, 28), (148, 32)]
    ribbon(b, chaikin(road, 1), 7.5, ground, PAINT, LANE, step=5, lift=0.7)

    def rz(x):
        for (ax, az), (cx, cz) in zip(road[:-1], road[1:]):
            if ax <= x <= cx:
                return az + (cz - az) * (x - ax) / (cx - ax)
        return road[-1][1]
    plots = K.Plots()
    # ---- the Green Dragon: two wings under one deep thatch, a gabled middle, a lamp-lit door, benches, a stable-yard
    ix, iz = -14.0, -9.0
    iy = y(ix, iz)
    f = Frame(ix, iy, iz, 0)
    K.wing_house(b, f, 48, 15, 9.5, SHIRE)
    K.house(b, Frame(*f(0, 0, 5), 0), 17, 16, 11, SHIRE, gable_front=True, hipped=False, chim=False, dorm=False, door=False, wins=(False, True, False, True), pitch=50)
    g = Frame(*f(0, 0, 13), 0)
    round_door(b, g, 0, 3.6, 3.1, DGREEN, 0, n=18)
    for s in (-1, 1):
        round_window(b, g, s * 6, 4.4, 1.5)
        round_window(b, g, s * 3.4, 11.6, 1.3)
        obox(b, g, s * 12 - 3.5, s * 12 + 3.5, 1.4, 1.9, 1, 2.8, PAINT, mul(WOOD, 1.3), bottom=True)
        obox(b, g, s * 12 - 3, s * 12 + 3, -1, 1.5, 1.6, 2.2, PAINT, WOOD)
        cyl(b, ix + s * 17, iz - 1, 1.4, iy + 9, iy + 27, 8, WHITE, BRICK)
        ico(b, g(s * 4.4, 7.4, 1.0), 0.6, PAINT, (1.0, 0.8, 0.35))
    round_window(b, g, 0, 15.6, 1.3)
    plots.add(ix, iz, 62, 34, 0)
    K.house(b, Frame(-52, y(-52, -24), -24, 0.4), 22, 10, 6, SHIRE, chim=False)
    plots.add(-52, -24, 28, 18, 0.4)
    sx, sz = 13.0, rz(13.0) - 8
    beam(b, (sx, iy - 2, sz), (sx, iy + 15, sz), 0.6, PAINT, WOOD)
    beam(b, (sx - 0.5, iy + 14.4, sz), (sx + 10, iy + 14.4, sz), 0.4, PAINT, WOOD)
    sf = Frame(sx + 5.2, iy + 8, sz, 0)
    obox(b, sf, -4.4, 4.4, -0.2, 5.8, -0.2, 0.2, PAINT, (0.86, 0.8, 0.62))
    for poly in ([(-3.0, 2.0), (1.6, 2.2), (2.4, 3.0), (-2.2, 3.1)], [(1.6, 2.4), (2.6, 4.2), (3.4, 4.6), (3.6, 4.0), (2.6, 3.6), (2.3, 2.6)], [(-1.4, 3.0), (0.6, 3.0), (-0.6, 5.0)], [(-2.8, 2.2), (-2.4, 2.8), (-3.9, 3.6), (-3.8, 3.1)]):
        for s in (1, -1):
            b.face([sf(u * s, v, s * 0.26) for u, v in poly], PAINT, (0.08, 0.32, 0.1), d=(0, 0, s))
    # ---- the houses along the road, the holes in the bank
    for x in range(-128, 136, 27):
        for s in (-1, 1):
            z = rz(x) + s * (22 if s < 0 else 20)
            W = rng.uniform(15, 20)
            if s > 0 and -84 < x < 84:
                continue
            if plots.take(x, z, W + 6, 26, 0):
                shire_house(b, x, y(x, z), z, (0 if s < 0 else math.pi) + rng.uniform(-0.1, 0.1), W, 11)
    for i, x in enumerate(HX):
        z = fz(x) - 5
        delving(b, x, 2.4, z, 20, 9.8, 15, [((-2.2, 0, 2.2)[i % 3], 2.8, DOORS[(i * 3) % 5])], [(-7.2, 4, 1.35), (7.2, 4, 1.35)], yaw=0.05 * math.sin(i * 2))
        chimney(b, x + rng.uniform(-4, 4), 12.0, z - 8, 4.6, 1.0)
        plots.add(x, z, 32, 46, 0)
    ribbon(b, [(x, fz(x) + 13) for x in range(-128, 136, 12)], 4.5, ground, PAINT, LANE, lift=0.7)
    ribbon(b, [(-34, fz(-34) + 13), (-36, 16)], 4.5, ground, PAINT, LANE, lift=0.7)
    k = 0
    for _ in range(700):
        x, z = rng.uniform(-E + 10, E - 10), rng.uniform(-E + 10, E - 10)
        if k < 58 and abs(z - rz(x)) > 9 and math.hypot(x / 86, (z - 88) / 44) > 1 and abs(z - fz(x) - 13) > 5 and plots.take(x, z, 9, 9, 0):
            tree(b, x, y(x, z), z, rng.uniform(11, 16), rng.uniform(4.2, 6), rng.choice(GREENS))
            k += 1
    b.ao = {"reach": 14}
    return b, (300, 300), 34
