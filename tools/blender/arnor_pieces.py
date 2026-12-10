"""The realms in their days of power, for the political map of the Third Age (client/src/atlas/period.js): the cities
of Arnor and Osgiliath standing whole, before the ruin the atlas's own pieces show. Listed in make_map_free.py; same
conventions: real metres, +Y up, the front toward +Z, a base below y=0, at most 4 materials (WHITE, SLATE, PAINT,
GRASSP).

Each keeps the layout of its ruin in make_map_shadow.py (the same walls, towers, courts and streets, where the ruin
has them), so the whole city stands on the ground the map levelled for the ruin, and the one becomes the other.

Every design is original and drawn from the text only (cited in the docstrings and the catalog notes); nothing is
copied from maps, films, games or paintings.
"""
import math
import random

from make_map_free import (B, Frame, GRASSP, LIFT, PAINT, SLATE, WHITE, cone, cyl, faded, fbm, field, gable, house2,
                           mul, obox, path_wall, prism, radial, ribbon, smooth, tree)
from make_map_shadow import nz
from numenor_pieces import dome, nship, ntower

TAU = math.tau
# The Dúnedain of the North built as their kin in the South, in grey-white stone under blue-grey slate (a few roofs
# of dark red tile); a little greyer than the white of Gondor, so the two read apart on the map.
ST = (0.86, 0.84, 0.79)
STONES = [ST, ST, (0.82, 0.8, 0.75), (0.88, 0.86, 0.81), (0.8, 0.79, 0.76)]
SLATES = [(0.42, 0.47, 0.56), (0.36, 0.41, 0.5), (0.48, 0.52, 0.6), (0.4, 0.44, 0.48), (0.56, 0.34, 0.27)]
RC = (0.44, 0.49, 0.58)
DARK = (0.07, 0.06, 0.05)
PAVE = (0.62, 0.6, 0.55)
LAWN = (0.62, 0.74, 0.46)
WATER = (0.16, 0.34, 0.42)
GREENS = [(0.36, 0.52, 0.24), (0.30, 0.46, 0.22), (0.42, 0.56, 0.26), (0.27, 0.42, 0.25)]
BANNER = (0.1, 0.13, 0.28)             # the kings' banner, a field of deep blue (the stars of Elendil are too small)


def lin(a, e, n):
    return [a + (e - a) * k / (n - 1) for k in range(n)]


def ngon(cx, cz, r, n, a0=0.0, rz=None):
    rz = r if rz is None else rz
    return [(cx + r * math.cos(a0 + TAU * k / n), cz + rz * math.sin(a0 + TAU * k / n)) for k in range(n)]


def house(b, x, y, z, yaw, w, d, h, rng):
    """A town-house of the Dúnedain: grey-white walls, a steep roof of slate (now and then of red tile), gabled or
    hipped, a row of dark windows under the eaves on its street face."""
    f = Frame(x, y, z, yaw)
    house2(b, f, w, d, h, rng.choice([36, 40, 44]), WHITE, SLATE, rng.choice(STONES),
           mul(rng.choice(SLATES), rng.uniform(0.92, 1.06)), hipped=rng.random() < 0.4)
    if h > 9:
        n = max(1, int(w / 6))
        for k in range(n):
            u = -w / 2 + (k + 0.5) * w / n
            obox(b, f, u - 0.7, u + 0.7, h - 3.6, h - 1.8, d / 2, d / 2 + 0.08, PAINT, DARK)


def rtower(b, x, z, y0, r, h, roof_h=None, n=10, base=-6.0, col=ST, roof=True):
    """A round tower of the Dúnedain under a slate cone (ntower with the North's stone)."""
    return ntower(b, x, z, y0, r, h, roof=SLATE if roof else None, roof_col=RC, n=n, roof_h=roof_h, base=base,
                  wall=WHITE, wall_col=col, crenel=not roof)


def banner(b, x, y, z, h=12.0, yaw=0.0):
    """A banner on a staff: the kings' deep blue."""
    cyl(b, x, z, 0.45, y, y + h, 5, PAINT, (0.35, 0.3, 0.25), top=False)
    f = Frame(x, y + h, z, yaw)
    q = [f(0, -0.6, 0.3), f(8, -0.9, 0.3), f(8, -5.0, 0.3), f(0, -5.6, 0.3)]
    b.face(q, PAINT, BANNER, d=tuple(f.Z))
    b.face(q[::-1], PAINT, mul(BANNER, 0.8), d=tuple(-f.Z))


