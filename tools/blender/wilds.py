"""The wild places of the Third Age: the Eagles' eyrie, the goblins' Front Porch and the stone-giants, Shelob's lair, the spiders' glade in Mirkwood. Listed in make_map_free.py
(which imports this module lazily); same conventions. Original designs from the text only; nothing is copied from films, games or paintings."""
import math

from mathutils import Vector

from landkit import Land, blocks, cave, cliff, limb, loft, rockface, scree
from make_map_free import B, GRASSP, PAINT, ROCK, STONE, TIMBER, Frame, beam, fbm, ico, mul, obox, smooth, tree

STICK = (0.2, 0.14, 0.085)
SILK = (0.66, 0.68, 0.7)


def _both(b, pts, mat, col, under=0.7):
    """A leaf of something seen from either side: a feather, a web's cloth."""
    P = [Vector(p) for p in pts]
    n = (P[1] - P[0]).cross(P[2] - P[0])
    if n.length < 1e-9:
        return
    b.face(P, mat, col, d=tuple(n))
    b.face(P, mat, mul(col, under), d=tuple(-n))


def thread(b, p, q, r, col=SILK):
    P, Q = Vector(p), Vector(q)
    d = (Q - P)
    if d.length < 1e-6:
        return
    u = d.cross(Vector((0.3, 1, 0.2))).normalized() * r
    v = d.cross(u).normalized() * r
    c = [u, -0.5 * u + 0.87 * v, -0.5 * u - 0.87 * v]
    for i in range(3):
        e = (i + 1) % 3
        b.face([P + c[i], P + c[e], Q + c[e], Q + c[i]], PAINT, col, away=(P + Q) / 2)


def web(b, p0, p1, tall=1.0, spokes=13, rings=7, r=0.34, sag=0.0, torn=0.12):
    """A spider's wheel slung between two points: spokes, and rings that sag from spoke to spoke; some of it torn."""
    rng = b.rng
    A, C = Vector(p0), Vector(p1)
    M, R = (A + C) / 2 - Vector((0, sag, 0)), (C - A).length / 2
    U = (C - A).normalized()
    W = Vector((0, 1, 0))
    at = lambda a, k: M + U * (R * k * math.cos(a)) + W * (R * tall * k * math.sin(a))      # noqa: E731
    An = [math.tau * (i + rng.uniform(-0.22, 0.22)) / spokes for i in range(spokes)]
    for a in An:
        thread(b, M, at(a, 1.06), r)
    for k in range(1, rings + 1):
        k0 = (k / rings) ** 1.1 * 0.94
        for i in range(spokes):
            if rng.random() < torn * k / rings:
                continue
            a0, a1 = An[i], An[(i + 1) % spokes] + (math.tau if i == spokes - 1 else 0)
            m = at((a0 + a1) / 2, k0 * 0.9)
            thread(b, at(a0, k0), m, r * 0.62, mul(SILK, 0.92))
            thread(b, m, at(a1, k0), r * 0.62, mul(SILK, 0.92))


def bundle(b, top, drop, s, col=SILK, face=None):
    """Something wrapped in silk, hanging from a thread. `face`: a dwarf's, his nose and beard out of it."""
    rng = b.rng
    x, y, z = top
    thread(b, top, (x, y - drop, z), 0.3)
    rings = []
    a0 = rng.uniform(0, 6)
    for k, (v, r) in enumerate(((0.0, 0.12), (-0.28, 0.62), (-0.8, 0.95), (-1.5, 1.0), (-2.1, 0.72), (-2.5, 0.3))):
        rings.append([(x + r * s * math.cos(a0 + math.tau * i / 8 + 0.2 * k), y - drop + v * s, z + r * s * math.sin(a0 + math.tau * i / 8 + 0.2 * k)) for i in range(8)])
    loft(b, rings, PAINT, col, tone=lambda p: 0.86 + 0.2 * math.sin(p.y * 2.3 + p.x))
    if face:
        f = Frame(x, y - drop, z, 0.0)
        ico(b, f(0, -0.42 * s, 0.55 * s), 0.42 * s, PAINT, (0.62, 0.42, 0.3))
        loft(b, [[f(u * s, v * s, 0.9 * s + d) for u, v in ((-0.36, -0.5), (0.36, -0.5), (0.22, -1.25), (-0.22, -1.25))] for d in (-0.2 * s, 0.12 * s)], PAINT, face)
        ico(b, f(0, -0.36 * s, 1.0 * s), 0.13 * s, PAINT, (0.7, 0.42, 0.32))


