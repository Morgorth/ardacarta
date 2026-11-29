# Night shift plan (2026-11-29 → 30, ~9 h autonomous)

The owner authorised overnight iteration and downloads. Rules for the night:
- Commit to branch `atlas-aaa` at each milestone (local only, never push).
- Log progress and screenshots to `C:\Users\natha\Documents\ArdaMap\night-log.md`.
- CC0 assets only (ambientCG, Poly Haven); record their source in each catalogue.
- Downloads go into their own folders under `build/downloads/` (gitignored); processing scripts live in `tools/`.

## Backlog (priority order)

### A. Ground textures
- [ ] A1 Download CC0 photo-scanned PBR sets (rock, cliff, scree, snow, sand, grass, forest floor, dirt, mud, ash).
- [ ] A2 `tools/textures/import_cc0.py`: resize, pack (albedo+rough, normal GL), WebP, catalogue with sources.
- [ ] A3 Atlas: photo-scanned rock, cliff, snow and sand blended with the aerial sets; fix the visible tiling at overview zoom.
- [ ] A4 Erebor region: texture-array PBR ground (grass, forest floor, rock triplanar, scree, snow, dirt) replacing flat noise colours.

### B. Atlas look
- [ ] B1 Overview: richer colour variety (macro hue noise, region tints), no repeating pattern.
- [ ] B2 Placement: Minas Tirith on the lower shoulder of Mindolluin; check every hero sits right (height, facing).
- [ ] B3 Gondor and the south: text-backed cover polygons (Lebennin, Anórien, Pelennor, Ithilien, South Gondor) to fix the desert patches.
- [ ] B4 Performance: measure FPS; LOD and tree budgets.
- [ ] B5 Atmosphere: horizon haze colour, sky at low pitch, better clouds.

### C. Models
- [ ] C1 Hero art pass 2: Minas Tirith, Edoras, Orthanc, Barad-dûr, Rivendell, Hobbiton, Lake-town, with photo-scanned materials.
- [ ] C2 Missing heroes: Dunharrow, Erech, Cair Andros, Rauros falls, Amon Hen and Amon Lhaw, Bag End close-up.

### D. Region (Erebor)
- [ ] D1 Lake-town and the Long Lake shore; the Front Gate falls.
- [ ] D2 Grass and flower instancing near the camera.

### E. Wrap-up
- [ ] E1 Morning report: what changed, screenshots, what's next.
