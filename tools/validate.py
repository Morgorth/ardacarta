"""Validate every source feature. Exit code 1 if anything is wrong.

    python tools/validate.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from pipeline.arda.timeline import to_ys  # noqa: E402

REF = ROOT / "data" / "reference"
BIOMES = {b["id"] for b in json.loads((REF / "biomes.json").read_text(encoding="utf-8"))["biomes"]}
PTYPES = {t["id"]: t for t in json.loads((REF / "place-types.json").read_text(encoding="utf-8"))["place_types"]}
CONF = {"canon", "inferred", "sketch", "speculative"}

RULES = {  # layer -> kind -> (geometry types, required properties)
    "land": {"land": ({"Polygon", "MultiPolygon"}, [])},
    "relief": {
        "ridge": ({"LineString", "MultiLineString"}, ["crest_m", "width_km"]),
        "peak": ({"Point"}, ["elevation_m"]),
        "hills": ({"Polygon", "MultiPolygon"}, ["relief_m"]),
        "plateau": ({"Polygon", "MultiPolygon"}, ["base_m"]),
        "cleft": ({"LineString"}, ["width_km", "wall_km"]),
    },
    "hydro": {"river": ({"LineString", "MultiLineString"}, []), "lake": ({"Polygon", "MultiPolygon"}, [])},
    "routes": {"road": ({"LineString", "MultiLineString"}, []), "wall": ({"LineString", "MultiLineString"}, [])},
    "cover": {"cover": ({"Polygon", "MultiPolygon"}, ["biome"])},
    "structures": {
        "settlement": ({"Polygon", "MultiPolygon"}, ["style"]),
        "building": ({"Point"}, ["model"]),
    },
}


def check_valid(v, where, errors):
    ranges = v if isinstance(v, list) else [v]
    for r in ranges:
        try:
            lo, hi = to_ys(r.get("from")), to_ys(r.get("to"))
            if lo is not None and hi is not None and lo > hi:
                errors.append(f"{where}: 'from' is after 'to' ({r})")
        except (ValueError, AttributeError) as e:
            errors.append(f"{where}: bad date range {r!r}: {e}")


def main() -> int:
    errors, seen, n = [], {}, 0
    for path in sorted((ROOT / "data" / "sources").glob("*/*.geojson")):
        layer = path.parent.name
        rel = path.relative_to(ROOT).as_posix()
        try:
            fc = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            errors.append(f"{rel}: invalid JSON: {e}")
            continue
        for i, f in enumerate(fc.get("features", [])):
            n += 1
            p, g = f.get("properties", {}), f.get("geometry") or {}
            fid = p.get("id")
            where = f"{rel} [{fid or f'#{i}'}]"
            prefix = {"places": "place", "structures": "structure", "routes": "route"}.get(layer, layer) + "/"
            if not fid or not fid.startswith(prefix):
                errors.append(f"{where}: id must start with '{prefix}'")
            if fid in seen:
                errors.append(f"{where}: duplicate id (also in {seen[fid]})")
            seen[fid] = rel
            if not p.get("sources"):
                errors.append(f"{where}: no sources: cite where this comes from")
            for k, v in (p.get("confidence") or {}).items():
                if v not in CONF:
                    errors.append(f"{where}: confidence.{k}={v!r} not in {sorted(CONF)}")
            if "valid" in p:
                check_valid(p["valid"], where, errors)
            if "ruined" in p:
                check_valid(p["ruined"], where + " ruined", errors)
            if layer == "places":
                t = p.get("type")
                if t not in PTYPES:
                    errors.append(f"{where}: unknown place type {t!r}")
                elif g.get("type") not in PTYPES[t]["geometry"]:
                    errors.append(f"{where}: {t} cannot be a {g.get('type')}")
                for nm in p.get("names") or []:
                    if "valid" in nm:
                        check_valid(nm["valid"], where + " name", errors)
                if not p.get("names"):
                    errors.append(f"{where}: no names")
                continue
            kinds = RULES.get(layer, {})
            kind = p.get("kind")
            if kind not in kinds:
                errors.append(f"{where}: kind {kind!r} not allowed in layer {layer} ({sorted(kinds)})")
                continue
            geoms, required = kinds[kind]
            if g.get("type") not in geoms:
                errors.append(f"{where}: {kind} must be {sorted(geoms)}, got {g.get('type')}")
            if p.get("widths_km") is not None:
                wk = p["widths_km"]
                if g.get("type") != "LineString" or not isinstance(wk, list) or len(wk) != len(g.get("coordinates", [])):
                    errors.append(f"{where}: widths_km needs one width per vertex of a LineString")
            for r in required:
                if p.get(r) is None:
                    errors.append(f"{where}: {kind} needs '{r}'")
            if layer == "cover" and p.get("biome") not in BIOMES:
                errors.append(f"{where}: unknown biome {p.get('biome')!r}")
    # The realms' histories (data/realms): every land's ring, place and line resolves, every moment's realm, land and
    # side is defined, and every caption, title and name has its French.
    from pipeline.realms import DATA as REALMS, realms_for
    for f in sorted(REALMS.glob("*.json")):
        doc = json.loads(f.read_text(encoding="utf-8"))
        for aid in doc.get("atlas", []):
            try:
                h = realms_for(aid, 0.0, 0.0)
            except KeyError as e:
                errors.append(f"realms/{f.name}: {e}")
                continue
            texts = [("title", h["title"])] + [(f"realm {k}", r["name"]) for k, r in h["realms"].items()]
            for i, m in enumerate(h["moments"]):
                texts += [(f"moment {i} {key}", m[key]) for key in ("title", "caption")]
                texts += [(f"moment {i} mark", k["label"]) for k in m["marks"]]
            for where, tx in texts:
                if not (isinstance(tx, dict) and tx.get("en") and tx.get("fr")):
                    errors.append(f"realms/{f.name}: {where} needs its English and French")
    for e in errors:
        print("ERROR", e)
    print(f"{n} features checked, {len(errors)} problem(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
