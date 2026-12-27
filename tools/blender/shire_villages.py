"""The Shire's villages, round three: three kits in place of the one (the hill village, the lane village on a road,
the mill-pond village), built from a long, low, thatched hobbit house whose roof is a rounded loaf, so the houses
read as cottages and not as tents from afar. Listed in make_map_free.py; same conventions: real metres, +Y up, the
front toward +Z, a base below y=0, at most 4 materials (THATCH, TIMBER, PAINT, GRASSP).

From the text: hobbit houses "long, low and comfortable", thatched, with round windows and often a round door; the
holes in banks and hillsides; "a well-ordered and well-farmed countryside" of hedges, orchards and fields; inns on
the roads; mills on the waters (Prologue; FR I-1, I-4, I-5; RotK VI-8). Every design is original.

A kit's flat ground below 5 m gives way to the map's own fields (settlements.js, lowCut), so what reads is what
stands: the knolls and banks, the houses, the hedgerows, the lanes, ponds and trees.
"""
import math

from make_map_free import (B, Frame, GRASSP, LIFT, PAINT, THATCH, TIMBER, GREENS, P, _fdisc, beam, chaikin, faded,
                           fbm, field, hobbit_hole, ico, mul, obox, ribbon, smooth, tree)

CREAM = (0.9, 0.85, 0.74)
WALLS = [CREAM, CREAM, (0.86, 0.8, 0.66), (0.66, 0.4, 0.3), (0.74, 0.7, 0.62)]    # whitewash, ochre, brick, stone
STRAW = [(0.92, 0.78, 0.5), (0.86, 0.7, 0.44), (0.8, 0.66, 0.42), (0.95, 0.82, 0.55)]
DOORS = [(0.16, 0.38, 0.18), (0.6, 0.18, 0.13), (0.8, 0.62, 0.18), (0.2, 0.3, 0.56), (0.45, 0.22, 0.38)]
WOOD = (0.42, 0.3, 0.2)
LAMP = (0.98, 0.84, 0.48)
HEDGE = (0.4, 0.58, 0.3)          # (PAINT deepens clear greens to the map trees' own: leaf())
LANE = (0.58, 0.5, 0.36)           # (paler read as white in the sun)
WATER = (0.28, 0.5, 0.64)
BLOOMS = [(0.95, 0.3, 0.32), (1.0, 0.85, 0.3), (0.7, 0.42, 0.85), (1.0, 1.0, 0.95), (1.0, 0.55, 0.25)]


# ============================================================ parts
def loaf_roof(b, f, L, R, eave, rise, col, m=4, K=3, ridge_dip=0.0):
    """A thatched roof like a loaf: a stadium of eaves (half-length L along local X, half-width R) rising in K rings to
    a ridge along X, its ends rounded hips. The ring at angle t stands R cos t out from the ridge, rise sin t up."""
    out = []                                                 # (end centre x, unit direction x, z) round the outline
    for k in range(m + 1):
        a = -math.pi / 2 + math.pi * k / m                   # the +X end's half-circle, from -Z round to +Z
        out.append((L, math.cos(a), math.sin(a)))
    for k in range(m + 1):
        a = math.pi / 2 + math.pi * k / m                    # the -X end's, from +Z round to -Z
        out.append((-L, math.cos(a), math.sin(a)))
    rows = []
    for j in range(K + 1):
        t = (math.pi / 2) * j / K
        c, sn = math.cos(t), math.sin(t)
        y = eave + rise * sn - ridge_dip * sn
        rows.append([f(cx + dx * R * c, y, dz * R * c) for cx, dx, dz in out])
    cen = f(0, eave - 2, 0)
    n = len(out)
    for j in range(K):
        shade = 0.84 + 0.16 * j / max(1, K - 1)
        for i in range(n):
            a, e = rows[j][i], rows[j][(i + 1) % n]
            c2, d2 = rows[j + 1][(i + 1) % n], rows[j + 1][i]
            q = [a, e, c2, d2]
            dd = []
            for p in q:                                      # (the top ring meets at the ridge: drop repeated corners)
                if not dd or (p - dd[-1]).length > 1e-4:
                    dd.append(p)
            if len(dd) > 2 and (dd[0] - dd[-1]).length < 1e-4:
                dd.pop()
            if len(dd) >= 3:
                b.face(dd, THATCH, mul(col, shade * (0.94 + 0.06 * math.cos(i * 1.7))), away=cen)


