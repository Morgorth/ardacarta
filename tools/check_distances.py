"""Check the map against the distances and directions the books give (data/checks/distances.json).

    python tools/check_distances.py [--when "TA 3018"]     # one age's checks
    python tools/check_distances.py --all                   # every age's (the CI runs this)

Distances are measured in the map's own metric (Mercator metres, the scale the atlas draws
its league bar with), on the sources as loaded by the pipeline (natural river courses
included). Kinds: point-point, point-line, river-length, river-between (along river a, between
the points nearest b and c), extent-x, extent-y, north-of, and bearing (the compass direction
from a to b, degrees clockwise from north, within tol_deg). A check marked "conflict" is a
place where the books disagree with themselves or with Tolkien's own map: it is printed, with
its note, and never fails; one marked "open" is a fault of our map not yet mended, printed
with its note until it is. Exit code 1 if any other check is outside its tolerance.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from pipeline.arda.grid import lonlat_to_xy  # noqa: E402
from pipeline.arda.sources import at, load_layer  # noqa: E402

MI = 1609.344


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--when", default="TA 3018", help="checks with an 'age' (default TA) run only on that age's dates")
    ap.add_argument("--all", action="store_true", help="every age, each at its date (YT 1490, FA 450, SA 1600, TA 3018)")
    args = ap.parse_args()
    if args.all:
        bad = 0
        for when in ("YT 1490", "FA 450", "SA 1600", "TA 3018"):
            print(f"\n== {when}")
            bad += run(when)
        return 1 if bad else 0
    return 1 if run(args.when) else 0


def run(when: str) -> int:
    feats = {}
    for layer in ("places", "cover", "relief", "hydro", "routes"):
        for f in at(load_layer(layer), when):
            feats[f["properties"]["id"]] = f

    def pts(fid):
        g = feats[fid]["geometry"]
        c = g["coordinates"]
        if g["type"] == "Point":
            c = [c]
        elif g["type"] == "Polygon":
            c = c[0]
        elif g["type"] == "MultiLineString":
            c = [p for part in c for p in part]
        x, y = lonlat_to_xy(np.array([p[0] for p in c]), np.array([p[1] for p in c]))
        return np.stack([x, y], 1) / MI

    def to_line(p, line):
        a, b = line[:-1], line[1:]
        ab = b - a
        t = np.clip(((p - a) * ab).sum(1) / np.maximum((ab ** 2).sum(1), 1e-9), 0, 1)
        return float(np.min(np.hypot(*(a + t[:, None] * ab - p).T)))

    checks = json.loads((ROOT / "data" / "checks" / "distances.json").read_text(encoding="utf-8"))["checks"]
    bad = 0
    print(f"{'check':66s} {'map':>6s} {'book':>6s} {'off':>6s}")
    age = when.split()[0]
    checks = [c for c in checks if c.get("age", "TA") == age]
    for c in checks:
        try:
            if c["kind"] == "point-point":
                v = float(np.hypot(*(pts(c["a"])[0] - pts(c["b"])[0])))
            elif c["kind"] == "point-line":
                v = to_line(pts(c["a"])[0], pts(c["b"]))
            elif c["kind"] == "river-length":                   # along river a, from the point nearest b (else its source) to its end
                line = pts(c["a"])
                i = int(np.argmin(np.hypot(*(line - pts(c["b"])[0]).T))) if "b" in c else 0
                v = float(np.hypot(*np.diff(line[i:], axis=0).T).sum())
            elif c["kind"] == "extent-x":
                p = pts(c["a"]); v = float(p[:, 0].max() - p[:, 0].min())
            elif c["kind"] == "extent-y":
                p = pts(c["a"]); v = float(p[:, 1].max() - p[:, 1].min())
            elif c["kind"] == "north-of":                       # how far a lies north of b
                v = float(pts(c["a"])[0][1] - pts(c["b"])[0][1])
            elif c["kind"] == "river-between":                  # along river a, from the point nearest b to the one nearest c
                line = pts(c["a"])
                i, j = sorted(int(np.argmin(np.hypot(*(line - pts(q)[0]).T))) for q in (c["b"], c["c"]))
                v = float(np.hypot(*np.diff(line[i:j + 1], axis=0).T).sum())
            elif c["kind"] == "bearing":                        # the compass direction from a to b
                d = pts(c["b"])[0] - pts(c["a"])[0]
                v = float(np.degrees(np.arctan2(d[0], d[1])) % 360)
            else:
                raise ValueError(c["kind"])
        except KeyError as e:
            print(f"{c['label'][:66]:66s}   missing {e}")
            bad += 1
            continue
        if c["kind"] == "bearing":
            off = (v - c["deg"] + 180) % 360 - 180
            ok = abs(off) <= c.get("tol_deg", 45)
            shown = f"{v:5.0f}\u00b0 {c['deg']:5.0f}\u00b0 {off:+5.0f}\u00b0"
        else:
            off = (v - c["miles"]) / max(c["miles"], 1)
            ok = abs(v - c["miles"]) <= c["abs_tol"] if "abs_tol" in c else abs(off) <= c["tol"]
            shown = f"{v:6.0f} {c['miles']:6.0f} {off * 100:+5.0f}%"
        if c.get("status") in ("conflict", "open"):
            what = "known conflict" if c["status"] == "conflict" else "OPEN, to mend" if not ok else "open, now within tolerance"
            print(f"{c['label'][:66]:66s} {shown}  ({what}: {c.get('note', c['source'])})")
            continue
        flag = "" if ok else "  <-- " + c["source"]
        bad += bool(flag)
        print(f"{c['label'][:66]:66s} {shown}{flag}")
    counted = [c for c in checks if c.get("status") not in ("conflict", "open")]
    print(f"\n{len(counted) - bad} of {len(counted)} within tolerance")
    return bad


if __name__ == "__main__":
    sys.exit(main())
