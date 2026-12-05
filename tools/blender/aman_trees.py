"""The Two Trees of Valinor on the green mound Ezellohar, with the Wells of Varda: in flower (Telperion silver, Laurelin
gold), and dead after the Darkening. The centre piece of the Years of the Trees.

Listed in aman_valar.py's catalog (make_map_aman.py); runs alone too:
  "C:\\Program Files\\Blender Foundation\\Blender 5.3\\blender.exe" -b --factory-startup \\
      -P tools/blender/aman_trees.py -- --out build/pieces/trees --preview build/pieces/trees/preview

Same conventions as make_map_free.py: real metres, +Y up, the front toward +Z, a base below y=0, one mesh and at most 4
materials a piece. What is made of light (the flowers, the silver under Telperion's leaves, the gold at the edges of
Laurelin's, the dew and the rain, the light hoarded in the Wells) is in the GLOW material: its vertex colour is the
colour of its light, and the client makes it shine as each Tree waxes and wanes (settlements.js, tree-shine.js).

Drawn from the text only (The Silmarillion, 'Of the Beginning of Days' and 'Of the Darkening of Valinor'; facts in
docs/research/2026-12-aman.md). The text gives the leaves, the flowers, the dews and the vats; the shapes of the Trees
(Telperion wide and tiered, Laurelin a round billowing crown with hanging clusters), the rills that carry their light
down the mound to the vats, and every measure here are ours. Nothing is copied from maps, films, games or paintings.
"""
import math
import os
import random
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_map_free as F  # noqa: E402
from make_map_free import B, GLOW, GRASSP, LIFT, PAINT, WHITE, bole, cone, fbm, ico, mul, radial, revolve, smooth  # noqa: E402

# ============================================================ shared parts
_ICO = {}


def _unit_ico(sub):
    """The unit icosphere's points and faces, `sub` times divided."""
    if sub not in _ICO:
        t = (1 + 5 ** 0.5) / 2
        V = [Vector(v).normalized() for v in ((-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t),
                                              (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1))]
        Fc = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6),
              (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7),
              (9, 8, 1)]
        for _ in range(sub):
            cache, nf = {}, []

            def mid(i, j):
                k = (min(i, j), max(i, j))
                if k not in cache:
                    V.append(((V[i] + V[j]) / 2).normalized())
                    cache[k] = len(V) - 1
                return cache[k]
            for a, e, c in Fc:
                ab, bc, ca = mid(a, e), mid(e, c), mid(c, a)
                nf += [(a, ab, ca), (e, bc, ab), (c, ca, bc), (ab, bc, ca)]
            Fc = nf
        _ICO[sub] = (V, Fc)
    return _ICO[sub]


def mass(b, c, r, colfn, squash=(1, 1, 1), sub=1, jitter=0.16, under=1.0):
    """A faceted mass of leaves (or rock): an icosphere pulled about, each face coloured by colfn(normal, centre) ->
    (mat, col), so a crown can be one colour above and another beneath. `under` < 1 flattens its lower half (a cushion
    of leaves: domed above, nearly flat beneath)."""
    V, Fc = _unit_ico(sub)
    rng = b.rng
    cv = Vector(c)
    pts = [Vector((c[0] + v.x * r * squash[0] * (1 + rng.uniform(-jitter, jitter)),
                   c[1] + v.y * (under if v.y < 0 else 1.0) * r * squash[1] * (1 + rng.uniform(-jitter, jitter)),
                   c[2] + v.z * r * squash[2] * (1 + rng.uniform(-jitter, jitter)))) for v in V]
    for f in Fc:
        q = [pts[i] for i in f]
        n = (q[1] - q[0]).cross(q[2] - q[0])
        if n.length < 1e-9:
            continue
        n.normalize()
        cen = (q[0] + q[1] + q[2]) / 3
        if n.dot(cen - cv) < 0:
            n = -n
        mat, col = colfn(n, cen)
        b.face(q, mat, col, away=c)


def gem(b, c, r, up, down, mat, col, n=4, phase=0.0):
    """A small faceted jewel: a flower, a drop of light."""
    x, y, z = c
    ring = [(x + r * math.cos(phase + math.tau * k / n), y, z + r * math.sin(phase + math.tau * k / n)) for k in range(n)]
    for k in range(n):
        a, e = ring[k], ring[(k + 1) % n]
        b.face([a, e, (x, y + up, z)], mat, mul(col, 1.0 if k % 2 else 0.9), away=c)
        b.face([a, e, (x, y - down, z)], mat, mul(col, 0.8), away=c)


def limb(b, pts, radii, mat, col, n=7):
    """A limb through the points, tapering through the radii."""
    for (p0, p1), (r0, r1) in zip(zip(pts[:-1], pts[1:]), zip(radii[:-1], radii[1:])):
        bole(b, p0, p1, r0, r1, mat, col, n=n)


def _extent(vs):
    """Where a crown of leaves stands: its centre (x, y, z), its radius about the vertical through it, its half-height."""
    lo = [min(v[i] for v in vs) for i in range(3)]
    hi = [max(v[i] for v in vs) for i in range(3)]
    c = tuple(round((a + e) / 2, 1) for a, e in zip(lo, hi))
    return c, round(max(math.hypot(v[0] - c[0], v[2] - c[2]) for v in vs), 1), round((hi[1] - lo[1]) / 2, 1)


def _lerp(p, q, t):
    return tuple(a + (c - a) * t for a, c in zip(p, q))


# ============================================================ Ezellohar
MOUND_FLAT = 150.0                 # Ezellohar: a broad green mound, its top 300 m across, 40 m high
MOUND_R = 252.0
MOUND_H = 40.0
DISC_R = 300.0
TREE_X = 112.0                     # Telperion at x = -112, Laurelin at x = +112: their crowns just meet over the mound
WELL_R = 38.0
WELLS = ((-124.0, 214.0), (124.0, 214.0))     # the silver vat below Telperion, the golden below Laurelin

