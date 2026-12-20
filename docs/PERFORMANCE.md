# Keeping the atlas light

The atlas must open fast and run on a phone without the browser killing the tab. A phone's browser gives a page a few
hundred MB before it does; on 2 December 2026 the atlas used ~1.5 GB of GPU textures and 1.5–2 GB of JavaScript memory,
took 11–15 s to open and kept the GPU busy every frame even with nothing moving. This page records how that was brought
down and the rules that keep it down. Read it before adding a system that draws every frame, a new kind of miniature,
a big texture or a loader.

## The budget: `client/src/atlas/quality.js`

Every system reads its budget from one place. Three tiers:

| | Light (`low`) | Medium | Fine (`high`) |
|---|---|---|---|
| Pixel ratio (most device pixels per CSS pixel) | 1 | 1.25 | 1.5 |
| Sun shadows (cascades) | none | 2 at 1024 | 3 at 2048 |
| Bloom, tilt-shift blur | off | bloom | both |
| Frames a second, moving / still | 60 (30 if it cannot keep up) / 15 | 60 / 30 | 60 / 30 |
| Terrain samples | every other (1.2 km) | all (611 m) | all |
| Ground texture sets | 512 px | 1024 | 1024 |
| Miniature textures, painted map and masks | half size | full | full |
| Ground shader | one texture read a layer, lighter noise | full | full |
| Clouds | one layer, 3 octaves | 3 layers, 5 octaves | 3 layers, 5 octaves |
| Near woods | ~55% of the trees, shorter reach | 80% | all |
| Weather | off by default | on | on |

- Phones and devices reporting 4 GB of memory or less start on Light; others on Fine.
- The menu's **Detail** row changes the tier (the page reloads: terrain and textures are sized on load), and the
  choice is kept in `localStorage`. `?quality=low|medium|high` overrides it for one visit.
- The weather row's **⊘** button switches the weather off (no rain, snow, storms, mist or rainbows, and the weather over
  the whole map is no longer worked out). Seasonal snow lying on the land stays: that is the season, not the weather.
  The choice is kept; `?weather=off` forces it off.
- Single features can be forced for testing: `?shadows=0..3`, `?bloom=0|1`, `?pr=1.25`, `?fps=60`, `?idlefps=60`,
  `?terrain=1|2`.

A new system that costs GPU time or memory should take its size from `quality` and do less on Light.

## Measuring

**Start-up.** `?timing` logs every load step with its time; the console always gets one `map open:` line. `?profile`
samples the page's thread during start-up with the JS Self-Profiling API (the dev server sends the `Document-Policy`
header it needs); `await window.__profile()` returns the functions with the most time. The sampler under-counts tight
loops: confirm a suspect with a direct `performance.now()` timing.

**Per frame.** `window.__prof = {}` in the console collects milliseconds per section of the frame loop
(`terrain`, `forest`, `labels`, `render`...) and a frame count.

**GPU time.** `?gputime` with `window.__gpuT = { ms: 0, n: 0 }` collects GPU timestamps. *Beware:* a laptop GPU lowers
its clock when the load drops, so GPU milliseconds per frame stay roughly constant (~11 ms here) whatever you remove.
Compare **throughput** instead: stop the animation loop and render frames back to back, then wait for the GPU.

```js
// in the console (window.atlas exposes the pipeline and the renderer)
const A = atlas, R = A.renderer, loop = R._animation._animationLoop, dev = R.backend.device, nf = R._nodes.nodeFrame;
R.setAnimationLoop(null); await dev.queue.onSubmittedWorkDone();
const t = performance.now();
for (let i = 0; i < 60; i++) { nf.update(); A.pipeline.render(); }   // (nf.update: the scene pass renders once per frame id)
await dev.queue.onSubmittedWorkDone();
console.log(((performance.now() - t) / 60).toFixed(1), "ms a frame"); R.setAnimationLoop(loop);
```

To find what costs, hide one thing at a time and measure again (`A.terrain.mesh.visible = false`...). Hiding a light
forces every shader to rebuild: leave the lights alone.

