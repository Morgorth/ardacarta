"""Isengard for the atlas: the Ring and Orthanc (TT III-8 'The Road to Isengard', III-10 'The Voice of Saruman'), built with
city_kit.py's yard. Design of our own from the text; nothing is copied from films, games or paintings."""
import math

import city_kit as K
import make_map_free as F
import shadow_forts as D
from city_kit import Style, pane
from make_map_free import B, Frame, GLOW, PAINT, ROCKP, STONE, Vector, beam, circle, cone, cyl, fbm, mul, obox, radial, ribbon, smooth  # noqa: F401

TAU = math.tau
GREY = Style(wall_mat=STONE, walls=[(0.3, 0.285, 0.265), (0.25, 0.24, 0.225), (0.34, 0.32, 0.295)], roof_mat=PAINT, roofs=[(0.05, 0.043, 0.04), (0.065, 0.05, 0.042), (0.04, 0.038, 0.04)],
             trim=(0.36, 0.34, 0.315), pitch=(34, 44), hip=0.2, chimney=0.0, dormer=0.0, storey=6, win_w=2.6, win_h=4.6, gap=8.0, front=0.3, door=(0.03, 0.026, 0.024), glass=(0.05, 0.035, 0.028), finial=(0.02, 0.018, 0.018))
IRON = (0.03, 0.027, 0.026)
OB = (0.036, 0.039, 0.048)           # Orthanc's stone, "black and gleaming hard"
RED, BLUE, GREEN = (1.0, 0.3, 0.06), (0.3, 0.5, 1.0), (0.5, 1.0, 0.3)     # the vents' light, "red, or blue, or venomous green"


def _ngon(x, z, r, n, a0=0.0):
    return [(x + r * math.cos(a0 + TAU * k / n), z + r * math.sin(a0 + TAU * k / n)) for k in range(n)]


def _tier(b, poly, y0, y1, col, top=True, poly_top=None, top_col=None, mat=PAINT, sheen=0.0):
    """A stage of a many-sided pier; `sheen` lights every other facet, as polished stone takes the sky."""
    pt = poly_top or poly
    cx, cz = sum(p[0] for p in poly) / len(poly), sum(p[1] for p in poly) / len(poly)
    n = len(poly)
    for i in range(n):
        p, q, u, v = poly[i], poly[(i + 1) % n], pt[(i + 1) % n], pt[i]
        o = ((p[0] + q[0]) / 2 - cx, 0, (p[1] + q[1]) / 2 - cz)
        b.face([(p[0], y0, p[1]), (q[0], y0, q[1]), (u[0], y1, u[1]), (v[0], y1, v[1])], mat, mul(col, 1 + (sheen if i % 2 else -sheen * 0.3)), d=o)
    if top:
        b.face([(p[0], y1, p[1]) for p in pt], mat, top_col or col, d=(0, 1, 0))


