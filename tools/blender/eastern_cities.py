"""Dale under the Mountain, whole and as the Dragon left it, and Umbar of the Corsairs. Built with city_kit.py (Dale's ruin with
ruins_kit.py, street for street). Designs of our own from the text, cited in each docstring; nothing is copied from films,
games, maps or paintings."""
import math

import city_kit as KIT
import make_map_free as F
from city_kit import DARK, GLASS, Plots, Style, pane, side
from make_map_free import B, Frame, GRASSP, LIFT, PAINT, SLATE, WHITE, beam, circle, cyl, fbm, field, mul, obox, prism, revolve, smooth, tree  # noqa: F401
from make_map_shadow import nz

WATER = (0.16, 0.36, 0.5)
GREENS = [(0.36, 0.52, 0.24), (0.30, 0.46, 0.22), (0.42, 0.56, 0.26)]

# ============================================================ Dale
DALE = dict(walls=[(1.0, 0.94, 0.82), (0.98, 0.84, 0.62), (0.95, 0.74, 0.56), (0.9, 0.86, 0.8), (1.0, 0.9, 0.7)],
            roofs=[(0.5, 0.58, 0.72), (0.84, 0.42, 0.28), (0.74, 0.36, 0.26), (0.62, 0.68, 0.78), (0.7, 0.5, 0.36)], trim=(0.96, 0.92, 0.84), win="square", pitch=(50, 57), hip=0.1,
            chimney=0.8, dormer=0.45, storey=4.6, win_w=1.7, win_h=2.4, gap=4.0, front=0.6, over=0.8)
STONES = [(0.92, 0.62, 0.46), (0.95, 0.86, 0.66), (0.66, 0.7, 0.72), (0.86, 0.74, 0.5), (0.72, 0.62, 0.62)]          # the roads 'of many colours'


