"""Beleriand's cities, fortresses, havens and villages of the First Age, built with city_kit.py (and the Eldar's halls and towers of make_map_free.py):
Gondolin, Himring, Barad Eithel, Vinyamar, the havens of the Falas, Minas Tirith on Tol Sirion, the Noldor's common fortress, the cities of the Dwarves
in the Blue Mountains, and the houses of the Edain. Listed in make_map_beleriand.py; conventions of make_map_free.py (real metres, +Y up, the front
toward +Z, a base below y=0, at most 4 materials a piece).

Every design is our own, from the text only (each function names its chapters); nothing is copied from maps, films, games or paintings."""
import math

import beleriand_gondolin as G
import city_kit as K
import elven_towns as ET
import make_map_free as F
import western_towns as WT
from beleriand_realms import _hump, _longhouse, _sea
from city_kit import DARK, Plots, Style, pane
from make_map_free import (B, Elf, Frame, GRASSP, LIFT, PAINT, ROCK, ROCKP, STONE, THATCH, TIMBER, TURF, WHITE, beam, chaikin, circle, cone, cyl, faded,  # noqa: F401
                           fall, fbm, field, frustum, ico, mul, obox, prism, radial, ribbon, smooth, swan_ship, tree)
from numenor_towns import gated_ring, light_tower, mole, painted_gold
from numenor_pieces import white_tree

GRASS = (0.29, 0.325, 0.05)
PINES = [(0.1, 0.2, 0.1), (0.08, 0.17, 0.09), (0.13, 0.23, 0.11)]
OAKS = [(0.2, 0.32, 0.08), (0.16, 0.28, 0.07), (0.25, 0.36, 0.09)]
GOLDP = (0.72, 0.48, 0.13)
_N = dict(roof_mat=PAINT, pitch=(44, 54), hip=0.55, chimney=0.0, dormer=0.12, win_w=1.7, win_h=4.0, gap=4.8, trim=(1.0, 0.97, 0.92))
# The Noldor: pale stone under blue-grey; Gondolin whitest; the sons of Fëanor a harder grey under dark red; the Falathrim sea-blue-green.
NOLDOR = Style(**{**_N, "trim": (0.93, 0.87, 0.78)}, walls=[(0.9, 0.85, 0.77), (0.84, 0.78, 0.69), (0.94, 0.89, 0.81)], roofs=[(0.075, 0.12, 0.125), (0.1, 0.15, 0.155), (0.06, 0.1, 0.105)])
WHITEC = Style(**_N, walls=[(1.0, 0.98, 0.93), (0.96, 0.93, 0.87), (1.0, 0.99, 0.96)], roofs=[(0.1, 0.17, 0.175), (0.14, 0.21, 0.215), (0.08, 0.14, 0.145), (0.17, 0.24, 0.235)])
FEANOR = Style(**{**_N, "hip": 0.4, "chimney": 0.3, "trim": (0.82, 0.75, 0.66)}, walls=[(0.76, 0.69, 0.6), (0.68, 0.61, 0.53), (0.82, 0.75, 0.66)], roofs=[(0.2, 0.03, 0.018), (0.15, 0.024, 0.015), (0.24, 0.045, 0.024)])
FALAS = Style(**_N, walls=[(0.98, 0.95, 0.88), (0.94, 0.89, 0.8), (1.0, 0.98, 0.94)], roofs=[(0.035, 0.13, 0.13), (0.05, 0.17, 0.165), (0.028, 0.1, 0.1), (0.07, 0.2, 0.18)])
E_NOLDOR = Elf(wall_col=(0.91, 0.86, 0.78), roof_col=(0.075, 0.12, 0.125), terrace_col=(0.8, 0.77, 0.71))
E_WHITE = Elf(wall_col=(1.0, 0.98, 0.93), roof_col=(0.1, 0.17, 0.175), terrace_col=(0.88, 0.85, 0.79))
E_FEANOR = Elf(wall_col=(0.78, 0.71, 0.62), roof_col=(0.2, 0.03, 0.018), terrace_col=(0.7, 0.66, 0.6))
E_FALAS = Elf(wall_col=(0.98, 0.95, 0.88), roof_col=(0.035, 0.13, 0.13), terrace_col=(0.82, 0.78, 0.7))
PAVE = (0.86, 0.81, 0.72)


def elven_street_house(EK, turrets=0.12, halls=0.1, every=0.7):
    """A builder for K.street: town-houses, now and then a turreted house or a gabled hall of the Eldar."""
    def build(b, f, W, D, H, S):
        r = b.rng.random()
        if r < turrets:
            F.elf_house(b, f, W, D, H * 0.95, EK, turret=b.rng.choice((-1, 1)), balcony=b.rng.random() < 0.5, base=-5)
        elif r < turrets + halls:
            F.elf_hall(b, f, W * 0.9, D, H * 0.9, EK, rise=W * 0.95, base=-5)
        else:
            K.house(b, f, W, D, H, S, every=every, wins=(True, False, True, True))
    return build


def mountain_paint(grass=(0.6, 0.69, 0.43), steep=0.74, rock=(0.68, 0.65, 0.6), path=None):
    """Grass that gives way to the map's own, pale rock where it is steep; `path(x, z)` -> a colour for trodden or paved ground, or None."""
    def paint(x, z, y, n):
        v = 0.9 + 0.14 * fbm(x, z, 30, 3, 4.0)
        c = path(x, z) if path is not None else None
        if c is not None and n.y > 0.8:
            return PAINT, mul(c, v)
        if n.y < steep:
            return ROCKP, mul(rock, (0.66 + 0.34 * n.y) * (0.9 + 0.12 * math.sin(y / 6.0 + 2 * fbm(x, z, 40, 2, 6.0))))
        return GRASSP, mul(grass, v)
    return paint


def stair(b, x0, z0, y0, x1, z1, y1, w, mat=WHITE, col=PAVE, rail=True, deep=8.0, run=2.6):
    """A straight stair from (x0, z0) at y0 down (or up) to (x1, z1) at y1, solid beneath, low parapets at its sides."""
    L = math.hypot(x1 - x0, z1 - z0)
    n = max(2, int(L / run))
    yaw = math.atan2(x1 - x0, z1 - z0)
    for k in range(n):
        t = (k + 0.5) / n
        f = Frame(x0 + (x1 - x0) * t, 0, z0 + (z1 - z0) * t, yaw)
        y = y0 + (y1 - y0) * t
        obox(b, f, -w / 2, w / 2, y - deep, y, -L / n / 2 - 0.05, L / n / 2 + 0.05, mat, mul(col, 1.05 if k % 2 else 0.97))
        if rail and k % 2 == 0:
            for s in (-1, 1):
                obox(b, f, s * w / 2 - 0.7, s * w / 2 + 0.7, y - deep, y + 2.2, -L / n - 0.05, L / n + 0.05, mat, col)


def corner_keep(b, x, z, y, W, D, H, S, r=6.0, top=18.0, yaw=0.0, roof=None):
    """A great keep: a main block two storeys of tall windows high under a steep hipped roof, round towers at its corners, battlements between."""
    f = Frame(x, y, z, yaw)
    rc = roof or S.roofs[0]
    K.walls4(b, f, W, D, -10, H, S.wall_mat, S.trim)
    for k in range(4):
        at, L = K.side(f, k, W, D)
        n = max(2, int(L / 8))
        for i in range(n):
            s = (i + 0.5) * L / n - L / 2
            for v in (H * 0.3, H * 0.64):
                pane(b, at, s * 0.86, v, 2.4, H * 0.22, "arch", 0.4)
        for i in range(int(L / 4)):
            s = (i + 0.5) * L / int(L / 4) - L / 2
            q = at(s, H, 0.3)
            obox(b, Frame(q.x, q.y, q.z, yaw), -1.0, 1.0, 0, 2.6, -1.0, 1.0, S.wall_mat, S.trim)
    K.roof_hip(b, f, W - 5, D - 5, H + 0.6, 46, S.roof_mat, rc, 0.2)
    for sx in (-1, 1):
        for sz in (-1, 1):
            q = f(sx * W / 2, 0, sz * D / 2)
            K.round_tower(b, q.x, q.z, r, y - 6, H + 14, S, roof=rc, n=10, slits=3, top_h=top)
    pane(b, K.side(f, 0, W, D)[0], 0, -0.3, 7, 11, "arch", 0.6, DARK)


# ============================================================ Gondolin
G_BANDS = [(0.30, 1.0), (0.545, 0.72), (0.78, 0.4), (1.0, 0.0)]                # (terrace's outer edge as r/rim, its height as a share of the crown's rise)
G_CROWN = 58.0


def g_hill(x, z):
    a, t = G._polar(x, z)
    if t <= 1.0:
        return G.TOP + G_CROWN * max(s * (1 - smooth(e, e + 0.03, t)) for e, s in G_BANDS)
    lawn = 1.0
    f = 1 - smooth(1.0, 1.42, t)
    return lawn + (G.TOP - lawn) * f ** 1.5 + 7 * math.sin(a * 9 + 3 * t) * f * (1 - f) * 2


