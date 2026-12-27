"""The Elvenking's halls in the north of Mirkwood. Listed in make_map_free.py (which imports this module lazily); same
conventions: real metres, +Y up, the gates facing +Z across the river, at most 4 materials. Original design, worked out
from the text only (Hobbit ch. 8-10)."""
import math

import city_kit as K
from mathutils import Vector

from beleriand_caves import WATER, beech_pillar, lantern
from make_map_free import (B, GOLD, PAINT, ROCK, TURF, Frame, beam, bole, cyl, faded, fbm, field, mul, obox, smooth, tree)

BEECH = [(0.3, 0.46, 0.16), (0.26, 0.42, 0.15), (0.22, 0.38, 0.14), (0.34, 0.5, 0.18)]
TURNING = [(0.6, 0.4, 0.06), (0.62, 0.3, 0.05)]
LIT, SH = (0.98, 0.86, 0.5), (0.13, 0.16, 0.21)
WOOD = (0.32, 0.2, 0.11)
PC = (0.8, 0.77, 0.69)                                          # the dressed stone of the gates


def _barrel(b, x, y, z, yaw, s=1.0, col=WOOD, lying=True):
    """An eight-sided cask with two hoops, floating or stacked."""
    f = Frame(x, y, z, yaw)
    n, L, r = 8, 2.3 * s, 1.55 * s
    ring = lambda w, q: [f(q * math.cos(math.tau * (k + 0.5) / n), q * math.sin(math.tau * (k + 0.5) / n), w) if lying  # noqa: E731
                         else f(q * math.cos(math.tau * (k + 0.5) / n), w + L, q * math.sin(math.tau * (k + 0.5) / n)) for k in range(n)]
    c = f(0, 0, 0) if lying else f(0, L, 0)
    R = [ring(-L, r * 0.78), ring(-L * 0.35, r), ring(L * 0.35, r), ring(L, r * 0.78)]
    for i, (p, q) in enumerate(zip(R[:-1], R[1:])):
        for k in range(n):
            j = (k + 1) % n
            b.face([p[k], p[j], q[j], q[k]], PAINT, mul(col, 0.62 if i == 1 else 1.0), away=c)
    for p in (R[0], R[-1]):
        b.face(p, PAINT, mul(col, 1.35), away=c)


