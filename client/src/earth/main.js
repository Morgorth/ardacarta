// Arda and our Earth (earth.html): the fan theory that Arda is our own world long ago, told as one film.
//
// It opens on the whole of Arda as Tolkien arranged it (the Ambarkanta: a flat, round world in the Outer Sea, Aman in
// the west, the Hither Lands in the middle, the Dark Land and the East Land beyond the East Sea), and as Arda's story
// runs, from the Two Lamps to the Downfall of Númenor, that map flows without a stop into our own: Aman into the
// Americas, the Helcaraxë into Greenland, the gulf from the west into the Mediterranean. When the world is made round,
// the map bends into the globe, and Middle-earth is laid on Europe (Hobbiton at Oxford, Tolkien's own anchor).
//
// How it is drawn:
//  * The world is one WebGL mesh, a grid of longitude and latitude in the view's frame. Its vertex shader blends two
//    positions: the Mollweide map (the flat, oval world) and the sphere (the round one), so the Downfall literally
//    bends the map into a globe. The depth test hides the far side.
//  * The land comes from nine stages of the morph (tools/earth_morph.py), signed distances three to a PNG: the shader
//    blends the two either side of the film's stage w, so the coasts flow. At the end the crisp map of today (drawn
//    from Natural Earth on a canvas) takes over.
//  * Everything else (Tolkien's ranges and names, Beleriand, Númenor, Middle-earth) is drawn over it on a 2D canvas.
//    Tolkien's lines ride the same warp as the land, recomputed in JavaScript from the same pairs of points.
//  * Every number in the picture is a track of keys on one timeline, eased through them without stopping: the film
//    never halts between chapters, and the bar under the story scrubs it like a video.
import "@fontsource/cinzel/600.css";
import "@fontsource/cinzel/700.css";
import "@fontsource/im-fell-english/400.css";
import "@fontsource/im-fell-english/400-italic.css";
import "./earth.css";
import * as THREE from "three";
import DATA from "./earth-data.json";
import WORLD from "./earth-world.json";
import morph0 from "./morph-0.png";
import morph1 from "./morph-1.png";
import morph2 from "./morph-2.png";
import { FR, setLang } from "../i18n.js";
import { speak, stopSpeaking, canSpeak } from "../speech.js";

const L = (o) => (o ? (FR ? o.fr : o.en) : "");
const D = Math.PI / 180;
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const lerp = (a, b, t) => a + (b - a) * t;
const smooth = (t) => t * t * (3 - 2 * t);
const wrapPI = (a) => a - 2 * Math.PI * Math.floor((a + Math.PI) / (2 * Math.PI));

// --- the story -----------------------------------------------------------------------------------------------------

// The chapters: when each begins on the timeline (seconds), and what the card says while it runs.
const CHAPTERS = [
  {
    t: 0,
    when: { en: "Before the Sun and the Moon", fr: "Avant le Soleil et la Lune" },
    title: { en: "Arda, as Tolkien drew it", fr: "Arda, telle que Tolkien l'a dessinée" },
    arda: {
      en: "Tolkien drew the whole world of Arda: flat, round like a dish, and ringed by the Outer Sea. In the west, Aman, the land of the gods; in the middle, the Hither Lands, Middle-earth; beyond the East Sea, the Dark Land and the East Land.",
      fr: "Tolkien a dessiné le monde entier d'Arda : plat, rond comme un plat, et entouré par la Mer Extérieure. À l'ouest, Aman, la terre des dieux ; au milieu, les Terres d'Ici, la Terre du Milieu ; au-delà de la Mer de l'Est, la Terre Sombre et la Terre de l'Est.",
    },
    earth: {
      en: "Watch his map slowly turn into ours, the way the fan theory tells it.",
      fr: "Regarde sa carte se changer peu à peu en la nôtre, comme le raconte la théorie des fans.",
    },
    source: { en: "After Tolkien's maps of the world in the Ambarkanta (The Shaping of Middle-earth). Redrawn, not copied.", fr: "D'après les cartes du monde de Tolkien dans l'Ambarkanta (The Shaping of Middle-earth). Redessinées, pas copiées." },
  },
  {
    t: 14,
    when: { en: "The Spring of Arda", fr: "Le Printemps d'Arda" },
    title: { en: "The Two Lamps", fr: "Les Deux Lampes" },
    arda: {
      en: "In the beginning there was no Sun. The Valar set two great Lamps upon the world: Illuin in the north, Ormal in the south. Between them, on the isle of Almaren in a great lake, they lived in peace.",
      fr: "Au commencement, il n'y avait pas de Soleil. Les Valar dressèrent deux immenses Lampes : Illuin au nord, Ormal au sud. Entre elles, sur l'île d'Almaren au milieu d'un grand lac, ils vivaient en paix.",
    },
    earth: {
      en: "On our Earth too, about 250 million years ago, all the lands were joined in one: Pangaea, ringed by a single ocean.",
      fr: "Sur notre Terre aussi, il y a environ 250 millions d'années, toutes les terres n'en formaient qu'une : la Pangée, entourée d'un seul océan.",
    },
  },
  {
    t: 27,
    when: { en: "The fall of the Lamps", fr: "La chute des Lampes" },
    title: { en: "The Lamps fall", fr: "La chute des Lampes" },
    arda: {
      en: "Melkor came out of the dark and threw down the Lamps. Their fire burst over the land and the earth broke. Where Illuin fell, the Inland Sea of Helcar filled the hole; where Ormal fell, the Sea of Ringil.",
      fr: "Melkor surgit des ténèbres et renversa les Lampes. Leur feu se répandit et la terre se brisa. Là où Illuin tomba, la mer intérieure d'Helcar remplit le trou ; là où tomba Ormal, la mer de Ringil.",
    },
    earth: {
      en: "Pangaea began to tear apart. Long cracks opened and the sea filled them: the beginning of the Atlantic.",
      fr: "La Pangée commença à se déchirer. De longues failles s'ouvrirent et la mer les remplit : le début de l'Atlantique.",
    },
  },
  {
    t: 40,
    when: { en: "The Years of the Trees", fr: "Les Années des Arbres" },
    title: { en: "The Sundering Seas", fr: "Les Mers qui séparent" },
    arda: {
      en: "The Valar went into the far West, walled Aman with high mountains and lit it with the Two Trees. Between Aman and Middle-earth lay the wide Great Sea, Belegaer.",
      fr: "Les Valar partirent tout à l'ouest, entourèrent Aman de hautes montagnes et l'éclairèrent avec les Deux Arbres. Entre Aman et la Terre du Milieu s'étendait la Grande Mer, Belegaer.",
    },
    earth: {
      en: "The Americas drifted west, away from Europe and Africa. The ocean between them, the Atlantic, grew wider and wider. It still does: a few centimetres every year.",
      fr: "Les Amériques dérivèrent vers l'ouest, loin de l'Europe et de l'Afrique. L'océan entre elles, l'Atlantique, devint de plus en plus large. Il s'élargit encore : de quelques centimètres chaque année.",
    },
  },
  {
    t: 53,
    when: { en: "The Years of the Trees", fr: "Les Années des Arbres" },
    title: { en: "The Grinding Ice", fr: "La Glace Broyante" },
    arda: {
      en: "Only in the far north did the two shores nearly meet, across the Helcaraxë, the Grinding Ice. Fingolfin led his people over it on foot to reach Middle-earth.",
      fr: "Tout au nord seulement, les deux rivages se touchaient presque, par l'Helcaraxë, la Glace Broyante. Fingolfin et son peuple la traversèrent à pied pour gagner la Terre du Milieu.",
    },
    earth: {
      en: "In the north the Atlantic is narrow and icy: Greenland and Iceland lie between America and Europe.",
      fr: "Au nord, l'Atlantique est étroit et glacé : le Groenland et l'Islande se trouvent entre l'Amérique et l'Europe.",
    },
  },
  {
    t: 65,
    when: { en: "The First Age", fr: "Le Premier Âge" },
    title: { en: "Beleriand", fr: "Le Beleriand" },
    arda: {
      en: "In the First Age, west of the Blue Mountains, lay Beleriand: Doriath of Thingol and Melian, Nargothrond, hidden Gondolin, and in the north Angband, the fortress of Morgoth.",
      fr: "Au Premier Âge, à l'ouest des Montagnes Bleues, s'étendait le Beleriand : Doriath de Thingol et Melian, Nargothrond, Gondolin la cachée, et au nord Angband, la forteresse de Morgoth.",
    },
    earth: {
      en: "Laid on our map, Beleriand lies in the Atlantic west of Ireland. Its eastern edge, Ossiriand at the foot of the Blue Mountains, falls on Ireland.",
      fr: "Posé sur notre carte, le Beleriand se trouve dans l'Atlantique, à l'ouest de l'Irlande. Son bord est, l'Ossiriand au pied des Montagnes Bleues, tombe sur l'Irlande.",
    },
  },
  {
    t: 79,
    when: { en: "The end of the First Age", fr: "La fin du Premier Âge" },
    title: { en: "The War of Wrath", fr: "La Guerre de la Colère" },
    arda: {
      en: "The host of the Valar came over the sea to overthrow Morgoth. The battle was so great that Beleriand was broken, and the sea flowed in over it. Only a little of Ossiriand was left: Lindon.",
      fr: "L'armée des Valar traversa la mer pour abattre Morgoth. La bataille fut si terrible que le Beleriand fut brisé et la mer le recouvrit. Il ne resta qu'un peu de l'Ossiriand : le Lindon.",
    },
    earth: {
      en: "At the end of the last Ice Age the sea rose by more than 100 metres and drowned wide lands around Europe, like Doggerland, which joined Britain to the mainland. Fishermen still bring up mammoth bones from it.",
      fr: "À la fin de la dernière glaciation, la mer monta de plus de 100 mètres et noya de vastes terres autour de l'Europe, comme le Doggerland qui reliait la Grande-Bretagne au continent. Les pêcheurs y remontent encore des os de mammouths.",
    },
  },
  {
    t: 90,
    when: { en: "The Second Age", fr: "Le Deuxième Âge" },
    title: { en: "Númenor", fr: "Númenor" },
    arda: {
      en: "For the Men who had fought Morgoth, the Valar raised an island out of the sea, shaped like a star: Númenor. In its middle stood the holy mountain, the Meneltarma.",
      fr: "Pour les Hommes qui avaient combattu Morgoth, les Valar firent surgir de la mer une île en forme d'étoile : Númenor. En son centre se dressait la montagne sacrée, le Meneltarma.",
    },
    earth: {
      en: "Laid on our map, it rises near the Azores, in the middle of the Atlantic. After it fell it was called Atalantë, \"the Downfallen\": Tolkien chose the name to echo Atlantis.",
      fr: "Posée sur notre carte, elle surgit près des Açores, au milieu de l'Atlantique. Après sa chute, on l'appela Atalantë, « la Déchue » : Tolkien choisit ce nom pour rappeler l'Atlantide.",
    },
  },
  {
    t: 102,
    when: { en: "The Downfall · Second Age 3319", fr: "La Chute · Deuxième Âge 3319" },
    title: { en: "The world made round", fr: "Le monde devient rond" },
    arda: {
      en: "The Númenóreans sailed to make war on the Valar. Then Ilúvatar changed the world: Númenor sank beneath the waves, Aman was taken out of the world, and the flat world was made round.",
      fr: "Les Númenóréens prirent la mer pour faire la guerre aux Valar. Alors Ilúvatar changea le monde : Númenor sombra sous les flots, Aman fut retirée du monde, et le monde plat devint rond.",
    },
    earth: {
      en: "Sailors who went on into the west found only new lands, like the old ones and subject to death. In this theory, those new lands are the Americas, standing where Aman once was.",
      fr: "Les marins qui allaient toujours plus à l'ouest ne trouvèrent que des terres nouvelles, semblables aux anciennes et soumises à la mort. Dans cette théorie, ces terres nouvelles sont les Amériques, là où se trouvait Aman.",
    },
  },
  {
    t: 121,
    when: { en: "The Third Age", fr: "Le Troisième Âge" },
    title: { en: "Middle-earth on Europe", fr: "La Terre du Milieu sur l'Europe" },
    arda: {
      en: "The Third Age: the Shire, Rivendell, Rohan, Gondor and Mordor. The West and Mordor keep their true shapes and sizes from our map of Middle-earth.",
      fr: "Le Troisième Âge : la Comté, Fondcombe, le Rohan, le Gondor et le Mordor. L'Ouest et le Mordor gardent leurs vraies formes et tailles, celles de notre carte de la Terre du Milieu.",
    },
    earth: {
      en: "Tolkien wrote in a letter that Hobbiton is at about the latitude of Oxford: the Shire is England. In this theory Minas Tirith is Rome, and Mordor lies in the Middle East. Between the two the map is stretched, so Ithilien and the Anduin reach as far as Greece.",
      fr: "Tolkien a écrit dans une lettre que Hobbitebourg est à peu près à la latitude d'Oxford : la Comté, c'est l'Angleterre. Dans cette théorie, Minas Tirith est Rome et le Mordor se trouve au Moyen-Orient. Entre les deux, la carte est étirée : l'Ithilien et l'Anduin s'étendent jusqu'à la Grèce.",
    },
    source: { en: "Oxford: The Letters of J.R.R. Tolkien, no. 294. Rome and the Middle East: this theory's choice, not Tolkien's.", fr: "Oxford : Lettres de J.R.R. Tolkien, n° 294. Rome et le Moyen-Orient : le choix de cette théorie, pas de Tolkien." },
  },
  {
    t: 138,
    when: { en: "The Fourth Age, and the long years after", fr: "Le Quatrième Âge, et les longues années d'après" },
    title: { en: "The world we know", fr: "Le monde que nous connaissons" },
    arda: {
      en: "After the Third Age came the Fourth, the Age of Men. The Elves sailed away into the West and the old names were forgotten. Tolkien imagined about 6,000 years between the end of the Third Age and our own time.",
      fr: "Après le Troisième Âge vint le Quatrième, l'Âge des Hommes. Les Elfes partirent vers l'Ouest et les vieux noms furent oubliés. Tolkien imaginait environ 6 000 ans entre la fin du Troisième Âge et notre époque.",
    },
    earth: {
      en: "In those long years the ice came and went and the seas rose and fell. Little by little the coasts took the shapes we know today.",
      fr: "Pendant ces longues années, les glaces vinrent et repartirent, les mers montèrent et baissèrent. Peu à peu, les côtes prirent les formes que nous connaissons aujourd'hui.",
    },
    source: { en: "Letters, no. 211: \"I imagine the gap to be about 6000 years\"", fr: "Lettres, n° 211 : Tolkien imagine « environ 6 000 ans » d'écart" },
  },
  {
    t: 158,
    when: { en: "Our time", fr: "Notre époque" },
    title: { en: "Today", fr: "Aujourd'hui" },
    arda: {
      en: "Of Middle-earth only the stories are left…",
      fr: "De la Terre du Milieu, il ne reste que les histoires…",
    },
    earth: {
      en: "…but if the theory is right, the Shire is in England, Rivendell in Germany, Isengard in the French Alps, Minas Tirith is Rome, Umbar lies by old Carthage, and Mount Doom smokes in Syria. Tap a place to see where it is today.",
      fr: "…mais si la théorie dit vrai, la Comté est en Angleterre, Fondcombe en Allemagne, l'Isengard dans les Alpes françaises, Minas Tirith est Rome, Umbar est près de l'ancienne Carthage, et la Montagne du Destin fume en Syrie. Touche un lieu pour voir où il est aujourd'hui.",
    },
  },
];
const END = 178;

