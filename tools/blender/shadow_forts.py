"""The Shadow's strong places for the atlas, built with city_kit.py's yard and tools of their own: Dol Guldur, Carn Dûm, the
Tower of Cirith Ungol, Durthang, the Black Gate, and the kit of orc-holds. Black stone and iron, battered walls, finned
towers under clawed crowns, red-lit slits. Designs of our own from the text (cited in each docstring and in the
catalog); nothing is copied from films, games or paintings."""
import math

import city_kit as K
import make_map_free as F
from city_kit import Style, pane
from make_map_free import (B, Frame, P, PAINT, ROCKP, WHITE, beam, circle, cone, cyl, fbm, field, mul, obox, prism, radial,  # noqa: F401
                           revolve, ribbon, smooth)

GLOW = F.GLOW
FIRE = (1.0, 0.34, 0.07)             # watch-fires, forges, the light in the slits
IRON = (0.014, 0.012, 0.012)          # (iron and roofs are paint: a piece may hold four materials)
PIT = (0.03, 0.025, 0.025)
BLACK = Style(walls=[(0.046, 0.043, 0.045), (0.037, 0.035, 0.037), (0.058, 0.053, 0.053)], roof_mat=PAINT, roofs=[(0.026, 0.021, 0.02), (0.02, 0.017, 0.017), (0.036, 0.022, 0.017)],
              trim=(0.054, 0.05, 0.052), pitch=(50, 62), hip=0.5, chimney=0.35, dormer=0.0, front=0.5, door=PIT, glass=(0.05, 0.03, 0.025), finial=IRON)
OLD = Style(walls=[(0.135, 0.124, 0.11), (0.11, 0.1, 0.09)], roof_mat=PAINT, roofs=[(0.032, 0.026, 0.024), (0.045, 0.03, 0.022)], trim=(0.14, 0.128, 0.113), pitch=(42, 52), hip=0.4,
            chimney=0.3, dormer=0.0, door=PIT, glass=(0.05, 0.03, 0.025), finial=IRON)          # Gondor's work, blackened by the smokes of Mordor


def _dive(v, deep=18.0):
    """A ground's height, sunk under the map's own land where it has run out: no disc's rim shows on a slope."""
    return v if v > 3 else -deep + (deep + 3) * smooth(-3, 3, v)


def claw(b, x, y, z, ox, oz, h, w, out, tip, mat=PAINT, col=IRON, back=2.0):
    """A crooked spike on a tower's rim: it leans out by `out` (of its height), then its point turns to `tip`."""
    tx, tz = -oz * w / 2, ox * w / 2
    k0, k1 = (x, y, z), (x + ox * h * out, y + h * 0.5, z + oz * h * out)
    k2 = (x + ox * h * tip, y + h, z + oz * h * tip)
    bk = w * back * 0.5
    b0 = (x - ox * bk, y, z - oz * bk)
    b1 = (k1[0] - ox * bk * 0.8, k1[1] + h * 0.06, k1[2] - oz * bk * 0.8)
    L = lambda p, s: (p[0] + tx * s, p[1], p[2] + tz * s)                     # noqa: E731
    b.face([L(k0, 1), L(k0, -1), L(k1, -0.75), L(k1, 0.75)], mat, mul(col, 1.15), d=(ox, 0.1, oz))
    b.face([L(k1, 0.75), L(k1, -0.75), k2], mat, mul(col, 1.15), d=(ox, 0.1, oz))
    for s in (-1, 1):
        b.face([L(k0, s), L(k1, 0.75 * s), b1, b0], mat, mul(col, 0.95), d=(tx * s, 0, tz * s))
        b.face([L(k1, 0.75 * s), k2, b1], mat, mul(col, 0.95), d=(tx * s, 0, tz * s))


def fire(b, x, y, z, r=2.0):
    """A brazier: an iron basket, a flame of two tongues."""
    revolve(b, x, y, z, [(r * 0.35, 0), (r * 0.4, r * 0.7), (r, r * 1.3), (r * 0.8, r * 1.3)], 5, PAINT, IRON)
    revolve(b, x, y + r * 1.2, z, [(r * 0.8, 0), (r * 0.62, r * 0.9), (0, r * 2.5)], 5, GLOW, FIRE, shade=0.0)


def slit(b, x, z, r, y, th, w=1.6, h=5.0, n=8, ph=None, lit=True):
    """A lit slit on the face of an n-sided tower of radius r that looks toward th (from +Z toward +X)."""
    c = math.cos(math.pi / n)
    fr = Frame(x + r * c * math.sin(th), y, z + r * c * math.cos(th), th)
    pane(b, lambda s, yy, o: fr(s, yy, o), 0, -0.6, w * 1.8, h * 1.25, "arch", 0.3, PIT)
    if lit:
        pane(b, lambda s, yy, o: fr(s, yy, o), 0, 0, w, h, "arch", 0.55, FIRE, GLOW)


