"""The tall white towers that stand alone: the Elves' three on the Tower Hills, Finrod's Barad Nimras and the common elven watch-tower,
and the Númenóreans' Calmindon, Oromet and Tar-Meneldur's tower of the stars. Listed in make_map_free.py, make_map_beleriand.py and
make_map_numenor.py (which import this module lazily); same conventions: real metres, +Y up, the front toward +Z, at most 4 materials.

One builder raises them all (great_tower): stages drawing in one above another, ribs up the corners, rows of lancets, a gallery of slender
pillars under a skirt of roof between the stages, and a crown of its own for each: a lantern that is lit at dusk, an open room for the
stars, a battled walk. Designs of our own from the text only (each function names its chapters)."""
import math

import city_kit as K
import make_map_free as F
from ao_bake import PANE
from city_kit import Style
from make_map_free import (B, Frame, GRASSP, GREENS, LIFT, PAINT, ROCK, ROCKP, WHITE, beam, circle, cyl, faded, fbm, field, ico, mul, obox,
                           prism, radial, ribbon, smooth, tree)

W = (1.0, 0.97, 0.91)
GOLDP = (0.72, 0.48, 0.13)                                      # gilding, as paint
STAR = (1.0, 0.96, 0.82)


def _band(b, x, z, prof, n, mat, col, ph=0.0):
    """Rings of faces through [(radius, height)], looking outward (or up and down where the profile lies flat)."""
    for (r0, h0), (r1, h1) in zip(prof[:-1], prof[1:]):
        A, C = circle(x, z, r0, n, ph), circle(x, z, r1, n, ph)
        for i in range(n):
            j = (i + 1) % n
            q = [(A[i][0], h0, A[i][1]), (A[j][0], h0, A[j][1]), (C[j][0], h1, C[j][1]), (C[i][0], h1, C[i][1])]
            if abs(h0 - h1) < 1e-6:
                b.face(q, mat, col, d=(0, 1 if r1 < r0 else -1, 0))
            else:
                b.face(q, mat, col, away=(x, (h0 + h1) / 2 - (r1 - r0) * 0.4, z))


def gallery(b, x, z, y, r, r2, n, wc, rm, rc, out=2.4, h=5.4, wm=WHITE):
    """A walk on corbels about a tower, slender pillars and pointed arches, a skirt of roof going up to the next stage (radius r2)."""
    ph = math.pi / n
    ro = r + out
    _band(b, x, z, [(r, y - out * 1.3), (ro, y - 0.3), (ro + 0.4, y - 0.3), (ro + 0.4, y + 0.9), (r2, y + 0.9)], n, wm, mul(wc, 1.02), ph)
    for i in range(n):
        a = math.tau * i / n + math.pi / n
        px, pz = F.P(a, ro - 0.5, x, z)
        cyl(b, px, pz, 0.42, y + 0.9, y + h, 5, wm, wc, top=False)
        g = Frame(x, 0, z, a + math.pi / n)                                     # the arch between this pillar and the next: two haunches
        L = (ro - 0.5) * math.sin(math.pi / n)
        ap = (ro - 0.5) * math.cos(math.pi / n)
        for s in (-1, 1):
            b.face([g(s * L, y + h * 0.62, ap), g(0, y + h * 0.94, ap), g(0, y + h + 0.1, ap), g(s * L, y + h + 0.1, ap)], wm, wc, d=g(0, 0, 1) - g(0, 0, 0))
    _band(b, x, z, [(ro + 0.9, y + h), (r2 + 0.02, y + h + (ro - r2) * 0.95 + 1.2)], n, rm, rc, ph)
    _band(b, x, z, [(ro - 0.6, y + h), (ro + 0.9, y + h)], n, wm, mul(wc, 0.7), ph)