// Every number the picture depends on, at the start of the film.
//  w: Tolkien's map (0) to ours (1); m: flat (0) to round (1); g*: how much of a layer shows;
//  cf: how much the camera follows the warp (its lon, lat are then a place of our Earth, wherever that is now).
const START = {
  cf: 0, w: 0, m: 0, lon: 5, lat: 0, zoom: 0.92, lamps: 0, dark: 0, gArda: 0, gRegion: 0, gEarth: 0, gLamps: 0, lake: 0,
  waters: 0, aman: 0, gHelc: 0, gBel: 0, belSink: 0, gNum: 0, numRise: 0, numSink: 0, newlands: 0, gTA: 0, gCtry: 0, dim: 0,
};

const BEL_W0 = WORLD.beleriandLast / (WORLD.stages - 1), BEL_W1 = (WORLD.beleriandLast + 1) / (WORLD.stages - 1);

// The keys of the film: at time t, these numbers have these values. Between keys every number glides (an eased
// curve through all of its keys, so a camera that passes a key keeps moving).
const KEYS = [
  // Tolkien's map comes up
  [0.5, { gArda: 0, gRegion: 0 }], [3.5, { gArda: 1, gRegion: 1 }], [13, { zoom: 1 }],
  // the Lamps: night falls, and two lights stand in it
  [14, { dark: 0, lamps: 0, gLamps: 0, lake: 0 }], [17.5, { dark: 1, lamps: 1, gLamps: 1, lake: 1 }],
  // the fall: the lights go out, the land breaks, two seas fill the holes; the map starts to flow
  [27.6, { lamps: 1 }], [28.8, { lamps: 0 }], [29.5, { gLamps: 1, lake: 1, waters: 0, dark: 1 }],
  [32, { gLamps: 0, lake: 0, waters: 1 }], [36, { dark: 0.6 }],
  // (slowly: the world is still mostly Tolkien's when it is made round, and only takes our shapes after the Fourth Age)
  // The stages up to WORLD.beleriandLast still have Beleriand: w crosses from that stage to the next during the
  // War of Wrath, so the sea comes in over it then.
  [28, { w: 0 }], [40, { w: 0.06 }], [53, { w: 0.12 }], [65, { w: 0.18 }], [79.5, { w: 0.245 }],
  [80.5, { w: BEL_W0 }], [87.5, { w: BEL_W1 }], [90, { w: BEL_W1 + 0.005 }],
  [102, { w: 0.42 }], [113, { w: 0.47 }], [121, { w: 0.5 }], [138, { w: 0.55 }], [140, { w: 0.56 }], [155, { w: 1 }],
  // Aman's light; the Earth's names come in under Arda's
  [40, { aman: 0, dark: 0.6, gEarth: 0 }], [44, { aman: 1, dark: 0 }], [46, { gEarth: 0 }], [49.5, { gEarth: 1 }],
  [46, { lon: 5, lat: 0, zoom: 1 }], [53, { lon: -5, lat: 4, zoom: 1.08 }],
  // the Grinding Ice (from here the camera looks at places of our Earth, carried by the warp)
  [54, { cf: 0 }], [57, { cf: 1 }],
  [58.5, { lon: -41, lat: 70, zoom: 3.6 }], [56, { gHelc: 0 }], [59.5, { gHelc: 1 }],
  // Beleriand
  [64, { lon: -39, lat: 68, zoom: 3.8 }], [70, { lon: -12, lat: 55, zoom: 9 }], [66, { gHelc: 1, gArda: 1 }], [69, { gHelc: 0 }],
  [67, { gBel: 0, dim: 0 }], [71, { gBel: 1, dim: 0.3 }], [73, { gArda: 0 }],
  // the War of Wrath
  [80, { belSink: 0 }], [87.5, { belSink: 1 }],
  // Númenor rises
  [90, { lon: -12.5, lat: 54.5, zoom: 9 }], [95, { lon: -31.5, lat: 41.6, zoom: 11 }],
  [91, { gBel: 1 }], [93, { gBel: 0 }], [92, { gNum: 0, numRise: 0 }], [93.5, { gNum: 1 }], [97.5, { numRise: 1 }],
  // the Downfall: Númenor goes down, the map becomes ours, and is bent round
  [102.5, { numSink: 0 }], [106, { numSink: 1 }], [105.5, { gNum: 1 }], [107, { gNum: 0 }],
  [105, { lon: -31.5, lat: 41.6, zoom: 11, dim: 0.3 }], [109.5, { lon: -25, lat: 20, zoom: 1, dim: 0 }],
  [109, { m: 0 }], [117, { m: 1 }], [107, { aman: 1 }], [110.5, { aman: 0 }],
  [110, { newlands: 0, gRegion: 1, gEarth: 1 }], [113, { newlands: 1, gRegion: 0, gEarth: 0 }],
  [117, { lon: -18, lat: 22 }], [121, { lon: -6, lat: 28, zoom: 1.05 }],
  // Middle-earth on Europe (on a world still half Tolkien's)
  [127, { lon: 17, lat: 44.5, zoom: 4.6 }], [123, { newlands: 1 }], [125.5, { newlands: 0, gTA: 0, dim: 0 }], [128.5, { gTA: 1, dim: 0.55 }],
  // the Fourth Age and after: Middle-earth fades, the globe turns while the coasts become ours
  [138, { lon: 17, lat: 44.5, zoom: 4.6 }], [139, { gTA: 1, dim: 0.55 }], [143, { gTA: 0, dim: 0 }],
  [144, { lon: 25, lat: 25, zoom: 1.05 }], [151, { lon: -35, lat: 18, zoom: 1 }], [156.5, { lon: -5, lat: 30, zoom: 1.15 }],
  // today
  [163, { lon: 17, lat: 44.5, zoom: 4.6 }], [161, { gCtry: 0, gTA: 0, dim: 0 }], [165, { gCtry: 1, gTA: 0.75, dim: 0.15 }],
  [END, { lon: 18.5, lat: 44, zoom: 4.85 }],
];

