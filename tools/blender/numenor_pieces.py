"""Hero pieces of Númenor in the Second Age (SA 1600, the One Ring forged; SA 3300, Sauron in Númenor): the Meneltarma
with the Hallow of Eru, Armenelos the City of the Kings, the havens of Rómenna, Andúnië and Eldalondë, Calmindon on Tol
Uinen, the fisher-town of Nindamos, Ondosto by the quarries, the towers of Oromet and of Tar-Meneldur, the White House of
Erendis and Hallatan's house at Hyarastorni, and Aldarion's haven of Vinyalondë in Middle-earth.

Listed in make_map_numenor.py; same conventions as make_map_free.py: real metres, +Y up, the front (gate, sea, low
ground) toward +Z, a base below y=0, at most 4 materials a piece.

Every design is original and drawn from the text only (cited in each docstring and in the catalog notes: UT "A
Description of Númenor" and "Aldarion and Erendis", the Akallabêth, The Nature of Middle-earth); nothing is copied from
maps, films, games or paintings.
"""
import math

from mathutils import Vector

from make_map_free import (B, Elf, Frame, GOLD, GRASSP, LIFT, PAINT, ROCK, SLATE, STONE, THATCH, TIMBER, TURF, WHITE,
                           beam, circle, cone, cyl, faded, fbm, field, frustum, gable, hip, house2, ico, mallorn, mul,
                           obox, path_wall, prism, radial, revolve, ribbon, ring_wall, smooth, swan_ship, tree)

# The Númenóreans' palette: white stone, roofs of blue-grey slate, the gold of Armenelos the Golden (Akallabêth).
W = (0.93, 0.92, 0.89)            # white walls
RC = (0.6, 0.65, 0.72)            # slate roofs
GC = (1.0, 0.9, 0.62)             # gold
SEA = (0.16, 0.34, 0.42)
GREENS = [(0.36, 0.52, 0.24), (0.30, 0.46, 0.22), (0.42, 0.56, 0.26), (0.27, 0.42, 0.25)]
PINES = [(0.22, 0.36, 0.22), (0.2, 0.32, 0.2), (0.25, 0.4, 0.24)]
OAKS = [(0.34, 0.5, 0.22), (0.3, 0.46, 0.2), (0.38, 0.52, 0.24)]
DARK = (0.07, 0.06, 0.05)
NUMEN = Elf(wall_col=W, roof_col=(0.2, 0.25, 0.27), terrace_col=(0.78, 0.77, 0.73), trim=PAINT, trim_col=(0.9, 0.62, 0.2))


# ============================================================ shared parts
def _paint(rock=(0.58, 0.56, 0.52), grass=(0.72, 0.82, 0.56), steep=0.72, sand=None, wl=None, rock_mat=PAINT,
           grass_mat=GRASSP):
    """Ground paint: grass on the flat, rock on the steep, sand at the water's edge. Rock in PAINT must be dark (linear)."""
    def paint(x, z, y, n):
        v = 0.9 + 0.14 * fbm(x, z, 30, 3, 4.0)
        if sand and wl is not None and y < wl + 2.5:
            return PAINT, mul(sand, v * 0.55)
        if n.y < steep:
            if rock_mat == ROCK:
                return ROCK, mul(rock, (0.6 + 0.4 * n.y) * v)
            return PAINT, mul(rock, (0.6 + 0.4 * n.y) * v * 0.3)
        return grass_mat, mul(grass, v)
    return paint


def _sea(b, E, z0, wl=2.0, x0=None, x1=None):
    """The sea's surface from z0 out to the piece's front edge."""
    x0 = -E if x0 is None else x0
    x1 = E if x1 is None else x1
    b.face([(x0, wl, z0), (x1, wl, z0), (x1, wl, E), (x0, wl, E)], PAINT, SEA, d=(0, 1, 0))


def dome(b, x, y, z, r, mat, col, n=12, rise=1.0, drum=0.0):
    """A dome on an optional drum: faceted, its crown closed."""
    prof = [(r, 0)]
    if drum:
        prof.append((r, drum))
    for k in range(1, 6):
        a = k / 5 * math.pi / 2
        prof.append((r * math.cos(a), drum + r * rise * math.sin(a)))
    prof[-1] = (0, drum + r * rise)
    revolve(b, x, y, z, prof, n, mat, col, shade=0.14)


def ntower(b, x, z, y0, r, h, roof=SLATE, roof_col=RC, n=10, roof_h=None, base=-6.0, wall=WHITE, wall_col=W,
           crenel=False):
    """A round Númenórean tower: a slightly tapering white shaft, a corbelled walk near the top, a cone roof."""
    frustum(b, circle(x, z, r, n), circle(x, z, r * 0.92, n), y0 + base, y0 + h, wall, wall_col, top=crenel)
    revolve(b, x, y0 + h - r * 0.4, z, [(r * 0.92, 0), (r * 1.14, r * 0.4), (r * 1.14, r * 0.62), (r * 0.92, r * 0.62)],
            n, wall, mul(wall_col, 1.03))
    if roof is None:
        return y0 + h
    cone(b, x, z, r * 1.16, y0 + h + r * 0.62, y0 + h + r * 0.62 + (roof_h or r * 2.4), n, roof, roof_col)
    return y0 + h + r * 0.62 + (roof_h or r * 2.4)


def nhouse(b, x, y, z, yaw, w, d, h, hipped=None, roof=SLATE, rc=RC, wc=W, rng=None):
    """A white house with a slate roof (gable or hipped)."""
    if hipped is None:
        hipped = rng.random() < 0.4 if rng else False
    house2(b, Frame(x, y, z, yaw), w, d, h, 34 if hipped else 40, WHITE, roof, wc, rc, hipped=hipped)


