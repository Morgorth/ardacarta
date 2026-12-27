"""Gondor's strong places for the atlas, built with city_kit.py: Minas Ithil and what it became, Minas Morgul; the forts
on the Rammas and at the borders, Cair Andros's town. Designs of our own from the text (cited in each docstring and in
the catalog); nothing is copied from films, games or paintings."""
import math

import city_kit as K
import make_map_free as F
from city_kit import DARK, GLASS, Plots, Style, pane
from gondor_cities import GONDOR, GRASS, PAVING, ROOFS, ROOFS_LOW, STONE_W
from make_map_free import (B, Frame, GOLD, GRASSP, GREENS, P, PAINT, SLATE, WHITE, beam, cone, cyl, fbm, field, mul, obox, prism, revolve,  # noqa: F401
                           ribbon, tree)

GLOW = F.GLOW
FORT = {**GONDOR, "dormer": 0.0, "hip": 0.2, "every": None}
FORT.pop("every")
WHITE_FLAG = (0.95, 0.94, 0.92)      # the Stewards' banner, white without charge (RotK V-1, App. A)


# ------------------------------------------------------------ the Tower of the Moon
ITHIL = Style(walls=[(1.0, 0.96, 0.9), (0.95, 0.92, 0.87), (1.0, 0.98, 0.95)], roofs=[(0.72, 0.75, 0.84), (0.62, 0.66, 0.77), (0.8, 0.82, 0.88), (0.66, 0.62, 0.68)],
              trim=(1.0, 0.97, 0.92), pitch=(44, 54), hip=0.35, chimney=0.35, dormer=0.35, front=0.35)
DEAD = (0.03, 0.045, 0.04)           # its windows: "countless black holes looking inward into emptiness"
MORGUL = Style(walls=[(0.36, 0.46, 0.39), (0.3, 0.38, 0.33), (0.42, 0.52, 0.45), (0.26, 0.32, 0.29)], roofs=[(0.075, 0.105, 0.09), (0.06, 0.085, 0.078), (0.1, 0.13, 0.105)],
               trim=(0.42, 0.55, 0.46), pitch=(58, 68), hip=0.45, chimney=0.0, dormer=0.15, front=0.45, door=(0.03, 0.04, 0.035), glass=DEAD, finial=(0.1, 0.13, 0.12))
CORPSE = (0.42, 0.95, 0.62)          # the corpse-light
SILVER = (0.72, 0.84, 1.0)           # the moonlight welling through the marble


