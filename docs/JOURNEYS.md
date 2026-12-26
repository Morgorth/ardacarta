# Journeys: travelling with the company

A journey is a list of stops (`data/journeys/*.json`, plus the TA 3018 journeys and stop edits in
`client/src/atlas/heroes.js`). Each stop has a place, a caption in our own words, and the chapters it comes from.
The atlas follows a journey in one of three ways (the row of buttons on the story card, bottom left), and remembers which
one you chose:

- **Company** (travel with them) is the default. A small band of figures goes from stop to stop along the way, and
  the camera follows them low over the land. You can orbit and zoom freely; after a moment's rest the camera swings
  back behind them. At each stop they halt, the caption shows (and is read aloud if you turned that on), and then
  they set out again. The controls offer ×1, ×2 or ×4 speed, ◂ and ▸ to step between stops, and Space to pause.
- **Along the way** is the quiet one: no figures, just the view going on along the way by itself, low over the land
  and looking ahead (3 km behind a point 350 m above the way, 6 degrees up). You pick the pace with the − and + buttons
  (the + and − keys zoom, as everywhere on the map), from ⅛ to 8 leagues a second; it is remembered, and a new pace is taken up over a second or so.
  - **Looking about.** Drag to turn the view (here a left drag or one finger turns it, at half the map's speed: the
    view is held to the way, so panning did nothing), or turn and tilt it with the keys (Q / E, R / F), and zoom out
    as you like. It keeps the angle you gave it and turns with the way's
    bends; 5 seconds after you let it be it comes back round and down to look ahead. ◎ brings it back at once, to
    its distance too. Zoomed far out, a seal in the journey's colour marks where you are.
  - **Where you are.** The bar says how you are going, how far on the next stop is and what you are passing ("on
    foot, 106 leagues to The Stone Trolls · passing Frogmorton": a named place within 9 km, or an area such as the
    Barrow-downs you are in). A little map in the top right corner (`waymap.js`, drawn on the painted land map
    `paint.png`) shows the journey's way, the part travelled, the stops, you, and a wedge for where you are looking.
    Click the way on it to go there.
  - **Over the trees.** The eye keeps above the crowns of the near wood (`canopyAt` in `forest.js`: the tallest tree
    of that wood at the largest size it is drawn, stepped down beside roads and rivers as the trees there are). In a
    wood the point looked at rises to the treetops, so you go over the forest roof with the horizon ahead; where a
    road or river runs between the trees the view comes down into its lane. The view sits over the way itself a
    view's length back, so on a winding river it stays down in the lane. In the same way, where the land behind stands
    high (coming down off a pass), the point looked at rises with it, so the eye keeps its low angle over the relief.
    Close in the route's ribbon is hidden (it was laid between sampled heights and cut through ridges); it shows
    once you zoom out.
  - **Stops.** The view waits on the side it came from, looking at the place, while its caption shows (jumping to a
    stop with ◂ ▸ frames it the same way). Setting out, it glides across the place's miniature to where the next leg
    begins, at its far edge. The caption folds away while you go on.
  - **Under the earth.** A leg may go under the mountains for a part of it (see `parts` below): the view goes black
    but for a faint wavering light, with a line to say where you are, and opens again on the far side.
- **Fly over** is the older guided flight from one stop's miniature to the next.

**The camera with the company** (`direct()` in `journeys.js`) is a little cinematic:
- **On the road:** low behind them (1.6 km off at 14°), looking on ahead along the way.
- **Nearing a stop** (from about 4.5 times the place's radius, at least 9 km): it rises and swings onto the line
  from the place through the company, and what it looks at slides toward the place. The place comes into view ahead
  of them and grows as they arrive.
- **Waiting at a stop:** it turns slowly about the place.
- **Clear views:** it lifts its angle until no ridge or wood roof stands between it and the company. In woods it
  stands further off and higher, to see down between the crowns.
- **In the woods:** the trees between the eye and the company, and about them, bow down to a low thicket
  (`seeThrough` in `forest.js`): a clearing that goes along with the company, and an open aisle back to the eye. So
  the view need not climb steep over the roof of Mirkwood: it stays low enough to see the wood stand tall about them.
- **The reader's own moves:** a drag or the wheel leaves the view alone for 3.5 s, and the reader's zoom is kept
  when the camera takes over again.

`?dev` gives `__journey(k)`, which jumps to `k` (0..1) along the present leg, to look at an arrival without waiting.

**The sky goes with the journey** (`main.js`, using `stopSky` in `story-skies.js`). Between two stops:
- The hour runs on from the one stop's hour to the next's: through the night and the dawn from Weathertop to
  Rivendell, into the dusk at the Doors of Durin. With no hour given for the next stop, it runs on half a day.
- The date runs on with it.
- A stop's weather gathers over the last part of the way to it and clears over the first part away from it (the
  thunderstorm before the Front Porch).

