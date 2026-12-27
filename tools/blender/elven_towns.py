"""The Eldar's towns, filled in: the Grey Havens, Caras Galadhon, and the common elven town and haven. They use the elven
halls and towers of make_map_free.py (Elf) with the cities' yard (city_kit.py) for streets, plots, fountains and beds.
Designs from the text only (each function names its chapters)."""
import math

import city_kit as C
import make_map_free as F
from ao_bake import PANE
from city_kit import Plots, obox
from make_map_free import (B, Elf, Frame, GRASSP, GREENS, LIFT, P, PAINT, WHITE, bastion, beam, chaikin, circle, cyl, elf_arcade, elf_hall,  # noqa: F401
                           elf_house, elf_pavilion, elf_rotunda, elf_stair, elf_terrace, elf_tower, elf_tree, fbm, ico, mul, prism, quay, radial, revolve,
                           ribbon, ring_wall, rounded_front, seg_dist, site, smooth, swan_ship, tree)

SEA = dict(wall_col=(0.95, 0.92, 0.86), roof_col=(0.2, 0.29, 0.285), terrace_col=(0.8, 0.77, 0.71))
PATH = (0.93, 0.88, 0.78)
BLOOMS = [(0.85, 0.72, 0.2), (0.72, 0.3, 0.42), (0.86, 0.84, 0.8), (0.5, 0.36, 0.6), (0.78, 0.42, 0.24)]


def elf_build(b, f, W, D, H, K):
    """One dwelling in an elven street: a turreted house, a gabled hall, now and then a round one."""
    rng, r = b.rng, b.rng.random()
    if r < 0.6:
        elf_house(b, f, W, D, H, K, turret=rng.choice((-1, 1, 0)), balcony=rng.random() < 0.6, base=-4)
    elif r < 0.88:
        elf_hall(b, f, W * 0.92, D, H * 0.95, K, rise=W * 0.95, base=-4)
    else:
        p = f(0, 0, 0)
        elf_rotunda(b, p.x, p.z, p.y, min(W, D) * 0.38, H * 0.9, K, n=8, base=-4)


def bed(b, x, y, z, yaw, W, D, col=None):
    """A flower bed in a low white kerb."""
    f = Frame(x, y, z, yaw)
    obox(b, f, -W / 2, W / 2, -0.4, 0.7, -D / 2, D / 2, WHITE, PATH)
    b.face([f(-W / 2 + 0.6, 0.95, -D / 2 + 0.6), f(W / 2 - 0.6, 0.95, -D / 2 + 0.6), f(W / 2 - 0.6, 0.95, D / 2 - 0.6), f(-W / 2 + 0.6, 0.95, D / 2 - 0.6)], PAINT,
           col or b.rng.choice(BLOOMS), d=(0, 1, 0))


def lamp(b, x, y, z, h=5.0, col=PANE):
    """A lamp on a slender post, lit at dusk."""
    obox(b, Frame(x, y, z, 0), -0.18, 0.18, 0, h, -0.18, 0.18, WHITE, (0.9, 0.9, 0.88), top=False)
    obox(b, Frame(x, y + h, z, 0.6), -0.6, 0.6, 0, 1.5, -0.6, 0.6, PAINT, col)


def lanes(b, K, plots, ways, y, ok, width=5.5, W=(10, 14), D=(13, 19), H=(9, 13), gap=(3, 9), miss=0.08, col=PATH, build=elf_build):
    for pts in ways:
        C.pave(b, pts, width, y, col, WHITE, 0.35, step=9)
    for pts in ways:
        C.street(b, pts, K, plots, y, width=width, W=W, D=D, H=H, ok=ok, gap=gap, miss=miss, paving=None, build=build)


def gardens(b, plots, n, pick, y, ok=None, scale=0.8, beds=0.25, kinds=("tall", "round")):
    """Trees and flower beds where there is room; `pick()` gives a point to try."""
    rng, k = b.rng, 0
    for _ in range(n * 12):
        if k >= n:
            break
        x, z = pick()
        if ok is not None and not ok(x, z):
            continue
        if rng.random() < beds:
            if plots.take(x, z, 7, 5, 0):
                bed(b, x, y(x, z), z, rng.choice((0, math.pi / 2)), rng.uniform(4, 7), rng.uniform(3, 4.5))
                k += 1
        elif plots.take(x, z, 7 * scale + 2, 7 * scale + 2, 0):
            elf_tree(b, x, y(x, z), z, rng, scale=scale, kind=rng.choice(kinds))
            k += 1


