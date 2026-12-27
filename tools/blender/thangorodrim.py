"""Thangorodrim and the gates of Angband (Beleriand's set, make_map_beleriand.py). A landform piece: the atlas draws it as it draws the terrain, wider than life and twice as tall as
broad (settlements.js SCALE_OVERRIDE), on a plain levelled for it (heroes.js). Original design from the text only; nothing is copied from maps, films, games or paintings."""
import math

import shadow_forts as SF
from dwarf_halls import Onto
from landkit import Land, blocks, limb, loft
from make_map_free import B, GLOW, PAINT, ROCK, Frame, beam, fbm, ico, mul, obox, smooth

# (x, z) of the summit, the radius of the foot, the height over the plain, a seed. The middle one is over the gates.
TOWERS = [(0.0, -700.0, 2550.0, 4600.0, 1.0), (-4300.0, -2300.0, 2150.0, 3900.0, 2.0), (4300.0, -2300.0, 2150.0, 3900.0, 3.0)]
# lesser horns on their shoulders
HORNS = [(-1500.0, -150.0, 900.0, 2500.0, 4.0), (1560.0, -350.0, 860.0, 2200.0, 5.0), (300.0, -2200.0, 1000.0, 3000.0, 6.0), (-5700.0, -1500.0, 850.0, 2100.0, 7.0),
         (-3500.0, -3700.0, 820.0, 2500.0, 8.0), (5800.0, -1400.0, 850.0, 2000.0, 9.0), (3400.0, -3800.0, 820.0, 2600.0, 10.0)]
RIM, GATE_Z = 7600.0, 1900.0
SLAG, GLASS, FIRE = (0.1, 0.092, 0.092), (0.062, 0.057, 0.062), (1.0, 0.33, 0.045)


def _tower(x, z, T):
    """A tower of slag: sheer walls of burnt columns between broken ledges, each stage set back from the last, a jagged crown about a pit of fire. Under its foot: nothing."""
    px, pz, R, H, sd = T
    r, a = math.hypot(x - px, z - pz), math.atan2(z - pz, x - px)
    n = 15 if R > 2000 else 9
    t0 = r / (R * (1 + 0.1 * math.sin(3 * a + sd) + 0.05 * math.sin(7 * a + 2 * sd)))
    st = 5
    i = min(st - 1, int(max(0.0, 1 - t0) * st * 1.1))
    col, edge = blocks(a / math.tau * n, i * 1.0 + 0.5, 1.0, 1.0, sd + 3 * i)         # the columns of this stage
    t = t0 * (1.0 + 0.2 * (col - 0.55) + 0.05 * edge ** 3)
    if t >= 1.0:
        return -200.0
    u = 1 - t
    s = min(st - 0.01, u * st * 1.1)                                          # (the last ledge wide enough for a crown)
    k = math.floor(s)
    f = s - k
    h = H * (0.8 * (k + smooth(0.34, 0.66, f)) / st + 0.2 * u)
    h += 0.035 * H * (blocks(x, z, R * 0.12, R * 0.12, sd + 20)[0] - 0.5) * smooth(0.04, 0.2, u)
    if t0 < 0.135:                                                            # the crown: broken teeth of slag about the pit
        c, e = blocks(a / math.tau * 11, 0.5, 1.0, 1.0, sd + 40)
        h = H * (0.93 + 0.13 * c - 0.05 * e ** 2 - 0.5 * max(0.0, t0 - 0.105)) if t0 > 0.08 else H * 0.84
    return h


def _apron(x, z):
    """The slag and rubble they were heaped from, sinking under the plain at its rim."""
    r = math.hypot(x, z * 1.15)
    h = max(0.13 * H * math.exp(-(math.hypot(x - px, z - pz) / (R * 1.3)) ** 2) for px, pz, R, H, _ in TOWERS)
    h += 220 * max(0.0, 1 - r / RIM) ** 1.6 + 60 * fbm(x, z, 900, 3, 11.0) + 90 * (blocks(x, z, 620, 620, 5.0)[0] - 0.5) * smooth(RIM, RIM * 0.7, r)
    return h * smooth(RIM, RIM * 0.75, r) - 90 * smooth(RIM * 0.55, RIM * 0.97, r) * (1 + 0.5 * math.sin(9 * math.atan2(z, x)))