def great_tower(b, x, z, y, stages, n=12, wc=W, rc=(0.3, 0.38, 0.46), rm=PAINT, wm=WHITE, crown="lantern", spire=30.0, face=0.0, foot=True, rib=0.9, finial=GOLDP, lit=PANE):
    """stages: [(radius at the foot, radius at the head, height, what closes it: 'gallery', 'band' or None)]. Returns the height of its top."""
    ph = math.pi / n
    r0 = stages[0][0]
    if foot:                                                                    # three steps, and a flared plinth
        for k, (m, yy) in enumerate(((2.05, 1.0), (1.8, 2.2), (1.55, 3.4))):
            prism(b, circle(x, z, r0 * m, 16, 0.0), y - 7, y + yy, wm, mul(wc, 0.86 + 0.05 * k), top_col=mul(wc, 0.8))
        y += 3.4
    _band(b, x, z, [(r0 * 1.32, y - 1), (r0 * 1.24, y + 2.0), (r0, y + r0 * 0.9)], n, wm, mul(wc, 0.97), ph)
    yy = y
    for i, (ra, rb, h, top) in enumerate(stages):
        y0, y1 = yy, yy + h
        nxt = stages[i + 1][0] if i + 1 < len(stages) else rb
        ys = y0 + (r0 * 0.9 if i == 0 else 0)
        at = lambda t: ra + (rb - ra) * t                                       # noqa: E731
        _band(b, x, z, [(at((ys - y0) / h), ys), (rb, y1)], n, wm, wc, ph)
        for k in range(n):
            if rib and k % 2 == 0:                                              # ribs up every other corner
                g = Frame(x, 0, z, math.tau * k / n + ph)
                o0, o1 = rib * (1.9 if i == 0 else 1.0), rib * 0.8
                a0, a1 = at((ys - y0) / h), rb
                w = rib * 0.62
                p = [g(-w, ys - (3 if i == 0 else 0), a0 - 0.4), g(-w, ys - (3 if i == 0 else 0), a0 + o0), g(w, ys - (3 if i == 0 else 0), a0 + o0), g(w, ys - (3 if i == 0 else 0), a0 - 0.4)]
                q = [g(-w, y1 - 0.4, a1 - 0.4), g(-w, y1 - 0.4, a1 + o1), g(w, y1 - 0.4, a1 + o1), g(w, y1 - 0.4, a1 - 0.4)]
                for s in range(3):
                    b.face([p[s], p[s + 1], q[s + 1], q[s]], wm, mul(wc, 1.03), away=g(0, (ys + y1) / 2, a0 - 1.2))
        rows = max(1, int((y1 - ys) / 12))
        for j in range(rows):                                                   # lancets, on every other face by turns
            t = (j + 0.45) / rows
            yw = ys + (y1 - ys) * t
            for k in range(n):
                if (k + j) % 3 != 0 or (i == 0 and j == 0 and abs(math.remainder(math.tau * (k + 1) / n - face, math.tau)) < 0.5):
                    continue
                g = Frame(x, 0, z, math.tau * (k + 1) / n)
                rr = at((yw - y0) / h) * math.cos(math.pi / n)
                K.pane(b, lambda s, v, o, g=g, rr=rr: g(s, v, rr + o), 0, yw - 0.6, min(2.6, ra * 0.34), 6.0, "arch", 0.28, mul(wc, 1.05), wm)
                K.pane(b, lambda s, v, o, g=g, rr=rr: g(s, v, rr + o), 0, yw, min(1.7, ra * 0.22), 4.8, "arch", 0.5)
        if top == "gallery":
            gallery(b, x, z, y1, rb, nxt, n, wc, rm, rc, out=max(1.8, rb * 0.34), h=max(4.6, rb * 0.72), wm=wm)
            yy = y1 + 0.9
        elif top == "band":
            _band(b, x, z, [(rb, y1 - 1.6), (rb + 1.3, y1 - 0.4), (rb + 1.3, y1 + 0.8), (nxt, y1 + 1.6)], n, wm, mul(wc, 1.04), ph)
            yy = y1 + 1.2
        else:
            yy = y1
    if foot:                                                                    # the door, deep in its jambs, a flight of steps
        g = Frame(x, y, z, face)
        K.deep_gate(b, Frame(*g(0, 0, r0 * 1.22), face), r0 * 0.24, r0 * 0.95, "arch", 2, r0 * 0.12, r0 * 0.3, wm, wc)
        for k in range(4):
            obox(b, Frame(*g(0, -3.4 + 0.85 * (3 - k), r0 * (1.45 + 0.2 * k)), face), -r0 * 0.55, r0 * 0.55, -3, 0.85, 0, r0 * 0.24, wm, mul(wc, 0.95 - 0.04 * (k % 2)))
    # --- the crown
    r = stages[-1][1]
    y1 = yy
    ro = r * 1.42
    _band(b, x, z, [(r, y1 - r * 0.5), (ro, y1), (ro, y1 + 1.3)], n, wm, mul(wc, 1.03), ph)
    b.face([(px, y1 + 1.2, pz) for px, pz in circle(x, z, ro, n, ph)], wm, mul(wc, 0.86), d=(0, 1, 0))
    if crown == "walk":
        K.merlons(b, x, z, ro, y1 + 1.2, 14, max(2.4, r * 0.34), wm, wc)
        rl, hl = r * 0.74, r * 1.5
        cyl(b, x, z, rl, y1 + 1.2, y1 + 1.2 + hl, 8, wm, wc, top=False)
        for k in range(8):
            g = Frame(x, 0, z, math.tau * k / 8 + math.pi / 8)
            K.pane(b, lambda s, v, o, g=g: g(s, v, rl * math.cos(math.pi / 8) + o), 0, y1 + 2.2, rl * 0.36, hl * 0.7)
        K.spire(b, x, z, rl * 1.16, y1 + 1.2 + hl, spire, 8, rm, rc, finial=finial)
        return y1 + 1.2 + hl + spire
    hl = r * (1.75 if crown == "lantern" else 2.1)
    if crown == "lantern":                                                      # panes that are lit at dusk, white pillars before them
        rl = r * 0.8
        cyl(b, x, z, rl, y1 + 1.2, y1 + 1.2 + hl, 8, PAINT, lit, top=False)
        for k in range(8):
            px, pz = F.P(math.tau * k / 8 + math.pi / 8, rl * 1.04, x, z)
            cyl(b, px, pz, r * 0.09, y1 + 1.2, y1 + 1.2 + hl, 5, wm, wc, top=False)
        _band(b, x, z, [(rl + 0.25, y1 + 1.2 + hl * 0.5), (rl + 0.25, y1 + 1.2 + hl * 0.5 + 0.5)], 8, wm, wc, math.pi / 8)
    else:                                                                       # a ring of pillars open to the sky's every side
        rl = r * 1.12
        for k in range(10):
            px, pz = F.P(math.tau * k / 10, rl, x, z)
            cyl(b, px, pz, r * 0.1, y1 + 1.2, y1 + 1.2 + hl, 6, wm, wc, top=False)
        K.merlons(b, x, z, ro, y1 + 1.0, 20, 1.5, wm, wc)
        c = (x, y1 + 1.2 + hl * 0.55, z)                                        # the king's sphere of rings, following the stars
        q = r * 0.52
        for tilt in (0.0, 1.05, 2.1):
            P = [(c[0] + q * math.cos(t), c[1] + q * math.sin(t) * math.cos(tilt) , c[2] + q * math.sin(t) * math.sin(tilt)) for t in (math.tau * k / 12 for k in range(12))]
            for k in range(12):
                beam(b, P[k], P[(k + 1) % 12], r * 0.035, PAINT, GOLDP)
        ico(b, c, r * 0.14, PAINT, GOLDP, jitter=0.0)
        cyl(b, x, z, r * 0.12, y1 + 1.2, c[1] - q, 6, wm, wc)
    yt = y1 + 1.2 + hl
    _band(b, x, z, [(rl * 0.98, yt), (rl + r * 0.36, yt), (rl + r * 0.36, yt + 0.9), (rl, yt + 1.5)], 8 if crown == "lantern" else 10, wm, wc, math.pi / 8 if crown == "lantern" else 0.0)
    if crown == "lantern":
        K.spire(b, x, z, rl * 1.14, yt + 1.2, spire, 8, rm, rc, finial=finial)
        return yt + 1.2 + spire
    K.dome(b, x, z, yt + 0.8, rl * 1.02, rl * 0.92, NUMT, n=10, drum=0.5, mat=rm, col=rc, wc=wc, lantern=False, wins=False)
    K.spire(b, x, z, r * 0.16, yt + rl * 0.9, spire, 5, PAINT, finial, finial=finial)
    return yt + rl + spire


