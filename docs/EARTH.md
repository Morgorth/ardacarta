# Arda and our Earth

`client/earth.html` tells a fan theory as one short film (about 3½ minutes): Arda is our own world in a forgotten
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
an eased curve through all its keys (monotone cubic, `curve()`), so the picture never halts between chapters.

The controls are the atlas's own (the user, 2026-12-13: "the controls are horrible, re-use what we have on the normal
map"): the title cartouche with its language switch and menu (the chapters as the atlas's seals, and the way back to
the atlas), and the story card of the journeys and realms (`.journey-bar.realms-bar.parchment` in `atlas/atlas.css`):
the chapter's words and source, a timeline dot for each chapter, a thin line that scrubs the film like a video, and
◂ ▶ ▸ and the voice. Read aloud, the film waits at a chapter's end for the voice to finish. The hand on the view is
the atlas's too (the user, 2026-12-13: "quite hard to control the camera as soon as the map is round"; a drag used to
swing the camera round a fixed point, which on the globe spun in place): one finger or the left button drags the map,
on the globe turning it under the finger (`panBy()`: the screen drag solved onto the plane's two directions where the
camera looks, so it works flat or bent), and glides on when flung; two fingers pinch about their middle, twist to turn
and slide together to tilt; the wheel zooms toward the cursor; the right button or shift turns and tilts; a double tap
comes closer. When a new chapter starts while the film plays, the viewer's view eases back to the film's, unless a
hand is still on it. On a phone the card lies across the bottom, so the picture's middle is moved up
into the room above it (`frameView()`: a camera view offset, and as much farther back).

