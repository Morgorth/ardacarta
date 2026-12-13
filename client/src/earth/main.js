// Arda and our Earth (earth.html): the fan theory that Arda is our own world long ago, told as one film in 3D.
//
// It opens on the whole of Arda as Tolkien arranged it in the Ambarkanta: a flat, round world in the Outer Sea, inside
// the Walls of the World. Its north-west is our atlas's own painted map at its true size (Aman, the Helcaraxë,
// Beleriand, Númenor, Middle-earth: Hobbiton lies on Oxford, as Tolkien wrote); the rest of his world (the Hither Lands
// to the East Sea, the Dark Land, the East Land) is drawn after his map. As the story runs, from the Two Lamps to the
// Downfall of Númenor, the lands drift toward our continents' places; when the world is made round the disc curls into
// a globe; and only after the Fourth Age do the shapes become ours. Middle-earth then lies on Europe.
//
// world.js draws the world (one mesh, one warp, the land of each map blended by its distance to the shore); this file
// is the film: its chapters and its timeline (every number a track of keys, eased without a stop), the light of each
// age (the Lamps, the Trees, the Sun), the Walls of the World and the stars, the names, and the controls.
import "@fontsource/cinzel/600.css";
import "@fontsource/cinzel/700.css";
import "@fontsource/im-fell-english/400.css";
import "@fontsource/im-fell-english/400-italic.css";
import "./earth.css";
import * as THREE from "three/webgpu";
import { Fn, uniform, vec3, vec4, float, mix, smoothstep, pow, normalize, dot, positionWorld, cameraPosition, normalWorld,
  attribute, time, sin, fract, uv, abs, mx_noise_float, clamp } from "three/tsl";
import DATA from "./earth-data.json";
import WORLD from "./earth-world.json";
import { FR, setLang } from "../i18n.js";
import { speak, stopSpeaking, canSpeak } from "../speech.js";
import { quality, isPhone } from "../atlas/quality.js";
import { buildPost, postUniforms } from "../atlas/post.js";
import { D, makeFrames, makeWarp, surface, buildWorld } from "./world.js";
import { sharedLoader } from "../atlas/gltf-shared.js";

const L = (o) => (o ? (FR ? o.fr : o.en) : "");
const clamp01 = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const lerp = (a, b, t) => a + (b - a) * t;
const smooth = (t) => t * t * (3 - 2 * t);
const params = new URLSearchParams(location.search);
const LIGHT = quality.tier === "low";

// --- the story -----------------------------------------------------------------------------------------------------

const CHAPTERS = [
  {
    t: 0,
    when: { en: "Before the Sun and the Moon", fr: "Avant le Soleil et la Lune" },
    title: { en: "The flat world", fr: "Le monde plat" },
    arda: {
      en: "At first the world of Arda was flat, like a great dish ringed by the Outer Sea. There was only one land, in the middle: no Aman in the West yet, and no lands beyond the sea in the East.",
      fr: "Au tout début, le monde d'Arda était plat, comme un grand plat entouré par la Mer Extérieure. Il n'y avait qu'une seule terre, au milieu : pas encore d'Aman à l'ouest, ni de terres au-delà de la mer à l'est.",
    },
    earth: {
      en: "The north-west of that land is the map of our atlas, at its true size. Watch Tolkien's world slowly turn into ours, the way the fan theory tells it.",
      fr: "Le nord-ouest de cette terre, c'est la carte de notre atlas, à sa vraie taille. Regarde le monde de Tolkien se changer peu à peu en le nôtre, comme le raconte la théorie des fans.",
    },
    source: { en: "After Tolkien's maps of the world in the Ambarkanta (The Shaping of Middle-earth). Redrawn, not copied.", fr: "D'après les cartes du monde de Tolkien dans l'Ambarkanta (The Shaping of Middle-earth). Redessinées, pas copiées." },
  },
  {
    t: 16,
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
    t: 29,
    when: { en: "The fall of the Lamps", fr: "La chute des Lampes" },
    title: { en: "The Lamps fall", fr: "La chute des Lampes" },
    arda: {
      en: "Melkor came out of the dark and threw down the Lamps. Their fire burst over the land and the earth broke. Where Illuin fell, the Inland Sea of Helcar filled the hole; where Ormal fell, the Sea of Ringil. In the West a great piece of the land tore away and drifted off: it would be Aman. In the East, the Dark Land and the East Land drifted away too.",
      fr: "Melkor surgit des ténèbres et renversa les Lampes. Leur feu se répandit et la terre se brisa. Là où Illuin tomba, la mer intérieure d'Helcar remplit le trou ; là où tomba Ormal, la mer de Ringil. À l'ouest, un grand morceau de la terre s'arracha et partit à la dérive : ce serait Aman. À l'est, la Terre Sombre et la Terre de l'Est s'éloignèrent aussi.",
    },
    earth: {
      en: "Pangaea began to tear apart. Long cracks opened and the sea filled them: the beginning of the Atlantic. The Americas drifted off to the west, Australia to the east.",
      fr: "La Pangée commença à se déchirer. De longues failles s'ouvrirent et la mer les remplit : le début de l'Atlantique. Les Amériques partirent vers l'ouest, l'Australie vers l'est.",
    },
    source: { en: "The Lamps, Helcar and Ringil: The Silmarillion and the Ambarkanta. Aman and the East breaking away from one land: this film's telling.", fr: "Les Lampes, Helcar et Ringil : Le Silmarillion et l'Ambarkanta. Aman et l'Est arrachés à une seule terre : le récit de ce film." },
  },
  {
    t: 42,
    when: { en: "The Years of the Trees", fr: "Les Années des Arbres" },
    title: { en: "The Sundering Seas", fr: "Les Mers qui séparent" },
    arda: {
      en: "The Valar went into the far West, walled Aman with the high Pelóri and lit it with the Two Trees, silver Telperion and golden Laurelin. Middle-earth lay in the dark under Varda's stars, across the wide Great Sea.",
      fr: "Les Valar partirent tout à l'ouest, entourèrent Aman des hautes Pelóri et l'éclairèrent avec les Deux Arbres, Telperion d'argent et Laurelin d'or. La Terre du Milieu restait dans le noir sous les étoiles de Varda, de l'autre côté de la Grande Mer.",
    },
    earth: {
      en: "The Americas drifted west, away from Europe and Africa. The ocean between them, the Atlantic, grew wider and wider. It still does: a few centimetres every year.",
      fr: "Les Amériques dérivèrent vers l'ouest, loin de l'Europe et de l'Afrique. L'océan entre elles, l'Atlantique, devint de plus en plus large. Il s'élargit encore : de quelques centimètres chaque année.",
    },
  },
  {
    t: 56,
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
    t: 68,
    when: { en: "The First Age", fr: "Le Premier Âge" },
    title: { en: "Beleriand", fr: "Le Beleriand" },
    arda: {
      en: "The Sun rose for the first time. West of the Blue Mountains lay Beleriand: Doriath of Thingol and Melian, Nargothrond, hidden Gondolin, and in the north Angband, the fortress of Morgoth.",
      fr: "Le Soleil se leva pour la première fois. À l'ouest des Montagnes Bleues s'étendait le Beleriand : Doriath de Thingol et Melian, Nargothrond, Gondolin la cachée, et au nord Angband, la forteresse de Morgoth.",
    },
    earth: {
      en: "Laid on our map at its true size, Beleriand lies in the Atlantic west of Ireland.",
      fr: "Posé sur notre carte à sa vraie taille, le Beleriand se trouve dans l'Atlantique, à l'ouest de l'Irlande.",
    },
  },
  {
    t: 81,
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
    t: 93,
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
    t: 105,
    when: { en: "The Downfall · Second Age 3319", fr: "La Chute · Deuxième Âge 3319" },
    title: { en: "The world made round", fr: "Le monde devient rond" },
    arda: {
      en: "The Númenóreans sailed to make war on the Valar. Then Ilúvatar changed the world: Númenor sank beneath the waves, Aman was taken out of the world, and the flat world was bent round. Only the Elves' ships could still find the Straight Road into the West.",
      fr: "Les Númenóréens prirent la mer pour faire la guerre aux Valar. Alors Ilúvatar changea le monde : Númenor sombra sous les flots, Aman fut retirée du monde, et le monde plat fut courbé en une boule. Seuls les navires des Elfes trouvaient encore le Droit Chemin vers l'Ouest.",
    },
    earth: {
      en: "Sailors who went on into the west found only new lands, like the old ones and subject to death. In this theory, those new lands are the Americas, standing where Aman once was.",
      fr: "Les marins qui allaient toujours plus à l'ouest ne trouvèrent que des terres nouvelles, semblables aux anciennes et soumises à la mort. Dans cette théorie, ces terres nouvelles sont les Amériques, là où se trouvait Aman.",
    },
  },
  {
    t: 124,
    when: { en: "The Third Age", fr: "Le Troisième Âge" },
    title: { en: "Middle-earth on Europe", fr: "La Terre du Milieu sur l'Europe" },
    arda: {
      en: "The Third Age: the Shire, Rivendell, Rohan, Gondor and Mordor, on a world that is round now but still mostly Tolkien's.",
      fr: "Le Troisième Âge : la Comté, Fondcombe, le Rohan, le Gondor et le Mordor, sur un monde rond désormais, mais encore presque celui de Tolkien.",
    },
    earth: {
      en: "Tolkien wrote in a letter that Hobbiton is at about the latitude of Oxford: the Shire is England. In this theory Minas Tirith is Rome, and Mordor will drift to Turkey, by the Black Sea that the Sea of Helcar becomes.",
      fr: "Tolkien a écrit dans une lettre que Hobbitebourg est à peu près à la latitude d'Oxford : la Comté, c'est l'Angleterre. Dans cette théorie, Minas Tirith est Rome, et le Mordor glissera jusqu'en Turquie, au bord de la mer Noire que devient la mer d'Helcar.",
    },
    source: { en: "Oxford: The Letters of J.R.R. Tolkien, no. 294. Rome and Turkey: this theory's choice, not Tolkien's.", fr: "Oxford : Lettres de J.R.R. Tolkien, n° 294. Rome et la Turquie : le choix de cette théorie, pas de Tolkien." },
  },
  {
    t: 141,
    when: { en: "The Fourth Age, and the long years after", fr: "Le Quatrième Âge, et les longues années d'après" },
    title: { en: "The world we know", fr: "Le monde que nous connaissons" },
    arda: {
      en: "After the Third Age came the Fourth, the Age of Men. The Elves sailed away into the West and the old names were forgotten. Tolkien imagined about 6,000 years between the end of the Third Age and our own time.",
      fr: "Après le Troisième Âge vint le Quatrième, l'Âge des Hommes. Les Elfes partirent vers l'Ouest et les vieux noms furent oubliés. Tolkien imaginait environ 6 000 ans entre la fin du Troisième Âge et notre époque.",
    },
    earth: {
      en: "In those long years the ice came and went and the seas rose and fell. Little by little the lands took the shapes we know today.",
      fr: "Pendant ces longues années, les glaces vinrent et repartirent, les mers montèrent et baissèrent. Peu à peu, les terres prirent les formes que nous connaissons aujourd'hui.",
    },
    source: { en: "Letters, no. 211: \"I imagine the gap to be about 6000 years\"", fr: "Lettres, n° 211 : Tolkien imagine « environ 6 000 ans » d'écart" },
  },
  {
    t: 162,
    when: { en: "Our time", fr: "Notre époque" },
    title: { en: "Today", fr: "Aujourd'hui" },
    arda: {
      en: "Of Middle-earth only the stories are left…",
      fr: "De la Terre du Milieu, il ne reste que les histoires…",
    },
    earth: {
      en: "…but if the theory is right, the Shire is in England, Rivendell in Germany, Isengard in the French Alps, Minas Tirith is Rome, Umbar lies by old Carthage, and Mount Doom smokes in the middle of Turkey. Tap a place to see where it is today.",
      fr: "…mais si la théorie dit vrai, la Comté est en Angleterre, Fondcombe en Allemagne, l'Isengard dans les Alpes françaises, Minas Tirith est Rome, Umbar est près de l'ancienne Carthage, et la Montagne du Destin fume au milieu de la Turquie. Touche un lieu pour voir où il est aujourd'hui.",
    },
  },
];
const END = 184;