def cottage(b, x, y, z, yaw, rng, w=None, d=None, wall=None, roof=None, door=None, chimney=True, h=3.4, porch=False,
            lit=0.3):
    """A hobbit's house above ground: long (w along local X) and low, whitewash, ochre, brick or stone under a loaf of
    thatch that comes low over the walls; a round door in the middle of the front (+Z) in a timber ring, round
    windows either side, a brick chimney through the thatch."""
    w = w or rng.uniform(14, 19)
    d = d or rng.uniform(8.5, 10.5)
    wall = wall or rng.choice(WALLS)
    roof = roof or mul(rng.choice(STRAW), rng.uniform(0.92, 1.04))
    f = Frame(x, y, z, yaw)
    obox(b, f, -w / 2, w / 2, -3.0, h, -d / 2, d / 2, PAINT, wall, top=False)
    loaf_roof(b, f, w / 2 - d / 2 + 0.6, d / 2 + 1.3, h - 0.5, d * 0.52 + 1.6, roof)
    zf = d / 2 + 0.06
    _fdisc(b, f, 0, 1.75, zf, 1.75, WOOD, n=12)
    _fdisc(b, f, 0, 1.75, zf + 0.06, 1.4, door or rng.choice(DOORS), n=12)
    for u in (-w / 2 + 2.8, w / 2 - 2.8):
        _fdisc(b, f, u, 1.9, zf, 1.0, WOOD, n=10)
        _fdisc(b, f, u, 1.9, zf + 0.06, 0.72, LAMP if rng.random() < lit else (0.12, 0.1, 0.09), n=10)
    if porch:                                                 # a little porch roof over the round door
        loaf_roof(b, Frame(*f(0, 0, d / 2 + 1.3), yaw), 1.0, 1.6, 3.9, 1.3, mul(roof, 0.95), m=3, K=2)
    if chimney:
        u = rng.choice((-1, 1)) * (w / 2 - 3.5)
        obox(b, f, u - 0.8, u + 0.8, h, h + d * 0.52 + 3.6, -1.6, 0.0, PAINT, (0.56, 0.34, 0.26))
        obox(b, f, u - 1.0, u + 1.0, h + d * 0.52 + 3.6, h + d * 0.52 + 4.1, -1.8, 0.2, PAINT, (0.46, 0.28, 0.2))
    return f, w, d


def garden(b, f, u0, u1, w0, w1, rng, gy=None, kind=None):
    """Before or beside a house: vegetable rows, or flower beds, inside a low hedge (local frame of the house)."""
    kind = kind or rng.choice(("veg", "veg", "flowers"))
    n = max(2, int(abs(u1 - u0) / 1.7))
    for k in range(n):
        a = u0 + (u1 - u0) * k / n
        e = u0 + (u1 - u0) * (k + 0.65) / n
        if kind == "veg":
            col = (0.32, 0.5, 0.2) if k % 2 else (0.44, 0.3, 0.18)
        else:
            col = rng.choice(BLOOMS) if k % 2 else (0.3, 0.48, 0.2)
        b.face([f(a, 0.4, w0), f(e, 0.4, w0), f(e, 0.4, w1), f(a, 0.4, w1)], PAINT, col, d=(0, 1, 0))