/** An eased curve through (t, v) keys: monotone cubic (Fritsch–Carlson), still at its first and last key. */
function curve(pts) {
  const n = pts.length, x = pts.map((p) => p[0]), y = pts.map((p) => p[1]);
  if (n === 1) return () => y[0];
  const d = [], m = new Array(n).fill(0);
  for (let i = 0; i < n - 1; i++) d.push((y[i + 1] - y[i]) / Math.max(1e-6, x[i + 1] - x[i]));
  for (let i = 1; i < n - 1; i++) m[i] = d[i - 1] * d[i] <= 0 ? 0 : (d[i - 1] + d[i]) / 2;
  for (let i = 0; i < n - 1; i++) {
    if (d[i] === 0) { m[i] = 0; m[i + 1] = 0; continue; }
    const a = m[i] / d[i], b = m[i + 1] / d[i], s = a * a + b * b;
    if (s > 9) { const k = 3 / Math.sqrt(s); m[i] = k * a * d[i]; m[i + 1] = k * b * d[i]; }
  }
  return (t) => {
    if (t <= x[0]) return y[0];
    if (t >= x[n - 1]) return y[n - 1];
    let i = 0;
    while (t > x[i + 1]) i++;
    const h = x[i + 1] - x[i], s = (t - x[i]) / h, s2 = s * s, s3 = s2 * s;
    return (2 * s3 - 3 * s2 + 1) * y[i] + (s3 - 2 * s2 + s) * h * m[i] + (-2 * s3 + 3 * s2) * y[i + 1] + (s3 - s2) * h * m[i + 1];
  };
}
const TRACKS = {};
for (const k of Object.keys(START)) {
  const pts = [[0, START[k]]];
  for (const [t, o] of [...KEYS].sort((a, b) => a[0] - b[0])) if (k in o) pts.push([t, o[k]]);
  TRACKS[k] = curve(pts);
}
function stateAt(t) {
  const s = {};
  for (const k in TRACKS) s[k] = TRACKS[k](t);
  return s;
}
const chapterAt = (t) => { let i = 0; while (i + 1 < CHAPTERS.length && t >= CHAPTERS[i + 1].t) i++; return i; };

// --- the warp between Tolkien's map and ours ---------------------------------------------------------------------

const PA = WORLD.pairs.a, PE = WORLD.pairs.e, NP = PA.length;
const P = PA.map((p) => [...p]);
function setStage(w) { stageW = w; for (let i = 0; i < NP; i++) { P[i][0] = lerp(PA[i][0], PE[i][0], w); P[i][1] = lerp(PA[i][1], PE[i][1], w); } }
const wts = new Float64Array(NP);
/** Rigid moving least squares (as in tools/earth_morph.py): where point v goes when src is carried onto dst. */
function mls(v, src, dst) {
  let sw = 0, psx = 0, psy = 0, qsx = 0, qsy = 0;
  for (let i = 0; i < NP; i++) {
    const dx = v[0] - src[i][0], dy = v[1] - src[i][1];
    const w = 1 / Math.max((dx * dx + dy * dy) / 100, 1e-9) ** WORLD.alpha;
    wts[i] = w; sw += w;
    psx += w * src[i][0]; psy += w * src[i][1]; qsx += w * dst[i][0]; qsy += w * dst[i][1];
  }
  psx /= sw; psy /= sw; qsx /= sw; qsy /= sw;
  let a = 0, b = 0;
  for (let i = 0; i < NP; i++) {
    const px = src[i][0] - psx, py = src[i][1] - psy, qx = dst[i][0] - qsx, qy = dst[i][1] - qsy;
    a += wts[i] * (px * qx + py * qy); b += wts[i] * (px * qy - py * qx);
  }
  const n = Math.max(Math.hypot(a, b), 1e-300), c = a / n, s = b / n;
  const vx = v[0] - psx, vy = v[1] - psy;
  return [c * vx - s * vy + qsx, s * vx + c * vy + qsy];
}
const fromArda = (pt) => mls(pt, PA, P);     // a point of Tolkien's map, at this stage
const fromEarth = (pt) => mls(pt, PE, P);    // a point of our Earth, at this stage
// Beleriand, Númenor and Middle-earth are laid on places of our Earth: until the world is ours they ride the warp
// too, so they sit on the land as it is at that stage. (Whole lines are kept, and redone only when w moves on.)
let stageW = 0;
const toStage = (pt) => (stageW >= 0.9999 ? pt : fromEarth(pt));
const ewCache = new WeakMap();
function ew(pts) {
  if (stageW >= 0.9999) return pts;
  const wq = Math.round(stageW * 400), c = ewCache.get(pts);
  if (c && c.wq === wq) return c.out;
  const out = pts.map(fromEarth);
  ewCache.set(pts, { wq, out });
  return out;
}

// --- the land: the morph's stages, and today's map on a canvas -----------------------------------------------------

const small = Math.min(innerWidth, innerHeight) < 700;
const TW = small ? 2048 : 4096, TH = TW / 2;
const landCanvas = document.createElement("canvas");
landCanvas.width = TW; landCanvas.height = TH;
{
  // today's land (red) and its shelf (green), drawn once
  const lc = landCanvas.getContext("2d");
  const sx = TW / 360, sy = TH / 180;
  lc.fillStyle = "#000";
  lc.fillRect(0, 0, TW, TH);
  for (const pass of ["shelf", "land"]) {
    lc.beginPath();
    for (const c of DATA.countries) for (const r of c.rings) {
      const pts = r.c;
      lc.moveTo((pts[0][0] + 180) * sx, (90 - pts[0][1]) * sy);
      for (let i = 1; i < pts.length; i++) lc.lineTo((pts[i][0] + 180) * sx, (90 - pts[i][1]) * sy);
      // (Antarctica's ring runs round the pole: close it along the bottom edge)
      if (c.id === "ATA") { lc.lineTo((pts[pts.length - 1][0] + 180) * sx, TH); lc.lineTo((pts[0][0] + 180) * sx, TH); }
      lc.closePath();
    }
    if (pass === "shelf") { lc.strokeStyle = "#00ff00"; lc.lineWidth = TW / 4096 * 7; lc.lineJoin = "round"; lc.stroke(); }
    else { lc.fillStyle = "#ffff00"; lc.fill(); }
  }
}

// --- the world mesh --------------------------------------------------------------------------------------------------

const canvas = document.getElementById("globe");
const overlay = document.getElementById("overlay");
let oc = overlay.getContext("2d");      // (swapped for the fade canvas while a faded layer is drawn)
const fadeCanvas = document.createElement("canvas"), fc = fadeCanvas.getContext("2d");
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
const DPR = Math.min(devicePixelRatio || 1, 2);
renderer.setPixelRatio(DPR);
const scene = new THREE.Scene();
const camera = new THREE.Camera();

const SQ2 = Math.SQRT2;
function mollTheta(p) {
  if (Math.abs(p) > Math.PI / 2 - 1e-6) return Math.sign(p) * Math.PI / 2;
  let t = p;
  const k = Math.PI * Math.sin(p);
  for (let i = 0; i < 25; i++) {
    const f = 2 * t + Math.sin(2 * t) - k, d = 2 + 2 * Math.cos(2 * t);
    if (d < 1e-12) break;
    const dt = f / d;
    t -= dt;
    if (Math.abs(dt) < 1e-10) break;
  }
  return t;
}
const moll = (l, p) => { const t = mollTheta(p); return [2 * SQ2 / Math.PI * l * Math.cos(t), SQ2 * Math.sin(t)]; };

const NX = small ? 200 : 320, NY = NX / 2;
const geo = new THREE.BufferGeometry();
{
  const ll = new Float32Array((NX + 1) * (NY + 1) * 2), fl = new Float32Array((NX + 1) * (NY + 1) * 2);
  let k = 0;
  for (let j = 0; j <= NY; j++) {
    const p = (j / NY - 0.5) * Math.PI;
    for (let i = 0; i <= NX; i++) {
      const l = (i / NX - 0.5) * 2 * Math.PI;
      const [x, y] = moll(l, p);
      ll[k] = l; ll[k + 1] = p; fl[k] = x; fl[k + 1] = y; k += 2;
    }
  }
  const idx = [];
  for (let j = 0; j < NY; j++) for (let i = 0; i < NX; i++) {
    const a = j * (NX + 1) + i, b = a + 1, c = a + NX + 1, d = c + 1;
    idx.push(a, b, d, a, d, c);
  }
  geo.setAttribute("position", new THREE.BufferAttribute(new Float32Array((NX + 1) * (NY + 1) * 3), 3));
  geo.setAttribute("aLL", new THREE.BufferAttribute(ll, 2));
  geo.setAttribute("aFlat", new THREE.BufferAttribute(fl, 2));
  geo.setIndex(idx);
}

