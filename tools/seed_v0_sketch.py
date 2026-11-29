"""One-off generator for the v0 SKETCH of Arda (run once, Nov 2026).

Why this exists: no open-licensed Middle-earth geodata exists (see
docs/research/2026-11-landscape.md). Rather than trace published maps, which
are the Tolkien Estate's copyright, this script places features from distances
and directions given in the texts, plus rough relative positions, measured
in MILES FROM HOBBITON (x east, y north), Tolkien's own unit.

After it has run, data/sources/*.geojson is the source of truth and is edited
directly; this script is kept only to document where v0 came from. Every
feature it writes is marked confidence.geometry = "sketch".

Anchors used:
  * Hobbiton and Rivendell on the same latitude; Minas Tirith 600 miles south
    (Letters 294).
  * The Shire: 40 leagues from the Far Downs to the Brandywine Bridge, 50 from
    the northern moors to the southern marshes (LotR Prologue).
  * Hollin is 45 leagues as the crow flies from Rivendell (FR II-3).
  * Moria is about 40 miles from the West-gate to the East-gate (FR II-4).
  * Mount Doom stands about 80 miles east of the Morgai (Sauron Defeated, Third Map notes);
    its cone rises some 3000 ft on a base half again as high (RotK VI-3).
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from pipeline.arda.grid import xy_to_lonlat  # noqa: E402

MI = 1609.344
HOBBITON_XY = (-300_000.0, 1_000_000.0)   # Arda Grid metres (see data/reference/crs.json)
OUT = ROOT / "data" / "sources"

SKETCH = {"geometry": "sketch"}


def ll(x, y):
    lon, lat = xy_to_lonlat(HOBBITON_XY[0] + x * MI, HOBBITON_XY[1] + y * MI)
    return [round(float(lon), 5), round(float(lat), 5)]


def pt(x, y):
    return {"type": "Point", "coordinates": ll(x, y)}


def line(pts):
    return {"type": "LineString", "coordinates": [ll(*p) for p in pts]}


def poly(pts):
    ring = [ll(*p) for p in pts]
    return {"type": "Polygon", "coordinates": [ring + [ring[0]]]}


def blob(cx, cy, rx, ry, n=28, wobble=0.10, seed=0):
    """A smooth irregular oval: a stand-in shape until someone draws the real one."""
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        w = 1 + wobble * (math.sin(3 * a + seed) * 0.6 + math.sin(5 * a + 2 * seed) * 0.4)
        pts.append((cx + rx * w * math.cos(a), cy + ry * w * math.sin(a)))
    return poly(pts)


def ring_line(cx, cy, r, n=24):
    pts = [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n + 1)]
    return line(pts)


def star(cx, cy, lobes, core=55, reach=75, n=120):
    """Númenor's five-pointed shape (UT: A Description of Númenor)."""
    pts = []
    for i in range(n):
        a = 360 * i / n
        lobe = 0.0
        for ang in lobes:
            d = abs((a - ang + 180) % 360 - 180) * 1.6
            if d < 90:
                lobe = max(lobe, math.cos(math.radians(d)) ** 2)
        r = core + reach * lobe
        pts.append((cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a))))
    return poly(pts)


def F(fid, geom, **props):
    props = {"id": fid, **props}
    props.setdefault("confidence", dict(SKETCH))
    return {"type": "Feature", "properties": props, "geometry": geom}


def V(frm=None, to=None):
    return {"from": frm, "to": to}


def write(layer, name, feats, comment):
    path = OUT / layer / f"{name}.geojson"
    path.parent.mkdir(parents=True, exist_ok=True)
    feats = sorted(feats, key=lambda f: f["properties"]["id"])
    lines = [json.dumps(f, ensure_ascii=False, separators=(",", ":")) for f in feats]
    body = ",\n".join(lines)
    path.write_text('{"type":"FeatureCollection","comment":' + json.dumps(comment, ensure_ascii=False)
                    + ',"features":[\n' + body + "\n]}\n", encoding="utf-8")
    print(f"  {path.relative_to(ROOT)}: {len(feats)}")


# --------------------------------------------------------------------- land
MAIN = [(-50, 935), (1743, 935), (1743, -2178), (380, -2178), (350, -1700), (420, -1350), (520, -1150),
        (560, -1060), (500, -1010), (540, -985), (610, -1000), (660, -940), (700, -870), (735, -815),
        (745, -800), (725, -805), (680, -790), (600, -785), (575, -805), (550, -790), (520, -770),
        (450, -735), (380, -725), (300, -760), (255, -770), (250, -720), (270, -690), (225, -645),
        (150, -565), (100, -445), (95, -335), (55, -300), (10, -268), (-60, -245), (-150, -232),
        (-250, -185), (-310, -110), (-335, -60), (-260, -40), (-190, -22), (-140, -10), (-145, 2),
        (-200, -6), (-270, -22), (-340, -32), (-330, 40), (-310, 150), (-280, 260), (-200, 340),
        (-140, 400), (-80, 430), (60, 450), (180, 470), (230, 520), (150, 540), (40, 560), (-40, 580),
        (-20, 650), (-60, 760)]
BELERIAND = [(-150, 935), (-900, 935), (-880, 600), (-850, 470), (-835, 390), (-800, 300), (-790, 200),
             (-780, 80), (-775, -30), (-700, -120), (-640, -190), (-600, -225), (-560, -240), (-480, -255),
             (-380, -265), (-280, -260), (-150, -240)]
NUMENOR_C = (-1550, -330)
NUMENOR_LOBES = {"Forostar": 95, "Andustar": 165, "Hyarnustar": 222, "Hyarrostar": 298, "Orrostar": 28}


def N(dx, dy):
    return NUMENOR_C[0] + dx, NUMENOR_C[1] + dy


