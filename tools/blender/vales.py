"""Four places of the War of the Ring that lie in open country: Dunharrow, the Hill of Erech, the Fords of Isen and the Field of Cormallen. Listed in
make_map_free.py (which imports this module lazily); same conventions: real metres, +Y up, front +Z, at most 4 materials. Original designs, worked out from the
text only. The low ground is the map's own: only what stands on it is modelled."""
import math

import city_kit as K
import make_map_free as F
from make_map_free import B, GLOW, LIFT, PAINT, ROCK, Frame, Vector, beam, cone, cyl, fbm, grid_xy, ico, mul, obox, pine, pukel, ribbon, smooth, tree

# (greens of turf keep their red within 1.15 of their green, or leaf() takes them for foliage and deepens them)
ROHAN = (0.13, 0.58, 0.3)                    # the green of the Mark, once leaf() has deepened it
EARTH = (0.27, 0.2, 0.115)                   # a trodden road
WHITE_ = (0.8, 0.78, 0.7)
WOOD = (0.2, 0.13, 0.075)


def pavilion(b, x, y, z, r, h, c1, c2, top=None, n=10, yaw=0.0):
    """A round pavilion: low striped walls, a steep striped roof with a scalloped eave, a knob or a streamer."""
    at = lambda a, q: (x + q * math.sin(a + yaw), z + q * math.cos(a + yaw))                 # noqa: E731
    for k in range(n):
        a, e = math.tau * k / n, math.tau * (k + 1) / n
        c = c1 if k % 2 else c2
        p, q = at(a, r), at(e, r)
        b.face([(p[0], y - 1.5, p[1]), (q[0], y - 1.5, q[1]), (q[0], y + h * 0.36, q[1]), (p[0], y + h * 0.36, p[1])], PAINT, mul(c, 0.86), away=(x, y, z))
        u, v, m = at(a, r * 1.13), at(e, r * 1.13), at((a + e) / 2, r * 1.15)
        s, t = at(a, r * 0.42), at(e, r * 0.42)
        b.face([(u[0], y + h * 0.35, u[1]), (v[0], y + h * 0.35, v[1]), (t[0], y + h * 0.68, t[1]), (s[0], y + h * 0.68, s[1])], PAINT, c, away=(x, y + h * 0.2, z))
        b.face([(s[0], y + h * 0.68, s[1]), (t[0], y + h * 0.68, t[1]), (x, y + h, z)], PAINT, mul(c, 1.05), away=(x, y + h * 0.3, z))
        b.face([(u[0], y + h * 0.35, u[1]), (v[0], y + h * 0.35, v[1]), (m[0], y + h * 0.26, m[1])], PAINT, mul(c2 if k % 2 else c1, 0.9), away=(x, y + h * 0.3, z))
    p, q = at(-0.17, r * 1.02), at(0.17, r * 1.02)                          # the way in
    b.face([(p[0], y, p[1]), (q[0], y, q[1]), (x + (p[0] + q[0] - 2 * x) / 2, y + h * 0.31, z + (p[1] + q[1] - 2 * z) / 2)], PAINT, (0.05, 0.035, 0.025), away=(x, y, z))
    if top:
        K.banner(b, x, y + h * 0.9, z, h * 0.62, top, L=h * 0.55, W=h * 0.24, yaw=0.9)
    else:
        ico(b, (x, y + h * 1.02, z), h * 0.04, PAINT, (0.6, 0.4, 0.05), jitter=0.0)


def tent(b, x, y, z, yaw, w, d, h, c):
    """A ridge tent with its poles showing and a dark way in."""
    f = Frame(x, y, z, yaw)
    for s in (-1, 1):
        b.face([f(s * w / 2, -1, -d / 2), f(s * w / 2, -1, d / 2), f(0, h, d / 2 * 1.06), f(0, h, -d / 2 * 1.06)], PAINT, mul(c, 1.0 if s > 0 else 0.8), away=f(0, 0, 0))
        b.face([f(-w / 2, -1, s * d / 2), f(w / 2, -1, s * d / 2), f(0, h, s * d / 2)], PAINT, mul(c, 0.72), away=f(0, 0, 0))
        beam(b, f(0, h * 0.8, s * d * 0.53), f(0, h * 1.14, s * d * 0.53), 0.35, PAINT, WOOD)
    b.face([f(-w * 0.13, -0.5, d / 2 + 0.12), f(w * 0.13, -0.5, d / 2 + 0.12), f(0, h * 0.66, d / 2 + 0.12)], PAINT, (0.05, 0.035, 0.025), d=tuple(Vector(f(0, 0, 1)) - Vector(f(0, 0, 0))))


def horse(b, x, y, z, yaw, s, c):
    """A horse standing (withers about 1.6 m times s)."""
    f = Frame(x, y, z, yaw)
    obox(b, f, -0.36 * s, 0.36 * s, 0.85 * s, 1.6 * s, -1.0 * s, 0.85 * s, PAINT, c)
    for u in (-0.24, 0.24):
        for w in (-0.85, 0.7):
            obox(b, f, (u - 0.1) * s, (u + 0.1) * s, -0.3, 0.9 * s, (w - 0.1) * s, (w + 0.1) * s, PAINT, mul(c, 0.7), top=False)
    beam(b, f(0, 1.35 * s, 0.75 * s), f(0, 2.15 * s, 1.35 * s), 0.21 * s, PAINT, c)
    beam(b, f(0, 2.2 * s, 1.2 * s), f(0, 1.9 * s, 1.85 * s), 0.16 * s, PAINT, mul(c, 0.92))
    beam(b, f(0, 1.5 * s, -0.95 * s), f(0, 0.6 * s, -1.25 * s), 0.1 * s, PAINT, mul(c, 0.5))


COATS = [(0.5, 0.48, 0.44), (0.2, 0.11, 0.05), (0.13, 0.075, 0.04), (0.33, 0.2, 0.08), (0.05, 0.04, 0.035), (0.42, 0.3, 0.14)]


