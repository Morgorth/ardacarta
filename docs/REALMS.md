# The realms through an age: a political map

The atlas tells the history of an age's realms as a political map. In the menu's **Realms** list, the Third Age
(`?atlas=third-age`, either date) has one entry, *The realms of the Third Age*, in fifteen **moments**, from the Two
Kingdoms (TA 2) to the Reunited Kingdom (the Fourth Age). In each moment:

- every realm of the moment is washed over its land in its colour, deeper in a band along its borders and coasts;
  where two realms meet, or a realm and land no one held, the border is inked;
- a land held only in name, laid waste or held by an enemy is hatched (`style`: `watched` for Gondor's watch on
  Mordor, `contested` for South Gondor or Cardolan laid waste, `occupied` for Rhudaur under Angmar);
- the realms are named across their lands, the largest in the largest letters, where there is room;
- the hosts that moved are drawn as the battles' arrows, and what befell as their marks (docs/BATTLES.md);
- the card gives the moment's title, a caption in our own words (English and French), the realms' legend, a timeline
  to go to any moment, and the sources. Its buttons are ◂ ▶/❚❚ ▸, read aloud (🔈) and ×. Playing, a moment is held at
  least 16 s once drawn (longer while it is read aloud). Opening the map of the realms ends a journey or a battle.

The map's own names of lands (Eriador, Gondor, Rhûn) step aside while it is open.

## The moments of the Third Age

TA 2 the Two Kingdoms · 861 Arnor divided · 1050 Gondor at its height · 1409 the Witch-king of Angmar · 1448 the
Kin-strife · 1601–1640 the Shire and the Great Plague · 1856–1944 the Wainriders · 1974 the fall of the North
Kingdom · 1975 the Battle of Fornost · 1980–2050 Morgul and the Stewards · 2510 Eorl the Young: the birth of Rohan ·
2758–2770 the Long Winter and the Dragon · 2941 The Hobbit · 3019 the War of the Ring · the Reunited Kingdom.

## The data (`data/realms/*.json`)

One file per age, with the `atlas` ids it is told on, and:

- `realms`: id → `name` (`{en, fr}`), `colour`, `people`. One realm may appear in a moment more than once (Angmar,
  and Rhudaur under it): no ink is drawn between its parts, and it is named once;
- `sides`: the arrows' and marks' colours, as in a battle file;
- `lands`: id → `ring`, `sources`, `notes`. A ring's items are a place id, `[x, y]` in miles from Hobbiton (x east,
  y north), `{"along": id, "from": point, "to": point}` (a stretch of a drawn river, road or range, from the vertex
  nearest `from` to the one nearest `to`), `{"outline": id}` (a cover, relief or land polygon whole) or
  `{"circle": point, "r": miles}`. So a border the texts set on a river lies on the river as drawn, and two realms
  sharing it share it exactly. The corners between hand points are rounded off; the drawn stretches are kept. Rings
  may run out over the sea: only the land is washed;
- `moments`: `date`, `title`, `caption`, `sources`, `realms` (`{realm, lands, style?, label?}`, painted in order: a
  later entry covers an earlier one), `arrows` and `marks` (as a battle phase's), and an optional `view`
  (`{at, span}`, span in miles). Without a view a moment is framed on its arrows and marks, at least a wide region
  (or the whole sheet if it has none).

**What is from the text and what is ours.** Where the texts give a border, it is followed: Arthedain, Cardolan and
Rhudaur (Appendix A I(iii)), Gondor at its height (Appendix A I(iv)), Calenardhon given to Eorl (UT: Cirion and Eorl),
Arnor's Glanduin. Where they give none (Arnor's north, the edge of Harlindon, Angmar's reach, the Easterlings' and
Harad's lands, the Harnen, which no source layer draws) the line is ours, kept wide and plain, and the land's `notes`
say so. The colours are ours. Say so if asked.

**Build.** `pipeline/atlas.py` writes the history into each date's `meta.json` (`realms_for` in
`pipeline/realms.py`). After changing only the realms, `python -m pipeline.realms third-age` refreshes them in the
built atlas in a second. `python -m tools.preview_realms third-age [out]` draws every moment over the painted map as
PNGs (`--lands`: every land's outline and id on one sheet), to check the borders by eye before looking in 3D.
`tools/validate.py` (CI) checks that every place, line, land, realm and side resolves and every text has its French.

**The client** is `client/src/atlas/realms.js`:

- `politicalTexture` makes one RGBA8 texture over the sheet (two cells of the 1.2 km land grid a texel, three on the
  light tier; some 6.7 MB on the Third Age), before the ground's material, which reads it (`atlas.politicalTex`,
  `groundUniforms.political`). The ground's shader holds the 16 samplers a stage may have, so the texture is read
  texel by texel (`textureLoad`) and blended there; the branch is skipped while the history is closed;
- each moment is painted on the page's thread: exact scanline fills of the lands (cached), an 8-way border scan, a
  chamfered distance for the band and for each realm's pole (where its name goes), then the colours (some 100 ms on a
  desktop, during the fade between moments);
- the parchment map from afar is washed too, so the widest moments read as a printed political map.

`?dev` gives `__realms(i)`.

## Next

The Second Age (Númenor, the Faithful and the King's Men, Eregion and the war of the Elves and Sauron) and the First
Age (the kingdoms of Beleriand), in the same format.
