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
from make_map_free import (B, Elf, Frame, GRASSP, LIFT, PAINT, ROCK, ROCKP, TURF, WHITE, circle, cyl, elf_hall,  # noqa: E402
                           elf_house, elf_tower, faded, fbm, field, frustum, mul, obox, path_wall, revolve, smooth,
                           tree)

# The Noldor's palette in Beleriand: pale stone, roofs of blue-grey slate (kept no bluer than green: see Elf),
# gold finials.
NOLDOR = dict(wall_col=(0.9, 0.89, 0.86), roof_col=(0.2, 0.25, 0.25), terrace_col=(0.74, 0.73, 0.7))
BEECH = [(0.52, 0.64, 0.28), (0.5, 0.66, 0.3), (0.46, 0.58, 0.26), (0.55, 0.68, 0.32)]
PINES = [(0.22, 0.36, 0.22), (0.2, 0.32, 0.2), (0.25, 0.4, 0.24)]


def knoll_paint(rock=(0.6, 0.58, 0.54), grass=(0.72, 0.82, 0.56), steep=0.74):
    def paint(x, z, y, n):
        v = 0.9 + 0.14 * fbm(x, z, 30, 3, 4.0)
        if n.y < steep:
            return PAINT, mul(rock, (0.6 + 0.4 * n.y) * v)
        return GRASSP, mul(grass, v)
    return paint


def curtain(b, pts, y_fn, h, K, towers=True, r_t=5.0, h_t=None, spire=False):
    """A closed curtain wall along pts (walk-way merlons), with a round tower at each corner."""
    path_wall(b, pts, y_fn, h, 3.2, WHITE, K.wall_col, closed=True, merlon=1.3)
    if towers:
        for (x, z) in pts:
            y = y_fn(x, z)
            if spire:
                elf_tower(b, x, z, y, r_t, h_t or h * 2.2, K, n=8, balcony=False, base=-8)
            else:
                cyl(b, x, z, r_t, y - 8, y + (h_t or h * 1.6), 10, WHITE, K.wall_col, top=False)
                F.cone(b, x, z, r_t * 1.25, y + (h_t or h * 1.6), y + (h_t or h * 1.6) + r_t * 2.4, 10, PAINT, K.roof_col)


# ============================================================ kits
def fort_elven():
    """A march-fortress of the Noldor (Silm ch. 13-14: Himring, Barad Eithel, the fortresses of the leaguer of
    Angband): a pale keep with a tall spired tower on a bare, flattened knoll, ringed by a curtain wall with round
    towers, a gatehouse to the front, a hall and stables inside, banners. Original design."""
    b = B(9101)
    rng = b.rng
    K = Elf(**NOLDOR)
    E = 170.0

    def raw(x, z):
        r = math.hypot(x / 1.1, z)
        return 2 + 30 * (1 - smooth(70, 150, r)) ** 1.3 + 3 * fbm(x, z, 40, 3, 1.0)
    ground = faded(raw, -E, E, -E, E, 30)
    field(b, -E, E, -E, E, 40, 40, ground, knoll_paint(), jitter=0.2)

    def top(x, z):
        return ground(x, z) + LIFT
    ring = [(-78, -62), (0, -84), (78, -62), (92, 6), (58, 70), (-58, 70), (-92, 6)]
    curtain(b, ring, top, 9, K, r_t=6.5, h_t=16)
    # the gatehouse: two towers either side of the gate in the front wall
    gy = top(0, 70)
    for s in (-1, 1):
        cyl(b, s * 12, 72, 7.5, gy - 8, gy + 22, 10, WHITE, K.wall_col, top=False)
        F.cone(b, s * 12, 72, 9, gy + 22, gy + 38, 10, PAINT, K.roof_col)
    obox(b, Frame(0, gy, 72, 0), -6, 6, 0, 8, -2, 4.5, PAINT, (0.12, 0.1, 0.09))           # the gate's dark opening
    # the keep: a square donjon and a tall spire tower behind it
    ky = top(0, -20)
    obox(b, Frame(0, ky - 8, -20, 0), -22, 22, 0, 30, -16, 16, WHITE, K.wall_col)
    F.hip(b, Frame(0, ky + 22, -20, 0), 44, 32, 0, 26, PAINT, K.roof_col, over=1.0)
    elf_tower(b, 0, -44, top(0, -44), 8, 62, K, n=10, spire=30)
    elf_hall(b, Frame(-44, top(-44, 18), 18, 0.25), 18, 30, 11, K, rise=14)
    elf_house(b, Frame(44, top(44, 22), 22, -0.2), 14, 22, 8, K, turret=1)
    # banners on the gate towers and the keep (the Noldor's blue and silver)
    for (x, z, y) in ((-12, 72, gy + 38), (12, 72, gy + 38), (0, -20, ky + 36)):
        obox(b, Frame(x, y, z, 0), -0.4, 0.4, 0, 12, -0.4, 0.4, WHITE, (0.4, 0.38, 0.34))
        obox(b, Frame(x + 3.6, y + 7.5, z, 0), -3.2, 3.2, 0, 4.2, -0.2, 0.2, PAINT, (0.16, 0.24, 0.5))
    # a few pines on the knoll's skirts; the top is bare (Himring 'treeless', Silm ch. 14)
    for _ in range(26):
        a, r = rng.uniform(0, math.tau), rng.uniform(125, 165)
        x, z = r * math.cos(a), r * math.sin(a)
        if abs(x) < 30 and z > 60:
            continue
        tree(b, x, top(x, z) - LIFT, z, rng.uniform(16, 22), rng.uniform(4, 6), rng.choice(PINES), kind="tall")
    return b, (340, 340), 110