def standing(b, x, y, z, h, w, col, lean=0.0, yaw=0.0):
    """An unshapen standing stone: five rough sides, a slanted broken top, leaning."""
    rng = b.rng
    n = 5
    lx, lz = lean * h * math.cos(yaw), lean * h * math.sin(yaw)
    p0 = [(x + w * rng.uniform(0.85, 1.15) * math.cos(math.tau * k / n + yaw), z + w * 0.72 * rng.uniform(0.85, 1.15) * math.sin(math.tau * k / n + yaw)) for k in range(n)]
    m = [(x + lx * 0.55 + (p[0] - x) * 0.94, z + lz * 0.55 + (p[1] - z) * 0.94) for p in p0]
    t = [(x + lx + (p[0] - x) * 0.55, z + lz + (p[1] - z) * 0.55) for p in p0]
    ty = [y + h * rng.uniform(0.82, 1.06) for _ in range(n)]
    for k in range(n):
        j = (k + 1) % n
        c = mul(col, 0.8 + 0.24 * (k % 3) / 2)
        b.face([(p0[k][0], y - 3, p0[k][1]), (p0[j][0], y - 3, p0[j][1]), (m[j][0], y + h * 0.55, m[j][1]), (m[k][0], y + h * 0.55, m[k][1])], ROCK, c, away=(x, y, z))
        b.face([(m[k][0], y + h * 0.55, m[k][1]), (m[j][0], y + h * 0.55, m[j][1]), (t[j][0], ty[j], t[j][1]), (t[k][0], ty[k], t[k][1])], ROCK, mul(c, 1.06), away=(x, y, z))
        b.face([(t[k][0], ty[k], t[k][1]), (t[j][0], ty[j], t[j][1]), (x + lx, y + h * 0.98, z + lz)], ROCK, mul(col, 1.2), d=(0, 1, 0))


def crags(b, EX, y0, face, top, col, nx=90, ny=11, nb=7, deep=120.0, smoothed=None, snowless=(0.1, 0.12, 0.05), turf_at=-0.05, turf_ends=False):
    """A wall of cliffs along X looking +Z: `face(x, y)` its line, `top(x)` its height over y0; the brink runs back `deep` metres and falls away behind."""
    P = []
    for i in range(nx + 1):
        x = -EX + 2 * EX * i / nx
        H = top(x)
        c = []
        for j in range(ny + 1):
            y = H * j / ny
            jx = x + (EX / nx * 0.5 * math.sin(i * 12.9 + j * 78.2) if j and not (smoothed and smoothed(x, y)) else 0)
            c.append((jx, y0 + y - (8 if j == 0 else 0), face(x, y)))
        z1 = c[-1][2]
        for q in range(1, nb + 1):
            t = q / nb
            y = H * (1 + 0.3 * math.sin(math.pi * min(1.0, t * 1.15) * 0.5)) + (26 * fbm(x, q * 17, 46, 3, 21.0) - 5) * min(1, H / 60) * (1 - t)
            c.append((x + 3 * math.sin(i * 3.1 + q * 7.7), y0 + y * (1 - smooth(0.62, 1.0, t)) - 4 * t, z1 - deep * t))
        P.append(c)
    for i in range(nx):
        for j in range(ny + nb):
            q = (P[i][j], P[i + 1][j], P[i + 1][j + 1], P[i][j + 1])
            for tri in ((q[0], q[1], q[2]), (q[0], q[2], q[3])):
                v = [Vector(p) for p in tri]
                n = (v[1] - v[0]).cross(v[2] - v[0])
                if n.length < 1e-6:
                    continue
                n.normalize()
                if (n.z < 0 and j < ny) or (n.y < 0 and j >= ny):
                    n = -n
                m = (v[0] + v[1] + v[2]) / 3
                s = 0.66 + 0.45 * max(0, n.y) + 0.14 * n.x + 0.16 * fbm(m.x, m.y, 26, 2, 31.0) + 0.08 * math.sin(m.y / 4.6 + 2 * fbm(m.x, 0, 50, 2, 6.0))
                if n.y > 0.74 and fbm(m.x, m.z, 30, 2, 41.0) > turf_at or turf_ends and n.y > 0.3 and abs(m.x) > EX * (0.86 - 0.3 * n.y + 0.14 * fbm(m.x, m.y, 24, 2, 51.0)):
                    b.face(tri, PAINT, mul(snowless, 0.8 + 0.4 * s), d=tuple(n))
                else:
                    b.face(tri, ROCK, mul(col, s), d=tuple(n))