def black_tower(b, x, z, r, y0, h, S=BLACK, n=8, roof=None, claws=True, fins=4, lit=3, crown=1.3, foot=8.0, fire_=False, top=None):
    """A tower of the Shadow: battered foot, fins up its corners, a crown that spreads and bristles with claws, an iron
    spire within (`roof`: its height) or a fire. Returns the height of its rim."""
    wc, rng = b.rng.choice(S.walls), b.rng
    ph = math.pi / 2 - math.pi / n                                            # (faces look along multiples of tau / n from +Z)
    Y = y0 + h
    prof = [(r * 1.28, y0 - foot), (r * 1.06, y0 + h * 0.18), (r * 0.9, Y - r * 0.9), (r * crown, Y), (r * crown, Y + r * 0.3)]
    revolve(b, x, 0, z, prof, n, S.wall_mat, wc, phase=ph, shade=0.12)
    top_y = Y + r * 0.3
    b.face([(px, top_y, pz) for px, pz in circle(x, z, r * crown, n, math.pi / n)], S.wall_mat, mul(wc, 0.8), d=(0, 1, 0))
    for i in range(n):
        th = math.tau * (i + 0.5) / n
        ox, oz = math.sin(th), math.cos(th)
        if fins and i % (n // fins) == 0:                                     # a fin, ending in a spike below the crown
            w = r * 0.3
            hf = h * 0.62
            q = lambda rr, y, s: (x + ox * rr - oz * w / 2 * s, y, z + oz * rr + ox * w / 2 * s)      # noqa: E731
            r0, r1 = r * 1.75, r * 1.12
            b.face([q(r0, y0 - foot, -1), q(r0, y0 - foot, 1), q(r1, y0 + hf, 1), q(r1, y0 + hf, -1)], S.wall_mat, mul(wc, 1.12), d=(ox, 0.2, oz))
            for s in (-1, 1):
                b.face([q(r0, y0 - foot, s), q(r1, y0 + hf, s), q(r * 0.8, y0 + hf, s), q(r * 0.8, y0 - foot, s)], S.wall_mat, mul(wc, 0.9), d=(-oz * s, 0, ox * s))
            claw(b, x + ox * r1 * 0.98, y0 + hf, z + oz * r1 * 0.98, ox, oz, r * 0.8, w, 0.25, 0.1)
        if claws:
            claw(b, x + ox * r * crown * 0.98, top_y - 0.3, z + oz * r * crown * 0.98, ox, oz, r * (1.0 + 0.35 * (i % 2)), r * 0.34, 0.22, -0.06)
    for i in range(lit):
        for j in range(n // 2):
            if rng.random() < 0.72:
                th = math.tau * (2 * j + (i % 2)) / n
                yy = y0 + h * (0.28 + 0.5 * i / max(1, lit))
                rr = r * (1.06 + (0.9 - 1.06) * (yy - y0 - h * 0.18) / (h * 0.82 - r * 0.9 + 1e-6)) + 0.1
                slit(b, x, z, rr, yy, th, max(1.1, r * 0.13), max(3.2, r * 0.42), n, lit=not getattr(S, "dead", False) and rng.random() < 0.7)
    if roof:
        cyl(b, x, z, r * 0.95, top_y, top_y + r * 0.6, n, S.wall_mat, mul(wc, 0.95), top=False)
        K.spire(b, x, z, r * 1.02, top_y + r * 0.6, roof, n, PAINT, rng.choice(S.roofs), flare=0.2, finial=IRON)
    elif fire_:
        fire(b, x, top_y, z, r * 0.32)
    return top_y


def black_wall(b, p, q, y0, h, thick, S=BLACK, spikes=16.0, base=None, pier=18.0, slits=0.0, merlon=6.5):
    """A stretch of battered wall, its outside on wall_run's outer side, iron claws leaning out from its walk."""
    K.wall_run(b, p, q, y0, y0 + h, thick, S, wc=S.trim, base=base, merlon=merlon, pier=pier, batter=2.0, slits=slits, ends=False, mh=3.2)
    L = math.hypot(q[0] - p[0], q[1] - p[1])
    tx, tz = (q[0] - p[0]) / L, (q[1] - p[1]) / L
    nx, nz = tz, -tx                                                          # outward
    k = int(L / spikes) if spikes else 0
    for i in range(k):
        s = L * (i + 0.5) / k
        x, z = p[0] + tx * s + nx * thick * 0.52, p[1] + tz * s + nz * thick * 0.52
        claw(b, x, y0 + h - 3, z, nx, nz, 9.5, 1.7, 0.42, 0.62)


def black_ring(b, pts, y, h, thick, S=BLACK, tower=None, skip=(), base=None, **kw):
    for i in range(len(pts)):
        if i not in skip:
            black_wall(b, pts[i], pts[(i + 1) % len(pts)], y, h, thick, S, base=base, **kw)
    if tower:
        for i, (x, z) in enumerate(pts):
            tower(i, x, z)


def black_gate(b, f, W, H, S=BLACK, tr=11.0, th=1.5, arch=(6.0, 20.0), roof=None, glow=True, base=-12.0):
    """A gate-house: two clawed towers, a deep pointed arch between them shut with an iron grate, fire behind it."""
    wc = S.trim
    y = K._yaw(f)
    t = W / 2 - tr * 0.6
    obox(b, f, -t, t, base, H, -10, 8, S.wall_mat, wc)
    obox(b, f, -t, t, H, H + 6, -11.5, 9.5, S.wall_mat, mul(wc, 1.05), bottom=True)
    c = f(0, 0, 0)
    g = Frame(*f(0, 0.4, 8.0), y)
    K.deep_gate(b, g, arch[0], arch[1], "arch", rings=3, step=1.9, depth=4.2, mat=S.wall_mat, col=mul(wc, 1.12), dark=PIT)
    if glow:                                                                  # firelight low in the arch behind the bars
        pane(b, lambda s, yy, o: g(s, yy, o), 0, 0, arch[0] * 1.7, arch[1] * 0.42, "arch", 0.5, mul(FIRE, 0.6), GLOW)
    for i in range(5):
        u = -arch[0] * 0.8 + arch[0] * 0.4 * i
        obox(b, g, u - 0.35, u + 0.35, 0, arch[1] * (0.93 - 0.3 * abs(i - 2) / 2), 0.7, 1.2, PAINT, IRON)
    for v in (0.2, 0.45, 0.66):
        obox(b, g, -arch[0] * 0.95, arch[0] * 0.95, arch[1] * v, arch[1] * v + 0.7, 0.7, 1.25, PAINT, IRON, bottom=True)
    out = f(0, 0, 1) - f(0, 0, 0)
    for i in range(4):                                                        # claws over the arch
        q = f(-t * 0.62 + t * 1.24 * i / 3, H + 5.5, 9.0)
        claw(b, q.x, q.y, q.z, out.x, out.z, 12, 2.2, 0.3, 0.35)
    for s in (-1, 1):
        q = f(s * W / 2, 0, 0)
        black_tower(b, q.x, q.z, tr, q.y, H * th, S, roof=roof, foot=-base, fire_=roof is None)
    return c


def hovels(b, S, n, place, y_fn, plots, W=(9, 14), D=(8, 11), H=(6, 11)):
    """Orc-dens, smithies and barracks thrown up within the walls: squat black houses, some with a forge's light."""
    rng = b.rng
    for _ in range(n):
        x, z, yaw = place()
        w, d, h = rng.uniform(*W), rng.uniform(*D), rng.uniform(*H)
        if not plots.take(x, z, w + 1.5, d + 1.5, yaw):
            continue
        f = Frame(x, y_fn(x, z), z, yaw)
        K.house(b, f, w, d, h, S, every=0.35, wins=(True, False, False, False), door=True)
        if rng.random() < 0.45:
            pane(b, lambda s, y, o: f(s, y, d / 2 + o), 0, 0, 3.4, 4.6, "arch", 0.45, mul(FIRE, 0.8), GLOW)


def crags(b, n, ring, y_fn, size=(7, 16), h=(6, 20), col=(0.141, 0.148, 0.154), ok=None, base=-14):
    rng = b.rng
    for _ in range(n):
        a = rng.uniform(0, math.tau)
        x, z = P(a, rng.uniform(*ring))
        if ok is not None and not ok(x, z):
            continue
        r, hh = rng.uniform(*size), rng.uniform(*h)
        y = y_fn(x, z)
        k = 6
        pts = [(x + r * rng.uniform(0.7, 1.2) * math.cos(math.tau * i / k), z + r * rng.uniform(0.7, 1.2) * math.sin(math.tau * i / k)) for i in range(k)]
        mid = [(x + (px - x) * 0.55 + rng.uniform(-1, 1), y + hh * rng.uniform(0.5, 0.75), z + (pz - z) * 0.55) for px, pz in pts]
        tip = (x + rng.uniform(-3, 3), y + hh, z + rng.uniform(-3, 3))
        for i in range(k):
            j = (i + 1) % k
            c = mul(col, rng.uniform(0.8, 1.15))
            b.face([(pts[i][0], y + base, pts[i][1]), (pts[j][0], y + base, pts[j][1]), mid[j], mid[i]], ROCKP, c, away=(x, y, z))
            b.face([mid[i], mid[j], tip], ROCKP, mul(c, 1.12), away=(x, y - hh, z))


# ------------------------------------------------------------ the places
def dol_guldur():
    """The Hobbit ch. 7, LotR Appendix A and B, UT: the Necromancer's fortress on the summit of Amon Lanc, the Naked Hill of southern
    Mirkwood (the hill is the atlas's landform: its level top is y = 0): two rings of walls and clawed towers, dens and
    pits between them, the great keep propped by black fins, its tower bristling over the forest."""
    b = B(206)
    rng = b.rng
    S = BLACK
    n = 9
    outer = [P(math.tau * (i + 0.5) / n, 152) for i in range(n)][::-1]
    gate = next(i for i in range(n) if abs(outer[i][0] + outer[(i + 1) % n][0]) < 1 and outer[i][1] > 0)
    K.plate(b, outer[::-1], 0.4, ROCKP, (0.113, 0.117, 0.121), skirt=-22, cells=26)
    black_ring(b, outer, 0, 32, 9, S, skip=(gate,), base=-22, slits=26,
               tower=lambda i, x, z: black_tower(b, x, z, 11.5, 0, 56 + 6 * (i % 3), S, n=6, roof=30, foot=22))
    p, q = outer[gate], outer[(gate + 1) % n]
    gz = (p[1] + q[1]) / 2
    black_wall(b, p, (math.copysign(24, p[0]), gz), 0, 32, 9, S, base=-22, spikes=12)
    black_wall(b, (math.copysign(24, q[0]), gz), q, 0, 32, 9, S, base=-22, spikes=12)
    black_gate(b, Frame(0, 0, gz, 0), 50, 42, S, tr=12.5, arch=(7, 25), roof=34, base=-22)
    inner = [P(math.tau * (i + 0.5) / 6 + 0.2, 94) for i in range(6)][::-1]
    K.plate(b, inner[::-1], 12, ROCKP, (0.094, 0.101, 0.105), skirt=-4, skirt_col=(0.141, 0.148, 0.154), cells=26)
    black_ring(b, inner, 12, 26, 8, S, base=0, skip=(), tower=lambda i, x, z: black_tower(b, x, z, 10, 12, 74 + 9 * (i % 2), S, n=6, roof=34, foot=14))
    plots = K.Plots()
    plots.add(0, gz - 26, 16, 60, 0)

    def spot():
        a = rng.uniform(0, math.tau)
        r = rng.choice((112, 130))
        x, z = P(a, r)
        return x, z, a + (math.pi if r > 120 else 0)
    hovels(b, S, 90, spot, lambda x, z: 0.4, plots)
    for i in range(7):                                                        # fires in the ward
        x, z = P(math.tau * i / 7 + 0.3, 121)
        fire(b, x, 0.4, z, 2.6)
    # ---- the keep: eight-sided, in three leaps, propped by eight great fins
    ph = math.pi / 8
    prof = [(62, -4), (58, 14), (50, 66), (54, 70), (54, 76), (40, 76), (35, 132), (39, 137), (39, 143), (26, 143), (21, 214), (30, 226), (30, 231)]
    revolve(b, 0, 10, 0, prof, 8, WHITE, S.trim, phase=ph, shade=0.14)
    b.face([(x, 241, z) for x, z in circle(0, 0, 30, 8, math.pi / 8)], WHITE, S.trim, d=(0, 1, 0))
    for y, r in ((86, 54), (153, 39)):                                        # claws along its ledges
        for i in range(16):
            a = math.tau * i / 16
            c = math.cos(math.pi / 8) if i % 2 == 0 else 1.0
            claw(b, r * c * math.sin(a) * 0.98, y - 0.5, r * c * math.cos(a) * 0.98, math.sin(a), math.cos(a), 11 if i % 2 else 7.5, 2.6, 0.3, 0.12)
    for i in range(8):
        a = math.tau * (i + 0.5) / 8
        ox, oz = math.sin(a), math.cos(a)
        w = 5.5
        q = lambda rr, y, s: (ox * rr - oz * w / 2 * s, 10 + y, oz * rr + ox * w / 2 * s)      # noqa: E731
        pts = [(80, -4), (76, 40), (58, 92), (43, 126), (36, 150)]            # the fin's spine
        inn = [(50, -4), (48, 40), (44, 92), (34, 118), (24, 150)]
        for (r0, y0), (r1, y1), (s0, t0), (s1, t1) in zip(pts[:-1], pts[1:], inn[:-1], inn[1:]):
            b.face([q(r0, y0, -1), q(r0, y0, 1), q(r1, y1, 1), q(r1, y1, -1)], WHITE, mul(S.trim, 1.15), d=(ox, 0.3, oz))
            for s in (-1, 1):
                b.face([q(r0, y0, s), q(r1, y1, s), q(s1, t1, s), q(s0, t0, s)], WHITE, mul(S.trim, 0.86), d=(-oz * s, 0, ox * s))
        claw(b, ox * 36, 158, oz * 36, ox, oz, 34, 4.6, 0.18, 0.02, back=3)
        x, z = P(a, 77)
        claw(b, ox * 75, 51, oz * 75, ox, oz, 24, 5, 0.25, 0.1)
        claw(b, ox * 29.4, 240.5, oz * 29.4, ox, oz, 44, 6.5, 0.2, -0.16, back=2.4)      # the crown
        th = math.tau * i / 8
        for y, r, m in ((26, 56.6, 1), (48, 53.2, 1), (100, 38.0, 1), (118, 36.6, 1), (164, 24.7, 1), (186, 23.1, 1)):
            slit(b, 0, 0, r, 10 + y, th, 2.6, 9, 8, lit=(i * 3 + int(y)) % 4 != 1)
    revolve(b, 0, 241, 0, [(17, 0), (15.5, 14), (18, 17), (10, 36), (4, 62), (0, 92)], 8, PAINT, mul(S.roofs[0], 0.95), phase=ph, shade=0.2)
    for i in range(8):
        slit(b, 0, 0, 16.3, 243, math.tau * i / 8, 4.4, 8.5, 8)
    crags(b, 34, (166, 216), lambda x, z: 0.0, ok=lambda x, z: not (abs(x) < 26 and z > 100))
    ribbon(b, [(0, gz + 10), (0, gz + 40), (4, 212)], 13, lambda x, z: 0.2, ROCKP, (0.169, 0.175, 0.171), lift=0.5, step=9)
    return b, (440, 440), 334


def carn_dum():
    """LotR Appendix A I(iv), App. B: Carn Dûm, the Witch-king's chief fortress in the north, where the Mountains of Angmar end the
    Misty Mountains; cast down by the hosts of Gondor and the Elves in the year 1975 of the Third Age: a hold on a shelf of the
    mountain, a stair of three wards climbing to a clawed keep against the crags, its outworks breached."""
    b = B(207)
    rng = b.rng
    S = Style(walls=[(0.16, 0.163, 0.172), (0.135, 0.138, 0.148)], roof_mat=PAINT, roofs=[(0.034, 0.034, 0.038), (0.026, 0.026, 0.03)], trim=(0.17, 0.173, 0.183), pitch=(50, 60), hip=0.5, chimney=0.2, dormer=0,
              door=PIT, glass=(0.06, 0.06, 0.08), finial=IRON)
    S.dead = True                                                             # (no fire has burned there since the Witch-king fled)
    LEV = [(130, 210, 96.0), (20, 160, 128.0), (-80, 110, 164.0)]               # (front edge z, half-width, height) of each ward

    def mtn(x, z):
        h = 96 * smooth(420, 190, math.hypot(x, z * 0.9 - 10))
        dd = -z - 120 + 0.12 * abs(x)
        h += (330 * smooth(-40, 260, dd) + 60 * (0.5 - abs(fbm(x, z, 150, 4, 3.0)))) * smooth(500, 260, abs(x)) * smooth(-520, -330, z) * smooth(-60, 60, dd + 40)
        h += 60 * smooth(170, 330, abs(x)) * smooth(480, 330, abs(x)) * smooth(260, -40, z) * smooth(-500, -300, z)
        h += (15 * fbm(x, z, 60, 3, 7.0) + 46 * (0.4 - abs(fbm(x, z, 92, 3, 21.0))) * smooth(150, 330, h)) * smooth(0, 60, h)
        return h

    def ground(x, z):
        h = mtn(x, z)
        for (zf, hw, y) in LEV:
            d = max(abs(x) - hw, z - zf, -190 - z)
            if d < 26:
                h = h + (y - h) * smooth(26, 2, d) if y > h or d < 14 else h
        return h - 0.8

    def paint(x, z, y, nn):
        if y > 300 + 70 * fbm(x, z, 46, 2, 5.0) and nn.y > 0.5 - 0.0009 * (y - 300):
            return PAINT, (0.86, 0.89, 0.93)
        if y > 268 + 70 * fbm(x, z, 46, 2, 5.0) and nn.y > 0.4:
            return PAINT, (0.4, 0.41, 0.45)
        v = 0.85 + 0.2 * fbm(x, z, 40, 3, 2.0)
        return ROCKP, mul((0.197, 0.217, 0.231) if nn.y > 0.75 else (0.16, 0.175, 0.193), v)
    field(b, -500, 500, -520, 440, 60, 58, ground, paint, skirt=-20, jitter=0.35)

    def ward(k, broken=()):
        zf, hw, y = LEV[k]
        zb = LEV[k + 1][0] if k < 2 else -170
        pts = [(-hw * 0.9, zb), (hw * 0.9, zb), (hw, zf - 34), (hw * 0.6, zf), (-hw * 0.6, zf), (-hw, zf - 34)]
        K.plate(b, [pts[i] for i in (5, 4, 3, 2, 1, 0)][::-1], y + 0.3, ROCKP, (0.169, 0.185, 0.198), skirt=y - 40, skirt_col=(0.169, 0.185, 0.204), cells=30)
        import ruins_kit as RK
        for i in (1, 2, 4, 5):
            a, c = pts[i], pts[(i + 1) % 6]
            if i in broken:
                RK.wall_run(b, a, c, y, y + 26, 8, S)
            else:
                black_wall(b, a, c, y, 26, 8, S, base=y - 34, spikes=20)
        for s in (-1, 1):
            a, c = ((hw * 0.6, zf), (22, zf)) if s > 0 else ((-22, zf), (-hw * 0.6, zf))
            black_wall(b, a, c, y, 26, 8, S, base=y - 34, spikes=16)
        black_gate(b, Frame(0, y, zf, 0), 42, 34, S, tr=10, arch=(5.6, 20), roof=26, glow=False, base=-34)
        for i in range(2, 6):
            x, z = pts[i]
            if (i - 1) in broken:
                RK.round_tower(b, x, z, 11, y - 20, 50, S)
            else:
                black_tower(b, x, z, 10.5, y, 48, S, n=6, roof=28, foot=34, lit=2)
        return y
    ward(0, broken=(1, 5))
    ward(1, broken=(5,))
    ward(2)
    for k in (1, 2):                                                          # stairs from ward to ward
        zf, hw, y = LEV[k]
        y0 = LEV[k - 1][2]
        m = 9
        for i in range(m):
            z0, z1 = zf + 13 + 46 * i / m, zf + 13 + 46 * (i + 1) / m
            t = y + (y0 - y) * (i + 0.5) / m
            obox(b, Frame(0, 0, (z0 + z1) / 2, 0), -8, 8, y0 - 4, t + 0.6, -(z1 - z0) / 2, (z1 - z0) / 2, WHITE, mul(S.trim, 1.2 if i % 2 else 1.08))
    plots = K.Plots()
    for (zf, hw, y) in LEV:
        plots.add(0, zf, 34, 130, 0)
    for k, (zf, hw, y) in enumerate(LEV[:2]):
        zb = LEV[k + 1][0] + 18

        def spot():
            return rng.uniform(-hw * 0.82, hw * 0.82), rng.uniform(zb, zf - 24), rng.choice((0, 0, math.pi / 2, -math.pi / 2))
        import ruins_kit as RK
        for _ in range(46):
            x, z, yaw = spot()
            w, d = rng.uniform(13, 20), rng.uniform(11, 14)
            if abs(x) + max(0, z - (zf - 40)) > hw * 0.86 or not plots.take(x, z, w + 3, d + 3, yaw):
                continue
            (RK if rng.random() < 0.6 else K).house(b, Frame(x, y + 0.3, z, yaw), w, d, rng.uniform(8, 13), S)
    # the keep: a great finned tower against the crags, one of its shoulders thrown down
    Y = LEV[2][2]
    prof = [(48, -6), (45, 10), (38, 72), (42, 76), (42, 82), (28, 82), (23, 142), (30, 150), (30, 155)]
    ph = math.pi / 8
    revolve(b, 0, Y, -128, prof, 8, WHITE, S.trim, phase=ph, shade=0.14)
    b.face([(x, Y + 155, z) for x, z in circle(0, -128, 30, 8, math.pi / 8)], WHITE, S.trim, d=(0, 1, 0))
    for i in range(8):
        a = math.tau * (i + 0.5) / 8
        ox, oz = math.sin(a), math.cos(a)
        claw(b, ox * 41, Y + 81.5, -128 + oz * 41, ox, oz, 18, 4, 0.28, 0.08)
        if i != 2:
            claw(b, ox * 29.4, Y + 154.5, -128 + oz * 29.4, ox, oz, 40, 6.2, 0.22, -0.12, back=2.4)
        th = math.tau * i / 8
        for y, r in ((22, 43.6), (48, 40.7), (96, 26.8), (118, 25.0)):
            slit(b, 0, -128, r, Y + y, th, 2.4, 8, 8, lit=False)
    revolve(b, 0, Y + 155, -128, [(16, 0), (15, 10), (17, 12), (8, 34), (0, 74)], 8, PAINT, S.roofs[0], phase=ph, shade=0.2)
    for s in (-1, 1):
        black_tower(b, s * 62, -128, 14, Y, 78, S, n=6, roof=40, foot=30, lit=2)
    ribbon(b, [(0, 150), (-14, 210), (26, 280), (-10, 350), (0, 430)], 14, ground, ROCKP, (0.235, 0.249, 0.248), lift=1.2, step=9)
    return b, (1000, 960), 440


def cirith_ungol():
    """RotK VI-1 'The Tower of Cirith Ungol': built by Gondor, set against the mountain's eastern shoulder below the cleft, its back to a
    great cliff out of which it jutted in pointed bastions, one above the other, diminishing as they rose, their sheer sides
    looking north-east and south-east; the topmost tier a turret with a horned top; about the lowest a battlemented wall
    enclosing a narrow court, its gate on the south-east where the Two Watchers sat, each with three joined bodies and
    three heads facing outward, inward and across the gateway. A red light in its windows. +Z is east (into Mordor), +X north."""
    b = B(204)
    rng = b.rng
    S = Style(walls=[(0.095, 0.09, 0.088), (0.08, 0.076, 0.076)], roof_mat=PAINT, roofs=BLACK.roofs, trim=(0.1, 0.094, 0.092), glass=PIT, finial=IRON)
    wc = S.trim
    court = [(-92, -40), (92, -40), (96, 48), (0, 118), (-96, 48)]
    # the rock spur the court stands on: a crag falling down the slope in front (its back is the map's own mountainside)
    dense = []
    for i in range(5):
        (x0, z0), (x1, z1) = court[i], court[(i + 1) % 5]
        k = max(1, int(math.hypot(x1 - x0, z1 - z0) / 15))
        dense += [((x0 + (x1 - x0) * t / k) * 1.06, (z0 + (z1 - z0) * t / k - 20) * 1.06 + 20) for t in range(k)]
    cx, cz = 0.0, 27.0
    rings = [[(x, 0.0, z) for x, z in dense]]
    for k, (grow, dy, fwd) in enumerate(((5, -14, 6), (12, -46, 24), (22, -96, 50), (34, -160, 80))):
        ring = []
        for j, (x, z) in enumerate(dense):
            dx, dz = x - cx, z - cz
            ln = math.hypot(dx, dz) or 1
            g = grow * (0.4 + 1.2 * (0.5 + 0.5 * math.sin(j * 1.7 + k * 2.3))) * rng.uniform(0.7, 1.3)
            ring.append((x + dx / ln * g, dy + rng.uniform(-10, 10), z + dz / ln * g + max(dz / ln, 0) * fwd * rng.uniform(0.5, 1.1)))
        rings.append(ring)
    m = len(dense)
    for r0, r1 in zip(rings[:-1], rings[1:]):
        for i in range(m):
            j = (i + 1) % m
            for tri in ((r0[i], r0[j], r1[j]), (r0[i], r1[j], r1[i])):
                b.face(tri, ROCKP, mul((0.235, 0.249, 0.248), rng.uniform(0.8, 1.1)), away=(cx, tri[0][1] - 10, cz))
    K.plate(b, dense, 0.4, ROCKP, (0.169, 0.175, 0.176), cells=24)

    def prow(w, zb, zs, zt, e=0.0):
        return [(-w / 2 - e, zb), (w / 2 + e, zb), (w / 2 + e, zs + e * 0.3), (0, zt + e * 1.3), (-w / 2 - e, zs + e * 0.3)]

    def skin(p0, y0, p1, y1, c):                                              # (the back is in the cliff)
        for i in (1, 2, 3, 4):
            j = (i + 1) % 5
            b.face([(p0[i][0], y0, p0[i][1]), (p0[j][0], y0, p0[j][1]), (p1[j][0], y1, p1[j][1]), (p1[i][0], y1, p1[i][1])], WHITE, c, away=(0, (y0 + y1) / 2 - 4, -30))
    tiers = [(108, -66, 6, 52, 0, 62), (80, -66, -8, 26, 62, 108), (54, -66, -20, 2, 108, 146)]
    for k, (w, zb, zs, zt, ya, yb) in enumerate(tiers):
        pr = lambda e: prow(w, zb, zs, zt, e)                                 # noqa: E731
        mid = ya + (yb - ya) * 0.3
        skin(pr(5), ya - 4, pr(0.6), mid, wc)                                 # battered foot, sheer face, corbelled parapet
        skin(pr(0.6), mid, pr(0), yb - 6, mul(wc, 1.06))
        skin(pr(1.4), mid - 1, pr(1.4), mid + 1.4, mul(wc, 1.2))
        skin(pr(0), yb - 6, pr(3.4), yb - 1, mul(wc, 0.8))
        skin(pr(3.4), yb - 1, pr(3.4), yb + 1.5, mul(wc, 1.12))
        b.face([(x, yb + 1.5, z) for x, z in pr(3.4)], WHITE, mul(wc, 0.72), d=(0, 1, 0))
        P5 = pr(3.4)
        for i in (1, 2, 3, 4):                                                # battlements, claws on the salient
            (x0, z0), (x1, z1) = P5[i], P5[(i + 1) % 5]
            L = math.hypot(x1 - x0, z1 - z0)
            q = max(2, int(L / 6.5))
            yaw = math.atan2(-(z1 - z0), x1 - x0)
            for j in range(q):
                t = (j + 0.5) / q
                f = Frame(x0 + (x1 - x0) * t, yb + 1.5, z0 + (z1 - z0) * t, yaw)
                obox(b, f, -1.8, 1.8, 0, 3.2, -0.9, 0.9, WHITE, mul(wc, 1.12))
        for i in (2, 3):                                                      # the two sheer faces, north-east and south-east
            (x0, z0), (x1, z1) = pr(0.5)[i], pr(0.5)[i + 1]
            L = math.hypot(x1 - x0, z1 - z0)
            yaw = math.atan2(-(z1 - z0), x1 - x0)
            if math.cos(yaw) * 1.0 < 0:
                yaw += math.pi
            f = Frame((x0 + x1) / 2, 0, (z0 + z1) / 2, yaw)
            q = 4 - k
            for j in range(q + 1):
                u = (j - q / 2) * L * 0.86 / q
                obox(b, f, u - 1.5, u + 1.5, ya - 4, yb - 5, 0, 2.6 - 0.4 * k, WHITE, mul(wc, 1.16))
            for r_ in range(2 if k < 2 else 1):
                for j in range(q):
                    u = (j - (q - 1) / 2) * L * 0.86 / q
                    y = ya + (yb - ya) * (0.42 + 0.26 * r_)
                    pane(b, lambda s, yy, o: f(s, yy, o), u, y - 0.6, 3.4, 8.6, "arch", 0.5, PIT)
                    if rng.random() < 0.75:
                        pane(b, lambda s, yy, o: f(s, yy, o), u, y, 2.0, 7.0, "arch", 0.75, FIRE, GLOW)
        claw(b, 0, yb + 1, zt + 3.4 * 1.3, 0, 1, 15 - 3 * k, 4, 0.35, 0.3)
    # the turret on the topmost tier with its horned top
    black_tower(b, 0, -40, 12.5, 146, 44, S, n=8, fins=4, claws=True, lit=2, foot=4)
    ty = 146 + 44 + 3.7
    revolve(b, 0, ty, -40, [(11, 0), (9.4, 14), (11, 16), (6, 34), (0, 60)], 8, PAINT, BLACK.roofs[0], phase=math.pi / 8, shade=0.2)
    for s in (-1, 1):
        claw(b, s * 9, ty + 12, -40, s, 0, 36, 6, 0.34, 0.12, back=2.2)
    slit(b, 0, -40, 10.4, ty + 2, 0.0, 3.0, 8.5, 8)
    # the court's wall and the gate in its south-east face
    C = [(x, z) for x, z in court]
    y = 0.4
    loop = C[::-1]                                                            # (outside on wall_run's outer side)
    for i in range(5):
        a, c = loop[i], loop[(i + 1) % 5]
        if a[1] == -40 and c[1] == -40:
            continue                                                          # (the cliff)
        if {a, c} == {court[3], court[4]}:                                    # the gate's face
            mx, mz = (a[0] + c[0]) / 2, (a[1] + c[1]) / 2
            ux, uz = (c[0] - a[0]), (c[1] - a[1])
            L = math.hypot(ux, uz)
            ux, uz = ux / L, uz / L
            black_wall(b, a, (mx - ux * 17, mz - uz * 17), y, 20, 5.5, S, base=-14, spikes=12, pier=0)
            black_wall(b, (mx + ux * 17, mz + uz * 17), c, y, 20, 5.5, S, base=-14, spikes=12, pier=0)
            nx, nz = -(c[1] - a[1]) / L, (c[0] - a[0]) / L
            if nx * mx + nz * (mz - 27) < 0:
                nx, nz = -nx, -nz
            yaw = math.atan2(nx, nz)
            f = Frame(mx, y, mz, yaw)
            black_gate(b, f, 32, 24, S, tr=7.5, arch=(4.6, 15), roof=None, base=-14)
            for s in (-1, 1):                                                 # the Two Watchers, seated
                q = f(s * 9.5, 0, 19)
                obox(b, Frame(q.x, y, q.z, yaw), -4, 4, -3, 3.4, -4, 4, WHITE, mul(wc, 1.1))
                for h in range(3):
                    a_ = yaw + math.tau * h / 3
                    g = Frame(q.x, y + 3.4, q.z, a_)
                    b.face([g(-2.2, 0, 3.2), g(2.2, 0, 3.2), g(1.7, 8.5, 1.4), g(-1.7, 8.5, 1.4)], WHITE, mul(wc, 1.3), d=g(0, 0.2, 1) - g(0, 0, 0))
                    b.face([g(-2.2, 0, 3.2), g(-1.7, 8.5, 1.4), g(-2.6, 7, 0), g(-2.8, 0, 0.6)], WHITE, wc, d=g(-1, 0, 0.3) - g(0, 0, 0))
                    b.face([g(2.2, 0, 3.2), g(1.7, 8.5, 1.4), g(2.6, 7, 0), g(2.8, 0, 0.6)], WHITE, wc, d=g(1, 0, 0.3) - g(0, 0, 0))
                    obox(b, g, -1.3, 1.3, 8.2, 11.4, 0.4, 2.8, WHITE, mul(wc, 1.35))
                    b.face([g(-1.2, 9.6, 2.85), g(1.2, 9.6, 2.85), g(0, 10.9, 2.85)], GLOW, FIRE, d=g(0, 0, 1) - g(0, 0, 0))
                    cone(b, g(0, 0, 1.4).x, g(0, 0, 1.4).z, 1.1, y + 14.6, y + 17.4, 4, WHITE, mul(wc, 1.2))
            way = [f(0, 0, 14), f(0, 0, 40)]
            ribbon(b, [(way[0].x, way[0].z), (way[1].x, way[1].z)], 7, lambda x, z: 0.4, ROCKP, (0.197, 0.207, 0.204), lift=0.6)
        else:
            black_wall(b, a, c, y, 20, 5.5, S, base=-14, spikes=12, pier=16)
    for (x, z) in (court[2], court[3], court[4]):
        black_tower(b, x, z, 7.5, y, 32, S, n=6, foot=14, lit=1, fire_=True)
    plots = K.Plots()
    for (x, z, yaw) in ((74, -12, -math.pi / 2), (-74, -12, math.pi / 2), (72, 18, -math.pi / 2)):
        f = Frame(x, y, z, yaw)
        K.house(b, f, 20, 11, 9, S, every=0.4)
    fire(b, 34, y, 62, 2.4)
    fire(b, -20, y, 72, 2.4)
    return b, (520, 500), 300


def durthang():
    """RotK VI-2 'The Land of Shadow': the old castle of Durthang, high in the hills above Udûn, once built by Gondor and now held by
    orcs: a dark crag thrust out from the mountainside; on its top the old curtain wall with round towers and a tall square
    keep, a gate-house looking down into Udûn, orc-fires on the battlements, a crude black tower and dens added; the road
    winding down the crag's face."""
    b = B(240)
    rng = b.rng
    S = OLD
    TOP = 84.0

    def crag(x, z):
        a = math.atan2(z, x)
        ribs = 1 + 0.1 * math.sin(7 * a + 0.4) + 0.05 * math.sin(17 * a + 1.3) + 0.05 * fbm(x, z, 30, 2, 7.0)
        rr = math.hypot(x / 112, (z - 8) / (150 if z > 8 else 125)) / ribs
        top = TOP + 5 * fbm(x, z, 26, 2, 3.0) * smooth(0.45, 0.7, rr)
        return _dive(top * (1 - smooth(0.58, 1.0, rr) ** 0.8) * (1 - 0.35 * smooth(0.6, 0.9, rr)) + 22 * (1 - smooth(0.85, 1.45, rr)))
    rings = [0, 20, 40, 56, 68, 78, 88, 98, 108, 118, 128, 140, 154, 170, 188, 206, 222]
    radial(b, 0, 0, 222, 16, 60, crag, lambda x, z, y, n: (ROCKP, mul((0.188, 0.196, 0.193), (0.62 + 0.4 * n.y) * (0.9 + 0.2 * fbm(x, z, 24, 2, 1.0)))), rings=rings, skirt=-8)
    wall = [(-56, -44), (0, -56), (56, -44), (66, 18), (42, 74), (-42, 74), (-66, 18)]
    K.plate(b, wall[::-1], TOP + 0.6, WHITE, (0.4, 0.37, 0.34), skirt=TOP - 26, cells=18)
    for i in range(7):
        if i == 4:
            continue
        K.wall_run(b, wall[i], wall[(i + 1) % 7], TOP, TOP + 26, 7, S, base=TOP - 24, merlon=6.5, slits=18, pier=20, batter=1.5, ends=False)
    for a, c in (((42, 74), (14, 74)), ((-14, 74), (-42, 74))):
        K.wall_run(b, a, c, TOP, TOP + 26, 7, S, base=TOP - 24, merlon=6.5, batter=1.5, ends=False)
    for i, (x, z) in enumerate(wall):
        ty = K.round_tower(b, x, z, 9.5, TOP, 40, S, roof=S.roofs[0] if i in (1, 6) else None, n=10, foot=10)
        cyl(b, x, z, 10.5, TOP - 26, TOP - 4, 10, WHITE, S.trim, top=False)
        if i not in (1, 6):
            fire(b, x, ty, z, 2.6)
        for k in range(5 if i not in (1, 6) else 0):                          # the orcs' iron on the old towers
            a = math.tau * k / 5
            claw(b, x + 11.5 * math.sin(a), ty - 1, z + 11.5 * math.cos(a), math.sin(a), math.cos(a), 9, 1.8, 0.4, 0.5)
    f = Frame(0, TOP, 76, 0)
    K.gatehouse(b, f, 40, 32, S, depth=16, tower_r=9, roof=None, arch_w=11, n=10, base=-26)
    pane(b, lambda s, y, o: f(s, y, o), 0, 0.5, 8, 9, "arch", 0.6, mul(FIRE, 0.7), GLOW)
    for s in (-1, 1):
        fire(b, s * 11, TOP + 50, 79, 3.0)
    kf = Frame(0, TOP + 0.6, -20, 0)
    obox(b, kf, -21, 21, -8, 8, -21, 21, WHITE, mul(S.trim, 0.92))
    K.square_tower(b, kf, 35, 78, S, roof=False)
    for k in range(4):
        at, L = K.side(kf, k, 35, 35)
        for (s, y) in ((-6, 30), (6, 47), (0, 62)):
            pane(b, at, s, y, 2.2, 7, "arch", 0.6, FIRE, GLOW)
    for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        K.round_tower(b, sx * 18.5, -20 + sz * 18.5, 4.6, TOP, 92, S, n=8, slits=2, roof=S.roofs[1] if sx * sz > 0 else None)
    fire(b, 0, TOP + 90, -20, 4.4)
    black_tower(b, 54, -40, 9, TOP + 36, 44, BLACK, n=6, roof=26, foot=4, lit=2)
    K.hall(b, Frame(-38, TOP + 0.6, 26, math.pi / 2), 15, 32, 11, S, bays=3)
    plots = K.Plots()
    plots.add(0, 40, 13, 70, 0)
    plots.add(-38, 26, 36, 20, 0)
    plots.add(0, -20, 48, 48, 0)
    hovels(b, BLACK, 50, lambda: (rng.uniform(-50, 50), rng.uniform(4, 62), rng.choice((0, math.pi / 2, -math.pi / 2))), lambda x, z: TOP + 0.6, plots)
    fire(b, 12, TOP + 0.6, 30, 2.4)
    road = F.chaikin([(0, 86), (26, 104), (-18, 124), (30, 146), (-6, 168), (14, 196), (4, 214)], 2)
    ribbon(b, road, 9, crag, ROCKP, (0.282, 0.292, 0.275), lift=1.0, step=5)
    crags(b, 26, (120, 176), crag, size=(5, 10), h=(5, 13), col=(0.197, 0.207, 0.204), base=-6, ok=lambda x, z: abs(x) > 40 or z < 0)
    return b, (440, 460), TOP + 116


def fortress_dark():
    """An orc-hold of the Shadow (kit): a ring of black battered walls and clawed towers about a finned keep, dens, forges and fires."""
    b = B(302)
    rng = b.rng
    S = BLACK
    hill = lambda x, z: 14 * smooth(236, 110, math.hypot(x, z)) + 3 * fbm(x, z, 30, 2, 4.0) * smooth(112, 150, math.hypot(x, z))      # noqa: E731
    radial(b, 0, 0, 236, 9, 34, hill, lambda x, z, y, n: (ROCKP, mul((0.141, 0.143, 0.143), 0.86 + 0.24 * fbm(x, z, 26, 2, 2.0))), rings=[0, 50, 100, 118, 136, 158, 182, 208, 236])
    n = 8
    pts = [P(math.tau * (i + 0.5) / n, 104) for i in range(n)][::-1]
    gi = next(i for i in range(n) if pts[i][1] > 0 and abs(pts[i][0] + pts[(i + 1) % n][0]) < 1)
    black_ring(b, pts, 14, 28, 8, S, skip=(gi,), base=0, spikes=13, tower=lambda i, x, z: black_tower(b, x, z, 10, 14, 48 + 5 * (i % 2), S, n=6, roof=26 if i % 2 else None, fire_=True, foot=14))
    p, q = pts[gi], pts[(gi + 1) % n]
    black_wall(b, p, (math.copysign(19, p[0]), p[1]), 14, 28, 8, S, base=0, spikes=12)
    black_wall(b, (math.copysign(19, q[0]), q[1]), q, 14, 28, 8, S, base=0, spikes=12)
    black_gate(b, Frame(0, 14, p[1], 0), 40, 34, S, tr=10, arch=(6, 21), roof=26, base=-14)
    black_tower(b, 0, -14, 27, 14, 84, S, n=8, fins=8, lit=4, foot=10, roof=None)
    black_tower(b, 0, -14, 14, 14 + 92, 34, S, n=8, fins=0, lit=2, foot=0, roof=46)
    plots = K.Plots()
    plots.add(0, -14, 84, 84, 0)
    plots.add(0, 60, 14, 90, 0)

    def spot():
        a = rng.uniform(0, math.tau)
        x, z = P(a, rng.uniform(62, 84))
        return x, z, a + math.pi
    hovels(b, S, 60, spot, lambda x, z: 14.2, plots)
    for i in range(5):
        x, z = P(math.tau * i / 5 + 0.5, 56)
        fire(b, x, 14.2, z, 2.6)
    crags(b, 20, (134, 214), hill, ok=lambda x, z: abs(x) > 24 or z < 0)
    ribbon(b, [(0, 104), (0, 160), (8, 232)], 12, hill, ROCKP, (0.197, 0.201, 0.193), lift=0.7, step=9)
    return b, (472, 472), 190


def tower_dark():
    """A lone watch-tower of the Shadow (kit): finned and clawed on a black crag, a low wall about its foot, a red light in it."""
    b = B(303)
    S = BLACK
    hill = lambda x, z: 14 * smooth(108, 34, math.hypot(x, z)) + 4 * fbm(x, z, 18, 3, 4.0) * smooth(36, 60, math.hypot(x, z))      # noqa: E731
    radial(b, 0, 0, 108, 8, 26, hill, lambda x, z, y, n: (ROCKP, mul((0.141, 0.143, 0.143), 0.84 + 0.26 * fbm(x, z, 16, 2, 2.0))))
    n = 7
    pts = [P(math.tau * (i + 0.5) / n, 46) for i in range(n)][::-1]
    gi = next(i for i in range(n) if pts[i][1] > 0 and abs(pts[i][0] + pts[(i + 1) % n][0]) < 1)
    black_ring(b, pts, 11, 12, 4, S, skip=(gi,), base=-2, spikes=9, pier=0, merlon=5)
    for i in (gi, (gi + 1) % n):
        black_tower(b, *pts[i], 5.5, 11, 24, S, n=6, foot=12, lit=1, fire_=True)
    y = black_tower(b, 0, 0, 17, 13, 82, S, n=8, fins=8, lit=5, foot=8)
    black_tower(b, 0, 0, 9.5, y, 20, S, n=8, fins=0, lit=2, foot=0, roof=38, crown=1.35)
    g = Frame(0, 13, 20.5, 0)
    K.deep_gate(b, Frame(0, 13, 18.6, 0), 3.4, 11, "arch", rings=2, step=1.6, depth=3.0, mat=WHITE, col=mul(S.trim, 1.15), dark=PIT)
    crags(b, 18, (56, 98), hill, size=(5, 11), h=(6, 17), ok=lambda x, z: abs(x) > 13 or z < 0)
    ribbon(b, [(0, 22), (0, 60), (5, 105)], 7, hill, ROCKP, (0.197, 0.201, 0.193), lift=0.7, step=7)
    return b, (216, 216), 176


def camp_orc():
    """An orc-camp (kit): a trampled ring behind a palisade of leaning stakes, hide tents about their fires, a plank watch-tower, a
    great pavilion with a banner, weapon-racks and a pit."""
    b = B(304)
    rng = b.rng
    from make_map_free import THATCH, TIMBER  # noqa: F401
    HIDE = [(0.3, 0.2, 0.13), (0.24, 0.16, 0.11), (0.36, 0.25, 0.16), (0.2, 0.15, 0.12)]
    WOOD = (0.2, 0.14, 0.09)
    F._ground_disc(b, 104, (0.32, 0.26, 0.2), mat=ROCKP)
    for k in range(112):                                                      # the palisade, two ranks thick at the gate
        a = math.tau * k / 112
        if abs(math.atan2(math.sin(a), math.cos(a))) < 0.13:
            continue
        x, z = P(a, 88 + rng.uniform(-0.8, 0.8))
        ox, oz = math.sin(a), math.cos(a)
        h = rng.uniform(9, 14)
        beam(b, (x, -2, z), (x + ox * 1.6, h, z + oz * 1.6), 1.0, PAINT, mul(WOOD, rng.uniform(0.8, 1.3)))
        if k % 4 == 0:
            beam(b, (x + ox * 1, 1, z + oz * 1), (x + ox * 9, 7.5, z + oz * 9), 0.5, PAINT, mul(WOOD, 0.9))
    for s in (-1, 1):                                                         # the gate's two plank towers
        x, z = s * 17, 86
        for (dx, dz) in ((-4, -4), (4, -4), (4, 4), (-4, 4)):
            beam(b, (x + dx * 1.2, -1, z + dz * 1.2), (x + dx * 0.8, 22, z + dz * 0.8), 0.7, PAINT, WOOD)
        obox(b, Frame(x, 14, z, 0), -5, 5, 0, 1, -5, 5, PAINT, mul(WOOD, 1.3), bottom=True)
        for k in range(4):
            g = Frame(x, 15, z, k * math.pi / 2)
            obox(b, g, -5, 5, 0, 3.4, 4.4, 5, PAINT, mul(WOOD, 1.15))
        F.cone(b, x, z, 7.5, 22, 30, 4, PAINT, HIDE[0])
        cone(b, x, z, 0.8, 29, 36, 4, PAINT, IRON)
    beam(b, (-13, 17, 86), (13, 17, 86), 0.8, PAINT, WOOD)
    plots = K.Plots()
    plots.add(0, 50, 14, 90, 0)
    plots.add(0, -30, 44, 44, 0)

    def tent(x, z, r, h, yaw, c):
        """A ridge of hides thrown over poles that cross and stick out at both ends."""
        f = Frame(x, 0.3, z, yaw)
        L = r * 1.35
        for s in (-1, 1):
            b.face([f(s * r, 0, -L), f(s * r, 0, L), f(0, h, L * 0.86), f(0, h, -L * 0.86)], PAINT, mul(c, 1.0 if s > 0 else 0.86), d=f(s, 0.6, 0) - f(0, 0, 0))
        for s in (-1, 1):
            b.face([f(-r, 0, s * L), f(r, 0, s * L), f(0, h, s * L * 0.86)], PAINT, mul(c, 0.6), d=f(0, 0.1, s) - f(0, 0, 0))
            pane(b, lambda u, y, o: f(u, y, s * (L * 0.97 + o)), 0, 0, r * 0.7, h * 0.62, "arch", 0.5, PIT)
            for t in (-1, 1):
                beam(b, tuple(f(t * r * 0.9, 0, s * L * 0.98)), tuple(f(-t * r * 0.28, h * 1.26, s * L * 0.86)), 0.28, PAINT, WOOD)
    fires = [P(math.tau * k / 6 + 0.55, 50) for k in range(6)]
    for (fx, fz) in fires:
        for i in range(6):
            a = math.tau * i / 6
            beam(b, (fx + 2.6 * math.cos(a), 0.4, fz + 2.6 * math.sin(a)), (fx, 2.6, fz), 0.4, PAINT, mul(WOOD, 0.6))
        revolve(b, fx, 0.6, fz, [(1.9, 0), (1.5, 2.2), (0, 6.5)], 5, GLOW, FIRE, shade=0.0)
        plots.add(fx, fz, 9, 9, 0)
        for i in range(8):
            a = math.tau * i / 8 + rng.uniform(-0.2, 0.2)
            x, z = fx + rng.uniform(13, 17) * math.sin(a), fz + rng.uniform(13, 17) * math.cos(a)
            r = rng.uniform(4.2, 6.5)
            if math.hypot(x, z) < 78 and plots.take(x, z, r * 2, r * 2.7, a):
                tent(x, z, r, r * rng.uniform(1.15, 1.5), a, rng.choice(HIDE))
    # the captain's pavilion: a big round tent on poles, a banner over it
    revolve(b, 0, 0.3, -30, [(17, 0), (15, 7), (17, 7.4), (6, 17), (0, 22)], 10, PAINT, HIDE[2], shade=0.25)
    for i in range(10):
        a = math.tau * i / 10
        claw(b, 16 * math.sin(a), 7, -30 + 16 * math.cos(a), math.sin(a), math.cos(a), 7, 1.1, 0.4, 0.5, PAINT, (0.5, 0.45, 0.36))
    pane(b, lambda u, y, o: F.Vector((u, y + 0.3, -30 + 15.4 + o)), 0, 0, 7, 7, "arch", 0.6, mul(FIRE, 0.6), GLOW)
    K.banner(b, 0, 20, -30, 17, (0.42, 0.05, 0.03), L=13, W=7, pole=WOOD)
    for i in range(9):                                                        # racks of spears
        x, z = P(rng.uniform(0, math.tau), rng.uniform(28, 74))
        if plots.take(x, z, 7, 4, 0):
            for j in range(5):
                beam(b, (x - 2.5 + j * 1.25, 0.2, z + 1.2), (x - 2.5 + j * 1.25, 6.5, z - 0.4), 0.16, PAINT, mul(IRON, 1.6))
            beam(b, (x - 3.4, 4.2, z), (x + 3.4, 4.2, z), 0.26, PAINT, WOOD)
    return b, (210, 210), 40


def morannon():
    """TT IV-3 'The Black Gate is Closed', TT IV-2, RotK V-10. The mouth of Cirith Gorgor (the cliffs of the two ranges are the atlas's
    landform): across it, from cliff to cliff, the rampart of stone with its single gate of iron and sentinels pacing upon its
    battlements; thrust forward from the mouth two sheer hills, black-boned and bare, bored into a hundred caves and
    maggot-holes, and on them the Towers of the Teeth, strong and tall, stony-faced, with dark window-holes staring north and
    east and west, full of sleepless eyes; before it the Desolation's slag-heaps and choked pools and the two great hills
    of blasted stone and earth. +Z faces out of the pass."""
    b = B(205)
    rng = b.rng
    S = BLACK
    HX, HZ, HR, HH = 262.0, 96.0, 104.0, 150.0
    ROCK_C = (0.16, 0.164, 0.165)
    for side in (-1, 1):
        cx = side * HX
        bl = math.hypot(0.55, 1.0)
        bx, bz = side * 0.55 / bl, -1.0 / bl                                  # back, and out toward its cliff

        def hill(x, z, cx=cx, side=side, bx=bx, bz=bz):
            dx, dz = x - cx, z - HZ
            a = math.atan2(dz, dx)
            ribs = 1 + 0.13 * math.sin(7 * a + side) + 0.06 * math.sin(19 * a + 2 * side) + 0.05 * fbm(math.cos(a) * 60, math.sin(a) * 60 + side * 40, 20, 2, 3.0)
            along, across = dx * bx + dz * bz, -dx * bz + dz * bx
            k = 1.75 if along > 0 else 1.0
            rr = math.hypot(along / (HR * k), across / HR) / ribs
            top = HH + 14 * fbm(x, z, 24, 2, 4.0) - 22 * smooth(0.0, 0.7, rr) + 26 * smooth(0.3, 1.0, along / (HR * 1.75))
            d0 = smooth(30, 48, math.hypot(dx, dz))
            top = HH - 6 + (top - HH + 6) * d0                                # (a level bed for the Tooth)
            return _dive(top * (1 - 0.5 * smooth(0.70, 0.8, rr) - 0.5 * smooth(0.86, 0.98, rr)) + 16 * (1 - smooth(0.9, 1.12, rr)))
        rings = [0, 24, 44, 58, 68, 76, 84, 92, 100, 108, 118, 130, 144, 158, 174, 190, 212]
        radial(b, cx, HZ, 212, 16, 64, hill, lambda x, z, y, n: (ROCKP, mul(ROCK_C, (0.55 + 0.5 * n.y) * (0.88 + 0.22 * fbm(x, z, 22, 2, 1.0)))), rings=rings, skirt=-6)
        for _ in range(110):                                                  # caves and maggot-holes, an ember in some
            a = rng.uniform(0, math.tau)
            y = rng.uniform(4, 118)
            r = 214.0
            while r > 20 and hill(cx + r * math.sin(a), HZ + r * math.cos(a)) < y:
                r -= 1.5
            if r <= 20:
                continue
            f = Frame(cx + (r + 1.6) * math.sin(a), y, HZ + (r + 1.6) * math.cos(a), a)
            w, h = rng.uniform(4, 8), rng.uniform(5, 9)
            pane(b, lambda s, yy, o: f(s, yy, o), 0, 0, w, h, "round", 0.0, PIT)
            if rng.random() < 0.16:
                pane(b, lambda s, yy, o: f(s, yy, o), 0, 0, w * 0.5, h * 0.5, "round", 0.4, mul(FIRE, 0.8), GLOW)
        # the Tooth: a tall square tower, finned at its corners, stony-faced, its window-holes staring north, east and west
        Y = HH - 8
        prof = [(35, -14), (31, 10), (25.5, 150), (32, 162), (32, 170)]
        ph = math.pi / 4
        revolve(b, cx, Y, HZ, prof, 4, WHITE, S.trim, phase=ph, shade=0.12)
        c4 = math.cos(math.pi / 4)
        e = 32 * c4
        b.face([(cx - e, Y + 170, HZ - e), (cx + e, Y + 170, HZ - e), (cx + e, Y + 170, HZ + e), (cx - e, Y + 170, HZ + e)], WHITE, mul(S.trim, 0.8), d=(0, 1, 0))
        for i in range(4):
            a = math.pi / 4 + i * math.pi / 2
            ox, oz = math.sin(a), math.cos(a)
            w = 6.5
            for (r0, y0, r1, y1) in ((46, -14, 33.5, 84), (33.5, 84, 28.5, 146)):
                q = lambda rr, y, s: (cx + ox * rr - oz * w / 2 * s, Y + y, HZ + oz * rr + ox * w / 2 * s)      # noqa: E731
                b.face([q(r0, y0, -1), q(r0, y0, 1), q(r1, y1, 1), q(r1, y1, -1)], WHITE, mul(S.trim, 1.16), d=(ox, 0.2, oz))
                for s in (-1, 1):
                    b.face([q(r0, y0, s), q(r1, y1, s), q(20, y1, s), q(20, y0, s)], WHITE, mul(S.trim, 0.9), d=(-oz * s, 0, ox * s))
            claw(b, cx + ox * 31, Y + 169, HZ + oz * 31, ox, oz, 46, 8, 0.2, -0.05, back=2.4)
            fa = i * math.pi / 2
            nx, nz = math.sin(fa), math.cos(fa)
            for (y, m) in ((26, 3), (52, 2), (78, 3), (104, 2), (130, 3)):
                half = (31 + (25.5 - 31) * (y - 10) / 140) * c4
                f = Frame(cx + nx * half, Y + y, HZ + nz * half, fa)
                for j in range(m):
                    u = (j - (m - 1) / 2) * 12
                    pane(b, lambda s, yy, o: f(s, yy, o), u, -0.8, 5.0, 11.5, "arch", 0.35 + 1.0 * (1 if y < 60 else 0), PIT)
                    pane(b, lambda s, yy, o: f(s, yy, o), u, 0.6, 2.8, 8.6, "arch", 0.8 + 1.0 * (1 if y < 60 else 0), FIRE, GLOW)
            for u in (-13, 0, 13):                                            # teeth along its rim
                claw(b, cx + nx * e + nz * u, Y + 169, HZ + nz * e - nx * u, nx, nz, 15 if u else 20, 4, 0.2, 0.0)
        revolve(b, cx, Y + 170, HZ, [(17, -1), (14.5, 34), (18, 40), (18, 45)], 4, WHITE, S.trim, phase=ph)
        for i in range(4):
            a = math.pi / 4 + i * math.pi / 2
            claw(b, cx + 17.4 * math.sin(a), Y + 214, HZ + 17.4 * math.cos(a), math.sin(a), math.cos(a), 24, 5, 0.18, -0.1)
        for i in range(4):
            slit(b, cx, HZ, 15.6, Y + 184, i * math.pi / 2, 3.6, 9, 4)
        fire(b, cx, Y + 215, HZ, 6.5)
    # ---- the rampart from cliff to cliff
    WX, WH = 248.0, 66.0
    for side in (-1, 1):
        a, c = ((WX, 0), (52, 0)) if side > 0 else ((-52, 0), (-WX, 0))
        K.wall_run(b, a, c, 0, WH, 28, S, wc=S.trim, base=-12, merlon=9.5, mh=6, batter=5.0, slits=0, ends=True)
        obox(b, Frame(side * (WX + 52) / 2, 0, 0, 0), -(WX - 52) / 2, (WX - 52) / 2, WH - 9, WH - 5, 14, 16.4, WHITE, mul(S.trim, 1.2), bottom=True)
        for q in range(7):
            x = side * (66 + q * 29.5)
            f = Frame(x, 0, 14, 0)
            for (h0, h1, w, d0, d1) in ((-12, 30, 6.5, 15, 10), (30, WH - 6, 5.2, 10, 4)):
                b.face([f(-w, h0, d0), f(w, h0, d0), f(w * 0.85, h1, d1), f(-w * 0.85, h1, d1)], WHITE, mul(S.trim, 1.14), d=(0, 0.2, 1))
                for s in (-1, 1):
                    b.face([f(s * w, h0, d0), f(s * w * 0.85, h1, d1), f(s * w * 0.85, h1, 0), f(s * w, h0, 0)], WHITE, mul(S.trim, 0.92), d=(s, 0, 0))
            claw(b, x, WH - 6, 17.5, 0, 1, 26, 5, 0.36, 0.4)
            if q < 6:
                g = Frame(x + side * 14.7, 0, 14.2, 0)
                pane(b, lambda s, yy, o: g(s, yy, o), 0, 38, 3.6, 10, "arch", 0.7, PIT)
                pane(b, lambda s, yy, o: g(s, yy, o), 0, 39.4, 1.9, 7, "arch", 1.0, FIRE, GLOW)
        for q in range(4):
            fire(b, side * (84 + q * 46), WH, -5, 2.8)
        black_tower(b, side * 154, 2, 13, 0, 92, S, n=6, foot=12, lit=3, fins=0, roof=34)
    # ---- the gate: two towers, one gate of iron in two leaves under a deep arch
    f = Frame(0, 0, 0, 0)
    obox(b, f, -46, 46, -12, 88, -20, 19, WHITE, S.trim)
    obox(b, f, -48, 48, 88, 97, -22, 22, WHITE, mul(S.trim, 1.08), bottom=True)
    g = Frame(0, 0, 19, 0)
    K.deep_gate(b, g, 23, 62, "arch", rings=4, step=3.4, depth=9, mat=WHITE, col=mul(S.trim, 1.2), dark=PIT)
    for s in (-1, 1):                                                         # the iron leaves, barred and studded
        P_ = [(s * 0.5, 0), (s * 22, 0), (s * 22, 31), (s * 16, 46), (s * 8, 56), (s * 0.5, 61)]
        b.face([g(u, v, 1.0) for u, v in P_], PAINT, mul(IRON, 1.5), d=(0, 0, 1))
        for v in (4, 14, 24, 34, 44):
            wv = 22 if v < 31 else 22 - (v - 31) * 0.5
            obox(b, g, min(s * 0.6, s * wv), max(s * 0.6, s * wv), v, v + 2.2, 1.0, 2.2, PAINT, mul(IRON, 2.3), bottom=True)
            for k in range(4):
                cone_u = s * (3 + k * wv / 4.6)
                obox(b, g, cone_u - 0.7, cone_u + 0.7, v + 0.4, v + 1.8, 2.2, 3.2, PAINT, mul(IRON, 3.0))
        obox(b, g, min(s * 0.4, s * 2.2), max(s * 0.4, s * 2.2), 0, 58, 1.0, 2.6, PAINT, mul(IRON, 2.0))
    for i in range(9):
        claw(b, -40 + i * 10, 96, 21, 0, 1, 20 if i % 2 else 13, 4, 0.3, 0.34)
    for s in (-1, 1):
        black_tower(b, s * 54, 2, 20, 0, 128, S, n=6, foot=12, lit=5, fins=6, roof=44)
        fire(b, s * 30, 97, 8, 4)
    # ---- the Desolation: slag-heaps, cones of fire-blasted earth, ash-choked pools
    big = [(-150, 300, 58, 36), (142, 326, 52, 30)]
    for (x0, z0, r, h) in big:
        fn = lambda x, z: max(0.0, h * (1 - smooth(0.2, 1.0, math.hypot(x - x0, z - z0) / (r * (1 + 0.12 * math.sin(5 * math.atan2(z - z0, x - x0) + x0))))) + 2.5 * fbm(x, z, 14, 2, 6.0))      # noqa: E731
        radial(b, x0, z0, r * 1.15, 6, 26, fn, lambda x, z, y, n: (ROCKP, mul((0.169, 0.164, 0.154), 0.84 + 0.26 * fbm(x, z, 12, 2, 2.0))), skirt=-4)
    placed = []
    for _ in range(500):
        x, z = rng.uniform(-345, 345), rng.uniform(170, 372)
        r, h = rng.uniform(9, 22), rng.uniform(8, 26)
        if len(placed) >= 24 or abs(x) < 40 or any(math.hypot(x - px, z - pz) < pr + r for px, pz, pr in placed) or \
                any(math.hypot(x - px, z - pz) < pr for px, pz, pr in ((-HX, HZ, 140), (HX, HZ, 140), (-150, 300, 74), (142, 326, 70))):
            continue
        placed.append((x, z, r))
        n = 8
        pts = [(x + r * rng.uniform(0.8, 1.2) * math.cos(math.tau * i / n), z + r * rng.uniform(0.8, 1.2) * math.sin(math.tau * i / n)) for i in range(n)]
        col = mul(rng.choice([(0.169, 0.17, 0.165), (0.197, 0.159, 0.121), (0.141, 0.159, 0.176)]), rng.uniform(0.85, 1.1))
        for i in range(n):
            j = (i + 1) % n
            q0, q1 = (x + (pts[i][0] - x) * 0.45, h * (0.62 + 0.05 * (i % 2)), z + (pts[i][1] - z) * 0.45), (x + (pts[j][0] - x) * 0.45, h * (0.62 + 0.05 * (j % 2)), z + (pts[j][1] - z) * 0.45)
            b.face([(pts[i][0], -3, pts[i][1]), (pts[j][0], -3, pts[j][1]), q1, q0], ROCKP, mul(col, rng.uniform(0.9, 1.08)), away=(x, 0, z))
            b.face([q0, q1, (x, h, z)], ROCKP, mul(col, 1.12), away=(x, -h, z))
    for _ in range(9):
        x, z = rng.choice((-1, 1)) * rng.uniform(60, 330), rng.uniform(180, 362)
        if all(math.hypot(x - px, z - pz) > pr + 16 for px, pz, pr in placed):
            r = rng.uniform(10, 20)
            b.face([(x + r * rng.uniform(0.75, 1.2) * math.cos(math.tau * i / 10), 0.6, z + 0.7 * r * rng.uniform(0.75, 1.2) * math.sin(math.tau * i / 10)) for i in range(10)], PAINT, (0.055, 0.06, 0.045), d=(0, 1, 0))
    return b, (760, 760), 400


def _fin(b, a, pts, w, mat=WHITE, col=(0.3, 0.29, 0.29), y0=0.0):
    """A buttress standing out from the axis toward `a`: pts [(outer radius, inner radius, y)] from the foot up."""
    ox, oz = math.sin(a), math.cos(a)
    q = lambda rr, y, s: (ox * rr - oz * w / 2 * s, y0 + y, oz * rr + ox * w / 2 * s)      # noqa: E731
    for (r0, s0, h0), (r1, s1, h1) in zip(pts[:-1], pts[1:]):
        b.face([q(r0, h0, -1), q(r0, h0, 1), q(r1, h1, 1), q(r1, h1, -1)], mat, mul(col, 1.16), d=(ox, 0.3, oz))
        for s in (-1, 1):
            b.face([q(r0, h0, s), q(r1, h1, s), q(s1, h1, s), q(s0, h0, s)], mat, mul(col, 0.88), d=(-oz * s, 0, ox * s))


def _dark_tower(ruined):
    b = B(202)
    rng = b.rng
    S = BLACK
    wc = S.trim
    Y0 = 166.0
    PH = math.pi / 8

    def spur(x, z):
        r, a = math.hypot(x, z), math.atan2(x, z)
        rad = 700 + 90 * fbm(math.cos(a) * 60, math.sin(a) * 60, 30, 2, 3.3)
        t = r / rad
        h = 165 * max(0.0, 1 - t ** 2.2) + 120 * max(0.0, min(1.0, -z / 700)) * max(0.0, 1 - t ** 1.6)
        ridges = 52 * (1 - abs(fbm(x, z, 170, 3, 3.1))) ** 2.5 * min(t * 2, 1) * max(0.0, 1 - t)
        v = h + ridges + (18 * fbm(x, z, 110, 3, 3.0) + 8 * fbm(x, z, 34, 2, 4.0)) * min(t * 1.5, 1)
        if 426 < r < 482 and abs(a) > 0.06:                                   # the pits about the throne
            return 2.0 + 6 * fbm(x, z, 40, 2, 6.0)
        return min(v, 163) if r < 424 else (_dive(v - 6) if r > 560 else max(v, 0.0))
    radial(b, 0, 0, 860, 16, 96, spur, lambda x, z, y, n: (ROCKP, mul((0.1, 0.1, 0.1) if y > 14 or not 420 < math.hypot(x, z) < 490 else (0.0564, 0.053, 0.055),
           (0.56 + 0.46 * n.y) * (0.88 + 0.22 * fbm(x, z, 60, 2, 1.0)))), rings=[0, 220, 416, 427, 440, 466, 481, 505, 535, 570, 610, 655, 705, 760, 815, 860], skirt=-10,
           warp=lambda th, r: 1.0 if r < 500 or r > 850 else 1 + 0.02 * math.sin(th * 31 + r))
    for i in range(0 if ruined else 16):                                      # fires down in the pits
        x, z = P(math.tau * (i + 0.5) / 16, 453)
        fire(b, x, 6, z, 9)
    K.plate(b, [P(math.tau * (i + 0.5) / 16, 402) for i in range(16)], Y0, ROCKP, (0.113, 0.117, 0.121), skirt=0, skirt_col=(0.141, 0.143, 0.143), cells=60)
    # ---- the bridge over the pit to the gate of steel
    for k in range(5):
        if ruined and k in (1, 2):
            continue                                                          # (the bridge broken mid-span)
        z0, z1 = 418 + k * 40, 458 + k * 40
        zm = (z0 + z1) / 2
        for s in (-1, 1):
            q = [(s * 24, Y0 + 2, z0), (s * 24, Y0 + 2, z1), (s * 24, Y0 - 60, z1), (s * 24, Y0 - 34, z1 - 7), (s * 24, Y0 - 16, zm), (s * 24, Y0 - 34, z0 + 7), (s * 24, Y0 - 60, z0)]
            b.face(q[:2] + [q[3], q[4]], WHITE, wc, d=(s, 0, 0))
            b.face([q[0], q[4], q[5]], WHITE, wc, d=(s, 0, 0))
            b.face([q[1], q[2], q[3]], WHITE, wc, d=(s, 0, 0))
            b.face([q[0], q[5], q[6]], WHITE, wc, d=(s, 0, 0))
            obox(b, Frame(s * 24, 0, zm, 0), -2.5, 2.5, Y0 + 2, Y0 + 12, -20, 20, WHITE, mul(wc, 1.12))
            claw(b, s * 25, Y0 - 4, z1, s, 0, 46, 8, 0.32, 0.18)
        obox(b, Frame(0, 0, z1, 0), -22, 22, -10, Y0 - 30, -7, 7, WHITE, mul(wc, 0.9), top=False)
    for z0, z1 in (((410, 456), (542, 620)) if ruined else ((410, 620),)):
        b.face([(-24, Y0 + 2, z0), (24, Y0 + 2, z0), (24, Y0 + 2, z1), (-24, Y0 + 2, z1)], ROCKP, (0.197, 0.201, 0.198), d=(0, 1, 0))
    if ruined:
        _cast_down(b, S, Y0)
        return b, (1760, 1760), 330
    # ---- two curtains, wall upon wall, with their towers
    for (rad, n, h, tr, th, thick) in ((398, 16, 44, 19, 86, 16), (300, 12, 84, 26, 140, 22)):
        pts = [P(math.tau * (i + 0.5) / n, rad) for i in range(n)][::-1]
        for i in range(n):
            p, q = pts[i], pts[(i + 1) % n]
            if p[1] > 0 and abs(p[0] + q[0]) < 1 and rad > 350:
                for e, a_, c_ in ((0, p, (math.copysign(56, p[0]), p[1])), (1, (math.copysign(56, q[0]), q[1]), q)):
                    K.wall_run(b, a_, c_, Y0, Y0 + h, thick, S, wc=wc, base=Y0 - 130, merlon=15, mh=8, batter=6, ends=False)
                continue
            K.wall_run(b, p, q, Y0, Y0 + h, thick, S, wc=wc, base=Y0 - (130 if rad > 350 else 10), merlon=15, mh=8, batter=6, ends=False)
            L = math.hypot(q[0] - p[0], q[1] - p[1])
            tx, tz = (q[0] - p[0]) / L, (q[1] - p[1]) / L
            for k in range(3):
                s = L * (k + 1) / 4
                x, z = p[0] + tx * s + tz * thick * 0.5, p[1] + tz * s - tx * thick * 0.5
                claw(b, x, Y0 + h - 9, z, tz, -tx, 34, 6, 0.36, 0.42)
                f = Frame(x, Y0 + h * 0.5, z, math.atan2(tz, -tx))
                if k != 1:
                    pane(b, lambda s, yy, o: f(s, yy, o), 0, 0, 5, 14, "arch", 1.4, FIRE, GLOW)
        for i, (x, z) in enumerate(pts):
            black_tower(b, x, z, tr, Y0, th + rng.uniform(-8, 14), S, n=6, fins=6, lit=3, foot=100 if rad > 350 else 10, roof=th * 0.62)
    f = Frame(0, Y0, 394, 0)                                                  # the gate-house: the gate of steel
    obox(b, f, -58, 58, -130, 104, -26, 22, WHITE, wc)
    obox(b, f, -61, 61, 104, 116, -29, 26, WHITE, mul(wc, 1.1), bottom=True)
    K.deep_gate(b, Frame(0, Y0 + 2, 416, 0), 19, 66, "arch", rings=4, step=4.0, depth=10, mat=WHITE, col=mul(wc, 1.25), dark=mul(IRON, 1.6))
    g = Frame(0, Y0 + 2, 417.5, 0)
    for u in range(-3, 4):
        obox(b, g, u * 5.4 - 0.9, u * 5.4 + 0.9, 0, 62 - abs(u) * 7, 0, 1.6, PAINT, mul(IRON, 3.2))
    for v in (8, 22, 36):
        obox(b, g, -18, 18, v, v + 2.6, 0, 2.2, PAINT, mul(IRON, 2.6), bottom=True)
    for i in range(7):
        claw(b, -48 + i * 16, Y0 + 115, 419, 0, 1, 34 if i % 2 == 0 else 22, 7, 0.3, 0.3)
    for s in (-1, 1):
        black_tower(b, s * 66, 402, 28, Y0, 168, S, n=8, fins=8, lit=5, foot=120, roof=96)
    for i in range(9):
        a = math.tau * (i + 0.5) / 9
        fire(b, *(lambda p: (p[0], Y0, p[1]))(P(a, 350)), 8)
    # ---- the keep: tier upon tier, eight-sided, finned, battlemented
    tiers = [(252, 0, 150), (200, 150, 290), (154, 290, 420), (116, 420, 540), (90, 540, 640)]
    for k, (r, ya, yb) in enumerate(tiers):
        ya, yb = Y0 + ya, Y0 + yb
        r1 = r * 0.93
        revolve(b, 0, 0, 0, [(r * 1.03, ya - 4), (r, ya + 24), (r1, yb - 26), (r1 + 9, yb - 12), (r1 + 9, yb)], 8, WHITE, mul(wc, 1 + 0.03 * k), phase=PH, shade=0.14)
        b.face([(x, yb, z) for x, z in circle(0, 0, r1 + 9, 8, PH)], WHITE, mul(wc, 0.8), d=(0, 1, 0))
        ap = math.cos(PH)
        for i in range(8):
            a = math.tau * (i + 0.5) / 8
            _fin(b, a, [(r + 26, r * 0.8, ya - 4), (r + 14, r * 0.8, ya + (yb - ya) * 0.55), (r1 + 8, r * 0.8, yb - 8)], 24 - 3 * k, col=wc)
            claw(b, (r1 + 8) * math.sin(a), yb - 9, (r1 + 8) * math.cos(a), math.sin(a), math.cos(a), 78 - 8 * k, 15 - 2 * k, 0.2, 0.02, back=2.6)
            th = math.tau * i / 8
            m = 5 - k if k < 4 else 1
            L = 2 * r1 * math.sin(PH)
            fr = Frame((r1 + 9) * ap * math.sin(th), yb, (r1 + 9) * ap * math.cos(th), th)
            q = max(3, int(L / 20))
            for j in range(q):                                                # battlements
                u = (j - (q - 1) / 2) * L / q
                obox(b, fr, u - L / q * 0.29, u + L / q * 0.29, 0, 10, -5, 0.4, WHITE, mul(wc, 1.12))
            for row in range(3 if yb - ya > 120 else 2):
                y = ya + (yb - ya) * (0.2 + 0.24 * row)
                rr = (r + (r1 - r) * max(0, (y - ya - 24) / (yb - ya - 50))) * ap
                g = Frame(rr * math.sin(th), y, rr * math.cos(th), th)
                for j in range(m):
                    u = (j - (m - 1) / 2) * L * 0.78 / max(1, m)
                    pane(b, lambda s, yy, o: g(s, yy, o), u, -2, 9, 23, "arch", 0.8, PIT)
                    if rng.random() < 0.62:
                        pane(b, lambda s, yy, o: g(s, yy, o), u, 0, 5, 17, "arch", 1.8, FIRE, GLOW)
    # ---- tower upon tower: lesser towers rising from the tiers at many heights, bridges to the keep
    for (rr, n, rt, ya, yb, ph) in ((226, 8, 26, 150, 470, 0.0), (177, 8, 20, 290, 600, 0.0), (134, 4, 17, 420, 730, math.pi / 4)):
        for i in range(n):
            a = ph + math.tau * i / n
            if rr == 177:
                a += 0.0
            h = (yb - ya) * (0.58 + 0.42 * ((i * 5 + 3) % n) / n)
            x, z = P(a, rr)
            top = black_tower(b, x, z, rt, Y0 + ya, h, S, n=6, fins=0, lit=5, foot=0, roof=rt * 3.4)
            yb_ = top - rt * 2.2
            inner = [t for t in tiers if Y0 + t[1] < yb_ - 12 < Y0 + t[2]]
            if inner:                                                         # a bridge on a half-arch
                ri = inner[0][0] * 0.9
                w = 5.0
                ox, oz = math.sin(a), math.cos(a)
                q = lambda r_, y, s: (ox * r_ - oz * w * s, y, oz * r_ + ox * w * s)      # noqa: E731
                r_o = rr - rt * 0.7
                if r_o - ri > 6:
                    b.face([q(ri, yb_, -1), q(ri, yb_, 1), q(r_o, yb_, 1), q(r_o, yb_, -1)], WHITE, mul(wc, 1.05), d=(0, 1, 0))
                    for s in (-1, 1):
                        b.face([q(ri, yb_ + 4, s), q(r_o, yb_ + 4, s), q(r_o, yb_ - 6, s), q(ri, yb_ - 26, s)], WHITE, wc, d=(-oz * s, 0, ox * s))
    # ---- the topmost tower: setbacks, flying ribs, the iron crown, the Window of the Eye
    ys = Y0 + 640
    prof = [(80, -4), (74, 30), (64, 138), (72, 150), (72, 160), (58, 160), (51, 286), (59, 298), (59, 308), (46, 308), (41, 392), (60, 420), (60, 436)]
    revolve(b, 0, ys, 0, prof, 8, WHITE, mul(wc, 1.12), phase=PH, shade=0.14)
    b.face([(x, ys + 436, z) for x, z in circle(0, 0, 60, 8, PH)], PAINT, IRON, d=(0, 1, 0))
    for i in range(8):
        a = math.tau * (i + 0.5) / 8
        ox, oz = math.sin(a), math.cos(a)
        _fin(b, a, [(150, 126, -222), (131, 108, -90), (104, 84, 90), (78, 60, 250), (54, 40, 372)], 11, col=mul(wc, 1.05), y0=ys)      # flying ribs
        for (r, y, h, w) in ((71, 159, 54, 10), (58, 307, 48, 9)):
            claw(b, ox * r, ys + y, oz * r, ox, oz, h, w, 0.24, 0.05, back=2.4)
        claw(b, ox * 59, ys + 434, oz * 59, ox, oz, 190, 21, 0.2, -0.1, back=2.6)      # the crown's cruel pinnacles
        a2 = math.tau * i / 8
        c = 60 * math.cos(PH)
        claw(b, c * math.sin(a2), ys + 434, c * math.cos(a2), math.sin(a2), math.cos(a2), 104, 15, 0.26, 0.0, back=2.2)
        for (r, y, w, h) in ((71, 60, 9, 26), (67, 104, 9, 26), (56, 190, 8, 24), (53.4, 238, 8, 24), (44.5, 326, 7, 20)):
            if not (y == 326 and i == 0):
                slit(b, 0, 0, r, ys + y, a2, w * 0.7, h, 8, lit=(i + y) % 3 != 0)
    revolve(b, 0, ys + 436, 0, [(34, 0), (31, 40), (37, 48), (20, 100), (0, 210)], 8, PAINT, mul(IRON, 1.2), phase=PH, shade=0.22)
    g = Frame(0, ys + 318, 43.2 * math.cos(PH), 0)                            # the Window: a slit pupil in a lidless frame of fire
    at = lambda s, yy, o: g(s, yy, o)                                         # noqa: E731
    out = (0, 0, 1)
    E = lambda w, h, o: [at(w * math.copysign(abs(math.sin(t)) ** 1.0, math.sin(t)), 34 + h * math.cos(t), o) for t in (math.tau * k / 12 for k in range(12))]      # noqa: E731
    b.face(E(22, 40, 3.0), PAINT, mul(IRON, 1.7), d=out)
    b.face(E(17, 34, 4.0), GLOW, (1.0, 0.2, 0.03), d=out)
    b.face(E(10, 29, 5.0), GLOW, (1.0, 0.6, 0.14), d=out)
    b.face([at(0, 7, 6.0), at(3.2, 34, 6.0), at(0, 61, 6.0), at(-3.2, 34, 6.0)], PAINT, (0.01, 0.005, 0.005), d=out)
    return b, (1760, 1760), ys + 646


def _cast_down(b, S, Y0):
    """What was left of the Dark Tower: 'levelled, but its foundations remained'."""
    rng = b.rng
    wc = S.trim
    for (rad, n, h, tr, thick) in ((398, 16, 40, 19, 16), (300, 12, 66, 26, 22)):
        pts = [P(math.tau * (i + 0.5) / n, rad) for i in range(n)][::-1]
        for i in range(n):
            p, q = pts[i], pts[(i + 1) % n]
            if rad > 350:                                                     # the retaining wall under the court still stands
                K.wall_run(b, p, q, Y0 - 40, Y0 + 3, thick, S, wc=wc, base=Y0 - 130, merlon=0, batter=6, ends=False)
            if not (p[1] > 0 and abs(p[0] + q[0]) < 1) and rng.random() < 0.8:
                _jagged(b, p, q, Y0, h, thick, wc)
            r0 = tr * rng.uniform(0.95, 1.1)                                  # a tower's stump, snapped off aslant
            hh = rng.choice((18, 34, 52, 80)) * rng.uniform(0.8, 1.2)
            _stump(b, p[0], p[1], r0, Y0 - (100 if rad > 350 else 6), Y0 + hh, 6, wc)
            _blocks(b, p[0], Y0, p[1], tr * 2.6, 9, (5, 15), wc)
    for (r, y0, y1, n) in ((252, 0, 62, 8), (200, 62, 118, 8)):               # the lowest tiers of the great base, torn open
        P0 = circle(0, 0, r * 1.03, n, math.pi / 8)
        P1 = circle(0, 0, r * 0.98, n, math.pi / 8)
        for i in range(n):
            j = (i + 1) % n
            m = 7
            for k in range(m):
                t0, t1 = k / m, (k + 1) / m
                L = lambda A, t: (A[i][0] + (A[j][0] - A[i][0]) * t, A[i][1] + (A[j][1] - A[i][1]) * t)      # noqa: E731
                hh = Y0 + y0 + (y1 - y0) * (1.0 + 0.7 * fbm(P0[i][0] + 60 * t0, P0[i][1], 70, 2, 8.0) - (0.5 if (i * 3 + k) % 9 == 0 else 0))
                (x0, z0), (x1, z1) = L(P0, t0), L(P0, t1)
                (u0, w0), (u1, w1) = L(P1, t0), L(P1, t1)
                c = mul(wc, rng.uniform(0.85, 1.12))
                b.face([(x0, Y0 + y0 - 4, z0), (x1, Y0 + y0 - 4, z1), (u1, hh, w1), (u0, hh, w0)], WHITE, c, away=(0, Y0, 0))
                f = 0.84
                b.face([(u0, hh, w0), (u1, hh, w1), (u1 * f, hh, w1 * f), (u0 * f, hh, w0 * f)], WHITE, mul(c, 1.1), d=(0, 1, 0))
                b.face([(u0 * f, hh, w0 * f), (u1 * f, hh, w1 * f), (u1 * f, Y0 + y0, w1 * f), (u0 * f, Y0 + y0, w0 * f)], WHITE, mul(c, 0.7), to=(0, Y0, 0))
                for (A, t) in (((u0, w0), 0), ((u1, w1), 1)):
                    b.face([(A[0], hh, A[1]), (A[0] * f, hh, A[1] * f), (A[0] * f, hh - 40, A[1] * f), (A[0], hh - 40, A[1])], WHITE, mul(c, 0.8), d=((x1 - x0) * (1 if t else -1), 0, (z1 - z0) * (1 if t else -1)))
            a = math.tau * (i + 0.5) / n
            if i % 3:
                _fin(b, a, [(r + 26, r * 0.8, y0 - 4), (r + 16, r * 0.8, y1 * rng.uniform(0.7, 1.05))], 24, col=wc, y0=Y0)
    # the heap within: the tower's own height fallen in on itself, slabs and iron sticking out of it
    heap = lambda x, z: Y0 + 40 + 96 * smooth(200, 20, math.hypot(x, z)) + 16 * fbm(x, z, 44, 3, 5.0)      # noqa: E731
    radial(b, 0, 0, 206, 8, 32, heap, lambda x, z, y, n: (ROCKP, mul((0.141, 0.146, 0.149), 0.84 + 0.26 * fbm(x, z, 30, 2, 2.0))), skirt=Y0)
    for _ in range(46):
        x, z = P(rng.uniform(0, math.tau), 190 * math.sqrt(rng.random()))
        _blocks(b, x, heap(x, z), z, 10, 2, (8, 24), wc)
    for _ in range(16):
        a = rng.uniform(0, math.tau)
        x, z = P(a, rng.uniform(20, 170))
        claw(b, x, heap(x, z) - 6, z, math.sin(a), math.cos(a), rng.uniform(40, 80), rng.uniform(6, 11), 0.4, rng.uniform(0.3, 0.9))
    for _ in range(40):
        x, z = P(rng.uniform(0, math.tau), rng.uniform(262, 384))
        _blocks(b, x, Y0, z, 16, 4, (5, 17), wc)


def _blocks(b, x, y, z, r, n, size, wc):
    rng = b.rng
    for _ in range(n):
        s = rng.uniform(*size)
        f = Frame(x + rng.uniform(-r, r), y, z + rng.uniform(-r, r), rng.uniform(0, math.tau))
        w, h, d, t = s, s * rng.uniform(0.5, 0.9), s * rng.uniform(0.6, 1.5), rng.uniform(-0.5, 0.5) * s
        P8 = [f(u, v + (t if u > 0 else 0) * 0.5, q) for v in (-s * 0.4, h) for (u, q) in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))]
        c = mul(wc, rng.uniform(0.85, 1.25))
        ctr = f(0, 0, 0)
        for q in ((0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)):
            b.face([P8[k] for k in q], WHITE, c, away=tuple(ctr))