# Telperion: dark green leaves, shining silver beneath; a silver-white trunk. Laurelin: young green edged with gold; a
# golden trunk. (Linear colours; a clear green in PAINT is darkened by leaf() to the map's own deep greens.)
T_BARK = (0.76, 0.78, 0.84)
T_GREEN = (0.3, 0.54, 0.31)
T_SILVER = (0.86, 0.9, 0.98)
T_UNDER = (0.5, 0.58, 0.78)        # the silver beneath the leaves, as light: dimmer than the flowers
T_PALE = (0.56, 0.7, 0.62)         # a leaf half turned: green going to silver
T_FLOWER = (0.95, 0.98, 1.0)
L_BARK = (0.84, 0.6, 0.19)
L_GREEN = (0.52, 0.595, 0.09)      # the new-opened beech: a yellow green, kept from leaf() by its red
L_AMBER = (0.84, 0.52, 0.08)
L_GOLD = (1.0, 0.84, 0.24)
L_EDGE = (0.86, 0.6, 0.14)         # the gold at the leaves' edges, as light: dimmer than the flowers
FLAME = (1.0, 0.7, 0.16)
MOUTH = (1.0, 0.9, 0.5)
SILVER_LIGHT = [(0.93, 0.96, 1.0), (0.84, 0.88, 0.96), (1.0, 1.0, 1.0), (0.88, 0.92, 0.98)]
GOLD_LIGHT = [(1.0, 0.8, 0.28), (1.0, 0.7, 0.18), (1.0, 0.88, 0.45), (0.98, 0.76, 0.22)]

# The two forms. A fluted trunk divides at `fork` into `leaders`, great stems that lean out by `spread` and rise to
# `top`; boughs leave them in loose tiers: (height, how many, length, pitch at the stem, pitch at the end, how many
# lesser boughs each, whether a bough bears leaves half-way too), as fractions of the Tree's height and in radians.
TELPERION = dict(seed=4101, x=-TREE_X, H=335.0, girth=0.06, lean=-7.0, fork=0.31, top=0.84, flutes=9, leaders=4, spread=0.12,
                 tiers=[(0.36, 6, 0.225, 0.3, -0.1, 2, True), (0.5, 6, 0.24, 0.4, -0.02, 2, True),
                        (0.64, 5, 0.2, 0.52, 0.06, 1, True), (0.75, 4, 0.135, 0.7, 0.2, 1, False)])
LAURELIN = dict(seed=4102, x=TREE_X, H=300.0, girth=0.07, lean=6.0, fork=0.29, top=0.83, flutes=8, leaders=4, spread=0.15,
                tiers=[(0.36, 5, 0.26, 0.82, -0.12, 2, True), (0.52, 5, 0.22, 0.86, 0.0, 1, False),
                       (0.66, 4, 0.17, 0.95, 0.15, 1, False), (0.77, 3, 0.1, 1.05, 0.4, 0, False)])


def mound(x, z):
    r = math.hypot(x, z)
    return MOUND_H * (1 - smooth(MOUND_FLAT, MOUND_R, r)) + 1.1 * fbm(x, z, 70, 2, 3.0) - 0.4


def _arc(r, p0, az, el0, el1, L, n, wig):
    """A bough's line: from p0 heading az, its pitch going from el0 to el1 along its length L, wandering a little."""
    pts = [Vector(p0)]
    a = az
    for k in range(n):
        el = el0 + (el1 - el0) * (k + 0.5) / n
        a += r.uniform(-wig, wig)
        pts.append(pts[-1] + Vector((math.cos(a) * math.cos(el), math.sin(el), math.sin(a) * math.cos(el))) * (L / n))
    return pts, a


def _along(pts, t):
    """The point a fraction t along a line of points (by count, not length)."""
    f = t * (len(pts) - 1)
    i = min(int(f), len(pts) - 2)
    return pts[i].lerp(pts[i + 1], f - i)


def _bones(T):
    """The skeleton of one of the Trees, the same alive and dead: the fluted trunk and its roots, the great stems it
    divides into, the boughs in their tiers, their lesser boughs, and the tips where the leaves are borne. Its own
    random stream, so nothing else moves it."""
    r = random.Random(T["seed"])
    x, H = T["x"], T["H"]
    y0 = mound(x, 0.0)
    tr = H * T["girth"]
    lean, fork, top = T["lean"], T["fork"], T["top"]

    def stem(t):                                                       # the trunk's line at a height (fraction of H)
        return Vector((x + lean * t + 5.0 * math.sin(t * 5.2 + T["seed"]), y0 + H * t, 4.0 * math.sin(t * 4.1 + 1.3)))

    def stem_r(t):
        return tr * (0.3 + 0.7 * max(0.0, 1 - t / top) ** 0.75)
    la = r.uniform(0, math.tau)
    lead_az = [la + math.tau * j / T["leaders"] + r.uniform(-0.2, 0.2) for j in range(T["leaders"])]
    lead_k = [r.uniform(0.85, 1.15) for _ in lead_az]
    lead_top = [top + r.uniform(-0.03, 0.03) for _ in lead_az]

    def leader(j, t):                                                  # a great stem at a height: out, then up
        u = min(1.0, max(0.0, (t - fork) / (lead_top[j] - fork)))
        off = H * T["spread"] * lead_k[j] * math.sin(u * math.pi / 2) ** 0.8
        c = stem(fork)
        a = lead_az[j] + 0.25 * math.sin(u * 3.0 + j)
        return Vector((c.x + off * math.cos(a), y0 + H * t, c.z + off * math.sin(a)))
    limbs, tips = [], []
    for j in range(T["leaders"]):
        ts = [fork + (lead_top[j] - fork) * k / 5 for k in range(6)]
        limbs.append(dict(pts=[leader(j, t) for t in ts], radii=[stem_r(t) * (0.66 if k else 0.8) for k, t in enumerate(ts)],
                          level=0, main=-1, n=7))
        tips.append((leader(j, lead_top[j]) + Vector((0, H * 0.03, 0)), lead_az[j], 0.9, 0, -1))
    main = 0
    for ti, (h, count, L, e0, e1, lesser, half) in enumerate(T["tiers"]):
        a0 = r.uniform(0, math.tau)
        for k in range(count):
            az = a0 + math.tau * k / count + r.uniform(-0.2, 0.2)
            j = min(range(T["leaders"]), key=lambda q: abs(math.remainder(az - lead_az[q], math.tau)))
            hh = min(h + r.uniform(-0.03, 0.03), lead_top[j] - 0.02)
            LL = H * L * r.uniform(0.86, 1.14)
            pts, a_end = _arc(r, leader(j, hh), az, e0 + r.uniform(-0.1, 0.1), e1 + r.uniform(-0.07, 0.07), LL, 4, 0.11)
            r0 = stem_r(hh) * 0.46
            limbs.append(dict(pts=pts, radii=[r0, r0 * 0.74, r0 * 0.54, r0 * 0.38, r0 * 0.2], level=1, main=main, n=6, tier=ti, az=az))
            size = (1.0, 0.94, 0.84, 0.72)[ti]
            tips.append((pts[-1], a_end, size, 1, main))
            if half:
                tips.append((_along(pts, 0.56) + Vector((0, LL * 0.06, 0)), az, size * 0.8, 1, main))
            for q in range(lesser):
                t = (0.44, 0.7)[q] + r.uniform(-0.05, 0.05)
                side = (1 if (q + k) % 2 else -1) * r.uniform(0.65, 1.0)
                qpts, qa = _arc(r, _along(pts, t), az + side, e0 * 0.5 + r.uniform(-0.05, 0.1), e1 - 0.06 + r.uniform(-0.08, 0.05),
                                LL * r.uniform(0.46, 0.6), 3, 0.14)
                qr = r0 * (0.74 - 0.3 * t) * 0.62
                limbs.append(dict(pts=qpts, radii=[qr, qr * 0.72, qr * 0.5, qr * 0.26], level=2, main=main, n=5, tier=ti))
                tips.append((qpts[-1], qa, size * 0.8, 2, main))
            main += 1
    # the roots: one under each ridge of the fluted trunk, running out and down into the mound
    roots = []
    m = T["flutes"]
    for k in range(m):
        a = math.tau * k / m + 0.2
        L = tr * r.uniform(3.2, 4.4)
        ex, ez = x + L * math.cos(a + r.uniform(-0.15, 0.15)), L * math.sin(a + r.uniform(-0.15, 0.15))
        roots.append(((x + tr * 1.25 * math.cos(a), y0 + H * 0.05, tr * 1.25 * math.sin(a)),
                      (x + L * 0.5 * math.cos(a), mound(x + L * 0.5 * math.cos(a), L * 0.5 * math.sin(a)) + tr * 0.34,
                       L * 0.5 * math.sin(a)), (ex, mound(ex, ez) - 4, ez)))
    return dict(T=T, y0=y0, tr=tr, x=x, H=H, stem=stem, stem_r=stem_r, limbs=limbs, tips=tips, roots=roots,
                mains=main, fx=stem(fork).x)


