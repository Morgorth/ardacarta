"""Compile an elevation model from vector sources.

Inputs (all filtered to the snapshot date):
  land/    kind=land      Polygon   the dry land of the epoch
  relief/  kind=ridge     LineString crest_m, width_km, [style], [widths_km: one per vertex]
           kind=peak      Point      elevation_m, radius_km, [dominant: the highest point of its neighbourhood]
           kind=cleft     LineString width_km (its floor), wall_km: a pass cut clean through the mountains
           kind=hills     Polygon    relief_m, [style: rolling (default) | rugged], [hill_km: rolling spacing, 9]
           kind=plateau   Polygon    base_m, [edge_km]
  hydro/   kind=river     LineString drawn from source to mouth; [valley_km]
           kind=lake      Polygon    [surface_m]

Output: float32 elevation in metres (sea floor negative) plus masks.
The algorithm is deliberately simple and fully deterministic: improving it
(erosion, ML detail synthesis) never requires changing the sources.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from scipy import ndimage

from . import noise
from .grid import Grid, geom_to_px
from .raster import line_mask, line_values, polygon_mask
from .sources import at, load_layer, of_kind

# Scales noise to ~unit standard deviation (measured once; fixed so every grid agrees).
WOBBLE_GAIN = 6.1

STYLE = {
    # crest noise mix: (floor, amplitude) applied to ridged noise in [0,1]
    "alpine":   (0.40, 0.85),
    "worn":     (0.55, 0.45),   # old, rounded ranges such as the Blue Mountains
    "volcanic": (0.50, 0.60),
    "hills":    (0.50, 0.50),
}


@dataclass
class TerrainResult:
    elevation: np.ndarray   # metres, sea floor negative, lakes at surface level
    land: np.ndarray        # bool
    water: np.ndarray       # bool: sea, lakes and river channels
    river: np.ndarray       # bool: river channel pixels
    stats: dict
    lake: np.ndarray | None = None   # bool: lake pixels (rivers may run through them)


def _crop(bounds, shape, margin):
    (c0, r0, c1, r1), (h, w) = bounds, shape
    return (max(0, int(math.floor(r0 - margin))), min(h, int(math.ceil(r1 + margin)) + 1),
            max(0, int(math.floor(c0 - margin))), min(w, int(math.ceil(c1 + margin)) + 1))


def _px_bounds(geom_px):
    pts = np.array(list(_iter_pts(geom_px["coordinates"])))
    return pts[:, 0].min(), pts[:, 1].min(), pts[:, 0].max(), pts[:, 1].max()


def _iter_pts(c):
    if isinstance(c[0], (int, float)):
        yield c
    else:
        for x in c:
            yield from _iter_pts(x)


def _densify(coords, step=1.0):
    out = [coords[0]]
    for (x0, y0), (x1, y1) in zip(coords[:-1], coords[1:]):
        n = max(1, int(math.hypot(x1 - x0, y1 - y0) / step))
        for i in range(1, n + 1):
            out.append([x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n])
    return out


def build(grid: Grid, when: str, seed: int = 1, plains: float = 1.0) -> TerrainResult:
    """`plains` scales the small rolls of open country (the 4 and 18 km noise): below 1 the
    lowlands lie flatter, so the mountains rise from them more sharply. The broad swells,
    hills, plateaus, ranges and river valleys are not affected."""
    shape = grid.shape
    km = grid.res / 1000.0
    land_f = at(load_layer("land"), when)
    relief = at(load_layer("relief"), when)
    hydro = at(load_layer("hydro"), when)

    # 1. Land and sea, with a gentle rise inland and a continental shelf offshore.
    # Distance to the coast comes from a continental context grid, so a small
    # regional build knows how far away the sea really is.
    signed = _signed_coast_km(grid, when, land_f)
    # Roughen sketched coastlines: perturb the signed distance to the drawn
    # coast with noise, so straight segments become bays and headlands
    # without moving the coast more than ~COAST_KM.
    COAST_KM = 9.0
    wobble = noise.fbm(grid, 45.0, 5, 0.55, seed + 7) * WOBBLE_GAIN
    # A land feature may tone its own coast's roughening down (`coast_wobble`, a fraction): Númenor's coasts were
    # drawn bay by bay from the text, and the full noise (tens of km) sealed its firths and narrow bays.
    for f in of_kind(land_f, "land"):
        k = f["properties"].get("coast_wobble")
        if k is None:
            continue
        m = polygon_mask([geom_to_px(f["geometry"], grid)], shape).astype(np.float32)
        m = ndimage.gaussian_filter(ndimage.maximum_filter(m, size=max(3, int(60 / km))), sigma=max(1.0, 20 / km))
        wobble = wobble * (1 - (1 - float(k)) * np.clip(m * 2, 0, 1))
    s2 = signed + COAST_KM * wobble
    land = (s2 > 0) | (signed > COAST_KM * 1.6)
    d_land = np.where(land, np.maximum(s2, 0.0), 0.0)
    d_sea = np.where(land, 0.0, np.maximum(-s2, 0.0))
    base = np.where(land,
                    8.0 + 260.0 * (1 - np.exp(-d_land / 220.0)),
                    -(20.0 + 3800.0 * (1 - np.exp(-d_sea / 140.0)))).astype(np.float32)
    coast_fade = np.clip(d_land / 25.0, 0, 1)
    base += land * coast_fade * 90.0 * noise.fbm(grid, 250.0, 6, 0.55, seed)
    base += land * coast_fade * 95.0 * plains * noise.fbm(grid, 18.0, None, 0.55, seed + 3)   # rolling country
    # Broad swells and vales (tens of km) inland: the rise and fall of open country that
    # shows in shaded relief from afar (without it the lowlands read as a flat sheet).
    inland = np.clip(d_land / 60.0, 0, 1)
    base += land * inland * 130.0 * noise.fbm(grid, 60.0, None, 0.55, seed + 31)
    # Landscape-scale detail (1-5 km knolls and swales). Invisible on the continental
    # grid, it gives regional builds something for erosion to work on.
    base += land * coast_fade * 22.0 * 6.0 * plains * noise.fbm(grid, 4.0, None, 0.6, seed + 21)
    base = np.where(land, np.maximum(base, 2.0), base)

    # 2. Plateaus and basins replace the base level, blended across their edge.
    for f in of_kind(relief, "plateau"):
        p = f["properties"]
        soft = _soft_mask(geom_to_px(f["geometry"], grid), shape, max(1.0, p.get("edge_km", 30) / km / 2))
        if soft is None:
            continue
        sl, m = soft
        base[sl] = np.where(land[sl], base[sl] * (1 - m) + float(p["base_m"]) * m, base[sl])

    # 3. Mountain ranges along ridge lines; the highest range wins where they meet.
    rn = noise.ridged(grid, 60.0, None, seed + 1)
    mountains = np.zeros(shape, dtype=np.float32)
    for f in of_kind(relief, "ridge"):
        p = f["properties"]
        g = geom_to_px(f["geometry"], grid)
        # Half-width of the range: one value, or one per vertex (a LineString only)
        # interpolated along the crest, so a range can narrow where a valley opens.
        widths = p.get("widths_km") if g["type"] == "LineString" else None
        width_px = float(max(widths) if widths else p["width_km"]) / km
        r0, r1, c0, c1 = _crop(_px_bounds(g), shape, width_px + 2)
        if r1 <= r0 or c1 <= c0:
            continue
        parts = [g["coordinates"]] if g["type"] == "LineString" else g["coordinates"]
        if widths:
            d, wpx = _dist_to_polyline(parts[0], r0, r1, c0, c1, [float(w) / km for w in widths])
            t = np.clip(d / np.maximum(wpx, 1e-3), 0, 1)
        else:
            d = np.min([_dist_to_polyline(pp, r0, r1, c0, c1) for pp in parts], axis=0)
            t = np.clip(d / width_px, 0, 1)
        profile = 0.5 * (1 + np.cos(np.pi * t))
        floor, amp = STYLE.get(p.get("style", "alpine"), STYLE["alpine"])
        crag = rn[r0:r1, c0:c1]
        wk = float(max(widths) if widths else p["width_km"])
        if wk < 20:
            # Narrow ridges and spurs need crags at their own scale, not the 60 km one.
            local = noise.ridged(grid.window(r0, r1, c0, c1), max(3.0, wk * 1.3), None, seed + 17)
            crag = 0.35 * crag + 0.65 * local
            profile = profile ** 0.8
        h = float(p["crest_m"]) * profile * (floor + amp * crag * 1.6)
        mountains[r0:r1, c0:c1] = np.maximum(mountains[r0:r1, c0:c1], h)

    # 4. Hills inside polygons. Downs ("rolling", the default) are rounded hills some 9 km
    # apart; "rugged" hill country (Emyn Muil, the Ettenmoors) is a maze of sharp ridges
    # and gullies. A broad swell varies the height across the area. Individual hills are
    # what make a hill country read as one, from close in and from afar.
    hills = np.zeros(shape, dtype=np.float32)
    hill_mask = np.zeros(shape, dtype=np.float32)
    feats_h = of_kind(relief, "hills")
    if feats_h:
        hn = (noise.fbm(grid, 25.0, None, 0.6, seed + 2) + 1) / 2
        roll = np.clip((noise.fbm(grid, 9.0, None, 0.5, seed + 41) + 1) / 2, 0, 1)
        rug = noise.ridged(grid, 6.0, None, seed + 43)
        rolls = {9.0: roll}
        for f in feats_h:
            p = f["properties"]
            # (`hill_km`: the rolling hills' spacing, 9 km by default; the Shire's are closer, so its country reads as
            # rolling from close in, not as a plain with a few broad swells)
            hk = float(p.get("hill_km", 9.0))
            if hk not in rolls:
                rolls[hk] = np.clip((noise.fbm(grid, hk, None, 0.5, seed + 41) + 1) / 2, 0, 1)
            soft = _soft_mask(geom_to_px(f["geometry"], grid), shape, max(1.0, 8.0 / km))
            if soft is None:
                continue
            sl, m = soft
            form = 0.15 + 0.85 * rug[sl] ** 1.3 if p.get("style") == "rugged" else 0.12 + 0.88 * rolls[hk][sl] ** 1.4
            hills[sl] = np.maximum(hills[sl], float(p["relief_m"]) * 1.35 * m * (0.45 + 0.55 * hn[sl]) * form)
            hill_mask[sl] = np.maximum(hill_mask[sl], m)

    # 4b. Clefts: a pass cut clean through a range down to the base level (the Calacirya), flat-floored between
    # steep walls. A landform drawn from the text: erosion makes valleys, never a gate through a mountain wall.
    for f in of_kind(relief, "cleft"):
        p = f["properties"]
        g = geom_to_px(f["geometry"], grid)
        half, wall = float(p.get("width_km", 8)) / 2 / km, max(float(p.get("wall_km", 6)) / km, 1e-3)
        r0, r1, c0, c1 = _crop(_px_bounds(g), shape, half + wall + 2)
        if r1 <= r0 or c1 <= c0:
            continue
        s = np.clip((_dist_to_polyline(g["coordinates"], r0, r1, c0, c1) - half) / wall, 0, 1)
        s = s * s * (3 - 2 * s)
        mountains[r0:r1, c0:c1] *= s
        hills[r0:r1, c0:c1] *= s

    elev = base + land * (mountains + hills)

    # 5. Named peaks reach their stated height, with a cone-shaped shoulder.
    for f in of_kind(relief, "peak"):
        p = f["properties"]
        cx, cy = grid.lonlat_to_px(*f["geometry"]["coordinates"][:2])
        if not (0 <= cx < shape[1] and 0 <= cy < shape[0]):
            continue   # summit outside this grid (regional builds): its height can't be anchored here
        rad = float(p.get("radius_km", 12)) / km
        r0, r1, c0, c1 = _crop((cx, cy, cx, cy), shape, rad * 3)
        yy, xx = np.mgrid[r0:r1, c0:c1]
        dd = np.hypot(xx + 0.5 - cx, yy + 0.5 - cy) / rad
        prof = np.exp(-dd ** 1.5)                    # steeper than a Gaussian: a peak, not a dome
        local = elev[r0:r1, c0:c1]
        top = float(p["elevation_m"])
        lift = max(0.0, top - float(local[int(np.clip(cy - r0, 0, r1 - r0 - 1)), int(np.clip(cx - c0, 0, c1 - c0 - 1))]))
        # Crags and buttresses on the flanks, fading out at the summit so it keeps its stated height.
        crag = noise.ridged(grid.window(r0, r1, c0, c1), max(2.0, float(p.get("radius_km", 12)) * 0.7), None, seed + 23)
        flank = np.clip(dd / 0.35, 0, 1) * prof
        if p.get("dominant"):
            # The highest point of its neighbourhood (Taniquetil): the ground is drawn up toward the summit, each
            # cell by its own shortfall, instead of lifted with it, so no crag of the range it stands in overtops
            # it. (A lifted peak adds the summit's shortfall everywhere: where the range's own crest runs higher
            # than at the summit's cell, the sum passes the stated height.)
            short = np.maximum(top - local, 0.0)
            reach = prof * (1 - np.clip((dd - 2.0) / 1.0, 0, 1) ** 2)      # (nothing at the window's edge, 3 radii out)
            elev[r0:r1, c0:c1] = local + short * reach + 0.55 * short * flank * 2 * (1 - prof) * (crag - 0.45) * (reach > 0)
            continue
        elev[r0:r1, c0:c1] = local + lift * prof + 0.55 * lift * flank * (crag - 0.45)

    # 6. Rivers: burn a monotonic profile from source to mouth, then carve valleys.
    river_lines = []
    for f in of_kind(hydro, "river"):
        g = geom_to_px(f["geometry"], grid)
        parts = [g["coordinates"]] if g["type"] == "LineString" else g["coordinates"]
        for coords in parts:
            pts = np.array(_densify(coords, 1.0))
            inside = (pts[:, 0] >= 0) & (pts[:, 0] < shape[1]) & (pts[:, 1] >= 0) & (pts[:, 1] < shape[0])
            if inside.sum() < 2:
                continue
            pts = pts[inside]
            cols, rows = pts[:, 0].astype(int), pts[:, 1].astype(int)
            z = np.minimum.accumulate(ndimage.gaussian_filter1d(elev[rows, cols], 3)) - 4.0
            z = np.maximum(z, 0.5)
            river_lines.append((pts.tolist(), list(z), float(f["properties"].get("valley_km", 10))))
    river = np.zeros(shape, dtype=bool)
    if river_lines:
        zr, river = line_values([(p, z) for p, z, _ in river_lines], shape)
        vr, _ = line_values([(p, [v] * len(p)) for p, _, v in river_lines], shape)
        d, (ir, ic) = ndimage.distance_transform_edt(~river, return_indices=True)
        d_km = d * km
        z_near, v_near = zr[ir, ic], vr[ir, ic]
        allowed = z_near + 8.0 * d_km + 1.5 * d_km ** 1.6   # floodplain widening into slopes
        w = np.clip(1 - d_km / v_near, 0, 1) ** 2
        w = w * (1 - 0.7 * hill_mask)          # through hill country a river cuts a narrow valley, not a plain
        carved = np.minimum(elev, allowed)
        elev = np.where(land, elev * (1 - w) + carved * w, elev)
        elev[river] = np.minimum(elev[river], zr[river])

    # 7. Lakes are flat water at their surface level.
    water = ~land | river
    lake = np.zeros(shape, dtype=bool)
    for f in of_kind(hydro, "lake"):
        m = polygon_mask([geom_to_px(f["geometry"], grid)], shape)
        if not m.any():
            continue
        rim = ndimage.binary_dilation(m, iterations=2) & ~m & land
        surface = f["properties"].get("surface_m")
        if surface is None:
            surface = float(np.percentile(elev[rim], 10)) if rim.any() else float(elev[m].min())
        elev[m] = float(surface)
        water |= m
        lake |= m

    stats = {
        "when": when,
        "resolution_m": round(grid.res, 1),
        "shape": list(shape),
        "land_fraction": round(float(land.mean()), 3),
        "max_elevation_m": round(float(elev.max()), 1),
        "features": {"land": len(land_f), "relief": len(relief), "hydro": len(hydro)},
    }
    return TerrainResult(elev.astype(np.float32), land, water, river, stats, lake)


def _soft_mask(geom_px, shape, sigma):
    """A polygon's mask blurred by `sigma` px, as ndimage.gaussian_filter of the whole grid's mask gives it, but
    worked out over the polygon's box only: (slices, blurred window), or None for a polygon off the grid. Beyond the
    box and the kernel's reach the whole grid's blur is exactly 0; inside, a margin of twice the kernel's radius keeps
    the window's own edge (where the filter reflects) out of every sum but zeros, so the values are the same bit for
    bit. (On the widest sheet the whole-grid blurs, one per plateau and hill country, were 27 s of terrain.build.)"""
    m = polygon_mask([geom_px], shape)
    rows = np.flatnonzero(m.any(axis=1))
    if rows.size == 0:
        return None
    cols = np.flatnonzero(m.any(axis=0))
    margin = 2 * int(4.0 * float(sigma) + 0.5) + 2          # (gaussian_filter's radius: int(truncate * sigma + 0.5))
    r0, r1 = max(0, int(rows[0]) - margin), min(shape[0], int(rows[-1]) + 1 + margin)
    c0, c1 = max(0, int(cols[0]) - margin), min(shape[1], int(cols[-1]) + 1 + margin)
    sl = (slice(r0, r1), slice(c0, c1))
    return sl, ndimage.gaussian_filter(m[sl].astype(np.float32), sigma=sigma)


def _dist_to_polyline(coords, r0, r1, c0, c1, widths=None):
    """Exact distance (px) from each pixel centre in the window to a polyline,
    even when the line itself lies outside the grid. With `widths` (one per
    vertex) also returns the width interpolated at each pixel's nearest point."""
    xs = np.arange(c0, c1, dtype=np.float32) + 0.5
    ys = np.arange(r0, r1, dtype=np.float32) + 0.5
    X, Y = np.meshgrid(xs, ys)
    d = np.full(X.shape, np.inf, dtype=np.float32)
    w = np.zeros(X.shape, dtype=np.float32) if widths is not None else None
    pts = [(float(c[0]), float(c[1])) for c in coords]
    ws = list(widths) if widths is not None else None
    if len(pts) == 1:
        pts = pts * 2
        ws = ws * 2 if ws else ws
    for k, ((ax, ay), (bx, by)) in enumerate(zip(pts[:-1], pts[1:])):
        vx, vy = bx - ax, by - ay
        l2 = max(vx * vx + vy * vy, 1e-9)
        t = np.clip(((X - ax) * vx + (Y - ay) * vy) / l2, 0.0, 1.0)
        dk = np.hypot(X - (ax + t * vx), Y - (ay + t * vy))
        if w is not None:
            closer = dk < d
            w = np.where(closer, ws[k] + (ws[k + 1] - ws[k]) * t, w)
        d = np.minimum(d, dk)
    return (d, w) if widths is not None else d


