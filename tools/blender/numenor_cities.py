"""Númenor's great cities, round two: Armenelos the Golden and Rómenna, the chief haven, rebuilt on the scale of the
greatest realm of Men (Akallabêth: 'the Númenóreans... grew in wealth and power'; their ships went over all the seas,
their armaments the greatest the world had seen). Listed in make_map_numenor.py; same conventions as make_map_free.py:
real metres, +Y up, the front toward +Z, a base below y=0, at most 4 materials a piece.

Every design is original and drawn from the text only (UT 'A Description of Númenor', 'Aldarion and Erendis'; the
Akallabêth); nothing is copied from maps, films, games or paintings.
"""
import math

from make_map_free import (B, Frame, GOLD, GRASSP, LIFT, PAINT, SLATE, WHITE, beam, circle, cone, cyl, faded, fbm,
                           field, frustum, gable, hip, house2, ico, mul, obox, path_wall, prism, revolve, ribbon, smooth,
                           tree)
from numenor_pieces import (DARK, GC, GREENS, OAKS, RC, SEA, W, _paint, _sea, dome, nship, ntower, white_tree)

# A city of many stones, not one: white, cream and warm grey walls; roofs of deep blue-grey slate, of gold, of green
# copper. (All white walls and pale roofs read as one bleached disc from afar.)
WALLS = [W, W, (0.9, 0.86, 0.78), (0.86, 0.83, 0.77), (0.92, 0.9, 0.84)]
SLATES = [(0.42, 0.47, 0.56), (0.36, 0.41, 0.5), (0.48, 0.52, 0.6), (0.4, 0.44, 0.48)]
COPPER = (0.34, 0.58, 0.52)
PAVE = (0.5, 0.47, 0.41)
LAWN = (0.62, 0.74, 0.46)


def _roof(rng, gold=0.18, copper=0.06):
    r = rng.random()
    if r < gold:
        return GOLD, mul(GC, rng.uniform(0.86, 1.0))
    if r < gold + copper:
        return SLATE, COPPER
    return SLATE, mul(rng.choice(SLATES), rng.uniform(0.92, 1.06))


def city_house(b, x, y, z, yaw, rng, w, d, h, gold=0.18):
    """A town-house of Númenor: white or cream walls of two to four storeys, a hipped or gabled roof of slate or gold,
    a row of dark windows under the eaves."""
    mat, rc = _roof(rng, gold)
    f = Frame(x, y, z, yaw)
    house2(b, f, w, d, h, 32 if rng.random() < 0.5 else 38, WHITE, mat, rng.choice(WALLS), rc, hipped=rng.random() < 0.55)
    if h > 14:
        for k in range(max(1, int(w / 6))):                                 # windows on the street face (+Z)
            u = -w / 2 + (k + 0.5) * w / max(1, int(w / 5))
            obox(b, f, u - 0.7, u + 0.7, h - 4.2, h - 2.2, d / 2, d / 2 + 0.08, PAINT, DARK)
    return f


def domed_hall(b, x, y, z, yaw, w, d, h, dome_col, dome_mat=GOLD, r=None):
    """A hall under a dome on a drum: a square block, pilasters at its corners, the dome gold or green copper."""
    f = Frame(x, y, z, yaw)
    obox(b, f, -w / 2, w / 2, -6, h, -d / 2, d / 2, WHITE, W, top=True)
    for sx in (-1, 1):
        for sz in (-1, 1):
            obox(b, f, sx * w / 2 - 1.5 * (sx > 0) - 0.0, sx * w / 2 + 1.5 * (sx < 0) * 0, -6, h + 2.5,
                 sz * d / 2 - 1.5, sz * d / 2 + 0.5, WHITE, mul(W, 1.02))
    r = r or min(w, d) * 0.34
    cyl(b, x, z, r, y + h, y + h + r * 0.45, 14, WHITE, mul(W, 0.97), top=False)
    dome(b, x, y + h + r * 0.45, z, r, dome_mat, dome_col, n=14)
    cone(b, x, z, r * 0.12, y + h + r * 1.4, y + h + r * 1.4 + r * 0.6, 6, dome_mat, GC if dome_mat == GOLD else mul(GC, 0.85))


