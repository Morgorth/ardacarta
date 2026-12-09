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


def _tuna_flank(x, z):
    """The green hill below the city: a round brow under the wall, steep faceted flanks in a few broad lobes, a
    short skirt flaring at the foot."""
    r = math.hypot(x, z)
    a = math.atan2(x, z)
    t = min(1.0, max(0.0, (r - T_HILL) / (TUNA_FOOT - T_HILL)))
    t = min(1.0, t * (1 + t * (0.05 * math.sin(5 * a + 0.8) + 0.035 * math.sin(3 * a + 2.1))))
    y = T_BROW * max(0.0, 1 - t ** 1.25) ** 1.35
    return y + 4.0 * fbm(x, z, 70, 3, 3.0) * math.sin(math.pi * t) + 1.2 * (1 + fbm(x, z, 40, 2, 5.0)) * smooth(TUNA_FOOT - 30, TUNA_FOOT, r) * smooth(TUNA_FOOT + 12, TUNA_FOOT - 10, r)


def _tuna_spur(z):
    """The spur under the crystal stair: a straight ridge from the gate down to the hill's foot (+Z)."""
    u = min(1.0, max(0.0, (z - RT[3] + 1) / (TUNA_FOOT + 4 - RT[3] + 1)))
    return YT[3] - 0.6 - (YT[3] - 1.6) * u


def _tuna(x, z):
    r = math.hypot(x, z)
    for i in range(4):
        if r <= RT[i] + 0.01:
            return YT[i]
        lo = YT[i + 1] if i < 3 else T_BROW
        end = RT[i] + (T_WALL if i < 3 else T_HILL - RT[3])
        if r < end:
            return YT[i] + (lo - YT[i]) * (r - RT[i]) / (end - RT[i])
        if i < 3 and r <= RT[i + 1] + 0.01:
            return YT[i + 1]
    y = _tuna_flank(x, z)
    if z > 0 and abs(x) < 40:
        spur = _tuna_spur(z)
        if spur > y:
            y += (spur - y) * (1 - smooth(10, 36, abs(x)))
    return y * smooth(TUNA_FOOT + 14, TUNA_FOOT, r)                       # (level beyond the foot: the map's ground)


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


