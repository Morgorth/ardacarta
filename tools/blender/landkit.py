"""Tools for pieces that are mostly land (the Meneltarma, Mount Doom, the Lonely Mountain...): a hill or mountain meshed from its height function on close-set rings, with
roads, waters and fires laid on its own faces, a spiral road built out from it, and shapes lofted ring upon ring. Same conventions as make_map_free.py."""
import math

from mathutils import Vector, noise
from mathutils.bvhtree import BVHTree

from make_map_free import GRASSP, PAINT, ROCK, WHITE, fbm, ico, mul, smooth


def nz(x, z, s, seed=0.0):
    return noise.noise(Vector((x * s, z * s, seed)))


class Land:
    """`shape(x, z)` the height, `rings` the radii (or shares of `R(a)`), `na` points round each; `paint(m, n)` gives a face's (material, colour) from its middle and its
    normal. `at(x, z)` is then the height of the mesh itself, facets and all."""

    def __init__(self, b, shape, rings, na, paint, R=None, jitter=0.012, still=lambda r: False, cx=0.0, cz=0.0):
        self.b, self.shape = b, shape
        V = []
        for j, r in enumerate(rings):
            row = []
            for i in range(na):
                a = math.tau * (i + (0.5 if j % 2 else 0)) / na
                rj = r * (R(a) if R else 1.0) * (1 + (0.0 if still(r) else jitter) * math.sin(i * 7.1 + j * 3.3))
                x, z = cx + rj * math.cos(a), cz + rj * math.sin(a)
                row.append(Vector((x, shape(x, z), z)))
            V.append(row)
        P = []
        for j in range(len(rings) - 1):
            for i in range(na):
                e = (i + 1) % na
                p, q, s, u = V[j][i], V[j][e], V[j + 1][i], V[j + 1][e]
                for t in (((p, s, q), (q, s, u)) if j % 2 == 0 else ((p, s, u), (p, u, q))):
                    n = (t[1] - t[0]).cross(t[2] - t[0])
                    if n.length < 1e-6:
                        continue
                    n = n.normalized() if n.y >= 0 else -n.normalized()
                    P += [tuple(c) for c in t]
                    mat, col = paint((t[0] + t[1] + t[2]) / 3, n)
                    b.face(t, mat, col, d=tuple(n))
        self.tree = BVHTree.FromPolygons(P, [(i, i + 1, i + 2) for i in range(0, len(P), 3)])

    def at(self, x, z):
        hit = self.tree.ray_cast(Vector((x, 1e5, z)), Vector((0, -1, 0)))
        return hit[0].y if hit[0] else self.shape(x, z)

    def lay(self, line, w, mat, col, lift, step=16.0, across=3, soften=3, sunk=3.0, vary=0.07, clear=0):
        """A road, a water or a stream of fire (`w` its width, or a function of 0..1 along it), cut small enough to follow the faces."""
        pts = []
        for (x0, z0), (x1, z1) in zip(line, line[1:]):
            m = max(1, int(math.hypot(x1 - x0, z1 - z0) / step))
            pts += [(x0 + (x1 - x0) * i / m, z0 + (z1 - z0) * i / m) for i in range(m)]
        pts.append(line[-1])
        for _ in range(soften):
            pts = [pts[0]] + [tuple((p[c] + 2 * q[c] + s[c]) / 4 for c in (0, 1)) for p, q, s in zip(pts, pts[1:], pts[2:])] + [pts[-1]]
        rows = []
        for i, (x, z) in enumerate(pts):
            (xa, za), (xb, zb) = pts[max(0, i - 1)], pts[min(len(pts) - 1, i + 1)]
            L = math.hypot(xb - xa, zb - za) or 1
            nx, nz = -(zb - za) / L, (xb - xa) / L
            ww = w(i / max(1, len(pts) - 1)) if callable(w) else w
            row = [(x + nx * ww * (k / across - 0.5), z + nz * ww * (k / across - 0.5)) for k in range(across + 1)]
            top = max(self.at(*p) for p in row)
            rows.append([(p[0], max(self.at(*p), top - sunk) + lift, p[1]) for p in row])
        for _ in range(clear):                                                # lifted where the ground between two rows would cut through
            up = [0.0] * len(rows)
            for i, (r0, r1) in enumerate(zip(rows, rows[1:])):
                d = max(self.at((p[0] + q[0]) / 2, (p[2] + q[2]) / 2) + 0.5 * lift - (p[1] + q[1]) / 2 for p, q in zip(r0, r1))
                up[i], up[i + 1] = max(up[i], d), max(up[i + 1], d)
            rows = [[(p[0], p[1] + max(0.0, u), p[2]) for p in row] for row, u in zip(rows, up)]
        for r0, r1 in zip(rows, rows[1:]):
            for k in range(across):
                self.b.face([r0[k], r0[k + 1], r1[k + 1], r1[k]], mat, mul(col, self.b.rng.uniform(1 - vary, 1 + vary)), d=(0, 1, 0))
        return pts

    def fall(self, x, z, step, n, bend=0.35, stop=-1e9):
        """The way a stream takes downhill from (x, z): `n` steps at most."""
        pts, dx, dz = [(x, z)], 0.0, 0.0
        for _ in range(n):
            e = step * 0.6
            gx, gz = self.at(x - e, z) - self.at(x + e, z), self.at(x, z - e) - self.at(x, z + e)
            L = math.hypot(gx, gz) or 1
            dx, dz = bend * dx + gx / L, bend * dz + gz / L
            L = math.hypot(dx, dz) or 1
            x, z = x + step * dx / L, z + step * dz / L
            pts.append((x, z))
            if self.at(x, z) < stop:
                break
        return pts

    def spiral(self, th0, th1, y0, y1, n, width, road, wall, r_in, r_out, rise=0.78, over=0, parapet=None, wall_mat=ROCK, road_mat=WHITE, dig=14.0, clamp=None, seek=5.0, calm=14):
        """A road built out from the mountain on a wall, winding from the angle `th0` at height `y0` to `th1` at `y1`. `over`: how many of its first steps climb over whatever
        ridge they meet. Returns its middle line [(x, y, z)]."""
        b, at, rng = self.b, self.at, self.b.rng
        Y = [y0 + (y1 - y0) * (k / n) ** rise for k in range(n + 1)]
        T = [th0 + (th1 - th0) * k / n for k in range(n + 1)]
        Rr = []
        for k in range(n + 1):                                                # where the mountain stands at the road's height
            r = r_in
            while r < r_out and at(r * math.cos(T[k]), r * math.sin(T[k])) > Y[k]:
                r += seek
            Rr.append(r)
        for _ in range(calm):
            Rr = [max(Rr[k] - 0.3 * seek, (Rr[max(0, k - 1)] + Rr[k] + Rr[min(n, k + 1)]) / 3) for k in range(n + 1)]
        if clamp:
            Rr = [min(r, clamp(k)) for k, r in enumerate(Rr)]
        for k in range(over):
            Y[k] = max(Y[k], max(at((Rr[k] + q * width) * math.cos(T[k]), (Rr[k] + q * width) * math.sin(T[k])) for q in (-0.3, 0.3, 0.85)) + 0.1 * width)
        for _ in range(3 if over else 0):
            Y[1:over] = [(Y[k - 1] + 2 * Y[k] + Y[k + 1]) / 4 for k in range(1, over)]
        P = lambda th, r, y: (r * math.cos(th), y, r * math.sin(th))           # noqa: E731
        ph, pw = 0.29 * width, 0.14 * width
        for k in range(n):
            ta, tb, ra, rb, ya, yb = T[k], T[k + 1], Rr[k], Rr[k + 1], Y[k], Y[k + 1]
            b.face([P(ta, ra - dig, ya), P(ta, ra + width, ya), P(tb, rb + width, yb), P(tb, rb - dig, yb)], road_mat, mul(road, rng.uniform(0.92, 1.0)), d=(0, 1, 0))
            out = (math.cos((ta + tb) / 2), 0, math.sin((ta + tb) / 2))
            o0, o1 = P(ta, ra + width, ya), P(tb, rb + width, yb)
            g0, g1 = min(at(o0[0], o0[2]), ya) - 0.4 * width, min(at(o1[0], o1[2]), yb) - 0.4 * width
            b.face([o0, o1, (o1[0], g1, o1[2]), (o0[0], g0, o0[2])], wall_mat, mul(wall, rng.uniform(0.9, 1.1)), d=out)
            if parapet:
                i0, i1 = P(ta, ra + width - pw, ya + ph), P(tb, rb + width - pw, yb + ph)
                u0, u1 = (o0[0], ya + ph, o0[2]), (o1[0], yb + ph, o1[2])
                b.face([i0, u0, u1, i1], road_mat, mul(parapet, 1.1), d=(0, 1, 0))
                b.face([u0, u1, o1, o0], road_mat, mul(parapet, 0.96), d=out)
                b.face([i0, i1, P(tb, rb + width - pw, yb), P(ta, ra + width - pw, ya)], road_mat, mul(parapet, 0.88), d=tuple(-c for c in out))
        return [P(T[k], Rr[k] + 0.3 * width, Y[k]) for k in range(n + 1)]