def _trunk(b, S, ridge, groove):
    """The trunk from under the mound to the fork: fluted like a great pillar, flaring into its roots."""
    T, tr, x, y0, H = S["T"], S["tr"], S["x"], S["y0"], S["H"]
    m, n = T["flutes"], T["flutes"] * 3
    rings = []
    K = 8
    for i in range(K + 1):
        t = i / K                                                      # 0 under the ground .. 1 at the fork
        h = -0.045 + (T["fork"] + 0.045) * t                           # as a fraction of H
        c = S["stem"](max(h, 0.0))
        c.y = y0 + H * h
        R = S["stem_r"](max(h, 0.0)) * (1 + 1.05 * math.exp(-t * 6.5))
        A = 0.2 * math.exp(-t * 3.2) + 0.045
        tw = 0.5 * t
        rings.append([(c.x + R * (1 + A * math.cos(m * (math.tau * k / n) - 0.2 * m)) * math.cos(math.tau * k / n + tw), c.y,
                       c.z + R * (1 + A * math.cos(m * (math.tau * k / n) - 0.2 * m)) * math.sin(math.tau * k / n + tw))
                      for k in range(n)])
    for i in range(K):
        mid = S["stem"](max(0.0, -0.045 + (T["fork"] + 0.045) * (i + 0.5) / K))
        mid.y = (rings[i][0][1] + rings[i + 1][0][1]) / 2
        for k in range(n):
            k2 = (k + 1) % n
            w = 0.5 + 0.5 * math.cos(m * (math.tau * (k + 0.5) / n) - 0.2 * m)   # 1 on a ridge, 0 in a groove
            col = tuple(g + (rr - g) * w for rr, g in zip(ridge, groove))
            b.face([rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k]], PAINT,
                   mul(col, 0.9 + 0.1 * (i / K) + 0.04 * math.sin(k * 2.3 + i)), away=mid)


def _wood(b, S, bark, groove=None, skip=(), root_col=None):
    """The wood of a Tree: the fluted trunk, the roots, the stem and every bough but those of the `skip`ped mains."""
    tr = S["tr"]
    _trunk(b, S, bark, groove or mul(bark, 0.7))
    for p0, p1, p2 in S["roots"]:
        limb(b, [p0, p1, p2], [tr * 0.5, tr * 0.34, tr * 0.1], PAINT, root_col or mul(bark, 0.9), n=5)
    for Lm in S["limbs"]:
        if Lm["main"] in skip:
            continue
        k = (1.0, 0.96, 0.9)[Lm["level"]]
        limb(b, Lm["pts"], Lm["radii"], PAINT, mul(bark, k), n=Lm["n"])


def _leaf(b, p, d, L, W, top, under, fold=0.12):
    """One great leaf, two-sided: from p along d, L long and W wide, a shallow fold along its midrib; `top` and `under`
    are (mat, col)."""
    p = Vector(p)
    d = Vector(d).normalized()
    side = d.cross(Vector((0, 1, 0)))
    if side.length < 1e-6:
        side = Vector((1, 0, 0))
    side.normalize()
    up = side.cross(d).normalized()
    tip = p + d * L
    mid = p + d * (L * 0.45)
    a, c = mid + side * (W / 2) - up * (L * fold), mid - side * (W / 2) - up * (L * fold)
    for q, (mat, col), sh in (([p, a, tip], top, 1.0), ([p, tip, c], top, 0.9)):
        b.face(q, mat, mul(col, sh), d=up)
    lo = -up * 0.35
    for q, (mat, col), sh in (([p + lo, a + lo, tip + lo], under, 1.0), ([p + lo, tip + lo, c + lo], under, 0.88)):
        b.face(q, mat, mul(col, sh), d=-up)