_S = dict(walls=[W, mul(W, 0.95)], trim=W, roof_mat=PAINT, pitch=(32, 40), hip=0.6, chimney=0.3, dormer=0.1, win_w=1.8, win_h=3.2)
NUMT = Style(roofs=[(0.22, 0.28, 0.38), (0.18, 0.24, 0.33)], **_S)
ELFT = Style(roofs=[(0.1, 0.17, 0.175), (0.14, 0.21, 0.215)], **{**_S, "pitch": (44, 52), "hip": 0.2})


def petals(b, x, z, y, r, n, h, out, wm=WHITE, col=W):
    """The Elves' crowns: slender leaves of stone standing about a tower's head."""
    for k in range(n):
        g = Frame(x, y, z, math.tau * k / n)
        w = r * math.sin(math.pi / n) * 0.8
        for s in (-1, 1):
            b.face([g(0, 0, r + 0.35), g(s * w, h * 0.4, r + out * 0.3), g(0, h, r + out), g(0, h * 0.42, r + out * 0.62)], wm, mul(col, 1.02 if s > 0 else 0.94), d=g(s * 0.4, 0, 1) - g(0, 0, 0))
            b.face([g(0, 0, r), g(s * w, h * 0.4, r + out * 0.3 - 0.4), g(0, h, r + out), g(0, h * 0.42, r)], wm, mul(col, 0.84), d=g(0, 0, 0) - g(s * 0.4, 0, 1))