def loft(b, rings, mat, col, caps=(True, True), tone=None):
    """A skin over rings of the same number of points, each facing away from the line through their middles. `tone(p)` lightens or darkens a face."""
    mid = [sum((Vector(p) for p in r), Vector()) / len(r) for r in rings]
    n = len(rings[0])
    for j in range(len(rings) - 1):
        c = (mid[j] + mid[j + 1]) / 2
        for i in range(n):
            e = (i + 1) % n
            q = [Vector(rings[j][i]), Vector(rings[j][e]), Vector(rings[j + 1][e]), Vector(rings[j + 1][i])]
            for t in ((q[0], q[1], q[2]), (q[0], q[2], q[3])):
                m = (t[0] + t[1] + t[2]) / 3
                b.face(t, mat, mul(col, tone(m)) if tone else col, away=c)
    for on, r, k, o in ((caps[0], rings[0], 0, 1), (caps[1], rings[-1], -1, -2)):
        if on:
            b.face(r, mat, mul(col, tone(mid[k])) if tone else col, d=tuple(mid[k] - mid[o]))


def limb(b, pts, radii, mat, col, n=8, tone=None, flat=1.0):
    """A sleeve, an arm or a haft: a loft along `pts`, round or flattened across."""
    P = [Vector(p) for p in pts]
    rings = []
    for i, p in enumerate(P):
        d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        u = d.cross(Vector((0, 0, 1)) if abs(d.z) < 0.8 else Vector((1, 0, 0))).normalized()
        v = d.cross(u)
        rings.append([p + u * radii[i] * math.cos(math.tau * k / n) + v * radii[i] * flat * math.sin(math.tau * k / n) for k in range(n)])
    loft(b, rings, mat, col, tone=tone)


