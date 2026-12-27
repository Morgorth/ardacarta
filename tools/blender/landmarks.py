"""Three landmarks of the War of the Ring: the Doors of Durin under the walls of Moria, the ruined ring on Weathertop and
Radagast's Rhosgobel. Listed in make_map_free.py (which imports this module lazily); same conventions: real metres, +Y up,
front +Z, at most 4 materials. Original designs, worked out from the text only."""
import math

import city_kit as K
import make_map_free as F
import ruins_kit as R
from city_kit import Style
from make_map_free import (B, GLOW, GRASSP, LIFT, PAINT, ROCK, STONE, THATCH, TIMBER, Frame, Vector, beam, cone, cyl, faded, fbm, field, ico, mul,  # noqa: F401
                           obox, ribbon, smooth, tree)

HOLLY = [(0.035, 0.12, 0.045), (0.045, 0.15, 0.05), (0.03, 0.1, 0.045)]
BERRY = (0.55, 0.03, 0.02)
BARK = (0.2, 0.17, 0.14)


def tube(b, pts, r0, r1, mat, col, n=6, tip=True):
    """A limb through `pts`, thinning from r0 to r1, its rings square to it."""
    P = [Vector(p) for p in pts]
    rings = []
    m = len(P) - 1
    for i, p in enumerate(P):
        t = (P[min(i + 1, m)] - P[max(i - 1, 0)]).normalized()
        u = t.cross(Vector((0, 1, 0)) if abs(t.y) < 0.92 else Vector((1, 0, 0))).normalized()
        v = t.cross(u)
        r = r0 + (r1 - r0) * i / m
        rings.append([p + (u * math.cos(math.tau * k / n) + v * math.sin(math.tau * k / n)) * r for k in range(n)])
    for i in range(m):
        c = (P[i] + P[i + 1]) / 2
        cc = col(i / m) if callable(col) else col
        for k in range(n):
            j = (k + 1) % n
            b.face([rings[i][k], rings[i][j], rings[i + 1][j], rings[i + 1][k]], mat, mul(cc, 1.0 if k % 2 else 0.86), away=c)
    if tip:
        b.face(rings[-1], mat, col(1.0) if callable(col) else col, d=tuple(P[m] - P[m - 1]))


def holly(b, x, y, z, h):
    """A holly tree taller than any other: a stout grey bole, dense dark tiers of leaf, red berries among them."""
    rng = b.rng
    tube(b, [(x, y - 3, z), (x + h * 0.01, y + h * 0.3, z), (x, y + h * 0.62, z)], h * 0.062, h * 0.03, PAINT, (0.24, 0.23, 0.21), n=7, tip=False)
    for k in range(4):                                                       # roots gripping the stone
        a = math.tau * k / 4 + 0.5
        beam(b, (x, y + h * 0.05, z), (x + h * 0.13 * math.sin(a), y - 1.2, z + h * 0.13 * math.cos(a)), h * 0.02, PAINT, BARK)
    for t, r, n in ((0.3, 0.27, 6), (0.48, 0.24, 6), (0.66, 0.18, 5), (0.82, 0.11, 3)):
        for k in range(n):
            a = math.tau * (k + rng.uniform(-0.15, 0.15)) / n + t * 9
            q = (x + h * r * 0.62 * math.sin(a), y + h * (t + rng.uniform(-0.03, 0.03)), z + h * r * 0.62 * math.cos(a))
            ico(b, q, h * r * 0.6, PAINT, rng.choice(HOLLY), squash=(1, 0.72, 1), jitter=0.2)
            for _ in range(2):
                e, g = a + rng.uniform(-0.7, 0.7), rng.uniform(-0.3, 0.5)
                w = h * r * 0.6
                ico(b, (q[0] + w * 0.9 * math.sin(e) * math.cos(g), q[1] + w * 0.66 * math.sin(g), q[2] + w * 0.9 * math.cos(e) * math.cos(g)), h * 0.016, PAINT, BERRY, jitter=0.0)
    ico(b, (x, y + h * 0.95, z), h * 0.075, PAINT, HOLLY[1], squash=(0.8, 1.5, 0.8), jitter=0.15)


