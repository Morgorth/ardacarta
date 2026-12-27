"""The cities of the North-kingdom: Annúminas on Lake Evendim, Fornost on the North Downs, Tharbad on the Greyflood. Each is
written once over a kit `K`: city_kit builds it as it stood in the days of the kings (for the political map of the Third Age,
client/src/atlas/period.js), ruins_kit the ruin of that same city, street for street. The layouts keep the walls, courts and
towers the map levelled its ground for. Designs of our own from the text, cited in each docstring; nothing is copied from
maps, films, games or paintings."""
import math

import city_kit as KIT
import make_map_free as F
from arnor_pieces import GREENS, WATER, lawn
from city_kit import DARK, Plots, Style
from make_map_free import B, Frame, GRASSP, LIFT, PAINT, SLATE, WHITE, circle, cyl, fbm, field, mul, obox, prism, radial, smooth, tree  # noqa: F401
from make_map_shadow import nz

# The Dúnedain of the North built as their kin in the South, a little greyer in the stone, their slate bluer, with here and there a roof of dark red tile.
STONE_N = [(0.93, 0.9, 0.83), (0.88, 0.85, 0.78), (0.96, 0.93, 0.87), (0.85, 0.8, 0.72)]
ROOFS_N = [(0.58, 0.62, 0.7), (0.5, 0.54, 0.62), (0.68, 0.71, 0.77), (0.62, 0.6, 0.62), (0.68, 0.47, 0.38)]
ROOF_HIGH = [(0.56, 0.61, 0.72), (0.66, 0.7, 0.79)]
TRIM = (0.96, 0.94, 0.88)
PAVE = (0.8, 0.75, 0.65)
KINGS = (0.1, 0.13, 0.3)                                                    # the kings' banner: a field of deep blue


def north(**kw):
    return Style(**{**dict(walls=STONE_N, roofs=ROOFS_N, trim=TRIM, pitch=(38, 48), hip=0.35, chimney=0.5, dormer=0.3), **kw})


def start(K, seed):
    ruined = getattr(K, "RUIN", False)
    b = (K.RuinB if ruined else B)(seed)
    return b, b.rng, ruined, north()


def within(poly, m=0.0):
    """Is (x, z) inside the convex outline by at least m metres?"""
    n = len(poly)
    cx, cz = sum(p[0] for p in poly) / n, sum(p[1] for p in poly) / n
    E = []
    for (ax, az), (bx, bz) in zip(poly, poly[1:] + poly[:1]):
        L = math.hypot(bx - ax, bz - az)
        nx, nz_ = -(bz - az) / L, (bx - ax) / L
        s = 1 if (cx - ax) * nx + (cz - az) * nz_ > 0 else -1
        E.append((ax, az, nx * s, nz_ * s))
    return lambda x, z: all((x - ax) * nx + (z - az) * nn >= m for ax, az, nx, nn in E)


def gardens(b, K, plots, y, ok, n, box, big=(10, 17)):
    for _ in range(n):
        x, z = b.rng.uniform(box[0], box[1]), b.rng.uniform(box[2], box[3])
        if ok(x, z) and plots.take(x, z, 8, 8, 0):
            (K.green if b.rng.random() < 0.7 else K.cypress)(b, x, y(x, z), z, b.rng.uniform(*big))


