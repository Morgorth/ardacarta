"""Númenor's great cities, round two: Armenelos the Golden and Rómenna, the chief haven, rebuilt on the scale of the
greatest realm of Men (Akallabêth: 'the Númenóreans... grew in wealth and power'; their ships went over all the seas,
their armaments the greatest the world had seen). Listed in make_map_numenor.py; same conventions as make_map_free.py:
real metres, +Y up, the front toward +Z, a base below y=0, at most 4 materials a piece.

Every design is original and drawn from the text only (UT 'A Description of Númenor', 'Aldarion and Erendis'; the
Akallabêth); nothing is copied from maps, films, games or paintings.
"""
import math

from make_map_free import (B, Frame, GOLD, GRASSP, LIFT, PAINT, SLATE, WHITE, beam, circle, cone, cyl, faded, fbm,
                           field, frustum, gable, hip, house2, ico, mul, obox, path_wall, prism, revolve, ribbon, smooth,
                           tree)
from numenor_pieces import DARK, GC, GREENS, OAKS, RC, SEA, W, _paint, _sea, dome, white_tree  # noqa: F401

# A city of many stones, not one: white, cream and warm grey walls; roofs of deep blue-grey slate, of gold, of green
# copper. (All white walls and pale roofs read as one bleached disc from afar.)
WALLS = [W, W, (0.9, 0.86, 0.78), (0.86, 0.83, 0.77), (0.92, 0.9, 0.84)]
SLATES = [(0.42, 0.47, 0.56), (0.36, 0.41, 0.5), (0.48, 0.52, 0.6), (0.4, 0.44, 0.48)]
COPPER = (0.34, 0.58, 0.52)
PAVE = (0.5, 0.47, 0.41)
LAWN = (0.62, 0.74, 0.46)


# ============================================================ Armenelos
AR_R, AR_H = 560.0, 70.0
BANDS = [(0.22, 1.0), (0.45, 0.74), (0.70, 0.46), (0.95, 0.16)]      # (outer edge as r/R, height as a share of H)


# ============================================================ Rómenna
