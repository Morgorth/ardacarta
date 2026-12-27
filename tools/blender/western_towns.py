"""Rohan, Bree and the towns of the North, built with the cities' yard (city_kit.py): timber halls under golden thatch with
carved gables, Bree's stone cottages, Lake-town on its piles, and the common towns, villages and havens of Gondor, Rohan
and the Northmen. Designs from the text only (each function names its chapters)."""
import math

import city_kit as K
import make_map_free as F
from city_kit import Plots, Style, obox
from gondor_cities import GONDOR, GRASS, PAVING, ROOFS, ROOFS_LOW
from make_map_free import (B, Frame, GOLD, GRASSP, GREENS, LIFT, P, PAINT, SLATE, STONE, THATCH, TIMBER, TURF, WHITE,  # noqa: F401
                           beam, chaikin, circle, cyl, faded, fbm, field, gable, house2, mul, prism, radial, ribbon, ring_wall, ship, smooth, tree)

TIMB = (0.56, 0.4, 0.27)
GOLDEN = [(0.95, 0.74, 0.4), (0.88, 0.67, 0.35), (0.74, 0.6, 0.42), (0.84, 0.64, 0.37), (0.98, 0.8, 0.48)]
ROHAN = Style(wall_mat=PAINT, walls=[(0.5, 0.33, 0.2), (0.42, 0.27, 0.165), (0.58, 0.4, 0.26), (0.36, 0.235, 0.15)], roof_mat=THATCH, roofs=GOLDEN, win="square",
              pitch=(47, 54), hip=0.0, chimney=0.0, dormer=0.0, storey=6.0, win_w=1.9, win_h=2.2, gap=5.6, door=(0.1, 0.07, 0.05), over=1.5, front=1.0)
RED, GREEN_, SUN = (0.62, 0.14, 0.08), (0.04, 0.2, 0.16), (0.93, 0.68, 0.24)


def rohan_house(b, f, W, D, H, S, carve=None, posts=True):
    """A house of the Mark: a stone footing, plank walls between carved posts, a deep thatch with a bound ridge, its
    gable to the way with painted barge-boards that cross above it like horns."""
    rng = b.rng
    turn = W > D * 1.25                                                       # (a broad plot: the long side to the way)
    if turn:
        f = Frame(*f(0, 0, 0), K._yaw(f) + math.pi / 2)
        W, D = D, W
    wc = mul(rng.choice(S.walls), rng.uniform(0.92, 1.05))
    rc = mul(rng.choice(S.roofs), rng.uniform(0.9, 1.06))
    pitch = rng.uniform(*S.pitch)
    obox(b, f, -W / 2 - 0.5, W / 2 + 0.5, -5, 1.3, -D / 2 - 0.5, D / 2 + 0.5, PAINT, (0.6, 0.55, 0.47))
    ry = K.house(b, f, W, D, H, S, wc=wc, rc=rc, gable_front=True, hipped=False, pitch=pitch, wins=(True, False, True, True), chim=False, dorm=False, every=0.85)
    paint = carve or rng.choice([RED, SUN, SUN, GREEN_, (0.86, 0.8, 0.66)])
    t = math.tan(math.radians(pitch))
    for s in (-1, 1):
        for w in (-1, 1):
            zc = w * (D / 2 + S.over + 0.15)
            e = f(s * (W / 2 + S.over + 0.3), H - (S.over + 0.3) * t, zc)
            beam(b, e, f(-s * 1.5, ry + 1.5 * t, zc), 0.55, PAINT, paint)
        if posts:
            for w in (-D / 2, 0, D / 2):
                obox(b, f, s * W / 2 - 0.55, s * W / 2 + 0.55, 0, H - 0.3, w - 0.55, w + 0.55, PAINT, mul(wc, 0.62), top=False)
    obox(b, f, -0.8, 0.8, ry - 0.7, ry + 0.5, -D / 2 - S.over, D / 2 + S.over, THATCH, mul(rc, 0.68))
    if rng.random() < 0.6:
        obox(b, f, -1.1, 1.1, ry - 0.4, ry + 2.0, -1.8, 1.8, PAINT, mul(TIMB, 0.7), top=False)
        K.roof_gable(b, Frame(*f(0, ry, 0), K._yaw(f)), 2.6, 4.0, 2.0, 45, THATCH, mul(rc, 0.85), PAINT, mul(TIMB, 0.7), 0.5, along=False)
    return ry


def meduseld(b, x, yt, z):
    """TT III-6: the golden hall upon its green terrace: a roof that shone like gold from far away, door-posts gilded, carved pillars, woven banners."""
    f = Frame(x, yt, z, 0)
    G, W1 = (1.0, 0.9, 0.62), (0.52, 0.37, 0.25)
    obox(b, f, -29, 29, -3, 3.2, -52, 50, PAINT, (0.72, 0.68, 0.6))
    obox(b, f, -27, 27, 3.2, 5.0, -50, 48, PAINT, (0.8, 0.76, 0.68))
    # the low aisles, their eaves, windows between gilded posts
    obox(b, f, -23, 23, 5, 14, -46, 42, PAINT, (0.44, 0.29, 0.18), top=False)
    for s in (-1, 1):
        b.face([f(s * 13, 21.5, -49), f(s * 13, 21.5, 45), f(s * 25.6, 12.2, 45), f(s * 25.6, 12.2, -49)], GOLD, mul(G, 1.0 if s > 0 else 0.92), d=(s, 1.4, 0))
        for i in range(12):
            w = -46 + i * 8
            obox(b, f, s * 23.3 - 0.8, s * 23.3 + 0.8, 5, 14.4, w - 0.8, w + 0.8, GOLD, (1.0, 0.86, 0.56), top=False)
            if i < 11:
                K.pane(b, lambda q, y, o, s=s, w=w: f(s * (23 + o), y, w + 4 - s * q), 0, 7.2, 2.6, 4.6, "arch", 0.3)
        beam(b, f(s * 25.6, 12.2, -49), f(s * 25.6, 12.2, 45), 0.6, PAINT, RED)
    # the nave: a clerestory of windows, the great roof in two folds, its ridge bound and carved
    obox(b, f, -13.5, 13.5, 14, 26, -46, 42, PAINT, (0.5, 0.33, 0.2), top=False)
    for s in (-1, 1):
        for i in range(11):
            K.pane(b, lambda q, y, o, s=s, i=i: f(s * (13.5 + o), y, -42 + i * 8 - s * q), 0, 21.8, 2.2, 3.4, "arch", 0.3)
    t = math.tan(math.radians(54))
    ry = 26 + 13.5 * t
    for s in (-1, 1):
        b.face([f(s * 16.4, 26 - 2.9 * t, -50), f(s * 16.4, 26 - 2.9 * t, 46), f(0, ry, 46), f(0, ry, -50)], GOLD, mul(G, 1.02 if s > 0 else 0.93), d=(s, 1, 0))
        for k in range(1, 12):                                                 # the thatch bound down in ropes
            w = -50 + k * 8
            beam(b, f(s * 16.2, 26 - 2.7 * t + 0.2, w), f(0, ry + 0.2, w), 0.28, GOLD, (0.8, 0.6, 0.32))
    obox(b, f, -1.3, 1.3, ry - 1, ry + 1.0, -51, 47, GOLD, (0.86, 0.62, 0.3))
    for w in (-46, 42):
        sg = 1 if w > 0 else -1
        b.face([f(-13.5, 26, w), f(13.5, 26, w), f(0, ry, w)], PAINT, (0.55, 0.36, 0.22), d=(0, 0, sg))
        for s in (-1, 1):
            beam(b, f(s * 17.4, 26 - 3.9 * t, w + sg * 4.4), f(-s * 5.2, ry + 5.2 * t, w + sg * 4.4), 1.05, GOLD, (1.0, 0.84, 0.5))
            beam(b, f(s * 11, 26.6, w + sg * 0.4), f(0, 26.6, w + sg * 0.4), 0.5, PAINT, RED)
            beam(b, f(s * 6.5, 26.6, w + sg * 0.4), f(0, ry - 6, w + sg * 0.4), 0.42, GOLD, (1.0, 0.84, 0.5))
        K.pane(b, lambda q, y, o: f(sg * q, y, w + sg * o), 0, 28.5, 3.2, 5.6, "arch", 0.35)
    obox(b, f, -2.2, 2.2, ry - 1, ry + 4.4, -14, -4, PAINT, (0.38, 0.25, 0.16), top=False)        # the louver over the hearth
    K.roof_gable(b, Frame(*f(0, ry, -9), 0), 5.4, 11, 4.4, 50, GOLD, G, PAINT, (0.38, 0.25, 0.16), 0.9, along=False)
    # the porch: gilded pillars, a carved gable, the dark doors
    obox(b, f, -10, 10, 5, 17, 42, 48, PAINT, (0.44, 0.29, 0.18), top=False)
    K.roof_gable(b, Frame(*f(0, 0, 46), 0), 21, 13, 17, 50, GOLD, G, PAINT, (0.55, 0.36, 0.22), 1.6, along=False)
    for s in (-1, 1):
        beam(b, f(s * 12.4, 15, 54.4), f(-s * 2.6, 17 + 10.5 * 1.19 + 3.4, 54.4), 0.7, GOLD, (1.0, 0.84, 0.5))
        for u in (3.6, 9.2):
            cyl(b, *[f(s * u, 0, 51.2).x, f(0, 0, 51.2).z], 0.95, yt + 5, yt + 17, 6, GOLD, (1.0, 0.86, 0.55), top=False)
        K.banner(b, *f(s * 16, 5, 49), 17, GREEN_, L=9, W=4.6, yaw=0.9)
    K.pane(b, lambda q, y, o: f(q, y, 48 + o), 0, 5, 5.4, 9.5, "arch", 0.3, (0.09, 0.06, 0.05))
    return ry