def elvenking_halls():
    """Hobbit ch. 8-10: the Elvenking's halls, "a great cave" in a hill at the forest's eastern edge, "with huge doors of
    stone", the Forest River running past the gates and a bridge before them; under the halls a stream flows out
    beneath the hill's side through the water-gate with its portcullis, by which the empty barrels go down to the river
    and are gathered into a raft at the bend. Beeches crown the hill and come down to the bank. A sheer face of grey rock over the
    gates, pillars carved like beeches, lit windows and balconies. The gate faces +Z, across the river."""
    b = B(712)
    rng = b.rng
    WL, RZ = 3.0, 92.0                                          # the river: water level, centre line
    SX = 66.0                                                   # the stream from the water-gate
    rz = lambda x: RZ + 7 * math.sin(x / 70)                    # noqa: E731
    zf = lambda x: 18 + 7 * math.sin(x / 40 + 0.6) * smooth(26, 60, abs(x)) - 0.0012 * x * x   # noqa: E731  (the face's line)

    def raw(x, z):
        r = math.hypot(x / 1.2, z + 74)
        y = 118 * (1 - smooth(26, 235, r)) ** 1.05 + 5 * fbm(x, z, 40, 3, 1.0)
        y += 20 * max(0.0, fbm(x, z, 48, 3, 4.0)) * smooth(30, 110, r) * (1 - smooth(150, 225, r))
        wall = smooth(zf(x) + 2.5, zf(x) - 4, z)
        face = (78 + 10 * fbm(x, z, 34, 2, 6.0)) * smooth(128, 74, abs(x)) * smooth(-90, -20, z)
        y = max(y * (wall if abs(x) < 128 and z > zf(x) - 6 else 1), face * wall)
        bank = 10 + 1.6 * fbm(x, z, 30, 2, 2.0) * smooth(0, 60, abs(x))
        y = max(y, bank)
        d = abs(z - rz(x))
        y += (WL - 5 - y) * (1 - smooth(17, 27, d))
        if zf(x) + 3 < z < rz(x):
            y += (WL - 4 - y) * (1 - smooth(6, 10, abs(x - SX)))     # the stream's cut
        return y
    ground = faded(raw, -240, 240, -260, 210, 60)

    def paint(x, z, y, nrm):
        v = 0.9 + 0.12 * fbm(x, z, 30, 3, 3.0)
        if y < WL + 1.5:
            return PAINT, mul((0.2, 0.19, 0.12), v)
        if nrm.y < 0.7:
            return ROCK, mul((0.56, 0.54, 0.48), (0.66 + 0.34 * nrm.y) * (0.9 + 0.16 * fbm(x, z, 14, 2, 7.0)))
        if z > zf(x) and abs(x) < 24 and z < rz(x) - 26:
            return ROCK, mul((0.66, 0.63, 0.55), v)                 # the paved court before the gates
        return TURF, mul((0.3, 0.38, 0.24), v)
    field(b, -240, 240, -260, 210, 76, 94, ground, paint, jitter=0.12)
    pts = [(x, rz(x)) for x in range(-240, 241, 16)]
    for (x0, z0), (x1, z1) in zip(pts[:-1], pts[1:]):
        b.face([(x0, WL, z0 - 20), (x1, WL, z1 - 20), (x1, WL, z1 + 20), (x0, WL, z0 + 20)], PAINT, WATER, d=(0, 1, 0))
    gy = ground(0, 34) + 0.3

    # --- the front of the gates: a carved bay standing out of the rock, its head a wide gable between two leaning trees of stone
    fz = zf(0) + 3
    obox(b, Frame(0, gy - 5, fz, 0), -29, 29, 0, 62, -24, 0, ROCK, mul(PC, 0.86))
    b.face([(-31, gy + 57, fz + 1.2), (31, gy + 57, fz + 1.2), (0, gy + 80, fz + 1.2)], ROCK, PC, d=(0, 0, 1))
    for s in (-1, 1):
        b.face([(s * 32, gy + 56, fz + 2.6), (0, gy + 81.5, fz + 2.6), (0, gy + 81.5, fz - 26), (s * 32, gy + 56, fz - 26)], ROCK, mul(PC, 0.72), d=(s, 1, 0))
        beam(b, (s * 32, gy + 56.4, fz + 2), (0, gy + 81.5, fz + 2), 1.3, ROCK, mul(PC, 1.14))
        beech_pillar(b, s * 23.5, gy, fz + 5, 57, 2.9, mul(PC, 1.08), spread=8.5)
        lantern(b, s * 16.5, gy + 22, fz + 7.5, 1.35)
    obox(b, Frame(0, gy + 54.5, fz, 0), -32, 32, 0, 3.2, -1, 7.6, ROCK, mul(PC, 1.12), bottom=True)
    K.deep_gate(b, Frame(0, gy, fz + 0.2, 0), 9.5, 36, "arch", 3, 2.3, 4.4, ROCK, PC, (0.05, 0.045, 0.035))
    for s in (-1, 1):                                                         # the huge doors of stone, standing open
        g = Frame(s * 10.4, gy, fz + 4.8, s * 1.12)
        obox(b, g, *((0, 9.2) if s > 0 else (-9.2, 0)), 0, 24, -0.7, 0.7, ROCK, mul(PC, 0.8))
        for y0 in (3, 12.5):
            obox(b, g, *((1.2, 8) if s > 0 else (-8, -1.2)), y0, y0 + 7.5, 0.7, 1.0, ROCK, mul(PC, 1.05))
    # a crown of leaves over the arch: gold oak-leaves and berries, the King's autumn crown (Hobbit ch. 9)
    for k in range(9):
        a = math.pi * (k + 1) / 10
        x, y = 12.5 * (1 - 2 * (k + 1) / 10), gy + 62.5
        h = 3.4 + 5.2 * math.sin(a) ** 2
        b.face([(x - 1.1, y, fz + 1.7), (x, y - 1.6, fz + 1.7), (x + 1.1, y, fz + 1.7), (x, y + h, fz + 2.3)], GOLD, (1.0, 0.76, 0.34), d=(0, 0, 1))

    def win(x, y, w, h, lit, balcony=False):
        z = zf(x) + 3.0
        while z > zf(x) - 9 and ground(x, z) < y + h * 0.4:                      # (back to where the rock really stands at this height)
            z -= 0.5
        z += 1.6
        K.pane(b, lambda s, v, o: Vector((x + s, y + v, z + o)), 0, 0, w + 2.2, h + 1.8, "arch", 0.35, mul(PC, 1.06), ROCK)
        K.pane(b, lambda s, v, o: Vector((x + s, y + v, z + o)), 0, 0.4, w, h, "arch", 0.65, LIT if lit else SH)
        obox(b, Frame(x, y - 1.0, z - 6, 0), -w / 2 - 1.8, w / 2 + 1.8, 0, h * 0.74, 0, 6.3, ROCK, mul(PC, 0.84))   # its carved bay
        obox(b, Frame(x, y - 1.8, z - 6, 0), -w / 2 - 2.4, w / 2 + 2.4, 0, 1.0, 0, 7.4, ROCK, mul(PC, 1.05), bottom=True)
        if balcony:
            obox(b, Frame(x, y - 1.6, z - 1, 0), -w / 2 - 3, w / 2 + 3, 0, 1.6, 0, 6, ROCK, PC, bottom=True)
            obox(b, Frame(x, y, z + 4.4, 0), -w / 2 - 3, w / 2 + 3, 0, 1.9, 0, 0.6, ROCK, mul(PC, 1.08))
    for row, (yy, xs, h) in enumerate(((16, (43, 59, 75, 91), 9), (36, (40, 56, 72, 88), 10), (56, (47, 63, 79), 8))):
        for i, x in enumerate(xs):
            for s in (-1, 1):
                if s > 0 and row == 0 and abs(x - SX) < 12:
                    continue                                               # (the water-gate's place)
                win(s * (x + 3 * math.sin(i * 2.1 + row + s)), gy + yy + 3 * math.sin(i * 1.7 + row * 2 + s), 4.4 - 0.3 * row, h, (i * 2 + row + (s > 0)) % 3 > 0, row == 1 and i % 2 == 0)

    # --- the water-gate: a low arch at the stream's level, its portcullis half raised, quays either side, casks afloat
    zw = zf(SX) + 2.5
    obox(b, Frame(SX, WL - 6, zw, 0), -14, 14, 0, 27, -16, 0, ROCK, mul(PC, 0.82))
    K.deep_gate(b, Frame(SX, WL - 1.5, zw, 0), 5.6, 14, "arch", 2, 2.0, 3.0, ROCK, PC, (0.05, 0.045, 0.035))
    for k in range(5):
        x = SX - 4.4 + 2.2 * k
        obox(b, Frame(x, WL + 5.6, zw + 1.3, 0), -0.28, 0.28, 0, 8, -0.28, 0.28, PAINT, (0.12, 0.1, 0.08))
    for y in (6.4, 9.2):
        obox(b, Frame(SX, WL + y, zw + 1.3, 0), -5.4, 5.4, 0, 0.5, -0.3, 0.3, PAINT, (0.12, 0.1, 0.08))
    ze = rz(SX) - 20
    b.face([(SX - 8, WL + 0.05, zw + 0.4), (SX + 8, WL + 0.05, zw + 0.4), (SX + 8, WL + 0.05, ze + 2), (SX - 8, WL + 0.05, ze + 2)], PAINT, (0.03, 0.15, 0.17), d=(0, 1, 0))
    for s in (-1, 1):
        obox(b, Frame(SX + s * 10, WL - 6, 0, 0), -2.6, 2.6, 0, 13.6, zw, ze - 1, ROCK, mul(PC, 0.92))
        for k in range(3):
            obox(b, Frame(SX + s * 10, WL + 7.6, zw + 10 + k * 13, 0), -1, 1, 0, 2.6, -1, 1, ROCK, PC)
    for x, z, yaw in ((SX - 2, zw + 8, 0.3), (SX + 3, zw + 15, 1.2), (SX - 1, zw + 24, 2.3), (SX + 2, zw + 33, 0.8)):
        _barrel(b, x, WL + 0.5, z, yaw)
    for i in range(5):                                                       # the raft of casks, gathered at the bend, a raft-elf's pole on it
        for j in range(3):
            _barrel(b, 112 + i * 5.2, WL + 0.6, rz(116) - 9 + j * 3.6, math.pi / 2 + 0.06 * ((i + j) % 3 - 1))
    for j in (0, 1):
        beam(b, (108.5, WL + 2.5, rz(116) - 8 + j * 6), (136, WL + 2.5, rz(116) - 8 + j * 6), 0.4, PAINT, mul(WOOD, 1.5))
    for k in range(9):                                                       # casks waiting on the quay
        _barrel(b, SX + 17 + (k % 3) * 4, ground(SX + 20, zw + 14) + (0.2 if k < 6 else 0), zw + 10 + (k // 3) * 4.2, 0, 1.0, mul(WOOD, 0.9 + 0.1 * (k % 3)), lying=False)

    # --- the way down from the gates, and the bridge: three arches of stone over the river, a lantern at each end
    zb0, zb1 = rz(0) - 32, rz(0) + 32
    for k in range(4):
        obox(b, Frame(0, gy - 0.4 * k, fz + 5 + k * 2.6, 0), -15 + k, 15 - k, -4, 1.4 - 0.3 * k, 0, 2.7, ROCK, mul(PC, 0.98 - 0.04 * (k % 2)))
    top = lambda t: gy + 1.0 + 8.5 * math.sin(math.pi * t)                    # noqa: E731
    N = 24
    for k in range(N):
        t0, t1 = k / N, (k + 1) / N
        z0, z1 = zb0 + (zb1 - zb0) * t0, zb0 + (zb1 - zb0) * t1
        y0, y1 = top(t0), top(t1)
        b.face([(-7, y0, z0), (7, y0, z0), (7, y1, z1), (-7, y1, z1)], ROCK, mul(PC, 0.95 + 0.05 * (k % 2)), d=(0, 1, 0))

        def under(t):                                                        # the arches' underside: three spans between two piers
            u = (t * 3) % 1.0 if 0 < t < 1 else 0.0
            a = max(0.0, 1 - ((u - 0.5) / 0.4) ** 2)
            return WL - 3 + (top(t) - 2.6 - WL + 3) * math.sqrt(a)
        q0, q1 = under(t0), under(t1)
        for s in (-1, 1):
            b.face([(s * 7, q0, z0), (s * 7, q1, z1), (s * 7, y1, z1), (s * 7, y0, z0)], ROCK, mul(PC, 0.86), d=(s, 0, 0))
            b.face([(s * 7.6, y0 - 0.6, z0), (s * 7.6, y1 - 0.6, z1), (s * 7.6, y1 + 2, z1), (s * 7.6, y0 + 2, z0)], ROCK, mul(PC, 1.04), d=(s, 0, 0))
            b.face([(s * 6.6, y0, z0), (s * 6.6, y1, z1), (s * 6.6, y1 + 2, z1), (s * 6.6, y0 + 2, z0)], ROCK, mul(PC, 0.9), d=(-s, 0, 0))
            b.face([(s * 6.6, y0 + 2, z0), (s * 6.6, y1 + 2, z1), (s * 7.6, y1 + 2, z1), (s * 7.6, y0 + 2, z0)], ROCK, mul(PC, 1.14), d=(0, 1, 0))
        b.face([(-7, q0, z0), (7, q0, z0), (7, q1, z1), (-7, q1, z1)], ROCK, mul(PC, 0.5), d=(0, -1, 0))
    for z, t in ((zb0 + 1, 0.02), (zb1 - 1, 0.98)):
        for s in (-1, 1):
            obox(b, Frame(s * 8.6, gy - 6, z, 0), -1.7, 1.7, 0, 14, -1.7, 1.7, ROCK, PC)
            lantern(b, s * 8.6, gy + 8, z, 1.2)
    for s in (-1, 1):                                                         # cutwaters
        for t in (1 / 3, 2 / 3):
            z = zb0 + (zb1 - zb0) * t
            b.face([(s * 7, WL - 4, z - 3), (s * 7, WL - 4, z + 3), (s * 7, WL + 7, z)], ROCK, mul(PC, 0.8), d=(s, 0, 0))
            for q in (-1, 1):
                b.face([(s * 7, WL - 4, z + q * 3), (s * 11, WL - 4, z), (s * 7, WL + 7, z)], ROCK, mul(PC, 0.84), d=(s, 0.4, q))
    K.pave(b, [(0, zb1 - 1), (4, zb1 + 26), (-6, zb1 + 60), (2, 206)], 9, lambda x, z: max(ground(x, z), 6), (0.5, 0.42, 0.27))

    # --- the feasting ring over the river, logs about a fire (Hobbit ch. 8)
    fx, fzz = -72, 158
    fy = ground(fx, fzz)
    K.disc(b, fx, fy + 0.9, fzz, 13, (0.2, 0.15, 0.08), 12)
    for k in range(9):
        a = math.tau * k / 9
        g = Frame(fx + 10.5 * math.sin(a), fy + 0.6, fzz + 10.5 * math.cos(a), a)
        obox(b, g, -2.8, 2.8, 0, 1.7, -0.8, 0.8, PAINT, mul(WOOD, 1.2))
    for k in range(5):
        a = math.tau * k / 5
        bole(b, (fx + 3 * math.sin(a), fy + 0.8, fzz + 3 * math.cos(a)), (fx, fy + 4.5, fzz), 0.6, 0.4, PAINT, mul(WOOD, 0.8), n=5)

    # --- beeches on the hill and along the river, a few already turning
    placed, spots = 0, []
    for s in (-1, 1):                                                         # the two great beeches by the court
        x = s * 38
        tree(b, x, ground(x, 44), 45, 40, 13, BEECH[3], kind="round")
        spots.append((x, 45))
    for _ in range(2600):
        if placed >= 165:
            break
        x, z = rng.uniform(-234, 234), rng.uniform(-254, 204)
        if abs(x) < 118 and zf(x) - 12 < z < rz(x) - 20 or abs(x) < 17 and z > 40 or math.hypot(x - fx, z - fzz) < 24:
            continue
        if abs(z - rz(x)) < 29:
            continue
        g_ = ground(x, z)
        if g_ < WL + 2 or any(math.hypot(x - px, z - pz) < 20 for px, pz in spots):
            continue
        spots.append((x, z))
        tree(b, x, g_, z, rng.uniform(26, 37), rng.uniform(10, 14), rng.choice(TURNING if rng.random() < 0.13 else BEECH), kind=rng.choice(["round", "round", "tall"]))
        placed += 1
    b.ao = {"reach": 20}
    return b, (480, 470), 125
