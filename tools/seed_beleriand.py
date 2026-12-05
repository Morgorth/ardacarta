"""Generator for First Age Beleriand (Dec 2026), the second pass after the v0 sketch.

    python tools/seed_beleriand.py

Writes data/sources/<layer>/beleriand.geojson for every layer, and takes the First Age
features it replaces out of v0-sketch.geojson (ids are kept, so nothing that links to them
breaks). After it has run, the geojson is the source of truth and can be edited directly,
as with tools/seed_v0_sketch.py; this script records where each position came from.

Method (docs/TERRAIN.md, docs/DATA-MODEL.md): features are placed in MILES FROM HOBBITON
(x east, y north) from the distances and relations the texts give, never traced or measured
off a map. Where Tolkien Gateway states a relation only from the published map, the feature
stays `sketch`. The facts used are listed in docs/research/2026-12-beleriand.md.

The frame:
  * East-west: Beleriand was "about 550 miles" broad from Eglarest to the Blue Mountains
    (NoME: The March of the Quendi). The 1930s widths (West Beleriand 99 leagues, East
    Beleriand 100, HoMe V) are larger; the late figure wins, and the two halves keep about
    equal widths. Sirion runs near x -600..-650, Gelion near x -345.
  * North-south: Sirion is 130 leagues (390 miles) from the Pass to the sea, and Narog 80
    leagues from Ivrin to Sirion (Silm ch. 14). So the Pass (y 325) lies some 350 miles
    north of the Mouths (y -28), Ivrin about 105 miles south of the Pass, and Ered Wethrin
    runs from the Pass south-west towards the sea.
  * Dorthonion is 60 leagues from west to east (HoMe V): x -635..-455. Himring is ~10 leagues
    east of the Pass of Aglon (Silm ch. 14).
  * Ties to the Third Age: Ered Luin is one range in every age, so its Third Age crest
    (relief/ered-luin-north and -south) is Beleriand's eastern wall; only the stretch the Gulf
    of Lhûn later broke through is First Age only. Himling is the top of Himring and Tol Fuin
    the highest part of Dorthonion (UT), so those stand where the islands are. Ossiriand
    became Lindon (Silm: Of the Rings of Power), so its rivers span the later Gulf.
Each feature's "notes" gives the relations used to place it.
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
HOBBITON_XY = (-300_000.0, 1_000_000.0)
OUT = ROOT / "data" / "sources"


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


def blob(cx, cy, rx, ry, n=28, wobble=0.10, seed=0, rot=0.0):
    """A smooth irregular oval (rot in degrees): a stand-in until the text gives a better shape."""
    pts, c, s = [], math.cos(math.radians(rot)), math.sin(math.radians(rot))
    for i in range(n):
        a = 2 * math.pi * i / n
        w = 1 + wobble * (math.sin(3 * a + seed) * 0.6 + math.sin(5 * a + 2 * seed) * 0.4)
        u, v = rx * w * math.cos(a), ry * w * math.sin(a)
        pts.append((cx + u * c - v * s, cy + u * s + v * c))
    return poly(pts)


def F(fid, geom, geometry="sketch", dates=None, **props):
    props = {"id": fid, **{k: v for k, v in props.items() if v is not None}}
    props["confidence"] = {"geometry": geometry, **({"dates": dates} if dates else {})}
    return {"type": "Feature", "properties": props, "geometry": geom}


def V(frm=None, to=None):
    return {"from": frm, "to": to}


FA = V(None, "FA 590")          # the land of Beleriand, until the War of Wrath
YT = V("YT", "FA 590")

# ------------------------------------------------------------ citations
S14 = "Silm: Of Beleriand and its Realms"
S3, S9, S10 = "Silm: Of Melkor and Utumno", "Silm: Of the Flight of the Noldor", "Silm: Of the Sindar"
S13, S15, S16 = "Silm: Of the Return of the Noldor", "Silm: Of the Noldor in Beleriand", "Silm: Of Maeglin"
S17, S18 = "Silm: Of the Coming of Men into the West", "Silm: Of the Ruin of Beleriand and the Fall of Fingolfin"
S19, S20, S21 = "Silm: Of Beren and Lúthien", "Silm: Of the Fifth Battle", "Silm: Of Túrin Turambar"
S22, S23 = "Silm: Of the Ruin of Doriath", "Silm: Of Tuor and the Fall of Gondolin"
S24 = "Silm: Of the Voyage of Eärendil and the War of Wrath"
QS = "HoMe V: Quenta Silmarillion"
GA, WJM, WH = "HoMe XI: The Grey Annals", "HoMe XI: Maeglin", "HoMe XI: The Wanderings of Húrin"
NM = "NoME: The March of the Quendi"
UTT, UTN, UTI = "UT: Of Tuor and his Coming to Gondolin", "UT: Narn i Hîn Húrin", "UT: Introduction (note on the map)"
CH = "CoH"


# --------------------------------------------------------------------- land
BELERIAND = [
    (-120, 935), (-990, 935), (-985, 800), (-960, 680), (-945, 600), (-930, 520), (-920, 460), (-912, 410),
    # the Firth of Drengist, through Ered Lómin to Cirith Ninniach
    (-910, 393), (-885, 389), (-861, 384), (-885, 379), (-910, 374),
    # Nevrast's shore, Mount Taras's cape (Taras-ness), the Falas
    (-912, 330), (-915, 280), (-918, 235), (-926, 213), (-912, 199), (-890, 180), (-872, 150), (-852, 120),
    (-840, 102), (-826, 80), (-814, 60), (-814, 42), (-796, 39), (-778, 47), (-765, 49), (-750, 37),
    # Arvernien to Cape Balar, then east to the Mouths of Sirion in the bay's north-east corner
    (-742, 15), (-735, -10), (-727, -36), (-724, -63), (-708, -59), (-690, -42), (-660, -32), (-630, -29),
    (-612, -26), (-600, -30),
    # the bay's eastern shore under Taur-im-Duinath, Gelion's mouth, the southern coasts
    (-586, -42), (-571, -70), (-556, -105), (-540, -140), (-516, -175), (-486, -200), (-452, -210),
    (-426, -208), (-400, -216), (-360, -235), (-310, -250), (-250, -258), (-180, -255), (-120, -245),
]

land = [
    F("land/beleriand", poly(BELERIAND), kind="land", name="Beleriand", valid=FA, sources=[S14, NM, S9, S24],
      notes="Coast from the text's relations: Nevrast on the sea west of Hithlum; the Firth of Drengist through Ered "
      "Lómin with Lammoth north of it (S9, S13); the Falas havens (S14); Arvernien and Cape Balar west of the Mouths "
      "of Sirion in the Bay of Balar (S14, S24). The south had 'no sure boundaries' (HoMe XI)."),
    F("land/balar", blob(-650, -125, 40, 20, seed=17, rot=28), kind="land", name="Isle of Balar", valid=FA,
      sources=[S10, S14], notes="In the outer reaches of the Bay of Balar, south-west of the Mouths of Sirion."),
]


# ------------------------------------------------------------------- relief
def ridge(fid, pts, crest, width_km, style="alpine", valid=FA, **kw):
    return F(f"relief/{fid}", line(pts), kind="ridge", crest_m=crest, width_km=width_km, style=style, valid=valid, **kw)


def peak(fid, x, y, elev, radius_km=10, valid=FA, **kw):
    return F(f"relief/{fid}", pt(x, y), kind="peak", elevation_m=elev, radius_km=radius_km, valid=valid, **kw)


def hills(fid, geom, relief_m, valid=FA, **kw):
    return F(f"relief/{fid}", geom, kind="hills", relief_m=relief_m, valid=valid, **kw)


def plateau(fid, geom, base, edge_km=10, valid=FA, **kw):
    return F(f"relief/{fid}", geom, kind="plateau", base_m=base, edge_km=edge_km, valid=valid, **kw)


ANDRAM = [(-742, 93), (-712, 90), (-688, 86), (-640, 85), (-607, 82), (-560, 79), (-500, 73), (-450, 68), (-414, 64)]
def _echoriath():
    """The ring, uneven, and open on the south-west where the Orfalch Echor (the Dry River's ravine) leads out
    toward Sirion above the Brithiach (UT Tuor; S ch. 23)."""
    pts = []
    for i in range(29):
        a = math.radians(238 + 336 * i / 28)          # from the ravine's south side round to its north side
        r = 1 + 0.13 * math.sin(3 * a + 1.0) + 0.07 * math.sin(5 * a + 0.4)
        pts.append((-615 + 25 * r * math.cos(a), 270 + 23 * r * math.sin(a)))
    return pts


ECHORIATH = _echoriath()
DORTHONION = [(-635, 305), (-636, 340), (-628, 368), (-610, 386), (-580, 396), (-520, 399), (-475, 392),
              (-456, 372), (-455, 330), (-462, 308), (-520, 302), (-585, 302)]

relief = [
    ridge("ered-engrin", [(-880, 565), (-760, 578), (-660, 588), (-560, 596), (-470, 594), (-380, 605), (-280, 625),
                          (-200, 648), (-100, 680), (0, 720)], 3200, 55, name="Ered Engrin (Iron Mountains)",
          sources=[S3, QS], notes="Angband lies in them (S3); they fall short of the sea on both sides (QS); a narrow "
          "gap parts them from the north end of Ered Luin (HoMe IV, per TG)."),
    peak("thangorodrim", -560, 543, 5000, 9, valid=V("YT 1495", "FA 590"), name="Thangorodrim", sources=[S3, S13, S18],
         notes="Three peaks of slag and rubble piled above the gates of Angband, the highest in Middle-earth, with "
         "sheer precipices (S13). The heights are interpretation: 5,000 m keeps them above every other peak. The three "
         "peaks stand where the atlas's Thangorodrim piece has its towers."),
    peak("thangorodrim-west", -572, 547.4, 4300, 7, valid=V("YT 1495", "FA 590"), sources=[S3, S13], notes="The western of the three peaks."),
    peak("thangorodrim-east", -548, 547.4, 4300, 7, valid=V("YT 1495", "FA 590"), sources=[S3, S13], notes="The eastern of the three peaks."),
    ridge("ered-wethrin", [(-735, 480), (-712, 440), (-695, 395), (-688, 350), (-695, 312), (-712, 280), (-735, 250),
                           (-765, 230), (-805, 222), (-845, 222)], 2400, 32, name="Ered Wethrin (Mountains of Shadow)",
          sources=[S14, S13], notes="Hithlum's wall on the east and south (S14). The eastern part curves north-west "
          "between Hithlum and Ard-galen; Sirion rises on its eastern side at Eithel Sirion, Narog under its southern "
          "face at Ivrin, Teiglin between them. It runs south-west from the Pass because Ivrin lies only 80 leagues of "
          "river above Sirion's mouth, against 130 from the Pass."),
    ridge("taras-hills", [(-845, 222), (-878, 213), (-905, 209)], 700, 9, style="hills", name="Hills of Nevrast",
          sources=[UTT, S14], notes="A line of hills, outliers of Ered Wethrin, along Nevrast's southern edge, ending in "
          "Mount Taras."),
    peak("mount-taras", -912, 207, 1500, 7, name="Mount Taras", sources=[UTT, S14],
         notes="A tall mountain over a cape on the sea between Nevrast and West Beleriand; Vinyamar on its terraces."),
    ridge("ered-lomin", [(-850, 226), (-858, 280), (-862, 330), (-861, 370), (-861, 398), (-869, 440), (-886, 490),
                         (-910, 540)], 1900, 22, name="Ered Lómin (Echoing Mountains)", sources=[S13, S14],
          notes="Hithlum's western wall; their south end meets Ered Wethrin; the Firth of Drengist breaks through them; "
          "they curve north-west toward the Helcaraxë."),
    ridge("mountains-of-mithrim", [(-760, 232), (-771, 290), (-782, 350), (-790, 402)], 1500, 14,
          name="Mountains of Mithrim", sources=[S14, S13],
          notes="A spur north-west from Ered Wethrin, between Mithrim (east) and Dor-lómin (west)."),
    ridge("echoriath", ECHORIATH, 2600, 17, name="Echoriath (Encircling Mountains)", sources=[S15, S23, UTT],
          notes="A ring of rock round Tumladen (UTT), east of the Pass of Sirion and south-west of Dorthonion; the Pass "
          "of Anach parts them from Ered Gorgoroth. Their southern peaks are the Crissaegrim."),
    plateau("tumladen", blob(-615, 270, 13, 12, seed=3), 650, 3, name="Tumladen", sources=[S15, S23],
            notes="The hidden vale inside the Echoriath, once a lake: a flat floor under the ring's walls (S15)."),
    peak("amon-gwareth", -615, 272, 800, 2.5, name="Amon Gwareth", sources=[S15, S23],
         notes="The rocky hill of Gondolin, once an island in Tumladen's lake."),
    peak("crissaegrim", -621, 249, 3100, 6, name="Crissaegrim", sources=[S14, S19],
         notes="The southern peaks of the Echoriath, the eyries of Thorondor, inaccessible from the ground."),
    peak("crissaegrim-east", -603, 249, 2900, 5, sources=[S14], notes="The Crissaegrim."),
    peak("crissaegrim-south", -612, 243, 3000, 5, sources=[S14], notes="The Crissaegrim."),
    plateau("dorthonion", poly(DORTHONION), 1200, 6, name="Dorthonion", sources=[QS, S14],
            notes="Sixty leagues west to east (QS). A great highland, a 'plateau' whose side above the Pass of Aglon "
            "rises in very high, steep walls (S14); it rises gradually from Ard-galen to tarns and tors near the "
            "precipices of Gorgoroth. Its highest part survives as Tol Fuin, so it lies about that island. The heights "
            "are interpretation: the highland stands well above the plains, its edges abrupt."),
    plateau("dorthonion-heights", poly([(-628, 306), (-628, 335), (-590, 348), (-520, 352), (-472, 360), (-458, 345),
                                        (-460, 308), (-520, 304), (-585, 304)]), 1950, 9, sources=[S14],
            notes="Dorthonion rises gradually from Ard-galen to its highest, bleakest ground at the precipices of "
            "Gorgoroth (S14), so the south of the highland stands highest; its eastern side above Aglon is a high wall."),
    hills("dorthonion-highland", poly(DORTHONION), 260, style="rugged", sources=[S14],
          notes="The highland is broken country: pine-clad heights in the north and west, heather hills, tors and "
          "tarns in the east and south (S14, S19)."),
    peak("foen", -558, 360, 2500, 10, name="Foen", sources=[WH],
         notes="A tall peak in the midst of Dorthonion; placed under Tol Fuin, its highest land."),
    ridge("ered-gorgoroth", [(-588, 303), (-560, 300), (-520, 298), (-485, 300), (-462, 306)], 2800, 10,
          name="Ered Gorgoroth", sources=[S14, S16], notes="The southern edge of Dorthonion, falling in sheer precipices "
          "to Nan Dungortheb (S14); its only pass, Anach, is at the western end (CH ch. 9)."),
    hills("dorthonion-tors", poly([(-600, 306), (-596, 325), (-560, 330), (-500, 328), (-470, 322), (-468, 308),
                                   (-520, 304)]), 420, style="rugged", sources=[S14],
          notes="Bare tors and tarns on the high ground above Gorgoroth."),
    peak("himring", -420, 331, 1150, 13, name="Himring", sources=[S14, UTI],
         notes="A wide-shouldered, treeless hill with a flattened top, about 10 leagues east of the Pass of Aglon (S14). "
         "Its top survives as the island Himling, so it stands where Himling is."),
    hills("hills-of-himring", blob(-428, 324, 40, 20, seed=5), 330, sources=[S14],
          notes="The many lesser hills about Himring; the uplands west of it close the Pass of Aglon (6 leagues long) "
          "against Dorthonion's steep eastern walls. Celon and Little Gelion rise here."),
    peak("mount-rerir", -228, 307, 2300, 9, name="Mount Rerir", sources=[S14],
         notes="On the west side of Ered Luin above Lake Helevorn; Greater Gelion rises beneath it; the eastern side "
         "of Maglor's Gap."),
    ridge("rerir-spur", [(-200, 322), (-216, 314), (-230, 306)], 1700, 11, sources=[S14],
          notes="The spur of Ered Luin that carries Mount Rerir."),
    peak("mount-dolmed", -206, 197, 2500, 9, name="Mount Dolmed", sources=[GA, "HoMe V: Later Annals of Beleriand"],
         notes="In Ered Luin, between Belegost (north) and Nogrod (south) (GA); the Dwarf-road passed under its "
         "shoulders; the Ascar rises near it."),
    plateau("andram-upland", poly(ANDRAM[::-1] + [(-404, 95), (-420, 150), (-470, 205), (-560, 218), (-640, 214),
                                                 (-720, 190), (-752, 150), (-752, 100)]), 330, 10, sources=[S14, QS],
            notes="The higher country north of the Andram, where the land 'fell' southward (S14): Talath Dirnen and "
            "the south of Doriath and of East Beleriand. Its southern edge is the Andram."),
    ridge("andram", ANDRAM, 230, 8, style="hills", name="Andram (the Long Wall)", sources=[S14, QS],
          notes="A dividing fall three leagues wide (QS) from beyond Nargothrond (Taur-en-Faroth) east past the Falls of "
          "Sirion to Ramdal, its end, 'some miles' west of Amon Ereb (S14)."),
    peak("amon-ereb", -393, 58, 560, 10, name="Amon Ereb", sources=[S14],
         notes="A broad, shallow-sided lonely hill, the highest of the southern plains of East Beleriand, east of "
         "Ramdal and within sight of Gelion."),
    hills("taur-en-faroth", blob(-704, 112, 17, 34, seed=9, rot=-8), 520, style="rugged", name="Taur-en-Faroth",
          sources=[S13, S14], notes="Wooded highlands on the west of Narog, steep on their eastern side above it, with "
          "Nargothrond delved in them (S13): they reach the river's west bank."),
    hills("nibin-noeg", blob(-668, 146, 20, 12, seed=13), 160, name="Moors of the Nibin-noeg", sources=[UTN, CH],
          notes="High moorlands between Sirion and Narog; Amon Rûdh on their eastern edge."),
    peak("amon-rudh", -650, 141, 640, 3, name="Amon Rûdh", sources=[CH, UTN],
         notes="A stone hill a thousand feet high (CH ch. 7) on the eastern edge of the high moors, south of Brethil "
         "and Teiglin."),
    peak("amon-obel", -660, 197, 560, 4, name="Amon Obel", sources=[CH, UTN],
         notes="A hill in the middle of Brethil, with Ephel Brandir on it."),
    hills("hills-of-nuath", blob(-770, 186, 26, 16, seed=21), 280, sources=[UTT, S14],
          notes="Hilly country south of Ered Wethrin where the Nenning and the Ginglith rise (UTT note 14)."),
    hills("hills-of-the-falas", blob(-836, 168, 18, 26, seed=23), 300, sources=[S14],
          notes="Hills of north-western West Beleriand where the Brithon has its wells."),
]


# -------------------------------------------------------------------- hydro
def river(fid, pts, name, sources, valid=FA, **kw):
    return F(f"hydro/{fid}", line(pts), kind="river", name=name, sources=sources, valid=valid, **kw)


def lake(fid, geom, name, sources, valid=FA, **kw):
    return F(f"hydro/{fid}", geom, kind="lake", name=name, sources=sources, valid=valid, **kw)


SIRION = [(-672, 400), (-660, 372), (-652, 355), (-655, 325), (-652, 295), (-648, 262), (-643, 228), (-640, 215),
          (-636, 198), (-630, 168), (-625, 140), (-614, 100), (-608, 86), (-606, 77), (-604, 45), (-602, 12), (-600, -28)]
GELION = [(-238, 302), (-270, 298), (-310, 292), (-345, 282), (-342, 240), (-340, 200), (-345, 170), (-345, 130),
          (-347, 88), (-350, 45), (-355, -5), (-365, -65), (-385, -120), (-405, -170), (-426, -207)]

hydro = [
    river("sirion", SIRION, "Sirion", [S14, S13, S23], valley_km=12,
          notes="From Eithel Sirion on the east of Ered Wethrin, through the Fen of Serech and the Pass (Tol Sirion), "
          "past Brethil, Dimbar and Doriath, into Aelin-uial; under the Andram for three leagues from the Falls to the "
          "Gates; through Nan-tathren to the Mouths. 130 leagues from the Pass to the sea (S14)."),
    river("rivil", [(-562, 376), (-600, 369), (-630, 361), (-652, 355)], "Rivil", [S14, S20],
          notes="From Rivil's Well in Dorthonion west to Sirion at the Fen of Serech."),
    river("mindeb", [(-585, 298), (-596, 270), (-610, 236), (-622, 212), (-636, 198)], "Mindeb", [S10, S14],
          notes="From the hills by the Pass of Anach south to Sirion, between Dimbar and Neldoreth."),
    river("teiglin", [(-725, 248), (-705, 228), (-690, 212), (-680, 196), (-670, 188), (-655, 176), (-630, 168)],
          "Teiglin", [S14, S21, CH], notes="From the south face of Ered Wethrin south-east past the Crossings to Sirion "
          "on the borders of Doriath, with Brethil between it and Sirion."),
    river("malduin", [(-684, 298), (-686, 252), (-690, 212)], "Malduin", [S21],
          notes="From Ered Wethrin south into the Teiglin above Brethil."),
    river("glithui", [(-708, 262), (-706, 242), (-705, 228)], "Glithui", [S21],
          notes="A short stream from Ered Wethrin into the Teiglin."),
    river("esgalduin", [(-500, 298), (-505, 265), (-515, 225), (-528, 190), (-532, 176), (-560, 160), (-595, 148),
                        (-625, 140)], "Esgalduin", [S10, S14],
          notes="From the Shadowy Spring under Dorthonion through Neldoreth to Menegroth, where it turns west to Sirion."),
    river("aros", [(-488, 300), (-478, 268), (-472, 230), (-470, 190), (-474, 150), (-485, 118), (-520, 101),
                   (-570, 98), (-614, 100)], "Aros", [S14, S16],
          notes="From Dorthonion's south-east, crossed at Arossiach, south along Doriath's east and west along its south "
          "to Sirion at Aelin-uial; the Celon joins it."),
    river("celon", [(-432, 318), (-445, 280), (-458, 230), (-468, 182), (-478, 140), (-485, 118)], "Celon",
          [S14, S16, S17], notes="From the hills about Himring south-west, between Himlad and Estolad, past Nan Elmoth, "
          "into the Aros."),
    river("narog", [(-705, 215), (-708, 190), (-704, 150), (-694, 122), (-684, 106), (-680, 88), (-668, 60),
                    (-645, 32), (-602, 12)], "Narog", [S14, S13], valley_km=6,
          notes="80 leagues from Ivrin to Sirion (S14). Past Nargothrond on its west bank, through a gorge in the "
          "Andram, to Sirion in Nan-tathren a little above the Mouths."),
    river("ginglith", [(-762, 204), (-740, 180), (-718, 160), (-704, 150)], "Ginglith", [UTT, S21],
          notes="From the Woods of Núath to the Narog north of Nargothrond."),
    river("ringwil", [(-714, 118), (-698, 110), (-684, 106)], "Ringwil", [S19],
          notes="A short, foaming stream east through Taur-en-Faroth into Narog just above Nargothrond."),
    river("nenning", [(-770, 192), (-772, 150), (-770, 110), (-767, 76), (-765, 49)], "Nenning", [S14],
          notes="From the hills south of Ered Wethrin to the sea at Eglarest; the bound of Círdan's land and Nargothrond's."),
    river("brithon", [(-832, 196), (-836, 160), (-839, 126), (-840, 102)], "Brithon", [S14],
          notes="From the hills of the north-west to the sea at Brithombar."),
    river("gelion", GELION, "Gelion", [S14, QS], valley_km=12,
          notes="Greater Gelion from beneath Mount Rerir, joined by Little Gelion; then 40 leagues south with Estolad "
          "west and Thargelion east (S14) to Sarn Athrad and the Ascar; the six rivers of Ossiriand join it; then "
          "south-west past Taur-im-Duinath to the sea. S14 makes it twice Sirion's length; here it is about 1.4 times, "
          "as the frame's distances leave no room for more."),
    river("little-gelion", [(-416, 312), (-395, 300), (-370, 289), (-345, 282)], "Little Gelion", [S14],
          notes="From beneath Himring south-east to Gelion; the south-west bound of Maglor's ward."),
    river("ascar", [(-216, 192), (-250, 185), (-300, 175), (-345, 170)], "Ascar", [S14, S17, S22],
          notes="The northernmost river of Ossiriand, from near Mount Dolmed; the Dwarf-road on its north bank."),
    river("thalos", [(-214, 140), (-260, 138), (-310, 133), (-345, 130)], "Thalos", [S14, S17],
          notes="The second river of Ossiriand."),
    river("legolin", [(-213, 95), (-260, 93), (-310, 90), (-347, 88)], "Legolin", [S14],
          notes="The third river of Ossiriand."),
    river("brilthor", [(-213, 50), (-260, 48), (-310, 47), (-350, 45)], "Brilthor", [S14],
          notes="The fourth river of Ossiriand."),
    river("duilwen", [(-221, 0), (-260, -2), (-310, -4), (-355, -5)], "Duilwen", [S14],
          notes="The fifth river of Ossiriand."),
    river("adurant", [(-244, -80), (-272, -74), (-288, -71), (-318, -69), (-365, -65)], "Adurant", [S14, S20],
          notes="The southernmost; half-way along it parts and joins again round Tol Galen (S14)."),
    river("adurant-north-arm", [(-288, -71), (-296, -62), (-310, -62), (-318, -69)], None, [S14],
          notes="The northern arm round Tol Galen."),
    lake("mithrim", blob(-735, 365, 18, 6, seed=2, rot=-6), "Lake Mithrim", [S13, S14],
         notes="A great lake in Mithrim, long from east to west; the Noldor camped on its northern shore (S13)."),
    lake("linaewen", blob(-877, 300, 4, 13, seed=4, rot=14), "Linaewen", [S14],
         notes="The great mere in the midst of Nevrast, in its reedy eastern lowlands; Nevrast has no outflowing "
         "rivers (S14)."),
    lake("helevorn", blob(-247, 288, 8, 4, seed=6, rot=-35), "Lake Helevorn", [S14],
         notes="Deep and dark at the foot of Mount Rerir in the north of Thargelion."),
    lake("ivrin", blob(-706, 219, 3.2, 2.6, seed=8), "Eithel Ivrin", [S14, UTT],
         notes="A pool in a stone basin under Ered Wethrin, source of the Narog."),
    lake("aeluin", blob(-498, 350, 2.2, 1.6, seed=10), "Tarn Aeluin", [S19, S14],
         notes="A clear mountain lake among heather in the eastern highlands of Dorthonion."),
]


# -------------------------------------------------------------------- cover
def cover(fid, geom, biome, name, sources, valid=FA, **kw):
    return F(f"cover/{fid}", geom, kind="cover", biome=biome, name=name, sources=sources, valid=valid, **kw)


ARD_GALEN = poly([(-700, 400), (-712, 440), (-730, 482), (-680, 505), (-620, 515), (-520, 518), (-460, 505),
                  (-440, 470), (-450, 402), (-520, 400), (-600, 398), (-640, 392)])

cover_f = [
    # Open country. The climate model makes every wet western land broadleaf forest; Beleriand's texts name its
    # forests (Doriath, Brethil, Núath, Nan Elmoth, Taur-im-Duinath, Dorthonion's pines...) and between them lie
    # plains, moors and grassland. These large polygons are painted first, so the named woods win over them.
    cover("west-beleriand-open", poly([(-935, 212), (-845, 212), (-800, 214), (-765, 220), (-738, 236), (-716, 256),
                                       (-700, 282), (-672, 302), (-654, 302), (-648, 240), (-638, 200), (-628, 150),
                                       (-614, 100), (-606, 40), (-600, -45), (-760, -45), (-935, 60)]),
          "grassland", None, [S14, CH, UTT],
          notes="West Beleriand between Ered Wethrin, Sirion and the sea: Talath Dirnen, the Guarded Plain (S14, CH); "
          "the wide lands of the Falas; the moors of the Nibin-noeg. Its woods are polygons of their own."),
    cover("east-beleriand-open", poly([(-646, 236), (-600, 242), (-586, 292), (-462, 294), (-452, 330), (-440, 345),
                                       (-238, 345), (-232, 282), (-338, 268), (-342, 168), (-346, 88), (-400, 64),
                                       (-450, 68), (-500, 73), (-560, 79), (-607, 82), (-628, 150), (-640, 200)]),
          "grassland", None, [S14, S17],
          notes="East Beleriand north of the Andram, and Dimbar: the cold plain of Himlad, Maglor's Gap, Estolad where "
          "Men camped (S17), the empty lands of Dimbar and Nan Dungortheb. Doriath's forests and Nan Elmoth win over it."),
    cover("nevrast-open", poly([(-918, 215), (-852, 225), (-852, 330), (-858, 392), (-918, 388)]), "grassland", None,
          [S14, UTT], notes="Nevrast, a milder land by the sea, with reed marshes about Linaewen (S14)."),
    cover("dorthonion-moors", poly(DORTHONION), "heath", None, [S14, S19], V(None, "FA 454"),
          notes="Heather hills, tarns and bare tors in the south and east of the highland (S14, S19); the pines "
          "(cover/dorthonion-pines) win over it in the north and west."),
    cover("nibin-noeg", blob(-668, 146, 20, 12, seed=13), "heath", "Nibin-noeg", [UTN, CH],
          notes="High, empty moorlands between Sirion and Narog (CH ch. 7)."),
    cover("dor-daedeloth", blob(-560, 548, 42, 22, seed=51), "blasted", "Dor Daedeloth", [S13, S3],
          notes="Morgoth's land about Angband and Thangorodrim, whose towers are slag and rubble (S13): bare, "
          "reeking ground."),
    cover("hithlum", poly([(-848, 232), (-765, 236), (-712, 290), (-705, 360), (-716, 440), (-735, 470), (-790, 490),
                           (-860, 470), (-858, 330)]), "grassland", None, [S13, S14, S17],
          notes="Hithlum was open, cool, misty country: the Noldor camped on Lake Mithrim's shores (S13) and Dor-lómin "
          "had fields and homesteads (S17). Woods (cover/hithlum-woods) are scattered in it."),
    cover("hithlum-woods", blob(-800, 300, 26, 22, seed=53), "woodland", None, [S17, UTT],
          notes="Woods of Dor-lómin about the house of Húrin and the Nen Lalaith."),
    cover("ard-galen", ARD_GALEN, "grassland", "Ard-galen", [S13, S14], V(None, "FA 454"),
          notes="The great green plain between Dorthonion, Ered Wethrin and Angband."),
    cover("anfauglith", ARD_GALEN, "blasted", "Anfauglith", [S18], V("FA 455", "FA 590"),
          notes="Ard-galen burned in the Dagor Bragollach and made a desert of choking dust."),
    cover("lothlann", poly([(-450, 345), (-452, 402), (-440, 470), (-340, 498), (-250, 470), (-238, 345),
                            (-300, 338), (-395, 342)]), "grassland", "Lothlann", [S14],
          notes="A wide and empty plain north of the March of Maedhros, east of Ard-galen."),
    cover("dorthonion-pines", poly([(-636, 320), (-636, 340), (-628, 368), (-610, 386), (-580, 396), (-520, 399),
                                    (-475, 392), (-470, 372), (-520, 352), (-580, 340), (-612, 326)]),
          "conifer-forest", "Pine forests of Dorthonion", [S14], V(None, "FA 454"),
          notes="Great pine forests on the north and west of the highland (S14)."),
    cover("taur-nu-fuin", poly(DORTHONION), "ancient-forest", "Taur-nu-Fuin", [S18], V("FA 455", "FA 590"),
          character="dark", notes="Dorthonion after the Bragollach: the Forest under Nightshade."),
    cover("neldoreth", poly([(-612, 232), (-592, 262), (-540, 267), (-504, 263), (-510, 226), (-526, 190),
                             (-560, 166), (-598, 160), (-624, 182), (-626, 210)]), "broadleaf-forest",
          "Neldoreth", [S10, S14], notes="The beech forest of northern Doriath, between Esgalduin and Mindeb."),
    cover("region", poly([(-532, 178), (-514, 226), (-500, 262), (-482, 262), (-472, 230), (-470, 190), (-474, 150),
                          (-486, 120), (-520, 104), (-570, 102), (-610, 104), (-622, 134), (-596, 147), (-560, 159)]),
          "broadleaf-forest", "Region", [S10, S14],
          notes="The southern and larger forest of Doriath, between Esgalduin and Aros; Menegroth is in it."),
    cover("nivrim", blob(-641, 124, 9, 22, seed=31), "broadleaf-forest", "Nivrim", [S14],
          notes="The oak woods of Doriath west of Sirion."),
    cover("brethil", poly([(-645, 221), (-637, 198), (-631, 171), (-655, 177), (-670, 189), (-684, 205),
                           (-668, 216)]), "broadleaf-forest", "Forest of Brethil", [S14, S21],
          notes="Between Teiglin and Sirion, with Amon Obel in its midst."),
    cover("nan-elmoth", blob(-452, 165, 15, 18, seed=33), "ancient-forest", "Nan Elmoth", [S16], character="dark",
          notes="East of Doriath, south of the Celon, north of Estolad: the tallest and darkest trees in Beleriand (S16)."),
    cover("taur-im-duinath", poly([(-598, 70), (-560, 72), (-480, 65), (-420, 55), (-390, 30), (-372, -20),
                                   (-376, -72), (-396, -130), (-420, -180), (-470, -195), (-512, -170), (-545, -120),
                                   (-568, -70), (-588, -40), (-592, 10)]), "ancient-forest", "Taur-im-Duinath",
          [S14], notes="The wild forest between Sirion and Gelion, south of the Andram."),
    cover("nan-tathren", blob(-618, 22, 13, 11, seed=35), "woodland", "Nan-tathren", [S14, S23],
          notes="The land of willows where Narog joins Sirion, a little above the Mouths."),
    cover("nimbrethil", blob(-668, -14, 24, 11, seed=37), "broadleaf-forest", "Nimbrethil", [S24],
          notes="The birch woods of Arvernien, west of the Mouths of Sirion."),
    cover("woods-of-nuath", blob(-762, 202, 30, 12, seed=39), "broadleaf-forest", "Woods of Núath", [UTT],
          notes="West of the upper Narog, south of Ered Wethrin."),
    cover("taur-en-faroth-woods", blob(-704, 112, 16, 32, seed=9, rot=-8), "broadleaf-forest", None, [S13, S14],
          notes="Taur-en-Faroth is wooded (Silm Index)."),
    cover("ossiriand", poly([(-342, 168), (-226, 186), (-219, 100), (-216, 20), (-236, -60), (-246, -82), (-362, -70),
                             (-354, 0), (-348, 88)]), "woodland", "Ossiriand", [S14, "TT III-4"],
          notes="The land of seven rivers between Gelion, Ascar, Ered Luin and Adurant; elm woods (TT III-4) and green "
          "lands where the Green-elves walked unseen: open woodland, not a closed forest."),
    cover("thargelion", poly([(-340, 175), (-338, 272), (-300, 288), (-262, 280), (-228, 250), (-222, 190)]),
          "woodland", "Thargelion", [S14], notes="A flat wooded land between Gelion and Ered Luin north of the Ascar."),
    cover("fens-of-sirion", blob(-602, 97, 12, 7, seed=41), "wetland", "Aelin-uial", [S14],
          notes="The Meres of Twilight, where Aros flows into Sirion above the Falls."),
    cover("fen-of-serech", blob(-648, 357, 10, 6, seed=43), "wetland", "Fen of Serech", [S14, S20],
          notes="Where Rivil flows into Sirion at the north end of the Pass."),
    cover("lisgardh", blob(-596, -18, 14, 9, seed=45), "wetland", "Lisgardh", [UTT, S20],
          notes="The land of reeds at the Mouths of Sirion."),
    cover("marshes-of-nevrast", blob(-876, 302, 14, 20, seed=47), "wetland", None, [S14],
          notes="The reed marshes about Linaewen."),
]


# ------------------------------------------------------------------- places
def place(slug, x, y, ptype, name, tg, sources, valid=YT, dates="inferred", **kw):
    names = name if isinstance(name, list) else [{"name": name}]
    return F(f"place/{slug}", pt(x, y), dates=dates, type=ptype, names=names,
             links={"tolkien_gateway": tg} if tg else None, sources=sources, valid=valid, **kw)


places = [
    place("angband", -560, 536.3, "fortress", "Angband", "Angband", [S3, S13], V("YT", "FA 587"), featured=True,
          notes="Under Thangorodrim, its great gates at the southern foot of the middle tower (where the atlas's "
          "Thangorodrim piece has them)."),
    place("thangorodrim", -560, 541, "peak", "Thangorodrim", "Thangorodrim", [S13], V("YT 1495", "FA 587")),
    place("belegost", -194, 226, "delving", "Belegost", "Belegost", [S10, GA], culture="dwarf",
          notes="On the east side of Ered Luin, north of Mount Dolmed (GA)."),
    place("nogrod", -195, 170, "delving", "Nogrod", "Nogrod", [S10, GA], culture="dwarf",
          notes="On the east side of Ered Luin, south of Mount Dolmed (GA)."),
    place("brithombar", -838, 101, "haven", "Brithombar", "Brithombar", [S14], V("YT", "FA 474"), culture="elf",
          notes="At the mouth of the Brithon."),
    place("eglarest", -765, 51, "haven", "Eglarest", "Eglarest", [S14], V("YT", "FA 474"), culture="elf",
          notes="At the mouth of the Nenning."),
    place("barad-nimras", -811, 43, "fortress", "Barad Nimras", "Barad Nimras", [S14], V("FA 60", "FA 474"),
          culture="elf", notes="The white tower on the cape west of Eglarest, raised by Finrod to watch the sea."),
    place("doriath", -560, 205, "realm", "Doriath", "Doriath", [S10, S14], V("YT", "FA 509"),
          notes="Neldoreth and Region within the Girdle of Melian, between Sirion, Mindeb and Aros."),
    place("menegroth", -532, 176, "city", "Menegroth", "Menegroth", [S10], V("YT 1300", "FA 509"), featured=True,
          culture="elf", notes="On the Esgalduin where it turns west; its gates over a deep ravine, reached by a stone bridge."),
    place("gondolin", -615, 271, "city", "Gondolin", "Gondolin", [S15, S23], V("FA 116", "FA 510"), featured=True,
          culture="elf", notes="On Amon Gwareth in Tumladen within the Echoriath."),
    place("himring", -420, 331, "fortress", "Himring", "Himring", [S14, S15], V("FA 60", "FA 455"), culture="elf",
          notes="Maedhros's fortress on the hill."),
    place("hithlum", -775, 420, "realm", "Hithlum", "Hithlum", [S14], V("FA 1", "FA 590")),
    place("nargothrond", -685, 101, "city", "Nargothrond", "Nargothrond", [S13, S14], V("FA 102", "FA 495"),
          featured=True, culture="elf", notes="Delved in the west bank of Narog under Taur-en-Faroth, just below the "
          "inflow of the Ringwil."),
    place("tol-sirion", -655, 325, "fortress", [{"name": "Minas Tirith", "valid": V("FA 52", "FA 456")},
                                                 {"name": "Tol-in-Gaurhoth", "valid": V("FA 457", None)}],
          "Tol Sirion", [S14, S15, S18], V("FA 52", "FA 590"), culture="elf", notes="Finrod's tower on the isle of Tol Sirion in the Pass of Sirion; "
          "taken by Sauron in FA 457 and called Tol-in-Gaurhoth."),
    place("vinyamar", -908, 214, "city", "Vinyamar", "Vinyamar", [UTT, S15], V("FA 52", "FA 590"), culture="elf",
          notes="Turgon's house on the terraces of Mount Taras, above the sea. Deserted when Turgon went to Gondolin "
          "(FA 116), its halls stood empty and whole until Tuor came there (UTT)."),
    place("barad-eithel", -674, 401, "fortress", "Barad Eithel", "Barad Eithel", [S13, S20], V("FA 60", "FA 472"),
          culture="elf", notes="Fingolfin's fortress at Eithel Sirion, on the eastern side of Ered Wethrin."),
    place("sarn-athrad", -345, 172, "crossing", "Sarn Athrad", "Sarn Athrad", [S17, S22],
          notes="The stony ford of the Dwarf-road over Gelion, just above the inflow of the Ascar."),
    place("arossiach", -478, 268, "crossing", "Arossiach", "Arossiach", [S16, S19],
          notes="The Fords of Aros, at Doriath's north-eastern corner."),
    place("brithiach", -640, 215, "crossing", "Brithiach", "Brithiach", [S23, CH],
          notes="The ford of Sirion at the northern border of Brethil."),
    place("crossings-of-teiglin", -670, 189, "crossing", "Crossings of Teiglin", "Crossings of Teiglin", [S21, CH],
          notes="On the south-western border of Brethil, where the road from the Pass to Nargothrond crossed."),
    place("amon-ethir", -682, 101, "landmark", "Amon Ethir", "Amon Ethir", [CH, S21], V("FA 102", "FA 590"),
          notes="A great mound raised by Finrod a league east of the Doors of Nargothrond (CH ch. 14)."),
    place("amon-rudh", -650, 141, "peak", "Amon Rûdh", "Amon Rûdh", [CH, UTN]),
    place("eithel-ivrin", -706, 219, "landmark", "Eithel Ivrin", "Eithel Ivrin", [S14, UTT],
          notes="The pools and falls of Ivrin, where the Narog rises under Ered Wethrin."),
    place("falls-of-sirion", -608, 86, "landmark", "Falls of Sirion", "Falls of Sirion", [S14],
          notes="Sirion falls into the earth at the Andram and runs under it for three leagues to the Gates."),
    place("tol-galen", -300, -66, "landmark", "Tol Galen", "Tol Galen", [S14, S20],
          notes="The green isle in the Adurant, where Beren and Lúthien dwelt."),
    place("havens-of-sirion", -610, -24, "haven", "Havens of Sirion", "Mouths of Sirion", [S24, S22],
          V("FA 473", "FA 538"), culture="elf",
          notes="The refuge at the Mouths of Sirion after the Nirnaeth, where Eärendil and Elwing dwelt."),
    place("mount-taras", -912, 207, "peak", "Mount Taras", "Mount Taras", [UTT]),
    place("mount-rerir", -228, 307, "peak", "Mount Rerir", "Mount Rerir", [S14]),
    place("mount-dolmed", -206, 197, "peak", "Mount Dolmed", "Mount Dolmed", [GA]),
    place("amon-ereb", -393, 58, "peak", "Amon Ereb", "Amon Ereb", [S14]),
    # The houses of Men (S17): the Edain came over Ered Luin in FA 310 and were given lands by the Noldor.
    place("ladros", -478, 378, "village", "Ladros", "Ladros", [S17, S19], V("FA 410", "FA 455"), culture="edain",
          notes="The lands in the north-east of Dorthonion given to the house of Bëor (S17); Tarn Aeluin lies south-west "
          "of them (S19)."),
    place("house-of-hador", -798, 302, "village", "House of Hador", "House of Hador", [S17, UTN], V("FA 416", "FA 473"),
          culture="edain", notes="Fingolfin gave Hador the lordship of Dor-lómin (S17); the house of Húrin stood in "
          "Dor-lómin by the Nen Lalaith, under Amon Darthir in Ered Wethrin (UTN)."),
    place("haladin", -650, 188, "village", "Haladin", "Haladin", [S17, S21], V("FA 422", "FA 501"), culture="edain",
          notes="The people of Haleth dwelt in the Forest of Brethil, between Teiglin and Sirion (S17)."),
    place("haudh-en-arwen", -668, 204, "landmark", "Haudh-en-Arwen", "Haudh-en-Arwen", [S17], V("FA 422", "FA 590"),
          notes="The Ladybarrow, the green mound of Haleth in the heights of the forest of Brethil (S17)."),
    # Dwarves, elves and the land's own marks
    place("bar-en-danwedh", -650, 141.5, "delving", "Bar-en-Danwedh", "Bar-en-Danwedh", [CH, UTN], V("FA 486", "FA 489"),
          culture="dwarf", notes="The halls of Mîm the Petty-dwarf, delved under the crown of Amon Rûdh long before Men "
          "came (CH ch. 7)."),
    place("hirilorn", -556, 228, "landmark", "Hírilorn", "Hírilorn", [S19], V("YT", "FA 509"), culture="elf",
          notes="The greatest of the beeches of Neldoreth, three-trunked, with a house of wood high in its boughs where "
          "Thingol shut Lúthien (S19)."),
    place("iant-iaur", -505, 262, "crossing", "Iant Iaur", "Iant Iaur", [GA, WH],
          notes="The Old Bridge over the Esgalduin at the northern edge of Doriath."),
    place("crissaegrim", -612, 247, "peak", "Crissaegrim", "Crissaegrim", [S14, S19],
          notes="The southern peaks of the Echoriath, where Thorondor and his eagles had their eyries (S14)."),
    place("pass-of-anach", -592, 299, "pass", "Pass of Anach", "Anach", [S14, CH],
          notes="The pass at the western end of Ered Gorgoroth, between them and the Echoriath (CH ch. 9)."),
    place("ered-gorgoroth", -520, 296, "range", "Ered Gorgoroth", "Ered Gorgoroth", [S14], V("YT 1495", "FA 590"),
          notes="The Mountains of Terror, Dorthonion's southern precipices above Nan Dungortheb."),
    place("amon-obel", -660, 197, "peak", "Amon Obel", "Amon Obel", [CH, UTN]),
    place("losgar", -904, 395, "landmark", "Losgar", "Losgar", [S9, S13],
          notes="Where Fëanor burned the ships of the Teleri, at the mouth of the Firth of Drengist (S9)."),
    place("gates-of-sirion", -605, 77, "landmark", "Gates of Sirion", "Gates of Sirion", [S14],
          notes="Where Sirion came up again out of the earth, three leagues south of the Falls (S14)."),
    place("ramdal", -414, 64, "landmark", "Ramdal", "Ramdal", [S14],
          notes="Wall's End, the eastern end of the Andram, some miles west of Amon Ereb (S14)."),
    # Lands, written across the map under the names the stories use
    place("nevrast", -888, 330, "realm", "Nevrast", "Nevrast", [S14, UTT]),
    place("dor-lomin", -812, 340, "realm", "Dor-lómin", "Dor-lómin", [S14, S17], V("FA 1", "FA 590")),
    place("mithrim", -742, 385, "realm", "Mithrim", "Mithrim", [S13, S14]),
    place("lammoth", -900, 470, "realm", "Lammoth", "Lammoth", [S9, S13], V("YT 1495", "FA 590")),
    place("dorthonion", -545, 380, "realm", "Dorthonion", "Dorthonion", [S14], V("YT", "FA 454")),
    place("estolad", -425, 118, "realm", "Estolad", "Estolad", [S17], V("FA 310", "FA 590")),
    place("thargelion", -285, 240, "realm", "Thargelion", "Thargelion", [S14]),
    place("ossiriand", -285, 60, "realm", "Ossiriand", "Ossiriand", [S14]),
    place("himlad", -455, 280, "realm", "Himlad", "Himlad", [S14, WJM]),
    place("dimbar", -615, 218, "realm", "Dimbar", "Dimbar", [S14]),
    place("nan-dungortheb", -530, 284, "realm", "Nan Dungortheb", "Nan Dungortheb", [S14], V("YT 1495", "FA 590")),
    place("talath-dirnen", -668, 158, "realm", "Talath Dirnen", "Talath Dirnen", [S14, CH], V("FA 102", "FA 590")),
    place("falas", -808, 85, "realm", "Falas", "Falas", [S14]),
    place("arvernien", -690, -12, "realm", "Arvernien", "Arvernien", [S24]),
    place("maglors-gap", -320, 330, "pass", "Maglor's Gap", "Maglor's Gap", [S14], V("FA 7", "FA 590")),
    place("pass-of-aglon", -449, 341, "pass", "Pass of Aglon", "Pass of Aglon", [S14]),
    place("east-beleriand", -470, 30, "realm", "East Beleriand", "East Beleriand", [S14, QS]),
    place("west-beleriand", -740, 130, "realm", "West Beleriand", "West Beleriand", [S14, QS]),
    place("bay-of-balar", -620, -80, "water", "Bay of Balar", "Bay of Balar", [S14]),
    place("drengist", -895, 384, "water", "Firth of Drengist", "Drengist", [S9, S13]),
]


# -------------------------------------------------------------------- routes
routes = [
    F("route/dwarf-road", line([(-195, 170), (-206, 188), (-216, 196), (-250, 190), (-300, 180), (-345, 172),
                                (-390, 162), (-440, 150), (-478, 152), (-505, 166), (-532, 176)]),
      kind="road", name="The Dwarf-road", valid=YT, sources=[S17, S22, "HoMe V: Later Annals of Beleriand"],
      notes="From Nogrod under the shoulders of Mount Dolmed, down the north bank of the Ascar to Sarn Athrad, then west "
      "across Estolad and the Aros to Menegroth."),
]


# --------------------------------------------------------- Third Age only now
# Features of the later age that had no place in Beleriand: Lindon's names, the Gulf and
# its havens came with the drowning (Silm: Of the Rings of Power). The Lhûn's First Age
# course is not recorded, so it is drawn only from the Second Age on.
LATER = {"places": ["place/forlindon", "place/harlindon", "place/forlond", "place/harlond-lindon", "place/gulf-of-lhun"],
         "hydro": ["hydro/lhun"]}


def date_later(layer, ids):
    path = OUT / layer / "v0-sketch.geojson"
    text = path.read_text(encoding="utf-8").replace("\r\n", "\n")
    out = []
    for ln in text.split("\n"):
        s = ln.strip().rstrip(",")
        if s.startswith('{"type":"Feature"'):
            f = json.loads(s)
            if f["properties"]["id"] in ids and not f["properties"].get("valid"):
                f["properties"]["valid"] = V("SA 1", None)
                ln = json.dumps(f, ensure_ascii=False, separators=(",", ":")) + ("," if ln.rstrip().endswith(",") else "")
        out.append(ln)
    path.write_text("\n".join(out), encoding="utf-8")


def write(layer, feats, comment):
    path = OUT / layer / "beleriand.geojson"
    feats = sorted(feats, key=lambda f: f["properties"]["id"])
    body = ",\n".join(json.dumps(f, ensure_ascii=False, separators=(",", ":")) for f in feats)
    path.write_text('{"type":"FeatureCollection","comment":' + json.dumps(comment, ensure_ascii=False)
                    + ',"features":[\n' + body + "\n]}\n", encoding="utf-8")
    print(f"  {path.relative_to(ROOT)}: {len(feats)}")


def drop_from_sketch(layer, ids, keep_props=None):
    """Remove features now written to beleriand.geojson from v0-sketch.geojson; return their old properties."""
    path = OUT / layer / "v0-sketch.geojson"
    text = path.read_text(encoding="utf-8").replace("\r\n", "\n")
    head, _, rest = text.partition('"features":[\n')
    lines = [ln.strip() for ln in rest.rstrip().removesuffix("]}").rstrip().split(",\n")]
    old = {}
    keep = []
    for ln in lines:
        if not ln:
            continue
        f = json.loads(ln)
        if f["properties"]["id"] in ids:
            old[f["properties"]["id"]] = f["properties"]
        else:
            keep.append(ln)
    if old:
        path.write_text(head + '"features":[\n' + ",\n".join(keep) + "\n]}\n", encoding="utf-8")
        print(f"  {path.relative_to(ROOT)}: {len(old)} moved to beleriand.geojson")
    return old


# Old First Age sketch features that this pass retires (replaced by better-named ones).
RETIRED = {"cover": ["cover/doriath"]}

if __name__ == "__main__":
    layers = {"land": (land, "First Age land: Beleriand and Balar. Placed from the text (tools/seed_beleriand.py), never traced."),
              "relief": (relief, "First Age relief of Beleriand. Heights are interpretation unless the notes cite them."),
              "hydro": (hydro, "First Age rivers and lakes of Beleriand, drawn from source to mouth."),
              "cover": (cover_f, "First Age forests, fens and plains of Beleriand. Smaller polygons win."),
              "places": (places, "First Age places of Beleriand. Descriptions come from the linked Tolkien Gateway page."),
              "routes": (routes, "First Age roads of Beleriand.")}
    for layer, (feats, comment) in layers.items():
        ids = {f["properties"]["id"] for f in feats} | set(RETIRED.get(layer, []))
        old = drop_from_sketch(layer, ids)
        mine = OUT / layer / "beleriand.geojson"
        if mine.exists():     # a re-run keeps what was linked since (Wikidata ids)
            for f in json.loads(mine.read_text(encoding="utf-8"))["features"]:
                old.setdefault(f["properties"]["id"], f["properties"])
        for f in feats:      # keep what earlier passes linked (Wikidata ids, featured flags)
            p, o = f["properties"], old.get(f["properties"]["id"], {})
            if "links" in o:
                p["links"] = {**o["links"], **p.get("links", {})}
        write(layer, feats, comment)
    for layer, ids in LATER.items():
        date_later(layer, set(ids))