def spider(b, f, s, col=(0.055, 0.048, 0.045), mark=(0.2, 0.17, 0.15), reach=1.0, eyes=(0.75, 0.85, 0.35), rear=0.0):
    """A great spider on the frame `f`, facing +w: a swollen body, eight legs crooked high above it, a cluster of eyes. `s`: metres to a unit (its body is some 3 across)."""
    rng = b.rng
    up = lambda u, v, w: f(u * s, (v + rear * max(0.0, w)) * s, w * s)         # noqa: E731
    P = [(-6.0, 2.6, 0.25), (-5.2, 2.9, 1.25), (-3.8, 3.2, 1.9), (-2.4, 3.0, 1.85), (-1.2, 2.5, 1.1), (-0.5, 2.2, 0.55)]
    rings = [[up(r * 1.02 * math.cos(math.tau * i / 10), v + r * 0.92 * math.sin(math.tau * i / 10), w) for i in range(10)] for w, v, r in P]

    def tone(p):
        return 0.8 + 0.5 * max(0.0, math.sin((p - f.o).length * 2.4 / s))
    loft(b, rings, PAINT, col, tone=tone)
    for k in range(3):                                                        # the pale marks upon its back
        w = -4.9 + 1.1 * k
        v = 2.95 + (1.45, 1.78, 1.72)[k]
        _both(b, [up(-0.5, v, w), up(0, v + 0.12, w + 0.55), up(0.5, v, w), up(0, v - 0.02, w - 0.45)], PAINT, mark, 1.0)
    ico(b, up(0, 2.1, 0.6), 1.12 * s, PAINT, mul(col, 1.15), squash=(1, 0.75, 1.25), jitter=0.06)
    ico(b, up(0, 2.0, 1.95), 0.62 * s, PAINT, mul(col, 1.3), squash=(1.1, 0.85, 0.9), jitter=0.06)
    for u, v, r in ((-0.22, 2.32, 0.17), (0.22, 2.32, 0.17), (-0.5, 2.2, 0.12), (0.5, 2.2, 0.12), (-0.18, 2.05, 0.1), (0.18, 2.05, 0.1)):
        ico(b, up(u, v, 2.42 - abs(u) * 0.35), r * s, PAINT, eyes)
    for q in (-1, 1):
        limb(b, [up(q * 0.24, 1.75, 2.35), up(q * 0.3, 1.2, 2.7), up(q * 0.16, 0.6, 2.5)], [0.2 * s, 0.15 * s, 0.03 * s], PAINT, mul(col, 1.7), n=5)
        for k in range(4):
            a = (0.62, 0.14, -0.3, -0.82)[k] + rng.uniform(-0.07, 0.07)
            L = (1.12, 0.95, 0.95, 1.2)[k] * reach
            c, d = math.cos(a), math.sin(a)
            h = 4.6 + rng.uniform(-0.5, 0.5)
            hip = (0.8 * q, 2.1, 0.6 + 0.9 * d)
            pt = lambda r, v: up(q * (0.8 + r * c * L), v, 0.6 + (0.9 + r) * d * 1.05 * L)       # noqa: E731, B023
            limb(b, [up(*hip), pt(2.0, h), pt(3.9, 2.9), pt(5.0, -0.1)], [0.3 * s, 0.24 * s, 0.17 * s, 0.05 * s], PAINT, mul(col, 1.25), n=5)


# ============================================================ the Eagles' eyrie
FEATHER, GOLDEN, DARK_F = (0.23, 0.14, 0.07), (0.52, 0.34, 0.13), (0.12, 0.075, 0.042)


def _fan(b, base, tips, wid, col, dark):
    """Feathers: each from its root to its tip, overlapping."""
    for i, (r, t) in enumerate(zip(base, tips)):
        R, T = Vector(r), Vector(t)
        d = T - R
        n = Vector(tips[min(i + 1, len(tips) - 1)]) - Vector(tips[max(i - 1, 0)])
        s = (n - d * (n.dot(d) / max(d.length_squared, 1e-9))).normalized() * wid * 0.5
        c = mul(col if i % 2 else dark, b.rng.uniform(0.9, 1.12))
        _both(b, [R - s * 0.7, R + s * 0.7, R + d * 0.8 + s, T, R + d * 0.8 - s], PAINT, c, 0.8)