def edoras():
    """TT III-6: a green hill girdled by a dike, a mighty wall and a thorny fence; within, the
    roofs of houses; a broad way paved with hewn stones winding up in short flights of steps
    past many wooden houses, a stream in a stone channel beside it; at the crown a green
    terrace under a high platform, a spring in a horse's-head stone falling into a basin at its
    foot, a high broad stair with stone-hewn seats at the top step; on the platform the great
    hall Meduseld, its roof seeming thatched with gold, its door-posts gilded, gables carved."""
    b = B(702)
    rng = b.rng
    TOP = 96.0
    # Terraced profile (radius, height): the platform, the green terrace, house ledges and steep
    # banks between them, the wall's bank, the dike and the plain.
    PR = [(0, TOP), (52, TOP), (60, TOP - 12), (74, TOP - 24), (100, TOP - 29), (110, TOP - 38), (120, TOP - 47),
          (148, TOP - 52), (158, TOP - 60), (168, TOP - 68), (196, TOP - 72), (205, TOP - 79), (214, TOP - 85),
          (230, TOP - 88), (237, 14), (246, 5), (254, -7), (262, 1), (272, 0)]
    LEDGES = [(74, 100), (120, 148), (168, 196), (214, 230)]

    def prof(r):
        for (r0, y0), (r1, y1) in zip(PR[:-1], PR[1:]):
            if r <= r1:
                return y0 + (y1 - y0) * (r - r0) / (r1 - r0)
        return 0.0

    def wob(th, r):                    # the ledges wander a little; the platform and the wall stay round
        k = (0.09 * math.sin(2 * th + 0.7) + 0.05 * math.sin(3 * th + 2.1) + 0.03 * math.sin(5 * th + 0.3)
             + 0.02 * math.sin(7 * th + 1.9))
        return 1 + k * smooth(52, 80, r) * (1 - smooth(196, 226, r))

    def hill(x, z):
        r, th = math.hypot(x, z), math.atan2(x, z)
        r = r / wob(th, r / wob(th, r))
        return prof(r) + (1.2 * fbm(x, z, 40) - 0.6 if 52 < r < 250 else 0.0)

    def on_ledge(r):
        return any(a + 3 < r < c - 3 for a, c in LEDGES)

    # The paved way: up from the gate, winding across the ledges, climbing the banks in flights.
    road = [(0.0, 270.0), (0.0, 236.0), (10.0, 222.0), (24.0, 205.0), (20.0, 182.0), (-6.0, 162.0), (-20.0, 140.0),
            (-14.0, 116.0), (4.0, 96.0), (0.0, 80.0)]

    def seg_dist(x, z, pts):
        best = 1e9
        for (ax, az), (bx, bz) in zip(pts[:-1], pts[1:]):
            dx, dz = bx - ax, bz - az
            t = max(0.0, min(1.0, ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz)))
            best = min(best, math.hypot(x - ax - t * dx, z - az - t * dz))
        return best

    def paint_h(x, z, y, nrm):
        r = math.hypot(x, z)
        if 246 < r < 262:
            return GRASSP, (0.8, 0.86, 0.7)                       # the dike
        if r < 51:
            return PAINT, mul((0.8, 0.78, 0.72), 0.94 + 0.08 * fbm(x, z, 20))     # the paved platform
        steep = nrm.y < 0.86
        v = 0.92 + 0.12 * fbm(x, z, 45)
        return GRASSP, mul((1.0, 1.0, 0.94), v * (0.8 if steep else 1.04))
    rings = sorted({r for r, _ in PR} | {26, 87, 134, 182, 222})
    radial(b, 0, 0, 272, 0, 64, hill, paint_h, rings=rings, warp=wob)
    # The green wall: a turf rampart on the bank, the thorn fence of stakes on its crest.
    wall_y = prof(237)
    ring_wall(b, 0, 0, 236, -math.pi, math.pi, wall_y - 8, wall_y + 9, 10, GRASSP, (0.82, 0.9, 0.74), seg=14,
              gaps=[(0.0, 12)], inner_y0=wall_y - 2, inner_col=(0.7, 0.8, 0.62))
    for k in range(132):
        a = math.tau * (k + 0.5) / 132
        if abs(math.atan2(math.sin(a), math.cos(a))) * 236 < 16:
            continue
        x, z = P(a, 239)
        obox(b, Frame(x, wall_y + 8.5, z, a), -1.4, 1.4, 0, 4.6 + 1.2 * (k % 2), -0.7, 0.7, PAINT, (0.36, 0.27, 0.2),
             top=False)
    # The gate: two timber towers and a roofed gatehouse over the way.
    for sgn in (-1, 1):
        gx, gz = P(sgn * 16 / 236, 239)
        obox(b, Frame(gx, wall_y - 4, gz, 0), -6.5, 6.5, 0, 26, -6.5, 6.5, PAINT, (0.4, 0.265, 0.165), top=False)
        obox(b, Frame(gx, wall_y + 17, gz, 0), -7.6, 7.6, 0, 6.5, -7.6, 7.6, PAINT, (0.5, 0.34, 0.21))
        K.roof_hip(b, Frame(gx, wall_y + 23.5, gz, 0), 14, 14, 0, 54, THATCH, GOLDEN[0], 1.4)
        K.banner(b, gx, wall_y + 34, gz, 9, GREEN_, L=8, W=4, yaw=0.9)
    rohan_house(b, Frame(0, wall_y + 13, 239, 0), 26, 11, 5, ROHAN, carve=SUN)
    obox(b, Frame(0, wall_y - 2, 239, 0), -10, 10, 0, 14, -5.4, 5.4, PAINT, (0.12, 0.09, 0.07), top=False)  # gate doors
    # The way (hewn stone) and the stream in its stone channel beside it; flights of steps on the banks.
    ribbon(b, road, 9, hill, PAINT, (0.74, 0.7, 0.63), lift=0.3, step=4)
    stream = [(x + 9, z) for x, z in road[2:]] + [(17, 78)]
    ribbon(b, stream, 4.2, hill, PAINT, (0.66, 0.64, 0.6), lift=0.5, step=4)
    ribbon(b, stream, 2.4, hill, PAINT, (0.36, 0.6, 0.82), lift=0.7, step=4)
    for (ax, az), (bx, bz) in zip(road[:-1], road[1:]):
        L = math.hypot(bx - ax, bz - az)
        for k in range(int(L / 3.4)):
            t = (k + 0.5) * 3.4 / L
            x, z = ax + (bx - ax) * t, az + (bz - az) * t
            rr_ = math.hypot(x, z) / wob(math.atan2(x, z), math.hypot(x, z))
            if not on_ledge(rr_) and 76 < rr_ < 232:
                obox(b, Frame(x, hill(x, z) + 0.2, z, math.atan2(bx - ax, bz - az)), -4.8, 4.8, -2.4, 1.4, -1.6, 1.6,
                     PAINT, (0.8, 0.77, 0.7))
    # Houses of timber, thatched or turfed, ridges along the ledges, the dark doors to the way.
    # (in clusters about yards and greens, some gable-on to the lane and some broadside: full even rings read as a target
    # from the air)
    plots, placed = Plots(), []
    y = lambda x, z: hill(x, z) + LIFT                                         # noqa: E731
    lane = [P(a, 87 * wob(a, 87)) for a in [0.35 + 5.6 * i / 40 for i in range(41)]]
    K.pave(b, lane, 4.5, y, (0.46, 0.38, 0.25), PAINT, 0.35, step=8)
    for r0, a0, a1 in ((134, -2.5, 2.9), (182, -2.9, 2.4)):
        K.pave(b, [P(a, r0 * wob(a, r0)) for a in [a0 + (a1 - a0) * i / 60 for i in range(61)]], 5, y, (0.46, 0.38, 0.25), PAINT, 0.35, step=8)
    for li, (lo, hi) in enumerate(LEDGES):
        rows = [lo + 6, hi - 6] if hi - lo > 20 else [(lo + hi) / 2]
        for ri, rr in enumerate(rows):
            th = rng.uniform(0, 0.2)
            while th < math.tau - 0.05:
                broad = rng.random() < 0.45
                w, d = (rng.uniform(17, 24), rng.uniform(10.5, 12.5)) if broad else (rng.uniform(10, 12.5), rng.uniform(14, 19))
                tc = th + w / 2 / rr
                th += (w + rng.uniform(1.0, 5.0)) / rr
                green = fbm(200 + 90 * math.sin(tc), 90 * math.cos(tc) + 57 * li, 46, 2, 3.0)       # greens and folds among the houses
                if green > (0.12 if len(rows) > 1 else -0.12) or rng.random() < 0.08:
                    continue
                x, z = P(tc, (rr + rng.uniform(-2.5, 2.5)) * wob(tc, rr))
                turn_ = rng.gauss(0, 0.13)
                if seg_dist(x, z, road) < 8 + d / 2 or seg_dist(x, z, stream) < 4 + d / 2 or not plots.take(x, z, w * 0.95, d * 0.9, tc + turn_):
                    continue
                placed.append((x, z))
                g = Frame(x, hill(x, z) - 0.2, z, (tc if ri == 0 or hi - lo < 20 else tc + math.pi) + turn_)
                rohan_house(b, g, w, d, rng.uniform(5.4, 7.8), ROHAN)
    # The crown: the platform walled in stone above the green terrace; Meduseld upon it.
    yt = TOP + LIFT
    prism(b, circle(0, 0, 52, 28), TOP - 14, yt + 1.4, PAINT, (0.8, 0.78, 0.72), top=False)
    meduseld(b, 0, yt, -4)
    # The stair up the green terrace, stone seats either side of its topmost step.
    for k in range(8):
        z = 52.5 + k * 3.0
        obox(b, Frame(0, hill(0, z + 1.5) - 0.2, z + 1.5, 0), -10, 10, -3.0, 1.2, -1.5, 1.5, PAINT, (0.84, 0.82, 0.77))
    for sgn in (-1, 1):
        obox(b, Frame(sgn * 13, yt, 51, 0), -2.5, 2.5, 0, 2.6, -2, 2, PAINT, (0.78, 0.76, 0.7))
        beam(b, (sgn * 11.2, hill(0, 54) + 1.2, 52), (sgn * 11.2, hill(0, 76) + 1.4, 76.5), 0.9, PAINT, (0.8, 0.78, 0.72))
    # The spring in the horse's-head stone and the wide basin at the terrace's foot.
    bx, bz = 17, 78
    by = hill(bx, bz)
    cyl(b, bx, bz, 7, by - 1, by + 1.8, 12, PAINT, (0.8, 0.78, 0.72), top=False)
    b.face([(x, by + 1.9, z) for x, z in circle(bx, bz, 6.4, 12)], PAINT, (0.42, 0.66, 0.86), d=(0, 1, 0))
    obox(b, Frame(bx, by, bz - 8, 0), -1.6, 1.6, 0, 6, -1.6, 1.6, PAINT, (0.8, 0.78, 0.72))
    for _ in range(170):
        x, z = rng.uniform(-235, 235), rng.uniform(-235, 235)
        r = math.hypot(x, z)
        r = r / wob(math.atan2(x, z), r)
        if 74 < r < 233 and seg_dist(x, z, road) > 12 and plots.take(x, z, 9, 9, 0):
            tree(b, x, hill(x, z), z, rng.uniform(9, 13), rng.uniform(3.8, 5.2), rng.choice(GREENS), mat=PAINT)
    # The barrows of the kings beside the way below the hill (TT III-6): many mounds, high and green, nine on one
    # side of the road and seven on the other; on their western sides the grass white as with drifted snow, the
    # small flowers of simbelmynë like countless stars in the turf.
    for side, n in ((-1, 9), (1, 7)):
        for k in range(n):
            mz = 300 + k * (230 / (n - 1)) + (10 if side > 0 else 0)
            mx = side * (48 + 6 * math.sin(k * 1.7))
            r = rng.uniform(19, 23)
            h = rng.uniform(14, 18)
            rings = []
            for i_r, (rr, yy) in enumerate([(0, h), (0.45, h * 0.86), (0.75, h * 0.55), (1.0, 0.0), (1.08, -8.0)]):
                rings.append([(mx + r * rr * math.cos(t), yy, mz + r * rr * math.sin(t)) for t in [math.tau * q / 14 for q in range(14)]])
            for ra, rb in zip(rings[:-1], rings[1:]):
                for q in range(14):
                    q2 = (q + 1) % 14
                    quad = [ra[q], ra[q2], rb[q2], rb[q]]
                    if ra[q] == ra[q2]:
                        quad = [ra[q], rb[q2], rb[q]]
                    b.face(quad, PAINT, mul(GRASS, rng.uniform(0.86, 1.04)), away=(mx, -20, mz))
            for _ in range(46):                                    # simbelmynë on the western side
                t = rng.uniform(-math.pi * 0.45, math.pi * 0.45)       # (Edoras faces south: the model's -X is west)
                rr = rng.uniform(0.25, 0.95)
                yy = h * (1 - rr * rr) ** 0.6 + 0.25
                fx_, fz_ = mx - r * rr * abs(math.cos(t)), mz + r * rr * math.sin(t)
                b.face([(fx_ - 1.1, yy, fz_), (fx_, yy, fz_ - 1.1), (fx_ + 1.1, yy, fz_), (fx_, yy, fz_ + 1.1)], PAINT,
                       (0.95, 0.96, 0.98), d=(0, 1, 0))
    return b, (540, 540), 140


