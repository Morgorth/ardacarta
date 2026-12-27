"""The builder's yard gone to ruin: the same calls as city_kit.py, answered with roofless houses, walls broken to the
courses, domes with half their shell fallen, snapped columns, rubble and scrub. A city is written once, over a kit `K`:
handed city_kit it stands whole, handed this it is the ruin of that very city, street for street (gondor_cities.osgiliath,
arnor_cities.py). Whatever is not here is city_kit's own.
"""
import math

import city_kit as C
import make_map_free as F
from city_kit import *                                                     # noqa: F401,F403
from city_kit import DARK, Plots, _yaw, ring_pts                            # noqa: F401
from make_map_free import B, Frame, PAINT, Vector, WHITE, circle, cyl, fbm, ico, mul, obox, prism

RUIN = True
GREY = (0.8, 0.755, 0.67)                                                  # weathered white stone, warm and dull
GROUND = [(0.27, 0.3, 0.05), (0.235, 0.26, 0.05), (0.32, 0.29, 0.09), (0.36, 0.3, 0.17)]      # grass, weeds, dry grass, earth (clear of leaf())
SCRUB = [(0.3, 0.44, 0.2), (0.36, 0.48, 0.22), (0.26, 0.38, 0.2)]


class RuinB(B):
    """A builder whose white stone comes out weathered: duller, blotched. `grey`: its tint; `burnt`: charred snags for scrub."""

    grey, burnt = GREY, False

    def face(self, pts, mat, col=1.0, d=None, away=None, to=None):
        if mat == WHITE:
            p = Vector(pts[0])
            k = 0.88 + 0.16 * fbm(p.x + p.y * 0.7, p.z - p.y * 0.4, 21, 2, 3.0)
            c = mul(col, 1.0)
            g = self.grey
            col = (c[0] * g[0] * k, c[1] * g[1] * k, c[2] * g[2] * k)
        B.face(self, pts, mat, col, d=d, away=away, to=to)


def wc_of(S, rng):
    return mul(rng.choice(S.walls), rng.uniform(0.84, 1.02))


def broken(b, p, q, y0, H, th, mat, col, lo=0.2, hi=1.0, n=None, out=None, base=-4.0, wins=None, seed=None):
    """A broken wall from p to q [(x, z)], th thick: its top in courses that climb and fall; inner, outer and top faces.
    `wins`: every how many metres a window gap shows."""
    rng = b.rng
    L = math.hypot(q[0] - p[0], q[1] - p[1])
    if L < 0.5:
        return
    n = n or max(2, round(L / 7.5))
    tx, tz = (q[0] - p[0]) / L, (q[1] - p[1]) / L
    nx, nz = -tz * th / 2, tx * th / 2
    s0 = rng.uniform(0, 40) if seed is None else seed
    hs = []
    for i in range(n):
        w = 0.5 + 0.5 * math.sin(s0 + i * 0.9) * math.sin(s0 * 1.7 + i * 0.53) + rng.uniform(-0.18, 0.18)
        hs.append(H * max(lo, min(hi, lo + (hi - lo) * w)))
    for i, h in enumerate(hs):
        a, c = i / n, (i + 1) / n
        x0, z0, x1, z1 = p[0] + (q[0] - p[0]) * a, p[1] + (q[1] - p[1]) * a, p[0] + (q[0] - p[0]) * c, p[1] + (q[1] - p[1]) * c
        ha, hc = h * rng.uniform(0.9, 1.0), h * rng.uniform(0.86, 1.0)
        for s in (1, -1):
            b.face([(x0 + nx * s, y0 + base, z0 + nz * s), (x1 + nx * s, y0 + base, z1 + nz * s), (x1 + nx * s, y0 + hc, z1 + nz * s), (x0 + nx * s, y0 + ha, z0 + nz * s)], mat,
                   mul(col, 1.0 if s > 0 else 0.88), d=(nx * s, 0, nz * s))
        b.face([(x0 + nx, y0 + ha, z0 + nz), (x1 + nx, y0 + hc, z1 + nz), (x1 - nx, y0 + hc, z1 - nz), (x0 - nx, y0 + ha, z0 - nz)], mat, mul(col, 1.06), d=(0, 1, 0))
        for j, (x, z, hh) in enumerate(((x0, z0, ha), (x1, z1, hc))):                    # the step's upright ends
            o = hs[i - 1] * 0.86 if j == 0 and i else hs[i + 1] * 0.86 if j == 1 and i < n - 1 else base
            if hh > o + 0.3:
                b.face([(x + nx, y0 + max(o, base), z + nz), (x - nx, y0 + max(o, base), z - nz), (x - nx, y0 + hh, z - nz), (x + nx, y0 + hh, z + nz)], mat, mul(col, 0.94),
                       d=(-tx if j == 0 else tx, 0, -tz if j == 0 else tz))
        if wins and h > 6.4 and rng.random() < wins:
            mx, mz = (x0 + x1) / 2, (z0 + z1) / 2
            for s in (1,):
                C.pane(b, lambda u, v, o, s=s: Vector((mx + tx * u + nx * s * (1 + 2 * o / th), y0 + v, mz + tz * u + nz * s * (1 + 2 * o / th))), 0, 1.8, 1.9, 3.5, "arch", 0.15, DARK)