def eagle(b, f, s, spread=0.0, turn=0.0):
    """A Great Eagle on its perch, looking along +w (its head turned by `turn`): folded wings, or raised (`spread` 0..1). `s`: metres to a unit, some 15 tall."""
    up = lambda u, v, w: f(u * s, v * s, w * s)                                # noqa: E731
    P = [(1.6, -3.6, 0.9), (3.6, -2.6, 2.4), (6.4, -1.0, 3.3), (9.2, 0.4, 3.1), (11.4, 1.2, 2.2), (13.0, 1.6, 1.6)]
    n = 10
    rings = []
    for v, w, r in P:
        rings.append([up(r * 0.95 * math.cos(math.tau * i / n), v + 0.45 * r * -math.sin(math.tau * i / n), w + r * 0.95 * math.sin(math.tau * i / n)) for i in range(n)])
    loft(b, rings, PAINT, FEATHER, tone=lambda p: 1.0 + 0.35 * math.sin(p.y * 2.6 / s + p.x * 1.7 / s))
    ct, st = math.cos(turn), math.sin(turn)
    hd = lambda u, v, w: up(u * ct + w * st, v, 1.8 + w * ct - u * st)         # noqa: E731
    ico(b, hd(0, 14.2, 0.4), 1.95 * s, PAINT, GOLDEN, squash=(0.92, 0.92, 1.12), jitter=0.06)
    ico(b, hd(0, 12.4, -0.2), 2.1 * s, PAINT, mul(GOLDEN, 0.75), squash=(0.95, 0.9, 0.95), jitter=0.1)
    loft(b, [[hd(u * k, 14.0 + v * k + dv, w) for u, v in ((-0.62, 0.35), (0.62, 0.35), (0.5, -0.55), (-0.5, -0.55))] for w, k, dv in ((1.9, 1.0, 0.0), (3.0, 0.8, 0.0), (3.9, 0.42, -0.5), (4.1, 0.1, -1.3))], PAINT, (0.62, 0.44, 0.1))
    for q in (-1, 1):
        ico(b, hd(q * 1.12, 14.55, 1.75), 0.34 * s, PAINT, (0.95, 0.66, 0.1))
        limb(b, [hd(q * 0.5, 15.1, 2.3), hd(q * 1.35, 15.15, 1.5), hd(q * 1.6, 14.9, 0.5)], [0.2 * s, 0.32 * s, 0.1 * s], PAINT, mul(GOLDEN, 0.62), n=5)
        limb(b, [up(q * 1.5, 4.6, 0.2), up(q * 1.7, 2.6, 1.0), up(q * 1.7, 0.8, 0.9)], [1.35 * s, 0.95 * s, 0.4 * s], PAINT, mul(FEATHER, 1.15), n=7)
        for a in (-0.5, 0.0, 0.5, math.pi):
            L = 1.0 if a == math.pi else 1.7
            x, z = q * 1.7 + L * math.sin(a), 0.9 + L * math.cos(a)
            limb(b, [up(q * 1.7, 0.7, 0.9), up(x * 0.6 + q * 0.68, 0.75, z * 0.6 + 0.36), up(x, 0.35, z)], [0.36 * s, 0.32 * s, 0.24 * s], PAINT, (0.6, 0.45, 0.12), n=5)
            limb(b, [up(x, 0.4, z), up(x + 0.5 * math.sin(a), 0.3, z + 0.5 * math.cos(a)), up(x + 0.75 * math.sin(a), -0.25, z + 0.75 * math.cos(a))], [0.2 * s, 0.14 * s, 0.02 * s], PAINT, (0.05, 0.045, 0.045), n=4)
        if spread:
            sh, el, wr = Vector((q * 2.5, 10.6, 0.2)), Vector((q * 8.5, 10.6 + 5.0 * spread, -1.4)), Vector((q * 15, 10.6 + 8.6 * spread, 0.0))
            limb(b, [up(*sh), up(*el), up(*wr)], [1.3 * s, 0.95 * s, 0.6 * s], PAINT, FEATHER, n=6)
            m = 9
            B0 = [sh.lerp(el, i / 4) if i < 5 else el.lerp(wr, (i - 4) / 4) for i in range(m)]
            _fan(b, [up(*p) for p in B0], [up(p.x + q * 0.12 * i, p.y - 6.6 - 0.25 * i, p.z - 2.6) for i, p in enumerate(B0)], 1.9 * s, FEATHER, mul(FEATHER, 0.78))
            _fan(b, [up(p.x, p.y + 0.1, p.z + 0.35) for p in B0], [up(p.x, p.y - 3.1, p.z - 0.5) for p in B0], 1.8 * s, mul(GOLDEN, 0.62), mul(GOLDEN, 0.5))
            tips = []
            for i in range(8):
                a = -1.15 + 2.0 * i / 7
                L = (8.4, 9.4, 10.4, 11.2, 11.6, 11.4, 10.6, 9.0)[i]
                tips.append(up(wr.x + q * L * math.cos(a) * 0.8, wr.y + L * math.sin(a), wr.z - 1.6 + 0.2 * i))
            _fan(b, [up(*wr)] * 8, tips, 1.7 * s, DARK_F, mul(DARK_F, 1.5))
        else:
            for k, (v0, w0, v1, w1, o) in enumerate(((10.8, 1.4, 6.2, -1.6, 3.15), (10.4, 0.2, 3.6, -3.4, 3.0), (9.8, -0.8, 1.4, -5.2, 2.7), (9.2, -1.8, -0.6, -7.0, 2.2))):
                m = 4
                base = [up(q * (o - 0.1), v0 - 1.5 * i * (0.5 + 0.12 * k), w0 - 0.7 * i) for i in range(m)]
                tips = [up(q * (o - 0.35 * i * 0.6), v1 - 0.5 * i, w1 - 0.75 * i) for i in range(m)]
                _fan(b, base, tips, 1.9 * s, (mul(GOLDEN, 0.7), mul(FEATHER, 1.2), FEATHER, DARK_F)[k], (mul(GOLDEN, 0.58), FEATHER, mul(FEATHER, 0.8), mul(DARK_F, 1.35))[k])
    _fan(b, [up(0.3 * i, 3.0, -3.4) for i in range(-3, 4)], [up(1.05 * i, -1.6 + 0.12 * i * i, -8.2 + 0.14 * i * i) for i in range(-3, 4)], 1.5 * s, DARK_F, mul(FEATHER, 1.1))


def nest(b, x, y, z, r):
    rng = b.rng
    for k in range(46):
        a = math.tau * k / 46 * 2 + rng.uniform(-0.1, 0.1)
        a2 = a + rng.uniform(0.3, 0.75) * rng.choice((-1, 1))
        r1, r2 = r * rng.uniform(0.8, 1.08), r * rng.uniform(0.8, 1.12)
        h = 4.2 * k / 46
        beam(b, (x + r1 * math.cos(a), y + h + rng.uniform(-0.4, 0.6), z + r1 * math.sin(a)), (x + r2 * math.cos(a2), y + h + rng.uniform(-0.4, 1.0), z + r2 * math.sin(a2)), rng.uniform(0.45, 0.85), TIMBER, mul(STICK, rng.uniform(0.75, 1.5)))
    for k in range(4):
        r0 = r * (0.86 - 0.24 * k)
        b.face([(x + r0 * math.cos(math.tau * i / 11), y + 2.6 - 0.45 * k, z + r0 * math.sin(math.tau * i / 11)) for i in range(11)], PAINT, mul((0.3, 0.24, 0.14), 0.8 + 0.15 * k), d=(0, 1, 0)) if k == 0 else None