def hedge(b, pts, gy, h=2.6, wd=2.4, col=HEDGE, gaps=(), step=6.0, rng=None):
    """A hedgerow along [(x, z)]: a long ragged bank of leaves, its top rising and falling, the odd tree standing out
    of it. `gaps`: (x, z, r) where it stops (gates, lanes)."""
    dense = [pts[0]]
    for (ax, az), (bx, bz) in zip(pts[:-1], pts[1:]):
        n = max(1, int(math.hypot(bx - ax, bz - az) / step))
        dense += [(ax + (bx - ax) * k / n, az + (bz - az) * k / n) for k in range(1, n + 1)]
    for i, ((ax, az), (bx, bz)) in enumerate(zip(dense[:-1], dense[1:])):
        mx, mz = (ax + bx) / 2, (az + bz) / 2
        if any(math.hypot(mx - gx, mz - gz) < gr for gx, gz, gr in gaps):
            continue
        L = math.hypot(bx - ax, bz - az) or 1
        nx, nz = -(bz - az) / L, (bx - ax) / L
        ha = h * (0.85 + 0.3 * abs(math.sin(i * 2.17 + ax * 0.05)))
        hb = h * (0.85 + 0.3 * abs(math.sin((i + 1) * 2.17 + bx * 0.05)))
        ya, yb = gy(ax, az) + LIFT, gy(bx, bz) + LIFT
        w0, w1 = wd / 2, wd * 0.3
        pA, pB = [(ax + nx * s * w0, ya - 0.6, az + nz * s * w0) for s in (-1, 1)], [(bx + nx * s * w0, yb - 0.6, bz + nz * s * w0) for s in (-1, 1)]
        tA, tB = [(ax + nx * s * w1, ya + ha, az + nz * s * w1) for s in (-1, 1)], [(bx + nx * s * w1, yb + hb, bz + nz * s * w1) for s in (-1, 1)]
        cen = (mx, (ya + yb) / 2 + h * 0.3, mz)
        k = 0.9 + 0.12 * math.sin(i * 1.3)
        b.face([pA[0], pB[0], tB[0], tA[0]], PAINT, mul(col, 0.82 * k), away=cen)
        b.face([pA[1], pB[1], tB[1], tA[1]], PAINT, mul(col, 0.92 * k), away=cen)
        b.face([tA[0], tB[0], tB[1], tA[1]], PAINT, mul(col, 1.08 * k), d=(0, 1, 0))
        if rng is not None and rng.random() < 0.09:                       # a hedgerow oak
            tree(b, mx, gy(mx, mz) + LIFT, mz, rng.uniform(11, 15), rng.uniform(4.5, 6), rng.choice(GREENS))


def orchard(b, x0, z0, nx, nz, sp, gy, rng, yaw=0.0):
    """Rows of small round fruit trees."""
    f = Frame(x0, 0, z0, yaw)
    for i in range(nx):
        for j in range(nz):
            p = f(i * sp - (nx - 1) * sp / 2 + rng.uniform(-0.8, 0.8), 0, j * sp - (nz - 1) * sp / 2 + rng.uniform(-0.8, 0.8))
            y = gy(p.x, p.z) + LIFT
            col = rng.choice([(0.4, 0.56, 0.24), (0.36, 0.52, 0.22), (0.46, 0.58, 0.26)])
            beam(b, (p.x, y - 1, p.z), (p.x, y + 2.2, p.z), 0.35, PAINT, (0.36, 0.26, 0.18))
            ico(b, (p.x, y + 3.6, p.z), 2.4, PAINT, col, squash=(1, 0.8, 1), jitter=0.1)
            if rng.random() < 0.35:                                       # fruit
                ico(b, (p.x + 1.2, y + 3.4, p.z + 1.4), 0.5, PAINT, rng.choice([(0.85, 0.2, 0.15), (0.95, 0.75, 0.2)]))


def willow(b, x, y, z, rng, h=None):
    """A pollard willow by water: a short leaning trunk, a mop of pale grey-green hanging low."""
    h = h or rng.uniform(9, 12)
    lean = rng.uniform(-0.6, 0.6)
    beam(b, (x, y - 1, z), (x + lean, y + h * 0.45, z), 0.7, PAINT, (0.4, 0.34, 0.26))
    ico(b, (x + lean, y + h * 0.55, z), h * 0.42, PAINT, (0.56, 0.64, 0.4), squash=(1.15, 0.95, 1.15), jitter=0.14)
    ico(b, (x + lean, y + h * 0.82, z), h * 0.3, PAINT, (0.62, 0.7, 0.44), squash=(1, 0.8, 1), jitter=0.12)


