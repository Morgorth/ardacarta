// The map-scale model catalogues (free peoples, shadow) shared by the terrain, which
// levels a pad under heroes that bring their own landform, and by the settlements.
import { cliffBehind, breeHill, ereborArms, cirithGorgor, imladMorgul, amonLanc, amonSul, fornostDown, hennethHill, ironHall, nanCurunir, imladris, spiderCleft, redhorn, beaconHill, argonathGates,
  barrowDowns, doomPlain, slagPlain, isleChannel } from "./landforms.js";

export const SCALE = 0.012;        // scene units (km) per metre: town kits, ~12x life size
export const HERO_SCALE = 0.018;   // hero pieces read as landmarks
// Heroes drawn smaller than the common landmark scale. The ring of Isengard is "a mile from rim to rim" (TT III-8),
// wider than Minas Tirith: at the full scale it was 34 km across and its vale ran down to the Fords of Isen,
// so the Gap of Rohan between Nan Curunir and the Deeping-coomb all but vanished.
// Osgiliath, on both banks of the Anduin some 22 km from Minas Tirith on the map: at the full scale the two pieces,
// each over 24 km wide, met across the Pelennor and the western half of the ruins lay buried under the City's plain.
// Gondolin on Amon Gwareth, in the midst of Tumladen (Silm ch. 15): at the full scale its hill filled the vale inside
// the Echoriath, about 26 by 24 miles across; drawn smaller, the green plain shows round it.
// Eglarest's haven in the narrow bay at the Nenning's mouth: at full size its moles lay on the land either side.
const HERO_SIZE = { "place/isengard": 0.55, "place/osgiliath-ruins": 0.65, "place/osgiliath": 0.65, "place/gondolin": 0.7,
  "place/eglarest": 0.6,
  // Minas Tirith: at the common scale 24 km across, its first wall reaching the Anduin at the Harlond, in a Pelennor
  // four leagues deep (RotK V-1); a little smaller, the townlands show between wall and quays.
  "place/minas-tirith": 0.85,
  // the fords across the broad Gelion and Sirion: at the common scale the map's river was twice the piece's
  "place/sarn-athrad": 2.0, "place/brithiach": 1.6,
  // the Leaguer's camps: the host that held Morgoth in for four centuries, large enough to read before Thangorodrim
  "area/leaguer-angband": 1.6, "area/leaguer-fingolfin": 1.6, "area/leaguer-dorthonion": 1.6,
  // Aman: Manwë's halls on the greatest mountain of the world, Estë's isle in a lake ten leagues across, and the
  // smaller marks (Nienna's house, Celeborn, the spider's cleft) read at the scale Valinor is looked at from
  "place/ilmarin": 2.2, "place/lorellin": 1.8, "place/halls-of-nienna": 1.4, "place/white-tree-of-eressea": 1.5,
  "place/ungoliants-ravine": 1.6, "place/doom-of-mandos": 1.8,
  // the Elder Days: the bay where the Elves woke and Melkor's first stronghold, read from as far off as a continent is
  "place/cuivienen": 1.7, "place/utumno": 2.0, "place/angband": 1.6 };
/** Scene units (km) per model metre for a place's hero piece. */
export const heroScale = (placeId) => HERO_SCALE * (HERO_SIZE[placeId] ?? 1);

// Heroes modelled on their own ground (a hill, a rock, a ring-wall, a dell) that need
// level land under them. Heroes cut into a cliff or set in water keep the terrain as is.
export const PADDED = new Set([
  "place/edoras", "place/minas-tirith", "place/hobbiton", "place/bree", "place/caras-galadhon",
  "place/beorns-hall", "place/isengard", "place/dol-guldur", "place/weathertop", "place/fornost", "place/annuminas",
  "place/forannest", "place/causeway-forts",   // (the Rammas's gates: Forannest on the mountains' foot)
  "place/barad-dur", "place/barad-dur-ruins", "place/rivendell", "place/dale", "place/dale-ruins", "place/ravenhill", "place/erech", "place/dunharrow",
  "place/front-gate", "place/stone-trolls", "place/helms-deep", "place/minas-morgul", "place/morannon",
  "place/carrock", "place/front-porch", "place/elvenking-halls",
  "place/argonath",   // its own gorge and pedestals in the river, not buried in the Emyn Muil
  "place/grey-havens", "place/umbar", "place/iron-hills",
  "place/cross-roads", "place/henneth-annun", "place/fords-of-isen", "place/last-bridge", "place/brandywine-bridge",
  "place/cirith-ungol", "place/shelobs-lair", "place/west-gate", "place/bucklebury-ferry", "place/old-ford", "place/forsaken-inn",
  "place/dead-marshes", "place/back-door", "place/greenfields", "place/isenmouthe", "place/brandy-hall", "place/crickhollow", "place/bywater",
  "place/east-gate", "place/white-towers", "place/ford-of-bruinen", "place/field-of-cormallen", "place/rhosgobel",
  "place/dol-amroth",   // (ground only: grass round the headland, not the dark floor of the cleared wood)
  "place/durthang", "place/michel-delving",
  "place/osgiliath-ruins", "place/osgiliath",   // (its two banks at the river's level, the Pelennor falling to it)
  "place/three-farthing-stone",
  "place/iant-iaur", "place/hirilorn", "place/gondolin", "place/menegroth", "place/nargothrond",
  // the First Age's realms (tools/blender/beleriand_realms.py)
  "place/himring", "place/barad-eithel", "place/barad-nimras", "place/vinyamar", "place/eglarest", "place/brithombar",
  "place/belegost", "place/nogrod", "place/bar-en-danwedh", "place/house-of-hador", "place/haladin", "place/ladros",
  "place/sarn-athrad", "place/brithiach", "place/haudh-en-arwen", "place/amon-ethir",
  // the Second Age: Númenor's cities, havens and houses (tools/blender/numenor_pieces.py), and Vinyalondë
  "place/armenelos", "place/romenna", "place/andunie", "place/eldalonde", "place/nindamos", "place/ondosto",
  "place/oromet", "place/tower-of-meneldur", "place/emerie", "place/hyarastorni", "place/vinyalonde", "place/ost-in-edhil",
  // the Years of the Trees: Aman's cities, halls and landmarks (tools/blender/aman_valar.py, aman_eldar.py)
  "place/two-trees", "place/valmar", "place/mahanaxar", "place/mansions-of-aule", "place/halls-of-mandos",
  "place/halls-of-nienna", "place/tirion", "place/alqualonde", "place/formenos", "place/white-tree-of-eressea",
  "place/cuivienen", "place/utumno", "place/angband",   // (tools/blender/elder_days.py)
  "place/doom-of-mandos",
]);
// Pads levelled after all others, so their ground wins where another piece's pad reaches over it: Osgiliath's
// banks inside the reach of Minas Tirith's plain.
const PAD_LAST = new Set(["place/osgiliath-ruins", "place/osgiliath"]);

// Heroes that show a gate rather than the whole realm: the model belongs at the gate.
// (TODO: set hero_for in the Blender generators once nothing else is rebuilding them.)
const HERO_MOVED = { "place/moria": "place/west-gate" };
// Places drawn by the terrain itself, their piece never drawn: Erebor is the terrain's Mountain, its Front Gate (a
// place of its own) carries the miniature. They cut no rivers either (the River Running below the Front Gate had
// been cut away for 6 km round the Mountain's centre).
// Angband's gates are part of Thangorodrim's piece, at its middle tower's foot (before Thangorodrim, see UNTIL).
// Noirinan, the Valley of the Tombs, is part of the Meneltarma's piece, at its southern foot (UT).
export const NO_MODEL = new Set(["place/erebor", "place/moria", "place/angband", "place/noirinan"]);
/** A place drawn by no piece of its own: in NO_MODEL, unless it has an early piece of its own at the date shown (UNTIL). */
export const noModel = (id, heroFor) => NO_MODEL.has(id) && !(id in UNTIL && heroFor[id]);
// Places that share a piece already made: Iant Iaur, the Old Bridge over the Esgalduin, a stone bridge; the Pass of Aglon, which
// Celegorm and Curufin fortified (Silm ch. 14), a march-fortress of the Noldor; Barad Nimras, the white tower Finrod
// raised to watch the sea (Silm ch. 14), the Noldor's watch-tower.
const HERO_ALSO = { "place/iant-iaur": "last-bridge", "place/pass-of-aglon": "fort-elven",
  "place/barad-nimras": "tower-elven" };

