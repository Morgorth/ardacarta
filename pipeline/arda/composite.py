"""The map of all the Ages: one date, ALL, that stands for every Age at once (data/reference/all-ages.json).

Each part of the world is shown at the moment it is best known, its region's date: Aman under the Trees, Beleriand in
the Siege of Angband, Númenor before the Downfall, Middle-earth in the War of the Ring, the far north and east under the
stars. The rule, feature by feature:
- a place (a point) that ever stood is shown;
- a polygon (land, a wood, hills, a lake) is clipped to the regions where it existed at their dates;
- a line (a river, a range, a road) is kept whole if it existed in the region that holds its middle;
- what `omit` names is left out.
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from shapely.geometry import LineString, MultiPolygon, Point, Polygon, mapping, shape
from shapely.ops import transform, unary_union

from .grid import lonlat_to_xy, xy_to_lonlat
from .timeline import exists_at

ALL = "ALL"
REF = Path(__file__).resolve().parents[2] / "data" / "reference" / "all-ages.json"
MI = 1609.344
HOBBITON = (-300_000.0, 1_000_000.0)


def is_all(when) -> bool:
    return isinstance(when, str) and when.strip().upper() == ALL


@lru_cache(maxsize=1)
def spec() -> dict:
    return json.loads(REF.read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def regions() -> list[tuple[str, str, Polygon]]:
    """(id, date, polygon in miles), in order; the last is the default region (what no other region holds)."""
    s = spec()
    out = [(r["id"], r["when"], Polygon(r["polygon"]).buffer(0)) for r in s["regions"]]
    world = Polygon([(-1e5, -1e5), (1e5, -1e5), (1e5, 1e5), (-1e5, 1e5)])
    taken = unary_union([p for _, _, p in out])
    out.append((s["default"]["id"], s["default"]["when"], world.difference(taken)))
    return out


def _to_miles(lon, lat, *_):
    x, y = lonlat_to_xy(lon, lat)
    return (x - HOBBITON[0]) / MI, (y - HOBBITON[1]) / MI


def _to_lonlat(x, y, *_):
    return xy_to_lonlat(HOBBITON[0] + x * MI, HOBBITON[1] + y * MI)


def _miles(geom: dict):
    return transform(lambda xs, ys, zs=None: tuple(zip(*[_to_miles(a, b) for a, b in zip(xs, ys)])), shape(geom))


def _middle(g):
    """The point that decides which region a geometry belongs to."""
    if g.geom_type in ("Point", "MultiPoint"):
        return g.centroid
    if g.geom_type in ("LineString", "MultiLineString"):
        return g.interpolate(0.5, normalized=True) if g.geom_type == "LineString" else max(g.geoms, key=lambda q: q.length).interpolate(0.5, normalized=True)
    return g.representative_point()


def when_at(geom: dict) -> str:
    """The date a geometry is shown at on the map of all the Ages: its region's."""
    p = _middle(_miles(geom))
    for _, when, poly in regions():
        if poly.contains(p):
            return when
    return spec()["default"]["when"]


def region_of(x_mi: float, y_mi: float) -> str:
    p = Point(x_mi, y_mi)
    for rid, _, poly in regions():
        if poly.contains(p):
            return rid
    return spec()["default"]["id"]


def at_all(features: list[dict]) -> list[dict]:
    """The features shown on the map of all the Ages (see the module's docstring)."""
    omit = spec().get("omit", {})
    out = []
    for f in features:
        p = f.get("properties", {})
        if p.get("id") in omit:
            continue
        geom = f.get("geometry")
        valid = p.get("valid")
        if geom and geom["type"] == "Point" and p.get("id") in spec().get("move", {}):
            x, y = spec()["move"][p["id"]]["at"]
            lon, lat = _to_lonlat(x, y)
            f = {**f, "geometry": {"type": "Point", "coordinates": [float(lon), float(lat)]}}
            geom = f["geometry"]
        if not geom or not valid or geom["type"] in ("Point", "MultiPoint"):
            out.append(f)                                       # undated, or a place: always
            continue
        if geom["type"] in ("Polygon", "MultiPolygon"):
            where = [poly for _, when, poly in regions() if exists_at(valid, when)]
            if not where:
                continue
            if len(where) == len(regions()):
                out.append(f)
                continue
            g = _miles(geom).buffer(0).intersection(unary_union(where))
            g = MultiPolygon([q for q in getattr(g, "geoms", [g]) if q.geom_type == "Polygon" and q.area > 1.0]) if not g.is_empty else g
            if g.is_empty or not g.geoms:
                continue
            g = g.geoms[0] if len(g.geoms) == 1 else g
            back = transform(lambda xs, ys, zs=None: tuple(zip(*[_to_lonlat(a, b) for a, b in zip(xs, ys)])), g)
            out.append({**f, "geometry": mapping(back)})
        elif exists_at(valid, when_at(geom)):
            out.append(f)                                       # a line: whole, if it stood in its middle's region
    return out


def shown_when(f: dict) -> str:
    """The date a place is shown at (its name, its miniature): its region's, or, if it did not stand then, the end of
    its days nearest to it (a realm long fallen as it was at its end, a haven not yet built as it was when made)."""
    w = when_at(f["geometry"])
    valid = f["properties"].get("valid")
    if exists_at(valid, w):
        return w
    from .timeline import to_ys
    t = to_ys(w)
    spans = valid if isinstance(valid, list) else [valid]
    best, gap = w, None
    for v in spans:
        for end in (v.get("from"), v.get("to")):
            if end and (gap is None or abs(to_ys(end) - t) < gap):
                best, gap = end, abs(to_ys(end) - t)
    return best


def epoch() -> dict:
    """The terrain epoch of the map of all the Ages (its terrain is cached under this id)."""
    s = spec()
    return {"id": "arda", "label": f"{s['label']} {s['subtitle']}", "from": None, "to": None, "snapshot": ALL,
            "summary": "Every Age at once: each part of the world at the moment it is best known."}