const landTex = new THREE.CanvasTexture(landCanvas);
landTex.wrapS = THREE.RepeatWrapping;
landTex.anisotropy = renderer.capabilities.getMaxAnisotropy();
landTex.colorSpace = THREE.NoColorSpace;

const STAGE_TEX = [morph0, morph1, morph2].map((url) => {
  const t = new THREE.TextureLoader().load(url, () => { stagesLoaded++; });
  t.wrapS = THREE.RepeatWrapping;
  t.colorSpace = THREE.NoColorSpace;
  t.generateMipmaps = false;
  t.minFilter = THREE.LinearFilter; t.magFilter = THREE.LinearFilter;
  return t;
});
let stagesLoaded = 0;
const CHANNEL = [new THREE.Vector3(1, 0, 0), new THREE.Vector3(0, 1, 0), new THREE.Vector3(0, 0, 1)];

const U = {
  uM: { value: 0 }, uLat0: { value: 0 }, uLon0: { value: 0 }, uZoom: { value: 1 }, uFlatFit: { value: 1 }, uGlobeFit: { value: 1 },
  uFlatC: { value: 0 }, uRes: { value: new THREE.Vector2(1, 1) }, uTex: { value: landTex },
  uStageA: { value: STAGE_TEX[0] }, uStageB: { value: STAGE_TEX[0] }, uMaskA: { value: CHANNEL[0] }, uMaskB: { value: CHANNEL[0] },
  uStageF: { value: 0 }, uFinal: { value: 0 }, uRsdf: { value: WORLD.rsdf },
  uLampA: { value: new THREE.Vector3(1, 0, 0) }, uLampB: { value: new THREE.Vector3(-1, 0, 0) }, uLamp: { value: 1 },
  uDark: { value: 1 }, uDim: { value: 0 }, uShift: { value: 0 }, uAman: { value: 0 }, uAmanLon: { value: 0 },
};

const mat = new THREE.ShaderMaterial({
  uniforms: U,
  depthTest: true, depthWrite: true, side: THREE.DoubleSide,
  vertexShader: /* glsl */`
    attribute vec2 aLL;
    attribute vec2 aFlat;
    uniform float uM, uLat0, uZoom, uFlatFit, uGlobeFit, uFlatC, uShift;
    uniform vec2 uRes;
    varying vec2 vLL;
    varying vec3 vN;
    varying vec2 vFlat;
    void main() {
      float l = aLL.x, p = aLL.y;
      vec3 s = vec3(cos(p) * sin(l), sin(p), cos(p) * cos(l));
      float cl = cos(uLat0), sl = sin(uLat0);
      vec3 g = vec3(s.x, s.y * cl - s.z * sl, s.y * sl + s.z * cl);
      vec2 f = vec2(aFlat.x, aFlat.y - uFlatC) * uFlatFit;
      vec3 pos = mix(vec3(f, 0.0), g * uGlobeFit, uM) * uZoom;
      gl_Position = vec4(pos.x / (uRes.x * 0.5), pos.y / (uRes.y * 0.5) + uShift, -pos.z / 1.0e6, 1.0);
      vLL = aLL; vN = g; vFlat = aFlat;
    }`,
  fragmentShader: /* glsl */`
    uniform sampler2D uTex, uStageA, uStageB;
    uniform vec3 uMaskA, uMaskB;
    uniform float uStageF, uFinal, uRsdf;
    uniform float uM, uLon0, uLamp, uDark, uDim, uAman, uAmanLon;
    uniform vec3 uLampA, uLampB;
    varying vec2 vLL;
    varying vec3 vN;
    varying vec2 vFlat;
    const float PI = 3.14159265;
    float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
    float noise(vec2 p) {
      vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
      return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
    }
    void main() {
      float lon = vLL.x + uLon0, lat = vLL.y;
      vec2 uv = vec2(fract(lon / (2.0 * PI) + 0.5), lat / PI + 0.5);
      // the morph: signed distance to the shore (degrees, land below 0), blended between two stages
      float sa = dot(texture2D(uStageA, uv).rgb, uMaskA), sb = dot(texture2D(uStageB, uv).rgb, uMaskB);
      float dist = (mix(sa, sb, uStageF) * 255.0 - 128.0) / 127.0 * uRsdf;
      float aa = max(fwidth(dist) * 0.75, 0.004);
      float landM = 1.0 - smoothstep(-aa, aa, dist);
      float shelfM = 1.0 - smoothstep(0.0, 1.4, dist);
      // today's crisp map takes over at the very end
      vec4 t = texture2D(uTex, uv);
      float land = mix(landM, t.r, uFinal), shelf = mix(shelfM, t.g, uFinal);
      float alat = abs(lat) / PI * 180.0;
      float n = noise(uv * vec2(180.0, 90.0)) * 0.6 + noise(uv * vec2(720.0, 360.0)) * 0.4;
      // the sea: deep, then the shelf
      vec3 deep = mix(vec3(0.07, 0.19, 0.31), vec3(0.10, 0.24, 0.36), n);
      vec3 sea = mix(deep, vec3(0.20, 0.42, 0.52), shelf * 0.85);
      sea = mix(sea, vec3(0.80, 0.87, 0.92), smoothstep(72.0, 80.0, alat) * 0.75);
      // the land, by latitude: forest by the equator, dry belts, green temperate lands, tundra and ice
      vec3 wet = vec3(0.27, 0.45, 0.22), dry = vec3(0.74, 0.62, 0.38), green = vec3(0.45, 0.58, 0.30), tundra = vec3(0.62, 0.62, 0.52), ice = vec3(0.93, 0.95, 0.97);
      float wob = (noise(uv * vec2(24.0, 12.0)) - 0.5) * 12.0;               // (belts that wander, not ruled lines)
      float al = alat + wob;
      vec3 c = mix(wet, dry, smoothstep(8.0, 24.0, al) * (1.0 - smoothstep(28.0, 44.0, al)) * 0.8);
      c = mix(c, green, smoothstep(34.0, 46.0, al));
      c = mix(c, tundra, smoothstep(56.0, 68.0, al));
      c = mix(c, ice, smoothstep(66.0, 78.0, alat + wob * 0.5));
      c *= 0.85 + 0.3 * n;
      // Aman in the light of the Trees: the land west of the Great Sea's middle, short of the far rim and the ice
      float dl = mod(lon - uAmanLon + PI, 2.0 * PI) - PI;
      float aman = uAman * smoothstep(-0.05, -0.3, dl) * smoothstep(-2.95, -2.6, dl) * (1.0 - smoothstep(58.0, 66.0, lat / PI * 180.0));
      c = mix(c, vec3(0.90, 0.83, 0.56), aman * 0.5);
      c *= 1.0 + aman * 0.12;
      c = mix(c, vec3(dot(c, vec3(0.33))) * 0.8, uDim);                 // faded under Middle-earth
      vec3 col = mix(sea, c, land);
      // faint lines of latitude and longitude every 30 degrees, once the world is ours
      vec2 gdeg = vec2(lon, lat) / PI * 180.0 / 30.0;
      vec2 gw = fwidth(gdeg);
      vec2 gl = smoothstep(gw * 1.2, vec2(0.0), abs(fract(gdeg + 0.5) - 0.5));
      col = mix(col, vec3(0.75, 0.82, 0.9), max(gl.x, gl.y) * 0.10 * (1.0 - land * 0.6) * uFinal);
      // light: the sun on the round world; the flat world darkens toward its rim
      vec3 Ld = normalize(vec3(-0.45, 0.5, 0.75));
      float diff = max(dot(normalize(vN), Ld), 0.0);
      float shade = mix(1.0, 0.28 + 0.85 * diff, uM);
      float r = length(vFlat / vec2(2.828, 1.414));
      shade *= mix(1.0 - 0.4 * smoothstep(0.7, 1.0, r), 1.0, uM);
      col *= shade;
      // before the Sun: only the Lamps light the world
      vec3 d = vec3(cos(lat) * cos(lon), cos(lat) * sin(lon), sin(lat));
      float la = exp((dot(d, uLampA) - 1.0) * 5.0), lb = exp((dot(d, uLampB) - 1.0) * 5.0);
      vec3 lampLight = (vec3(1.0, 0.86, 0.6) * la + vec3(1.0, 0.9, 0.7) * lb) * uLamp;
      col *= mix(vec3(1.0), vec3(0.22, 0.25, 0.35) + lampLight * 1.3, uDark);
      gl_FragColor = vec4(col, 1.0);
    }`,
});
mat.extensions = { derivatives: true };
const mesh = new THREE.Mesh(geo, mat);
mesh.frustumCulled = false;
scene.add(mesh);

function setLand(w) {
  const x = clamp(w) * (WORLD.stages - 1), k = Math.min(WORLD.stages - 2, Math.floor(x));
  U.uStageA.value = STAGE_TEX[Math.floor(k / 3)]; U.uMaskA.value = CHANNEL[k % 3];
  U.uStageB.value = STAGE_TEX[Math.floor((k + 1) / 3)]; U.uMaskB.value = CHANNEL[(k + 1) % 3];
  U.uStageF.value = x - k;
  U.uFinal.value = smooth(clamp((w - 0.965) / 0.035));
}

// --- the view ------------------------------------------------------------------------------------------------------