def town_elven():
    """A town of the Eldar: two round garden terraces, white halls and turreted houses along curving walks, a pillared
    round hall by its fountain at the crown and a tall slender tower above it."""
    b = B(810)
    rng = b.rng
    K = Elf(wall_col=(0.95, 0.92, 0.84), roof_col=(0.16, 0.3, 0.24), terrace_col=(0.82, 0.79, 0.71))
    F._ground_disc(b, 170, (0.95, 1.0, 0.85), mat=GRASSP, bumps=1.5)
    T1, T2, R1, R2 = 7.0, 15.0, 128, 62
    y = lambda x, z: T2 if math.hypot(x, z) < R2 else T1 if math.hypot(x, z) < R1 else 0.6       # noqa: E731
    for R, y0, y1 in ((R1, -3, T1), (R2, T1 - 1, T2)):
        n = 36
        for i in range(n):
            a0, a1 = math.tau * i / n, math.tau * (i + 1) / n
            p, q = P(a0, R), P(a1, R)
            b.face([(p[0], y0, p[1]), (q[0], y0, q[1]), (q[0], y1 + 1.2, q[1]), (p[0], y1 + 1.2, p[1])], WHITE, mul(K.terrace_col, 0.97 + 0.05 * (i % 2)), away=(0, y1, 0))
            pi, qi = P(a0, R - 1.2), P(a1, R - 1.2)
            b.face([(p[0], y1 + 1.2, p[1]), (q[0], y1 + 1.2, q[1]), (qi[0], y1 + 1.2, qi[1]), (pi[0], y1 + 1.2, pi[1])], WHITE, mul(K.wall_col, 1.03), d=(0, 1, 0))
            b.face([(pi[0], y1 + 1.2, pi[1]), (qi[0], y1 + 1.2, qi[1]), (qi[0], y1, qi[1]), (pi[0], y1, pi[1])], WHITE, K.wall_col, d=(-(pi[0] + qi[0]), 0, -(pi[1] + qi[1])))
            m = P((a0 + a1) / 2, R * math.cos(math.pi / n))
            if y1 - y0 > 6 and i % 3 == 1:
                fr = Frame(m[0], y0, m[1], (a0 + a1) / 2)
                C.pane(b, lambda s, v, o: fr(s, v, o), 0, (3.6 if R == R1 else 2.2), 2.4, 4.6, "arch", 0.25)
            ri = R2 if R == R1 else 26
            c0, c1 = P(a0, ri), P(a1, ri)
            pts = [(pi[0], y1, pi[1]), (qi[0], y1, qi[1])] + ([(c1[0], y1, c1[1]), (c0[0], y1, c0[1])] if ri else [(0, y1, 0)])
            b.face(pts, GRASSP, (0.9, 0.98, 0.78), d=(0, 1, 0))
    plots = Plots()
    for z0, yt, yb in ((R1, T1, 0.6), (R2, T2, T1)):                                # stairs up the axis
        k, yy = 0, yt
        while yy > yb + 0.2:
            yy -= 1.25
            obox(b, Frame(0, 0, z0 - 1.4 + k * 1.9, 0), -5, 5, yb - 4, max(yy, yb) + 0.05, 0, 1.9, WHITE, mul(K.terrace_col, 1.06 if k % 2 else 1.0))
            k += 1
        plots.add(0, z0 + 4, 14, 26, 0)
    plots.add(0, 0, 60, 76, 0)
    C.disc(b, 0, T2 + 0.35, 6, 27, PATH, 18, WHITE)
    C.pave(b, [(0, 60), (0, 30)], 8, y, PATH, WHITE)
    C.pave(b, [(0, 126), (0, 74)], 8, y, PATH, WHITE)
    C.pave(b, [(0, 168), (0, 138)], 8, y, PATH, WHITE)
    elf_rotunda(b, 0, -14, T2, 13, 15, K, n=12)
    C.fountain_(b, 0, T2 + 0.4, 18, 5, mat=WHITE)
    elf_tower(b, -30, -30, T2, 5.6, 58, K, spire=30)
    elf_hall(b, Frame(34, T2, -22, -0.5), 17, 32, 14, K, rise=19)
    plots.add(-30, -30, 14, 14, 0)
    plots.add(34, -22, 22, 36, -0.5)
    lanes(b, K, plots, [C.arc(0, 0, 95, 0.09, math.tau - 0.09, 14)], y, lambda x, z: R2 + 9 < math.hypot(x, z) < R1 - 8, gap=(4, 12), miss=0.12)
    for a in (1.1, 2.6, 3.9, 5.2):
        x, z = P(a, R1 - 11)
        if plots.take(x, z, 13, 13, 0):
            elf_pavilion(b, x, z, T1, 4.6, 6.5, K)
    for a in (0.9, 5.4):
        x, z = P(a, 146)
        elf_tower(b, x, z, 0, 4.2, 34, K, spire=18)
        plots.add(x, z, 14, 14, 0)
    gardens(b, plots, 46, lambda: P(rng.uniform(0, math.tau), rng.uniform(24, R1 - 6)), y, ok=lambda x, z: abs(math.hypot(x, z) - R2) > 5 and abs(x) > 8)
    gardens(b, plots, 34, lambda: P(rng.uniform(0, math.tau), rng.uniform(R1 + 7, 164)), y, ok=lambda x, z: abs(x) > 8, scale=1.0, beds=0)
    return b, (340, 340), 70


