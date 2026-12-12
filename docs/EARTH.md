# Arda and our Earth

`client/earth.html` tells a fan theory as one animation: Arda is our own world in a forgotten past. It is linked
from the atlas menu ("Arda and our Earth" / "Arda et notre Terre"). The page says on screen that it is a theory,
not Tolkien's map.

## The story

Arda's history leads and the Earth's geology moves underneath it, one scene each (`SCENES` in
`client/src/earth/main.js`, English and French, read aloud with the atlas's voice):

| Scene | Arda | Earth |
|---|---|---|
| The Two Lamps | Illuin, Ormal, Almaren on one land, a flat world | Pangaea, ~250 Ma |
| The Lamps fall | Melkor throws them down, the land breaks | Pangaea starts to split |
| The Sundering Seas | Aman in the West, Belegaer between | the Americas drift away, the Atlantic opens |
| The Grinding Ice | the Helcaraxë | Greenland, Iceland |
| Beleriand | First Age, west of the Blue Mountains | in the Atlantic west of Ireland |
| The War of Wrath | Beleriand drowned, Lindon left | the sea rising after the Ice Age, Doggerland |
| Númenor | the star-shaped isle | near the Azores; Atalantë and Atlantis |
| The world made round | the Downfall, Aman removed | sailors find "new lands": the Americas |
| Middle-earth on Europe | Third Age | Oxford (Letters 294); Rome and the Middle East (this theory) |
| Today | ~6,000 years later (Letters 211) | today's countries; tap a place for its country |

`?scene=N&t=S` opens a scene held at a moment (for checking by eye).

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

## Pangaea

One finite rotation per plate (`tools/earth_data.py`, `pangaea()`): South America and North America to Africa are
the classic published fits (Bullard et al. 1965; Klitgord & Schouten 1986), Europe to North America is Bullard's;
Madagascar, India, Antarctica, Australia and New Zealand are fitted by eye from matching coasts. Each plate moves on
its own schedule (`SCHEDULE`). It is a picture for children, not a palaeogeographic reconstruction. Lands younger
than the break-up (Iceland, the isthmus of Panama, volcanic islands) rise near the end.

## Rebuilding

    python -m tools.earth_data     # client/src/earth/earth-data.json (+ build/earth/arda-on-earth.png to check)

It needs the built ages `ta-2941`, `fa-450` and `sa-3300`, and downloads Natural Earth once into
`build/downloads/natural-earth/`.

## Drawing

One WebGL mesh (three.js `WebGLRenderer`): a longitude/latitude grid whose vertex shader blends the Mollweide oval
(the flat world) into a sphere (the round one), so the Downfall bends the map. The land is a texture redrawn while
the plates move, coloured by latitude in the shader. Arda's coasts, ranges, names and the Lamps are drawn on a 2D
canvas over it with the same projection in JavaScript; names claim their place so none covers another.