def dunharrow(scene=False):
    """RotK V-3 'The Muster of Rohan': at the head of Harrowdale the road climbs the cliff in zig-zags, now on the left hand, now on the right, and at every turn sit the
    Púkel-men, squat and worn, 'clumsy-limbed, squatting cross-legged with their stumpy arms folded on fat bellies'. Above lies the Firienfeld, a green mountain-field of
    grass and heath high above the deep-delved Snowbourn, on the lap of the great mountains; a double line of unshaped standing stones divides it and dwindles into the black
    trees of the Dimholt, under the sheer wall of the Dwimorberg where the Dark Door gapes, signs and figures carved above its arch, a single mighty stone like a finger of doom
    before it. The camp of the Muster: tents and booths by companies, horses at their lines, the king's pavilion. The field is at the origin, Harrowdale 96 m below."""
    b = B(9811)
    rng = b.rng
    NL, ZF, ZT, Y0, XT = 7, 200.0, 102.0, -96.0, 92.0
    D, DY = (ZF - ZT) / NL, -Y0 / NL

    def leg_y(k, x):
        s = 1 if k % 2 == 0 else -1
        return Y0 + DY * (k + (max(-XT, min(XT, x)) * s + XT) / (2 * XT))

    def field_h(x, z):
        return 0.035 * (ZT - z) * smooth(ZT + 1, 60, z)

    def fn(x, z):
        ax = abs(x)
        if z >= ZF:
            return Y0 - 1.0 - 12 * smooth(ZF + 2, ZF + 26, z)
        if z <= ZT:
            return -34 * smooth(172, 205, ax) + field_h(x, z) + 0.6 * smooth(ZT - 9, ZT, z) - 7 * smooth(ZT - 3, ZT - 12 - 5 * fbm(x, 0, 30, 2, 2.0), z)               # (past the brink the map's own field)
        k = min(NL - 1, int((ZF - z) / D))
        t = (ZF - z) / D - k
        y0 = leg_y(k, x)
        nxt = leg_y(k + 1, x) if k < NL - 1 else field_h(x, ZT)
        shelf = y0 if t <= 0.5 else y0 + (nxt - y0) * smooth(0.5, 0.95, t)
        g = (ZF - z) / (ZF - ZT)
        step = math.floor(g * 5 + 1.9 * fbm(x, 0, 34, 3, 3.0)) / 5 + 0.1                 # the cliff either side: ledges and buttresses
        crag = Y0 - Y0 * min(1.0, max(0.0, step)) + 9 * fbm(x, z, 22, 3, 5.0)
        crag -= 60 * smooth(165, 225, ax)
        w = smooth(101, 112, ax)
        return shelf * (1 - w) + min(crag, 3.0) * w

    def paint(x, z, y, n):
        v = 0.88 + 0.2 * fbm(x, z, 24, 3, 7.0)
        if n.y > 0.93 and abs(x) < 104 and ZT - 1 < z < ZF + 1:
            return PAINT, mul(EARTH, v)
        if n.y > 0.72:
            return PAINT, mul((0.27, 0.3, 0.05), v)
        return ROCK, mul((0.33, 0.32, 0.31), (0.7 + 0.45 * max(n.y, 0) + 0.12 * n.x) * v)
    xs = [-232 + 10 * i for i in range(13)] + [-104] + [-96 + 8 * i for i in range(25)] + [104] + [112 + 10 * i for i in range(13)]
    zs = [ZT - 20, ZT - 13, ZT - 8, ZT - 4, ZT, ZF + 2, ZF + 26]
    for k in range(NL):
        zs += [ZF - (k + 0.5) * D, ZF - (k + 0.95) * D, ZF - k * D]
    grid_xy(b, xs, sorted(set(round(v, 3) for v in zs)), fn, paint, floor=Y0 - 20)
    for _ in range(170):                                                     # firs and scrub on the ledges either side
        x, z = rng.choice((-1, 1)) * rng.uniform(116, 186), rng.uniform(ZT + 4, ZF - 4)
        y = fn(x, z)
        if abs(fn(x, z + 3) - y) > 2.6 or abs(fn(x, z - 3) - y) > 2.6 or abs(x) > 160 and rng.random() < 0.5:
            continue
        if rng.random() < 0.6:
            pine(b, x, y + LIFT - 1, z, rng.uniform(12, 20), rng.uniform(3.6, 5.2), mul((0.03, 0.08, 0.045), rng.uniform(0.8, 1.3)))
        else:
            ico(b, (x, y + LIFT + 0.8, z), rng.uniform(1.8, 3.2), PAINT, (0.09, 0.15, 0.04), squash=(1.3, 0.7, 1), jitter=0.2)
    for k in range(1, NL):                                                   # a low kerb of set stones along each leg
        ze = ZF - k * D - 0.4
        for q in range(15):
            xa = -XT + 2 * XT * (q + 0.5) / 15
            f = Frame(xa, leg_y(k, xa) + LIFT, ze, rng.uniform(-0.06, 0.06))
            obox(b, f, -5.2, 5.2, -2, rng.uniform(1.2, 2.2), -0.8, 0.8, ROCK, mul((0.44, 0.42, 0.39), rng.uniform(0.8, 1.15)))
    spots = [(-XT - 6, ZF - 0.3 * D)] + [((1 if k % 2 == 0 else -1) * (XT + 6), ZF - (k + 1) * D + 0.5) for k in range(NL - 1)] + [(XT + 6, ZT + 1.5)]
    for k, (x, z) in enumerate(spots):                                        # the Púkel-men, great and squat, one at every turn
        y = leg_y(min(k, NL - 1), math.copysign(XT, x)) if k else Y0
        ico(b, (x, y - 3, z), 11, ROCK, (0.3, 0.29, 0.28), squash=(1, 0.5, 0.8), jitter=0.12)
        pukel(b, x, y + 1.6, z, math.copysign(0.45, x), s=2.1, mat=ROCK, col=(0.5, 0.48, 0.42))
    gy = field_h
    way = [(XT + 2, ZT - 2), (74, 90), (34, 78), (6, 62), (0, 40), (0, -250)]
    ribbon(b, way, 9, gy, PAINT, EARTH, lift=0.5, step=12)

    # ---- the double line of standing stones, dwindling into the wood
    for side in (-1, 1):
        for q in range(23):
            z = 46 - q * 13.6
            standing(b, side * 13.5 + rng.uniform(-1.4, 1.4), gy(0, z), z + rng.uniform(-2, 2), rng.uniform(9, 15) * (1 - 0.012 * q), rng.uniform(2.2, 3.4),
                     mul((0.23, 0.225, 0.22), rng.uniform(0.75, 1.2)), lean=rng.uniform(-0.2, 0.2), yaw=rng.uniform(0, 6))

    if scene:
        # ---- the camp, by companies
        CLOTH = [((0.62, 0.55, 0.4), (0.5, 0.42, 0.28)), (ROHAN, (0.62, 0.56, 0.4)), ((0.7, 0.67, 0.58), (0.58, 0.54, 0.45)), ((0.4, 0.19, 0.06), (0.62, 0.52, 0.34)),
                 ((0.5, 0.34, 0.09), (0.6, 0.54, 0.4))]
        camps = [(-78, 34, 0), (-150, 6, 1), (-62, -52, 2), (-148, -86, 3), (-86, -138, 4), (-214, -40, 2), (150, 26, 3), (66, -28, 0), (142, -62, 2), (70, -112, 1), (158, -148, 4),
                 (222, -20, 0), (-196, 66, 4), (214, 62, 1)]
        for cx, cz, ci in camps:
            c1, c2 = CLOTH[ci]
            y = gy(cx, cz)
            pavilion(b, cx, y, cz, rng.uniform(6.4, 7.6), rng.uniform(15, 18), c1, c2, top=ROHAN if rng.random() < 0.6 else (0.5, 0.33, 0.04), yaw=math.atan2(-cx, 30))
            n = rng.randint(7, 9)
            for k in range(n):                                                    # the riders' tents in a ring about their captain's, opening inward
                a = math.tau * (k + 0.5 + rng.uniform(-0.12, 0.12)) / n
                r = rng.uniform(23, 28)
                x, z = cx + r * 1.12 * math.sin(a), cz + r * math.cos(a)
                if abs(x) < 26 or z > 88:
                    continue
                tent(b, x, y, z, a + math.pi + rng.uniform(-0.15, 0.15), 8.4, 11.5, 7.2, mul(c1 if k % 3 else c2, rng.uniform(0.85, 1.1)))
            a = rng.uniform(0, 6)                                                 # a cooking-fire, and the smoke-blackened earth about it
            fx, fz = cx + 13 * math.sin(a), cz + 13 * math.cos(a)
            K.disc(b, fx, y + 0.5, fz, 3.2, (0.06, 0.045, 0.035), n=8)
            cone(b, fx, fz, 1.2, y + 0.6, y + 3.4, 5, GLOW, (1.0, 0.42, 0.08))
        for x, z, a in ((-112, 60, 0.2), (-112, -30, 1.4), (-196, -106, 0.4), (108, 58, 1.5), (106, -80, 0.1), (196, -98, 1.2), (110, -8, 0.3), (-30, 74, 1.3)):     # horse-lines
            f = Frame(x, gy(x, z), z, a)
            beam(b, f(0, 2.6, -17), f(0, 2.6, 17), 0.18, PAINT, WOOD)
            for w in (-17, 0, 17):
                beam(b, f(0, -1, w), f(0, 3.4, w), 0.35, PAINT, WOOD)
            for q in range(7):
                s = 1 if q % 2 else -1
                p = f(s * 3.4, 0, -15 + 5 * q)
                horse(b, p[0], p[1], p[2], a + (-1 if s > 0 else 1) * math.pi / 2 + rng.uniform(-0.2, 0.2), 1.9, rng.choice(COATS))
        kx, kz = 40, 22                                                           # the king's pavilion, white and green, gold upon it
        pavilion(b, kx, gy(kx, kz), kz, 11.5, 25, (0.78, 0.76, 0.68), ROHAN, top=ROHAN, n=14, yaw=-0.6)
        for a in (0.6, -1.8):
            K.banner(b, kx + 17 * math.sin(a), gy(kx, kz), kz + 17 * math.cos(a), 24, ROHAN, L=12, W=6)

    # ---- the Dwimorberg: the black wall, its Door, the Dimholt before it
    DZ = -292.0

    def face(x, y):
        k = smooth(17, 34, abs(x)) if y < 60 else 1.0
        rib = 26 * abs(fbm(x, y * 0.1, 44, 2, 11.0)) + 8 * fbm(x, y * 0.3, 15, 2, 3.0)
        return DZ + k * (12 - rib - 5.0 * math.floor(y / 30 + 0.8 * fbm(x, 0, 60, 2, 8.0))) - 0.1 * y - 0.0003 * x * x

    def top(x):
        return (104 + 62 * fbm(x, 0, 80, 3, 5.0) + 34 * (1 - smooth(20, 120, abs(x + 20)))) * (1 - 0.92 * smooth(170, 312, abs(x))) + 2
    crags(b, 312, 9, face, top, (0.1, 0.1, 0.115), nx=96, turf_ends=True, smoothed=lambda x, y: abs(x) < 20 and y < 64, snowless=(0.2, 0.225, 0.045), turf_at=0.02)
    g0 = gy(0, DZ)
    f = Frame(0, g0, DZ + 0.6, 0)
    arch = [(-10, -1)] + [(10 * -math.cos(math.pi * k / 10), 14 + 10 * math.sin(math.pi * k / 10)) for k in range(11)] + [(10, -1)]
    b.face([f(u, v, 0.3) for u, v in arch], PAINT, (0.004, 0.004, 0.005), d=(0, 0, 1))
    for k in range(13):                                                        # the wide arch, and the signs carved above it
        a = math.pi * (k + 0.5) / 13
        o = lambda r, e: f(-r * math.cos(e), 14 + r * math.sin(e), 1.8)        # noqa: E731
        q = [o(10, a - 0.11), o(10, a + 0.11), o(14, a + 0.11), o(14, a - 0.11)]
        b.face(q, ROCK, mul((0.27, 0.26, 0.26), 1.15 if k % 2 else 0.9), d=(0, 0, 1))
        if k % 2:
            beam(b, o(16, a - 0.03), o(19, a + 0.03), 0.4, PAINT, (0.36, 0.34, 0.32))
    for s in (-1, 1):
        obox(b, f, s * 12 - 2.1, s * 12 + 2.1, -3, 14, -1, 2.2, ROCK, (0.24, 0.235, 0.235))
    standing(b, 0, gy(0, -262), -262, 27, 3.4, (0.14, 0.138, 0.14), lean=0.05, yaw=1.0)
    for _ in range(420):
        x, z = rng.uniform(-262, 262), rng.uniform(-284, -204)
        if abs(x) < 19 or z > -214 - 20 * fbm(x, 0, 40, 2, 2.0) - 0.0002 * x * x or z < face(x, 10) + 6:
            continue
        pine(b, x, gy(x, z) - 0.5, z, rng.uniform(20, 33), rng.uniform(6, 8.5), mul(rng.choice([(0.03, 0.075, 0.045), (0.035, 0.09, 0.05), (0.025, 0.06, 0.045)]), rng.uniform(0.8, 1.2)))
    b.ao = {"reach": 10}
    return b, (600, 680), 190