land = [
    F("land/middle-earth", poly(MAIN), kind="land", name="Middle-earth (mainland)",
      sources=["LotR: General map (shape not traced)", "Letters: 294"]),
    F("land/beleriand", poly(BELERIAND), kind="land", name="Beleriand", valid=V(None, "FA 590"),
      sources=["Silm: Of Beleriand and its Realms", "Silm: Of the Voyage of Eärendil and the War of Wrath"]),
    F("land/balar", blob(-610, -300, 45, 35, seed=1), kind="land", name="Isle of Balar", valid=V(None, "FA 590"),
      sources=["Silm: Of Beleriand and its Realms"]),
    F("land/tol-fuin", blob(-560, 360, 40, 22, seed=2), kind="land", name="Tol Fuin", valid=V("SA 1"),
      sources=["LotR: General map", "UT: Index"], notes="Remnant of Dorthonion after the drowning of Beleriand."),
    F("land/himling", blob(-420, 330, 15, 11, seed=3), kind="land", name="Himling", valid=V("SA 1"),
      sources=["LotR: General map"], notes="Remnant of the hill of Himring."),
    F("land/numenor", star(*NUMENOR_C, NUMENOR_LOBES.values()), kind="land", name="Númenor (Elenna)",
      valid=V("SA 1", "SA 3319"), confidence={"geometry": "speculative"},
      sources=["UT: A Description of Númenor", "Silm: Akallabêth"],
      notes="Shape from the five promontories described in UT. Its distance from Middle-earth is a guess."),
]

# ------------------------------------------------------------------- relief
def ridge(fid, pts, crest, width_km, style="alpine", valid=None, **kw):
    return F(f"relief/{fid}", line(pts), kind="ridge", crest_m=crest, width_km=width_km, style=style,
             **({"valid": valid} if valid else {}), **kw)


def peak(fid, x, y, elev, radius_km=10, valid=None, **kw):
    return F(f"relief/{fid}", pt(x, y), kind="peak", elevation_m=elev, radius_km=radius_km,
             **({"valid": valid} if valid else {}), **kw)


def hills(fid, geom, relief, valid=None, **kw):
    return F(f"relief/{fid}", geom, kind="hills", relief_m=relief, **({"valid": valid} if valid else {}), **kw)


def plateau(fid, geom, base, valid=None, **kw):
    return F(f"relief/{fid}", geom, kind="plateau", base_m=base, edge_km=40,
             **({"valid": valid} if valid else {}), **kw)