def _tower_of_the_moon(b, T0, S, ithil):
    """The tower at the city's heart: eight-sided on a stepped foot, ribbed at its corners, drawn in as it climbs through
    four string-courses, a corbelled crown of great windows, a tall spire. Dead, its topmost course turns and leers."""
    wc, rc = S.trim, S.roofs[0]
    dark, light = (GLASS, SILVER) if ithil else (DEAD, CORPSE)
    ph = math.pi / 8
    prof = [(34, -4), (34, 6), (29, 9), (29, 16), (25, 22), (22.5, 62), (20, 104), (18, 146), (16.8, 176)]
    revolve(b, 0, T0, 0, prof, 8, WHITE, wc, phase=ph, shade=0.12)

    def rad(y):
        for (r0, y0), (r1, y1) in zip(prof[:-1], prof[1:]):
            if y <= y1:
                return r0 + (r1 - r0) * (y - y0) / max(1e-6, y1 - y0)
        return prof[-1][0]
    for i in range(8):                                                        # ribs up the corners, each ending in a pinnacle
        a = ph + math.tau * i / 8
        for (ya, yb, w) in ((16, 62, 3.4), (62, 104, 2.8), (104, 146, 2.3), (146, 176, 1.9)):
            ra, rb = rad(ya) + 1.5, rad(yb) + 0.9
            n = (math.cos(a), math.sin(a))
            t = (-n[1] * w / 2, n[0] * w / 2)
            q = lambda r, y, s: (r * n[0] + s * t[0], T0 + y, r * n[1] + s * t[1])      # noqa: E731
            b.face([q(ra, ya, -1), q(ra, ya, 1), q(rb, yb, 1), q(rb, yb, -1)], WHITE, mul(wc, 1.06), d=(n[0], 0.05, n[1]))
            for s in (-1, 1):
                b.face([q(ra, ya, s), q(rb, yb, s), q(rb - 3, yb, s), q(ra - 3, ya, s)], WHITE, mul(wc, 0.82), d=(t[0] * s, 0, t[1] * s))
        r = 31.5
        cone(b, r * math.cos(a), r * math.sin(a), 3.6, T0 + 6, T0 + 34, 4, WHITE, mul(wc, 0.98))
    for y in (62, 104, 146):                                                  # string-courses, a seam of light under each
        r = rad(y)
        revolve(b, 0, T0 + y, 0, [(r + 0.3, -3), (r + 2.6, -0.4), (r + 2.6, 1.8), (r + 0.2, 3.4)], 8, WHITE, mul(wc, 1.04), phase=ph)
        revolve(b, 0, T0 + y - 4.4, 0, [(r + 0.55, 0), (r + 0.55, 1.3)], 8, GLOW, mul(light, 0.75), phase=ph, shade=0.0)
    c8 = math.cos(ph)
    for k, (y0, y1, m) in enumerate(((22, 58, 3), (66, 100, 3), (108, 142, 3), (149, 172, 2))):       # windows, tall and narrow
        for j in range(m):
            y = y0 + (y1 - y0) * (j + 0.12) / m
            r = rad(y + 3) * c8
            for i in range(8):
                th = math.tau * i / 8
                fr = Frame(r * math.sin(th), T0 + y, r * math.cos(th), th)
                pane(b, lambda s, yy, o: fr(s, yy, o), 0, 0, 3.0, 8.5, "arch", 0.7, dark if not (ithil and j == 1) else light, PAINT if not (ithil and j == 1) else GLOW)
    # the crown: turned out of true where the dead city's topmost course slowly revolves
    CY, tw = T0 + 176, 0.0 if ithil else 0.24
    revolve(b, 0, CY, 0, [(16.8, 0), (22.5, 7), (22.5, 27), (24.5, 29), (24.5, 32), (21, 32)], 8, WHITE, mul(wc, 1.05), phase=ph + tw)
    for i in range(8):
        th = math.tau * i / 8 - tw
        r = 22.5 * c8
        fr = Frame(r * math.sin(th), CY + 9, r * math.cos(th), th)
        at = lambda s, yy, o: fr(s, yy, o)                                    # noqa: E731
        pane(b, at, 0, -0.8, 10.4, 17.2, "arch", 0.35, mul(wc, 0.7), WHITE)
        pane(b, at, 0, 0, 8.2, 15.4, "arch", 0.6, light, GLOW)
        for s in (-1.35, 1.35):                                               # its mullions
            obox(b, fr, s - 0.35, s + 0.35, 0, 12.2, 0.6, 1.1, PAINT if not ithil else WHITE, dark if not ithil else wc)
        a = ph + tw + math.tau * i / 8                                        # horns on the crown's corners
        x, z = 23.5 * math.cos(a), 23.5 * math.sin(a)
        ox, oz = math.cos(a), math.sin(a)
        hh = 15 if ithil else 24
        k0, k1, k2 = (x, CY + 32, z), (x + ox * 4.5, CY + 32 + hh * 0.5, z + oz * 4.5), (x + ox * (1.5 if ithil else -1.5), CY + 32 + hh, z + oz * (1.5 if ithil else -1.5))
        for s in (-1, 1):
            t = (-oz * 1.7 * s, ox * 1.7 * s)
            b.face([(k0[0] + t[0], k0[1], k0[2] + t[1]), (k1[0] + t[0] * 0.8, k1[1], k1[2] + t[1] * 0.8), k2, (k0[0] - ox * 3.4, k0[1], k0[2] - oz * 3.4)], WHITE, mul(wc, 1.0), d=(t[0], 0.1, t[1]))
        b.face([(k0[0] - oz * 1.7, k0[1], k0[2] + ox * 1.7), (k0[0] + oz * 1.7, k0[1], k0[2] - ox * 1.7), (k1[0] + oz * 1.4, k1[1], k1[2] - ox * 1.4), (k1[0] - oz * 1.4, k1[1], k1[2] + ox * 1.4)],
               WHITE, mul(wc, 1.08), d=(ox, 0.1, oz))
        b.face([(k1[0] - oz * 1.4, k1[1], k1[2] + ox * 1.4), (k1[0] + oz * 1.4, k1[1], k1[2] - ox * 1.4), k2], WHITE, mul(wc, 1.08), d=(ox, 0.3, oz))
    revolve(b, 0, CY + 32, 0, [(16, 0), (16, 9), (18.4, 9.5), (10.5, 34), (4.6, 66), (0, 92 if ithil else 84)], 8, SLATE if ithil else WHITE, mul(rc, 1.12) if ithil else mul(wc, 0.9), phase=ph + tw, shade=0.16)
    for i in range(8):
        th = math.tau * i / 8 - tw
        r = 16 * c8
        fr = Frame(r * math.sin(th), CY + 33.5, r * math.cos(th), th)
        pane(b, lambda s, yy, o: fr(s, yy, o), 0, 0, 5.0, 6.5, "arch", 0.4, mul(light, 0.9), GLOW)
    if ithil:                                                                 # the horned moon upon it
        R, y = 9.0, CY + 32 + 92 + 6.5
        A = [math.radians(-240 + 300 * k / 16) for k in range(17)]
        out = [(R * math.cos(a), R * math.sin(a)) for a in A]
        inn = [(0.78 * R * math.cos(a), 0.78 * R * math.sin(a) + 1.9) for a in A]
        for zz, d in ((0.8, 1), (-0.8, -1)):
            for k in range(16):
                b.face([(out[k][0], y + out[k][1], zz), (out[k + 1][0], y + out[k + 1][1], zz), (inn[k + 1][0], y + inn[k + 1][1], zz), (inn[k][0], y + inn[k][1], zz)], GLOW, SILVER, d=(0, 0, d))
        for k in range(16):
            b.face([(out[k][0], y + out[k][1], -0.8), (out[k + 1][0], y + out[k + 1][1], -0.8), (out[k + 1][0], y + out[k + 1][1], 0.8), (out[k][0], y + out[k][1], 0.8)], WHITE, (1, 1, 1), away=(0, y, 0))