**Shaders, from cold.** Chrome keeps compiled shaders, so a second load hides what a first visit pays. To measure a
first visit, append a random comment to every shader as the page starts (in the console right after navigating):
`const D = GPUDevice.prototype, f = D.createShaderModule, t = Math.random(); D.createShaderModule = function (d) { return f.call(this, { ...d, code: d.code + "
// " + t }); };`
The map is open when frames come again, not when `map open` was logged before 4 December: record the gaps between
`requestAnimationFrame` callbacks. *Beware:* a tab whose window is hidden gets about one frame a second, so record
inside one long-running console command (or with the tab in front), never across idle minutes.

**Memory.** `atlas.renderer.info.memory` gives GPU textures and vertex buffers in bytes. `performance.memory` counts
garbage not yet collected, and pages kept in the back/forward cache: reloading the same tab makes the heap look larger
each time. Measure in a fresh tab.

**Against the old version.** Run the commit you started from in its own worktree on another port
(`git worktree add --detach ../ardacarta-base <commit>`, then link the main checkout's `build/` and
`client/node_modules` into it, `mklink /J` on Windows, and `npx vite --port 5196` from its `client/`). Compare the same
`?view=` with `?hour=14&pause&weather=clear` in both. Remove the links before removing the worktree. Two traps when
working in a worktree: write the dev server's log outside `build/` (it is Vite's public folder: every line written
there reloads the page), and bring the branch up to main before blaming your own change for what you see (a branch cut
one commit before a fix shows the bug the fix cured). Look at several kinds of ground, not one: Rivendell (falls, lawns), Hobbiton at night (lit
windows), Rauros (lake cut), **Mordor's ash plains** (`?view=600,70,440,650,0,380`) and a mountain close-up.

## The rules

1. **Never `DynamicDrawUsage`.** In three.js's WebGPU renderer (r187) a buffer marked so is uploaded *whole at every
   draw of every pass*, shadow cascades included. The near woods' 26,000-tree buffers took 2 s of every 3 on the page's
   thread. Bump `needsUpdate` with `addUpdateRange` when the data changes instead.
2. **Share node graphs and materials.** three.js counts each node's own id in a material's cache key, so look-alike
   materials built from their own nodes are each compiled on their own (251 piece materials, 8 s of shader building).
   Build a graph once per kind of material and share material instances; read numbers that differ per piece with
   `reference("userData.x", type)` (no object: it reads the mesh being drawn). See `edgeFaded` in `settlements.js`.
3. **Opaque pieces cast plain shadows.** three.js wraps every material's colour graph into a shadow graph of its own;
   `material.userData.plainShadow` (patched in `main.js`) skips that.
4. **Don't compute what doesn't show.** A full-screen layer faded to nothing still runs its shader (the clouds cost 6 ms
   at the overview with their fade at zero): hide it. In a shader, put costly noise behind `If(weight > 0)` where the
   weight is often zero (fresh snow, ash, blight, cinders, the clouds' shadow, the parting over the view's focus).
5. **Share textures between files.** The Blender kits embed the same textures in every piece; `gltf-shared.js` keys them
   by their bytes (501 textures → 77, −600 MB of GPU memory). Any new loader of miniatures goes through it.
6. **Heavy start-up work goes to workers** (`normals.worker.js`, `texture-sets.worker.js`), alongside the downloads.
   Vite bundles a worker only when `new URL("./x.worker.js", import.meta.url)` is written inside `new Worker(...)`.
7. **Let go of CPU copies once they are on the GPU.** Data textures: `releaseAfterUpload` (`data.js`). Piece geometry:
   `settlements.releaseCpu()` after the background compile (which uploads every buffer); clicks then test lean copies.
   three.js still reads an array's *type* for vertex and index formats: replace data with an empty array of the same
   type, never `null`, and keep index arrays.
8. **Fetch only what the map uses**, and drop the cached download once parsed (`forgetBuffer`).
9. **Draw only when it shows.** The frame loop draws at most `quality.fps`, and `quality.idleFps` once the view has been
   still for 1.5 s; any input wakes it at once.