def bree():
    """FR I-9: about a hundred stone houses of the Big Folk on the hill's western side, a
    deep dike with a thick hedge running in more than half a circle from the hill and back,
    gates where the Road crosses, and the big inn of the Prancing Pony."""
    b = B(708)
    rng = b.rng

    def raw(x, z):
        # A rounded hill rising to the east (-Z), the town on its western side: an oval that falls
        # away well inside the plate on every side, so it never ends square.
        d = math.hypot(x / 215.0, (z + 150) / 185.0)
        y = 60 * (1 - smooth(0.1, 1.05, d)) ** 1.15 + 6 * fbm(x, z, 60, 4, 4.0) * (1 - smooth(0.9, 1.25, d))
        r = math.hypot(x, z - 10)
        y -= 6 * math.exp(-((r - 232) / 6) ** 2) * (z > -80)        # the dike
        if abs(z - 120) < 8:
            y = min(y, 1.0)                                          # the Road
        return y - 1
    hill = faded(raw, -270, 270, -300, 270, 140)    # a long fall: the hill must not end in a wall at the edge

    # (no ground of its own: the map raises Bree-hill itself, heroes.js OVER_PAD, and the piece's turf was never seen)
    # The hedge on the inner side of the dike, more than half a circle from the hill and back: thick and dark, so it
    # draws the village's bound on the map (a thin low ring read as a pencil line).
    # (hedge and trees in thatch, a "hard" material: the atlas lets every softer one of this piece give way to the
    # map's own Bree-hill, settlements.js GROUND_ALL; the straw's grain tinted green reads as leaves)
    ring_wall(b, 0, 10, 222, -1.95, 1.95, -2, 9, 8, THATCH, (0.2, 0.32, 0.12), seg=12, gaps=[(-1.25, 9), (1.25, 9)])
    for th in (-1.25, 1.25):                                          # gates where the Road passes the hedge
        gx, gz = P(th, 222, 0, 10)
        for s in (-1, 1):
            obox(b, Frame(gx + s * 7, hill(gx, gz), gz, th), -1.6, 1.6, -2, 11, -1.6, 1.6, STONE, (0.75, 0.66, 0.55))
        obox(b, Frame(gx, hill(gx, gz) + 9, gz, th), -8.6, 8.6, 0, 1.6, -1.1, 1.1, STONE, (0.75, 0.66, 0.55))
        obox(b, Frame(gx, hill(gx, gz), gz, th), -5.4, 5.4, -1, 7.5, -0.3, 0.3, THATCH, (0.34, 0.24, 0.16))   # the gate
    # About a hundred stone houses of the Big Folk (FR I-9), in clusters along lanes that follow the hill's contours and
    # climb it, and along the Road by the inn; some under slate, more under thatch; gardens and orchards between them.
    def contour(dd, t0, t1, n=22):
        return [(215 * dd * math.sin(t), -150 + 185 * dd * math.cos(t)) for t in [t0 + (t1 - t0) * k / (n - 1) for k in range(n)]]
    plots = Plots()
    plots.add(20, 74, 78, 66, 0)
    plots.add(0, 120, 540, 11, 0)
    BR = Style(wall_mat=STONE, walls=[(0.98, 0.9, 0.78), (0.9, 0.82, 0.7), (1.0, 0.95, 0.86), (0.86, 0.76, 0.64)], roof_mat=THATCH, roofs=[(0.92, 0.78, 0.55), (0.8, 0.66, 0.47), (0.7, 0.58, 0.44), (0.98, 0.84, 0.58)],
               win="square", pitch=(47, 55), hip=0.45, chimney=0.95, dormer=0.35, storey=5.0, win_w=1.9, win_h=2.2, gap=4.8, door=(0.32, 0.1, 0.06), over=1.3, front=0.25)
    BS = Style(wall_mat=STONE, walls=BR.walls, roof_mat=SLATE, roofs=[(0.72, 0.7, 0.72), (0.62, 0.6, 0.62), (0.78, 0.66, 0.58)], win="square", pitch=(42, 50), hip=0.15,
               chimney=1.0, dormer=0.4, storey=5.0, win_w=1.9, win_h=2.4, gap=4.8, door=(0.1, 0.2, 0.3), over=0.9, front=0.35)
    y = lambda x, z: hill(x, z) + LIFT                                          # noqa: E731
    WAY = (0.62, 0.52, 0.38)

    def cottage(b_, f, w, d, h, S):
        S = BS if rng.random() < 0.36 else BR
        (K.wing_house if w > 15 and rng.random() < 0.5 else K.house)(b_, f, w, d, h, S)
    ok = lambda x, z: math.hypot(x, z - 10) < 206 and z > -150                    # noqa: E731
    road_ = [(-216, 120), (-120, 120), (-40, 120), (60, 120), (140, 120), (216, 120)]
    K.street(b, road_, BR, plots, y, width=12, W=(12, 17), D=(10, 12), H=(6, 9.5), ok=ok, gap=(2, 9), miss=0.12, build=cottage, paving=None)
    for pts, m in ((contour(0.98, -1.0, 1.0), 0.16), (contour(0.76, -1.05, 1.05), 0.12), (contour(0.55, -1.15, 1.15), 0.16), ([(2, 112), (-6, 60), (4, 10), (-6, -40), (0, -88)], 0.1),
                   ([(-118, 116), (-112, 60), (-128, 6)], 0.2), ([(122, 116), (116, 60), (130, 4)], 0.2), (chaikin([(-170, 156), (-60, 178), (60, 176), (170, 152)], 2), 0.3)):
        K.pave(b, pts, 5.5, y, WAY, STONE, 0.5, step=9)
        K.street(b, pts, BR, plots, y, width=6, W=(10, 16), D=(9, 12), H=(5, 8), ok=ok, gap=(1.5, 11), miss=m, build=cottage, paving=None)
    # The Prancing Pony (FR I-9): a big inn, its front on the Road, two wings running back on land partly cut out of
    # the hill's lower slopes, so that at the rear the second-floor windows were level with the ground; a wide arch
    # into the courtyard between the wings; its sign over the door.
    iy = hill(20, 96) + LIFT
    PW, PR_ = (1.0, 0.95, 0.86), (0.66, 0.62, 0.62)
    IN = Style(wall_mat=STONE, walls=[PW], roof_mat=SLATE, roofs=[PR_], win="square", pitch=(46, 46), hip=0, chimney=1, dormer=1, storey=5.4, win_w=2.0, win_h=2.6, gap=5.0)
    K.house(b, Frame(20, iy, 97, 0), 56, 15, 15.5, IN, gable_front=False, hipped=False, chim=True, dorm=True, door=False)
    for s in (-1, 1):
        K.house(b, Frame(20 + s * 20.5, iy, 68, s * math.pi / 2), 46, 13, 14, IN, gable_front=False, hipped=False, chim=True, dorm=True)
        K.house(b, Frame(20 + s * 20.5, iy, 98.5, 0), 14, 15, 16.5, IN, gable_front=True, hipped=False, chim=False, door=False)
    K.pane(b, lambda q, v, o: F.Vector((20 + q, iy + v, 104.6 + o)), 0, -0.5, 9, 10.5, "round", 0.35, (0.07, 0.06, 0.05), STONE)
    K.pave(b, [(20, 104), (20, 116)], 12, y, WAY, STONE, 0.6)
    obox(b, Frame(8, iy, 107, 0), -0.4, 0.4, 0, 12, -0.4, 0.4, STONE, (0.36, 0.26, 0.18))
    obox(b, Frame(8, iy + 11, 109, 0), -0.3, 0.3, 0, 0.6, -2.6, 2.2, STONE, (0.36, 0.26, 0.18))
    obox(b, Frame(8, iy + 6.6, 109, 0), -0.25, 0.25, 0, 4.2, -2.2, 2.2, THATCH, (1.0, 0.8, 0.42))          # the sign: a fat white pony on its hind legs
    obox(b, Frame(8, iy + 7.4, 109, 0), -0.4, 0.4, 0, 2.4, -0.9, 0.9, STONE, (1.2, 1.18, 1.1))
    obox(b, Frame(20, iy, 72, 0), -13, 13, 0, 0.5, -20, 18, STONE, (0.7, 0.62, 0.5))
    for q in range(5):                                                            # barrels and a cart in the yard
        cyl(b, 12 + q * 3.4, 60 + (q % 2) * 5, 1.1, iy, iy + 2.6, 7, THATCH, (0.5, 0.34, 0.2))
    # gardens and trees up on the hill behind the houses, and along the hedge
    for _ in range(130):
        x, z = rng.uniform(-210, 210), rng.uniform(-300, 225)
        r_ = math.hypot(x, z - 10)
        if not plots.free(x, z, 9, 9, 0) or abs(z - 120) < 13:
            continue
        if r_ < 205 and z > -120 and rng.random() < 0.35:
            continue
        tree(b, x, hill(x, z), z, rng.uniform(10, 16), rng.uniform(4, 6.4), mul(rng.choice(GREENS), 0.9), mat=THATCH,
             trunk_mat=STONE, trunk_col=(0.5, 0.4, 0.3), kind=rng.choice(["round", "round", "tall"]))
    return b, (540, 570), 70