def _moon_bridge(b, S, ithil, Z0, Z1, Z2, FLOOR):
    """The road from the gate to the seat's edge, then the long white bridge down to the vale floor on tall pointed arches,
    figures at its head and along its parapets: 'carven with cunning work in shapes of beasts and men' (TT IV-8)."""
    wc = S.trim
    light = SILVER if ithil else CORPSE
    W = 10.5

    def deck(z):
        return 0.0 if z <= Z1 else FLOOR * (z - Z1) / (Z2 - Z1)
    K.plate(b, [(-W, Z0), (W, Z0), (W, Z1), (-W, Z1)], 0.6, WHITE, mul(wc, 0.86), skirt=-9, cells=12)
    for s in (-1, 1):
        obox(b, Frame(s * W, 0, (Z0 + Z1) / 2, 0), -1, 1, 0, 3.4, -(Z1 - Z0) / 2, (Z1 - Z0) / 2, WHITE, wc)
    N, M = 7, 6
    for k in range(N):
        za, zb = Z1 + (Z2 - Z1) * k / N, Z1 + (Z2 - Z1) * (k + 1) / N
        pier = 7.0
        zi, zj = za + pier / 2, zb - pier / 2
        zm, half = (zi + zj) / 2, (zj - zi) / 2
        rise = min(34.0, max(4.0, (deck(zm) - FLOOR) * 0.75))

        def low(z):
            t = min(1.0, abs(z - zm) / half)
            return deck(z) - 5.0 - rise * (1 - math.sqrt(max(0.0, 1 - t ** 1.7)))
        zz = [zi + (zj - zi) * i / M for i in range(M + 1)]
        for a, c in zip(zz[:-1], zz[1:]):
            for s in (-1, 1):
                b.face([(s * W, deck(a), a), (s * W, deck(c), c), (s * W, low(c), c), (s * W, low(a), a)], WHITE, mul(wc, 0.92), d=(s, 0, 0))
            b.face([(-W, low(a), a), (W, low(a), a), (W, low(c), c), (-W, low(c), c)], WHITE, mul(wc, 0.5), d=(0, -1, 0))
        b.face([(-W, deck(za), za), (W, deck(za), za), (W, deck(zb), zb), (-W, deck(zb), zb)], WHITE, mul(wc, 0.84), d=(0, 1, 0))
        for s in (-1, 1):                                                     # parapets
            for (u0, u1, d) in ((s * (W + 1), s * (W + 1), s), (s * (W - 1), s * (W - 1), -s)):
                b.face([(u0, deck(za) - 1.5, za), (u0, deck(zb) - 1.5, zb), (u1, deck(zb) + 3.6, zb), (u1, deck(za) + 3.6, za)], WHITE, wc, d=(d, 0, 0))
            b.face([(s * (W - 1), deck(za) + 3.6, za), (s * (W + 1), deck(za) + 3.6, za), (s * (W + 1), deck(zb) + 3.6, zb), (s * (W - 1), deck(zb) + 3.6, zb)], WHITE, mul(wc, 1.05), d=(0, 1, 0))
        if k:                                                                 # the pier, its cutwaters and a carven figure on each side
            f = Frame(0, 0, za, 0)
            obox(b, f, -W, W, FLOOR - 12, deck(za) - 3, -pier / 2, pier / 2, WHITE, mul(wc, 0.88), top=False)
            for s in (-1, 1):
                prism(b, [(s * W, za - pier / 2), (s * (W + 5), za), (s * W, za + pier / 2)], FLOOR - 12, deck(za) - 8, WHITE, mul(wc, 0.94))
                obox(b, f, s * (W + 1.4) - 2.2, s * (W + 1.4) + 2.2, deck(za) - 8, deck(za) + 4.5, -2.6, 2.6, WHITE, wc)
                K.statue(b, s * (W + 1.4), deck(za) + 4.5, za, 11, yaw=-s * math.pi / 2, col=mul(wc, 0.9), mat=WHITE, plinth=0.1)
    for (z, y, h) in ((Z1 - 2, 0.0, 24), (Z2 + 6, FLOOR, 30)):                # pylons at its head and foot, a light on each
        for s in (-1, 1):
            f = Frame(s * (W + 5), y, z, 0)
            obox(b, f, -4.4, 4.4, -12, 3, -4.4, 4.4, WHITE, mul(wc, 0.92))
            obox(b, f, -3.2, 3.2, 3, h, -3.2, 3.2, WHITE, wc)
            obox(b, f, -4.2, 4.2, h, h + 2, -4.2, 4.2, WHITE, mul(wc, 1.05), bottom=True)
            revolve(b, s * (W + 5), y + h + 2, z, [(1.4, 0), (2.8, 2.6), (2.2, 4.6), (0, 8.5)], 6, GLOW, light, shade=0.0)


