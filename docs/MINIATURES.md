# How the atlas's miniatures are sized and placed

The atlas shows its places as board-game miniatures: hand-built pieces from Blender (`tools/blender/make_map_free.py`,
`make_map_numenor.py`, `make_map_aman.py` and, for the First Age, `make_map_beleriand.py`; the large pieces in modules of
their own, listed in those)), one per place where a piece exists and
the culture's town kit otherwise. Each script writes its own catalog under
`client/src/assets/models/map/<free|numenor|beleriand|aman>/`. A place of another age can share a piece already made
(`HERO_ALSO` in `heroes.js`: Iant Iaur is the Last Bridge, and the Pass of Aglon and Barad Nimras use the fortress and tower kits). The Edain of
the First Age use the Northmen's village kit. This note says
how big they are drawn, how they are set into the land, and how to check them. The code is in
`client/src/atlas/heroes.js` (scale, pads, landforms, moves) and `client/src/atlas/settlements.js` (loading, facing,
edge fading, growth from afar).

## Scale

- Pieces are modelled at **real size in metres**. The atlas draws every hero piece at **0.018 km per metre**
  (`HERO_SCALE`, about 18 times life), and the town kits at 0.012 (`SCALE`).
- From afar, pieces grow so they keep a readable size on screen: towns and fortresses up to 12 times, landforms and
  woodland pieces (hills, cliffs, Treebeard's hill, Caras Galadhon) at most 2.6 times (the `LANDFORM` set in
  `settlements.js`).
- **The exceptions (`HERO_SIZE` in `heroes.js`).** A piece that is large in life can crowd out its neighbours at 18
  times life, so it gets a size factor. Only add one when the piece misrepresents the map, not to make it look
  smaller.
  - Isengard is drawn at 0.55. The ring is "a mile from rim to rim" (TT III-8), so at full scale it was 34 km across.
    Its vale reached the Fords of Isen, and the Gap of Rohan seemed to vanish between Isengard and Helm's Deep.
  - Osgiliath is drawn at 0.65. It lies 22 km from Minas Tirith on the map, so at full scale the two pieces met
    across the Pelennor.
  - Minas Tirith is drawn at 0.85. At full scale it was 24 km across in a Pelennor four leagues deep, its first wall
    on the Anduin at the Harlond. Its pad lies just above the river flats (`SINK`), flat to the first wall and then
    falling gently (`PAD_SHAPE`): at the city's own foot, 200 m up, the levelled Pelennor lifted the river onto a shelf
    and the water climbed to the quays.
- **Landform pieces (`SCALE_OVERRIDE` in `settlements.js`)** are drawn like the terrain, not as miniatures: their
  height at the map's 9x relief (0.009 km per metre) and their width a little more than life. They stand on a plain
  levelled for them (`placeLandforms` in `heroes.js`), so the piece replaces the terrain's own peak.
  - Mount Doom: 0.0019 across.
  - Thangorodrim: 0.0045 across, so its three towers and the gates of Angband read from afar. The terrain's three
    peaks (`relief/thangorodrim*`) stand under the piece's towers and Angband's place at its gates. Its smoke rises
    from each summit (`offset` and `dy` in `effects.js`). The piece's apron of slag sinks under the plain at its rim, so
    the map's ash ground (`AREA_ASH`, Dor Daedeloth) meets it in a ragged line.
