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


def rammas_gate():
    """RotK V-1, V-4: a gate in the Rammas Echor, the out-wall of the Pelennor, 'ten leagues' round: the wall's
    stretch here, its battlements, square towers along it; the gate-house where the road passes through, two great
    round towers either side of the arch and its dark doors, the wall-walk over it; inside, the fort that guards it
    (the Causeway Forts on the road from Osgiliath, Forannest the North Gate on the road from Anórien): a square keep
    under slate, barracks and stables either side of the road, the Stewards' banner. The wall runs on as
    the map's own (walls.js). Original design."""
    b = B(861)
    rng = b.rng
    E = 150.0

    def raw(x, z):
        return 0.8 * fbm(x, z, 60, 3, 2.0) - 0.3
    ground = faded(raw, -E, E, -E, E, 30)
    field(b, -E, E, -E, E, 20, 20, ground,
          lambda x, z, y, n: (GRASSP, mul((0.6, 0.7, 0.4), 0.9 + 0.12 * fbm(x, z, 30, 3, 4.0))))
    H, T = 12.5, 4.2                                         # the wall's height, half its thickness
    wf = Frame(0, 0, 0, 0)
    for s in (-1, 1):                                        # the wall either side of the gate-house
        u0, u1 = (20, 104) if s > 0 else (-104, -20)   # (the map's own wall takes over beyond)
        obox(b, wf, u0, u1, -4, H, -T, T, WHITE, STONE_C)
        merlons(b, wf, u0, u1, H, T, 1)
        merlons(b, wf, u0, u1, H, T, -1, mw=1.6, mh=1.1, gap=4.0)
        for u in (s * 62, s * 98):                           # square towers astride it
            obox(b, Frame(u, 0, 0, 0), -7, 7, -4, H + 8, -8, 8, WHITE, mul(STONE_C, 1.02))
            merlons(b, Frame(u, 0, 0, 0), -7, 7, H + 8, 8, 1, mw=2.0, gap=1.6)
            merlons(b, Frame(u, 0, 0, 0), -7, 7, H + 8, 8, -1, mw=2.0, gap=1.6)
    # the gate-house: the arch's block between two great round towers, doors on both faces, the wall-walk over it
    obox(b, wf, -20, 20, -4, H + 4.5, -9, 9, WHITE, mul(STONE_C, 1.03))
    merlons(b, wf, -20, 20, H + 4.5, 9, 1)
    merlons(b, wf, -20, 20, H + 4.5, 9, -1)
    for side in (-1, 1):
        n = 9
        arch = [(-4.5, 0)] + [(4.5 * math.cos(math.pi * (1 - k / n)), 8 + 4.5 * math.sin(math.pi * k / n)) for k in range(n + 1)] + [(4.5, 0)]
        b.face([(u, LIFT + v, side * 9.08) for u, v in arch], PAINT, DARK, d=(0, 0, side))
        b.face([(u * 1.25, LIFT + v * 1.06 - 0.2, side * 9.04) for u, v in arch], WHITE, mul(STONE_C, 0.8), d=(0, 0, side))
    for s in (-1, 1):
        round_tower(b, s * 24, 4, 11, H + 13)
        obox(b, Frame(s * 24, 0, 4, 0), -1.0, 1.0, H + 7, H + 9.5, 10.9, 11.3, PAINT, DARK)     # slit windows
    # the Stewards' banner over the gate, white without charge (RotK V-1, App. A)
    from make_map_free import beam
    beam(b, (24, H + 15, 4), (24, H + 33, 4), 0.4, PAINT, (0.3, 0.26, 0.22))
    b.face([(24.2, H + 32.6, 4), (24.2, H + 25.6, 4), (24.2, H + 26.6, 15), (24.2, H + 32.6, 15)], PAINT, (0.92, 0.9, 0.86),
           d=(1, 0, 0))
    b.face([(23.8, H + 32.6, 4), (23.8, H + 25.6, 4), (23.8, H + 26.6, 15), (23.8, H + 32.6, 15)], PAINT, (0.92, 0.9, 0.86),
           d=(-1, 0, 0))
    # the road through, and the fort within (-Z): a square keep, barracks and stables, a walled yard
    ribbon(b, [(0, 46), (0, -40), (3, -126)], 10, ground, PAINT, (0.62, 0.56, 0.46), lift=0.5, step=10)   # (the map's road beyond)
    kf = Frame(-44, 0, -52, 0)
    obox(b, kf, -12, 12, -4, 26, -12, 12, WHITE, STONE_C, top=False)
    hip(b, kf, 24, 24, 26, 38, SLATE, ROOF_C)
    for u in (-6, 0, 6):
        obox(b, kf, u - 0.8, u + 0.8, 17, 20.5, 12.0, 12.2, PAINT, DARK)
    for x, z, yaw, w, d in ((26, -40, 0.0, 12, 34), (-30, -100, math.pi / 2, 11, 30), (34, -96, math.pi / 2, 11, 26)):
        gable(b, Frame(x, 0, z, yaw), w, d, 6.5, 38, WHITE, SLATE, STONE_C, ROOF_C)
    yard = [(-64, -10), (-64, -128), (60, -128), (60, -10)]
    for (ax, az), (bx, bz) in zip(yard[:-1], yard[1:]):
        if ax == bx:
            obox(b, Frame(ax, 0, (az + bz) / 2, 0), -1.4, 1.4, -2, 5, -abs(bz - az) / 2, abs(bz - az) / 2, WHITE, mul(STONE_C, 0.95))
        else:
            for u0, u1 in ((min(ax, bx), -6), (6, max(ax, bx))):
                obox(b, Frame(0, 0, az, 0), u0, u1, -2, 5, -1.4, 1.4, WHITE, mul(STONE_C, 0.95))
    # a few trees by the road outside, the Pelennor's farmland within
    from make_map_free import tree, GREENS
    for x, z in ((-40, 60), (46, 80), (-90, 110), (100, 50), (-110, -60), (110, -50)):
        tree(b, x, ground(x, z) + LIFT, z, rng.uniform(10, 14), rng.uniform(4, 5.5), rng.choice(GREENS))
    return b, (300, 300), 44