def _h(i, j, k):
    v = math.sin(i * 127.1 + j * 311.7 + k * 74.7) * 43758.5453
    return v - math.floor(v)


def blocks(x, y, sx, sy, seed=0.0):
    """How rock breaks: the plane in upright blocks some `sx` by `sy`, each standing out by its own share (0..1) and leaning its own way. Returns (share, closeness to its edge 0..1)."""
    gx, gy = x / sx, y / sy
    i0, j0 = math.floor(gx), math.floor(gy)
    best, second, val = 9.0, 9.0, 0.0
    for i in range(i0 - 1, i0 + 2):
        for j in range(j0 - 1, j0 + 2):
            px, py = i + 0.15 + 0.7 * _h(i, j, seed), j + 0.15 + 0.7 * _h(i, j, seed + 1)
            d = max(abs(gx - px), abs(gy - py)) + 0.25 * min(abs(gx - px), abs(gy - py))
            if d < best:
                best, second = d, best
                val = _h(i, j, seed + 2) + 0.35 * (gx - px) * (_h(i, j, seed + 3) * 2 - 1) - 0.4 * (gy - py) * _h(i, j, seed + 4)
            elif d < second:
                second = d
    return val, 1 - min(1.0, (second - best) * 4.0)


def cliff(b, x0, x1, foot, top, y0, paint, nx=90, ny=20, back=(90.0, 7), crest=None, size=(26.0, 40.0), out=13.0, lean=0.1, calm=None, ledge=0.55, seed=1.0, hole=None):
    """A wall of living rock along X looking +Z, broken in upright blocks with ledges between them and clefts down it. `foot(x, y)` its line, `top(x)` its height over
    `y0`; `calm(x, y)` (0..1) where it is smoothed, or a (share, z) pair: held at that z. Behind the brink it runs back `back` = (metres, rows) at `crest(x, t)` times its height.
    `hole(x, y)`: where it is left open, for a cave's mouth. `paint(m, n)` gives (material, colour)."""
    crest = crest or (lambda x, t: (1 + 0.16 * math.sin(math.pi * min(1.0, 1.3 * t) * 0.5)) * (1 - smooth(0.6, 1.0, t)))
    P = []
    for i in range(nx + 1):
        x = x0 + (x1 - x0) * i / nx
        H, col = top(x), []
        for j in range(ny + 1):
            v = j / ny
            xx = x + (x1 - x0) / nx * 0.32 * math.sin(i * 12.9 + j * 78.2) * (0 < j)
            y = H * (v + (0.3 / ny * math.sin(i * 4.7 + j * 39.3) if 0 < j < ny else 0))
            s, e = blocks(xx + 6 * fbm(xx, y, 40, 2, seed), y + 9 * fbm(xx, 0, 50, 2, seed + 3), size[0], size[1], seed)
            s2, _e = blocks(xx, y, size[0] * 0.5, size[1] * 0.4, seed + 9)
            z = foot(xx, y) - lean * y + out * (s - 0.45) + 0.13 * out * (s2 - 0.4) - ledge * 0.3 * out * e * e
            z += 0.5 * out * smooth(0.16, 0.0, v)                              # spreading at the foot
            c = calm(xx, y) if calm else 0
            if isinstance(c, tuple):
                z = z + (c[1] - z) * c[0]
            elif c:
                z = z + (foot(xx, y) - lean * y - z) * c
            col.append(Vector((xx, y0 + (y if j else -10), z)))
        bz, br = col[-1].z, back[1]
        for q in range(1, br + 1):
            t = (q / br) ** 1.15
            y = H * crest(x, t) + (0.3 * out * fbm(x * 1.7, q * 23, 30, 2, seed + 5) + 0.6 * out * (blocks(x, q * 14, size[0], 30, seed + 7)[0] - 0.4)) * (1 - t) * min(1, H / 40)
            col.append(Vector((x + 0.3 * (x1 - x0) / nx * math.sin(i * 3.1 + q * 7.7), y0 + y - 6 * t, bz - back[0] * t)))
        P.append(col)
    for i in range(nx):
        for j in range(ny + back[1]):
            q = (P[i][j], P[i + 1][j], P[i + 1][j + 1], P[i][j + 1])
            if hole and j < ny and hole((q[0].x + q[2].x) / 2, (q[0].y + q[2].y) / 2 - y0):
                continue
            for tri in (((q[0], q[1], q[2]), (q[0], q[2], q[3])) if (i + j) % 2 else ((q[0], q[1], q[3]), (q[1], q[2], q[3]))):
                n = (tri[1] - tri[0]).cross(tri[2] - tri[0])
                if n.length < 1e-6:
                    continue
                n.normalize()
                if (n.z < 0 and j < ny) or (n.y < 0 and j >= ny):
                    n = -n
                m, c = paint((tri[0] + tri[1] + tri[2]) / 3, n)
                b.face(tri, m, c, d=tuple(n))
    return lambda x, j=ny: P[max(0, min(nx, round((x - x0) / (x1 - x0) * nx)))][j]


