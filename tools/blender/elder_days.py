"""Two places of the Elder Days east of the Great Sea, for the map of the Years of the Trees (YT 1490): Cuiviénen, the
Water of Awakening under the Orocarni, and Utumno, Melkor's first fortress under the Iron Mountains, as it lay in
ruin four centuries after the Valar broke it.

Listed in make_map_aman.py's catalog; runs alone too:
  "C:\\Program Files\\Blender Foundation\\Blender 5.3\\blender.exe" -b --factory-startup \\
      -P tools/blender/elder_days.py -- --out <dir> --preview <dir>

Same conventions as make_map_free.py: real metres, +Y up, origin at the ground centre, the front toward +Z, a base
below y=0, one mesh and at most 4 materials a piece. Water is flat blue paint (settlements.js takes it for water),
falling water pale blue-white upright paint, light (the stars on the water, the last embers in the pits) the GLOW
material.

Drawn from the text only: The Silmarillion, 'Of the Beginning of Days' and 'Of the Coming of the Elves and the
Captivity of Melkor'; The War of the Jewels, 'Quendi and Eldar' (the legend of the Awakening in its appendix). The
texts give Cuiviénen its bay of the Sea of Helcar under the red mountains, the cliff and its waterfall, the green
valleys, the birches by a stream, the firwood on a hillside, the wild wood; and Utumno its pits, its cold, its fires,
its broken gates and unroofed halls. Every shape and measure here is ours: both designs are original, and nothing is
copied from maps, films, games or paintings.
"""
import math
import os
import sys

from mathutils import Euler, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_map_free as F  # noqa: E402
from make_map_free import B, GLOW, GRASSP, LIFT, PAINT, ROCKP, STONE, Frame, beam, bole, circle, cyl, fbm, ico, mul, smooth  # noqa: E402

SUN = Vector((-0.42, 0.66, 0.62)).normalized()      # baked shading: light from the front, the left and above


# ============================================================ shared parts
def _mix(a, c, t):
    return tuple(p + (q - p) * t for p, q in zip(a, c))


def _clamp(t):
    return min(max(t, 0.0), 1.0)


def _turn(a, c):
    """The angle from bearing c to bearing a, in degrees, -180..180."""
    return (a - c + 180.0) % 360.0 - 180.0