def _star(b, c, r, col, heart, n=5, phase=0.0, tilt=(0.0, 0.0)):
    """A flower of Telperion open to the sky: a star of petals of light about a bright heart."""
    x, y, z = c
    for k in range(n):
        a = phase + math.tau * k / n
        a0, a1 = a - math.tau / n * 0.32, a + math.tau / n * 0.32
        tip = (x + r * math.cos(a), y + r * (0.22 + tilt[0] * math.cos(a) + tilt[1] * math.sin(a)), z + r * math.sin(a))
        b.face([(x + r * 0.3 * math.cos(a0), y, z + r * 0.3 * math.sin(a0)), tip,
                (x + r * 0.3 * math.cos(a1), y, z + r * 0.3 * math.sin(a1))], GLOW, mul(col, 0.92 + 0.08 * (k % 2)), d=(0, 1, 0))
    gem(b, (x, y + r * 0.08, z), r * 0.3, r * 0.34, r * 0.1, GLOW, heart, n=n, phase=phase)


def _dapple(b, rng, cx, R, n, cols, mat=GLOW, r0=0.0):
    """Light fallen on the mound under a Tree: small bright flecks lying on the grass."""
    for _ in range(n):
        a, d = rng.uniform(0, math.tau), r0 + (R - r0) * math.sqrt(rng.uniform(0.02, 1))
        x, z = cx + d * math.cos(a), d * math.sin(a)
        if math.hypot(x, z) > MOUND_R - 20:
            continue
        s = rng.uniform(2.4, 5.0)
        ph = rng.uniform(0, math.tau)
        pts = []
        for k in range(4):
            px, pz = x + s * (1.5 if k % 2 else 0.8) * math.cos(ph + k * math.pi / 2), z + s * (1.5 if k % 2 else 0.8) * math.sin(ph + k * math.pi / 2)
            pts.append((px, mound(px, pz) + LIFT + 0.5, pz))
        b.face(pts, mat, mul(rng.choice(cols), rng.uniform(0.6, 0.85)), d=(0, 1, 0))


def well(b, x, z, R, light=None, dry=False):
    """One of the Wells of Varda (Silm: Of the Beginning of Days): a great round vat of white stone, stepped, brimming
    with hoarded light (or empty and dry)."""
    n = 32
    rim = (0.96, 0.95, 0.91) if not dry else (0.62, 0.61, 0.59)
    level = 8.0 if not dry else 1.5                                     # the light's level (the rim stands above it)
    revolve(b, x, -6, z, [(R + 13, 0), (R + 13, 8.4), (R + 8, 8.4), (R + 8, 11.6), (R + 4, 11.6), (R + 4, 15.0),
                          (R, 15.0), (R, 6 + level)], n, WHITE, rim, shade=0.08)
    for k in range(8):                                                  # eight low piers about the rim
        a = math.tau * (k + 0.5) / 8
        px, pz = x + (R + 2) * math.cos(a), z + (R + 2) * math.sin(a)
        revolve(b, px, 9.0, pz, [(3.2, 0), (3.2, 4.2), (2.2, 5.6), (0.0, 7.4)], 6, WHITE, rim, phase=a)
    if dry:
        for k in range(n):                                              # the dry floor, stained where the light lay
            a0, a1 = math.tau * k / n, math.tau * (k + 1) / n
            b.face([(x, 1.5, z), (x + R * math.cos(a0), 1.5, z + R * math.sin(a0)),
                    (x + R * math.cos(a1), 1.5, z + R * math.sin(a1))], PAINT,
                   mul((0.13, 0.125, 0.12), 0.75 + 0.25 * ((k * 5) % 3) / 2), d=(0, 1, 0))
        return
    y = level
    ri = R * 0.56
    rj = R * 0.24
    for k in range(n):                                                  # the light: a low faceted swell, glittering
        a0, a1 = math.tau * k / n, math.tau * (k + 1) / n
        am = (a0 + a1) / 2
        c0, c1, c2 = light[k % len(light)], light[(k + 2) % len(light)], light[(k + 1) % len(light)]
        p0 = (x + R * math.cos(a0), y, z + R * math.sin(a0))
        p1 = (x + R * math.cos(a1), y, z + R * math.sin(a1))
        m1 = (x + ri * math.cos(am), y + 1.3, z + ri * math.sin(am))
        m0 = (x + ri * math.cos(am - math.tau / n), y + 1.3, z + ri * math.sin(am - math.tau / n))
        j1 = (x + rj * math.cos(a1), y + 0.7, z + rj * math.sin(a1))
        j0 = (x + rj * math.cos(a0), y + 0.7, z + rj * math.sin(a0))
        b.face([p0, p1, m1], GLOW, c0, d=(0, 1, 0))
        b.face([p0, m1, m0], GLOW, c1, d=(0, 1, 0))
        b.face([m0, m1, j1], GLOW, c2, d=(0, 1, 0))
        b.face([m0, j1, j0], GLOW, c0, d=(0, 1, 0))
        b.face([j0, j1, (x, y + 2.2, z)], GLOW, c1, d=(0, 1, 0))


def _rill(b, S, well_xz, cols, dry=False):
    """The Tree's light running down the mound to its vat: a spring at its foot and a narrow shining rill (our own
    device: the text says only that Varda hoarded the dews in the vats). Dry and dark after the Darkening."""
    x = S["x"]
    s = 1 if x > 0 else -1
    z0 = S["tr"] * 2.3
    wx, wz = well_xz
    path = [(x, z0), (x + 9 * s, z0 + 36), (x - 5 * s, z0 + 78), (x + 6 * s, z0 + 116), (wx - 3 * s, wz - WELL_R - 26),
            (wx, wz - WELL_R - 12)]
    dense = []
    for (ax, az), (bx, bz) in zip(path[:-1], path[1:]):
        n = max(2, int(math.hypot(bx - ax, bz - az) / 9))
        dense += [(ax + (bx - ax) * k / n, az + (bz - az) * k / n) for k in range(n)]
    dense.append(path[-1])
    mat = PAINT if dry else GLOW
    for i, ((ax, az), (bx, bz)) in enumerate(zip(dense[:-1], dense[1:])):
        L = math.hypot(bx - ax, bz - az) or 1
        w = 3.4 + 1.6 * math.sin(i * 0.9)
        nx, nz = -(bz - az) / L * w / 2, (bx - ax) / L * w / 2
        q = [(ax + nx, mound(ax + nx, az + nz) + LIFT + 0.7, az + nz), (bx + nx, mound(bx + nx, bz + nz) + LIFT + 0.7, bz + nz),
             (bx - nx, mound(bx - nx, bz - nz) + LIFT + 0.7, bz - nz), (ax - nx, mound(ax - nx, az - nz) + LIFT + 0.7, az - nz)]
        col = (0.1, 0.1, 0.095) if dry else mul(cols[i % len(cols)], 0.9)
        b.face(q, mat, col, d=(0, 1, 0))
    # the spring at the Tree's foot
    n = 9
    cy = mound(x, z0) + LIFT + 0.9
    ring = [(x + 11 * math.cos(math.tau * k / n), mound(x + 11 * math.cos(math.tau * k / n), z0 + 8 * math.sin(math.tau * k / n)) + LIFT + 0.7,
             z0 + 8 * math.sin(math.tau * k / n)) for k in range(n)]
    for k in range(n):
        col = (0.09, 0.09, 0.085) if dry else cols[k % len(cols)]
        b.face([(x, cy, z0), ring[k], ring[(k + 1) % n]], mat, col, d=(0, 1, 0))


