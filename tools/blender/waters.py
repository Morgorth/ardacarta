"""Places by the great rivers: Rauros with Tol Brandir and the two hills, the Carrock, the Ford of Bruinen, and the Cross-roads of Ithilien. Listed in make_map_free.py
(which imports this module lazily); same conventions: real metres, +Y up, front +Z, at most 4 materials. Original designs, worked out from the text only. The land, the
rivers and the roads about them are the map's own: only what stands out of them is modelled, its foot sunk below the ground."""
import math

import make_map_free as F
from make_map_free import B, LIFT, PAINT, ROCK, STONE, Frame, Vector, beam, cone, cyl, fbm, ico, mul, obox, pine, pukel, smooth  # noqa: F401
from vales import horse, standing

TURF = (0.265, 0.3, 0.048)                   # (red within 1.15 of green, or leaf() takes it for foliage)
WOODS = [(0.05, 0.13, 0.04), (0.07, 0.16, 0.045), (0.04, 0.11, 0.04), (0.1, 0.17, 0.045)]
FIRS = [(0.03, 0.08, 0.045), (0.035, 0.095, 0.05), (0.028, 0.07, 0.045)]
FOAM = (0.86, 0.89, 0.9)


def knoll(b, cx, cz, R, prof, base=-10.0, na=64, nr=16, rock=(0.36, 0.35, 0.33), turf=TURF, steep=0.72, seed=1.0, grit=0.12, crown=None):
    """A hill or a crag on its own round mesh: `R(a)` its foot's radius toward `a`, `prof(t, a)` its height at t = 1 (foot) .. 0 (centre). Steep faces are rock, the rest
    turf; `crown(x, z, y, n)` may paint a face itself (material, colour) or return None. Returns its height at (x, z)."""
    def y_at(x, z):
        a, r = math.atan2(z - cz, x - cx), math.hypot(x - cx, z - cz)
        return prof(min(1.0, r / R(a)), a)
    V = []
    for j in range(nr + 1):
        t = 1 - j / nr
        row = []
        for i in range(na):
            a = math.tau * (i + (0.5 if j % 2 else 0.0)) / na
            tt = t * (1 + 0.012 * math.sin(i * 7.1 + j * 3.3)) if 0 < j < nr else t
            row.append(Vector((cx + R(a) * tt * math.cos(a), prof(tt, a) if j else base, cz + R(a) * tt * math.sin(a))))
        V.append(row)
    for j in range(nr):
        for i in range(na):
            e = (i + 1) % na
            p, q, s, u = V[j][i], V[j][e], V[j + 1][i], V[j + 1][e]
            tris = ((p, q, s), (q, u, s)) if j % 2 == 0 else ((p, q, u), (p, u, s))
            for tri in tris:
                n = (tri[1] - tri[0]).cross(tri[2] - tri[0])
                if n.length < 1e-5:
                    continue
                n.normalize()
                m = (tri[0] + tri[1] + tri[2]) / 3
                if n.y < 0 or (n.y < 0.02 and n.dot(Vector((m.x - cx, 0, m.z - cz))) < 0):
                    n = -n
                v = 0.9 + 0.14 * n.x + 0.06 * n.z + grit * 2 * fbm(m.x + m.y, m.z - m.y, 24, 2, seed)
                got = crown(m.x, m.z, m.y, n) if crown else None
                if got:
                    b.face(tri, got[0], mul(got[1], v), d=tuple(n))
                elif n.y < steep + 0.12 * fbm(m.x, m.z, 30, 2, seed + 4):
                    b.face(tri, ROCK, mul(rock, (0.72 + 0.4 * max(0, n.y)) * v + 0.06 * math.sin(m.y / 3.7)), d=tuple(n))
                else:
                    b.face(tri, PAINT, mul(turf, v), d=tuple(n))
    return y_at


def broadleaf(b, x, y, z, h, c, spread=0.3, bole=(0.17, 0.13, 0.095), lobes=5):
    """A great broad-leaved tree: a flaring bole, limbs, and a crown of several masses."""
    rng = b.rng
    a0 = rng.uniform(0, 6)
    cyl(b, x, z, h * 0.045, y - 3, y + h * 0.42, 6, PAINT, bole, top=False)
    for k in range(3):
        a = a0 + math.tau * k / 3
        beam(b, (x + h * 0.09 * math.cos(a), y - 2, z + h * 0.09 * math.sin(a)), (x, y + h * 0.16, z), h * 0.022, PAINT, mul(bole, 0.85))
    for k in range(lobes):
        a = a0 + math.tau * k / lobes
        r, t = h * spread * rng.uniform(0.85, 1.1), rng.uniform(0.5, 0.66)
        beam(b, (x, y + h * 0.34, z), (x + r * 0.7 * math.cos(a), y + h * t, z + r * 0.7 * math.sin(a)), h * 0.018, PAINT, bole)
        ico(b, (x + r * math.cos(a), y + h * t, z + r * math.sin(a)), h * 0.2, PAINT, mul(c, rng.uniform(0.82, 1.12)), squash=(1.05, 0.74, 1.05), jitter=0.18)
    ico(b, (x, y + h * 0.82, z), h * 0.22, PAINT, mul(c, 1.12), squash=(1.1, 0.72, 1.1), jitter=0.18)


