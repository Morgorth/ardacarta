"""Beleriand hero pieces for the realms of the First Age (FA 450, the Siege of Angband): the Noldor's fortresses and
towers, the havens of the Falas, Turgon's halls in Nevrast, the cities of the Dwarves in the Blue Mountains, Mîm's
hill, and the houses of the Edain. Listed in make_map_beleriand.py; same conventions as make_map_free.py: real metres,
+Y up, the front (gate, sea, low ground) toward +Z, a base below y=0, at most 4 materials a piece.

Every design is original and drawn from the text only (cited in each docstring and in the catalog notes).
"""
import math

from make_map_free import (B, Elf, Frame, GOLD, GRASSP, LIFT, PAINT, ROCK, STONE, THATCH, TIMBER, TURF, WHITE, circle,
                           cone, cyl, elf_arcade, elf_hall, elf_house, elf_pavilion, elf_tower, faded, fall, fbm, field,
                           gable, ico, mul, obox, path_wall, prism, radial, ring_wall, smooth, swan_ship, tree)

NOLDOR = dict(wall_col=(0.9, 0.89, 0.86), roof_col=(0.2, 0.25, 0.25), terrace_col=(0.74, 0.73, 0.7))
FEANORIAN = dict(wall_col=(0.8, 0.78, 0.74), roof_col=(0.3, 0.14, 0.12), terrace_col=(0.68, 0.66, 0.62))   # red roofs
FALATHRIM = dict(wall_col=(0.9, 0.9, 0.88), roof_col=(0.16, 0.22, 0.28), terrace_col=(0.76, 0.76, 0.74))
SEA = (0.16, 0.34, 0.42)
PINES = [(0.22, 0.36, 0.22), (0.2, 0.32, 0.2), (0.25, 0.4, 0.24)]
OAKS = [(0.34, 0.5, 0.22), (0.3, 0.46, 0.2), (0.38, 0.52, 0.24)]


def _paint(rock=(0.58, 0.56, 0.52), grass=(0.72, 0.82, 0.56), steep=0.72, sand=None, wl=None, rock_mat=PAINT):
    """Ground paint: grass on the flat, rock on the steep. `rock_mat`: ROCK (textured) where the piece has room for a
    fourth material; in PAINT the colour goes in whole, and must be dark (it is linear: 0.56 read near-white)."""
    def paint(x, z, y, n):
        v = 0.9 + 0.14 * fbm(x, z, 30, 3, 4.0)
        if sand and wl is not None and y < wl + 2.5:
            return PAINT, mul(sand, v * 0.55)
        if n.y < steep:
            if rock_mat == ROCK:
                return ROCK, mul(rock, (0.6 + 0.4 * n.y) * v)
            return PAINT, mul(rock, (0.6 + 0.4 * n.y) * v * 0.3)
        return GRASSP, mul(grass, v)
    return paint


def _sea(b, E, z0, wl=2.0):
    """The sea's surface from z0 out to the piece's front edge."""
    b.face([(-E, wl, z0), (E, wl, z0), (E, wl, E), (-E, wl, E)], PAINT, SEA, d=(0, 1, 0))


def _hump(x, z, E):
    """1 in the middle of a plate, falling smoothly to 0 well inside its edges: a piece's own mountain must slope down
    to the map's land, not stand on the plate as a square-cut block."""
    return (1 - smooth(E * 0.5, E * 0.92, abs(x))) * (1 - smooth(E * 0.5, E * 0.92, abs(z)))


def _banner(b, x, y, z, col):
    obox(b, Frame(x, y, z, 0), -0.4, 0.4, 0, 12, -0.4, 0.4, WHITE, (0.5, 0.48, 0.44))
    obox(b, Frame(x + 3.6, y + 7.5, z, 0), -3.2, 3.2, 0, 4.2, -0.2, 0.2, PAINT, col)


# ============================================================ the Noldor
def himring():
    """Silm ch. 14: 'Maedhros ... dwelt on the great hill of Himring ... Himring, the Ever-cold ... its top was wide
    and flat, and bare, and it could be seen from far'. The strongest of the march-fortresses: a broad flat-topped
    bare hill, walled all round its rim with heavy square towers, a great keep and its tall tower in the middle, a
    hall, the gate to the south (+Z) up a ramp, the banners of the sons of Fëanor. Original design."""
    b = B(9301)
    rng = b.rng
    K = Elf(**FEANORIAN)
    E = 230.0

    def raw(x, z):
        r = math.hypot(x, z / 1.05)
        y = 70 * (1 - smooth(95, 205, r)) ** 1.25 + 2 * fbm(x, z, 40, 3, 1.0)
        y = min(y, 66 + 1.5 * fbm(x, z, 20, 2, 3.0))               # the flat top
        ramp = (1 - smooth(10, 22, abs(x))) * smooth(200, 100, z) * smooth(70, 110, z)
        return y + (y * 0.0) - ramp * 6
    ground = faded(raw, -E, E, -E, E, 34)
    field(b, -E, E, -E, E, 44, 44, ground, _paint(rock=(0.54, 0.52, 0.5), grass=(0.66, 0.72, 0.54), steep=0.78),
          jitter=0.2)

    def top(x, z):
        return ground(x, z) + LIFT
    ring = [(-92, -70), (-30, -98), (30, -98), (92, -70), (100, 0), (84, 72), (14, 92), (-14, 92), (-84, 72), (-100, 0)]
    path_wall(b, ring, top, 13, 5.0, WHITE, K.wall_col, closed=True, merlon=1.6)
    for (x, z) in ring:
        y = top(x, z)
        if abs(x) < 20:
            continue                                                  # (the gate between the two front points)
        obox(b, Frame(x, y - 8, z, math.atan2(x, z)), -9, 9, 0, 30, -9, 9, WHITE, mul(K.wall_col, 0.96))
        obox(b, Frame(x, y + 22, z, math.atan2(x, z)), -10, 10, 0, 2.2, -10, 10, WHITE, mul(K.wall_col, 1.04))
    gy = top(0, 92)
    for s_ in (-1, 1):                                                # the gatehouse
        cyl(b, s_ * 16, 94, 9, gy - 8, gy + 30, 10, WHITE, K.wall_col, top=False)
        cone(b, s_ * 16, 94, 10.5, gy + 30, gy + 46, 10, PAINT, K.roof_col)
    obox(b, Frame(0, gy, 96, 0), -7, 7, 0, 10, -2, 4.5, PAINT, (0.12, 0.1, 0.09))
    ky = top(0, -14)
    obox(b, Frame(0, ky - 8, -14, 0), -30, 30, 0, 36, -24, 24, WHITE, mul(K.wall_col, 0.94))
    F_hip = __import__("make_map_free").hip
    F_hip(b, Frame(0, ky + 28, -14, 0), 60, 48, 0, 28, PAINT, K.roof_col, over=1.2)
    elf_tower(b, 0, -48, top(0, -48), 10, 96, K, n=10, spire=38)
    elf_hall(b, Frame(-50, top(-50, 30), 30, 0.2), 20, 34, 12, K, rise=15)
    elf_house(b, Frame(52, top(52, 30), 30, -0.2), 16, 24, 9, K, turret=1)
    for (x, z, y) in ((-16, 94, gy + 46), (16, 94, gy + 46), (0, -48, top(0, -48) + 136)):
        _banner(b, x, y, z, (0.55, 0.1, 0.08))                      # (the sons of Fëanor: red, an eight-rayed star)
    for _ in range(36):                                               # pines on the lower slopes only
        a, r = rng.uniform(0, math.tau), rng.uniform(170, 220)
        x, z = r * math.cos(a), r * math.sin(a)
        if abs(x) < 26 and z > 90:
            continue
        tree(b, x, top(x, z) - LIFT, z, rng.uniform(16, 22), rng.uniform(4, 6), rng.choice(PINES), kind="tall")
    return b, (460, 460), 210