def west_gate():
    """FR II-4 'A Journey in the Dark': the Walls of Moria, 'great grim cliffs' above a dark still lake where the Sirannon was dammed; the narrow strip of land at their
    foot; two huge holly trees, 'like sentinel pillars at the end of the road'; between them the Doors in a smooth face of the cliff, their lines of ithildin showing only by
    moon and star: an arch of interlacing letters over two pillars, the hammer and anvil under a crown with seven stars, two trees bearing crescent moons, and in the midst the star of
    the House of Fëanor; the old paved road running under the water; the Watcher's many pale-green arms reaching out of it."""
    b = B(9801)
    rng = b.rng
    FZ, EX = -14.0, 246.0
    DW, DH = 29.0, 92.0                                                       # the smooth face the Doors stand in

    def top(x):
        t = abs(x) / EX
        return max(0.0, (150 + 34 * fbm(x, 0, 70, 3, 5.0)) * (1 - smooth(0.34, 1.0, t)))

    def face_z(x, y):                                                        # the cliff's line: buttresses and clefts, stepping back in ledges
        k = smooth(DW, DW + 16, abs(x))
        k = max(k, smooth(DH, DH + 12, y))
        rib = 13 * abs(fbm(x, y * 0.12, 34, 2, 11.0)) * 2.2 + 7 * fbm(x, y * 0.3, 14, 2, 3.0)
        ledge = 5.0 * math.floor(y / 27 + 0.8 * fbm(x, 0, 60, 2, 8.0))
        bow = -0.0011 * x * x
        return FZ + bow + k * (9 - rib - ledge * 0.9) - 0.05 * y

    nx, ny, nb = 100, 13, 9
    xs = [-EX + 2 * EX * i / nx for i in range(nx + 1)]
    P = []
    for i, x in enumerate(xs):
        H = top(x)
        col = []
        for j in range(ny + 1):
            y = H * j / ny
            jx = x + (2.0 * math.sin(i * 12.9 + j * 78.2) if abs(x) > DW + 6 and j else 0)
            col.append((jx, y - (6 if j == 0 else 0), face_z(x, y)))
        z1 = col[-1][2]
        for q in range(1, nb + 1):                                            # over the brink and back into the mountain
            t = q / nb
            y = H * (1 + 0.42 * math.sin(math.pi * min(1.0, t * 1.15) * 0.5) * (1 - smooth(0.6, 1.0, t))) + (24 * fbm(x, q * 17, 46, 3, 21.0) - 6) * min(1, H / 60) * (1 - t)
            y *= 1 - smooth(0.72, 1.0, t)
            col.append((x + 3 * math.sin(i * 3.1 + q * 7.7), y - 4 * t, z1 - 150 * t))
        P.append(col)
    for i in range(nx):
        for j in range(ny + nb):
            a, c, d, e = P[i][j], P[i + 1][j], P[i + 1][j + 1], P[i][j + 1]
            mid = ((a[0] + d[0]) / 2, (a[1] + d[1]) / 2)
            smoothf = abs(mid[0]) < DW and mid[1] < DH
            for tri in ((a, c, d), (a, d, e)):
                v = [Vector(p) for p in tri]
                n = (v[1] - v[0]).cross(v[2] - v[0])
                if n.length < 1e-6:
                    continue
                n.normalize()
                if n.z < 0 and j < ny or n.y < 0 and j >= ny:
                    n = -n
                s = 0.62 + 0.42 * max(0, n.y) + 0.1 * n.x + 0.1 * fbm(mid[0], mid[1], 26, 2, 31.0) + 0.07 * math.sin(mid[1] / 4.2 + 2 * fbm(mid[0], 0, 50, 2, 6.0))
                if n.y > 0.72 and j >= ny - 1 and fbm(mid[0], v[0].z, 30, 2, 41.0) > -0.05:
                    b.face(tri, PAINT, mul((0.11, 0.14, 0.05), 0.9 + 0.3 * s), d=tuple(n))            # turf and heather on the ledges
                else:
                    b.face(tri, ROCK, mul((0.4, 0.4, 0.42), 0.86 if smoothf else s), d=tuple(n))
    # ---- the Doors: the smooth face a little proud, dark, two leaves that show no joint until they open
    zf = lambda y: face_z(0, y) + 0.5                                         # noqa: E731
    pts = [(-DW + 3, 0)] + [(-DW + 3, DH * 0.66)] + [((DW - 3) * math.cos(math.pi * k / 10), DH * 0.66 + (DW - 3) * math.sin(math.pi * k / 10)) for k in range(9, 0, -1)] + [(DW - 3, DH * 0.66), (DW - 3, 0)]
    b.face([(x, y, zf(y) + 0.9) for x, y in pts], STONE, (0.2, 0.205, 0.22), d=(0, 0, 1))
    for p, q in zip(pts[:-1], pts[1:]):
        b.face([(p[0], p[1], zf(p[1]) + 0.9), (q[0], q[1], zf(q[1]) + 0.9), (q[0], q[1], zf(q[1]) - 3), (p[0], p[1], zf(p[1]) - 3)], STONE, (0.3, 0.3, 0.32), away=(0, DH * 0.4, FZ))
    SIL = (0.6, 0.78, 0.95)

    def line(p, q, w=0.8, c=SIL):
        L = math.hypot(q[0] - p[0], q[1] - p[1]) or 1
        ux, uy = -(q[1] - p[1]) / L * w / 2, (q[0] - p[0]) / L * w / 2
        b.face([(x, y, zf(y) + 1.15) for x, y in ((p[0] - ux, p[1] - uy), (q[0] - ux, q[1] - uy), (q[0] + ux, q[1] + uy), (p[0] + ux, p[1] + uy))], GLOW, c, d=(0, 0, 1))

    def path(ps, w=0.8, c=SIL):
        for p, q in zip(ps[:-1], ps[1:]):
            line(p, q, w, c)

    def star(x, y, r, n=8, w=0.7):
        for k in range(n):
            a = math.tau * k / n + math.pi / 2
            line((x, y), (x + r * (1 if k % 2 == 0 else 0.62) * math.cos(a), y + r * (1 if k % 2 == 0 else 0.62) * math.sin(a)), w)
    AY = 58.0
    for r, w in ((23.5, 0.9), (18.5, 0.9)):                                   # the arch of letters, between its two lines
        path([(r * math.cos(math.pi * k / 16), AY + r * math.sin(math.pi * k / 16)) for k in range(17)], w)
    for k in range(27):                                                       # the letters
        a = math.pi * (k + 0.8) / 27.6
        c, s = math.cos(a), math.sin(a)
        line((19.8 * c, AY + 19.8 * s), (22.2 * c, AY + 22.2 * s), 0.6)
        if k % 3:
            e = a + 0.045
            path([(22.0 * c, AY + 22.0 * s), (22.0 * math.cos(e), AY + 22.0 * math.sin(e)), (20.6 * math.cos(e), AY + 20.6 * math.sin(e))], 0.45)
    for s in (-1, 1):                                                         # the pillars, and a tree wound about each
        for u in (18.5, 23.5):
            line((s * u, 4), (s * u, AY - 3), 0.8)
        line((s * 16.8, AY - 2.4), (s * 25.2, AY - 2.4), 1.3)
        line((s * 17, 4), (s * 25, 4), 1.3)
        trunk = [(s * (21 + 1.9 * math.sin(k * 0.9)), 5 + k * 4.0) for k in range(9)]
        path(trunk, 1.1)
        for k in range(2, 9):
            x, y = trunk[k]
            for q in (-1, 1):
                rch = (7.4 - 0.35 * k) if q * s < 0 else 2.2
                tip = (x + q * rch, y + 3.6)
                path([(x, y), (x + q * rch * 0.6, y + 1.2), tip], 0.55)
                if q * s < 0 and k % 2 == 0:                                   # the crescent moons they bear
                    path([(tip[0] + 1.6 * math.cos(a), tip[1] + 1.8 + 1.6 * math.sin(a)) for a in (math.pi * j / 6 + math.pi * 0.95 for j in range(7))], 0.6)
    star(0, 40, 7.4, 16, 0.8)                                                 # the star of the House of Fëanor
    path([(-4.5, 61), (4.5, 61), (3.4, 58.6), (1.6, 57.2), (1.8, 55), (-1.8, 55), (-1.6, 57.2), (-3.4, 58.6), (-4.5, 61)], 0.8)     # anvil,
    line((0, 62), (0, 66.4), 0.9)
    line((-2.4, 66.8), (2.4, 66.8), 1.9)                                      # hammer,
    path([(-5, 69.6), (5, 69.6)], 0.8)                                        # and crown, seven stars over them
    path([(-5, 69.6), (-5.6, 72.4), (-2.6, 70.8), (0, 73.4), (2.6, 70.8), (5.6, 72.4), (5, 69.6)], 0.6)
    for k in range(7):
        a = math.pi * (0.16 + 0.68 * k / 6)
        star(10.6 * math.cos(a), 65.4 + 10.6 * math.sin(a), 1.35, 6, 0.42)
    # ---- the strip of land at the cliff's foot, paved before the Doors, broken steps down to the water
    lake = []
    for k in range(40):
        a = math.tau * k / 40
        r = 1 + 0.1 * math.sin(3 * a + 1.0) + 0.07 * math.sin(5 * a + 2.2) + 0.04 * math.sin(9 * a + 0.4)
        lake.append((4 + 92 * r * math.cos(a), 92 + 74 * r * math.sin(a)))
    ln = len(lake)
    for k in range(ln):                                                       # the shore: wet shingle and black mud, then turf
        p, q = lake[k], lake[(k + 1) % ln]
        o = lambda s, e: (4 + (s[0] - 4) * e, 92 + (s[1] - 92) * e)         # noqa: E731
        for e0, e1, y0, y1, c in ((0.97, 1.05, 0.5, 2.0, (0.045, 0.045, 0.04)), (1.05, 1.13, 2.0, 2.3, (0.05, 0.065, 0.025)), (1.13, 1.3, 2.3, -3.0, (0.035, 0.075, 0.025))):
            a, d, e, f = o(p, e0), o(q, e0), o(q, e1), o(p, e1)
            if min(a[1], d[1], e[1], f[1]) < FZ + 6:
                continue
            b.face([(a[0], y0, a[1]), (d[0], y0, d[1]), (e[0], y1, e[1]), (f[0], y1, f[1])], PAINT, mul(c, rng.uniform(0.85, 1.15)), d=(0, 1, 0))
    WATER = (0.008, 0.034, 0.045)                                             # dark and still: no water of the map's
    for k in range(ln):
        p, q = lake[k], lake[(k + 1) % ln]
        b.face([(4, 1.0, 92), (p[0], 1.0, p[1]), (q[0], 1.0, q[1])], PAINT, WATER, d=(0, 1, 0))
    obox(b, Frame(0, 0, FZ, 0), -44, 44, -4, 2.8, -4, 26, STONE, (0.42, 0.41, 0.4))
    for i in range(8):                                                        # the paving's worn slabs
        for j in range(3):
            s = rng.uniform(0.8, 1.15)
            obox(b, Frame(-38.5 + i * 11, 0, FZ + 4.6 + j * 8.2, 0), -5.2, 5.2, 2, 3.0 + rng.uniform(0, 0.35), -3.8, 3.8, STONE, mul((0.47, 0.46, 0.44), s))
    for k in range(5):
        obox(b, Frame(0, 0, FZ + 27.5 + k * 3.4, 0.02 * k), -26 + k * 2, 26 - k * 2.6, -4, 2.2 - k * 0.5, -1.9, 1.9, STONE, mul((0.44, 0.43, 0.41), 1 - 0.05 * k))
    for s in (-1, 1):                                                         # the old road's kerbs going down under the lake
        for k in range(9):
            if rng.random() < 0.75:
                obox(b, Frame(s * 11 + rng.uniform(-0.6, 0.6), 0, 36 + k * 15, rng.uniform(-0.2, 0.2)), -1.3, 1.3, -2, 1.7 + rng.uniform(-0.3, 1.5), -3, 3, STONE, (0.33, 0.33, 0.32))
        holly(b, s * 47, 2.0, FZ + 15, 66)
    # ---- the drowned hollies along the shore, dead
    for _ in range(26):
        a = rng.uniform(0.02, math.pi - 0.02) if rng.random() < 0.8 else rng.uniform(math.pi, math.tau)
        e = rng.uniform(0.84, 1.02)
        x, z = 4 + 92 * e * math.cos(a), 92 + 74 * e * math.sin(a)
        if z < 26 or abs(x) < 18:
            continue
        h, lean = rng.uniform(6, 17), rng.uniform(-3, 3)
        c = mul((0.17, 0.15, 0.13), rng.uniform(0.8, 1.2))
        beam(b, (x, -1, z), (x + lean, h, z + lean * 0.5), 0.75, PAINT, c)
        for q in range(3):
            t, w = 0.45 + 0.2 * q, rng.uniform(0, math.tau)
            beam(b, (x + lean * t, h * t, z + lean * 0.5 * t), (x + lean * t + 4 * math.sin(w), h * t + 3, z + lean * 0.5 * t + 4 * math.cos(w)), 0.32, PAINT, c)
    # ---- the Watcher's arms: long, sinuous, pale-green and wet, the nearest fingering the Doors' sill
    for q in range(12):
        a0 = math.tau * q / 12 + rng.uniform(-0.2, 0.2)
        x0, z0 = 6 + 24 * math.sin(a0), 80 + 18 * math.cos(a0)
        near = q in (4, 5, 6, 7, 8)
        tx, tz = (rng.uniform(-26, 26), rng.uniform(FZ + 14, FZ + 32)) if near else (x0 + 34 * math.sin(a0), z0 + 30 * math.cos(a0))
        h, tw = rng.uniform(26, 44) if near else rng.uniform(12, 26), rng.uniform(0, 6)
        ps = []
        for k in range(15):
            t = k / 14
            up = math.sin(math.pi * min(t * 1.12, 1.0)) * h
            c1 = 6.5 * math.sin(t * 8 + tw) * t
            ps.append((x0 + (tx - x0) * t + c1, -2 + up + (4.5 if near else 1.0) * t, z0 + (tz - z0) * t + 4 * math.cos(t * 7 + tw) * t))
        e = Vector(ps[-1])
        for j in range(1, 5):                                                 # the tip curling over
            ps.append((e.x + 2.4 * math.sin(j * 1.1), e.y + 2.6 * (1 - math.cos(j * 1.1)), e.z - 1.2 * j))
        tube(b, ps, 3.4, 0.5, PAINT, lambda t: (0.24 + 0.26 * t, 0.52 + 0.2 * t, 0.34 + 0.2 * t), n=6)
        for j in range(10):                                                   # foam where it breaks the surface
            aa = math.tau * j / 10
            b.face([(x0 + r * math.sin(w), 1.12, z0 + r * math.cos(w)) for r, w in ((3.6, aa), (5.6, aa + 0.12), (5.4, aa + 0.5), (3.6, aa + 0.6))], PAINT, (0.4, 0.55, 0.5), d=(0, 1, 0))
    for _ in range(46):                                                       # boulders fallen from the walls
        x = rng.uniform(-215, 215)
        if abs(x) < 62:
            continue
        ico(b, (x, 1, face_z(x, 0) + rng.uniform(4, 22)), rng.uniform(2.5, 8), ROCK, mul((0.38, 0.38, 0.4), rng.uniform(0.8, 1.2)), squash=(1, 0.7, 1), jitter=0.24)
    b.ao = {"reach": 14}
    return b, (520, 380), 215


