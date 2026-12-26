"""The great battles, told as a military map (data/battles/*.json): for each battle a few phases, each with the
hosts' movements as arrows, marks on the land (a host, a clash, a fortress taken or held, a lord fallen) and the
land set on fire, and a caption in English and French.

    python -m pipeline.battles first-age        # refresh the battles in an atlas already built (seconds)

`pipeline.atlas` writes them into each date's meta.json too (`battles_for`). A point is a place id
("place/himring") or [x, y] in miles from Hobbiton (x east, y north), as the journeys' `at` stops are.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "battles"
HOBBITON = (-300_000.0, 1_000_000.0)
MI = 1609.344


def battles_for(aid: str, all_ages: bool, places: list[dict], cx: float, cy: float, when: str | None = None) -> list[dict]:
    """The battles told on atlas `aid` at the date `when` (or on the all-ages map), their points in the atlas's km
    (x east, z south). A battle with `dates` is told on those dates' maps only."""
    where = {p["id"]: [p["x"], p["z"]] for p in places if "x" in p}

    def mi(q):
        return [round((HOBBITON[0] + q[0] * MI - cx) / 1000, 2), round((cy - (HOBBITON[1] + q[1] * MI)) / 1000, 2)]

    def pt(q):
        if isinstance(q, str):
            if q not in where:
                raise KeyError(f"battle point {q!r} is no place on this map")
            return where[q]
        return mi(q)

    out = []
    for f in sorted(DATA.glob("*.json")):
        doc = json.loads(f.read_text(encoding="utf-8"))
        sides = doc.get("sides", {})
        for b in doc.get("battles", []):
            if aid not in b.get("atlas", []) and not (all_ages and b.get("all_ages", True)):
                continue
            if not all_ages and when and b.get("dates") and when not in b["dates"]:
                continue
            used = {a["side"] for ph in b["phases"] for a in ph.get("arrows", [])}
            used |= {m["side"] for ph in b["phases"] for m in ph.get("marks", []) if "side" in m}
            if used - set(sides):
                raise KeyError(f"{b['id']}: sides {sorted(used - set(sides))} are not in {f.name}'s sides")
            try:
                phases = [phase(ph, pt) for ph in b["phases"]]
            except KeyError as e:                       # (a battle whose places this map lacks is left out, said so)
                print(f"[battles] {b['id']} left out on {aid}: {e}")
                continue
            out.append({**{k: b[k] for k in ("id", "title", "subtitle", "when", "colour", "sources", "heading", "hide") if k in b},
                        "sides": {s: sides[s] for s in sides if s in used}, "phases": phases})
    return out


def phase(ph: dict, pt) -> dict:
    p = {k: ph[k] for k in ("title", "date", "caption", "sources", "sky") if k in ph}
    p["arrows"] = [{**{k: a[k] for k in a if k != "path"}, "path": [pt(q) for q in a["path"]]} for a in ph.get("arrows", [])]
    p["marks"] = [{**{k: m[k] for k in m if k != "at"}, "at": pt(m["at"])} for m in ph.get("marks", [])]
    p["fires"] = [{**{k: r[k] for k in r if k != "ring"}, "ring": [pt(q) for q in r["ring"]]} for r in ph.get("fires", [])]
    if "view" in ph:
        p["view"] = {"at": pt(ph["view"]["at"]), "span": ph["view"]["span"] * MI / 1000}
    return p


def refresh(aid: str) -> None:
    """Write the battles into every built date of atlas `aid`, without building it again."""
    from .arda.composite import is_all
    root = ROOT / "build" / "atlas" / aid
    for meta_path in sorted(root.glob("*/meta.json")):
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        cx, cy = meta["origin_km"][0] * 1000, meta["origin_km"][1] * 1000
        meta["battles"] = battles_for(aid, is_all(meta["when"]), meta["places"] + meta["areas"], cx, cy, meta["when"])
        meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"[battles {aid} @ {meta['when']}] {len(meta['battles'])} battles")


if __name__ == "__main__":
    for a in sys.argv[1:] or ["first-age"]:
        refresh(a)