10. **Bake what changes slowly.** The ground's noise fields that vary over kilometres (the border warp, the broad
    light and shade, the hue drift, the fields' warp, the open country's patches) are rendered once at load into one
    texture (`bakeMacro` in `ground-material.js`), with a tile of cells for the copses and forest crowns and a copy of
    Mordor's mask beside them. Some twenty gradient noises a pixel became three texture reads. A fragment stage has
    only **16 samplers**: add panels to that texture rather than new textures.
11. **Branches that skip work must skip a lot.** Skipping a photo layer's faded rung paid (a third of pixels need one);
    skipping a triplanar projection under 2% weight measured *slower* (13.0 → 14.4 ms). Measure each one.
12. **Keep the photo layers' offset noise a gradient noise.** Value noises there, hashed or baked, banded and softened
    the photo across slopes (Rivendell's falls are a good place to look).
13. **Check every "same result" optimisation against the ash plains.** Merging the ground's albedo and roughness stacks
    into one vec4 stack should have given the same image; it made the ground lighter (2 December, reverted 3 December).
    Done again on 4 December as `vec4(l.albedo, l.rough)` per layer (the albedo with its lift and DIM, the roughness
    as it was), it matches to JPEG noise at the ash plains (mean difference 0.2 of 255).
14. **No shader is built while a frame waits for it.** three.js creates a pipeline it has not seen synchronously, and
    Chrome's GPU process then compiles each such pipeline in turn on its own main thread when the frame is drawn:
    nothing is drawn meanwhile. `asyncPipelines` in `main.js` makes every one asynchronous (compiled in parallel,
    off that thread; the object is left out of frames until it is ready).
15. **Compile for the target the map is drawn into.** `compileAsync` builds for whatever render target is set, by
    default three.js's own frame buffer; the map is drawn into the post-processing's scene pass. `compileForMap`
    sets a copy of the pass's target (the same formats and colour space). Compiled the default way, the warm-up built
    a copy of every shader that was never used.
16. **Big shaders cost a first visit dearly.** Cold, a laptop's driver took ~15 s for the 330 KB ground shader, 7 s
    for its shadow pass, ~1 s for each miniature material. Opaque materials cast their shape only (`main.js`
    patches `_getShadowNodes`); the map opens on a lighter ground (`groundMaterial(..., { flat: true })`) while the
    full one builds behind it.
17. **A whole-sheet map is paid for on the widest sheet.** Anything sized by the land grid (a texture, a canvas, a
    scan) costs four times the Third Age's on the all-ages map. Draw or scan only where the thing is (Mordor's box, the
    coast's cells), keep one byte where one is read, and halve it on Light.
18. **Pack vertex data four wide.** Normals and colours of the miniatures go through `compactGeometry`; a 3-wide
    8/16-bit attribute is padded by three.js on upload, a vertex at a time.
19. **Look at a cheaper path from afar, moving, before calling it the same.** The Light ground's one read blended
    the photo's scale and drew swimming fans of stripes; the pieces stood on the land's own height while the coarse
    ground from afar buried them. Neither shows in a still close-up.

## The second round (3 December 2026, later)

Throughput, Fine, against the pushed version (ff8abe9) in the same tab, fresh loads, back to back. The views:
overview `-16,1400,1009,-16,0,-241`, 520 km `-96,350,-80,-96,0,-480`, Rivendell `-96,40,-470,-96,3,-506`.

| | Overview | 520 km | Rivendell |
|---|---|---|---|
| Fine, before | 20.5 | 23.7 | 15.2 |
| Fine, after | 9.4 | 11.3 | 8.7 |
| Light, before | 6.6 | 7.3 | 5.0 |
| Light, after | 6.0 | 3.7 | 3.0 |

What did it: the baked slow noise (above); Mordor's noise only in a box about Mordor (it ran over the whole map);
the shore, meadow and canopy noise only where they show; the copses' and crowns' Worley noise from the baked tile;
the near relief's full sum only on rocky ground; the snow's fine breakup only within 80 km; a photo layer's faded
rung not read; the clouds' sun-side density at three octaves and only where there is cloud (fair weather still has
a few, so the layers cannot be hidden); piece meshes whose pieces have all stepped aside not drawn.