def fir(b, x, y, z, h):
    pine(b, x, y - 1, z, h, h * 0.29, mul(b.rng.choice(FIRS), b.rng.uniform(0.85, 1.25)))


def rauros():
    """FR II-9 'The Great River', II-10 'The Breaking of the Fellowship': the southern end of Nen Hithoel. In the midst Tol Brandir, its tall sides springing sheer out of the running
    water, high up upon them steep slopes on which trees climbed, one head over another, and above again grey faces of inaccessible rock crowned by a great spire of stone. On
    either hand the hills: Amon Hen, the Hill of Sight, its summit a wide flat circle paved with mighty flags within a crumbling battlement, and in the middle upon four carved pillars
    the high seat, reached by a stair of many steps; and Amon Lhaw, the Hill of Hearing. Between them the falls of Rauros, and the North Stair beside them. Origin at the foot of
    the falls; the lake lies 41 m higher, north (-Z)."""
    b = B(9821)
    rng = b.rng
    LAKE, RIV = 50.0, 9.0
    FLAG = (0.5, 0.49, 0.45)
    # ---- the two hills
    for k, ((cx, cz), H, R0, sd) in enumerate((((-470.0, -390.0), 268.0, 330.0, 3.0), ((470.0, -340.0), 236.0, 300.0, 9.0))):
        R = lambda a, R0=R0, sd=sd: R0 * (1 + 0.13 * math.sin(3 * a + sd) + 0.07 * math.sin(7 * a + sd * 2))                   # noqa: E731
        TOP = 0.135

        def prof(t, a, H=H, sd=sd, R0=R0):
            if t < TOP:
                return H
            u = (t - TOP) / (1 - TOP)
            y = H * (1 - u) ** 1.28
            y -= 0.13 * H * abs(math.sin(a * 4 + sd + 1.5 * u)) ** 2 * smooth(0.1, 0.45, u) * (1 - smooth(0.75, 1, u))         # gullies
            x, z = R0 * t * math.cos(a), R0 * t * math.sin(a)
            y += (13 * fbm(x, z, 52, 3, sd) + 11 * math.floor(1.4 + 2.2 * fbm(x, z, 80, 2, sd + 5))) * smooth(0.06, 0.2, u) * (1 - smooth(0.7, 1, u))
            return y
        crown = lambda x, z, y, n, cx=cx, cz=cz, H=H: (STONE, FLAG) if y > H - 0.6 and math.hypot(x - cx, z - cz) < 60 and n.y > 0.9 else None        # noqa: E731
        at = knoll(b, cx, cz, R, prof, base=10, na=72, nr=22, steep=0.52, seed=sd, crown=crown, turf=(0.2, 0.2, 0.045), rock=(0.33, 0.32, 0.29))
        ring = R0 * TOP * 0.93
        for q in range(26):                                                   # the crumbling battlement
            a, e = math.tau * q / 26, math.tau * (q + 1) / 26
            if rng.random() < (0.16 if k == 0 else 0.5) or abs(a - 1.2) < 0.2:
                continue
            f = Frame(cx + ring * math.cos((a + e) / 2), H, cz + ring * math.sin((a + e) / 2), math.pi / 2 - (a + e) / 2)
            w = ring * math.pi / 26 * 0.98
            h = rng.uniform(5, 10)
            obox(b, f, -w, w, -6, h, -1.8, 1.8, STONE, mul(FLAG, rng.uniform(0.85, 1.1)))
            if rng.random() < 0.7:
                obox(b, f, -w * 0.5, w * 0.35, h, h + 3.4, -1.8, 1.8, STONE, mul(FLAG, rng.uniform(0.85, 1.1)))
        for r, m in ((12, 8), (22, 14), (32, 20)):                            # the joints of the great flags
            for q in range(m):
                a = math.tau * q / m + r
                p = (cx + r * math.cos(a), cz + r * math.sin(a))
                f = Frame(p[0], H, p[1], math.pi / 2 - a)
                s = r * math.pi / m * 0.92
                obox(b, f, -s, s, -1, 0.7 + rng.uniform(0, 0.4), -4.4, 4.4, STONE, mul(FLAG, rng.uniform(0.75, 1.15)))
        sq, ph = (11.0, 34) if k == 0 else (8.0, 20)                          # the high seat upon four carved pillars
        PALE = (0.62, 0.6, 0.54)
        for sx in (-1, 1):
            for sz in (-1, 1):
                f = Frame(cx + sx * sq, H, cz + sz * sq, 0)
                obox(b, f, -4, 4, 0, 4, -4, 4, STONE, mul(PALE, 0.9))
                cyl(b, cx + sx * sq, cz + sz * sq, 2.7, H + 4, H + ph - 3, 8, STONE, PALE, top=False)
                obox(b, f, -3.8, 3.8, ph - 3.4, ph, -3.8, 3.8, STONE, mul(PALE, 0.95))
        f = Frame(cx, H + ph, cz, 0)
        obox(b, f, -sq - 5, sq + 5, 0, 3, -sq - 5, sq + 5, STONE, PALE)
        obox(b, f, -7, 7, 3, 9, -6, 3, STONE, mul(PALE, 0.96))
        obox(b, f, -7, 7, 9, 22, -8, -5, STONE, PALE)
        for s in (-1, 1):
            obox(b, f, s * 7 - 1.4, s * 7 + 1.4, 3, 13, -7, 3, STONE, mul(PALE, 0.92))
        n = 13
        for q in range(n if k == 0 else 6):                                    # the stair of many steps
            obox(b, Frame(cx, H, cz + sq + 6 + q * 3.1, 0), -5.4, 5.4, -2, (ph + 3) * (1 - (q + 0.4) / n), -1.7, 1.7, STONE, mul(PALE, 0.98 - 0.012 * q))
        placed = 0
        for _ in range(2600):                                                  # its woods, thick below, thinning to the crown
            if placed >= 230:
                break
            a, t = rng.uniform(0, math.tau), math.sqrt(rng.uniform(0.05, 0.95))
            r = R(a) * t
            if t < 0.26:
                continue
            x, z = cx + r * math.cos(a), cz + r * math.sin(a)
            y = at(x, z)
            if y < 42 or abs(at(x + 5, z) - y) + abs(at(x, z + 5) - y) > 12 or fbm(x, z, 90, 2, 6.0) < -0.22:
                continue
            h = rng.uniform(26, 40)
            if rng.random() < 0.55:
                fir(b, x, y, z, h)
            else:
                c = mul(rng.choice(WOODS), rng.uniform(0.8, 1.2))
                cyl(b, x, z, h * 0.03, y - 3, y + h * 0.5, 4, PAINT, (0.16, 0.12, 0.09), top=False)
                ico(b, (x, y + h * 0.6, z), h * 0.27, PAINT, c, squash=(1, 0.9, 1), jitter=0.2)
                ico(b, (x + h * 0.1, y + h * 0.82, z - h * 0.06), h * 0.19, PAINT, mul(c, 1.15), jitter=0.2)
            placed += 1
    # ---- Tol Brandir
    TX, TZ = 0.0, -196.0
    R = lambda a: 1 / math.sqrt((math.cos(a) / 70) ** 2 + (math.sin(a) / 104) ** 2) * (1 + 0.08 * math.sin(5 * a + 1) + 0.05 * math.sin(11 * a + 2))     # noqa: E731

    def tol(t, a):
        x, z = 80 * t * math.cos(a), 100 * t * math.sin(a)
        y = LAKE + 78 * (1 - smooth(0.86, 1.0, t))                             # sheer out of the water,
        y += 62 * (1 - smooth(0.52, 0.84, t))                                  # steep slopes where trees climb,
        y += 78 * (1 - smooth(0.3, 0.44, t))                                   # grey faces again,
        y += 118 * max(0.0, 1 - t / 0.27) ** 1.35                              # and the spire
        return y + 13 * fbm(x, z, 26, 3, 4.0) * smooth(0.1, 0.3, t) * (1 - smooth(0.9, 1, t)) - 7 * abs(math.sin(a * 6 + 1)) ** 3 * smooth(0.2, 0.5, t) * (1 - smooth(0.93, 1, t))
    at = knoll(b, TX, TZ, R, tol, base=LAKE - 30, na=60, nr=26, rock=(0.44, 0.43, 0.41), steep=0.7, seed=6.0)
    for _ in range(900):
        a, t = rng.uniform(0, math.tau), rng.uniform(0.45, 0.86)
        x, z = TX + R(a) * t * math.cos(a), TZ + R(a) * t * math.sin(a)
        y = at(x, z)
        if y > LAKE + 160 or rng.random() < 0.72:
            continue
        fir(b, x, y - 2, z, rng.uniform(16, 27))
    for q in range(16):                                                        # white water about its foot
        a = math.tau * q / 16
        ico(b, (TX + R(a) * 1.0 * math.cos(a), LAKE + 0.4, TZ + R(a) * 1.0 * math.sin(a)), rng.uniform(6, 10), PAINT, mul(FOAM, 0.8), squash=(1.2, 0.16, 1.2), jitter=0.25)
    # ---- the lip of the falls between its shoulders of rock
    WC = (0.3, 0.55, 0.72)
    b.face([(-160, LAKE, -300), (160, LAKE, -300), (160, LAKE, -4), (-160, LAKE, -4)], PAINT, WC, d=(0, 1, 0))
    CX, HW = 12.0, 62.0
    for k, (cx, cz, rx, rz, H) in enumerate(((-122, -40, 80, 96, 82), (142, -58, 84, 110, 88))):
        R2 = lambda a, rx=rx, rz=rz: 1 / math.sqrt((math.cos(a) / rx) ** 2 + (math.sin(a) / rz) ** 2) * (1 + 0.09 * math.sin(4 * a + 2) + 0.05 * math.sin(9 * a))   # noqa: E731

        def shoulder(t, a, H=H, k=k):
            y = (H - 26) * (1 - smooth(0.72, 1.0, t)) + 26 * (1 - smooth(0.2, 0.62, t))
            return y + 9 * fbm(80 * t * math.cos(a), 80 * t * math.sin(a), 24, 3, 7.0 + k) * (1 - smooth(0.85, 1, t))
        at = knoll(b, cx, cz, R2, shoulder, base=-14, na=48, nr=13, rock=(0.4, 0.39, 0.37), turf=(0.2, 0.2, 0.045), steep=0.74, seed=7.0 + k)
        for _ in range(60):
            a, t = rng.uniform(0, math.tau), rng.uniform(0.05, 0.7)
            x, z = cx + R2(a) * t * math.cos(a), cz + R2(a) * t * math.sin(a)
            if rng.random() < 0.55:
                fir(b, x, at(x, z), z, rng.uniform(16, 28))
        if k == 0:                                                             # the North Stair, cut down the western shoulder
            for q in range(18):
                x, z = -70 - 5.0 * math.sin(q * 0.5), -34 + q * 5.6
                obox(b, Frame(x, 0, z, 0), -7, 7, 0, 60 - q * 2.9, -2.9, 2.9, STONE, mul((0.55, 0.53, 0.48), 1 if q % 2 else 0.88))
    for k in range(7):                                                         # Rauros: the river pouring over its lip, broken by teeth of rock
        w = 2 * HW / 7
        x = CX - HW + w * (k + 0.5)
        F.fall(b, (x, LAKE + 0.4 - 1.2 * (k % 2), -5 + 2.4 * math.sin(k * 2.2)), RIV - 6, w * 1.02, (0, 1), col=mul((0.86, 0.93, 1.0), 1.0 - 0.05 * (k % 2)))
    for x in (-34, 6, 50):
        ico(b, (x, LAKE - 1, -5), 7, ROCK, (0.3, 0.3, 0.29), squash=(0.8, 1.3, 1), jitter=0.25)
    for k in range(20):                                                        # the water broken and boiling at the foot
        a = math.pi * (k + 0.5) / 20
        r = rng.uniform(0.5, 1.0)
        ico(b, (CX + 58 * r * math.cos(a), RIV - 1, 12 + 34 * r * math.sin(a)), rng.uniform(6, 12), PAINT, FOAM, squash=(1.3, 0.36, 1.1), jitter=0.2)
    for k in range(22):                                                        # fallen blocks
        s = rng.choice((-1, 1))
        ico(b, (CX + s * rng.uniform(56, 84), rng.uniform(4, 22), rng.uniform(6, 62)), rng.uniform(4, 10), ROCK, mul((0.38, 0.37, 0.35), rng.uniform(0.8, 1.15)), squash=(1.1, 0.8, 1), jitter=0.25)
    b.ao = {"reach": 16}
    return b, (1600, 1600), 330


