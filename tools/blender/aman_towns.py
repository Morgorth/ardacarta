"""The cities of Aman in the Years of the Trees, built with city_kit.py: Tirion upon Túna, Alqualondë the Haven of the Swans, Valmar of many bells,
Formenos in the northern hills and the house of Ingwë upon Taniquetil. The landforms, the crystal stairs, the swan-ships, the Mindon and the White Tree
are those of aman_eldar.py, the bell-towers those of aman_valar.py; conventions of make_map_free.py (real metres, +Y up, the front toward +Z, a base
below y=0, at most 4 materials a piece).

Every design is our own, from the text only (The Silmarillion; each function names its chapters); nothing is copied from maps, films, games or paintings."""
import math

import aman_eldar as A
import aman_valar as V
import city_kit as K
import make_map_free as F
from beleriand_towns import corner_keep, stair
from city_kit import DARK, Plots, Style, pane
from make_map_free import (B, Elf, Frame, GLOW, GOLD, GRASSP, LIFT, PAINT, ROCKP, STONE, WHITE, beam, circle, cone, cyl, faded, fbm, field,  # noqa: F401
                           ico, mul, obox, prism, quay, radial, revolve, smooth, tree)
from numenor_towns import gated_ring, painted_gold

LIT = (0.98, 0.86, 0.5)                                       # a lit window (settlements.js lights it at dusk)
PAVE = (0.9, 0.87, 0.8)
_E = dict(roof_mat=PAINT, pitch=(44, 54), hip=0.6, chimney=0.0, dormer=0.14, win_w=1.7, win_h=4.0, gap=4.8)
# Tirion: white walls under silver-blue slate; the Teleri: walls of pearl under rose, shell-white and sea-grey; Formenos: grey stone under dark red.
TIR = Style(**_E, trim=(1.0, 0.99, 0.96), walls=[(0.98, 0.97, 0.94), (0.94, 0.92, 0.88), (1.0, 0.99, 0.97)], roofs=[(0.3, 0.37, 0.43), (0.36, 0.43, 0.49), (0.25, 0.32, 0.38), (0.42, 0.48, 0.52)])
TEL = Style(**{**_E, "hip": 0.75, "pitch": (38, 48)}, trim=(1.0, 0.98, 0.95), walls=[(1.0, 0.97, 0.94), (0.97, 0.95, 0.95), (1.0, 0.94, 0.9)],
            roofs=[(0.74, 0.46, 0.44), (0.5, 0.6, 0.64), (0.8, 0.74, 0.66), (0.62, 0.38, 0.4), (0.4, 0.52, 0.56)])
FOR = Style(wall_mat=STONE, roof_mat=PAINT, pitch=(42, 50), hip=0.5, chimney=0.6, dormer=0.2, win_w=1.6, win_h=3.6, gap=5.4, trim=(0.72, 0.7, 0.68),
            walls=[(0.68, 0.66, 0.64), (0.6, 0.59, 0.58), (0.75, 0.73, 0.7)], roofs=[(0.2, 0.05, 0.04), (0.16, 0.045, 0.035), (0.13, 0.13, 0.15), (0.1, 0.1, 0.12)])
E_TIR = Elf(wall_col=(0.99, 0.98, 0.95), roof_col=(0.33, 0.4, 0.46), terrace_col=(0.9, 0.89, 0.85), trim=PAINT, trim_col=A.SILVER)
E_TEL = Elf(wall_col=(1.0, 0.98, 0.95), roof_col=(0.62, 0.68, 0.7), terrace_col=(0.88, 0.87, 0.85), trim=PAINT, trim_col=(1.0, 0.72, 0.2))


def lit_pane(b, at, s, y, w, h, kind="arch", out=0.35):
    pane(b, at, s, y, w, h, kind, out, LIT if b.rng.random() < 0.55 else (0.13, 0.16, 0.21))


def town_house(EK, turrets=0.08, halls=0.06, every=0.6):
    """A builder for K.street: the Eldar's town-houses, now and then a turreted one or a gabled hall."""
    def build(b, f, W, D, H, S):
        r = b.rng.random()
        if r < turrets:
            F.elf_house(b, f, W, D, H * 0.95, EK, turret=b.rng.choice((-1, 1)), balcony=False, base=-5)
        elif r < turrets + halls:
            F.elf_hall(b, f, W * 0.9, D, H * 0.9, EK, rise=W * 0.95, base=-5)
        else:
            K.house(b, f, W, D, H, S, every=every, wins=(True, False, True, True))
    return build


# ============================================================ Tirion upon Túna
T_R, T_FOOT, T_E = 190.0, 350.0, 380.0                        # the city wall, the hill's foot, the piece's rim
T_SHIFT = 26.0                                                # the terraces lie behind one another: wider toward the sea (+Z)
T_EDGE = [(0.29, 208.0), (0.53, 186.0), (0.77, 164.0), (1.0, 142.0)]
T_BROW = 116.0


def _t_of(x, z):
    r = math.hypot(x, z)
    if r >= T_R:
        return r / T_R
    q, Z = T_R ** 2 - T_SHIFT ** 2, z + T_SHIFT
    return (-T_SHIFT * Z + math.sqrt((T_SHIFT * Z) ** 2 + q * (x * x + Z * Z))) / q


def t_at(t, a):
    """The ring t (1: the city wall) at the bearing a: (x, z)."""
    c = -T_SHIFT * (1 - t) if t < 1 else 0.0
    return t * T_R * math.sin(a), c + t * T_R * math.cos(a)


def t_hill(x, z):
    t = _t_of(x, z)
    for i, (e, y) in enumerate(T_EDGE):
        if t <= e + 1e-4:
            return y
        lo = T_EDGE[i + 1][1] if i < 3 else T_BROW
        if t < e + 0.02:
            return y + (lo - y) * (t - e) / 0.02
    r = t * T_R
    a = math.atan2(x, z)
    u = min(1.0, max(0.0, (r - T_R * 1.02) / (T_FOOT - T_R * 1.02)))
    u = min(1.0, u * (1 + u * (0.05 * math.sin(5 * a + 0.8) + 0.035 * math.sin(3 * a + 2.1))))
    y = T_BROW * max(0.0, 1 - u ** 1.25) ** 1.35 + 4.0 * fbm(x, z, 70, 3, 3.0) * math.sin(math.pi * u)
    if z > 0 and abs(x) < 40:
        sp = t_spur(z)
        if sp > y:
            y += (sp - y) * (1 - smooth(11, 38, abs(x)))
    return y * smooth(T_FOOT + 14, T_FOOT, r)


def t_spur(z):
    """The spur under the crystal stair, straight from the gate to the hill's foot."""
    u = min(1.0, max(0.0, (z - T_R) / (T_FOOT + 4 - T_R)))
    return T_EDGE[3][1] - 0.6 - (T_EDGE[3][1] - 1.6) * u