def rubble(b, x, y, z, r, n, size=(1.2, 3.2), mat=WHITE, col=(0.95, 0.9, 0.8)):
    """Fallen stones: tilted blocks half sunk in the ground."""
    rng = b.rng
    for _ in range(n):
        a, rr = rng.uniform(0, math.tau), r * math.sqrt(rng.random())
        s = rng.uniform(*size)
        f = Frame(x + rr * math.sin(a), y, z + rr * math.cos(a), rng.uniform(0, 3.1))
        t = rng.uniform(-0.35, 0.35)
        q = [f(-s, s * 0.7 - s * t, -s * 0.6), f(s, s * 0.7 + s * t, -s * 0.6), f(s, s * 0.7 + s * t, s * 0.6), f(-s, s * 0.7 - s * t, s * 0.6)]
        c = mul(col, rng.uniform(0.72, 1.0))
        b.face(q, mat, mul(c, 1.06), d=(0, 1, 0))
        for i in range(4):
            u, v = q[i], q[(i + 1) % 4]
            b.face([u, v, Vector((v.x, y - 0.6, v.z)), Vector((u.x, y - 0.6, u.z))], mat, c, away=f(0, 0, 0))


def scrub(b, x, y, z, r):
    if getattr(b, "burnt", 0):                                                              # a charred snag, or a fallen beam
        if b.rng.random() < 0.5:
            F.beam(b, (x, y - 1, z), (x + b.rng.uniform(-1, 1), y + r * 1.9, z + b.rng.uniform(-1, 1)), 0.45, PAINT, (0.07, 0.055, 0.045))
        else:
            F.beam(b, (x - r, y + 0.4, z), (x + r, y + r * 0.8, z + r * 0.4), 0.5, PAINT, (0.07, 0.055, 0.045))
        return
    ico(b, (x, y + r * 0.45, z), r, PAINT, b.rng.choice(SCRUB), squash=(1, 0.72, 1), jitter=0.22)


def _shell(b, f, W, D, H, S, wc=None, lo=0.22, hi=1.0, th=1.3, wins=0.5, base=-4.0):
    wc = wc or wc_of(S, b.rng)
    c = [f(-W / 2, 0, D / 2), f(W / 2, 0, D / 2), f(W / 2, 0, -D / 2), f(-W / 2, 0, -D / 2)]
    s = b.rng.uniform(0, 40)
    for i in range(4):
        p, q = c[i], c[(i + 1) % 4]
        broken(b, (p.x, p.z), (q.x, q.z), p.y, H, th, WHITE, wc, lo, hi, wins=wins, base=base, seed=s + i * 1.1)
    return wc


