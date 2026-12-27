"""The Hornburg and the Deeping Wall, the works of the Isenmouthe, and Michel Delving, built with city_kit.py's yard.
Designs of our own from the text (cited in each docstring and in the catalog); nothing is copied from films, games or
paintings."""
import math

import city_kit as K
import make_map_free as F
import shadow_forts as D
from city_kit import Style, pane
from make_map_free import (B, Frame, P, GRASSP, PAINT, ROCKP, STONE, THATCH, WHITE, beam, cone, cyl, fbm, field, ico, mul, obox,  # noqa: F401
                           ribbon, smooth, tree)

# old Gondor's work in the hands of the Mark: grey stone, golden thatch (painted: the piece may hold four materials)
HORN = Style(wall_mat=STONE, walls=[(0.86, 0.83, 0.76), (0.8, 0.77, 0.7), (0.92, 0.88, 0.8)], roof_mat=PAINT, roofs=[(0.56, 0.4, 0.17), (0.5, 0.35, 0.15), (0.6, 0.45, 0.2)],
             trim=(0.9, 0.87, 0.8), pitch=(44, 52), hip=0.15, chimney=0.3, dormer=0.0, storey=5.0, win_w=1.7, win_h=3.0, front=0.6)
FIELD = (0.13, 0.33, 0.13)           # the green of the Mark's banners
HORSE = (0.93, 0.92, 0.88)


def _banner(b, x, y, z, h, yaw=0.6):
    """Green, and a white horse running upon it (as small as this, a white device)."""
    K.banner(b, x, y, z, h, FIELD, L=9, W=5.4, yaw=yaw, swallow=False)