let W = 1, H = 1, flatFit = 1, globeFit = 1;
function resize() {
  W = innerWidth; H = innerHeight;
  renderer.setSize(W, H, false);
  overlay.width = fadeCanvas.width = Math.round(W * DPR); overlay.height = fadeCanvas.height = Math.round(H * DPR);
  fit();
  U.uRes.value.set(W, H);
}
// The world fills the room between the title (top) and the story card (bottom).
let top0 = 56, avail = 1;
function fit() {
  const cardH = document.getElementById("card")?.offsetHeight || 0;
  top0 = small ? 64 : 56;
  avail = Math.max(120, H - cardH - 24 - top0);
  // (on a tall phone the oval may run a little past the sides: the Hither Lands are in its middle)
  flatFit = Math.min(W * (W < H ? 1.3 : 0.96) / (4 * SQ2), avail / (2 * SQ2));
  globeFit = Math.min(W * 0.96, avail) * 0.48;
}
addEventListener("resize", resize);
resize();
new ResizeObserver(fit).observe(document.getElementById("card"));

const user = { lon: 0, lat: 0, zoom: 1 };
let V = null;   // the view this frame: { m, lon0, lat0, cl, sl, zoom, cy, flatC }
function setView(S) {
  const c = S.cf > 0.001 ? toStage([S.lon, S.lat]) : [S.lon, S.lat];
  const lon = lerp(S.lon, c[0], S.cf), lat = lerp(S.lat, c[1], S.cf);
  const lon0 = (lon + user.lon) * D;
  const lat0 = clamp(lat + user.lat, -80, 80) * D;
  const zoom = S.zoom * user.zoom;
  V = { m: S.m, lon0, lat0, cl: Math.cos(lat0), sl: Math.sin(lat0), zoom, cy: top0 + avail / 2, flatC: moll(0, lat0)[1] };
  U.uM.value = S.m; U.uLat0.value = lat0; U.uLon0.value = lon0; U.uZoom.value = zoom;
  U.uFlatFit.value = flatFit; U.uGlobeFit.value = globeFit; U.uFlatC.value = V.flatC;
}

/** Earth lon/lat (degrees) -> screen pixels, with z (> 0 on the near side of the globe) and the view longitude l. */
function proj(lon, lat) {
  const l = wrapPI(lon * D - V.lon0), p = lat * D;
  const cp = Math.cos(p), sx = cp * Math.sin(l), sy = Math.sin(p), sz = cp * Math.cos(l);
  const gx = sx, gy = sy * V.cl - sz * V.sl, gz = sy * V.sl + sz * V.cl;
  const [fx0, fy0] = moll(l, p);
  const fx = fx0 * flatFit, fy = (fy0 - V.flatC) * flatFit;
  const x = lerp(fx, gx * globeFit, V.m) * V.zoom, y = lerp(fy, gy * globeFit, V.m) * V.zoom;
  return { x: W / 2 + x, y: V.cy - y, z: gz, l };
}
const seen = (q) => V.m < 0.5 || q.z > 0.02;
const eproj = (lon, lat) => proj(...toStage([lon, lat]));   // a place of our Earth, where it is at this stage

// --- drawing the overlay -------------------------------------------------------------------------------------------

function polyline(pts, close = false, warp = null) {
  if (warp === "earth") { pts = ew(pts); warp = null; }
  let on = false, last = null;
  for (const pt of pts) {
    const q = proj(...(warp ? warp(pt) : pt));
    const ok = seen(q) && !(last && Math.abs(q.l - last.l) > Math.PI);
    if (ok && on) oc.lineTo(q.x, q.y);
    else if (ok) { oc.moveTo(q.x, q.y); on = true; }
    else on = false;
    last = q;
  }
  if (close && on) oc.closePath();
}

function label(x, y, arda, earth, opts = {}) {
  const k = opts.size ?? 1;
  const ea = opts.earthAlpha ?? 1;
  oc.textAlign = "center";
  oc.textBaseline = "middle";
  if (arda) {
    oc.font = `${opts.big ? 700 : 600} ${Math.round((opts.big ? 19 : 14) * k)}px Cinzel, serif`;
    oc.lineWidth = 4; oc.strokeStyle = "rgba(15,10,5,.75)"; oc.lineJoin = "round";
    const txt = opts.big ? arda.toUpperCase() : arda;
    if (opts.big && oc.letterSpacing !== undefined) oc.letterSpacing = "2px";
    oc.strokeText(txt, x, y);
    oc.fillStyle = opts.color || "#f2cf74";
    oc.fillText(txt, x, y);
    if (oc.letterSpacing !== undefined) oc.letterSpacing = "0px";
  }
  if (earth && ea > 0.01) {
    const keep = oc.globalAlpha;
    oc.globalAlpha = keep * ea;
    oc.font = `italic ${Math.round(14 * k)}px "IM Fell English", Georgia, serif`;
    const ey = arda ? y + (opts.big ? 18 : 15) * k : y;
    oc.lineWidth = 3.5; oc.strokeStyle = "rgba(5,12,20,.8)";
    oc.strokeText(earth, x, ey);
    oc.fillStyle = "#cfe6f5";
    oc.fillText(earth, x, ey);
    oc.globalAlpha = keep;
  }
}

const NM = WORLD.names;
// Names on the map. `a`: a point of Tolkien's map (it rides the warp); `e`: a point of the Earth (so does it).
// `g`: the layer that shows the Arda name; `eg`: the one that shows the Earth's name under it.
const LABELS = [
  { a: NM.aman, g: "gRegion", not: "newlands", eg: "gEarth", arda: { en: "Aman", fr: "Aman" }, earth: { en: "the Americas", fr: "les Amériques" }, big: true },
  { a: NM.belegaer, g: "gRegion", eg: "gEarth", arda: { en: "Belegaer, the Great Sea", fr: "Belegaer, la Grande Mer" }, earth: { en: "the Atlantic", fr: "l'Atlantique" } },
  { a: NM.hither, g: "gRegion", eg: "gEarth", arda: { en: "Middle-earth", fr: "Terre du Milieu" }, earth: { en: "Europe and Asia", fr: "Europe et Asie" }, big: true },
  { a: NM["east-sea"], g: "gRegion", eg: "gEarth", arda: { en: "the East Sea", fr: "la Mer de l'Est" }, earth: { en: "the Indian Ocean", fr: "l'océan Indien" } },
  { a: NM["dark-land"], g: "gRegion", eg: "gEarth", arda: { en: "the Dark Land", fr: "la Terre Sombre" }, earth: { en: "Australia", fr: "Australie" } },
  { a: NM["east-land"], g: "gRegion", eg: "gEarth", arda: { en: "the East Land", fr: "la Terre de l'Est" }, earth: { en: "East Asia", fr: "l'Asie de l'Est" } },
  { a: NM.ekkaia, g: "gRegion", flatOnly: true, eg: "gEarth", arda: { en: "Ekkaia, the Outer Sea", fr: "Ekkaia, la Mer Extérieure" }, earth: { en: "the Pacific", fr: "le Pacifique" } },
  { a: NM.helcar, g: "waters", also: "gRegion", eg: "gEarth", arda: { en: "Helcar, the Inland Sea", fr: "Helcar, la Mer Intérieure" }, earth: { en: "the Caspian Sea", fr: "la mer Caspienne" } },
  { e: [22, 3], g: "gEarth", also: "gRegion", arda: null, earth: { en: "Africa", fr: "Afrique" }, size: 1.1 },
  { e: [17, 35.5], g: "gEarth", also: "gRegion", arda: null, earth: { en: "the Mediterranean", fr: "la Méditerranée" } },
  { a: NM.helcaraxe, g: "gHelc", eg: "gHelc", arda: { en: "Helcaraxë", fr: "Helcaraxë" }, earth: { en: "Greenland", fr: "Groenland" }, big: true },
  { a: NM.helcaraxe, g: "gArda", not: "gHelc", arda: { en: "Helcaraxë", fr: "Helcaraxë" }, earth: null, size: 0.8 },
  { a: NM.araman, g: "gHelc", eg: "gHelc", arda: { en: "Araman", fr: "Araman" }, earth: { en: "the Canadian Arctic", fr: "l'Arctique canadien" } },
  { e: [-18.5, 64.8], g: "gHelc", arda: null, earth: { en: "Iceland", fr: "Islande" } },
  { e: [-28.7, 38.6], g: "gNum", arda: null, earth: { en: "the Azores", fr: "les Açores" } },
  { e: [-100, 42], g: "newlands", arda: { en: "The New Lands", fr: "Les Terres Nouvelles" }, earth: { en: "the Americas", fr: "les Amériques" }, big: true },
  { a: NM.almaren, g: "lake", arda: { en: "Almaren", fr: "Almaren" }, earth: null },
];
// Places on Tolkien's map (dots).
const ARDA_PLACES = [
  { a: NM.taniquetil, name: { en: "Taniquetil", fr: "Taniquetil" } },
  { a: NM["tol-eressea"], name: { en: "Tol Eressëa", fr: "Tol Eressëa" } },
  { a: NM.cuivienen, name: { en: "Cuiviénen", fr: "Cuiviénen" } },
  { a: NM.utumno, name: { en: "Utumno", fr: "Utumno" } },
];
const LAMPS = [{ a: NM.illuin, name: { en: "Illuin", fr: "Illuin" } }, { a: NM.ormal, name: { en: "Ormal", fr: "Ormal" } }];

const A = DATA.arda;
const BEL_C = centroid(A.fa.land), NUM_C = centroid(A.sa.land);
const BEL_TITLE = [-21, 50.2];   // (over the sea off Beleriand's coast: where the sea came in)
function centroid(polys) {
  let sx = 0, sy = 0, n = 0;
  for (const p of polys) for (const [x, y] of p) { sx += x; sy += y; n++; }
  return [sx / n, sy / n];
}

