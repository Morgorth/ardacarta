"""The realms through an age, as a political map (data/realms/*.json): for each moment of its history, the realms that
stood then, each a wash of its colour over its lands with an inked border, and the hosts that moved (arrows) and what
befell (marks), with a caption in English and French.

    python -m pipeline.realms third-age          # refresh the realms in an atlas already built (seconds)
    python -m tools.preview_realms third-age     # draw every moment over the painted map (PNG), to check the borders

A land is a ring of points. A point is a place id ("place/fornost") or [x, y] in miles from Hobbiton (x east,
y north), as the journeys' and battles' points are, or a stretch of a line drawn elsewhere in the sources:

    {"along": "hydro/baranduin", "from": "place/brandywine-bridge", "to": [8, -262]}

follows the river (or a road, `route/...`, or a range, `relief/...`) from the vertex nearest `from` to the vertex
nearest `to`, so a border the texts set on a river lies on the river as drawn, and two realms that share it share it
exactly. `{"outline": "cover/lothlorien"}` is the whole outline of a land drawn in the sources (a wood, a land), and
`{"circle": "place/rivendell", "r": 14}` a ring of radius r miles round a point (a stronghold and its lands).
Rings may run out over the sea: the client washes only the land.

The pieces (`pieces`) set the map's miniatures to each moment's date (client/src/atlas/period.js): a place's piece
standing whole before its ruin, a fortress only while its realm stood, nothing before a place was founded. Each entry
names its place(s) or a spot (`at`: a point as above, `{"near": place, "offset": [dx, dy]}` in miles, or
`{"line": "relief/...", "t": 0.4}`, a share of the way along a drawn line), and `states`, the first whose `from`
(inclusive) and `until` (exclusive) hold the moment's date winning: `model` a catalogue model, null for none, absent
for the map's own piece; an optional `label` names the place so at that date.

`pipeline.atlas` writes them into each date's meta.json too (`realms_for`).
"""
from __future__ import annotations

import json
import math
import sys
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "realms"
HOBBITON = (-300_000.0, 1_000_000.0)
MI = 1609.344


@lru_cache(maxsize=1)
def _lines_and_places() -> tuple[dict, dict]:
    """Every line (rivers with their drawn bends, roads, ranges) and every place of every date, in miles."""
    from .arda.grid import lonlat_to_xy
    from .arda.sources import load_layer

    def mi(c):
        x, y = lonlat_to_xy(c[0], c[1])
        return ((x - HOBBITON[0]) / MI, (y - HOBBITON[1]) / MI)

    lines = {}
    for layer in ("hydro", "routes", "relief"):
        for f in load_layer(layer):
            g = f["geometry"]
            if g["type"] == "LineString":
                lines[f["properties"]["id"]] = [mi(c) for c in g["coordinates"]]
            elif g["type"] == "MultiLineString":
                lines[f["properties"]["id"]] = [mi(c) for part in g["coordinates"] for c in part]
    for layer in ("cover", "relief", "land"):
        for f in load_layer(layer):
            g = f["geometry"]
            if g["type"] == "Polygon":
                lines[f["properties"]["id"]] = [mi(c) for c in g["coordinates"][0]]
            elif g["type"] == "MultiPolygon":            # (the largest part)
                lines[f["properties"]["id"]] = [mi(c) for c in max(g["coordinates"], key=lambda q: len(q[0]))[0]]
    places = {f["properties"]["id"]: mi(f["geometry"]["coordinates"])
              for f in load_layer("places") if f["geometry"]["type"] == "Point"}
    return lines, places


def miles(q) -> tuple[float, float]:
    """A point in miles from Hobbiton: [x, y] as it is, a place id looked up (at any date)."""
    if isinstance(q, str):
        _, places = _lines_and_places()
        if q not in places:
            raise KeyError(f"realm point {q!r} is no place in the sources")
        return places[q]
    return (float(q[0]), float(q[1]))


def along(item: dict) -> list[tuple[float, float]]:
    """A stretch of a drawn line, from the vertex nearest `from` to the vertex nearest `to` (either way along it)."""
    lines, _ = _lines_and_places()
    lid = item["along"]
    if lid not in lines:
        raise KeyError(f"realm border along {lid!r}: no such line in the sources")
    pts = lines[lid]
    a, b = miles(item["from"]), miles(item["to"])
    near = lambda p: min(range(len(pts)), key=lambda i: math.hypot(pts[i][0] - p[0], pts[i][1] - p[1]))
    i, j = near(a), near(b)
    seg = pts[i:j + 1] if i <= j else pts[j:i + 1][::-1]
    return seg