def eagles_eyrie():
    """The Hobbit ch. 6, 7: the eyrie of the Lord of the Eagles, 'a wide shelf of rock on the mountain-side ... there was no path down on to it save by flying; and no path down off it
    except by jumping over a precipice'; the Great Shelf where the prisoners were set down lies apart. Pillars of split rock thrust out from the mountain, great nests of branches on
    their heads, the Eagles at rest or lifting their wings, looking east over the lands below (+Z). Drawn many times life. Original design."""
    b = B(9921)
    rng = b.rng
    b.uv_k = 1.6
    STACKS = ((0, 6, 50, 132), (-42, -44, 27, 206), (66, 4, 25, 92), (-74, 18, 20, 74), (34, -58, 36, 168), (0, -100, 70, 150), (20, 56, 17, 66))

    def shape(x, z):
        h = -8.0 - 1.5 * max(0.0, math.hypot(x, z) - 62)
        for q, (cx, cz, r, t) in enumerate(STACKS):
            a = math.atan2(z - cz, x - cx)
            d = math.hypot(x - cx, z - cz) / (r * (1 + 0.13 * math.sin(3 * a + q * 1.7) + 0.07 * math.sin(7 * a + q)))
            if d < 2.2:
                s = blocks(x + 7 * q, z, 17, 17, 2.0 + q)[0]
                y = t if d < 1 else t - (t * 0.34) * smooth(1.0, 1.08, d) - (t * 0.95) * smooth(1.04, 1.9, d) * (0.7 + 0.5 * s) + 13 * (s - 0.5) * smooth(1.0, 1.2, d)
                h = max(h, y)
        return h
    rf = rockface((0.56, 0.53, 0.5), high=1.35, seed=3.0, strata=7.0)
    rings = [0] + [6 + 5.4 * k for k in range(22)] + [130, 140]
    land = Land(b, shape, rings, 116, rf, jitter=0.02)
    top = {i: land.at(s[0], s[1]) for i, s in enumerate(STACKS)}
    for i, dx, dz, r in ((0, -18, -14, 19), (1, 0, 2, 16), (2, 2, -4, 14), (4, 2, 4, 17)):
        x, z = STACKS[i][0] + dx, STACKS[i][1] + dz
        nest(b, x, land.at(x, z), z, r)
    for i, dx, dz, yaw, s, spread, turn in ((0, 22, 26, 0.12, 2.6, 0.95, -0.4), (0, -17, -12, 0.35, 2.3, 0.0, 0.5), (1, 0, 4, -0.25, 2.2, 0.0, -0.6), (2, 5, 8, 0.4, 1.9, 0.0, 0.3), (4, 4, 6, -0.1, 2.1, 0.55, 0.2)):
        x, z = STACKS[i][0] + dx, STACKS[i][1] + dz
        eagle(b, Frame(x, land.at(x, z) + (2.0 if (i, dx) in ((0, -17), (1, 0), (4, 4)) else 0), z, yaw), s, spread, turn)
    for x, z in ((-22, -9), (-12, -17)):                                      # two eaglets in the great nest
        ico(b, (x - 9, top[0] + 5, z - 9), 3.2, PAINT, (0.6, 0.55, 0.47), squash=(1, 1.1, 1), jitter=0.16)
        ico(b, (x - 8.6, top[0] + 9, z - 8), 2.0, PAINT, (0.66, 0.6, 0.5), jitter=0.12)
        beam(b, (x - 8.6, top[0] + 9, z - 6.8), (x - 8.5, top[0] + 8.6, z - 4.6), 0.55, PAINT, (0.55, 0.42, 0.12))
    for x, z, h in ((-66, -30, 15), (52, -30, 13), (14, -88, 18), (-12, -96, 15), (-78, 20, 12)):      # a few pines holding to the clefts
        tree(b, x, land.at(x, z) - 1, z, h, h * 0.3, (0.06, 0.13, 0.075), kind="tall")
    b.ao = {"reach": 14}
    return b, (240, 240), 215


# ============================================================ the Front Porch
def giant(b, f, H, throw):
    """A stone-giant 'out for a game, hurling rocks at one another': the mountain's own stone got up on two legs, a boulder over its head or just let fly."""
    G = (0.4, 0.4, 0.415)
    up = lambda u, v, w: f(u * H, v * H, w * H)                                # noqa: E731
    L = lambda pts, radii, c=1.0: limb(b, [up(*p) for p in pts], [r * H for r in radii], ROCK, mul(G, c), n=7, tone=lambda p: b.rng.uniform(0.84, 1.18))      # noqa: E731
    for q in (-1, 1):
        L([(q * 0.1, 0.44, 0), (q * 0.15, 0.25, 0.07 * (1 + q)), (q * 0.17, 0.02, 0.04 * q)], [0.085, 0.075, 0.07])
        ico(b, up(q * 0.17, 0.02, 0.04 * q + 0.05), 0.085 * H, ROCK, mul(G, 0.9), squash=(0.9, 0.55, 1.4), jitter=0.2)
        ico(b, up(q * 0.2, 0.74, 0), 0.105 * H, ROCK, mul(G, 1.1), jitter=0.25)
    L([(0, 0.4, 0), (0, 0.52, 0.01), (0, 0.66, 0.0), (0, 0.79, -0.01)], [0.12, 0.14, 0.185, 0.14], 1.05)
    ico(b, up(0, 0.88, 0.05), 0.085 * H, ROCK, mul(G, 1.12), squash=(0.95, 1.1, 1), jitter=0.16)
    ico(b, up(0, 0.835, 0.115), 0.05 * H, ROCK, mul(G, 0.8), squash=(1.3, 0.8, 0.8), jitter=0.3)
    for q in (-1, 1):
        ico(b, up(q * 0.032, 0.9, 0.125), 0.013 * H, PAINT, (0.98, 0.86, 0.5))
    if throw:
        for q in (-1, 1):
            L([(q * 0.2, 0.75, 0), (q * 0.27, 0.93, -0.01), (q * 0.15, 1.09, 0.02)], [0.07, 0.058, 0.05])
        ico(b, up(0, 1.2, 0.03), 0.16 * H, ROCK, mul(G, 0.85), squash=(1.2, 0.9, 1), jitter=0.24)
    else:
        L([(-0.2, 0.75, 0), (-0.33, 0.68, 0.1), (-0.36, 0.72, 0.28)], [0.07, 0.058, 0.045])
        L([(0.2, 0.75, 0), (0.3, 0.6, -0.05), (0.27, 0.46, 0.04)], [0.07, 0.06, 0.05])
        ico(b, up(-0.36, 0.73, 0.31), 0.055 * H, ROCK, mul(G, 1.1), jitter=0.2)