// Middle-earth's names, the ones a child looks for first (they win where two would overlap).
const FIRST = ["the-shire", "rivendell", "mount-doom", "mordor", "minas-tirith", "rohan", "gondor", "moria", "lothlorien",
  "isengard", "edoras", "erebor", "grey-havens", "eriador", "mirkwood", "bree", "pelargir", "umbar", "harad", "rhovanion"];
const rankOf = (p) => { const i = FIRST.indexOf(p.id); return i < 0 ? 99 : i; };
const TA_ORDER = [...A.ta.places].sort((a, b) => rankOf(a) - rankOf(b));

// The Earth places the map is laid by: Oxford for Hobbiton (Tolkien, Letters 294), Rome for Minas Tirith (this theory).
const ANCHORS = [
  { at: [-1.26, 51.75], name: { en: "Oxford", fr: "Oxford" } },
  { at: [12.4964, 41.9028], name: { en: "Rome", fr: "Rome" } },
];

// Europe's countries to name at the end.
const EU_BOX = [-25, 24, 50, 71];   // (Europe, the Mediterranean and the Middle East)
const KNOWN = ["GBR", "FRA", "DEU", "ITA", "POL", "ESP", "IRL", "GRC", "TUN", "TUR", "SYR", "JOR", "ISR", "IRQ", "EGY", "SAU", "UKR"];
const NAMED = DATA.countries.filter((c) => c.label[0] > EU_BOX[0] && c.label[0] < EU_BOX[2] && c.label[1] > EU_BOX[1] && c.label[1] < EU_BOX[3] && c.rank <= 6)
  .sort((a, b) => (KNOWN.includes(b.id) - KNOWN.includes(a.id)) || a.rank - b.rank);
const BORDERS = [];
for (const c of DATA.countries) for (const r of c.rings) {
  if (r.c.some(([x, y]) => x > EU_BOX[0] - 10 && x < EU_BOX[2] + 15 && y > EU_BOX[1] - 8 && y < EU_BOX[3] + 5)) BORDERS.push(r.c);
}

let placeHits = [];
// Names claim their box on the screen; a name that would cover one already drawn is left out.
let boxes = [];
function claim(x, y, w, h) {
  for (const b of boxes) if (x < b[0] + b[2] && b[0] < x + w && y < b[1] + b[3] && b[1] < y + h) return false;
  boxes.push([x, y, w, h]);
  return true;
}

function drawOverlay(S, time, flash) {
  boxes = [];
  oc.setTransform(DPR, 0, 0, DPR, 0, 0);
  oc.clearRect(0, 0, W, H);
  placeHits = [];
  const k = clamp(Math.sqrt(S.zoom * user.zoom) / 1.4, 1, 1.35) * (small ? 0.85 : 1.1);

  // the glow of air round the round world
  if (S.m > 0.02) {
    const R = globeFit * V.zoom;
    const g = oc.createRadialGradient(W / 2, V.cy, R * 0.98, W / 2, V.cy, R * 1.12);
    g.addColorStop(0, `rgba(120,180,255,${0.35 * S.m})`);
    g.addColorStop(1, "rgba(120,180,255,0)");
    oc.fillStyle = g;
    oc.beginPath(); oc.arc(W / 2, V.cy, R * 1.12, 0, 2 * Math.PI); oc.fill();
  }

  // Tolkien's map: the shore of the Outer Sea, the inland waters, the ranges
  const ga = S.gArda * (1 - S.m);
  if (ga > 0.01) {
    oc.save();
    oc.globalAlpha = ga * 0.45;
    oc.strokeStyle = "#e8d6a8"; oc.lineWidth = 1; oc.setLineDash([2, 5]);
    oc.beginPath(); polyline(WORLD.rim, false, fromArda); oc.stroke();
    oc.setLineDash([]);
    oc.restore();
  }
  const lakeA = S.lake * (1 - S.m), seaA = S.waters * (1 - smooth(clamp((S.w - 0.3) / 0.3)));
  for (const [key, a] of [["almaren-lake", lakeA], ["helcar", seaA], ["ringil", seaA]]) {
    if (a < 0.01) continue;
    oc.save();
    oc.globalAlpha = a;
    oc.fillStyle = "rgb(38,78,102)"; oc.strokeStyle = "rgba(160,205,225,.55)"; oc.lineWidth = 1;
    oc.beginPath(); for (const p of WORLD.waters[key]) polyline(p, true, fromArda); oc.fill(); oc.stroke();
    oc.restore();
  }
  const ra = S.gArda * (1 - smooth(clamp((S.w - 0.25) / 0.35)));
  if (ra > 0.01) ranges(Object.values(WORLD.ranges), ra, fromArda);

  // today's shores, crisp where the story comes close (the texture alone is soft there)
  const close = clamp((V.zoom - 1.6) / 1.2) * U.uFinal.value;
  if (close > 0.01) {
    oc.save();
    oc.globalAlpha = close * (1 - S.gTA * 0.4);
    oc.strokeStyle = "rgba(14,36,50,.8)"; oc.lineWidth = 1.2; oc.lineJoin = "round";
    oc.beginPath(); for (const l of DATA.coast) polyline(l); oc.stroke();
    oc.restore();
  }

  // Beleriand: land where our sea is, and then the sea over it
  if (S.gBel > 0.01) {
    const a = S.gBel * (1 - S.belSink);
    faded(() => {
      // the lands east of the Blue Mountains stay; Beleriand goes under
      oc.globalAlpha = S.gBel * 0.5;
      oc.fillStyle = "#7d9659";
      oc.beginPath(); for (const p of A.fa.rest) polyline(p, true, "earth"); oc.fill();
      oc.globalAlpha = S.gBel;
      oc.strokeStyle = "#e8c66a"; oc.lineWidth = 1.4;
      oc.beginPath(); for (const l of A.fa.restCoast) polyline(l, false, "earth"); oc.stroke();
      oc.globalAlpha = a;
      oc.fillStyle = S.belSink > 0 ? `rgb(${Math.round(lerp(125, 60, S.belSink))},${Math.round(lerp(150, 110, S.belSink))},${Math.round(lerp(89, 130, S.belSink))})` : "#7d9659";
      oc.beginPath(); for (const p of A.fa.land) polyline(p, true, "earth"); oc.fill();
      oc.beginPath(); for (const l of A.fa.coast) polyline(l, false, "earth"); oc.stroke();
      ranges(A.fa.ranges, 1, "earth");
      oc.globalAlpha = S.gBel;
      ranges(A.fa.blue, 1, "earth");
    }, [[-12, 57.5, -12, 61], [-2, 55, 3, 55], [-6, 49.5, -6, 46.5]]);
    if (S.belSink > 0.01 && S.belSink < 0.99) waves(BEL_C, S.belSink, time, 9);
    const q = eproj(...BEL_TITLE);
    if (seen(q)) {
      oc.globalAlpha = S.gBel;
      label(q.x, q.y, "Beleriand", FR ? "sous l'Atlantique aujourd'hui" : "under the Atlantic today", { big: true, size: k * 1.2 });
      oc.globalAlpha = 1;
      claim(q.x - 110 * k, q.y - 14 * k, 220 * k, 46 * k);
    }
    for (const p of [...A.fa.places].sort((a, b) => (a.kind === "big") - (b.kind === "big"))) place(p, a * S.gBel, k);
  }

  // Númenor rises, and goes down
  if (S.gNum > 0.01) {
    const a = S.gNum * (1 - S.numSink);
    const q0 = eproj(...NUM_C);
    const sc = lerp(0.15, 1, S.numRise) * lerp(1, 0.6, S.numSink);
    oc.save();
    oc.globalAlpha = a * clamp(S.numRise * 2);
    oc.translate(q0.x, q0.y); oc.scale(sc, sc); oc.translate(-q0.x, -q0.y);
    oc.fillStyle = "#8aa361";
    oc.beginPath(); for (const p of A.sa.land) polyline(p, true, "earth"); oc.fill();
    oc.strokeStyle = "#e8c66a"; oc.lineWidth = 1.4 / sc;
    oc.beginPath(); for (const l of A.sa.coast || []) polyline(l, false, "earth"); oc.stroke();
    ranges(A.sa.ranges, 1, "earth");
    oc.restore();
    if (S.numSink > 0.01 && S.numSink < 0.99) waves(NUM_C, S.numSink, time, 6);
    const ap = a * clamp(S.numRise * 2 - 1);
    for (const p of A.sa.places) if (p.kind !== "big") place(p, ap, k * 0.9);
    if (seen(q0)) { oc.globalAlpha = a; label(q0.x, q0.y - 62 * k * sc, "Númenor", "Atalantë", { big: true, size: k }); oc.globalAlpha = 1; }
  }

  // Middle-earth on Europe
  if (S.gTA > 0.01) {
    oc.save();
    oc.globalAlpha = S.gTA;
    // (a tint that fades out well before the edge of our built map, which is no coast)
    const ctr = eproj(17, 44), edge = eproj(17, 27);
    const R = Math.hypot(edge.x - ctr.x, edge.y - ctr.y);
    const g = oc.createRadialGradient(ctr.x, ctr.y, R * 0.3, ctr.x, ctr.y, R * 1.05);
    g.addColorStop(0, "rgba(232,198,106,.16)"); g.addColorStop(1, "rgba(232,198,106,0)");
    oc.fillStyle = g;
    oc.beginPath(); for (const p of A.ta.land) polyline(p, true, "earth"); oc.fill();
    oc.strokeStyle = "rgba(118,170,214,.85)"; oc.lineWidth = 1.1;
    oc.beginPath(); for (const l of A.ta.rivers) polyline(l, false, "earth"); oc.stroke();
    ranges(A.ta.ranges, 1, "earth");
    oc.strokeStyle = "#f0c864"; oc.lineWidth = 1.6;
    oc.beginPath(); for (const l of A.ta.coast) polyline(l, false, "earth"); oc.stroke();
    oc.restore();
  }

  // today's countries
  if (S.gCtry > 0.01) {
    oc.save();
    oc.globalAlpha = S.gCtry * 0.55;
    oc.strokeStyle = "#dfeefa"; oc.lineWidth = 0.8;
    oc.beginPath(); for (const r of BORDERS) polyline(r, true, "earth"); oc.stroke();
    oc.restore();
  }

  // Middle-earth's names over everything
  if (S.gTA > 0.01) {
    for (const p of TA_ORDER) place(p, S.gTA, k);
    // today's countries' names, where Middle-earth's leave room
    if (S.gCtry > 0.01) {
      oc.save();
      oc.globalAlpha = S.gCtry * 0.9;
      for (const cn of NAMED) {
        const q = eproj(...cn.label);
        if (!seen(q)) continue;
        const fs = Math.round((cn.rank <= 3 ? 16 : 13) * k);
        oc.font = `italic ${fs}px "IM Fell English", Georgia, serif`;
        const w = oc.measureText(L(cn)).width;
        const dy = [0, fs * 1.2, -fs * 1.2, fs * 2.4].find((d) => claim(q.x - w / 2, q.y + d - fs / 2, w, fs));
        if (dy === undefined) continue;
        oc.textAlign = "center"; oc.textBaseline = "middle";
        oc.lineWidth = 3; oc.strokeStyle = "rgba(5,12,20,.7)"; oc.strokeText(L(cn), q.x, q.y + dy);
        oc.fillStyle = "#bfe0f7"; oc.fillText(L(cn), q.x, q.y + dy);
      }
      oc.restore();
    }
    // the anchors: Oxford and Rome
    const a = S.gTA * (1 - S.gCtry * 0.6);
    oc.save();
    oc.globalAlpha = a;
    for (const an of ANCHORS) {
      const q = eproj(...an.at);
      if (!seen(q)) continue;
      oc.fillStyle = "#cfe6f5";
      oc.beginPath(); oc.arc(q.x, q.y, 3.2, 0, 2 * Math.PI); oc.fill();
      oc.textAlign = "left";
      oc.font = `italic ${Math.round(14 * k)}px "IM Fell English", Georgia, serif`;
      oc.lineWidth = 3; oc.strokeStyle = "rgba(5,12,20,.8)";
      oc.strokeText(L(an.name), q.x + 6, q.y + 12 * k);
      oc.fillStyle = "#cfe6f5"; oc.fillText(L(an.name), q.x + 6, q.y + 12 * k);
    }
    oc.restore();
  }

  // the Lamps, their glow and their fall
  for (const lp of LAMPS) {
    const q = proj(...fromArda(lp.a));
    if (!seen(q)) continue;
    if (S.lamps > 0.01) lampGlow(q, S, time);
    if (S.gLamps > 0.01) { oc.globalAlpha = S.gLamps; label(q.x, q.y + 30 * k, L(lp.name), null, { size: k }); oc.globalAlpha = 1; }
    if (flash > 0) {
      const r = 40 + 400 * (1 - flash);
      const g = oc.createRadialGradient(q.x, q.y, 0, q.x, q.y, r);
      g.addColorStop(0, `rgba(255,240,200,${0.9 * flash})`); g.addColorStop(0.4, `rgba(255,170,80,${0.5 * flash})`); g.addColorStop(1, "rgba(255,120,40,0)");
      oc.globalCompositeOperation = "lighter";
      oc.fillStyle = g; oc.beginPath(); oc.arc(q.x, q.y, r, 0, 2 * Math.PI); oc.fill();
      oc.globalCompositeOperation = "source-over";
    }
  }

  // Tolkien's places, then the names of the lands and seas
  const pa = S.gArda * (1 - smooth(clamp((S.w - 0.3) / 0.3)));
  if (pa > 0.01) for (const p of ARDA_PLACES) place({ at: fromArda(p.a), arda: true, name: p.name.en, fr: p.name.fr }, pa, k * 0.9);
  for (const lb of LABELS) {
    let a = S[lb.g] ?? 0;
    if (lb.also) a *= S[lb.also] ?? 0;
    if (lb.not) a *= 1 - (S[lb.not] ?? 0);
    if (lb.flatOnly) a *= 1 - S.m;
    if (a < 0.01) continue;
    const q = proj(...(lb.a ? fromArda(lb.a) : fromEarth(lb.e)));
    if (!seen(q)) continue;
    oc.globalAlpha = a;
    label(q.x, q.y, L(lb.arda), L(lb.earth), { big: lb.big, size: (lb.size || 1) * k, earthAlpha: lb.eg ? S[lb.eg] ?? 0 : 1 });
    oc.globalAlpha = 1;
  }
}

