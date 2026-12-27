# Ardacarta

**Open the map: [ardacarta.com](https://ardacarta.com)** · [en français](https://ardacarta.com/fr/) · the film [Arda and our Earth](https://ardacarta.com/earth)

[![Ardacarta: Middle-earth in the Third Age, in 3D](https://ardacarta.com/pages/img/middle-earth-map-3d-third-age.jpg)](https://ardacarta.com)

An open, explorable 3D map of Arda through the Ages: Valinor in the Years of the Trees, Beleriand in the First Age, Númenor in the Second, Middle-earth in the Third. Built so that anyone (a family with kids, a Tolkien scholar, a GIS nerd, a 3D modeller) can fly over it, click a place to learn about it, and help make it better.

Created by Nathan Rudman, with contributions from everyone listed in the git history.

> **Unofficial, free, non-commercial fan project.** Not affiliated with, sponsored or approved by the Tolkien Estate, the Tolkien Trust, HarperCollins, Middle-earth Enterprises or Warner Bros. The map is drawn from the texts, never traced from a published map. Tolkien's works, names and maps belong to their owners, and our licences cover only the original work contributed here. Rights holders: see [`NOTICE.md`](NOTICE.md) to request a change or removal.

## The idea in one picture

```
 data/sources/  (edited by people, reviewed in pull requests)
   land/  relief/  hydro/  cover/  places/   ← vector GeoJSON, every feature dated and sourced
   reference/  timeline · biomes · rock types · place types · coordinate system
        │
        ▼  python -m pipeline.build --all      (deterministic: same sources → same map)
 build/  (generated, never edited by hand)
   elevation · temperature · precipitation · biome   ← numeric layers per age
   tiles/terrain (3D)  tiles/natural  tiles/biome    ← web map tiles per age
        │
        ▼
 web/   MapLibre 3D viewer: age switcher, click a place, wiki text from Tolkien Gateway
```

**The map you see is never drawn directly.** It is compiled from data layers that describe the world: where the land is, where ridges and peaks rise, where rivers run, what grows where, and when each of those was true. If something is wrong ("this region should be drier", "Bree is too far east"), you fix the *source* and the whole map rebuilds consistently. If we find a better terrain algorithm in five years, we rerun it on the same sources.

## Try it

Requirements: Python 3.11+ with `numpy`, `scipy`, `pillow`, `shapely`, `numba` (see `requirements.txt`). No GDAL needed.

```bash
pip install -r requirements.txt
python -m pipeline.build --all          # ~1.5 min a date: every epoch's snapshot (with map tiles: longer)
python -m http.server 8000              # from the repository root
# open http://localhost:8000/web/
```

Quick iteration: `python -m pipeline.build --when "TA 3018" --zoom 6` (coarser, ~20 s).

### The atlas and 3D client (premium experience, in progress)

```bash
python -m pipeline.atlas third-age      # a few minutes from nothing; cached snapshots and terrain are reused
python -m pipeline.atlas all            # every map, every date (~18 min from nothing on a 20-core laptop)
```

Open http://127.0.0.1:5173/atlas.html: a game-like, old-style atlas of the Third Age.
- Parchment, inked coasts with engraved ripple lines, hachured relief and calligraphic names.
- Forest tokens: Mirkwood dark, Lothlórien golden.
- An era seal to switch between TA 2941 and TA 3018.
- "Explore in 3D" flies you down into a detailed region; "◂ Atlas" brings you back.


```bash
python -m pipeline.region erebor        # ~3.5 min: 38 m terrain with erosion, masks, trees, 420 km context ring
cd client && npm install && npm run dev # open http://127.0.0.1:5173/  (needs WebGPU: recent Chrome/Edge)
```

three.js r187 with WebGPU:
- Data-driven ground materials and a physically based sky with clouds and time of day.
- Cascaded shadows and reflective lakes.
- Habitat-driven vegetation and ruined or intact buildings that follow the era switch (The Hobbit, TA 2941, or The Lord of the Rings, TA 3018).
- Place labels that open Tolkien Gateway text.

### The website (ardacarta.com)

`cd client && npm run deploy` builds the client, stages `client/site/` (`scripts/stage-site.mjs`) and uploads it to Cloudflare Pages.
Staging also writes the site's own pages (`scripts/build-pages.mjs`): the home page, one page about Middle-earth itself (`/middle-earth/`, `/fr/terre-du-milieu/`: what most people search for), one page of the stories (`/stories/`, `/fr/recits/`: every journey, battle and age of realms with its stops, and a year of days from `src/atlas/play/calendar.js`) and one page about each map, in English (`/`, `/maps/<atlas>/`) and French (`/fr/`, `/fr/cartes/<slug>/`). These pages are plain HTML for readers and search engines, with `sitemap.xml` and `robots.txt`. Their text is in `client/pages/content.mjs`; their lists of places, dates and journeys come from the maps' data.
Their pictures (`client/pages/img/`, named and described in `PICTURES` and `FILM` in `content.mjs`: each map whole, close-ups of its best-known places, a still of the film) are taken from the running map with `node scripts/shoot-pages.mjs http://127.0.0.1:<port> [atlas | hub | stories | closeups | film | <place> ...]`. Retake them when a map changes a lot. The sitemap lists every page's pictures. Staging also gives the film its own two addresses, `/earth` and `/fr/terre` (the built `earth.html` with each language's title, description and static words: `filmPages`), and writes `/_redirects`, which sends a picture's former address to its present one.
The 3D map is at `/atlas` (`?atlas=first-age&when=fa-450&place=gondolin&lang=fr` opens a map, a date and a place's card, and so does the same after a `#`, which is what the site's pages link to: a search engine crawls every `?` address as a page of its own and none after a `#`; `&journey=`, `&battle=` or `&realms=<name>&stop=<n>` opens a story at one of its moments, `&stars=1` the night sky, `&game=easy`, `&from=<place>&to=<place>`, `&kids=1` or `&film=1` the things to play and make (docs/PLAY.md), `&view=...&hour=...&day=...` a view), and the Lonely Mountain close-up is at `/region.html`.
The share button (`src/atlas/share.js`) makes these links for whatever is on the screen, with a postcard: the view in a parchment frame, drawn on the visitor's own device and sent nowhere until they share it.

Every 3D model is generated procedurally in Blender, with no downloaded assets:

```bash
"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b --factory-startup -P tools/blender/make_vegetation.py -- --out client/src/assets/models/veg
"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b --factory-startup -P tools/blender/make_architecture.py -- --out client/src/assets/models/arch --image-format WEBP
```

The dev server serves `build/` directly; a production build needs a proper data host first (PMTiles/R2 on the roadmap).

## What's here (v0)

| | |
|---|---|
| **Timeline** | Ages converted to one absolute year count, so features from any age share one slider (`data/reference/timeline.json`). |
| **Coordinate system** | One planar grid for all ages, stored as GeoJSON that opens directly in QGIS, geojson.io and GitHub's map preview (`docs/DATA-MODEL.md`). |
| **Sources** | A first **sketch** of all three ages: 6 land outlines, 52 relief features, 25 rivers/lakes, 43 land-cover areas, 71 places. Positions come from distances and directions in the texts, *not* from tracing published maps. |
| **Pipeline** | Terrain compiler (ridges → mountains, rivers carved so water runs downhill, coasts roughened), climate model (Tolkien's own latitude anchoring + westerly rain + rain shadows; the lingering cold of Morgoth in the north, a dry belt from the Mouths of Anduin to the deserts of Harad), biome derivation with contributor overrides, web tiles. |
| **Data inspector** | A functional (not pretty) web viewer for checking the data: 3D terrain, age switcher, landscape/land-type views, place cards with text live from Tolkien Gateway (CC BY-SA 4.0) and links back to it. The premium 3D experience is a separate client to come, built on the same layers. |

## Where this is going

1. **Better geometry**: refine the sketch against the texts, region by region (each ~100-mile "chunk" can be claimed and reviewed).
2. **Better terrain**: erosion simulation, then ML detail synthesis, both reproducible from the same sources.
3. **Zoom closer**: high-resolution regional builds (the Shire, Erebor, Minas Tirith).
4. **3D models**: community glTF models of places, dated by age.
5. **Walk mode**: step down into a place and walk around.
6. **Events**: battles, journeys and the story on the map, through time.

See `docs/ROADMAP.md`, `docs/DATA-MODEL.md`, `docs/TERRAIN.md` (how the terrain is shaped, for every age), `docs/PERFORMANCE.md` (keeping the atlas light enough for a phone), and the research behind the choices in `docs/research/2026-11-landscape.md`.

## Contributing

Read `CONTRIBUTING.md`. The two golden rules: **cite the text** for anything you add, and **never trace a published map** (Tolkien's, Christopher Tolkien's, Fonstad's, or any film or game map).

## Licences

- Code (`pipeline/`, `tools/`, `web/`, `client/` except its assets): MIT, see `LICENSE`.
- Data we create (`data/`): CC BY-SA 4.0, see `LICENSE-DATA.md`.
- 3D models and textures (`client/src/assets/`): CC BY-NC-SA 4.0, non-commercial, see `LICENSE-ASSETS.md`. Textures are adapted from CC0 scans by Poly Haven and ambientCG.
- Place summaries shown from Tolkien Gateway: short extracts, CC BY-SA 4.0 by its contributors, credited and linked in the viewer. Quoted passages and verse are left out.

Credit: "Ardacarta by Nathan Rudman and contributors". Full notice, trademarks and removal requests: `NOTICE.md`.
