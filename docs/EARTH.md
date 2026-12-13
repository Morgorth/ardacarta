# Arda and our Earth

`client/earth.html` tells a fan theory as one short film (about 3 minutes): Arda is our own world in a forgotten
past. It opens on Tolkien's whole world of Arda and, as Arda's story runs, that map flows without a stop into our
own Earth. It is linked from the atlas menu ("Arda and our Earth" / "Arda et notre Terre"). The page says on screen
that it is a theory, not Tolkien's map.

The user asked for this on 2026-12-12: "starting from the Arda map of Tolkien and finish as per our own world", and
"it should be like a video, not a step by step process". Then (in French): the change was too fast, the world
made round and the Third Age already looked like today; the last step must come after the Fourth Age. So the land
is still about half Tolkien's when the world is made round, and takes our shapes only in the Fourth Age chapter.
The first two versions (scenes that stopped one after the
other, with today's continents drifting from Pangaea) are commits ee7c2ed and f35216d.

## The film

One timeline in `client/src/earth/main.js`: `CHAPTERS` (when each begins, and the card's words in English and
French, read aloud with the atlas's voice) and `KEYS` (at time t, these numbers have these values). Every number has
an eased curve through all its keys (monotone cubic, `curve()`), so the picture never halts between chapters; the
bar under the story scrubs it like a video, ⏮ ⏭ jump to chapters. Read aloud, the film waits at a chapter's end for
the voice to finish.

| Chapter | Arda | Earth |
|---|---|---|
| Arda, as Tolkien drew it | the flat round world in the Outer Sea | "watch his map turn into ours" |
| The Two Lamps | Illuin, Ormal, Almaren in its lake | Pangaea, ~250 Ma |
| The Lamps fall | the seas of Helcar and Ringil fill the holes; the map starts to flow | Pangaea starts to split |
| The Sundering Seas | Aman lit by the Trees, Belegaer | the Americas drift away, the Atlantic opens |
| The Grinding Ice | the Helcaraxë | Greenland, Iceland |
| Beleriand | First Age, west of the Blue Mountains | in the Atlantic west of Ireland |
| The War of Wrath | Beleriand drowned, Lindon left | the sea rising after the Ice Age, Doggerland |
| Númenor | the star-shaped isle | near the Azores; Atalantë and Atlantis |
| The world made round | the Downfall; the map becomes ours, then bends into a globe | sailors find "new lands": the Americas |
| Middle-earth on Europe | Third Age, on a world still half Tolkien's | Oxford (Letters 294); Rome and the Middle East (this theory) |
| The world we know | the Fourth Age, ~6,000 years (Letters 211); the globe turns while the coasts become ours | ice ages, seas rising and falling |
| Today | only the stories are left | today's countries; tap a place for its country |

`?scene=N` opens at chapter N; `?t=S` holds the film at S seconds (for checking by eye).

## The world, in 3D

The user asked on 2026-12-13 for "something much better overall": in Ardacarta's own 3D look rather than a flat
oval, with far more of the detail of Tolkien's early world, the flat world inside the Walls of the World before it
was made round. So the film is now drawn like the atlas: three.js `WebGPURenderer` with TSL shaders, the atlas's
post-processing (`atlas/post.js`: bloom, grade, vignette), its miniatures and its board-game look.

**One mesh, one warp** (`client/src/earth/world.js`). The mesh is a polar grid of a plane (azimuthal equidistant
about 22°E 30°N, `tools/earth_frames.py`). Flat, its far ring is squeezed: the Pacific becomes the Outer Sea round
Tolkien's disc. At the Downfall the plane curls, a little more each moment, until it closes into the globe. Pairs of
points (a place of Arda as the film opens, the place of our Earth it becomes: Aman and the Americas, the Helcaraxë and
Greenland, the Dark Land and Australia...) move from one to the other as the drift `w` runs; rigid moving least squares
through them says, for each point of the plane, where it is on Arda's map and on ours. That field is rendered into a
small texture whenever `w` moves; the mesh, its pixels, the trees and the peaks all read it. Arda's and the Earth's
signed distance to the shore are blended by `b`, so coasts flow instead of cross-fading; `b` stays low (the shapes
Tolkien's) until the Fourth Age, as the user asked.

**Arda** (`tools/earth_world.py`) is our atlas's own map at its true size (Hobbiton at Oxford): the all-ages sheet
where it reaches, the built map of the Years of the Trees round it, and beyond them the rest of Tolkien's world after
the Ambarkanta, redrawn from its relations, never traced: the Hither Lands east to the East Sea and south to the Sea
of Ringil, the Northern Waste, the Dark Land, the East Land and the Walls of the Sun, Aman running on south along the
western rim. The shore has three moments: the days of the Lamps (no Helcar nor Ringil, the lake of Almaren), the
First Age, and after the War of Wrath (Beleriand drowned); Númenor rises and sinks by a circle the page opens.

**Detail, the atlas's way.** The atlas draws its ranges as pieces on a band of height and its woods as little trees;
the film does the same. `arda-trees.bin` holds a tree at most every ~10 km where the biome is a wood (three kinds:
broadleaf, fir, the dark old woods) and a faceted, snow-capped peak on high ground, for Arda and for our Earth. The
page stands them by instancing; each finds where its point of the map is now by a few rounds of the warp's field in
its vertex stage, grows only on the land of the moment (Beleriand's woods go down with it; the Iron Mountains' peaks,
`gone` in earth-world.json, with them) and Arda's give way to ours as the shapes change. The ground's heights above
1200 m are squeezed so that the peaks, not a wall, make the ranges. Trees show only close up; the relief is drawn
higher the farther the eye.

The atlas's own miniatures stand in their chapters, far larger than life, rising out of the ground and sinking back:
Utumno, the Two Trees, Tirion, Valmar, Alqualondë, Ilmarin, Cuiviénen, Thangorodrim, Menegroth, Gondolin,
Nargothrond, the Meneltarma, Armenelos, Andúnië, then Hobbiton, Rivendell, Minas Tirith, Orodruin, Barad-dûr,
Orthanc, Edoras, Erebor, Caras Galadhon, Dol Amroth and Umbar (`PIECES` in main.js). Their square tiles of ground are
cut round.

**Light and heavens.** Before the Sun the world is lit by the Lamps (pillars of light at Illuin and Ormal; when they
fall, glowing cracks break the land round each, then Helcar and Ringil fill the holes), then by the Two Trees in Aman
(silver and gold in turn), then by the first Sunrise. Stars twinkle overhead; the Walls of the World (Ilurambar) are a
glass of air round the flat world, with Vaiya below, and the Outer Sea pours over the rim; they fade as the world is
made round. The Straight Road leaves Tol Eressëa into the west as the world bends away under it.

Names are drawn on a canvas over the scene: Arda's in Cinzel, the Earth's in italic under them, ranges in spaced
capitals, each in its part of the story; names claim their place so none covers another.

## How Arda is laid on the Earth

Two rigid pieces, each keeping its true shape and size, and a smooth bend between them (`tools/earth_data.py`,
`WEST_ANCHORS`, `MORDOR_AT`, `bend()`):

* **The West** (Eriador, Rohan, Gondor, Umbar...): Hobbiton at Oxford, Tolkien's own anchor (Letters 294: "at about
  the latitude of Oxford"), and Minas Tirith at Rome, the user's choice for this theory (2026-12-12). Oxford to Rome
  is about as far as Hobbiton to Minas Tirith, so the West keeps its scale.
* **Mordor**: the same way up and the same size, with Barad-dûr in the Middle East (the user's choice): Mount Doom
  falls in Syria.
* Pins hold each piece (`WEST_PINS`, `MORDOR_PINS`); everything else is placed by moving least squares (rigid), so
  only the land between the pieces stretches: Osgiliath, Ithilien and the lower Anduin reach to Pelargir by Crete.
  Beleriand and Númenor follow the West (west of Ireland; by the Azores).

This drops Tolkien's other two latitudes in Letter 294 (Minas Tirith at Florence's, Pelargir at Troy's); the page
says that Rome and the Middle East are the theory's, not Tolkien's. The first version (true distances from Oxford
only, Mordor in the Adriatic) is commit ee7c2ed.

The coasts are traced from our own built terrain (`build/<age>/elevation.npy`, sea level), so the page shows the
atlas's lands.

## Rebuilding

    python -m tools.earth_data     # client/src/earth/earth-data.json (+ build/earth-preview/arda-on-earth.png)
    python -m tools.earth_world    # build/earth/ (maps, woods and peaks; served at /earth/, shipped by stage-site.mjs)
                                   # and client/src/earth/earth-world.json; about 25 minutes
    python -m tools.earth_world --preview   # small and fast, for designing; --json: only earth-world.json

It needs the built ages `yt-1490`, `ta-2941`, `fa-450` and `sa-3300` and the all-ages sheet, and downloads Natural
Earth once into `build/downloads/natural-earth/`. The maps are about 5 MB (a half-size set for phones and the light
tier, which also draws fewer trees).