/** Draws a layer through `draw` (on the fade canvas), fades it out along each [lon0, lat0, lon1, lat1] (opaque at
 * the first point, gone at the second), and lays it on the overlay: lands whose far edges are only our map's edge. */
function faded(draw, fades) {
  fc.setTransform(DPR, 0, 0, DPR, 0, 0);
  fc.globalCompositeOperation = "source-over";
  fc.globalAlpha = 1;
  fc.clearRect(0, 0, W, H);
  const keep = oc;
  oc = fc;
  try { fc.save(); draw(); fc.restore(); } finally { oc = keep; }
  fc.globalCompositeOperation = "destination-in";
  for (const [lo0, la0, lo1, la1] of fades) {
    const a = eproj(lo0, la0), b = eproj(lo1, la1);
    const g = fc.createLinearGradient(a.x, a.y, b.x, b.y);
    g.addColorStop(0, "#fff"); g.addColorStop(1, "rgba(255,255,255,0)");
    fc.fillStyle = g;
    fc.fillRect(0, 0, W, H);
  }
  fc.globalCompositeOperation = "source-over";
  oc.save();
  oc.setTransform(1, 0, 0, 1, 0, 0);
  oc.drawImage(fadeCanvas, 0, 0);
  oc.restore();
}

function lampGlow(q, S, time) {
  const flick = 1 + 0.06 * Math.sin(time * 7.3 + q.x) + 0.04 * Math.sin(time * 13.1);
  const r = 60 * flick * Math.sqrt(V.zoom);
  oc.globalCompositeOperation = "lighter";
  const g = oc.createRadialGradient(q.x, q.y, 0, q.x, q.y, r);
  g.addColorStop(0, `rgba(255,250,230,${S.lamps})`);
  g.addColorStop(0.15, `rgba(255,220,150,${0.8 * S.lamps})`);
  g.addColorStop(1, "rgba(255,180,80,0)");
  oc.fillStyle = g;
  oc.beginPath(); oc.arc(q.x, q.y, r, 0, 2 * Math.PI); oc.fill();
  oc.globalCompositeOperation = "source-over";
}

function ranges(lines, a, warp = null) {
  oc.save();
  oc.globalAlpha *= a;
  oc.lineCap = "round"; oc.lineJoin = "round";
  oc.strokeStyle = "rgba(60,40,25,.75)"; oc.lineWidth = 4.5;
  oc.beginPath(); for (const l of lines) polyline(l, false, warp); oc.stroke();
  oc.strokeStyle = "rgba(225,210,180,.9)"; oc.lineWidth = 1.8;
  oc.beginPath(); for (const l of lines) polyline(l, false, warp); oc.stroke();
  oc.restore();
}

function waves(at, t, time, n) {
  const q = eproj(...at);
  if (!seen(q)) return;
  oc.save();
  oc.strokeStyle = "#cfe6f5";
  for (let i = 0; i < n; i++) {
    const ph = (t * 3 + i / n) % 1;
    oc.globalAlpha = (1 - ph) * 0.5 * Math.sin(Math.PI * t);
    oc.lineWidth = 1.5;
    oc.beginPath(); oc.arc(q.x, q.y, (20 + ph * 160) * Math.sqrt(V.zoom), 0, 2 * Math.PI); oc.stroke();
  }
  oc.restore();
}

function place(p, a, k) {
  if (a < 0.02) return;
  const q = p.arda ? proj(...p.at) : eproj(...p.at);
  if (!seen(q)) return;
  const name = FR ? p.fr : p.name;
  oc.save();
  oc.globalAlpha = a;
  if (p.kind === "big") {
    oc.font = `700 ${Math.round(19 * k * 0.72)}px Cinzel, serif`;
    const w = oc.measureText(name.toUpperCase()).width + name.length * 2, h = 19 * k * 0.72;
    for (const dy of [0, h * 1.1, -h * 1.1]) {
      if (!claim(q.x - w / 2, q.y + dy - h / 2, w, h)) continue;
      label(q.x, q.y + dy, name, null, { big: true, size: k * 0.72, color: "rgba(242,207,116,.8)" });
      break;
    }
  } else if (p.kind === "water") {
    oc.font = `italic ${Math.round(14 * k)}px "IM Fell English", Georgia, serif`;
    const w = oc.measureText(name).width;
    claim(q.x - w / 2, q.y - 7 * k, w, 14 * k);
    oc.textAlign = "center"; oc.textBaseline = "middle";
    oc.lineWidth = 3; oc.strokeStyle = "rgba(5,12,20,.8)"; oc.strokeText(name, q.x, q.y);
    oc.fillStyle = "#9fd0f0"; oc.fillText(name, q.x, q.y);
  } else {
    oc.fillStyle = "#3b2a1a";
    oc.beginPath(); oc.arc(q.x, q.y, 4.2, 0, 2 * Math.PI); oc.fill();
    oc.fillStyle = "#f2cf74";
    oc.beginPath(); oc.arc(q.x, q.y, 2.8, 0, 2 * Math.PI); oc.fill();
    oc.font = `600 ${Math.round(13 * k)}px Cinzel, serif`;
    const w = oc.measureText(name).width, h = 14 * k;
    // right of the dot, left, above, below; else no name
    const spots = [[q.x + 7, q.y, "left", q.x + 6], [q.x - 7, q.y, "right", q.x - 8 - w],
      [q.x, q.y - h, "center", q.x - w / 2], [q.x, q.y + h, "center", q.x - w / 2]];
    const sp = spots.find(([, y, , bx]) => claim(bx, y - h / 2, w + 2, h));
    oc.textBaseline = "middle";
    oc.lineWidth = 3.5; oc.strokeStyle = "rgba(15,10,5,.8)"; oc.lineJoin = "round";
    if (sp) {
      oc.textAlign = sp[2];
      oc.strokeText(name, sp[0], sp[1] - 1);
      oc.fillStyle = "#f6dc94"; oc.fillText(name, sp[0], sp[1] - 1);
    }
    if (p.today || p.tolkien || p.theory) placeHits.push({ x: q.x, y: q.y, p });
  }
  oc.restore();
}