**Note:** a laptop GPU's clock drifts over a session, by up to 30%. Compare against a baseline in the same tab,
loaded fresh, back to back, never against numbers from an hour before.

**Still open:** the overview is bound by the page's thread (~9 ms Fine, ~6 ms Light): the miniature pieces are
~190 draws at ~25 µs each. Merging them per material (43 materials) needs their per-piece values (`pieceValues`) in
a per-instance data texture. Close in, the photo layers and the near relief are most of what is left of the ground.

## The phones (3 December 2026, evening)

The owner's word: desktops with a GPU run fine; the work is for phones, the Light tier. There the page's thread is
the limit from afar (a phone's CPU is several times slower than the laptop's), and the GPU's vertex load close in.

| Light, laptop | Overview | 520 km | Rivendell |
|---|---|---|---|
| ms a frame, before the day | 6.6 | 7.3 | 5.0 |
| ms a frame, now | 2.8 | 2.8 | 2.6 |
| page's thread, ms a frame (before → now) | 6.3 → 2.1 | 2.3 → 1.8 | 1.2 → 1.1 |
| draw calls (before → now) | 287 → 145 | | |

- **The hero pieces merged per material** (`mergeHeroes` in `settlements.js`, Light only; `?merge=0|1` to compare):
  212 meshes, one draw each, became 25. Each hero is laid into its material's mesh rotated about its own pivot; its
  growth and the numbers its graph reads (`pieceValues`) come from a data texture by the row in its `pid` attribute.
  Merged, every hero's triangles are drawn wherever it is (~550,000), so they are used only from afar (beyond 800 km);
  closer, the original instanced meshes come back, frustum-culled. The originals also serve clicks and the night
  lights.
- **The far forest's tiles** 1,400 km on Light (700 elsewhere): ~60 draws from afar became ~20.
- **The far trees barest on Light**: one crown lump and a three-sided stick (the conifers two tiers), a third wider
  apart and larger; the far forest drew ~35,000 trees at ~500 vertices each at 520 km, ~17 million vertices a frame.
- **The near woods**: light pieces from 120 km on Light (220 elsewhere), and 45% of the trees (was 55%).

Still to do for phones: the effects (25 draws from afar, plumes, flocks and fleets each their own), and the near woods'
detailed trees close in (~1.5 million triangles).

## Opening and moving (4 December 2026)

The owner: loading and moving slow, slower than the day before. Measured on the site and on the laptop with Chrome's
shader cache made cold (see Measuring):

- The site downloaded 58 MB before the first frame (24 MB of terrain, 28 MB of miniatures). 23.5 s to the first
  frame on the laptop's connection; 20.5 s the day before (the new miniatures are larger).
- `map open` was logged when the first frame was *submitted*. Its ~50 pipelines were then compiled one after another
  in the GPU process with nothing drawn: Fine logged 15.4 s and showed the map at ~41 s; Light logged 11.1 s and
  froze again until ~35 s. Moving the view in the next minute froze it for seconds at a time (6.4 s measured) as each
  shader not yet built came into view.
- The warm-up compiled for the wrong render target (rule 15): 17-27 s of background work for shaders never used.

What changed:

- **The opening.** Every pipeline is built asynchronously (rule 14). The opening screen stays up until two frames
  are drawn with nothing essential pending (the land, the sea, the sky, the screen's passes; the miniatures, woods,
  herds and weather come in as their shaders are ready, `?waitall` waits for them too).
