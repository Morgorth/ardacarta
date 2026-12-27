"""Hero pieces of Aman in the Years of the Trees: the works of the Eldar, and the places of their griefs. Tirion upon
Túna with the Mindon Eldaliéva and the White Tree, Alqualondë the Haven of the Swans, Formenos in the northern hills,
the house of Ingwë on Taniquetil's shoulder, Celeborn the White Tree of Tol Eressëa, Ungoliant's ravine in Avathar, the
rock in Araman where the Doom of the Noldor was spoken, and the halls of Nienna on the shore of the Outer Sea.

Run headless (alone, or listed from a make_map_*.py catalog):
  "C:\\Program Files\\Blender Foundation\\Blender 5.3\\blender.exe" -b --factory-startup \\
      -P tools/blender/aman_eldar.py -- --out <dir> --preview <dir> [--only id,id]

Same conventions and helpers as make_map_free.py: real metres, +Y up, origin at the ground centre, the front (gate,
sea, low ground) toward +Z, a base below y=0, one mesh a piece, at most 4 materials.

Every design is original and drawn from the text only (cited in each docstring and in the catalog notes: The
Silmarillion's Valaquenta and Quenta Silmarillion, the Akallabêth); nothing is copied from maps, films, games or
paintings.
"""
import math
import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_map_free as F  # noqa: E402
from make_map_free import (AUTUMN, B, Elf, Frame, GLOW, GOLD, GRASSP, LIFT, PAINT, ROCKP, STONE, WHITE, beam, bole,  # noqa: E402
                           circle, cone, cyl, elf_arcade, elf_hall, elf_house, elf_pavilion, elf_tower, faded, fbm,
                           field, frustum, house2, ico, mul, obox, path_wall, prism, quay, radial, revolve, smooth,
                           tree, win)
from numenor_pieces import dome  # noqa: E402

# Palettes. Colours in PAINT are linear; a flat face of paint bluer than it is red by 0.15 is water to the atlas
# (settlements.js), so the pale blues here stay under that, and the strong blues go on upright faces only.
TW = (0.97, 0.97, 0.95)                                        # Tirion's white walls
TS = [(0.37, 0.44, 0.5), (0.43, 0.5, 0.56), (0.33, 0.4, 0.46), (0.48, 0.54, 0.59)]      # its roofs, silver-blue slate
SILVER = (0.88, 0.9, 0.93)
CRYSTAL_T = (0.86, 0.95, 0.97)                                 # crystal: the treads (flat: barely blue)
CRYSTAL_R = (0.42, 0.72, 0.95)                                 # crystal: risers and sides (upright)
LAMP_SILVER = (0.93, 0.97, 1.0)
LAMP_GOLD = (1.0, 0.78, 0.32)
BLOOM = [(1.0, 1.0, 0.98), (0.95, 0.96, 0.98), (1.0, 0.97, 0.94)]
SEA = (0.16, 0.34, 0.42)
GREENS = [(0.36, 0.52, 0.24), (0.30, 0.46, 0.22), (0.42, 0.56, 0.26), (0.27, 0.42, 0.25)]
PINES = [(0.22, 0.36, 0.22), (0.2, 0.32, 0.2), (0.25, 0.4, 0.24)]
YEW = [(0.15, 0.28, 0.15), (0.13, 0.25, 0.14), (0.17, 0.3, 0.16)]
PEARL_W = [(1.0, 1.0, 0.99), (1.0, 0.97, 0.95), (0.96, 0.98, 1.0)]
PEARL_D = [[(1.0, 0.74, 0.74), (1.0, 0.93, 0.9)],               # shell domes: rose,
           [(0.66, 0.84, 1.0), (0.93, 0.97, 1.0)],              # a blue sheen (their crowns are pointed, never flat),
           [(1.0, 0.98, 0.93), (0.84, 0.88, 0.9)],              # pearl,
           [(1.0, 0.9, 0.7), (1.0, 0.97, 0.9)]]                 # a warm gleam
GEMS = [(1.0, 1.0, 1.0), (0.78, 0.92, 1.0), (0.8, 1.0, 0.9), (1.0, 0.8, 0.9), (1.0, 0.95, 0.7), (0.96, 0.97, 0.99)]
LAWN = (0.6, 0.745, 0.42)                                       # (paint's greens are darkened: this comes out a lawn)


# Model-space spots the atlas may want (lights, calm water), filled in as the pieces are built: (x, y, z) metres.
SPOTS = {}


# ============================================================ shared parts
def two_sided(b, pts, mat, col, col2=None):
    b.face(pts, mat, col)
    b.face(pts[::-1], mat, col2 if col2 is not None else col)


def parapet(b, pts, y, h, thick, col, mat=WHITE):
    """A low wall along [(x, z)] on a level floor at y."""
    for a, e in zip(pts[:-1], pts[1:]):
        L = math.hypot(e[0] - a[0], e[1] - a[1])
        f = Frame((a[0] + e[0]) / 2, y, (a[1] + e[1]) / 2, math.atan2(e[0] - a[0], e[1] - a[1]))
        obox(b, f, -thick / 2, thick / 2, -0.5, h, -L / 2 - thick / 2, L / 2 + thick / 2, mat, col)


def gem(b, x, y, z, r, col, mat=PAINT, n=4, tall=1.3):
    """A faceted jewel: two pyramids base to base."""
    revolve(b, x, y, z, [(0, -r * 0.7), (r, 0), (0, r * tall)], n, mat, col, shade=0.16)


def lamp(b, x, y, z, h=8.0, r=1.7, col=LAMP_GOLD, post=(0.9, 0.9, 0.88)):
    """A lamp on a slender post: a small warm point."""
    cyl(b, x, z, 0.4, y - 1.5, y + h, 4, WHITE, post, top=False)
    gem(b, x, y + h + r * 0.6, z, r, col, n=5, tall=1.1)


def turret(b, x, z, y0, r, h, roof_col, n=8, base=-8.0, wall_col=TW, wall=WHITE, sweep=3.4):
    """A slim round turret: a tapering shaft, a corbelled band, a pointed cap."""
    frustum(b, circle(x, z, r, n), circle(x, z, r * 0.86, n), y0 + base, y0 + h, wall, wall_col, top=False)
    revolve(b, x, y0 + h, z, [(r * 0.86, -1.4), (r * 1.12, 0), (r * 1.12, 1.2), (r * 0.8, 1.2)], n, wall,
            mul(wall_col, 1.03))
    revolve(b, x, y0 + h + 1.2, z, [(r * 1.0, 0), (r * 0.5, r * sweep * 0.3), (r * 0.16, r * sweep * 0.72),
                                     (0, r * sweep)], n, PAINT, roof_col, shade=0.16)
    return y0 + h + 1.2 + r * sweep