# ============================================================ Annúminas
def annuminas(K=KIT):
    """LotR App. A I(ii)-(iii); FR II-2 ('Annúminas, beside Lake Evendim'); UT 'The Palantíri': the city of the Kings of Arnor at the
    foot of Lake Nenuial, before its people went to Fornost: quays and two moles on the lake, the longer with a beacon; a ring of
    walls with the great gate to the south; streets down to the shore; in the midst, on a raised court, the King's House behind its
    colonnade and the Tower where the chief palantír of the North was kept. The lake is the map's own (+Z)."""
    b, rng, ruined, st = start(K, 1215)

    def h(x, z):
        return 3.0 * smooth(40, -60, z) * (1 - smooth(180, 260, abs(x))) + 1.2 * nz(x, z, 0.02, 21.0)
    y = lambda x, z: h(x, z) + LIFT                                           # noqa: E731
    field(b, -300, 300, -280, 96, 30, 19, h, lawn())
    R = [(-280, 92), (-292, 0), (-268, -110), (-200, -200), (-100, -250), (0, -264), (100, -250), (200, -200), (268, -110), (292, 0), (280, 92)]
    W = R[::-1]
    # ---- the shore: a stone quay the length of the city, stairs to the water, two moles
    shore = [(-290, 98), (-200, 102), (-100, 106), (0, 108), (100, 106), (200, 102), (290, 98)]
    for (ax, az), (bx, bz) in zip(shore[:-1], shore[1:]):
        for k in range(3):
            p, q = (ax + (bx - ax) * k / 3, az + (bz - az) * k / 3), (ax + (bx - ax) * (k + 1) / 3, az + (bz - az) * (k + 1) / 3)
            if not ruined or rng.random() > 0.15:
                L = math.hypot(q[0] - p[0], q[1] - p[1]) / 2
                obox(b, Frame((p[0] + q[0]) / 2, 0, (p[1] + q[1]) / 2, -math.atan2(q[1] - p[1], q[0] - p[0])), -L, L, -8, 3.4 - (rng.uniform(0, 1.4) if ruined else 0), -9, 6, WHITE, mul(TRIM, 0.93))
    for x in (-150, -40, 70, 180):
        for k in range(4):
            obox(b, Frame(x, 1.8 - k * 1.5, 114 + k * 3.0, 0), -8, 8, -5, 0.8, -1.5, 1.5, WHITE, TRIM)
    for x0, x1, L, beacon in ((-120, -140, 120, True), (150, 162, 80, False)):
        P = [(x0, 106), (x0 + (x1 - x0) * 0.35, 106 + L * 0.5), (x1, 106 + L)]
        for (ax, az), (bx, bz) in zip(P[:-1], P[1:]):
            for k in range(3):
                if ruined and rng.random() < 0.22:
                    K.rubble(b, ax + (bx - ax) * (k + 0.5) / 3, -1.5, az + (bz - az) * (k + 0.5) / 3, 8, 5, (2, 4))
                    continue
                LL = math.hypot(bx - ax, bz - az) / 6
                obox(b, Frame(ax + (bx - ax) * (k + 0.5) / 3, 0, az + (bz - az) * (k + 0.5) / 3, math.atan2(bx - ax, bz - az)), -7, 7, -8, 3.2 + (rng.uniform(-1.2, 0.2) if ruined else 0), -LL - 0.6, LL + 0.6, WHITE, mul(TRIM, 0.95))
        prism(b, circle(x1, 106 + L, 14, 12), -8, 4.2, WHITE, mul(TRIM, 0.97))
        if beacon:
            K.round_tower(b, x1, 106 + L, 8.5, 4.2, 40, st, roof=ROOF_HIGH[0], n=10, top_h=18)
        else:
            K.statue(b, x1, 4.2, 106 + L, 24, 0, col=TRIM, mat=WHITE)
    for i, (x, z, yaw, L) in enumerate(((-84, 130, 0.35, 34), (36, 128, 1.75, 30), (112, 134, 0.15, 36), (226, 122, 1.45, 26), (-214, 124, 1.7, 26))):
        K.tall_ship(b, x, 0.2, z, yaw, L, masts=1 + (L > 30), furled=i % 2 == 0, stripe=KINGS if i == 2 else None)
    for x in (-60, 14, 96, 206):
        K.crane(b, x, 3.4, 106, 0)
        K.cargo(b, x + 14, 3.4, 102, 6, 4)
    # the wharf behind the quay, paved from wall to wall: the map's own shore wanders in behind it
    KIT.plate(b, [(-280, 97), (-287, 44), (287, 44), (280, 97)], 0, WHITE, mul(PAVE, 0.95), skirt=-8, cells=40, y_fn=lambda x, z: y(x, z) + 0.7)
    # ---- the walls, open to the lake; the great gate to the south
    K.wall_loop(b, [p for p in W if p[0] >= 100][0:], y, 16, 7, st, tower_r=9.5, tower_h=27, roof=ROOF_HIGH, ext=0.6, merlon=8)
    K.wall_loop(b, [p for p in W if p[0] <= -100], y, 16, 7, st, tower_r=9.5, tower_h=27, roof=ROOF_HIGH, ext=0.6, merlon=8)
    for s in (1, -1):
        a, c = (s * 100, -250), (s * 24, -262)
        p, q = (a, c) if s > 0 else (c, a)
        K.wall_run(b, p, q, y(*a), y(*a) + 16, 7, st, merlon=8)
    K.gatehouse(b, Frame(0, y(0, -262), -262, math.pi), 56, 27, st, depth=18, tower_r=12, roof=ROOF_HIGH[0], arch_w=13, drapes=KINGS)
    # ---- the court of the kings
    plots = Plots()
    cy = h(0, -70) + 7.0
    court = [(-92, -18), (92, -18), (98, -122), (-98, -122)]
    plots.add(0, -70, 204, 114, 0)
    prism(b, court, -6, cy, WHITE, mul(TRIM, 0.92), top_col=mul(PAVE, 1.02))
    for k in range(7):
        obox(b, Frame(0, 0, -16.5 + k * 3.0, 0), -20, 20, -2, cy - 0.9 - k * 0.98, -1.5, 1.5, WHITE, mul(TRIM, 0.97))
    if not ruined:
        for (ax, az), (bx, bz) in (((-92, -18), (-20, -18)), ((20, -18), (92, -18))):   # the court's balustrade
            obox(b, Frame((ax + bx) / 2, cy, az, 0), -(bx - ax) / 2, (bx - ax) / 2, 0, 1.8, -0.6, 0.6, WHITE, TRIM)
    K.hall(b, Frame(-22, cy, -90, 0), 34, 52, 27, st, aisle=11, lantern=True, wc=TRIM, rc=ROOF_HIGH[0])        # the throne-hall, its gable toward the lake
    for s in (-1, 1):                                                        # the King's House either side of it
        K.court_house(b, Frame(-22 + s * 48, cy, -90, 0), 38, 46, 17, st, wing=11, fountain=True)
    K.colonnade(b, Frame(-22, cy, -50, 0), 124, 14, 17, col=mul(TRIM, 1.03), r=1.4, beam_h=2.6)
    K.fountain_(b, 0, cy, -34, 9, st, mat=WHITE)
    for s in (-1, 1):
        K.statue(b, s * 27, cy, -24, 15, 0, col=TRIM, mat=WHITE)
        K.green(b, s * 74, cy, -30, 12)
    if ruined:                                                               # the tallest thing left standing
        K.round_tower(b, 72, -98, 14, cy, 100, st, n=12, stand=0.95)
    else:
        prism(b, circle(72, -98, 19, 12), cy, cy + 7, WHITE, TRIM)
        top = K.round_tower(b, 72, -98, 13.5, cy + 7, 84, st, roof=ROOF_HIGH[1], n=12, slits=6, top_h=40)
        for i in range(4):
            a = math.tau * i / 4 + 0.78
            K.round_tower(b, 72 + 17 * math.sin(a), -98 + 17 * math.cos(a), 4, cy, 44, st, roof=ROOF_HIGH[0], n=8, slits=2, top_h=15)
        K.banner(b, 72, top - 2, -98, 12, KINGS, 13, 6)
    # ---- ways and houses
    ok0 = within(R + [], 15)
    ok = lambda x, z: ok0(x, z) and z < 84                                    # noqa: E731
    K.pave(b, [(0, 100), (0, 6)], 17, y, PAVE, WHITE)
    K.pave(b, [(0, -124), (0, -254)], 15, y, PAVE, WHITE)
    plots.add(0, 52, 19, 96, 0)
    plots.add(0, -190, 17, 130, 0)
    K.disc(b, 0, y(0, 48) + 0.7, 48, 24, PAVE, 16, WHITE)                      # the square on the way up from the quays
    plots.add(0, 48, 44, 44, 0)
    K.fountain_(b, 0, y(0, 48) + 0.7, 48, 8, st, mat=WHITE)
    for (x, z, r) in ((-190, 4, 17), (206, -58, 16)):                          # domed halls among the streets
        plots.add(x, z, 2 * r + 14, 2 * r + 14, 0)
        K.disc(b, x, y(x, z) + 0.4, z, r + 9, PAVE, 16, WHITE)
        K.dome(b, x, z, y(x, z), r, 17, st, n=14, mat=SLATE, col=ROOF_HIGH[0])
    for (x, z) in ((-150, -160), (150, -166), (234, 36), (-248, -66)):         # tall towers of the great houses
        plots.add(x, z, 22, 22, 0)
        K.round_tower(b, x, z, 7.5, y(x, z), rng.uniform(40, 56), st, roof=rng.choice(ROOF_HIGH), n=10, slits=4, top_h=24)
    for (x, z, ya) in ((-72, 40, 0), (88, 44, 0), (-60, -178, math.pi), (66, -182, math.pi)):
        if plots.take(x, z, 40, 36, ya):
            K.court_house(b, Frame(x, y(x, z), z, ya), 38, 34, 13, st, wing=10, fountain=True)
    for z in (70, 32, -8, -46, -84, -122, -160, -198, -230):
        xs = [(-288, -4), (4, 288)] if z > 6 or z < -124 else [(-292, -106), (106, 292)]
        for x0, x1 in xs:
            K.street(b, [(x0, z), ((x0 + x1) / 2, z + rng.uniform(-4, 4)), (x1, z)], st, plots, y, width=7, W=(12, 20), D=(11, 14), H=(8, 15), ok=ok, miss=0.08, paving=None, every=0.8, back_wins=False)
    for x0, x1 in ((-262, -4), (4, 262)):
        K.pave(b, [(x0, 51), (x1, 51)], 7, y, mul(PAVE, 0.95), WHITE, step=24)
        K.pave(b, [(x0 * 0.72, -141), (x1 * 0.8, -141)], 7, y, mul(PAVE, 0.95), WHITE, step=24)
    for s in (-1, 1):
        K.pave(b, [(s * 112, 88), (s * 112, -20), (s * 116, -204)], 8, y, mul(PAVE, 0.95), WHITE, step=24)
    gardens(b, K, plots, y, lambda x, z: ok0(x, z) and z < 88, 90, (-285, 285, -250, 88))
    b.ao = {"reach": 24}
    return b, (600, 520), 140