def tirion():
    """Silm: Of Eldamar and the Princes of the Eldalië: in the Calacirya the Valar raised the green hill of Túna, and on
    its crown the Elves built Tirion, of white walls and terraces, with stairs of crystal; the highest of its towers
    was the Mindon Eldaliéva, the Tower of Ingwë, whose silver lamp shone far out into the mists of the sea; beneath
    the Mindon, in the great square, grew Galathilion, the White Tree Yavanna made in the image of Telperion; the house
    of Finwë stood by the square. The whole hill is in the piece: a steep green hill, faceted, and the white city
    crowning it in three terraces climbing to the great square, each walled in white, its houses roofed in silver;
    the long crystal stair climbs a spur of the hill on the side toward the sea (+Z) to the gate, and flights of
    crystal go on up each terrace wall to the square. Original design."""
    b = B(9801)
    rng = b.rng
    K = Elf(wall_col=TW, roof_col=TS[0], terrace_col=(0.88, 0.88, 0.86), trim=PAINT, trim_col=SILVER)

    def paint(x, z, y, n):
        r = math.hypot(x, z)
        v = 0.93 + 0.1 * fbm(x, z, 30, 3, 4.0)
        if r < T_HILL + 0.5:
            if n.y < 0.7:
                return WHITE, mul((0.92, 0.92, 0.9), v)                      # the terraces' white walls
            if r < RT[0] + 0.5:
                return WHITE, mul((0.99, 0.99, 0.98), v)                     # the great square
            for i in range(3):                                               # a garden under each terrace wall
                if RT[i] + T_WALL - 0.5 < r < RT[i] + T_WALL + 8 and not (abs(x) < 10 and z > 0):
                    return GRASSP, mul((0.8, 0.94, 0.6), v)
            return WHITE, mul((0.86, 0.86, 0.83), v)                         # paved streets
        # the hill: greener and brighter toward the brow, so its swell reads from above; a shade brighter behind,
        # toward Valinor, where the light of the Trees fell on Túna's western face
        up = min(1.0, y / T_BROW)
        facet = 0.95 + 0.1 * ((math.sin(x * 12.9898 + z * 78.233) * 43758.5453) % 1.0) + 0.08 * (n.x * 0.6 - n.z * 0.3)
        return GRASSP, mul((0.7, 0.88, 0.5), v * facet * (1.0 - 0.06 * z / TUNA_R) * (0.74 + 0.34 * up) * (0.82 + 0.18 * n.y))
    rings = [0, 24, RT[0], RT[0] + T_WALL, 64, RT[1], RT[1] + T_WALL, 100, RT[2], RT[2] + T_WALL, 136, RT[3],
             T_HILL, 168, 184, 202, 222, 244, 268, 292, 314, 334, TUNA_FOOT, 366, TUNA_R]
    radial(b, 0, 0, TUNA_R, 0, 48, _tuna, paint, rings=rings)
    yc = YT[0] + LIFT
    ys = [y + LIFT for y in YT]

    # --- the city wall on the hill's brow: a tall white parapet with slim turrets, the gate toward the sea
    N = 48
    ring = [((RT[3] - 1.2) * math.sin(a), (RT[3] - 1.2) * math.cos(a)) for a in (math.tau * (k + 0.5) / N for k in range(N))]
    path_wall(b, ring, lambda x, z: ys[3], 3.4, 2.4, WHITE, TW, closed=True, merlon=3.0, skip=(N - 1,))
    for k in range(2, N - 2, 3):
        a = math.tau * (k + 0.5) / N
        turret(b, (RT[3] + 1.5) * math.sin(a), (RT[3] + 1.5) * math.cos(a), ys[3], 4.4, 18 + 5 * (k % 2), TS[k % 4],
               base=-30)
    for s in (-1, 1):                                                        # the gate at the stair's head
        elf_tower(b, s * 15, RT[3] + 1.0, ys[3], 6.2, 34, K, n=8, spire=18, base=-28)
    obox(b, Frame(0, ys[3], RT[3], 0), -11, 11, 15, 20, -2.4, 2.4, WHITE, TW)
    obox(b, Frame(0, ys[3], RT[3], 0), -12.5, 12.5, 20, 21.6, -3.2, 3.2, WHITE, mul(TW, 1.03))

    # --- the terraces' walls: white parapets along each rim, slim turrets on the middle one, a gate at each flight
    for i, (nn, tur) in enumerate(((20, False), (30, True), (40, True))):
        rr = RT[i] - 1.0
        pts = [(rr * math.sin(a), rr * math.cos(a)) for a in (math.tau * (k + 0.5) / nn for k in range(nn))]
        path_wall(b, pts, lambda x, z, i=i: ys[i], 2.2, 1.6, WHITE, mul(TW, 0.99), closed=True, skip=(nn - 1,))
        if tur:
            for k in range(1, nn - 1, 5 if i == 1 else 4):
                a = math.tau * (k + 0.5) / nn
                turret(b, (RT[i] + 0.8) * math.sin(a), (RT[i] + 0.8) * math.cos(a), ys[i], 3.4, 11, TS[(k + i) % 4],
                       base=-20, sweep=3.8)

    # --- the stairs of crystal: the long stair up the spur on the hill's seaward side, then up each terrace wall
    hw = 8.5
    z, k = RT[3] + 1.0, 0
    while z < TUNA_FOOT + 2:
        zc = z + 4.0
        ya, yb = _tuna(0, z) + LIFT, _tuna(0, zc) + LIFT
        wide = 3.5 if k % 10 == 9 else 0.0
        crystal_box(b, -hw - wide, hw + wide, yb - 9.0, max(ya, yb) + 0.9, z, zc, k)
        if k % 10 == 9 or k == 0:
            for s in (-1, 1):
                crystal_spire(b, s * (hw + wide + 2.2), ya, z + 2, 12 if k else 15, r=2.0)
        z, k = zc, k + 1
    for s in (-1, 1):
        crystal_spire(b, s * (hw + 3), _tuna(s * (hw + 3), z + 1) + LIFT, z + 1, 15, r=2.4)
    for i in range(3):
        crystal_flight(b, RT[i] + 1.5, YT[i], RT[i] + 27, YT[i + 1], 6.0, 9, YT[i + 1])
        for s in (-1, 1):
            crystal_spire(b, s * 9.0, ys[i + 1], RT[i] + 29, 8, r=1.4)

    # --- the crown: the great square, the Mindon, Galathilion beneath it, the house of Finwë beside the square
    lamp_y = mindon(b, MINDON[0], MINDON[1], yc, K)
    gx, gz = GALATHILION
    prism(b, circle(gx, gz, 11.4, 12), yc - 1, yc + 0.5, WHITE, (0.86, 0.86, 0.84))      # the tree's round bed
    prism(b, circle(gx, gz, 10.2, 12), yc, yc + 0.8, PAINT, LAWN)
    great_white_tree(b, gx, yc + 0.8, gz, 30, rng)
    elf_hall(b, Frame(-29, yc, 2, math.pi / 2), 15, 24, 13, K, rise=15)                  # the house of Finwë
    elf_tower(b, -33, -18, yc, 3.4, 30, K, n=8, spire=14, balcony=False)
    elf_house(b, Frame(29, yc, 3, -math.pi / 2), 12, 18, 11, K, turret=-1, balcony=False)
    for k in range(8):                                                       # silver lights about the square
        a = math.radians(32 + 42 * k)
        lamp(b, 41.5 * math.sin(a), yc, 41.5 * math.cos(a), h=7, r=1.5, col=LAMP_SILVER)
    used = [(MINDON[0], MINDON[1], 17), (gx, gz, 12), (-29, 2, 15), (29, 3, 12)]

    def free(x, z, r):
        return all(math.hypot(x - px, z - pz) > r + pr for px, pz, pr in used)

    # --- the lesser towers: a ring of them on the upper terrace, fewer on the middle one, none as tall as the Mindon
    for a, h in ((0.75, 44), (1.75, 38), (2.7, 48), (3.6, 40), (4.55, 46), (5.5, 38)):
        x, z = 68 * math.sin(a), 68 * math.cos(a)
        elf_tower(b, x, z, ys[1], 4.4, h, K, n=8, spire=h * 0.42, base=-6)
        used.append((x, z, 6))
    for a, h in ((1.25, 30), (2.3, 34), (3.3, 28), (4.1, 32), (5.15, 30)):
        x, z = 104 * math.sin(a), 104 * math.cos(a)
        elf_tower(b, x, z, ys[2], 4.0, h, K, n=8, spire=h * 0.45, base=-6)
        used.append((x, z, 5.5))

    # --- white houses along each terrace, under the next wall: silver roofs, flat-roofed and stepped blocks, small
    # domes; low, so the white wall of the terrace above shows over them
    def houses(r, n, yb, big):
        a0 = rng.uniform(0, 1)
        for j in range(n):
            a = math.tau * (j + a0) / n + rng.uniform(-0.02, 0.02)
            x, z = r * math.sin(a), r * math.cos(a)
            if abs(x) < 15 and z > 0 or not free(x, z, 6.0):
                continue
            w, d, h = rng.uniform(10, 13) + big, rng.uniform(9, 11), rng.uniform(7.5, 10.5) + big
            f = Frame(x, yb, z, a)
            col = mul(TW, rng.uniform(0.95, 1.0))
            style = rng.random()
            if style < 0.14:
                obox(b, f, -w / 2, w / 2, -3, h, -d / 2, d / 2, WHITE, col)
                dome(b, x, yb + h, z, min(w, d) * 0.4, PAINT, rng.choice(TS), n=6)
            elif style < 0.3:
                obox(b, f, -w / 2, w / 2, -3, h * 0.7, -d / 2, d / 2, WHITE, col)
                obox(b, f, -w * 0.36, w * 0.36, h * 0.7, h * 1.3, -d / 2, d * 0.12, WHITE, mul(col, 1.02))
            else:
                house2(b, f, w, d, h, 34, WHITE, PAINT, col, rng.choice(TS), base=-3, hipped=True, over=1.0)
            used.append((x, z, 6.0))
    houses(RT[3] - 9, 40, ys[3], 0)
    houses(RT[2] - 9, 30, ys[2], 0.5)
    houses(RT[1] - 9, 21, ys[1], 1.0)

    # --- trees in the gardens under each terrace wall, and groves on the hill's green flanks
    for i, n in ((0, 12), (1, 18), (2, 24)):
        r0 = RT[i] + T_WALL + 4.5
        for j in range(n):
            a = math.tau * (j + 0.5) / n + rng.uniform(-0.03, 0.03)
            x, z = r0 * math.sin(a), r0 * math.cos(a)
            if abs(x) < 12 and z > 0 or rng.random() < 0.2 or not free(x, z, 2.5):
                continue
            tree(b, x, ys[i + 1], z, rng.uniform(8, 11), rng.uniform(2.8, 3.6), rng.choice(GREENS),
                 kind=rng.choice(("tall", "round", "round")))
    placed = 0
    for _ in range(1200):
        if placed >= 60:
            break
        a, r = rng.uniform(0, math.tau), rng.uniform(176, TUNA_FOOT - 8)
        x, z = r * math.sin(a), r * math.cos(a)
        if abs(x) < 40 and z > 0 or fbm(x, z, 90, 2, 12.0) < 0.1:          # (in groves, not dotted all over)
            continue
        tree(b, x, _tuna(x, z), z, rng.uniform(14, 20), rng.uniform(5.5, 7.5), rng.choice(GREENS),
             kind=rng.choice(("round", "round", "tall")))
        placed += 1
    SPOTS["tirion"] = {"lamp": (MINDON[0], round(lamp_y, 1), MINDON[1]), "white_tree": (gx, round(yc + 0.8, 1), gz)}
    return b, (2 * TUNA_R, 2 * TUNA_R), lamp_y + 20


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


