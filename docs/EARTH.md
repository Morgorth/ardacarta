# Arda and our Earth

`client/earth.html` tells a fan theory as one short film (about 2½ minutes): Arda is our own world in a forgotten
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

## Tolkien's map, and how it becomes ours

`tools/earth_morph.py`. Arda is drawn after Tolkien's arrangement of the whole world in the Ambarkanta (The Shaping
of Middle-earth): the West Land (Aman) a long strip down the western rim, the Great Sea, the Hither Lands in the
middle with the Inland Sea in the north-east, a gulf from the west and the East Sea from the south-east leaving a
southern lobe, the Dark Land beyond the East Sea, the East Land on the eastern rim, all in the Outer Sea. The shapes
are our own, from those relations (never traced), placed in a disc that fills the page's oval.

Each Arda landmark is paired with a place on the Earth (`PAIRS`): Aman's inner coast with the Americas' Atlantic
coast and its outer with their Pacific one, the Helcaraxë with Greenland, the gulf with the Mediterranean, the
southern lobe with Africa, the Inland Sea with the Caspian, the East Sea with the Indian Ocean, the Dark Land with
Australia, the East Land with the edge of Asia. Beleriand's corner and the Outer Sea's rim stay put. A rigid
moving-least-squares warp through the pairs carries one map onto the other; at stage w each pixel looks up both maps
through the warp and blends their signed distances, so coasts flow instead of cross-fading. Nine stages are stored
as signed distance, three to a PNG (`client/src/earth/morph-*.png`, about 2.7 MB in all); the shader blends the two
either side of w, and today's crisp canvas map takes over at the very end. Tolkien's ranges, inland seas and names
(`earth-world.json`) ride the same warp, recomputed in JavaScript. So do Beleriand, Númenor, Middle-earth and the
camera once it looks at a place (`cf`): they are laid on places of our Earth, and until the world is ours they sit
where those places are at that stage.

Beleriand is the atlas's own, in the north-west corner of Tolkien's map, until the War of Wrath: the stages up to
`BELERIAND_LAST` have it, the next one does not, and the film's w crosses between them during the War of Wrath, so
the sea comes in over it from the west.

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

    python -m tools.earth_data     # client/src/earth/earth-data.json (+ build/earth/arda-on-earth.png to check)
    python -m tools.earth_morph    # morph-*.png and earth-world.json (+ build/earth/morph-stages.png); about 5 minutes

It needs the built ages `ta-2941`, `fa-450` and `sa-3300`, and downloads Natural Earth once into
`build/downloads/natural-earth/`.

## Drawing

One WebGL mesh (three.js `WebGLRenderer`): a longitude/latitude grid whose vertex shader blends the Mollweide oval
(the flat world) into a sphere (the round one), so the Downfall bends the map. The land comes from the morph's
stages, coloured by latitude in the shader. Arda's coasts, ranges, names and the Lamps are drawn on a 2D
canvas over it with the same projection in JavaScript; names claim their place so none covers another.