export async function loadHeroCatalog() {
  const lists = await Promise.all(["free", "shadow", "first-age", "beleriand", "numenor", "aman"].map(async (k) => {
    try {
      const r = await fetch(new URL(`../assets/models/map/${k}/catalog.json`, import.meta.url));
      return r.ok ? (await r.json()).map((e) => ({ ...e, dir: k })) : [];
    } catch { return []; }
  }));
  const all = lists.flat();
  const byId = Object.fromEntries(all.map((e) => [e.id, e]));
  const heroFor = Object.fromEntries(all.filter((e) => e.hero_for).flatMap((e) =>
    (Array.isArray(e.hero_for) ? e.hero_for : [e.hero_for]).map((h) => [h, e.id])));
  for (const [from, to] of Object.entries(HERO_MOVED)) {
    if (heroFor[from] && !heroFor[to]) heroFor[to] = heroFor[from];
    delete heroFor[from];
  }
  for (const [place, id] of Object.entries(HERO_ALSO)) if (byId[id] && !heroFor[place]) heroFor[place] = id;
  return { all, byId, heroFor };
}

// Places whose piece changes with the date: Armenelos after Sauron came (SA 3262), Nimloth burnt and his temple on the
// hill in the midst of the city (Akallabêth). [from year (years since FA 1), model id]
// The Two Trees after the Darkening of Valinor (YT 1495: Silm, Of the Darkening of Valinor): dead and dark on Ezellohar.
const DATED = { "place/armenelos": [[591 + 3262 - 1, "armenelos-temple"]],
  "place/two-trees": [[-1499 + 1495 - 1, "two-trees-dead"]] };
// Pieces that belong to a later day than their place does: the spiders came to Greenwood with the Shadow (TA 1050,
// Appendix B). Before it the forest has no piece. [from year (years since FA 1)]
const SINCE = { "place/mirkwood": 4032 + 1050 - 1 };
// Pieces that belong to an earlier day than their place's end: Angband lay broken until Melkor came back (YT 1495),
// delved its vaults anew and reared Thangorodrim over its gates (Silm, Of the Flight of the Noldor); from then on
// Thangorodrim's piece carries the gates. [until year (years since FA 1)]
const UNTIL = { "place/angband": -1499 + 1495 - 1 };
const ERA_START = { YT: -1499, FA: 1, SA: 591, TA: 4032, FoA: 7053 };
/** The date `when` ("SA 3300") in years since the First Age began. */
export const yearsOf = (when) => { const [e, y] = String(when).split(" "); return (ERA_START[e] ?? 4032) + Number(y) - 1; };
/** Set the catalogue's pieces for the date shown. */
export function datedHeroes(catalog, when) {
  if (when === "ALL") return;       // (all the Ages: each place by its own date, datedPlaces)
  if (!when) { for (const place of Object.keys(UNTIL)) delete catalog.heroFor[place]; return; }
  const ys = yearsOf(when);
  for (const [place, to] of Object.entries(UNTIL)) if (ys >= to) delete catalog.heroFor[place];
  for (const [place, steps] of Object.entries(DATED)) {
    for (const [from, id] of steps) if (ys >= from && catalog.byId[id]) catalog.heroFor[place] = id;
  }
  for (const [place, from] of Object.entries(SINCE)) if (ys < from) delete catalog.heroFor[place];
}

/** The map of all the Ages: each place's piece as it was at the date that place is shown at (`place.when`). */
export function datedPlaces(catalog, places) {
  const whenOf = Object.fromEntries(places.filter((p) => p.when).map((p) => [p.id, yearsOf(p.when)]));
  for (const [place, steps] of Object.entries(DATED)) {
    if (whenOf[place] === undefined) continue;
    for (const [from, id] of steps) if (whenOf[place] >= from && catalog.byId[id]) catalog.heroFor[place] = id;
  }
  for (const [place, from] of Object.entries(SINCE)) if (whenOf[place] !== undefined && whenOf[place] < from) delete catalog.heroFor[place];
  for (const [place, to] of Object.entries(UNTIL)) if (!(whenOf[place] < to)) delete catalog.heroFor[place];
}

// Heroes that sit in a hollow of their own (a hidden valley): the pad is sunk by this
// many scene units, so the model's rim meets the surrounding land.
// Negative: raised, where a piece stands on a terrace or headland of its own, so the land rises to
// meet it instead of the piece sitting on a block (the Grey Havens' terrace, Umbar's terraced hill,
// the mound of Caras Galadhon).
const SINK = { "place/minas-tirith": 5.3, "place/grey-havens": -0.38, "place/caras-galadhon": -0.92,
  "place/front-gate": 3.2, "place/iron-hills": 2.5, "place/east-gate": 6.0, "place/west-gate": 1.5, "place/back-door": 0.3, "place/front-porch": 0.1, "place/helms-deep": 20.5,
  "place/ravenhill": 0.6,
  "place/dunharrow": 1.35 };   // (the Firienfeld sunk to meet Harrowdale's floor at the foot of its cliff)
// Heroes set into a mountainside: only the ground in front of them (towards this compass
// bearing) is levelled, as a valley-head floor; the mountain behind rises as it is.
// Helm's Deep opens north onto the Deeping-coomb (TT III-7); Minas Morgul looks west down its vale (TT IV-8).
// How far behind the model's centre the levelled floor reaches (fraction of its radius): just
// past its cliff face. The Front Porch's face is at its centre line; the Front Gate's lies deeper.
const BEHIND = { "place/front-porch": 0.08, "place/back-door": 0.12, "place/cirith-ungol": 0.1, "place/shelobs-lair": 0.1 };   // the Back Door's bay is cut into the flank
// Pads of another shape (fractions of the piece's radius).
const PAD_SHAPE = {
  "place/minas-tirith": [0.9, 2.0],       // flat to the first wall, then the Pelennor falls gently to the Anduin's flats
  "place/dunharrow": [1.0, 1.6],          // (the field back to the Dwimorberg's wall; the dale in front is the map's own)
  "place/front-porch": [0.35, 1.1, 0.6],  // a ledge before the cave high in the Pass, not a broad shelf (Hobbit ch. 4)
  "place/edoras": [1.05, 1.6],             // (a shorter shoulder: on the long slope a wide one built a shelf over the river)
  // valley pads [kIn, kOut, across]: long toward the front, narrow across, the land closing at the sides
  "place/helms-deep": [0.8, 2.2, 0.38],     // the Deeping-coomb (TT III-7)
  "place/front-gate": [0.9, 2.4, 0.34],     // between the Mountain's southern arms, the river running south (Hobbit ch. 11)
  "place/iron-hills": [0.9, 2.2, 0.45],     // the hall set into the hills' southern face
  "place/east-gate": [0.9, 2.6, 0.42],     // the Dimrill Dale, cut east into the mountains' flank (FR II-6)
  "place/west-gate": [0.8, 2.2, 0.5],      // a level shelf before the Doors for the dammed Sirannon's pool (FR II-4)
  "place/back-door": [0.35, 0.7, 0.6],     // a little bay on the Mountain's west side, a ledge before it (Hobbit ch. 11)
  "place/isenmouthe": [0.9, 2.4, 0.4],      // the way through the pass, levelled between the map's ranges
  // Ravenhill, the steep end of the Mountain's southern spur (Hobbit ch. 11): a small summit levelled for the
  // look-out, the peak falling away steeply round it (a full pad swelled it into a dome)
  "place/ravenhill": [0.85, 1.8],
  // the Morannon's pad lays only its ground: the Desolation's ash over the pass, its cliffs and the land before it
  "place/morannon": [2.2, 4.2],
  "place/dol-guldur": [1.5, 3.2],   // the hill's dead ground, fading into the forest
  "place/cirith-ungol": [0.5, 0.8, 0.62], "place/shelobs-lair": [0.5, 0.95, 0.7],
  "place/durthang": [0.55, 1.3],    // (ledges on the mountainside)
  "place/nargothrond": [0.5, 1.2, 0.8],   // the terrace and the river before the doors
  // Osgiliath: its ruins flat on both banks, the land rising gently away (west to the Pelennor, east to Ithilien)
  "place/osgiliath-ruins": [0.95, 1.7], "place/osgiliath": [0.95, 1.7] };