def gondolin():
    """Silm ch. 15, 23; UT 'Of Tuor and his Coming to Gondolin': Gondolin, the hidden city, upon Amon Gwareth in Tumladen: the steep hill of hard smooth rock alone in the
    flat green plain, a great stair climbing to the gate (+Z); white walls along its rim with many towers; streets and courts of white houses rising in three terraces
    with stairs between, gardens and fountains; upon the crown the King's square, Turgon's palace with its tall white tower, and in the court of the
    fountains the images of the Trees of old, Glingal of gold and Belthil of silver."""
    b = B(9201)
    rng = b.rng
    E = G.E
    gz0 = G.rim_r(0.0)

    def top(x, z):
        return g_hill(x, z) + LIFT

    def at(t, a):
        j = 0.018 * math.sin(a * 23 + t * 9) if 1.0 < t < 1.42 else 0.0
        r = G.rim_r(a) * (t + j)
        return r * math.sin(a) * 1.08, r * math.cos(a)

    def tt(x, z):
        return G._polar(x, z)[1]

    def garden(x, z):
        return fbm(x, z, 34, 2, 9.0) > 0.26

    def paint(x, z, y, n, t):
        v = 0.92 + 0.12 * fbm(x, z, 26, 3, 4.0)
        if t < 1.0:
            if n.y < 0.8:
                return WHITE, mul((0.94, 0.91, 0.85), v)
            return (PAINT, mul(GRASS, v)) if t > 0.33 and garden(x, z) else (WHITE, mul((0.86, 0.82, 0.75), v))
        if y > 12 + 8 * fbm(x, z, 18, 2, 5.0) and n.y < 0.9:
            return ROCKP, mul((0.55, 0.54, 0.54), (0.62 + 0.38 * n.y) * (0.88 + 0.14 * math.sin(y / 6.5 + 2 * fbm(x, z, 40, 2, 6.0))))
        return GRASSP, mul((0.62, 0.7, 0.44), v)
    ts = [0.0, 0.15, 0.302, 0.328, 0.4, 0.47, 0.547, 0.573, 0.64, 0.71, 0.782, 0.808, 0.88, 0.94, 0.999, 1.02, 1.06, 1.11, 1.17, 1.24, 1.32, 1.42, 1.54]
    K.terraces(b, at, g_hill, ts, 72, paint)
    field(b, -E, E, -E, E, 28, 28, lambda x, z: 1.0 + 0.5 * fbm(x, z, 60, 2, 7.0), lambda x, z, y, n: (GRASSP, mul((0.8, 0.9, 0.62), 0.92 + 0.12 * fbm(x, z, 30, 3, 4.0))), jitter=0.1,
          keep=lambda x, z: tt(x, z) > 1.36)
    S, EK = WHITEC, E_WHITE
    # ---- the walls along the rim, towers at every corner, the great gate over the stair
    gated_ring(b, lambda a: at(0.972, a), 32, (0.0,), top, 16, 5, S, 6.5, 30, [S.roofs[0], S.roofs[1]], (46, 30, 9.5, 12), S.roofs[0], 7, (0.12, 0.2, 0.3), 10, 9)
    for k in range(4):                                                        # tall watch-towers at the four corners of the wall
        a = math.pi / 4 + math.pi / 2 * k
        x, z = at(0.972, a)
        F.elf_tower(b, x, z, top(x, z), 8.0, 52, EK, n=10, spire=26, base=-14)
    # ---- the great stair on its causeway of white stone, a gate-tower half-way
    zf = gz0 + G.STAIR_LEN
    y_at = lambda z: G.TOP + 1.2 - (G.TOP - 1.0) * (z - gz0 - 4) / (zf - gz0 - 4)      # noqa: E731
    n = 40
    for k in range(n):
        z0, z1 = gz0 - 4 + (zf - gz0 + 4) * k / n, gz0 - 4 + (zf - gz0 + 4) * (k + 1) / n
        y = min(G.TOP + 1.2, y_at((z0 + z1) / 2))
        obox(b, Frame(0, 0, z0, 0), -8, 8, -1, y, 0, z1 - z0 + 0.05, WHITE, mul(PAVE, 1.1 if k % 2 else 1.02))
        for s in (-1, 1):
            obox(b, Frame(s * 8.6, 0, z0, 0), -1.1, 1.1, -1, y + 2.6, 0, z1 - z0 + 0.05, WHITE, S.trim)
            if k % 5 == 2 and k < n - 3:
                obox(b, Frame(s * 10.4, 0, z0, 0), -1.4, 1.4, -1, y - 2, -2, 2, WHITE, mul(S.trim, 0.95))      # buttresses
                pane(b, lambda q, v, o, s=s, z0=z0: F.Vector((s * (9.72 + o), v, z0 + 6.5 - s * q)), 0, max(0, y - 26), 6, min(18, y - 6), "round", 0.2, (0.3, 0.27, 0.23)) if y > 14 else None
    zm = (gz0 + zf) / 2
    K.gatehouse(b, Frame(0, y_at(zm), zm, 0), 34, 17, S, depth=11, tower_r=6, roof=S.roofs[1], arch_w=10, n=8, base=-44)
    ribbon(b, [(0, zf - 2), (2, zf + 50), (-6, zf + 90)], 9, lambda x, z: 1.6, WHITE, PAVE, step=10)
    # ---- the ways up through the terraces: five avenues with stairs at the terraces' walls
    plots = Plots()
    AV = [0.0, 1.22, 2.5, -2.5, -1.22]
    for g in AV:
        for t0, t1 in ((0.95, 0.812), (0.78, 0.577), (0.543, 0.332)):
            K.pave(b, [at(t0, g), at(t1, g)], 9, top, PAVE, WHITE, lift=0.6, step=10)
        for e in (0.78, 0.545, 0.30):
            p, q = at(e + 0.075, g), at(e - 0.012, g)
            stair(b, *p, top(*p) + 0.4, *q, top(*q) + 0.4, 8.5, run=1.6, deep=16)
        p, q = at(0.96, g), at(0.26, g)
        plots.add((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, 11, math.hypot(p[0] - q[0], p[1] - q[1]), g)
    # ---- markets and fountain-squares, domed halls, the towers of the twelve houses
    for k, (t, g) in enumerate(((0.675, 0.62), (0.675, 1.9), (0.675, math.pi), (0.675, -1.85), (0.675, -0.6), (0.88, 0.75), (0.88, 2.0), (0.88, -2.1), (0.88, -0.8), (0.44, 0.6), (0.44, 1.9), (0.44, -1.9), (0.44, -0.6))):
        x, z = at(t, g)
        y0 = top(x, z)
        plots.add(x, z, 30, 30, g)
        K.disc(b, x, y0 + 0.5, z, 14.5, mul(PAVE, 1.08), 14, WHITE)
        if k % 3 == 0:
            F.elf_rotunda(b, x, z, y0 + 0.3, 9.5, 12, EK, n=10)
        elif k % 3 == 1:
            K.fountain_(b, x, y0 + 0.5, z, 5.0, S, mat=WHITE)
            for i in range(5):
                q = F.P(math.tau * i / 5 + g, 11, x, z)
                K.cypress(b, q[0], y0, q[1], 10)
        else:
            F.elf_hall(b, Frame(x, y0 + 0.3, z, g), 16, 25, 13, EK, rise=19)
    for k in range(12):                                                       # the twelve houses of the Gondothlim, each its tower
        g, t = 0.31 + math.tau * k / 12, (0.5, 0.73, 0.915)[k % 3]
        x, z = at(t, g)
        if plots.take(x, z, 15, 15, g):
            F.elf_tower(b, x, z, top(x, z), 5.0, (62, 50, 44)[k % 3], EK, n=8, spire=22, base=-8)
    # ---- the streets
    ok = lambda x, z: all(abs(tt(x, z) - e) > 0.045 for e, _ in G_BANDS[:3]) and 0.35 < tt(x, z) < 0.94             # noqa: E731
    for t in (0.40, 0.505, 0.62, 0.725, 0.845, 0.918):
        P_ = [at(t, math.tau * i / 64) for i in range(65)]
        K.pave(b, P_, 5.5, top, PAVE, WHITE, lift=0.45, step=40)
        K.street(b, P_, S, plots, top, width=5.5, W=(9.5, 14.5), D=(9, 11.5), H=(9, 16), ok=ok, miss=0.05, gap=(0.0, 3.0), paving=None, build=elven_street_house(EK, 0.05, 0.05, 0.55))
    k = 0
    for _ in range(900):
        x, z = at(math.sqrt(rng.uniform(0.11, 0.88)), rng.uniform(0, math.tau))
        if k < 110 and ok(x, z) and plots.take(x, z, 6, 6, 0):
            (K.cypress if rng.random() < 0.4 else K.green)(b, x, top(x, z), z, rng.uniform(8, 12))
            k += 1
    # ---- the crown: the King's square and palace, his tower, the court of the fountains, the Two Trees' images
    Y = top(0, 0) + 0.6
    K.plate(b, [at(0.285, math.tau * i / 28) for i in range(28)], Y, WHITE, mul(PAVE, 1.1), cells=18)
    for i in range(28):                                                      # the parapet of the square
        p, q = at(0.288, math.tau * i / 28), at(0.288, math.tau * (i + 1) / 28)
        g = math.tau * (i + 0.5) / 28
        if any(abs(math.atan2(math.sin(g - a), math.cos(g - a))) < 0.14 for a in AV):
            continue
        L = math.hypot(p[0] - q[0], p[1] - q[1]) / 2
        obox(b, Frame((p[0] + q[0]) / 2, Y, (p[1] + q[1]) / 2, g), -L, L, -4, 2.4, -0.8, 0.8, WHITE, S.trim)
    F.elf_tower(b, 0, -36, Y, 11.5, 140, EK, n=12, spire=56, base=-8)          # the Tower of the King
    for sx, sz, h in ((-1, -1, 60), (1, -1, 60)):
        F.elf_tower(b, sx * 27, -34, Y, 5.2, h, EK, n=8, spire=24)
    F.elf_hall(b, Frame(0, Y, -10, 0), 24, 34, 22, EK, rise=27)                    # the palace
    K.colonnade(b, Frame(0, Y, 11, 0), 26, 12, 8, col=S.trim, r=0.9, deep=4)
    for s in (-1, 1):
        F.elf_hall(b, Frame(s * 24, Y, -12, s * math.pi / 2), 15, 24, 13, EK, rise=16)
        F.elf_pavilion(b, s * 41, 6, Y, 5, 7, EK)
        K.fountain_(b, s * 9, Y, 26, 4.4, S, mat=WHITE)
        K.fountain_(b, s * 34, Y, 26, 3.4, S, mat=WHITE)
    # Glingal, wrought of gold in the likeness of Laurelin; Belthil of silver in that of Telperion
    gx, gz = -22, 36
    cyl(b, gx, gz, 1.3, Y - 1, Y + 11, 7, PAINT, GOLDP, top=False)
    for i, (dx, dy, dz, r) in enumerate(((0, 17, 0, 5.2), (4.6, 12.5, 1.5, 3.6), (-4.4, 13, -1.2, 3.7), (0.5, 12, 4.4, 3.4), (-0.6, 12.4, -4.5, 3.4), (0, 21.5, 0, 3.0))):
        ico(b, (gx + dx, Y + dy, gz + dz), r, PAINT, mul((0.86, 0.58, 0.14), 0.92 + 0.05 * i), squash=(1, 0.8, 1))
    white_tree(b, 22, Y, 36, 24, rng, bloom=True)
    # ---- groves on Tumladen's lawns
    for _ in range(420):
        x, z = rng.uniform(-E + 40, E - 40), rng.uniform(-E + 40, E - 40)
        if tt(x, z) < 1.5 or abs(x) < 34 and z > 0 or fbm(x, z, 90, 2, 11.0) < 0.15:
            continue
        tree(b, x, 1.0, z, rng.uniform(13, 20), rng.uniform(4.5, 7), rng.choice(OAKS), kind=rng.choice(["round", "tall"]))
    painted_gold(b)
    b.ao = {"reach": 22}
    return b, (2 * E, 2 * E), Y + 140 + 56


# ============================================================ the Noldor's fortresses
def himring():
    """Silm ch. 14, 18: 'the great hill of Himring', the Ever-cold, 'wide-shouldered, bare of trees, and flat upon its summit': the strongest of the march-fortresses of the sons of Fëanor,
    Maedhros's citadel. A lower wall about the hill's shoulder with a gate (+Z), a ramp climbing to the upper wall along the summit's rim with its square towers; within,
    the great keep with its four corner towers and the watch-tower that saw all Ard-galen, barracks, forges, stables and halls in ranks about paved yards; red banners."""
    b = B(9301)
    rng = b.rng
    S, EK = FEANOR, E_FEANOR
    E = 230.0

    def hill(x, z):
        r = math.hypot(x, z)
        return 40 * (1 - smooth(113, 131, r)) + 28 * (1 - smooth(171, 216, r))

    def ground(x, z):
        return hill(x, z) + 1.0 * fbm(x, z, 34, 3, 1.0) * smooth(30, 60, math.hypot(x, z))
    YARD = (0.42, 0.36, 0.26)
    pt = mountain_paint((0.58, 0.65, 0.43), 0.8, (0.6, 0.58, 0.55), lambda x, z: YARD if math.hypot(x, z) < 108 else None)

    def at_(t, a):
        r = t * (1 + (0.022 * math.sin(a * 21 + t) if t in (118.0, 124.0, 180.0, 192.0) else 0))
        return r * math.sin(a), r * math.cos(a)
    K.terraces(b, at_, ground, [0.0, 40.0, 75.0, 108.0, 113.0, 118.0, 124.0, 131.0, 145.0, 160.0, 171.0, 180.0, 192.0, 205.0, 217.0, 229.0], 64, lambda x, z, y, n, t: pt(x, z, y, n))
    y = lambda x, z: ground(x, z) + LIFT                                       # noqa: E731
    gated_ring(b, lambda a: F.P(a, 166), 20, (0.0,), y, 9, 4.5, S, 6.0, 20, None, (38, 22, 7.5, 10), S.roofs[0], 8, (0.5, 0.03, 0.02), 8, 12)
    # the upper wall, square towers at its corners
    at = lambda a: F.P(a, 106)                                                # noqa: E731
    gated_ring(b, at, 16, (0.0,), y, 15, 6, S, 0, 30, None, (44, 28, 9.5, 11), S.roofs[0], 7, (0.5, 0.03, 0.02), 10, 14)
    for i in range(16):
        a = math.tau * (i + 0.5) / 16
        x, z = at(a)
        if i in (0, 15):
            continue
        K.square_tower(b, Frame(x, y(x, z), z, a), 14, 27 if i % 2 else 34, S, roof=i % 2 == 0, rc=S.roofs[i % 3], base=-16, pitch=52)
    plots = Plots()
    ky = y(0, -22)
    corner_keep(b, 0, -22, ky, 50, 40, 38, S, r=8, top=22)
    F.elf_tower(b, 0, -50, ky, 10.5, 100, EK, n=12, spire=42, base=-8)
    K.banner(b, 0, ky + 142, -50, 12, (0.55, 0.05, 0.03), 13, 6)
    plots.add(0, -26, 72, 70, 0)
    prism(b, [(-20, 0), (20, 0), (20, 34), (-20, 34)], ky - 2, ky + 0.5, WHITE, mul(PAVE, 0.95))      # the parade before the keep
    plots.add(0, 44, 26, 100, 0)
    plots.add(0, 140, 16, 60, 0)
    K.pave(b, [(0, 34), (0, 100)], 10, y, mul(PAVE, 0.9), WHITE, 0.5)
    stair(b, 0, 160, y(0, 160) + 0.4, 0, 112, y(0, 104) + 0.3, 11, col=mul(PAVE, 0.88), run=2.2, deep=16)
    stair(b, 0, 222, y(0, 222) + 0.6, 0, 170, y(0, 168) + 0.4, 10, col=mul(PAVE, 0.85), run=2.6, deep=14)
    K.hall(b, Frame(-52, y(-52, 14), 14, 0), 17, 40, 14, S, aisle=5, lantern=True)
    plots.add(-52, 14, 32, 48, 0)
    for x, z, w, d, h in ((52, 34, 34, 12, 9), (52, 14, 34, 12, 9), (54, -6, 34, 12, 9)):              # barracks in ranks
        K.house(b, Frame(x, y(x, z), z, 0), w, d, h, S, hipped=False, gable_front=False, chim=True, dorm=True)
        plots.add(x, z, w + 4, d + 5, 0)
    K.street(b, K.arc(0, 0, 80, 0.3, math.tau - 0.3, 12), S, plots, y, width=5, W=(12, 20), D=(9, 11.5), H=(7, 11), sides=(1, -1), ok=lambda x, z: math.hypot(x, z) < 94, miss=0.12, gap=(1, 5), paving=None, every=0.8)
    K.street(b, K.arc(0, 0, 141, 0.35, math.tau - 0.35, 14), S, plots, y, width=5, W=(10, 16), D=(8, 10), H=(6, 8), sides=(1,), ok=lambda x, z: 134 < math.hypot(x, z) < 158, miss=0.45, gap=(4, 20), paving=(0.4, 0.34, 0.25), every=0.8)
    for s in (-1, 1):
        K.banner(b, s * 16, y(0, 106) + 45, 108, 8, (0.55, 0.05, 0.03), 9, 5)
    for _ in range(44):                                                      # pines on the lowest slopes only: the hill is bare
        a, r = rng.uniform(0, math.tau), rng.uniform(192, 222)
        x, z = r * math.cos(a), r * math.sin(a)
        if abs(x) > 20 or z < 0:
            tree(b, x, ground(x, z), z, rng.uniform(15, 21), rng.uniform(4, 6), rng.choice(PINES), kind="tall")
    painted_gold(b)
    b.ao = {"reach": 18}
    return b, (460, 460), 215


def fort_elven():
    """A march-fortress of the Noldor (Silm ch. 13-14, the leaguer of Angband): on a low knoll, a curtain wall with round spired towers and a great gate (+Z); within, a keep with
    corner towers and a tall watch-tower, a hall, barracks and stables about a paved yard; the Noldor's blue banners."""
    b = B(9101)
    rng = b.rng
    S, EK = NOLDOR, E_NOLDOR
    E = 170.0

    def raw(x, z):
        r = math.hypot(x / 1.08, z)
        return 2 + 26 * (1 - smooth(104, 152, r)) + 1.6 * fbm(x, z, 40, 3, 1.0)
    ground = faded(raw, -E, E, -E, E, 14)
    field(b, -E, E, -E, E, 40, 40, ground, mountain_paint(steep=0.76, path=lambda x, z: (0.44, 0.38, 0.27) if math.hypot(x / 1.08, z) < 90 else None), jitter=0.12)
    y = lambda x, z: ground(x, z) + LIFT                                       # noqa: E731
    gated_ring(b, lambda a: (98 * 1.08 * math.sin(a), 98 * math.cos(a)), 12, (0.0,), y, 13, 5, S, 7.5, 25, [S.roofs[0], S.roofs[1]], (42, 25, 8.5, 11), S.roofs[0], 7, (0.05, 0.1, 0.22), 10, 10, alt=False)
    ky = y(0, -26)
    corner_keep(b, 0, -26, ky, 40, 30, 30, S, r=6.2, top=18)
    F.elf_tower(b, 0, -52, ky, 8, 72, EK, n=10, spire=32, base=-8)
    K.banner(b, 0, ky + 104, -52, 9, (0.05, 0.1, 0.24), 10, 5)
    plots = Plots()
    plots.add(0, -34, 60, 62, 0)
    plots.add(0, 44, 16, 90, 0)
    K.pave(b, [(0, -6), (0, 94)], 9, y, PAVE, WHITE, 0.5)
    K.hall(b, Frame(-46, y(-46, 14), 14, 0), 15, 34, 12, S, aisle=4.5, lantern=True)
    plots.add(-46, 14, 28, 42, 0)
    for z in (28, 8, -12):
        K.house(b, Frame(46, y(46, z), z, 0), 30, 11, 8, S, hipped=False, gable_front=False, dorm=True)
        plots.add(46, z, 33, 15, 0)
    K.street(b, K.arc(0, 0, 74, 0.32, math.tau - 0.32, 12), S, plots, y, width=5, W=(11, 17), D=(9, 11), H=(7, 10), sides=(1, -1), ok=lambda x, z: math.hypot(x / 1.08, z) < 87, miss=0.15, gap=(1, 6), paving=None, every=0.8)
    for _ in range(40):
        a, r = rng.uniform(0, math.tau), rng.uniform(128, 165)
        x, z = r * math.cos(a), r * math.sin(a)
        if abs(x) > 20 or z < 60:
            tree(b, x, ground(x, z), z, rng.uniform(14, 20), rng.uniform(4, 6), rng.choice(PINES), kind="tall")
    painted_gold(b)
    b.ao = {"reach": 16}
    return b, (340, 340), 135


def barad_eithel():
    """Silm ch. 13, 14, 18, 20: Eithel Sirion, the Well of Sirion on the eastern side of Ered Wethrin, and Barad Eithel, the fortress of Fingolfin and Fingon, looking out over Ard-galen. A shelf under the
    mountain wall (-Z) crowned by a double-walled fortress, its tall tower on the cliff's brink; ranks of halls and barracks against the mountain; a stair-way down
    the cliff to a lower gate; between them the spring breaking from the rock in a fall, a pool, and the young Sirion running east (+Z)."""
    b = B(9302)
    rng = b.rng
    S, EK = NOLDOR, E_NOLDOR
    E = 230.0
    SH, SH2 = 52.0, 70.0
    sx = lambda z: -40 * smooth(100, 196, z) - 65 * max(0.0, z - 196) / 51             # noqa: E731   (the young Sirion, to where the map's own takes it up)

    def raw(x, z):
        mount = 128 * smooth(-66, -176, z) * (0.85 + 0.15 * fbm(x, z, 60, 3, 1.0)) * _hump(x, z, E)
        w = 1 - smooth(116, 142, abs(x) + 6 * math.sin(z / 14))
        shelf = SH * smooth(46, 36, z + 5 * math.sin(x / 17)) * w
        inner = SH2 * smooth(-8, -14, z) * (1 - smooth(92, 100, abs(x)))
        foot = 4 + 2 * fbm(x, z, 40, 2, 2.0)
        y = max(mount, shelf, inner, foot)
        d = abs(x - sx(z))
        return y + (1.5 - y) * (1 - smooth(10, 18, d)) * smooth(48, 60, z)
    ground = faded(raw, -E, E, -E, E, 34)
    field(b, -E, E, -E, E, 60, 60, ground, mountain_paint(steep=0.76, path=lambda x, z: (0.46, 0.4, 0.3) if abs(x) < 108 and -64 < z < 34 else None), jitter=0.12)
    ys, yi = SH + LIFT, SH2 + LIFT
    y = lambda x, z: ground(x, z) + LIFT                                       # noqa: E731
    # ---- the outer wall round the shelf, the inner terrace's retaining wall
    ring = [(-112, -58), (-122, -10), (-108, 26), (-58, 36), (58, 36), (108, 26), (122, -10), (112, -58)]
    K.wall_loop(b, ring, lambda x, z: ys, 13, 5, S, tower_r=8, tower_h=27, roof=[S.roofs[0], S.roofs[1]], alt=False, ext=0.6, merlon=7, foot=12, slits=0, n=10)
    obox(b, Frame(0, ys - 4, -10, 0), -100, 100, 0, yi - ys + 6.4, -2, 2, WHITE, S.trim)
    for i in range(12):
        x = -91.7 + i * 16.7
        obox(b, Frame(x, ys, -7.4, 0), -1.5, 1.5, -4, yi - ys + 1, -1, 1.4, WHITE, mul(S.trim, 0.95))
    # ---- the Tower of the Well on the brink, over the spring
    prism(b, circle(0, 26, 21, 12), ys - 26, ys + 8, WHITE, mul(S.trim, 0.96))
    K.merlons(b, 0, 26, 21, ys + 8, 24, 2.2, WHITE, S.trim)
    F.elf_tower(b, 0, 26, ys + 8, 12, 124, EK, n=12, spire=48, base=-4)
    for i in range(4):
        p = F.P(math.pi / 4 + math.pi / 2 * i, 17, 0, 26)
        F.elf_tower(b, p[0], p[1], ys + 6, 3.4, 40, EK, n=8, spire=15, balcony=False)
    K.banner(b, 0, ys + 181, 26, 12, (0.06, 0.12, 0.28), 13, 6)
    # ---- the inner ward: the King's hall and keep against the mountain
    corner_keep(b, -36, -36, yi, 40, 28, 28, S, r=6, top=18)
    K.hall(b, Frame(28, yi, -36, math.pi / 2), 18, 44, 15, S, aisle=6, lantern=True)
    for x in (-78, 76):
        K.square_tower(b, Frame(x, yi, -30, 0), 14, 34, S, rc=S.roofs[0], pitch=54)
    for s in (-1, 1):
        stair(b, s * 66, 6, ys + 0.4, s * 66, -14, yi + 0.4, 10, run=1.7, deep=14)
    plots = Plots()
    plots.add(0, 26, 48, 48, 0)
    for s in (-1, 1):
        plots.add(s * 66, -4, 13, 24, 0)
        K.street(b, [(s * 26, 10), (s * 104, 8)], S, plots, lambda x, z: ys, width=5, W=(12, 18), D=(9, 11), H=(7, 11), sides=(1, -1), miss=0.05, gap=(1, 3), paving=mul(PAVE, 0.9), every=0.8)
    # ---- the way down the cliff to the lower gate
    pts = [(96, 34, ys), (96, 62, 30), (60, 78, 16), (44, 104, 5.5)]
    for (x0, z0, h0), (x1, z1, h1) in zip(pts[:-1], pts[1:]):
        stair(b, x0, z0, h0 + 0.5, x1, z1, h1 + 0.5, 9, run=2.4, deep=12)
        prism(b, circle(x1, z1, 7.5, 8), h1 - 14, h1 + 0.6, WHITE, PAVE)
    K.gatehouse(b, Frame(44, 5, 118, 0), 32, 19, S, depth=11, tower_r=6.5, roof=S.roofs[0], arch_w=9, n=8, drapes=(0.06, 0.12, 0.28))
    for (p, q) in (((-60, 116), (28, 118)), ((60, 118), (128, 108))):
        if p[0] < 0:
            K.wall_run(b, (-60, 116), (-22, 118), 5, 13, 4, S, merlon=6)
            K.wall_run(b, (22, 118), (29, 118), 5, 13, 4, S, merlon=6)
        else:
            K.wall_run(b, p, q, 5, 13, 4, S, merlon=6)
    for x, z in ((-60, 116), (-22, 118), (22, 118), (128, 108)):
        K.round_tower(b, x, z, 6, 4, 20, S, roof=S.roofs[1], n=8, slits=2)
    # ---- the Well
    fall(b, (0, SH - 7, 45), 3.0, 11, (0, 1))
    b.face([(x, 2.6, z) for x, z in circle(0, 70, 19, 14)], PAINT, (0.24, 0.48, 0.56), d=(0, 1, 0))
    for k in range(14):
        p = F.P(math.tau * k / 14, 20.5, 0, 70)
        ico(b, (p[0], 2.2, p[1]), rng.uniform(2, 3.6), ROCKP, (0.78, 0.72, 0.65), squash=(1, 0.7, 1))
    pts = [(sx(z), z) for z in range(82, 203, 10)]
    b.face([(x - 7, 2.5, z) for x, z in pts] + [(x + 7, 2.5, z) for x, z in pts[::-1]], PAINT, (0.24, 0.48, 0.56), d=(0, 1, 0))
    for _ in range(90):
        x, z = rng.uniform(-E + 10, E - 10), rng.uniform(-200, E - 10)
        if abs(x) < 135 and -70 < z < 132 or abs(x - sx(z)) < 20 and z > 0 or abs(x - 44) < 16 and z > 100:
            continue
        tree(b, x, ground(x, z), z, rng.uniform(14, 21), rng.uniform(4, 6), rng.choice(PINES), kind="tall")
    painted_gold(b)
    b.ao = {"reach": 20}
    return b, (460, 460), 245


def vinyamar():
    """UT 'Of Tuor and his Coming to Gondolin'; Silm ch. 13, 15: Vinyamar, the house of Turgon in Nevrast under Mount Taras by the sea, 'the most ancient of all the works of stone that the Noldor built in the
    lands of their exile': terraces above the shore, wide stairs, the great pillared hall whose doors looked on the western sea, towers and lesser halls and streets of
    houses; empty since he went to Gondolin, grass in its courts and young trees on its stairs. The sea is at +Z."""
    b = B(9304)
    rng = b.rng
    S, EK = NOLDOR, E_NOLDOR
    E = 230.0
    T1, T2, T3 = 20.0, 36.0, 54.0

    def raw(x, z):
        mount = 104 * smooth(-104, -196, z) * (0.85 + 0.15 * fbm(x, z, 60, 3, 1.0)) * _hump(x, z, E)
        w = 1 - smooth(128, 176, abs(x))
        terr = max(T1 * smooth(104, 98, z), T2 * smooth(50, 44, z), T3 * smooth(-22, -28, z)) * w
        slope = 34 * smooth(150, 0, z) * _hump(x, z, E) * (1 - w)
        return max(mount, terr, slope, 1.5) + 1.2 * fbm(x, z, 30, 2, 3.0) * (1 - w)
    ground = faded(raw, -E, E, -E, E, 20)
    MOSS = lambda x, z: (0.5, 0.47, 0.34) if abs(x) < 128 and -100 < z < 98 and fbm(x, z, 22, 2, 8.0) < 0.1 else None       # noqa: E731
    field(b, -E, E, -E, E, 60, 60, ground, mountain_paint(steep=0.76, path=MOSS), jitter=0.1)
    y = lambda x, z: ground(x, z) + LIFT                                       # noqa: E731
    for (T, zz, w, lo) in ((T1, 101, 126, 0), (T2, 47, 126, T1), (T3, -25, 122, T2)):          # the terraces' walls, arched, with balustrades
        for s in (-1, 1):
            obox(b, Frame(s * (w + 13) / 2, 0, zz, 0), -(w - 13) / 2, (w - 13) / 2, lo - 5, T + 2.8, -1.8, 1.8, WHITE, mul(S.trim, 0.97))
        for i in range(int(w / 9)):
            for s in (-1, 1):
                x = s * (17 + i * 9)
                if abs(x) < w - 4:
                    pane(b, lambda q, v, o, x=x, zz=zz: F.Vector((x + q, v, zz + 1.8 + o)), 0, lo, 4.6, (T - lo) * 0.72, "round", 0.3, (0.24, 0.21, 0.17))
        stair(b, 0, zz + 22, lo + 0.6, 0, zz - 3, T + 0.6, 22, run=1.9, deep=14)
    K.pave(b, [(0, 121), (4, 160), (-6, 200), (-2, 224)], 9, y, mul(PAVE, 0.85), WHITE, 0.6, 10)
    # ---- the great hall, its porch of pillars facing the sea, towers at its corners
    Y = T3 + LIFT
    prism(b, [(-48, -98), (48, -98), (48, -34), (-48, -34)], Y - 3, Y + 2.4, WHITE, PAVE)
    F.elf_hall(b, Frame(0, Y + 2.4, -68, 0), 34, 52, 24, EK, rise=33)
    K.colonnade(b, Frame(0, Y + 2.4, -37, 0), 46, 16, 10, col=S.trim, r=1.25, beam_h=2.6, deep=6)
    for s in (-1, 1):
        F.elf_tower(b, s * 34, -88, Y, 7.5, 72, EK, n=10, spire=30)
        F.elf_hall(b, Frame(s * 72, Y, -62, s * 0.1), 18, 34, 13, EK, rise=18)
        F.elf_rotunda(b, s * 100, -44, Y, 10, 12, EK, n=10)
        F.elf_pavilion(b, s * 112, 30, T2 + LIFT, 6, 8, EK)
        F.elf_tower(b, s * 118, 88, T1 + LIFT, 6, 40, EK, n=8, spire=18)
        K.fountain_(b, s * 26, T2 + LIFT, 14, 5.5, S, mat=WHITE)
    # ---- the houses in their streets on the two lower terraces
    plots = Plots()
    plots.add(0, 40, 30, 200, 0)
    for s in (-1, 1):
        plots.add(s * 26, 14, 16, 16, 0)
        plots.add(s * 112, 30, 18, 18, 0)
        plots.add(s * 118, 88, 16, 16, 0)
        K.street(b, [(s * 20, 74), (s * 122, 74)], S, plots, lambda x, z: T1 + LIFT, width=6, W=(11, 16), D=(10, 13), H=(8, 13), miss=0.12, gap=(1, 6), paving=mul(PAVE, 0.92), build=elven_street_house(EK, 0.2, 0.15))
        K.street(b, [(s * 40, 8), (s * 120, 8)], S, plots, lambda x, z: T2 + LIFT, width=6, W=(11, 16), D=(11, 14), H=(9, 14), miss=0.1, gap=(1, 6), paving=mul(PAVE, 0.92), build=elven_street_house(EK, 0.25, 0.2))
    for _ in range(300):                                                    # young trees in the courts, woods beyond
        x, z = rng.uniform(-E + 10, E - 10), rng.uniform(-E + 10, 138)
        inside = abs(x) < 130 and -104 < z < 104
        if inside and (rng.random() < 0.8 or not plots.take(x, z, 9, 9, 0) or z < -28) or not inside and rng.random() < 0.6 or abs(x) < 16:
            continue
        tree(b, x, ground(x, z), z, rng.uniform(9, 13) if inside else rng.uniform(13, 19), rng.uniform(3.5, 4.5) if inside else rng.uniform(5, 7), rng.choice(OAKS))
    painted_gold(b)
    b.ao = {"reach": 18}
    return b, (460, 460), 150


def tol_sirion():
    """Silm ch. 14, 18, 19: Tol Sirion, the isle in the Pass where Finrod built the watch-tower Minas Tirith; Lúthien stood upon the bridge that led to it and sang. A steep rocky isle along the river
    (+Z downstream), walled about its rim with towers; the great white tower at its northern head looking up the pass on its bastion, a hall, houses and barracks
    in the wards below it, a gate-house on the west and the bridge on its arches to the bank."""
    b = B(9201)
    rng = b.rng
    S, EK = NOLDOR, E_NOLDOR
    WL = 4.0
    L, W = 170.0, 78.0

    def isle(x, z):
        e = math.hypot(x / W, z / L) * (1 + 0.03 * math.sin(7 * math.atan2(x, z)))
        lev = 34 + 9 * (1 - smooth(-20, -14, z)) + 12 * (1 - smooth(-66, -60, z))                  # three wards rising to the north
        return (1 - smooth(0.84, 1.0, e)) * lev

    def raw(x, z):
        i = isle(x, z)
        return WL - 6 + i + (1.0 * fbm(x, z, 14, 2, 3.0) if 0.1 < i < 30 else 0.0)
    E = 280.0
    ground = faded(raw, -E, E, -E, E, 40)
    lawn = mountain_paint((0.74, 0.84, 0.58), 0.76, path=lambda x, z: (0.48, 0.42, 0.31) if math.hypot(x / W, z / L) < 0.76 else None)

    def paint(x, z, y, n):
        return (PAINT, (0.36, 0.33, 0.26)) if y < WL + 1.2 else lawn(x, z, y, n)
    field(b, -E, E, -E, E, 36, 60, ground, paint, jitter=0.1)
    b.face([(150 * math.cos(a), WL, 262 * math.sin(a)) for a in [math.tau * k / 40 for k in range(40)]], PAINT, (0.24, 0.46, 0.55), d=(0, 1, 0))
    y = lambda x, z: ground(x, z) + LIFT                                       # noqa: E731
    at = lambda a, t=0.8: (W * t * math.sin(a), L * t * math.cos(a))              # noqa: E731
    n = 20
    pts = [at(math.tau * (i + 0.5) / n) for i in range(n)]
    K.wall_loop(b, pts, y, 10, 4, S, closed=True, tower_r=0, ext=0.5, merlon=6, foot=14, slits=0)
    for i, (x, z) in enumerate(pts):
        if i % 2 == 0:
            K.round_tower(b, x, z, 5.6, y(x, z) - 1, 22, S, roof=S.roofs[i % 3], n=8, slits=2)
    # ---- the wards' cross walls with their stairs
    for zz, w in ((-17, 58), (-63, 50)):
        lo, hi = y(0, zz + 5), y(0, zz - 5)
        obox(b, Frame(0, 0, zz, 0), -w, w, lo - 4, hi + 7, -2, 2, WHITE, S.trim)
        K.gatehouse(b, Frame(0, hi - 1, zz, 0), 26, 16, S, depth=8, tower_r=5, roof=S.roofs[1], arch_w=7, n=8, base=-14)
        stair(b, 0, zz + 20, lo + 0.4, 0, zz + 2, hi + 0.4, 9, run=1.8, deep=10)
    # ---- Minas Tirith
    ty = y(0, -100)
    prism(b, circle(0, -100, 23, 12), ty - 14, ty + 9, WHITE, mul(S.trim, 0.96))
    K.merlons(b, 0, -100, 23, ty + 9, 26, 2.2, WHITE, S.trim)
    F.elf_tower(b, 0, -100, ty + 9, 11.5, 116, EK, n=12, spire=46)
    for i in range(6):
        p = F.P(math.tau * (i + 0.5) / 6, 18.5, 0, -100)
        F.elf_tower(b, p[0], p[1], ty + 6, 3.4, 34, EK, n=8, spire=15, balcony=False)
    K.banner(b, 0, ty + 170, -100, 10, (0.06, 0.2, 0.12), 11, 5)
    # ---- the hall and the houses
    K.hall(b, Frame(-20, y(-20, -40), -40, math.pi / 2), 15, 30, 13, S, aisle=5, lantern=True)
    corner_keep(b, 26, -40, y(26, -40), 22, 18, 20, S, r=4, top=12)
    plots = Plots()
    plots.add(0, 0, 14, 260, 0)
    plots.add(-20, -40, 42, 28, 0)
    plots.add(-W * 0.8, 36, 60, 18, 0)
    K.pave(b, [(0, 4), (0, 112)], 7, y, PAVE, WHITE, 0.5)
    K.street(b, [(0, 6), (0, 116)], S, plots, y, width=8, W=(10, 14), D=(9, 12), H=(7, 12), ok=lambda x, z: math.hypot(x / W, z / L) < 0.7 and not (x < 0 and 26 < z < 46), miss=0.03, gap=(0.5, 3), paving=None, build=elven_street_house(EK, 0.2, 0.15))
    for s in (-1, 1):
        K.street(b, [(s * 34, 2), (s * 30, 96)], S, plots, y, width=5, W=(10, 14), D=(8, 10), H=(6, 10), ok=lambda x, z: math.hypot(x / W, z / L) < 0.7 and not (x < 0 and 26 < z < 46), miss=0.05, gap=(1, 4), paving=mul(PAVE, 0.9), every=0.8)
    # ---- the gate-house and the bridge on its arches
    gx, gz = -W * 0.8, 36
    gy = y(gx + 4, gz)
    K.gatehouse(b, Frame(gx, gy, gz, -math.pi / 2), 30, 19, S, depth=11, tower_r=6.5, roof=S.roofs[0], arch_w=8, n=8, base=-26, drapes=(0.06, 0.2, 0.12))
    x0, x1, d1 = gx - 5, -168.0, 12.0
    n = 5
    for k in range(n):
        ua, ub = x0 + (x1 - x0) * k / n, x0 + (x1 - x0) * (k + 1) / n
        ya, yb = gy + 0.4 + (d1 - gy) * k / n, gy + 0.4 + (d1 - gy) * (k + 1) / n
        m = 8
        for j in range(m):
            u0, u1 = ua + (ub - ua) * j / m, ua + (ub - ua) * (j + 1) / m
            h0, h1 = ya + (yb - ya) * j / m, ya + (yb - ya) * (j + 1) / m
            c0, c1 = (max(WL - 3, h - 3.2 - 15 * (abs(q - 0.5) * 2) ** 2.2) for h, q in ((h0, j / m), (h1, (j + 1) / m)))
            b.face([(u0, h0, gz - 5), (u1, h1, gz - 5), (u1, h1, gz + 5), (u0, h0, gz + 5)], WHITE, PAVE, d=(0, 1, 0))
            b.face([(u0, c0, gz - 5), (u1, c1, gz - 5), (u1, c1, gz + 5), (u0, c0, gz + 5)], WHITE, mul(S.trim, 0.5), d=(0, -1, 0))
            for s in (-1, 1):
                b.face([(u0, c0, gz + s * 5), (u1, c1, gz + s * 5), (u1, h1 + 2, gz + s * 5), (u0, h0 + 2, gz + s * 5)], WHITE, S.trim, d=(0, 0, s))
                b.face([(u0, h0, gz + s * 4.4), (u1, h1, gz + s * 4.4), (u1, h1 + 2, gz + s * 4.4), (u0, h0 + 2, gz + s * 4.4)], WHITE, mul(S.trim, 0.85), d=(0, 0, -s))
        if k:
            prism(b, [(ua - 3, gz - 5), (ua, gz - 9), (ua + 3, gz - 5), (ua + 3, gz + 5), (ua, gz + 9), (ua - 3, gz + 5)], WL - 8, ya - 7, WHITE, mul(S.trim, 0.9))
    for _ in range(40):
        a, t = rng.uniform(0, math.tau), rng.uniform(0.86, 0.9)
        x, z = at(a, t)
        if ground(x, z) > WL + 14 and not (abs(z - gz) < 20 and x < 0):
            tree(b, x, ground(x, z) - 1, z, rng.uniform(8, 13), rng.uniform(2.8, 4), rng.choice(PINES), kind="tall")
    painted_gold(b)
    b.ao = {"reach": 16}
    return b, (340, 560), 200


# ============================================================ the havens of the Falas
def _haven(seed, river=0):
    """Silm ch. 10, 14: Brithombar and Eglarest, Círdan's walled havens on the coasts of the Falas, rebuilt with the help of Finrod's masons, 'fair towns with quays and piers of stone': the sea at +Z, the harbour held
    between two curving moles with light-towers; quays, ships building on the slips, white ships at anchor; behind them the white town in curving streets under sea-green roofs, Círdan's hall
    and his tall tower at its head, a towered wall about it all. `river`: 1 the Brithon (Brithombar), 2 the Nenning (Eglarest), running out through the town, bridged."""
    b = B(seed)
    rng = b.rng
    S, EK = FALAS, E_FALAS
    E = 230.0
    WL, Q = 2.0, 5.4
    rx = (lambda z: 40 + 10 * math.sin(z / 50)) if river == 1 else (lambda z: -21 + 3 * math.sin(z / 60))         # noqa: E731   (Eglarest: the map's own Nenning)

    def raw(x, z):
        y = 6 + 20 * smooth(16, -140, z) + 1.6 * fbm(x, z, 40, 2, 2.0)
        y = y + (WL - 7 - y) * smooth(12, 40, z)
        if river:
            y = y + (WL - 4 - y) * (1 - smooth(11, 15, abs(x - rx(z))))
        return y
    ground = faded(raw, -E, E, -E, E, 24)
    lawn = mountain_paint((0.7, 0.8, 0.54), 0.5)

    def paint(x, z, y, n):
        if y < WL + 1.5:
            return PAINT, (0.42, 0.38, 0.28)
        return lawn(x, z, y, n)
    field(b, -E, E, -E, E, 48, 48, ground, paint, jitter=0.08)
    _sea(b, E, 6, WL)
    y = lambda x, z: ground(x, z) + LIFT                                       # noqa: E731
    plots = Plots()
    if river:
        zz = list(range(-int(E), 30, 15))
        b.face([(rx(z) - 11, WL + 0.2, z) for z in zz] + [(rx(z) + 11, WL + 0.2, z) for z in zz[::-1]], PAINT, (0.2, 0.42, 0.48), d=(0, 1, 0))
        for z in range(-135, 16, 10):
            plots.add(rx(z), z, 32, 11, 0)
            for s in (-1, 1):
                f = Frame(rx(z) + s * 13.5, 0, z, 0.2 * math.cos(z / 50))
                obox(b, f, -1.8, 1.8, WL - 5, y(rx(z) + s * 17, z) + 0.8, -5.6, 5.6, WHITE, mul(S.trim, 0.97))
    obox(b, Frame(0, 0, 22, 0), -160, 160, -7, Q, -9, 7, WHITE, mul(S.trim, 0.93))
    for s in (-1, 1):
        P_ = [(s * (154 - (92 if s < 0 else 70) * (k / 9) ** 1.4), 24 + 142 * math.sin(k / 9 * math.pi / 2)) for k in range(10)]
        mole(b, P_, 11, Q, 0)
        for i, (p, q) in enumerate(zip(P_[:-1], P_[1:])):                        # a sea-wall along its outer side
            K.wall_run(b, *((q, p) if s < 0 else (p, q)), Q - 1, Q + 4, 2.6, S, merlon=5, base=-2, string=False)
        x, z = P_[-1]
        prism(b, circle(x, z, 15, 14), -8, Q + 2, WHITE, mul(S.trim, 0.95))
        K.merlons(b, x, z, 15, Q + 2, 20, 1.8, WHITE, S.trim)
        F.elf_tower(b, x, z, Q + 2, 6.5, 52 if s < 0 else 40, EK, spire=22, base=-3)
        cyl(b, x, z, 6.0, Q + 2 + (44 if s < 0 else 33), Q + 2 + (49 if s < 0 else 37), 8, PAINT, (0.98, 0.86, 0.5), top=False)
    for x in (-112, 0, 100):
        K.crane(b, x, Q, 24, 0, 13)
        K.cargo(b, x + 15, Q, 20, 6, 5)
    for x, z in ((-70, 46), (74, 50)):                                         # jetties of stone
        obox(b, Frame(x, 0, z, 0), -5, 5, -7, Q - 1, -20, 24, WHITE, mul(S.trim, 0.95))
    swan_ship(b, -34, 0, 88, 0.1, 50, EK, sail=False)
    swan_ship(b, 26, 0, 112, -0.15, 56, EK, sail=True)
    swan_ship(b, 92, 0, 62, 0.25, 38, EK, sail=False)
    swan_ship(b, -92, 0, 58, -0.1, 36, EK, sail=False)
    swan_ship(b, 6, 0, 200, 0.2, 50, EK, sail=True)
    # ---- the wall
    m = 15
    arc = [(158 * math.sin(math.pi / 2 + math.pi * k / m), 16 + 158 * math.cos(math.pi / 2 + math.pi * k / m)) for k in range(m + 1)]
    skip = [7] + [i for i in range(m) if river and arc[i + 1][0] - 14 < rx(-138) < arc[i][0] + 14 and i != 7][:1]
    K.wall_loop(b, arc, y, 11, 4.4, S, tower_r=6.6, tower_h=23, roof=[S.roofs[0], S.roofs[1]], ext=0.6, merlon=7, skip=skip, slits=0, foot=9, n=10)
    gx, gz = (arc[7][0] + arc[8][0]) / 2, (arc[7][1] + arc[8][1]) / 2
    K.gatehouse(b, Frame(gx, y(gx, gz), gz, math.pi), 33, 20, S, depth=11, tower_r=7, roof=S.roofs[0], arch_w=9, n=8, drapes=(0.05, 0.22, 0.2))
    # ---- Círdan's hall, his tower, the square before them
    hx = (-20, 24)[river - 1] if river else 0
    hy = y(hx, -86)
    prism(b, [(hx - 38, -112), (hx + 38, -112), (hx + 38, -44), (hx - 38, -44)], hy - 14, hy + 1, WHITE, mul(PAVE, 1.06))
    F.elf_hall(b, Frame(hx, hy + 1, -84, 0), 24, 42, 17, EK, rise=25)
    F.elf_arcade(b, Frame(hx, 0, -61, 0), -13, 13, 5, hy + 1, 8, EK, depth=3)
    F.elf_tower(b, hx - 27, -96, hy + 1, 7.4, 74, EK, n=10, spire=31)
    F.elf_rotunda(b, hx + 26, -92, hy + 1, 9.5, 11, EK, n=10)
    K.fountain_(b, hx + 22, hy + 1, -56, 4.6, S, mat=WHITE)
    stair(b, hx, -30, y(hx, -30) + 0.4, hx, -45, hy + 1.2, 14, run=1.6, deep=10)
    plots.add(hx, -76, 82, 82, 0)
    # ---- the streets, curving about the harbour
    ok = lambda x, z: z < 10 and math.hypot(x, z - 16) < 146 and (not river or abs(x - rx(z)) > 22)                     # noqa: E731
    K.street(b, [(-152, 4), (152, 4)], S, plots, y, width=6, W=(10, 15), D=(9, 12), H=(8, 13), ok=ok, miss=0.05, gap=(0.5, 3), paving=PAVE, build=elven_street_house(EK, 0.12, 0.12))
    for r in (52, 84, 112, 137):
        P_ = [p for p in K.arc(0, 16, r, math.pi / 2, 3 * math.pi / 2, 10) if p[1] < 6]
        K.street(b, P_, S, plots, y, width=6, W=(10, 15), D=(9, 12), H=(8, 13), ok=ok, miss=0.07, gap=(0.5, 4), paving=mul(PAVE, 0.96), build=elven_street_house(EK, 0.14, 0.12))
    K.pave(b, [(hx, -30), (hx, 14)], 9, y, PAVE, WHITE, 0.6)
    ET.gardens(b, plots, 46, lambda: (rng.uniform(-140, 140), rng.uniform(-130, 0)), y, ok=ok, scale=0.75, beds=0.2)
    if river:
        for zb in (-22, -72):
            yb = max(y(rx(zb) - 17, zb), y(rx(zb) + 17, zb)) + 0.6
            for k in range(8):
                u0, u1 = -18 + 4.5 * k, -18 + 4.5 * (k + 1)
                h = yb + 3.4 * math.sin(math.pi * (k + 0.5) / 8)
                obox(b, Frame(rx(zb), h, zb, 0), u0 - 0.1, u1 + 0.1, -1.8, 0.4, -4, 4, WHITE, PAVE, bottom=True)
                for s in (-1, 1):
                    obox(b, Frame(rx(zb), h, zb + s * 3.8, 0), u0 - 0.1, u1 + 0.1, 0.4, 2.2, -0.4, 0.4, WHITE, S.trim)
    else:                                                                    # Eglarest: ships building on the slips
        for x in (-134, 130):
            b.face([(x - 9, y(x, -8) + 0.5, -10), (x + 9, y(x, -8) + 0.5, -10), (x + 9, 1, 36), (x - 9, 1, 36)], PAINT, (0.36, 0.27, 0.17), d=(0, 1, 0))
    for _ in range(90):
        x, z = rng.uniform(-E + 10, E - 10), rng.uniform(-E + 10, 0)
        if math.hypot(x, z - 16) < 172 or river and abs(x - rx(z)) < 18 or abs(x) < 12:
            continue
        tree(b, x, ground(x, z), z, rng.uniform(13, 18), rng.uniform(5, 7), rng.choice(OAKS))
    painted_gold(b)
    b.ao = {"reach": 17}
    return b, (460, 460), 110


def eglarest():
    return _haven(9305, river=2)


def brithombar():
    return _haven(9306, river=1)


# ============================================================ the Dwarves of the Blue Mountains
DW = [(0.8, 0.72, 0.62), (0.7, 0.63, 0.55), (0.88, 0.8, 0.7)]
BRONZE = [(0.3, 0.16, 0.06), (0.24, 0.13, 0.05), (0.36, 0.2, 0.08)]
VERD = (0.1, 0.24, 0.19)
EMBER = (1.0, 0.42, 0.08)
KHAZ = Style(wall_mat=STONE, walls=DW, roof_mat=PAINT, roofs=BRONZE, trim=(0.56, 0.5, 0.43), win="square", pitch=(26, 34), hip=0.85, chimney=0.9, dormer=0.0, storey=5.0, win_w=1.7, win_h=2.4, gap=4.4, over=0.8)


def dwarf_tower(b, x, z, y, r, h, col=None, cap=True):
    """An eight-sided dwarf tower in stages, each set back, slit windows glowing, a stepped cap of bronze."""
    c = col or KHAZ.trim
    y0, rr = y, r
    for k, share in enumerate((0.46, 0.32, 0.22)):
        y1 = y0 + h * share
        prism(b, circle(x, z, rr, 8, math.pi / 8), y0 - (8 if k == 0 else 0.5), y1, STONE, mul(c, 1 - 0.05 * k))
        prism(b, circle(x, z, rr * 1.08, 8, math.pi / 8), y1 - 1.6, y1, STONE, mul(c, 1.06))
        ap = rr * math.cos(math.pi / 8)
        for i in range(8):
            f = Frame(x + ap * math.sin(math.tau * i / 8), y0, z + ap * math.cos(math.tau * i / 8), math.tau * i / 8)
            pane(b, lambda s, v, o, f=f: f(s, v, o), 0, h * share * 0.35, rr * 0.22, h * share * 0.42, "square", 0.3, (0.98, 0.86, 0.5) if (i + k) % 3 == 0 else F_GLASS)
        y0, rr = y1, rr * 0.78
    if cap:
        for k in range(3):
            prism(b, circle(x, z, rr * (1.12 - 0.3 * k), 8, math.pi / 8), y0 + k * r * 0.28, y0 + (k + 1) * r * 0.28, PAINT, mul(BRONZE[0], 1 + 0.2 * k))
        cone(b, x, z, rr * 0.34, y0 + r * 0.84, y0 + r * 1.7, 8, PAINT, GOLDP)
    return y0


F_GLASS = (0.13, 0.16, 0.21)


def dwarf_house(b, f, W, D, H, S):
    """A stone house of the Dwarves: a battered block with corner piers, a set-back upper storey, a stepped bronze roof."""
    rng = b.rng
    c = mul(rng.choice(DW), rng.uniform(0.92, 1.05))
    K.walls4(b, f, W, D, -6, H, STONE, c)
    for sx in (-1, 1):
        for sz in (-1, 1):
            obox(b, f, sx * W / 2 - 1.0, sx * W / 2 + 1.0, -6, H + 0.8, sz * D / 2 - 1.0, sz * D / 2 + 1.0, STONE, mul(c, 1.1))
    for k in (0, 1, 2, 3):
        at, L = K.side(f, k, W, D)
        n = max(1, int(L / 5))
        for i in range(n):
            s = (i + 0.5) * L / n - L / 2
            if k == 0 and i == n // 2:
                pane(b, at, s, 0, 2.6, H * 0.62, "square", 0.5, (0.09, 0.07, 0.055))
            elif rng.random() < 0.8:
                pane(b, at, s, H * 0.42, 1.6, H * 0.34, "square", 0.3, (0.98, 0.86, 0.5) if rng.random() < 0.3 else F_GLASS)
    if rng.random() < 0.45:
        K.walls4(b, f, W * 0.66, D * 0.66, H - 0.5, H * 1.5, STONE, mul(c, 0.96))
        K.roof_hip(b, f, W * 0.66, D * 0.66, H * 1.5, 30, PAINT, rng.choice(BRONZE), 0.8)
        b.face([f(-W / 2, H, -D / 2), f(W / 2, H, -D / 2), f(W / 2, H, D / 2), f(-W / 2, H, D / 2)], STONE, mul(c, 0.9), d=(0, 1, 0))
    else:
        K.roof_hip(b, f, W, D, H, 30, PAINT, rng.choice(BRONZE + [VERD]), 0.9)
    if rng.random() < 0.55:                                                  # a forge's chimney
        q = f(W * 0.3, 0, -D * 0.25)
        obox(b, Frame(q.x, q.y, q.z, 0), -1.5, 1.5, 0, H * 1.9, -1.5, 1.5, STONE, mul(c, 0.8), top=False)
        obox(b, Frame(q.x, q.y + H * 1.9, q.z, 0), -1.0, 1.0, -0.6, 0.2, -1.0, 1.0, PAINT, EMBER)


def dwarf_lord(b, x, y, z, h, yaw=0.0, col=(0.86, 0.78, 0.68)):
    """A colossal king of the Dwarves hewn from the rock: broad and cloaked, his long beard forked, crowned, his hands on the haft of his axe."""
    f = Frame(x, y, z, yaw)
    u = h / 10
    S_ = STONE
    obox(b, f, -2.7 * u, 2.7 * u, -6, 0.9 * u, -2.0 * u, 2.4 * u, S_, mul(col, 0.9))

    def band(y0, y1, w0, w1, d0, d1, c, zo=0.0):
        q0 = [f(sx * w0 * u, y0 * u, (sz * d0 + zo) * u) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        q1 = [f(sx * w1 * u, y1 * u, (sz * d1 + zo) * u) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        for i in range(4):
            j = (i + 1) % 4
            b.face([q0[i], q0[j], q1[j], q1[i]], S_, c, away=f(0, (y0 + y1) / 2 * u, zo * u))
        b.face(q1, S_, mul(c, 1.05), d=(0, 1, 0))
    band(0.9, 3.6, 1.75, 1.5, 1.2, 1.0, mul(col, 0.9))                                  # the skirts of the mail
    band(3.6, 4.1, 1.7, 1.7, 1.15, 1.15, mul(col, 1.08))                                # the belt
    band(4.1, 6.6, 1.5, 1.95, 1.0, 1.1, col)                                            # the breast
    band(6.6, 7.3, 2.1, 1.2, 1.15, 0.8, mul(col, 1.04))                                 # the shoulders
    band(7.0, 8.9, 0.85, 0.8, 0.8, 0.75, mul(col, 1.08), 0.15)                           # the head
    band(8.9, 9.15, 0.95, 0.95, 0.9, 0.9, mul(col, 0.8), 0.15)
    for k in range(5):                                                                  # the crown's points
        obox(b, f, (-0.85 + 0.37 * k) * u, (-0.63 + 0.37 * k) * u, 9.15 * u, (9.9 if k % 2 == 0 else 9.5) * u, 0.75 * u, 1.05 * u, PAINT, GOLDP)
    for s in (-1, 1):
        obox(b, f, s * 0.35 * u - 0.13 * u, s * 0.35 * u + 0.13 * u, 8.2 * u, 8.4 * u, 0.88 * u, 0.93 * u, PAINT, DARK)
        b.face([f(0, 7.9 * u, 1.05 * u), f(s * 0.85 * u, 7.8 * u, 0.95 * u), f(s * 0.75 * u, 5.4 * u, 1.35 * u), f(s * 0.3 * u, 4.5 * u, 1.45 * u), f(0, 5.4 * u, 1.45 * u)], S_, mul(col, 1.14), d=f(0, 0, 1) - f(0, 0, 0))
        beam(b, f(s * 2.0 * u, 6.7 * u, 0.1 * u), f(s * 1.9 * u, 4.6 * u, 1.0 * u), 0.48 * u, S_, mul(col, 0.98))
        beam(b, f(s * 1.9 * u, 4.6 * u, 1.0 * u), f(s * 0.25 * u, 3.9 * u, 1.75 * u), 0.42 * u, S_, mul(col, 0.98))
        b.face([f(s * 0.2 * u, 1.0 * u, 1.85 * u), f(s * 1.35 * u, 0.9 * u, 1.85 * u), f(s * 1.5 * u, 2.7 * u, 1.85 * u), f(s * 0.2 * u, 2.1 * u, 1.85 * u)], PAINT, (0.42, 0.4, 0.37), d=f(0, 0, 1) - f(0, 0, 0))
    obox(b, f, -0.2 * u, 0.2 * u, 0.9 * u, 4.3 * u, 1.6 * u, 2.0 * u, S_, mul(col, 0.75))


def _dwarf_front(b, FY, H, zf):
    """The carved front of a Dwarf city: a sheer dressed face in three stages, the pointed mouth of the gate within nested jambs, tall fluted
    piers, tiers of lit windows and galleries, bands of gold, a stepped crown. Centre x = 0, its face at z = zf, from the sill FY up to FY + H."""
    SC = KHAZ.trim
    for w, h, d in ((104, 0.62, 0), (76, 0.84, 4), (48, 1.0, 8)):
        obox(b, Frame(0, FY - 12, zf, 0), -w, w, 0, H * h + 12, -34, d, STONE, mul(SC, 0.86 + 0.012 * d))
        obox(b, Frame(0, FY + H * h, zf, 0), -w - 2, w + 2, 0, 4, -34, d + 2, STONE, mul(SC, 1.04))
        obox(b, Frame(0, FY + H * h - 4.2, zf, 0), -w - 0.4, w + 0.4, 0, 2.2, 0, d + 0.6, PAINT, GOLDP)
    zz = zf + 8
    gw, gh = 17.0, H * 0.56
    K.deep_gate(b, Frame(0, FY, zz, 0), gw, gh, "cut", 4, 2.8, 5.0, STONE, SC, (0.05, 0.042, 0.036))
    for s in (-1, 1):                                                        # braziers in the gate
        cyl(b, s * 13, zz + 7, 1.6, FY, FY + 4, 8, STONE, mul(SC, 0.9))
        cone(b, s * 13, zz + 7, 1.3, FY + 4, FY + 8, 6, PAINT, EMBER)
        for x, w, h in ((33, 4.6, 0.92), (62, 4.2, 0.76), (90, 4.0, 0.56)):                    # the great piers, stepped and banded
            d = {33: 8, 62: 4, 90: 0}[x]
            for j, (k0, k1, g) in enumerate(((0, 0.12, 1.5), (0.12, 0.8, 1.0), (0.8, 0.92, 1.25), (0.92, 1.0, 1.6))):
                obox(b, Frame(s * x, FY - (10 if j == 0 else 0), zf + d, 0), -w * g, w * g, H * h * k0 + 0, H * h * k1 + (10 if j == 0 else 0), 0, 3.6 * g, STONE, mul(SC, 1.0 + 0.05 * (j % 2)))
            for j in (-1, 1):
                obox(b, Frame(s * x + j * w * 0.5, FY, zf + d + 3.6, 0), -w * 0.12, w * 0.12, H * h * 0.14, H * h * 0.78, 0, 0.5, PAINT, mul(BRONZE[0], 1.2))
    for row in range(5):                                                      # tiers of windows
        v = H * (0.1 + 0.17 * row)
        for x in (22, 42, 48, 54, 70, 76, 82, 98):
            lim = 0.62 if x > 76 else 0.84 if x > 48 else 1.0
            if v + 7 > H * lim - 5 or x == 22 and v < gh + 10:
                continue
            d = 0 if x > 76 else 4 if x > 48 else 8
            for s in (-1, 1):
                pane(b, lambda q, u, o, s=s, x=x, d=d: F.Vector((s * x + q, FY + u, zf + d + o)), 0, v, 2.6, 6.2, "square", 0.4, (0.98, 0.86, 0.5) if (row * 7 + x) % 4 else F_GLASS)
        if row in (2, 3):
            for s in (-1, 1):
                obox(b, Frame(s * 50, FY + v - 1.6, zf + 4, 0), -8, 8, 0, 1.4, 0, 6.5, STONE, SC, bottom=True)
                obox(b, Frame(s * 50, FY + v - 0.2, zf + 10, 0), -8, 8, 0, 2, 0, 0.7, STONE, mul(SC, 1.05))
    f = Frame(0, FY + H * 0.75, zf + 8, 0)                                      # an anvil under seven stars, in gold
    for u0, u1, v0, v1 in ((-5, 5, 5, 8), (-3, 3, 2.4, 5), (-4.6, 4.6, 0, 2.4)):
        obox(b, f, u0, u1, v0, v1, 0, 0.9, PAINT, GOLDP)
    for k in range(7):
        a = math.pi * (0.12 + 0.76 * k / 6)
        obox(b, Frame(11 * math.cos(a), FY + H * 0.75 + 6 + 8 * math.sin(a), zf + 8, 0), -0.8, 0.8, -0.8, 0.8, 0, 0.9, PAINT, GOLDP)


def _dwarf_mount(b, FY, H, E, peak, zf, shelf, ravine=None):
    def raw(x, z):
        mount = (FY + 40 + peak * smooth(zf - 20, -186, z) * (0.8 + 0.3 * fbm(x, z, 50, 3, 1.0))) * _hump(x, z, E)
        face = mount * smooth(zf - 2, zf - 26, z)
        a = abs(x)
        crown = FY + H * (1.0 - 0.16 * smooth(44, 54, a) - 0.22 * smooth(72, 82, a) - 0.3 * smooth(100, 124, a)) + 9 + 5 * fbm(x, z, 26, 2, 9.0)      # the living rock closing over the carved front
        face = max(face, crown * smooth(zf - 5, zf - 13, z) * (1 - smooth(112, 176, a)))
        y = max(face, shelf(x, z), 5 + 2 * fbm(x, z, 30, 2, 2.0))
        side = 0.75 * mount * smooth(118, 170, abs(x)) * smooth(110, 20, z)
        y = max(y, side)
        if ravine is not None:
            y = y * (1 - ravine(x, z)) + 3 * ravine(x, z)
        return y * smooth(-E, -112, z)                                          # and falling away behind to the map's own mountains
    ground = faded(raw, -E, E, -E, E, 34)

    def paint(x, z, y, n):
        v = 0.9 + 0.12 * fbm(x, z, 30, 3, 3.0)
        if n.y < 0.72:
            return ROCK, mul((0.9, 0.84, 0.76), (0.62 + 0.38 * n.y) * (0.9 + 0.14 * math.sin(y / 7 + 2 * fbm(x, z, 40, 2, 6.0))))
        if abs(x) < 122 and zf - 10 < z < 172 and y > 3.5:
            return PAINT, mul((0.36, 0.31, 0.24), v)
        return TURF, mul((0.52, 0.58, 0.44), v)
    field(b, -E, E, -E, E, 58, 58, ground, paint, jitter=0.16)
    return ground


def _dwarf_trees(b, ground, n, avoid):
    rng = b.rng
    E = 230
    for _ in range(n):
        x, z = rng.uniform(-E + 12, E - 12), rng.uniform(-E + 12, E - 12)
        if avoid(x, z):
            continue
        tree(b, x, ground(x, z), z, rng.uniform(13, 19), rng.uniform(4, 5.5), rng.choice(PINES), kind="tall")


def belegost():
    """Silm ch. 10, 13, 20: Belegost, Gabilgathol, Great Fortress, the Dwarves' city in the east side of the Ered Luin, whose folk 'were the first of the Dwarves to devise mail of linked rings'. The mountain's
    foot cut to a sheer carved front, the great gate between two hewn kings and tiers of lit windows; three broad terraces of stone houses, halls and forges stepping down
    from it (+Z) with a wide stair through the midst; about the lowest a wall with eight-sided towers, and the road out to Beleriand."""
    b = B(9307)
    E = 230.0
    FY, H, zf = 48.0, 116.0, -40.0
    TT = [(48.0, 6), (32.0, 56), (17.0, 104)]                                 # (height, the terrace's front edge)

    def shelf(x, z):
        w = 1 - smooth(118, 126, abs(x))
        return max(t * smooth(zz + 1, zz - 5, z) for t, zz in TT) * w
    ground = _dwarf_mount(b, FY, H, E, 150, zf, shelf)
    SC = KHAZ.trim
    _dwarf_front(b, FY + 0.6, H, zf)
    for s in (-1, 1):
        dwarf_lord(b, s * 50, FY + 0.6, zf + 17, 52)
    lo_ = [32.0, 17.0, 5.0]
    for (t, zz), lo in zip(TT, lo_):                                            # the terraces' walls and the broad stair
        for s in (-1, 1):
            obox(b, Frame(s * 67, 0, zz, 0), -52, 52, lo - 5, t + 2.6, -2.5, 2.5, STONE, mul(SC, 0.95))
            for i in range(9):
                obox(b, Frame(s * (20 + i * 12), 0, zz + 2.5, 0), -1.6, 1.6, lo - 5, t + 0.4, 0, 2.2, STONE, SC)
        stair(b, 0, zz + 26, lo + 0.7, 0, zz - 3, t + 0.7, 28, STONE, mul(SC, 0.98), run=2.4, deep=12)
    y = lambda x, z: ground(x, z) + LIFT                                       # noqa: E731
    plots = Plots()
    plots.add(0, 60, 36, 240, 0)
    for s in (-1, 1):
        plots.add(s * 50, zf + 17, 30, 26, 0)
        for x, z, r, h in ((104, -10, 9, 46), (112, 42, 8, 38), (112, 92, 8, 34)):
            dwarf_tower(b, s * x, z, y(s * x, z), r, h)
            plots.add(s * x, z, 22, 22, 0)
        for zz in (-6, 34, 80):
            K.street(b, [(s * 20, zz), (s * 118, zz)], KHAZ, plots, y, width=7, W=(11, 17), D=(11, 14), H=(7, 11), miss=0.03, gap=(0.5, 3), paving=mul(SC, 0.72), build=dwarf_house, ok=lambda x, z: abs(x) < 116)
    # ---- the outer wall with its gate
    for s in (-1, 1):
        K.wall_run(b, *(((-122, 146), (-17, 160)) if s < 0 else ((17, 160), (122, 146))), 5, 20, 7, KHAZ, merlon=8, base=-4, wc=SC)
        K.wall_run(b, *(((-126, 104), (-122, 146)) if s < 0 else ((122, 146), (126, 104))), 5, 20, 6, KHAZ, merlon=8, base=-4, wc=SC)
        for x, z, r, h in ((19, 160, 9.5, 40), (70, 153, 8, 32), (122, 146, 9, 36)):
            dwarf_tower(b, s * x, z, 4, r, h)
        K.street(b, [(s * 16, 130), (s * 116, 126)], KHAZ, plots, y, width=7, W=(11, 17), D=(10, 13), H=(6, 9), miss=0.08, gap=(1, 5), paving=mul(SC, 0.7), build=dwarf_house, ok=lambda x, z: abs(x) < 114)
    obox(b, Frame(0, 4, 160, 0), -12, 12, 17, 27, -5, 5, STONE, SC, bottom=True)
    pane(b, lambda q, v, o: F.Vector((q, 4 + v, 160 + o)), 0, 0, 20, 17, "square", 0.1, DARK)
    b.face([(-7, 5.6, 134), (7, 5.6, 134), (7, 5.2, 222), (-7, 5.2, 222)], PAINT, (0.5, 0.43, 0.32), d=(0, 1, 0))
    _dwarf_trees(b, ground, 170, lambda x, z: abs(x) < 132 and z > -60 and z < 172 or abs(x) < 12 or ground(x, z) > 150)
    b.ao = {"reach": 22}
    return b, (460, 460), 200


def nogrod():
    """Silm ch. 10, 13, 20-22: Nogrod, Tumunzahar, the Hollowbold, the Dwarves' city south of Mount Dolmed, home of Telchar the smith. Its carved gate stands high in the mountain's face above a
    ravine and a torrent, reached by a long bridge on tall piers from a fortress-rock before it; the houses and forges of the smiths climb the ravine's two shoulders, their
    fires glowing; the road goes down from the bridge-head toward the Ford of Stones (+Z)."""
    b = B(9308)
    E = 230.0
    FY, H, zf = 78.0, 104.0, -46.0
    rav = lambda x, z: (1 - smooth(15, 32, abs(x + 9 * math.sin(z / 34)))) * smooth(zf + 12, zf + 26, z) * smooth(E, 180, z)       # noqa: E731

    def shelf(x, z):
        s = abs(x)
        up = max(t * smooth(zz + 1, zz - 5, z) for t, zz in ((78.0, -12), (58.0, 30), (38.0, 74), (18.0, 118)))
        return up * (1 - smooth(116, 126, s))
    ground = _dwarf_mount(b, FY, H, E, 130, zf, shelf, rav)
    SC = KHAZ.trim
    _dwarf_front(b, FY + 0.6, H, zf)
    y = lambda x, z: ground(x, z) + LIFT                                       # noqa: E731
    for s in (-1, 1):
        dwarf_lord(b, s * 50, FY + 0.6, zf + 17, 46)
    # ---- the bridge on its tall piers, from the sill to the bridge-head fortress
    z0, z1, y1 = zf + 16, 96.0, 52.0
    n = 6
    for k in range(n):
        za, zb = z0 + (z1 - z0) * k / n, z0 + (z1 - z0) * (k + 1) / n
        ha, hb = FY + 0.8 + (y1 - FY) * (k / n) ** 1.4, FY + 0.8 + (y1 - FY) * ((k + 1) / n) ** 1.4
        m = 6
        for j in range(m):
            w0, w1 = za + (zb - za) * j / m, za + (zb - za) * (j + 1) / m
            h0, h1 = ha + (hb - ha) * j / m, ha + (hb - ha) * (j + 1) / m
            c0, c1 = (h - 4 - 16 * (abs(q - 0.5) * 2) ** 2.4 for h, q in ((h0, j / m), (h1, (j + 1) / m)))
            b.face([(-8, h0, w0), (8, h0, w0), (8, h1, w1), (-8, h1, w1)], STONE, mul(SC, 0.9), d=(0, 1, 0))
            b.face([(-8, c0, w0), (8, c0, w0), (8, c1, w1), (-8, c1, w1)], STONE, mul(SC, 0.45), d=(0, -1, 0))
            for s in (-1, 1):
                b.face([(s * 8, c0, w0), (s * 8, c1, w1), (s * 8, h1 + 2.6, w1), (s * 8, h0 + 2.6, w0)], STONE, SC, d=(s, 0, 0))
                b.face([(s * 7.2, h0, w0), (s * 7.2, h1, w1), (s * 7.2, h1 + 2.6, w1), (s * 7.2, h0 + 2.6, w0)], STONE, mul(SC, 0.8), d=(-s, 0, 0))
        obox(b, Frame(0, 0, zb, 0), -9.5, 9.5, 0, hb - 10, -4, 4, STONE, mul(SC, 0.94))
        for s in (-1, 1):
            obox(b, Frame(s * 8, hb, zb, 0), -1.4, 1.4, 0, 5, -1.4, 1.4, STONE, mul(SC, 1.05))
            cone(b, s * 8, zb, 1.1, hb + 5, hb + 8, 6, PAINT, EMBER)
    prism(b, [(-30, 92), (30, 92), (36, 128), (-36, 128)], 0, y1 + 0.6, STONE, mul(SC, 0.88))                 # the bridge-head's rock, faced with stone
    for s in (-1, 1):
        dwarf_tower(b, s * 24, 100, y1, 9, 44)
        dwarf_tower(b, s * 27, 124, y1 - 2, 8, 34)
    obox(b, Frame(0, y1, 112, 0), -17, 17, 0, 24, -8, 8, STONE, SC)
    for s, zz in ((1, 120.2), (-1, 103.8)):
        pane(b, lambda q, v, o, s=s, zz=zz: F.Vector((q * s, y1 + v, zz + s * o)), 0, 0.6, 12, 16, "arch", 0.5, DARK)
        obox(b, Frame(0, y1, zz, 0), -17.5, 17.5, 20, 22, -0.6, 0.6, PAINT, GOLDP)
    K.roof_hip(b, Frame(0, y1, 112, 0), 34, 16, 24, 32, PAINT, BRONZE[0], 1.0)
    stair(b, 0, 204, 5.6, 0, 126, y1 + 0.8, 14, STONE, mul(SC, 0.96), run=2.6, deep=16)
    # ---- the torrent in the ravine
    fall(b, (0, FY - 14, zf + 25), 4.0, 6.5, (0, 1))
    zz = [zf + 30 + 12 * k for k in range(21) if zf + 30 + 12 * k < E]
    cx = lambda z: -9 * math.sin(z / 34)                                       # noqa: E731
    b.face([(cx(z) - 11, 5, z) for z in zz] + [(cx(z) + 11, 5, z) for z in zz[::-1]], PAINT, (0.24, 0.44, 0.5), d=(0, 1, 0))
    # ---- the smiths' houses on the two shoulders, terrace above terrace
    plots = Plots()
    for s in (-1, 1):
        plots.add(s * 50, zf + 17, 30, 26, 0)
        for x, z, r, h in ((106, -22, 9, 46), (108, 60, 8, 36)):
            dwarf_tower(b, s * x, z, y(s * x, z), r, h)
            plots.add(s * x, z, 22, 22, 0)
        for (t, zt), lo in zip(((78.0, -12), (58.0, 30), (38.0, 74), (18.0, 118)), (58, 38, 18, 4)):
            obox(b, Frame(s * 78, 0, zt, 0), -40, 40, lo - 5, t + 2.6, -2.5, 2.5, STONE, mul(SC, 0.94))
            for i in range(7):
                obox(b, Frame(s * (42 + i * 12), 0, zt + 2.5, 0), -1.6, 1.6, lo - 5, t + 0.4, 0, 2.2, STONE, SC)
            stair(b, s * 46, zt + 18, lo + 0.6, s * 46, zt - 2, t + 0.6, 8, STONE, mul(SC, 0.98), run=2.0, deep=12)
            plots.add(s * 46, zt + 8, 10, 22, 0)
        for zz_ in (-18, 13, 56, 98, 138):
            K.street(b, [(s * 40, zz_), (s * 116, zz_)], KHAZ, plots, y, width=6, W=(11, 17), D=(10, 13), H=(7, 12), miss=0.03, gap=(0.5, 3), paving=mul(SC, 0.72), build=dwarf_house,
                     ok=lambda x, z: 37 < abs(x) < 114 and rav(x, z) < 0.1)
    _dwarf_trees(b, ground, 170, lambda x, z: abs(x) < 130 and z > -60 and z < 165 or abs(x) < 34 or ground(x, z) > 160)
    b.ao = {"reach": 22}
    return b, (460, 460), 200


# ============================================================ the Edain
OAKW = [(0.42, 0.27, 0.15), (0.34, 0.215, 0.12), (0.5, 0.34, 0.2)]
EDAIN = Style(wall_mat=PAINT, walls=OAKW, roof_mat=THATCH, roofs=[(0.92, 0.76, 0.48), (0.8, 0.64, 0.42), (0.7, 0.56, 0.38)], trim=(0.5, 0.36, 0.22), win="square", pitch=(47, 54), hip=0.15, chimney=0.0, dormer=0.0, storey=6,
              win_w=1.5, win_h=1.8, gap=5.4, door=(0.1, 0.07, 0.05), over=1.6, front=0.7)
TURFC = (0.95, 1.0, 0.85)


def edain_house(b, f, W, D, H, S):
    """A timber house of the Edain: plank walls with corner posts, deep thatch, crossed boards at the gables, a lean-to."""
    rng = b.rng
    ry = K.house(b, f, W, D, H, S, hipped=False, gable_front=True, chim=False, dorm=False, wins=(True, False, True, True), every=0.8)
    for s in (-1, 1):
        for t in (-1, 0, 1):
            q = f(s * W / 2, 0, t * D / 2 * 0.98)
            obox(b, Frame(q.x, q.y, q.z, K._yaw(f)), -0.45, 0.45, -3, H, -0.45, 0.45, PAINT, (0.2, 0.125, 0.07), top=False)
        for z in (-1, 1):
            beam(b, f(s * W * 0.2, ry - W * 0.2 * 1.2, z * (D / 2 + 1.7)), f(-s * W * 0.09, ry + 1.6, z * (D / 2 + 1.7)), 0.34, PAINT, (0.2, 0.125, 0.07))
    if rng.random() < 0.35:
        s = rng.choice((-1, 1))
        q = [f(s * W / 2, H * 0.78, -D * 0.3), f(s * W / 2, H * 0.78, D * 0.3), f(s * (W / 2 + 3.6), H * 0.42, D * 0.3), f(s * (W / 2 + 3.6), H * 0.42, -D * 0.3)]
        b.face(q, THATCH, mul(S.roofs[1], 0.95), d=(0, 1, 0))
        obox(b, f, *sorted((s * W / 2, s * (W / 2 + 3))), -2, H * 0.44, -D * 0.28, D * 0.28, PAINT, S.walls[1], top=False)


def _village_things(b, plots, y, R, n=16, ok=None):
    """Hay-ricks, wood-piles, wells and folds between the houses."""
    rng = b.rng
    k = 0
    for _ in range(n * 20):
        if k >= n:
            break
        x, z = F.P(rng.uniform(0, math.tau), R * math.sqrt(rng.uniform(0.04, 1)))
        if ok is not None and not ok(x, z) or not plots.take(x, z, 8, 8, 0):
            continue
        r = rng.random()
        if r < 0.4:
            cyl(b, x, z, 2.6, y(x, z) - 1, y(x, z) + 2.6, 8, THATCH, (0.86, 0.72, 0.42), top=False)
            cone(b, x, z, 3.2, y(x, z) + 2.4, y(x, z) + 6.2, 8, THATCH, (0.92, 0.78, 0.48))
        elif r < 0.65:
            f = Frame(x, y(x, z), z, rng.uniform(0, 3))
            for j in range(3):
                for i in range(3 - j):
                    beam(b, f(-2.6, 0.5 + j * 0.9, (i - (2 - j) / 2) * 1.05), f(2.6, 0.5 + j * 0.9, (i - (2 - j) / 2) * 1.05), 0.5, PAINT, mul((0.46, 0.32, 0.18), rng.uniform(0.85, 1.15)))
        else:
            K.green(b, x, y(x, z), z, rng.uniform(8, 12))
        k += 1


def _fold(b, x, z, w, d, yaw, y, plots):
    """A fenced fold with a byre."""
    f = Frame(x, 0, z, yaw)
    plots.add(x, z, w + 3, d + 3, yaw)
    c = [f(-w / 2, 0, -d / 2), f(w / 2, 0, -d / 2), f(w / 2, 0, d / 2), f(-w / 2, 0, d / 2)]
    for p, q in zip(c, c[1:] + c[:1]):
        L = (q - p).length
        n = max(2, int(L / 5))
        for i in range(n):
            u, v = p + (q - p) * (i / n), p + (q - p) * ((i + 1) / n)
            obox(b, Frame(u.x, y(u.x, u.z), u.z, 0), -0.3, 0.3, -1, 2.4, -0.3, 0.3, PAINT, (0.3, 0.2, 0.12))
            for h in (1.0, 2.0):
                beam(b, (u.x, y(u.x, u.z) + h, u.z), (v.x, y(v.x, v.z) + h, v.z), 0.2, PAINT, (0.4, 0.28, 0.17))
    q = f(-w * 0.28, 0, -d * 0.24)
    edain_house(b, Frame(q.x, y(q.x, q.z), q.z, yaw), w * 0.36, d * 0.4, 4.6, EDAIN)


def _gate_edain(b, x, z, a, y, w=11.0, h=17.0):
    for s in (-1, 1):
        p = (x + s * (w / 2 + 4) * math.cos(a), z - s * (w / 2 + 4) * math.sin(a))
        f = Frame(p[0], y(*p), p[1], a)
        obox(b, f, -3.4, 3.4, -3, h, -3.4, 3.4, PAINT, OAKW[1], top=False)
        obox(b, f, -4.2, 4.2, h - 4, h - 3.2, -4.2, 4.2, PAINT, OAKW[2], bottom=True)
        K.roof_hip(b, f, 8, 8, h, 52, THATCH, EDAIN.roofs[0], 1.0)
    f = Frame(x, y(x, z), z, a)
    obox(b, f, -w / 2 - 1, w / 2 + 1, h * 0.56, h * 0.72, -1.4, 1.4, PAINT, OAKW[0], bottom=True)


def house_of_hador():
    """Silm ch. 17, 18, 20; UT 'Narn i Hîn Húrin': Dor-lómin, given by Fingolfin to Hador Lórindol, and the house of his line, on the slopes of Amon Darthir by the stream Nen Lalaith. The long high hall on its rise,
    its carved gables toward the gate (+Z); lesser halls, barns and the houses of the household along two lanes within a palisade; folds, orchards and tilled strips without."""
    b = B(9310)
    rng = b.rng
    E = 190.0

    def ground(x, z):
        return 9 * (1 - smooth(20, 118, math.hypot(x, z + 20))) + 1.2 * fbm(x, z, 40, 2, 1.0)
    radial(b, 0, 0, E, 10, 40, ground, lambda x, z, y, n: (TURF, mul((0.6, 0.72, 0.46), 0.9 + 0.12 * fbm(x, z, 30, 3, 2.0))))
    y = lambda x, z: ground(x, z) + LIFT                                       # noqa: E731
    WT._palisade(b, 112, [(0.0, 11), (math.pi, 9)], y, 9)
    for a in (0.0, math.pi):
        _gate_edain(b, *F.P(a, 112), a, y)
    plots = Plots()
    _longhouse(b, 0, -26, 0, 27, 72, 12, y)                                   # Hador's hall
    prism(b, [(-20, -66), (20, -66), (20, 16), (-20, 16)], y(0, 0) - 8, y(0, -26) + 0.2, PAINT, (0.42, 0.34, 0.22))
    plots.add(0, -24, 42, 88, 0)
    for s in (-1, 1):
        K.banner(b, s * 9, y(0, 18), 20, 13, (0.7, 0.48, 0.1), 8, 4)
    WAY = (0.5, 0.4, 0.26)
    K.pave(b, [(0, 14), (0, 60), (0, 112), (5, 150), (-3, 184)], 7, y, WAY, PAINT, 0.5, 8)
    plots.add(0, 64, 11, 100, 0)
    _fold(b, -72, -58, 34, 26, 0.9, y, plots)
    _fold(b, 74, -54, 34, 26, -0.9, y, plots)
    _longhouse(b, -42, 34, math.pi / 2, 15, 34, 8, y)
    plots.add(-42, 34, 42, 22, 0)
    ok = lambda x, z: math.hypot(x, z) < 99                                     # noqa: E731
    for P_ in (K.arc(0, -6, 48, 0.25, math.tau - 0.25, 10), K.arc(0, 0, 86, 0.18, math.tau - 0.18, 12)):
        K.street(b, P_, EDAIN, plots, y, width=5, W=(8.5, 11.5), D=(12, 17), H=(5, 7), ok=ok, miss=0.12, gap=(2, 8), paving=WAY, build=edain_house, lift=0.4)
    _village_things(b, plots, y, 98, 26, ok)
    from beleriand_realms import _fields
    FI = ((-120, 84, 0.6, 6), (122, 82, -0.6, 6), (-66, 160, 0.15, 6), (72, 158, -0.15, 6), (76, -148, 0.35, 6), (-144, -70, -0.4, 5), (146, -66, 0.4, 5))
    for (fx, fz, yaw, n) in FI:
        _fields(b, rng, ground, fx, fz, yaw, n, 9, 46)
    for _ in range(240):
        x, z = F.P(rng.uniform(0, math.tau), rng.uniform(124, 184))
        if abs(x) > 14 and min(math.hypot(x - fx, z - fz) for fx, fz, _, _ in FI) > 38 and plots.take(x, z, 11, 11, 0):
            tree(b, x, ground(x, z), z, rng.uniform(13, 19), rng.uniform(5.5, 7.5), rng.choice(OAKS))
    b.ao = {"reach": 13}
    return b, (380, 380), 40


def haladin():
    """Silm ch. 17, 21; UT 'Of the ruin of Doriath' (Ephel Brandir): the Haladin, the people of Haleth, in the forest of Brethil, who dwelt by homesteads after their own fashion, and behind a stockade upon Amon Obel. A clearing in the oak-wood: a tall stockade with a
    fighting-walk and watch-towers, the moot-hall about its great oak, round thatched houses and small timber ones in rings; the trees close about."""
    b = B(9311)
    rng = b.rng
    E = 190.0

    def ground(x, z):
        return 10 * (1 - smooth(10, 120, math.hypot(x, z))) + 1.5 * fbm(x, z, 40, 3, 1.0)
    radial(b, 0, 0, E, 10, 40, ground, lambda x, z, y, n: (TURF, mul((0.5, 0.6, 0.38) if math.hypot(x, z) > 106 else (0.6, 0.66, 0.42), 0.9 + 0.12 * fbm(x, z, 30, 3, 2.0))))
    y = lambda x, z: ground(x, z) + LIFT                                       # noqa: E731
    WT._palisade(b, 98, [(0.0, 10)], y, 11, col=(0.32, 0.21, 0.125))
    for k in range(48):                                                     # the fighting-walk behind the stakes
        a = math.tau * (k + 0.5) / 48
        if abs(math.atan2(math.sin(a), math.cos(a))) * 98 > 12:
            x, z = F.P(a, 95)
            obox(b, Frame(x, y(x, z), z, a), -6.4, 6.4, 6.2, 7, -1.6, 1.6, PAINT, OAKW[2], bottom=True)
    _gate_edain(b, *F.P(0.0, 98), 0.0, y)
    for a in (1.25, 2.5, -2.5, -1.25):
        x, z = F.P(a, 94)
        f = Frame(x, y(x, z), z, a)
        obox(b, f, -3.2, 3.2, -3, 15, -3.2, 3.2, PAINT, OAKW[1], top=False)
        K.roof_hip(b, f, 7.6, 7.6, 17, 52, THATCH, EDAIN.roofs[1], 1.0)
        for sx in (-1, 1):
            for sz in (-1, 1):
                obox(b, f, sx * 3 - 0.3, sx * 3 + 0.3, 15, 17.4, sz * 3 - 0.3, sz * 3 + 0.3, PAINT, OAKW[1], top=False)
    plots = Plots()
    _longhouse(b, 0, -26, 0, 19, 44, 9, y)                                      # the moot-hall
    plots.add(0, -26, 28, 58, 0)
    tree(b, 14, y(14, 18), 18, 30, 13, OAKS[1])                                # the moot-oak
    K.disc(b, 8, y(8, 20) + 0.4, 20, 15, (0.48, 0.38, 0.24), 12)
    plots.add(10, 19, 32, 30, 0)
    plots.add(0, 64, 10, 74, 0)
    K.pave(b, [(4, 30), (0, 98), (3, 140), (-4, 184)], 6, y, (0.46, 0.36, 0.23), PAINT, 0.5, 8)

    def build(b_, f, W, D, H, S):
        if rng.random() < 0.5:
            c = f(0, 0, 0)
            r = W * 0.52
            cyl(b, c.x, c.z, r, c.y - 3, c.y + 4.6, 9, PAINT, rng.choice(OAKW), top=False)
            cone(b, c.x, c.z, r * 1.28, c.y + 4.2, c.y + 4.2 + r * 1.35, 9, THATCH, rng.choice(EDAIN.roofs))
            cyl(b, c.x, c.z, 1.1, c.y + 3.4 + r * 1.2, c.y + 5.6 + r * 1.2, 6, PAINT, OAKW[1])
            q = f(0, 0, r * 0.97)
            fr = Frame(q.x, q.y, q.z, K._yaw(f))
            pane(b, lambda s, v, o: fr(s, v, o), 0, 0, 2.2, 3.6, "square", 0.4, EDAIN.door)
        else:
            edain_house(b, f, W, D * 0.9, H, S)
    ok = lambda x, z: math.hypot(x, z) < 87                                     # noqa: E731
    for r in (46, 73):
        K.street(b, K.arc(0, 0, r, 0.2, math.tau - 0.2, 10), EDAIN, plots, y, width=4.5, W=(9, 11.5), D=(11, 14), H=(4.8, 6.4), ok=ok, miss=0.14, gap=(3, 9), paving=(0.46, 0.36, 0.23), build=build, lift=0.4)
    _village_things(b, plots, y, 86, 22, ok)
    k = 0
    for _ in range(900):                                                     # Brethil's oaks close about the clearing
        x, z = F.P(rng.uniform(0, math.tau), rng.uniform(110, 186))
        if k < 170 and not (abs(x) < 9 and z > 0) and plots.take(x, z, 9, 9, 0):
            tree(b, x, ground(x, z), z, rng.uniform(18, 26), rng.uniform(7, 9.5), rng.choice(OAKS))
            k += 1
    b.ao = {"reach": 13}
    return b, (380, 380), 36


def ladros():
    """Silm ch. 17, 18: Ladros in the north-east of Dorthonion, given to Boromir of the house of Bëor: a hill-village on a pine-clad slope (rising behind, -Z), timber houses along lanes on its terraces,
    the hall of Bëor's house above on a stone footing, a beacon, folds, and tilled land below (+Z)."""
    b = B(9312)
    rng = b.rng
    E = 190.0

    def ground(x, z):
        s = 34 * smooth(110, -150, z)
        return s + 1.5 * fbm(x, z, 40, 3, 1.0)
    radial(b, 0, 0, E, 12, 40, ground, lambda x, z, y, n: (TURF, mul((0.52, 0.62, 0.42), 0.9 + 0.12 * fbm(x, z, 30, 3, 2.0))))
    y = lambda x, z: ground(x, z) + LIFT                                       # noqa: E731
    plots = Plots()
    hy = y(0, -70) + 2
    prism(b, [(-17, -104), (17, -104), (17, -36), (-17, -36)], hy - 16, hy, PAINT, (0.36, 0.33, 0.28))
    _longhouse(b, 0, -72, 0, 21, 52, 11, lambda x, z: hy)
    stair(b, 0, -22, y(0, -22) + 0.4, 0, -37, hy + 0.2, 9, PAINT, (0.42, 0.38, 0.32), run=1.8, deep=8)
    plots.add(0, -66, 40, 90, 0)
    WAY = (0.48, 0.38, 0.25)
    K.pave(b, [(0, -22), (4, 20), (-4, 70), (6, 130), (0, 184)], 6, y, WAY, PAINT, 0.5, 8)
    plots.add(0, 30, 11, 110, 0)
    from beleriand_realms import _fields
    FI = ((-84, 122, 0.12, 7), (62, 126, -0.1, 7), (140, 80, 0.4, 4), (-146, 66, -0.3, 4))
    for (fx, fz, yaw, n) in FI:
        _fields(b, rng, ground, fx, fz, yaw, n, 9, 44)
        plots.add(fx, fz, n * 9 + 6, 50, yaw)
    _fold(b, 92, -62, 34, 26, 0.3, y, plots)
    ok = lambda x, z: abs(x) < 124 and -100 < z < 88                             # noqa: E731
    for P_ in ([(-118, -34), (-50, -22), (50, -22), (118, -34)], [(-122, 20), (-40, 24), (40, 24), (120, 18)], [(-104, 64), (0, 70), (104, 62)]):
        K.street(b, chaikin(P_, 2), EDAIN, plots, y, width=5, W=(8.5, 11.5), D=(12, 16), H=(5, 6.8), ok=ok, miss=0.12, gap=(2.5, 9), paving=WAY, build=edain_house, lift=0.4)
    f = Frame(-60, y(-60, -92), -92, 0)                                          # the watch-tower and its beacon
    obox(b, f, -3.6, 3.6, -3, 20, -3.6, 3.6, PAINT, OAKW[1], top=False)
    obox(b, f, -4.6, 4.6, 19, 20, -4.6, 4.6, PAINT, OAKW[2], bottom=True)
    K.roof_hip(b, Frame(-60, y(-60, -92) + 4, -92, 0), 8, 8, 20, 50, THATCH, EDAIN.roofs[0], 1.0)
    plots.add(-60, -92, 14, 14, 0)
    _village_things(b, plots, y, 110, 26, ok)
    k = 0
    for _ in range(1100):
        x, z = F.P(rng.uniform(0, math.tau), rng.uniform(60, 186))
        if k > 190 or z > 74 and abs(x) < 150 or -96 < z < 84 and abs(x) < 122 or not plots.take(x, z, 7, 7, 0):
            continue
        tree(b, x, ground(x, z), z, rng.uniform(17, 25), rng.uniform(4, 5.5), rng.choice(PINES), kind="tall")
        k += 1
    b.ao = {"reach": 13}
    return b, (380, 380), 60