def spot(q) -> tuple[float, float]:
    """A piece's spot in miles: a point (miles), a place's spot offset by [dx, dy] miles, or a share of a line."""
    if isinstance(q, dict) and "near" in q:
        x, y = miles(q["near"])
        return (x + q["offset"][0], y + q["offset"][1])
    if isinstance(q, dict) and "line" in q:
        lines, _ = _lines_and_places()
        if q["line"] not in lines:
            raise KeyError(f"piece spot on {q['line']!r}: no such line in the sources")
        pts = lines[q["line"]]
        seg = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:])]
        left = q["t"] * sum(seg)
        for (a, b), L in zip(zip(pts, pts[1:]), seg):
            if left <= L:
                k = left / L if L else 0.0
                return (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k)
            left -= L
        return pts[-1]
    return miles(q)


def ring_miles(ring: list) -> list[tuple[float, float]]:
    """The ring's points in miles. The corners between the points given by hand are rounded off (a hand-drawn line,
    not a ruler's); the stretches taken from rivers, roads, ranges, outlines and circles are kept as drawn, and a hand
    point next to one stays where it is, so the line still meets the river there."""
    pts, fixed = [], []
    for item in ring:
        part = _item_miles(item)
        pts.extend(part)
        fixed.extend([isinstance(item, dict)] * len(part))
    for _ in range(3):                                  # Chaikin's corner cutting, on the free corners only
        n, out, fx = len(pts), [], []
        for i in range(n):
            a, b = pts[i], pts[(i + 1) % n]
            if fixed[i] or fixed[i - 1] or fixed[(i + 1) % n]:
                out.append(a)
                fx.append(fixed[i])
            if not fixed[i] and not fixed[(i + 1) % n]:
                out += [(a[0] * 0.75 + b[0] * 0.25, a[1] * 0.75 + b[1] * 0.25),
                        (a[0] * 0.25 + b[0] * 0.75, a[1] * 0.25 + b[1] * 0.75)]
                fx += [False, False]
        pts, fixed = out, fx
    return pts


def _item_miles(item) -> list[tuple[float, float]]:
    """One item of a ring, in miles: a point, a stretch of a line, an outline or a circle."""
    lines, _ = _lines_and_places()
    out = []
    for item in [item]:
        if isinstance(item, dict) and "outline" in item:
            if item["outline"] not in lines:
                raise KeyError(f"realm outline {item['outline']!r}: no such land in the sources")
            out.extend(lines[item["outline"]])
        elif isinstance(item, dict) and "circle" in item:
            cx, cy = miles(item["circle"])
            n = item.get("n", 18)
            out.extend((cx + item["r"] * math.cos(2 * math.pi * k / n), cy + item["r"] * math.sin(2 * math.pi * k / n))
                       for k in range(n))
        elif isinstance(item, dict):
            out.extend(along(item))
        else:
            out.append(miles(item))
    return out


def _load(aid: str) -> list[dict]:
    """The realm files told on atlas `aid`, in their `order` (the age's own history first)."""
    docs = []
    for f in sorted(DATA.glob("*.json")):
        doc = json.loads(f.read_text(encoding="utf-8"))
        if aid in doc.get("atlas", []):
            doc["_file"] = f.name
            docs.append(doc)
    return sorted(docs, key=lambda d: d.get("order", 0))


def _merged(docs: list[dict]) -> dict:
    """One atlas's realm files as one: their realms, sides and lands shared (an id twice must be the same thing),
    their pieces one list, each file's moments a story of its own."""
    out = {"realms": {}, "sides": {}, "lands": {}, "pieces": []}
    for doc in docs:
        for key in ("realms", "sides", "lands"):
            for k, v in doc.get(key, {}).items():
                if k in out[key] and out[key][k] != v:
                    raise KeyError(f"{doc['_file']}: {key[:-1]} {k!r} is not as another file has it")
                out[key][k] = v
        out["pieces"] += doc.get("pieces", [])
    return out


