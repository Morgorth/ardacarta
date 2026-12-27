"""Hero pieces of Númenor in the Second Age (SA 1600, the One Ring forged; SA 3300, Sauron in Númenor): the Meneltarma (meneltarma.py)
and its Hallow of Eru, Armenelos the City of the Kings, the havens of Rómenna, Andúnië and Eldalondë, Calmindon on Tol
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

from make_map_free import Elf, Frame, GRASSP, PAINT, ROCK, beam, cyl, fbm, ico, mul, revolve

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


# ============================================================ Armenelos
# ============================================================ the havens
# ============================================================ the towns and houses
def _downs(x, z):
    return 6 * fbm(x, z, 120, 3, 1.0) + 4 * fbm(x, z, 50, 2, 6.0)


# ============================================================ Middle-earth: Vinyalondë
# ============================================================ kits
def _strips(b, rng, ground, cx, cz, yaw, n, sw, L, lift=2.2):
    """Tilled strips, ploughed, green and ripe by turns, raised a little and banked about with a low hedge (the map's
    own ground then does not cover them)."""
    cols = [(0.15, 0.085, 0.035), (0.4, 0.27, 0.035), (0.13, 0.21, 0.03), (0.2, 0.13, 0.045), (0.44, 0.3, 0.04)]
    hedge = (0.13, 0.2, 0.06)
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


# ============================================================ Middle-earth: Ost-in-Edhil