FA, SA_NUM = V(None, "FA 590"), V("SA 1", "SA 3319")
relief = [
    ridge("misty-mountains", [(465, 330), (458, 230), (452, 120), (450, 30), (448, -60), (442, -160),
                              (430, -260), (410, -370), (388, -462)], 2700, 70, name="Misty Mountains",
          sources=["LotR: General map", "Hobbit: ch. 4"]),
    ridge("grey-mountains", [(465, 330), (560, 345), (680, 335), (790, 320)], 2300, 55, name="Grey Mountains",
          sources=["Hobbit: Thror's Map description", "LotR: Appendix A III"]),
    ridge("mountains-of-angmar", [(385, 300), (430, 320)], 1500, 35, name="Mountains of Angmar",
          sources=["LotR: Appendix A I"]),
    ridge("ered-luin-north", [(-195, 340), (-212, 180), (-210, 20)], 1800, 55, "worn", name="Ered Luin (north)",
          sources=["Silm: Of Beleriand and its Realms", "LotR: Prologue"]),
    ridge("ered-luin-south", [(-235, -60), (-252, -150), (-282, -225)], 1700, 55, "worn", name="Ered Luin (south)",
          sources=["Silm: Of Beleriand and its Realms"]),
    ridge("ered-luin-unbroken", [(-210, 20), (-222, -20), (-235, -60)], 1700, 55, "worn", valid=FA,
          name="Ered Luin (before the breach of Lhûn)", sources=["Silm: Of the Voyage of Eärendil and the War of Wrath"],
          notes="The Gulf of Lhûn broke through the Blue Mountains at the end of the First Age."),
    ridge("ered-luin-far-north", [(-195, 340), (-200, 600)], 1900, 55, "worn", valid=FA,
          name="Ered Luin (northern reach)", confidence={"geometry": "speculative"},
          sources=["HoMe IV: Ambarkanta maps"]),
    ridge("white-mountains", [(365, -572), (418, -572), (485, -612), (560, -622), (640, -615), (693, -603)],
          2600, 50, name="White Mountains (Ered Nimrais)", sources=["LotR: General map", "RotK V-1"]),
    ridge("white-mountains-west", [(365, -572), (320, -630), (290, -700), (262, -755)], 1600, 35,
          name="White Mountains (western arm to Andrast)", sources=["UT: The Drúedain"]),
    ridge("ephel-duath", [(792, -462), (790, -540), (795, -640), (812, -760), (900, -775), (1050, -745), (1130, -720)],
          2200, 32, name="Ephel Dúath", sources=["TT IV-3", "RotK VI-2"]),
    ridge("ered-lithui", [(792, -462), (900, -438), (1040, -436), (1150, -470)], 2000, 35, "volcanic",
          name="Ered Lithui (Ash Mountains)", sources=["RotK VI-2"]),
    ridge("morgai", [(825, -490), (830, -560), (822, -640)], 900, 10, "volcanic", name="Morgai",
          sources=["RotK VI-2"]),
    ridge("iron-hills", [(880, 250), (930, 262), (990, 255)], 1200, 35, "worn", name="Iron Hills",
          sources=["Hobbit: ch. 17", "LotR: Appendix A III"]),
    ridge("mountains-of-mirkwood", [(640, 150), (690, 110), (720, 95)], 800, 20, "worn",
          name="Mountains of Mirkwood (Emyn Duir)", sources=["Hobbit: ch. 8", "UT: Index"]),
    ridge("weather-hills", [(205, 75), (205, 30), (203, -8)], 350, 15, "hills", name="Weather Hills",
          sources=["FR I-11"]),
    peak("gundabad", 465, 330, 3300, 14, name="Mount Gundabad", sources=["LotR: Appendix A III"]),
    peak("caradhras", 440, -155, 4100, 10, name="Caradhras", sources=["FR II-3"]),
    peak("celebdil", 447, -168, 3900, 9, name="Celebdil", sources=["FR II-3"]),
    peak("fanuidhol", 452, -148, 3800, 9, name="Fanuidhol", sources=["FR II-3"]),
    peak("methedras", 388, -462, 3100, 10, name="Methedras", sources=["TT III-8"]),
    peak("thrihyrne", 418, -572, 2900, 8, name="Thrihyrne", sources=["TT III-7"]),
    peak("starkhorn", 487, -618, 3400, 9, name="Starkhorn", sources=["RotK V-3"]),
    peak("mindolluin", 692, -603, 2700, 9, name="Mindolluin", sources=["RotK V-1"]),
    peak("erebor", 795, 230, 2300, 13, name="Erebor, the Lonely Mountain", sources=["Hobbit: ch. 11"]),
    peak("orodruin", 880, -580, 1950, 9, name="Orodruin (Mount Doom)",
         sources=["RotK VI-3", "Sauron Defeated: The Third Map"],
         notes="Base ~3000 ft above the plain, cone half as high again: ~1,370 m above Gorgoroth."),
    peak("weathertop", 203, -8, 560, 4, name="Weathertop (Amon Sûl)", sources=["FR I-11"]),
    plateau("gorgoroth", poly([(800, -475), (950, -450), (1100, -455), (1120, -560), (1040, -610), (900, -640),
                               (830, -640), (805, -560)]), 650, name="Plateau of Gorgoroth", sources=["RotK VI-2"]),
    plateau("nurn", poly([(830, -640), (900, -640), (1040, -610), (1120, -560), (1130, -710), (1050, -735),
                          (900, -760), (815, -750)]), 350, name="Nurn", sources=["RotK VI-2"]),
    hills("north-downs", blob(105, 90, 40, 18, seed=4), 300, name="North Downs", sources=["LotR: Appendix A I"]),
    hills("south-downs", blob(175, -42, 25, 15, seed=5), 250, name="South Downs", sources=["FR I-11"]),
    hills("barrow-downs", blob(90, -30, 18, 10, seed=6), 220, name="Barrow-downs", sources=["FR I-8"]),
    hills("white-downs", blob(-55, -3, 12, 8, seed=7), 150, name="White Downs", sources=["LotR: Prologue"]),
    hills("tower-hills", blob(-82, -3, 6, 10, seed=8), 280, name="Tower Hills (Emyn Beraid)", sources=["LotR: Prologue"]),
    hills("green-hill-country", blob(10, -20, 25, 10, seed=9), 120, name="Green Hill Country", sources=["FR I-3"]),
    hills("hills-of-evendim", blob(20, 135, 35, 15, seed=10), 250, name="Hills of Evendim", sources=["LotR: General map"]),
    hills("ettenmoors", blob(410, 130, 35, 55, seed=11), 650, name="Ettenmoors", sources=["FR I-12"]),
    hills("trollshaws", blob(365, 12, 25, 18, seed=12), 380, name="Trollshaws", sources=["Hobbit: ch. 2", "FR I-12"]),
    hills("emyn-muil", blob(570, -385, 40, 45, seed=13), 380, name="Emyn Muil", sources=["TT IV-1"]),
    hills("emyn-arnen", blob(735, -618, 10, 8, seed=14), 300, name="Emyn Arnen", sources=["RotK VI-5"]),
    # First Age
    ridge("ered-wethrin", [(-790, 230), (-720, 290), (-650, 330), (-620, 380), (-620, 440)], 2400, 40, valid=FA,
          name="Ered Wethrin (Mountains of Shadow)", sources=["Silm: Of Beleriand and its Realms"]),
    ridge("ered-lomin", [(-800, 350), (-780, 460)], 1800, 30, valid=FA, name="Ered Lómin",
          sources=["Silm: Of Beleriand and its Realms"]),
    F("relief/echoriath", ring_line(-560, 230, 28), kind="ridge", crest_m=2400, width_km=25, style="alpine",
      valid=FA, name="Echoriath (Encircling Mountains)", sources=["Silm: Of Tuor and the Fall of Gondolin"]),
    ridge("ered-gorgoroth", [(-610, 288), (-430, 288)], 1800, 20, valid=FA, name="Ered Gorgoroth",
          sources=["Silm: Of Beleriand and its Realms"]),
    ridge("ered-engrin", [(-900, 640), (-600, 615), (-300, 650), (0, 720)], 3000, 60, valid=FA,
          name="Ered Engrin (Iron Mountains)", confidence={"geometry": "speculative"},
          sources=["Silm: Of Beleriand and its Realms", "HoMe IV: Ambarkanta maps"]),
    peak("thangorodrim", -500, 560, 5000, 25, valid=FA, name="Thangorodrim",
         sources=["Silm: Of the Return of the Noldor"]),
    peak("amon-rudh", -620, 60, 900, 6, valid=FA, name="Amon Rûdh", sources=["Silm: Of Túrin Turambar"]),
    peak("himring", -420, 330, 1100, 10, valid=FA, name="Himring", sources=["Silm: Of Beleriand and its Realms"]),
    plateau("dorthonion", poly([(-610, 290), (-430, 290), (-420, 365), (-610, 365)]), 900, valid=FA,
            name="Dorthonion", sources=["Silm: Of Beleriand and its Realms"]),
    hills("taur-en-faroth", blob(-690, 100, 12, 28, seed=15), 450, valid=FA, name="Taur-en-Faroth",
          sources=["Silm: Of Beleriand and its Realms"]),
    # Númenor
    peak("meneltarma", *N(0, 0), 2600, 16, valid=SA_NUM, name="Meneltarma",
         sources=["UT: A Description of Númenor"], confidence={"geometry": "speculative"}),
    plateau("mittalmar", blob(*N(0, 0), 50, 45, seed=16), 280, valid=SA_NUM, name="Mittalmar",
            sources=["UT: A Description of Númenor"], confidence={"geometry": "speculative"}),
    hills("forostar", blob(*N(5, 95), 25, 30, seed=17), 500, valid=SA_NUM, name="Forostar",
          sources=["UT: A Description of Númenor"], confidence={"geometry": "speculative"}),
]