- **The ground's shader.** One stack for the albedo and the roughness, each photo laid twice in the stack (the sand,
  the farmland, the scree; the barren land is the steppe's photo) built once: 332 KB → 200 KB, 254 → 154 texture
  reads, ~15 s → ~10 s to compile cold. Its shadow pass (176 KB, 7 s) is gone (shape only). The map opens on the
  `flat` ground (each photo by its average colour, the distance fixed at 1800 km so the compiler drops all that
  shows only close in) and the full ground replaces it when built (`fullGround`, ~7-10 s later, `?ground=full|flat`).
- **The warm-up** compiles the rest for the scene pass's target, in ~1-2 s, and nothing freezes after the opening.
- **The page's thread.** Mordor's realm texture drawn at half size (1.2 s → 0.3 s); the herds' search looks its places
  up once (it scanned every place 40,000 times a kind).
- **The downloads** (`scripts/stage-site.mjs`): the miniatures packed as "glbq" (`scripts/pack-glb.mjs`,
  `src/glbq.js`; vertices in triangle order, floats as 12-16-bit steps over each part's own range, indices as steps
  back, every image once in `/assets/tex/`): all ages 59 MB → 29 MB, the Third Age's 28 MB → 13.5 MB. The terrain
  predicted from three neighbours ("grad16"): 24 → 21 MB; the Light tier fetches a half-size copy, 6.5 MB.
  `node scripts/check-glbq.mjs` packs and unpacks every piece and compares each triangle (worst 1.2e-4 of a part's
  extent; texture coordinates spread over more than four repeats are kept exact).

| Laptop, Chrome, cold shaders | Map shown | Frames drawn in its first 42 s | Freezes after |
|---|---|---|---|
| Fine, before | ~41 s | 63 | 25 s gap, then seconds-long stalls moving |
| Light, before | ~35 s (logged 11 s) | 489 | 16 s and 6.5 s gaps |
| Fine, after (built site) | ~12 s | 2,118 | none |
| Light, after (built site) | ~13.5 s | ~1,900 | none |

Downloads before the map opens (the site): Fine 58 → 40 MB, Light 58 → 27 MB.

**The second pass, the same day.** What still stood between the page and the map, cold: the opening ground 4.4 s,
the sea 3.1 s, the lakes 2.5 s, the screen's output pass 1.7 s, the rivers 0.9 s.

- **The water opens calm** (`buildOcean`, `buildLakes`, `buildRivers` with `{ opening: true }`): its colour by depth,
  the glint, the pack ice as a sheen; no waves, breakers, surf, caustics or rain, all under a pixel from the opening
  height. The whole materials are swapped in after (`userData.full()`).
- **The opening ground's noises are a cheap value noise** (`CHEAP` in `ground-material.js`): ~100 gradient noises once
  inlined, 4.4 s → 1.8 s.
- (Tried and dropped: opening without the anti-aliasing pass, ~1.7 s cold, and swapping a precompiled spare
  `RenderPipeline` in after. Set on the old pipeline its shaders were built again; the spare itself could not be
  shown to update its scene pass reliably. The output pass builds alongside the rest.)
- **One gather for all of it.** three.js's `compileAsync` cannot run twice at once (they share its precompilation
  state): the whole ground and water are set on one mesh each for the warm-up's single gather, and swapped in after.
- **Waves by screen slope** (`slopeNormal` in `water-look.js`): the sea's, the lakes' and the miniatures' ripples
  take their tilt from the screen derivatives of one reading of their height, not from two more readings of every
  layer: a third of the noise. The miniatures' materials 1.3 → 0.67 s each; the sea matches the old waves in colour
  and contrast to the decimal (`?waves=steps` shows the old ones). Not for the ground's close-in relief: it is
  worked out inside branches, where WGSL allows no derivatives.

| Laptop, Chrome, cold shaders | Map shown | All built |
|---|---|---|
| Fine, 3 December | ~41 s | over a minute, freezing |
| Fine, now | 8.1 s | 18.9 s, no freezes |
| Light, 3 December | ~35 s | over a minute, freezing |
| Light, now | 7.1 s | 15 s, no freezes |

**Still open:** the whole ground is the longest build left (6.9 s on Light, ~10 s on Fine, in the background); on Fine
every lit material carries the three shadow cascades (~1 s a material).