def _front_porch(giants):
    b = B(9922)
    rng = b.rng
    b.uv_k = 1.5
    W2 = 165.0
    col = (0.5, 0.49, 0.48)
    mouth = lambda y: 17.0 * math.sqrt(max(0.0, 1 - (max(y, 0.0) / 25.0) ** 2.3)) if y < 25 else 0.0      # noqa: E731
    top = lambda x: max(2.0, (74 + 60 * fbm(x, 5, 46, 3, 5.0) + 26 * math.exp(-((x - 30) / 40) ** 2)) * (1 - 0.95 * smooth(84, W2, abs(x))))      # noqa: E731
    foot = lambda x, y: -10 + 16 * fbm(x, 0, 60, 2, 3.0) * smooth(24, 60, abs(x)) + 0.0009 * x * x      # noqa: E731
    calm = lambda x, y: (0.8, -9 - 0.02 * y) if abs(x) < 25 and y < 36 else 0      # noqa: E731
    cliff(b, -W2, W2, foot, top, 0.0, rockface(col, high=1.35, seed=7.0, strata=6.0), nx=84, ny=16, back=(86.0, 7), size=(24, 36), out=15, lean=0.12, calm=calm, seed=8.0,
          hole=lambda x, y: abs(x) < mouth(y) + 2.4 and y < 27)
    ys = [25 * k / 7 for k in range(8)]
    arch = [(-mouth(y), y) for y in ys] + [(mouth(y), y) for y in reversed(ys[:-1])]
    cave(b, Frame(0, 1.5, -8, 0), arch, 34, mul(col, 1.05), lip=2.0, bend=5.0, back=(0.03, 0.026, 0.024))
    b.face([(4, 1.8, -40.8), (7, 1.8, -40.8), (6.4, 13, -40.8), (5.4, 15, -40.8)], PAINT, (0.45, 0.13, 0.03), d=(0, 0, 1))      # the crack at its back, a red light far within
    # the path along the ledge: a kerb of stones on the side of the fall, cairns to mark it under the snow
    P = [(-150, 20), (-104, 17), (-60, 13), (-20, 16), (22, 15), (64, 12), (108, 18), (150, 24)]
    for (x0, z0), (x1, z1) in zip(P, P[1:]):
        m = 5
        for i in range(m):
            t = (i + 0.5) / m
            x, z = x0 + (x1 - x0) * t, z0 + (z1 - z0) * t
            yaw = math.atan2(-(z1 - z0), x1 - x0) + rng.uniform(-0.12, 0.12)
            obox(b, Frame(x, 0, z, yaw), -3.7, 3.7, -5, 1.4 + rng.uniform(-0.3, 0.3), -4.2, 4.2, STONE, mul((0.52, 0.5, 0.48), rng.uniform(0.84, 1.1)))
            if rng.random() < 0.75:
                ico(b, (x + rng.uniform(-2, 2), 1.4, z + 6.4), rng.uniform(1.6, 3.0), ROCK, mul(col, rng.uniform(0.85, 1.15)), jitter=0.3)
        for k in range(4):
            ico(b, (x0 + 1, 1.8 + 2.0 * k, z0 + 9), 2.7 - 0.55 * k, ROCK, mul(col, rng.uniform(0.95, 1.25)), squash=(1, 0.6, 1), jitter=0.2)
    for _ in range(16):                                                       # wind-bent pines
        x, z = rng.uniform(-150, 150), rng.uniform(38, 96)
        h = rng.uniform(9, 16)
        tree(b, x, -2, z, h, h * 0.3, (0.05, 0.12, 0.07), kind="tall")
    scree(b, 46, lambda: (rng.uniform(-158, 158), rng.uniform(28, 90)), (2.2, 7), col)
    scree(b, 26, lambda: (lambda x: None if abs(x) < 24 else (x, foot(x, 0) + rng.uniform(6, 16)))(rng.uniform(-158, 158)), (2.6, 6.5), col)
    if giants:                                                                # the thunder-battle, on the crags either side
        for sx, thr in ((-1, True), (1, False)):
            x = sx * 116
            for k in range(5):
                ico(b, (x + rng.uniform(-12, 12), 8 + 7 * k, -36 + rng.uniform(-8, 8)), 23 - 3 * k, ROCK, mul(col, rng.uniform(0.8, 1.05)), squash=(1.1, 0.8, 1), jitter=0.26)
            giant(b, Frame(x, 41, -36, -sx * 1.15), 84, thr)
        for x, y, s in ((-38, 150, 8.5), (-8, 166, 6.5), (24, 158, 7.5)):     # their stones in the air between them
            ico(b, (x, y, -38), s, ROCK, mul(col, 0.8), jitter=0.3)
    b.ao = {"reach": 12}
    return b, (2 * W2, 200), 110


