"""Gondor's great cities for the atlas, built with city_kit.py: Minas Tirith, Pelargir, Dol Amroth, Osgiliath in its
glory. Designs of our own from the text (cited in each docstring and in the catalog); nothing is copied from films, games
or paintings."""
import math

import city_kit as K
import make_map_free as F
from city_kit import DARK, Plots, Style, pane
from make_map_free import (B, Frame, GOLD, GRASSP, LIFT, PAINT, ROCKP, SLATE, WHITE, beam, circle, cone, cyl, fbm, field,  # noqa: F401
                           ico, mul, obox, prism, revolve, smooth)

# Gondor builds in a warm white stone, roofed in slate from silver to brown: under the map's blue sky one grey slate
# reads as navy, so the roofs vary and lean warm.
STONE_W = [(1.0, 0.95, 0.85), (0.97, 0.91, 0.8), (1.0, 0.97, 0.9), (0.93, 0.86, 0.75)]
ROOFS = [(0.78, 0.76, 0.76), (0.66, 0.64, 0.68), (0.86, 0.84, 0.84), (0.8, 0.62, 0.5), (0.7, 0.58, 0.5)]
ROOFS_LOW = [(0.8, 0.58, 0.45), (0.72, 0.54, 0.44), (0.68, 0.64, 0.66), (0.86, 0.66, 0.5)]
ROOFS_HIGH = [(0.9, 0.9, 0.94), (0.8, 0.82, 0.88), (0.74, 0.76, 0.82)]
GONDOR = dict(walls=STONE_W, roofs=ROOFS, trim=(1.0, 0.96, 0.88), pitch=(34, 44), hip=0.35, chimney=0.45, dormer=0.3)
PAVING = (0.7, 0.63, 0.53)
GRASS = (0.29, 0.325, 0.05)      # the map's own meadow, in paint (written so that leaf() lets it be)