def barad_eithel():
    """Silm ch. 13, 14, 20: Eithel Sirion, the Well of Sirion on the eastern side of Ered Wethrin, where Fingolfin
    (and after him Fingon) had his fortress, Barad Eithel, the Tower of the Well, looking out over Ard-galen. The
    mountainside rising behind (-Z), a shelf with the walled fortress, its tall tower over the cliff; below it the
    spring breaking from the rock and falling into a pool, the young Sirion running out east (+Z). Original design."""
    b = B(9302)
    rng = b.rng
    K = Elf(**NOLDOR)
    E = 230.0
    SH = 52.0                                                        # the shelf's height

    def raw(x, z):
        mount = 110 * smooth(-40, -170, z) * (0.85 + 0.15 * fbm(x, z, 60, 3, 1.0)) * _hump(x, z, E)
        shelf = SH * smooth(34, 10, z) * (1 - smooth(85, 120, abs(x))) * smooth(-E * 0.92, -E * 0.6, z)
        foot = 4 + 2 * fbm(x, z, 40, 2, 2.0)
        y = max(mount, shelf, foot)
        d = abs(x - 6 * math.sin(z / 40))                             # the young river's bed below the cliff
        return y + (1.5 - y) * (1 - smooth(10, 18, d)) * smooth(30, 46, z)
    ground = faded(raw, -E, E, -E, E, 34)
    field(b, -E, E, -E, E, 46, 46, ground, _paint(steep=0.74), jitter=0.2)

    def top(x, z):
        return ground(x, z) + LIFT
    ring = [(-70, -30), (70, -30), (80, 16), (46, 30), (-46, 30), (-80, 16)]
    path_wall(b, ring, lambda x, z: SH + LIFT, 10, 3.6, WHITE, K.wall_col, closed=True, merlon=1.4)
    for (x, z) in ring:
        cyl(b, x, z, 6.5, SH - 6, SH + 20, 10, WHITE, K.wall_col, top=False)
        cone(b, x, z, 8, SH + 20, SH + 34, 10, PAINT, K.roof_col)
    elf_tower(b, 0, 14, SH + LIFT, 11, 120, K, n=12, spire=44)       # the Tower of the Well, over the cliff's edge
    elf_hall(b, Frame(-34, SH + LIFT, -10, 0), 22, 34, 12, K, rise=16)
    elf_house(b, Frame(34, SH + LIFT, -8, 0), 16, 24, 9, K, turret=-1)
    # the Well: water breaking from the cliff below the tower, falling to a pool, the river running out
    fall(b, (0, SH - 8, 36), 3.0, 14, (0, 1))
    b.face([(x, 2.2, z) for x, z in circle(0, 58, 18, 14)], PAINT, (0.3, 0.52, 0.6), d=(0, 1, 0))
    pts = [(6 * math.sin(z / 40), z) for z in range(60, int(E) + 1, 14)]
    b.face([(x - 6, 2.2, z) for x, z in pts] + [(x + 6, 2.2, z) for x, z in pts[::-1]], PAINT, (0.3, 0.52, 0.6), d=(0, 1, 0))
    _banner(b, 0, SH + 164, 14, (0.16, 0.24, 0.5))                   # (Fingolfin's house: blue and silver)
    for _ in range(40):
        x, z = rng.uniform(-E + 10, E - 10), rng.uniform(-200, E - 10)
        if abs(x) < 95 and -40 < z < 80:
            continue
        tree(b, x, top(x, z) - LIFT, z, rng.uniform(15, 21), rng.uniform(4, 6), rng.choice(PINES), kind="tall")
    return b, (460, 460), 240


def barad_nimras():
    """Silm ch. 14: 'Finrod ... raised the great tower of Barad Nimras upon the cape west of Eglarest, to watch the
    sea'. A rocky cape running out into the sea (+Z), the white tower at its end, tall, with a lantern room; a walled
    court and a little hall behind it, steps down to a landing. Original design."""
    b = B(9303)
    rng = b.rng
    K = Elf(**FALATHRIM)
    E = 200.0
    WL = 2.0

    def raw(x, z):
        cape = (1 - smooth(40, 75, abs(x + 4 * math.sin(z / 30)))) * smooth(150, 60, z)
        land = smooth(40, -40, z)
        y = 30 * max(cape, land) + 4 * fbm(x, z, 30, 3, 2.0)
        return y + (WL - 6 - y) * (1 - max(cape, land))
    ground = faded(raw, -E, E, -E, E, 30)
    field(b, -E, E, -E, E, 40, 40, ground, _paint(rock=(0.62, 0.6, 0.56), steep=0.8, sand=(0.78, 0.74, 0.62), wl=WL),
          jitter=0.2)
    _sea(b, E, -E, WL)

    def top(x, z):
        return ground(x, z) + LIFT
    tx, tz = 0, 104
    y = top(tx, tz)
    cyl(b, tx, tz, 15, y - 8, y + 6, 14, WHITE, mul(K.wall_col, 0.94))
    elf_tower(b, tx, tz, y + 6, 8.5, 128, K, n=12, spire=40)
    cyl(b, tx, tz, 6.2, y + 120, y + 128, 10, PAINT, (0.98, 0.86, 0.5))  # the lantern room's glow band
    ring = [(-30, 40), (30, 40), (34, 80), (-34, 80)]
    path_wall(b, ring, top, 5, 2.6, WHITE, K.wall_col, closed=True, merlon=1.1)
    elf_hall(b, Frame(0, top(0, 58), 58, 0), 16, 22, 9, K, rise=11)
    elf_house(b, Frame(-24, top(-24, -12), -12, 0.3), 12, 18, 7, K, turret=1)
    for _ in range(18):
        x, z = rng.uniform(-E + 10, E - 10), rng.uniform(-E + 10, 0)
        tree(b, x, top(x, z) - LIFT, z, rng.uniform(12, 17), rng.uniform(4, 6), rng.choice(OAKS))
    return b, (300, 360), 170


