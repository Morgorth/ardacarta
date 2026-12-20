# How Ardacarta's terrain is made

This is the method for every age and every atlas: the Third Age Westlands, and later the First Age (Beleriand), the Second Age (Númenor) and the regional close-ups. Follow it whenever you add or reshape land, so every age looks like one atlas and every hill can be traced back to a text.

## The rules that never bend

1. **The text decides where things are.** Ranges, peaks, plateaus, rivers and lakes are vector features in `data/sources/`, each with a date range and a citation (`docs/DATA-MODEL.md`). The pipeline only gives them shape.
2. **Never trace a map, and never trace a 3D model.** That includes Tolkien's, Christopher Tolkien's and Fonstad's maps, the films and the games. It also includes the terrain reference below.
3. **Canon water is fixed.** Rivers, lakes and coasts are base level. Erosion cuts towards them and never moves them.
4. **Everything is deterministic.** The same sources, code and settings always give the same terrain. Cached terrain is keyed by a hash of all three, so changing any of them rebuilds it.

## The look we aim for

Micah Vanderlugt's [Middle-earth 3D](https://www.micahvanderlugt.com/middle-earth-3d) is the visual target for mountains and vales. It shows ArdaCraft's terrain, which is all rights reserved, so we borrow **techniques only**, never shapes or positions. What makes it read well:

- **Ranges branch like drainage.** A sharp main crest throws off spurs, with gullies between them, and the gullies join into valleys that run out to the foothills.
- **Flat floors meet steep walls.** Vales, basins and troughs have a sharp break in slope.
- **Plains are truly flat**, which is what makes the mountains look tall.
- **Material follows slope.** Grey-blue rock shows on steep faces, turf on gentle ground even high up, and snow on peaks and in gullies.
- **Light shows the form.** Creases are dark and crests catch the sun.

## The pipeline, stage by stage

| Stage | Where | What it does |
|---|---|---|
| 1. Sources | `data/sources/relief`, `hydro`, `land` | Ridges (`crest_m`, `width_km`), peaks, hills, plateaus, rivers, lakes, coasts, each dated and cited. |
| 2. Raw relief | `pipeline/arda/terrain.py` `build()` | Coast and base level. Each ridge becomes a cosine profile across its crest line, multiplied by ridged noise. Peaks, hills and plateaus are added, then rivers are cut into valleys. This gives the right heights in the right places, but the ranges are only scattered crags. The spec's `plains` setting scales the small rolls of open country (see below). |
| 3. Carving | `pipeline/arda/streampower.py`, the atlas's `carve` block | Ranges are carved by their own drainage into crests, spurs and valleys. Details below. |
| 4. Droplet erosion | `pipeline/arda/erosion.py`, the `erosion` block | Fine rills and sediment on all land. |
| 5. Normals and curvature | `client/src/atlas/normals.js` | Computed on the CPU from the exaggerated heights, in workers, once the coasts are fitted. Fine curvature (one cell) finds the gullies, and coarse curvature (four cells) finds valleys and ridges. |
| 6. Shading | `client/src/atlas/ground-material.js` | Materials follow slope, height and curvature. Details below. |
| 7. Close-up relief | `client/src/atlas/terrain-cdlod.js` `detailHeight()` | Small procedural gullies near the camera, aligned downslope. Keep this subtle (0.075), because the carved gullies now carry the form. |

Stages 2 to 4 run in `pipeline/region.py` `_cached_terrain()`, for both atlases and regions. Carving runs only when the build's spec has a `carve` block.

### Stage 3: carving (stream-power incision)

Each of the `iterations` passes does five things:

1. **Jitter.** It adds a few metres of noise (`jitter_m`) so channels don't run in straight grid lines.
2. **Routing.** It routes every cell downhill by a priority flood over a **filled copy** of the surface. Water crosses hollows, but the real surface keeps its hollows, which survive as cirques and tarn basins. Routing over the real filled surface instead turns hollows into flat plateaus.
3. **Incision.** It counts each cell's catchment and lowers the cell towards the one it drains into by `k · A^m / distance`. This is solved implicitly, so any `k` is stable. Crests (a catchment of one cell) barely move, while big valleys cut deep.
4. **Talus slumping.** Slopes steeper than `talus_deg` slump towards their steepest lower neighbour, with all cells updated at once so no scan direction shows. This keeps valley sides straight and crests sharp.
5. **Diffusion.** Light diffusion (`diffusion`) creeps the hillslopes, widening cuts into V-valleys and setting the gully spacing.