def carrock():
    """The Hobbit ch. 7 'Queer Lodgings': 'a great rock, almost a hill of stone, like a last outpost of the distant mountains, or a huge piece cast miles into the plain by some giant
    among giants', standing in the River and making it loop about it; a flat space on its top, a well-worn path with many steps leading down to the water, a little cave at the foot of
    the steps, and a ford of huge flat stones to the grass-land beyond the stream. River along Z, water at 8.5 m."""
    b = B(9822)
    rng = b.rng
    WL, H = 8.5, 92.0
    ROCK_C = (0.42, 0.39, 0.35)
    R = lambda a: 1 / math.sqrt((math.cos(a) / 66) ** 2 + (math.sin(a) / 88) ** 2) * (1 + 0.09 * math.sin(3 * a + 2.1) + 0.06 * math.sin(8 * a + 0.6) + 0.03 * math.sin(17 * a))      # noqa: E731

    def prof(t, a):
        x, z = 66 * t * math.cos(a), 88 * t * math.sin(a)
        lean = 9 * math.cos(a - 2.2) * t
        y = WL + (H - WL + lean) * (1 - smooth(0.7, 1.0, t)) - 9 * smooth(0.3, 0.7, t)
        ledge = 6.5 * math.floor(3.2 * fbm(x, z, 40, 2, 3.0) + 0.6 * math.sin(a * 5))
        return y + (ledge + 9 * fbm(x, z, 17, 3, 2.0)) * smooth(0.42, 0.62, t) * (1 - smooth(0.93, 1.0, t)) + 1.4 * fbm(x, z, 14, 2, 8.0)
    at = knoll(b, 0, 0, R, prof, base=-16, na=76, nr=20, rock=ROCK_C, steep=0.7, seed=2.0, grit=0.17)
    # the worn path and its many steps, winding down the eastern side to the water
    n = 46
    STEP = (0.56, 0.52, 0.44)
    for k in range(n):
        t = k / (n - 1)
        a = -1.9 + 2.5 * t
        r = R(a) * (0.5 + 0.5 * smooth(0.0, 0.34, t)) * (1 + 0.05 * smooth(0.5, 1, t))
        y = H - 9 - (H - WL - 11) * smooth(0.02, 1.0, t) ** 0.9
        x, z = r * math.cos(a), r * math.sin(a)
        f = Frame(x, y, z, math.atan2(-math.sin(a), math.cos(a)) + 0.1)
        obox(b, f, -5.4, 5.4, -9, 0.9, -2.8, 2.8, STONE, mul(STEP, 1.0 if k % 2 else 0.84))
        if k % 5 == 2 and k > 14:
            obox(b, f, 4.6, 5.8, 0.6, 4.0, -0.7, 0.7, STONE, mul(STEP, 0.8))
    ex, ez = R(0.6) * 1.05 * math.cos(0.6), R(0.6) * 1.05 * math.sin(0.6)
    obox(b, Frame(ex, WL, ez, 0.9), -12, 12, -8, 2.2, -9, 9, STONE, mul(STEP, 0.86))       # the landing, and the little cave by it
    f = Frame(R(0.86) * 0.985 * math.cos(0.86), WL + 1, R(0.86) * 0.985 * math.sin(0.86), math.pi / 2 - 0.86)
    b.face([f(5.6 * math.cos(math.pi * k / 8), 9.5 * math.sin(math.pi * k / 8), 1.6) for k in range(9)], PAINT, (0.015, 0.013, 0.012), d=(math.cos(0.86), 0, math.sin(0.86)))
    for k in range(9):
        a = math.pi * (k + 0.5) / 9
        ico(b, f(7 * math.cos(a), 11 * math.sin(a), 1), 3.0, ROCK, mul(ROCK_C, rng.uniform(0.8, 1.1)), jitter=0.25)
    for k in range(6):                                                         # the ford of huge flat stones
        x = ex + 14 + k * 12.5
        z = ez + 4 * math.sin(k * 0.9) + rng.uniform(-1.5, 1.5)
        cyl(b, x, z, rng.uniform(5.2, 7.0), WL - 14, WL - 5.2 + rng.uniform(-0.6, 0.6), 7, ROCK, mul((0.5, 0.48, 0.43), rng.uniform(0.85, 1.12)))
        ico(b, (x - 3, WL - 6.4, z - 6), 4, PAINT, mul(FOAM, 0.85), squash=(1.5, 0.2, 0.7), jitter=0.25)
    for k in range(26):                                                        # the river breaking on its northern foot, blocks fallen about it
        a = -math.pi / 2 + rng.uniform(-1.5, 1.5)
        ico(b, (R(a) * 1.03 * math.cos(a), WL + 0.4, R(a) * 1.03 * math.sin(a)), rng.uniform(4, 8), PAINT, mul(FOAM, rng.uniform(0.8, 1.0)), squash=(1.4, 0.24, 1.0), jitter=0.25)
        a = rng.uniform(0, math.tau)
        r = R(a) * rng.uniform(1.0, 1.16)
        if abs(a - 0.6) > 0.3:
            ico(b, (r * math.cos(a), WL - 1, r * math.sin(a)), rng.uniform(4, 9), ROCK, mul(ROCK_C, rng.uniform(0.75, 1.1)), squash=(1, 0.75, 1), jitter=0.26)
    for _ in range(26):                                                        # heath and a few wind-bent firs upon it
        a, t = rng.uniform(0, math.tau), rng.uniform(0.05, 0.66)
        x, z = R(a) * t * math.cos(a), R(a) * t * math.sin(a)
        if t > 0.3 and rng.random() < 0.4:
            fir(b, x, at(x, z), z, rng.uniform(13, 21))
        else:
            ico(b, (x, at(x, z) + 0.8, z), rng.uniform(1.6, 3.4), PAINT, rng.choice([(0.08, 0.14, 0.04), (0.13, 0.17, 0.05), (0.2, 0.09, 0.13)]), squash=(1.3, 0.65, 1.2), jitter=0.2)
    b.ao = {"reach": 12}
    return b, (400, 400), 95