def minas_tirith():
    """RotK V-1, V-4, V-8, VI-5: seven walled circles delved into the hill of guard, the out-thrust knee of Mindolluin, each
    wall with its gate, the gates set to and fro so that the paved way turned this way and that across the face of the
    hill and at each crossing went through an arched tunnel in the vast pier of rock whose edge was sharp as a ship's keel;
    the first wall's outer face dark and smooth like Orthanc; the pier's top level with the Citadel and crowned with a
    battlement; the seventh gate reached by a lamplit slope in the rock; within the Citadel the Court of the Fountain, its
    greensward and the withered Tree, and the White Tower glimmering like a spike of pearl and silver, its pinnacle as if
    wrought of crystals, white banners on it; the Houses of Healing with the city's one garden of trees in the sixth
    circle to the south; the closed door behind and the domes of Rath Dínen on the mountain's lap."""
    b = B(701)
    rng = b.rng
    R = [480, 414, 350, 288, 230, 176, 124]
    Y = [6 + 40 * k for k in range(7)]
    A = math.radians(150)
    GATE = [0.0, -0.62, 0.62, -0.62, 0.62, -0.62, 0.0]
    low = Style(**{**GONDOR, "roofs": ROOFS_LOW})
    mid = Style(**GONDOR)
    high = Style(**{**GONDOR, "roofs": ROOFS_HIGH, "hip": 0.5})
    BLACK = (0.3, 0.29, 0.31)
    WALL = (1.0, 0.95, 0.86)
    ROCK_C = (0.6, 0.55, 0.49)

    # ---- Mindolluin's shoulder: crags in ledges, with a level lap for the Silent Street
    LAP = (-128, -262, 172.0)

    def mtn(x, z):
        dd = -z - 0.45 * abs(x)
        h = 300 * smooth(-40, 210, dd) + 140 * smooth(200, 620, dd)
        h += 170 * math.exp(-(x / 280) ** 2) * smooth(240, 640, dd)
        h += 74 * (0.5 - abs(fbm(x, z, 170, 4, 3.0))) * smooth(0, 120, h) + 24 * fbm(x, z, 60, 3, 7.0) * smooth(0, 60, h)
        h *= smooth(440, 150, abs(x)) * smooth(-640, -440, z)
        q = (h + 14 * fbm(x, z, 90, 2, 1.0)) / 46.0
        fr = q - math.floor(q)
        h = h * 0.6 + 0.4 * 46.0 * (math.floor(q) + smooth(0.42, 0.98, fr)) if h > 20 else h
        d = math.hypot((x - LAP[0]) / 1.25, z - LAP[1])
        return h + (LAP[2] - h) * smooth(92, 58, d) - 12        # (the map's own mountain rises behind: heroes.js FRONT_ONLY)

    def buried(x, z, y):
        return mtn(x, z) > y + 3

    # ---- the pier of rock: half-width along z, wider at the foot
    KZ = [14, 120, 230, R[3], R[2], 392, R[1] - 4, R[1] + 10]
    KW = [40, 38, 34, 30, 21, 17, 10, 0]
    K0, K1 = Y[0] - 8, Y[6]

    def kw(z):
        if z <= KZ[0]:
            return KW[0]
        for (z0, w0), (z1, w1) in zip(zip(KZ, KW), zip(KZ[1:], KW[1:])):
            if z <= z1:
                return w0 + (w1 - w0) * (z - z0) / (z1 - z0)
        return 0.0

    def ks(y):
        return 1.5 - 0.55 * (y - K0) / (K1 - K0)

    def in_pier(x, z, y, m=9.0):
        return z > 14 and abs(x) < kw(z - 14) * ks(y) + m and z < KZ[-1] + 26

    # ---- terraces
    for k in range(7):
        ro, ri = R[k] - 4, (R[k + 1] if k < 6 else 0)
        n = 44
        for i in range(n):
            t0, t1 = -A + 2 * A * i / n, -A + 2 * A * (i + 1) / n
            a0, a1 = F.P(t0, ro), F.P(t1, ro)
            mx, mz = F.P((t0 + t1) / 2, (ro + ri) / 2)
            if buried(mx, mz, Y[k] + 30):
                continue
            col = mul(PAVING, 1.02 + 0.08 * rng.random() + 0.04 * k)
            q = [(a0[0], Y[k], a0[1]), (a1[0], Y[k], a1[1])]
            if ri:
                c0, c1 = F.P(t1, ri), F.P(t0, ri)
                q += [(c0[0], Y[k], c0[1]), (c1[0], Y[k], c1[1])]
            else:
                q += [(0, Y[k], 0)]
            b.face(q, WHITE, col, d=(0, 1, 0))
    # ---- the walls: living rock below, white masonry above (the first of black stone from its foot)
    st = Style(**GONDOR)
    for k in range(7):
        r = R[k]
        y0 = Y[k - 1] if k else 0
        top = Y[k] + (34 if k == 0 else 8)
        th = 16 if k == 0 else 8
        wc = BLACK if k == 0 else WALL
        n = max(12, int(2 * A * r / 27))
        pts = K.ring_pts(0, 0, r, -A, A, n)
        gw = 26 if k == 0 else 19
        for i in range(n):
            tc = -A + 2 * A * (i + 0.5) / n
            x, z = F.P(tc, r)
            if abs(tc - GATE[k]) * r < gw * 0.9 or buried(x, z, top - 6) or (k and in_pier(x, z, top, -6)):
                continue
            yr = y0 + (0 if k == 0 else 12 + 11 * fbm(x + 40 * k, z, 70, 3, 2.0) + 4)
            K.wall_run(b, pts[i], pts[i + 1], y0 if k == 0 else yr, top, th, st, wc=wc, merlon=9.0 if k else 8.0, mh=3.2, inner=Y[k],
                       base=-10 if k == 0 else yr - 4, ends=False, string=True, slits=27.0 if k else 0, ext=1.2)
        if k:                                                    # the rock of the hill, in facets, out from under the wall
            m = n * 2
            P = []
            for i in range(m + 1):
                t = -A + 2 * A * i / m
                x, z = F.P(t, r)
                yr = y0 + 16 + 11 * fbm(x + 40 * k, z, 70, 3, 2.0)
                P.append([F.P(t, r + 4.4 + a + c * fbm(x, z + 31 * a, 23, 2, 5.0 + a)) + (y0 + (yr - y0) * e,)
                          for a, c, e in ((3.6, 5.0, -0.12), (3.0, 6.0, 0.45), (0.8, 2.2, 1.0))])
            for i in range(m):
                x, z = F.P(-A + 2 * A * (i + 0.5) / m, r)
                if abs(-A + 2 * A * (i + 0.5) / m - GATE[k]) * r < gw * 0.62 or buried(x, z, y0 + 14) or in_pier(x, z, y0, -8):
                    continue
                for j in range(2):
                    q = [(P[i][j][0], P[i][j][2], P[i][j][1]), (P[i + 1][j][0], P[i + 1][j][2], P[i + 1][j][1]),
                         (P[i + 1][j + 1][0], P[i + 1][j + 1][2], P[i + 1][j + 1][1]), (P[i][j + 1][0], P[i][j + 1][2], P[i][j + 1][1])]
                    s = (i + j) % 2
                    for tri in ((q[0], q[1], q[2 + s]), (q[s], q[2], q[3])):
                        b.face(tri, ROCKP, mul(ROCK_C, rng.uniform(0.84, 1.1)), away=(0, tri[0][1], 0))
        # towers on the wall
        sp = 118 if k == 0 else 124
        cnt = max(2, int(2 * A * r / sp))
        for i in range(cnt + 1):
            t = -A + 2 * A * i / cnt
            x, z = F.P(t, r + (3 if k else 5))
            if abs(t - GATE[k]) * r < 42 or buried(x, z, top + 2) or (k and in_pier(x, z, y0, 14)):
                continue
            tr = 11 if k == 0 else 8 - 0.25 * k
            roof = None if k == 0 or (i + k) % 3 == 0 else rng.choice(ROOFS_LOW if k < 3 else ROOFS_HIGH)
            K.round_tower(b, x, z, tr, y0, top - y0 + (8 if k == 0 else 7), st, roof=roof, n=8 if k else 10, wc=wc, slits=1 if k else 2, foot=16 if k else 10)
        gx, gz = F.P(GATE[k], r + 1)
        gf = Frame(gx, y0, gz, GATE[k])
        if k == 0:
            K.gatehouse(b, gf, 66, 40, st, depth=26, tower_r=14, roof=None, arch_w=17, wc=(0.42, 0.4, 0.4), drapes=(0.92, 0.9, 0.86), arch_h=26,
                        door=(0.2, 0.17, 0.14))
        elif k < 6:
            K.gatehouse(b, gf, 40, 40, st, depth=15, tower_r=8, roof=rng.choice(ROOFS_HIGH), arch_w=11, wc=WALL, arch_h=19, n=8)
    # ---- the pier, its sides broken in facets, a battlement on its crest
    lv = 9

    def outline(j):
        y = K0 + (K1 - K0) * j / lv
        s = ks(y)
        tip = KZ[-1] + 26 * (1 - j / lv)
        Z = [14, 60, 105, 150, 195, 240, 285, 325, 362, 395, R[1] - 8]
        half = []
        for i, z in enumerate(Z):
            w = kw(z) * s * (1 + 0.16 * math.sin(j * 2.9 + i * 1.7) * (0 if j == lv else 1)) + (0 if j == lv else 3.0 * math.sin(j * 5.1 + i * 3.7))
            half.append((max(2.0, w), z + (tip - KZ[-1]) * (i / (len(Z) - 1)) ** 3 + (0 if j == lv else 5 * math.sin(i * 2.2 + j * 4.3))))
        return [(-w, y, z) for w, z in half] + [(0.0, y, tip)] + [(w, y, z) for w, z in half[::-1]]
    O = [outline(j) for j in range(lv + 1)]
    for j in range(lv):
        for i in range(len(O[0]) - 1):
            q = [O[j][i], O[j][i + 1], O[j + 1][i + 1], O[j + 1][i]]
            s = (i + j) % 2
            for tri in ((q[0], q[1], q[2 + s]), (q[s], q[2], q[3])):
                cx = sum(p[0] for p in tri) / 3
                b.face(tri, ROCKP, mul(ROCK_C, (0.88 + 0.12 * math.sin(j * 1.9 + 0.6 * math.sin(i))) * rng.uniform(0.92, 1.08)), away=(cx * 0.2, tri[0][1] - 20, 180))
    top = O[lv]
    m = len(top)
    for i in range(m // 2):
        b.face([top[i], top[i + 1], top[m - 2 - i], top[m - 1 - i]] if i < m // 2 - 1 else [top[i], top[i + 1], top[m - 1 - i]], WHITE, (0.86, 0.79, 0.67), d=(0, 1, 0))
    for i in range(m // 2 - 1):                               # (its pavement clear of the parapets' shade)
        q = [(x * 0.74, y + 0.3, z) for x, y, z in (top[i], top[i + 1], top[m - 2 - i], top[m - 1 - i])]
        b.face(q, WHITE, (0.96, 0.89, 0.76), d=(0, 1, 0))
    crest = [(x * 0.93, z - 1.5) for x, _y, z in top]
    for i in range(m - 1):
        K.wall_run(b, crest[i], crest[i + 1], K1, K1 + 4.5, 2.6, st, wc=WALL, merlon=8, mh=2.6, base=K1 - 2, ends=False, string=False, ext=0.4)
    # the tunnels where the way crosses the pier, a lamp over each mouth
    for k in range(1, 6):
        zr = R[k + 1] + 31
        for s in (-1, 1):
            x = s * (kw(zr) * ks(Y[k] + 6) + 3.5)
            f = Frame(x, Y[k], zr, s * math.pi / 2)
            obox(b, f, -8.5, 8.5, -2, 15, -8, 1.2, WHITE, WALL)
            pane(b, lambda ss, y, o: f(ss, y, 1.2 + o), 0, 0, 10, 12.5, "arch", 0.3, DARK)
            obox(b, f, -0.8, 0.8, 15, 17, 0, 1.4, PAINT, K.F.ao_bake.PANE)
    # ---- the streets of the six lower circles: a row against the wall behind, a lower one along the parapet
    plots = Plots()
    garden = (-math.radians(128), -math.radians(82))             # the Houses of Healing, south in the sixth circle
    for k in range(6):
        S = low if k < 2 else mid if k < 4 else high
        rs = R[k + 1] + (32 if k else 34)
        n = int(2 * A * rs / 24)
        way = K.ring_pts(0, 0, rs, -A + 0.04, A - 0.04, n)

        def ok(x, z, k=k):
            t = math.atan2(x, z)
            r_ = math.hypot(x, z)
            if k == 5 and garden[0] < t < garden[1]:
                return False
            if in_pier(x, z, Y[k], 12) or (k == 0 and abs(x) < 34 and z < R[1] + 40):
                return False
            if any(abs(t - g) * r_ < 19 for g in (GATE[k], GATE[k + 1])):
                return False
            return not buried(x, z, Y[k] + 5)
        K.street(b, way, S, plots, lambda x, z, k=k: Y[k], width=9, W=(16, 26), D=(13, 15), H=(15, 27), sides=(-1,), ok=ok, gap=(0, 1.0), miss=0.05,
                 paving=None, build=lambda bb, f, w, d, h, SS: K.house(bb, f, w, d, h, SS, wins=(True, False, False, False), every=0.85))
        o = R[k] - (8 if k == 0 else 4) - 3 - 6.5
        lane = K.ring_pts(0, 0, o - 6.8 - 3.5, -A + 0.04, A - 0.04, n)
        K.street(b, lane, S, plots, lambda x, z, k=k: Y[k], width=6, W=(15, 25), D=(11.5, 13.5), H=(8, 14), sides=(1,), ok=ok, gap=(0.5, 4), miss=0.1,
                 paving=None, build=lambda bb, f, w, d, h, SS: K.house(bb, f, w, d, h, SS, wins=(True, True, False, False), every=0.75))
        for i in range(len(way) - 1):                             # the paved way itself, paler
            x, z = (way[i][0] + way[i + 1][0]) / 2, (way[i][1] + way[i + 1][1]) / 2
            t = math.atan2(x, z)
            lo, hi = sorted((GATE[k], GATE[k + 1]))
            if lo - 0.03 < t < hi + 0.03 and not (k and in_pier(x, z, Y[k], 4)):
                K.pave(b, [way[i], way[i + 1]], 9, lambda x, z, k=k: Y[k], (0.92, 0.84, 0.7), WHITE, lift=0.4)
    # Rath Celerdain, the Lampwrights' Street, up from the Great Gate; the Old Guesthouse, and halls among the houses
    for s in (-1, 1):
        for j in range(3):
            obox(b, Frame(s * 13, Y[0], R[0] - 24 - 13 * j, 0), -0.5, 0.5, 0, 7, -0.5, 0.5, PAINT, (0.2, 0.18, 0.16))
            obox(b, Frame(s * 13, Y[0] + 7, R[0] - 24 - 13 * j, 0), -1.1, 1.1, 0, 2, -1.1, 1.1, PAINT, K.F.ao_bake.PANE)
    # the Houses of Healing: long low houses about the city's one garden of trees
    for t in (garden[0] + 0.12, garden[1] - 0.12):
        x, z = F.P(t, 150)
        K.house(b, Frame(x, Y[5], z, t + math.pi / 2), 40, 13, 11, high, hipped=True, chim=True)
    for i in range(6):
        t = garden[0] + 0.2 + (garden[1] - garden[0] - 0.4) * (i + 0.5) / 6
        q = [F.P(t - 0.047, 137), F.P(t + 0.047, 137), F.P(t + 0.047, 168), F.P(t - 0.047, 168)]
        b.face([(x, Y[5] + 0.5, z) for x, z in q], PAINT, K.LAWN, d=(0, 1, 0))
        for rr in (144, 160):
            x, z = F.P(t + rng.uniform(-0.03, 0.03), rr)
            K.green(b, x, Y[5], z, rng.uniform(13, 18), rng.uniform(5.5, 7.5))
    # ---- the Citadel
    yc = Y[6]
    WT = (1.0, 0.985, 0.95)
    # the seventh gate: at the root of the pier, out of the rock's slope
    K.gatehouse(b, Frame(0, yc, 112, 0), 30, 18, st, depth=10, tower_r=6, roof=ROOFS_HIGH[0], arch_w=9, wc=WT, arch_h=12, n=8)
    K.pave(b, [(0, 108), (0, 74)], 12, lambda x, z: yc, (0.95, 0.88, 0.76), WHITE)
    K.disc(b, 0, yc + 0.35, 42, 34, (0.95, 0.88, 0.76), 24, WHITE)
    K.disc(b, 0, yc + 0.6, 42, 25, K.LAWN, 20)                    # the greensward of the Court
    K.fountain_(b, 0, yc + 0.5, 42, 9, col=(1.0, 0.97, 0.9), mat=WHITE)
    tx, tz = 0, 54                                                # the withered Tree, drooping over the pool
    F.bole(b, (tx, yc, tz), (tx + 0.6, yc + 8, tz - 1), 1.3, 0.8, PAINT, (0.86, 0.84, 0.8), 6)
    for i in range(7):
        a = math.tau * i / 7
        e = (tx + 0.6 + 6 * math.sin(a), yc + 11.5 + 2.5 * (i % 2), tz - 1 + 6 * math.cos(a))
        F.bole(b, (tx + 0.6, yc + 7.4, tz - 1), e, 0.5, 0.25, PAINT, (0.86, 0.84, 0.8), 4)
        F.bole(b, e, (e[0] + 2.2 * math.sin(a), e[1] - 2.6, e[2] + 2.2 * math.cos(a)), 0.25, 0.1, PAINT, (0.86, 0.84, 0.8), 3)
    hi_roof = (0.88, 0.89, 0.94)
    # the Tower Hall before the Tower, its doors toward the Court; Merethrond, the King's House and the guards' lodgings
    K.hall(b, Frame(0, yc, -22, 0), 30, 56, 26, high, aisle=9, wc=WT, rc=hi_roof, pitch=50, bays=6)
    K.hall(b, Frame(72, yc, 2, -math.pi / 2), 24, 46, 21, high, wc=WT, rc=ROOFS_HIGH[1], pitch=48, lantern=True)
    K.court_house(b, Frame(-70, yc, -4, math.pi / 2), 50, 44, 18, high, wing=11, wc=WT, rc=ROOFS_HIGH[1], tower=True)
    K.court_house(b, Frame(66, yc, 62, -2.4), 34, 30, 13, high, wing=9, garden=False)
    K.court_house(b, Frame(-64, yc, 64, 2.4), 34, 30, 13, high, wing=9, garden=False)
    K.house(b, Frame(66, yc, -48, -0.9), 32, 14, 15, high, hipped=True)
    K.house(b, Frame(-66, yc, -52, 0.9), 32, 14, 15, high, hipped=True)
    # the White Tower: a tapering shaft with four slim ribs, galleries, and the crystal pinnacle
    zt, TH = -72, 118
    n = 12
    prof = [(19, -6), (17.5, 6), (15.2, TH * 0.46), (17.4, TH * 0.48), (17.4, TH * 0.505), (14.2, TH * 0.51), (12.6, TH * 0.94), (17.0, TH), (17.0, TH + 4)]
    for (r0, h0), (r1, h1) in zip(prof[:-1], prof[1:]):
        P0, P1 = circle(0, zt, r0, n, math.pi / n), circle(0, zt, r1, n, math.pi / n)
        for i in range(n):
            j = (i + 1) % n
            b.face([(P0[i][0], yc + h0, P0[i][1]), (P0[j][0], yc + h0, P0[j][1]), (P1[j][0], yc + h1, P1[j][1]), (P1[i][0], yc + h1, P1[i][1])], WHITE, WT,
                   away=(0, yc + (h0 + h1) / 2, zt))
    b.face([(x, yc + TH + 4, z) for x, z in circle(0, zt, 17, n, math.pi / n)], WHITE, mul(WT, 0.92), d=(0, 1, 0))
    K.merlons(b, 0, zt, 17, yc + TH + 4, 24, 3.6, WHITE, WT)
    for i in range(4):
        a = math.pi / 4 + i * math.pi / 2
        x, z = 17 * math.sin(a), zt + 17 * math.cos(a)
        cyl(b, x, z, 3.2, yc - 5, yc + TH * 0.62, 6, WHITE, mul(WT, 0.98), top=False)
        K.spire(b, x, z, 3.6, yc + TH * 0.62, 17, 6, PAINT, (0.86, 0.87, 0.9))
        x, z = 14.6 * math.sin(a), zt + 14.6 * math.cos(a)
        cyl(b, x, z, 2.6, yc + TH * 0.86, yc + TH + 14, 6, WHITE, WT, top=False)
        K.spire(b, x, z, 3.0, yc + TH + 14, 15, 6, PAINT, (0.88, 0.89, 0.92))
    for lev, rr in ((0.12, 17.1), (0.28, 16.4), (0.6, 13.9), (0.76, 13.3)):
        for i in range(n):
            th = math.tau * i / n
            if i % 3 == 0 or lev > 0.5:
                fr = Frame(rr * 0.968 * math.sin(th), yc + TH * lev, zt + rr * 0.968 * math.cos(th), th)
                pane(b, lambda s, y, o: fr(s, y, o), 0, 0, 2.4, 9, "arch", 0.35)
    cyl(b, 0, zt, 9.5, yc + TH + 4, yc + TH + 24, 10, WHITE, WT, top=False)
    for i in range(10):
        th = math.tau * i / 10
        fr = Frame(9.5 * 0.951 * math.sin(th), yc + TH + 7, zt + 9.5 * 0.951 * math.cos(th), th)
        if i % 2 == 0:
            pane(b, lambda s, y, o: fr(s, y, o), 0, 0, 3, 13, "arch", 0.3)
    K.spire(b, 0, zt, 11, yc + TH + 24, 52, 10, PAINT, (0.9, 0.93, 0.97), finial=(0.9, 0.9, 0.92))
    K.banner(b, 0, yc + TH + 76, zt, 17, (0.97, 0.965, 0.95), L=19, W=8, yaw=1.2)
    for s in (-1, 1):
        K.banner(b, s * 6, yc + 17, 116, 14, (0.95, 0.94, 0.92), L=10, W=4.5, yaw=1.2)
    # ---- Rath Dínen on the mountain's lap: a winding way with pale domes and the great domed House of the Kings
    lx, lz, ly = LAP[0], LAP[1], LAP[2] - 12 + LIFT
    way = [(lx + 72, lz + 26), (lx + 40, lz + 10), (lx + 6, lz + 14), (lx - 30, lz + 2), (lx - 60, lz + 8)]
    K.pave(b, way, 8, lambda x, z: ly, (0.8, 0.75, 0.66), lift=0.6)
    tomb = Style(**{**GONDOR, "roofs": [(0.86, 0.84, 0.8)]})
    pale = (0.88, 0.86, 0.82)
    K.dome(b, lx - 2, lz - 22, ly, 17, 15, tomb, n=14, mat=WHITE, col=pale, wc=WALL)
    for (x, z, r) in ((lx + 38, lz - 14, 8.5), (lx + 58, lz + 2, 7), (lx - 42, lz - 20, 9.5), (lx + 20, lz + 30, 7.5), (lx - 16, lz + 30, 7), (lx - 50, lz + 26, 7.5)):
        K.dome(b, x, z, ly, r, 7, tomb, n=10, mat=WHITE, col=pale, wc=WALL, wins=False, lantern=False)
    for x, z in ((lx + 66, lz + 34), (lx + 80, lz + 18), (lx + 24, lz + 4), (lx - 14, lz + 1), (lx + 48, lz + 22)):
        K.statue(b, x, ly, z, 12, yaw=rng.uniform(0, 6), col=(0.8, 0.77, 0.7), mat=WHITE)

    # ---- the mountain
    def mpaint(x, z, y, nrm):
        if y > 540 and nrm.y > 0.5:
            return PAINT, (1.0, 0.995, 0.985)
        if nrm.y > 0.55 and math.hypot((x - LAP[0]) / 1.25, z - LAP[1]) < 66:
            return ROCKP, (0.78, 0.71, 0.6)
        if nrm.y > 0.66:
            return PAINT, mul(GRASS, 0.85 + 0.2 * fbm(x, z, 50))
        k = 0.74 + 0.3 * nrm.y + 0.12 * fbm(x, z, 90, 2, 4.0)
        return ROCKP, (0.6 * k, 0.56 * k, 0.52 * k)
    field(b, -450, 450, -640, -24, 42, 30, mtn, mpaint, skirt=None, keep=lambda x, z: mtn(x, z) > -4, jitter=0.4)
    b.ao = {"reach": 34, "strength": 0.85}
    return b, (1120, 980), 640


def pelargir():
    """RotK V-9; UT; App. A: Pelargir, the great haven of Gondor above the mouths of Anduin, founded by the Númenóreans
    and the city of the Ship-kings: a walled town spread like a fan behind its long quays on the river, avenues running
    down to the water, the kings' domed hall and a tall sea-tower on its square, store-houses, cranes and piers, and the
    great ships at the quays. The river lies along +Z."""
    b = B(711)
    rng = b.rng
    st = Style(**{**GONDOR, "roofs": [(0.86, 0.6, 0.45), (0.78, 0.54, 0.42), (0.7, 0.62, 0.6), (0.9, 0.68, 0.5), (0.66, 0.64, 0.68)]})
    Y0 = 3.2
    y = lambda x, z: Y0                                                       # noqa: E731
    cz, QZ, R1 = 34.0, 46.0, 262.0
    H = math.pi / 2
    rim = K.ring_pts(0, cz, R1, H, H + math.pi, 14)                            # (the landward half, from +X round by -Z)
    K.plate(b, [(R1, QZ)] + rim + [(-R1, QZ)], Y0, WHITE, PAVING, skirt=-9)
    # the walls, the landward gates on three avenues
    gates = (math.pi, math.pi + 0.785, math.pi - 0.785)
    pts = K.ring_pts(0, cz, R1, H + 0.02, H + math.pi - 0.02, 16)
    gi = {7: None, 8: None}
    K.wall_loop(b, pts, y, 15, 6, st, tower_r=8.5, tower_h=25, roof=ROOFS_LOW, ext=0.8)
    for a in gates:
        x, z = F.P(a, R1 + 1, 0, cz)
        big = a == math.pi
        K.gatehouse(b, Frame(x, Y0, z, a), 46 if big else 34, 26 if big else 21, st, depth=16, tower_r=9.5 if big else 7, roof=ROOFS_LOW[0], arch_w=11 if big else 8,
                    drapes=(0.12, 0.2, 0.42) if big else None)
    for s in (-1, 1):                                                          # the walls' ends on the river
        K.round_tower(b, s * (R1 + 2), QZ - 6, 13, -4, 42, st, roof=None, n=12)
    # ---- the square of the Kings half-way down the great avenue
    plots = Plots()
    sq = -72.0
    plots.add(0, sq, 96, 84, 0)
    K.disc(b, 0, Y0 + 0.5, sq, 34, (0.95, 0.87, 0.74), 20, WHITE)
    K.fountain_(b, 0, Y0 + 0.5, sq + 18, 7, mat=WHITE)
    K.dome(b, -30, sq - 12, Y0, 17, 20, st, n=14, col=(0.66, 0.86, 0.8), mat=PAINT)
    K.colonnade(b, Frame(-30, Y0, sq + 8, 0), 26, 12, 6, back=(1, 1, 1), deep=4)
    K.hall(b, Frame(30, Y0, sq - 8, 0), 20, 40, 17, st, lantern=True, rc=ROOFS_LOW[0])
    top = K.round_tower(b, 0, sq - 32, 10.5, Y0, 78, st, roof=(0.84, 0.86, 0.9), n=12, slits=6, top_h=30)
    K.banner(b, 0, top + 1, sq - 32, 12, (0.12, 0.2, 0.42), L=14, W=6)
    K.statue(b, 0, Y0 + 0.5, sq + 36, 17, 0, mat=WHITE, col=(0.95, 0.9, 0.8))
    for a, r in ((math.pi - 0.4, 166), (math.pi + 0.4, 166), (math.pi - 1.15, 126), (math.pi + 1.15, 126)):    # courts of the great captains
        x, z = F.P(a, r, 0, cz)
        plots.add(x, z, 46, 42, a)
        K.court_house(b, Frame(x, Y0, z, a + math.pi), 42, 38, 15, st, wing=11, fountain=True)
    # ---- streets along arcs, avenues down to the quays
    rad = [math.pi + d for d in (-0.785, 0, 0.785)]
    K.fan(b, st, plots, 0, cz, (66, 106, 146, 186, 224), rad, 40, R1 - 6, y, H + 0.06, H + math.pi - 0.06, W=(13, 20), D=(12, 15), H=(9, 17), paving=(0.86, 0.78, 0.65), mat=WHITE,
          ok=lambda x, z: z < QZ - 42 and math.hypot(x, z - cz) < R1 - 14)
    # ---- the quays: store-houses, cranes, wares, piers and ships
    obox(b, Frame(0, 0, QZ + 6, 0), -R1 - 14, R1 + 14, -9, Y0 + 1.2, -8, 8, WHITE, (0.86, 0.79, 0.67))
    for i in range(11):
        x = -R1 + 40 + i * (2 * R1 - 80) / 10
        if abs(x) < 14:
            continue
        K.house(b, Frame(x, Y0, QZ - 24, 0), 30, 17, rng.uniform(9, 12), st, gable_front=False, hipped=False, chim=False, every=0.8)
        if i % 2 == 0:
            K.crane(b, x + 17, Y0 + 1.2, QZ + 6, 0)
        K.cargo(b, x - 8, Y0 + 1.2, QZ + 4, 7, 4)
    for k, x in enumerate((-205, -118, -36, 52, 134, 214)):
        obox(b, Frame(x, 0, QZ + 40, 0), -5, 5, -9, Y0, -28, 28, WHITE, (0.8, 0.73, 0.62))
        K.cargo(b, x, Y0, QZ + 40, 4, 3.5)
        s = 1 if k % 2 else -1
        K.tall_ship(b, x + s * 15, 1.0, QZ + 42, 0.0 if k % 3 else math.pi, 46, stripe=[(0.12, 0.2, 0.42), (0.62, 0.16, 0.12), None][k % 3], furled=k % 2 == 0, mat=WHITE)
    K.statue(b, 0, Y0 + 1, QZ + 4, 26, 0, mat=WHITE, col=(0.95, 0.9, 0.8), plinth=0.42)      # a Ship-king looking down the river
    for _ in range(60):
        a, r = rng.uniform(H + 0.1, H + math.pi - 0.1), rng.uniform(60, R1 - 16)
        x, z = F.P(a, r, 0, cz)
        if plots.take(x, z, 7, 7, 0):
            (K.green if rng.random() < 0.6 else K.cypress)(b, x, Y0, z, rng.uniform(11, 17))
    return b, (560, 400), 110


def dol_amroth():
    """RotK V-1, V-9; UT: Dol Amroth, the castle of the Princes upon its promontory over the Bay of Belfalas: a white
    keep and the tall sea-ward tower whose bell was rung for ships, ringed walls stepping down the headland, the town of
    the Prince's folk along the road behind, swan-ships in the haven under the cliff."""
    b = B(710)
    rng = b.rng

    def ground(x, z):
        t = smooth(-200, 320, z)
        width = 150 - 60 * t + 22 * fbm(x * 0.3, z, 70, 3, 4.0) + 14 * math.sin(z / 31.0) + 8 * math.sin(z / 13.0)
        width = max(width, 30.0)
        tip = 300 + 22 * fbm(x, 0, 60, 2, 7.0)
        w = width * math.sqrt(max(0.0, 1 - (max(0.0, z - (tip - width)) / width) ** 2))
        fall = 34 + 170 * smooth(80, -160, z)
        land = smooth(w + 8, w + 8 - fall, abs(x)) if w > 0 else 0.0
        top = 46 + 24 * smooth(-120, 120, z) + 5 * fbm(x, z, 60, 2, 5.0) * smooth(90, 20, z)
        d = math.hypot(x / 0.86, z - 165)
        top += (72 - top) * smooth(112, 84, d)                                  # the castle's levelled crown
        gully = 9 * (1 - abs(fbm(x, z, 24, 2, 9.0))) * (1 - land) * smooth(0.0, 0.4, land + 0.2)
        y = (top * land - gully) * smooth(-260, -20, z) ** 0.8
        return y - 10 * (1 - land) - 2

    def paint(x, z, y, nrm):
        if nrm.y < 0.74:
            k = 0.72 + 0.3 * nrm.y + 0.14 * math.sin(y / 5.0 + 2 * fbm(x, z, 40))
            return PAINT, mul((0.38, 0.345, 0.29), k)
        return PAINT, mul(GRASS, 0.9 + 0.12 * fbm(x, z, 40))
    field(b, -260, 260, -260, 360, 56, 66, ground, paint, keep=lambda x, z: ground(x, z) > -9.5, jitter=0.3)
    sea = [(0.74, 0.86, 0.9), (0.66, 0.78, 0.84), (0.82, 0.88, 0.9)]
    st = Style(**{**GONDOR, "roofs": sea, "hip": 0.4})
    town = Style(**{**GONDOR, "roofs": [(0.86, 0.62, 0.48), (0.78, 0.8, 0.84), (0.72, 0.6, 0.54), (0.7, 0.8, 0.84)]})
    BLUE = (0.07, 0.16, 0.42)
    cz, Y = 165, 70.8
    y = lambda x, z: ground(x, z) + LIFT                                        # noqa: E731
    # the outer ward: walls on the cliff's edge
    a0 = math.pi + 0.2
    outer = [(F.P(a0 + (math.tau - 0.4) * i / 10, 1.0)) for i in range(11)]
    outer = [(x * 78, cz + z * 92) for x, z in outer]
    K.plate(b, [(x * 0.99, cz + (z - cz) * 0.99) for x, z in outer], Y + 0.4, WHITE, PAVING, skirt=Y - 12)
    K.wall_loop(b, outer, lambda x, z: Y, 12, 5, st, tower_r=8, tower_h=24, roof=sea, ext=0.8, foot=26)
    K.gatehouse(b, Frame(0, Y, cz - 91, math.pi), 36, 21, st, depth=16, tower_r=8, roof=sea[0], arch_w=9, drapes=BLUE, base=-14)
    # the inner ward on its terrace, the keep and the Prince's hall
    f = Frame(0, Y, cz + 8, 0)
    obox(b, f, -40, 40, -4, 9, -34, 40, WHITE, (0.98, 0.92, 0.81))
    for s in (-1, 1):
        for w in (-34, 40):
            K.round_tower(b, s * 40, cz + 8 + w, 7, Y, 34, st, roof=sea[1], n=10)
    K.wall_run(b, (40, cz + 48), (-40, cz + 48), Y + 9, Y + 15, 3, st, merlon=6, base=Y + 8)
    K.wall_run(b, (-40, cz + 48), (-40, cz - 26), Y + 9, Y + 15, 3, st, merlon=6, base=Y + 8)
    K.wall_run(b, (40, cz - 26), (40, cz + 48), Y + 9, Y + 15, 3, st, merlon=6, base=Y + 8)
    k = Frame(-9, Y + 9, cz + 4, 0)
    K.square_tower(b, k, 34, 40, st, rc=sea[1], pitch=44, D=30)
    for s in (-1, 1):
        for w in (-15, 15):
            p = k(s * 17, 0, w)
            K.round_tower(b, p.x, p.z, 4.6, Y + 9, 50, st, roof=sea[0], n=8, slits=3)
    K.hall(b, Frame(25, Y + 9, cz + 8, 0), 18, 40, 16, st, rc=sea[2], lantern=True, bays=4)
    t = K.round_tower(b, -8, cz + 38, 10, Y + 4, 104, st, roof=(0.92, 0.94, 0.96), n=12, slits=7, top_h=30)
    fr = Frame(-8, Y + 4 + 96, cz + 38, 0)
    K.banner(b, -8, t, cz + 38, 14, BLUE, L=17, W=7.5, yaw=1.0)
    K.banner(b, -9, Y + 76, cz + 4, 12, BLUE, L=11, W=5, yaw=1.2)
    K.fountain_(b, 14, Y + 0.4, cz - 52, 6, mat=WHITE)
    plots = Plots()
    plots.add(0, cz + 8, 92, 84, 0)
    plots.add(0, cz - 60, 14, 70, 0)
    ward = [(x * 0.74, cz + (z - cz) * 0.76) for x, z in outer]
    K.street(b, ward, st, plots, lambda x, z: Y + 0.4, width=5, W=(12, 17), D=(9, 11), H=(8, 12), sides=(1,), miss=0.12, paving=None)
    # the town along the road behind
    road = [(0, cz - 96), (7, cz - 122), (-7, cz - 152), (9, cz - 186), (-3, cz - 222), (6, cz - 260), (0, cz - 330)]
    lanes = [[(-70, 34), (-34, 26), (0, 30), (36, 24), (74, 32)], [(-84, -28), (-40, -36), (4, -30), (46, -38), (86, -30)], [(-80, -92), (-36, -98), (6, -90), (50, -98), (88, -92)]]
    plots.add(0, 40, 13, 60, 0)
    ok = lambda x, z: ground(x, z) > 25 and z < 58 and ground(x, z) - ground(x * 1.12, z) < 7    # noqa: E731
    K.street(b, road, town, plots, y, width=8, W=(11, 16), D=(10, 13), H=(7, 12), ok=ok, paving=(0.66, 0.58, 0.46), miss=0.05)
    for ln in lanes:
        K.street(b, ln, town, plots, y, width=6, W=(11, 16), D=(10, 13), H=(7, 11), ok=ok, paving=(0.62, 0.55, 0.44), miss=0.04)
    # the haven at the point: a mole, a lamp-tower, swan-ships
    WC = (0.92, 0.86, 0.75)
    obox(b, Frame(-96, -10, 262, 0.35), -7, 7, 0, 12.5, -40, 40, WHITE, WC)
    obox(b, Frame(-150, -10, 318, 1.2), -7, 7, 0, 12.5, -46, 46, WHITE, WC)
    K.round_tower(b, -196, 334, 8, 0, 26, st, roof=sea[0], n=10)
    for x, z, yaw in ((-128, 252, 0.35), (-150, 284, 0.5), (-108, 306, 0.9)):
        F.ship(b, x, 0, z, yaw, 34, swan=True)
    for _ in range(46):
        x, z = rng.uniform(-120, 120), rng.uniform(-250, 60)
        if ground(x, z) > 24 and plots.take(x, z, 9, 9, 0):
            F.tree(b, x, y(x, z), z, rng.uniform(11, 16), rng.uniform(4, 6), rng.choice(F.GREENS), kind=rng.choice(["round", "round", "cone"]))
    return b, (520, 620), 200


def osgiliath(K=K, ruined=False):
    """App. A I(iv); 'Of the Rings of Power'; RotK V-4: Osgiliath, the Citadel of the Stars, chief city of Gondor in its days
    of power, on both banks of the Great River, before the Kin-strife burned it (TA 1437): the great bridge 'upon which there
    were towers and houses of stone wonderful to behold', quays where tall ships came up out of the sea, walled quarters of
    close streets, domes and gardens, and the Dome of Stars where the palantír was kept. River along Z. `K`: city_kit, or ruins_kit for the ruin it
    became, its great bridge broken (RotK V-1, V-4), wild things grown up in its streets."""
    b = (K.RuinB if ruined else B)(1214)
    rng = b.rng
    st = Style(**{**GONDOR, "roofs": ROOFS + [(0.84, 0.62, 0.48)]})
    Y0 = 1.6
    y = lambda x, z: Y0                                                       # noqa: E731
    COPPER, STARS = (0.42, 0.68, 0.6), (0.13, 0.19, 0.42)
    if not ruined:                                                           # (the ruin lies on the map's own river)
        b.face([(-118, 0.3, -420), (118, 0.3, -420), (118, 0.3, 420), (-118, 0.3, 420)], PAINT, (0.22, 0.42, 0.6), d=(0, 1, 0))
    for s in (-1, 1):
        o = [(s * 118, -388), (s * 380, -404), (s * 560, -330), (s * 648, -130), (s * 648, 130), (s * 560, 330), (s * 380, 404), (s * 118, 388)]
        K.plate(b, o, Y0, WHITE, PAVING, skirt=-9, cells=40)
        w = o if s < 0 else o[::-1]
        loop = []
        for p, q in zip(w[:-1], w[1:]):                                          # a tower half-way along every side
            loop += [p, ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)]
        loop = loop[1:] if ruined and s < 0 else loop                            # (the map's river bends over the north-western end)
        K.wall_loop(b, loop + [w[-1]], y, 17, 7, st, tower_r=9.5, tower_h=28, roof=ROOFS, ext=0.6, merlon=9)
        K.gatehouse(b, Frame(s * 650, Y0, 0, s * math.pi / 2), 52, 29, st, depth=18, tower_r=11, roof=ROOFS_HIGH[0], arch_w=13, drapes=(0.93, 0.91, 0.86))
        if not ruined:
            obox(b, Frame(s * 122, 0, 0, 0), -8, 8, -9, Y0 + 1.6, -386, 386, WHITE, (0.88, 0.81, 0.69))       # the quays
        else:                                                                # (broken, and only by the bridge: the map's river bends away)
            for k in range(-8, 9):
                if k not in (-5, 3, 6) and not (s < 0 and k < -5):
                    obox(b, Frame(s * 122, 0, k * 20, 0.02 * (k % 3 - 1)), -8, 8, -9, Y0 + 0.6 + 0.5 * (k % 3), -9.6, 9.6, WHITE, (0.88, 0.81, 0.69))
        plots = Plots()
        plots.add(s * 390, 0, 560, 34, 0)
        K.pave(b, [(s * 128, 0), (s * 640, 0)], 24, y, (0.96, 0.88, 0.75), WHITE, step=22)
        for row in (-16, 16):
            K.colonnade(b, Frame(s * 262, Y0, row, 0), 210, 15, 15, col=(1.0, 0.97, 0.9), r=1.7, beam_h=2.4)
        # squares and great houses
        def landmark(x, z, R):
            plots.add(x, z, 2 * R, 2 * R, 0)
            K.disc(b, x, Y0 + 0.35, z, R * 1.05, (0.96, 0.88, 0.75), 20, WHITE)
        for (x, z, r, col) in ((330, -190, 26, COPPER), (470, 170, 24, ROOFS_HIGH[0])) if s > 0 else ((300, 190, 27, COPPER), (480, -170, 25, ROOFS_HIGH[0]), (210, -120, 19, COPPER)):
            landmark(s * x, z, r + 14)
            K.dome(b, s * x, z, Y0, r, 24, st, n=16, mat=PAINT if col is COPPER else SLATE, col=col)
            for a in range(4):
                q = F.P(a * math.pi / 2 + 0.785, r + 9, s * x, z)
                K.green(b, q[0], Y0, q[1], 13)
        for (x, z) in ((240, -260), (560, -60), (400, 300)):
            landmark(s * x, z, 14)
            K.round_tower(b, s * x, z, 10, Y0, rng.uniform(58, 80), st, roof=rng.choice(ROOFS_HIGH), n=12, slits=5, top_h=32)
        for (x, z, ya) in ((200, 250, 0), (540, 90, 1.57), (420, -300, 0), (380, 90, 0)):
            if plots.take(s * x, z, 48, 44, ya):
                K.court_house(b, Frame(s * x, Y0, z, ya), 44, 40, 15, st, wing=11, fountain=True)
        if s > 0:
            landmark(222, 74, 58)
        for z in (-340, -285, -230, -175, -120, -62, 62, 120, 175, 230, 285, 340):
            L = 610 - max(0, abs(z) - 130) * 0.42
            K.street(b, [(s * 146, z), (s * (146 + L) / 2, z + rng.uniform(-6, 6)), (s * L, z)], st, plots, y, width=8, W=(15, 24), D=(13, 17), H=(9, 19), miss=0.07,
                     paving=(0.88, 0.8, 0.67) if False else None, every=0.7, back_wins=False, ok=lambda x, zz: abs(x) > 140)
        for x in (190, 300, 420, 530):
            e = 380 - max(0, x - 370) * 0.5
            K.pave(b, [(s * x, -e), (s * x, e)], 7, y, (0.88, 0.8, 0.67), WHITE, step=30)
        for _ in range(70):
            x, z = s * rng.uniform(140, 620), rng.uniform(-370, 370)
            if abs(x) < 610 - max(0, abs(z) - 130) * 0.42 and plots.take(x, z, 8, 8, 0):
                (K.green if rng.random() < 0.6 else K.cypress)(b, x, Y0, z, rng.uniform(12, 18))
        for i, z in enumerate((-300, -210, -110, 110, 200, 300)):
            K.crane(b, s * 124, Y0 + 1.6, z + 20, -s * math.pi / 2)
            K.cargo(b, s * 124, Y0 + 1.6, z, 6, 4)
            if (i + (s > 0)) % 2:
                K.tall_ship(b, s * 98, 0.6, z, 0.0, 50, stripe=(0.12, 0.2, 0.42) if i % 3 else None, furled=i % 2 == 0)
    # ---- the great bridge, its towers and stone houses
    DECK = 20.0
    C = (0.98, 0.92, 0.81)
    for i in range(-5, 6):
        x = i * 23
        if ruined and abs(i) <= 1:                                            # the midmost piers thrown down, their stumps in the stream
            obox(b, Frame(x, 0, 0, 0.06 * i), -4.2, 4.2, -6, 3.0 + 2.2 * abs(i), -17, 17, WHITE, mul(C, 0.85))
            K.rubble(b, x + 9, -0.6, 4 * i, 12, 7, (2.0, 5.0))
            continue
        if ruined and abs(i) == 2:                                            # the last piers standing, split and stepped where the deck tore away
            for k, (h0, h1) in enumerate(((9, 13), (16, DECK), (12, 17), (DECK, DECK), (14, 11))):
                z0 = -17 + k * 6.8
                for u, h in ((-1, h0), (1, h1)) if i > 0 else ((1, h0), (-1, h1)):
                    obox(b, Frame(x, 0, 0, 0), min(0, u * 4.2), max(0, u * 4.2), -6, h, z0, z0 + 6.8, WHITE, mul(C, 0.9 + 0.03 * (k % 3)), top=True)
        else:
            obox(b, Frame(x, 0, 0, 0), -4.2, 4.2, -6, DECK, -17, 17, WHITE, mul(C, 0.95), top=ruined)
        for s in (-1, 1):
            prism(b, [(x - 4.2, s * 17), (x, s * 25), (x + 4.2, s * 17)], -4, 9, WHITE, C)
    for i in range(-5, 5):
        x0, n = i * 23 + 4.2, 6
        if ruined and i in (-2, -1, 0, 1):
            continue
        for s in (-1, 1):
            pts = [(x0 + 14.6 * j / n, 6 + 9 * math.sin(math.pi * j / n)) for j in range(n + 1)]
            for (u0, v0), (u1, v1) in zip(pts[:-1], pts[1:]):
                b.face([(u0, v0, s * 16), (u1, v1, s * 16), (u1, DECK, s * 16), (u0, DECK, s * 16)], WHITE, C, d=(0, 0, s))
                b.face([(u0, v0, 16), (u1, v1, 16), (u1, v1, -16), (u0, v0, -16)], WHITE, mul(C, 0.5), d=(0, -1, 0))
    for x0, x1 in ((-128, -52), (50, 128)) if ruined else ((-128, 128),):
        obox(b, Frame(0, 0, 0, 0), x0, x1, DECK - 1, DECK, -17.5, 17.5, WHITE, C)
    for s in (-1, 1):
        for x0, x1 in ((-128, -70), (62, 128)) if ruined else ((-128, 128),):
            obox(b, Frame(0, 0, s * 17, 0), x0, x1, DECK, DECK + 1.8, -0.6, 0.6, WHITE, C)
        for i in range(-4, 5):
            if abs(i) > (2 if ruined else 0) and abs(i) < 5:
                K.house(b, Frame(i * 23, DECK, s * 11.5, 0 if s < 0 else math.pi), rng.uniform(15, 19), 10.5, rng.uniform(12, 19), st, base=-1, hipped=False)
        K.pave(b, [(s * 126, 0), (s * 170, 0)], 26, lambda x, z: Y0 + (DECK - Y0) * smooth(168, 128, abs(x)), (0.96, 0.88, 0.75), WHITE, step=8)
        K.gatehouse(b, Frame(s * 122, DECK, 0, s * math.pi / 2), 46, 24, st, depth=16, tower_r=9, roof=ROOFS_HIGH[0], arch_w=10, base=-24)
    if not ruined:
        K.gatehouse(b, Frame(0, DECK, 0, math.pi / 2), 44, 32, st, depth=20, tower_r=9.5, roof=ROOFS_HIGH[1], arch_w=11, base=-24, drapes=(0.93, 0.91, 0.86))
    # ---- the Dome of Stars, midnight blue and starred with silver, in its colonnaded square
    dx, dz, r = 222, 74, 42
    prism(b, circle(dx, dz, r + 13, 20), Y0 - 1, Y0 + 3, WHITE, (0.95, 0.88, 0.76))
    for i in range(20):
        a = math.tau * (i + 0.5) / 20
        cyl(b, dx + (r + 9) * math.sin(a), dz + (r + 9) * math.cos(a), 1.7, Y0 + 3, Y0 + (24 if not ruined or i % 5 in (0, 1) else rng.uniform(5, 19)), 6, WHITE, (1.0, 0.97, 0.9), top=ruined)
    if not ruined:
        prism(b, circle(dx, dz, r + 11.5, 20), Y0 + 24, Y0 + 27.5, WHITE, (1.0, 0.97, 0.9))
    top = K.dome(b, dx, dz, Y0 + 3, r, 40, st, n=20, mat=PAINT, col=STARS, rib=1.35)
    for i in range(0 if ruined else 60):
        a, e = rng.uniform(0, math.tau), rng.uniform(0.12, 1.3)
        rr, hh = r * 0.985 * math.cos(e), Y0 + 44 + r * 0.93 * math.sin(e)
        ico(b, (dx + rr * math.sin(a), hh, dz + rr * math.cos(a)), rng.uniform(0.7, 1.3), PAINT, (0.95, 0.92, 0.8), jitter=0)
    b.ao = {"reach": 26}
    return b, (1320, 1000), 130


def osgiliath_whole():
    return osgiliath()


def osgiliath_ruins():
    import ruins_kit
    return osgiliath(ruins_kit, True)