def weathertop():
    """FR I-11 'A Knife in the Dark': on the summit (y = 0; the hill is the atlas's landform, landforms.js amonSul) 'a wide ring of ancient stonework, now crumbling or covered
    with age-long grass', all that is left of the great watch-tower of Amon Sûl; 'in the centre a cairn of broken stones had been piled. They were blackened as if with fire', the turf
    about it burned to the roots; on the topmost stone, a flat one, the marks Gandalf left. The path comes up from the dell on the west."""
    b = R.RuinB(9802)
    b.grey = (0.62, 0.6, 0.55)
    rng = b.rng
    S = Style(wall_mat=STONE, walls=[(0.62, 0.59, 0.53), (0.55, 0.53, 0.48)], roofs=[(0.3, 0.3, 0.3)], trim=(0.6, 0.57, 0.52))
    GAP = -0.25                                                               # the path's gap, as an angle atan2(z, x)
    n = 28
    at = lambda i, r: (r * math.cos(math.tau * i / n), r * math.sin(math.tau * i / n))         # noqa: E731
    off = lambda a: abs(math.atan2(math.sin(a - GAP), math.cos(a - GAP)))     # noqa: E731
    for i in range(n):
        a = math.tau * (i + 0.5) / n
        if off(a) < 0.17:
            continue
        w = 0.5 + 0.5 * math.sin(a * 3 + 0.6) * math.sin(a * 2 + 2.0)
        c = mul((0.55, 0.53, 0.48), rng.uniform(0.86, 1.1))
        R.broken(b, at(i, 52), at(i + 1, 52), 0, 5 + 15 * w, 5.2, STONE, c, lo=0.35, hi=1.0, n=3, base=-7, wins=0.5 if w > 0.55 else None)
        if w > 0.6:                                                           # the string course where the wall still stands
            p, q = at(i, 49.2), at(i + 1, 49.2)
            beam(b, (p[0], 5.4, p[1]), (q[0], 5.4, q[1]), 0.55, STONE, mul(c, 1.16))
    # seven towers stood round it
    for k in range(7):
        a = math.tau * k / 7 + 0.3
        x, z = 53 * math.cos(a), 53 * math.sin(a)
        H = (9, 21, 7, 14, 26, 8, 12)[k]
        m, r = 9, 7.4
        P0 = [(x + r * math.sin(math.tau * j / m), z + r * math.cos(math.tau * j / m)) for j in range(m)]
        P1 = [(x + r * 0.62 * math.sin(math.tau * j / m), z + r * 0.62 * math.cos(math.tau * j / m)) for j in range(m)]
        tops = [max(2.4, H * (0.74 + 0.26 * math.cos(math.tau * j / m - a)) + rng.uniform(-1.6, 1.6)) for j in range(m)]
        cc = mul((0.56, 0.54, 0.49), rng.uniform(0.88, 1.08))
        for j in range(m):
            e = (j + 1) % m
            b.face([(P0[j][0], -7, P0[j][1]), (P0[e][0], -7, P0[e][1]), (P0[e][0], tops[e], P0[e][1]), (P0[j][0], tops[j], P0[j][1])], STONE, mul(cc, 1 if j % 2 else 0.92), away=(x, 0, z))
            b.face([(P1[j][0], 0, P1[j][1]), (P1[e][0], 0, P1[e][1]), (P1[e][0], tops[e], P1[e][1]), (P1[j][0], tops[j], P1[j][1])], STONE, mul(cc, 0.5), to=(x, 4, z))
            b.face([(P0[j][0], tops[j], P0[j][1]), (P0[e][0], tops[e], P0[e][1]), (P1[e][0], tops[e], P1[e][1]), (P1[j][0], tops[j], P1[j][1])], STONE, mul(cc, 1.1), d=(0, 1, 0))
        R.rubble(b, x * 0.8, 0.4, z * 0.8, 7, 6, (1.4, 3.4), STONE, (0.55, 0.53, 0.48))
    # the age-long grass heaped against the courses, within and without
    prof = [(33, -1.6), (39, 0.9), (44, 2.4), (48.6, 3.6), (52, 4.2), (55.6, 3.4), (61, 1.4), (69, -1.6)]
    na = 64
    secs = []
    for i in range(na + 1):
        a = math.tau * i / na
        k = 0.45 + 0.85 * (0.5 + 0.5 * math.sin(a * 5 + 1.3)) * (0.5 + 0.5 * math.sin(a * 3 - 0.4))
        k *= smooth(0.08, 0.34, off(a))
        secs.append([((r + 1.6 * math.sin(a * 11 + r)) * math.cos(a), y * k if y > 0 else y, (r + 1.6 * math.sin(a * 11 + r)) * math.sin(a)) for r, y in prof])
    for i in range(na):
        for j in range(len(prof) - 1):
            b.face([secs[i][j], secs[i][j + 1], secs[i + 1][j + 1], secs[i + 1][j]], GRASSP, mul((0.62, 0.74, 0.44), 0.86 + 0.1 * (j % 2) + 0.12 * fbm(i * 9, j * 9, 20, 2, 3.0)), d=(0, 1, 0))
    # the tower's round floor within: a broken ring of flagstones showing through the turf
    for r, m in ((14.5, 18), (21, 26), (27.5, 34)):
        for k in range(m):
            a = math.tau * k / m
            if rng.random() < 0.6:
                continue
            f = Frame(r * math.cos(a), 0, r * math.sin(a), math.pi / 2 - a)
            obox(b, f, -2.1, 2.1, -1.5, 0.3 + rng.uniform(0, 0.2), -2.4, 2.4, STONE, mul((0.5, 0.48, 0.44), rng.uniform(0.75, 1.1)))
    # turf burned to the roots about the cairn, the cairn, and its flat topmost stone
    m = 18
    rim = [((11.5 + 2.4 * math.sin(k * 2.3)) * math.cos(math.tau * k / m), 0.62, (11.5 + 2.4 * math.sin(k * 2.3)) * math.sin(math.tau * k / m)) for k in range(m)]
    for k in range(m):
        b.face([(0, 0.7, 0), rim[k], rim[(k + 1) % m]], PAINT, mul((0.045, 0.04, 0.035), rng.uniform(0.8, 1.5)), d=(0, 1, 0))
    for lvl, (r, k, s) in enumerate(((6.2, 9, 2.5), (4.0, 7, 2.2), (1.9, 4, 1.9))):
        for j in range(k):
            a = math.tau * (j + 0.4 * lvl) / k
            f = Frame(r * math.cos(a), 0.4 + lvl * 2.0, r * math.sin(a), rng.uniform(0, 3))
            g = rng.uniform(0.7, 1.25)
            obox(b, f, -s, s, 0, rng.uniform(1.8, 2.5), -s * 0.7, s * 0.7, STONE, mul((0.15, 0.14, 0.135), g))
    obox(b, Frame(0, 6.3, 0, 0.4), -3.0, 3.0, 0, 0.9, -2.3, 2.3, STONE, (0.5, 0.48, 0.44))
    for u in (-0.9, -0.3, 0.3):                                               # the scratches: three strokes
        obox(b, Frame(0, 7.2, 0, 0.4), u - 0.12, u + 0.12, 0, 0.08, -0.9, 0.9, STONE, (0.95, 0.93, 0.88))
    R.rubble(b, 0, 0.2, 0, 44, 26, (0.8, 2.3), STONE, (0.52, 0.5, 0.46))
    for k in range(12):                                                       # great blocks thrown down the crown's edge
        a = rng.uniform(0, math.tau)
        r = rng.uniform(60, 80)
        f = Frame(r * math.cos(a), -0.5, r * math.sin(a), rng.uniform(0, 3))
        s = rng.uniform(2.4, 4.6)
        obox(b, f, -s, s, -1, s * 0.8, -s * 0.6, s * 0.6, STONE, mul((0.54, 0.52, 0.47), rng.uniform(0.8, 1.05)))
    for k in range(26):                                                       # thorn and heather in the lee of the stones
        a, r = rng.uniform(0, math.tau), rng.choice((rng.uniform(40, 47), rng.uniform(57, 66)))
        if off(a) > 0.25:
            ico(b, (r * math.cos(a), 1.4, r * math.sin(a)), rng.uniform(1.2, 2.6), PAINT, rng.choice([(0.1, 0.16, 0.05), (0.14, 0.17, 0.05), (0.2, 0.1, 0.13)]), squash=(1.2, 0.7, 1.2), jitter=0.2)
    b.ao = {"reach": 9}
    return b, (170, 170), 27


