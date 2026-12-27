"""Ardacarta map-scale models of the Years of the Trees: Aman, the Blessed Realm. The Two Trees on Ezellohar (alive, and
dead after the Darkening), Valmar of many bells, the Ring of Doom, Ilmarin on Taniquetil, the mansions of Aulë, the isle
of Lórellin, the Halls of Mandos and of Nienna; Tirion upon Túna, Alqualondë the Haven of the Swans, Formenos, the house
of Ingwë, the White Tree of Eressëa, Ungoliant's ravine in Avathar and the rock of the Doom of Mandos in Araman. And
two places of the same years east of the Sea: Cuiviénen, the Water of Awakening, and Utumno in ruin.

Run headless:
  "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b --factory-startup \
      -P tools/blender/make_map_aman.py -- --out client/src/assets/models/map/aman --preview <dir> [--only id,id]

Same conventions and helpers as make_map_free.py: real metres, +Y up, origin at the ground centre, the front (gate,
sea, low ground) facing +Z, a base reaching below y=0 so pieces sit on slopes, one mesh per file, at most 4 materials.
The pieces themselves are in aman_valar.py (the works of the Valar), aman_eldar.py (the Elves' cities, and the
dark and the doom that came to them) and elder_days.py (Cuiviénen and Utumno, in Middle-earth).

Every design is original and drawn from the text only (cited in the catalog notes); nothing is copied from maps,
films, games or paintings.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_map_free as F  # noqa: E402
import aman_eldar as E  # noqa: E402
import aman_valar as V  # noqa: E402
import aman_towns as AT  # noqa: E402  (the cities, on the city kit)
import elder_days as D  # noqa: E402
import almaren as AL  # noqa: E402  (the film's isle of the Lamps)
import tirion_city as TC  # noqa: E402  (Tirion upon Túna: a piece to itself, with a marble of its own)

# (their catalog lines, with the texts they rest on, stand in aman_eldar.py and aman_valar.py; the pieces are aman_towns.py's)
TOWNS = {"tirion": TC.tirion, "alqualonde": AT.alqualonde, "valmar": AT.valmar, "formenos": AT.formenos, "house-of-ingwe": AT.house_of_ingwe,
         "ilmarin": AT.ilmarin, "mansions-of-aule": AT.aule}
CATALOG = [(c[0], TOWNS.get(c[0], c[1]), *c[2:]) for c in (*V.CATALOG, *E.CATALOG, *D.CATALOG, *AL.CATALOG)]

if __name__ == "__main__":
    F.CATALOG = CATALOG
    _materials = F.build_materials
    F.build_materials = lambda s: {**_materials(s), **TC.materials(s)}
    F.main()