def _moon_city(ithil):
    b = B(203)
    rng = b.rng
    S = ITHIL if ithil else MORGUL
    wc = S.trim
    light = SILVER if ithil else CORPSE
    FLOOR, EZ = -130.0, 190 / 225                                             # the vale floor before the seat; the seat's oval, z over x
    pave_c = (0.74, 0.72, 0.7) if ithil else (0.07, 0.095, 0.08)
    way = (0.82, 0.79, 0.75) if ithil else (0.1, 0.135, 0.11)
    PM = WHITE if ithil else PAINT

    def oval(r, n, ph=0.0):
        return [(x, z * EZ) for x, z in (P(math.tau * (i + ph) / n, r) for i in range(n))][::-1]
    # the Morgulduin: out of the hills north of the seat, under the bridge, then down the vale
    stream = [(-205, 395), (-150, 420), (-90, 452), (-30, 478), (25, 500), (62, 530), (78, 570), (82, 620)]
    ribbon(b, F.chaikin(stream, 1), 27, lambda x, z: FLOOR, PAINT, (0.22, 0.42, 0.5) if ithil else (0.34, 0.56, 0.56), lift=4.6)
    lev = [(232, 0.3), (122, 16.0), (62, 34.0)]
    top = lambda x, z: 34.0 if math.hypot(x, z / EZ) < 62 else (16.0 if math.hypot(x, z / EZ) < 122 else 0.3)      # noqa: E731
    GA = math.radians(16)                                                     # the inner gates stand off the axis, to and fro
    gates = [0.0, GA * 1.4, -GA * 2]
    plots = Plots()
    n_ = [14, 12, 8]
    for k, (r, y) in enumerate(lev):
        ring = oval(r, n_[k], 0.5)
        K.plate(b, ring[::-1], y, PM, pave_c, skirt=y - 22, skirt_col=mul(wc, 0.72) if PM == WHITE else mul(pave_c, 1.2), cells=30)
        flat = lambda x, z, y=y: y                                            # noqa: E731
        i_gate = min(range(n_[k]), key=lambda i: abs(math.atan2(sum(p[0] for p in (ring[i], ring[(i + 1) % n_[k]])), sum(p[1] for p in (ring[i], ring[(i + 1) % n_[k]])) / EZ) - gates[k]))
        h, th = ((30, 6.5), (13, 5), (9, 4.2))[k]
        K.wall_loop(b, ring, flat, h, th, S, closed=True, tower_r=(11, 8, 6)[k], tower_h=(52, 30, 24)[k], roof=S.roofs, alt=False, merlon=8.0,
                    n=8, foot=16, skip=(i_gate,), slits=22 if k == 0 else 0, pier=0.0, batter=1.6 if k == 0 else 0.0)
        p, q = ring[i_gate], ring[(i_gate + 1) % n_[k]]
        mx, mz, yaw = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2, math.atan2(-(q[1] - p[1]), q[0] - p[0])
        if math.sin(yaw) * mx + math.cos(yaw) * mz < 0:
            yaw += math.pi
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        GW = (58, 34, 26)[k]
        ux, uz = math.cos(yaw), -math.sin(yaw)
        for s in (-1, 1):                                                     # the wall up to the gate-house's flanks
            e0, e1 = (mx + ux * s * L / 2, mz + uz * s * L / 2), (mx + ux * s * GW * 0.36, mz + uz * s * GW * 0.36)
            a, c = (e0, e1) if s < 0 else (e1, e0)
            K.wall_run(b, a, c, y, y + h, th, S, base=y - 16, merlon=8.0, ends=False)
        f = Frame(mx, y, mz, yaw)
        if k == 0:
            K.gatehouse(b, f, GW, 40, S, depth=22, tower_r=13.5, roof=S.roofs[0], arch_w=15, arch_h=27, n=8, base=-16, drapes=(0.1, 0.12, 0.26) if ithil else None,
                        door=DARK if ithil else DEAD)
            K.deep_gate(b, f @ (0, 0.4, 11.0) if hasattr(f, "__matmul__") else Frame(*f(0, 0.4, 11.0), yaw), 5.4, 20, "arch", rings=3, step=1.7, depth=4.0, mat=WHITE, col=wc, dark=DARK if ithil else DEAD, glow=light)
            if not ithil:                                                     # the gate was shaped like an open mouth with gleaming teeth and a pale light within
                for i in range(6):
                    u = -4.4 + 1.76 * i
                    hh = 5.0 + 2.2 * (abs(i - 2.5) > 1)
                    yt = 20.6 - abs(u) * 1.55
                    b.face([f(u - 0.85, yt, 15.6), f(u + 0.85, yt, 15.6), f(u, yt - hh, 15.2)], WHITE, (0.95, 1.0, 0.92), d=f(0, 0, 1) - f(0, 0, 0))
                    b.face([f(u - 0.6, 0.4, 15.6), f(u + 0.6, 0.4, 15.6), f(u, 3.4, 15.4)], WHITE, (0.95, 1.0, 0.92), d=f(0, 0, 1) - f(0, 0, 0))
                for s in (-1, 1):                                             # and eyes over it
                    b.face([f(s * 3.0, 34.5, 12.6), f(s * 8.5, 38.5, 12.6), f(s * 8.0, 34.0, 12.6)], GLOW, CORPSE, d=f(0, 0, 1) - f(0, 0, 0))
        else:
            K.gatehouse(b, f, GW, h + 6, S, depth=11, tower_r=(0, 7.5, 6)[k], roof=S.roofs[1], arch_w=9.5, n=8, base=-20)
            y_ = lev[k - 1][1]                                                # the ramp up to it from the ring below
            rl = 30 if k == 1 else 26
            for (w0, w1, ya, yb) in ((5, 5 + rl, y, y_ + 0.3),):
                b.face([f(-5, ya - y + 0.3, w0), f(5, ya - y + 0.3, w0), f(5, yb - y, w1), f(-5, yb - y, w1)], PM, way, d=(0, 1, 0))
                for s in (-1, 1):
                    b.face([f(s * 5, 0.3, w0), f(s * 5, yb - y, w1), f(s * 5, yb - y - 2, w1), f(s * 5, yb - y - 2, w0)], WHITE, mul(wc, 0.8), d=f(s, 0, 0) - f(0, 0, 0))
                    b.face([f(s * 5, 0.3, w0), f(s * 5, 2.6, w0), f(s * 5, yb - y + 2.3, w1), f(s * 5, yb - y, w1)], WHITE, wc, d=f(s, 0, 0) - f(0, 0, 0))
            c = f(0, 0, 5 + rl / 2)
            plots.add(c.x, c.z, 13, rl + 10, yaw)
        c = f(0, 0, -8)
        plots.add(c.x, c.z, 12, 36, yaw)
    # the avenue from the gate to the second ring's, the ring streets, the lanes between them
    plots.add(0, 170, 13, 60, 0)

    def ring_street(r, y, W, D, H, miss=0.04, width=7.5, ok=None):
        pts = [(x, z * EZ) for x, z in K.arc(0, 0, r, 0.05, math.tau + 0.05, 13)]
        K.pave(b, pts, width, lambda x, z: y, way, PM, 0.45)
        K.street(b, pts, S, plots, lambda x, z: y, width=width, W=W, D=D, H=H, miss=miss, paving=None, ok=ok, build=dwell, gap=(0, 1.2), back_wins=False)

    def dwell(b, f, w, d, h, S):
        if rng.random() < (0.1 if ithil else 0.2):                            # a tower-house among them
            K.square_tower(b, f, min(w, d, 12) * 0.85, h * rng.uniform(1.5, 2.1), S, pitch=66 if not ithil else 58)
        else:
            K.house(b, f, w, d, h, S, every=0.8, wins=(True, False, True, True))
    ring_street(194, 0.3, (12, 18), (11, 14), (10, 17))
    ring_street(152, 0.3, (12, 18), (11, 14), (12, 20), ok=lambda x, z: math.hypot(x, z / EZ) > 134)
    ring_street(91, 16.0, (12, 17), (11, 13), (13, 22), ok=lambda x, z: 72 < math.hypot(x, z / EZ) < 112)
    for i in range(6):                                                        # lanes down the terrace, a lamp at each corner
        a = math.tau * (i + 0.5) / 6 + 0.2
        p, q = P(a, 128), P(a, 222)
        K.pave(b, [(p[0], p[1] * EZ), (q[0], q[1] * EZ)], 5, lambda x, z: 0.3, way, PM, 0.5)
    for i in range(18):
        a = math.tau * (i + 0.5) / 18
        for r, y in ((173, 0.3), (108, 16.0)):
            x, z = P(a, r)
            z *= EZ
            if plots.take(x, z, 3, 3, 0):
                obox(b, Frame(x, y, z, 0), -0.4, 0.4, 0, 7, -0.4, 0.4, WHITE, wc)
                revolve(b, x, y + 7, z, [(0.6, 0), (1.5, 1.2), (0, 3.6)], 4, GLOW, light, shade=0.0)
    # the citadel's court about the tower
    for i in range(8):
        if i == 0:
            continue
        a = math.tau * i / 8
        x, z = P(a, 47)
        if ithil and i % 2:
            K.cypress(b, x, 34.0, z * EZ, 15)
        else:
            K.statue(b, x, 34.0, z * EZ, 10, yaw=a, col=mul(wc, 0.92), mat=WHITE)
    if ithil:                                                                 # gardens on the terraces' edges; Isildur's banners
        for i in range(40):
            x, z = P(rng.uniform(0, math.tau), rng.choice((110, 128, 173, 212)))
            if plots.take(x, z * EZ, 6, 6, 0):
                K.green(b, x, top(x, z * EZ), z * EZ, rng.uniform(8, 12))
        for s in (-1, 1):
            K.banner(b, s * 19.5, 96, 198, 16, (0.08, 0.1, 0.24), L=16, W=8, yaw=0.5)
    _tower_of_the_moon(b, 34.0, S, ithil)
    _moon_bridge(b, S, ithil, 206.0, 262.0, 590.0, FLOOR)
    if not ithil:                                                             # the meads of pale flowers on either bank, luminous, horrible of shape
        for _ in range(150):
            t = rng.uniform(0, len(stream) - 1.001)
            i = int(t)
            x = stream[i][0] + (stream[i + 1][0] - stream[i][0]) * (t - i) + rng.choice((-1, 1)) * rng.uniform(20, 62)
            z = stream[i][1] + (stream[i + 1][1] - stream[i][1]) * (t - i) + rng.uniform(-14, 14)
            if abs(x) > 17:
                r = rng.uniform(1.6, 3.2)
                revolve(b, x, FLOOR + 3.6, z, [(0.3, -3), (r, 1.6), (0, 0.7)], 5, GLOW, mul((0.62, 0.95, 0.74), rng.uniform(0.5, 0.9)), phase=rng.random(), shade=0.0)
    return b, (520, 900), 270