def pond(b, cx, cz, rx, rz, y, n=22, seed=0.0, col=WATER):
    pts = [(cx + rx * math.cos(a) * (1 + 0.1 * math.sin(3 * a + seed)), cz + rz * math.sin(a) * (1 + 0.12 * math.cos(2 * a + seed)))
           for a in [math.tau * k / n for k in range(n)]]
    b.face([(px, y, pz) for px, pz in pts], PAINT, col, d=(0, 1, 0))
    return pts


def inn(b, x, y, z, yaw, rng, sign_col=(0.16, 0.42, 0.2), wings=True):
    """A hobbit inn by the road: a long house of two storeys under thatch, a wing behind, round windows lit, a round
    door to the road and the sign on its post."""
    f, w, d = cottage(b, x, y, z, yaw, rng, w=30, d=13, wall=CREAM, roof=(0.9, 0.76, 0.5), h=7.2, porch=True, lit=0.8)
    for u in (-9.5, -5, 5, 9.5):                                           # the upper row of windows
        _fdisc(b, f, u, 5.0, d / 2 + 0.06, 1.0, WOOD, n=10)
        _fdisc(b, f, u, 5.0, d / 2 + 0.12, 0.72, LAMP, n=10)
    if wings:
        cottage(b, *f(-11, 0, -14), yaw + math.pi / 2, rng, w=16, d=10, wall=CREAM, roof=(0.86, 0.72, 0.48), h=4.0,
                chimney=False)
    sx, sz = 18, d / 2 + 6
    p0 = f(sx, 0, sz)
    beam(b, (p0.x, y - 1, p0.z), (p0.x, y + 9, p0.z), 0.45, PAINT, WOOD)
    sf = Frame(*f(sx, 6.0, sz + 0.0), yaw)
    obox(b, sf, -2.4, 2.4, 0, 3.0, -0.15, 0.15, PAINT, CREAM)
    obox(b, sf, -1.5, 1.5, 0.6, 2.4, -0.2, 0.2, PAINT, sign_col)
    return f


def smial_bank(b, gy, xs, zf, yaw=0.0, rng=None, wins=(-4.4, 4.4), door_r=2.4, w=13):
    """A row of hobbit-holes dug into a bank facing +Z (local), their faces at z = zf(x): faces of warm stone and old
    whitewash, not bright white (a row of white arches read as igloos from afar)."""
    for x in xs:
        z = zf(x)
        face = rng.choice([(0.7, 0.62, 0.48), (0.66, 0.6, 0.5), (0.74, 0.66, 0.52)])
        hobbit_hole(b, x, z, yaw, gy(x, z) - 0.8, w, door_r, rng.choice(DOORS), list(wins), garden=True, rng=rng,
                    face=face)


def bank(x, z, z0, xc, half, H=13.0, back=60.0):
    """A bank whose steep face (where the holes are dug) runs along z0, rising toward -Z, rounded over the top and
    falling gently away behind and at both ends, so it stands on the map as a hill and not as a slab."""
    zz = z + 3 * math.sin(x * 0.045)
    front = smooth(z0, z0 - 11, zz)
    behind = 1 - smooth(z0 - 24, z0 - 24 - back, zz)
    ends = 1 - smooth(half - 45, half, abs(x - xc))
    crown = math.exp(-((zz - (z0 - 24)) / 18) ** 2)
    return (H * front * behind + 6 * crown * front) * ends


def chimney_pot(b, x, y, z):
    obox(b, Frame(x, y - 1, z, 0.3), -1.1, 1.1, 0, 5.5, -1.1, 1.1, PAINT, (0.46, 0.28, 0.2))
    obox(b, Frame(x, y + 4.5, z, 0.3), -1.4, 1.4, 0, 0.7, -1.4, 1.4, PAINT, (0.54, 0.36, 0.26))


