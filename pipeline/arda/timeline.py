"""Time handling: convert 'TA 3019'-style dates to absolute Years of the Sun (YS)
and decide whether a feature exists at a given snapshot date.

Every time-aware feature carries a 'valid' object:
    "valid": {"from": "TA 1601", "to": null}
'from' / 'to' are inclusive; null means open-ended (always existed / still exists).
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

REF = Path(__file__).resolve().parents[2] / "data" / "reference" / "timeline.json"
_DATE = re.compile(r"^\s*(YL|YT|FA|SA|TA|FoA)\s*(\d+)?\s*$")


@dataclass(frozen=True)
class Age:
    id: str
    start_ys: int | None
    length: int | None


@lru_cache(maxsize=1)
def ages() -> dict[str, Age]:
    data = json.loads(REF.read_text(encoding="utf-8"))
    return {a["id"]: Age(a["id"], a["start_ys"], a["length"]) for a in data["ages"]}


@lru_cache(maxsize=1)
def epochs() -> dict:
    return json.loads(REF.read_text(encoding="utf-8"))["epochs"]


# A pre-Sun age given without a year sorts before everything counted: "since before the count".
# The Years of the Trees also carry years (YT 1..1500, Annals of Aman), set just before FA 1.
_PRE_SUN = {"YL": -2_000_000, "YT": -1_000_000}


def to_ys(date: str | None) -> float | None:
    """'TA 3019' -> 7050. 'YT 1450' -> -50 (YT 1500, the first Sun, is 0). 'YT' -> a large negative
    sentinel. None -> None."""
    if date is None:
        return None
    m = _DATE.match(date)
    if not m:
        raise ValueError(f"Unrecognised date {date!r}; expected e.g. 'TA 3019' or 'FA 455'")
    age_id, year = m.group(1), m.group(2)
    if age_id in _PRE_SUN and (year is None or ages()[age_id].start_ys is None):
        return _PRE_SUN[age_id]
    age = ages()[age_id]
    if year is None:
        raise ValueError(f"Date {date!r} needs a year")
    y = int(year)
    if y < 1 or (age.length is not None and y > age.length):
        raise ValueError(f"{date!r}: year out of range for {age_id} (1..{age.length})")
    return age.start_ys + y - 1


def exists_at(valid: dict | list | None, when: str | float) -> bool:
    """True if a feature with this 'valid' range (or list of ranges) exists at 'when'.
    A list covers places abandoned and later re-occupied, e.g. Erebor."""
    if not valid:
        return True
    if isinstance(when, str) and when.strip().upper() == "ALL":
        return True                        # the map of all the Ages: whatever ever stood (composite.py decides where)
    if isinstance(valid, list):
        return any(exists_at(v, when) for v in valid)
    t = to_ys(when) if isinstance(when, str) else when
    lo, hi = to_ys(valid.get("from")), to_ys(valid.get("to"))
    return (lo is None or t >= lo) and (hi is None or t <= hi)


def terrain_epoch_at(when: str) -> dict:
    """The terrain epoch (beleriand / numenor / middle-earth) that contains 'when'."""
    if when.strip().upper() == "ALL":
        from .composite import epoch
        return epoch()
    t = to_ys(when)
    for ep in epochs()["terrain"]:
        if exists_at({"from": ep["from"], "to": ep["to"]}, t):
            return ep
    raise ValueError(f"No terrain epoch covers {when!r}")


if __name__ == "__main__":
    for d in ["YT", "YT 1", "YT 1450", "YT 1500", "FA 1", "FA 455", "SA 1", "SA 3319", "TA 1", "TA 3019", "FoA 1"]:
        print(f"{d:>8} -> YS {to_ys(d)}")
    assert to_ys("YT") < to_ys("YT 1") < to_ys("YT 1500") == to_ys("FA 1") - 1
    assert exists_at({"from": "YT", "to": "FA 590"}, "YT 1450") and not exists_at({"from": "YT 1490"}, "YT 1450")
    assert terrain_epoch_at("YT 1450")["id"] == "valinor" and terrain_epoch_at("FA 450")["id"] == "beleriand"
    assert to_ys("SA 1") == to_ys("FA 590") + 1
    assert to_ys("TA 1") == to_ys("SA 3441") + 1
    assert to_ys("FoA 1") == to_ys("TA 3021") + 1
    assert exists_at({"from": "TA 1601"}, "TA 3018")
    assert not exists_at({"from": "TA 1601"}, "SA 3000")
    print("ok")