def _orthanc(b, sx, sy):
    """'A peak and isle of rock it was, black and gleaming hard: four mighty piers of many-sided stone were welded into one, but near
    the summit they opened into gaping horns, their pinnacles sharp as the points of spears, keen-edged as knives.'"""
    n0 = len(b.V)
    for k, (r, h) in enumerate(((78, 5), (68, 10), (58, 15))):
        _tier(b, _ngon(0, 0, r, 16, 0.1), 0 if k == 0 else h - 6, h, mul(OB, 1.1 + 0.25 * k), sheen=0.3)
    for k in range(27):                                                        # the stair of seven and twenty steps
        obox(b, Frame(0, 0, 80 - k * 0.95, 0), -11, 11, k * 0.55 - 0.6, 0.55 + k * 0.55, -0.7, 0.7, PAINT, mul(OB, 2.2 if k % 2 else 1.6))
    for s in (-1, 1):
        obox(b, Frame(s * 12.6, 0, 68, 0), -1.8, 1.8, 0, 17, -13, 13, PAINT, mul(OB, 1.2))
        cone(b, s * 12.6, 79, 2.4, 17, 27, 4, PAINT, mul(OB, 1.5))
    H1, TOP = 206.0, 246.0
    _tier(b, _ngon(0, 0, 27, 16, 0.2), 14, H1 + 16, mul(OB, 0.75), top=False)
    for i, (px, pz) in enumerate(((16, 16), (-16, 16), (-16, -16), (16, -16))):
        a0 = 0.15 + i * 0.4
        l_ = math.hypot(px, pz)
        ox, oz = px / l_, pz / l_
        tx, tz = -oz, ox
        _tier(b, _ngon(px, pz, 23.5, 12, a0), 14, 40, mul(OB, 1.15), poly_top=_ngon(px, pz, 21, 12, a0), sheen=0.5)
        _tier(b, _ngon(px, pz, 21, 12, a0), 40, H1, OB, top=False, poly_top=_ngon(px * 0.94, pz * 0.94, 18, 12, a0), sheen=0.55)
        for y in (92, 148):                                                    # bands cut round the pier
            r = 21 - 3 * (y - 40) / (H1 - 40)
            _tier(b, _ngon(px * 0.97, pz * 0.97, r + 0.9, 12, a0), y, y + 2.6, mul(OB, 1.5), sheen=0.3)
        for f_ in range(5):                                                    # knife ridges up the many-sided stone, each ending in a spike
            a = math.atan2(oz, ox) + (f_ - 2) * 0.55
            c_, s_ = math.cos(a), math.sin(a)
            r0, r1 = 24.5, 19.6
            hh = H1 - 10 - 26 * abs(f_ - 2)
            w = 1.5
            p0, p1 = (px + r0 * c_, pz + r0 * s_), (px * 0.94 + r1 * c_, pz * 0.94 + r1 * s_)
            for sg in (-1, 1):
                b.face([(p0[0], 14, p0[1]), (p1[0], hh, p1[1]), (p1[0] - 3 * c_ - sg * w * s_ * 1.6, hh, p1[1] - 3 * s_ + sg * w * c_ * 1.6),
                        (p0[0] - 4.5 * c_ - sg * w * s_ * 1.6, 14, p0[1] - 4.5 * s_ + sg * w * c_ * 1.6)], PAINT, mul(OB, 1.7 if sg > 0 else 0.7), d=(-sg * s_, 0, sg * c_))
            D.claw(b, p1[0] - 1.2 * c_, hh - 1, p1[1] - 1.2 * s_, c_, s_, 13, 3.6, 0.16, 0.12, col=mul(OB, 1.3))
        segs = [(H1, 18.0, -1.0), (TOP - 14, 16.5, 4.0), (TOP + 6, 13.0, 11.0), (TOP + 28, 9.0, 20.5), (TOP + 46, 5.6, 29.0)]
        bx, bz = px * 0.94, pz * 0.94
        for j, ((ya, ra, oa), (yb, rb, ob)) in enumerate(zip(segs[:-1], segs[1:])):
            _tier(b, _ngon(bx + ox * oa, bz + oz * oa, ra, 12, a0), ya, yb, mul(OB, 1.05 + 0.1 * j), top=j == 3, poly_top=_ngon(bx + ox * ob, bz + oz * ob, rb, 12, a0), sheen=0.55)
        cx, cz = bx + ox * 29, bz + oz * 29                                      # the pinnacle, keen-edged as a knife
        q = [(cx + ox * 8, cz + oz * 8), (cx + tx * 2.6, cz + tz * 2.6), (cx - ox * 7, cz - oz * 7), (cx - tx * 2.6, cz - tz * 2.6)]
        tip = (cx + ox * 9, TOP + 94, cz + oz * 9)
        for k in range(4):
            p, r_ = q[k], q[(k + 1) % 4]
            b.face([(p[0], TOP + 44, p[1]), (r_[0], TOP + 44, r_[1]), tip], PAINT, mul(OB, 1.9 if k % 2 else 1.1), away=(cx, TOP + 50, cz))
        for sg in (-1, 1):                                                     # lesser blades beside it
            D.claw(b, bx + ox * 15 + tx * sg * 11, TOP + 10, bz + oz * 15 + tz * sg * 11, ox * 0.8 + tx * sg * 0.6, oz * 0.8 + tz * sg * 0.6, 34, 5, 0.12, 0.2, col=mul(OB, 1.3))
        for (y, w) in ((66, 0), (118, -0.55), (126, 0.55), (176, 0), (228, 0.3)):                       # windows, few and far up
            a = math.atan2(oz, ox) + w
            r = 21.4 - 3 * (min(y, H1) - 40) / (H1 - 40)
            fr = Frame(px * 0.97 + r * math.cos(a), y, pz * 0.97 + r * math.sin(a), math.atan2(math.cos(a), math.sin(a)))
            pane(b, lambda s, v, o: fr(s, v, o), 0, -1.2, 5, 12, "arch", 0.9, (0.02, 0.02, 0.024))
            pane(b, lambda s, v, o: fr(s, v, o), 0, 0, 2.6, 9, "arch", 1.3, (0.8, 0.86, 1.0), GLOW)
    _tier(b, _ngon(0, 0, 31, 16), TOP - 8, TOP - 2, mul(OB, 0.9), top_col=mul(OB, 3.0))                 # the polished floor, written with strange signs
    for k in range(8):
        a = TAU * k / 8
        obox(b, Frame(20 * math.cos(a), TOP - 2, 20 * math.sin(a), -a), -4, 4, 0, 0.25, -0.5, 0.5, PAINT, (0.3, 0.3, 0.32))
    g = Frame(0, 14.5, 33, 0)                                                   # the door, high above the plain; the balcony and the window over it
    obox(b, g, -11, 11, -2, 36, -12, 0, PAINT, mul(OB, 1.2))
    K.deep_gate(b, g, 6.0, 26, "arch", rings=3, step=1.7, depth=4.0, mat=PAINT, col=mul(OB, 2.0), dark=(0.02, 0.018, 0.018))
    for s in (-1, 1):
        obox(b, g, s * 3 - 2.6, s * 3 + 2.6, 0, 17, 0.5, 1.1, PAINT, (0.09, 0.085, 0.085))
    obox(b, Frame(0, 58, 33, 0), -13, 13, -2, 0, -12, 7, PAINT, mul(OB, 1.6), bottom=True)
    for k in range(9):
        obox(b, Frame(-12 + 3 * k, 58, 39.4, 0), -0.4, 0.4, 0, 4.4, -0.4, 0.4, PAINT, (0.12, 0.115, 0.11))
    obox(b, Frame(0, 58, 39.4, 0), -13, 13, 4.2, 5.0, -0.5, 0.5, PAINT, (0.12, 0.115, 0.11), bottom=True)
    pane(b, lambda s, v, o: Vector((s, 58 + v, 30.5 + o)), 0, 0, 7.5, 17, "arch", 0.6, (0.9, 0.82, 0.6), GLOW)
    for i in range(n0, len(b.V)):
        v = b.V[i]
        b.V[i] = Vector((v.x * sx, v.y * sy, v.z * sx))


