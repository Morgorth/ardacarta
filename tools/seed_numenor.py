"""Generator for Second Age Númenor (Dec 2026), the second pass after the v0 sketch.

    python tools/seed_numenor.py

Writes data/sources/<layer>/numenor.geojson for every layer, and takes the Númenor features
it replaces out of v0-sketch.geojson (ids are kept, so nothing that links to them breaks).
After it has run, the geojson is the source of truth and can be edited directly, as with
tools/seed_beleriand.py; this script records where each position came from.

Method (docs/TERRAIN.md, docs/DATA-MODEL.md): features are placed in MILES, here measured from
the Meneltarma (x east, y north), from the distances and relations the texts give, never traced
or measured off a map. Where Tolkien Gateway states a relation only from Christopher Tolkien's
map of Númenor (UT), the feature stays `sketch`. The facts are in docs/research/2026-12-numenor.md.

The frame:
  * Size. The island covered "probably some 180,000 square miles" (NoME XIII). Its central part,
    the Mittalmar, was some 250 miles across (UT), an oval 250 miles west to east and 170 north
    to south [M]. Forostar ran some 200 miles from the Mittalmar to the North Cape [M]; Orrostar
    was a block about 200 miles west to east [M]; Andustar about 150 by 100 miles [M]; the Bay of
    Eldanna's mouth more than 100 miles across [M]. The v0 sketch's star was a third of the size.
  * Shape. Five promontories: Forostar north, Andustar west, Hyarnustar south-west, Hyarrostar
    south-east (wide, and holding the easternmost point [M]), Orrostar east (UT). The land tilts
    south and a little west; the northern coasts are all sea-cliffs (UT).
  * Inside. Meneltarma near the Mittalmar's centre, 3,000 ft above the plain (NoME XIII), with
    five grassy roots; Noirinan between the south-west and south-east roots, the Siril's spring
    there; the Siril due south to Nindamos (UT). Armenelos close to the mountain in Arandor;
    Rómenna 50 miles east of Armenelos [M], on the firth's south side [M]. The great road runs
    Rómenna - Armenelos - Meneltarma - Ondosto (southern Forostar) - Andúnië (UT).
  * Where. Tolkien never placed the island. It lay nearer Aman than Middle-earth (Akallabeth), and
    ships sailed straight from it to Lindon (UT, Aldarion and Erendis). The Meneltarma stands where
    the v0 sketch put it, 1,550 miles west and 330 south of Hobbiton: some 1,420 miles from the
    Grey Havens (Willis reckons 2,000-3,000 km to Lindon), at about 47 N, warm enough for the
    vineyards of Hyarnustar. Speculative.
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
M = (-1550.0, -330.0)            # the Meneltarma, miles from Hobbiton


def ll(x, y):
    """Miles from the Meneltarma -> display lon/lat."""
    lon, lat = xy_to_lonlat(HOBBITON_XY[0] + (M[0] + x) * MI, HOBBITON_XY[1] + (M[1] + y) * MI)
    return [round(float(lon), 5), round(float(lat), 5)]


def ll_me(x, y):
    """Miles from Hobbiton -> display lon/lat (Middle-earth)."""
    lon, lat = xy_to_lonlat(HOBBITON_XY[0] + x * MI, HOBBITON_XY[1] + y * MI)
    return [round(float(lon), 5), round(float(lat), 5)]


def pt(x, y):
    return {"type": "Point", "coordinates": ll(x, y)}


def line(pts):
    return {"type": "LineString", "coordinates": [ll(*p) for p in pts]}


def poly(pts):
    ring = [ll(*p) for p in pts]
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


SA = V("SA 1", "SA 3319")        # the land of Númenor, raised at the beginning of the age until the Downfall
REALM = V("SA 32", "SA 3319")    # the realm, from Elros's crowning

# ------------------------------------------------------------ citations
UTN = "UT: A Description of Númenor"
UTW = "UT: Aldarion and Erendis"
UTK = "UT: The Line of Elros"
UTM = "UT: The map of Númenor (via Tolkien Gateway)"
AK = "Silm: Akallabêth"
NM = "NoME: Of the Land and Beasts of Númenor"
UTL = "UT: The History of Galadriel and Celeborn, Appendix D (The Port of Lond Daer)"
AB = "LotR: Appendix B"

# --------------------------------------------------------------------- land
# Miles from the Meneltarma, anticlockwise from the North Cape. Placed from the extents above, not traced.
NUMENOR = [
    # the North Cape, Forostar's west coast (cliffs all along the north, UT)
    (5, 288), (-15, 281), (-30, 263), (-38, 240), (-50, 215), (-55, 190), (-62, 165), (-72, 143), (-90, 130),
    (-106, 126),
    # Andustar's high northern coast, its fir woods above the sea
    (-122, 129), (-142, 127), (-166, 131), (-190, 133), (-215, 131), (-240, 129), (-262, 123), (-276, 112),
    # the Bay of Andúnië, greatest of the three western bays: Andúnië under the cliffs at its eastern end
    (-262, 116), (-245, 118), (-226, 117), (-207, 114), (-190, 108), (-194, 94), (-214, 86), (-240, 82),
    (-264, 76), (-282, 70),
    # the second and third bays of the west coast
    (-285, 65), (-268, 60), (-253, 55), (-264, 49), (-286, 45), (-290, 35), (-270, 29), (-261, 22), (-278, 16),
    (-291, 8),
    # the Bay of Eldanna: its north shore, the bight's back with Eldalondë in the middle, its south shore
    (-272, -1), (-246, -2), (-221, -6), (-196, -10), (-172, -14), (-156, -18), (-145, -25), (-149, -37),
    (-160, -52), (-178, -66), (-198, -78), (-222, -90), (-247, -100), (-270, -107), (-283, -112),
    # Hyarnustar's mountainous west coast and south-west cape, cliffs on the west and south (UT)
    (-287, -130), (-284, -152), (-289, -175), (-279, -199), (-263, -219),
    # its long southern shores, white beaches and grey shingle, north-east to the Siril's marshy mouth at
    # Nindamos, in the notch between Hyarnustar and Hyarrostar (UT)
    (-236, -229), (-206, -228), (-176, -219), (-146, -208), (-116, -195), (-86, -181), (-59, -168), (-35, -158),
    (-15, -152), (-3, -151), (4, -157), (11, -151),
    # Hyarrostar, wide to the south and east: its white sands out to the island's easternmost point
    (30, -157), (55, -168), (85, -180), (116, -190), (148, -194), (180, -188), (212, -174), (245, -154),
    (278, -130), (308, -104), (332, -80), (350, -58), (347, -38),
    # back along Hyarrostar's north coast to the narrow mouth of the Bay of Rómenna
    (326, -27), (300, -27), (276, -30), (258, -32),
    # the bay's south shore, wide in the middle, narrowing to the Firth of Rómenna (Rómenna on its south side)
    # (no strait narrower than ~15 miles: the build roughens coasts by ~9 km and would close it)
    (240, -36), (215, -46), (190, -52), (165, -49), (140, -36), (124, -24), (114, -18), (100, -17), (86, -15),
    (72, -8),
    # the firth's north shore (Orrostar), the bay's north shore, out to the mouth
    (86, 0), (104, 2), (118, 2), (136, 5), (166, 9), (196, 9), (222, 8), (246, 7), (262, 9),
    # Orrostar, a block some 200 miles west to east, hills along its northern coast (UT)
    (282, 11), (302, 13), (318, 18), (323, 36), (316, 58), (305, 78), (280, 86), (250, 90), (220, 94),
    (190, 96), (160, 98), (135, 100), (110, 104),
    # Forostar's east coast north to Sorontil's cliffs and the Cape
    (93, 118), (80, 140), (70, 165), (62, 190), (55, 215), (48, 240), (40, 262), (28, 278), (15, 286),
]


def area_sq_mi(pts):
    a = 0.0
    for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
        a += x0 * y1 - x1 * y0
    return abs(a) / 2


land = [
    F("land/numenor", poly(NUMENOR), kind="land", name="Númenor (Elenna)", valid=SA,
      sources=[UTN, UTM, NM, AK], dates="canon", coast_wobble=0.3,
      notes="A five-pointed star of some 180,000 square miles (NoME XIII): the Mittalmar 250 miles across, Forostar "
      "200 miles to the North Cape, Orrostar a 200-mile block, Andustar about 150 by 100 miles, the Bay of Eldanna's "
      "mouth over 100 miles wide; Hyarrostar holds the easternmost point. Shaped from those extents, not traced. "
      "Where it lay is speculative: see tools/seed_numenor.py."),
    F("land/tol-uinen", blob(172, -27, 1.8, 1.3, seed=3), kind="land", name="Tol Uinen", valid=SA,
      sources=[UTW, UTM], notes="A small isle in the Bay of Rómenna, sacred to Uinen; Calmindon stood on it."),
]


# ------------------------------------------------------------------- relief
def ridge(fid, pts, crest, width_km, style="worn", valid=SA, **kw):
    return F(f"relief/{fid}", line(pts), kind="ridge", crest_m=crest, width_km=width_km, style=style, valid=valid, **kw)


def peak(fid, x, y, elev, radius_km=10, valid=SA, **kw):
    return F(f"relief/{fid}", pt(x, y), kind="peak", elevation_m=elev, radius_km=radius_km, valid=valid, **kw)


def hills(fid, geom, relief_m, valid=SA, **kw):
    return F(f"relief/{fid}", geom, kind="hills", relief_m=relief_m, valid=valid, **kw)


def plateau(fid, geom, base, edge_km=10, valid=SA, **kw):
    return F(f"relief/{fid}", geom, kind="plateau", base_m=base, edge_km=edge_km, valid=valid, **kw)


MITTALMAR = blob_pts(0, 0, 122, 82, n=36, wobble=0.06, seed=4)
# Forostar's highland, reaching past the coast so the land stands to the sea as cliffs (UT: the northern coasts
# were all sea-cliffs; tremendous cliffs about Sorontil).
FOROSTAR = [(-112, 104), (-120, 140), (-80, 150), (-68, 200), (-50, 260), (-20, 300), (20, 300), (60, 270),
            (75, 210), (90, 150), (112, 120), (60, 100), (0, 96), (-60, 92)]
ANDUSTAR_N = [(-110, 112), (-110, 145), (-290, 140), (-290, 112), (-262, 119), (-226, 120), (-192, 112), (-160, 112)]
relief = [
    plateau("mittalmar", poly(MITTALMAR), 320, 30, name="Mittalmar", sources=[UTN, UTM],
            notes="The Inlands: pasture and low downs, higher than the coastlands as the island tilts south and west "
            "(UT). An oval 250 by 170 miles [M]. Height interpretation."),
    peak("meneltarma", 0, 0, 1235, 13, name="Meneltarma", sources=[UTN, NM, AK],
         notes="3,000 ft above the surrounding plain (NoME XIII): the Mittalmar's 320 m and 914 m. Gentle at its base, "
         "steep near the summit, which is flat and a little sunken (UT).", confidence=None),
    # the Tarmasundar, the five grassy roots of the Pillar, reaching toward the five regions (UT)
    *[ridge(f"tarmasundar-{k}{i}", seg, crest, 7 if i == 0 else 6,
            sources=[UTN])
      for k, ends in {"n": (4, 46), "w": (-46, 10), "sw": (-31, -33), "se": (30, -34), "e": (45, 12)}.items()
      for i, (seg, crest) in enumerate([([(0, 0), (ends[0] * 0.5, ends[1] * 0.5)], 330),
                                        ([(ends[0] * 0.45, ends[1] * 0.45), ends], 170)])],
    hills("emerie", blob(-72, -26, 34, 24, seed=8), 110, name="Emerië", sources=[UTN, UTW],
          notes="Green grass and rolling hills, sheep country, in the Mittalmar (UT)."),
    plateau("forostar", poly(FOROSTAR), 430, 5, name="Forostar", sources=[UTN, UTM],
            notes="Rocks, cliffs and high moors (UT); its highland meets the sea in cliffs. Height interpretation."),
    hills("forostar-moors", blob(5, 175, 48, 70, seed=11), 170, name=None, style="rugged", sources=[UTN]),
    ridge("forostar-heights", [(-8, 118), (-4, 160), (2, 195)], 220, 22, sources=[UTN]),
    ridge("forostar-north", [(2, 195), (10, 235), (22, 268)], 480, 16, style="alpine", sources=[UTN],
          notes="Rockier and more mountainous toward the North Cape (UT)."),
    peak("sorontil", 30, 257, 1350, 7, name="Sorontil", sources=[UTN, "UT: Index"],
         notes="Near the North Cape, falling sheer into the sea in tremendous cliffs on the east; the Eagles' home and "
         "Tar-Meneldur's tower (UT). Height interpretation."),
    hills("andunie-heights", blob(-176, 100, 16, 13, seed=13), 230, name=None, sources=[UTN, AK],
          notes="The steep slopes behind Andúnië, where many of its houses stood (UT)."),
    plateau("andustar-north", poly(ANDUSTAR_N), 380, 5, name=None, sources=[UTN],
            notes="Andustar's northern coasts high and rocky, grown with firs (UT); the Bay of Andúnië's shore a narrow "
            "shelf under steep cliffs (UT)."),
    hills("andustar-uplands", blob(-170, 55, 55, 35, seed=12), 160, name=None, sources=[UTN],
          notes="The higher ground of Andustar, under beech and birch (UT)."),
    ridge("orrostar-hills", [(128, 93), (170, 92), (215, 89), (260, 84), (300, 74)], 300, 13, name="Hills of Orrostar",
          sources=[UTN], notes="A range of hills along Orrostar's northern coast, sheltering it from the north-east wind (UT)."),
    ridge("hyarnustar-mountains", [(-180, -208), (-226, -214), (-260, -196), (-272, -164), (-264, -126)], 780, 20,
          style="alpine", name="Mountains of Hyarnustar", sources=[UTN],
          notes="The far south-west of Hyarnustar was mountainous, with high cliffs on its west and south coasts (UT)."),
]

# -------------------------------------------------------------------- hydro
def river(fid, pts, name, sources, valid=SA, **kw):
    return F(f"hydro/{fid}", line(pts), kind="river", name=name, sources=sources, valid=valid, **kw)


NUNDUINE = [(-34, 2), (-52, -3), (-72, -7), (-92, -11), (-110, -15), (-126, -20), (-138, -24), (-146, -27)]
hydro = [
    river("siril", [(0, -9), (3, -36), (-3, -58), (4, -80), (-2, -102), (4, -122), (0, -138), (4, -153)], "Siril",
          [UTN, UTM], valley_km=7,
          notes="Rose in Noirinan under the Meneltarma and ran due south to the sea at Nindamos; slow and winding in "
          "its lower course, meeting the sea among marshes and reed flats (UT)."),
    river("nunduine", NUNDUINE, "Nunduinë", [UTN, UTM], valley_km=6,
          notes="Flowed west out of the Mittalmar, spreading into Nísinen near the sea; its mouth at Eldalondë (UT)."),
    F("hydro/nisinen", blob(-121, -18, 15, 2.6, n=24, wobble=0.12, seed=5, rot=14), kind="lake", name="Nísinen",
      sources=[UTN, UTM], valid=SA, notes="The long thin fragrant lake on the Nunduinë's lower course above Eldalondë (UT)."),
]

# -------------------------------------------------------------------- cover
def cover(fid, geom, biome, name, sources, valid=SA, **kw):
    return F(f"cover/{fid}", geom, kind="cover", biome=biome, name=name, sources=sources, valid=valid, **kw)


cover_f = [
    # Open country under everything: the climate model would make the whole wet western isle one wood.
    cover("numenor-open", poly([(x * 1.02, y * 1.02) for x, y in NUMENOR]), "grassland", None, [UTN],
          notes="Pasture, downs and farmland between the named woods (UT names the woods; the rest was tilled or grazed)."),
    cover("mittalmar-pastures", poly(MITTALMAR), "grassland", "Pastures of Mittalmar", [UTN],
          notes="Grassland and pasture, few trees (UT)."),
    cover("arandor-fields", blob(62, -4, 46, 28, seed=21), "farmland", "Arandor", [UTN],
          notes="The Kingsland about Armenelos and Rómenna."),
    cover("forostar-heath", poly([(-100, 108), (-110, 140), (-62, 170), (-40, 240), (-10, 292), (25, 292), (52, 245),
                                  (68, 190), (95, 125), (60, 100), (-40, 96)]), "heath", "Forostar", [UTN],
          notes="Rocks, cliffs and high moors (UT)."),
    cover("forostar-firs-west", blob(-48, 150, 18, 30, seed=22, rot=-15), "conifer-forest", None, [UTN],
          notes="Woods of fir and larch (UT)."),
    cover("forostar-firs-east", blob(58, 160, 14, 28, seed=23, rot=10), "conifer-forest", None, [UTN]),
    cover("forostar-firs-south", blob(-20, 112, 30, 10, seed=24), "conifer-forest", None, [UTN]),
    cover("andustar-pines", poly([(-112, 114), (-112, 130), (-276, 126), (-270, 119), (-226, 120), (-192, 112),
                                  (-160, 114)]), "conifer-forest", "Fir woods of Andustar", [UTN],
          notes="Andustar's high rocky northern coasts were forested with firs (UT)."),
    cover("andustar-woods", blob(-170, 55, 52, 32, seed=25), "broadleaf-forest", "Woods of Andustar", [UTN],
          notes="Beech and birch on the higher ground, oak and elm below (UT)."),
    cover("nisimaldar", blob(-150, -24, 34, 26, seed=26), "broadleaf-forest", "Nísimaldar", [UTN, UTM],
          character="mallorn", notes="The Fragrant Trees about Eldalondë, gifts of the Eldar; the only place in "
          "Númenor where the mallorn grew (UT)."),
    cover("hyarnustar-vineyards", blob(-118, -150, 62, 28, seed=27, rot=25), "mediterranean", "Vineyards of Hyarnustar",
          [UTN], notes="Great vineyards in the warm, fertile east of Hyarnustar (UT)."),
    cover("hyarnustar-uplands", blob(-240, -180, 40, 40, seed=28), "heath", None, [UTN],
          notes="The mountainous far south-west of Hyarnustar."),
    cover("hyarrostar-woods", poly([(40, -100), (110, -95), (190, -80), (270, -60), (320, -55), (330, -75), (290, -110),
                                    (230, -150), (170, -180), (110, -180), (55, -160)]), "broadleaf-forest",
          "Woods of Hyarrostar", [UTN], notes="Great tree plantations for the shipwrights; the laurinquë grew there (UT)."),
    cover("nindamos-marshes", blob(3, -146, 15, 9, seed=29), "wetland", None, [UTN],
          notes="Wide marshes and reed flats at the Siril's mouth (UT)."),
    cover("orrostar-fields", blob(205, 45, 85, 35, seed=30), "farmland", "Cornlands of Orrostar", [UTN],
          notes="Inland Orrostar grew much of the island's grain (UT)."),
]

# ------------------------------------------------------------------- places
def place(slug, x, y, ptype, name, tg, sources, valid=REALM, dates="inferred", me=False, **kw):
    names = name if isinstance(name, list) else [{"name": name}]
    geom = {"type": "Point", "coordinates": ll_me(x, y)} if me else pt(x, y)
    return F(f"place/{slug}", geom, dates=dates, type=ptype, names=names,
             links={"tolkien_gateway": tg} if tg else None, sources=sources, valid=valid, **kw)


places = [
    place("numenor", 20, 40, "realm", [{"name": "Númenor"}, {"name": "Westernesse"}, {"name": "Elenna", "lang": "Quenya"}],
          "Númenor", [UTN, AK, AB], featured=True, notes="The realm of the Dúnedain on the isle of Elenna."),
    place("meneltarma", 0, 0, "peak", [{"name": "Meneltarma"}, {"name": "the Pillar of Heaven", "lang": None}],
          "Meneltarma", [UTN, NM, AK], valid=SA, featured=True, culture="numenor",
          notes="The Holy Mountain at the island's centre; the Hallow of Eru on its summit, the kings' spiral road up "
          "it from the south, the tombs of Noirinan at its southern foot (UT, Akallabêth)."),
    place("noirinan", 0, -2.8, "landmark", "Noirinan", "Noirinan", [UTN, UTM], culture="numenor",
          notes="The Valley of the Tombs between the mountain's south-west and south-east roots; the Siril's spring."),
    place("armenelos", 34, -3, "city", "Armenelos", "Armenelos", [UTN, AK, UTW], featured=True, culture="numenor",
          notes="The City of the Kings, on a hill in Arandor close to the Meneltarma (Akallabêth): the King's House, "
          "Elros's tower with its eagles' eyrie, and the White Tree Nimloth in the King's court."),
    place("romenna", 84, -20, "haven", "Rómenna", "Rómenna", [UTN, UTW, UTM, AK], featured=True, culture="numenor",
          notes="The chief port, about 50 miles east of Armenelos on the south side of its firth [M]; shipyards, "
          "Vëantur's quay, Aldarion's sea-walls (UT)."),
    place("calmindon", 172, -27, "fortress", "Calmindon", "Calmindon", [UTW], V("SA 800", "SA 3319"), culture="numenor",
          notes="Aldarion's light-tower on Tol Uinen in the Bay of Rómenna (UT)."),
    place("andunie", -186, 101, "haven", "Andúnië", "Andúnië", [UTN, AK, UTM], featured=True, culture="numenor",
          notes="Beneath the cliffs at the eastern end of its bay, part of the town on the shore and many houses on the "
          "steep slopes behind (UT); the Elves of Eressëa came there."),
    place("almaida", -228, 122, "village", "Almaida", "Almaida", ["UT: Introduction"], culture="numenor",
          dates="speculative", notes="Seems to have lain a little further west along the Bay of Andúnië (UT Intro)."),
    place("oromet", -214, 76, "fortress", [{"name": "Oromet"}, {"name": "Tower of Tar-Minastir"}], "Oromet",
          [UTK, AK], V("SA 1731", "SA 3319"), culture="numenor",
          notes="A hill near Andúnië and the western shores; Tar-Minastir's high tower, looking west (UT, Line of Elros). "
          "Minastir reigned from SA 1731."),
    place("eldalonde", -146, -27, "haven", [{"name": "Eldalondë"}, {"name": "the Green Haven"}], "Eldalondë",
          [UTN, UTM], culture="numenor",
          notes="At the Nunduinë's mouth in the middle of the great western bight, among the Fragrant Trees (UT)."),
    place("nindamos", 4, -152, "village", "Nindamos", "Nindamos", [UTN, UTM], culture="numenor",
          notes="The largest fishing village of the south shore, among the marshes at the Siril's mouth (UT)."),
    place("ondosto", -96, 66, "town", "Ondosto", "Ondosto", [UTN, "UT: Index"], culture="numenor",
          notes="In southern Forostar on the road west to Andúnië; perhaps the town of the stone-quarries (UT)."),
    place("sorontil", 30, 257, "peak", "Sorontil", "Sorontil", [UTN, "UT: Index"], valid=SA, culture="numenor",
          notes="The Eagles' mountain by the North Cape, falling sheer into the sea on the east (UT)."),
    place("tower-of-meneldur", 20, 249, "fortress", [{"name": "Tower of Meneldur"}], "Tar-Meneldur", [UTN],
          V("SA 700", "SA 3319"), culture="numenor", dates="speculative",
          notes="Tar-Meneldur, a watcher of the stars, built a tall tower in the far north near Sorontil (UT)."),
    place("emerie", -72, -30, "dwelling", [{"name": "Emerië"}, {"name": "the White House of Erendis"}], "Emerië",
          [UTN, UTW], V("SA 870", "SA 3319"), culture="numenor",
          notes="Sheep country of green rolling hills in the Mittalmar; the White House that Aldarion built for Erendis."),
    place("hyarastorni", 56, -72, "dwelling", "Hyarastorni", "Hyarastorni", [UTW, UTM], culture="numenor",
          notes="Hallatan the Sheep-lord's house, in the Mittalmar toward Hyarrostar."),
    *[place(slug, x, y, "realm", name, name, src, culture=None)
      for slug, x, y, name, src in [("forostar", 2, 200, "Forostar", [UTN, UTM]), ("andustar", -205, 50, "Andustar", [UTN, UTM]),
                                     ("hyarnustar", -190, -150, "Hyarnustar", [UTN, UTM]),
                                     ("hyarrostar", 170, -118, "Hyarrostar", [UTN, UTM]),
                                     ("orrostar", 230, 50, "Orrostar", [UTN, UTM]), ("mittalmar", -40, 52, "Mittalmar", [UTN, UTM]),
                                     ("arandor", 62, 20, "Arandor", [UTN, UTM])]],
    # Middle-earth: Aldarion's haven at the Gwathló's mouth (miles from Hobbiton)
    place("vinyalonde", 97, -325, "haven", [{"name": "Vinyalondë", "valid": V("SA 775", "SA 2349")},
                                             {"name": "Lond Daer", "valid": V("SA 2350", None)}],
          "Vinyalondë", [UTW, UTL], V("SA 775", "SA 3441"), culture="numenor", me=True,
          notes="Founded by Aldarion and the Venturers at the mouth of the Gwathló, between great forests (UT); "
          "wrecked by storm and raiders, rebuilt, later Lond Daer Enedh (UT). The ruins of the Third Age are not drawn."),
]

# ------------------------------------------------------------------- routes
routes = [
    F("routes/kingsway-numenor", line([(84, -20), (60, -10), (34, -3), (14, 6), (-14, 20), (-40, 34), (-70, 52),
                                      (-96, 66), (-130, 80), (-160, 92), (-186, 101)]),
      kind="road", name="the King's Road", valid=REALM, sources=[UTN],
      notes="The great road of Númenor: Rómenna, Armenelos, past the Meneltarma, Ondosto in southern Forostar, "
      "Andúnië (UT). Its course between them is interpretation."),
]


def write(layer, feats, comment):
    path = OUT / layer / "numenor.geojson"
    feats = sorted(feats, key=lambda f: f["properties"]["id"])
    body = ",\n".join(json.dumps(f, ensure_ascii=False, separators=(",", ":")) for f in feats)
    path.write_text('{"type":"FeatureCollection","comment":' + json.dumps(comment, ensure_ascii=False)
                    + ',"features":[\n' + body + "\n]}\n", encoding="utf-8")
    print(f"  {path.relative_to(ROOT)}: {len(feats)}")


def drop_from_sketch(layer, ids):
    """Remove features now written to numenor.geojson from v0-sketch.geojson; return their old properties."""
    path = OUT / layer / "v0-sketch.geojson"
    text = path.read_text(encoding="utf-8").replace("\r\n", "\n")
    head, _, rest = text.partition('"features":[\n')
    lines = [ln.strip() for ln in rest.rstrip().removesuffix("]}").rstrip().split(",\n")]
    old, keep = {}, []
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
        print(f"  {path.relative_to(ROOT)}: {len(old)} moved to numenor.geojson")
    return old


# Old v0 Númenor features this pass retires (replaced by better-shaped ones).
RETIRED = {"cover": ["cover/hyarnustar-vineyards"], "relief": ["relief/forostar"]}

if __name__ == "__main__":
    print(f"Númenor: {area_sq_mi(NUMENOR):,.0f} square miles (NoME: some 180,000)")
    layers = {"land": (land, "Second Age land: Númenor (Elenna). Placed from the text (tools/seed_numenor.py), never traced."),
              "relief": (relief, "Second Age relief of Númenor. Heights are interpretation unless the notes cite them."),
              "hydro": (hydro, "Second Age rivers and lakes of Númenor, drawn from source to mouth."),
              "cover": (cover_f, "Second Age woods, fields and moors of Númenor. Smaller polygons win."),
              "places": (places, "Second Age places of Númenor (and Vinyalondë). Descriptions come from the linked Tolkien Gateway page."),
              "routes": (routes, "Second Age roads of Númenor.")}
    for layer, (feats, comment) in layers.items():
        ids = {f["properties"]["id"] for f in feats} | set(RETIRED.get(layer, []))
        old = drop_from_sketch(layer, ids)
        mine = OUT / layer / "numenor.geojson"
        if mine.exists():     # a re-run keeps what was linked since (Wikidata ids)
            for f in json.loads(mine.read_text(encoding="utf-8"))["features"]:
                old.setdefault(f["properties"]["id"], f["properties"])
        for f in feats:
            p, o = f["properties"], old.get(f["properties"]["id"], {})
            if "links" in o:
                p["links"] = {**o["links"], **p.get("links", {})}
            if o.get("featured") and "featured" not in p:
                p["featured"] = True
        write(layer, feats, comment)
