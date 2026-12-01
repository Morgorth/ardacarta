# Contributing to Ardacarta

Thank you! Ardacarta only gets good if many people who love these books improve it a piece at a time.

## Two golden rules

1. **Cite the text.** Every feature you add or move needs a `sources` entry pointing at where Tolkien says so: `"FR I-11"`, `"Silm: Of Beleriand and its Realms"`, `"UT: A Description of Númenor"`, `"LotR: Appendix B"`, `"Letters: 294"`. If it's your interpretation, say so in `confidence` and explain in `notes`.
2. **Never trace a published map.** Not Tolkien's, not Christopher Tolkien's, not Fonstad's *Atlas*, not film, game or other fan maps. Read the text, reason about distances and directions, and draw your own. You may *compare* against maps to catch mistakes. You may not copy their lines.

By opening a pull request you confirm that your contribution is your own work, not traced or copied from any published map, artwork, or film or game design, and that you license it under MIT (code), CC BY-SA 4.0 (data under `data/`) or CC BY-NC-SA 4.0 (models and textures under `client/src/assets/`).

Sign off each commit (`git commit -s`) to certify the [Developer Certificate of Origin](https://developercertificate.org/): that you wrote the change, or have the right to submit it under these licences. The sign-off adds a `Signed-off-by:` line with your name and email; a GitHub noreply address is fine.

Ardacarta is free and stays free: please don't add advertising, donation links, paid features, Tolkien's own text beyond short attributed mentions, Elvish scripts, or anything modelled on the films' or games' designs.

## Ways to help

| If you are… | You could… |
|---|---|
| A Tolkien reader | Fix a place's position or dates, add a missing place, add citations, find distances in the text. |
| A GIS person | Redraw a coastline, river or forest more faithfully to the text (QGIS opens our GeoJSON directly). |
| A geologist or climate nerd | Improve relief (`crest_m`, `width_km`), rock types, or the climate model. How terrain is shaped and tuned is in `docs/TERRAIN.md`. |
| A programmer | Erosion, better rendering, the viewer, tests, CI, PMTiles hosting. |
| A 3D artist | Later: glTF models of places (see the roadmap). |

## Editing sources

- Files: `data/sources/<layer>/*.geojson`. Open them in QGIS (layer CRS: EPSG:4326) or [geojson.io](https://geojson.io).
- Keep **one feature per line**, sorted by `id`, so reviews are easy.
- Rivers are drawn from **source to mouth**.
- Use the vocabularies in `data/reference/` (`biomes.json`, `place-types.json`, `rock-types.json`).
- Dates use the books' notation (`"TA 2941"`). See `docs/DATA-MODEL.md`.
- After adding places, run `python tools/link_wiki.py` to verify Tolkien Gateway titles and add Wikidata IDs.

## Checking your change

```bash
python -m pipeline.build --when "TA 3018" --zoom 6       # fast preview build
python tools/crop_preview.py ta-3018 natural -100 -100 300 100 check.png   # crop around your edit (miles from Hobbiton)
```

Then open the viewer (`python -m http.server`, then `/web/`) and look at it in 3D.

## Disagreements

Tolkien changed his mind, and texts disagree. When they do, prefer the published *Lord of the Rings*, then the published *Silmarillion* and *Unfinished Tales*, then *The History of Middle-earth*. Record the alternative in `notes` with its source. If it matters for the map, open an issue so we can discuss whether it deserves its own variant.

## Takedown and contact

If you represent a rights holder and have a concern, write to webmaster@rudman.com (see `NOTICE.md`). We will respond promptly and in good faith, and take the material down while we discuss it.
