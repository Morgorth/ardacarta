"""The Dwarves' mountains of the Third Age: Erebor's Front Gate under the Dragon and as Dáin's folk restored it, the whole Lonely Mountain (the film's), Dáin's halls in the Iron
Hills. Listed in make_map_free.py (which imports this module lazily); same conventions. Original designs from the text only; nothing is copied from films, games or paintings."""
import math

from mathutils import Vector

import beleriand_towns as BT
import city_kit as K
import dwarf_halls
import ruins_kit as RK
from landkit import Land, blocks, cliff, rockface, scree
from make_map_free import B, GRASSP, PAINT, ROCK, STONE, Frame, beam, fbm, ico, mul, obox, prism, smooth, tree

SC = BT.KHAZ.trim
WATER, FOAM = (0.16, 0.42, 0.6), (0.86, 0.94, 1.0)
PINE = [(0.05, 0.115, 0.06), (0.06, 0.13, 0.07), (0.045, 0.1, 0.06)]
MANY = [(0.62, 0.55, 0.45), (0.45, 0.2, 0.13), (0.62, 0.43, 0.18), (0.24, 0.3, 0.36), (0.5, 0.46, 0.4)]      # 'the stone-paved roads of many colours'


def pine(b, x, y, z, h):
    tree(b, x, y - 1, z, h, h * 0.29, mul(b.rng.choice(PINE), b.rng.uniform(0.85, 1.2)), kind="tall")