def _ezellohar(b, paint):
    rings = [0, 26, 52, 76, 98, 118, 136, 152, 168, 184, 200, 216, 232, 248, 264, 282, DISC_R]
    radial(b, 0, 0, DISC_R, 0, 60, mound, paint, rings=rings)


# ============================================================ Telperion
def _telperion(b, S):
    """Silm 'Of the Beginning of Days': Telperion, the elder of the Trees: leaves of dark green that beneath were as
    shining silver, and from each of his countless flowers a dew of silver light ever falling, the earth beneath dappled
    with the shadows of his fluttering leaves. Drawn tall and wide, a broad dome in tiers: each bough bears cushions of leaves,
    domed and dark above, flat and silver light beneath, great leaves standing out round their rims, stars of white flowers open on
    them, and strings of dew hanging below. Returns the crown's extent (_extent)."""
    rng = b.rng
    H = S["H"]

    def leaves(n, p):
        v = (0.82 + 0.22 * max(0.0, n.y) + 0.06 * n.x) * rng.uniform(0.88, 1.1)
        u = rng.random()
        if n.y > 0.3:                                                   # (leaves fluttering: silver flashing among the green)
            return (PAINT, mul(T_GREEN, v)) if u < 0.88 else (PAINT, mul(T_PALE, v)) if u < 0.95 else (GLOW, mul(T_UNDER, v))
        if n.y > -0.25:                                                 # the cushions' edges, where the undersides show
            return (PAINT, mul(T_GREEN, 0.88 * v)) if u < 0.5 else (PAINT, mul(T_PALE, v)) if u < 0.72 else (GLOW, mul(T_UNDER, v))
        return GLOW, mul(T_UNDER, 0.85 + 0.25 * rng.random())
    _wood(b, S, T_BARK, groove=(0.5, 0.53, 0.62))
    v0 = len(b.V)
    plates = []
    for p, az, size, level, _ in S["tips"]:
        if not level:                                                  # the heads of the great stems: the crown's dome
            R = H * 0.125 * rng.uniform(0.94, 1.08)
            c = (p.x, p.y + R * 0.1, p.z)
            mass(b, c, R, leaves, squash=(1, 0.62, 1), sub=1, jitter=0.18, under=0.45)
            plates.append((c, R, 0.62, 0))
            continue
        R = H * 0.116 * size * rng.uniform(0.9, 1.1)
        c = (p.x + 0.3 * R * math.cos(az), p.y + R * 0.16, p.z + 0.3 * R * math.sin(az))
        sq = rng.uniform(0.5, 0.6)
        mass(b, c, R, leaves, squash=(1, sq, 1), sub=1, jitter=0.2, under=0.3)
        plates.append((c, R, sq, level))
        if level == 1 and size > 0.9:                                  # a second, smaller cushion above and behind
            c2 = (c[0] - 0.55 * R * math.cos(az) + rng.uniform(-4, 4), c[1] + R * 0.5, c[2] - 0.55 * R * math.sin(az) + rng.uniform(-4, 4))
            mass(b, c2, R * 0.7, leaves, squash=(1, 0.56, 1), sub=1, jitter=0.2, under=0.35)
            plates.append((c2, R * 0.7, 0.56, 2))
    for Lm in S["limbs"]:                                              # the heart of the crown, filled about the great stems
        if Lm["level"]:
            continue
        for t in (0.5, 0.78):
            q = _along(Lm["pts"], t)
            mass(b, (q.x, q.y, q.z), H * rng.uniform(0.085, 0.1), leaves, squash=(1, 0.66, 1), sub=1, jitter=0.2, under=0.5)
    st = S["stem"](0.63)
    mass(b, (S["fx"], st.y, st.z), H * 0.13, leaves, squash=(1, 0.72, 1), sub=1, jitter=0.16, under=0.55)
    crown = _extent(b.V[v0:])
    cx, cz = crown[0][0], crown[0][2]
    for c, R, sq, level in plates:
        outa = math.atan2(c[2] - cz, c[0] - cx)
        # great leaves standing out round the rim, dark above, silver light beneath
        for k in range(int(4 + R / 7)):
            a = outa + rng.uniform(-2.3, 2.3)
            p = (c[0] + R * 0.86 * math.cos(a), c[1] - R * sq * 0.15 + rng.uniform(-2, 2), c[2] + R * 0.86 * math.sin(a))
            d = (math.cos(a + rng.uniform(-0.3, 0.3)), rng.uniform(-0.55, 0.0), math.sin(a + rng.uniform(-0.3, 0.3)))
            L = rng.uniform(13, 21)
            silver_up = rng.random() < 0.14                            # a leaf turned in the air, its silver showing
            _leaf(b, p, d, L, L * rng.uniform(0.38, 0.5),
                  (GLOW, mul(T_UNDER, 1.1)) if silver_up else (PAINT, mul(T_GREEN, rng.uniform(0.9, 1.12))),
                  (GLOW, mul(T_UNDER, rng.uniform(0.95, 1.25))))
        # the countless flowers: stars of light open on the leaves
        for k in range(int(1 + R / 14)):
            a, d = rng.uniform(0, math.tau), R * math.sqrt(rng.uniform(0.0, 0.75))
            yy = c[1] + R * sq * math.sqrt(max(0.05, 1 - (d / R) ** 2)) * 0.98
            _star(b, (c[0] + d * math.cos(a), yy + 0.6, c[2] + d * math.sin(a)), rng.uniform(5.2, 7.6), rng.choice(SILVER_LIGHT),
                  T_FLOWER, phase=rng.uniform(0, 1), tilt=(0.1 * math.cos(a), 0.1 * math.sin(a)))
        for k in range(int(1 + R / 16)):
            a, d = rng.uniform(0, math.tau), R * math.sqrt(rng.uniform(0.0, 0.9))
            yy = c[1] + R * sq * math.sqrt(max(0.05, 1 - (d / R) ** 2)) * 0.97
            gem(b, (c[0] + d * math.cos(a), yy + 0.8, c[2] + d * math.sin(a)), rng.uniform(2.2, 3.4), 2.6, 1.2, GLOW,
                rng.choice(SILVER_LIGHT), n=4, phase=rng.uniform(0, 1))
        # the dew of silver light: strings of drops falling from under the leaves
        for k in range((2 if level == 1 else 1) if level and R > 22 else 0):
            a, d = outa + rng.uniform(-1.4, 1.4), R * rng.uniform(0.5, 0.9)
            yy = c[1] - R * sq * 0.3 - rng.uniform(4, 12)
            for j in range(rng.choice((2, 3, 4))):
                gem(b, (c[0] + d * math.cos(a) + rng.uniform(-1, 1), yy - j * rng.uniform(11, 16), c[2] + d * math.sin(a) + rng.uniform(-1, 1)),
                    rng.uniform(1.5, 2.3) * (1 - 0.18 * j), 6.0, 2.4, GLOW, rng.choice(SILVER_LIGHT), n=3, phase=rng.uniform(0, 2))
    return crown