def dunharrow_muster():
    """Dunharrow at the Muster of Rohan (March TA 3019): the tents of the companies upon the Firienfeld."""
    return dunharrow(scene=True)


def erech():
    """RotK V-2 'The Passing of the Grey Company': the Hill of Erech, and upon its top the black Stone, 'round as a great globe, the height of a man, though its half was buried in
    the ground', unearthly to look upon; none of the folk of the valley dared approach it. Here a bare round hill of worn turf and grey ribs of rock, a trodden ring about the
    Stone, thorn-trees bent by the wind; at its foot the vale's hamlets, their fields within stone walls, their doors shut. The Stone is drawn some five times life."""
    b = B(9812)
    rng = b.rng
    HC, R0 = (0.0, 0.0), 150.0

    def hill(x, z):
        r = math.hypot(x, z * 1.1) * (1 + 0.1 * math.sin(math.atan2(z, x) * 3 + 0.8) + 0.05 * math.sin(math.atan2(z, x) * 7))
        t = max(0.0, 1 - r / R0)
        y = 74 * smooth(0, 1, min(1.0, t * 1.12)) ** 0.8
        y += 1.5 * math.sin(y / 3.6) * smooth(0.02, 0.2, t) * (1 - smooth(0.72, 0.86, t))                     # worn terraces of sheep-trod turf
        return y + 3.4 * fbm(x, z, 26, 3, 2.0) * smooth(0.0, 0.2, t) * (1 - smooth(0.78, 0.9, t)) - 6 * (1 - smooth(0, 0.07, t))
    na, nr = 72, 24
    rad = [R0 * 1.12 * (1 - j / nr) for j in range(nr)] + [0.0]
    V = [[Vector((r * math.cos(math.tau * i / na + 0.02 * math.sin(j * 5 + i)), 0, r * math.sin(math.tau * i / na + 0.02 * math.sin(j * 5 + i)))) for i in range(na)] for j, r in enumerate(rad)]
    for row in V:
        for v in row:
            v.y = hill(v.x, v.z)
    for j in range(nr):
        for i in range(na):
            e = (i + 1) % na
            for tri in ((V[j][i], V[j][e], V[j + 1][e]), (V[j][i], V[j + 1][e], V[j + 1][i])):
                n = (tri[1] - tri[0]).cross(tri[2] - tri[0])
                if n.length < 1e-5:
                    continue
                n.normalize()
                n = n if n.y > 0 else -n
                m = (tri[0] + tri[1] + tri[2]) / 3
                r = math.hypot(m.x, m.z)
                v = 0.88 + 0.12 * n.x + 0.24 * fbm(m.x, m.z, 28, 3, 4.0)
                if r < 27:
                    c = mul((0.2, 0.17, 0.09), v)                             # the bare ring no beast will graze
                elif n.y < 0.6 or (r > 40 and fbm(m.x, m.z, 21, 2, 9.0) > 0.3):
                    b.face(tri, ROCK, mul((0.4, 0.39, 0.37), 0.75 + 0.4 * v * n.y), d=tuple(n))
                    continue
                else:
                    k = smooth(20, 66, m.y)                                   # paling to dry grass toward the crown
                    c = mul((0.285 + 0.03 * k, 0.32 - 0.03 * k, 0.05 + 0.012 * k), v)
                b.face(tri, PAINT, c, d=tuple(n))
    top = hill(0, 0)
    ico(b, (0, top + 1.5, 0), 15.5, PAINT, (0.006, 0.006, 0.008), sub=3, jitter=0.0)
    for k in range(9):                                                        # low grey stones set in a ring about it, long sunk
        a = math.tau * k / 9 + 0.2
        x, z = 29 * math.cos(a), 29 * math.sin(a)
        standing(b, x, hill(x, z), z, rng.uniform(4, 8), 2.4, (0.36, 0.35, 0.33), lean=rng.uniform(-0.25, 0.25), yaw=a)
    path = [((R0 * 1.02 - (R0 * 1.02 - 27) * t) * math.sin(0.15 + 3.9 * t), (R0 * 1.02 - (R0 * 1.02 - 27) * t) * math.cos(0.15 + 3.9 * t)) for t in (k / 40 for k in range(41))]
    ribbon(b, [(16, 232), (30, 190)] + path, 5.5, lambda x, z: max(hill(x, z), 0) if math.hypot(x, z) < R0 * 1.05 else 0, PAINT, EARTH, lift=0.7, step=5)
    for _ in range(46):                                                       # ribs of rock and fallen stones on the flanks
        a, r = rng.uniform(0, math.tau), rng.uniform(46, 135)
        x, z = r * math.cos(a), r * math.sin(a)
        if min(math.hypot(x - p[0], z - p[1]) for p in path) < 8:
            continue
        ico(b, (x, hill(x, z) + 0.4, z), rng.uniform(2.2, 6.5), ROCK, mul((0.38, 0.37, 0.35), rng.uniform(0.75, 1.15)), squash=(1.3, 0.7, 1), jitter=0.24)
    for _ in range(22):                                                       # thorns bent by the wind
        a, r = rng.uniform(0, math.tau), rng.uniform(70, 140)
        x, z = r * math.cos(a), r * math.sin(a)
        if min(math.hypot(x - p[0], z - p[1]) for p in path) < 9:
            continue
        y, h = hill(x, z), rng.uniform(8, 13)
        beam(b, (x, y - 1, z), (x + h * 0.25, y + h * 0.6, z), 0.55, PAINT, (0.12, 0.09, 0.07))
        ico(b, (x + h * 0.45, y + h * 0.74, z), h * 0.42, PAINT, rng.choice([(0.07, 0.12, 0.035), (0.09, 0.13, 0.04)]), squash=(1.35, 0.6, 0.9), jitter=0.22)
    # ---- the hamlets of the vale and their walled fields
    S = K.Style(wall_mat=PAINT, roof_mat=ROCK, walls=[(0.55, 0.5, 0.4), (0.5, 0.44, 0.34)], roofs=[(0.24, 0.24, 0.25), (0.28, 0.26, 0.25)], trim=(0.4, 0.36, 0.3))
    for hx, hz, ya in ((-196, 120, 0.5), (186, 104, -0.6), (202, -110, -2.2), (-178, -140, 2.4)):
        g = Frame(hx, 0.6, hz, ya)
        for u, w, y, W in ((0, 0, 0.1, 15), (24, 7, -0.4, 13), (-22, 10, 0.5, 13), (6, 30, 1.5, 12)):
            p = g(u, 0, w)
            K.house(b, Frame(p[0], 0.6, p[2], ya + y), W, 10, 6.5, S)
        for q, (u0, u1, w0, w1) in enumerate(((-50, -14, -44, -12), (-12, 24, -46, -14), (26, 56, -42, -10))):
            cr = [(0.36, 0.29, 0.05), (0.13, 0.19, 0.035), (0.22, 0.15, 0.075)][(q + int(hx)) % 3]
            for r in range(7):
                a0, a1 = u0 + (u1 - u0) * r / 7, u0 + (u1 - u0) * (r + 1) / 7
                b.face([g(a0, 0.6, w0), g(a1, 0.6, w0), g(a1, 0.6, w1), g(a0, 0.6, w1)], PAINT, mul(cr, 1.0 if r % 2 else 0.84), d=(0, 1, 0))
            for p0, p1 in (((u0, w0), (u1, w0)), ((u1, w0), (u1, w1)), ((u1, w1), (u0, w1)), ((u0, w1), (u0, w0))):
                beam(b, g(p0[0], 0.9, p0[1]), g(p1[0], 0.9, p1[1]), 0.9, ROCK, (0.4, 0.39, 0.36))
        for _ in range(7):
            p = g(rng.uniform(-55, 55), 0, rng.uniform(14, 52))
            K.green(b, p[0], 0.5, p[2], rng.uniform(13, 19))
    b.ao = {"reach": 9}
    return b, (520, 520), 90