def _front_gate(king):
    b = B(9911)
    b.uv_k = 2.4
    rng = b.rng
    ZP, S, T0, W2 = -60.0, 0.96, 6.0, 250.0
    ZT, CX0, CX1, WL = ZP + 92, 2.0, 16.0, 3.4
    LV = [(T0 + 26, -4.0), (T0 + 53, -31.0), (T0 + 79, -57.0)]                 # the terraces on the Mountain's sides: (height, front edge)
    XE = [238.0, 216.0, 190.0]
    edge = lambda k, x: LV[k][1] + 0.0012 * max(0.0, abs(x) - 112) ** 2        # noqa: E731

    def pf(x):                                                                # the carved front's own outline
        a = abs(x)
        return T0 + 4 + 116 * S * (1.0 if a < 50 else 0.84 if a < 77 else 0.62) if a < 105 else -99

    def foot(x, y):
        a = abs(x)
        z = ZP + 14 + 36 * (a / W2) ** 2
        if king and a > 108:
            j = sum(1 for k in range(3) if y > LV[k][0] - 1 and a < XE[k])
            z = (edge(0, a) - 8 if j == 0 else edge(j - 1, a) - 29) + 0.1 * y
        return z

    def top(x):
        a = abs(x)
        return max(3.0, (214 + 40 * fbm(x, 3, 60, 3, 5.0) - 30 * smooth(90, 150, a) - 60 * smooth(150, 212, a)) * (1 - 0.93 * smooth(196, 250, a)))
    col = (0.6, 0.535, 0.465) if king else (0.53, 0.46, 0.4)
    crest = lambda x, t: (1 + 0.2 * math.sin(math.pi * min(1.0, 1.25 * t) * 0.5)) * (1 - smooth(0.62, 1.0, t))      # noqa: E731
    calm = lambda x, y: (1.0, ZP - 16) if y < pf(x) else (0.45 if king and abs(x) > 108 and y < LV[2][0] + 14 else 0)      # noqa: E731
    paint = rockface(col, turf=(0.55, 0.55, 0.27) if king else (0.33, 0.27, 0.18), turf_at=0.8 if king else 0.86, turf_mat=GRASSP if king else PAINT)
    brink = cliff(b, -W2, W2, foot, top, 0.0, paint, nx=108, ny=24, back=(150.0, 8), crest=crest, size=(34, 62), out=19, lean=0.09, calm=calm, seed=2.0)
    dwarf_halls.erebor_front(b, ZP, T0, S, king)

    # ---- the terrace, the river's channel through it from the gate, a bridge, the stair down to the road
    XT = 108.0
    st = mul(SC, 1.25 if king else 0.86)
    pool = (9.0, -8.0, 17.0)
    for x0, x1 in ((-XT, CX0), (CX1, XT)):
        obox(b, Frame(0, 0, 0, 0), x0, x1, -34, T0 - 0.2, ZP - 2, ZT, STONE, mul(st, 0.82), top=False)
    nx, nz = 26, 11
    for i in range(nx):                                                       # its paving
        for j in range(nz):
            xa, xb = -XT + 2 * XT * i / nx, -XT + 2 * XT * (i + 1) / nx
            za, zb = ZP - 2 + (ZT - ZP + 2) * j / nz, ZP - 2 + (ZT - ZP + 2) * (j + 1) / nz
            xm, zm = (xa + xb) / 2, (za + zb) / 2
            if CX0 < xm < CX1:
                continue
            xa, xb = (max(xa, CX1), xb) if xm > CX1 and xa < CX1 else (xa, min(xb, CX0)) if xm < CX0 and xb > CX0 else (xa, xb)
            if king:
                ring = max(abs(xm) / XT * nx / 2, 0)
                c = MANY[1] if i in (0, nx - 1) or j == nz - 1 else MANY[2] if j == nz - 2 or i in (1, nx - 2) else MANY[3] if (i + j) % 4 == 0 else MANY[0] if (i + j) % 2 else MANY[4]
                del ring
                y = T0
            else:
                c, y = mul((0.42, 0.37, 0.31), rng.uniform(0.7, 1.05)), T0 - (rng.uniform(0.3, 1.6) if rng.random() < 0.18 else 0)
            b.face([(xa, y, za), (xb, y, za), (xb, y, zb), (xa, y, zb)], PAINT, mul(c, rng.uniform(0.93, 1.05)), d=(0, 1, 0))
    b.face([(CX0, WL, ZP - 2), (CX1, WL, ZP - 2), (CX1, WL, ZT), (CX0, WL, ZT)], PAINT, WATER, d=(0, 1, 0))
    for x, s in ((CX0, 1), (CX1, -1)):
        b.face([(x, WL - 1, ZP), (x, T0, ZP), (x, T0, ZT), (x, WL - 1, ZT)], STONE, mul(st, 0.6), d=(s, 0, 0))
        for z0, z1 in ((ZP + 12, ZP + 34), (ZP + 50, ZT)) if king else ((ZP + 14, ZP + 30), (ZP + 60, ZP + 76)):
            obox(b, Frame(x - s * 0.8, 0, 0, 0), -0.8, 0.8, T0 - 1, T0 + 1.8, z0, z1, STONE, st)
    # the water leaps down to the valley and runs on as the map's own river
    P = [(CX0, WL, ZT), (CX1, WL, ZT), (CX1 + 0.6, -3.5, ZT + 7), (CX0 - 0.6, -3.5, ZT + 7)]
    b.face(P, PAINT, FOAM, d=(0, 0.5, 1))
    b.face([(CX0 - 0.6, -3.5, ZT + 7), (CX1 + 0.6, -3.5, ZT + 7), (CX1 + 2, -6, ZT + 30), (CX0 - 2, -6, ZT + 30)], PAINT, WATER, d=(0, 1, 0))
    for x in (CX0, CX1):
        prism(b, [(x - 2.2, ZT - 2.4), (x + 2.2, ZT - 2.4), (x + 2.2, ZT + 2.4), (x - 2.2, ZT + 2.4)], -34, T0 + 5, STONE, mul(st, 1.04))
    f = Frame(9, T0, ZP + 42, 0)                                               # the bridge over it
    if king:
        for q in range(8):
            u0, u1 = -13 + 26 * q / 8, -13 + 26 * (q + 1) / 8
            h = lambda u: 0.2 + 2.6 * (1 - (u / 13) ** 2)                      # noqa: E731
            b.face([f(u0, h(u0), -6), f(u1, h(u1), -6), f(u1, h(u1), 6), f(u0, h(u0), 6)], STONE, mul(st, 1.1), d=(0, 1, 0))
            for w in (-6, 6):
                b.face([f(u0, h(u0) + 1.6, w), f(u1, h(u1) + 1.6, w), f(u1, h(u1) - 2.2, w), f(u0, h(u0) - 2.2, w)], STONE, mul(st, 0.95), d=(0, 0, w))
                b.face([f(u0, h(u0) + 1.6, w), f(u1, h(u1) + 1.6, w), f(u1, h(u1) + 1.6, w * 0.86), f(u0, h(u0) + 1.6, w * 0.86)], STONE, mul(st, 1.2), d=(0, 1, 0))
    else:                                                                     # fallen: a stump at either side, a slab in the water
        obox(b, f, -13, -5, -3, 1.0, -6, 6, STONE, st)
        obox(b, f, 6, 13, -3, 1.0, -6, 6, STONE, mul(st, 0.9))
        b.face([f(-5, 0.6, -5), f(3, -2.8, -4), f(3.5, -2.8, 4), f(-4.6, 0.6, 5)], STONE, mul(st, 1.05), d=(0.3, 1, 0))
    XS, WS = -38.0, 24.0                                                      # the parapet, and the stair
    for x0, x1 in ((-XT, XS - WS / 2), (XS + WS / 2, CX0 - 2), (CX1 + 2, XT)):
        n = max(1, int((x1 - x0) / 9))
        for q in range(n):
            if not king and rng.random() < 0.42:
                continue
            u0, u1 = x0 + (x1 - x0) * q / n, x0 + (x1 - x0) * (q + 1) / n
            obox(b, Frame(0, 0, 0, 0), u0, u1, T0 - 1, T0 + (2.6 if king else rng.uniform(1, 2.8)), ZT - 2.4, ZT, STONE, mul(st, 1.0))
            obox(b, Frame(0, 0, 0, 0), u0 - 1.1, u0 + 1.1, -34, T0 + (3.8 if king else rng.uniform(1.4, 3.8)), ZT - 3, ZT + 1.8, STONE, mul(st, 1.06))
    for k in range(6):
        y1 = T0 - 1.3 * k
        obox(b, Frame(XS, 0, 0, 0), -WS / 2 - 0.5 * k, WS / 2 + 0.5 * k, -34, y1, ZT + 2.6 * k, ZT + 2.6 * (k + 1), STONE, mul(st, 1.05 if k % 2 else 0.95))

    if king:
        lamp = (1.0, 0.82, 0.42)
        for x, z in ((-22, -34), (-62, -34), (40, -34), (74, -34), (-22, 18), (-62, 18), (40, 18), (74, 18)):       # lamps about the court, trees in their basins
            obox(b, Frame(x, T0, z, 0.785), -0.5, 0.5, 0, 7, -0.5, 0.5, PAINT, (0.12, 0.1, 0.09))
            ico(b, (x, T0 + 8.2, z), 1.6, PAINT, lamp)
        for x, z in ((-74, -8), (58, -8)):                                    # the fountains
            K.fountain_(b, x, T0, z, 11, col=mul(st, 1.2), mat=STONE)
        for s in (-1, 1):
            BT.dwarf_tower(b, s * (XT - 6), ZT - 8, T0, 9.5, 46, col=st)
            # ---- 'the terraces, and the towers upon the Mountain's sides' (FR II-1)
            for k, (yk, _z) in enumerate(LV):
                xa, xb = 106.0 + 4 * k, XE[k]
                n = 11
                yb = T0 - 40 if k == 0 else LV[k - 1][0] - 2
                pts = [(xa + (xb - xa) * i / n) for i in range(n + 1)]
                for i in range(n):
                    p, q = pts[i], pts[i + 1]
                    zp_, zq = edge(k, p), edge(k, q)
                    c = mul(st, rng.uniform(0.78, 0.9))
                    b.face([(s * p, yk, zp_), (s * q, yk, zq), (s * q, yb, zq + 2), (s * p, yb, zp_ + 2)], STONE, c, d=(0, 0, 1))
                    b.face([(s * p, yk, zp_), (s * q, yk, zq), (s * q, yk, zq - 40), (s * p, yk, zp_ - 40)], PAINT, mul(MANY[(i + k) % 2 * 4], rng.uniform(0.85, 1.0)), d=(0, 1, 0))
                    m, zm = (p + q) / 2, (zp_ + zq) / 2
                    yaw = math.atan2(-(zq - zp_), q - p) * s
                    L = math.hypot(q - p, zq - zp_)
                    obox(b, Frame(s * m, yk, zm, yaw), -L / 2, L / 2, -1.6, 2.4, -1.6, 0.8, STONE, mul(st, 1.06))
                    obox(b, Frame(s * p, 0, zp_, yaw), -1.3, 1.3, yb, yk + 3.4, -1.4, 2.8, STONE, mul(st, 1.0))
                b.face([(s * xb, yk, edge(k, xb)), (s * xb, yk, edge(k, xb) - 40), (s * xb, yb, edge(k, xb) - 40), (s * xb, yb, edge(k, xb) + 2)], STONE, mul(st, 0.8), d=(s, 0, 0))
                BT.dwarf_tower(b, s * (xb - 7), edge(k, xb) - 9, yk, 8.5 - k, 42 - 4 * k, col=st)
                # the stair up from the level below, along the wall
                y0 = T0 if k == 0 else LV[k - 1][0]
                x0, x1 = ((112, 154), (196, 156), (122, 158))[k]
                BT.stair(b, s * x0, edge(k, x0) + 4.5, y0, s * x1, edge(k, x1) + 4.5, yk, 6, STONE, mul(st, 1.02), deep=44 if k == 0 else 26, run=2.4)
                # the houses along it, their backs to the rock
                x = xa + 9
                nxt = ((196, 156), (122, 158), (0, 0))[k]
                while x < xb - 24:
                    w, d, h = rng.uniform(13, 18), rng.uniform(11, 13), rng.uniform(9, 14)
                    xm = x + w / 2
                    x += w + rng.uniform(0.5, 3)
                    if min(nxt) - 8 < xm < max(nxt) + 8 and k < 2:
                        if rng.random() < 0.5:
                            pine(b, s * xm, yk, edge(k, xm) - 7, rng.uniform(9, 13))
                        continue
                    BT.dwarf_house(b, Frame(s * xm, yk, edge(k, xm) - 17, -s * 0.0024 * (xm - 112)), w, d, h, BT.KHAZ)
        for q in range(70):                                                   # pines at the cliff's foot and along the brink
            x = rng.choice((-1, 1)) * rng.uniform(112, 246)
            if q % 3:
                pine(b, x, -2, edge(0, x) + rng.uniform(12, 44), rng.uniform(11, 19))
            else:
                p = brink(x)
                pine(b, p.x, p.y, p.z - 6, rng.uniform(12, 20))
        for x, h in ((-90, 26), (90, 26)):                                    # the King's banners on the front
            K.banner(b, x, T0 + 116 * S * 0.62 + 4, ZP + 4, h, (0.1, 0.2, 0.42), L=13, W=8)
    else:
        for x, z in ((-70, -24), (-28, 2), (54, -16), (80, 12), (-84, 16), (34, 20)):      # what the Dragon broke
            RK.rubble(b, x, T0, z, 11, 9, size=(1.4, 4.4), mat=STONE, col=mul(st, 1.05))
        for x, z, h in ((-60, -50, 17), (70, -48, 13), (92, -30, 9), (-94, -20, 20)):
            obox(b, Frame(x, T0, z, rng.uniform(0, 1)), -3, 3, -1, h, -3, 3, STONE, mul(st, 0.9))
        for x, z, yaw, L in ((-46, -14, 0.5, 26), (64, 4, -0.9, 20)):          # pillars thrown down
            for q in range(4):
                f = Frame(x + math.sin(yaw) * q * L / 3.6, T0 + 2.4, z + math.cos(yaw) * q * L / 3.6, yaw + rng.uniform(-0.08, 0.08))
                obox(b, f, -2.5, 2.5, -2.6, 2.4, -L / 9, L / 9, STONE, mul(st, rng.uniform(0.85, 1.1)))
        for q in range(26):                                                   # burnt stumps: all the land laid waste
            x, z = rng.uniform(-240, 240), rng.uniform(0, 74)
            if abs(x) < 116 and z < ZT + 18 or abs(x - 8) < 18 or abs(x + 38) < 20:
                continue
            h = rng.uniform(4, 9)
            beam(b, (x, -3, z), (x + rng.uniform(-1.5, 1.5), h, z + rng.uniform(-1, 1)), 0.8, PAINT, (0.07, 0.055, 0.045))
            beam(b, (x, h * 0.6, z), (x + rng.uniform(-4, 4), h * 0.95, z + rng.uniform(-3, 3)), 0.4, PAINT, (0.07, 0.055, 0.045))

    def at_foot():
        x = rng.choice((-1, 1)) * rng.uniform(112, 244)
        return x, (edge(0, x) if king else foot(x, 0)) + rng.uniform(4, 9) * (1 + 2 * rng.random() ** 2)
    scree(b, 70, at_foot, (2.6, 8.5), mul(col, 1.05))
    b.ao = {"reach": 14}
    return b, (2 * W2, 300), 250