# -------------------------------------------------------------------- hydro
def river(fid, pts, name, sources, valid=None, **kw):
    return F(f"hydro/{fid}", line(pts), kind="river", name=name, sources=sources,
             **({"valid": valid} if valid else {}), **kw)


def lake(fid, geom, name, sources, valid=None, **kw):
    return F(f"hydro/{fid}", geom, kind="lake", name=name, sources=sources, **({"valid": valid} if valid else {}), **kw)


hydro = [
    river("baranduin", [(25, 100), (42, 50), (51, 8), (50, -15), (46, -60), (42, -110), (30, -190), (8, -262)],
          "Brandywine (Baranduin)", ["LotR: Prologue"]),
    river("lhun", [(-180, 250), (-160, 150), (-150, 60), (-142, -2)], "Lhûn", ["LotR: General map"]),
    river("mitheithel-gwathlo", [(395, 175), (350, 90), (310, 10), (300, -18), (285, -80), (270, -130), (230, -170),
                                 (190, -200), (140, -260), (100, -330)], "Hoarwell and Greyflood",
          ["FR I-12", "UT: The History of Galadriel and Celeborn"]),
    river("bruinen", [(440, 25), (415, 8), (388, -6), (340, -50), (285, -120)], "Bruinen (Loudwater)", ["FR I-12"]),
    river("glanduin", [(425, -170), (370, -190), (310, -215), (250, -195)], "Glanduin", ["UT: Index"]),
    river("isen", [(380, -480), (385, -520), (372, -545), (320, -570), (260, -600), (222, -640)], "Isen", ["TT III-8"]),
    river("anduin", [(500, 315), (515, 200), (520, 100), (522, 20), (518, -60), (515, -110), (520, -210), (530, -290),
                     (538, -345), (543, -370), (545, -385), (546, -405), (565, -430), (595, -460), (640, -500),
                     (690, -540), (715, -575), (718, -600), (712, -620), (725, -680), (745, -735), (742, -790),
                     (738, -812)], "Anduin, the Great River", ["FR II-9", "RotK: Appendix A"]),
    river("celebrant", [(462, -172), (490, -205), (520, -222)], "Celebrant (Silverlode)", ["FR II-6"]),
    river("gladden", [(460, -80), (490, -100), (515, -110)], "Gladden", ["LotR: Appendix A"]),
    river("entwash", [(440, -470), (500, -470), (560, -462), (595, -460)], "Entwash", ["TT III-2"]),
    river("forest-river", [(690, 300), (700, 200), (705, 165), (750, 162), (788, 162)], "Forest River",
          ["Hobbit: ch. 9"]),
    river("celduin", [(795, 215), (792, 175), (790, 150), (820, 80), (850, 20), (852, -15)], "River Running (Celduin)",
          ["Hobbit: ch. 10"]),
    river("carnen", [(930, 240), (905, 150), (880, 70), (855, 30)], "Carnen (Redwater)", ["LotR: General map"]),
    river("poros", [(870, -775), (820, -790), (760, -795)], "Poros", ["LotR: Appendix A"]),
    lake("nenuial", blob(22, 118, 28, 13, seed=20), "Lake Evendim (Nenuial)", ["LotR: Appendix A I"]),
    lake("long-lake", blob(790, 160, 6, 22, seed=21), "Long Lake", ["Hobbit: ch. 10"]),
    lake("nen-hithoel", blob(545, -387, 4, 14, seed=22), "Nen Hithoel", ["FR II-9"]),
    lake("sea-of-rhun", blob(930, -60, 100, 75, wobble=0.15, seed=23), "Sea of Rhûn", ["LotR: General map"],
         surface_m=60),
    lake("nurnen", blob(1010, -690, 65, 30, seed=24), "Sea of Núrnen", ["RotK VI-2"], surface_m=300),
    river("sirion", [(-640, 370), (-605, 300), (-598, 220), (-585, 120), (-575, 20), (-565, -90), (-560, -238)],
          "Sirion", ["Silm: Of Beleriand and its Realms"], valid=FA),
    river("narog", [(-720, 320), (-700, 200), (-690, 100), (-650, -20), (-600, -110), (-566, -120)], "Narog",
          ["Silm: Of Beleriand and its Realms"], valid=FA),
    river("gelion", [(-415, 335), (-385, 230), (-370, 100), (-350, -50), (-320, -170), (-300, -258)], "Gelion",
          ["Silm: Of Beleriand and its Realms"], valid=FA),
    river("esgalduin", [(-500, 285), (-480, 180), (-470, 120), (-520, 70), (-578, 60)], "Esgalduin",
          ["Silm: Of Beleriand and its Realms"], valid=FA),
    lake("mithrim", blob(-705, 360, 18, 10, seed=25), "Lake Mithrim", ["Silm: Of the Return of the Noldor"], valid=FA),
    lake("ivrin", blob(-722, 318, 5, 4, seed=26), "Eithel Ivrin", ["Silm: Of Túrin Turambar"], valid=FA),
]

