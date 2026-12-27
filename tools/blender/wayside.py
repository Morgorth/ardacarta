"""Houses and villages by the way: the Forsaken Inn, the village of Men of the North, and Númenor's sheep-country (Erendis's White House in
Emerië, Hallatan's manor of Hyarastorni), built with city_kit.py. Listed in make_map_free.py and make_map_numenor.py (which import this
module lazily); same conventions: real metres, +Y up, the front toward +Z, at most 4 materials a piece. Designs of our own from the text."""
import math

import city_kit as K
import make_map_free as F
from city_kit import Plots, Style
from make_map_free import (B, Frame, GRASSP, GREENS, LIFT, P, PAINT, SLATE, STONE, THATCH, WHITE, _fdisc, beam, chaikin, circle, cone, cyl, faded,  # noqa: F401
                           fbm, field, ico, mul, obox, prism, ribbon, smooth, tree)
from shire_halls import beds

WOOD = (0.3, 0.2, 0.12)
EARTH = (0.42, 0.34, 0.23)
HEDGE = (0.2, 0.31, 0.08)
OAKS = [(0.34, 0.5, 0.22), (0.3, 0.46, 0.2), (0.38, 0.52, 0.24)]
_NW = [(0.86, 0.78, 0.66), (0.78, 0.7, 0.58), (0.9, 0.8, 0.66), (0.72, 0.67, 0.6)]
# The Men of the North: warm grey stone under deep straw (a few roofs of old brown reed); the inn: older stone, a slate roof gone dark.
THORP = Style(wall_mat=STONE, walls=_NW, roof_mat=THATCH, roofs=[(0.94, 0.76, 0.46), (0.84, 0.66, 0.39), (0.72, 0.58, 0.38), (0.9, 0.7, 0.42)], trim=(0.8, 0.73, 0.62), win="square", pitch=(50, 57), hip=0.3,
              chimney=0.95, dormer=0.3, storey=4.8, win_w=1.8, win_h=2.3, gap=4.4, door=(0.26, 0.15, 0.08), front=0.4, over=1.4)
INN = Style(wall_mat=STONE, walls=[(0.72, 0.65, 0.55)], roof_mat=SLATE, roofs=[(0.44, 0.42, 0.43), (0.38, 0.37, 0.39)], trim=(0.82, 0.76, 0.66), win="square", pitch=(48, 54), hip=0.0, chimney=1.0, dormer=1.0,
            storey=5.0, win_w=2.0, win_h=2.6, gap=4.6, door=(0.24, 0.13, 0.06), front=0.0, over=1.2, glass=(0.98, 0.86, 0.5))
_NU = dict(trim=(1.0, 0.97, 0.91), roof_mat=SLATE, roofs=[(0.36, 0.42, 0.54), (0.3, 0.36, 0.47), (0.42, 0.47, 0.57)], pitch=(34, 42), hip=0.6, chimney=0.7, dormer=0.2, win_w=1.9, win_h=3.2, gap=4.8)
FAIR = Style(walls=[(1.0, 0.97, 0.91), (0.97, 0.93, 0.85)], **_NU)
DALE = Style(wall_mat=STONE, walls=[(0.86, 0.82, 0.74), (0.8, 0.76, 0.68)], **{**_NU, "trim": (0.92, 0.88, 0.8)})


def dry_wall(b, pts, y, h=2.0, w=1.2, col=(0.62, 0.57, 0.48), closed=False, step=7.0, mat=STONE):
    """A dry-stone wall, its top a little uneven."""
    pts = list(pts) + ([pts[0]] if closed else [])
    for (ax, az), (bx, bz) in zip(pts[:-1], pts[1:]):
        n = max(1, int(math.hypot(bx - ax, bz - az) / step))
        for k in range(n):
            p = (ax + (bx - ax) * k / n, az + (bz - az) * k / n)
            q = (ax + (bx - ax) * (k + 1) / n, az + (bz - az) * (k + 1) / n)
            yaw = math.atan2(q[0] - p[0], q[1] - p[1])
            L = math.hypot(q[0] - p[0], q[1] - p[1])
            lo = min(y(*p), y(*q))
            obox(b, Frame((p[0] + q[0]) / 2, lo, (p[1] + q[1]) / 2, yaw), -w / 2, w / 2, -2.5, h + b.rng.uniform(-0.2, 0.25) + abs(y(*p) - y(*q)), -L / 2 - 0.2, L / 2 + 0.2, mat, mul(col, b.rng.uniform(0.88, 1.08)))