// Every number the picture depends on, at the start of the film.
//  Camera: target lon, lat (Arda's map when cf = 0, the Earth's when 1), dist (world units: the globe's radius is 1),
//  pitch (degrees from straight down), yaw (degrees from north).
//  World: w the lands' drift (0 Arda's places, 1 ours), b their shapes, bc their colours, m flat (0) to round (1),
//  k the relief's exaggeration, lamps the land of the Lamps' days, bel Beleriand drowned, num Númenor up.
//  join: the one land of the Lamps (1: Aman and the lands of the East slid in against the middle; 0: drifted away).
//  Light: amb, sun, lampI (the Lamps), lampsUp (standing), treesI, fire, night (the film's night grade), stars.
//  Names: g* how much of each set of names shows.
const START = {
  cf: 0, lon: 22, lat: 18, dist: 5.0, pitch: 60, yaw: -14,
  w: 0, b: 0, bc: 0, m: 0, k: 18, lamps: 1, join: 1, bel: 0, num: 0,
  amb: 1.0, sun: 0, lampI: 0, lampsUp: 1, treesI: 0, fire: 0, night: 0, stars: 0.35, ekkaia: 1, dim: 0, grid: 0,
  gArda: 0, gLamps: 0, gTrees: 0, gHelc: 0, gBel: 0, gNum: 0, gTA: 0, gCtry: 0, newlands: 0, gEarth: 0, road: 0, fade: 0,
};