## Moving (4 December 2026, night)

Once the map is in, measured with four scripted moves of 6 s each (a fast pan over the whole map, a zoom from the
overview to Rivendell, a low pan across the land, an orbit round Minas Tirith), counting the frames actually drawn:

- The page's thread is the limit: three.js spends ~50 µs of it per draw. Fine drew ~335 objects a frame from afar
  (150 of them miniature meshes) and ~285 close in (~140 miniatures drawn again into the shadow cascades); 8.5-13.6 ms
  of the 16.7 a frame at 60.
- The Light tier was held at 30 frames a second while moving (quality.js), 4-5 ms of work a frame on the laptop.
- The resolution dropped while moving and rose when still: every switch resizes the post-processing's targets, a
  hitch at each start and stop (39 ms first frames, 72 ms worst), and it spares nothing when the GPU is not the limit.

What changed:

- **The miniatures merged from afar on every tier** (`mergeHeroes`, was Light only): 207 meshes in 25 draws.
- **Rivers, lakes and roads one mesh per material** (`mergeByMaterial` in `main.js`): ~45 draws were one a river.
- **Miniature shadows only near the view** (`settlements.js`): within 2.5 view distances of the focus, at least
  120 km; the kits (one mesh for every place) keep theirs.
- **The pace** (`pace` in `main.js`): every tier moves at up to 60 frames a second; after a second of frames 30% slower
  than that, it settles at a steady 30 (a ragged 40 judders more than an even 30) and tries 60 again 20 s later if
  the page's work leaves room.
- **Lower resolution while moving only when the GPU is the limit** (frames slow with the page's own work well inside
  them), decided once a visit; `?movepr=1` forces it.
- **The controls' damping per second, not per frame**: a drag glides the same at 30 frames a second as at 60.

| Laptop, Chrome, frames drawn a second (95% of frames within) | Pan from afar | Zoom in | Low pan | Orbit |
|---|---|---|---|---|
| Light, before | 30 (35 ms) | 29.5 (43) | 30 (36) | 29.8 (38) |
| Light, after | 59.2 (18 ms) | 58.2 (25) | 60 (19) | 59.2 (19) |
| Fine, before | 53.5 (30 ms) | 48 (38) | 57.2 (23) | 55.5 (29) |
| Fine, after | 56.2 (26 ms) | 53.7 (30) | 59.2 (19) | 57.5 (24) |

Page's thread per frame, Fine: 13.6 → 8.4 ms from afar, 8.5 → 6.4 ms low.

**Measuring tip:** a frozen picture in a screenshot is real until proved otherwise. On 2026-12-04 it was put down to
"stale screenshots" and shipped: the frames were going into the warm-up's 4×4 target (three.js's background compile
had left it set), so the screen kept its last picture while only the names moved. Move the camera, screenshot, and
check `renderer.getRenderTarget()` is `null` before blaming the tab. The frame loop now resets it every frame.

## The wide sheets (5 December 2026)

The Years of the Trees and the map of all the Ages are sheets 8,300 km wide (6,791 × 3,199 cells at 1.2 km) with
every Age's miniatures on them (410 hero meshes on the all-ages map, twice the Third Age's). On the Light tier the
all-ages map held 771 MB of GPU memory, far past what a phone allows. Laptop, Chrome, Light, counted after the
background build (`renderer.info.memory`; counted earlier, it misses what the warm-up uploads):

| Light | GPU textures | Vertex buffers | Together |
|---|---|---|---|
| All the Ages, before | 373 MB | 398 MB | 771 MB |
| All the Ages, after | 308 MB | 269 MB | 577 MB |
| Third Age, before | 273 MB | 217 MB | 490 MB |
| Third Age, after | 253 MB | 155 MB | 408 MB |