def vinyamar():
    """UT 'Of Tuor and his Coming to Gondolin', Silm ch. 13, 15: Vinyamar, Turgon's house in Nevrast under Mount Taras,
    by the sea; deserted when he went to Gondolin, its halls standing empty ('the ancient halls'). A terrace on the
    mountain's slope (rising behind, -Z) looking out to the sea (+Z): a great hall with a deep porch of pillars, two
    towers, lesser halls about a court, a stair down to the shore; no banners, grass in the court. Original design."""
    b = B(9304)
    rng = b.rng
    K = Elf(**NOLDOR)
    E = 230.0
    T = 40.0                                                         # the terrace

    def raw(x, z):
        mount = 90 * smooth(-60, -180, z) * (0.85 + 0.15 * fbm(x, z, 60, 3, 1.0)) * _hump(x, z, E)
        terr = T * (1 - smooth(110, 140, abs(x))) * smooth(60, 40, z) * smooth(-90, -60, z) if z > -90 else 0
        slope = 30 * smooth(140, 20, z) * _hump(x, z, E)
        y = max(mount + slope, terr)
        return y + 2 * fbm(x, z, 30, 2, 3.0)
    ground = faded(raw, -E, E, -E, E, 34)
    field(b, -E, E, -E, E, 46, 46, ground, _paint(steep=0.75, sand=(0.78, 0.74, 0.62), wl=2.0), jitter=0.2)
    _sea(b, E, 150, 2.0)
    Y = T + LIFT
    obox(b, Frame(0, Y - 30, 0, 0), -118, 118, 0, 30, -80, 50, WHITE, K.terrace_col, top=False)       # the terrace's face
    elf_hall(b, Frame(0, Y, -40, 0), 34, 56, 22, K, rise=30)                                          # the great hall
    elf_arcade(b, Frame(0, 0, -8, 0), -20, 20, 6, Y, 12.0, K, depth=6.0)                              # its pillared porch
    for s_ in (-1, 1):
        elf_tower(b, s_ * 46, -58, Y, 7.5, 64, K, n=10, spire=26)
        elf_hall(b, Frame(s_ * 78, Y, -20, s_ * 0.15), 18, 30, 11, K, rise=14)
        elf_pavilion(b, s_ * 92, 34, Y, 6, 8, K)
    # the stair down the slope toward the shore, on the axis
    k, y = 0, Y
    while y > 4:
        y -= 2.2
        obox(b, Frame(0, 0, 52 + k * 3.2, 0), -6, 6, y - 6, y, 0, 3.2, WHITE, mul(K.terrace_col, 1.04 if k % 2 else 0.98))
        k += 1
    for _ in range(46):
        x, z = rng.uniform(-E + 10, E - 10), rng.uniform(-E + 10, 140)
        if abs(x) < 125 and -90 < z < 56 or abs(x) < 14:
            continue
        tree(b, x, ground(x, z), z, rng.uniform(13, 19), rng.uniform(5, 7), rng.choice(OAKS + PINES[:1]))
    return b, (460, 460), 120


# ============================================================ the havens of the Falas
def _haven(seed, river=False):
    """A haven of the Falathrim (Silm ch. 10, 14: Círdan's walled havens of Brithombar and Eglarest): the sea at +Z;
    a harbour held between two curving moles with towers at their heads; a quay along the shore; the walled town
    behind with towers, halls and Círdan's hall; swan ships. `river`: a river running out through the town (the
    Brithon at Brithombar). Original design."""
    b = B(seed)
    rng = b.rng
    K = Elf(**FALATHRIM)
    E = 230.0
    WL, Q = 2.0, 5.0

    def raw(x, z):
        y = 6 + 14 * smooth(20, -150, z) + 2 * fbm(x, z, 30, 2, 2.0)
        y = y + (WL - 6 - y) * smooth(10, 40, z)                      # the shore at z ~ 20
        if river:
            d = abs(x - 40 - 10 * math.sin(z / 50))
            y = y + (WL - 4 - y) * (1 - smooth(12, 20, d))
        return y
    ground = faded(raw, -E, E, -E, E, 30)
    field(b, -E, E, -E, E, 44, 44, ground, _paint(grass=(0.7, 0.8, 0.54), steep=0.8, sand=(0.8, 0.76, 0.64), wl=WL),
          jitter=0.15)
    _sea(b, E, 6, WL)
    if river:
        pts = [(40 + 10 * math.sin(z / 50), z) for z in range(-int(E), 30, 15)]
        b.face([(x - 10, WL + 0.2, z) for x, z in pts] + [(x + 10, WL + 0.2, z) for x, z in pts[::-1]], PAINT,
               (0.24, 0.42, 0.48), d=(0, 1, 0))
    # the quay along the shore and the moles
    obox(b, Frame(0, 0, 22, 0), -150, 150, -6, Q, -6, 6, WHITE, K.terrace_col)
    for s_ in (-1, 1):
        prev = None
        for k in range(10):
            a = k / 9
            x, z = s_ * (150 - 80 * a ** 1.3), 22 + 140 * math.sin(a * math.pi / 2)
            if prev:
                L = math.hypot(x - prev[0], z - prev[1])
                obox(b, Frame((x + prev[0]) / 2, 0, (z + prev[1]) / 2, math.atan2(x - prev[0], z - prev[1])), -5, 5, -6,
                     Q + 0.8, -L / 2 - 1, L / 2 + 1, WHITE, K.terrace_col)
            prev = (x, z)
        cyl(b, prev[0], prev[1], 9, -6, Q + 1.5, 12, WHITE, K.terrace_col)
        elf_tower(b, prev[0], prev[1], Q + 1.5, 4.6, 40 if s_ < 0 else 32, K, spire=16, base=-2)
    swan_ship(b, -30, 0, 88, 0.1, 44, K, sail=False)
    swan_ship(b, 28, 0, 104, -0.15, 50, K, sail=True)
    swan_ship(b, 70, 0, 66, 0.3, 36, K, sail=False)
    # the town's wall: a half-ring inland from the quay, towers along it, a gate on the axis
    # (following the ground, which rises inland; open where the road and the river pass)
    arc = [(150 * math.sin(math.pi / 2 + math.pi * k / 24), 22 + 150 * math.cos(math.pi / 2 + math.pi * k / 24)) for k in range(25)]
    skip = {12} | ({10} if river else set())
    path_wall(b, arc, lambda x, z: ground(x, z) + LIFT, 11, 3.4, WHITE, K.wall_col, merlon=1.4, skip=skip)
    for k in range(9):
        a = math.pi / 2 + math.pi * k / 8
        x, z = 150 * math.sin(a), 22 + 150 * math.cos(a)
        cyl(b, x, z, 6, ground(x, z) - 8, ground(x, z) + 20, 10, WHITE, K.wall_col, top=False)
        cone(b, x, z, 7.4, ground(x, z) + 20, ground(x, z) + 33, 10, PAINT, K.roof_col)
    # Círdan's hall at the head of the town, halls and houses about it
    elf_hall(b, Frame(0, ground(0, -70) + LIFT, -70, 0), 26, 40, 15, K, rise=22)
    elf_tower(b, -38, -96, ground(-38, -96) + LIFT, 6.8, 62, K, spire=26)
    for k in range(14):
        a, r = rng.uniform(-1.3, 1.3) + math.pi, rng.uniform(40, 125)
        x, z = r * math.sin(a), 22 + r * math.cos(a)
        if abs(x) < 26 and z > -100 or (river and abs(x - 40 - 10 * math.sin(z / 50)) < 18):
            continue
        elf_house(b, Frame(x, ground(x, z) + LIFT, z, rng.uniform(-0.4, 0.4)), rng.uniform(11, 14), rng.uniform(16, 22),
                  rng.uniform(8, 10), K, turret=rng.choice((-1, 0, 1)))
    if river:                                                         # a bridge over the river inside the walls
        for k in range(7):
            z = -50
            x = 26 + k * 4.5
            obox(b, Frame(x, WL + 4 + 2 * math.sin(math.pi * k / 6), z, 0), -2.4, 2.4, -1.4, 0.8, -5, 5, WHITE,
                 K.terrace_col)
    for _ in range(40):
        x, z = rng.uniform(-E + 10, E - 10), rng.uniform(-E + 10, 0)
        if math.hypot(x, z - 22) < 160:
            continue
        tree(b, x, ground(x, z), z, rng.uniform(13, 18), rng.uniform(5, 7), rng.choice(OAKS))
    return b, (460, 460), 80