Only mountain ground is carved. The weight (`range_weight`) comes from local relief, meaning height above the lowest ground within 20 km, so a high plain is not carved but its edge is. Finally the crests are lifted back towards the heights the sources give (`crest_km` window, capped at `lift_max`), because the sources' heights are canon.

**Third Age atlas settings** (`data/atlas/third-age.json`, about 611 m cells, 9× vertical exaggeration):

```json
"carve": {"k": 0.06, "iterations": 30, "diffusion": 0.03, "talus_deg": 11, "talus_steps": 6, "crest_km": 8, "lift_max": 1.15}
```

What each knob does, and what going wrong looks like:

| Knob | Too low | Too high |
|---|---|---|
| `k` | Nothing happens (0.004 changed almost nothing). | Valleys hundreds of metres deep; at 9× the ranges turn to needles (0.15 did). |
| `talus_deg` | Slopes slump too far and melt (it is the angle on the true, unexaggerated grid). | Gullies one cell wide, like combed hair. 18° looked spiky. |
| `diffusion` | Hairy, one-cell gullies. | Ranges melt into blobs. Keep it below 0.25 for stability. |
| `lift_max` | Summits sit lower than the sources say. | Crests become spikes (2.5 did). |
| `iterations` | Short, unconnected gullies. | Slow, with valleys that are too deep for this `k`. |

**Scale with the cell size.** These values are for 611 m cells. A regional build (38 m cells) needs re-tuning, since `k` and `talus_deg` act per cell. Regional builds don't use `carve` yet.

### Plains: flat country makes tall mountains

The base level of open country carries two noise layers of small rolls, at about 4 km and 18 km. At 9× exaggeration they read as lumpy ground, and lumpy plains make the mountains look smaller. An atlas spec's `"plains"` setting scales just those two layers, so the open country lies flatter. The Third Age atlas uses `0.4`. Broad swells of tens of km stay, so the land still shades from afar.

Hills, plateaus, ranges and river valleys are all added after the base level or cut into it, so they keep their full relief.

Measure the result rather than eyeballing it: take the slope of the exaggerated lowlands near Bree.

| `plains` | Median slope | 90th percentile |
|---|---|---|
| 1.0 | 8.4° | 14.5° |
| 0.4 | 3.7° | 6.5° |
| 0.35 | 3.3° | 5.9° |

Below about 0.3 the plains look like a sheet of glass. Regional builds and the continental build keep 1.0, because their erosion needs the small rolls to work on.

### Tarns: water in the hollows

The carving routes water over a filled copy but cuts the real surface, so a few closed hollows survive high in the ranges, as real cirques do. `find_tarns` in `streampower.py` finds them after the build and lists each one in the atlas `meta.json` (`tarns`): its cells and the level of the lip it spills over. A hollow counts as a tarn only if it is:

- between `min_m` and `max_m` (1,800–3,400 m; above that it holds ice);
- at least `min_depth_m` deep (4 m);
- at most `max_cells` across (30 cells, about 11 km²).

A larger basin would be an invented lake, not a tarn.

Source lakes too small for the atlas's 1.2 km land-cover grid (the Mirrormere) are listed the same way. `client/src/atlas/tarns.js` lays a flat sheet of dark, still water at each level, over the hollow and out to its neighbours' centres. The terrain hides it wherever the ground stands higher, so the shore follows the land exactly. Named lakes still come only from the text (`data/sources/hydro`), with a citation.

A lake must hold its water. `erosion.hold_lakes` runs after the carving:

1. A lake's level comes from the raw terrain. Where the carving has since cut its dale down around it, the lake would stand perched like a tank above its own shore, so it settles to the shore's low tenth percentile.
2. It then raises a one-cell sill 3 m above the surface wherever the shore is still lower, which happens to any lake drawn on sloping ground.
3. A small lake (up to 60 cells) gets a bed 15 m below its surface (`LAKE_BED_M`). Otherwise the close-up rock relief the client adds near steep ground pokes through its water.

Outlet rivers stay open.

The client also checks each tarn against the ground as the hero models leave it. A hero's levelled pad can fill a hollow or cut its rim, and the tarn is then skipped rather than drawn hanging in the air.

### Stage 6: shading

Slope here is `1 - n.y` of the **exaggerated** normal, so every threshold already allows for the 9× exaggeration.