def lawn(c=LAWN):
    def paint(x, z, y, n):
        return GRASSP, mul(c, 0.86 + 0.14 * fbm(x, z, 50))
    return paint


def rows_along(b, rng, ways, ground, keep, placed, size=((14, 24), (11, 16)), hh=(7, 13), skip=0.28, step=(18, 26)):
    """Houses in rows along the ways [(x, z)...], facing them (the ruin's streets, roofed)."""
    for w in ways:
        for (ax, az), (bx, bz) in zip(w[:-1], w[1:]):
            L = math.hypot(bx - ax, bz - az)
            tx, tz = (bx - ax) / L, (bz - az) / L
            s_ = 8.0
            while s_ < L - 8:
                for side in (-1, 1):
                    if rng.random() < skip:
                        continue
                    wd, dp = rng.uniform(*size[0]), rng.uniform(*size[1])
                    off = 6 + dp / 2 + rng.uniform(0, 3)
                    x, z = ax + tx * s_ + tz * side * off, az + tz * s_ - tx * side * off
                    if not keep(x, z):
                        continue
                    if any(math.hypot(x - px, z - pz) < pr + max(wd, dp) * 0.55 for px, pz, pr in placed):
                        continue
                    placed.append((x, z, max(wd, dp) * 0.55))
                    # (the frontage along the way: house2's ridge runs along local Z, so the house turns side-on)
                    house(b, x, ground(x, z), z, math.atan2(tx, tz) + math.pi / 2, dp, wd, rng.uniform(*hh), rng)
                s_ += rng.uniform(*step)


