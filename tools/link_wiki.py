"""Check and enrich the wiki links of every place.

For each place with links.tolkien_gateway:
  * confirm the Tolkien Gateway page exists (following redirects) and store the
    canonical title;
  * look up the Wikidata item whose 'Tolkien Gateway article ID' (P11935)
    matches, and store its QID in links.wikidata (Wikidata is CC0).

    python tools/link_wiki.py            # report and update data/sources/places
    python tools/link_wiki.py --check    # report only, exit 1 if a link is broken
"""
from __future__ import annotations

import argparse
import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLACES = ROOT / "data" / "sources" / "places"
UA = "Ardacarta/0.1 (open-source fan map; https://github.com/Morgorth/ardacarta - link checker)"
TG_API = "https://tolkiengateway.net/w/api.php"
WD_SPARQL = "https://query.wikidata.org/sparql"


def get_json(url: str, params: dict, headers: dict | None = None) -> dict:
    req = urllib.request.Request(url + "?" + urllib.parse.urlencode(params),
                                 headers={"User-Agent": UA, **(headers or {})})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))


def resolve_tg(titles: list[str]) -> dict[str, str | None]:
    out: dict[str, str | None] = {}
    for i in range(0, len(titles), 50):
        batch = titles[i:i + 50]
        q = get_json(TG_API, {"action": "query", "titles": "|".join(batch), "redirects": 1, "format": "json"})["query"]
        hop = {}
        for k in ("normalized", "redirects"):
            for m in q.get(k, []):
                hop[m["from"]] = m["to"]
        existing = {p["title"] for p in q["pages"].values() if "missing" not in p}
        for t in batch:
            cur, seen = t, set()
            while cur in hop and cur not in seen:
                seen.add(cur)
                cur = hop[cur]
            out[t] = cur if cur in existing else None
    return out


def wikidata_ids(tg_titles: list[str]) -> dict[str, str]:
    forms = sorted({t for t in tg_titles} | {t.replace(" ", "_") for t in tg_titles})
    values = " ".join(json.dumps(f, ensure_ascii=False) for f in forms)
    q = f"SELECT ?item ?tg WHERE {{ VALUES ?tg {{ {values} }} ?item wdt:P11935 ?tg . }}"
    res = get_json(WD_SPARQL, {"query": q}, {"Accept": "application/sparql-results+json"})
    out = {}
    for b in res["results"]["bindings"]:
        out[b["tg"]["value"].replace("_", " ")] = b["item"]["value"].rsplit("/", 1)[1]
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    files = sorted(PLACES.glob("*.geojson"))
    docs = {p: json.loads(p.read_text(encoding="utf-8")) for p in files}
    feats = [f for d in docs.values() for f in d["features"]]
    titles = sorted({f["properties"].get("links", {}).get("tolkien_gateway") for f in feats} - {None})
    resolved = resolve_tg(titles)
    qids = wikidata_ids([t for t in resolved.values() if t])
    broken = [t for t, r in resolved.items() if r is None]
    for f in feats:
        links = f["properties"].setdefault("links", {})
        t = links.get("tolkien_gateway")
        if t and resolved.get(t):
            links["tolkien_gateway"] = resolved[t]
            if resolved[t] in qids:
                links["wikidata"] = qids[resolved[t]]
    print(f"{len(titles)} Tolkien Gateway titles: {len(titles) - len(broken)} ok, {len(broken)} missing")
    for t in broken:
        print(f"  MISSING: {t}")
    renamed = {t: r for t, r in resolved.items() if r and r != t}
    for t, r in renamed.items():
        print(f"  redirect: {t} -> {r}")
    print(f"{sum(1 for f in feats if f['properties']['links'].get('wikidata'))}/{len(feats)} places linked to Wikidata")
    if a.check:
        return 1 if broken else 0
    for p, d in docs.items():
        lines = [json.dumps(f, ensure_ascii=False, separators=(",", ":")) for f in d["features"]]
        head = {k: v for k, v in d.items() if k != "features"}
        p.write_text(json.dumps(head, ensure_ascii=False)[:-1] + ',"features":[\n' + ",\n".join(lines) + "\n]}\n",
                     encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