def _wheel(b, x, y, z, r, yaw, spin=0.0):
    """An iron wheel on its trestle over a shaft."""
    f = Frame(x, y, z, yaw)
    n = 14
    for w in (-1.6, 1.6):
        for i in range(n):
            a, c = TAU * i / n + spin, TAU * (i + 1) / n + spin
            q = lambda t, rr: f(rr * math.cos(t), r * 1.12 + rr * math.sin(t), w)                         # noqa: E731, B023
            b.face([q(a, r), q(c, r), q(c, r * 0.84), q(a, r * 0.84)], PAINT, mul(IRON, 1.6), d=f(0, 0, w) - f(0, 0, 0))
    for i in range(n):
        a, c = TAU * i / n + spin, TAU * (i + 1) / n + spin
        q = lambda t, w: f(r * math.cos(t), r * 1.12 + r * math.sin(t), w)                               # noqa: E731, B023
        b.face([q(a, -1.6), q(c, -1.6), q(c, 1.6), q(a, 1.6)], PAINT, mul(IRON, 2.2), away=f(0, r * 1.12, 0))
        if i % 2 == 0:
            m = f(r * 1.08 * math.cos(a), r * 1.12 + r * 1.08 * math.sin(a), 0)
            obox(b, Frame(m.x, m.y, m.z, yaw), -1.1, 1.1, -1.1, 1.1, -2.2, 2.2, PAINT, IRON, bottom=True)
    for i in range(3):
        a = math.pi * i / 3 + spin
        beam(b, f(-r * 0.9 * math.cos(a), r * 1.12 - r * 0.9 * math.sin(a), 0), f(r * 0.9 * math.cos(a), r * 1.12 + r * 0.9 * math.sin(a), 0), 0.8, PAINT, mul(IRON, 1.3))
    for w in (-4, 4):
        for s in (-1, 1):
            beam(b, f(s * r * 0.75, 0, w), f(0, r * 1.2, w), 1.0, PAINT, (0.16, 0.105, 0.065))
    beam(b, f(0, r * 1.12, -5), f(0, r * 1.12, 5), 1.0, PAINT, mul(IRON, 2))