Test without `&pause` and `&weather=`, which hold the clock and the weather.

## The way (`client/src/atlas/travel.js`, `makeRouter`)

Each leg goes from the edge of one stop's miniature to the edge of the next. The router picks the way for the leg:

- **Walking or riding:** along the map's roads (`meta.roads`, joined where they meet), when they are no great detour.
  Otherwise across country in a straight line.
- **By boat or barrel:** along the map's rivers.
- **With the Eagles:** in a straight line, high over the land.

## Who travels, and how (`LEGS` and `COMPANIES` in `travel.js`)

Along the way uses `by` alone: it picks the way (roads, rivers, the air) and its height (`wayHeight`: on the
ground or a road, on a river's surface, or with the Eagles high in an arc, as the company goes).

A leg may also name places it goes `via`, where the text does: the ride home in The Hobbit goes by Beorn's house
and Rivendell (ch. 18, 19), not straight across Mirkwood and the Misty Mountains. Each stretch is routed on its own.

`LEGS` maps each journey's stops to how the leg arriving there was travelled (`walk`, `ride`, `boat`, `barrels`,
`eagles`, and over the sea `isle`, `sail` and `ship`: see below) and who travelled it. Each entry cites its chapter. Examples:

- Thorin's company goes by eagles to the Carrock (Hobbit ch. 6–7) and in barrels down the Forest River (ch. 9–10).
- The Fellowship goes in elven boats down the Anduin (FR II-9).
- The Rohirrim ride to the Pelennor (RotK V-5).

**A leg in parts.** `parts` splits a leg into stretches gone in different ways, each ending at a place or at an
offset in km from the leg's start; the last ends at the stop. A part may change `by` and `who`. An `under` part runs
straight under the earth: in Company mode the figures file into the gate one by one, are hidden while under, and file
out at the far end, while the view dims (to 0.78) with the part's `words`. A passage takes about seven seconds
however long it is (its km / 7 a second, between 1 km/s and ×2.4 the leg's pace), so the Back Door's 5 km tunnel is
not over in a blink. End an `under` part a few km short of the stop: the leg stops at the edge of the stop's piece,
and the dark must have lifted by then. On the ribbon it shows as fine faint dots. There are five:

- **Moria** (FR II-4 to II-6): all nine go in at the West-gate and eight come out at the East-gate, Gandalf lost on
  the Bridge (the second part's `who`).
- **The goblins' tunnels** (Hobbit ch. 4 to 6): from the Front Porch under the mountains, out by the back gate on the
  eastern side, on foot down the slopes to the wolves' glade, then the Eagles to their eyrie. Where the back gate and
  the glade lie is ours.
- **The Paths of the Dead** (RotK V-2): from Dunharrow under the Dwimorberg, riding out where the mountains fall to
  the Morthond vale, then on to Erech.
- **The Back Door** (Hobbit ch. 12, 13): down the secret tunnel into Smaug's hall, through the Mountain, and out by
  the Front Gate.
- **Shelob's Lair** (TT IV-9, IV-10): Frodo and Sam through the tunnel; Sam alone from its far end to the tower.

A company "gathered at a stop" is the company of the leg ahead, so a change on the way belongs in a part, not in
the next leg's `who` (or Gandalf is gone before Moria's gate).

`COMPANIES` gives each band its figures: wizard, hobbit, dwarf, elf, man or ranger, ent, Gollum, a Ringwraith on
foot (`wraith`, for the scenes) or a hound (`hound`: Huan). The colours come
from the text where it gives them, such as the dwarves' hoods (Hobbit ch. 1) and the grey cloaks of Lórien (FR II-8,
given at the parting, so worn only from the boats on).
The figures are faceted board-game pieces built in code (`walkerGeometry`), about 90 m tall at the map's scale, and they
grow into a token when you zoom out. Heads are drawn large so who each one is reads from afar. Each figure has its
own features: Gandalf's hat, beard and staff (grey, then white), the dwarves' hooded points and long beards (Balin
white, Dwalin blue, Fíli and Kíli yellow, Bombur fat), the hobbits' curly heads and big bare feet, the elves' long
hair, Aragorn's hood and sword, Legolas's bow and quiver, Gimli's helm and axe, Boromir's shield and horn, and Sam's
pack and pan. The things each carries are listed in `p`.