def tower_elven():
    """A white watch-tower of the Noldor or the Falathrim (Silm ch. 14: Barad Nimras, the white tower raised to
    watch the sea): one tall slender tower on a rocky knoll, a little walled court with a house at its foot.
    Original design."""
    b = B(9102)
    rng = b.rng
    K = Elf(**NOLDOR)
    E = 110.0

    def raw(x, z):
        r = math.hypot(x, z / 1.2)
        return 2 + 22 * (1 - smooth(30, 95, r)) ** 1.2 + 4 * fbm(x, z, 25, 3, 2.0)
    ground = faded(raw, -E, E, -E, E, 24)
    field(b, -E, E, -E, E, 34, 34, ground, knoll_paint(steep=0.8), jitter=0.2)

    def top(x, z):
        return ground(x, z) + LIFT
    ring = [(-34, -30), (30, -34), (40, 18), (0, 44), (-40, 18)]
    curtain(b, ring, top, 5, K, r_t=3.6, h_t=9)
    y = top(0, -6)
    cyl(b, 0, -6, 11, y - 6, y + 5, 12, WHITE, mul(K.wall_col, 0.94))                       # a stepped foot
    elf_tower(b, 0, -6, y + 5, 7.0, 92, K, n=12, spire=34)
    elf_house(b, Frame(-14, top(-14, 24), 24, 0.3), 12, 18, 7, K, turret=-1)
    for _ in range(10):
        a, r = rng.uniform(0, math.tau), rng.uniform(70, 100)
        x, z = r * math.cos(a), r * math.sin(a)
        tree(b, x, top(x, z) - LIFT, z, rng.uniform(12, 16), rng.uniform(4, 6), rng.choice(F.GREENS))
    return b, (220, 220), 150


# ============================================================ heroes (modules of their own where large)
def _opt(mod, name):
    try:
        return getattr(__import__(mod), name)
    except (ImportError, AttributeError):
        return None