// Minas Tirith: its lowest circle and the Great Gate stand at the level of the Pelennor, facing east (RotK V-1);
// Mindolluin behind it is left as it rises.
const FRONT_ONLY = { "place/minas-tirith": 90, "place/front-gate": 180, "place/iron-hills": 180, "place/henneth-annun": 270,
  "place/east-gate": 90, "place/west-gate": 270, "place/back-door": 270, "place/front-porch": 180, "place/helms-deep": 0,
  // Cirith Ungol's tower looks east into Mordor from its shoulder below the cleft; Shelob's tunnel opens west, at
  // the head of the Stairs (TT IV-9, IV-10): each on a ledge levelled in front of it on the mountainside
  "place/cirith-ungol": 90, "place/shelobs-lair": 270,
  // Durthang's crag thrust out from the Ered Lithui's slope, its gate looking down into Udun (RotK VI-2)
  "place/durthang": 225,
  // Nargothrond's doors in the east face of Taur-en-Faroth (Silm ch. 13): the hills behind are left as they rise
  "place/nargothrond": 90,
  // set against their mountains, the ground levelled only before them: the Tower of the Well on Ered Wethrin's
  // eastern side, the Dwarves' gates on the Ered Luin's, Vinyamar on Mount Taras's slope above the sea
  "place/barad-eithel": 105, "place/belegost": 120, "place/nogrod": 90, "place/vinyamar": 290,
  // Andúnië under the cliffs of the Andustar's high north (UT): the shore shelf levelled, the highland left to rise
  "place/andunie": 300 };
// Heroes whose models carry their own water: the atlas river ribbon runs on through them.
const OWN_RIVER = new Set(["place/cair-andros", "place/bywater", "place/hobbiton", "place/front-gate", "place/dale", "place/dale-ruins", "place/dunharrow", "place/rivendell", "place/lake-town", "place/osgiliath-ruins", "place/osgiliath", "place/argonath",
  "place/grey-havens", "place/dol-amroth", "place/pelargir", "place/tharbad",
  "place/rauros", "place/carrock", "place/elvenking-halls",
  "place/minas-tirith", "place/fords-of-isen", "place/last-bridge", "place/brandywine-bridge", "place/ford-of-bruinen",
  "place/bucklebury-ferry", "place/old-ford", "place/tol-sirion", "place/iant-iaur", "place/menegroth", "place/nargothrond",
  "place/brithombar", "place/barad-eithel", "place/sarn-athrad", "place/brithiach", "place/falls-of-sirion",
  "place/gates-of-sirion", "place/eldalonde", "place/vinyalonde", "place/nindamos"]);   // (Minas Tirith carries no river: the Anduin runs on past the Harlond)   // their own water gives way to the map's river (settlements.js)

/** River ribbons are cut where a hero model covers the ground (its own water shows). */
export function riverCuts(places, catalog) {
  const out = [];
  for (const pl of places) {
    const id = catalog.heroFor[pl.id];
    if (!id || OWN_RIVER.has(pl.id) || noModel(pl.id, catalog.heroFor)) continue;
    const size = catalog.byId[id].size_m || [400, 400];
    out.push({ x: pl.x, z: pl.z, r: Math.max(size[0], size[1]) / 2 * heroScale(pl.id) * 0.85 });
  }
  return out;
}

// Roads stop this far (km) from these places: their own quays, courts and stairs take over. (Close in the map's roads
// ride a little above the land, and ran across the Grey Havens' terraces.)
const ROAD_END_KM = { "place/grey-havens": 4.9 };

/** Circles (km) the map's roads stop short of. */
export function roadCuts(places) {
  return places.filter((pl) => ROAD_END_KM[pl.id]).map((pl) => ({ x: pl.x, z: pl.z, r: ROAD_END_KM[pl.id] }));
}

// Ground laid under a pad (default: the land as it is).
const GRASS = new Set(["place/edoras", "place/minas-tirith", "place/hobbiton", "place/bree", "place/caras-galadhon",
  "place/beorns-hall", "place/fornost", "place/annuminas", "place/rivendell", "place/dale", "place/dale-ruins",
  "place/ravenhill", "place/erech", "place/dunharrow", "place/front-gate", "place/stone-trolls", "place/carrock",
  "place/grey-havens", "place/white-towers", "place/cross-roads", "place/field-of-cormallen", "place/rhosgobel", "place/greenfields",
  "place/brandy-hall", "place/crickhollow", "place/bywater", "place/fords-of-isen", "place/dol-amroth", "place/michel-delving",
  "place/three-farthing-stone",
  // the Second Age's open places: Aldarion's haven in its felled clearing (UT), the downs of Emerië and Hyarastorni
  "place/vinyalonde", "place/emerie", "place/hyarastorni"]);

// Ground drained and darkened under a pad: Morgul Vale, where the flowers were pale and the air
// stank (TT IV-8); the hill of Dol Guldur.
const BLIGHT = new Set(["place/minas-morgul", "place/dol-guldur", "place/cirith-ungol", "place/shelobs-lair", "place/isenmouthe", "place/durthang",
  "place/morannon"]);   // the Desolation before the Morannon (TT IV-2)
// Pads that only lay their ground, leaving the land's shape as it is (a high pass, a mountainside).
const GROUND_ONLY = new Set(["place/morannon", "place/minas-morgul", "place/dol-guldur", "place/dol-amroth",
  "place/weathertop", "place/isengard", "place/rivendell", "place/argonath", "place/fornost"]);   // (the Morannon's pass, the Morgul Vale, Amon Lanc, Weathertop and Fornost's down are landforms of their own)

const SETTLED = new Set(["city", "town", "village", "fortress", "haven", "delving", "ruin", "dwelling", "tower", "landmark"]);

// Ground kept treeless further out than a piece's footprint (km): Cirith Gorgor and the Desolation before it.
const CLEAR_KM = { "place/morannon": 26, "place/dol-guldur": 4.6,   // (Amon Lanc: only its naked top; the woods climb its flanks)
  "place/isengard": 14,   // Nan Curunir, its trees felled for Saruman's fires: weeds, thorns and stumps (TT III-8)
  "place/crickhollow": 3.4,   // its garden and lane in the open, not lost among the map's great trees
  // the Fords: the open river-bed and the eyot with the mound of the fallen (TT III-8), which the map's woods of
  // the west bank had closed round in a small clearing
  "place/fords-of-isen": 6 };

/** Ground kept free of forest trees: hero footprints, and the land around town models. */
export function clearings(places, catalog) {
  const out = [];
  for (const pl of places) {
    const id = catalog.heroFor[pl.id];
    if (id) {
      const size = catalog.byId[id].size_m || [400, 400];
      out.push({ x: pl.x, z: pl.z, r: CLEAR_KM[pl.id] ?? Math.max(size[0], size[1]) / 2 * heroScale(pl.id) * 1.15 });   // square plates: reach the corners
    } else if (SETTLED.has(pl.type)) out.push({ x: pl.x, z: pl.z, r: 2.2 });
  }
  return out;
}

// Crossings whose miniature carries a bridge or ford: set on the river itself. The data puts the place
// by the river; the river's natural course may pass a little off it.
const ON_RIVER = { "place/last-bridge": "hydro/mitheithel-gwathlo", "place/brandywine-bridge": "hydro/baranduin",
  "place/fords-of-isen": "hydro/isen", "place/ford-of-bruinen": "hydro/bruinen", "place/bucklebury-ferry": "hydro/baranduin", "place/old-ford": "hydro/anduin",
  "place/iant-iaur": "hydro/esgalduin", "place/tol-sirion": "hydro/sirion",
  "place/sarn-athrad": "hydro/gelion", "place/brithiach": "hydro/sirion", "place/falls-of-sirion": "hydro/sirion",
  "place/gates-of-sirion": "hydro/sirion" };

// Landmarks that stand by a road: set on the road itself (the piece leaves its own road out and stands beside the
// map's). The data's sketched point may lie a few km off: the Three-Farthing Stone was "by the East Road" (RotK VI-8).
const ON_ROAD = { "place/three-farthing-stone": "route/east-road" };