def pearl_hall(b, f, w, d, h, rng, round_=False, twin=False):
    """A mansion of the Teleri: pearl-white walls, a band at the eaves, and a dome fluted like a shell, rose or
    blue-sheened or white."""
    col = rng.choice(PEARL_W)
    tint = rng.choice(PEARL_D)
    x, y, z = f.o
    if round_:
        r = min(w, d) * 0.5
        cyl(b, x, z, r, y - 4, y + h, 8, WHITE, col)
        cyl(b, x, z, r + 0.6, y + h - 1.2, y + h, 8, WHITE, mul(col, 1.03))
        shell_dome(b, x, y + h, z, r * 0.96, tint, n=6, rise=1.05, phase=rng.uniform(0, 1))
        return
    obox(b, f, -w / 2, w / 2, -4, h, -d / 2, d / 2, WHITE, col)
    obox(b, f, -w / 2 - 0.5, w / 2 + 0.5, h - 1.2, h, -d / 2 - 0.5, d / 2 + 0.5, WHITE, mul(col, 1.03), top=False)
    dw = min(2.6, w * 0.16)                                                  # its tall door, toward the water
    b.face([f(u, v, d / 2 + 0.14) for u, v in [(-dw, 0), (dw, 0), (dw, h * 0.45), (0, h * 0.72), (-dw, h * 0.45)]], PAINT,
           (0.14, 0.18, 0.24), d=f.Z)
    r = min(w, d) * 0.43
    if twin:
        for s in (-1, 1):
            p = f(0, h, s * d * 0.24) if d > w else f(s * w * 0.24, h, 0)
            shell_dome(b, p.x, p.y, p.z, max(w, d) * 0.23, tint, n=6, phase=rng.uniform(0, 1))
    else:
        shell_dome(b, x, y + h, z, r, tint, n=6, phase=rng.uniform(0, 1))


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