def minas_morgul():
    """TT IV-8 'The Stairs of Cirith Ungol': the city at the head of the Morgul Vale high on its rocky seat (the atlas's
    landform: its top is y = 0, the vale floor 130 m below): walls and tower lit from within with a corpse-light that
    illuminated nothing, windows like countless black holes looking inward into emptiness, the topmost course of the
    tower slowly turning, a ghostly head; the gate shaped like an open mouth with gleaming teeth; the road out and down
    over the long white bridge, carven in shapes of beasts and men, over the silent stream, the meads of pale luminous flowers."""
    return _moon_city(False)


def minas_ithil():
    """LotR Appendix A I(iv); TT IV-8; FR II-2: Minas Ithil, the Tower of the Rising Moon, Isildur's city on its seat in the
    Ephel Dúath, 'fair and radiant' with the moonlight welling through its marble walls, before the Nazgûl took it (TA
    2002): the same walls, terraces and bridge as Minas Morgul, living."""
    return _moon_city(True)


# ------------------------------------------------------------ forts
def _barrack(b, f, W, D, H, S):
    K.house(b, f, W, D, H, S, hipped=False, gable_front=False, every=0.8, wins=(True, True, True, True))


def fort_gondor():
    """A fort of Gondor's marches: a square of buttressed walls with a great round tower at each corner, the gate-house, a
    tall keep under its steep roof, hall, barracks and stables about a paved yard with its well, the Stewards' banner."""
    b = B(803)
    rng = b.rng
    S = Style(**{**FORT, "roofs": ROOFS})
    F._ground_disc(b, 112, (0.95, 1.0, 0.85), mat=GRASSP)
    y = lambda x, z: 0.8                                                      # noqa: E731
    sq = [(-60, -60), (60, -60), (60, 60), (-60, 60)]
    K.plate(b, sq, 0.8, WHITE, PAVING, skirt=-6, cells=20)
    K.wall_loop(b, sq, y, 15, 6, S, closed=True, tower_r=11, tower_h=25, roof=None, merlon=6.5, n=12, slits=18, pier=20, batter=1.2, skip=(2,))
    for s in (-1, 1):
        a, c = ((60, 60), (15, 60)) if s > 0 else ((-15, 60), (-60, 60))
        K.wall_run(b, a, c, 0.8, 15.8, 6, S, base=-5, merlon=6.5, slits=18, pier=20, batter=1.2, ends=False)
    K.gatehouse(b, Frame(0, 0.8, 61, 0), 40, 21, S, depth=15, tower_r=8.5, roof=ROOFS[1], arch_w=10, n=10, drapes=(0.1, 0.1, 0.12))
    kf = Frame(-14, 0.8, -26, 0)                                              # the keep: a square tower with turrets on a battered foot
    for (e, h0, h1) in ((18.5, -5, 4), (17.2, 4, 7)):
        obox(b, kf, -e, e, h0, h1, -e, e, WHITE, mul(S.trim, 0.94))
    K.square_tower(b, kf, 31, 44, S, rc=ROOFS[0], pitch=48)
    for i, (sx, sz) in enumerate(((-1, -1), (1, -1), (1, 1), (-1, 1))):
        K.round_tower(b, -14 + sx * 16.5, -26 + sz * 16.5, 4.6, 0.8, 50, S, roof=ROOFS[1], n=8, slits=2)
    K.banner(b, -14, 78, -26, 13, WHITE_FLAG, L=15, W=7)
    K.hall(b, Frame(34, 0.8, -28, 0), 17, 38, 11, S, bays=3)
    for (x, z, yaw, w) in ((-43, 22, math.pi / 2, 44), (43, 24, -math.pi / 2, 36), (24, 40, math.pi, 22)):
        _barrack(b, Frame(x, 0.8, z, yaw), w, 11.5, 8.5, S)
    K.disc(b, 4, 1.15, 14, 15, mul(PAVING, 1.18), 12, WHITE)
    K.fountain_(b, 4, 1.15, 14, 3.6, mat=WHITE)
    K.cargo(b, -20, 0.8, 24, 6, 5)
    ribbon(b, [(0, 58), (0, 84), (3, 108)], 9, lambda x, z: 0.2, PAINT, (0.5, 0.42, 0.3), lift=0.5, step=8)
    for _ in range(16):
        x, z = P(rng.uniform(0.35, math.tau - 0.35), rng.uniform(92, 106))
        if max(abs(x), abs(z)) > 78:
            tree(b, x, 0.3, z, rng.uniform(9, 13), rng.uniform(3.6, 5), rng.choice(GREENS), kind=rng.choice(("round", "tall")))
    return b, (225, 225), 80