def lake_town():
    """Hobbit ch. 10 and 14: Esgaroth, built out on the lake on huge piles of forest trees in a
    calm bay, joined to the shore by a great wooden bridge with a gate at the town's end; in the
    middle the market-pool, a wide circle of quiet water ringed by tall piles bearing the greater
    houses and by long wooden quays with steps and ladders down to the water; the Master's great
    house; boats. Timber decks over canals, houses crowded together, piles everywhere."""
    b = B(709)
    rng = b.rng
    DY = 6.0                                                         # deck top
    RP = 36.0                                                        # the market-pool
    NS = 7
    CAN = [math.tau * k / NS + 0.22 for k in range(NS)]              # radial canals between the quarters
    WOOD, DARK = (0.95, 0.8, 0.63), (0.52, 0.41, 0.31)
    LT = Style(wall_mat=TIMBER, walls=[(1.0, 0.82, 0.62), (0.86, 0.68, 0.5), (1.1, 0.95, 0.78), (0.95, 0.72, 0.52), (0.8, 0.72, 0.62)], roof_mat=SLATE,
               roofs=[(0.5, 0.31, 0.23), (0.4, 0.34, 0.33), (0.46, 0.28, 0.2), (0.42, 0.37, 0.32), (0.36, 0.29, 0.26)], win="square", pitch=(48, 58), hip=0.08, chimney=0.55, dormer=0.4, storey=5.0,
               win_w=1.8, win_h=2.3, gap=4.6, door=(0.14, 0.09, 0.06), over=1.1, front=0.7)
    LH = Style(**{**LT.__dict__, "roof_mat": THATCH, "roofs": [(0.9, 0.74, 0.5), (0.74, 0.6, 0.42), (0.66, 0.54, 0.4)], "dormer": 0.0, "trim_mat": None})

    def r_out(th):
        return 116 + 13 * math.sin(3 * th + 1.0) + 7 * math.sin(5 * th + 0.4)

    def canal_dist(x, z):
        best = 1e9
        for c in CAN:
            ux, uz = math.sin(c), math.cos(c)
            t = x * ux + z * uz
            if t > 0:
                best = min(best, abs(x * uz - z * ux))
        return best

    # The quarters: timber decks on piles, a skirt of planking, piles along every edge.
    for k in range(NS):
        a0, a1 = CAN[k], CAN[(k + 1) % NS] + (math.tau if k == NS - 1 else 0)
        inner = [P(a0 + 4.5 / RP + (a1 - a0 - 9 / RP) * i / 8, RP) for i in range(9)]
        outer = []
        for i in range(13):
            th = a0 + 4.5 / 110 + (a1 - a0 - 9 / 110) * (12 - i) / 12
            outer.append(P(th, r_out(th)))
        poly = inner + outer
        b.face([(x, DY, z) for x, z in poly], TIMBER, mul(WOOD, rng.uniform(0.92, 1.04)), d=(0, 1, 0))
        n = len(poly)
        cx = sum(p[0] for p in poly) / n
        cz = sum(p[1] for p in poly) / n
        for i in range(n):
            p0, p1 = poly[i], poly[(i + 1) % n]
            b.face([(p0[0], DY - 1.4, p0[1]), (p1[0], DY - 1.4, p1[1]), (p1[0], DY, p1[1]), (p0[0], DY, p0[1])], TIMBER,
                   mul(WOOD, 0.8), away=(cx, DY, cz))
            L = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
            for j in range(max(1, int(L / 6.5))):
                t = (j + 0.5) / max(1, int(L / 6.5))
                x, z = p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t
                obox(b, Frame(x, 0, z, 0), -0.8, 0.8, -10, DY - 1.4, -0.8, 0.8, TIMBER, DARK, top=False)
    # Walkways over the canals: at the quay ring and further out.
    for c in CAN:
        for r in (RP + 5, 78):
            x, z = P(c, r)
            obox(b, Frame(x, DY - 0.5, z, c + math.pi / 2), -2.2, 2.2, -0.6, 0.5, -6.5, 6.5, TIMBER, mul(WOOD, 0.95))
            for s in (-1, 1):
                obox(b, Frame(x, DY - 0.5, z, c + math.pi / 2), s * 2.2 - 0.25, s * 2.2 + 0.25, 0.5, 1.6, -6.5, 6.5,
                     TIMBER, DARK, top=False)
    # The quays round the pool: steps and ladders down to the water.
    for k in range(14):
        th = math.tau * (k + 0.5) / 14
        if min(abs(math.atan2(math.sin(th - c), math.cos(th - c))) for c in CAN) * RP < 9:
            continue
        x, z = P(th, RP - 2)
        f = Frame(x, 0, z, th)
        for s in range(3):
            obox(b, f, -2.4, 2.4, LIFT, DY - 1.5 - s * 1.6, -s * 1.6 - 1.6, -s * 1.6, TIMBER, mul(WOOD, 0.9))
    # The greater houses on tall piles round the market-pool.
    big = []
    for k in range(NS):
        th = (CAN[k] + CAN[(k + 1) % NS] + (math.tau if k == NS - 1 else 0)) / 2
        if abs(math.atan2(math.sin(th - math.pi), math.cos(th - math.pi))) < 0.5:
            continue                                                  # the Master's side
        x, z = P(th, RP + 13)
        big.append((x, z))
        f = Frame(x, DY + 4, z, th)
        for u, w in ((-6, -7), (6, -7), (-6, 7), (6, 7)):
            obox(b, f, u - 0.9, u + 0.9, -(DY + 14), 0, w - 0.9, w + 0.9, TIMBER, DARK, top=False)
        obox(b, f, -7.5, 7.5, -0.8, 0, -8.5, 8.5, TIMBER, mul(WOOD, 0.9))
        K.house(b, Frame(x, DY + 4, z, th + math.pi), 17, 15, rng.uniform(11, 14), LT, base=-0.5, gable_front=True, hipped=False, chim=True)
        for u in (-1, 1):                                             # a gallery over the pool
            obox(b, f, u * 6.4 - 0.4, u * 6.4 + 0.4, 0, 4.4, -10.6, -9.8, TIMBER, DARK, top=False)
        obox(b, f, -7.2, 7.2, 4.4, 5.0, -11, -7, TIMBER, mul(WOOD, 0.8))
    # The Master's great house on the landward side of the pool, its porch on the quay.
    mx, mz = P(math.pi, RP + 22)
    mf = Frame(mx, DY, mz, 0)
    GR = Style(wall_mat=TIMBER, walls=[(1.15, 0.95, 0.74)], roof_mat=SLATE, roofs=[(0.6, 0.3, 0.21)], win="square", pitch=(52, 52), hip=0, chimney=1, dormer=1, storey=5.4, win_w=2.1, win_h=2.8,
               gap=4.8, door=(0.1, 0.07, 0.05), over=1.3)
    K.house(b, mf, 40, 20, 17, GR, base=-1, gable_front=False, hipped=False, chim=True, dorm=True)
    for s in (-1, 1):
        K.house(b, Frame(mx + s * 14, DY, mz + 3, 0), 12, 20, 18.5, GR, base=-1, gable_front=True, hipped=False, chim=False, dorm=False)
    K.square_tower(b, Frame(mx, DY, mz - 4, 0), 10, 33, GR, rc=(0.6, 0.3, 0.21), wc=(1.1, 0.9, 0.7), base=-1, crown=False)
    K.banner(b, mx, DY + 47, mz - 4, 8, (0.16, 0.34, 0.5), L=8, W=4)
    obox(b, Frame(mx, DY, mz + 16, 0), -9, 9, 5.6, 6.3, -4, 4, TIMBER, mul(WOOD, 0.8))
    for u in (-8, -3, 3, 8):
        obox(b, Frame(mx + u, DY, mz + 19.4, 0), -0.5, 0.5, 0, 5.8, -0.5, 0.5, TIMBER, DARK, top=False)
    # Houses crowded on the quarters, ridges along the lanes, thatch and shingles.
    placed = [(mx, mz, 25)] + [(x, z, 13) for x, z in big]
    for ring_r in (55, 68, 81, 94, 107, 120, 132):
        th = rng.uniform(0, 0.3)
        while th < math.tau:
            w, d = rng.uniform(9, 12), rng.uniform(11, 16)
            th += (w + rng.uniform(2.0, 4.0)) / ring_r
            x, z = P(th, ring_r + rng.uniform(-1.5, 1.5))
            if ring_r > r_out(th) - 8 or canal_dist(x, z) < 9.5:
                continue
            if any(math.hypot(x - px, z - pz) < pr + 5.5 for px, pz, pr in placed):
                continue
            placed.append((x, z, 6))
            K.house(b, Frame(x, DY, z, th + (0 if rng.random() < 0.5 else math.pi)), w * 1.05, d * 0.98, rng.uniform(7.5, 12.5), LT if rng.random() < 0.66 else LH, base=-0.5, hipped=False, every=0.8)
    # The great bridge to the shore, the gate at the town's end.
    z0 = -r_out(math.pi) + 2
    for k in range(42):                                                  # out to the shore, as long as v1's
        z = z0 - 4 - k * 8
        obox(b, Frame(0, DY - 0.6, z, 0), -4, 4, -0.8, 0, -4, 4, TIMBER, mul(WOOD, 0.92))
        if k % 2 == 0:
            for s in (-1, 1):
                obox(b, Frame(s * 3.6, 0, z, 0), -0.8, 0.8, -10, DY - 1.4, -0.8, 0.8, TIMBER, DARK, top=False)
    for s in (-1, 1):
        obox(b, Frame(s * 8.5, DY, z0 - 6, 0), -3.5, 3.5, -1, 12, -3.5, 3.5, TIMBER, mul(WOOD, 0.85), top=False)
        K.roof_hip(b, Frame(s * 8.5, DY + 12, z0 - 6, 0), 7.4, 7.4, 0, 60, SLATE, (0.5, 0.31, 0.23), 0.8)
    K.house(b, Frame(0, DY + 8, z0 - 6, math.pi), 22, 7, 5, LT, base=0, gable_front=False, hipped=False, door=False, chim=False, dorm=False)
    for i in range(26):                                               # wares, nets and barrels on the quays
        th = rng.uniform(0, math.tau)
        x, z = P(th, RP + rng.uniform(1.5, 5))
        if canal_dist(x, z) > 6:
            cyl(b, x, z, 0.8, DY, DY + 1.9, 6, TIMBER, (0.7, 0.5, 0.32))
    # Boats on the pool and about the town.
    for x, z, yaw, L in ((10, 6, 0.6, 12), (-14, -8, 2.2, 10), (16, -16, 1.4, 9), (-6, 20, 1.9, 9), (128, -66, 0.9, 13), (-136, 70, 0.4, 15), (96, 118, 2.4, 12), (150, 40, 0.4, 16), (-120, 120, 1.0, 14),
                         (60, 150, -0.3, 15), (-150, -30, 1.8, 13), (40, -150, 2.6, 12)):
        ship(b, x, LIFT - 0.6, z, yaw, L, hull_col=(0.5, 0.38, 0.28), sail_col=(0.86, 0.8, 0.64), mat=PAINT)
    return b, (360, 640), 30


