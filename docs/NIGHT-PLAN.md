# Night shift plan (2026-11-29 → 30, ~9 h autonomous)

The owner authorised overnight iteration and downloads. Rules for the night:
- Commit to branch `atlas-aaa` at each milestone (local only, never push).
- Log progress and screenshots to `C:\Users\natha\Documents\ArdaMap\night-log.md`.
- CC0 assets only (ambientCG, Poly Haven); record their source in each catalogue.
- Downloads go into their own folders under `build/downloads/` (gitignored); processing scripts live in `tools/`.

## Change of focus (owner, ~23:00)
The owner wants the **Atlas close-up** (stylised campaign map, 3D miniatures and terrain when zoomed in,
e.g. around Erebor) brought to a good state. The real-scale region mode is not needed: keep it working,
stop investing in it. New top priority:

### F. Atlas close-up
- [x] F1 Terrain under the heroes: Edoras at the mountains' feet (White Mountains crest and widths, the Snowbourn and Harrowdale); then check that every hero sits on sensible ground.
- [x] F2 Hero art pass 2 (C1) checked in the Atlas and committed.
- [x] F3 Close-zoom terrain: gullies without swirls, triplanar rock, rock at real albedo, snow in patches; zoom to 7 km; trees to scale near towns.
- [x] F4 Erebor close-up: the Mountain, the Front Gate, Dale, the River Running, Ravenhill, the Long Lake and Lake-town read well as miniatures.
- [x] F5 Missing heroes (C2): Dunharrow, Erech, Cair Andros, Rauros, Amon Hen and Amon Lhaw.
- [x] F6 Rivers (shallows, whitewater, width by length) and roads (new routes layer; worn tracks close in, dashed red ink on the parchment).

## Backlog (priority order)

- [x] F7 Performance: the ground shader samples only the layers a pixel needs (mid zoom 33 -> 55 fps).
- [x] F8 Data fixes found on the way: the Anduin ran 4 km from Minas Tirith (now ~22 km, through Osgiliath); Moria's Doors stood on the snowy crest (new West-gate place); river channels painted as lakes; Erebor a spire (wider base).

- [x] F9 Journeys: guided flights through the stories (data/journeys), route lit as travelled.
- [x] F10 Click a place to fly in to its miniature; no automatic dive into the region.
- [x] F11 Hobbit places: the Stone Trolls, the Carrock (the Front Porch is parked).
- [x] F12 Life: smoke (Mount Doom, Smaug, Isengard, chimneys) and birds (eagles, ravens, crebain).

### A. Ground textures
- [x] A1 Download CC0 photo-scanned PBR sets (rock, cliff, scree, snow, sand, grass, forest floor, dirt, mud, ash).
- [x] A2 `tools/textures/import_cc0.py`: resize, pack (albedo+rough, normal GL), WebP, catalogue with sources.
- [x] A3 Atlas: photo-scanned rock, cliff, snow and sand blended with the aerial sets; fix the visible tiling at overview zoom.
- [x] A4 Erebor region: texture-array PBR ground (grass, forest floor, rock triplanar, scree, snow, dirt) replacing flat noise colours.

### B. Atlas look
- [ ] B1 Overview: richer colour variety (macro hue noise, region tints), no repeating pattern.
- [x] B2 Placement: Minas Tirith on the lower shoulder of Mindolluin; check every hero sits right (height, facing).
- [x] B3 Gondor and the south: text-backed cover polygons (Lebennin, Anórien, Pelennor, Ithilien, South Gondor) to fix the desert patches.
- [x] B4 Performance: measure FPS; LOD and tree budgets.
- [ ] B5 Atmosphere: horizon haze colour, sky at low pitch, better clouds.

### C. Models
- [ ] C1 Hero art pass 2: Minas Tirith, Edoras, Orthanc, Barad-dûr, Rivendell, Hobbiton, Lake-town, with photo-scanned materials.
- [ ] C2 Missing heroes: Dunharrow, Erech, Cair Andros, Rauros falls, Amon Hen and Amon Lhaw, Bag End close-up.

### D. Region (Erebor) — deprioritised by the owner
- [x] D1a Lake-town on the Long Lake (real-scale model, loads in the region).
- [ ] D1b The Front Gate falls (the Running River leaving the Gate).
- [x] D2 Grass and flower instancing near the camera (done before the change of focus).

### E. Wrap-up
- [x] E1 Morning report: `C:\Users\natha\Documents\ArdaMap\morning-report.md`.