// The keys of the film: at time t, these numbers have these values; between keys every number glides.
const KEYS = [
  // the flat world comes up out of the dark, one land in the middle of the Outer Sea, turning slowly
  [0, { fade: 0 }], [2.5, { fade: 1 }], [1.5, { gArda: 0 }], [4.5, { gArda: 1 }],
  [8, { yaw: -4, dist: 4.7, pitch: 58, lat: 20 }], [15, { yaw: 8, dist: 4.3, lat: 26, pitch: 50 }],
  // the Lamps: before them the world was dark; Helcar and Ringil not yet made, the lake of Almaren
  [16, { amb: 1.0, lampI: 0, night: 0, lamps: 1, gLamps: 0, stars: 0.35 }], [19.5, { amb: 0.16, lampI: 1, night: 0.55, lamps: 1, gLamps: 1, stars: 0.15 }],
  [20, { dist: 3.9, pitch: 46, lat: 34, yaw: 14 }], [27.5, { dist: 3.6, yaw: 18 }],
  // the fall: the Lamps go down, fire runs over the land, the seas fill the holes
  [29.4, { lampsUp: 1, lampI: 1, fire: 0 }], [30.6, { lampsUp: 0, lampI: 0.15, fire: 1 }], [31.5, { lamps: 1, gLamps: 1 }],
  [35, { lamps: 0, fire: 0.25, gLamps: 0 }], [40, { fire: 0, lampI: 0 }],
  // ...and the land breaks: Aman drifts away into the West, the East Land and the Dark Land into the East
  [30.8, { join: 1 }], [41, { join: 0 }],
  // (the lands start to drift; their shapes stay Tolkien's until the Fourth Age)
  [30, { w: 0 }], [42, { w: 0.05 }], [56, { w: 0.1 }], [68, { w: 0.15 }], [81, { w: 0.2 }], [93, { w: 0.28 }], [105, { w: 0.36 }],
  [118, { w: 0.44 }], [124, { w: 0.48 }], [141, { w: 0.5 }], [158, { w: 1 }],
  [124, { b: 0.06, bc: 0.04 }], [141, { b: 0.12, bc: 0.08 }], [156, { b: 1, bc: 1 }],
  // the Trees: Aman alight, the rest under the stars
  [42, { treesI: 0, stars: 0.15, night: 0.55, amb: 0.16 }], [46, { treesI: 1, stars: 1, amb: 0.2, night: 0.7, gTrees: 0 }], [48, { gTrees: 1 }],
  [38, { lon: 22, lat: 34, dist: 3.6, pitch: 46, yaw: 18 }], [47.5, { lon: -51.5, lat: 33.5, dist: 0.5, pitch: 56, yaw: -24 }], [54.5, { lon: -51, lat: 35, dist: 0.42, yaw: -6 }],
  // the Grinding Ice
  [56, { gHelc: 0 }], [59, { gHelc: 1, gTrees: 0 }], [61, { lon: -40, lat: 58, dist: 1.25, pitch: 48, yaw: 10 }], [66, { lon: -36, lat: 57, dist: 1.2 }],
  // the first Sunrise, and Beleriand
  [68, { sun: 0, amb: 0.2, night: 0.7, treesI: 1, stars: 1 }], [72, { sun: 0.72, amb: 0.34, night: 0, treesI: 0.35, stars: 0.15 }], [70, { gHelc: 0 }],
  [69, { gBel: 0 }], [73, { gBel: 1 }], [74, { lon: -14, lat: 54.5, dist: 0.42, pitch: 54, yaw: 6 }], [80, { lon: -13, lat: 54, dist: 0.38, yaw: 14 }],
  // the War of Wrath
  [82, { bel: 0, fire: 0 }], [83.5, { fire: 0.8 }], [86, { fire: 0.6 }], [89.5, { bel: 1, fire: 0 }], [86, { dist: 0.75, yaw: 18 }],
  [91, { gBel: 1 }], [93, { gBel: 0 }],
  // Númenor rises
  [94, { num: 0, gNum: 0 }], [98, { num: 1 }], [96.5, { gNum: 1 }],
  [93, { lon: -14, lat: 53, dist: 0.75, pitch: 50, yaw: 18 }], [97, { lon: -32, lat: 42.5, dist: 0.34, pitch: 56, yaw: 0 }], [103.5, { lon: -32.5, lat: 42.8, dist: 0.3, yaw: 12 }],
  // the Downfall: Númenor goes down, Aman is taken from the world, the world is bent round; the Straight Road stays
  [105.5, { num: 1, gNum: 1 }], [108.5, { num: 0, gNum: 0 }], [107, { fire: 0, amb: 0.34 }], [108, { amb: 0.3, fire: 0.1 }],
  [109, { road: 0, gArda: 1, treesI: 0.35 }], [111, { road: 1, gArda: 0, treesI: 0 }], [120, { road: 1 }], [123, { road: 0 }],
  [106, { lon: -32.5, lat: 42.8, dist: 0.3, pitch: 56, yaw: 12 }], [111.5, { lon: 10, lat: 30, dist: 4.4, pitch: 30, yaw: 0 }],
  [119, { lon: 20, lat: 30, dist: 3.4, pitch: 8, yaw: 0 }],
  [111, { m: 0, ekkaia: 1, stars: 0.15, amb: 0.3 }], [118.5, { m: 1, ekkaia: 0, stars: 0.6, amb: 0.22 }],
  [110, { newlands: 0 }], [116, { newlands: 1 }], [121, { newlands: 1 }], [124, { newlands: 0 }],
  // Middle-earth on Europe (on a world still mostly Tolkien's); from here the camera follows places of our Earth
  [121, { cf: 0 }], [125, { cf: 1 }],
  [129, { lon: 14, lat: 45, dist: 0.95, pitch: 26, yaw: 0 }], [139, { lon: 16, lat: 44, dist: 0.9, yaw: 4 }],
  [126, { gTA: 0, dim: 0 }], [129.5, { gTA: 1, dim: 0.35 }],
  // the Fourth Age and after: the names fade, the globe turns while the lands become ours
  [142, { gTA: 1, dim: 0.35 }], [146, { gTA: 0, dim: 0 }],
  [147, { lon: 25, lat: 28, dist: 3.1, pitch: 0, yaw: 0 }], [153, { lon: -40, lat: 22, dist: 3.2 }], [159.5, { lon: -10, lat: 30, dist: 3.0, grid: 0 }],
  [157, { grid: 0, gEarth: 0 }], [160, { grid: 1, gEarth: 1 }],
  // today
  [166, { lon: 16, lat: 45, dist: 0.95, pitch: 22, yaw: 0 }], [164, { gCtry: 0, gTA: 0, dim: 0, gEarth: 1 }], [168, { gCtry: 1, gTA: 0.85, dim: 0.15, gEarth: 0 }],
  [END, { lon: 18, lat: 44, dist: 0.88, yaw: 5 }],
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

// --- the world -------------------------------------------------------------------------------------------------------

const F = makeFrames(WORLD);
const warp = makeWarp(F, WORLD);
const canvas = document.getElementById("globe");
const overlay = document.getElementById("overlay");
const oc = overlay.getContext("2d");

const renderer = new THREE.WebGPURenderer({ canvas, antialias: false, logarithmicDepthBuffer: true, forceWebGL: params.has("webgl") });
const DPR = Math.min(devicePixelRatio || 1, quality.pixelRatio);
renderer.setPixelRatio(DPR);
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 0.9;
await renderer.init();
addEventListener("pagehide", () => { try { renderer.backend.device?.destroy(); } catch { /* gone already */ } });

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x020308);
const camera = new THREE.PerspectiveCamera(36, innerWidth / innerHeight, 0.001, 200);

// The maps: Arda and the Earth, each a world texture and a sharper one where the story comes close.
const half = LIGHT || isPhone ? "-half" : "";
const loader = new THREE.TextureLoader();
function load(name, srgb, wrap) {
  return new Promise((res, rej) => loader.load(`/earth/${name}${half}.${srgb ? "webp" : "png"}`, (t) => {
    t.flipY = false;
    t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace;
    t.wrapS = wrap ? THREE.RepeatWrapping : THREE.ClampToEdgeWrapping;
    t.wrapT = THREE.ClampToEdgeWrapping;
    t.anisotropy = 8;
    t.needsUpdate = true;
    res(t);
  }, undefined, rej));
}
const [ardaColW, ardaRelW, ardaColR, ardaRelR, earthColW, earthRelW, earthColR, earthRelR] = await Promise.all([
  load("arda-world-color", true, true), load("arda-world-relief", false, true), load("arda-region-color", true, false), load("arda-region-relief", false, false),
  load("earth-world-color", true, true), load("earth-world-relief", false, true), load("earth-region-color", true, false), load("earth-region-relief", false, false),
]);
// the one land of the Lamps: which piece of Arda's map drifts away when it breaks (tools/earth_world.py land_pieces)
const pieces = WORLD.pieces && await new Promise((res) => loader.load("/earth/arda-pieces.png", (t) => {
  t.flipY = false; t.colorSpace = THREE.NoColorSpace; t.generateMipmaps = false;
  t.minFilter = t.magFilter = THREE.NearestFilter; t.wrapS = t.wrapT = THREE.ClampToEdgeWrapping;
  t.needsUpdate = true; res(t);
}, undefined, () => res(null)));
const world = buildWorld(WORLD, F, warp, { ardaColW, ardaRelW, ardaColR, ardaRelR, earthColW, earthRelW, earthColR, earthRelR, pieces },
  LIGHT ? { rings: 180, sectors: 360, fieldSize: 192 } : { rings: 320, sectors: 640, fieldSize: 256 });
scene.add(world.mesh);
const U = world.U;
// the woods (tools/earth_world.py's arda-trees.bin), once the land is up
let woods = null;
fetch("/earth/arda-trees.bin").then((r) => (r.ok ? r.arrayBuffer() : null)).then((buf) => {
  if (!buf || buf.byteLength < 16) return;
  const rows = new Float32Array(buf);
  // the peaks of the Iron Mountains (WORLD.gone), broken at the end of the First Age, go down with Beleriand
  const near = (lon, lat) => WORLD.gone.some((line) => line.some(([a, b], i) => {
    if (!i) return false;
    const [c, d] = line[i - 1], k = Math.cos(lat * D);
    const ux = (a - c) * k, uy = b - d, px = (lon - c) * k, py = lat - d, L2 = ux * ux + uy * uy || 1e-9;
    const t = clamp01((px * ux + py * uy) / L2);
    return Math.hypot(px - ux * t, py - uy * t) < 2.6;
  }));
  for (let i = 0; i < rows.length; i += 4) if (rows[i + 2] === 3 && near(rows[i], rows[i + 1])) rows[i + 2] = 5;
  woods = world.buildTrees(rows, { size: 0.0017, limit: LIGHT ? 14000 : Infinity });
  scene.add(woods);
}).catch(() => { /* a film without woods */ });

// --- the heavens: stars, the edge of the flat world ------------------------------------------------