def _vent(b, x, z, r, col, n=9):
    """A shaft's head: a low dome of stone like a grave-mound, ribbed, an iron collar about the vent, its light from beneath."""
    rng = b.rng
    ph = rng.random()
    prof = [(1.18, 0.0), (1.0, 0.16), (0.8, 0.36), (0.5, 0.52), (0.34, 0.56)]
    F.revolve(b, x, 0.3, z, [(r * u, r * v) for u, v in prof], n, ROCKP, mul((0.27, 0.26, 0.245), rng.uniform(0.85, 1.12)), phase=ph)
    y = 0.3 + r * 0.56
    cyl(b, x, z, r * 0.36, y - 1.5, y + r * 0.2, n, PAINT, IRON, top=False)
    b.face([(x + r * 0.31 * math.cos(TAU * k / n), y + r * 0.16, z + r * 0.31 * math.sin(TAU * k / n)) for k in range(n)], GLOW, col, d=(0, 1, 0))
    for k in range(3):
        a = TAU * k / 3 + ph
        obox(b, Frame(x, y + r * 0.2, z, a), -r * 0.36, r * 0.36, 0, 0.8, -0.5, 0.5, PAINT, IRON, bottom=True)
    fr = Frame(x + r * 0.98 * math.sin(ph), 0.3, z + r * 0.98 * math.cos(ph), ph)                      # its doorway
    obox(b, fr, -r * 0.24, r * 0.24, -1, r * 0.42, -r * 0.3, r * 0.14, STONE, GREY.trim)
    pane(b, lambda s, v, o: fr(s, v, r * 0.14 + o), 0, 0.3, r * 0.27, r * 0.33, "arch", 0.25, mul(col, 0.55), GLOW)


def _forge(b, x, z, yaw, W, DD, H, stacks, S=GREY):
    """A furnace-hall: long, low-roofed with a louvre along its ridge, great stacks at its back, fire in its mouths."""
    f = Frame(x, 0.4, z, yaw)
    ry = K.house(b, f, W, DD, H, S, gable_front=False, hipped=False, pitch=30, door=False, wins=(False, True, True, True))
    obox(b, f, -W * 0.36, W * 0.36, ry - 3, ry + 3, -2.6, 2.6, PAINT, IRON)
    K.roof_gable(b, Frame(*f(0, ry + 3, 0), yaw), W * 0.76, 6.4, 0, 34, PAINT, S.roofs[0], PAINT, IRON, 0.8)
    n = max(2, int(W / 14))
    for i in range(n):
        u = (i - (n - 1) / 2) * W / n
        pane(b, lambda s, v, o: f(s, v, DD / 2 + o), u, 0, 7.5, H * 0.74, "round", 0.3, (0.02, 0.017, 0.016))
        pane(b, lambda s, v, o: f(s, v, DD / 2 + o), u, 0, 5.2, H * 0.52, "round", 0.6, RED, GLOW)
        for s in (-1, 1):
            obox(b, f, u + s * 5.2 - 1.1, u + s * 5.2 + 1.1, -2, H * 0.9, DD / 2, DD / 2 + 1.8, STONE, S.trim)
    for i in range(stacks):
        q = f((i - (stacks - 1) / 2) * W / stacks, 0, -DD / 2 - 3)
        h = b.rng.uniform(46, 66)
        F.revolve(b, q.x, 0, q.z, [(6.4, 0), (5.2, H), (3.7, h), (4.6, h + 1), (4.6, h + 4)], 8, STONE, mul(S.walls[1], 0.85), shade=0.1)
        b.face([(q.x + 3.9 * math.cos(TAU * k / 8), h + 3.6, q.z + 3.9 * math.sin(TAU * k / 8)) for k in range(8)], GLOW, mul(RED, 0.8), d=(0, 1, 0))