def _ground(b, raw, E=150.0, tint=(0.54, 0.62, 0.33)):   # (the farmland's olive: brighter read as a lime slab)
    ground = faded(raw, -E, E, -E, E, 30)

    def paint(x, z, y, n):
        v = 0.9 + 0.12 * fbm(x, z, 30, 3, 4.0)
        return PAINT, mul((0.29, 0.325, 0.05), v * (0.86 + 0.14 * n.y))              # (the map's own meadow)
    field(b, -E, E, -E, E, 34, 34, ground, paint)
    return ground


def _trees(b, gy, rng, n, keep, E=145.0):
    for _ in range(n):
        x, z = rng.uniform(-E, E), rng.uniform(-E, E)
        if not keep(x, z):
            continue
        tree(b, x, gy(x, z) + LIFT, z, rng.uniform(10, 16), rng.uniform(4.2, 6.2), rng.choice(GREENS),
             kind=rng.choice(["round", "round", "round", "tall"]))


def _clear(placed, x, z, r):
    return all(math.hypot(x - px, z - pz) > pr + r for px, pz, pr in placed)


def _lane_houses(b, gy, rng, lane, placed, sides=(-1, 1), off=(15, 20), every=(22, 30), skip=0.22, lit=0.3,
                 hedges=True, gardens=True, avoid=()):
    """Houses along a lane, their round doors toward it, hedged gardens between house and lane."""
    pts = chaikin(lane, 2)
    carry = rng.uniform(0, 8)
    for (ax, az), (cx_, cz_) in zip(pts[:-1], pts[1:]):
        L = math.hypot(cx_ - ax, cz_ - az)
        if L < 1e-6:
            continue
        tx, tz = (cx_ - ax) / L, (cz_ - az) / L
        s = carry
        while s < L:
            for side in sides:
                if rng.random() < skip:
                    continue
                o = rng.uniform(*off)
                x, z = ax + tx * s + tz * side * o, az + tz * s - tx * side * o
                if any(math.hypot(x - qx, z - qz) < qr for qx, qz, qr in avoid) or not _clear(placed, x, z, 11):
                    continue
                yaw = math.atan2(-tz * side, tx * side)         # (its front, local +Z, toward the lane)
                y = gy(x, z) + LIFT
                f, w, d = cottage(b, x, y, z, yaw + rng.uniform(-0.08, 0.08), rng, lit=lit, porch=rng.random() < 0.3)
                placed.append((x, z, max(w, d) / 2 + 2))
                if gardens:
                    garden(b, f, -w / 2, -1.8 if rng.random() < 0.5 else w / 2, d / 2 + 2.2, o - 4.5, rng)
                if hedges:
                    hedge(b, [tuple(f(-w / 2 - 2, 0, o - 3.2))[::2], tuple(f(-2.4, 0, o - 3.2))[::2]], gy, h=1.8, wd=1.6)
                    hedge(b, [tuple(f(2.4, 0, o - 3.2))[::2], tuple(f(w / 2 + 2, 0, o - 3.2))[::2]], gy, h=1.8, wd=1.6)
                    ribbon(b, [tuple(f(0, 0, d / 2))[::2], tuple(f(0, 0, o - 2))[::2]], 1.8, gy, PAINT, LANE, lift=0.5)
            s += rng.uniform(*every)
        carry = s - L
    return placed


def _field_hedges(b, gy, rng, R0, E, n, gaps=()):
    """Hedged closes about the village's edge: short hedges out from the houses and across, paddocks and garths, not
    long lines over the fields (the map's farmland draws its own field bounds)."""
    a0 = rng.uniform(0, math.tau)
    rays = []
    for k in range(n):
        a = a0 + math.tau * k / n + rng.uniform(-0.15, 0.15)
        r0 = R0 + rng.uniform(-10, 6)
        pts = [P(a, r0), P(a + rng.uniform(-0.1, 0.1), r0 + rng.uniform(26, 40))]
        pts = [(min(E - 20, max(-E + 20, x)), min(E - 20, max(-E + 20, z))) for x, z in pts]
        rays.append(pts)
        hedge(b, pts, gy, gaps=gaps, rng=rng)
    for k in range(n):                                                    # the closes' outer hedges
        if rng.random() < 0.3:
            continue
        hedge(b, [rays[k][1], rays[(k + 1) % n][1]], gy, gaps=gaps, rng=rng)