def eglarest():
    return _haven(9305)


def brithombar():
    return _haven(9306, river=True)


# ============================================================ the Dwarves of the Blue Mountains
def _dwarf_city(seed, high=False):
    """A city of the Dwarves in the Ered Luin (Silm ch. 10: Nogrod and Belegost, 'great mansions' delved in the
    mountains' eastern side): the mountainside rising behind (-Z), a sheer carved face, a great square gate between
    colossal pillars, a broad stair (or, `high`, a long ramp up to a gate high on the face across a bridge), terraces
    with stone houses and forges, a road out toward Beleriand (+Z). Stone and rock, no trees on the face. Original
    design."""
    b = B(seed)
    rng = b.rng
    E = 230.0
    FY = 74.0 if high else 34.0                                     # the gate's sill

    def raw(x, z):
        mount = (60 + 120 * smooth(-30, -170, z) * (0.85 + 0.15 * fbm(x, z, 60, 3, 1.0))) * _hump(x, z, E)
        face = mount * smooth(0, -40, z)
        shelf = FY * smooth(50, 10, z) * (1 - smooth(100, 150, abs(x)))      # (the gate's terrace, not the plate's width)
        y = max(face, shelf, 6 + 3 * fbm(x, z, 30, 2, 2.0) + 18 * smooth(160, 20, z) * _hump(x, z, E))
        if high:
            ra = abs(x + 50) < 14 and z > 10                       # the ravine before the gate
            y = y if not ra else min(y, 4.0)
        return y
    ground = faded(raw, -E, E, -E, E, 34)

    def paint(x, z, y, n):
        v = 0.9 + 0.12 * fbm(x, z, 30, 3, 3.0)
        if n.y < 0.7:
            return ROCK, mul((0.5, 0.48, 0.46), 0.7 + 0.3 * n.y)
        return TURF, mul((0.52, 0.58, 0.44), v)
    field(b, -E, E, -E, E, 46, 46, ground, paint, jitter=0.2)
    SC = (0.6, 0.58, 0.55)
    # the carved face: a flat wall of dressed stone, the gate in it, pillars either side
    obox(b, Frame(0, FY - 10, -4, 0), -60, 60, 0, 90, -10, 4, STONE, mul(SC, 0.96))
    b.face([(-16, FY, 4.2), (16, FY, 4.2), (16, FY + 38, 4.2), (0, FY + 48, 4.2), (-16, FY + 38, 4.2)], PAINT,
           (0.05, 0.045, 0.04), d=(0, 0, 1))                     # the gate's dark mouth
    for s_ in (-1, 1):
        obox(b, Frame(s_ * 28, FY - 2, 6, 0), -6, 6, 0, 66, -6, 6, STONE, mul(SC, 1.08))       # the colossal pillars
        obox(b, Frame(s_ * 28, FY + 64, 6, 0), -8, 8, 0, 6, -8, 8, STONE, mul(SC, 1.12))
        obox(b, Frame(s_ * 50, FY - 2, 2, 0), -5, 5, 0, 52, -4, 4, STONE, mul(SC, 1.0))
    obox(b, Frame(0, FY + 70, 2, 0), -60, 60, 0, 6, -6, 6, STONE, mul(SC, 1.1))                  # the lintel course
    if not high:
        for k in range(10):                                          # the broad stair down from the gate
            obox(b, Frame(0, 0, 12 + k * 4, 0), -26, 26, -6, FY - 3.2 * (k + 1), 0, 4, STONE, mul(SC, 1.04 if k % 2 else 0.98))
    else:
        for k in range(16):                                          # the ramp along the face, then the bridge
            x = 40 - k * 6
            obox(b, Frame(x, 0, 18, 0), -3.5, 3.5, -6, 8 + (FY - 8) * k / 15, -8, 8, STONE, mul(SC, 1.0))
        for k in range(8):
            obox(b, Frame(-50, FY - 2 + 2 * math.sin(math.pi * k / 7), 10 + k * 4, 0), -9, 9, -2, 0.8, 0, 4.2, STONE,
                 mul(SC, 1.06))
    # terraces before the gate: stone houses with flat roofs, forges with chimneys
    for k in range(16):
        x, z = rng.uniform(-150, 150), rng.uniform(40, 170)
        if abs(x) < 34 or (high and abs(x + 50) < 20):
            continue
        y = ground(x, z)
        w, d, h = rng.uniform(10, 18), rng.uniform(10, 18), rng.uniform(6, 10)
        obox(b, Frame(x, y - 4, z, rng.uniform(-0.2, 0.2)), -w / 2, w / 2, 0, h + 4, -d / 2, d / 2, STONE,
             mul(SC, rng.uniform(0.9, 1.05)))
        if rng.random() < 0.4:
            obox(b, Frame(x + w * 0.3, y + h, z, 0), -1.6, 1.6, 0, 7, -1.6, 1.6, STONE, (0.3, 0.28, 0.26))
    # the road out toward Beleriand
    b.face([(-8, ground(0, 60) + 0.6, 60), (8, ground(0, 60) + 0.6, 60), (8, ground(0, 220) + 0.6, 220),
            (-8, ground(0, 220) + 0.6, 220)], PAINT, (0.55, 0.5, 0.42), d=(0, 1, 0))
    return b, (460, 460), 180


