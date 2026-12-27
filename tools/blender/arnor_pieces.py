"""The realms in their days of power, for the political map of the Third Age (client/src/atlas/period.js): the cities
of Arnor and Osgiliath standing whole, before the ruin the atlas's own pieces show. Listed in make_map_free.py; same
conventions: real metres, +Y up, the front toward +Z, a base below y=0, at most 4 materials (WHITE, SLATE, PAINT,
GRASSP).

Each keeps the layout of its ruin in make_map_shadow.py (the same walls, towers, courts and streets, where the ruin
has them), so the whole city stands on the ground the map levelled for the ruin, and the one becomes the other.

Every design is original and drawn from the text only (cited in the docstrings and the catalog notes); nothing is
copied from maps, films, games or paintings.
"""
import math
import random

from make_map_free import (B, Frame, GRASSP, LIFT, PAINT, SLATE, WHITE, cone, cyl, faded, fbm, field, gable, house2,
                           mul, obox, path_wall, prism, radial, ribbon, smooth, tree)
from make_map_shadow import nz
from numenor_pieces import dome  # noqa: F401

TAU = math.tau
# The Dúnedain of the North built as their kin in the South, in grey-white stone under blue-grey slate (a few roofs
# of dark red tile); a little greyer than the white of Gondor, so the two read apart on the map.
ST = (0.86, 0.84, 0.79)
STONES = [ST, ST, (0.82, 0.8, 0.75), (0.88, 0.86, 0.81), (0.8, 0.79, 0.76)]
SLATES = [(0.42, 0.47, 0.56), (0.36, 0.41, 0.5), (0.48, 0.52, 0.6), (0.4, 0.44, 0.48), (0.56, 0.34, 0.27)]
RC = (0.44, 0.49, 0.58)
DARK = (0.07, 0.06, 0.05)
PAVE = (0.62, 0.6, 0.55)
LAWN = (0.62, 0.74, 0.46)
WATER = (0.16, 0.34, 0.42)
GREENS = [(0.36, 0.52, 0.24), (0.30, 0.46, 0.22), (0.42, 0.56, 0.26), (0.27, 0.42, 0.25)]
BANNER = (0.1, 0.13, 0.28)             # the kings' banner, a field of deep blue (the stars of Elendil are too small)


def house(b, x, y, z, yaw, w, d, h, rng):
    """A town-house of the Dúnedain: grey-white walls, a steep roof of slate (now and then of red tile), gabled or
    hipped, a row of dark windows under the eaves on its street face."""
    f = Frame(x, y, z, yaw)
    house2(b, f, w, d, h, rng.choice([36, 40, 44]), WHITE, SLATE, rng.choice(STONES),
           mul(rng.choice(SLATES), rng.uniform(0.92, 1.06)), hipped=rng.random() < 0.4)
    if h > 9:
        n = max(1, int(w / 6))
        for k in range(n):
            u = -w / 2 + (k + 0.5) * w / n
            obox(b, f, u - 0.7, u + 0.7, h - 3.6, h - 1.8, d / 2, d / 2 + 0.08, PAINT, DARK)


def banner(b, x, y, z, h=12.0, yaw=0.0):
    """A banner on a staff: the kings' deep blue."""
    cyl(b, x, z, 0.45, y, y + h, 5, PAINT, (0.35, 0.3, 0.25), top=False)
    f = Frame(x, y + h, z, yaw)
    q = [f(0, -0.6, 0.3), f(8, -0.9, 0.3), f(8, -5.0, 0.3), f(0, -5.6, 0.3)]
    b.face(q, PAINT, BANNER, d=tuple(f.Z))
    b.face(q[::-1], PAINT, mul(BANNER, 0.8), d=tuple(-f.Z))


def lawn(c=LAWN):
    def paint(x, z, y, n):
        return GRASSP, mul(c, 0.86 + 0.14 * fbm(x, z, 50))
    return paint


# ============================================================ Amon Sûl