def _green_ground(b, R, bumps=1.0):
    return F._ground_disc(b, R, (0.95, 1.0, 0.85), mat=TURF, bumps=bumps)


def _trees(b, plots, n, R0, R1, y=lambda x, z: 0.0, h=(9, 14), kinds=("round", "round", "tall"), ok=None):
    rng = b.rng
    for _ in range(n):
        x, z = P(rng.uniform(0, math.tau), rng.uniform(R0, R1))
        if (ok is None or ok(x, z)) and plots.take(x, z, 8, 8, 0):
            tree(b, x, y(x, z), z, rng.uniform(*h), rng.uniform(3.6, 5.4), rng.choice(GREENS), kind=rng.choice(kinds))


def town_gondor():
    """A walled town of Gondor: round towers and a gate, a market square with its fountain before the lord's hall and
    keep, two ring streets of tiled and slated houses with gardens between."""
    b = B(801)
    rng = b.rng
    st = Style(**{**GONDOR, "roofs": ROOFS + ROOFS_LOW})
    y = lambda x, z: 0.8                                                      # noqa: E731
    pts = K.ring_pts(0, 0, 150, 0, math.tau, 12)[:-1]
    pts = [P(math.tau * (i + 0.5) / 12, 152) for i in range(12)]
    K.plate(b, pts, 0.8, WHITE, PAVING, skirt=-7, cells=36)
    loop = pts[::-1]
    K.wall_loop(b, loop, y, 13, 6, st, closed=True, tower_r=7.5, tower_h=22, roof=ROOFS, ext=0.6, merlon=9, n=8, slits=0)
    for a in (0.0, math.pi):
        x, z = P(a, 149)
        K.gatehouse(b, Frame(x, 0.8, z, a), 36, 21, st, depth=14, tower_r=7.5, roof=ROOFS_LOW[0], arch_w=9, n=8)
    plots = Plots()
    plots.add(0, -6, 74, 82, 0)
    plots.add(0, 90, 12, 130, 0)
    plots.add(0, -100, 12, 110, 0)
    K.pave(b, [(0, 146), (0, 34)], 11, y, (0.88, 0.8, 0.67), WHITE)
    K.pave(b, [(0, -46), (0, -146)], 11, y, (0.88, 0.8, 0.67), WHITE)
    K.disc(b, 0, 1.2, 14, 27, (0.92, 0.84, 0.71), 16, WHITE)
    K.fountain_(b, 0, 1.2, 16, 5.5, mat=WHITE)
    K.hall(b, Frame(-17, 0.8, -26, 0), 17, 34, 14, st, bays=3)
    K.square_tower(b, Frame(17, 0.8, -26, 0), 20, 40, st)
    K.banner(b, 17, 66, -26, 10, (0.95, 0.94, 0.92), L=11, W=5)
    for r, a0, a1 in ((60, 0.2, math.tau - 0.2), (104, 0.1, math.tau - 0.1)):
        K.street(b, K.arc(0, 0, r, a0, a1, 16), st, plots, y, width=8, W=(13, 20), D=(11, 14), H=(8, 14), miss=0.08, gap=(0, 4), paving=(0.86, 0.78, 0.65) if False else None, every=0.75,
                 back_wins=False, ok=lambda x, z: math.hypot(x, z) < 134)
    _trees(b, plots, 46, 40, 132)
    return b, (380, 380), 60