def fords_of_isen(scene=False):
    """TT III-8 'The Road to Isengard' and UT 'The Battles of the Fords of Isen': the river spreads in stony shoals about an eyot, the road going down to the water between
    grassy terraces; on the eyot a mound piled over the Riders who fell there, ringed with stones and set about with many spears. The map's river runs along Z through x = 0;
    the eyot lies in a second arm of it, on the eastern side. Drawn some three times life."""
    b = B(9813)
    rng = b.rng
    WATER = (0.12, 0.34, 0.44)                                                # (the atlas draws a flat blue as the map's own water)
    EX, W1, L1 = 56.0, 40.0, 78.0
    SH = [(0.4, 0.36, 0.28), (0.34, 0.31, 0.25), (0.45, 0.41, 0.33)]
    arm = [(-26, -126), (4, -114), (40, -92), (84, -62), (106, -20), (104, 24), (80, 66), (38, 96), (2, 116), (-34, 132)]
    arm = F.chaikin(arm, 2)
    flat = lambda x, z: 0.0                                                   # noqa: E731
    ribbon(b, [p for p in arm if p[0] > 16], 34, flat, PAINT, (0.36, 0.32, 0.25), lift=0.1)             # the shingle of its bed, wider than the water
    ribbon(b, arm, 21, flat, PAINT, WATER, lift=0.5)
    n = 30
    eyot = [(EX + W1 * (1 + 0.09 * math.sin(3 * a + 1)) * math.cos(a), L1 * (1 + 0.07 * math.sin(4 * a)) * math.sin(a)) for a in (math.tau * k / n for k in range(n))]
    rings = [(1.0, 0.2, None), (0.86, 1.8, (0.38, 0.34, 0.27)), (0.74, 4.4, (0.25, 0.28, 0.05)), (0.0, 5.2, (0.29, 0.325, 0.05))]
    for (e0, y0, _), (e1, y1, c) in zip(rings[:-1], rings[1:]):
        for k in range(n):
            p, q = eyot[k], eyot[(k + 1) % n]
            o = lambda s, e, y: (EX + (s[0] - EX) * e, y + LIFT, s[1] * e)     # noqa: E731
            b.face([o(p, e0, y0), o(q, e0, y0), o(q, e1, y1), o(p, e1, y1)] if e1 else [o(p, e0, y0), o(q, e0, y0), o(p, 0, y1)], PAINT, mul(c, rng.uniform(0.88, 1.12)), d=(0, 1, 0))
    if scene:
        # the mound of the fallen
        R, H, m = 21.0, 11.0, 20
        prof = [(1.0, 0.0), (0.82, 0.36), (0.6, 0.66), (0.34, 0.9), (0.0, 1.0)]
        y0 = 4.4 + LIFT
        pt = lambda k, r, h: (EX + R * r * math.cos(math.tau * k / m), y0 + H * h, R * r * math.sin(math.tau * k / m))      # noqa: E731
        for (r0, h0), (r1, h1) in zip(prof[:-1], prof[1:]):
            for k in range(m):
                q = [pt(k, r0, h0), pt(k + 1, r0, h0), pt(k + 1, r1, h1)] + ([pt(k, r1, h1)] if r1 else [])
                b.face(q, PAINT, mul((0.26, 0.295, 0.045), rng.uniform(0.85, 1.12)), away=(EX, y0 - 10, 0))
        for k in range(17):
            a = math.tau * k / 17
            ico(b, (EX + 24.5 * math.cos(a), y0 + 0.9, 24.5 * math.sin(a)), rng.uniform(2.0, 3.1), ROCK, mul((0.44, 0.43, 0.4), rng.uniform(0.8, 1.2)), squash=(1, 0.85, 1), jitter=0.2)
        for k in range(38):                                                       # the spears, leaning a little outward, some with a green pennon
            a = math.tau * k * 0.381966
            r = R * (0.3 + 0.62 * math.sqrt((k + 0.5) / 38))
            hh = y0 + H * (1 - (r / R) ** 1.7)
            x, z = EX + r * math.cos(a), r * math.sin(a)
            L, l1, l2 = rng.uniform(12, 16), 0.09 * math.cos(a) + rng.uniform(-0.05, 0.05), 0.09 * math.sin(a) + rng.uniform(-0.05, 0.05)
            tip = (x + L * l1, hh + L, z + L * l2)
            beam(b, (x, hh - 1, z), tip, 0.3, PAINT, (0.2, 0.12, 0.06))
            cone(b, tip[0], tip[2], 0.75, tip[1] - 0.3, tip[1] + 3.0, 4, PAINT, (0.6, 0.62, 0.64))
            if k % 4 == 0:
                for d in ((0, 0, 1), (0, 0, -1)):
                    b.face([(tip[0], tip[1] - 0.8, tip[2]), (tip[0], tip[1] - 3.8, tip[2]), (tip[0] + 6.5, tip[1] - 2.6, tip[2] + 0.6)], PAINT, ROHAN, d=d)
            elif k % 4 == 2:                                                      # a round shield at its foot, green with a gold boss
                f = Frame(x + 1.6 * math.cos(a), hh + 0.8, z + 1.6 * math.sin(a), math.pi / 2 - a)
                b.face([f(1.9 * math.cos(math.tau * q / 8), 1.6 + 1.9 * math.sin(math.tau * q / 8), 0.6 - 0.5 * math.sin(math.tau * q / 8)) for q in range(8)], PAINT, ROHAN, d=(math.cos(a), 0.4, math.sin(a)))
                ico(b, f(0, 1.6, 0.8), 0.6, PAINT, (0.6, 0.4, 0.05), jitter=0)
    # the crossing: worn stones over both arms, foam on the shoals, waymarks where the road goes down
    for k in range(27):
        x = -30 + 5.8 * k + rng.uniform(-1.3, 1.3)
        z = 40 + 5 * math.sin(k * 0.6) + rng.uniform(-1.5, 1.5)
        if abs(x - EX) < W1 * 0.78:
            continue
        ico(b, (x, 1.1 + LIFT, z), rng.uniform(2.6, 3.8), ROCK, mul((0.42, 0.41, 0.39), rng.uniform(0.8, 1.2)), squash=(1.2, 0.5, 1), jitter=0.2)
    for _ in range(60):                                                       # shingle and boulders in the shoals
        t = rng.randrange(len(arm))
        x, z = arm[t][0] + rng.uniform(-15, 15), arm[t][1] + rng.uniform(-8, 8)
        ico(b, (x, 0.6 + LIFT, z), rng.uniform(0.9, 2.6), ROCK, mul(rng.choice(SH), rng.uniform(0.8, 1.2)), squash=(1.2, 0.6, 1), jitter=0.2)
    for s, x in ((-1, -40), (1, 134)):
        for u in (-9, 9):
            standing(b, x, 0.4, 40 + u, 11, 2.0, (0.42, 0.41, 0.38), lean=rng.uniform(-0.1, 0.1), yaw=rng.uniform(0, 6))
    for x, z in ((-34, -60), (-40, -92), (-30, 88), (136, -38), (132, -66), (122, 82), (26, 122), (140, 10), (-46, 116), (60, -118), (86, 104)):
        h = rng.uniform(17, 25)                                               # willows and alders by the water
        cyl(b, x, z, 1.1, -1, h * 0.5, 5, PAINT, (0.17, 0.12, 0.08), top=False)
        c = rng.choice([(0.16, 0.24, 0.06), (0.12, 0.2, 0.05), (0.2, 0.26, 0.07)])
        for q in range(4):
            a = math.tau * q / 4 + x
            ico(b, (x + h * 0.2 * math.cos(a), h * rng.uniform(0.52, 0.7), z + h * 0.2 * math.sin(a)), h * 0.24, PAINT, mul(c, rng.uniform(0.85, 1.15)), squash=(1, 0.85, 1), jitter=0.2)
        ico(b, (x, h * 0.86, z), h * 0.22, PAINT, mul(c, 1.1), jitter=0.2)
    b.ao = {"reach": 6}
    return b, (360, 360), 40