def hedgerow(b, pts, y, h=3.2, w=2.6, step=5.0):
    for (ax, az), (bx, bz) in zip(pts[:-1], pts[1:]):
        n = max(1, int(math.hypot(bx - ax, bz - az) / step))
        for k in range(n):
            if b.rng.random() < 0.05:
                continue
            t = (k + 0.5) / n
            x, z = ax + (bx - ax) * t, az + (bz - az) * t
            L = math.hypot(bx - ax, bz - az) / n
            obox(b, Frame(x, y(x, z), z, math.atan2(bx - ax, bz - az)), -w / 2 * b.rng.uniform(0.8, 1.1), w / 2, -1.5, h * b.rng.uniform(0.78, 1.15), -L / 2 - 0.3, L / 2 + 0.3, PAINT, mul(HEDGE, b.rng.uniform(0.85, 1.25)))


def strips(b, y, cx, cz, yaw, n, sw, L, lift=1.4):
    from numenor_pieces import _strips
    _strips(b, b.rng, lambda x, z: y(x, z) - LIFT, cx, cz, yaw, n, sw, L, lift=lift + LIFT)


def rick(b, x, y, z, r=3.4, h=7.5):
    n = 9
    for r0, h0, r1, h1 in ((r * 0.86, -0.5, r, h * 0.45), (r, h * 0.45, 0.0, h)):
        A, C = circle(x, z, r0, n), circle(x, z, max(r1, 0.01), n)
        for i in range(n):
            j = (i + 1) % n
            q = [(A[i][0], y + h0, A[i][1]), (A[j][0], y + h0, A[j][1])] + ([(C[j][0], y + h1, C[j][1]), (C[i][0], y + h1, C[i][1])] if r1 else [(x, y + h1, z)])
            b.face(q, THATCH if THATCH in b.M else PAINT, (0.9, 0.7, 0.38) if THATCH in b.M else (0.5, 0.36, 0.12), away=(x, y + h * 0.3, z))


def cart(b, x, y, z, yaw):
    f = Frame(x, y, z, yaw)
    obox(b, f, -1.5, 1.5, 1.5, 2.4, -2.8, 2.8, PAINT, mul(WOOD, 1.4), bottom=True)
    for s in (-1, 1):
        for w in (-1.6, 1.6):
            _wheel(b, f, s * 1.7, 1.2, w, 1.2)
        beam(b, f(s * 0.9, 1.7, 2.8), f(s * 0.7, 0.4, 6.0), 0.14, PAINT, WOOD)


def _wheel(b, f, u, v, w, r):
    pts = [(v + r * math.cos(math.tau * k / 8), w + r * math.sin(math.tau * k / 8)) for k in range(8)]
    for o in (-0.15, 0.15):
        b.face([f(u + o, p, q) for p, q in pts], PAINT, mul(WOOD, 0.8), d=f(o, 0, 0) - f(0, 0, 0))