# ============================================================ Annúminas
def annuminas_whole():
    """LotR Appendix A I(ii)-(iii); UT 'The Palantíri': Annúminas, Tower of the West, the city of the Kings of Arnor at
    the foot of Lake Nenuial (Evendim), as it stood until the realm was divided (TA 861) and its people went to
    Fornost: quays along the lake and two moles, a beacon-tower at the end of the longer; a ring of walls with many
    towers under slate and the great south gate between two towers; within, on a raised court, the King's House with
    its colonnade, and the Tower where the chief palantír of the North was kept; streets of houses down to the shore.
    The layout of the ruin (make_map_shadow.annuminas), roofed and whole. The lake is the map's own (+Z)."""
    b = B(1215)
    rng = random.Random(1215)

    def h(x, z):
        return 3.0 * smooth(40, -60, z) * (1 - smooth(180, 260, abs(x))) + 1.2 * nz(x, z, 0.02, 21.0)
    field(b, -300, 300, -280, 96, 30, 19, h, lawn())
    # the quays along the shore and the stairs down to the water
    shore = [(-290, 96), (-200, 100), (-100, 104), (0, 106), (100, 104), (200, 100), (290, 96)]
    path_wall(b, shore, lambda x, z: -8, 11.5, 9, WHITE, mul(ST, 0.9))
    for x in (-150, -40, 70, 180):
        for k in range(4):
            obox(b, Frame(x, 1.5 - k * 1.6, 112 + k * 3.2, 0), -6, 6, -0.8, 0.8, -1.6, 1.6, WHITE, mul(ST, 0.94))
    # two moles into the lake, the longer with its beacon-tower
    for (x0, x1, L, tw) in ((-120, -140, 120, True), (150, 160, 80, False)):
        pts = [(x0, 104), (x0 + (x1 - x0) * 0.5, 104 + L * 0.55), (x1, 104 + L)]
        path_wall(b, pts, lambda x, z: -8, 10.8, 14, WHITE, mul(ST, 0.92))
        if tw:
            rtower(b, x1, 104 + L, 2.8, 10, 30, roof_h=14)
    # boats at the quays
    for x, z, yaw in ((-80, 122, 0.4), (30, 124, -0.2), (120, 120, 0.1), (230, 116, 0.3)):
        nship(b, x, 0.2, z, yaw + math.pi / 2, 22, masts=1, sail=False, hull=(0.86, 0.84, 0.8))
    # the ring of walls with its towers
    R = [(-280, 92), (-292, 0), (-268, -110), (-200, -200), (-100, -250), (0, -262), (100, -250), (200, -200),
         (268, -110), (292, 0), (280, 92)]
    gate = [(-100, -250), (-16, -262)], [(16, -262), (100, -250)]
    for (ax, az), (bx, bz) in zip(R[:-1], R[1:]):
        if abs(ax) < 60 and abs(bx) < 110 and az < -240 or abs(bx) < 60 and abs(ax) < 110 and bz < -240:
            continue
        path_wall(b, [(ax, az), (bx, bz)], h, 16, 8, WHITE, ST, merlon=7)
    for seg in gate:
        path_wall(b, seg, h, 16, 8, WHITE, ST, merlon=7)
    for k, (x, z) in enumerate(R):
        tall = k in (2, 8, 4)
        rtower(b, x, z, h(x, z), 12 if tall else 10, 40 if tall else 24, roof_h=16 if tall else 12)
    for sx in (-1, 1):                                                       # the gate-towers
        rtower(b, sx * 22, -262, h(0, -262), 14, 36, roof_h=16)
    gf = Frame(0, h(0, -262), -262, 0)
    obox(b, gf, -10, 10, -6, 22, -6, 6, WHITE, ST)                            # the gate-house over the arch
    obox(b, gf, -5, 5, -1, 12, -6.2, -5.9, PAINT, DARK, top=False)
    obox(b, gf, -5, 5, -1, 12, 5.9, 6.2, PAINT, DARK, top=False)
    # the raised court, its stair, the King's House and its colonnade, the Tower of the Stone
    court = [(-90, -20), (90, -20), (96, -120), (-96, -120)]
    cy0 = h(0, -70) + 7.0
    prism(b, court, -6, cy0, WHITE, mul(ST, 0.9), top_col=PAVE)
    for k in range(6):
        obox(b, Frame(0, cy0 - 1.1 - k * 1.15, -14 + k * 3.0, 0), -18, 18, -0.6, 0.6, -1.5, 1.5, WHITE, mul(ST, 0.95))
    house2(b, Frame(-18, cy0, -82, math.pi / 2), 52, 110, 22, 32, WHITE, SLATE, ST, RC, hipped=True)   # the King's House
    house2(b, Frame(-18, cy0, -82, math.pi / 2), 30, 66, 34, 38, WHITE, SLATE, mul(ST, 1.02), mul(RC, 0.9))   # its hall
    for k in range(12):                                                      # the colonnade along its front
        x = -68 + k * 9
        cyl(b, x, -46, 1.6, cy0, cy0 + 16, 8, WHITE, mul(ST, 1.02), top=False)
    obox(b, Frame(-18, cy0, -46, 0), -52, 52, 16, 19, -2.2, 2.2, WHITE, mul(ST, 1.04))
    top = rtower(b, 62, -96, cy0 - 2, 15, 92, roof_h=34, n=12)                # the Tower of the Stone
    banner(b, 62, top - 4, -96, h=14)
    # the city's ways, paved, and its houses in rows along them
    ways = [[(0, 100), (0, 30), (0, -14)], [(0, -126), (0, -258)], [(-280, 50), (-90, 40), (90, 40), (280, 50)],
            [(-250, -60), (-100, -150), (100, -150), (250, -60)]]
    for w in ways:
        ribbon(b, w, 9, h, PAINT, PAVE, lift=0.5, step=8)
    placed = [(0, -70, 110), (62, -96, 22)]
    rows_along(b, rng, ways, lambda x, z: h(x, z) - 1,
               lambda x, z: math.hypot(x / 285, (z + 80) / 180) <= 1.0 and z <= 92, placed)
    for _ in range(40):                                                      # trees in the gardens behind
        x, z = rng.uniform(-260, 260), rng.uniform(-230, 80)
        if math.hypot(x / 270, (z + 80) / 170) > 1.0 or any(math.hypot(x - px, z - pz) < pr + 5 for px, pz, pr in placed):
            continue
        tree(b, x, h(x, z), z, rng.uniform(10, 15), rng.uniform(4, 6), rng.choice(GREENS), kind=rng.choice(["round", "tall"]))
    return b, (600, 520), 140