**The story first, the reveal at the end** (the user, 2026-12-13: "remove the part of the earth story in the text
boxes, and stop comparing against the real world until the very end, like a reveal"). The cards tell only Arda's
story; no Earth name shows until the chapter "And if it were our world?", where Arda's names get ours under them
(`EARTH_OF`), and "Middle-earth today", where today's countries come under Middle-earth's places (a tap says which
country a place is in, only then). The journeys (`JOURNEYS`: the Great Journey, Fingolfin, the Host of the Valar,
Elendil's flight, the last ship) are dashed lines drawn under every name, with a light at their head and, while they go, who is travelling named by it (the Elves, Fingolfin, the Host of the Valar, Elendil, the last Elves). The menu, open,
goes over the story card. At the end Oxford and Rome are named first, beside their dots where there is room, so the
two places the theory hangs on keep their names among Middle-earth's.

| Chapter | What is seen |
|---|---|
| The flat world | a dish in the Outer Sea, one land in the middle: no Aman, no lands of the East |
| The Two Lamps | Illuin, Ormal, the isle of Almaren in the Great Lake; the Spring of Arda (`spring`: the land's paint pulled toward green, not the northern snows, until the Lamps' fire spreads); Utumno dug in secret in the north (its piece rises at 23 s, not before the Lamps) |
| The Lamps fall | the seas of Helcar and Ringil fill the holes (Helcar wider than the built map's lake, `HELCAR_SEA`: on Tolkien's map a great inland sea, here only as wide as the room between Mordor and Cuiviénen on its eastern shore allows, and only until the War of Wrath); a few bold cracks round each Lamp (fewer and thinner further off); the land breaks: Aman drifts west, the East Land and the Dark Land east, both torn shores glowing while they part (world.js: the sea where a piece lay, found by sliding each piece in by its whole offset) |
| The Sundering Seas | Aman walled by the Pelóri and lit by the Trees, across Belegaer |
| The Elves awake | Elves at Cuiviénen; Utumno broken by the Valar soon after (its piece and name go at 60–62 s); the Great Journey drawn west over the Misty and Blue Mountains to the Falas, then over the sea to Eldamar |
| The Grinding Ice | the Darkening (Ungoliant kills the Trees: their light goes out under her Unlight, a ragged dark sprite swelling over Valinor, not depth-tested; the dead Trees' piece stands), then the Helcaraxë (broken floes painted on the sea of Arda's map in the strait, from the land's breaking on: `ice`, fading as the far lands take our shapes) and Fingolfin's march over it from Araman to Lammoth and Mithrim |
| Beleriand | the first Moonrise and Sunrise out of the West (made from the Trees' last flower and fruit; named under them as they rise), then Beleriand, Angband, Menegroth, Gondolin, Nargothrond |
| The War of Wrath | the Host of the Valar sails from Alqualondë and marches on Angband, Eärendil's star (a soft sprite) over it; Beleriand broken and drowned, its pieces going down with it, Lindon left (and named, a JS-side name with its own era, till the Third Age's names come); the Iron Mountains gone |
| Númenor | the star-shaped isle, rising from the Meneltarma outward |
| The world made round | the Downfall; Elendil's ships flee to Lindon; Aman taken away, the flat world bends into a globe; the Straight Road, named out in the dark past the rim |
| The Third Age | Middle-earth close, still Tolkien's (the camera then comes down over Gondor at ~149 s, where its pieces, 1.6 times the older ones' scale, stand), with its great rivers (the atlas's hydro layer, `RIVERS` in earth_world.py; the Anduin named close up; Beleriand's too, `FA_RIVERS`, until it drowns; of Ossiriand's six streams only Ascar and Adurant, the rest drew a ladder); round it the far lands already take our shapes |
| The world we know | the last ship sails from the Grey Havens into the West; the Fourth Age and after, ~6,000 years (Letters 211); Middle-earth too becomes ours |
| And if it were our world? | the reveal: Arda's names with ours under them (each claims room for both lines); Eärendil's star beside the globe as Venus (Letters 297: Earendel); Beleriand named under the sea west of Ireland, Númenor's shore dashed by the Azores |
| Middle-earth today | today's countries under Middle-earth's places |

`?scene=N` opens at chapter N; `?t=S` holds the film at S seconds (for checking by eye). With `&dev`: `&speed=N` plays N times
faster, `&set=bFar:0,b:1` holds world uniforms after the timeline sets them (to find which layer draws what). With it
a straight "coast" north of Middle-earth at 124-142 s was traced to the Second Age land of `arda()` in
tools/earth_world.py: Beleriand's region was swapped for the Third Age map's land even past that map's box, where it
reads as sea, and swapped edge to edge, so the far north ended in ruler-straight lines. Now the swap is only where the
Third Age map has data, and blended over ~7° in from the region's edge, the distance wobbled by slow noise of a few
degrees (blending alone only moves a straight line inward; a wobble of a degree or two still read as a ruler line, and
one of five with no bias let the old land fill half the drowned sea). Then (the user, 2026-12-13: "after the drowning
of beleriand, coast of ME isn't right: it still has land and the blue mountains") the swap took in only Beleriand's
region, and the blend ran in from its edge, which lies along Lindon: a hook of old land stayed west of the Blue
Mountains and a strip north of Lindon, and the Gulf of Lune was hardly open. Now all of Middle-earth takes the Third
Age map's shore (within 8° of its land; the Atlas's lakes kept), the blend runs in from that map's own edge, and past
its northern edge its last row is carried on ~220 km (a ragged limit, faded out before it): the old land gives way out
in the northern ice, which still joins Middle-earth to the west as on Tolkien's map of the world after Morgoth's fall.
Thin cracks of sea left in the ice there are closed.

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
small texture whenever `w` moves; the mesh, its pixels, the trees and the peaks all read it. It is written by the
material's `fragmentNode`, not its `colorNode`: through `colorNode` three's output stage clamped it to 0..1, so every
negative offset read as 0 and the ground slid away from its names and miniatures wherever the land moved west or
south (found 2026-12-13: Andúnië in the sea, Mordor's names beside its ash; the JS warp and the field now agree to
1e-4 rad, checked by reading the field back). Arda's and the Earth's
signed distance to the shore are blended by `b`, so coasts flow instead of cross-fading; `b` stays low (the shapes
Tolkien's) until the Fourth Age, as the user asked. The rest of the world follows its own `bFar` (`meAt()`: an
ellipse round Middle-earth keeps `b`): what Aman and the far lands were by the Third Age nobody knows, so they take
our shapes from then (the user, 2026-12-13: "start shaping Aman into Americas earlier, during the 3rd age").
The drift is split the same way: the pairs inside Middle-earth (`ME_PINS` in world.js: Hobbiton, Rivendell, Minas
Tirith, Mordor's places...) follow their own track `wMe`, held at 0 until the Fourth Age, so the Third Age's map is
Tolkien's, whole; before, Mordor already drifting toward Turkey stretched the land between Minas Tirith and the
Ephel Dúath into a smear.

**Arda** (`tools/earth_world.py`) is our atlas's own map at its true size (Hobbiton at Oxford): the all-ages sheet
where it reaches, the built map of the Years of the Trees round it, and beyond them the rest of Tolkien's world after
the Ambarkanta, redrawn from its relations, never traced: the Hither Lands east to the East Sea and south to the Sea
of Ringil, the Northern Waste, the Dark Land, the East Land and the Walls of the Sun, Aman running on south along the
western rim. The far lands' biome patches are softened across their edges (a masked gaussian, as for our Earth):
flat, they read as camouflage from afar. The shore has three moments: the days of the Lamps (no Helcar nor Ringil, the Great Lake with the isle
of Almaren in its middle), the First Age, and after the War of Wrath (Beleriand drowned). Númenor rises from its
middle: inside a circle round the Meneltarma, land may be only within a radius that grows with `num`, so the mountain
comes up first and, at the Downfall, goes down last (a first version lerped the whole circle toward deep sea, and the
tips of the star, which reach past it, came up first as a ring of islets).

**The one land of the Lamps.** The user's story (2026-12-13): in the days of the Lamps the world is flat and there is
one land, no Aman and no lands of the East; when the Lamps fall the land breaks and Aman tears away into the West (the
East Land and the Dark Land into the East); the world is made round only at the end of Númenor. Tolkien's own texts
have the Lamps, Helcar and Ringil, not this breaking; the chapter's source line says it is the film's telling.
`land_pieces()` in `tools/earth_world.py` finds the three lands of the built map that drift (by a place in each),
writes their mask on the warp plane (`build/earth/arda-pieces.png`, each keeping ~1.3° of sea along its shore so its
shelf goes with it) and, for each, the shortest whole slide toward the middle land that brings a good stretch of its
shore against that land's: half to three quarters of it (`PIECES`' `meet`), so they overlap the middle land's edge
and close round it (with a fifth or less, wide inland seas stayed between and the opening showed a ring of lands
round a sea, not the "one land" its card speaks of). The film's `join` track holds them slid in
(1) until the fall, then lets them drift out (to 0 by 41 s). In the shader (`ardaPick`), while `join` is above 0
each point looks at the middle land and at the three pieces slid in, takes the one with land (or the shallowest sea),
and is open sea where a piece has gone from; trees, peaks and names on a piece slide with it (`piece` in
earth-world.json's names). A slide keeps a piece's shape; a first try that pulled each piece in by a different amount
at each angle squeezed Aman's northern arm into a sliver.

**Detail, the atlas's way.** The atlas draws its ranges as pieces on a band of height and its woods as little trees;
the film does the same. `arda-trees.bin` holds a tree at most every ~10 km where the biome is a wood (three kinds:
broadleaf, fir, the dark old woods) and a faceted, snow-capped peak on high ground, for Arda and for our Earth. The
page stands them by instancing; each finds where its point of the map is now by a few rounds of the warp's field in
its vertex stage, grows only on the land of the moment (Beleriand's woods go down with it; the Iron Mountains' peaks,
`gone` in earth-world.json, with them, and their ridge and paint by the G channel of arda-pieces.png) and Arda's give way to ours as the shapes change. The ground's heights above
1200 m are squeezed so that the peaks, not a wall, make the ranges. Trees show only close up; the relief is drawn
higher the farther the eye.

**The Spring of Arda.** Under the Lamps the land grew (Silmarillion 1). `arda-spring.bin` (`--spring`, and at the end of
a full build) sows woods in patches over the Lamps' one land within 40° of Almaren, read from the built maps' Lamps
channel; their seeds are raised by 2, and the page shows them only while `spring` holds (they burn with the fall). They
are drawn 3.6x the other trees (at 2.4x the 'multitude of growing things' read from the dive as a bare green plain): the camera's dive to Almaren between the two lights stays far enough out to keep both
in view. The ground takes a deep green there too, the pale ring of paint round the Great Lake included. The Lamps'
halos fade to their rim by the angle of view (drawn even, close up they were flat pale discs), and their bloom eases
when the camera is close. The land breaks in rays from where each fell (and about Utumno, Angband and Númenor): a
noise read on a cylinder round the blow, angle by radius, with a few rings close in. Before the Lamps the world lies in
a dim twilight (`amb` 0.4 from the first frame), so their coming brightens it; lit by day, it had darkened. The Lamps'
point lights, which light the pieces and trees, are at 0.9 of `lampI`: both reach Almaren, and at twice that its green
isle burned white.

**Ulmo's island.** Past the shore of Beleriand the Great Journey's head rides a faceted island (`ISLE`: green top, a
hill, grey rock sides) with five of the column on it, to the Bay of Eldamar, as the Elves' card and Silmarillion 5 tell.

The atlas's own miniatures stand in their chapters, far larger than life, rising out of the ground and sinking back:
Utumno, the Two Trees, Tirion, Valmar, Alqualondë, Ilmarin, Cuiviénen, Thangorodrim, Menegroth, Gondolin,
Nargothrond, the Meneltarma, Armenelos, Andúnië, then Hobbiton, Rivendell, Minas Tirith, Orodruin, Barad-dûr,
Orthanc, Edoras, Erebor, Caras Galadhon, Dol Amroth and Umbar (`PIECES` in main.js). Their square tiles of ground are
cut round. The pieces of drowned lands (`sink`) go down under the sea with their land rather than shrinking in place
over it, the Meneltarma last; the towns' names go with them, the land's own name stays a moment. Mordor's ash and
basalt, near black in the atlas's close view, read from this far as holes in the map: their texture is brightened and
given a faint brown glow.

**The atlas's own assets** (the user, 2026-12-13: "why we do a model for Angband or the trees, whereas we already
have 3D models for that"). The film reuses, rather than redraws:
- *trees*: the atlas's far-tree kits (`buildFarTrees({ lite: true })` in `atlas/tree-kit.js`), their colours lifted to
  the film's light;
- *miniatures*: some forty of the atlas's glb pieces (`PIECES`), placed by the atlas's own layers (`WORLD.places` in
  earth-world.json, from `PIECE_PLACES` in the tool), with options for what a diorama brings that the film must not
  show: `drop`/`dropMat` (meshes and materials left out), `lawn` (a city's green ground taken out of its painted mesh,
  `dropLawn`), `grass` (its grass laid in the film's ground colour; on by default: its dark green read as a flat lawn
  round Caras Galadhon, the Meneltarma, Rómenna), `bury`, `low`;
- *beasts and ships*: the atlas's creature models (`models/creatures/`) stand in the Third Age as pieces with `ta` and
  `off`: horses in Rohan, mûmakil in Harad, Corsair ships off Umbar, eagles (`fly`) by the Misty Mountains;
- *rivers*: the all-ages sheet's own winding rivers (`meta.rivers`), as ribbons on the ground;
- *mountains*: the build gives every range foothills (`FOOT_DEG`, `FOOT_K` in the tool: the heights blurred over
  ~20 km and kept where above the land; at the film's few km a pixel the atlas's ranges were crests straight off the
  plain and read as walls), and close up the relief is drawn less tall (the exaggeration falls to 0.45 of its 18 as
  the camera nears: a range seen from near stood up as a wall). Under the camera a fine ground (`patch`) stands the ranges at their height with ridges, lit per pixel
  from the relief and painted as the atlas paints them: rock on the steep, scree, snow above ~3300-3900 m (the atlas's
  snow line is 3550-4100 m; at 1750-2300, and still at 2700-3300, the Misty Mountains were one white band).

Pieces stand at their true ground height, read back from the relief texture through WebGL (a 2D canvas returned it
premultiplied: inland pieces stood at sea level). The woods open round every standing piece (`U.clear`: the sixteen
nearest the camera, set each frame), so no wood grows through a city. A piece moved off its place (`name` with `off`:
Armenelos, set south-east of the Meneltarma, which first put it on Rómenna at the head of its firth) carries its name.
Landlocked waters are raised to their shores' level in the build (`fill_lakes`, the lowest quarter of the shore): at
sea level the Sea of Rhûn sank into a pit walled by its shores. Three more things made it look like a pit, each fixed
where it was: `write()` zeroed every height that is water in all ages (now only for the Earth's maps); the build's
hillshade, baked into the colour, was taken with the lakes at 0 (a lit and shadowed wall painted on flat ground: this
one showed even with every height in the shader set to 0, the way to tell paint from relief); and the colour under a
lake was carried out from its nearest shore (a fan of streaks, seen where the paint's shore and the film's differ:
`paint_lakes` lays each lake's bed in its shore's median colour). In the shader a lake (water now and in the First and
Second Ages, not the Lamps': the one land covered Rhûn) keeps its level and the land's lift (`lakeK`, whole already
where the land starts to fade, or the shore dipped to a moat), and has a narrow, faint surf (`vLake`).

The ranges' peaks each have their own height, width and turn and stand a little either side of the crest line, by
their seed: all alike, facing one way and in one row, a range read as a comb.

What made the ranges read as walls, in the order found (2026-12-14): the atlas's own heights already carry its carved
ridges and dales (the detail maps keep them); a range was one white plateau because snow began at ~3000 m (now
3300-3900 m, the steepest faces bare, crags lit at the detail maps' 1.6 km step); its crest ran level for hundreds of
km (the build now raises or lowers every range above 900 m by a ~50 km noise, `pk` in `arda()`: summits a quarter
higher, saddles down to a third); and the world's mesh has a vertex every ~60 km, so a range one vertex wide stood as a
fence of thin triangles: its vertices take skirts from the crests ~25 and ~50 km away at 22 m a km (`broadW`; at 55 m a
km they made no difference to be seen), and the fine ground takes them too once it is stretched wide. Not the
exaggeration: lowering it with distance (`?kpow`, `?kdiv`) left the walls as they were. The woods shrink close up with
the pieces (`U.treeSize`, never under 0.6 of it: at full size Doriath's trees stood over Menegroth like hills), and a
journey line lies lower close up (lifted ~38 km to clear the relief from afar, it hung in the sky over the horizon).
Dev switches: `?nopatch`, `?nobroad`, `?nopeaks` (Arda's peaks; the trees' meshes still show once the trees are on)
and `?nopeaks=all`.

**Light and heavens.** Before the Sun the world is lit by the Lamps (pillars of light at Illuin and Ormal; when they
fall, glowing cracks break the land round each, then Helcar and Ringil fill the holes), then by the Two Trees in Aman
(silver and gold in turn), then by the first Sunrise. Stars twinkle overhead. The flat world is a dish, seen low from
the side in the opening: the Outer Sea pours over its rim and under it is the rock of the world, in layers with
cracks, tapering to a point like the roots of a floating isle (a lathe, drawn BackSide: its faces look inward; a
shallow cylinder read as a plate); the camera starts low (pitch 81) to show it, then rises. It fades as the world is
made round. (A glass sphere for the Walls of the World, Ilurambar, made the flat world look like a
globe, which the user saw as "the world round" too early: it was taken out on 2026-12-13.) The Straight Road leaves Tol Eressëa into the west as the world bends away under it.

Once round, the world has air: a blue halo past its rim and a haze over its edge; in the long years after the Third
Age, clouds drift over it in streamers and whorls (a noise stretched along the latitudes and swirled by a slower one),
whiter where thick, with their shadows a little toward the sun on the ground beneath (gone again for the reveal; not in
the light tier). Flat white blots with hard edges read as patches of snow on the ground.

**Music.** The film opens on the atlas's Music of the Ainur (`atlas/music.js`, made in the browser): its discord breaks
in as Melkor comes against the Lamps, its second theme follows their fall, the slow third comes with the Trees. It plays
only from the film's start; browsers make sound only after a touch, so a hint invites one, and a touch in the first nine
seconds starts it (later the film is let be). A pause or a jump hushes it; under the reading voice it is quieter.
`buildMusic` took options for this (`always`, `allow`, `volume`, and `volume()`), the atlas's defaults unchanged. The sea has small waves that catch
the Sun (not in the light tier).

Names are drawn on a canvas over the scene: Arda's in Cinzel, the Earth's in italic under them, ranges in spaced
capitals, each in its part of the story; names claim their place so none covers another, and the story card and the
title cartouche are claimed first, so no name goes half under them. Ranges are named only close up (under 1.6 globe
radii): from farther they crowded into each other over the north. A land's name that would fall at sea on today's
map goes well inland (Harad, which the bend lays in the Mediterranean, on the desert of Libya). A place's dot claims its own few pixels too,
and is drawn only if its name finds room (Bree's dot sat inside "the Shire" while its name went above it; dots with no
name were noise on phones). A name drawn off the ground (the Straight Road's, out in space) must hand `screen()` a
normal facing the camera: once the world is round `screen()` hides points facing away and reads `n`, and without one
every frame threw. `screen()` also returns `f`, how squarely the point faces the eye; names fade from f 0.7 to 0.3 and
are left out below, so a long name anchored near the rim does not hang out into space. A big name (a land, a sea)
whose spot is taken moves a line up or down before it gives up. Each chapter can put the places its card names first
(`STAR_OF`: Almaren under the Lamps, Cuiviénen, Beleriand's four); the rivers' names come after the places. A beast
(an eagle, a dragon) never moves a place's name: only a building's `off` does (`PIECE_OFF`). At the reveal Arda's
lands are named at fixed Earth anchors (`EARTH_AT`): carried by the warp, the Dark Land's name lay in the Indian
Ocean. The New Lands are named mid-strip (Earth -78, 10, carried back by the warp) and, once the world is round and
the strip at its rim, from out in the dark beside the rim with a line to it.

**The antipode.** The plane's rim closes up on one point of the globe, the antipode of the world's middle (pc 22, 30):
-158, -30, open sea in the South Pacific. Every direction of the plane meets there, so anything read from the plane's
derivatives (the shore's width, the grid's longitude) blows up: a grey blot and a dashed line down the 180° meridian
(the grid's width took longitude's jump there, fixed by also reading a longitude that wraps elsewhere). The ground is
kept sea and flat within ~0.02 rad of it (`anti` in both stages).

**Shaders are built asynchronously** (as the atlas does, docs/PERFORMANCE.md rule 14): `be.createRenderPipeline` is
wrapped so a pipeline three.js has not seen is created with `createRenderPipelineAsync`; the object is left out of
frames until it is ready. A piece first shown mid-film froze it while it compiled (Ungoliant, cold: 6 s at the
Darkening). The film's clock waits until a frame is drawn with none of the opening's shaders pending (20 s at most).
`?syncpipes` keeps three.js's way. Measure such freezes cold: Chrome keeps compiled shaders, and a second run hides them.

**Warm-up.** Once the film has opened, the shaders not yet built are compiled in the background for the scene pass's
target (`warmUp`, as the atlas's): the fine ground, the woods, the effects, everything made visible for one compile and
put back; not the pieces, whose geometry a phone cannot upload at once. Without it the first close view (Angband)
showed the pieces floating in black for ~10 s while the fine ground's shader compiled (the world's mesh gives way
under it). `?nowarm` leaves it out.

**The pale wastes** (the Northern Waste, Forodwaith) are textured in the shader: picked by low saturation for their
lightness, drifts whiter and hollows a cold grey, with wind streaks; a flat smear of white and beige covered a third of
the view. **The Grinding Ice** is broken into floes by a Worley noise (`mx_worley_noise_vec2`): angular plates parted
by leads of dark water, each plate its own white; it fades with Earth's shapes (`bL`). Once Beleriand is drowned
(`bel`) the floes thin out south of ~56°N and keep to the strait: with the land gone they had spread far down over the
new sea. Fingolfin's path runs over the floes, not along their northern rim.

**Ships** are drawn at 0.038 (`SHIP`, which also spaces a fleet): at 0.05 Elendil's nine round the sinking isle were
each a third of its size.

**Our Earth's paint** is blended over 0.6° (it was 0.22) under a painter's wash, broad and finer (`earth()`): at the
reveal Europe was a patchwork of flat greens cut along straight edges. **Our Earth's ranges** are drawn by
`earth_ridges` as massifs, not tubes: their edges wander (noise on the width), two ridged noises (~1° and ~0.5°) cut
ridges and valleys over the body, and the ends are rounded and narrowed. Drawn as Arda's (`ridges`), the Alborz stood as
a grey worm by the Caspian and the Zagros as a smooth dark band. **Arda's ranges from afar** are seen through their
heights blurred over ~50 km (`MASSIF_DEG`, in `arda()`): the land is tinted toward a dry upland olive as it rises to a
range and lit from the north-west, one flank shadowed, the other lit. The atlas paints a range as a strip of grey rock a
few km wide straight off the green plain, and on the globe of the Third Age the Misty Mountains, the Grey Mountains and
the ranges of the East stood as dry-stone walls round the lands. Not over the snows and ice (`pale`).

**The rivers' points** are carried onto the plane again only when the warp's weights move by a step a river cannot be
seen to jump by (`w` by 0.01, `wMe` by 0.005): found again at every change, with the far lands creeping through the
Third Age, they cost 18 ms a frame, and the Light tier's dive to Gondor ran at 41 fps (57 after). `?dev&prof` times the
frame's parts into `window.__prof` (ms summed, and `frames`).

**Tol Eressëa** is under the sea (`eressea` 0, `ardaShore`, inside a circle of ~1.3° round it only) till Ulmo's island
comes into the Bay of Eldamar with the Elves (66.4-67.2 s): before, as the Silmarillion tells, it stood alone in the
midst of the sea. **Tracks at rest**: a track keyed first late in the film eases to that key from its START value, from
the first frame: `spring` and `barren` rest at 0 and 1 (the opening was green with the Spring of Arda before the Lamps),
and `b`, `bc` are keyed to 0 at 130 s (our Earth crept in from the first frame).

**"And if it were our world?"** turns the globe from the Atlantic (the Americas, Greenland, the Azores) east over
Africa to the Indian Ocean (the East Land, the East Sea, the Dark Land as Australia), then back to Europe: from the
Atlantic only, the card named Australia and the globe never showed it. Aman's name there is in the north of South
America (in the USA it lay on the rim). The globe's outline on screen (`findGlobe`) is measured by projecting a point
of its rim: from the field of view, on a phone (whose view is a window moved up above the card), it came out a third
too small and every name near the rim was refused. A land's name that does not fit is slid in toward the globe's
middle by a quarter of its width before it is left out.

**The sea's sparkle** is kept faint (0.12): bright, its specks read from afar as flotsam strewn over the Gulf of Sidra at
the reveal.

**The woods' crowns** are wider than tall (1.4 times, the old dark woods' 1.75): one round crown a cell on its trunk left
the ground between them, and Mirkwood close up read as an orchard. No more trees are drawn (the Light tier's 9000).

**Names stay on the globe.** Once the world is round (`m` > 0.9) `findGlobe` projects its outline each frame and
`claim` refuses a name not wholly inside it (`claim(..., space = true)` for the Moon, the Sun, Eärendil and the Straight
Road, which are out in space): anchored just inside the rim, "Middle-earth" hung off Europe's edge over the black.

**A range's foothills** in the fine ground are sampled round a point moved by a noise (~30 km, up to 9 km, wider as the
fine ground stretches with the view: `warpQ`): taken round the point itself they followed the crest exactly, and a
range close up was a tube of one width.

**Our Earth's peaks** are set only where a cell's top stands ~900 m over the land smoothed over 1.2° (`peaks(rise=)`):
otherwise every cell of Tibet had one, a field of grey gravel; and they are not laid down under the fine ground, which
carves only Arda's ranges (close up, Earth's ranges were smooth tubes). High plains (slope under ~0.1) take no scree,
and snow only ~1900 m higher.

## Checked against Tolkien

The user asked (2026-12-14) to "check the veracity of what we display". What was checked, and fixed:
- *the cards*: each statement against The Silmarillion, the Akallabêth, the Ambarkanta and the Letters. Fixed: the
  name Atalantë was said to be chosen "to echo Atlantis"; Tolkien called the likeness "a curious chance" (Letters,
  no. 257), so the card now says he noted it. The opening's one land with no Aman is marked as this film's telling
  (as the breaking at the fall already was). Earendel: Old English *éarendel*, a bright star of the dawn (no. 297).
- *when the pieces stand*: Tirion and Alqualondë rose with the Trees, before the Elves had even awoken; now they rise
  once the Great Journey reaches Aman (~67 s), the Teleri's haven last, and their names with them (`NAME_FROM`).
  Formenos (Fëanor's exile, just before the Darkening) from 68 s, not 50; Cuiviénen's piece once the Elves wake.
  The Third Age shows Fornost, Weathertop and Osgiliath as ruins (the atlas's ruined models), as they were by the
  War of the Ring. The Second Age now shows Middle-earth too: the Grey Havens from its start, and Ost-in-Edhil from
  Second Age 750 to its sack in 1697 (the age laid evenly over its chapter, `NAME_TO` ends its name).
- *more of Aman, each in its time*: Lórien's isle of Lórellin, Aulë's mansions and Nienna's halls once the Valar
  have left Almaren; Ingwë's house once the Vanyar have come; Celeborn, the White Tree of Tol Eressëa, once the Teleri
  have; the Doom of Mandos on Araman's shore only for the Flight of the Noldor. Not Ungoliant's ravine: its model is a
  block of cliffs, a black square on the film's Avathar. Aman's pieces drop their grass (`free_grass`): in pale Valinor
  their discs were lawns round every hall, and the White Tree's floated on the sea.
- *the Ring's road*: in the Third Age, Frodo's way from Bag End to Mount Doom (`WORLD.ring`, `RING_ROAD` in the tool:
  the stops of the atlas's "The Ring Goes South" and "The Road to Mount Doom", at their places on its map), and the card
  says so.
- *the First Age, more of it*: Hírilorn (Lúthien's beech in Neldoreth), Hador's house in Dor-lómin, the Haladin's
  stockade in Brethil, Bëor's Ladros, Finrod's Barad Nimras, Amon Ethir before Nargothrond, Mîm's house on Amon
  Rûdh (its crown red with seregon), Haleth's mound, Sarn Athrad; the ships burning at Losgar (a flickering glow, "the ships
  burn", while Fingolfin is left behind: Silmarillion ch. 9); Ancalagon the Black over Thangorodrim in the War of
  Wrath (the atlas's dragon, darkened with `tint`), with Vingilótë, Eärendil's ship (the atlas's Elven ship), sailing
  the sky under his star; the camera comes down over Thangorodrim for the battle, and Beleriand goes down only after
  it (bel from 99.4 s), as the Silmarillion tells it (the dragon falls on Thangorodrim, then the land breaks). The
  battle's fire is at Angband and on Anfauglith below it, where the hosts met, not at Menegroth: Doriath was empty by
  then; and only near them (`fireCut`): over all Beleriand it read as a maze of glowing lines.
- *the Misty Mountains*: Melkor raised them after the Lamps fell, to hinder the riding of Oromë (Silmarillion, index:
  Hithaeglir); under the Lamps the film showed them. Now `later_ranges()` lays them flat with the Pelóri while the land
  is one, and they rise as the pieces drift apart (`pelGone`, 37-43 s).
- *Númenor's shape*: a star of five promontories with the Meneltarma in its middle (Unfinished Tales). The film drew
  a lump with the mountain near its south shore: its one pin left the island to its neighbours (Aman's places drifting
  north, the Great Sea's west), and the warp drew its north out 2.4 times. Now pins at Andúnië and the four other
  promontories (`NUMENOR_RIM`) move with its middle, held with Middle-earth's (`numenor-*`, wMe) until it is gone.
  The Meneltarma is drawn larger, without its skirt of grass (`cut`), so it stands as the mountain of the card; the
  other pieces without their floors (Eldalondë's stood on two raised squares).
- *the pieces close up*: drawn larger than life for the film's views, they met when the camera came closer: zoomed
  in on Gondor, Minas Tirith's ring and the cone of Orodruin touched over the 200 km between them. Now they shrink
  as the camera comes in, to half at most (`zs` in `placePieces`).
- *the companies*: the atlas's own board-game figures (`walkerGeometry`, `COMPANIES` in atlas/travel.js, now
  exported) march behind the head of three ways (`MARCHERS`, `march()`): Oromë on Nahar before the Vanyar, Noldor and
  Teleri with Ingwë, Finwë and Elwë on the Great Journey (on land only: the sea is Tol Eressëa's), Fingolfin's host in
  blue and silver over the Grinding Ice, Frodo and Sam in Lórien's grey to Mount Doom; their legs swing as on the atlas.
- *the eagles*: the Eagles of Manwë wheel over the Meneltarma, where they kept watch (Akallabêth), and Thorondor's
  over the Crissaegrim above Gondolin (Silmarillion 13, 23); the Third Age's eagles and the fell beasts over Mordor
  wheel too (`circle`: radius, seconds a round, phase; on the clock, so they keep flying while the film is paused).
- *the Helcaraxë*: the ice lies in a band along Fingolfin's own way (up Araman's coast, then east over the strait);
  an ellipse farther west stopped short of Aman, and his path set out over open sea.
- *the Third Age, more of it*: Carn Dûm at the north end of the Misty Mountains, Dale under Erebor, Cirith Ungol,
  Rhosgobel, Cair Andros, the Carrock, Durthang and the Isenmouthe, the Stone of Erech, Annúminas on Lake Evendim (the atlas's ruin: deserted by the War of the Ring), the lesser ones without their floor
  (`ground`: their paint and grass below a height); not the Last Bridge or the Ford of Bruinen, whose models carry
  their own banks and river (squares on the film's ground); an Ent in Fangorn, fell beasts
  over Mordor; Mount Doom a cone larger than Barad-dûr. The Downfall sends a great wave out over the sea from the
  sinking isle (`wave`, a ring of foam).
- *before the Lamps*: nothing grew till they were lit (Silm ch. 1), so the one land is bare earth and grey stone
  (`barren`, keyed to 1 till 16.5 s, gone by 20 s as the Lamps light), greening into the Spring of Arda; the
  Spring's woods also wait for the Lamps (`spring` 0 till then).
- *the Darkening*: Ungoliant, as the Ice card names her (Silm ch. 8): a faceted black spider made from the text in
  Blender (`make_creatures.py --only ungoliant`), down to the Trees from the western foot of Hyarmentir, where she and
  Melkor climbed the Pelóri out of Avathar (69-70.4 s, as the camera arrives over Valinor), there while they die,
  then away north toward Araman (71-73.4 s; `ungoliantAt`). Her height is taken once, at the Trees.
- *Losgar*: three of the atlas's Elven ships, charred (`tint`), at the shore under the fire (Silm ch. 9). A place
  piece's `off` is honoured now (it was dropped: every such piece stood on its place's point).
- *the fleets*: Ar-Pharazôn's is a wedge of fifteen of the atlas's great ships ("like an archipelago of a thousand
  isles"), Elendil's nine ships (four, three for Isildur, two for Anárion; Akallabêth); `FORM` in main.js.
- *Númenor's pieces*: the Meneltarma's foot is sunk into the island (`bury`) instead of cut in steps (`cut` left a
  ragged pale skirt), its rock texture laid in plain grey (`recolor`: in the film's light it read as brown blocks);
  Rómenna and Nindamos without their raised diorama ground; Andúnië's hillside in the island's grass.
- *Beleriand's hills*: Menegroth's and Nargothrond's wooded hills in plain green (`recolor` of `free_turf`): the
  atlas's turf read as two dark helmets from the film's height.
- *names*: a land's name tries a few spots round its point (Mordor's and Mirkwood's lost to their neighbours at the
  point alone, and the Third Age named neither).
- *Aman*: Valmar east of the Two Trees (Ezellohar is "before the western gate of Valmar", Silm ch. 1; the film had it
  west, and the atlas's own points agree); Taniquetil's rock laid white (Oiolossë, "Everwhite"; the atlas's rock
  texture read as a black cone under the Trees); Avathar named on its own land between the Pelóri and the sea
  (`cover:avathar`, the seaward half of its cover: its point lies half a degree off the crest and its name sat on the
  Valinor side).
- *the Corsairs' ships* keep their black sails (RotK) and leave a pale wake (`wake`): alone on the sea, seen from
  above, they read as crows.
- *the reveal's places*: read from earth-data.json's `today` (computed from Natural Earth): Rivendell in Germany,
  Isengard in the French Alps, Umbar about 65 km from Carthage, Mount Doom in central Turkey, as the card says.

## How Arda is laid on the Earth

Two rigid pieces, each keeping its true shape and size, and a smooth bend between them (`tools/earth_data.py`,
`WEST_ANCHORS`, `MORDOR_AT`, `bend()`):

* **The West** (Eriador, Rohan, Gondor, Umbar...): Hobbiton at Oxford, Tolkien's own anchor (Letters 294: "at about
  the latitude of Oxford"), and Minas Tirith at Rome, the user's choice for this theory (2026-12-12). Oxford to Rome
  is about as far as Hobbiton to Minas Tirith, so the West keeps its scale.
* **Mordor**: the same way up and the same size, with Barad-dûr in the middle of Turkey (the user's choice,
  2026-12-13, after an earlier one in the Middle East): Mount Doom falls in central Anatolia, Mordor on the south shore
  of the Black Sea, which the Sea of Helcar becomes (Helcar lies just east of Mordor on Tolkien's map, so it cannot
  become the Mediterranean without twisting the land between).
* Pins hold each piece (`WEST_PINS`, `MORDOR_PINS`); everything else is placed by moving least squares (rigid), so
  only the land between the pieces stretches: Osgiliath, Ithilien and the lower Anduin reach to Pelargir in the Aegean.
  Beleriand and Númenor follow the West (west of Ireland; by the Azores).

This drops Tolkien's other two latitudes in Letter 294 (Minas Tirith at Florence's, Pelargir at Troy's); the page
says that Rome and Turkey are the theory's, not Tolkien's. The first version (true distances from Oxford
only, Mordor in the Adriatic) is commit ee7c2ed.

A place of the Third Age that would fall at sea on today's map is moved to the nearest shore (`to_shore()`):
Pelargir on Lesbos, Dol Amroth on the coast of Italy.

The coasts are traced from our own built terrain (`build/<age>/elevation.npy`, sea level), so the page shows the
atlas's lands.

## Rebuilding

    python -m tools.earth_data     # client/src/earth/earth-data.json (+ build/earth-preview/arda-on-earth.png)
    python -m tools.earth_world    # build/earth/ (maps, woods and peaks; served at /earth/, shipped by stage-site.mjs)
                                   # and client/src/earth/earth-world.json; about 25 minutes
    python -m tools.earth_world --preview   # small and fast, for designing; --json: only earth-world.json
                                            # (and the pieces of the one land, arda-pieces.png, from the built relief)
    python -m tools.earth_world --detail    # only arda-detail-* (Beleriand and Middle-earth, sharper), ~5 minutes
    python -m tools.earth_world --earth     # only our Earth's maps (earth-world-*, earth-region-*)

It needs the built ages `yt-1490`, `ta-2941`, `fa-450` and `sa-3300` and the all-ages sheet, and downloads Natural
Earth once into `build/downloads/natural-earth/`. The maps are about 5 MB (a half-size set for phones and the light
tier, which also draws fewer trees), and the detail maps a few more: Beleriand and Middle-earth (`DETAIL`, lon -24 to
44, lat 26 to 66 on Arda's map) at 0.015 degrees, about the atlas's own 1.2 km a pixel where the region's maps are at a
third of it. Only the full tiers load them (`?nodetail` leaves them out); `world.js` `read()` lays them over the
region's, faded in over 2 degrees from their edge, and the pieces take their heights from them there.

**Gaps in the story's clock** (`GAPS`, main.js): the film's time `T` and the story's (`S.t`, what the keys, the pieces'
`from`/`to` and the names are written in) part where a scene is held open: Morgoth's conquest of Beleriand (`ruin`, 14 s
at 92), Eärendil and Ancalagon over Thangorodrim (`duel`, 4.5 s at 98.3), Ar-Pharazôn's fleet sailing on Aman (`fleet`,
7.5 s at 117.2). While a gap plays the story stands at its start and the gap's own keys (seconds into it) take over the
numbers they name; for `blend` seconds after it they glide back. Chapters keep the story's times and are moved to the
film's (`filmAt`); one played in a gap says so (`gap: "ruin"`). A piece or a name gone in a gap: `gto: [id, s]`
(`gapGone`). `?t=` is the film's time: the gaps move everything after them (the Third Age is now at ~160 s).

**The ruin of Beleriand** (Silmarillion 18, 20 to 23) draws the atlas's own battle maps' ways (data/battles,
`conquest()` in earth_world.py: the rivers of flame and the hosts of the Dagor Bragollach, the host down the Sirion
after the Nirnaeth, and the ways to Nargothrond and Gondolin) as inked bands in the battle maps' colours, their marks
(Ard-galen burns, the Unnumbered Tears), the realms burning one after another with their years, and Morgoth's shadow
spreading from Thangorodrim over the land the sea will take, ground and woods (`dark`, `darkR`; not Ossiriand, which
stood). Doriath gets no way: it fell to the Dwarves and the sons of Fëanor, not to a host of Morgoth's. **Ancalagon** is
drawn as large as the fortress, named as Eärendil is, wheels about the towers with Eärendil after him at his height, and
falls on Thangorodrim (`ancF`). **The fleet** sets out at sea off Andúnië (its ships behind the king's lay over the
island) and is gone at Aman's shore before the isle sinks.

**Aman and Morgoth's fortresses on our Earth (2026-12-14).** At the reveal and to the end, Aman's places are named where
the warp that makes Aman the Americas carries them: the Pelóri, Aman's wall along its eastern shore, over the
Appalachians (their name set on the range in Pennsylvania: at the range's own point, on the shore, it lay on Tirion),
the Two Trees in Virginia, Valinor in the south-east of the USA, Tirion near New York. Angband is Iceland, and Utumno,
carried by the same warp, lies in Karelia. In the last chapter these four are named before today's countries (Iceland's
own name took Angband's room) and the far ones (`KEEP_END`) keep their Earth names while the camera is over Europe.

**No mountains of our Earth in 3D.** The globe stood at the end with the Himalaya's and the Andes' peaks, ranges the
story never had. Our Earth's peaks (kind 4) are no longer drawn; at the end Middle-earth's own ranges stand again over
Europe where the warp lays them (`U.meEnd` = the countries' fade), on our Earth's ground there and only where it is land.

**The fine ground band-limited.** Its vertices move with the camera, 2-9 km apart; the ridges `mountain()` carves (26,
11.5 and 5.2 km) and the detail maps' 1.6 km relief, read at their finest, were sampled finer than the grid could hold,
and the ranges swam and rippled as one zoomed or panned (the Pelóri "waved like a sea"). Each ridge layer finer than ~3
vertex spacings is laid flat to its mean, and the vertex reads take the mip level of the spacing (`read(..., lod)` with a
spacing in km). A rising or falling range (the Pelóri, the Iron Mountains) is the carved range scaled as a whole
(`keepM`): carved from its scaled height, its crests broke out in patches as it rose.

**Frames.** At most `quality.fps` a second (a screen refreshed 120-144 times drew the film that often), 15 once paused
and still, and a pixel ratio 0.25 lower while the film plays (2.4 million pixels lit and carved every frame on a sharp
screen); full sharpness paused. `?fps`, `?pr`: as before.