- **The merged miniatures simplified** (`clustered` in `settlements.js`). The merged copy (drawn only beyond 800 km,
  where a piece is a few dozen pixels across) held every triangle of every hero: 1.19 million on the all-ages map,
  159 MB, on top of the originals. Vertex clustering on a 48-cell grid across each piece: 0.55 million (the Third
  Age's 565k → 272k), no difference to see from afar; the triangles drawn a frame from afar 2.07 → 1.41 million.
  `?lod=0` merges them whole.
- **Miniatures' normals and colours packed** (`compactGeometry` in `gltf-shared.js`): normals in a signed byte a
  component, colours in 16 bits, 44 bytes a vertex → 32. Written four wide by us: three.js pads 3-wide 8/16-bit
  attributes on upload one vertex at a time (`createAttribute`, a third of a second). `?pack=0` keeps the floats.
- **The pad ground's map at half size on Light** (`padGroundTexture`, each cell the most of its four), RGBA8 on the
  whole land grid: 87 MB on the widest sheet, nearly all of it empty.
- **The land-type map kept as one byte a cell** (`redPixels` in `data.js`): it was the decoded RGBA image, 87 MB of
  the page's memory on the widest sheet, three quarters never read.

The page's thread at the opening, all-ages map (on a phone several times longer):

| Step | Before | After |
|---|---|---|
| Pad ground and Mordor's map | 734 ms | 65 ms |
| Sea rocks | 1,245 ms | 146 ms |
| Lakes' scan | 482 ms | 251 ms |
| (new) packing, simplifying | | 119, 154 ms |

- Mordor's map is drawn and blurred over its outlines' box only, not the whole sheet four times.
- The pads' ragged margin works out its angle and sines only in the ring where they matter.
- The sea rocks visit only the grid columns of the coast field's near cells. Each point keeps its number, so the same
  1,378 rocks come out.
- The lakes' scan calls a cell sea without the bilinear height where all four samples are at or below sea level.

**Leaving the page lets go of the GPU** (`pagehide` in `main.js` destroys the device). Before that, a page that followed
another atlas page from the same site opened ~3 s later and built its background shaders in ~7 s, against
~0.6 s: the old page's device was still being torn down. Reloading the same sheet is now fast every time (3 runs of
3, against 0 of 3).

**Measuring traps found:** the first-frame and background times are bimodal (~0.6 s or ~7 s) with the page before
in the same tab: compare versions on the same sheet, each loaded twice, and read the second. A switch to another
sheet is still slow in both versions, most likely Chrome's shader cache not holding two sheets' pipelines.
`performance.memory` only falls when the garbage is collected, which a page cannot force: count what the code holds
instead.

**Still open:** the hero originals (154 MB on the all-ages map) are on the GPU wherever the view is; the first frame
after the labels (~3-4 s on the wide sheets: node graphs, pipelines); the switch between sheets.

## The phone report (5 December 2026, night)

On a phone, in production, the ground showed fans of stripes that swam as the view moved, and the miniatures were
missing (Minas Tirith, Pelargir, Angband). Neither was the phone's own fault.

- **The stripes: the Light ground blended the photo's scale, not two reads.** `layer()`'s one-read path laid the photo
  at `mix(sA, sB, f)`: a scale that changes across the screen stretches `p / scale` into fans, worse with the distance
  from the origin, moving with the camera. Each rung now keeps its own scale, and the second is read only where the two
  cross-fade (`guarded`): most pixels still read once.
- **The pieces: buried by the ground as drawn from afar.** The terrain's patches put their vertices `res * 2^level`
  apart: 1.2 km close in, ~20 km from the opening's height. A valley between hills fills in, and a piece on the
  land's own height is under it: Minas Tirith 3 km deep from 1000 km, Helm's Deep 11, Rivendell, Edoras and Isengard
  ~2. On every tier and every device, since the pieces stand on `heightAt`. `terrain.surfaceAt(x, z, camera)` gives the
  height the ground is drawn at there (the level `visit()` picks by distance, morphed toward the next as the vertex
  shader does), and each piece is raised to it (`settlements.update`; the merged copies through their data texture's
  row). Read again when the camera has moved by a hundredth of its distance: ~0.04 ms for 100 pieces on the laptop.
  *Still open:* the forests' raised canopy from afar (`forestLift`) can still cover a piece inside a wood.