// Havens whose quays belong on the shore: moved this far (km) along this bearing, to where the map's coast is.
// Pelargir upon Anduin: the walled city in the angle below the Sirith's mouth, its quays on the great river
// (the data puts the place at the confluence itself).
// Umbar: the data's point lies out in its firth; the city's quays go on the firth's southern shore.
// (Pelargir a little further south: the Sirith ran over the walls' north-east corner instead of meeting the Anduin above them)
const TO_SHORE = { "place/grey-havens": [270, 2.4], "place/pelargir": [206, 4.53], "place/umbar": [205, 8.3],
  // the Falas: Brithombar at the Brithon's mouth on the shore (the sketch's point lay 11 km inland); Barad Nimras on
  // its cape; Vinyamar under Mount Taras "by the sea" (UT), its terrace looking over the shore
  "place/brithombar": [275, 11.2], "place/eglarest": [355, 0.55],
  // Eithel Ivrin on the northern shore of the pool, under Ered Wethrin (the falls drop south into the map's lake)
  "place/eithel-ivrin": [0, 5.3], "place/barad-nimras": [205, 4.0], "place/vinyamar": [290, 14.5],
  // the Harlond: its quays on the Anduin's northern bank where the river bends west below the Pelennor (RotK V-1);
  // the data's point lies 1.6 km from the water, under the city's first wall at the map's scale
  "place/harlond": [111, 2.3],
  // Linhir upon the Gilrain (RotK V-9): the data's point lies on the river where it turns south-west; the haven's
  // houses on the east bank of the reach above the bend, its quay along the water (the kit's quay street ran across it)
  "place/linhir": [346, 1.03],
  // Númenor's havens onto the map's shores (measured on the coast field): Rómenna on the south side of its firth (UT
  // map), Andúnië under the cliffs at the head of its bay, Eldalondë at the Nunduinë's mouth, Nindamos at the Siril's;
  // Vinyalondë onto the Gwathló's bank at its mouth (UT)
  "place/romenna": [9, 7.0], "place/andunie": [315, 9.9], "place/eldalonde": [90, 2.9], "place/nindamos": [135, 4.7],
  "place/vinyalonde": [108, 6.3],
  // the Eldar's lesser havens (the haven kit, its quay on its +Z edge): Forlond and Harlond on the Gulf of Lhûn's
  // northern and southern shores, the Havens of Sirion at the river's mouths, Avallónë on Tol Eressëa's eastern shore
  // (the data's points lay out in the water, or inland: the kit's terrace stood as a square plate in the sea)
  // (measure the shore by the coast, not by height: Sirion's delta marshes lie at the sea's own level)
  "place/forlond": [320, 2.4], "place/harlond-lindon": [185, 6.0], "place/havens-of-sirion": [0, 1.2],
  "place/avallone": [118, 6.2] };

// Pieces that stand where the text puts them rather than at the data's sketched point: moved this far (km)
// along this bearing. The Black Gate: the data's point lies on the Ephel Dúath's eastern slope, inside the
// pass; the gate stands across the pass's mouth, where the ends of the two ranges draw together over the
// Dagorlad (TT IV-3).
// ...or to a point: Cirith Ungol's tower and Shelob's Lair stood ~20 km east of the crest, low on the Mordor side.
// The Stairs climb the Morgul Vale's northern side to the tunnel near the top of the range; the cleft is at the
// crest above it, and the tower on the eastern shoulder just below the cleft, looking into Mordor (TT IV-8 to IV-10).
// (Points written by hand in this file and in walls.js are scene km on the sheet they were measured on: the Third
// Age's unless said; onSheet moves them onto the sheet shown.)
const MOVED_TO = { "place/cirith-ungol": [539.4, 458.6], "place/shelobs-lair": [530.3, 457.6] };
const CLEFT = [-4.5, -0.5];                               // (km from Cirith Ungol's tower, once moved)
// The origins (meta.origin_km) of the sheets hand-written points were measured on. A sheet's scene x is km east of
// its origin, z km south of it, so a point moves from one sheet to another by the difference of their origins.
const SHEET_ORIGIN = { "third-age": [440.27728292261435, 493.4774546090965], "first-age": [-605.992760244878, 1322.0548412204068] };
export function onSheet(meta, from = "third-age") {
  const o = SHEET_ORIGIN[from], m = meta.origin_km;
  if (!o || !m) return (p) => p;
  const dx = o[0] - m[0], dz = m[1] - o[1];
  return ([x, z]) => [x + dx, z + dz];
}
const MOVED = { "place/morannon": [22.8, 22.7],
  // Menegroth in Region, on the south bank where the Esgalduin turns west (Silm ch. 10): its hill set back from the
  // river so the gates and bridge look north-north-west across it. Nargothrond in the cliff on the Narog's west bank
  // (Silm ch. 13): the data's point lies 4 km inside the hills, the doors 2 km above the river.
  "place/menegroth": [150, 2.0], "place/nargothrond": [90, 1.5],
  // Isengard: the ring stands at the head of its vale, "under the shelter of the mountain-side" of Methedras (TT III-8),
  // its back against the range's last foot; the vale opens south toward the Isen's plain and the Fords
  "place/isengard": [0, 5],
  // Osgiliath: set 2.5 km upstream onto the Anduin's straight reach, so its quays and broken bridge lie along the
  // map's river; at the data's point the river bends south-west through the southern half of the ruins
  "place/osgiliath-ruins": [354, 2.5], "place/osgiliath": [354, 2.5],
  // Beorn's house: the map's East Road ran through the hedge and over the hall. From the Carrock the company walked
  // east to it, and left it riding north for the Elf-path, the Old Forest Road away to the south (Hobbit ch. 7, 8)
  "place/beorns-hall": [0, 4],
  // Rivendell: the piece's own stream (0.72 km off its centre) laid on the map's Bruinen
  "place/rivendell": [149, 0.72],
  // Edoras: the data's point lies 2.3 km from the Snowbourn, inside the hill's dike, so the river ran through the
  // hill (and was cut away under it). The hill stands beside the river, the stream at its foot, a little out on the
  // falling land below the mountains' feet, where its levelled ground lies nearest the river's own height
  "place/edoras": [333.4, 5.59],
  // Hobbiton: the Hill stands north of the Water, Bag End looking over meadows sloping down to it, the mill by
  // the Water and the bridge on the road to Bywater (FR I-1); the data's point lies 2.1 km south of the river.
  // Moved so the piece's own Water, mill and bridge lie on the map's Water (the piece faces 197, settlements.js)
  "place/hobbiton": [24.0, 5.16],
  // Caras Galadhon: the Celebrant ran through the city's ring (4.5 km from the data's point); the city stands in the
  // Naith with the river south of it (FR II-6, II-7)
  "place/caras-galadhon": [21.8, 2.7],
  // Dale: the piece's own loop of the River Running round the town's east side laid on the map's river (within
  // ~0.3 km; the piece faces 162, settlements.js), so there are not two rivers, the bridge east of the gate on it
  "place/dale": [143.1, 1.25], "place/dale-ruins": [143.1, 1.25],
  // Dunharrow: the data's Snowbourn rises at the Hold and ran down across the Firienfeld and the cliff-road. The Hold
  // looks east over Harrowdale (the piece faces 90, settlements.js) from the mountains' lap, the river below the cliff
  // at the foot of the zig-zag road (RotK V-3)
  "place/dunharrow": [270, 4.7] };
// ...and the roads that ended at the old point follow, by these waypoints. The Harad Road leaves the Gate
// between the Towers of the Teeth, turns west round the northern end of the Ephel Dúath and runs south along
// its western feet (TT IV-3).
const ROAD_VIA = { "place/morannon": { road: "route/harad-road", via: [[546.4, 223.8], [538, 219.6], [524, 216.5], [511, 226], [506, 252], [505, 290]], rejoin: 2 } };
// Which way the miniatures that carry a landform face (compass bearing of their front): the gate looks out
// of Mordor, north-north-west across the Dagorlad, its pass running back into Udûn.
export const MORANNON_FACING = 343;
export const MORGUL_FACING = 287;      // down its vale toward the Cross-roads (TT IV-8)
// Landforms a piece needs and the map's terrain lacks (landforms.js): shaped when the atlas loads.
// Landforms raised on a piece's levelled pad, after the levelling (data.js levelPads): the piece's own hill made in the
// terrain, so the map's ground carries its houses (the piece's turf gives way, settlements.js GROUND_ALL).
const OVER_PAD = { "place/bree": (pl, sample) => breeHill({ x: pl.x, z: pl.z, bearing: 270, k: heroScale(pl.id), sample }),
  // the Dwimorberg (RotK V-3): the piece's black wall at the Dimholt's back, 290 m behind the field's centre, with the
  // mountain itself rising on behind it; the pad had levelled the land there, and the wall stood as a dark block
  "place/dunharrow": (pl, sample) => cliffBehind({ x: pl.x - 300 * heroScale(pl.id), z: pl.z, bearing: 90, half: 9,
    rise: 520, depth: 2.4, seed: 71, sample }) };