def village_gondor():
    """A village of Gondor's fiefs: white houses under tile about a green with its well, a watch-tower, ploughed fields."""
    b = B(802)
    rng = b.rng
    _green_ground(b, 130)
    F._fields(b, 76, 118, 11, PAINT, rng, [(0.5, 0.42, 0.12), (0.3, 0.32, 0.07), (0.36, 0.25, 0.13), (0.55, 0.47, 0.16)])
    st = Style(**{**GONDOR, "wall_mat": WHITE, "roofs": ROOFS_LOW + ROOFS[:2]})
    y = lambda x, z: 0.6                                                      # noqa: E731
    plots = Plots()
    plots.add(8, -22, 20, 20, 0)
    for pts in (chaikin([(-104, 44), (-30, 12), (30, 10), (104, -32)], 2), chaikin([(14, 12), (0, -46), (-14, -96)], 1), chaikin([(-10, 14), (12, 60), (6, 100)], 1)):
        K.street(b, pts, st, plots, y, width=6, W=(11, 17), D=(9, 12), H=(6, 9), gap=(2, 9), miss=0.1, paving=(0.5, 0.42, 0.3), every=0.8, back_wins=False, ok=lambda x, z: math.hypot(x, z) < 96)
    K.round_tower(b, 8, -22, 6, 0, 27, st, roof=ROOFS_LOW[0], n=8, slits=2)
    _trees(b, plots, 26, 24, 122)
    return b, (260, 260), 34