// --- the timeline and the controls ---------------------------------------------------------------------------------

let T = 0, cur = -1, playing = true, voice = false, waitingVoice = false;
const $ = (id) => document.getElementById(id);
const bar = $("bar"), fill = $("fill");
for (const ch of CHAPTERS) {
  if (!ch.t) continue;
  const tick = document.createElement("span");
  tick.className = "tick";
  tick.style.left = `${ch.t / END * 100}%`;
  bar.appendChild(tick);
}

function showCard() {
  const sc = CHAPTERS[cur];
  $("when").textContent = L(sc.when);
  $("scene-title").textContent = L(sc.title);
  $("text-arda").textContent = L(sc.arda);
  $("text-earth").textContent = L(sc.earth);
  $("source").textContent = L(sc.source);
  if (voice) {
    waitingVoice = true;
    speak(`${L(sc.title)}. ${L(sc.arda)} ${L(sc.earth)}`, () => { waitingVoice = false; });
  }
}

function seek(t) {
  T = clamp(t, 0, END);
  user.lon = 0; user.lat = 0; user.zoom = 1;
  $("pop").hidden = true;
  if (voice) { stopSpeaking(); waitingVoice = false; }
  cur = -1;   // (the card is redrawn on the next frame)
}

function setPlaying(p) {
  playing = p;
  $("play").textContent = p ? "❚❚" : "▶";
  $("play").setAttribute("aria-label", p ? "Pause" : (FR ? "Lecture" : "Play"));
}

$("prev").addEventListener("click", () => { const i = chapterAt(T); seek(CHAPTERS[T - CHAPTERS[i].t > 2 || !i ? i : i - 1].t); });
$("next").addEventListener("click", () => seek(CHAPTERS[Math.min(CHAPTERS.length - 1, chapterAt(T) + 1)].t));
$("play").addEventListener("click", () => {
  if (!playing && T >= END) seek(0);
  setPlaying(!playing);
});
// the bar: tap or drag along it to move through the film
{
  let down = false;
  const at = (e) => { const r = bar.getBoundingClientRect(); seek(clamp((e.clientX - r.left) / r.width) * END); };
  bar.addEventListener("pointerdown", (e) => { down = true; bar.setPointerCapture(e.pointerId); at(e); });
  bar.addEventListener("pointermove", (e) => { if (down) at(e); });
  bar.addEventListener("pointerup", () => { down = false; });
  bar.addEventListener("pointercancel", () => { down = false; });
}
if (!canSpeak) $("voice").hidden = true;
$("voice").addEventListener("click", () => {
  voice = !voice;
  $("voice").setAttribute("aria-pressed", String(voice));
  if (voice) showCard(); else { stopSpeaking(); waitingVoice = false; }
});
addEventListener("keydown", (e) => {
  if (e.key === "ArrowRight") $("next").click();
  else if (e.key === "ArrowLeft") $("prev").click();
  else if (e.key === " ") { e.preventDefault(); $("play").click(); }
});
for (const b of document.querySelectorAll(".lang-switch button")) {
  b.setAttribute("aria-pressed", String((b.dataset.lang === "fr") === FR));
  b.addEventListener("click", () => setLang(b.dataset.lang));
}

// The page's own words in French.
if (FR) {
  document.documentElement.lang = "fr";
  document.title = "Ardacarta · Arda et notre Terre";
  $("title").textContent = "Arda et notre Terre";
  $("tag-earth").textContent = "Terre";
  $("theory").textContent = "Une théorie de fans, pas la carte de Tolkien";
  $("prev").setAttribute("aria-label", "Chapitre précédent");
  $("next").setAttribute("aria-label", "Chapitre suivant");
  $("bar").setAttribute("aria-label", "Avancer dans le film");
  $("voice").title = "Lire à voix haute";
}

// Drag to look round, wheel or pinch to zoom; a tap on a place says where it is today.
{
  const pts = new Map();
  let dragged = 0, pinch0 = 0, zoom0 = 1;
  canvas.addEventListener("pointerdown", (e) => {
    canvas.setPointerCapture(e.pointerId);
    pts.set(e.pointerId, [e.clientX, e.clientY]);
    dragged = 0;
    if (pts.size === 2) { const [a, b] = [...pts.values()]; pinch0 = Math.hypot(a[0] - b[0], a[1] - b[1]); zoom0 = user.zoom; }
  });
  canvas.addEventListener("pointermove", (e) => {
    const old = pts.get(e.pointerId);
    if (!old) return;
    pts.set(e.pointerId, [e.clientX, e.clientY]);
    if (pts.size === 2) {
      const [a, b] = [...pts.values()];
      user.zoom = clamp(zoom0 * Math.hypot(a[0] - b[0], a[1] - b[1]) / Math.max(1, pinch0), 0.5, 6);
      return;
    }
    const dx = e.clientX - old[0], dy = e.clientY - old[1];
    dragged += Math.abs(dx) + Math.abs(dy);
    const s = (V.m > 0.5 ? globeFit : flatFit * 1.4) * V.zoom;
    user.lon -= dx / s / D;
    user.lat += dy / s / D;
  });
  const up = (e) => {
    pts.delete(e.pointerId);
    if (dragged < 6 && e.type === "pointerup") tap(e.clientX, e.clientY);
  };
  canvas.addEventListener("pointerup", up);
  canvas.addEventListener("pointercancel", up);
  canvas.addEventListener("wheel", (e) => { e.preventDefault(); user.zoom = clamp(user.zoom * Math.exp(-e.deltaY * 0.0015), 0.5, 6); }, { passive: false });
}

function tap(x, y) {
  const pop = $("pop");
  let best = null, bd = 28;
  for (const h of placeHits) { const d = Math.hypot(h.x - x, h.y - y); if (d < bd) { bd = d; best = h; } }
  if (!best) { pop.hidden = true; return; }
  const p = best.p, name = FR ? p.fr : p.name;
  const today = p.today ? (p.today.sea
    ? (FR ? `Aujourd'hui : en mer, au large de ${p.today.fr}` : `Today: at sea, off ${p.today.en}`)
    : (FR ? `Aujourd'hui : ${p.today.fr}` : `Today: ${p.today.en}`)) : "";
  pop.innerHTML = "";
  const b = document.createElement("b"); b.textContent = name; pop.appendChild(b);
  if (today) pop.appendChild(document.createTextNode(today));
  if (p.tolkien) { const i = document.createElement("i"); i.textContent = (FR ? "Tolkien : " : "Tolkien: ") + L(p.tolkien); pop.appendChild(i); }
  if (p.theory) { const i = document.createElement("i"); i.textContent = L(p.theory); pop.appendChild(i); }
  pop.hidden = false;
  pop.style.left = `${Math.min(x + 12, innerWidth - 290)}px`;
  pop.style.top = `${Math.max(8, y - 70)}px`;
  if (voice) speak(`${name}. ${today}`);
}

// --- the loop ------------------------------------------------------------------------------------------------------

let lastT = performance.now();
const clock0 = lastT;
function frame(now) {
  const dt = Math.min(0.1, (now - lastT) / 1000);
  lastT = now;
  if (playing && stagesLoaded === STAGE_TEX.length) {
    const next = T + dt;
    // (read aloud, the film waits at a chapter's end for the voice to finish)
    const i = chapterAt(T);
    const edge = i + 1 < CHAPTERS.length ? CHAPTERS[i + 1].t : Infinity;
    if (!(waitingVoice && next >= edge)) T = Math.min(END, next);
    if (T >= END) setPlaying(false);
  }
  const ci = chapterAt(T);
  if (ci !== cur) { cur = ci; showCard(); }
  fill.style.width = `${T / END * 100}%`;

  const S = stateAt(T);
  // the Lamps' fall flashes once
  const flash = clamp(1 - Math.abs(T - 28.6) / 1.2) * (T < 28.6 ? clamp((T - 27.4) / 1.2) : 1);

  setStage(S.w);
  setLand(S.w);
  setView(S);
  const [la, lb] = LAMPS.map((lp) => fromArda(lp.a));
  U.uLampA.value.set(Math.cos(la[1] * D) * Math.cos(la[0] * D), Math.cos(la[1] * D) * Math.sin(la[0] * D), Math.sin(la[1] * D));
  U.uLampB.value.set(Math.cos(lb[1] * D) * Math.cos(lb[0] * D), Math.cos(lb[1] * D) * Math.sin(lb[0] * D), Math.sin(lb[1] * D));
  U.uLamp.value = S.lamps;
  U.uDark.value = S.dark;
  U.uDim.value = S.dim;
  U.uAman.value = S.aman;
  U.uAmanLon.value = fromArda(NM.belegaer)[0] * D;
  // (the overlay centres the world above the card: the mesh moves up with it)
  U.uShift.value = (H / 2 - V.cy) / (H / 2);
  renderer.render(scene, camera);
  drawOverlay(S, (now - clock0) / 1000, flash);
  requestAnimationFrame(frame);
}
// ?scene=N opens at that chapter; ?t=S holds the film at S seconds (for checking a moment by eye)
{
  const qs = new URLSearchParams(location.search);
  if (qs.has("scene")) T = CHAPTERS[clamp(+qs.get("scene") || 0, 0, CHAPTERS.length - 1)].t;
  if (qs.has("t")) { T = clamp(+qs.get("t") || 0, 0, END); setPlaying(false); }
}
requestAnimationFrame(frame);