def fords_of_isen_mound():
    """The Fords after the battles there (TA 3019): the mound of the fallen upon the eyot, ringed with spears."""
    return fords_of_isen(scene=True)


def arms():
    """The devices of the three banners, as outlines on a cloth 26 wide and 17 high: the White Tree with its seven stars, the White Horse, the Swan-ship."""
    star = lambda u, v, r: [(u, v + r), (u + r * 0.8, v), (u, v - r), (u - r * 0.8, v)]     # noqa: E731
    wtree = [[(12.3, 2), (13.7, 2), (13.6, 9.6), (12.4, 9.6)], [(12.4, 6.6), (12.9, 7.6), (8.0, 12.0), (7.4, 11.2)], [(13.6, 6.6), (13.1, 7.6), (18.0, 12.0), (18.6, 11.2)],
             [(12.5, 8.8), (13.0, 9.6), (10.2, 13.6), (9.6, 13.0)], [(13.5, 8.8), (13.0, 9.6), (15.8, 13.6), (16.4, 13.0)], [(12.6, 9.4), (13.4, 9.4), (13.3, 14.0), (12.7, 14.0)]]
    wtree += [star(13 + 6.6 * math.cos(a), 9.4 + 6.4 * math.sin(a), 0.85) for a in (math.radians(28 + 124 * k / 6) for k in range(7))]
    whorse = [[(8, 6), (16, 6.3), (17.5, 8), (16, 9.6), (9, 9.6), (7.5, 8)], [(7.4, 8.4), (8.8, 9.4), (6.8, 12.2), (5.6, 11.6)], [(5.6, 11.6), (6.8, 12.2), (5.4, 13.0), (3.8, 12.0), (4.0, 11.4)],
              [(8.2, 6.4), (9.0, 6.4), (6.9, 2.6), (6.2, 2.9)], [(9.6, 6.2), (10.4, 6.2), (10.8, 2.2), (10.0, 2.2)], [(14.4, 6.3), (15.2, 6.3), (14.0, 2.4), (13.3, 2.5)],
              [(15.6, 6.5), (16.4, 6.6), (18.2, 3.5), (17.5, 3.2)], [(17.2, 8.8), (17.6, 7.8), (20.2, 6.6), (20.4, 7.4)]]
    swan = [[(6, 5), (19, 5), (21, 7.5), (5, 7.5)], [(5.6, 7.4), (6.8, 7.5), (6.0, 11.6), (4.8, 11.2)], [(4.8, 11.2), (6.0, 11.6), (7.4, 12.6), (6.6, 13.2), (5.2, 13.0)],
            [(11.5, 8.0), (17.0, 8.0), (16.4, 13.6), (12.0, 13.6)], [(14.0, 7.5), (14.6, 7.5), (14.6, 15.2), (14.0, 15.2)]]
    return wtree, whorse, swan


