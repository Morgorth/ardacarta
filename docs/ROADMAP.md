# Roadmap

## v0: foundation (done)

- Data model: one coordinate system, one timeline, dated and cited features, vocabularies.
- A sketch of all three ages, linked to Tolkien Gateway and Wikidata.
- A deterministic pipeline: terrain, climate, biomes, tiles.
- A 3D viewer with an age switcher and place cards.

## v0.x: make the foundation trustworthy

- [x] **Validator**: `tools/validate.py` checks unique ids, vocabularies, date ranges, required properties per kind, geometry types and citations.
- [x] **CI** (`.github/workflows/checks.yml`): the validator and the distance checks on every push and pull request. Still to add: `tools/link_wiki.py --check`, a build smoke test, a check that rivers end in water.
- [x] **Distance checks** (`data/checks/distances.json`, `tools/check_distances.py --all`): textual distances and compass directions in every age, so moving one place can't silently break another. Known conflicts between the books and Tolkien's own maps are listed, not hidden. Open: Pelargir sits some 20 miles too far down the Anduin (RotK V-9).
- [ ] **Refine the sketch region by region**: Eriador, Rhovanion, Rohan & Gondor, Mordor, Beleriand, Númenor. Each is a good first contribution.
- [ ] **Ask for permissions**: ME-GIS (andrewheiss), bburns/Arda and Pete Lewis, ME-DEM authors, ArdaCraft. Anything granted gets an importer that keeps provenance.
- [ ] Geology layer (`data/sources/geology`) driving rock colour.
- [x] Final project name: **Ardacarta** (see the research note on "ArdaMaps").

## Two clients, one dataset

- **Data inspector** (`web/`, MapLibre): a quick way for contributors to see the effect of their edits. Functional, not pretty, and that's fine.
- **Premium experience** (`client/`, three.js WebGPU, in the browser): AAA-style real-time 3D, the thing kids explore. It reads the same derived layers through regional builds (`python -m pipeline.region <id>`). Blender is the asset tool (glTF out).

### Premium client: status and next steps

Done (slice 1, the Lonely Mountain):
- World-space noise, so continental and regional builds agree.
- 38 m regional terrain with droplet erosion, and a 420 km context ring out to the horizon.
- Data-driven ground material (grass, fields, canopy, rock strata, scree, snow).
- Sky with clouds, time-of-day sun at the region's latitude, shadows, haze, bloom and auto-exposure.
- Reflective lakes and river ribbons; instanced trees from Blender; labels with Tolkien Gateway text.

Done (slice 2, ruins and diversity):
- Vegetation kit from Blender (`tools/blender/make_vegetation.py`): 22 models (12 tree species and variants with leaf-card foliage, bushes, dead trees, burnt stumps, rocks), with textures generated in code.
- Architecture kit (`tools/blender/make_architecture.py`): Dale's houses, hall, round towers, watchtowers, walls, gates, bridge, rubble and the Front Gate, each intact and ruined.
- A `structures` source layer with `ruined` date ranges. Settlements are laid out procedurally along streets from their footprint.
- Era switch: TA 2941 (Desolation, ruins of Dale) versus TA 3018 (Dale rebuilt), with the camera kept in place.
- Habitat-driven vegetation scattered at render time in chunked levels of detail; wind sway.
- Cascaded shadow maps; the Front Gate seated in the mountain's south face.

Done (slice 3, the atlas):
- `pipeline/atlas.py`: the Third Age overview with a painted palette, distance fields for ink lines, forest tokens and portals to regions.
- `client/atlas.html`: map shader (parchment, ink coasts, ripple lines, hachures, river ink, neat-line border), toon tree tokens with ink outlines, decluttered labels, cartouche with era seals, compass rose, scale in leagues, fly-down into Erebor and back.
- 30 region, range, forest and sea labels, all linked to Tolkien Gateway.