def ford_of_bruinen(scene=False):
    """FR I-12 'Flight to the Ford': beyond the Ford 'a steep brown bank, threaded by a winding path', pines about the cutting on the hither side; and the flood: 'a plumed cavalry of
    waves. White flames seemed to flicker on their crests, and white riders upon white horses with frothing manes', rolling great boulders with them, down upon the Black Riders in
    the stream. The river runs along +Z, the flood from upstream (-Z); the farther bank is +X. Drawn some four times life."""
    b = B(9823)
    rng = b.rng
    BROWN = (0.33, 0.25, 0.17)
    # the farther bank: two brown bluffs, the path climbing between them; the hither one lower, under its pines
    for k, (cx, cz, rx, rz, H) in enumerate(((94, -88, 50, 84, 29), (100, 88, 54, 78, 24), (-92, -92, 46, 72, 16), (-94, 90, 44, 70, 13))):
        R = lambda a, rx=rx, rz=rz, k=k: 1 / math.sqrt((math.cos(a) / rx) ** 2 + (math.sin(a) / rz) ** 2) * (1 + 0.12 * math.sin(3 * a + k) + 0.07 * math.sin(8 * a + 2 * k))       # noqa: E731
        inner = math.pi if cx > 0 else 0.0

        def prof(t, a, H=H, k=k, inner=inner):
            face = 0.5 + 0.5 * math.cos(a - inner)                             # steep to the river, sloping away behind
            y = 0.8 * H * (1 - smooth(0.2 + 0.45 * face, 0.6 + 0.36 * face, t)) + 0.2 * H * (1 - t)
            return y + 5 * fbm(60 * t * math.cos(a), 80 * t * math.sin(a), 20, 3, 3.0 + k) * (1 - smooth(0.8, 1, t))
        at = knoll(b, cx, cz, R, prof, base=-8, na=44, nr=12, rock=BROWN if cx > 0 else (0.38, 0.35, 0.3), steep=0.83, seed=3.0 + k)
        for _ in range(90):
            a, t = rng.uniform(0, math.tau), rng.uniform(0.0, 0.92)
            x, z = cx + R(a) * t * math.cos(a), cz + R(a) * t * math.sin(a)
            y = at(x, z)
            if y < 3 or abs(at(x + 3, z) - y) > 3.2 or rng.random() < 0.5:
                continue
            fir(b, x, y, z, rng.uniform(18, 32))
    for k in range(15):                                                        # the stones of the ford, worn flat
        x = -28 + 4 * k + rng.uniform(-1, 1)
        ico(b, (x, 1.9, 14 + rng.uniform(-3, 3)), rng.uniform(2.4, 3.8), ROCK, mul((0.45, 0.43, 0.39), rng.uniform(0.8, 1.15)), squash=(1.2, 0.5, 1), jitter=0.2)
    for s in (-1, 1):                                                          # shingle and boulders along both margins
        for _ in range(44):
            z = rng.uniform(-130, 140)
            if abs(z - 12) < 12:
                continue
            ico(b, (s * rng.uniform(26, 44), 0.8, z), rng.uniform(1.4, 4.6), ROCK, mul((0.42, 0.39, 0.34), rng.uniform(0.75, 1.2)), squash=(1.1, 0.7, 1), jitter=0.24)
        for u in (-7, 7):
            standing(b, s * 46, 0, 12 + u, 9, 1.7, (0.45, 0.43, 0.39), lean=rng.uniform(-0.1, 0.1), yaw=rng.uniform(0, 6))
    if scene:
        # the flood: wave upon wave, the riders of foam upon their crests
        WAVE = [(0.62, 0.74, 0.8), (0.74, 0.82, 0.86), FOAM]
        for w, (z0, hw, h) in enumerate(((-26, 30, 9), (-52, 29, 11.5), (-80, 28, 9.5))):
            n = 14
            rows = []
            for i in range(n + 1):
                u = -1 + 2 * i / n
                x, bow = hw * u, 10 * (1 - u * u) + 1.6 * math.sin(i * 2.3 + w)
                hh = h * (0.72 + 0.28 * math.cos(u * 1.4)) * (1 + 0.12 * math.sin(i * 1.7 + w * 2))
                rows.append([(x, 0.6, z0 - 17 + bow), (x, hh * 0.55, z0 - 8 + bow), (x, hh, z0 + bow), (x, hh * 0.86, z0 + 3.6 + bow), (x, hh * 0.45, z0 + 2.2 + bow), (x, 0.4, z0 + 3.4 + bow)])
            for i in range(n):
                for j in range(5):
                    b.face([rows[i][j], rows[i + 1][j], rows[i + 1][j + 1], rows[i][j + 1]], PAINT, mul(WAVE[min(2, j)] if j < 3 else WAVE[4 - j if j == 4 else 1], 0.94 + 0.08 * (i % 2)), away=((rows[i][2][0]), 0.2, z0 - 6 + rows[i][2][2] - z0))
            for i in range(n * 2):                                                 # the crest torn into spray
                u = rng.uniform(-1, 1)
                ico(b, (hw * u, h * (0.95 + rng.uniform(-0.1, 0.25)), z0 + 10 * (1 - u * u) + rng.uniform(-3, 5)), rng.uniform(1.0, 2.6), PAINT, FOAM, squash=(1.1, 0.8, 1.2), jitter=0.25)
            for q in range(5 if w != 1 else 6):
                u = (q + 0.5) / (5 if w != 1 else 6) * 2 - 1
                x, z = hw * 0.86 * u, z0 + 10 * (1 - u * u) + rng.uniform(-1, 3)
                y, s = h * 0.62, 4.4
                horse(b, x, y, z, rng.uniform(-0.12, 0.12), s, FOAM)
                for t in range(4):                                                 # the frothing mane, blown back
                    ico(b, (x + rng.uniform(-0.6, 0.6), y + (1.7 + 0.24 * t) * s, z + (0.45 + 0.24 * t) * s), 0.24 * s, PAINT, (0.95, 0.96, 0.96), squash=(0.8, 1, 1.4), jitter=0.25)
                beam(b, (x, y + 1.6 * s, z - 0.1 * s), (x, y + 2.6 * s, z + 0.12 * s), 0.24 * s, PAINT, (0.8, 0.86, 0.9))        # its rider
                ico(b, (x, y + 2.8 * s, z + 0.16 * s), 0.2 * s, PAINT, FOAM, jitter=0.1)
                beam(b, (x + 0.3 * s, y + 1.9 * s, z), (x + 0.45 * s, y + 3.0 * s, z + 1.1 * s), 0.06 * s, PAINT, (0.95, 0.96, 0.96))
        for x, z, a in ((-6, 22, 0.4), (9, 30, -0.3), (-16, 34, 0.9), (18, 20, 0.2), (2, 42, 0.1)):          # Black Riders caught in the stream
            horse(b, x, 0.6, z, a, 4.2, (0.018, 0.016, 0.017))
            cone(b, x, z, 2.6, 6.2, 13.4, 5, PAINT, (0.012, 0.011, 0.013))
            ico(b, (x, 13.0, z + 0.4), 1.15, PAINT, (0.012, 0.011, 0.013), squash=(1, 1.2, 1), jitter=0.1)
            for q in range(5):
                ico(b, (x + rng.uniform(-4, 4), 1.4, z + rng.uniform(-5, 4)), rng.uniform(1.0, 2.0), PAINT, FOAM, squash=(1.2, 0.6, 1.2), jitter=0.2)
        for _ in range(12):                                                        # great boulders rolling with it
            ico(b, (rng.uniform(-22, 22), 2.5, rng.uniform(-14, 2)), rng.uniform(2.4, 4.4), ROCK, (0.36, 0.34, 0.31), jitter=0.22)
    b.ao = {"reach": 8}
    return b, (340, 340), 46