def house(b, f, W, D, H, S, base=-4.0, wc=None, **kw):
    """A roofless house: broken walls, dark window gaps, a gable or chimney left standing, rubble and weeds within."""
    rng = b.rng
    r = rng.random()
    if r < 0.16:                                                             # only a heap and a corner left
        c = f(0, 0, 0)
        rubble(b, c.x, c.y, c.z, min(W, D) * 0.5, 5)
        p, q, e = f(-W / 2, 0, -D / 2), f(W * 0.1, 0, -D / 2), f(-W / 2, 0, D * 0.2)
        w = wc_of(S, rng)
        broken(b, (p.x, p.z), (q.x, q.z), p.y, H, 1.3, WHITE, w, 0.1, 0.8)
        broken(b, (p.x, p.z), (e.x, e.z), p.y, H, 1.3, WHITE, w, 0.1, 0.8)
        if rng.random() < 0.6:
            scrub(b, c.x, c.y, c.z, rng.uniform(2.5, 4.5))
        return H
    wc = _shell(b, f, W, D, H, S, wc, lo=0.16 + 0.3 * (r > 0.7), base=base)
    if r > 0.62:                                                             # a gable end still up
        s = rng.choice((-1, 1))
        u = s * W / 2
        for o in (0.5, -0.8):
            b.face([f(u + o, H * 0.55, -D / 2), f(u + o, H * 0.55, D / 2), f(u + o, H, D / 2), f(u + o, H + D * 0.42, 0), f(u + o, H * 0.9, -D / 2)], WHITE, wc, d=f(1 if o > 0 else -1, 0, 0) - f(0, 0, 0))
    c = f(rng.uniform(-0.2, 0.2) * W, 0, rng.uniform(-0.2, 0.2) * D)
    if rng.random() < 0.6:
        rubble(b, c.x, c.y, c.z, min(W, D) * 0.3, 3)
    elif rng.random() < 0.6:
        scrub(b, c.x, c.y, c.z, rng.uniform(2.2, 4.2))
    return H


def wing_house(b, f, W, D, H, S, **kw):
    house(b, f, W, D, H, S)


def court_house(b, f, W, D, H, S, wing=9.0, **kw):
    wc = wc_of(S, b.rng)
    _shell(b, f, W, D, H, S, wc, 0.25)
    _shell(b, f, W - 2 * wing, D - 2 * wing, H, S, wc, 0.12, 0.75)
    c = f(0, 0, 0)
    scrub(b, c.x, c.y, c.z, 5.5)
    rubble(b, c.x + 6, c.y, c.z - 5, 8, 5)


def hall(b, f, W, D, H, S, **kw):
    """A great hall: long walls with their buttresses, the end wall with its high window standing against the sky."""
    rng = b.rng
    wc = _shell(b, f, W, D, H * 1.15, S, None, 0.35, 1.0, th=1.8)
    for s in (-1, 1):
        n = max(3, int(D / 9))
        for i in range(n + 1):
            w = -D / 2 + D * i / n
            obox(b, f, s * W / 2 - 1.2, s * W / 2 + 1.2, -4, H * rng.uniform(0.5, 1.25), w - 0.9, w + 0.9, WHITE, wc)
    t = H * 1.1 + W * 0.42
    for o, k in ((0.95, 1.0), (-0.95, 0.88)):
        w = -D / 2 + o
        b.face([f(-W / 2, H * 0.7, w), f(W / 2, H * 0.7, w), f(W / 2, H * 1.05, w), f(W * 0.08, t, w), f(-W * 0.2, t * 0.9, w), f(-W / 2, H * 0.95, w)], WHITE, mul(wc, k), d=f(0, 0, o) - f(0, 0, 0))
        C.pane(b, lambda s, y, q, w=w, o=o: f(s if o > 0 else -s, y, w + (q if o > 0 else -q)), 0, H * 0.45, W * 0.3, H * 0.8, "arch", 0.15, DARK)
    for i in range(3):
        c = f(rng.uniform(-0.3, 0.3) * W, 0, (i - 1) * D * 0.3)
        rubble(b, c.x, c.y, c.z, W * 0.3, 4)