def belegost():
    return _dwarf_city(9307)


def nogrod():
    return _dwarf_city(9308, high=True)


def bar_en_danwedh():
    """Silm ch. 21 'Of Túrin Turambar': Amon Rûdh, 'the Bald Hill', a steep hill standing alone, its top 'bare, save
    for the seregon, that grew all over the stones', red as blood in its flowering; near the top the hidden door of
    Mîm's halls, Bar-en-Danwedh. The hill rising steep, its crown of grey stones and the red seregon, a dark door and a
    narrow path up, thorns and stunted trees at its foot. Original design."""
    b = B(9309)
    rng = b.rng
    E = 200.0

    def raw(x, z):
        r = math.hypot(x, z)
        y = 150 * (1 - smooth(20, 170, r)) ** 1.6 + 6 * fbm(x, z, 30, 3, 2.0)
        return min(y, 140 + 3 * fbm(x, z, 12, 2, 3.0))
    ground = faded(raw, -E, E, -E, E, 30)

    def paint(x, z, y, n):
        v = 0.9 + 0.14 * fbm(x, z, 30, 3, 4.0)
        if y > 120:                                                 # the crown: grey stone and the red seregon
            return (PAINT, mul((0.62, 0.12, 0.1), v)) if fbm(x, z, 8, 2, 6.0) > 0.05 else (ROCK, mul((0.6, 0.58, 0.54), v))
        if n.y < 0.72:
            return ROCK, mul((0.56, 0.54, 0.5), 0.7 + 0.3 * n.y)
        return TURF, mul((0.58, 0.62, 0.42), v)
    field(b, -E, E, -E, E, 48, 48, ground, paint, jitter=0.2)
    # the door near the top on the south face (+Z), a little porch of stone, the path winding up to it
    dz = 52.0
    dy = ground(0, dz)
    obox(b, Frame(0, dy - 2, dz, 0), -5, 5, 0, 9, -2, 2, ROCK, (0.5, 0.48, 0.44))
    b.face([(-3, dy, dz + 2.1), (3, dy, dz + 2.1), (3, dy + 6, dz + 2.1), (-3, dy + 6, dz + 2.1)], PAINT, (0.05, 0.04, 0.035),
           d=(0, 0, 1))
    for k in range(26):
        a = 0.3 + k * 0.24
        r = 60 + k * 4.4
        x, z = r * math.sin(a), r * math.cos(a)
        b.face([(x - 2.5, ground(x, z) + 0.5, z - 2.5), (x + 2.5, ground(x, z) + 0.5, z - 2.5),
                (x + 2.5, ground(x, z) + 0.5, z + 2.5), (x - 2.5, ground(x, z) + 0.5, z + 2.5)], PAINT, (0.6, 0.55, 0.45),
               d=(0, 1, 0))
    for _ in range(40):                                              # thorns and stunted trees at the foot
        a, r = rng.uniform(0, math.tau), rng.uniform(150, 195)
        x, z = r * math.cos(a), r * math.sin(a)
        tree(b, x, ground(x, z), z, rng.uniform(7, 11), rng.uniform(3, 5), rng.choice([(0.3, 0.38, 0.22), (0.36, 0.4, 0.24)]))
    return b, (400, 400), 150


# ============================================================ the Edain
TIMBER_C, THATCH_C = (0.62, 0.46, 0.32), (0.84, 0.74, 0.5)


def _palisade(b, r, ground, gaps=((0.0, 10),)):
    ring_wall(b, 0, 0, r, -math.pi, math.pi, -2, 7, 1.4, TIMBER, (0.48, 0.36, 0.25), seg=6, gaps=list(gaps), merlon=0.9)


def _longhouse(b, x, z, yaw, w, d, h, ground):
    gable(b, Frame(x, ground(x, z), z, yaw), w, d, h, 50, TIMBER, THATCH, TIMBER_C, THATCH_C, over=1.2)


def house_of_hador():
    """Silm ch. 17, 18, 20; UT 'Narn i Hîn Húrin': Dor-lómin, given by Fingolfin to Hador Lórindol, and the house of
    his line (Galdor, then Húrin): the Edain dwelt in halls of timber. A long high hall on a low rise, its gable carved
    and facing the gate (+Z); a lesser hall, barns and byres about a yard within a palisade; fields and a few oaks
    outside. Original design."""
    b = B(9310)
    rng = b.rng
    E = 190.0

    def ground(x, z):
        return 6 * (1 - smooth(40, 150, math.hypot(x, z))) + 1.2 * fbm(x, z, 40, 2, 1.0)

    def paint(x, z, y, n):
        v = 0.9 + 0.12 * fbm(x, z, 30, 3, 2.0)
        return TURF, mul((0.6, 0.72, 0.46), v)
    radial(b, 0, 0, E, 10, 40, ground, paint)
    _palisade(b, 104, ground, gaps=((0.0, 9),))
    _longhouse(b, 0, -18, 0, 26, 70, 11, ground)                       # Hador's hall
    obox(b, Frame(0, ground(0, 18) + 11, 18, 0), -1, 1, 0, 9, -0.6, 0.6, TIMBER, (0.5, 0.36, 0.22))   # the carved gable post
    _longhouse(b, -54, 20, 0.35, 16, 34, 8, ground)
    for (x, z, yaw) in ((52, 30, -0.3), (56, -40, 0.1), (-58, -50, -0.2), (24, 70, 1.4)):
        _longhouse(b, x, z, yaw, 12, 22, 6, ground)
    for _ in range(26):
        a, r = rng.uniform(0, math.tau), rng.uniform(125, 185)
        x, z = r * math.cos(a), r * math.sin(a)
        if rng.random() < 0.5:
            tree(b, x, ground(x, z), z, rng.uniform(14, 20), rng.uniform(6, 8), rng.choice(OAKS))
    return b, (380, 380), 40