const starU = uniform(0.4);
{
  const N = LIGHT ? 2500 : 6000, pos = new Float32Array(N * 3), seed = new Float32Array(N);
  for (let i = 0; i < N; i++) {
    const u = Math.random() * 2 - 1, a = Math.random() * Math.PI * 2, r = 60;
    pos[i * 3] = r * Math.sqrt(1 - u * u) * Math.cos(a); pos[i * 3 + 1] = r * u; pos[i * 3 + 2] = r * Math.sqrt(1 - u * u) * Math.sin(a);
    seed[i] = Math.random();
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.BufferAttribute(pos, 3));
  g.setAttribute("seed", new THREE.BufferAttribute(seed, 1));
  const m = new THREE.PointsNodeMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, sizeAttenuation: false });
  const sd = attribute("seed", "float");
  m.sizeNode = sd.mul(sd).mul(2.6).add(0.8).mul(DPR);
  const tw = sin(time.mul(sd.mul(3).add(0.5)).add(sd.mul(40))).mul(0.25).add(0.75);
  m.colorNode = vec4(mix(vec3(0.75, 0.82, 1.0), vec3(1.0, 0.92, 0.8), fract(sd.mul(7.3))).mul(tw).mul(starU).mul(sd.mul(0.8).add(0.4)), 1);
  scene.add(new THREE.Points(g, m));
}
// the rim of the flat world: the Outer Sea pours over its edge into the dark
const rimU = uniform(1);
// (a dish: the Outer Sea pours over its edge, under it the rock of the world, in layers, seen from the side)
const rim = (() => {
  const T = 0.34, g = new THREE.CylinderGeometry(F.discMax, F.discMax * 0.86, T, 256, 8, true);
  g.translate(0, -T / 2, 0);
  const m = new THREE.MeshBasicNodeMaterial({ transparent: true, depthWrite: false, side: THREE.FrontSide });
  const v = uv(), y = positionWorld.y.negate().div(T);                           // (0 at the rim, 1 at the bottom)
  const streak = mx_noise_float(vec3(v.x.mul(900), y.mul(40).sub(time.mul(1.2)), 0)).mul(0.5).add(0.5);
  const water = mix(vec3(0.05, 0.12, 0.22), vec3(0.45, 0.6, 0.72), streak).mul(smoothstep(0.16, 0.0, y));
  const band = mx_noise_float(vec3(v.x.mul(14), y.mul(9), 3)).mul(0.5).add(0.5);
  const rock = mix(vec3(0.24, 0.18, 0.13), vec3(0.42, 0.33, 0.24), smoothstep(0.35, 0.65, fract(y.mul(5).add(band.mul(0.6)))))
    .mul(float(1).sub(y.mul(0.55)));
  const side = normalize(vec3(normalWorld.x, 0, normalWorld.z));
  const shade = dot(side, normalize(vec3(-0.5, 0, 0.8))).mul(0.3).add(0.75);
  m.colorNode = vec4(mix(rock.mul(shade), water, smoothstep(0.2, 0.08, y)), 1);
  m.opacityNode = rimU;
  const mesh = new THREE.Mesh(g, m);
  const bottom = new THREE.Mesh(new THREE.CircleGeometry(F.discMax * 0.86, 128).rotateX(Math.PI / 2).translate(0, -T, 0),
    new THREE.MeshBasicNodeMaterial({ color: 0x0c0907, transparent: true, depthWrite: false }));
  bottom.material.opacityNode = rimU;
  mesh.add(bottom);
  return mesh;
})();
scene.add(rim);

// --- the Lamps, the Trees, the Straight Road ------------------------------------------------------------------------

const NAMES = Object.fromEntries(WORLD.names.map((n) => [n.id, n]));
const glowMat = (c, k) => {
  const m = new THREE.MeshBasicNodeMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending });
  const u = uniform(1);
  m.colorNode = vec4(vec3(...c).mul(u).mul(k), 1);
  m.userData.u = u;
  return m;
};
function lamp(id) {
  const g = new THREE.Group();
  const pillar = new THREE.Mesh(new THREE.CylinderGeometry(0.006, 0.011, 0.16, 12).translate(0, 0.08, 0),
    new THREE.MeshBasicNodeMaterial({ color: 0xcfc6b0 }));
  const flame = new THREE.Mesh(new THREE.SphereGeometry(0.016, 24, 16).translate(0, 0.165, 0), glowMat([1, 0.9, 0.65], 4));
  const halo = new THREE.Mesh(new THREE.SphereGeometry(0.04, 24, 16).translate(0, 0.165, 0), glowMat([1, 0.75, 0.4], 0.35));
  g.add(pillar, flame, halo);
  g.userData = { id, flame, halo };
  scene.add(g);
  return g;
}
const LAMPS = [lamp("illuin"), lamp("ormal")];
const treesGlow = new THREE.Mesh(new THREE.SphereGeometry(0.006, 24, 16), glowMat([1, 0.85, 0.55], 1.6));
scene.add(treesGlow);
// the Straight Road: a ribbon of light, brightest at Tol Eressëa, fading as it runs on into the west
const road = (() => {
  const m = new THREE.MeshBasicNodeMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide });
  const u = uniform(1);
  const along = uv().y, across = abs(uv().x.sub(0.5)).mul(2);
  m.colorNode = vec4(vec3(0.8, 0.9, 1.0).mul(u).mul(float(1).sub(along).pow(1.5)).mul(float(1).sub(across.mul(across))).mul(1.6), 1);
  m.userData.u = u;
  const mesh = new THREE.Mesh(new THREE.PlaneGeometry(0.012, 1, 1, 1).translate(0, 0.5, 0), m);
  scene.add(mesh);
  return mesh;
})();
const UP = new THREE.Vector3(0, 1, 0);

// --- the miniatures: Ardacarta's own pieces, each in its part of the story -----------------------------------------
//
// Drawn far larger than life (as on the atlas, where a city is a board-game piece): a piece rises out of the ground
// when its age begins and sinks back when it ends. `at`: a place of Arda's map (id of WORLD.names, or of WORLD.ta for
// Middle-earth, which also follows the Earth once the lands take our shapes); `size`: its longest side in world units
// (the globe's radius is 1); `from`/`to`: the film's seconds.
const PIECES = [
  { dir: "aman", file: "utumno.glb", name: "utumno", size: 0.09, from: 1, to: 44 },
  { dir: "aman", file: "two-trees.glb", ll: () => WORLD.trees, size: 0.05, from: 43, to: 109 },
  { dir: "aman", file: "tirion.glb", name: "tirion", size: 0.04, from: 43.5, to: 109 },
  { dir: "aman", file: "valmar.glb", ll: () => [WORLD.trees[0] - 0.9, WORLD.trees[1] - 0.5], size: 0.04, from: 44, to: 109 },
  { dir: "aman", file: "alqualonde.glb", name: "alqualonde", size: 0.032, from: 44.5, to: 109 },
  { dir: "aman", file: "ilmarin.glb", name: "taniquetil", size: 0.036, from: 45, to: 109 },
  { dir: "aman", file: "cuivienen.glb", name: "cuivienen", size: 0.054, from: 44, to: 70 },
  { dir: "first-age", file: "thangorodrim.glb", name: "angband", size: 0.063, from: 62, to: 88 },
  { dir: "beleriand", file: "menegroth.glb", name: "menegroth", size: 0.029, from: 70, to: 87 },
  { dir: "beleriand", file: "gondolin.glb", name: "gondolin", size: 0.029, from: 70.5, to: 87 },
  { dir: "beleriand", file: "nargothrond.glb", name: "nargothrond", size: 0.025, from: 71, to: 87 },
  { dir: "numenor", file: "meneltarma.glb", ll: () => WORLD.numenor, size: 0.032, from: 95, to: 107.5 },
  { dir: "numenor", file: "armenelos.glb", name: "armenelos", size: 0.029, from: 96, to: 107.5 },
  { dir: "numenor", file: "andunie.glb", name: "andunie", size: 0.022, from: 96.5, to: 107.5 },
  { dir: "free", file: "hobbiton.glb", ta: "the-shire", size: 0.018, from: 127, to: 145 },
  { dir: "free", file: "rivendell.glb", ta: "rivendell", size: 0.018, from: 127.3, to: 145 },
  { dir: "free", file: "minas-tirith.glb", ta: "minas-tirith", size: 0.026, from: 127.6, to: 145 },
  { dir: "shadow", file: "orodruin.glb", ta: "mount-doom", size: 0.024, from: 127.9, to: 145 },
  { dir: "shadow", file: "barad-dur.glb", ta: "mount-doom", off: [1.3, 0.35], size: 0.026, from: 128.1, to: 145 },
  { dir: "shadow", file: "orthanc-isengard.glb", ta: "isengard", size: 0.016, from: 128.3, to: 145 },
  { dir: "free", file: "edoras.glb", ta: "edoras", size: 0.016, from: 128.5, to: 145 },
  { dir: "shadow", file: "erebor-gate.glb", ta: "erebor", size: 0.02, from: 128.7, to: 145 },
  { dir: "free", file: "caras-galadhon.glb", ta: "lothlorien", size: 0.016, from: 128.9, to: 145 },
  { dir: "free", file: "dol-amroth.glb", ta: "dol-amroth", size: 0.016, from: 129.1, to: 145 },
  { dir: "shadow", file: "umbar.glb", ta: "umbar", size: 0.016, from: 129.3, to: 145 },
];
const pieceUrl = (e) => new URL(`../assets/models/map/${e.dir}/${e.file}`, import.meta.url).href;
const piecesRoot = new THREE.Group();
scene.add(piecesRoot);
const sunLight = new THREE.DirectionalLight(0xfff2dc, 0);
const skyLight = new THREE.HemisphereLight(0xc8d8ff, 0x3a3020, 1);
const lampLights = [0, 1].map(() => new THREE.PointLight(0xffdca0, 0, 0.5, 1));
const treesLight = new THREE.PointLight(0xfff0c0, 0, 0.3, 1);
scene.add(sunLight, sunLight.target, skyLight, treesLight, ...lampLights);
/** The atlas's pieces stand on square tiles of ground, made to sit in its painted land: cut round, they read as pieces
 * of a board game set on this map, not as squares pasted on it. */