# ============================================================ the Tower Hills
def white_towers():
    """FR Prologue: "three Elf-towers of immemorial age" on the Tower Hills west of the Shire, that "shone far off in the moonlight", the
    tallest "furthest away, standing alone upon a green mound"; Elostirion, from which the Sea could be seen, where the palantír was kept.
    Three green knolls along a ridge, a tower in its ring of low wall on each, a stair and a path climbing between them. Original design."""
    b = B(743)
    rng = b.rng
    E = 190.0
    KN = ((-86, -6, 58, 44), (4, 4, 40, 38), (86, 10, 32, 36))                 # x, z, height, radius

    def raw(x, z):
        ridge = 12 * math.exp(-((z - 0.1 * x) / 46) ** 2) * (1 - smooth(100, 170, abs(x)))
        hills = 0.0
        for kx, kz, h_, r_ in KN:                                               # each knoll flattened at its head for the tower's court
            r = math.hypot(x - kx, z - kz)
            hills = max(hills, h_ * math.exp(-max(0.0, r - 15) ** 2 / (1.3 * r_ * r_)))
        flat = min(1.0, min(math.hypot(x - kx, z - kz) for kx, kz, _, _ in KN) / 30)
        return 2 + max(ridge, hills) + 3.5 * fbm(x, z, 40, 3, 2.0) * flat
    ground = faded(raw, -E, E, -E, E, 44)

    def paint(x, z, y, n):
        v = 0.9 + 0.14 * fbm(x, z, 30, 3, 4.0)
        if n.y < 0.6 + 0.1 * fbm(x, z, 22, 2, 5.0):
            return ROCKP, mul((0.6, 0.57, 0.5), (0.64 + 0.36 * n.y) * v)
        return GRASSP, mul((0.8, 0.88, 0.62), v)
    field(b, -E, E, -E, E, 62, 62, ground, paint, jitter=0.15)
    SIL = (0.4, 0.5, 0.56)
    PATH = (0.5, 0.45, 0.34)
    ST = (((8.4, 7.4, 44, "gallery"), (6.4, 5.7, 40, "gallery"), (4.9, 4.4, 26, None)), ((7.4, 6.5, 38, "gallery"), (5.5, 4.8, 36, None)), ((6.8, 6.0, 34, "gallery"), (5.0, 4.4, 28, None)))
    for i, ((x, z, h, r), stages) in enumerate(zip(KN, ST)):                     # Elostirion first
        y = ground(x, z) + LIFT
        top = great_tower(b, x, z, y, stages, n=12, wc=W, rc=SIL, crown="lantern", spire=30 - 5 * min(i, 1), face=0.25 if i == 0 else 0.0, rib=0.8, finial=GOLDP)
        petals(b, x, z, top - (30 - 5 * min(i, 1)) - stages[-1][1] * 1.75 - 1.4, stages[-1][1] * 1.4, 8, 5.2, 2.4)
        n = 14
        ring = [F.P(math.tau * (k + 0.5) / n, 19.5, x, z) for k in range(n)][::-1]
        for k in range(n):                                                       # the court's low wall, open to the path
            if k == n - 1:
                continue
            p, q = ring[k], ring[(k + 1) % n]
            K.wall_run(b, p, q, y - 1, y + 3.0, 1.3, NUMT, merlon=0, base=y - 9, string=False)
        for s in (-1, 1):
            px, pz = F.P(s * math.pi / n, 19.5, x, z)
            obox(b, Frame(px, y, pz, 0), -1, 1, -6, 5.2, -1, 1, WHITE, W)
            K.spire(b, px, pz, 1.5, y + 5.2, 3.2, 4, PAINT, SIL, finial=GOLDP)
        for a in (2.2, 4.1):                                                     # white-stemmed trees in the court
            px, pz = F.P(a, 14.6, x, z)
            tree(b, px, y, pz, 8.5, 3.4, (0.42, 0.56, 0.26), kind="round")
    for P_ in ([(34, -178), (26, -124), (40, -70), (58, -20), (70, 30), (86, 46), (86, 30)], [(70, 34), (40, 44), (14, 44), (4, 25)], [(8, 42), (-36, 50), (-66, 44), (-84, 28), (-86, 14)],
               [(86, 44), (120, 70), (186, 76)]):
        ribbon(b, F.chaikin(P_), 4.6, ground, PAINT, PATH, step=5)
    placed = 0
    for _ in range(420):
        x, z = rng.uniform(-E + 12, E - 12), rng.uniform(-E + 12, E - 12)
        if raw(x, z) > 15 or placed > 90 or rng.random() < 0.3 or abs(x - 30) < 14 and z < -60:
            continue
        tree(b, x, ground(x, z) + LIFT, z, rng.uniform(13, 19), rng.uniform(5, 7), rng.choice(GREENS), kind=rng.choice(("round", "round", "tall")))
        placed += 1
    b.ao = {"reach": 16}
    return b, (380, 380), 180