# ============================================================ Laurelin
def horn(b, p, L, R, lean, col, glow, n=5):
    """One flower of Laurelin: a horn hanging mouth down, its mouth glowing."""
    p0 = Vector(p)
    p1 = p0 + Vector((lean[0], -L, lean[1]))
    ax = (p1 - p0).normalized()
    u = ax.cross(Vector((1, 0, 0))).normalized()
    v = ax.cross(u).normalized()
    rings = []
    for t, rr in ((0.0, 0.2), (1.0, 1.0)):
        c = p0 + (p1 - p0) * t
        rings.append([c + (u * math.cos(math.tau * i / n) + v * math.sin(math.tau * i / n)) * R * rr for i in range(n)])
    mid = (p0 + p1) / 2
    for a, e in zip(rings[:-1], rings[1:]):
        for i in range(n):
            j = (i + 1) % n
            b.face([a[i], a[j], e[j], e[i]], GLOW, mul(col, 0.84 + 0.16 * math.cos(i * 1.7)), away=mid)
    b.face(rings[-1], GLOW, glow, d=ax)


def raceme(b, rng, p, L, count, lean):
    """A cluster of Laurelin's flowers: horns of yellow flame swinging on a hanging stem, the largest at the top."""
    p = Vector(p)
    end = p + Vector((lean[0], -L, lean[1]))
    bole(b, p, end, 1.5, 0.5, PAINT, mul(L_BARK, 0.9), n=4)
    a = rng.uniform(0, math.tau)
    for k in range(count):
        t = (k + 0.4) / count
        q = p.lerp(end, t)
        a += 2.4
        k_size = 1.0 - 0.45 * t
        out = Vector((math.cos(a), 0, math.sin(a)))
        horn(b, q + out * 1.6, rng.uniform(13, 17) * k_size, rng.uniform(5.2, 6.6) * k_size, (out.x * rng.uniform(4, 8), out.z * rng.uniform(4, 8)),
             mul(FLAME, rng.uniform(0.88, 1.0)), MOUTH)
    return end


def _laurelin(b, S):
    """Silm 'Of the Beginning of Days': Laurelin: leaves of a young green like the new-opened beech, their edges of
    glittering gold; flowers swinging on her branches in clusters of yellow flame, each a glowing horn that spilled a
    golden rain upon the ground; warmth and a great light came from her blossom. Drawn as great limbs arching up and
    over into a round billowing crown, young green above, banded with gold light, amber beneath, great leaves tipped
    with gold round its skirts, and clusters of flame-yellow horns hanging on long stems under every bough. Returns the
    crown's extent (_extent)."""
    rng = b.rng
    H = S["H"]

    def leaves(n, p):
        v = (0.86 + 0.18 * max(0.0, n.y) + 0.05 * n.x) * rng.uniform(0.93, 1.07)
        if n.y > 0.3:                                                   # (gold glinting at the leaves' edges)
            return (PAINT, mul(L_GREEN, v)) if rng.random() < 0.84 else (GLOW, mul(L_EDGE, v))
        if n.y > -0.3:
            u = rng.random()
            return (PAINT, mul(L_GREEN, 0.92 * v)) if u < 0.42 else (PAINT, mul(L_GOLD, v)) if u < 0.76 else (GLOW, mul(L_EDGE, v))
        return PAINT, mul(L_AMBER, 0.8 + 0.2 * rng.random())
    _wood(b, S, L_BARK, groove=(0.56, 0.36, 0.1))
    v0 = len(b.V)
    masses = []
    for p, az, size, level, _ in S["tips"]:
        R = H * 0.128 * size * rng.uniform(0.92, 1.08)
        c = (p.x + 0.2 * R * math.cos(az), p.y + R * 0.2, p.z + 0.2 * R * math.sin(az))
        mass(b, c, R, leaves, squash=(1, 0.74, 1), sub=1, jitter=0.15)
        masses.append((c, R, 0.74, level))
    st = S["stem"](0.68)                                               # the heart of the crown, filled
    mass(b, (st.x, st.y, st.z), H * 0.2, leaves, squash=(1, 0.86, 1), sub=2, jitter=0.13)
    crown = _extent(b.V[v0:])
    cx, cy, cz = crown[0]
    for c, R, sq, level in masses:
        outa = math.atan2(c[2] - cz, c[0] - cx)
        low = c[1] < cy + crown[2] * 0.25                              # the crown's skirts and sides: where the flowers hang
        # great leaves round the mass: young green, their ends gold light
        for k in range(int(3 + R / 9)):
            a = outa + rng.uniform(-2.0, 2.0)
            el = rng.uniform(-0.5, 0.35)
            d0 = Vector((math.cos(a) * math.cos(el), math.sin(el), math.sin(a) * math.cos(el)))
            p = (c[0] + d0.x * R * 0.9, c[1] + d0.y * R * sq * 0.9, c[2] + d0.z * R * 0.9)
            L = rng.uniform(12, 19)
            _leaf(b, p, (d0.x, d0.y - rng.uniform(0.1, 0.5), d0.z), L, L * rng.uniform(0.46, 0.6),
                  (PAINT, mul(L_GREEN, rng.uniform(0.92, 1.1))) if rng.random() < 0.72 else (GLOW, mul(L_EDGE, 1.1)),
                  (PAINT, mul(L_AMBER, rng.uniform(0.85, 1.05))))
        # the flowers: clusters of horns of yellow flame hanging under the boughs; and the golden rain
        for k in range((2 if level == 1 else 1) if low else 0):
            a = outa + rng.uniform(-1.2, 1.2)
            d = R * rng.uniform(0.45, 0.85)
            p = (c[0] + d * math.cos(a), c[1] - R * sq * math.sqrt(max(0.1, 1 - (d / R) ** 2)) * 0.92, c[2] + d * math.sin(a))
            end = raceme(b, rng, p, rng.uniform(26, 40), rng.choice((3, 4, 4, 5)), (math.cos(a) * rng.uniform(0, 6), math.sin(a) * rng.uniform(0, 6)))
            for j in range(2):
                gem(b, (end.x + rng.uniform(-5, 5), end.y - rng.uniform(14, 44), end.z + rng.uniform(-5, 5)),
                    rng.uniform(1.5, 2.2), 6.5, 2.4, GLOW, rng.choice(GOLD_LIGHT), n=3, phase=rng.uniform(0, 2))
    return crown