def rockface(col, high=1.3, turf=None, turf_at=0.62, seed=4.0, strata=9.0, mat=ROCK, turf_mat=GRASSP):
    """The `paint` of a cliff: lit on its ledges, banded a little, darker in its clefts; turf (a colour) where it lies flat enough."""
    def fn(m, n):
        k = 0.7 + (high - 0.7) * max(0.0, n.y) + 0.1 * n.x + 0.22 * fbm(m.x + m.z, m.y, 34, 2, seed) + 0.05 * math.sin(m.y / strata + 3 * fbm(m.x, m.z, 60, 2, seed + 2))
        if turf and n.y > turf_at + 0.55 * fbm(m.x, m.z, 60, 2, seed + 5):
            return turf_mat, mul(turf, 0.8 + 0.3 * k)
        return mat, mul(col, k)
    return fn


def scree(b, n, where, size, col, ground=lambda x, z: 0.0, mat=ROCK, tall=(0.6, 1.0)):
    """Fallen blocks: `where()` gives each one's (x, z)."""
    for _ in range(n):
        p = where()
        if p is None:
            continue
        s = b.rng.uniform(*size)
        ico(b, (p[0], ground(*p) + s * 0.25, p[1]), s, mat, mul(col, b.rng.uniform(0.8, 1.2)), squash=(1.1, b.rng.uniform(*tall), 1), jitter=0.28)


