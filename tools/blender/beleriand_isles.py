"""Beleriand hero pieces: Tol Sirion's tower (Minas Tirith of Finrod) and Hírilorn, the great beech of Neldoreth.
Listed in make_map_beleriand.py; same conventions as make_map_free.py."""
import math

from mathutils import Vector

from make_map_free import (B, Elf, Frame, GRASSP, LIFT, PAINT, WHITE, bole, cone, cyl, elf_hall, elf_house, elf_tower,
                           faded, fbm, field, ico, mul, obox, path_wall, smooth, tree)

NOLDOR = dict(wall_col=(0.9, 0.89, 0.86), roof_col=(0.2, 0.25, 0.25), terrace_col=(0.74, 0.73, 0.7))


def hirilorn():
    """Silm ch. 19 'Of Beren and Lúthien': Hírilorn, the greatest of the beeches of Neldoreth, whose bole divided
    into three trunks near the ground, smooth and grey; high among its boughs Thingol had a house of wood built, and
    Lúthien was kept there, the ladders taken away. A glade of beech-forest about the tree. Original design."""
    b = B(9202)
    rng = b.rng
    E = 120.0

    def raw(x, z):
        return 2 + 3 * fbm(x, z, 40, 3, 1.0) * smooth(30, 90, math.hypot(x, z))
    ground = faded(raw, -E, E, -E, E, 30)

    def paint(x, z, y, n):
        v = 0.9 + 0.12 * fbm(x, z, 20, 3, 2.0)
        leafy = fbm(x, z, 12, 2, 5.0) > 0.25
        return GRASSP, mul((0.86, 0.74, 0.46) if leafy else (0.68, 0.8, 0.5), v)      # beech-mast and grass
    field(b, -E, E, -E, E, 30, 30, ground, paint, jitter=0.2)
    BARK = (0.62, 0.62, 0.6)
    y0 = ground(0, 0) + LIFT - 3
    bole(b, Vector((0, y0, 0)), Vector((0, y0 + 14, 0)), 9.0, 7.5, PAINT, BARK, n=9)
    tops = []
    for k in range(3):                                                    # the three trunks
        a = math.tau * k / 3 + 0.3
        p1 = Vector((math.cos(a) * 20, y0 + 66 + 5 * k, math.sin(a) * 20))
        bole(b, Vector((math.cos(a) * 3, y0 + 12, math.sin(a) * 3)), p1, 4.6, 2.6, PAINT, BARK, n=7)
        tops.append(p1)
        for j in range(3):                                                # boughs
            c = a + (j - 1) * 0.9
            q = p1 + Vector((math.cos(c) * 16, 4 + 3 * j, math.sin(c) * 16))
            bole(b, p1 - Vector((0, 8, 0)), q, 1.9, 0.9, PAINT, BARK, n=5)
    # the crown: great faceted masses of beech leaves
    GREEN = [(0.62, 0.74, 0.34), (0.58, 0.72, 0.32), (0.66, 0.76, 0.36), (0.56, 0.68, 0.3)]
    for k in range(30):
        a = rng.uniform(0, math.tau)
        r = rng.uniform(0, 32)
        c = Vector((math.cos(a) * r, y0 + 82 + rng.uniform(-4, 18) - r * 0.2, math.sin(a) * r))
        if c.z > 10 and c.y < y0 + 94:
            c.y = y0 + 94                                                  # keep the house's side open
        ico(b, c, rng.uniform(13, 19), PAINT, rng.choice(GREEN), squash=(1, 0.75, 1), sub=1, jitter=0.15)
    # Lúthien's house in the boughs: a little timber house on a platform among the three trunks, half out of the
    # leaves on the south side
    hy = y0 + 58
    HZ = 30
    obox(b, Frame(0, hy, HZ, 0), -14, 14, -1.4, 0, -12, 12, PAINT, (0.48, 0.36, 0.24))
    for sx in (-12, 12):                                                   # struts down to the trunks
        bole(b, Vector((sx, hy - 1, HZ + 8)), Vector((sx * 0.5, hy - 22, 8)), 0.9, 0.9, PAINT, (0.44, 0.33, 0.22), n=5)
    from make_map_free import gable
    gable(b, Frame(0, hy, HZ, math.pi / 2), 12, 16, 8, 40, PAINT, PAINT, (0.7, 0.55, 0.38), (0.36, 0.48, 0.3),
          over=1.2, base=0)
    obox(b, Frame(0, hy + 2, HZ + 6.2, 0), -1.6, 1.6, 0, 3, -0.1, 0.1, PAINT, (1.0, 0.86, 0.5))     # a lit window
    # the beech glade round about
    for _ in range(60):
        x, z = rng.uniform(-E + 10, E - 10), rng.uniform(-E + 10, E - 10)
        if math.hypot(x, z) < 62:
            continue
        tree(b, x, ground(x, z), z, rng.uniform(18, 26), rng.uniform(6, 9), rng.choice(GREEN), kind="round")
    return b, (240, 240), 130