def rhosgobel():
    """FR II-2; Hobbit ch. 7; UT 'The Istari': Rhosgobel, 'the brown hay', Radagast's dwelling near the western eaves of Mirkwood: the russet thorn hedge its name tells of, ringed
    about a clearing; in it, built round the bole of a great living oak, a low house of timber under deep thatch with lesser round rooms grown on to it; his herb-beds, bee-skeps, a well, a byre, houses for birds on poles, and
    beasts and birds that are his friends all about. Little is told of it: the design is ours."""
    from northern_pieces import skep
    b = B(9803)
    rng = b.rng
    E = 130.0

    def raw(x, z):
        return 2.0 + 1.6 * fbm(x, z, 40, 3, 2.0) + 3.2 * (1 - smooth(14, 40, math.hypot(x, z + 10)))
    ground = faded(raw, -E, E, -E, E, 26)
    PATH = F.chaikin([(0, 20), (4, 40), (-3, 62), (0, 100)])

    def paint(x, z, y, n):
        v = 0.9 + 0.14 * fbm(x, z, 30, 3, 4.0)
        return GRASSP, mul((0.52, 0.64, 0.34), v)
    field(b, -E, E, -E, E, 34, 34, ground, paint, jitter=0.15)
    y = lambda x, z: ground(x, z) + LIFT                                      # noqa: E731
    WOOD, DOOR = (0.27, 0.17, 0.09), (0.12, 0.2, 0.07)
    LIT = (0.98, 0.86, 0.5)

    def round_house(x, z, r, h, roof, doors=(), n=14, wins=6, a0=0.3):
        g = y(x, z)
        for i in range(n):                                                    # upright logs, stone footing
            a, c = math.tau * i / n, math.tau * (i + 1) / n
            p, q = (x + r * math.sin(a), z + r * math.cos(a)), (x + r * math.sin(c), z + r * math.cos(c))
            b.face([(p[0], g - 4, p[1]), (q[0], g - 4, q[1]), (q[0], g + 1.4, q[1]), (p[0], g + 1.4, p[1])], PAINT, mul((0.3, 0.28, 0.25), 0.9 + 0.2 * (i % 2)), away=(x, g, z))
            b.face([(p[0], g + 1.4, p[1]), (q[0], g + 1.4, q[1]), (q[0], g + h, q[1]), (p[0], g + h, p[1])], PAINT, mul(WOOD, 0.85 + 0.3 * (i % 2)), away=(x, g, z))
            beam(b, (p[0], g + 1, p[1]), (p[0], g + h, p[1]), r * 0.045, PAINT, mul(WOOD, 0.7))
        for i in range(wins):
            a = a0 + math.tau * i / wins
            if any(abs(math.atan2(math.sin(a - d), math.cos(a - d))) < 0.42 for d in doors):
                continue
            f = Frame(x + r * 0.985 * math.sin(a), g, z + r * 0.985 * math.cos(a), a)
            K.pane(b, lambda s, v, o, f=f: f(s, v, o), 0, h * 0.42, 2.4, 2.6, "round", 0.35, LIT)
        for d in doors:
            f = Frame(x + r * 0.97 * math.sin(d), g, z + r * 0.97 * math.cos(d), d)
            obox(b, f, -2.7, 2.7, 0, h * 0.94, -0.5, 1.0, PAINT, mul(WOOD, 1.5))
            K.pane(b, lambda s, v, o, f=f: f(s, v, o + 1.0), 0, 0.4, 3.7, h * 0.78, "round", 0.2, DOOR)
            for s in (-1, 1):
                beam(b, f(s * 3.6, -1, 4.6), f(s * 3.3, h * 0.9, 4.4), 0.45, PAINT, WOOD)
            b.face([f(-5, h * 0.84, 5.6), f(5, h * 0.84, 5.6), f(3.6, h * 1.25, -0.5), f(-3.6, h * 1.25, -0.5)], THATCH, (0.7, 0.55, 0.32), d=(0, 1, 0))
        k = 16                                                                # the thatch, deep, sagging, its eaves cut and thick
        rings = [(r * 1.3, g + h * 0.82), (r * 1.32, g + h * 0.98), (r * 0.92, g + h + roof * 0.36), (r * 0.5, g + h + roof * 0.72), (r * 0.2, g + h + roof)]
        for (ra, ya), (rb, yb), sh in zip(rings[:-1], rings[1:], (0.7, 1.0, 0.92, 0.84)):
            for i in range(k):
                a, c = math.tau * i / k, math.tau * (i + 1) / k
                w, v = 1 + 0.03 * math.sin(i * 2.1), 1 + 0.03 * math.sin((i + 1) % k * 2.1)
                b.face([(x + ra * w * math.sin(a), ya, z + ra * w * math.cos(a)), (x + ra * v * math.sin(c), ya, z + ra * v * math.cos(c)), (x + rb * v * math.sin(c), yb, z + rb * v * math.cos(c)),
                        (x + rb * w * math.sin(a), yb, z + rb * w * math.cos(a))], THATCH, mul((0.66, 0.52, 0.31), sh * (0.92 + 0.14 * (i % 2))), away=(x, g + h * 0.7, z))
        for i in range(k):
            a, c = math.tau * i / k, math.tau * (i + 1) / k
            b.face([(x + r * 1.3 * math.sin(a), g + h * 0.82, z + r * 1.3 * math.cos(a)), (x + r * 1.3 * math.sin(c), g + h * 0.82, z + r * 1.3 * math.cos(c)), (x + r * math.sin(c), g + h * 0.9, z + r * math.cos(c)),
                    (x + r * math.sin(a), g + h * 0.9, z + r * math.cos(a))], PAINT, mul(WOOD, 0.5), d=(0, -1, 0))
        return g + h + roof
    # ---- the house about its oak
    HX, HZ = 0, -10
    round_house(HX, HZ, 19, 9.5, 17, doors=(0.0,), wins=9)
    round_house(-27, 0, 9.5, 7, 9, doors=(), n=10, wins=5, a0=-0.6)
    round_house(25, -20, 11, 7.5, 10, doors=(), n=11, wins=5, a0=0.5)
    g = y(HX, HZ)
    tube(b, [(HX, g + 18, HZ), (HX + 1, g + 30, HZ + 0.5), (HX - 1, g + 40, HZ)], 4.6, 3.0, PAINT, (0.2, 0.15, 0.1), n=8, tip=False)
    OAK = [(0.12, 0.2, 0.045), (0.15, 0.24, 0.05), (0.1, 0.17, 0.04), (0.24, 0.2, 0.04)]
    for k in range(9):
        a = math.tau * k / 9 + 0.2
        rr, h = rng.uniform(13, 20), rng.uniform(40, 50)
        q = (HX + rr * math.sin(a), g + h, HZ + rr * math.cos(a))
        beam(b, (HX, g + 32, HZ), (q[0], q[1] - 3, q[2]), 1.3, PAINT, (0.2, 0.15, 0.1))
        ico(b, q, rng.uniform(8, 11), PAINT, OAK[k % 4], squash=(1, 0.75, 1), jitter=0.2)
    for k in range(4):
        a = math.tau * k / 4 + 0.6
        ico(b, (HX + 7 * math.sin(a), g + 58, HZ + 7 * math.cos(a)), 9, PAINT, OAK[k % 3], squash=(1, 0.8, 1), jitter=0.2)
    f = Frame(HX - 14, g, HZ - 9, 0.3)                                        # the hearth's stone chimney
    obox(b, f, -2.4, 2.4, -2, 25, -2.4, 2.4, PAINT, (0.32, 0.3, 0.27))
    obox(b, f, -2.9, 2.9, 25, 26.2, -2.9, 2.9, PAINT, (0.4, 0.37, 0.33))
    # ---- the yard: path, well, beds of herbs, skeps, byre, bird-houses
    ribbon(b, PATH, 5.5, ground, PAINT, (0.36, 0.27, 0.16), step=6, lift=0.7)
    for (bx, bz, yaw) in ((22, 18, 0.2), (35, 12, 0.35), (24, 34, 0.1), (38, 29, 0.25)):
        fb = Frame(bx, y(bx, bz), bz, yaw)
        obox(b, fb, -5.4, 5.4, -1.5, 0.9, -5.6, 5.6, PAINT, (0.17, 0.1, 0.055))
        for i in range(4):
            for j in range(5):
                q = fb(-4 + i * 2.7, 1.3, -4.4 + j * 2.2)
                ico(b, tuple(q), rng.uniform(0.8, 1.2), PAINT, ((0.1, 0.24, 0.06), (0.2, 0.3, 0.07), (0.36, 0.16, 0.4), (0.5, 0.36, 0.04))[(i + (bx > 30)) % 4], squash=(1, 0.8, 1))
    for k in range(8):
        a = 2.1 + k * 0.17
        x, z = 44 * math.sin(a), 44 * math.cos(a)
        skep(b, x, y(x, z), z, s=1.5)
    wx, wz = -17, 26
    cyl(b, wx, wz, 3.2, y(wx, wz) - 2, y(wx, wz) + 2.6, 10, PAINT, (0.38, 0.35, 0.31))
    K.disc(b, wx, y(wx, wz) + 2.7, wz, 2.3, (0.02, 0.08, 0.12), n=10)
    for s in (-1, 1):
        beam(b, (wx + s * 3, y(wx, wz), wz), (wx + s * 3, y(wx, wz) + 7.4, wz), 0.35, PAINT, WOOD)
    cone(b, wx, wz, 4.6, y(wx, wz) + 7, y(wx, wz) + 10.4, 8, THATCH, (0.66, 0.52, 0.31))
    fb = Frame(-36, y(-36, 24), 24, 1.1)                                      # the byre, open in front
    for s in (-1, 1):
        for w in (-5, 5):
            beam(b, fb(s * 9, -1, w), fb(s * 9, 6 if w > 0 else 5, w), 0.5, PAINT, WOOD)
    obox(b, fb, -9, 9, 0, 5.4, -5.3, -4.7, PAINT, WOOD)
    for s in (-1, 1):
        b.face([fb(-10.4, 5, s * 6.6), fb(10.4, 5, s * 6.6), fb(9.6, 10.6, 0), fb(-9.6, 10.6, 0)], THATCH, mul((0.66, 0.52, 0.31), 1.0 if s > 0 else 0.85), d=(0, 1, 0))
        b.face([fb(s * 9, 5, -5.4), fb(s * 9, 5, 5.4), fb(s * 9, 10.2, 0)], PAINT, WOOD, d=tuple(fb(s, 0, 0) - fb(0, 0, 0)))
    for (x, z, h) in ((-8, 44, 13), (14, 52, 11), (-46, -6, 12), (44, -4, 14), (-30, -34, 12), (30, -44, 13)):    # houses for the birds
        yy = y(x, z)
        beam(b, (x, yy - 1, z), (x, yy + h, z), 0.45, PAINT, WOOD)
        obox(b, Frame(x, yy + h, z, x), -1.6, 1.6, 0, 2.6, -1.6, 1.6, PAINT, (0.42, 0.28, 0.14), bottom=True)
        cone(b, x, z, 2.7, yy + h + 2.6, yy + h + 5.2, 4, THATCH, (0.66, 0.52, 0.31))
    birds = [(HX + 9 * math.sin(k * 1.3), g + 17 + (k % 3), HZ + 9 * math.cos(k * 1.3)) for k in range(7)] + [(rng.uniform(-14, 14), y(0, 34) + 0.9, rng.uniform(26, 50)) for _ in range(9)]
    for q in birds:
        ico(b, q, 0.95, PAINT, rng.choice([(0.05, 0.045, 0.04), (0.2, 0.13, 0.07), (0.3, 0.28, 0.24)]), squash=(1.5, 0.85, 0.8))
    for (x, z, yaw) in ((-26, 48, 0.8), (-19, 53, 2.2), (47, 14, 4.0)):       # deer in the clearing
        fd = Frame(x, y(x, z), z, yaw)
        c = (0.3, 0.17, 0.07)
        obox(b, fd, -1.0, 1.0, 3.0, 5.0, -2.6, 2.4, PAINT, c, bottom=True)
        for s in (-1, 1):
            for w in (-2.2, 2.0):
                beam(b, fd(s * 0.7, -0.4, w), fd(s * 0.7, 3.2, w), 0.26, PAINT, mul(c, 0.8))
        beam(b, fd(0, 4.6, 2.2), fd(0, 7.2, 3.6), 0.55, PAINT, c)
        obox(b, fd, -0.55, 0.55, 6.8, 7.9, 3.0, 5.0, PAINT, mul(c, 1.1), bottom=True)
    # ---- the russet hedge, thick and tangled, a gate where the path goes through
    m = 74
    for k in range(m):
        a = math.tau * k / m
        if abs(math.atan2(math.sin(a), math.cos(a))) < 0.085:
            continue
        for q in range(2):
            r = 66 + rng.uniform(-2.2, 2.2) + 3.4 * q
            x, z = r * math.sin(a + 0.04 * q), r * math.cos(a + 0.04 * q)
            ico(b, (x, y(x, z) + rng.uniform(2.6, 4.2), z), rng.uniform(4.2, 5.8), PAINT, rng.choice([(0.3, 0.11, 0.035), (0.24, 0.085, 0.03), (0.36, 0.15, 0.04), (0.2, 0.1, 0.035)]), squash=(1, 0.95, 1), jitter=0.24)
    for s in (-1, 1):
        x, z = s * 5.4, 67
        beam(b, (x, y(x, z) - 2, z), (x, y(x, z) + 9.4, z), 0.9, PAINT, mul(WOOD, 1.2))
    beam(b, (-7.4, y(0, 67) + 9, 67), (7.4, y(0, 67) + 9, 67), 0.8, PAINT, mul(WOOD, 1.2))
    for _ in range(150):                                                      # the wood's eaves about it
        x, z = rng.uniform(-E + 8, E - 8), rng.uniform(-E + 8, E - 8)
        if math.hypot(x, z) < 82 or abs(x) < 9 and z > 0:
            continue
        tree(b, x, y(x, z), z, rng.uniform(22, 34), rng.uniform(7, 10), rng.choice([(0.07, 0.15, 0.05), (0.09, 0.18, 0.055), (0.06, 0.13, 0.06), (0.24, 0.17, 0.035)]),
             kind=rng.choice(["round", "round", "tall", "cone"]))
    b.ao = {"reach": 12}
    return b, (260, 260), 68