# ============================================================ Fornost
def fornost_whole():
    """LotR Appendix A I(iii)-(iv), Prologue: Fornost Erain, Norbury of the Kings, on the North Downs, the seat of the
    kings of Arthedain from the division (TA 861) until the Witch-king took it (TA 1974): the ring wall about the
    crown of the down with its gate toward the road from the south, towers along it under slate, the kings' hall and
    keep, a tall tower, the houses of the city within. The layout of the ruin (make_map_shadow.fornost), whole."""
    b = B(1216)
    rng = random.Random(1216)

    def down(r, a):
        x, z = r * math.cos(a), r * math.sin(a)
        lobes = 1 + 0.14 * math.sin(3 * a + 0.7) + 0.07 * math.sin(7 * a + 2.1)
        return (70 * (1 - smooth(110, 430 * lobes / 1.14, r))
                + (5 * nz(x, z, 0.02, 91.0) + 2.5 * nz(x, z, 0.06, 92.0)) * (1 - smooth(300, 425, r)))

    def hill(x, z):
        return down(math.hypot(x, z), math.atan2(z, x))
    radial(b, 0, 0, 430, 0, 96, hill, lawn((0.6, 0.72, 0.44)),
           rings=[0, 30, 60, 90, 120] + list(range(140, 431, 16)))
    # the ring wall, its gate to the south (+Z) between two towers, towers along it
    ring = ngon(0, 0, 150, 20, 0.0)
    gi = min(range(20), key=lambda k: math.hypot(ring[k][0], ring[k][1] - 150))         # (the vertex due +Z)
    path_wall(b, [ring[(gi + 1 + k) % 20] for k in range(19)], hill, 15, 8, WHITE, ST, merlon=7)
    path_wall(b, [ring[(gi - 1) % 20], (14, 150)], hill, 15, 8, WHITE, ST, merlon=7)
    path_wall(b, [(-14, 150), ring[(gi + 1) % 20]], hill, 15, 8, WHITE, ST, merlon=7)
    for sx in (-1, 1):
        rtower(b, sx * 20, 149, hill(sx * 20, 149), 10, 26, roof_h=12)
    gf = Frame(0, hill(0, 149), 149, 0)
    obox(b, gf, -10, 10, -6, 20, -5, 5, WHITE, ST)
    obox(b, gf, -5, 5, -1, 11, 4.9, 5.2, PAINT, DARK, top=False)
    for k, (x, z) in enumerate(ring):
        if k % 4 == 1:
            rtower(b, x, z, hill(x, z), 9, 22, roof_h=11, n=8)
    # the kings' hall on the crown, the keep, the tall tower
    house2(b, Frame(0, hill(0, -10) - 2, -10, 0.2 + math.pi / 2), 46, 70, 20, 34, WHITE, SLATE, ST, RC, hipped=True)
    top = rtower(b, 56, -54, hill(56, -54), 13, 52, roof_h=24, n=12)
    banner(b, 56, top - 3, -54, h=12)
    rtower(b, -70, 60, hill(-70, 60), 11, 30, roof_h=14)
    # the way up from the gate, and the houses of the city
    ribbon(b, [(0, 150), (0, 80), (0, 20)], 9, hill, PAINT, PAVE, lift=0.5, step=8)
    placed = [(0, -10, 48), (56, -54, 16), (-70, 60, 14)]
    for k in range(90):
        x, z = rng.uniform(-125, 125), rng.uniform(-125, 125)
        w, d = rng.uniform(14, 24), rng.uniform(11, 16)
        if math.hypot(x, z) > 128 or any(math.hypot(x - px, z - pz) < pr + max(w, d) * 0.6 for px, pz, pr in placed):
            continue
        if abs(x) < 12 and z > 20:
            continue
        placed.append((x, z, max(w, d) * 0.6))
        house(b, x, hill(x, z) - 2, z, rng.choice([0, math.pi / 2]) + rng.uniform(-0.3, 0.5), d, w, rng.uniform(6, 11), rng)
    # trees on the down outside the walls
    for _ in range(60):
        a, r = rng.uniform(0, TAU), rng.uniform(190, 380)
        x, z = r * math.cos(a), r * math.sin(a)
        if abs(x) < 20 and z > 0:
            continue
        tree(b, x, hill(x, z), z, rng.uniform(10, 15), rng.uniform(4, 6.5), rng.choice(GREENS))
    return b, (860, 860), 140