def annuminas_whole():
    return annuminas()


def annuminas_ruins():
    import ruins_kit
    return annuminas(ruins_kit)


# ============================================================ Fornost
def down_of_fornost(x, z):
    """The end of the North Downs the city stands on: 70 m high, flat-topped, uneven (landforms.js fornostDown carries it on the map)."""
    r, a = math.hypot(x, z), math.atan2(z, x)
    lobes = 1 + 0.14 * math.sin(3 * a + 0.7) + 0.07 * math.sin(7 * a + 2.1)
    return 70 * (1 - smooth(110, 430 * lobes / 1.14, r)) + (5 * nz(x, z, 0.02, 91.0) + 2.5 * nz(x, z, 0.06, 92.0)) * (1 - smooth(300, 425, r))


def fornost(K=KIT):
    """LotR App. A I(iii)-(iv), Prologue; RotK VI-7 ('Deadmen's Dike', Norbury of the Kings): Fornost Erain on the southern end of the North Downs,
    seat of the kings of Arthedain until the Witch-king took it (TA 1974): on the crown of the down a ring wall under many towers, its
    gate toward the road from the south (+Z); the kings' hall and keep at the summit, streets of steep-roofed houses ringed about it."""
    b, rng, ruined, st = start(K, 1216)
    hill = down_of_fornost
    y = lambda x, z: hill(x, z) + LIFT                                         # noqa: E731
    radial(b, 0, 0, 430, 0, 96, hill, lawn((0.6, 0.72, 0.44)), rings=[0, 30, 60, 90, 120] + list(range(140, 431, 16)))
    RW, n = 154, 18
    ga = 0.17                                                                 # half the gate's gap
    ring = K.ring_pts(0, 0, RW, ga, math.tau - ga, n)
    K.wall_loop(b, ring, y, 17, 7, st, tower_r=8, tower_h=26, roof=ROOF_HIGH, ext=0.6, merlon=8, slits=18, foot=12)
    K.gatehouse(b, Frame(0, y(0, RW), RW - 1, 0), 52, 27, st, depth=18, tower_r=11, roof=ROOF_HIGH[0], arch_w=12, drapes=KINGS, base=-14)
    plots = Plots()
    plots.add(0, 88, 15, 130, 0)
    K.pave(b, [(0, 148), (0, 44)], 12, y, PAVE, WHITE, step=9)
    # ---- the summit: a walled court, the kings' hall, the keep, the tall tower
    top = 73.5
    prism(b, [(x, z - 8) for x, z in circle(0, 0, 52, 12)], 50, top, WHITE, mul(TRIM, 0.94), top_col=PAVE)
    plots.add(0, -8, 104, 104, 0.0)
    for k in range(5):
        obox(b, Frame(0, 0, 44.5 + k * 2.4, 0), -11, 11, 55, top - 0.6 - k * 0.9, -1.4, 1.4, WHITE, TRIM)
    K.hall(b, Frame(-6, top, -16, 0), 26, 58, 25, st, aisle=8, lantern=True, wc=TRIM, rc=ROOF_HIGH[0])
    K.wing_house(b, Frame(-34, top, -10, math.pi / 2), 34, 13, 14, st)
    K.fountain_(b, 16, top, 24, 6, st, mat=WHITE)
    K.statue(b, -20, top, 28, 14, 0, col=TRIM, mat=WHITE)
    if ruined:
        K.round_tower(b, 30, -26, 12, top, 66, st, n=12, stand=0.95)
        K.square_tower(b, Frame(30, top, 10, 0), 17, 34, st)
    else:
        prism(b, circle(30, -26, 16, 12), top, top + 5, WHITE, TRIM)
        t = K.round_tower(b, 30, -26, 11.5, top + 5, 58, st, roof=ROOF_HIGH[1], n=12, slits=5, top_h=32)
        K.banner(b, 30, t - 2, -26, 11, KINGS, 12, 6)
        K.square_tower(b, Frame(32, top, 12, 0), 15, 30, st, rc=ROOF_HIGH[0])
    # ---- the town, ring on ring
    for a, r, hh in ((2.2, 112, 40), (4.1, 108, 34), (5.3, 118, 44), (0.95, 116, 32)):
        x, z = r * math.sin(a), r * math.cos(a)
        plots.add(x, z, 19, 19, 0)
        K.round_tower(b, x, z, 6.8, y(x, z), hh, st, roof=rng.choice(ROOF_HIGH), n=10, slits=3, top_h=21)
    ok = lambda x, z: math.hypot(x, z) < RW - 12                                # noqa: E731
    for r in (74, 108, 139):
        w = 8 if r < 139 else 6
        K.pave(b, K.arc(0, 0, r, 0.1, math.tau - 0.1, 12), w, y, mul(PAVE, 0.96), WHITE)
        K.street(b, K.arc(0, 0, r, 0.1, math.tau - 0.1), st, plots, y, width=w, W=(11, 17), D=(10, 13), H=(8, 14), ok=ok, miss=0.07, paving=None, every=0.8, back_wins=False)
    for a in (math.pi / 2, math.pi, -math.pi / 2):
        p, q = F.P(a, 52, 0, 0), F.P(a, 144, 0, 0)
        K.pave(b, [p, q], 7, y, mul(PAVE, 0.96), WHITE)
    gardens(b, K, plots, y, lambda x, z: math.hypot(x, z) < RW - 10, 50, (-150, 150, -150, 150), (9, 14))
    if not ruined:
        for _ in range(46):                                                   # trees on the down outside the walls
            a, r = rng.uniform(0, math.tau), rng.uniform(196, 380)
            x, z = r * math.cos(a), r * math.sin(a)
            if abs(x) > 22 or z < 0:
                tree(b, x, hill(x, z), z, rng.uniform(10, 15), rng.uniform(4, 6.5), rng.choice(GREENS))
    b.ao = {"reach": 24}
    return b, (860, 860), 140