# ============================================================ Beleriand
def barad_nimras():
    """Silm ch. 14: Finrod "raised the tower of Barad Nimras to watch the western sea" upon the cape west of Eglarest. A rocky cape running
    out into the sea (+Z), the white tower at its end in three stages under a lantern, a walled court with a hall and lodgings behind it,
    steps down to a landing. Original design."""
    from beleriand_realms import _paint, _sea
    b = B(9303)
    rng = b.rng
    E, WL = 200.0, 2.0

    def raw(x, z):
        cape = (1 - smooth(40, 75, abs(x + 4 * math.sin(z / 30)))) * smooth(156, 104, z)
        land = smooth(40, -40, z)
        t = max(cape, land)
        y = 30 * t + 4 * fbm(x, z, 30, 3, 2.0) * smooth(0, 40, abs(math.hypot(x, z - 96) - 20))
        return y + (WL - 6 - y) * (1 - t)
    ground = faded(raw, -E, E, -E, E, 30)
    field(b, -E, E, -E, E, 48, 48, ground, _paint(rock=(0.42, 0.4, 0.35), steep=0.8, sand=(0.5, 0.45, 0.32), wl=WL), jitter=0.2)
    _sea(b, E, -E, WL)
    y = lambda x, z: ground(x, z) + LIFT                                         # noqa: E731
    TEAL = (0.05, 0.16, 0.165)
    tx, tz = 0, 96
    ty = y(tx, tz)
    top = great_tower(b, tx, tz, ty, ((10.5, 9.2, 46, "gallery"), (7.9, 7.0, 42, "gallery"), (6.0, 5.4, 26, None)), n=12, rc=TEAL, crown="lantern", spire=34, face=math.pi, rib=0.95)
    petals(b, tx, tz, top - 34 - 5.4 * 1.75 - 1.4, 5.4 * 1.42, 8, 6, 2.8)
    ring = [(34, 66), (38, 26), (24, -6), (-24, -6), (-38, 26), (-34, 66), (-26, 100), (-16, 118), (16, 118), (26, 100)][::-1]
    K.wall_loop(b, ring, y, 8, 3, ELFT, closed=True, tower_r=4.4, tower_h=14, roof=TEAL, merlon=5, foot=12, n=8, skip=(5,), slits=0)
    K.gatehouse(b, Frame(0, y(0, -6), -6, math.pi), 30, 15, ELFT, depth=9, tower_r=5, arch_w=8, roof=TEAL)
    K.hall(b, Frame(-15, y(-15, 40), 42, math.pi / 2), 13, 28, 11, ELFT, lantern=True, rc=TEAL)
    for px, pz, yaw in ((20, 22, -math.pi / 2), (22, 44, -math.pi / 2)):
        K.house(b, Frame(px, y(px, pz), pz, yaw), 16, 10, 8, ELFT)
    K.fountain_(b, 4, y(4, 30), 28, 3.4, ELFT, mat=WHITE)
    K.pave(b, [(0, -14), (4, -60), (-8, -110), (0, -196)], 7, y, (0.5, 0.45, 0.35))
    for k in range(16):                                                          # the stair down the cape's flank to the landing
        t = k / 15
        x, z = 36 + 34 * t, 60 - 26 * t
        obox(b, Frame(x, WL + 1 + (ty - WL - 3) * (1 - t), z, 0.65), -3.4, 3.4, -10, 1.4, -1.8, 1.8, WHITE, mul(W, 0.86 - 0.05 * (k % 2)))
    obox(b, Frame(78, WL + 1.6, 28, 0.65), -9, 14, -7, 0, -6, 6, WHITE, mul(W, 0.84))
    F.swan_ship(b, 100, WL - 0.4, 22, 0.4, 26, F.Elf(trim=PAINT, trim_col=GOLDP), sail=False)
    for _ in range(46):
        x, z = rng.uniform(-E + 10, E - 10), rng.uniform(-E + 10, 0)
        if abs(x) < 40 and z > -28 or abs(x) < 12 or ground(x, z) < WL + 4:
            continue
        tree(b, x, y(x, z) - LIFT, z, rng.uniform(12, 17), rng.uniform(4, 6), rng.choice(GREENS))
    b.ao = {"reach": 16}
    return b, (300, 360), 190


def tower_elven():
    """A white watch-tower of the Noldor or the Falathrim (Silm ch. 14: such as Barad Nimras): a tall slender tower in two stages on a rocky
    knoll, a walled court with a gate, a hall and a house at its foot. Original design."""
    b = B(9102)
    rng = b.rng
    E = 110.0

    def raw(x, z):
        r = math.hypot(x, z / 1.1)
        return 2 + 24 * (1 - smooth(46, 98, r)) ** 1.1 + 4 * fbm(x, z, 25, 3, 2.0) * smooth(30, 60, r)
    ground = faded(raw, -E, E, -E, E, 24)

    def paint(x, z, y, n):
        v = 0.9 + 0.12 * fbm(x, z, 24, 3, 4.0)
        if n.y < 0.78:
            return PAINT, mul((0.36, 0.34, 0.29), (0.6 + 0.4 * n.y) * v)
        return GRASSP, mul((0.72, 0.82, 0.56), v)
    field(b, -E, E, -E, E, 40, 40, ground, paint, jitter=0.2)
    y = lambda x, z: ground(x, z) + LIFT                                         # noqa: E731
    TEAL = (0.075, 0.13, 0.135)
    top = great_tower(b, 0, -14, y(0, -14), ((8.2, 7.2, 42, "gallery"), (6.2, 5.4, 38, None)), n=12, rc=TEAL, crown="lantern", spire=30, face=0.0, rib=0.85)
    petals(b, 0, -14, top - 30 - 5.4 * 1.75 - 1.4, 5.4 * 1.42, 8, 6, 2.8)
    ring = [F.P(math.tau * (k + 0.5) / 8, 44, 0, 0) for k in range(8)][::-1]
    K.wall_loop(b, ring, y, 7, 2.6, ELFT, closed=True, tower_r=4, tower_h=13, roof=TEAL, merlon=5, foot=8, n=8, skip=(7,), slits=0)
    K.gatehouse(b, Frame(0, y(0, 40), 40.6, 0), 26, 14, ELFT, depth=8, tower_r=4.6, arch_w=7, roof=TEAL)
    K.hall(b, Frame(-23, y(-23, 14), 12, 0.35), 11, 22, 9, ELFT, porch=False, rc=TEAL)
    K.house(b, Frame(24, y(24, 14), 14, -math.pi / 2), 16, 10, 8, ELFT)
    K.pave(b, [(0, 50), (6, 74), (-4, 104)], 6, y, (0.5, 0.45, 0.35))
    for _ in range(26):
        a, r = rng.uniform(0, math.tau), rng.uniform(62, 100)
        x, z = F.P(a, r)
        if abs(x) < 12 and z > 0:
            continue
        tree(b, x, y(x, z) - LIFT, z, rng.uniform(11, 16), rng.uniform(4, 6), rng.choice(GREENS))
    b.ao = {"reach": 14}
    return b, (220, 220), 140