def rammas_gate():
    """RotK V-1, V-4: a gate in the Rammas Echor, the out-wall of the Pelennor, 'ten leagues' round: the wall's stretch here
    with its battlements, buttresses and square towers; the gate-house between two great round towers where the road
    passes through; inside, the fort that guards it (the Causeway Forts on the road from Osgiliath, Forannest the North
    Gate on the road from Anórien): a tall keep under slate, hall, barracks and stables in a walled yard, the Stewards'
    banner. The wall runs on as the map's own (walls.js)."""
    b = B(861)
    rng = b.rng
    S = Style(**{**FORT, "roofs": ROOFS})
    E, H, T = 150.0, 12.5, 4.2                                                # the wall's height, half its thickness
    ground = F.faded(lambda x, z: 0.8 * fbm(x, z, 60, 3, 2.0) - 0.3, -E, E, -E, E, 30)
    field(b, -E, E, -E, E, 20, 20, ground, lambda x, z, y, n: (GRASSP, mul((0.95, 1.0, 0.85), 0.94 + 0.1 * fbm(x, z, 30, 3, 4.0))))
    for s in (-1, 1):
        a, c = ((104, 0), (24, 0)) if s > 0 else ((-24, 0), (-104, 0))
        K.wall_run(b, a, c, 0, H, 2 * T, S, base=-5, merlon=6.5, slits=16, pier=13.5, ends=True)
        for u in (s * 60, s * 98):
            K.square_tower(b, Frame(u, 0, 0, 0), 15, H + 11, S, roof=abs(u) < 80, rc=ROOFS[1], pitch=54, D=17)
    K.gatehouse(b, Frame(0, 0, 2, 0), 56, 24, S, depth=20, tower_r=12, roof=ROOFS[0], arch_w=12, n=12, drapes=(0.93, 0.92, 0.9))
    K.banner(b, 0, 32, 2, 17, WHITE_FLAG, L=17, W=8)
    yard = [(66, -8), (66, -128), (-66, -128), (-66, -8)]                     # the fort within
    K.plate(b, [(-66, -8), (66, -8), (66, -128), (-66, -128)], 0.9, WHITE, PAVING, skirt=-4, cells=22)
    y = lambda x, z: 0.9                                                      # noqa: E731
    for a, c in ((yard[1], yard[0]), (yard[3], yard[2]), ((-9, -128), yard[1]), (yard[2], (-9 - 0.0, -128))):
        if a[1] == c[1] == -128:
            continue
        K.wall_run(b, a, c, 0.9, 8.5, 3.6, S, base=-4, merlon=6.0, ends=True)
    for a, c in (((-66, -128), (-11, -128)), ((11, -128), (66, -128))):
        K.wall_run(b, a, c, 0.9, 8.5, 3.6, S, base=-4, merlon=6.0, ends=True)
    for x, z in ((66, -128), (-66, -128)):
        K.round_tower(b, x, z, 7.5, 0.9, 16, S, roof=ROOFS[1], n=10, slits=2)
    K.gatehouse(b, Frame(0, 0.9, -128, math.pi), 24, 11, S, depth=9, tower_r=5, roof=ROOFS[2], arch_w=8.5, n=8)
    ribbon(b, [(0, 140), (0, 40), (0, -40), (0, -122), (3, -140)], 10, lambda x, z: 0.95 if abs(x) < 66 and -128 < z < -8 else ground(x, z), WHITE, mul(PAVING, 1.2), lift=0.5, step=10)
    kf = Frame(-38, 0.9, -52, 0)
    obox(b, kf, -15.5, 15.5, -5, 5, -15.5, 15.5, WHITE, mul(S.trim, 0.94))
    K.square_tower(b, kf, 26, 38, S, rc=ROOFS[0], pitch=50)
    K.round_tower(b, -38 + 14.5, -52 + 14.5, 4.4, 0.9, 46, S, roof=ROOFS[1], n=8)
    K.hall(b, Frame(38, 0.9, -46, -math.pi / 2), 16, 34, 10, S, bays=3)
    for (x, z, yaw, w) in ((38, -84, math.pi, 34), (38, -110, 0, 38), (-38, -96, 0, 38), (-52, -26, math.pi / 2, 22)):
        _barrack(b, Frame(x, 0.9, z, yaw), w, 11.5, 7.5, S)
    K.fountain_(b, 16, 0.9, -68, 3.2, mat=WHITE)
    for x, z in ((-40, 60), (46, 80), (-90, 110), (100, 50), (-110, -60), (110, -50), (54, 92), (-98, 100), (112, 60), (-118, -72), (-60, 34), (72, 30)):
        tree(b, x, ground(x, z) + 0.2, z, rng.uniform(10, 14), rng.uniform(4, 5.5), rng.choice(GREENS), kind=rng.choice(("round", "tall")))
    return b, (300, 300), 62