def fornost_whole():
    return fornost()


def fornost_ruins():
    import ruins_kit
    return fornost(ruins_kit)


# ============================================================ Tharbad
def tharbad(K=KIT):
    """UT 'The History of Galadriel and Celeborn' and its App. D on the port of Lond Daer; LotR App. A, FR II-3: Tharbad at the crossing of the Greyflood,
    kept by Arnor and Gondor together until the great plague, in ruin after the floods of the Fell Winter (TA 2912): the long bridge on
    its causeways over the fens, and a fortified town and river-port on either bank. The river along X (skewed as the map's is), the
    bridge along Z. In the ruin the bridge is down and a line of shoal-stones marks the ford where Boromir crossed."""
    b, rng, ruined, st = start(K, 1217)
    RW, SK, QW = 70.0, 0.284, 38.0

    def zr(x, z):
        return z + SK * x

    def h(x, z):
        az = abs(zr(x, z))
        bank = 2.6 * smooth(RW - 4, RW + 18, az) + 3.0 * smooth(110, 200, az) * (1 - smooth(260, 330, az))
        return max(0.0, bank + 1.4 * nz(x, z, 0.015, 31.0) * smooth(RW, RW + 30, az)) * (1 - smooth(330, 340, az))
    y = lambda x, z: h(x, z) + LIFT                                           # noqa: E731
    LC = (0.56, 0.68, 0.4) if not ruined else (0.55, 0.6, 0.36)
    field(b, -450, 450, -340, 340, 60, 46, h, lambda x, z, yy, n: (GRASSP, mul(LC, 0.86 + 0.14 * fbm(x, z, 40))) if abs(zr(x, z)) > RW - 6 else (PAINT, WATER))
    # ---- the bridge: piers with pointed cutwaters, round arches, parapets
    DECK, SPR, W = 17.0, 4.0, 18.0
    C = mul(TRIM, 0.95)
    piers = [k * 20.0 for k in range(-4, 5)]
    down = {(-20.0, 0.0), (0.0, 20.0), (40.0, 60.0)} if ruined else set()
    for pz in piers:
        stump = ruined and pz == 0.0
        obox(b, Frame(0, 0, pz, 0), -W / 2, W / 2, -5, 8 if stump else DECK, -3, 3, WHITE, C)
        for s in (-1, 1):
            prism(b, [(s * W / 2, pz - 3), (s * (W / 2 + 6), pz), (s * W / 2, pz + 3)], -5, SPR + 3.5, WHITE, mul(C, 0.96))
            if not stump:                                                    # refuges over the cutwaters
                obox(b, Frame(s * W / 2, 0, pz, 0), -1.6, 1.6, DECK - 3, DECK + 3.2, -2.6, 2.6, WHITE, mul(C, 1.03), bottom=True)
    for za, zb in zip([-RW - 10] + piers, piers + [RW + 10]):
        z0, z1 = za + 3, zb - 3
        if (za, zb) in down:
            for zz, sg in ((z0, 1), (z1, -1)):                                 # a jagged stub from each pier
                for k in range(3):
                    if (za if sg > 0 else zb) != 0.0:
                        L = rng.uniform(1.0, 5.5)
                        obox(b, Frame(-W / 3 + k * W / 3, 0, zz + sg * L / 2, 0), -W / 6, W / 6, DECK - 4, DECK - rng.uniform(0, 1), -L / 2, L / 2, WHITE, C, bottom=True)
            K.rubble(b, 0, -0.8, (za + zb) / 2, 10, 7, (2.0, 4.5))
            continue
        n = 6
        P = [(z0 + (z1 - z0) * i / n, SPR + (DECK - 3.4 - SPR) * math.sin(math.pi * i / n) ** 0.7) for i in range(n + 1)]
        for (u0, v0), (u1, v1) in zip(P[:-1], P[1:]):
            for s in (-1, 1):
                b.face([(s * (W / 2 - 0.6), v0, u0), (s * (W / 2 - 0.6), v1, u1), (s * (W / 2 - 0.6), DECK, u1), (s * (W / 2 - 0.6), DECK, u0)], WHITE, C, d=(s, 0, 0))
            b.face([(-W / 2 + 0.6, v0, u0), (W / 2 - 0.6, v0, u0), (W / 2 - 0.6, v1, u1), (-W / 2 + 0.6, v1, u1)], WHITE, mul(C, 0.5), d=(0, -1, 0))
        obox(b, Frame(0, 0, (z0 + z1) / 2, 0), -W / 2, W / 2, DECK - 1, DECK, -(z1 - z0) / 2 - 0.1, (z1 - z0) / 2 + 0.1, WHITE, mul(C, 1.02), bottom=True)
        for s in (-1, 1):
            if not ruined or rng.random() < 0.6:
                obox(b, Frame(s * (W / 2 - 0.6), 0, (z0 + z1) / 2, 0), -0.6, 0.6, DECK, DECK + 2, -(z1 - z0) / 2, (z1 - z0) / 2, WHITE, mul(C, 1.04))
    # ---- the causeways, falling from the bridge over the fens
    for s in (-1, 1):
        for k in range(14):
            zc, hh = s * (RW + 19 + k * 18), DECK - k * 0.85
            if ruined and (k in (5, 9) or s > 0 and k == 11):
                K.rubble(b, 0, 0.5, zc, 9, 6, (2, 4))
                continue
            obox(b, Frame(0, 0, zc, 0), -9.5, 9.5, -3, hh, -9.2, 9.2, WHITE, mul(C, 0.92 + 0.05 * math.sin(k * 1.3)))
            for u in (-9, 9):
                if not ruined or rng.random() < 0.5:
                    obox(b, Frame(u, 0, zc, 0), -0.6, 0.6, hh, hh + 1.8, -9.2, 9.2, WHITE, C)
        K.gatehouse(b, Frame(0, DECK, s * (RW + 14), 0 if s > 0 else math.pi), 46, 20, st, depth=14, tower_r=9, roof=ROOF_HIGH[0], arch_w=11, base=-DECK - 3, drapes=KINGS)
        # ---- the walled town on this bank
        poly = [(-252, s * (RW + 4)), (-304, s * 200), (-262, s * 304), (-60, s * 322), (60, s * 322), (262, s * 304), (304, s * 200), (252, s * (RW + 4))]
        poly = [(x, z - SK * x) for x, z in poly]
        o = poly if s < 0 else poly[::-1]
        o = o[::-1] if (o[1][0] - o[0][0]) * (o[2][1] - o[1][1]) - (o[1][1] - o[0][1]) * (o[2][0] - o[1][0]) < 0 else o
        gi = next(i for i in range(7) if abs(o[i][0]) == 60 and abs(o[i + 1][0]) == 60)
        K.wall_loop(b, o, y, 13, 6, st, tower_r=8, tower_h=21, roof=ROOF_HIGH, ext=0.6, merlon=8, skip=(gi,))
        for sg in (-1, 1):                                                    # the causeway's gate in the landward wall
            a, c = (sg * 60, s * 322 - SK * sg * 60), (sg * 22, s * 322 - SK * sg * 22)
            p, q = (a, c) if sg * s < 0 else (c, a)
            K.wall_run(b, p, q, y(*a), y(*a) + 13, 6, st, merlon=8)
        K.gatehouse(b, Frame(0, y(0, s * 318), s * 322, 0 if s > 0 else math.pi), 46, 22, st, depth=14, tower_r=9, roof=ROOF_HIGH[1], arch_w=11)
        ya = math.atan(SK)
        for x in range(-240, 250, 40):                                        # quays with their boats
            if abs(x) > 30 and not (ruined and rng.random() < 0.3):
                z = s * (QW + 6) - SK * x
                obox(b, Frame(x, 0, z, ya), -21, 21, -4, 3.0 - (rng.uniform(0, 1.6) if ruined else 0), -7, 7, WHITE, mul(C, 0.95))
                if x % 80 == 0:
                    K.crane(b, x, 3, z, 0 if s < 0 else math.pi)
                else:
                    K.cargo(b, x, 3, z, 5, 5)
        for i, x in enumerate((-200, -112, 92, 184)):
            K.tall_ship(b, x, 0.4, s * (QW - 9) - SK * x, ya + math.pi / 2, 30, masts=1, furled=i % 2 == 0)
        # its market, its hall, its streets
        plots = Plots()
        plots.add(0, s * 200, 27, 280, 0)
        inn = within(poly, 13)
        ok = lambda x, z, s=s: inn(x, z)                                       # noqa: E731
        mx, mz = -s * 92, s * 190 + s * SK * 92
        plots.add(mx, mz, 50, 50, 0)
        K.disc(b, mx, y(mx, mz) + 0.5, mz, 25, PAVE, 14, WHITE)
        K.fountain_(b, mx, y(mx, mz) + 0.5, mz, 6, st, mat=WHITE)
        for i in range(6):
            a = math.tau * i / 6 + 0.3
            K.stall(b, mx + 15 * math.sin(a), y(mx, mz) + 0.5, mz + 15 * math.cos(a), a, ((0.75, 0.3, 0.22), (0.9, 0.86, 0.72), (0.3, 0.36, 0.5))[i % 3])
        hx, hz = s * 96, s * 206 - s * SK * 96
        if plots.take(hx, hz, 36, 58, -ya):
            K.hall(b, Frame(hx, y(hx, hz), hz, 0 if s < 0 else math.pi), 20, 42, 18, st, aisle=6, lantern=True, rc=ROOF_HIGH[0])
        for x in (-190, 178):
            z = s * 250 - SK * x
            plots.add(x, z, 20, 20, 0)
            K.round_tower(b, x, z, 7, y(x, z), 36, st, roof=ROOF_HIGH[1], n=10, slits=3, top_h=20)
        for z in (100, 136, 172, 208, 244, 280):
            for x0, x1 in ((-292, -16), (16, 292)):
                P = [(x, s * z - SK * x) for x in (x0, (x0 + x1) / 2, x1)]
                K.street(b, P, st, plots, y, width=7, W=(12, 19), D=(11, 14), H=(7, 13), ok=ok, miss=0.1, paving=mul(PAVE, 0.95) if z in (136, 208, 280) else None, every=0.8, back_wins=False)
        gardens(b, K, plots, y, inn, 40, (-290, 290, min(s * 60, s * 330) - 80, max(s * 60, s * 330) + 80), (9, 14))
        for _ in range(44 if ruined else 26):                                  # willow and alder in the fens
            x, z = rng.uniform(-430, 430), s * rng.uniform(RW + 6, 326) 
            z -= SK * x
            if abs(z) < 332 and abs(x) > 14 and not within(poly, -12)(x, z) and abs(zr(x, z)) > RW + 4:
                tree(b, x, h(x, z), z, rng.uniform(8, 13), rng.uniform(3.5, 5.5), rng.choice(GREENS))
    if ruined:
        for k in range(13):                                                   # the ford, downstream
            z = -QW + 4 + k * (2 * QW - 8) / 12
            x = 190 + 10 * math.sin(k * 0.9)
            prism(b, circle(x, z - SK * x, rng.uniform(3.2, 5.2), 6, rng.uniform(0, 1)), -1, rng.uniform(0.8, 1.6), WHITE, mul(TRIM, 0.8))
    b.ao = {"reach": 22}
    return b, (900, 680), 40


