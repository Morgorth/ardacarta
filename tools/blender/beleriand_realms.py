"""Beleriand hero pieces for the realms of the First Age (FA 450, the Siege of Angband): the Noldor's fortresses and
towers, the havens of the Falas, Turgon's halls in Nevrast, the cities of the Dwarves in the Blue Mountains, Mîm's
hill, and the houses of the Edain. Listed in make_map_beleriand.py; same conventions as make_map_free.py: real metres,
+Y up, the front (gate, sea, low ground) toward +Z, a base below y=0, at most 4 materials a piece.

Every design is original and drawn from the text only (cited in each docstring and in the catalog notes).
"""
import math

from make_map_free import (B, Elf, Frame, GOLD, GRASSP, LIFT, PAINT, ROCK, STONE, THATCH, TIMBER, TURF, WHITE, circle,
                           beam, cone, cyl, revolve, ribbon, elf_arcade, elf_hall, elf_house, elf_pavilion, elf_tower, faded, fall, fbm, field,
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


DARKWOOD = (0.26, 0.18, 0.11)


def _longhouse(b, x, z, yaw, w, d, h, ground, porch=True):
    """A hall of the Edain (Silm ch. 17, 20: they dwelt in halls of timber): plank walls between proud posts, a steep
    thatched roof with deep eaves, crossed carved boards at the gable peaks, a smoke-louvre on the ridge, a porch on
    two posts before the door at the front gable (+Z), small shuttered windows."""
    y = min(ground(x, z), ground(x + w / 2, z), ground(x - w / 2, z))
    f = Frame(x, y, z, yaw)
    pitch = 50
    ry = gable(b, f, w, d, h, pitch, TIMBER, THATCH, TIMBER_C, THATCH_C, over=2.2)
    pc = mul(TIMBER_C, 0.62)
    n = max(2, int(d / 7))
    for k in range(n + 1):                                                 # posts down the long walls
        wz = -d / 2 + d * k / n
        for s_ in (-1, 1):
            obox(b, f, s_ * w / 2 - 0.7, s_ * w / 2 + 0.7, -2, h, wz - 0.7, wz + 0.7, TIMBER, pc, top=False)
    for k in range(1, n, 2):                                               # shuttered windows between them
        wz = -d / 2 + d * (k + 0.5) / n
        for s_ in (-1, 1):
            b.face([f(s_ * (w / 2 + 0.05), h * 0.45, wz - 1.2), f(s_ * (w / 2 + 0.05), h * 0.45, wz + 1.2),
                    f(s_ * (w / 2 + 0.05), h * 0.75, wz + 1.2), f(s_ * (w / 2 + 0.05), h * 0.75, wz - 1.2)], PAINT,
                   DARKWOOD, d=f.X * s_)
    t = math.tan(math.radians(pitch))
    for s_ in (-1, 1):                                                     # crossed boards at both gable peaks
        zz = s_ * (d / 2 + 2.2)
        for side in (-1, 1):
            p0 = f(side * w * 0.2, ry - w * 0.2 * t - 0.4, zz)
            p1 = f(-side * w * 0.12, ry + w * 0.12 * t + 0.8, zz)
            beam(b, p0, p1, 0.45 + w * 0.012, PAINT, DARKWOOD)
    lw = max(2.0, w * 0.12)                                                # the smoke-louvre
    obox(b, f, -lw, lw, ry - 1.5, ry + lw * 0.9, -lw * 1.4, lw * 1.4, TIMBER, pc, top=False)
    gable(b, Frame(*f(0, ry + lw * 0.9, 0), yaw), lw * 2, lw * 2.8, 0, 40, TIMBER, THATCH, pc, mul(THATCH_C, 0.9),
          over=0.6, base=0)
    b.face([f(-w * 0.14, 0.2, d / 2 + 0.06), f(w * 0.14, 0.2, d / 2 + 0.06), f(w * 0.14, h * 0.7, d / 2 + 0.06),
            f(-w * 0.14, h * 0.7, d / 2 + 0.06)], PAINT, DARKWOOD, d=f.Z)  # the door
    if porch and w > 12:
        pw, pd = w * 0.42, max(5.0, w * 0.32)
        for s_ in (-1, 1):
            obox(b, f, s_ * pw / 2 - 0.6, s_ * pw / 2 + 0.6, -1, h * 0.72, d / 2 + pd - 1.2, d / 2 + pd, TIMBER, pc, top=False)
        p = f(0, 0, d / 2 + pd / 2)
        gable(b, Frame(p.x, y, p.z, yaw), pw + 1.5, pd, h * 0.72, 46, TIMBER, THATCH, TIMBER_C, mul(THATCH_C, 0.95),
              over=0.8, base=h * 0.72)
    return ry


def _fields(b, rng, ground, cx, cz, yaw, n, sw, L, lift=2.4):
    """Strips of tilled land, ploughed, green and ripe by turns, raised a little on the ground and banked about with a
    low hedge (so the map's own ground does not cover them)."""
    cols = [(0.5, 0.38, 0.24), (0.76, 0.66, 0.3), (0.46, 0.58, 0.28), (0.56, 0.44, 0.26), (0.8, 0.7, 0.36)]
    hedge = (0.24, 0.32, 0.14)
    f = Frame(cx, 0, cz, yaw)
    segs = max(2, int(L / 14))

    def top(u, w):
        p = f(u, 0, w)
        return (p.x, ground(p.x, p.z) + lift, p.z)

    def foot(u, w):
        p = f(u, 0, w)
        return (p.x, ground(p.x, p.z) - 3, p.z)
    for i in range(n):
        u0, u1 = -n * sw / 2 + i * sw + 0.5, -n * sw / 2 + (i + 1) * sw - 0.5
        c = cols[(i * 2 + rng.randrange(2)) % len(cols)]
        for k in range(segs):
            w0, w1 = -L / 2 + L * k / segs, -L / 2 + L * (k + 1) / segs
            b.face([top(u0, w0), top(u1, w0), top(u1, w1), top(u0, w1)], PAINT, mul(c, 0.96 + 0.04 * (k % 2)), d=(0, 1, 0))
        for u in (u0, u1):                                                 # a low hedge-bank between strips
            for k in range(segs):
                w0, w1 = -L / 2 + L * k / segs, -L / 2 + L * (k + 1) / segs
                b.face([foot(u, w0), foot(u, w1), top(u, w1), top(u, w0)], PAINT, hedge, away=f(0, 0, 0) if u == 0 else
                       f(u - (u1 - u0) * (1 if u == u1 else -1), 0, (w0 + w1) / 2))
        for w in (-L / 2, L / 2):
            b.face([foot(u0, w), foot(u1, w), top(u1, w), top(u0, w)], PAINT, hedge, away=f((u0 + u1) / 2, 0, -w))


def _gate_towers(b, ground, a, r, gw=9.0):
    """Two timber towers either side of a palisade's gate at angle a (radius r), with little thatched roofs."""
    for s_ in (-1, 1):
        aa = a + s_ * (gw + 3) / r
        x, z = r * math.sin(aa), r * math.cos(aa)
        y = ground(x, z)
        f = Frame(x, y, z, aa)
        obox(b, f, -3, 3, -2, 13, -3, 3, TIMBER, mul(TIMBER_C, 0.8), top=False)
        obox(b, f, -3.6, 3.6, 10, 11, -3.6, 3.6, TIMBER, mul(TIMBER_C, 0.7))
        cone(b, x, z, 5.2, y + 13, y + 20, 4, THATCH, THATCH_C)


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
    _gate_towers(b, ground, 0.0, 104)
    _longhouse(b, 0, -18, 0, 26, 70, 11, ground)                       # Hador's hall
    FIELDS = ((-120, 60, 0.5, 6), (118, 70, -0.45, 5), (-60, 150, 0.1, 7), (70, -150, 0.2, 6), (-130, -90, -0.6, 5))
    for (fx, fz, yaw, n) in FIELDS:
        _fields(b, rng, ground, fx, fz, yaw, n, 9, 52)
    ribbon(b, [(0, 104), (6, 140), (-4, 186)], 8, ground, PAINT, (0.56, 0.48, 0.34), step=8)
    _longhouse(b, -54, 20, 0.35, 16, 34, 8, ground)
    for (x, z, yaw) in ((52, 30, -0.3), (56, -40, 0.1), (-58, -50, -0.2), (24, 70, 1.4)):
        _longhouse(b, x, z, yaw, 12, 22, 6, ground)
    for _ in range(40):
        a, r = rng.uniform(0, math.tau), rng.uniform(125, 185)
        x, z = r * math.cos(a), r * math.sin(a)
        if rng.random() < 0.5 and abs(x) > 14 and min(math.hypot(x - fx, z - fz) for fx, fz, _, _ in FIELDS) > 42:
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
    _gate_towers(b, ground, 0.0, 84, gw=8.0)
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
    FIELDS = ((-90, 120, 0.15, 6), (40, 130, -0.1, 7), (130, 90, 0.4, 4))
    for (fx, fz, yaw, n) in FIELDS:
        _fields(b, rng, ground, fx, fz, yaw, n, 9, 40)                   # the tilled land below the village
    for k in range(12):
        x, z = rng.uniform(-110, 110), rng.uniform(-30, 70)
        _longhouse(b, x, z, rng.uniform(-0.3, 0.3) + (math.pi / 2 if rng.random() < 0.3 else 0), 11, 20, 6, ground)
    for _ in range(150):
        a, r = rng.uniform(0, math.tau), rng.uniform(110, 186)
        x, z = r * math.cos(a), r * math.sin(a)
        if z > 80 and abs(x) < 120 or min(math.hypot(x - fx, z - fz) for fx, fz, _, _ in FIELDS) < 40:
            continue
        tree(b, x, ground(x, z), z, rng.uniform(18, 26), rng.uniform(4, 6), rng.choice(PINES), kind="tall")
    return b, (380, 380), 60


# ============================================================ landmarks
WATER = (0.28, 0.48, 0.55)


def _crags(b, rng, pts, col, hmin, hmax):
    """Tall faceted crags standing out of a cliff's face at the given (x, y, z) feet, and talus heaped below."""
    for (x, y, z) in pts:
        h = rng.uniform(hmin, hmax)
        r = rng.uniform(5, 9)
        ico(b, (x, y + h * 0.45, z), r, ROCK, mul(col, rng.uniform(0.86, 1.06)), squash=(1.0, h / r * 0.55, 0.8),
            jitter=0.22)


def eithel_ivrin():
    """Silm ch. 14, 21: 'the Eithel Ivrin ... from the southern face of Ered Wethrin the Narog rose, falling into the
    pool of Ivrin, a great basin of clear water'; Túrin was healed there by its waters. The mountain's face behind
    (-Z): a ragged grey cliff in two steps, a ledge between them; the young Narog running down from its springs across
    the heights, leaping from the lip onto the ledge, where it pools, and again in a broad white fall into the pool of
    Ivrin (the map's own lake, +Z); crags on the face, talus at its foot, spray where it lands, birches and pines on the
    ledges and shore. Original design."""
    b = B(9320)
    rng = b.rng
    E = 200.0
    WL = 2.0
    H = 92.0

    def edge(x):                                                         # the cliff's lip, wandering
        return -30 + 9 * math.sin(x / 37 + 0.8) + 6 * math.sin(x / 15 + 2.0) + 14 * smooth(40, 140, abs(x))

    def raw(x, z):
        sd = z - edge(x)
        side = 1 - smooth(80, 150, abs(x))
        back = 1 - smooth(-130, -180, z)
        y = 6 + (0.5 * H - 6) * smooth(40, 29, sd) + 0.5 * H * smooth(11, 0, sd)
        y += 5 * fbm(x, z, 22, 3, 2.0) * smooth(30, 0, sd)
        y = 6 + (y - 6) * side * back
        shore = WL - 6 - 6
        return y + (shore - y) * smooth(48, 74, sd) * (1 - smooth(120, 175, abs(x)))
    ground = faded(raw, -E, E, -E, E, 30)

    def paint(x, z, y, n):
        v = 0.9 + 0.14 * fbm(x, z, 20, 3, 4.0)
        if n.y < 0.66:
            return ROCK, mul((0.76, 0.74, 0.7), (0.62 + 0.38 * n.y) * v)    # the grey faces
        if y < WL + 2:
            return PAINT, mul((0.36, 0.34, 0.28), v)
        return GRASSP, mul((0.66, 0.78, 0.48) if y < H * 0.4 else (0.6, 0.7, 0.44), v)
    field(b, -E, E, -E, E, 60, 60, ground, paint, jitter=0.22)
    b.face([(-150, WL, 60), (150, WL, 60), (150, WL, E), (-150, WL, E)], PAINT, WATER, d=(0, 1, 0))   # (the map's lake shows)
    # the young Narog: down from its springs across the heights to the lip, a pool on the ledge, the two falls
    e0 = edge(0)
    src = [(-18, -170), (-8, -130), (6, -96), (-2, -64), (0, e0 - 3)]
    ribbon(b, src, 9, ground, PAINT, WATER, lift=1.4, step=6)
    b.face([(x, ground(*src[0]) + 1.6, z) for x, z in circle(src[0][0], src[0][1], 9, 9)], PAINT, mul(WATER, 1.15),
           d=(0, 1, 0))                                                   # the springs
    ytop = ground(0, e0 - 3)
    yl = ground(0, e0 + 20)
    fall(b, (0, ytop + 0.5, e0 - 1), yl + 0.5, 18, (0, 1))
    b.face([(x, max(yl, ground(x, z)) + 1.2, z) for x, z in circle(0, e0 + 20, 13, 12)], PAINT, WATER, d=(0, 1, 0))   # the ledge's pool
    fall(b, (0, yl + 0.8, e0 + 31), WL, 30, (0, 1))
    fall(b, (-30, ground(-30, edge(-30) + 30) + 0.5, edge(-30) + 32), WL, 10, (0.15, 1))
    for k in range(9):                                                    # spray where the great fall lands
        ico(b, (rng.uniform(-18, 18), WL + rng.uniform(2, 7), e0 + 50 + rng.uniform(-4, 6)), rng.uniform(4, 7), PAINT,
            (0.96, 0.98, 1.0), squash=(1.2, 0.7, 1.0), jitter=0.2)
    # crags on the faces, and talus below
    pts = []
    for k in range(16):
        x = -130 + 260 * k / 15 + rng.uniform(-6, 6)
        if abs(x) < 26:
            continue
        lower = k % 2 == 0
        sd = rng.uniform(30, 36) if lower else rng.uniform(3, 8)
        z = edge(x) + sd
        pts.append((x, ground(x, z) - 6, z))
    _crags(b, rng, pts, (0.74, 0.72, 0.68), 14, 30)
    for _ in range(40):
        x = rng.uniform(-130, 130)
        if abs(x) < 30:
            continue
        z = edge(x) + rng.uniform(40, 52)
        ico(b, (x, ground(x, z) + 1, z), rng.uniform(2.5, 6), ROCK, (0.7, 0.68, 0.64), squash=(1, 0.7, 1), jitter=0.2)
    # birches on the ledge and the shore, pines on the heights
    birch = [(0.6, 0.66, 0.3), (0.52, 0.6, 0.28), (0.64, 0.68, 0.34)]
    for _ in range(90):
        x, z = rng.uniform(-E + 10, E - 10), rng.uniform(-E + 10, 60)
        sd = z - edge(x)
        if abs(x) < 30 and sd > -40 or ground(x, z) < WL + 3:
            continue
        if 0 < sd < 12 or 28 < sd < 42:
            continue                                                      # (not on the faces)
        if sd < 0:
            tree(b, x, ground(x, z), z, rng.uniform(16, 24), rng.uniform(4, 5.5), rng.choice(PINES), kind="cone")
        elif rng.random() < 0.7:
            tree(b, x, ground(x, z), z, rng.uniform(12, 17), rng.uniform(3.5, 5), rng.choice(birch),
                 trunk_col=(0.82, 0.8, 0.76), kind=rng.choice(["tall", "round"]))
    return b, (400, 400), 120


def _ford_ground(E, WL, wide=26.0):
    def raw(x, z):
        bank = 5 + 2 * fbm(x, z, 30, 3, 1.0) + 6 * smooth(60, 160, abs(x))
        return bank + (WL - 3 - bank) * (1 - smooth(wide, wide + 14, abs(x - 6 * math.sin(z / 50))))
    return faded(raw, -E, E, -E, E, 30)


def _ford_trees(b, rng, ground, E, n, cols, keep_x=60, keep_z=20):
    for _ in range(n):
        x, z = rng.uniform(-E + 10, E - 10), rng.uniform(-E + 10, E - 10)
        if abs(x) < keep_x or abs(z) < keep_z:
            continue
        tree(b, x, ground(x, z), z, rng.uniform(13, 19), rng.uniform(5, 7), rng.choice(cols))


def sarn_athrad():
    """Silm ch. 14, 22: Sarn Athrad, 'the Ford of Stones', where the Dwarf-road out of Nogrod and Belegost crossed the
    Gelion. The river runs along Z (+Z downstream), broad and shallow; a causeway of great squared stones laid across
    it in two rows, the water breaking white between them; the road paved where it comes down to the water on either
    bank, worn ruts in it; a tall way-stone of the Dwarves at each end, banded with dark carved marks, and a low cairn.
    The piece's own water gives way to the map's river. Original design."""
    b = B(9321)
    rng = b.rng
    E = 180.0
    WL = 2.0
    ground = _ford_ground(E, WL)
    field(b, -E, E, -E, E, 40, 40, ground, _paint(sand=(0.66, 0.62, 0.52), wl=WL, rock_mat=ROCK), jitter=0.15)
    b.face([(-34, WL, -E), (34, WL, -E), (34, WL, E), (-34, WL, E)], PAINT, WATER, d=(0, 1, 0))
    for row in (-5.5, 5.5):                                                # the great stones, squared and laid level
        x = -42.0
        while x < 42:
            w = rng.uniform(5.5, 7.5)
            f = Frame(x + w / 2, WL - 2, row + rng.uniform(-0.6, 0.6), rng.uniform(-0.06, 0.06))
            obox(b, f, -w / 2, w / 2, 0, 5.6, -4.4, 4.4, ROCK, mul((0.66, 0.64, 0.6), rng.uniform(0.94, 1.06)))
            obox(b, f, -w / 2 + 0.6, w / 2 - 0.6, 5.6, 6.1, -3.8, 3.8, ROCK, (0.74, 0.72, 0.68))   # their worn tops
            x += w + rng.uniform(0.5, 1.1)
    for k in range(18):                                                    # the water breaking between them
        b.face([(xx, WL + 0.15, zz) for xx, zz in circle(rng.uniform(-30, 30), rng.choice((-12, 12)) + rng.uniform(-3, 5),
                                                          rng.uniform(2, 4), 6)], PAINT, (0.92, 0.95, 0.96), d=(0, 1, 0))
    road = (0.56, 0.52, 0.44)
    for s_ in (-1, 1):
        x1 = s_ * E
        ribbon(b, [(s_ * 40, 0), (s_ * 100, 3 * s_), (x1, -2)], 15, ground, PAINT, road, step=8)
        for k in range(7):                                                 # paving where the road comes down
            xx = s_ * (42 + 7.2 * k)
            obox(b, Frame(xx, ground(xx, 0) - 1.0, 0, rng.uniform(-0.04, 0.04)), -3.4, 3.4, 0, 1.8, -7.6, 7.6, ROCK,
                 mul((0.7, 0.68, 0.64), 0.94 + 0.06 * (k % 2)))
        # the Dwarves' way-stone: a tall squared pillar, a capstone, bands of carved marks
        wx, wz = s_ * 50, -15.0
        wy = ground(wx, wz)
        fw = Frame(wx, wy - 2, wz, 0.15 * s_)
        obox(b, fw, -3.6, 3.6, 0, 2.4, -3.6, 3.6, ROCK, (0.6, 0.58, 0.54))
        obox(b, fw, -2.2, 2.2, 2.4, 19, -2.2, 2.2, ROCK, (0.7, 0.68, 0.64))
        obox(b, fw, -2.8, 2.8, 19, 20.6, -2.8, 2.8, ROCK, (0.74, 0.72, 0.68))
        for yy in (7, 11, 15):
            for side in (-1, 1):
                b.face([fw(-1.5, yy, side * 2.25), fw(1.5, yy, side * 2.25), fw(1.5, yy + 1.6, side * 2.25),
                        fw(-1.5, yy + 1.6, side * 2.25)], PAINT, (0.08, 0.07, 0.06), d=fw.Z * side)
        cx, cz = s_ * 56, 16.0
        for k in range(7):                                                 # a low cairn
            ico(b, (cx + rng.uniform(-3, 3), ground(cx, cz) + 1.5 + (k // 4) * 3, cz + rng.uniform(-3, 3)),
                rng.uniform(2.0, 3.0), ROCK, (0.64, 0.62, 0.58), jitter=0.2)
    _ford_trees(b, rng, ground, E, 36, OAKS)
    return b, (360, 360), 30


def brithiach():
    """Silm ch. 16, 23; UT 'Of Tuor and his Coming to Gondolin': the Brithiach, the ford of Sirion at the north border
    of Brethil (brith 'gravel'), where Tuor and Voronwë crossed. The river runs along Z, spread wide and shallow over
    gravel: pale shingle bars and islands across it, the water riffling white between them; a worn track down each
    bank to the water, marked by a post; Brethil's oaks thick on the south (+Z) bank, the north barer, gorse and
    birch. The piece's own water gives way to the map's river. Original design."""
    b = B(9322)
    rng = b.rng
    E = 180.0
    WL = 2.0
    ground = _ford_ground(E, WL, wide=32.0)

    def paint(x, z, y, n):
        v = 0.9 + 0.14 * fbm(x, z, 22, 3, 4.0)
        if y < WL + 3.0:
            return PAINT, mul((0.62, 0.58, 0.5), v * 0.55)                   # gravel at the water's edge
        if n.y < 0.72:
            return ROCK, mul((0.58, 0.56, 0.52), (0.6 + 0.4 * n.y) * v)
        return GRASSP, mul((0.72, 0.82, 0.56), v)
    field(b, -E, E, -E, E, 40, 40, ground, paint, jitter=0.15)
    b.face([(-44, WL, -E), (44, WL, -E), (44, WL, E), (-44, WL, E)], PAINT, WATER, d=(0, 1, 0))
    gravel = (0.82, 0.78, 0.68)
    for k in range(7):                                                     # shingle bars across the ford
        cx = -36 + 12 * k + rng.uniform(-3, 3)
        cz = rng.uniform(-14, 14)
        L, W = rng.uniform(14, 24), rng.uniform(4.5, 7.5)
        ring = [(cx + W * math.cos(t) * 0.9, cz + L * 0.5 * math.sin(t)) for t in (math.tau * j / 10 for j in range(10))]
        prism(b, ring, WL - 2, WL + 1.3, PAINT, gravel, top_col=mul(gravel, 1.04))
        for j in range(4):
            ico(b, (cx + rng.uniform(-W * 0.6, W * 0.6), WL + 1.4, cz + rng.uniform(-L * 0.35, L * 0.35)),
                rng.uniform(0.9, 1.8), ROCK, (0.68, 0.66, 0.62), squash=(1.2, 0.6, 1), jitter=0.2)
    for k in range(26):                                                    # riffles
        b.face([(xx, WL + 0.15, zz) for xx, zz in circle(rng.uniform(-40, 40), rng.uniform(-30, 30), rng.uniform(1.5, 3.5), 6)],
               PAINT, (0.92, 0.95, 0.96), d=(0, 1, 0))
    track = (0.6, 0.54, 0.42)
    for s_ in (-1, 1):
        pts = [(s_ * 44, 0), (s_ * 70, 4 * s_), (s_ * 110, -6 * s_), (s_ * E, 2)]
        ribbon(b, pts, 7, ground, PAINT, track, step=10)
        px = s_ * 50
        obox(b, Frame(px, ground(px, 7) - 1, 7, 0.2), -0.7, 0.7, 0, 9, -0.7, 0.7, TIMBER, (0.42, 0.32, 0.22))   # the post
    birch = [(0.6, 0.66, 0.3), (0.52, 0.6, 0.28)]
    for _ in range(140):
        x, z = rng.uniform(-E + 10, E - 10), rng.uniform(-E + 10, E - 10)
        if abs(x) < 54 or abs(z) < 12:
            continue
        if x > 0:                                                          # Brethil's side, close-grown
            tree(b, x, ground(x, z), z, rng.uniform(18, 25), rng.uniform(7, 9.5), rng.choice(OAKS))
        elif rng.random() < 0.22:
            tree(b, x, ground(x, z), z, rng.uniform(10, 15), rng.uniform(3.5, 5), rng.choice(birch),
                 trunk_col=(0.82, 0.8, 0.76), kind="tall")
        elif rng.random() < 0.12:
            ico(b, (x, ground(x, z) + 1, z), rng.uniform(3, 4.5), PAINT, (0.42, 0.44, 0.12), squash=(1.2, 0.6, 1))   # gorse
    return b, (360, 360), 30


def falls_of_sirion():
    """Silm ch. 14: 'Sirion ... falling in a great fall ... and then plunging down great tunnels' (it went under the
    earth for three leagues). The river runs +Z: a ragged rock step across its valley, grey crags standing out of it;
    the river parting about a crag on the lip and pouring over in three white sheets into a foaming basin; spray, talus
    and fallen rocks below, the banks wooded. Original design."""
    b = B(9323)
    rng = b.rng
    E = 190.0
    WL = 2.0
    STEP = 40.0

    def edge(x):                                                         # the lip, bowed upstream in the river's midst
        return -14 - 10 * (1 - smooth(10, 60, abs(x))) + 6 * math.sin(x / 19 + 1.0) + 4 * math.sin(x / 8.0)

    def raw(x, z):
        sd = z - edge(x)
        bank = 8 + 2 * fbm(x, z, 30, 3, 1.0) + 10 * smooth(60, 160, abs(x))
        step = STEP * smooth(12, 0, sd) * (1 - smooth(80, 160, abs(x))) * (1 - smooth(-130, -180, z))
        step += 4 * fbm(x, z, 16, 2, 6.0) * smooth(16, 0, sd) * smooth(-4, 6, sd)
        y = bank + step
        river = 1 - smooth(20, 32, abs(x - 4 * math.sin(z / 40)))
        bed = WL - 3 + STEP * smooth(12, 0, sd) * (1 - smooth(-130, -180, z))
        y = y + (bed - y) * river * (1 - smooth(-4, 2, sd) * smooth(14, 6, sd))   # (the lip stands above the water)
        basin = 1 - smooth(26, 40, math.hypot(x, (z - edge(0) - 30) * 0.8))
        return y + (WL - 4 - y) * basin
    ground = faded(raw, -E, E, -E, E, 30)

    def paint(x, z, y, n):
        v = 0.9 + 0.14 * fbm(x, z, 20, 3, 4.0)
        if n.y < 0.68:
            return ROCK, mul((0.74, 0.72, 0.68), (0.62 + 0.38 * n.y) * v)
        return GRASSP, mul((0.7, 0.8, 0.52), v)
    field(b, -E, E, -E, E, 56, 56, ground, paint, jitter=0.22)
    e0 = edge(0)
    b.face([(-24, WL + STEP, -112), (24, WL + STEP, -112), (24, WL + STEP, e0 - 4), (-24, WL + STEP, e0 - 4)], PAINT,
           WATER, d=(0, 1, 0))
    b.face([(-30, WL, e0 + 8), (30, WL, e0 + 8), (30, WL, E), (-30, WL, E)], PAINT, WATER, d=(0, 1, 0))
    for (x, w) in ((-15, 12), (2, 10), (17, 11)):                          # the three sheets about the midst crag
        fall(b, (x, WL + STEP, edge(x) - 1), WL, w, (x * 0.01, 1))
    ico(b, (-6.5, WL + STEP + 3, e0 - 2), 6, ROCK, (0.72, 0.7, 0.66), squash=(0.9, 1.6, 1.2), jitter=0.2)
    ico(b, (10, WL + STEP + 1, e0 - 3), 4.5, ROCK, (0.68, 0.66, 0.62), squash=(0.9, 1.3, 1.1), jitter=0.2)
    b.face([(x, WL + 0.25, z) for x, z in circle(0, e0 + 22, 28, 14)], PAINT, (0.92, 0.95, 0.96), d=(0, 1, 0))   # the foam
    for k in range(12):                                                    # spray hanging over the basin
        ico(b, (rng.uniform(-24, 24), WL + rng.uniform(3, 10), e0 + rng.uniform(10, 26)), rng.uniform(4, 7.5), PAINT,
            (0.96, 0.98, 1.0), squash=(1.2, 0.7, 1.0), jitter=0.2)
    pts = []
    for k in range(14):                                                    # crags along the step, either side
        x = rng.choice((-1, 1)) * rng.uniform(34, 120)
        z = edge(x) + rng.uniform(2, 9)
        pts.append((x, ground(x, z) - 6, z))
    _crags(b, rng, pts, (0.74, 0.72, 0.68), 14, 30)
    for _ in range(30):                                                    # fallen rocks in and by the water below
        x, z = rng.uniform(-60, 60), e0 + rng.uniform(14, 90)
        ico(b, (x, max(ground(x, z), WL - 1) + 1, z), rng.uniform(2.5, 5.5), ROCK, (0.7, 0.68, 0.64),
            squash=(1, 0.7, 1), jitter=0.2)
    for _ in range(46):
        x, z = rng.uniform(-E + 10, E - 10), rng.uniform(-E + 10, E - 10)
        sd = z - edge(x)
        if abs(x) < 50 or -2 < sd < 16:
            continue
        tree(b, x, ground(x, z), z, rng.uniform(13, 19), rng.uniform(5, 7),
             rng.choice(OAKS) if sd > 0 else rng.choice(PINES + OAKS), kind="round" if sd > 0 else rng.choice(("cone", "round")))
    return b, (380, 380), 60


def gates_of_sirion():
    """Silm ch. 14: the Gates of Sirion, where the river came forth again from the hills after its three leagues under
    the earth, 'out of the rocky hills'. A craggy hill's face (behind, -Z); at its foot a great dark mouth under an
    overhanging brow of rock, two tall crags standing either side like gate-posts; the river issuing from it running +Z
    in white rapids among boulders. Original design."""
    b = B(9324)
    rng = b.rng
    E = 190.0
    WL = 2.0

    def edge(x):
        return -14 + 8 * math.sin(x / 31 + 0.5) + 5 * math.sin(x / 13 + 1.7) + 20 * smooth(30, 120, abs(x))

    def raw(x, z):
        sd = z - edge(x)
        crown = 0.62 + 0.38 * (1 - smooth(0, 110, math.hypot(x * 0.8, z + 70)))       # a rounded crown, not a mesa
        hill = 88 * crown * smooth(4, -18, sd) * (1 - smooth(60, 135, abs(x))) * (1 - smooth(-120, -175, z))
        hill += (8 * fbm(x, z, 22, 3, 2.0) + 10 * fbm(x, z, 45, 2, 8.0)) * smooth(6, -10, sd)
        bank = 7 + 2 * fbm(x, z, 30, 3, 1.0)
        y = max(hill, bank)
        return y + (WL - 3 - y) * (1 - smooth(20, 32, abs(x - 5 * math.sin(z / 45)))) * smooth(-6, 4, sd)
    ground = faded(raw, -E, E, -E, E, 30)

    def paint(x, z, y, n):
        v = 0.9 + 0.14 * fbm(x, z, 20, 3, 4.0)
        if n.y < 0.68:
            return ROCK, mul((0.72, 0.7, 0.66), (0.62 + 0.38 * n.y) * v)
        return GRASSP, mul((0.68, 0.8, 0.5), v)
    field(b, -E, E, -E, E, 56, 56, ground, paint, jitter=0.22)
    e0 = edge(0)
    zf = e0 + 4
    b.face([(-26, WL, zf), (26, WL, zf), (26, WL, E), (-26, WL, E)], PAINT, WATER, d=(0, 1, 0))
    # the mouth: a dark arch in the face, a rough brow of rock over it, crag gate-posts either side
    arch = [(22 * math.cos(math.pi - math.pi * k / 14), 4 + 24 * math.sin(math.pi - math.pi * k / 14)) for k in range(15)]
    b.face([(-22, WL, zf)] + [(x, WL + y, zf) for x, y in arch] + [(22, WL, zf)], PAINT, (0.03, 0.03, 0.04), d=(0, 0, 1))
    for k in range(9):                                                     # the brow: rocks set round the arch
        a = math.pi * (k + 0.5) / 9
        x, y = 27 * math.cos(math.pi - a), 4 + 29 * math.sin(math.pi - a)
        ico(b, (x, WL + y, zf + 2), rng.uniform(5.5, 8), ROCK, (0.66, 0.64, 0.6), squash=(1.1, 0.9, 0.8), jitter=0.2)
    for s_ in (-1, 1):
        ico(b, (s_ * 36, ground(s_ * 36, zf + 6) + 22, zf + 6), 10, ROCK, (0.72, 0.7, 0.66), squash=(0.9, 3.4, 0.9),
            jitter=0.2)
    # the river breaking white over its stones as it comes forth
    for k in range(16):
        b.face([(xx, WL + 0.15, zz) for xx, zz in circle(rng.uniform(-20, 20), zf + rng.uniform(4, 80), rng.uniform(2, 5), 6)],
               PAINT, (0.9, 0.94, 0.95), d=(0, 1, 0))
    for _ in range(18):
        x, z = rng.uniform(-22, 22), zf + rng.uniform(8, 90)
        ico(b, (x, WL + 0.4, z), rng.uniform(1.8, 3.6), ROCK, (0.66, 0.64, 0.6), squash=(1.2, 0.6, 1), jitter=0.2)
    for k in range(5):                                                     # a mist breathing out of the mouth
        ico(b, (rng.uniform(-12, 12), WL + rng.uniform(4, 10), zf + rng.uniform(2, 12)), rng.uniform(4, 6), PAINT,
            (0.92, 0.95, 0.98), squash=(1.2, 0.7, 1.0), jitter=0.2)
    pts = []
    for k in range(14):
        x = rng.choice((-1, 1)) * rng.uniform(48, 125)
        z = edge(x) + rng.uniform(-2, 4)
        pts.append((x, ground(x, z) - 6, z))
    _crags(b, rng, pts, (0.72, 0.7, 0.66), 16, 34)
    for _ in range(50):
        x, z = rng.uniform(-E + 10, E - 10), rng.uniform(-E + 10, E - 10)
        sd = z - edge(x)
        if (abs(x) < 46 and z > -30) or -20 < sd < 8:
            continue
        tree(b, x, ground(x, z), z, rng.uniform(13, 19), rng.uniform(5, 7),
             rng.choice(OAKS) if sd > 0 else rng.choice(PINES), kind="round" if sd > 0 else "cone")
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
    Nargothrond, a league to the east'. A great round hill raised by hand: its sides built up in five grassed terraces
    held by walls of grey stone, each coped; a broad stair straight up the front (+Z) between parapets; on the flat
    crown a low white wall, a watch-pavilion and Finrod's banner. Original design."""
    b = B(9326)
    rng = b.rng
    E = 180.0
    RS = [108.0, 86.0, 66.0, 47.0, 29.0]                                   # the terraces' edges
    HS = [12.0, 26.0, 40.0, 54.0, 68.0]

    def level(r):
        y = 1.0
        for rr, hh in zip(RS, HS):
            if r < rr:
                y = hh
        return y

    def raw(x, z):
        r = math.hypot(x, z)
        return level(r) + (0.8 * fbm(x, z, 30, 2, 1.0) if r > RS[0] else 0.0)

    def paint(x, z, y, n):
        v = 0.9 + 0.12 * fbm(x, z, 24, 3, 2.0)
        if n.y < 0.5:
            return WHITE, mul((0.62, 0.6, 0.56), v)
        return GRASSP, mul((0.68, 0.8, 0.5) if math.hypot(x, z) < RS[0] else (0.64, 0.76, 0.48), v)
    rings = [0, 14, 24]
    for rr in RS[::-1]:
        rings += [rr - 4.0, rr - 0.4, rr + 0.4]
    rings += [120, 140, 160, E]
    rings = sorted(set(rings))
    radial(b, 0, 0, E, 0, 64, raw, paint, rings=rings)
    WC = (0.66, 0.64, 0.6)
    for k, (rr, hh) in enumerate(zip(RS, HS)):                             # the retaining walls, coped, a little battered
        y0 = HS[k - 1] if k else 0.0
        revolve(b, 0, y0 - 2, 0, [(rr + 1.6, 0), (rr + 0.6, hh - y0 + 2), (rr - 1.0, hh - y0 + 2)], 64, WHITE,
                mul(WC, 1.0 - 0.03 * k), shade=0.12)
        revolve(b, 0, hh, 0, [(rr + 1.4, 0), (rr + 1.4, 1.6), (rr - 1.4, 1.6), (rr - 1.4, 0.2)], 64, WHITE,
                (0.86, 0.85, 0.82), shade=0.08)
    K = Elf(**NOLDOR)
    top = HS[-1] + LIFT
    ring = [(17 * math.cos(math.tau * k / 14), 17 * math.sin(math.tau * k / 14)) for k in range(14)]
    path_wall(b, ring, lambda x, z: top, 2.4, 1.4, WHITE, K.wall_col, closed=True, merlon=0.9, skip={3})
    elf_pavilion(b, 0, -2, top, 6.5, 8, K)
    obox(b, Frame(9, top, -9, 0), -0.5, 0.5, 0, 22, -0.5, 0.5, WHITE, (0.86, 0.85, 0.82))      # Finrod's banner
    obox(b, Frame(13, top + 15, -9, 0), -4, 4, 0, 6, -0.2, 0.2, PAINT, (0.12, 0.2, 0.5))
    # the stair, straight up the front, between parapets
    k, y = 0, top
    while y > 1.5:
        y -= 1.4
        z = RS[-1] - 4 + k * (RS[0] + 8 - RS[-1] + 4) / (top / 1.4)
        obox(b, Frame(0, 0, z, 0), -5.5, 5.5, y - 6, y, 0, 3.2, WHITE, mul(K.terrace_col, 1.04 if k % 2 else 0.98))
        k += 1
    for s_ in (-1, 1):
        pts = [(s_ * 6.6, RS[-1] - 4), (s_ * 6.6, RS[0] + 8)]
        L = RS[0] + 12 - RS[-1]
        for j in range(12):
            z0 = RS[-1] - 4 + L * j / 12
            y_ = top - top * (j + 0.5) / 12
            obox(b, Frame(s_ * 6.8, 0, z0 + L / 24, 0), -1.0, 1.0, y_ - 6, y_ + 1.6, -L / 24, L / 24, WHITE, WC)
    for _ in range(60):                                                    # the woods about its foot; a few on the terraces
        a, r = rng.uniform(0, math.tau), rng.uniform(118, 172)
        x, z = r * math.cos(a), r * math.sin(a)
        if abs(x) < 14 and z > 0:
            continue
        tree(b, x, raw(x, z), z, rng.uniform(14, 20), rng.uniform(5, 8), rng.choice(OAKS))
    for k in range(10):
        t = rng.randrange(4)
        a = rng.uniform(0, math.tau)
        if abs(math.atan2(math.sin(a - math.pi / 2), math.cos(a - math.pi / 2))) < 0.3:
            continue
        r = (RS[t] + RS[t + 1]) / 2 + 3
        tree(b, r * math.cos(a), HS[t], r * math.sin(a), rng.uniform(9, 13), rng.uniform(3.5, 5), rng.choice(OAKS))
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