# ============================================================ the kits
def village_hobbit():
    """The hill village (Tookbank, Overhill, the Green Hill Country, Needlehole): a long bank with two rows of holes
    on its sunny side and chimneys through its turf, trees crowning its back; below it a lane of thatched houses
    with gardens and hedges, a green with a great tree, an orchard, and hedged fields round about."""
    b = B(851)
    rng = b.rng

    def raw(x, z):
        # a long bank behind the lane (toward -Z), its face cut in two steep steps where the holes are dug, rounded
        # over the top and falling away behind and at both ends; a lesser knoll to the east
        y = bank(x, z, -37, -20, 125, H=11, back=40) + bank(x, z, -63, -24, 100, H=12, back=45)
        y += 14 * math.exp(-(math.hypot(x - 100, z + 76) / 30) ** 2)
        return y + 1.0 * fbm(x, z, 30) + 0.6 * fbm(x, z, 12, 2, 3.0)
    gy = _ground(b, raw)

    def face_z(x, lvl):                                   # the foot of each cut, where the holes' faces stand
        return (-37 if lvl == 0 else -63) - 3 * math.sin(x * 0.045)
    smial_bank(b, gy, (-86, -62, -38, -14, 10, 34), lambda x: face_z(x, 0), rng=rng)
    smial_bank(b, gy, (-64, -40, -16, 8), lambda x: face_z(x, 1), rng=rng, door_r=2.2, w=12)
    for x in (-70, -46, -22, 4, 26, -40, -12):                            # chimneys poking through the turf
        z = face_z(x, 1 if x < 0 else 0) - 12 - rng.uniform(0, 6)
        chimney_pot(b, x, gy(x, z) + LIFT, z)
    # the lane along the bank's foot, and its houses on the near side
    lane = [(-148, 22), (-90, 14), (-30, 12), (30, 16), (80, 8), (148, 2)]
    ribbon(b, chaikin(lane, 2), 6.5, gy, PAINT, LANE, lift=0.6, step=5)
    ribbon(b, chaikin([(-2, 13), (-2, -4), (-2, face_z(-2, 0) + 6)], 2), 3.2, gy, PAINT, LANE, lift=0.55, step=4)
    placed = [(60, 60, 18), (-60, 70, 22)]
    _lane_houses(b, gy, rng, lane, placed, sides=(1,), off=(17, 21), every=(23, 30), skip=0.15)
    # the green with its great tree (a party field's), and an orchard
    tree(b, 60, gy(60, 60) + LIFT, 60, 24, 10, (0.3, 0.46, 0.2))
    orchard(b, -60, 70, 5, 4, 8, gy, rng, yaw=0.2)
    for x, z, yaw in ((112, 66, -0.5), (-118, 70, 0.6), (8, 92, 0.1)):
        if _clear(placed, x, z, 12):
            f, w, d = cottage(b, x, gy(x, z) + LIFT, z, yaw, rng)
            placed.append((x, z, 12))
            garden(b, f, -w / 2, w / 2, d / 2 + 2, d / 2 + 8, rng)
    # hedgerows: round the houses' backs along the lane, and out into the fields
    _field_hedges(b, gy, rng, 110, 150, 7, gaps=[(x, z, r) for x, z, r in placed])
    _trees(b, gy, rng, 60, lambda x, z: (raw(x, z) > 20 and z < -80) or (rng.random() < 0.18 and _clear(placed, x, z, 8)
                                                                         and raw(x, z) < 6 and abs(z - 12) > 20))
    return b, (300, 300), 34


