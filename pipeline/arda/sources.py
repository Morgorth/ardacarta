"""Load source layers from data/sources and filter them to a snapshot date."""
from __future__ import annotations

import json
import os
from pathlib import Path

from .timeline import exists_at

# ARDACARTA_SOURCES lets tests point the pipeline at fixture data.
SOURCES = Path(os.environ.get("ARDACARTA_SOURCES")
               or Path(__file__).resolve().parents[2] / "data" / "sources")


def load_layer(layer: str) -> list[dict]:
    """All features from data/sources/<layer>/*.geojson, each tagged with its file."""
    feats = []
    for path in sorted((SOURCES / layer).glob("*.geojson")):
        fc = json.loads(path.read_text(encoding="utf-8"))
        for f in fc.get("features", []):
            f.setdefault("properties", {})["_file"] = f"{layer}/{path.name}"
            feats.append(f)
    if layer == "hydro" and not os.environ.get("ARDACARTA_SKETCH_RIVERS"):
        # Sketched rivers get natural bends (pinned at places, ends, confluences, lakes).
        from .courses import natural_courses
        feats = natural_courses(feats, load_layer("places"))
    return feats


def at(features: list[dict], when: str) -> list[dict]:
    from .composite import at_all, is_all
    if is_all(when):                       # the map of all the Ages (composite.py)
        return at_all(features)
    return [f for f in features if exists_at(f["properties"].get("valid"), when)]


def of_kind(features: list[dict], *kinds: str) -> list[dict]:
    return [f for f in features if f["properties"].get("kind") in kinds]