def haladin():
    """Silm ch. 17 'Of the Coming of Men into the West': the Haladin, the people of Haleth, dwelt in the forest of
    Brethil 'and they lived after their own fashion'; their homes later stood behind a stockade on Amon Obel. A
    clearing in the oak-wood: a stockade of tall stakes, round-ended houses and a moot-hall, trees close about.
    Original design."""
    b = B(9311)
    rng = b.rng
    E = 190.0

    def ground(x, z):
        return 1.5 * fbm(x, z, 40, 3, 1.0)

    def paint(x, z, y, n):
        v = 0.9 + 0.12 * fbm(x, z, 30, 3, 2.0)
        return TURF, mul((0.5, 0.6, 0.38) if math.hypot(x, z) > 100 else (0.58, 0.68, 0.42), v)
    radial(b, 0, 0, E, 10, 40, ground, paint)
    ring_wall(b, 0, 0, 84, -math.pi, math.pi, -2, 10, 1.6, TIMBER, (0.42, 0.32, 0.22), seg=5, gaps=[(0.0, 8)], merlon=0.8)
    _longhouse(b, 0, -10, 0, 18, 40, 9, ground)                        # the moot-hall
    for k in range(9):
        a = math.tau * k / 9 + 0.3
        x, z = 52 * math.sin(a), 52 * math.cos(a)
        if z > 40 and abs(x) < 16:
            continue
        cyl(b, x, z, 7, ground(x, z) - 2, ground(x, z) + 5, 9, TIMBER, TIMBER_C, top=False)    # round-ended houses
        cone(b, x, z, 8.5, ground(x, z) + 5, ground(x, z) + 13, 9, THATCH, THATCH_C)
    for _ in range(140):                                             # Brethil's oaks close about the clearing
        a, r = rng.uniform(0, math.tau), rng.uniform(96, 186)
        x, z = r * math.cos(a), r * math.sin(a)
        tree(b, x, ground(x, z), z, rng.uniform(18, 26), rng.uniform(7, 10), rng.choice(OAKS))
    return b, (380, 380), 30


def ladros():
    """Silm ch. 17: Ladros, the north-east of Dorthonion, granted by Angrod and Aegnor to Bëor's house; the Edain
    there 'tilled the land'. A hill-village on a pine-clad slope (rising behind, -Z): timber houses on little
    terraces, the hall of the house of Bëor above, fields below, pines all about. Original design."""
    b = B(9312)
    rng = b.rng
    E = 190.0

    def ground(x, z):
        return 30 * smooth(120, -160, z) + 2 * fbm(x, z, 40, 3, 1.0)

    def paint(x, z, y, n):
        v = 0.9 + 0.12 * fbm(x, z, 30, 3, 2.0)
        return TURF, mul((0.52, 0.62, 0.42), v)
    radial(b, 0, 0, E, 10, 40, ground, paint)
    _longhouse(b, 0, -60, 0, 20, 48, 10, ground)                       # the hall of Bëor's house
    for k in range(12):
        x, z = rng.uniform(-110, 110), rng.uniform(-30, 70)
        _longhouse(b, x, z, rng.uniform(-0.3, 0.3) + (math.pi / 2 if rng.random() < 0.3 else 0), 11, 20, 6, ground)
    for _ in range(150):
        a, r = rng.uniform(0, math.tau), rng.uniform(110, 186)
        x, z = r * math.cos(a), r * math.sin(a)
        if z > 80 and abs(x) < 120:
            continue
        tree(b, x, ground(x, z), z, rng.uniform(18, 26), rng.uniform(4, 6), rng.choice(PINES), kind="tall")
    return b, (380, 380), 60


# ============================================================ landmarks
WATER = (0.28, 0.48, 0.55)


def eithel_ivrin():
    """Silm ch. 14, 21: 'the Eithel Ivrin ... from the southern face of Ered Wethrin the Narog rose, falling into the
    pool of Ivrin, a great basin of clear water'; Túrin was healed there by its waters. The mountain's face behind
    (-Z), a rocky lip from which the falls drop in a white sheet into the pool (the map's own lake, +Z), boulders and
    birches on the shore, spray where it lands. Original design."""
    b = B(9320)
    rng = b.rng
    E = 200.0
    WL = 2.0

    def raw(x, z):
        cliff = 95 * smooth(10, -40, z) * (1 - smooth(55, 135, abs(x))) * (1 - smooth(-110, -175, z))
        shore = 10 * smooth(40, 0, z) * (1 - smooth(120, 180, abs(x)))
        y = max(cliff, shore) + 3 * fbm(x, z, 25, 3, 2.0)
        return y + (WL - 6 - y) * smooth(30, 60, z) * (1 - smooth(110, 170, abs(x)))
    ground = faded(raw, -E, E, -E, E, 30)
    field(b, -E, E, -E, E, 44, 44, ground, _paint(rock=(0.56, 0.55, 0.52), steep=0.7, rock_mat=ROCK), jitter=0.2)
    b.face([(-150, WL, 40), (150, WL, 40), (150, WL, E), (-150, WL, E)], PAINT, WATER, d=(0, 1, 0))   # (the map's lake shows)
    # the falls: a broad sheet from the lip, a second smaller beside it, spray below
    fall(b, (0, ground(0, -6) - 2, -2), WL, 40, (0, 1))
    fall(b, (-34, ground(-34, -8) - 2, -4), WL, 16, (0.2, 1))
    for _ in range(26):                                                  # boulders on the shore
        x, z = rng.uniform(-130, 130), rng.uniform(20, 46)
        if abs(x) < 36:
            continue
        ico(b, (x, ground(x, z) + 1, z), rng.uniform(3, 7), ROCK, (0.6, 0.58, 0.55), squash=(1, 0.7, 1))
    for _ in range(40):                                                  # birches and pines on the slopes
        x, z = rng.uniform(-E + 10, E - 10), rng.uniform(-E + 10, 30)
        if abs(x) < 60 and z > -40:
            continue
        tree(b, x, ground(x, z), z, rng.uniform(12, 17), rng.uniform(3.5, 5),
             rng.choice([(0.6, 0.66, 0.3), (0.52, 0.6, 0.28)] + PINES[:1]), kind=rng.choice(["tall", "round"]))
    return b, (400, 400), 120