def village_hobbit_lane():
    """The lane village on a road (Frogmorton, Waymeet, Whitfurrows, Stock): the road through it lined both sides
    with thatched houses behind their gardens and hedges, the inn on the green with its sign, the village pond
    on the green, a low bank of holes behind the houses on one side, orchards, hedged fields."""
    b = B(852)
    rng = b.rng

    def raw(x, z):
        return 1.2 * fbm(x, z, 60, 3, 2.0) + bank(x, z, -80, -52, 100, back=34)
    gy = _ground(b, raw)
    road = [(-150, 4), (-100, 2), (-40, -2), (20, 0), (80, 4), (150, 8)]
    ribbon(b, chaikin(road, 2), 8, gy, PAINT, LANE, lift=0.6, step=5)
    # the green on the road's south side: the inn behind it, the pond, a great tree
    inn(b, -6, gy(-6, 54) + LIFT, 54, math.pi, rng, sign_col=(0.3, 0.24, 0.16))
    pond(b, 34, 36, 13, 9, LIFT + 0.9 + gy(34, 36), seed=1.3)
    for a in (0.3, 1.6, 2.9, 4.4):
        willow(b, 34 + 16 * math.cos(a), gy(34, 36) + LIFT, 36 + 12 * math.sin(a), rng)
    tree(b, -40, gy(-40, 30) + LIFT, 30, 22, 9, (0.3, 0.46, 0.2))
    placed = [(-6, 54, 26), (34, 36, 20), (-40, 30, 12)]
    _lane_houses(b, gy, rng, road, placed, off=(17, 21), every=(22, 28), skip=0.12, lit=0.35)
    # a lane north off the road, houses along it, and the bank of holes behind
    side = [(60, 4), (64, -40), (58, -88)]
    ribbon(b, chaikin(side, 2), 4.5, gy, PAINT, LANE, lift=0.6, step=5)
    _lane_houses(b, gy, rng, side, placed, off=(13, 16), every=(22, 28), skip=0.3)
    smial_bank(b, gy, (-112, -88, -64, -40, -16, 8), lambda x: -81 - 3 * math.sin(x * 0.045), rng=rng)
    orchard(b, 110, 52, 5, 3, 8, gy, rng, yaw=-0.1)
    orchard(b, -110, -40, 4, 3, 8, gy, rng, yaw=0.3)
    _field_hedges(b, gy, rng, 105, 150, 8, gaps=[(x, z, r) for x, z, r in placed])
    _trees(b, gy, rng, 50, lambda x, z: rng.random() < 0.25 and _clear(placed, x, z, 8) and abs(z) > 30
           and not (-125 < z < -60 and abs(x) < 120))
    return b, (300, 300), 26