def nship(b, x, y, z, yaw, L, masts=1, sail=True, hull=(0.9, 0.89, 0.86), sail_col=(0.97, 0.96, 0.93),
          stripe=(0.2, 0.26, 0.34), mat=PAINT):
    """A ship of Númenor (UT, Aldarion and Erendis: the Venturers' great ships): a long white hull with a raised stern
    and a high prow, a dark strake, one to three masts with square sails (or bare yards), a gold-tipped mast-head."""
    f = Frame(x, y, z, yaw)
    Bm = L * 0.12
    st = [(-0.5, 0.25, 4.4), (-0.4, 0.8, 3.8), (-0.2, 1.0, 3.0), (0.1, 1.0, 2.8), (0.32, 0.8, 3.0), (0.46, 0.4, 3.8),
          (0.53, 0.0, 5.2)]
    rows = []
    for a, hb, sheer in st:
        w = a * L
        rows.append([f(-Bm * hb, sheer, w), f(-Bm * hb * 0.85, 0.2, w), f(0, -1.6 * max(hb, 0.2), w),
                     f(Bm * hb * 0.85, 0.2, w), f(Bm * hb, sheer, w)])
    cen = f(0, 0.5, 0)
    for i in range(len(rows) - 1):
        for j in range(4):
            q = [rows[i][j], rows[i][j + 1], rows[i + 1][j + 1], rows[i + 1][j]]
            b.face(q, mat, stripe if j in (1, 2) else mul(hull, 0.92 + 0.06 * (j in (0, 3))), away=cen)
        b.face([rows[i][0], rows[i + 1][0], rows[i + 1][4], rows[i][4]], mat, (0.55, 0.42, 0.28), d=(0, 1, 0))
    obox(b, f, -Bm * 0.7, Bm * 0.7, 3.6, 6.4, -0.5 * L + 1, -0.32 * L, mat, mul(hull, 0.95))      # the stern-castle
    for k in range(masts):
        w = (k - (masts - 1) / 2) * L * 0.26
        mh = L * (0.6 if k == masts // 2 else 0.48)
        p0, p1 = f(0, 2.5, w), f(0, 2.5 + mh, w)
        cyl(b, p0.x, p0.z, 0.3 + L * 0.006, p0.y, p1.y, 6, mat, (0.4, 0.3, 0.22), top=False)
        ico(b, tuple(p1), 0.5 + L * 0.008, mat, GC, jitter=0.01)
        sw = L * (0.34 if k == masts // 2 else 0.28)
        if sail:
            lo, hi = 2.5 + mh * 0.3, 2.5 + mh * 0.92
            grid = []
            for i in range(3):
                v = i / 2
                yy = lo + (hi - lo) * v
                grid.append([f(sw * (u - 0.5), yy, w + 0.6 + L * 0.04 * math.sin(math.pi * u) * math.sin(math.pi * (0.2 + 0.6 * v)))
                             for u in (0.0, 0.25, 0.5, 0.75, 1.0)])
            for i in range(2):
                for j in range(4):
                    q = [grid[i][j], grid[i][j + 1], grid[i + 1][j + 1], grid[i + 1][j]]
                    b.face(q, mat, mul(sail_col, 0.94 + 0.06 * math.sin(j)), d=tuple(f.Z))
                    b.face(q[::-1], mat, mul(sail_col, 0.8), d=tuple(-f.Z))
        else:
            beam(b, f(-sw / 2, 2.5 + mh * 0.85, w), f(sw / 2, 2.5 + mh * 0.85, w), 0.3, mat, (0.4, 0.3, 0.22))


def sheep(b, x, y, z, rng, s=1.0):
    """A sheep at map scale: a woolly lump and a dark head."""
    ico(b, (x, y + 1.4 * s, z), 1.5 * s, PAINT, (0.86, 0.84, 0.78), squash=(1.3, 0.8, 0.9), jitter=0.1)
    a = rng.uniform(0, math.tau)
    ico(b, (x + 1.7 * s * math.cos(a), y + 1.6 * s, z + 1.7 * s * math.sin(a)), 0.55 * s, PAINT, (0.12, 0.1, 0.09), jitter=0.05)


def white_tree(b, x, y, z, h, rng, bloom=True):
    """Nimloth the Fair, the White Tree of the King's court (Akallabêth): a pale grey-white trunk, spreading boughs,
    a crown of white blossom (or dark leaves, out of flower)."""
    bark = (0.66, 0.66, 0.64)
    cyl(b, x, z, h * 0.05, y - 2, y + h * 0.45, 7, PAINT, bark, top=False)
    for k in range(5):
        a = k * math.tau / 5 + rng.uniform(-0.2, 0.2)
        beam(b, (x, y + h * 0.38, z), (x + h * 0.26 * math.cos(a), y + h * 0.62, z + h * 0.26 * math.sin(a)), h * 0.018,
             PAINT, bark)
    cols = [(0.98, 0.98, 0.97), (0.93, 0.94, 0.95), (1.0, 0.99, 0.96)] if bloom else [(0.12, 0.2, 0.12)]
    ico(b, (x, y + h * 0.72, z), h * 0.36, PAINT, rng.choice(cols), squash=(1.1, 0.62, 1.1), sub=1, jitter=0.18)
    for k in range(5):
        a = k * math.tau / 5 + 0.4
        ico(b, (x + h * 0.27 * math.cos(a), y + h * 0.66, z + h * 0.27 * math.sin(a)), h * 0.17, PAINT, rng.choice(cols),
            squash=(1, 0.7, 1), jitter=0.2)


# ============================================================ the Meneltarma
# Model metres for a terrain-scale piece (settlements.js SCALE_OVERRIDE 0.009 km/m all ways, the map's 9x relief): its
# height is the mountain's own (3,000 ft above the plain, NoME XIII); its breadth is drawn about a ninth of life so the
# whole reads at the relief's exaggeration, as the terrain's own peaks do.
MT_H = 914.0
MT_R = 1750.0
# The five roots, the Tarmasundar, toward the five regions (UT): model +X east, +Z south.
ROOTS = [(-0.05, -1.0, 1.0), (-0.98, -0.2, 0.95), (-0.72, 0.7, 0.9), (0.7, 0.72, 0.9), (0.96, -0.28, 0.95)]


def mt_surface(x, z):
    r = math.hypot(x, z)
    a = math.atan2(z, x)
    wob = 1 + 0.05 * math.sin(5 * a + 0.7) + 0.04 * fbm(x, z, 260, 3, 3.0)
    rr = r / wob
    if rr < 120:                                    # the Hallow: a broad summit, flattened and a little sunken (UT)
        h = MT_H - 16 * (1 - (rr / 120) ** 2) + 3 * smooth(100, 120, rr)
    elif rr < 430:                                  # near the summit the sides grow steep (UT)
        t = (rr - 120) / 310
        h = MT_H + 3 - 520 * t ** 1.15
    else:                                           # the gentle base
        h = (MT_H - 517) * math.exp(-((rr - 430) / 250) ** 1.1)
    for dx, dz, k in ROOTS:                         # the roots run out far, falling gently, grassy (UT)
        L = math.hypot(dx, dz)
        ux, uz = dx / L, dz / L
        d = x * ux + z * uz
        if d <= 0:
            continue
        p = abs(-x * uz + z * ux)
        w = 60 + 0.12 * d
        hr = k * 520 * math.exp(-(d / 900) ** 1.4) * math.exp(-(p / w) ** 2)
        h = max(h, hr)
    h += 9 * fbm(x, z, 120, 3, 5.0) * smooth(1700, 600, r)
    # the valley of Noirinan between the south-west and south-east roots, sunk a little before the tombs
    h -= 26 * math.exp(-((x / 160) ** 2 + ((z - 640) / 260) ** 2))
    # the rim sinks under the plain, so the map's own ground meets the roots in a ragged line, not a plinth's edge
    return h * smooth(MT_R, MT_R * 0.8, r) - 120 * smooth(MT_R * 0.55, MT_R * 0.95, r)


def meneltarma():
    """UT 'A Description of Númenor'; NoME XIII; Akallabêth: the Meneltarma, the Pillar of Heaven, at the centre of the
    island, 3,000 ft above the plain. Its base gentle and grassy, spreading in five long roots (the Tarmasundar)
    toward the five regions; near the top steep and hard to climb; the summit flattened and a little sunken, broad
    enough for a multitude, unbuilt and open to the sky: the Hallow of Eru. The kings' road climbs it in a spiral from
    the south to the summit's lip on the north. Noirinan, the Valley of the Tombs, lies between the south-west and
    south-east roots: the kings' tombs cut in the rock of the mountain's foot, the Siril's spring below them.
    Original design."""
    b = B(9601)
    rng = b.rng

    def paint(x, z, y, n):
        v = 0.9 + 0.12 * fbm(x, z, 90, 3, 4.0)
        if n.y < 0.5 and y > 300:
            return ROCK, mul((1.0, 0.98, 0.94), (0.72 + 0.3 * n.y) * v)
        hi = smooth(400, 880, y)
        return GRASSP, mul((0.92 - 0.1 * hi, 0.9 - 0.04 * hi, 0.5), v)
    rings = [0, 40, 80, 105, 120, 140, 165, 190, 220, 250, 285, 320, 360, 400, 430, 470, 520, 580, 650, 730, 820, 920,
             1030, 1150, 1280, 1420, 1580, MT_R]
    radial(b, 0, 0, MT_R, 0, 180, mt_surface, paint, rings=rings)

    # --- the kings' road: from the southern foot up the vale of Noirinan, then a spiral ledge round the pillar from
    # the south (+Z) to the summit's lip on the north (-Z), climbing a turn and a half
    road = [(0.0, 1650.0 - 75 * k) for k in range(15)]                   # the approach up the valley
    for x, z in road:
        pass
    ribbon(b, road, 26, mt_surface, PAINT, (0.62, 0.6, 0.55), lift=0.8, step=40)
    turns, n = 1.5, 120
    y0, y1 = mt_surface(0, 560) + 4, MT_H + 2
    prev = None
    for k in range(n + 1):
        t = k / n
        th = math.pi / 2 + t * turns * math.tau                           # from +Z (south), turning west, round to -Z
        y = y0 + (y1 - y0) * t ** 0.92
        # the radius where the mountain stands at the road's height: the ledge's inner edge sits in the slope
        lo, hi = 110.0, 1100.0
        for _ in range(26):
            mid = (lo + hi) / 2
            if mt_surface(mid * math.cos(th), mid * math.sin(th)) > y:
                lo = mid
            else:
                hi = mid
        rr = lo
        cur = (th, rr, y)
        if prev:
            (ta, ra, ya), (tb, rb, yb) = prev, cur
            pin = [(ra - 10) * math.cos(ta), ya, (ra - 10) * math.sin(ta)], [(rb - 10) * math.cos(tb), yb, (rb - 10) * math.sin(tb)]
            pout = [(ra + 22) * math.cos(ta), ya, (ra + 22) * math.sin(ta)], [(rb + 22) * math.cos(tb), yb, (rb + 22) * math.sin(tb)]
            b.face([pin[0], pout[0], pout[1], pin[1]], WHITE, (0.86, 0.84, 0.8), d=(0, 1, 0))
            # the ledge's built face, down to the slope below it
            ga = mt_surface(pout[0][0], pout[0][2]) - 6
            gb = mt_surface(pout[1][0], pout[1][2]) - 6
            b.face([pout[0], pout[1], (pout[1][0], min(gb, yb - 4), pout[1][2]), (pout[0][0], min(ga, ya - 4), pout[0][2])],
                   WHITE, (0.7, 0.69, 0.66), away=(0, (ya + yb) / 2, 0))
            # a low parapet on the outer edge
            if k % 2 == 0:
                obox(b, Frame((pout[0][0] + pout[1][0]) / 2, (ya + yb) / 2, (pout[0][2] + pout[1][2]) / 2,
                              math.atan2(pout[1][0] - pout[0][0], pout[1][2] - pout[0][2])), -1.4, 1.4, 0, 3.2,
                     -math.hypot(pout[1][0] - pout[0][0], pout[1][2] - pout[0][2]) / 2,
                     math.hypot(pout[1][0] - pout[0][0], pout[1][2] - pout[0][2]) / 2, WHITE, (0.9, 0.89, 0.85))
        prev = cur
    # the road's end: steps through the lip onto the Hallow, on the north
    for k in range(6):
        z = -112 - k * 6
        obox(b, Frame(0, MT_H + 2 - k * 2.5, z, 0), -16, 16, -6, 0, -3, 3, WHITE, (0.88, 0.87, 0.83))

    # --- Noirinan: the tombs of the kings cut into the rock of the mountain's southern foot, in a shallow arc facing
    # down the valley; each a pale carved front with a dark door, the Siril's spring in a pool below
    for k in range(9):
        a = math.pi / 2 + (k - 4) * 0.115
        r = 455
        x, z = r * math.cos(a), r * math.sin(a)
        y = mt_surface(x, z)
        yaw = math.atan2(x, z)
        f = Frame(x, y, z, yaw)
        h = 44 + 10 * (k % 3 == 1)
        obox(b, f, -14, 14, -10, h, -30, 2, WHITE, (0.86, 0.85, 0.81))                       # the cut front
        obox(b, f, -16, 16, h, h + 5, -30, 4, WHITE, (0.92, 0.91, 0.87))                     # its lintel
        obox(b, f, -5.5, 5.5, 0, h * 0.55, 1.8, 2.4, PAINT, DARK, top=False)                 # the door
        for s in (-1, 1):                                                                    # pillars beside it
            obox(b, f, s * 9 - 1.6, s * 9 + 1.6, 0, h - 1, 2, 4.6, WHITE, (0.95, 0.94, 0.9))
    # the forecourt before the tombs, and the spring of the Siril running south out of the valley
    sy = mt_surface(0, 600)
    prism(b, circle(0, 600, 40, 12), sy - 6, sy + 1.2, PAINT, (0.16, 0.32, 0.36), top=True)
    brook = [(10 * math.sin(k * 0.6), 600 + 55 * k) for k in range(21)]
    ribbon(b, brook, 16, mt_surface, PAINT, (0.18, 0.36, 0.4), lift=1.0, step=30)

    # --- standing stones along the road up the valley, and a few lone trees low on the roots (few trees: the Mittalmar
    # was grassland, UT)
    for z in range(820, 1650, 210):
        for s in (-1, 1):
            x = s * 26
            obox(b, Frame(x, mt_surface(x, z), z, 0), -3, 3, -4, 9, -3, 3, WHITE, (0.84, 0.83, 0.79))
    for _ in range(46):
        a = rng.uniform(0, math.tau)
        r = rng.uniform(900, 1650)
        x, z = r * math.cos(a), r * math.sin(a)
        if abs(x) < 80 and z > 0:
            continue
        tree(b, x, mt_surface(x, z), z, rng.uniform(26, 38), rng.uniform(12, 16), rng.choice(OAKS))
    return b, (2 * MT_R, 2 * MT_R), MT_H


# ============================================================ Armenelos
def _city_hill(x, z, R=270.0, H=46.0):
    r = math.hypot(x, z * 1.08)
    t = r / R
    # three terraces stepping up to the crown, each a level shelf behind its wall
    steps = [(0.0, H), (0.36, H * 0.72), (0.66, H * 0.42), (0.92, H * 0.1)]
    h = 0.0
    for ts, hs in steps:
        h = max(h, hs * (1 - smooth(ts + 0.06, ts + 0.1, t)) if ts > 0 else hs * (1 - smooth(0.24, 0.3, t)))
    return h + 2 * fbm(x, z, 40, 2, 3.0) * smooth(1.0, 0.9, t)


def armenelos(temple=False):
    """Akallabêth; UT 'A Description of Númenor', 'Aldarion and Erendis': Armenelos the Golden, the City of the Kings,
    on a hill in Arandor near the Meneltarma; the King's House, the tower and citadel built by Elros, an eyrie of eagles
    at the top of the palace tower, and in the King's court the White Tree Nimloth, which flowered at evening. The city
    in rings of white walls with towers about the hill, gold on its roofs and domes, roads out east to Rómenna and west
    toward the mountain. With `temple`: as it was after SA 3262, Nimloth burnt and Sauron's temple on the hill in the
    midst of the city: round, 500 feet across and 500 high from its foot, its silver dome blackened by the smoke of its
    fires (Akallabêth). Original design."""
    b = B(9611 if not temple else 9612)
    rng = b.rng
    E = 340.0
    ground = faded(_city_hill, -E, E, -E, E, 40)

    def paint(x, z, y, n):
        v = 0.9 + 0.12 * fbm(x, z, 30, 3, 4.0)
        if n.y < 0.72:
            return WHITE, mul((0.78, 0.77, 0.73), v)                       # the terraces' faced walls
        if math.hypot(x, z * 1.08) < 250:
            return WHITE, mul((0.86, 0.85, 0.8), v)                         # paved streets and courts
        return PAINT, mul((0.72, 0.82, 0.56), v)
    field(b, -E, E, -E, E, 60, 60, ground, paint)

    def top(x, z):
        return ground(x, z) + LIFT
    # the ring walls at the terraces' edges, with towers; gates east (Rómenna) and west (the mountain)
    for R, h, nt in ((250, 13, 12), (172, 11, 9), (95, 10, 7)):
        pts = [(R * math.cos(a), R * math.sin(a) / 1.08) for a in (math.tau * k / 40 for k in range(40))]
        gaps = {0, 20} if R > 100 else {10}
        path_wall(b, pts, lambda x, z: top(x, z) - 1, h, 4.0, WHITE, W, closed=True, merlon=6, skip=gaps)
        for k in range(nt):
            a = math.tau * (k + 0.5) / nt
            x, z = R * math.cos(a), R * math.sin(a) / 1.08
            ntower(b, x, z, top(x, z), 6.0 if R > 200 else 5.0, h + 10, roof=SLATE, roof_col=RC)
    for s in (-1, 1):                                                       # gate towers, east and west
        for q in (-1, 1):
            x, z = s * 250, q * 12
            ntower(b, x, z, top(x, z), 7.5, 26, roof=GOLD, roof_col=GC)
    # streets of white houses on the terraces
    placed = 0
    for _ in range(900):
        if placed >= 150:
            break
        a = rng.uniform(0, math.tau)
        r = rng.choice((rng.uniform(186, 240), rng.uniform(108, 162)))
        x, z = r * math.cos(a), r * math.sin(a) / 1.08
        if abs(z) < 16 and abs(x) > 100:
            continue                                                       # the high street east and west
        yaw = math.atan2(x, z) + rng.uniform(-0.1, 0.1)
        nhouse(b, x, top(x, z) - 0.5, z, yaw, rng.uniform(10, 14), rng.uniform(12, 18), rng.uniform(8, 13), rng=rng,
               rc=GC if rng.random() < 0.12 else mul(RC, rng.uniform(0.92, 1.06)))
        placed += 1
    # --- the crown of the hill: the King's House about its court
    yk = top(0, 0)
    if not temple:
        # the court of the White Tree, a lawn within a colonnade, Nimloth at its heart
        prism(b, circle(18, 8, 34, 16), yk - 1, yk + 0.6, PAINT, (0.72, 0.84, 0.56))
        for k in range(16):
            a = math.tau * k / 16
            cyl(b, 18 + 38 * math.cos(a), 8 + 38 * math.sin(a), 1.4, yk, yk + 9, 6, WHITE, W)
        white_tree(b, 18, yk + 0.6, 8, 32, rng, bloom=True)
    # the King's House: a long hall with a golden roof and a dome, north of the court
    hall = Frame(0, yk, -52, 0)
    obox(b, hall, -46, 46, -8, 22, -16, 16, WHITE, W, top=False)
    hip(b, hall, 92, 32, 22, 30, GOLD, GC)
    obox(b, Frame(0, yk, -20, 0), -12, 12, -4, 20, -8, 6, WHITE, mul(W, 1.02), top=False)     # its porch on the court
    for k in range(6):
        cyl(b, -10 + 4 * k, -13, 1.2, yk, yk + 18, 6, WHITE, W)
    dome(b, 0, yk + 30, -52, 15, GOLD, GC, n=14, drum=6)
    cyl(b, 0, -52, 15, yk + 20, yk + 30, 14, WHITE, W, top=False)
    # Elros's tower and citadel: the tallest tower of the city, the eagles' eyrie at its top
    tx, tz = -44, 22
    ty = ntower(b, tx, tz, top(tx, tz), 11, 96, roof=None)
    prism(b, circle(tx, tz, 12.6, 10), ty, ty + 3, WHITE, W)
    for k in range(10):                                                    # the eyrie's ring of rough sticks
        a = math.tau * k / 10
        beam(b, (tx + 9 * math.cos(a), ty + 3.5, tz + 9 * math.sin(a)), (tx + 9 * math.cos(a + 0.9), ty + 5.5,
             tz + 9 * math.sin(a + 0.9)), 1.1, PAINT, (0.32, 0.24, 0.16))
    if not temple:                                                          # (the eagles left in Tar-Ancalimon's day)
        for s in (-1, 1):
            ex, ez = tx + s * 4, tz + s * 2
            ico(b, (ex, ty + 8, ez), 2.6, PAINT, (0.32, 0.22, 0.12), squash=(0.8, 1.3, 0.8))
            ico(b, (ex, ty + 11.5, ez), 1.2, PAINT, (0.9, 0.88, 0.8))
            beam(b, (ex, ty + 9, ez), (ex + s * 8, ty + 12, ez - 2), 1.0, PAINT, (0.28, 0.2, 0.12))
    # the citadel's lesser towers about the crown
    for (x, z, hh) in ((46, -34, 44), (-62, -40, 40), (52, 40, 38)):
        ntower(b, x, z, top(x, z), 7, hh, roof=GOLD, roof_col=GC)
    if temple:
        # Sauron's temple: a round drum 500 ft across, its walls 50 ft thick, a silver dome blackened with smoke,
        # an opening at the crown whence the smoke went up (Akallabêth). Drawn a little smaller than life.
        tz = 30
        R, Hh = 64.0, 92.0
        frustum(b, circle(0, tz, R * 1.04, 24), circle(0, tz, R, 24), yk - 6, yk + Hh, WHITE, (0.4, 0.38, 0.36), top=False)
        for k in range(24):                                                # its buttresses
            a = math.tau * (k + 0.5) / 24
            obox(b, Frame(R * math.cos(a), yk, tz + R * math.sin(a), math.atan2(math.cos(a), math.sin(a))), -2.5, 2.5,
                 -6, Hh - 6, -1, 5, WHITE, (0.34, 0.32, 0.3))
        revolve(b, 0, yk + Hh, tz, [(R * 1.02, 0), (R * 0.98, R * 0.22), (R * 0.86, R * 0.46), (R * 0.66, R * 0.66),
                                     (R * 0.4, R * 0.8), (R * 0.16, R * 0.85)], 24, PAINT, (0.06, 0.055, 0.055), shade=0.2)
        cyl(b, 0, tz, R * 0.16, yk + Hh + R * 0.8, yk + Hh + R * 0.92, 12, WHITE, (0.2, 0.18, 0.17), top=False)
        obox(b, Frame(0, yk, tz + R, 0), -9, 9, -4, 26, -2, 6, PAINT, DARK, top=False)        # its door
        # the dead stump where Nimloth stood
        cyl(b, 18, 8, 1.4, yk, yk + 3, 6, PAINT, (0.2, 0.18, 0.16))
    # trees on the hill's skirts and the roads out
    ribbon(b, [(250 + 10 * k, 0) for k in range(10)], 14, ground, WHITE, (0.82, 0.81, 0.77), step=20)
    ribbon(b, [(-250 - 10 * k, 0) for k in range(10)], 14, ground, WHITE, (0.82, 0.81, 0.77), step=20)
    for _ in range(70):
        x, z = rng.uniform(-E + 20, E - 20), rng.uniform(-E + 20, E - 20)
        if math.hypot(x, z * 1.08) < 262 or abs(z) < 16:
            continue
        tree(b, x, ground(x, z), z, rng.uniform(13, 19), rng.uniform(5, 7), rng.choice(GREENS + OAKS))
    return b, (2 * E, 2 * E), 130 if not temple else 200


def armenelos_temple():
    return armenelos(temple=True)


# ============================================================ the havens
def _haven_town(b, rng, ground, xs, zs, n, avoid=lambda x, z: False, yaw_fn=None, gold=0.08):
    placed = []
    for _ in range(n * 14):
        if len(placed) >= n:
            break
        x, z = rng.uniform(*xs), rng.uniform(*zs)
        if avoid(x, z) or any(abs(x - px) < 15 and abs(z - pz) < 15 for px, pz in placed):
            continue
        placed.append((x, z))
        yaw = yaw_fn(x, z) if yaw_fn else rng.choice((0.0, math.pi / 2)) + rng.uniform(-0.08, 0.08)
        nhouse(b, x, ground(x, z) + LIFT - 0.5, z, yaw, rng.uniform(9, 13), rng.uniform(11, 16), rng.uniform(7, 11),
               rng=rng, rc=GC if rng.random() < gold else mul(RC, rng.uniform(0.92, 1.06)))
    return placed


def romenna():
    """UT 'Aldarion and Erendis', 'A Description of Númenor'; Akallabêth: Rómenna, the chief haven of Númenor, at the
    head of its firth on the east coast, through which the traffic with Middle-earth passed: great shipyards where the
    best shipwrights worked, ships on the stocks; the sea-walls Aldarion built when he enlarged the harbour; Vëantur's
    house with its own quay; the town of white houses rising behind. The firth opens east (+Z). Original design."""
    b = B(9621)
    rng = b.rng
    E = 330.0
    WL = 2.0

    def raw(x, z):
        y = 8 + 26 * smooth(-40, -300, z) + 3 * fbm(x, z, 50, 3, 2.0)
        return y + (WL - 7 - y) * smooth(-10, 30, z)                       # the shore at z ~ 10
    ground = faded(raw, -E, E, -E, E, 30)
    field(b, -E, E, -E, E, 52, 52, ground, _paint(grass=(0.7, 0.8, 0.54), steep=0.8, sand=(0.78, 0.74, 0.64), wl=WL),
          jitter=0.12)
    _sea(b, E, 8, WL)
    # the long quay and two great sea-walls enclosing the harbour, towers at their heads
    obox(b, Frame(0, 0, 16, 0), -300, 300, -6, 5, -8, 8, WHITE, (0.8, 0.79, 0.75))
    for s in (-1, 1):
        pts = [(s * (300 - 30 * t), 16 + 250 * t ** 0.8) for t in (k / 8 for k in range(9))]
        pts[-1] = (s * 120, 270)
        for (xa, za), (xb, zb) in zip(pts[:-1], pts[1:]):
            L = math.hypot(xb - xa, zb - za)
            obox(b, Frame((xa + xb) / 2, 0, (za + zb) / 2, math.atan2(xb - xa, zb - za)), -6, 6, -6, 6.5, -L / 2 - 1,
                 L / 2 + 1, WHITE, (0.8, 0.79, 0.75))
        hx, hz = pts[-1]
        cyl(b, hx, hz, 11, -6, 7, 12, WHITE, (0.8, 0.79, 0.75))
        ntower(b, hx, hz, 7, 7, 34 if s < 0 else 28, roof=SLATE, roof_col=mul(GC, 0.85))
    # the shipyards, west: slipways running down into the water, ships on the stocks (a bare frame of ribs), sheds
    for k in range(4):
        x = -250 + 44 * k
        prism(b, [(x - 9, -60), (x + 9, -60), (x + 9, 16), (x - 9, 16)], -6, 2.6, PAINT, (0.36, 0.28, 0.2))
        if k % 2 == 0:
            for j in range(9):                                             # the ribs of a hull on the stocks
                z = -48 + 7 * j
                wdt = 8 * math.sin(math.pi * (j + 0.5) / 9)
                for s in (-1, 1):
                    beam(b, (x, 3, z), (x + s * wdt, 12 + 2 * math.sin(math.pi * j / 8), z), 0.7, PAINT, (0.34, 0.25, 0.16))
            beam(b, (x, 3, -52), (x, 4, 16), 0.9, PAINT, (0.32, 0.24, 0.15))
        else:
            nship(b, x, 4, -20, 0.0, 52, masts=2, sail=False)
        gable(b, Frame(x, ground(x, -110), -110, 0), 30, 40, 12, 36, WHITE, SLATE, (0.62, 0.56, 0.48), RC)
    for _ in range(14):                                                    # stacks of timber from Middle-earth
        x, z = rng.uniform(-300, -110), rng.uniform(-160, -70)
        for j in range(3):
            beam(b, (x - 9, ground(x, z) + 1.4 + 1.4 * j, z + 1.4 * j), (x + 9, ground(x, z) + 1.4 + 1.4 * j, z + 1.4 * j),
                 0.7, PAINT, (0.4, 0.3, 0.19))
    # ships at the quay and riding in the harbour: the Venturers' great ships
    for (x, z, yaw, L, m) in ((-60, 36, math.pi / 2, 58, 2), (40, 34, math.pi / 2, 52, 2), (130, 40, math.pi / 2, 46, 1),
                              (-10, 150, 0.4, 76, 3), (90, 190, -0.3, 50, 1), (-120, 120, 0.1, 44, 1)):
        nship(b, x, 0, z, yaw, L, masts=m, sail=rng.random() < 0.4)
    # Vëantur's house with its own quay, east along the shore
    vx = 220
    nhouse(b, vx, ground(vx, -30), -30, 0, 26, 22, 14, hipped=True)
    ntower(b, vx + 18, -44, ground(vx + 18, -44), 6, 26, roof=SLATE)
    obox(b, Frame(vx, 0, 30, 0), -6, 6, -6, 5.5, -14, 22, WHITE, (0.8, 0.79, 0.75))
    # the town of white houses rising behind the shore, a hall and a high tower over the harbour
    _haven_town(b, rng, ground, (-100, 300), (-300, -24), 78, gold=0.0, avoid=lambda x, z: math.hypot(x - 30, z + 150) < 40 or
                (x > 190 and z > -60))
    hall = Frame(30, ground(30, -150), -150, 0)
    obox(b, hall, -22, 22, -6, 18, -14, 14, WHITE, W, top=False)
    hip(b, hall, 44, 28, 18, 32, SLATE, mul(GC, 0.85))
    ntower(b, 66, -176, ground(66, -176), 9, 62, roof=SLATE)
    for _ in range(40):
        x, z = rng.uniform(-E + 15, E - 15), rng.uniform(-E + 15, -200)
        if ground(x, z) > 20 and rng.random() < 0.6:
            tree(b, x, ground(x, z), z, rng.uniform(13, 18), rng.uniform(5, 7), rng.choice(GREENS))
    return b, (2 * E, 2 * E), 70


def andunie():
    """UT 'A Description of Númenor'; Akallabêth: Andúnië, the haven at the eastern end of its bay in the Andustar,
    beneath the cliffs: part of the town by the shore on the narrow shelf, and many houses climbing the steep slopes
    behind; the house of the Lords of Andúnië above; once the largest town, for the Elves of Eressëa came there in their
    ships. The bay opens west (+Z). Original design."""
    b = B(9631)
    rng = b.rng
    E = 300.0
    WL = 2.0

    def raw(x, z):
        shelf = 7 + 2 * fbm(x, z, 40, 2, 3.0)
        cliff = 92 * smooth(-30, -120, z + 18 * math.sin(x / 70)) + 18 * smooth(-150, -280, z)
        # the heights fall away at the piece's ends and back into the map's own land, not a box's sides
        cliff *= 1 - smooth(E - 150, E - 20, abs(x)) * (1 - 0.35 * smooth(-60, -200, z))
        cliff *= 1 - 0.6 * smooth(-200, -E + 10, z)
        y = shelf + cliff + 6 * fbm(x, z, 60, 3, 4.0) * smooth(-60, -140, z)
        y = y + (WL - 7 - y) * smooth(20, 52, z)                            # the shore at z ~ 36
        return y
    ground = faded(raw, -E, E, -E, E, 60)
    field(b, -E, E, -E, E, 56, 56, ground, _paint(rock=(0.7, 0.66, 0.6), grass=(0.66, 0.78, 0.5), steep=0.62,
                                                  sand=(0.78, 0.74, 0.64), wl=WL), jitter=0.15)
    _sea(b, E, 30, WL)
    # the harbour: a quay along the shore and a curving mole, a tower at its head
    obox(b, Frame(0, 0, 40, 0), -200, 200, -6, 5, -6, 6, WHITE, (0.8, 0.79, 0.75))
    prev = None
    for k in range(10):
        t = k / 9
        x, z = -200 + 120 * math.sin(t * math.pi / 2), 40 + 200 * t
        if prev:
            L = math.hypot(x - prev[0], z - prev[1])
            obox(b, Frame((x + prev[0]) / 2, 0, (z + prev[1]) / 2, math.atan2(x - prev[0], z - prev[1])), -6, 6, -6, 6,
                 -L / 2 - 1, L / 2 + 1, WHITE, (0.8, 0.79, 0.75))
        prev = (x, z)
    ntower(b, prev[0], prev[1], 6, 7, 32, roof=SLATE, roof_col=RC)
    # a white ship of the Eldar from Eressëa, and the ships of the town
    swan_ship(b, 40, 0, 120, 0.2, 50, NUMEN, sail=True)
    nship(b, -60, 0, 70, math.pi / 2, 46, masts=1, sail=False)
    nship(b, 110, 0, 62, math.pi / 2, 40, masts=1, sail=False)
    # the town on the shelf, and houses stepping up the cliff on terraces
    _haven_town(b, rng, ground, (-220, 220), (-24, 26), 34, avoid=lambda x, z: abs(x) < 20)
    for row, zc in enumerate((-60, -85, -108)):
        for k in range(9):
            x = -200 + 50 * k + rng.uniform(-8, 8) + 18 * row
            z = zc + 12 * math.sin(x / 70)
            yb = ground(x, z)
            prism(b, [(x - 9, z - 6), (x + 9, z - 6), (x + 9, z + 9), (x - 9, z + 9)], yb - 14, yb + 0.4, WHITE,
                  (0.78, 0.77, 0.73))
            nhouse(b, x, yb + 0.4, z, 0.0, 12, 11, 8, rng=rng)
    # a stair up the cliff from the quay
    for k in range(24):
        z = 20 - k * 6
        x = -20 + 10 * math.sin(k * 0.5)
        obox(b, Frame(x, ground(x, z), z, 0), -4, 4, -6, 1.0, -3, 3, WHITE, (0.86, 0.85, 0.81))
    # the house of the Lords of Andúnië on the cliff-top, a tower looking west
    ly = ground(0, -190)
    hall = Frame(0, ly, -190, 0)
    obox(b, hall, -30, 30, -6, 20, -16, 16, WHITE, W, top=False)
    hip(b, hall, 60, 32, 20, 32, SLATE, RC)
    ntower(b, 42, -176, ground(42, -176), 9, 54, roof=SLATE, roof_col=mul(GC, 0.8))
    path_wall(b, [(-60, -150), (70, -150), (70, -240), (-60, -240)], lambda x, z: ground(x, z), 6, 2.6, WHITE, W,
              closed=True, merlon=0)
    for _ in range(70):                                                    # beeches and firs on the heights
        x, z = rng.uniform(-E + 15, E - 15), rng.uniform(-E + 15, -140)
        if abs(x) < 80 and -250 < z < -140:
            continue
        if rng.random() < 0.5:
            tree(b, x, ground(x, z), z, rng.uniform(18, 26), rng.uniform(5, 7), rng.choice(PINES), kind="cone")
        else:
            tree(b, x, ground(x, z), z, rng.uniform(14, 20), rng.uniform(6, 8), rng.choice(GREENS))
    return b, (2 * E, 2 * E), 120


def eldalonde():
    """UT 'A Description of Númenor': Eldalondë the Green Haven, at the mouth of the Nunduinë in the middle of the
    great western bight, in Nísimaldar, the land of the Fragrant Trees the Eldar gave, the only place in Númenor where
    the golden mallorn grew; the Elves' white ships came there. A small harbour where the river comes out of its
    fragrant lake, white houses among golden and flowering trees. The sea is west (+Z). Original design."""
    b = B(9641)
    rng = b.rng
    E = 260.0
    WL = 2.0

    def raw(x, z):
        y = 6 + 12 * smooth(0, -200, z) + 2 * fbm(x, z, 40, 2, 2.0)
        y = y + (WL - 6 - y) * smooth(10, 40, z)
        d = abs(x - 12 * math.sin(z / 60))                                   # the river through the town
        return y + (WL - 3 - y) * (1 - smooth(10, 16, d)) * smooth(-260, -200, z) ** 0
    ground = faded(raw, -E, E, -E, E, 28)
    field(b, -E, E, -E, E, 46, 46, ground, _paint(grass=(0.62, 0.8, 0.46), steep=0.8, sand=(0.8, 0.76, 0.64), wl=WL),
          jitter=0.15)
    _sea(b, E, 18, WL)
    pts = [(12 * math.sin(z / 60), z) for z in range(-int(E), 30, 15)]
    b.face([(x - 10, WL + 0.2, z) for x, z in pts] + [(x + 10, WL + 0.2, z) for x, z in pts[::-1]], PAINT,
           (0.2, 0.4, 0.46), d=(0, 1, 0))
    for s in (-1, 1):                                                       # a quay each side of the river mouth
        obox(b, Frame(s * 90, 0, 28, 0), -60, 60, -6, 4.5, -5, 5, WHITE, (0.82, 0.81, 0.77))
        obox(b, Frame(s * 150, 0, 70, 0), -4, 4, -6, 4.5, -40, 40, WHITE, (0.82, 0.81, 0.77))
        ntower(b, s * 150, 112, 4.5, 4.5, 20, roof=SLATE, roof_col=(0.4, 0.55, 0.42))
    swan_ship(b, -60, 0, 80, 0.1, 42, NUMEN, sail=False)
    swan_ship(b, 70, 0, 120, -0.3, 46, NUMEN, sail=True)
    for k in range(7):                                                      # a bridge over the river
        obox(b, Frame(12 * math.sin(-60 / 60) - 12 + 4 * k, WL + 4 + 2 * math.sin(math.pi * k / 6), -60, 0), -2.4, 2.4,
             -1.2, 0.8, -6, 6, WHITE, (0.9, 0.89, 0.85))
    _haven_town(b, rng, ground, (-200, 200), (-140, 6), 30, avoid=lambda x, z: abs(x - 12 * math.sin(z / 60)) < 24,
                gold=0.0)
    hall = Frame(-60, ground(-60, -110), -110, 0)
    obox(b, hall, -18, 18, -6, 14, -12, 12, WHITE, W, top=False)
    hip(b, hall, 36, 24, 14, 32, SLATE, (0.4, 0.55, 0.42))
    # the Fragrant Trees: golden mallorns and flowering trees all about (UT)
    for _ in range(16):
        x, z = rng.uniform(-E + 25, E - 25), rng.uniform(-E + 25, -60)
        if abs(x - 12 * math.sin(z / 60)) < 30:
            continue
        mallorn(b, x, ground(x, z), z, rng.uniform(36, 48), rng, flets=(), stair=False)
    blossom = [(0.95, 0.7, 0.78), (0.98, 0.94, 0.86), (0.9, 0.86, 0.36), (0.86, 0.5, 0.62)]
    for _ in range(60):
        x, z = rng.uniform(-E + 15, E - 15), rng.uniform(-E + 15, 0)
        if abs(x - 12 * math.sin(z / 60)) < 20:
            continue
        tree(b, x, ground(x, z), z, rng.uniform(10, 15), rng.uniform(4.5, 6.5), rng.choice(blossom + GREENS))
    return b, (2 * E, 2 * E), 60


def calmindon():
    """UT 'Aldarion and Erendis': Tol Uinen, the small isle in the Bay of Rómenna sacred to Uinen, where the Venturers'
    ship Eämbar lay at anchor, their guild-house; on it Aldarion raised the tower Calmindon, the Light-tower, to shine
    across the bay. The isle's rocky crown (the map draws the isle and the bay, and sails the ships about it): grey
    crags and a green top; on it a tall white light-tower, banded and corbelled, its lantern glowing (it lights at
    night); the keeper's house; a stair winding down to the shore. Original design."""
    b = B(9651)
    rng = b.rng
    R = 165.0
    WL = 2.0
    TX, TZ = -6.0, -18.0                                                     # the tower

    def shore(a):
        return 108 * (1 + 0.1 * math.sin(3 * a + 0.4) + 0.06 * math.sin(7 * a + 1.3) + 0.03 * math.sin(13 * a))

    def isle(x, z):
        r = math.hypot(x, z)
        s = shore(math.atan2(z, x))
        t = r / s
        top = 24 + 5 * fbm(x, z, 40, 3, 2.0) + 6 * (1 - smooth(0.0, 0.5, math.hypot(x - TX, z - TZ) / s))
        y = top * (1 - smooth(0.62, 0.86, t) * 0.55) - (top * 0.45 + 2) * smooth(0.84, 1.0, t)   # the cliffs
        y -= 6 * fbm(x, z, 14, 2, 7.0) * smooth(0.7, 0.95, t)
        return y + (-16 - y) * smooth(1.0, 1.25, t)

    def paint(x, z, y, n):
        v = 0.9 + 0.12 * fbm(x, z, 20, 3, 4.0)
        if y < WL + 1.6:
            return ROCK, mul((0.8, 0.78, 0.74), v)
        if n.y < 0.84 + 0.08 * fbm(x, z, 16, 2, 3.0):
            return ROCK, mul((0.92, 0.9, 0.85), (0.66 + 0.34 * n.y) * v)    # grey cliffs
        return GRASSP, mul((0.62, 0.76, 0.46), v)
    rings = [0, 10, 22, 36, 50, 64, 76, 86, 94, 102, 110, 118, 128, 140, R]
    radial(b, 0, 0, R, 0, 64, isle, paint, skirt=-18.0, rings=rings)
    # the light-tower: a stepped octagonal footing, a tapering banded shaft, a corbelled gallery, the lantern
    ty = isle(TX, TZ)
    n = 8
    revolve(b, TX, ty - 6, TZ, [(19, 0), (19, 7), (16, 7), (16, 9.5), (13.5, 9.5)], n, WHITE, mul(W, 0.96),
            phase=math.pi / 8)
    y0, H, r0, r1 = ty + 3.5, 96.0, 12.0, 7.6
    frustum(b, circle(TX, TZ, r0, n, phase=math.pi / 8), circle(TX, TZ, r1, n, phase=math.pi / 8), y0, y0 + H, WHITE, W,
            top=False)
    for fr in (0.28, 0.56, 0.8):                                             # string-courses
        rr = r0 + (r1 - r0) * fr + 0.7
        revolve(b, TX, y0 + H * fr, TZ, [(rr, 0), (rr, 1.6)], n, WHITE, mul(W, 0.86), phase=math.pi / 8, shade=0.12)
    for k in range(9):                                                       # windows winding up the shaft
        fr = 0.1 + 0.085 * k
        a = math.pi / 2 + k * 0.85
        rr = r0 + (r1 - r0) * fr + 0.08
        cx, cz = TX + rr * math.cos(a), TZ + rr * math.sin(a)
        tx_, tz_ = -math.sin(a), math.cos(a)
        yy = y0 + H * fr
        b.face([(cx - tx_ * 1.3, yy, cz - tz_ * 1.3), (cx + tx_ * 1.3, yy, cz + tz_ * 1.3),
                (cx + tx_ * 1.3, yy + 5, cz + tz_ * 1.3), (cx - tx_ * 1.3, yy + 5, cz - tz_ * 1.3)], PAINT, DARK,
               d=(math.cos(a), 0, math.sin(a)))
    b.face([(TX - 3, y0 + 0.2, TZ + r0 + 0.1), (TX + 3, y0 + 0.2, TZ + r0 + 0.1), (TX + 3, y0 + 8, TZ + r0 + 0.1),
            (TX, y0 + 10, TZ + r0 + 0.1), (TX - 3, y0 + 8, TZ + r0 + 0.1)], PAINT, DARK, d=(0, 0, 1))   # the door
    yg = y0 + H
    revolve(b, TX, yg - 3, TZ, [(r1, 0), (r1 + 3.6, 3), (r1 + 3.6, 4.4), (r1 + 4.2, 4.4), (r1 + 4.2, 6.4),
                                (r1 + 3.6, 6.4), (r1 + 3.6, 4.6), (r1 - 0.6, 4.6)], n, WHITE, mul(W, 1.02),
            phase=math.pi / 8)                                               # the gallery and its parapet
    yl = yg + 1.6
    rl = r1 - 1.0
    ring = circle(TX, TZ, rl, n, phase=math.pi / 8)
    for k in range(n):                                                       # the lantern: glowing panes, white mullions
        (ax, az), (bx, bz) = ring[k], ring[(k + 1) % n]
        mx, mz = (ax + bx) / 2 - TX, (az + bz) / 2 - TZ
        b.face([(ax, yl, az), (bx, yl, bz), (bx, yl + 13, bz), (ax, yl + 13, az)], PAINT, (0.98, 0.86, 0.5),
               d=(mx, 0, mz))
        beam(b, (ax, yl, az), (ax, yl + 13, az), 0.75, WHITE, W)
    revolve(b, TX, yl + 13, TZ, [(rl + 0.6, 0), (rl + 1.8, 1.2), (rl + 1.8, 2.2), (rl, 2.6)], n, WHITE, W,
            phase=math.pi / 8)
    dome(b, TX, yl + 15.6, TZ, rl + 0.2, PAINT, (0.36, 0.46, 0.58), n=n, rise=1.15)
    cone(b, TX, TZ, 1.1, yl + 15.6 + (rl + 0.2) * 1.15 - 0.6, yl + 15.6 + (rl + 0.2) * 1.15 + 9, 5, PAINT, GC)
    # the keeper's house beside it, a low wall about the tower's green
    hx, hz = TX + 30, TZ + 6
    nhouse(b, hx, isle(hx, hz) + LIFT, hz, 0.25, 22, 13, 8, hipped=True, roof=PAINT, rc=(0.4, 0.46, 0.54))
    cyl(b, hx + 7, hz - 3, 1.6, isle(hx, hz) + 6, isle(hx, hz) + 16, 5, WHITE, mul(W, 0.9))           # its chimney
    wall = [(TX + 32 * math.cos(a), TZ + 28 * math.sin(a)) for a in (math.tau * k / 18 for k in range(18))]
    path_wall(b, wall, lambda x, z: isle(x, z), 1.6, 2.2, WHITE, mul(W, 0.95), closed=True, skip={4})
    # the stair, winding down from the tower's green to the quay at the front (+Z)
    pts = [(TX + 2, TZ + 28), (6, 38), (22, 54), (18, 72), (4, 88), (0, 104)]
    steps = []
    for (ax, az), (bx, bz) in zip(pts[:-1], pts[1:]):
        for t in range(4):
            steps.append((ax + (bx - ax) * t / 4, az + (bz - az) * t / 4))
    for k, (x, z) in enumerate(steps):
        x2, z2 = steps[min(k + 1, len(steps) - 1)]
        yaw = math.atan2(x2 - x, z2 - z) if k + 1 < len(steps) else 0.0
        yy = isle(x, z)
        obox(b, Frame(x, yy, z, yaw), -4, 4, -6, 1.4, -2.8, 2.8, WHITE, mul(W, 0.9 + 0.04 * (k % 2)))
    for k in range(18):                                                    # fallen rocks about the crown's foot
        a = rng.uniform(0, math.tau)
        d = shore(a) * rng.uniform(0.9, 1.04)
        ico(b, (d * math.cos(a), isle(d * math.cos(a), d * math.sin(a)) + 1, d * math.sin(a)), rng.uniform(3, 7), ROCK,
            (0.86, 0.84, 0.8), squash=(1.1, 0.7, 1), jitter=0.22)
    # wind-bent pines on the crown
    for _ in range(40):
        a, d = rng.uniform(0, math.tau), rng.uniform(30, 92)
        x, z = d * math.cos(a), d * math.sin(a)
        if math.hypot(x - TX, z - TZ) < 40 or isle(x, z) < 14 or (abs(x) < 30 and z > 20):
            continue
        tree(b, x, isle(x, z), z, rng.uniform(10, 15), rng.uniform(4, 5.5), rng.choice(PINES), kind="cone")
    return b, (2 * R, 2 * R), 140


# ============================================================ the towns and houses
def nindamos():
    """UT 'A Description of Númenor': Nindamos, the largest of the fishing villages on the southern shores, among the
    marshes and reed flats where the slow Siril met the sea, in a land seldom troubled by storm. Low houses on raised
    ground among pools and reeds, boardwalks, jetties with fishing boats, nets drying on racks. The sea is south (+Z).
    Original design."""
    b = B(9661)
    rng = b.rng
    E = 250.0
    WL = 2.0

    def raw(x, z):
        y = 3.4 + 1.6 * fbm(x, z, 35, 3, 2.0) + 2.5 * smooth(0, -220, z)
        pools = fbm(x, z, 28, 2, 9.0)
        y -= 2.6 * smooth(0.12, 0.3, pools) * smooth(40, -40, z)
        return y + (WL - 4 - y) * smooth(30, 70, z)
    ground = faded(raw, -E, E, -E, E, 26)

    def paint(x, z, y, n):
        v = 0.9 + 0.12 * fbm(x, z, 20, 3, 4.0)
        if y < WL + 0.9:
            return PAINT, mul((0.2, 0.36, 0.38), v)                         # pools
        if fbm(x, z, 18, 2, 5.0) > 0.05 or z > 20:
            return PAINT, mul((0.52, 0.48, 0.24), v)                        # reeds
        return PAINT, mul((0.62, 0.68, 0.42), v)
    field(b, -E, E, -E, E, 48, 48, ground, paint)
    _sea(b, E, 50, WL)
    for k in range(5):                                                      # jetties
        x = -160 + 80 * k
        obox(b, Frame(x, 0, 70, 0), -2.5, 2.5, -4, 3.6, -26, 26, TIMBER, (0.5, 0.4, 0.28))
        nship(b, x + 8, 0, 92, 0.05, 16, masts=1, sail=False, hull=(0.6, 0.5, 0.36))
        nship(b, x - 8, 0, 82, -0.1, 14, masts=1, sail=False, hull=(0.55, 0.46, 0.34))
    placed = []
    for _ in range(600):
        if len(placed) >= 46:
            break
        x, z = rng.uniform(-200, 200), rng.uniform(-170, 30)
        if ground(x, z) < WL + 1.2 or any(math.hypot(x - px, z - pz) < 16 for px, pz in placed):
            continue
        placed.append((x, z))
        house2(b, Frame(x, ground(x, z) + LIFT, z, rng.uniform(-0.3, 0.3)), rng.uniform(7, 10), rng.uniform(9, 13),
               rng.uniform(4, 6), 42, WHITE, THATCH, mul(W, 0.94), (0.72, 0.6, 0.38))
    for k in range(12):                                                     # nets drying on racks
        x, z = rng.uniform(-180, 180), rng.uniform(10, 40)
        for s in (-1, 1):
            beam(b, (x + s * 6, ground(x, z), z), (x + s * 6, ground(x, z) + 6, z), 0.4, TIMBER, (0.4, 0.3, 0.2))
        b.face([(x - 6, ground(x, z) + 6, z), (x + 6, ground(x, z) + 6, z), (x + 6, ground(x, z) + 2, z + 0.5),
                (x - 6, ground(x, z) + 2, z + 0.5)], PAINT, (0.42, 0.38, 0.3), d=(0, 0, 1))
    for _ in range(12):
        x, z = rng.uniform(-E + 15, E - 15), rng.uniform(-E + 15, -120)
        if ground(x, z) > WL + 1.5:
            tree(b, x, ground(x, z), z, rng.uniform(9, 13), rng.uniform(4, 5.5), rng.choice(GREENS), kind="tall")
    return b, (2 * E, 2 * E), 20


def ondosto():
    """UT 'A Description of Númenor', Index: Ondosto in southern Forostar, on the great road west to Andúnië, the town
    perhaps of the stone-quarries of the Forostar. A walled town of grey stone on the moor's edge, its houses close
    about a square and a tall hall-tower; beside it a quarry cut in stepped benches down to its floor, a ramp for the
    carts, a timber derrick lifting a block, blocks stacked by the road, and the road running through. Original design."""
    b = B(9671)
    rng = b.rng
    E = 280.0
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
        return GRASSP, mul((0.64, 0.66, 0.46), v)                           # moorland grass
    field(b, -E, E, -E, E, 50, 50, ground, paint, jitter=0.1, keep=lambda x, z: not in_q(x, z, -4))
    # --- the quarry: benches stepping down, pale fresh-cut faces, the floor
    face_c, bench_c = (0.6, 0.58, 0.54), (0.8, 0.78, 0.72)
    for k in range(NB):
        hx, hz = QH - 9.5 * k, QD - 9.5 * k
        ya, yb = (YQ if k == 0 else YQ - STEP * k) + (2.5 if k == 0 else 0), YQ - STEP * (k + 1)
        cs = [(QX - hx, QZ - hz), (QX + hx, QZ - hz), (QX + hx, QZ + hz), (QX - hx, QZ + hz)]
        for i in range(4):                                                   # the faces, looking inward
            (ax, az), (bx, bz) = cs[i], cs[(i + 1) % 4]
            shade = (0.82, 1.0, 0.9, 0.74)[i]
            b.face([(bx, yb, bz), (ax, yb, az), (ax, ya, az), (bx, ya, bz)], STONE, mul(face_c, shade * (1 - 0.05 * k)),
                   to=(QX, yb, QZ))
        hx2, hz2 = QH - 9.5 * (k + 1), QD - 9.5 * (k + 1)
        inner = [(QX - hx2, QZ - hz2), (QX + hx2, QZ - hz2), (QX + hx2, QZ + hz2), (QX - hx2, QZ + hz2)]
        for i in range(4):                                                   # the bench at its foot
            j = (i + 1) % 4
            b.face([(cs[i][0], yb, cs[i][1]), (cs[j][0], yb, cs[j][1]), (inner[j][0], yb, inner[j][1]),
                    (inner[i][0], yb, inner[i][1])], STONE, mul(bench_c, 0.96 + 0.04 * (k % 2)), d=(0, 1, 0))
    hx, hz = QH - 9.5 * NB, QD - 9.5 * NB
    yf = YQ - STEP * NB
    b.face([(QX - hx, yf, QZ - hz), (QX + hx, yf, QZ - hz), (QX + hx, yf, QZ + hz), (QX - hx, yf, QZ + hz)], STONE,
           mul(bench_c, 0.92), d=(0, 1, 0))
    # the trodden apron about the rim, hiding the ground's ragged edge
    ring_o = [(QX - QH - 12, QZ - QD - 12), (QX + QH + 12, QZ - QD - 12), (QX + QH + 12, QZ + QD + 12), (QX - QH - 12, QZ + QD + 12)]
    ring_i = [(QX - QH, QZ - QD), (QX + QH, QZ - QD), (QX + QH, QZ + QD), (QX - QH, QZ + QD)]
    for i in range(4):
        j = (i + 1) % 4
        b.face([(ring_i[i][0], YQ + 0.5, ring_i[i][1]), (ring_i[j][0], YQ + 0.5, ring_i[j][1]),
                (ring_o[j][0], YQ + 0.5, ring_o[j][1]), (ring_o[i][0], YQ + 0.5, ring_o[i][1])], STONE,
               (0.72, 0.7, 0.64), d=(0, 1, 0))
        (ax, az), (bx, bz) = ring_o[i], ring_o[j]
        b.face([(ax, YQ + 0.5, az), (bx, YQ + 0.5, bz), (bx, YQ - 8, bz), (ax, YQ - 8, az)], STONE, (0.6, 0.58, 0.52),
               away=(QX, YQ, QZ))
    # half-cut blocks on the floor and benches, scored lines of the cutters
    for _ in range(22):
        k = rng.randrange(NB + 1)
        hxk, hzk = QH - 9.5 * k, QD - 9.5 * k
        x = QX + rng.uniform(-hxk + 4, hxk - 4)
        z = QZ + rng.choice((-1, 1)) * rng.uniform(hzk - 9, hzk - 4) if k < NB else QZ + rng.uniform(-hzk + 4, hzk - 4)
        obox(b, Frame(x, YQ - STEP * (k + 1) if k < NB else yf, z, rng.choice((0, math.pi / 2))), -3.2, 3.2, 0,
             rng.uniform(2.2, 3.6), -2.2, 2.2, STONE, mul(bench_c, rng.uniform(1.0, 1.12)))
    # the cart ramp down the quarry's west side, from the rim to the floor
    for k in range(10):
        t0, t1 = k / 10, (k + 1) / 10
        z0, z1 = QZ + QD - 4 - (2 * QD - 8) * t0, QZ + QD - 4 - (2 * QD - 8) * t1
        y0_, y1_ = YQ - (YQ - yf) * t0, YQ - (YQ - yf) * t1
        xa, xb = QX - QH + 3, QX - QH + 12
        b.face([(xa, y0_ + 0.3, z0), (xb, y0_ + 0.3, z0), (xb, y1_ + 0.3, z1), (xa, y1_ + 0.3, z1)], STONE,
               (0.7, 0.66, 0.58), d=(0, 1, 0))
        b.face([(xb, y1_ + 0.3, z1), (xb, y0_ + 0.3, z0), (xb, yf - 0.5, z0), (xb, yf - 0.5, z1)], STONE, mul(face_c, 0.9),
               d=(1, 0, 0))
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
    house2(b, Frame(QX - 30, ground(QX - 30, QZ - QD - 22) + LIFT, QZ - QD - 22, 0), 22, 10, 5.5, 38, STONE, SLATE,
           (0.7, 0.68, 0.64), RC)
    # --- the road west to Andúnië, through the town
    road = [(-E + 10, 30), (-60, 10), (60, 0), (E - 10, -20)]
    ribbon(b, road, 12, ground, STONE, (0.7, 0.68, 0.62), step=20)
    ribbon(b, [(150, -10), (QX - QH + 8, -40), (QX - QH + 8, QZ + QD + 2)], 8, ground, STONE, (0.72, 0.7, 0.64), step=10)
    # --- the town: a wall with towers, houses close about a square, a hall-tower
    R = 110.0
    pts = [(R * math.cos(a), -40 + R * 0.8 * math.sin(a)) for a in (math.tau * k / 14 for k in range(14))]
    path_wall(b, pts, lambda x, z: ground(x, z), 10, 4, STONE, (0.66, 0.64, 0.6), closed=True, merlon=6, skip={0, 7})
    for x, z in pts[1::2]:
        ntower(b, x, z, ground(x, z), 6, 18, roof=SLATE, wall=STONE, wall_col=(0.66, 0.64, 0.6))
    for x, z in (pts[0], pts[7]):                                            # gate-towers either side of the road's gates
        for s in (-1, 1):
            ntower(b, x, z + s * 11, ground(x, z + s * 11), 5, 22, roof=SLATE, wall=STONE, wall_col=(0.68, 0.66, 0.62))
    SQ = (-10.0, -34.0)
    sy = ground(*SQ)
    prism(b, [(SQ[0] - 22, SQ[1] - 16), (SQ[0] + 22, SQ[1] - 16), (SQ[0] + 22, SQ[1] + 16), (SQ[0] - 22, SQ[1] + 16)],
          sy - 2, sy + 0.5, STONE, (0.76, 0.74, 0.68))                       # the square
    cyl(b, SQ[0] + 8, SQ[1], 3.4, sy, sy + 1.8, 8, STONE, (0.84, 0.82, 0.78))   # a well
    ntower(b, -20, -70, ground(-20, -70), 9, 36, roof=SLATE, wall=STONE, wall_col=(0.68, 0.66, 0.62))
    house2(b, Frame(SQ[0] - 6, sy, SQ[1] - 30, 0), 34, 14, 10, 40, STONE, SLATE, (0.72, 0.7, 0.66), RC)   # the hall
    placed = [(-20, -70), (SQ[0] - 6, SQ[1] - 30)]

    def road_d(x, z):
        best = 1e9
        for (ax, az), (bx, bz) in zip(road[:-1], road[1:]):
            vx, vz = bx - ax, bz - az
            t = max(0, min(1, ((x - ax) * vx + (z - az) * vz) / (vx * vx + vz * vz)))
            best = min(best, math.hypot(x - ax - vx * t, z - az - vz * t))
        return best
    for _ in range(900):
        if len(placed) >= 66:
            break
        x, z = rng.uniform(-100, 100), rng.uniform(-120, 40)
        if math.hypot(x / R, (z + 40) / (R * 0.8)) > 0.86 or road_d(x, z) < 12:
            continue
        if abs(x - SQ[0]) < 30 and abs(z - SQ[1]) < 22:
            continue
        if any(math.hypot(x - px, z - pz) < 14 for px, pz in placed):
            continue
        placed.append((x, z))
        yaw = rng.choice((0, math.pi / 2)) + rng.uniform(-0.08, 0.08)
        house2(b, Frame(x, ground(x, z) + LIFT, z, yaw), rng.uniform(9, 12), rng.uniform(11, 15), rng.uniform(6, 9), 40,
               STONE, SLATE, mul((0.7, 0.68, 0.64), rng.uniform(0.92, 1.06)), mul(RC, rng.uniform(0.86, 1.06)))
    for _ in range(46):                                                     # cut blocks stacked by the road
        x, z = rng.uniform(118, 150), rng.uniform(-30, 12)
        if road_d(x, z) < 9:
            continue
        y = ground(x, z)
        lv = rng.randrange(2)
        obox(b, Frame(x, y + lv * 3.0, z, rng.choice((0, 0.05, math.pi / 2))), -3, 3, 0 if lv else -1, 3.0, -2, 2, STONE,
             (0.84, 0.82, 0.78))
    for _ in range(26):
        x, z = rng.uniform(-E + 15, E - 15), rng.uniform(-E + 15, E - 15)
        if math.hypot(x, z + 40) < 130 or in_q(x, z, 50) or road_d(x, z) < 12:
            continue
        tree(b, x, ground(x, z), z, rng.uniform(16, 24), rng.uniform(4.5, 6), rng.choice(PINES), kind="cone")
    return b, (2 * E, 2 * E), 50


def _tower_hill(seed, H, rock=False):
    def raw(x, z):
        r = math.hypot(x, z)
        return H * (1 - smooth(20, 170, r)) ** 1.4 + 4 * fbm(x, z, 40, 3, seed)
    return raw


def tall_tower(b, x, z, y0, r0, r1, H, n=8, wall=WHITE, wc=W, courses=(0.3, 0.6, 0.84), windows=9, face=math.pi / 2,
               door=True):
    """A tall, slender tower of white stone: a stepped footing, a tapering shaft banded by string-courses, windows
    winding up it, a door on the side `face` (an angle in the ground plane). Returns the radius at its head."""
    ph = math.pi / n
    revolve(b, x, y0 - 6, z, [(r0 + 7, 0), (r0 + 7, 7), (r0 + 4, 7), (r0 + 4, 9.5), (r0 + 1.5, 9.5)], n, wall,
            mul(wc, 0.96), phase=ph)
    ys = y0 + 3.5
    frustum(b, circle(x, z, r0, n, phase=ph), circle(x, z, r1, n, phase=ph), ys, y0 + H, wall, wc, top=False)
    for fr in courses:
        rr = r0 + (r1 - r0) * (ys - y0 + (H - ys + y0) * fr) / H + 0.7
        revolve(b, x, ys + (y0 + H - ys) * fr, z, [(rr, 0), (rr, 1.6)], n, wall, mul(wc, 0.86), phase=ph, shade=0.12)
    for k in range(windows):
        fr = 0.12 + 0.78 * k / max(windows - 1, 1)
        a = face + k * 0.85
        yy = ys + (y0 + H - ys) * fr
        rr = (r0 + (r1 - r0) * (yy - y0) / H) * math.cos(math.pi / n) + 0.1
        cx, cz = x + rr * math.cos(a), z + rr * math.sin(a)
        tx_, tz_ = -math.sin(a), math.cos(a)
        b.face([(cx - tx_ * 1.2, yy, cz - tz_ * 1.2), (cx + tx_ * 1.2, yy, cz + tz_ * 1.2),
                (cx + tx_ * 1.2, yy + 4.6, cz + tz_ * 1.2), (cx - tx_ * 1.2, yy + 4.6, cz - tz_ * 1.2)], PAINT, DARK,
               d=(math.cos(a), 0, math.sin(a)))
    if door:
        rr = r0 * math.cos(math.pi / n) + 0.15
        cx, cz = x + rr * math.cos(face), z + rr * math.sin(face)
        tx_, tz_ = -math.sin(face), math.cos(face)
        b.face([(cx - tx_ * 3, ys + 0.2, cz - tz_ * 3), (cx + tx_ * 3, ys + 0.2, cz + tz_ * 3),
                (cx + tx_ * 3, ys + 8, cz + tz_ * 3), (cx, ys + 10, cz), (cx - tx_ * 3, ys + 8, cz - tz_ * 3)], PAINT,
               DARK, d=(math.cos(face), 0, math.sin(face)))
    return r1


def oromet():
    """UT 'The Line of Elros' (Tar-Minastir); Akallabêth: the hill of Oromet near Andúnië and the western shores, where
    King Tar-Minastir built a high tower to gaze westward; long after, Tar-Palantir went up to it often, gazing
    yearningly westward in hope to see Eressëa or a ship coming from the West. A green hill with a rocky crown; a
    winding path up from the road; a walled court with its gate and a lodge; the tall white tower, banded, a crenellated
    walk at its head and a balcony thrust out toward the West (the front, +Z), a slender roof with a gold finial.
    Original design."""
    b = B(9681)
    rng = b.rng
    E = 220.0

    def raw(x, z):
        r = math.hypot(x, z)
        y = 58 * (1 - smooth(18, 175, r)) ** 1.5 + 4 * fbm(x, z, 40, 3, 2.0)
        return y + 3.5 * smooth(36, 30, r)                                   # a low knoll for the court
    ground = faded(raw, -E, E, -E, E, 30)

    def paint(x, z, y, n):
        v = 0.9 + 0.12 * fbm(x, z, 26, 3, 4.0)
        if n.y < 0.8 and math.hypot(x, z) < 120:
            return ROCK, mul((0.86, 0.84, 0.8), (0.64 + 0.36 * n.y) * v)
        return GRASSP, mul((0.66, 0.8, 0.5), v)
    field(b, -E, E, -E, E, 44, 44, ground, paint, jitter=0.15)
    # outcrops of grey rock on the crown's shoulders
    for k in range(7):
        a = math.tau * k / 7 + 0.3
        if abs(math.atan2(math.sin(a - math.pi / 2), math.cos(a - math.pi / 2))) < 0.5:
            continue
        x, z = 52 * math.cos(a), 52 * math.sin(a)
        ico(b, (x, ground(x, z), z), rng.uniform(6, 10), ROCK, (0.82, 0.8, 0.76), squash=(1.3, 0.7, 1), jitter=0.22)
    # the winding path up from the road at the foot, to the gate in the court's west wall
    pts = [(10, 215), (-30, 170), (24, 128), (-20, 86), (8, 52), (0, 36)]
    ribbon(b, pts, 6, ground, WHITE, (0.82, 0.8, 0.74), step=8)
    # the court: a white wall with merlons about the knoll, a gate-tower each side of the gate
    yk = ground(0, 0)
    wall = [(34 * math.cos(a), 30 * math.sin(a)) for a in (math.tau * k / 16 + math.pi / 2 for k in range(16))]
    path_wall(b, wall, lambda x, z: ground(x, z), 6.5, 2.4, WHITE, W, closed=True, merlon=4, skip={0})
    for s in (-1, 1):
        gx, gz = s * 8.5, 30.5
        ntower(b, gx, gz, ground(gx, gz), 3.6, 11, roof=PAINT, roof_col=RC, n=8)
    nhouse(b, -16, ground(-16, -12) + LIFT, -12, 0.35, 16, 11, 7, hipped=True, roof=PAINT)
    # the tower of Tar-Minastir
    y0 = yk
    H, r0, r1 = 124.0, 9.0, 6.6
    tall_tower(b, 6, -4, y0, r0, r1, H, n=8, face=math.pi / 2)
    yt = y0 + H
    revolve(b, 6, yt - 4, -4, [(r1, 0), (r1 + 2.6, 3), (r1 + 2.6, 4.4)], 8, WHITE, mul(W, 1.02), phase=math.pi / 8)
    ring = circle(6, -4, r1 + 2.6, 16)
    for k in range(16):                                                      # merlons round the walk
        if k % 2:
            continue
        (ax, az), (bx, bz) = ring[k], ring[(k + 1) % 16]
        mx, mz = (ax + bx) / 2, (az + bz) / 2
        obox(b, Frame(mx, yt + 0.4, mz, math.atan2(mx - 6, mz + 4)), -1.6, 1.6, 0, 3.2, -0.7, 0.7, WHITE, W)
    # the westward balcony, on corbels, near the tower's head
    yb = yt - 16
    fz = -4 + r1 * 0.98
    obox(b, Frame(6, yb, fz, 0), -6, 6, -0.8, 1.2, 0, 7.5, WHITE, mul(W, 1.02))
    for u in (-4.5, 0, 4.5):
        beam(b, (6 + u, yb - 6, fz), (6 + u, yb - 0.4, fz + 6.5), 0.8, WHITE, mul(W, 0.9))
    for (u0, w0, u1, w1) in ((-6, 0.2, -6, 7.5), (-6, 7.5, 6, 7.5), (6, 7.5, 6, 0.2)):
        obox(b, Frame(6, yb, fz, 0), min(u0, u1) - 0.5, max(u0, u1) + 0.5, 1.2, 3.6, min(w0, w1) - 0.5,
             max(w0, w1) + 0.5, WHITE, W)
    b.face([(3, yb + 1.3, fz + 0.15), (9, yb + 1.3, fz + 0.15), (9, yb + 9, fz + 0.15), (6, yb + 11, fz + 0.15),
            (3, yb + 9, fz + 0.15)], PAINT, DARK, d=(0, 0, 1))
    # a small turret on the walk, and the slender roof
    cone(b, 6, -4, r1 * 0.8, yt + 0.4, yt + 26, 8, PAINT, RC)
    cone(b, 6, -4, 0.8, yt + 24, yt + 34, 5, PAINT, GC)
    # the trees about the hill's foot
    for _ in range(40):
        x, z = rng.uniform(-E + 15, E - 15), rng.uniform(-E + 15, E - 15)
        if math.hypot(x, z) < 90 or min(math.hypot(x - px, z - pz) for px, pz in pts) < 14:
            continue
        tree(b, x, ground(x, z), z, rng.uniform(14, 20), rng.uniform(5, 7), rng.choice(GREENS))
    return b, (2 * E, 2 * E), 160


def tower_of_meneldur():
    """UT 'A Description of Númenor': in the far north of the Forostar, about Sorontil, where the land fell sheer into
    the sea and the Eagles dwelt, Tar-Meneldur, a watcher of the stars, built a tall tower to follow the movements of
    the heavens. A rocky crag on the moors, a tall grey-white tower with an open, columned top under a light dome for
    star-gazing, and a lodge. Original design."""
    b = B(9691)
    rng = b.rng
    E = 200.0

    def raw(x, z):
        r = math.hypot(x, z)
        return 40 * (1 - smooth(20, 150, r)) ** 1.2 + 10 * fbm(x, z, 30, 3, 3.0) - 0.08 * z
    ground = faded(raw, -E, E, -E, E, 24)
    field(b, -E, E, -E, E, 40, 40, ground, _paint(rock=(0.34, 0.32, 0.3), grass=(0.5, 0.52, 0.3), steep=0.75,
                                                  rock_mat=ROCK, grass_mat=PAINT), jitter=0.2)
    y = ground(0, 0)
    ntower(b, 0, 0, y, 9, 104, roof=None, wall_col=(0.86, 0.86, 0.84))
    revolve(b, 0, y + 104, 0, [(10, 0), (12.5, 2), (12.5, 3.5), (10, 3.5)], 12, WHITE, W)
    for k in range(8):
        a = math.tau * k / 8
        cyl(b, 9.5 * math.cos(a), 9.5 * math.sin(a), 0.9, y + 107, y + 117, 6, WHITE, W)
    dome(b, 0, y + 117, 0, 10, SLATE, (0.5, 0.56, 0.66), n=12)
    nhouse(b, -26, ground(-26, 18), 18, 0.3, 16, 12, 7, hipped=True)
    for _ in range(26):
        x, z = rng.uniform(-E + 15, E - 15), rng.uniform(-E + 15, E - 15)
        if math.hypot(x, z) < 50:
            continue
        if rng.random() < 0.5:
            tree(b, x, ground(x, z), z, rng.uniform(16, 22), rng.uniform(4, 5.5), rng.choice(PINES), kind="cone")
        else:
            ico(b, (x, ground(x, z) + 2, z), rng.uniform(3, 6), ROCK, (0.6, 0.58, 0.54), squash=(1, 0.6, 1))
    return b, (2 * E, 2 * E), 130


def _downs(x, z):
    return 6 * fbm(x, z, 120, 3, 1.0) + 4 * fbm(x, z, 50, 2, 6.0)


def emerie():
    """UT 'Aldarion and Erendis', 'A Description of Númenor': Emerië in the Mittalmar, a land of green rolling hills
    where many sheep were kept; there Aldarion built for Erendis a white house, where she lived with her daughter
    Ancalimë, who herded sheep in her youth. A white house with its garden and orchard walls, trees about it (Erendis
    loved trees), a sheepfold, flocks on the downs. Original design."""
    b = B(9701)
    rng = b.rng
    E = 220.0
    ground = faded(_downs, -E, E, -E, E, 30)
    field(b, -E, E, -E, E, 36, 36, ground, _paint(grass=(0.66, 0.82, 0.5)))
    y = ground(0, -20)
    house = Frame(0, y, -20, 0)
    obox(b, house, -20, 20, -6, 14, -10, 10, WHITE, (0.97, 0.97, 0.95), top=False)
    hip(b, house, 40, 20, 14, 32, SLATE, RC)
    obox(b, Frame(-16, y, -2, 0), -6, 6, -6, 9, -6, 6, WHITE, (0.97, 0.97, 0.95), top=False)
    hip(b, Frame(-16, y, -2, 0), 12, 12, 9, 34, SLATE, RC)
    path_wall(b, [(-50, -50), (50, -50), (50, 40), (-50, 40)], lambda x, z: ground(x, z), 3, 1.6, WHITE,
              (0.92, 0.92, 0.9), closed=True, skip={2})
    for _ in range(18):                                                     # the orchard and garden trees
        x, z = rng.uniform(-44, 44), rng.uniform(4, 36)
        tree(b, x, ground(x, z), z, rng.uniform(8, 11), rng.uniform(3.5, 4.5),
             rng.choice([(0.95, 0.8, 0.84), (0.98, 0.96, 0.9)] + GREENS))
    path_wall(b, [(80, 20), (130, 20), (130, 70), (80, 70)], lambda x, z: ground(x, z), 2, 1.4, WHITE,
              (0.62, 0.6, 0.55), closed=True, skip={3})
    gable(b, Frame(105, ground(105, 30), 30, 0), 14, 22, 5, 38, WHITE, SLATE, (0.66, 0.64, 0.58), RC)
    for _ in range(90):
        a, r = rng.uniform(0, math.tau), rng.uniform(70, 200)
        x, z = r * math.cos(a), r * math.sin(a)
        if abs(x) < E - 20 and abs(z) < E - 20:
            sheep(b, x, ground(x, z), z, rng, s=1.3)
    for _ in range(20):
        x, z = rng.uniform(-E + 15, E - 15), rng.uniform(-E + 15, E - 15)
        if math.hypot(x, z) < 70:
            continue
        tree(b, x, ground(x, z), z, rng.uniform(14, 20), rng.uniform(6, 8), rng.choice(OAKS))
    return b, (2 * E, 2 * E), 30


def hyarastorni():
    """UT 'Aldarion and Erendis': Hyarastorni, the house of Hallatan the Sheep-lord in the Mittalmar, where Aldarion came
    after Erendis received him coldly and saw his companion Ulbar's warm homecoming. A manor of grey-white stone on the
    downs: the long hall and two wings about a court, walled, a gate to the front (+Z); a round dovecote, a pond, barns
    along the lane; round dry-stone sheepfolds out on the downs, each with its shepherd's hut, flocks all about;
    hedgerows. Original design."""
    b = B(9711)
    rng = b.rng
    E = 220.0
    ground = faded(_downs, -E, E, -E, E, 30)
    field(b, -E, E, -E, E, 36, 36, ground, _paint(grass=(0.68, 0.8, 0.5)))
    WC = (0.82, 0.8, 0.74)
    y0 = ground(0, -10)
    # the manor: the hall across the back of the court, a wing either side, chimneys
    hall = Frame(0, y0, -30, 0)
    obox(b, hall, -30, 30, -6, 12, -9, 9, STONE, WC, top=False)
    hip(b, hall, 60, 18, 12, 34, SLATE, RC)
    for s_ in (-1, 1):
        wing = Frame(s_ * 24, y0, -4, 0)
        obox(b, wing, -6.5, 6.5, -6, 8, -18, 18, STONE, mul(WC, 0.97), top=False)
        hip(b, wing, 13, 36, 8, 36, SLATE, mul(RC, 0.95))
        cyl(b, s_ * 24, -16, 1.8, y0 + 8, y0 + 17, 6, STONE, mul(WC, 0.9))                  # its chimney
    for u in (-18, 18):
        obox(b, hall, u - 2, u + 2, 10, 20, -2, 2, STONE, mul(WC, 0.9))                        # the hall's chimneys
    door = [hall(-3, 0.2, 9.1), hall(3, 0.2, 9.1), hall(3, 7, 9.1), hall(0, 8.6, 9.1), hall(-3, 7, 9.1)]
    b.face([tuple(p_) for p_ in door], PAINT, DARK, d=(0, 0, 1))
    for u in (-22, -13, 13, 22):                                                              # its windows (lit at night)
        b.face([tuple(hall(u - 1.6, 4.5, 9.1)), tuple(hall(u + 1.6, 4.5, 9.1)), tuple(hall(u + 1.6, 8.5, 9.1)),
                tuple(hall(u - 1.6, 8.5, 9.1))], PAINT, (0.98, 0.86, 0.5), d=(0, 0, 1))
    # the court's wall and gate, the court paved
    prism(b, [(-17, -21), (17, -21), (17, 18), (-17, 18)], y0 - 1, y0 + 0.4, STONE, (0.7, 0.68, 0.62))
    path_wall(b, [(-31, 16), (-31, 30), (-5, 30)], lambda x, z: ground(x, z), 3.2, 1.6, STONE, mul(WC, 0.92))
    path_wall(b, [(5, 30), (31, 30), (31, 16)], lambda x, z: ground(x, z), 3.2, 1.6, STONE, mul(WC, 0.92))
    for s_ in (-1, 1):
        obox(b, Frame(s_ * 6, ground(s_ * 6, 30), 30, 0), -1.6, 1.6, -2, 6, -1.6, 1.6, STONE, WC)
    # the dovecote, the pond, the barns along the lane
    dx, dz = -52.0, 18.0
    cyl(b, dx, dz, 6, ground(dx, dz) - 2, ground(dx, dz) + 14, 10, STONE, WC, top=False)
    cone(b, dx, dz, 7.4, ground(dx, dz) + 14, ground(dx, dz) + 24, 10, SLATE, RC)
    px, pz = 54.0, 30.0
    pyy = max(ground(x, z) for x, z in circle(px, pz, 15, 12)) + 0.5
    prism(b, circle(px, pz, 15.5, 12), pyy - 4, pyy + 0.3, PAINT, (0.36, 0.42, 0.24))               # its grassy bank
    b.face([(x, pyy + 0.45, z) for x, z in circle(px, pz, 13, 12)], PAINT, (0.2, 0.36, 0.44), d=(0, 1, 0))
    lane = [(0, 30), (4, 70), (-6, 120), (6, 170), (0, E - 4)]
    ribbon(b, lane, 7, ground, PAINT, (0.6, 0.54, 0.42), step=8)
    for (x, z, yaw, w, d) in ((-30, 74, 0.05, 14, 32), (30, 92, -0.05, 14, 28), (-26, 118, 0.1, 12, 22)):
        gable(b, Frame(x, ground(x, z), z, yaw + math.pi / 2), w, d, 6.5, 42, STONE, SLATE, mul(WC, 0.92),
              mul(RC, 0.88))
    # round folds of dry stone out on the downs, a shepherd's hut by each, the flocks
    folds = ((-120, 64), (118, -44), (-96, -112), (120, 110))
    for (cx, cz) in folds:
        ring = [(cx + 30 * math.cos(t), cz + 30 * math.sin(t)) for t in (math.tau * k / 14 for k in range(14))]
        path_wall(b, ring, lambda x, z: ground(x, z), 1.8, 1.4, STONE, (0.66, 0.64, 0.58), closed=True, skip={3})
        hx, hz = cx + 40, cz + 8
        cyl(b, hx, hz, 4.2, ground(hx, hz) - 2, ground(hx, hz) + 4, 8, STONE, (0.7, 0.68, 0.62), top=False)
        cone(b, hx, hz, 5.2, ground(hx, hz) + 4, ground(hx, hz) + 9.5, 8, SLATE, mul(RC, 0.9))
        for _ in range(22):
            a_, r_ = rng.uniform(0, math.tau), rng.uniform(0, 25)
            x, z = cx + r_ * math.cos(a_), cz + r_ * math.sin(a_)
            sheep(b, x, ground(x, z), z, rng, s=1.3)
    for _ in range(70):
        a_, r_ = rng.uniform(0, math.tau), rng.uniform(70, 200)
        x, z = r_ * math.cos(a_), r_ * math.sin(a_)
        if abs(x) < E - 20 and abs(z) < E - 20 and min(math.hypot(x - fx, z - fz) for fx, fz in folds) > 34:
            sheep(b, x, ground(x, z), z, rng, s=1.3)
    # hedgerows: lines of small trees along the field-bounds, and oaks about the house
    for (x0, z0, x1, z1) in ((-E + 20, -60, -40, -60), (40, -80, E - 20, -80), (-150, 20, -150, E - 20), (80, 150, E - 20, 150)):
        n = int(math.hypot(x1 - x0, z1 - z0) / 11)
        for k in range(n):
            x, z = x0 + (x1 - x0) * k / n + rng.uniform(-2, 2), z0 + (z1 - z0) * k / n + rng.uniform(-2, 2)
            tree(b, x, ground(x, z), z, rng.uniform(7, 10), rng.uniform(3.5, 5), rng.choice(OAKS))
    for (x, z) in ((-44, -40), (46, -36), (-60, -10), (66, 4), (40, -56)):
        tree(b, x, ground(x, z), z, rng.uniform(16, 20), rng.uniform(7, 9), rng.choice(OAKS))
    return b, (2 * E, 2 * E), 25


# ============================================================ Middle-earth: Vinyalondë
def vinyalonde():
    """UT 'Aldarion and Erendis'; 'The History of Galadriel and Celeborn', Appendix D: Vinyalondë, the haven Aldarion
    and the Venturers made at the mouth of the Gwathló, between great forests, to get timber for their ships; often
    wrecked by storm-floods and by the hostile men of the coasts, and walled against them; later Lond Daer. A stone
    quay on the river with ships at its jetties, a shipyard of slipways with hulls on the stocks, the great wood-stores
    in neat stacks, a fort with corner towers and a keep, a street of houses, a palisade with its ditch round the
    landward side, stumps where the forest has been felled and the forest beyond. The river runs along +Z on the east
    (x > 56). Original design."""
    b = B(9721)
    rng = b.rng
    E = 300.0
    WL = 2.0
    SC = (0.78, 0.76, 0.72)
    WOOD = (0.52, 0.4, 0.27)

    def raw(x, z):
        y = 6 + 2 * fbm(x, z, 60, 3, 2.0)                                     # (low: the map's own ground shows)
        return y + (WL - 6 - y) * smooth(30, 70, x)                         # the river east of the haven (x > 50)
    ground = faded(raw, -E, E, -E, E, 30)

    def pal_r(a):                                                            # the palisade's arc round the landward side
        return 228 + 10 * math.sin(3 * a + 1.0)

    def paint(x, z, y, n):
        inside = math.hypot(x - 50, z) < pal_r(math.atan2(z, x - 50)) - 8 and x < 46
        if y < WL + 1.2:
            return PAINT, mul((0.62, 0.57, 0.44), 0.92 + 0.1 * fbm(x, z, 20))                   # mud of the shore
        if inside:                                                                               # trodden, chip-strewn
            return PAINT, mul((0.56, 0.54, 0.38), 0.88 + 0.16 * fbm(x, z, 25, 3, 6.0))
        return PAINT, mul((0.5, 0.56, 0.33), 0.86 + 0.16 * fbm(x, z, 30, 3, 4.0))
    field(b, -E, E, -E, E, 48, 48, ground, paint)
    b.face([(56, WL, -E), (E, WL, -E), (E, WL, E), (56, WL, E)], PAINT, (0.2, 0.36, 0.4), d=(0, 1, 0))
    # The stone quay along the river, its jetties of timber, ships moored at them.
    for z0, z1 in ((-225, 10), (114 - 40, 114 - 30), (154, 185)):           # (broken where the slips run down)
        obox(b, Frame(49, 0, (z0 + z1) / 2, 0), -7, 7, -6, 4.2, -(z1 - z0) / 2, (z1 - z0) / 2, STONE, SC)
        obox(b, Frame(49, 4.2, (z0 + z1) / 2, 0), -7, 7, 0, 0.6, -(z1 - z0) / 2, (z1 - z0) / 2, PAINT, (0.62, 0.6, 0.55))
    for z in (-170, -80, 160):
        obox(b, Frame(80, 0, z, 0), -24, 24, -6, 4.0, -4, 4, TIMBER, WOOD)
        for s in (-1, 1):
            for x in (64, 80, 96):
                cyl(b, x, z + s * 4.6, 0.9, -4, 6, 5, TIMBER, mul(WOOD, 0.8))
    nship(b, 106, 0, -152, 0.0, 58, masts=3, sail=False)
    nship(b, 104, 0, -62, 0.03, 50, masts=2, sail=True)
    nship(b, 100, 0, 178, -0.02, 42, masts=1, sail=False)
    # The shipyard: slipways down to the river, hulls on the stocks with their ribs, props and staging.
    for k in range(3):
        z = 22 + 40 * k
        ribbon(b, [(-46, z), (66, z)], 20, ground, PAINT, (0.4, 0.31, 0.21), lift=0.5, step=6)   # the slip, down into the river
        for x in range(-40, 64, 8):
            obox(b, Frame(x, ground(x, z) + LIFT + 0.5, z, 0), -0.6, 0.6, 0, 0.5, -10, 10, PAINT, (0.5, 0.39, 0.26))
        y0 = ground(0, z) + 4
        if k == 1:                                                           # one hull planked, nearly ready to launch
            nship(b, 4, y0, z, math.pi / 2, 54, masts=0, sail=False)
        else:                                                                # the others still bare ribs on the keel
            beam(b, (-26, y0 - 1.5, z), (34, y0 - 1.5, z), 0.8, TIMBER, mul(WOOD, 0.85))
            for j in range(9):
                x = -22 + 6.5 * j
                hw = 6.5 * math.sin(math.pi * (j + 0.6) / 9.2)
                for s in (-1, 1):
                    beam(b, (x, y0 - 1.5, z), (x, y0 + 2.5, z + s * hw), 0.45, TIMBER, (0.58, 0.45, 0.3))
                    beam(b, (x, y0 + 2.5, z + s * hw), (x, y0 + 7.5, z + s * hw * 1.1), 0.45, TIMBER, (0.58, 0.45, 0.3))
        for s in (-1, 1):                                                    # props along the sides
            for x in (-16, 4, 24):
                beam(b, (x, ground(x, z + s * 13) - 1, z + s * 13), (x, y0 + 3, z + s * 7.5), 0.5, TIMBER, mul(WOOD, 0.8))
    # The wood-stores: stacks of squared logs, ends showing, in rows on the yard.
    for i in range(4):
        for j in range(6):
            x, z = -150 + 26 * i, -10 + 30 * j + (8 if i % 2 else 0)
            y = ground(x, z)
            h = rng.uniform(4.5, 8.0)
            fr = Frame(x, y, z, rng.uniform(-0.04, 0.04))
            obox(b, fr, -9, 9, -1, h, -5, 5, PAINT, mul((0.55, 0.42, 0.28), rng.uniform(0.9, 1.1)))
            for w in (-3.3, 0, 3.3):                                         # the top course of logs
                p0, p1 = fr(-9, h + 0.6, w), fr(9, h + 0.6, w)
                beam(b, tuple(p0), tuple(p1), 0.75, PAINT, mul((0.6, 0.46, 0.3), rng.uniform(0.9, 1.08)))
            for s in (-1, 1):                                                # the log-ends, pale where they were sawn
                obox(b, Frame(x, y, z, 0), s * 9 - 0.2, s * 9 + 0.2, 0, h - 0.4, -4.6, 4.6, PAINT, (0.78, 0.66, 0.46))
    # The fort at the north end by the river: a curtain with corner towers, a keep, a gate to the town.
    FX, FZ = -6, -214
    fort = [(FX - 50, FZ - 40), (FX + 50, FZ - 40), (FX + 50, FZ + 40), (FX - 50, FZ + 40)]
    path_wall(b, fort, lambda x, z: ground(x, z), 12, 4.5, STONE, SC, closed=True, merlon=5, skip={2})
    path_wall(b, [(FX + 50, FZ + 40), (FX + 10, FZ + 40)], lambda x, z: ground(x, z), 12, 4.5, STONE, SC, merlon=5)
    path_wall(b, [(FX - 10, FZ + 40), (FX - 50, FZ + 40)], lambda x, z: ground(x, z), 12, 4.5, STONE, SC, merlon=5)
    for x, z in fort:
        ntower(b, x, z, ground(x, z), 7, 20, roof=SLATE, wall=STONE, wall_col=SC, n=10)
    for s in (-1, 1):
        ntower(b, FX + s * 12, FZ + 40, ground(FX, FZ + 40), 5, 17, roof=SLATE, wall=STONE, wall_col=SC, n=8)
    ntower(b, FX + 14, FZ - 12, ground(FX + 14, FZ - 12), 11, 42, roof=SLATE, wall=STONE, wall_col=SC, n=12)
    house2(b, Frame(FX - 22, ground(FX - 22, FZ - 6), FZ - 6, 0), 22, 34, 9, 36, STONE, SLATE, SC, RC, hipped=True)
    # The street from the fort's gate south toward the yard, houses either side; a few more by the quay.
    street = [(FX, FZ + 44), (FX - 4, -110), (FX - 12, -40)]
    ribbon(b, street, 9, ground, PAINT, (0.66, 0.62, 0.52), step=8)
    for k in range(7):
        z = FZ + 62 + k * 17
        for s in (-1, 1):
            if rng.random() < 0.15:
                continue
            x = FX - 2 - 0.08 * (z - FZ) * 0.6 + s * 14
            house2(b, Frame(x, ground(x, z), z, math.pi / 2), 9, 14, 6, 40, STONE, SLATE,
                   mul(SC, rng.uniform(0.92, 1.04)), mul(RC, rng.uniform(0.9, 1.05)))
    for z in (-130, -110, -40, 0):
        house2(b, Frame(28, ground(28, z), z, 0), 10, 16, 6, 40, STONE, SLATE, SC, mul(RC, 0.9))
    # The palisade round the landward side with a ditch and a gate; stumps where the forest was cleared; trees beyond.
    n = 64
    pts = []
    for k in range(n + 1):
        a = math.pi / 2 + math.pi * k / n                                   # from the river south round to the north
        r = pal_r(a)
        pts.append((50 + r * math.cos(a), r * math.sin(a)))
    for i, ((ax, az), (cx_, cz_)) in enumerate(zip(pts[:-1], pts[1:])):
        if abs(i - n // 2) <= 1:
            continue                                                         # the gate, west
        for j in range(3):
            t = j / 3
            x, z = ax + (cx_ - ax) * t, az + (cz_ - az) * t
            y = ground(x, z)
            beam(b, (x, y - 2, z), (x, y + 8 + 0.8 * math.sin(i * 1.7 + j), z), 1.0, TIMBER, (0.42, 0.32, 0.2))
    ribbon(b, [(50 + (pal_r(a) + 10) * math.cos(a), (pal_r(a) + 10) * math.sin(a))
               for a in [math.pi / 2 + math.pi * k / 40 for k in range(41)]], 7, ground, PAINT, (0.36, 0.32, 0.22),
           lift=0.3, step=8)
    for s in (-1, 1):                                                        # the gate-towers of timber
        a = math.pi + s * 0.06
        x, z = 50 + pal_r(a) * math.cos(a), pal_r(a) * math.sin(a)
        obox(b, Frame(x, ground(x, z), z, 0), -4, 4, -2, 14, -4, 4, TIMBER, mul(WOOD, 0.85))
        hip(b, Frame(x, ground(x, z), z, 0), 9, 9, 14, 40, SLATE, RC)
    for _ in range(140):
        x, z = rng.uniform(-E + 10, 40), rng.uniform(-E + 10, E - 10)
        d = math.hypot(x - 50, z) - pal_r(math.atan2(z, x - 50))
        if d < 18:
            continue
        y = ground(x, z)
        if d < 60 or rng.random() < 0.35:
            cyl(b, x, z, 1.6, y - 1, y + 2.2, 5, TIMBER, (0.5, 0.4, 0.28))   # stumps where the forest was felled
        else:
            tree(b, x, y, z, rng.uniform(12, 18), rng.uniform(4, 6.5), rng.choice(OAKS + PINES),
                 kind=rng.choice(["round", "round", "cone"]))
    return b, (2 * E, 2 * E), 45


# ============================================================ kits
def town_numenor():
    """A town of the Númenóreans (UT 'A Description of Númenor'): white houses with slate roofs in rows along its
    streets, a paved square with the hall and a tall tower, a ring lane inside a low white wall with round towers and
    two gates (front +Z, back); gardens, and tilled strips outside. Kit piece. Original design."""
    from make_map_free import _street_town
    b = B(9731)
    rng = b.rng
    E = 200.0
    ground = faded(_downs, -E, E, -E, E, 30)
    field(b, -E, E, -E, E, 30, 30, ground, _paint(grass=(0.7, 0.8, 0.52)))
    pts = [(130 * math.sin(a), 130 * math.cos(a)) for a in (math.tau * k / 24 for k in range(24))]
    path_wall(b, pts, lambda x, z: ground(x, z), 7, 3, WHITE, W, closed=True, merlon=5, skip={0, 12})
    for k in range(2, 24, 4):
        x, z = pts[k]
        ntower(b, x, z, ground(x, z), 5.5, 15, roof=SLATE, n=8)
    for zc in (130, -130):                                                  # the gate-towers
        for s_ in (-1, 1):
            ntower(b, s_ * 11, zc, ground(s_ * 11, zc), 5, 18, roof=SLATE, n=8)
    # the square, the hall on its north side, the tower
    sy = ground(0, 0)
    prism(b, circle(0, 0, 26, 16), sy - 2, sy + 0.5, WHITE, (0.84, 0.83, 0.79))
    nhouse(b, 0, sy, -38, 0, 34, 16, 12, hipped=True)
    ntower(b, 20, -20, sy, 7.5, 42, roof=SLATE, roof_col=mul(GC, 0.85))
    cyl(b, -8, 6, 3, sy, sy + 1.8, 8, WHITE, mul(W, 0.9))                  # a fountain basin
    ring_ = [(92 * math.sin(a), 92 * math.cos(a)) for a in (math.tau * k / 24 for k in range(25))]
    ROOFS = [RC, mul(RC, 0.86), (0.48, 0.54, 0.6), (0.62, 0.5, 0.4)]
    placed = _street_town(b, rng, [[(0, 126), (0, 28)], [(0, -28), (0, -126)], [(-118, 4), (-28, 0)],
                                   [(28, 0), (118, -4)], ring_], WHITE, SLATE, W, ROOFS, size=(9, 13), h=(6, 10),
                          half=4.0, avoid=((0, 0, 30), (0, -38, 22), (20, -20, 12)), R=120, pave=(0.74, 0.72, 0.66),
                          ground=ground, skip=0.1)
    for _ in range(40):                                                     # gardens behind the houses
        x, z = rng.uniform(-110, 110), rng.uniform(-110, 110)
        if math.hypot(x, z) > 112 or math.hypot(x, z) < 34:
            continue
        if all(math.hypot(x - px, z - pz) > pr + 4 for px, pz, pr in placed) and abs(x) > 8 and abs(z) > 8:
            tree(b, x, ground(x, z), z, rng.uniform(8, 12), rng.uniform(3.5, 5), rng.choice(GREENS + OAKS))
    for (fx, fz, yaw, n) in ((-150, 150, 0.75, 4), (152, 148, -0.75, 4), (150, -150, 0.8, 4), (-152, -148, -0.8, 4)):
        _strips(b, rng, ground, fx, fz, yaw, n, 8, 36)
    for _ in range(24):
        x, z = rng.uniform(-E + 15, E - 15), rng.uniform(-E + 15, E - 15)
        if math.hypot(x, z) < 145 or (abs(x) < 16):
            continue
        if min(math.hypot(x - fx, z - fz) for fx, fz in ((-150, 150), (152, 148), (150, -150), (-152, -148))) < 32:
            continue
        tree(b, x, ground(x, z), z, rng.uniform(12, 17), rng.uniform(5, 6.5), rng.choice(GREENS))
    ribbon(b, [(0, 134), (0, E - 4)], 8, ground, PAINT, (0.66, 0.6, 0.48), step=8)
    ribbon(b, [(0, -134), (0, -E + 4)], 8, ground, PAINT, (0.66, 0.6, 0.48), step=8)
    return b, (2 * E, 2 * E), 60


def _strips(b, rng, ground, cx, cz, yaw, n, sw, L, lift=2.2):
    """Tilled strips, ploughed, green and ripe by turns, raised a little and banked about with a low hedge (the map's
    own ground then does not cover them)."""
    cols = [(0.5, 0.38, 0.24), (0.78, 0.68, 0.32), (0.48, 0.6, 0.3), (0.58, 0.46, 0.27), (0.82, 0.72, 0.38)]
    hedge = (0.24, 0.32, 0.14)
    f = Frame(cx, 0, cz, yaw)
    segs = max(2, int(L / 14))

    def at(u, w, dy):
        p = f(u, 0, w)
        return (p.x, ground(p.x, p.z) + dy, p.z)
    for i in range(n):
        u0, u1 = -n * sw / 2 + i * sw + 0.5, -n * sw / 2 + (i + 1) * sw - 0.5
        c = cols[(i * 2 + rng.randrange(2)) % len(cols)]
        for k in range(segs):
            w0, w1 = -L / 2 + L * k / segs, -L / 2 + L * (k + 1) / segs
            b.face([at(u0, w0, lift), at(u1, w0, lift), at(u1, w1, lift), at(u0, w1, lift)], PAINT,
                   mul(c, 0.96 + 0.04 * (k % 2)), d=(0, 1, 0))
            for u, sd in ((u0, -1), (u1, 1)):
                b.face([at(u, w0, -3), at(u, w1, -3), at(u, w1, lift), at(u, w0, lift)], PAINT, hedge,
                       away=tuple(f((u0 + u1) / 2, ground(*tuple(f(u, 0, w0))[::2]), (w0 + w1) / 2)))
        for w in (-L / 2, L / 2):
            b.face([at(u0, w, -3), at(u1, w, -3), at(u1, w, lift), at(u0, w, lift)], PAINT, hedge,
                   away=tuple(f((u0 + u1) / 2, 0, -w)))


def village_numenor():
    """A village of the Númenóreans (UT 'A Description of Númenor': farms, orchards and flocks over the green land):
    white houses with slate roofs along a winding lane and a side way, a green with a great tree and a well, a hall
    with a little tower, orchards in blossom, tilled strips banked with hedges. Kit piece. Original design."""
    from make_map_free import _street_town
    b = B(9741)
    rng = b.rng
    E = 150.0
    ground = faded(_downs, -E, E, -E, E, 26)
    field(b, -E, E, -E, E, 26, 26, ground, _paint(grass=(0.72, 0.8, 0.52)))
    lane = [(-146, 34), (-96, 22), (-50, 8), (-6, 2), (40, -6), (90, -18), (146, -10)]
    side = [(-6, -2), (-2, -46), (10, -92)]
    GX, GZ = 2.0, 34.0                                                     # the green
    ROOFS = [RC, mul(RC, 0.88), (0.5, 0.56, 0.62), (0.62, 0.5, 0.4)]
    placed = _street_town(b, rng, [lane, side], WHITE, SLATE, W, ROOFS, size=(9, 13), h=(6, 9), half=3.5,
                          avoid=((GX, GZ, 26), (-40, -50, 18)), R=128, pave=(0.66, 0.6, 0.48), ground=ground, skip=0.2)
    # the green: grass, a great tree, the well; the hall and its tower on its edge
    gy = ground(GX, GZ)
    tree(b, GX - 6, gy, GZ + 4, 22, 11, OAKS[1])
    cyl(b, GX + 10, GZ - 6, 2.6, gy - 1, gy + 1.6, 8, WHITE, mul(W, 0.9))
    for s_ in (-1, 1):
        beam(b, (GX + 10 + s_ * 2.2, gy + 1.6, GZ - 6), (GX + 10 + s_ * 2.2, gy + 5.6, GZ - 6), 0.25, PAINT, (0.36, 0.26, 0.16))
    beam(b, (GX + 7.6, gy + 5.6, GZ - 6), (GX + 12.4, gy + 5.6, GZ - 6), 0.25, PAINT, (0.36, 0.26, 0.16))
    hx, hz = -40.0, -50.0
    nhouse(b, hx, ground(hx, hz) + LIFT - 0.5, hz, 0.1, 26, 14, 10, hipped=True)
    ntower(b, hx + 18, hz + 2, ground(hx + 18, hz + 2), 4.5, 20, roof=SLATE, n=8)
    # orchards: rows of blossoming trees
    blossom = [(0.96, 0.78, 0.84), (0.98, 0.94, 0.88), (0.94, 0.7, 0.76)]
    for (ox, oz, yaw) in ((60, 50, 0.2), (-90, -40, -0.15)):
        f = Frame(ox, 0, oz, yaw)
        for i in range(4):
            for j in range(5):
                p = f(-15 + 10 * i, 0, -20 + 10 * j)
                tree(b, p.x, ground(p.x, p.z), p.z, rng.uniform(7, 9), rng.uniform(3.2, 4.2),
                     rng.choice(blossom + GREENS[:1]))
    # tilled strips out beyond the houses
    for (fx, fz, yaw, n) in ((-100, 96, 0.3, 5), (96, 84, -0.25, 5), (96, -92, 0.1, 4), (-104, -104, -0.2, 4)):
        _strips(b, rng, ground, fx, fz, yaw, n, 8, 40)
    for _ in range(30):
        x, z = rng.uniform(-E + 15, E - 15), rng.uniform(-E + 15, E - 15)
        if math.hypot(x, z) < 110 or any(math.hypot(x - fx, z - fz) < 34 for fx, fz in
                                         ((-100, 96), (96, 84), (96, -92), (-104, -104))):
            continue
        tree(b, x, ground(x, z), z, rng.uniform(10, 14), rng.uniform(4, 5.5), rng.choice(GREENS + OAKS))
    return b, (2 * E, 2 * E), 25


# ============================================================ Middle-earth: Ost-in-Edhil
def ost_in_edhil():
    """Silm 'Of the Rings of Power'; UT 'Concerning Galadriel and Celeborn'; FR II-3, II-4: Ost-in-Edhil, the city of
    the Elven-smiths of Eregion (Hollin), begun about SA 750 near the Sirannon below the West-gate of Moria, with which
    it was joined by a highroad; there the Gwaith-i-Mírdain under Celebrimbor forged the Rings of Power. Hollin was
    named for its holly-trees. A walled city of pale stone on a low rise: the House of the Mírdain, a long hall with
    a high tower and forge chimneys glowing, halls and houses, the gate and the road out east toward Moria; holly all
    about. The road's gate faces east (+Z). Original design."""
    from make_map_free import elf_hall, elf_house, elf_tower, elf_rotunda
    b = B(9751)
    rng = b.rng
    K = Elf(wall_col=(0.9, 0.88, 0.84), roof_col=(0.18, 0.24, 0.27), terrace_col=(0.76, 0.74, 0.7))
    E = 300.0

    def raw(x, z):
        r = math.hypot(x, z * 1.15)
        return 22 * (1 - smooth(60, 230, r)) + 3 * fbm(x, z, 50, 3, 2.0)
    ground = faded(raw, -E, E, -E, E, 30)
    field(b, -E, E, -E, E, 46, 46, ground, _paint(grass=(0.64, 0.78, 0.5)))

    def top(x, z):
        return ground(x, z) + LIFT
    ring = [(190 * math.cos(a), 165 * math.sin(a)) for a in (math.tau * k / 28 for k in range(28))]
    path_wall(b, ring, lambda x, z: top(x, z) - 1, 10, 3.6, WHITE, K.wall_col, closed=True, merlon=5, skip={7})
    for k in range(0, 28, 4):
        x, z = ring[k]
        elf_tower(b, x, z, top(x, z), 5.5, 26, K, spire=14, balcony=False)
    for s in (-1, 1):                                                   # the east gate toward Moria
        elf_tower(b, s * 14, 165, top(s * 14, 165), 6.5, 30, K, spire=16, balcony=False)
    # the House of the Mírdain: a long hall, its tower, the forges' chimneys with their fires
    hf = Frame(-30, top(-30, -40), -40, 0)
    elf_hall(b, hf, 30, 70, 20, K)
    elf_tower(b, -30, -96, top(-30, -96), 9, 70, K, spire=34)
    for k in range(5):
        x, z = -2 + 6 * (k % 2), -70 + 16 * k
        cyl(b, x + 10, z, 2.6, top(x + 10, z), top(x + 10, z) + 30, 8, WHITE, (0.78, 0.76, 0.72))
        prism(b, circle(x + 10, z, 2.0, 8), top(x + 10, z) + 30, top(x + 10, z) + 31.5, PAINT, (1.0, 0.42, 0.08))
    elf_rotunda(b, 60, -40, top(60, -40), 15, 16, K)
    # halls and houses
    placed = []
    for _ in range(600):
        if len(placed) >= 40:
            break
        x, z = rng.uniform(-170, 170), rng.uniform(-140, 140)
        if math.hypot(x / 180, z / 155) > 0.92 or (-70 < x < 30 and -120 < z < 10) or (40 < x < 85 and -65 < z < -15):
            continue
        if abs(x) < 16 and z > 60:
            continue                                                    # the street to the gate
        if any(math.hypot(x - px, z - pz) < 24 for px, pz in placed):
            continue
        placed.append((x, z))
        elf_house(b, Frame(x, top(x, z), z, rng.choice((0.0, math.pi / 2))), rng.uniform(10, 13), rng.uniform(14, 19),
                  rng.uniform(8, 10), K, turret=rng.choice((-1, 0, 1)), balcony=False)
    ribbon(b, [(0, 165 + 12 * k) for k in range(12)], 12, ground, WHITE, (0.82, 0.8, 0.76), step=20)
    holly = [(0.08, 0.2, 0.08), (0.1, 0.22, 0.1), (0.07, 0.17, 0.07)]
    for _ in range(90):                                                 # the holly-trees of Hollin
        x, z = rng.uniform(-E + 15, E - 15), rng.uniform(-E + 15, E - 15)
        if math.hypot(x / 200, z / 175) < 1.05 or (abs(x) < 16 and z > 0):
            continue
        tree(b, x, ground(x, z), z, rng.uniform(9, 13), rng.uniform(4, 5.5), rng.choice(holly))
    return b, (2 * E, 2 * E), 110