def stone_trolls():
    """The Hobbit ch. 2 'Roast Mutton', FR I-12 'Flight to the Ford': Bert, Tom and William about their fire of beech-logs, turned to stone at dawn in the midst of their quarrel:
    one stooping over the spit, one with his fists up, one sitting on a log, 'an old bird's nest behind his ear'; moss and lichen on them, the ring of the old fire black in the grass;
    a clearing with great beeches about it, their cave with its door of stone ajar. Drawn some ten times life."""
    b = B(9804)
    rng = b.rng
    GREY = (0.33, 0.325, 0.3)
    MOSS_ = [(0.11, 0.16, 0.04), (0.2, 0.21, 0.07), (0.3, 0.29, 0.14)]

    def troll(x, z, yaw, s, pose):
        f0 = Frame(x, 0, z, yaw)
        f = lambda u, v, w: Vector(f0(u * s, v * s, w * s))                  # noqa: E731
        c = lambda: mul(GREY, rng.uniform(0.84, 1.14))                       # noqa: E731
        lump = lambda p, r, sq=(1, 1, 1), j=0.12: ico(b, f(*p), r * s, ROCK, c(), squash=sq, sub=1, jitter=j)          # noqa: E731
        sit, bend = pose == "sit", 0.0 if pose == "argue" else 1.0
        hip = 5.0 if sit else 8.2
        cy, cz = hip + 5.2, 1.2 + 1.8 * bend
        for q in (-1, 1):                                                    # legs like boles, great flat feet
            knee = (q * 3.6, 5.4, 5.6) if sit else (q * 3.3, 4.4, 1.4)
            foot = (q * 3.8, 0.8, 6.4) if sit else (q * 3.5, 0.8, 0.4)
            tube(b, [f(q * 2.5, hip, 0), f(*knee)], 2.3 * s, 1.9 * s, ROCK, c(), n=7, tip=False)
            tube(b, [f(*knee), f(*foot)], 1.8 * s, 1.6 * s, ROCK, c(), n=7, tip=False)
            lump(knee, 2.0)
            lump((foot[0], 0.7, foot[2] + 1.3), 2.1, (1.05, 0.5, 1.5))
            for t in (-1, 0, 1):
                lump((foot[0] + t * 1.1, 0.6, foot[2] + 3.9), 0.7, j=0.1)
        lump((0, hip + 1.6, 0.6), 5.0, (1.1, 0.85, 1.0))                     # haunches, belly, chest, a hunched back
        lump((0, cy, cz), 5.0, (1.08, 0.95, 0.98))
        lump((0, cy + 3.8, cz - 0.4), 4.7, (1.22, 0.82, 0.86))
        lump((0, cy + 5.2, cz - 1.8), 3.7, (1.35, 0.72, 0.8))
        hx, hy, hz = 0.0, cy + 7.6, cz + 2.3 + 0.8 * bend                    # the head: heavy brow, great nose, underjaw, ears
        lump((hx, hy, hz), 2.7, (0.95, 1.05, 1.0))
        lump((hx, hy - 1.5, hz + 1.1), 2.0, (1.05, 0.62, 0.95))
        lump((hx, hy + 0.9, hz + 2.0), 1.7, (1.35, 0.4, 0.7))
        lump((hx, hy - 0.2, hz + 3.1), 1.0, (0.85, 1.25, 1.1))
        for q in (-1, 1):
            lump((q * 2.7, hy + 0.2, hz - 0.2), 1.0, (0.45, 1.2, 0.8))
            ico(b, f(q * 1.05, hy + 0.35, hz + 2.45), 0.42 * s, PAINT, (0.04, 0.04, 0.035), jitter=0)
        for q in (-1, 1):                                                    # long arms, hands like shovels
            sh = (q * 5.0, cy + 4.6, cz - 0.4)
            if pose == "argue":
                el, ha = (q * 8.4, cy + 4.0, cz + 2.6), (q * 6.6, cy + 9.4 + q, cz + 5.4)
            elif pose == "stoop":
                el, ha = (q * 6.4, cy - 0.2, cz + 4.2), (q * 3.2, cy - 1.8, cz + 9.0)
            else:
                el, ha = (q * 6.6, cy - 0.6, cz + 2.4), ((2.4, cy + 1.2, cz + 7.6) if q > 0 else (-4.2, 6.4, 7.0))
            tube(b, [f(*sh), f(*el)], 1.75 * s, 1.4 * s, ROCK, c(), n=7, tip=False)
            tube(b, [f(*el), f(*ha)], 1.4 * s, 1.15 * s, ROCK, c(), n=7, tip=False)
            lump(sh, 2.2)
            lump(el, 1.5)
            lump(ha, 1.7, (1, 1.05, 1))
            for t in (-1, 0, 1):
                lump((ha[0] + t * 0.8, ha[1] - 0.2, ha[2] + 1.5), 0.55, j=0.1)
        for _ in range(16):                                                  # moss on whatever faces the rain
            a, k = rng.uniform(0, math.tau), rng.uniform(0, 1)
            ico(b, f(4.6 * k * math.sin(a), cy + 7.6 - 1.7 * k, cz - 1.4 + 3.2 * k * math.cos(a)), rng.uniform(0.7, 1.4) * s, PAINT, rng.choice(MOSS_), squash=(1.3, 0.4, 1.3), jitter=0.25)
        return f(hx, hy, hz), f
    s = 3.5
    K.disc(b, 0, 0.9, 0, 30, (0.05, 0.042, 0.035), n=18)
    K.disc(b, 0, 1.1, 0, 15, (0.025, 0.022, 0.02), n=14)
    troll(-44, -10, 1.35, s, "stoop")
    troll(34, -30, -0.85, s, "argue")
    head, f = troll(16, 46, 2.85, s * 0.98, "sit")
    n0 = f(-3.0, 0, 0)
    nest = (head.x + (n0.x - 16) * 0.95, head.y + 2.4 * s, head.z)           # the bird's nest behind his ear
    for k in range(12):
        a = math.tau * k / 12
        beam(b, (nest[0] + 3.6 * math.cos(a), nest[1] + rng.uniform(-0.5, 0.8), nest[2] + 3.6 * math.sin(a)), (nest[0] + 3.6 * math.cos(a + 0.9), nest[1] + rng.uniform(-0.5, 0.8), nest[2] + 3.6 * math.sin(a + 0.9)), 0.6, PAINT, (0.2, 0.13, 0.06))
    beam(b, (4, 5, 62), (30, 5, 58), 5.0, PAINT, (0.15, 0.12, 0.09))         # the log he sits on
    for k in range(8):                                                       # charred beech-logs, the spits over them
        a = math.tau * k / 8 + 0.2
        beam(b, (13 * math.cos(a), 2.0, 13 * math.sin(a)), (2 * math.cos(a), 5.5, 2 * math.sin(a)), 1.9, PAINT, mul((0.09, 0.07, 0.055), rng.uniform(0.7, 1.6)))
    for q in (-1, 1):
        for d in (-1, 1):
            beam(b, (q * 21, 0, 4 * d), (q * 19, 20, -d), 1.1, PAINT, (0.17, 0.11, 0.065))
    beam(b, (-26, 17.6, 0), (26, 17.6, 0), 0.9, PAINT, (0.13, 0.13, 0.13))
    for x in (-8, 7):
        ico(b, (x, 17.6, 0), 4.6, PAINT, (0.24, 0.12, 0.055), squash=(1.5, 0.95, 0.95), jitter=0.14)
    for x, z in ((-20, 44), (-28, 34)):                                      # their barrel and a mug as big as a bucket
        cyl(b, x, z, 6.2 if x < -24 else 3, 0, 12 if x < -24 else 5.5, 9, PAINT, (0.21, 0.13, 0.065))
    # the cave in its mound, the stone door ajar
    cx, cz = 62.0, -118.0
    for k in range(13):
        a = math.pi * k / 12
        ico(b, (cx + 25 * math.cos(a), 3 + 21 * math.sin(a), cz - rng.uniform(0, 8)), rng.uniform(9, 13), ROCK, mul((0.36, 0.35, 0.32), rng.uniform(0.8, 1.12)), squash=(1, 0.9, 1.2), jitter=0.2)
    ico(b, (cx, 6, cz - 24), 36, PAINT, (0.25, 0.28, 0.045), squash=(1.2, 0.75, 0.9), sub=1, jitter=0.1)
    b.face([(cx - 11, -1, cz + 4), (cx + 11, -1, cz + 4), (cx + 10, 17, cz + 4), (cx, 22, cz + 4), (cx - 10, 17, cz + 4)], PAINT, (0.012, 0.011, 0.01), d=(0, 0, 1))
    obox(b, Frame(cx + 17, 0, cz + 11, -0.8), -10, 10, -1, 20, -1.8, 1.8, ROCK, (0.4, 0.385, 0.35))
    from waters import broadleaf
    for k in range(30):
        a = math.tau * k / 30 + rng.uniform(-0.09, 0.09)
        r = rng.uniform(112, 168)
        x, z = r * math.cos(a), r * math.sin(a)
        if math.hypot(x - cx, z - cz) < 48 or abs(a - math.pi / 2) < 0.22:
            continue
        broadleaf(b, x, 0, z, rng.uniform(34, 50), mul(rng.choice([(0.06, 0.15, 0.04), (0.08, 0.17, 0.045), (0.3, 0.27, 0.04), (0.36, 0.2, 0.035)]), rng.uniform(0.85, 1.15)), spread=0.24, bole=(0.24, 0.23, 0.2), lobes=4)
    b.ao = {"reach": 9}
    return b, (360, 360), 78


def last_bridge():
    """FR I-12 'Flight to the Ford': the Road runs down to the Mitheithel, the Hoarwell, and crosses it by the Last Bridge, a bridge of three great arches, old and grey, where
    Strider found the elf-stone lying in the mud; rocks and pines at the water's edge. The river runs along +Z, the road along X; land, road and water are the map's."""
    b = B(9805)
    rng = b.rng
    SC, ROAD = (0.46, 0.44, 0.39), (0.27, 0.225, 0.155)
    F._arched_bridge(b, -78, 78, 22.0, 3.0, (-27, 27), 22, STONE, SC, road=ROAD)
    for s in (-1, 1):
        F._bridge_ramp(b, s * 78, s, 22.0, 0.6, 52, 22, STONE, mul(SC, 0.95), ROAD)
        for q in (-1, 1):                                                    # a worn waystone either side of the road, and rough pillars at the crown
            obox(b, Frame(s * 138, 0, q * 14, 0.2), -1.8, 1.8, -2, 9, -1.6, 1.6, STONE, mul(SC, 1.1))
    b.face([(74, 22.35, 3), (76, 22.35, 3), (75.4, 22.35, 4.6), (74.2, 22.35, 4.4)], PAINT, (0.03, 0.7, 0.4), d=(0, 1, 0))
    for _ in range(70):
        s, z = rng.choice((-1, 1)), rng.uniform(-150, 150)
        if abs(z) < 15:
            continue
        ico(b, (s * rng.uniform(34, 58), 1.6, z), rng.uniform(3, 8), ROCK, mul((0.36, 0.35, 0.32), rng.uniform(0.75, 1.15)), squash=(1, 0.75, 1.1), jitter=0.24)
    from waters import fir
    for _ in range(64):
        s, z = rng.choice((-1, 1)), rng.uniform(-150, 150)
        x = s * rng.uniform(58, 160)
        if abs(z) < 24 or fbm(x, z, 60, 2, 3.0) < -0.05:
            continue
        if rng.random() < 0.7:
            fir(b, x, 0, z, rng.uniform(22, 36))
        else:
            tree(b, x, 0, z, rng.uniform(20, 30), rng.uniform(7, 9.5), rng.choice(F.GREENS))
    b.ao = {"reach": 9}
    return b, (340, 340), 36


