"""Ardacarta map-scale models of the First Age's free peoples: the Noldor's fortresses and towers, the hidden
cities of the Elves and their landmarks in Beleriand.

Run headless:
  "C:\\Program Files\\Blender Foundation\\Blender 5.3\\blender.exe" -b --factory-startup \\
      -P tools/blender/make_map_beleriand.py -- --out client/src/assets/models/map/beleriand --preview <dir> [--only id,id]

Same conventions and helpers as make_map_free.py (whose elven kit it reuses): real metres, +Y up, origin at the
ground centre, the front or gate facing +Z, a base reaching below y=0 so pieces sit on slopes, one mesh per file,
at most 4 materials. The large hero pieces live in modules of their own (beleriand_*.py) and are listed here.

Every design is original and drawn from the text only (cited in the catalog notes); nothing is copied from maps,
films, games or paintings.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_map_free as F  # noqa: E402
import beleriand_towns as BT  # noqa: E402
from make_map_free import (B, Elf, Frame, GRASSP, LIFT, PAINT, ROCK, ROCKP, TURF, WHITE, circle, cyl, elf_hall,  # noqa: E402
                           elf_house, elf_tower, faded, fbm, field, frustum, mul, obox, path_wall, revolve, smooth,
                           tree)

# The Noldor's palette in Beleriand: pale stone, roofs of blue-grey slate (kept no bluer than green: see Elf),
# gold finials.
NOLDOR = dict(wall_col=(0.9, 0.89, 0.86), roof_col=(0.2, 0.25, 0.25), terrace_col=(0.74, 0.73, 0.7))
BEECH = [(0.52, 0.64, 0.28), (0.5, 0.66, 0.3), (0.46, 0.58, 0.26), (0.55, 0.68, 0.32)]
PINES = [(0.22, 0.36, 0.22), (0.2, 0.32, 0.2), (0.25, 0.4, 0.24)]


# ============================================================ kits
def tower_elven():
    """tall_towers.py builds the common elven watch-tower (Silm ch. 14)."""
    import tall_towers
    return tall_towers.tower_elven()


# ============================================================ heroes (modules of their own where large)
def _opt(mod, name):
    try:
        return getattr(__import__(mod), name)
    except (ImportError, AttributeError):
        return None


CATALOG = [
    ("fort-elven", BT.fort_elven, "elf", "fortress", None,
     "Silm ch. 13 'Of the Return of the Noldor', ch. 14 'Of Beleriand and its Realms': the march-fortresses of the "
     "Noldor about Angband (Himring, Barad Eithel). Kit piece: keep, spired tower, curtain wall with round towers, "
     "gatehouse, on a bare knoll. Original design."),
    ("tower-elven", tower_elven, "elf", "tower", None,
     "Silm ch. 14: Barad Nimras, the white tower Finrod raised on the cape west of Eglarest to watch the sea. Kit "
     "piece: one tall white tower on a rocky knoll with a small walled court. Original design."),
]
for _mid, _mod, _fn, _kind, _hero, _note in [
    ("tol-sirion", "beleriand_towns", "tol_sirion", "fortress", "place/tol-sirion",
     "Silm ch. 14, ch. 15, ch. 18: Minas Tirith, the tower Finrod built on Tol Sirion, the isle in the river in the "
     "Pass of Sirion, to watch the north. Original design."),
    ("hirilorn", "beleriand_isles", "hirilorn", "landmark", "place/hirilorn",
     "Silm ch. 19 'Of Beren and Lúthien': Hírilorn, the greatest of the beeches of Neldoreth, three-trunked, with a "
     "house of wood high in its boughs. Original design."),
    ("menegroth", "beleriand_caves", "menegroth", "city", "place/menegroth",
     "Silm ch. 10 'Of the Sindar', ch. 19: Menegroth, the Thousand Caves, delved in a rocky hill on the Esgalduin; its "
     "only way in a stone bridge over the river to the great gates. Original design."),
    ("nargothrond", "beleriand_caves", "nargothrond", "city", "place/nargothrond",
     "Silm ch. 13, ch. 21: Nargothrond, the halls Finrod delved in the steep eastern face of Taur-en-Faroth above "
     "the Narog, its great doors over the river. Original design."),
    ("himring", "beleriand_towns", "himring", "fortress", "place/himring",
     "Silm ch. 14: Himring, the Ever-cold, Maedhros's hill-fortress, 'its top wide and flat, and bare'. A walled "
     "flat-topped hill, square towers on the rim, a keep and tall tower, the gate up a ramp to the south. Original design."),
    ("barad-eithel", "beleriand_towns", "barad_eithel", "fortress", "place/barad-eithel",
     "Silm ch. 13, 14, 20: Barad Eithel, the Tower of the Well, Fingolfin's fortress at Eithel Sirion on the eastern "
     "side of Ered Wethrin: the fortress on a shelf of the mountainside, the tower over the cliff, the spring falling "
     "from the rock below and the young Sirion running out. Original design."),
    ("barad-nimras", "tall_towers", "barad_nimras", "tower", "place/barad-nimras",
     "Silm ch. 14: the great tower of Barad Nimras that Finrod raised upon the cape west of Eglarest, to watch the sea. "
     "A white tower with a lantern room at the end of a rocky cape, a little walled court. Original design."),
    ("vinyamar", "beleriand_towns", "vinyamar", "city", "place/vinyamar",
     "UT 'Of Tuor and his Coming to Gondolin'; Silm ch. 13, 15: Vinyamar, Turgon's house under Mount Taras in Nevrast, "
     "by the sea, standing empty after he went to Gondolin. A terrace on the mountain's slope, a great hall with a "
     "pillared porch, towers and lesser halls, a stair toward the shore; no banners. Original design."),
    ("eglarest", "beleriand_towns", "eglarest", "haven", "place/eglarest",
     "Silm ch. 10, 14: Eglarest, haven of Círdan and the Falathrim, a walled haven on the coast of the Falas. A harbour "
     "between two curving moles with towers at their heads, a quay, swan ships, the walled town with Círdan's hall. "
     "Original design."),
    ("brithombar", "beleriand_towns", "brithombar", "haven", "place/brithombar",
     "Silm ch. 10, 14: Brithombar, the northern haven of the Falas at the mouth of the Brithon, walled. As Eglarest, "
     "with the river running out through the town under a bridge. Original design."),
    ("belegost", "beleriand_towns", "belegost", "delving", "place/belegost",
     "Silm ch. 10: Belegost (Gabilgathol), mansion of the Dwarves in the eastern side of the Ered Luin. A carved face "
     "on the mountainside, a great square gate between colossal pillars, a broad stair, stone houses and forges, the "
     "road east into Beleriand. Original design."),
    ("nogrod", "beleriand_towns", "nogrod", "delving", "place/nogrod",
     "Silm ch. 10, 22: Nogrod (Tumunzahar), the other mansion of the Dwarves in the Ered Luin. A carved face with its "
     "gate high on the mountainside, reached by a ramp along the face and a bridge over a ravine; stone houses and "
     "forges below. Original design."),
    ("bar-en-danwedh", "beleriand_realms", "bar_en_danwedh", "delving", "place/bar-en-danwedh",
     "Silm ch. 21: Amon Rûdh, the Bald Hill, its crown of stones covered in the red seregon; near the top the hidden "
     "door of Mîm's halls, Bar-en-Danwedh. Original design."),
    ("house-of-hador", "beleriand_towns", "house_of_hador", "village", "place/house-of-hador",
     "Silm ch. 17, 18; UT 'Narn i Hîn Húrin': Dor-lómin, the land of Hador's house: a long timber hall with a carved "
     "gable, lesser halls and barns within a palisade, fields and oaks about. Original design."),
    ("haladin", "beleriand_towns", "haladin", "village", "place/haladin",
     "Silm ch. 17: the Haladin, the people of Haleth, in the forest of Brethil: a stockade in an oak-wood clearing, "
     "round thatched houses and a moot-hall. Original design."),
    ("ladros", "beleriand_towns", "ladros", "village", "place/ladros",
     "Silm ch. 17: Ladros in the north-east of Dorthonion, granted to Bëor's house: a hill-village of timber houses on "
     "a pine-clad slope, the hall above, fields below. Original design."),
    ("eithel-ivrin", "beleriand_realms", "eithel_ivrin", "landmark", "place/eithel-ivrin",
     "Silm ch. 14, 21: the Eithel Ivrin, where the Narog fell from Ered Wethrin into the pool of Ivrin. A ragged "
     "grey cliff in two steps; the young Narog crossing the heights, pooling on the ledge and falling twice into the "
     "map's lake; crags, talus, spray, birches and pines. Original design."),
    ("sarn-athrad", "beleriand_realms", "sarn_athrad", "crossing", "place/sarn-athrad",
     "Silm ch. 14, 22: Sarn Athrad, the Ford of Stones, where the Dwarf-road crossed the Gelion: great squared "
     "stones laid across the river in two rows, the road paved down to the water on both banks, a carved way-stone of "
     "the Dwarves and a cairn at each end. Original design."),
    ("brithiach", "beleriand_realms", "brithiach", "crossing", "place/brithiach",
     "Silm ch. 16, 23; UT: the Brithiach (brith 'gravel'), the ford of Sirion north of Brethil, where Tuor and "
     "Voronwë crossed: the river spread wide over shingle bars, riffles, a worn track down each bank, Brethil's oaks "
     "close on the south bank. Original design."),
    ("falls-of-sirion", "beleriand_realms", "falls_of_sirion", "landmark", "place/falls-of-sirion",
     "Silm ch. 14: the Falls of Sirion, where the river fell over a ragged rock step in three sheets and went under the earth for three "
     "leagues. Original design."),
    ("gates-of-sirion", "beleriand_realms", "gates_of_sirion", "landmark", "place/gates-of-sirion",
     "Silm ch. 14: the Gates of Sirion, where the river came forth again from the hills: a dark mouth under a "
     "brow of rock at a craggy hill's foot, two crags like gate-posts, the river issuing in white rapids. Original design."),
    ("haudh-en-arwen", "beleriand_realms", "haudh_en_arwen", "landmark", "place/haudh-en-arwen",
     "Silm ch. 17: Haudh-en-Arwen, the Ladybarrow, Haleth's green mound in Brethil, ringed with standing stones. "
     "Original design."),
    ("amon-ethir", "beleriand_realms", "amon_ethir", "landmark", "place/amon-ethir",
     "Silm ch. 21: Amon Ethir, the Hill of Spies Finrod raised a league east of Nargothrond's doors: a terraced built "
     "hill, a stair, a walled crown with a watch-post. Original design."),
    ("leaguer-angband", "beleriand_realms", "leaguer_centre", "camp",
     ["area/leaguer-angband", "area/leaguer-fingolfin", "area/leaguer-dorthonion"],
     "Silm ch. 13, 14: the leaguer the Noldor set about Angband for four hundred years after the Dagor Aglareb, 'and "
     "their horsemen rode upon Ard-galen'. One camp of the host, set three times on the plain facing Thangorodrim: "
     "rampart, ditch and palisade, a gate and watch-towers, rows of tents, the captain's pavilion and the banners of "
     "Fingolfin's house, horse lines. Original design."),
    ("gondolin", "beleriand_towns", "gondolin", "city", "place/gondolin",
     "Silm ch. 15 'Of the Noldor in Beleriand', ch. 23 'Of Tuor and the Fall of Gondolin'; UT 'Of Tuor and his Coming "
     "to Gondolin': Gondolin, the hidden city on the hill of Amon Gwareth in the plain of Tumladen. Original design."),
]:
    _f = _opt(_mod, _fn)
    if _f:
        CATALOG.append((_mid, _f, "elf", _kind, _hero, _note))
CATALOG.append(("thangorodrim", F._late("thangorodrim", "thangorodrim"), "dark", "volcano", "place/thangorodrim",
                "Silm ch. 13 'Of the Return of the Noldor', ch. 14, 18, 20: Thangorodrim, the three thunderous towers of ash and slag that "
                "Morgoth piled above the gates of Angband, smoke going up from their tops, rivers of flame down their sides; at the "
                "middle one's foot the great gates, before them slag-hills, forges, a wall and the road over Ard-galen. A landform piece. "
                "Original design."))


if __name__ == "__main__":
    F.CATALOG = CATALOG
    F.main()
