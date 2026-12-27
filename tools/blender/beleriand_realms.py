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
# ============================================================ the havens of the Falas
# ============================================================ the Dwarves of the Blue Mountains
def bar_en_danwedh():
    """Silm ch. 21 'Of Túrin Turambar', UT 'Narn i Chîn Húrin': Amon Rûdh, 'the Bald Hill', standing alone on the edge of the moors, 'a steep hill' whose head was crowned with
    grey rock, bare save for the red seregon that mantled the stone; its northern side a shelf before a sheer wall with the door of Mîm's halls, Bar-en-Danwedh, two old birches
    by it, a pool; the hidden stair climbing to it. Here the door looks +Z. Original design."""
    from waters import knoll
    b = B(9309)
    rng = b.rng
    GREY = (0.33, 0.32, 0.3)
    R = lambda a: 150 * (1 + 0.07 * math.sin(3 * a + 1) + 0.05 * math.sin(7 * a))          # noqa: E731

    def prof(t, a):
        y = 138 * (1 - smooth(0.2, 0.64, t)) + 30 * (1 - smooth(0.45, 1.0, t))              # a sheer head on a skirt of scree
        y += (1 - smooth(0.6, 0.9, t)) * smooth(0.1, 0.26, t) * 44 * (abs(fbm(260 * t * math.cos(a), 260 * t * math.sin(a), 34, 3, 5.0)) - 0.12)
        q = abs(math.atan2(math.sin(a - math.pi / 2), math.cos(a - math.pi / 2)))            # the shelf before the door
        if q < 0.6 and 0.25 < t < 0.5:
            y += (96 - y) * (1 - smooth(0.42, 0.6, q)) * smooth(0.25, 0.262, t) * (1 - smooth(0.44, 0.5, t))
        return y

    at = knoll(b, 0, 0, R, prof, base=-12, na=60, nr=20, rock=GREY, turf=(0.255, 0.285, 0.05), steep=0.8, seed=4.0)
    for _ in range(520):                                                      # the head: broken stone, and the seregon in its low red cushions among it
        a, t = rng.uniform(0, math.tau), 0.5 * math.sqrt(rng.random())
        x, z = R(a) * t * math.cos(a), R(a) * t * math.sin(a)
        y = at(x, z)
        if y < 92 or (abs(x) < 30 and 26 < z < 74):
            continue
        if rng.random() < 0.3 + 0.5 * smooth(110, 165, y) and fbm(x, z, 30, 2, 2.0) > -0.12:
            for _k in range(3):
                x1, z1 = x + rng.uniform(-6, 6), z + rng.uniform(-6, 6)
                ico(b, (x1, at(x1, z1) + 0.8, z1), rng.uniform(2.4, 4.6), PAINT, mul(rng.choice([(0.4, 0.03, 0.04), (0.5, 0.05, 0.06), (0.3, 0.025, 0.035), (0.14, 0.17, 0.05)]), rng.uniform(0.8, 1.2)), squash=(1.25, 0.55, 1.25), jitter=0.24)
        else:
            ico(b, (x, y, z), rng.uniform(4, 11), ROCK, mul(GREY, rng.uniform(0.75, 1.25)), squash=(1, 1.3, 1), jitter=0.28)
    zd = 40.0
    f = Frame(0, 95, zd, 0)                                                   # the door in the wall, dark, a lamp within
    b.face([f(-9, -2, 1.5), f(9, -2, 1.5), f(9, 12, 1.5), f(5, 18, 1.5), f(-5, 18, 1.5), f(-9, 12, 1.5)], PAINT, (0.012, 0.01, 0.01), d=(0, 0, 1))
    for s in (-1, 1):
        obox(b, f, s * 10.5 - 2.4, s * 10.5 + 2.4, -4, 15, -8, 4, ROCK, mul(GREY, 1.2))
    obox(b, f, -13, 13, 15, 21, -10, 5, ROCK, mul(GREY, 1.3))
    b.face([f(-2.4, 0, 1.8), f(2.4, 0, 1.8), f(1.6, 7, 1.8), f(-1.6, 7, 1.8)], PAINT, (0.98, 0.86, 0.5), d=(0, 0, 1))
    for x in (-24, 26):                                                       # the birches of the shelf
        y = at(x, 58)
        beam(b, (x, y - 2, 58), (x + 1, y + 26, 58), 1.5, PAINT, (0.66, 0.64, 0.58))
        for k in range(5):
            ico(b, (x + rng.uniform(-6, 6), y + 20 + 3.4 * k, 58 + rng.uniform(-5, 5)), rng.uniform(5, 7.5), PAINT, rng.choice([(0.25, 0.34, 0.09), (0.4, 0.38, 0.06)]), squash=(1, 0.8, 1), jitter=0.2)
    for k in range(26):                                                       # the hidden stair, turn by turn
        t = k / 25
        a = math.pi / 2 - 0.5 - 2.6 * (1 - t)
        r = 66 + 66 * (1 - t)
        x, z = r * math.cos(a), r * math.sin(a)
        obox(b, Frame(x, at(x, z), z, -a), -4, 4, -3, 1.5, -5, 5, ROCK, mul((0.44, 0.42, 0.37), rng.uniform(0.85, 1.15)))
    for _ in range(90):                                                       # fallen stone, thorn and stunted trees about its foot
        a, q = rng.uniform(0, math.tau), rng.uniform(0.66, 1.18)
        x, z = R(a) * q * math.cos(a), R(a) * q * math.sin(a)
        y, t = max(0.0, at(x, z)) if q < 1 else 0.0, rng.random()
        if t < 0.5:
            ico(b, (x, y + 1, z), rng.uniform(3, 8), ROCK, mul(GREY, rng.uniform(0.75, 1.25)), squash=(1, 0.8, 1), jitter=0.26)
        elif t < 0.75:
            ico(b, (x, y + 1.5, z), rng.uniform(3.5, 6), PAINT, rng.choice([(0.1, 0.15, 0.04), (0.19, 0.2, 0.05), (0.42, 0.035, 0.03)]), squash=(1.2, 0.7, 1.2), jitter=0.2)
        else:
            tree(b, x, y, z, rng.uniform(15, 23), rng.uniform(6, 8.5), rng.choice([(0.3, 0.38, 0.22), (0.36, 0.4, 0.24)]))
    b.ao = {"reach": 12}
    return b, (400, 400), 170


