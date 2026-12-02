# Journeys: travelling with the company

A journey is a list of stops (`data/journeys/*.json`, plus the TA 3018 journeys and stop edits in
`client/src/atlas/heroes.js`). Each stop has a place, a caption in our own words, and the chapters it comes from.
The atlas follows a journey in one of three ways (the buttons at the left of the journey bar), and remembers which
one you chose:

- **Company** (travel with them) is the default. A small band of figures goes from stop to stop along the way, and
  the camera follows them low over the land. You can orbit and zoom freely; after a moment's rest the camera swings
  back behind them. At each stop they halt, the caption shows (and is read aloud if you turned that on), and then
  they set out again. The controls offer ×1, ×2 or ×4 speed, ◂ and ▸ to step between stops, and Space to pause.
- **Along the way** is the quiet one: no figures, just the view going on along the way by itself, low over the land
  and looking ahead (from 3 km behind a point 350 m above the way, 6 degrees up, raised over the treetops). You pick
  the pace with − and + (or the − and + keys), from ⅛ to 8 leagues a second, and it is remembered. You can turn
  the view about and zoom out to see where you are: the view keeps the angle you gave it and turns with the way's
  bends, and 5 seconds after you let it be it comes back round to look ahead. ◎ brings it straight back down to the
  view along the way. Zoomed far out, a seal in the journey's colour marks where you are. Stops, captions and
  reading aloud work as with the company.
- **Fly over** is the older guided flight from one stop's miniature to the next.

## The way (`client/src/atlas/travel.js`, `makeRouter`)

Each leg goes from the edge of one stop's miniature to the edge of the next. The router picks the way for the leg:

- **Walking or riding:** along the map's roads (`meta.roads`, joined where they meet), when they are no great detour.
  Otherwise across country in a straight line.
- **By boat or barrel:** along the map's rivers.
- **With the Eagles:** in a straight line, high over the land.

## Who travels, and how (`LEGS` and `COMPANIES` in `travel.js`)

Along the way uses `by` alone: it picks the way (roads, rivers, the air) and its height (`wayHeight`: on the
ground or a road, on a river's surface, or with the Eagles high in an arc, as the company goes).

`LEGS` maps each journey's stops to how the leg arriving there was travelled (`walk`, `ride`, `boat`, `barrels`,
`eagles`) and who travelled it. Each entry cites its chapter. Examples:

- Thorin's company goes by eagles to the Carrock (Hobbit ch. 6–7) and in barrels down the Forest River (ch. 9–10).
- The Fellowship goes in elven boats down the Anduin (FR II-9).
- The Rohirrim ride to the Pelennor (RotK V-5).

`COMPANIES` gives each band its figures: wizard, hobbit, dwarf, elf, man or ranger, ent, or Gollum. The colours come
from the text where it gives them, such as the dwarves' hoods (Hobbit ch. 1) and the grey cloaks of Lórien (FR II-8).
The figures are faceted pieces built in code, about 90 m tall at the map's scale, and they grow into a token when you
zoom out.

## Close-in details that make it work

- **Standing on the ground.** Close up, the terrain mesh is drawn as two flat triangles per grid cell, and it stands
  above the smooth height map in places. The figures stand on the mesh as drawn (`meshHeight` in `rivers.js`). Boats
  and barrels float on the river's surface, which is computed with the same rule as `rivers.js`.
- **Verges.** Roads and rivers keep a clear verge in the near woods (`buildForest`'s `lanes`), so a company on a
  road through a forest can be seen.
- **Road and route height.** The road ribbon's lift and the route ribbon's lift and width scale with the zoom. A
  fixed lift made them float at a walker's chest height close in, and the route ribbon fades out at travelling range.
- **Camera floor.** The camera rides above the treetops: about 400 m over open land and about 950 m over forest.
- **Looking about.** The view counts as "being looked about" while you press, drag or wheel on the map. The wheel is
  caught on the way down (`capture`), because the atlas's own wheel zoom stops the event before it reaches the canvas.