# ============================================================ Armenelos
AR_R, AR_H = 560.0, 70.0
BANDS = [(0.22, 1.0), (0.45, 0.74), (0.70, 0.46), (0.95, 0.16)]      # (outer edge as r/R, height as a share of H)


def ar_hill(x, z):
    """Armenelos's hill: a crown and three terraces, each a level shelf behind its wall, the last falling to the plain."""
    t = math.hypot(x, z * 1.08) / AR_R
    h = 0.0
    for edge, share in BANDS:
        h = max(h, AR_H * share * (1 - smooth(edge, edge + 0.03, t)))
    return h + 1.6 * fbm(x, z, 40, 2, 3.0) * smooth(1.0, 0.92, t)


def _ell(r, a):
    return r * math.cos(a), r * math.sin(a) / 1.08


def armenelos(temple=False):
    """Akallabêth; UT 'A Description of Númenor', 'Aldarion and Erendis': Armenelos the Golden, the City of the Kings,
    on its hill in Arandor near the Meneltarma, the greatest city of Númenor: four ring walls about the hill with many
    towers, the great gates east toward Rómenna and west toward the mountain, north and south; terraces of streets of
    white houses of many storeys under slate and gold, domed halls at the crossings of the ways, gardens and trees; on
    the crown the King's House under its golden roofs and great dome, Elros's tower with the eagles' eyrie at its top,
    the tallest thing in the city, and the King's court where the White Tree Nimloth grew. With `temple`: after SA
    3262, Nimloth burnt and Sauron's temple on the hill in the midst of the city, round, 500 feet across and 500 high,
    its silver dome blackened by smoke (Akallabêth). Original design."""
    b = B(9631 if not temple else 9632)
    rng = b.rng
    E = 640.0
    ground = faded(ar_hill, -E, E, -E, E, 40)

    def top(x, z):
        return ground(x, z) + LIFT

    def paint(x, z, y, n):
        v = 0.9 + 0.12 * fbm(x, z, 30, 3, 4.0)
        t = math.hypot(x, z * 1.08) / AR_R
        if n.y < 0.72:
            return WHITE, mul((0.74, 0.72, 0.68), v)                          # the terraces' faced walls
        if t < 0.965:
            g = fbm(x, z, 70, 2, 9.0)
            if g > 0.32 and t > 0.25:
                return PAINT, mul(LAWN, v)                                    # gardens within the walls
            return WHITE, mul(PAVE, v)                                        # paved streets and courts
        return PAINT, mul((0.72, 0.82, 0.56), v)                               # (the plain: the map's own covers it)
    field(b, -E, E, -E, E, 72, 72, ground, paint,
          keep=lambda x, z: math.hypot(x, z * 1.08) < AR_R * 1.04)   # (beyond the walls, the map's own plain)
    # --- the ring walls at the terraces' edges, towers along them; gates at the four quarters
    walls = [(0.95, 22, 7.0, 36), (0.70, 17, 6.0, 22), (0.45, 15, 5.0, 14), (0.22, 13, 4.5, 8)]
    gates = (0.0, math.pi / 2, math.pi, 3 * math.pi / 2)
    for k_w, (e, h, th, nt) in enumerate(walls):
        R = AR_R * e
        n = 72 if k_w == 0 else 48
        pts = [_ell(R, math.tau * k / n) for k in range(n)]
        skip = {round(g / math.tau * n) % n for g in gates} if k_w < 3 else {round(math.pi / 2 / math.tau * n)}
        skip |= {(s + 1) % n for s in skip} | {(s - 1) % n for s in skip}
        path_wall(b, pts, lambda x, z: top(x, z) - 1.5, h, th, WHITE, mul(W, 0.96), closed=True, merlon=6 if k_w == 0 else 0,
                  skip=skip)   # (battlements on the outer wall only: ~19k triangles on all four)
        for k in range(nt):
            a = math.tau * (k + 0.5) / nt
            if any(abs(math.atan2(math.sin(a - g), math.cos(a - g))) < 0.06 for g in gates):
                continue
            x, z = _ell(R, a)
            gold = k % 4 == 0 and k_w > 0
            ntower(b, x, z, top(x, z), 8.0 if k_w == 0 else 6.5, h + 12 + (6 if gold else 0),
                   roof=GOLD if gold else SLATE, roof_col=GC if gold else SLATES[k % 4], n=8)
    for k_w, e in enumerate((0.95, 0.70, 0.45)):                             # the gate-houses
        for g in gates:
            for s in (-1, 1):
                x, z = _ell(AR_R * e, g)
                tx, tz = -math.sin(g), math.cos(g) / 1.08
                x, z = x + s * 18 * tx, z + s * 18 * tz
                ntower(b, x, z, top(x, z), 10.0 if k_w == 0 else 8.0, (44 if k_w == 0 else 34), roof=GOLD, roof_col=GC, n=8)
    # --- the great ways: avenues out from the crown through the gates, and on beyond the walls as roads
    for g in gates:
        pts = [_ell(AR_R * t, g) for t in (0.2, 0.4, 0.6, 0.8, 1.0, 1.1)]
        ribbon(b, pts, 18, ground, WHITE, mul(PAVE, 0.86), lift=0.6, step=12)
    # --- streets of houses round each terrace, facing their ring street
    rings = [(0.33, 0.05), (0.52, 0.12), (0.63, 0.16), (0.77, 0.2), (0.88, 0.22)]
    placed = []
    civic = []
    for k_r, (t, gold) in enumerate(rings):
        R = AR_R * t
        ribbon(b, [_ell(R, math.tau * k / 72) for k in range(73)], 9, ground, WHITE, mul(PAVE, 0.9), lift=0.55)
        for g in gates[k_r % 2::2] if k_r % 2 == 0 else gates:               # domed halls at some crossings
            a = g + 0.08
            x, z = _ell(R + 30, a)
            if k_r in (1, 3):
                civic.append((x, z, 26))
                domed_hall(b, x, top(x, z), z, -a, 34, 34, 18, GC if (k_r + int(g)) % 2 else COPPER,
                           dome_mat=GOLD if (k_r + int(g)) % 2 else SLATE)
        circ = math.tau * R
        s = rng.uniform(0, 10)
        while s < circ:
            a = s / R
            for side in (-1, 1):
                if rng.random() < 0.1:
                    continue
                front, depth = rng.uniform(13, 20), rng.uniform(12, 16)
                off = 4.5 + 2 + depth / 2
                x, z = _ell(R + side * off, a)
                if any(abs(math.atan2(math.sin(a - g), math.cos(a - g))) * R < 18 for g in gates):
                    continue                                                  # (the avenues)
                if any(math.hypot(x - cx, z - cz) < cr + 10 for cx, cz, cr in civic):
                    continue
                tt = math.hypot(x, z * 1.08) / AR_R
                if any(abs(tt - e) < 0.025 for e, *_ in walls):
                    continue                                                  # (clear of the ring walls)
                yaw = math.atan2(math.cos(a), math.sin(a)) + (math.pi if side < 0 else 0.0)
                h = rng.uniform(9, 17) if k_r < 4 else rng.uniform(8, 13)
                city_house(b, x, top(x, z) - 0.5, z, yaw, rng, front, depth, h, gold=gold)
                placed.append((x, z))
            s += rng.uniform(16, 24)
    # gardens' trees, about the terraces
    for _ in range(220):
        x, z = rng.uniform(-AR_R, AR_R), rng.uniform(-AR_R, AR_R)
        tt = math.hypot(x, z * 1.08) / AR_R
        if not (0.25 < tt < 0.93) or fbm(x, z, 70, 2, 9.0) < 0.36:
            continue
        if any(abs(tt - e) < 0.03 for e, *_ in walls):
            continue
        tree(b, x, top(x, z), z, rng.uniform(12, 18), rng.uniform(4.5, 6.5), rng.choice(GREENS + OAKS),
             kind=rng.choice(["round", "tall", "tall"]))
    # --- the crown: the King's House about its court
    yk = top(0, 0)
    if not temple:
        prism(b, circle(18, 20, 40, 18), yk - 1, yk + 0.6, PAINT, LAWN)    # the court of the White Tree
        for k in range(18):
            a = math.tau * k / 18
            cyl(b, 18 + 44 * math.cos(a), 20 + 44 * math.sin(a), 1.6, yk, yk + 11, 6, WHITE, W)
        white_tree(b, 18, yk + 0.6, 20, 36, rng, bloom=True)
    hall = Frame(0, yk, -82, 0)                                              # the King's House: a long hall, wings
    obox(b, hall, -72, 72, -8, 28, -22, 22, WHITE, W, top=False)
    hip(b, hall, 144, 44, 28, 30, GOLD, GC)
    for s in (-1, 1):
        wf = Frame(s * 80, yk, -40, 0)
        obox(b, wf, -14, 14, -8, 22, -40, 40, WHITE, mul(W, 0.98), top=False)
        hip(b, wf, 28, 80, 22, 32, GOLD, mul(GC, 0.94))
    obox(b, Frame(0, yk, -52, 0), -20, 20, -4, 24, -10, 10, WHITE, mul(W, 1.02), top=False)   # its porch on the court
    for k in range(9):
        cyl(b, -16 + 4 * k, -42, 1.4, yk, yk + 22, 6, WHITE, W)
    cyl(b, 0, -82, 24, yk + 28, yk + 40, 16, WHITE, W, top=False)
    dome(b, 0, yk + 40, -82, 24, GOLD, GC, n=16)
    cone(b, 0, -82, 2.4, yk + 64, yk + 78, 8, GOLD, GC)
    # Elros's tower and citadel: the tallest tower of the city, the eagles' eyrie at its top
    tx, tz = -96, 34
    ty = ntower(b, tx, tz, top(tx, tz), 15, 150, roof=None)
    prism(b, circle(tx, tz, 17, 10), ty, ty + 4, WHITE, W)
    for k in range(10):                                                     # the eyrie's ring of rough sticks
        a = math.tau * k / 10
        beam(b, (tx + 12 * math.cos(a), ty + 4.5, tz + 12 * math.sin(a)), (tx + 12 * math.cos(a + 0.9), ty + 7,
             tz + 12 * math.sin(a + 0.9)), 1.4, PAINT, (0.32, 0.24, 0.16))
    if not temple:                                                          # (the eagles left in Tar-Ancalimon's day)
        for s in (-1, 1):
            ex, ez = tx + s * 5, tz + s * 3
            ico(b, (ex, ty + 10, ez), 3.4, PAINT, (0.32, 0.22, 0.12), squash=(0.8, 1.3, 0.8))
            ico(b, (ex, ty + 14.5, ez), 1.6, PAINT, (0.9, 0.88, 0.8))
            beam(b, (ex, ty + 11, ez), (ex + s * 10, ty + 15, ez - 2), 1.3, PAINT, (0.28, 0.2, 0.12))
    for (x, z, hh) in ((92, -24, 70), (-70, -118, 60), (84, 70, 58), (-20, 100, 52)):
        ntower(b, x, z, top(x, z), 9, hh, roof=GOLD, roof_col=GC)
    if temple:
        # Sauron's temple: a round drum 500 ft across, its walls 50 ft thick, a silver dome blackened with smoke,
        # an opening at the crown whence the smoke went up (Akallabêth). Drawn a little smaller than life.
        tz = 30
        R, Hh = 70.0, 100.0
        frustum(b, circle(0, tz, R * 1.04, 24), circle(0, tz, R, 24), yk - 6, yk + Hh, WHITE, (0.4, 0.38, 0.36), top=False)
        for k in range(24):
            a = math.tau * (k + 0.5) / 24
            obox(b, Frame(R * math.cos(a), yk, tz + R * math.sin(a), math.atan2(math.cos(a), math.sin(a))), -2.5, 2.5,
                 -6, Hh - 6, -1, 5, WHITE, (0.34, 0.32, 0.3))
        revolve(b, 0, yk + Hh, tz, [(R * 1.02, 0), (R * 0.98, R * 0.22), (R * 0.86, R * 0.46), (R * 0.66, R * 0.66),
                                     (R * 0.4, R * 0.8), (R * 0.16, R * 0.85)], 24, PAINT, (0.06, 0.055, 0.055), shade=0.2)
        cyl(b, 0, tz, R * 0.16, yk + Hh + R * 0.8, yk + Hh + R * 0.92, 12, WHITE, (0.2, 0.18, 0.17), top=False)
        obox(b, Frame(0, yk, tz + R, 0), -10, 10, -4, 28, -2, 6, PAINT, DARK, top=False)
    # orchards and trees on the plain about the walls
    for _ in range(80):
        x, z = rng.uniform(-E + 20, E - 20), rng.uniform(-E + 20, E - 20)
        if math.hypot(x, z * 1.08) < AR_R * 1.0 or min(abs(x), abs(z)) < 16:
            continue
        tree(b, x, ground(x, z), z, rng.uniform(13, 19), rng.uniform(5, 7), rng.choice(GREENS + OAKS))
    return b, (2 * E, 2 * E), 230 if not temple else 260


