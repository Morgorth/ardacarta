"""Gondolin, the hidden city on Amon Gwareth in Tumladen (Silm ch. 15, 23; UT 'Of Tuor and his Coming to Gondolin').

A hero piece for make_map_beleriand.py, in make_map_free.py's elven kit. Original design, drawn from the text only:
the steep rocky hill standing alone in the flat green plain; white walls along its rim, the great stair climbing a
spur of the hill to the gate (+Z); streets of white houses with blue-grey roofs rising in rings to the summit; the
King's tower, tall, white and spired, and the King's house on the high square, with the fountains and the images of
the Two Trees (Glingal of gold, Belthil of silver) before it; many towers about the walls.
"""
import math

from make_map_free import (B, Elf, Frame, GOLD, GRASSP, LIFT, PAINT, WHITE, cone, cyl, elf_hall, elf_house,  # noqa: F401
                           elf_rotunda, elf_tower, faded, fbm, field, hip, mul, obox, path_wall, ribbon, smooth, tree)

# The Noldor's palette (as make_map_beleriand.NOLDOR): pale stone, roofs of blue-grey slate kept no bluer than green.
WALL = (0.93, 0.92, 0.89)
ROOFS = [(0.28, 0.35, 0.35), (0.33, 0.4, 0.4), (0.25, 0.31, 0.32), (0.36, 0.42, 0.41)]
GRASS = [(0.36, 0.52, 0.24), (0.30, 0.46, 0.22), (0.42, 0.56, 0.26)]

E = 420.0              # half the piece: the lawn of Tumladen out to 840 m across
TOP = 78.0             # the rim of the hill (m above the plain), the city wall on it
CROWN = 46.0           # the summit's rise above the rim, the King's square on it
STAIR_LEN = 128.0      # the spur the great stair climbs, from the plain to the gate


def rim_r(a):
    """The hill's rim radius (m) at bearing a (from +Z toward +X): an uneven oval, a little broader east-west."""
    return 192.0 * (1 + 0.06 * math.sin(3 * a + 0.7) + 0.035 * math.sin(5 * a + 1.9))


def _polar(x, z):
    a = math.atan2(x / 1.08, z)
    return a, math.hypot(x / 1.08, z) / rim_r(a)


GATE_Z = rim_r(0.0) * 0.97


def raw(x, z):
    a, t = _polar(x, z)
    lawn = 1.0 + 0.5 * fbm(x, z, 60, 2, 7.0)
    if t <= 1.0:
        y = TOP + CROWN * (1 - t * t) ** 1.2
    else:
        # sheer rocky flanks falling to a skirt of scree and grass
        f = 1 - smooth(1.0, 1.4, t)
        y = lawn + (TOP - lawn) * f ** 1.7 + 5 * fbm(x, z, 22, 3, 3.0) * f * (1 - f) * 4
    # the spur the great stair climbs, from the gate down to the plain (+Z)
    if z > GATE_Z - 6 and abs(x) < 34:
        u = (z - GATE_Z) / STAIR_LEN
        spur = TOP + 1 - (TOP + 1 - lawn) * min(max(u, 0.0), 1.0) ** 1.05
        side = 1 - smooth(9, 30, abs(x))
        y = max(y, lawn + (spur - lawn) * side) if u < 1.02 else y
    return max(y, lawn)


ground = faded(raw, -E, E, -E, E, 70)