# ============================================================ the two pieces
def two_trees():
    """Silm 'Of the Beginning of Days': before the western gate of Valmar the green mound Ezellohar, and on it the Two
    Trees of Valinor, far larger than life. Telperion the elder (x = -112): dark green leaves that beneath were as shining
    silver, countless flowers shedding a dew of silver light. Laurelin (x = +112): leaves of young green like the
    new-opened beech, edged with glittering gold, flowers in clusters of yellow flame, each a glowing horn spilling a
    golden rain. Varda hoarded the dews of Telperion and the rain of Laurelin in great vats like shining lakes, the
    Wells of Varda: two great stone vats at the mound's foot, one of silver light, one of gold, a rill of light running
    down to each (the rills are ours). Original design."""
    b = B(4100)
    rng = b.rng

    def paint(x, z, y, n):
        v = 0.9 + 0.12 * fbm(x, z, 40, 3, 4.0)
        hi = smooth(2, 34, y)
        return GRASSP, mul((0.74 + 0.1 * hi, 0.86 + 0.14 * hi, 0.56 + 0.02 * hi), v)
    _ezellohar(b, paint)
    ST, SL = _bones(TELPERION), _bones(LAURELIN)
    ct, cl = _telperion(b, ST), _laurelin(b, SL)
    # the earth beneath dappled with their light: silver dew under Telperion, golden rain under Laurelin
    _dapple(b, rng, ST["fx"], 118, 46, SILVER_LIGHT, r0=ST["tr"] * 2)
    _dapple(b, rng, SL["fx"], 104, 46, GOLD_LIGHT, r0=SL["tr"] * 2)
    silver = [(0.8, 0.87, 1.0), (0.7, 0.79, 0.98), (0.92, 0.96, 1.0)]
    gold = [(1.0, 0.8, 0.3), (1.0, 0.72, 0.2), (1.0, 0.87, 0.42)]
    _rill(b, ST, WELLS[0], silver)
    _rill(b, SL, WELLS[1], gold)
    well(b, WELLS[0][0], WELLS[0][1], WELL_R, light=silver)
    well(b, WELLS[1][0], WELLS[1][1], WELL_R, light=gold)
    # (for the client's lights: each crown's centre, radius and half-height, the trunks' feet, the vats; model metres)
    two_trees.extra = {"silver": {"crown": [*ct[0], ct[1], ct[2]], "foot": [ST["x"], round(ST["y0"], 1), 0.0],
                                  "well": [WELLS[0][0], 8.0, WELLS[0][1], WELL_R]},
                       "gold": {"crown": [*cl[0], cl[1], cl[2]], "foot": [SL["x"], round(SL["y0"], 1), 0.0],
                                "well": [WELLS[1][0], 8.0, WELLS[1][1], WELL_R]}}
    return b, (2 * DISC_R, 2 * DISC_R), 360