# ============================================================ Númenor
def calmindon():
    """UT 'Aldarion and Erendis': Tol Uinen, the small isle in the Bay of Rómenna; on it Aldarion raised the tower Calmindon, the Light-tower.
    The isle's rocky crown (the map draws the isle and the bay, and sails the ships about it): grey crags and a green top; on it the tall
    white tower in three stages, two galleries about it, its great lantern under a dome of sea-blue lit at night; the keepers' house in a
    walled garth; a stair winding down to the quay, a ship moored there. Original design."""
    b = B(9651)
    rng = b.rng
    R, WL = 165.0, 2.0
    TX, TZ = -6.0, -18.0

    def shore(a):
        return 108 * (1 + 0.1 * math.sin(3 * a + 0.4) + 0.06 * math.sin(7 * a + 1.3) + 0.03 * math.sin(13 * a))

    def isle(x, z):
        r = math.hypot(x, z)
        s = shore(math.atan2(z, x))
        t = r / s
        d = math.hypot(x - TX, z - TZ)
        top = 24 + 5 * fbm(x, z, 40, 3, 2.0) * smooth(26, 44, d) + 6 * (1 - smooth(30, 62, d))
        y = top * (1 - smooth(0.62, 0.86, t) * 0.55) - (top * 0.45 + 2) * smooth(0.84, 1.0, t)
        y -= 6 * fbm(x, z, 14, 2, 7.0) * smooth(0.7, 0.95, t)
        return y + (-16 - y) * smooth(1.0, 1.25, t)

    def paint(x, z, y, n):
        v = 0.9 + 0.12 * fbm(x, z, 20, 3, 4.0)
        if y < WL + 1.6:
            return ROCK, mul((0.56, 0.54, 0.49), v)
        if n.y < 0.84 + 0.08 * fbm(x, z, 16, 2, 3.0):
            return ROCK, mul((0.74, 0.71, 0.64), (0.62 + 0.38 * n.y) * v)
        return GRASSP, mul((0.68, 0.76, 0.48), v)
    radial(b, 0, 0, R, 0, 64, isle, paint, skirt=-18.0, rings=[0, 10, 22, 36, 50, 64, 76, 86, 94, 102, 110, 118, 128, 140, R])
    y = lambda x, z: isle(x, z) + LIFT                                          # noqa: E731
    SEA_ = (0.12, 0.26, 0.4)
    ty = y(TX, TZ)
    great_tower(b, TX, TZ, ty, ((12.5, 10.6, 38, "gallery"), (9.2, 7.9, 34, "band"), (7.2, 6.4, 20, "gallery"), (6.0, 6.0, 5, None)), n=12, rc=SEA_, crown="lantern", spire=20, face=0.0, rib=1.1)
    # the garth and the keepers' house
    n = 14
    ring = [F.P(math.tau * (k + 0.5) / n, 38, TX, TZ) for k in range(n)][::-1]
    for k in range(n - 1):
        p, q = ring[k], ring[(k + 1) % n]
        lo = min(y(*p), y(*q))
        K.wall_run(b, p, q, lo, max(y(*p), y(*q)) + 4.4, 1.8, NUMT, merlon=5, mh=1.8, base=lo - 8, string=False)
    for px, pz in ring:
        K.round_tower(b, px, pz, 2.3, y(px, pz), 6.6, NUMT, roof=None, n=8, slits=0) if ring.index((px, pz)) % 3 == 0 else None
    K.house(b, Frame(TX + 27, y(TX + 27, TZ - 4), TZ - 4, -math.pi / 2), 22, 11, 9, NUMT, hipped=True)
    K.house(b, Frame(TX - 27, y(TX - 27, TZ + 2), TZ + 2, math.pi / 2), 15, 9, 7, NUMT, hipped=True)
    for a in (0.6, -0.6, 2.6, 3.6, 3.1):
        px, pz = F.P(a, 32, TX, TZ)
        K.green(b, px, y(px, pz), pz, 7)
    # the stair winding down to the quay
    pts = [(TX + 1, TZ + 38), (8, 34), (22, 52), (18, 72), (4, 88), (0, 106)]
    steps = []
    for (ax, az), (bx, bz) in zip(pts[:-1], pts[1:]):
        steps += [(ax + (bx - ax) * t / 5, az + (bz - az) * t / 5) for t in range(5)]
    for k, (x, z) in enumerate(steps):
        x2, z2 = steps[min(k + 1, len(steps) - 1)]
        yaw = math.atan2(x2 - x, z2 - z) if k + 1 < len(steps) else 0.0
        obox(b, Frame(x, max(isle(x, z), WL + 1), z, yaw), -3.6, 3.6, -6, 1.5, -2.4, 2.4, WHITE, mul(W, 0.84 + 0.05 * (k % 2)))
    obox(b, Frame(0, WL + 2.4, 118, 0), -7, 7, -9, 0, -14, 16, WHITE, mul(W, 0.86))
    for s in (-1, 1):
        obox(b, Frame(s * 6, WL + 2.4, 132, 0), -0.9, 0.9, 0, 3.4, -0.9, 0.9, WHITE, W)
        obox(b, Frame(s * 6, WL + 5.8, 132, 0), -0.6, 0.6, 0, 1.2, -0.6, 0.6, PAINT, PANE)
    for k in range(18):
        a = rng.uniform(0, math.tau)
        d = shore(a) * rng.uniform(0.9, 1.04)
        x, z = d * math.cos(a), d * math.sin(a)
        if abs(x) < 16 and z > 60:
            continue
        ico(b, (x, isle(x, z) + 1, z), rng.uniform(3, 7), ROCK, (0.6, 0.58, 0.53), squash=(1.1, 0.7, 1), jitter=0.22)
    for _ in range(60):
        a, d = rng.uniform(0, math.tau), rng.uniform(42, 92)
        x, z = d * math.cos(a), d * math.sin(a)
        if math.hypot(x - TX, z - TZ) < 46 or isle(x, z) < 14 or (abs(x) < 32 and z > 14):
            continue
        tree(b, x, isle(x, z), z, rng.uniform(10, 15), rng.uniform(4, 5.5), rng.choice([(0.22, 0.36, 0.22), (0.2, 0.32, 0.2), (0.25, 0.4, 0.24)]), kind="cone")
    b.ao = {"reach": 16}
    return b, (2 * R, 2 * R), 150


