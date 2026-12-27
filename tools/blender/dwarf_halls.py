"""The Dwarves' gates of the Third Age: the front of the kit's delving and of Erebor's Front Gate, cut with the same tools as Belegost's and
Nogrod's (beleriand_towns.py). Designs of our own; nothing is copied from films, games or paintings."""
import math

import beleriand_towns as BT
import city_kit as K
import make_map_free as F
from make_map_free import B, Frame, LIFT, PAINT, STONE, mul, obox, smooth  # noqa: F401


class Onto:
    """Lets the kit's tools build upon another set's builder: faces scaled by `s`, set at `at`, their materials renamed, their colours toned."""

    def __init__(self, b, mats, s=1.0, at=(0.0, 0.0, 0.0), tone=None):
        self.b, self.mats, self.s, self.at, self.rng = b, mats, s, at, b.rng
        self.tone = tone or (lambda p, m, c: c)

    def _p(self, p):
        return (p[0] * self.s + self.at[0], p[1] * self.s + self.at[1], p[2] * self.s + self.at[2])

    def face(self, pts, mat, col=1.0, d=None, away=None, to=None):
        q = [self._p(p) for p in pts]
        c = col if isinstance(col, (tuple, list)) else (col, col, col)
        cen = [sum(p[i] for p in q) / len(q) for i in range(3)]
        self.b.face(q, self.mats[mat], self.tone(cen, mat, c), d=d, away=None if away is None else self._p(away), to=None if to is None else self._p(to))


def erebor_front(b, zp, y0, RGB, scale):
    """The Front Gate of Erebor as Thror's folk cut it, before and after the Dragon: the front in three stages between piers, the gate within nested
    jambs, galleries and windows dark, its stone smirched about the mouth (The Hobbit ch. 11: 'a dark cavernous opening in a great cliff-wall')."""
    def tone(p, m, c):
        d = math.hypot(p[0] * 0.8, (p[1] - y0 - 70 * scale) * 0.7)              # the Dragon's smoke, over and about the opening
        k = 0.5 + 0.5 * smooth(14, 62, d)
        if m == PAINT:
            if c[0] > 0.9 and c[1] > 0.5:                                      # no light in the windows
                return RGB(0.1, 0.11, 0.13)
            return RGB(*c) * (0.55 + 0.45 * k)
        return RGB(min(1.0, c[0] * 1.72), min(1.0, c[1] * 1.8), min(1.0, c[2] * 1.88)) * k
    BT._dwarf_front(Onto(b, {STONE: "dwarf_stone", PAINT: "map_paint"}, scale, (0.0, y0, zp), tone), 0.0, 116.0, 0.0)


def delving_dwarf():
    """A delving of the Dwarves (kit): the mountain's foot cut to a carved front in three stages, the gate within nested jambs, tiers of lit windows; a
    paved terrace before it on a buttressed wall, two eight-sided towers, forges and stone houses, a broad stair down to the road (+Z)."""
    b = B(301)
    E = 230.0
    FY, H, zf = 30.0, 112.0, -28.0
    SC = BT.KHAZ.trim

    def shelf(x, z):
        return FY * smooth(63, 57, z) * (1 - smooth(116, 126, abs(x)))
    ground = BT._dwarf_mount(b, FY, H, E, 150, zf, shelf)
    BT._dwarf_front(b, FY + 0.6, H, zf)
    for s in (-1, 1):
        obox(b, Frame(s * 67, 0, 62, 0), -52, 52, 0, FY + 2.6, -2.5, 2.5, STONE, mul(SC, 0.95))
        for i in range(9):
            obox(b, Frame(s * (20 + i * 12), 0, 64.5, 0), -1.6, 1.6, 0, FY + 0.4, 0, 2.4, STONE, SC)
        BT.dwarf_tower(b, s * 112, 56, FY, 9.5, 48)
        BT.dwarf_tower(b, s * 24, 63, FY - 4, 6.5, 32)
    BT.stair(b, 0, 128, 4.6, 0, 60, FY + 0.7, 28, STONE, mul(SC, 0.98), run=2.6, deep=14)
    y = lambda x, z: ground(x, z) + LIFT                                       # noqa: E731
    plots = K.Plots()
    plots.add(0, 40, 40, 220, 0)
    for s in (-1, 1):
        plots.add(s * 112, 56, 26, 26, 0)
        for zz in (8, 42):
            K.street(b, [(s * 24, zz), (s * 116, zz)], BT.KHAZ, plots, y, width=8, W=(13, 20), D=(12, 15), H=(8, 12), miss=0.05, gap=(1, 4), paving=mul(SC, 0.72), build=BT.dwarf_house,
                     ok=lambda x, z: abs(x) < 112 and z < 55)
        K.street(b, [(s * 20, 106), (s * 104, 112)], BT.KHAZ, plots, y, width=8, W=(12, 18), D=(11, 14), H=(7, 10), miss=0.12, gap=(2, 8), paving=mul(SC, 0.7), build=BT.dwarf_house, ok=lambda x, z: abs(x) < 108)
    b.face([(-7, 5.5, 126), (7, 5.5, 126), (7, 5.2, 222), (-7, 5.2, 222)], PAINT, (0.5, 0.43, 0.32), d=(0, 1, 0))
    BT._dwarf_trees(b, ground, 190, lambda x, z: abs(x) < 130 and z > -60 and z < 134 or abs(x) < 12 or ground(x, z) > 150)
    k = 0.65                                                                   # (the kit's delving is drawn some 300 m across)
    b.V = [v * k for v in b.V]
    b.ao = {"reach": 16}
    return b, (300, 300), 140