function roundBase(obj, box) {
  const c = box.getCenter(new THREE.Vector3()), R = 0.5 * Math.min(box.max.x - box.min.x, box.max.z - box.min.z) * 0.92;
  obj.updateMatrixWorld(true);
  const v = new THREE.Vector3();
  obj.traverse((o) => {
    if (!o.isMesh || !/grass|turf/.test(o.material?.name || "") || !o.geometry.index) return;
    const g = o.geometry, pos = g.attributes.position, ix = g.index.array, keep = [];
    for (let i = 0; i < ix.length; i += 3) {
      let x = 0, z = 0;
      for (let k = 0; k < 3; k++) { v.fromBufferAttribute(pos, ix[i + k]).applyMatrix4(o.matrixWorld); x += v.x / 3; z += v.z / 3; }
      if (Math.hypot(x - c.x, z - c.z) < R) keep.push(ix[i], ix[i + 1], ix[i + 2]);
    }
    g.setIndex(keep);
  });
}
async function loadPieces() {
  const loader = sharedLoader();
  for (const e of PIECES) {
    try {
      const gltf = await loader.loadAsync(pieceUrl(e));
      const obj = gltf.scene;
      obj.traverse((o) => {
        if (!o.isMesh) return;
        o.castShadow = false;
        // (the pieces' glow is made for the atlas's daylight; in the dark of the early ages it would blaze)
        if (/glow/.test(o.material?.name || "") && o.material.emissiveIntensity !== undefined) o.material.emissiveIntensity *= 0.45;
      });
      const box = new THREE.Box3().setFromObject(obj), size = box.getSize(new THREE.Vector3());
      roundBase(obj, box);
      const k = e.size / Math.max(size.x, size.y, size.z, 1e-6);
      const c = box.getCenter(new THREE.Vector3());
      obj.position.set(-c.x, -box.min.y, -c.z);     // (its foot on the ground, centred)
      const holder = new THREE.Group(), inner = new THREE.Group();
      inner.scale.setScalar(k);
      inner.add(obj);
      holder.add(inner);
      holder.visible = false;
      piecesRoot.add(holder);
      e.holder = holder;
    } catch (err) { console.warn("piece", e.file, err); }
  }
}
loadPieces();

// The land's height under a piece (the relief maps' red channel, read once on the CPU), so a piece on a mountain stands
// on its top and not inside it.
function heights(tex) {
  const img = tex.image, w = img.width, h = img.height;
  const c = new OffscreenCanvas(w, h), g = c.getContext("2d", { willReadFrequently: true });
  g.drawImage(img, 0, 0);
  const d = g.getImageData(0, 0, w, h).data, r = new Uint8Array(w * h);
  for (let i = 0; i < w * h; i++) r[i] = d[i * 4];
  return { r, w, h };
}
let HTS = null;
function heightAt(ll, which) {
  HTS ??= {
    aW: heights(ardaRelW), aR: heights(ardaRelR), eW: heights(earthRelW), eR: heights(earthRelR),
  };
  const [lo0, lo1, la0, la1] = WORLD.region;
  const inR = ll[0] > lo0 + 0.5 && ll[0] < lo1 - 0.5 && ll[1] > la0 + 0.5 && ll[1] < la1 - 0.5;
  const t = HTS[which + (inR ? "R" : "W")];
  const u = inR ? (ll[0] - lo0) / (lo1 - lo0) : (ll[0] + 180) / 360, v = inR ? (la1 - ll[1]) / (la1 - la0) : (90 - ll[1]) / 180;
  const x = Math.min(t.w - 1, Math.max(0, Math.round(u * t.w - 0.5))), y = Math.min(t.h - 1, Math.max(0, Math.round(v * t.h - 0.5)));
  // (the highest within a few pixels: a peak's top, not its slope)
  let m = 0;
  for (let dy = -2; dy <= 2; dy++) for (let dx = -2; dx <= 2; dx++) {
    const xx = Math.min(t.w - 1, Math.max(0, x + dx)), yy = Math.min(t.h - 1, Math.max(0, y + dy));
    m = Math.max(m, t.r[yy * t.w + xx]);
  }
  return m / 255 * WORLD.hmax;
}

/** A piece's place in the plane now: Arda's map until the lands take our shapes, then the Earth's. */
function piecePlane(e, S) {
  if (e.ta) {
    const ta = DATA.arda.ta.places.find((p) => p.id === e.ta);
    let a = WORLD.ta[e.ta], el = ta?.at;
    if (e.off) { a = [a[0] + e.off[0], a[1] + e.off[1]]; el = el && [el[0] + e.off[0], el[1] + e.off[1]]; }
    return S.b > 0.5 && el ? planeE(el) : planeA(a);
  }
  return planeA(e.ll ? e.ll() : NAMES[e.name].a);
}
const _m = new THREE.Matrix4(), _x = new THREE.Vector3(), _z = new THREE.Vector3();
function placePieces(S, t) {
  for (const e of PIECES) {
    const h = e.holder;
    if (!h) continue;
    const grow = smooth(clamp01((t - e.from) / 1.6)) * smooth(clamp01((e.to - t) / 1.6));
    h.visible = grow > 0.01;
    if (!h.visible) continue;
    const p = piecePlane(e, S);
    const s = at3(p, S.m);
    const north = northAt(p, S.m, s);
    _x.crossVectors(north, s.n).normalize();
    _z.crossVectors(_x, s.n).normalize();
    _m.makeBasis(_x, s.n, _z);
    h.quaternion.setFromRotationMatrix(_m);
    // (rises out of the ground: it is scaled from its foot)
    if (e.hA === undefined) {
      const ta = e.ta && DATA.arda.ta.places.find((q) => q.id === e.ta);
      const a = e.ta ? WORLD.ta[e.ta] : e.ll ? e.ll() : NAMES[e.name].a;
      e.hA = heightAt(e.off ? [a[0] + e.off[0], a[1] + e.off[1]] : a, "a");
      e.hE = ta ? heightAt(e.off ? [ta.at[0] + e.off[0], ta.at[1] + e.off[1]] : ta.at, "e") : 0;
    }
    const hm = lerp(e.hA, e.hE, S.b) + 40;
    h.position.copy(s.pos).addScaledVector(s.n, hm / 6.371e6 * U.k.value - 0.0004);
    h.scale.set(grow, grow, grow);
  }
  // the light on the pieces: the same as on the land
  const sunWorld = U.sunDir.value;
  sunLight.position.copy(sunWorld).multiplyScalar(10);
  sunLight.intensity = U.sun.value * 2.6;
  skyLight.intensity = U.ambient.value.r * 2.2 + 0.05;
  skyLight.color.copy(U.ambient.value).multiplyScalar(1 / Math.max(0.05, U.ambient.value.r));
  lampLights[0].position.copy(U.lampA.value); lampLights[1].position.copy(U.lampB.value);
  for (const l of lampLights) l.intensity = U.lampI.value * 3;
  treesLight.position.copy(U.trees.value);
  treesLight.color.copy(U.treesCol.value);
  treesLight.intensity = U.treesI.value * 0.5;
}

// --- post ------------------------------------------------------------------------------------------------------------

const post = buildPost(renderer, scene, camera, { bloom: quality.bloom, tilt: false });
postUniforms.glow.value = 0.22;

// --- placing things on the world -------------------------------------------------------------------------------------

/** Where a point of Arda's map is now (piece: the piece of the one land of the Lamps it is on, slid in while joined). */
const planeA = (ll, piece = 0) => {
  let q = F.toPlane(ll[0], ll[1]);
  if (piece && pieces && S.join > 0) { const o = WORLD.pieces.offsets[piece - 1]; q = [q[0] + o[0] * S.join, q[1] + o[1] * S.join]; }
  return warp.fromA(q);
};
const planeE = (ll) => warp.fromE(F.toPlane(ll[0], ll[1]));
const at3 = (p, m, h = 0) => surface(F, p, m, h);

