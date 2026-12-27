"""The isle of Almaren in the Great Lake, the first dwelling of the Valar in the Spring of Arda, under the two Lamps
(for the film 'Arda and our Earth', client/earth.html: it stands in the chapter of the Lamps and is gone at their fall).

Listed in make_map_aman.py's catalog; runs alone too:
  "C:\\Program Files\\Blender Foundation\\Blender 5.3\\blender.exe" -b --factory-startup \\
      -P tools/blender/make_map_aman.py -- --out client/src/assets/models/map/aman --preview <dir> --only almaren

Same conventions as make_map_free.py: real metres, +Y up, origin at the ground centre, the front (the landing) toward
+Z, a base below y=0, one mesh and at most 4 materials (white stone, gold, paint, glow).

Drawn from the text only: The Silmarillion, 'Of the Beginning of Days': the Lamps' lights met and blended in the middle
of the Earth, and there upon the isle of Almaren in the Great Lake was the first dwelling of the Valar; then was the
Spring of Arda, the seeds of Yavanna sprouting and growing; there Tulkas wedded Nessa, and the Valar made a great feast
on Almaren; and when Melkor threw down the Lamps, Almaren was destroyed. The text names no hall: the mansions, their
number and their shapes are ours; the design is original, and nothing is copied from maps, films, games or paintings.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_map_free as F  # noqa: E402
from make_map_free import (B, Frame, GLOW, GOLD, LIFT, PAINT, WHITE, cone, cyl, fbm, obox, prism, circle, radial,  # noqa: E402
                           revolve, smooth, tree)
from aman_valar import GC, LAKE, W, valar_rotunda  # noqa: F401
from numenor_pieces import dome  # noqa: E402

# the Spring of Arda: young green, and the first flowers
SPRING = [(0.55, 0.8, 0.32), (0.5, 0.76, 0.3), (0.6, 0.84, 0.36)]
BLOSSOM = [(0.96, 0.86, 0.9), (0.98, 0.95, 0.85), (0.92, 0.78, 0.86), (0.6, 0.78, 0.36), (0.52, 0.74, 0.32)]
LAMPLIGHT = (1.0, 0.93, 0.7)       # the Lamps' light, blended (gold of Ormal, white-blue of Illuin)


def almaren():
    """The isle of Almaren: a broad green isle in the Great Lake, gently rising to its middle, where the mansions of
    the Valar stand about a great round hall of white and gold under a silver dome (the lights of the Lamps met there:
    a crown of light on its finial); long halls round it, facing out over the lake; lawns and young trees in blossom;
    on the lawn before the great hall the long tables of the wedding feast of Tulkas and Nessa; a landing at the front.
    Original design."""
    b = B(4171)
    rng = b.rng
    R = 300.0

    def shore(a):
        return 232 * (1 + 0.06 * math.sin(3 * a + 0.7) + 0.04 * math.sin(5 * a + 2.2) + 0.025 * math.sin(9 * a + 1.0))

    def isle(x, z):
        r = math.hypot(x, z)
        s = shore(math.atan2(z, x))
        y = 1.8 + 13.0 * (1 - smooth(0.05, 0.95, r / s)) + 1.2 * fbm(x, z, 40, 3, 3.0) * smooth(1.0, 0.75, r / s)
        return y - (y + 30 - LIFT) * smooth(s * 0.92, min(s * 1.18, R - 1), r)

    def paint(x, z, y, n):
        v = 0.9 + 0.12 * fbm(x, z, 26, 3, 4.0)
        if y < 0.3:
            return PAINT, F.mul((0.1, 0.16, 0.14), v)                       # the lake's bed
        if y < 2.2:
            return PAINT, F.mul((0.62, 0.6, 0.38), v)                       # the margin
        # (young green; whole facets of flowers read as scattered shards from above: the blossom is on the trees)
        t = min(1.0, max(0.0, 0.5 + 0.8 * fbm(x, z, 70, 2, 7.0)))
        c = tuple(p + (q - p) * t for p, q in zip(SPRING[1], SPRING[2]))
        return PAINT, F.mul(c, 0.96 + 0.04 * v)
    rings = [0, 20, 40, 60, 80, 100, 120, 140, 160, 180, 196, 210, 222, 232, 242, 254, 268, 284, R]
    radial(b, 0, 0, R, 0, 64, isle, paint, skirt=-32.0, rings=rings)
    # the Great Lake round it, out to the piece's rim (flat blue paint: water)
    na = 64
    for k in range(na):
        a0, a1 = math.tau * k / na, math.tau * (k + 1) / na
        q = [(shore(a0) * 0.9 * math.cos(a0), 0.25, shore(a0) * 0.9 * math.sin(a0)),
             (shore(a1) * 0.9 * math.cos(a1), 0.25, shore(a1) * 0.9 * math.sin(a1)),
             (R * math.cos(a1), 0.25, R * math.sin(a1)), (R * math.cos(a0), 0.25, R * math.sin(a0))]
        b.face(q, PAINT, F.mul(LAKE, 0.96 + 0.06 * (k % 2)), d=(0, 1, 0))
    # the great round hall in the midst, where the lights met: a stepped round, a colonnade under gold, a ribbed silver dome
    import aman_towns as AT
    import city_kit as K
    y0 = isle(0, 0) + LIFT
    for q, (r, h) in enumerate(((52, 1.6), (46, 3.4), (41, 5.2))):
        prism(b, circle(0, 0, r, 24), y0 - 6, y0 + h, WHITE, F.mul(W, 0.92 + 0.03 * q), top_col=F.mul(W, 0.86))
    AT.rotunda(b, 0, 0, y0 + 5.2, 27, 30)
    tip = y0 + 5.2 + 30 + 27 * 1.05
    for q in range(8):                                                       # eight slender towers about it, gold-capped
        x, z = F.P(math.tau * (q + 0.5) / 8, 45)
        cyl(b, x, z, 2.6, y0, y0 + 30, 8, WHITE, W, top=False)
        revolve(b, x, y0 + 30, z, [(2.6, -2), (3.8, 0), (3.8, 1.2), (2.4, 1.6), (2.4, 5), (3.0, 5.4), (1.4, 9), (0, 15)], 8, GOLD, GC)
    # (a crown of light over its lantern: the Lamps' two lights blended)
    revolve(b, 0, tip + 5, 0, [(0, 0), (4.5, 2.5), (5.5, 6), (3.8, 9.5), (0, 13)], 8, GLOW, LAMPLIGHT)
    pave = F.mul(W, 0.84)
    y_ = lambda x, z: isle(x, z) + LIFT                                       # noqa: E731
    K.pave(b, K.arc(0, 0, 84, 0.0, math.tau, 12), 9, y_, pave, WHITE, lift=0.5)
    K.pave(b, [(0, 48), (0, 84)], 14, y_, pave, WHITE, lift=0.55)
    # the mansions round it, facing out over the lake (seven: the text names none), long and round by turns
    for k in range(7):
        a = math.pi / 2 + math.tau * (k + 0.5) / 7
        if abs(math.atan2(math.sin(a - math.pi / 2), math.cos(a - math.pi / 2))) < 0.5:
            a += 0.55                                                       # (the feast lawn, at the front)
        r = 128 + 8 * (k % 2)
        x, z = r * math.cos(a), r * math.sin(a)
        yaw = math.atan2(x, z)                                              # its front, out toward the lake
        K.pave(b, [F.P(yaw, 86), F.P(yaw, r - 12)], 7, y_, pave, WHITE, lift=0.5)
        if k % 3 == 2:
            AT.rotunda(b, x, z, y_(x, z) + 1, 14, 17)
        else:
            AT.great_hall(b, Frame(x, y_(x, z), z, yaw), rng.uniform(38, 46), rng.uniform(20, 23), rng.uniform(14, 17))
        for s in (-1, 1):
            fx, fz = F.P(yaw + s * 0.24, 104)
            K.fountain_(b, fx, y_(fx, fz), fz, 5, AT.VSIL, mat=WHITE)
    # the feast lawn before the great hall: long white tables, gold cups
    for side in (-1, 1):
        for j in range(2):
            x = side * (14 + 18 * j)
            f = Frame(x, isle(x, 80) + LIFT, 80, 0.0)
            obox(b, f, -3.2, 3.2, 0, 2.6, -30, 30, WHITE, W)
            for c in range(7):
                cyl(b, x, 80 - 27 + 9 * c, 0.9, isle(x, 80) + LIFT + 2.6, isle(x, 80) + LIFT + 4.4, 5, GOLD, GC)
    # young trees in blossom over the isle, kept off the halls, the lawn and the path
    for _ in range(90):
        a, r = rng.uniform(0, math.tau), rng.uniform(56, 205)
        x, z = r * math.cos(a), r * math.sin(a)
        if (abs(x) < 46 and z > 40) or (100 < r < 150):
            continue
        if r > shore(math.atan2(z, x)) * 0.86:
            continue
        tree(b, x, isle(x, z), z, rng.uniform(16, 24), rng.uniform(6, 9), BLOSSOM[rng.randrange(len(BLOSSOM))],
             trunk_col=(0.42, 0.33, 0.24), kind=rng.choice(("round", "round", "tall")))
    # a path of white stones down to the landing at the front
    for k in range(14):
        z = 120 + 8.0 * k
        x = 3.0 * math.sin(k * 1.1)
        prism(b, circle(x, z, 3.4, 7, phase=k), isle(x, z) - 2, isle(x, z) + LIFT + 0.5, WHITE, W)
    obox(b, Frame(0, 0, shore(math.pi / 2) * 0.95, 0), -10, 10, -6, 2.2, -6, 12, WHITE, W)   # the landing
    cone(b, -8, shore(math.pi / 2) * 0.95 + 10, 1.0, 2.2, 14, 5, GOLD, GC)
    cone(b, 8, shore(math.pi / 2) * 0.95 + 10, 1.0, 2.2, 14, 5, GOLD, GC)
    return b, (2 * R, 2 * R), 60


CATALOG = [
    ("almaren", almaren, "valar", "landmark", None,
     "Silm 'Of the Beginning of Days': the isle of Almaren in the Great Lake in the midst of the Earth, where the lights "
     "of the Lamps met, first dwelling of the Valar in the Spring of Arda; Tulkas's wedding feast; destroyed when the "
     "Lamps fell. The halls, their number and their shapes are ours. Original design."),
]

if __name__ == "__main__":
    F.CATALOG = CATALOG
    F.main()