def armenelos_temple():
    return armenelos(temple=True)


# ============================================================ Rómenna
def romenna():
    """UT 'Aldarion and Erendis', 'A Description of Númenor'; Akallabêth: Rómenna, the chief haven of Númenor at the
    head of its firth on the east coast, through which all the traffic with Middle-earth passed, and whence the great
    fleets sailed. The harbour held between two great sea-walls (Aldarion enlarged the haven), walled and towered, their
    heads two round bastions bearing tall light-towers, a sea-gate between them; within, quays all about lined with
    store-houses, stairs down to the water, the shipyards where the best shipwrights worked with hulls on the stocks and
    slipways, timber from Middle-earth stacked in the yards, the Venturers' great ships at the quays and riding in the
    harbour; Vëantur's house with its own quay; the town of white houses in streets climbing the slope behind, its
    halls and a high tower over the harbour. The firth opens toward +Z. Original design."""
    b = B(9641)
    rng = b.rng
    E = 440.0
    WL = 2.0

    def raw(x, z):
        y = 8 + 44 * smooth(-40, -400, z) + 3 * fbm(x, z, 50, 3, 2.0)
        return y + (WL - 7 - y) * smooth(-10, 30, z)                       # the shore at z ~ 10
    ground = faded(raw, -E, E, -E, E, 30)
    field(b, -E, E, -E, E, 64, 64, ground, _paint(grass=(0.7, 0.8, 0.54), steep=0.8, sand=(0.78, 0.74, 0.64), wl=WL),
          jitter=0.12)
    _sea(b, E, 8, WL)
    SW = (0.82, 0.8, 0.76)

    def gy(x, z):
        return ground(x, z) + LIFT
    # --- the quay along the whole shore
    obox(b, Frame(0, 0, 18, 0), -400, 400, -6, 5, -10, 10, WHITE, SW)
    for x in (-300, -150, 0, 150, 300):                                     # stairs down to the water
        for k in range(4):
            obox(b, Frame(x, 0, 30 + k * 2.6, 0), -7, 7, -6, 3.8 - k * 1.3, -1.3, 1.3, WHITE, mul(SW, 0.95))
    # --- the two great sea-walls: thick, walled and towered, curving out to the sea-gate
    mouth = 96.0
    for s in (-1, 1):
        pts = []
        for k in range(13):
            t = k / 12
            a = math.pi / 2 * t
            pts.append((s * (mouth + (400 - mouth) * math.cos(a)), 18 + 360 * math.sin(a)))
        for i, ((xa, za), (xb, zb)) in enumerate(zip(pts[:-1], pts[1:])):
            L = math.hypot(xb - xa, zb - za)
            f = Frame((xa + xb) / 2, 0, (za + zb) / 2, math.atan2(xb - xa, zb - za))
            obox(b, f, -12, 12, -8, 6, -L / 2 - 1, L / 2 + 1, WHITE, mul(SW, 0.96))           # the mole
            obox(b, f, -12, -9, 6, 13, -L / 2 - 0.5, L / 2 + 0.5, WHITE, SW)                   # its seaward wall
            for q in range(int(L / 6)):                                                       # battlements
                w = -L / 2 + 3 + q * 6
                obox(b, f, -12.4, -9.6, 13, 15, w - 1.2, w + 1.2, WHITE, SW)
            if i % 3 == 1:
                ntower(b, xa, za, 6, 7, 22, roof=SLATE, roof_col=SLATES[i % 4])
        # the head of the mole: a round bastion and its light-tower, gold-roofed, the lamp lit
        hx, hz = pts[-1]
        cyl(b, hx, hz, 28, -8, 8, 20, WHITE, SW)
        for k in range(20):
            a = math.tau * (k + 0.5) / 20
            obox(b, Frame(hx + 27 * math.sin(a), 0, hz + 27 * math.cos(a), a), -2, 2, 8, 10.5, -0.8, 0.8, WHITE, SW)
        ty = ntower(b, hx, hz, 8, 13, 78 if s < 0 else 70, roof=None)
        cyl(b, hx, hz, 9, ty, ty + 7, 10, PAINT, (1.0, 0.86, 0.5), top=False)               # the lantern, lit
        cone(b, hx, hz, 13.5, ty + 7, ty + 26, 10, SLATE, mul(GC, 0.9))
    # a boom of great chains slung across the sea-gate between the towers, low on the water
    for k in range(10):
        x0, x1 = -mouth + 2 * mouth * k / 10, -mouth + 2 * mouth * (k + 1) / 10
        sag = 3.5 * math.sin(math.pi * (k + 0.5) / 10)
        beam(b, (x0, WL + 3.5 - 3.5 * math.sin(math.pi * k / 10), 378), (x1, WL + 3.5 - 3.5 * math.sin(math.pi * (k + 1) / 10), 378),
             0.9, PAINT, (0.22, 0.2, 0.2))
    # --- store-houses along the quay, and the shipyards west: slipways, hulls on the stocks, sheds, timber
    for k in range(9):
        x = -30 + 44 * k
        if x > 360:
            break
        gable(b, Frame(x, gy(x, -14), -14, math.pi / 2), 18, 36, 11, 34, WHITE, SLATE, rng.choice(WALLS), rng.choice(SLATES))
    for k in range(6):
        x = -370 + 50 * k
        prism(b, [(x - 10, -70), (x + 10, -70), (x + 10, 18), (x - 10, 18)], -6, 2.6, PAINT, (0.36, 0.28, 0.2))
        if k % 2 == 0:
            for j in range(10):                                            # the ribs of a hull on the stocks
                z = -58 + 7 * j
                wdt = 9 * math.sin(math.pi * (j + 0.5) / 10)
                for sgn in (-1, 1):
                    beam(b, (x, 3, z), (x + sgn * wdt, 14 + 2 * math.sin(math.pi * j / 9), z), 0.8, PAINT, (0.34, 0.25, 0.16))
            beam(b, (x, 3, -62), (x, 4, 16), 1.0, PAINT, (0.32, 0.24, 0.15))
        else:
            nship(b, x, 4, -24, 0.0, 60, masts=3, sail=False)
        gable(b, Frame(x, gy(x, -120), -120, 0), 32, 44, 14, 36, WHITE, SLATE, (0.62, 0.56, 0.48), rng.choice(SLATES))
    for _ in range(18):
        x, z = rng.uniform(-400, -100), rng.uniform(-190, -86)
        for j in range(3):
            beam(b, (x - 9, ground(x, z) + 1.4 + 1.4 * j, z + 1.4 * j), (x + 9, ground(x, z) + 1.4 + 1.4 * j, z + 1.4 * j),
                 0.7, PAINT, (0.4, 0.3, 0.19))
    # --- the fleet: great ships at the quays and riding in the harbour
    for (x, z, yaw, L, m) in ((-80, 44, math.pi / 2, 64, 3), (10, 42, math.pi / 2, 58, 2), (100, 46, math.pi / 2, 60, 3),
                              (200, 44, math.pi / 2, 52, 2), (-200, 120, 0.2, 80, 3), (-60, 170, 0.4, 76, 3),
                              (80, 140, -0.3, 70, 3), (190, 210, -0.2, 56, 2), (-150, 250, 0.1, 54, 2),
                              (30, 280, 0.05, 72, 3), (250, 120, -0.6, 48, 1), (-260, 200, 0.4, 48, 1)):
        nship(b, x, 0, z, yaw, L, masts=m, sail=rng.random() < 0.45)
    # --- Vëantur's house with its own quay, east along the shore
    vx = 330
    obox(b, Frame(vx, gy(vx, -40), -40, 0), -15, 15, -6, 16, -12, 12, WHITE, W, top=False)
    hip(b, Frame(vx, gy(vx, -40), -40, 0), 30, 24, 16, 32, SLATE, mul(GC, 0.85))
    ntower(b, vx + 20, -56, ground(vx + 20, -56), 7, 30, roof=SLATE, roof_col=mul(GC, 0.85))
    # --- the town: streets climbing the slope behind the shore, houses in rows along them
    streets = [[(-100, -40), (400, -40)], [(-60, -110), (400, -110)], [(-120, -190), (400, -190)],
               [(-200, -270), (400, -270)], [(-200, -350), (380, -350)],
               [(20, -30), (30, -400)], [(170, -30), (160, -400)], [(300, -30), (290, -400)], [(-110, -200), (-160, -400)]]
    for st in streets:
        ribbon(b, st, 9, ground, WHITE, mul(PAVE, 0.92), lift=0.6, step=12)
    civic = [(90, -230, 40), (-40, -300, 30), (240, -320, 26)]
    placed = []
    for (ax, az), (bx, bz) in [tuple(s) for s in streets]:
        L = math.hypot(bx - ax, bz - az)
        tx, tz = (bx - ax) / L, (bz - az) / L
        s_ = rng.uniform(4, 10)
        while s_ < L - 6:
            for side in (-1, 1):
                if rng.random() < 0.12:
                    continue
                front, depth = rng.uniform(12, 18), rng.uniform(11, 15)
                off = 4.5 + 1.5 + depth / 2
                x, z = ax + tx * s_ + tz * side * off, az + tz * s_ - tx * side * off
                if abs(x) > E - 20 or z < -E + 20 or z > -28 or (x < -80 and z > -200):
                    continue
                if any(math.hypot(x - cx, z - cz) < cr + 8 for cx, cz, cr in civic) or (x > 300 and z > -70):
                    continue
                if any(math.hypot(x - px, z - pz) < 13 for px, pz in placed):
                    continue
                placed.append((x, z))
                yaw = math.atan2(-tz * side, tx * side)
                city_house(b, x, gy(x, z) - 0.5, z, yaw, rng, front, depth, rng.uniform(8, 14), gold=0.0)
            s_ += rng.uniform(15, 21)
    # its halls and the high tower over the harbour
    domed_hall(b, 90, gy(90, -230), -230, 0.0, 46, 40, 22, COPPER, dome_mat=SLATE)
    hall = Frame(-40, gy(-40, -300), -300, 0)
    obox(b, hall, -24, 24, -6, 20, -15, 15, WHITE, W, top=False)
    hip(b, hall, 48, 30, 20, 32, SLATE, mul(GC, 0.85))
    ntower(b, 240, -320, ground(240, -320), 12, 84, roof=SLATE, roof_col=mul(GC, 0.88))
    for _ in range(60):
        x, z = rng.uniform(-E + 15, E - 15), rng.uniform(-E + 15, -40)
        if any(math.hypot(x - px, z - pz) < 14 for px, pz in placed) or (x < -80 and z > -200):
            continue
        if rng.random() < 0.6:
            tree(b, x, gy(x, z), z, rng.uniform(12, 17), rng.uniform(4.5, 6.5), rng.choice(GREENS + OAKS))
    return b, (2 * E, 2 * E), 110