def _stump(b, x, z, r, y0, y1, n, wc):
    a = b.rng.uniform(0, math.tau)
    P0, P1 = circle(x, z, r * 1.2, n, math.pi / n), circle(x, z, r * 0.96, n, math.pi / n)
    H = [y1 + r * 1.1 * math.cos(math.tau * i / n - a) + b.rng.uniform(-3, 3) for i in range(n)]
    for i in range(n):
        j = (i + 1) % n
        b.face([(P0[i][0], y0, P0[i][1]), (P0[j][0], y0, P0[j][1]), (P1[j][0], H[j], P1[j][1]), (P1[i][0], H[i], P1[i][1])], WHITE, wc, away=(x, y0, z))
        b.face([(P1[i][0], H[i], P1[i][1]), (P1[j][0], H[j], P1[j][1]), (x, y1 - r * 0.6, z)], WHITE, mul(wc, 0.7), d=(0, 1, 0))


def _jagged(b, p, q, y0, h, thick, wc):
    """A stretch of thrown-down wall: blocks of it still up to different heights, a gap or two."""
    rng = b.rng
    L = math.hypot(q[0] - p[0], q[1] - p[1])
    yaw = math.atan2(q[0] - p[0], q[1] - p[1])
    n = max(3, int(L / 15))
    g = rng.randrange(n)
    for i in range(n):
        hh = h * rng.uniform(0.3, 1.0) * (0.15 if i == g else 1)
        t = (i + 0.5) / n
        f = Frame(p[0] + (q[0] - p[0]) * t, y0, p[1] + (q[1] - p[1]) * t, yaw)
        obox(b, f, -thick / 2, thick / 2, -4, hh, -L / n / 2, L / n / 2, WHITE, mul(wc, rng.uniform(0.9, 1.12)))


