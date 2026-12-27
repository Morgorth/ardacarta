"""Númenor's cities, havens and towns, and the Númenóreans' and the Elven-smiths' in Middle-earth (Vinyalondë, Ost-in-Edhil),
built with city_kit.py: Armenelos the Golden, Rómenna, Andúnië, Eldalondë, Nindamos, the common town and village. Listed in
make_map_numenor.py; conventions of make_map_free.py (real metres, +Y up, the front toward +Z, at most 4 materials a piece).

Designs of our own from the text only (UT 'A Description of Númenor', 'Aldarion and Erendis', 'The History of Galadriel and Celeborn';
the Akallabêth; 'Of the Rings of Power'); nothing is copied from maps, films, games or paintings."""
import math

import city_kit as K
import elven_towns as ET
import make_map_free as F
from city_kit import DARK, Plots, Style, pane
from make_map_free import (B, Elf, Frame, GOLD, GRASSP, LIFT, PAINT, SLATE, STONE, THATCH, TIMBER, WHITE, beam, circle, cone, cyl, faded, fbm,  # noqa: F401
                           field, frustum, ico, mallorn, mul, obox, prism, revolve, ribbon, smooth, swan_ship, tree)
from numenor_pieces import GREENS, OAKS, PINES, SEA, _downs, _paint, _sea, _strips, white_tree

# White and warm cream stone; roofs of blue-grey slate from silver to deep, and the gold of Armenelos.
WALLS = [(1.0, 0.96, 0.88), (0.97, 0.91, 0.8), (1.0, 0.98, 0.93), (0.93, 0.85, 0.73)]
SLATES = [(0.6, 0.66, 0.76), (0.5, 0.56, 0.68), (0.7, 0.74, 0.8), (0.56, 0.58, 0.64)]
TRIM = (1.0, 0.97, 0.91)
GC, COPPER = (1.0, 0.86, 0.52), (0.4, 0.66, 0.58)
PAVE = (0.84, 0.77, 0.66)
GRASS = (0.29, 0.325, 0.05)                                                  # the map's own meadow, in paint
BLUE = (0.1, 0.17, 0.38)
SAIL = (0.97, 0.94, 0.86)
HULL = (0.46, 0.31, 0.16)
_ST = dict(walls=WALLS, roofs=SLATES, trim=TRIM, pitch=(30, 38), hip=0.55, chimney=0.12, dormer=0.12, win_w=1.9, win_h=3.4, gap=5.4)
NUM = Style(**_ST)
NUMG = Style(**{**_ST, "roof_mat": GOLD, "roofs": [GC, mul(GC, 0.92)], "hip": 0.8})
NUMC = Style(**{**_ST, "roofs": [COPPER, mul(COPPER, 0.92)], "hip": 0.8})


def city_house(gold=0.0, copper=0.05, every=0.6):
    """A builder of town-houses for K.street, a share of them under gold or green copper."""
    def build(b, f, W, D, H, S):
        r = b.rng.random()
        K.house(b, f, W, D, H, NUMG if r < gold else NUMC if r < gold + copper else S, every=every, wins=(True, False, True, True))
    return build


def painted_gold(b):
    """The Elves' gilding (finials, swans' beaks) as gold paint: a piece may have only four materials."""
    for i, m in enumerate(b.M):
        if m == GOLD:
            b.M[i] = PAINT
            for v in b.F[i]:
                b.C[v] = (0.72, 0.48, 0.13)


def gated_ring(b, at, n, gates, y, h, thick, S, tower_r, tower_h, roof, gate=(56, 30, 11, 13), gate_roof=None, merlon=8, drapes=None, foot=8.0, tn=10, **kw):
    """A ring wall through the points at(a) (angle from +Z toward +X), a tower at every corner, a gate-house in the midst of the stretch at each
    angle of `gates` (multiples of a quarter turn; n a multiple of 4). `gate`: width, height, tower radius, arch."""
    pts = [at(math.tau * (i + 0.5) / n) for i in range(n)]
    skip = [(round(g / math.tau * n) - 1) % n for g in gates]
    K.wall_loop(b, pts, y, h, thick, S, closed=True, tower_r=tower_r, tower_h=tower_h, roof=roof, ext=0.6, merlon=merlon, skip=skip, foot=foot, n=tn, slits=0, **kw)
    gw, gh, gr, ga = gate
    for g, i in zip(gates, skip):
        p, q = pts[i], pts[(i + 1) % n]
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        ux, uz = (q[0] - p[0]) / L, (q[1] - p[1]) / L
        m = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        e = gw / 2 - gr
        if L / 2 > e + 2:
            for s, c in ((p, (m[0] - ux * e, m[1] - uz * e)), ((m[0] + ux * e, m[1] + uz * e), q)):
                K.wall_run(b, s, c, min(y(*s), y(*c)), max(y(*s), y(*c)) + h, thick, S, merlon=merlon, base=min(y(*s), y(*c)) - foot)
        K.gatehouse(b, Frame(m[0], y(*m), m[1], g), gw, gh, S, depth=thick + 10, tower_r=gr, arch_w=ga, roof=gate_roof, n=tn, drapes=drapes)


def mole(b, pts, w, top, parapet=0, col=TRIM, wall=3.0):
    """A stone mole through [(x, z)]; `parapet`: a wall `wall` high along its left (1) or right (-1) side."""
    for (ax, az), (bx, bz) in zip(pts[:-1], pts[1:]):
        L = math.hypot(bx - ax, bz - az) / 2
        f = Frame((ax + bx) / 2, 0, (az + bz) / 2, math.atan2(bx - ax, bz - az))
        obox(b, f, -w / 2, w / 2, -8, top, -L - 0.8, L + 0.8, WHITE, mul(col, 0.92))
        if parapet:
            u = parapet * (w / 2 - 1.2)
            obox(b, f, u - 1.2, u + 1.2, top, top + wall, -L - 0.5, L + 0.5, WHITE, col)


def light_tower(b, x, z, r, y, h, S, roof=GC, mat=None, base_r=None):
    """A harbour light: a round bastion, a tall tower, a lantern lit at dusk under a gilded cap."""
    R = base_r or r * 1.9
    prism(b, circle(x, z, R, 14), -8, y + 1.6, WHITE, mul(TRIM, 0.94))
    K.merlons(b, x, z, R, y + 1.6, 28, 1.8, WHITE, TRIM)
    t = K.round_tower(b, x, z, r, y + 1.6, h, S, n=12, slits=4)
    lr = r * 0.62
    cyl(b, x, z, lr, t, t + r * 0.9, 8, PAINT, (0.98, 0.86, 0.5), top=False)
    for i in range(8):
        p = F.P(math.tau * (i + 0.5) / 8, lr * 1.08, x, z)
        obox(b, Frame(p[0], t, p[1], 0), -0.3, 0.3, 0, r * 0.9, -0.3, 0.3, WHITE, TRIM, top=False)
    revolve(b, x, t + r * 0.9, z, [(lr * 1.35, 0), (lr * 1.0, lr * 0.7), (lr * 0.4, lr * 1.3), (0, lr * 2.2)], 8, SLATE if mat is None else mat, roof)
    return t


def ship(b, x, z, yaw, L, sail=True, col=SAIL, stripe=BLUE):
    K.tall_ship(b, x, 0.4, z, yaw, L, hull=HULL, sail=col, stripe=stripe, masts=1 if L < 40 else 2 if L < 66 else 3, furled=not sail)


def on_stocks(b, x, z, L, y=3.0, done=False):
    """A hull on the slip: bare ribs on a keel, or planked and waiting for the tide (its bow toward +Z)."""
    if done:
        K.tall_ship(b, x, y + 1.2, z, 0, L, hull=HULL, masts=2, furled=True)
    else:
        beam(b, (x, y, z - L / 2), (x, y + 0.6, z + L / 2), 0.9, PAINT, (0.34, 0.24, 0.14))
        for j in range(9):
            w = z - L * 0.42 + L * 0.84 * j / 8
            hw = L * 0.13 * math.sin(math.pi * (j + 0.7) / 9.4)
            for s in (-1, 1):
                beam(b, (x, y, w), (x + s * hw, y + L * 0.07, w), 0.55, PAINT, (0.5, 0.36, 0.2))
                beam(b, (x + s * hw, y + L * 0.07, w), (x + s * hw * 1.12, y + L * 0.19, w), 0.55, PAINT, (0.5, 0.36, 0.2))
    for s in (-1, 1):
        for w in (-0.25, 0.05, 0.3):
            beam(b, (x + s * L * 0.22, y - 2, z + w * L), (x + s * L * 0.12, y + L * 0.12, z + w * L), 0.4, PAINT, (0.42, 0.3, 0.18))


def shed(b, x, y, z, yaw, W, D, H, S, col=None):
    """A long shipwrights' shed or store-house, its end a great arched door."""
    f = Frame(x, y, z, yaw)
    K.walls4(b, f, W, D, -6, H, S.wall_mat, mul(b.rng.choice(S.walls), 0.95))
    K.roof_gable(b, f, W, D, H, 34, S.roof_mat, col or b.rng.choice(S.roofs), S.wall_mat, S.walls[0], 0.9, along=False)
    for s in (1, -1):
        pane(b, lambda u, v, o, s=s: f(u * s, v, s * (D / 2 + o)), 0, -0.4, W * 0.55, H * 0.95, "round", 0.35, DARK)
    for k in (2, 3):
        at, L = K.side(f, k, W, D)
        for i in range(max(2, int(D / 9))):
            pane(b, at, (i + 0.5) * L / max(2, int(D / 9)) - L / 2, H * 0.4, 1.8, 3.2, S.win)


def timber(b, x, y, z, n=3, L=9.0, yaw=0.0):
    f = Frame(x, y, z, yaw)
    for j in range(n):
        for i in range(n - j):
            w = (i - (n - j - 1) / 2) * 1.9
            beam(b, f(-L, 1.0 + j * 1.6, w), f(L, 1.0 + j * 1.6, w), 0.85, PAINT, mul((0.46, 0.32, 0.18), b.rng.uniform(0.85, 1.15)))


# ============================================================ Armenelos
AR_R, AR_H = 560.0, 70.0
BANDS = [(0.22, 1.0), (0.45, 0.74), (0.70, 0.46), (0.95, 0.16)]      # (outer edge as r/R, height as a share of H)


def ar_hill(x, z):
    """Armenelos's hill: a crown and three terraces, each a level shelf behind its wall, the last falling to the plain."""
    t = math.hypot(x, z * 1.08) / AR_R
    h = 0.0
    for edge, share in BANDS:
        h = max(h, AR_H * share * (1 - smooth(edge, edge + 0.03, t)))
    return h