def cave(b, f, arch, depth, col, lip=3.0, back=(0.004, 0.004, 0.005), shrink=0.72, stones=1.0, bend=0.0):
    """A cave's mouth on the frame `f` (its front +w): `arch` the outline [(u, v)] from one foot over to the other; great rough stones about it, a throat running `depth` back into the dark."""
    rng, n = b.rng, len(arch)
    vm = max(v for _u, v in arch)
    rows = []
    for t in (0.0, 0.3, 0.65, 1.0):
        k = 1 - (1 - shrink) * t
        rows.append([f(u * k * (1 + 0.07 * math.sin(i * 5.3 + 9 * t)) + bend * t * t, v * (k if v > 0 else 1), lip - (depth + lip) * t) for i, (u, v) in enumerate(arch)])
    for j in range(3):
        for i in range(n - 1):
            q = [rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]]
            b.face(q, ROCK, mul(col, (0.62, 0.34, 0.12)[j] * rng.uniform(0.85, 1.15)), to=f(bend * 0.3, vm * 0.4, -depth * (j + 0.5) / 3))
        b.face([rows[j][0], rows[j][-1], rows[j + 1][-1], rows[j + 1][0]], ROCK, mul(col, (0.7, 0.4, 0.14)[j]), d=(0, 1, 0))
    b.face(rows[3], PAINT, back, d=f(0, 0, 1) - f(0, 0, 0))
    for i in range(n - 1):                                                    # the stones about the mouth
        (u0, v0), (u1, v1) = arch[i], arch[i + 1]
        L = math.hypot(u1 - u0, v1 - v0)
        ou, ov = -(v1 - v0) / L, (u1 - u0) / L
        for q in range(max(1, round(L / 6))):
            t = (q + 0.5) / max(1, round(L / 6))
            s = rng.uniform(3.6, 5.4) * stones
            ico(b, f(u0 + (u1 - u0) * t + ou * s * 0.72, v0 + (v1 - v0) * t + ov * s * 0.72, lip - 0.3 * s + rng.uniform(-1, 1)), s, ROCK, mul(col, rng.uniform(0.86, 1.22)), squash=(1, 1, 0.9), jitter=0.3)