def alqualonde():
    """Silm: Of Eldamar and the Princes of the Eldalië; Of the Flight of the Noldor: Alqualondë, the Haven of the
    Swans, the city of the Teleri on the shore of Eldamar north of the Calacirya: its harbour entered through a great
    arch of living rock carved by the sea; mansions and halls of pearl; lamplit quays and piers; the white swan-ships
    with beaks of gold; beaches strewn with the gems the Noldor gave, and with pearls. The sea is in front (+Z): two
    arms of rock hold a calm oval basin and meet in the arch at its mouth, a swan-ship passing under it; the quays
    round the basin's head with their lamps and piers and moored ships; the pearl halls with shell-fluted domes rising
    behind in tiers within a white wall, Olwë's hall at their head. Original design."""
    b = B(9802)
    rng = b.rng
    E, WL = A_E, A_WL
    K = Elf(wall_col=PEARL_W[0], roof_col=(0.86, 0.9, 0.93), terrace_col=(0.88, 0.87, 0.85), trim=PAINT,
            trim_col=(1.0, 0.72, 0.2))
    ground = faded(_alq_raw, -E, E, -E, E, 30)

    def top(x, z):
        return ground(x, z) + LIFT

    def in_town(x, z, k=1.0):
        return (x / 290) ** 2 + ((z + 20) / 215) ** 2 < k and z < _alq_shore(x) - 12

    def paint(x, z, y, n):
        v = 0.9 + 0.14 * fbm(x, z, 30, 3, 4.0)
        u = _au(x, z)
        if y < WL + 2.2 and n.y > 0.55 and (z > _alq_shore(x) - 34 or u < 240):
            return PAINT, mul((0.88, 0.84, 0.74), v * 0.55)                  # pale sand, strewn with pearls
        if (151 < u < 238 and _aphi(x, z) < 127 and y > WL + 3.4) or n.y < 0.72:
            return ROCKP, mul((0.7, 0.68, 0.66), (0.6 + 0.4 * n.y) * v)      # the arms of living rock
        if in_town(x, z, 1.0) and u > 150:
            return WHITE, mul((0.9, 0.86, 0.78), v)                          # paved courts and streets, pearl-grey
        return GRASSP, mul((0.7, 0.82, 0.56), v)
    field(b, -E, E, -E, E, 58, 58, ground, paint, jitter=0.12)

    # --- the sea: the open water before the shore, and the basin within the arms
    def back(x):
        zb = _alq_shore(x) - 9
        if abs(x) < 152:
            zb = min(zb, A_BC[1] - A_BZ * math.sqrt(152 ** 2 - x * x) - 2)
        return zb
    xs = [-E + 2 * E * i / 24 for i in range(25)]
    for xa, xb in zip(xs[:-1], xs[1:]):
        b.face([(xa, WL, back(xa)), (xb, WL, back(xb)), (xb, WL, E), (xa, WL, E)], PAINT, SEA, d=(0, 1, 0))

    # --- the arch of living rock at the harbour's mouth, a lamp-tower on each of its feet
    rock_arch(b, 0, A_ARCH_Z, 66, 8, 62, rng, (0.72, 0.7, 0.68))
    for s in (-1, 1):
        x, z = s * 96, A_ARCH_Z - 14
        pearl_tower(b, x, z, top(x, z) - 1, 4.2, 18, rng, base=-10)

    # --- the quay round the head of the basin, its lamps, three piers and the moored swan-ships
    Y = 5.6

    def rim(deg, u=150.0):
        a = math.radians(deg)
        return (A_BC[0] + u * math.sin(a), A_BC[1] + A_BZ * u * math.cos(a))
    qpts = [rim(126 + 108 * k / 20) for k in range(21)]
    quay(b, qpts, 20, Y, K, steps=(4, 15))
    for k in range(1, 20, 2):
        x, z = rim(126 + 108 * k / 20, 152.5)
        lamp(b, x, Y, z)
    for deg, L in ((180, 62), (150, 50), (210, 50)):
        px, pz = rim(deg, 149)
        yaw = math.atan2(A_BC[0] - px, A_BC[1] - pz)
        f = Frame(px, 0, pz, yaw)
        obox(b, f, -5, 5, -6, Y, -2, L, WHITE, K.terrace_col)
        for w in (L * 0.34, L * 0.67, L - 2):
            for s in (-1, 1):
                p = f(s * 4.2, Y, w)
                lamp(b, p.x, Y, p.z, h=6.5, r=1.5)
        s = 1 if deg <= 180 else -1
        p = f(s * 13.5, WL - 0.5, L * 0.52)
        swan_boat(b, p.x, p.y, p.z, yaw, 48 if deg == 180 else 42, sail=False)
        if deg == 180:
            p = f(-13.5, WL - 0.5, L * 0.5)
            swan_boat(b, p.x, p.y, p.z, yaw + math.pi, 42, sail=False)
    swan_boat(b, 0, WL - 0.5, A_ARCH_Z + 4, 0.0, 64, sail=True)               # a swan-ship passing under the arch
    swan_boat(b, -56, WL - 0.5, 138, 0.55, 48, sail=True)                     # and one crossing the basin

    # --- the city: Olwë's hall at the head, pearl mansions in tiers about the basin, slender lamp-towers
    used = []

    def free(x, z, r):
        return all(math.hypot(x - px, z - pz) > r + pr for px, pz, pr in used)
    ox, oz = rim(180, 262)
    oy = top(ox, oz)
    of = Frame(ox, oy, oz, 0)
    obox(b, of, -34, 34, -6, 16, -17, 17, WHITE, PEARL_W[0])
    obox(b, of, -35, 35, 14.6, 16, -18, 18, WHITE, PEARL_W[0], top=False)
    cyl(b, ox, oz, 17.5, oy + 16, oy + 23, 14, WHITE, PEARL_W[0], top=False)
    shell_dome(b, ox, oy + 23, oz, 19.0, PEARL_D[0], n=9, levels=4, rise=1.0, peak=1.25)
    gem(b, ox, oy + 23 + 19 * 1.25 + 2.6, oz, 2.6, LAMP_GOLD, n=5)
    for s in (-1, 1):
        shell_dome(b, ox + s * 25, oy + 16, oz, 8.5, PEARL_D[1], n=6)
    elf_arcade(b, Frame(ox, 0, oz + 20, 0), -30, 30, 7, oy, 8.0, K, depth=3.0)
    for s in (-1, 1):
        pearl_tower(b, ox + s * 41, oz - 6, top(ox + s * 41, oz - 6), 5.0, 44, rng)
        used.append((ox + s * 41, oz - 6, 7))
    used.append((ox, oz, 40))
    for k in range(5):                                                       # lamps up the way from the quay to his door
        for s in (-1, 1):
            zz = -44 - 13 * k
            lamp(b, s * 8, top(s * 8, zz), zz, h=7, r=1.5)
    for deg, u, h in ((138, 204, 34), (222, 204, 34), (160, 300, 30), (200, 300, 30), (118, 252, 28), (242, 252, 28)):
        x, z = rim(deg, u)
        if in_town(x, z, 0.9):
            pearl_tower(b, x, z, top(x, z), 3.8, h, rng)
            used.append((x, z, 6))
    for u in (188, 222, 256, 290, 322):
        n = int(math.radians(150) * u / 30)
        for k in range(n + 1):
            deg = 105 + 150 * k / n + rng.uniform(-1.5, 1.5)
            x, z = rim(deg, u + rng.uniform(-4, 4))
            if not in_town(x, z, 0.86) or not free(x, z, 10) or abs(x) < 11 and z > oz:
                continue
            yaw = math.atan2(A_BC[0] - x, A_BC[1] - z)
            w, d, h = rng.uniform(14, 20), rng.uniform(14, 19), rng.uniform(8, 12)
            style = rng.random()
            if style < 0.28:
                pearl_hall(b, Frame(x, top(x, z), z, yaw), w, w, h + 1.5, rng, round_=True)
            elif style < 0.46:
                pearl_hall(b, Frame(x, top(x, z), z, yaw), w + 10, d - 2, h, rng, twin=True)
            else:
                pearl_hall(b, Frame(x, top(x, z), z, yaw), w, d, h, rng)
            used.append((x, z, 10))

    # --- the white wall about the city, from shore to shore, with turrets; a gate at the back (the road to Tirion)
    wall = []
    for k in range(31):
        a = math.radians(97 + 166 * k / 30)
        wall.append((290 * math.sin(a), -20 + 215 * math.cos(a)))
    path_wall(b, wall, lambda x, z: top(x, z) - 1, 9, 3.4, WHITE, PEARL_W[0], skip=(15,))
    for k in range(0, 31, 3):
        x, z = wall[k]
        if k == 15:
            continue
        turret(b, x, z, top(x, z), 4.4, 15, PEARL_D[k % 3][0], base=-8, wall_col=PEARL_W[0], sweep=2.2)
    for k in (15, 16):
        x, z = wall[k]
        pearl_tower(b, x, z, top(x, z), 4.6, 20, rng)

    # --- the beaches either side of the haven: gems of the Noldor and pearls strewn on the sand and in the shallows
    placed = 0
    for _ in range(3000):
        if placed >= 90:
            break
        x = rng.choice((-1, 1)) * rng.uniform(236, 366)
        z = _alq_shore(x) + rng.uniform(-22, 16)
        y = ground(x, z)
        if not 0.8 < y < 4.4:
            continue
        gem(b, x, y + LIFT + 0.9, z, rng.uniform(1.4, 2.4), rng.choice(GEMS), n=4, tall=1.0)
        placed += 1

    # --- trees behind the city and in its gardens
    placed = 0
    for _ in range(1500):
        if placed >= 34:
            break
        x, z = rng.uniform(-E + 20, E - 20), rng.uniform(-E + 20, 0)
        inside = in_town(x, z, 0.9)
        if z > _alq_shore(x) - 30 or (not inside and in_town(x, z, 1.12)) or not free(x, z, 5) or _au(x, z) < 176:
            continue
        if inside:
            tree(b, x, top(x, z), z, rng.uniform(9, 13), rng.uniform(3.4, 4.6), rng.choice(GREENS), kind="tall")
        else:
            tree(b, x, ground(x, z), z, rng.uniform(13, 19), rng.uniform(5, 7), rng.choice(GREENS + PINES))
        used.append((x, z, 4))
        placed += 1
    SPOTS["alqualonde"] = {"basin": (A_BC[0], WL, A_BC[1]), "arch": (0.0, 70.0, A_ARCH_Z)}
    return b, (2 * E, 2 * E), 85