_COAST_CTX: dict = {}
CONTEXT_ZOOM = 6


def _signed_coast_km(grid: Grid, when: str, land_f) -> np.ndarray:
    """Signed distance (km) to the drawn coast: + on land, - at sea. Computed
    once per date on a continental grid, then sampled onto any grid."""
    from .grid import domain_grid
    key = (when, CONTEXT_ZOOM)
    if key not in _COAST_CTX:
        cg = domain_grid(CONTEXT_ZOOM)
        drawn = polygon_mask([geom_to_px(f["geometry"], cg) for f in of_kind(land_f, "land")], cg.shape)
        signed = (ndimage.distance_transform_edt(drawn) - ndimage.distance_transform_edt(~drawn)) * cg.res / 1000.0
        _COAST_CTX[key] = (cg, signed.astype(np.float32))
    cg, signed = _COAST_CTX[key]
    xs, ys = grid.px_centres_xy()
    cols = (xs - cg.x0) / cg.res - 0.5
    rows = (cg.y1 - ys) / cg.res - 0.5
    R, C = np.meshgrid(rows, cols, indexing="ij")
    return ndimage.map_coordinates(signed, [R, C], order=1, mode="nearest").astype(np.float32)


def _shift(coords, dc, dr):
    if isinstance(coords[0], (int, float)):
        return [coords[0] - dc, coords[1] - dr]
    return [_shift(c, dc, dr) for c in coords]