def _ford(seed, stones=True, road=True):
    """A stony ford (Silm ch. 14, 22: Sarn Athrad, 'the Ford of Stones', where the Dwarf-road crossed the Gelion; the
    Brithiach, the ford of Sirion): the river runs along Z (+Z downstream), broad and shallow; a causeway of great
    flat stones across it, foam where the water breaks over them; the road on both banks, paved at the ford's ends,
    standing stones to mark it. The piece's own water gives way to the map's river. Original design."""
    b = B(seed)
    rng = b.rng
    E = 180.0
    WL = 2.0

    def raw(x, z):
        bank = 5 + 2 * fbm(x, z, 30, 3, 1.0) + 6 * smooth(60, 160, abs(x))
        return bank + (WL - 3 - bank) * (1 - smooth(26, 40, abs(x - 6 * math.sin(z / 50))))
    ground = faded(raw, -E, E, -E, E, 30)
    field(b, -E, E, -E, E, 40, 40, ground, _paint(sand=(0.66, 0.62, 0.52), wl=WL, rock_mat=ROCK), jitter=0.15)
    b.face([(-34, WL, -E), (34, WL, -E), (34, WL, E), (-34, WL, E)], PAINT, WATER, d=(0, 1, 0))
    # the ford: great flat stones in two rows across the river
    for row in (-5, 5):
        x = -40.0
        while x < 40:
            w = rng.uniform(4.5, 7)
            obox(b, Frame(x + w / 2, WL - 2, row + rng.uniform(-1, 1), rng.uniform(-0.15, 0.15)), -w / 2, w / 2, 0, 5.5,
                 -4, 4, ROCK, (0.62, 0.6, 0.56))                # (well above the water: the map's river lies over it)
            x += w + rng.uniform(0.6, 1.6)
    for k in range(14):                                                   # the water breaking over them
        b.face([(xx, WL + 0.15, zz) for xx, zz in circle(rng.uniform(-30, 30), rng.uniform(10, 16), rng.uniform(2, 4), 6)],
               PAINT, (0.92, 0.95, 0.96), d=(0, 1, 0))
    if road:
        for s_ in (-1, 1):
            x0, x1 = s_ * 40, s_ * E
            b.face([(x0, ground(x0, -7) + 0.5, -7), (x1, ground(x1, -7) + 0.5, -7), (x1, ground(x1, 7) + 0.5, 7),
                    (x0, ground(x0, 7) + 0.5, 7)], PAINT, (0.6, 0.55, 0.45), d=(0, 1, 0))
    if stones:
        for s_ in (-1, 1):                                                # standing stones at each end
            for dz in (-12, 12):
                x = s_ * 48
                obox(b, Frame(x, ground(x, dz) - 2, dz, 0.2), -2, 2, 0, 12, -1.4, 1.4, ROCK, (0.58, 0.56, 0.52))
    for _ in range(36):
        x, z = rng.uniform(-E + 10, E - 10), rng.uniform(-E + 10, E - 10)
        if abs(x) < 60 or abs(z) < 20:
            continue
        tree(b, x, ground(x, z), z, rng.uniform(13, 18), rng.uniform(5, 7), rng.choice(OAKS))
    return b, (360, 360), 30


def sarn_athrad():
    return _ford(9321)


def brithiach():
    return _ford(9322, stones=False)


def falls_of_sirion():
    """Silm ch. 14: 'Sirion ... falling in a great fall ... and then plunging down great tunnels' (it went under the
    earth for three leagues). The river runs +Z; a rock step across it, the falls pouring over in two sheets, a foaming
    pool below where the river sinks into a dark cleft. Original design."""
    b = B(9323)
    rng = b.rng
    E = 190.0
    WL = 2.0
    STEP = 34.0

    def raw(x, z):
        bank = 8 + 2 * fbm(x, z, 30, 3, 1.0) + 8 * smooth(60, 160, abs(x))
        # the land above the falls: a step across the river's valley only, rounding off toward the plate's sides
        step = STEP * smooth(10, -20, z) * (1 - smooth(70, 150, abs(x))) * (1 - smooth(-120, -175, z))
        y = bank + step
        bed = (WL - 3 + STEP * smooth(10, -20, z) * (1 - smooth(-120, -175, z))) - y
        return y + bed * (1 - smooth(22, 34, abs(x)))
    ground = faded(raw, -E, E, -E, E, 30)
    field(b, -E, E, -E, E, 44, 44, ground, _paint(rock=(0.54, 0.53, 0.5), steep=0.72, rock_mat=ROCK), jitter=0.2)
    b.face([(-24, WL + STEP, -112), (24, WL + STEP, -112), (24, WL + STEP, -14), (-24, WL + STEP, -14)], PAINT, WATER,
           d=(0, 1, 0))
    b.face([(-30, WL, 8), (30, WL, 8), (30, WL, E), (-30, WL, E)], PAINT, WATER, d=(0, 1, 0))
    fall(b, (-9, WL + STEP, -12), WL, 16, (0, 1))
    fall(b, (11, WL + STEP, -12), WL, 12, (0, 1))
    b.face([(x, WL + 0.2, z) for x, z in circle(0, 20, 26, 14)], PAINT, (0.92, 0.95, 0.96), d=(0, 1, 0))   # the foam
    for _ in range(30):
        x, z = rng.uniform(-E + 10, E - 10), rng.uniform(-E + 10, E - 10)
        if abs(x) < 50:
            continue
        tree(b, x, ground(x, z), z, rng.uniform(13, 19), rng.uniform(5, 7), rng.choice(OAKS))
    return b, (380, 380), 60


def gates_of_sirion():
    """Silm ch. 14: the Gates of Sirion, where the river came forth again from the hills after its three leagues under
    the earth, 'out of the rocky hills'. A hill's face (behind, -Z), a great dark arch at its foot, the river issuing
    from it running +Z, rapids below. Original design."""
    b = B(9324)
    rng = b.rng
    E = 190.0
    WL = 2.0

    def raw(x, z):
        hill = 85 * smooth(0, -70, z) * (1 - smooth(45, 125, abs(x))) * (1 - smooth(-110, -170, z))
        bank = 7 + 2 * fbm(x, z, 30, 3, 1.0)
        y = max(hill, bank)
        return y + (WL - 3 - y) * (1 - smooth(20, 32, abs(x))) * smooth(-20, 0, z)
    ground = faded(raw, -E, E, -E, E, 30)
    field(b, -E, E, -E, E, 44, 44, ground, _paint(rock=(0.52, 0.5, 0.48), steep=0.7, rock_mat=ROCK), jitter=0.2)
    b.face([(-26, WL, -6), (26, WL, -6), (26, WL, E), (-26, WL, E)], PAINT, WATER, d=(0, 1, 0))
    arch = [(22 * math.cos(math.pi - math.pi * k / 14), 4 + 22 * math.sin(math.pi - math.pi * k / 14)) for k in range(15)]
    b.face([(-22, WL, -8)] + [(x, WL + y, -8) for x, y in arch] + [(22, WL, -8)], PAINT, (0.04, 0.04, 0.05), d=(0, 0, 1))
    for k in range(10):                                                   # rapids
        b.face([(xx, WL + 0.15, zz) for xx, zz in circle(rng.uniform(-18, 18), rng.uniform(4, 60), rng.uniform(2, 4), 6)],
               PAINT, (0.9, 0.94, 0.95), d=(0, 1, 0))
    for _ in range(34):
        x, z = rng.uniform(-E + 10, E - 10), rng.uniform(-E + 10, E - 10)
        if abs(x) < 46 and z > -30:
            continue
        tree(b, x, ground(x, z), z, rng.uniform(13, 19), rng.uniform(5, 7), rng.choice(OAKS))
    return b, (380, 380), 90