DARKWOOD = (0.26, 0.18, 0.11)
TIMBER_C, THATCH_C = (0.62, 0.46, 0.32), (0.84, 0.74, 0.5)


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
    cols = [(0.15, 0.085, 0.035), (0.4, 0.27, 0.035), (0.13, 0.21, 0.03), (0.2, 0.13, 0.045), (0.44, 0.3, 0.04)]
    hedge = (0.13, 0.2, 0.06)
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
    Nargothrond, a league to the east'. A great round hill raised by hand and long since grown with grass: a path winds up it
    behind a low kerb of grey stone; on the flat crown a ring-wall, a slender watch-tower and Finrod's banner. Original design."""
    b = B(9326)
    rng = b.rng
    E, R0, H = 180.0, 122.0, 62.0
    TURNS = 1.75
    A0 = 0.0                                                                  # the path starts at the front (+Z)

    def body(r):
        t = max(0.0, min(1.0, (r - 22) / (R0 - 22)))
        return H * (1 - t) ** 1.12 * (1 - 0.18 * math.sin(math.pi * t))

    def path_r(q):
        return R0 - 2 - (R0 - 26) * q                                         # q: 0 at the foot, 1 at the crown

    def raw(x, z):
        r = math.hypot(x, z)
        return body(r) + 1.1 * fbm(x, z, 34, 3, 1.0) * smooth(24, 50, r) * smooth(E, 140, r) + 0.6

    def paint(x, z, y, n):
        v = 0.88 + 0.16 * fbm(x, z, 26, 3, 2.0)
        return GRASSP, mul((0.62, 0.74, 0.46), v * (0.86 + 0.14 * n.y))
    radial(b, 0, 0, E, 0, 48, raw, paint, rings=[0, 11, 21, 27, 36, 46, 57, 68, 80, 92, 104, 114, 122, 134, 150, 166, E])
    WC = (0.62, 0.58, 0.52)
    n = int(TURNS * 44)
    P = []
    for i in range(n + 1):
        q = i / n
        a, r = A0 + TURNS * math.tau * q, path_r(q)
        P.append((a, r, raw(r * math.sin(a), r * math.cos(a)) + 0.9))
    for (a0, r0, y0), (a1, r1, y1) in zip(P[:-1], P[1:]):                       # the path cut into the slope, its outer kerb a low wall
        at = lambda a, r, y: (r * math.sin(a), y, r * math.cos(a))              # noqa: E731
        b.face([at(a0, r0 - 4, y0 + 0.6), at(a0, r0 + 3.4, y0 + 0.2), at(a1, r1 + 3.4, y1 + 0.2), at(a1, r1 - 4, y1 + 0.6)], PAINT, mul((0.5, 0.42, 0.27), 0.94 + 0.12 * rng.random()), d=(0, 1, 0))
        am, rm = (a0 + a1) / 2, (r0 + r1) / 2
        obox(b, Frame((rm + 4.2) * math.sin(am), (y0 + y1) / 2 - 0.4, (rm + 4.2) * math.cos(am), am), -r0 * (a1 - a0) / 2 - 0.4, r0 * (a1 - a0) / 2 + 0.4, -6.5, 1.5, -0.9, 0.9, WHITE, mul(WC, 0.92 + 0.14 * rng.random()))
    K = Elf(**{**NOLDOR, "wall_col": (0.88, 0.82, 0.73), "roof_col": (0.06, 0.13, 0.13)})
    top = raw(0, 0) + 0.4
    ring = [(20 * math.sin(math.tau * (k + 0.5) / 12), 20 * math.cos(math.tau * (k + 0.5) / 12)) for k in range(12)]
    path_wall(b, ring, lambda x, z: top - 1, 4.4, 1.6, WHITE, K.wall_col, closed=True, merlon=0.9, skip={8})
    cyl(b, 0, 0, 19, top - 2, top + 0.3, 12, WHITE, mul(WC, 1.1))
    elf_tower(b, -4, -3, top, 5.2, 36, K, n=8, spire=17)
    elf_pavilion(b, 9, 6, top, 4.4, 6, K)
    obox(b, Frame(9, top, -9, 0), -0.4, 0.4, 0, 24, -0.4, 0.4, PAINT, (0.24, 0.16, 0.08))      # Finrod's banner
    obox(b, Frame(13, top + 16, -9, 0), -4, 4, 0, 7, -0.2, 0.2, PAINT, (0.06, 0.12, 0.13))
    obox(b, Frame(13, top + 18, -9, 0), -4, 4, 0, 1.2, -0.3, 0.3, PAINT, (0.72, 0.48, 0.13))
    for _ in range(120):                                                   # the woods about its foot; thorns and young trees on its sides
        a, r = rng.uniform(0, math.tau), rng.uniform(40, 172)
        x, z = r * math.sin(a), r * math.cos(a)
        if abs(x) < 14 and z > 100 or any(abs(r - pr) < 9 and abs((a - pa + math.pi) % math.tau - math.pi) < 0.12 for pa, pr, _y in P):
            continue
        far = r > 126
        if not far and rng.random() < 0.55:
            continue
        tree(b, x, raw(x, z), z, *((rng.uniform(14, 20), rng.uniform(5, 8)) if far else (rng.uniform(6, 9), rng.uniform(2.6, 3.8))), rng.choice(OAKS))
    b.ao = {"reach": 14}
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