def front_porch():
    """The Hobbit ch. 4 'Over Hill and Under Hill': high in the Pass, beside the narrow path with 'a cliff on one side and a dreadful fall on the other', a dry cave, 'not too large and
    mysterious'; at its back a crack opens: the goblins' Front Porch. The path runs along the ledge before it, cairns beside it. Faces +Z. Original design."""
    return _front_porch(False)


def front_porch_giants():
    """The same on the night of the thunder-battle, midsummer TA 2941: 'Bilbo saw that across the valley the stone-giants were out, and were hurling rocks at one another for a game'."""
    return _front_porch(True)


# ============================================================ Shelob's lair
def shelobs_lair():
    """TT IV-9 'Shelob's Lair': at the head of the Winding Stair the dark cliffs rise on either hand, and in the great grey wall 'the cave-opening large and forbidding': Torech Ungol.
    A foul reek comes from it (the app's), great webs across it, 'orb upon orb ... the grey net' that Sting cut; bones and rags of silk on the ledge; far in, two clusters of eyes and
    groping claws. The last of the stair climbs to it from the west (+Z). Drawn larger than life. Original design."""
    b = B(9923)
    rng = b.rng
    b.uv_k = 1.6
    W2 = 112.0
    col = (0.25, 0.245, 0.26)
    MW, MH = 25.0, 44.0
    mouth = lambda y: MW * (1 - 0.12 * math.sin(y * 0.4)) * math.sqrt(max(0.0, 1 - (max(y, 0.0) / MH) ** 1.9)) if y < MH else 0.0      # noqa: E731
    top = lambda x: max(3.0, (118 + 74 * fbm(x, 5, 40, 3, 5.0)) * (1 - 0.93 * smooth(56, W2, abs(x))))      # noqa: E731
    foot = lambda x, y: -10 + 34 * smooth(34, 104, abs(x)) + 8 * fbm(x, 0, 40, 2, 3.0)      # noqa: E731
    calm = lambda x, y: (0.8, -10 - 0.05 * y) if abs(x) < MW + 9 and y < MH + 10 else 0      # noqa: E731
    cliff(b, -W2, W2, foot, top, 0.0, rockface(col, high=1.4, seed=5.0, strata=8.0), nx=76, ny=22, back=(92.0, 7), size=(17, 58), out=17, lean=0.13, calm=calm, seed=11.0,
          hole=lambda x, y: abs(x) < mouth(y) + 3 and y < MH + 2)
    ys = [MH * k / 8 for k in range(9)]
    arch = [(-mouth(y), y) for y in ys] + [(mouth(y), y) for y in reversed(ys[:-1])]
    cave(b, Frame(0, 5, -8, 0), arch, 58, mul(col, 0.95), lip=3.0, bend=-6.0, stones=1.5)
    for sx, h, lean in ((-1, 74, 0.16), (1, 62, -0.2)):                         # fangs of rock before the wall
        x = sx * (MW + 21)
        loft(b, [[(x + r * 11 * math.cos(math.tau * i / 6) + lean * y, y, 4 + r * 9 * math.sin(math.tau * i / 6)) for i in range(6)] for y, r in ((-8, 1.25), (h * 0.3, 0.95), (h * 0.65, 0.6), (h, 0.1))], ROCK, mul(col, 1.1), tone=lambda p: rng.uniform(0.84, 1.16))
    # the ledge and the last of the stair
    obox(b, Frame(0, 0, 0, 0), -44, 44, -30, 5, -14, 26, ROCK, mul(col, 1.2))
    for k in range(13):
        w = 15 + 0.5 * k
        obox(b, Frame(0.9 * k * math.sin(k * 0.24), 0, 0, 0), -w, w, -44, 4 - 2.3 * k, 26 + 3.6 * k, 29.6 + 3.6 * k, ROCK, mul(col, 1.45 if k % 2 else 1.2))
    for sx in (-1, 1):
        for k in range(6):
            ico(b, (sx * (21 + 1.0 * k), 4 - 4.6 * k, 29 + 8 * k), rng.uniform(5, 8), ROCK, mul(col, rng.uniform(0.9, 1.2)), squash=(1, 1.3, 1), jitter=0.3)
    # the webs across the mouth, one within the other, a way hewn through the lowest
    f = Frame(0, 5, -5, 0)
    web(b, f(-MW * 0.98, 22, 0), f(MW * 0.9, 25, 1), tall=0.86, spokes=17, rings=9, r=0.42, torn=0.35)
    web(b, f(-MW * 0.8, 14, -12), f(MW * 0.85, 17, -14), tall=0.95, spokes=13, rings=7, r=0.36, torn=0.3)
    for _ in range(16):                                                       # ropes of it to the rocks about
        a = rng.uniform(0.15, math.pi - 0.15)
        p = f(MW * 0.9 * math.cos(a), 8 + (MH - 10) * math.sin(a), 2)
        q = f((MW + rng.uniform(6, 22)) * math.cos(a), 6 + (MH + rng.uniform(4, 22)) * math.sin(a), -4)
        thread(b, p, q, 0.4)
    for x, y, z, d, s in ((-15, 47, 1, 9, 3.6), (13, 45, 2, 14, 3.0), (18, 38, 3, 6, 2.4)):                 # what she keeps by her
        bundle(b, (x, y, z), d, s, mul(SILK, 0.85))
    for sx in (-1, 1):                                                        # she: two clusters of eyes, her forelegs feeling out along the walls
        for u, v, r in ((3.0, 16, 1.7), (5.6, 17.6, 1.1), (5.0, 13.8, 1.0), (2.4, 13.2, 0.8), (7.4, 15.6, 0.7)):
            ico(b, (-2 + sx * u, 5 + v, -34 + 0.3 * u), r, PAINT, (0.6, 0.85, 0.3))
        limb(b, [(-2 + sx * 5, 13, -40), (-1 + sx * 15, 34, -24), (sx * 19, 20, -4), (sx * 15, 5.2, 9)], [2.6, 2.1, 1.5, 0.4], PAINT, (0.075, 0.066, 0.07), n=6)
        limb(b, [(-2 + sx * 4, 12, -40), (-1 + sx * 9, 27, -30), (sx * 11, 12, -16), (sx * 8, 5.2, -7)], [2.4, 1.9, 1.3, 0.35], PAINT, (0.06, 0.054, 0.058), n=6)
    BONE = (0.72, 0.68, 0.56)
    for _ in range(34):
        x, z = rng.uniform(-36, 36), rng.uniform(2, 25)
        a, L = rng.uniform(0, 3.14), rng.uniform(1.6, 3.8)
        beam(b, (x - L * math.cos(a), 5.5, z - L * math.sin(a)), (x + L * math.cos(a), 5.9, z + L * math.sin(a)), 0.4, PAINT, mul(BONE, rng.uniform(0.7, 1.05)))
    for x, z in ((-20, 12), (24, 17), (9, 21)):
        ico(b, (x, 6.4, z), 1.6, PAINT, BONE, squash=(0.85, 1, 1.1))
    scree(b, 40, lambda: (rng.choice((-1, 1)) * rng.uniform(40, 106), rng.uniform(14, 46)), (3, 9), mul(col, 1.05), ground=lambda x, z: -3 + 8 * smooth(40, 100, abs(x)))
    b.ao = {"reach": 14}
    return b, (2 * W2, 200), 150