- **Rock** (`rockW`, `cliffW`): slope above `rockT`. That threshold drops from 0.3 in the lowlands to 0.14 above about 1,800 m. Below that, convex shoulders and benches keep their alpine turf.
- **Rock colour.** Bare rock is tinted cool grey-blue and lightened 15%. Crests are lifted 30% on rock. Gullies (fine curvature, `gully`) are darkened 30% on turf and 50% on rock, from about 400–1,400 m upwards, which acts as a cheap ambient occlusion.
- **Snow.** Snow lies above a noisy snowline of 3,550–4,100 m. Gullies pull it down by up to 600 m, using a squared term so only real gullies do. Ridges push it up by 300 m. The slope limit is relaxed in gullies, so snow runs down them in streaks (couloirs) even on steep faces, while the spurs between stay rock. Caradhras keeps its own red rock and white head.
- **Glaciers.** Where the climate model holds snow (the atlas's snow mask, so the cold Misty and Grey Mountains, not the Ephel Dúath), ice fills the broad high valleys, using the coarse curvature. It runs down as tongues below the snowline, from about 2,950–3,450 m, deepest in the widest valleys. Steep faces shed it. Above the snowline a glacier is white snow. Below it the tongue is bare blue-grey ice, banded across its flow (ogives, about 1 km apart) and with a soft sheen.
- **Snowline constants are per shader, not per age.** If an age's climate or heights differ (for example the cold north of the First Age), move them into the atlas `meta.json` and read them as uniforms. Don't fork the shader.

## The working loop

Use it for any new age, atlas, range or setting change.

1. **Write the sources from the text.** Give every ridge a `crest_m` and `width_km` the text supports, and cite it.
2. **Tune in 2D first**, which takes seconds:
   ```bash
   python tools/carve_preview.py <atlas-id> place/<a> place/<b> place/<c> [k=0.08 talus_deg=12 ...]
   ```
   This writes a before | after hillshade to `build/carve-preview/<atlas>/<place>.png`. Pick three kinds of range:
   - a broad massif (Moria);
   - a narrow range or spur (Helm's Deep);
   - a range with canon rivers at its foot (Morgul Vale).
3. **Build for real:** `python -m pipeline.atlas <atlas-id>` (or `all`). The snapshot and the eroded terrain are
   both cached under a hash of the sources, code and settings, so only what changed is built again (see "Build times").
4. **Check in 3D**, at fixed camera URLs, before and after:
   `atlas.html?when=ta-2941&view=cx,cy,cz,tx,ty,tz` (km, with the camera position first and then its target). Useful views:
   - Moria and the Dimrill Dale: `view=45,70,-190,-30,12,-250`
   - Morgul Vale: `view=470,70,540,525,12,455`
   - The Misty Mountains from afar: `view=150,420,250,-40,0,-250`

   The 9× exaggeration magnifies everything. Settings that look right in 2D can be needles in 3D, so trust the 3D view.
5. **Keep before and after screenshots** at the same camera, and describe the change in the commit message.
6. **Check that canon still holds.** Rivers must still reach the sea, named peaks must keep their heights, and lakes must keep their shores.

## Build times

An atlas date is built in two cached steps:

1. **The snapshot** (`build/<date>/`, `pipeline/build.py`): the whole domain (8,192 × 6,144 cells at 1.2 km) with its
   climate and land types. The atlas crops its window from it (the painted map, the coasts, the forest tokens).
   Rebuilt when `build.snapshot_key` changes: any source layer, reference table or pipeline module. About 1.5 minutes.
2. **The eroded terrain** (`build/atlas/<id>/terrain-atlas-<epoch>-<key>.npz`, `region._cached_terrain`): the atlas
   window at `terrain_zoom`, carved and eroded. Shared by the dates of one terrain epoch. 2 to 4 minutes.

Times on the 20-core laptop, 20 December 2026, before → after:

| | Before | After |
|---|---|---|
| One snapshot | ~13 min | ~1.5 min |
| Years of the Trees, the whole atlas from nothing | ~23 min | ~4 min |
| Every atlas and date from nothing (`pipeline.atlas all`) | ~2 h (estimated) | ~18 min |
| Site staging (`npm run deploy` before the upload), nothing changed | ~6.5 min, plus a 6 GB copy | ~10 s |

What made the difference, all with the same output bit for bit (`tools/check_kernels.py`, and the whole Years of the
Trees and all-Ages atlases compared file by file with the earlier build):

- **The noise** (`noise.fbm`, `noise.ridged`) was numpy over whole grids: two float64 coordinate grids and a dozen
  full-size temporaries an octave. It is now one compiled, multi-threaded pass (numba) doing the same float32 and
  float64 arithmetic in the same order; the gradient's cosine and sine come from a table made by numpy itself. It was
  270 of the 330 s of the Years of the Trees' base relief.
- **The blurred outlines of plateaus and hill countries** are blurred over their own box, with a margin of twice the
  kernel's radius, instead of over the whole grid (`terrain._soft_mask`).
- **The droplet erosion** runs each step in compiled kernels; its cuts and deposits are summed in np.bincount's order,
  sorted into bands of the grid so the threads never share a cell. It took ~7 minutes on the widest sheet; ~40 s now.
- **The carving's slump and creep** are parallel in two halves (every cell's change worked out, then summed in the
  order the single loop summed it). The priority flood stays one thread: the order in which it takes equal heights
  shapes the valleys. Its starting cells, which never change height, are found once.
- **Nothing written that nothing reads**: the atlas's `normal.png` (the client makes its normals from terrain.u16) and
  the `m7-height.u16`/`m7-normal.png` pair that was written then deleted.
- **Snapshots rebuild when they are stale.** Before, the atlas used any snapshot of the right shape: a change to the
  land types or the climate reached the painted map only after a `pipeline.build` by hand, and the Third Age's terrain
  on the site was still the one of 4 December.

Keep it so: a new whole-grid step belongs in a compiled loop if it is more than a few array operations, and a check in
`tools/check_kernels.py` if it replaces numpy code whose output maps were built with.

## Lessons learned the hard way

- **Flat plains make tall mountains.** Turn down the small rolls of open country (`plains`) rather than turning up the exaggeration. At 9× the ranges are already as steep as they can look without becoming needles.
- **Noise is not a range.** Only drainage gives the branching. Don't try to fake it with more noise octaves.
- **Gullies need talus as well as incision**, or they become one-cell slots.
- **Update all cells at once** in any slumping or smoothing step. A raster-order update leaves diagonal streaks.
- **Route over a filled copy, and cut the real surface.**
- **Tune for the exaggerated view.** Depth a hillshade can't show becomes a needle at 9×.
- **The grid is the limit.** A ridge narrower than about 10 cells (about 6 km in the atlas) is too thin to grow gullies. The Helm's Deep spur is one. Such places need a regional build or an explicit landform.
- **Gorges and named notches are landforms, not erosion.** Places like Helm's Deep have to be drawn from the text. Erosion doesn't invent them.
- **Keep small lakes clear of hero pads.** The East-gate's pad levels the Dimrill Dale for about 6 km east of the Gate. The Mirrormere, first drawn inside its blend, floated over lowered ground. It was moved down the dale, which the text allows.
- **The climate model plants forest on every wet western land.** Beleriand came out one unbroken wood, with Talath
  Dirnen, the Falas and Estolad all under trees. The texts name the forests and the open lands between them, so a new
  coastal atlas needs large open-country cover polygons (grassland, heath) under its named woods. Larger polygons are
  painted first, so the woods win where they overlap.
- **A highland needs abrupt edges to read at 9×.** Dorthonion at 1,000 m with a 14 km edge looked like a raised plain.
  At 1,200 m, rising to 1,950 m in the south, with 6–9 km edges and a rugged hill layer over the top, its walls read as
  walls. Ered Gorgoroth at 2,800 m gives the southern precipices.
- **Named peaks** (Caradhras, Celebdil, Fanuidhol) stay smooth domes near the summit by design: their heights are canon.

## Water and coasts in the client

- **The coastline is the coast field, not the terrain.** On its coarse grid the eroded terrain's true waterline
  wanders up to ~2 km off the canonical coast (often inland, the shore tens of metres under the sea). The client
  fits the terrain to the coast field on load (`client/src/atlas/coasts.js`): one shore profile through sea level
  along the coastline, low land lifted into gentle shores, the bed sunk off them, pads left alone. A new age's
  coasts get this for free; if its shores still look stepped or drowned, check the coast field first.
- **Depth drives the sea's look** (`ocean.js`): turquoise shallows, breakers and surf follow the true depth, so
  they hug whatever shore the fitted land makes.
- **Lakes are flat sheets at their level** (`lakes.js`), found as water above the sea that does not touch it.
- **Fens are painted, not modelled.** Wherever the land is marsh (`wetland`: the Dead Marshes, the Ethir Anduin, the
  Wetwang, the Gladden Fields, Midgewater), the ground shader lays standing pools and a fringe of rushes from noise,
  level and dull like peat water (`ground-material.js`, `fen`). It runs only on marsh pixels and fades the small pools
  out with distance before they shimmer.
- **One water look** (`water-look.js`) for rivers, lakes, the sea and the miniatures' water. Seen low across
  the water, ripples flash the sky back as white chips: calm them and dim reflections there (`grazing()`).

## Starting a new age (for example the First Age)

1. Create `data/atlas/<age>.json` from `third-age.json`: bounds, dates, `exaggeration`, `erosion`, `plains`, `tarns`, and a `carve` block copied from the Third Age as the starting point.
2. Write that age's relief and hydro sources with their date ranges. The same coordinate system holds for all ages.
3. Look in the text for landforms that erosion won't make, and draw them as sources. Possible candidates, to be checked against *The Silmarillion* before drawing anything:
   - a mountain-ringed plain with a flat floor (Tumladen within the Echoriath);
   - river gorges (the Narog at Nargothrond, Sirion's pass);
   - sheer precipices (Ered Gorgoroth);
   - volcanic towers (Thangorodrim).

   Plateaus are drawn as `plateau` sources. Carving then cuts only their edges, which gives the canyon-cut tableland look.
4. Run the working loop above on three crops of the new map.
5. If the age's heights or climate differ, move the snowline into the atlas meta rather than editing the shader per age.
6. Record any new setting or lesson in this file.

### The First Age atlas (`data/atlas/first-age.json`)

Started on 2026-12-02. The window covers Beleriand, the Blue Mountains and Eriador east to the Misty Mountains, so Beleriand reads as the north-western outcrop of Middle-earth. The later atlas of every age will use the union of this window and the Third Age's. Settings are the Third Age's, unchanged so far.

- **Sources** are in `data/sources/<layer>/beleriand.geojson`, written by `tools/seed_beleriand.py`. The facts used are in `docs/research/2026-12-beleriand.md`. Tolkien Gateway states many relations only from the published map; features placed from those stay `sketch`.
- **The frame comes from text distances.** These are the Sirion (130 leagues from the Pass to the sea), the Narog (80 leagues from Ivrin), Dorthonion (60 leagues west to east) and the breadth of Beleriand (550 miles from Eglarest to the Blue Mountains). Together they force Ered Wethrin to run south-west from the Pass, with Ivrin well south of it. The v0 sketch had Beleriand about 1.4× too long north to south.
- **Ties to the Third Age.** Ered Luin is the same range in both ages. Himring stands under Himling and Dorthonion's top under Tol Fuin. Ossiriand's rivers span the later Gulf of Lhûn, because Ossiriand became Lindon. Lindon's names, the Gulf's havens and the Lhûn are dated from SA 1.
- **Landforms drawn from the text:**
  - Tumladen is a flat `plateau` inside the Echoriath ring.
  - The Andram is the southern edge of an upland `plateau`, lined with a low `hills` ridge, so the land falls about 200 m at the "dividing fall".
  - Dorthonion is a `plateau` with Ered Gorgoroth as a narrow ridge on its southern edge.
  - Thangorodrim is three peaks above Angband.

### The Second Age atlas (`data/atlas/second-age.json`)

Started on 2026-12-03. The window runs from the open sea west of Númenor to Eregion and the Misty Mountains, so the
island reads against the coast its ships sailed to: Lindon and the Grey Havens, Vinyalondë at the Gwathló's mouth,
Ost-in-Edhil. Two dates: SA 1600 (the One Ring forged; Númenor in its strength) and SA 3300 (Sauron in Númenor: his
temple in Armenelos, the Eagles gone). Settings are the Third Age's.

- **Sources** are in `data/sources/<layer>/numenor.geojson`, written by `tools/seed_numenor.py`; the facts are in
  `docs/research/2026-12-numenor.md`. Positions are miles from the Meneltarma.
- **The size comes from the text**: some 180,000 square miles (NoME), the Mittalmar 250 by 170 miles, Forostar 200
  miles to the North Cape, Orrostar a 200-mile block, the Bay of Eldanna's mouth over 100 miles. The v0 star was a
  third of that. Where the island lies is not in the text: it keeps the v0 sketch's place (speculative, see the seed
  script's docstring).
- **The tilt**: the land falls south and a little west, the north coasts are sea-cliffs (UT). Forostar and Andustar's
  north are `plateau`s drawn past the coast with a 5 km edge, so they meet the sea as cliffs; the Mittalmar is a
  320 m plateau; the south shores are low, with the Siril's marshes.
- **The Meneltarma** is a `peak` at 1,235 m (the plain's 320 m and the text's 3,000 ft) with five low `ridge` roots
  (the Tarmasundar); in the client its piece replaces it on a levelled plain (`placeLandforms`).
- **Narrow water and coast noise.** The build roughens every coast with noise of tens of km, enough to seal a 30-mile
  bay. A `land` feature may now carry `coast_wobble` (a fraction, `terrain.py`): Númenor uses 0.3, so its firth,
  the Bay of Andúnië and the Bay of Rómenna's narrow mouth stay open. Check new narrow water on the land mask before
  a full build (a z7 window builds in seconds with `terrain.build`). A bay sealed at its mouth turns into a lake in
  the client.

### The Years of the Trees atlas (`data/atlas/years-of-the-trees.json`)

Started on 2026-12-05. It began as Aman alone with two dates (YT 1450 and YT 1495); the same day it became one sheet
of the whole world at one date, YT 1490: Aman from the Outer Sea, the Sundering Seas, Beleriand, and Middle-earth
under the stars as far as Cuiviénen and the Orocarni, so that the Great Journey of the Elves can be followed from end
to end. Settings are the Third Age's.

- **The wide sheet** is `bounds_miles` [-3420, -1000, 1740, 1180]: 6,791 × 2,870 cells at z7. `terrain_zoom` is 7 for
  this atlas alone: at z8 the sheet would be some 13,600 cells wide, past the 8,192 a texture may be and five times
  the download. Mountains are therefore a little softer here than in the other atlases, which is the price of
  seeing the whole march. A full build took some 23 minutes (the snapshot 13, the carving 9); about 4 since
  20 December 2026 (see "Build times").
- **One date, so one question for every feature: was it there at YT 1490?** The Third Age sketch had been drawn
  undated, and the wide window showed it: Rammas Echor, the roads of Gondor, Dunharrow, the Entwives' gardens, the
  Icebay of Forochel as a channel sawn through the Iron Mountains. What Men, Dwarves or Sauron made now carries a
  `valid.from`; what is a mountain, a river or a ford stays. The Icebay is filled by `land/forochel-elder` until the
  end of the First Age (an interpretation, and marked so).
- **East of Beleriand the texts give relations, not a map** (`data/sources/<layer>/elder-days.geojson`, from
  `tools/seed_elder_days.py`; facts in `docs/research/2026-12-great-journey.md`): Cuiviénen a bay of the Sea of Helcar
  under the Orocarni, some 450 miles east of the Sea of Rhûn's shores as they then were; Utumno in the north behind
  the Iron Mountains. `data/checks/distances.json` holds the two distances the texts give.
- **A lake drawn as a smooth oval reads as a stamp.** The Sea of Helcar was first an ellipse with a set `surface_m`:
  a blue coin. It is now a hand-set outline (capes, bays, the notch of Cuiviénen) and takes the level of its own rim.
- **For the shape of the whole world, Tolkien's own sketch comes first** (HoMe IV, the Ambarkanta, map V): the West
  Land down the western rim, Beleriand in the north-west corner of the Hither Lands, the Inland Sea a broad oval
  longer from west to east with the Red Mountains behind its eastern end. Helcar was first drawn long from north to
  south, and was turned to agree. The sketch has no scale and is older than the map of *The Lord of the Rings*: it
  gives relations and rough proportions, the later map gives the positions of what it shows. Relations are redrawn,
  never traced.
- **A piece that is a hollow needs the land to hold it.** Cuiviénen's miniature is a cliff-ringed bay; set on open
  ground it stood like a mesa with bare outer walls. A low horseshoe ridge (`relief/cuivienen-cliffs`, open to the
  water) now stands round its back, and the piece sits in it.
- **The Misty Mountains have no pass in the terrain.** The march crosses at the lowest saddle found (about 3,000 m);
  a true pass would be a `cleft`, as the Calacirya is. Not done: the text gives the Eldar no named pass.

- **Sources** are in `data/sources/<layer>/aman.geojson`, written by `tools/seed_aman.py`; the facts are in
  `docs/research/2026-12-aman.md`. Positions are miles from Túna.
- **The domain grew.** Aman lies west of the old domain and Araman north of it, so `crs.json` gained one z4 tile to
  the west and one to the north. The noise is anchored in world coordinates: nothing that was already built moves.
  Two things follow from a larger domain. The old top edge would have become a coast, so `land/northern-waste`
  carries the land of the north on to the new edge. And every atlas's cached terrain is keyed on all land and relief
  files, so the other ages rebuild once on their next run.
- **Where Aman lies, and how big it is, is not in the text.** The texts give relations only (the Pelóri along the
  east, Valinor behind them, Eldamar on the shore, Araman north and Avathar south, the Helcaraxë where Araman bends
  toward Middle-earth, Tol Eressëa in the bay, Númenor nearer Aman than Middle-earth). Túna is put due west of the
  Meneltarma, as far again as Númenor is from the Havens; the scale is chosen so Valinor is a land the size of
  Eriador. All of it is `speculative`, and says so in the seed script's docstring.
- **No rivers.** The texts name none in Aman, so none are drawn: the carving finds its own valleys, but no named
  water is invented. The one lake is Lórellin.
- **A pass is a `cleft`, not two ridge ends.** Two ridges tapering toward each other meet in a saddle, wide at the top
  and choked at the bottom. The Calacirya is one continuous Pelóri ridge with a `cleft` relief feature across it
  (`terrain.py`): inside its floor the mountains and hills are zero, and they return over `wall_km`. The carving then
  flutes the walls and leaves the floor.
- **The highest mountain must be told it is the highest.** Alpine crags reach up to 1.76 times a ridge's `crest_m`,
  and a `peak` lifted its whole neighbourhood by the summit's shortfall, crags included: Taniquetil came out at
  8,900 m where the crags stood. A `peak` may now be `dominant`: the land within its radius is raised toward a cone of
  its height and nothing overtops it. Keep `crest_m` × 1.76 below the peak that must stand above the range (the
  Pelóri's crest is 3,900 m under Taniquetil's 7,000).
- **Memory.** The domain grid is now 8192 × 6144 at z7. The snapshot arrays are loaded memory-mapped and cropped to
  the atlas window (`atlas.py`); a full build still wants some 8 GB free.

### The map of all the Ages (`data/atlas/all-ages.json`)

Started on 2026-12-05: every Age on one sheet, the end the project aims at. The user's picture of it is a published
composite map of Arda through the Ages; the arrangement of the world follows Tolkien's own sketch first (the
Ambarkanta's map V). The sheet is the Years of the Trees' window carried south to the borders of Harad
(`bounds_miles` [-3420, -1250, 1740, 1180]), with the same settings.

- **One date, `ALL`, for every Age at once** (`pipeline/arda/composite.py`). Every part of the pipeline asks for its
  features through `sources.at(features, when)`, so the composite is decided there and nowhere else.
- **Each part of the world at the moment it is best known** (`data/reference/all-ages.json`): Aman, the far north and
  the far east at YT 1490, Beleriand at FA 450, the Great Sea and Númenor at SA 3300, the rest of Middle-earth at
  TA 3018. A place that ever stood is always shown, named and built as it was at its region's moment (or at the end of
  its days nearest to it: Arnor, Angmar, Ost-in-Edhil keep their names). A polygon is clipped to the regions where it
  existed; a line is kept whole if it existed in the region holding its middle. So the region borders are drawn along
  mountains and open sea, where nothing that changed is cut.
- **Beleriand is whole, and the Gulf of Lhûn keeps its eastern half** (the user's choice, 2026-12-05). The two cannot
  both be true: the gulf's mouth opens on the sea that drowned Beleriand. West of the Blue Mountains the First Age
  stands; the breach of Lhûn stays open (`relief/ered-luin-unbroken` is omitted), so the gulf runs through the
  mountains to the Grey Havens as a sea-inlet with no way west. The Icebay of Forochel is not made yet: the far north
  is the Elder Days', with the Iron Mountains unbroken.
- **Twins.** Where a place has a second entry for another state on the same spot (Osgiliath and its ruins, Barad-dûr
  and Dale in ruin and rebuilt), the one standing at the region's moment is kept; `omit` names the others, each with
  its reason. `move` puts a name where its water still is (the Gulf of Lhûn).
- **The client** reads each place's own date (`place.when` in the meta) for its piece, its smoke and its walls. The Sun
  shines on every land; the Two Trees light Valinor about them by their own hours as well. Every journey is told.
- **Beleriand keeps its milder airs.** The climate is one model for every Age, with the cold of Morgoth in the north;
  it puts Dor-lómin at some -20 °C. The First Age's atlas warms its snow line by 5 °C (`weatherUniforms.mild`); here the
  same warmth applies west of the Blue Mountains only (`mildWest`, fading over 40 km at `mildEdge`), so north Eriador
  stays as cold as the Third Age has it.
- **Hand-placed points belong to a sheet.** The client's own points (Cirith Ungol's tower and cleft, the Morannon's
  Harad Road, the Morgul Pass, the Stairs, Sauron's Road, the Eagles' Eyrie in `heroes.js`; the Rammas Echor in
  `walls.js`; the Leaguer of Angband) are scene km measured on the Third Age's sheet, or the First Age's. On another
  sheet they landed hundreds of miles off: here the Harad Road and the Morgul roads drew a long thin line in the sea
  south of Beleriand. `onSheet(meta, from)` moves them by the difference of the two sheets' origins
  (`meta.origin_km`): a sheet's x is km east of its origin and z km south of it, so this is a plain shift. A new
  hand-placed point is written in one sheet's km and goes through `onSheet`.
- **Not yet:** Harad and the south (nothing is drawn south of Umbar but the land's edge), the East Sea and the Dark
  Land of Tolkien's sketch (past the grid's east edge), the Lamps and Almaren of the Spring of Arda, the Enchanted
  Isles.

### In the client: a land with no Sun

- **The light is the Trees'.** No Sun or Moon rises in a `YT` atlas (`sky-cycle.js`, `treesLook`). The clock's 24
  hours are the Valar's day of twelve: Laurelin full at the clock's noon, Telperion at its midnight, the minglings at 6
  and 18. How much light a place has is `treeLightAt`: all of it west of the Pelóri, a beam through the Calacirya that
  widens and fails over the bay, a twilight round the pass's mouth, starlight elsewhere (and in an atlas dated after
  YT 1495, when the Trees are dead, starlight everywhere). The scene has one light, so its direction is from the Trees toward the place
  in view: the Pelóri then shadow Eldamar on either side of the pass by themselves, as the text has it.