A figure's `name` shows over its head only when it is tapped or clicked, for four seconds (`pick` and `tags`). The
user does not want names shown all the time.

**Walking.** Each leg and arm (and a horse's or a hound's legs) is tagged as it is built with how far it swings and
the height of its hip or shoulder (`limb()`, the `swing` attribute). The company's one material turns them by the
figure's own step, set on the mesh as it is placed (`userData.step`, `userData.walk`, read per object by the shader),
so it costs nothing per figure on the CPU. On foot the legs and arms swing; riding, the horses trot (each forefoot
with the hind foot across from it) and the riders sit still. A company waits at a stop on foot when the next leg is by
the Eagles or in the barrels, and takes to them as it sets out (so the Eagles can come for Frodo and Sam).

**The stops' little scenes** (`client/src/atlas/scenes.js`). At a few great moments, once the company has gathered at
the stop (Company mode only), a short scene plays while the caption shows, a line of words over the top of the screen
saying what is happening (French in `fr-ui.json`). The journey waits for it, and 2.5 s more to see how it ended.
The camera follows what the scene points at (`watch` in `journeys.js`): it picks the side with a clear view as the
scene starts (`sceneBearing`: a hill between turned round, not looked over; the woods' crowns counted only near the
eye, since figures stand in the open), turns slowly about it, and shakes when the earth shakes. A drag still takes it.
Effects are GPU sprites on one clock (`puffs`), and the flyers' wings beat by a uniform (`flyer`, the Blender models).

- **The Front Gate** (Hobbit ch. 12, 14): Smaug bursts out, flies down the valley to Lake-town, circles it
  breathing fire, Bard's black arrow, and he falls on the burning town in steam. The Smaug circling the Mountain is
  hidden for the rest of the journey.
- **Weathertop** (FR I-11): the camp-fire in the dell; five Riders close in; Frodo puts on the Ring and vanishes;
  Strider leaps out with a brand in either hand; the Riders draw back; Frodo lies wounded.
- **Mount Doom** (RotK VI-3, VI-4): Frodo vanishes at the Cracks and comes back; the Mountain erupts; the shadow
  over the Dark Tower rises and blows away; the Eagles come and circle over Frodo and Sam.
- **Isengard** (TT III-9): the ring fills with water, steaming, the Ents standing about it (already flooded when the
  Rohirrim come, TT III-8).
- **The Ring** (Hobbit ch. 9, FR II-10): Bilbo gone in the Elvenking's halls, Frodo fleeing Boromir on Amon Hen.

**Nights on a journey** are a storybook's: while a journey runs, the night's sky light and exposure are lifted and
some moonlight is kept even under cloud (`main.js`), so the Riders at Weathertop or the Hornburg can be seen. The map's
own nights, looked about at leisure, stay dark.

A journey's entry may give a `by` for all its legs, and may be a `tour`: a round of scenes that no one company
travelled (the Light of Valinor goes from the Trees to Taniquetil's summit and over the bay to Eressëa; the Darkening
follows the tale from Formenos to Avathar and back). A tour has no "Company" way of following it: it is flown over,
or gone along alone, and the reader's remembered choice is kept for the other journeys.