def _court(b, y, r, n, S, h, roof, gate=(26, 14, 4.6, 7), tr=4.0, th=13):
    ring = [F.P(math.tau * (k + 0.5) / n, r) for k in range(n)][::-1]
    K.wall_loop(b, ring, y, h, 2.8, S, closed=True, tower_r=tr, tower_h=th, roof=roof, merlon=5, foot=9, n=8, skip=(n - 1,), slits=0)
    zg = r * math.cos(math.pi / n)
    K.gatehouse(b, Frame(0, y(0, zg), zg, 0), gate[0], gate[1], S, depth=9, tower_r=gate[2], arch_w=gate[3], roof=roof)


def oromet():
    """UT 'The Line of Elros'; Akallabêth: the hill of Oromet near Andúnië and the western shores, where Tar-Minastir built a high tower to gaze
    westward; long after, Tar-Palantir went up to it often, hoping to see Eressëa or a ship out of the West. A green hill with a rocky crown,
    a road winding up it; a walled court with its gate, a hall and lodgings; the tall white tower in three stages, a great balcony thrust out
    toward the West (the front, +Z), a battled walk at its head and a slender spire. Original design."""
    b = B(9681)
    rng = b.rng
    E = 220.0

    def raw(x, z):
        r = math.hypot(x, z)
        return 62 * (1 - smooth(44, 182, r)) ** 1.35 + 4 * fbm(x, z, 40, 3, 2.0) * smooth(40, 80, r)
    ground = faded(raw, -E, E, -E, E, 30)

    def paint(x, z, y, n):
        v = 0.9 + 0.12 * fbm(x, z, 26, 3, 4.0)
        if n.y < 0.8 and math.hypot(x, z) < 130 or 46 < math.hypot(x, z) < 74 and fbm(x, z, 20, 2, 8.0) > 0.16:
            return ROCK, mul((0.7, 0.67, 0.6), (0.6 + 0.4 * n.y) * v)
        return GRASSP, mul((0.7, 0.8, 0.5), v)
    field(b, -E, E, -E, E, 50, 50, ground, paint, jitter=0.15)
    y = lambda x, z: ground(x, z) + LIFT                                         # noqa: E731
    for k in range(9):
        a = math.tau * k / 9 + 0.35
        x, z = F.P(a, 58)
        if z > 40:
            continue
        ico(b, (x, ground(x, z) - 1, z), rng.uniform(6, 11), ROCK, (0.62, 0.59, 0.53), squash=(1.3, 0.8, 1), jitter=0.24)
    pts = [(10, 214), (-34, 176), (34, 136), (-30, 100), (10, 72), (0, 50)]
    ribbon(b, F.chaikin(pts), 6.5, ground, PAINT, (0.52, 0.47, 0.37), step=7)
    RF = (0.17, 0.23, 0.34)
    _court(b, y, 45, 12, NUMT, 8, RF, (30, 15, 5, 8))
    ty = y(0, -8)
    great_tower(b, 0, -8, ty, ((11, 9.4, 48, "gallery"), (8.1, 7.1, 46, "gallery"), (6.0, 5.4, 24, None)), n=12, rc=RF, crown="walk", spire=32, face=0.0, rib=1.0)
    yb = ty + 3.4 + 48 + 0.9 + 46 * 0.56                                         # the westward balcony, on corbels, half-way up the middle stage
    fz = -8 + 7.6
    obox(b, Frame(0, yb, fz, 0), -5.6, 5.6, -0.8, 1.0, -1, 8.5, WHITE, mul(W, 1.02), bottom=True)
    for u in (-4.4, 0, 4.4):
        b.face([(u, yb - 8, fz), (u, yb - 0.7, fz), (u, yb - 0.7, fz + 8)], WHITE, mul(W, 0.9), d=(1, 0, 0))
        b.face([(u - 1, yb - 8, fz), (u - 1, yb - 0.7, fz), (u - 1, yb - 0.7, fz + 8)], WHITE, mul(W, 0.9), d=(-1, 0, 0))
        b.face([(u - 1, yb - 8, fz), (u, yb - 8, fz), (u, yb - 0.7, fz + 8), (u - 1, yb - 0.7, fz + 8)], WHITE, mul(W, 0.8), d=(0, -1, 1))
    for u0, u1, w0, w1 in ((-5.6, -5.0, 0, 8.5), (5.0, 5.6, 0, 8.5), (-5.6, 5.6, 7.9, 8.5)):
        obox(b, Frame(0, yb, fz, 0), u0, u1, 1.0, 3.2, w0, w1, WHITE, W)
    K.deep_gate(b, Frame(0, yb + 1, fz + 0.1, 0), 1.7, 8, "arch", 1, 1.0, 0.8, WHITE, W)
    K.hall(b, Frame(-28, y(-28, -2), -4, 0.0), 11, 26, 10, NUMT, porch=True, rc=RF)
    for px, pz, yaw in ((29, 6, -math.pi / 2), (27, -14, -math.pi / 2 + 0.3)):
        K.house(b, Frame(px, y(px, pz), pz, yaw), 15, 10, 8, NUMT, hipped=True)
    for a in (0.5, -0.5, 2.7, 3.5):
        px, pz = F.P(a, 33)
        K.cypress(b, px, y(px, pz), pz, 11)
    n = 0
    for _ in range(260):
        x, z = rng.uniform(-E + 15, E - 15), rng.uniform(-E + 15, E - 15)
        if math.hypot(x, z) < 92 or n > 64 or min(math.hypot(x - px, z - pz) for px, pz in pts) < 15:
            continue
        tree(b, x, ground(x, z), z, rng.uniform(14, 20), rng.uniform(5, 7), rng.choice(GREENS))
        n += 1
    b.ao = {"reach": 16}
    return b, (2 * E, 2 * E), 200