def two_trees_dead():
    """Silm 'Of the Darkening of Valinor': Ezellohar after Melkor and Ungoliant came. Melkor smote each Tree to its core
    with his black spear, and Ungoliant sucked up their sap and drained them, and drank the Wells of Varda dry; the Trees
    withered, root, branch and leaf, and stood dead and dark. The same mound and the same Trees, bough for bough: black
    and bare, great boughs broken and fallen, a few withered leaves clinging, a spear-wound in each trunk; the grass
    grey and poisoned about the roots; the rills dry, the vats empty. Original design."""
    b = B(4110)
    rng = b.rng
    ST, SL = _bones(TELPERION), _bones(LAURELIN)

    def blight(x, z):
        d = min(math.hypot(x - ST["x"], z), math.hypot(x - SL["x"], z))
        return 1 - smooth(60, 138, d + 24 * fbm(x, z, 34, 3, 7.0))

    def paint(x, z, y, n):
        v = 0.9 + 0.12 * fbm(x, z, 40, 3, 4.0)
        k = blight(x, z)
        if k > 0.82:
            return PAINT, mul((0.085, 0.08, 0.075), v)                   # the poisoned earth about the roots
        if k > 0.3:
            return PAINT, mul((0.2, 0.2, 0.17), v)                       # grey, withered grass
        return GRASSP, mul((0.56, 0.62, 0.46), v)                        # the mound's grass, dimmed
    _ezellohar(b, paint)
    BLACK = (0.036, 0.034, 0.034)
    ASH = (0.3, 0.29, 0.27)
    for S, dead_leaf in ((ST, (0.2, 0.2, 0.19)), (SL, (0.24, 0.17, 0.07))):
        tr, H, y0 = S["tr"], S["H"], S["y0"]
        lower = [Lm for Lm in S["limbs"] if Lm["level"] == 1 and Lm["tier"] < 2]
        broken = {Lm["main"]: Lm for Lm in rng.sample(lower, 4)}
        _wood(b, S, BLACK, groove=mul(BLACK, 0.7), skip=set(broken), root_col=mul(BLACK, 1.25))
        for Lm in broken.values():                                     # a bough broken off: a splintered stump, the rest fallen
            p0, st = Lm["pts"][0], _along(Lm["pts"], 0.3)
            limb(b, [p0, st], [Lm["radii"][0], Lm["radii"][0] * 0.8], PAINT, BLACK, n=6)
            for _ in range(3):
                cone(b, st.x + rng.uniform(-2, 2), st.z + rng.uniform(-2, 2), tr * 0.1, st.y - 1, st.y + rng.uniform(5, 11), 4, PAINT, ASH)
            a = Lm["az"]
            d = H * rng.uniform(0.16, 0.26)
            gx, gz = S["x"] + d * math.cos(a), d * math.sin(a)
            ex, ez = gx + H * 0.2 * math.cos(a + 1.2), gz + H * 0.2 * math.sin(a + 1.2)
            mx, mz = (gx + ex) / 2, (gz + ez) / 2
            limb(b, [(gx, mound(gx, gz) + tr * 0.25, gz), (mx, mound(mx, mz) + tr * 0.5, mz), (ex, mound(ex, ez) + 1, ez)],
                 [tr * 0.3, tr * 0.22, tr * 0.08], PAINT, mul(BLACK, 1.2), n=5)
            for j in (0.4, 0.75):                                      # its own lesser boughs, snapped
                qx, qz = gx + (ex - gx) * j, gz + (ez - gz) * j
                a2 = a + 1.2 + rng.choice((-1, 1)) * rng.uniform(0.7, 1.1)
                L = H * rng.uniform(0.05, 0.09)
                limb(b, [(qx, mound(qx, qz) + tr * 0.4, qz), (qx + L * math.cos(a2), mound(qx + L * math.cos(a2), qz + L * math.sin(a2)) + tr * 0.5 + L * 0.3,
                                                             qz + L * math.sin(a2))], [tr * 0.12, tr * 0.03], PAINT, BLACK, n=4)
        # bare twigs clawing from every bough's end, a withered leaf or two
        for p, az, size, level, main in S["tips"]:
            if main in broken:
                continue
            for k in range(3 if level else 4):
                a2 = az + rng.uniform(-1.1, 1.1)
                L = H * rng.uniform(0.045, 0.085) * size
                e1 = p + Vector((L * 0.6 * math.cos(a2), L * rng.uniform(0.15, 0.7), L * 0.6 * math.sin(a2)))
                e2 = e1 + Vector((L * 0.5 * math.cos(a2 + 0.5), L * rng.uniform(-0.3, 0.5), L * 0.5 * math.sin(a2 + 0.5)))
                limb(b, [p, e1, e2], [tr * 0.085 * size, tr * 0.05 * size, tr * 0.014], PAINT, BLACK, n=4)
                if rng.random() < 0.3:
                    ico(b, (e2.x, e2.y - 5, e2.z), rng.uniform(3.5, 5.5), PAINT, mul(dead_leaf, rng.uniform(0.8, 1.1)),
                        squash=(0.7, 1.5, 0.7))
        # the wound of Melkor's spear, low in the trunk: split pale wood about a black core
        wy = y0 + H * 0.085
        wz = S["stem_r"](0.085) * 1.5
        wx = S["stem"](0.085).x
        b.face([(wx, wy - 19, wz), (wx + 5.6, wy, wz + 1.2), (wx, wy + 22, wz), (wx - 5.6, wy, wz + 1.2)], PAINT, ASH, d=(0, 0, 1))
        b.face([(wx, wy - 13, wz + 0.5), (wx + 2.4, wy, wz + 1.6), (wx, wy + 15, wz + 0.5), (wx - 2.4, wy, wz + 1.6)], PAINT,
               (0.02, 0.02, 0.02), d=(0, 0, 1))
        # withered leaves fallen on the mound
        _dapple(b, rng, S["fx"], 110, 34, [dead_leaf, mul(dead_leaf, 0.7)], mat=PAINT)
    _rill(b, ST, WELLS[0], None, dry=True)
    _rill(b, SL, WELLS[1], None, dry=True)
    well(b, WELLS[0][0], WELLS[0][1], WELL_R, dry=True)
    well(b, WELLS[1][0], WELLS[1][1], WELL_R, dry=True)
    return b, (2 * DISC_R, 2 * DISC_R), 330


SBD = "Silm 'Of the Beginning of Days'"
SDV = "Silm 'Of the Darkening of Valinor'"
CATALOG = [
    ("two-trees", two_trees, "valar", "landmark", "place/two-trees",
     f"{SBD}: Ezellohar, the green mound before the western gate of Valmar, and on it the Two Trees of Valinor, drawn "
     "far larger than life. Telperion the elder: leaves of dark green, shining silver beneath, countless flowers "
     "shedding a dew of silver light; drawn tall and wide, in tiers. Laurelin: leaves of young green like the "
     "new-opened beech, edged with glittering gold, flowers in clusters of yellow flame, each a glowing horn spilling a "
     "golden rain; drawn as a round billowing crown, the clusters hanging on long stems. The Wells of Varda, the great "
     "vats like shining lakes in which she hoarded their dews, at the mound's foot; the rills of light running down to "
     "them are ours. What is light is in the glow material and shines as each Tree waxes and wanes. Original design."),
    ("two-trees-dead", two_trees_dead, "valar", "landmark", None,
     f"{SDV}: Ezellohar at the Darkening: Melkor smote each Tree to its core with his black spear, Ungoliant drained "
     "them and drank the Wells of Varda dry; the Trees dead and dark, bough for bough the same, great boughs broken and "
     "fallen, the grass poisoned about their roots, the rills dry, the vats empty. Original design."),
]


if __name__ == "__main__":
    F.CATALOG = CATALOG
    F.main()
