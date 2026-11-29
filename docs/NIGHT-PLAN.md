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
- [ ] F1 Terrain under the heroes: Edoras at the mountains' feet (White Mountains crest and widths, the Snowbourn and Harrowdale); then check that every hero sits on sensible ground.
- [ ] F2 Hero art pass 2 (C1) checked in the Atlas and committed.
- [ ] F3 Close-zoom terrain: crisper rock, grass and forest-floor detail, no blur or smear at close range.
- [ ] F4 Erebor close-up: the Mountain, the Front Gate, Dale, the River Running, Ravenhill, the Long Lake and Lake-town read well as miniatures.
- [ ] F5 Missing heroes (C2): Dunharrow, Erech, Cair Andros, Rauros, Amon Hen and Amon Lhaw.
- [ ] F6 Rivers, roads and forests at close zoom.

## Backlog (priority order)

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
- [ ] E1 Morning report: what changed, screenshots, what's next.
