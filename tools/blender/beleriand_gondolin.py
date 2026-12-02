"""Gondolin, the hidden city on Amon Gwareth in Tumladen (Silm ch. 15, 23; UT 'Of Tuor and his Coming to Gondolin').

A hero piece for make_map_beleriand.py, in make_map_free.py's elven kit. Original design, drawn from the text only:
the steep rocky hill standing alone in the flat green plain; white walls along its rim, the great stair climbing a
spur of the hill to the gate (+Z); streets of white houses with blue-grey roofs rising in rings to the summit; the
King's tower, tall, white and spired, and the King's house on the high square, with the fountains and the images of
the Two Trees (Glingal of gold, Belthil of silver) before it; many towers about the walls.
"""
import math

from make_map_free import (B, Elf, Frame, GOLD, GRASSP, LIFT, PAINT, WHITE, cone, cyl, elf_hall, elf_house,  # noqa: F401
                           elf_rotunda, elf_tower, faded, fbm, field, hip, mul, obox, path_wall, ribbon, smooth, tree)

# The Noldor's palette (as make_map_beleriand.NOLDOR): pale stone, roofs of blue-grey slate kept no bluer than green.
WALL = (0.93, 0.92, 0.89)
ROOFS = [(0.28, 0.35, 0.35), (0.33, 0.4, 0.4), (0.25, 0.31, 0.32), (0.36, 0.42, 0.41)]
GRASS = [(0.36, 0.52, 0.24), (0.30, 0.46, 0.22), (0.42, 0.56, 0.26)]

E = 420.0              # half the piece: the lawn of Tumladen out to 840 m across
TOP = 78.0             # the rim of the hill (m above the plain), the city wall on it
CROWN = 46.0           # the summit's rise above the rim, the King's square on it
STAIR_LEN = 128.0      # the spur the great stair climbs, from the plain to the gate


def rim_r(a):
    """The hill's rim radius (m) at bearing a (from +Z toward +X): an uneven oval, a little broader east-west."""
    return 192.0 * (1 + 0.06 * math.sin(3 * a + 0.7) + 0.035 * math.sin(5 * a + 1.9))


def _polar(x, z):
    a = math.atan2(x / 1.08, z)
    return a, math.hypot(x / 1.08, z) / rim_r(a)


GATE_Z = rim_r(0.0) * 0.97


def raw(x, z):
    a, t = _polar(x, z)
    lawn = 1.0 + 0.5 * fbm(x, z, 60, 2, 7.0)
    if t <= 1.0:
        y = TOP + CROWN * (1 - t * t) ** 1.2
    else:
        # sheer rocky flanks falling to a skirt of scree and grass
        f = 1 - smooth(1.0, 1.4, t)
        y = lawn + (TOP - lawn) * f ** 1.7 + 5 * fbm(x, z, 22, 3, 3.0) * f * (1 - f) * 4
    # the spur the great stair climbs, from the gate down to the plain (+Z)
    if z > GATE_Z - 6 and abs(x) < 34:
        u = (z - GATE_Z) / STAIR_LEN
        spur = TOP + 1 - (TOP + 1 - lawn) * min(max(u, 0.0), 1.0) ** 1.05
        side = 1 - smooth(9, 30, abs(x))
        y = max(y, lawn + (spur - lawn) * side) if u < 1.02 else y
    return max(y, lawn)


ground = faded(raw, -E, E, -E, E, 70)


def top(x, z):
    return ground(x, z) + LIFT


def paint(x, z, y, n):
    v = 0.9 + 0.12 * fbm(x, z, 30, 3, 4.0)
    a, t = _polar(x, z)
    if t < 0.99 and n.y > 0.55:
        if t < 0.3 or abs(x) < 6.5:                                     # the King's square and the main street
            return WHITE, mul((0.95, 0.94, 0.9), v)
        if fbm(x, z, 26, 2, 9.0) > 0.28:                                # gardens among the houses
            return GRASSP, mul((0.78, 0.9, 0.6), v)
        return WHITE, mul((0.84, 0.83, 0.79), v)                         # paved streets and courts
    foot = 10 + 9 * fbm(x, z, 18, 2, 5.0)
    if t >= 0.99 and y > foot and (n.y < 0.86 or y > TOP * 0.6):
        band = 0.86 + 0.14 * math.sin(y / 6.5 + 2 * fbm(x, z, 40, 2, 6.0))    # ledges in the rock
        return PAINT, mul((0.55, 0.53, 0.5), (0.62 + 0.38 * n.y) * v * band)  # the hill's grey rock
    if t >= 0.99 and y > 4:
        return GRASSP, mul((0.72, 0.8, 0.56), v)                         # scree grown with grass at the foot
    return GRASSP, mul((0.8, 0.9, 0.62), v)                              # Tumladen's lawns


