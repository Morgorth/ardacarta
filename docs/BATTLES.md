# The great battles: a military map

The atlas tells the great battles as a campaign map. A battle is told in **phases**. For each phase:

- the view comes over the field from above, north up, framed clear of the card;
- each host's movement is drawn across the land as a broad inked arrow in its side's colour, from tail to head, one
  after another;
- then marks come up on the land: a host and its leader, a clash, a stronghold held or taken, a lord fallen, a fire;
- land set on fire burns (the Bragollach's rivers of flame over Ard-galen) and lies as ash in the phases after.

Earlier phases' arrows stay, faded, so by the end the whole course of the battle can be read. The card gives the
phase's title, a caption, the sides in play and the chapters it comes from. Its buttons are ◂ ❚❚ ▸, read aloud
(🔈) and ×. Playing, a phase is held at least 14 s once drawn (longer while it is read aloud), then the next one
comes. Starting a battle ends a journey, and starting a journey ends a battle.

The First Age has four battles, in the menu's **Battles** list (`?atlas=first-age`):

- the Battle under Stars (Dagor-nuin-Giliath);
- the Glorious Battle (Dagor Aglareb) and the Siege of Angband;
- the Battle of Sudden Flame (Dagor Bragollach);
- the Unnumbered Tears (Nirnaeth Arnoediad).

The Third Age has three (`data/battles/third-age.json`), each on the map of its own date:

- the Battle of Five Armies (TA 2941);
- the Battle of Helm's Deep, by its place id the Hornburg (TA 3018's map, 2 to 4 March 3019);
- the Battle of the Pelennor Fields (TA 3018's map, 10 to 15 March 3019).

These fields are a few miles wide where Beleriand's were hundreds: arrows narrower than 5 km lie level across their
width, on the ground's height evened out along them, and a wide arrow of an earlier phase is hidden once the view is
close in (it would cover the field).

## The data (`data/battles/*.json`)

Each file has `sides` (colour, ink edge and name per side) and `battles`. Each battle has an `id`, the `atlas`
ids it is told on (the all-ages map tells every battle whose places it holds), a `title`, `subtitle`, `when`, a
`colour` for its menu seal, and `phases`. A phase has:

- `title`, `caption`: `{ "en": …, "fr": … }`. Unlike the journeys, the French is kept beside the English in the
  file, so the two cannot drift apart;
- `date` (e.g. `FA 455`) and `sources` (the chapters);
- `arrows`: `{ side, path, w, kind }`. `w` is the width in miles (default 6). `kind` is `retreat` (dashed) or
  `front` (a held line: dashed, no head). Leave `kind` out for an advance;
- `marks`: `{ kind, side, at, label }`, kind one of `host`, `clash`, `hold`, `fall`, `taken`, `death`, `fire`;
- `fires`: `{ ring }`, a polygon of land burning in this phase;
- optional `sky`: `{ day, hour, weather }`, the light of the phase: `hour` a number or `"sunset"`, `weather` as in the sky's menu (Helm's Deep in its storm, the horns at dawn). Nights are lifted so the arrows can be read;
- optional `view`: `{ at, span }` (span in miles) to frame the phase by hand instead of by what it draws.

A battle may also have:

- `dates`: the dates of the atlas it is told on (`["TA 2941"]`); left out, all of them;
- `heading`: the degrees the view looks toward, when north up would look into a cliff (Helm's Deep, 180);
- `hide`: flyers of the map put away while it is told (`["smaug"]`: he is dead by then).

A point is a place id (`"place/himring"`) or `[x, y]` in miles from Hobbiton, x east, y north, like a journey's
`at` stop. Where a host went is from the text; the arrows' exact lines across the land, where a mark stands
within the place the text names, and every side's colour are ours. Say so if asked.

**Build.** `pipeline/atlas.py` writes the battles into each date's `meta.json` (`battles_for` in
`pipeline/battles.py`). After changing only the battles, `python -m pipeline.battles first-age` refreshes them in
the built atlas in a second, without rebuilding it. A battle whose places a map lacks is left out of that map,
with a line saying so.

**The client** is `client/src/atlas/battles.js`:

- arrows are draped ribbons drawn on top of the relief (no depth test), and widen as the view draws back
  (`zoomW`);
- the marks are HTML over the canvas, nudged apart when they would overlap;
- the fire is a draped sheet of glowing cracks over smouldering ground.

`?dev` gives `__battle(id, phase)`.