def haven_elven():
    """A lesser haven of the Eldar (Forlond, Harlond): a quay with a curving mole and a lighthouse, an arcaded pier and
    swan ships, a hall and houses about garden walks on a terrace above the quay, a tall tower and a pavilion."""
    b = B(809)
    rng = b.rng
    K = Elf(**SEA)
    Y = 3.0
    quay(b, [(150, 2), (40, 4), (-60, 4), (-150, 2)], 34, Y, K, steps=(1,))
    mole = chaikin([(-150, 2), (-160, 60), (-120, 112), (-60, 132)], 2)
    quay(b, mole[::-1], 9, Y + 0.6, K, parapet=1.4)
    bastion(b, *mole[-1], 8, Y + 0.6, K)
    elf_tower(b, *mole[-1], Y + 1.7, 3.8, 28, K, spire=15, base=-2)
    elf_arcade(b, Frame(-40, 0, 4, -math.pi / 2), 0, 70, 6, -4.2, 1.6, K, depth=6.5, f_arch=0.56)
    swan_ship(b, -18, 0, 50, 0.05, 50, K, sail=True)
    swan_ship(b, -82, 0, 60, -0.1, 34, K, sail=False)
    swan_ship(b, 70, 0, 40, 0.3, 38, K, sail=True)
    elf_arcade(b, Frame(-10, 0, -16, 0), -50, 50, 9, Y, 6.5, K, depth=2.6)
    front = rounded_front(lambda x: 30 + 2 * math.sin(x / 15), -110, 90, 170, p=5, lobes=((60, 11),))
    TY = 9.0
    elf_terrace(b, front, -110, 90, 170, TY, -6.0, K, (0.42, 0.6, 0.3), gaps=((-10, 5.0),), swap=True)
    k, y = 0, TY
    while y > Y + 0.2:
        y -= 1.25
        obox(b, Frame(-10, 0, -front(-10) + k * 1.9, 0), -4, 4, Y - 4, max(y, Y) + 0.05, 0, 1.9, K.wall, K.terrace_col)
        k += 1
    yt = lambda x, z: TY                                                      # noqa: E731
    plots = Plots()
    C.disc(b, -10, TY + 0.35, -58, 17, PATH, 16, WHITE)
    C.fountain_(b, -10, TY + 0.4, -58, 4.6, mat=WHITE)
    plots.add(-10, -56, 36, 40, 0)
    elf_hall(b, Frame(-10, TY, -104, 0), 24, 40, 16, K, rise=26)
    elf_arcade(b, Frame(-10, 0, -81, 0), -14, 14, 4, TY, 7.5, K, depth=2.4)
    plots.add(-10, -102, 30, 48, 0)
    elf_tower(b, 44, -128, TY, 5.4, 52, K, spire=27)
    plots.add(44, -128, 14, 14, 0)
    elf_pavilion(b, 60, -front(60) - 8, TY, 5.5, 7, K)
    plots.add(60, -front(60) - 8, 14, 14, 0)
    inside = lambda x, z: -102 < x < 82 and -164 < z < -front(max(-108, min(88, x))) - 9                   # noqa: E731
    lanes(b, K, plots, [[(-28, -58), (-100, -58)], [(8, -58), (80, -66)], [(-98, -112), (-34, -112)], [(14, -112), (82, -106)], [(-60, -60), (-60, -160)]], yt, inside, W=(9, 13), D=(12, 17), H=(8, 11),
          gap=(4, 10))
    gardens(b, plots, 34, lambda: (rng.uniform(-102, 82), rng.uniform(-162, -40)), yt, ok=inside, scale=0.7)
    for x, z, yaw in ((108, -40, -0.3), (132, -96, 0.2), (112, -150, 0.1), (-132, -60, 0.3), (-134, -120, 0.1), (-126, -172, -0.1)):
        elf_house(b, Frame(x, 0.5, z, yaw), rng.uniform(10, 13), rng.uniform(15, 19), rng.uniform(9, 11), K, turret=rng.choice((-1, 1)), base=-7)
        plots.add(x, z, 20, 24, yaw)
    gardens(b, plots, 34, lambda: (rng.uniform(-168, 168), rng.uniform(-198, -26)), lambda x, z: 0.0, ok=lambda x, z: not (-116 < x < 96 and z > -176), scale=1.0, beds=0)
    return b, (340, 340), 65