# ============================================================ Amon Sûl
def amon_sul():
    """FR I-11 'A Knife in the Dark', LotR Appendix A I(iii): the great watch-tower the Men of the West built on
    Weathertop, Amon Sûl, where the chief palantír of the North was kept, before it was burned and broken (TA 1409):
    the ring of walls about the hill's flattened top (where the ruin's stonework lies), towers along it under slate,
    a gap toward the path up from the dell; within, a hall and the great tower, tall and round, the chamber of the
    seeing-stone under its crown. The summit is y = 0 (the hill is the atlas's landform, landforms.js amonSul)."""
    b = B(1213)
    rng = random.Random(1213)
    prism(b, ngon(0, 0, 50, 26), -6, 0.6, WHITE, mul(ST, 0.9), top_col=PAVE)          # the paved top
    ring = ngon(0, 0, 52, 26, 0.1)
    gap = [k for k, (x, z) in enumerate(ring) if -0.5 < math.atan2(z, x) < 0.0]
    for k in range(26):
        if k in gap:
            continue
        path_wall(b, [ring[k], ring[(k + 1) % 26]], lambda x, z: 0.0, 13, 7, WHITE, ST, merlon=6)
    for k in range(7):
        a = TAU * k / 7 + 0.3
        rtower(b, 52 * math.cos(a), 52 * math.sin(a), 0, 6.5, 20, roof_h=10, n=8)
    gable(b, Frame(-22, 0, 14, 0.4), 16, 30, 10, 38, WHITE, SLATE, ST, RC)          # a hall within
    # the great tower: a battered foot, the shaft, a corbelled gallery, the stone's chamber, a tall slate cone
    cyl(b, 0, 0, 19, -6, 10, 14, WHITE, mul(ST, 0.92), top=False)
    top = rtower(b, 0, 0, 10, 16, 78, roof_h=36, n=14)
    for k in range(14):                                                    # the chamber's windows under the gallery
        a = TAU * (k + 0.5) / 14
        f = Frame(15.2 * math.sin(a), 0, 15.2 * math.cos(a), a)
        obox(b, f, -1.0, 1.0, 72, 79, -0.3, 0.3, PAINT, DARK, top=False)
    banner(b, 0, top - 2, 0, h=10)
    return b, (170, 170), 130