def haven_gondor():
    """A haven of Gondor: a long stone quay with cranes and piers, ships, a lamp-tower on the middle pier's head, the
    harbour-master's hall, streets of tiled houses running inland."""
    b = B(811)
    rng = b.rng

    def g0(x, z):
        return (5 + 2 * fbm(x, z, 40)) if z < 0 else -10
    g = faded(g0, -190, 190, -200, 1000, 40)
    # (grass, so the atlas hands the low ground to the map's own: in paint it stood out as a pale plate)
    field(b, -190, 190, -200, 4, 19, 10, g, lambda x, z, y, n: (GRASSP, mul((0.6, 0.68, 0.42), 0.9 + 0.1 * fbm(x, z, 30))))
    st = Style(**{**GONDOR, "roofs": ROOFS_LOW + ROOFS})
    W1 = (0.9, 0.83, 0.71)
    obox(b, Frame(0, -10, 2, 0), -180, 180, 0, 15, -9, 8, WHITE, W1)
    for i, x in enumerate((-110, 0, 110)):                       # piers (short: a river haven's as well as the sea's)
        obox(b, Frame(x, -10, 34, 0), -6, 6, 0, 13.4, -30, 30, WHITE, W1)
        K.tall_ship(b, x + 17, 0.6, 38, 0.0, 38, stripe=(None, (0.12, 0.2, 0.42), (0.62, 0.16, 0.12))[i], furled=i == 1)
        if i != 1:
            K.crane(b, x - 12, 5, 4, 0, 14)
        K.cargo(b, x + 9, 5, 2, 6, 4)
    K.round_tower(b, 0, 112, 7.5, -6, 40, st, roof=ROOFS_LOW[0], n=10, slits=3)
    y = lambda x, z: g(x, z) + LIFT                                            # noqa: E731
    plots = Plots()
    plots.add(0, -46, 48, 46, 0)
    K.hall(b, Frame(0, y(0, -46), -46, 0), 18, 36, 14, st, bays=3, lantern=True)
    for pts, sides in (([(-176, -14), (176, -14)], (-1, 1)), (chaikin([(-70, -26), (-84, -90), (-58, -178)], 2), (1, -1)), (chaikin([(70, -26), (54, -100), (74, -178)], 2), (1, -1)),
                       ([(-150, -84), (-90, -90)], (1, -1)), ([(70, -96), (150, -84)], (1, -1)), ([(-60, -130), (56, -124)], (1, -1))):
        K.street(b, pts, st, plots, y, width=7, W=(12, 18), D=(10, 13), H=(7, 13), sides=sides, gap=(0.5, 6), miss=0.1, paving=(0.62, 0.55, 0.44), every=0.75, back_wins=False,
                 ok=lambda x, z: z < -16 and math.hypot(x, z + 20) < 178)
    _trees(b, plots, 40, 30, 175, y, ok=lambda x, z: z < -22)
    return b, (380, 380), 45


NORTH = Style(wall_mat=STONE, walls=[(1.0, 0.92, 0.8), (0.9, 0.82, 0.7), (0.98, 0.86, 0.7), (0.84, 0.78, 0.7)], roof_mat=SLATE, roofs=[(0.86, 0.5, 0.36), (0.78, 0.46, 0.34), (0.68, 0.66, 0.68), (0.8, 0.58, 0.44)],
              win="square", pitch=(46, 56), hip=0.1, chimney=0.7, dormer=0.35, storey=5.2, win_w=1.9, win_h=2.5, gap=4.8, door=(0.3, 0.16, 0.08), front=0.45)