# ============================================================ Formenos
FO_E = 210.0
FO_TOP = 44.0


def _fo_raw(x, z):
    r = (x ** 4 + z ** 4) ** 0.25                                           # a squared hill-top
    y = 3 + 2 * fbm(x, z, 45, 2, 1.0)
    y += (FO_TOP - y) * (1 - smooth(90, 152, r))
    y += 11 * fbm(x, z, 26, 3, 5.0) * smooth(88, 112, r) * (1 - smooth(140, 196, r))
    if 86 < z:                                                              # the causeway up to the gate
        ramp = min(FO_TOP, FO_TOP - 0.42 * (z - 90))
        if ramp > y:
            y += (ramp - y) * (1 - smooth(10, 24, abs(x)))
    return y


def sq_tower(b, x, z, y0, hw, h, col, base=-14.0, merl=3, yaw=0.0):
    """A square tower of the Noldor's stronghold: plain, heavy, a jutting head and battlements."""
    f = Frame(x, y0, z, yaw)
    obox(b, f, -hw, hw, base, h - 4, -hw, hw, STONE, col, top=False)
    e = hw + 1.2
    obox(b, f, -e, e, h - 4, h, -e, e, STONE, mul(col, 1.05), bottom=True)
    step = 2 * e / merl
    c0 = e - 0.75
    for i in range(merl):
        c = -e + (i + 0.5) * step
        for s in (-1, 1):
            obox(b, f, c - step * 0.28, c + step * 0.28, h, h + 2.8, s * c0 - 0.75, s * c0 + 0.75, STONE, col)
            if 0 < i < merl - 1:
                obox(b, f, s * c0 - 0.75, s * c0 + 0.75, h, h + 2.8, c - step * 0.28, c + step * 0.28, STONE, col)