def standard(b, x, y, z, h, cloth, marks, s=1.0):
    """A great standard spread between a mast and its yard, its device on both faces."""
    beam(b, (x, y - 2, z), (x, y + h + 3, z), 0.75, PAINT, WOOD)
    beam(b, (x - 14 * s, y + h, z), (x + 14 * s, y + h, z), 0.5, PAINT, (0.45, 0.3, 0.05))
    ico(b, (x, y + h + 3.6, z), 1.4, PAINT, (0.62, 0.42, 0.05), jitter=0)
    v0, u0 = y + h - 17 * s, x - 13 * s
    for d in (1, -1):
        zz = z + 0.9 * d
        q = lambda u, v, e=0.0: (u0 + (u if d > 0 else 26 - u) * s, v0 + v * s, zz + e * d)           # noqa: E731
        b.face([q(0, 17), q(26, 17), q(26, 0), q(19.5, -2.4), q(13, 0), q(6.5, -2.4), q(0, 0)], PAINT, cloth, d=(0, 0, d))
        for p in marks:
            b.face([q(u, v, 0.15) for u, v in p], PAINT, (0.86, 0.86, 0.82), d=(0, 0, d))


def company(b, x, y, z, yaw, nx, nz, coat, helm, spear=True, shield=None, gap=4.6):
    """A company drawn up in ranks: coats, helms, spears, seen from above."""
    f = Frame(x, y, z, yaw)
    for i in range(nx):
        for j in range(nz):
            u, w = (i - (nx - 1) / 2) * gap, -j * gap * 1.1
            obox(b, f, u - 0.95, u + 0.95, -0.4, 4.3, w - 0.65, w + 0.65, PAINT, mul(coat, 1.0 if (i + j) % 2 else 0.84))
            obox(b, f, u - 0.55, u + 0.55, 4.3, 5.7, w - 0.55, w + 0.55, PAINT, helm)
            if spear:
                beam(b, f(u + 1.4, 0, w), f(u + 1.4, 9.4, w), 0.14, PAINT, (0.55, 0.55, 0.52))
            if shield and j == 0:
                b.face([f(u - 1.2, 1.0, w + 0.85), f(u + 0.7, 1.0, w + 0.85), f(u + 0.7, 3.6, w + 0.85), f(u - 1.2, 3.6, w + 0.85)], PAINT, shield, d=tuple(Vector(f(0, 0, 1)) - Vector(f(0, 0, 0))))