def cair_town(b, ground, half_w, Z0, Z1, WL):
    """What Gondor built on Cair Andros (make_map_free.cair_andros makes the isle): a wall round the cliff-tops with its
    towers, the keep at the ship's prow in a ward of its own, a street of houses and barracks down the isle, the
    water-gate and its quay under the stern."""
    rng = b.rng
    S = Style(**{**FORT, "roofs": ROOFS + ROOFS_LOW[:2]})
    H = 10
    # walls (walked so that +X's side runs toward -Z: the outside lies without)
    right = [(0.79 * half_w(z), z) for z in range(int(Z1) - 34, int(Z0) + 100, -58)]
    left = [(-x, z) for x, z in right[::-1]]
    loop = [(0.0, Z1 - 10)] + right + [(0.0, Z0 + 62)] + left
    K.wall_loop(b, loop, ground, H, 4.6, S, closed=True, tower_r=7.0, tower_h=17, roof=ROOFS, merlon=8.0, n=8, slits=0, foot=8)
    gz = Z1 - 10
    K.gatehouse(b, Frame(0, ground(0, gz - 4), gz, 0), 34, 17, S, depth=13, tower_r=8, roof=ROOFS[1], arch_w=9, n=8, base=-14)
    # the prow's ward
    kz = Z0 + 150
    ky = ground(0, kz) + 0.5
    ward = [(-50, kz - 48), (50, kz - 48), (60, kz + 46), (-60, kz + 46)]
    K.plate(b, ward, ky + 1.5, WHITE, PAVING, skirt=ky - 12, cells=22)
    K.wall_loop(b, ward, lambda x, z: ky + 1.5, 12, 5, S, closed=True, tower_r=8, tower_h=22, roof=None, merlon=7.0, n=10, foot=12, skip=(2,))
    for s in (-1, 1):
        a, c = ((60, kz + 46), (12, kz + 46)) if s > 0 else ((-12, kz + 46), (-60, kz + 46))
        K.wall_run(b, a, c, ky + 1.5, ky + 13.5, 5, S, base=ky - 10, merlon=7.0, ends=False)
    K.gatehouse(b, Frame(0, ky + 1.5, kz + 46, 0), 32, 18, S, depth=12, tower_r=7, roof=ROOFS[1], arch_w=9, n=8, base=-12)
    kf = Frame(0, ky + 1.5, kz - 12, 0)
    obox(b, kf, -20, 20, -5, 6, -20, 20, WHITE, mul(S.trim, 0.94))
    K.square_tower(b, kf, 33, 52, S, rc=ROOFS[0], pitch=50)
    for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        K.round_tower(b, sx * 17.5, kz - 12 + sz * 17.5, 4.8, ky + 1.5, 58, S, roof=ROOFS[1], n=8)
    K.banner(b, 0, ky + 84, kz - 12, 18, WHITE_FLAG, L=20, W=9)
    K.hall(b, Frame(-38, ky + 1.5, kz + 6, 0), 14, 34, 10, S, bays=3)
    _barrack(b, Frame(40, ky + 1.5, kz + 4, -math.pi / 2), 34, 11, 8, S)
    # the street down the isle, houses along it, fields and groves about them
    plots = Plots()
    plots.add(0, kz, 130, 104, 0)
    way = F.chaikin([(0, kz + 54), (8, -200), (-10, -60), (8, 90), (-6, 240), (0, gz - 6)], 2)
    ok = lambda x, z: abs(x) < 0.62 * half_w(z) and Z0 + 215 < z < gz - 22      # noqa: E731
    y = lambda x, z: ground(x, z) + 0.2                                       # noqa: E731
    K.street(b, way, S, plots, y, width=9, W=(13, 20), D=(11, 14), H=(8, 13), gap=(1, 10), miss=0.12, paving=(0.55, 0.48, 0.37), ok=ok, back_wins=False)
    for (x, z, yaw) in ((-52, -150, math.pi / 2), (54, -90, -math.pi / 2), (-54, 40, math.pi / 2), (56, 150, -math.pi / 2), (-52, 230, math.pi / 2)):
        if plots.take(x, z, 14, 40, 0):
            _barrack(b, Frame(x, y(x, z), z, yaw), 38, 12, 8, S)
    for _ in range(150):
        z = rng.uniform(Z0 + 215, Z1 - 40)
        x = rng.uniform(-0.66, 0.66) * half_w(z)
        if fbm(x, z, 60, 2, 12.0) < 0.0 or not plots.take(x, z, 9, 9, 0):
            continue
        tree(b, x, ground(x, z) + 0.4, z, rng.uniform(11, 17), rng.uniform(4.6, 7), rng.choice(GREENS), kind=rng.choice(("round", "tall")))
    # the water-gate's quay under the stern
    qz = Z1 - 26
    for s in (-1, 1):
        obox(b, Frame(s * 72, WL - 4, qz, 0), -9, 9, 0, 8, -34, 26, WHITE, mul(S.trim, 0.86))
        K.crane(b, s * 74, WL + 4, qz + 10, s * math.pi / 2, 13)
        K.cargo(b, s * 70, WL + 4, qz - 14, 5, 5)
    K.tall_ship(b, 102, WL - 0.3, qz - 6, 0.0, 40, stripe=(0.12, 0.12, 0.16))
    K.tall_ship(b, -104, WL - 0.3, qz + 4, math.pi, 36, furled=True)


