"""Gondor's pieces, round three: the gates of the Rammas Echor (Forannest and the Causeway Forts). Listed in
make_map_free.py; same conventions: real metres, +Y up, the front (outward, away from Minas Tirith) toward +Z, a
base below y=0, at most 4 materials (WHITE, SLATE, PAINT, GRASSP).

Every design is original and drawn from the text only (cited in the docstring and the catalog notes).
"""
import math

from make_map_free import (B, Frame, GRASSP, LIFT, PAINT, SLATE, WHITE, cyl, faded, fbm, field, gable, hip, mul, obox,
                           ribbon)

STONE_C = (0.86, 0.84, 0.8)
ROOF_C = (0.5, 0.54, 0.62)
DARK = (0.08, 0.07, 0.06)


def merlons(b, f, u0, u1, y, w, side, mw=2.2, mh=2.0, gap=1.8, col=STONE_C):
    """Battlements along local X from u0 to u1 on the wall top at height y, on the face at local z = side * w."""
    u = u0 + gap / 2
    while u + mw < u1:
        obox(b, f, u, u + mw, y, y + mh, side * w - 0.6, side * w + 0.6, WHITE, mul(col, 0.97))
        u += mw + gap


def round_tower(b, x, z, r, h, top_col=STONE_C, n=14, crown=True):
    """A round tower of Gondor: a battered foot, a shaft, a corbelled crown with battlements, flat-topped."""
    cyl(b, x, z, r * 1.12, -4, 3.0, n, WHITE, mul(STONE_C, 0.92), top=False)
    cyl(b, x, z, r, 2.9, h, n, WHITE, STONE_C, top=not crown)
    if crown:
        cyl(b, x, z, r + 1.0, h - 0.2, h + 1.6, n, WHITE, mul(STONE_C, 1.02))
        for k in range(n):
            a = math.tau * (k + 0.5) / n
            f = Frame(x + (r + 0.6) * math.sin(a), 0, z + (r + 0.6) * math.cos(a), a)
            obox(b, f, -1.1, 1.1, h + 1.5, h + 3.5, -0.6, 0.6, WHITE, STONE_C)