def village_hobbit_water():
    """The mill-pond village (Budgeford, Willowbottom, Rushey, Deephallow, by the Shire's waters): the mill-pond
    with its willows and reeds, the stone mill with its great wheel on the leat, a little bridge, houses round the
    pond and along the lane, a bank of holes, hedged fields and orchards."""
    b = B(853)
    rng = b.rng

    def raw(x, z):
        bank_ = bank(x, z, -76, -44, 95, back=36)
        return 1.0 * fbm(x, z, 60, 3, 2.0) + bank_
    gy = _ground(b, raw)
    py = LIFT + 0.9
    pts = pond(b, -10, 20, 46, 26, py, n=26, seed=0.7)
    # the leat out of the pond's east end past the mill, and on out of the piece
    leat = [(34, 22), (52, 20), (70, 24), (100, 34), (150, 40)]
    ribbon(b, chaikin(leat, 2), 5.5, lambda x, z: 0.0, PAINT, WATER, lift=0.45, step=6)
    for _ in range(9):                                                     # reeds about the pond's edge
        x, z = rng.choice(pts)
        for _ in range(5):
            beam(b, (x + rng.uniform(-3, 3), py, z + rng.uniform(-3, 3)), (x + rng.uniform(-3, 3), py + 4.5,
                 z + rng.uniform(-3, 3)), 0.28, PAINT, (0.52, 0.56, 0.3))
    for a in (0.6, 1.5, 2.3, 3.4, 4.3, 5.4):
        x, z = -10 + 54 * math.cos(a), 20 + 33 * math.sin(a)
        willow(b, x, gy(x, z) + LIFT, z, rng)
    # the mill: tall, of stone, under thatch, its wheel on the leat
    mx, mz = 60, 6
    my = gy(mx, mz) + LIFT
    mf = Frame(mx, my, mz, 0.0)
    obox(b, mf, -9, 9, -3, 11, -7, 7, PAINT, (0.74, 0.7, 0.62), top=False)
    loaf_roof(b, mf, 3.5, 8.6, 10.4, 7.5, (0.86, 0.72, 0.48))
    for u in (-4.5, 4.5):
        _fdisc(b, mf, u, 6.5, 7.06, 1.0, WOOD, n=10)
        _fdisc(b, mf, u, 6.5, 7.12, 0.7, LAMP, n=10)
    _fdisc(b, mf, 0, 1.8, 7.06, 1.8, WOOD, n=12)
    wf = Frame(mx, my, mz + 14.5, 0.0)                                      # the wheel, upright beside the leat
    R, n = 7.0, 12
    for side in (-1.2, 1.2):
        rim = [wf(side, 3 + R * math.cos(a), R * math.sin(a)) for a in [math.tau * k / n for k in range(n)]]
        for i in range(n):
            beam(b, tuple(rim[i]), tuple(rim[(i + 1) % n]), 0.5, PAINT, WOOD)
    for k in range(n):
        a = math.tau * k / n
        beam(b, tuple(wf(-1.3, 3 + R * math.cos(a), R * math.sin(a))), tuple(wf(1.3, 3 + R * math.cos(a), R * math.sin(a))),
             0.55, PAINT, mul(WOOD, 0.9))
        beam(b, tuple(wf(0, 3, 0)), tuple(wf(0, 3 + R * math.cos(a), R * math.sin(a))), 0.3, PAINT, WOOD)
    # the little bridge over the leat on the lane
    lane = [(-150, -30), (-90, -24), (-40, -18), (10, -16), (82, -8), (88, 30), (92, 80), (96, 150)]
    ribbon(b, chaikin(lane, 2), 6, gy, PAINT, LANE, lift=0.6, step=5)
    bf = Frame(90, gy(90, 30) + LIFT, 30, 0.0)
    obox(b, bf, -4.6, 4.6, -1.0, 1.4, -6, 6, PAINT, (0.72, 0.68, 0.6))
    for s in (-1, 1):
        obox(b, bf, s * 4.6 - 0.6, s * 4.6 + 0.6, 1.4, 2.6, -6, 6, PAINT, (0.66, 0.62, 0.56))
    placed = [(-10, 20, 54), (60, 6, 16), (66, 20, 10), (90, 30, 10)]
    _lane_houses(b, gy, rng, lane, placed, off=(16, 20), every=(22, 28), skip=0.15)
    for a in (2.0, 2.6, 3.2, 3.8):                                         # houses on the pond's south shore
        x, z = -10 + 72 * math.cos(a), 20 + 46 * math.sin(a) + 14
        if z < 40 or not _clear(placed, x, z, 11):
            continue
        yaw = math.atan2(-10 - x, 20 - z)
        f, w, d = cottage(b, x, gy(x, z) + LIFT, z, yaw, rng)
        placed.append((x, z, 12))
        garden(b, f, -w / 2, w / 2, d / 2 + 2, d / 2 + 7, rng, kind="flowers")
    smial_bank(b, gy, (-104, -80, -56, -32, -8, 16), lambda x: -77 - 3 * math.sin(x * 0.045), rng=rng)
    orchard(b, -112, 60, 4, 4, 8, gy, rng, yaw=0.2)
    _field_hedges(b, gy, rng, 110, 150, 7, gaps=[(x, z, r) for x, z, r in placed])
    _trees(b, gy, rng, 50, lambda x, z: rng.random() < 0.25 and _clear(placed, x, z, 8) and abs(z + 20) > 16
           and not (-125 < z < -60 and -120 < x < 80))
    return b, (300, 300), 26