# ============================================================ Mirkwood
def old_tree(b, x, z, h, lean, col=(0.085, 0.07, 0.058), leaf=((0.045, 0.1, 0.05), (0.06, 0.115, 0.05), (0.04, 0.085, 0.05)), y=0.0):
    """One of Mirkwood's: a huge and gnarled bole, writhing roots, twisted boughs, dark leaves in heavy layers. Returns points high on it, for webs."""
    rng = b.rng
    r0 = h * 0.062
    lx, lz = lean
    T = lambda t: Vector((x + lx * t * t + 0.03 * h * math.sin(5 * t + x), y + h * 0.76 * t, z + lz * t * t + 0.03 * h * math.cos(4.3 * t + z)))      # noqa: E731
    tone = lambda p: rng.uniform(0.8, 1.25)                                    # noqa: E731
    limb(b, [T(t) for t in (-0.03, 0.05, 0.16, 0.34, 0.55, 0.78, 1.0)], [r0 * k for k in (1.75, 1.35, 1.02, 0.86, 0.8, 0.66, 0.42)], PAINT, col, n=9, tone=tone)
    for q in range(6):
        a = math.tau * q / 6 + rng.uniform(-0.3, 0.3)
        L = r0 * rng.uniform(2.6, 4.2)
        c, s = math.cos(a), math.sin(a)
        c1, s1 = math.cos(a + 0.4), math.sin(a + 0.4)
        limb(b, [(x + c * r0 * 0.7, y + r0 * 1.5, z + s * r0 * 0.7), (x + c * r0 * 1.7, y + r0 * 0.6, z + s * r0 * 1.7), (x + c1 * L, y - 0.2 * r0, z + s1 * L)], [r0 * 0.5, r0 * 0.36, r0 * 0.12], PAINT, col, n=5, tone=tone)
    pts = []
    for q in range(7):
        t = 0.68 + 0.32 * (q + 0.5) / 7
        a = q * 2.4 + rng.uniform(-0.3, 0.3)
        p, L = T(t), h * rng.uniform(0.17, 0.25)
        c, s = math.cos(a), math.sin(a)
        e = p + Vector((c * L, h * 0.09, s * L))
        limb(b, [p, p + Vector((c * L * 0.5, h * rng.uniform(-0.01, 0.05), s * L * 0.5)), e], [r0 * 0.4, r0 * 0.27, r0 * 0.12], PAINT, col, n=5, tone=tone)
        pts.append(e)
        for _ in range(2):
            o = Vector((rng.uniform(-1, 1), rng.uniform(-0.2, 0.5), rng.uniform(-1, 1))) * h * 0.075
            ico(b, e + o + Vector((0, h * 0.045, 0)), h * rng.uniform(0.07, 0.1), PAINT, mul(rng.choice(leaf), rng.uniform(0.8, 1.3)), squash=(1.25, 0.6, 1.25), sub=1, jitter=0.13)
    e = T(1.0)
    for _ in range(3):
        ico(b, e + Vector((rng.uniform(-1, 1) * h * 0.08, h * rng.uniform(0.02, 0.14), rng.uniform(-1, 1) * h * 0.08)), h * 0.115, PAINT, mul(rng.choice(leaf), rng.uniform(0.9, 1.35)), squash=(1.2, 0.65, 1.2), sub=1, jitter=0.12)
    for _ in range(3):                                                        # moss and lichen hanging
        p = pts[rng.randrange(len(pts))]
        _both(b, [p + Vector((-2, 0, 0)), p + Vector((2, 0, 0.6)), p + Vector((0.4, -h * rng.uniform(0.07, 0.13), 0.4))], PAINT, (0.22, 0.24, 0.2), 1.0)
    return T, pts