def shell_dome(b, x, y, z, r, cols, n=7, rise=0.95, flute=0.16, levels=3, phase=0.0, mat=PAINT, peak=1.32):
    """A dome fluted like a scallop shell: ribs and hollows by turns from the eaves to a pointed crown, the flutes
    in two tints of pearl by turns."""
    m = 2 * n
    rings = []
    for k in range(levels):
        a = k / levels * math.pi / 2
        rr, yy = r * math.cos(a), y + r * rise * math.sin(a)
        rings.append([(x + rr * (1 - flute * (j % 2)) * math.cos(phase + math.tau * j / m), yy,
                       z + rr * (1 - flute * (j % 2)) * math.sin(phase + math.tau * j / m)) for j in range(m)])
    apex = (x, y + r * rise * peak, z)
    cen = (x, y - r * 0.2, z)
    for k in range(levels):
        for j in range(m):
            j2 = (j + 1) % m
            col = mul(cols[((j + 1) // 2) % n % len(cols)], (1.0 if j % 2 == 0 else 0.9) * (0.94 + 0.03 * k))
            if k == levels - 1:
                q = [rings[k][j], rings[k][j2], apex]
            else:
                q = [rings[k][j], rings[k][j2], rings[k + 1][j2], rings[k + 1][j]]
            b.face(q, mat, col, away=cen)


def great_white_tree(b, x, y, z, h, rng, limbs=3):
    """A White Tree in flower (Galathilion of Tirion, Celeborn of Eressëa; Silm: Of Eldamar): a pale silver-grey
    trunk forking into great limbs, each bough ending in a mass of white blossom, a little dark leaf beneath."""
    bark = (0.8, 0.8, 0.78)
    revolve(b, x, y - 2, z, [(h * 0.08, 0), (h * 0.05, 2 + h * 0.06), (h * 0.038, 2 + h * 0.24),
                             (h * 0.033, 2 + h * 0.4)], 7, PAINT, bark, shade=0.22)
    fork = Vector((x, y + h * 0.38, z))
    a0 = rng.uniform(0, math.tau)
    tips = []
    for i in range(limbs):
        a = a0 + math.tau * i / limbs + rng.uniform(-0.12, 0.12)
        mid = Vector((x + h * 0.17 * math.cos(a), y + h * 0.56, z + h * 0.17 * math.sin(a)))
        bole(b, fork, mid, h * 0.028, h * 0.018, PAINT, bark, n=5)
        for da, rr, yy in ((-math.pi / limbs * 0.5, 0.38, 0.64), (math.pi / limbs * 0.5, 0.36, 0.69), (0.0, 0.2, 0.83)):
            a2 = a + da + rng.uniform(-0.08, 0.08)
            tip = Vector((x + h * rr * math.cos(a2), y + h * (yy + rng.uniform(-0.02, 0.02)), z + h * rr * math.sin(a2)))
            bole(b, mid, tip, h * 0.016, h * 0.008, PAINT, bark, n=4)
            tips.append((tip, a2, rr))
    for k, (tip, a2, rr) in enumerate(tips):                               # each bough's blossom: a cluster of lobes
        r = h * (0.132 if rr > 0.3 else 0.15) * rng.uniform(0.94, 1.08)
        c = Vector((tip.x, tip.y + r * 0.3, tip.z))
        ico(b, tuple(c), r * 0.72, PAINT, BLOOM[k % 3], squash=(1.1, 0.72, 1.1), jitter=0.14)
        for j in range(4):
            aa = a2 + math.tau * j / 4 + rng.uniform(-0.3, 0.3)
            o = Vector((math.cos(aa) * r * 0.62, rng.uniform(-0.18, 0.22) * r, math.sin(aa) * r * 0.62))
            ico(b, tuple(c + o), r * rng.uniform(0.44, 0.56), PAINT, BLOOM[(k + j) % 3], squash=(1.0, 0.78, 1.0),
                jitter=0.16)
        if rr > 0.3 and k % 2 == 0:                                         # leaves under the blossom
            ico(b, (tip.x - h * 0.06 * math.cos(a2), tip.y - r * 0.3, tip.z - h * 0.06 * math.sin(a2)), r * 0.62, PAINT,
                (0.5, 0.7, 0.5), squash=(1.2, 0.5, 1.2), jitter=0.15)
    top = Vector((x, y + h * 0.92, z))
    ico(b, tuple(top), h * 0.1, PAINT, BLOOM[0], squash=(1.15, 0.72, 1.15), jitter=0.14)
    for j in range(3):
        aa = a0 + math.tau * j / 3
        ico(b, (x + h * 0.07 * math.cos(aa), y + h * 0.89, z + h * 0.07 * math.sin(aa)), h * 0.065, PAINT,
            BLOOM[(j + 1) % 3], squash=(1.0, 0.8, 1.0), jitter=0.16)
    for j in range(5):                                                       # roots flaring into the mound
        aa = a0 + math.tau * (j + 0.5) / 5
        bole(b, Vector((x, y + h * 0.04, z)), Vector((x + h * 0.13 * math.cos(aa), y - 1.2, z + h * 0.13 * math.sin(aa))),
             h * 0.03, h * 0.012, PAINT, bark, n=4)
    for j in range(14):                                                      # a few fallen petals about its foot
        aa, rr_ = rng.uniform(0, math.tau), rng.uniform(h * 0.12, h * 0.4)
        ico(b, (x + rr_ * math.cos(aa), y + 0.3, z + rr_ * math.sin(aa)), h * 0.012, PAINT, BLOOM[j % 3],
            squash=(1.4, 0.3, 1.4), jitter=0.1)


def banner(b, x, y, z, h, w, col, yaw=0.6, band=LAMP_GOLD, pole=(0.3, 0.26, 0.22)):
    """A banner on a pole, flying toward `yaw`, a band of another colour along its head."""
    cyl(b, x, z, 0.45, y, y + h, 4, PAINT, pole, top=True)
    f = Frame(x, 0, z, yaw)
    fh = w * 0.62
    a0, a1 = f(0, y + h, 0.4), f(0, y + h - fh * 0.3, 0.4)
    e0, e1 = f(1.2, y + h - 0.06 * w, 0.4 + w), f(1.2, y + h - fh * 0.3 - 0.05 * w, 0.4 + w)
    two_sided(b, [a0, e0, e1, a1], PAINT, band, mul(band, 0.8))
    c1, g1 = f(0, y + h - fh, 0.4), f(1.6, y + h - fh - 0.03 * w, 0.4 + w * 0.94)
    two_sided(b, [a1, e1, g1, c1], PAINT, col, mul(col, 0.75))


# ============================================================ Tirion upon Túna
TUNA_R = 380.0                                      # the piece's rim: 760 m across
TUNA_FOOT = 350.0                                   # the hill's foot; flat beyond (the map's own ground shows there)
RT = (46.0, 82.0, 118.0, 154.0)                     # the rims: the great square, the upper, middle and lowest terraces
YT = (206.0, 188.0, 170.0, 152.0)                   # their floors (each terrace wall 18 m, the city wall 24 m)
T_WALL = 2.5                                        # a terrace wall's batter in plan
T_HILL = RT[3] + 3.0                                # where the green hill begins, under the city wall
T_BROW = 128.0                                      # the hill's brow at the city wall's foot
MINDON = (0.0, -16.0)                               # the Mindon Eldaliéva on the square
GALATHILION = (0.0, 23.0)                           # the White Tree before it


def crystal_box(b, x0, x1, y0, y1, z0, z1, k=0):
    """A block of crystal: its top pale, its upright faces glassy blue; open behind (the next step stands there)."""
    b.face([(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], PAINT, mul(CRYSTAL_T, 1.0 if k % 2 else 0.88),
           d=(0, 1, 0))
    b.face([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], PAINT, CRYSTAL_R, d=(0, 0, 1))
    b.face([(x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)], PAINT, mul(CRYSTAL_R, 0.78), d=(-1, 0, 0))
    b.face([(x1, y0, z0), (x1, y0, z1), (x1, y1, z1), (x1, y1, z0)], PAINT, mul(CRYSTAL_R, 0.9), d=(1, 0, 0))


def crystal_flight(b, zt, yt, zb, yb, hw, n, floor, x=0.0):
    """A built flight of crystal steps down from (zt, yt) to (zb, yb), toward +Z; floor: the level it stands on."""
    run, rise = (zb - zt) / n, (yt - yb) / n
    for k in range(n):
        za, zc = zt + k * run, zt + (k + 1) * run
        y = yt - k * rise
        crystal_box(b, x - hw, x + hw, floor - 3, y, za, zc, k)


def crystal_spire(b, x, y, z, h, r=1.8):
    """A standing crystal: a tall glassy point, a silver light at its tip (light itself: it shines by night)."""
    revolve(b, x, y - 3, z, [(r, 0), (r * 0.8, 3 + h * 0.6), (0, 3 + h)], 5, PAINT, CRYSTAL_R, shade=0.3)
    gem(b, x, y + h + r * 0.5, z, r * 0.9, LAMP_SILVER, mat=GLOW, n=4)


def mindon(b, x, z, y0, K):
    """The Mindon Eldaliéva, the Tower of Ingwë (Silm: Of Eldamar): the highest tower of Tirion, slender and white,
    in three diminishing stages with galleries; at its top a great silver lamp held in a crown of white prongs, seen
    from every side and from above (in the glow material: it shines by night). Returns the lamp's height."""
    n = 10
    w = (1.0, 1.0, 0.99)
    revolve(b, x, y0 - 4, z, [(16.5, 0), (16.5, 6.5), (14.0, 6.5), (14.0, 10.0), (11.5, 10.0)], n, WHITE, mul(w, 0.97))
    y = y0 + 6.0
    ap = math.cos(math.pi / n)
    for ra, rb, h in ((10.0, 8.2, 74.0), (7.4, 6.0, 56.0), (5.4, 4.4, 38.0)):
        frustum(b, circle(x, z, ra, n), circle(x, z, rb, n), y, y + h, WHITE, w, top=False)
        for k in range(0, n, 2):
            a = math.tau * (k + 0.5) / n
            o, t = Vector((math.cos(a), 0, math.sin(a))), Vector((-math.sin(a), 0, math.cos(a)))

            def at(s, yy, o=o, t=t, ra=ra, rb=rb, y=y, h=h):
                return Vector((x, yy, z)) + o * ((ra + (rb - ra) * (yy - y) / h) * ap + 0.12) + t * s
            for f0, f1 in ((0.2, 0.34), (0.5, 0.7)):
                win(b, at, -0.7, 0.7, y + h * f0, y + h * f1, K, o)
        y += h
        rc = rb * 1.6
        revolve(b, x, y, z, [(rb, -rb * 0.9), (rc, 0), (rc, 1.8), (rc - 0.5, 2.8), (rb * 0.9, 2.8)], n, WHITE,
                mul(w, 1.03))
        y += 1.0
    for k in range(6):                                                       # the crown of prongs that holds the lamp
        a = math.tau * k / 6
        bole(b, (x + 3.8 * math.cos(a), y + 1.4, z + 3.8 * math.sin(a)), (x + 7.6 * math.cos(a), y + 11.0, z + 7.6 * math.sin(a)),
             0.8, 0.3, WHITE, w, n=4)
    yl = y + 10.0
    revolve(b, x, yl, z, [(0, -7.6), (7.4, 0), (4.6, 5.0), (0, 7.0)], 8, GLOW, LAMP_SILVER, shade=0.08)   # the silver lamp
    cone(b, x, z, 0.9, yl + 6.4, yl + 20, 5, PAINT, SILVER)
    return yl


# ============================================================ Alqualondë
A_E = 380.0
A_WL = 2.0
A_BC = (0.0, 100.0)                 # the calm basin's centre
A_BZ = 0.85                         # the basin: an oval, its radius along Z this much of its radius along X (150 m)
A_ARCH_Z = 256.0                    # the arch of living rock at the harbour's mouth


def _au(x, z):
    """Distance from the basin's centre, in the oval's own measure (m along X)."""
    return math.hypot(x - A_BC[0], (z - A_BC[1]) / A_BZ)


def _aphi(x, z):
    """Bearing from the basin's centre in degrees, 0 = straight out to sea, 180 = inland."""
    return abs(math.degrees(math.atan2(x - A_BC[0], (z - A_BC[1]) / A_BZ)))


def _alq_shore(x):
    """The open shore either side of the haven: z of the land's edge."""
    return 12.0 - 0.00042 * x * x


def _alq_raw(x, z):
    u = _au(x, z)
    phi = _aphi(x, z)
    floor = A_WL - 7.0
    zs = _alq_shore(x)
    # the land: low by the water, rising behind the basin like the tiers of a theatre
    y = 4.2 + 1.0 * fbm(x, z, 50, 3, 2.0) + (30 * smooth(172, 340, u) * smooth(0, 130, zs - z)
                                            * smooth(0, 130, min(A_E - abs(x), A_E + z)))
    y += (floor - y) * smooth(zs - 16, zs + 20, z) * smooth(205, 236, u)
    # the two arms of rock that hold the harbour, meeting at the arch
    arm = 1 - smooth(116, 130, phi)
    bump = smooth(151, 178, u) * (1 - smooth(196, 234, u))
    hgt = 31 + 12 * fbm(x, z, 38, 3, 6.0) + 12 * smooth(150, 60, abs(x)) * smooth(150, 230, z)
    y = max(y, floor + (hgt - floor) * bump * arm)
    y = floor + (y - floor) * smooth(146, 153, u)                            # the basin
    y += (floor - y) * (1 - smooth(36, 60, abs(x))) * smooth(150, 190, z)     # the channel under the arch
    return y


def rock_arch(b, cx, z, span, y0, rise, rng, col, S=16, n=7):
    """An arch of living rock: a rough limb swept from foot to foot, thick at the feet and worn thin at the crown."""
    rings, cens = [], []
    for i in range(S + 1):
        t = math.pi * i / S
        px, py = cx - span * math.cos(t), y0 + rise * math.sin(t)
        tx, ty = span * math.sin(t), rise * math.cos(t)
        L = math.hypot(tx, ty)
        nx, ny = -ty / L, tx / L
        a, d = 18 - 8.5 * math.sin(t), 27 - 10 * math.sin(t)
        ring = []
        for j in range(n):
            q = math.tau * j / n
            k = 1 + rng.uniform(-0.2, 0.2)
            ring.append(Vector((px + nx * a * k * math.cos(q), py + ny * a * k * math.cos(q), z + d * k * math.sin(q))))
        rings.append(ring)
        cens.append(Vector((px, py, z)))
    for i in range(S):
        mid = (cens[i] + cens[i + 1]) / 2
        for j in range(n):
            j2 = (j + 1) % n
            q = [rings[i][j], rings[i][j2], rings[i + 1][j2], rings[i + 1][j]]
            fc = sum(q, Vector()) / 4
            up = (fc - mid).normalized().y
            b.face(q, ROCKP, mul(col, 0.74 + 0.26 * up + 0.05 * math.sin(i * 1.7 + j)), away=mid)


def pearl_tower(b, x, z, y0, r, h, rng, base=-6.0):
    """A slender tower of the Teleri: a pearl-white shaft, a gallery, a small shell dome, and a lamp above it."""
    col = PEARL_W[0]
    n = 8
    frustum(b, circle(x, z, r, n), circle(x, z, r * 0.84, n), y0 + base, y0 + h, WHITE, col, top=False)
    revolve(b, x, y0 + h, z, [(r * 0.84, -r * 0.8), (r * 1.3, 0), (r * 1.3, 1.3), (r * 0.8, 1.3)], n, WHITE, mul(col, 1.03))
    cyl(b, x, z, r * 0.74, y0 + h + 1.3, y0 + h + 1.3 + r * 1.1, n, WHITE, col, top=False)
    yd = y0 + h + 1.3 + r * 1.1
    shell_dome(b, x, yd, z, r * 0.98, rng.choice(PEARL_D), n=6, rise=1.1)
    gem(b, x, yd + r * 1.45 + 2.2, z, 2.1, LAMP_GOLD, n=5)
    return yd + r * 1.45 + 4.5


def swan_boat(b, x, y, z, yaw, L, sail=True):
    """A ship of the Teleri (Silm: Of Eldamar): made in the likeness of a swan, all white: a long hull with a white
    deck, the swan's neck and head high at the prow with a beak of gold, the wings folded along the quarters, a tail
    at the stern; a gold strake, one mast and a white sail."""
    f = Frame(x, y, z, yaw)
    Bm = L * 0.125
    hull = (1.0, 1.0, 0.99)
    gold = (1.0, 0.72, 0.2)
    st = [(-0.5, 0.0, 4.8), (-0.4, 0.5, 3.3), (-0.22, 0.9, 2.6), (0.0, 1.0, 2.3), (0.24, 0.88, 2.6), (0.4, 0.5, 3.6),
          (0.5, 0.0, 5.4)]
    rows = []
    for a, hb, sheer in st:
        w = a * L
        rows.append([f(-Bm * hb, sheer, w), f(-Bm * hb * 0.8, -0.2, w), f(0, -1.4 * max(hb, 0.15), w),
                     f(Bm * hb * 0.8, -0.2, w), f(Bm * hb, sheer, w)])
    cen = f(0, 0.5, 0)
    for i in range(len(rows) - 1):
        for j in range(4):
            b.face([rows[i][j], rows[i][j + 1], rows[i + 1][j + 1], rows[i + 1][j]], PAINT,
                   mul(hull, 0.88 + 0.1 * (j in (0, 3))), away=cen)
        b.face([rows[i][0], rows[i + 1][0], rows[i + 1][4], rows[i][4]], PAINT, (0.92, 0.9, 0.84), d=(0, 1, 0))
        for j in (0, 4):
            beam(b, rows[i][j] + Vector((0, 0.15, 0)), rows[i + 1][j] + Vector((0, 0.15, 0)), 0.38, PAINT, gold)
    s = L / 50
    neck = [(0.5 * L - 1.0, 4.6), (0.5 * L + 2.4 * s, 9.0 * s), (0.5 * L + 3.4 * s, 13.5 * s), (0.5 * L + 1.9 * s, 17.4 * s),
            (0.5 * L - 0.9 * s, 19.0 * s)]
    for k, ((w0, y0), (w1, y1)) in enumerate(zip(neck[:-1], neck[1:])):
        bole(b, f(0, y0, w0), f(0, y1, w1), (1.9 - 0.25 * k) * s + 0.3, (1.65 - 0.25 * k) * s + 0.25, PAINT, hull, n=6)
    hw, hy = neck[-1]
    ico(b, tuple(f(0, hy + 0.2, hw + 0.8 * s)), 1.7 * s + 0.4, PAINT, hull, squash=(0.85, 0.85, 1.25), jitter=0.02)
    bole(b, f(0, hy, hw + 2.2 * s + 0.4), f(0, hy - 0.9 * s, hw + 5.2 * s + 0.8), 0.6 * s + 0.15, 0.06, PAINT, gold, n=4)
    for sd in (-1, 1):                                                       # the folded wings
        wing = [f(sd * Bm * 0.92, 2.4, 0.04 * L), f(sd * Bm * 0.95, 2.8, -0.36 * L), f(sd * Bm * 0.7, 9.5 * s + 1, -0.56 * L),
                f(sd * Bm * 1.2, 7.0 * s + 1, -0.2 * L)]
        two_sided(b, wing, PAINT, hull, mul(hull, 0.86))
    bole(b, f(0, 4.6, -0.5 * L + 0.6), f(0, 8.0 * s + 2.4, -0.5 * L - 3.4 * s), 1.0 * s + 0.3, 0.1, PAINT, hull, n=5)
    if not sail:
        return
    mh = L * 0.6
    p = f(0, 0, 0.06 * L)
    cyl(b, p.x, p.z, 0.35 + L * 0.006, y + 1.0, y + mh, 6, PAINT, (0.86, 0.84, 0.78), top=False)
    gem(b, p.x, y + mh + 1.2, p.z, 1.0 + L * 0.008, gold, n=4)
    sw, y_lo, y_hi = L * 0.44, L * 0.17, mh * 0.94
    grid = []
    for i in range(4):
        v = i / 3
        ww = sw * (1.0 - 0.2 * v)
        grid.append([f(ww * (u - 0.5), y_lo + (y_hi - y_lo) * v,
                       0.06 * L + 1.0 + L * 0.07 * math.sin(math.pi * u) * math.sin(math.pi * (0.15 + 0.7 * v)))
                     for u in (0.0, 0.25, 0.5, 0.75, 1.0)])
    for i in range(3):
        for j in range(4):
            q = [grid[i][j], grid[i][j + 1], grid[i + 1][j + 1], grid[i + 1][j]]
            two_sided(b, q, PAINT, mul((1.0, 1.0, 0.98), 0.94 + 0.06 * math.sin(j)), (0.84, 0.85, 0.86))


# ============================================================ Formenos
FO_E = 210.0
FO_TOP = 44.0


# ============================================================ the house of Ingwë
IN_E = 150.0
IN_UP, IN_MID, IN_LOW = 20.0, 11.0, 3.0            # the three terraces


def _in_foot(x, z):
    """The terraces' plan: 0 off them, else their level."""
    if -86 <= z < -8 and abs(x) <= 80:
        return IN_UP
    if -8 <= z < 36 and abs(x) <= 70:
        return IN_MID
    if 36 <= z <= 72 and abs(x) <= 50:
        return IN_LOW
    return None


def _in_raw(x, z):
    y = -0.2 * z - 24 * smooth(60, 150, z) + 7 * fbm(x, z, 40, 3, 4.0)       # the mountain's slope, falling to the front
    y += 36 * math.exp(-((z + 112) / 24) ** 2) * (1 - smooth(40, 140, abs(x))) * (1 + 0.5 * fbm(x, z, 30, 3, 8.0))
    y -= 14 * smooth(80, 150, abs(x)) * smooth(-150, 0, z)                   # and away at the sides
    for z0, z1, xl, lvl in ((-104, -6, 80, IN_UP), (-14, 38, 70, IN_MID), (30, 80, 50, IN_LOW)):
        if z0 < z < z1 and abs(x) < xl + 14:                                 # the rock keeps under the terraces
            y = min(y, lvl - 2.5 + 8 * smooth(xl - 2, xl + 14, abs(x)) + 40 * smooth(-82, -104, z))
    return max(y, -47.0)


# ============================================================ the White Tree of Eressëa
def white_tree_of_eressea():
    """Silm: Of Eldamar and the Princes of the Eldalië; Akallabêth: Galathilion had many seedlings in Eldamar, and of
    these one was planted in Tol Eressëa and prospered there, and was named Celeborn; from it came Nimloth of Númenor.
    A great tree in white blossom on a low green mound in the midst of the isle, a paved ring about the mound, low
    white seats and standing stones round it, flowers in the grass. Drawn larger than life (some 70 m), to be seen.
    Original design."""
    b = B(9805)
    rng = b.rng
    R = 75.0

    def fn(x, z):
        r = math.hypot(x, z)
        if r > 39.9:
            return 0.5 * smooth(R, R - 20, r)
        return 0.5 + 7.5 * (1 - smooth(6, 40, r)) ** 1.2

    def paint(x, z, y, n):
        r = math.hypot(x, z)
        v = 0.92 + 0.1 * fbm(x, z, 20, 3, 4.0)
        if 40 < r < 47:
            return WHITE, mul((0.95, 0.94, 0.91), v)
        return GRASSP, mul((0.76, 0.92, 0.58), v)
    radial(b, 0, 0, R, 0, 40, fn, paint, rings=[0, 8, 16, 24, 32, 40, 47, 56, 66, R])
    great_white_tree(b, 0, fn(0, 0) + LIFT, 0, 66, rng, limbs=4)
    for k in range(8):                                                       # low white seats facing the tree
        a = math.tau * (k + 0.5) / 8
        f = Frame(51.5 * math.sin(a), 0.6, 51.5 * math.cos(a), a)
        obox(b, f, -5, 5, -2, 1.5, -1.3, 1.3, WHITE, (0.96, 0.95, 0.92))
        obox(b, f, -5, 5, 1.5, 3.2, 0.7, 1.3, WHITE, (0.96, 0.95, 0.92))
    for k in range(4):                                                       # standing stones at the four ways in
        a = math.tau * k / 4
        for s in (-1, 1):
            x, z = 49 * math.sin(a) + s * 6 * math.cos(a), 49 * math.cos(a) - s * 6 * math.sin(a)
            frustum(b, circle(x, z, 1.7, 5, a), circle(x, z, 1.1, 5, a + 0.3), -2, 8.5, WHITE, (0.97, 0.96, 0.93))
    flowers = [(1.0, 1.0, 0.96), (1.0, 0.86, 0.3), (1.0, 0.72, 0.8), (1.0, 0.86, 0.3)]
    for k in range(9):                                                       # the first flowers east of the mountains
        a, r = rng.uniform(0, math.tau), rng.choice((rng.uniform(16, 36), rng.uniform(54, 68)))
        col = rng.choice(flowers)
        for _ in range(6):                                                   # in drifts
            x, z = r * math.sin(a) + rng.uniform(-5, 5), r * math.cos(a) + rng.uniform(-5, 5)
            gem(b, x, fn(x, z) + LIFT + 0.4, z, rng.uniform(0.6, 0.95), col, n=4, tall=0.7)
    return b, (2 * R, 2 * R), 75


# ============================================================ Ungoliant's ravine
UN_E = 160.0
UN_LAIR = (-44.0, 24.0)             # the pit at the cleft's head: its z, its rim's radius
UN_ROCK = (0.23, 0.2, 0.27)        # the rock of Avathar: near-black, a little purple
UN_HIDE = (0.055, 0.045, 0.07)      # Ungoliant's hide
UN_JOINT = (0.2, 0.11, 0.26)        # the bands at her joints, a dull violet
UN_EYE = (0.78, 0.96, 0.86)         # her eyes: pale, a little green (glow: they shine in the dark)
UN_FANG = (0.74, 0.7, 0.62)
UN_WEB = (0.02, 0.018, 0.026)


def _un_axis(z):
    return 9 * math.sin((z + 44) / 58.0)


def _un_width(z):
    """The cleft's floor, half its width."""
    return 6 + 13 * smooth(-40, 150, z)


def _un_floor(z):
    return 4 + 16 * smooth(150, -40, z)


def _un_top(x, z):
    """The rock itself, uncut: two arms of crag flanking the cleft, high at its head and low at its mouth (+Z), and
    the mountains' foot rising behind into a wall."""
    d = abs(x - _un_axis(z))
    back = smooth(-30, -125, z)
    ridge = 64 - 36 * smooth(-10, 150, z) + 50 * back
    fall = 1 - 0.85 * smooth(58 + 70 * back, 158, d)
    return 8 + (ridge - 8) * fall + 11 * fbm(x, z, 36, 3, 2.0)


def _un_raw(x, z):
    m = _un_top(x, z)
    lz, lr = UN_LAIR
    floor = min(_un_floor(z), m)
    d = abs(x - _un_axis(z))
    w = _un_width(z)
    s = smooth(w, w + 8 + 0.22 * (m - floor), d) if z > lz else 1.0
    dl = math.hypot(x - _un_axis(lz), z - lz)
    s = min(s, smooth(lr - 9, lr + 2, dl))                                   # the pit at the cleft's head
    return floor + (m - floor) * s


def web_net(b, loop, hub, rings=3, r=0.7, col=UN_WEB):
    """A spider's web: threads from the hub out to its anchors, and rings of thread joining them."""
    for p in loop:
        beam(b, hub, p, r, PAINT, col)
    for k in range(1, rings + 1):
        t = 0.42 + 0.5 * (k - 1) / max(1, rings - 1)
        pts = [hub.lerp(p, t) for p in loop]
        for a, c in zip(pts, pts[1:] + pts[:1]):
            beam(b, a, c, r * 0.8, PAINT, col)


def web_veil(b, a, c, drop, rng, n=7, sag=0.16, col=UN_WEB, col2=(0.035, 0.032, 0.042), rope=0.65):
    """A sheet of web hung from a sagging rope between two anchors: tattered, in strips of uneven length."""
    tp = []
    for i in range(n + 1):
        u = i / n
        p = a.lerp(c, u)
        p.y -= (a - c).length * sag * 4 * u * (1 - u)
        tp.append(p)
    for i in range(n):
        beam(b, tp[i], tp[i + 1], rope, PAINT, col2)
        if i in (0, n - 1) or rng.random() < 0.2:
            continue
        d0 = drop * math.sin(math.pi * (i + 0.5) / n) * rng.uniform(0.45, 1.0)
        mid = tp[i].lerp(tp[i + 1], 0.5)
        two_sided(b, [tp[i], tp[i + 1], Vector((mid.x + rng.uniform(-1.5, 1.5), mid.y - d0, mid.z + rng.uniform(-3, 3)))],
                  PAINT, col, col2)
    return tp


def _sheen(b, f0, k=2.8):
    """Light the dark faces made since face index f0 by how much they look up: a dull violet sheen on the crown of
    every round part, so a black body still shows its shape against dark rock."""
    for fi in range(f0, len(b.F)):
        if b.M[fi] != PAINT:
            continue
        idx = b.F[fi]
        c = b.C[idx[0]]
        if c[0] + c[1] + c[2] > 0.4:
            continue
        nrm = F.arch.newell([b.V[i] for i in idx])
        up = max(0.0, nrm.y / max(1e-6, nrm.length)) ** 1.3
        c2 = mul(c, 1 + k * up)
        for i in idx:
            b.C[i] = c2


def _shard(b, x, z, y0, h, r, rng, col, lean=(0.0, 0.0), n=5):
    """A jagged spike of rock: a leaning, faceted point on a broad uneven foot."""
    rings = []
    ph0 = rng.uniform(0, math.tau)
    for fr, rr in ((0.0, 1.0), (0.4, 0.64), (0.74, 0.32)):
        ph = ph0 + rng.uniform(-0.15, 0.15)
        jj = [rng.uniform(0.86, 1.16) for _ in range(n)]
        cx, cz, yy = x + lean[0] * h * fr, z + lean[1] * h * fr, y0 + h * fr - (6 if fr == 0 else 0)
        rings.append([(cx + r * rr * jj[i] * math.cos(ph + math.tau * i / n), yy,
                       cz + r * rr * jj[i] * math.sin(ph + math.tau * i / n)) for i in range(n)])
    tip = (x + lean[0] * h, y0 + h, z + lean[1] * h)
    cen = (x, y0 + h * 0.4, z)
    for k in range(len(rings)):
        for i in range(n):
            j = (i + 1) % n
            q = [rings[k][i], rings[k][j], tip] if k == len(rings) - 1 else                 [rings[k][i], rings[k][j], rings[k + 1][j], rings[k + 1][i]]
            b.face(q, ROCKP, mul(col, rng.uniform(0.8, 1.15)), away=cen)


def great_spider(b, x, y, z, s, foot_at, rng):
    """Ungoliant in spider's form (Silm: Of the Darkening of Valinor), as a board-game monster: a great swollen
    abdomen behind, bristling along its back; the cephalothorax and a raised head in front (+Z), a cluster of eight
    pale eyes on its brow (glow), two heavy jaws with pale fangs, two short palps; eight long legs, each in three
    jointed lengths, the knees high above the body and the feet planted wide on the rock. (x, y, z): the
    cephalothorax's centre; s: scale (1: some 160 m across the legs); foot_at(x, z) -> the ground under a foot."""
    def P(dx, dy, dz):
        return Vector((x + dx * s, y + dy * s, z + dz * s))
    f0 = len(b.F)
    hide, sheen = UN_HIDE, mul(UN_HIDE, 1.6)
    # the abdomen: swollen, faceted, a dull violet sheen on its crown and a ridge of bristles along it
    ico(b, tuple(P(0, 15, -40)), 27 * s, PAINT, hide, squash=(1.0, 0.9, 1.22), sub=1, jitter=0.07)
    ico(b, tuple(P(0, 30, -42)), 15 * s, PAINT, UN_JOINT, squash=(0.9, 0.46, 1.5), jitter=0.06)
    for k in range(7):
        t = (k - 3) / 3.0
        for side in ((0,) if k % 2 else (-1, 1)):
            bx, bz = side * 9.0, -40 + 28 * t
            by = 15 + 24 * math.sqrt(max(0.0, 1 - (t * 0.92) ** 2)) - abs(side) * 3.5
            cone(b, x + bx * s, z + bz * s, 3.0 * s, y + (by - 1.5) * s, y + (by + 8 - 2.5 * abs(t)) * s, 4, PAINT, sheen)
    bole(b, P(0, 6, -71), P(0, 1, -77), 4.0 * s, 1.3 * s, PAINT, sheen, n=5)          # the spinnerets
    # the waist and the cephalothorax, the head raised a little at its front
    bole(b, P(0, 4, -15), P(0, 2, -6), 6.0 * s, 6.0 * s, PAINT, hide, n=6)
    ico(b, tuple(P(0, 0, 0)), 15 * s, PAINT, sheen, squash=(1.05, 0.66, 1.12), sub=1, jitter=0.05)
    ico(b, tuple(P(0, 4, 10)), 8.5 * s, PAINT, hide, squash=(1.0, 0.8, 0.95), jitter=0.05)
    # the eyes: two great ones in front, two beside them, four small ones above
    for ex, ey, ez, er in ((3.4, 6.5, 17.4, 3.3), (8.3, 7.6, 14.2, 2.3), (3.0, 11.0, 15.0, 1.7), (6.6, 10.6, 11.6, 1.5)):
        for side in (-1, 1):
            ico(b, tuple(P(side * ex, ey, ez)), er * s, GLOW, UN_EYE, jitter=0.04)
    # the jaws: heavy chelicerae under the face, the fangs curving in, pale at the tips
    for side in (-1, 1):
        j0, j1 = P(side * 3.6, 1.0, 15.0), P(side * 3.4, -8.5, 19.0)
        bole(b, j0, j1, 3.3 * s, 2.5 * s, PAINT, sheen, n=5)
        bole(b, j1, P(side * 1.2, -15.5, 16.8), 1.5 * s, 0.15 * s, PAINT, UN_FANG, n=4)
    # the palps, short legs either side of the jaws
    for side in (-1, 1):
        p0, p1, p2 = P(side * 6.5, -1.0, 12.0), P(side * 10.5, 4.5, 22.0), P(side * 10.0, -9.0, 29.0)
        bole(b, p0, p1, 1.9 * s, 1.6 * s, PAINT, hide, n=5)
        ico(b, tuple(p1), 2.0 * s, PAINT, UN_JOINT, jitter=0.05)
        bole(b, p1, p2, 1.6 * s, 0.9 * s, PAINT, hide, n=5)
    # the legs: from the front pair reaching forward to the last pair reaching back
    for side in (-1, 1):
        for q, (deg, reach, lift) in enumerate(((26, 76, 27), (64, 80, 31), (106, 78, 30), (144, 74, 25))):
            a = math.radians(deg)
            dx, dz = side * math.sin(a), math.cos(a)
            hip = P(dx * 9.5, 1.0, dz * 7.0)
            fx, fz = x + (dx * reach + dx * 9.5) * s, z + (dz * reach + dz * 7.0) * s
            fy = foot_at(fx, fz)
            knee = Vector((x + (dx * (9.5 + reach * 0.36)) * s, y + lift * s, z + (dz * (7.0 + reach * 0.36)) * s))
            ank = Vector((x + (dx * (9.5 + reach * 0.74)) * s, max(fy + 24 * s, y + (lift - 14) * s),
                          z + (dz * (7.0 + reach * 0.74)) * s))
            foot = Vector((fx, fy - 0.5, fz))
            bole(b, hip, knee, 5.2 * s, 4.2 * s, PAINT, hide, n=5)                  # the thigh, rising
            ico(b, tuple(knee), 5.2 * s, PAINT, UN_JOINT, jitter=0.05)               # the knee, a violet band
            bole(b, knee, ank, 4.0 * s, 3.0 * s, PAINT, sheen, n=5)                 # the shank, running out and down
            ico(b, tuple(ank), 3.6 * s, PAINT, UN_JOINT, jitter=0.05)
            bole(b, ank, foot, 2.9 * s, 0.6 * s, PAINT, hide, n=5)                  # the foot, planted steeply
    _sheen(b, f0)


def ungoliants_ravine():
    """Silm: Of the Darkening of Valinor: in Avathar, the narrow land under the eastern feet of the Pelóri south of the
    Bay of Eldamar, whose shadows were the deepest in the world, Ungoliant had made her abode in a ravine, in a
    spider's form, weaving her black webs in a cleft of the mountains, and sucking up all the light she could find.
    Near-black, purplish crags split by a winding cleft, its mouth to the front (+Z), climbing back to a pit at its
    head under a cliff of the mountains' foot; thick ropes and tattered sheets of black web from wall to wall; and
    Ungoliant herself, huge, straddling the cleft's head over her pit, her legs planted on the crags either side and
    her pale eyes (glow) looking out down the ravine. No green thing. Original design."""
    b = B(9806)
    rng = b.rng
    E = UN_E
    ground = faded(_un_raw, -E, E, -E, E, 30)
    LZ, LR = UN_LAIR
    lx = _un_axis(LZ)

    def top(x, z):
        return ground(x, z) + LIFT

    def paint(x, z, y, n):
        v = 0.86 + 0.18 * fbm(x, z, 24, 3, 4.0)
        facet = 0.94 + 0.12 * ((math.sin(x * 12.9898 + z * 78.233) * 43758.5453) % 1.0)
        w = _un_width(z)
        deep = (1 - smooth(w, w + 14, abs(x - _un_axis(z)))) * smooth(LZ - 10, LZ + 26, z)
        pit = 1 - smooth(LR - 10, LR + 6, math.hypot(x - lx, z - LZ))
        low = 1 - smooth(_un_floor(z) + 2, _un_floor(z) + 26, y)
        k = (0.5 + 0.5 * n.y) * v * facet * (1 - 0.72 * max(deep * (0.5 + 0.5 * low), pit))   # shadow pooled deep
        if n.y < 0.72:
            return ROCKP, mul(UN_ROCK, k * (0.9 + 0.1 * n.x))
        return ROCKP, mul((0.31, 0.28, 0.35), k)
    field(b, -E, E, -E, E, 40, 40, ground, paint, jitter=0.3)

    # crags along the arms' crests and on the mountains' wall behind: jagged, so the cleft reads from afar
    for cx, cz, h, r in ((-66, -96, 50, 17), (-20, -122, 60, 19), (38, -104, 54, 18), (82, -78, 38, 15),
                         (-88, -40, 32, 14), (70, -24, 28, 13), (-60, 40, 22, 12), (56, 66, 18, 11), (-44, 104, 13, 10),
                         (-100, -110, 34, 14), (100, -116, 30, 14), (8, -140, 36, 16)):
        y0 = top(cx, cz) - 2
        _shard(b, cx, cz, y0, h, r, rng, mul(UN_ROCK, 1.1), lean=(cx * 0.0012, cz * 0.0012), n=6)

    def rim(z, side, out=8.0):
        x = _un_axis(z) + side * (_un_width(z) + out)
        return Vector((x, top(x, z) - 0.6, z))
    # thick ropes and tattered sheets of web from wall to wall down the cleft
    for z0, drop, out in ((132, 9, 9), (104, 14, 10), (78, 18, 11), (52, 20, 12), (30, 16, 16)):
        web_veil(b, rim(z0 + rng.uniform(-5, 5), -1, out), rim(z0 + rng.uniform(-5, 5), 1, out), drop, rng, rope=1.1)
    for z0 in (118, 66, 40):                                                 # single ropes slung across, criss-cross
        a, c = rim(z0 - 10, -1, 14), rim(z0 + 10, 1, 14)
        mid = (a + c) / 2 - Vector((0, 6, 0))
        beam(b, a, mid, 0.9, PAINT, UN_WEB)
        beam(b, mid, c, 0.9, PAINT, UN_WEB)
    # the pit under her: a funnel of web down into the dark
    loop = []
    for k in range(10):
        a = math.tau * (k + 0.5) / 10
        x, z = lx + (LR + 6) * math.sin(a), LZ + (LR + 6) * math.cos(a)
        loop.append(Vector((x, top(x, z) - 0.8, z)))
    hub = Vector((lx, top(lx, LZ) + 2.0, LZ))
    web_net(b, loop, hub, rings=3, r=0.75)

    # Ungoliant, straddling the head of the cleft over her pit, looking down it to the mouth
    sx, sz, s = _un_axis(-4), -4.0, 1.12
    sy = max(top(sx - 50, sz), top(sx + 50, sz)) - 4
    great_spider(b, sx, sy, sz, s, top, rng)
    sp = Vector((sx, sy + 3 * s, sz - 76 * s))                               # draglines from her spinnerets to the wall
    for ax, az in ((-30, -112), (22, -118), (0, -96)):
        beam(b, sp, Vector((ax, top(ax, az) - 1, az)), 0.8, PAINT, UN_WEB)
    for side in (-1, 1):                                                     # and two guy-ropes from her web to the crags
        a = Vector((side * 64, top(side * 64, 10) - 1, 10))
        beam(b, a, Vector((sx + side * 16, sy - 12, sz + 18)), 0.8, PAINT, UN_WEB)
    return b, (2 * E, 2 * E), sy + 50


# ============================================================ the Doom of Mandos
def rock_stack(b, cx, cz, levels, rng, col, n=8, lean=(0.0, 0.0), frost=None, jit=0.24, drift=2.5, tilt=0.2):
    """A crag built of stacked rough-hewn blocks [(y, r)], each tapering, set a little off the one below and its top
    tilted its own way (the last one level), the whole leaning by `lean` (m per m of height); the tops are ledges
    (frosted, when given). Returns the centre of its top."""
    y0 = levels[0][0]
    ox = oz = 0.0
    last = len(levels) - 2
    for k in range(last + 1):
        (ya, ra), (yb, rb) = levels[k], levels[k + 1]
        if k:
            ox, oz = ox + rng.uniform(-drift, drift), oz + rng.uniform(-drift, drift)
        xa, za = cx + ox + lean[0] * (ya - y0), cz + oz + lean[1] * (ya - y0)
        xb, zb = cx + ox + lean[0] * (yb - y0), cz + oz + lean[1] * (yb - y0)
        tx, tz = (0.0, 0.0) if k == last else (rng.uniform(-tilt, tilt), rng.uniform(-tilt, tilt))
        ph = rng.uniform(0, math.tau)
        jj = [1 + rng.uniform(-jit, jit) for _ in range(n)]
        rt = (ra + rb) / 2 * 0.96
        p0 = [(xa + ra * jj[i] * math.cos(ph + math.tau * i / n), za + ra * jj[i] * math.sin(ph + math.tau * i / n))
              for i in range(n)]
        p1 = [(xb + rt * jj[i] * math.cos(ph + 0.2 + math.tau * i / n), zb + rt * jj[i] * math.sin(ph + 0.2 + math.tau * i / n))
              for i in range(n)]
        t1 = [(q[0], yb + tx * (q[0] - xb) + tz * (q[1] - zb), q[1]) for q in p1]
        c = mul(col, 0.88 + 0.12 * math.sin(k * 2.3) + rng.uniform(-0.04, 0.04))
        yl = ya - (5 if k else 6)
        cen = ((xa + xb) / 2, (ya + yb) / 2, (za + zb) / 2)
        for i in range(n):
            j = (i + 1) % n
            sh = 0.8 + 0.2 * math.cos(math.atan2(p0[i][1] + p0[j][1] - 2 * za, p0[i][0] + p0[j][0] - 2 * xa) + 2.2)
            b.face([(p0[i][0], yl, p0[i][1]), (p0[j][0], yl, p0[j][1]), t1[j], t1[i]], ROCKP, mul(c, sh), away=cen)
        b.face(t1, ROCKP, frost if frost else mul(c, 1.12), d=(0, 1, 0))
    (yt, _), (yp, _) = levels[-1], levels[0]
    return cx + ox + lean[0] * (yt - yp), yt, cz + oz + lean[1] * (yt - yp)


def dark_figure(b, x, y, z, h):
    """A tall figure cloaked and hooded, dark against the sky, one arm stretched out toward the shore (+Z)."""
    s = h / 18.0
    c = (0.035, 0.035, 0.05)
    f = Frame(x, y, z, 0)
    revolve(b, x, y - 0.6, z, [(3.6 * s, 0), (2.9 * s, 4 * s), (2.1 * s, 9.5 * s), (2.6 * s, 12.8 * s), (1.3 * s, 14.2 * s),
                               (0, 14.4 * s)], 7, PAINT, c, shade=0.35)
    ico(b, tuple(f(0, 15.9 * s, 0.4 * s)), 2.0 * s, PAINT, mul(c, 1.4), squash=(0.95, 1.15, 1.05), jitter=0.03)
    bole(b, f(0, 16.6 * s, -0.6 * s), f(0, 19.4 * s, -2.4 * s), 1.6 * s, 0.1 * s, PAINT, mul(c, 1.2), n=5)   # the hood's peak
    cloak = [f(-2.5 * s, 12.8 * s, -0.8 * s), f(2.5 * s, 12.8 * s, -0.8 * s), f(4.6 * s, 1.6 * s, -8.0 * s),
             f(-3.4 * s, 2.6 * s, -7.0 * s)]
    two_sided(b, cloak, PAINT, mul(c, 0.7), mul(c, 1.3))
    bole(b, f(2.3 * s, 12.4 * s, 0.4 * s), f(3.4 * s, 13.0 * s, 6.4 * s), 0.9 * s, 0.5 * s, PAINT, mul(c, 1.2), n=4)


def doom_of_mandos():
    """Silm: Of the Flight of the Noldor: in Araman, the cold waste shore north of Eldamar, the marching Noldor beheld
    suddenly a dark figure standing high upon a rock that looked down upon the shore; some say that it was Mandos
    himself; and they heard a loud voice, solemn and terrible, that bade them stand and give ear: the Prophecy of the
    North, the Doom of the Noldor. A tall bare grey crag leaning over a stony shore (the sea toward +Z), frost on its
    ledges, a tall dark cloaked figure on its top, an arm stretched toward the shore; drawn far larger than life
    (18 m) to be seen. Original design."""
    b = B(9807)
    rng = b.rng
    R = 80.0
    CX, CZ = 0.0, -16.0

    def fn(x, z):
        r = math.hypot(x, z)
        y = 2.5 - 0.055 * z + 1.6 * fbm(x, z, 22, 3, 3.0) + 13 * (1 - smooth(16, 46, math.hypot(x - CX, z - CZ)))
        e = smooth(R, R - 22, r)
        return y * e - 2.6 * (1 - e) * smooth(10, 60, z)

    def paint(x, z, y, n):
        v = 0.88 + 0.16 * fbm(x, z, 14, 3, 4.0)
        if y < 1.4:
            return ROCKP, mul((0.44, 0.45, 0.48), v)                          # wet shingle by the water
        if n.y > 0.93 and fbm(x, z, 26, 2, 9.0) > 0.05:
            return ROCKP, mul((0.86, 0.88, 0.92), v)                          # frost
        return ROCKP, mul((0.62, 0.62, 0.65), (0.6 + 0.4 * n.y) * v)
    radial(b, 0, 0, R, 10, 40, fn, paint)
    grey = (0.62, 0.62, 0.66)
    frost = (0.88, 0.9, 0.94)
    y0 = fn(CX, CZ)
    tx, ty, tz = rock_stack(b, CX, CZ, [(y0 - 2, 25), (y0 + 15, 19), (y0 + 31, 13.5), (y0 + 44, 9.5), (y0 + 54, 6.8),
                                        (y0 + 60, 6.0)], rng, grey, lean=(0.03, 0.22), frost=frost)
    for (x, z, lv) in ((-22, -30, [(0, 15), (14, 10), (27, 6), (36, 4.5)]), (22, -32, [(0, 13), (11, 8.5), (20, 5.5)]),
                       (-14, 12, [(0, 8), (6, 5.5), (11, 3.6)]), (16, 2, [(0, 6), (5, 4), (8, 2.6)])):
        yb = fn(x, z)
        rock_stack(b, x, z, [(yb + a - 2, r) for a, r in lv], rng, mul(grey, 0.94), n=7, lean=(0.05, 0.1), frost=frost,
                   drift=1.5)
    dark_figure(b, tx, ty - 0.3, tz - 1.0, 18.0)
    for _ in range(26):                                                      # boulders and stones on the shore
        a, r = rng.uniform(0, math.tau), rng.uniform(26, 72)
        x, z = r * math.sin(a), r * math.cos(a)
        s = rng.uniform(1.4, 4.2)
        ico(b, (x, fn(x, z) + s * 0.3, z), s, ROCKP, mul(grey, rng.uniform(0.78, 1.02)), squash=(1.2, 0.7, 1.0), jitter=0.22)
    for _ in range(12):                                                      # snow lying on the boulders' heads
        a, r = rng.uniform(0, math.tau), rng.uniform(30, 70)
        x, z = r * math.sin(a), r * math.cos(a)
        s = rng.uniform(2.0, 3.6)
        ico(b, (x, fn(x, z) + s * 0.55, z), s, ROCKP, frost, squash=(1.3, 0.45, 1.1), jitter=0.2)
    for k in range(11):                                                      # floes of ice drifting off the cold shore
        a = rng.uniform(-0.9, 0.9)
        r = rng.uniform(58, 79)
        x, z = r * math.sin(a), r * math.cos(a)
        if fn(x, z) > 0.4:
            continue
        rr = rng.uniform(3.5, 7.5)
        poly = [(x + rr * (1 + rng.uniform(-0.3, 0.2)) * math.cos(t), z + rr * 0.8 * (1 + rng.uniform(-0.3, 0.2)) * math.sin(t))
                for t in (math.tau * j / 7 + rng.uniform(-0.2, 0.2) for j in range(7))]
        prism(b, poly, -0.6, 1.1, PAINT, (0.86, 0.92, 0.96), top_col=(0.95, 0.97, 0.99))
    SPOTS["doom-of-mandos"] = {"figure": (round(tx, 1), round(ty, 1), round(tz - 1.0, 1))}
    return b, (2 * R, 2 * R), 100


# ============================================================ the halls of Nienna
def halls_of_nienna():
    """Silm: Valaquenta: Nienna dwells alone; her halls are west of West, upon the borders of the world, and she comes
    seldom to the city of Valimar where all is glad; the windows of her house look outward from the walls of the
    world. A quiet hall of mist-grey stone on the last shore: a long high hall with tall narrow windows all along its
    front (+Z, toward the Outer Sea) between buttresses, a terrace before it and steps to the shingle, a grey cloister
    at its side, a plain tower, dark yews and cypresses. Original design."""
    b = B(9808)
    rng = b.rng
    E = 150.0
    WALL = (0.7, 0.73, 0.77)
    K = Elf(wall_col=WALL, roof_col=(0.27, 0.3, 0.32), terrace_col=(0.6, 0.63, 0.66), trim=PAINT,
            trim_col=(0.8, 0.83, 0.86), glass_col=(0.06, 0.08, 0.12))

    def raw(x, z):
        return 5 + 3 * smooth(40, -130, z) + 1.0 * fbm(x, z, 45, 3, 2.0) - 5.5 * smooth(62, 142, z)
    ground = faded(raw, -E, E, -E, E, 30)

    def paint(x, z, y, n):
        v = 0.9 + 0.14 * fbm(x, z, 24, 3, 4.0)
        if z > 100:                                                          # (a row of the grid: a clean edge)
            return ROCKP, mul((0.6, 0.62, 0.66), v)                           # the grey shingle of the last shore
        return GRASSP, mul((0.8, 0.74, 0.95), v * (0.86 if z > 80 else 1.0))  # mist-grey turf
    field(b, -E, E, -E, E, 30, 30, ground, paint, jitter=0.12)
    y0 = 10.0

    # --- the terrace the house stands on, its steps down toward the shore
    prism(b, [(-96, -66), (104, -66), (104, 4), (96, 12), (-88, 12), (-96, 4)], -6, y0, WHITE, K.terrace_col,
          top_col=(0.66, 0.69, 0.72))
    for k in range(5):
        obox(b, Frame(-26, 0, 12 + 2.2 * k, 0), -9, 9, -6, y0 - 1.1 * (k + 1), 0, 2.2, WHITE,
             mul(K.terrace_col, 1.06 if k % 2 else 1.0))
    # --- the hall: long and high, its front a rank of tall narrow windows between buttresses, looking outward
    w, d, h = 24.0, 104.0, 27.0
    f = Frame(-26, y0, -30, -math.pi / 2)                                     # local +X is the front (+Z), local +Z is -X
    elf_hall(b, f, w, d, h, K, rise=21, base=-2, side_wins=False)
    nw = 16
    for k in range(nw + 1):
        s = -d / 2 + k * d / nw
        obox(b, f, w / 2, w / 2 + 2.2, -2, h - 3.5, s - 0.9, s + 0.9, WHITE, mul(WALL, 1.04))        # buttresses
        obox(b, f, w / 2, w / 2 + 3.4, -2, h * 0.3, s - 0.9, s + 0.9, WHITE, mul(WALL, 1.0))
    for k in range(nw):
        s = -d / 2 + (k + 0.5) * d / nw
        win(b, lambda u, y: f(w / 2 + 0.14, y, u), s - 1.25, s + 1.25, 3.0, h * 0.74, K, f.X, f=1.0)
    for k in range(8):
        s = -d / 2 + (k + 0.5) * d / 8
        win(b, lambda u, y: f(-w / 2 - 0.14, y, u), s - 1.0, s + 1.0, 6.0, h * 0.62, K, -f.X, f=1.0)
    # --- the cloister beside it: four grey arcaded walks about a garth, a yew at its heart; a low passage to the hall
    cx, cz, hc = 68.0, -30.0, 25.0
    for s in (-1, 1):
        elf_arcade(b, Frame(cx, 0, cz + s * hc, 0), -hc, hc, 5, y0, 6.0, K, depth=5.0, base=-2)
        elf_arcade(b, Frame(cx + s * hc, 0, cz, math.pi / 2), -hc, hc, 5, y0, 6.0, K, depth=5.0, base=-2)
    prism(b, [(cx - hc + 3, cz - hc + 3), (cx + hc - 3, cz - hc + 3), (cx + hc - 3, cz + hc - 3), (cx - hc + 3, cz + hc - 3)],
          y0 - 1, y0 + 0.4, PAINT, (0.55, 0.7, 0.5))
    tree(b, cx, y0 + 0.4, cz, 15, 7.5, YEW[0], kind="round")
    house2(b, Frame(34, y0, -30, math.pi / 2), 11, 18, 8, 42, WHITE, PAINT, WALL, K.roof_col, base=-2)
    # --- a plain tower at the hall's far end
    elf_tower(b, -86, -48, y0, 5.2, 36, K, n=8, spire=17, balcony=False, base=-4)
    # --- dark yews and cypresses about the house
    for x, z in ((-62, 26), (-44, 28), (-8, 28), (10, 26), (36, 24), (100, 22), (112, -4)):
        tree(b, x, ground(x, z), z, rng.uniform(25, 33), rng.uniform(3.4, 4.2), rng.choice(YEW), kind="cone")
    placed = 0
    for _ in range(400):
        if placed >= 16:
            break
        x, z = rng.uniform(-E + 14, E - 14), rng.uniform(-E + 14, 60)
        if -104 < x < 112 and -74 < z < 34:
            continue
        if rng.random() < 0.55:
            tree(b, x, ground(x, z), z, rng.uniform(11, 16), rng.uniform(6, 8.5), rng.choice(YEW), kind="round")
        else:
            tree(b, x, ground(x, z), z, rng.uniform(24, 32), rng.uniform(3.4, 4.2), rng.choice(YEW), kind="cone")
        placed += 1
    for _ in range(12):                                                      # stones on the shingle
        x, z = rng.uniform(-E + 20, E - 20), rng.uniform(100, E - 14)
        ico(b, (x, ground(x, z) + 0.6, z), rng.uniform(1.6, 3.6), ROCKP, (0.56, 0.58, 0.62), squash=(1.2, 0.6, 1.0), jitter=0.2)
    return b, (2 * E, 2 * E), 70


# ============================================================ catalog
ELD = "Silm: Of Eldamar and the Princes of the Eldalië"
CATALOG = [
    ("tirion", None, "elf", "city", "place/tirion",
     f"{ELD}: Tirion upon Túna, the high green hill the Valar raised in the Calacirya: the city of white walls and "
     "terraces crowning it, five walled terraces of white marble stepping up to the great square, the stairs of "
     "crystal climbing a spur on the seaward side to the gate and up each terrace wall, the Mindon Eldaliéva (the "
     "Tower of Ingwë), highest of its towers, whose silver lamp shone far out into the mists of the sea; Galathilion "
     "the White Tree in the great square beneath the Mindon, the house of Finwë beside the square. Silm: Of the "
     "Voyage of Eärendil: the dust of diamonds in its streets (the glints on the paving). LotR II 1, the song of "
     "Eärendil: its lamplit towers mirrored on the Shadowmere (the mere at the hill's foot; its place is ours). Ours, "
     "not the text's: the gardens hung on the hill's sides on white walls, the road going down the west side toward "
     "Valmar, the lamps of silver light along the streets, the slate-blue roofs. The whole hill is in the piece "
     "(tirion_city.py; its marble, crystal and meadow are materials of its own). Original design."),
    ("alqualonde", None, "elf", "haven", "place/alqualonde",
     f"{ELD}; Silm: Of the Flight of the Noldor: Alqualondë, the Haven of the Swans, city of the Teleri north of the "
     "Calacirya: the harbour entered under a great arch of living rock carved by the sea, a swan-ship passing "
     "through; lamplit quays and piers, the white swan-ships with beaks of gold; mansions of pearl with shell-fluted "
     "domes rising in tiers within a white wall, Olwë's hall at their head; gems and pearls strewn on the beaches. "
     "The sea is in front (+Z). Original design."),
    ("formenos", None, "elf", "fortress", "place/formenos",
     "Silm: Of the Silmarils and the Unrest of the Noldor; Of the Darkening of Valinor: Formenos, the stronghold and "
     "treasury Fëanor and his sons built in the hills in the north of Valinor in his banishment, where Finwë the King "
     "came also: a severe fortress of grey stone on a rocky hill, thick walls and square towers, the great keep of the "
     "treasury with its door of iron (the Silmarils lay in a chamber of iron), the forges, red and gold banners "
     "(the colours are ours). Original design."),
    ("house-of-ingwe", None, "elf", "dwelling", "place/house-of-ingwe",
     f"{ELD}: the Vanyar left Tirion to dwell in Valinor, and Ingwë, High King of all the Elves, abode thereafter at "
     "the feet of Manwë upon Taniquetil: a fair white hall roofed with gold on a shoulder of the mountain, three "
     "terraces stepping down the steep rock, two slender towers, a stair down the mountainside. Its rock base "
     "reaches 50 m below the origin. Original design."),
    ("white-tree-of-eressea", white_tree_of_eressea, "elf", "landmark", "place/white-tree-of-eressea",
     f"{ELD}; Akallabêth: Celeborn, the White Tree in the midst of Tol Eressëa, a seedling of Galathilion of Tirion "
     "and the sire of Nimloth of Númenor: a great tree in white blossom on a low green mound, a paved ring, low white "
     "seats and standing stones about it. Drawn larger than life. Original design."),
    ("ungoliants-ravine", ungoliants_ravine, "dark", "landmark", "place/ungoliants-ravine",
     "Silm: Of the Darkening of Valinor: in Avathar, the dark narrow land under the eastern feet of the Pelóri south "
     "of the Bay of Eldamar, Ungoliant made her abode in a ravine, in spider's form, weaving black webs in a cleft of "
     "the mountains: a winding cleft in near-black crags, thick ropes and sheets of black web from wall to wall, and "
     "Ungoliant herself, a monstrous spider straddling the cleft's head over her pit, legs planted on the crags, her "
     "pale eyes (glow) looking down the ravine. The mouth faces +Z. Original design."),
    ("doom-of-mandos", doom_of_mandos, "elf", "landmark", "place/doom-of-mandos",
     "Silm: Of the Flight of the Noldor: in Araman, the cold waste shore north of Eldamar, the Noldor saw a dark "
     "figure standing high upon a rock that looked down upon the shore, and heard the Prophecy of the North, the Doom "
     "of the Noldor; some say it was Mandos himself: a tall bare grey crag over a stony shore, frost on its ledges, a "
     "tall dark cloaked figure on its top (drawn far larger than life). The shore faces +Z. Original design."),
    ("halls-of-nienna", halls_of_nienna, "valar", "dwelling", "place/halls-of-nienna",
     "Silm: Valaquenta: the halls of Nienna, west of West upon the borders of the world; she comes seldom to Valimar, "
     "and the windows of her house look outward from the walls of the world: a quiet hall of mist-grey stone on the "
     "last shore, tall narrow windows all along its front toward the Outer Sea (+Z), a grey cloister, a plain tower, "
     "dark yews and cypresses. Original design."),
]


if __name__ == "__main__":
    F.CATALOG = CATALOG
    F.main()