def formenos():
    """Silm: Of the Silmarils and the Unrest of the Noldor; Of the Darkening of Valinor: Formenos, the strong place and
    treasury that Fëanor and his sons made in the hills in the north of Valinor in his banishment; a multitude of gems
    were laid in hoard there, and weapons, and the Silmarils were shut in a chamber of iron; thither also came Finwë
    the King. A severe fortress of grey stone squared on a rocky hill: thick battlemented walls with square towers,
    a gatehouse above a causeway (+Z), the great keep of the treasury with its iron door, the forges with their fires,
    the banners of Fëanor's house (red and gold: our choice, the text names none). Original design."""
    b = B(9803)
    rng = b.rng
    E = FO_E
    ground = faded(_fo_raw, -E, E, -E, E, 26)
    G = (0.8, 0.8, 0.8)

    def paint(x, z, y, n):
        v = 0.9 + 0.14 * fbm(x, z, 26, 3, 4.0)
        r = (x ** 4 + z ** 4) ** 0.25
        if r < 92 and n.y > 0.8 or (abs(x) < 9 and z > 80 and y > 2.5 and n.y > 0.7):
            return STONE, mul((0.84, 0.82, 0.78), v)                          # the paved ward, the causeway
        if n.y < 0.76 or (r < 150 and y > 14):
            return ROCKP, mul((0.56, 0.54, 0.53), (0.58 + 0.42 * n.y) * v)
        return GRASSP, mul((0.64, 0.76, 0.5), v)
    field(b, -E, E, -E, E, 46, 46, ground, paint, jitter=0.2)
    y0 = FO_TOP + LIFT
    SQ = 68.0

    def flat(x, z):
        return y0
    # the curtain wall, squared, thick and battlemented; the gate in its south face
    path_wall(b, [(16, SQ), (SQ, SQ), (SQ, -SQ), (-SQ, -SQ), (-SQ, SQ), (-16, SQ)], flat, 17, 8.0, STONE, G, merlon=6.5)
    for sx in (-1, 1):
        for sz in (-1, 1):
            sq_tower(b, sx * SQ, sz * SQ, y0, 10.5, 28, mul(G, 0.97), base=-22)
    for x, z in ((SQ + 2, 0), (-SQ - 2, 0), (0, -SQ - 2)):
        sq_tower(b, x, z, y0, 8.0, 24, mul(G, 0.97), base=-20)
    for s in (-1, 1):                                                        # the gatehouse
        sq_tower(b, s * 21, SQ + 3, y0, 9.5, 32, G, base=-20)
    obox(b, Frame(0, y0, SQ + 1, 0), -12, 12, 14, 25, -6, 6, STONE, mul(G, 0.98))
    obox(b, Frame(0, y0, SQ + 1, 0), -11.5, 11.5, -2, 14, -1, 0.5, PAINT, (0.07, 0.065, 0.06), top=False)   # its doors
    for u in (-6, 0, 6):
        obox(b, Frame(u, y0, SQ + 1.8, 0), -0.5, 0.5, 0, 14, -0.3, 0.3, PAINT, (0.2, 0.19, 0.18), top=False)

    # --- the keep: the treasury, a great square tower in two stages, its door of iron toward the gate
    kz = -14.0
    kf = Frame(0, y0, kz, 0)
    sq = [(-27, kz - 27), (27, kz - 27), (27, kz + 27), (-27, kz + 27)]
    sq2 = [(-24, kz - 24), (24, kz - 24), (24, kz + 24), (-24, kz + 24)]
    frustum(b, sq, sq2, y0 - 6, y0 + 12, STONE, mul(G, 0.94), top=False)       # its battered foot
    obox(b, kf, -24, 24, 12, 43, -24, 24, STONE, G, top=False)
    obox(b, kf, -25.6, 25.6, 43, 47, -25.6, 25.6, STONE, mul(G, 1.05), bottom=True)
    for i in range(6):
        c = -25.6 + (i + 0.5) * 51.2 / 6
        for s in (-1, 1):
            obox(b, kf, c - 2.4, c + 2.4, 47, 50, s * 24.8 - 0.8, s * 24.8 + 0.8, STONE, G)
            if 0 < i < 5:
                obox(b, kf, s * 24.8 - 0.8, s * 24.8 + 0.8, 47, 50, c - 2.4, c + 2.4, STONE, G)
    for sx in (-1, 1):                                                       # buttresses up its faces
        for sz in (-1, 1):
            obox(b, kf, sx * 12 - 2.4, sx * 12 + 2.4, -6, 40, sz * 24, sz * 26.4, STONE, mul(G, 0.96))
            obox(b, kf, sx * 24, sx * 26.4, -6, 40, sz * 12 - 2.4, sz * 12 + 2.4, STONE, mul(G, 0.96))
    obox(b, kf, -15, 15, 47, 66, -15, 15, STONE, mul(G, 0.98), top=False)      # the upper stage
    obox(b, kf, -16.4, 16.4, 66, 69.5, -16.4, 16.4, STONE, mul(G, 1.05), bottom=True)
    for i in range(4):
        c = -16.4 + (i + 0.5) * 32.8 / 4
        for s in (-1, 1):
            obox(b, kf, c - 2.2, c + 2.2, 69.5, 72.3, s * 15.6 - 0.8, s * 15.6 + 0.8, STONE, G)
            if 0 < i < 3:
                obox(b, kf, s * 15.6 - 0.8, s * 15.6 + 0.8, 69.5, 72.3, c - 2.2, c + 2.2, STONE, G)
    # the door of iron, deep in its frame; a star of eight rays over it (Fëanor's device)
    obox(b, kf, -9.5, 9.5, 0, 24, 24, 27.5, STONE, mul(G, 1.04))
    obox(b, kf, -6.5, 6.5, 0, 19, 27.3, 27.9, PAINT, (0.05, 0.05, 0.055), top=False)
    for v in (4.5, 10, 15.5):
        obox(b, kf, -6.5, 6.5, v - 0.5, v + 0.5, 27.9, 28.3, PAINT, (0.17, 0.16, 0.15))
    obox(b, kf, -0.3, 0.3, 0, 19, 27.9, 28.3, PAINT, (0.17, 0.16, 0.15), top=False)
    star = [kf(2.9 * (1.0 if k % 2 == 0 else 0.42) * math.sin(math.tau * k / 16), 31 + 2.9 * (1.0 if k % 2 == 0 else 0.42)
               * math.cos(math.tau * k / 16), 24.25) for k in range(16)]
    cs = kf(0, 31, 24.25)
    for k in range(16):
        b.face([cs, star[k], star[(k + 1) % 16]], PAINT, LAMP_GOLD, d=(0, 0, 1))
    banner(b, 0, y0 + 69.5, kz, 20, 17, (0.6, 0.05, 0.035), yaw=0.9)
    for s in (-1, 1):
        banner(b, s * 21, y0 + 32, SQ + 3, 13, 10, (0.6, 0.05, 0.035), yaw=0.9)

    # --- the forges along the east wall, their chimneys' fires; the house of Finwë and Fëanor's sons on the west
    DARK = (0.3, 0.31, 0.33)
    ff = Frame(47, y0, -15, 0)
    house2(b, ff, 22, 74, 11, 28, STONE, PAINT, mul(G, 0.9), DARK, hipped=True, over=1.0)
    for k in range(4):
        cx, cz = 47 + (5 if k % 2 else -5), -44 + 20 * k
        obox(b, Frame(cx, y0, cz, 0), -3, 3, 8, 29, -3, 3, STONE, mul(G, 0.82))
        obox(b, Frame(cx, y0, cz, 0), -2.2, 2.2, 29, 30.2, -2.2, 2.2, PAINT, (1.0, 0.42, 0.08))
    hf = Frame(-47, y0, -18, 0)
    house2(b, hf, 22, 60, 15, 34, STONE, PAINT, G, DARK, hipped=False, over=1.0)
    for k in range(6):
        obox(b, hf, 11, 11.3, 4, 11, -25 + 10 * k - 1, -25 + 10 * k + 1, PAINT, (0.09, 0.1, 0.13), top=False)
    for x, d in ((-30, 26), (30, 26)):                                       # guard-houses by the gate
        gf = Frame(x * 1.3, y0, SQ - 14, math.pi / 2)
        house2(b, gf, 12, d, 8, 30, STONE, PAINT, mul(G, 0.94), DARK, hipped=True)
    # --- dark pines on the hill's skirts
    placed = 0
    for _ in range(600):
        if placed >= 26:
            break
        x, z = rng.uniform(-E + 16, E - 16), rng.uniform(-E + 16, E - 16)
        if (x ** 4 + z ** 4) ** 0.25 < 150 or abs(x) < 24 and z > 0:
            continue
        tree(b, x, ground(x, z), z, rng.uniform(17, 25), rng.uniform(4.5, 6.5), rng.choice(PINES), kind="cone")
        placed += 1
    return b, (2 * E, 2 * E), 135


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