let S = stateAt(0);
function placeObjects(S, t) {
  for (const g of LAMPS) {
    const n = NAMES[g.userData.id];
    const s = at3(planeA(n.a), S.m, 0.004);
    g.position.copy(s.pos);
    g.quaternion.setFromUnitVectors(UP, s.n);
    // the fall: the pillar tips over, its light goes out
    const fall = 1 - S.lampsUp;
    g.rotateX(fall * 1.45 * (g.userData.id === "illuin" ? 1 : -1));
    g.visible = S.gLamps > 0.01 || S.lampI > 0.01;
    g.userData.flame.material.userData.u.value = S.lampI;
    g.userData.halo.material.userData.u.value = S.lampI * (0.85 + 0.15 * Math.sin(t * 7.1 + g.id));
    g.updateMatrixWorld();
  }
  U.fireR.value = S.t >= 60 ? 0.06 : 0.28;
  if (!(S.t >= 60)) { U.fireA.value.copy(LAMPS[0].position); U.fireB.value.copy(LAMPS[1].position); }
  else {   // (the War of Wrath: fire about Angband and over Beleriand; at the Downfall, about Númenor)
    const late = S.t > 100;
    U.fireA.value.copy(at3(planeA(late ? WORLD.numenor : NAMES.angband.a), S.m).pos);
    U.fireB.value.copy(at3(planeA(late ? NAMES.armenelos.a : NAMES.menegroth.a), S.m).pos);
  }
  U.lampA.value.set(0, 0.165, 0).applyMatrix4(LAMPS[0].matrixWorld);
  U.lampB.value.set(0, 0.165, 0).applyMatrix4(LAMPS[1].matrixWorld);
  U.lampI.value = S.lampI * 1.6;
  U.lampR.value = 0.42;
  const tr = at3(planeA(WORLD.trees), S.m, 0.01);
  treesGlow.position.copy(tr.pos);
  treesGlow.visible = false;      // (the Trees' own piece glows; the light is the field's and the lamp's)
  const ph = 0.5 + 0.5 * Math.sin(t * 0.9);         // (Telperion's silver and Laurelin's gold wax and wane in turn)
  U.treesCol.value.setRGB(lerp(0.75, 1.0, ph), lerp(0.85, 0.82, ph), lerp(1.0, 0.45, ph));
  treesGlow.material.userData.u.value = S.treesI;
  U.trees.value.copy(tr.pos).addScaledVector(tr.n, 0.03);
  U.treesI.value = S.treesI * 1.5;
  U.treesR.value = 0.12;
  // the Straight Road: from Tol Eressëa, straight on into the west, as the world bends away under it
  road.visible = S.road > 0.01;
  if (road.visible) {
    const pe = planeA(WORLD.eressea), e = at3(pe, S.m, 0.002);
    const west = new THREE.Vector3().crossVectors(e.n, northAt(pe, S.m, e)).normalize();     // (n x north: west)
    // (straight on, the way it left: the world curves away beneath it; the ribbon lies flat, facing up)
    const dir = west.clone().addScaledVector(e.n, 0.04).normalize();
    road.position.copy(e.pos);
    const side = new THREE.Vector3().crossVectors(dir, e.n).normalize();
    road.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(side, dir, side.clone().cross(dir)));
    road.scale.set(1, 2.2 * S.road, 1);
    road.material.userData.u.value = S.road;
  }
}

/** North along the ground at plane point p: the disc's own up while it is flat, the Earth's north once round. */
function northAt(p, m, s = at3(p, m)) {
  const ll = F.fromPlane(p[0], p[1]);
  const pn = F.toPlane(ll[0], Math.min(89.9, ll[1] + 0.5));
  const geo = [pn[0] - p[0], pn[1] - p[1]], gl = Math.hypot(...geo) || 1;
  const nd = [lerp(0, geo[0] / gl, m), lerp(1, geo[1] / gl, m)], nl = Math.hypot(...nd) || 1;
  const q = at3([p[0] + nd[0] / nl * 0.01, p[1] + nd[1] / nl * 0.01], m);
  const north = q.pos.clone().sub(s.pos);
  return north.addScaledVector(s.n, -north.dot(s.n)).normalize();
}

// --- the camera --------------------------------------------------------------------------------------------------------

const user = { yaw: 0, pitch: 0, zoom: 1 };
function cameraAt(S) {
  const pa = planeA([S.lon, S.lat]);
  const p = S.cf > 0.001 ? (() => { const pe = planeE([S.lon, S.lat]); return [lerp(pa[0], pe[0], S.cf), lerp(pa[1], pe[1], S.cf)]; })() : pa;
  const s = at3(p, S.m);
  const north = northAt(p, S.m, s);
  const n = s.n;
  const yaw = (S.yaw + user.yaw) * D, pitch = clamp01(S.pitch + user.pitch, 0, 80) * D, dist = S.dist * user.zoom;
  const fwd = north.clone().applyAxisAngle(n, -yaw);
  const pos = s.pos.clone().addScaledVector(n, Math.cos(pitch) * dist).addScaledVector(fwd, -Math.sin(pitch) * dist);
  camera.up.copy(fwd.clone().multiplyScalar(Math.cos(pitch)).addScaledVector(n, Math.sin(pitch)).normalize());
  camera.position.copy(pos);
  camera.lookAt(s.pos);
  camera.near = Math.max(0.0005, dist * 0.02);
  camera.far = 200;
  camera.updateProjectionMatrix();
}

// --- names ------------------------------------------------------------------------------------------------------------

let W = 1, H = 1;
function resize() {
  W = innerWidth; H = innerHeight;
  renderer.setSize(W, H, false);
  camera.aspect = W / H;
  overlay.width = Math.round(W * DPR); overlay.height = Math.round(H * DPR);
}
addEventListener("resize", resize);
resize();

const v3 = new THREE.Vector3();
/** A world point -> screen pixels, or null behind the globe or the camera. */
function screen(s) {
  if (S.m > 0.6) {
    const toCam = camera.position.clone().sub(s.pos);
    if (toCam.dot(s.n) < 0.02 * toCam.length()) return null;
  }
  v3.copy(s.pos).project(camera);
  if (v3.z > 1 || v3.z < -1) return null;
  return { x: (v3.x + 1) / 2 * W, y: (1 - v3.y) / 2 * H };
}
const onA = (ll, lift = 0.003, piece = 0) => screen(at3(planeA(ll, piece), S.m, lift));
const onE = (ll, lift = 0.003) => screen(at3(planeE(ll), S.m, lift));

let boxes = [];
function claim(x, y, w, h) {
  for (const b of boxes) if (x < b[0] + b[2] && b[0] < x + w && y < b[1] + b[3] && b[1] < y + h) return false;
  boxes.push([x, y, w, h]);
  return true;
}
function label(x, y, arda, earth, opts = {}) {
  const k = opts.size ?? 1;
  oc.textAlign = "center"; oc.textBaseline = "middle"; oc.lineJoin = "round";
  if (arda) {
    const big = opts.big;
    oc.font = `${big ? 700 : 600} ${Math.round((big ? 19 : 14) * k)}px Cinzel, serif`;
    if (big && oc.letterSpacing !== undefined) oc.letterSpacing = "2px";
    const txt = big ? arda.toUpperCase() : arda;
    oc.lineWidth = 4; oc.strokeStyle = "rgba(15,10,5,.75)"; oc.strokeText(txt, x, y);
    oc.fillStyle = opts.color || "#f2cf74"; oc.fillText(txt, x, y);
    if (oc.letterSpacing !== undefined) oc.letterSpacing = "0px";
  }
  if (earth && (opts.earthAlpha ?? 1) > 0.01) {
    const keep = oc.globalAlpha;
    oc.globalAlpha = keep * (opts.earthAlpha ?? 1);
    oc.font = `italic ${Math.round(14 * k)}px "IM Fell English", Georgia, serif`;
    const ey = arda ? y + (opts.big ? 18 : 15) * k : y;
    oc.lineWidth = 3.5; oc.strokeStyle = "rgba(5,12,20,.8)"; oc.strokeText(earth, x, ey);
    oc.fillStyle = "#cfe6f5"; oc.fillText(earth, x, ey);
    oc.globalAlpha = keep;
  }
}
function dot2(q, name, k, opts = {}) {
  oc.fillStyle = "#3b2a1a"; oc.beginPath(); oc.arc(q.x, q.y, 4.2, 0, 2 * Math.PI); oc.fill();
  oc.fillStyle = opts.color || "#f2cf74"; oc.beginPath(); oc.arc(q.x, q.y, 2.8, 0, 2 * Math.PI); oc.fill();
  oc.font = `600 ${Math.round(13 * k)}px Cinzel, serif`;
  const w = oc.measureText(name).width, h = 14 * k;
  const spots = [[q.x + 7, q.y, "left", q.x + 6], [q.x - 7, q.y, "right", q.x - 8 - w], [q.x, q.y - h, "center", q.x - w / 2], [q.x, q.y + h, "center", q.x - w / 2]];
  const sp = spots.find(([, y, , bx]) => claim(bx, y - h / 2, w + 2, h));
  if (!sp) return false;
  oc.textAlign = sp[2]; oc.textBaseline = "middle"; oc.lineWidth = 3.5; oc.strokeStyle = "rgba(15,10,5,.8)"; oc.lineJoin = "round";
  oc.strokeText(name, sp[0], sp[1] - 1);
  oc.fillStyle = "#f6dc94"; oc.fillText(name, sp[0], sp[1] - 1);
  return true;
}