def armenelos(temple=False):
    """Akallabêth; UT 'A Description of Númenor', 'Aldarion and Erendis': Armenelos the Golden, the City of the Kings, on its hill
    in Arandor near the Meneltarma, the greatest city of Númenor: four ring walls about the hill under towers of slate and gold, great gates
    to the four quarters; terraces of close streets, courts and gardens, domed halls where the ways cross; on the crown the King's House, a palace of
    golden roofs about a great dome, Elros's tower with the eagles' eyrie at its top, the tallest thing in the city, and the court where the White
    Tree Nimloth grew. With `temple`: after SA 3262, Nimloth burnt and Sauron's temple in the midst of the city, round, 500 feet across
    and high, its silver dome blackened by smoke (Akallabêth)."""
    b = B(9631 if not temple else 9632)
    rng = b.rng
    E = 640.0

    def top(x, z):
        return ar_hill(x, z) + LIFT

    def at(t, a):
        return AR_R * t * math.sin(a), AR_R * t * math.cos(a) / 1.08

    def tt(x, z):
        return math.hypot(x, z * 1.08) / AR_R

    def garden(x, z):
        return fbm(x, z, 70, 2, 9.0) > 0.3 and tt(x, z) > 0.25

    def paint(x, z, y, n, t):
        v = 0.92 + 0.1 * fbm(x, z, 30, 3, 4.0)
        if n.y < 0.8:
            return WHITE, mul((0.9, 0.84, 0.74), v)                           # the terraces' faced walls
        if t < 0.965:
            return (PAINT, mul(GRASS, v)) if garden(x, z) else (WHITE, mul((0.74, 0.67, 0.56), v))
        return PAINT, mul(GRASS, v)                                            # (the plain: the map's own covers it)
    ts = [0.0, 0.12, 0.222, 0.248, 0.3, 0.37, 0.452, 0.478, 0.54, 0.6, 0.65, 0.702, 0.728, 0.79, 0.85, 0.9, 0.952, 0.978, 1.04]
    K.terraces(b, at, ar_hill, ts, 64, paint)
    # ---- the ring walls at the terraces' edges, gates at the four quarters
    Q = (0.0, math.pi / 2, math.pi, 3 * math.pi / 2)
    gated_ring(b, lambda a: at(0.95, a), 32, Q, top, 22, 8, NUM, 10.5, 38, [SLATES[0], SLATES[2]], (76, 38, 15, 18), None, 9, BLUE, 12)
    gated_ring(b, lambda a: at(0.70, a), 20, Q, top, 16, 6, NUM, 9, 34, [SLATES[1], SLATES[0]], (58, 30, 11, 15), None, 0, None, 10, 8)
    gated_ring(b, lambda a: at(0.45, a), 12, Q, top, 15, 6, NUM, 9, 36, [SLATES[2], SLATES[1]], (54, 28, 10, 14), None, 0, None, 10, 8)
    gated_ring(b, lambda a: at(0.22, a), 12, (0.0,), top, 11, 5, NUM, 7.5, 26, [SLATES[2], SLATES[0]], (44, 24, 9, 13), None, 0, None, 10, 8)
    for t, r, h, n in ((0.95, 9.2, 52, 8), (0.70, 7.2, 42, 8), (0.45, 6.8, 40, 8)):          # gilded caps on the gates' towers
        for g in Q:
            for s in (-1, 1):
                x, z = at(t, g)
                gw = {0.95: 76 / 2 - 15, 0.70: 58 / 2 - 11, 0.45: 54 / 2 - 10}[t]
                x, z = x + s * gw * math.cos(g) + 3 * math.sin(g), z - s * gw * math.sin(g) + 3 * math.cos(g)
                y0 = top(*at(t, g))
                cyl(b, x, z, r, y0 + h, y0 + h + 8, n, WHITE, TRIM, top=False)
                K.spire(b, x, z, r * 1.12, y0 + h + 8, r * 2.7, n, GOLD, GC)
    # ---- the great ways
    plots = Plots()
    for g in Q:
        P_ = [at(t, g) for t in (0.24, 0.42, 0.48, 0.67, 0.73, 0.92, 0.98, 1.03)]
        for p, q in zip(P_[:-1], P_[1:]):
            K.pave(b, [p, q], 20, top, PAVE, WHITE, lift=0.6, step=14)
        p, q = P_[0], P_[-1]
        plots.add((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, 22, math.hypot(q[0] - p[0], q[1] - p[1]), g)
    # ---- domed halls and squares at the crossings, tall towers of the great houses, courts under gold
    for k, (t, g) in enumerate(((0.575, 0.3), (0.575, 1.9), (0.575, 3.5), (0.575, 5.0), (0.825, 0.62), (0.825, 2.2), (0.825, 3.75), (0.825, 5.45), (0.335, 0.9), (0.335, 2.5), (0.335, 4.1), (0.335, 5.5))):
        x, z = at(t, g)
        y0 = top(x, z)
        R = 19 if t > 0.4 else 15
        plots.add(x, z, 2 * R + 16, 2 * R + 16, g)
        K.disc(b, x, y0 + 0.6, z, R + 9, mul(PAVE, 1.06), 18, WHITE)
        gold = k % 2 == 0
        K.dome(b, x, z, y0, R, 20, NUM, n=14, mat=GOLD if gold else SLATE, col=GC if gold else COPPER, wins=True)
        for i in range(4):
            q = F.P(g + math.tau * (i + 0.5) / 4, R + 6, x, z)
            K.cypress(b, q[0], y0, q[1], rng.uniform(13, 17))
    for k in range(14):
        t, g = (0.52, 0.64, 0.77, 0.885)[k % 4], 0.45 + k * math.tau / 14
        x, z = at(t, g)
        if plots.take(x, z, 22, 22, g):
            K.round_tower(b, x, z, 7.5, top(x, z), rng.uniform(44, 66), NUM, roof=GC if k % 3 == 0 else rng.choice(SLATES), roof_mat=GOLD if k % 3 == 0 else None, n=8, slits=3, top_h=24)
    for k in range(22):
        t, g = (0.33, 0.52, 0.635, 0.765, 0.88)[k % 5], 0.2 + k * 2.4
        x, z = at(t, g)
        if plots.take(x, z, 42, 38, g):
            K.court_house(b, Frame(x, top(x, z), z, g), 40, 36, rng.uniform(14, 18), NUMG if k % 3 == 0 else NUM, wing=11, fountain=False)
    # ---- the streets
    for t, w, gold in ((0.285, 8, 0.16), (0.385, 8, 0.12), (0.51, 9, 0.08), (0.62, 8, 0.05), (0.757, 9, 0.03), (0.84, 8, 0.02), (0.905, 8, 0.0)):
        n = 72
        P_ = [at(t, math.tau * i / n) for i in range(n + 1)]
        K.pave(b, P_, w, top, mul(PAVE, 0.96), WHITE, lift=0.5, step=60)
        K.street(b, P_, NUM, plots, top, width=w, W=(16, 27), D=(13, 16), H=(10, 19), miss=0.06, gap=(0.0, 2.0), paving=None, build=city_house(gold, 0.04, 0.5),
                 ok=lambda x, z: all(abs(tt(x, z) - e) > 0.032 for e, _ in BANDS) and tt(x, z) > 0.25)
    for _ in range(700):
        a, t = rng.uniform(0, math.tau), math.sqrt(rng.uniform(0.07, 0.87))
        x, z = at(t, a)
        if any(abs(t - e) < 0.03 for e, _ in BANDS) or not (garden(x, z) or rng.random() < 0.2):
            continue
        if plots.take(x, z, 10, 10, 0):
            (K.green if rng.random() < 0.6 else K.cypress)(b, x, top(x, z), z, rng.uniform(13, 19))
    # ---- the crown: the King's House about its court
    yk = top(0, 0)
    K.plate(b, [at(0.205, math.tau * i / 24) for i in range(24)], yk + 0.3, WHITE, mul(PAVE, 1.05), cells=30)
    P1 = yk + 5.0
    prism(b, [(-80, -108), (80, -108), (80, -38), (-80, -38)], yk - 1, P1, WHITE, mul(TRIM, 0.96))        # the palace's terrace and its stair
    for k in range(4):
        obox(b, Frame(0, 0, -37 + k * 2.4, 0), -24, 24, yk - 1, P1 - 0.2 - (k + 0.5) * 1.1, -1.2, 1.2, WHITE, TRIM)
    for s in (-1, 1):
        f = Frame(s * 40, P1, -74, 0)
        K.house(b, f, 40, 24, 25, NUMG, every=1.0, hipped=True, chim=False, dorm=False)                   # the wings
        K.square_tower(b, Frame(s * 68, P1, -70, 0), 21, 40, NUMG, rc=GC, pitch=50)                       # the end pavilions
        K.house(b, Frame(s * 68, P1, -92, 0), 19, 26, 20, NUMG, hipped=True, chim=False, dorm=False)
        K.colonnade(b, Frame(s * 40, P1, -57, 0), 40, 15, 8, col=TRIM, r=1.3, beam_h=2.2, deep=5, back=TRIM)
        K.statue(b, s * 29, yk, -30, 19, 0, col=TRIM, mat=WHITE)
    K.dome(b, 0, -76, P1, 26, 33, NUM, n=18, mat=GOLD, col=GC, rib=1.05)
    K.colonnade(b, Frame(0, P1, -46, 0), 34, 22, 8, col=TRIM, r=1.7, beam_h=3.0, deep=9, back=TRIM)
    b.face([(-18, P1 + 25, -45), (18, P1 + 25, -45), (0, P1 + 34, -45)], WHITE, TRIM, d=(0, 0, 1))       # its pediment
    for s in (-1, 1):
        b.face([(s * 18, P1 + 25, -45), (0, P1 + 34, -45), (0, P1 + 34, -58), (s * 18, P1 + 25, -58)], GOLD, GC, d=(s, 2, 0))
    for (x, z, h) in ((92, -8, 62), (-46, -112, 54), (46, -112, 54), (88, 48, 48)):
        K.round_tower(b, x, z, 8, yk, h, NUM, roof=GC, roof_mat=GOLD, n=10, slits=4, top_h=26)
    if not temple:
        prism(b, circle(18, 24, 37, 20), yk - 1, yk + 1.0, PAINT, GRASS)       # the court of the White Tree
        for k in range(20):
            p = F.P(math.tau * k / 20, 40, 18, 24)
            cyl(b, p[0], p[1], 1.2, yk, yk + 11, 6, WHITE, TRIM)
            q = F.P(math.tau * (k + 1) / 20, 40, 18, 24)
            obox(b, Frame((p[0] + q[0]) / 2, yk, (p[1] + q[1]) / 2, -math.atan2(q[1] - p[1], q[0] - p[0])), -6.6, 6.6, 11, 12.8, -1.3, 1.3, WHITE, TRIM, bottom=True)
        white_tree(b, 18, yk + 1.0, 24, 38, rng, bloom=True)
    tx, tz = -96, 34                                                          # Elros's tower, the eagles' eyrie at its top
    prism(b, circle(tx, tz, 24, 12), yk - 8, yk + 9, WHITE, TRIM)
    for i in range(6):
        p = F.P(math.tau * i / 6, 19, tx, tz)
        K.round_tower(b, p[0], p[1], 4.2, yk + 4, 34, NUM, roof=GC, roof_mat=GOLD, n=8, slits=2, top_h=14)
    ty = K.round_tower(b, tx, tz, 14, yk + 9, 142, NUM, n=14, slits=9)
    for k in range(10):
        a = math.tau * k / 10
        beam(b, (tx + 11 * math.cos(a), ty + 0.8, tz + 11 * math.sin(a)), (tx + 11 * math.cos(a + 0.9), ty + 3.5, tz + 11 * math.sin(a + 0.9)), 1.3, PAINT, (0.32, 0.24, 0.16))
    if not temple:                                                          # (the eagles left in Tar-Ancalimon's day)
        for s in (-1, 1):
            ex, ez = tx + s * 5, tz + s * 3
            ico(b, (ex, ty + 6, ez), 3.4, PAINT, (0.32, 0.22, 0.12), squash=(0.8, 1.3, 0.8))
            ico(b, (ex, ty + 10.5, ez), 1.6, PAINT, (0.9, 0.88, 0.8))
            beam(b, (ex, ty + 7, ez), (ex + s * 10, ty + 11, ez - 2), 1.3, PAINT, (0.28, 0.2, 0.12))
    if temple:
        # Sauron's temple: a drum 500 ft across, its walls 50 ft thick, a silver dome blackened with smoke, an opening at the crown whence
        # the smoke went up (Akallabêth). Drawn a little smaller than life.
        cz, R, Hh = 30, 70.0, 100.0
        DK = (0.3, 0.27, 0.25)
        for i, (r1, y1) in enumerate(((R + 9, 5), (R + 6, 9))):
            prism(b, circle(0, cz, r1, 24), yk - 1, yk + y1, WHITE, mul(DK, 1.0 - 0.1 * i))
        frustum(b, circle(0, cz, R * 1.03, 24), circle(0, cz, R, 24), yk - 6, yk + Hh, WHITE, DK, top=False)
        for k in range(24):
            a = math.tau * k / 24
            f = Frame(R * math.sin(a), yk, cz + R * math.cos(a), a)
            obox(b, f, -2.6, 2.6, -6, Hh - 8, -1, 5.5, WHITE, mul(DK, 0.85))
            obox(b, f, -1.6, 1.6, Hh - 8, Hh + 9, 0, 4, WHITE, mul(DK, 0.7))
            a2 = math.tau * (k + 0.5) / 24
            f2 = Frame(R * 0.995 * math.sin(a2), yk, cz + R * 0.995 * math.cos(a2), a2)
            for v in (24, 56):
                pane(b, lambda s, y, o, f2=f2: f2(s, y, o), 0, v, 3.6, 20, "arch", 1.4, (0.5, 0.09, 0.02) if v > 40 and k % 2 else DARK)
        K.disc(b, 0, yk + Hh - 0.5, cz, R, mul(DK, 0.8), 24, WHITE)
        revolve(b, 0, yk + Hh, cz, [(R * 0.97, 0), (R * 0.95, R * 0.2), (R * 0.85, R * 0.44), (R * 0.66, R * 0.64), (R * 0.4, R * 0.78), (R * 0.16, R * 0.84)], 24, PAINT, (0.07, 0.065, 0.065), shade=0.25)
        cyl(b, 0, cz, R * 0.17, yk + Hh + R * 0.78, yk + Hh + R * 0.95, 12, WHITE, (0.2, 0.18, 0.17), top=False)
        cyl(b, 0, cz, R * 0.14, yk + Hh + R * 0.8, yk + Hh + R * 0.88, 12, PAINT, (0.9, 0.25, 0.04))
        for k in range(8):                                                     # its steps and its door
            obox(b, Frame(0, 0, cz + R + 7 + k * 1.8, 0), -17, 17, yk - 1, yk + 9 - k * 1.1, -0.9, 0.9, WHITE, mul(DK, 1.05))
        pane(b, lambda s, y, o: (Frame(0, yk + 9, cz + R + 5.5, 0))(s, y, o), 0, -0.3, 17, 32, "arch", 0.4, DARK)
    b.ao = {"reach": 26}
    return b, (2 * E, 2 * E), 230 if not temple else 260


def armenelos_temple():
    return armenelos(temple=True)


# ============================================================ Rómenna
def romenna():
    """UT 'Aldarion and Erendis', 'A Description of Númenor'; Akallabêth: Rómenna, the chief haven of Númenor at the head of its firth
    on the east coast, whence the great fleets sailed. The harbour held between two great sea-walls (Aldarion enlarged the haven), their heads
    round bastions bearing tall light-towers, a boom of chains between them; quays lined with store-houses and cranes, the shipyards with hulls on the
    stocks, timber from Middle-earth stacked in the yards, the Venturers' great ships; Vëantur's house with its own quay; the town of white houses in
    streets climbing the slope, its squares, halls and a high tower over the harbour. The firth opens toward +Z."""
    b = B(9641)
    rng = b.rng
    E = 440.0
    WL = 2.0

    def raw(x, z):
        y = 8 + 50 * smooth(-40, -400, z) + 2 * fbm(x, z, 60, 2, 2.0)
        return y + (WL - 7 - y) * smooth(-10, 30, z)                       # the shore at z ~ 10
    ground = faded(raw, -E, E, -E, E, 30)
    lawn = _paint(grass=(0.7, 0.8, 0.54), steep=0.8, sand=(0.78, 0.74, 0.64), wl=WL)

    def paint(x, z, y, n):
        if -404 < x < -88 and -196 < z < 14 and n.y > 0.8:                                          # the shipyards' trodden earth and chips
            return PAINT, mul((0.46, 0.37, 0.22), 0.88 + 0.2 * fbm(x, z, 25, 3, 6.0))
        if abs(x) > 400 or z < -400:                                           # (the plate's edges give way to the map's own land)
            return GRASSP, (0.7, 0.8, 0.54)
        return lawn(x, z, y, n)
    field(b, -E, E, -E, E, 60, 60, ground, paint, jitter=0.12)
    _sea(b, E, 8, WL)
    y = lambda x, z: ground(x, z) + LIFT                                       # noqa: E731
    plots = Plots()
    obox(b, Frame(0, 0, 12, 0), -404, 404, -8, 5.6, -20, 16, WHITE, mul(TRIM, 0.9))          # the quay, along the whole shore
    for x in (-326, -90, 40, 150, 262):                                       # stairs down to the water
        for k in range(5):
            obox(b, Frame(x, 0, 29 + k * 2.2, 0), -8, 8, -8, 4.6 - k * 1.0, -1.1, 1.1, WHITE, TRIM)
    # ---- the two great sea-walls, walled and towered, curving out to the sea-gate
    mouth = 92.0
    for s in (-1, 1):
        P_ = [(s * (mouth + (404 - mouth) * math.cos(math.pi / 2 * k / 9)), 18 + 360 * math.sin(math.pi / 2 * k / 9)) for k in range(10)]
        mole(b, P_, 24, 6, 0)
        for i, (p, q) in enumerate(zip(P_[:-1], P_[1:])):
            f = 1.0 + 9.0 / 404
            o = [(v[0] * f, 18 + (v[1] - 18) * f) for v in (p, q)]
            K.wall_run(b, *((o[1], o[0]) if s < 0 else (o[0], o[1])), 6, 15, 4, NUM, merlon=7, base=-2)
            if i % 2 == 1:
                K.round_tower(b, *o[0], 7.5, 4, 27, NUM, roof=SLATES[i % 4], n=10, slits=2)
        light_tower(b, *P_[-1], 12.5, 6.2, 78 if s < 0 else 70, NUM, base_r=30)
    for k in range(12):                                                      # the boom of great chains across the sea-gate
        x0, x1 = -mouth + 2 * mouth * k / 12, -mouth + 2 * mouth * (k + 1) / 12
        beam(b, (x0, WL + 3.5 - 3.3 * math.sin(math.pi * k / 12), 378), (x1, WL + 3.5 - 3.3 * math.sin(math.pi * (k + 1) / 12), 378), 0.9, PAINT, (0.2, 0.18, 0.17))
    # ---- store-houses and cranes along the quay
    for k in range(10):
        x = -66 + 38 * k
        if x < 306:
            shed(b, x, 5.6, -22, 0, 24, 34, 13, NUM)
            plots.add(x, -22, 30, 40, 0)
            if k % 2 == 0:
                K.crane(b, x + 18, 5.6, 14, 0, 17)
            K.cargo(b, x, 5.6, 8, 7, 7)
    # ---- the shipyards, west: slipways, hulls on the stocks, the shipwrights' sheds, timber
    for k in range(6):
        x = -372 + 50 * k
        b.face([(x - 13, 6.1, -76), (x + 13, 6.1, -76), (x + 13, 1.0, 40), (x - 13, 1.0, 40)], PAINT, (0.36, 0.27, 0.17), d=(0, 1, 0))
        for j in range(12):
            w = -72 + j * 9
            obox(b, Frame(x, 6.1 - 5.1 * (w + 76) / 116, w, 0), -13, 13, -4, 0.7, -0.6, 0.6, PAINT, (0.44, 0.32, 0.2))
        on_stocks(b, x, -32, (62, 70, 58)[k % 3], y=6.0, done=k % 2 == 1)
        shed(b, x, y(x, -112), -112, 0, 34, 52, 16, NUM)
        plots.add(x, -60, 46, 170, 0)
    for i in range(16):
        timber(b, -388 + (i % 8) * 36, y(-388 + (i % 8) * 36, -158 - 18 * (i // 8)), -158 - 18 * (i // 8), 3 + i % 2, 10)
    plots.add(-262, -166, 280, 44, 0)
    # ---- the fleet
    for (x, z, yaw, L, sl) in ((-48, 46, math.pi / 2, 72, False), (44, 50, math.pi / 2, 64, False), (132, 48, math.pi / 2, 70, False), (222, 48, math.pi / 2, 58, False),
                               (-210, 120, 0.2, 86, True), (-60, 176, 0.4, 84, True), (84, 148, -0.3, 78, True), (196, 214, -0.2, 62, True), (-150, 256, 0.1, 60, False),
                               (30, 286, 0.05, 80, True), (262, 122, -0.6, 52, False), (-276, 204, 0.4, 54, False), (10, 432, 0.1, 78, True)):
        ship(b, x, z, yaw, L, sl, stripe=BLUE if L > 60 else (0.5, 0.1, 0.07))
    # ---- Vëantur's house with its own quay, east along the shore
    plots.add(352, -44, 100, 70, 0)
    K.court_house(b, Frame(350, y(350, -44), -46, 0), 48, 42, 15, NUMC, wing=12, fountain=True)
    K.round_tower(b, 384, -62, 8, y(384, -62), 40, NUM, roof=SLATES[0], n=10)
    obox(b, Frame(352, 0, 52, 0), -7, 7, -8, 5, -26, 26, WHITE, TRIM)
    ship(b, 368, 60, 0, 58, False)
    # ---- the town, climbing the slope
    AV = (20, 168, 300)
    for x in AV:
        K.pave(b, [(x, -8), (x, -404 if x < 200 else -330)], 13, y, PAVE, WHITE, lift=0.6, step=14)
        plots.add(x, -206, 14, 400, 0)
    for (x, z, R, col) in ((94, -196, 24, COPPER), (-60, -300, 20, SLATES[2]), (234, -330, 20, COPPER)):       # the Venturers' hall and others, domed, in their squares
        plots.add(x, z, 2 * R + 28, 2 * R + 28, 0)
        yy = y(x, z)
        prism(b, [(x - R - 14, z - R - 14), (x + R + 14, z - R - 14), (x + R + 14, z + R + 14), (x - R - 14, z + R + 14)], yy - 12, yy + 3, WHITE, mul(PAVE, 1.05))
        K.dome(b, x, z, yy + 3, R, 22, NUM, n=16, col=col)
        K.fountain_(b, x, yy + 3, z + R + 8, 4.5, NUM, mat=WHITE)
        for s in (-1, 1):
            K.cypress(b, x + s * (R + 8), yy + 3, z + R + 8, 15)
    plots.add(234, -196, 30, 30, 0)
    prism(b, circle(234, -196, 16, 12), y(234, -196) - 6, y(234, -196) + 6, WHITE, TRIM)
    K.round_tower(b, 234, -196, 11, y(234, -196) + 6, 84, NUM, roof=GC, roof_mat=SLATE, n=12, slits=6, top_h=36)
    K.hall(b, Frame(-150, y(-150, -262), -262, 0), 24, 58, 20, NUM, aisle=8, lantern=True)
    plots.add(-150, -262, 46, 66, 0)
    for k, (x, z) in enumerate(((130, -110), (260, -120), (60, -330), (340, -250), (-110, -370), (130, -390), (370, -140))):
        if plots.take(x, z, 44, 40, 0):
            K.court_house(b, Frame(x, y(x, z), z, 0), 40, 36, 15, NUMC if k % 3 == 1 else NUM, wing=11, fountain=False)
    def ok(x, z):                                                             # the town's edge, uneven, drawing in up the hill
        return z < -46 and not (x < -85 and z > -196) and math.hypot(x / 425, (z + 40) / 385) < 1 + 0.12 * fbm(x, z, 90, 2, 3.0)
    for i in range(11):
        z = -62 - 35 * i
        x0 = -70 if z > -190 else -410
        P_ = [(x0 + (416 - x0) * k / 24, z + 4 * math.sin(k * 0.43 + i)) for k in range(25)]
        P_ = [p for p in P_ if math.hypot(p[0] / 425, (p[1] + 40) / 385) < 1 + 0.12 * fbm(p[0], p[1], 90, 2, 3.0)]
        K.street(b, P_, NUM, plots, y, width=7, W=(13, 21), D=(12, 14.5), H=(8, 16), ok=ok, miss=0.08, gap=(0.0, 2.5), paving=mul(PAVE, 0.94), build=city_house(0, 0.08), lift=0.5)
    for _ in range(260):
        x, z = rng.uniform(-420, 420), rng.uniform(-425, -48)
        if plots.take(x, z, 9, 9, 0):
            (K.green if rng.random() < 0.7 else K.cypress)(b, x, y(x, z), z, rng.uniform(11, 17))
    b.ao = {"reach": 24}
    return b, (2 * E, 2 * E), 110


# ============================================================ Andúnië
def andunie():
    """UT 'A Description of Númenor'; Akallabêth: Andúnië, the haven at the eastern end of its bay in the Andustar, beneath the cliffs: part of the town by the
    shore on the narrow shelf, and many houses climbing the steep slopes behind on terraces, a long stair between them; the house of the Lords of Andúnië
    above; once the chief haven, for the Elves of Eressëa came there in their ships. The bay opens west (+Z)."""
    b = B(9631)
    rng = b.rng
    E = 300.0
    WL = 2.0

    def raw(x, z):
        shelf = 7 + 1.5 * fbm(x, z, 40, 2, 3.0)
        cliff = 92 * smooth(-34, -130, z + 14 * math.sin(x / 70)) + 18 * smooth(-150, -280, z)
        cliff *= 1 - smooth(E - 150, E - 20, abs(x)) * (1 - 0.35 * smooth(-60, -200, z))
        cliff *= 1 - 0.6 * smooth(-200, -E + 10, z)
        y = shelf + cliff + 6 * fbm(x, z, 60, 3, 4.0) * smooth(-120, -160, z)
        return y + (WL - 7 - y) * smooth(20, 52, z)                            # the shore at z ~ 36
    ground = faded(raw, -E, E, -E, E, 60)
    field(b, -E, E, -E, E, 56, 56, ground, _paint(rock=(0.86, 0.76, 0.62), grass=(0.66, 0.78, 0.5), steep=0.62, sand=(0.78, 0.74, 0.64), wl=WL), jitter=0.15)
    _sea(b, E, 30, WL)
    y = lambda x, z: ground(x, z) + LIFT                                       # noqa: E731
    plots = Plots()
    obox(b, Frame(0, 0, 36, 0), -214, 214, -8, 6.4, -14, 12, WHITE, mul(TRIM, 0.9))
    P_ = [(-206 + 130 * math.sin(k / 8 * math.pi / 2), 44 + 205 * k / 8) for k in range(9)]
    mole(b, P_, 14, 6, -1)
    light_tower(b, *P_[-1], 8.5, 6, 46, NUM, base_r=17)
    P_ = [(206, 44), (200, 90), (176, 124)]
    mole(b, P_, 12, 6, 1)
    K.round_tower(b, *P_[-1], 8, 0, 26, NUM, roof=SLATES[0], n=10)
    swan_ship(b, 40, 0, 128, 0.2, 58, Elf(**ET.SEA), sail=True)
    swan_ship(b, -40, 0, 190, -0.3, 44, Elf(**ET.SEA), sail=True)
    ship(b, -70, 62, math.pi / 2, 50, False)
    ship(b, 100, 62, math.pi / 2, 44, False)
    ship(b, -110, 128, 0.5, 40, True)
    for x in (-150, 20, 160):
        K.crane(b, x, 6.4, 40, 0, 14)
        K.cargo(b, x - 14, 6.4, 38, 6, 5)
    # ---- the town on the shelf
    K.disc(b, 0, 7.7, 4, 22, PAVE, 16, WHITE)
    prism(b, circle(0, 4, 22, 16), 0, 7.6, WHITE, PAVE)
    K.fountain_(b, 0, 7.6, 4, 6, NUM, mat=WHITE)
    plots.add(0, 0, 44, 60, 0)
    K.dome(b, 58, 2, y(58, 2), 13, 15, NUM, n=12, col=COPPER)
    plots.add(58, 2, 36, 36, 0)
    K.hall(b, Frame(-60, y(-60, -2), -2, 0), 16, 32, 14, NUM, aisle=5, lantern=True)
    plots.add(-60, -2, 30, 42, 0)
    for z in (6,):
        K.street(b, [(-236, z), (236, z)], NUM, plots, y, width=6, W=(11, 16), D=(10, 12), H=(8, 13), miss=0.04, ok=lambda x, zz: abs(x) > 24, paving=PAVE, build=city_house(0, 0.12, 0.8), gap=(0, 1.5))
    # ---- houses climbing the cliff, each row on a terrace of its own with an arcade in its wall
    for row, zc in enumerate((-44, -66, -86, -106)):
        n = 26 - row
        for k in range(n):
            x = -228 + 456 * (k + 0.5) / n + row * 4
            if abs(x - 8) < 13:
                continue
            z = zc - 14 * math.sin(x / 70)
            if abs(x) > 236:
                continue
            yb = y(x, z) + 1.2
            w = 456 / n
            f = Frame(x, yb, z, 0.0)
            obox(b, f, -w / 2 - 0.2, w / 2 + 0.2, -26, 0, -8, 9.5, WHITE, mul(TRIM, 0.88 + 0.04 * (k % 2)))
            pane(b, lambda s, v, o, f=f: f(s, v, 9.5 + o), 0, -9.5, 5.0, 7.0, "round", 0.3, (0.2, 0.16, 0.12))
            obox(b, f, -w / 2, w / 2, 0, 1.2, 8.9, 9.5, WHITE, TRIM)
            if rng.random() < 0.86:
                r = rng.random()
                K.house(b, Frame(x, yb, z - 0.5, 0.0), w * rng.uniform(0.76, 0.96), 12, rng.uniform(8, 13), NUMC if r < 0.12 else NUM, every=0.9, wins=(True, False, True, True), base=-2)
            else:
                K.cypress(b, x, yb, z, 13)
    for k in range(34):                                                      # the great stair up the cliff
        z = -14 - k * 4.0
        x = 8 + 5 * math.sin(k * 0.35)
        obox(b, Frame(x, y(x, z), z, 0), -5, 5, -10, 1.8, -2.2, 2.2, WHITE, mul(TRIM, 1.0 if k % 2 else 0.94))
    # ---- the house of the Lords of Andúnië on the cliff-top
    ly = max(y(x, z) for x in (-60, 0, 70) for z in (-226, -190, -154)) + 1.0
    prism(b, [(-72, -240), (84, -240), (84, -150), (-72, -150)], ly - 30, ly, WHITE, mul(PAVE, 1.04))
    K.court_house(b, Frame(-20, ly, -204, 0), 66, 50, 17, NUM, wing=13, fountain=True)
    K.colonnade(b, Frame(-20, ly, -174, 0), 62, 12, 11, col=TRIM, r=1.2, deep=4)
    K.dome(b, 46, -206, ly, 15, 17, NUM, n=14, col=COPPER)
    K.round_tower(b, 66, -168, 9.5, ly, 62, NUM, roof=GC, roof_mat=SLATE, n=12, slits=5, top_h=30)
    for s in ((-72, -150, 84, -150), (84, -150, 84, -240), (-72, -240, -72, -150)):
        obox(b, Frame((s[0] + s[2]) / 2, ly, (s[1] + s[3]) / 2, 0), -abs(s[2] - s[0]) / 2 - 0.7, abs(s[2] - s[0]) / 2 + 0.7, 0, 2, -abs(s[3] - s[1]) / 2 - 0.7, abs(s[3] - s[1]) / 2 + 0.7, WHITE, TRIM)
    for x, z in ((-60, -162), (-40, -160), (20, -160), (40, -160)):
        K.cypress(b, x, ly, z, 14)
    for _ in range(90):                                                    # beeches and firs on the heights
        x, z = rng.uniform(-E + 15, E - 15), rng.uniform(-E + 15, -140)
        if -88 < x < 100 and -256 < z < -130:
            continue
        cone_ = rng.random() < 0.5
        tree(b, x, ground(x, z), z, rng.uniform(16, 24), rng.uniform(5, 7), rng.choice(PINES if cone_ else GREENS), kind="cone" if cone_ else "round")
    painted_gold(b)
    b.ao = {"reach": 20}
    return b, (2 * E, 2 * E), 120


# ============================================================ Eldalondë
def eldalonde():
    """UT 'A Description of Númenor': Eldalondë the Green Haven, at the mouth of the Nunduinë in the great western bight, in Nísimaldar, the
    land of the Fragrant Trees the Eldar gave, the only place in Númenor where the golden mallorn grew; most beautiful of all the havens of Númenor, the Elves' white
    ships came there. Quays and a pair of lights at the river's mouth, green-roofed white houses along both banks among golden and flowering trees, little
    bridges, a guest-hall of the Eldar with its slender tower. The sea is west (+Z)."""
    b = B(9641)
    rng = b.rng
    E = 260.0
    WL = 2.0
    rx = lambda z: -28 + 0.41 * z + 5 * math.sin(z / 45)                              # noqa: E731   (the map's Nunduinë, in the piece's own metres)

    def raw(x, z):
        y = 6 + 12 * smooth(0, -200, z) + 1.5 * fbm(x, z, 40, 2, 2.0)
        y = y + (WL - 6 - y) * smooth(10, 40, z)
        return y + (WL - 3 - y) * (1 - smooth(9, 13, abs(x - rx(z))))
    ground = faded(raw, -E, E, -E, E, 28)
    field(b, -E, E, -E, E, 52, 52, ground, _paint(grass=(0.62, 0.8, 0.46), steep=0.0, sand=(0.8, 0.76, 0.64), wl=-9), jitter=0.0)
    _sea(b, E, 18, WL)
    y = lambda x, z: ground(x, z) + LIFT                                       # noqa: E731
    zs = list(range(-int(E), 31, 15))
    b.face([(rx(z) - 11, WL + 0.2, z) for z in zs] + [(rx(z) + 11, WL + 0.2, z) for z in zs[::-1]], PAINT, (0.2, 0.4, 0.46), d=(0, 1, 0))
    GS = Style(**{**_ST, "roofs": [(0.5, 0.68, 0.5), (0.42, 0.6, 0.46), (0.6, 0.74, 0.56)], "pitch": (36, 44), "hip": 0.6})
    EK = Elf(wall_col=(0.97, 0.94, 0.87), roof_col=(0.2, 0.36, 0.25), terrace_col=(0.84, 0.8, 0.72))
    plots = Plots()
    for s in (-1, 1):
        for z0, z1 in zip(range(-150, 20, 15), range(-135, 35, 15)):             # the river's embankments
            p, q = (rx(z0) + s * 13, z0), (rx(z1) + s * 13, z1)
            L = math.hypot(q[0] - p[0], q[1] - p[1]) / 2
            obox(b, Frame((p[0] + q[0]) / 2, 0, (p[1] + q[1]) / 2, math.atan2(q[0] - p[0], q[1] - p[1])), -2.5, 2.5, -4, max(y(p[0] + s * 6, z0), y(q[0] + s * 6, z1)) + 0.5, -L - 0.3, L + 0.3, WHITE, TRIM)
        qa, qb = sorted((rx(26) + s * 13, s * 170))
        obox(b, Frame((qa + qb) / 2, 0, 26, 0), -(qb - qa) / 2, (qb - qa) / 2, -6, 5.6, -10, 8, WHITE, mul(TRIM, 0.92))
        P_ = [(s * 164, 28), (s * 170, 70), (s * 150, 112), (s * 112, 138)]
        mole(b, P_, 10, 5, 0)
        light_tower(b, *P_[-1], 5.6, 5, 34, GS, roof=GC, base_r=11)
        for x in (s * 60, s * 118):
            K.cargo(b, x, 5.6, 28, 5, 4)
        plots.add(s * 92, 22, 160, 22, 0)
    for z in range(-240, 30, 12):
        plots.add(rx(z), z, 34, 13, 0)
    swan_ship(b, -62, 0, 84, 0.1, 50, EK, sail=False)
    swan_ship(b, 62, 0, 116, -0.3, 56, EK, sail=True)
    swan_ship(b, 10, 0, 206, 0.15, 60, EK, sail=True)
    ship(b, 104, 46, math.pi / 2, 40, False, stripe=(0.3, 0.42, 0.2))
    for zb in (-24, -104, -176):                                             # bridges
        n = 7
        for k in range(n):
            u0, u1 = -20 + 40 * k / n, -20 + 40 * (k + 1) / n
            h0, h1 = (y(rx(zb) - 20, zb) + 5.0 * math.sin(math.pi * k_ / n) for k_ in (k, k + 1))
            b.face([(rx(zb) + u0, h0, zb - 4), (rx(zb) + u1, h1, zb - 4), (rx(zb) + u1, h1, zb + 4), (rx(zb) + u0, h0, zb + 4)], WHITE, PAVE, d=(0, 1, 0))
            for s in (-1, 1):
                b.face([(rx(zb) + u0, h0 - 1.6, zb + s * 4), (rx(zb) + u1, h1 - 1.6, zb + s * 4), (rx(zb) + u1, h1 + 1.3, zb + s * 4), (rx(zb) + u0, h0 + 1.3, zb + s * 4)], WHITE, TRIM, d=(0, 0, s))
                b.face([(rx(zb) + u0, h0 - 1.6, zb + s * 3.8), (rx(zb) + u1, h1 - 1.6, zb + s * 3.8), (rx(zb) + u1, h1 + 1.3, zb + s * 3.8), (rx(zb) + u0, h0 + 1.3, zb + s * 3.8)], WHITE, mul(TRIM, 0.9), d=(0, 0, -s))
    # ---- the guest-hall of the Eldar, the haven-master's house, a pillared round hall
    K.disc(b, 36, y(36, -56) + 0.8, -56, 22, PAVE, 18, WHITE)
    K.fountain_(b, 36, y(36, -56) + 0.8, -56, 5.5, GS, mat=WHITE)
    plots.add(36, -56, 46, 46, 0)
    F.elf_hall(b, Frame(36, y(36, -108), -110, 0), 24, 46, 16, EK, rise=26)
    plots.add(36, -110, 34, 54, 0)
    F.elf_tower(b, -4, -96, y(-4, -96), 6, 60, EK, spire=30)
    plots.add(-4, -96, 18, 18, 0)
    K.court_house(b, Frame(112, y(112, -56), -56, 0), 44, 38, 13, GS, wing=11, fountain=True)
    plots.add(112, -56, 50, 44, 0)
    F.elf_rotunda(b, 150, -108, y(150, -108), 13, 14, EK, n=12)
    plots.add(150, -108, 36, 36, 0)
    ok = lambda x, z: abs(x) < 215 and -190 < z < 12 and abs(x - rx(z)) > 24         # noqa: E731
    for s in (-1, 1):
        for P_ in ([(rx(z) + s * 21, z) for z in range(-190, 10, 20)], [(rx(8) + s * 24, 8), (s * 200, 6)], [(rx(-34) + s * 24, -34), (s * 206, -30)], [(rx(-88) + s * 24, -88), (s * 206, -78)],
                   [(rx(-146) + s * 24, -146), (s * 200, -136)], [(s * 176, 4), (s * 180, -140)]):
            K.pave(b, P_, 5.5, y, PAVE, WHITE, lift=0.55, step=10)
            K.street(b, P_, GS, plots, y, width=6, W=(11, 16), D=(10, 12.5), H=(7, 11), ok=ok, miss=0.12, gap=(2.5, 8), paving=None, every=0.9)
    # ---- the Fragrant Trees: golden mallorns and flowering trees all about
    k = 0
    for _ in range(400):
        x, z = rng.uniform(-E + 22, E - 22), rng.uniform(-E + 22, 0)
        if k < 22 and abs(x - rx(z)) > 28 and plots.take(x, z, 20, 20, 0):
            mallorn(b, x, ground(x, z), z, rng.uniform(34, 50), rng, flets=(), stair=False)
            k += 1
    BL = [(0.85, 0.5, 0.6), (0.92, 0.84, 0.7), (0.8, 0.7, 0.2), (0.75, 0.34, 0.48)]
    k = 0
    for _ in range(900):
        x, z = rng.uniform(-E + 12, E - 12), rng.uniform(-E + 12, 8)
        if k < 90 and abs(x - rx(z)) > 19 and plots.take(x, z, 8, 8, 0):
            tree(b, x, ground(x, z), z, rng.uniform(9, 14), rng.uniform(3.8, 5.6), rng.choice(BL + GREENS))
            k += 1
    painted_gold(b)
    b.ao = {"reach": 18}
    return b, (2 * E, 2 * E), 60


# ============================================================ Nindamos
def nindamos():
    """UT 'A Description of Númenor': Nindamos, the largest of the fishing villages on the southern shores, among the marshes and reed flats where the slow Siril met
    the sea. Whitewashed houses under thatch on low mounds among pools and reeds, joined by boardwalks; a longhouse; jetties with fishing boats, nets drying on
    racks, boats drawn up on the strand. The sea is south (+Z)."""
    b = B(9661)
    rng = b.rng
    E = 250.0
    WL = 2.0
    TH = Style(walls=[(1.0, 0.96, 0.86), (0.96, 0.88, 0.74), (0.9, 0.84, 0.74)], roof_mat=THATCH, roofs=[(0.92, 0.76, 0.48), (0.8, 0.64, 0.42), (0.72, 0.58, 0.4)], win="square", pitch=(44, 50), hip=0.45,
               chimney=0.8, dormer=0.1, storey=4.8, win_w=1.6, win_h=2.0, gap=4.2, door=(0.12, 0.26, 0.36), front=0.3)

    def raw(x, z):
        y = 3.6 + 1.4 * fbm(x, z, 35, 3, 2.0) + 2.5 * smooth(0, -220, z)
        y -= 2.8 * smooth(0.1, 0.26, fbm(x, z, 30, 2, 9.0)) * smooth(40, -20, z)
        return y + (WL - 4 - y) * smooth(30, 70, z)
    ground = faded(raw, -E, E, -E, E, 26)

    def paint(x, z, y, n):
        v = 0.9 + 0.12 * fbm(x, z, 20, 3, 4.0)
        if y < WL + 0.7:
            return PAINT, mul((0.16, 0.34, 0.42), v)                         # pools
        if fbm(x, z, 24, 2, 5.0) > 0.12 or z > 26:
            return PAINT, mul((0.36, 0.31, 0.1), v)                        # reeds
        return PAINT, mul(GRASS, v)
    field(b, -E, E, -E, E, 50, 50, ground, paint)
    _sea(b, E, 50, WL)
    y = lambda x, z: ground(x, z) + LIFT                                       # noqa: E731
    DECK = WL + 3.6
    PL = (0.5, 0.37, 0.22)
    plots = Plots()

    def walk(pts, w=4.0):
        for (ax, az), (bx, bz) in zip(pts[:-1], pts[1:]):
            L = math.hypot(bx - ax, bz - az)
            f = Frame((ax + bx) / 2, 0, (az + bz) / 2, math.atan2(bx - ax, bz - az))
            hh = max(DECK, y(ax, az) + 0.6, y(bx, bz) + 0.6)
            n = max(1, int(L / 5))
            for i in range(n):
                obox(b, f, -w / 2, w / 2, hh - 0.6, hh, -L / 2 + L * i / n + 0.15, -L / 2 + L * (i + 1) / n - 0.15, PAINT, mul(PL, rng.uniform(0.86, 1.1)))
                if i % 2 == 0:
                    for s in (-1, 1):
                        obox(b, f, s * w / 2 - 0.35, s * w / 2 + 0.35, -4, hh + 1.2, -L / 2 + L * i / n, -L / 2 + L * i / n + 0.7, PAINT, mul(PL, 0.7))
            plots.add((ax + bx) / 2, (az + bz) / 2, w + 1.5, L, math.atan2(bx - ax, bz - az))
    walk([(-134, 30), (-120, 30), (-40, 28), (40, 30), (120, 28), (200, 24)], 6)       # the strand's long boardwalk
    walk([(-120, 28), (-112, -30), (-124, -92), (-116, -150)])
    walk([(-6, 28), (2, -36), (-8, -96), (4, -160)], 5)
    walk([(118, 28), (110, -34), (122, -96), (112, -150)])
    walk([(-112, -32), (-56, -38), (2, -34), (56, -38), (110, -34)])
    walk([(-124, -94), (-64, -98), (-8, -96), (56, -92), (122, -96)])
    for k in range(6):                                                      # jetties and their boats
        x = -118 + 63 * k
        walk([(x, 30), (x, 98)], 4)
        for s in (-1, 1):
            K.tall_ship(b, x + s * 8, 0.6, 78 + 8 * s, 0.05 * s, rng.uniform(17, 22), masts=1, furled=(k + s) % 3 > 0, hull=rng.choice([(0.12, 0.26, 0.36), (0.5, 0.36, 0.2), (0.5, 0.12, 0.08)]), sail=(0.8, 0.5, 0.3) if k % 2 else SAIL)
    for k in range(3):
        K.tall_ship(b, -120 + 130 * k, 0.6, 150 + 20 * (k % 2), 0.4 - 0.4 * k, 24, masts=1, hull=(0.5, 0.36, 0.2), sail=(0.8, 0.5, 0.3) if k == 1 else SAIL)

    def mound(x, z, w, d, yaw):
        yy = max(y(x, z), WL + 2.6) + 0.5
        f = Frame(x, 0, z, yaw)
        q0 = [f(s * (w / 2 + 6), WL - 1.0, t * (d / 2 + 6)) for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        q1 = [f(s * (w / 2 + 1.6), yy, t * (d / 2 + 1.6)) for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        for i in range(4):
            j = (i + 1) % 4
            b.face([q0[i], q0[j], q1[j], q1[i]], PAINT, mul(GRASS, 0.95), away=f(0, WL - 3, 0))
        b.face(q1, PAINT, (0.42, 0.34, 0.17), d=(0, 1, 0))
        return yy
    yy = mound(34, -64, 20, 34, 0.1)                                          # the longhouse
    plots.add(34, -64, 26, 42, 0.1)
    K.house(b, Frame(34, yy, -64, 0.1 + math.pi / 2), 34, 15, 8, TH, every=1.0, hipped=True, chim=True)
    k = 0
    for P_ in ([(-134, 14), (200, 14)], [(-112, 20), (-122, -150)], [(0, 20), (0, -160)], [(116, 20), (116, -150)], [(-110, -36), (110, -36)], [(-120, -96), (120, -96)]):
        (ax, az), (bx, bz) = P_
        L = math.hypot(bx - ax, bz - az)
        tx, tz = (bx - ax) / L, (bz - az) / L
        for sg in (-1, 1):
            if sg < 0 and az == 14:
                continue
            s = rng.uniform(4, 12)
            while s < L:
                x, z = ax + tx * s + tz * sg * 14, az + tz * s - tx * sg * 14
                s += rng.uniform(15, 22)
                w, d = rng.uniform(10, 14), rng.uniform(8.5, 10.5)
                yaw = math.atan2(-tz * sg, tx * sg) + rng.uniform(-0.12, 0.12)
                if not (-190 < z < 16 and -138 + 0.1 * z < x < 205) or not plots.take(x, z, w + 4, d + 4, yaw):
                    continue
                K.house(b, Frame(x, mound(x, z, w, d, yaw), z, yaw), w, d, rng.uniform(4.6, 7), TH, every=0.9)
                k += 1
    for i in range(14):                                                      # nets drying on racks along the strand
        x, z = -132 + i * 25, 40 + 3 * (i % 2)
        yy = max(y(x, z), WL + 1)
        for s in (-1, 0, 1):
            beam(b, (x + s * 6, yy - 1, z), (x + s * 6, yy + 5.5, z), 0.3, PAINT, (0.36, 0.26, 0.16))
        beam(b, (x - 7, yy + 5.4, z), (x + 7, yy + 5.4, z), 0.22, PAINT, (0.36, 0.26, 0.16))
        for s in (-1, 1):
            c = ((0.12, 0.3, 0.3), (0.42, 0.34, 0.2), (0.4, 0.16, 0.08))[(i + (s > 0)) % 3]
            for e in (-1, 1):
                b.face([(x + s * 0.4, yy + 5.4, z), (x + s * 5.6, yy + 5.4, z), (x + s * 5.2, yy + 1.2, z + 1.4), (x + s * 1.2, yy + 1.6, z + 1.2)], PAINT, mul(c, 1.0 if e > 0 else 0.7), d=(0, 0, e))
    for _ in range(150):                                                     # reeds in clumps, willows inland
        x, z = rng.uniform(-E + 12, E - 12), rng.uniform(-E + 12, 34)
        if plots.free(x, z, 6, 6, 0) and ground(x, z) < WL + 2.4:
            for j in range(3):
                q = (x + rng.uniform(-3, 3), z + rng.uniform(-3, 3))
                cone(b, q[0], q[1], 1.0, WL - 0.5, WL + rng.uniform(4, 6.5), 4, PAINT, mul((0.44, 0.42, 0.12), rng.uniform(0.85, 1.15)))
        elif z < -90 and rng.random() < 0.5 and plots.take(x, z, 9, 9, 0):
            tree(b, x, ground(x, z), z, rng.uniform(9, 13), rng.uniform(4, 5.5), rng.choice(GREENS), kind="tall")
    b.ao = {"reach": 14}
    return b, (2 * E, 2 * E), 20


# ============================================================ Vinyalondë
def vinyalonde():
    """UT 'Aldarion and Erendis'; 'The History of Galadriel and Celeborn', App. D: Vinyalondë, the haven Aldarion and the Venturers made at the mouth
    of the Gwathló, between great forests, to get timber for their ships; often wrecked by storm-floods and by the hostile men of the coasts, and
    walled against them; later Lond Daer. A stone quay on the river with ships at its jetties, a shipyard of slipways with hulls on the stocks, the great wood-stores,
    a fort with its keep, a street of houses and a guild-hall, a palisade and ditch round the landward side, stumps where the forest has been felled and
    the forest beyond. The river runs along +Z on the east (x > 56)."""
    b = B(9721)
    rng = b.rng
    E = 300.0
    WL = 2.0
    ST = Style(wall_mat=STONE, walls=[(1.0, 0.94, 0.84), (0.92, 0.85, 0.74), (1.0, 0.97, 0.9)], roofs=SLATES + [(0.66, 0.48, 0.38)], trim=(1.0, 0.95, 0.86), pitch=(38, 46), hip=0.3, chimney=0.6, dormer=0.3)
    WOOD = (0.5, 0.36, 0.21)

    def raw(x, z):
        y = 6 + 1.2 * fbm(x, z, 60, 3, 2.0)
        return y + (WL - 6 - y) * smooth(38, 70, x)
    ground = faded(raw, -E, E, -E, E, 30)
    y = lambda x, z: ground(x, z) + LIFT                                       # noqa: E731
    pal_r = lambda a: 228 + 10 * math.sin(3 * a + 1.0)                           # noqa: E731

    def paint(x, z, yy, n):
        v = 0.9 + 0.14 * fbm(x, z, 25, 3, 6.0)
        if yy < WL + 1.2:
            return PAINT, mul((0.46, 0.4, 0.27), v)
        if math.hypot(x - 50, z) < pal_r(math.atan2(z, x - 50)) - 8 and x < 46:   # trodden, chip-strewn
            return PAINT, mul((0.46, 0.37, 0.2), v) if fbm(x, z, 60, 2, 3.0) > -0.12 else mul(GRASS, v)
        return PAINT, mul(GRASS, v)
    field(b, -E, E, -E, E, 48, 48, ground, paint)
    b.face([(56, WL, -E), (E, WL, -E), (E, WL, E), (56, WL, E)], PAINT, (0.2, 0.36, 0.4), d=(0, 1, 0))
    plots = Plots()
    # ---- the quay, its jetties, cranes and ships
    for z0, z1 in ((-262, 4), (142, 210)):
        obox(b, Frame(46, 0, (z0 + z1) / 2, 0), -12, 13, -6, 6.4, -(z1 - z0) / 2, (z1 - z0) / 2, STONE, mul(ST.trim, 0.92))
    for z in (-176, -84, 176):
        obox(b, Frame(86, 0, z, 0), -28, 28, 4.6, 5.4, -4.5, 4.5, PAINT, WOOD, bottom=True)
        for x in range(62, 114, 10):
            for s in (-1, 1):
                obox(b, Frame(x, 0, z + s * 4.3, 0), -0.7, 0.7, -5, 7, -0.7, 0.7, PAINT, mul(WOOD, 0.75))
        K.cargo(b, 78, 5.4, z, 5, 3)
    for z in (-220, -130, -30):
        K.crane(b, 50, 6.4, z, math.pi / 2, 16)
        K.cargo(b, 44, 6.4, z + 16, 7, 5)
    for x, z, L, sl in ((112, -146, 78, False), (110, -52, 66, True), (106, 120, 56, True)):
        K.tall_ship(b, x, 3.2, z, 0.03, L, hull=HULL, sail=SAIL, stripe=BLUE, masts=2, furled=not sl)
    # ---- the shipyard
    for k in range(3):
        z = 26 + 42 * k
        b.face([(-60, y(-60, z) + 0.6, z - 13), (30, y(20, z) + 0.6, z - 13), (74, 0.6, z - 13), (74, 0.6, z + 13), (30, y(20, z) + 0.6, z + 13), (-60, y(-60, z) + 0.6, z + 13)][:2] +
               [(30, y(20, z) + 0.6, z + 13), (-60, y(-60, z) + 0.6, z + 13)], PAINT, (0.36, 0.27, 0.17), d=(0, 1, 0))
        b.face([(30, y(20, z) + 0.6, z - 13), (78, 0.4, z - 13), (78, 0.4, z + 13), (30, y(20, z) + 0.6, z + 13)], PAINT, (0.33, 0.25, 0.16), d=(0, 1, 0))
        for x in range(-56, 34, 8):
            obox(b, Frame(x, y(x, z) + 0.5, z, 0), -0.6, 0.6, 0, 0.9, -13, 13, PAINT, (0.46, 0.34, 0.2))
        plots.add(0, z, 124, 34, 0)
        n0 = len(b.V) if hasattr(b, "V") else None                            # noqa: F841
        _stocks_x(b, -8, z, (62, 66, 54)[k], y(-8, z) + 1.6, done=k == 1)
        shed(b, -92, y(-92, z), z, math.pi / 2, 26, 44, 12, ST)
        plots.add(-92, z, 50, 32, 0)
    # ---- the wood-stores
    for i in range(3):
        for j in range(8):
            x, z = -178 + 24 * i, -66 + 24 * j
            if math.hypot(x - 50, z) < 214 and plots.take(x, z, 21, 12, 0):
                timber(b, x, y(x, z) - 0.4, z, rng.choice((3, 4, 5)), 9.5)
    # ---- the fort by the river, its keep and hall
    FX, FZ = -18, -212
    q = [(FX - 52, FZ - 40), (FX - 52, FZ + 40), (FX + 50, FZ + 40), (FX + 50, FZ - 40)]
    K.wall_loop(b, q, y, 13, 5, ST, closed=True, tower_r=8.5, tower_h=24, roof=SLATES, alt=False, ext=0.4, merlon=6, skip=(1,), slits=20)
    for s in (-1, 1):
        K.wall_run(b, *(((FX - 52, FZ + 40), (FX - 12, FZ + 40)) if s < 0 else ((FX + 12, FZ + 40), (FX + 50, FZ + 40))), y(FX, FZ + 40), y(FX, FZ + 40) + 13, 5, ST, merlon=6)
    K.gatehouse(b, Frame(FX, y(FX, FZ + 40), FZ + 40, 0), 36, 19, ST, depth=13, tower_r=7.5, roof=SLATES[0], arch_w=9, drapes=BLUE)
    prism(b, circle(FX + 18, FZ - 12, 17, 12), 0, y(FX, FZ) + 4, STONE, ST.trim)
    t = K.round_tower(b, FX + 18, FZ - 12, 12, y(FX, FZ) + 4, 44, ST, roof=SLATES[1], n=12, slits=5, top_h=24)
    K.banner(b, FX + 18, t - 1, FZ - 12, 9, BLUE, 11, 5)
    K.house(b, Frame(FX - 28, y(FX, FZ), FZ - 8, math.pi / 2), 40, 16, 12, ST, hipped=True)
    plots.add(FX, FZ, 124, 104, 0)
    # ---- the street from the fort's gate, houses either side, the Venturers' guild-hall
    plots.add(-18, -90, 11, 170, 0)
    K.hall(b, Frame(8, y(8, -58), -58, -math.pi / 2), 17, 32, 13, ST, aisle=5, lantern=True)
    plots.add(8, -58, 40, 30, 0)
    ok = lambda x, z: math.hypot(x - 50, z) < 206 and x < 26 and z > -168         # noqa: E731
    for P_ in ([(-18, -166), (-18, -4)], [(-22, -134), (-150, -120)], [(-22, -84), (-160, -76)], [(-84, -166), (-88, -40)]):
        K.street(b, P_, ST, plots, y, width=8, W=(11, 16), D=(10, 12.5), H=(7, 11), ok=ok, miss=0.08, gap=(0.5, 4), paving=(0.58, 0.46, 0.3), every=0.9)
    K.street(b, [(28, -166), (28, -4)], ST, plots, y, width=6, W=(12, 17), D=(10, 12), H=(8, 12), sides=(1, -1), ok=lambda x, z: x < 24, miss=0.1, paving=None, every=0.9)
    # ---- the palisade, its ditch and gate; stumps of the felled forest, the forest beyond
    A = [math.pi / 2 + math.pi * k / 40 for k in range(41)]
    ribbon(b, [(50 + (pal_r(a) + 10) * math.cos(a), (pal_r(a) + 10) * math.sin(a)) for a in A], 8, ground, PAINT, (0.3, 0.24, 0.12), lift=0.3, step=8)
    n = 200
    for k in range(n + 1):
        a = math.pi / 2 + math.pi * k / n
        if abs(a - math.pi) < 0.05:
            continue
        x, z = 50 + pal_r(a) * math.cos(a), pal_r(a) * math.sin(a)
        f = Frame(x, y(x, z), z, math.atan2(math.cos(a), math.sin(a)))
        w, h = 1.75, 9 + 0.8 * math.sin(k * 2.4)
        obox(b, f, -w, w, -3, h, -0.7, 0.7, PAINT, mul((0.4, 0.27, 0.16), 0.88 + 0.2 * (k % 3) / 2), top=False)
        for s in (-1, 1):
            b.face([f(-w, h, s * 0.7), f(w, h, s * 0.7), f(0, h + 2.2, 0)], PAINT, (0.52, 0.38, 0.23), d=f(0, 0.3, s) - f(0, 0, 0))
    for s in (-1, 1):
        a = math.pi + s * 0.055
        x, z = 50 + pal_r(a) * math.cos(a), pal_r(a) * math.sin(a)
        K.square_tower(b, Frame(x, y(x, z), z, 0), 9, 17, ST, rc=SLATES[0])
    for a in (0.6 * math.pi, 0.75 * math.pi, 1.25 * math.pi, 1.4 * math.pi):
        x, z = 50 + (pal_r(a) - 6) * math.cos(a), (pal_r(a) - 6) * math.sin(a)
        K.square_tower(b, Frame(x, y(x, z), z, -a), 8, 14, ST, rc=SLATES[1])
    for _ in range(190):
        x, z = rng.uniform(-E + 10, 40), rng.uniform(-E + 10, E - 10)
        d = math.hypot(x - 50, z) - pal_r(math.atan2(z, x - 50) % math.tau)
        if d < 18:
            continue
        if d < 52 or rng.random() < 0.25:
            cyl(b, x, z, 1.5, ground(x, z) - 1, ground(x, z) + 2.2, 6, PAINT, (0.6, 0.46, 0.28))
        else:
            tree(b, x, ground(x, z), z, rng.uniform(13, 20), rng.uniform(4.5, 7), rng.choice(OAKS + PINES), kind=rng.choice(["round", "round", "cone"]))
    b.ao = {"reach": 18}
    return b, (2 * E, 2 * E), 45


def _stocks_x(b, x, z, L, y, done):
    """on_stocks() turned to lie along +X."""
    if done:
        K.tall_ship(b, x, y + 1.2, z, math.pi / 2, L, hull=HULL, masts=2, furled=True)
    else:
        beam(b, (x - L / 2, y, z), (x + L / 2, y + 0.6, z), 0.9, PAINT, (0.34, 0.24, 0.14))
        for j in range(9):
            u = x - L * 0.42 + L * 0.84 * j / 8
            hw = L * 0.13 * math.sin(math.pi * (j + 0.7) / 9.4)
            for s in (-1, 1):
                beam(b, (u, y, z), (u, y + L * 0.07, z + s * hw), 0.55, PAINT, (0.5, 0.36, 0.2))
                beam(b, (u, y + L * 0.07, z + s * hw), (u, y + L * 0.19, z + s * hw * 1.12), 0.55, PAINT, (0.5, 0.36, 0.2))
    for s in (-1, 1):
        for w in (-0.25, 0.05, 0.3):
            beam(b, (x + w * L, y - 2, z + s * L * 0.2), (x + w * L, y + L * 0.12, z + s * L * 0.12), 0.4, PAINT, (0.42, 0.3, 0.18))


# ============================================================ Ost-in-Edhil
def ost_in_edhil():
    """Silm 'Of the Rings of Power'; UT 'The History of Galadriel and Celeborn'; FR II-3, II-4: Ost-in-Edhil, the city of the Elven-smiths of Eregion (Hollin), begun about SA 750 near
    the Sirannon below the West-gate of Moria, with which it was joined by a highroad; there the Gwaith-i-Mírdain under Celebrimbor forged the Rings of Power. A walled
    city of pale stone on a low rise: on its crown the House of the Mírdain, a long hall with a high tower and the forges' chimneys glowing, a domed hall and a fountain-court;
    garden streets of turreted houses ringed about it; holly all about. The road's gate faces east (+Z)."""
    b = B(9751)
    rng = b.rng
    EK = Elf(wall_col=(0.96, 0.92, 0.84), roof_col=(0.19, 0.3, 0.29), terrace_col=(0.82, 0.78, 0.7))
    WS = Style(walls=[EK.wall_col], roofs=[(0.4, 0.55, 0.53)], trim=(1.0, 0.96, 0.88))
    E = 300.0
    RX, RZ = 194.0, 168.0

    def raw(x, z):
        r = math.hypot(x / RX, z / RZ)
        return 20 * (1 - smooth(0.36, 0.44, r)) + 7 * (1 - smooth(0.98, 1.25, r)) + 1.2 * fbm(x, z, 50, 3, 2.0) * smooth(0.9, 1.2, r)
    ground = faded(raw, -E, E, -E, E, 30)

    def paint(x, z, y, n):
        if n.y < 0.75 and math.hypot(x / RX, z / RZ) < 0.6:
            return WHITE, mul(EK.terrace_col, 0.95)
        return GRASSP, mul((0.64, 0.78, 0.5), 0.9 + 0.14 * fbm(x, z, 30, 3, 4.0))
    y = lambda x, z: ground(x, z) + LIFT                                       # noqa: E731
    at = lambda t, a: (RX * t * math.sin(a), RZ * t * math.cos(a))                # noqa: E731
    field(b, -E, E, -E, E, 40, 40, ground, paint, keep=lambda x, z: math.hypot(x / RX, z / RZ) > 1.12)
    K.terraces(b, at, ground, [0.0, 0.2, 0.36, 0.40, 0.44, 0.6, 0.8, 0.98, 1.08, 1.17, 1.26], 48,
               lambda x, z, yy, n, t: (WHITE, mul(EK.terrace_col, 0.95)) if 0.36 < t < 0.44 else paint(x, z, yy, n))
    rr = lambda x, z: math.hypot(x / RX, z / RZ)                                # noqa: E731
    # ---- the wall, slender towers along it, the gates
    n = 28
    P_ = [at(1.0, math.tau * (i + 0.5) / n) for i in range(n)]
    K.wall_loop(b, P_, y, 12, 4.5, WS, closed=True, tower_r=0, ext=0.5, merlon=6, skip=(n - 1, n // 2 - 1), slits=0)
    for i in range(1, n, 3):
        if i not in (n - 1, 0, n // 2 - 1, n // 2):
            F.elf_tower(b, *P_[i], y(*P_[i]), 5.2, 28, EK, spire=16)
    for g in (0.0, math.pi):
        x, z = at(1.0, g)
        for s in (-1, 1):
            F.elf_tower(b, x + s * 13, z, y(x, z), 6.4, 38, EK, spire=21)
        f = Frame(x, y(x, z), z, g)
        for s in (-1, 1):
            obox(b, f, *((7, 21) if s > 0 else (-21, -7)), -6, 14, -2.6, 2.6, WHITE, EK.wall_col)
        obox(b, f, -9, 9, 12.5, 17, -3.2, 3.2, WHITE, WS.trim, bottom=True)
    plots = Plots()
    for g in (0.0, math.pi / 2, math.pi, -math.pi / 2):
        p, q = at(0.98 if abs(math.sin(g)) < 0.5 else 0.9, g), at(0.45, g)
        K.pave(b, [p, q], 9, y, ET.PATH, WHITE, step=10)
        plots.add((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, 11, math.hypot(q[0] - p[0], q[1] - p[1]), g)
        yt, yb = y(*at(0.34, g)), y(*at(0.46, g))                                 # stairs up to the crown
        for k in range(9):
            c = at(0.375 + 0.0105 * k, g)
            obox(b, Frame(c[0], 0, c[1], g), -6, 6, yb - 4, yt - (yt - yb) * (k + 0.5) / 9, -1.1, 1.1, WHITE, mul(EK.terrace_col, 1.08 if k % 2 else 1.0))
    # ---- the crown: the House of the Mírdain, its tower, the forges, the domed hall about the fountain-court
    Y = y(0, 0)
    K.plate(b, [at(0.335, math.tau * i / 24) for i in range(24)], Y + 0.4, WHITE, ET.PATH, cells=26)
    F.elf_hall(b, Frame(-16, Y + 0.4, -14, 0), 26, 62, 19, EK, rise=29)
    F.elf_arcade(b, Frame(-16, 0, 22, 0), -13, 13, 4, Y + 0.4, 9, EK, depth=3)
    F.elf_tower(b, -44, -22, Y, 8, 78, EK, spire=38)
    for k in range(5):                                                       # the forges' chimneys, glowing
        x, z = 8 + 7 * (k % 2), -44 + 11 * k
        cyl(b, x, z, 2.3, Y - 1, Y + 24 + 3 * (k % 3), 8, WHITE, mul(EK.wall_col, 0.92), top=False)
        cyl(b, x, z, 2.8, Y + 23 + 3 * (k % 3), Y + 25 + 3 * (k % 3), 8, WHITE, WS.trim)
        prism(b, circle(x, z, 1.9, 8), Y + 25 + 3 * (k % 3), Y + 25.6 + 3 * (k % 3), PAINT, (1.0, 0.36, 0.06))
    K.house(b, Frame(11, Y, -22, math.pi / 2), 54, 10, 9, WS, base=-1, hipped=False, chim=False, dorm=False)     # the long forge under them
    F.elf_rotunda(b, 40, 8, Y + 0.4, 13, 16, EK, n=12)
    K.fountain_(b, 8, Y + 0.4, 34, 6.5, WS, mat=WHITE)
    for s in (-1, 1):
        ET.bed(b, 8 + s * 14, Y + 0.4, 34, 0, 7, 9)
        K.statue(b, s * 30, Y, 40, 12, 0, col=WS.trim, mat=WHITE)
    # ---- garden streets ringed about it
    ok = lambda x, z: 0.5 < rr(x, z) < 0.92                                      # noqa: E731
    for t in (0.6, 0.83):
        ET.lanes(b, EK, plots, [[at(t, math.tau * i / 40) for i in range(41)]], y, ok, width=6, W=(12, 17), D=(15, 19), H=(9, 13), gap=(3, 10), miss=0.12)
    ET.gardens(b, plots, 90, lambda: at(rng.uniform(0.48, 0.94), rng.uniform(0, math.tau)), y, ok=lambda x, z: 0.47 < rr(x, z) < 0.95, scale=0.8)
    HOLLY = [(0.1, 0.26, 0.1), (0.13, 0.3, 0.12), (0.09, 0.22, 0.09)]
    k = 0
    for _ in range(900):                                                     # the holly-trees of Hollin
        x, z = rng.uniform(-E + 14, E - 14), rng.uniform(-E + 14, E - 14)
        if k > 75 or rr(x, z) < 1.1 or abs(x) < 12 and z > 0 or not plots.take(x, z, 9, 9, 0):
            continue
        h, r = rng.uniform(10, 14), rng.uniform(4, 5.5)
        tree(b, x, ground(x, z), z, h, r, rng.choice(HOLLY))
        if k % 2 == 0:                                                        # their berries
            for _ in range(3):
                a = rng.uniform(0, math.tau)
                ico(b, (x + r * 0.9 * math.cos(a), ground(x, z) + h * rng.uniform(0.6, 0.85), z + r * 0.9 * math.sin(a)), 0.55, PAINT, (0.7, 0.05, 0.03), jitter=0)
        k += 1
    painted_gold(b)
    b.ao = {"reach": 20}
    return b, (2 * E, 2 * E), 110


# ============================================================ kits
def town_numenor():
    """A town of the Númenóreans (UT 'A Description of Númenor'): white houses under slate shoulder to shoulder along its streets, a paved square with its fountain, the
    hall and a tall tower, a ring lane inside a white wall with round towers and two gates (front +Z, back); gardens within, tilled strips outside."""
    b = B(9731)
    rng = b.rng
    E = 200.0
    ground = faded(_downs, -E, E, -E, E, 30)
    field(b, -E, E, -E, E, 30, 30, ground, _paint(grass=(0.7, 0.8, 0.52)))
    y = lambda x, z: ground(x, z) + LIFT                                       # noqa: E731
    gated_ring(b, lambda a: F.P(a, 134), 16, (0.0, math.pi), y, 9, 4, NUM, 6.5, 19, SLATES[:3], (34, 19, 7, 9), SLATES[0], 7, BLUE, 6, 8)
    plots = Plots()
    sy = max(ground(*F.P(math.tau * k / 12, 27)) for k in range(12)) + 0.4
    prism(b, circle(0, 0, 27, 18), sy - 5, sy + 0.6, WHITE, PAVE)
    plots.add(0, 0, 50, 50, 0)
    K.fountain_(b, 0, sy + 0.6, 6, 5, NUM, mat=WHITE)
    K.hall(b, Frame(-2, y(0, -44), -46, 0), 15, 30, 13, NUM, aisle=5, lantern=True)
    plots.add(-2, -46, 30, 40, 0)
    K.round_tower(b, 24, -24, 7, sy - 1, 46, NUM, roof=GC, roof_mat=SLATE, n=10, slits=4, top_h=24)
    plots.add(24, -24, 17, 17, 0)
    K.dome(b, -36, 22, y(-36, 22), 10, 11, NUM, n=12, col=COPPER)
    plots.add(-36, 22, 25, 25, 0)
    for P_ in ([(0, 128), (0, 27)], [(0, -66), (0, -128)], [(-116, 0), (-27, 0)], [(27, 0), (116, 0)]):
        K.pave(b, P_, 8, y, PAVE, WHITE, lift=0.55, step=10)
        plots.add((P_[0][0] + P_[1][0]) / 2, (P_[0][1] + P_[1][1]) / 2, 9 + abs(P_[0][0] - P_[1][0]), 9 + abs(P_[0][1] - P_[1][1]), 0)
    ok = lambda x, z: 32 < math.hypot(x, z) < 121                                # noqa: E731
    for r in (60, 100):
        K.street(b, K.arc(0, 0, r, 0.0, math.tau, 13), NUM, plots, y, width=6, W=(11, 16.5), D=(10, 13), H=(7.5, 13), ok=ok, miss=0.06, gap=(0, 3), paving=mul(PAVE, 0.95), build=city_house(0, 0.06, 0.8), lift=0.5)
    for _ in range(130):
        x, z = rng.uniform(-124, 124), rng.uniform(-124, 124)
        if 30 < math.hypot(x, z) < 124 and plots.take(x, z, 7, 7, 0):
            (K.green if rng.random() < 0.7 else K.cypress)(b, x, y(x, z), z, rng.uniform(8, 12))
    for (fx, fz, yaw, n) in ((-150, 150, 0.75, 4), (152, 148, -0.75, 4), (150, -150, 0.8, 4), (-152, -148, -0.8, 4)):
        _strips(b, rng, ground, fx, fz, yaw, n, 8, 36)
    for _ in range(26):
        x, z = rng.uniform(-E + 15, E - 15), rng.uniform(-E + 15, E - 15)
        if math.hypot(x, z) > 150 and abs(x) > 16 and min(math.hypot(x - fx, z - fz) for fx, fz in ((-150, 150), (152, 148), (150, -150), (-152, -148))) > 32:
            tree(b, x, ground(x, z), z, rng.uniform(12, 17), rng.uniform(5, 6.5), rng.choice(GREENS))
    for s in (-1, 1):
        ribbon(b, [(0, s * 142), (0, s * (E - 4))], 8, ground, PAINT, (0.56, 0.47, 0.33), step=8)
    b.ao = {"reach": 16}
    return b, (2 * E, 2 * E), 60


def village_numenor():
    """A village of the Númenóreans (UT 'A Description of Númenor': farms, orchards and flocks over the green land): white houses under slate along a winding lane and a side
    way, a green with a great tree and a well, a hall with a little tower, orchards in blossom, tilled strips banked with hedges."""
    b = B(9741)
    rng = b.rng
    E = 150.0
    ground = faded(_downs, -E, E, -E, E, 26)
    field(b, -E, E, -E, E, 26, 26, ground, _paint(grass=(0.72, 0.8, 0.52)))
    y = lambda x, z: ground(x, z) + LIFT                                       # noqa: E731
    lane = [(-146, 34), (-96, 22), (-50, 8), (-6, 2), (40, -6), (90, -18), (146, -10)]
    side_ = [(-6, -2), (-2, -46), (10, -96)]
    GX, GZ = 2.0, 34.0
    plots = Plots()
    plots.add(GX, GZ, 44, 40, 0)
    gy = ground(GX, GZ)
    tree(b, GX - 7, gy, GZ + 4, 24, 11, OAKS[1])
    cyl(b, GX + 11, GZ - 6, 2.6, gy - 1, gy + 1.8, 8, WHITE, TRIM)
    for s in (-1, 1):
        obox(b, Frame(GX + 11 + s * 2.2, gy, GZ - 6, 0), -0.3, 0.3, 1.6, 5.4, -0.3, 0.3, PAINT, (0.36, 0.26, 0.16))
    K.roof_gable(b, Frame(GX + 11, gy, GZ - 6, 0), 6, 4.4, 5.4, 40, SLATE, SLATES[0], WHITE, TRIM, 0.4)
    plots.add(-42, -44, 40, 26, 0.1)
    K.house(b, Frame(-46, y(-46, -44), -44, 0.1), 26, 14, 10, NUM, hipped=True, chim=True, dorm=True)
    K.round_tower(b, -25, -44, 4.6, y(-25, -44), 21, NUM, roof=GC, roof_mat=SLATE, n=8, slits=2, top_h=11)
    BL = [(0.88, 0.6, 0.68), (0.94, 0.86, 0.76), (0.85, 0.5, 0.58)]
    for ox, oz, yaw in ((62, 54, 0.2), (-92, -44, -0.15)):
        f = Frame(ox, 0, oz, yaw)
        plots.add(ox, oz, 44, 54, yaw)
        for i in range(4):
            for j in range(5):
                p = f(-15 + 10 * i, 0, -20 + 10 * j)
                tree(b, p.x, ground(p.x, p.z), p.z, rng.uniform(7, 9), rng.uniform(3.2, 4.2), rng.choice(BL + GREENS[:1]))
    for (fx, fz, yaw, n) in ((-100, 96, 0.3, 5), (96, 90, -0.25, 5), (96, -92, 0.1, 4), (-104, -104, -0.2, 4)):
        _strips(b, rng, ground, fx, fz, yaw, n, 8, 40)
        plots.add(fx, fz, 48, 48, yaw)
    for P_ in (lane, side_):
        K.street(b, P_, NUM, plots, y, width=6.5, W=(10, 15), D=(9, 11.5), H=(5.5, 9), ok=lambda x, z: math.hypot(x, z) < 128, miss=0.1, gap=(2, 9), paving=(0.56, 0.47, 0.33), every=0.9)
    for _ in range(60):
        x, z = rng.uniform(-E + 12, E - 12), rng.uniform(-E + 12, E - 12)
        if plots.take(x, z, 9, 9, 0):
            tree(b, x, ground(x, z), z, rng.uniform(9, 14), rng.uniform(4, 5.5), rng.choice(GREENS + OAKS))
    b.ao = {"reach": 14}
    return b, (2 * E, 2 * E), 25


# ============================================================ Ondosto
def ondosto():
    """UT 'A Description of Númenor', Index: Ondosto in southern Forostar, on the great road west to Andúnië, the town perhaps of the
    stone-quarries of the Forostar. A town of grey stone in its ring of walls on the moor's edge, the road running through from gate to gate; a
    square with its fountain, the masons' great hall and a tall square tower, two rings of houses shoulder to shoulder, a masons' yard by the
    quarry gate; beside it the quarry cut in stepped benches, a ramp for the carts, a timber derrick, blocks stacked by the road. Original design."""
    b = B(9671)
    rng = b.rng
    E = 280.0
    DEEP = [(0.36, 0.42, 0.52), (0.3, 0.35, 0.45), (0.44, 0.49, 0.57), (0.36, 0.37, 0.42)]
    GREY = [(0.8, 0.79, 0.75), (0.74, 0.73, 0.7), (0.86, 0.84, 0.79), (0.7, 0.68, 0.64)]
    S = Style(**{**_ST, "wall_mat": STONE, "walls": GREY, "trim": (0.9, 0.88, 0.83), "roofs": DEEP, "pitch": (36, 46), "hip": 0.4, "chimney": 0.6, "dormer": 0.25})
    QX, QZ = 172.0, -124.0
    QH, QD = 46.0, 44.0                                                     # the quarry's half-width (x) and half-depth (z)
    STEP, NB = 8.0, 3

    def shoulder(x, z):                                                     # the stony shoulder the quarry is cut in
        d = (abs((x - QX) / QH) ** 3 + abs((z - QZ) / QD) ** 3) ** (1 / 3)
        return 26 * smooth(2.3, 1.08, d + 0.1 * fbm(x, z, 40, 2, 5.0)) ** 1.3

    def raw(x, z):
        return 5 + 3 * fbm(x, z, 90, 3, 2.0) + 5 * smooth(-120, -260, z) + shoulder(x, z)   # (low: the map's moor shows)
    ground = faded(raw, -E, E, -E, E, 30)
    YQ = 5 + 26 + 1.0                                                        # the quarry's rim

    def in_q(x, z, m=0.0):
        return abs(x - QX) < QH + m and abs(z - QZ) < QD + m

    def paint(x, z, y, n):
        v = 0.9 + 0.12 * fbm(x, z, 25, 3, 4.0)
        if abs(x - QX) < QH + 8 and abs(z - QZ) < QD + 8:
            return STONE, mul((0.74, 0.72, 0.66), v)                         # trodden chips about the rim
        if n.y < 0.62:
            return STONE, mul((0.46, 0.44, 0.4), v)
        return GRASSP, mul((0.7, 0.76, 0.5), v)                           # moorland grass
    field(b, -E, E, -E, E, 50, 50, ground, paint, jitter=0.1, keep=lambda x, z: not in_q(x, z, -4))
    # --- the quarry: benches stepping down, pale fresh-cut faces, the floor
    face_c, bench_c = (0.5, 0.48, 0.43), (0.66, 0.63, 0.56)
    NQ = 18
    wob = [1 + 0.16 * fbm(60 * math.cos(math.tau * k / NQ), 60 * math.sin(math.tau * k / NQ), 40, 2, 8.0) + rng.uniform(-0.05, 0.05) for k in range(NQ)]

    def ring(m, add=0.0):                                                     # the quarry's uneven outline, drawn in by the share m
        out = []
        for k in range(NQ):
            a = math.tau * k / NQ
            c, s_ = math.cos(a), math.sin(a)
            r = (abs(c) ** 3 + abs(s_) ** 3) ** (-1 / 3) * wob[k]
            out.append((QX + c * (QH * r * m + add), QZ + s_ * (QD * r * m + add)))
        return out
    LV = [YQ + 0.5] + [YQ - STEP * (k + 1) for k in range(NB)]
    MS = [1.0, 0.8, 0.6, 0.4]
    for k in range(NB):
        A = ring(MS[k])
        C = ring(MS[k + 1]) if k < NB - 1 else None
        for q in range(NQ):
            r = (q + 1) % NQ
            shade = 0.8 + 0.2 * math.sin(math.tau * q / NQ + 0.8)
            b.face([(A[q][0], LV[k + 1], A[q][1]), (A[r][0], LV[k + 1], A[r][1]), (A[r][0], LV[k], A[r][1]), (A[q][0], LV[k], A[q][1])], STONE,
                   mul(face_c, shade * rng.uniform(0.92, 1.08)), to=(QX, LV[k], QZ))
            if C:
                b.face([(A[q][0], LV[k + 1], A[q][1]), (A[r][0], LV[k + 1], A[r][1]), (C[r][0], LV[k + 1], C[r][1]), (C[q][0], LV[k + 1], C[q][1])], STONE,
                       mul(bench_c, rng.uniform(0.94, 1.06)), d=(0, 1, 0))
        if not C:
            b.face([(x, LV[k + 1], z) for x, z in A], STONE, mul(bench_c, 0.95), d=(0, 1, 0))
        for q in range(4):                                                     # the carts' ramp, down along each bench's face in turn
            i0 = (3 + 5 * k + q) % NQ
            i1 = (i0 + 1) % NQ
            ha, hb = LV[k] + (LV[k + 1] - LV[k]) * q / 4, LV[k] + (LV[k + 1] - LV[k]) * (q + 1) / 4
            I = ring(MS[k], -8)
            b.face([(A[i0][0], ha, A[i0][1]), (A[i1][0], hb, A[i1][1]), (I[i1][0], hb, I[i1][1]), (I[i0][0], ha, I[i0][1])], STONE, mul(bench_c, 1.12), d=(0, 1, 0))
            b.face([(I[i0][0], ha, I[i0][1]), (I[i1][0], hb, I[i1][1]), (I[i1][0], LV[k + 1] - 0.5, I[i1][1]), (I[i0][0], LV[k + 1] - 0.5, I[i0][1])], STONE,
                   mul(face_c, 1.1), to=(QX, ha, QZ))
    yf = LV[-1]
    # the trodden rim, and beyond it a shoulder of broken rock going down into the moor
    A, O1 = ring(1.0), ring(1.0, 11)
    O2 = [(QX + (x - QX) * 1.0 + 16 * math.cos(math.tau * k / NQ), QZ + (z - QZ) * 1.0 + 16 * math.sin(math.tau * k / NQ)) for k, (x, z) in enumerate(O1)]
    for q in range(NQ):
        r = (q + 1) % NQ
        b.face([(A[q][0], YQ + 0.5, A[q][1]), (A[r][0], YQ + 0.5, A[r][1]), (O1[r][0], YQ + 0.3, O1[r][1]), (O1[q][0], YQ + 0.3, O1[q][1])], STONE,
               mul(bench_c, rng.uniform(0.86, 0.98)), d=(0, 1, 0))
        ya, yb = ground(*O2[q]) - 1.5, ground(*O2[r]) - 1.5
        b.face([(O1[q][0], YQ + 0.3, O1[q][1]), (O1[r][0], YQ + 0.3, O1[r][1]), (O2[r][0], yb, O2[r][1]), (O2[q][0], ya, O2[q][1])], STONE,
               mul(face_c, rng.uniform(0.74, 0.98)), away=(QX, YQ - 20, QZ))
        if q % 2:
            ico(b, (O2[q][0], ya + 2.5, O2[q][1]), rng.uniform(4, 7), STONE, mul(face_c, 0.9), squash=(1, 0.8, 1), jitter=0.25)
    # half-cut blocks on the benches and the floor
    for _ in range(26):
        k = rng.randrange(NB)
        a, m = rng.uniform(0, math.tau), (MS[k] + 0.62 * (MS[k + 1] - MS[k])) if k < NB - 1 else rng.uniform(0.1, 0.42)
        x, z = QX + math.cos(a) * QH * m, QZ + math.sin(a) * QD * m
        obox(b, Frame(x, LV[k + 1], z, rng.choice((0, math.pi / 2)) + rng.uniform(-0.2, 0.2)), -3.0, 3.0, 0, rng.uniform(2.2, 3.8), -2.1, 2.1, STONE, mul(bench_c, rng.uniform(1.05, 1.2)))
    # a timber derrick on the rim, its jib over the pit, a block hanging on its rope
    wood = (0.36, 0.27, 0.17)
    dx, dz = QX + 20, QZ - QD - 6
    for (ox, oz) in ((-6, -5), (6, -5), (0, 6)):
        beam(b, (dx + ox, YQ, dz + oz), (dx, YQ + 30, dz), 0.7, PAINT, wood)
    beam(b, (dx, YQ + 4, dz), (dx - 6, YQ + 34, dz + 30), 0.6, PAINT, wood)
    beam(b, (dx, YQ + 30, dz), (dx - 6, YQ + 34, dz + 30), 0.25, PAINT, wood)
    beam(b, (dx - 6, YQ + 33.5, dz + 30), (dx - 6, YQ + 12, dz + 30), 0.18, PAINT, (0.2, 0.18, 0.16))
    obox(b, Frame(dx - 6, YQ + 6.4, dz + 30, 0.4), -3, 3, 0, 4.4, -2, 2, STONE, mul(bench_c, 1.08))
    # a cutters' shed by the rim
    K.house(b, Frame(QX - 30, ground(QX - 30, QZ - QD - 22) + LIFT, QZ - QD - 22, 0), 22, 10, 6, S)
    # --- the road west to Andúnië, through the town from gate to gate
    CX, CZ, R = -46.0, 14.0, 116.0
    y = lambda x, z: ground(x, z) + LIFT                                       # noqa: E731
    way = (0.62, 0.59, 0.51)
    K.pave(b, [(CX - R - 14, CZ), (CX - 24, CZ)], 10, y, way, STONE)
    K.pave(b, [(CX + 24, CZ), (CX + R + 14, CZ)], 10, y, way, STONE)
    K.pave(b, [(112, 16), (124, -20), (QX - QH + 12, QZ + QD + 12)], 8, y, way, STONE)
    gated_ring(b, lambda a: (CX + R * math.sin(a), CZ + R * math.cos(a)), 16, (math.pi / 2, 3 * math.pi / 2), y, 11, 4.4, S, 6.4, 21, DEEP[:3], (36, 21, 7.4, 9.5), DEEP[1], 7, BLUE, 6, 8)
    plots = Plots()
    sy = max(ground(CX + 24 * math.sin(math.tau * k / 12), CZ + 24 * math.cos(math.tau * k / 12)) for k in range(12)) + 0.5
    prism(b, circle(CX, CZ, 26, 18), sy - 6, sy + 0.6, STONE, mul(way, 1.08))
    plots.add(CX, CZ, 50, 50, 0)
    K.fountain_(b, CX, sy + 0.6, CZ + 6, 5, S, mat=STONE)
    K.hall(b, Frame(CX - 4, y(CX, CZ - 48), CZ - 46, 0), 17, 34, 15, S, aisle=5.5, lantern=True)
    plots.add(CX - 4, CZ - 46, 32, 42, 0)
    K.square_tower(b, Frame(CX + 25, sy, CZ - 27, 0), 12, 50, S, rc=DEEP[1])
    plots.add(CX + 25, CZ - 27, 18, 18, 0)
    plots.add(CX - R / 2, CZ, R, 13, 0)
    plots.add(CX + R / 2, CZ, R, 13, 0)
    K.pave(b, [(CX, CZ + 24), (CX, CZ + R - 8)], 7, y, way, STONE)
    plots.add(CX, CZ + R / 2 + 8, 9, R - 24, 0)
    ok = lambda x, z: 30 < math.hypot(x - CX, z - CZ) < R - 13                  # noqa: E731
    for r in (54, 86):
        K.street(b, K.arc(CX, CZ, r, 0.0, math.tau, 13), S, plots, y, width=6, W=(11, 16.5), D=(10, 13), H=(7.5, 13), ok=ok, miss=0.05, gap=(0, 3), paving=mul(way, 0.94), build=city_house(0, 0, 0.8), lift=0.5)
    for _ in range(120):
        x, z = CX + rng.uniform(-104, 104), CZ + rng.uniform(-104, 104)
        if 30 < math.hypot(x - CX, z - CZ) < 105 and plots.take(x, z, 7, 7, 0):
            (K.green if rng.random() < 0.6 else K.cypress)(b, x, y(x, z), z, rng.uniform(8, 12))
    for k in range(60):                                                      # the masons' yard: dressed blocks in rows, drums of pillars, a crane
        x, z = 84 + (k % 10) * 6.6, 26 + (k // 10) * 7.0
        if rng.random() < 0.25:
            continue
        yy = ground(x, z)
        if k % 7 == 3:
            cyl(b, x, z, 2.0, yy - 1, yy + 3.6, 8, STONE, mul(bench_c, 1.08))
        else:
            for lv in range(1 + rng.randrange(3)):
                obox(b, Frame(x, yy + lv * 2.6, z, rng.uniform(-0.05, 0.05)), -2.6, 2.6, -1 if lv == 0 else 0, 2.6, -1.8, 1.8, STONE, mul(bench_c, rng.uniform(1.0, 1.14)))
    K.crane(b, 116, y(116, 72), 74, 2.4, 20)
    for x, z, yaw in ((160, 40, 0.1), (160, 62, -0.1)):
        K.house(b, Frame(x, y(x, z), z, yaw), 20, 11, 7, S, every=0.6)
    for (fx, fz, yaw, n) in ((-190, 170, 0.75, 4), (40, 190, 0.1, 4), (-200, -120, 0.6, 4), (-60, -170, 0.05, 4)):
        _strips(b, rng, ground, fx, fz, yaw, n, 8, 40)
    for _ in range(60):
        x, z = rng.uniform(-E + 15, E - 15), rng.uniform(-E + 15, E - 15)
        if math.hypot(x - CX, z - CZ) < R + 24 or in_q(x, z, 34) or (x > 70 and -40 < z < 90) or abs(z - 20) < 18:
            continue
        if min(math.hypot(x - fx, z - fz) for fx, fz in ((-190, 170), (40, 190), (-200, -120), (-60, -170))) < 34:
            continue
        tree(b, x, ground(x, z), z, rng.uniform(16, 24), rng.uniform(4.5, 6), rng.choice(PINES), kind="cone")
    b.ao = {"reach": 16}
    return b, (2 * E, 2 * E), 70
