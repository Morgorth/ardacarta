# Data model

Ardacarta separates **sources** (what people edit) from **derived layers** (what the pipeline computes). Only sources live in git. Everything in `build/` can be deleted and rebuilt.

## 1. Coordinates: the Arda Grid

- One planar coordinate system for every age, in metres, x east and y north. Arda was flat until the Downfall of Númenor, so a plane is canon for the early ages, not a simplification.
- Arda Grid metres are numerically equal to Web Mercator (EPSG:3857) metres. Source GeoJSON stores the matching **display longitude/latitude**, so files open unchanged in QGIS, geojson.io and GitHub's map preview. **These are not Earth coordinates.** Middle-earth sits near "0°, 0°".
- The core of the map (the Shire to Mordor) lies within ±12° of the display equator, so Web Mercator stretches it by less than 3%. The tile encoder corrects terrain heights for this.
- Distances measured in Earth-based tools (geojson.io, QGIS ellipsoidal measure) are slightly off. Use planar measurement in EPSG:3857.
- The modelling **domain** is a block of Web Mercator tiles (`data/reference/crs.json`). Rasters are built directly on the tile pixel grid, so tiling is slicing and no resampling happens. To extend the world, add tiles. Existing coordinates never move. (The domain was extended one tile west and one north in December 2026, for Aman.)
- **Latitude anchor** for climate and sun angle: Hobbiton is at the latitude of Oxford, 51.75° N (*Letters* 294: "If Hobbiton and Rivendell are taken (as intended) to be at about the latitude of Oxford, then Minas Tirith, 600 miles south, is at about the latitude of Florence").
- **Climate beyond the latitudes** (`pipeline/arda/climate.py`): the north is colder than its latitude, "the cold of Morgoth" lingering there (*LotR* Appendix A I, of the Lossoth of Forochel): north Eriador is cool, Angmar and the feet of the Grey Mountains taiga and tundra, Forodwaith beyond them an ice waste, its margin wandering in lobes. South of the Mouths of Anduin (the latitude of Troy, *Letters* 294) the air dries, to semi-desert by Umbar and desert in Harad. The client adds what the land types alone don't show from afar: a cool tint on the northern grass and a warm one on the southern, tundra snow in the hollows, pack ice on the northern sea (`ground-material.js`, `ocean.js`).
- **Mordor's realms** (`pipeline/atlas.py` `OUTLINES`, exported as `meta.outlines`): the cover polygons of Mordor, Gorgoroth and Nurn go to the client, which rasterises them into a soft mask (`data.js` `realmTexture`: R Mordor, G Gorgoroth, B Nurn, A Mordor blurred wide). The ground shader paints from it: dead ash-grey and dun land, the cinder plain of Gorgoroth with fissures glowing near Orodruin (dim until Orodruin bursts into flame again in TA 2954, Appendix B), Nurn's dark fields, the Ash Mountains and Mountains of Shadow grey high up. The polygons are sketches with straight sides, so the edge is read through a noise wander, wide on the open east where no mountains bound it. No trees grow inside, nor high on its mountains (`forest.js`).
- **Chunks**: z8 tiles (~97 miles across, close to the 100-mile squares of Tolkien's working maps) are the unit for review and, later, incremental rebuilds.

### Distances the map must honour (`data/checks/distances.json`)

Where the books give a distance (the Shire is forty leagues across; the Deeping-coomb is five leagues from the Fords of Isen; Moria is forty miles through), it is listed here with its source, and `python tools/check_distances.py` measures the map against it. Where the text gives none, a distance measured off Tolkien's own map scale may be listed, marked `map scale` and taken from Tolkien Gateway's text; we never measure or trace a published map ourselves. Run the check after moving anything.

## 2. Time

Dates in sources are written the way the books write them: `"TA 3019"`, `"SA 1697"`, `"FA 455"`, `"YT 1450"` (Years of the Trees, numbered as in the Annals of Aman; a bare `"YT"` still means "before everything"). The pipeline converts them to an absolute **YS** (Years of the Sun) count:

| Age | YS of year 1 | Length |
|---|---|---|
| Years of the Trees (YT) | −1499 | 1500 |
| First Age (FA) | 1 | 590 |
| Second Age (SA) | 591 | 3441 |
| Third Age (TA) | 4032 | 3021 |
| Fourth Age (FoA) | 7053 | — |

One more date stands outside the count: `"ALL"`, every Age at once, for the map of all the Ages. Each part of the
world is then shown at its own moment (`data/reference/all-ages.json`, `pipeline/arda/composite.py`, docs/TERRAIN.md).

A Year of the Trees is counted here as one year, so YT 1500 is the year before FA 1. (A Valian year was far longer than a year of the Sun; the count only has to keep the order of events.)

Every time-aware feature has a `valid` range, inclusive, where `null` means open-ended:

```json
"valid": {"from": "TA 1601", "to": null}
"valid": [{"from": "TA 1999", "to": "TA 2770"}, {"from": "TA 2941"}]
```

The list form covers places that were abandoned and later re-occupied (Erebor, Dale, Barad-dûr). Names change over time too: `"names": [{"name": "Minas Anor", "valid": {"from": "SA 3320", "to": "TA 2001"}}, {"name": "Minas Tirith", "valid": {"from": "TA 2002"}}]`. The map label is the current name flagged `"common": true` if there is one (Lake-town over Esgaroth), else the first current name without a `lang` (Rivendell over Imladris [Sindarin]), else the first.

**Epochs.** `timeline.json` defines *terrain epochs*, during which the land itself is stable: Valinor (the Years of the Trees), Beleriand (FA), Númenor (SA 1–3319) and Middle-earth (after the Downfall). It also lists *landscape changes* within an epoch, such as the burning of Ard-galen in FA 455 or Greenwood becoming Mirkwood in TA 1050. A snapshot can be built for any date.

## 3. Source layers (`data/sources/<layer>/*.geojson`)

One feature per line, sorted by id, so diffs stay readable. A layer may have several files: `v0-sketch.geojson` holds the first sketch of every age, `beleriand.geojson` holds the First Age's second pass (`tools/seed_beleriand.py`), `third-age.geojson` the Third Age's second pass (the delta of the Ethir Anduin, its land, mouths and fens; the Shire's woods), `numenor.geojson` the Second Age's island (`tools/seed_numenor.py`), `aman.geojson` the Blessed Realm of the Years of the Trees (`tools/seed_aman.py`), and `elder-days.geojson` the east and north of Middle-earth in those years: the Sea of Helcar and Cuiviénen, the Orocarni, the Iron Mountains' eastern run and Utumno (`tools/seed_elder_days.py`). Common properties:

| Property | Meaning |
|---|---|
| `id` | Stable, unique, `layer/slug`. Never reuse an id. |
| `kind` | What the feature is, within its layer (see below). |
| `valid` | Date range or list of ranges (see above). Omit if always present. |
| `sources` | Where this comes from: `"FR I-11"`, `"Silm: Of Beleriand and its Realms"`, `"LotR: Appendix B"`, `"Letters: 294"`. |
| `confidence` | `{"geometry": …, "dates": …}`, each one of `canon` (stated in the text), `inferred` (reasoned from the text), `sketch` (placeholder, approximate) or `speculative` (a guess). |
| `notes` | Free text: reasoning, open questions. |

| Layer | `kind` | Geometry | Key properties |
|---|---|---|---|
| `land` | `land` | Polygon | The dry land of an epoch. Coasts are roughened by ~9 km at build time. |
| `relief` | `ridge` | LineString | `crest_m`, `width_km` (half-width), `style` (`alpine`, `worn`, `volcanic`, `hills`); optional `widths_km`, one half-width per vertex, so a range can narrow where a valley opens |
| | `peak` | Point | `elevation_m`, `radius_km`; optional `dominant` (true: the highest point of its neighbourhood, whatever crags the range around it throws up: Taniquetil) |
| | `cleft` | LineString | `width_km` (the floor), `wall_km`. A pass cut clean through a range: mountains and hills are zero on its floor and return over the wall's width (the Calacirya). |
| | `hills` | Polygon | `relief_m`; optional `style` (`rolling`, `rugged`) and `hill_km` (the rolling hills' spacing, 9 km by default: the Shire's are 5) |
| | `plateau` | Polygon | `base_m`, `edge_km` |
| `hydro` | `river` | LineString, drawn **source → mouth** | `valley_km`. A sketch: the pipeline gives it natural bends when the layer is loaded (`pipeline/arda/courses.py`), pinned at its ends, at confluences, in lakes and beside every place within 25 km, so fords, bridges and towns stay where they are drawn. `ARDACARTA_SKETCH_RIVERS=1` turns this off. A delta's arms are rivers of their own, drawn from the head of the delta (a vertex of the main river) to their mouth on the receiving river; arms with no `name` get no label (e.g. `hydro/entwash-mouths-south`). |
| | `lake` | Polygon | `surface_m` (optional) |
| `cover` | `cover` | Polygon | `biome` (from `reference/biomes.json`), `character` (e.g. `mallorn`, `dark`), `edge_km` (optional: how far its edge may wander, default 14; a narrow cover needs less or the wander eats it). Smaller polygons win over larger ones. |
| `places` | — | Point (or Polygon/Line) | `type` (from `reference/place-types.json`), `names`, `links.tolkien_gateway`, `links.wikidata`, `featured` |
| `routes` | `road` | LineString, drawn through the places the text names | `name`. Shown as worn tracks close in and dashed red ink on the parchment map. |
| | `wall` | LineString | `name`. A great wall (the Rammas Echor); recorded, not yet drawn. |

### Journeys (`data/journeys/*.json`)

Journeys through the stories are not geometry but ordered stops:

```json
{ "id": "journey/there-and-back-again", "title": "There and Back Again", "subtitle": "…",
  "when": ["TA 2941"], "colour": "#b8862b",
  "stops": [ { "place": "place/hobbiton", "caption": "…", "sources": ["Hobbit: ch. 1"] }, … ] }
```

- `place` refers to an id in the `places` layer (or a named land, wood or range). A stop whose place doesn't exist on that date is skipped.
- Or the stop is a point on the road with no name of its own: `at: [x, y]` (miles from Hobbiton, x east, y north) and a `label`. The Great Journey crosses lands with hardly a name on them yet.
- `via: [[x, y], …]` (miles, optional) bends the way to a stop; `by` and `who` (optional) say how that leg is travelled and by whom (`docs/JOURNEYS.md`).
- `caption` is a short sentence **in our own words**: never quoted text.
- `sources` cite the chapters, as everywhere else.
- `date` (optional) is the day from the Tale of Years (Appendix B), shown with the caption.
- `when` lists the atlas dates the journey is offered on.

The atlas build exports the journeys of each date in `meta.json`. The client offers them under the era seals and flies from stop to stop.

## 4. Derived layers (`build/<snapshot>/`)

| Layer | How it's made |
|---|---|
| `elevation` | Land and sea from `land`; a gentle rise inland and a shelf offshore; plateaus; ridged-noise mountains along ridges (the highest range wins); hills; peaks reaching their stated height; rivers carved with a profile forced to descend from source to mouth; flat lakes. Seeded noise, so builds are deterministic. |
| `temperature` | Latitude from the anchor above, fitted to present-day Oxford (~10.5 °C) and Florence (~15.2 °C); lapse rate 6.5 °C/km; extra cold in the far north. |
| `precipitation` | Moist westerlies swept west to east. Air dries inland and rains out on windward slopes, leaving rain shadows behind mountains. |
| `biome_derived` | A Whittaker-style lookup from temperature, precipitation, altitude and slope. |
| `biome` | `biome_derived`, overridden by `cover` polygons (edges warped ~14 km so they read as natural). |
| tiles | `terrain` (Terrarium PNG), `natural` (ground colour + exposed rock + snow + water + light), `biome` (thematic). |

**Improving the algorithm never requires changing the sources**, and fixing a source never requires touching the algorithm. That separation is the point.

## 5. External links and text

- Place text is fetched from **Tolkien Gateway** (CC BY-SA 4.0 since 1 Jan 2025) by page title. Images on Tolkien Gateway are *not* CC-licensed and are never used.
- `links.wikidata` holds the Wikidata item (CC0), matched through Wikidata's "Tolkien Gateway article ID" property (P11935). Run `python tools/link_wiki.py` after adding places; `--check` makes it fail on broken links.