- Measure before you change a size: the dev contact sheet (below) and `atlas.settlements.pieceFor(id).R0` (the
  piece's radius in km) show what the map really draws.

## Creatures

Beasts that wander the map are made in Blender by `tools/blender/make_creatures.py` (models in
`client/src/assets/models/creatures/`): sculpted from metaballs, decimated to the miniatures' faceted look, coloured
in their vertex colours, with each face's part (legs, trunk, ears) in the colour's alpha. Each kind is drawn as one
instanced mesh, its walk done in the vertex shader from those parts.

The kinds, their grounds, sizes and walks are in `client/src/atlas/creatures.js` (`KINDS`).

- **Mûmakil** (`mumak.glb`): herds of 3–7, cows and calves, on Harad's open grasslands south of Umbar's latitude
  (37.5°; none in Beleriand).
- **Horses of the Mark** (`horse-bay`, `-chestnut`, `-grey`, `-black.glb`): herds of 6–12 at grass on the plains of
  Rohan within reach of Edoras (the Rohirrim are the Horse-lords, TT III-2); drawn at twice the mûmakil's scale so they
  read beside them. A grazing ground is kept only if its whole wandering loop stays on open, gentle, inland ground.
- Drawn at ~0.06 km per metre close in (as the near trees are: a mûmak "greater than a house", TT IV-4), growing from
  afar to some fourteen pixels long. A click, or the kind's name in the place finder, opens its Tolkien Gateway card.

- **Sheep** (`sheep.glb`) and **ponies** (the horse models, in twos to fours) at grass on the Shire's farmland within
  some 100 km of Hobbiton ("a well-ordered and well-farmed countryside", Prologue; Merry's ponies, FR I-5).

- **Wargs** (`warg.glb`): packs in the Wilderland east of the Eagles' eyrie (Hobbit ch. 6), and the wolves of Hollin
  in TA 3018 (FR II-4).
- **Beorn** (`bear.glb`): a great black bear about his hall in TA 2941 (Hobbit ch. 7, 18).
- **Ents** (`ent.glb`): small groups striding on the open ground at Fangorn's eaves (under its canopy they could not be
  seen); two legs (parts 1 and 2) and swinging arms (part 6) (TT III-4).
- **Black Riders** (`black-rider.glb`): a hooded rider in a black cloak on a black horse, in ones to threes about Hobbiton
  in TA 3018, whose date is 23 September, the night Frodo left Bag End (FR I-3).
- A kind may live only at some dates (`when` in `KINDS`); each has its own call near the herd (`sounds.js`): the wargs
  howl, the Ents hoom, Beorn is silent.

Flyers come from the same script (`--only smaug,eagle,fellbeast`) and circle their places in `client/src/atlas/effects.js`
(`FLOCKS`, `FLYERS`): the wings are parts 1 and 2 and beat about a hinge along the body, the tail is part 3 and sways.
Each flyer's circle, height and phase are set once; the flight is worked out in the vertex shader, nothing per frame.

- **Smaug** (`smaug.glb`): "a vast red-golden dragon" (Hobbit ch. 12), his belly crusted with gems but for the bare
  patch on his left breast; round the Mountain, TA 2770 to 2941.
- **Great Eagles** (`eagle.glb`): over their eyrie in the Misty Mountains (Hobbit ch. 6) and Thorondor's over the
  Crissaegrim.
- **Fell beasts** (`fellbeast.glb`): "naked, and neither quill nor feather", webs of hide "between horned fingers"
  (RotK V-6), a black-mantled rider on each; over Minas Morgul and the Dark Tower in the War of the Ring.
- Ravens and crebain stay simple code-built birds: they are a few pixels across.

Ships (`--only ships`: `ship-elven`, `ship-ship`, `ship-corsair`, `ship-boat.glb`) sail slow circles on open water by
their havens (`effects.js` `FLEETS`): the Elves' white ships at the Grey Havens, swan-prowed as the Teleri's were
(Silm ch. 5); Gondor's at Pelargir and Dol Amroth; the Corsairs' black-sailed, oared ships off Umbar (RotK V-9); the
Lake-men's boats on the Long Lake. A hull is a loft of U-shaped sections with a deck, a mast, a yard and a billowing sail.

## Setting a piece into the land

Every setting below is keyed by place id. Each one carries a comment that cites the text it follows.

| Setting | What it does |
|---|---|
| `MOVED`, `MOVED_TO`, `TO_SHORE` | Move a piece off the data's sketched point to where the text puts it. Examples: Isengard 5 km north against Methedras, Osgiliath onto the Anduin's straight reach, and Beorn's house off the East Road. Roads that ran to the old point follow the piece. |
| `ON_RIVER`, `ON_ROAD` | Snap a crossing onto its river, or a roadside landmark (the Three-Farthing Stone) onto its road. |
| `FACING` (settlements.js) | The compass bearing of the piece's +Z axis. River and road pieces lay their water or road along an axis, so face that axis along the map's own river or road. Statues and gates face the traveller: the Argonath's kings stand at 350, looking north up the river toward those coming down it. |
| `PADDED`, `PAD_SHAPE`, `SINK`, `FRONT_ONLY` | Level the land under a piece. `PAD_SHAPE` sets the shape, `SINK` sinks the pad into a hollow (or raises it, if negative), and `FRONT_ONLY` levels only in front of a piece set into a slope. |
| `PAD_LAST` | Apply a pad after all the others, so it wins where another piece's pad reaches over it. Osgiliath's banks lie inside the reach of Minas Tirith's plain. |
| `LANDFORM` (heroes.js) and `landforms.js` | Shape land the map lacks, such as Nan Curunír, Amon Sûl, Fornost's down, the hill behind Henneth Annûn and the hill behind the Iron Hills gate. Heights are in metres, before the map's 9 times relief. |
| `GROUND_ONLY`, `GRASS`, `BLIGHT` | Lay a pad's ground (grass, blighted ground or ash) without levelling. Its edge is ragged, not a drawn circle. |
| `CLEAR_KM` | Keep the forest off ground further out than the piece's own plate. Clearings have ragged edges too. |
| `LAWN_Y`, `GROUND_ALL`, `HIDE_WATER`, `OWN_RIVER` (settlements.js, heroes.js) | Choose which of the piece's own grass and water gives way to the map's. A low grass bank that must stay (the ring round Weathertop's summit) needs `LAWN_Y` set below it, or the default 12 m cuts it away. |

**Rivers under a plate.** A pad never raises a river's channel outside the piece's plate. Where a river runs inside
the square plate but outside what the piece draws, `RIVER_CORE` (heroes.js) shrinks the protected core (Minas
Tirith's outer wall stands at about 0.82 of its plate; the Anduin's knee by the Harlond passes under its corner).
A haven's quays go on the map's water with `TO_SHORE`, hero or common piece (the Harlond). A common town or village kit a river
runs through steps to the nearer bank (`offRivers` in heroes.js: Calembel upon Ciril, Stock on its brook), clear of
the strip beside the river that pads never raise, on a small pad of its own; otherwise its flat ground disc hangs pale
over the falling bank. Havens stay on their water.

**A piece in a mountainside needs the mountain.** A cliff piece set into land lower than its own crown stands out as
a block or a lone spire. Raise the land round it from the text as a landform, never lowering anything: the
Mountain's southern arms either side of Erebor's Front Gate, the western arm ending at Ravenhill (`ereborArms`); the
mountain wall behind the Doors of Durin (`cliffBehind`). And keep grass pads (`GRASS`) off pieces in gorges: at
Helm's Deep the pad's grass painted the coomb's walls green as far as the pad reached, and without it they are rock.

**A river crossing the plate askew.** When a bridge must lie along the road (`FACING`) and the map's river crosses
the road at a slant, lay everything that follows the river (banks, quays, fords, the town edge) along a skewed line in
the piece: Tharbad measures distance from the river as `z + SK * x`. Find the slant on the map (the river segment's
direction turned into the piece's axes) and check the sign in place. The model's export mirrors one axis, so test a
position (a house left standing in the river) and a box's yaw separately; they flipped independently. The piece's own
river can be wider than the map's: put the quays at the map river's edge and let the outer arches stand over the
flood-plain.

**A cave mouth in a piece's own cliff.** The field's cliff rises across one grid cell, so a cave's back wall must
stand in front of the first cliff row (Front Porch: z = -8.1 before the row at -8.33), or the slope shows grey inside
the mouth. Put its floor on the piece's ground (`ground(0, 0)`), not at `LIFT`: two metres of ground in front buried
the lower half. A heavy `SINK` on a mountain pad leaves a rim in front that hides a low opening; a brow that juts
forward hides the top from the map's high camera.

**A gorge in a valley pad.** A valley pad (`PAD_SHAPE` with an `across` value) is far narrower than the piece's
plate, and the map's own mountains stand beside it over the piece's flanks. Fade a gorge piece's mountains down at
its sides and they disappear under the map's walls, leaving only the gorge's inner cliffs standing in the valley as
two blades (Helm's Deep). Let the piece's mountains rise all the way to the plate's sides and back, so they run on
into the map's walls, and fade only the open ground in front.

**Cliff tops the colour of the map's mountains.** Shade a piece's mountain tops no brighter than the map's own grey
rock about it (the West-gate: `0.6 + 0.22 * n.y`). Lit full from above, a cliff's top read as a pale mound standing
in front of the map's darker walls. A flat-topped cliff with sheer sides reads as a box: let the face climb on into
the mountain in crags and taper at the sides (the Dimrill Gate).

**Finding a coast.** Measure a haven's way to the shore with `atlas.atlas.coastAt(x, z)`: the signed distance in km
to the coast (positive inland), whose falling direction is the way to the sea. Do not measure by height: Sirion's
delta marshes lie at the sea's own level, and a height test moved the Havens of Sirion 4 km inland. The elven haven
kit's quay is its +Z edge: put the piece's centre about 0.3 km inland (`TO_SHORE`) and face it toward the sea
(`FACING`), or its terrace stands as a square plate out in the water.

**A lesson from Fornost.** A piece's own hill of faceted grass shows a checkerboard up close, and the lawn cut leaves
a saw-tooth at its foot. Raise the hill in the terrain instead, with a landform. Then drop the piece's grass
(`GROUND_ALL` with a high `LAWN_Y`) and lower the piece onto the terrain's crown (`Y_OFFSET`).

Bree goes one step further: its hill is laid over its levelled pad (`OVER_PAD` in heroes.js, `breeHill` in
landforms.js) to the very shape the Blender piece was built on, so the houses stand on the map's own ground. With
`GROUND_ALL` every soft material of the piece below `LAWN_Y` gives way, so what must stay (the hedge, the trees) is
built in a hard one (thatch, tinted green).

## Colour, streets and rock walls

- **Materials toned in the atlas** (`pieceValues` in settlements.js). White stone and ruin stone are drawn at about 0.6
  of their colour, a little warm, and thatch at a straw gold. At full colour the lit faces of Minas Tirith, Pelargir
  and Osgiliath clipped to one flat white, and thatch whitened to beige. One line there changes every piece of every
  age, so check Gondolin and Armenelos too after touching it.
- **Paint reflects the sky.** The paint material keeps full specular. A dark colour in paint (a black sail) catches the
  bright sky and reads pale grey, so dark cloth goes on a material of its own (Umbar's `sail_black`). A piece's water
  can be blue paint lying flat (the atlas draws it as water), which frees a material slot.
- **A plate above the sea casts a band.** A piece's ground standing high over the water along a straight edge throws
  a dark straight shadow along the whole shore. Bring the waterfront down to quay height and let the land rise inland
  (Umbar).
- **Towns are streets** (`street` in city_kit.py). Houses stand in rows along streets and lanes, facing
  them, their ridges along the way, with roofs of several colours and the streets paved. A `(polyline, sides)` entry
  builds on one side only: a haven's quay street has houses on the land side alone. Every town
  and city uses it. A scatter of boxes read as nothing from afar.
- **Pieces that are mostly land** (`landkit.py`): `Land` meshes a height function on close-set rings and answers `at(x, z)` with
  the height of its own facets, so roads, waters and fires are laid on it (`lay`), run downhill (`fall`) or wind round it
  (`spiral`). `cliff` builds a rock face as jutting blocks (`blocks`), `rockface` paints its strata, `cave` opens it, `scree`
  strews its foot. Used by the Meneltarma, Mount Doom and the Argonath (`wonders.py`), the gates of Erebor, the Iron Hills and
  Ravenhill (`delvings.py`), the eagles' eyrie, the Front Porch, Shelob's lair and Mirkwood (`wilds.py`), Thangorodrim
  (`thangorodrim.py`). Rock seen from far needs a wide texture (`b.uv_k` 2 or more), or it turns to fine stripes.
- **The same place at another date** is a second piece (`DATED` in heroes.js): the Front Gate under the Dragon and restored, the
  stone-giants on the Front Porch and the spiders' Dwarves only in TA 2941.
- **A gate in a mountain wall** (`cliff` in landkit.py): a broad sheer wall the whole
  width of the piece, rising behind toward the map's own cliff, not a cluster of peaks. A lone peak stood out as a
  pyramid in front of the cliff at the West-gate.
- **Long slopes as crags** (`polar_field(..., jitter=, tris=True)`). Rings of long quads radiating from a centre read
  as a fan of stripes (Barad-dûr's spur). Jitter the ring's vertices round and split the quads into triangles with
  alternating diagonals.
- **Rock on a dark-culture piece.** The client darkens every material whose name has "rock" (and basalt, iron) on
  a `culture: "dark"` piece. Grey rock that should stay map-grey there goes on another material, such as
  `erebor_scree` (Cirith Ungol's spur).
- **leaf() needs a margin.** make_map_free's `leaf()` deepens a PAINT colour only when green beats blue by 0.06.
  The shading on an ico's faces (×0.72–1.08, ×0.7 on backs) can push a shaded face under that test, so it stays
  pale while its neighbours go dark: a pale band across a crown. Pick greens well clear of the line. A pale
  grey-green kept out of `leaf()` reads white on the map.
- **Nothing below y = 0.** The map's terrain covers whatever a piece puts below its base. A quarry pit or sunken
  court must be cut into raised ground (Ondosto's quarry is in a broad low hill), not dug below the plate.
- **A piece's high water stays.** A `HIDE_WATER` piece gives way to the map's lake or sea only below 12 m. A stream
  or pool high on its cliff still shows (Eithel Ivrin's young Narog). Falls get their streaks and foam from `FALLS`.
- **Flat paint on rolling ground sinks.** Fields and roads laid as a few big quads at ground + 0.5 dip under the
  terrain between their corners. Lay them in short segments (`ribbon`, `_fields`) and lift them a little; plots
  raised 2.4 m with a hedge-bank about them sit clear of the map's own ground.
- **Cliffs as faces, not blocks.** A cliff drawn as one smooth step of the heightfield reads as a mesa. Let its lip
  wander (a sum of sines), break it into two steps with a ledge, jitter the grid (`field(..., jitter=0.22)`), paint
  the steep faces grey, and stand tall squashed icos along the face with talus below (`_crags` in
  beleriand_realms.py: Eithel Ivrin, the Falls and Gates of Sirion).
- **A small isle on a larger map isle.** Where the map draws the island bigger than the piece (Tol Uinen), the
  piece is the island's crown. Sea-stacks, quays and ships on its rim would stand on the map's grass, and
  `effects.js` sails the ships instead.
- **A piece's trees at the map's scale.** Trees on a woodland piece are drawn as big as the map's own trees around it
  (the Elvenking's beeches, Henneth Annûn's woods), and the greatest trees of a place taller than the wood (Caras
  Galadhon's mallorns). At life size they read as shrubs beside the map's woods.

## Cities: the city kit

Since 27 December 2026 the cities, towns and forts of every age are built with one set of tools, `tools/blender/city_kit.py`.
A city made of plain boxes read as a pile of blocks however many boxes it had; what makes it read as a city is houses standing
shoulder to shoulder along streets, windows, roofs of several colours, and walls and towers with a foot, a crown and battlements.

- **`Style`** is one people's way of building: wall and roof materials and colours, window shape, roof pitch, share of hipped
  roofs, dormers and chimneys. Each people has its own (Gondor's in `gondor_cities.py`, Arnor's in `arnor_cities.py`, Rohan's, Bree's and
  the Northmen's in `western_towns.py`, Númenor's in `numenor_towns.py`, the Noldor, Falathrim and Khazâd in `beleriand_towns.py`, Tirion,
  the Teleri and Valmar in `aman_towns.py`, the Shire's in `strongholds.py` and `shire_halls.py`).
- **Building blocks**: `house`, `court_house`, `hall`, `dome`, `round_tower`, `square_tower`, `gatehouse`, `wall_run` and `wall_loop`,
  `colonnade`, `statue`, `fountain_`, `tall_ship`, `crane`, `terraces`, `deep_gate` (a gate in nested jambs, for cliffs and mountains).
  `street` lays houses along a way; `Plots` keeps them off each other, so book the squares and halls first (`plots.add`).
- **Walls are walked with their outer face on the left.** A ring is `[P(tau * (i + .5) / n, r) for i in range(n)][::-1]`.
- **Ruins** (`ruins_kit.py`) has the same functions with the roofs gone and the walls broken, so a city's ruin is the same
  function called with the other kit (`fornost`, `annuminas`, `tharbad`, `osgiliath`) and stands on the same plan.
- **Other modules**: `gondor_forts.py`, `shadow_forts.py` (the Enemy's), `strongholds.py` (the Hornburg, the Isenmouthe, Michel Delving),
  `isengard.py`, `dwarf_halls.py`, `elven_towns.py`, `eastern_cities.py` (Umbar, Dale), `shire_halls.py`, `woodland_halls.py` (the
  Elvenking), `tall_towers.py` (every lone white tower, from one builder `great_tower`), `wayside.py` (inns, villages, manors).
  Landmarks without a city: `landmarks.py` (the stone trolls, the Last Bridge, the Barrow-downs, Old Man Willow, the Greenfields, the
  Back Door...), `vales.py` (Dunharrow, Erech, the Fords of Isen, Cormallen), `waters.py` (Rauros, the Carrock, the Ford of Bruinen, the Cross-roads)
  and `meneltarma.py`.
- **A place's story is a second piece.** The muster at Dunharrow, the flood at the Ford of Bruinen, the host at Cormallen, the mound at the
  Fords of Isen and the Dwarves at the Back Door are pieces of their own (`<place>-muster` and so on, `hero_for` null), and `DATED` in
  `heroes.js` swaps them in for their dates only; the same function draws both (`scene=True`).
  `dwarf_halls.Onto` lets the kit build on the older shadow set's builder.
- **Budget**: the greatest city up to some 80,000 triangles (Tirion alone, the showpiece, 96,000), most under 50,000, a kit under 25,000. At most four materials (asserted).

What the round taught:

- **Vertex colours are linear, and the map's daylight is strong.** A colour that looks right in Blender is much paler on the map.
  Whitewash wants 0.7–0.8, not 0.95; dark stone 0.04–0.06; stone held by Orcs 0.11–0.14; iron and dark roofs 0.014–0.03. Yellow leaves,
  corn and flowers bleach to cream unless their blue is under 0.1.
- **Corners are darkened at build time** (`ao_bake.py`): each piece casts rays about its faces and writes the shade into its vertex
  colours, so streets and eaves have depth on phones too, which draw no shadows. Set the reach with `b.ao = {"reach": metres}`.
- **Windows light at dusk by their colour**: upright PAINT faces of exactly `GLASS` (0.13, 0.16, 0.21) or `PANE` (0.98, 0.86, 0.5). A dead
  city's windows take another colour. `GLOW` glows by day too: its colour is the light's.
- **The map's meadow, in paint, is (0.29, 0.325, 0.05)** (`GRASS`, `MEAD`). Use it where a piece's ground must match the map's. The
  grass material tinted green looks emerald beside it.
- **Flat blue paint is water** (blue over red by 0.15 and at least green): a fountain wants it, a blue roof must not be flat. A piece in
  `HIDE_WATER` loses it all: the Elvenking's stream is a dark teal that the rule does not catch.
- **Very large pieces scale their textures** (`b.uv_k`; Isengard 4.5), or the stone tiles into a fine noise.
- **Turn the piece to the map's road** (`FACING`), and end the piece's own road just outside its gate: two roads at an angle
  look like a mistake.
- **A quarry, a pool or a ditch needs raised ground**, uneven at the rim: a square rim looks like a table.
- **Flower beds are a low bank of leaves with small, muted blooms** (`shire_halls.beds`). Coloured squares look like toy bricks.
- **Leave the ground out.** A landmark's own square of turf shows as a slab with cut edges on the map. Model only what stands up from
  the ground, with its feet some metres under it, and let the map's own land run between.
- **Turf in paint keeps its red near its green** (green at most 1.15 times red): `leaf()` takes anything greener for foliage and
  turns it nearly black.
- **Where the map's land buries a piece, cut the land** (`OVER_PAD` in heroes.js with `harrowdale` or `steepBay` of landforms.js), and look
  at it on the all-ages sheet too: its terrain is another one.
- **A bridge bears its road** (`BEARS_ROAD` in heroes.js): it stands where the road crosses the river, and the road is led straight over it.

## Checking the pieces

Open `atlas.html?dev`. In the console, these helpers are available:

- `__sheet(ids, {cols, rows})` draws a contact sheet of pieces in place. An id may be
  `[id, distanceFactor, bearing, elevation]`, so you can look from in front of a piece that is set into a slope. The
  default view from the south-south-east can sit inside a mountain, as at Helm's Deep, Minas Morgul and the West-gate.
- `__heroes()` lists every place that has a piece.
- `__look(x, z, distance, bearing, elevation)` points the camera.
- `__lk(id, k, bearing, elevation)` points it at a place's piece from `k` times its radius. The contact sheet's
  copies of a WebGPU canvas sometimes come out blank; `__lk` and a screenshot never do.

Review a change on a sheet of the pieces it touches, both close up and from afar. Then check the pieces' distances
against `data/checks/distances.json` (`python tools/check_distances.py`).

## Village kits and their variants

A kind of place can have several kits. `KIT_OF` (settlements.js) picks a variant by place id: the Shire's road
villages get `village-hobbit-lane` (Frogmorton, Waymeet), and its villages by water get `village-hobbit-water`
(Budgeford, Willowbottom). The rest take the plain `village-hobbit`. Every variant is drawn from the text (the
inn, the mill, the holes in the banks), never from a picture.

- **Lay a road village along its road.** Kits in `ALONG_ROAD` turn their lane to the map's nearest road
  (`roadBearing`), keeping the front to the south side. A lane at an angle to the map's road reads as a mistake from
  any distance.
- **Holes look south.** Kits in `SUNNY` face south (±30°) when nothing else sets them, so the smials' doors catch the
  sun. A random bearing turned Tookbank's holes to the north.
- **Banks, not slabs.** A bank of hobbit-holes is built with `bank()` (shire_villages.py): rounded at the top,
  steep at the face, falling away at the ends and the back. A box-shaped bank read as a concrete slab, and the lawn
  cut left its edge as a hard line.
- **Kits and the lawn.** A kit's own grass gives way to the map's below 5 m (`lawnY` and `lowCut` both 5), so a kit
  must keep its banks and hedges above that, or in a hard material. Keep the lane colour dark (`LANE`): pale lanes
  read as white strips from afar. Hedge greens must sit high enough that `leaf()` turns them mid-green, not black.
- **Kits off rivers, not onto each other.** `offRivers` steps a kit to the far bank if the near one would cover
  another kit. Before that, Budgeford's mill-pond hid under Whitfurrows.

The Northmen's village (`village-northmen`), Beorn's hall, the Rammas gate (Forannest and the causeway forts) and
the ruins of Annúminas were made in the same round (`northern_pieces.py`, `gondor_pieces.py`).

The political map of the Third Age shows some places whole before their ruin (docs/REALMS.md): `annuminas-whole`,
`fornost-whole`, `amon-sul`, `tharbad-whole` (`arnor_cities.py`) and `osgiliath-whole` (`gondor_cities.py`), each on its ruin's
layout so it stands on the same pad, and `minas-ithil` (Minas Morgul's builder in white stone). They have no place of their own
(`hero_for` null) and are drawn at the landmarks' scale by `period.js`.

## The First Age's realms

Every walled place, haven, delving and village of Beleriand in FA 450 has a hero piece of its own
(`tools/blender/beleriand_realms.py`, listed in `make_map_beleriand.py`, catalog `map/beleriand/`):
Himring, Barad Eithel (with the Well of Sirion), Barad Nimras, Vinyamar, Eglarest and Brithombar (harbours, moles and
swan ships), Belegost and Nogrod (carved gates in the Ered Luin), Bar-en-Danwedh on Amon Rûdh, and the Edain's
House of Hador, the Haladin's stockade in Brethil and Ladros. Each is drawn from its chapter (cited in the catalog
notes). The havens and Vinyamar are moved onto their shores (`TO_SHORE` in `heroes.js`); pieces set against
mountains level only the ground before them (`FRONT_ONLY`). A piece's own hill or mountain must slope to nothing
inside its plate (`_hump`): a mountain cut off at the plate's edge stands on the map as a square block.

Landmarks too: Eithel Ivrin (falls into the map's own pool, on its north shore), Sarn Athrad and the Brithiach (stony
fords set on the map's Gelion and Sirion, drawn larger to span them), the Falls and the Gates of Sirion, Haudh-en-Arwen
(Haleth's mound ringed with stones), Amon Ethir (Finrod's terraced Hill of Spies). **Rock in paint must be dark**:
vertex colours are linear, and a mid grey (0.56) renders near-white in the afternoon sun; landmarks without buildings
use the textured ROCK material instead (`_paint(rock_mat=ROCK)`).

The Siege of Angband, the date's own story (Silm ch. 13): three camps of the Noldor's leaguer on Ard-galen facing
Thangorodrim, one model (`leaguer-angband`, its `hero_for` a list) set at three named points (`EXTRA_POINTS` in
`heroes.js`, First Age only): the Leaguer of Angband, Fingolfin's horsemen, the Watch of Dorthonion. A catalog entry's
`hero_for` may list several places: one file, downloaded once.

Life in Beleriand (`creatures.js`, `effects.js`): the Noldor's horse herds on Ard-galen and in Lothlann, the Edain's
flocks in Dor-lómin and Ladros, Círdan's swan ships off Eglarest and Brithombar. The First Age's snow is reckoned 5 °C
milder (`weatherUniforms.mild`): at the Third Age's gradients Beleriand's uplands lay under snow by September.

## The Second Age: Númenor

Every place of Númenor has a piece of its own (`tools/blender/numenor_pieces.py`, listed in `make_map_numenor.py`,
catalog `map/numenor/`), each drawn from UT's "A Description of Númenor" and "Aldarion and Erendis" and the
Akallabêth (cited in the catalog notes):

- **The Meneltarma**, the age's signature piece: a landform drawn at the terrain's 9x relief (`SCALE_OVERRIDE`
  0.009 all ways, modelled a ninth as broad as life). Five grassy roots, a steep pillar, the sunken unbuilt Hallow on
  top, the kings' road climbing a turn and a half as a white ledge from the south to the north lip, the tombs of
  Noirinan at the southern foot and the Siril's spring (Noirinan's own place has no piece: `NO_MODEL`). It stands on
  a plain levelled for it (`placeLandforms`), and the Eagles of Manwë circle it until Tar-Ancalimon's day.
- **Armenelos** (`tools/blender/numenor_cities.py`): the greatest city of Men, drawn as one: four walled rings on its
  hill, 1.3 km across, five ring streets of houses with blue-grey and gold roofs, gate-houses at the four quarters,
  domed halls, gardens. On the crown are the court of Nimloth, the King's House with its golden dome and Elros's
  tower with the eagles' eyrie. From SA 3262 the map swaps in `armenelos-temple` (`DATED` in `heroes.js`): Nimloth
  gone, Sauron's temple in the midst, smoke rising from it (`effects.js`). The pavement is a warm mid-grey (`PAVE`),
  not white: on white streets the white houses vanished and the city read pale and thin. About 49,000 triangles;
  keep it near that.
- **The havens**: Rómenna (`numenor_cities.py`): two curved walled moles with a light-tower at the harbour mouth
  on each side and a chain boom between them, store-houses and slipways along the quay, twelve ships, streets of
  houses behind, Vëantur's house. Also Andúnië (the town
  on the shelf and up the cliff, the Lords' house above, an Elvish ship), Eldalondë (golden mallorns of Nísimaldar),
  Calmindon on Tol Uinen with the Eämbar, Nindamos among the Siril's reeds. Their own sea gives way to the map's
  (`HIDE_WATER`).
- **Towers and houses**: Oromet (Tar-Minastir's, from SA 1731), Tar-Meneldur's star-tower by Sorontil, Ondosto by
  its quarries, the White House of Erendis in Emerië and Hallatan's Hyarastorni, with flocks (and the
  `numenor-flocks` creatures on the downs about them).
- **Middle-earth**: Vinyalondë at the Gwathló's mouth (wood-stores, slipways, fort and palisade) and Ost-in-Edhil
  (the House of the Mírdain with its forges).
- Kits `town-numenor` and `village-numenor` (culture `numenor`: the living realm; `numenorean` stays the Third Age's
  ruins).

**Grass in PAINT flips colour.** `leaf()` deepens clearly green PAINT faces to the map trees' greens, and a ground
colour near its threshold flips face by face with the noise, a camouflage of two greens. Use the photo grass
(`GRASSP`) for ground, or a PAINT green well clear of the threshold (g/r under 1.1).

## The Elder Days of Middle-earth: Cuiviénen and Utumno

Two pieces stand on the map of the Years of the Trees east of the Great Sea (`tools/blender/elder_days.py`, listed in
`make_map_aman.py`'s catalog and exported beside Aman's pieces):

- **Cuiviénen** (`place/cuivienen`): a horseshoe of red cliffs about a dark pool, a white fall coming down the great
  cliff at the back, three vales, a birch grove by a brook, a firwood on the hill-side, the Wild Wood on the heights,
  and stars on the water (the `GLOW` material, as for the Trees). From the text: the bay under the Orocarni, the cliff
  and its waterfall, the valleys, the birches and the firwood (Silm ch. 3; NoME). Its front (+Z, the bay's mouth)
  faces west to the Sea of Helcar (`FACING` 270); its fall is in `FALLS`, so it moves.
- **Utumno** (`place/utumno`): what was left four centuries after the Valar broke it. A ring of black crags thrown
  down in two places, a broken gate with one door flat on the ramp, two shattered towers, the unroofed nave with a
  few pillars and one rib still standing, three pits (a few embers deep in two, ice in the third), snow on every
  ledge. From the text: delved under the Iron Mountains, vast and cold, its gates broken and its halls unroofed
  (Silm ch. 1, 3). Its gate looks south.
- **Angband in ruin** (`place/angband`, `angband-ruin`): a snowy black mountain wall with a sheer cliff, the great
  gate in it with its piers broken and its arch fallen, the iron doors thrown down, two shattered towers and the
  stumps of the forward wall before it, the mouths of lesser vaults. The Valar did not search out its deep places
  (Silm ch. 3); Melkor came back in YT 1495 and delved them anew under Thangorodrim (Silm ch. 9). So the piece shows
  only before YT 1495 (`UNTIL` in heroes.js). After that the place is in `NO_MODEL` again, and Thangorodrim's piece
  carries the gates. `noModel(id, heroFor)` is the test to use, not `NO_MODEL.has`.

Every shape and measure of these is ours. They are drawn larger than the common scale (`HERO_SIZE`), since they are
looked at from as far off as a continent is.

## Pieces made of light

The Two Trees (`tools/blender/aman_trees.py`) are the first pieces that shine. Lessons from building them twice:

- **A fourth material, `free_glow` (`GLOW` in `make_map_free.py`).** A face in it is made of light: its vertex colour
  is the colour of its light. The client (`settlements.js`, kind `vc-glow`) makes it emissive, glittering a little;
  cool colours follow Telperion's hour and warm ones Laurelin's (`glowUniforms`, `tree-shine.js`), and light lying low
  on the piece (the vats, the rills) is hoarded and stays lit. Any later lamp can use the material: it is simply lit.
- **Emit the colour squared, not the colour times a large number.** Pale colours times 2 went white under the bloom
  and lost their hue; squared (cubed for the vats) they keep it. Paint the light deeper in Blender than it should look.
- **A crown needs volume before it needs detail.** Telperion as flat plates on bare stems read as a snowy fir, and
  the sky showed through him. What worked: cushions (`mass(..., under=0.3)`: domed above, nearly flat beneath, so the
  silver underside is one bright ceiling seen from below), the widest tier in the middle and not at the bottom, the
  heart of the crown filled about the great stems, and few light faces on top (they checker a dark crown from above).
- **Where the effects stand comes from the piece.** The piece function sets `fn.extra` (each crown's centre, radius
  and half-height, the trunks' feet, the vats; model metres) and `make_map_free.py` writes it into the catalog entry;
  `effects.js` (`treeLights`) places the glow, the veil, the falling dew and the sparks from it. Change the model and
  the lights follow.
- **The Light tier** has no bloom and fewer motes (no sparks): the piece must look lit by its emissive faces alone.
  Check it with `?quality=low`.
- **Tirion** (`tirion_city.py`, `tirion`; the showpiece, a builder of its own apart from the city kit; the why and the
  sources are in `docs/research/2026-12-tirion.md`): Túna is a hill with a profile (its brow 96 m up, its foot at some
  316 m, folds and gullies; toward the foot its normals turn up and its colour goes to the plain's, so no seam shows),
  the city crowning it in five white terraces, the crystal stair climbing a spur on the seaward side (+Z) in six tiers,
  the road to Valmar going down the west side, gardens hung on the slopes on white walls, groves, the Shadowmere at the
  foot. Its three materials are known to `settlements.js` by name: `tirion_marble` (a glow where the light grazes, the
  sky's cool in the shade, glints on the paving), `tirion_crystal` (a light within; and every lamp, which is crystal in
  a colour whose red is 0.9 or more, so it shines whichever Tree wakes: the glow material goes dark with its Tree),
  `tirion_meadow_paint` (the slopes, tinted per atlas to the ground's green). `fn.extra` carries `lamp` (the Mindon's
  lamp: `mindonLamp` in `effects.js`, a halo near and a four-rayed star from afar) and `lights` (every lamp and lit
  spire: `tirionLights`, one instanced sprite). Traps: a flat blue face in the paint material is drawn as water, so
  slate roofs keep a pitch of 28° or more; marble painted for the Trees' light burns out under the Sun, so the map of
  all the Ages tints it down; a flat ring-city on a wide disc reads as no hill at all.
- **Ungoliant's ravine** (`ungoliants_ravine`): the spider herself is the piece. She straddles the cleft's head over
  her pit, legs planted on the crags (three jointed lengths each, the knees high, violet bands at the joints), her
  eyes in the glow material. A black body on dark rock lost its shape: `_sheen` lights the faces that look up in a
  dull violet, so the abdomen, the head and the legs read against the near-black, purplish crags.