def barad_dur():
    """RotK VI-2, VI-3 (and the vision on Mount Doom), FR II-10: the Dark Tower on a spur of the Ash Mountains, a mountain-throne above
    immeasurable pits; 'wall upon wall, battlement upon battlement, black, immeasurably strong, mountain of iron, gate of
    steel, tower of adamant'; great courts, dungeons, eyeless prisons sheer as cliffs; the vast bridge over the pit to the gate;
    the cruel pinnacles and iron crown of the topmost tower, and the Window of the Eye looking toward Mount Doom."""
    return _dark_tower(False)


def barad_dur_ruins():
    """The Hobbit's time (TA 2941): the Dark Tower between its overthrow (SA 3441) and Sauron's rebuilding (TA 2951, LotR Appendix B):
    'the Dark Tower was levelled, but its foundations remained' (Silm, Of the Rings of Power): the spur and its cold pits,
    the bridge broken mid-span, the curtains thrown down, the lowest tiers of the great base torn open about a mountain
    of fallen stone and iron. No keep, no crown, no Eye."""
    return _dark_tower(True)


def ruin_tower():
    """A ruined watch-tower of the Dúnedain (kit): a broken ring of wall on its battered foot, a stair still climbing within, fallen
    stones and thorn about it."""
    import ruins_kit as RK
    b = B(305)
    rng = b.rng
    S = Style(walls=[(0.74, 0.7, 0.62)], trim=(0.78, 0.74, 0.65), roofs=[(0.3, 0.28, 0.28)])
    F._ground_disc(b, 44, (0.9, 0.95, 0.8), mat=F.GRASSP)
    n = 14
    for i in range(n):
        a0, a1 = math.tau * i / n, math.tau * (i + 1) / n
        h0, h1 = (6 + 30 * abs(math.sin(a / 2 + 0.5)) ** 1.6 for a in (a0, a1))
        q = lambda a, r, y: (r * math.sin(a), y, r * math.cos(a))             # noqa: E731
        c = mul(S.trim, rng.uniform(0.88, 1.06))
        st = 3
        for k in range(st):                                                   # in courses, the top stepped
            aa, ab = a0 + (a1 - a0) * k / st, a0 + (a1 - a0) * (k + 1) / st
            h = h0 + (h1 - h0) * (k + 0.5) / st + rng.uniform(-1.6, 1.6)
            b.face([q(aa, 15, -4), q(ab, 15, -4), q(ab, 12.6, 6), q(aa, 12.6, 6)], WHITE, c, away=(0, 0, 0))
            b.face([q(aa, 12.6, 6), q(ab, 12.6, 6), q(ab, 12.0, h), q(aa, 12.0, h)], WHITE, c, away=(0, 5, 0))
            b.face([q(aa, 9.2, 0), q(ab, 9.2, 0), q(ab, 9.4, h), q(aa, 9.4, h)], WHITE, mul(c, 0.72), to=(0, 5, 0))
            b.face([q(aa, 9.4, h), q(ab, 9.4, h), q(ab, 12.0, h), q(aa, 12.0, h)], WHITE, mul(c, 1.05), d=(0, 1, 0))
            for a in (aa, ab):
                b.face([q(a, 9.4, h - 5), q(a, 12.0, h - 5), q(a, 12.0, h), q(a, 9.4, h)], WHITE, mul(c, 0.9), d=(math.cos(a) * (1 if a == ab else -1), 0, -math.sin(a) * (1 if a == ab else -1)))
        if h0 > 16 and i % 3 == 0:
            fr = Frame(12.3 * math.sin((a0 + a1) / 2), 12, 12.3 * math.cos((a0 + a1) / 2), (a0 + a1) / 2)
            pane(b, lambda s, yy, o: fr(s, yy, o), 0, 0, 1.5, 4.6, "arch", 0.2, PIT)
        if i < 11:                                                            # the stair within
            am = 1.6 + math.tau * i / n
            if 6 + 30 * abs(math.sin(am / 2 + 0.5)) ** 1.6 > 4 + i * 2.1:
                x, z = P(am, 7.6)
                obox(b, Frame(x, 0, z, am), -2.2, 2.2, 1 + i * 2.1, 2 + i * 2.1, -1.9, 1.9, WHITE, mul(S.trim, 0.95), bottom=True)
    RK.rubble(b, 14, 0, 10, 12, 16, size=(1.6, 4.4), col=S.trim)
    RK.rubble(b, -4, 0, 2, 6, 8, size=(1.2, 2.8), col=S.trim)
    for _ in range(9):
        x, z = P(rng.uniform(0, math.tau), rng.uniform(20, 38))
        RK.scrub(b, x, 0.2, z, rng.uniform(1.8, 3.4))
    return b, (90, 90), 38