def barrow_downs():
    """FR I-7, I-8 'Fog on the Barrow-downs': green barrows on the crown of the downs (the downs are the map's), the greater ringed with standing stones 'like jagged teeth'; the great
    barrow's low door between its slabs, a pale light within; a single stone like a pointing finger;
    northward two great stones 'like the pillars of a headless door'. Drawn ~1.6x."""
    from waters import knoll
    b = B(9806)
    rng = b.rng
    GREY = (0.4, 0.395, 0.36)
    TURF_ = [(0.285, 0.325, 0.04), (0.31, 0.352, 0.045), (0.265, 0.302, 0.038)]

    def stone(x, y, z, h, w, lean=0.0):
        """A rough slab stood on end: tapering, chipped at the top, leaning a little."""
        a, c = rng.uniform(0, math.pi), mul(GREY, rng.uniform(0.8, 1.12))
        ux, uz, d = math.cos(a), math.sin(a), rng.uniform(0.42, 0.6)
        lx, lz = rng.uniform(-1, 1) * (0.05 + lean) * h, rng.uniform(-1, 1) * (0.05 + lean) * h
        rings = []
        for t, k in ((-0.15, 1.0), (0.45, 0.94), (0.86, 0.72), (1.0, 0.36)):
            ring = []
            for j in range(6):
                q = math.tau * j / 6
                u, v = math.cos(q) * w * k * rng.uniform(0.9, 1.1), math.sin(q) * w * d * k * rng.uniform(0.9, 1.1)
                ring.append(Vector((x + lx * t + u * ux - v * uz, y + h * t + rng.uniform(-0.02, 0.02) * h, z + lz * t + u * uz + v * ux)))
            rings.append(ring)
        for r0, r1, t in zip(rings[:-1], rings[1:], (0, 1, 2)):
            m = sum(r0 + r1, Vector()) / 12
            for j in range(6):
                b.face([r0[j], r0[(j + 1) % 6], r1[(j + 1) % 6], r1[j]], ROCK, mul(c, rng.uniform(0.88, 1.08) * (0.86 if t == 0 else 1)), away=m)
        b.face(rings[-1], ROCK, mul(c, 1.12), d=(0, 1, 0))
        ico(b, (x + lx * 0.9, y + h * 0.93, z + lz * 0.9), w * 0.5, PAINT, (0.33, 0.31, 0.14), squash=(1, 0.3, 0.7), jitter=0.3)

    MOUNDS = [(0, 0, 64, 34, 18), (-150, 84, 36, 19, 12), (140, -78, 40, 21, 13), (-98, -120, 30, 15, 9), (166, 130, 30, 15, 0), (-196, -26, 26, 12, 0), (52, 172, 26, 12, 7),
              (-64, 178, 20, 9, 0), (62, -172, 24, 11, 0), (224, 22, 22, 10, 0), (-214, 150, 20, 9, 0), (-20, -214, 20, 9, 0), (196, -170, 20, 9, 0), (-190, -140, 22, 10, 0)]
    for i, (mx, mz, r, h, ring) in enumerate(MOUNDS):
        ht = knoll(b, mx, mz, lambda a, r=r, i=i: r * (1 + 0.05 * math.sin(2 * a + i)), lambda t, a, h=h: h * max(0.0, 1 - t * t) ** 0.75 + 0.4, base=-7, na=36, nr=8, turf=TURF_[i % 3], steep=0.2, seed=i + 2.0, grit=0.05)
        for k in range(ring):
            a = math.tau * (k + 0.5) / ring + rng.uniform(-0.06, 0.06)
            if i == 0 and abs(math.sin(a) - 1) < 0.03:
                continue
            q = r * 1.16
            tall = rng.random() > 0.12
            if tall:
                stone(mx + q * math.cos(a), 0, mz + q * math.sin(a), rng.uniform(20, 32) * (r / 64) ** 0.35, rng.uniform(5.2, 7.2) * (r / 64) ** 0.35)
            else:                                                            # one fallen
                obox(b, Frame(mx + q * 1.06 * math.cos(a), 0, mz + q * 1.06 * math.sin(a), a), -4, 4, -1, 4, -11, 11, ROCK, mul(GREY, 0.9))
        if ring and i:                                                       # a single stone on the crown, some
            stone(mx, ht(mx, mz) - 1, mz, 15, 4)
    # the great barrow's door, facing +Z: a passage of slabs thrust into the mound, the dark within, a pale green gleam
    f = Frame(0, 0, 52, 0)
    for u in (-9.5, 9.5):
        obox(b, f, u - 2.6, u + 2.6, -3, 19, -10, 9, ROCK, mul(GREY, 0.92))
        obox(b, f, u * 1.75 - 2.2, u * 1.75 + 2.2, -3, 13, -14, 4, ROCK, mul(GREY, 0.82))
    obox(b, f, -14.5, 14.5, 19, 24.5, -14, 10.5, ROCK, mul(GREY, 1.1))
    obox(b, f, -7, 7, -2, 19, -6, 0, PAINT, (0.01, 0.012, 0.013))
    b.face([f(-2.6, 0.5, 0.15), f(2.6, 0.5, 0.15), f(1.7, 10, 0.15), f(-1.7, 10, 0.15)], GLOW, (0.16, 0.5, 0.34), d=(0, 0, 1))
    stone(178, 9, 126, 66, 9.5)                                              # the finger, on its barrow
    for u in (-13, 13):                                                      # the headless door
        stone(-46 + u, 0, -262, 58, 9.5, 0.02)
    for _ in range(26):
        x, z = rng.uniform(-240, 240), rng.uniform(-230, 230)
        if any(math.hypot(x - mx, z - mz) < r * 1.4 for mx, mz, r, _, _ in MOUNDS):
            continue
        if rng.random() < 0.5:
            stone(x, 0, z, rng.uniform(7, 14), rng.uniform(3, 5), 0.12)
        else:                                                                # thorn and gorse
            for _k in range(3):
                ico(b, (x + rng.uniform(-6, 6), 1.8, z + rng.uniform(-6, 6)), rng.uniform(3, 5), PAINT, rng.choice([(0.12, 0.17, 0.04), (0.17, 0.2, 0.05), (0.42, 0.34, 0.04)]), squash=(1.2, 0.7, 1.2), jitter=0.2)
    b.ao = {"reach": 10}
    return b, (560, 560), 96


def old_man_willow():
    """FR I-6 'The Old Forest': the Withywindle winding slow and brown between ancient willows, and Old Man Willow himself, 'enormous', his branches 'going up like reaching arms with many
    long-fingered hands', his 'knotted and twisted trunk gaping in wide fissures', his roots in the water.
    Drawn many times life, above the Forest's own trees."""
    b = B(9807)
    rng = b.rng
    BARK = (0.2, 0.175, 0.135)
    GREENS_ = [(0.15, 0.165, 0.05), (0.18, 0.2, 0.065), (0.215, 0.235, 0.08), (0.125, 0.14, 0.045)]                 # (hoary: red near green, so leaf() leaves them be)
    sx = lambda z: -46 + 30 * math.sin(z / 70.0 + 0.4)                       # noqa: E731
    pts = [(sx(z), z) for z in range(-138, 139, 12)]
    for (ax, az), (bx, bz) in zip(pts[:-1], pts[1:]):                        # the river: slow, brown, leaves upon it
        b.face([(ax - 10, 1.0, az), (ax + 10, 1.0, az), (bx + 10, 1.0, bz), (bx - 10, 1.0, bz)], PAINT, mul((0.075, 0.055, 0.028), rng.uniform(0.9, 1.12)), d=(0, 1, 0))
        for q in (-1, 1):
            for _ in range(3):
                ico(b, (ax + q * rng.uniform(10, 14), 0.8, az + rng.uniform(-6, 6)), rng.uniform(2, 4), PAINT, rng.choice([(0.16, 0.19, 0.045), (0.2, 0.22, 0.05)]), squash=(1.3, 0.6, 1.3), jitter=0.2)
        for _ in range(3):
            ico(b, (ax + rng.uniform(-7, 7), 1.2, az + rng.uniform(-6, 6)), 0.9, PAINT, (0.5, 0.42, 0.07), squash=(1.5, 0.2, 1), jitter=0)

    def willow(x, z, s, great):
        """A willow s times the great one: a bole of twisted strands, arms, hanging hands of leaves."""
        P = lambda u, v, w: Vector((x + u * s, v * s, z + w * s))            # noqa: E731
        n = 9 if great else 4
        lean = (6, 0, 3)
        for k in range(n):                                                   # the strands wind up about each other from root to fork
            a0 = math.tau * k / n
            path = []
            for t in (0, 0.2, 0.45, 0.72, 1.0):
                a, r = a0 + 1.1 * t, 25 * (1 - t) ** 2.2 + 13.5 + 2 * t
                path.append(P(r * math.cos(a) + lean[0] * t, -3 + 62 * t, r * math.sin(a) + lean[2] * t))
            for (p, q), (r0, r1) in zip(zip(path[:-1], path[1:]), ((11, 9), (9, 8), (8, 7.6), (7.6, 7))):
                tube(b, [p, q], r0 * s, r1 * s, PAINT, mul(BARK, rng.uniform(0.72, 1.18)), n=6, tip=False)
            if great:                                                        # burrs, and a root out from each
                ico(b, path[2] + Vector((math.cos(a0 + 0.5), 0, math.sin(a0 + 0.5))) * 6, rng.uniform(4, 6.5), PAINT, mul(BARK, 0.85), jitter=0.3)
            a = a0 + rng.uniform(-0.15, 0.15)
            o = [P(q * math.cos(a + d), h, q * math.sin(a + d)) for q, h, d in ((30, 6, 0), (46, 4, 0.1), (62, -1.5, 0.24))]
            tube(b, [path[0] + Vector((0, 5 * s, 0)), o[0], o[1], o[2]], 8.5 * s, 2.2 * s, PAINT, mul(BARK, rng.uniform(0.75, 1.0)), n=6)
        top = P(lean[0], 58, lean[2])
        ico(b, top, 17 * s, PAINT, mul(BARK, 0.95), squash=(1.05, 0.7, 1.05), jitter=0.2)
        def hand(p, R, L):
            """A shock of leaves at an arm's end, long thin fingers falling from it."""
            ico(b, p, R, PAINT, mul(rng.choice(GREENS_), 1.12), squash=(1, 0.5, 1), sub=1, jitter=0.2)
            m = max(6, int(R / s * 0.62))
            for j in range(m):
                t = math.tau * j / m + rng.uniform(-0.25, 0.25)
                o = Vector((math.cos(t), 0, math.sin(t)))
                e, l = p + o * R * rng.uniform(0.55, 0.92), L * rng.uniform(0.6, 1.1)
                tube(b, [e + Vector((0, R * 0.15, 0)), e + o * R * 0.28 - Vector((0, l * 0.4, 0)), e + o * R * 0.2 - Vector((0, l, 0))], R * 0.17, R * 0.03, PAINT, mul(rng.choice(GREENS_), rng.uniform(0.85, 1.12)), n=4)
        arms = 9 if great else 5
        for k in range(arms):
            a = math.tau * (k + 0.5) / arms + 1.15 + rng.uniform(-0.12, 0.12)          # (none straight over the great fissure)
            tall = k % 3 == 1
            out, hi = (rng.uniform(26, 38), rng.uniform(128, 142)) if tall else (rng.uniform(54, 74), rng.uniform(98, 116))
            p1 = P(lean[0] + out * 0.45 * math.cos(a - 0.3), 78, lean[2] + out * 0.45 * math.sin(a - 0.3))
            p2 = P(lean[0] + out * 0.72 * math.cos(a), hi * 0.86, lean[2] + out * 0.72 * math.sin(a))
            p3 = P(lean[0] + out * math.cos(a + 0.12), hi, lean[2] + out * math.sin(a + 0.12))
            tube(b, [top, p1, p2, p3], 8.5 * s, 2.6 * s, PAINT, mul(BARK, rng.uniform(0.85, 1.1)), n=6)
            hand(p3, rng.uniform(17, 21) * s, 46 * s)
            for q in (-1, 1):                                                # two lesser hands on their own twigs
                e = p2 + Vector((math.cos(a + q * 0.9) * 24, rng.uniform(2, 16), math.sin(a + q * 0.9) * 24)) * s
                tube(b, [p2, e], 3.4 * s, 1.6 * s, PAINT, BARK, n=5)
                hand(e, rng.uniform(12, 15) * s, 36 * s)
    tx, tz = 22.0, 8.0
    willow(tx, tz, 1.0, True)
    for a, h0, h1, w in ((1.15, 5, 44, 4.6), (2.35, 8, 38, 3.8), (0.35, 12, 46, 3.2)):                       # the fissures
        r = 32
        c, s_ = math.cos(a), math.sin(a)
        q = [(tx + (r - 0.2 * (h - 5)) * c + u * s_ + 0.1 * h, h, tz + (r - 0.2 * (h - 5)) * s_ - u * c + 0.05 * h) for h, u in ((h0, -w), (h0, w), ((h0 + h1) / 2, w * 0.8), (h1, 0), ((h0 + h1) / 2, -w * 0.9))]
        b.face(q, PAINT, (0.012, 0.009, 0.007), d=(c, 0.1, s_))
    for x, z, s in ((-92, -72, 0.42), (-98, 40, 0.5), (12, -112, 0.46), (-12, 108, 0.42), (104, -58, 0.4), (98, 70, 0.44), (-84, 112, 0.34)):
        willow(x, z, s, False)
    b.ao = {"reach": 12}
    return b, (270, 270), 142