def grey_havens():
    """RotK VI-9 'The Grey Havens', App. A and B: Mithlond at the head of the Gulf of Lune, where Círdan the Shipwright dwelt
    and the white ships waited. The haven a broad basin held between a long curving mole and a shorter one from the headland,
    slender lighthouses at its mouth; a white quay with an arcade along the shore, arcaded piers, swan ships moored and one
    standing out to sea; on two terraces above the quay the halls of the Havens among garden walks, fountains and white
    houses, Círdan's hall at their head, tall towers, pavilions, houses on the slopes, a tower on the headland. Laid out on
    the atlas's own shore (tools/blender/sites/grey-havens.json)."""
    b = B(706)
    rng = b.rng
    K = Elf(**SEA)
    gh, sea = site("grey-havens")
    Y = 3.4                                                             # the quays' and moles' paving
    qf = chaikin([(-122, 2), (-96, 12), (-30, 14), (36, 15), (58, 22)], 2)
    quay(b, qf[::-1], 34, Y, K, steps=(3, 9))
    qh = chaikin([(54, 20), (72, 36), (100, 66), (132, 98), (160, 124)], 2)
    quay(b, qh[::-1], 9, Y, K, steps=(5,))
    m1 = chaikin([(-124, 4), (-140, 62), (-120, 124), (-72, 170), (-8, 196), (52, 204)], 3)
    quay(b, m1[::-1], 11, Y + 0.6, K, parapet=1.5)
    m2 = chaikin([(158, 124), (134, 152), (102, 178)], 2)
    quay(b, m2, 10, Y + 0.6, K, parapet=1.5)
    for (x, z), h in ((m1[-1], 36), (m2[-1], 30)):                      # lighthouses at the haven's mouth
        bastion(b, x, z, 9, Y + 0.6, K)
        elf_tower(b, x, z, Y + 1.7, 4.4, h, K, spire=18, base=-2)
    mx, mz = m1[len(m1) // 2]
    bastion(b, mx - 4, mz, 8, Y + 0.6, K)
    elf_pavilion(b, mx - 4, mz, Y + 1.7, 5, 6.5, K, plinth=1.0)
    for i in range(3, len(m1) - 3, 4):                                  # lamps along the mole
        lamp(b, *(m1[i][0] - 2, Y + 0.6, m1[i][1]), 4.5)
    for x, z1 in ((-58, 92), (10, 118)):
        elf_arcade(b, Frame(x, 0, 14, -math.pi / 2), 0, z1 - 14, max(3, int((z1 - 14) / 11)), -4.2, 1.6, K, depth=7.0, f_arch=0.56)
    swan_ship(b, 34, 0, 80, 0.0, 74, K, sail=True)                       # the ship that waits (RotK VI-9)
    swan_ship(b, -36, 0, 66, 0.08, 46, K, sail=False)
    swan_ship(b, -84, 0, 74, -0.1, 42, K, sail=False)
    swan_ship(b, -92, 0, 122, 0.7, 36, K, sail=False)
    swan_ship(b, 92, 0, 122, -0.5, 40, K, sail=True)
    swan_ship(b, 74, 0, 248, 0.12, 54, K, sail=True)                     # one standing out into the Gulf
    elf_arcade(b, Frame(-36, 0, -5, 0), -68, 68, 11, Y, 7.5, K, depth=3.0)
    lawn = (0.42, 0.6, 0.3)
    AX, T1, T2 = -36.0, 9.5, 18.0
    lower = rounded_front(lambda x: 22 + 3 * math.sin(x / 21), -118, 70, 150, p=5, lobes=((-96, 12), (48, 12)))
    upper = rounded_front(lambda x: 148 + 2 * math.sin(x / 17), -104, 86, 262, p=5)
    elf_terrace(b, lower, -118, 70, 150, T1, -6.0, K, lawn, gaps=((AX, 6.0),), swap=True, below=Y)
    elf_terrace(b, upper, -104, 86, 262, T2, 3.0, K, lawn, gaps=((AX, 6.0),), swap=True, below=T1)
    for zf, yt, yb in ((-lower(AX), T1, Y), (-upper(AX), T2, T1)):       # stairs up the axis
        k, y = 0, yt
        while y > yb + 0.2:
            y -= 1.25
            obox(b, Frame(AX, 0, zf + k * 1.9, 0), -5, 5, yb - 4, max(y, yb) + 0.05, 0, 1.9, K.wall, mul(K.terrace_col, 1.06 if k % 2 else 1.0))
            k += 1
    # ---- the lower court: a round hall between two towers, a fountain square before it, garden walks and houses
    p1, y1 = Plots(), (lambda x, z: T1)
    in1 = lambda x, z: -110 < x < 62 and -140 < z < -lower(max(-116, min(68, x))) - 8        # noqa: E731
    C.disc(b, AX, T1 + 0.35, -52, 17, PATH, 18, WHITE)
    C.pave(b, [(AX, -24), (AX, -78)], 8, y1, PATH, WHITE, 0.3)
    C.fountain_(b, AX, T1 + 0.4, -52, 5, mat=WHITE)
    p1.add(AX, -48, 36, 54, 0)
    elf_rotunda(b, AX, -96, T1, 11.5, 14, K, n=12)
    p1.add(AX, -96, 34, 34, 0)
    p1.add(AX, -134, 14, 30, 0)
    for s in (-1, 1):
        elf_tower(b, AX + s * 28, -98, T1, 3.8, 34, K, spire=18)
        p1.add(AX + s * 28, -98, 11, 11, 0)
    for xx in (-96, 48):
        elf_pavilion(b, xx, -lower(xx) - 8, T1, 6.0, 7.5, K)
        p1.add(xx, -lower(xx) - 8, 15, 15, 0)
    lanes(b, K, p1, [[(AX - 18, -54), (-112, -56)], [(AX + 18, -54), (66, -56)], [(-112, -112), (AX - 14, -118)], [(AX + 14, -118), (64, -110)], [(-86, -58), (-84, -112)], [(14, -56), (14, -114)]],
          y1, in1, W=(9, 13), D=(12, 17), H=(9, 12), gap=(3, 8))
    gardens(b, p1, 40, lambda: (rng.uniform(-112, 64), rng.uniform(-142, -28)), y1, ok=in1, scale=0.7)
    # ---- the upper court: Círdan's hall looking down the stair to the haven, the tall tower over all
    p2, y2 = Plots(), (lambda x, z: T2)
    in2 = lambda x, z: -96 < x < 78 and -254 < z < -upper(max(-102, min(84, x))) - 8         # noqa: E731
    C.pave(b, [(AX, -150), (AX, -176)], 9, y2, PATH, WHITE, 0.3)
    elf_hall(b, Frame(AX, T2, -210, 0), 31, 52, 21, K, rise=33)
    for s in (-1, 1):
        elf_tower(b, AX + s * 19, -186, T2, 3.2, 30, K, spire=15)
    elf_arcade(b, Frame(AX, 0, -179, 0), -14, 14, 4, T2, 9.5, K, depth=2.4)
    p2.add(AX, -206, 48, 72, 0)
    p2.add(AX, -160, 14, 30, 0)
    elf_tower(b, 56, -236, T2, 7.0, 74, K, n=10, spire=38)               # the tall tower over the Havens
    p2.add(56, -236, 18, 18, 0)
    lanes(b, K, p2, [[(AX - 8, -166), (-96, -170)], [(AX + 8, -166), (78, -170)], [(8, -168), (12, -250)], [(-82, -170), (-80, -250)]], y2, in2, W=(10, 14), D=(13, 19), H=(10, 13), gap=(3, 8))
    gardens(b, p2, 26, lambda: (rng.uniform(-98, 80), rng.uniform(-256, -154)), y2, ok=in2, scale=0.75)
    # ---- the slopes, the headland
    bastion(b, -130, -176, 8, gh(-130, -176) + 1.0, K)
    elf_tower(b, -130, -176, gh(-130, -176) + 2.1, 4.6, 44, K, spire=23, base=-4)
    hx, hz = 214, 172
    bastion(b, hx, hz, 11, gh(hx, hz) + 2.5, K)
    elf_tower(b, hx, hz, gh(hx, hz) + 3.6, 5.4, 48, K, spire=26)
    elf_pavilion(b, 182, 112, gh(182, 112) + 1.5, 5, 6.5, K)
    houses = [(-170, -96, 0.3), (-200, -150, 0.1), (-150, -228, -0.2), (-214, -214, 0.4), (-244, -110, 0.2), (-168, -44, 0.5), (-186, -262, 0.1),
              (100, -70, -0.3), (138, -120, -0.1), (104, -150, 0.2), (170, -60, -0.5), (150, -200, 0.1), (196, -136, -0.3), (120, -20, -0.5), (110, -240, 0.1), (164, 2, -0.6)]
    houses = [h for h in houses if gh(h[0], h[1]) > 0.8 and not sea(h[0], h[1])]
    for x, z, yaw in houses:
        elf_build(b, Frame(x, gh(x, z) + 1.0, z, yaw), rng.uniform(12, 15), rng.uniform(16, 22), rng.uniform(9.5, 12), K)
    keep = [(-130, -176, 9), (hx, hz, 14), (182, 112, 9)] + [(x, z, 14) for x, z, _ in houses]
    placed = 0
    for _ in range(2500):                                               # the green land of Lindon behind
        if placed >= 90:
            break
        x, z = rng.uniform(-290, 290), rng.uniform(-310, 160)
        if sea(x, z) or gh(x, z) < 0.5 and z > -40:
            continue
        if -122 < x < 90 and z > -270 or seg_dist(x, z, qf) < 40 or seg_dist(x, z, qh) < 16:
            continue
        if any(math.hypot(x - a, z - c) < r + 5 for a, c, r in keep):
            continue
        elf_tree(b, x, gh(x, z), z, rng, autumn=0.0)
        placed += 1
    return b, (520, 520), 90


# ------------------------------------------------------------ Caras Galadhon
GOLDS = [(0.86, 0.5, 0.05), (0.78, 0.42, 0.035), (0.95, 0.62, 0.09), (0.7, 0.45, 0.05), (0.88, 0.55, 0.06)]     # (linear: the map's own mallorns)
BARK = (0.5, 0.485, 0.44)
ELFW = (1.0, 0.98, 0.93)


def flet(b, x, y, z, r, rail=10, house=None, yaw=0.0):
    """A flet: a white platform round the bole with a rail, a talan's house on it (`house`: its radius), lamps."""
    prism(b, circle(x, z, r, 12), y - 1.0, y, WHITE, ELFW)
    for k in range(rail):
        a = math.tau * k / rail
        p, q = P(a, r - 0.5, x, z), P(a + math.tau / rail, r - 0.5, x, z)
        obox(b, Frame(p[0], y, p[1], a), -0.3, 0.3, 0, 2.4, -0.3, 0.3, WHITE, ELFW, top=False)
        beam(b, (p[0], y + 2.3, p[1]), (q[0], y + 2.3, q[1]), 0.22, WHITE, ELFW)
        if k % 3 == 0:
            obox(b, Frame(p[0], y + 2.4, p[1], a), -0.55, 0.55, 0, 1.4, -0.55, 0.55, PAINT, PANE)
    if house:
        hx, hz = P(yaw, r * 0.55, x, z)
        n = 8
        prism(b, circle(hx, hz, house, n), y, y + 6.0, WHITE, ELFW, top=False)
        for k in range(n):
            a = math.tau * (k + 0.5) / n
            fr = Frame(hx + house * math.cos(math.pi / n) * math.cos(a), y, hz + house * math.cos(math.pi / n) * math.sin(a), math.pi / 2 - a)
            C.pane(b, lambda s, v, o: fr(s, v, o), 0, 1.0, house * 0.42, 3.9, "arch", 0.2, PANE if k % 2 else C.GLASS)
        revolve(b, hx, y + 6.0, hz, [(house * 1.34, -0.3), (house * 0.95, house * 0.42), (house * 0.42, house * 0.86), (0, house * 1.7)], n, WHITE, (0.86, 0.9, 0.86))


def great_mallorn(b, x, y, z, h, great=False):
    """A mallorn of the city: a smooth silver-grey bole flaring at the root, boughs rising in tiers like a many-armed lamp,
    each tier a wheel of golden leaf with the sky between, white flets among the lower boughs and a stair winding up."""
    rng = b.rng
    tr = h * (0.05 if great else 0.042)
    revolve(b, x, y - 5, z, [(tr * 1.75, 0), (tr * 1.18, h * 0.05 + 5), (tr, h * 0.14 + 5), (tr * 0.8, h * 0.5 + 5), (tr * 0.42, h * 0.86 + 5), (0, h * 0.95 + 5)], 9, PAINT, BARK, shade=0.12)
    tiers = ((0.5, 0.235, 7), (0.635, 0.205, 6), (0.765, 0.155, 5), (0.875, 0.09, 4))
    for t, (fy, fr, n) in enumerate(tiers):
        a0 = rng.uniform(0, math.tau)
        for k in range(n):
            a = a0 + math.tau * k / n + rng.uniform(-0.14, 0.14)
            R = h * fr * rng.uniform(0.88, 1.1)
            px, pz = P(a, R, x, z)
            py = y + h * (fy + rng.uniform(-0.018, 0.018))
            q = P(a, tr * 0.6, x, z)
            beam(b, (q[0], y + h * (fy - 0.1), q[1]), (px, py - h * 0.012, pz), tr * (0.2 - 0.03 * t), PAINT, BARK)
            ico(b, (px, py + h * 0.012, pz), h * (0.098 - 0.012 * t) * rng.uniform(0.9, 1.12), PAINT, mul(rng.choice(GOLDS), 0.86 + 0.07 * t), squash=(1, 0.52, 1), jitter=0.16)
    ico(b, (x, y + h * 0.975, z), h * 0.075, PAINT, mul(GOLDS[2], 1.05), squash=(1, 0.9, 1), jitter=0.12)
    levels = (0.17, 0.28, 0.39) if great else rng.choice([(0.2, 0.34), (0.15, 0.27, 0.38), (0.24, 0.37)])
    for i, fl in enumerate(levels):
        r = tr + h * (0.075 - 0.01 * i) * (1.1 if great else 1.0)
        flet(b, x, y + h * fl, z, r, rail=12 if great else 9, house=(r - tr) * 0.42 if not (great and i == 2) else None, yaw=rng.uniform(0, math.tau))
    top, n = h * levels[0], int(h * levels[-1] / 3.4)
    for k in range(n):                                                      # the stair winds on from flet to flet
        a = k * 0.42
        w = tr * (1.55 - 0.5 * min(1, k * 3.4 / top)) + 1.4
        sx, sz = P(a, w, x, z)
        obox(b, Frame(sx, y + k * 3.4, sz, a), -2.0, 2.0, -0.2, 0.6, -1.5, 1.5, WHITE, ELFW)
    return tr, levels


def caras_galadhon():
    """FR II-7: beyond a deep fosse and a white bridge, a green wall encircling a green hill thronged with mallorn-trees
    taller than any in the land, standing like living towers; in their many-tiered branches countless lights, green, gold and
    silver; the gates where the ends of the wall overlap, hung with lamps; white paths and stairs, and flets on many
    levels, some to one side, some set about the bole; on the hill-top a lawn with a fountain falling into a silver basin, and on
    its south side the mightiest tree, a broad white ladder beside it, on its high flet the hall of Celeborn and Galadriel."""
    b = B(705)
    rng = b.rng
    RW, RF = 282, 302                                                        # the green wall, the fosse

    def hill(x, z):
        r = math.hypot(x, z)
        y = 52 * (1 - smooth(20, 268, r) ** 1.25)
        y += 12 * math.exp(-((r - RW) / 8) ** 2)                             # the green wall's bank
        y -= 11 * math.exp(-((r - RF) / 8) ** 2)                             # the fosse
        return y + 1.5 * fbm(x, z, 50) - 1

    def paint(x, z, y, nrm):
        r = math.hypot(x, z)
        if r < 34:
            return GRASSP, (1.05, 1.08, 0.9)                                  # the lawn
        if RF - 7 < r < RF + 7:
            return GRASSP, (0.6, 0.7, 0.55)
        v = 0.9 + 0.12 * fbm(x, z, 40)
        if fbm(x, z, 17, 2, 5.0) > 0.2:
            return GRASSP, (1.5, 1.2, 0.4)                                    # fallen gold, niphredil and elanor in the grass
        return GRASSP, (v * 0.95, v * 1.02, v * 0.85)
    radial(b, 0, 0, 330, 18, 56, hill, paint)
    wy = hill(0, RW) - 6
    ring_wall(b, 0, 0, RW, 0.16, math.tau - 0.02, wy, wy + 20, 10, GRASSP, (0.75, 0.88, 0.62), seg=16, inner_y0=wy + 8, inner_col=(0.66, 0.8, 0.56))
    ring_wall(b, 0, 0, RW + 16, -0.24, 0.1, wy - 2, wy + 20, 10, GRASSP, (0.75, 0.88, 0.62), seg=16, inner_y0=wy + 6, inner_col=(0.66, 0.8, 0.56))
    bx, bz = P(0.13, RF)
    bridge = Frame(bx, 0, bz, 0.13)
    by = hill(*P(0.13, RF - 22)) + 2.2
    for k in range(8):
        t0, t1 = k / 8, (k + 1) / 8
        beam(b, bridge(0, by + 3 * math.sin(math.pi * t0), -22 + 44 * t0), bridge(0, by + 3 * math.sin(math.pi * t1), -22 + 44 * t1), 3.4, WHITE, (0.97, 0.97, 0.94))
    for s in (-1, 1):                                                         # the gates' towers, tall and strong, hung with lamps
        for w in (-26, 24):
            p = bridge(s * 9, 0, w)
            gy = hill(p.x, p.z)
            prism(b, circle(p.x, p.z, 3.4, 8), gy - 4, gy + 26, WHITE, ELFW, top=False)
            revolve(b, p.x, gy + 26, p.z, [(4.6, -0.4), (3.2, 2.4), (1.4, 5.6), (0, 11)], 8, WHITE, (0.86, 0.9, 0.86))
            for a in range(4):
                fr = Frame(*P(a * math.pi / 2 + math.pi / 8, 3.2, p.x, p.z)[:1], gy + 20, P(a * math.pi / 2 + math.pi / 8, 3.2, p.x, p.z)[1], a * math.pi / 2 + math.pi / 8)
                C.pane(b, lambda q, v, o: fr(q, v, o), 0, 0, 1.5, 3.6, "arch", 0.3, PANE)
    way = [P(0.13, RF + 26), P(0.13, RF - 26), P(0.04, RW + 8), P(-0.1, RW), P(-0.16, RW - 14), P(-0.02, 230), P(0.25, 180), P(0.35, 130), P(0.18, 90), P(0.0, 52), P(0.0, 36)]
    ring_ = [P(a, 176) for a in [0.32 + (math.tau - 0.2) * i / 48 for i in range(49)]]
    ribbon(b, way, 7, hill, WHITE, (0.96, 0.93, 0.86), lift=0.4, step=6)
    ribbon(b, ring_, 5, hill, WHITE, (0.93, 0.9, 0.82), lift=0.4, step=9)
    wayd = [(ax + (ex - ax) * t / 6, az + (ez - az) * t / 6) for (ax, az), (ex, ez) in zip(way[:-1], way[1:]) for t in range(6)]
    for i, (x, z) in enumerate(wayd[8:]):
        if i % 4 == 0:
            for s in (-1, 1):
                lamp(b, x + s * 5.5, hill(x, z), z, 5.5)
    fy = hill(0, 0)
    C.disc(b, 0, fy + 1.6, -8, 13, (0.94, 0.92, 0.85), 18, WHITE)
    C.fountain_(b, 0, fy + 1.4, -8, 7.5, col=(0.92, 0.94, 0.96), mat=WHITE)
    trees = [(0.0, 66.0, 262.0)]
    for _ in range(2500):
        if len(trees) >= 21:
            break
        r, th = rng.uniform(60, 252), rng.uniform(-math.pi, math.pi)
        x, z = P(th, r)
        if min(math.hypot(x - px, z - pz) for px, pz in wayd) < 22 or abs(r - 176) < 13:
            continue
        if all(math.hypot(x - t[0], z - t[1]) > (92 if t[2] > 250 else 72) for t in trees):
            trees.append((x, z, rng.uniform(158, 212)))
    for i, (x, z, h) in enumerate(trees):
        tr, levels = great_mallorn(b, x, hill(x, z), z, h, great=i == 0)
        if i == 0:                                                            # the broad white ladder, the hall on the high flet
            y = hill(x, z)
            top = h * levels[0]
            for s in (-1, 1):
                beam(b, (x + s * 3.4, y, z - tr * 1.9 - 4), (x + s * 3.4, y + top, z - tr - 3), 0.7, WHITE, ELFW)
            for k in range(int(top / 3.4)):
                t = (k + 0.5) * 3.4 / top
                obox(b, Frame(x, y + top * t, z - (tr * 1.9 + 4) * (1 - t) - (tr + 3) * t, 0), -3.4, 3.4, -0.35, 0.35, -0.45, 0.45, WHITE, ELFW, top=False)
            hy = y + h * levels[2]
            K = Elf(wall_col=ELFW, roof_col=(0.5, 0.52, 0.42), terrace_col=ELFW)
            prism(b, circle(x, z, tr + 24, 16), hy - 1.2, hy + 0.1, WHITE, ELFW)
            for k in range(16):
                p = P(math.tau * k / 16, tr + 23, x, z)
                lamp(b, p[0], hy, p[1], 2.6)
            for s in (-1, 1):                                                 # its oval hall, the bole rising through it
                elf_hall(b, Frame(x + s * (tr + 9), hy, z, 0), 13, 30, 9, K, rise=11, base=-0.5)
    ok = lambda x, z: math.hypot(x, z) < 262                                  # noqa: E731
    for _ in range(60):                                                       # young mallorns and the lawn's flowers
        x, z = P(rng.uniform(0, math.tau), rng.uniform(40, 258))
        if ok(x, z) and min(math.hypot(x - px, z - pz) for px, pz in wayd) > 12 and all(math.hypot(x - t[0], z - t[1]) > 20 for t in trees) and abs(math.hypot(x, z) - 176) > 8:
            tree(b, x, hill(x, z), z, rng.uniform(18, 30), rng.uniform(6, 8.5), rng.choice(GOLDS), trunk_col=BARK, kind="tall")
    b.ao = {"reach": 26, "strength": 0.7}
    return b, (660, 660), 210