def ruin_town():
    """A town long forsaken (kit): roofless houses along two streets grown green, a broken wall and gate, the shell of a hall, columns."""
    import ruins_kit as RK
    b = B(306)
    rng = b.rng
    S = Style(walls=[(0.76, 0.71, 0.62), (0.68, 0.64, 0.57)], trim=(0.8, 0.76, 0.67), roofs=[(0.4, 0.34, 0.31)], chimney=0)
    F._ground_disc(b, 176, (0.9, 0.95, 0.8), mat=F.GRASSP)
    y = lambda x, z: 0.4                                                      # noqa: E731
    plots = K.Plots()
    plots.add(0, 0, 60, 50, 0)
    pts = [P(math.tau * (i + 0.5) / 10, 146) for i in range(10)][::-1]
    for i in range(10):
        p, q = pts[i], pts[(i + 1) % 10]
        if rng.random() < 0.78 and not (p[1] > 0 and abs(p[0] + q[0]) < 1):
            RK.wall_run(b, p, q, 0.4, 10, 4.5, S)
        RK.round_tower(b, *p, 7, 0.4, 19, S)
    RK.gatehouse(b, Frame(0, 0.4, 139, 0), 34, 16, S, depth=12, tower_r=7.5)
    RK.hall(b, Frame(0, 0.4, -6, 0), 22, 42, 13, S)
    RK.colonnade(b, Frame(0, 0.4, 32, 0), 44, 11, 8, WHITE, S.trim)
    for way in ([(0, 130), (0, 44)], K.arc(0, 0, 62, 0.3, math.tau - 0.3), K.arc(0, 0, 106, 0.12, math.tau - 0.12)):
        RK.street(b, way, S, plots, y, W=(13, 20), D=(11, 14), H=(6, 11), miss=0.3, gap=(1, 9), width=8)
    for _ in range(60):
        x, z = P(rng.uniform(0, math.tau), rng.uniform(20, 165))
        if plots.take(x, z, 5, 5, 0):
            RK.scrub(b, x, 0.3, z, rng.uniform(2, 4.5))
    return b, (352, 352), 26
