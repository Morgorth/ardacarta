"""Hero pieces of Aman in the Years of the Trees, the works of the Valar: Valmar of many bells, the Máhanaxar, Ilmarin on Taniquetil, the
mansions of Aulë, the isle of Estë in Lórellin and the Halls of Mandos. (The Two Trees are in aman_trees.py, and come
first in this catalog.)

Listed in make_map_aman.py (with aman_eldar.py); runs alone too:
  "C:\\Program Files\\Blender Foundation\\Blender 5.3\\blender.exe" -b --factory-startup \\
      -P tools/blender/aman_valar.py -- --out build/pieces/valar --preview build/pieces/valar/preview [--only id,id]

Same conventions as make_map_free.py: real metres, +Y up, the front (gate, low ground) toward +Z, a base below y=0, one
mesh and at most 4 materials a piece. The Valar's palette: white and pale gold stone, silver domes, gold.

Every design is original and drawn from the text only (cited in each docstring and in the catalog notes: The
Silmarillion, chiefly the Valaquenta, 'Of the Beginning of Days' and 'Of the Darkening of Valinor'; facts gathered in
docs/research/2026-12-aman.md); nothing is copied from maps, films, games or paintings.
"""
import math
import os
import random
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_map_free as F  # noqa: E402
from make_map_free import (B, Frame, GOLD, GRASSP, LIFT, PAINT, ROCK, SLATE, STONE, WHITE, beam, bole,  # noqa: E402
                           circle, cone, cyl, faded, fbm, field, frustum, house2, ico, mul, obox, prism, radial, revolve,
                           ribbon, ring_wall, smooth, tree)
from numenor_pieces import dome  # noqa: E402
import aman_trees  # noqa: E402  (the Two Trees, and the faceted masses, jewels and limbs shared with them)
from aman_trees import _lerp, gem, limb, mass  # noqa: E402,F401

# The Valar's palette (linear): white and pale gold stone, silver, gold.
W = (0.95, 0.94, 0.9)              # white stone
PG = (0.98, 0.9, 0.7)              # pale gold stone
GC = (1.0, 0.88, 0.56)             # gold
SILVER = (0.8, 0.84, 0.9)          # silver, in paint (its blue never 0.15 over its red: settlements.js takes flat blue paint for water)
OAKS = [(0.34, 0.5, 0.22), (0.3, 0.46, 0.2), (0.38, 0.52, 0.24)]