def tower_of_meneldur():
    """UT 'A Description of Númenor'; 'Aldarion and Erendis': in the north of the Forostar, near Sorontil, Tar-Meneldur, a watcher of the
    stars, built a tall tower from which he could observe the motions of the heavens. A crag on the rocky moor; the grey-white tower in three
    stages, at its head an open room of pillars under a dome, the king's sphere of golden rings within; a walled court with the king's
    lodging. Original design."""
    from numenor_pieces import PINES, _paint
    b = B(9691)
    rng = b.rng
    E = 200.0

    def raw(x, z):
        r = math.hypot(x, z)
        return 42 * (1 - smooth(42, 156, r)) ** 1.2 + 9 * fbm(x, z, 30, 3, 3.0) * smooth(36, 70, r) - 0.08 * z * smooth(40, 90, r)
    ground = faded(raw, -E, E, -E, E, 24)
    field(b, -E, E, -E, E, 48, 48, ground, _paint(rock=(0.34, 0.32, 0.3), grass=(0.265, 0.265, 0.045), steep=0.78, rock_mat=ROCK, grass_mat=PAINT), jitter=0.2)
    y = lambda x, z: ground(x, z) + LIFT                                         # noqa: E731
    GW = (0.93, 0.92, 0.88)
    NIGHT = (0.1, 0.14, 0.28)                                                    # domes and roofs the blue of the sky after sunset
    S = Style(roofs=[NIGHT, mul(NIGHT, 0.85)], **{**_S, "walls": [GW, mul(GW, 0.94)], "trim": GW})
    ty = y(0, -6)
    top = great_tower(b, 0, -6, ty, ((11, 9.4, 42, "gallery"), (8.2, 7.2, 36, "band"), (6.6, 6.2, 18, None)), n=12, wc=GW, rc=NIGHT, crown="open", spire=9, face=0.0, rib=1.0)
    for k in range(10):                                                          # stars of gilding on the dome
        a, e = rng.uniform(0, math.tau), rng.uniform(0.3, 1.1)
        r = 6.2 * 1.12 * 1.06
        c = (r * math.cos(e) * math.sin(a), top - 9 - r + r * 0.92 * math.sin(e), -6 + r * math.cos(e) * math.cos(a))
        ico(b, c, 0.42, PAINT, STAR, jitter=0.0)
    _court(b, y, 42, 12, S, 7, NIGHT, (27, 14, 4.6, 7.5))
    K.court_house(b, Frame(-26, y(-26, 0), 0, math.pi / 2), 24, 18, 8, S, wing=6, rc=NIGHT)
    K.house(b, Frame(26, y(26, 4), 4, -math.pi / 2), 18, 10, 8, S)
    ribbon(b, F.chaikin([(0, 46), (12, 84), (-10, 130), (0, 194)]), 6, ground, PAINT, (0.42, 0.38, 0.29), step=8)
    for _ in range(80):
        x, z = rng.uniform(-E + 15, E - 15), rng.uniform(-E + 15, E - 15)
        if math.hypot(x, z) < 60 or abs(x) < 18 and z > 0:
            continue
        if rng.random() < 0.6:
            tree(b, x, ground(x, z), z, rng.uniform(16, 22), rng.uniform(4, 5.5), rng.choice(PINES), kind="cone")
        else:
            ico(b, (x, ground(x, z) + 1, z), rng.uniform(3, 7), ROCK, (0.46, 0.44, 0.4), squash=(1, 0.7, 1), jitter=0.22)
    b.ao = {"reach": 16}
    return b, (2 * E, 2 * E), 165