- **A miniature whose shader will not build is drawn plain.** three.js logs a failed pipeline and leaves its object
  out of every frame, silently. `pipelineFailed` (`main.js`) gives the piece its file's own material
  (`settlements.fallBack`), and turns the merged copies off for the originals.

**On a device you cannot reach: `?diag`.** A panel over the map (`diag.js`): the browser, WebGPU or three.js's WebGL 2
fallback, the GPU and its limits, the tier, the pieces placed and those drawn plain, and every three.js warning and
error, GPU error, lost device and (WebGL) shader that would not link, with a Copy button. Ask for a screenshot of it.

**Seeing the map as other devices draw it:** `?webgl` (three.js's WebGL 2 fallback, a browser without WebGPU),
`?maxtex=16` (the texture slots most phones allow), `?nofeature=float32-filterable` (a GPU without these features).
On WebGL the opening can wait the full minute for one pipeline: three.js polls each compile once a frame until the
driver is done.

## Valinor's opening (20 December 2026)

The Years of the Trees felt slow to open. Laptop, Chrome, Light, the staged site served locally (`?timing`):

| Light | Data | Labels | First frame |
|---|---|---|---|
| Valinor, GPU driver's shader cache warm | 1.4 s | 3.5 s | 4.2 s |
| Third Age, warm | 1.2 s | 3.2 s | 3.8 s |
| Valinor, first run of a new build's shaders | 1.6 s | 3.8 s | 23.8 s |

- **Once the shaders are compiled, Valinor opens like the Third Age.** The slow first visit is the GPU driver
  compiling the pipelines (~20 s here, more on a phone), once per change to the shaders' text: Chrome keeps the
  compiled shaders for every site, so a new origin is not a cold test; only a new build of the shaders is.
- **What Valinor downloads on Light:** ~11 MB of map (half terrain 4.4 MB, paint 2.0, coast field 1.9, masks 1.6,
  trees 0.7, meta 0.5) and ~10 MB of miniatures (53 pieces; the Two Trees alone 1 MB). On a phone's network this is
  most of the wait before the shaders.

Changed:

- The terrain and the coast field start downloading at once: they waited for `meta.json` (half a megabyte) to learn
  the sheet's size (`data.js`).
- The trees' positions packed with `shuf32` (`packed.js`; stage-site): the float32 file's bytes regrouped by place
  before gzip, 1,435 KB → 688 KB on Valinor.
- The miniatures are fetched at `priority: "low"`, so the map's own data come first (`settlements.js`).
- The journey's corner map (`waymap.js`) downloaded the painted map a second time at every opening, 2 MB on Valinor;
  now only when a journey starts.

**Still open:** the miniatures far from the opening view could be fetched after the map is open (they are a third
of the bytes, but the merged copies, night lights, warm-up and labels expect them all at the start); a first visit
still waits for the shader compile.

## Where it stood (3 December 2026)

Laptop, Chrome, WebGPU; throughput in ms a frame at the overview / at 520 km / close over Rivendell.

| | Opening | Frame time | GPU textures |
|---|---|---|---|
| 2 December (before) | 11–15 s | 21.8 / 24.1 / 19.1 | 1,530 MB |
| Fine | ~4 s | 16.9 / 20.7 / 10.9 | 952 MB |
| Light | ~3 s | 5.6 / 5.9 / 4.2 | 264 MB |

On Light the frame loop also draws at most 30 frames a second, 15 when still, so the GPU does some 8× (moving) to 15×
(still) less work a second than before.

**Still open:** the overview on Light is bound by the page's thread (~5 ms a frame to submit ~360 draws: the 251
miniature meshes could be merged per material); the ground shader is most of Fine's GPU time; a first visit compiles
~116 GPU pipelines in the background (13 s with a cold driver cache); the miniatures' geometry is uncompressed float32
(meshopt with quantization would shrink the download, but WebGPU has no 3-component 8/16-bit vertex formats).