- **One light, many places.** A view drawn far back holds Valinor and the dark sea together; it is lit as Valinor
  (`treesLight.wide`), or the whole realm went dark whenever the middle of the screen was over water. But only while
  the view is still about Aman: `wide` fails between 900 and 1,900 km east of the pass, or Middle-earth at mid zoom
  was lit as Valinor is. The beam through the Calacirya likewise ends over the sea (1,100 km), not at the map's edge.
- **Under starlight, dark things want a little light of their own.** The ground reads well by starlight; dark rock
  and dark leaves on the pieces did not (Utumno, Menegroth's hill and every wood were black shapes). `starLift`
  (`tree-shine.js`) gives pieces and trees back a share of their own colour, cool, most on what faces the sky, only
  where the Trees' light does not reach (`shine.star`). Raising the scene's ambient light instead washed out the
  ground long before the pieces could be read.
- **Starlight must be readable.** It is the whole of the day in Araman, Avathar and after the Darkening: brighter
  than the other Ages' moonless night, or the pieces there were black on black.
- **A shader's `pow` of a number a hair under zero is NaN**, and bloom spreads one NaN pixel over the frame (the
  Trees' glow in the sky did it: the screen went black on turning the view). Clamp first, and cube by multiplying.
- **What belongs to another Age must be asked where it lives, not where it is on the map.** The mûmakil's rule was a
  latitude; Aman lies at Harad's latitude, and had a herd. The weather of the Outer Lands (storms, long rain) is held
  back under the Trees by the same light (`weather.js`).
- **The light close by is added to the shaders, not a second light.** The scene's one light cannot show the Trees
  lighting the mound and the plain about them, and they stand in their own crowns' shadow. `tree-shine.js` adds a pool
  of silver and of gold to what the ground, the pieces and the woods already show (`shineOn`): strong under the
  boughs and dappled there, failing over some forty kilometres, each as bright as its Tree is in flower. Three
  lessons. A surface's colour times a coloured light only made the grass a brighter green: a share is given back
  uncoloured (the `sheen`), and then the grass is silvered or gilded. The pool must be steep (`NEAR`) to be seen at
  all against a land already lit, with a fainter wide one for the country about. And it is switched on (`shine.on`)
  before any material is built, so that no other atlas pays for it.
