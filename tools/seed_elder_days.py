"""Generator for Middle-earth east of Beleriand in the Elder Days (Dec 2026): the Sea of Helcar and Cuiviénen, the
Orocarni, the Iron Mountains' long eastern run with the ruin of Utumno, and the places the Great Journey names.

    python tools/seed_elder_days.py

Writes data/sources/<layer>/elder-days.geojson. After it has run, the geojson is the source of truth and can be
edited directly, as with the other seed scripts; this script records where each position came from.

Method (docs/TERRAIN.md, docs/DATA-MODEL.md): features are placed in MILES from Hobbiton (x east, y north), from the
relations and the few distances the texts give, never traced or measured off a map. The facts are in
docs/research/2026-12-great-journey.md.

The frame:
  * Cuiviénen. A bay on the eastern shore of the inland Sea of Helcar, far in the east, the mountains of the East
    (the Orocarni) behind it, many waters coming down to it from their heights (Silm ch. 3). Some 450 miles' march
    east or south-east of the Sea of Rhûn, the way going north about Helcar; some 2,000 miles from Eglarest as the
    crow flies (NoME, per Tolkien Gateway). Here: 450 miles from Rhûn's nearest shore in a straight line (480 by the
    north end of Helcar), 2,195 miles from Eglarest. The two distances cannot both be kept on a map that keeps the
    Sea of Rhûn where The Lord of the Rings has it: the first is kept, the second is a tenth too long
    (data/checks/distances.json).
  * Helcar. A great inland sea east of Mordor's open side. Its size is ours (speculative): 190 miles by 440.
  * The Orocarni. The Red Mountains, a long range from north to south in the east of the world, as the Blue
    Mountains stand in the west. Heights are interpretation.
  * The Iron Mountains. Raised by Melkor as a fence to Utumno, across the north of Middle-earth (Silm ch. 3, 14);
    the western length already drawn for Beleriand is carried on eastward. Utumno lay under them in the far north
    (Silm ch. 1, 3); where along them the texts do not agree. Here: in the midst of the north, on the range's
    southern side, in the ice.
  * The march. The Sea of Rhûn, the grasslands, the Great Forest and the Great River are those of the later maps;
    Atyamar, the "second home", lay on Anduin's east bank where Lórien later stood (NoME).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from pipeline.arda.grid import xy_to_lonlat  # noqa: E402

MI = 1609.344
HOBBITON_XY = (-300_000.0, 1_000_000.0)
OUT = ROOT / "data" / "sources"
NAME = "elder-days"


def ll(x, y):
    """Miles from Hobbiton -> display lon/lat."""
    lon, lat = xy_to_lonlat(HOBBITON_XY[0] + x * MI, HOBBITON_XY[1] + y * MI)
    return [round(float(lon), 5), round(float(lat), 5)]


def pt(x, y):
    return {"type": "Point", "coordinates": ll(x, y)}


def line(pts):
    return {"type": "LineString", "coordinates": [ll(*p) for p in pts]}


def poly(pts):
    ring = [ll(*p) for p in pts]
    return {"type": "Polygon", "coordinates": [ring + [ring[0]]]}


def moved(pts, d):
    return [(x + d[0], y + d[1]) for x, y in pts]


def rounded(pts, passes=2):
    """Corner-cutting (Chaikin) on a closed outline: a hand-set polygon without its corners."""
    for _ in range(passes):
        out = []
        for i, (ax, ay) in enumerate(pts):
            bx, by = pts[(i + 1) % len(pts)]
            out += [(ax * 0.75 + bx * 0.25, ay * 0.75 + by * 0.25), (ax * 0.25 + bx * 0.75, ay * 0.25 + by * 0.75)]
        pts = out
    return [(round(x, 1), round(y, 1)) for x, y in pts]


def F(fid, geom, geometry="sketch", dates=None, **props):
    props = {"id": fid, **{k: v for k, v in props.items() if v is not None}}
    props["confidence"] = {"geometry": geometry, **({"dates": dates} if dates else {})}
    return {"type": "Feature", "properties": props, "geometry": geom}


def V(frm=None, to=None):
    return {"from": frm, "to": to}


ELDER = V(None, "FA 590")            # what the War of Wrath and the breaking of the north unmade
# Cuiviénen and all about it were first set 30 miles farther east and 40 farther south; this brings the bay to 450
# miles from the Sea of Rhûn. The Orocarni moved west with it.
D = (-30, 40)
DX = (-30, 0)

# ------------------------------------------------------------ citations
S1 = "Silm: Of the Beginning of Days"
S3 = "Silm: Of the Coming of the Elves and the Captivity of Melkor"
S5 = "Silm: Of Eldamar and the Princes of the Eldalië"
S10 = "Silm: Of the Sindar"
S14 = "Silm: Of Beleriand and its Realms"
AA = "HoMe X: The Annals of Aman"
NOME = "NoME: The March of the Quendi"
AMB = "HoMe IV: The Ambarkanta"
PEO = "HoMe XII: Of Dwarves and Men"

S24 = "Silm: Of the Voyage of Eärendil and the War of Wrath"

# --------------------------------------------------------------------- land
land = [
    F("land/forochel-elder", poly([(-170, 380), (260, 380), (260, 980), (-170, 980)]), kind="land", valid=ELDER,
      sources=[S14, S24, "LotR: Appendix A I"], geometry="speculative",
      notes="Whole land where the Icebay of Forochel lies in later Ages. The Iron Mountains stood unbroken across "
      "the north in the Elder Days (Silm ch. 14); the north of the western world was rent and the sea came in when "
      "Beleriand was broken (Silm ch. 24). That the bay was made then is interpretation: no text dates it."),
]

# ------------------------------------------------------------------- relief
relief = [
    F("relief/orocarni", line(moved([(1535, 300), (1520, 180), (1500, 60), (1485, -60), (1478, -180), (1474, -300),
                                     (1478, -400), (1492, -500), (1515, -600), (1545, -700)], DX)),
      kind="ridge", crest_m=3300, width_km=80, style="alpine", name="Orocarni", sources=[S3, AMB],
      notes="The Mountains of the East, the Red Mountains, behind Cuiviénen: the waters of the Elves' first home came "
      "down from their heights (Silm ch. 3). A long range from north to south, as the Blue Mountains in the west "
      "(Ambarkanta, per Tolkien Gateway). Its line and heights are interpretation."),
    F("relief/orocarni-north", line(moved([(1492, 640), (1515, 520), (1528, 410), (1535, 300)], DX)),
      kind="ridge", crest_m=2700, width_km=64, style="alpine", sources=[S3, AMB], geometry="speculative",
      notes="Lower toward the north, where it comes near the Iron Mountains as the Blue Mountains do in the west. "
      "Speculative."),
    F("relief/orocarni-south", line(moved([(1545, -700), (1580, -800), (1612, -900), (1630, -1000), (1640, -1100)], DX)),
      kind="ridge", crest_m=2800, width_km=66, style="alpine", sources=[S3, AMB], geometry="speculative",
      notes="The range runs on south beyond the map. Speculative."),
    F("relief/cuivienen-vales", poly(rounded(moved([(1420, -330), (1452, -322), (1462, -380), (1460, -440), (1428, -452),
                                                    (1418, -412), (1428, -386), (1416, -360)], D))),
      kind="hills", relief_m=300, style="rolling", sources=[NOME], geometry="speculative",
      notes="The country between the bay and the mountains: valleys one beyond another, a great cliff on the east "
      "side with a waterfall, a firwood on a hill-side (NoME, per Tolkien Gateway)."),
    F("relief/cuivienen-cliffs", line(moved([(1417, -377), (1426, -378), (1430, -384), (1430, -390), (1426, -396),
                                             (1417, -397)], D)),
      kind="ridge", crest_m=760, width_km=15, style="worn", sources=[NOME], geometry="speculative",
      notes="High ground in a horseshoe about the mere, open to the west: the great cliff on its eastern side, from "
      "which the water falls (NoME, per Tolkien Gateway). It sets the map's piece of Cuiviénen into the land, its "
      "cliffs rising out of real slopes."),
    F("relief/ered-engrin-east", line([(0, 720), (120, 790), (280, 835), (450, 860), (620, 872), (790, 872),
                                       (960, 860), (1120, 835), (1270, 790), (1375, 710)]),
      kind="ridge", crest_m=3200, width_km=58, style="alpine", valid=ELDER, name="Iron Mountains", sources=[S3, S14],
      notes="The Iron Mountains carried on eastward across the north of Middle-earth, a great curve fencing Utumno; "
      "the western length (relief/ered-engrin) is Beleriand's. They were broken at the end of the First Age. "
      "Their line east of Beleriand is interpretation: the texts give only that they crossed the north."),
]

# -------------------------------------------------------------------- hydro
# The Sea of Helcar, set by hand. Its form follows the one relation Tolkien's own sketch of the world gives (HoMe IV,
# the Ambarkanta, map V): a broad oval longer from west to east than from north to south, the Red Mountains standing
# close behind its blunt eastern end. Redrawn from that relation, not traced; the capes and bays are ours. It lies
# north of the Ash Mountains' line, which leaves it room to run west; the bay of Cuiviénen is the notch in the east.
HELCAR = rounded([(1044, -350), (1058, -318), (1092, -296), (1136, -288), (1172, -268), (1214, -262), (1250, -272),
                  (1290, -254), (1330, -262), (1350, -300), (1356, -320), (1368, -328), (1382, -340), (1384, -354),
                  (1370, -364), (1356, -372), (1362, -396), (1350, -420), (1322, -436), (1280, -442), (1236, -432),
                  (1196, -436), (1150, -420), (1108, -402), (1072, -386), (1050, -370)])
hydro = [
    F("hydro/sea-of-helcar", poly(HELCAR), kind="lake", name="Sea of Helcar", valid=ELDER,
      sources=[S3, NOME, AMB], geometry="speculative",
      notes="The inland sea in the east of Middle-earth, Cuiviénen a bay on its eastern shore (Silm ch. 3). It did "
      "not outlast the Elder Days. A broad oval, longer from west to east, under the Red Mountains (the Ambarkanta, "
      "map V). Its size and its capes are ours: the texts give only that the march went north about it and that "
      "Cuiviénen lay some 450 miles from the Sea of Rhûn (NoME)."),
    F("hydro/cuivienen-falls", line(moved([(1482, -384), (1462, -379), (1444, -388), (1428, -384), (1410, -388)], D)),
      kind="river", valid=ELDER, sources=[S3, NOME],
      notes="The water that falls from the cliff east of the mere (NoME); the first sound the Elves heard was of "
      "water falling over stone (Silm ch. 3)."),
    F("hydro/cuivienen-north-water", line(moved([(1476, -296), (1448, -318), (1414, -334), (1372, -344)], D)),
      kind="river", valid=ELDER, sources=[S3], geometry="speculative",
      notes="Many waters flowed down to Cuiviénen from the heights in the east (Silm ch. 3). Unnamed."),
    F("hydro/cuivienen-south-water", line(moved([(1490, -486), (1458, -472), (1422, -462), (1384, -454)], D)),
      kind="river", valid=ELDER, sources=[S3], geometry="speculative", notes="As the last."),
]

# -------------------------------------------------------------------- cover
cover_f = [
    F("cover/wild-wood", poly(rounded(moved([(1382, -236), (1440, -222), (1482, -250), (1486, -400), (1500, -520),
                                             (1518, -640), (1462, -664), (1404, -640), (1404, -520), (1396, -460),
                                             (1392, -338)], D), 1)),
      kind="cover", biome="ancient-forest", name="Wild Wood", valid=ELDER, sources=[S3, NOME], geometry="speculative",
      notes="The woods about Cuiviénen under the mountains, where the Elves first walked; a grove of birches by a "
      "stream and a firwood on a hill-side are named (NoME, per Tolkien Gateway). Its bounds are ours."),
    F("cover/cuivienen-meadows", poly(rounded(moved([(1378, -332), (1420, -326), (1438, -362), (1438, -418), (1402, -436),
                                                     (1374, -420)], D), 1)),
      kind="cover", biome="grassland", valid=ELDER, sources=[NOME], geometry="speculative",
      notes="Green valleys about the head of the bay (NoME, per Tolkien Gateway): open ground in the wood, where the "
      "map's piece stands with its own birches and firs."),
]


# ------------------------------------------------------------------- places
def place(slug, x, y, ptype, name, tg, sources, valid=None, dates="inferred", **kw):
    names = name if isinstance(name, list) else [{"name": name}]
    return F(f"place/{slug}", pt(x, y), dates=dates, type=ptype, names=names,
             links={"tolkien_gateway": tg} if tg else None, sources=sources, valid=valid, **kw)


places = [
    place("cuivienen", 1390, -347, "landmark",
          [{"name": "Cuiviénen", "lang": "Quenya", "common": True}, {"name": "the Water of Awakening"},
           {"name": "Nen Echui", "lang": "Sindarin"}],
          "Cuiviénen", [S3, AA, NOME], ELDER, dates="canon", featured=True, culture="elf",
          notes="Where the Elves awoke under the stars (YT 1050), by a bay of the Sea of Helcar; from here the three "
          "hosts set out on the Great Journey (YT 1105). The Avari stayed."),
    place("sea-of-helcar", 1206, -352, "water", [{"name": "Sea of Helcar"}, {"name": "the Inland Sea"}],
          "Sea of Helcar", [S3, NOME], ELDER, featured=True),
    place("orocarni", 1474, -130, "range",
          [{"name": "Orocarni", "lang": "Quenya", "common": True}, {"name": "the Red Mountains"},
           {"name": "the Mountains of the East"}], "Orocarni", [S3, AMB]),
    place("utumno", 700, 846, "ruin", [{"name": "Utumno"}, {"name": "Udûn", "lang": "Sindarin"}], "Utumno",
          [S1, S3, AA], ELDER, featured=True, culture="shadow",
          notes="Melkor's first and greatest stronghold, delved under the Iron Mountains in the far north. The Valar "
          "broke its gates and unroofed its pits in the Battle of the Powers (YT 1090 to 1099) and led Melkor away "
          "in chains; many vaults under it were never found (Silm ch. 3). A ruin on every map after YT 1099. Where "
          "along the range it lay the texts do not settle: set in the midst of the north."),
    place("atyamar", 530, -206, "dwelling", [{"name": "Atyamar", "lang": "Quenya", "common": True},
                                             {"name": "the Second Home"}],
          "Atyamar", [NOME], V("YT 1115", "FA 590"), culture="elf", geometry="inferred",
          notes="The second home of the Eldar on the march, on the east bank of Anduin where Lórien later stood; "
          "the Vanyar and Noldor dwelt there long, and the Teleri after them. Lenwë's people, the Nandor, would not "
          "cross the river and stayed for a great age (NoME, per Tolkien Gateway; Silm ch. 3)."),
    place("mouths-of-sirion", -626, -27, "water", "Mouths of Sirion", "Mouths of Sirion", [S5, S10, S14], ELDER,
          notes="Where the Teleri dwelt long by the sea under Olwë, and Ossë and Uinen befriended them (Silm ch. 5)."),
    place("isle-of-balar", -650, -124, "landmark", [{"name": "Isle of Balar"}, {"name": "Balar"}], "Isle of Balar",
          [S5, S14], V("YT 1132", "FA 590"), dates="canon",
          notes="The eastern horn of the island on which Ulmo bore the Eldar over the sea: it ran aground in the "
          "shoals off Sirion's mouths and broke away (Silm ch. 5)."),
]


def write(layer, feats, comment):
    path = OUT / layer / f"{NAME}.geojson"
    feats = sorted(feats, key=lambda f: f["properties"]["id"])
    body = ",\n".join(json.dumps(f, ensure_ascii=False, separators=(",", ":")) for f in feats)
    path.write_text('{"type":"FeatureCollection","comment":' + json.dumps(comment, ensure_ascii=False)
                    + ',"features":[\n' + body + "\n]}\n", encoding="utf-8")
    print(f"  {path.relative_to(ROOT)}: {len(feats)}")


if __name__ == "__main__":
    layers = {"land": (land, "Land of the Elder Days that the breaking of the north unmade (tools/seed_elder_days.py)."),
              "relief": (relief, "The east and north of Middle-earth in the Elder Days: the Orocarni, the Iron Mountains' eastern run. Heights are interpretation."),
              "hydro": (hydro, "The Sea of Helcar and the waters of Cuiviénen. Placed from the text (tools/seed_elder_days.py), never traced."),
              "cover": (cover_f, "Woods of the far east in the Elder Days."),
              "places": (places, "Places of the Elder Days east of Beleriand. Descriptions come from the linked Tolkien Gateway page.")}
    for layer, (feats, comment) in layers.items():
        mine = OUT / layer / f"{NAME}.geojson"
        old = {}
        if mine.exists():     # a re-run keeps what was linked since (Wikidata ids)
            for f in json.loads(mine.read_text(encoding="utf-8"))["features"]:
                old[f["properties"]["id"]] = f["properties"]
        for f in feats:
            p, o = f["properties"], old.get(f["properties"]["id"], {})
            if "links" in o:
                p["links"] = {**o["links"], **p.get("links", {})}
        write(layer, feats, comment)