def ford_of_bruinen_flood():
    """The Ford on the day of the flood (20 October TA 3018): the white riders of the waves, the Black Riders in the stream."""
    return ford_of_bruinen(scene=True)


def cross_roads():
    """TT IV-7 'Journey to the Cross-roads': the four ways meet within a great ring of trees, very old and of vast size, their tops gaunt and broken as if tempest and lightning-blast had
    swept across them. There sits the huge figure of a king, still and solemn as the great stone kings of Argonath, gnawed by years and maimed: his head is gone, and in its place is
    set in mockery a round rough-hewn stone, rudely painted in the likeness of a grinning face with one large red eye; by the road lies the old king's head, about its brow a trailing
    plant with flowers like small white stars, and in the crevices of his hair yellow stonecrop. The roads are the map's."""
    b = B(9824)
    rng = b.rng
    n = 24
    for k in range(n):
        a = math.tau * (k + 0.5) / n + rng.uniform(-0.05, 0.05)
        r = 100 + rng.uniform(-9, 12)
        x, z = r * math.sin(a), r * math.cos(a)
        if min(abs(x), abs(z)) < 17:
            continue
        h = rng.uniform(62, 80)
        c = mul(rng.choice([(0.045, 0.12, 0.04), (0.06, 0.14, 0.04), (0.075, 0.15, 0.045)]), rng.uniform(0.85, 1.15))
        broadleaf(b, x, 0, z, h, c, spread=0.25, bole=(0.15, 0.125, 0.1))
        if k % 3 == 0:                                                         # a gaunt broken top
            e = rng.uniform(0, 6)
            beam(b, (x, h * 0.6, z), (x + 5 * math.cos(e), h * 1.12, z + 5 * math.sin(e)), 1.2, PAINT, (0.26, 0.24, 0.21))
            beam(b, (x + 3 * math.cos(e), h * 0.95, z + 3 * math.sin(e)), (x + 11 * math.cos(e + 1), h * 1.06, z + 11 * math.sin(e + 1)), 0.7, PAINT, (0.26, 0.24, 0.21))
    for _ in range(26):                                                        # brambles and saplings about their feet
        a = rng.uniform(0, math.tau)
        x, z = rng.uniform(84, 124) * math.sin(a), rng.uniform(84, 124) * math.cos(a)
        if min(abs(x), abs(z)) > 16:
            ico(b, (x, 1.6, z), rng.uniform(3, 6), PAINT, rng.choice([(0.07, 0.13, 0.04), (0.1, 0.15, 0.05)]), squash=(1.3, 0.6, 1.1), jitter=0.22)
    # the king
    sx, sz = -40.0, -38.0
    K = 2.3
    C = (0.42, 0.4, 0.36)
    f = Frame(sx, 0, sz, math.atan2(-sx, -sz))
    bx = lambda u0, u1, v0, v1, w0, w1, k=1.0: obox(b, f, u0 * K, u1 * K, v0 * K, v1 * K, w0 * K, w1 * K, ROCK, mul(C, k * rng.uniform(0.93, 1.07)))        # noqa: E731
    bx(-10.5, 10.5, -2, 1.5, -9.5, 11, 0.8)
    bx(-9, 9, 1.5, 3.2, -8, 9.5, 0.92)
    bx(-7.4, 7.4, 3.2, 9, -6.4, 3.6)
    bx(-7.8, 7.8, 9, 22, -6.8, -4.2, 0.9)
    bx(-5.6, 5.6, 22, 24.4, -6.8, -4.2, 0.9)
    for s in (-1, 1):
        lo, hi = sorted((s * 1.0, s * 5.0))
        bx(lo, hi, 9, 12.4, -2.4, 7.2)                                         # thighs, shins, feet
        bx(lo, hi, 3.2, 9, 4.2, 7.4, 0.96)
        bx(lo, hi, 3.2, 4.6, 7.4, 9.4, 0.9)
        lo, hi = sorted((s * 6.6, s * 9.0))
        bx(lo, hi, 3.2, 13.2, -6.4, 5.4, 0.86)                                 # the arms of the throne, his own along them
        lo, hi = sorted((s * 5.6, s * 7.6))
        bx(lo, hi, 13.2, 15.2, -3, 6.2, 1.04)
        bx(lo, hi, 15, 22.4, -4, -0.8, 0.96)
        ico(b, f(s * 6.6 * K, 14.4 * K, 6.4 * K), 1.5 * K, ROCK, C, jitter=0.12)
        ico(b, f(s * 6.0 * K, 22.6 * K, -2 * K), 2.4 * K, ROCK, mul(C, 1.05), squash=(1, 0.8, 1), jitter=0.1)
    for u in (-3.6, -1.2, 1.2, 3.6):                                           # the robe's folds between his knees
        bx(u - 0.8, u + 0.8, 3.4, 9.4, 3.4, 4.6 + 0.4 * abs(u), 0.88)
    ring0 = [(4.9 * math.cos(math.tau * k / 8 + 0.39), 2.7 * math.sin(math.tau * k / 8 + 0.39)) for k in range(8)]
    for k in range(8):                                                         # the body, tapering, and a mantle over the shoulders
        j = (k + 1) % 8
        p = lambda q, m, v: f(ring0[q][0] * m * K, v * K, (ring0[q][1] * m - 1.6) * K)     # noqa: E731
        b.face([p(k, 0.92, 11), p(j, 0.92, 11), p(j, 1.16, 21.6), p(k, 1.16, 21.6)], ROCK, mul(C, 0.96 if k % 2 else 1.04), away=f(0, 16 * K, -1.6 * K))
        b.face([p(k, 1.3, 21.2), p(j, 1.3, 21.2), p(j, 0.46, 24.6), p(k, 0.46, 24.6)], ROCK, mul(C, 1.06 if k % 2 else 0.95), away=f(0, 18 * K, -1.6 * K))
    ico(b, f(0, 27.4 * K, -1.4 * K), 3.7 * K, ROCK, (0.3, 0.28, 0.25), squash=(1.08, 0.95, 1.0), sub=1, jitter=0.16)      # the Orcs' stone, its one red eye and its grin
    yaw = math.atan2(-sx, -sz)
    e = f(0, 28.4 * K, 1.9 * K)
    g = Frame(e[0], e[1], e[2], yaw)
    b.face([g(1.5 * K * math.cos(math.tau * k / 10), 1.05 * K * math.sin(math.tau * k / 10), 0.5) for k in range(10)], PAINT, (0.8, 0.02, 0.01), d=(math.sin(yaw), 0, math.cos(yaw)))
    b.face([g(0.34 * K * math.cos(math.tau * k / 6), 0.9 * K * math.sin(math.tau * k / 6), 0.7) for k in range(6)], PAINT, (0.01, 0.01, 0.01), d=(math.sin(yaw), 0, math.cos(yaw)))
    for q in range(7):
        t = -1 + 2 * q / 6
        m = Frame(*f(1.9 * t * K, (25.5 + 0.9 * t * t) * K, (2.0 - 0.7 * t * t) * K), yaw)
        obox(b, m, -0.24 * K, 0.24 * K, -0.45 * K, 0.4 * K, 0, 0.5, PAINT, (0.82, 0.8, 0.72))
    # his own head by the roadside, crowned again
    kh = f(15 * K, 3.0 * K, 13 * K)
    ico(b, kh, 3.4 * K, ROCK, mul(C, 1.1), squash=(0.9, 1.05, 0.95), sub=1, jitter=0.07)
    hd = Frame(kh[0], kh[1], kh[2], yaw + 0.5)
    obox(b, hd, -0.5 * K, 0.5 * K, -0.9 * K, 0.7 * K, 2.6 * K, 3.8 * K, ROCK, C)
    for s in (-1, 1):
        obox(b, hd, (s * 1.3 - 0.6) * K, (s * 1.3 + 0.6) * K, 0.4 * K, 0.8 * K, 2.7 * K, 3.2 * K, ROCK, mul(C, 0.5))
    for q in range(5):
        obox(b, hd, (-2 + q) * K - 0.4 * K, (-2 + q) * K + 0.4 * K, -3.8 * K, -1.7 * K, (2.0 - 0.25 * abs(q - 2)) * K, (3.1 - 0.25 * abs(q - 2)) * K, ROCK, mul(C, 0.9))    # his beard
    for q in range(22):
        a = math.tau * q / 22
        ico(b, (kh[0] + 3.2 * K * math.cos(a), kh[1] + 1.7 * K + 0.3 * K * math.sin(3 * a), kh[2] + 3.2 * K * math.sin(a)), 0.62 * K, PAINT,
            ((0.85, 0.84, 0.76), (0.75, 0.52, 0.04), (0.07, 0.14, 0.04))[q % 3], jitter=0.2)
    for k in range(12):                                                        # broken stones about the plinth
        p = f(rng.uniform(-18, 18) * K, 0, rng.uniform(-14, 20) * K)
        obox(b, Frame(p[0], 0, p[2], rng.uniform(0, 3)), -2, 2, -1, rng.uniform(1, 2.6), -1.4, 1.4, ROCK, mul(C, rng.uniform(0.75, 1.0)))
    b.ao = {"reach": 14}
    return b, (300, 300), 88