const LANDFORM = { "place/morannon": (pl, sample) => cirithGorgor({ x: pl.x, z: pl.z, bearing: MORANNON_FACING, sample }),
  "place/minas-morgul": (pl, sample, meta) => imladMorgul({ x: pl.x, z: pl.z, bearing: MORGUL_FACING, sample,
    pass: ((p) => p && [p.x, p.z])(meta.places.find((q) => q.id === "place/morgul-pass")) }),
  "place/cirith-ungol": (pl, sample) => spiderCleft({ x: pl.x + CLEFT[0], z: pl.z + CLEFT[1], bearing: 92, sample }),
  "place/front-gate": (pl, sample) => ereborArms({ x: pl.x, z: pl.z, sample }),
  "place/west-gate": (pl, sample) => cliffBehind({ x: pl.x, z: pl.z, bearing: 270, sample }),
  "place/dol-guldur": (pl, sample) => amonLanc({ x: pl.x, z: pl.z, sample }),
  "place/weathertop": (pl, sample) => amonSul({ x: pl.x, z: pl.z, sample }),
  "place/fornost": (pl, sample) => fornostDown({ x: pl.x, z: pl.z, sample }),
  "place/henneth-annun": (pl, sample) => hennethHill({ x: pl.x, z: pl.z, sample }),
  "place/iron-hills": (pl, sample) => ironHall({ x: pl.x, z: pl.z, sample }),
  "place/isengard": (pl, sample) => nanCurunir({ x: pl.x, z: pl.z, bearing: 180, ring: 16.4 * heroScale(pl.id) / HERO_SCALE, sample }),
  "place/argonath": (pl, sample, meta, wetAt) => argonathGates({ x: pl.x, z: pl.z, sample, wetAt,
    river: ((meta.rivers || []).find((r) => r.id === "hydro/anduin") || { points: [] }).points }),
  "place/rivendell": (pl, sample, meta) => imladris({ x: pl.x, z: pl.z, bearing: 239, sample,
    river: ((meta.rivers || []).find((r) => r.id === "hydro/bruinen") || { points: [] }).points }) };
// Roads that end at a piece's centre but should stop short of it, at its foot (km before, along its facing): the
// Morgul Road comes up the vale floor to the white bridge, below the city's rocky seat.
// Roads that leave a piece along its river, laid beside the water instead of on it (offsets km from the place, then
// the road's own course from point `rejoin`): the Dale road leaves the Front Gate down the river's western bank.
const ROAD_BESIDE = { "place/front-gate": { road: "route/dale-road", via: [[-0.55, 1.6], [-0.65, 4.2], [-0.35, 7.0], [0.5, 9.8]], rejoin: 2 } };
const ROAD_STOP = { "place/minas-morgul": { road: "route/morgul-road", km: 7.4, bearing: MORGUL_FACING } };

/** Move river-crossing heroes onto the nearest point of their river, and havens onto their shore (before pads
 * and pieces are laid). */
export function snapToRivers(meta, catalog) {
  const T = onSheet(meta);
  for (const pl of meta.places) {
    if (MOVED_TO[pl.id] && catalog.heroFor[pl.id]) [pl.x, pl.z] = T(MOVED_TO[pl.id]);
    const sh = TO_SHORE[pl.id] || MOVED[pl.id];
    if (sh && (catalog.heroFor[pl.id] || TO_SHORE[pl.id])) {         // (havens move whether hero or common piece)
      const ox = pl.x, oz = pl.z;
      pl.x += sh[1] * Math.sin(sh[0] * Math.PI / 180);
      pl.z -= sh[1] * Math.cos(sh[0] * Math.PI / 180);
      const rv = ROAD_VIA[pl.id];
      const road = rv && (meta.roads || []).find((r) => r.id === rv.road);
      if (road && Math.hypot(road.points[0][0] - ox, road.points[0][1] - oz) < 1) {
        road.points = [[pl.x, pl.z], ...rv.via.map(T), ...road.points.slice(rv.rejoin)];
      }
      // (otherwise roads through or to the old point go through or to the new one: the West Road to Edoras's gate)
      if (!rv) {
        for (const r of meta.roads || []) {
          r.points = r.points.map(([x, z]) => (Math.hypot(x - ox, z - oz) < 1.2 ? [x + pl.x - ox, z + pl.z - oz] : [x, z]));
        }
      }
    }
    const bs = ROAD_BESIDE[pl.id];
    const broad = bs && catalog.heroFor[pl.id] && (meta.roads || []).find((r) => r.id === bs.road);
    if (broad && Math.hypot(broad.points[0][0] - pl.x, broad.points[0][1] - pl.z) < 1) {
      broad.points = [broad.points[0], ...bs.via.map(([dx, dz]) => [pl.x + dx, pl.z + dz]), ...broad.points.slice(bs.rejoin)];
    }
    const st = ROAD_STOP[pl.id];
    const sroad = st && catalog.heroFor[pl.id] && (meta.roads || []).find((r) => r.id === st.road);
    if (sroad) {
      const P = sroad.points, last = P[P.length - 1];
      if (Math.hypot(last[0] - pl.x, last[1] - pl.z) < 1) {
        const br = st.bearing * Math.PI / 180;
        P[P.length - 1] = [pl.x + st.km * Math.sin(br), pl.z - st.km * Math.cos(br)];
      }
    }
    const rid = ON_RIVER[pl.id] || ON_ROAD[pl.id];
    if (!rid || !catalog.heroFor[pl.id]) continue;
    let best = null;
    for (const r of [...(meta.rivers || []), ...(ON_ROAD[pl.id] ? meta.roads || [] : [])]) {
      if (r.id !== rid) continue;
      for (let i = 0; i < r.points.length - 1; i++) {
        const [ax, az] = r.points[i], [bx, bz] = r.points[i + 1];
        const dx = bx - ax, dz = bz - az, L2 = dx * dx + dz * dz || 1;
        const t = Math.min(1, Math.max(0, ((pl.x - ax) * dx + (pl.z - az) * dz) / L2));
        const x = ax + dx * t, z = az + dz * t, d = Math.hypot(x - pl.x, z - pl.z);
        if (!best || d < best.d) best = { x, z, d };
      }
    }
    if (best && best.d < 6) { pl.x = best.x; pl.z = best.z; }
  }
  offRivers(meta, catalog);
}

// Common pieces (the culture's town and village kits) a river ran through: a village "upon" its river stands by it,
// not across it (Calembel upon Ciril, RotK V-2; Stock on its brook). Radii (km) as the kits are drawn on the map
// (settlements.js SCALE); each such piece steps to the nearer bank, just clear of the water. (Havens stay: their quays
// belong on the water.)
const KIT_R = { village: 1.6, town: 1.9 };
// Towns, forts and havens drawn with the culture's kit stand on a small levelled pad (heroPads): on a slope their flat
// ground disc hung out pale over the falling land (Forannest on the mountains' foot). Radii (km) of the kits' discs.
const KIT_PAD = { town: 1.9, fortress: 1.1, haven: 2.2 };
function offRivers(meta, catalog) {
  const heroes = meta.places.filter((q) => catalog.heroFor[q.id]);
  for (const pl of meta.places) {
    // (not on a hero's own ground: Angband's gates are Thangorodrim's piece, and its pad and landform shape them)
    if (KIT_PAD[pl.type] && !catalog.heroFor[pl.id] && !heroes.some((q) => Math.hypot(q.x - pl.x, q.z - pl.z) < 10)) {
      pl.kitPad = KIT_PAD[pl.type];
    }
    const R = KIT_R[pl.type];
    if (!R || catalog.heroFor[pl.id] || TO_SHORE[pl.id]) continue;
    let best = null;
    for (const r of meta.rivers || []) {
      for (let i = 0; i < r.points.length - 1; i++) {
        const [ax, az] = r.points[i], [bx, bz] = r.points[i + 1];
        const dx = bx - ax, dz = bz - az, L2 = dx * dx + dz * dz || 1;
        const t = Math.min(1, Math.max(0, ((pl.x - ax) * dx + (pl.z - az) * dz) / L2));
        const x = ax + dx * t, z = az + dz * t, d = Math.hypot(x - pl.x, z - pl.z);
        if (!best || d < best.d) best = { x, z, d, tx: dx / Math.sqrt(L2), tz: dz / Math.sqrt(L2) };
      }
    }
    // (clear of the strip beside a river that pads never raise, data.js levelPads RIV: there the kit's flat ground disc
    // hung pale over the falling bank)
    const want = R + 1.9;
    if (!best || best.d >= want) continue;
    // away from the river, on the side the place already lies (on the water itself: the left bank)
    let nx = pl.x - best.x, nz = pl.z - best.z;
    if (best.d < 0.05) { nx = -best.tz; nz = best.tx; }
    const L = Math.hypot(nx, nz) || 1;
    const ox = pl.x, oz = pl.z;
    // (and onto the far bank when the near one would set it on another village's kit: Budgeford stepped off the Water
    // onto Whitfurrows, its mill-pond under the other's bank)
    const clash = (x, z) => meta.places.some((q) => q !== pl && KIT_R[q.type] && !catalog.heroFor[q.id]
      && Math.hypot(q.x - x, q.z - z) < (R + KIT_R[q.type]) * 0.95);
    let sx = nx / L, sz = nz / L;
    if (clash(best.x + sx * want, best.z + sz * want) && !clash(best.x - sx * want, best.z - sz * want)) { sx = -sx; sz = -sz; }
    pl.x = best.x + sx * want; pl.z = best.z + sz * want;
    pl.kitPad = R;                                            // (levelled under it: heroPads)
    for (const r of meta.roads || []) {                      // (roads to the old point go to the new one)
      r.points = r.points.map(([x, z]) => (Math.hypot(x - ox, z - oz) < 1.2 ? [x + pl.x - ox, z + pl.z - oz] : [x, z]));
    }
  }
}