def haudh_en_arwen():
    """Silm ch. 17: Haleth was laid in a green mound in the forest of Brethil, 'Tûr Haretha, the Ladybarrow,
    Haudh-en-Arwen'. A great round barrow, grass-grown, a ring of grey standing stones about its foot, oaks close
    around the clearing. Original design."""
    b = B(9325)
    rng = b.rng
    E = 170.0

    def raw(x, z):
        r = math.hypot(x, z)
        return 34 * (1 - smooth(10, 62, r)) ** 1.4 + 1.2 * fbm(x, z, 30, 2, 1.0)
    ground = faded(raw, -E, E, -E, E, 30)

    def paint(x, z, y, n):
        v = 0.9 + 0.12 * fbm(x, z, 30, 3, 2.0)
        return TURF, mul((0.5, 0.66, 0.36) if math.hypot(x, z) < 64 else (0.46, 0.56, 0.34), v)
    field(b, -E, E, -E, E, 40, 40, ground, paint, jitter=0.15)
    for k in range(14):
        a = math.tau * k / 14
        x, z = 76 * math.cos(a), 76 * math.sin(a)
        obox(b, Frame(x, ground(x, z) - 2, z, a), -2.2, 2.2, 0, rng.uniform(9, 14), -1.4, 1.4, ROCK, (0.62, 0.6, 0.56))
    for _ in range(110):
        a, r = rng.uniform(0, math.tau), rng.uniform(96, 165)
        x, z = r * math.cos(a), r * math.sin(a)
        tree(b, x, ground(x, z), z, rng.uniform(18, 26), rng.uniform(7, 10), rng.choice(OAKS))
    return b, (340, 340), 40


def amon_ethir():
    """Silm ch. 21: 'Amon Ethir, the Hill of Spies, that Finrod had raised with great labour before the doors of
    Nargothrond, a league to the east'. A steep built hill, its sides cut in terraces, a stair up the front, a
    flat crown with a low wall and a watch-post. Original design."""
    b = B(9326)
    rng = b.rng
    E = 180.0

    def raw(x, z):
        r = math.hypot(x, z)
        y = 70 * (1 - smooth(18, 110, r))
        y = math.floor(y / 14) * 14 + (y % 14) * 0.25                      # terraced sides
        return min(y, 70.0) + 1.2 * fbm(x, z, 30, 2, 1.0) * smooth(100, 130, r)
    ground = faded(raw, -E, E, -E, E, 30)
    field(b, -E, E, -E, E, 46, 46, ground, _paint(rock=(0.62, 0.6, 0.55), steep=0.6), jitter=0.0)
    K = Elf(**NOLDOR)
    top = 70 + LIFT
    ring = [(14 * math.cos(math.tau * k / 10), 14 * math.sin(math.tau * k / 10)) for k in range(10)]
    path_wall(b, ring, lambda x, z: top, 2.4, 1.4, WHITE, K.wall_col, closed=True, merlon=0.9)
    elf_pavilion(b, 0, 0, top, 5.5, 7, K)
    k, y = 0, top
    while y > 3:                                                           # the stair up the front
        y -= 2.0
        z = 16 + k * 3.0
        obox(b, Frame(0, 0, z, 0), -3.5, 3.5, y - 4, y, 0, 3.0, WHITE, mul(K.terrace_col, 1.04 if k % 2 else 0.98))
        k += 1
    for _ in range(40):
        a, r = rng.uniform(0, math.tau), rng.uniform(120, 170)
        x, z = r * math.cos(a), r * math.sin(a)
        tree(b, x, ground(x, z), z, rng.uniform(14, 20), rng.uniform(5, 8), rng.choice(OAKS))
    return b, (360, 360), 90


# ============================================================ the Siege of Angband
def _siege_camp(seed):
    """Silm ch. 13 'Of the Return of the Noldor': after the Dagor Aglareb 'the Noldor ... set a leaguer about Angband
    ... and their horsemen rode upon Ard-galen'; the Siege lasted four hundred years. A camp of the host on the plain,
    facing north toward Thangorodrim (+Z): a ditch and an earth rampart crowned with a palisade, a gate to the north
    with a timber watch-tower, rows of pale tents and pavilions, the captain's great pavilion with the banners of the
    Noldor, horse lines along the south side. Original design."""
    b = B(seed)
    rng = b.rng
    K = Elf(**NOLDOR, trim=PAINT)                                         # (four materials: no gold here)
    E = 200.0
    R = 120.0

    def raw(x, z):
        r = math.hypot(x / 1.25, z)
        bank = 5 * (1 - smooth(4, 12, abs(r - R))) - 4 * (1 - smooth(3, 8, abs(r - R - 14)))   # rampart and ditch
        return 1 + bank + 1.2 * fbm(x, z, 40, 2, 1.0)
    ground = faded(raw, -E, E, -E, E, 30)

    def paint(x, z, y, n):
        v = 0.9 + 0.12 * fbm(x, z, 30, 3, 2.0)
        r = math.hypot(x / 1.25, z)
        if r < R - 10 and fbm(x, z, 14, 2, 5.0) > 0.15:
            return PAINT, mul((0.36, 0.33, 0.24), v)                      # trodden earth between the tents
        return GRASSP, mul((0.66, 0.74, 0.5), v)
    field(b, -E, E, -E, E, 44, 44, ground, paint, jitter=0.15)
    # the palisade on the rampart, open at the north gate
    ring = [(R * 1.25 * math.sin(math.tau * k / 40), R * math.cos(math.tau * k / 40)) for k in range(41)]
    path_wall(b, ring, lambda x, z: ground(x, z) + LIFT, 6, 1.2, TIMBER, (0.46, 0.36, 0.25), merlon=0.7, skip={0, 39})
    # the gate's watch-tower, of timber, on the north side
    for s_ in (-1, 1):
        x = s_ * 12
        obox(b, Frame(x, ground(x, R), R, 0), -4, 4, -3, 20, -4, 4, TIMBER, (0.5, 0.38, 0.26))
        cone(b, x, R, 6, ground(x, R) + 20, ground(x, R) + 28, 6, PAINT, (0.2, 0.25, 0.32))
    # rows of tents, ridged, pale cloth
    CLOTH = [(0.86, 0.86, 0.82), (0.8, 0.82, 0.84), (0.84, 0.8, 0.72)]
    for row in range(-3, 4):
        z = row * 26
        for k in range(-5, 6):
            x = k * 22 + (11 if row % 2 else 0)
            if math.hypot(x / 1.25, z) > R - 22 or math.hypot(x, z) < 34:
                continue
            gable(b, Frame(x + rng.uniform(-2, 2), ground(x, z), z, 0), 10, 14, 0.5, 58, PAINT, PAINT,
                  rng.choice(CLOTH), rng.choice(CLOTH), over=0.3, base=-1)
    # the captain's great pavilion in the midst, the banners of the house of Fingolfin before it
    elf_pavilion(b, 0, 0, ground(0, 0) + 0.5, 16, 14, K)
    for x in (-22, 0, 22):
        _banner(b, x, ground(x, 26) + 1, 26, (0.16, 0.24, 0.5))
    # the horse lines: long low shelters along the south side
    for x in (-60, 0, 60):
        gable(b, Frame(x, ground(x, -92), -92, 0), 40, 8, 3, 30, TIMBER, PAINT, (0.5, 0.38, 0.26), (0.36, 0.3, 0.2),
              over=0.5, base=-1)
    return b, (400, 400), 40


def leaguer_centre():
    return _siege_camp(9330)
