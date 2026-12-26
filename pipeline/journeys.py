"""The journeys through the stories (data/journeys/*.json, docs/JOURNEYS.md): for each, its stops on one date's map.

    python -m pipeline.journeys third-age       # refresh the journeys in an atlas already built (seconds)

`pipeline.atlas` writes them into each date's meta.json too (`journeys_for`). A stop is a place, or a point on the road
that has no name (`at`: miles from Hobbiton, with a `label`); `via` (miles) bends the way to it round a
sea or a forest.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "journeys"
HOBBITON = (-300_000.0, 1_000_000.0)
MI = 1609.344


def journeys_for(when: str, all_ages: bool, places: list[dict], areas: list[dict], cx: float, cy: float,
                 w_km: float, h_km: float) -> list[dict]:
    """The journeys told on the map of `when` (every one on the all-ages map): the stops that exist on it, in km."""
    ids = {p["id"] for p in places} | {a["id"] for a in areas}      # (a stop may be a named land: the Emyn Muil)

    def mi(q):
        return [round(v, 2) for v in ((HOBBITON[0] + q[0] * MI - cx) / 1000, (cy - (HOBBITON[1] + q[1] * MI)) / 1000)]

    out = []
    for jf in sorted(DATA.glob("*.json")):
        for j in json.loads(jf.read_text(encoding="utf-8")).get("journeys", []):
            if when not in j.get("when", []) and not all_ages:     # (all the Ages: every journey told)
                continue
            stops = []
            for n, s in enumerate(j["stops"]):
                s = dict(s)
                if "at" in s:
                    x, z = mi(s.pop("at"))
                    if abs(x) > w_km / 2 or abs(z) > h_km / 2:
                        continue
                    s.update(place=f"way/{j['id'].split('/')[-1]}/{n}", x=x, z=z)
                elif s["place"] not in ids:
                    continue
                if "via" in s:
                    s["via"] = [mi(q) for q in s["via"]]
                stops.append(s)
            if len(stops) >= 2:
                out.append({**{k: j[k] for k in ("id", "title", "subtitle", "colour") if k in j}, "stops": stops})
    return out


def refresh(aid: str) -> None:
    """Write the journeys into every built date of atlas `aid`, without building it again."""
    from .arda.composite import is_all
    for meta_path in sorted((ROOT / "build" / "atlas" / aid).glob("*/meta.json")):
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        cx, cy = meta["origin_km"][0] * 1000, meta["origin_km"][1] * 1000
        meta["journeys"] = journeys_for(meta["when"], is_all(meta["when"]), meta["places"], meta["areas"], cx, cy,
                                        *meta["size_km"])
        meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"[journeys {aid} @ {meta['when']}] {len(meta['journeys'])} journeys")


if __name__ == "__main__":
    for a in sys.argv[1:] or ["third-age"]:
        refresh(a)