def gondolin():
    b = B(9201)
    rng = b.rng
    K = Elf(wall_col=WALL, roof_col=ROOFS[0], terrace_col=(0.8, 0.79, 0.75))
    field(b, -E, E, -E, E, 80, 80, ground, paint, jitter=0.18)

    # --- the city wall along the rim, the gate in it at +Z, towers along it
    N = 40
    ring = []
    for k in range(N):
        a = math.tau * (k + 0.5) / N
        r = rim_r(a) * 0.97
        ring.append((r * math.sin(a) * 1.08, r * math.cos(a)))
    path_wall(b, ring, top, 15, 4.2, WHITE, WALL, closed=True, merlon=3.6, skip=(N - 1,))
    for k, (x, z) in enumerate(ring):
        if k in (0, N - 1):
            continue
        y = top(x, z)
        if k % 3 == 0:
            elf_tower(b, x, z, y, 5.6, 30 + 6 * (k % 2), K, n=8, spire=15, balcony=False, base=-10)
        else:
            cyl(b, x, z, 4.2, y - 10, y + 19, 8, WHITE, mul(WALL, 0.97), top=False)
            cone(b, x, z, 5.0, y + 19, y + 29, 8, PAINT, ROOFS[k % 4])
    # the gate: two great towers and an arch between them, the doors open
    gy = top(0, GATE_Z)
    for s, (x, z) in zip((1, -1), (ring[0], ring[N - 1])):
        elf_tower(b, x, z, top(x, z), 8.0, 42, K, n=10, spire=20, balcony=True, base=-12)
    obox(b, Frame(0, gy - 4, GATE_Z, 0), -12, 12, 18, 26, -3, 3, WHITE, WALL)           # the arch's lintel
    obox(b, Frame(0, gy - 4, GATE_Z - 3.2, 0), -9, 9, 0, 18, -0.4, 0.4, PAINT, (0.1, 0.1, 0.11))
    for s in (-1, 1):                                                                   # the doors, open
        obox(b, Frame(s * 10.5, gy, GATE_Z - 1.0, s * 0.9), -4, 4, 0, 17, -0.5, 0.5, GOLD, (0.95, 0.8, 0.45))

    # --- the great stair, up the spur from the plain to the gate, with a landing and a lesser gate half-way
    z = GATE_Z + 4
    k = 0
    while True:
        y = top(0, z)
        if y < 3.0 or z > GATE_Z + STAIR_LEN + 4:
            break
        obox(b, Frame(0, y - 3.0, z, 0), -6.5, 6.5, 0, 3.4, -0.1, 3.3, WHITE, mul((0.92, 0.91, 0.87), 1.04 if k % 2 else 1.0))
        z += 3.2
        k += 1
    for s in (-1, 1):                                                                   # parapets along the stair
        ribbon_pts = [(s * 7.5, GATE_Z + 6 + j * 8) for j in range(int(STAIR_LEN / 8))]
        path_wall(b, ribbon_pts, top, 1.6, 1.2, WHITE, mul(WALL, 0.95))
    zm = GATE_Z + STAIR_LEN * 0.5
    ym = top(0, zm)
    for s in (-1, 1):
        cyl(b, s * 10, zm, 3.6, ym - 6, ym + 15, 8, WHITE, WALL, top=False)
        cone(b, s * 10, zm, 4.4, ym + 15, ym + 24, 8, PAINT, ROOFS[1])
    obox(b, Frame(0, ym, zm, 0), -11, 11, 11, 14, -1.6, 1.6, WHITE, WALL)
    # the road from the stair's foot across the plain toward the vale's way out
    zf = GATE_Z + STAIR_LEN
    ribbon(b, [(0, zf - 4), (2, zf + 60), (-6, zf + 130), (-18, E)], 8, ground, WHITE, (0.9, 0.88, 0.82), step=10)

    # --- the streets: rings of white houses with blue-grey roofs, rising toward the summit
    placed = []
    for tr in (0.36, 0.47, 0.58, 0.69, 0.8, 0.9):
        n = int(math.tau * 192 * tr / 17)
        a0 = rng.uniform(0, 1)
        for j in range(n):
            a = math.tau * (j + a0) / n + rng.uniform(-0.04, 0.04)
            if abs(math.atan2(math.sin(a), math.cos(a))) < 0.1:              # keep the main street clear
                continue
            r = rim_r(a) * tr
            x, z = r * math.sin(a) * 1.08, r * math.cos(a)
            if any(math.hypot(x - px, z - pz) < 13 for px, pz in placed):
                continue
            placed.append((x, z))
            w, d, h = rng.uniform(9, 13), rng.uniform(11, 16), rng.uniform(8, 13) + 6 * (1 - tr)
            f = Frame(x, top(x, z), z, a)
            if rng.random() < 0.12:
                elf_house(b, f, w + 2, d + 2, h + 2, K, turret=rng.choice((-1, 1)), balcony=False, base=-8)
                continue
            obox(b, f, -w / 2, w / 2, -8, h, -d / 2, d / 2, WHITE, mul(WALL, rng.uniform(0.94, 1.02)), top=False)
            hip(b, Frame(x, top(x, z) + h, z, a), w, d, 0, 34, PAINT, rng.choice(ROOFS), over=1.2)
    # towers among the streets
    for a, tr, h in ((0.8, 0.55, 58), (2.0, 0.62, 50), (2.9, 0.45, 64), (3.9, 0.6, 54), (4.8, 0.5, 60), (5.6, 0.66, 48),
                     (1.4, 0.74, 44), (3.4, 0.78, 46), (5.1, 0.8, 42)):
        r = rim_r(a) * tr
        x, z = r * math.sin(a) * 1.08, r * math.cos(a)
        elf_tower(b, x, z, top(x, z), 5.0, h, K, n=8, spire=h * 0.36, base=-8)
    for a, tr in ((1.1, 0.42), (4.3, 0.4)):
        r = rim_r(a) * tr
        x, z = r * math.sin(a) * 1.08, r * math.cos(a)
        elf_rotunda(b, x, z, top(x, z), 9, 12, K, base=-8)

    # --- the summit: the King's square, his house and tower, the fountains, the Two Trees
    ys = top(0, 0)
    cyl(b, 0, -6, 64, ys - 6, ys + 0.6, 24, WHITE, (0.97, 0.96, 0.93))                 # the paved square
    elf_tower(b, 0, -34, ys, 12.0, 136, K, n=12, spire=54, base=-6)                     # the King's tower
    # the King's court: a low wall round the summit with towers, open toward the gate
    ring2 = []
    for k in range(18):
        a = math.tau * (k + 0.5) / 18
        r = rim_r(a) * 0.31
        ring2.append((r * math.sin(a) * 1.08, r * math.cos(a)))
    path_wall(b, ring2, top, 8, 3.0, WHITE, WALL, closed=True, merlon=3.0, skip=(17,))
    for k, (x, z) in enumerate(ring2):
        if k % 3 == 1:
            elf_tower(b, x, z, top(x, z), 4.4, 26, K, n=8, spire=13, balcony=False, base=-8)
    elf_hall(b, Frame(0, ys, 0, 0), 30, 42, 21, K, rise=26)                              # the King's house
    for s in (-1, 1):
        elf_house(b, Frame(s * 31, ys, -10, 0), 14, 26, 13, K, turret=s, balcony=True)
        # the fountains: round basins of white stone, their jets white
        fx, fz = s * 16, 34
        cyl(b, fx, fz, 5.4, ys - 1, ys + 1.6, 12, WHITE, (0.98, 0.97, 0.95))
        cyl(b, fx, fz, 4.6, ys + 1.2, ys + 1.7, 12, PAINT, (0.42, 0.62, 0.74), top=True)
        cyl(b, fx, fz, 0.6, ys + 1.6, ys + 9, 6, WHITE, (1.0, 1.0, 1.0))
    # Glingal, the image of Laurelin, wrought of gold; Belthil, the image of Telperion, of silver
    tree(b, -30, ys + 0.6, 44, 22, 8.5, (1.0, 0.8, 0.36), trunk_col=(0.95, 0.78, 0.4), kind="round", mat=GOLD,
         trunk_mat=GOLD)
    tree(b, 30, ys + 0.6, 44, 22, 8.5, (0.96, 0.97, 1.0), trunk_col=(0.86, 0.87, 0.9), kind="round", mat=WHITE,
         trunk_mat=WHITE)

    # --- a few groves on Tumladen's lawns
    for _ in range(400):
        x, z = rng.uniform(-E + 40, E - 40), rng.uniform(-E + 40, E - 40)
        a, t = _polar(x, z)
        if t < 1.42 or abs(x) < 40 and z > 0:
            continue
        if fbm(x, z, 90, 2, 11.0) < 0.15:
            continue
        tree(b, x, top(x, z) - LIFT, z, rng.uniform(13, 20), rng.uniform(4.5, 7), rng.choice(GRASS),
             kind=rng.choice(["round", "tall"]))
    return b, (2 * E, 2 * E), ys + 136 + 54