def front_gate():
    """The Hobbit ch. 11, 13 and Thrór's map: at the head of the valley between the Mountain's southern arms 'a dark cavernous opening in a great cliff-wall', the River Running
    issuing from it. The Dwarves' carved front blackened by the Dragon's smoke, its court broken, the bridge down, the land about it burnt."""
    return _front_gate(False)


def front_gate_king():
    """The Front Gate under a King: before the Dragon, and as Dáin's folk made it anew (FR II-1, Glóin: 'You should see the waterways of Dale, Frodo, and the fountains, and the pools!
    You should see the stone-paved roads of many colours! ... And you should see the terraces, and the towers upon the Mountain's sides!')."""
    return _front_gate(True)


def iron_hills_hall():
    """The Hobbit ch. 17, LotR Appendix A III: Dáin's halls in the Iron Hills, where the Dwarves mined and smithed iron. The carved front cut into a bay of the hills' southern crags,
    its bands of dark iron; a walled yard with forges and their smoking chimneys; mine-adits in the hillsides over rust-red heaps of spoil, trackways and carts; worn grey hills
    behind with heath on their backs. Original design."""
    b = B(9913)
    b.uv_k = 2.4
    rng = b.rng
    ZP, S, T0, W2 = -30.0, 0.66, 8.0, 330.0
    MINES = (-196.0, 178.0, -268.0, 262.0)

    def pf(x):
        a = abs(x)
        return T0 + 3 + 116 * S * (1.0 if a < 34 else 0.84 if a < 53 else 0.62) if a < 73 else -99

    def foot(x, y):
        return ZP + 10 + 0.0011 * x * x + 16 * fbm(x, 0, 70, 2, 3.0) * smooth(80, 130, abs(x)) - 0.28 * y * smooth(90, 200, abs(x))

    def top(x):
        a = abs(x)
        return max(2.0, (126 + 80 * fbm(x, 7, 90, 3, 5.0) - 46 * smooth(80, 210, a)) * (1 - 0.95 * smooth(190, 330, a)))
    col = (0.4, 0.405, 0.415)
    heath = [(0.5, 0.51, 0.27), (0.56, 0.38, 0.33)]
    rf = rockface(col, turf=heath[0], turf_at=0.62, seed=6.0)

    def paint(m, n):
        mat, c = rf(m, n)
        if mat == GRASSP and fbm(m.x, m.z, 60, 2, 12.0) > 0.12:                # heather among the grass
            c = mul(heath[1], 0.9 + 0.3 * n.y)
        if mat == ROCK and fbm(m.x, m.y + m.z, 38, 2, 15.0) > 0.24:            # the iron in the rock
            c = (c[0] * 1.35, c[1] * 0.92, c[2] * 0.72)
        return mat, c
    crest = lambda x, t: (1 + 0.55 * math.sin(math.pi * min(1.0, 1.5 * t) * 0.5) + 0.5 * fbm(x, 200 * t, 110, 2, 8.0) * smooth(0, 0.3, t)) * (1 - smooth(0.5, 1.0, t))      # noqa: E731
    calm = lambda x, y: (1.0, ZP - 14) if y < pf(x) else 0                     # noqa: E731
    cliff(b, -W2, W2, foot, top, 0.0, paint, nx=112, ny=16, back=(230.0, 14), crest=crest, size=(38, 44), out=19, lean=0.16, calm=calm, seed=5.0)
    dwarf_halls.iron_front(b, ZP, T0, S)
    ZT0, ZT1, XT = ZP - 2, ZP + 98, 110.0
    st = (0.44, 0.43, 0.42)
    for k in range(6):
        obox(b, Frame(0, 0, 0, 0), -17 - k, 17 + k, 0, T0 - 0.2 - k * 1.15, ZP + 6 + k * 3, ZP + 9 + k * 3, STONE, mul(st, 1.05 if k % 2 else 0.92))
    nx, nz = 24, 11
    obox(b, Frame(0, 0, 0, 0), -XT, XT, -30, 1.0, ZT0, ZT1, STONE, mul(st, 0.8), top=False)
    for i in range(nx):
        for j in range(nz):
            xa, za, w, d = -XT + 2 * XT * i / nx, ZT0 + (ZT1 - ZT0) * j / nz, 2 * XT / nx, (ZT1 - ZT0) / nz
            c = (0.3, 0.29, 0.28) if (i + j) % 2 else (0.36, 0.34, 0.32)
            if abs(xa + w / 2) < 12:
                c = (0.42, 0.36, 0.3)
            b.face([(xa, 1.2, za), (xa + w, 1.2, za), (xa + w, 1.2, za + d), (xa, 1.2, za + d)], PAINT, mul(c, rng.uniform(0.9, 1.08)), d=(0, 1, 0))
    for x0, z0, x1, z1 in ((-XT, ZT1, -13, ZT1), (13, ZT1, XT, ZT1), (-XT, ZT0 + 14, -XT, ZT1), (XT, ZT0 + 14, XT, ZT1)):
        K.wall_run(b, (x0, z0), (x1, z1), 0.8, 8.5, 3.4, BT.KHAZ, wc=st, merlon=6.0, mh=2.4, base=-30)
    for s in (-1, 1):                                                         # the yard's gate-towers
        BT.dwarf_tower(b, s * 17, ZT1, 0, 6.5, 26, col=st)
    dwarf_halls.iron_yard(b, ZP, 1.2)
    for s in (-1, 1):
        for k in range(12):                                                   # iron in bars and ore in heaps
            obox(b, Frame(s * (30 + (k % 6) * 5), 1.2 + 1.5 * (k // 6), ZP + 84, 0.05 * (k % 3)), -2.1, 2.1, 0, 1.4, -3, 3, PAINT, mul((0.13, 0.13, 0.145), 1 + 0.2 * (k % 2)))
        for k in range(4):
            ico(b, (s * (34 + 7 * k), 2.6, ZP + 72 + 2 * (k % 2)), 3.8, ROCK, mul((0.34, 0.16, 0.09), rng.uniform(0.8, 1.15)), squash=(1.2, 0.7, 1), jitter=0.3)
    # ---- the mines
    TIMB = (0.2, 0.13, 0.075)
    for i, x in enumerate(MINES):
        z = max(foot(x + d, 4) for d in (-8, 0, 8)) + 9
        y = 9.0
        f = Frame(x, y, z, 0.0012 * x)
        prism(b, [f(u, 0, w)[0::2] for u, w in ((-15, -30), (15, -30), (17, 9), (-17, 9))], -14, y, ROCK, mul(col, 1.15))
        obox(b, f, -7.5, 7.5, 0, 14, -26, -4, STONE, mul(st, 0.9))
        obox(b, f, -9, 9, 14, 17, -26, -2.6, STONE, mul(st, 1.1))
        b.face([f(-4.4, 0, -3.8), f(4.4, 0, -3.8), f(4.4, 9.5, -3.8), f(-4.4, 9.5, -3.8)], PAINT, (0.02, 0.018, 0.018), d=(0, 0, 1))
        for s in (-1, 1):
            obox(b, f, s * 5.2 - 0.8, s * 5.2 + 0.8, 0, 11, -4, -2.6, PAINT, TIMB)
        obox(b, f, -6.4, 6.4, 9.6, 11.4, -4, -2.4, PAINT, mul(TIMB, 1.2))
        for s in (-1.4, 1.4):                                                 # the rails, a cart at the tip
            obox(b, f, s - 0.25, s + 0.25, 0, 0.5, -4, 9, PAINT, (0.15, 0.13, 0.13))
        obox(b, f, -2.2, 2.2, 1, 4, 3, 8, PAINT, mul(TIMB, 1.4))
        ico(b, f(0, 4.4, 5.5), 2.4, ROCK, (0.36, 0.17, 0.09), squash=(0.9, 0.6, 1.1), jitter=0.25)
        for k in range(7):                                                    # the spoil, fanning down
            r = 12 - 1.0 * k
            ico(b, f(rng.uniform(-5, 5) * (1 + 0.2 * k), -y + 6 - k * 1.1, 12 + 6.5 * k), r, ROCK, mul((0.36, 0.18, 0.105), rng.uniform(0.85, 1.12)), squash=(1.2, 0.62, 1), jitter=0.22)
        xk = x * 0.55
        K.pave(b, [f(-14, 0, 24)[0::2], (x * 0.8, z + 70), (xk, ZT1 + 34), (math.copysign(6, x), ZT1 + 44)], 6, lambda a, c: 0.0, col=(0.36, 0.29, 0.22), lift=0.8)
    K.pave(b, [(0, ZT1 - 4), (0, ZT1 + 44), (-8, ZT1 + 90)], 11, lambda a, c: 0.0, col=(0.4, 0.34, 0.27), lift=0.9)
    for _ in range(110):                                                      # thin woods of pine and birch in the gullies
        x = rng.choice((-1, 1)) * rng.uniform(124, 322)
        if min(abs(x - m) for m in MINES) < 34:
            continue
        pine(b, x, -1.5, foot(x, 0) + rng.uniform(16, 52), rng.uniform(10, 17))

    def at_foot():
        x = rng.choice((-1, 1)) * rng.uniform(114, 320)
        return x, foot(x, 0) + rng.uniform(5, 20)
    scree(b, 60, at_foot, (2.6, 7.5), mul(col, 1.1))
    b.ao = {"reach": 14}
    return b, (2 * W2, 440), 200


def lonely_mountain():
    """The Lonely Mountain entire (the film of the round world shows it from afar): a great peak standing alone, six long spurs, snow on its head; between the two southern spurs the
    valley of the Front Gate, the River Running issuing from it. The model's +Z is south. Original design."""
    b = B(9914)
    rng = b.rng
    b.uv_k = 5.0
    R, H, ZP, T0 = 900.0, 980.0, 400.0, 34.0
    ARM = [math.pi / 2 - 0.5, math.pi / 2 + 0.52, math.pi / 2 + 1.55, -2.35, -1.45, -0.42]

    def shape(x, z):
        r, a = math.hypot(x, z), math.atan2(z, x)
        arm = max(math.cos(math.atan2(math.sin(a - q), math.cos(a - q)) * 0.5) ** (26 + 0.02 * r) for q in ARM)
        reach = R * (0.62 + 0.42 * arm)
        t = min(1.0, r / reach)
        y = H * ((1 - t) ** (1.42 - 0.42 * arm) - 0.09 * (1 - smooth(0.0, 0.13, t)))
        rid = abs(fbm(x + 50, z, 170, 3, 4.0))
        y += (190 * (0.16 - rid) + 60 * fbm(x, z, 60, 2, 7.0)) * smooth(0.02, 0.2, t) * (1 - smooth(0.7, 1.0, t))
        y = max(y, -14 + 30 * (1 - smooth(0.6, 1.1, t)))
        ax = abs(x)
        if z > 0 and ax < 230:                                                # the gate's valley: a cliff at its head
            k = 1 - smooth(95, 190, ax)
            floor = 26 - 34 * smooth(ZP, ZP + 420, z)
            if z > ZP - 10:
                y = y + (floor - y) * k
            elif z > ZP - 150:
                y = max(y, k * (T0 + 128 + 0.7 * (ZP - 10 - z) + 26 * fbm(x, z, 40, 2, 9.0)))
        return y

    def paint(m, n):
        v = 0.75 + 0.4 * n.y + 0.12 * n.x + 0.3 * fbm(m.x + m.y, m.z - m.y, 90, 3, 5.0)
        if m.y > 560 + 200 * fbm(m.x, m.z, 160, 2, 3.0) - 170 * (n.y - 0.6) and n.y > 0.42:
            return PAINT, mul((0.9, 0.93, 1.0), 0.75 + 0.27 * n.y)
        if n.y > 0.78 and m.y < 210:
            return GRASSP, mul((0.55, 0.55, 0.27), v)
        return ROCK, mul((0.56, 0.5, 0.445), v)
    rings = [0, 14, 30, 48, 68, 90, 112, 136, 160, 186, 212, 238, 264, 290, 315, 338, 358, 376, 392, 408, 424, 442, 464, 490, 520, 555, 595, 640, 690, 745, 800, 860, 920, 960]
    land = Land(b, shape, rings, 132, paint, jitter=0.014)
    dwarf_halls.erebor_front(b, ZP, T0, 0.98, True)
    st = mul(SC, 1.2)
    obox(b, Frame(0, 0, 0, 0), -100, 100, -30, T0, ZP - 4, ZP + 66, STONE, st)
    for s in (-1, 1):
        obox(b, Frame(0, 0, 0, 0), s * 98 - 2, s * 98 + 2, T0 - 2, T0 + 4, ZP, ZP + 66, STONE, mul(st, 1.1))
        BT.dwarf_tower(b, s * 94, ZP + 60, T0, 10, 50, col=st)
    b.face([(2, T0 + 0.4, ZP), (18, T0 + 0.4, ZP), (18, T0 + 0.4, ZP + 66), (2, T0 + 0.4, ZP + 66)], PAINT, WATER, d=(0, 1, 0))
    b.face([(2, T0 + 0.4, ZP + 66), (18, T0 + 0.4, ZP + 66), (20, land.at(10, ZP + 84) + 4, ZP + 84), (0, land.at(10, ZP + 84) + 4, ZP + 84)], PAINT, FOAM, d=(0, 0.4, 1))
    land.lay([(10, ZP + 82), (4, 520), (-26, 600), (-20, 690), (20, 780), (14, 900)], 20, PAINT, WATER, 5, step=22, across=2)
    land.lay([(-40, ZP + 70), (-44, 520), (-66, 610), (-58, 700), (-24, 790), (-28, 900)], 11, PAINT, (0.5, 0.43, 0.32), 4, step=22, across=1)
    for _ in range(150):
        a, r = rng.uniform(0, math.tau), rng.uniform(430, 830)
        x, z = r * math.cos(a), r * math.sin(a)
        if land.at(x, z) > 190 or abs(x) < 130 and z > 0:
            continue
        pine(b, x, land.at(x, z), z, rng.uniform(22, 36))
    b.ao = {"reach": 70}
    return b, (2 * R, 2 * R), H


def ravenhill():
    """The Hobbit ch. 11, 15, 17: Ravenhill, the height at the end of the Mountain's great southern spur, and upon it the Dwarves' ancient watch-post: 'under it was a guardroom', 'there was
    a flat space without a wall on the north', a view east, west and south. A crag of the living rock with chambers cut in its south face, a ledge before them, a stair up the side to
    the look-out on its flat head; ravens on the crag (the app's). The spur runs back north (-Z). Original design."""
    b = B(9915)
    b.uv_k = 2.0
    rng = b.rng
    LED, TOP, FZ, RX = 58.0, 96.0, 12.0, 46.0
    ROCKC = (0.55, 0.5, 0.45)
    st = mul(SC, 1.15)

    def shape(x, z):
        r = math.hypot(x, z)
        u = min(r / 104.0, 1.0)
        s = blocks(x, z, 26, 26, 3.0)[0] - 0.4
        h = 66 * (1 - u) ** 1.05 + 16 * s * smooth(0.98, 0.5, u) * smooth(0.2, 0.5, u) - 10 * smooth(0.86, 1.0, u)
        h = max(h, (62 + 12 * s) * math.exp(-((x + 6) / 26) ** 2) * smooth(-10, -40, z) * (1 - smooth(70, 104, -z)))      # the spur
        e = math.hypot(x / RX, (z + 16) / 34) * (1 + 0.12 * math.sin(3 * math.atan2(z + 16, x) + 1))
        if e < 1.0 and z < FZ:                                                # the crag, flat-headed
            h = max(h, TOP)
        elif e < 1.3 and z < FZ:
            h = max(h, TOP - (e - 1.0) / 0.3 * 30 + 8 * s)
        dx, dz = max(0.0, abs(x) - 38), max(0.0, z - (FZ + 19))
        if z > FZ - 2:
            h = max(min(h, LED) if dx == 0 and dz == 0 else h, LED - 1.6 * math.hypot(dx, dz))
        return h
    paint = rockface(ROCKC, turf=(0.55, 0.55, 0.27), turf_at=0.74, seed=8.0)

    def on(m, n):
        mat, c = paint(m, n)
        if mat == GRASSP and (m.y > 60 or math.hypot(m.x, m.z) < 44):
            return ROCK, mul(ROCKC, 1.12)
        return mat, c
    land = Land(b, shape, [0, 6, 12, 18, 23, 27, 31, 35, 39, 43, 47, 51, 56, 61, 66, 72, 78, 84, 90, 97, 104, 110], 72, on, jitter=0.02)
    # the south face, dressed; its three doors and the guard-room's windows
    f = Frame(0, LED, FZ + 1.5, 0)
    obox(b, f, -39, 39, -6, 1.0, -4, 18, STONE, st)
    prism(b, [(-36, FZ - 16), (36, FZ - 16), (33, FZ + 1), (-33, FZ + 1)], LED - 4, TOP - 5, STONE, mul(st, 0.8))
    obox(b, f, -35, 35, TOP - LED - 6, TOP - LED - 2, -14, 1.4, STONE, mul(st, 1.1))
    for x, w, h in ((-22, 6, 12), (0, 9, 17), (22, 6, 12)):
        K.deep_gate(b, Frame(x, LED + 1, FZ + 1.6, 0), w, h, "cut", 2, 1.3, 1.6, STONE, mul(st, 1.12), (0.04, 0.034, 0.03))
    for s in (-1, 1):
        for x in (11.5, 32):
            obox(b, Frame(s * x, LED + 1, FZ + 1, 0), -1.5, 1.5, 0, TOP - LED - 7, 0, 1.8, STONE, mul(st, 1.06))
        for x in (17, 27):
            for v in (17, 23):
                K.pane(b, lambda q, u, o, x=x: Vector((s * x + q, LED + 1 + u, FZ + 1 + o)), 0, v, 1.6, 3.4, "square", 0.3, (0.05, 0.05, 0.06))      # noqa: B023
    for q in range(9):                                                        # the ledge's parapet, broken in places
        u = -37 + 74 * (q + 0.5) / 9
        if q in (4, 7):
            continue
        obox(b, f, u - 4.1, u + 4.1, 1, 1 + rng.uniform(2, 3), 15.6, 17.6, STONE, mul(st, rng.uniform(0.9, 1.08)))
    # the stair up the east side to the head, the look-out and its low wall, open on the north
    BT.stair(b, 40, FZ + 8, LED + 1, 40, FZ - 38, TOP + 0.8, 6.5, STONE, mul(st, 1.02), deep=26, run=2.2)
    n = 16
    for q in range(n):
        a0, a1 = (math.tau * (q + d) / n for d in (0.06, 0.94))
        if math.sin((a0 + a1) / 2) < -0.55 or 0.02 < (a0 + a1) / 2 < 0.35:
            continue
        p0, p1 = ((RX * 0.86 * math.cos(a), min(-16 + 28 * math.sin(a), FZ - 3)) for a in (a0, a1))
        L = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        obox(b, Frame((p0[0] + p1[0]) / 2, TOP, (p0[1] + p1[1]) / 2, math.atan2(-(p1[1] - p0[1]), p1[0] - p0[0])), -L / 2, L / 2, -4, rng.uniform(2.2, 3.4), -1, 1, STONE, mul(st, rng.uniform(0.9, 1.08)))
    BT.dwarf_tower(b, -14, -16, TOP, 11, 40, col=st, cap=False)
    prism(b, [(-14 + 8.4 * math.cos(math.tau * (q + 0.5) / 8), -16 + 8.4 * math.sin(math.tau * (q + 0.5) / 8)) for q in range(8)], TOP + 39.5, TOP + 41, STONE, mul(st, 1.1))
    for q in range(8):
        a = math.tau * q / 8
        obox(b, Frame(-14 + 7 * math.sin(a), TOP + 41, -16 + 7 * math.cos(a), a), -1.7, 1.7, 0, 3.2 if q % 3 else 1.4, -0.8, 0.8, STONE, st)
    # the way up from the valley, stepped, and fallen stone
    way = [(-70, 78), (-44, 70), (-62, 54), (-36, 50), (-16, 40), (0, FZ + 18)]
    land.lay(way, 7, STONE, mul(st, 0.95), 1.5, step=5, across=1, sunk=2, clear=2)
    for _ in range(46):
        a, r = rng.uniform(0, math.tau), rng.uniform(50, 100)
        x, z = r * math.cos(a), r * math.sin(a)
        if any(math.hypot(x - p[0], z - p[1]) < 12 for p in way) or z > 0 and abs(x) < 44 and z < 50:
            continue
        s = rng.uniform(2.5, 7)
        ico(b, (x, land.at(x, z) + s * 0.2, z), s, ROCK, mul(ROCKC, rng.uniform(0.8, 1.15)), squash=(1, rng.uniform(0.6, 1.1), 1), jitter=0.3)
    for _ in range(9):
        a = rng.uniform(0, math.tau)
        x, z = 84 * math.cos(a), 84 * math.sin(a)
        if z < 30:
            pine(b, x, land.at(x, z), z, rng.uniform(9, 14))
    b.ao = {"reach": 12}
    return b, (212, 212), 140