def thangorodrim():
    """Silm ch. 13 'Of the Return of the Noldor': 'Above the gates of Angband Morgoth piled the thunderous towers of Thangorodrim, that were made of the ash and slag of his subterranean
    furnaces, and the vast refuse of his tunnellings. They were black and desolate and exceedingly lofty; and smoke issued from their tops, dark and foul upon the northern sky.' A
    hundred and fifty leagues from the bridge of Menegroth. At the middle tower's foot the great gates, before them the pits, the slag-hills, the wall and the road over Ard-galen; from
    their vents 'rivers of flame' ran down in the Dagor Bragollach."""
    b = B(9931)
    rng = b.rng
    b.uv_k = 34.0

    def rock(tint=1.0):
        def paint(m, n):
            v = 0.66 + 0.62 * max(0.0, n.y) + 0.14 * n.x + 0.35 * fbm(m.x + m.y, m.z - m.y, 700, 2, 4.0) + 0.12 * smooth(800, 4200, m.y)
            c = SLAG if n.y > 0.6 else GLASS
            if n.y < 0.5 and fbm(m.x + m.z, m.y * 0.35, 380, 2, 9.0) > 0.26:      # scorched red where the fires have been
                c = (0.12, 0.052, 0.042)
            return ROCK, mul(c, v * tint)
        return paint
    ground = Land(b, _apron, [0, 700, 1400, 1800, 2200, 2600, 3000, 3400, 3800, 4200, 4600, 5000, 5400, 5800, 6200, 6600, 7000, 7300, RIM, RIM + 260], 96, rock(0.92), jitter=0.03)
    lands = []
    for T in TOWERS + HORNS:
        px, pz, R, H, sd = T
        big = R > 2000
        sh = [0, 0.078, 0.084, 0.108, 0.134] + [0.134 + 0.95 * k / (28 if big else 13) for k in range(1, (29 if big else 14))]
        lands.append(Land(b, lambda x, z, T=T: _tower(x, z, T), [R * s for s in sh], 120 if big else 54, rock(), jitter=0.006, cx=px, cz=pz))
        b.face([(px + 0.079 * R * math.cos(math.tau * i / 12), H * 0.868, pz + 0.079 * R * math.sin(math.tau * i / 12)) for i in range(12)], GLOW, mul(FIRE, 0.9), d=(0, 1, 0))      # the pit in its crown
        for q in range(11 if big else 5):                                     # the horns of the crown
            a = math.tau * q / (11 if big else 5) + rng.uniform(-0.2, 0.2)
            r, h, w = R * rng.uniform(0.09, 0.115), H * rng.uniform(0.07, 0.15), R * rng.uniform(0.02, 0.034)
            c, s = math.cos(a), math.sin(a)
            y0 = H * 0.86
            limb(b, [(px + r * c * 1.2, y0, pz + r * s * 1.2), (px + r * c * 1.5, y0 + h * 0.75, pz + r * s * 1.5), (px + r * c * 1.15, y0 + h * 1.5, pz + r * s * 1.15)], [w * 1.7, w, w * 0.1], ROCK, mul(GLASS, rng.uniform(0.8, 1.3)), n=5)
    top = lambda x, z: max([ground.at(x, z)] + [L.at(x, z) for L, T in zip(lands, TOWERS + HORNS) if math.hypot(x - T[0], z - T[1]) < T[2] * 1.05])      # noqa: E731

    class All(Land):                                                          # the whole of it as one ground, for the fires to run on
        def __init__(self):
            self.b, self.shape = b, top

        def at(self, x, z):
            return top(x, z)
    whole = All()

    # ---- rivers of flame from the crowns and the ledges, over the slag to the plain
    for (px, pz, R, H, _s), A in zip(TOWERS, ((0.75, 2.45, 1.95, 3.7), (1.3, 2.3, 3.4), (1.75, 0.7, -0.2))):
        for j, a in enumerate(A):
            r = R * (0.17 if j < 2 else 0.4)
            path = whole.fall(px + r * math.cos(a), pz + r * math.sin(a), 95, 62, bend=0.55, stop=-20)
            w = (190, 120)[j] if j < 2 else 90
            whole.lay(path, lambda t, w=w: w * (0.35 + 0.75 * t + 0.22 * math.sin(23 * t + w) + 0.14 * math.sin(51 * t)) * (1 - 0.75 * smooth(0.88, 1.0, t)), GLOW, FIRE, 30, step=70, across=1, soften=2, sunk=60, vary=0.16, clear=3)
    for _ in range(40):                                                       # cracks and pits in the slag
        a, r = rng.uniform(0, math.tau), rng.uniform(2600, 6300)
        x, z = r * math.cos(a), r * math.sin(a) / 1.15
        if abs(x) < 520 and z > 0 or ground.at(x, z) < 15 or top(x, z) > 700:
            continue
        line, d = [(x, z)], rng.uniform(0, math.tau)
        for _k in range(rng.randint(2, 5)):
            d += rng.uniform(-0.8, 0.8)
            line.append((line[-1][0] + 170 * math.cos(d), line[-1][1] + 170 * math.sin(d)))
        whole.lay(line, lambda t: 16 + 74 * math.sin(math.pi * min(1, max(0, t))), GLOW, mul(FIRE, 0.9), 20, step=60, across=1, soften=1, sunk=40, clear=2)

    # ---- the gates of Angband
    Y0, K_ = 250.0, 21.0                                                       # the threshold; the Shadow's kit (shadow_forts.py) at Morgoth's scale
    M = {SF.BLACK.wall_mat: ROCK, PAINT: PAINT, GLOW: GLOW, ROCK: ROCK, SF.ROCKP: ROCK}
    big = lambda s, x, y, z: Onto(b, M, s, (x, y, z), lambda p, m, c: mul(c, 1.35) if m == ROCK else c)      # noqa: E731
    obox(b, Frame(0, 0, 0, 0), -1050, 1050, -120, Y0, GATE_Z - 1300, GATE_Z + 420, ROCK, mul(SLAG, 1.1))
    for k in range(9):                                                        # the stair down to the road
        w = 330 + 26 * k
        obox(b, Frame(0, 0, 0, 0), -w, w, -200, Y0 - 26 * (k + 1), GATE_Z + 420 + 62 * k, GATE_Z + 482 + 62 * k, ROCK, mul(SLAG, 1.35 if k % 2 else 1.05))
    for s, dz, h in ((1.0, -900, 1500), (0.86, -520, 1240), (0.72, -200, 960)):      # the bastion in three stages, sunk into the tower's foot
        w = 1000 * s
        q = [(-w, GATE_Z + dz - 700), (w, GATE_Z + dz - 700), (w, GATE_Z + dz), (w * 0.55, GATE_Z + dz + 130), (-w * 0.55, GATE_Z + dz + 130), (-w, GATE_Z + dz)]
        loft(b, [[(x * k, y, GATE_Z + dz - 300 + (z - GATE_Z - dz + 300) * k) for x, z in q] for y, k in ((Y0 - 200, 1.06), (Y0 + h * 0.5, 0.98), (Y0 + h, 0.92), (Y0 + h, 0.98), (Y0 + h + 60, 1.0))], ROCK, mul(GLASS, 1.35))
        for i in range(9):                                                    # claws along its brow
            u = -w * 0.86 + w * 1.72 * i / 8
            z = GATE_Z + dz + (120 if abs(u) < w * 0.55 else 10)
            limb(b, [(u, Y0 + h + 20, z), (u, Y0 + h + 170, z + 70), (u, Y0 + h + 330, z + 20)], [34, 24, 3], PAINT, SF.IRON, n=4)
    SF.black_gate(big(K_, 0, Y0, GATE_Z), Frame(0, 0, 0, 0), 54, 44, SF.BLACK, tr=12.5, th=1.55, arch=(10.5, 32.0), roof=38, base=-14)
    gate = Frame(0, Y0, GATE_Z + 8 * K_ + 26, 0)
    for s in (-1, 1):                                                         # the iron doors, standing open on the fire
        P = [(s * 218, 0, 0), (s * 100, 0, 210), (s * 100, 440, 210), (s * 218, 520, 0)]
        for d in (1, -1):
            b.face([gate(*p) for p in P], PAINT, mul(SF.IRON, 2.6 if d > 0 else 1.6), d=(-s * d, 0, 0.4 * d))
        for v in (70, 190, 310, 420):
            beam(b, gate(s * 214, v, 6), gate(s * 104, v, 206), 13, PAINT, mul(SF.IRON, 3.4))
    for s in (-1, 1):
        SF.black_tower(big(K_, s * 1010, Y0, GATE_Z + 240), 0, 0, 10.5, 0, 48, SF.BLACK, n=8, roof=30, foot=18)
        SF.black_tower(big(K_ * 0.8, s * 640, Y0 + 1240, GATE_Z - 640), 0, 0, 9.0, 0, 40, SF.BLACK, n=6, roof=30, foot=8)
    SF.black_tower(big(K_, 0, Y0 + 1500, GATE_Z - 1050), 0, 0, 11.0, 0, 46, SF.BLACK, n=8, roof=44, foot=8)

    # ---- the road, spikes beside it; the wall about the forecourt with its towers and its own gate
    way = [(70 * math.sin(k * 0.5), GATE_Z + 940 + 180 * k) for k in range(24) if GATE_Z + 940 + 180 * k < RIM * 0.86]
    whole.lay(way, 190, ROCK, (0.19, 0.17, 0.16), 16, step=90, across=1, sunk=20, clear=2)
    for i, (x, z) in enumerate(way):
        for s in (-1, 1):
            y = ground.at(x + s * 170, z)
            limb(b, [(x + s * 170, y - 20, z), (x + s * 178, y + 130, z), (x + s * 140, y + 250, z)], [17, 13, 2], PAINT, SF.IRON, n=4)
    WALL = [(-6700, -900), (-6050, 800), (-4700, 2250), (-2700, 3250), (-420, 3720), (420, 3720), (2700, 3250), (4700, 2250), (6050, 800), (6700, -900)]
    for i, ((x0, z0), (x1, z1)) in enumerate(zip(WALL, WALL[1:])):
        L = math.hypot(x1 - x0, z1 - z0)
        yaw = math.atan2(-(z1 - z0), x1 - x0)
        if i != 4:
            n = max(1, round(L / 330))
            for k in range(n):
                xm, zm = x0 + (x1 - x0) * (k + 0.5) / n, z0 + (z1 - z0) * (k + 0.5) / n
                y = ground.at(xm, zm)
                f = Frame(xm, y, zm, yaw)
                w = L / n / 2 + 4
                loft(b, [[f(u, v, o) for u, o in ((-w, -d), (w, -d), (w, d), (-w, d))] for v, d in ((-160, 70), (150, 46), (190, 46), (190, 62), (225, 62))], ROCK, mul(GLASS, rng.uniform(1.2, 1.5)))
                for q in (-0.5, 0.5):
                    limb(b, [f(q * w, 215, 50), f(q * w, 285, 96), f(q * w, 370, 84)], [17, 12, 2], PAINT, SF.IRON, n=4)
        for (x, z), on in (((x0, z0), i < 9), ((x1, z1), i == 8)):
            if on:
                gatepost = abs(x) < 500
                SF.black_tower(big(9.5 if gatepost else 8.0, x, ground.at(x, z) - 20, z), 0, 0, 10, 0, 42 if gatepost else 33, SF.BLACK, n=6, roof=26 if gatepost else 18, foot=16)
    y = ground.at(0, 3720)
    obox(b, Frame(0, y, 3720, 0), -380, 380, 250, 350, -60, 60, ROCK, mul(GLASS, 1.5), bottom=True)

    # ---- forges under the slag: their chimneys; slag-hills; blocks
    n = 0
    while n < 34:
        a, r = rng.uniform(0, math.tau), rng.uniform(2700, 6100)
        x, z = r * math.cos(a), r * math.sin(a) / 1.15
        y = top(x, z)
        if y > 620 or y < 20 or abs(x) < 620 and z > 0:
            continue
        w, h = rng.uniform(42, 70), rng.uniform(190, 420)
        loft(b, [[(x + w * k * math.cos(math.tau * i / 6), y + v, z + w * k * math.sin(math.tau * i / 6)) for i in range(6)] for v, k in ((-60, 1.5), (h * 0.3, 1.0), (h * 0.9, 0.78), (h * 0.9, 1.0), (h, 1.0))], ROCK, mul(GLASS, rng.uniform(1.1, 1.6)), caps=(False, False))
        b.face([(x + w * 0.9 * math.cos(math.tau * i / 6), y + h - 14, z + w * 0.9 * math.sin(math.tau * i / 6)) for i in range(6)], GLOW, FIRE, d=(0, 1, 0))
        n += 1
    for _ in range(130):
        a, r = rng.uniform(0, math.tau), 1500 + 5600 * math.sqrt(rng.random())
        x, z = r * math.cos(a), r * math.sin(a) / 1.15
        y = top(x, z)
        if abs(x) < 420 and z > 0 or y < 0 or y > 1500:
            continue
        s = rng.uniform(55, 210) if y < 600 else rng.uniform(50, 110)
        ico(b, (x, y + s * 0.1, z), s, ROCK, mul(SLAG, rng.uniform(0.65, 1.3)), squash=(1, rng.uniform(0.6, 1.7), 1), jitter=0.3)
    b.ao = {"reach": 480}
    return b, (2 * RIM, 2 * RIM / 1.15), TOWERS[0][3]