// Named lands (meta.areas) that lie between the Shadow's pieces and take their ashen ground, treeless:
// Udûn, the dale behind the Black Gate, full of pits and forges (RotK VI-2, VI-3). [rIn, rOut] km.
const AREA_BLIGHT = { "relief/udun": [13, 24] };
// ...and grass, treeless: the crown of the Barrow-downs (FR I-8), which the map's forest cover overruns.
const AREA_GRASS = { "relief/barrow-downs": [7, 11] };
// ...and the ash of Mordor: Lithlad, "the plain of ash" below the Ered Lithui (TT IV-3), painted like steppe: laid
// along the mountains' foot from the Dark Tower's spur eastward (offsets from the data's point, km).
const AREA_ASH = { "cover/dor-daedeloth": [30, 52],   // the reeking slag about Thangorodrim (Silm ch. 13)
  "cover/lithlad": [32, 62] };
const ASH_ALONG = { "cover/lithlad": [[-88, -8], [0, 0], [82, -6]] };

/** Landforms of places with no piece of their own: Caradhras the Redhorn (FR II-3); the beacon-hills (RotK V-1);
 * the Barrow-downs (FR I-8). */
export function placeLandforms(places, areas = []) {
  const out = [];
  const bd = areas.find((a) => a.id === "relief/barrow-downs");
  if (bd && bd.ring) out.push({ id: bd.id, x: bd.x, z: bd.z, R: 15, rIn: 0, rOut: 0, level: false, ground: null,
    shape: (sample) => barrowDowns({ x: bd.x, z: bd.z, ring: bd.ring, sample }) });
  areas.filter((a) => BEACONS.includes(a.id)).forEach((a, k) => out.push({ id: a.id, x: a.x, z: a.z, R: 3.6, rIn: 0, rOut: 0,
    level: false, ground: null, shape: (sample) => beaconHill({ x: a.x, z: a.z, sample, seed: k }) }));
  const isle = places.find((p) => p.id === "place/cair-andros");       // (the isle: 1,030 x 244 m at 0.018 km/m)
  if (isle) out.push({ id: isle.id, x: isle.x, z: isle.z, R: 9, rIn: 0, rOut: 0, level: false, ground: null,
    shape: (sample) => isleChannel({ x: isle.x, z: isle.z, bearing: 113, len: 9.3, wide: 2.2, sample }) });
  // Tol Sirion, the isle in the river in the Pass of Sirion (Silm ch. 14): its piece's isle is 340 x 156 m and its water 524 x 300 m at 0.018 km/m
  const tol = places.find((p) => p.id === "place/tol-sirion");
  if (tol) out.push({ id: tol.id, x: tol.x, z: tol.z, R: 7, rIn: 0, rOut: 0, level: false, ground: null,
    shape: (sample) => isleChannel({ x: tol.x, z: tol.z, bearing: 180, len: 3.0, wide: 1.2, sample }) });
  const doom = places.find((p) => p.id === "place/mount-doom");     // (its piece's base radius: 4,200 m at 0.0019 km/m)
  if (doom) out.push({ id: doom.id, x: doom.x, z: doom.z, R: 8, rIn: 0, rOut: 0, level: false, ground: null,
    shape: (sample) => doomPlain({ x: doom.x, z: doom.z, r: 8.0, sample }) });
  // Ard-galen levelled under Thangorodrim's piece (its apron's radius: 7,600 m at 0.0045 km/m), so the piece's three
  // towers stand in place of the terrain's.
  const thang = places.find((p) => p.id === "place/thangorodrim");
  if (thang) out.push({ id: thang.id, x: thang.x, z: thang.z, R: 46, rIn: 0, rOut: 0, level: false, ground: null,
    shape: (sample) => slagPlain({ x: thang.x, z: thang.z, rFull: 35, rOut: 46, sample }) });
  // The Mittalmar levelled under the Meneltarma's piece (its roots' reach: 1,750 m at 0.009 km/m), so the piece's
  // pillar, roots, road and tombs stand in place of the terrain's peak (UT, NoME XIII).
  const men = places.find((p) => p.id === "place/meneltarma");
  if (men) out.push({ id: men.id, x: men.x, z: men.z, R: 19, rIn: 0, rOut: 0, level: false, ground: null,
    shape: (sample) => slagPlain({ x: men.x, z: men.z, rFull: 13, rOut: 19, sample }) });
  const car = places.find((p) => p.id === "place/caradhras");
  if (car) out.push({ id: car.id, x: car.x, z: car.z, R: 9, rIn: 0, rOut: 0, level: false, ground: null,
    shape: (sample) => redhorn({ x: car.x, z: car.z, sample }) });
  return out;
}