def field_of_cormallen(scene=False):
    """RotK VI-4 'The Field of Cormallen': beyond an aisle of lofty trees a wide green land, bordered by stately dark-leaved trees laden with scarlet blossom; the host of the West
    drawn up in ranks and companies glittering in the sun, and at the end three high-seats built of green turves, behind them the banners: on the right, white on green, a great horse
    running free; on the left, silver upon blue, a ship swan-prowed; and behind the highest, in the midst, the white tree flowering upon a sable field beneath seven stars. The
    pavilions of the captains stand along the woods; some of the trees are golden, for the culumalda that gave the field its name."""
    b = B(9814)
    rng = b.rng
    y = 0.6
    if scene:
        # the seats of green turves
        for r, h in ((25, 2.4), (18, 4.6)):
            n = 20
            P = [(1.5 * r * math.sin(math.tau * k / n), -72 + r * math.cos(math.tau * k / n)) for k in range(n)]
            for k in range(n):
                p, q = P[k], P[(k + 1) % n]
                b.face([(p[0] * 1.06, -1, -72 + (p[1] + 72) * 1.06), (q[0] * 1.06, -1, -72 + (q[1] + 72) * 1.06), (q[0], h, q[1]), (p[0], h, p[1])], PAINT, mul((0.2, 0.225, 0.04), 1 if k % 2 else 0.88), away=(0, 0, -72))
            b.face([(p[0], h, p[1]) for p in P], PAINT, (0.29, 0.325, 0.05), d=(0, 1, 0))
        for x, h in ((-15, 5.5), (0, 8.5), (15, 5.5)):
            f = Frame(x, 4.6, -76, 0)
            obox(b, f, -4, 4, -1, h - 2.5, -3, 4.5, PAINT, (0.27, 0.305, 0.05))
            obox(b, f, -4, 4, -1, h + 5.5, -5.5, -3, PAINT, (0.22, 0.25, 0.045))
            for s in (-1, 1):
                obox(b, f, s * 4 - 1, s * 4 + 1, -1, h, -3, 4.5, PAINT, (0.23, 0.26, 0.045))
        wtree, whorse, swan = arms()
        standard(b, 0, y, -96, 62, (0.012, 0.011, 0.012), wtree, 1.5)
        standard(b, 44, y, -90, 47, ROHAN, whorse, 1.15)
        standard(b, -44, y, -90, 47, (0.03, 0.09, 0.34), swan, 1.15)
        # the host in two wings, a green way between
        ST, GO = (0.42, 0.44, 0.47), (0.55, 0.38, 0.07)
        for s in (-1, 1):
            for k, (coat, helm, sh) in enumerate((((0.03, 0.03, 0.035), ST, (0.03, 0.03, 0.035)), (ROHAN, GO, ROHAN) if s > 0 else ((0.05, 0.12, 0.34), ST, (0.55, 0.57, 0.62)),
                                                  ((0.09, 0.13, 0.05), (0.2, 0.17, 0.1), None))):
                for q in range(2):
                    company(b, s * (27 + 33 * q), y, -26 + 31 * k, -s * 0.16, 6, 4, coat, helm, shield=sh)
        for q in range(8):                                                         # Riders of the Mark on their horses, behind the host
            for s in (-1, 1):
                x, z = s * (22 + 9 * q), 74 + 2.5 * math.sin(q)
                horse(b, x, y, z, math.pi, 2.6, COATS[(q * 3 + s) % 6])
                obox(b, Frame(x, y + 4.0, z, 0), -0.9, 0.9, 0, 3.4, -0.7, 0.7, PAINT, ROHAN)
                obox(b, Frame(x, y + 7.4, z, 0), -0.55, 0.55, 0, 1.3, -0.55, 0.55, PAINT, GO)
                beam(b, (x + 1.4, y + 3, z), (x + 1.4, y + 14, z), 0.16, PAINT, (0.55, 0.55, 0.52))
        # the captains' pavilions along the woods
        CL = [((0.78, 0.76, 0.68), (0.03, 0.03, 0.035)), ((0.78, 0.76, 0.68), ROHAN), ((0.78, 0.76, 0.68), (0.04, 0.1, 0.34)), ((0.62, 0.55, 0.4), (0.4, 0.05, 0.03)), ((0.78, 0.76, 0.68), (0.6, 0.52, 0.36))]
        for s in (-1, 1):
            for k in range(8):
                a = 0.42 + 2.1 * k / 7
                r = 118 + 6 * math.sin(k * 2.4)
                x, z = s * r * math.sin(a), r * math.cos(a)
                c1, c2 = CL[(k + (0 if s > 0 else 2)) % 5]
                pavilion(b, x, y, z, rng.uniform(6.6, 9), rng.uniform(16, 21), c1, c2, top=c2 if k % 2 else None, yaw=math.atan2(-x, -z))
                if k % 2 == 0:
                    x2, z2 = x * 0.86 + 4, z * 0.86 + 9
                    tent(b, x2, y, z2, math.atan2(-x2, -z2), 8, 11, 7, mul((0.7, 0.67, 0.57), rng.uniform(0.85, 1.05)))
        for s in (-1, 1):                                                          # long tables laid for the feast
            for k in range(3):
                f = Frame(s * (82 + 6 * k), y, -52 + 26 * k, -s * 0.35)
                obox(b, f, -2, 2, 2.2, 2.7, -10, 10, PAINT, (0.7, 0.66, 0.55))
                for u in (-4, 4):
                    obox(b, f, u - 0.7, u + 0.7, 0, 1.4, -10, 10, PAINT, WOOD)

    def lofty(x, z, h, blossom):
        """A tree of the borders: a tall grey bole, a dark crown in tiers, laden with scarlet or gold."""
        cyl(b, x, z, h * 0.034, -1, h * 0.5, 6, PAINT, (0.2, 0.17, 0.14), top=False)
        dark = mul(rng.choice([(0.035, 0.1, 0.04), (0.045, 0.12, 0.045)]), rng.uniform(0.85, 1.2))
        gold = blossom == "gold"
        base = (0.5, 0.36, 0.035) if gold else dark
        for t, r, n in ((0.46, 0.25, 4), (0.66, 0.22, 4), (0.86, 0.13, 2)):
            for q in range(n):
                a = math.tau * q / n + t * 7 + x
                c = (x + h * r * 0.6 * math.cos(a), h * t, z + h * r * 0.6 * math.sin(a))
                ico(b, c, h * r * 0.68, PAINT, mul(base, rng.uniform(0.85, 1.2)), squash=(1, 0.74, 1), jitter=0.2)
                for _ in range(0 if gold else 3):
                    e, g = rng.uniform(0, math.tau), rng.uniform(-0.1, 1.2)
                    w = h * r * 0.66
                    ico(b, (c[0] + w * math.cos(e) * math.cos(g), c[1] + w * 0.72 * math.sin(g), c[2] + w * math.sin(e) * math.cos(g)), h * 0.034, PAINT, (0.6, 0.035, 0.02), squash=(1.3, 0.8, 1.3), jitter=0.2)
    for s in (-1, 1):                                                          # the aisle of lofty trees the way comes in by
        for k in range(4):
            lofty(s * 17, 104 + 17 * k, 40, "gold" if k == 1 else "red")
    for k in range(38):
        a = 0.34 + (math.tau - 0.68) * k / 37
        r = 143 + 13 * math.sin(k * 1.9) + rng.uniform(-5, 5)
        a += rng.uniform(-0.04, 0.04)
        lofty(r * math.sin(a), r * math.cos(a), rng.uniform(30, 42), "gold" if k % 6 == 3 else "red")
    if not scene:                                                              # on other days: the green land alone, a few of its trees, flowers in the grass
        for _ in range(13):
            a, r = rng.uniform(0, math.tau), 118 * math.sqrt(rng.random())
            if abs(r * math.sin(a)) > 20:
                lofty(r * math.sin(a), r * math.cos(a), rng.uniform(26, 38), "gold" if rng.random() < 0.25 else "red")
        for _ in range(150):
            a, r = rng.uniform(0, math.tau), 125 * math.sqrt(rng.random())
            ico(b, (r * math.sin(a), 0.7, r * math.cos(a)), rng.uniform(0.9, 1.7), PAINT, rng.choice([(0.6, 0.45, 0.05), (0.62, 0.6, 0.52), (0.5, 0.06, 0.05)]), squash=(1, 0.5, 1), jitter=0.2)
    b.ao = {"reach": 7}
    return b, (340, 340), 66


def field_of_cormallen_host():
    """The Field on the day of praise (8 April TA 3019): the high-seats, the banners, the host in its companies."""
    return field_of_cormallen(scene=True)