// What each of Arda's names says under it (the place of our Earth it becomes), and when it shows.
const EARTH_OF = {
  aman: { en: "the Americas", fr: "les Amériques" }, belegaer: { en: "the Atlantic", fr: "l'Atlantique" },
  hither: { en: "Europe, Asia and Africa", fr: "Europe, Asie et Afrique" }, "east-sea": { en: "the Indian Ocean", fr: "l'océan Indien" },
  "dark-land": { en: "Australia", fr: "Australie" }, "east-land": { en: "the east of Asia", fr: "l'est de l'Asie" },
  ekkaia: { en: "the Pacific", fr: "le Pacifique" }, helcar: { en: "the Black Sea", fr: "la mer Noire" },
  helcaraxe: { en: "Greenland", fr: "Groenland" }, angband: { en: "Iceland", fr: "Islande" }, numenor: { en: "the Azores", fr: "les Açores" },
  ringil: { en: "Lake Victoria", fr: "lac Victoria" }, almaren: { en: "Lake Chad", fr: "lac Tchad" },
};
const ERA = {
  arda: (S) => S.gArda, flat: (S) => S.gArda * (1 - S.m), trees: (S) => S.gTrees, ice: (S) => S.gHelc,
  ranges: (S) => S.gArda * (1 - S.gLamps) * (1 - S.m), lamps: (S) => S.gLamps, helcar: (S) => S.gArda * (1 - S.lamps) * clamp01((S.t - 33) / 3), fa: (S) => S.gBel, sa: (S) => S.gNum,
};
const NEW_LANDS = { en: "The New Lands", fr: "Les Terres Nouvelles" };
const FIRST = ["the-shire", "rivendell", "mount-doom", "mordor", "minas-tirith", "rohan", "gondor", "moria", "lothlorien",
  "isengard", "edoras", "erebor", "grey-havens", "eriador", "mirkwood", "bree", "pelargir", "umbar", "harad", "rhovanion"];
const rankOf = (p) => { const i = FIRST.indexOf(p.id); return i < 0 ? 99 : i; };
const TA_ORDER = [...DATA.arda.ta.places].sort((a, b) => rankOf(a) - rankOf(b));
const ANCHORS = [{ at: [-1.26, 51.75], name: { en: "Oxford", fr: "Oxford" } }, { at: [12.4964, 41.9028], name: { en: "Rome", fr: "Rome" } }];
const EU_BOX = [-25, 24, 50, 71];
const KNOWN = ["GBR", "FRA", "DEU", "ITA", "POL", "ESP", "IRL", "GRC", "TUN", "TUR", "SYR", "JOR", "ISR", "IRQ", "EGY", "SAU", "UKR"];
const NAMED = DATA.countries.filter((c) => c.label[0] > EU_BOX[0] && c.label[0] < EU_BOX[2] && c.label[1] > EU_BOX[1] && c.label[1] < EU_BOX[3] && c.rank <= 6)
  .sort((a, b) => (KNOWN.includes(b.id) - KNOWN.includes(a.id)) || a.rank - b.rank);
const BORDERS = [];
for (const c of DATA.countries) for (const r of c.rings) {
  if (r.c.some(([x, y]) => x > EU_BOX[0] - 10 && x < EU_BOX[2] + 15 && y > EU_BOX[1] - 8 && y < EU_BOX[3] + 5)) BORDERS.push(r.c);
}
const EARTH_NAMES = [
  { e: [22, 3], earth: { en: "Africa", fr: "Afrique" } }, { e: [-100, 42], earth: { en: "North America", fr: "Amérique du Nord" } },
  { e: [-60, -12], earth: { en: "South America", fr: "Amérique du Sud" } }, { e: [90, 50], earth: { en: "Asia", fr: "Asie" } },
  { e: [134, -25], earth: { en: "Australia", fr: "Australie" } }, { e: [-35, 30], earth: { en: "the Atlantic", fr: "l'Atlantique" } },
  { e: [-150, 10], earth: { en: "the Pacific", fr: "le Pacifique" } }, { e: [75, -15], earth: { en: "the Indian Ocean", fr: "l'océan Indien" } },
  { e: [15, 50], earth: { en: "Europe", fr: "Europe" } },
];

let placeHits = [];
function drawNames(S) {
  boxes = []; placeHits = [];
  oc.setTransform(DPR, 0, 0, DPR, 0, 0);
  oc.clearRect(0, 0, W, H);
  const k = (isPhone ? 0.85 : 1.05);
  oc.globalAlpha = 1;

  // Middle-earth's names and today's countries (late in the film)
  if (S.gCtry > 0.01 && warp.w > 0.98) {
    oc.save();
    oc.globalAlpha = S.gCtry * 0.5;
    oc.strokeStyle = "#e8f2fa"; oc.lineWidth = 0.8;
    oc.beginPath();
    for (const r of BORDERS) {
      let on = false;
      for (const pt of r) {
        const q = screen(at3(F.toPlane(pt[0], pt[1]), S.m, 0.0015));
        if (q && on) oc.lineTo(q.x, q.y); else if (q) { oc.moveTo(q.x, q.y); on = true; } else on = false;
      }
    }
    oc.stroke();
    oc.restore();
  }
  if (S.gTA > 0.01) {
    for (const p of TA_ORDER) {
      const a = WORLD.ta[p.id];
      const pt = S.b > 0.5 || !a ? planeE(p.at) : planeA(a);
      const q = screen(at3(pt, S.m, 0.003));
      if (!q) continue;
      const name = FR ? p.fr : p.name;
      oc.globalAlpha = S.gTA;
      if (p.kind === "big") {
        oc.font = `700 ${Math.round(14 * k)}px Cinzel, serif`;
        const w = oc.measureText(name.toUpperCase()).width + name.length * 2, h = 14 * k;
        if (claim(q.x - w / 2, q.y - h / 2, w, h)) label(q.x, q.y, name, null, { big: true, size: k * 0.72, color: "rgba(242,207,116,.85)" });
      } else if (p.kind === "water") {
        oc.font = `italic ${Math.round(14 * k)}px "IM Fell English", Georgia, serif`;
        const w = oc.measureText(name).width;
        if (claim(q.x - w / 2, q.y - 7 * k, w, 14 * k)) {
          oc.textAlign = "center"; oc.textBaseline = "middle"; oc.lineWidth = 3; oc.strokeStyle = "rgba(5,12,20,.8)"; oc.strokeText(name, q.x, q.y);
          oc.fillStyle = "#9fd0f0"; oc.fillText(name, q.x, q.y);
        }
      } else if (dot2(q, name, k)) placeHits.push({ x: q.x, y: q.y, p });
    }
    if (S.gCtry > 0.01) {
      oc.globalAlpha = S.gCtry * 0.9;
      for (const cn of NAMED) {
        const q = onE(cn.label);
        if (!q) continue;
        const fs = Math.round((cn.rank <= 3 ? 16 : 13) * k);
        oc.font = `italic ${fs}px "IM Fell English", Georgia, serif`;
        const w = oc.measureText(L(cn)).width;
        const dy = [0, fs * 1.2, -fs * 1.2, fs * 2.4].find((d) => claim(q.x - w / 2, q.y + d - fs / 2, w, fs));
        if (dy === undefined) continue;
        oc.textAlign = "center"; oc.textBaseline = "middle";
        oc.lineWidth = 3; oc.strokeStyle = "rgba(5,12,20,.7)"; oc.strokeText(L(cn), q.x, q.y + dy);
        oc.fillStyle = "#bfe0f7"; oc.fillText(L(cn), q.x, q.y + dy);
      }
    }
    oc.globalAlpha = S.gTA * (1 - S.gCtry * 0.6);
    for (const an of ANCHORS) {
      const q = onE(an.at);
      if (!q) continue;
      oc.fillStyle = "#cfe6f5"; oc.beginPath(); oc.arc(q.x, q.y, 3.2, 0, 2 * Math.PI); oc.fill();
      oc.textAlign = "left"; oc.font = `italic ${Math.round(14 * k)}px "IM Fell English", Georgia, serif`;
      oc.lineWidth = 3; oc.strokeStyle = "rgba(5,12,20,.8)"; oc.strokeText(L(an.name), q.x + 6, q.y + 12 * k);
      oc.fillStyle = "#cfe6f5"; oc.fillText(L(an.name), q.x + 6, q.y + 12 * k);
    }
  }

  // Arda's names, each in its part of the story; the Earth's name under it once the theory is told
  const ardaK = k * clamp01(1.25 - S.dist * 0.05, 0.85, 1.25);
  const RANK = { lamp: 0, big: 1, sea: 2, range: 3, place: 4 };
  const order = [...WORLD.names].sort((a, b) => RANK[a.kind] - RANK[b.kind]);
  for (const n of order) {
    let a = (n.kind === "range" ? ERA.ranges : ERA[n.era] || ERA.arda)(S);
    if (n.id === "aman") a *= 1 - S.newlands;
    // (while the land is one there is no Aman, no East Land nor Dark Land, and no sea between)
    if (n.piece || n.id === "belegaer" || n.id === "east-sea") a *= 1 - smooth(clamp01(S.join * 1.6));
    if (n.kind === "sea" && n.id !== "helcar" && n.id !== "ringil") a *= S.gArda;
    if (a < 0.01) continue;
    const q = onA(n.a, n.kind === "lamp" ? 0.16 : 0.004, n.piece);
    if (!q) continue;
    oc.globalAlpha = a;
    const name = FR ? n.fr : n.en;
    const earth = EARTH_OF[n.id];
    const ea = clamp01((S.t - 47) / 3) * (1 - S.gEarth * 0);
    if (n.kind === "range") {
      // a range: spaced small capitals, the colour of the map's mountains
      const fs = Math.round(12.5 * ardaK);
      oc.font = `600 ${fs}px Cinzel, serif`;
      if (oc.letterSpacing !== undefined) oc.letterSpacing = "1.5px";
      const w = oc.measureText(name).width;
      if (claim(q.x - w / 2, q.y - fs / 2, w, fs)) {
        oc.textAlign = "center"; oc.textBaseline = "middle"; oc.lineJoin = "round";
        oc.lineWidth = 3.5; oc.strokeStyle = "rgba(25,15,8,.8)"; oc.strokeText(name, q.x, q.y);
        oc.fillStyle = "#e6c9a0"; oc.fillText(name, q.x, q.y);
      }
      if (oc.letterSpacing !== undefined) oc.letterSpacing = "0px";
    } else if (n.kind === "place") { if (dot2(q, name, ardaK * 0.95)) { /* placed */ } }
    else if (n.kind === "lamp") {
      oc.font = `600 ${Math.round(14 * ardaK)}px Cinzel, serif`;
      const w = oc.measureText(name).width;
      if (claim(q.x - w / 2, q.y - 22, w, 16)) label(q.x, q.y - 14, name, null, { size: ardaK, color: "#fff3c8" });
    }
    else {
      oc.font = `700 ${Math.round(19 * ardaK)}px Cinzel, serif`;
      const w = oc.measureText(name).width * (n.kind === "big" ? 1.2 : 0.9);
      if (!claim(q.x - w / 2, q.y - 12 * ardaK, w, 34 * ardaK)) continue;
      label(q.x, q.y, name, earth ? L(earth) : null, { big: n.kind === "big", size: ardaK * (n.kind === "big" ? 1 : 1.05), earthAlpha: ea, color: n.kind === "sea" ? "#a9d7ee" : undefined });
    }
  }
  if (S.newlands > 0.01) {
    const q = onA(NAMES.aman.a);
    if (q) { oc.globalAlpha = S.newlands; label(q.x, q.y, L(NEW_LANDS), FR ? "les Amériques" : "the Americas", { big: true, size: k }); }
  }
  if (S.gEarth > 0.01) {
    oc.globalAlpha = S.gEarth;
    for (const en of EARTH_NAMES) {
      const q = onE(en.e);
      if (!q) continue;
      oc.font = `italic ${Math.round(17 * k)}px "IM Fell English", Georgia, serif`;
      const w = oc.measureText(L(en.earth)).width;
      if (!claim(q.x - w / 2, q.y - 9, w, 18)) continue;
      label(q.x, q.y, null, L(en.earth), { size: k * 1.2 });
    }
  }
  oc.globalAlpha = 1;
}

