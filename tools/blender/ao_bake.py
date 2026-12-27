"""Contact shading baked into the miniatures' vertex colours.

Every face corner looks out over a hemisphere of rays; where walls, eaves and neighbours stand near, it darkens and
warms a little (light bounced off stone, not the sky's blue). It costs the map nothing (the pieces carry vertex colours
already) and it is all the shading a phone has, since the Light tier draws no shadows (docs/PERFORMANCE.md).

Triangles (rock, foliage) take one value for the whole facet, so they keep the board-game look, rolling ground one a
point, so a shadow does not break into teeth; quads
and larger faces (walls, roofs, pavements) take one a corner, so a wall darkens toward its foot.
"""
import math

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def _dirs(n):
    """Cosine-weighted directions about +Z (Fibonacci spiral)."""
    out = []
    for i in range(n):
        u = (i + 0.5) / n
        r, a = math.sqrt(u), i * 2.399963
        out.append((r * math.cos(a), r * math.sin(a), math.sqrt(1 - u)))
    return out


def bake(V, F, C, reach=30.0, strength=0.8, rays=14, skip=None):
    """New per-vertex colours for faces that own their vertices. `reach`: how far (m) a neighbour shades;
    `skip(face index)`: faces left as they are (glass, water, light: the client knows them by their exact colour)."""
    tree = BVHTree.FromPolygons([tuple(v) for v in V], F, epsilon=0.0)
    D = _dirs(rays)
    out = list(C)
    cast = tree.ray_cast
    seen, UP = {}, Vector((0, 1.0, 0))
    WU = [Vector((d[0], d[2], d[1])) for d in D]
    for fi, f in enumerate(F):
        if skip is not None and skip(fi):
            continue
        P = [V[i] for i in f]
        n = Vector((0, 0, 0))
        for i in range(len(P)):                                   # (Newell)
            a, e = P[i], P[(i + 1) % len(P)]
            n.x += (a.y - e.y) * (a.z + e.z)
            n.y += (a.z - e.z) * (a.x + e.x)
            n.z += (a.x - e.x) * (a.y + e.y)
        if n.length < 1e-9:
            continue
        n.normalize()
        t = n.cross(Vector((0, 1, 0)) if abs(n.y) < 0.9 else Vector((1, 0, 0))).normalized()
        s = n.cross(t)
        W = [t * d[0] + s * d[1] + n * d[2] for d in D]
        cen = sum(P, Vector()) / len(P)
        off = 1.0 if n.y > 0.93 else 0.12                         # (a pavement laid over the ground does not shade it)

        up = len(f) == 3 and n.y > 0.72                           # rolling ground: one value a point, the same for every facet there
        if up:
            key = [(round(p.x, 1), round(p.y, 1), round(p.z, 1)) for p in P]
            ks = []
            for q, p in zip(key, P):
                if q not in seen:
                    o, tot = p + UP, 0.0
                    for w in WU:
                        hit = cast(o, w, reach)
                        if hit[0] is not None:
                            tot += (1.0 - 0.75 * hit[3] / reach) if hit[1].dot(w) < 0 else INSIDE
                    seen[q] = tot / rays
                ks.append(seen[q])

        def occ(p):
            o, tot = p + n * off, 0.0
            for w in W:
                hit = cast(o, w, reach)
                if hit[0] is not None:
                    tot += (1.0 - 0.75 * hit[3] / reach) if hit[1].dot(w) < 0 else INSIDE
            # (the ground under the piece: the lower half of the view from a wall, near its foot)
            return tot / rays
        if up:
            pass
        elif len(f) == 3:
            k = occ(cen)
            ks = (k, k, k)
        else:
            ks = [occ(p.lerp(cen, 0.1)) for p in P]
        for i, k in zip(f, ks):
            m = 1.0 - strength * k
            r, g, b = C[i]
            out[i] = (r * m ** 0.84, g * m ** 0.96, b * m ** 1.12)
    return out


INSIDE = 0.45      # a ray that starts under a house (a square's paving runs on beneath it) counts as half shade

GLASS = (0.13, 0.16, 0.21)
PANE = (0.98, 0.86, 0.5)


def special(c, ny):
    """Colours the client reads as something else than paint: lit panes, dark glass, water, falls, foam."""
    r, g, b = c
    if max(abs(r - GLASS[0]), abs(g - GLASS[1]), abs(b - GLASS[2])) < 0.03:
        return True
    if max(abs(r - PANE[0]), abs(g - PANE[1]), abs(b - PANE[2])) < 0.03:
        return True
    if b - r > 0.12 and ny > 0.85:
        return True
    return b - r > 0.04 and b > 0.7 or (r > 0.88 and b >= r - 0.005)