def fortress_numenorean():
    """A Númenórean fortress of old on the shores of Middle-earth: a square of great smooth walls, a round tower at each corner,
    the gate-house and a tall square keep, half forsaken."""
    import ruins_kit as RK
    b = B(307)
    rng = b.rng
    S = Style(walls=[(0.86, 0.8, 0.7), (0.78, 0.72, 0.63)], roofs=[(0.5, 0.48, 0.5)], trim=(0.88, 0.82, 0.72), chimney=0)
    F._ground_disc(b, 118, (0.95, 1.0, 0.85), mat=GRASSP)
    y = lambda x, z: 0.8                                                      # noqa: E731
    sq = [(-68, -68), (68, -68), (68, 68), (-68, 68)]
    K.plate(b, sq, 0.8, WHITE, (0.55, 0.5, 0.42), skirt=-6, cells=22)
    K.wall_loop(b, sq, y, 20, 7.5, S, closed=True, tower_r=13, tower_h=32, roof=None, merlon=7, n=14, slits=20, pier=22, batter=1.4, skip=(1, 2))
    RK.wall_run(b, sq[1], sq[2], 0.8, 20.8, 7.5, S)
    for s in (-1, 1):
        a, c = ((68, 68), (17, 68)) if s > 0 else ((-17, 68), (-68, 68))
        K.wall_run(b, a, c, 0.8, 20.8, 7.5, S, base=-5, merlon=7, slits=20, ends=False, batter=1.4)
    K.gatehouse(b, Frame(0, 0.8, 69, 0), 44, 26, S, depth=17, tower_r=9.5, roof=None, arch_w=11, n=12)
    kf = Frame(0, 0.8, -14, 0)
    obox(b, kf, -24, 24, -5, 7, -24, 24, WHITE, mul(S.trim, 0.92))
    K.square_tower(b, kf, 40, 58, S, roof=False)
    for (x, z, yaw, w) in ((-48, 10, math.pi / 2, 44), (48, 4, -math.pi / 2, 40), (-30, 44, 0, 26)):
        RK.house(b, Frame(x, 0.8, z, yaw), w, 13, 10, S)
    for _ in range(14):
        x, z = P(rng.uniform(0.3, math.tau - 0.3), rng.uniform(96, 112))
        tree(b, x, 0.3, z, rng.uniform(8, 12), rng.uniform(3.4, 5), rng.choice(GREENS))
    return b, (240, 240), 76