CATALOG = [
    ("fort-elven", fort_elven, "elf", "fortress", None,
     "Silm ch. 13 'Of the Return of the Noldor', ch. 14 'Of Beleriand and its Realms': the march-fortresses of the "
     "Noldor about Angband (Himring, Barad Eithel). Kit piece: keep, spired tower, curtain wall with round towers, "
     "gatehouse, on a bare knoll. Original design."),
    ("tower-elven", tower_elven, "elf", "tower", None,
     "Silm ch. 14: Barad Nimras, the white tower Finrod raised on the cape west of Eglarest to watch the sea. Kit "
     "piece: one tall white tower on a rocky knoll with a small walled court. Original design."),
]
for _mid, _mod, _fn, _kind, _hero, _note in [
    ("tol-sirion", "beleriand_isles", "tol_sirion", "fortress", "place/tol-sirion",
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
    ("himring", "beleriand_realms", "himring", "fortress", "place/himring",
     "Silm ch. 14: Himring, the Ever-cold, Maedhros's hill-fortress, 'its top wide and flat, and bare'. A walled "
     "flat-topped hill, square towers on the rim, a keep and tall tower, the gate up a ramp to the south. Original design."),
    ("barad-eithel", "beleriand_realms", "barad_eithel", "fortress", "place/barad-eithel",
     "Silm ch. 13, 14, 20: Barad Eithel, the Tower of the Well, Fingolfin's fortress at Eithel Sirion on the eastern "
     "side of Ered Wethrin: the fortress on a shelf of the mountainside, the tower over the cliff, the spring falling "
     "from the rock below and the young Sirion running out. Original design."),
    ("barad-nimras", "beleriand_realms", "barad_nimras", "tower", "place/barad-nimras",
     "Silm ch. 14: the great tower of Barad Nimras that Finrod raised upon the cape west of Eglarest, to watch the sea. "
     "A white tower with a lantern room at the end of a rocky cape, a little walled court. Original design."),
    ("vinyamar", "beleriand_realms", "vinyamar", "city", "place/vinyamar",
     "UT 'Of Tuor and his Coming to Gondolin'; Silm ch. 13, 15: Vinyamar, Turgon's house under Mount Taras in Nevrast, "
     "by the sea, standing empty after he went to Gondolin. A terrace on the mountain's slope, a great hall with a "
     "pillared porch, towers and lesser halls, a stair toward the shore; no banners. Original design."),
    ("eglarest", "beleriand_realms", "eglarest", "haven", "place/eglarest",
     "Silm ch. 10, 14: Eglarest, haven of Círdan and the Falathrim, a walled haven on the coast of the Falas. A harbour "
     "between two curving moles with towers at their heads, a quay, swan ships, the walled town with Círdan's hall. "
     "Original design."),
    ("brithombar", "beleriand_realms", "brithombar", "haven", "place/brithombar",
     "Silm ch. 10, 14: Brithombar, the northern haven of the Falas at the mouth of the Brithon, walled. As Eglarest, "
     "with the river running out through the town under a bridge. Original design."),
    ("belegost", "beleriand_realms", "belegost", "delving", "place/belegost",
     "Silm ch. 10: Belegost (Gabilgathol), mansion of the Dwarves in the eastern side of the Ered Luin. A carved face "
     "on the mountainside, a great square gate between colossal pillars, a broad stair, stone houses and forges, the "
     "road east into Beleriand. Original design."),
    ("nogrod", "beleriand_realms", "nogrod", "delving", "place/nogrod",
     "Silm ch. 10, 22: Nogrod (Tumunzahar), the other mansion of the Dwarves in the Ered Luin. A carved face with its "
     "gate high on the mountainside, reached by a ramp along the face and a bridge over a ravine; stone houses and "
     "forges below. Original design."),
    ("bar-en-danwedh", "beleriand_realms", "bar_en_danwedh", "delving", "place/bar-en-danwedh",
     "Silm ch. 21: Amon Rûdh, the Bald Hill, its crown of stones covered in the red seregon; near the top the hidden "
     "door of Mîm's halls, Bar-en-Danwedh. Original design."),
    ("house-of-hador", "beleriand_realms", "house_of_hador", "village", "place/house-of-hador",
     "Silm ch. 17, 18; UT 'Narn i Hîn Húrin': Dor-lómin, the land of Hador's house: a long timber hall with a carved "
     "gable, lesser halls and barns within a palisade, fields and oaks about. Original design."),
    ("haladin", "beleriand_realms", "haladin", "village", "place/haladin",
     "Silm ch. 17: the Haladin, the people of Haleth, in the forest of Brethil: a stockade in an oak-wood clearing, "
     "round thatched houses and a moot-hall. Original design."),
    ("ladros", "beleriand_realms", "ladros", "village", "place/ladros",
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
    ("gondolin", "beleriand_gondolin", "gondolin", "city", "place/gondolin",
     "Silm ch. 15 'Of the Noldor in Beleriand', ch. 23 'Of Tuor and the Fall of Gondolin'; UT 'Of Tuor and his Coming "
     "to Gondolin': Gondolin, the hidden city on the hill of Amon Gwareth in the plain of Tumladen. Original design."),
]:
    _f = _opt(_mod, _fn)
    if _f:
        CATALOG.append((_mid, _f, "elf", _kind, _hero, _note))


if __name__ == "__main__":
    F.CATALOG = CATALOG
    F.main()