Next for the atlas:
- [ ] Mountain tokens (little peaks) at far zoom, so ranges read as ranges from afar.
- [ ] Roads, journeys (Thorin's company, the Fellowship) and battles drawn as inked dotted routes.
- [x] More years and lands: FA 450 (Beleriand), SA 1600 and 3300 (Númenor), YT 1490 (Valinor and all of Aman, with Middle-earth under the stars as far as Cuiviénen: the first sheet that holds two continents).
- [ ] TA 1640 (the North-kingdoms).
- [ ] **One map of every age.** Started 2026-12-05 (`data/atlas/all-ages.json`, date `ALL`): every land at its best-known
  moment on one sheet, Beleriand whole. Still to come: Harad and the south, the East Sea and the Dark Land, the Lamps
  and Almaren, the Enchanted Isles, and the light of the Trees in Valinor while the Sun shines elsewhere.
- [ ] A seamless zoom from atlas to region in one scene, instead of the fly-down hand-over (needs the streaming terrain).

Next, by visual impact:
- [ ] **Far forests**: impostors (trees rendered to an atlas) beyond ~2 km, so Mirkwood reads as a forest from afar; denser canopies.
- [ ] **Ground detail up close**: PBR texture sets (CC0 photo-scanned sources such as ambientCG and Poly Haven, or Blender-baked procedural textures), triplanar rock, detail normals, grass and flower instancing near the camera.
- [ ] **Better water**: depth-based colour and foam at shores, the River Running's falls at the Front Gate, rivers carved into the terrain shader.
- [ ] **Atmosphere**: physically based aerial perspective (for example `@takram/three-atmosphere`), volumetric clouds, god rays.
- [ ] **Landmarks in Blender**: the Front Gate, Dale and Lake-town as glTF models with placement JSON (position, ages, sources, licence).
- [ ] **Terrain LOD streaming** (quadtree tiles) so regions can be bigger and closer; then more regions (Rivendell, Hobbiton, Minas Tirith).
- [ ] **Lake-town and roads**: Esgaroth on its piles in the Long Lake; the old road from the Front Gate through Dale toward the Iron Hills (both described in the text).
- [ ] **Smaug** circling the Mountain in TA 2941 (a Blender model with a simple flight path), and the waterfall at the Front Gate.
- [ ] Production hosting for region data (WebP and Draco compression, PMTiles or R2).

## v1: closer and more beautiful

- [x] **Erosion** (Atlas): stream-power incision with talus slopes carves the ranges into crests, spurs and valleys before droplet erosion (`pipeline/arda/streampower.py`, the `carve` block of `data/atlas/third-age.json`). Canon rivers, lakes and coasts are fixed base level. The ground shader follows the carved drainage: grey-blue rock with lit crests and dark gullies, and snow streaking down the gullies. Open country lies flatter in the atlas (`plains`), so the ranges rise from true plains. Glaciers fill the high valleys of the cold ranges, with bare-ice tongues below the snowline, and tarns lie in the cirques the carving leaves; the Mirrormere lies in the Dimrill Dale. The method, settings and tuning loop for every age are in `docs/TERRAIN.md`. Not yet used for regional builds.
- [ ] **Regional high-resolution builds**: the Shire, Erebor and Dale, Minas Tirith, Moria's gates. Same sources, smaller pixels, extra detail sources.
- [ ] **ML detail**: Terrain Diffusion conditioned on our coarse heightmap, temperature and precipitation. Outputs committed as sources.
- [ ] **Hosting**: PMTiles on Cloudflare R2, viewer on GitHub Pages, built by GitHub Actions.
- [ ] **A continuous time slider**: vector layers filtered by date, raster snapshots at key dates.
- [x] Kid mode (docs/PLAY.md): big friendly cards, "fly me to…" buttons, simpler words (CC BY-SA adaptations of Tolkien Gateway, attributed).

## v2: inside the map

- [ ] **3D models**: glTF 2.0 with a placement JSON (position, heading, ages, sources, licence) per model, rendered in the viewer.
- [ ] **Walk mode**: step from the map into a three.js scene (3DTilesRendererJS) with the same terrain and models.
- [ ] **Events and journeys**: the Fellowship's route, battles and voyages on the map, through time. Journeys done (docs/JOURNEYS.md); the First Age's four great battles and the Third Age's three told as a military map (docs/BATTLES.md).
- [ ] **Political maps**: the realms through an age, moment by moment, washed over the land. The Third Age done, TA 2 to the Fourth Age, and the story of Gondor and Rohan in 22 moments (docs/REALMS.md); the Second and First Ages next.
- [x] **The stars of Varda**: the brightest stars in their true places, turning with the hour, the season and the latitude, and the Elves' constellations (Valacirca, Menelvagor, Remmirath, Borgil, Helluin, Wilwarin, Eärendil) named and told from the sky card's star seal (client/src/atlas/stars-of-varda.js, stargazing.js).