# ============================================================ Tharbad
def tharbad_whole():
    """UT 'The History of Galadriel and Celeborn' (and its notes on Tharbad), LotR Appendix A: Tharbad, the fortified
    town and river-port at the crossing of the Greyflood, maintained by Arnor and Gondor together, before the floods
    ruined it (TA 2912): the long bridge of many arches with its cutwaters and parapets, the raised causeways out over
    the fens either side, the bridge-towers at either head; the walled towns on both banks with their quays and
    boats. The layout of the ruin (make_map_shadow.tharbad), whole. The river along X, the bridge along Z."""
    b = B(1217)
    rng = random.Random(1217)
    RW, SK, QW = 70.0, 0.284, 38.0

    def zr(x, z):
        return z + SK * x

    def h(x, z):
        az = abs(zr(x, z))
        bank = 2.6 * smooth(RW - 4, RW + 18, az) + 3.0 * smooth(110, 200, az) * (1 - smooth(260, 330, az))
        return max(0.0, bank + 1.4 * nz(x, z, 0.015, 31.0) * smooth(RW, RW + 30, az)) * (1 - smooth(330, 340, az))
    field(b, -450, 450, -340, 340, 60, 46, h, lambda x, z, y, n: (GRASSP, mul((0.56, 0.68, 0.4), 0.86 + 0.14 * fbm(x, z, 40)))
          if abs(zr(x, z)) > RW - 6 else (PAINT, WATER))
    # the bridge: piers with pointed cutwaters, round arches between, the deck and parapets
    DECK, SPR, W = 15.0, 4.0, 16.0
    piers = [k * 20.0 for k in range(-4, 5)]
    for pz in piers:
        obox(b, Frame(0, 0, pz, 0), -W / 2, W / 2, -3, DECK, -3, 3, WHITE, mul(ST, 0.86))
        for s in (-1, 1):
            prism(b, [(s * W / 2, pz - 3), (s * (W / 2 + 5.5), pz), (s * W / 2, pz + 3)], -3, SPR + 3, WHITE, mul(ST, 0.8))
            cone(b, s * (W / 2 + 1.5), pz, 3.6, SPR + 3, SPR + 6.5, 4, WHITE, mul(ST, 0.86))
    spans = list(zip([-RW - 10] + piers, piers + [RW + 10]))
    for za, zb in spans:
        z0, z1 = za + 3, zb - 3
        half, zm = (z1 - z0) / 2, (z0 + z1) / 2
        n = 7
        for i in range(n):
            u0, u1 = z0 + (z1 - z0) * i / n, z0 + (z1 - z0) * (i + 1) / n
            tt = ((u0 + u1) / 2 - zm) / half
            soff = SPR + min(half, DECK - 3 - SPR) * math.sqrt(max(0.0, 1 - tt * tt))
            obox(b, Frame(0, 0, (u0 + u1) / 2, 0), -W / 2, W / 2, soff, DECK, -(u1 - u0) / 2, (u1 - u0) / 2, WHITE,
                 mul(ST, 0.9))
    for s in (-1, 1):                                                       # parapets the length of the bridge
        obox(b, Frame(s * (W / 2 - 0.6), 0, 0, 0), -0.6, 0.6, DECK, DECK + 2.2, -RW - 10, RW + 10, WHITE, mul(ST, 0.96))
    # the causeways over the fens
    for s in (-1, 1):
        for k in range(14):
            z0 = s * (RW + 10 + k * 18)
            hh = DECK - k * 0.75
            obox(b, Frame(0, 0, z0 + s * 9, 0), -9, 9, -3, hh, -9.2, 9.2, WHITE, mul(ST, 0.8 + 0.05 * math.sin(k * 1.3)))
            for xs_ in (-8.4, 8.4):
                obox(b, Frame(xs_, 0, z0 + s * 9, 0), -0.6, 0.6, hh, hh + 1.6, -9.2, 9.2, WHITE, mul(ST, 0.94))
        ribbon(b, [(0, s * (RW + 10)), (0, s * (RW + 262))], 14, lambda x, z, s=s: DECK - (abs(z) - RW - 10) / 18 * 0.75 - LIFT,
               PAINT, PAVE, lift=0.3, step=18)
    # the bridge-towers at either head, square under slate, the way through them
    for s in (-1, 1):
        for xs_ in (-15, 15):
            rtower(b, xs_, s * (RW + 16), 0, 7.5, 30, roof_h=12, n=8)
        obox(b, Frame(0, 0, s * (RW + 16), 0), -15, 15, 18, 26, -5, 5, WHITE, ST)
    # the towns on both banks: walls with towers, quays, streets of houses
    for s in (-1, 1):
        wall = [(-250, s * (RW + 22)), (-300, s * 200), (-260, s * 300), (-60, s * 318), (60, s * 318), (260, s * 300),
                (300, s * 200), (250, s * (RW + 22))]
        wall = [(x, z - SK * x) for x, z in wall]
        path_wall(b, wall, h, 12, 5, WHITE, ST, merlon=6)
        for x, z in wall[1:-1]:
            rtower(b, x, z, h(x, z), 7, 18, roof_h=9, n=8)
        for x in range(-240, 250, 40):                                       # quays
            if abs(x) < 30:
                continue
            obox(b, Frame(x, 0, s * (QW + 1.5) - SK * x, -math.atan(SK)), -18, 18, -3, 2.6, -2, 2, WHITE, mul(ST, 0.78))
        for x in (-200, -110, 90, 180):                                      # boats at the quays
            nship(b, x, 0.3, s * (QW - 6) - SK * x, -math.atan(SK) + math.pi / 2, 18, sail=False, hull=(0.8, 0.74, 0.62))
        streets = [[(-230, s * 120), (230, s * 120)], [(-230, s * 220), (230, s * 220)], [(0, s * (RW + 30)), (0, s * 300)]]
        streets = [[(x, z - SK * x) for x, z in st] for st in streets]
        for st in streets:
            ribbon(b, st, 8, h, PAINT, PAVE, lift=0.5, step=10)
        placed = [(0, s * (RW + 16), 26)]
        rows_along(b, rng, streets, lambda x, z: h(x, z) - 1,
                   lambda x, z, s=s: abs(x) < 265 and RW + 26 < s * zr(x, z) < 300, placed,
                   size=((12, 20), (10, 14)), hh=(5, 9), skip=0.2, step=(15, 21))
        for _ in range(26):
            x, z = rng.uniform(-420, 420), s * rng.uniform(RW + 8, 330)
            z -= SK * x
            if abs(x) < 300 and abs(zr(x, z)) < 318 or abs(z) > 335:
                continue
            tree(b, x, h(x, z), z, rng.uniform(8, 13), rng.uniform(3.5, 5.5), rng.choice(GREENS))
    return b, (900, 680), 40