def dome(b, x, z, y0, r, h, S, n=16, col=None, wc=None, mat=None, base=None, **kw):
    """A domed hall broken open: the drum, and the shell of the dome standing over one side of it."""
    rng = b.rng
    wc = wc or wc_of(S, rng)
    a0 = rng.uniform(0, math.tau)
    pts = [(x + r * math.sin(a0 + math.tau * i / n), z + r * math.cos(a0 + math.tau * i / n)) for i in range(n)]
    gone = max(3, int(n * 0.38))                                              # the fallen side
    for i in range(n):
        lo, hi = (0.12, 0.62) if i < gone else (0.97, 1.0)
        broken(b, pts[i], pts[(i + 1) % n], y0, h, 2.4, WHITE, wc, lo, hi, n=2 if i < gone else 1, wins=0.0 if i < gone else 0.9)
    k = 5
    dc = (0.93, 0.89, 0.8) if col is None else tuple(0.5 * c + 0.36 for c in col)
    for i in range(gone, n):
        top = k if gone + 1 < i < n - 2 else k - 2 if i in (gone + 1, n - 2) else 1 + (i % 2)
        for j in range(top):
            e0, e1 = math.pi / 2 * j / k, math.pi / 2 * (j + 1) / k * (1 if j < k - 1 else 0.96)
            q = []
            for a, e in ((i, e0), (i + 1, e0), (i + 1, e1), (i, e1)):
                t = a0 + math.tau * a / n
                q.append((x + r * math.cos(e) * math.sin(t), y0 + h + r * 0.95 * math.sin(e), z + r * math.cos(e) * math.cos(t)))
            cen = (x, y0 + h, z)
            b.face(q, WHITE, mul(dc, 0.96 + 0.06 * ((i + j) % 2)), away=cen)
            b.face([tuple((Vector(p) - Vector(cen)) * 0.96 + Vector(cen)) for p in q], WHITE, mul(dc, 0.62), to=cen)
    m = a0 + math.tau * gone / 2 / n
    rubble(b, x + r * 0.7 * math.sin(m), y0, z + r * 0.7 * math.cos(m), r * 0.6, 10, (1.8, 4.6))
    scrub(b, x - r * 0.2 * math.sin(m), y0, z - r * 0.2 * math.cos(m), r * 0.18)
    return y0 + h + r


def colonnade(b, f, L, H, n, mat=WHITE, col=(1.0, 0.97, 0.9), r=0.9, beam_h=1.6, deep=2.6, back=None, base=-3.0, **kw):
    rng = b.rng
    st = []
    for i in range(n):
        u = -L / 2 + L * i / (n - 1)
        t = rng.random()
        h = H if t < 0.5 else H * rng.uniform(0.15, 0.7)
        c = f(u, 0, 0)
        st.append((u, h))
        cyl(b, c.x, c.z, r, c.y + base, c.y + h, 7, mat, col)
        obox(b, Frame(c.x, c.y, c.z, _yaw(f)), -r * 1.4, r * 1.4, -1, 1.0, -r * 1.4, r * 1.4, mat, col)
        if t > 0.8:                                                          # its shaft lying beside it
            g = Frame(*f(u + L / n * 0.4, 0, rng.choice((-1, 1)) * r * 3), _yaw(f) + rng.uniform(-0.6, 0.6))
            obox(b, g, -H * 0.3, H * 0.3, -0.3, r * 1.5, -r * 0.8, r * 0.8, mat, mul(col, 0.92))
    for (u0, h0), (u1, h1) in zip(st[:-1], st[1:]):
        if h0 == H and h1 == H:
            obox(b, f, u0 - r, u1 + r, H, H + beam_h, -deep / 2, deep / 2, mat, col)