def greenfields():
    """The Hobbit ch. 1: the Battle of Green Fields in the Northfarthing: the Bullroarer, 'so huge (for a hobbit) that he could ride a horse', charges the ranks of the goblins of Mount Gram
    and knocks King Golfimbul's head 'clean off with a wooden club'; it sails a hundred yards through the air and goes down a rabbit-hole. The Shire's bowmen follow. Several times life."""
    from vales import horse
    b = B(9808)
    rng = b.rng

    def body(x, z, s, yaw, coat, skin, goblin=False):
        f = Frame(x, 0, z, yaw)
        P = lambda u, v, w: Vector(f(u * s, v * s, w * s))                   # noqa: E731
        for q in (-1, 1):
            beam(b, P(q * 0.9, -0.5, 0), P(q * 0.7, 3.4, 0), 1.1 * s, PAINT, mul(coat, 0.6))
            beam(b, P(q * 1.5, 6.2, 0), P(q * 2.0, 4.6 if q < 0 else 7.0, 2.4), 0.8 * s, PAINT, mul(coat, 0.9))
        ico(b, P(0, 4.9, 0), 1.9 * s, PAINT, coat, squash=(1, 1.15, 0.8), jitter=0.05)
        ico(b, P(0, 7.8, 0.2), 1.25 * s, PAINT, skin, jitter=0.05)
        if goblin:
            for q in (-1, 1):
                b.face([P(q * 1.0, 7.7, 0), P(q * 2.7, 8.6, -0.4), P(q * 1.0, 8.5, 0)], PAINT, skin, d=Vector(f(0, 0, 1)) - Vector(f(0, 0, 0)))
                b.face([P(q * 1.0, 7.7, 0), P(q * 2.7, 8.6, -0.4), P(q * 1.0, 8.5, 0)], PAINT, skin, d=Vector(f(0, 0, -1)) - Vector(f(0, 0, 0)))
            beam(b, P(2.0, 2, 2.4), P(2.0, 13, 2.8), 0.4 * s, PAINT, (0.14, 0.1, 0.06))
            ico(b, P(2.0, 13.4, 2.8), 0.8 * s, PAINT, (0.24, 0.24, 0.25), squash=(0.5, 1.7, 0.5), jitter=0)
        else:
            ico(b, P(0, 8.5, -0.1), 1.3 * s, PAINT, rng.choice([(0.16, 0.09, 0.04), (0.24, 0.14, 0.05), (0.1, 0.06, 0.035)]), squash=(1, 0.65, 1), jitter=0.15)
            beam(b, P(2.0, 4.6, 2.4), P(2.0, 9.6, 2.6), 0.35 * s, PAINT, (0.24, 0.15, 0.07))
    SKIN, GOB = (0.62, 0.4, 0.27), (0.3, 0.325, 0.16)
    for r in range(4):                                                       # the goblins, their front breaking
        for k in range(9):
            if r == 0 and k == 4:
                continue
            body((k - 4) * 13 + rng.uniform(-3, 3), 34 + r * 14 + rng.uniform(-3, 3), rng.uniform(1.35, 1.7), math.pi + rng.uniform(-0.35, 0.35), rng.choice([(0.2, 0.15, 0.11), (0.24, 0.09, 0.06), (0.15, 0.15, 0.155)]), mul(GOB, rng.uniform(0.8, 1.2)), True)
    for q in (-1, 1):                                                        # their banners: black, a pale hill
        beam(b, (q * 34, 0, 66), (q * 34, 42, 66), 1.0, PAINT, (0.12, 0.09, 0.06))
        for d in (-1, 1):
            b.face([(q * 34, 41, 66), (q * 34 + 15, 39, 66), (q * 34 + 15, 27, 66), (q * 34, 26, 66)], PAINT, (0.05, 0.045, 0.05), d=(0, 0, d))
            b.face([(q * 34 + 3, 29, 66 + d * 0.3), (q * 34 + 12, 29.5, 66 + d * 0.3), (q * 34 + 8, 36.5, 66 + d * 0.3)], PAINT, (0.42, 0.4, 0.36), d=(0, 0, d))
    for r in range(4):                                                       # the hobbits running up behind
        for k in range(10):
            body((k - 4.5) * 12 + rng.uniform(-3.5, 3.5), -52 - r * 13 + rng.uniform(-3.5, 3.5), rng.uniform(1.15, 1.4), rng.uniform(-0.25, 0.25), rng.choice([(0.07, 0.2, 0.05), (0.42, 0.27, 0.06), (0.2, 0.11, 0.05), (0.32, 0.07, 0.045), (0.08, 0.13, 0.27)]), SKIN)
    K = 4.6                                                                  # the Bullroarer, twice as tall as anybody
    horse(b, 0, 0, -4, 0.0, 16.5, (0.23, 0.12, 0.055))
    P = lambda u, v, w: Vector((u * K, v * K, -4 + w * K))                   # noqa: E731
    y0 = 6.0
    ico(b, P(0, y0 + 2.0, -0.2), 1.75 * K, PAINT, (0.42, 0.29, 0.05), squash=(1, 1.15, 0.85), jitter=0.04)
    for q in (-1, 1):
        beam(b, P(q * 0.9, y0 + 0.6, 0), P(q * 1.7, y0 - 2.2, 0.8), 1.0 * K, PAINT, (0.08, 0.19, 0.06))
    ico(b, P(0, y0 + 4.7, 0), 1.2 * K, PAINT, SKIN, sub=1, jitter=0.03)
    ico(b, P(0, y0 + 5.4, -0.25), 1.28 * K, PAINT, (0.22, 0.12, 0.045), squash=(1, 0.65, 1), jitter=0.15)
    tube(b, [P(1.4, y0 + 2.9, 0), P(2.7, y0 + 3.9, 0.7), P(3.0, y0 + 5.8, 1.6)], 0.5 * K, 0.36 * K, PAINT, (0.42, 0.29, 0.05), n=6, tip=False)
    beam(b, P(-1.4, y0 + 2.7, 0), P(-0.6, y0 + 1.3, 2.0), 0.7 * K, PAINT, (0.42, 0.29, 0.05))
    tube(b, [P(3.0, y0 + 4.9, 1.2), P(3.3, y0 + 7.4, 2.6), P(3.5, y0 + 9.0, 3.5)], 0.28 * K, 0.85 * K, PAINT, (0.25, 0.145, 0.06), n=7, tip=False)
    ico(b, P(3.5, y0 + 9.1, 3.55), 0.95 * K, PAINT, (0.22, 0.125, 0.05), jitter=0.2)
    f = Frame(0, 0, 33, math.pi)                                             # Golfimbul, crowned no longer: his body, his head in flight, the way it went
    for q in (-1, 1):
        beam(b, f(q * 2.4, 0, 0), f(q * 2, 8, 0), 3, PAINT, (0.08, 0.06, 0.05))
        beam(b, f(q * 4.2, 16, 0), f(q * 8, 20, 1), 2.4, PAINT, (0.24, 0.05, 0.04))
    ico(b, f(0, 13, 0), 5.2, PAINT, (0.24, 0.05, 0.04), squash=(1, 1.2, 0.8), jitter=0.05)
    A, Z = Vector((8, 24, 36)), Vector((118, 6, 58))
    arc = lambda t: A.lerp(Z, t) + Vector((0, 150 * t * (1 - t), 0))         # noqa: E731
    for k in range(1, 15):
        ico(b, arc(k / 24), 1.0 + 0.03 * k, PAINT, (0.7, 0.66, 0.55), jitter=0)
    h = arc(0.68)
    ico(b, h, 6.2, PAINT, GOB, sub=1, jitter=0.06)
    for q in (-1, 1):
        cone(b, h.x + q * 5.6, h.z, 2.0, h.y + 1, h.y + 9, 4, PAINT, GOB)
        ico(b, (h.x + q * 2.2, h.y + 1.5, h.z + 5.2), 1.1, PAINT, (0.6, 0.5, 0.06), jitter=0)
    for k in range(6):
        a = math.tau * k / 6
        cone(b, h.x + 3.4 * math.cos(a), h.z + 3.4 * math.sin(a), 1.2, h.y + 4.4, h.y + 9.5, 4, PAINT, (0.7, 0.45, 0.08))
    from waters import knoll
    knoll(b, 128, 60, lambda a: 26 + 2 * math.sin(3 * a), lambda t, a: 13 * (1 - t * t) + 0.4, base=-6, na=26, nr=6, turf=(0.27, 0.3, 0.05), steep=0.1, grit=0.05)
    ico(b, (112, 7, 58), 4.6, PAINT, (0.03, 0.02, 0.013), squash=(0.6, 1, 1), jitter=0)                  # the rabbit-hole, its earth thrown out
    for _ in range(7):
        ico(b, (104 + rng.uniform(-3, 3), 1.2, 58 + rng.uniform(-6, 6)), rng.uniform(1.5, 3), PAINT, (0.19, 0.12, 0.06), squash=(1, 0.5, 1), jitter=0.2)
    for x0, z0, x1, z1 in ((-150, -118, 60, -122), (-150, -118, -146, 112), (-146, 112, 40, 118), (92, -120, 152, -112), (152, -112, 156, 20)):       # hedges, a gate left open
        n = int(math.hypot(x1 - x0, z1 - z0) / 7)
        for k in range(n + 1):
            t = k / n
            ico(b, (x0 + (x1 - x0) * t, 2.5, z0 + (z1 - z0) * t + 3 * math.sin(k)), rng.uniform(4.5, 6), PAINT, rng.choice([(0.12, 0.19, 0.05), (0.15, 0.22, 0.055)]), squash=(1.1, 0.9, 1.1), jitter=0.2)
    from waters import broadleaf
    for x, z, hh in ((-140, -60, 40), (-128, 96, 46), (60, -112, 38), (148, -70, 44), (-60, 124, 36), (146, 104, 36)):
        broadleaf(b, x, 0, z, hh, rng.choice([(0.08, 0.17, 0.045), (0.11, 0.2, 0.05)]))
    b.ao = {"reach": 7}
    return b, (330, 270), 78