def iron_front(b, zp, y0, RGB):
    """Dáin's front in the Iron Hills: the Dwarves' carved front at two thirds the size, its bands of dark iron in place of gold, windows lit."""
    def tone(p, m, c):
        if m == PAINT:
            if c[0] > 0.9 and c[1] > 0.5:
                return RGB(0.98, 0.86, 0.5)
            if c[0] > 0.4 and c[2] < 0.3:                                      # the gold bands, here of iron
                return RGB(0.2, 0.19, 0.2)
            return RGB(*c)
        return RGB(min(1.0, c[0] * 0.98), min(1.0, c[1] * 1.05), min(1.0, c[2] * 1.13))
    BT._dwarf_front(Onto(b, {STONE: "dwarf_stone", PAINT: "map_paint"}, 0.66, (0.0, y0, zp), tone), 0.0, 116.0, 0.0)


def iron_yard(b, zp, y0, RGB):
    """The terrace before it: forges and smiths' houses either side, two watch-towers at its corners, chimneys."""
    def tone(p, m, c):
        if m == PAINT:
            return RGB(*c)
        return RGB(min(1.0, c[0] * 0.98), min(1.0, c[1] * 1.05), min(1.0, c[2] * 1.12))
    o = Onto(b, {STONE: "dwarf_stone", PAINT: "map_paint"}, 1.0, (0.0, y0, zp), tone)
    for s in (-1, 1):
        BT.dwarf_tower(o, s * 99, 86, 0, 8, 34)
        BT.dwarf_house(o, Frame(s * 56, 0, 50, 0), 24, 17, 12, BT.KHAZ)
        BT.dwarf_house(o, Frame(s * 86, 0, 48, 0), 20, 15, 10, BT.KHAZ)
        for u, h in ((s * 64, 30), (s * 46, 26)):                               # the forges' chimneys
            F.prism(o, F.circle(u, 38, 2.6, 6), 6, h, STONE, mul(BT.KHAZ.trim, 0.8))
            F.prism(o, F.circle(u, 38, 3.3, 6), h, h + 2, STONE, BT.KHAZ.trim)
        for u in (s * 52, s * 60):                                              # their open mouths, the fire inside
            obox(o, Frame(u, 0, 58.7, 0), -2.4, 2.4, 0, 6, 0, 0.5, PAINT, (0.98, 0.42, 0.1))


def dimrill_front(b, zp, y0):
    """The Great Gates of Moria over the Dimrill Dale: Durin's folk's front, worn and dark for a thousand years, no light in its windows; the doors
    that the Shadow broke lie shattered on the sill (FR II-5: 'the doors, shattered, had been cast down')."""
    def tone(p, m, c):
        d = math.hypot(p[0], (p[1] - y0) * 0.8)
        k = 0.62 + 0.3 * smooth(8, 50, d) + 0.06 * math.sin(p[0] * 0.7) * math.sin(p[1] * 0.5)
        if m == PAINT:
            if c[0] > 0.9 and c[1] > 0.3:
                return (0.05, 0.05, 0.055)
            if c[0] > 0.4 and c[2] < 0.3:
                return (0.2, 0.17, 0.1)
            return mul(c, 0.7)
        return (c[0] * k * 0.92, c[1] * k * 1.0, c[2] * k * 1.12)                  # grey, like the mountain it is cut from
    BT._dwarf_front(Onto(b, {STONE: STONE, PAINT: PAINT}, 0.6, (0.0, y0 - 1, zp), tone), 0.0, 108.0, 0.0)
    S = (0.42, 0.39, 0.35)
    for u, w, yaw, tilt in ((-13, 19, 0.5, 2.2), (6, 23, -0.4, 1.2), (17, 17, 1.2, 2.6), (-3, 29, 0.1, 0.8)):
        f = Frame(u, y0 - 0.5, zp + w, yaw)
        b.face([f(-3.4, 1.4, -2.4), f(3.2, 1.4 + tilt, -2.0), f(3.6, 1.2 + tilt, 2.6), f(-3.0, 1.2, 2.2)], STONE, mul(S, 1.1), d=(0, 1, 0))
        for p, q in (((-3.4, 1.4, -2.4), (-3.0, 1.2, 2.2)), ((-3.0, 1.2, 2.2), (3.6, 1.2 + tilt, 2.6)), ((3.6, 1.2 + tilt, 2.6), (3.2, 1.4 + tilt, -2.0)), ((3.2, 1.4 + tilt, -2.0), (-3.4, 1.4, -2.4))):
            b.face([f(*p), f(*q), f(q[0], -2, q[2]), f(p[0], -2, p[2])], STONE, mul(S, 0.8), away=f(0, 0, 0))