def statue(b, x, y, z, h, yaw=0.0, col=(0.82, 0.79, 0.72), mat=WHITE, plinth=0.5):
    obox(b, Frame(x, y, z, yaw), -h * 0.2, h * 0.2, -2, h * plinth * 0.8, -h * 0.2, h * 0.2, mat, col)
    obox(b, Frame(x, y, z, yaw), -h * 0.09, h * 0.09, h * plinth * 0.8, h * (plinth * 0.8 + 0.24), -h * 0.08, h * 0.08, mat, col)
    rubble(b, x + h * 0.4, y, z, h * 0.3, 3, (h * 0.05, h * 0.1))


def fountain_(b, x, y, z, r, S=None, col=(0.9, 0.86, 0.78), mat=WHITE):
    prism(b, circle(x, z, r, 10), y - 1, y + 1.3, mat, col)
    scrub(b, x, y + 0.6, z, r * 0.55)


def round_tower(b, x, z, r, y0, h, S, roof=None, n=10, wc=None, stand=None, **kw):
    """A tower broken off: its shaft standing to a jagged edge, higher on one side, hollow."""
    rng = b.rng
    wc = wc or wc_of(S, rng)
    t = rng.random()
    H = h * (rng.uniform(0.16, 0.4) if t < 0.4 else rng.uniform(0.55, 0.98))
    H = H if stand is None else h * stand
    s, m = rng.uniform(0, math.tau), n
    P0, P1, tops = [], [], []
    for i in range(m):
        a = math.tau * i / m
        P0.append((x + r * 1.08 * math.sin(a), z + r * 1.08 * math.cos(a)))
        P1.append((x + r * 0.78 * math.sin(a), z + r * 0.78 * math.cos(a)))
        tops.append(max(3.0, H * (0.82 + 0.18 * math.cos(a - s)) + rng.uniform(-1.4, 1.4) + (2.5 if i % 2 else -1.0)))
    for i in range(m):
        j = (i + 1) % m
        k = wc if i % 2 else mul(wc, 0.94)
        b.face([(P0[i][0], y0 - 6, P0[i][1]), (P0[j][0], y0 - 6, P0[j][1]), (P0[j][0], y0 + tops[j], P0[j][1]), (P0[i][0], y0 + tops[i], P0[i][1])], WHITE, k, away=(x, y0, z))
        b.face([(P1[i][0], y0 + 1, P1[i][1]), (P1[j][0], y0 + 1, P1[j][1]), (P1[j][0], y0 + tops[j], P1[j][1]), (P1[i][0], y0 + tops[i], P1[i][1])], WHITE, mul(wc, 0.55), to=(x, y0 + 8, z))
        b.face([(P0[i][0], y0 + tops[i], P0[i][1]), (P0[j][0], y0 + tops[j], P0[j][1]), (P1[j][0], y0 + tops[j], P1[j][1]), (P1[i][0], y0 + tops[i], P1[i][1])], WHITE, mul(wc, 1.06), d=(0, 1, 0))
        if i % 3 == 0:
            for q in range(1, int(min(tops[i], tops[j]) / 13) + 1):
                am = math.tau * (i + 0.5) / m
                rr = r * 1.08 * math.cos(math.pi / m)
                fr = Frame(x + rr * math.sin(am), y0 + q * 13 - 6, z + rr * math.cos(am), am)
                C.pane(b, lambda u, v, o: fr(u, v, o), 0, 0, 1.5, 4, "arch", 0.15, DARK)
    rubble(b, x + r * 1.3 * math.sin(s + math.pi), y0, z + r * 1.3 * math.cos(s + math.pi), r * 1.1, 6 if t < 0.4 else 3, (1.4, 3.6))
    return y0 + H


def square_tower(b, f, W, H, S, D=None, wc=None, base=-5.0, **kw):
    wc = wc or wc_of(S, b.rng)
    k = b.rng.uniform(0.45, 0.9)
    _shell(b, f, W, D or W, H * k, S, wc, 0.72, 1.0, th=2.2, wins=0.8, base=base)
    c = f(W * 0.6, 0, W * 0.4)
    rubble(b, c.x, c.y, c.z, W * 0.5, 5, (1.4, 3.4))