def house_of_ingwe():
    """Silm: Of Eldamar and the Princes of the Eldalië: the Vanyar, the Fair Elves, forsook Tirion and dwelt upon the
    mountain of Manwë, or about the plains and woods of Valinor; and Ingwë, High King of all the Elves, abode
    thereafter at the feet of Manwë upon Taniquetil. A fair hall of white stone roofed with gold on a shoulder of the
    mountain: three white terraces stepping down the steep rock toward the front (+Z), the long hall and its porch
    on the highest, two slender towers, pavilions, a stair down the middle and away down the mountainside.
    The rock reaches 50 m below the origin, for the mountain's slope. Original design."""
    b = B(9804)
    rng = b.rng
    E = IN_E
    GC = (1.0, 0.9, 0.62)
    W = (0.97, 0.96, 0.93)
    K = Elf(wall_col=W, roof_col=GC, terrace_col=(0.9, 0.89, 0.86), trim=GOLD, trim_col=(1.0, 0.86, 0.56))
    K.roof = GOLD

    def paint(x, z, y, n):
        v = 0.9 + 0.14 * fbm(x, z, 24, 3, 4.0)
        band = 0.9 + 0.1 * math.sin(y / 5.0 + 2 * fbm(x, z, 40, 2, 6.0))
        return ROCKP, mul((0.78, 0.76, 0.74), (0.55 + 0.45 * n.y) * v * band)
    field(b, -E, E, -E, E, 40, 40, _in_raw, paint, skirt=-50.0, jitter=0.22)

    # --- the three terraces: white retaining walls, paved, with parapets and lawns
    def terrace(x0, x1, z0, z1, top, base, cut=7.0):
        poly = [(x0, z0), (x1, z0), (x1, z1 - cut), (x1 - cut, z1), (x0 + cut, z1), (x0, z1 - cut)]
        prism(b, poly, base, top, WHITE, K.terrace_col, top_col=(0.95, 0.94, 0.91))
        pts = [poly[1], poly[2], poly[3], (9, z1)]
        parapet(b, pts, top, 1.6, 1.2, W)
        parapet(b, [(-x, z) for x, z in pts], top, 1.6, 1.2, W)
    terrace(-80, 80, -86, -8, IN_UP, -8)
    terrace(-70, 70, -12, 36, IN_MID, -22)
    terrace(-50, 50, 32, 72, IN_LOW, -44)
    lawn = LAWN
    for s in (-1, 1):
        prism(b, [(s * 14, 0), (s * 58, 0), (s * 58, 24), (s * 14, 24)], IN_MID - 1, IN_MID + 0.5, PAINT, lawn)
        prism(b, [(s * 13, 42), (s * 40, 42), (s * 40, 62), (s * 13, 62)], IN_LOW - 1, IN_LOW + 0.5, PAINT, lawn)
    # the stair down the middle, terrace to terrace, and away down the mountainside
    for zf, yt, yb in ((-8, IN_UP, IN_MID), (36, IN_MID, IN_LOW)):
        k, y = 0, yt
        while y > yb + 0.2:
            y -= 1.25
            obox(b, Frame(0, 0, zf + k * 1.9, 0), -7, 7, yb - 4, max(y, yb) + 0.05, 0, 1.9, WHITE,
                 mul(K.terrace_col, 1.06 if k % 2 else 1.0))
            k += 1
    px, pz, py = 0.0, 72.0, IN_LOW
    for k in range(26):
        nx, nz = 16 * math.sin(k * 0.42), 72 + 3.0 * (k + 1)
        ny = max(_in_raw(nx, nz) + LIFT, -47) + 0.6
        obox(b, Frame((px + nx) / 2, 0, (pz + nz) / 2, math.atan2(nx - px, nz - pz)), -3.2, 3.2, min(py, ny) - 5,
             (py + ny) / 2 if k else IN_LOW - 1.5, -2.4, 2.4, WHITE, mul(K.terrace_col, 1.04 if k % 2 else 0.98))
        px, pz, py = nx, nz, ny

    # --- the hall of Ingwë on the highest terrace: a long hall across it, a great porch-hall toward the front,
    # galleries either side, two slender towers; all roofed with gold
    elf_hall(b, Frame(0, IN_UP, -56, -math.pi / 2), 24, 96, 18, K, rise=22, base=-2)
    elf_hall(b, Frame(0, IN_UP, -34, 0), 22, 32, 19, K, rise=23, base=-2, gables=(False, True))
    for s in (-1, 1):
        elf_arcade(b, Frame(s * 30, 0, -40.5, 0), -17, 17, 5, IN_UP, 7.5, K, depth=3.0, base=-1)
        elf_tower(b, s * 60, -60, IN_UP, 5.6, 50, K, n=8, spire=26, base=-3)
        elf_pavilion(b, s * 58, 26, IN_MID, 6.0, 7.5, K, plinth=0.6)
    elf_pavilion(b, 0, 56, IN_LOW, 5.0, 6.5, K, plinth=0.6)
    for s in (-1, 1):                                                        # trees on the lawns, some gold
        for x, z, y in ((s * 26, 12, IN_MID), (s * 46, 10, IN_MID), (s * 28, 52, IN_LOW), (s * 70, -22, IN_UP)):
            col = AUTUMN[2] if (x * s + z) % 3 < 1 else rng.choice(GREENS)
            tree(b, x, y + 0.5, z, rng.uniform(11, 14), rng.uniform(3.6, 4.4), col, kind="round")
    # --- dwarf pines in the rocks
    placed = 0
    for _ in range(500):
        if placed >= 14:
            break
        x, z = rng.uniform(-E + 12, E - 12), rng.uniform(-E + 12, E - 12)
        if _in_foot(x * 0.84, z * 0.9 + 4) is not None or abs(x) < 26 and z > 60:
            continue
        tree(b, x, _in_raw(x, z), z, rng.uniform(10, 15), rng.uniform(3.2, 4.4), rng.choice(PINES), kind="cone")
        placed += 1
    return b, (2 * E, 2 * E), 115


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
    ("tirion", tirion, "elf", "city", "place/tirion",
     f"{ELD}: Tirion upon Túna, the high green hill the Valar raised in the Calacirya: the city of white walls and "
     "terraces crowning it, three walled terraces stepping up to the great square, the stairs of crystal climbing a "
     "spur on the seaward side to the gate and up each terrace wall, the Mindon Eldaliéva (the Tower of Ingwë), "
     "highest of its towers, with its silver lamp (glow); Galathilion the White Tree in the great square beneath the "
     "Mindon, the house of Finwë beside the square. The whole hill is in the piece. Original design."),
    ("alqualonde", alqualonde, "elf", "haven", "place/alqualonde",
     f"{ELD}; Silm: Of the Flight of the Noldor: Alqualondë, the Haven of the Swans, city of the Teleri north of the "
     "Calacirya: the harbour entered under a great arch of living rock carved by the sea, a swan-ship passing "
     "through; lamplit quays and piers, the white swan-ships with beaks of gold; mansions of pearl with shell-fluted "
     "domes rising in tiers within a white wall, Olwë's hall at their head; gems and pearls strewn on the beaches. "
     "The sea is in front (+Z). Original design."),
    ("formenos", formenos, "elf", "fortress", "place/formenos",
     "Silm: Of the Silmarils and the Unrest of the Noldor; Of the Darkening of Valinor: Formenos, the stronghold and "
     "treasury Fëanor and his sons built in the hills in the north of Valinor in his banishment, where Finwë the King "
     "came also: a severe fortress of grey stone on a rocky hill, thick walls and square towers, the great keep of the "
     "treasury with its door of iron (the Silmarils lay in a chamber of iron), the forges, red and gold banners "
     "(the colours are ours). Original design."),
    ("house-of-ingwe", house_of_ingwe, "elf", "dwelling", "place/house-of-ingwe",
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
