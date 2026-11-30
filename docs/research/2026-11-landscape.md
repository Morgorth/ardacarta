# Research: what exists, what we can use, what to build on (November 2026)

This is the research behind Ardacarta's first choices. "Verified" means the licence was read on the primary source (repository LICENSE, API `rightsinfo`, or the site's own terms) in November 2026.

## 1. Geographic data: nothing is both good and open

| Source | What it has | Ages | Licence | Usable? |
|---|---|---|---|---|
| [ME-GIS](https://github.com/andrewheiss/ME-GIS) (moved from jvangeld/ME-GIS) | 21 shapefile layers: coastline, rivers, lakes, roads, forests, wetlands, hills, mountains, contours, regions, ~all named places by class | Third | **None.** README: "If you want to use the data, just ask." Verified. | Only with written permission. Coordinates are at half scale (Hobbiton–Rivendell measures 229 mi instead of ~458). |
| ME-DEM (Outerra forum; monks, Redrobes) | 10k × 10k 8-bit DEM, ~200 m/px | Third | Unknown. Downstream projects call it "uncertain". | No, until the authors are found and agree. |
| [bburns/Arda](https://github.com/bburns/Arda) `dem-32k-v1` (Sept 2026) | 32k² 16-bit GeoTIFF, ~62 m/px, eroded; also ME-GIS as GeoPackage | Third | Heightmap **CC BY 4.0** (Pete Lewis), code MIT. Verified. But it is built on ME-DEM, whose licence is unknown. | Chain-of-title risk. Ask before importing. |
| [W&M "GIS & Middle Earth"](https://doi.org/10.21220/RKEZ-X707) (Rose 2020) | Vectors + 50 m DEM | Third | **CC BY-NC-SA 4.0.** Verified. Provenance probably ME-DEM. | Possible for non-commercial use, but ShareAlike/NC binds us and upstream is unclear. |
| [kwoxer/Arda-Maps](https://github.com/kwoxer/Arda-Maps) | QGIS projects per age, including **Beleriand and Númenor**: georeferenced scans plus traced rivers, roads and cities | First, Second, Third | **None.** Verified. | No. Traced from Tolkien's maps anyway. |
| [kriskowal/3rin.gs](https://github.com/kriskowal/3rin.gs) | SVG layers, locations TSV | Third | CC BY-NC-SA 3.0 US. Verified. | Reference only. |
| ArdaCraft heightmap | The most detailed heightmap of Middle-earth (1:58, ~50k × 45k blocks) | Third | "© ArdaCraft. All Rights Reserved." Verified. Not released. | No. Worth a conversation. |
| MCME world | Minecraft world | Third (fixed at TA 3001) | Mixed and unclear. | No. |
| LOTR Mod biome map | Per-pixel biome PNG | Third | "All rights … reserved." Verified. | No. |

**Consequence:** Ardacarta's sources are drawn by us, from the texts, with citations. The v0 sketch is placeholder geometry with honest confidence flags. If ME-GIS, bburns/Arda or ArdaCraft grant permission, an importer can replace sketch geometry region by region, keeping provenance in each feature's `sources`.

**Best reference implementation:** [earthwalker17/map-of-middle-earth](https://github.com/earthwalker17/map-of-middle-earth) (MIT code). A three.js WebGPU diorama whose Python bake snaps rivers to valleys, solves lake levels and derives land cover. Very close to our pipeline's goals.

## 2. Place descriptions: Tolkien Gateway is the answer

| Source | Licence | API | Notes |
|---|---|---|---|
| [Tolkien Gateway](https://tolkiengateway.net) | **CC BY-SA 4.0** since 1 Jan 2025 (GFDL before). Verified via API `rightsinfo`. | MediaWiki 1.41 at `/w/api.php` with **TextExtracts** (clean intro text) and **CORS open** (`Access-Control-Allow-Origin: *`). Tested. | ~13,700 articles, scholarly and text-based. **Images are not CC** (artists' copyright or fair use). Never reuse them. |
| [LOTR Fandom wiki](https://lotr.fandom.com) | CC BY-SA 3.0. Verified. | MediaWiki API, but **no TextExtracts**. Dumps available. | Film-influenced. Use as an extra link at most. |
| [Wikidata](https://www.wikidata.org) | **CC0.** Verified. | SPARQL | 1,668 Tolkien items, **none with coordinates**. 1,554 carry a Tolkien Gateway ID (P11935). Ideal as stable IDs and a crosswalk. Hobbiton = Q2630981. |
| the-one-api.dev | No formal licence | Token, rate-limited | No places endpoint. Not useful. |

Ardacarta stores the Tolkien Gateway title and the Wikidata QID on each place. The viewer fetches the intro live and shows it with attribution and a "Read more" link. Kid-friendly rewrites can come later as CC BY-SA derivatives, attributed the same way.

## 3. Projects to learn from

- **[Micah Vander Lugt: Middle-earth in 3D](https://www.micahvanderlugt.com/middle-earth).** A GIS analyst (floodplain mapping) and ArdaCraft contributor since 2015. An Esri 3D globe built on **ArdaCraft's heightmap**, plus a photoreal render, watershed and biome maps. Strengths: real cartographic craft. Limits: Third Age only, proprietary stack, inherits Minecraft-scale distortions (Minas Tirith comes out 25–30 km across), no open data. Reachable via the ArdaCraft Discord, Ko-fi, or Reddit u/MicahVanderman. A natural future collaborator once Ardacarta has something to show.
- **[ArdaCraft](https://www.ardacraft.me).** 1:58 Minecraft build since 2014, "texts first, maps second" (worth adopting as a rule). Its [web map](https://www.ardacraft.me/map/middle-earth-interactive-map) uses Leaflet + PMTiles: static hosting, no tile server.
- **LotR Project** (Emil Johansson). Time slider and character journeys on a 2D map. The feature most likely to delight kids. Closed.
- **Lalaith's Middle-earth Science Pages** (Andreas Möhn). Topographic maps of Beleriand and Númenor at the same scale, with altitudes and vegetation interpolated from the texts. A model of the "derive from text" method.
- **Fonstad, *The Atlas of Middle-earth*.** Its thematic chapter (landforms, climate, vegetation, population, languages) is a checklist of layers. It is copyrighted, so never trace it.
- **[Azgaar's Fantasy Map Generator](https://github.com/Azgaar/Fantasy-Map-Generator)** (MIT). Biomes from a temperature × moisture matrix. **[mapgen4](https://github.com/redblobgames/mapgen4)** (Apache-2.0) for wind and rain shadow.

## 4. Technology choices

| Need | Choice | Why |
|---|---|---|
| Viewer v0 | **MapLibre GL JS 6.20** (BSD-3) | Production-grade terrain, globe, large community. Fictional worlds work cleanly by faking lon/lat on Web Mercator. Its experimental custom-CRS support (6.15+) isn't ready. |
| Terrain encoding | **Terrarium PNG** | Read by MapLibre, deck.gl and 3DTilesRendererJS. Lossless only. |
| Hosting (later) | **PMTiles** on Cloudflare R2 (free tier, zero egress), site on GitHub Pages | Single-file archives over HTTP range requests, no tile server. |
| Vectors in git | GeoJSON, one feature per line | Diffable, previewable on GitHub. |
| Bulk downloads (later) | COG per layer × age, GeoParquet, a STAC catalogue with custom `arda:age` fields | STAC can't express fictional dates natively. |
| Erosion (next) | **[Landlab](https://github.com/landlab/landlab) 2.11** (MIT, Windows wheels) | Stream-power erosion plus hillslope diffusion, reproducible on CPU. |
| ML detail (later) | **[Terrain Diffusion](https://github.com/xandergos/terrain-diffusion)** (MIT code and weights, SIGGRAPH 2026) | Conditions on a coarse heightmap plus temperature and precipitation, which is exactly what our pipeline produces. Commit its outputs as sources (not deterministic across GPUs), then re-burn canon rivers and coasts. |
| 3D models (v1) | glTF 2.0 + placement JSON in git, rendered via a three.js custom layer in MapLibre; 3D Tiles 1.1 for city-scale | |
| Walk mode (v1) | three.js + [3DTilesRendererJS](https://github.com/NASA-AMMOS/3DTilesRendererJS) (TerrariumMeshPlugin reads the same tiles) + pointer-lock controls | Same data, new client. Babylon.js 9 is the alternative. |

Avoid for now: CesiumJS (heavy; Terrarium only via an untested plugin), quantized-mesh (Cesium-only), Zarr for the viewer (GeoZarr not yet standard).

## 5. Legal and community

Who holds what:

- **The Tolkien Estate** holds the literary copyright, including the maps by J.R.R. and Christopher Tolkien. Its FAQ says maps "may not be copied" and that it acts against commercialisation, "including maps of Middle-earth".
- **Middle-earth Enterprises (Embracer)** holds film, game and merchandise rights to LotR and The Hobbit, and trademarks such as "Middle-earth".

Dated actions:

- **2004:** the Estate had several fan map sites remove maps. This is the case closest to ours.
- **2012:** Warner Bros sent a cease-and-desist to a Skyrim "Middle-earth" mod.
- **2022:** a DMCA notice forced the Total War mod "Rise of Mordor" to rename.
- **2023:** the Estate won an injunction against a commercially sold fan sequel (the Polychron case).

Meanwhile MCME (since 2010), ArdaCraft (since 2014), the LotR Project (since 2012) and Tolkien Gateway have been left alone. That is **tolerance, not a licence**.

Note on "facts": invented facts are themselves expression (*Castle Rock v. Carol*, 1998). A reference work that is transformative and quotes little is the most defensible position (*Warner Bros. v. RDR Books*, 2008).

Rules Ardacarta adopts:

1. Original cartography from the texts, with a citation per feature. **Never trace** a published map: Tolkien's, Christopher Tolkien's, Fonstad's, film or game.
2. No film or game imagery, designs or fonts.
3. No "Middle-earth", "Lord of the Rings", "Hobbit" or "Tolkien" in the project name or domain.
4. A non-affiliation disclaimer, visible in the viewer.
5. Strictly non-commercial: no ads, prints or merchandise. Donations for hosting only, if ever.
6. Code under MIT; our data under CC BY-SA 4.0, covering contributors' own work only.
7. Brief quotation; link out to the books' references and to Tolkien Gateway.
8. A public contact and takedown process.

*This is a summary of risks and common practice, not legal advice.*

**Name check:** "ArdaMaps" is also the name of ArdaCraft's Minecraft mod, and kwoxer's project lives at arda-maps.org. Consider a more distinctive name before going public.

## 6. Canonical anchors used so far

- *Letters* 294: Hobbiton and Rivendell at the latitude of Oxford; Minas Tirith, 600 miles south, at that of Florence; Pelargir and the Mouths of Anduin at that of ancient Troy.
- LotR Prologue: the Shire is 40 leagues from the Far Downs to the Brandywine Bridge, and 50 from the northern moors to the southern marshes.
- FR II-3: Hollin is 45 leagues as the crow flies from Rivendell.
- *Sauron Defeated*, notes on the Third Map: Mount Doom about 80 miles east of the Morgai.
- RotK VI-3: Mount Doom's base about 3000 ft above the plain, its cone half as high again.
- Tolkien's working maps used squares of 100 miles. Whether Christopher Tolkien's published grid squares are also 100 miles is **unverified**.