def tharbad_whole():
    return tharbad()


def tharbad_ruins():
    import ruins_kit
    return tharbad(ruins_kit)


# ============================================================ Amon Sûl
def amon_sul():
    """FR I-11 'A Knife in the Dark', LotR Appendix A I(iii): the great watch-tower the Men of the West built on Weathertop, "tall and fair",
    where the chief palantír of the North was kept, before it was burned and broken (TA 1409): the ring of walls about the hill's flattened
    top (where the ruin's stonework lies), round towers along it under slate, a gate toward the path up from the dell; within, a hall, the
    guards' lodgings, and the great tower in three stages, buttressed at the foot, galleries of arches about it, the chamber of the
    seeing-stone with its tall windows under the crown. The summit is y = 0 (the hill is the atlas's landform, landforms.js amonSul)."""
    K = KIT
    b, rng, _, S = start(K, 1213)
    prism(b, circle(0, 0, 53, 32), -8, 0.6, WHITE, mul(TRIM, 0.86), top_col=PAVE)
    for r0, r1, t in ((24.5, 26, 0.72), (39, 40.2, 0.8)):                       # rings laid in the paving
        for k in range(32):
            a0, a1 = math.tau * k / 32, math.tau * (k + 1) / 32
            b.face([(r0 * math.sin(a0), 0.75, r0 * math.cos(a0)), (r1 * math.sin(a0), 0.75, r1 * math.cos(a0)), (r1 * math.sin(a1), 0.75, r1 * math.cos(a1)),
                    (r0 * math.sin(a1), 0.75, r0 * math.cos(a1))], WHITE, mul(PAVE, t), d=(0, 1, 0))
    y = lambda x, z: 0.6                                                        # noqa: E731
    n = 12
    ga = math.pi / 2 + 0.26                                                     # the gate, toward the path up from the dell
    pts = [F.P(ga + math.tau * (i + 0.5) / n, 52) for i in range(n)][::-1]
    K.wall_loop(b, pts, y, 12, 4.4, S, closed=True, tower_r=5.4, tower_h=20, roof=ROOF_HIGH, merlon=5, foot=9, n=10, skip=(n - 1,), slits=11)
    gx, gz = F.P(ga, 52 * math.cos(math.pi / n))
    K.gatehouse(b, Frame(gx, 0.6, gz, ga), 26, 16, S, depth=11, tower_r=4.6, arch_w=8, roof=ROOF_HIGH[0], drapes=KINGS)
    # the great tower: a stepped foot with eight buttresses, three stages drawing in, a gallery of arches at each
    prism(b, circle(0, 0, 21.5, 16), 0.5, 2.2, WHITE, mul(TRIM, 0.93), top_col=mul(PAVE, 1.05))
    prism(b, circle(0, 0, 19, 16), 2.2, 4.0, WHITE, TRIM, top_col=mul(PAVE, 1.05))
    N = 16
    for r, y0, y1 in ((15.5, 4, 34), (12.6, 34, 66), (10.2, 66, 92)):
        cyl(b, 0, 0, r, y0, y1, N, WHITE, TRIM, top=False)
        cyl(b, 0, 0, r + 0.7, y1 - 5, y1 - 3.6, N, WHITE, mul(TRIM, 1.04), top=True)
        ap = r * math.cos(math.pi / N)
        for k in range(N):                                                      # windows in two rows, tall ones under each gallery
            g = Frame(0, 0, 0, math.tau * (k + 0.5) / N)
            at = lambda s, yy, o, g=g: g(s, yy, ap + o)                         # noqa: E731
            if k % 2 == 0:
                K.pane(b, at, 0, y0 + (y1 - y0) * 0.24, 1.9, 5.0)
            K.pane(b, at, 0, y0 + (y1 - y0) * 0.55, 1.9, 6.0)
    for k in range(8):                                                          # the buttresses, with weathered heads
        g = Frame(0, 0, 0, math.tau * (k + 0.5) / 8 + math.pi / N)
        K.buttress(b, lambda s, yy, o, g=g: g(s, yy, 15.2 + o), 0, 3, 27, 2.4, 4.6, WHITE, mul(TRIM, 0.97))
    for r, yy, nn in ((15.5, 34, 16), (12.6, 66, 14)):                           # the galleries: a walk on corbels, slender pillars, a slate skirt
        ro = r + 2.6
        for (r0, h0), (r1, h1) in zip([(r, yy - 3.4), (ro, yy - 0.4), (ro, yy + 1.0)], [(ro, yy - 0.4), (ro, yy + 1.0), (r - 2, yy + 1.0)]):
            A, C = circle(0, 0, r0, nn), circle(0, 0, r1, nn)
            for i in range(nn):
                j = (i + 1) % nn
                b.face([(A[i][0], h0, A[i][1]), (A[j][0], h0, A[j][1]), (C[j][0], h1, C[j][1]), (C[i][0], h1, C[i][1])], WHITE, TRIM, **({"d": (0, 1, 0)} if h0 == h1 else {"away": (0, h0 + 3, 0)}))
        for i in range(nn):
            x, z = F.P(math.tau * (i + 0.5) / nn, ro - 0.8)
            cyl(b, x, z, 0.55, yy + 1, yy + 6.4, 5, WHITE, mul(TRIM, 1.03), top=False)
        rin = {34: 12.6, 66: 10.2}[yy]
        A, C = circle(0, 0, ro + 0.6, nn), circle(0, 0, rin, nn)
        for i in range(nn):
            j = (i + 1) % nn
            b.face([(A[i][0], yy + 6.2, A[i][1]), (A[j][0], yy + 6.2, A[j][1]), (C[j][0], yy + 11.5, C[j][1]), (C[i][0], yy + 11.5, C[i][1])], SLATE, ROOF_HIGH[i % 2], away=(0, yy, 0))
    # the crown: the chamber of the seeing-stone, eight tall windows between pillars, battlements, the spire
    cyl(b, 0, 0, 10.2, 92, 93, N, WHITE, TRIM)
    for (r0, h0), (r1, h1) in (((10.2, 90), (13.2, 94)), ((13.2, 94), (13.2, 96.5))):
        A, C = circle(0, 0, r0, N), circle(0, 0, r1, N)
        for i in range(N):
            j = (i + 1) % N
            b.face([(A[i][0], h0, A[i][1]), (A[j][0], h0, A[j][1]), (C[j][0], h1, C[j][1]), (C[i][0], h1, C[i][1])], WHITE, TRIM, away=(0, h0, 0))
    b.face([(x, 96.4, z) for x, z in circle(0, 0, 13.2, N)], WHITE, PAVE, d=(0, 1, 0))
    K.merlons(b, 0, 0, 13.2, 96.4, 16, 2.6, WHITE, TRIM)
    cyl(b, 0, 0, 9.4, 96.4, 113, 8, WHITE, TRIM, top=True)
    ap = 9.4 * math.cos(math.pi / 8)
    for k in range(8):
        g = Frame(0, 0, 0, math.tau * (k + 0.5) / 8)
        K.pane(b, lambda s, yy, o, g=g: g(s, yy, ap + o), 0, 99, 3.6, 11.5)
        x, z = F.P(math.tau * k / 8, 9.8)
        cyl(b, x, z, 0.9, 96.4, 114, 5, WHITE, mul(TRIM, 1.05), top=False)
        K.spire(b, x, z, 1.3, 114, 5, 4, SLATE, ROOF_HIGH[1])
    K.spire(b, 0, 0, 10.8, 113, 34, 8, SLATE, ROOF_HIGH[0], finial=(0.75, 0.55, 0.2))
    g = Frame(0, 4.0, 0, ga)
    K.deep_gate(b, Frame(*g(0, 0, 15.0), ga), 2.6, 8.5, "arch", 2, 1.1, 2.6, WHITE, TRIM)
    # a hall, and the guards' houses under the wall
    plots = Plots()
    plots.add(0, 0, 46, 46, 0)
    for a, W, D, H in ((ga + math.pi, 11, 24, 10),):
        x, z = F.P(a, 35)
        K.hall(b, Frame(x, 0.6, z, a + math.pi / 2), W, D, H, S, lantern=True, porch=False)
    for a in (0.15, 0.62, 3.0, 3.5, 5.65, 6.1):
        x, z = F.P(a + 0.1, 40)
        K.house(b, Frame(x, 0.6, z, a + math.pi), 10, 8, 6.5, S)
    for a in (ga - 0.45, ga + 0.45):
        x, z = F.P(a, 32)
        K.banner(b, x, 0.6, z, 20, KINGS, 7, 4)
        x, z = F.P(a * 1.0 + (0.28 if a > ga else -0.28), 34)
        K.green(b, x, 0.6, z, 9)
    b.ao = {"reach": 14}
    return b, (170, 170), 150