def back_door(scene=False):
    """The Hobbit ch. 11 'On the Doorstep': high on the Mountain's western side a narrow ledge under the cliff leads to 'a little steep-walled bay, grassy-floored, still and quiet', its
    back 'smooth and upright as mason's work'; the grey stone in the grass, the old thrush cracking a snail; the last light finding the keyhole. Bilbo on the doorstep, dwarves about.
    The bay looks +Z. Drawn large."""
    b = B(9809)
    rng = b.rng
    GREY = (0.27, 0.262, 0.245)
    b.face([(-34, 1.5, -34), (-34, 1.5, 10), (-24, 1.5, 22), (26, 1.5, 24), (36, 1.5, 8), (34, 1.5, -34)], PAINT, (0.2, 0.218, 0.045), d=(0, 1, 0))
    for k in range(26):                                                      # the grass's own edge, sods and tufts over the drop
        t = k / 25
        ico(b, (-36 + 76 * t, 0.4, 16 + 9 * math.sin(math.pi * t) + rng.uniform(-3, 3)), rng.uniform(4, 6.5), PAINT, mul((0.19, 0.205, 0.042), rng.uniform(0.85, 1.12)), squash=(1.2, 0.4, 1), jitter=0.2)
    # the steep walls: leaning columns of the Mountain's rock in a horseshoe, higher toward the back
    for r, lift in ((0, 1.0), (1, 1.32), (2, 1.5)):
        n = 15 + 2 * r
        for k in range(n):
            a = math.pi * (k / (n - 1)) * 1.12 - 0.06 * math.pi
            x, z = -(42 + 15 * r) * math.cos(a), -14 - (32 + 15 * r) * math.sin(a)
            if (r == 0 and abs(x) < 17) or (r == 2 and math.sin(a) < 0.55):
                continue
            h = (20 + 34 * max(0.0, math.sin(a)) ** 0.8) * lift * rng.uniform(0.82, 1.14)
            w = rng.uniform(9, 14)
            lean = rng.uniform(0.02, 0.1)
            m = 6
            rings = [[Vector((x * (1 + lean * t) + w * q * rng.uniform(0.85, 1.15) * math.cos(math.tau * j / m + k), -26 + (h + 26) * t + (rng.uniform(-6, 5) if t > 0.7 else 0), z - lean * 40 * t + w * q * rng.uniform(0.85, 1.15) * math.sin(math.tau * j / m + k))) for j in range(m)]
                     for t, q in ((0, 1.3), (0.45, 1.25), (0.8, 1.02), (1.0, 0.36))]
            c = mul(GREY, rng.uniform(0.72, 1.1))
            for r0, r1 in zip(rings[:-1], rings[1:]):
                mid = sum(r0 + r1, Vector()) / (2 * m)
                for j in range(m):
                    b.face([r0[j], r0[(j + 1) % m], r1[(j + 1) % m], r1[j]], ROCK, mul(c, rng.uniform(0.86, 1.1)), away=mid)
            for _i in range(2):                                              # splinters against it
                o = rng.uniform(0, math.tau)
                ico(b, (x + w * math.cos(o), h * rng.uniform(0.3, 0.75), z + w * math.sin(o)), w * rng.uniform(0.5, 0.75), ROCK, mul(c, rng.uniform(0.85, 1.15)), squash=(0.8, 1.7, 0.8), jitter=0.28)
            b.face(rings[-1], *((PAINT, (0.27, 0.3, 0.05)) if rng.random() < 0.45 else (ROCK, mul(c, 1.15))), d=(0, 1, 0))
    f = Frame(0, 1.5, -36, 0)                                                # the smooth wall, the door in it, a glow at its key-hole
    obox(b, f, -21, 21, -4, 47, -8, 0, PAINT, (0.36, 0.345, 0.315))
    b.face([f(-8.5, 0, 0.3), f(8.5, 0, 0.3), f(8.5, 24, 0.3), f(-8.5, 24, 0.3)], PAINT, (0.17, 0.16, 0.145), d=(0, 0, 1))
    b.face([f(-7.7, 0, 0.6), f(7.7, 0, 0.6), f(7.7, 23.2, 0.6), f(-7.7, 23.2, 0.6)], PAINT, (0.4, 0.385, 0.35), d=(0, 0, 1))
    if scene:
        obox(b, f, 4.0, 5.6, 9.6, 12.6, 0.6, 1.1, GLOW, (1.0, 0.62, 0.16))
    obox(b, f, -11, 11, -1, 1.1, 0, 5, ROCK, mul(GREY, 1.25))                 # the doorstep
    ico(b, (17, 3.6, -8), 5.0, ROCK, (0.4, 0.4, 0.39), squash=(1.2, 0.7, 1), jitter=0.16)                      # the grey stone, the thrush, its snails
    T = (0.13, 0.085, 0.05)
    ico(b, (17, 9.0, -8), 2.3, PAINT, T, squash=(0.85, 0.85, 1.35), jitter=0.03)
    ico(b, (17, 8.6, -6.4), 1.7, PAINT, (0.5, 0.4, 0.24), squash=(0.85, 0.9, 1), jitter=0.05)
    ico(b, (17, 11.2, -5.6), 1.35, PAINT, T, jitter=0.03)
    beam(b, (17, 11.1, -4.6), (17, 10.7, -2.6), 0.5, PAINT, (0.45, 0.3, 0.06))
    beam(b, (17, 9.4, -10.4), (17, 10.4, -14), 1.1, PAINT, mul(T, 0.8))
    for _ in range(6):
        ico(b, (17 + rng.uniform(-8, 8), 2.2, -2 + rng.uniform(-3, 5)), 0.8, PAINT, (0.55, 0.45, 0.3), jitter=0.1)
    if scene:
        # Bilbo on the doorstep, his chin in his hands; dwarves about the bay, a coil of rope, a small fire
        for x, z, s, hood, seat in ((-5, -31, 1.0, (0.25, 0.14, 0.05), True), (-20, -14, 1.25, (0.05, 0.14, 0.4), False), (-26, -2, 1.2, (0.4, 0.06, 0.05), False), (6, 6, 1.2, (0.42, 0.3, 0.05), False), (-9, 9, 1.3, (0.08, 0.2, 0.07), False), (27, 2, 1.2, (0.3, 0.3, 0.32), False), (-15, 2, 1.15, (0.25, 0.08, 0.3), True)):
            y = 2.6 if seat and z < -30 else 1.5
            h = 3.2 if seat else 4.8
            cone(b, x, z, 2.5 * s, y, y + (h + 2) * s, 7, PAINT, mul(hood, 0.85))
            ico(b, (x, y + (h + 1.6) * s, z + 0.2), 1.35 * s, PAINT, (0.6, 0.4, 0.28), jitter=0.05)
            ico(b, (x, y + (h + 2.2) * s, z - 0.25), 1.5 * s, PAINT, hood, squash=(1, 1.05, 1), jitter=0.06)
            if s > 1.05:
                ico(b, (x, y + (h + 0.4) * s, z + 1.1 * s), 1.1 * s, PAINT, rng.choice([(0.55, 0.52, 0.45), (0.25, 0.13, 0.05), (0.4, 0.22, 0.05)]), squash=(0.9, 1.5, 0.6), jitter=0.1)
        for k in range(5):
            a = math.tau * k / 5
            beam(b, (-14 + 3 * math.cos(a), 1.6, -5 + 3 * math.sin(a)), (-14, 4, -5), 0.7, PAINT, (0.12, 0.08, 0.05))
        cone(b, -14, -5, 1.6, 2.2, 6.5, 5, GLOW, (1.0, 0.4, 0.06))
    for k in range(9):                                                       # the narrow ledge along the cliff, to the south
        x = 40 + 8 * k
        obox(b, Frame(x, 0, 12 - 0.5 * k, 0.1 * math.sin(k * 2.0)), -5, 5, -5, 1.2 - 0.25 * k, -6, 3.4, ROCK, mul(GREY, rng.uniform(0.85, 1.15)))
        ico(b, (x + rng.uniform(-3, 3), -7 - 0.25 * k, 9 - 0.5 * k), rng.uniform(7, 10), ROCK, mul(GREY, rng.uniform(0.7, 1.05)), squash=(1.1, 1.2, 0.8), jitter=0.28)
        ico(b, (x, 4, 1 - 0.5 * k), rng.uniform(7, 11), ROCK, mul(GREY, rng.uniform(0.75, 1.05)), squash=(1, 1.3, 0.7), jitter=0.2)
    b.ao = {"reach": 7}
    return b, (220, 160), 84


def back_door_dwarves():
    """The hidden bay in the days of Thorin's company (TA 2941)."""
    return back_door(scene=True)