def dale(K=KIT):
    """FR II-1 (Glóin: 'You should see the waterways of Dale, Frodo, and the fountains, and the pools! You should see the
    stone-paved roads of many colours!'); The Hobbit ch. 1 (its merry bells, its toy-market the wonder of the North), ch. 11 (its ruins): the town
    of the Men of Dale in the valley under the Mountain, in the loop of the River Running: walls and roofed towers, a ring-canal
    crossed by little bridges, a great pool with its fountain in the market, the lord's hall and the bell-tower. The ruin is the same
    town burnt by the Dragon (TA 2770), its canal dry. The river is the map's own."""
    ruined = getattr(K, "RUIN", False)
    b = (K.RuinB if ruined else B)(231)
    if ruined:
        b.grey, b.burnt = (0.52, 0.47, 0.41), True
    rng = b.rng
    st = Style(**DALE)
    E, MARGIN = 225.0, 50.0
    river = [(28, -232), (90, -180), (146, -106), (170, -14), (158, 76), (114, 146), (36, 190), (-72, 232)]
    CX, CZ, RX, RZ = -16.0, 4.0, 130.0, 118.0

    def rd(x, z):                                                            # distance from the midst, 1 at the wall
        return math.hypot((x - CX) / RX, (z - CZ) / RZ)

    def at(a, t):
        return CX + RX * t * math.sin(a), CZ + RZ * t * math.cos(a)

    def oval(t, a0=0.0, a1=math.tau, n=48):
        return [at(a0 + (a1 - a0) * i / n, t) for i in range(n + 1)]

    def rv(x, z):
        return min(F_seg(x, z, p, q) for p, q in zip(river[:-1], river[1:]))

    def F_seg(x, z, p, q):
        dx, dz = q[0] - p[0], q[1] - p[1]
        t = max(0.0, min(1.0, ((x - p[0]) * dx + (z - p[1]) * dz) / (dx * dx + dz * dz)))
        return math.hypot(x - p[0] - dx * t, z - p[1] - dz * t)

    def h(x, z):
        lvl = 2.7 + 0.9 * (1 - smooth(0.85, 1.2, rd(x, z))) + 0.45 * nz(x, z, 0.02, 21.0) * smooth(0.9, 1.1, rd(x, z))
        lvl -= 2.0 * (1 - smooth(11, 21, rv(x, z)))
        return lvl * smooth(0, MARGIN, min(E - abs(x), E - abs(z)))
    y = lambda x, z: h(x, z) + LIFT                                           # noqa: E731
    field(b, -E, E, -E, E, 30, 30, h, lambda x, z, yy, n: (GRASSP, mul((0.62, 0.72, 0.42) if not ruined else (0.3, 0.27, 0.2), 0.88 + 0.14 * fbm(x, z, 40))),
          keep=lambda x, z: rv(x, z) > 15)
    plots = Plots()
    Y = y(CX, CZ)
    flat = lambda x, z: Y                                                     # noqa: E731
    # ---- the paved ground within the walls, in bands of differently coloured stone
    n = 48
    for j, (t0, t1, c) in enumerate(((0.27, 0.45, STONES[1]), (0.55, 0.78, STONES[3]), (0.78, 0.98, STONES[1]))):
        for i in range(n):
            a0, a1 = math.tau * i / n, math.tau * (i + 1) / n
            q = [at(a0, t0), at(a1, t0), at(a1, t1), at(a0, t1)]
            if ruined and fbm(q[0][0], q[0][1], 30, 2, 5.0) > 0.02:
                continue
            b.face([(x, Y + 0.15, z) for x, z in q], WHITE, mul(c, 0.78 + 0.05 * (i % 2)), d=(0, 1, 0))
    # ---- the ring-canal, its kerbs, the bridges over it
    for i in range(n):
        a0, a1 = math.tau * i / n, math.tau * (i + 1) / n
        b.face([(x, Y + 0.3, z) for x, z in (at(a0, 0.46), at(a1, 0.46), at(a1, 0.54), at(a0, 0.54))], WHITE if ruined else PAINT, (0.42, 0.38, 0.34) if ruined else WATER, d=(0, 1, 0))
        for t in (0.455, 0.545):
            p, q = at(a0, t), at(a1, t)
            if not ruined or rng.random() < 0.7:
                obox(b, Frame((p[0] + q[0]) / 2, Y, (p[1] + q[1]) / 2, -math.atan2(q[1] - p[1], q[0] - p[0])), -math.hypot(q[0] - p[0], q[1] - p[1]) / 2 - 0.1, math.hypot(q[0] - p[0], q[1] - p[1]) / 2 + 0.1,
                     -1, 1.3, -0.7, 0.7, WHITE, st.trim)
    gates = (math.pi / 2, math.pi, 0.0)                                       # east to the bridge, north to the Mountain, south
    ways = [0.0, math.pi / 4, math.pi / 2, 3 * math.pi / 4, math.pi, 5 * math.pi / 4, 7 * math.pi / 4]
    for k, a in enumerate(ways):
        main = a in gates
        w = 9.0 if main else 6.0
        p, q = at(a, 0.26), at(a, 0.96 if main else 0.84)
        m = 16 if main else 12
        for i in range(m):                                                   # the road of many colours
            u0, u1 = i / m, (i + 1) / m
            s0, s1 = (p[0] + (q[0] - p[0]) * u0, p[1] + (q[1] - p[1]) * u0), (p[0] + (q[0] - p[0]) * u1, p[1] + (q[1] - p[1]) * u1)
            if not ruined or rng.random() < 0.6:
                KIT.pave(b, [s0, s1], w, flat, mul(STONES[(i + k) % 5], 0.95), WHITE, lift=0.42, step=40)
        plots.add((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, w + 1, math.hypot(q[0] - p[0], q[1] - p[1]), math.atan2(q[0] - p[0], q[1] - p[1]))
        c = at(a, 0.5)                                                       # a hump-backed bridge
        f = Frame(c[0], Y, c[1], math.atan2(q[0] - p[0], q[1] - p[1]))
        if not (ruined and k % 2):
            R_ = [(-8.0, 0.4), (-4.0, 2.2), (0.0, 2.9), (4.0, 2.2), (8.0, 0.4)]
            for (w0, h0), (w1, h1) in zip(R_[:-1], R_[1:]):
                b.face([f(-w / 2, h0, w0), f(w / 2, h0, w0), f(w / 2, h1, w1), f(-w / 2, h1, w1)], WHITE, mul(st.trim, 0.95), d=(0, 1, 0))
                for s in (-1, 1):
                    b.face([f(s * w / 2, 0, w0), f(s * w / 2, 0, w1), f(s * w / 2, h1 + 1.1, w1), f(s * w / 2, h0 + 1.1, w0)], WHITE, st.trim, d=f(s, 0, 0) - f(0, 0, 0))
                    b.face([f(s * (w / 2 - 0.1), 0, w0), f(s * (w / 2 - 0.1), 0, w1), f(s * (w / 2 - 0.1), h1 + 1.1, w1), f(s * (w / 2 - 0.1), h0 + 1.1, w0)], WHITE, mul(st.trim, 0.9), d=f(-s, 0, 0) - f(0, 0, 0))
    # ---- the market: the great pool with its fountain, stalls of many colours
    b.face([(x, Y + 0.45, z) for x, z in oval(0.275, n=20)[:-1]], WHITE, STONES[0], d=(0, 1, 0))
    prism(b, circle(CX, CZ, 13, 12), Y - 1, Y + 1.7, WHITE, st.trim, top=False)
    b.face([(x, Y + 1.4, z) for x, z in circle(CX, CZ, 12, 12)], WHITE if ruined else PAINT, (0.4, 0.36, 0.32) if ruined else WATER, d=(0, 1, 0))
    K.fountain_(b, CX, Y + 1.2, CZ, 5, st, mat=WHITE)
    for i in range(14):
        a = math.tau * (i + 0.5) / 14
        x, z = CX + 24 * math.sin(a), CZ + 22 * math.cos(a)
        K.stall(b, x, Y + 0.4, z, a + math.pi, ((0.66, 0.12, 0.07), (0.93, 0.68, 0.2), (0.12, 0.26, 0.48), (0.2, 0.42, 0.16), (0.9, 0.86, 0.76))[i % 5], 5.5)
    # ---- the lord's hall and the bell-tower on the western side
    f = Frame(CX - 78, Y, CZ, math.pi / 2)
    plots.add(CX - 74, CZ, 66, 50, 0)
    prism(b, [(CX - 106, CZ - 20), (CX - 46, CZ - 20), (CX - 46, CZ + 20), (CX - 106, CZ + 20)], Y - 2, Y + 1.6, WHITE, mul(STONES[1], 0.95))
    f = Frame(CX - 78, Y + 1.6, CZ, math.pi / 2)
    K.hall(b, f, 20, 46, 17, st, aisle=6, pitch=54, lantern=True, wc=(1.0, 0.95, 0.85), rc=(0.86, 0.4, 0.26))
    tx, tz = CX - 44, CZ - 26
    plots.add(tx, tz, 16, 16, 0)
    g = Frame(tx, Y, tz, 0.0)
    K.square_tower(b, g, 12, 46, st, rc=(0.86, 0.4, 0.26), pitch=66)
    if not ruined:                                                           # the bells, seen in their openings
        for k in range(4):
            s, _ = side(g, k, 12, 12)
            pane(b, s, 0, 36.5, 5.4, 8.5, "arch", 0.36, DARK)
            pane(b, s, 0, 38, 3.0, 4.6, "round", 0.5, (0.72, 0.5, 0.16))
    # ---- the walls, towers under blue and red, three gates
    pts = [at(math.tau * (i + 0.5) / 16, 1.0) for i in range(16)]
    skip = [i for i in range(16) if any(abs(math.sin((math.tau * (i + 1) / 16 - a) / 2)) < 0.02 for a in gates)]
    K.wall_loop(b, pts, flat, 14, 5, st, closed=True, tower_r=6.8, tower_h=22, roof=[st.roofs[0], st.roofs[1]], ext=0.5, merlon=7, n=10, skip=skip)
    for i in skip:
        p, q = pts[i], pts[(i + 1) % 16]
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        ux, uz = (q[0] - p[0]) / L, (q[1] - p[1]) / L
        m = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        for s, e in ((p, -1), (q, 1)):
            c = (m[0] + ux * 14 * e, m[1] + uz * 14 * e)
            K.wall_run(b, *((s, c) if e < 0 else (c, s)), Y, Y + 14, 5, st, merlon=7)
        a = math.tau * (i + 1) / 16
        K.gatehouse(b, Frame(m[0], Y, m[1], a), 34, 19, st, depth=13, tower_r=7, roof=st.roofs[0], arch_w=9, n=10, drapes=(0.12, 0.28, 0.5))
    # ---- the town
    ok = lambda x, z: 0.29 < rd(x, z) < 0.93 and abs(rd(x, z) - 0.5) > 0.075     # noqa: E731
    K.street(b, oval(0.315), st, plots, flat, width=2, W=(9.5, 13), D=(8.5, 10), H=(8, 13), ok=lambda x, z: 0.33 < rd(x, z) < 0.42, miss=0.0, gap=(0.0, 1.0), paving=None, every=0.9, back_wins=True)
    for t, sides in ((0.665, (1, -1)), (0.885, (1, -1))):
        K.street(b, oval(t), st, plots, flat, width=5.5, W=(9.5, 14), D=(9, 11.5), H=(7, 13), ok=ok, miss=0.05, gap=(0.0, 1.2), paving=None, every=0.8, back_wins=False, sides=sides)
    for _ in range(60):
        a, t = rng.uniform(0, math.tau), rng.uniform(0.3, 0.93)
        x, z = at(a, t)
        if abs(t - 0.5) > 0.06 and plots.take(x, z, 6, 6, 0):
            K.green(b, x, Y, z, rng.uniform(7, 11))
    # ---- the bridge over the River Running, east of the town
    BZ, BX0, BX1, DY = CZ + 1, 142.0, 194.0, 8.6
    ED = at(math.pi / 2, 1.0)
    KIT.pave(b, [(ED[0] + 6, CZ), (BX0 - 8, BZ)], 8, y, mul(STONES[1], 0.8), WHITE, step=8)
    KIT.pave(b, [(BX1 + 8, BZ), (E - 14, BZ + 5)], 8, y, mul(STONES[1], 0.8), WHITE, step=8)
    BC = mul(st.trim, 0.96)
    P3 = [BX0, BX0 + 17.3, BX0 + 34.7, BX1]
    for k in range(3):
        xa, xb = P3[k], P3[k + 1]
        if ruined and k == 1:
            K.rubble(b, (xa + xb) / 2, 0.2, BZ, 8, 7, (1.6, 3.2))
            continue
        obox(b, Frame(0, 0, BZ, 0), xa, xb, DY - 1.2, DY, -5, 5, WHITE, BC, bottom=True)
        for s in (-1, 1):
            obox(b, Frame(0, 0, BZ + s * 4.6, 0), xa, xb, DY, DY + 1.5, -0.45, 0.45, WHITE, BC)
            A = [(xa + 1.6 + (xb - xa - 3.2) * i / 6, 1.4 + 5.2 * math.sin(math.pi * i / 6)) for i in range(7)]
            for (u0, v0), (u1, v1) in zip(A[:-1], A[1:]):
                b.face([(u0, v0, BZ + s * 4.8), (u1, v1, BZ + s * 4.8), (u1, DY - 1, BZ + s * 4.8), (u0, DY - 1, BZ + s * 4.8)], WHITE, mul(BC, 0.95), d=(0, 0, s))
                if s > 0:
                    b.face([(u0, v0, BZ + 4.8), (u1, v1, BZ + 4.8), (u1, v1, BZ - 4.8), (u0, v0, BZ - 4.8)], WHITE, mul(BC, 0.5), d=(0, -1, 0))
    for k, px in enumerate(P3):
        obox(b, Frame(px, 0, BZ, 0), -1.7, 1.7, -4, DY - 1 if not ruined or k in (0, 3) else DY - 2.5 - 2 * k, -4.9, 4.9, WHITE, BC)
        for s in (-1, 1):
            prism(b, [(px - 1.7, BZ + s * 4.9), (px, BZ + s * 8), (px + 1.7, BZ + s * 4.9)], -4, 4.5, WHITE, BC)
    for xe, s in ((BX0 - 5, -1), (BX1 + 5, 1)):
        b.face([(xe - 5 * s, DY, BZ - 5), (xe + 9 * s, y(xe, BZ), BZ - 5), (xe + 9 * s, y(xe, BZ), BZ + 5), (xe - 5 * s, DY, BZ + 5)], WHITE, BC, d=(0, 1, 0))
        for e in (-1, 1):
            b.face([(xe - 5 * s, DY, BZ + e * 5), (xe + 9 * s, y(xe, BZ), BZ + e * 5), (xe + 9 * s, -2, BZ + e * 5), (xe - 5 * s, -2, BZ + e * 5)], WHITE, mul(BC, 0.95), d=(0, 0, e))
    # ---- outside the walls: tilled strips and orchards in the river's loop, burnt snags in the ruin
    out = Plots()
    k = 0
    for _ in range(500):
        x, z = rng.uniform(-196, 196), rng.uniform(-196, 196)
        if rd(x, z) < 1.22 or rv(x, z) < 30 or abs(x - CX) < 18 or abs(z - CZ) < 16 and x > 0:
            continue
        if ruined:
            if k < 26 and out.take(x, z, 14, 14, 0):
                K.scrub(b, x, y(x, z), z, rng.uniform(3, 6))
                k += 1
            continue
        if k < 13 and out.take(x, z, 34, 34, 0.3):                            # an orchard or a ploughland
            g = Frame(x, 0, z, 0.3)
            if k % 3 == 2:
                for i in range(9):
                    q = g((i % 3 - 1) * 10, 0, (i // 3 - 1) * 10)
                    tree(b, q.x, h(q.x, q.z), q.z, rng.uniform(6, 8), rng.uniform(3, 3.8), rng.choice(GREENS))
            else:
                c = ((0.62, 0.5, 0.16), (0.36, 0.4, 0.1), (0.46, 0.34, 0.16))[k % 3]
                for i in range(5):
                    q = [g(-14, 0, -14 + i * 5.6), g(14, 0, -14 + i * 5.6), g(14, 0, -9.4 + i * 5.6), g(-14, 0, -9.4 + i * 5.6)]
                    b.face([(v.x, y(v.x, v.z) + 0.9, v.z) for v in q], PAINT, mul(c, 1.0 if i % 2 else 0.86), d=(0, 1, 0))
            k += 1
    b.ao = {"reach": 18}
    return b, (450, 450), 75


def dale_town():
    return dale()


def dale_ruins():
    import ruins_kit
    return dale(ruins_kit)


# ============================================================ Umbar
PLASTER = [(0.7, 0.58, 0.4), (0.62, 0.42, 0.2), (0.76, 0.68, 0.54), (0.5, 0.22, 0.1), (0.6, 0.35, 0.15), (0.66, 0.48, 0.28), (0.52, 0.26, 0.15), (0.72, 0.62, 0.46)]
TERRACE = [(0.46, 0.33, 0.2), (0.4, 0.27, 0.16), (0.52, 0.4, 0.26)]
TILE = [(0.8, 0.34, 0.2), (0.72, 0.28, 0.17), (0.86, 0.42, 0.24)]
CLOTH = [(0.6, 0.08, 0.05), (0.1, 0.16, 0.4), (0.86, 0.6, 0.12), (0.94, 0.9, 0.8)]
COPPER, GILT = (0.07, 0.3, 0.24), (0.72, 0.42, 0.07)
SAND = (0.76, 0.62, 0.42)
SHUT = [(0.1, 0.3, 0.3), (0.5, 0.12, 0.07), (0.14, 0.2, 0.36)]


def flat_house(b, f, W, D, H, S):
    """A house of the hot South: plastered walls, a roof-terrace behind its parapet with a room, a dome, an awning or pots of green on it; small
    windows, some shuttered in colour; now and then a low roof of red tile."""
    rng = b.rng
    wc = mul(rng.choice(PLASTER), rng.uniform(0.9, 1.04))
    r = rng.random()
    tiled = r > 0.8
    top = H if tiled else H + 1.2
    KIT.walls4(b, f, W, D, -5, top, PAINT, wc)
    for k in (0, 2, 3):
        at, L = side(f, k, W, D)
        for row in range(max(1, int(H / 5))):
            m = max(1, int(L / 5.6))
            for i in range(m):
                s = (i - (m - 1) / 2) * L / m
                if row == 0 and k == 0 and i == m // 2:
                    pane(b, at, s, -0.3, 2.4, 3.8, "arch", 0.25, (0.24, 0.13, 0.07))
                elif rng.random() < (0.62 if k == 0 else 0.35):
                    pane(b, at, s, row * 5 + 1.7, 1.4, 2.3, "arch" if row else "square", 0.25, GLASS if rng.random() < 0.7 else rng.choice(SHUT))
    if tiled:
        KIT.roof_hip(b, f, W, D, H, 26, SLATE, rng.choice(TILE), 0.8)
        return
    tc = mul(rng.choice(TERRACE), rng.uniform(0.9, 1.08))
    i_ = 0.7
    a, c = W / 2 - i_, D / 2 - i_
    b.face([f(-a, H, -c), f(a, H, -c), f(a, H, c), f(-a, H, c)], PAINT, tc, d=(0, 1, 0))
    q0 = [(-W / 2, -D / 2), (W / 2, -D / 2), (W / 2, D / 2), (-W / 2, D / 2)]
    q1 = [(-a, -c), (a, -c), (a, c), (-a, c)]
    for i in range(4):
        j = (i + 1) % 4
        b.face([f(q0[i][0], top, q0[i][1]), f(q0[j][0], top, q0[j][1]), f(q1[j][0], top, q1[j][1]), f(q1[i][0], top, q1[i][1])], PAINT, mul(wc, 1.05), d=(0, 1, 0))
        b.face([f(q1[i][0], H, q1[i][1]), f(q1[j][0], H, q1[j][1]), f(q1[j][0], top, q1[j][1]), f(q1[i][0], top, q1[i][1])], PAINT, mul(wc, 0.85), to=f(0, H + 0.6, 0))
    if r < 0.09:
        c_ = f(0, 0, 0)
        R = min(W, D) * 0.36
        cyl(b, c_.x, c_.z, R, c_.y + H, c_.y + H + 1.8, 8, PAINT, wc, top=False)
        col = rng.choice([(0.95, 0.9, 0.8), COPPER, GILT, (0.95, 0.9, 0.8)])
        revolve(b, c_.x, c_.y + H + 1.8, c_.z, [(R, 0), (R * 0.86, R * 0.5), (R * 0.5, R * 0.86), (0.0, R * 1.05)], 8, PAINT, col)
    elif r < 0.42:
        u, w = rng.choice((-1, 1)) * W * 0.2, rng.choice((-1, 1)) * D * 0.18
        g = Frame(*f(u, H, w), KIT._yaw(f))
        w2, d2 = W * 0.26, D * 0.26
        obox(b, g, -w2, w2, 0, 4.4, -d2, d2, PAINT, mul(wc, 0.98), top=False)
        if rng.random() < 0.35:
            KIT.roof_hip(b, g, w2 * 2, d2 * 2, 4.4, 26, SLATE, rng.choice(TILE), 0.6)
        else:
            b.face([g(-w2, 4.4, -d2), g(w2, 4.4, -d2), g(w2, 4.4, d2), g(-w2, 4.4, d2)], PAINT, mul(tc, 1.05), d=(0, 1, 0))
    elif r < 0.56:
        c1 = rng.choice(CLOTH)
        for i in range(4):
            u0, u1 = -W * 0.3 + W * 0.15 * i, -W * 0.3 + W * 0.15 * (i + 1)
            b.face([f(u0, H + 3.6, -D * 0.28), f(u1, H + 3.6, -D * 0.28), f(u1, H + 2.7, D * 0.25), f(u0, H + 2.7, D * 0.25)], PAINT, c1 if i % 2 else (0.94, 0.88, 0.76), d=(0, 1, 0))
        for su in (-1, 1):
            q = f(su * W * 0.3, H, D * 0.25)
            obox(b, Frame(q.x, q.y, q.z, 0), -0.2, 0.2, 0, 2.7, -0.2, 0.2, PAINT, (0.3, 0.2, 0.12), top=False)


def palm(b, x, y, z, h):
    rng = b.rng
    tx, tz = x + rng.uniform(-2, 2), z + rng.uniform(-2, 2)
    beam(b, (x, y - 1, z), (tx, y + h, tz), 0.6, PAINT, (0.34, 0.24, 0.15))
    a0 = rng.uniform(0, math.tau)
    for q in range(7):
        a = a0 + math.tau * q / 7
        s, c = math.sin(a), math.cos(a)
        L = rng.uniform(6, 8)
        m, e = (tx + s * L * 0.55, y + h + 1.3, tz + c * L * 0.55), (tx + s * L, y + h - 2.6, tz + c * L)
        w = (c * 1.7, -s * 1.7)
        col = mul((0.24, 0.42, 0.12), rng.uniform(0.85, 1.15))
        for sg, k in ((1, 1.0), (-1, 0.7)):
            b.face([(tx, y + h, tz), (m[0] + w[0], m[1] - 0.5, m[2] + w[1]), e, (m[0] - w[0], m[1] - 0.5, m[2] - w[1])], PAINT, mul(col, k), d=(0, sg, 0))


def dromund(b, x, y, z, yaw, L, oars=True, furled=False):
    """A ship of the Corsairs: black-sailed, with a bank of oars on either side (RotK V-9: 'dromunds, and ships of great draught with many oars')."""
    KIT.tall_ship(b, x, y, z, yaw, L, hull=(0.17, 0.1, 0.06), sail=(0.035, 0.033, 0.04), masts=2 if L > 60 else 1, furled=furled)
    if oars:
        f = Frame(x, y, z, yaw)
        n = int(L / 5)
        for s in (-1, 1):
            for i in range(n):
                w = (i - (n - 1) / 2) * L * 0.62 / n
                b.face([f(s * L * 0.1, L * 0.055, w), f(s * L * 0.1, L * 0.055, w + 0.8), f(s * L * 0.24, 0.1, w + 3.0), f(s * L * 0.24, 0.1, w + 1.6)], PAINT, (0.42, 0.3, 0.18), d=(0, 1, 0))


def umbar():
    """LotR App. A I(iv), RotK V-6, V-9; Silm. 'Akallabêth': the great haven and fortress of the Númenóreans in the South, held since by the
    Corsairs: the Dúnedain's citadel of pale stone on its hill, with its domed tower; a walled haven closed by two moles with their
    light-towers, the black-sailed ships within it and their long sheds on the strand; and about it a hot southern city, plastered houses with
    roof-terraces rising in curving streets from the quays, domes, squares with awnings, palms. The sea is the map's own (+Z)."""
    b = B(218)
    rng = b.rng
    ST = Style(walls=[(0.88, 0.76, 0.58), (0.8, 0.68, 0.5)], roofs=TILE, trim=(0.9, 0.8, 0.63), pitch=(24, 30), hip=1.0, chimney=0.0, dormer=0.0)
    CX, CZ = 280.0, -230.0                                                     # the citadel's hill
    HX, HZ = -110.0, 40.0                                                       # what the streets curve about: the haven

    def city(x, z, m=0.0):
        return math.hypot((x + 160) / (340.0 - m), (z + 270) / (238.0 - m)) < 1.0 and z < -52

    def h(x, z):
        rise = smooth(-60, -190, z)
        v = 3.2 + 9 * rise + max(0.0, -z - 60) * 0.1 + 5 * nz(x, z, 0.01, 111.0) * rise + 46 * (1 - smooth(96, 168, math.hypot(x - CX, z - CZ)))
        v *= (1 - smooth(430, 560, abs(x))) * (1 - smooth(440, 560, -z))
        e = -42 + 16 * nz(x, 0.0, 0.012, 121.0)                                  # (outside the city the land falls to the water along a ragged line, so the map's coast shows)
        return max(0.0, v) * (1 if -400 < x < 190 and z < -30 else 1 - smooth(e - 26, e + 4, z))
    y = lambda x, z: h(x, z) + LIFT                                           # noqa: E731

    def paint(x, z, yy, n):
        d = math.hypot(x - CX, z - CZ)
        if city(x, z, -14) or d < 118 or z > -112 and -400 < x < 200:
            return WHITE, mul(SAND, 0.84 + 0.1 * fbm(x, z, 26))
        if d < 200 and n.y < 0.95:                                            # the citadel's hill: dry rock
            return WHITE, mul((0.74, 0.56, 0.36), 0.8 + 0.3 * fbm(x, z + yy, 18))
        return GRASSP, mul((1.0, 0.94, 0.8), (0.86 + 0.16 * fbm(x, z, 50)) * (0.7 + 0.3 * n.y))
    field(b, -560, 560, -560, -30, 56, 27, h, paint, skirt=-6)
    plots = Plots()
    # ---- the waterfront: the quay, jetties, cranes, the long ship-sheds of the Corsairs
    obox(b, Frame(-105, 0, -34, 0), -295, 295, -8, 3.9, -16, 14, WHITE, mul(ST.trim, 0.9))
    for x in (-60, 20, 100):
        obox(b, Frame(x, 0, 0, 0), -5, 5, -6, 2.6, -22, 46, PAINT, (0.36, 0.25, 0.15))
        KIT.crane(b, x + 16, 3.9, -26, 0, 13)
        KIT.cargo(b, x - 14, 3.9, -30, 8, 6)
    for i in range(6):                                                       # sheds, open to the slipways
        x = -368 + i * 36
        f = Frame(x, 3.9, -38, 0)
        plots.add(x, -40, 36, 44, 0)
        KIT.walls4(b, f, 26, 40, -6, 11, WHITE, mul(ST.walls[i % 2], 0.95))
        KIT.roof_gable(b, f, 26, 40, 11, 32, SLATE, mul(TILE[i % 3], 0.95), WHITE, ST.walls[0], 0.9, along=False)
        pane(b, lambda s, yy, o, f=f: f(s, yy, 20 + o), 0, -0.4, 17, 13, "round", 0.4, DARK)
        b.face([f(-7, -0.2, 20), f(7, -0.2, 20), f(7, -5.5, 44), f(-7, -5.5, 44)], PAINT, (0.4, 0.3, 0.2), d=(0, 1, 0))
        if i % 2:
            dromund(b, x, 1.4, 6, 0, 40, oars=False, furled=True)
    # ---- the moles, closing the haven, a light on either head
    for s in (-1, 1):
        P = [(-60 + s * 250 * math.sin(a), -40 + 210 * math.cos(a)) for a in (1.62, 1.36, 1.1, 0.86, 0.64, 0.44, 0.27)]
        for i, ((ax, az), (bx, bz)) in enumerate(zip(P[:-1], P[1:])):
            L = math.hypot(bx - ax, bz - az) / 2
            g = Frame((ax + bx) / 2, 0, (az + bz) / 2, math.atan2(bx - ax, bz - az))
            obox(b, g, -8, 8, -8, 6, -L - 2.5, L + 2.5, WHITE, mul(ST.trim, 0.9))
            obox(b, g, *((5.8, 8) if s > 0 else (-8, -5.8)), 6, 9, -L - 2.5, L + 2.5, WHITE, ST.trim)
        x, z = P[-1]
        prism(b, circle(x, z, 17, 12), -8, 8, WHITE, mul(ST.trim, 0.94))
        KIT.round_tower(b, x, z, 9.5, 8, 40, ST, n=12, slits=3)
        cyl(b, x, z, 5, 50, 57, 8, PAINT, (0.98, 0.86, 0.5), top=False)        # the lantern (its panes light at dusk)
        revolve(b, x, 57, z, [(6.4, 0), (5.2, 2.6), (2.6, 4.8), (0.0, 6)], 8, PAINT, COPPER)
    for x, z, a, L in ((-150, 60, 1.9, 74), (-60, 96, 1.2, 84), (40, 66, 1.7, 70), (-10, 248, 0.3, 92), (-150, 262, -0.5, 80), (130, 226, 0.8, 80)):
        dromund(b, x, 0.2, z, a, L)
    for x in (-38, 44, 78):
        dromund(b, x, 0.2, 14, 0, 44, oars=False, furled=True)
    # ---- the citadel of the Dúnedain
    top = 51.0
    y1 = lambda x, z: top                                                      # noqa: E731
    ring = [(CX + 104 * math.sin(math.tau * (i + 0.5) / 10), CZ + 104 * math.cos(math.tau * (i + 0.5) / 10)) for i in range(10)]
    KIT.plate(b, ring, top, WHITE, mul(SAND, 1.0), skirt=30, cells=36)
    gi = 6                                                                     # its gate toward the city (west)
    KIT.wall_loop(b, ring, y1, 26, 9, ST, closed=True, tower_r=13, tower_h=42, ext=0.8, merlon=8, foot=26, skip=(gi,), n=12, batter=5)
    p, q = ring[gi], ring[gi + 1]
    m = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
    KIT.gatehouse(b, Frame(m[0], top, m[1], math.atan2(m[0] - CX, m[1] - CZ)), 62, 34, ST, depth=22, tower_r=14, arch_w=15, n=12, base=-28, drapes=(0.05, 0.045, 0.05))
    prism(b, circle(CX, CZ, 46, 12), top - 1, top + 10, WHITE, ST.trim)          # the inner ward, the great tower, its four turrets
    KIT.round_tower(b, CX, CZ, 25, top + 10, 74, ST, n=16, slits=5)
    cyl(b, CX, CZ, 22, top + 88, top + 97, 16, WHITE, ST.trim, top=False)
    for i in range(16):
        a = math.tau * (i + 0.5) / 16
        g = Frame(CX + 22 * math.cos(math.pi / 16) * math.sin(a), top + 88, CZ + 22 * math.cos(math.pi / 16) * math.cos(a), a)
        pane(b, lambda s, yy, o, g=g: g(s, yy, o), 0, 1, 3.4, 6.5, "arch", 0.3)
    R = 23.5
    revolve(b, CX, top + 97, CZ, [(R, 0), (R * 0.97, R * 0.25), (R * 0.82, R * 0.56), (R * 0.56, R * 0.82), (R * 0.26, R * 0.98), (1.2, R * 1.05)], 16, PAINT, COPPER)
    KIT.spire(b, CX, CZ, 1.8, top + 97 + R, 17, 6, PAINT, GILT)
    for i in range(4):
        a = math.tau * (i + 0.5) / 4
        KIT.round_tower(b, CX + 42 * math.sin(a), CZ + 42 * math.cos(a), 6.5, top + 8, 40, ST, n=10, slits=3)
        a2 = a + math.pi / 4
        if i != 2:
            KIT.wing_house(b, Frame(CX + 72 * math.sin(a2), top, CZ + 72 * math.cos(a2), a2 + math.pi), 40, 16, 13, ST)
    plots.add(CX, CZ, 236, 236, 0)
    # ---- the city: avenues up from the haven, squares, domed halls, streets curving about the water
    dist = lambda x, z: math.hypot(x - HX, z - HZ)                              # noqa: E731
    AV = (math.pi - 0.62, math.pi - 0.08, math.pi + 0.55, math.pi + 1.02)
    for a in AV:
        p, q = F.P(a, 96, HX, HZ), F.P(a, 520, HX, HZ)
        n = 26
        pts = [(p[0] + (q[0] - p[0]) * i / n, p[1] + (q[1] - p[1]) * i / n) for i in range(n + 1)]
        pts = [v for v in pts if city(*v, 12) and math.hypot(v[0] - CX, v[1] - CZ) > 120]
        if len(pts) > 1:
            KIT.pave(b, pts, 10, y, (0.84, 0.7, 0.5), WHITE, lift=0.7)
            plots.add((pts[0][0] + pts[-1][0]) / 2, (pts[0][1] + pts[-1][1]) / 2, 11, math.hypot(pts[-1][0] - pts[0][0], pts[-1][1] - pts[0][1]), a)
    for i, (a, r, R_) in enumerate(((AV[1], 178, 27), (AV[2], 268, 24), (AV[0], 262, 24), (AV[1], 380, 26))):
        x, z = F.P(a, r, HX, HZ)
        g = y(x, z)
        plots.add(x, z, 2 * R_, 2 * R_, 0)
        KIT.disc(b, x, g + 1.3, z, R_, (0.86, 0.72, 0.52), 16, WHITE)
        KIT.fountain_(b, x, g + 1.3, z, 6, ST, mat=WHITE)
        for k in range(8):
            t = math.tau * (k + 0.5) / 8
            KIT.stall(b, x + (R_ - 9) * math.sin(t), g + 1.3, z + (R_ - 9) * math.cos(t), t, CLOTH[(k + i) % 4], 6)
        for k in range(4):
            t = math.tau * k / 4 + 0.4
            palm(b, x + (R_ - 3) * math.sin(t), g + 1, z + (R_ - 3) * math.cos(t), rng.uniform(12, 16))
    for x, z, r, col in ((-30, -190, 19, COPPER), (-270, -250, 21, GILT), (-120, -400, 20, COPPER), (60, -330, 17, GILT), (-330, -150, 16, COPPER)):
        g = y(x, z)
        plots.add(x, z, 2 * r + 12, 2 * r + 12, 0)
        KIT.disc(b, x, g + 1.2, z, r + 8, (0.84, 0.7, 0.5), 16, WHITE)
        KIT.dome(b, x, z, g, r, 17, ST, n=14, mat=PAINT, col=col)
        for k in range(4):
            t = math.tau * (k + 0.5) / 4
            palm(b, x + (r + 6) * math.sin(t), g, z + (r + 6) * math.cos(t), rng.uniform(11, 15))
    for x, z in ((-210, -170), (30, -250), (-190, -330), (-20, -430), (-400, -260), (110, -180)):
        plots.add(x, z, 16, 16, 0)
        g = Frame(x, y(x, z), z, 0.3)
        KIT.square_tower(b, g, 10, rng.uniform(34, 46), ST, roof=False)
    ok = lambda x, z: city(x, z, 16) and math.hypot(x - CX, z - CZ) > 136 and z < -62     # noqa: E731
    r = 118
    while r < 560:
        n = max(8, int(3.3 * r / 14))
        KIT.street(b, KIT.arc(HX, HZ, r, math.pi - 1.6, math.pi + 1.6, 14), ST, plots, y, width=5, W=(11, 17.5), D=(11, 14.5), H=(6, 15), ok=ok, miss=0.05, gap=(0.0, 0.7),
                   paving=None, build=flat_house)
        r += 33.5
    for _ in range(150):
        x, z = rng.uniform(-500, 180), rng.uniform(-505, -64)
        if ok(x, z) and plots.take(x, z, 6, 6, 0):
            palm(b, x, y(x, z), z, rng.uniform(11, 16))
    # ---- the landward wall, from the strand round to the citadel's foot
    W = [(-160 + 352 * math.sin(a), -270 + 250 * math.cos(a)) for a in [math.pi + 1.98 - 3.3 * i / 13 for i in range(14)]]
    W = [w for w in W if math.hypot(w[0] - CX, w[1] - CZ) > 112]
    KIT.wall_loop(b, W[::-1], y, 17, 7, ST, tower_r=9.5, tower_h=28, ext=0.6, merlon=8, foot=9)
    for _ in range(30):
        x, z = rng.uniform(-520, 440), rng.uniform(-140, -48)
        if not city(x, z, -20) and h(x, z) > 2 and math.hypot(x - CX, z - CZ) > 175:
            palm(b, x, y(x, z), z, rng.uniform(11, 16))
    b.ao = {"reach": 24}
    return b, (1100, 1050), 190
