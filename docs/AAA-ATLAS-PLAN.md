# The AAA atlas: plan

Goal: a campaign map as good as the best strategy games, in the browser, for all of Arda across the Ages. Far out it's a parchment map; close in it's a living world.

## Phase 1: the engine (started Nov 2026)

- [x] Eroded high-resolution relief for the whole Westlands (611 m/px, about 27 Mpx), cached per terrain epoch.
- [x] GPU level-of-detail terrain (CDLOD): instanced patches, smooth vertex morphing, culling with a min/max pyramid.
- [x] Physically lit ground: aerial texture sets (canopy, fields, crags, cliffs, scree, snow, dunes, marsh, ash, heath) blended by the land masks and tinted by the painted colour map.
- [x] Ocean: depth colour, swell and ripples, sky reflections, sun glints, shore foam.
- [x] Drifting clouds and their shadows; sky and environment lighting; cascaded shadows.
- [x] Forests from the Blender tree kit at map scale; settlements from Blender (hero pieces plus culture kits).
- [x] Post-processing: bloom, tilt-shift, grade, vignette, FXAA.
- [x] The parchment map cross-fades in when zoomed far out.

## Phase 2: art quality

- [ ] Photo-scanned CC0 texture sets (ambientCG, Poly Haven) to replace or enrich the procedural ones. This needs the owner's go-ahead to download them.
- [ ] Ground-level detail when close: grass and rocks at the near LOD; triplanar cliffs with real strata.
- [ ] Rivers as meshes with flow, waterfalls (Rauros, the Front Gate), lakes with shorelines.
- [ ] Volumetric clouds (raymarched) with god rays; weather and seasons.
- [ ] Forests: impostors for far trees, wind, variety per region (Fangorn, the Old Forest, Mirkwood's dark heart).
- [ ] More hero pieces: every named city, fortress and landmark, each reviewed against the text.
- [ ] Night, with lit windows and the glow of Mordor.

## Phase 3: one seamless world

- [ ] A streaming tile pyramid (PMTiles) for the terrain and masks, so a global CDLOD reaches 38 m and finer in any region.
- [ ] Regional detail streamed in as you zoom: no hand-off between atlas and region.
- [ ] Hero places at full detail (the Erebor region generalised everywhere).

## Phase 4: the story on the map

- [ ] Journeys (Thorin and Company, the Fellowship, the ride of the Rohirrim) as animated routes.
- [ ] Battles and events on a timeline; the map changes through the years.
- [ ] Every age: Beleriand (FA), Númenor (SA), the Third Age, each with its own atlas.

## Phase 5: walk in it

- [ ] First-person mode in hero places; guided tours for children.