def town_northmen():
    """A walled town of the Men of the North: stone and steep tiles about a market with its hall and bell-tower."""
    b = B(806)
    rng = b.rng
    F._ground_disc(b, 176, (0.92, 0.98, 0.84))
    y = lambda x, z: 0.7                                                      # noqa: E731
    pts = [P(math.tau * (i + 0.5) / 11, 146) for i in range(11)]
    K.plate(b, pts, 0.7, STONE, (0.8, 0.72, 0.6), skirt=-6, cells=40)
    K.wall_loop(b, pts[::-1], y, 11, 5, NORTH, closed=True, tower_r=7, tower_h=20, roof=NORTH.roofs[:2], ext=0.6, merlon=9, n=8, slits=0, wc=(0.94, 0.86, 0.75))
    for a in (0.0, 2.4):
        x, z = P(a, 143)
        K.gatehouse(b, Frame(x, 0.7, z, a), 30, 18, NORTH, depth=12, tower_r=6.5, roof=NORTH.roofs[0], arch_w=8, n=8)
    plots = Plots()
    plots.add(0, 4, 62, 66, 0)
    for a in (0.0, 2.4):
        p, q = P(a, 32), P(a, 140)
        K.pave(b, [p, q], 9, y, (0.92, 0.84, 0.7), STONE)
        plots.add((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, 10, 108, a)
    K.disc(b, 0, 1.2, 8, 26, (0.95, 0.87, 0.73), 14, STONE)
    K.house(b, Frame(0, 0.7, -14, 0), 34, 18, 13, NORTH, gable_front=False, hipped=False, chim=True, dorm=True)
    K.square_tower(b, Frame(21, 0.7, -14, 0), 10, 34, NORTH, rc=NORTH.roofs[0], crown=False)
    for i, c in enumerate([(0.62, 0.14, 0.08), (0.93, 0.68, 0.24), (0.12, 0.26, 0.42), (0.62, 0.14, 0.08), (0.9, 0.86, 0.76)]):
        K.stall(b, -16 + i * 8, 1.2, 14 + 6 * (i % 2), 0.2 * i, c)
    for r, a0, a1 in ((58, 0.1, math.tau - 0.1), (100, 0.1, math.tau - 0.1)):
        K.street(b, K.arc(0, 0, r, a0, a1, 16), NORTH, plots, y, width=7, W=(11, 17), D=(10, 13), H=(7, 12), miss=0.08, gap=(0.5, 4), paving=None, every=0.75, back_wins=False,
                 ok=lambda x, z: math.hypot(x, z) < 129)
    _trees(b, plots, 40, 40, 128)
    return b, (360, 360), 48


def _palisade(b, R, gaps, y_fn, h=8.0, col=(0.36, 0.24, 0.15), step=3.0):
    """A palisade of sharpened stakes with a rail, open at the angles `gaps` [(angle, half width)]."""
    n = int(math.tau * R / step)
    for k in range(n):
        a = math.tau * (k + 0.5) / n
        if any(abs(math.atan2(math.sin(a - g), math.cos(a - g))) * R < w for g, w in gaps):
            continue
        x, z = P(a, R)
        y0, hh = y_fn(x, z), h * (1 + 0.09 * math.sin(k * 2.4))
        f = Frame(x, y0, z, a)
        w = step * 0.47
        c = mul(col, 0.86 + 0.24 * ((k * 7) % 5) / 4)
        for s in (1, -1):
            b.face([f(-w, -3, s * 0.6), f(w, -3, s * 0.6), f(w, hh - 1.6, s * 0.6), f(0, hh, 0), f(-w, hh - 1.6, s * 0.6)], PAINT, mul(c, 1.0 if s > 0 else 0.8), d=f(0, 0, s) - f(0, 0, 0))


def town_rohan():
    """A town of the Mark: a hill with its palisade and gate, long timber houses under golden thatch along a winding
    way, and at the crown the chief's hall; horse-folds within the fence."""
    b = B(804)
    rng = b.rng

    def hill(x, z):
        return 15 * (1 - smooth(0, 150, math.hypot(x, z))) + fbm(x, z, 40) - 0.5
    radial(b, 0, 0, 175, 9, 36, hill, lambda x, z, y, n: (GRASSP, mul((0.95, 1.0, 0.85), 0.9 + 0.1 * fbm(x, z, 30))))
    y = lambda x, z: hill(x, z) + LIFT                                         # noqa: E731
    _palisade(b, 150, [(0.0, 9)], y, 9)
    for s in (-1, 1):
        f = Frame(s * 13, 0, 150, 0)
        obox(b, f, -4.5, 4.5, -4, 19, -4.5, 4.5, PAINT, (0.4, 0.265, 0.165), top=False)
        K.roof_hip(b, Frame(s * 13, 19, 150, 0), 10, 10, 0, 54, THATCH, GOLDEN[0], 1.2)
    obox(b, Frame(0, 11, 150, 0), -9, 9, 0, 4, -2.5, 2.5, PAINT, (0.5, 0.34, 0.21))
    plots = Plots()
    plots.add(0, -4, 34, 62, 0)
    ways = [chaikin([(0, 150), (6, 110), (-8, 70), (0, 32)], 2), K.arc(0, 0, 62, 0.15, math.tau - 0.15), K.arc(0, 0, 108, 0.1, math.tau - 0.1)]
    K.pave(b, ways[0], 8, y, (0.5, 0.41, 0.28), PAINT, 0.5, step=8)
    for i in range(0, len(ways[0]) - 1, 2):
        plots.add(*ways[0][i], 11, 14, 0)
    for w in ways[1:]:
        K.pave(b, w, 5, y, (0.5, 0.41, 0.28), PAINT, 0.4, step=10)
        K.street(b, w, ROHAN, plots, y, width=6, W=(10, 21), D=(13, 17), H=(5, 7), gap=(2, 9), miss=0.12, build=rohan_house, paving=None, ok=lambda x, z: math.hypot(x, z) < 138)
    f = Frame(0, y(0, 0), -4, 0)
    obox(b, f, -13, 13, -4, 2.5, -27, 27, PAINT, (0.66, 0.6, 0.51))
    rohan_house(b, Frame(*f(0, 2.5, 0), 0), 20, 48, 11, ROHAN, carve=SUN)
    for s in (-1, 1):
        K.banner(b, *f(s * 12, 2, 28), 15, GREEN_, L=9, W=4.5, yaw=0.9)
    _trees(b, plots, 22, 40, 140, y)
    return b, (350, 350), 45


def village_rohan():
    """A steading of the Mark: a dozen or so thatched houses and barns in a fenced garth, ricks, a horse-fold, fields."""
    b = B(805)
    rng = b.rng
    F._ground_disc(b, 120, (0.98, 1.0, 0.85), mat=GRASSP)
    F._fields(b, 88, 112, 8, PAINT, rng, [(0.5, 0.42, 0.12), (0.3, 0.32, 0.07), (0.55, 0.47, 0.16)])
    y = lambda x, z: 0.6                                                      # noqa: E731
    plots = Plots()
    _palisade(b, 80, [(0.0, 7), (2.6, 7)], y, 5, step=3.6)
    K.pave(b, chaikin([(0, 86), (4, 40), (-6, 6), (22, -40), (42, -70)], 2), 6, y, (0.5, 0.41, 0.28), PAINT, 0.3, step=8)
    K.street(b, chaikin([(0, 78), (4, 40), (-6, 6), (22, -40), (38, -66)], 2), ROHAN, plots, y, width=8, W=(10, 20), D=(12, 16), H=(4.6, 6.4), gap=(2, 9), miss=0.05, build=rohan_house, paving=None,
             ok=lambda x, z: math.hypot(x, z) < 68)
    K.street(b, chaikin([(-10, 4), (-44, -10), (-60, -34)], 1), ROHAN, plots, y, width=6, W=(10, 18), D=(12, 15), H=(4.6, 6.2), gap=(2, 9), miss=0.05, build=rohan_house, paving=(0.5, 0.41, 0.28),
             ok=lambda x, z: math.hypot(x, z) < 68)
    for _ in range(12):                                                        # ricks
        x, z = P(rng.uniform(0, math.tau), rng.uniform(20, 70))
        if plots.take(x, z, 8, 8, 0):
            K.F.cone(b, x, z, 3.4, 0.5, 6.6, 8, THATCH, (0.96, 0.8, 0.5))
    _trees(b, plots, 16, 60, 114)
    return b, (240, 240), 24