// Routes the text gives that the map lacks, about the pieces it now shows (TT IV-8 to IV-10): the road on from
// Minas Morgul's gate over the Morgul Pass into Mordor, and the Stairs of Cirith Ungol, climbing the Morgul Vale's
// northern wall from the vale floor to the tunnel at the top.
const ROUTES = [
  { id: "route/morgul-pass", name: "The road over the Morgul Pass",
    points: [[526.8, 468.2], [531.5, 469.1], [537.5, 470.3], [542, 471.6], [547.5, 473], [554, 474.6]] },
  { id: "route/stairs-of-cirith-ungol", name: "The Stairs of Cirith Ungol",
    points: [[516.5, 462.4], [518.6, 460.6], [521.2, 461.2], [523.4, 459.4], [525.8, 459.9], [527.6, 458.3], [529.6, 458.0]] },
  // Sauron's Road (RotK VI-3): from the Dark Tower's western gate over the plain to the Sammath Naur's door in the
  // eastern side of Mount Doom
  { id: "route/sauron-road", name: "Sauron's Road", needs: "place/mount-doom",
    points: [[662.5, 385.6], [655, 389.4], [647, 392.9], [639.5, 396], [633.6, 398.4], [631.1, 399.4]] },
];
// Journeys the text gives that the data lacks (captions in our own words; dates from RotK Appendix B). `when`: the
// maps they are told on (a map's date begins so).
const JOURNEYS = [
  // Silm ch. 19 (Of Beren and Lúthien) and ch. 22: told on the map of FA 450, a few years before the tale (FA 460-470)
  { id: "journey/beren-and-luthien", title: "Beren and Lúthien", subtitle: "A mortal man, an elf-maiden and a Silmaril",
    colour: "#3a5aa8", when: "FA", stops: [
      { place: "place/dorthonion", sources: ["Silm ch. 19"],
        caption: "Beren, last of Barahir's outlaws, lives alone in the woods of Dorthonion, hunted by Morgoth's servants." },
      { place: "place/ered-gorgoroth", sources: ["Silm ch. 19"],
        caption: "Hunted, Beren flees south over the Mountains of Terror, a road no mortal had dared." },
      { place: "place/nan-dungortheb", sources: ["Silm ch. 19"],
        caption: "Down in Nan Dungortheb he passes the webs of Ungoliant's monstrous brood, and comes at last to the edge of Doriath." },
      { place: "place/menegroth", sources: ["Silm ch. 19"],
        caption: "In the woods of Neldoreth Beren sees Lúthien dancing. King Thingol asks, as her bride-price, a Silmaril from Morgoth's crown." },
      { place: "place/nargothrond", sources: ["Silm ch. 19"],
        caption: "At Nargothrond King Finrod keeps his oath to Beren's father, and sets out with him and ten faithful elves." },
      { place: "place/tol-sirion", sources: ["Silm ch. 19"],
        caption: "Sauron takes them in his tower on the isle. Lúthien comes with Huan the great hound; Sauron is beaten and the tower thrown down." },
      { place: "place/angband", sources: ["Silm ch. 19"],
        caption: "In the shapes of a wolf and a bat they pass the gates of Angband. Lúthien sings Morgoth to sleep, and Beren cuts a Silmaril from his iron crown." },
      { place: "place/doriath", sources: ["Silm ch. 19"],
        caption: "The wolf Carcharoth bites off Beren's hand with the jewel in it. Thorondor's eagles carry them home over the mountains to Doriath." },
      { place: "place/tol-galen", sources: ["Silm ch. 19", "Silm ch. 22"],
        caption: "After the Hunting of the Wolf, Beren and Lúthien come back from death and live on together in Tol Galen, the green isle." },
    ] },
  // the Akallabêth: the Faithful's flight before the Downfall (SA 3319), told on the map of SA 3300
  { id: "journey/elendils-flight", title: "The Flight of Elendil", subtitle: "The Faithful escape the Downfall of Númenor",
    colour: "#2f5f8a", when: "SA", stops: [
      { place: "place/armenelos", sources: ["Akallabêth"],
        caption: "Before Sauron has the White Tree burned, Isildur steals into the King's court and takes a fruit of Nimloth." },
      { place: "place/romenna", sources: ["Akallabêth"],
        caption: "Elendil, his sons Isildur and Anárion and the Faithful board nine ships off the east coast, with the seedling of the Tree and the seeing-stones." },
      { place: "place/grey-havens", sources: ["Akallabêth", "RotK Appendix A"],
        caption: "Númenor is drowned behind them. A great wind drives the ships east, and Elendil is cast ashore in Lindon, where Gil-galad welcomes him." },
    ] },
  { id: "journey/merry-and-pippin", title: "Merry and Pippin", subtitle: "Two hobbits, the Ents and the fall of Isengard",
    colour: "#5a7a2e", when: "TA 3018", stops: [
      { place: "place/rauros", date: "TA 3019, 26 February", sources: ["TT III-1", "RotK Appendix B"],
        caption: "Above the falls of Rauros the Fellowship breaks. Orcs carry off Merry and Pippin, and Boromir falls defending them." },
      { place: "place/fangorn", date: "TA 3019, 29 February", sources: ["TT III-3", "TT III-4", "RotK Appendix B"],
        caption: "The hobbits escape into Fangorn Forest and meet Treebeard, the oldest of the Ents, who carries them to his home." },
      { place: "place/isengard", sources: ["TT III-4", "TT III-8", "TT III-9"],
        caption: "Roused at last, the Ents march on Isengard. They break its walls and let the River Isen in to flood the ring around Orthanc." },
      { place: "place/minas-tirith", date: "TA 3019, 9 March", sources: ["RotK V-1", "RotK Appendix B"],
        caption: "Pippin rides with Gandalf on Shadowfax to Minas Tirith, the city of seven walls, and swears to serve its Steward." },
    ] },
  { id: "journey/paths-of-the-dead", title: "The Paths of the Dead", subtitle: "Aragorn and the Grey Company to Pelargir",
    colour: "#3f6f5a", when: "TA 3018", stops: [
      { place: "place/helms-deep", date: "TA 3019, 6 March", sources: ["RotK V-2", "RotK Appendix B"],
        caption: "The Grey Company finds Aragorn at Helm's Deep. Aragorn chooses the darkest road: the Paths of the Dead." },
      { place: "place/dunharrow", date: "TA 3019, 7 March", sources: ["RotK V-2", "RotK V-3"],
        caption: "At Dunharrow, past the stone figures of the Púkel-men, they come to the Dark Door under the Dwimorberg." },
      { place: "place/erech", date: "TA 3019, 8 March", sources: ["RotK V-2", "RotK Appendix B"],
        caption: "Through the mountain and out at the Stone of Erech at midnight, where the Dead of the oath gather to follow him." },
      { place: "place/pelargir", date: "TA 3019, 13 March", sources: ["RotK V-9", "RotK Appendix B"],
        caption: "The Shadow Host drives the Corsairs from their ships at Pelargir; Aragorn takes the black fleet." },
      { place: "place/minas-tirith", date: "TA 3019, 15 March", sources: ["RotK V-6", "RotK Appendix B"],
        caption: "The black ships come up the Anduin to the Harlond with Aragorn's banner, and the battle of the Pelennor turns." },
    ] },
];
// The Hobbit's journey in the data passes by the pieces the story is told with: stops added at the Eagles' Eyrie, the
// spiders' glade in Mirkwood and the Back Door, captions re-told around them (sources per stop).
const JOURNEY_EDITS = { "journey/there-and-back-again": [
  { after: "place/front-porch", stop: { place: "relief/eagles-eyrie", sources: ["Hobbit: ch. 6"],
    caption: "Trapped in the trees by wolves and goblins, they are snatched up by the Great Eagles and carried to the eagles' eyrie high on the mountainside." } },
  { place: "place/carrock", sources: ["Hobbit: ch. 7"],
    caption: "In the morning the eagles fly them east and set them down on the Carrock, a great rock in the Great River." },
  { after: "place/beorns-hall", stop: { place: "place/mirkwood", sources: ["Hobbit: ch. 8"],
    caption: "Deep in Mirkwood, giant spiders wrap the dwarves in their webs. Bilbo fights them with his little sword, and names it Sting." } },
  { before: "place/front-gate", stop: { place: "place/back-door", sources: ["Hobbit: ch. 11", "Hobbit: ch. 12"],
    caption: "On Durin's Day the last light of the setting sun shows the keyhole of the hidden door. Bilbo creeps down the tunnel and finds Smaug asleep on his gold." } },
  { place: "place/front-gate", sources: ["Hobbit: ch. 12", "Hobbit: ch. 14"],
    caption: "Smaug bursts out of the Mountain in fury and flies off to burn Lake-town, where Bard's black arrow brings him down." },
  { place: "place/ravenhill", sources: ["Hobbit: ch. 17"],
    caption: "Dwarves, elves and men nearly fight over the treasure, until goblins and wolves come: the Battle of Five Armies. Bilbo watches from Ravenhill." },
] };
function editJourneys(meta) {
  const has = new Set([...meta.places, ...(meta.areas || [])].map((p) => p.id));
  for (const j of meta.journeys || []) {
    for (const e of JOURNEY_EDITS[j.id] || []) {
      if (e.stop) {
        if (!has.has(e.stop.place) || j.stops.some((st) => st.place === e.stop.place)) continue;
        const k = j.stops.findIndex((st) => st.place === (e.after || e.before));
        if (k >= 0) j.stops.splice(e.after ? k + 1 : k, 0, { ...e.stop });
      } else {
        const st = j.stops.find((q) => q.place === e.place);
        if (st) Object.assign(st, { caption: e.caption, sources: e.sources });
      }
    }
  }
}
export function extraJourneys(meta) {
  editJourneys(meta);
  const has = new Set(meta.places.map((p) => p.id));
  for (const j of JOURNEYS) {
    if (!String(meta.when || "").startsWith(j.when) && meta.when !== "ALL") continue;
    if ((meta.journeys || []).some((q) => q.id === j.id) || !j.stops.every((st) => has.has(st.place))) continue;
    const { when, ...rest } = j;
    (meta.journeys ||= []).push(rest);
  }
}