def _moments(doc: dict, realms: dict, lands: dict, sides: dict, pt) -> list[dict]:
    """A realm file's moments, their points in the atlas's km."""
    moments = []
    for n, m in enumerate(doc["moments"]):
        here = f"{doc['_file']}: moment {n} ({m.get('date')})"
        rs = []
        for r in m["realms"]:
            if r["realm"] not in realms:
                raise KeyError(f"{here}: realm {r['realm']!r} is not in realms")
            for lid in r["lands"]:
                if lid not in lands:
                    raise KeyError(f"{here}: land {lid!r} is not in lands")
            lab = r.get("label")          # (a point to set the name at, or false for none: the realm is named elsewhere)
            rs.append({k: r[k] for k in r if k != "label"} | ({"label": pt(lab) if lab else False} if "label" in r else {}))
        used = {a["side"] for a in m.get("arrows", [])} | {k["side"] for k in m.get("marks", []) if "side" in k}
        if used - set(sides):
            raise KeyError(f"{here}: sides {sorted(used - set(sides))} are not in sides")
        out = {k: m[k] for k in ("date", "title", "caption", "sources", "span") if k in m}
        out["realms"] = rs
        out["arrows"] = [{**{k: a[k] for k in a if k != "path"}, "path": [pt(q) for q in a["path"]]} for a in m.get("arrows", [])]
        out["marks"] = [{**{k: x[k] for k in x if k != "at"}, "at": pt(x["at"])} for x in m.get("marks", [])]
        if "view" in m:
            out["view"] = {"at": pt(m["view"]["at"]), "span": m["view"]["span"] * MI / 1000}
        moments.append(out)
    return moments


def realms_for(aid: str, cx: float, cy: float) -> dict | None:
    """The political history told on atlas `aid`, its points in the atlas's km (x east, z south); None if it has none."""
    docs = _load(aid)
    if not docs:
        return None
    doc = _merged(docs)
    doc["_file"] = " + ".join(d["_file"] for d in docs)

    def km(p):
        return [round((HOBBITON[0] + p[0] * MI - cx) / 1000, 2), round((cy - (HOBBITON[1] + p[1] * MI)) / 1000, 2)]

    def pt(q):
        return km(miles(q))

    # (a realm's own point for its name, used by every moment that sets none)
    realms = {k: {**r, **({"label": pt(r["label"])} if r.get("label") else {})} for k, r in doc["realms"].items()}
    lands = {}
    for lid, land in doc["lands"].items():
        try:
            lands[lid] = [km(p) for p in ring_miles(land["ring"])]
        except KeyError as e:
            raise KeyError(f"{doc['_file']}: land {lid}: {e}") from None
    sides = doc.get("sides", {})
    stories = []
    for d in docs:
        stories.append({"title": d["title"], "colour": d.get("colour", "#2a56b0"),
                        **({"subtitle": d["subtitle"]} if "subtitle" in d else {}),
                        "moments": _moments(d, realms, lands, sides, pt)})
    pieces = []
    for pc in doc.get("pieces", []):
        here = f"{doc['_file']}: piece {pc.get('id')}"
        out = {k: v for k, v in pc.items() if k not in ("at", "sources", "notes")}
        try:
            if "at" in pc:
                out["at"] = km(spot(pc["at"]))
            elif pc.get("places"):
                _, places = _lines_and_places()
                known = [q for q in pc["places"] if q in places]
                if known:
                    out["at"] = km(places[known[0]])
        except KeyError as e:
            raise KeyError(f"{here}: {e}") from None
        pieces.append(out)
    return {"title": stories[0]["title"], "realms": realms, "sides": sides, "lands": lands, "stories": stories,
            **({"pieces": pieces} if pieces else {})}


def refresh(aid: str) -> None:
    """Write the realms into every built date of atlas `aid`, without building it again."""
    root = ROOT / "build" / "atlas" / aid
    for meta_path in sorted(root.glob("*/meta.json")):
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        cx, cy = meta["origin_km"][0] * 1000, meta["origin_km"][1] * 1000
        h = realms_for(aid, cx, cy)
        if h is None:
            meta.pop("history", None)
        else:
            meta["history"] = h
        meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"[realms {aid} @ {meta['when']}] {[len(s['moments']) for s in h['stories']] if h else 0} moments, "
              f"{len(h['lands']) if h else 0} lands")


if __name__ == "__main__":
    for a in sys.argv[1:] or ["third-age"]:
        refresh(a)