def _spiders(dwarves):
    b = B(9924)
    rng = b.rng
    # a glade open to the south (+Z), the great trees about it in a horseshoe, two rows deep behind
    T = []
    for a, r, h in ((-2.8, 100, 150), (-2.2, 92, 176), (-1.62, 92, 196), (-1.02, 92, 172), (-0.45, 100, 182), (0.1, 106, 138), (3.0, 110, 128), (-1.9, 128, 212), (-1.3, 130, 200)):
        x, z = r * math.cos(a), r * math.sin(a)
        T.append((x, z, h, old_tree(b, x, z, h, (0.09 * x, 0.09 * z))))
    S = lambda i, t: T[i][3][0](t)                                             # noqa: E731
    for i, j, t0, t1, tall in ((0, 1, 0.52, 0.5, 1.0), (1, 2, 0.62, 0.55, 0.95), (2, 3, 0.5, 0.6, 1.1), (3, 4, 0.52, 0.5, 1.0), (4, 5, 0.42, 0.46, 0.85), (6, 0, 0.42, 0.38, 0.8)):
        web(b, S(i, t0), S(j, t1), tall=tall, spokes=15, rings=8, r=0.55, sag=3, torn=0.25)
    for _ in range(26):                                                       # ropes of silk from bough to bough
        i, j = rng.sample(range(7), 2)
        p, q = S(i, rng.uniform(0.4, 0.95)), S(j, rng.uniform(0.3, 0.9))
        m = (p + q) / 2 - Vector((0, 9, 0))
        thread(b, p, m, 0.4)
        thread(b, m, q, 0.4)
    # the high branch across the glade, and what hangs from it
    p, q = S(1, 0.66), S(4, 0.62)
    p, q = p + Vector((0, 0, 22)), q + Vector((0, 0, 30))
    limb(b, [S(1, 0.62), p, (p + q) / 2 + Vector((0, 7, 0)), q, S(4, 0.58)], [5.5, 4.4, 3.4, 3.8, 5], PAINT, (0.085, 0.07, 0.058), n=7)
    BEARD = [(0.5, 0.2, 0.06), (0.75, 0.72, 0.66), (0.12, 0.09, 0.07), (0.55, 0.4, 0.14), (0.3, 0.17, 0.08), (0.7, 0.55, 0.2)]
    n = 12 if dwarves else 5
    for k in range(n):
        t = (k + 0.7) / (n + 0.4)
        w = p.lerp(q, t) + Vector((0, 7 * math.sin(math.pi * t) - 3, 0))
        bundle(b, tuple(w), rng.uniform(9, 24), rng.uniform(4.0, 4.9) if dwarves else rng.uniform(2.6, 4.4), mul(SILK, rng.uniform(0.82, 1.0)), face=BEARD[k % 6] if dwarves else None)
    # the spiders
    for x, z, yaw, s in ((-6, -8, 0.2, 4.6), (-46, 26, 1.0, 3.6), (44, 30, -0.9, 3.8), (26, 66, -0.3, 3.0)):
        spider(b, Frame(x, 0.5, z, yaw), s)
    for i, j, t0, t1, s, tw in ((1, 2, 0.62, 0.55, 3.0, 0.4), (3, 4, 0.52, 0.5, 2.7, 2.2)):       # on their webs
        m = (S(i, t0) + S(j, t1)) / 2 - Vector((0, 3, 0))
        U = (S(j, t1) - S(i, t0)).normalized()
        N = Vector((-U.z, 0, U.x))
        N = N if N.z > 0 else -N

        class Up:                                                             # a frame standing on the web: its "up" is out of the wheel
            o = m

            def __call__(self, u, v, w, m=m, U=U, N=N, tw=tw):
                c, d = math.cos(tw), math.sin(tw)
                return m + U * (u * c - w * d) + Vector((0, 1, 0)) * (u * d + w * c) + N * (v + 0.5)
        spider(b, Up(), s)
    for _ in range(30):                                                       # toadstools, dead wood
        x, z = rng.uniform(-90, 90), rng.uniform(-60, 96)
        if rng.random() < 0.5:
            c = rng.choice(((0.55, 0.12, 0.07), (0.6, 0.5, 0.35), (0.4, 0.33, 0.45)))
            h = rng.uniform(2.4, 4.6)
            beam(b, (x, -1, z), (x, h, z), 0.6, PAINT, (0.62, 0.58, 0.48))
            ico(b, (x, h, z), h * 0.62, PAINT, c, squash=(1, 0.5, 1))
        else:
            a, L = rng.uniform(0, 3), rng.uniform(5, 13)
            limb(b, [(x - L * math.cos(a), 0.6, z - L * math.sin(a)), (x, 1.6, z), (x + L * math.cos(a), 0.9, z + L * math.sin(a))], [1.4, 1.2, 0.5], PAINT, (0.1, 0.085, 0.065), n=5)
    b.ao = {"reach": 14}
    return b, (240, 240), 210


def mirkwood_spiders():
    """The Hobbit ch. 8 'Flies and Spiders': deep in Mirkwood, off the elf-path, 'a patch of dense black shadow' that was 'made by spider-webs one behind and over and tangled with
    another'; the great spiders in their glade among huge and gnarled trees; bundles hanging from a high branch. Open to the south (+Z). Drawn many times life. Original design."""
    return _spiders(False)


def mirkwood_spiders_dwarves():
    """The same in the autumn of TA 2941: 'a dozen bundles hanging in a row from a high branch', here a nose, there a beard sticking out: the dwarves, before Bilbo cut them down."""
    return _spiders(True)