def hornburg(b, ground, cxz, half, HX, HZ):
    """TT III-7: 'the Hornburg ... high walls of ancient stone, and within them was a lofty tower'; the great gate over its
    ramp; the Deeping Wall, twenty feet high and so thick that four men could walk abreast along the top, sheltered by a
    parapet, its face smooth, its coping hung out over the drop; the stream passing out beneath through a wide culvert;
    a stair down from it into the Deep, a postern in the angle of the Burg's wall."""
    S, rng = HORN, b.rng
    Y = ground(HX, HZ)
    n = 9
    R = lambda th: (HX + 30 * math.sin(th), HZ + 25 * math.cos(th))                       # noqa: E731
    A0 = math.radians(-22)                                                              # the gate's side
    pts = [R(A0 + math.tau * (i + 0.5) / n) for i in range(n)][::-1]
    # the rock's top, paved
    K.plate(b, pts[::-1], Y + 0.5, PAINT, (0.42, 0.39, 0.33), cells=12)
    for i in range(n):
        p, q = pts[i], pts[(i + 1) % n]
        K.wall_run(b, p, q, Y, Y + 17, 5, S, base=Y - 20, merlon=4.6, mh=2.4, slits=9, pier=12, batter=2.2, ends=False)
    for i, (x, z) in enumerate(pts):
        a = math.atan2(x - HX, z - HZ)
        if abs((a - A0 + math.pi) % math.tau - math.pi) < math.pi / n + 0.05:
            continue                                                                    # (the gate-house's own towers stand there)
        K.round_tower(b, x, z, 5.4, Y, 25 + 4 * (i % 2), S, n=10, slits=2, foot=22, roof=S.roofs[0] if i % 3 == 1 else None)
    # the gate-house over the ramp
    gx, gz = HX + 27 * math.sin(A0), HZ + 23.5 * math.cos(A0)
    gf = Frame(gx, Y, gz, A0)
    K.gatehouse(b, gf, 25, 20, S, depth=11, tower_r=5.6, roof=None, arch_w=7, drapes=FIELD, base=-22, n=10)
    # the Burg: a broad square keep of two stages on a battered foot, and out of it the lofty tower
    kf = Frame(HX + 7, Y + 0.5, HZ - 7, math.radians(-10))
    obox(b, kf, -13.5, 13.5, -10, 5, -10.5, 10.5, STONE, mul(S.trim, 0.9))
    K.square_tower(b, kf, 24, 30, S, roof=False, D=18)
    for s in (-1, 1):
        for w in (-1, 1):
            q = kf(s * 12, 0, w * 9)
            K.round_tower(b, q.x, q.z, 3.2, Y, 40, S, n=8, slits=2, foot=8)
    T = kf(3, 0, -1)
    tr = 8.0
    F.revolve(b, T.x, 0, T.z, [(tr * 1.12, Y + 28), (tr, Y + 44), (tr * 0.94, Y + 76), (tr * 1.2, Y + 80), (tr * 1.2, Y + 85)], 12, STONE, S.trim, shade=0.14)
    F.cyl(b, T.x, T.z, tr * 1.06, Y + 56, Y + 57.4, 12, STONE, mul(S.trim, 0.86))
    b.face([(px, Y + 85, pz) for px, pz in F.circle(T.x, T.z, tr * 1.2, 12, 0)], STONE, mul(S.trim, 0.8), d=(0, 1, 0))
    K.merlons(b, T.x, T.z, tr * 1.2, Y + 85, 12, 3.0, STONE, S.trim)
    for j, yy in enumerate((44, 60, 69)):
        for k in range(6):
            th = math.tau * (k + 0.5 * (j % 2)) / 6 + 0.1
            fr = Frame(T.x + tr * 1.0 * math.sin(th), Y + yy, T.z + tr * 1.0 * math.cos(th), th)
            pane(b, lambda s, y, o: fr(s, y, o), 0, 0, 1.7, 4.4, "arch", 0.25)
    cyl(b, T.x, T.z, tr * 0.62, Y + 85, Y + 92, 10, STONE, mul(S.trim, 0.96), top=False)     # the watch-turret, and Helm's horn's place
    K.spire(b, T.x, T.z, tr * 0.74, Y + 92, 15, 10, PAINT, S.roofs[0])
    _banner(b, T.x - 6.5, Y + 85, T.z + 4, 17)
    # the inner court: the hall under its thatch, stables and stores against the wall, a well
    hf = Frame(HX - 13, Y + 0.5, HZ - 1, math.radians(8))
    K.hall(b, hf, 12, 22, 9, S, bays=3, tall=True)
    for (u, w, yaw, W, DD, H) in ((9, 14.5, 0.35, 12, 7.5, 6), (21, 5, 1.35, 11, 7.5, 6.5), (-5, -17.5, 0.1, 11, 7, 6)):
        K.house(b, Frame(HX + u, Y + 0.5, HZ + w, yaw + (math.pi if w > 0 else 0)), W, DD, H, S, chim=True, dorm=False, gable_front=False)
    cyl(b, HX + 0.5, HZ + 9, 1.8, Y, Y + 1.8, 8, STONE, S.trim)
    # the ramp: a broad causeway of stone climbing from the coomb along the rock's foot, parapets on either hand
    way = F.chaikin([(gx - 2, gz + 5), (gx - 8, gz + 20), (gx - 6, gz + 44), (gx + 10, gz + 68), (gx + 14, gz + 92)], 2)
    L = [0.0]
    for (ax, az), (bx, bz) in zip(way[:-1], way[1:]):
        L.append(L[-1] + math.hypot(bx - ax, bz - az))
    end = ground(*way[-1])
    yat = lambda s: Y - 0.2 + (end + 0.3 - Y) * smooth(0.0, 1.0, 0.06 + 0.94 * s / L[-1])                          # noqa: E731
    for i, ((ax, az), (bx, bz)) in enumerate(zip(way[:-1], way[1:])):
        l_ = math.hypot(bx - ax, bz - az) or 1
        nx, nz = (bz - az) / l_, -(bx - ax) / l_
        ya, yb = yat(L[i]), yat(L[i + 1])
        lo = min(ground(ax, az), ground(bx, bz)) - 4
        q = lambda s, p, y: ((ax, az)[0] * (1 - p) + bx * p + nx * s, y, az * (1 - p) + bz * p + nz * s)       # noqa: E731
        b.face([q(-4.4, 0, ya), q(4.4, 0, ya), q(4.4, 1, yb), q(-4.4, 1, yb)], PAINT, (0.44, 0.4, 0.33), d=(0, 1, 0))
        for s in (-1, 1):
            o = (nx * s, 0, nz * s)
            b.face([q(5.6 * s, 0, lo), q(5.6 * s, 1, lo), q(5.2 * s, 1, yb + 2.2), q(5.2 * s, 0, ya + 2.2)], STONE, mul(S.trim, 0.92), d=o)
            b.face([q(4.4 * s, 0, ya), q(4.4 * s, 1, yb), q(4.4 * s, 1, yb + 2.2), q(4.4 * s, 0, ya + 2.2)], STONE, mul(S.trim, 0.8), d=(-o[0], 0, -o[2]))
            b.face([q(4.4 * s, 0, ya + 2.2), q(4.4 * s, 1, yb + 2.2), q(5.2 * s, 1, yb + 2.2), q(5.2 * s, 0, ya + 2.2)], STONE, S.trim, d=(0, 1, 0))
            if i % 2 == 0:                                                              # buttresses down its sides
                g = Frame(*q(5.5 * s, 0.5, 0), math.atan2(o[0], o[2]))
                obox(b, g, -1.1, 1.1, lo, (ya + yb) / 2 + 3.2, -1, 1.3, STONE, mul(S.trim, 0.98))
    q = way[-1]
    for s in (-1, 1):
        obox(b, Frame(q[0] + s * 6, end - 3, q[1] - 1, 0), -1.4, 1.4, 0, 9, -1.4, 1.4, STONE, S.trim)
        cone(b, q[0] + s * 6, q[1] - 1, 2.2, end + 6, end + 9.5, 4, STONE, mul(S.trim, 0.9))

    # the Deeping Wall, from the Burg's rock over to the western cliff
    W0, W1 = (HX - 25, HZ - 5), (cxz(0) - half(0) - 12, -3)
    H = 17.0
    m = 5
    seg = [(W0[0] + (W1[0] - W0[0]) * k / m, W0[1] + (W1[1] - W0[1]) * k / m + 5 * math.sin(math.pi * k / m)) for k in range(m + 1)]
    gy = min(ground(x, z) for x, z in seg[1:-1])
    for p, q in zip(seg[:-1], seg[1:]):
        K.wall_run(b, p, q, gy, gy + H, 9, S, base=gy - 9, merlon=4.8, mh=2.6, inner=None, pier=0.0, batter=2.6, slits=0, ends=False)
    for k in range(1, m):
        x, z = seg[k]
        f = Frame(x, gy, z, math.atan2(seg[k - 1][1] - seg[k + 1][1], -(seg[k - 1][0] - seg[k + 1][0])) + (math.pi if seg[k - 1][0] < seg[k + 1][0] else 0))
        for w in (-1, 1):                                                              # buttresses, before and behind
            obox(b, Frame(x, gy, z, 0), -2.3, 2.3, -9, H * 0.72, *((3, 9.4) if w > 0 else (-7.6, -3)), STONE, mul(S.trim, 0.95))
            obox(b, Frame(x, gy, z, 0), -1.7, 1.7, H * 0.72, H - 2.6, *((3, 7.2) if w > 0 else (-6, -3)), STONE, mul(S.trim, 0.98))
        if k in (1, 4):
            K.round_tower(b, x, z, 6.2, gy, H + 10, S, n=10, slits=2, foot=9)
    _banner(b, seg[1][0], gy + H + 9, seg[1][1], 13)
    _banner(b, seg[4][0], gy + H + 9, seg[4][1], 13)
    # the culvert: a wide low arch, a grate in it, the stream coming out
    sx = cxz(4) - 4
    t = (sx - W0[0]) / (W1[0] - W0[0])
    cz = W0[1] + (W1[1] - W0[1]) * t + 5 * math.sin(math.pi * t)
    for sg in (1, -1):
        g = Frame(sx, ground(sx, cz) - 0.6, cz + sg * 6.0, 0 if sg > 0 else math.pi)
        K.deep_gate(b, g, 5.2, 7.6, "arch", rings=2, step=1.5, depth=2.4, mat=STONE, col=S.trim)
        for i in range(4):
            u = -3.3 + 2.2 * i
            obox(b, g, u - 0.22, u + 0.22, 0, 6.4 - abs(i - 1.5), 0.6, 0.9, PAINT, (0.07, 0.065, 0.06))
    # stairs from the wall down into the Deep
    for (x, sg) in ((seg[2][0] - 2, 1), (seg[4][0] + 12, -1)):
        t = (x - W0[0]) / (W1[0] - W0[0])
        z = W0[1] + (W1[1] - W0[1]) * t + 5 * math.sin(math.pi * t) - 6.6
        for j in range(12):
            u = x + sg * (j * 1.7)
            obox(b, Frame(u, gy, z, 0), -0.95, 0.95, -6, H - 0.4 - j * 1.42, -2.2, 2.4, STONE, mul(S.trim, 0.86 if j % 2 else 0.94))
    # the Mark's gear within the Deep: tents and picketed stores under the wall
    for k in range(9):
        x = cxz(-40 - 14 * (k // 3)) + (-20 + 17 * (k % 3)) + rng.uniform(-3, 3)
        z = -36 - 17 * (k // 3) + rng.uniform(-3, 3)
        if abs(x - (cxz(z) - 4 + 3 * math.sin(z / 23))) < 8:
            continue
        y = ground(x, z)
        cone(b, x, z, 4.6, y - 0.5, y + 6.8, 8, PAINT, rng.choice([(0.62, 0.55, 0.4), (0.55, 0.46, 0.32), (0.2, 0.36, 0.17)]))


def isenmouthe():
    """RotK VI-2 'The Land of Shadow': the Isenmouthe, Carach Angren, the narrow pass from Udûn into Gorgoroth between spurs of the
    Ephel Dúath and the Ered Lithui: both spurs carry forts and towers; across the passage a rampart of earth, before
    it a deep ditch crossed by a single bridge. The map's own ranges make the pass; the piece is the works across its
    saddle, the forts on rock knolls at either end. The rampart faces +Z."""
    b = B(759)
    rng = b.rng
    E = 176.0
    S = D.BLACK
    KN = ((-128, -8), (130, -4))
    TOP = 50.0
    RAMP = 15.0
    G = 9.0                                                                    # the works' ground, over the map's own land (its ditch is dug in this)

    def raw(x, z):
        y = G
        for cx, cz in KN:
            dx = (x - cx) * (0.6 if (x - cx) * cx > 0 else 1.0)
            a = math.atan2(z - cz, x - cx)
            d = math.hypot(dx, (z - cz) * 1.1) / (1 + 0.1 * math.sin(6 * a + cx) + 0.05 * math.sin(13 * a))
            y = max(y, G + (TOP - G) * (1 - smooth(25, 52, d) ** 0.8) * (1 + 0.1 * fbm(x, z, 14, 3, 7.0) * smooth(24, 30, d)))
        if abs(x) < 120:                                                       # the rampart of earth, its back sloping, its face to the ditch
            r = RAMP * smooth(-26, -8, z) * smooth(12, 7, z)
            way = smooth(12, 18, abs(x))
            y = max(y, G + (r + 1.6 * fbm(x, z, 12, 2, 3.0) * smooth(2, 8, r)) * way)
            y -= 7.6 * smooth(12, 17, z) * smooth(36, 30, z) * smooth(120, 108, abs(x))
        return y
    ground = F.faded(raw, -E, E, -E, E, 26)

    def paint(x, z, y, n):
        v = 0.84 + 0.2 * fbm(x, z, 12, 3, 4.0)
        ditch = 12 < z < 36 and y < G - 1.5 and abs(x) < 118
        return ROCKP, mul((0.165, 0.15, 0.14), (0.25 if ditch else 0.6 + 0.4 * n.y) * v)
    field(b, -E, E, -E, E, 72, 88, ground, paint, jitter=0.15)
    # the rampart's breastwork: a black wall along its crest, clawed, towers at its joints
    xs = [104, 62, 21]
    yt = G + RAMP
    for s in (1, -1):
        q = [(s * x, 1.0) for x in xs]
        for a, c in zip(q[:-1], q[1:]):
            p0, p1 = (a, c) if a[0] > c[0] else (c, a)
            D.black_wall(b, p0, p1, yt - 3, 13, 6, S, spikes=12, base=yt - 14, pier=15, slits=14)
        for i, x in enumerate(xs[:2]):
            D.black_tower(b, s * x, 1, 7.6 - i, yt - 4, 36 + 6 * i, S, n=6, roof=20 if i else None, fire_=True, foot=12, lit=2)
        for k in range(16):                                                     # stakes leaning out of the ditch's near lip
            x = s * (18 + 5.4 * k)
            D.claw(b, x, G - 1, 13, rng.uniform(-0.2, 0.2), 1, rng.uniform(7, 10), 1.3, 0.6, 0.9)
    D.black_gate(b, Frame(0, G, 2, 0), 44, 30, S, tr=10, arch=(5.4, 17), roof=26, base=-8)
    # the single bridge, on black piers
    obox(b, Frame(0, G - 2, 0, 0), -5, 5, 1.2, 3.0, 10, 40, WHITE, mul(S.trim, 1.3), bottom=True)
    for s in (-1, 1):
        obox(b, Frame(0, G - 2, 0, 0), s * 5 - 0.6, s * 5 + 0.6, 3.0, 5.0, 10, 40, WHITE, S.trim)
        for z in (19, 29):
            obox(b, Frame(0, G - 2, 0, 0), s * 3 - 1.5, s * 3 + 1.5, -8, 1.4, z - 1.4, z + 1.4, WHITE, mul(S.trim, 0.8))
        obox(b, Frame(s * 7, G - 2, 41, 0), -1.8, 1.8, -3, 10, -1.8, 1.8, WHITE, S.trim)
        D.fire(b, s * 7, G + 8, 41, 1.8)
    # the forts on the spurs: a ring of wall, a tall clawed tower, dens under them
    for i, (cx, cz) in enumerate(KN):
        n = 7
        pts = [(cx + 23 * math.sin(math.tau * (k + 0.5) / n), cz + 23 * math.cos(math.tau * (k + 0.5) / n)) for k in range(n)][::-1]
        D.black_ring(b, pts, TOP - 1, 15, 5, S, base=TOP - 16, spikes=9, pier=0, tower=lambda k, x, z: D.black_tower(b, x, z, 4.6, TOP - 2, 24 + 5 * (k % 2), S, n=6, foot=12, lit=1, fins=0))
        D.black_tower(b, cx + 3, cz - 3, 9.5, TOP - 1, 66 + 10 * i, S, n=8, roof=34, foot=4, lit=3)
        D.fire(b, cx - 9, TOP + 1, cz + 9, 2.4)
    plots = K.Plots()
    plots.add(0, -60, 20, 130, 0)
    D.hovels(b, S, 46, lambda: (rng.uniform(-100, 100), rng.uniform(-128, -32), rng.choice((0, math.pi / 2, 0.4))), ground, plots)
    for x, z in ((-34, -46), (40, -70), (-60, -96), (78, -44)):
        D.fire(b, x, ground(x, z), z, 2.6)
    ribbon(b, [(0, 160), (0, 38)], 9, ground, ROCKP, (0.21, 0.2, 0.18), lift=0.5)
    ribbon(b, [(0, -10), (4, -60), (0, -160)], 9, ground, ROCKP, (0.21, 0.2, 0.18), lift=0.5)
    return b, (352, 352), 150


CHALK = (0.7, 0.67, 0.58)
MEAD = (0.29, 0.325, 0.05)          # the map's own meadow, in paint (gondor_cities.GRASS)
SHIRE = Style(wall_mat=WHITE, walls=[(0.76, 0.69, 0.56), (0.8, 0.75, 0.64), (0.74, 0.62, 0.44), (0.72, 0.66, 0.55)], roof_mat=THATCH, roofs=[(0.98, 0.83, 0.55), (0.9, 0.74, 0.47), (0.86, 0.72, 0.5)],
              trim=(0.95, 0.9, 0.8), win="round", pitch=(42, 50), hip=0.55, chimney=0.9, dormer=0.25, storey=4.6, win_w=1.9, win_h=2.0, front=0.3, door=(0.16, 0.3, 0.14))
WOOD = (0.42, 0.28, 0.17)
DOORS = [(0.1, 0.27, 0.11), (0.42, 0.1, 0.07), (0.66, 0.45, 0.1), (0.1, 0.2, 0.42), (0.32, 0.14, 0.32)]
BLOOM = [(0.56, 0.13, 0.13), (0.72, 0.5, 0.12), (0.36, 0.2, 0.42), (0.72, 0.68, 0.58), (0.66, 0.3, 0.11), (0.62, 0.3, 0.36)]


def _rdisc(b, f, u, v, r, col, out, n=14, mat=PAINT):
    b.face([f(u + r * math.cos(t), v + r * math.sin(t), out) for t in [math.tau * (k + 0.5) / n for k in range(n)]], mat, col, d=f(0, 0, 1) - f(0, 0, 0))


def _ring(b, f, u, v, r0, r1, col, z0, z1, n=14, mat=PAINT):
    """A round frame standing out of a wall: its face and its inner edge."""
    A = [math.tau * (k + 0.5) / n for k in range(n + 1)]
    out = f(0, 0, 1) - f(0, 0, 0)
    for a, c in zip(A[:-1], A[1:]):
        q = lambda r, t, z: f(u + r * math.cos(t), v + r * math.sin(t), z)                                       # noqa: E731
        b.face([q(r0, a, z1), q(r0, c, z1), q(r1, c, z1), q(r1, a, z1)], mat, col, d=out)
        b.face([q(r1, a, z1), q(r1, c, z1), q(r1, c, z0), q(r1, a, z0)], mat, mul(col, 0.7), away=f(u, v, z1))
        b.face([q(r0, a, z1), q(r0, c, z1), q(r0, c, z0), q(r0, a, z0)], mat, mul(col, 0.55), to=f(u, v, z1))


def delving(b, x, y, z, w, h, back, doors, wins, yaw=0.0, upper=(), garden=True, face=CHALK, wing=6.0, rng=None):
    """A delving in the chalk: a whitewashed front let into the hill, highest in the middle, under a coping; round doors in
    timber rings and round windows; the hill's turf brought down over it and round its ends; a garden before it.
    doors: [(u, r, colour)]; wins / upper: [(u, v, r)]; back: how far the turf runs back to the slope at the front's height."""
    rng = rng or b.rng
    f = Frame(x, y, z, yaw)
    n = 10
    top = lambda t: h * (0.74 + 0.26 * math.cos(math.pi * (t - 0.5)) ** 0.9 if 0 < t < 1 else 0.74)           # noqa: E731
    U = [(-w / 2 + w * k / n, top(k / n)) for k in range(n + 1)]
    out = f(0, 0, 1) - f(0, 0, 0)
    for (u0, v0), (u1, v1) in zip(U[:-1], U[1:]):
        b.face([f(u0, -4, 0), f(u1, -4, 0), f(u1, v1, 0), f(u0, v0, 0)], WHITE, face, d=out)
        b.face([f(u0, v0, 0.9), f(u1, v1, 0.9), f(u1, v1 + 1.1, 0.9), f(u0, v0 + 1.1, 0.9)], WHITE, mul(face, 1.08), d=out)     # the coping
        b.face([f(u0, v0, 0.9), f(u1, v1, 0.9), f(u1, v1, 0), f(u0, v0, 0)], WHITE, mul(face, 0.6), d=(0, -1, 0))
        b.face([f(u0, v0 + 1.1, 0.9), f(u1, v1 + 1.1, 0.9), f(u1, v1 + 1.1, -0.8), f(u0, v0 + 1.1, -0.8)], WHITE, face, d=(0, 1, 0))
        m0, m1 = f(u0, v0 + 2.6, -3.6), f(u1, v1 + 2.6, -3.6)                                                   # turf, rounding over
        b.face([f(u0, v0 + 1.0, -0.8), f(u1, v1 + 1.0, -0.8), m1, m0], PAINT, mul(MEAD, 0.91), d=(0, 1, 0.4))
        b.face([m0, m1, f(u1 * 1.05, v1 + 1.5, -back), f(u0 * 1.05, v0 + 1.5, -back)], PAINT, mul(MEAD, 0.97), d=(0, 1, 0))
        b.face([f(u0 * 1.05, v0 + 1.5, -back), f(u1 * 1.05, v1 + 1.5, -back), f(u1 * 1.05, -6, -back - 12), f(u0 * 1.05, -6, -back - 12)], PAINT, mul(MEAD, 0.85), d=(0, 0.6, -1))
    for s in (-1, 1):                                                          # the hill coming round the ends
        u, v = s * w / 2, U[0][1]
        ft = f(s * (w / 2 + wing), -3, -1.5)
        b.face([f(u, -4, 0.9), f(u, v + 1.1, 0.9), f(u, v + 1.1, -0.8), f(u, -4, -0.8)], WHITE, mul(face, 0.9), d=f(s, 0, 0) - f(0, 0, 0))
        b.face([f(u, -4, -0.5), f(u, v + 1.0, -0.8), ft], PAINT, mul(MEAD, 0.79), d=out)
        b.face([f(u, v + 1.0, -0.8), f(u, v + 2.6, -3.6), f(s * (w / 2 + wing * 1.3), -3, -5), ft], PAINT, mul(MEAD, 0.88), d=(s, 1, 0.4))
        b.face([f(u, v + 2.6, -3.6), f(u * 1.05, v + 1.5, -back), f(s * (w / 2 + wing * 1.5), -4, -back), f(s * (w / 2 + wing * 1.3), -3, -5)], PAINT, mul(MEAD, 0.91), d=(s, 1, 0))
        b.face([f(u * 1.05, v + 1.5, -back), f(s * (w / 2 + wing * 1.5), -4, -back), f(u * 1.05, -6, -back - 12)], PAINT, mul(MEAD, 0.82), d=(s, 0.6, -1))
    for (u, r, col) in doors:
        _ring(b, f, u, r + 0.5, r * 1.3, r, WOOD, 0.0, 0.9)
        _rdisc(b, f, u, r + 0.5, r, mul(col, 0.55), 0.25)
        for k in range(-2, 3):                                                 # planks
            hw = math.sqrt(max(0.0, (r * 0.93) ** 2 - (k * r * 0.36) ** 2))
            b.face([f(u + k * r * 0.36 - r * 0.16, r + 0.5 - hw, 0.4), f(u + k * r * 0.36 + r * 0.16, r + 0.5 - hw, 0.4),
                    f(u + k * r * 0.36 + r * 0.16, r + 0.5 + hw, 0.4), f(u + k * r * 0.36 - r * 0.16, r + 0.5 + hw, 0.4)], PAINT, col, d=out)
        ico(b, f(u, r + 0.5, 0.6), max(0.4, r * 0.15), PAINT, (0.9, 0.62, 0.14))
        b.face([f(u - r * 0.7, 0.45, 0.5), f(u + r * 0.7, 0.45, 0.5), f(u + r * 0.8, 0.45, 15), f(u - r * 0.8, 0.45, 15)], PAINT, (0.6, 0.52, 0.38), d=(0, 1, 0))
        obox(b, f, u - r * 1.2, u + r * 1.2, -2, 0.7, 0, 2.2, WHITE, mul(face, 0.9))
    for (u, v, r) in list(wins) + list(upper):
        _ring(b, f, u, v, r * 1.36, r, WOOD, 0.0, 0.7, n=10)
        _rdisc(b, f, u, v, r, (0.98, 0.86, 0.5), 0.2, 10)
        obox(b, f, u - 0.14, u + 0.14, v - r, v + r, 0.2, 0.45, PAINT, WOOD)
        obox(b, f, u - r, u + r, v - 0.14, v + 0.14, 0.2, 0.45, PAINT, WOOD)
    if garden:
        edge = w / 2
        us = sorted([u for u, _, _ in doors])
        for a, c in zip([-edge] + us, us + [edge]):
            a, c = a + (2.2 if a != -edge else 0), c - (2.2 if c != edge else 0)
            k = max(1, int((c - a) / 3.4))
            for i in range(k):
                u0, u1 = a + (c - a) * i / k + 0.3, a + (c - a) * (i + 1) / k - 0.3
                b.face([f(u0, 0.5, 2.6), f(u1, 0.5, 2.6), f(u1, 0.5, 6.4), f(u0, 0.5, 6.4)], PAINT, rng.choice(BLOOM) if i % 2 == 0 else (0.22, 0.38, 0.1), d=(0, 1, 0))
            if c - a > 3:
                obox(b, f, a, c, -1, 2.3, 10.5, 12.3, PAINT, (0.16, 0.29, 0.08))
    return f


def michel_delving():
    """FR Prologue 'Concerning Hobbits' and 'Of the Ordering of the Shire'; RotK Appendix B: Michel Delving on the White Downs, the
    chief township of the Shire, where the Mayor dwelt; the Mathom-house; the Free Fair held on the White Downs at
    Lithe. The East Road runs through along X (the map's own road); the downs rise behind it (-Z), delved in two tiers,
    their chalk whitewashed; houses in gardens along the road, a market by it, the fair-field below (+Z)."""
    b = B(851)
    rng = b.rng
    E = 200.0
    AWN = [(0.62, 0.1, 0.07), (0.85, 0.55, 0.08), (0.1, 0.22, 0.5), (0.12, 0.34, 0.12), (0.9, 0.87, 0.78)]
    fz = lambda x: -46 + 9 * math.sin(x / 70 + 0.6) + 4 * math.sin(x / 27)                                       # noqa: E731

    def raw(x, z):
        d = fz(x) - z                                                           # into the hill: a shelf cut along it for the upper tier
        d = d if d < 34 else 34 if d < 50 else d - 16
        down = (46 * smooth(5, 84, d) * (1 + 0.3 * fbm(x, z, 70, 3, 5.0) + 0.12 * math.sin(x / 45 + 1.3))
                * (1 - 0.25 * smooth(-130, -195, z)) * (1 - 0.35 * smooth(80, 190, x)))
        return 2 + max(0.5 * fbm(x, z, 40, 2, 2.0) * smooth(40, 80, z), down)
    ground = F.faded(raw, -E, E, -E, E, 30)

    def paint(x, z, y, n):
        v = 0.9 + 0.14 * fbm(x, z, 30, 3, 4.0)
        if y > 32 and fbm(x, z, 22, 2, 9.0) > 0.4:
            return WHITE, mul((0.62, 0.6, 0.5), v)                             # the chalk through the thin turf of the crest
        return PAINT, mul(MEAD, v * (0.86 + 0.14 * n.y))
    field(b, -E, E, -E, E, 70, 70, ground, paint, jitter=0.15)
    keep = []                                                                  # (x, z, r) taken
    # the lower tier along the downs' foot, the Town Hole in its midst
    for i, x in enumerate((-158, -124, -90, -56, 56, 90, 124, 158)):
        z = fz(x) - 5
        two = i in (1, 3, 5)
        w = 27 if two else 21
        doors = [(-6.5, 2.7, rng.choice(DOORS)), (6.5, 2.7, rng.choice(DOORS))] if two else [(rng.choice((-2.5, 0, 2.5)), 3.0, rng.choice(DOORS))]
        wins = [(u, 4.2, 1.45) for u in ((-11, 0, 11) if two else (-8.2, 8.2))]
        delving(b, x, 2.1, z, w, 10.5, 17, doors, wins, yaw=0.04 * math.sin(x))
        keep.append((x, z, 20))
        cx = x + rng.uniform(-6, 6)
        obox(b, Frame(cx, 11, z - 9, 0.2), -1.3, 1.3, -3, 7.5, -1.3, 1.3, WHITE, (0.62, 0.36, 0.25))
        cyl(b, cx, z - 9, 0.8, 18.5, 20.4, 6, PAINT, (0.45, 0.2, 0.12))
    # the upper tier, on a shelf along the hill, a lane before it
    lane = []
    for i, x in enumerate((-142, -106, -72, -38, 38, 74, 108, 140)):
        z = fz(x) - 46
        y = ground(x, z + 6) + 0.1
        delving(b, x, y, z, 18, 9.0, 13, [(rng.choice((-2, 2)), 2.5, rng.choice(DOORS))], [(-6.6, 3.8, 1.2), (6.6, 3.8, 1.2)], garden=False, yaw=0.05 * math.cos(x))
        for s in (-1, 1):
            ico(b, (x + s * 6, y + 0.8, z + 4.4), 1.7, PAINT, rng.choice(BLOOM), squash=(1.4, 0.7, 0.9))
        obox(b, Frame(x + 3, y + 9, z - 7, 0.3), -1.1, 1.1, -3, 6.5, -1.1, 1.1, WHITE, (0.62, 0.36, 0.25))
        keep.append((x, z, 17))
        lane.append((x, z + 10))
    ribbon(b, [(-176, fz(-176) - 30)] + lane + [(172, fz(172) - 30)], 5, ground, PAINT, (0.56, 0.49, 0.36), step=5, lift=0.7)
    # the Town Hole: the Mayor's great front, two rows of windows, a pillared porch, the Shire's flag above
    zt = fz(0) - 8
    tf = delving(b, 0, 2.1, zt, 62, 21, 30, [(0, 5.0, (0.1, 0.3, 0.12)), (-20, 2.8, DOORS[1]), (20, 2.8, DOORS[3])],
                 [(-12, 5, 1.9), (12, 5, 1.9), (-27, 5, 1.6), (27, 5, 1.6)], upper=[(-22, 12.6, 1.6), (-14, 13.4, 1.7), (14, 13.4, 1.7), (22, 12.6, 1.6), (-6, 15.6, 1.6), (0, 16.6, 1.9), (6, 15.6, 1.6)], wing=12)
    for s in (-1, 1):
        for w in (2.0, 9.0):
            q = tf(s * 7.4, 0, w)
            cyl(b, q.x, q.z, 1.0, 0, 13.4, 8, WHITE, (1.0, 0.96, 0.87))
            obox(b, Frame(q.x, 0, q.z, 0), -1.5, 1.5, 0, 2.4, -1.5, 1.5, WHITE, (0.9, 0.86, 0.76))
    q = tf(0, 11.6, 5.4)
    K.roof_gable(b, Frame(q.x, q.y, q.z, 0), 18, 12, 1.0, 38, THATCH, SHIRE.roofs[0], WHITE, CHALK, 1.2, along=False)
    obox(b, Frame(q.x, q.y, q.z, 0), -9, 9, -0.4, 1.1, -6, 6, PAINT, WOOD, bottom=True)
    ribbon(b, [(0, zt + 12), (0, -6)], 11, ground, PAINT, (0.6, 0.53, 0.4), lift=0.7)
    py = 24.0
    obox(b, Frame(0, py - 4, zt - 14, 0), -0.6, 0.6, 0, 30, -0.6, 0.6, PAINT, (0.4, 0.3, 0.2))
    K.banner(b, 0, py - 4, zt - 14, 30, (0.8, 0.55, 0.08), L=13, W=8, yaw=0.3, swallow=False)
    for s in (-1, 1):
        obox(b, Frame(s * 19, 20, zt - 14, 0), -1.7, 1.7, -4, 8.5, -1.7, 1.7, WHITE, (0.62, 0.36, 0.25))
    keep.append((0, zt, 44))
    # the Mathom-house: a long low hall under deep thatch, cross-gabled, its sign by the door
    mf = Frame(-84, 2.0, 34, math.pi)
    K.wing_house(b, mf, 52, 17, 10, SHIRE)
    K.house(b, Frame(-84, 2.0, 26.5, math.pi), 15, 16, 12, SHIRE, gable_front=True, hipped=False, chim=False, pitch=50)
    obox(b, Frame(-70, 2.0, 13, 0), -0.5, 0.5, 0, 11, -0.5, 0.5, PAINT, WOOD)
    obox(b, Frame(-70, 2.0, 13, 0), -4.5, 4.5, 6.4, 10.4, -0.9, -0.4, PAINT, (0.66, 0.45, 0.1))
    keep.append((-84, 34, 38))
    # houses in gardens along the road
    for x in range(-172, 178, 25):
        for side in (-1, 1):
            z = side * (22 if side > 0 else 19) + rng.uniform(-2, 2)
            if any(math.hypot(x - kx, z - kz) < kr - (6 if kr < 25 else 0) for kx, kz, kr in keep) or (side < 0 and fz(x) > -45) or (30 < x < 100 and side > 0) or (abs(x) < 20 and side < 0):
                continue
            yaw = (0 if side < 0 else math.pi) + rng.uniform(-0.12, 0.12)
            W, DD = rng.uniform(14, 18), rng.uniform(10, 12)
            f = Frame(x, 2.0, z, yaw)
            K.house(b, f, W, DD, rng.uniform(5.2, 6.6), SHIRE)
            keep.append((x, z, 12))
            for k in range(4):
                c = rng.choice(BLOOM) if k % 2 else (0.22, 0.38, 0.1)
                u = -W / 2 + 1 + k * W / 4
                b.face([f(u, 0.7, -DD / 2 - 8), f(u + 2.6, 0.7, -DD / 2 - 8), f(u + 2.6, 0.7, -DD / 2 - 2), f(u, 0.7, -DD / 2 - 2)], PAINT, c, d=(0, 1, 0))
            obox(b, f, -W / 2 - 2, W / 2 + 2, -1, 2.6, -DD / 2 - 11, -DD / 2 - 9.2, PAINT, (0.16, 0.29, 0.08))
    # the market by the road
    for k in range(9):
        K.stall(b, 48 + (k % 3) * 14, 1.9, 20 + (k // 3) * 13, 0.1 * ((k * 7) % 3 - 1), AWN[k % 5], w=8)
    K.cargo(b, 94, 1.9, 34, n=7, r=6)
    # the Free Fair: a tall pole with streamers, pavilions and booths round a green
    fx, fz_ = 108, 122
    obox(b, Frame(fx, 1, fz_, 0), -0.7, 0.7, 0, 36, -0.7, 0.7, PAINT, (0.9, 0.87, 0.78))
    K.banner(b, fx, 30, fz_, 9, AWN[1], L=8, W=4)
    for k in range(10):
        a = math.tau * k / 10
        beam(b, (fx, 34, fz_), (fx + 17 * math.cos(a), 5, fz_ + 17 * math.sin(a)), 0.4, PAINT, AWN[k % 5])
    for k in range(11):
        a = math.tau * k / 11 + 0.3
        tx, tz = fx + 46 * math.cos(a), fz_ + 38 * math.sin(a)
        if k % 2 == 0:                                                         # a pavilion: striped walls, a peaked roof, a pennon
            for i in range(10):
                t0, t1 = math.tau * i / 10, math.tau * (i + 1) / 10
                col = AWN[k % 4] if i % 2 else AWN[4]
                p0, p1 = (tx + 7 * math.cos(t0), tz + 7 * math.sin(t0)), (tx + 7 * math.cos(t1), tz + 7 * math.sin(t1))
                b.face([(p0[0], 0, p0[1]), (p1[0], 0, p1[1]), (p1[0], 7, p1[1]), (p0[0], 7, p0[1])], PAINT, col, away=(tx, 3, tz))
                g0, g1 = (tx + 8 * math.cos(t0), tz + 8 * math.sin(t0)), (tx + 8 * math.cos(t1), tz + 8 * math.sin(t1))
                b.face([(g0[0], 6.4, g0[1]), (g1[0], 6.4, g1[1]), (tx, 16, tz)], PAINT, mul(col, 0.92), away=(tx, 4, tz))
            K.banner(b, tx, 15, tz, 6, AWN[(k + 1) % 5], L=5, W=2.4)
        else:
            K.stall(b, tx, 1.6, tz, a, AWN[(k + 2) % 5], w=9)
    keep.append((fx, fz_, 58))
    # orchards and trees
    n = 0
    for _ in range(900):
        x, z = rng.uniform(-E + 14, E - 14), rng.uniform(-E + 14, E - 14)
        if n >= 78 or abs(z) < 12 or (30 < x < 104 and 8 < z < 58) or (abs(x) < 16 and -50 < z < 0) or any(math.hypot(x - kx, z - kz) < kr + 5 for kx, kz, kr in keep):
            continue
        keep.append((x, z, 3))
        n += 1
        tree(b, x, ground(x, z) + F.LIFT, z, rng.uniform(10, 17), rng.uniform(4.4, 6.8), rng.choice(F.GREENS))
    for i in range(4):
        for j in range(3):
            tree(b, -150 + i * 13, ground(-150 + i * 13, 90 + j * 13) + F.LIFT, 90 + j * 13, 9, 4.4, (0.2, 0.34, 0.1))
    for (x0, z0, x1, z1, col) in ((-96, 76, -40, 128, (0.62, 0.48, 0.16)), (-30, 84, 30, 140, (0.3, 0.4, 0.12)), (-94, 136, -36, 172, (0.24, 0.17, 0.09))):       # tilled fields
        k = 9
        for i in range(k):
            xa, xb = x0 + (x1 - x0) * i / k, x0 + (x1 - x0) * (i + 0.72) / k
            b.face([(xa, 2.9, z0), (xb, 2.9, z0), (xb, 2.9, z1), (xa, 2.9, z1)], PAINT, mul(col, 0.9 + 0.2 * (i % 2)), d=(0, 1, 0))
        obox(b, Frame(0, 1, 0, 0), x0 - 3, x1 + 3, 0, 3.6, z0 - 4, z0 - 2, PAINT, (0.16, 0.29, 0.08))
    return b, (400, 400), 62
