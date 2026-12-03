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
| Frames a second, moving / still | 30 / 15 | 60 / 30 | 60 / 30 |
| Terrain samples | every other (1.2 km) | all (611 m) | all |
| Ground texture sets | 512 px | 1024 | 1024 |
| Miniature textures, painted map and masks | half size | full | full |
| Ground shader | one texture read a layer, lighter noise | full | full |
| Clouds | one layer, 3 octaves | 3 layers, 5 octaves | 3 layers, 5 octaves |
| Near woods | ~55% of the trees, shorter reach | 80% | all |
| Weather | off by default | on | on |

- Phones and devices reporting 4 GB of memory or less start on Light; others on Fine.
- The sky clock's **Detail** row changes the tier (the page reloads: terrain and textures are sized on load), and the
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

**Memory.** `atlas.renderer.info.memory` gives GPU textures and vertex buffers in bytes. `performance.memory` counts
garbage not yet collected, and pages kept in the back/forward cache: reloading the same tab makes the heap look larger
each time. Measure in a fresh tab.

**Against the old version.** Run the commit you started from in its own worktree on another port
(`git worktree add --detach ../ardacarta-base <commit>`, then link the main checkout's `build/` and
`client/node_modules` into it, `mklink /J` on Windows, and `npx vite --port 5196` from its `client/`). Compare the same
`?view=` with `?hour=14&pause&weather=clear` in both. Remove the links before removing the worktree. Look at several kinds of ground, not one: Rivendell (falls, lawns), Hobbiton at night (lit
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