def wall_run(b, p, q, y0, y1, thick, S, wc=None, base=None, **kw):
    """A stretch of town wall, broken to the courses; now and then a whole breach."""
    rng = b.rng
    wc = wc or wc_of(S, rng)
    base = y0 - 5 if base is None else base
    if rng.random() < 0.16:
        rubble(b, (p[0] + q[0]) / 2, y0, (p[1] + q[1]) / 2, math.hypot(q[0] - p[0], q[1] - p[1]) * 0.35, 7, (1.5, 3.4))
        m = 0.24
        broken(b, p, (p[0] + (q[0] - p[0]) * m, p[1] + (q[1] - p[1]) * m), y0, y1 - y0, thick, WHITE, wc, 0.15, 0.7, base=base - y0)
        broken(b, (q[0] + (p[0] - q[0]) * m, q[1] + (p[1] - q[1]) * m), q, y0, y1 - y0, thick, WHITE, wc, 0.15, 0.7, base=base - y0)
        return
    L = math.hypot(q[0] - p[0], q[1] - p[1])
    broken(b, p, q, y0, y1 - y0, thick, WHITE, wc, 0.35, 1.08, base=base - y0, n=max(2, round(L / 7)))


def wall_loop(b, pts, y_fn, h, thick, S, closed=False, tower_r=8.5, tower_h=None, skip=(), n=10, foot=6.0, wc=None, **kw):
    m = len(pts) - (0 if closed else 1)
    for i in range(m):
        if i not in skip:
            p, q = pts[i], pts[(i + 1) % len(pts)]
            y0 = min(y_fn(*p), y_fn(*q))
            wall_run(b, p, q, y0, max(y_fn(*p), y_fn(*q)) + h, thick, S, wc=wc, base=y0 - foot)
    for x, z in pts if tower_r else ():
        round_tower(b, x, z, tower_r, y_fn(x, z), tower_h or h * 1.6, S, n=n, wc=wc)


def gatehouse(b, f, W, H, S, depth=14.0, tower_r=None, arch_w=None, base=None, n=10, wc=None, **kw):
    """The two gate towers, one of them fallen lower, a piece of the arch between them."""
    wc = wc or wc_of(S, b.rng)
    r = tower_r or W * 0.2
    for s in (-1, 1):
        c = f(s * (W / 2 - r), 0, 0)
        round_tower(b, c.x, c.z, r, c.y, H * 1.5, S, n=n, wc=wc)
    a = arch_w or W * 0.24
    b_ = -5 if base is None else base
    for s in (-1, 1):
        obox(b, f, min(s * a / 2, s * (W / 2 - r)), max(s * a / 2, s * (W / 2 - r)), b_, H * b.rng.uniform(0.45, 0.95), -depth * 0.3, depth * 0.3, WHITE, wc)
    if b.rng.random() < 0.6:
        obox(b, f, -a / 2 - 1, a / 2 + 1, H * 0.62, H * 0.85, -depth * 0.26, depth * 0.26, WHITE, wc)


def pave(b, pts, width, y_fn, col=(0.62, 0.57, 0.48), mat=PAINT, lift=0.45, step=12.0):
    """A paved way half grown over: its flags whole here, gone to grass there."""
    for (ax, az), (bx, bz) in zip(pts[:-1], pts[1:]):
        L = math.hypot(bx - ax, bz - az)
        n = max(1, int(L / step))
        for i in range(n):
            p, q = ((ax + (bx - ax) * t, az + (bz - az) * t) for t in (i / n, (i + 1) / n))
            if fbm(p[0], p[1], 38, 2, 8.0) > 0.14:
                continue
            C.pave(b, [p, q], width * (0.8 + 0.3 * b.rng.random()), y_fn, mul(col, 0.86), mat, lift, step * 2)


