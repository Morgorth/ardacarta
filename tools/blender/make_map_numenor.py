"""Ardacarta map-scale models of the Second Age: Númenor's mountain, cities, havens, towers and houses, and Aldarion's
haven of Vinyalondë in Middle-earth.

Run headless:
  "C:\\Program Files\\Blender Foundation\\Blender 5.3\\blender.exe" -b --factory-startup \\
      -P tools/blender/make_map_numenor.py -- --out client/src/assets/models/map/numenor --preview <dir> [--only id,id]

Same conventions and helpers as make_map_free.py: real metres, +Y up, origin at the ground centre, the front (gate,
sea, low ground) facing +Z, a base reaching below y=0 so pieces sit on slopes, one mesh per file, at most 4 materials.
The pieces themselves are in numenor_pieces.py.

Every design is original and drawn from the text only (cited in the catalog notes); nothing is copied from maps,
films, games or paintings.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_map_free as F  # noqa: E402
import numenor_pieces as N  # noqa: E402
import meneltarma as MT  # noqa: E402  (the Pillar of Heaven)
import numenor_towns as NT  # noqa: E402
import tall_towers as TT  # noqa: E402
import wayside as WS  # noqa: E402

UTN = "UT 'A Description of Númenor'"
UTW = "UT 'Aldarion and Erendis'"
CATALOG = [
    ("meneltarma", MT.meneltarma, "numenor", "landmark", "place/meneltarma",
     f"{UTN}; NoME XIII; Akallabêth: the Meneltarma, the Pillar of Heaven, 3,000 ft above the plain at the island's "
     "centre; gentle grassy roots (the Tarmasundar) toward the five regions, steep near the top, the summit a broad, "
     "sunken, unbuilt Hallow of Eru; the kings' spiral road from the south to the north lip; the tombs of the kings in "
     "Noirinan between the south-west and south-east roots, and the Siril's spring. Landform piece, drawn at the "
     "terrain's 9x relief. Original design."),
    ("armenelos", NT.armenelos, "numenor", "city", "place/armenelos",
     f"v2. Akallabêth; {UTN}; {UTW}: Armenelos the Golden, the City of the Kings, the greatest city of Númenor, on its "
     "hill in Arandor near the Meneltarma: four ring walls with many towers and great gates to the four quarters; "
     "terraces of streets of white houses of many storeys under slate and gold, domed halls, gardens; on the crown the "
     "King's House under golden roofs and a great dome, Elros's tower with the eagles' eyrie at its top, and the White "
     "Tree Nimloth in the King's court. Original design."),
    ("armenelos-temple", NT.armenelos_temple, "numenor", "city", None,
     "Akallabêth: Armenelos after SA 3262: Nimloth burnt, and on the hill in the midst of the city Sauron's temple, "
     "round, 500 feet across and high, its silver dome blackened by smoke; the eagles gone from Elros's tower. "
     "Original design."),
    ("romenna", NT.romenna, "numenor", "haven", "place/romenna",
     f"v2. {UTW}; {UTN}; Akallabêth: Rómenna, the chief haven, at the head of its firth on the east coast: two great "
     "walled and towered sea-walls, their heads round bastions with tall light-towers either side of the sea-gate and a "
     "boom of chains; quays and store-houses, the shipyards with hulls on the stocks, the Venturers' fleet; Vëantur's "
     "house with its own quay; a town of streets climbing the slope, its halls and a high tower. Original design."),
    ("andunie", NT.andunie, "numenor", "haven", "place/andunie",
     f"{UTN}; Akallabêth: Andúnië, beneath the cliffs at the eastern end of its bay, part of the town on the shore and "
     "many houses on the steep slopes behind; the house of the Lords of Andúnië above; a white ship of the Elves of "
     "Eressëa in the harbour. Original design."),
    ("eldalonde", NT.eldalonde, "numenor", "haven", "place/eldalonde",
     f"{UTN}: Eldalondë the Green Haven at the Nunduinë's mouth, among the Fragrant Trees of Nísimaldar, the only "
     "place in Númenor where the golden mallorn grew; the Elves' white ships. Original design."),
    ("calmindon", TT.calmindon, "numenor", "fortress", "place/calmindon",
     f"{UTW}: Calmindon, the Light-tower Aldarion raised on Tol Uinen in the Bay of Rómenna: the "
     "isle's rocky crown, a banded white tower with a glowing lantern, the keeper's house, a stair down to the shore "
     "(the map sails the ships about it). Original design."),
    ("nindamos", NT.nindamos, "numenor", "village", "place/nindamos",
     f"{UTN}: Nindamos, the largest fishing village of the south shore, among the marshes and reed flats at the slow "
     "Siril's mouth. Original design."),
    ("ondosto", NT.ondosto, "numenor", "town", "place/ondosto",
     f"{UTN}; UT Index: Ondosto in southern Forostar on the road to Andúnië, perhaps the town of the stone-quarries: a "
     "grey walled town about its square; a quarry cut in stepped benches into a stony shoulder, a cart ramp, a timber "
     "derrick, cut blocks by the road. Original design."),
    ("oromet", TT.oromet, "numenor", "fortress", "place/oromet",
     "UT 'The Line of Elros'; Akallabêth: the hill of Oromet near Andúnië, where Tar-Minastir built a high tower to "
     "gaze west (and Tar-Palantir climbed it): a winding path, a walled court, a banded tower with a westward balcony. "
     "Original design."),
    ("tower-of-meneldur", TT.tower_of_meneldur, "numenor", "fortress", "place/tower-of-meneldur",
     f"{UTN}: Tar-Meneldur's tall tower for watching the stars, in the rocky north of the Forostar near Sorontil. "
     "Original design."),
    ("emerie", WS.emerie, "numenor", "dwelling", "place/emerie",
     f"{UTW}; {UTN}: the White House of Erendis in Emerië, sheep country of green rolling hills; garden, orchard, "
     "sheepfold and flocks. Original design."),
    ("hyarastorni", WS.hyarastorni, "numenor", "dwelling", "place/hyarastorni",
     f"{UTW}: Hyarastorni, the house of Hallatan the Sheep-lord: a manor of hall and wings about a "
     "walled court, a dovecote, a pond, barns along the lane, round dry-stone folds with shepherds' huts, flocks and "
     "hedgerows on the downs. Original design."),
    ("vinyalonde", NT.vinyalonde, "numenor", "haven", "place/vinyalonde",
     f"{UTW}; UT 'The History of Galadriel and Celeborn', Appendix D: Vinyalondë, Aldarion's haven at the Gwathló's "
     "mouth for timber: a stone quay with ships at its jetties, slipways with hulls on the stocks, the wood-stores in "
     "stacks, a fort with corner towers and a keep, a street of houses, a palisade and ditch round the landward side "
     "against the hostile men of the coasts, stumps of the felled forest. Original design."),
    ("ost-in-edhil", NT.ost_in_edhil, "elf", "city", "place/ost-in-edhil",
     "Silm 'Of the Rings of Power'; UT 'Concerning Galadriel and Celeborn'; FR II-3, II-4: Ost-in-Edhil, the city of "
     "the Elven-smiths of Eregion, near the Sirannon below the West-gate of Moria, joined to it by a highroad; the House "
     "of the Mírdain where the Rings of Power were forged; the holly of Hollin. Original design."),
    ("town-numenor", NT.town_numenor, "numenor", "town", None,
     f"{UTN}: a town of the Númenóreans: white houses with slate roofs in rows along its streets, a square with the "
     "hall and a tall tower, a low wall with round towers and two gates, tilled strips outside. Kit piece. Original "
     "design."),
    ("village-numenor", NT.village_numenor, "numenor", "village", None,
     f"{UTN}: a village of the Númenóreans: white houses along a winding lane, a green with a great tree and a "
     "well, a hall with a little tower, orchards in blossom, tilled strips banked with hedges. Kit piece. Original "
     "design."),
]


if __name__ == "__main__":
    F.CATALOG = CATALOG
    F.main()