# -------------------------------------------------------------------- cover
def cover(fid, geom, biome, name, sources, valid=None, **kw):
    return F(f"cover/{fid}", geom, kind="cover", biome=biome, name=name, sources=sources,
             **({"valid": valid} if valid else {}), **kw)


MIRK = poly([(560, 275), (700, 290), (770, 270), (780, 150), (735, 125), (725, 40), (765, 5), (745, -120),
             (690, -140), (665, -235), (575, -235), (552, -100), (555, 100)])
SHIRE = poly([(-62, 55), (45, 60), (50, 8), (50, -15), (60, -10), (62, -38), (45, -40), (40, -95), (-40, -95),
              (-62, -10)])
DATES_INFERRED = {"geometry": "sketch", "dates": "inferred"}
covers = [
    cover("greenwood", MIRK, "broadleaf-forest", "Greenwood the Great", ["LotR: Appendix B"], V(None, "TA 1049")),
    cover("mirkwood", MIRK, "ancient-forest", "Mirkwood", ["LotR: Appendix B", "Hobbit: ch. 8"], V("TA 1050"),
          character="dark"),
    cover("old-forest", blob(78, -22, 18, 16, seed=30), "ancient-forest", "Old Forest", ["FR I-6"], character="old-forest"),
    cover("fangorn", blob(430, -475, 40, 45, seed=31), "ancient-forest", "Fangorn Forest", ["TT III-4"],
          character="ent-forest"),
    cover("lothlorien", blob(505, -210, 25, 22, seed=32), "broadleaf-forest", "Lothlórien", ["FR II-6"],
          V("SA 1350"), character="mallorn", confidence=DATES_INFERRED),
    cover("trollshaws", blob(365, 12, 25, 18, seed=33), "woodland", "Trollshaws", ["FR I-12"]),
    cover("chetwood", blob(140, -2, 15, 8, seed=34), "woodland", "Chetwood", ["FR I-9"]),
    cover("druadan-forest", blob(650, -590, 25, 10, seed=35), "broadleaf-forest", "Drúadan Forest", ["RotK V-5"]),
    cover("eryn-vorn", blob(-40, -220, 25, 12, seed=36), "broadleaf-forest", "Eryn Vorn", ["UT: Index"]),
    cover("ithilien", poly([(722, -480), (785, -480), (790, -560), (795, -700), (745, -720), (730, -640), (722, -560)]),
          "mediterranean", "Ithilien", ["TT IV-4"]),
    cover("eriador-old-forests", poly([(60, -180), (330, -180), (340, -300), (300, -470), (150, -520), (80, -440),
                                       (60, -300)]), "ancient-forest", "Primeval forests of Minhiriath and Enedwaith",
          ["UT: The History of Galadriel and Celeborn, Appendix D (The Port of Lond Daer)"], V("SA 1", "SA 1700"),
          confidence=DATES_INFERRED,
          notes="Felled by Númenórean shipwrights during the Second Age; the date of loss is approximate."),
    cover("shire", SHIRE, "farmland", "The Shire", ["LotR: Prologue"], V("TA 1601")),
    cover("bree-land", blob(122, -12, 12, 7, seed=37), "farmland", "Bree-land", ["FR I-9"], V("TA 1"),
          confidence=DATES_INFERRED),
    cover("pelennor", blob(705, -605, 10, 8, seed=38), "farmland", "Pelennor Fields", ["RotK V-1"], V("SA 3320"),
          confidence=DATES_INFERRED),
    cover("rohan", poly([(390, -500), (470, -480), (600, -475), (640, -520), (600, -580), (500, -585), (420, -560)]),
          "grassland", "Calenardhon / Rohan", ["TT III-2"]),
    cover("entwives-gardens", blob(560, -285, 40, 45, seed=39), "farmland", "Gardens of the Entwives",
          ["TT III-4"], V(None, "SA 3428"), confidence={"geometry": "sketch", "dates": "speculative"}),
    cover("brown-lands", blob(560, -285, 40, 45, seed=39), "barren", "Brown Lands", ["TT III-4", "FR II-9"],
          V("SA 3429"), confidence={"geometry": "sketch", "dates": "speculative"}),
    cover("dead-marshes", blob(752, -452, 32, 14, seed=40), "wetland", "Dead Marshes", ["TT IV-2"], V("TA 1"),
          confidence=DATES_INFERRED),
    cover("dagorlad", blob(830, -430, 40, 22, seed=41), "barren", "Dagorlad", ["TT IV-2", "LotR: Appendix B"],
          V("SA 3434")),
    cover("gorgoroth", poly([(805, -480), (950, -460), (1000, -520), (960, -620), (840, -635), (812, -560)]),
          "blasted", "Gorgoroth", ["RotK VI-2"], V("SA 1000"), confidence=DATES_INFERRED),
    cover("desolation-of-smaug", blob(795, 215, 35, 30, seed=42), "blasted", "Desolation of the Dragon",
          ["Hobbit: ch. 11"], V("TA 2770", "TA 2941")),
    cover("midgewater", blob(160, -10, 14, 6, seed=43), "wetland", "Midgewater Marshes", ["FR I-11"]),
    cover("wetwang", blob(590, -458, 18, 12, seed=44), "wetland", "Wetwang (Nindalf)", ["FR II-9"]),
    cover("gladden-fields", blob(512, -110, 10, 7, seed=45), "wetland", "Gladden Fields", ["UT: The Disaster of the Gladden Fields"]),
    cover("swanfleet", blob(300, -212, 22, 10, seed=46), "wetland", "Swanfleet (Nin-in-Eilph)", ["UT: Index"]),
    cover("forodwaith", poly([(-60, 935), (1743, 935), (1743, 480), (900, 440), (500, 420), (250, 470), (-40, 580)]),
          "tundra", "Forodwaith", ["LotR: Appendix A I"],
          notes="The lingering cold of Morgoth's realm (Appendix A) makes the north colder than its latitude."),
    cover("northern-ice", poly([(-60, 935), (1743, 935), (1743, 820), (-50, 820)]), "ice", "Northern ice",
          ["LotR: Appendix A I"], confidence={"geometry": "speculative"}),
    # First Age
    cover("doriath", blob(-480, 140, 90, 70, seed=47), "broadleaf-forest", "Doriath (Neldoreth and Region)",
          ["Silm: Of Beleriand and its Realms"], FA),
    cover("ard-galen", poly([(-760, 380), (-300, 380), (-300, 460), (-760, 460)]), "grassland", "Ard-galen",
          ["Silm: Of Beleriand and its Realms"], V(None, "FA 454")),
    cover("anfauglith", poly([(-760, 380), (-300, 380), (-300, 460), (-760, 460)]), "blasted", "Anfauglith",
          ["Silm: Of the Ruin of Beleriand"], V("FA 455", "FA 590")),
    cover("dorthonion-pines", blob(-520, 325, 90, 35, seed=48), "conifer-forest", "Pine forests of Dorthonion",
          ["Silm: Of Beleriand and its Realms"], V(None, "FA 454")),
    cover("taur-nu-fuin", blob(-520, 325, 90, 35, seed=48), "ancient-forest", "Taur-nu-Fuin",
          ["Silm: Of the Ruin of Beleriand"], V("FA 455", "FA 590"), character="dark"),
    cover("nan-elmoth", blob(-400, 150, 20, 22, seed=49), "ancient-forest", "Nan Elmoth", ["Silm: Of Eöl and Maeglin"], FA),
    cover("brethil", blob(-620, 190, 22, 20, seed=50), "broadleaf-forest", "Forest of Brethil",
          ["Silm: Of Beleriand and its Realms"], FA),
    cover("ossiriand", blob(-320, 40, 55, 150, seed=51), "broadleaf-forest", "Ossiriand", ["Silm: Of Beleriand and its Realms"], FA),
    cover("fens-of-sirion", blob(-562, -60, 15, 25, seed=52), "wetland", "Fens of Sirion",
          ["Silm: Of Beleriand and its Realms"], FA),
    # Númenor
    cover("andustar-pines", blob(*N(-95, 15), 30, 25, seed=53), "conifer-forest", "Pine woods of Andustar",
          ["UT: A Description of Númenor"], SA_NUM, confidence={"geometry": "speculative"}),
    cover("nisimaldar", blob(*N(-80, -20), 18, 14, seed=54), "broadleaf-forest", "Nísimaldar",
          ["UT: A Description of Númenor"], SA_NUM, confidence={"geometry": "speculative"}),
    cover("hyarnustar-vineyards", blob(*N(-60, -80), 30, 25, seed=55), "farmland", "Vineyards of Hyarnustar",
          ["UT: A Description of Númenor"], SA_NUM, confidence={"geometry": "speculative"}),
    cover("mittalmar-pastures", blob(*N(0, 0), 45, 40, seed=56), "grassland", "Pastures of Mittalmar",
          ["UT: A Description of Númenor"], SA_NUM, confidence={"geometry": "speculative"}),
    cover("forostar-heath", blob(*N(5, 95), 25, 30, seed=57), "heath", "Forostar", ["UT: A Description of Númenor"],
          SA_NUM, confidence={"geometry": "speculative"}),
    cover("hyarrostar-woods", blob(*N(55, -85), 28, 25, seed=58), "broadleaf-forest", "Woods of Hyarrostar",
          ["UT: A Description of Númenor"], SA_NUM, confidence={"geometry": "speculative"}),
    cover("orrostar-fields", blob(*N(85, 40), 25, 20, seed=59), "farmland", "Cornlands of Orrostar",
          ["UT: A Description of Númenor"], SA_NUM, confidence={"geometry": "speculative"}),
]