def orthanc_isengard():
    """TT III-8: a great ring-wall of stone like towering cliffs, a mile from rim to rim; one entrance only, a great arch in the southern
    wall and a long tunnel shut at either end with mighty doors of iron; chambers, halls and passages cut back into the walls
    on their inner side, so that all the open circle was overlooked by countless windows and dark doors; the plain paved with dark
    hard flags, long lines of pillars of marble, copper and iron joined by heavy chains; shafts under low mounds and domes of stone, iron
    wheels, furnaces; plumes of vapour lit from beneath with red light, or blue, or venomous green; and at the centre Orthanc.
    The tower is drawn ~2x the text's 500 ft and broad, so it stands well above its ring on the map. The arch faces +Z."""
    b = B(201)
    rng = b.rng
    Ri, Ro = 760.0, 822.0
    ang = lambda x, z: math.atan2(x, z)                                        # noqa: E731  (0 = the gate's side, +Z)

    def top_at(a):
        return 92 + 20 * fbm(math.cos(a) * 300, math.sin(a) * 300, 130, 2, 1.0) + 12 * abs(fbm(math.cos(a) * 760, math.sin(a) * 760, 60, 2, 4.0))

    def h(x, z):
        r, a = math.hypot(x, z), ang(x, z)
        if r < Ri - 1:
            return -0.4                                                        # (the field lifts its ground by F.LIFT)
        t = top_at(a)
        rag = 1 + 0.14 * fbm(x, z, 34, 2, 7.0)
        if r <= Ro + 1:
            return t * (rag if r > Ri + 6 else 0.94)
        k = min(1.0, (r - Ro) / 118)
        return max(-6.0, t * 0.86 * (1 - k) ** 1.7 * (1 + 0.22 * fbm(x, z, 40, 3, 5.0)) - 6 * k)

    def paint(x, z, y, n):
        r = math.hypot(x, z)
        if r < Ri - 3:
            k = 0.86 + 0.2 * fbm(x, z, 60, 3, 2.0)
            return STONE, mul((0.215, 0.21, 0.205), k)
        return ROCKP, mul((0.25, 0.24, 0.23), (0.6 + 0.42 * max(n.y, 0)) * (0.88 + 0.22 * fbm(x, z, 40, 2, 3.0)))
    radial(b, 0, 0, Ro + 118, 0, 168, h, paint, rings=[0, 90, 190, 290, 390, 490, 590, 680, Ri - 2, Ri + 3, Ri + 14, Ri + 34, Ro - 4, Ro + 4, Ro + 26, Ro + 56, Ro + 88, Ro + 118], skirt=-12)
    # ---- the wall's inner face, hewn into halls: piers, ledges, countless windows and dark doors
    nb = 60
    for i in range(nb):
        a = TAU * (i + 0.5) / nb
        t = min(top_at(a - 0.04), top_at(a), top_at(a + 0.04))
        if abs((a + math.pi) % TAU - math.pi) < 0.11:
            continue
        L = TAU * Ri / nb
        f = Frame((Ri - 1.5) * math.sin(a), 0.4, (Ri - 1.5) * math.cos(a), a + math.pi)
        obox(b, f, -L / 2 - 3, -L / 2 + 3, -3, t * 0.82, -10, 7, STONE, GREY.walls[i % 3])                      # a pier
        cone(b, *(lambda p: (p.x, p.z))(f(-L / 2, 0, 2)), 6.6, t * 0.82 + 0.4, t * 0.82 + 13, 4, STONE, GREY.walls[1])
        for k, y in enumerate((23, 44)):
            obox(b, f, -L / 2 + 3, L / 2 - 3, y - 1.6, y, -8, 4.4, STONE, GREY.trim, bottom=True)                   # ledges to walk on
        fw = lambda s, y, o, f=f: f(s, y, o)                                                                 # noqa: E731
        K.deep_gate(b, f, 6.2, 17, "arch", rings=2, step=2.0, depth=3.0, mat=STONE, col=GREY.trim, dark=(0.02, 0.018, 0.018))
        if rng.random() < 0.4:
            pane(b, fw, 0, 0, 7.0, 9, "arch", 0.5, mul(RED, 0.75), GLOW)
        for row, y in enumerate((5, 27, 48, 62)):
            if y + 10 > t * 0.86:
                continue
            m = 6 if row else 4
            for j in range(m):
                s = (j - (m - 1) / 2) * (L - 12) / (m - (0 if row else 1))
                if row == 0 and abs(s) < 15:
                    continue
                lit = rng.random() < 0.3
                pane(b, fw, s, y, 5.0, 9.0, "arch", 0.9 if y < 50 else 0.3, (0.025, 0.022, 0.022))
                if lit:
                    pane(b, fw, s, y + 0.6, 3.2, 7.0, "arch", 1.3 if y < 50 else 0.7, (1.0, 0.5, 0.16), GLOW)
    # ---- the great arch: a front of dressed stone within and without, two drum towers, iron doors ajar
    for sg, zz in ((1, Ro + 14), (-1, Ri - 8)):
        g = Frame(0, 0.4, zz, 0 if sg > 0 else math.pi)
        obox(b, g, -62, 62, -6, 104, -46, 0, STONE, GREY.walls[0])
        obox(b, g, -65, 65, 104, 111, -46, 3, STONE, GREY.trim, bottom=True)
        for i in range(12):
            obox(b, g, -63 + i * 11 - 0.0, -63 + i * 11 + 5.6, 111, 118, -1, 3, STONE, GREY.walls[2])
        K.deep_gate(b, g, 19, 66, "arch", rings=5, step=3.2, depth=9, mat=STONE, col=GREY.trim, dark=(0.02, 0.018, 0.018))
        pane(b, lambda s, v, o: g(s, v, o), 0, 0, 30, 34, "arch", 0.6, mul(RED, 0.5), GLOW)
        for s in (-1, 1):                                                      # the leaves, plated and barred
            fd = Frame(*g(s * 18, 0, 3.0), g_yaw(sg) + s * -0.55)
            obox(b, fd, min(0, -s * 17), max(0, -s * 17), 0, 46, -1, 1, PAINT, mul(IRON, 1.8))
            for v in (6, 18, 30, 42):
                obox(b, fd, min(0, -s * 17), max(0, -s * 17), v, v + 2.4, 1, 1.8, PAINT, mul(IRON, 3.2), bottom=True)
            q = g(s * 60, 0, -8)
            K.round_tower(b, q.x, q.z, 19, 0.4, 118, GREY, n=12, slits=4, foot=8, roof=None)
            fire = g(s * 34, 0, 16)
            cyl(b, fire.x, fire.z, 4, -2, 12, 6, STONE, GREY.trim)
            D.fire(b, fire.x, 12, fire.z, 4.2)
        for k in range(5):
            pane(b, lambda s, v, o: g(s, v, o), -28 + 14 * k, 80, 5, 12, "arch", 0.4, (1.0, 0.5, 0.16) if k % 2 else (0.02, 0.018, 0.018), GLOW if k % 2 else PAINT)
    # ---- eight roads to the centre between chained pillars
    PIL = [(STONE, (0.92, 0.88, 0.8)), (PAINT, (0.42, 0.2, 0.1)), (PAINT, mul(IRON, 2.4))]                 # marble, copper, iron
    for s_ in range(8):
        a = TAU * s_ / 8
        ox, oz = math.sin(a), math.cos(a)
        fr = Frame(0, 0.4, 0, a)
        obox(b, fr, -14, 14, -1, 0.9, 122, 745, STONE, (0.36, 0.345, 0.325))
        for sg in (-1, 1):
            obox(b, fr, sg * 13 - 1.2, sg * 13 + 1.2, -1, 1.7, 122, 745, STONE, (0.27, 0.26, 0.25))
            prev = None
            for k in range(11):
                rr = 140 + k * 59
                p = fr(sg * 19, 0, rr)
                m, c = PIL[(k + s_) % 3]
                obox(b, Frame(p.x, 0, p.z, a), -4, 4, 0, 3, -4, 4, STONE, GREY.trim)
                cyl(b, p.x, p.z, 2.7, 3, 24, 6, m, c)
                obox(b, Frame(p.x, 24, p.z, a), -3.5, 3.5, 0, 2, -3.5, 3.5, m, mul(c, 0.9), bottom=True)
                if prev is not None:                                           # the heavy chain, hanging between
                    mid = ((prev.x + p.x) / 2, 13.5, (prev.z + p.z) / 2)
                    beam(b, (prev.x, 21.5, prev.z), mid, 0.62, PAINT, mul(IRON, 1.6))
                    beam(b, mid, (p.x, 21.5, p.z), 0.62, PAINT, mul(IRON, 1.6))
                prev = p
    # ---- between them: furnace-halls, barracks, stores, shafts, wheels
    plots = K.Plots()
    for s_ in range(8):
        plots.add(435 * math.sin(TAU * s_ / 8), 435 * math.cos(TAU * s_ / 8), 58, 660, TAU * s_ / 8)
    for s_ in range(8):
        a = TAU * (s_ + 0.5) / 8
        for (r, W, DD, H, st, da) in ((560, 86, 30, 20, 3, 0.0),) if s_ % 2 == 0 else ((420, 64, 26, 17, 2, 0.0),):
            x, z = r * math.sin(a + da), r * math.cos(a + da)
            _forge(b, x, z, a + math.pi, W, DD, H, st)
            plots.add(x, z, W + 14, DD + 34, a)
        for da, r in ((-0.2, 690), (0.2, 690), (0.0, 706)) if s_ % 2 else ((-0.22, 700), (0.22, 700)):        # rows of barracks under the wall
            for k in (-1, 0, 1):
                aa = a + da + k * 0.052
                x, z = r * math.sin(aa), r * math.cos(aa)
                if plots.take(x, z, 24, 46, aa):
                    K.house(b, Frame(x, 0.4, z, aa + math.pi), 21, 42, 10, GREY, gable_front=True, hipped=False, chim=False, every=1.6)
    spots = 0
    for _ in range(1500):
        if spots >= 58:
            break
        a, r = rng.uniform(0, TAU), rng.uniform(185, 720)
        x, z = r * math.sin(a), r * math.cos(a)
        rad = rng.uniform(13, 25)
        if not plots.take(x, z, rad * 2.7, rad * 2.7, 0):
            continue
        spots += 1
        k = spots % 5
        if k == 0:                                                             # an open shaft and the wheel over it
            F.revolve(b, x, 0.3, z, [(rad * 1.1, 0), (rad * 1.05, 3.4), (rad * 0.82, 3.4), (rad * 0.82, 0.3)], 10, STONE, GREY.trim)
            b.face([(x + rad * 0.82 * math.cos(TAU * j / 10), 0.75, z + rad * 0.82 * math.sin(TAU * j / 10)) for j in range(10)], PAINT, (0.02, 0.016, 0.015), d=(0, 1, 0))
            b.face([(x + rad * 0.5 * math.cos(TAU * j / 8), 1.0, z + rad * 0.5 * math.sin(TAU * j / 8)) for j in range(8)], GLOW, mul(RED, 0.55), d=(0, 1, 0))
            _wheel(b, x, 1.0, z, rad * 0.86, rng.uniform(0, 3), rng.random())
        elif k == 1:                                                           # felled trees in stacks, ore and coal
            yaw = rng.uniform(0, 3)
            f = Frame(x, 0.4, z, yaw)
            for (v, y, n) in ((0, 1.7, 5), (0, 4.7, 4), (0, 7.7, 3)):
                for j in range(n):
                    w = (j - (n - 1) / 2) * 3.6
                    beam(b, f(-rad * 0.95, y, w), f(rad * 0.95, y, w), 1.7, PAINT, mul((0.3, 0.19, 0.11), rng.uniform(0.75, 1.15)))
            p = f(0, 0, rad * 0.9)
            cone(b, p.x, p.z, rad * 0.5, 0.2, rad * 0.32, 7, PAINT, (0.024, 0.022, 0.022))
        else:
            _vent(b, x, z, rad, rng.choice((RED, RED, RED, BLUE, GREEN)))
    _orthanc(b, 1.6, 1.35)
    b.ao = {"reach": 70}
    b.uv_k = 4.5
    return b, (2 * (Ro + 118), 2 * (Ro + 118)), 460


def g_yaw(sg):
    return 0.0 if sg > 0 else math.pi