**Journeys on the older maps** (`JOURNEYS` in `more-journeys.js`, by the map's date: `when` is the start of it):

- **Beren and Lúthien** (Silm ch. 19, 22; the First Age map, FA 450): Dorthonion, over the Ered Gorgoroth and
  through Nan Dungortheb to Menegroth, Nargothrond, Tol Sirion with Finrod and his elves, Angband (the two of them),
  borne by Thorondor's eagles to Doriath, and with Huan to Tol Galen.
- **The Flight of Elendil** (Akallabêth; the Second Age map, SA 3300): Armenelos (Isildur and the fruit of
  Nimloth), Rómenna, and by `ship` (Númenor's tall ships, three aboard each) to the Grey Havens, steered into the
  Gulf of Lhûn by Harlond. Titles go in `fr-names.json`, subtitles and captions in `fr-text.json`.

## Stops that are no named place, and the sea (the Great Journey)

The three marches of the Eldar (`data/journeys/great-journey.json`: the Vanyar, the Noldor, the Teleri) cross a
continent with hardly a name on it yet. So a stop may be a point on the road and not a place:

- `"at": [x, y]` (miles from Hobbiton, x east, y north) with a `"label"` ("By the Sea of Rhûn"). The pipeline turns
  it into a stop with its own id (`way/<journey>/<n>`) and position; the client treats it as a place with that name
  and no miniature.
- `"via": [[x, y], ...]` (miles) on any stop bends the way to it: north about the Sea of Helcar, round the Great
  Forest's southern end, south of Tol Eressëa. Without roads a leg is a straight line, so every sea, lake and forest
  to be gone round needs its bend. Check a new journey's legs against the built map (land or water under each).
- `"by"` and `"who"` on a stop say how the leg arriving there is travelled and by whom, as `LEGS` does for the older
  journeys.

Two ways of going over the sea were added for it:

- `isle`: the whole host stands on one island that is drawn across the sea (Ulmo's ferry, Silm ch. 5).
- `sail`: white swan-ships, three figures in each (the Teleri coming from Tol Eressëa to Alqualondë).

Both go in a straight line (bent by `via`) at the sea's level. A sea crossing may be thousands of kilometres: a leg
takes 45 seconds at most at the first speed, however long.

A member of a company may be `tall` (a lord, a Vala) and may have a `mount` while the rest walk: Oromë on Nahar rides
before the first two hosts as far as the shores of Beleriand.

## The Hunt for Gollum (`data/journeys/gollum.json`)

Gollum's wanderings after he lost the Ring, and Aragorn's search for him (FR I-2, II-2; Appendix B), in ten stops on
the map of TA 3018. A journey in this format is written for one map: `pipeline/journeys.py` puts it in the
`meta.json` of the dates that hold it, and `python -m pipeline.journeys <atlas>` refreshes the built maps in a second.
Its French is in `fr-names.json` (the title) and `fr-text.json` (the captions).

`more-journeys.js` holds the journeys and edits the client adds itself. It imports nothing, so the website's page of
the stories (`scripts/build-pages.mjs`) lists the same journeys and stops as the map.

## Close-in details that make it work

- **Standing on the ground.** Close up, the terrain mesh is drawn as two flat triangles per grid cell, and it stands
  above the smooth height map in places. The figures stand on the mesh as drawn (`meshHeight` in `rivers.js`). Boats
  and barrels float on the river's surface, which is computed with the same rule as `rivers.js`.
- **Verges.** Roads and rivers keep a clear verge in the near woods (`buildForest`'s `lanes`), so a company on a
  road through a forest can be seen.
- **Road and route height.** The road ribbon's lift and the route ribbon's lift and width scale with the zoom. A
  fixed lift made them float at a walker's chest height close in, and the route ribbon fades out at travelling range.
- **Camera floor.** The camera rides above the treetops: about 400 m over open land and about 950 m over forest.
- **Looking about.** The view counts as "being looked about" while you press, drag or wheel on the map, or move it
  with the keys or the phone (`userMoved`). The wheel is
  caught on the way down (`capture`), because the atlas's own wheel zoom stops the event before it reaches the canvas.