# ============================================================ the Lone-lands
def forsaken_inn():
    """FR I-11 'A Knife in the Dark': "the Forsaken Inn, a day's journey east of Bree", the last on the East Road. An old stone inn of three ranges
    about its yard, two storeys under steep dark slate with dormers and tall chimneys, one wing fallen in and open to the sky; an arch to the
    yard, stables, a gallery on posts, a well, waggons, the sign by the Road, thorn trees bent by the wind. The Road runs before the door on
    +Z (the map's own). Original design."""
    b = B(755)
    rng = b.rng
    E = 120.0

    def raw(x, z):
        flat = smooth(46, 78, math.hypot(x, (z + 38) * 1.1))
        return 1.6 + 3.4 * fbm(x, z, 60, 3, 2.0) * flat
    ground = faded(raw, -E, E, -E, E, 30)

    def paint(x, z, y, n):
        v = 0.9 + 0.14 * fbm(x, z, 30, 3, 4.0)
        if abs(x) < 25 and -66 < z < -30 and fbm(x, z, 14, 2, 3.0) > -0.35:
            return PAINT, mul(EARTH, 0.86 * v)                                     # the trodden yard
        return GRASSP, mul((0.86, 0.84, 0.6), v)
    field(b, -E, E, -E, E, 44, 44, ground, paint)
    y = lambda x, z: ground(x, z) + LIFT                                         # noqa: E731
    y0 = 1.6 + LIFT
    S = INN
    # the front range along the Road, a gabled bay by the door; the yard's arch at its east end
    K.house(b, Frame(-6, y0, -22, 0), 44, 15, 12, S, rc=S.roofs[0], gable_front=False, hipped=False, chim=True, dorm=True)
    K.house(b, Frame(-16, y0, -17, 0), 12, 12, 13.5, S, rc=S.roofs[1], gable_front=True, hipped=False, chim=False, door=False)
    f = Frame(21.5, y0, -22, 0)
    for s in (-1, 1):
        obox(b, f, *((3.6, 6) if s > 0 else (-6, -3.6)), -4, 9, -7, 7, STONE, S.walls[0])
    obox(b, f, -6, 6, 6.6, 9, -7, 7, STONE, mul(S.walls[0], 0.96), bottom=True)
    K.roof_gable(b, f, 12, 14, 9, 50, SLATE, S.roofs[0], STONE, S.walls[0], 1.0)
    K.pane(b, lambda s, v, o: f(s, v, 7 + o), 0, 7.4, 2.0, 1.2, "square", 0.3, (0.98, 0.86, 0.5))
    # the stable range down the yard's east side, its doors open and dark; the west wing, half fallen in
    g = Frame(33, y0, -48, -math.pi / 2)
    K.house(b, g, 40, 12, 7, S, rc=S.roofs[1], gable_front=False, hipped=False, chim=False, dorm=False, door=False)
    for u in (-14, -5, 4, 13):
        K.pane(b, lambda s, v, o, u=u: g(u + s, v, 6 + o), 0, 0, 3.4, 5.0, "square", 0.35, (0.03, 0.025, 0.02))
    h = Frame(-27, y0, -46, math.pi / 2)
    K.house(b, Frame(*h(10, 0, 0), math.pi / 2), 18, 12, 11, S, rc=S.roofs[1], gable_front=False, hipped=False, chim=True, dorm=False)
    for k in range(9):                                                           # the ruined end: broken walls, rafters bare against the sky
        u = 0.6 - k * 2.3
        t = 10 - 7.5 * (k / 8) + rng.uniform(-1.2, 1.2)
        for w in (-5.4, 5.4):
            obox(b, h, u - 2.3, u, -4, max(1.0, t + rng.uniform(-1.6, 1.6)), w - 0.6, w + 0.6, STONE, mul(S.walls[0], rng.uniform(0.76, 0.94)))
        if k in (1, 3, 5):
            for w in (-5.4, 5.4):
                beam(b, h(u, t, w), h(u, 16.5 - k * 0.8, 0), 0.32, PAINT, mul(WOOD, 0.6))
    obox(b, h, -20.6, -19.4, -4, 4.5, -5.4, 5.4, STONE, mul(S.walls[0], 0.8))
    for _ in range(14):
        p = h(rng.uniform(-24, -6), 0, rng.uniform(-9, 9))
        ico(b, (p.x, y0 + 0.3, p.z), rng.uniform(0.7, 1.6), STONE, mul(S.walls[0], rng.uniform(0.6, 0.85)), squash=(1.2, 0.7, 1), jitter=0.25)
    # a gallery on posts along the front range's yard side
    q = Frame(-6, y0, -30.4, math.pi)
    for k in range(7):
        u = -19 + k * 6.3
        obox(b, q, u - 0.35, u + 0.35, -1, 9.4, 3.2, 3.9, PAINT, WOOD)
    obox(b, q, -20, 20, 5.0, 5.6, 0, 4, PAINT, mul(WOOD, 1.3), bottom=True)
    obox(b, q, -20, 20, 6.8, 7.1, 3.5, 3.8, PAINT, mul(WOOD, 1.2))
    b.face([q(-21, 9.2, 4.8), q(21, 9.2, 4.8), q(21, 12.2, -0.2), q(-21, 12.2, -0.2)], SLATE, S.roofs[1], d=q(0, 1, 1) - q(0, 0, 0))
    # the porch and its bench, the lantern, the sign by the Road
    p = Frame(0.5, y0, -14.4, 0)
    for s in (-1, 1):
        obox(b, p, s * 2.6 - 0.3, s * 2.6 + 0.3, -1, 5, 2.4, 3.0, PAINT, WOOD)
        b.face([p(s * 3.4, 4.8, -0.2), p(s * 3.4, 4.8, 3.6), p(0, 7.2, 3.6), p(0, 7.2, -0.2)], SLATE, mul(S.roofs[0], 1.05), d=(s, 1, 0))
    obox(b, p, -6.6, -3.4, 0, 1.0, 0.6, 1.6, PAINT, WOOD)
    sx, sz = 11.0, -9.0
    sy = y(sx, sz)
    beam(b, (sx, sy - 1, sz), (sx, sy + 11, sz), 0.45, PAINT, WOOD)
    beam(b, (sx, sy + 10.4, sz), (sx + 5.6, sy + 10.4, sz), 0.32, PAINT, WOOD)
    beam(b, (sx, sy + 7.4, sz), (sx + 3.0, sy + 10.2, sz), 0.24, PAINT, WOOD)
    obox(b, Frame(sx + 3.4, sy + 5.8, sz, 0), -2.0, 2.0, 0, 3.8, -0.2, 0.2, PAINT, (0.34, 0.12, 0.05))
    _fdisc(b, Frame(sx + 3.4, sy + 7.7, sz, 0), 0, 0, 0.3, 1.2, (0.8, 0.72, 0.5), n=10)
    obox(b, Frame(5.6, y0 + 5.4, -14.2, 0), -0.5, 0.5, 0, 1.3, 0, 1.0, PAINT, (0.98, 0.86, 0.5))
    # the yard: a well under its roof, waggons, a midden of barrels, the back wall
    cyl(b, 4, -46, 2.0, y0 - 1, y0 + 1.5, 8, STONE, (0.62, 0.57, 0.49))
    for s in (-1, 1):
        beam(b, (4 + s * 1.9, y0, -46), (4 + s * 1.9, y0 + 4.6, -46), 0.22, PAINT, WOOD)
        b.face([(4 - 3, y0 + 4.4, -46 + s * 2.2), (4 + 3, y0 + 4.4, -46 + s * 2.2), (4 + 3, y0 + 6.2, -46), (4 - 3, y0 + 6.2, -46)], SLATE, S.roofs[0], d=(0, 1, s))
    cart(b, 16, y0, -52, 0.5)
    cart(b, -8, y0, -58, 2.2)
    for k in range(5):
        x, z = 22 + (k % 3) * 2.4, -62 + (k // 3) * 2.4
        cyl(b, x, z, 1.05, y0, y0 + 2.5, 7, PAINT, mul(WOOD, 1.2 + 0.1 * k))
    dry_wall(b, [(-34, -68), (0, -71), (33, -69)], y, 2.6, 1.4, (0.6, 0.54, 0.45))
    dry_wall(b, [(39, -26), (62, -24), (64, -62), (40, -66)], y, 1.9, 1.2, (0.58, 0.53, 0.44))      # a paddock, its wall part down
    dry_wall(b, [(-35, -26), (-54, -27)], y, 1.8, 1.2, (0.58, 0.53, 0.44))
    dry_wall(b, [(-62, -40), (-60, -66), (-38, -68)], y, 1.6, 1.2, (0.58, 0.53, 0.44))
    for x, z in ((-46, -14), (44, -14), (-70, -52), (72, -30), (-20, -84), (30, -86), (84, 40), (-78, 52), (22, 62), (-40, 84), (60, 92), (-98, 6)):
        if abs(z) < 14 and abs(x) < 100:
            z = -20
        lean = Frame(x, y(x, z), z, 0.6)                                          # thorns bent by the west wind
        beam(b, lean(0, -1, 0), lean(2.4, 5.5, 0.6), 0.55, PAINT, (0.2, 0.14, 0.09))
        for (u, v, w, r) in ((3.6, 6.6, 0.4, 3.0), (6.6, 7.6, 0.8, 2.3), (1.2, 6.8, -1.2, 1.9)):
            c = lean(u, v, w)
            ico(b, tuple(c), r, PAINT, mul(rng.choice(GREENS), rng.uniform(0.8, 1.0)), squash=(1.3, 0.85, 1.05), jitter=0.22)
    b.ao = {"reach": 12}
    return b, (240, 240), 26


# ============================================================ the Men of the North
def village_northmen():
    """A village of Men of the North (FR I-9, I-11: the Bree-land's Staddle, Combe and Archet; and the Edain's villages of the First Age): stone
    houses under steep thatch shoulder to shoulder about a green with its great tree, well and long hall; a smithy, barns and ricks behind, a
    few round-doored holes in the bank above (Staddle's hobbits), gardens, strips of plough and corn within hedges. Original design."""
    from shire_villages import bank
    b = B(857)
    rng = b.rng
    E = 150.0

    def raw(x, z):
        return 1.0 * fbm(x, z, 50, 3, 2.0) + bank(x, z, -74, -30, 96, H=12, back=36)
    ground = faded(raw, -E, E, -E, E, 30)
    y = lambda x, z: ground(x, z) + LIFT                                         # noqa: E731

    def paint(x, z, yy, n):
        v = 0.9 + 0.12 * fbm(x, z, 30, 3, 4.0)
        return GRASSP, mul((0.62, 0.7, 0.4), v * (0.86 + 0.14 * n.y))
    field(b, -E, E, -E, E, 40, 40, ground, paint)
    lane = chaikin([(-150, 40), (-100, 30), (-52, 22), (0, 30), (54, 22), (100, 4), (150, -8)], 2)
    top = chaikin([(-58, 20), (-52, -14), (-10, -28), (44, -20), (58, 18)], 2)
    south = chaikin([(4, 32), (10, 66), (-4, 104), (2, 148)], 2)
    plots = Plots()
    # the green between the lane and the loop behind it: its tree, the well, the long hall across its head
    plots.add(0, 4, 74, 34, 0)
    tree(b, -14, y(-14, 6), 7, 21, 9.5, (0.3, 0.46, 0.2))
    wx, wz = 16, 8
    cyl(b, wx, wz, 2.1, y(wx, wz) - 1, y(wx, wz) + 1.5, 8, STONE, (0.7, 0.63, 0.53))
    for s in (-1, 1):
        beam(b, (wx + s * 2, y(wx, wz), wz), (wx + s * 2, y(wx, wz) + 4.4, wz), 0.24, PAINT, WOOD)
        b.face([(wx - 3.2, y(wx, wz) + 4.2, wz + s * 2.4), (wx + 3.2, y(wx, wz) + 4.2, wz + s * 2.4), (wx + 3.2, y(wx, wz) + 6.4, wz), (wx - 3.2, y(wx, wz) + 6.4, wz)], THATCH, (0.8, 0.64, 0.38), d=(0, 1, s))
    for w_, wd in ((lane, 7), (top, 5.5), (south, 6)):
        K.pave(b, w_, wd, y, EARTH, PAINT, lift=0.5, step=7)
    hall = Frame(4, y(4, -44), -44, 0)
    K.house(b, hall, 32, 14, 9, THORP, wc=_NW[0], gable_front=False, hipped=False, chim=True, dorm=False)
    K.house(b, Frame(*hall(0, 0, 5), 0), 11, 12, 10, THORP, wc=_NW[0], gable_front=True, hipped=False, chim=False)
    plots.add(4, -42, 36, 22, 0)
    ok = lambda x, z: abs(x) < 122 and abs(z) < 122 and z > -64                    # noqa: E731
    for w_, sides in ((lane, (1, -1)), (top, (1, -1)), (south, (1, -1))):
        K.street(b, w_, THORP, plots, y, width=8.5, W=(10, 15.5), D=(8.5, 10.5), H=(5.6, 9), sides=sides, gap=(1, 7), miss=0.08, paving=None, every=0.85, back_wins=False, ok=ok)
    # the smithy with its open front and glow, barns and ricks behind
    sf = Frame(-86, y(-86, 62), 62, 0.5)
    K.house(b, sf, 13, 10, 5.5, THORP, rc=(0.5, 0.42, 0.33), hipped=False, gable_front=False, chim=True, door=False)
    K.pane(b, lambda s, v, o: sf(s, v, 5 + o), 0, 0, 5, 4, "square", 0.4, (0.05, 0.03, 0.02))
    K.pane(b, lambda s, v, o: sf(s, v, 5 + o), -0.6, 0.4, 1.8, 1.6, "square", 0.6, (0.98, 0.4, 0.1))
    plots.add(-86, 62, 20, 16, 0.5)
    for x, z, yaw in ((92, 58, 0.2), (68, 88, -0.4)):
        g = Frame(x, y(x, z), z, yaw)
        K.house(b, g, 24, 12, 6.5, THORP, wc=(0.5, 0.36, 0.23), hipped=False, gable_front=False, chim=False, dorm=False, door=False, wins=(False,) * 4)
        K.pane(b, lambda s, v, o, g=g: g(s, v, 6 + o), 0, 0, 5, 5, "square", 0.3, (0.05, 0.035, 0.02))
        plots.add(x, z, 28, 18, yaw)
        for k in range(3):
            p = g(-9 + k * 8, 0, -12)
            rick(b, p.x, y(p.x, p.z), p.z)
            plots.add(p.x, p.z, 8, 8, 0)
    # the hobbits' holes in the bank above
    for x in (-84, -60, -36, 32, 54):
        zf = -75 - 3 * math.sin(x * 0.045)
        f = Frame(x, y(x, zf) - 0.6, zf, 0)
        out = f(0, 0, 1) - f(0, 0, 0)
        for (rr, o, c) in ((1.0, 0.4, (0.66, 0.6, 0.47)),):
            pts = [(-6.4, -3), (6.4, -3)] + [(6.4 * math.cos(a), 3.2 + 3.8 * math.sin(a)) for a in [math.pi * k / 8 for k in range(9)]]
            b.face([f(u, v, o) for u, v in pts], PAINT, c, d=out)
        _fdisc(b, f, 0, 2.3, 0.5, 2.3, WOOD)
        _fdisc(b, f, 0, 2.3, 0.65, 1.9, rng.choice([(0.1, 0.27, 0.11), (0.42, 0.1, 0.07), (0.1, 0.2, 0.42)]))
        for u in (-4.1, 4.1):
            _fdisc(b, f, u, 2.8, 0.5, 1.15, WOOD, n=8)
            _fdisc(b, f, u, 2.8, 0.65, 0.85, (0.98, 0.86, 0.5), n=8)
            beds(b, f, u - 2, u + 2, 2.4, 4.6)
        obox(b, Frame(x + 3, y(x, zf - 14) + 1, zf - 13, 0), -0.8, 0.8, -3, 3.4, -0.8, 0.8, PAINT, (0.36, 0.2, 0.13))
        plots.add(x, zf + 5, 16, 14, 0)
    # fields about it within hedges, trees
    for cx, cz, yaw, n in ((-104, 100, 0.2, 4), (-40, 108, 0.08, 4), (112, -52, -0.3, 4), (-118, -22, 0.1, 3)):
        strips(b, y, cx, cz, yaw, n, 8, 34)
        f = Frame(cx, 0, cz, yaw)
        W2 = n * 4 + 4
        c = [(-W2, -20), (W2, -20), (W2, 20), (-W2, 20), (-W2, -20)]
        hedgerow(b, [(f(u, 0, w).x, f(u, 0, w).z) for u, w in c][:4 + rng.randrange(2)], y, 2.6, 2.2)
        plots.add(cx, cz, W2 * 2 + 4, 46, yaw)
    n = 0
    for _ in range(600):
        x, z = rng.uniform(-141, 141), rng.uniform(-141, 141)
        if n > 66 or not plots.take(x, z, 9, 9, 0):
            continue
        if min(math.hypot(x - q[0], z - q[1]) for w_ in (lane, top, south) for q in w_) < 9 or z < -70 and -88 < z:
            continue
        tree(b, x, y(x, z), z, rng.uniform(10, 16), rng.uniform(4.2, 6.2), rng.choice(GREENS), kind=rng.choice(["round", "round", "tall"]))
        n += 1
    b.ao = {"reach": 12}
    return b, (300, 300), 24


# ============================================================ Númenor's sheep-country
def _flock(b, y, cx, cz, r, n, s=1.3):
    from numenor_pieces import sheep
    for _ in range(n):
        a, q = b.rng.uniform(0, math.tau), r * math.sqrt(b.rng.random())
        x, z = cx + q * math.cos(a), cz + q * math.sin(a)
        sheep(b, x, y(x, z), z, b.rng, s=s)


def _fold(b, y, cx, cz, r, gap, hut=True):
    n = 16
    P_ = [(cx + r * math.sin(math.tau * k / n + gap), cz + r * math.cos(math.tau * k / n + gap)) for k in range(1, n + 1)]
    dry_wall(b, P_, y, 1.9, 1.3, mat=WHITE if STONE not in b.M else STONE, col=(0.62, 0.58, 0.5))
    if hut:
        hx, hz = cx + (r + 8) * math.sin(gap + 0.5), cz + (r + 8) * math.cos(gap + 0.5)
        K.house(b, Frame(hx, y(hx, hz), hz, gap + 0.5 + math.pi), 9, 7, 4.6, DALE if STONE in b.M else FAIR, every=0.6, hipped=True, chim=True)


def _downland(seed):
    from numenor_pieces import _downs, _paint
    b = B(seed)
    E = 220.0
    raw = lambda x, z: _downs(x, z) * smooth(46, 96, math.hypot(x, z + 12)) + 1.5                    # noqa: E731  (level about the house)
    ground = faded(raw, -E, E, -E, E, 30)
    field(b, -E, E, -E, E, 44, 44, ground, _paint(grass=(0.7, 0.8, 0.5)))
    return b, E, ground, (lambda x, z: ground(x, z) + LIFT)


def emerie():
    """UT 'Aldarion and Erendis', 'A Description of Númenor': the White House Aldarion had built for Erendis in Emerië, in the midst of the
    sheep-lands, where she brought up Ancalimë among women and heard only the bleating of the flocks. A fair white house of a tall middle and
    two wings under blue slate, a colonnade along its front, a court of flower beds and a fountain, garden walls, an orchard in blossom,
    Erendis's trees about it; folds with their huts out on the green downs, and the flocks. Original design."""
    b, E, ground, y = _downland(9701)
    rng = b.rng
    y0 = 1.5 + LIFT
    S = FAIR
    K.house(b, Frame(0, y0, -34, 0), 40, 15, 15, S, wc=S.walls[0], rc=S.roofs[0], hipped=True, gable_front=False, chim=True, dorm=True, door=False)
    K.square_tower(b, Frame(-25, y0, -36, 0), 10, 24, S, rc=S.roofs[0], crown=False)
    for s in (-1, 1):
        K.house(b, Frame(s * 27, y0, -12, -s * math.pi / 2), 32, 11, 10, S, wc=S.walls[0], rc=S.roofs[1], hipped=True, gable_front=False, chim=True)
    K.colonnade(b, Frame(0, y0, -21.5, 0), 40, 8, 9, col=(1.0, 0.97, 0.91), r=0.7, beam_h=1.4, deep=5, back=(1.0, 0.97, 0.91))
    b.face([(-21, y0 + 9.4, -20.2), (21, y0 + 9.4, -20.2), (21, y0 + 11.6, -26.6), (-21, y0 + 11.6, -26.6)], SLATE, S.roofs[2], d=(0, 1, 0.6))
    K.pane(b, lambda s, v, o: F.Vector((s, y0 + v, -26.4 + o)), 0, 0, 3.4, 6.6, "arch", 0.4, (0.26, 0.15, 0.08))
    prism(b, [(-21, -21), (21, -21), (21, 22), (-21, 22)], y0 - 2, y0 + 0.35, WHITE, (0.84, 0.78, 0.68))
    K.fountain_(b, 0, y0 + 0.35, 2, 4.4, S, mat=WHITE)
    for s in (-1, 1):
        for z0, z1 in ((-14, -4), (8, 18)):
            beds(b, Frame(0, y0 + 0.4, 0, 0), s * 7, s * 17, z0, z0 + 3.4)
            beds(b, Frame(0, y0 + 0.4, 0, 0), s * 7, s * 17, z1 - 3.4, z1)
    # the garden wall with its gate on the front, walks and an orchard in rows
    wall = [(8, 60), (56, 60), (62, -20), (54, -62), (-54, -62), (-62, -20), (-56, 60), (-8, 60)]
    for p, q in zip(wall[:-1], wall[1:]):
        lo = min(y(*p), y(*q))
        K.wall_run(b, q, p, lo, max(y(*p), y(*q)) + 4.2, 1.6, S, merlon=0, base=lo - 7, string=True)
    for s in (-1, 1):
        obox(b, Frame(s * 7, y(s * 7, 60), 60, 0), -1.7, 1.7, -3, 7, -1.7, 1.7, WHITE, S.trim)
        K.spire(b, s * 7, 60, 2.4, y(s * 7, 60) + 7, 4, 4, SLATE, S.roofs[0], finial=(0.72, 0.48, 0.13))
    K.pave(b, [(0, 22), (0, 60), (6, 104), (-8, 160), (0, 214)], 6, y, (0.5, 0.43, 0.31))
    for i in range(4):
        for j in range(3):
            for s in (-1, 1):
                x, z = s * (18 + i * 10), 30 + j * 10
                tree(b, x, y(x, z) - 0.5, z, rng.uniform(7.5, 9.5), rng.uniform(3.3, 4.2), (0.72, 0.42, 0.46) if (i + j) % 3 else (0.82, 0.76, 0.66), kind="round")
    for x, z in ((-44, -46), (-30, -54), (44, -46), (28, -54), (4, -54), (-48, -28), (49, -26), (-72, 20), (74, 6), (-70, -44), (72, -50), (-20, -76), (24, -78), (56, -78)):
        tree(b, x, y(x, z), z, rng.uniform(14, 19), rng.uniform(5.5, 7.5), rng.choice(OAKS))
    for cx, cz, gap in ((132, 62, -1.4), (-134, 86, 1.2), (118, -126, -0.6), (-128, -118, 0.6)):
        _fold(b, y, cx, cz, 25, gap)
        _flock(b, y, cx, cz, 20, 16)
    for cx, cz, r, n in ((60, 140, 34, 22), (-70, 150, 34, 18), (-10, -140, 40, 24), (170, -30, 34, 18), (-170, -20, 32, 16)):
        _flock(b, y, cx, cz, r, n)
    n = 0
    for _ in range(300):
        x, z = rng.uniform(-E + 15, E - 15), rng.uniform(-E + 15, E - 15)
        if n > 34 or math.hypot(x, z) < 92 or abs(x) < 16 and z > 0 or min(math.hypot(x - a, z - c) for a, c in ((132, 62), (-134, 86), (118, -126), (-128, -118))) < 44:
            continue
        tree(b, x, y(x, z), z, rng.uniform(14, 20), rng.uniform(6, 8), rng.choice(OAKS))
        n += 1
    b.ao = {"reach": 14}
    return b, (2 * E, 2 * E), 34


def hyarastorni():
    """UT 'Aldarion and Erendis': Hyarastorni, the house of Hallatan the Sheep-lord in the Mittalmar. A manor of warm grey stone on the downs: the
    long hall with its porch, two wings and a gatehouse about a court, a round dovecote, barns and wool-stores along the lane, a pond; round
    folds of dry stone each with its shepherd's hut, the flocks, hedgerows and oaks. Original design."""
    b, E, ground, y = _downland(9711)
    rng = b.rng
    y0 = 1.5 + LIFT
    S = DALE
    K.hall(b, Frame(0, y0, -34, math.pi / 2), 16, 54, 12, S, porch=False, rc=S.roofs[0], lantern=True)
    for s in (-1, 1):
        K.house(b, Frame(s * 27, y0, -4, -s * math.pi / 2), 34, 12, 9, S, rc=S.roofs[1], hipped=False, gable_front=False, chim=True)
    g = Frame(0, y0, -25.6, 0)                                                    # the hall's porch on the court
    K.house(b, Frame(*g(0, 0, 3), 0), 10, 8, 9, S, rc=S.roofs[0], hipped=False, gable_front=True, chim=False)
    prism(b, [(-21, -25), (21, -25), (21, 20), (-21, 20)], y0 - 2, y0 + 0.35, STONE, (0.66, 0.61, 0.52))
    q = Frame(0, y0, 22, 0)                                                       # the gate range
    K.square_tower(b, Frame(*q(0, 0, 0), 0), 13, 13, S, rc=S.roofs[0], crown=False, D=9)
    K.deep_gate(b, Frame(0, y0, 26.6, 0), 2.8, 7.5, "arch", 2, 0.9, 1.0, STONE, S.trim)
    for s in (-1, 1):
        dry_wall(b, [(s * 7, 22), (s * 33, 22)], y, 4.4, 1.6, S.walls[0])
    tree(b, 0, y0, -4, 13, 6, OAKS[0])
    dx, dz = -50, 6                                                                # the dovecote, the pond
    K.round_tower(b, dx, dz, 5.4, y(dx, dz), 13, S, roof=S.roofs[0], n=10, slits=3, crown=1.08, top_h=9)
    px, pz = 58, 26
    py = max(ground(x, z) for x, z in circle(px, pz, 16, 12)) + 0.9
    prism(b, circle(px, pz, 17, 14), py - 5, py, PAINT, (0.29, 0.325, 0.05))
    b.face([(x, py + 0.1, z) for x, z in circle(px, pz, 13.5, 14)], PAINT, (0.12, 0.3, 0.36), d=(0, 1, 0))
    lane = chaikin([(0, 27), (4, 70), (-8, 124), (6, 172), (0, E - 4)], 2)
    K.pave(b, lane, 7, y, (0.5, 0.43, 0.31))
    for x, z, yaw, W_, D_ in ((-32, 72, math.pi / 2, 34, 14), (34, 90, -math.pi / 2, 30, 13), (-36, 120, math.pi / 2, 26, 12)):
        f = Frame(x, y(x, z), z, yaw)
        K.house(b, f, W_, D_, 7.5, S, hipped=False, gable_front=False, chim=False, dorm=False, door=False, every=0.4)
        K.pane(b, lambda s, v, o, f=f, D_=D_: f(s, v, D_ / 2 + o), 0, 0, 5, 5.6, "square", 0.35, (0.05, 0.035, 0.02))
        cart(b, *(lambda p: (p.x, y(p.x, p.z), p.z))(f(W_ * 0.3, 0, D_ / 2 + 5)), yaw + 1.2)
    folds = ((-124, 60, 1.2), (124, -40, -1.4), (-100, -116, 0.5), (124, 112, -1.2))
    for cx, cz, gap in folds:
        _fold(b, y, cx, cz, 29, gap)
        _flock(b, y, cx, cz, 23, 22)
    for cx, cz, r, n in ((60, 150, 32, 18), (-70, 160, 32, 18), (10, -130, 44, 26), (-168, -30, 30, 14), (176, 40, 28, 12)):
        _flock(b, y, cx, cz, r, n)
    for p_ in ([(-E + 20, -66), (-44, -66)], [(44, -82), (E - 20, -82)], [(-156, 100), (-156, E - 20)], [(84, 158), (E - 20, 158)]):
        hedgerow(b, p_, y, 3.4, 2.8, 6)
        for k in range(5):
            t = (k + 0.5) / 5
            x, z = p_[0][0] + (p_[1][0] - p_[0][0]) * t, p_[0][1] + (p_[1][1] - p_[0][1]) * t
            tree(b, x, y(x, z), z, rng.uniform(10, 14), rng.uniform(4.5, 6), rng.choice(OAKS))
    for x, z in ((-46, -44), (48, -42), (-64, -14), (68, -4), (40, -58), (-24, -62), (12, -66), (-58, 40), (84, 44)):
        tree(b, x, y(x, z), z, rng.uniform(15, 20), rng.uniform(6.5, 8.5), rng.choice(OAKS))
    b.ao = {"reach": 14}
    return b, (2 * E, 2 * E), 34
