# Things to play and to make

The menu's block "Play and explore" (`client/src/atlas/play/`), beside the stories. Only `index.js`, `today.js` and
`calendar.js` are in the map's own download; the others are fetched when one is opened.

| What | File | Link |
|---|---|---|
| Where am I? (the game) | `game.js` | `?game=easy`, `?game=hard` |
| How far is it? | `measure.js` | `?from=hobbiton&to=rivendell` (or `@x,z` in km for a spot with no name) |
| The map for children | `kids.js` | `?kids=1`, `?kids=<place>` |
| Make a film | `clip.js` | `?film=1` |
| On this day | `today.js`, `calendar.js` | `?today=03-25` opens the map as on that day |

One thing is open at a time: opening one ends a journey, a battle or the realms, and starting one of those ends it
(the "one story at a time" event). The film is the exception: it records whatever is told on the screen.

**A module** exports `start(rig, options)` and returns `{ stop, update?(dt), tap?(x, y), pick?(place), frame?(),
sharp?(), now?() }`. `rig` is made in `main.js` (`buildPlay`): the camera, the flights, the places, the clock.
`tap` and `pick` return true to take a tap or a place asked for; `now` is what the share button sends.

## The game

Five places a round, more than 60 km apart, among those with a miniature (on the Third Age's map: the ones with a face
of their own, `FAMOUS`). Easy: four names, two tries (10 or 5 points). Loremaster: a tap on the painted map, 10 points
within 10 leagues, down to 0 beyond 220. The first round of each day is drawn from the date and the map, the same for
everybody, so scores can be compared. The score and the run of days are kept in the browser (`ardacarta.game`) and sent
nowhere. While it is played every name is off the screen, and the view stays about the place.

## The distances

Along the roads as the journeys go (`makeRouter` in `travel.js`), or straight across country or sea. A league is three
miles. From the text: the Three Hunters' pace (45 leagues in four days, TT III-2) and the Rohirrim's (102 leagues in
five, RotK V-3). A hobbit's walk (6 leagues a day), a pony (9), a ship (40) and an Eagle (110) are ours, and the card
says so.

## The map for children

The Third Age's map at TA 2941, so that Smaug flies: from another map it goes there. `PLACES` holds each place's name
and two or three plain sentences in both languages, the hour it looks best at, and how near and how steeply to look.
The pictures are `pics/<place>.webp`, 280 x 224, cut from the map itself. The words are read aloud after a touch
(browsers allow no voice before one).

## The film

Each frame is copied from the map's canvas right after it is drawn (a WebGPU canvas is empty later) onto a second one
of the film's own size (1080 x 1920, 1080 x 1080 or 1920 x 1080), with its words, and that one is recorded
(`MediaRecorder`: mp4 where the browser can, else webm). While it records, the map is drawn sharp enough for the frame.
The sounds of the land go with it if they are on. The video is made on the visitor's device and sent nowhere.

## The days

`calendar.js` lists what happened on which day (Appendix B), our words in both languages, and where the map shows it.
The website's page of the stories prints the whole year from the same list.