def _seg(x, z, pts):
    """Distance from (x, z) to a line of points [(x, z)]."""
    best = 1e9
    for (ax, az), (bx, bz) in zip(pts[:-1], pts[1:]):
        dx, dz = bx - ax, bz - az
        t = _clamp(((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz or 1))
        best = min(best, math.hypot(x - ax - t * dx, z - az - t * dz))
    return best


def _lit(b, pts, mat, col, away, frost=None, lo=0.56):
    """A face shaded by the way it looks (baked: bold facets read in any light); `frost` (a colour) whitens the faces
    that look north (-Z) or up."""
    q = [Vector(p) for p in pts]
    n = F.arch.newell(q)
    if n.length < 1e-9:
        return
    n.normalize()
    cen = sum(q, Vector()) / len(q)
    if n.dot(cen - Vector(away)) < 0:
        n = -n
    c = mul(col, lo + (1 - lo) * max(0.0, n.dot(SUN)) + 0.1 * max(0.0, n.y))
    if frost is not None:
        k = _clamp(1.4 * (-n.z - 0.15)) * 0.75 + _clamp(2.0 * (n.y - 0.55))
        c = _mix(c, frost, min(1.0, k))
    b.face(q, mat, c, away=away)


def _field(b, xs, zs, fn, paint_fn, jitter=0.24, skirt=-12.0, skirt_mat=ROCKP, skirt_col=(0.3, 0.3, 0.3)):
    """A heightfield y = fn(x, z) + LIFT over sample lists that need not be even (dense where the detail is), the inner
    points moved a little off the grid, each cell split along its flatter diagonal; paint_fn(x, z, y, nrm) ->
    (mat, col). A skirt hangs from the outer edge."""
    nx, nz = len(xs) - 1, len(zs) - 1
    P = []
    for j, z in enumerate(zs):
        row = []
        for i, x in enumerate(xs):
            px, pz = x, z
            if jitter and 0 < i < nx and 0 < j < nz:
                px += min(xs[i + 1] - x, x - xs[i - 1]) * jitter * math.sin(i * 12.9898 + j * 78.233) * math.cos(i * 4.1 + j * 1.7)
                pz += min(zs[j + 1] - z, z - zs[j - 1]) * jitter * math.sin(i * 39.346 + j * 11.135) * math.cos(i * 2.3 + j * 5.9)
            row.append((px, fn(px, pz) + LIFT, pz))
        P.append(row)
    for j in range(nz):
        for i in range(nx):
            p00, p10, p01, p11 = P[j][i], P[j][i + 1], P[j + 1][i], P[j + 1][i + 1]
            if abs(p00[1] - p11[1]) <= abs(p10[1] - p01[1]):
                tris = ((p00, p01, p11), (p00, p11, p10))
            else:
                tris = ((p00, p01, p10), (p10, p01, p11))
            for tri in tris:
                q = [Vector(t) for t in tri]
                n = (q[1] - q[0]).cross(q[2] - q[0])
                if n.length < 1e-9:
                    continue
                n.normalize()
                if n.y < 0:
                    n = -n
                c = (q[0] + q[1] + q[2]) / 3
                mat, col = paint_fn(c.x, c.z, c.y, n)
                b.face(tri, mat, col, d=(0, 1, 0))
    if skirt is not None:
        edge = [P[0][i] for i in range(nx + 1)] + [P[j][nx] for j in range(1, nz + 1)] + \
               [P[nz][i] for i in range(nx - 1, -1, -1)] + [P[j][0] for j in range(nz - 1, -1, -1)]
        cen = ((xs[0] + xs[-1]) / 2, skirt, (zs[0] + zs[-1]) / 2)
        for a, c in zip(edge[:-1], edge[1:]):
            b.face([a, c, (c[0], skirt, c[2]), (a[0], skirt, a[2])], skirt_mat, skirt_col, away=cen)


def _steps(a, e, n):
    return [a + (e - a) * k / n for k in range(n + 1)]


def _flatness(fn, x, z, e=5.0):
    """The up-component of the ground's normal at a point: 1 flat, 0 a wall."""
    gx = (fn(x + e, z) - fn(x - e, z)) / (2 * e)
    gz = (fn(x, z + e) - fn(x, z - e)) / (2 * e)
    return 1.0 / math.sqrt(1.0 + gx * gx + gz * gz)


def block(b, c, size, rot, mat, col, frost=None):
    """A great hewn block or slab: a box of the given size, turned by the Euler angles `rot` (radians: about X, Y, Z),
    its faces shaded."""
    M = Euler(rot, "XYZ").to_matrix()
    c = Vector(c)
    h = [s / 2 for s in size]
    q = [c + M @ Vector((sx * h[0], sy * h[1], sz * h[2])) for sy in (-1, 1) for sz in (-1, 1) for sx in (-1, 1)]
    for f in ((0, 1, 3, 2), (4, 5, 7, 6), (0, 1, 5, 4), (2, 3, 7, 6), (0, 2, 6, 4), (1, 3, 7, 5)):
        _lit(b, [q[i] for i in f], mat, col, c, frost=frost)


def wedge(b, f, poly, w0, w1, mat, col, frost=None):
    """A slab of masonry: the convex outline [(u, v)] in the frame's upright plane (u across, v up), from w0 to w1
    deep."""
    n = len(poly)
    front, back = [f(u, v, w1) for u, v in poly], [f(u, v, w0) for u, v in poly]
    cen = f(sum(u for u, _ in poly) / n, sum(v for _, v in poly) / n, (w0 + w1) / 2)
    _lit(b, front, mat, col, cen)
    _lit(b, back, mat, col, cen)
    for i in range(n):
        j = (i + 1) % n
        _lit(b, [back[i], back[j], front[j], front[i]], mat, col, cen, frost=frost)


# ============================================================ Cuiviénen
CU_E = 350.0
CU_WL = 2.0
CU_P = (0.0, 20.0)                  # the pool's centre
CU_PR = (102.0, 135.0)              # its radii along X and Z
# The three green vales that open on the water: bearing from the pool's centre (degrees: 0 the front, negative toward
# -X), half-width (degrees), how far the cliffs stand back from the shore there (m).
CU_VALES = ((-64.0, 17.0, 52.0), (-116.0, 21.0, 86.0), (98.0, 31.0, 96.0))
# The red summits behind the cliffs: x, z, how far each stands above the heights, its radius.
CU_PEAKS = ((-118.0, -238.0, 44.0, 70.0), (120.0, -244.0, 50.0, 74.0), (-246.0, -112.0, 44.0, 66.0),
            (250.0, -92.0, 42.0, 66.0), (-262.0, 70.0, 28.0, 56.0), (266.0, 96.0, 26.0, 54.0))
CU_RED_L = (0.95, 0.5, 0.33)        # the Orocarni's rock: warm red-brown, banded light and dark
CU_RED_D = (0.66, 0.31, 0.22)
CU_WATER = (0.045, 0.11, 0.27)      # dark and still (flat blue paint: the map's water)
CU_BROOK = (0.3, 0.5, 0.62)
CU_FALL = [(0.9, 0.95, 1.0), (0.79, 0.89, 0.97), (0.86, 0.93, 1.0)]    # falling water (settlements.js: FALLS)
CU_FOAM = (0.96, 0.98, 1.0)
CU_STAR = [(0.86, 0.92, 1.0), (0.78, 0.86, 1.0), (0.95, 0.97, 1.0)]
CU_BIRCH = [(0.4, 0.455, 0.13), (0.46, 0.52, 0.17), (0.36, 0.41, 0.1)]   # light greens kept from leaf() by their red
CU_FIRS = [(0.2, 0.34, 0.22), (0.22, 0.37, 0.23), (0.17, 0.3, 0.2)]
CU_WILD = [(0.27, 0.42, 0.25), (0.3, 0.46, 0.22), (0.24, 0.38, 0.22)]


def _cu_shore(x, z):
    """Roughly the distance (m) from the water's edge, negative on the water: the pool, and the bay opening from it
    to the front."""
    d1 = (math.hypot((x - CU_P[0]) / CU_PR[0], (z - CU_P[1]) / CU_PR[1]) - 1.0) * 112.0
    d2 = max(abs(x) - _cu_mouth(z), 96.0 - z)
    return min(d1, d2)


def _cu_mouth(z):
    """The bay's half-width where it opens from the pool toward the sea."""
    return 74.0 + 0.62 * max(0.0, z - 118.0)


def _cu_bearing(x, z):
    return math.degrees(math.atan2(x - CU_P[0], z - CU_P[1]))


def _cu_vale(phi):
    best = 0.0
    for c, hw, dep in CU_VALES:
        best = max(best, dep * (1 - smooth(0.5, 1.3, abs(_turn(phi, c)) / hw)))
    return best


def _cu_brook(z):
    """The stream on the heights behind the cliff: its x where it runs toward the lip."""
    return 9.0 * math.sin((z + 150.0) / 34.0)


def _cu_raw(x, z):
    d = _cu_shore(x, z)
    phi = _cu_bearing(x, z)
    ap = abs(phi)
    n1 = fbm(x, z, 95, 3, 5.0)
    n2 = fbm(x, z, 36, 3, 9.0)
    back = smooth(136, 158, ap)                                              # the great cliff at the bay's head
    vale = _cu_vale(phi) * (1 - back)
    kv = min(1.0, vale / 50.0)
    foot = (15 + 9 * n2) * (1 - back) + 2.0 * back + vale                    # where the wall begins, from the shore
    width = 24 * back + (1 - back) * (40 + 14 * kv)
    crest = (58 + 114 * smooth(30, 132, ap) + 14 * back) * (1 + 0.14 * n1)   # low horns by the mouth, highest behind
    meadow = 3.6 + 0.15 * max(d, 0.0) + 2.4 * n2
    # in a vale a green hillside climbs from the meadow to the cliffs' foot
    hill = 0.24 * crest * kv * smooth(0.3 * foot, foot, d)
    up = smooth(foot, foot + width, d)
    y = meadow + hill + (crest - meadow - hill) * up
    y += min(8.0, max(0.0, d - foot - width) * 0.1) + 8 * n2 * up
    # the red summits behind the cliffs, the stream's high valley between the two hindmost
    behind = smooth(foot + width - 4, foot + width + 34, d)
    for px, pz, ph, pr in CU_PEAKS:
        t = 1 - math.hypot(x - px, z - pz) / pr
        if t > 0:
            y += ph * t ** 1.25 * (1 + 0.5 * n2) * behind
    # the stream's notch through the heights to the lip
    y -= 15 * back * (1 - smooth(6, 19, abs(x - _cu_brook(z)))) * smooth(foot + width - 6, foot + width + 6, d)
    # the piece's own mountain slopes down within its plate, and its rim sinks under the map's land
    e = (abs(x / CU_E) ** 4 + abs(z / CU_E) ** 4) ** 0.25
    k = smooth(0.77, 0.985, e)
    y = y * (1 - k) - 7.0 * k
    bed = CU_WL - 6.0
    return bed + (y - bed) * smooth(-9, 5, d)


def fir(b, x, y, z, h, r, col, n=6):
    """A fir: three faceted tiers, dark."""
    ph = b.rng.uniform(0, 1)
    for rr, y0, y1, k in ((r, 0.14, 0.56, 0.9), (r * 0.76, 0.38, 0.8, 1.0), (r * 0.5, 0.62, 1.0, 1.12)):
        pts = circle(x, z, rr, n, ph)
        for i in range(n):
            a, e = pts[i], pts[(i + 1) % n]
            b.face([(a[0], y + h * y0, a[1]), (e[0], y + h * y0, e[1]), (x, y + h * y1, z)], PAINT,
                   mul(col, k * (0.84 + 0.2 * math.cos(i * 2.1 + ph * 6))), away=(x, y + h * y0, z))
    cyl(b, x, z, max(0.6, r * 0.13), y - 2.5, y + h * 0.16, 4, PAINT, (0.2, 0.13, 0.1), top=False)


def birch(b, x, y, z, h, rng):
    """A birch: a white stem, a tall light crown in two faceted masses."""
    cyl(b, x, z, h * 0.045, y - 2.5, y + h * 0.62, 5, PAINT, (0.92, 0.92, 0.88), top=False)
    c = rng.choice(CU_BIRCH)
    r = h * 0.27
    ico(b, (x, y + h * 0.68, z), r, PAINT, c, squash=(0.92, 1.2, 0.92), jitter=0.16)
    ico(b, (x + r * rng.uniform(-0.45, 0.45), y + h * 0.9, z + r * rng.uniform(-0.45, 0.45)), r * 0.62, PAINT,
        mul(c, 1.12), squash=(1, 1.05, 1), jitter=0.16)


def wild_tree(b, x, y, z, h, rng):
    """A tree of the Wild Wood: a short dark stem, one broad faceted crown."""
    cyl(b, x, z, h * 0.05, y - 2.5, y + h * 0.5, 4, PAINT, (0.22, 0.15, 0.11), top=False)
    ico(b, (x, y + h * 0.68, z), h * 0.36, PAINT, rng.choice(CU_WILD), squash=(1, 0.86, 1), jitter=0.18)


def glint(b, x, y, z, r, col, yaw=0.0):
    """A star mirrored on still water: a small four-rayed star of light lying flat."""
    pts = [(x + (r if k % 2 == 0 else r * 0.22) * math.cos(yaw + k * math.pi / 4), y,
            z + (r if k % 2 == 0 else r * 0.22) * math.sin(yaw + k * math.pi / 4)) for k in range(8)]
    for k in range(8):
        b.face([(x, y, z), pts[k], pts[(k + 1) % 8]], GLOW, col, d=(0, 1, 0))


def small_boat(b, x, y, z, yaw, L=12.0):
    """A small open boat drawn up on the shore (ours: the text has no boats at Cuiviénen)."""
    f = Frame(x, y, z, yaw)
    hw = L * 0.17
    st = [(-L / 2, 0.0), (-L * 0.25, 0.85), (L * 0.1, 1.0), (L * 0.38, 0.6), (L / 2, 0.0)]
    deck = [f(-hw * k, 1.7, w) for w, k in st] + [f(hw * k, 1.7, w) for w, k in st[::-1][1:-1]]
    keel = [f(-hw * k * 0.4, 0.0, w * 0.86) for w, k in st] + [f(hw * k * 0.4, 0.0, w * 0.86) for w, k in st[::-1][1:-1]]
    n = len(deck)
    cen = f(0, 0.6, 0)
    for i in range(n):
        b.face([keel[i], keel[(i + 1) % n], deck[(i + 1) % n], deck[i]], PAINT, (0.62, 0.56, 0.46), away=cen)
    b.face(deck, PAINT, (0.3, 0.24, 0.17), d=(0, 1, 0))


def cuivienen():
    """Silm 'Of the Coming of the Elves and the Captivity of Melkor'; The War of the Jewels, 'Quendi and Eldar': the
    Water of Awakening, a bay of the Sea of Helcar under the Orocarni, where the first Elves awoke beneath the stars.
    A horseshoe of red-brown cliffs open to the front (+Z, the sea); at its head (-Z, the mountains) the great cliff
    and its waterfall, dropping into a dark still pool; three green vales opening on the water, the first small, the
    second larger with a stream and a grove of birches, the third the deepest and widest with a firwood on its
    hillside; the Wild Wood on the heights. No buildings: the text names none. A few stars lie mirrored on the water.
    Original design."""
    b = B(9901)
    rng = b.rng
    E, WL = CU_E, CU_WL
    ground = _cu_raw

    def top(x, z):
        return ground(x, z) + LIFT

    def paint(x, z, y, n):
        v = 0.88 + 0.2 * fbm(x, z, 28, 3, 4.0)
        d = _cu_shore(x, z)
        if y < WL + 1.9 and d < 12:
            return ROCKP, mul((0.52, 0.4, 0.35), v * (0.5 if y < WL else 1.0))        # the shingle, and the pool's bed
        if n.y < 0.66 or (y > 212 and n.y < 0.8):
            band = 0.5 + 0.5 * math.sin(y / 8.0 + 4.0 * fbm(x, z, 80, 2, 2.0))
            return ROCKP, mul(_mix(CU_RED_D, CU_RED_L, band), (0.52 + 0.6 * n.y) * v)
        hi = max(smooth(20, 120, y), 1 - smooth(0.86, 0.97, n.y))                     # meadows bright, slopes and heights deeper
        return GRASSP, mul(_mix((0.9, 1.0, 0.6), (0.58, 0.74, 0.42), hi), v * (0.76 + 0.24 * n.y))
    _field(b, _steps(-E, E, 72), _steps(-E, E, 72), ground, paint, skirt_col=mul(CU_RED_D, 0.6))

    # --- the water: the pool under the cliff and the bay opening to the front, dark and still
    def half(z):
        t = (z - CU_P[1]) / CU_PR[1]
        hw = CU_PR[0] * math.sqrt(1 - t * t) if abs(t) < 1 else 0.0
        if z >= 96:
            hw = max(hw, _cu_mouth(z))
        return hw + 7.0
    zs = _steps(CU_P[1] - CU_PR[1] - 4, E, 40)
    for za, zb in zip(zs[:-1], zs[1:]):
        ha, hb = half(za), half(zb)
        b.face([(-ha, WL, za), (ha, WL, za), (hb, WL, zb), (-hb, WL, zb)], PAINT, CU_WATER, d=(0, 1, 0))

    # --- the stream on the heights, and the fall from the lip of the great cliff into the pool
    zl = -110.0                                                              # find the lip: where the notch's floor ends
    y_run = top(_cu_brook(-215.0), -215.0)
    for k in range(120):
        z = -215.0 + k
        if top(_cu_brook(z), z) < y_run - 10.0:
            break
        zl = z
    xl = _cu_brook(zl)
    yl = top(xl, zl) + 0.9
    path = [(_cu_brook(z), z) for z in _steps(-262.0, zl - 3.0, 18)]
    F.ribbon(b, path, 15.0, ground, PAINT, CU_BROOK, lift=0.9)
    FW = 30.0                                                                # its width where it lands (18 m at the lip)
    cuts = (-1.0, -0.58, -0.16, 0.24, 0.62, 1.0)
    rows = []
    zk = zl
    N = 9
    for k in range(N + 1):
        t = k / N
        y = yl + (WL + 0.3 - yl) * t ** 0.9
        hw = 9.0 + (FW / 2 - 9.0) * t ** 0.7
        while max(top(xl - hw, zk), top(xl, zk), top(xl + hw, zk)) + 3.0 > y and zk < CU_P[1]:
            zk += 1.0
        zz = zk + (0.0 if k == 0 else 3.0 + 9.0 * t)
        rows.append([(xl + hw * (c + (rng.uniform(-0.07, 0.07) if 0 < j < 5 else rng.uniform(-0.05, 0.05) * (k > 0))), y,
                      zz + 2.4 * (1 - c * c)) for j, c in enumerate(cuts)])
    for k, (ra, rb) in enumerate(zip(rows[:-1], rows[1:])):
        for j in range(5):
            b.face([ra[j], ra[j + 1], rb[j + 1], rb[j]], PAINT, CU_FALL[(j * 2 + k) % 3], d=(0, 0.25, 1))
    fx, fz = xl, rows[-1][2][2] + 6.0
    b.face([(px, WL + 0.5, pz) for px, pz in circle(fx, fz + 4, FW * 0.95, 11)], PAINT, CU_FOAM, d=(0, 1, 0))
    for k in range(7):                                                       # spray where it lands
        a = math.pi * (k + 0.5) / 7
        ico(b, (fx + FW * 0.7 * math.cos(a), WL + 1.0, fz - 2 + FW * 0.5 * math.sin(a)), rng.uniform(4.5, 7.5), PAINT,
            CU_FOAM, squash=(1, 0.7, 1), jitter=0.2)

    # --- the second vale's stream, down to the water
    c2 = CU_VALES[1][0]
    brook = []
    for k in range(60):
        r = 236.0 - 4.0 * k
        a = math.radians(c2 + 7.0 * math.sin(k * 0.26))
        x, z = CU_P[0] + r * math.sin(a), CU_P[1] + r * math.cos(a)
        if _cu_shore(x, z) < -3:
            break
        brook.append((x, z))
    spring = 0
    for k in range(len(brook) - 1, -1, -1):                                  # it rises at the cliffs' foot
        if _flatness(ground, *brook[k]) < 0.6:
            spring = k + 1
            break
    brook = brook[spring:]
    F.ribbon(b, brook, 8.0, ground, PAINT, CU_BROOK, lift=0.7)

    def clear(x, z, r):
        return _seg(x, z, brook) > r and _seg(x, z, path) > r + 6

    # --- the birches by the stream
    placed, trees = 0, []

    def free(x, z, gap):
        return all((x - tx) ** 2 + (z - tz) ** 2 > gap * gap for tx, tz in trees)
    for _ in range(3000):
        if placed >= 44:
            break
        k = rng.randrange(0, len(brook) - 1)
        (ax, az), (bx, bz) = brook[k], brook[k + 1]
        L = math.hypot(bx - ax, bz - az) or 1
        off = rng.choice((-1, 1)) * rng.uniform(9, 46)
        x, z = ax - (bz - az) / L * off + rng.uniform(-6, 6), az + (bx - ax) / L * off + rng.uniform(-6, 6)
        if _cu_shore(x, z) < 9 or _flatness(ground, x, z) < 0.8 or not clear(x, z, 7) or not free(x, z, 11):
            continue
        birch(b, x, top(x, z), z, rng.uniform(21, 29), rng)
        trees.append((x, z))
        placed += 1

    # --- the firwood on the third vale's hillside
    c3, hw3, _ = CU_VALES[2]
    placed = 0
    for _ in range(6000):
        if placed >= 96:
            break
        r, a = rng.uniform(120, 300), math.radians(c3 + rng.uniform(-1.25, 1.25) * hw3)
        x, z = CU_P[0] + r * math.sin(a), CU_P[1] + r * math.cos(a)
        fl = _flatness(ground, x, z)
        if _cu_shore(x, z) < 34 or not 0.66 < fl < 0.965 or not free(x, z, 9.5):
            continue
        fir(b, x, top(x, z), z, rng.uniform(26, 36), rng.uniform(6.0, 7.6), rng.choice(CU_FIRS))
        trees.append((x, z))
        placed += 1

    # --- the Wild Wood on the heights and the mountains' slopes
    placed = 0
    for _ in range(9000):
        if placed >= 150:
            break
        x, z = rng.uniform(-E + 26, E - 26), rng.uniform(-E + 26, E - 60)
        y = top(x, z)
        if y < 56 or y > 216 or _flatness(ground, x, z) < 0.7 or not clear(x, z, 12) or not free(x, z, 12.5):
            continue
        if rng.random() < 0.4:
            fir(b, x, y, z, rng.uniform(24, 32), rng.uniform(5.6, 7.0), rng.choice(CU_FIRS))
        else:
            wild_tree(b, x, y, z, rng.uniform(19, 27), rng)
        trees.append((x, z))
        placed += 1

    # --- a few trees on the meadows, boulders at the cliffs' feet, three small boats on the first vale's strand
    placed = 0
    for _ in range(2000):
        if placed >= 14:
            break
        r, a = rng.uniform(110, 230), rng.uniform(-math.pi, math.pi)
        x, z = CU_P[0] + r * math.sin(a), CU_P[1] + r * math.cos(a)
        d = _cu_shore(x, z)
        if not 12 < d < 70 or _flatness(ground, x, z) < 0.9 or not clear(x, z, 9) or not free(x, z, 22):
            continue
        if x < 0:
            birch(b, x, top(x, z), z, rng.uniform(19, 25), rng)
        else:
            wild_tree(b, x, top(x, z), z, rng.uniform(17, 23), rng)
        trees.append((x, z))
        placed += 1
    for _ in range(26):
        r, a = rng.uniform(100, 180), rng.uniform(-math.pi, math.pi)
        x, z = CU_P[0] + r * math.sin(a), CU_P[1] + r * math.cos(a)
        if not -6 < _cu_shore(x, z) < 22:
            continue
        s = rng.uniform(3.0, 7.0)
        ico(b, (x, max(top(x, z), WL) + s * 0.25, z), s, ROCKP, mul(_mix(CU_RED_D, CU_RED_L, rng.random()), 0.9),
            squash=(1.15, 0.75, 1.0), jitter=0.22)
    a1 = CU_VALES[0][0]
    for k, da in enumerate((-9.0, -1.0, 8.0)):
        a = math.radians(a1 + da)
        r = 96.0
        while _cu_shore(CU_P[0] + r * math.sin(a), CU_P[1] + r * math.cos(a)) < 7.5 and r < 200:
            r += 1.0
        x, z = CU_P[0] + r * math.sin(a), CU_P[1] + r * math.cos(a)
        small_boat(b, x, top(x, z) + 0.2, z, a + math.pi + 0.3 * (k - 1), L=12.0)

    # --- stars mirrored on the dark water
    stars = []
    for _ in range(400):
        if len(stars) >= 11:
            break
        x, z = rng.uniform(-150, 150), rng.uniform(-70, 250)
        if _cu_shore(x, z) > -20 or math.hypot(x - fx, z - fz) < 62:
            continue
        if any(math.hypot(x - sx, z - sz) < 44 for sx, sz in stars):
            continue
        glint(b, x, WL + 0.35, z, rng.uniform(4.5, 8.0), rng.choice(CU_STAR), yaw=rng.uniform(0, 1.5))
        stars.append((x, z))
    # (for the client's effects; model metres)
    cuivienen.extra = {"fall": {"top": [round(xl, 1), round(yl, 1), round(rows[0][0][2], 1)],
                                "foot": [round(fx, 1), WL, round(fz, 1)], "width": FW},
                       "pool": {"centre": [CU_P[0], WL, CU_P[1]], "radii": [CU_PR[0], CU_PR[1]]},
                       "stars": [[round(x, 1), WL, round(z, 1)] for x, z in stars]}
    return b, (2 * E, 2 * E), 250


# ============================================================ Utumno
UT_E = 430.0
UT_C = (0.0, -30.0)                 # the centre of the ring of crags
UT_R = 258.0                        # the ring's crest, from the centre
UT_FLOOR = 60.0                     # the floor of the unroofed halls
UT_SILL = 44.0                      # the gate's threshold
UT_GATE_Z = 228.0
# The ring's great crags (bearing from the centre in degrees, 0 the front; the crest's height there; half-width in
# degrees), and where it was broken down (bearing, half-width, how far down: 1 = to the floor).
UT_PEAKS = ((-152, 232, 20), (-104, 200, 15), (-58, 224, 15), (42, 210, 14), (86, 236, 18), (136, 204, 16),
            (178, 226, 16))
UT_BREACH = ((0, 21, 1.0), (113, 8, 0.62), (-129, 7, 0.5))
# The pits: centre x, z, radii along X and Z, the y of the bottom.
UT_PITS = ((18.0, -92.0, 66.0, 56.0, 4.0), (-124.0, -6.0, 33.0, 37.0, 10.0), (116.0, 74.0, 25.0, 40.0, 14.0))
# The chasms: the hall's floor split from the gate to the great pit, and a crack running out of the pit to the wall.
UT_CHASMS = ([(-8.0, 126.0), (10.0, 84.0), (-10.0, 40.0), (8.0, 2.0), (14.0, -38.0)],
             [(72.0, -122.0), (108.0, -150.0), (136.0, -186.0), (152.0, -216.0)])
UT_IRON = (0.45, 0.46, 0.55)        # the Iron Mountains' rock: black iron-grey
UT_RUST = (0.54, 0.4, 0.33)
UT_WORK = (0.62, 0.65, 0.76)       # hewn stone (on the grey ashlar): the towers, the gate, the pillars
UT_SNOW = (0.88, 0.91, 0.96)        # (its blue never 0.15 over its red: flat blue paint is water to the map)
UT_ICE = (0.72, 0.79, 0.83)
UT_DARK = (0.022, 0.022, 0.028)
UT_DOOR = (0.105, 0.07, 0.055)      # the doors: iron, rusted black-brown
UT_EMBER = [(0.86, 0.42, 0.13), (0.72, 0.29, 0.08), (0.58, 0.2, 0.06)]   # (deep: the client shines the colour cubed)


def _ut_polar(x, z):
    dx, dz = x - UT_C[0], z - UT_C[1]
    return math.hypot(dx, dz), math.degrees(math.atan2(dx, dz))


def _ut_crest(th):
    h = 150.0 + 12.0 * math.sin(math.radians(th) * 5 + 0.7)
    for c, hh, hw in UT_PEAKS:
        h = max(h, hh - (hh - 140.0) * min(1.0, abs(_turn(th, c)) / hw) ** 1.15)
    return h


def _ut_whole(th):
    """1 where the ring stands, less where it was broken down."""
    g = 1.0
    for c, hw, dep in UT_BREACH:
        g = min(g, 1 - dep * (1 - smooth(hw * 0.6, hw * 1.3, abs(_turn(th, c)))))
    return g


def _ut_ring(th, x, z):
    return UT_R + 14.0 * math.sin(math.radians(th) * 4 + 0.8) + 20.0 * fbm(x, z, 120, 3, 3.0)


def _ut_floor(x, z):
    dz = z - UT_C[1]
    return UT_FLOOR - (UT_FLOOR - UT_SILL) * smooth(150, 250, dz) + 3.0 * fbm(x, z, 40, 3, 7.0)


def _ut_holes(x, z, y):
    """The pits and chasms cut in the halls' floor."""
    for cx, cz, rx, rz, bottom in UT_PITS:
        u = math.hypot((x - cx) / rx, (z - cz) / rz)
        if u < 1.2:
            lip = 1 + 0.07 * math.sin(math.atan2(z - cz, x - cx) * 5 + cx)
            y += (bottom - y) * (1 - smooth(0.9 * lip, 1.06 * lip, u))
    for i, pts in enumerate(UT_CHASMS):
        d = _seg(x, z, pts)
        if d < 20:
            w = 11.0 + 3.5 * math.sin(x * 0.07 + z * 0.05 + i)
            y += min(0.0, (UT_FLOOR - 40.0) - y) * (1 - smooth(w - 2.5, w + 3.0, d))
    return y


def _ut_raw(x, z):
    r, th = _ut_polar(x, z)
    n2 = fbm(x, z, 40, 3, 7.0)
    n3 = fbm(x, z, 17, 2, 11.0)
    R = _ut_ring(th, x, z)
    floor = _ut_floor(x, z)
    base = floor                                                             # outside, the land falls to the plain,
    if r > R:                                                                # and the apron sinks under it
        base = floor * (1 - smooth(R + 6, R + 150, r)) - 9.0 * smooth(R + 118, R + 172, r)
    crest = _ut_crest(th) * (1 + 0.1 * fbm(x, z, 120, 3, 3.0))
    prof = _clamp((r - (R - 62.0)) / 62.0) ** 1.5 if r < R else _clamp(1 - (r - R) / 150.0) ** 1.7
    y = base + (crest - base) * prof * _ut_whole(th) + prof * (30 * n2 + 12 * n3)
    if r < R - 40:
        y = _ut_holes(x, z, y)
    e = (abs(x / UT_E) ** 4 + abs(z / UT_E) ** 4) ** 0.25
    k = smooth(0.86, 0.99, e)
    return y * (1 - k) - 9.0 * k


def shard(b, x, z, y0, r, h, lean, rng, col, n=5, frost=None, bury=24.0):
    """A crag: a sharp leaning blade of rock, faceted, its foot sunk in the mountain."""
    ph = rng.uniform(0, math.tau)
    sq = rng.uniform(0.42, 0.82)                                             # (a blade, not a cone)
    ca, sa = math.cos(ph), math.sin(ph)

    def ring(y, rr, t):
        out = []
        for i in range(n):
            a = math.tau * i / n
            k = 1 + rng.uniform(-0.22, 0.22)
            u, w = rr * k * math.cos(a), rr * k * math.sin(a) * sq
            out.append(Vector((x + lean[0] * h * t + u * ca - w * sa, y, z + lean[1] * h * t + u * sa + w * ca)))
        return out
    r0, r1 = ring(y0 - bury, r * 1.1, 0.0), ring(y0 + h * 0.44, r * 0.62, 0.44)
    apex = Vector((x + lean[0] * h + rng.uniform(-0.1, 0.1) * r, y0 + h, z + lean[1] * h + rng.uniform(-0.1, 0.1) * r))
    cen = (x + lean[0] * h * 0.4, y0 + h * 0.3, z + lean[1] * h * 0.4)
    for i in range(n):
        j = (i + 1) % n
        _lit(b, [r0[i], r0[j], r1[j]], ROCKP, col, cen, frost=frost)
        _lit(b, [r0[i], r1[j], r1[i]], ROCKP, col, cen, frost=frost)
        _lit(b, [r1[i], r1[j], apex], ROCKP, col, cen, frost=frost)


def _ut_tower(b, x, z, y0, r, H, rng, col, bite, stages=3, n=8):
    """One of the gate's towers, shattered: a great many-sided shaft rising in three tapering stages, raking
    buttresses at its foot, snow on its ledges; its head struck off from the side `bite` (a bearing in radians, from
    +Z toward +X) and hollow within. `stages`: how many still stand. Returns its highest point."""
    ph = math.tau / n / 2
    ST = ((-14.0 / H, 0.4, 1.16, 0.96), (0.4, 0.72, 0.8, 0.7), (0.72, 1.0, 0.56, 0.5))[:stages]

    def ring(y, k):
        return [Vector((x + r * k * math.sin(ph + math.tau * i / n), y0 + y, z + r * k * math.cos(ph + math.tau * i / n)))
                for i in range(n)]
    hi = y0
    for si, (ya, yb, ka, kb) in enumerate(ST):
        last = si == len(ST) - 1
        ra, rb = ring(ya * H, ka), ring(yb * H, kb)
        if last:                                                             # the broken head: fangs of wall, lowest on the struck side
            for i, p in enumerate(rb):
                a = ph + math.tau * i / n
                f = 0.5 + 0.5 * math.cos(a - bite)
                keep = 1 - 0.8 * f ** 1.3 - 0.14 * rng.random() - (0.1 if i % 2 else 0.0)
                p.y = y0 + (ya + (yb - ya) * max(0.12, keep)) * H
        cen = (x, y0 + (ya + yb) / 2 * H, z)
        for i in range(n):
            j = (i + 1) % n
            _lit(b, [ra[i], ra[j], rb[j]], STONE, col, cen)
            _lit(b, [ra[i], rb[j], rb[i]], STONE, col, cen)
        if last:
            low = min(p.y for p in rb)
            hi = max(p.y for p in rb)
            pit = Vector((x, max(low - 18.0, y0 + ya * H + 3), z))
            for i in range(n):                                               # the hollow within
                b.face([rb[i], rb[(i + 1) % n], pit], PAINT, UT_DARK, d=(0, 1, 0))
        else:
            b.face(rb, PAINT, mul(UT_SNOW, 0.94), d=(0, 1, 0))               # a ledge, snow lying on it
    for k in range(4):                                                       # buttresses, tall and raking
        a = ph + math.tau * (k + 0.5) / 4 + 0.3
        f = Frame(x, y0, z, a)
        t = 7.0
        q = [f(-t, -14, r * 0.8), f(t, -14, r * 0.8), f(t, -14, r * 1.5), f(-t, -14, r * 1.5),
             f(-t, 0.38 * H, r * 0.9), f(t, 0.38 * H, r * 0.9)]
        cen = f(0, 0.12 * H, r * 1.0)
        _lit(b, [q[3], q[2], q[5], q[4]], STONE, mul(col, 1.06), cen)
        _lit(b, [q[0], q[3], q[4]], STONE, col, cen)
        _lit(b, [q[1], q[2], q[5]], STONE, col, cen)
    if stages > 1:                                                           # blind slits, black
        for k in range(4):
            a = ph + math.tau * (k * 2 + 0.5) / n
            f = Frame(x, y0, z, a)
            ap = math.cos(math.pi / n)
            b.face([f(-2.6, 0.46 * H, r * 0.787 * ap + 0.7), f(2.6, 0.46 * H, r * 0.787 * ap + 0.7),
                    f(2.6, 0.62 * H, r * 0.731 * ap + 0.7), f(-2.6, 0.62 * H, r * 0.731 * ap + 0.7)], PAINT, UT_DARK, d=tuple(f.Z))
    return hi


def mouth(b, f, wide, hgt, depth, col):
    """The mouth of a vault in a cliff's foot: battered jambs and a pointed head of two leaning stones, running back
    into the rock, black within. The frame's +Z looks out of it."""
    outer = [(-wide / 2 - 9, -8), (wide / 2 + 9, -8), (wide / 2 + 6, hgt), (0, hgt + wide * 0.62 + 6), (-wide / 2 - 6, hgt)]
    inner = [(-wide / 2, -8), (wide / 2, -8), (wide / 2, hgt * 0.86), (0, hgt * 0.86 + wide * 0.5), (-wide / 2, hgt * 0.86)]
    cen = f(0, hgt * 0.4, -depth / 2)
    for i in (1, 2, 3, 4):
        j = (i + 1) % 5
        _lit(b, [f(*outer[i], 4), f(*outer[j], 4), f(*inner[j], 4), f(*inner[i], 4)], STONE, col, cen)
        _lit(b, [f(*outer[i], -depth), f(*outer[j], -depth), f(*outer[j], 4), f(*outer[i], 4)], STONE, mul(col, 0.92), cen,
             frost=UT_SNOW)
    b.face([f(u, v, 1.0) for u, v in inner], PAINT, UT_DARK, d=tuple(f.Z))


def pillar(b, x, z, y0, r, h, rng, col, whole=False, n=8):
    """A pillar of the halls: a broad foot, a tapering shaft; whole (with its spreading head) or broken off slantwise."""
    ph = rng.uniform(0, 1)
    F.frustum(b, circle(x, z, r * 1.45, n, ph), circle(x, z, r * 1.3, n, ph), y0 - 8, y0 + 7, STONE, mul(col, 0.9),
              top_col=mul(col, 1.0))
    p0, p1 = circle(x, z, r, n, ph), circle(x, z, r * 0.84, n, ph)
    if whole:
        F.frustum(b, p0, p1, y0 + 7, y0 + h, STONE, col, top=False)
        F.frustum(b, p1, circle(x, z, r * 1.4, n, ph), y0 + h, y0 + h + 9, STONE, mul(col, 1.05), top_col=mul(col, 1.15))
        return y0 + h + 9
    tx, tz = rng.uniform(-0.45, 0.45), rng.uniform(-0.45, 0.45)
    cen = (x, y0 + h / 2, z)
    t1 = [Vector((q[0], y0 + h + tx * (q[0] - x) + tz * (q[1] - z), q[1])) for q in p1]
    for i in range(n):
        j = (i + 1) % n
        _lit(b, [(p0[i][0], y0 + 7, p0[i][1]), (p0[j][0], y0 + 7, p0[j][1]), t1[j], t1[i]], STONE, col, cen)
    b.face(t1, STONE, mul(col, 1.2), d=(0, 1, 0))
    return y0 + h


def rib(b, a, c, rise, r, col, t0=0.0, t1=1.0, n=12):
    """A vault's rib springing from a to c, rising `rise` above them at its crown: or what is left of it, between
    t0 and t1 of its span."""
    a, c = Vector(a), Vector(c)
    pts = []
    for k in range(n + 1):
        t = k / n
        if t0 - 1e-6 <= t <= t1 + 1e-6:
            p = a.lerp(c, t)
            p.y += rise * math.sin(math.pi * t) ** 0.8
            pts.append(p)
    for p, q in zip(pts[:-1], pts[1:]):
        beam(b, p, q, r, STONE, mul(col, 0.9 + 0.1 * math.sin(p.y * 0.2)))
    return pts


def drift(b, x, y, z, r, rng, h=0.34, col=None):
    """Snow blown into a hollow or against a wall: a low faceted bank."""
    ico(b, (x, y, z), r, PAINT, col or UT_SNOW, squash=(rng.uniform(0.9, 1.3), h, rng.uniform(0.7, 1.0)), jitter=0.2)


def utumno():
    """Silm 'Of the Beginning of Days', 'Of the Coming of the Elves and the Captivity of Melkor': Utumno, Melkor's
    first and greatest fortress, delved under the Iron Mountains in the far north: vast, very cold, its pits going
    deep, fires in its deeps. The Valar broke its gates and unroofed its halls, and Melkor took refuge in the
    uttermost pit; many vaults and caverns, hidden with deceit, they never found. Drawn as it stood four centuries
    later: a broken ring of black iron-grey crags (the piece carries its own mountain); at the front (+Z) the great
    gate between two shattered towers, its doors of iron thrown down; within, the roofless halls: rows of broken
    pillars, the last ribs of the vaults, the floor split by a chasm running to the great pit, lesser pits, the mouths
    of vaults in the cliffs' feet; a dull red glow of embers far down in two of the pits; snow and ice drifted in the
    hollows and on the north (-Z) sides. No living thing. Original design."""
    b = B(9902)
    rng = b.rng
    E = UT_E
    ground = _ut_raw

    def top(x, z):
        return ground(x, z) + LIFT

    def paint(x, z, y, n):
        r, th = _ut_polar(x, z)
        v = 0.84 + 0.24 * fbm(x, z, 22, 3, 4.0)
        R = _ut_ring(th, x, z)
        if r < R - 40:
            deep = _ut_floor(x, z) - y
            if deep > 5:                                                     # the pits: going down into the dark
                k = max(0.1, 1 - deep / 30.0)
                return ROCKP, mul(_mix(UT_IRON, UT_RUST, 0.5), k * v * (0.55 + 0.45 * n.y))
        snowy = 1.3 * fbm(x, z, 95, 2, 13.0) + 0.3 * max(0.0, -n.z) + 0.22 * smooth(40, -240, z - UT_C[1])
        if r > R + 40:
            snowy -= 0.3 * smooth(R + 40, R + 120, r)                        # (little on the outer apron: it sinks under the land)
        if n.y > 0.8 and snowy > 0.04:
            return PAINT, mul(UT_SNOW, 0.86 + 0.14 * min(1.0, v))
        if n.y > 0.45 and n.z < -0.25 and snowy > 0.34:
            return PAINT, mul(UT_ICE, 0.84 + 0.16 * min(1.0, v))
        rust = smooth(0.12, 0.4, fbm(x, z, 48, 2, 21.0))
        return ROCKP, mul(_mix(UT_IRON, UT_RUST, 0.7 * rust), (0.46 + 0.66 * n.y) * v)
    xs = _steps(-E, -222, 13)[:-1] + _steps(-222, 222, 52) + _steps(222, E, 13)[1:]
    zs = _steps(-E, -258, 11)[:-1] + _steps(-258, 246, 58) + _steps(246, E, 11)[1:]
    _field(b, xs, zs, ground, paint, skirt_col=mul(UT_IRON, 0.6))

    # --- the crags: sharp blades of rock along the ring's crest and down its outer slopes
    def at(th, r):
        a = math.radians(th)
        return UT_C[0] + r * math.sin(a), UT_C[1] + r * math.cos(a)
    for c, hh, hw in UT_PEAKS:                                               # the great ones, on the peaks
        for k, (da, s) in enumerate(((0.0, 1.0), (-0.55, 0.62), (0.5, 0.7), (0.95, 0.42), (-1.0, 0.4))):
            th = c + da * hw
            x, z = at(th, UT_R)
            R = _ut_ring(th, x, z) + rng.uniform(-8, 8) + (0 if k == 0 else rng.uniform(-14, 22))
            x, z = at(th, R)
            h = (96 if k == 0 else 78) * s * rng.uniform(0.9, 1.15)
            a = math.radians(th)
            lean = (0.16 * math.sin(a) + rng.uniform(-0.12, 0.12), 0.16 * math.cos(a) + rng.uniform(-0.12, 0.12))
            shard(b, x, z, top(x, z) - 6, h * rng.uniform(0.3, 0.38), h, lean, rng, mul(UT_IRON, rng.uniform(0.86, 1.08)),
                  n=rng.choice((4, 5, 5)), frost=UT_SNOW)
    for k in range(64):                                                      # lesser ones, all about the ring
        th = -180 + 360 * (k + rng.uniform(-0.3, 0.3)) / 64
        if _ut_whole(th) < 0.75:
            continue
        x, z = at(th, UT_R)
        R = _ut_ring(th, x, z) + rng.choice((-1, 1, 1, 1)) * rng.uniform(4, 96) ** 1.0
        if R < UT_R - 20:
            R = UT_R - rng.uniform(4, 30)
        x, z = at(th, R)
        out = _clamp((R - UT_R) / 110.0)
        h = rng.uniform(34, 62) * (1 - 0.5 * out)
        a = math.radians(th)
        lean = (0.2 * math.sin(a) + rng.uniform(-0.14, 0.14), 0.2 * math.cos(a) + rng.uniform(-0.14, 0.14))
        shard(b, x, z, top(x, z) - 5, h * rng.uniform(0.3, 0.4), h, lean, rng, mul(UT_IRON, rng.uniform(0.8, 1.05)),
              n=rng.choice((4, 5)), frost=UT_SNOW, bury=16)

    # --- the gate: two shattered towers, the wall between them broken open from its top to the arch, the doors of
    # iron thrown down
    GZ = UT_GATE_Z
    sill = top(0, GZ)
    tops = []
    for sx, stages, bite in ((-1, 3, math.radians(100)), (1, 2, math.radians(-50))):
        x = sx * 106.0
        y0 = min(top(x, GZ), sill + 8)
        hi = _ut_tower(b, x, GZ + 4, y0, 48.0, 214.0, rng, UT_WORK, bite, stages=stages)
        tops.append([x, round(hi, 1), GZ + 4])
    f = Frame(0, sill, GZ, 0)
    GW = mul(UT_WORK, 0.94)
    wedge(b, f, [(-58, -14), (-30, -14), (-30, 150), (-58, 150)], -15, 15, STONE, GW)            # the left pier, and the
    wedge(b, f, [(-30, 86), (-8, 121), (-15, 150), (-30, 150)], -15, 15, STONE, mul(GW, 1.06))   # arch's haunch on it
    wedge(b, f, [(-58, 150), (-36, 150), (-40, 166), (-58, 171)], -13, 13, STONE, mul(GW, 0.9))
    wedge(b, f, [(30, -14), (58, -14), (58, 104), (30, 104)], -15, 15, STONE, GW)                # the right, broken lower
    wedge(b, f, [(30, 104), (58, 104), (58, 131), (43, 118)], -13, 13, STONE, mul(GW, 0.9))
    wedge(b, f, [(-30, -14), (30, -14), (30, 1.6), (-30, 1.6)], -19, 19, STONE, mul(UT_WORK, 0.66))   # the threshold
    # the left leaf lies thrown down on the ramp before the gate; the right broke in two: its foot leans on the right
    # pier, its head lies further down the ramp
    LW, LH, LT = 30.0, 104.0, 6.0
    BAND = (0.21, 0.21, 0.24)

    def leaf(c, size, rot, bands, along):
        M = Euler(rot, "XYZ").to_matrix()
        block(b, c, size, rot, PAINT, UT_DOOR)
        for k in bands:
            if along == 2:
                block(b, Vector(c) + M @ Vector((0, size[1] / 2 + 0.5, k * size[2])), (size[0] + 1.6, 1.3, 4.4), rot, PAINT, BAND)
            else:
                block(b, Vector(c) + M @ Vector((0, k * size[1], size[2] / 2 + 0.5)), (size[0] + 1.6, 4.4, 1.3), rot, PAINT, BAND)
    zc = GZ + 82.0
    slope = math.atan2(top(-30, zc - 40) - top(-30, zc + 40), 80.0)
    leaf((-36.0, top(-36, zc) + LT / 2 + 2.4, zc), (LW, LT, LH), (slope + 0.04, 0.2, 0.05), (-0.36, -0.12, 0.12, 0.36), 2)
    lean = -0.44
    zb = GZ + 43.0
    M = Euler((lean, 0.08, 0.0), "XYZ").to_matrix()
    leaf(Vector((46.0, top(46, zb) - 2.0, zb)) + M @ Vector((0, 28.0, 0)), (LW, 56.0, LT), (lean, 0.08, 0.0), (-0.25, 0.25), 1)
    zc = GZ + 118.0
    leaf((84.0, top(84, zc) + LT / 2 + 2.0, zc), (LW, LT, 46.0), (slope + 0.08, 0.95, -0.06), (-0.22, 0.24), 2)
    # huge blocks fallen before the gate
    for x, z, s, mat in ((-124, 314, 30, STONE), (14, 342, 30, STONE), (140, 304, 24, STONE), (-68, 338, 20, ROCKP),
                         (100, 338, 18, STONE), (-152, 312, 18, ROCKP), (-108, 268, 15, STONE), (-2, 292, 13, STONE)):
        sz = (s * rng.uniform(0.8, 1.2), s * rng.uniform(0.55, 0.8), s * rng.uniform(0.9, 1.4))
        col = mul(UT_WORK, rng.uniform(0.8, 1.0)) if mat == STONE else mul(UT_IRON, 1.1)
        block(b, (x, top(x, z) + sz[1] * 0.28, z), sz, (rng.uniform(-0.35, 0.35), rng.uniform(0, 3), rng.uniform(-0.3, 0.3)),
              mat, col, frost=UT_SNOW)
        drift(b, x - 2, top(x, z) + 1.0, z - s * 0.55, s * 0.6, rng)

    # --- the roofless halls: the great nave from the gate to the pit, its pillars broken, its last ribs standing
    def floor(x, z):
        return _ut_floor(x, z) + LIFT
    PR, PH = 13.5, 100.0
    nave = []
    for k, z in enumerate((176.0, 132.0, 88.0, 44.0, 0.0)):
        row = []
        for sx in (-1, 1):
            x = sx * 52.0
            whole = (k, sx) in ((1, -1), (1, 1), (2, 1), (3, -1))
            h = PH if whole else rng.uniform(22, 78)
            if (k, sx) == (2, -1):
                h = 70.0
            yt = pillar(b, x, z, floor(x, z), PR, h, rng, mul(UT_WORK, rng.uniform(0.9, 1.05)), whole=whole)
            row.append((x, yt, z, whole))
            drift(b, x, floor(x, z) + 0.6, z - PR * 1.5, PR * 1.3, rng)
        nave.append(row)
    RC = mul(UT_WORK, 1.02)
    (lx, ly, lz, _), (rx, ry, rz, _) = nave[1]
    rib(b, (lx, ly, lz), (rx, ry, rz), 46.0, 6.5, RC)                                           # one rib whole
    rib(b, nave[2][1][:3], (nave[2][0][0], nave[2][1][1], nave[2][0][2]), 46.0, 6.5, RC, t1=0.34)    # two broken short
    rib(b, nave[3][0][:3], (nave[3][1][0], nave[3][0][1], nave[3][1][2]), 46.0, 6.5, RC, t1=0.5)
    rib(b, nave[1][1][:3], nave[2][1][:3], 20.0, 5.5, RC)                                       # and one along the nave
    rib(b, nave[1][0][:3], (nave[2][0][0], nave[1][0][1], nave[2][0][2]), 20.0, 5.5, RC, t1=0.4)
    # fallen: lengths of rib and drums of pillars lying on the floor
    for x, z, yaw, L in ((-18, 104, 0.5, 44), (24, 58, 2.2, 36), (-84, 96, 1.2, 30), (70, 150, 2.9, 34), (-30, 18, 0.2, 28)):
        y = floor(x, z) + 4.5
        dx, dz = math.sin(yaw), math.cos(yaw)
        a, c = Vector((x - dx * L / 2, y, z - dz * L / 2)), Vector((x + dx * L / 2, y + rng.uniform(0, 5), z + dz * L / 2))
        m = (a + c) / 2 + Vector((dz * L * 0.14, 2.0, -dx * L * 0.14))
        beam(b, a, m, 5.0, STONE, mul(UT_WORK, 0.9))
        beam(b, m, c, 5.0, STONE, mul(UT_WORK, 0.82))
    for x, z, yaw in ((-86, 150, 0.3), (78, 128, 1.9), (-86, 62, 2.6), (30, 156, 1.1), (82, 2, 0.8)):
        y = floor(x, z) + PR * 0.8
        dx, dz = math.sin(yaw), math.cos(yaw)
        L = rng.uniform(20, 34)
        bole(b, (x - dx * L / 2, y, z - dz * L / 2), (x + dx * L / 2, y, z + dz * L / 2), PR * 0.9, PR * 0.84, STONE,
             mul(UT_WORK, rng.uniform(0.8, 0.95)), n=8)
        drift(b, x, floor(x, z) + 0.5, z - 9, 12, rng)
    # a ring of stumps about the great pit, two of them still reaching for the vault that spanned it
    px, pz, prx, prz, _ = UT_PITS[0]
    spots = []
    for k in range(10):
        a = math.tau * (k + 0.5) / 10
        x, z = px + (prx + 30) * math.sin(a), pz + (prz + 30) * math.cos(a)
        if ground(x, z) > _ut_floor(x, z) - 3:                               # (not where a chasm comes in)
            spots.append((x, z))
    for k, (x, z) in enumerate(spots):
        tall = k in (2, 6)
        h = 88.0 if tall else rng.uniform(14, 52)
        yt = pillar(b, x, z, floor(x, z), 10.0, h, rng, mul(UT_WORK, rng.uniform(0.85, 1.0)), whole=tall, n=7)
        if tall:
            rib(b, (x, yt, z), (2 * px - x, yt, 2 * pz - z), 52.0, 5.0, RC, t1=0.3)

    # --- the mouths of vaults in the feet of the cliffs: dark, some half buried
    for th, wide, buried in ((-152, 22, 0), (-108, 17, 0), (-76, 19, 1), (52, 17, 1), (86, 21, 0), (140, 17, 0),
                             (176, 25, 0)):
        x, z = at(th, UT_R)
        R = _ut_ring(th, x, z) - 46.0
        x, z = at(th, R)
        if any(math.hypot((x - cx) / (rx + 26), (z - cz) / (rz + 26)) < 1 for cx, cz, rx, rz, _ in UT_PITS):
            continue
        f = Frame(x, 0.0, z, math.atan2(UT_C[0] - x, UT_C[1] - z))           # (its +Z looks to the centre)
        f.o.y = top(*f(0, 0, 8).xz) - 1.0                                    # (its threshold on the slope before it)
        mouth(b, f, wide, wide * 1.7, 46.0, mul(UT_WORK, 0.86))
        if buried:                                                           # choked with fallen rock and snow
            for k in range(5):
                s = rng.uniform(7, 12)
                ico(b, tuple(f(rng.uniform(-wide / 2, wide / 2), s * 0.4, rng.uniform(2, 16))), s, ROCKP,
                    mul(UT_IRON, rng.uniform(0.9, 1.2)), squash=(1.1, 0.8, 1.0), jitter=0.24)
            drift(b, *f(0, 1.0, 12), wide * 0.8, rng)
        else:
            drift(b, *f(wide * 0.6, 0.6, 12), wide * 0.55, rng)

    # --- where the ring was thrown down: screes of broken rock
    for c, hw, dep in UT_BREACH[1:]:
        for _ in range(16):
            th = c + rng.uniform(-1.2, 1.2) * hw
            x, z = at(th, UT_R + rng.uniform(-90, 110))
            s = rng.uniform(6, 15)
            ico(b, (x, top(x, z) + s * 0.25, z), s, ROCKP, mul(UT_IRON, rng.uniform(0.85, 1.2)), squash=(1.1, 0.75, 1.0),
                jitter=0.26)

    # --- the fires, almost out: a dull red glow far down in the great pit and in one of the lesser
    embers = []
    for (cx, cz, rx, rz, bottom), n_coal in ((UT_PITS[0], 10), (UT_PITS[1], 5)):
        y = bottom + LIFT + 0.8
        ex, ez = cx + rx * 0.08, cz - rz * 0.16                              # (toward the back, so it shows from the front)
        rr = rx * 0.4
        coals = []
        for i in range(n_coal):
            a, d = rng.uniform(0, math.tau), rr * math.sqrt(rng.uniform(0.0, 1.0))
            qx, qz = ex + d * math.cos(a), ez + d * math.sin(a)
            sz, m, ph = rng.uniform(2.8, 5.6) * (1.3 if i == 0 else 1.0), rng.choice((4, 5)), rng.uniform(0, math.tau)
            b.face([(qx + sz * rng.uniform(0.75, 1.2) * math.cos(ph + math.tau * k / m), y,
                     qz + sz * rng.uniform(0.75, 1.2) * math.sin(ph + math.tau * k / m)) for k in range(m)], GLOW,
                   UT_EMBER[0 if i == 0 else rng.choice((1, 1, 2))], d=(0, 1, 0))
            coals.append((qx, qz))
        for i, (qx, qz) in enumerate(coals[1:], 1):                          # cracks of fire between them
            ox, oz = min(coals[:i], key=lambda c: math.hypot(c[0] - qx, c[1] - qz))
            L = math.hypot(ox - qx, oz - qz) or 1
            nx, nz = -(oz - qz) / L * 0.9, (ox - qx) / L * 0.9
            b.face([(qx + nx, y - 0.2, qz + nz), (ox + nx, y - 0.2, oz + nz), (ox - nx, y - 0.2, oz - nz),
                    (qx - nx, y - 0.2, qz - nz)], GLOW, UT_EMBER[2], d=(0, 1, 0))
        embers.append([round(ex, 1), round(y, 1), round(ez, 1), round(rr, 1)])

    # --- snow and ice drifted in the hollows: banks under the north wall, in the gate, in the cold pit
    for _ in range(26):
        th = rng.uniform(95, 265)
        x, z = at(th, UT_R)
        x, z = at(th, _ut_ring(th, x, z) - rng.uniform(64, 96))
        if abs(ground(x, z) - _ut_floor(x, z)) > 4:
            continue
        drift(b, x, floor(x, z) + 0.4, z, rng.uniform(12, 24), rng)
    for x, z, r in ((-22, GZ - 26, 13), (20, GZ - 34, 11), (-10, GZ + 30, 12), (16, GZ + 58, 12)):
        drift(b, x, top(x, z) + 0.5, z, r, rng)
    cx, cz, rx, rz, bottom = UT_PITS[2]                                      # the third pit: cold, choked with ice
    for _ in range(7):
        a, d = rng.uniform(0, math.tau), rng.uniform(0, 0.62)
        drift(b, cx + rx * d * math.cos(a), bottom + LIFT + 1.0, cz + rz * d * math.sin(a), rng.uniform(9, 14), rng, h=0.5,
              col=rng.choice((UT_ICE, UT_SNOW)))
    # (for the client's effects; model metres. Pits: x, the y of the bottom, z, radius along X, along Z.)
    utumno.extra = {"gate": [0.0, round(sill, 1), GZ], "towers": tops,
                    "pits": [[cx, bottom, cz, rx, rz] for cx, cz, rx, rz, bottom in UT_PITS],
                    "embers": embers, "floor": UT_FLOOR}
    return b, (2 * E, 2 * E), 330


# ============================================================ Angband in ruin
AN_E = 270.0
AN_CLIFF = -46.0                    # the cliff's foot behind the gate
AN_GW = 92.0                        # half the width of the gate's face, where the cliff runs straight


def _an_cliff_z(x):
    w = smooth(AN_GW * 0.7, AN_GW * 1.3, abs(x))
    return AN_CLIFF - 46.0 * (x / AN_E) ** 2 * w + 16.0 * fbm(x, 0.0, 70, 3, 5.0) * w


def _an_raw(x, z):
    n = fbm(x, z, 60, 3, 5.0)
    n2 = fbm(x, z, 22, 2, 9.0)
    d = _an_cliff_z(x) - z                                                   # > 0 behind the cliff's foot
    ridge = 168.0 + 34.0 * math.sin(x * 0.021 + 0.6) + 20.0 * math.sin(x * 0.047 + 2.0)
    hill = ridge * 0.78 * smooth(-4, 30, d) + ridge * 0.22 * smooth(30, 190, d) + (26 * n + 9 * n2) * smooth(0, 50, d)
    plain = (5.0 * n2 + 3.0 * n) * (1 - smooth(110, 200, z)) - 9.0 * smooth(150, 240, z)
    e = (abs(x / AN_E) ** 4 + abs(z / AN_E) ** 4) ** 0.25
    y = plain + hill * (1 - smooth(0.55, 0.93, e + 0.12 * n)) ** 1.3          # (the mountain falls away at the sides)
    k = smooth(0.86, 0.99, e)
    return y * (1 - k) - 9.0 * k


def angband_ruin():
    """Silm 'Of the Coming of the Elves and the Captivity of Melkor': Angband, the fortress and armoury Melkor built
    near the north-western shores of Middle-earth against an assault from the West; when the Valar overthrew him they
    did not search out all the deep places of Angband, and evil things lingered there. Silm 'Of the Flight of the
    Noldor': on his return Melkor 'delved anew its vast vaults and dungeons', and above its gates reared the towers of
    Thangorodrim. Drawn as it lay before that return (YT 1490): a black iron-grey mountain wall, snow on its heights,
    a sheer cliff at its foot; in the cliff the great gate, its piers broken (the right lower), the arch fallen, the
    doors of iron thrown down before it, and the gate's mouth black; two shattered towers before the cliff, stumps of
    the forward wall between them and on beyond, great blocks fallen on the ground before the gate, the mouths of lesser
    vaults in the cliff's foot, crags along the crest. No living thing, no fire. Every shape is ours. Original design."""
    b = B(9911)
    rng = b.rng
    E = AN_E
    ground = _an_raw

    def top(x, z):
        return ground(x, z) + LIFT

    def paint(x, z, y, n):
        v = 0.84 + 0.24 * fbm(x, z, 22, 3, 4.0)
        snowy = 1.2 * fbm(x, z, 80, 2, 13.0) + 0.3 * max(0.0, -n.z) + 0.5 * smooth(60, 140, y)
        if n.y > 0.8 and snowy > 0.3:
            return PAINT, mul(UT_SNOW, 0.86 + 0.14 * min(1.0, v))
        if n.y > 0.45 and n.z < -0.25 and snowy > 0.5:
            return PAINT, mul(UT_ICE, 0.84 + 0.16 * min(1.0, v))
        rust = smooth(0.12, 0.4, fbm(x, z, 48, 2, 21.0))
        if y < 12 and n.y > 0.8:                                             # the trodden ground before the gate: cinder-grey
            return ROCKP, mul(_mix(UT_IRON, UT_RUST, 0.45), 0.62 * v)
        return ROCKP, mul(_mix(UT_IRON, UT_RUST, 0.6 * rust), (0.42 + 0.62 * n.y) * v)
    xs = _steps(-E, -150, 9)[:-1] + _steps(-150, 150, 40) + _steps(150, E, 9)[1:]
    zs = _steps(-E, -110, 12)[:-1] + _steps(-110, 120, 36) + _steps(120, E, 10)[1:]
    _field(b, xs, zs, ground, paint, skirt_col=mul(UT_IRON, 0.6))

    # --- crags along the crest and on the heights
    for k in range(17):
        x = -E * 0.86 + 2 * E * 0.86 * (k + rng.uniform(0.2, 0.8)) / 17
        z = _an_cliff_z(x) - rng.uniform(70, 170)
        if abs(z) > E * 0.86:
            continue
        h = rng.uniform(34, 70) * (1.25 if k % 4 == 1 else 1.0)
        shard(b, x, z, top(x, z) - 4, rng.uniform(14, 22), h, (rng.uniform(-0.12, 0.12), rng.uniform(0.0, 0.16)), rng,
              mul(UT_IRON, rng.uniform(0.66, 0.86)), frost=UT_SNOW)

    # --- the great gate in the cliff
    sill = top(0, AN_CLIFF + 30)
    GZ = AN_CLIFF + 8.0
    f = Frame(0, sill, GZ, 0)
    GW = mul(UT_WORK, 0.86)
    mouth(b, Frame(0, sill, GZ - 6.0, 0), 50.0, 70.0, 46.0, mul(UT_WORK, 0.8))
    wedge(b, f, [(-72, -12), (-40, -12), (-40, 132), (-72, 146)], -14, 14, STONE, GW)              # the left pier
    wedge(b, f, [(-40, 96), (-16, 120), (-22, 134), (-40, 132)], -12, 12, STONE, mul(GW, 1.06))     # the arch's stump
    wedge(b, f, [(-72, 146), (-48, 136), (-52, 158), (-72, 164)], -11, 11, STONE, mul(GW, 0.9))
    wedge(b, f, [(40, -12), (72, -12), (72, 84), (40, 98)], -14, 14, STONE, GW)                     # the right, broken lower
    wedge(b, f, [(40, 98), (72, 84), (66, 106), (52, 112)], -11, 11, STONE, mul(GW, 0.9))
    wedge(b, f, [(-40, -12), (40, -12), (40, 1.4), (-40, 1.4)], -6, 30, STONE, mul(UT_WORK, 0.6))   # the threshold
    BAND = (0.21, 0.21, 0.24)

    def leaf(c, size, rot, bands):
        M = Euler(rot, "XYZ").to_matrix()
        block(b, c, size, rot, PAINT, UT_DOOR)
        for kb in bands:
            block(b, Vector(c) + M @ Vector((0, size[1] / 2 + 0.5, kb * size[2])), (size[0] + 1.6, 1.3, 4.0), rot, PAINT, BAND)
    zc = GZ + 64.0                                                           # the doors of iron, thrown down
    leaf((-30.0, top(-30, zc) + 4.6, zc), (34.0, 5.5, 76.0), (0.03, 0.18, 0.04), (-0.34, -0.1, 0.14, 0.36))
    zc = GZ + 92.0
    leaf((40.0, top(40, zc) + 4.4, zc), (34.0, 5.5, 52.0), (0.05, -0.62, -0.05), (-0.22, 0.22))
    zc = GZ + 40.0
    leaf((70.0, top(70, zc) + 4.4, zc), (30.0, 5.5, 24.0), (0.08, 0.3, 0.12), (0.0,))

    # --- two shattered towers before the cliff, and the stumps of the forward wall
    TZ = GZ + 46.0
    tops = []
    for sx, stages, bite in ((-1, 2, 0.9), (1, 1, -1.2)):
        x = sx * 118.0
        hi = _ut_tower(b, x, TZ, top(x, TZ) - 2, 22.0, 120.0, rng, mul(UT_WORK, 0.84), bite, stages=stages)
        tops.append([x, round(hi, 1), TZ])
        drift(b, x - 6, top(x, TZ) + 1, TZ - 30, 26, rng)
    for x0, x1 in ((-240, -146), (-90, -76), (76, 90), (146, 236)):
        x = x0
        while x < x1:
            L = rng.uniform(16, 26)
            xm = min(x + L / 2, x1)
            z = TZ + 6 * math.sin(xm * 0.02) - (14.0 * (abs(xm) - 140) / 100 if abs(xm) > 140 else 0)
            if abs(z) < E * 0.9:
                h = rng.uniform(6, 34) if abs(xm) > 100 else rng.uniform(26, 48)
                block(b, (xm, top(xm, z) + h / 2 - 3, z), (L, h, 15.0), (0, rng.uniform(-0.08, 0.08), rng.uniform(-0.05, 0.05)),
                      STONE, mul(UT_WORK, rng.uniform(0.74, 0.86)), frost=UT_SNOW)
            x += L + rng.uniform(4, 20)

    # --- the mouths of lesser vaults in the cliff's foot
    for x, w, h in ((-190.0, 22.0, 30.0), (176.0, 26.0, 36.0), (-130.0, 16.0, 22.0)):
        z = _an_cliff_z(x) + 4.0
        mouth(b, Frame(x, top(x, z + 12), z, 0), w, h, 24.0, mul(UT_WORK, 0.72))

    # --- great blocks fallen before the gate, snow drifted against them
    for x, z, s, mat in ((-96, 120, 24, STONE), (16, 150, 26, STONE), (104, 118, 20, STONE), (-40, 176, 16, ROCKP),
                         (66, 182, 15, STONE), (-150, 140, 14, ROCKP), (150, 160, 14, STONE), (-8, 104, 11, STONE)):
        sz = (s * rng.uniform(0.8, 1.2), s * rng.uniform(0.55, 0.8), s * rng.uniform(0.9, 1.4))
        col = mul(UT_WORK, rng.uniform(0.74, 0.9)) if mat == STONE else mul(UT_IRON, 1.05)
        block(b, (x, top(x, z) + sz[1] * 0.28, z), sz, (rng.uniform(-0.35, 0.35), rng.uniform(0, 3), rng.uniform(-0.3, 0.3)),
              mat, col, frost=UT_SNOW)
        drift(b, x - 2, top(x, z) + 1.0, z - s * 0.55, s * 0.5, rng)
    angband_ruin.extra = {"gate": [0.0, round(sill, 1), GZ], "towers": tops}
    return b, (2 * E, 2 * E), 240


# ============================================================ catalog
SCE = "Silm 'Of the Coming of the Elves and the Captivity of Melkor'"
CATALOG = [
    ("cuivienen", cuivienen, "elf", "landmark", "place/cuivienen",
     f"{SCE}; The War of the Jewels, 'Quendi and Eldar' (the legend of the Awakening): Cuiviénen, the Water of "
     "Awakening, a bay of the inland Sea of Helcar under the Orocarni, where the first Elves awoke beneath the stars. "
     "A horseshoe of red-brown cliffs open to the front (+Z, the sea); at its head the great cliff and its waterfall, "
     "falling into a dark still pool; three green vales opening on the water, the first small, the second larger with "
     "a stream and a grove of birches, the third the deepest and widest with a firwood on its hillside; the Wild Wood "
     "on the heights. No buildings: the text names none. The stream above the fall, the stars mirrored on the water "
     "and three small boats on the strand are ours. Original design."),
    ("utumno", utumno, "dark", "ruin", "place/utumno",
     f"Silm 'Of the Beginning of Days'; {SCE}: Utumno, Melkor's first and greatest fortress, delved under the Iron "
     "Mountains in the far north, vast and very cold, its pits going deep, fires in its deeps; the Valar broke its "
     "gates and unroofed its halls, and many of its vaults and caverns they never found. Drawn in ruin, four centuries "
     "after: a broken ring of black iron-grey crags; at the front (+Z) the great gate between two shattered towers, "
     "its iron doors thrown down, huge blocks fallen before it; within, roofless halls: broken pillars, the last ribs "
     "of the vaults, the floor split by a chasm running to the great pit, lesser pits, dark mouths of vaults in the "
     "cliffs' feet; a dull glow of embers deep in two pits; snow and ice in the hollows and on the north (-Z) sides. "
     "The towers, the pillars and every shape are ours. Original design."),
    ("angband-ruin", angband_ruin, "dark", "ruin", "place/angband",
     f"{SCE}; Silm 'Of the Flight of the Noldor': Angband, Melkor's fortress and armoury in the north-west of "
     "Middle-earth; the Valar did not search out all its deep places when they overthrew him, and on his return (YT 1495) "
     "he delved anew its vaults and reared Thangorodrim over its gates. Drawn in ruin before that return: a black "
     "iron-grey mountain wall, snow on its heights, a sheer cliff at its foot; the great gate in the cliff, its piers "
     "broken and its arch fallen, the doors of iron thrown down, the gateway black; two shattered towers before it, "
     "stumps of the forward wall, great fallen blocks, the mouths of lesser vaults, crags on the crest. Shown until "
     "YT 1495 (heroes.js UNTIL); after it Thangorodrim's piece carries the gates. Every shape is ours. Original design."),
]


if __name__ == "__main__":
    F.CATALOG = CATALOG
    F.main()