// Named points the text gives that the data lacks, where a piece stands: the Eagles' eyrie, high on the Misty
// Mountains' eastern side above the Anduin vale (The Hobbit ch. 6, 7).
const EXTRA_POINTS = [{ id: "relief/eagles-eyrie", label: "The Eagles' Eyrie", kind: "peak", x: 8.0, z: -552.0, size_km: 6,
  sources: ["Hobbit ch. 6", "Hobbit ch. 7"] },
  // the Siege of Angband (FA 60-455): the camps of the Noldor's leaguer on Ard-galen, facing Thangorodrim (Silm ch. 13);
  // only in the First Age's atlas (the Third Age's map has no Ard-galen)
  { id: "area/leaguer-angband", label: "The Leaguer of Angband", kind: "camp", x: -600, z: -472, size_km: 8, age: "first-age",
    sources: ["Silm ch. 13 (Of the Return of the Noldor)"] },
  { id: "area/leaguer-fingolfin", label: "Fingolfin's horsemen", kind: "camp", x: -700, z: -455, size_km: 8, age: "first-age",
    sources: ["Silm ch. 13: 'their horsemen rode upon Ard-galen'"] },
  { id: "area/leaguer-dorthonion", label: "Watch of Dorthonion", kind: "camp", x: -505, z: -440, size_km: 8, age: "first-age",
    sources: ["Silm ch. 13, 14 (Angrod and Aegnor)"] }];
export function extraPoints(meta, catalog) {
  for (const a of EXTRA_POINTS) {
    if (a.age && !(meta.areas || []).some((q) => /ard-galen$/.test(q.id))) continue;     // (the First Age's points)
    if (catalog.heroFor[a.id] && !(meta.areas || []).some((q) => q.id === a.id)) {
      const [x, z] = onSheet(meta, a.age || "third-age")([a.x, a.z]);           // (measured on its own Age's sheet)
      (meta.areas ||= []).push({ ...a, x, z });
    }
  }
}

export function extraRoutes(meta, catalog) {
  const T = onSheet(meta);
  for (const r of ROUTES) {
    if (!catalog.heroFor[r.needs || "place/minas-morgul"]) continue;
    if (!(meta.roads || []).some((q) => q.id === r.id)) (meta.roads ||= []).push({ ...r, points: r.points.map(T) });
  }
}

// The beacon-hills of Gondor (RotK V-1): each is raised to a crown of its own (landforms.js beaconHill).
export const BEACONS = ["relief/amon-din", "relief/eilenach", "relief/nardol", "relief/erelas", "relief/min-rimmon",
  "relief/calenhad", "relief/halifirien"];
// The Ered Lithui, the Ash Mountains: Mordor's northern fence (RotK VI-2, VI-3). The data's range is broad and gentle
// and painted like the steppe north of it; its crest (traced from the terrain) is laid with the ash of Mordor.
const ASH_MOUNTAINS = [[580, 221], [610, 221], [640, 215], [670, 214], [700, 196], [730, 198], [760, 197], [790, 193],
  [820, 197], [850, 197], [880, 194], [910, 196], [940, 196]];
export function rangeGround(places = []) {
  if (!places.some((p) => p.id === "place/ered-lithui")) return [];
  // (centred a little south of the crest: the flanks above Mordor are ash to their feet)
  return ASH_MOUNTAINS.map(([x, z], k) => ({ id: `ash-mountains#${k}`, x, z: z + 7, R: 14, rIn: 14, rOut: 25, sink: 0,
    front: null, ground: "blight", level: false }));
}

/** Ashen, treeless ground over the named lands of AREA_BLIGHT (ground-only pads, and clearings for the woods). */
export function areaGround(areas = []) {
  return areas.filter((a) => AREA_BLIGHT[a.id] || AREA_GRASS[a.id] || AREA_ASH[a.id]).flatMap((a) => {
    const [rIn, rOut] = AREA_BLIGHT[a.id] || AREA_GRASS[a.id] || AREA_ASH[a.id];
    const ground = AREA_BLIGHT[a.id] ? "blight" : AREA_GRASS[a.id] ? "grass" : "ash";
    return (ASH_ALONG[a.id] || [[0, 0]]).map(([ox, oz], k) => ({ id: `${a.id}#${k}`, x: a.x + ox, z: a.z + oz, R: rIn, rIn, rOut,
      sink: 0, front: null, ground, level: false }));
  });
}

// Pads levelled only behind a piece's front edge (bearing of the front, km along it: flat to the first, none past the
// second), the land in front left as it is: the Firienfeld above its cliff, Harrowdale below (RotK V-3).
const BACK_ONLY = { "place/dunharrow": [90, 1.6, 3.4] };
// A river may run inside a piece's square plate but outside what the piece draws (fraction of its radius): there its
// channel stays as the land has it. Minas Tirith's outer wall stands at about 0.8 of its plate, and at the map's
// scale the Anduin's knee by the Harlond (RotK V-1) passes 11.7 km from its centre, under the plate's corner; the
// levelled Pelennor lifted the river 200 m onto it, the water climbing to the quays.
const RIVER_CORE = { "place/minas-tirith": 0.82 };

/** Level pads (km) under padded heroes: flat inside `rIn`, blending back by `rOut`. */
export function heroPads(places, catalog, meta = { places, rivers: [] }) {
  const pads = [];
  for (const pl of places) {
    const id = catalog.heroFor[pl.id];
    if (!id || !PADDED.has(pl.id)) continue;
    const size = catalog.byId[id].size_m || [400, 400];
    const R = Math.max(size[0], size[1]) / 2 * heroScale(pl.id);
    // A wide shoulder: a short blend cuts a steep, dark ring into hillsides.
    const b = FRONT_ONLY[pl.id], front = b === undefined ? null : [Math.sin(b * Math.PI / 180), -Math.cos(b * Math.PI / 180)];
    // Flat under the whole ground plate (corners included), then a wide shoulder.
    const [kIn, kOut, across] = PAD_SHAPE[pl.id] || [1.05, 2.2];
    pads.push({ id: pl.id, x: pl.x, z: pl.z, R, rIn: R * kIn, rOut: R * kOut, across, last: PAD_LAST.has(pl.id), sink: SINK[pl.id] || 0, front,
      behind: BEHIND[pl.id] ?? 0.62, riverCore: RIVER_CORE[pl.id] ?? 1,
      back: BACK_ONLY[pl.id] && [Math.sin(BACK_ONLY[pl.id][0] * Math.PI / 180), -Math.cos(BACK_ONLY[pl.id][0] * Math.PI / 180),
        BACK_ONLY[pl.id][1], BACK_ONLY[pl.id][2]],
      ground: GRASS.has(pl.id) ? "grass" : BLIGHT.has(pl.id) ? "blight" : null, level: !GROUND_ONLY.has(pl.id),
      shape: LANDFORM[pl.id] ? (sample, wetAt) => LANDFORM[pl.id](pl, sample, meta, wetAt) : null,
      over: OVER_PAD[pl.id] ? (sample) => OVER_PAD[pl.id](pl, sample) : null });
  }
  // Kits stepped off a river (offRivers) stand on the valley's side: a small pad, or their flat ground disc hangs pale
  // over the falling land
  for (const pl of places) {
    if (!pl.kitPad) continue;
    const R = pl.kitPad;
    pads.push({ id: pl.id, x: pl.x, z: pl.z, R, rIn: R * 1.3, rOut: R * 2.4, last: false, sink: 0, front: null, behind: 0.62,
      back: null, riverCore: 0, ground: null, level: true, shape: null, over: null });   // (a kit never raises a river: the Harlond's quays stand on the Anduin)
  }
  return pads.sort((a, b) => a.last - b.last);   // (stable: the rest keep their order)
}

// Who wins when two names (or two landmark pieces) would overlap: the places the children know best first, then by kind.
const FIRST = ["minas-tirith", "erebor", "rivendell", "hobbiton", "edoras", "isengard", "mount-doom", "barad-dur", "morannon",
  "front-gate", "lothlorien", "moria", "helms-deep", "lake-town", "bree", "grey-havens", "osgiliath-ruins", "osgiliath",
  "dol-amroth", "minas-morgul", "weathertop", "elvenking-halls", "dale", "beorns-hall", "dol-guldur", "fornost"];
const KIND = ["city", "fortress", "town", "haven", "landmark", "peak", "dwelling", "delving", "village", "ruin", "crossing", "pass"];
export function placePriority(pl) {
  const i = FIRST.indexOf(pl.id.replace("place/", ""));
  if (i >= 0) return i;
  const k = KIND.indexOf(pl.type);
  return 100 + (k < 0 ? KIND.length : k);
}