# ============================================================ Osgiliath
def osgiliath_whole():
    """LotR Appendix A I(iv); RotK V-4: Osgiliath, the Citadel of the Stars, chief city of Gondor in its days of
    power, on both banks of the Great River, before the Kin-strife burned it and its Dome of Stars fell (TA 1437):
    the great stone bridge from bank to bank with towers at its heads and a gate-tower at its middle; quays along the
    river; walled quarters on both banks with streets of houses, towers and domed halls, colonnades up from the
    bridge-heads; the Dome of Stars where the palantír was kept. The layout of the ruin (make_map_shadow.osgiliath),
    whole. The river along Z."""
    b = B(1214)
    rng = random.Random(1214)
    WH = (0.92, 0.91, 0.88)
    b.face([(-118, 0.3, -420), (118, 0.3, -420), (118, 0.3, 420), (-118, 0.3, 420)], PAINT, WATER, d=(0, 1, 0))

    def g(x, z):
        return 1.2 + 0.8 * fbm(x, z, 90) if abs(x) > 124 else 0.0
    for side in (-1, 1):
        x0, x1 = sorted((side * 120, side * 660))
        field(b, x0, x1, -420, 420, 24, 30, faded(lambda x, z: g(x, z), x0 - 400 if side > 0 else x0, x1 + 400 if side < 0 else x1, -420, 420, 40),
              lambda x, z, y, n: (GRASSP, mul((0.6, 0.7, 0.44), 0.86 + 0.14 * fbm(x, z, 40))))
        obox(b, Frame(side * 118, 0, 0, 0), -5, 5, -6, 4.5, -320, 320, WHITE, mul(WH, 0.82))   # the quays
    # the great bridge: piers, arches, the deck with its parapets, a gate-tower at its middle
    DECK = 19.0
    for k in range(-5, 6):
        x = k * 23
        obox(b, Frame(x, 0, 0, 0), -4.5, 4.5, -6, DECK, -13, 13, WHITE, mul(WH, 0.84))
        for s in (-1, 1):
            prism(b, [(x - 4.5, s * 13), (x, s * 19), (x + 4.5, s * 13)], -4, 8, WHITE, mul(WH, 0.8))
    for k in range(-5, 5):
        x0 = k * 23 + 4.5
        n = 5
        for i in range(n):
            u0, u1 = x0 + 14 * i / n, x0 + 14 * (i + 1) / n
            t = ((u0 + u1) / 2 - (x0 + 7)) / 7
            soff = 6 + 8 * math.sqrt(max(0.0, 1 - t * t))
            obox(b, Frame((u0 + u1) / 2, 0, 0, 0), -(u1 - u0) / 2, (u1 - u0) / 2, soff, DECK, -12, 12, WHITE, mul(WH, 0.9))
    for s in (-1, 1):
        obox(b, Frame(0, 0, s * 12, 0), -125, 125, DECK, DECK + 2.4, -0.7, 0.7, WHITE, mul(WH, 0.96))
    obox(b, Frame(0, 0, 0, 0), -10, 10, DECK, DECK + 22, -14, 14, WHITE, WH, top=False)          # the mid-bridge gate
    house2(b, Frame(0, DECK + 22, 0, 0), 20, 28, 0.1, 36, WHITE, SLATE, WH, RC, base=0.0, hipped=True)
    for s in (-1, 1):
        rtower(b, s * 128, 18, 0, 10, 40, roof_h=16, col=WH)                  # the bridge-head towers
        rtower(b, s * 128, -18, 0, 10, 40, roof_h=16, col=WH)
    # the walled quarters
    for side in (-1, 1):
        wall = [(side * 135, -400), (side * 640, -400), (side * 650, 0), (side * 640, 400), (side * 135, 400)]
        path_wall(b, wall, lambda x, z: 0.0, 18, 7, WHITE, WH, merlon=8)
        for x, z in wall[1:-1] + [(side * 390, -404), (side * 390, 404), (side * 645, -200), (side * 645, 200)]:
            rtower(b, x, z, 0, 11, 30, roof_h=14, col=WH)
        # colonnades along the street up from the bridge-head
        for row in (-22, 22):
            for k in range(10):
                x = side * (170 + k * 26)
                cyl(b, x, row, 2.6, -1, 30, 8, WHITE, mul(WH, 1.02), top=False)
            obox(b, Frame(side * 287, 0, row, 0), -125, 125, 30, 34, -3, 3, WHITE, mul(WH, 1.04))
        ribbon(b, [(side * 130, 0), (side * 630, 0)], 30, lambda x, z: 0.0, PAINT, PAVE, lift=0.4, step=20)
        # domed halls and tall towers
        for k in range(3):
            x, z = side * rng.uniform(260, 540), rng.choice([-1, 1]) * rng.uniform(120, 320)
            cyl(b, x, z, 32, -4, 28, 16, WHITE, WH, top=False)
            dome(b, x, 28, z, 32, SLATE, (0.36, 0.58, 0.52) if k % 2 else RC, n=16)
        for k in range(2):
            x, z = side * rng.uniform(250, 560), rng.choice([-1, 1]) * rng.uniform(80, 300)
            rtower(b, x, z, 0, 12, rng.uniform(56, 74), roof_h=26, col=WH)
        streets = [[(side * 150, z), (side * 620, z)] for z in (-300, -170, 120, 250)] + \
                  [[(side * x, -380), (side * x, -40)] for x in (300, 470)] + [[(side * x, 40), (side * x, 380)] for x in (300, 470)]
        for st in streets:
            ribbon(b, st, 9, lambda x, z: 0.0, PAINT, PAVE, lift=0.5, step=20)
        placed = [(220, 30, 62)] if side > 0 else []          # (the Dome of Stars' ground)
        rows_along(b, rng, streets, lambda x, z: 0.0,
                   lambda x, z: 140 < abs(x) < 630 and abs(z) < 390 and abs(z) > 34, placed,
                   size=((16, 26), (12, 18)), hh=(8, 16), skip=0.22, step=(18, 26))
        for _ in range(30):
            x, z = side * rng.uniform(150, 640), rng.uniform(-400, 400)
            if abs(z) < 30 or any(math.hypot(x - px, z - pz) < pr + 6 for px, pz, pr in placed):
                continue
            tree(b, x, 0, z, rng.uniform(10, 15), rng.uniform(4, 6), rng.choice(GREENS), kind=rng.choice(["round", "tall"]))
    # the Dome of Stars
    cyl(b, 220, 30, 54, -4, 44, 20, WHITE, WH, top=False)
    for k in range(20):                                                      # pilasters about the drum
        a = TAU * (k + 0.5) / 20
        obox(b, Frame(220 + 54 * math.sin(a), 0, 30 + 54 * math.cos(a), a), -1.6, 1.6, -4, 46, -0.6, 1.4, WHITE, mul(WH, 1.04))
    dome(b, 220, 44, 30, 54, SLATE, (0.2, 0.27, 0.5), n=20)
    cyl(b, 220, 30, 6, 44 + 54 * 0.98, 44 + 54 + 10, 8, WHITE, WH)
    return b, (1320, 1000), 110
