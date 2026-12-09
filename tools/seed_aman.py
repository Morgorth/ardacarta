"""Generator for Aman in the Years of the Trees (Dec 2026): Valinor, Eldamar, Araman, Avathar, Tol Eressëa
and the Helcaraxë's two shores.

    python tools/seed_aman.py

Writes data/sources/<layer>/aman.geojson for every layer. After it has run, the geojson is the source of truth
and can be edited directly, as with tools/seed_numenor.py; this script records where each position came from.

Method (docs/TERRAIN.md, docs/DATA-MODEL.md): features are placed in MILES, here measured from Túna (x east,
y north), from the relations the texts give, never traced or measured off a map. The facts are in
docs/research/2026-12-aman.md.

The frame:
  * No distances. The texts give no distance inside Aman, nor its size: only directions and neighbourhoods.
    The layout follows the text; the scale is ours (speculative), kept compact so the whole land reads on one
    sheet.
  * Where. The Calacirya lies due west of Númenor: Túna 1,070 miles west of the Meneltarma, the east shore of
    Tol Eressëa (where Avallónë later stood, seen from the Meneltarma: Akallabêth) some 930 miles from it. So
    Númenor, once raised, lies nearer to Valinor than to Middle-earth (Akallabêth). Speculative.
  * The wall. The Pelóri stand on Aman's eastern coast, the highest mountains of the earth, Taniquetil the
    highest of them (Silm ch. 1), Hyarmentir far to its south (ch. 8). One pass, the Calacirya, with the green
    hill of Túna in it (ch. 5).
  * Within. Valmar in the midst of the plain, the Green Mound and the Ring of Doom before its western gates
    (ch. 1); Aulë's mansions in the midst of the land; Yavanna's pastures in the south, Oromë's woods east of
    them under Hyarmentir (ch. 8); Mandos and Nienna on the shore of the Outer Sea in the west (Valaquenta);
    Formenos in the hills of the north (ch. 7), under the Pelóri north of the pass.
  * Without. Eldamar about the pass, with Alqualondë north of it (ch. 5); Tol Eressëa in the Bay of Eldamar;
    Araman north, a wider land of barren plains running to the Helcaraxë, where Aman's shore curved east and
    Middle-earth's bore west until a narrow sea divided them (ch. 9); Avathar south, a narrow dark strip
    under the mountains' eastern feet (ch. 8).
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
T = (-2620.0, -330.0)            # Túna, miles from Hobbiton: 1,070 miles due west of the Meneltarma


def ll(x, y):
    """Miles from Túna -> display lon/lat."""
    lon, lat = xy_to_lonlat(HOBBITON_XY[0] + (T[0] + x) * MI, HOBBITON_XY[1] + (T[1] + y) * MI)
    return [round(float(lon), 5), round(float(lat), 5)]


def ll_me(x, y):
    """Miles from Hobbiton -> display lon/lat (Middle-earth)."""
    lon, lat = xy_to_lonlat(HOBBITON_XY[0] + x * MI, HOBBITON_XY[1] + y * MI)
    return [round(float(lon), 5), round(float(lat), 5)]


def pt(x, y):
    return {"type": "Point", "coordinates": ll(x, y)}


def line(pts):
    return {"type": "LineString", "coordinates": [ll(*p) for p in pts]}


def poly(pts, me=False):
    ring = [(ll_me if me else ll)(*p) for p in pts]
    return {"type": "Polygon", "coordinates": [ring + [ring[0]]]}


def blob_pts(cx, cy, rx, ry, n=28, wobble=0.10, seed=0, rot=0.0):
    pts, c, s = [], math.cos(math.radians(rot)), math.sin(math.radians(rot))
    for i in range(n):
        a = 2 * math.pi * i / n
        w = 1 + wobble * (math.sin(3 * a + seed) * 0.6 + math.sin(5 * a + 2 * seed) * 0.4)
        u, v = rx * w * math.cos(a), ry * w * math.sin(a)
        pts.append((cx + u * c - v * s, cy + u * s + v * c))
    return pts


def blob(*a, **k):
    """A smooth irregular oval (rot in degrees): a stand-in until the text gives a better shape."""
    return poly(blob_pts(*a, **k))


def F(fid, geom, geometry="sketch", dates=None, **props):
    props = {"id": fid, **{k: v for k, v in props.items() if v is not None}}
    props["confidence"] = {"geometry": geometry, **({"dates": dates} if dates else {})}
    return {"type": "Feature", "properties": props, "geometry": geom}


def V(frm=None, to=None):
    return {"from": frm, "to": to}


AMAN = V(None, "SA 3319")            # the land, until it was taken out of the world at the Downfall
ELDAR = V("YT 1133", "SA 3319")      # from the coming of the Vanyar and Noldor
HITHER = V(None, "FA 590")           # the north-west of Middle-earth that went down with Beleriand

# ------------------------------------------------------------ citations
S1 = "Silm: Of the Beginning of Days"
SV = "Silm: Valaquenta"
S3 = "Silm: Of the Coming of the Elves and the Captivity of Melkor"
S5 = "Silm: Of Eldamar and the Princes of the Eldalië"
S6 = "Silm: Of Fëanor and the Unchaining of Melkor"
S7 = "Silm: Of the Silmarils and the Unrest of the Noldor"
S8 = "Silm: Of the Darkening of Valinor"
S9 = "Silm: Of the Flight of the Noldor"
S11 = "Silm: Of the Sun and Moon and the Hiding of Valinor"
S13 = "Silm: Of the Return of the Noldor"
AK = "Silm: Akallabêth"
AA = "HoMe X: The Annals of Aman"
UTN = "UT: A Description of Númenor"

# --------------------------------------------------------------------- land
# Miles from Túna. Placed from the relations above, not traced. From the horn's tip at the Helcaraxë down the
# east coast, round the southern end, and back up the shore of the Outer Sea.
AMAN_COAST = [
    # the horn of Araman: its tip on the Helcaraxë, and its long east shore on Belegaer
    (945, 1385), (910, 1290), (820, 1200), (700, 1120), (570, 1040), (450, 950), (345, 860), (260, 760),
    (200, 660), (160, 560), (142, 460), (140, 380), (150, 310),
    # the Bay of Eldamar, wide between its capes: Alqualondë on its northern shore, the Calacirya's mouth at its
    # head, Tol Eressëa in its mouth
    (156, 248), (118, 198), (86, 160), (62, 126), (48, 95), (38, 55), (34, 15), (33, -20), (36, -60), (44, -105),
    (58, -150), (80, -195), (108, -230), (136, -252),
    # Avathar: long shores under the mountains' eastern feet, away into the south
    (120, -300), (86, -350), (60, -420), (48, -500), (42, -620), (44, -720), (46, -820), (48, -920), (48, -1020),
    (46, -1120), (42, -1220), (36, -1320), (26, -1410), (8, -1480),
    # the shore of the Outer Sea: the mountains' western feet in the far south, then the wide bow of Valinor
    (-14, -1420), (-28, -1320), (-34, -1200), (-52, -1080), (-100, -980), (-180, -880), (-270, -780), (-360, -670),
    (-440, -550), (-500, -420), (-530, -280), (-542, -130), (-540, 10), (-528, 140), (-500, 270), (-450, 400),
    # the plain pinches out where this shore meets the mountains; beyond, the horn's northern shore
    (-370, 520), (-280, 630), (-180, 730), (-60, 820), (70, 910), (200, 1000), (340, 1090), (480, 1170), (630, 1250),
    (780, 1330), (880, 1385), (930, 1410),
]
ERESSEA = blob_pts(125, -5, 24, 50, n=32, wobble=0.12, seed=2)
# Middle-earth north of Beleriand (miles from Hobbiton): its shore bearing west to the cape that faces Araman.
HITHER_NORTH = [(-120, 930), (-990, 930), (-985, 800), (-1030, 850), (-1100, 900), (-1200, 950), (-1320, 995),
                (-1440, 1035), (-1540, 1062), (-1600, 1072), (-1590, 1100), (-1500, 1160), (-1350, 1230),
                (-1150, 1300), (-900, 1360), (-600, 1400), (-120, 1420)]
NORTHERN_WASTE = [(-340, 930), (1743, 930), (1743, 1420), (-340, 1420)]


def area_sq_mi(pts):
    a = 0.0
    for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
        a += x0 * y1 - x1 * y0
    return abs(a) / 2


land = [
    F("land/aman", poly(AMAN_COAST), kind="land", name="Aman", valid=AMAN, sources=[S1, S5, S8, S9, AK],
      dates="canon", coast_wobble=0.35,
      notes="The Blessed Realm between Belegaer and the Outer Sea: the lens of Valinor behind the Pelóri, the horn of "
      "Araman curving north-east to the Helcaraxë (Silm ch. 9: Aman's shore curved east, Middle-earth's bore west), "
      "the strip of Avathar running south. The text gives no size: the scale is speculative, the layout from the "
      "text's relations (docs/research/2026-12-aman.md). Its southern end is not in the text."),
    F("land/tol-eressea", poly(ERESSEA), kind="land", name="Tol Eressëa", valid=V("YT 1151", "SA 3319"),
      sources=[S5, AK], dates="canon", coast_wobble=0.35,
      notes="The Lonely Isle, anchored by Ulmo in the Bay of Eldamar (YT 1151, Annals of Aman) within sight of Aman; "
      "the light through the Calacirya fell on its western shore. A large island: its size is not in the text."),
    F("land/hither-north", poly(HITHER_NORTH, me=True), kind="land", name=None, valid=HITHER, sources=[S9, S13],
      notes="Middle-earth north of Beleriand: its shores bore westward until only a narrow sea, filled with grinding "
      "ice, divided them from Aman (Silm ch. 9). Sketch: no text describes this coast."),
    F("land/northern-waste", poly(NORTHERN_WASTE, me=True), kind="land", name=None, sources=["LotR: Appendix A I"],
      notes="The Northern Waste beyond the old top of the map (935 miles north of Hobbiton), added when the grid grew "
      "north for the Helcaraxë: without it that edge would have become a coast. No atlas shows it yet."),
]


# ------------------------------------------------------------------- relief
def ridge(fid, pts, crest, width_km, style="alpine", valid=AMAN, **kw):
    return F(f"relief/{fid}", line(pts), kind="ridge", crest_m=crest, width_km=width_km, style=style, valid=valid, **kw)


def peak(fid, x, y, elev, radius_km=10, valid=AMAN, **kw):
    return F(f"relief/{fid}", pt(x, y), kind="peak", elevation_m=elev, radius_km=radius_km, valid=valid, **kw)


def hills(fid, geom, relief_m, valid=AMAN, **kw):
    return F(f"relief/{fid}", geom, kind="hills", relief_m=relief_m, valid=valid, **kw)


def plateau(fid, geom, base, edge_km=10, valid=AMAN, **kw):
    return F(f"relief/{fid}", geom, kind="plateau", base_m=base, edge_km=edge_km, valid=valid, **kw)


def cleft(fid, pts, width_km, wall_km, valid=AMAN, **kw):
    return F(f"relief/{fid}", line(pts), kind="cleft", width_km=width_km, wall_km=wall_km, valid=valid, **kw)


relief = [
    # The Pelóri, one wall on the eastern coast, drawn in lengths so its height can fall away from the pass.
    ridge("pelori", [(-30, 300), (-28, 230), (-28, 160), (-29, 90), (-28, 0), (-28, -72), (-29, -130), (-28, -200),
                     (-28, -280), (-29, -360), (-30, -425)],
          3900, 65, name="Pelóri", sources=[S1, S5, S8], geometry="inferred",
          notes="The Mountains of Defence on Aman's eastern coast, the highest mountains of the earth (Silm ch. 1). "
          "Crest heights are interpretation: the text gives only the order (above every range of Middle-earth)."),
    cleft("calacirya", [(-84, 0), (24, 0)], 16, 9, valid=ELDAR, sources=[S5], geometry="inferred", dates="canon",
          notes="The Cleft of Light: the one pass, a deep steep-walled valley the Valar cut through the Pelóri when "
          "the Elves came (YT 1133), so that the light of the Trees reached them (Silm ch. 5). Its width is "
          "interpretation."),
    ridge("pelori-north", [(-30, 300), (-40, 390), (-44, 480), (-44, 570), (-20, 670), (32, 770), (110, 870)],
          3400, 58, sources=[S9],
          notes="The wall north of Eldamar, Araman's barren plains under its eastern side (Silm ch. 9); here it "
          "crosses the land to meet the Outer Sea, and Valinor's plain pinches out. Sketch."),
    ridge("pelori-araman", [(110, 870), (210, 960), (330, 1050), (470, 1130)], 2600, 46, sources=[S9]),
    ridge("pelori-far-north", [(470, 1130), (620, 1210), (770, 1290), (860, 1340)], 1900, 34, sources=[S9],
          notes="Lower toward the Ice. Sketch."),
    ridge("pelori-south", [(-30, -425), (-28, -500), (-24, -600), (-18, -700), (-10, -800), (-2, -900)], 3300, 56,
          sources=[S8], notes="Avathar's dark shore lay beneath the sheer walls of these mountains (Silm ch. 8)."),
    ridge("pelori-far-south", [(-2, -900), (0, -1000), (2, -1100), (4, -1200), (6, -1300), (8, -1400)], 2500, 38,
          sources=[S8], geometry="speculative", notes="The south of Aman is not described."),
    peak("taniquetil", -28, -72, 7000, 26, dominant=True, name="Taniquetil", sources=[S1, SV, S5], geometry="sketch",
         notes="The highest of the Pelóri and of all the mountains of the earth, Ilmarin on its summit (Silm ch. 1). "
         "Just south of the pass (Tolkien Gateway: the Calacirya lay north of Taniquetil). 7,000 m is interpretation "
         "(Thangorodrim is 5,000 m here); the Pelóri's crest is kept at 3,900 m so that none of its crags, which "
         "the build throws up to 1.76 times the crest, overtops it."),
    peak("hyarmentir", -30, -425, 6500, 22, dominant=True, name="Hyarmentir", sources=[S8, AA],
         notes="The highest mountain of that region, far south of Taniquetil; Melkor and Ungoliant climbed it from "
         "Avathar and came down its long western slopes (Silm ch. 8). Height interpretation."),
    peak("tuna", 0, 0, 330, 3.5, name="Túna", sources=[S5],
         notes="The high green hill raised in the Calacirya, Tirion on its crown (Silm ch. 5). In the client its "
         "piece stands on a levelled pad."),
    hills("formenos-hills", blob(-108, 332, 46, 34, seed=5), 420, style="rugged", name=None, sources=[S7],
          notes="Fëanor made his stronghold in the hills in the north of Valinor (Silm ch. 7). Drawn under the inner "
          "feet of the Pelóri north of the Calacirya, the Great Sea just beyond the wall: where exactly is not told."),
    hills("mandos-shore", blob(-508, 70, 20, 28, seed=7), 260, style="rugged", name=None, sources=[SV],
          notes="High ground on the shore of the Outer Sea for the caverns of Mandos. Interpretation."),
    hills("eressea-downs", blob(125, -5, 13, 34, seed=9), 160, name=None, valid=V("YT 1151", "SA 3319"), sources=[S5],
          notes="Low downs along the isle's spine. Interpretation."),
]

# -------------------------------------------------------------------- hydro
# The texts name no river in Aman, so none is drawn. Lórellin is its only named water.
hydro = [
    F("hydro/lorellin", blob(-345, -185, 8, 5.5, n=24, wobble=0.12, seed=3, rot=20), kind="lake", name="Lórellin",
      sources=[SV], valid=AMAN, notes="The tree-shadowed lake in the gardens of Lórien, with the isle where Estë "
      "sleeps by day (Valaquenta). Where the gardens lay is not in the text."),
]


# -------------------------------------------------------------------- cover
def cover(fid, geom, biome, name, sources, valid=AMAN, **kw):
    return F(f"cover/{fid}", geom, kind="cover", biome=biome, name=name, sources=sources, valid=valid, **kw)


# The plain of Valinor: from the Pelóri's western feet to the Outer Sea (drawn past the coast; the sea trims it).
PLAIN_EAST = [(-36, -900), (-46, -800), (-56, -700), (-64, -600), (-70, -500), (-74, -425), (-70, -360), (-70, -280),
              (-70, -130), (-72, -72), (-70, -25), (-70, 25), (-72, 90), (-70, 160), (-70, 230), (-72, 300),
              (-80, 390), (-84, 480), (-84, 570), (-62, 670), (-12, 770), (60, 860), (130, 930)]
PLAIN_WEST = [(70, 925), (-70, 835), (-195, 745), (-295, 645), (-385, 535), (-468, 410), (-520, 275), (-548, 140),
              (-562, 10), (-564, -130), (-552, -285), (-520, -430), (-458, -562), (-376, -685), (-285, -797),
              (-195, -898), (-112, -1000), (-56, -1000)]
ARAMAN_S = [(10, 246), (165, 246), (165, 640), (20, 640), (0, 560), (-4, 390), (8, 300)]
ARAMAN_N = [(160, 640), (205, 655), (265, 760), (350, 860), (455, 950), (575, 1040), (705, 1120), (825, 1200),
            (915, 1290), (950, 1385), (880, 1385), (770, 1320), (640, 1245), (500, 1160), (360, 1080), (240, 990),
            (140, 900), (70, 800), (20, 700), (20, 640)]
AVATHAR = [(14, -256), (140, -254), (122, -300), (88, -350), (62, -420), (50, -500), (44, -620), (48, -820),
           (50, -1020), (44, -1220), (28, -1410), (8, -1480), (2, -1400), (8, -1200), (10, -1000), (6, -800),
           (4, -600), (2, -430), (10, -300)]
ELDAMAR = [(10, -252), (145, -256), (160, 246), (10, 246), (10, 8), (-76, 8), (-76, -8), (10, -8)]
cover_f = [
    # Open country under everything: the climate model would make the whole wet western land one wood.
    cover("valinor-plain", poly(PLAIN_EAST + PLAIN_WEST), "grassland", "Plain of Valinor", [S1, S8],
          notes="The shining plain between the Pelóri and the Outer Sea, Valmar in its midst (Silm ch. 1, 8)."),
    cover("pastures-of-yavanna", blob(-292, -410, 105, 60, seed=11, rot=-18), "farmland", "Pastures of Yavanna", [S8],
          notes="In the south of Valinor, golden with the tall wheat of the gods; west of Oromë's woods (Silm ch. 8)."),
    cover("woods-of-orome", blob(-148, -385, 60, 80, seed=12), "broadleaf-forest", "Woods of Oromë", [S8],
          notes="Under Hyarmentir's western slopes, east of the pastures (Silm ch. 8)."),
    cover("gardens-of-lorien", blob(-345, -185, 50, 38, seed=13, rot=15), "woodland", "Gardens of Lórien", [SV],
          notes="The fairest of all places in the world, with silver willows and many lakes (Valaquenta). Placed in "
          "the west of the plain, south of Aulë's mansions; the text does not say where (Tolkien Gateway: the south)."),
    cover("eldamar-shore", poly(ELDAMAR), "grassland", None, [S5], edge_km=5,
          notes="The coastland of Elvenhome and the floor of the pass, lit through the Calacirya (Silm ch. 5)."),
    cover("eressea-open", blob(125, -5, 30, 56, seed=14), "grassland", None, [S5], valid=V("YT 1151", "SA 3319"),
          edge_km=5, notes="Its western shore grew green and fair in the light through the pass (Silm ch. 5)."),
    cover("eressea-woods", blob(120, -5, 11, 34, seed=15), "broadleaf-forest", None, [S5, UTN],
          valid=V("YT 1151", "SA 3319"), character="mallorn", edge_km=4,
          notes="The fragrant trees of the isle, the mallorn among them: seedlings were brought from Eressëa to "
          "Númenor (UT)."),
    cover("araman", poly(ARAMAN_N), "tundra", "Araman", [S9], edge_km=8,
          notes="Barren plains between the mountains and the sea, ever colder as the Ice drew nearer (Silm ch. 9)."),
    cover("araman-south", poly(ARAMAN_S), "heath", None, [S9], edge_km=8,
          notes="The borders of Araman next to the Guarded Realm, mountainous and cold (Silm ch. 9)."),
    cover("avathar", poly(AVATHAR), "barren", "Avathar", [S8], edge_km=4,
          notes="A narrow land under the eastern feet of the Pelóri, its long and mournful shores lightless and "
          "unexplored; the shadows there were the deepest in the world (Silm ch. 8)."),
]


# ------------------------------------------------------------------- places
def place(slug, x, y, ptype, name, tg, sources, valid=AMAN, dates="inferred", me=False, **kw):
    names = name if isinstance(name, list) else [{"name": name}]
    geom = {"type": "Point", "coordinates": ll_me(x, y)} if me else pt(x, y)
    return F(f"place/{slug}", geom, dates=dates, type=ptype, names=names,
             links={"tolkien_gateway": tg} if tg else None, sources=sources, valid=valid, **kw)


TREES = V("YT 1", "SA 3319")
places = [
    place("aman", -250, 250, "realm", [{"name": "Aman"}, {"name": "the Blessed Realm"}, {"name": "the Undying Lands"}],
          "Aman", [S1, AK], featured=True, notes="The land of the Valar in the Uttermost West."),
    place("valinor", -360, -110, "realm", [{"name": "Valinor"}, {"name": "the Guarded Realm"}], "Valinor", [S1, S8],
          featured=True, notes="The realm of the Valar behind the Pelóri."),
    place("eldamar", 26, -120, "realm", [{"name": "Eldamar"}, {"name": "Elvenhome"}, {"name": "Elendë", "lang": "Quenya"}],
          "Eldamar", [S5], valid=ELDAR, notes="The land of the Elves about the Calacirya and on the shores east of "
          "the mountains."),
    place("araman", 150, 700, "realm", "Araman", "Araman", [S9],
          notes="The barren northern coastland outside the mountain-fence."),
    place("avathar", 14, -575, "realm", "Avathar", "Avathar", [S8],
          notes="The dark, narrow land south of the Bay of Eldamar. Its shores 'stretched away into the south, lightless "
                "and unexplored': the atlas window ends some 670 miles south of Túna and the land runs on off it."),
    # ---- the Valar
    place("valmar", -215, -45, "city", [{"name": "Valmar"}, {"name": "Valimar"}, {"name": "the City of Many Bells"}],
          "Valmar", [S1, S8], valid=TREES, featured=True, culture="valar",
          notes="The city of the Valar in the midst of the plain, with golden gates and silver domes (Silm ch. 1, 8)."),
    place("two-trees", -229, -45, "landmark",
          [{"name": "the Two Trees", "common": True}, {"name": "Ezellohar"}, {"name": "the Green Mound"},
           {"name": "Corollairë", "lang": "Quenya"}],
          "Two Trees of Valinor", [S1, S8, AA], valid=TREES, featured=True, culture="valar",
          notes="The green mound before the western gate of Valmar, where silver Telperion and golden Laurelin grew, "
          "Varda's wells of light beneath them (Silm ch. 1). They were killed in YT 1495; their dead stems stood on "
          "(ch. 11). Drawn a few miles from the city so the pieces do not stand on one another."),
    place("mahanaxar", -222, -53, "landmark", [{"name": "the Ring of Doom", "common": True}, {"name": "Máhanaxar"}],
          "Máhanaxar", [S1, AA], valid=TREES, culture="valar",
          notes="The thrones of the Valar in a ring before the golden gates of Valmar, by the Green Mound (Silm ch. 1)."),
    place("taniquetil", -28, -72, "peak",
          [{"name": "Taniquetil"}, {"name": "Oiolossë", "lang": "Quenya"}, {"name": "the Holy Mountain"}],
          "Taniquetil", [S1, SV, S5], featured=True, culture="valar",
          notes="The highest mountain of the earth, ever white; Ilmarin, the domed halls of Manwë and Varda, on its "
          "summit (Silm ch. 1)."),
    place("ilmarin", -28, -70.5, "dwelling", [{"name": "Ilmarin"}, {"name": "the Halls of Manwë and Varda"}],
          "Ilmarin", [S1, SV], valid=TREES, culture="valar",
          notes="On the summit of Taniquetil; part of the mountain's piece."),
    place("house-of-ingwe", -72, -86, "dwelling", [{"name": "House of Ingwë"}], "Ingwë", [S5, AA],
          valid=V("YT 1165", "SA 3319"), culture="elf", dates="inferred",
          notes="The Vanyar left Tirion for the mountain of Manwë and the plains and woods of Valinor; Ingwë dwelt "
          "thereafter at the feet of Manwë on Taniquetil (Silm ch. 5). The name is ours; the last Vanyar left Tirion "
          "in YT 1165 (Annals of Aman)."),
    place("mansions-of-aule", -335, -25, "dwelling", [{"name": "Mansions of Aulë"}], "Mansions of Aulë", [S1, S5],
          valid=TREES, culture="valar", notes="In the midst of Valinor, where Aulë laboured long (Silm ch. 1)."),
    place("lorellin", -345, -185, "water", [{"name": "Lórellin"}], "Lórellin", [SV], culture="valar",
          notes="The lake of Lórien; Estë sleeps by day on its isle (Valaquenta)."),
    place("halls-of-mandos", -514, 64, "dwelling", [{"name": "Halls of Mandos"}, {"name": "Mandos"}],
          "Halls of Mandos", [SV, S1], valid=TREES, featured=True, culture="valar",
          notes="Westward in Valinor on the shore of the Outer Sea: caverns that grow as the ages pass (Valaquenta)."),
    place("halls-of-nienna", -512, 132, "dwelling", [{"name": "Halls of Nienna"}], "Halls of Nienna", [SV],
          valid=TREES, culture="valar",
          notes="West of West, on the borders of the world, near Mandos; her windows look outward (Valaquenta)."),
    place("hyarmentir", -30, -425, "peak", "Hyarmentir", "Hyarmentir", [S8, AA],
          notes="The highest mountain of the south, far from Taniquetil (Silm ch. 8)."),
    # ---- the Eldar
    place("calacirya", -36, 3, "pass", [{"name": "Calacirya"}, {"name": "the Pass of Light"}], "Calacirya", [S5],
          valid=ELDAR, dates="canon", notes="The cleft the Valar made in the Pelóri for the Elves (YT 1133)."),
    place("tirion", 0, 0, "city", [{"name": "Tirion"}, {"name": "Tirion upon Túna"}], "Tirion", [S5, S9, AA],
          valid=V("YT 1140", "SA 3319"), dates="canon", featured=True, culture="elf",
          notes="The white city of the Noldor on the green hill of Túna in the Calacirya: crystal stairs, the Great "
          "Square with the white tree Galathilion, and the Mindon Eldaliéva with its silver lamp (Silm ch. 5)."),
    place("alqualonde", 64, 128, "haven", [{"name": "Alqualondë"}, {"name": "the Haven of the Swans"}], "Alqualondë",
          [S5, S9, AA], valid=V("YT 1162", "SA 3319"), dates="canon", featured=True, culture="elf",
          notes="The city of the Teleri on the shore north of the Calacirya: halls of pearl, lamplit quays, the "
          "swan-ships, and a harbour entered under an arch of living rock (Silm ch. 5)."),
    place("tol-eressea", 125, 22, "realm", [{"name": "Tol Eressëa"}, {"name": "the Lonely Isle"}], "Tol Eressëa",
          [S5, AK], valid=V("YT 1151", "SA 3319"), dates="canon",
          notes="Anchored in the Bay of Eldamar; the Teleri lived here until they sailed on to Aman in YT 1161."),
    place("white-tree-of-eressea", 108, -12, "landmark",
          [{"name": "White Tree of Eressëa", "common": True}, {"name": "Celeborn", "lang": "Sindarin"}],
          "Celeborn (White Tree)", [S5, AK], valid=V("YT 1142", "SA 3319"), culture="elf", dates="speculative",
          notes="A seedling of Galathilion planted on the isle; from it came Nimloth of Númenor (Silm ch. 5, "
          "Akallabêth). When it was planted is not told."),
    place("avallone", 148, -5, "haven", [{"name": "Avallónë"}], "Avallónë", [AK, "Silm: Of the Rings of Power and the Third Age"],
          valid=V("SA 1", "SA 3319"), dates="inferred", featured=True, culture="elf",
          notes="The haven on the isle's eastern shore, its white tower the first sight of the Undying Lands from the "
          "sea; the Eldar who returned after the War of Wrath lived there (Akallabêth). Not on the map of the Years "
          "of the Trees."),
    place("bay-of-eldamar", 92, -110, "water", [{"name": "Bay of Eldamar"}], "Bay of Eldamar", [S5]),
    place("formenos", -106, 330, "fortress", [{"name": "Formenos"}], "Formenos", [S7, S9, AA],
          valid=V("YT 1490", "SA 3319"), dates="canon", featured=True, culture="elf",
          notes="The stronghold and treasury of Fëanor in the hills of the north of Valinor, built at his banishment "
          "(YT 1490); Finwë was slain at its doors (Silm ch. 7, 9). Placed under the Pelóri some 330 miles north of "
          "Tirion, near the mountain wall and the sea beyond it; the text gives no distance."),
    # ---- the shadow, and the road into exile
    place("ungoliants-ravine", 22, -455, "landmark", [{"name": "Ungoliant's Ravine"}], "Ungoliant", [S8],
          valid=V(None, "YT 1495"), dates="inferred", culture="dark",
          notes="In a ravine of Avathar under the mountains Ungoliant had made her abode, weaving her black webs "
          "(Silm ch. 8). The name is ours."),
    place("doom-of-mandos", 130, 396, "landmark", [{"name": "the Doom of Mandos"}], "Doom of Mandos", [S9],
          valid=V("YT 1495", "SA 3319"), dates="canon",
          notes="On the borders of Araman a dark figure stood on a high rock above the shore and spoke the Prophecy "
          "of the North to the Noldor (Silm ch. 9). Where on the shore is not told."),
    place("oiomure", 610, 1118, "realm", [{"name": "Oiomúrë"}], "Oiomúrë", [S9],
          notes="A shore of great mists near the Helcaraxë (Silm ch. 9)."),
    place("helcaraxe", -1640, 1045, "water", [{"name": "Helcaraxë"}, {"name": "the Grinding Ice"}], "Helcaraxë",
          [S9, S13], valid=HITHER, dates="canon", featured=True, me=True,
          notes="The narrow sea between Araman and Middle-earth, where the Outer Sea and Belegaer met in fogs of "
          "deathly cold and clashing hills of ice (Silm ch. 9)."),
    place("ekkaia", -690, -330, "water", [{"name": "the Outer Sea"}, {"name": "Ekkaia", "lang": "Quenya"},
                                         {"name": "the Encircling Sea"}], "Ekkaia", [S1, SV],
          notes="Its dark waters wash the western shores of Valinor (Silm ch. 1)."),
    place("sundering-seas", 500, 240, "water", [{"name": "the Sundering Seas"}, {"name": "Belegaer", "lang": "Sindarin"}],
          "Belegaer", [S5, "LotR: FR II-8"], notes="The Great Sea between Aman and Middle-earth."),
]

routes = []


def write(layer, feats, comment):
    path = OUT / layer / "aman.geojson"
    feats = sorted(feats, key=lambda f: f["properties"]["id"])
    body = ",\n".join(json.dumps(f, ensure_ascii=False, separators=(",", ":")) for f in feats)
    path.write_text('{"type":"FeatureCollection","comment":' + json.dumps(comment, ensure_ascii=False)
                    + ',"features":[\n' + body + "\n]}\n", encoding="utf-8")
    print(f"  {path.relative_to(ROOT)}: {len(feats)}")


if __name__ == "__main__":
    print(f"Aman: {area_sq_mi(AMAN_COAST):,.0f} square miles; Tol Eressëa: {area_sq_mi(ERESSEA):,.0f}")
    layers = {"land": (land, "Aman, Tol Eressëa and the far north of Middle-earth. Placed from the text (tools/seed_aman.py), never traced."),
              "relief": (relief, "Relief of Aman: the Pelóri, Taniquetil, the Calacirya. Heights are interpretation."),
              "hydro": (hydro, "Waters of Aman. The texts name no river there."),
              "cover": (cover_f, "The plain, woods and wastes of Aman. Smaller polygons win."),
              "places": (places, "Places of Aman. Descriptions come from the linked Tolkien Gateway page.")}
    for layer, (feats, comment) in layers.items():
        mine = OUT / layer / "aman.geojson"
        old = {}
        if mine.exists():     # a re-run keeps what was linked since (Wikidata ids)
            for f in json.loads(mine.read_text(encoding="utf-8"))["features"]:
                old[f["properties"]["id"]] = f["properties"]
        for f in feats:
            p, o = f["properties"], old.get(f["properties"]["id"], {})
            if "links" in o:
                p["links"] = {**o["links"], **p.get("links", {})}
        write(layer, feats, comment)