# ============================================================ Valmar
def bell_tower(b, x, z, y0, r, h, cap="gold", col=W, yaw=0.0, base=-6.0, tiers=1):
    """A bell-tower of Valmar of many bells: a square white shaft, an open belfry with a golden bell hanging in it, a
    steep roof of gold or of silver; the greatest have a second, lesser belfry above the first. Returns the tip's
    height."""
    y = y0
    for t in range(tiers):
        f = Frame(x, y, z, yaw)
        r1 = r * 0.88
        sq0 = [tuple(f(u * r, 0, w * r))[::2] for u, w in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        sq1 = [tuple(f(u * r1, 0, w * r1))[::2] for u, w in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        frustum(b, sq0, sq1, y + (base if t == 0 else 0), y + h, WHITE, col, top=False)
        obox(b, f, -r1 * 1.14, r1 * 1.14, h, h + 1.6, -r1 * 1.14, r1 * 1.14, WHITE, mul(col, 1.04))
        yb = h + 1.6
        bh = r * 2.3
        pw = r * 0.26
        for u, w in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            obox(b, f, u * r1 - pw, u * r1 + pw, yb, yb + bh, w * r1 - pw, w * r1 + pw, WHITE, col, top=False)
        revolve(b, x, y + yb + bh * 0.14, z, [(r * 0.7, 0), (r * 0.46, bh * 0.3), (r * 0.34, bh * 0.66), (0, bh * 0.8)], 6,
                GOLD, GC, shade=0.2)                                         # the bell
        obox(b, f, -r1 * 1.14, r1 * 1.14, yb + bh, yb + bh + 1.6, -r1 * 1.14, r1 * 1.14, WHITE, mul(col, 1.04), bottom=True)
        y += yb + bh + 1.6
        r, h = r * 0.66, h * 0.16
    f = Frame(x, y, z, yaw)
    ro = r / 0.66 * 0.88 * 1.24
    rh = ro * (2.3 if cap == "gold" else 1.7)
    mat, rc = (GOLD, GC) if cap == "gold" else (PAINT, SILVER)
    cs = [f(-ro, 0, -ro), f(ro, 0, -ro), f(ro, 0, ro), f(-ro, 0, ro)]
    ap = f(0, rh, 0)
    for k in range(4):
        b.face([cs[k], cs[(k + 1) % 4], ap], mat, mul(rc, (0.84, 1.0, 0.95, 0.88)[k]), away=f(0, 0, 0))
    cone(b, x, z, 0.5 + ro * 0.05, y + rh - 0.8, y + rh + 2.2 + ro * 0.5, 4, GOLD, GC)
    return y + rh + 2.2 + ro * 0.5


def valar_rotunda(b, x, z, y0, r, h, dome_mat=PAINT, dome_col=SILVER, n=14, wall_mat=WHITE, wall_col=W, base=-6.0,
                  rise=0.95):
    """A round hall of the Valar: a white drum ringed by a colonnade under a golden roof, a great dome, a gold finial.
    Returns the tip's height."""
    cyl(b, x, z, r, y0 + base, y0 + h, n, wall_mat, wall_col, top=False)
    rc, hc = r + 4.6, h * 0.58
    for k in range(n):
        a = math.tau * (k + 0.5) / n
        cyl(b, x + rc * math.cos(a), z + rc * math.sin(a), 0.9 + r * 0.012, y0, y0 + hc, 5, wall_mat, wall_col, top=False)
    revolve(b, x, y0 + hc, z, [(r, -0.01), (rc + 1.6, 0), (rc + 1.6, 1.2), (r, 4.2)], n, GOLD, GC)
    revolve(b, x, y0 + h, z, [(r, 0), (r * 1.07, 1.0), (r * 1.07, 2.2), (r * 0.98, 2.2)], n, wall_mat, mul(wall_col, 1.03))
    dome(b, x, y0 + h + 2.2, z, r * 0.98, dome_mat, dome_col, n=n, rise=rise)
    top = y0 + h + 2.2 + r * 0.98 * rise
    cone(b, x, z, 1.2 + r * 0.05, top - 0.8, top + 4 + r * 0.3, 5, GOLD, GC)
    return top + 4 + r * 0.3


def valar_hall(b, f, w, d, h, roof_mat=GOLD, roof_col=GC, dome_col=SILVER):
    """A long hall of the Valar: white walls, a hipped roof of gold, a portico of columns on its front (+Z), a silver
    dome on a drum over its midst."""
    obox(b, f, -w / 2, w / 2, -6, h, -d / 2, d / 2, WHITE, W, top=False)
    ry = F.hip(b, f, w, d, h, 30, roof_mat, roof_col, over=1.2)
    for k in range(6):                                                    # the portico
        p = f(-w * 0.36 + k * w * 0.144, 0, d / 2 + 5)
        cyl(b, p.x, p.z, 1.0, p.y, p.y + h * 0.82, 5, WHITE, W, top=False)
    obox(b, f, -w * 0.42, w * 0.42, h * 0.82, h * 0.82 + 2.2, d / 2, d / 2 + 6.4, WHITE, mul(W, 1.03))
    c = f(0, 0, 0)
    rd = w * 0.3
    cyl(b, c.x, c.z, rd, c.y + h, ry + 4, 10, WHITE, W, top=False)
    dome(b, c.x, ry + 4, c.z, rd * 1.04, PAINT, dome_col, n=10, rise=1.0)
    cone(b, c.x, c.z, 1.2, ry + 3.4 + rd * 1.04, ry + 9 + rd * 1.04, 5, GOLD, GC)


VALMAR_RW = 380.0                  # the ring wall
VALMAR_R = 420.0


def _valmar_ground(x, z):
    r = math.hypot(x, z)
    return 16 * (1 - smooth(50, 372, r)) + 0.8 * fbm(x, z, 60, 2, 2.0) * smooth(386, 402, r) - 0.3


def valmar():
    """Silm 'Of the Beginning of Days', 'Of the Darkening of Valinor', Valaquenta: Valmar (Valimar) of many bells, the
    city of the Valar in the midst of the plain of Valinor: its golden gates, its silver domes seen shining from afar,
    its many bells; Nessa dancing there on lawns of never-fading green. Before its western gate (the front, +Z) the road
    goes out to the green mound Ezellohar. A round white city within a ring wall coped with gold; the great golden gate
    in the west between two bell-towers, a lesser gate in the east; a broad way through the midst to the highest
    bell-tower; a ring of lawns about it; fourteen domed halls, as many as the Valar, each with its bell-tower (the
    text names no hall: the count and the forms are ours); houses with roofs of gold and silver. Original design."""
    b = B(4120)
    rng = b.rng
    RW, R = VALMAR_RW, VALMAR_R
    gy = _valmar_ground

    def paint(x, z, y, n):
        r = math.hypot(x, z)
        v = 0.92 + 0.1 * fbm(x, z, 30, 3, 4.0)
        if r > RW + 2:
            return GRASSP, mul((0.74, 0.86, 0.56), v)
        return WHITE, mul((0.94, 0.9, 0.8) if r < 152 else (0.9, 0.88, 0.82), v)
    rings = [0, 26, 50, 76, 108, 140, 152, 184, 216, 248, 276, 304, 332, 358, 376, 384, 400, R]
    radial(b, 0, 0, R, 0, 56, gy, paint, rings=rings)

    def top(x, z):
        return gy(x, z) + LIFT
    # --- the ring wall, coped with gold; the gates west (front) and east
    gaps = [(0.0, 20.0), (math.pi, 13.0)]
    ring_wall(b, 0, 0, RW, 0, math.tau, -6, 15, 7, WHITE, W, seg=22, gaps=gaps)
    ring_wall(b, 0, 0, RW, 0, math.tau, 15, 16.4, 8.6, GOLD, GC, seg=22, gaps=gaps)
    # the great western gate: golden doors under a gold-roofed gatehouse, a bell-tower on either hand
    for zc, gw, gh, tr_, th in ((RW, 20.0, 31.0, 10.5, 52.0), (-RW, 13.0, 23.0, 8.0, 36.0)):
        f = Frame(0, 0, zc, 0)
        obox(b, f, -gw - 4, gw + 4, -6, gh, -8, 8, WHITE, W, top=False)
        F.hip(b, f, 2 * gw + 8, 16, gh, 34, GOLD, GC, over=1.5)
        door = [(-gw * 0.6, 0.8), (gw * 0.6, 0.8)] + F.arch_pts(-gw * 0.6, gw * 0.6, gh * 0.5, 0.72, 4)
        for s in (-1, 1):
            b.face([f(u, v, s * 8.2) for u, v in door], GOLD, GC, d=(0, 0, s))
            b.face([f(u * 0.06, 0.8 + (v - 0.8) * 0.98, s * 8.4) for u, v in door], PAINT, (0.3, 0.2, 0.06), d=(0, 0, s))
            bell_tower(b, s * (gw + 4 + tr_ * 0.9), zc, 0, tr_ * 0.9, th, cap="gold")
    # the road to Ezellohar from the western gate, and the way through the midst of the city
    way = (0.99, 0.94, 0.8)
    ribbon(b, [(0, 44), (0, RW - 8)], 22, gy, WHITE, way, step=24)
    ribbon(b, [(0, RW + 8), (0, R - 2)], 22, gy, WHITE, mul(way, 0.96), step=14)
    ribbon(b, [(0, -44), (0, -RW + 8)], 16, gy, WHITE, way, step=24)
    ribbon(b, [(0, -RW - 8), (0, -R + 2)], 16, gy, WHITE, mul(way, 0.96), step=14)
    for rr, wd in ((152, 12), (268, 10)):                                 # ring streets
        pts = [F.P(math.tau * k / 56, rr) for k in range(57)]
        ribbon(b, pts, wd, gy, WHITE, way)
    # --- the midst: the highest bell-tower on a stepped round, the bell of the Valar
    y0 = top(0, 0)
    revolve(b, 0, y0 - 4, 0, [(44, 0), (44, 5.5), (36, 5.5), (36, 7.5), (28, 7.5), (28, 9.5), (0, 9.5)], 20, WHITE, PG)
    bell_tower(b, 0, 0, y0 + 5.5, 13.5, 72, cap="silver", tiers=2)
    for k in range(4):
        a = math.tau * (k + 0.5) / 4
        bell_tower(b, 31 * math.cos(a), 31 * math.sin(a), y0 + 3.5, 4.8, 30, cap="gold")
    # --- the lawns of never-fading green (Valaquenta: Nessa dances in Valimar), a ring of them, with trees
    blossom = [(0.98, 0.96, 0.9), (0.98, 0.85, 0.4), (0.95, 0.74, 0.8)]
    for s in range(6):
        ac = math.tau * (s + 0.5) / 6
        na = 7
        for i in range(na):
            for (ra, rb) in ((80, 110), (110, 140)):
                q = []
                for th, rr in ((ac - 0.42 + 0.84 * i / na, ra), (ac - 0.42 + 0.84 * (i + 1) / na, ra),
                               (ac - 0.42 + 0.84 * (i + 1) / na, rb), (ac - 0.42 + 0.84 * i / na, rb)):
                    px, pz = F.P(th, rr)
                    q.append((px, top(px, pz) + 0.7, pz))
                b.face(q, GRASSP, mul((0.86, 1.0, 0.62), 0.94 + 0.06 * ((i + s) % 2)), d=(0, 1, 0))
        for _ in range(5):
            px, pz = F.P(ac + rng.uniform(-0.36, 0.36), rng.uniform(88, 132))
            tree(b, px, top(px, pz), pz, rng.uniform(16, 22), rng.uniform(6.5, 8.5),
                 rng.choice(OAKS + OAKS + blossom))
    # --- the fourteen halls in a ring, seven on either hand of the way: round halls and long halls by turns, silver
    # domes on all; a bell-tower beside each
    for k in range(14):
        a = math.tau * (k + 0.5) / 14
        x, z = F.P(a, 216)
        yh = top(x, z)
        if k % 2 == 0:
            valar_rotunda(b, x, z, yh, 26 + 2 * (k % 4 == 0), 21, n=14)
        else:
            valar_hall(b, Frame(x, yh, z, a + math.pi), 38, 58, 17)
        tx, tz = F.P(a + math.tau / 28, 232)
        bell_tower(b, tx, tz, top(tx, tz), 6.0, 44 + 14 * ((k * 3) % 4) / 3, cap="silver" if k % 2 else "gold",
                   yaw=a + math.tau / 28)
    # --- the outer quarter: houses with roofs of gold and of silver, more bell-towers; bell-towers on the wall
    roofs = [SILVER, mul(SILVER, 0.92), mul(SILVER, 1.06)]
    for rr, cnt in ((302, 58), (343, 66)):
        for k in range(cnt):
            a = math.tau * (k + 0.5) / cnt
            if min(abs(math.sin(a)) * rr, 1e9) < 26 or rng.random() < 0.1:
                continue                                                  # the way through the city
            x, z = F.P(a, rr + rng.uniform(-4, 4))
            gold = rng.random() < 0.3
            house2(b, Frame(x, top(x, z) - 0.4, z, a + math.pi + rng.uniform(-0.08, 0.08)), rng.uniform(15, 21),
                   rng.uniform(13, 17), rng.uniform(9, 14), 36, WHITE, GOLD if gold else PAINT, W,
                   GC if gold else rng.choice(roofs), hipped=True)
    for k in range(12):
        a = math.tau * (k + 0.5) / 12 + 0.09
        x, z = F.P(a, 322)
        bell_tower(b, x, z, top(x, z), 5.2, 34 + 8 * (k % 3), cap="gold" if k % 2 else "silver", yaw=a)
    for k in range(10):
        a = math.tau * (k + 0.5) / 10
        x, z = F.P(a, RW)
        bell_tower(b, x, z, 0, 6.6, 27, cap="silver", yaw=a)
    # trees outside the wall, by the road
    for _ in range(26):
        a, rr = rng.uniform(0, math.tau), rng.uniform(RW + 12, R - 10)
        x, z = F.P(a, rr)
        if abs(x) < 26:
            continue
        tree(b, x, gy(x, z), z, rng.uniform(15, 21), rng.uniform(6, 8), rng.choice(OAKS))
    return b, (2 * R, 2 * R), 150


# ============================================================ the Máhanaxar
# The thrones by their places round the ring (0 at the front's right hand, going round by the right; 6 and 7 at the
# back): spouses side by side, Lords and Queens by turns. The inlaid panels' colours follow the Valaquenta where it
# gives one (Manwë's blue, Yavanna's green, Estë's and Nienna's grey, Tulkas's gold); the rest are ours.
THRONES = [("Tulkas", (0.95, 0.62, 0.12)), ("Nessa", (0.8, 0.56, 0.32)), ("Irmo", (0.46, 0.4, 0.72)),
           ("Estë", (0.6, 0.62, 0.64)), ("Aulë", (0.62, 0.2, 0.06)), ("Yavanna", (0.45, 0.74, 0.3)),
           ("Manwë", (0.1, 0.26, 0.8)), ("Varda", (0.96, 0.97, 1.0)), ("Ulmo", (0.05, 0.36, 0.42)),
           ("Nienna", (0.36, 0.38, 0.44)), ("Námo", (0.1, 0.07, 0.17)), ("Vairë", (0.42, 0.14, 0.4)),
           ("Oromë", (0.3, 0.2, 0.1)), ("Vána", (0.96, 0.66, 0.7))]


def throne(b, f, panel, lord, tall=1.0):
    """One of the thrones of the Valar: a stepped dais, a great seat between high arms, a tall back rising to a point,
    its face inlaid; a finial of gold (the Lords) or silver (the Queens)."""
    obox(b, f, -13, 13, -6, 2.8, -11.5, 14.5, WHITE, mul(PG, 0.96))
    obox(b, f, -11, 11, 2.8, 5.4, -10.5, 10.5, WHITE, W)
    obox(b, f, -7, 7, 5.4, 12.6, -6.5, 6.5, WHITE, mul(W, 1.02))
    for s in (-1, 1):
        obox(b, f, min(s * 7, s * 10.5), max(s * 7, s * 10.5), 5.4, 18.0, -6.5, 5.5, WHITE, W)
    H = 37.0 * tall
    obox(b, f, -10.5, 10.5, 5.4, H, -10.5, -6.5, WHITE, W, top=False)
    ap = H + 10
    for w, s in ((-6.5, 1), (-10.5, -1)):
        b.face([f(-10.5, H, w), f(10.5, H, w), f(0, ap, w)], WHITE, W, d=f.Z * s)
    for s in (-1, 1):
        b.face([f(s * 10.5, H, -10.5), f(s * 10.5, H, -6.5), f(0, ap, -6.5), f(0, ap, -10.5)], WHITE, mul(W, 1.04),
               away=f(0, H - 4, -8.5))
    b.face([f(-6.6, 14.0, -6.3), f(6.6, 14.0, -6.3), f(6.6, H - 1.5, -6.3), f(0, H + 5.0, -6.3), f(-6.6, H - 1.5, -6.3)],
           PAINT, panel, d=f.Z)
    b.face([f(-5.6, 12.0, -10.7), f(5.6, 12.0, -10.7), f(5.6, H - 2.5, -10.7), f(0, H + 3.2, -10.7), f(-5.6, H - 2.5, -10.7)],
           PAINT, mul(panel, 0.92), d=-f.Z)
    p = f(0, ap + 2.6, -8.5)
    gem(b, (p.x, p.y, p.z), 3.0, 6.0, 3.4, GOLD if lord else PAINT, GC if lord else (0.9, 0.93, 0.98), n=6)


def mahanaxar():
    """Silm 'Of the Beginning of Days': the Máhanaxar, the Ring of Doom, near to the golden gates of Valmar: the
    thrones of the Valar set in a circle, where they sit in council and in judgement. Fourteen great thrones (seven
    Lords, seven Queens; Valaquenta) in a ring on a paved round, facing inward, far larger than life; those of Manwë
    and Varda, the King and Queen, the highest, at the back; the ring open at the front (+Z), toward the gates. A star
    of fourteen rays inlaid in the floor. Original design."""
    b = B(4130)
    R = 124.0

    def gfn(x, z):
        return 0.6 * fbm(x, z, 40, 2, 1.0) - 0.4

    def paint(x, z, y, n):
        return GRASSP, mul((0.74, 0.86, 0.56), 0.92 + 0.1 * fbm(x, z, 30, 3, 4.0))
    radial(b, 0, 0, R, 5, 36, gfn, paint)
    # the paved round: two broad steps, rings of white and pale gold stone, bands of gold
    n = 56
    revolve(b, 0, -6, 0, [(106, 0), (106, 7.0), (101, 7.0), (101, 8.4), (66, 8.4)], n, WHITE, W, shade=0.06)
    revolve(b, 0, 2.4, 0, [(66, 0), (63, 0)], n, GOLD, GC, shade=0.06)
    revolve(b, 0, 2.4, 0, [(63, 0), (33, 0)], n, WHITE, PG, shade=0.06)
    revolve(b, 0, 2.4, 0, [(33, 0), (30, 0)], n, GOLD, GC, shade=0.06)
    revolve(b, 0, 2.4, 0, [(30, 0), (0, 0)], n, WHITE, W, shade=0.06)
    for k in range(14):                                                    # the star: a ray toward each throne
        a = math.tau * (k + 0.5) / 14
        p0, p1 = F.P(a - 0.13, 8), F.P(a + 0.13, 8)
        p2 = F.P(a, 29)
        b.face([(p0[0], 2.55, p0[1]), (p1[0], 2.55, p1[1]), (p2[0], 2.55, p2[1])], GOLD, GC, d=(0, 1, 0))
    prism(b, circle(0, 0, 8, 14), 2.0, 2.9, PAINT, (0.16, 0.17, 0.2))     # the place of doom, where the judged stand
    for k, (name, panel) in enumerate(THRONES):
        a = math.tau * (k + 0.5) / 14
        x, z = F.P(a, 82)
        throne(b, Frame(x, 2.4, z, a + math.pi), panel, lord=k % 2 == 0, tall=1.32 if k in (6, 7) else 1.0)
    return b, (2 * R, 2 * R), 62


# ============================================================ Ilmarin
def eagle(b, x, y, z, yaw, span, bank=0.0, vee=0.22, col=(0.16, 0.1, 0.05)):
    """A great eagle of Manwë on the wing: faceted, its wings spread in a shallow vee."""
    f0 = Frame(x, y, z, yaw)
    s = span / 2
    cb, sb = math.cos(bank), math.sin(bank)

    def f(u, v, w):
        return f0((u * cb - v * sb) * s, (u * sb + v * cb) * s, w * s)
    bole(b, f(0, 0, -0.3), f(0, 0.01, 0.08), 0.045 * s, 0.1 * s, PAINT, col, n=6)
    bole(b, f(0, 0.01, 0.08), f(0, 0.03, 0.3), 0.1 * s, 0.05 * s, PAINT, mul(col, 1.1), n=6)
    ico(b, tuple(f(0, 0.04, 0.34)), 0.062 * s, PAINT, (0.78, 0.66, 0.4), jitter=0.05)          # the golden head
    bole(b, f(0, 0.035, 0.38), f(0, 0.0, 0.47), 0.028 * s, 0.004 * s, PAINT, (0.9, 0.62, 0.1), n=4)
    for sx in (-1, 1):
        r1, r2 = f(sx * 0.07, 0.03, 0.2), f(sx * 0.07, 0.02, -0.16)
        e1, e2 = f(sx * 0.5, 0.03 + vee * 0.5, 0.27), f(sx * 0.5, 0.02 + vee * 0.45, -0.2)
        t1, t2 = f(sx * 1.0, 0.03 + vee, 0.06), f(sx * 0.9, 0.02 + vee * 0.9, -0.24)
        up = (-sx * sb, cb, 0)
        for q, c in (([r1, e1, e2, r2], mul(col, 1.15)), ([e1, t1, t2, e2], mul(col, 0.85))):
            b.face(q, PAINT, c, d=(0, 1, 0))
            b.face(q[::-1], PAINT, mul(c, 0.7), d=(0, -1, 0))
        for k in range(3):                                                # the long feathers at the wing's end
            a0 = _lerp(tuple(t1), tuple(t2), k / 3)
            a1 = _lerp(tuple(t1), tuple(t2), (k + 0.8) / 3)
            tip = f(sx * (1.16 - 0.07 * k), 0.03 + vee * 1.12, 0.0 - 0.14 * k)
            b.face([a0, a1, tuple(tip)], PAINT, mul(col, 0.7), d=(0, 1, 0))
            b.face([a1, a0, tuple(tip)], PAINT, mul(col, 0.55), d=(0, -1, 0))
    tail = [f(-0.05, 0, -0.26), f(0.05, 0, -0.26), f(0.17, 0.0, -0.56), f(-0.17, 0.0, -0.56)]
    b.face(tail, PAINT, mul(col, 0.9), d=(0, 1, 0))
    b.face(tail[::-1], PAINT, mul(col, 0.6), d=(0, -1, 0))


def eagle_perched(b, x, y, z, yaw, K=2.0, col=(0.16, 0.1, 0.05)):
    """A great eagle at rest (as on the Eagles' Eyrie, make_map_free): body, golden head and beak, folded wings, tail."""
    f0 = Frame(x, y, z, yaw)

    def f(u, v, w):
        return tuple(f0(u * K, v * K, w * K))
    ico(b, f(0, 9, 0), 7 * K, PAINT, col, squash=(0.9, 1.25, 1.0))
    ico(b, f(0, 18.5, 3), 3.6 * K, PAINT, (0.78, 0.66, 0.4), squash=(1, 1, 1.1))
    bole(b, f(0, 18.5, 5.5), f(0, 16.5, 10.5), 1.3 * K, 0.2 * K, PAINT, (0.9, 0.62, 0.1), n=4)
    for sx in (-1, 1):
        ico(b, f(sx * 5.5, 9, -2), 5 * K, PAINT, mul(col, 0.8), squash=(0.5, 1.3, 1.1))
    bole(b, f(0, 5, -4), f(0, 0.5, -15), 3.2 * K, 1.4 * K, PAINT, mul(col, 0.75), n=4)


BLUE = (0.3, 0.46, 1.0)            # Manwë's blue (Valaquenta), on slate: never flat paint, which the map takes for water


def ilmarin():
    """Silm 'Valaquenta', 'Of the Beginning of Days': Ilmarin, the mansions of Manwë and Varda upon the pinnacle of
    Taniquetil (Oiolossë), highest of the mountains of the earth, above the everlasting snow; domed halls, whence they
    look out across the earth; spirits in the shape of hawks and eagles fly ever to and from his halls; his raiment is
    blue. The summit itself: a snowy crown of rock (its base reaching far down, to cap a peak), and on it halls of pale
    gold stone under domes of blue and of gold, great eagles coming and going. Original design."""
    b = B(4140)
    rng = b.rng
    R, TOP = 130.0, 36.0

    def crag(x, z):
        r = math.hypot(x, z)
        a = math.atan2(z, x)
        d = r / (1 + 0.09 * math.sin(5 * a + 0.6) + 0.05 * math.sin(9 * a + 2.1))
        y = TOP - (TOP + 90) * smooth(50, 127, d) ** 0.85
        y += 8 * smooth(31, 25, d)                                         # the upper court
        y += 11 * fbm(x, z, 26, 3, 5.0) * smooth(52, 80, d) * smooth(129, 112, d)
        return y + (-90 - y) * smooth(R - 14, R - 2, r)                    # the base: 90 m down, all round

    def paint(x, z, y, n):
        if n.y > 0.58 + 0.14 * fbm(x, z, 18, 2, 9.0):
            return PAINT, mul((0.97, 0.98, 1.0), 0.94 + 0.06 * fbm(x, z, 12, 2, 3.0))     # the everlasting snow
        return ROCK, mul((0.9, 0.92, 0.98), 0.62 + 0.4 * n.y)
    rings = [0, 12, 24, 31, 40, 50, 58, 67, 76, 86, 96, 106, 118, R]
    radial(b, 0, 0, R, 0, 44, crag, paint, skirt=-92.0, rings=rings)
    yc = TOP + 8 + LIFT
    wall = (0.98, 0.9, 0.7)
    prism(b, circle(0, 0, 26.5, 20), yc - 5, yc + 0.5, PAINT, (0.93, 0.9, 0.82))            # the court's paving
    # the great hall of Manwë and Varda: a drum of pale gold stone, a colonnade, a great blue dome, a golden lantern
    valar_rotunda(b, 0, -2, yc + 0.5, 17.5, 25, dome_mat=SLATE, dome_col=BLUE, n=16, wall_mat=PAINT, wall_col=wall,
                        rise=1.05)
    yd, rd = yc + 0.5 + 25 + 2.2, 17.5 * 0.98
    revolve(b, 0, yd, -2, [(17.6, 0), (17.9, 1.6), (17.0, 2.6)], 16, GOLD, GC)                 # a band of gold under the dome
    for k in range(8):                                                     # ribs of gold over it
        a = math.tau * k / 8
        pts = [(rd * 1.02 * math.cos(t) * math.cos(a), yd + rd * 1.05 * 1.02 * math.sin(t), -2 + rd * 1.02 * math.cos(t) * math.sin(a))
               for t in (math.pi / 2 * j / 4 for j in range(5))]
        for p0, p1 in zip(pts[:-1], pts[1:]):
            beam(b, p0, p1, 0.55, GOLD, GC)
    yl = yd + rd * 1.05
    cyl(b, 0, -2, 3.4, yl - 1.5, yl + 6.5, 8, PAINT, wall, top=False)                           # the lantern
    dome(b, 0, yl + 6.5, -2, 3.9, GOLD, GC, n=8, rise=1.2)
    cone(b, 0, -2, 0.9, yl + 10.5, yl + 24, 5, GOLD, GC)
    # lesser domed halls on the shelf about it, blue and gold by turns
    for k in range(5):
        a = math.tau * (k + 0.5) / 5
        x, z = F.P(a, 39.5)
        yb = min(crag(x, z), TOP) + LIFT
        blue = k % 2 == 0
        cyl(b, x, z, 8.6, yb - 8, yb + 13, 10, PAINT, wall, top=False)
        revolve(b, x, yb + 13, z, [(8.6, 0), (9.4, 0.8), (9.4, 1.8), (8.4, 1.8)], 10, PAINT, mul(wall, 1.03))
        dome(b, x, yb + 14.8, z, 8.4, SLATE if blue else GOLD, BLUE if blue else GC, n=10, rise=1.05)
        cone(b, x, z, 0.9, yb + 14.8 + 8.2, yb + 14.8 + 14.5, 5, GOLD, GC)
    # the stair from the court to the shelf, at the front
    for k in range(7):
        obox(b, Frame(0, 0, 25 + 2.1 * k, 0), -9, 9, yc - 12, yc + 0.4 - 1.2 * k, -1.2, 1.2, PAINT, (0.93, 0.9, 0.82))
    # horns of rock about the summit's rim, snow on their heads
    for k in range(7):
        a = math.tau * (k + 0.5) / 7 + rng.uniform(-0.2, 0.2)
        if abs(math.atan2(math.sin(a), math.cos(a))) < 0.5:
            continue                                                       # (the front, before the stair, is open)
        x, z = F.P(a, rng.uniform(56, 66))
        yb, hh, rr = crag(x, z), rng.uniform(16, 30), rng.uniform(8, 11)
        mass(b, (x, yb + hh * 0.3, z), rr, lambda n, p: (PAINT, (0.97, 0.98, 1.0)) if n.y > 0.5 else
             (ROCK, mul((0.9, 0.92, 0.98), 0.66 + 0.34 * abs(n.x + n.y))), squash=(1, hh / rr * 0.8, 1), sub=0, jitter=0.25)
    # the great eagles of Manwë: one alighted on a horn of rock by the stair, two on the wing about the summit
    ex, ez = F.P(0.62, 53.0)
    ey = crag(ex, ez)
    mass(b, (ex, ey + 3, ez), 9.5, lambda n, p: (PAINT, (0.97, 0.98, 1.0)) if n.y > 0.75 else
         (ROCK, mul((0.9, 0.92, 0.98), 0.66 + 0.34 * abs(n.x + n.y))), squash=(1, 1.1, 1), sub=0, jitter=0.2)
    eagle_perched(b, ex, ey + 12.5, ez, 0.5, K=0.82)
    eagle(b, 70, 100, 22, 2.5, 48, bank=0.3)
    eagle(b, -68, 70, 44, -0.9, 38, bank=-0.25)
    return b, (2 * R, 2 * R), 135


# ============================================================ the mansions of Aulë
COPPER = (0.8, 0.5, 0.33)
GLOW = (1.0, 0.42, 0.06)
IRON = (0.07, 0.07, 0.08)


def chimney(b, x, z, y0, r, h, col=(0.8, 0.74, 0.62)):
    """A tall forge chimney of stone: tapering, banded, a dark rim, the fire's glow in its throat."""
    r1 = r * 0.62
    frustum(b, circle(x, z, r, 8), circle(x, z, r1, 8), y0 - 6, y0 + h, WHITE, col, top=False)
    revolve(b, x, y0 + h * 0.5, z, [(r * 0.81 + 0.1, 0), (r * 0.81 + 0.9, 0.5), (r * 0.81 + 0.9, 2.0), (r * 0.8, 2.4)], 8, WHITE,
            mul(col, 0.9))
    revolve(b, x, y0 + h, z, [(r1, 0), (r1 * 1.28, 1.2), (r1 * 1.28, 3.6), (r1 * 0.8, 3.6), (r1 * 0.8, 1.6)], 8, WHITE,
            mul(col, 0.5))
    b.face([(px, y0 + h + 1.6, pz) for px, pz in circle(x, z, r1 * 0.8, 8)], PAINT, GLOW, d=(0, 1, 0))


def aule():
    """Silm 'Of the Beginning of Days', 'Of Eldamar', Valaquenta: the mansions of Aulë the Smith in the midst of
    Valinor, lord of the substances of which Arda is made, master of all crafts; the Noldor were often his guests and
    learned of him. A walled court of pale gold stone: the great forge with its roof of copper, its row of glowing
    forge-mouths and tall chimneys; workshops; Aulë's own domed hall; in the court the great anvil and hammer, wrought
    rings of gold, ingots and heaps of gems. Original design."""
    b = B(4150)
    rng = b.rng
    E = 210.0

    def raw(x, z):
        return 5 * smooth(40, -200, z) + 1.5 * fbm(x, z, 60, 3, 2.0)
    ground = faded(raw, -E, E, -E, E, 30)
    X0, X1, Z0, Z1 = -150.0, 150.0, -150.0, 122.0

    def paint(x, z, y, n):
        v = 0.92 + 0.1 * fbm(x, z, 30, 3, 4.0)
        if X0 < x < X1 and Z0 < z < Z1:
            return WHITE, mul((0.9, 0.86, 0.76), v)                         # the paved court
        return GRASSP, mul((0.74, 0.86, 0.56), v)
    field(b, -E, E, -E, E, 28, 28, ground, paint)

    def top(x, z):
        return ground(x, z) + LIFT
    # the court's wall, a gate of wrought gold in the front between two pylons
    F.path_wall(b, [(-13, Z1), (X0, Z1), (X0, Z0), (X1, Z0), (X1, Z1), (13, Z1)], lambda x, z: ground(x, z), 8, 3.4, WHITE, PG)
    for s in (-1, 1):
        obox(b, Frame(s * 17, 0, Z1, 0), -5, 5, -6, 21, -5, 5, WHITE, PG)
        revolve(b, s * 17, 21, Z1, [(4.4, 0), (0, 7)], 4, GOLD, GC, phase=math.pi / 4)
    arc = [(12 * math.cos(math.pi * k / 8), 9 + 12 * math.sin(math.pi * k / 8)) for k in range(9)]
    for (u0, v0), (u1, v1) in zip(arc[:-1], arc[1:]):
        beam(b, (u0, v0, Z1), (u1, v1, Z1), 0.8, GOLD, GC)
    for k in range(1, 8, 2):
        u, v = arc[k]
        beam(b, (u * 0.25, 9.0 if k in (1, 7) else 12.0, Z1), (u, v, Z1), 0.5, GOLD, GC)
    ribbon(b, [(0, Z1 - 4), (0, E - 2)], 16, ground, WHITE, (0.96, 0.9, 0.76), step=14)
    # --- the great forge, across the back of the court: stone walls, a roof of copper, glowing forge-mouths, chimneys
    stone = (0.74, 0.68, 0.58)
    fz = -104.0
    fg = Frame(0, top(0, fz), fz, 0)
    obox(b, fg, -84, 84, -6, 27, -26, 26, WHITE, stone, top=False)
    F.hip(b, fg, 168, 52, 27, 33, GOLD, COPPER, over=2.0)
    for k in range(7):                                                      # the forge-mouths
        u = -66 + 22 * k
        pts = [(u - 6.5, 0.6), (u + 6.5, 0.6)] + F.arch_pts(u - 6.5, u + 6.5, 9.5, 0.6, 4)
        b.face([fg(p, q, 26.25) for p, q in pts], PAINT, GLOW if k % 2 == 0 else (0.03, 0.025, 0.02), d=(0, 0, 1))
        obox(b, fg, u + 9.2, u + 12.8, -6, 27.5, 26, 28.4, WHITE, mul(stone, 0.94))            # buttresses between
    obox(b, fg, -78.8, -75.2, -6, 27.5, 26, 28.4, WHITE, mul(stone, 0.94))
    for k, (u, h) in enumerate(((-66, 96), (-22, 118), (22, 108), (66, 92))):
        p = fg(u, 0, -19)
        chimney(b, p.x, p.z, p.y, 9.5, h)
    # --- the workshops, down the west side: three long sheds, copper roofs, a lesser chimney to each
    for k in range(3):
        z = -40 + 52 * k
        f = Frame(-112, top(-112, z), z, math.pi / 2)
        F.gable(b, f, 34, 56, 13, 34, WHITE, GOLD, stone, mul(COPPER, 0.94 + 0.05 * k), over=1.2)
        chimney(b, -138, z - 14, top(-138, z - 14), 5.2, 46 + 7 * k)
        b.face([f(p, q, 28.25) for p, q in [(-6, 0.6), (6, 0.6)] + F.arch_pts(-6, 6, 7, 0.6, 3)], PAINT,
               GLOW if k == 1 else (0.03, 0.025, 0.02), d=(1, 0, 0))
    # --- Aulë's hall, east: pale gold stone, a dome of gold, a wing either side
    hx, hz = 102.0, -8.0
    hy = top(hx, hz)
    valar_rotunda(b, hx, hz, hy, 24, 22, dome_mat=GOLD, dome_col=GC, n=14, wall_col=PG)
    for s in (-1, 1):
        f = Frame(hx, hy, hz + s * 44, 0)
        obox(b, f, -17, 17, -6, 14, -15, 15, WHITE, PG, top=False)
        F.hip(b, f, 34, 30, 14, 32, GOLD, COPPER, over=1.2)
    # --- the court: the great anvil on its block, the hammer laid on it
    ay = top(0, 12)
    A = Frame(0, ay, 12, 0)
    obox(b, A, -24, 24, -6, 5, -15, 15, WHITE, PG)
    obox(b, A, -20, 20, 5, 9, -11, 11, WHITE, mul(stone, 0.9))
    obox(b, A, -12, 12, 9, 14, -7.5, 7.5, PAINT, IRON)
    obox(b, A, -7, 7, 14, 21, -4.6, 4.6, PAINT, IRON)
    obox(b, A, -15, 15, 21, 28.5, -6.6, 6.6, PAINT, IRON, top=False)
    b.face([A(-15, 28.5, -6.6), A(15, 28.5, -6.6), A(15, 28.5, 6.6), A(-15, 28.5, 6.6)], PAINT, (0.42, 0.43, 0.46), d=(0, 1, 0))
    obox(b, A, -21, -15, 23.5, 28.5, -6.6, 6.6, PAINT, IRON)                                     # the heel
    bole(b, A(15, 25.2, 0), A(31, 27.4, 0), 4.6, 0.7, PAINT, mul(IRON, 1.4), n=6)                  # the horn
    beam(b, A(-4, 29.6, -13), A(2, 29.6, 9), 0.9, PAINT, (0.3, 0.2, 0.1))                          # the hammer
    hd = Frame(*A(2.6, 28.6, 11.2), 0.27)
    obox(b, hd, -5, 5, 0, 4.6, -2.6, 2.6, GOLD, GC)
    # wrought works: great rings of gold on a stand, ingots of gold and silver, heaps of gems on stone tables
    rx, rz = 44.0, 64.0
    ry = top(rx, rz)
    cyl(b, rx, rz, 7, ry - 6, ry + 4, 8, WHITE, PG)
    for yaw, rr in ((0.4, 13.0), (0.4 + math.pi / 2, 11.0)):
        ring = [(rx + rr * math.cos(math.tau * k / 12) * math.cos(yaw), ry + 5 + rr + rr * math.sin(math.tau * k / 12),
                 rz + rr * math.cos(math.tau * k / 12) * math.sin(yaw)) for k in range(12)]
        for k in range(12):
            beam(b, ring[k], ring[(k + 1) % 12], 0.9, GOLD, GC)
    for (ix, iz, gold) in ((-44, 70, True), (-56, 58, False), (-34, 56, True)):
        iy = top(ix, iz)
        for lv in range(3):
            for j in range(3 - lv):
                obox(b, Frame(ix + (j - (2 - lv) / 2) * 5.2, iy + lv * 2.4, iz, 0.2), -2.3, 2.3, -1 if lv == 0 else 0, 2.4,
                     -5, 5, GOLD if gold else PAINT, GC if gold else SILVER)
    jewels = [(0.9, 0.08, 0.1), (0.1, 0.5, 0.95), (0.1, 0.8, 0.3), (0.98, 0.98, 1.0), (0.7, 0.2, 0.9), (1.0, 0.7, 0.1)]
    for (tx, tz) in ((52, 22), (-48, 16)):
        ty = top(tx, tz)
        cyl(b, tx, tz, 8, ty - 6, ty + 3.2, 8, WHITE, PG)
        for _ in range(12):
            a, d = rng.uniform(0, math.tau), rng.uniform(0, 5.6)
            gem(b, (tx + d * math.cos(a), ty + 4.6 + (5.6 - d) * 0.5, tz + d * math.sin(a)), rng.uniform(1.3, 2.1), 2.4,
                1.4, PAINT, rng.choice(jewels), n=4, phase=rng.uniform(0, 1))
    for _ in range(34):                                                     # trees about the walls
        x, z = rng.uniform(-E + 14, E - 14), rng.uniform(-E + 14, E - 14)
        if X0 - 14 < x < X1 + 14 and Z0 - 14 < z < Z1 + 14 or abs(x) < 16:
            continue
        tree(b, x, ground(x, z), z, rng.uniform(15, 21), rng.uniform(6, 8), rng.choice(OAKS))
    return b, (2 * E, 2 * E), 130


# ============================================================ the isle in Lórellin
WILLOW = [(0.34, 0.385, 0.26), (0.38, 0.42, 0.3), (0.31, 0.35, 0.25)]      # grey-green (their red keeps leaf() off)
SILVERLEAF = [(0.62, 0.68, 0.66), (0.7, 0.75, 0.74), (0.56, 0.63, 0.6)]
LAKE = (0.16, 0.34, 0.42)          # flat, in paint: the map takes it for water, and hides it where its own lake lies


def willow(b, x, y, z, h, r, rng, col):
    """A weeping willow: a leaning grey trunk, a low crown, and long fronds hanging from it all round toward the
    water."""
    lx, lz = rng.uniform(-0.1, 0.1) * h, rng.uniform(-0.1, 0.1) * h
    bole(b, (x, y - 3, z), (x + lx, y + h * 0.74, z + lz), r * 0.15, r * 0.08, PAINT, (0.34, 0.31, 0.27), n=5)
    cx, cz = x + lx, z + lz
    ico(b, (cx, y + h * 0.8, cz), r * 0.78, PAINT, mul(col, 1.1), squash=(1, 0.5, 1), sub=1, jitter=0.14)
    n = 9
    for k in range(n):
        a = math.tau * k / n + rng.uniform(-0.15, 0.15)
        d = r * rng.uniform(0.66, 0.84)
        L = h * rng.uniform(0.52, 0.72)
        px, pz = cx + d * math.cos(a), cz + d * math.sin(a)
        gem(b, (px, y + h * 0.78 - L * 0.42, pz), r * rng.uniform(0.2, 0.27), L * 0.46, L * 0.58, PAINT,
            mul(col, rng.uniform(0.84, 1.04)), n=5, phase=a)


def fountain(b, x, z, y, r):
    """A fountain: a round basin of white stone, the water in it, a jet rising and falling."""
    revolve(b, x, y - 4, z, [(r + 1.6, 0), (r + 1.6, 6.4), (r, 6.4), (r, 5.4)], 12, WHITE, W)
    b.face([(px, y + 1.5, pz) for px, pz in circle(x, z, r, 12)], PAINT, LAKE, d=(0, 1, 0))
    cyl(b, x, z, r * 0.2, y + 1.5, y + 4.5, 6, WHITE, W)
    revolve(b, x, y + 4.5, z, [(r * 0.5, 0), (r * 0.34, r * 0.5), (r * 0.12, r * 1.3), (0, r * 1.9)], 6, PAINT,
            (0.9, 0.95, 1.0), shade=0.06)


def lorellin():
    """Silm 'Valaquenta': the isle in the tree-shadowed lake of Lórellin, in the gardens of Lórien (Irmo), fairest of
    all places in the world: there Estë the gentle, healer of hurts and weariness, whose raiment is grey and whose gift
    is rest, sleeps by day; from the fountains of Irmo and Estë all who dwell in Valinor draw refreshment. A low green
    isle (the map draws the lake): grey-green willows trailing in the water all round its shore, silver-leaved trees
    within, an open pavilion of rest with Estë's grey couch under a silver dome, fountains, reeds at the water's edge.
    Original design."""
    b = B(4160)
    rng = b.rng
    R = 130.0

    def shore(a):
        return 103 * (1 + 0.07 * math.sin(3 * a + 0.5) + 0.045 * math.sin(5 * a + 2.0))

    def isle(x, z):
        r = math.hypot(x, z)
        s = shore(math.atan2(z, x))
        y = 1.6 + 6.5 * (1 - smooth(0.1, 0.95, r / s)) + 0.9 * fbm(x, z, 30, 3, 2.0) * smooth(1.0, 0.7, r / s)
        return y - (y + 30 - LIFT) * smooth(s * 0.9, min(s * 1.2, R - 1), r)

    def paint(x, z, y, n):
        v = 0.9 + 0.12 * fbm(x, z, 26, 3, 4.0)
        if y < 0.3:
            return PAINT, mul((0.1, 0.13, 0.11), v)                         # the lake's bed
        if y < 2.0:
            return PAINT, mul((0.5, 0.5, 0.3), v)                           # the wet margin, rushes
        return GRASSP, mul((0.72, 0.9, 0.62), v)
    rings = [0, 16, 32, 48, 62, 74, 84, 92, 98, 104, 110, 116, 122, R]
    radial(b, 0, 0, R, 0, 48, isle, paint, skirt=-32.0, rings=rings)
    # shallow water about the shore, out to the piece's rim
    na = 48
    for k in range(na):
        a0, a1 = math.tau * k / na, math.tau * (k + 1) / na
        q = [(shore(a0) * 0.86 * math.cos(a0), 0.25, shore(a0) * 0.86 * math.sin(a0)),
             (shore(a1) * 0.86 * math.cos(a1), 0.25, shore(a1) * 0.86 * math.sin(a1)),
             (R * math.cos(a1), 0.25, R * math.sin(a1)), (R * math.cos(a0), 0.25, R * math.sin(a0))]
        b.face(q, PAINT, mul(LAKE, 0.96 + 0.06 * (k % 2)), d=(0, 1, 0))
    # reeds standing in the shallows
    for _ in range(46):
        a = rng.uniform(0, math.tau)
        r = shore(a) * rng.uniform(0.93, 1.03)
        x, z = r * math.cos(a), r * math.sin(a)
        for j in range(3):
            cone(b, x + rng.uniform(-2.5, 2.5), z + rng.uniform(-2.5, 2.5), rng.uniform(0.7, 1.1), -1, rng.uniform(5, 9), 3,
                 PAINT, mul((0.5, 0.48, 0.22), rng.uniform(0.85, 1.1)))
    # willows all round the shore, leaning over the water; silver-leaved trees within
    for k in range(11):
        a = math.tau * (k + 0.5) / 11 + rng.uniform(-0.12, 0.12)
        if abs(math.atan2(math.sin(a - math.pi / 2), math.cos(a - math.pi / 2))) < 0.22:
            continue                                                       # the landing, at the front
        r = shore(a) * 0.8
        x, z = r * math.cos(a), r * math.sin(a)
        willow(b, x, isle(x, z), z, rng.uniform(30, 40), rng.uniform(15, 19), rng, rng.choice(WILLOW))
    for _ in range(27):
        a, r = rng.uniform(0, math.tau), rng.uniform(34, 66)
        x, z = r * math.cos(a), r * math.sin(a)
        if (abs(x) < 14 and z > 0) or min(math.hypot(x + 34, z - 34), math.hypot(x - 34, z - 34)) < 20:
            continue                                                       # (the path, and the fountains)
        tree(b, x, isle(x, z), z, rng.uniform(20, 28), rng.uniform(6.5, 9), rng.choice(SILVERLEAF),
             trunk_col=(0.6, 0.6, 0.58), kind=rng.choice(("round", "tall")))
    # the pavilion of rest: a stepped round of white stone, slender columns, a silver dome; Estë's couch within
    y0 = isle(0, 0) + LIFT
    revolve(b, 0, y0 - 5, 0, [(21, 0), (21, 6.2), (18, 6.2), (18, 7.4), (0, 7.4)], 16, WHITE, W)
    yp = y0 + 2.4
    for k in range(10):
        a = math.tau * (k + 0.5) / 10
        cyl(b, 15 * math.cos(a), 15 * math.sin(a), 0.85, yp, yp + 15, 6, WHITE, W, top=False)
    revolve(b, 0, yp + 15, 0, [(0, 0), (17, 0), (17, 2.0), (15.5, 2.0)], 20, WHITE, mul(W, 1.03))
    dome(b, 0, yp + 17, 0, 15.5, PAINT, SILVER, n=20, rise=0.72)
    cone(b, 0, 0, 1.1, yp + 17 + 15.5 * 0.72 - 0.8, yp + 17 + 15.5 * 0.72 + 6, 5, PAINT, (1.0, 0.8, 0.25))
    obox(b, Frame(0, yp, 0, 0.0), -6.5, 6.5, 0, 2.6, -3.2, 3.2, WHITE, W)                     # the couch
    obox(b, Frame(0, yp, 0, 0.0), -6.0, 5.0, 2.6, 3.7, -2.8, 2.8, PAINT, (0.52, 0.53, 0.56))  # its grey coverlet
    obox(b, Frame(5.6, yp, 0, 0.0), -1.2, 1.2, 2.6, 4.4, -2.4, 2.4, PAINT, (0.86, 0.86, 0.88))
    # fountains before it, and a path of white stones down to the landing at the front
    fountain(b, -34, 34, isle(-34, 34), 9.0)
    fountain(b, 34, 34, isle(34, 34), 9.0)
    for k in range(9):
        z = 26 + 8.6 * k
        x = 2.5 * math.sin(k * 1.3)
        prism(b, circle(x, z, 3.2, 7, phase=k), isle(x, z) - 2, isle(x, z) + LIFT + 0.5, WHITE, W)
    obox(b, Frame(0, 0, shore(math.pi / 2) * 0.93, 0), -7, 7, -6, 2.0, -5, 8, WHITE, W)       # the landing
    return b, (2 * R, 2 * R), 45


# ============================================================ the Halls of Mandos
def bblock(b, x0, x1, z0, z1, y0, y1, batter, col, roof=None, mat=STONE):
    """A great block with battered (inward-leaning) walls and a flat roof."""
    p0 = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
    p1 = [(x0 + batter, z0 + batter), (x1 - batter, z0 + batter), (x1 - batter, z1 - batter), (x0 + batter, z1 - batter)]
    frustum(b, p0, p1, y0, y1, mat, col, top=True, top_col=roof if roof is not None else mul(col, 0.8))


def rib(b, u, zb, zt, y0, y1, w, wt, proj, col):
    """A leaning rib (buttress) on a wall that faces +Z: zb, zt the wall's face at its foot and head."""
    q = [(u - w, y0, zb + proj), (u + w, y0, zb + proj), (u + wt, y1, zt + proj * 0.4), (u - wt, y1, zt + proj * 0.4)]
    b.face(q, STONE, col, d=(0, 0, 1))
    for s in (-1, 1):
        b.face([(u + s * w, y0, zb + proj), (u + s * w, y0, zb - 1), (u + s * wt, y1, zt - 1), (u + s * wt, y1, zt + proj * 0.4)],
               STONE, mul(col, 0.8 if s < 0 else 0.92), d=(s, 0, 0))
    b.face([q[3], q[2], (u + wt, y1, zt - 1), (u - wt, y1, zt - 1)], STONE, mul(col, 1.08), d=(0, 1, 0))


def mandos():
    """Silm 'Valaquenta', 'Of the Beginning of Days': the Halls of Mandos, the dwelling of Námo, Keeper of the Houses of
    the Dead, westward in Valinor upon the borders of the world, on the shore of the Outer Sea; his halls ever widen as
    the ages pass, and Vairë's webs clothe them. Vast, dark and grave: long, low, windowless halls of grey stone with
    leaning walls, tier behind tier into a bare hill; one great black doorway in a tall front (+Z), a wide stair, a way
    between standing stones; at the sides lower, newer halls, one still rising from its footings. Original design."""
    b = B(4170)
    rng = b.rng
    E = 260.0

    def raw(x, z):
        h = 60 * smooth(50, -150, z) * smooth(-258, -170, z) ** 0.8 * (1 - smooth(110, 250, abs(x)))
        return h + 6 * fbm(x, z, 46, 3, 3.0) * smooth(40, -60, z) * smooth(-258, -200, z) + 1.2 * fbm(x, z, 30, 2, 1.0)
    ground = faded(raw, -E, E, -E, E, 46)

    def paint(x, z, y, n):
        v = 0.9 + 0.12 * fbm(x, z, 30, 3, 4.0)
        if n.y < 0.8:
            return ROCK, mul((0.52, 0.52, 0.56), (0.6 + 0.4 * n.y) * v)
        return GRASSP, mul((0.5, 0.56, 0.47), v)
    field(b, -E, E, -E, E, 40, 40, ground, paint, jitter=0.15)
    G = (0.5, 0.5, 0.55)                                                     # the halls' grey
    RF = (0.33, 0.33, 0.37)
    # Vairë's storied webs (Valaquenta: the halls are clothed with them): deep, muted dyes, a pale woven band and sign
    WEBS = [(0.42, 0.1, 0.08), (0.12, 0.2, 0.42), (0.56, 0.4, 0.12), (0.16, 0.3, 0.18), (0.3, 0.14, 0.34)]
    PALE = (0.86, 0.8, 0.62)

    def web(x0, x1, ytop, ybot, zface, col, k):
        """A long woven web hung down a leaning front: zface(v) is the wall's face at height v. A fringed, pointed foot,
        a pale band near its head and a pale lozenge in its midst."""
        xm = (x0 + x1) / 2

        def P(u, v, lift=0.45):
            return (u, v, zface(v) + lift)
        tip = ybot - (x1 - x0) * 0.35
        b.face([P(x0, ybot), P(xm, tip), P(x1, ybot), P(x1, ytop), P(x0, ytop)], PAINT, col, d=(0, 0, 1))
        bh = (ytop - ybot) * 0.07
        yb = ytop - (ytop - ybot) * 0.16
        b.face([P(x0, yb - bh, 0.6), P(x1, yb - bh, 0.6), P(x1, yb, 0.6), P(x0, yb, 0.6)], PAINT, PALE, d=(0, 0, 1))
        yc, rr = ybot + (ytop - ybot) * 0.42, (x1 - x0) * 0.22
        b.face([P(xm, yc - rr * 1.5, 0.6), P(xm + rr, yc, 0.6), P(xm, yc + rr * 1.5, 0.6), P(xm - rr, yc, 0.6)], PAINT,
               mul(PALE, 0.9 if k % 2 else 1.0), d=(0, 0, 1))
        beam(b, P(x0 - 1.2, ytop + 0.6, 1.2), P(x1 + 1.2, ytop + 0.6, 1.2), 0.7, PAINT, (0.24, 0.17, 0.1))   # the pole

    tiers = [(-176, 176, 6, 72, 24), (-128, 128, -54, 24, 41), (-86, 86, -116, -40, 57), (-46, 46, -172, -104, 72)]
    for i, (x0, x1, z0, z1, yt) in enumerate(tiers):
        gc = mul(G, 1.0 - 0.05 * i)
        bblock(b, x0, x1, z0, z1, -8, yt, 5.0, gc, roof=mul(RF, 1.0 - 0.04 * i))
        for fr in (0.36, 0.7):                                             # courses of darker stone along the walls
            yc = -8 + (yt + 8) * fr
            ins = 5.0 * fr - 0.5
            bblock(b, x0 + ins, x1 - ins, z0 + ins, z1 - ins, yc, yc + 1.5, 0.0, mul(gc, 0.74), roof=mul(gc, 0.74))
        # the cornice: a deep lip flaring out under the roof's edge, a pale coping on it, a low attic behind
        bblock(b, x0 + 5.2, x1 - 5.2, z0 + 5.2, z1 - 5.2, yt - 3.2, yt + 0.4, -2.6, mul(G, 1.22), roof=mul(G, 1.25))
        bblock(b, x0 + 2.8, x1 - 2.8, z0 + 2.8, z1 - 2.8, yt + 0.4, yt + 1.8, 0.0, mul(G, 1.32), roof=mul(RF, 1.0 - 0.04 * i))
        F.hip(b, Frame((x0 + x1) / 2, 0, (z0 + z1) / 2, 0), x1 - x0 - 8, z1 - z0 - 8, yt + 1.8, 13, STONE,
              mul(RF, 1.12 - 0.04 * i), over=0.0)                          # a low roof of stone slabs
        n = int((x1 - x0 - 30) / 30)
        us = [x0 + 15 + (x1 - x0 - 30) * k / n for k in range(n + 1)]
        for u in us:                                                        # great ribs down the long front: no window between
            if i == 0 and abs(u) < 46:
                continue
            rib(b, u, z1, z1 - 5.0 * (yt + 6.5) / (yt + 8), -8, yt - 1.5, 4.2, 3.0, 5.0, mul(G, 0.86 - 0.04 * i))
        # Vairë's webs hung between the ribs: on every bay of the lowest halls, every other bay above
        for k, (ua, ub) in enumerate(zip(us[:-1], us[1:])):
            if (i == 0 and min(abs(ua), abs(ub)) < 46) or (i > 0 and k % 2):
                continue
            mx, half = (ua + ub) / 2, min(9.5, (ub - ua) / 2 - 6.5)
            zface = (lambda v, z1=z1, yt=yt: z1 - 5.0 * (v + 8) / (yt + 8))
            web(mx - half, mx + half, yt - 5.0, yt * 0.18 if i == 0 else tiers[i - 1][4] + 4.0, zface,
                WEBS[(k + 2 * i) % len(WEBS)], k)
    # the front: a tall pylon, and in it the one doorway, black
    bblock(b, -40, 40, 56, 92, -8, 56, 6.0, mul(G, 1.06), roof=RF)
    F.hip(b, Frame(0, 0, 74, 0), 64, 28, 57.8, 16, STONE, mul(RF, 1.15), over=0.0)
    zf = 92.0

    def front(u, v):                                                         # on the pylon's leaning face
        return (u, v, zf - 6.0 * (v + 8) / 64 + 0.25)
    b.face([front(-12, 0.5), front(12, 0.5), front(9.5, 40), front(-9.5, 40)], PAINT, (0.012, 0.012, 0.016), d=(0, 0, 1))
    for s in (-1, 1):                                                        # the door's jambs and lintel
        q = [(s * 12, -8, zf + 3.4), (s * 17.5, -8, zf + 3.4), (s * 14.8, 40, zf - 1.6), (s * 9.5, 40, zf - 1.6)]
        b.face(q, STONE, mul(G, 1.3), d=(0, 0, 1))
        for t, (ua, ub) in ((-1, (12, 9.5)), (1, (17.5, 14.8))):
            b.face([(s * ua, -8, zf + 3.4), (s * ua, -8, zf - 2), (s * ub, 40, zf - 6), (s * ub, 40, zf - 1.6)], STONE,
                   mul(G, 0.95), d=(s * t, 0, 0))
    obox(b, Frame(0, 0, zf - 4.4, 0), -18.5, 18.5, 40, 47, -2.5, 3.4, STONE, mul(G, 1.3))
    bblock(b, -40 + 6.1, 40 - 6.1, 56 + 6.1, 92 - 6.1, 52.4, 56.4, -2.8, mul(G, 1.24), roof=mul(G, 1.28))   # its cornice
    bblock(b, -36.5, 36.5, 59.5, 88.5, 56.4, 57.8, 0.0, mul(G, 1.32), roof=mul(G, 1.3))
    for s in (-1, 1):                                                        # two great webs either side of the door
        web(s * 30 - 6.0, s * 30 + 6.0, 50.0, 6.0, lambda v: front(0, v)[2] - 0.25, WEBS[0] if s < 0 else WEBS[1], 1)
    for k in range(6):                                                       # the stair
        obox(b, Frame(0, 0, zf + 5 + 5 * k, 0), -22 - 2 * k, 22 + 2 * k, -8, 7.2 - 1.2 * k, -2.5, 2.5, STONE, mul(G, 1.2))
    ribbon(b, [(0, zf + 30), (0, E - 2)], 30, ground, PAINT, (0.27, 0.27, 0.3), step=14)   # the way to the door
    for k in range(5):                                                       # standing stones along the way
        z = 140 + 24 * k
        for s in (-1, 1):
            p0 = circle(s * 27, z, 4.4, 4, phase=math.pi / 4)
            p1 = circle(s * 27, z, 2.8, 4, phase=math.pi / 4)
            frustum(b, p0, p1, ground(s * 27, z) - 6, ground(s * 27, z) + 22, STONE, mul(G, 1.2), top=True)
    # the halls ever widening: a lower, newer hall at either side, the western one still rising from its footings
    bblock(b, 176, 238, 0, 56, -8, 15, 4.0, mul(G, 1.04), roof=RF)
    bblock(b, 180.2, 233.8, 4.2, 51.8, 12.6, 15.6, -2.2, mul(G, 1.22), roof=mul(G, 1.25))
    F.hip(b, Frame(207, 0, 28, 0), 54, 48, 15.6, 13, STONE, mul(RF, 1.14), over=0.0)
    web(196, 212, 11.5, 1.5, lambda v: 56 - 4.0 * (v + 8) / 23, WEBS[4], 0)
    bblock(b, -238, -176, 0, 56, -8, 5.5, 2.0, mul(G, 1.1), roof=mul(G, 0.9))
    for (x0, x1, z0, z1, h) in ((-236, -214, 2, 54, 12), (-214, -178, 2, 14, 9), (-190, -178, 14, 54, 6.5)):
        bblock(b, x0, x1, z0, z1, 5.5, 5.5 + h, 1.0, mul(G, 1.08), roof=mul(G, 0.95))
    # scaffolding of poles about the rising walls, and a crane over them, a block of stone hanging from it
    wood = (0.36, 0.26, 0.15)
    for (x0, x1, z0, z1, h) in ((-240, -210, -2, 58, 26), (-216, -176, -2, 18, 22)):
        xs = [x0 + (x1 - x0) * t / 3 for t in range(4)]
        zs = [z0 + (z1 - z0) * t / 3 for t in range(4)]
        ring = [(x, z0) for x in xs] + [(x1, z) for z in zs[1:]] + [(x, z1) for x in xs[::-1][1:]] + [(x0, z) for z in zs[::-1][1:-1]]
        for (x, z) in ring:
            beam(b, (x, 4, z), (x, 5.5 + h, z), 0.55, PAINT, wood)
        for lv in (h * 0.45, h * 0.9):
            for p0, p1 in zip(ring, ring[1:] + ring[:1]):
                beam(b, (p0[0], 5.5 + lv, p0[1]), (p1[0], 5.5 + lv, p1[1]), 0.45, PAINT, wood)
    cx, cz = -196.0, 36.0
    beam(b, (cx, 4, cz), (cx, 52, cz), 1.0, PAINT, wood)                       # the crane's mast, its jib, the stays
    beam(b, (cx + 6, 44, cz - 3), (cx - 34, 56, cz + 12), 0.75, PAINT, wood)
    beam(b, (cx, 52, cz), (cx - 34, 56, cz + 12), 0.35, PAINT, wood)
    beam(b, (cx - 30, 55, cz + 10.5), (cx - 30, 30, cz + 10.5), 0.2, PAINT, (0.2, 0.18, 0.16))
    obox(b, Frame(cx - 30, 25, cz + 10.5, 0.3), -4, 4, 0, 5, -2.6, 2.6, STONE, mul(G, 1.12))
    for _ in range(9):                                                       # cut blocks waiting beside it
        x, z = rng.uniform(-244, -180), rng.uniform(64, 100)
        obox(b, Frame(x, ground(x, z), z, rng.uniform(0, 1.5)), -5, 5, -2, rng.uniform(4, 7), -3.4, 3.4, STONE, mul(G, 1.12))
    # dark yews standing about the approach
    for (x, z) in ((-70, 120), (70, 120), (-110, 150), (110, 150), (-60, 190), (60, 190), (-150, 110), (150, 110),
                   (-200, 160), (200, 150), (-120, 215), (125, 220)):
        tree(b, x, ground(x, z), z, rng.uniform(30, 40), rng.uniform(8, 10), rng.choice([(0.2, 0.32, 0.2), (0.18, 0.29, 0.19)]),
             trunk_col=(0.16, 0.13, 0.11), kind="cone")
    return b, (2 * E, 2 * E), 90


# ============================================================ the catalog
SBD = "Silm 'Of the Beginning of Days'"
SDV = "Silm 'Of the Darkening of Valinor'"
VAL = "Silm 'Valaquenta'"
CATALOG = [
    *aman_trees.CATALOG,
    ("valmar", valmar, "valar", "city", "place/valmar",
     f"{SBD}; {SDV}; {VAL}: Valmar (Valimar) of many bells, the city of the Valar in the midst of the plain of Valinor: "
     "golden gates, silver domes seen shining from afar, many bell-towers, the lawns of never-fading green where Nessa "
     "dances; the great western gate (front) whence the road goes to Ezellohar. The fourteen domed halls are our count "
     "(as many as the Valar): the text names no hall. Original design."),
    ("mahanaxar", mahanaxar, "valar", "landmark", "place/mahanaxar",
     f"{SBD}; {VAL}: the Máhanaxar, the Ring of Doom near the golden gates of Valmar: the thrones of the Valar set in a "
     "circle, where they sit in council and judgement. Fourteen great thrones, seven Lords and seven Queens, on a paved "
     "round; Manwë's and Varda's the highest. The panels' colours follow the Valaquenta where it gives one (Manwë's "
     "blue, Yavanna's green, the grey of Estë and Nienna, Tulkas's gold); the rest, and the order, are ours. Original "
     "design."),
    ("ilmarin", ilmarin, "valar", "dwelling", "place/ilmarin",
     f"{VAL}; {SBD}: Ilmarin, the mansions of Manwë and Varda upon the pinnacle of Taniquetil (Oiolossë), highest of "
     "mountains, above the everlasting snow: domed halls of blue and gold, the great eagles that fly to "
     "and from his halls. A summit piece: its rock base reaches 90 m down to cap the peak. Original design."),
    ("mansions-of-aule", aule, "valar", "dwelling", "place/mansions-of-aule",
     f"{SBD}; {VAL}; Silm 'Of Eldamar': the mansions of Aulë the Smith in the midst of Valinor, master of all crafts, "
     "whose guests the Noldor often were: the great forge with its copper roof, glowing forge-mouths and tall chimneys, "
     "workshops, his domed hall; in the court the anvil and hammer, wrought rings of gold, ingots and gems. Original "
     "design."),
    ("lorellin", lorellin, "valar", "landmark", "place/lorellin",
     f"{VAL}: the isle in the tree-shadowed lake Lórellin in the gardens of Lórien, where Estë the gentle, grey-clad "
     "giver of rest, sleeps by day: a low green isle (the map draws the lake), grey-green willows round its shore, "
     "silver-leaved trees, an open pavilion of rest with her couch, the fountains of Irmo and Estë. Its base reaches "
     "30 m down into the water. Original design."),
    ("halls-of-mandos", mandos, "valar", "dwelling", "place/halls-of-mandos",
     f"{VAL}; {SBD}: the Halls of Mandos (Námo), westward in Valinor on the shore of the Outer Sea, ever widening as "
     "the ages pass: long, low, windowless halls of grey stone stepping back into a hill under low stone roofs, one great "
     "black doorway (front); Vairë's storied webs hung down their fronts (Valaquenta: the halls are clothed with "
     "them); newer halls at the sides, one still in scaffolding. Original design."),
]


if __name__ == "__main__":
    F.CATALOG = CATALOG
    F.main()