// --- the timeline and the controls -----------------------------------------------------------------------------------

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
  T = clamp01(t, 0, END);
  user.yaw = 0; user.pitch = 0; user.zoom = 1;
  $("pop").hidden = true;
  if (voice) { stopSpeaking(); waitingVoice = false; }
  cur = -1;
}
function setPlaying(p) {
  playing = p;
  $("play").textContent = p ? "❚❚" : "▶";
  $("play").setAttribute("aria-label", p ? "Pause" : (FR ? "Lecture" : "Play"));
}
$("prev").addEventListener("click", () => { const i = chapterAt(T); seek(CHAPTERS[T - CHAPTERS[i].t > 2 || !i ? i : i - 1].t); });
$("next").addEventListener("click", () => seek(CHAPTERS[Math.min(CHAPTERS.length - 1, chapterAt(T) + 1)].t));
$("play").addEventListener("click", () => { if (!playing && T >= END) seek(0); setPlaying(!playing); });
{
  let down = false;
  const at = (e) => { const r = bar.getBoundingClientRect(); seek(clamp01((e.clientX - r.left) / r.width) * END); };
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
// Drag to look round, wheel or pinch to come closer; a tap on a place says where it is today.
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
      user.zoom = clamp01(zoom0 * pinch0 / Math.max(1, Math.hypot(a[0] - b[0], a[1] - b[1])), 0.3, 3);
      return;
    }
    const dx = e.clientX - old[0], dy = e.clientY - old[1];
    dragged += Math.abs(dx) + Math.abs(dy);
    user.yaw -= dx * 0.25;
    user.pitch = clamp01(user.pitch + dy * 0.2, -60, 60);
  });
  const up = (e) => { pts.delete(e.pointerId); if (dragged < 6 && e.type === "pointerup") tap(e.clientX, e.clientY); };
  canvas.addEventListener("pointerup", up);
  canvas.addEventListener("pointercancel", up);
  canvas.addEventListener("wheel", (e) => { e.preventDefault(); user.zoom = clamp01(user.zoom * Math.exp(e.deltaY * 0.0012), 0.3, 3); }, { passive: false });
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

// --- the loop ------------------------------------------------------------------------------------------------------------

{
  if (params.has("scene")) T = CHAPTERS[clamp01(+params.get("scene") || 0, 0, CHAPTERS.length - 1)].t;
  if (params.has("t")) { T = clamp01(+params.get("t") || 0, 0, END); setPlaying(false); }
}
let lastT = performance.now();
const clock0 = lastT;
function frame() {
  const now = performance.now();
  const dt = Math.min(0.1, (now - lastT) / 1000);
  lastT = now;
  if (playing) {
    const next = T + dt;
    const i = chapterAt(T);
    const edge = i + 1 < CHAPTERS.length ? CHAPTERS[i + 1].t : Infinity;
    if (!(waitingVoice && next >= edge)) T = Math.min(END, next);
    if (T >= END) setPlaying(false);
  }
  const ci = chapterAt(T);
  if (ci !== cur) { cur = ci; showCard(); }
  fill.style.width = `${T / END * 100}%`;
  S = stateAt(T);
  S.t = T;
  warp.setW(S.w);
  for (const k of ["w", "b", "bc", "m", "lamps", "bel", "num", "fire", "ekkaia", "dim", "grid", "fade", "join"]) U[k].value = S[k];
  // (the relief drawn higher the farther the eye: seen whole, the ranges must still stand out)
  U.k.value = S.k * (1 - 0.4 * S.m) * clamp01(S.dist * user.zoom / 0.42, 1, 6);
  U.ambient.value.setScalar(S.amb).multiply(new THREE.Color(lerp(1, 0.55, S.night), lerp(1, 0.62, S.night), lerp(1, 0.95, S.night)));
  U.sun.value = S.sun + 0.9 * S.m * (S.sun > 0.01 ? 0 : 1);
  starU.value = S.stars;
  rimU.value = S.ekkaia * S.fade * (1 - clamp01(S.m * 20));
  rim.visible = rimU.value > 0.01;
  postUniforms.night.value = S.night;
  postUniforms.glow.value = 0.22 + 0.4 * Math.max(S.lampI, S.treesI * 0.25, S.fire);
  world.updateField(renderer);
  if (woods) {
    // (seen close: far off they would be specks, and cost as much)
    U.treesOn.value = smooth(clamp01((1.35 - S.dist * user.zoom) / 0.45));
    for (const c of woods.children) c.visible = c.userData.kind >= 3 || U.treesOn.value > 0.01;
  }
  placeObjects(S, (now - clock0) / 1000);
  placePieces(S, T);
  cameraAt(S);
  post.render();
  drawNames(S);
}
renderer.setAnimationLoop(frame);
if (params.has("dev")) window.__earth = { PIECES, U, camera, scene, stateAt, get T() { return T; } };