def tirion():
    """Silm ch. 5, 7, 9: in the Calacirya the Valar raised the green hill of Túna, 'and upon the crown of Túna the city of the Elves was built, the white walls and terraces of
    Tirion'; the highest of its towers the Tower of Ingwë, Mindon Eldaliéva, whose silver lamp shone far out into the mists of the sea; stairs of crystal; beneath the
    Mindon, in the great square, Galathilion the White Tree; the house of Finwë beside it. The hill entire, steep and green; on it the city within its towered wall, streets of white
    houses under silver slate on three terraces that widen toward the sea, gardens and fountains under each terrace wall; the crystal stair down its spur to the shore road (+Z)."""
    b = B(9801)
    rng = b.rng
    S, EK = TIR, E_TIR

    def top(x, z):
        return t_hill(x, z) + LIFT

    def paint(x, z, y, n, t):
        v = 0.93 + 0.1 * fbm(x, z, 30, 3, 4.0)
        if t < 1.021:
            if n.y < 0.75:
                return WHITE, mul((0.97, 0.96, 0.93), v)
            for e, _y in T_EDGE[:3]:                                          # a garden under each terrace wall
                if e + 0.018 < t < e + 0.075:
                    return GRASSP, mul((0.8, 0.94, 0.6), v)
            return WHITE, mul(PAVE, v)
        up = min(1.0, y / T_BROW)
        facet = 0.94 + 0.12 * ((math.sin(x * 12.9898 + z * 78.233) * 43758.5453) % 1.0)
        return GRASSP, mul((0.7, 0.88, 0.5), v * facet * (0.78 + 0.3 * up) * (0.84 + 0.16 * n.y))
    ts = [0.0, 0.15, 0.29, 0.31, 0.37, 0.45, 0.53, 0.55, 0.61, 0.69, 0.77, 0.79, 0.85, 0.92, 1.0, 1.02] + [r / T_R for r in (206, 222, 240, 258, 276, 294, 312, 328, 342, 352, 366, T_E)]
    K.terraces(b, t_at, t_hill, ts, 64, paint)
    # ---- the city wall on the hill's brow, its towers under silver, the gate over the stair
    gated_ring(b, lambda a: t_at(0.972, a), 28, (0.0,), top, 14, 4.5, S, 6.0, 27, [S.roofs[0], S.roofs[1]], (44, 28, 8.5, 12), S.roofs[0], 7, None, 28, 9)
    for g in (0.9, 2.2, -2.2, -0.9):                                          # tall watch-towers in the wall
        x, z = t_at(0.972, g)
        F.elf_tower(b, x, z, top(x, z), 7.0, 46, EK, n=10, spire=26, base=-28)
    # ---- the stairs of crystal: down the spur from the gate, and up each terrace wall
    hw, z, k = 8.5, T_R + 6.0, 0
    while z < T_FOOT + 2:
        zc = z + 4.0
        ya, yb = t_hill(0, z) + LIFT, t_hill(0, zc) + LIFT
        wide = 3.5 if k % 10 == 9 else 0.0
        A.crystal_box(b, -hw - wide, hw + wide, yb - 9.0, max(ya, yb) + 0.9, z, zc, k)
        if k % 10 == 9 or k == 0:
            for s in (-1, 1):
                A.crystal_spire(b, s * (hw + wide + 2.2), ya, z + 2, 12 if k else 15, r=2.0)
        z, k = zc, k + 1
    for s in (-1, 1):
        A.crystal_spire(b, s * (hw + 3), t_hill(s * (hw + 3), z + 1) + LIFT, z + 1, 15, r=2.4)
    AV = [0.0, 1.3, 2.55, -2.55, -1.3]
    plots = Plots()
    for g in AV:
        for i, (e, yy) in enumerate(T_EDGE[:3]):
            p, q = t_at(e + (0.15 if g == 0 else 0.11), g), t_at(e - 0.004, g)
            y1, y0 = yy + LIFT + 0.2, T_EDGE[i + 1][1] + LIFT
            if g == 0:
                A.crystal_flight(b, q[1], y1, p[1], y0, 6.0, 11, y0)
                for s in (-1, 1):
                    A.crystal_spire(b, s * 9.0, y0, p[1] + 1, 9, r=1.5)
            else:
                stair(b, *p, y0 + 0.3, *q, y1, 8, col=PAVE, run=1.6, deep=18)
        for t0, t1 in ((0.95, 0.82), (0.765, 0.58), (0.525, 0.34)):
            K.pave(b, [t_at(t0, g), t_at(t1, g)], 9, top, mul(PAVE, 1.06), WHITE, 0.55, 12)
        p, q = t_at(0.97, g), t_at(0.26, g)
        plots.add((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, 15 if g == 0 else 11, math.hypot(p[0] - q[0], p[1] - q[1]), math.atan2(p[0] - q[0], p[1] - q[1]))
    for e, _y in T_EDGE[:3]:                                                  # a parapet along each terrace's rim, slim turrets on it
        N = 40
        for i in range(N):
            g = math.tau * (i + 0.5) / N
            if any(abs(math.atan2(math.sin(g - a), math.cos(g - a))) < math.pi / N * 1.1 for a in AV):
                continue
            p, q = t_at(e - 0.006, math.tau * i / N), t_at(e - 0.006, math.tau * (i + 1) / N)
            m = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
            yaw = math.atan2(q[0] - p[0], q[1] - p[1])
            obox(b, Frame(m[0], top(*t_at(e - 0.03, g)), m[1], yaw), -0.8, 0.8, -3, 2.4, -math.hypot(p[0] - q[0], p[1] - q[1]) / 2, math.hypot(p[0] - q[0], p[1] - q[1]) / 2, WHITE, S.trim)
            if i % 5 == 2 and e > 0.3:
                A.turret(b, *t_at(e + 0.004, g), top(*t_at(e - 0.03, g)), 3.2, 12, S.roofs[i % 4], base=-22, sweep=4.4)
    # ---- squares with fountains, domed halls and halls of the loremasters
    for i, (t, g) in enumerate(((0.665, 0.66), (0.665, 1.95), (0.665, -1.95), (0.665, -0.66), (0.665, math.pi), (0.89, 0.5), (0.89, 1.75), (0.89, 3.0), (0.89, -1.75), (0.89, -0.5), (0.43, 0.7), (0.43, 1.9), (0.43, -1.9), (0.43, -0.7))):
        x, z = t_at(t, g)
        y0 = top(x, z)
        if not plots.take(x, z, 28, 28, g):
            continue
        K.disc(b, x, y0 + 0.5, z, 13.5, mul(PAVE, 1.08), 14, WHITE)
        if i % 3 == 0:
            F.elf_rotunda(b, x, z, y0 + 0.3, 9.0, 12, EK, n=10)
        elif i % 3 == 1:
            K.fountain_(b, x, y0 + 0.5, z, 4.6, S, mat=WHITE)
            for j in range(5):
                q = F.P(math.tau * j / 5 + g, 10.5, x, z)
                K.cypress(b, q[0], y0, q[1], 10)
        else:
            F.elf_hall(b, Frame(x, y0 + 0.3, z, g), 15, 24, 13, EK, rise=19)
    for i in range(13):                                                       # lesser towers, none so tall as the Mindon
        g, t = 0.24 + math.tau * i / 13, (0.485, 0.72, 0.925)[i % 3]
        x, z = t_at(t, g)
        if plots.take(x, z, 13, 13, g):
            F.elf_tower(b, x, z, top(x, z), 4.6, (54, 46, 38)[i % 3], EK, n=8, spire=20, base=-8)
    # ---- the streets
    ok = lambda x, z: all(not -0.03 < _t_of(x, z) - e < 0.085 for e, _ in T_EDGE[:3]) and 0.36 < _t_of(x, z) < 0.94           # noqa: E731
    for t in (0.43, 0.665, 0.888):
        P_ = [t_at(t, math.tau * i / 64) for i in range(65)]
        K.pave(b, P_, 6, top, mul(PAVE, 1.04), WHITE, lift=0.45, step=40)
        K.street(b, P_, S, plots, top, width=6, W=(9.5, 14.5), D=(9, 11.5), H=(8.5, 15), ok=ok, miss=0.04, gap=(0.0, 2.6), paving=None, build=town_house(EK, 0.05, 0.05, 0.55))
    k = 0
    for _ in range(1000):                                                     # gardens under the terrace walls, trees in the courts
        x, z = t_at(math.sqrt(rng.uniform(0.09, 0.88)), rng.uniform(0, math.tau))
        t = _t_of(x, z)
        inner = any(0.03 < t - e < 0.075 for e, _ in T_EDGE[:3])
        if k < 110 and (inner or ok(x, z)) and plots.take(x, z, 6, 6, 0):
            (K.cypress if rng.random() < 0.35 else K.green)(b, x, top(x, z), z, rng.uniform(8, 12))
            k += 1
    # ---- the crown: the great square, the Mindon, Galathilion beneath it, the house of Finwë
    Y = top(0, -T_SHIFT) + 0.5
    K.plate(b, [t_at(0.283, math.tau * i / 28) for i in range(28)], Y, WHITE, mul(PAVE, 1.1), cells=18)
    lamp_y = A.mindon(b, 0, -44, Y, EK)
    gx, gz = 0.0, -2.0
    prism(b, circle(gx, gz, 11.4, 12), Y - 1, Y + 0.7, WHITE, PAVE)
    prism(b, circle(gx, gz, 10.2, 12), Y, Y + 1.0, GRASSP, (0.8, 0.94, 0.6))
    A.great_white_tree(b, gx, Y + 1.0, gz, 32, rng)
    F.elf_hall(b, Frame(-31, Y, -22, 0), 17, 38, 17, EK, rise=22)                  # the house of Finwë: its great hall, a cross wing, a tower
    F.elf_hall(b, Frame(-39, Y, -34, math.pi / 2), 12, 20, 12, EK, rise=15)
    F.elf_tower(b, -22, -46, Y, 4.0, 46, EK, n=8, spire=20)
    F.elf_hall(b, Frame(31, Y, -22, 0), 15, 30, 14, EK, rise=18)
    F.elf_rotunda(b, 33, -47, Y, 7.5, 11, EK, n=10)
    for s in (-1, 1):
        K.colonnade(b, Frame(s * 20, Y, 14, -s * 0.5), 22, 7, 7, col=S.trim, r=0.7, deep=3)
        K.fountain_(b, s * 13, Y, 17, 3.0, S, mat=WHITE)
    for i in range(10):                                                       # silver lights about the square
        g = math.radians(30 + 300 * i / 9 + 0)
        x, z = t_at(0.262, g)
        A.lamp(b, x, Y, z, h=7, r=1.5, col=A.LAMP_SILVER)
    # ---- groves on the hill's green sides
    placed = 0
    for _ in range(1500):
        if placed >= 90:
            break
        g, r = rng.uniform(0, math.tau), rng.uniform(208, T_FOOT - 6)
        x, z = r * math.sin(g), r * math.cos(g)
        if abs(x) < 34 and z > 0 or fbm(x, z, 90, 2, 12.0) < 0.06:
            continue
        tree(b, x, t_hill(x, z), z, rng.uniform(13, 19), rng.uniform(5, 7), rng.choice(A.GREENS), kind=rng.choice(("round", "round", "tall")))
        placed += 1
    painted_gold(b)
    b.ao = {"reach": 20}
    return b, (2 * T_E, 2 * T_E), lamp_y + 20


# ============================================================ Alqualondë
def pearl_house(b, f, W, D, H, S):
    """A builder for K.street: the mansions of pearl, a good share of them under domes fluted like shells."""
    rng = b.rng
    r = rng.random()
    p = f(0, 0, 0)
    if r < 0.24:                                                              # a round house under a shell
        R = min(W, D) * 0.52
        wc = rng.choice(S.walls)
        cyl(b, p.x, p.z, R, p.y - 5, p.y + H * 0.8, 10, WHITE, wc)
        cyl(b, p.x, p.z, R + 0.6, p.y + H * 0.8 - 1.1, p.y + H * 0.8 + 0.3, 10, WHITE, S.trim)
        for k in range(4):
            g = K._yaw(f) + math.pi / 2 * k
            q = Frame(p.x + R * 0.95 * math.sin(g), p.y, p.z + R * 0.95 * math.cos(g), g)
            pane(b, lambda s, y, o, q=q: q(s, y, o), 0, 0 if k == 0 else H * 0.24, 2.2, H * 0.44, "arch", 0.35)
        A.shell_dome(b, p.x, p.y + H * 0.8 + 0.3, p.z, R * 0.96, rng.choice(A.PEARL_D), n=6, rise=1.05, phase=rng.uniform(0, 1))
    elif r < 0.4:                                                             # a square house, its dome on a cornice
        wc = rng.choice(S.walls)
        K.walls4(b, f, W, D, -5, H * 0.85, WHITE, wc)
        obox(b, f, -W / 2 - 0.5, W / 2 + 0.5, H * 0.85 - 1, H * 0.85 + 0.4, -D / 2 - 0.5, D / 2 + 0.5, WHITE, S.trim)
        for k in (0, 2, 3):
            at, L = K.side(f, k, W, D)
            K.windows(b, at, L, 0.8, H * 0.85, S, door=k == 0, every=0.6)
        A.shell_dome(b, p.x, p.y + H * 0.85 + 0.4, p.z, min(W, D) * 0.45, rng.choice(A.PEARL_D), n=6, phase=rng.uniform(0, 1))
    elif r < 0.46:
        F.elf_house(b, f, W, D, H * 0.95, E_TEL, turret=rng.choice((-1, 1)), balcony=False, base=-5)
    else:
        K.house(b, f, W, D, H, S, every=0.6, wins=(True, False, True, True))


def alqualonde():
    """Silm ch. 5, 9: Alqualondë, the Haven of the Swans, the city of the Teleri on the shore of Eldamar north of the Calacirya, 'lit with many lamps'; 'that was their city, and the haven of their ships; and
    those were made in the likeness of swans, with beaks of gold and eyes of gold and jet'; 'the gate of that harbour was an arch of living rock sea-carved'; many jewels the Noldor gave them,
    strewn on the shores, and 'halls of pearl' and 'mansions of pearl'. The sea is in front (+Z): two arms of rock hold a calm oval basin and meet in the arch; round its head the
    lamplit quays, piers and moored ships; behind them streets of pearl-walled houses under rose and shell-white roofs climb in tiers to Olwë's halls, a white towered wall about them."""
    b = B(9802)
    rng = b.rng
    E, WL = A.A_E, A.A_WL
    S, EK = TEL, E_TEL
    ground = faded(A._alq_raw, -E, E, -E, E, 30)
    shore, au, aphi, BC, BZ = A._alq_shore, A._au, A._aphi, A.A_BC, A.A_BZ

    def top(x, z):
        return ground(x, z) + LIFT

    def in_town(x, z, k=1.0):
        return (x / 290) ** 2 + ((z + 20) / 215) ** 2 < k and z < shore(x) - 12

    def paint(x, z, y, n):
        v = 0.9 + 0.14 * fbm(x, z, 30, 3, 4.0)
        u = au(x, z)
        if y < WL + 2.2 and n.y > 0.55 and (z > shore(x) - 34 or u < 240):
            return PAINT, mul((0.88, 0.84, 0.74), v * 0.55)
        if (151 < u < 238 and aphi(x, z) < 127 and y > WL + 3.4) or n.y < 0.72:
            return ROCKP, mul((0.7, 0.68, 0.66), (0.6 + 0.4 * n.y) * v)
        if in_town(x, z, 1.0) and u > 150:
            if fbm(x, z, 36, 2, 9.0) > 0.22 and u > 200:
                return GRASSP, mul((0.74, 0.88, 0.58), v)                      # gardens among the houses
            return WHITE, mul((0.88, 0.84, 0.77), v)
        return GRASSP, mul((0.7, 0.82, 0.56), v)
    field(b, -E, E, -E, E, 58, 58, ground, paint, jitter=0.12)

    def back(x):
        zb = shore(x) - 9
        return min(zb, BC[1] - BZ * math.sqrt(152 ** 2 - x * x) - 2) if abs(x) < 152 else zb
    xs = [-E + 2 * E * i / 24 for i in range(25)]
    for xa, xb in zip(xs[:-1], xs[1:]):
        b.face([(xa, WL, back(xa)), (xb, WL, back(xb)), (xb, WL, E), (xa, WL, E)], PAINT, A.SEA, d=(0, 1, 0))
    # ---- the arch of living rock, lamp-towers on its feet, lamps along the arms
    A.rock_arch(b, 0, A.A_ARCH_Z, 66, 8, 62, rng, (0.72, 0.7, 0.68))
    for s in (-1, 1):
        x, z = s * 96, A.A_ARCH_Z - 14
        A.pearl_tower(b, x, z, top(x, z) - 1, 5.0, 26, rng, base=-10)
    Y = 5.6

    def rim(deg, u=150.0):
        a = math.radians(deg)
        return (BC[0] + u * math.sin(a), BC[1] + BZ * u * math.cos(a))
    for deg in (48, 72, 96, 264, 288, 312):
        x, z = rim(deg, 186)
        A.lamp(b, x, top(x, z), z, h=9, r=1.9)
    # ---- the quay about the basin's head, five piers with their ships
    quay(b, [rim(122 + 116 * k / 22) for k in range(23)], 20, Y, EK, steps=(4, 17))
    for k in range(1, 22, 2):
        A.lamp(b, *[v for v in (rim(122 + 116 * k / 22, 152.5)[0], Y, rim(122 + 116 * k / 22, 152.5)[1])])
    for deg, L in ((180, 64), (154, 50), (206, 50), (131, 40), (229, 40)):
        px, pz = rim(deg, 149)
        yaw = math.atan2(BC[0] - px, BC[1] - pz)
        f = Frame(px, 0, pz, yaw)
        obox(b, f, -5, 5, -6, Y, -2, L, WHITE, EK.terrace_col)
        for w in (L * 0.34, L * 0.67, L - 2):
            for s in (-1, 1):
                p = f(s * 4.2, Y, w)
                A.lamp(b, p.x, Y, p.z, h=6.5, r=1.4)
        s = 1 if deg <= 180 else -1
        p = f(s * 13.5, WL - 0.5, L * 0.52)
        A.swan_boat(b, p.x, p.y, p.z, yaw, 48 if deg == 180 else 40, sail=False)
        if abs(deg - 180) < 40:
            p = f(-s * 13.5, WL - 0.5, L * 0.5)
            A.swan_boat(b, p.x, p.y, p.z, yaw + math.pi, 40, sail=False)
    A.swan_boat(b, 0, WL - 0.5, A.A_ARCH_Z + 4, 0.0, 64, sail=True)
    A.swan_boat(b, -62, WL - 0.5, 150, 0.7, 50, sail=True)
    A.swan_boat(b, 58, WL - 0.5, 168, -0.4, 44, sail=True)
    # ---- Olwë's halls at the head of the city, and the broad way up to them from the quay
    plots = Plots()
    ox, oz = rim(180, 268)
    oy = top(ox, oz) + 2.0
    prism(b, [(ox - 58, oz - 24), (ox + 58, oz - 24), (ox + 58, oz + 30), (ox - 58, oz + 30)], oy - 14, oy, WHITE, PAVE)
    K.walls4(b, Frame(ox, oy, oz, 0), 40, 32, -4, 18, WHITE, S.walls[0])
    obox(b, Frame(ox, oy, oz, 0), -21, 21, 16.6, 18.4, -17, 17, WHITE, S.trim)
    for k in range(4):
        at, L = K.side(Frame(ox, oy, oz, 0), k, 40, 32)
        for i in range(int(L / 6)):
            lit_pane(b, at, (i + 0.5) * L / int(L / 6) - L / 2, 3, 2.6, 11)
    cyl(b, ox, oz, 15.5, oy + 18.4, oy + 26, 14, WHITE, S.trim, top=False)
    for i in range(14):
        g = math.tau * i / 14
        q = Frame(ox + 15.2 * math.sin(g), oy + 18.4, oz + 15.2 * math.cos(g), g)
        pane(b, lambda s, y, o, q=q: q(s, y, o), 0, 1.4, 2.2, 5, "arch", 0.4, LIT)
    A.shell_dome(b, ox, oy + 26, oz, 17.5, A.PEARL_D[0], n=9, levels=4, rise=1.05, peak=1.28)
    A.gem(b, ox, oy + 26 + 17.5 * 1.05 * 1.28 + 2.6, oz, 2.8, A.LAMP_GOLD, n=5)
    for s in (-1, 1):
        w = Frame(ox + s * 34, oy, oz + 2, 0)
        K.walls4(b, w, 28, 22, -4, 12, WHITE, S.walls[2])
        obox(b, w, -14.6, 14.6, 11, 12.4, -11.6, 11.6, WHITE, S.trim)
        for k in (0, 1, 2 if s > 0 else 3):
            at, L = K.side(w, k, 28, 22)
            for i in range(4):
                lit_pane(b, at, (i + 0.5) * L / 4 - L / 2, 2.4, 2.2, 7)
        A.shell_dome(b, w.o.x, oy + 12.4, w.o.z, 10, A.PEARL_D[1], n=7)
        A.pearl_tower(b, ox + s * 54, oz - 14, oy, 5.2, 48, rng)
        A.pearl_tower(b, ox + s * 21, oz - 19, oy, 4.4, 62, rng)
        K.fountain_(b, ox + s * 22, oy, oz + 23, 4, S, mat=WHITE)
    F.elf_arcade(b, Frame(ox, 0, oz + 18.5, 0), -20, 20, 5, oy, 9.0, EK, depth=3.0)
    plots.add(ox, oz + 3, 124, 60, 0)
    zq = BC[1] - BZ * 172
    zp = oz + 31
    stair(b, 0, zp + 17, top(0, zp + 17) + 0.4, 0, zp - 2, oy, 16, col=PAVE, run=1.6, deep=12)
    K.pave(b, [(0, zp + 17), (0, zq)], 13, top, mul(PAVE, 1.06), WHITE, 0.6, 12)
    plots.add(0, (zp + zq) / 2, 20, abs(zq - zp) + 6, 0)
    for k in range(5):
        for s in (-1, 1):
            zz = zp + 20 + (zq - zp - 24) * k / 4
            A.lamp(b, s * 8.2, top(s * 8.2, zz), zz, h=7, r=1.5)
    # ---- lamp-towers and squares, then the streets in arcs about the basin
    for deg, u, h in ((140, 205, 36), (220, 205, 36), (158, 236, 42), (202, 236, 42), (118, 236, 30), (242, 236, 30), (150, 298, 34), (210, 298, 34), (128, 300, 30), (232, 300, 30)):
        x, z = rim(deg, u)
        if in_town(x, z, 0.88) and plots.take(x, z, 12, 12, 0):
            A.pearl_tower(b, x, z, top(x, z), 4.0, h, rng)
    for i, (deg, u) in enumerate(((148, 222), (212, 222), (124, 262), (236, 262), (140, 300), (220, 300))):
        x, z = rim(deg, u)
        if in_town(x, z, 0.84) and plots.take(x, z, 26, 26, math.radians(deg)):
            K.disc(b, x, top(x, z) + 0.7, z, 12, mul(PAVE, 1.06), 14, WHITE)
            if i % 2:
                K.fountain_(b, x, top(x, z) + 0.7, z, 5, S, mat=WHITE)
            else:
                cyl(b, x, z, 8.5, top(x, z) - 6, top(x, z) + 11, 10, WHITE, S.walls[0])
                A.shell_dome(b, x, top(x, z) + 11, z, 9, A.PEARL_D[(i // 2) % 4], n=8, levels=3, rise=1.1)
                K.colonnade(b, Frame(x, top(x, z), z + 10.5, 0), 16, 7, 5, col=S.trim, r=0.7)
    for g in (128, 152, 208, 232):                                            # lanes from the quay up through the tiers
        P_ = [rim(g, u) for u in (170, 200, 230, 260, 290, 320) if in_town(*rim(g, u), 0.9)]
        K.pave(b, P_, 7, top, PAVE, WHITE, 0.5, 14)
        plots.add((P_[0][0] + P_[-1][0]) / 2, (P_[0][1] + P_[-1][1]) / 2, 8, math.hypot(P_[0][0] - P_[-1][0], P_[0][1] - P_[-1][1]), math.atan2(P_[0][0] - P_[-1][0], P_[0][1] - P_[-1][1]))
    ok = lambda x, z: in_town(x, z, 0.87)                                      # noqa: E731
    for u in (188, 218, 248, 278, 308, 338):
        P_ = [rim(98 + 164 * k / 60, u) for k in range(61)]
        P_ = [p for p in P_ if in_town(*p, 0.92)]
        run = []
        for p, q in zip(P_, P_[1:] + [None]):                                  # (the arc leaves the walls and comes in again)
            run.append(p)
            if q is None or math.hypot(p[0] - q[0], p[1] - q[1]) > 30:
                if len(run) > 2:
                    K.street(b, run, S, plots, top, width=6, W=(11, 16), D=(10, 12.5), H=(8, 13), ok=ok, miss=0.06, gap=(0.2, 4.0), paving=mul(PAVE, 1.02), build=pearl_house)
                run = []
    # ---- the white wall from shore to shore, its towers, the landward gate (the road to Tirion)
    wall = [(290 * math.sin(math.radians(97 + 166 * k / 20)), -20 + 215 * math.cos(math.radians(97 + 166 * k / 20))) for k in range(21)]
    K.wall_loop(b, wall[::-1], lambda x, z: top(x, z), 11, 4, S, tower_r=5.4, tower_h=21, roof=[A.PEARL_D[0][0], (0.62, 0.7, 0.74)], skip=(9, 10), foot=7, n=9, merlon=7, slits=0)
    gz_ = wall[10][1]
    for s in (-1, 1):
        K.wall_run(b, *((wall[11], (-17, gz_)) if s < 0 else ((17, gz_), wall[9]))[::1], top(0, gz_), top(0, gz_) + 11, 4, S, merlon=7, base=top(0, gz_) - 7)
    K.gatehouse(b, Frame(0, top(0, gz_), gz_, math.pi), 40, 22, S, depth=13, tower_r=7.5, arch_w=11, roof=A.PEARL_D[0][0], n=9)
    # ---- the beaches: gems of the Noldor and pearls strewn on the sand
    placed = 0
    for _ in range(3000):
        if placed >= 80:
            break
        x = rng.choice((-1, 1)) * rng.uniform(236, 366)
        z = shore(x) + rng.uniform(-22, 16)
        y = ground(x, z)
        if 0.8 < y < 4.4:
            A.gem(b, x, y + LIFT + 0.9, z, rng.uniform(1.3, 2.2), rng.choice(A.GEMS), n=4, tall=1.0)
            placed += 1
    placed = 0
    for _ in range(2500):
        if placed >= 110:
            break
        x, z = rng.uniform(-E + 20, E - 20), rng.uniform(-E + 20, 0)
        inside = in_town(x, z, 0.88)
        if z > shore(x) - 30 or (not inside and in_town(x, z, 1.12)) or au(x, z) < 176 or not inside and rng.random() < 0.5 or not plots.take(x, z, 7, 7, 0):
            continue
        tree(b, x, top(x, z) if inside else ground(x, z), z, *((rng.uniform(8, 11), rng.uniform(3, 4)) if inside else (rng.uniform(13, 19), rng.uniform(5, 7))), rng.choice(A.GREENS), kind="tall" if inside else "round")
        placed += 1
    painted_gold(b)
    b.ao = {"reach": 18}
    return b, (2 * E, 2 * E), 95


# ============================================================ Valmar
VSIL = Style(**{**_E, "hip": 0.8, "pitch": (36, 46)}, trim=(1.0, 0.98, 0.92), walls=[(0.98, 0.96, 0.9), (0.98, 0.9, 0.74), (0.93, 0.91, 0.86)], roofs=[(0.62, 0.66, 0.72), (0.56, 0.6, 0.66), (0.7, 0.73, 0.78)])
VGLD = Style(**{**_E, "hip": 0.85, "pitch": (36, 46), "roof_mat": GOLD}, trim=(1.0, 0.98, 0.92), walls=[(0.98, 0.96, 0.9), (0.98, 0.9, 0.74)], roofs=[V.GC, mul(V.GC, 0.9)])


def valmar_house(b, f, W, D, H, S):
    r = b.rng.random()
    if r < 0.06:
        p = f(0, 0, 0)
        K.dome(b, p.x, p.z, p.y, min(W, D) * 0.48, H * 0.8, VSIL, n=10, col=VSIL.roofs[0])
    else:
        K.house(b, f, W, D, H, VGLD if r < 0.36 else VSIL, every=0.6, wins=(True, False, True, True))


def great_hall(b, f, W, D, H):
    """A long hall of the Valar: white walls with tall lit windows, a portico of columns before them, a roof of gold, a silver dome on a drum over its midst."""
    K.walls4(b, f, W, D, -6, H, WHITE, V.W)
    ry = K.roof_hip(b, f, W, D, H, 30, GOLD, V.GC, 1.6)
    for k in range(4):
        at, L = K.side(f, k, W, D)
        n = max(3, int(L / 7))
        for i in range(n):
            lit_pane(b, at, (i + 0.5) * L / n - L / 2, H * 0.18, 2.8, H * 0.62)
    K.colonnade(b, Frame(*f(0, 0, D / 2 + 5.5), K._yaw(f)), W * 0.86, H * 0.8, 7, col=V.W, r=1.1, beam_h=2.4, deep=6)
    b.face([f(-W * 0.43, H * 0.8 + 2.4, D / 2 + 7.2), f(W * 0.43, H * 0.8 + 2.4, D / 2 + 7.2), f(0, H * 0.8 + 9, D / 2 + 7.2)], WHITE, V.PG, d=f(0, 0, 1) - f(0, 0, 0))
    for s in (-1, 1):
        b.face([f(s * W * 0.45, H * 0.8 + 2.2, D / 2 + 8), f(0, H * 0.8 + 9.6, D / 2 + 8), f(0, H * 0.8 + 9.6, D / 2 - 1), f(s * W * 0.45, H * 0.8 + 2.2, D / 2 - 1)], GOLD, mul(V.GC, 0.95), d=f(s, 2, 0) - f(0, 0, 0))
    c = f(0, 0, 0)
    K.dome(b, c.x, c.z, ry - 5, W * 0.27, 9, VSIL, n=12, col=V.SILVER, rib=0.88, base=c.y + H)


def rotunda(b, x, z, y0, r, h):
    """A round hall of the Valar: a drum with lit windows ringed by a colonnade under gold, a ribbed silver dome."""
    n = 16
    K.dome(b, x, z, y0, r, h, VSIL, n=n, col=V.SILVER, rib=0.86, wins=False)
    a = math.cos(math.pi / n)
    for i in range(n):
        g = math.tau * i / n
        q = Frame(x + r * a * math.sin(g), y0, z + r * a * math.cos(g), g)
        lit_pane(b, lambda s, y, o, q=q: q(s, y, o), 0, h * 0.66, 2.6, h * 0.26)
        if i % 2 == 0:
            lit_pane(b, lambda s, y, o, q=q: q(s, y, o), 0, 1, 3.2, h * 0.42)
        p = F.P(g + math.pi / n, r + 5, x, z)
        cyl(b, p[0], p[1], 1.1, y0 - 2, y0 + h * 0.55, 6, WHITE, V.W, top=False)
    revolve(b, x, y0 + h * 0.55, z, [(r, -0.01), (r + 7, 0), (r + 7, 1.4), (r, 5.0)], n, GOLD, V.GC)
    prism(b, circle(x, z, r + 8.5, n), y0 - 4, y0 + 0.9, WHITE, V.PG)


def valmar():
    """Silm ch. 1, 8, Valaquenta: Valmar (Valimar) of many bells, the city of the Valar in the midst of the plain of Valinor, its 'golden gates' and silver domes; Nessa dances there 'on lawns of never-fading green'.
    Before its western gate (the front, +Z) the road goes out to Ezellohar. A round city within a white wall coped with gold and set with bell-towers; the great golden gate between two of them; a broad way
    to the highest bell-tower in the midst, on its steps among lawns, fountains and flowering trees; fourteen halls, as many as the Valar, round and long by turns under silver domes (the text names no hall:
    the count and the forms are ours); about them the streets of the Vanyar and of the folk of the Valar under silver and gold."""
    b = B(4120)
    rng = b.rng
    RW, R = V.VALMAR_RW, V.VALMAR_R
    gy, W, GC = V._valmar_ground, V.W, V.GC
    P = F.P

    def paint(x, z, y, n):
        r = math.hypot(x, z)
        v = 0.92 + 0.1 * fbm(x, z, 30, 3, 4.0)
        if r > RW + 2 or 78 < r < 142 or r > 176 and fbm(x, z, 40, 2, 9.0) > 0.2:
            return GRASSP, mul((0.78, 0.92, 0.58), v)
        return WHITE, mul((0.92, 0.88, 0.78), v)
    radial(b, 0, 0, R, 0, 56, gy, paint, rings=[0, 26, 50, 78, 98, 120, 142, 160, 176, 200, 224, 248, 272, 296, 320, 344, 366, 384, 400, R])
    top = lambda x, z: gy(x, z) + LIFT                                         # noqa: E731
    # ---- the ring wall: white, coped with gold, buttressed, a bell-tower at each fifteenth degree
    gaps = [(0.0, 20.0), (math.pi, 13.0)]
    F.ring_wall(b, 0, 0, RW, 0, math.tau, -6, 17, 6, WHITE, W, seg=20, gaps=gaps)
    F.ring_wall(b, 0, 0, RW, 0, math.tau, 17, 18.6, 8.2, GOLD, GC, seg=20, gaps=gaps)
    N = 72
    for k in range(N):
        a = math.tau * (k + 0.5) / N
        if min(abs(math.sin(a)) * RW, 1e9) < 40:
            continue
        x, z = P(a, RW + 3)
        obox(b, Frame(x, 0, z, a), -1.6, 1.6, -6, 14.5, -0.5, 2.4, WHITE, mul(W, 1.03))
        at = lambda s, y, o, a=a + math.pi / N: F.Vector(((RW + 3 + o) * math.sin(a) + s * math.cos(a), y, (RW + 3 + o) * math.cos(a) - s * math.sin(a)))   # noqa: E731
        pane(b, at, 0, 6, 2.4, 7, "arch", 0.25)
    for zc, gw, gh, tr_, th in ((RW, 20.0, 34.0, 10.5, 58.0), (-RW, 13.0, 25.0, 8.0, 40.0)):
        f = Frame(0, 0, zc, 0)
        obox(b, f, -gw - 4, gw + 4, -6, gh, -9, 9, WHITE, W, top=False)
        obox(b, f, -gw - 5, gw + 5, gh, gh + 2, -10, 10, GOLD, GC)
        F.hip(b, f, 2 * gw + 8, 18, gh + 2, 36, GOLD, GC, over=1.5)
        for s in (-1, 1):
            K.deep_gate(b, Frame(0, 0.6, zc + s * 9, 0 if s > 0 else math.pi), gw * 0.5, gh * 0.72, "arch", 3, 2.6, 4.0, WHITE, V.PG, (0.86, 0.6, 0.18))      # the golden doors within
            obox(b, Frame(0, 0.6, zc + s * 9.5, 0), -0.3, 0.3, 0, gh * 0.7, -0.5, 0.5, PAINT, (0.3, 0.2, 0.06))
            V.bell_tower(b, s * (gw + 4 + tr_ * 0.9), zc, 0, tr_ * 0.9, th, cap="gold")
    # ---- the ways: the great way west, the way east, ring streets, eight radial lanes
    way = (0.99, 0.95, 0.84)
    plots = Plots()
    for z0, z1, w in ((46, RW - 6, 20), (RW + 6, R - 2, 20), (-46, -RW + 6, 15), (-RW - 6, -R + 2, 15)):
        K.pave(b, [(0, z0), (0, z1)], w, gy, way, WHITE, LIFT + 0.5, 16)
        plots.add(0, (z0 + z1) / 2, w + 12, abs(z1 - z0), 0)
    for k in range(14):
        a = math.tau * k / 14
        if k % 7:
            K.pave(b, [P(a, 146), P(a, RW - 8)], 9, gy, way, WHITE, LIFT + 0.4, 20)
            p, q = P(a, 268), P(a, RW - 8)
            plots.add((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, 10, math.hypot(p[0] - q[0], p[1] - q[1]), a)
    for rr, wd in ((68, 12), (152, 13), (276, 11)):
        K.pave(b, [P(math.tau * k / 60, rr) for k in range(61)], wd, gy, way, WHITE, LIFT + 0.45, 40)
    # ---- the midst: the highest bell-tower on its steps
    y0 = top(0, 0)
    revolve(b, 0, y0 - 4, 0, [(46, 0), (46, 5.5), (40, 5.5), (40, 7.0), (34, 7.0), (34, 8.5), (28, 8.5), (28, 10.0), (0, 10.0)], 24, WHITE, V.PG)
    V.bell_tower(b, 0, 0, y0 + 6.0, 13.5, 82, cap="silver", tiers=2)
    for k in range(4):                                                         # its lit windows, stage over stage
        g = math.pi / 2 * k
        for v, w, h in ((8, 4.4, 14), (32, 3.6, 12), (54, 3.2, 11)):
            rr = 13.5 * (1 - 0.12 * (v + h / 2) / 82)
            q = Frame(rr * math.sin(g), y0 + 6 + v, rr * math.cos(g), g)
            pane(b, lambda s, y, o, q=q: q(s, y, o + 0.4), 0, 0, w, h, "arch", 0.3, LIT)
        a = math.tau * (k + 0.5) / 4
        V.bell_tower(b, 33 * math.cos(a), 33 * math.sin(a), y0 + 4.0, 4.8, 34, cap="gold")
    # ---- the lawns of never-fading green: fountains, flowering trees, avenues of cypress along the ways
    blossom = [(0.98, 0.94, 0.86), (0.98, 0.85, 0.4), (0.95, 0.7, 0.76)]
    for k in range(14):
        a = math.tau * (k + 0.5) / 14
        x, z = P(a, 110)
        if k % 2 == 0:
            K.disc(b, x, top(x, z) + 0.5, z, 11, way, 14, WHITE)
            K.fountain_(b, x, top(x, z) + 0.5, z, 6.0, VSIL, mat=WHITE)
        for _ in range(4):
            px, pz = P(a + rng.uniform(-0.19, 0.19), rng.uniform(84, 137))
            if math.hypot(px - x, pz - z) > 14 and abs(px) > 16:
                tree(b, px, top(px, pz), pz, rng.uniform(13, 19), rng.uniform(5, 7), rng.choice(V.OAKS + blossom))
        a = math.tau * k / 14
        K.pave(b, [P(a, 73), P(a, 147)], 7 if k % 7 else 18, gy, way, WHITE, LIFT + 0.5, 20)
    for s in (-1, 1):
        for k in range(20):
            for sg in (1, -1):
                z = sg * (160 + k * 11)
                if abs(z) < RW - 24:
                    K.cypress(b, s * (13.5 if sg > 0 else 11), gy(0, z), z, 14)
    # ---- the fourteen halls, a bell-tower beside each
    for k in range(14):
        a = math.tau * (k + 0.5) / 14
        x, z = P(a, 214)
        yh = top(x, z)
        if k % 2 == 0:
            rotunda(b, x, z, yh, 27 if k % 4 == 0 else 24, 24)
        else:
            great_hall(b, Frame(x, yh, z, a + math.pi), 58, 34, 18)
        tx, tz = P(a, 257)
        V.bell_tower(b, tx, tz, top(tx, tz), 5.6, 46 + 14 * ((k * 3) % 4) / 3, cap="silver" if k % 2 else "gold", yaw=a)
        plots.add(tx, tz, 16, 16, a)
        plots.add(x, z, 74, 74, a)
    # ---- the streets of the outer quarter
    for k in range(14):
        a = math.tau * (k + 0.5) / 14
        x, z = P(a, 330)
        plots.add(x, z, 22, 22, a)
        if k % 2:
            V.bell_tower(b, x, z, top(x, z), 5.2, 34 + 8 * (k % 3), cap="gold" if k % 4 == 1 else "silver", yaw=a)
        else:
            K.disc(b, x, top(x, z) + 0.5, z, 11, way, 14, WHITE)
            K.fountain_(b, x, top(x, z) + 0.5, z, 5, VSIL, mat=WHITE)
    ok = lambda x, z: 264 < math.hypot(x, z) < RW - 10                         # noqa: E731
    for rr in (276, 312, 350):
        K.street(b, [P(math.tau * k / 90, rr) for k in range(91)], VSIL, plots, top, width=9 if rr == 276 else 7, W=(14, 21), D=(11, 14), H=(9, 15), ok=ok, miss=0.05, gap=(0.5, 5),
                 paving=way if rr != 276 else None, sides=(1, -1) if rr != 276 else (1,) if False else (1, -1), build=valmar_house)
    k = 0
    for _ in range(900):
        x, z = P(rng.uniform(0, math.tau), rng.uniform(160, RW - 14))
        if k < 90 and plots.take(x, z, 8, 8, 0):
            (K.cypress if rng.random() < 0.4 else K.green)(b, x, top(x, z), z, rng.uniform(9, 13))
            k += 1
    for k in range(10):
        a = math.tau * (k + 0.5) / 10
        V.bell_tower(b, *P(a, RW), 0, 6.6, 30, cap="silver", yaw=a)
    for _ in range(30):
        x, z = P(rng.uniform(0, math.tau), rng.uniform(RW + 12, R - 10))
        if abs(x) > 26:
            tree(b, x, gy(x, z), z, rng.uniform(15, 21), rng.uniform(6, 8), rng.choice(V.OAKS))
    b.ao = {"reach": 20}
    return b, (2 * R, 2 * R), 160


# ============================================================ Formenos
FO_TOP2 = 30.0


def _fo_ground(x, z):
    r = (x ** 4 + z ** 4) ** 0.25
    lo = 3 + 2 * fbm(x, z, 45, 2, 1.0)
    y = lo + (FO_TOP2 - lo) * (1 - smooth(126, 172, r)) + 7 * fbm(x, z, 26, 3, 5.0) * smooth(124, 142, r) * (1 - smooth(158, 200, r))
    u = (x ** 4 + (z + 34) ** 4) ** 0.25
    y += 22 * (1 - smooth(66, 74, u))                                          # the inner ward on its own shelf of rock
    if z > 118:
        ramp = FO_TOP2 - 0.4 * (z - 122)
        if ramp > y:
            y += (min(FO_TOP2, ramp) - y) * (1 - smooth(9, 24, abs(x)))
    return y


def formenos():
    """Silm ch. 7, 8: Formenos, the 'strong place and treasury' that Fëanor and his seven sons made in the hills in the north of Valinor in his banishment; 'there a multitude of gems were laid in hoard, and
    weapons also, and the Silmarils were shut in a chamber of iron'; thither came Finwë the King also. A fortress of grey stone in two wards on a rocky hill: the outer wall with its
    square towers, the gate above a causeway (+Z), streets of smithies, armouries and halls within; above them the inner wall with seven towers (our choice: one for each son), the great keep of the treasury
    with its door of iron and the hall of Finwë. The banners' red and gold are ours too."""
    b = B(9803)
    rng = b.rng
    E = A.FO_E
    S = FOR
    ground = faded(_fo_ground, -E, E, -E, E, 22)

    def inner(x, z):
        return (x ** 4 + (z + 34) ** 4) ** 0.25

    def paint(x, z, y, n):
        v = 0.9 + 0.14 * fbm(x, z, 26, 3, 4.0)
        r = (x ** 4 + z ** 4) ** 0.25
        if n.y > 0.8 and (r < 126 or abs(x) < 9 and z > 110 and y > 2.5):
            return PAINT, mul((0.42, 0.38, 0.33) if inner(x, z) > 70 else (0.5, 0.47, 0.42), v)
        if n.y < 0.76 or r < 172 and y > 10:
            return ROCKP, mul((0.56, 0.54, 0.53), (0.58 + 0.42 * n.y) * v)
        return GRASSP, mul((0.64, 0.76, 0.5), v)
    field(b, -E, E, -E, E, 60, 60, ground, paint, jitter=0.12)
    y1, y2 = FO_TOP2 + LIFT, FO_TOP2 + 22 + LIFT
    Q = 114.0
    # ---- the outer wall: square towers at the corners and midway, the gate-house
    for p, q in (((-Q, Q), (-19, Q)), ((19, Q), (Q, Q)), ((Q, Q), (Q, -Q)), ((Q, -Q), (-Q, -Q)), ((-Q, -Q), (-Q, Q))):
        K.wall_run(b, p, q, y1, y1 + 17, 7, S, merlon=8, base=y1 - 22, slits=20, pier=20, batter=1.5)
    for sx, sz in ((-1, -1), (1, -1), (-1, 1), (1, 1), (-1, 0), (1, 0), (0, -1)):
        big = sx and sz
        K.square_tower(b, Frame(sx * Q, y1, sz * Q, 0), 21 if big else 16, 34 if big else 27, S, roof=big, rc=S.roofs[0], base=-26)
    for s in (-1, 1):
        K.square_tower(b, Frame(s * 62, y1, Q, 0), 14, 25, S, roof=False, base=-24)
    K.gatehouse(b, Frame(0, y1, Q, 0), 46, 28, S, depth=18, tower_r=10, roof=S.roofs[0], arch_w=12, n=8, base=-24, drapes=(0.5, 0.035, 0.02))
    # ---- the inner ward: its wall and seven towers, the inner gate up its stair
    cz, q = -34.0, 60.0
    for p, r_ in (((-q, cz + q), (-11, cz + q)), ((11, cz + q), (q, cz + q)), ((q, cz + q), (q, cz - q)), ((q, cz - q), (-q, cz - q)), ((-q, cz - q), (-q, cz + q))):
        K.wall_run(b, p, r_, y2, y2 + 12, 5, S, merlon=7, base=y2 - 26, pier=15)
    for x, z in ((-q, cz + q), (q, cz + q), (q, cz), (q, cz - q), (0, cz - q), (-q, cz - q), (-q, cz)):
        K.round_tower(b, x, z, 8.0, y2, 34, S, roof=S.roofs[0], n=8, slits=3, foot=4)
        obox(b, Frame(x, 0, z, 0), -8, 8, y2 - 26, y2, -8, 8, STONE, mul(S.trim, 0.9))
        K.banner(b, x, y2 + 34 + 8 * 4.0, z, 9, (0.55, 0.04, 0.025), L=8, W=4, yaw=0.9)
    K.gatehouse(b, Frame(0, y2, cz + q, 0), 30, 18, S, depth=11, tower_r=6, roof=S.roofs[1], arch_w=8, n=8, base=-26)
    stair(b, 0, cz + q + 44, y1 + 0.4, 0, cz + q + 5, y2 + 0.3, 13, STONE, mul(S.trim, 0.95), run=1.9, deep=24)
    # ---- the great keep of the treasury: its door of iron under the star, the hall of Finwë beside it
    kz = cz - 14
    corner_keep(b, 0, kz, y2, 42, 36, 46, S, r=6.5, top=20, roof=S.roofs[0])
    obox(b, Frame(0, y2, kz, 0), -13, 13, 46, 66, -11, 11, STONE, S.trim)                       # the upper tower
    for k in range(4):
        at, L = K.side(Frame(0, y2 + 46, kz, 0), k, 26, 22)
        for s in (-1, 1):
            pane(b, at, s * 5, 8, 2.4, 8, "arch", 0.35, LIT)
    obox(b, Frame(0, y2, kz, 0), -14.4, 14.4, 66, 69, -12.4, 12.4, STONE, mul(S.trim, 1.06), bottom=True)
    K.roof_hip(b, Frame(0, y2, kz, 0), 26, 22, 69, 56, PAINT, S.roofs[0], 0.6)
    K.banner(b, 0, y2 + 69 + 14, kz, 16, (0.55, 0.04, 0.025), L=15, W=8, yaw=0.9)
    fz = kz + 18
    K.deep_gate(b, Frame(0, y2, fz, 0), 6.0, 18, "arch", 3, 2.0, 4.0, STONE, S.trim, (0.05, 0.05, 0.055))
    for v in (4, 9, 13):
        obox(b, Frame(0, y2, fz + 0.3, 0), -5, 5, v - 0.4, v + 0.4, 0, 0.3, PAINT, (0.2, 0.19, 0.19))
    c = F.Vector((0, y2 + 30, fz + 0.5))
    st = [c + F.Vector((5.2 * (1.0 if k % 2 == 0 else 0.42) * math.sin(math.tau * k / 16), 5.2 * (1.0 if k % 2 == 0 else 0.42) * math.cos(math.tau * k / 16), 0.2)) for k in range(16)]
    for k in range(16):
        b.face([c + F.Vector((0, 0, 0.5)), st[k], st[(k + 1) % 16]], PAINT, A.LAMP_GOLD, d=(0, 0, 1))
    K.hall(b, Frame(-40, y2, cz + 6, 0), 17, 42, 15, S, rc=S.roofs[1])
    K.court_house(b, Frame(40, y2, cz + 18, 0), 28, 30, 11, S, wing=8, garden=False, fountain=True)
    K.house(b, Frame(41, y2, cz - 34, 0), 22, 18, 13, S)
    # ---- the outer ward: smithies with their fires, armouries, stables, the halls of the seven sons
    plots = Plots()
    plots.add(0, cz, 2 * q + 34, 2 * q + 34, 0)
    plots.add(0, 70, 20, 110, 0)
    yf = lambda x, z: y1                                                       # noqa: E731

    def smithy(b, f, W, D, H, SS):
        if b.rng.random() < 0.3:
            K.house(b, f, W, D, H * 0.8, SS, every=0.6, wins=(True, False, True, True), chim=False)
            g = Frame(*f(W * 0.24, 0, -D * 0.1), K._yaw(f))
            obox(b, g, -1.9, 1.9, 4, H + 11, -1.9, 1.9, STONE, mul(SS.trim, 0.72))
            obox(b, g, -1.4, 1.4, H + 11, H + 12, -1.4, 1.4, PAINT, (1.0, 0.36, 0.06))
        else:
            K.house(b, f, W, D, H, SS, every=0.6, wins=(True, False, True, True))
    ok = lambda x, z: max(abs(x), abs(z)) < Q - 9                              # noqa: E731
    PV = (0.5, 0.46, 0.4)
    for P_ in ([(-102, 90), (-14, 90)], [(14, 90), (102, 90)], [(-102, 60), (-14, 60)], [(14, 60), (102, 60)], [(-90, 48), (-90, -102)], [(90, -102), (90, 48)]):
        K.street(b, P_, S, plots, yf, width=8, W=(12, 18), D=(10, 13), H=(8, 13), ok=ok, miss=0.05, gap=(0.5, 3.5), paving=PV, build=smithy)
    K.pave(b, [(0, 104), (0, cz + q + 40)], 12, yf, (0.56, 0.52, 0.46), PAINT, 0.7, 10)
    K.pave(b, [(0, 122), (0, 150), (0, 178), (0, 206)], 13, lambda x, z: ground(x, z) + LIFT, (0.5, 0.46, 0.4), PAINT, 0.6, 8)
    placed = 0
    for _ in range(1500):
        x, z = rng.uniform(-E + 10, E - 10), rng.uniform(-E + 10, E - 10)
        if placed >= 70 or (x ** 4 + z ** 4) ** 0.25 < 158 or abs(x) < 20 and z > 0:
            continue
        tree(b, x, ground(x, z), z, rng.uniform(15, 24), rng.uniform(4, 6), rng.choice(A.PINES), kind="cone")
        placed += 1
    painted_gold(b)
    b.ao = {"reach": 20}
    return b, (2 * E, 2 * E), y2 + 105


# ============================================================ the house of Ingwë
VAN = Style(**{**_E, "roof_mat": GOLD, "hip": 0.5}, trim=(1.0, 0.98, 0.93), walls=[(0.98, 0.96, 0.92), (0.98, 0.92, 0.8)], roofs=[(1.0, 0.88, 0.58), (0.94, 0.8, 0.5)])


def house_of_ingwe():
    """Silm ch. 5: the Vanyar 'forsook the city of Tirion upon Túna, and dwelt thereafter upon the mountain of Manwë, or about the plains and woods of Valinor', and Ingwë, High King of all the Elves,
    'abode thereafter at the feet of Manwë upon Taniquetil'. White halls roofed with gold on a shoulder of the mountain: three terraces stepping down the steep rock toward the
    front (+Z), the great hall and its court on the highest, houses of his household under colonnades on the next, gardens, fountains and pavilions, a stair down the middle and away down
    the mountainside. The rock reaches 50 m below the origin, for the mountain's slope."""
    b = B(9804)
    rng = b.rng
    E, UP, MID, LOW = A.IN_E, A.IN_UP, A.IN_MID, A.IN_LOW
    EK = Elf(wall_col=(0.98, 0.97, 0.93), roof_col=(1.0, 0.88, 0.58), terrace_col=(0.9, 0.88, 0.84), trim=GOLD, trim_col=(1.0, 0.86, 0.56))
    EK.roof = GOLD
    S = VAN

    def paint(x, z, y, n):
        v = 0.9 + 0.14 * fbm(x, z, 24, 3, 4.0)
        return ROCKP, mul((0.72, 0.69, 0.66), (0.55 + 0.45 * n.y) * v * (0.9 + 0.1 * math.sin(y / 5.0 + 2 * fbm(x, z, 40, 2, 6.0))))
    field(b, -E, E, -E, E, 44, 44, A._in_raw, paint, skirt=-50.0, jitter=0.18)
    for x0, z0, z1, t, base in ((80, -86, -8, UP, -8), (70, -12, 36, MID, -22), (50, 32, 72, LOW, -44)):
        cut = 7.0
        poly = [(-x0, z0), (x0, z0), (x0, z1 - cut), (x0 - cut, z1), (-x0 + cut, z1), (-x0, z1 - cut)]
        prism(b, poly, base, t, WHITE, EK.terrace_col, top_col=(0.93, 0.91, 0.86))
        pts = [poly[1], poly[2], poly[3], (9, z1)]
        A.parapet(b, pts, t, 1.8, 1.2, S.trim)
        A.parapet(b, [(-x, z) for x, z in pts], t, 1.8, 1.2, S.trim)
        for i in range(int(x0 / 9)):                                          # blind arches along the terrace's wall
            for s in (-1, 1):
                x = s * (13 + i * 9)
                if abs(x) < x0 - cut - 2:
                    pane(b, lambda q, v, o, x=x: F.Vector((x + q, v, z1 + o)), 0, t - 9, 5, 7.4, "round", 0.3, (0.42, 0.38, 0.32))
    for zf, yt, yb in ((-8, UP, MID), (36, MID, LOW)):
        stair(b, 0, zf + 14, yb + 0.2, 0, zf - 1, yt + 0.1, 14, col=PAVE, run=1.5, deep=8)
    px, pz, py = 0.0, 72.0, LOW
    for k in range(26):
        nx, nz = 16 * math.sin(k * 0.42), 72 + 3.0 * (k + 1)
        ny = max(A._in_raw(nx, nz) + LIFT, -47) + 0.6
        obox(b, Frame((px + nx) / 2, 0, (pz + nz) / 2, math.atan2(nx - px, nz - pz)), -3.2, 3.2, min(py, ny) - 5, (py + ny) / 2 if k else LOW - 1.5, -2.4, 2.4, WHITE, mul(EK.terrace_col, 1.04 if k % 2 else 0.98))
        px, pz, py = nx, nz, ny
    # ---- the great hall across the highest terrace, its porch-hall, the round halls at its ends, four towers
    F.elf_hall(b, Frame(0, UP, -58, -math.pi / 2), 24, 86, 20, EK, rise=26, base=-2)
    F.elf_hall(b, Frame(0, UP, -38, 0), 22, 32, 22, EK, rise=28, base=-2, gables=(False, True))
    for s in (-1, 1):
        F.elf_arcade(b, Frame(s * 28, 0, -43, 0), -16, 16, 5, UP, 8.5, EK, depth=3.0, base=-1)
        F.elf_tower(b, s * 14.5, -56, UP, 4.6, 70, EK, n=8, spire=30, base=-3)
        F.elf_rotunda(b, s * 58, -60, UP, 12, 17, EK, n=12)
        F.elf_tower(b, s * 73, -78, UP, 5.0, 46, EK, n=8, spire=24, base=-3)
        F.elf_hall(b, Frame(s * 66, UP, -28, 0), 13, 26, 11, EK, rise=14, base=-3)
        K.fountain_(b, s * 34, UP, -24, 5.5, S, mat=WHITE)
        for x, z in ((s * 18, -14), (s * 26, -14), (s * 42, -14), (s * 50, -14)):
            K.cypress(b, x, UP, z, 11)
        # the houses of his household on the middle terrace, a colonnade before them
        for i, x in enumerate((s * 27, s * 43, s * 59)):
            K.house(b, Frame(x, MID, -2 + 1.0, 0), 14.5, 11, 9, S, base=-3, hipped=i == 1, wins=(True, False, True, True), dorm=False)
        K.colonnade(b, Frame(s * 43, MID, 7.5, 0), 48, 5.5, 10, col=S.trim, r=0.6, beam_h=1.2, deep=3)
        prism(b, [(s * 14, 13), (s * 62, 13), (s * 62, 29), (s * 14, 29)], MID - 1, MID + 0.5, PAINT, A.LAWN)
        F.elf_pavilion(b, s * 60, 22, MID, 5.4, 7.5, EK, plinth=0.6)
        K.fountain_(b, s * 37, MID + 0.4, 21, 4, S, mat=WHITE)
        for x in (18, 26, 46, 52):
            K.cypress(b, s * x, MID + 0.4, 26, 10)
        prism(b, [(s * 11, 52), (s * 42, 52), (s * 42, 65), (s * 11, 65)], LOW - 1, LOW + 0.5, PAINT, A.LAWN)
        F.elf_hall(b, Frame(s * 34, LOW, 43, math.pi / 2), 10, 22, 8, EK, rise=10, base=-3)
        for x, col in ((16, F.AUTUMN[2]), (26, None), (36, F.AUTUMN[2])):
            tree(b, s * x, LOW + 0.5, 58, rng.uniform(9, 12), rng.uniform(3.2, 4), col or rng.choice(A.GREENS), kind="round")
        for z in (-4, 40):
            A.lamp(b, s * 9.5, UP if z < 0 else LOW, z if z > 0 else -12, h=7, r=1.5)
    F.elf_pavilion(b, 0, 60, LOW, 4.6, 6.5, EK, plinth=0.6)
    placed = 0
    for _ in range(900):
        x, z = rng.uniform(-E + 12, E - 12), rng.uniform(-E + 12, E - 12)
        if placed >= 40 or A._in_foot(x * 0.84, z * 0.9 + 4) is not None or abs(x) < 26 and z > 60:
            continue
        tree(b, x, A._in_raw(x, z), z, rng.uniform(9, 15), rng.uniform(3, 4.4), rng.choice(A.PINES), kind="cone")
        placed += 1
    b.ao = {"reach": 18}
    return b, (2 * E, 2 * E), 125


# ============================================================ Ilmarin
def ilmarin():
    """Valaquenta, Silm ch. 1: Ilmarin, the mansions of Manwë and Varda upon the pinnacle of Taniquetil (Oiolossë), highest of all mountains, 'above the everlasting snow'; the domed halls whence they
    look out across the earth; 'spirits in the shape of hawks and eagles flew ever to and from his halls'; Manwë's raiment is blue, and Varda is the Lady of the Stars. The summit itself, snow and rock,
    its base reaching far down to cap a peak; upon it a walled court of pale gold stone, the great hall under a blue dome set with silver stars, lesser halls blue and gold about it joined by
    colonnades, slender towers at the wall, a stair winding from the front (+Z); the great eagles coming and going."""
    b = B(4140)
    rng = b.rng
    R, TOP = 130.0, 44.0
    SLATE, ROCK, BLUE, GC = V.SLATE, V.ROCK, V.BLUE, V.GC
    WALL = (0.98, 0.9, 0.72)
    ILM = Style(wall_mat=PAINT, roof_mat=SLATE, trim=(1.0, 0.95, 0.82), walls=[WALL], roofs=[BLUE])

    def crag(x, z):
        r = math.hypot(x, z)
        a = math.atan2(z, x)
        d = r / (1 + 0.07 * math.sin(5 * a + 0.6) + 0.04 * math.sin(9 * a + 2.1))
        y = TOP - (TOP + 90) * smooth(66, 128, d) ** 0.9 + 11 * fbm(x, z, 26, 3, 5.0) * smooth(68, 90, d) * smooth(129, 112, d)
        return y + (-90 - y) * smooth(R - 12, R - 2, r)

    def paint(x, z, y, n):
        if n.y > 0.56 + 0.14 * fbm(x, z, 18, 2, 9.0):
            return PAINT, mul((0.97, 0.98, 1.0), 0.94 + 0.06 * fbm(x, z, 12, 2, 3.0))
        return ROCK, mul((0.9, 0.92, 0.98), 0.62 + 0.4 * n.y)
    radial(b, 0, 0, R, 0, 48, crag, paint, skirt=-92.0, rings=[0, 20, 40, 56, 63, 69, 76, 84, 93, 103, 112, 120, R])
    yc = TOP + LIFT
    n = 24
    prism(b, circle(0, 0, 62, n, math.pi / n), yc - 34, yc + 3, PAINT, mul(WALL, 0.96), top_col=(0.94, 0.9, 0.8))      # the court on its wall
    Y = yc + 3
    for i in range(n):
        g = math.tau * i / n
        if i in (0,):
            continue
        q = Frame(61.3 * math.sin(g), Y, 61.3 * math.cos(g), g)
        obox(b, q, -8.1, 8.1, -0.5, 2.6, -1.2, 0.8, PAINT, ILM.trim)
        obox(b, Frame(62 * math.sin(g + math.pi / n), Y - 34, 62 * math.cos(g + math.pi / n), g + math.pi / n), -1.8, 1.8, 0, 34, -1.0, 2.2, PAINT, WALL)
        if abs(math.sin(g / 2)) > 0.2:
            pane(b, lambda s, y, o, q=q: q(s, y - 16, o + 0.3), 0, 0, 6, 11, "arch", 0.3, (0.42, 0.36, 0.26))
    # ---- the great hall: steps, a colonnade under gold, a drum with tall lit windows, the blue dome ribbed with gold and set with stars
    revolve(b, 0, Y, 0, [(36, -1), (36, 1.4), (33, 1.4), (33, 2.8), (30, 2.8), (30, 4.2), (0, 4.2)], 24, PAINT, (0.96, 0.92, 0.82))
    Y1 = Y + 4.2
    N, r, h = 16, 20.0, 31.0
    cyl(b, 0, 0, r, Y1 - 1, Y1 + h, N, PAINT, WALL, top=False)
    ca = math.cos(math.pi / N)
    for i in range(N):
        g = math.tau * (i + 0.5) / N
        q = Frame(r * ca * math.sin(g), Y1, r * ca * math.cos(g), g)
        pane(b, lambda s, y, o, q=q: q(s, y, o), 0, 21, 3.4, 7.5, "arch", 0.4, LIT)
        pane(b, lambda s, y, o, q=q: q(s, y, o), 0, 0.5, 3.8, 11.5, "arch", 0.4, LIT if i % 2 else (0.13, 0.16, 0.21))
        p = F.P(math.tau * i / N, 26.5)
        cyl(b, p[0], p[1], 1.2, Y1, Y1 + 15, 6, PAINT, ILM.trim, top=False)
    revolve(b, 0, Y1 + 15, 0, [(20, -0.01), (28.5, 0), (28.5, 1.6), (20, 5.4)], N, GOLD, GC)
    revolve(b, 0, Y1 + h, 0, [(20, -1.4), (21.4, 0), (21.4, 1.4), (20.4, 2.8), (19.8, 2.8)], N, GOLD, GC)
    rd, yd = 20.0, Y1 + h + 2.4
    prof = [(rd * math.cos(t), rd * 1.08 * math.sin(t)) for t in (math.pi / 2 * j / 6 for j in range(7))]
    revolve(b, 0, yd, 0, [*prof[:-1], (0, prof[-1][1])], N, SLATE, BLUE, shade=0.12)
    for k in range(8):
        a = math.tau * k / 8
        pts = [(p * 1.02 * math.cos(a), yd + q * 1.02, p * 1.02 * math.sin(a)) for p, q in prof]
        for p0, p1 in zip(pts[:-1], pts[1:]):
            beam(b, p0, p1, 0.6, GOLD, GC)
        for t, da, s in ((0.32, 0.2, 1.5), (0.55, 0.5, 1.1), (0.3, 0.62, 0.9), (0.85, 0.36, 1.2)):        # Varda's stars
            aa = a + da
            c = (rd * 1.01 * math.cos(t) * math.cos(aa), yd + rd * 1.09 * math.sin(t), rd * 1.01 * math.cos(t) * math.sin(aa))
            ico(b, c, s * 0.62, PAINT, (0.97, 0.98, 1.0), jitter=0.0)
    yl = yd + rd * 1.08
    cyl(b, 0, 0, 3.6, yl - 1.5, yl + 7, 8, PAINT, LIT, top=False)
    revolve(b, 0, yl + 7, 0, [(4.6, 0), (4.0, 2.2), (2.4, 4.4), (0.9, 6.5), (0.5, 12), (0, 20)], 8, GOLD, GC)
    # ---- the lesser halls about the court, blue and gold by turns, linked by colonnades; towers at the wall
    M = 8
    for k in range(M):
        a = math.tau * (k + 0.5) / M
        x, z = F.P(a, 48.5)
        blue = k % 2 == 0
        t = K.dome(b, x, z, Y, 8.6, 15, ILM, n=12, mat=SLATE if blue else GOLD, col=BLUE if blue else GC, wc=WALL, lantern=True, squash=1.12)
        cone(b, x, z, 0.7, t - 1, t + 7, 5, GOLD, GC)
        a2 = math.tau * (k + 1.0) / M
        if k != M - 1:
            q = Frame(48 * math.sin(a2), Y, 48 * math.cos(a2), a2)
            K.colonnade(b, q, 21, 8, 6, mat=PAINT, col=ILM.trim, r=0.8, beam_h=1.8, deep=4)
            obox(b, q, -10.5, 10.5, 9.8, 10.6, -5, 1.6, GOLD, GC)
        xt, zt = F.P(a, 62)
        yt = K.round_tower(b, xt, zt, 4.2, Y - 14, 48, ILM, roof=GC, n=10, slits=3, roof_mat=GOLD, top_h=17, foot=2)
    # ---- the stair down the front from the court's gate, and the horns of rock with snow on their heads
    for s in (-1, 1):
        obox(b, Frame(s * 9.5, Y, 61, 0), -2.4, 2.4, -34, 12, -2.4, 2.4, PAINT, ILM.trim)
        revolve(b, s * 9.5, Y + 12, 61, [(2.8, 0), (0, 6)], 4, GOLD, GC, phase=math.pi / 4)
    for k in range(22):
        z = 61 + 2.0 * k
        y = max(Y - 1.7 * k, crag(0, z) + 1)
        obox(b, Frame(0, 0, z, 0), -7, 7, y - 14, y, -1.05, 1.05, PAINT, mul((0.93, 0.9, 0.82), 1.0 if k % 2 else 0.93))
    snow = lambda n, p: (PAINT, (0.97, 0.98, 1.0)) if n.y > 0.5 else (ROCK, mul((0.9, 0.92, 0.98), 0.66 + 0.34 * abs(n.x + n.y)))       # noqa: E731
    for k in range(9):
        a = math.tau * (k + 0.5) / 9 + rng.uniform(-0.15, 0.15)
        if abs(math.atan2(math.sin(a), math.cos(a))) < 0.42:
            continue
        x, z = F.P(a, rng.uniform(78, 90))
        yb, hh, rr = crag(x, z), rng.uniform(16, 30), rng.uniform(8, 12)
        V.mass(b, (x, yb + hh * 0.3, z), rr, snow, squash=(1, hh / rr * 0.8, 1), sub=0, jitter=0.25)
    ex, ez = F.P(0.6, 78.0)
    ey = crag(ex, ez)
    V.mass(b, (ex, ey + 6, ez), 10.5, snow, squash=(1, 1.5, 1), sub=0, jitter=0.2)
    V.eagle_perched(b, ex, ey + 20, ez, 0.5, K=0.82)
    V.eagle(b, 84, 118, 26, 2.5, 48, bank=0.3)
    V.eagle(b, -84, 84, 50, -0.9, 38, bank=-0.25)
    V.eagle(b, 20, 140, -60, 1.2, 34, bank=0.2)
    b.ao = {"reach": 16}
    return b, (2 * R, 2 * R), 150


# ============================================================ the mansions of Aulë
AUL = Style(**{**_E, "hip": 0.5, "pitch": (34, 42), "chimney": 0.9, "win": "round"}, trim=(0.98, 0.9, 0.74), walls=[(0.9, 0.82, 0.66), (0.82, 0.74, 0.6), (0.96, 0.88, 0.72)],
            roofs=[(0.4, 0.15, 0.06), (0.46, 0.18, 0.075), (0.34, 0.13, 0.055)])


def aule():
    """The court of aman_valar.aule (Silm ch. 1, 5, Valaquenta: Aulë's mansions in the midst of Valinor; the Noldor 'were often his guests' and learned of him), with the quarters of the smiths and of the
    Noldor their pupils about it: streets of workshops and houses, colonnades along the walls, gardens and a fountain, the great forge's clerestory lit by its fires."""
    b, size, h = V.aule()
    rng = b.rng
    top = lambda x, z: 5 * smooth(40, -200, z) + 0.8 + LIFT                      # noqa: E731
    S = AUL
    # the forge's clerestory along its ridge, windows over the forge-mouths, and in its ends
    y0 = top(0, -104)
    ry = y0 + 27 + 18
    for s in (-1, 1):
        for i in range(12):
            pane(b, lambda q, v, o, s=s, i=i: F.Vector((-55 + 10 * i + s * q, ry - 1 + v, -104 + s * (6 + o))), 0, 0, 4.0, 5.2, "round", 0.4, (1.0, 0.5, 0.1))
        for i in range(4):
            pane(b, lambda q, v, o, s=s, i=i: F.Vector((s * (84 + o), y0 + v, -104 + (i - 1.5) * 12 - s * q)), 0, 9, 4, 11, "round", 0.4, LIT)
    K.walls4(b, Frame(0, ry - 8, -104, 0), 124, 12, 0, 14, WHITE, S.walls[0])
    K.roof_hip(b, Frame(0, ry - 8, -104, 0), 124, 12, 14, 32, GOLD, V.COPPER, 1.4)
    for i in range(7):
        for s in (-1, 1):
            pane(b, lambda q, v, o, s=s, i=i: F.Vector((-66 + 22 * i + s * 0 + q, y0 + v, -77.7 + o)), 0, 19, 3.0, 5.0, "round", 0.3, (1.0, 0.55, 0.16)) if s > 0 else None
    # Aulë's hall: lit windows round the drum and in its wings
    hx, hz = 102.0, -8.0
    hy = top(hx, hz)
    for i in range(14):
        g = math.tau * (i + 0.5) / 14 + math.pi / 2 - math.pi / 2
        q = Frame(hx + 23.4 * math.sin(g), hy, hz + 23.4 * math.cos(g), g)
        pane(b, lambda s, y, o, q=q: q(s, y, o), 0, 15.5, 3, 5, "round", 0.6, LIT)
        pane(b, lambda s, y, o, q=q: q(s, y, o), 0, 0.5, 3.4, 9, "round", 0.6, LIT if i % 2 else (0.13, 0.16, 0.21))
    for s in (-1, 1):
        for k in (0, 1, 2, 3):
            at, L = K.side(Frame(hx, hy, hz + s * 44, 0), k, 34, 30)
            for i in range(4):
                lit_pane(b, at, (i - 1.5) * L / 4, 2.5, 2.6, 7, "round")
    # ---- workshops and houses: a street along the front wall, one behind the hall, the pupils' houses down the western side
    plots = Plots()
    for x, z, W, D in ((0, 60, 34, 150), (44, 64, 34, 34), (-48, 62, 40, 34), (52, 22, 22, 22), (-48, 16, 22, 22), (102, -8, 72, 130), (-112, 12, 78, 170), (0, 12, 56, 40), (0, -104, 176, 70)):
        plots.add(x, z, W, D, 0)
    PV = (0.8, 0.72, 0.56)
    for P_, sd in (([(-142, 94), (-16, 94)], (1, -1)), ([(16, 94), (142, 94)], (1, -1)), ([(66, 66), (142, 66)], (1, -1)), ([(-70, 40), (-70, -66)], (-1,)), ([(54, -66), (54, -4)], (1,))):
        K.street(b, P_, S, plots, top, width=7, W=(12, 18), D=(10, 13), H=(7, 11), ok=lambda x, z: abs(x) < 143 and z < 115, sides=sd, miss=0.04, gap=(0.5, 3), paving=PV)
    for s in (-1, 1):
        K.colonnade(b, Frame(s * 27, top(0, -70), -66, 0), 40, 9, 7, col=S.trim, r=0.9, deep=4)
        K.fountain_(b, s * 27, top(0, -45), -46, 6, S, mat=WHITE)
        for i in range(6):
            K.cypress(b, s * 17, top(0, 60), 40 + i * 13, 12)
    for _ in range(400):
        x, z = rng.uniform(-140, 140), rng.uniform(-70, 112)
        if plots.take(x, z, 9, 9, 0) and rng.random() < 0.8:
            K.green(b, x, top(x, z), z, rng.uniform(8, 12))
    b.ao = {"reach": 20}
    return b, size, h