# ------------------------------------------------------------------- places
def place(slug, x, y, ptype, names, tg, sources, valid=None, dates="canon", **kw):
    if isinstance(names, str):
        names = [{"name": names}]
    props = {"type": ptype, "names": names, "links": {"tolkien_gateway": tg} if tg else {}, "sources": sources}
    if valid:
        props["valid"] = valid
    props["confidence"] = {"geometry": "sketch", **({"dates": dates} if valid else {})}
    return F(f"place/{slug}", pt(x, y), **props, **kw)


def nm(name, frm=None, to=None, lang=None):
    d = {"name": name}
    if lang:
        d["lang"] = lang
    if frm or to:
        d["valid"] = V(frm, to)
    return d


AB = "LotR: Appendix B"
places = [
    # The Shire and Eriador
    place("hobbiton", 0, 0, "village", "Hobbiton", "Hobbiton", ["FR I-1", "Letters: 294"], V("TA 1601")),
    place("bywater", 4, -2, "village", "Bywater", "Bywater", ["FR I-1"], V("TA 1601"), "inferred"),
    place("michel-delving", -30, -8, "town", "Michel Delving", "Michel Delving", ["LotR: Prologue"], V("TA 1601"), "inferred"),
    place("tuckborough", 8, -22, "village", "Tuckborough", "Tuckborough", ["LotR: Prologue"], V("TA 1601"), "inferred"),
    place("brandy-hall", 54, -14, "dwelling", "Brandy Hall", "Brandy Hall", ["FR I-5", AB], V("TA 2340")),
    place("bree", 125, -12, "village", "Bree", "Bree", ["FR I-9"], V("TA 1"), "inferred"),
    place("weathertop", 203, -8, "landmark", "Weathertop", "Weathertop", ["FR I-11"]),
    place("rivendell", 400, 0, "town", [nm("Imladris", lang="Sindarin"), nm("Rivendell")], "Rivendell",
          ["FR II-1", "Letters: 294", AB], V("SA 1697")),
    place("grey-havens", -140, -8, "haven", [nm("Mithlond", lang="Sindarin"), nm("Grey Havens")], "Grey Havens",
          [AB, "RotK VI-9"], V("SA 1")),
    place("fornost", 100, 85, "city", [nm("Fornost Erain"), nm("Deadmen's Dike", "TA 1975")], "Fornost",
          ["LotR: Appendix A I"], V("TA 1"), "inferred"),
    place("annuminas", 15, 104, "city", "Annúminas", "Annúminas", ["LotR: Appendix A I"], V("SA 3320")),
    place("tharbad", 190, -200, "town", "Tharbad", "Tharbad", ["UT: The History of Galadriel and Celeborn", AB],
          V("SA 3320", "TA 2912"), "inferred"),
    place("ost-in-edhil", 385, -140, "city", "Ost-in-Edhil", "Ost-in-Edhil", [AB], V("SA 750", "SA 1697")),
    place("carn-dum", 395, 305, "fortress", "Carn Dûm", "Carn Dûm", ["LotR: Appendix A I"], V("TA 1300", "TA 1975"), "inferred"),
    place("last-bridge", 300, -16, "crossing", "Last Bridge", "Last Bridge", ["FR I-12"]),
    place("ford-of-bruinen", 386, -6, "crossing", "Ford of Bruinen", "Ford of Bruinen", ["FR I-12"]),
    # Misty Mountains and Anduin
    place("moria", 442, -162, "delving",
          [nm("Khazad-dûm", None, "TA 1980", "Khuzdul"), nm("Moria", "TA 1981")], "Moria",
          ["FR II-4", "LotR: Appendix A III", AB], V("YT"), "inferred"),
    place("caradhras", 440, -155, "peak", "Caradhras", "Caradhras", ["FR II-3"]),
    place("lothlorien", 505, -205, "realm", [nm("Lothlórien"), nm("Lórien")], "Lothlórien", ["FR II-6"], V("SA 1350"), "inferred"),
    place("caras-galadhon", 508, -212, "city", "Caras Galadhon", "Caras Galadhon", ["FR II-7"], V("TA 1981"), "inferred"),
    place("carrock", 520, 22, "landmark", "The Carrock", "Carrock", ["Hobbit: ch. 7"]),
    place("beorns-hall", 540, 18, "dwelling", "Beorn's Hall", "Beorn's Hall", ["Hobbit: ch. 7"], V("TA 2900"), "speculative"),
    place("gundabad", 465, 330, "peak", "Mount Gundabad", "Mount Gundabad", ["LotR: Appendix A III"]),
    place("isengard", 382, -484, "fortress", [nm("Angrenost", lang="Sindarin"), nm("Isengard")], "Isengard",
          ["TT III-8"], V("SA 3320"), "inferred"),
    place("fangorn", 430, -475, "forest", "Fangorn Forest", "Fangorn Forest", ["TT III-4"]),
    place("helms-deep", 418, -560, "fortress", [nm("Helm's Deep")], "Helm's Deep", ["TT III-7"], V("TA 1"), "inferred"),
    place("edoras", 482, -598, "town", "Edoras", "Edoras", ["TT III-6", "LotR: Appendix A II"], V("TA 2569")),
    place("dunharrow", 487, -612, "fortress", "Dunharrow", "Dunharrow", ["RotK V-3"]),
    place("argonath", 543, -372, "landmark", "Argonath", "Argonath", ["FR II-9"], V("TA 1340"), "inferred"),
    place("rauros", 546, -405, "landmark", "Rauros", "Rauros", ["FR II-9"]),
    place("amon-hen", 538, -395, "landmark", "Amon Hen", "Amon Hen", ["FR II-10"]),
    # Gondor
    place("minas-tirith", 700, -600, "city", [nm("Minas Anor", "SA 3320", "TA 2001"), nm("Minas Tirith", "TA 2002")],
          "Minas Tirith", ["RotK V-1", "Letters: 294", AB], V("SA 3320")),
    place("osgiliath", 718, -598, "city", "Osgiliath", "Osgiliath", ["RotK V-4", AB], V("SA 3320", "TA 2475")),
    place("osgiliath-ruins", 718, -598, "ruin", "Ruins of Osgiliath", "Osgiliath", ["RotK V-4", AB], V("TA 2476")),
    place("pelargir", 745, -735, "city", "Pelargir", "Pelargir", [AB, "Letters: 294"], V("SA 2350")),
    place("dol-amroth", 565, -785, "city", "Dol Amroth", "Dol Amroth", ["RotK V-1"], V("TA 1"), "inferred"),
    place("erech", 540, -650, "landmark", "Stone of Erech", "Erech", ["RotK V-2"]),
    place("cair-andros", 690, -540, "fortress", "Cair Andros", "Cair Andros", ["RotK V-4"], V("TA 2900"), "inferred"),
    place("henneth-annun", 760, -560, "landmark", "Henneth Annûn", "Henneth Annûn", ["TT IV-5"], V("TA 2901")),
    # Mordor
    place("minas-morgul", 785, -605, "fortress",
          [nm("Minas Ithil", "SA 3320", "TA 2001"), nm("Minas Morgul", "TA 2002")], "Minas Morgul",
          ["TT IV-8", AB], V("SA 3320")),
    place("morannon", 795, -470, "fortress", [nm("Morannon"), nm("Black Gate")], "Morannon", ["TT IV-3"], V("SA 1000"), "inferred"),
    place("barad-dur", 930, -555, "fortress", "Barad-dûr", "Barad-dûr", [AB, "RotK VI-3"],
          [V("SA 1000", "SA 3441"), V("TA 2951", "TA 3019")]),
    place("mount-doom", 880, -580, "peak", [nm("Orodruin"), nm("Mount Doom")], "Mount Doom", ["RotK VI-3"]),
    place("cirith-ungol", 808, -615, "pass", "Cirith Ungol", "Cirith Ungol", ["TT IV-9"]),
    place("dead-marshes", 752, -452, "landmark", "Dead Marshes", "Dead Marshes", ["TT IV-2"], V("TA 1"), "inferred"),
    # The North-East
    place("erebor", 795, 225, "delving", [nm("Erebor"), nm("The Lonely Mountain")], "Erebor",
          ["Hobbit: ch. 11", AB], [V("TA 1999", "TA 2770"), V("TA 2941")]),
    place("dale", 795, 205, "town", "Dale", "Dale", ["Hobbit: ch. 1", AB], [V("TA 2000", "TA 2770"), V("TA 2944")],
          "inferred"),
    place("lake-town", 790, 165, "town", [nm("Esgaroth"), nm("Lake-town")], "Lake-town", ["Hobbit: ch. 10"],
          V("TA 2000"), "inferred"),
    place("elvenking-halls", 705, 168, "dwelling", "Halls of the Elvenking", "Elvenking's Halls", ["Hobbit: ch. 9"],
          V("TA 1050"), "inferred"),
    place("dol-guldur", 595, -195, "fortress", "Dol Guldur", "Dol Guldur", [AB], V("TA 1050", "TA 3019")),
    place("iron-hills", 930, 255, "delving", "Iron Hills", "Iron Hills", ["LotR: Appendix A III"], V("TA 2590")),
    place("sea-of-rhun", 930, -60, "water", "Sea of Rhûn", "Sea of Rhûn", ["LotR: General map"]),
    place("umbar", 600, -1000, "haven", "Umbar", "Umbar", [AB], V("SA 2280")),
    # First Age
    place("menegroth", -475, 125, "city", "Menegroth", "Menegroth", ["Silm: Of Thingol and Melian"],
          V("YT", "FA 509"), "inferred"),
    place("nargothrond", -685, 85, "city", "Nargothrond", "Nargothrond", ["Silm: Of the Noldor in Beleriand"],
          V("FA 102", "FA 495"), "inferred"),
    place("gondolin", -560, 230, "city", "Gondolin", "Gondolin", ["Silm: Of Tuor and the Fall of Gondolin"],
          V("FA 116", "FA 510"), "inferred"),
    place("angband", -500, 545, "fortress", "Angband", "Angband", ["Silm: Of the Return of the Noldor"],
          V("YT", "FA 587"), "inferred"),
    place("thangorodrim", -500, 560, "peak", "Thangorodrim", "Thangorodrim", ["Silm: Of the Return of the Noldor"],
          V("YT", "FA 587"), "inferred"),
    place("himring", -420, 330, "fortress", "Himring", "Himring", ["Silm: Of the Noldor in Beleriand"],
          V("FA 60", "FA 455"), "inferred"),
    place("nogrod", -248, 110, "delving", "Nogrod", "Nogrod", ["Silm: Of the Sindar"], V("YT", "FA 590"), "inferred"),
    place("belegost", -205, 240, "delving", "Belegost", "Belegost", ["Silm: Of the Sindar"], V("YT", "FA 590"), "inferred"),
    place("brithombar", -782, 40, "haven", "Brithombar", "Brithombar", ["Silm: Of the Sindar"], V("YT", "FA 474"), "inferred"),
    place("eglarest", -775, -25, "haven", "Eglarest", "Eglarest", ["Silm: Of the Sindar"], V("YT", "FA 474"), "inferred"),
    place("tol-sirion", -605, 305, "fortress",
          [nm("Minas Tirith (of Finrod)", "FA 52", "FA 456"), nm("Tol-in-Gaurhoth", "FA 457")], "Tol Sirion",
          ["Silm: Of the Ruin of Beleriand"], V("FA 52", "FA 590"), "inferred"),
    place("doriath", -480, 160, "realm", "Doriath", "Doriath", ["Silm: Of Beleriand and its Realms"], V("YT", "FA 590"), "inferred"),
    place("hithlum", -720, 380, "realm", "Hithlum", "Hithlum", ["Silm: Of Beleriand and its Realms"], V("YT", "FA 590"), "inferred"),
    # Second Age: Númenor and Lindon
    place("lindon", -280, 120, "realm", "Lindon", "Lindon", [AB], V("SA 1")),
    place("meneltarma", *N(0, 0), "peak", "Meneltarma", "Meneltarma", ["UT: A Description of Númenor"], SA_NUM),
    place("armenelos", *N(22, -6), "city", "Armenelos", "Armenelos", ["UT: A Description of Númenor"], V("SA 32", "SA 3319"), "inferred"),
    place("romenna", *N(62, -18), "haven", "Rómenna", "Rómenna", ["UT: A Description of Númenor"], V("SA 32", "SA 3319"), "inferred"),
    place("andunie", *N(-55, 52), "haven", "Andúnië", "Andúnië", ["UT: A Description of Númenor"], V("SA 32", "SA 3319"), "inferred"),
]

if __name__ == "__main__":
    print("Writing v0 sketch sources:")
    write("land", "v0-sketch", land, "Land outlines per epoch. v0 sketch, not traced from any map.")
    write("relief", "v0-sketch", relief, "Ridges, peaks, hills, plateaus. Heights are interpretation unless sourced.")
    write("hydro", "v0-sketch", hydro, "Rivers are drawn from source to mouth.")
    write("cover", "v0-sketch", covers, "Land-cover overrides of the derived biome. Smaller polygons win.")
    write("places", "v0-sketch", places, "Gazetteer. Descriptions come from the linked Tolkien Gateway page.")