def plate(b, pts, y, mat, col, skirt=None, skirt_col=None, cells=26.0, y_fn=None):
    """The city's ground gone back to grass, weeds and earth, the old paving showing through; its edge ragged."""
    n0 = len(pts)
    cx, cz = sum(p[0] for p in pts) / n0, sum(p[1] for p in pts) / n0
    xs, zs = [p[0] for p in pts], [p[1] for p in pts]
    st = cells * 0.8
    nx, nz = max(2, int((max(xs) - min(xs)) / st)), max(2, int((max(zs) - min(zs)) / st))
    yf = y_fn or (lambda x, z: y)

    def inside(x, z, k=1.0):
        x, z = cx + (x - cx) / k, cz + (z - cz) / k
        s = [(q[0] - p[0]) * (z - p[1]) - (q[1] - p[1]) * (x - p[0]) for p, q in zip(pts, pts[1:] + pts[:1])]
        return all(v >= 0 for v in s) or all(v <= 0 for v in s)

    def pt(i, j):
        x, z = min(xs) + (max(xs) - min(xs)) * i / nx, min(zs) + (max(zs) - min(zs)) * j / nz
        return x + st * 0.3 * math.sin(i * 12.9 + j * 78.2), z + st * 0.3 * math.sin(i * 39.3 + j * 11.1)
    for i in range(nx):
        for j in range(nz):
            q = [pt(i, j), pt(i + 1, j), pt(i + 1, j + 1), pt(i, j + 1)]
            for tri in ((q[0], q[1], q[2]), (q[0], q[2], q[3])):
                mx, mz = sum(p[0] for p in tri) / 3, sum(p[1] for p in tri) / 3
                if not inside(mx, mz, 0.99 + 0.05 * fbm(mx, mz, 60, 2, 2.0)):
                    continue
                g = fbm(mx, mz, 52, 3, 4.0)
                c = mul(col, 0.62) if g > 0.2 else GROUND[3] if g > 0.1 else GROUND[2] if g > 0.0 else GROUND[int(abs(g) * 40) % 2]
                b.face([(x, yf(x, z), z) for x, z in tri], PAINT, mul(c, b.rng.uniform(0.94, 1.05)), d=(0, 1, 0))


def disc(b, x, y, z, r, col, n=16, mat=WHITE):
    C.disc(b, x, y, z, r, mul(col, 0.84), n, mat)


def street(b, pts, S, plots, y_fn, miss=0.05, paving=None, build=None, W=(12, 20), D=(11, 15), H=(9, 16), gap=(0.0, 1.6), **kw):
    kw.pop("every", None), kw.pop("back_wins", None)
    if paving is not None:
        pave(b, pts, kw.get("width", 9.0), y_fn, paving)
    return C.street(b, pts, S, plots, y_fn, W=W, D=D, H=(H[0] * 0.8, H[1] * 0.85), gap=(gap[0] + 1, gap[1] + 6), miss=miss + 0.32, paving=None, build=house, **kw)


def fan(b, S, plots, cx, cz, arcs, radials, r0, r1, y_fn, a0, a1, W=(13, 21), D=(11, 14), H=(8, 15), ok=None, width=8.0, rad_w=11.0, paving=None, miss=0.06, **kw):
    for a in radials:
        p, q = F.P(a, r0, cx, cz), F.P(a, r1, cx, cz)
        pave(b, [p, q], rad_w, y_fn, paving or (0.9, 0.82, 0.7), WHITE)
        plots.add((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, rad_w + 1, r1 - r0, a)
    for r in arcs:
        street(b, C.arc(cx, cz, r, a0, a1), S, plots, y_fn, width=width, W=W, D=D, H=H, ok=ok, miss=miss)


def _nothing(*a, **k):
    """What a deserted city has no more: banners, cranes, wares, ships."""


banner = drape = crane = cargo = tall_ship = stall = _nothing


def cypress(b, x, y, z, h, col=None):
    scrub(b, x, y, z, h * 0.26)


def green(b, x, y, z, h, r=None, col=None):
    if not getattr(b, "burnt", 0) and b.rng.random() < 0.6:
        C.green(b, x, y, z, h * b.rng.uniform(0.6, 1.0))
    else:
        scrub(b, x, y, z, h * 0.32)
