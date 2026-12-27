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
import "../atlas/atlas.css";
import "./earth.css";
import * as THREE from "three/webgpu";
import { Fn, uniform, vec3, vec4, float, mix, smoothstep, pow, normalize, dot, positionWorld, cameraPosition, normalWorld,
  attribute, time, sin, cos, fract, uv, abs, mx_noise_float, mx_fractal_noise_float, clamp, positionGeometry } from "three/tsl";
import DATA from "./earth-data.json";
import WORLD from "./earth-world.json";
import { FR, setLang } from "../i18n.js";
import { speak, stopSpeaking, canSpeak } from "../speech.js";
import { quality, isPhone } from "../atlas/quality.js";
import { buildPost, postUniforms } from "../atlas/post.js";
import { D, makeFrames, makeWarp, surface, buildWorld } from "./world.js";
import { sharedLoader } from "../atlas/gltf-shared.js";
import { walkerGeometry, horseGeometry, COMPANIES, M as figure } from "../atlas/travel.js";
import { buildMusic } from "../atlas/music.js";

const L = (o) => (o ? (FR ? o.fr : o.en) : "");
const clamp01 = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const lerp = (a, b, t) => a + (b - a) * t;
const smooth = (t) => t * t * (3 - 2 * t);
const params = new URLSearchParams(location.search);
const LIGHT = quality.tier === "low";

// --- the story -----------------------------------------------------------------------------------------------------

const CHAPTERS = [
  {
    t: 0, short: { en: "Flat world", fr: "Monde plat" },
    when: { en: "Before the Sun and the Moon", fr: "Avant le Soleil et la Lune" },
    title: { en: "The flat world", fr: "Le monde plat" },
    arda: {
      en: "At first the world of Arda was flat, like a great dish ringed by the Outer Sea. There was only one land, in the middle: no Aman in the West yet, and no lands beyond the sea in the East.",
      fr: "Au tout début, le monde d'Arda était plat, comme une grande assiette entourée par la Mer Extérieure. Il n'y avait qu'une seule terre, au milieu : pas encore d'Aman à l'ouest, ni de terres au-delà de la mer à l'est.",
    },
    source: { en: "The flat world ringed by the Outer Sea: Tolkien's maps of the world in the Ambarkanta (The Shaping of Middle-earth), redrawn, not copied. One land, with no Aman yet: this film's telling.", fr: "Le monde plat entouré par la Mer Extérieure : les cartes du monde de Tolkien dans l'Ambarkanta (The Shaping of Middle-earth), redessinées, pas copiées. Une seule terre, sans Aman : le récit de ce film." },
  },
  {
    t: 16, short: { en: "Lamps", fr: "Lampes" },
    when: { en: "The Spring of Arda", fr: "Le Printemps d'Arda" },
    title: { en: "The Two Lamps", fr: "Les Deux Lampes" },
    arda: {
      en: "In the beginning there was no Sun. The Valar set two great Lamps upon the world: Illuin in the north, Ormal in the south. In their light the seeds of Yavanna grew into green woods: it was the Spring of Arda. Between them, on the isle of Almaren in a great lake, the Valar lived in peace. But far in the north, in secret, Melkor dug his fortress of Utumno.",
      fr: "Au commencement, il n'y avait pas de Soleil. Les Valar dressèrent deux immenses Lampes : Illuin au nord, Ormal au sud. À leur lumière, les graines de Yavanna devinrent de vertes forêts : c'était le Printemps d'Arda. Entre elles, sur l'île d'Almaren au milieu d'un grand lac, les Valar vivaient en paix. Mais tout au nord, en secret, Melkor creusait sa forteresse d'Utumno.",
    },
    source: { en: "The Silmarillion, ch. 1: Of the Beginning of Days.", fr: "Le Silmarillion, ch. 1 : Du commencement des jours." },
  },
  {
    t: 29, short: { en: "The fall", fr: "La chute" },
    when: { en: "The fall of the Lamps", fr: "La chute des Lampes" },
    title: { en: "The Lamps fall", fr: "La chute des Lampes" },
    arda: {
      en: "Melkor came out of the dark and threw down the Lamps. Their fire burst over the land and the earth broke. Where Illuin fell, the Inland Sea of Helcar filled the hole; where Ormal fell, the Sea of Ringil. In the West a great piece of the land tore away and drifted off: it would be Aman. In the East, the Dark Land and the East Land drifted away too.",
      fr: "Melkor surgit des ténèbres et renversa les Lampes. Leur feu se répandit et la terre se brisa. Là où Illuin tomba, la mer intérieure d'Helcar remplit le trou ; là où tomba Ormal, la mer de Ringil. À l'ouest, un grand morceau de la terre s'arracha et partit à la dérive : ce serait Aman. À l'est, la Terre Sombre et la Terre de l'Est s'éloignèrent aussi.",
    },
    source: { en: "The Lamps, Helcar and Ringil: The Silmarillion and the Ambarkanta. Aman and the East breaking away from one land: this film's telling.", fr: "Les Lampes, Helcar et Ringil : Le Silmarillion et l'Ambarkanta. Aman et l'Est arrachés à une seule terre : le récit de ce film." },
  },
  {
    t: 42, short: { en: "Trees", fr: "Arbres" },
    when: { en: "The Years of the Trees", fr: "Les Années des Arbres" },
    title: { en: "The Sundering Seas", fr: "Les Mers qui séparent" },
    arda: {
      en: "The Valar went into the far West, walled Aman with the high Pelóri and lit it with the Two Trees, silver Telperion and golden Laurelin. Middle-earth lay in the dark under Varda's stars, across the wide Great Sea.",
      fr: "Les Valar partirent tout à l'ouest, entourèrent Aman des hautes Pelóri et l'éclairèrent avec les Deux Arbres, Telperion d'argent et Laurelin d'or. La Terre du Milieu restait dans le noir sous les étoiles de Varda, de l'autre côté de la Grande Mer.",
    },
  },
  {
    t: 55, short: { en: "Elves", fr: "Elfes" },
    when: { en: "The Years of the Trees", fr: "Les Années des Arbres" },
    title: { en: "The Elves awake", fr: "Les Elfes s'éveillent" },
    arda: {
      en: "Far in the east, by the water of Cuiviénen, the Elves awoke under the stars. To keep them safe, the Valar overthrew Melkor and broke Utumno, then called the Elves to Aman. Many set out on the Great Journey west, over the mountains to the Great Sea; there Ulmo carried them on an island to Aman.",
      fr: "Tout à l'est, au bord de l'eau de Cuiviénen, les Elfes s'éveillèrent sous les étoiles. Pour les protéger, les Valar vainquirent Melkor et détruisirent Utumno, puis appelèrent les Elfes en Aman. Beaucoup partirent pour le Grand Voyage vers l'ouest, par-delà les montagnes jusqu'à la Grande Mer ; là, Ulmo les emporta sur une île jusqu'en Aman.",
    },
    source: { en: "The Silmarillion, ch. 3 and 5: Of the Coming of the Elves; Of Eldamar.", fr: "Le Silmarillion, ch. 3 et 5 : De la venue des Elfes ; D'Eldamar." },
  },
  {
    t: 68, short: { en: "Ice", fr: "Glace" },
    when: { en: "The Years of the Trees", fr: "Les Années des Arbres" },
    title: { en: "The Grinding Ice", fr: "La Glace Broyante" },
    arda: {
      en: "Then Melkor and the great spider Ungoliant killed the Two Trees, and Aman went dark. Fëanor took the ships to Middle-earth and burned them at Losgar. Left behind, Fingolfin led his people on foot over the Helcaraxë, the Grinding Ice, where the two shores nearly meet in the far north.",
      fr: "Puis Melkor et l'araignée géante Ungoliant tuèrent les Deux Arbres, et Aman fut plongé dans le noir. Fëanor prit les navires pour gagner la Terre du Milieu et les brûla à Losgar. Abandonné, Fingolfin mena son peuple à pied par l'Helcaraxë, la Glace Broyante, là où les deux rivages se touchent presque, tout au nord.",
    },
    source: { en: "The Silmarillion, ch. 8 and 9: Of the Darkening of Valinor; Of the Flight of the Noldor.", fr: "Le Silmarillion, ch. 8 et 9 : De l'obscurcissement de Valinor ; De la fuite des Noldor." },
  },
  {
    t: 80, short: { en: "Beleriand", fr: "Beleriand" },
    when: { en: "The First Age", fr: "Le Premier Âge" },
    title: { en: "Beleriand", fr: "Le Beleriand" },
    arda: {
      en: "From the last flower of Telperion and the last fruit of Laurelin, the Moon was made, then the Sun, and they rose for the first time. West of the Blue Mountains lay Beleriand: Doriath of Thingol and Melian, Nargothrond, hidden Gondolin, and in the north Angband, the fortress of Morgoth.",
      fr: "De la dernière fleur de Telperion et du dernier fruit de Laurelin furent faits la Lune, puis le Soleil, qui se levèrent pour la première fois. À l'ouest des Montagnes Bleues s'étendait le Beleriand : Doriath de Thingol et Melian, Nargothrond, Gondolin la cachée, et au nord Angband, la forteresse de Morgoth.",
    },
  },
  {
    // (played in a gap of the story's clock, `gap`: its time is where that gap opens in the film's)
    t: 92, gap: "ruin", short: { en: "Ruin", fr: "Ruine" },
    when: { en: "The First Age, 455 to 510", fr: "Le Premier Âge, de 455 à 510" },
    title: { en: "The Ruin of Beleriand", fr: "La ruine du Beleriand" },
    arda: {
      en: "But Morgoth had not given up. On a winter night, rivers of flame poured from the mountains of Angband and burned the green plain of Ard-galen; behind them came Glaurung, the father of dragons. In the Battle of Unnumbered Tears the Elves and Men were beaten. Then the realms fell one after another: Nargothrond, taken by Glaurung; Doriath, ruined; and at last Gondolin the hidden, betrayed and destroyed.",
      fr: "Mais Morgoth n'avait pas renoncé. Par une nuit d'hiver, des fleuves de flammes jaillirent des montagnes d'Angband et brûlèrent la verte plaine d'Ard-galen ; derrière venait Glaurung, le père des dragons. À la Bataille des Larmes Innombrables, les Elfes et les Hommes furent vaincus. Puis les royaumes tombèrent l'un après l'autre : Nargothrond, prise par Glaurung ; Doriath, ruinée ; et enfin Gondolin la cachée, trahie et détruite.",
    },
    source: { en: "The Silmarillion, ch. 18, 20, 21, 22 and 23; the hosts' ways from the atlas's battle maps.", fr: "Le Silmarillion, ch. 18, 20, 21, 22 et 23 ; les chemins des armées, des cartes des batailles de l'atlas." },
  },
  {
    t: 93, short: { en: "Wrath", fr: "Colère" },
    when: { en: "The end of the First Age", fr: "La fin du Premier Âge" },
    title: { en: "The War of Wrath", fr: "La Guerre de la Colère" },
    arda: {
      en: "The host of the Valar came over the sea to overthrow Morgoth. Eärendil sailed with them through the sky, a Silmaril on his brow like a star, and slew Ancalagon the Black, the greatest of the dragons. The battle was so great that Beleriand was broken and the sea flowed in over it. Only a little of Ossiriand was left: Lindon.",
      fr: "L'armée des Valar traversa la mer pour abattre Morgoth. Eärendil l'accompagnait dans le ciel, un Silmaril au front comme une étoile, et tua Ancalagon le Noir, le plus grand des dragons. La bataille fut si terrible que le Beleriand fut brisé et la mer le recouvrit. Il ne resta qu'un peu de l'Ossiriand : le Lindon.",
    },
  },
  {
    t: 105, short: { en: "Númenor", fr: "Númenor" },
    when: { en: "The Second Age", fr: "Le Deuxième Âge" },
    title: { en: "Númenor", fr: "Númenor" },
    arda: {
      en: "For the Men who had fought Morgoth, the Valar raised an island out of the sea, shaped like a star: Númenor. In its middle stood the holy mountain, the Meneltarma.",
      fr: "Pour les Hommes qui avaient combattu Morgoth, les Valar firent surgir de la mer une île en forme d'étoile : Númenor. En son centre se dressait la montagne sacrée, le Meneltarma.",
    },
  },
  {
    t: 117, short: { en: "Round", fr: "Rond" },
    when: { en: "The Downfall · Second Age 3319", fr: "La Chute · Deuxième Âge 3319" },
    title: { en: "The world made round", fr: "Le monde devient rond" },
    arda: {
      en: "The Númenóreans sailed to make war on the Valar. Then Ilúvatar changed the world: Númenor sank beneath the waves, Aman was taken out of the world, and the flat world was bent round. Elendil and the Faithful fled on their ships to Middle-earth, where they founded Arnor and Gondor. Only the Elves' ships could still find the Straight Road into the West.",
      fr: "Les Númenóréens prirent la mer pour faire la guerre aux Valar. Alors Ilúvatar changea le monde : Númenor sombra sous les flots, Aman fut retiré du monde, et le monde plat fut courbé en une boule. Elendil et les Fidèles s'enfuirent sur leurs navires vers la Terre du Milieu, où ils fondèrent l'Arnor et le Gondor. Seuls les navires des Elfes trouvaient encore le Droit Chemin vers l'Ouest.",
    },
  },
  {
    t: 136, short: { en: "3rd Age", fr: "3e Âge" },
    when: { en: "The Third Age", fr: "Le Troisième Âge" },
    title: { en: "The Third Age", fr: "Le Troisième Âge" },
    arda: {
      en: "The Third Age: the Shire of the Hobbits, Rivendell, Rohan, Gondor and its white city, and Mordor. At its end, the hobbit Frodo carried the One Ring from the Shire all the way to Mount Doom. The world is round now, and far beyond the seas the old lands slowly change.",
      fr: "Le Troisième Âge : la Comté des Hobbits, Fondcombe, le Rohan, le Gondor et sa cité blanche, et le Mordor. À sa fin, le hobbit Frodon porta l'Anneau Unique de la Comté jusqu'à la Montagne du Destin. Le monde est rond désormais, et loin au-delà des mers les vieilles terres changent peu à peu.",
    },
  },
  {
    t: 153, short: { en: "4th Age", fr: "4e Âge" },
    when: { en: "The Fourth Age, and the long years after", fr: "Le Quatrième Âge, et les longues années d'après" },
    title: { en: "The world we know", fr: "Le monde que nous connaissons" },
    arda: {
      en: "After the Third Age came the Fourth, the Age of Men. The Elves sailed away into the West and the old names were forgotten. Tolkien imagined about 6,000 years between the end of the Third Age and our own time.",
      fr: "Après le Troisième Âge vint le Quatrième, l'Âge des Hommes. Les Elfes partirent vers l'Ouest et les vieux noms furent oubliés. Tolkien imaginait environ 6 000 ans entre la fin du Troisième Âge et notre époque.",
    },
    source: { en: "Letters, no. 211: \"I imagine the gap to be about 6000 years\"", fr: "Lettres, n° 211 : Tolkien imagine « environ 6 000 ans » d'écart" },
  },
  {
    t: 174, short: { en: "Our world", fr: "Notre monde" },
    when: { en: "Our time", fr: "Notre époque" },
    title: { en: "And if it were our world?", fr: "Et si c'était notre monde ?" },
    arda: {
      en: "Some readers think Arda is our own Earth, long ago. Aman would be the Americas, its Pelóri the Appalachians with Valinor and the Two Trees behind them, the Great Sea the Atlantic, the Grinding Ice Greenland, Angband Iceland, the Dark Land Australia, and the Sea of Helcar the Black Sea. Drowned Númenor would lie near the Azores: after its fall it was called Atalantë, the Downfallen, a name Tolkien himself noted sounds like Atlantis. And Eärendil's star would be Venus, the morning and evening star: his name comes from éarendel, an Old English word for a bright star of the dawn.",
      fr: "Certains lecteurs pensent qu'Arda est notre Terre, il y a très longtemps. Aman serait les Amériques, ses Pelóri les Appalaches avec Valinor et les Deux Arbres derrière, la Grande Mer l'Atlantique, la Glace Broyante le Groenland, Angband l'Islande, la Terre Sombre l'Australie, et la mer d'Helcar la mer Noire. Númenor engloutie serait près des Açores : après sa chute, on l'appela Atalantë, « la Déchue », un nom dont Tolkien lui-même remarqua qu'il ressemble à Atlantide. Et l'étoile d'Eärendil serait Vénus, l'étoile du berger : son nom vient d'éarendel, un mot du vieil anglais pour une étoile brillante de l'aube.",
    },
    source: { en: "A fan theory, not Tolkien's map. Atalantë: Akallabêth; Letters, no. 257. Earendel: Letters, no. 297.", fr: "Une théorie de fans, pas la carte de Tolkien. Atalantë : Akallabêth ; Lettres, n° 257. Earendel : Lettres, n° 297." },
  },
  {
    t: 189, short: { en: "Today", fr: "Aujourd'hui" },
    when: { en: "Our time", fr: "Notre époque" },
    title: { en: "Middle-earth today", fr: "La Terre du Milieu aujourd'hui" },
    arda: {
      en: "Tolkien wrote that Hobbiton is at about the latitude of Oxford: the Shire would be England. Then Rivendell is in Germany, Isengard in the French Alps, Minas Tirith is Rome, Umbar lies by old Carthage, and Mount Doom smokes in the middle of Turkey. Tap a place to see where it is today.",
      fr: "Tolkien a écrit que Hobbitebourg est à peu près à la latitude d'Oxford : la Comté serait l'Angleterre. Alors Fondcombe est en Allemagne, l'Isengard dans les Alpes françaises, Minas Tirith est Rome, Umbar est près de l'ancienne Carthage, et la Montagne du Destin fume au milieu de la Turquie. Touche un lieu pour voir où il est aujourd'hui.",
    },
    source: { en: "Oxford: The Letters of J.R.R. Tolkien, no. 294. Rome and Turkey: this theory's choice, not Tolkien's.", fr: "Oxford : Lettres de J.R.R. Tolkien, n° 294. Rome et la Turquie : le choix de cette théorie, pas de Tolkien." },
  },
];
let END = 209;   // (the story's; the film's is longer by its gaps, below)

// Every number the picture depends on, at the start of the film.
//  Camera: target lon, lat (Arda's map when cf = 0, the Earth's when 1), dist (world units: the globe's radius is 1),
//  pitch (degrees from straight down), yaw (degrees from north).
//  World: w the lands' drift (0 Arda's places, 1 ours; wMe Middle-earth's own places, held until the Fourth Age), b their shapes, bc their colours (Middle-earth's; bFar, bcFar
//  the rest of the world's), m flat (0) to round (1),
//  k the relief's exaggeration, lamps the land of the Lamps' days, bel Beleriand drowned, num Númenor up.
//  join: the one land of the Lamps (1: Aman and the lands of the East slid in against the middle; 0: drifted away).
//  pelGone: the Pelóri not yet raised (1) or standing (0).
//  Light: amb, sun, lampI (the Lamps), lampsUp (standing), treesI, fire, night (the film's night grade), stars.
//  Names: g* how much of each set of names shows.
const START = {
  cf: 0, lon: 22, lat: 18, dist: 5.0, pitch: 60, yaw: -14,
  w: 0, wMe: 0, b: 0, bc: 0, bFar: 0, bcFar: 0, m: 0, k: 18, lamps: 1, join: 1, pelGone: 1, bel: 0, num: 0, ice: 0, spring: 0, barren: 1, eressea: 0,
  amb: 1.0, sun: 0, lampI: 0, lampsUp: 1, treesI: 0, fire: 0, night: 0, stars: 0.35, ekkaia: 1, dim: 0, grid: 0,
  gArda: 0, gLamps: 0, gTrees: 0, gHelc: 0, gBel: 0, gNum: 0, gTA: 0, gCtry: 0, gReveal: 0, newlands: 0, road: 0, fade: 0,
  title: 0, unl: 0, clouds: 0, elves: 0, jny: 0, jnyA: 0, fing: 0, fingA: 0, west: 0, westA: 0, ring: 0, ringA: 0, wave: 0, losA: 0, fleet: 0, fleetA: 0, wrath: 0, wrathA: 0, flee: 0, fleeA: 0, ear: 0, earA: 0, earR: 0, moonU: 0, moonA: 0, sunU: 0, sunA: 0,
  cqA: 0, cqF: 0, cqH: 0, cqM1: 0, cqM2: 0, wayN: 0, wayG: 0, fallN: 0, fallD: 0, fallG: 0, dark: 0, darkR: 0, ancF: 0,
};

// The keys of the film: at time t, these numbers have these values; between keys every number glides.
const KEYS = [
  // the flat world comes up out of the dark, one land in the middle of the Outer Sea, turning slowly
  [0, { fade: 0 }], [2.5, { fade: 1 }], [0.6, { title: 0 }], [2.2, { title: 1 }], [5, { title: 1 }], [7, { title: 0 }], [1.5, { gArda: 0 }], [4.5, { gArda: 1 }],
  // (low at first, from the side, to see the world's rock roots under the dish, then up over the land)
  [2.5, { pitch: 81 }], [8, { yaw: -4, dist: 4.7, pitch: 58, lat: 20 }], [15, { yaw: 8, dist: 4.3, lat: 26, pitch: 50 }],
  // the Lamps: before them the world was dark; Helcar and Ringil not yet made, the lake of Almaren
  // (before them the world lay in a dim, starless twilight: lit by day, the Lamps' coming darkened it)
  [0, { amb: 0.4, night: 0.45 }], [16, { amb: 0.4, lampI: 0, night: 0.45, lamps: 1, gLamps: 0, stars: 0.35 }], [19.5, { amb: 0.16, lampI: 1, night: 0.55, lamps: 1, gLamps: 1, stars: 0.15 }],
  [20, { dist: 3.9, pitch: 46, lat: 34, yaw: 14 }],
  // (down to Almaren between the two lights, to see the Spring of Arda growing, then up again to see them fall)
  [24, { lat: 11, dist: 0.8, pitch: 54, yaw: 8 }], [27, { lat: 12.5, dist: 0.74, pitch: 56, yaw: 14 }], [29.8, { lat: 34, dist: 3.6, pitch: 46, yaw: 18 }],
  // the fall: the Lamps go down, fire runs over the land, the seas fill the holes
  [29.4, { lampsUp: 1, lampI: 1, fire: 0 }], [30.6, { lampsUp: 0, lampI: 0.15, fire: 1 }], [31.5, { lamps: 1, gLamps: 1 }],
  [35, { lamps: 0, fire: 0.25, gLamps: 0 }], [40, { fire: 0, lampI: 0 }],
  [60.2, { fire: 0 }], [61, { fire: 0.9 }], [62.6, { fire: 0.55 }], [64.6, { fire: 0 }],
  // ...and the land breaks: Aman drifts away into the West, the East Land and the Dark Land into the East
  [30.8, { join: 1 }], [41, { join: 0 }],
  // (and the Valar raise the Pelóri on Aman's eastern shore as it comes to rest: none stood in the Lamps' days)
  [37, { pelGone: 1 }], [43, { pelGone: 0 }],
  // (the Grinding Ice fills the strait once Aman lies apart in the north-west)
  [40, { ice: 0 }], [45, { ice: 1 }],
  // (the Spring of Arda ends with the Lamps: the green goes as their fire spreads)
  // (and begins with them: before the Lamps nothing grew, the land bare rock and earth; Yavanna's seeds sprouted in
  // their light, Silm ch. 1)
  // (bare from the first frame, `spring` 0 and `barren` 1 at rest: at 1 and 0 the opening's land eased from the Spring's
  // green to bare, the Spring of Arda shown before the Lamps that made it)
  [16.5, { spring: 0, barren: 1 }], [20, { spring: 1, barren: 0 }],
  [30, { spring: 1 }], [34, { spring: 0 }],
  // (Tol Eressëa rooted in the Bay of Eldamar as Ulmo's island comes in with the Elves: the map's isle till then under
  // the sea)
  [66.4, { eressea: 0 }], [67.2, { eressea: 1 }],
  // (the lands start to drift; their shapes stay Tolkien's until the Fourth Age)
  [30, { w: 0 }], [42, { w: 0.05 }], [68, { w: 0.1 }], [80, { w: 0.15 }], [93, { w: 0.2 }], [105, { w: 0.28 }], [117, { w: 0.36 }],
  [130, { w: 0.44 }], [136, { w: 0.48 }], [153, { w: 0.5 }], [170, { w: 1 }],
  // (our Earth's colour and height not before the world is round: keyed only from 136 s, they crept in from the first
  // frame, 3% of the Earth under the Darkening)
  [130, { b: 0, bc: 0 }], [136, { b: 0.06, bc: 0.04 }], [153, { b: 0.12, bc: 0.08 }], [168, { b: 1, bc: 1 }],
  // (Aman and the far lands: nobody knows what they were by the Third Age, so they take our shapes first, Middle-earth last)
  // (Middle-earth itself holds Tolkien's map whole, its West on Europe already, until the Fourth Age)
  [153, { wMe: 0 }], [169, { wMe: 1 }],
  [124, { bFar: 0, bcFar: 0 }], [151, { bFar: 1, bcFar: 1 }],
  // the Trees: Aman alight, the rest under the stars
  [42, { treesI: 0, stars: 0.15, night: 0.55, amb: 0.16 }], [46, { treesI: 1, stars: 1, amb: 0.2, night: 0.7, gTrees: 0 }], [48, { gTrees: 1 }],
  [38, { lon: 22, lat: 34, dist: 3.6, pitch: 46, yaw: 18 }], [47.5, { lon: -51.5, lat: 33.5, dist: 0.5, pitch: 56, yaw: -24 }], [54.5, { lon: -51, lat: 35, dist: 0.42, yaw: -6 }],
  // the Elves awake at Cuiviénen, far in the East, and set out on the Great Journey to the West
  [56.6, { lon: -12, lat: 42, dist: 2.1, pitch: 44, yaw: 0 }], [59.5, { lon: 25.5, lat: 43.5, dist: 0.6, pitch: 50, yaw: 4 }],
  [63.5, { lon: 6, lat: 48, dist: 1.8, pitch: 38, yaw: 0 }], [67, { lon: -24, lat: 45, dist: 2.2, yaw: -4 }],
  [56, { elves: 0 }], [58.5, { elves: 1 }], [66, { elves: 1 }], [68, { elves: 0 }],
  [60, { jny: 0, jnyA: 0 }], [61, { jnyA: 1 }], [67, { jny: 1 }], [70, { jnyA: 1 }], [72, { jnyA: 0 }],
  // (Fëanor's ships burning at Losgar, seen from Araman, before Fingolfin's host sets out over the ice)
  [72.6, { losA: 0 }], [73.4, { losA: 1 }], [76, { losA: 1 }], [77.5, { losA: 0 }],
  // (and Fingolfin's host over the Grinding Ice)
  [73, { fing: 0, fingA: 0 }], [74, { fingA: 1 }], [78.5, { fing: 1 }], [79.5, { fingA: 1 }], [81, { fingA: 0 }],
  // the first Moonrise, then the first Sunrise, seen from over the sea before the camera goes down to Beleriand
  [79.5, { moonU: 0, moonA: 0 }], [80.2, { moonA: 1 }], [84.5, { moonU: 0.75 }], [86.5, { moonA: 0.6 }], [88, { moonA: 0 }],
  [81, { sunU: 0, sunA: 0 }], [81.6, { sunA: 1 }], [86, { sunU: 0.8 }], [88.5, { sunU: 1 }], [90, { sunA: 1 }], [92, { sunA: 0 }],
  // the Grinding Ice
  [68, { gHelc: 0 }], [71, { gHelc: 1, gTrees: 0 }],
  // (the Darkening: Ungoliant kills the Trees, and their light goes out over Aman)
  [68.4, { unl: 0 }], [70.4, { unl: 1 }], [71.8, { unl: 0.75 }], [73.6, { unl: 0 }],
  // (the camera goes to Valinor to see it: from the Great Journey's end, wide over the sea, Aman was a sliver at the
  // world's edge while its card told of it)
  [69.8, { lon: -50.5, lat: 34.5, dist: 0.55, pitch: 54, yaw: -16 }], [71.4, { lon: -50, lat: 35.5, dist: 0.6, pitch: 52, yaw: -10 }],
  [69, { treesI: 1 }], [71.5, { treesI: 0 }], [73, { lon: -40, lat: 58, dist: 1.25, pitch: 48, yaw: 10 }], [78, { lon: -36, lat: 57, dist: 1.2 }],
  // the first Sunrise, and Beleriand
  [80, { sun: 0, amb: 0.2, night: 0.7, stars: 1 }], [84, { sun: 0.72, amb: 0.34, night: 0, stars: 0.15 }], [82, { gHelc: 0 }],
  [81, { gBel: 0 }], [85, { gBel: 1 }], [82.5, { lon: -26, lat: 52, dist: 1.7, pitch: 66, yaw: -60 }], [85.5, { lon: -24, lat: 52.5, dist: 1.6, yaw: -50 }],
  [89, { lon: -14, lat: 54.5, dist: 0.42, pitch: 54, yaw: 6 }], [92, { lon: -13, lat: 54, dist: 0.38, yaw: 14 }],
  // the War of Wrath
  // (a dark sky over the battle, so its fires show)
  [93, { amb: 0.34, night: 0, sun: 0.72 }], [95.5, { amb: 0.17, night: 0.5, sun: 0.25 }], [100.5, { amb: 0.17, night: 0.5, sun: 0.25 }],
  [104, { amb: 0.34, night: 0, sun: 0.72 }],
  // (the Host of the Valar sails from Aman to Beleriand and marches on Angband; the camera rises to see it come)
  [92.6, { ear: 0, earA: 0 }], [93.4, { earA: 1 }], [96.4, { ear: 1 }], [100.5, { earA: 1 }], [102.5, { earA: 0 }],
  [92.3, { wrath: 0, wrathA: 0 }], [92.9, { wrathA: 1 }], [96.2, { wrath: 1 }], [99, { wrathA: 1 }], [100.5, { wrathA: 0 }],
  [93.8, { lon: -27, lat: 50, dist: 1.45, pitch: 52, yaw: 0 }], [96.6, { lon: -15, lat: 55, dist: 0.8, pitch: 54, yaw: 12 }],
  [94, { fire: 0 }], [95.5, { fire: 0.55 }], [99.4, { bel: 0, fire: 0.5 }], [103.6, { bel: 1, fire: 0 }],
  // down over Thangorodrim while Eärendil and Ancalagon fight, then back out to see Beleriand go down
  [97.4, { lon: -16.6, lat: 57.4, dist: 0.32, pitch: 50, yaw: 16 }], [99.2, { lon: -16.8, lat: 57.8, dist: 0.3, pitch: 52, yaw: 20 }],
  [101.2, { lon: -15, lat: 55, dist: 0.78, pitch: 54, yaw: 18 }],
  [103, { gBel: 1 }], [105, { gBel: 0 }],
  // (Beleriand under Morgoth's shadow from his conquest (the gap "ruin", below) till the sea takes it)
  [91.99, { dark: 0, darkR: 0 }], [92, { dark: 0.85, darkR: 12 }], [99.4, { dark: 0.85 }], [103, { dark: 0 }],
  // (Ancalagon fallen on Thangorodrim after his fight with Eärendil (the gap "duel"))
  [98.29, { ancF: 0 }], [98.3, { ancF: 1 }],
  // Númenor rises
  [106, { num: 0, gNum: 0 }], [110, { num: 1 }], [108.5, { gNum: 1 }],
  [105, { lon: -14, lat: 53, dist: 0.75, pitch: 50, yaw: 18 }], [109, { lon: -32, lat: 42.5, dist: 0.34, pitch: 56, yaw: 0 }], [112.5, { lon: -32.6, lat: 42.3, dist: 0.24, pitch: 50, yaw: 8 }], [115.5, { lon: -32.6, lat: 42.5, dist: 0.26, pitch: 52, yaw: 14 }],
  // the Downfall: Númenor goes down, Aman is taken from the world, the world is bent round; the Straight Road stays
  [117.5, { num: 1, gNum: 1 }], [120.5, { num: 0, gNum: 0 }], 
  // (a dark sky and fire over the isle as it goes down)
  [116.5, { fire: 0, amb: 0.34, night: 0, sun: 0.72 }], [118, { fire: 0.75, amb: 0.16, night: 0.5, sun: 0.2 }], [120.5, { fire: 0.3 }],
  [122.5, { fire: 0, amb: 0.3, night: 0, sun: 0.72 }],
  // (the great wave runs out from the sinking isle)
  [118, { wave: 0 }], [122.5, { wave: 1 }],
  // (the king's fleet sails west to Aman before the isle goes down)
  [118.6, { flee: 0, fleeA: 0 }], [119.2, { fleeA: 1 }], [123, { flee: 1 }], [125, { fleeA: 1 }], [126.5, { fleeA: 0 }],
  [121, { road: 0, gArda: 1 }], [123, { road: 1, gArda: 0 }], [132, { road: 1 }], [135, { road: 0 }],
  [117.4, { lon: -39.5, lat: 41.2, dist: 0.62, pitch: 54, yaw: 6 }], [119.2, { lon: -33.5, lat: 42.6, dist: 0.42, pitch: 56, yaw: 10 }], [123.5, { lon: 10, lat: 30, dist: 4.4, pitch: 30, yaw: 0 }],
  [131, { lon: 20, lat: 30, dist: 3.4, pitch: 8, yaw: 0 }],
  [123, { m: 0, ekkaia: 1, stars: 0.15, amb: 0.3 }], [130.5, { m: 1, ekkaia: 0, stars: 0.6, amb: 0.22 }],
  [122, { newlands: 0 }], [128, { newlands: 1 }], [133, { newlands: 1 }], [136, { newlands: 0 }],
  // the Third Age: Middle-earth close, still Tolkien's; from here the camera follows places of our Earth
  [133, { cf: 0 }], [137, { cf: 1 }],
  [141, { lon: 14, lat: 45, dist: 0.95, pitch: 26, yaw: 0 }], [145, { lon: 14.5, lat: 44.5, dist: 0.92, pitch: 28, yaw: 2 }],
  // (then down over Gondor, to see its pieces stand: Minas Tirith, Edoras, Dol Amroth; from afar they were specks)
  [149.5, { lon: 12.8, lat: 42.6, dist: 0.48, pitch: 40, yaw: 8 }], [151, { lon: 12.8, lat: 42.4, dist: 0.46, pitch: 41, yaw: 9 }],
  // (the Ring's road: Frodo from Bag End to Mount Doom, while the camera looks over Middle-earth)
  [141.8, { ring: 0, ringA: 0 }], [142.5, { ringA: 1 }], [149.3, { ring: 1 }], [150.8, { ringA: 1 }], [152, { ringA: 0 }],
  // the last ship: the Elves sail from the Grey Havens into the West, and the camera goes with it a while
  [151.5, { west: 0, westA: 0 }], [152.3, { westA: 1 }], [157.5, { west: 1 }], [158, { westA: 1 }], [159.5, { westA: 0 }],
  [155, { lon: 2, lat: 48, dist: 1.25, pitch: 18, yaw: 0 }],
  [138, { gTA: 0, dim: 0 }], [141.5, { gTA: 1, dim: 0.15 }],
  // the Fourth Age and after: the names fade, the globe turns while Middle-earth too takes new shapes
  [154, { gTA: 1, dim: 0.15 }], [158, { gTA: 0, dim: 0 }],
  [159, { lon: 25, lat: 28, dist: 3.1, pitch: 0, yaw: 0 }], [166, { lon: -10, lat: 30, dist: 3.1 }], [172.5, { lon: -38, lat: 30, dist: 3.0 }],
  [155, { clouds: 0 }], [160, { clouds: 0.6 }], [170, { clouds: 0.6 }], [174.5, { clouds: 0 }],
  // the reveal: only now our world is named, Arda's names over it and ours under them
  [174, { gReveal: 0, grid: 0 }], [177.5, { gReveal: 1, grid: 1 }],
  [176.5, { earR: 0 }], [179, { earR: 1 }], [188, { earR: 1 }], [190.5, { earR: 0 }],
  // (the Atlantic, then east over Africa to the Indian Ocean, where the Dark Land is Australia and the East Land Asia's
  // east, then back to Europe: from the Atlantic only, the card named Australia and the globe never showed it)
  [179, { lon: -30, lat: 31, dist: 2.9 }], [185.5, { lon: 112, lat: -8, dist: 3.0, pitch: 0 }], [190, { lon: 24, lat: 36, dist: 2.8, pitch: 6 }],
  [188.5, { gReveal: 1 }], [191, { gReveal: 0 }],
  // Middle-earth today: today's countries under its places
  [194, { lon: 16, lat: 45, dist: 0.95, pitch: 22, yaw: 0 }], [190, { gCtry: 0, gTA: 0, dim: 0 }], [194, { gCtry: 1, gTA: 0.85, dim: 0.15 }],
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

// --- the story's clock and the film's ----------------------------------------------------------------------------
// Three moments are held open in the story while scenes of their own play: Morgoth's conquest of Beleriand before the
// War of Wrath (Silmarillion 18 to 23), Eärendil and Ancalagon over Thangorodrim (24), Ar-Pharazôn's fleet sailing on
// Aman (Akallabêth). While a gap plays the story's clock stands at its start (`at`, the story's seconds); the gap's keys
// (seconds from its start) take over the numbers they name, from where the story stood (or from their value at 0);
// for `blend` seconds after it they glide back to the story's own.
const GAPS = [
  { id: "ruin", at: 92, dur: 14, blend: 2.2, keys: [
    // (the camera rises over Beleriand, north up, to watch the realms fall)
    [1.8, { lon: -16.8, lat: 55.4, dist: 0.5, pitch: 38, yaw: 0 }], [13.6, { lon: -16.9, lat: 55.0, dist: 0.48, pitch: 40, yaw: 4 }],
    [0, { amb: 0.34, sun: 0.72, night: 0 }], [2, { amb: 0.24, sun: 0.45, night: 0.3 }], [12.5, { amb: 0.24 }], [14, { amb: 0.3, sun: 0.6, night: 0.15 }],
    // (the Dagor Bragollach, 455: rivers of flame from Thangorodrim over Ard-galen, and the shadow spreading)
    [0, { cqA: 0, cqF: 0, cqM1: 0, fire: 0, dark: 0, darkR: 0 }], [1.6, { cqA: 1 }], [4.2, { cqF: 1 }], [2.6, { cqM1: 0 }], [3.4, { cqM1: 1 }],
    [6, { cqM1: 1 }], [6.8, { cqM1: 0 }], [1.8, { fire: 0 }], [3.2, { fire: 0.7 }], [5.6, { fire: 0.35 }], [8, { fire: 0.12 }], [13.5, { fire: 0 }],
    [1.8, { dark: 0 }], [3.4, { dark: 0.85 }], [2, { darkR: 0 }], [13, { darkR: 12 }],
    // (Glaurung and the hosts; the Nirnaeth Arnoediad, 472)
    [0, { cqH: 0, cqM2: 0, wayN: 0, wayG: 0, fallN: 0, fallD: 0, fallG: 0 }], [3.6, { cqH: 0 }], [8.4, { cqH: 1 }],
    [6.2, { cqM2: 0 }], [6.9, { cqM2: 1 }], [8.6, { cqM2: 1 }], [9.3, { cqM2: 0 }],
    // (the realms fall: Nargothrond 495, Doriath 506, Gondolin 510)
    [6.6, { wayN: 0 }], [8.2, { wayN: 1 }], [7.8, { fallN: 0 }], [8.5, { fallN: 1 }],
    [9.7, { fallD: 0 }], [10.4, { fallD: 1 }], [10.6, { wayG: 0 }], [12, { wayG: 1 }], [11.8, { fallG: 0 }], [12.5, { fallG: 1 }],
    [13.1, { cqA: 1, fallN: 1, fallD: 1, fallG: 1 }], [14, { cqA: 0, fallN: 0, fallD: 0, fallG: 0 }],
  ] },
  { id: "duel", at: 98.3, dur: 4.5, blend: 1.6, keys: [
    // (Ancalagon and Eärendil wheel about the towers; the dragon falls on them and they break, Silmarillion 24)
    [0, { ancF: 0 }], [3.2, { ancF: 0 }], [4.2, { ancF: 1 }], [3.4, { fire: 0.5 }], [4.2, { fire: 0.9 }],
    [1.5, { dist: 0.38 }], [4.5, { yaw: 34, dist: 0.36 }],
  ] },
  { id: "fleet", at: 117.2, dur: 7.5, blend: 2.6, keys: [
    // (Ar-Pharazôn's fleet sails from Andúnië to the shores of Aman, and is swallowed: the Akallabêth)
    [0, { fleet: 0, fleetA: 0 }], [1.1, { fleetA: 0 }], [2.0, { fleetA: 1 }], [6.2, { fleet: 1 }], [6.6, { fleetA: 1 }], [7.5, { fleetA: 0 }],
    [1.2, { lon: -38.5, lat: 41.6, dist: 0.5, pitch: 52, yaw: -6 }], [4.2, { lon: -44.5, lat: 39.6, dist: 0.5, pitch: 54, yaw: -12 }],
    [7.2, { lon: -48.6, lat: 37.9, dist: 0.48, pitch: 54, yaw: -14 }],
  ] },
];
for (const g of GAPS) {
  g.tracks = {};
  const keyed = new Set(g.keys.flatMap(([, o]) => Object.keys(o)));
  for (const k of keyed) {
    const pts = g.keys.filter(([, o]) => k in o).map(([t, o]) => [t, o[k]]).sort((a, b) => a[0] - b[0]);
    if (pts[0][0] > 0) pts.unshift([0, TRACKS[k](g.at)]);
    g.tracks[k] = curve(pts);
  }
}
/** Where the film's time T is in the story: its time there, the gap playing (and how far into it), or the gap just
 * ended (and how far through its glide back). */
function storyAt(T) {
  let acc = 0, after = null, u = 0;
  for (const g of GAPS) {
    const s = g.at + acc;
    if (T < s) break;
    if (T < s + g.dur) return { t: g.at, gap: g, g: T - s };
    if (T < s + g.dur + g.blend) { after = g; u = (T - s - g.dur) / g.blend; }
    acc += g.dur;
  }
  return { t: T - acc, after, u };
}
/** The film's time of a moment of the story (after any gap that opens there). */
const filmAt = (t) => t + GAPS.reduce((a, g) => a + (t >= g.at ? g.dur : 0), 0);
const gapStart = (id) => { let acc = 0; for (const g of GAPS) { if (g.id === id) return g.at + acc; acc += g.dur; } return 0; };
for (const c of CHAPTERS) c.t = c.gap ? gapStart(c.gap) : filmAt(c.t);
CHAPTERS.sort((a, b) => a.t - b.t);
END = filmAt(END);
/** The film's numbers at its time T (stateAt works on the story's clock). */
function stateFor(T) {
  const c = storyAt(T), S = stateAt(c.t);
  if (c.gap) for (const k in c.gap.tracks) S[k] = c.gap.tracks[k](c.g);
  if (c.after) {
    const u = c.u * c.u * (3 - 2 * c.u);
    for (const k in c.after.tracks) S[k] = c.after.tracks[k](c.after.dur) * (1 - u) + S[k] * u;
  }
  S.t = c.t; S.gap = c.gap ? c.gap.id : ""; S.g = c.g || 0;
  return S;
}
/** A piece's or a name's fading in a gap: `[id, s]`, gone s seconds into that gap and after it. */
function gapGone(S, spec) {
  if (!spec) return 1;
  const [id, s] = spec, g = GAPS.find((x) => x.id === id);
  if (S.gap === id) return 1 - Math.min(1, Math.max(0, (S.g - s) / 1.1));
  return S.t >= g.at ? 0 : 1;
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
// No shader is built while a frame waits for it (docs/PERFORMANCE.md, rule 14; as the atlas does): three.js builds a
// pipeline it has not seen synchronously and the GPU process compiles it while the frame waits. A piece first shown
// mid-film froze it: Ungoliant, cold, held the Darkening still for 6 s. Built asynchronously instead, an object whose
// shader is not ready is left out of the frame and comes a moment later. Until the opening's own shaders are ready
// (the world, the sea, the screen's passes) the film's clock waits. (?syncpipes keeps three.js's way.)
let pendingPipes = 0, opened = false;
const openBy = performance.now() + 20000;
{
  const be = renderer.backend;
  if (!params.has("syncpipes") && typeof be.createRenderPipeline === "function") {
    const make = be.createRenderPipeline.bind(be);
    be.createRenderPipeline = (renderObject, promises) => {
      if (promises) return make(renderObject, promises);          // (compileAsync's own, awaited by it)
      const mine = [];
      make(renderObject, mine);
      if (opened) return;
      for (const p of mine) { pendingPipes++; p.finally(() => { pendingPipes--; }); }
    };
  } else opened = true;
}
addEventListener("pagehide", () => { try { renderer.backend.device?.destroy(); } catch { /* gone already */ } });

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x020308);
const camera = new THREE.PerspectiveCamera(36, innerWidth / innerHeight, 0.001, 200);

// The maps: Arda and the Earth, each a world texture and a sharper one where the story comes close.
const half = LIGHT || isPhone ? "-half" : "";
const loader = new THREE.TextureLoader();
function load(name, srgb, wrap, sfx = half) {
  return new Promise((res, rej) => loader.load(`/earth/${name}${sfx}.${srgb ? "webp" : "png"}`, (t) => {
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
// (and Beleriand and Middle-earth sharper, at the atlas's own resolution: not on phones nor the Light tier, ~130 MB of
// the GPU's memory; a film without them if they are not there)
const detail = LIGHT || isPhone || !WORLD.detail || params.has("nodetail") ? null
  : await Promise.all([load("arda-detail-color", true, false, ""), load("arda-detail-relief", false, false, "")]).catch(() => null);
// the one land of the Lamps: which piece of Arda's map drifts away when it breaks (tools/earth_world.py land_pieces)
const pieces = WORLD.pieces && await new Promise((res) => loader.load("/earth/arda-pieces.png", (t) => {
  t.flipY = false; t.colorSpace = THREE.NoColorSpace; t.generateMipmaps = false;
  t.minFilter = t.magFilter = THREE.NearestFilter; t.wrapS = t.wrapT = THREE.ClampToEdgeWrapping;
  t.needsUpdate = true; res(t);
}, undefined, () => res(null)));
const world = buildWorld(WORLD, F, warp, { ardaColW, ardaRelW, ardaColR, ardaRelR, earthColW, earthRelW, earthColR, earthRelR, pieces,
  ardaColD: detail?.[0], ardaRelD: detail?.[1] },
  LIGHT ? { rings: 180, sectors: 360, fieldSize: 192, light: true } : { rings: 320, sectors: 640, fieldSize: 256, broad: !params.has("nobroad") });
scene.add(world.mesh);
scene.add(world.patch);
const U = world.U;
// the woods (tools/earth_world.py's arda-trees.bin), once the land is up
let woods = null;
// (and the Spring of Arda's, under the Lamps only: arda-spring.bin, their seeds raised by 2)
const getBin = (u) => fetch(u).then((r) => (r.ok ? r.arrayBuffer() : null)).catch(() => null);
const woodsLoaded = Promise.all([getBin("/earth/arda-trees.bin"), getBin("/earth/arda-spring.bin")]).then(([buf, sp]) => {
  if (!buf || buf.byteLength < 16) return;
  let rows = new Float32Array(buf);
  if (sp && sp.byteLength >= 16) {
    const both = new Float32Array(rows.length + sp.byteLength / 4);
    both.set(rows); both.set(new Float32Array(sp), rows.length);
    rows = both;
  }
  // the peaks of the Iron Mountains (WORLD.gone), broken at the end of the First Age, go down with Beleriand
  const near = (lon, lat) => WORLD.gone.some((line) => line.some(([a, b], i) => {
    if (!i) return false;
    const [c, d] = line[i - 1], k = Math.cos(lat * D);
    const ux = (a - c) * k, uy = b - d, px = (lon - c) * k, py = lat - d, L2 = ux * ux + uy * uy || 1e-9;
    const t = clamp01((px * ux + py * uy) / L2);
    return Math.hypot(px - ux * t, py - uy * t) < 2.6;
  }));
  for (let i = 0; i < rows.length; i += 4) if (rows[i + 2] === 3 && near(rows[i], rows[i + 1])) rows[i + 2] = 5;
  // (Arda's peaks, one at the top of each high cell of the build's grid, stood in single file along a narrow range, a
  // fence of stones from afar: each is moved a little off its cell's top, by a hash of where it is)
  const hash = (x, y) => { const v = Math.sin(x * 127.1 + y * 311.7) * 43758.5453; return v - Math.floor(v); };
  for (let i = 0; i < rows.length; i += 4) {
    if (rows[i + 2] !== 3 && rows[i + 2] !== 5) continue;
    const lon = rows[i], lat = rows[i + 1];
    rows[i] += (hash(lon, lat) - 0.5) * 0.16 / Math.max(Math.cos(lat * D), 0.3);
    rows[i + 1] += (hash(lat, lon) - 0.5) * 0.16;
  }
  // (the atlas's tree pieces are ~2.4x the old stand-ins' vertices: fewer of them on the Light tier, about the same load)
  woods = world.buildTrees(rows, { size: 0.0017, limit: LIGHT ? 9000 : Infinity });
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
  // (the roots of the world: the rock tapers under the disc to a point, as under a floating isle in a storybook,
  // so the flat world reads as a thing in the void, not a plate; the lathe's profile bulges a little below the lip)
  const T = 0.95, prof = [];
  for (let i = 0; i <= 24; i++) {
    const s = i / 24;
    prof.push(new THREE.Vector2(F.discMax * Math.max(0.02, (1 - Math.pow(s, 1.7)) * (1 + 0.04 * Math.sin(s * Math.PI))), -T * s));
  }
  const g = new THREE.LatheGeometry(prof, 256);
  // (the lathe's faces look inward for a profile drawn top-down: its outside is its back side)
  const m = new THREE.MeshBasicNodeMaterial({ transparent: true, depthWrite: false, side: THREE.BackSide });
  const v = uv(), y = positionWorld.y.negate().div(T);                           // (0 at the rim, 1 at the bottom)
  const streak = mx_noise_float(vec3(v.x.mul(900), y.mul(40).sub(time.mul(1.2)), 0)).mul(0.5).add(0.5);
  const water = mix(vec3(0.05, 0.12, 0.22), vec3(0.45, 0.6, 0.72), streak).mul(smoothstep(0.16, 0.0, y));
  const band = mx_noise_float(vec3(v.x.mul(14), y.mul(9), 3)).mul(0.5).add(0.5);
  // (strata, broken by cracks running down the rock, darker toward the roots)
  const crack = smoothstep(0.035, 0.0, abs(mx_noise_float(vec3(v.x.mul(60), y.mul(3), 7))));
  const rock = mix(vec3(0.24, 0.18, 0.13), vec3(0.42, 0.33, 0.24), smoothstep(0.35, 0.65, fract(y.mul(7).add(band.mul(0.6)))))
    .mul(float(1).sub(y.mul(0.7))).mul(float(1).sub(crack.mul(0.45))).mul(0.78);
  const side = normalize(vec3(normalWorld.x, 0, normalWorld.z));
  const shade = dot(side, normalize(vec3(-0.5, 0, 0.8))).mul(0.3).add(0.75);
  m.colorNode = vec4(mix(rock.mul(shade), water, smoothstep(0.11, 0.04, y)), 1);
  m.opacityNode = rimU;
  return new THREE.Mesh(g, m);
})();
scene.add(rim);
// the air round the round world: a blue glow at its rim, and a haze over its edge (only once it is round)
const airU = uniform(0);
const air = (() => {
  const R = 1.075, g = new THREE.Group();
  const view = normalize(cameraPosition.sub(positionWorld));
  const lit = (nrm) => clamp(dot(nrm, normalize(vec3(-0.4, 0.8, 0.45))).mul(0.6).add(0.55), 0.25, 1);
  // (the halo: the far side of a shell a little larger than the globe, seen past its rim, strongest at the rim)
  const halo = new THREE.MeshBasicNodeMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.BackSide });
  const c = abs(dot(normalWorld, view));
  const edge = smoothstep(0.0, Math.sqrt(1 - 1 / (R * R)), c);
  halo.colorNode = vec4(vec3(0.32, 0.6, 1.0).mul(pow(edge, 2.2)).mul(lit(normalWorld)).mul(airU).mul(1.15), 1);
  g.add(new THREE.Mesh(new THREE.SphereGeometry(R, 96, 48), halo));
  // (the haze: over the globe's own edge, as the air thickens toward the horizon)
  const haze = new THREE.MeshBasicNodeMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending });
  const f = pow(float(1).sub(clamp(dot(normalWorld, view), 0, 1)), 3.5);
  haze.colorNode = vec4(vec3(0.35, 0.62, 1.0).mul(f).mul(lit(normalWorld)).mul(airU).mul(0.85), 1);
  g.add(new THREE.Mesh(new THREE.SphereGeometry(1.012, 96, 48), haze));
  g.position.set(0, -1, 0);
  g.renderOrder = 2;
  return g;
})();
scene.add(air);
// clouds over the round world in the long years after the Third Age (gone again for the reveal); not in the light tier
const cloudU = uniform(0);
const clouds = (() => {
  if (LIGHT) return null;
  const SUN = normalize(vec3(-0.4, 0.8, 0.45));
  // (the clouds' thickness at a point of the sphere: noise stretched along the lines of latitude, like the winds'
  // bands, and swirled by a slower noise, so they lie in whorls and streamers, not round blots; with hard edges and
  // one flat white they read as patches of snow on the ground)
  const density = (nw) => {
    const p = nw.mul(4.2).add(vec3(time.mul(0.012), 0, time.mul(-0.006)));
    const ps = vec3(p.x, p.y.mul(1.8), p.z);
    const w = ps.mul(0.7);
    const q = ps.add(vec3(mx_noise_float(w), mx_noise_float(w.add(7.3)), mx_noise_float(w.add(13.1))).mul(0.8));
    return mx_fractal_noise_float(q, 5, 2.1, 0.55).add(mx_noise_float(q.mul(11)).mul(0.08));
  };
  const shell = (r, shadow) => {
    const m = new THREE.MeshBasicNodeMaterial({ transparent: true, depthWrite: false });
    // (the shadow: the same clouds a little toward the sun, dark and faint on the ground beneath)
    const n = density(shadow ? normalize(normalWorld.add(SUN.mul(0.012))) : normalWorld);
    const a = smoothstep(0.08, 0.7, n).mul(cloudU);
    if (shadow) {
      m.colorNode = vec3(0.02, 0.04, 0.08);
      m.opacityNode = a.mul(0.22);
    } else {
      const lit = clamp(dot(normalWorld, SUN).mul(0.5).add(0.6), 0.35, 1);
      m.colorNode = mix(vec3(0.78, 0.83, 0.9), vec3(1.0, 1.0, 1.0), smoothstep(0.25, 0.8, n)).mul(lit);
      m.opacityNode = a.mul(0.8);
    }
    const mesh = new THREE.Mesh(new THREE.SphereGeometry(r, 128, 64), m);
    mesh.renderOrder = 1;
    return mesh;
  };
  const g = new THREE.Group();
  g.add(shell(1.0025, true), shell(1.008, false));
  g.position.set(0, -1, 0);
  scene.add(g);
  return g;
})();

// --- the Lamps, the Trees, the Straight Road ------------------------------------------------------------------------

// (the holy mountain in the middle of Númenor, where its miniature stands: named after Armenelos and Andúnië)
// (all that was left of Beleriand: named once the sea has taken the rest, until the Third Age's own names come)
// (on its strip south of the Gulf of Lune, Harlindon, between the sea and the Blue Mountains: at -5.4, 48.8 the name
// lay east of the mountains, over Eriador)
WORLD.names.push({ id: "lindon", a: [-8.0, 50.0], en: "Lindon", fr: "le Lindon", kind: "big", era: "lindon" });
WORLD.names.push({ id: "meneltarma", a: [WORLD.numenor[0], WORLD.numenor[1]], en: "the Meneltarma", fr: "le Meneltarma", kind: "place", era: "sa" });
const NAMES = Object.fromEntries(WORLD.names.map((n) => [n.id, n]));
const glowMat = (c, k, soft = 0) => {
  const m = new THREE.MeshBasicNodeMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending });
  const u = uniform(1);
  // (soft: the light thins out to nothing at the sphere's rim, as a glow does; drawn even, a Lamp's halo seen close was
  // a flat pale disc over the land)
  const face = soft ? pow(clamp(dot(normalWorld, normalize(cameraPosition.sub(positionWorld))), 0, 1), soft) : float(1);
  m.colorNode = vec4(vec3(...c).mul(u).mul(k).mul(face), 1);
  m.userData.u = u;
  return m;
};
function lamp(id) {
  const g = new THREE.Group();
  // a pillar of carved stone, faceted like the atlas's pieces: a stepped plinth, a tapered shaft with a band at its
  // waist, and a cup that holds the flame (in the Silmarillion the Lamps stood on pillars higher than any mountain)
  const stone = new THREE.MeshStandardNodeMaterial({ color: 0xd8ccb0, roughness: 0.85, metalness: 0, flatShading: true });
  const gold = new THREE.MeshStandardNodeMaterial({ color: 0xe0b860, roughness: 0.45, metalness: 0.5, flatShading: true,
    emissive: 0x6a4a10 });
  const part = (geo, y, mat = stone) => new THREE.Mesh(geo.translate(0, y, 0), mat);
  const pillar = new THREE.Group();
  pillar.add(
    part(new THREE.CylinderGeometry(0.019, 0.023, 0.008, 6), 0.004),
    part(new THREE.CylinderGeometry(0.014, 0.017, 0.008, 6), 0.012),
    part(new THREE.CylinderGeometry(0.0055, 0.0095, 0.13, 6), 0.081),
    part(new THREE.CylinderGeometry(0.0085, 0.0085, 0.006, 6), 0.07, gold),
    part(new THREE.CylinderGeometry(0.009, 0.007, 0.008, 6), 0.148),
    part(new THREE.CylinderGeometry(0.018, 0.008, 0.012, 8, 1, true), 0.157, gold),
  );
  const flame = new THREE.Mesh(new THREE.SphereGeometry(0.016, 24, 16).translate(0, 0.165, 0), glowMat([1, 0.9, 0.65], 4, 0.5));
  const halo = new THREE.Mesh(new THREE.SphereGeometry(0.04, 24, 16).translate(0, 0.165, 0), glowMat([1, 0.75, 0.4], 0.8, 2.6));
  g.add(pillar, flame, halo);
  // (drawn a third taller: seen over the whole disc, the pillar under the glow was hardly a line)
  g.scale.setScalar(1.35);
  g.userData = { id, flame, halo };
  scene.add(g);
  return g;
}
const LAMPS = [lamp("illuin"), lamp("ormal")];
const treesGlow = new THREE.Mesh(new THREE.SphereGeometry(0.006, 24, 16), glowMat([1, 0.85, 0.55], 1.6));
scene.add(treesGlow);
// the Moon and the Sun: Tilion's island of silver, then Arien's fruit of gold, rise out of the West over the flat world
const vessel = (c, r, k) => {
  // (a soft light: a sprite that falls off from a bright core to nothing)
  const m = new THREE.SpriteNodeMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending });
  const u = uniform(1);
  const d = uv().sub(0.5).length().mul(2);
  const core = smoothstep(0.16, 0.12, d), glow = pow(clamp(float(1).sub(d), 0, 1), 3);
  m.colorNode = vec4(vec3(...c).mul(core.mul(k).add(glow.mul(0.9))).mul(u), 1);
  m.userData.u = u;
  const g = new THREE.Sprite(m);
  g.scale.setScalar(r * 12);
  g.visible = false;
  scene.add(g);
  return g;
};
const MOON = vessel([0.8, 0.88, 1.0], 0.035, 2.2), SUN = vessel([1.0, 0.82, 0.45], 0.05, 3.2);
// Eärendil's star: the Silmaril on his brow, sailing over the sea with the Host of the Valar to the battle at Angband
const STAR = vessel([0.85, 0.95, 1.0], 0.009, 3.4);
// Ungoliant's Unlight: a darkness that swells over Valinor as the Trees die, ragged at its edge, then thins away
const UNLIGHT = (() => {
  // (not depth-tested: as a flat card facing the camera it was cut straight across by the ground; Aman faces us then)
  const m = new THREE.SpriteNodeMaterial({ transparent: true, depthWrite: false, depthTest: false });
  const u = uniform(0);
  const c = uv().sub(0.5);
  const d = c.length().mul(2);
  const rag = mx_fractal_noise_float(vec3(c.mul(5), time.mul(0.25)), 3, 2, 0.5).mul(0.35);
  m.colorNode = vec3(0.015, 0.005, 0.03);
  m.opacityNode = smoothstep(1.0, 0.45, d.add(rag)).mul(u).mul(0.92);
  m.userData.u = u;
  const g = new THREE.Sprite(m);
  g.visible = false;
  g.renderOrder = 5;
  scene.add(g);
  return g;
})();
const SUN_DIR0 = new THREE.Vector3(-0.4, 0.8, 0.45).normalize();
/** Up from beyond the western rim on an arc over the world (u 0 below the rim, 1 high over it). */
function arcAt(u, side) {
  return new THREE.Vector3(-2.3 + 0.55 * u, -0.25 + 0.8 * Math.sin(u * Math.PI / 2), side);
}
// the Straight Road: a lane of light on the sea from the Grey Havens into the West, which runs on straight where the
// bent world falls away under it, out into the dark; an Elven ship sails it. (It was a 2.2-long line shot from Tol
// Eressëa into space, which on screen pointed anywhere: the user, 2026-12-13.)
const ROAD_SEA = [[-4.4, 51.6], [-6.5, 51.3], [-9, 50.9], [-13, 50.4], [-18, 49.8], [-24, 49.2], [-30, 48.6], [-36, 48.0]];
const ROAD_N = 48, ROAD_UP = 14;        // (samples over the sea, and on the straight part)
const road = (() => {
  const m = new THREE.MeshBasicNodeMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide });
  const u = uniform(1);
  const along = uv().y, across = abs(uv().x.sub(0.5)).mul(2);
  // (brightest over the sea, fading out as it leaves the world; soft at its edges)
  m.colorNode = vec4(vec3(0.85, 0.93, 1.0).mul(u).mul(float(1).sub(along).pow(1.2)).mul(float(1).sub(across.mul(across))).mul(1.5), 1);
  m.userData.u = u;
  const n = ROAD_N + ROAD_UP;
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.BufferAttribute(new Float32Array(n * 2 * 3), 3));
  const uvs = new Float32Array(n * 2 * 2);
  for (let i = 0; i < n; i++) { uvs.set([0, i / (n - 1), 1, i / (n - 1)], i * 4); }
  g.setAttribute("uv", new THREE.BufferAttribute(uvs, 2));
  const ix = [];
  for (let i = 0; i < n - 1; i++) ix.push(i * 2, i * 2 + 1, i * 2 + 2, i * 2 + 1, i * 2 + 3, i * 2 + 2);
  g.setIndex(ix);
  const mesh = new THREE.Mesh(g, m);
  mesh.frustumCulled = false;
  scene.add(mesh);
  return mesh;
})();
/** The road's middle line now: over the sea along ROAD_SEA, and on to the world's rim as the eye sees it (where the
 * ground turns edge-on), then straight on along its last direction, off the bent world. (Lifted in mid-ocean, it looked
 * as if it turned up at random; from the rim it reads as what it is: the road runs on straight, the world falls away.) */
function roadLine(S) {
  // (a great circle set off due west from the Havens: on the round world the straightest way over the sea. The sea's
  // surface is a sphere of radius R = 1/m about (0, -R, 0) (flat, R is huge and it is a straight line); the road is
  // walked along it by arc length)
  const p0 = planeA(ROAD_SEA[0]), s0 = at3(p0, S.m, 0.0025);
  const west = new THREE.Vector3().crossVectors(s0.n, northAt(p0, S.m, s0)).normalize();
  const R = 1 / Math.max(S.m, 1e-3), o = new THREE.Vector3(0, -R, 0);
  const r0 = s0.pos.clone().sub(o), axis = new THREE.Vector3().crossVectors(r0, west).normalize();
  const len = 2.4, M = 160, all = [];
  for (let i = 0; i <= M; i++) {
    const v = r0.clone().applyAxisAngle(axis, len * i / M / r0.length());
    all.push({ pos: o.clone().add(v), n: v.clone().normalize() });
  }
  // where it leaves: at the rim as seen (once the world is well bent), else after ~0.35 of its length over the sea
  let cut = Math.round(M * 0.15);
  if (S.m > 0.5) {
    const rim = all.findIndex((q) => q.n.dot(camera.position.clone().sub(q.pos).normalize()) < 0.1);
    if (rim > 4) cut = rim;
  }
  const pts = [];
  for (let i = 0; i < ROAD_N; i++) {
    const f = i / (ROAD_N - 1) * cut, k = Math.min(cut - 1, Math.floor(f)), r = f - k;
    pts.push({ pos: all[k].pos.clone().lerp(all[k + 1].pos, r), n: all[k].n.clone().lerp(all[k + 1].n, r).normalize() });
  }
  const last = pts[pts.length - 1], prev = pts[pts.length - 2];
  const dir = last.pos.clone().sub(prev.pos).normalize();
  for (let i = 1; i <= ROAD_UP; i++) pts.push({ pos: last.pos.clone().addScaledVector(dir, 0.5 * i / ROAD_UP), n: last.n.clone(), up: true });
  return pts;
}
const UP = new THREE.Vector3(0, 1, 0);

// --- the miniatures: Ardacarta's own pieces, each in its part of the story -----------------------------------------
//
// Drawn far larger than life (as on the atlas, where a city is a board-game piece): a piece rises out of the ground
// when its age begins and sinks back when it ends. `at`: a place of Arda's map (id of WORLD.names, or of WORLD.ta for
// Middle-earth, which also follows the Earth once the lands take our shapes); `size`: its longest side in world units
// (the globe's radius is 1); `from`/`to`: the film's seconds.
// (the ground as the film paints it, Númenor's and Middle-earth's: the dioramas' grass is laid in it)
const NUM_GRASS = [0.49, 0.54, 0.18];
/** Where Ungoliant is at film time t: up from the south to the Trees, there while they die, then away north. */
function ungoliantAt(t) {
  const [x, y] = WORLD.trees, k = (a, b) => Math.min(1, Math.max(0, (t - a) / (b - a)));
  const sm = (u) => u * u * (3 - 2 * u);
  // (down from Hyarmentir, "far south of great Taniquetil", where she and Melkor climbed the Pelóri out of Avathar
  // (Silmarillion 8): from the range's western foot below it, ~6 degrees south-east of the Trees in the film; her height
  // is the plain's, so not on the crest itself)
  // (69-70.4 s: the camera is over Valinor from 69.8; walking 68.2-69.6 she reached the Trees before it got there)
  if (t < 70.4) { const u = sm(k(69.0, 70.4)); return [x + 4.0 * (1 - u), y - 1.8 * (1 - u)]; }
  const u = sm(k(71.0, 73.4));
  return [x + 0.8 * u, y + 9 * u];
}
const FLOORLESS = new Set(["carrock", "isenmouthe", "erech", "cair-andros", "rhosgobel", "dale-town", "elvenking-halls", "dol-guldur", "minas-morgul",
  "morannon", "carn-dum", "cirith-ungol", "durthang"]);
const DARK = new Set(["dol-guldur", "minas-morgul", "morannon", "carn-dum", "cirith-ungol", "durthang", "isenmouthe"]);
const PIECES = [
  // (Almaren, the Valar's first dwelling in the Great Lake under the Lamps, made for the film in Blender
  // (tools/blender/almaren.py); destroyed when the Lamps fell)
  { dir: "aman", file: "almaren.glb", name: "almaren", size: 0.085, water: 1.5, from: 17.5, to: 30.9 },
  { dir: "aman", file: "utumno.glb", name: "utumno", size: 0.09, from: 23, to: 62.4 },
  { dir: "aman", file: "two-trees.glb", ll: () => WORLD.trees, size: 0.05, from: 43, to: 71.2 },
  { dir: "aman", file: "two-trees-dead.glb", ll: () => WORLD.trees, size: 0.05, from: 70.6, to: 121 },
  // Ungoliant (Silm ch. 8): she and Melkor come up from Avathar in the south, she drinks the Trees and spews the Unlight,
  // then they flee north towards Araman and the Helcaraxë. Made for the film in Blender (make_creatures.py, from the
  // text only). (Her height is taken once, at the Trees: her road runs on Aman's plain, under the Pelóri)
  { dir: "creatures", file: "ungoliant.glb", ll: () => ungoliantAt(S ? S.t : 0), size: 0.045, rot: Math.PI, from: 68.8, to: 73.4 },
  // (the Elves' cities rise only once the Great Journey has reached Aman, ~67 s: Tirion of the Vanyar and Noldor, then
  // Alqualondë of the Teleri, who came last; before, they stood in Aman before the Elves had even awoken)
  { dir: "aman", file: "tirion.glb", name: "tirion", size: 0.04, from: 66.6, to: 121 },
  // (Valmar east of the Trees, toward the Pelóri: Ezellohar is "before the western gate of Valmar" (Silmarillion 1))
  { dir: "aman", file: "valmar.glb", ll: () => [WORLD.trees[0] + 0.95, WORLD.trees[1] - 0.35], size: 0.04, from: 44, to: 121 },
  { dir: "aman", file: "alqualonde.glb", name: "alqualonde", size: 0.032, from: 67.4, to: 121 },
  // (its rock laid in the white of its snows: Oiolossë, "Everwhite" (Silmarillion 1, 3); the atlas's dark rock texture
  // read in the film's night under the Trees as a black cone)
  { dir: "aman", file: "ilmarin.glb", name: "taniquetil", size: 0.036, recolor: { free_rock: [0.78, 0.8, 0.85] }, from: 45, to: 121 },
  // (the Teleri's swan-ships that Fëanor took and burned at Losgar, on the shore of the Firth of Drengist (Silm ch. 9):
  // the atlas's Elven ship, charred, under the fire)
  ...[[-0.14, 0.02, 0.4], [-0.26, -0.12, 2.1], [-0.08, -0.16, 1.2]].map(([x, y, rot]) => ({ dir: "creatures", file: "ship-elven.glb",
    at: "losgar", off: [x, y], size: 0.012, rot, tint: [0.32, 0.24, 0.2], from: 72.4, to: 77.8 })),
  { dir: "aman", file: "cuivienen.glb", name: "cuivienen", size: 0.054, from: 55.5, to: 82 },
  // (Angband stands on the land at the mountains' foot, not on their crests: set on the highest point near it, it floated
  // over the Iron Mountains)
  // (Ancalagon the Black over Thangorodrim in the War of Wrath, till Eärendil casts him down: the atlas's dragon,
  // darkened; Silm ch. 24)
  // (wheeling about the towers with Eärendil after him, drawn as large as the fortress: at 0.026, near black on the
  // dark sky of the battle, no one saw him; `anc`: he comes down on Thangorodrim as ancF goes to 1)
  { dir: "creatures", file: "smaug.glb", name: "angband", off: [0.25, -0.3], fly: 0.024, size: 0.06, rot: 2.2, tint: [0.22, 0.18, 0.18],
    circle: [0.9, 8, 0], anc: true, from: 96.2, to: 99.6 },
  { dir: "first-age", file: "thangorodrim.glb", name: "angband", size: 0.063, from: 74, to: 103, sink: "bel", low: true },
  // (their wooded hills, Doriath's and Taur-en-Faroth's, in a plain green: the atlas's turf, near black from the film's
  // height, stood as two dark helmets on Beleriand)
  { dir: "beleriand", file: "menegroth.glb", name: "menegroth", size: 0.029, from: 82, to: 103, sink: "bel", recolor: { free_turf: [0.22, 0.38, 0.13] }, gto: ["ruin", 10.3] },
  { dir: "beleriand", file: "gondolin.glb", name: "gondolin", size: 0.029, from: 82.5, to: 103, sink: "bel", gto: ["ruin", 12.4] },
  { dir: "beleriand", file: "nargothrond.glb", name: "nargothrond", size: 0.025, from: 83, to: 103, sink: "bel", recolor: { free_turf: [0.22, 0.38, 0.13] }, gto: ["ruin", 8.4] },
  // (Armenelos stands beside the Meneltarma, a little east of its true place: the pieces are drawn far larger than life,
  // and at its own place, 50 km from the mountain, the mountain's slopes buried it)
  { dir: "numenor", file: "meneltarma.glb", ll: () => WORLD.numenor, size: 0.06, cut: 1, bury: 0.075, recolor: { free_rock: [0.5, 0.49, 0.46] }, from: 107, to: 122, sink: "num", late: 0.5, grass: [0.66, 0.77, 0.23] },
  { dir: "numenor", file: "armenelos.glb", name: "armenelos", off: [1.0, -1.0], size: 0.027, from: 108, to: 122, sink: "num", lawn: 45 },
  // (its hillside paint laid in the island's grass: the slope the town climbs stood as a pale plate on the film's land)
  { dir: "numenor", file: "andunie.glb", name: "andunie", size: 0.022, from: 108.5, to: 122, sink: "num", grass: NUM_GRASS, ground: 20,
    recolor: { free_paint: NUM_GRASS } },
  // (the Third Age's pieces drawn larger than the older ones: Middle-earth is seen from farther, the globe whole, and
  // at the old sizes Minas Tirith hid under its own dot)
  { dir: "free", file: "hobbiton.glb", ta: "the-shire", size: 0.029, meadow: 0.08, from: 139, to: 157 },
  { dir: "free", file: "rivendell.glb", ta: "rivendell", size: 0.029, from: 139.3, to: 157 },
  // (without its Mount Mindolluin: the ground has the White Mountains now, and at this scale the model's own mountain
  // was a great brown cake over Osgiliath and the Anduin)
  { dir: "free", file: "minas-tirith.glb", ta: "minas-tirith", size: 0.034, from: 139.6, to: 157 },
  // (Orodruin without its plain of ash, `cut`, and a little taller: from the film's height it read as a dark disc.
  // Barad-dûr without its round plate of ash)
  { dir: "shadow", file: "orodruin.glb", ta: "mount-doom", size: 0.024, cut: 560, tall: 2.6, from: 139.9, to: 157 },
    // (Barad-dûr smaller than the mountain: at 0.032 the tower dwarfed Orodruin, which stood beside it as a low dome)
  { dir: "free", file: "barad-dur.glb", ta: "mount-doom", off: [1.3, 0.35], size: 0.024, lift: 2.6, ground: 6, from: 140.1, to: 157 },
  { dir: "free", file: "orthanc-isengard.glb", ta: "isengard", size: 0.026, from: 140.3, to: 157 },
  // (`bury`: how far a piece goes into the ground, of its size: Dol Amroth's headland, made to sit in the atlas's
  // carved coast, stood on the film's as a green block)
  // (Edoras a little north of its point, out on the plain at the mountains' foot: at its point, drawn this large, it
  // climbed the White Mountains' crest)
  { dir: "free", file: "edoras.glb", ta: "edoras", off: [0.1, 0.3], size: 0.026, from: 140.5, to: 157 },
  { dir: "shadow", file: "erebor-gate.glb", ta: "erebor", size: 0.032, from: 140.7, to: 157 },
  { dir: "free", file: "caras-galadhon.glb", ta: "lothlorien", size: 0.026, from: 140.9, to: 157 },
  // (its diorama reaches far out over its own sea: centred on that, the castle stood off the shore in the film's water)
  { dir: "free", file: "dol-amroth.glb", ta: "dol-amroth", off: [0, 0.3], size: 0.026, bury: 0.08, from: 141.1, to: 157 },
  // (without its heath: a dark box of hills behind the town, read from afar as a slab under the piece)
  { dir: "free", file: "umbar.glb", ta: "umbar", size: 0.026, from: 141.3, to: 157, dropMat: ["free_grass"] },
  // (the Argonath at the head of Nen Hithoel, placed by the atlas's own point carried by the West's laying, from Minas
  // Tirith; without the gorge its model carries, which stood as a black block on the film's ground)
  { dir: "shadow", file: "argonath.glb", ta: "minas-tirith", off: [-2.84, 2.09], size: 0.016, dropMat: ["mountain_rock", "water"], from: 142.1, to: 157 },
  // the atlas's beasts and ships (models/creatures, as its herds draw them), larger than life like its pieces: the
  // horses of the Mark at grass in Rohan, mûmakil in the far South, the Corsairs' ships off Umbar, eagles over the Misty
  // Mountains. (Standing, not walking: the atlas walks them in its own shader)
  ...[["horse-bay", "rohan", [0.7, 0.1]], ["horse-grey", "rohan", [1.0, -0.2]], ["horse-chestnut", "rohan", [1.3, 0.25]],
    ["horse-black", "rohan", [0.9, 0.45]], ["horse-bay", "rohan", [1.5, -0.1]],
    ["mumak", "harad", [-1.5, 0.6]], ["mumak", "harad", [0.4, -0.5]], ["mumak", "harad", [1.6, 0.9]],
    ["ship-corsair", "umbar", [-1.3, 1.3]], ["ship-corsair", "umbar", [-2.2, 1.0]],
    ["eagle", "rivendell", [0.6, 1.8], 0.014], ["eagle", "rivendell", [1.3, 0.4], 0.016]]
    .map(([f, ta, off, fly], i) => ({ dir: "creatures", file: `${f}.glb`, ta, off, fly,
      size: f === "mumak" ? 0.009 : f.startsWith("ship") ? 0.01 : f === "eagle" ? 0.011 : 0.0042,
      rot: f === "eagle" ? 0 : i * 2.39, circle: f === "eagle" ? [0.7, 16, i * 3] : undefined, wake: f.startsWith("ship"),
      from: 143 + i * 0.12, to: 157 })),
  // the Eagles of Manwë, who kept watch from the Meneltarma (Akallabêth), and Thorondor's from the Crissaegrim above
  // Gondolin, the peaks south of the city (Silmarillion 13, 23), wheeling
  ...[0, 1, 2].map((i) => ({ dir: "creatures", file: "eagle.glb", ll: () => WORLD.numenor, fly: 0.02 + i * 0.004, size: 0.011,
    circle: [0.55 + i * 0.25, 14 + i * 3, i * 2.1], from: 108.6 + i * 0.3, to: 116.6 })),
  ...[0, 1].map((i) => ({ dir: "creatures", file: "eagle.glb", name: "gondolin", off: [0.1, -0.55], fly: 0.016 + i * 0.004,
    size: 0.011, circle: [0.45 + i * 0.3, 13 + i * 4, i * 2.6], from: 84.5 + i * 0.3, to: 99, gto: ["ruin", 12.4] })),
  // (an Ent in Fangorn, and the Nazgûl's fell beasts wheeling over Mordor in the War of the Ring)
  { dir: "creatures", file: "ent.glb", at: "fangorn", size: 0.0075, rot: 0.6, from: 144.2, to: 157 },
  ...[[[0.6, 0.9], 0.02], [[1.9, -0.4], 0.026]].map(([off, fly], i) => ({ dir: "creatures", file: "fellbeast.glb", ta: "mount-doom",
    off, fly, size: 0.012, circle: [0.6 + i * 0.3, 18 + i * 5, i * 2.8], from: 144.4 + i * 0.2, to: 157 })),
  // the lesser pieces, smaller, rising after the great ones (`at`: WORLD.places, from the atlas's own place layers)
  // (not Helm's Deep, Moria's gate or Dunharrow: the atlas's models carry the cliffs and dales they stand
  // in, which the atlas's own terrain hides and the film's does not: here they stood as black blocks and square tiles)
  ...[["free", "grey-havens", "grey-havens", 0.022], ["free", "bree", "bree", 0.016],
    ["free", "osgiliath", "osgiliath-ruins", 0.018], ["free", "pelargir", "pelargir", 0.019], ["free", "lake-town", "lake-town", 0.017],
    ["free", "elvenking-halls", "elvenking-halls", 0.019], ["free", "dol-guldur", "dol-guldur", 0.021],
    ["free", "minas-morgul", "minas-morgul", 0.018],
    ["free", "morannon", "morannon", 0.02], ["free", "weathertop", "weathertop", 0.015],
    ["free", "fornost", "fornost", 0.017], ["free", "beorns-hall", "beorns-hall", 0.015], ["shadow", "iron-hills-hall", "iron-hills", 0.018],
    ["free", "white-towers", "white-towers", 0.014],
    // (and more of the atlas's Third Age: Carn Dûm of Angmar, Dale under Erebor, Cirith Ungol's tower, Radagast's
    // Rhosgobel, Cair Andros in the Anduin, the Carrock, Durthang and the Isenmouthe in Mordor, the Stone of Erech,
    // Annúminas by Lake Evendim; not the Last Bridge or the Ford of Bruinen: their models carry their own raised banks
    // and river, which stood as squares on the film's ground)
    ["free", "carn-dum", "carn-dum", 0.017], ["free", "dale-town", "dale", 0.015], ["free", "cirith-ungol", "cirith-ungol", 0.013],
    ["free", "rhosgobel", "rhosgobel", 0.012], ["free", "cair-andros", "cair-andros", 0.013], ["free", "carrock", "carrock", 0.011],
    ["free", "durthang", "durthang", 0.014], ["free", "isenmouthe", "isenmouthe", 0.013], ["free", "erech", "erech", 0.011],
    ["free", "annuminas", "annuminas", 0.017]]
    .map(([dir, f, at, size], i) => ({ dir, file: `${f}.glb`, at, size, from: f === "grey-havens" ? 104.5 : 141.6 + i * 0.15, to: 157,
      // (the Elvenking's hill without its square of painted forest floor, which showed as a tile in Mirkwood)
      lift: DARK.has(f) ? 2.6 : undefined,
      // (the lesser ones without their floor: the bridges and fords stood on squares of grass with a block of river)
      ground: FLOORLESS.has(f) ? 6 : undefined })),
  // (not Nogrod or Belegost: the atlas's are blocks of mountain with a door, which the atlas's own range hides; the
  // havens without their square of grass, which showed as tiles)
  ...[["himring", 0.019], ["barad-eithel", 0.018], ["eglarest", 0.018], ["brithombar", 0.017],
    ["tol-sirion", 0.016], ["vinyamar", 0.017], ["eithel-ivrin", 0.014],
    // (and the Edain's and Doriath's: Hírilorn, Lúthien's beech in Neldoreth; Hador's hall in Dor-lómin; the Haladin's
    // stockade in Brethil; Bëor's Ladros in Dorthonion; Finrod's tower of Barad Nimras over the sea)
    ["hirilorn", 0.014], ["house-of-hador", 0.016], ["haladin", 0.015], ["ladros", 0.015], ["barad-nimras", 0.009],
    // (and Amon Ethir, Finrod's Hill of Spies before Nargothrond; Mîm's house on Amon Rûdh, where Túrin's outlaws hid;
    // Haudh-en-Arwen, the Lady's Mound of Haleth in Brethil; Sarn Athrad, the Dwarves' stony ford over the Gelion)
    ["amon-ethir", 0.011], ["bar-en-danwedh", 0.012], ["haudh-en-arwen", 0.01], ["sarn-athrad", 0.011]]
    .map(([f, size], i) => ({ dir: "beleriand", file: `${f}.glb`, at: f, size, from: 83.3 + i * 0.2, to: 103, sink: "bel",
      // (the havens, Hírilorn and Barad Nimras without their grass, the Edain's halls without their turf: squares and
      // discs on the film's ground; Barad Nimras without its cape too, a raised block on the shore)
      dropMat: ["eglarest", "brithombar", "vinyamar", "hirilorn", "barad-nimras"].includes(f) ? ["free_grass"]
        : ["house-of-hador", "haladin", "ladros"].includes(f) ? ["free_turf"] : undefined,
      ground: f === "barad-nimras" ? 60 : undefined,
      // (in the ruin of Beleriand: Dorthonion overrun in the Dagor Bragollach, 455; the havens of the Falas and Barad
      // Nimras cast down after the Nirnaeth, 473: Silmarillion 18, 20)
      gto: { ladros: ["ruin", 4.6], eglarest: ["ruin", 8.8], brithombar: ["ruin", 8.8], "barad-nimras": ["ruin", 8.8] }[f] })),
  ...[["romenna", 0.023], ["eldalonde", 0.021], ["emerie", 0.02], ["tower-of-meneldur", 0.018], ["nindamos", 0.019], ["hyarastorni", 0.019]]
    // (without their floors, `ground`: each stood on a raised square of the atlas's paint, Eldalondë's two blocks)
    .map(([f, size], i) => ({ dir: "numenor", file: `${f}.glb`, at: f, size, from: 109 + i * 0.2, to: 122, sink: "num", grass: NUM_GRASS, ground: { eldalonde: 22, emerie: 20, hyarastorni: 14, romenna: 60, nindamos: 22 }[f] || 12 })),
  // the Second Age in Middle-earth, while the camera passes over Lindon to Númenor: Ost-in-Edhil, the Elven-smiths' city
  // of Eregion (Second Age 750 to its sack by Sauron in 1697, the age laid evenly over its chapter); the Grey Havens
  // stand from the start of the age (above)
  { dir: "numenor", file: "ost-in-edhil.glb", at: "ost-in-edhil", size: 0.022, from: 105.3, to: 110.9 },
  // (Formenos, Fëanor's fortress of his exile, only just before the Darkening)
  // (the Valar's other dwellings in Valinor once they left Almaren: Lórien's isle of Lórellin, Aulë's mansions, Nienna's
  // halls in the far west; Ingwë's house once the Vanyar have come, Celeborn the White Tree of Tol Eressëa once the
  // Teleri have; the Doom of Mandos on Araman's shore only for the Flight of the Noldor, which comes after it. Not
  // Ungoliant's ravine: the atlas's model is a block of cliffs, which stood on the film's Avathar as a black square)
  ...[["formenos", 0.032, 68], ["halls-of-mandos", 0.03, 45.5], ["mahanaxar", 0.028, 45.8], ["lorellin", 0.026, 46.1],
    ["mansions-of-aule", 0.03, 46.4], ["halls-of-nienna", 0.026, 46.7], ["house-of-ingwe", 0.026, 67, 121],
    ["white-tree-of-eressea", 0.018, 67.8, 121], ["doom-of-mandos", 0.02, 71.4, 76]]
    // (Lórellin's lake taken out of its model, like Almaren's: it stood on the land as a raised blue plate; laid flat
    // at the piece's foot instead, its shores left a ring of white teeth)
    .map(([f, size, from, to]) => ({ dir: "aman", file: `${f}.glb`, at: f, size, from, to: to || 121,
      water: f === "lorellin" ? 9999 : undefined })),
];
const ANCALAGON = PIECES.find((e) => e.anc);
// (a building set off its point moves its name with it; a beast does not: Gondolin's name went south to where its
// eagles wheel, onto Beleriand's own name, and was left out, and Angband's followed its dragon)
const PIECE_OFF = Object.fromEntries(PIECES.filter((e) => e.name && e.off && e.dir !== "creatures").map((e) => [e.name, e.off]));
const pieceUrl = (e) => (e.dir === "creatures" ? new URL(`../assets/models/creatures/${e.file}`, import.meta.url)
  : new URL(`../assets/models/map/${e.dir}/${e.file}`, import.meta.url)).href;
const piecesRoot = new THREE.Group();
scene.add(piecesRoot);
const sunLight = new THREE.DirectionalLight(0xfff2dc, 0);
const skyLight = new THREE.HemisphereLight(0xc8d8ff, 0x3a3020, 1);
const lampLights = [0, 1].map(() => new THREE.PointLight(0xffdca0, 0, 0.9, 1));     // (reaching Almaren, between them)
const treesLight = new THREE.PointLight(0xfff0c0, 0, 0.3, 1);
scene.add(sunLight, sunLight.target, skyLight, treesLight, ...lampLights);
/** The atlas's pieces stand on tiles of ground made to sit in its painted land. Here they read as squares and discs
 * pasted on the map (Andúnië's a grey square, Angband's a floating slab, the Meneltarma's a green disc over Armenelos):
 * the low triangles of every piece are taken away, and what is built stands on the film's own ground. */
/** The box of what a piece still draws (its triangles' corners: a cut leaves the unused points in the buffers). */
function usedBox(obj) {
  const box = new THREE.Box3(), v = new THREE.Vector3();
  obj.updateMatrixWorld(true);
  obj.traverse((o) => {
    if (!o.isMesh) return;
    const pos = o.geometry.attributes.position, ix = o.geometry.index;
    const n = ix ? ix.count : pos.count;
    for (let i = 0; i < n; i++) box.expandByPoint(v.fromBufferAttribute(pos, ix ? ix.getX(i) : i).applyMatrix4(o.matrixWorld));
  });
  return box;
}
function stripBase(obj, box, cutAt) {
  const big = box ? Math.max(box.max.x - box.min.x, box.max.y - box.min.y, box.max.z - box.min.z) : 0;
  const top = box ? box.min.y + 0.035 * big : cutAt;
  obj.updateMatrixWorld(true);
  const a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3();
  obj.traverse((o) => {
    if (!o.isMesh || !o.geometry.index) return;
    const g = o.geometry, pos = g.attributes.position, ix = g.index.array, keep = [];
    for (let i = 0; i < ix.length; i += 3) {
      a.fromBufferAttribute(pos, ix[i]).applyMatrix4(o.matrixWorld);
      b.fromBufferAttribute(pos, ix[i + 1]).applyMatrix4(o.matrixWorld);
      c.fromBufferAttribute(pos, ix[i + 2]).applyMatrix4(o.matrixWorld);
      const low = a.y < top && b.y < top && c.y < top;
      // (all that lies wholly below ~3.5% of the piece's size: the tile, its bevelled edge and its sides; the Meneltarma
      // kept a dark ring of them round its foot)
      if (!low) keep.push(ix[i], ix[i + 1], ix[i + 2]);
    }
    g.setIndex(keep);
  });
}
/** Takes out of a painted mesh its green triangles lying below `yMax` (model units): a diorama's lawn; or, `water`,
 * its flat blue ones: the lake a piece brings round it, where the film has its own. */
const GROUND_MATS = new Set(["free_paint", "free_grass", "map_paint", "map_grass"]);
function dropLawn(mesh, yMax, water = false) {
  const g0 = mesh.geometry, g = g0.index ? g0.toNonIndexed() : g0;
  const p = g.attributes.position, c = g.attributes.color;
  if (!c) return;
  const keep = [];
  for (let t = 0; t < p.count; t += 3) {
    let lawn = true;
    for (let k = t; k < t + 3 && lawn; k++) {
      const r = c.getX(k), gr = c.getY(k), b = c.getZ(k);
      // (water: flat blue, or the dark lake bed under it)
      lawn = p.getY(k) < yMax && (water === "any" || (water ? b > r * 1.6 || r + gr + b < 0.6 : gr > r * 1.15 && gr > b * 1.15));
    }
    if (!lawn) keep.push(t);
  }
  const out = new THREE.BufferGeometry();
  for (const [name, at] of Object.entries(g.attributes)) {
    const n = at.itemSize, src = at.array, dst = new src.constructor(keep.length * 3 * n);
    keep.forEach((t, j) => dst.set(src.subarray(t * n, (t + 3) * n), j * 3 * n));
    out.setAttribute(name, new THREE.BufferAttribute(dst, n, at.normalized));
  }
  mesh.geometry = out;
}
/** The atlas's meadow green in a piece's paint (docs/MINIATURES.md: about 0.29, 0.325, 0.05) made the film's own grass. */
function meadowPaint(mesh, lift, from = 0.19) {
  const c = mesh.geometry.attributes.color;
  if (!c) return;
  for (let i = 0; i < c.count; i++) {
    const r = c.getX(i), g = c.getY(i), b = c.getZ(i);
    if (g > from && g > r * 1.02 && r > g * 0.55 && b < g * 0.45) c.setXYZ(i, ...NUM_GRASS.map((v) => (v * 1.7) / lift));   // (the paint's own texture takes a good third of the light)
  }
  c.needsUpdate = true;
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
        // (Mordor's ash, near black in the atlas's close view: seen from this far it reads as a hole in the map; it is
        // lifted toward the ash-brown of the land around it)
        if (/^(ash_rock|dark_rock|shadow_basalt)$/.test(o.material?.name || "") && o.material.color) {
          o.material.color.multiplyScalar(2.6);
          o.material.emissive?.setHex(0x1c140e);
        }
      });
      // (the atlas throws sunlight back off the ground onto its pieces' walls (settlements.js, sky-cycle.js) and the film
      // does not: their painted colours, mixed for the atlas, are lifted here, the Shadow's black stone the most)
      if (e.dir !== "creatures") obj.traverse((o) => {
        if (!o.isMesh || !/^free_/.test(o.material?.name || "") || o.material.name === "free_glow" || o.userData.lifted) return;
        o.material = o.material.clone(); o.userData.lifted = true;
        const k = e.lift ?? (o.material.name === "free_white_stone" ? 2.5 : 1.9);
        o.material.color.multiplyScalar(k);
        if (o.material.name === "free_paint" && !e.recolor?.free_paint) meadowPaint(o, k, e.meadow);
      });
      // (`tint`: every colour of the model times this, Ancalagon black where the atlas's Smaug is red-gold)
      if (e.tint) obj.traverse((o) => { if (o.isMesh && o.material?.color) { o.material = o.material.clone(); o.material.color.multiply(new THREE.Color(...e.tint)); } });
      // (parts of a model the film leaves out, by their order in it)
      if (e.drop) {
        const ms = [];
        obj.traverse((o) => { if (o.isMesh) ms.push(o); });
        for (const i of e.drop) ms[i]?.removeFromParent();
      }
      // (or by their material: a diorama's own ground, its tile and backdrop)
      // (Aman's pieces without their grass: in the film's pale Valinor, by night and by the Trees' light alike, its
      // discs showed as lawns laid round every hall, and the White Tree's floated on the sea off Tol Eressëa)
      const dropM = [...(e.dropMat || []), ...(e.dir === "aman" ? ["free_grass"] : [])];
      if (dropM.length) {
        const ms = [];
        obj.traverse((o) => { if (o.isMesh && dropM.includes(o.material?.name)) ms.push(o); });
        for (const o of ms) o.removeFromParent();
      }
      // (a diorama's grass, painted for the atlas's green: laid in the film's own ground colour instead)
      // (every piece's, by default: its dark green disc showed as a flat lawn round Caras Galadhon, Hobbiton, Edoras)
      if (e.grass !== false) obj.traverse((o) => {
        // (one colour, not times the model's own: its vertex colours differ from piece to piece, and Ost-in-Edhil's
        // stayed a dark disc)
        if (o.isMesh && o.material?.name === "free_grass") {
          o.material.map = null; o.material.vertexColors = false; o.material.color.setRGB(...(e.grass || NUM_GRASS)); o.material.needsUpdate = true;
        }
      });
      // (`recolor`: a material laid in one plain colour, its texture dropped: the Meneltarma's rock texture, near white
      // in the atlas's light, read in the film's as brown blocks over the mountain)
      if (e.recolor) obj.traverse((o) => {
        const c = o.isMesh && e.recolor[o.material?.name];
        if (c) { o.material = o.material.clone(); o.material.map = null; o.material.vertexColors = false; o.material.color.setRGB(...c); o.material.needsUpdate = true; }
      });
      // (a city's lawns and green ground in its painted mesh, below `lawn` model units: taken out, the buildings stand
      // on the film's own land)
      if (e.lawn) obj.traverse((o) => { if (o.isMesh && o.material?.name === "free_paint") dropLawn(o, e.lawn); });
      if (e.water) obj.traverse((o) => { if (o.isMesh && o.material?.name === "free_paint") dropLawn(o, e.water, true); });
      // (`ground`: all its painted ground below this height, whatever its colour: Hírilorn's square of sand)
      // (`ground`: the diorama's own floor taken out, the triangles of its paint and grass below that height, whatever
      // their colour: on the film's ground it showed as a square tile under the piece)
      if (e.ground) obj.traverse((o) => { if (o.isMesh && GROUND_MATS.has(o.material?.name)) dropLawn(o, e.ground, "any"); });
      // (`cut`: all lying wholly below this height, in the model's metres, taken away before the piece is measured:
      // Orodruin's plain of ash, 8 km across round a cone 1.4 km high, read from the film's height as a dark disc)
      if (e.cut) stripBase(obj, null, e.cut);
      const box = e.cut ? usedBox(obj) : new THREE.Box3().setFromObject(obj), size = box.getSize(new THREE.Vector3());
      if (e.dir !== "creatures") stripBase(obj, box);
      const k = e.size / Math.max(size.x, size.y, size.z, 1e-6);
      const c = box.getCenter(new THREE.Vector3());
      obj.position.set(-c.x, -box.min.y, -c.z);     // (its foot on the ground, centred)
      // (`wake`: a ship under way leaves a pale furrow behind its stern: the Corsairs' black sails, seen from above
      // without it, read as crows over the sea)
      if (e.wake) {
        const L = size.z * 1.7, w0 = size.x * 0.25, w1 = size.x * 0.6, z0 = box.min.z + size.z * 0.15, y = box.min.y + size.y * 0.09;
        const g = new THREE.BufferGeometry();
        g.setAttribute("position", new THREE.Float32BufferAttribute([-w0, y, z0, w0, y, z0, w1, y, z0 - L, -w1, y, z0 - L], 3));
        g.setAttribute("color", new THREE.Float32BufferAttribute([1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0], 3));
        g.setIndex([0, 1, 2, 0, 2, 3]);
        const m = new THREE.MeshBasicNodeMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide });
        m.colorNode = vec3(0.86, 0.93, 0.95);
        m.opacityNode = attribute("color", "vec3").x.mul(0.5);
        obj.add(new THREE.Mesh(g, m));
      }
      const holder = new THREE.Group(), inner = new THREE.Group();
      inner.scale.set(k, k * (e.tall || 1), k);
      inner.add(obj);
      holder.add(inner);
      holder.visible = false;
      piecesRoot.add(holder);
      e.holder = holder;
    } catch (err) { console.warn("piece", e.file, err); }
  }
}
const piecesLoaded = loadPieces();
// the Elven ship that sails the Straight Road (the atlas's own, its bow along +z once turned)
let roadShip = null, vingilot = null;
// the ships at the head of the voyages by sea (the atlas's own: Elven for the Host of the Valar and the last Elves, the
// atlas's great ship for Ar-Pharazôn's fleet and Elendil's), by journey; each sails only the sea part of its way
const SAILERS = {};
const SEA_PART = { wrath: 0.87, west: 1, fleet: 1, flee: 1 };   // (the Host lands on the Falas at 0.87 of its way)
sharedLoader().loadAsync(new URL("../assets/models/creatures/ship-ship.glb", import.meta.url).href).then((g) => {
  const obj = g.scene, box = new THREE.Box3().setFromObject(obj), size = box.getSize(new THREE.Vector3());
  const c = box.getCenter(new THREE.Vector3());
  obj.position.set(-c.x, -box.min.y, -c.z);
  const inner = new THREE.Group();
  inner.add(obj);
  if (size.x > size.z) inner.rotation.y = Math.PI / 2;
  // (0.038: at 0.05 Elendil's nine round the sinking island were each a third of its size, and read as a scatter)
  const SHIP = 0.038;
  inner.scale.setScalar(SHIP / Math.max(size.x, size.y, size.z));
  // (not one ship but the fleets of the text: Ar-Pharazôn's "like an archipelago of a thousand isles", drawn as a wedge of
  // fifteen; Elendil's nine, four for Elendil, three for Isildur, two for Anárion (Akallabêth). Rows behind the head,
  // in ship lengths of SHIP)
  const FORM = {
    fleet: [[0, 0], [-1, -1.5], [1, -1.4], [-2, -3], [0, -2.9], [2, -3.1], [-3, -4.4], [-1, -4.5], [1, -4.3], [3, -4.6],
      [-2.5, -6], [-0.5, -5.9], [1.5, -6.1], [-1.5, -7.4], [0.6, -7.5]],
    flee: [[0, 0], [-0.9, -1.2], [0.9, -1.3], [0, -2.4], [-2.2, -3.6], [-1.3, -4.7], [-2.9, -4.9], [1.9, -3.9], [2.6, -5.1]],
  };
  for (const key of ["fleet", "flee"]) {
    const s = new THREE.Group();
    FORM[key].forEach(([x, z], i) => {
      const one = inner.clone();
      one.position.set(x * SHIP * 0.9, 0, z * SHIP * 0.8);
      one.rotation.y += (((i * 37) % 11) - 5) * 0.012;
      s.add(one);
    });
    s.visible = false; scene.add(s); SAILERS[key] = s;
  }
}).catch((err) => console.warn("ship", err));
/** A ship at the head of a voyage by sea (prog: how far along, as journey() draws it). */
// The companies on the march: the atlas's own board-game figures (atlas/travel.js), a little column walking behind the
// head of the way as it is drawn. The Great Journey: Oromë on Nahar before the Vanyar, the Noldor and the Teleri, with
// Ingwë, Finwë and Elwë (Silmarillion 3); Fingolfin's host over the Grinding Ice, in the blues and silver the atlas gives
// his people (ch. 9); Frodo and Sam, cloaked in Lórien's grey, to Mount Doom.
let S_last = { dist: 1 };
const FINGOLFIN = figure("elf", 0x2e4a8a, 0xe6c860, { name: "Fingolfin", coat: 0xc8ccd4, p: ["sword"], tall: 1.1 });
const MARCHERS = {
  great: { list: [COMPANIES["vanyar-orome"][0], ...COMPANIES.vanyar.slice(0, 3), ...COMPANIES.noldor.slice(0, 3), ...COMPANIES.teleri.slice(0, 3)],
    land: 10 },
  fingolfin: { list: [FINGOLFIN, ...COMPANIES["noldor-host"].filter((_, k) => k >= 4).slice(0, 6)] },
  ring: { list: COMPANIES["frodo-sam-two"], small: true },
};
{
  // (legs and arms swing about hip and shoulder, as on the atlas: its `swing` attribute, here on the clock)
  const mat = new THREE.MeshStandardNodeMaterial({ vertexColors: true, flatShading: true, roughness: 0.8, side: THREE.DoubleSide });
  const sw = attribute("swing", "vec2"), g = positionGeometry, a = sin(time.mul(7)).mul(sw.x), ca = cos(a), sa = sin(a), dy = g.y.sub(sw.y);
  mat.positionNode = vec3(g.x, sw.y.add(dy.mul(ca)).sub(g.z.mul(sa)), dy.mul(sa).add(g.z.mul(ca)));
  const still = (geo) => { if (!geo.attributes.swing) geo.setAttribute("swing", new THREE.BufferAttribute(new Float32Array(geo.attributes.position.count * 2), 2)); return geo; };
  for (const c of Object.values(MARCHERS)) {
    c.figs = c.list.map((m) => {
      const o = new THREE.Group(), f = new THREE.Mesh(walkerGeometry(m), mat);
      if (m.mount) {
        const hs = 1 + ((m.tall || 1) - 1) * 0.7, horse = new THREE.Mesh(still(horseGeometry(m.mount)), mat);
        horse.scale.setScalar(hs); o.add(horse);
        f.position.set(0, 0.82 * hs, -0.05); f.scale.setScalar(0.85);
      }
      o.add(f); o.visible = false;
      scene.add(o);
      return o;
    });
  }
}
// Ulmo's island: past the shore of Beleriand the Elves go on over the sea standing on an island, as the Silmarillion
// tells (ch. 5: Ulmo uprooted an isle that stood alone in the midst of the sea and drew it west, the Vanyar and the
// Noldor on it). Faceted as the atlas's pieces are: a green top with a hill, grey rock sides, a root under the water.
const ISLE = (() => {
  const g = new THREE.CylinderGeometry(1, 0.62, 0.42, 11, 2).toNonIndexed();
  const pos = g.attributes.position, col = new Float32Array(pos.count * 3);
  const rnd = (x, z) => { const v = Math.sin(x * 12.9898 + z * 78.233) * 43758.5453; return v - Math.floor(v); };
  for (let i = 0; i < pos.count; i++) {
    const x = pos.getX(i), y = pos.getY(i), z = pos.getZ(i), r = Math.hypot(x, z);
    // (a ragged rim and a hill a little off the middle)
    const k = 0.82 + 0.3 * rnd(Math.round(x * 50), Math.round(z * 50));
    pos.setX(i, x * (y > 0.1 ? k : 1)); pos.setZ(i, z * (y > 0.1 ? k : 1));
    if (y > 0.2) pos.setY(i, y + 0.42 * Math.max(0, 1 - Math.hypot(x - 0.2, z + 0.1) / 0.75));
  }
  g.computeVertexNormals();
  for (let i = 0; i < pos.count; i += 3) {
    const top = (pos.getY(i) + pos.getY(i + 1) + pos.getY(i + 2)) / 3 > 0.2 && g.attributes.normal.getY(i) > 0.35;
    const c = top ? [0.36, 0.55, 0.24] : [0.46, 0.44, 0.40];
    const v = 0.9 + 0.2 * rnd(i, 3.1);
    for (let j = 0; j < 3; j++) { col[(i + j) * 3] = c[0] * v; col[(i + j) * 3 + 1] = c[1] * v; col[(i + j) * 3 + 2] = c[2] * v; }
  }
  g.setAttribute("color", new THREE.BufferAttribute(col, 3));
  const m = new THREE.Mesh(g, new THREE.MeshStandardNodeMaterial({ vertexColors: true, flatShading: true, roughness: 0.9 }));
  m.visible = false;
  scene.add(m);
  return m;
})();
/** A company marching at the head of its way (`prog` of it drawn), each figure a little behind the one before. */
function march(key, pts, prog, alpha, m) {
  const c = MARCHERS[key];
  if (!c?.figs) return;
  const len = [0];
  for (let i = 1; i < pts.length; i++) len.push(len[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]));
  const L = len[len.length - 1], landEnd = c.land ? len[c.land] / L : 1;
  const at = (f) => {
    const l = clamp01(f) * L;
    let i = 1;
    while (i < len.length - 1 && len[i] < l) i++;
    const r = (l - len[i - 1]) / Math.max(len[i] - len[i - 1], 1e-9);
    return [lerp(pts[i - 1][0], pts[i][0], r), lerp(pts[i - 1][1], pts[i][1], r)];
  };
  // (on land only, and not once arrived; small and close together, as the column is drawn larger than life)
  const show = alpha > 0.05 && prog > 0.004 && prog < Math.min(landEnd, 0.995);
  const zs = clamp01(Math.pow(S_last.dist * user.zoom / 0.22, 0.7), 0.5, 1);
  const size = (c.small ? 0.014 : 0.019) * zs * smooth(clamp01(alpha)), gap = 0.55 / L;
  // (over the sea, the Great Journey's head rides Ulmo's island, a few of the column standing on it)
  if (key === "great") {
    const isle = alpha > 0.05 && prog > landEnd && prog < 0.999;
    ISLE.visible = isle;
    if (isle) {
      const f = prog, a = at3(planeA(at(f)), m), b = at3(planeA(at(Math.min(f + 0.01, 1))), m);
      const up = a.n.clone(), z = b.pos.clone().sub(a.pos);
      z.addScaledVector(up, -z.dot(up)).normalize();
      const x = up.clone().cross(z).normalize();
      const R = size * 3.2, bob = Math.sin(performance.now() / 700) * R * 0.03;
      ISLE.position.copy(a.pos).addScaledVector(up, bob - R * 0.1);
      ISLE.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(x, up, z));
      ISLE.scale.setScalar(R);
      // (the first few figures on its top, about the hill)
      const spots = [[0, 0.55], [-0.45, 0.15], [0.45, 0.2], [-0.2, -0.45], [0.3, -0.4]];
      c.figs.forEach((o, k) => {
        o.visible = k < spots.length;
        if (!o.visible) return;
        o.position.copy(ISLE.position).addScaledVector(x, spots[k][0] * R).addScaledVector(z, spots[k][1] * R).addScaledVector(up, R * 0.25);
        o.quaternion.copy(ISLE.quaternion);
        o.scale.setScalar(size * 0.8);
      });
      return;
    }
  }
  c.figs.forEach((o, k) => {
    const f = prog - k * gap * (c.figs.length > 4 ? 0.8 : 1.3);
    o.visible = show && f > 0;
    if (!o.visible) return;
    const p0 = planeA(at(f)), p1 = planeA(at(f + 0.01));
    const a = at3(p0, m), b = at3(p1, m);
    const hm = heightAt(at(f), "a") || 0;
    const up = a.n.clone(), z = b.pos.clone().sub(a.pos);
    z.addScaledVector(up, -z.dot(up)).normalize();
    const x = up.clone().cross(z).normalize();
    // (side by side in twos, as a column walks)
    o.position.copy(a.pos).addScaledVector(up, squeezeH(hm) / 6.371e6 * U.k.value + 0.0003).addScaledVector(x, ((k % 2) - 0.5) * size * 0.7 * (k ? 1 : 0));
    o.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(x, up, z));
    o.scale.setScalar(size);
  });
}
function sail(key, pts, prog, alpha, m) {
  const ship = SAILERS[key];
  if (!ship) return;
  const sea = SEA_PART[key] ?? 1;
  ship.visible = alpha > 0.05 && prog > 0.01 && prog < Math.min(sea, 0.995);
  if (!ship.visible) return;
  // (by length along the way in lon/lat, as the line is drawn)
  const len = [0];
  for (let i = 1; i < pts.length; i++) len.push(len[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]));
  const at = (f) => {
    const L = clamp01(f) * len[len.length - 1];
    let i = 1;
    while (i < len.length - 1 && len[i] < L) i++;
    const r = (L - len[i - 1]) / Math.max(len[i] - len[i - 1], 1e-9);
    return [lerp(pts[i - 1][0], pts[i][0], r), lerp(pts[i - 1][1], pts[i][1], r)];
  };
  const a = at3(planeA(at(prog)), m, 0.002), b = at3(planeA(at(prog + 0.02)), m, 0.002);
  const up = a.n.clone(), z = b.pos.clone().sub(a.pos);
  z.addScaledVector(up, -z.dot(up)).normalize();
  const x = up.clone().cross(z).normalize();
  ship.position.copy(a.pos);
  ship.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(x, up, z));
  ship.scale.setScalar(0.62 * smooth(clamp01(alpha)));
}
sharedLoader().loadAsync(new URL("../assets/models/creatures/ship-elven.glb", import.meta.url).href).then((g) => {
  const obj = g.scene, box = new THREE.Box3().setFromObject(obj), size = box.getSize(new THREE.Vector3());
  const c = box.getCenter(new THREE.Vector3());
  obj.position.set(-c.x, -box.min.y, -c.z);
  const inner = new THREE.Group();
  inner.add(obj);
  // (its longest side is its length: laid along +z)
  if (size.x > size.z) inner.rotation.y = Math.PI / 2;
  // (0.038: at 0.05 Elendil's nine round the sinking island were each a third of its size, and read as a scatter)
  const SHIP = 0.038;
  inner.scale.setScalar(SHIP / Math.max(size.x, size.y, size.z));      // (board-game large: smaller, it was a speck on the globe)
  roadShip = new THREE.Group();
  roadShip.add(inner);
  roadShip.visible = false;
  scene.add(roadShip);
  // (and the Elven ships at the head of the Host of the Valar and of the last Elves to sail west)
  for (const key of ["wrath", "west"]) { const c = roadShip.clone(); c.visible = false; scene.add(c); SAILERS[key] = c; }
  // (and Vingilótë, Eärendil's ship, sailing the sky under his star in the War of Wrath: the same Elven ship)
  vingilot = roadShip.clone();
  vingilot.visible = false;
  scene.add(vingilot);
}).catch((err) => console.warn("ship", err));

// The land's height under a piece (the relief maps' red channel, read once on the CPU), so a piece on a mountain stands
// on its top and not inside it.
function heights(tex) {
  // (read through WebGL, as the atlas reads its coasts (coasts.js): a 2D canvas keeps its pixels premultiplied, and
  // where the relief's alpha (the shore of the Lamps' days) is 0, deep inland, the heights came back 0: Rivendell,
  // Isengard, Lórien stood at sea level, sunk under their ground)
  const img = tex.image, w = img.width, h = img.height, r = new Uint8Array(w * h);
  const gl = new OffscreenCanvas(w, h).getContext("webgl2");
  if (gl) {
    const t = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, t);
    gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, img);
    gl.bindFramebuffer(gl.FRAMEBUFFER, gl.createFramebuffer());
    gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0);
    const px = new Uint8Array(w * h * 4);
    gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, px);
    gl.getExtension("WEBGL_lose_context")?.loseContext();
    for (let i = 0; i < w * h; i++) r[i] = px[i * 4];
  } else {
    const c = new OffscreenCanvas(w, h), g = c.getContext("2d", { willReadFrequently: true });
    g.drawImage(img, 0, 0);
    const d = g.getImageData(0, 0, w, h).data;
    for (let i = 0; i < w * h; i++) r[i] = d[i * 4];
  }
  return { r, w, h };
}
let HTS = null;
function heightAt(ll, which, low = false) {
  HTS ??= {
    aW: heights(ardaRelW), aR: heights(ardaRelR), eW: heights(earthRelW), eR: heights(earthRelR),
    aD: detail ? heights(detail[1]) : null,
  };
  // (the detail map where the ground is drawn from it alone, world.js read(): 2.5 degrees in from its edge)
  if (which === "a" && HTS.aD) {
    const [d0, d1, e0, e1] = WORLD.detail;
    if (ll[0] > d0 + 2.5 && ll[0] < d1 - 2.5 && ll[1] > e0 + 2.5 && ll[1] < e1 - 2.5) return readHeight(HTS.aD, (ll[0] - d0) / (d1 - d0), (e1 - ll[1]) / (e1 - e0), low);
  }
  const [lo0, lo1, la0, la1] = WORLD.region;
  const inR = ll[0] > lo0 + 0.5 && ll[0] < lo1 - 0.5 && ll[1] > la0 + 0.5 && ll[1] < la1 - 0.5;
  const t = HTS[which + (inR ? "R" : "W")];
  const u = inR ? (ll[0] - lo0) / (lo1 - lo0) : (ll[0] + 180) / 360, v = inR ? (la1 - ll[1]) / (la1 - la0) : (90 - ll[1]) / 180;
  return readHeight(t, u, v, low);
}
function readHeight(t, u, v, low) {
  const x = Math.min(t.w - 1, Math.max(0, Math.round(u * t.w - 0.5))), y = Math.min(t.h - 1, Math.max(0, Math.round(v * t.h - 0.5)));
  // (the height there, bilinear as the GPU reads it; `low === "peak"`: the highest within a few pixels, a peak's top
  // and not its slope; `low`: the lowest within a wider ring, the land at a range's foot. The highest was everyone's:
  // a city at a range's foot, Edoras, floated at the range's height)
  if (!low) {
    const fx = u * t.w - 0.5, fy = v * t.h - 0.5, x0 = Math.max(0, Math.min(t.w - 2, Math.floor(fx))), y0 = Math.max(0, Math.min(t.h - 2, Math.floor(fy)));
    const ax = Math.min(1, Math.max(0, fx - x0)), ay = Math.min(1, Math.max(0, fy - y0)), at = (xx, yy) => t.r[yy * t.w + xx];
    const b = (at(x0, y0) * (1 - ax) + at(x0 + 1, y0) * ax) * (1 - ay) + (at(x0, y0 + 1) * (1 - ax) + at(x0 + 1, y0 + 1) * ax) * ay;
    return b / 255 * WORLD.hmax;
  }
  const peak = low === "peak";
  low = !peak;
  const r = low ? 6 : 2;
  let m = low ? 255 : 0;
  for (let dy = -r; dy <= r; dy++) for (let dx = -r; dx <= r; dx++) {
    const xx = Math.min(t.w - 1, Math.max(0, x + dx)), yy = Math.min(t.h - 1, Math.max(0, y + dy));
    const v = t.r[yy * t.w + xx];
    m = low ? (v > 0 ? Math.min(m, v) : m) : Math.max(m, v);
  }
  if (m === 255 && low) m = 0;
  return m / 255 * WORLD.hmax;
}

const squeezeH = (h) => Math.min(h, 1200) + Math.max(h - 1200, 0) * 0.3;
// the fine ground's heights, as world.js has them (mountain, broadH; without the ridges' noise)
const mountainH = (h) => Math.min(h, 1200) + Math.max(h - 1200, 0) * 0.55;
function broadAt(ll, h0, which) {
  const q = F.toPlane(ll[0], ll[1]);
  let hx = h0;
  for (let i = 0; i < 6; i++) for (const r of [8, 16]) {
    const a = (i + (r > 10 ? 0.5 : 0)) * Math.PI / 3;
    hx = Math.max(hx, heightAt(F.fromPlane(q[0] + Math.cos(a) * r / 6371, q[1] + Math.sin(a) * r / 6371), which) - r * 110);
  }
  return hx;
}
/** How much the fine ground under the camera draws plane point p (world.js detailAt). */
function detailAtJS(p) {
  const R = U.patchR.value;
  if (R < 1e-5) return 0;
  const d = Math.max(Math.abs(p[0] - U.patchC.value.x), Math.abs(p[1] - U.patchC.value.y)) / R;
  const t = clamp01((d - 0.97) / (0.72 - 0.97));
  return t * t * (3 - 2 * t);
}
/** A piece's place in the plane now: Arda's map until the lands take our shapes, then the Earth's. */
// (`circle`: [radius in degrees, seconds a round, phase]: a flyer wheeling about its place, on the clock, so it keeps
// wheeling while the film is paused)
const circAt = (e, lat) => {
  if (!e.circle) return [0, 0];
  const [r, per, ph = 0] = e.circle, th = (performance.now() / 1000 / per) * Math.PI * 2 + ph;
  e.circAng = th;
  return [r * Math.cos(th) / Math.max(Math.cos(lat * D), 0.2), r * Math.sin(th)];
};
function piecePlane(e, S) {
  if (e.at) {
    const w = WORLD.places[e.at], o = e.off || [0, 0];
    return S.b > 0.5 && w.e ? planeE([w.e[0] + o[0], w.e[1] + o[1]]) : planeA([w.a[0] + o[0], w.a[1] + o[1]]);
  }
  if (e.ta) {
    const ta = DATA.arda.ta.places.find((p) => p.id === e.ta);
    let a = WORLD.ta[e.ta], el = ta?.at;
    if (e.off) { a = [a[0] + e.off[0], a[1] + e.off[1]]; el = el && [el[0] + e.off[0], el[1] + e.off[1]]; }
    const c = circAt(e, a[1]);
    return S.b > 0.5 && el ? planeE([el[0] + c[0], el[1] + c[1]]) : planeA([a[0] + c[0], a[1] + c[1]]);
  }
  const a = e.ll ? e.ll() : NAMES[e.name].a, c = circAt(e, a[1]);
  if (e.anc) { const f = 1 - smooth(S.ancF); c[0] *= f; c[1] *= f; }
  return planeA(e.off ? [a[0] + e.off[0] + c[0], a[1] + e.off[1] + c[1]] : [a[0] + c[0], a[1] + c[1]]);
}
const _m = new THREE.Matrix4(), _x = new THREE.Vector3(), _z = new THREE.Vector3();
const _clear = [];
function placePieces(S, t) {
  // (close up the pieces shrink, to half at most: larger than life as on the atlas, they are drawn for the film's own
  // views; zoomed in on Gondor, Minas Tirith's ring and the cone of Orodruin met over the 200 km between them)
  const zs = clamp01(Math.pow(S.dist * user.zoom / 0.22, 0.7), 0.5, 1);
  _clear.length = 0;
  for (const e of PIECES) {
    const h = e.holder;
    if (!h) continue;
    const grow = smooth(clamp01((t - e.from) / 1.6)) * smooth(clamp01((e.to - t) / 1.6)) * gapGone(S, e.gto);
    h.visible = grow > 0.01;
    if (!h.visible) continue;
    const p = piecePlane(e, S);
    const s = at3(p, S.m);
    const north = northAt(p, S.m, s);
    _x.crossVectors(north, s.n).normalize();
    _z.crossVectors(_x, s.n).normalize();
    _m.makeBasis(_x, s.n, _z);
    h.quaternion.setFromRotationMatrix(_m);
    if (e.rot) h.rotateY(e.rot);
    if (e.circle) h.rotateY(-e.circAng);      // (its bow along the way it wheels)
    // (rises out of the ground: it is scaled from its foot)
    if (e.hA === undefined) {
      const w = e.at && WORLD.places[e.at];
      const ta = e.ta ? DATA.arda.ta.places.find((q) => q.id === e.ta) : w?.e ? { at: w.e } : null;
      const a = w ? w.a : e.ta ? WORLD.ta[e.ta] : e.ll ? e.ll() : NAMES[e.name].a;
      e.hA = heightAt(e.off ? [a[0] + e.off[0], a[1] + e.off[1]] : a, "a", e.low);
      e.hE = ta ? heightAt(e.off ? [ta.at[0] + e.off[0], ta.at[1] + e.off[1]] : ta.at, "e") : 0;
      e.hAb = broadAt(e.off ? [a[0] + e.off[0], a[1] + e.off[1]] : a, e.hA, "a");
    }
    // (the ground as the world's mesh has it: above ~1200 m its heights are squeezed, world.js)
    // (under the camera the fine ground has them at their full height, 30 m higher: world.js detailAt)
    const dt = detailAtJS(p), hb = lerp(lerp(e.hA, e.hAb, dt), e.hE, S.b);
    const hm = lerp(squeezeH(hb), mountainH(hb), dt) + 40 + 30 * dt;
    // (the drowned lands' pieces go down with them, under the sea, as it rises; the Meneltarma, the island's
    // last height, goes last)
    let down = 0;
    if (e.sink === "bel") down = smooth(clamp01((S.bel - 0.15) / 0.75));
    else if (e.sink === "num" && t > 113) down = smooth(clamp01((1 - S.num - (e.late || 0) * 0.5) / (1 - (e.late || 0) * 0.5)));
    const fly = (e.fly || 0) * (e.anc ? 1 - smooth(S.ancF) : 1);
    if (e.anc && S.ancF > 0.01) h.rotateX(0.9 * smooth(S.ancF));     // (head down, as he falls)
    h.position.copy(s.pos).addScaledVector(s.n, hm / 6.371e6 * U.k.value - 0.0004 + fly - (e.bury || 0) * e.size * grow - down * e.size * 1.6);
    h.scale.setScalar(grow * zs);
    if (e.dir !== "creatures" && down < 0.5) _clear.push([p[0], p[1], e.size * 0.62 * grow * zs]);
  }
  // (the woods open about the pieces nearest the camera)
  if (U.clear) {
    const c = cam?.p || [0, 0];
    _clear.sort((a, b) => Math.hypot(a[0] - c[0], a[1] - c[1]) - Math.hypot(b[0] - c[0], b[1] - c[1]));
    const arr = U.clear.array;
    for (let k = 0; k < arr.length; k++) {
      const q = _clear[k];
      if (q && q[2] > 1e-4) arr[k].set(q[0], q[1], q[2], 0); else arr[k].set(9, 9, 1e-4, 0);
    }
  }
  // the light on the pieces: the same as on the land
  const sunWorld = U.sunDir.value;
  sunLight.position.copy(sunWorld).multiplyScalar(10);
  sunLight.intensity = U.sun.value * 2.6;
  // (by night the ground keeps a blue starlight of its own grade; the pieces get as much, or they turn to holes)
  skyLight.intensity = U.ambient.value.r * 2.2 + 0.05 + 0.75 * S.night;
  skyLight.color.copy(U.ambient.value).multiplyScalar(1 / Math.max(0.05, U.ambient.value.r));
  lampLights[0].position.copy(U.lampA.value); lampLights[1].position.copy(U.lampB.value);
  // (both reach Almaren, between them: at twice this its green isle and the woods round the lake burned white)
  for (const l of lampLights) l.intensity = U.lampI.value * 0.9;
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

// --- the rivers: ribbons lying on the ground -------------------------------------------------------------------------
// (they were drawn on the screen, over everything: across the pieces, over the ranges in front of them. Now they lie
// on the land at its height as the mesh has it, in its valleys, and what stands before them hides them)
const RIVERS = WORLD.rivers ? (() => {
  const SUB = 1;                 // (the atlas's rivers come a point every ~5 km: no need to add more)
  const dens = (pts) => {
    const out = [];
    for (let i = 0; i < pts.length - 1; i++) for (let j = 0; j < SUB; j++) {
      const t = j / SUB;
      out.push([lerp(pts[i][0], pts[i + 1][0], t), lerp(pts[i][1], pts[i + 1][1], t)]);
    }
    out.push(pts[pts.length - 1]);
    return out;
  };
  const list = WORLD.rivers.map((r) => ({ r, a: dens(r.a), e: dens(r.e), h: null }));
  const NV = list.reduce((n, x) => n + x.a.length * 2, 0);
  const mk = (col, order) => {
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.BufferAttribute(new Float32Array(NV * 3), 3).setUsage(THREE.DynamicDrawUsage));
    g.setAttribute("rA", new THREE.BufferAttribute(new Float32Array(NV), 1).setUsage(THREE.DynamicDrawUsage));
    const idx = [];
    let v = 0;
    for (const x of list) {
      for (let i = 0; i < x.a.length - 1; i++) { const a = v + i * 2; idx.push(a, a + 1, a + 2, a + 1, a + 3, a + 2); }
      v += x.a.length * 2;
    }
    g.setIndex(idx);
    const m = new THREE.MeshBasicNodeMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, fog: false });
    m.colorNode = vec3(...col);
    m.opacityNode = attribute("rA", "float");
    const mesh = new THREE.Mesh(g, m);
    mesh.frustumCulled = false;
    mesh.renderOrder = order;
    mesh.visible = false;
    scene.add(mesh);
    return mesh;
  };
  // (an edge of dark water under the bright line, as the names have their outline)
  return { list, edge: mk([0.02, 0.06, 0.1], 2), water: mk([0.16, 0.45, 0.76], 3) };
})() : null;
const _rt = new THREE.Vector3(), _rs = new THREE.Vector3();
/** Each frame: the rivers on the land, `rTA` / `rFA` how much the Third Age's and Beleriand's show. */
function placeRivers(S, rTA, rFA) {
  if (!RIVERS) return;
  const on = (rTA > 0.01 || rFA > 0.01) && cam;
  RIVERS.edge.visible = RIVERS.water.visible = !!on;
  if (!on) return;
  const useE = S.b > 0.5;
  const pxW = 2 * Math.tan(camera.fov * D / 2) / H;
  let v = 0;
  const pE = RIVERS.edge.geometry.attributes.position.array, pW = RIVERS.water.geometry.attributes.position.array;
  const aE = RIVERS.edge.geometry.attributes.rA.array, aW = RIVERS.water.geometry.attributes.rA.array;
  for (const x of RIVERS.list) {
    const r = x.r, rA = r.era === "fa" ? rFA : rTA;
    // (the land's height along it, once: the valley's floor, not the ridges beside it)
    x.h ??= x.a.map((ll, i) => {
      const hA = heightAt(ll, "a", true);
      return { hA, hAb: broadAt(ll, hA, "a"), hE: heightAt(x.e[i], "e", true) };
    });
    // (where its points are on the plane: found again only while the lands move, the warp's inverse being costly)
    // (and only by steps of the warp's weights a river cannot be seen to jump by: at every change, with the far lands
    // creeping through the Third Age, it was 18 ms a frame, the Light tier's dive to Gondor at 41 fps)
    const key = `${useE ? 1 : 0}:${Math.round(S.w / 0.01)}:${Math.round(S.wMe / 0.005)}`;
    if (x.key !== key) { x.key = key; x.p = x.a.map((ll, i) => (useE ? planeE(x.e[i]) : planeA(ll))); }
    const pts = x.a.map((ll, i) => {
      const p = x.p[i];
      const dt = detailAtJS(p), hh = x.h[i];
      const hb = lerp(lerp(hh.hA, hh.hAb, dt), hh.hE, S.b);
      const hm = lerp(squeezeH(hb), mountainH(hb), dt) + 40 + 30 * dt;
      const s = at3(p, S.m, 0);
      return { s, hm };
    });
    const wW = (r.big ? 2.4 : 1.4) * (isPhone ? 0.85 : 1.05), wE = wW + 1.8;
    for (let i = 0; i < pts.length; i++) {
      const { s, hm } = pts[i];
      const d = camera.position.distanceTo(s.pos);
      // (a hair above the ground, more from afar: the mesh's facets are coarse there)
      const lift = hm / 6.371e6 * U.k.value + d * 0.004;
      const a = pts[Math.max(0, i - 1)].s.pos, b = pts[Math.min(pts.length - 1, i + 1)].s.pos;
      _rt.subVectors(b, a);
      _rs.crossVectors(s.n, _rt).normalize();
      const k = d * pxW / 2;
      for (const [arr, al, w, alpha] of [[pE, aE, wE, 0.35], [pW, aW, wW, r.big ? 0.95 : 0.8]]) {
        for (const side of [-1, 1]) {
          const j = v + (side < 0 ? 0 : 1);
          arr[j * 3] = s.pos.x + s.n.x * lift + _rs.x * side * w * k;
          arr[j * 3 + 1] = s.pos.y + s.n.y * lift + _rs.y * side * w * k;
          arr[j * 3 + 2] = s.pos.z + s.n.z * lift + _rs.z * side * w * k;
          al[j] = rA * alpha;
        }
      }
      v += 2;
    }
  }
  for (const m of [RIVERS.edge, RIVERS.water]) {
    m.geometry.attributes.position.needsUpdate = true;
    m.geometry.attributes.rA.needsUpdate = true;
  }
}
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
  // (the Valar's war on Melkor for the Elves' sake: Utumno broken open, fire in the north, Silmarillion 3)
  const utu = S.t >= 58 && S.t < 66;
  U.fireR.value = S.t >= 72 || utu ? 0.042 : 0.28;
  // (the War of Wrath and the Downfall break the land only near the blow, not in a net over all Beleriand)
  U.fireCut.value = S.t >= 72 || utu ? 0.3 : 0.17;
  if (utu) {
    const u = NAMES.utumno.a;
    U.fireA.value.copy(at3(planeA(u), S.m).pos);
    U.fireB.value.copy(at3(planeA([u[0] + 1.2, u[1] - 1.0]), S.m).pos);
  } else if (!(S.t >= 72)) { U.fireA.value.copy(LAMPS[0].position); U.fireB.value.copy(LAMPS[1].position); }
  else {   // (the War of Wrath: fire about Angband and on Anfauglith below it, where the hosts met; at the Downfall, about Númenor)
    const late = S.t > 112, ang = NAMES.angband.a;
    U.fireA.value.copy(at3(planeA(late ? WORLD.numenor : ang), S.m).pos);
    U.fireB.value.copy(at3(planeA(late ? NAMES.armenelos.a : [ang[0] + 0.3, ang[1] - 1.4]), S.m).pos);
  }
  U.lampA.value.set(0, 0.165, 0).applyMatrix4(LAMPS[0].matrixWorld);
  U.lampB.value.set(0, 0.165, 0).applyMatrix4(LAMPS[1].matrixWorld);
  U.lampI.value = S.lampI * 1.6;
  U.lampR.value = 0.42;
  const tr = at3(planeA(WORLD.trees), S.m, 0.01);
  treesGlow.position.copy(tr.pos);
  UNLIGHT.visible = S.unl > 0.01;
  if (UNLIGHT.visible) {
    UNLIGHT.position.copy(tr.pos).addScaledVector(tr.n, 0.02);
    UNLIGHT.scale.setScalar(0.1 + 0.3 * S.unl);
    UNLIGHT.material.userData.u.value = S.unl;
  }
  treesGlow.visible = false;      // (the Trees' own piece glows; the light is the field's and the lamp's)
  const ph = 0.5 + 0.5 * Math.sin(t * 0.9);         // (Telperion's silver and Laurelin's gold wax and wane in turn)
  U.treesCol.value.setRGB(lerp(0.75, 1.0, ph), lerp(0.85, 0.82, ph), lerp(1.0, 0.45, ph));
  treesGlow.material.userData.u.value = S.treesI;
  U.trees.value.copy(tr.pos).addScaledVector(tr.n, 0.03);
  U.treesI.value = S.treesI * 1.5;
  U.treesR.value = 0.12;
  // the first Moonrise and Sunrise; the sunlight comes from where the Sun is while it is rising
  for (const [g, u, a, side] of [[MOON, S.moonU, S.moonA, -0.5], [SUN, S.sunU, S.sunA, 0.35]]) {
    g.visible = a > 0.01 && S.m < 0.01;
    if (!g.visible) continue;
    g.position.copy(arcAt(u, side));
    g.material.userData.u.value = a;
  }
  STAR.visible = S.earA > 0.01 || S.earR > 0.01;
  if (S.earR > 0.01 && S.earA <= 0.01) {
    // (at the reveal: in the sky beside the globe, high on the left, as the evening star)
    const right = new THREE.Vector3().setFromMatrixColumn(camera.matrixWorld, 0), up = new THREE.Vector3().setFromMatrixColumn(camera.matrixWorld, 1);
    STAR.position.set(0, -1, 0).addScaledVector(up, 0.95).addScaledVector(right, -1.25);
    STAR.material.userData.u.value = S.earR * (0.85 + 0.15 * Math.sin(t * 3));
  } else if (STAR.visible) {
    // (in the fight over Thangorodrim, the gap "duel", he wheels after Ancalagon, a little behind him)
    let bA = NAMES.angband.a, alt = 0.07;
    if (S.gap === "duel" && ANCALAGON) {
      const g = GAPS.find((x) => x.id === "duel"), w = smooth(clamp01(Math.min(S.g / 0.8, (g.dur - 0.6 - S.g) / 0.8)));
      const [r, per] = ANCALAGON.circle, th = (performance.now() / 1000 / per) * Math.PI * 2 - 0.9, c = Math.cos(bA[1] * D);
      bA = [bA[0] + ANCALAGON.off[0] + w * r * 1.25 * Math.cos(th) / c, bA[1] + ANCALAGON.off[1] + w * r * 1.25 * Math.sin(th)];
      alt = lerp(0.07, 0.03, w);           // (down to the dragon's height, a little above him)
    }
    const a = at3(planeA([-50.6, 37.0]), S.m, 0.09), b = at3(planeA(bA), S.m, alt);
    const nS = a.n.clone().lerp(b.n, S.ear).normalize();
    STAR.position.lerpVectors(a.pos, b.pos, smooth(S.ear)).addScaledVector(nS, 0.06 * Math.sin(S.ear * Math.PI));
    STAR.material.userData.u.value = S.earA * (0.85 + 0.15 * Math.sin(t * 5));
    if (vingilot) {
      // (the ship just under the star, the Silmaril at its prow's height, bow toward Thangorodrim)
      const z = b.pos.clone().sub(a.pos), x = nS.clone().cross(z.addScaledVector(nS, -z.dot(nS)).normalize()).normalize();
      vingilot.position.copy(STAR.position).addScaledVector(nS, -0.014);
      vingilot.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(x, nS.clone(), z));
      vingilot.scale.setScalar(0.55 * smooth(S.earA));
    }
  }
  if (vingilot) vingilot.visible = STAR.visible && S.earR <= 0.01 && S.earA > 0.01;
  if (S.sunA > 0.01) U.sunDir.value.copy(arcAt(S.sunU, 0.35).normalize()).lerp(SUN_DIR0, smooth(clamp01((S.sunU - 0.6) / 0.4))).normalize();
  else U.sunDir.value.copy(SUN_DIR0);
  // the Straight Road: from the Grey Havens over the sea, straight on into the West as the world bends away under it
  road.visible = S.road > 0.01;
  if (road.visible) {
    const pts = roadLine(S), pos = road.geometry.attributes.position, w = 0.008;
    for (let i = 0; i < pts.length; i++) {
      const a = pts[Math.max(0, i - 1)].pos, b = pts[Math.min(pts.length - 1, i + 1)].pos;
      const side = b.clone().sub(a).cross(pts[i].n).normalize().multiplyScalar(w);
      pos.setXYZ(i * 2, pts[i].pos.x - side.x, pts[i].pos.y - side.y, pts[i].pos.z - side.z);
      pos.setXYZ(i * 2 + 1, pts[i].pos.x + side.x, pts[i].pos.y + side.y, pts[i].pos.z + side.z);
    }
    pos.needsUpdate = true;
    road.material.userData.u.value = S.road;
    // (named where it leaves the world: a little way out along the straight part)
    road.userData.mid = pts[ROAD_N + 3].pos.clone();
    // the Elven ship, sailing it out of the world
    if (roadShip) {
      roadShip.visible = S.road > 0.2;
      const f = clamp01((t % 9) / 9) * (pts.length - 1);
      const i = Math.min(pts.length - 2, Math.floor(f)), r = f - i;
      const p = pts[i].pos.clone().lerp(pts[i + 1].pos, r), fwd = pts[i + 1].pos.clone().sub(pts[i].pos).normalize();
      const up = pts[i].n.clone(), z = fwd.clone().addScaledVector(up, -fwd.dot(up)).normalize();
      if (pts[i].up) z.copy(fwd);
      const x = up.clone().cross(z).normalize();
      up.copy(z.clone().cross(x));
      roadShip.position.copy(p);
      roadShip.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(x, up, z));
      roadShip.scale.setScalar(S.road * (1 - smooth(clamp01((f - (pts.length - 6)) / 5))));
    }
  } else if (roadShip) roadShip.visible = false;
  sail("wrath", JOURNEYS.wrath, S.wrath, S.wrathA, S.m);
  sail("fleet", JOURNEYS.fleet, S.fleet, S.fleetA, S.m);
  sail("flee", JOURNEYS.flee, S.flee, S.fleeA, S.m);
  sail("west", JOURNEYS.west, S.west, S.westA, S.m);
  S_last = S;
  march("great", JOURNEYS.great, S.jny, S.jnyA, S.m);
  march("fingolfin", JOURNEYS.fingolfin, S.fing, S.fingA, S.m);
  march("ring", JOURNEYS.ring, S.ring, S.ringA, S.m);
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

// The film's own camera, and the viewer's hand on top of it: pan (on the plane of the map, so on the globe it turns the
// world under the finger), turn, tilt and zoom, as on the atlas's map.
const user = { yaw: 0, pitch: 0, zoom: 1, pan: [0, 0], vx: 0, vy: 0, touched: 0, held: false };
let cam = null, homing = 0;              // (the last frame's camera: what a drag on the screen moves)
// (the camera's distance below which the fine ground is drawn; ?nopatch: never, to compare)
const PATCH_MAX = params.has("nopatch") ? 0 : 1.1;
const NOPEAKS = params.has("nopeaks"), NOPEAKS_ALL = params.get("nopeaks") === "all";
const KPOW = +(params.get("kpow") ?? 0.65), KDIV = +(params.get("kdiv") ?? 0.42);
function cameraAt(S) {
  const pa = planeA([S.lon, S.lat]);
  const p0 = S.cf > 0.001 ? (() => { const pe = planeE([S.lon, S.lat]); return [lerp(pa[0], pe[0], S.cf), lerp(pa[1], pe[1], S.cf)]; })() : pa;
  // (the viewer's pan, kept within the world: the plane's rim is the far side of the globe)
  let p = [p0[0] + user.pan[0], p0[1] + user.pan[1]];
  const rho = Math.hypot(...p), lim = Math.PI * 0.94;
  if (rho > lim) { p = [p[0] * lim / rho, p[1] * lim / rho]; user.pan = [p[0] - p0[0], p[1] - p0[1]]; }
  const s = at3(p, S.m);
  const north = northAt(p, S.m, s);
  const n = s.n;
  // (a tall, narrow screen sees less across: step back a little so the wide views still hold the lands)
  // (and the view moved up above the card is a window on a taller one, (1 + viewF) times: as much farther back)
  const fit = Math.min(1.9, Math.max(1, Math.sqrt(1.7 / Math.max(0.3, W / H)))) * (1 + viewF);
  const yaw = (S.yaw + user.yaw) * D, pitch = clamp01(S.pitch + user.pitch, 0, 80) * D, dist = S.dist * user.zoom * fit;
  const fwd = north.clone().applyAxisAngle(n, -yaw);
  const pos = s.pos.clone().addScaledVector(n, Math.cos(pitch) * dist).addScaledVector(fwd, -Math.sin(pitch) * dist);
  camera.up.copy(fwd.clone().multiplyScalar(Math.cos(pitch)).addScaledVector(n, Math.sin(pitch)).normalize());
  camera.position.copy(pos);
  camera.lookAt(s.pos);
  cam = { p, s, n, fwd, pitch, dist, m: S.m };
  // the fine ground under the camera (world.js): the ranges at their full height, as the atlas draws them; only seen
  // close (from afar the world's mesh and its peak pieces do), and kept within the world's rim
  const pr = Math.min(dist * 1.9, (Math.PI * 0.93 - Math.hypot(...p)) / 1.42);
  const pOn = dist < PATCH_MAX && pr > 0.02;
  U.patchR.value = pOn ? pr : 0;
  U.patchC.value.set(p[0], p[1]);
  world.patch.visible = pOn;
  camera.near = Math.max(0.0005, dist * 0.02);
  camera.far = 200;
  camera.updateProjectionMatrix();
}

// --- names ------------------------------------------------------------------------------------------------------------

let W = 1, H = 1, viewF = 0;
function resize() {
  W = innerWidth; H = innerHeight;
  renderer.setSize(W, H, false);
  camera.aspect = W / H;
  overlay.width = Math.round(W * DPR); overlay.height = Math.round(H * DPR);
  frameView();
}
/** On a phone the card lies across the bottom of the screen: the picture's middle goes up into the room above it. */
function frameView() {
  const card = document.getElementById("card"), head = document.getElementById("cartouche");
  const r = card?.getBoundingClientRect();
  const wide = r && r.width > W * 0.6;
  const top = head ? head.getBoundingClientRect().bottom : 0;
  const free = wide ? Math.max(H * 0.3, r.top - top) : H;
  // (the window of a taller view, H(1 + f) high, cut from its bottom: its middle shows H(1 - f)/2 from the top)
  const f = wide ? clamp01(1 - (2 * top + free) / H, 0, 0.6) : 0;
  if (f > 0.01) camera.setViewOffset(W, H * (1 + f), 0, H * f, W, H); else camera.clearViewOffset();
  viewF = f > 0.01 ? f : 0;
}
addEventListener("resize", resize);
resize();

const v3 = new THREE.Vector3();
/** A world point -> screen pixels, or null behind the globe or the camera. */
function screen(s) {
  // f: how squarely the point faces the eye on the globe (0 at the rim, 1 a little in from it): a name whose land lay on
  // the rim hung out over the sea and into space ("the Dark Land" off Australia's edge)
  // (from the bend's first moments: from 0.6 only, as the disc curled the far lands' names hung off its rim into the
  // black, "the East Land" and "the Dark Land" beside the world)
  let f = 1;
  if (S.m > 0.08) {
    const toCam = camera.position.clone().sub(s.pos);
    const c = toCam.dot(s.n) / toCam.length();
    const on = clamp01((S.m - 0.08) / 0.2);
    if (c < 0.02 && on > 0.5) return null;
    f = clamp01((c - 0.02) / 0.28) * on + (1 - on);
  }
  v3.copy(s.pos).project(camera);
  if (v3.z > 1 || v3.z < -1) return null;
  return { x: (v3.x + 1) / 2 * W, y: (1 - v3.y) / 2 * H, f };
}
const onA = (ll, lift = 0.003, piece = 0) => screen(at3(planeA(ll, piece), S.m, lift));
const onE = (ll, lift = 0.003) => screen(at3(planeE(ll), S.m, lift));

let boxes = [];
// the globe's outline on the screen, once the world is round (its middle at (0, -1/m, 0), radius 1/m): set each frame
let globeOnScreen = null;
function findGlobe(m) {
  globeOnScreen = null;
  if (m < 0.9) return;
  const c = new THREE.Vector3(0, -1 / m, 0), d = camera.position.distanceTo(c), R = 1 / m;
  if (d <= R * 1.001) return;
  const cp = c.clone().project(camera);
  // (its radius by a point of its outline, projected: from the field of view, on a phone, whose view is a window moved up
  // above the card on a taller one, the outline came out a third too small and the reveal's names near the rim were
  // all refused)
  const v = c.clone().sub(camera.position).normalize();
  const u = camera.up.clone().addScaledVector(v, -camera.up.dot(v)).normalize();
  const rim = c.clone().addScaledVector(v, -R * R / d).addScaledVector(u, R * Math.sqrt(d * d - R * R) / d).project(camera);
  const r = Math.hypot((rim.x - cp.x) / 2 * W, (rim.y - cp.y) / 2 * H);
  globeOnScreen = { x: (cp.x + 1) / 2 * W, y: (1 - cp.y) / 2 * H, r: r * 0.97 };
}
function claim(x, y, w, h, space = false) {
  // (a name cut by the edge of the screen is not drawn: it comes back whole as the camera turns to it)
  if (x < 2 || y < 2 || x + w > W - 2 || y + h > H - 2) return false;
  // (nor one that runs past the globe's rim into space: anchored just inside it, "the Middle-earth" of the reveal's
  // first view hung off Europe's edge over the black)
  if (globeOnScreen && !space) {
    const g = globeOnScreen;
    for (const [cx, cy] of [[x, y], [x + w, y], [x, y + h], [x + w, y + h]]) if (Math.hypot(cx - g.x, cy - g.y) > g.r) return false;
  }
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
  // (a dot that would sit on a name already drawn is left out with its own name: Bree's dot inside "the Shire";
  // and a dot whose name finds no room is not drawn either: no nameless dots)
  if (!claim(q.x - 4.5, q.y - 4.5, 9, 9)) return false;
  oc.font = `600 ${Math.round(13 * k)}px Cinzel, serif`;
  const w = oc.measureText(name).width, h = 14 * k;
  const spots = [[q.x + 7, q.y, "left", q.x + 6], [q.x - 7, q.y, "right", q.x - 8 - w], [q.x, q.y - h, "center", q.x - w / 2], [q.x, q.y + h, "center", q.x - w / 2]];
  const sp = spots.find(([, y, , bx]) => claim(bx, y - h / 2, w + 2, h));
  if (!sp) { boxes.pop(); return false; }
  oc.fillStyle = "#3b2a1a"; oc.beginPath(); oc.arc(q.x, q.y, 4.2, 0, 2 * Math.PI); oc.fill();
  oc.fillStyle = opts.color || "#f2cf74"; oc.beginPath(); oc.arc(q.x, q.y, 2.8, 0, 2 * Math.PI); oc.fill();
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
  beleriand: { en: "under the sea, west of Ireland", fr: "sous la mer, à l'ouest de l'Irlande" },
  // (Aman's places and Morgoth's first fortress: where the warp that makes Aman the Americas carries them; the Pelóri
  // were Aman's wall along its eastern shore, and so are the Appalachians along the Americas' Atlantic side)
  valinor: { en: "the south-east of the USA", fr: "le sud-est des États-Unis" }, "two-trees": { en: "Virginia", fr: "Virginie" },
  pelori: { en: "the Appalachians", fr: "les Appalaches" }, tirion: { en: "near New York", fr: "près de New York" },
  utumno: { en: "Karelia, Finland and Russia", fr: "la Carélie, Finlande et Russie" },
};
// (the ones still named at the very end, once the camera is back over Europe: Aman's, Utumno and Angband, the ice and the
// drowned lands; Europe's own Arda names would lie over its countries)
const EARLY_END = ["angband", "utumno", "two-trees", "tirion"], early = new Set();
const KEEP_END = new Set(["aman", "valinor", "two-trees", "pelori", "tirion", "utumno", "angband",
  "helcaraxe", "numenor", "beleriand", "belegaer"]);
// (where each of those stands at the reveal, on our Earth: carried there by the warp from Arda's map, "the Dark Land"
// lay out in the Indian Ocean and "Ekkaia, the Pacific" over the South Atlantic)
// (Aman's in the north of South America, facing the Atlantic: in the middle of the USA it lay at the globe's rim in every
// view of "And if it were our world?", and the Americas went unnamed though the card names them)
const EARTH_AT = {
  aman: [-63, 5], belegaer: [-38, 32], hither: [22, 30], "east-sea": [76, -14], "dark-land": [134, -25],
  "east-land": [108, 36], ekkaia: [-155, 5], helcar: [34.5, 43.3], helcaraxe: [-41, 73], angband: [-18.6, 64.9],
  ringil: [33, -1], almaren: [14.5, 13.2],
  // (the Pelóri's name along the Appalachians in Pennsylvania: at the range's own point, on the shore, it lay on Tirion)
  pelori: [-78.5, 41.6],
};
const centre = (rings) => { const pts = rings.flat(); return [pts.reduce((a, p) => a + p[0], 0) / pts.length, pts.reduce((a, p) => a + p[1], 0) / pts.length]; };
// (Beleriand's name out in the sea west of Ireland; Númenor's south of its dashed shore)
const SUNK = { beleriand: centre(DATA.arda.fa.coast), numenor: centre(DATA.arda.sa.land) };
SUNK.beleriand[0] -= 4; SUNK.beleriand[1] += 1.5; SUNK.numenor[1] -= 5;
const ERA = {
  arda: (S) => S.gArda, flat: (S) => S.gArda * (1 - S.m), trees: (S) => S.gTrees, ice: (S) => S.gHelc,
  // (ranges: not from far off, where they crowd)
  ranges: (S) => S.gArda * (1 - S.gLamps) * (1 - S.m) * clamp01((1.6 - S.dist) / 0.4), lamps: (S) => S.gLamps, helcar: (S) => S.gArda * (1 - S.lamps) * clamp01((S.t - 33) / 3), fa: (S) => S.gBel, sa: (S) => S.gNum,
  lindon: (S) => S.gArda * smooth(clamp01((S.bel - 0.6) / 0.3)) * (1 - S.gTA) * clamp01((1.6 - S.dist) / 0.4),
};
const NEW_LANDS = { en: "The New Lands", fr: "Les Terres Nouvelles" };
const FIRST = ["the-shire", "minas-tirith", "rivendell", "mount-doom", "mordor", "rohan", "gondor", "moria", "lothlorien",
  "isengard", "edoras", "erebor", "grey-havens", "eriador", "mirkwood", "bree", "pelargir", "umbar", "harad", "rhovanion"];
const rankOf = (p) => { const i = FIRST.indexOf(p.id); return i < 0 ? 99 : i; };
// (a land's name on our map a little inland of its point: Rohan's, on the Ligurian shore, lay half over the sea)
const TA_NUDGE = { rohan: [0.6, 0.7] };
const TA_ORDER = [...DATA.arda.ta.places].sort((a, b) => rankOf(a) - rankOf(b));
const ANCHORS = [{ at: [-1.26, 51.75], name: { en: "Oxford", fr: "Oxford" } }, { at: [12.4964, 41.9028], name: { en: "Rome", fr: "Rome" } }];
const EU_BOX = [-25, 24, 50, 71];
const KNOWN = ["GBR", "FRA", "DEU", "ITA", "POL", "ESP", "IRL", "GRC", "TUN", "TUR", "SYR", "JOR", "ISR", "IRQ", "EGY", "SAU", "UKR"];
// (no tiny states or islands of a few houses: Andorra stood alone where Spain's name had no room)
const SKIP = ["AND", "ALD", "IMN", "FRO", "CYN"];
const NAMED = DATA.countries.filter((c) => !SKIP.includes(c.id) && c.label[0] > EU_BOX[0] && c.label[0] < EU_BOX[2] && c.label[1] > EU_BOX[1] && c.label[1] < EU_BOX[3] && c.rank <= 6)
  .sort((a, b) => (KNOWN.includes(b.id) - KNOWN.includes(a.id)) || a.rank - b.rank);
const BORDERS = [];
for (const c of DATA.countries) for (const r of c.rings) {
  if (r.c.some(([x, y]) => x > EU_BOX[0] - 10 && x < EU_BOX[2] + 15 && y > EU_BOX[1] - 8 && y < EU_BOX[3] + 5)) BORDERS.push(r.c);
}

// The roads of the Elder Days, on Arda's map (lon, lat as our atlas lays it): drawn as they are travelled.
const JOURNEYS = {
  // the Great Journey: from Cuiviénen round the north of Helcar, over the Misty Mountains and the Blue Mountains to the
  // mouths of Sirion, where the Vanyar and the Noldor went aboard Ulmo's island (Silmarillion 5: its eastern horn,
  // grounded in the shoals there, broke off and is Balar; the Falas were the Teleri's, who stayed); then over the sea on
  // Tol Eressëa, to the Bay of Eldamar. (The mouths: the atlas's own point carried by Eglarest, Brithombar and Tol Sirion)
  great: [[26.5, 42.6], [25.5, 45.8], [20.5, 47.6], [14.5, 48.6], [9, 49.6], [3, 50.6], [-3, 51.2], [-7, 51.8], [-12, 52.6],
    [-14.3, 51.7], [-15.6, 50.7], [-22, 47.6], [-31, 43.2], [-41, 39.3], [-48.7, 36.3], [-50.6, 37.0]],
  // Fingolfin: from Araman in the north of Aman over the Helcaraxë to Lammoth, and on to Mithrim
  fingolfin: [[-55.5, 44], [-55.5, 49], [-53.5, 54], [-50, 56.6], [-42, 57.6], [-34, 57.3], [-28.5, 56.8], [-25.3, 56.6], [-20.7, 56.1]],
  // the Host of the Valar in the War of Wrath: from Alqualondë over the sea to Beleriand, and north to Angband
  wrath: [[-50.6, 37.0], [-46, 40.5], [-38, 45.5], [-29, 49.8], [-22, 52.6], [-18.2, 53.6], [-17.4, 55.6], [-17, 57.4], [-16.8, 58.6]],
  // Ar-Pharazôn's fleet: from Andúnië in the west of Númenor over the sea to Aman, to make war on the Valar
  // (Akallabêth: it came to Avallónë and to the shores of Aman, and the king set foot there; it sets out just off the
  // town, so the ships behind the king's are on the sea, not over the island)
  fleet: [[-39.6, 42.1], [-40.5, 41.8], [-44.5, 40.0], [-48.2, 37.8], [-50.4, 37.1]],
  // Elendil and the Faithful flee the Downfall: from the east of Númenor over the sea to Lindon
  flee: [[-29.5, 42.4], [-25, 44.5], [-19, 47.2], [-13, 49.4], [-8.5, 50.8], [-5.4, 51.5]],
  // the Ring's road in the Third Age, Bag End to Mount Doom, by the atlas's own journeys' stops (earth_world.py)
  ring: WORLD.ring,
  // the last ship: from the Grey Havens down the Gulf of Lune and out over the sea, into the West
  west: [[-4.4, 51.6], [-6.5, 51.3], [-9, 50.9], [-13, 50.4], [-18, 49.8], [-24, 49.2], [-30, 48.6]],
};
/** Fëanor's ships burning at Losgar: a flickering fire on the shore, and what it is. */
function burning(ll, alpha, k, what) {
  const h = onA(ll, 0.006);
  if (!h) return;
  const t = performance.now() / 1000, fl = 0.85 + 0.15 * Math.sin(t * 9.1) * Math.sin(t * 5.3 + 1.7);
  oc.save();
  oc.globalAlpha = alpha;
  for (const [r, c0, c1] of [[34 * k * fl, "rgba(255,140,40,.55)", "rgba(255,80,20,0)"], [13 * k * fl, "rgba(255,240,190,1)", "rgba(255,150,50,0)"]]) {
    const gr = oc.createRadialGradient(h.x, h.y, 0, h.x, h.y, r);
    gr.addColorStop(0, c0); gr.addColorStop(1, c1);
    oc.fillStyle = gr; oc.beginPath(); oc.arc(h.x, h.y, r, 0, 2 * Math.PI); oc.fill();
  }
  oc.font = `italic ${Math.round(16 * k)}px "IM Fell English", Georgia, serif`;
  const w = oc.measureText(what).width, fh = 18 * k;
  // (right of the fire, else left, above or below: at one spot Doriath's fell under the Blue Mountains' name)
  const spot = [[16 * k, 0], [-16 * k - w, 0], [-w / 2, -fh - 4 * k], [-w / 2, fh + 4 * k]]
    .find(([dx, dy]) => claim(h.x + dx, h.y + dy - fh / 2, w, fh));
  if (spot) {
    oc.textAlign = "left"; oc.textBaseline = "middle"; oc.lineWidth = 3.5; oc.strokeStyle = "rgba(20,12,4,.85)";
    oc.strokeText(what, h.x + spot[0], h.y + spot[1]); oc.fillStyle = "#ffd9a0"; oc.fillText(what, h.x + spot[0], h.y + spot[1]);
  }
  oc.restore();
}
/** A host's way in the ruin of Beleriand, as the atlas's battle maps draw it: a broad inked band in its side's colour,
 * a barbed head where it has got to, and who goes there by it. */
function warArrow(pts, prog, alpha, k, fill, edge, who) {
  if (prog <= 0.001 || alpha <= 0.01) return;
  const dense = [];
  for (let i = 0; i < pts.length - 1; i++) {
    const [a, b] = [pts[i], pts[i + 1]], n = Math.max(2, Math.ceil(Math.hypot(b[0] - a[0], b[1] - a[1]) / 0.3));
    for (let j = 0; j < n; j++) dense.push([lerp(a[0], b[0], j / n), lerp(a[1], b[1], j / n)]);
  }
  dense.push(pts[pts.length - 1]);
  const upto = Math.max(1, Math.round(prog * (dense.length - 1)));
  const q = [];
  for (let i = 0; i <= upto; i++) { const h = onA(dense[i], 0.004); if (h) q.push(h); }
  if (q.length < 2) return;
  oc.save();
  oc.globalAlpha = alpha;
  oc.lineCap = "round"; oc.lineJoin = "round";
  for (const [w, c] of [[9 * k, edge], [5.5 * k, fill]]) {
    oc.lineWidth = w; oc.strokeStyle = c;
    oc.beginPath(); oc.moveTo(q[0].x, q[0].y);
    for (const p of q.slice(1)) oc.lineTo(p.x, p.y);
    oc.stroke();
  }
  // (the head: a barb along the way's last stretch)
  const h = q[q.length - 1], b = q[Math.max(0, q.length - 4)];
  const dx = h.x - b.x, dy = h.y - b.y, l = Math.hypot(dx, dy) || 1, ux = dx / l, uy = dy / l, L = 15 * k, Wd = 9 * k;
  oc.beginPath();
  oc.moveTo(h.x + ux * L * 0.6, h.y + uy * L * 0.6);
  oc.lineTo(h.x - ux * L * 0.5 - uy * Wd, h.y - uy * L * 0.5 + ux * Wd);
  oc.lineTo(h.x - ux * L * 0.5 + uy * Wd, h.y - uy * L * 0.5 - ux * Wd);
  oc.closePath();
  oc.fillStyle = fill; oc.fill(); oc.lineWidth = 2 * k; oc.strokeStyle = edge; oc.stroke();
  if (who && prog < 0.999) {
    oc.font = `italic ${Math.round(16 * k)}px "IM Fell English", Georgia, serif`;
    const w = oc.measureText(who).width, fh = 18 * k;
    const spot = [[14 * k, -fh / 2], [-14 * k - w, -fh / 2], [-w / 2, 12 * k]].find(([dx2, dy2]) => claim(h.x + dx2, h.y + dy2, w, fh));
    if (spot) {
      oc.textAlign = "left"; oc.textBaseline = "top"; oc.lineWidth = 3.5; oc.strokeStyle = "rgba(20,12,4,.85)";
      oc.strokeText(who, h.x + spot[0], h.y + spot[1]); oc.fillStyle = "#ffcf9a"; oc.fillText(who, h.x + spot[0], h.y + spot[1]);
    }
  }
  oc.restore();
}
/** A mark of the war on the land: a word in the battle maps' manner, by its point. */
function warMark(ll, alpha, k, what) {
  const h = onA(ll, 0.004);
  if (!h || alpha <= 0.01) return;
  oc.save();
  oc.globalAlpha = alpha;
  oc.font = `italic ${Math.round(17 * k)}px "IM Fell English", Georgia, serif`;
  const w = oc.measureText(what).width, fh = 19 * k;
  const spot = [[-w / 2, -fh - 10 * k], [-w / 2, 10 * k], [14 * k, -fh / 2], [-14 * k - w, -fh / 2]].find(([dx, dy]) => claim(h.x + dx, h.y + dy, w, fh));
  if (spot) {
    oc.textAlign = "left"; oc.textBaseline = "top"; oc.lineWidth = 4; oc.strokeStyle = "rgba(20,8,4,.9)";
    oc.strokeText(what, h.x + spot[0], h.y + spot[1]); oc.fillStyle = "#ffb27a"; oc.fillText(what, h.x + spot[0], h.y + spot[1]);
  }
  oc.restore();
}
/** Morgoth's conquest of Beleriand: the rivers of flame, the hosts, the battles, the realms burning. */
function drawRuin(S, k) {
  const C = WORLD.conquest;
  if (!C) return;
  for (const p of C.flame) warArrow(p, S.cqF, S.cqA, k, "#ff8a1e", "#9a1e0c");
  C.host.forEach((p, i) => warArrow(p, clamp01((S.cqH - i * 0.16) / 0.52), S.cqA, k, "#231c26", "#e0482a",
    i === 0 ? "Glaurung" : null));
  warArrow(C.ways.nargothrond, S.wayN, S.cqA, k, "#231c26", "#e0482a", "Glaurung");
  warArrow(C.ways.gondolin, S.wayG, S.cqA, k, "#231c26", "#e0482a", FR ? "les armées de Morgoth" : "Morgoth's hosts");
  warMark(C.marks["ard-galen"], S.cqM1, k, FR ? "Ard-galen brûle (455)" : "Ard-galen burns (455)");
  warMark(C.marks["hill-of-slain"], S.cqM2, k, FR ? "les Larmes Innombrables (472)" : "the Unnumbered Tears (472)");
  if (S.fallN > 0.01) burning(NAMES.nargothrond.a, S.fallN, k, FR ? "Nargothrond tombe (495)" : "Nargothrond falls (495)");
  if (S.fallD > 0.01) burning(NAMES.menegroth.a, S.fallD, k, FR ? "Doriath est ruinée (506)" : "Doriath is ruined (506)");
  if (S.fallG > 0.01) burning(NAMES.gondolin.a, S.fallG, k, FR ? "Gondolin tombe (510)" : "Gondolin falls (510)");
}
function journey(pts, prog, alpha, k, who) {
  // (densified in lon/lat, so the line bends with the world under it)
  const dense = [];
  for (let i = 0; i < pts.length - 1; i++) {
    const [a, b] = [pts[i], pts[i + 1]], n = Math.max(2, Math.ceil(Math.hypot(b[0] - a[0], b[1] - a[1]) / 0.6));
    for (let j = 0; j < n; j++) dense.push([lerp(a[0], b[0], j / n), lerp(a[1], b[1], j / n)]);
  }
  dense.push(pts[pts.length - 1]);
  const upto = Math.max(1, Math.round(prog * (dense.length - 1)));
  const q = [];
  // (lifted to clear the relief from afar; lower close up, where ~38 km up it hung in the sky over the horizon)
  const lift = 0.006 * clamp01(S.dist * user.zoom / 0.5, 0.1, 1);
  for (let i = 0; i <= upto; i++) q.push(onA(dense[i], lift));
  oc.save();
  oc.globalAlpha = alpha;
  oc.lineCap = "round"; oc.lineJoin = "round";
  for (const [w, c, dash] of [[6 * k, "rgba(20,12,4,.55)", []], [2.4 * k, "#ffe9a8", [7 * k, 6 * k]]]) {
    oc.lineWidth = w; oc.strokeStyle = c; oc.setLineDash(dash);
    oc.lineDashOffset = -performance.now() / 60;
    oc.beginPath();
    let on = false;
    for (const p of q) { if (p && on) oc.lineTo(p.x, p.y); else if (p) { oc.moveTo(p.x, p.y); on = true; } else on = false; }
    oc.stroke();
  }
  oc.setLineDash([]);
  // (the head of the host: a bright light where they have got to)
  const h = q[q.length - 1];
  if (h && prog < 0.999) {
    const gr = oc.createRadialGradient(h.x, h.y, 0, h.x, h.y, 14 * k);
    gr.addColorStop(0, "rgba(255,250,225,1)"); gr.addColorStop(0.35, "rgba(255,225,150,.6)"); gr.addColorStop(1, "rgba(255,200,120,0)");
    oc.fillStyle = gr; oc.beginPath(); oc.arc(h.x, h.y, 14 * k, 0, 2 * Math.PI); oc.fill();
    // (who is travelling, by the light, while they go: the card says it, the map shows it)
    if (who) {
      oc.font = `italic ${Math.round(16 * k)}px "IM Fell English", Georgia, serif`;
      const w = oc.measureText(who).width, fh = 18 * k;
      const spot = [[12 * k, -fh - 4 * k], [-12 * k - w, -fh - 4 * k], [12 * k, 6 * k], [-12 * k - w, 6 * k]]
        .find(([dx, dy]) => claim(h.x + dx, h.y + dy, w, fh));
      if (spot) {
        oc.textAlign = "left"; oc.textBaseline = "top"; oc.lineWidth = 3.5; oc.strokeStyle = "rgba(20,12,4,.85)";
        oc.strokeText(who, h.x + spot[0], h.y + spot[1]); oc.fillStyle = "#ffe9a8"; oc.fillText(who, h.x + spot[0], h.y + spot[1]);
      }
    }
  }
  oc.restore();
}

let placeHits = [];
const NAME_FROM = { tirion: 66.6, alqualonde: 67.4, "tol-eressea": 66.6, cuivienen: 54.5, "ost-in-edhil": 105.3 };
const NAME_TO = { "ost-in-edhil": 110.9 };
// (the realms gone in the ruin of Beleriand: their names go as they burn)
const NAME_GTO = { nargothrond: ["ruin", 7.8], menegroth: ["ruin", 9.7], gondolin: ["ruin", 11.8] };
function drawNames(S) {
  boxes = []; placeHits = [];
  findGlobe(S.m);
  const late = [];
  // (the story card and the title cartouche are claimed first: a name never goes half under them)
  for (const id of ["card", "cartouche"]) {
    const r = document.getElementById(id)?.getBoundingClientRect();
    if (r && r.width) boxes.push([r.left - 4, r.top - 4, r.width + 8, r.height + 8]);
  }
  // (and the opening title, while it shows)
  if (S.title > 0.05) {
    const fs = Math.min(52, W / 13);
    boxes.push([W * 0.08, H * 0.2 - fs * 0.8, W * 0.84, fs * 2.4]);
  }
  oc.setTransform(DPR, 0, 0, DPR, 0, 0);
  oc.clearRect(0, 0, W, H);
  const k = (isPhone ? 0.85 : 1.05);
  oc.globalAlpha = 1;
  // the great rivers of the Third Age, while Middle-earth's names show (not over today's countries)
  // (and Beleriand's, close up, until the sea takes it)
  const rTA = S.gTA * (1 - S.gCtry), rFA = S.gBel * (1 - smooth(clamp01((S.bel - 0.1) / 0.45))) * clamp01((1.3 - S.dist) / 0.4);
  if ((rTA > 0.01 || rFA > 0.01) && WORLD.rivers) {
    oc.save();
    oc.lineCap = "round"; oc.lineJoin = "round";
    for (const r of WORLD.rivers) {
      const rA = r.era === "fa" ? rFA : rTA;
      if (rA < 0.01) continue;
      if (!r.big) continue;
      const i42 = Math.floor(r.a.length * 0.42);
      const pts = { length: r.a.length, [i42]: S.b > 0.5 ? screen(at3(planeE(r.e[i42]), S.m, 0.002)) : screen(at3(planeA(r.a[i42]), S.m, 0.002)) };
      // (the river itself lies on the land: placeRivers)
      // the Great River's name, along its middle course, close up
      // (after the places: drawn first, the Sirion's name took Gondolin's room)
      if (r.big && S.dist < 1.4) late.push(() => {
        const i = Math.floor(pts.length * 0.42), q = pts[i];
        if (q) {
          const nm = r.id === "sirion" ? (FR ? "le Sirion" : "Sirion") : FR ? "l'Anduin, le Grand Fleuve" : "Anduin, the Great River";
          oc.font = `italic ${Math.round(14 * k)}px "IM Fell English", Georgia, serif`;
          const w = oc.measureText(nm).width;
          if (claim(q.x + 8, q.y - 8 * k, w, 16 * k)) {
            oc.globalAlpha = rA * clamp01((1.4 - S.dist) / 0.3);
            oc.textAlign = "left"; oc.textBaseline = "middle";
            oc.lineWidth = 3; oc.strokeStyle = "rgba(5,12,20,.8)"; oc.strokeText(nm, q.x + 8, q.y);
            oc.fillStyle = "#9fd0f0"; oc.fillText(nm, q.x + 8, q.y);
          }
        }
        oc.globalAlpha = 1;
      });
    }
    oc.restore();
  }
  // the journeys first, under every name
  if (S.jnyA > 0.01) journey(JOURNEYS.great, S.jny, S.jnyA, k, FR ? "les Elfes" : "the Elves");
  if (S.fingA > 0.01) journey(JOURNEYS.fingolfin, S.fing, S.fingA, k, "Fingolfin");
  if (S.losA > 0.01 && WORLD.places.losgar) burning(WORLD.places.losgar.a, S.losA, k, FR ? "les navires brûlent" : "the ships burn");
  if (S.westA > 0.01) journey(JOURNEYS.west, S.west, S.westA, k, FR ? "les derniers Elfes" : "the last Elves");
  if (S.cqA > 0.01 || S.fallN > 0.01) drawRuin(S, k);
  if (S.wrathA > 0.01) journey(JOURNEYS.wrath, S.wrath, S.wrathA, k, FR ? "l'armée des Valar" : "the Host of the Valar");
  if (S.fleetA > 0.01) journey(JOURNEYS.fleet, S.fleet, S.fleetA, k, "Ar-Pharazôn");
  if (S.fleeA > 0.01) journey(JOURNEYS.flee, S.flee, S.fleeA, k, "Elendil");
  if (S.ringA > 0.01) journey(JOURNEYS.ring, S.ring, S.ringA, k, FR ? "Frodon" : "Frodo");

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
  // (Oxford and Rome first: the two places this theory hangs on keep their names)
  if (S.gCtry > 0.01) {
    oc.save();
    oc.globalAlpha = S.gCtry;
    for (const an of ANCHORS) {
      const q = onE(an.at);
      if (!q) continue;
      oc.fillStyle = "#cfe6f5"; oc.beginPath(); oc.arc(q.x, q.y, 3.2, 0, 2 * Math.PI); oc.fill();
      oc.font = `italic ${Math.round(14 * k)}px "IM Fell English", Georgia, serif`;
      // (beside its dot where there is room: under the Shire's name, Oxford was printed over it)
      const w = oc.measureText(L(an.name)).width, fh = 14 * k;
      const spot = [[6, 4], [6, -4 - fh], [-6 - w, 4], [-6 - w, -4 - fh], [-w / 2, 8], [-w / 2, -8 - fh]]
        .find(([dx, dy]) => claim(q.x + dx, q.y + dy, w, fh));
      if (!spot) continue;
      oc.textAlign = "left"; oc.textBaseline = "top";
      oc.lineWidth = 3; oc.strokeStyle = "rgba(5,12,20,.8)"; oc.strokeText(L(an.name), q.x + spot[0], q.y + spot[1]);
      oc.fillStyle = "#cfe6f5"; oc.fillText(L(an.name), q.x + spot[0], q.y + spot[1]);
      oc.textBaseline = "middle";
    }
    oc.restore();
  }
  // (the Moon and the Sun named as they first rise: for a child, two lights in the sky are not yet the Moon and the Sun)
  for (const [g, a, name] of [[MOON, S.moonA, FR ? "la Lune" : "the Moon"], [SUN, S.sunA, FR ? "le Soleil" : "the Sun"]]) {
    if (!g.visible || a < 0.05) continue;
    const q = screen({ pos: g.position, n: camera.position.clone().sub(g.position).normalize() });
    if (!q) continue;
    oc.save(); oc.globalAlpha = a;
    oc.font = `italic ${Math.round(17 * k)}px "IM Fell English", Georgia, serif`;
    const w = oc.measureText(name).width, dy = 28 * k;
    if (claim(q.x - w / 2, q.y + dy - 9 * k, w, 18 * k, true)) {
      oc.textAlign = "center"; oc.textBaseline = "middle"; oc.lineWidth = 3; oc.strokeStyle = "rgba(5,12,20,.8)";
      oc.strokeText(name, q.x, q.y + dy); oc.fillStyle = "#f3ead2"; oc.fillText(name, q.x, q.y + dy);
    }
    oc.restore();
  }
  if (S.newlands > 0.01) {
    // (faded as Aman turns to the globe's rim: a long name anchored there hung out in space)
    // (at the middle of the strip, where the Americas meet: at Aman's own name, its north end, the name was pushed in onto
    // the ice by Middle-earth)
    const s3 = at3(planeE([-78, 10]), S.m, 0.003);
    const toCam = camera.position.clone().sub(s3.pos);
    const facing = S.m > 0.35 ? clamp01((toCam.dot(s3.n) / toCam.length() - 0.15) / 0.25) : 1;
    const q = screen(s3);
    if (q) {
      // (in two lines: Aman is a thin land, at the globe's rim, and in one line the name ran on over the sea onto
      // Middle-earth)
      const lines = L(NEW_LANDS).split(/ (?=\S+$)/);
      // (kept whole on the screen: on a phone it ran off the left edge)
      oc.font = `700 ${Math.round(19 * k)}px Cinzel, serif`;
      const hw = Math.max(...lines.map((l) => oc.measureText(l.toUpperCase()).width)) * 0.6 + 6;
      // (and moved in toward the world's middle by half its width, so it lies on the land, not over the rim)
      // (flat or bent: the world's middle as seen is the point of the bending ball, flat or round, nearest the eye)
      const R = 1 / Math.max(S.m, 0.05), o = new THREE.Vector3(0, -R, 0), up = camera.position.clone().sub(o).normalize();
      const c = screen({ pos: o.clone().addScaledVector(up, R), n: up });
      // (round, with Aman a thin strip at the rim, moved in it lay on Middle-earth's coast, naming the wrong land: it
      // stands out in the dark beside the rim instead, a line to the strip)
      const lead = S.m > 0.35 && facing < 0.75 && c;
      const a0 = { x: q.x, y: q.y };
      if (lead) {
        const dx = q.x - c.x, dy = q.y - c.y, d = Math.hypot(dx, dy) || 1;
        q.x += dx / d * (hw + 26); q.y += dy / d * (22 * k + 26);
      } else if (c) {
        const half = hw - 6;
        const dx = c.x - q.x, dy = c.y - q.y, d = Math.hypot(dx, dy) || 1;
        q.x += dx / d * Math.min(half, d * 0.5); q.y += dy / d * Math.min(half, d * 0.5);
      }
      q.x = Math.min(Math.max(q.x, hw), W - hw);
      q.y = Math.min(Math.max(q.y, 22 * k * lines.length), H - 22 * k * lines.length);
      oc.globalAlpha = S.newlands * (lead ? 1 : facing);
      if (lead) {
        // (the line from the strip to the name's nearest edge)
        const ex = Math.min(Math.max(a0.x, q.x - hw + 6), q.x + hw - 6), ey = Math.min(Math.max(a0.y, q.y - 11 * k * lines.length), q.y + 11 * k * lines.length);
        oc.save();
        oc.strokeStyle = "rgba(242,207,116,.8)"; oc.lineWidth = 1.4;
        oc.beginPath(); oc.moveTo(a0.x, a0.y); oc.lineTo(ex, ey); oc.stroke();
        oc.fillStyle = "#f2cf74"; oc.beginPath(); oc.arc(a0.x, a0.y, 3, 0, 2 * Math.PI); oc.fill();
        oc.restore();
      }
      lines.forEach((l, i) => label(q.x, q.y + (i - (lines.length - 1) / 2) * 22 * k, l, null, { big: true, size: k }));
      // (its room kept: drawn after it, the Straight Road's name was written over it as the world bent)
      boxes.push([q.x - hw, q.y - 22 * k * lines.length / 2 - 4, hw * 2, 22 * k * lines.length + 8]);
      oc.globalAlpha = 1;
    }
  }
  // (the Straight Road named while it shines: what the ribbon of light leaving the world is)
  if (road.visible && S.road > 0.35 && road.userData.mid) {
    // (out in space, past the rim: no horizon to hide behind, so its "normal" faces the camera)
    const q = screen({ pos: road.userData.mid, n: camera.position.clone().sub(road.userData.mid).normalize() });
    if (q) {
      const name = FR ? "le Droit Chemin" : "the Straight Road";
      oc.save(); oc.globalAlpha = smooth(clamp01((S.road - 0.35) / 0.4));
      oc.font = `italic ${Math.round(15 * k)}px "IM Fell English", Georgia, serif`;
      const w = oc.measureText(name).width;
      // (over the ribbon, out in the dark beyond the world's rim; under it if there is no room above)
      const spot = [-16 * k, 16 * k].find((dy) => claim(q.x - w / 2, q.y + dy - 9 * k, w, 18 * k, true));
      if (spot !== undefined) {
        oc.textAlign = "center"; oc.textBaseline = "middle"; oc.lineWidth = 3; oc.strokeStyle = "rgba(5,12,20,.8)";
        oc.strokeText(name, q.x, q.y + spot); oc.fillStyle = "#dbe9f7"; oc.fillText(name, q.x, q.y + spot);
      }
      oc.restore();
    }
  }
  if (S.gTA > 0.01) {
    for (const p of TA_ORDER) {
      const a = WORLD.ta[p.id];
      const pt = S.b > 0.5 || !a ? planeE(TA_NUDGE[p.id] ? [p.at[0] + TA_NUDGE[p.id][0], p.at[1] + TA_NUDGE[p.id][1]] : p.at) : planeA(a);
      const q = screen(at3(pt, S.m, 0.003));
      if (!q || q.f < 0.3) continue;
      const name = FR ? p.fr : p.name;
      oc.globalAlpha = S.gTA * smooth(clamp01((q.f - 0.3) / 0.4));
      if (p.kind === "big") {
        oc.font = `700 ${Math.round(14 * k)}px Cinzel, serif`;
        const w = oc.measureText(name.toUpperCase()).width + name.length * 2, h = 14 * k;
        // (a few spots round its point, within the land: at its point alone Mordor's name lost to Minas Tirith's and
        // Frodo's, and the Third Age never named it)
        const spot = [[0, 0], [0, 1.4], [0, -1.4], [0.35, 0.7], [-0.35, 0.7], [0.35, -0.7], [-0.35, -0.7], [0, 2.6]]
          .find(([fx, fy]) => claim(q.x + fx * w - w / 2, q.y + fy * h - h / 2, w, h));
        if (spot) label(q.x + spot[0] * w, q.y + spot[1] * h, name, null, { big: true, size: k * 0.72, color: "rgba(242,207,116,.85)" });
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
      // (Morgoth's fortresses and Aman's Trees and city named before today's countries: Iceland's own name took
      // Angband's room, Finland's Utumno's)
      early.clear();
      if (S.gReveal < 0.01 && warp.w > 0.98) for (const id of EARLY_END) {
        const n = NAMES[id], q = onA(n.a, 0.004, n.piece);
        if (!q || q.f < 0.3) continue;
        oc.globalAlpha = S.gCtry * smooth(clamp01((q.f - 0.3) / 0.4));
        const name = FR ? n.fr : n.en, earth = L(EARTH_OF[id]);
        oc.font = `600 ${Math.round(14 * k * 0.8)}px Cinzel, serif`;
        const wn = oc.measureText(name).width;
        oc.font = `italic ${Math.round(14 * k * 0.8)}px "IM Fell English", Georgia, serif`;
        const w = Math.max(oc.measureText(earth).width, wn) + 4;
        const sp = [[1, 0], [-1, 0], [0, -1], [0, 1]].find(([fx, fy]) => claim(q.x + (fx ? fx * (w / 2 + 8) : 0) - w / 2, q.y + fy * 22 * k - 12 * k, w, 28 * k));
        if (!sp) continue;
        early.add(id);
        oc.fillStyle = "#3b2a1a"; oc.beginPath(); oc.arc(q.x, q.y, 4.2, 0, 2 * Math.PI); oc.fill();
        oc.fillStyle = "#f2cf74"; oc.beginPath(); oc.arc(q.x, q.y, 2.8, 0, 2 * Math.PI); oc.fill();
        label(q.x + (sp[0] ? sp[0] * (w / 2 + 8) : 0), q.y + sp[1] * 22 * k - 4 * k, name, earth, { size: k * 0.8, earthAlpha: 1 });
      }
      oc.globalAlpha = S.gCtry * 0.9;
      for (const cn of NAMED) {
        const q = onE(cn.label);
        if (!q || q.f < 0.3) continue;
        oc.globalAlpha = S.gCtry * 0.9 * smooth(clamp01((q.f - 0.3) / 0.4));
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
  }

  // the Elves at Cuiviénen, and the roads of the Elder Days (drawn under the names)
  if (S.elves > 0.01) {
    const q = onA(NAMES.cuivienen.a, 0.004);
    if (q) {
      const tt = performance.now() / 1000;
      for (let i = 0; i < 22; i++) {
        const a = i * 2.39996, r = (6 + 26 * Math.sqrt((i + 0.5) / 22)) * k;
        const tw = 0.55 + 0.45 * Math.sin(tt * (1.3 + (i % 5) * 0.37) + i * 1.7);
        oc.globalAlpha = S.elves * tw;
        const x = q.x + Math.cos(a) * r, y = q.y + Math.sin(a) * r * 0.6 - 4;
        const gr = oc.createRadialGradient(x, y, 0, x, y, 5 * k);
        gr.addColorStop(0, "rgba(235,245,255,1)"); gr.addColorStop(1, "rgba(160,200,255,0)");
        oc.fillStyle = gr; oc.beginPath(); oc.arc(x, y, 5 * k, 0, 2 * Math.PI); oc.fill();
      }
      oc.globalAlpha = 1;
    }
  }
  // at the reveal: Númenor's shore, dashed, under the sea where it went down
  if (Math.max(S.gReveal, S.gCtry) > 0.01 && warp.w > 0.98) {
    oc.save();
    oc.globalAlpha = Math.max(S.gReveal, S.gCtry) * 0.8;
    oc.strokeStyle = "#f2d89a"; oc.lineWidth = 1.3; oc.setLineDash([4, 4]);
    for (const line of DATA.arda.sa.land) {
      oc.beginPath();
      let on = false;
      for (let i = 0; i < line.length; i++) {
        const q = onE(line[i], 0.001);
        if (q && on) oc.lineTo(q.x, q.y); else if (q) { oc.moveTo(q.x, q.y); on = true; } else on = false;
      }
      oc.stroke();
    }
    oc.restore();
  }

  // Arda's names, each in its part of the story; at the reveal, the Earth's name under it (and never before)
  const ardaK = k * clamp01(1.25 - S.dist * 0.05, 0.85, 1.25);
  // (places before ranges: the Iron Mountains' long name lay over Angband and took its room)
  const RANK = { lamp: 0, big: 1, sea: 2, place: 3, range: 4 };
  // (a place its chapter is about comes first: Cuiviénen lost its room to Helcar's name beside it when the Elves woke)
  // (and Almaren under the Lamps: "the Middle-earth" over its lake took its room)
  // (and Beleriand's four places its card names: under the land's own name Menegroth had no room)
  // (and at the reveal and after it, Aman's Trees and Tirion and Morgoth's fortresses before the seas' long names)
  const STAR_OF = S.t > 174 ? ["two-trees", "tirion", "utumno", "angband"] : S.t > 54 && S.t < 70 ? ["cuivienen"] : S.t > 15 && S.t < 31 ? ["almaren"]
    : S.t > 79 && S.t < 104 ? ["menegroth", "gondolin", "nargothrond", "angband"] : [];
  const rankOf = (n) => (STAR_OF.includes(n.id) ? -1 : RANK[n.kind]);
  const order = [...WORLD.names].sort((a, b) => rankOf(a) - rankOf(b));
  for (const n of order) {
    let a = (n.kind === "range" ? ERA.ranges : ERA[n.era] || ERA.arda)(S);
    // (the Elves' places are named only once they are there: their cities after the Great Journey, Cuiviénen once they
    // wake)
    if (NAME_FROM[n.id]) a *= smooth(clamp01((S.t - NAME_FROM[n.id]) / 1.2));
    if (NAME_TO[n.id]) a *= smooth(clamp01((NAME_TO[n.id] - S.t) / 1.2));
    if (NAME_GTO[n.id]) a *= gapGone(S, NAME_GTO[n.id]);
    if (n.id === "aman") a *= 1 - S.newlands;
    // (Utumno and the Iron Mountains were broken in the wars with Morgoth: gone with Beleriand)
    if (n.id === "ered-engrin") a *= 1 - S.bel;
    // (and out of the way while Ancalagon wheels over the mountains: his own name was left out under it)
    if (n.id === "ered-engrin") a *= 1 - smooth(clamp01((S.t - 95.6) / 0.8));
    // (the Pelóri and the Misty Mountains were raised after the Lamps fell: named once they stand)
    if (n.id === "pelori" || n.id === "misty-mountains") a *= 1 - S.pelGone;
    // (Utumno was broken by the Valar in the war for the Elves, soon after they awoke)
    if (n.id === "utumno") a *= smooth(clamp01((S.t - 23) / 2)) * (1 - smooth(clamp01((S.t - 61.5) / 2.5)));
    // (the towns of Beleriand and of Númenor go under with their land; only the land's own name stays a while, to say
    // what lay there)
    if (n.era === "fa" && n.kind !== "big") a *= 1 - smooth(clamp01((S.bel - 0.28) / 0.4));
    // (and come up with it: Andúnië's name hung over the empty sea while the island was still rising)
    if (n.era === "sa" && n.kind !== "big") a *= S.t > 113 ? smooth(clamp01((S.num - 0.2) / 0.5)) : smooth(clamp01((S.num - 0.7) / 0.3));
    // (while the land is one there is no Aman, no East Land nor Dark Land, and no sea between)
    if (n.piece || n.id === "belegaer" || n.id === "east-sea") a *= 1 - smooth(clamp01(S.join * 1.6));
    if (n.kind === "sea" && n.id !== "helcar" && n.id !== "ringil") a *= S.gArda;
    if (early.has(n.id) && S.gCtry > 0.01) continue;
    const earth = EARTH_OF[n.id];
    // (how much the Earth's name shows: at the reveal, and for the far ones to the end)
    const rv = earth ? Math.max(S.gReveal, KEEP_END.has(n.id) ? S.gCtry : 0) : 0;
    if (earth) a = Math.max(a, rv);
    if (a < 0.01) continue;
    // (a drowned land, shown only at the reveal: where this theory lays it on our map, west of Ireland, by the Azores)
    const sunk = SUNK[n.id] && rv > 0.01 && warp.w > 0.98 ? SUNK[n.id] : null;
    // (Númenor's own name goes over its southern arm: in the middle it hid the Meneltarma and Armenelos)
    // (a name whose piece was set off its point, Armenelos beside the Meneltarma: written at its piece)
    const pOff = PIECE_OFF[n.id];
    const at = n.id === "numenor" && !sunk ? [n.a[0] - 0.6, n.a[1] - 2.9] : pOff ? [n.a[0] + pOff[0], n.a[1] + pOff[1]] : n.a;
    const eAt = !sunk && EARTH_AT[n.id] && rv > 0.01 && warp.w > 0.98 ? EARTH_AT[n.id] : null;
    const q = sunk ? onE(sunk, 0.004) : eAt ? onE(eAt, 0.004) : onA(at, n.kind === "lamp" ? 0.16 : 0.004, n.piece);
    if (!q || q.f < 0.3) continue;
    oc.globalAlpha = a * smooth(clamp01((q.f - 0.3) / 0.4));
    const name = FR ? n.fr : n.en;
    const ea = rv;
    if (n.kind === "range" && earth && ea > 0.01) {
      // (a range with today's name under it, the Pelóri over the Appalachians)
      const fs = Math.round(12.5 * ardaK);
      oc.font = `600 ${fs}px Cinzel, serif`;
      const w = Math.max(oc.measureText(name).width, 90 * ardaK);
      if (claim(q.x - w / 2, q.y - fs, w, 34 * ardaK)) label(q.x, q.y, name, L(earth), { size: ardaK * 0.85, earthAlpha: ea, color: "#e6c9a0" });
    } else if (n.kind === "range") {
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
    } else if (n.kind === "place") {
      // (at the reveal a place says what it is today under its name)
      if (earth && ea > 0.01) {
        oc.fillStyle = "#f2cf74"; oc.beginPath(); oc.arc(q.x, q.y, 3, 0, 2 * Math.PI); oc.fill();
        oc.font = `600 ${Math.round(14 * ardaK)}px Cinzel, serif`;
        const w = oc.measureText(name).width;
        if (claim(q.x + 4, q.y - 10, w + 8, 34 * ardaK)) label(q.x + 6 + w / 2, q.y - 2, name, L(earth), { size: ardaK * 0.8, earthAlpha: ea });
      } else dot2(q, name, ardaK * 0.95);
    }
    else if (n.kind === "lamp") {
      oc.font = `600 ${Math.round(14 * ardaK)}px Cinzel, serif`;
      const w = oc.measureText(name).width;
      // (to the right of the flame: above it, Illuin's name ran into Utumno's, which lies north of it, as one name)
      if (claim(q.x + 12, q.y - 8, w, 16)) label(q.x + 12 + w / 2, q.y, name, null, { size: ardaK, color: "#fff3c8" });
    }
    else {
      oc.font = `700 ${Math.round(19 * ardaK)}px Cinzel, serif`;
      let w = oc.measureText(name).width * (n.kind === "big" ? 1.2 : 0.9);
      // (at the reveal, room for the Earth's name under it too: on a phone they ran into each other)
      if (earth && ea > 0.01) {
        oc.font = `italic ${Math.round(14 * ardaK)}px "IM Fell English", Georgia, serif`;
        w = Math.max(w, oc.measureText(L(earth)).width + 6);
      }
      // (a land's or a sea's name moved up or down a line where its own spot is taken, rather than left out)
      // (and, on the round world, slid in toward its middle before it is left out: on a phone the globe fills the
      // screen's width and "the Dark Land" or "Aman" near its rim ran past it, so the reveal named almost nothing)
      const gx = globeOnScreen ? Math.sign(globeOnScreen.x - q.x) : 0;
      let dy, dx = 0;
      for (const sx of gx ? [0, 0.25] : [0]) {
        dy = [0, -30 * ardaK, 30 * ardaK].find((d) => claim(q.x + gx * sx * w - w / 2, q.y + d - 12 * ardaK, w, 34 * ardaK));
        if (dy !== undefined) { dx = gx * sx * w; break; }
      }
      if (dy === undefined) continue;
      q.y += dy; q.x += dx;
      label(q.x, q.y, name, earth ? L(earth) : null, { big: n.kind === "big", size: ardaK * (n.kind === "big" ? 1 : 1.05), earthAlpha: ea, color: n.kind === "sea" ? "#a9d7ee" : undefined });
    }
  }
  for (const f of late) { oc.save(); f(); oc.restore(); }
  // the film's title, over the opening
  if (S.title > 0.01) {
    oc.save();
    oc.globalAlpha = S.title;
    oc.textAlign = "center"; oc.textBaseline = "middle";
    const TITLE = (FR ? "Arda et notre Terre" : "Arda and our Earth").toUpperCase();
    let fs = Math.round(Math.min(52, W / 13));
    const setTitleFont = () => {
      oc.font = `700 ${fs}px Cinzel, serif`;
      if (oc.letterSpacing !== undefined) oc.letterSpacing = `${Math.round(fs * 0.12)}px`;
    };
    setTitleFont();
    // (kept inside the screen: on a phone the French title ran off both sides)
    const tw = oc.measureText(TITLE).width;
    if (tw > W * 0.9) { fs = Math.floor(fs * W * 0.9 / tw); setTitleFont(); }
    oc.shadowColor = "rgba(0,0,0,.85)"; oc.shadowBlur = 18;
    oc.fillStyle = "#f2d89a";
    const y = H * 0.2;
    oc.fillText(TITLE, W / 2, y);
    if (oc.letterSpacing !== undefined) oc.letterSpacing = "0px";
    oc.font = `italic ${Math.round(Math.max(13, fs * 0.42))}px "IM Fell English", Georgia, serif`;
    oc.fillStyle = "#d9c9a2";
    oc.fillText(FR ? "L'histoire du monde, depuis les Deux Lampes" : "The story of the world, from the Two Lamps", W / 2, y + fs * 0.95);
    oc.restore();
  }
  // Eärendil's star over the War of Wrath: named while it sails (at the reveal it says what it is today too)
  if (S.earA > 0.05 && S.earR <= 0.01 && STAR.visible) {
    v3.copy(STAR.position).project(camera);
    const x = (v3.x + 1) / 2 * W, y = (1 - v3.y) / 2 * H;
    oc.font = `600 ${Math.round(14 * k)}px Cinzel, serif`;
    const w = oc.measureText("Eärendil").width;
    if (v3.z < 1 && claim(x - w / 2, y + 12 * k, w, 18 * k, true)) {
      oc.save(); oc.globalAlpha = S.earA; label(x, y + 21 * k, "Eärendil", null, { size: k, color: "#e6f1ff" }); oc.restore();
    }
  }
  // (Ancalagon named as Eärendil is, while he flies: near black on the battle's dark sky he was not to be told from it)
  const anc = ANCALAGON?.holder;
  if (anc?.visible && S.ancF < 0.6) {
    v3.setFromMatrixPosition(anc.matrixWorld).project(camera);
    const x = (v3.x + 1) / 2 * W, y = (1 - v3.y) / 2 * H, nm = FR ? "Ancalagon le Noir" : "Ancalagon the Black";
    oc.font = `600 ${Math.round(14 * k)}px Cinzel, serif`;
    const w = oc.measureText(nm).width;
    if (v3.z < 1 && claim(x - w / 2, y + 18 * k, w, 18 * k, true)) {
      oc.save(); oc.globalAlpha = smooth(clamp01((0.6 - S.ancF) / 0.3)) * Math.min(1, anc.scale.x / 0.5);
      label(x, y + 27 * k, nm, null, { size: k, color: "#ff9a7a" }); oc.restore();
    }
  }
  // Eärendil's star at the reveal: Venus
  if (S.earR > 0.01 && STAR.visible) {
    v3.copy(STAR.position).project(camera);
    const x = (v3.x + 1) / 2 * W, y = (1 - v3.y) / 2 * H;
    if (v3.z < 1) { oc.globalAlpha = S.earR; label(x, y + 22 * k, "Eärendil", FR ? "Vénus" : "Venus", { size: k * 0.85 }); }
  }
  oc.globalAlpha = 1;
}

// --- the timeline and the controls: the atlas's own story card and title cartouche ------------------------------------

let T = 0, cur = -1, playing = true, voice = canSpeak && localStorage.getItem("ardacarta.voice") === "1", waitingVoice = false;
// (the Music of the Ainur: see the loop's start)
let music = null;
const musicHint = document.createElement("button");
musicHint.type = "button"; musicHint.className = "music-hint"; musicHint.hidden = true;
musicHint.textContent = FR ? "♪ Touchez pour entendre la Musique des Ainur" : "♪ Tap to hear the Music of the Ainur";
document.body.append(musicHint);
function hushMusic() { music?.stop(); music = null; musicHint.hidden = true; }
const $ = (id) => document.getElementById(id);
const bar = $("bar"), fill = $("fill");
// the card's timeline (the realms' one): a dot for each chapter
const dots = CHAPTERS.map((ch, i) => {
  const b = document.createElement("button");
  b.type = "button";
  b.title = L(ch.title);
  b.innerHTML = "<i></i><span></span>";
  b.querySelector("span").textContent = L(ch.short || ch.title);
  b.addEventListener("click", () => seek(ch.t));
  $("timeline").appendChild(b);
  return b;
});
// the menu: the chapters, as the atlas's seals
const seals = CHAPTERS.map((ch) => {
  const b = document.createElement("button");
  b.type = "button";
  b.className = "seal";
  b.innerHTML = "<b></b><small></small>";
  b.querySelector("b").textContent = L(ch.title);
  b.querySelector("small").textContent = L(ch.when);
  b.addEventListener("click", () => { seek(ch.t); setPlaying(true); openMenu(false); });
  $("chapters").appendChild(b);
  return b;
});
function openMenu(o) {
  $("cartouche").classList.toggle("open", o);
  $("menu-toggle").setAttribute("aria-expanded", String(o));
}
$("menu-toggle").addEventListener("click", () => openMenu(!$("cartouche").classList.contains("open")));
function showCard() {
  const sc = CHAPTERS[cur];
  $("scene-title").textContent = L(sc.title);
  $("when").textContent = `${cur + 1} / ${CHAPTERS.length} · ${L(sc.when)}`;
  $("text").textContent = L(sc.arda);
  $("source").textContent = L(sc.source);
  $("source").hidden = !sc.source;
  dots.forEach((d, i) => d.setAttribute("aria-pressed", String(i === cur)));
  seals.forEach((d, i) => d.setAttribute("aria-pressed", String(i === cur)));
  dots[cur].scrollIntoView?.({ block: "nearest", inline: "nearest" });
  frameView();
  $("prev").disabled = T < 0.5;
  $("next").disabled = cur === CHAPTERS.length - 1;
  if (voice) {
    waitingVoice = true;
    speak(`${L(sc.title)}. ${L(sc.arda)}`, () => { waitingVoice = false; });
  }
}
function seek(t) {
  T = clamp01(t, 0, END);
  hushMusic();
  user.yaw = 0; user.pitch = 0; user.zoom = 1; user.pan = [0, 0]; user.vx = user.vy = 0;
  $("pop").hidden = true;
  if (voice) { stopSpeaking(); waitingVoice = false; }
  cur = -1;
}
function setPlaying(p) {
  playing = p;
  $("play").textContent = p ? "❚❚" : "▶";
  $("play").setAttribute("aria-label", p ? (FR ? "Pause" : "Pause") : (FR ? "Lecture" : "Play"));
}
$("prev").addEventListener("click", () => { const i = chapterAt(T); seek(CHAPTERS[T - CHAPTERS[i].t > 2 || !i ? i : i - 1].t); });
$("next").addEventListener("click", () => seek(CHAPTERS[Math.min(CHAPTERS.length - 1, chapterAt(T) + 1)].t));
$("play").addEventListener("click", () => { if (!playing && T >= END) seek(0); setPlaying(!playing); if (!playing) hushMusic(); });
{
  let down = false;
  const at = (e) => { const r = bar.getBoundingClientRect(); seek(clamp01((e.clientX - r.left) / r.width) * END); };
  bar.addEventListener("pointerdown", (e) => { down = true; bar.setPointerCapture(e.pointerId); at(e); });
  bar.addEventListener("pointermove", (e) => { if (down) at(e); });
  bar.addEventListener("pointerup", () => { down = false; });
  bar.addEventListener("pointercancel", () => { down = false; });
}
function showVoice() {
  $("voice").setAttribute("aria-pressed", String(voice));
  $("voice").textContent = voice ? "🔊" : "🔈";
  $("voice").title = voice ? (FR ? "Arrêter la lecture" : "Stop reading aloud") : (FR ? "Lire à voix haute" : "Read aloud");
}
if (!canSpeak) $("voice").hidden = true;
showVoice();
$("voice").addEventListener("click", () => {
  voice = !voice;
  localStorage.setItem("ardacarta.voice", voice ? "1" : "0");
  showVoice();
  if (voice) showCard(); else { stopSpeaking(); waitingVoice = false; }
  music?.volume(voice ? 0.4 : 0.8);
});
addEventListener("keydown", (e) => {
  if (e.key === "ArrowRight") $("next").click();
  else if (e.key === "ArrowLeft") $("prev").click();
  else if (e.key === " ") { e.preventDefault(); $("play").click(); }
  else if (e.key === "Escape") openMenu(false);
});
for (const b of document.querySelectorAll(".lang-switch button")) {
  b.setAttribute("aria-pressed", String((b.dataset.lang === "fr") === FR));
  b.addEventListener("click", () => setLang(b.dataset.lang));
}
if (FR) {
  document.documentElement.lang = "fr";
  document.title = "Ardacarta · Arda et notre Terre";
  $("title").textContent = "Arda et notre Terre";
  $("atlas-sub").textContent = "Une théorie de fans, pas la carte de Tolkien";
  $("chapters-head").textContent = "Chapitres";
  $("back-word").textContent = "Retour à l'atlas";
  $("menu-toggle").setAttribute("aria-label", "Ouvrir le menu");
  $("prev").setAttribute("aria-label", "Chapitre précédent");
  $("next").setAttribute("aria-label", "Chapitre suivant");
  $("bar").setAttribute("aria-label", "Avancer dans le film");
}
// The viewer's hand, as on the atlas's map: one finger (or the left button) drags the map, and on the globe turns it
// under the finger; two fingers pinch to zoom about the point between them, twist to turn the view and slide up or
// down together to tilt it; the wheel zooms toward the cursor; the right button (or shift) turns and tilts; a double tap
// comes closer. A tap on a place says what it is. (Before, a drag swung the camera round a fixed point: on the round
// world it spun in place, and nothing could be brought to the middle.)
/** Drag the ground under the screen by (dx, dy) pixels: the point of the plane the camera looks at moves the other way. */
function panBy(dx, dy) {
  if (!cam) return;
  const k = 2 * cam.dist * Math.tan(camera.fov * D / 2) / H;
  const right = cam.fwd.clone().cross(cam.n).normalize();
  const d3 = right.multiplyScalar(-dx * k).addScaledVector(cam.fwd, dy * k / Math.max(Math.cos(cam.pitch), 0.35));
  // (the plane's own directions there, on the world as it is bent now)
  const e = 0.002;
  const a = at3([cam.p[0] + e, cam.p[1]], cam.m).pos.sub(cam.s.pos).divideScalar(e);
  const b = at3([cam.p[0], cam.p[1] + e], cam.m).pos.sub(cam.s.pos).divideScalar(e);
  const aa = a.dot(a), ab = a.dot(b), bb = b.dot(b), det = aa * bb - ab * ab;
  if (det < 1e-12) return;
  const ad = a.dot(d3), bd = b.dot(d3);
  user.pan[0] += (bb * ad - ab * bd) / det;
  user.pan[1] += (aa * bd - ab * ad) / det;
  user.touched = performance.now();
}
/** Zoom by f about a point of the screen (it stays under the finger or the cursor). */
function zoomAbout(f, x, y) {
  const z = clamp01(user.zoom * f, 0.25, 3);
  const g = z / user.zoom;
  user.zoom = z;
  const c = cam && screen(cam.s);
  if (c) panBy((c.x - x) * (1 - g), (c.y - y) * (1 - g));
  user.touched = performance.now();
}
// (as the atlas's right button: dragged right, the near side of the map comes round to the right; dragged down, the
// view looks more straight down)
const turnBy = (dx, dy) => {
  user.yaw += dx * 0.25;
  user.pitch = clamp01(user.pitch - dy * 0.2, -80, 80);
  user.touched = performance.now();
};
{
  const pts = new Map();
  let dragged = 0, mode = null, gesture = null, lastTap = null, last = null;
  const two = () => {
    const [p, q] = [...pts.values()];
    return { d: Math.hypot(q[0] - p[0], q[1] - p[1]), a: Math.atan2(q[1] - p[1], q[0] - p[0]), mx: (p[0] + q[0]) / 2, my: (p[1] + q[1]) / 2, p, q };
  };
  canvas.addEventListener("contextmenu", (e) => e.preventDefault());
  canvas.addEventListener("pointerdown", (e) => {
    try { canvas.setPointerCapture(e.pointerId); } catch { /* (a pointer already gone) */ }
    pts.set(e.pointerId, [e.clientX, e.clientY]);
    user.vx = user.vy = 0;
    user.held = true;
    if (pts.size === 1) {
      dragged = 0;
      mode = e.button === 2 || e.shiftKey || e.ctrlKey ? "turn" : "pan";
      last = { t: performance.now(), x: e.clientX, y: e.clientY };
    } else if (pts.size === 2) {
      const g = two();
      gesture = { mode: null, d: g.d, a: g.a, mx: g.mx, my: g.my, s1: [...g.p], s2: [...g.q], d0: g.d };
      dragged = 99;          // (two fingers are never a tap)
    }
  });
  canvas.addEventListener("pointermove", (e) => {
    const old = pts.get(e.pointerId);
    if (!old) return;
    const dx = e.clientX - old[0], dy = e.clientY - old[1];
    pts.set(e.pointerId, [e.clientX, e.clientY]);
    if (pts.size === 2 && gesture) {
      const g = two();
      if (!gesture.mode) {
        // (which gesture, once the fingers have moved a little: both rising or falling together, their spacing kept,
        // is a tilt; anything else a pinch and twist; the atlas's rule)
        const dy1 = g.p[1] - gesture.s1[1], dy2 = g.q[1] - gesture.s2[1], dd = Math.abs(g.d - gesture.d0);
        let tw = g.a - gesture.a;
        tw = Math.abs(Math.atan2(Math.sin(tw), Math.cos(tw))) * g.d / 2;
        const my = (dy1 + dy2) / 2;
        if (Math.max(Math.abs(dy1), Math.abs(dy2), dd, tw) < 10) return;
        // (the fingers' moves come one at a time: both must have risen or fallen, the second perhaps only a little)
        gesture.mode = dy1 * dy2 > 0 && Math.abs(my) > 5 && Math.abs(my) > 1.4 * dd && Math.abs(my) > 1.4 * tw ? "tilt" : "pinch";
      } else if (gesture.mode === "pinch") {
        zoomAbout(gesture.d / Math.max(g.d, 1), g.mx, g.my);
        panBy(g.mx - gesture.mx, g.my - gesture.my);
        let da = g.a - gesture.a;
        da = Math.atan2(Math.sin(da), Math.cos(da));
        user.yaw -= da / D;          // (the map turns with the fingers)
      } else {
        turnBy(0, (g.my - gesture.my) * 1.2);     // (two fingers up: toward the horizon)
      }
      gesture.d = g.d; gesture.a = g.a; gesture.mx = g.mx; gesture.my = g.my;
      return;
    }
    if (pts.size !== 1) return;
    dragged += Math.abs(dx) + Math.abs(dy);
    if (mode === "turn") { turnBy(dx, dy); return; }
    panBy(dx, dy);
    // (the speed of the last moves: let go while moving, the map glides on a little)
    // (over at least 16 ms, and no faster than ~0.8 screen widths a second: events a millisecond apart made it
    // thousands of pixels a second, and the globe spun round several times the wrong way)
    const now = performance.now(), dt = Math.max(16, now - last.t);
    const vmax = 0.8 * W;
    user.vx = clamp01(lerp(user.vx, dx / dt * 1000, 0.5), -vmax, vmax);
    user.vy = clamp01(lerp(user.vy, dy / dt * 1000, 0.5), -vmax, vmax);
    last = { t: now, x: e.clientX, y: e.clientY };
  });
  const up = (e) => {
    if (!pts.has(e.pointerId)) return;
    pts.delete(e.pointerId);
    if (pts.size < 2) gesture = null;
    if (pts.size === 0) {
      user.held = false;
      if (mode !== "pan" || performance.now() - (last?.t ?? 0) > 80) user.vx = user.vy = 0;
      if (dragged < 6 && e.type === "pointerup") {
        // a double tap (or double click) comes closer to the spot; a single one says what is there
        const now = performance.now();
        if (lastTap && now - lastTap.t < 320 && Math.hypot(e.clientX - lastTap.x, e.clientY - lastTap.y) < 30) {
          zoomAbout(0.45, e.clientX, e.clientY);
          lastTap = null;
        } else {
          lastTap = { t: now, x: e.clientX, y: e.clientY };
          tap(e.clientX, e.clientY);
        }
      }
      mode = null;
    }
  };
  canvas.addEventListener("pointerup", up);
  canvas.addEventListener("pointercancel", up);
  canvas.addEventListener("wheel", (e) => {
    e.preventDefault();
    const dy = clamp01(e.deltaY * (e.deltaMode === 1 ? 33 : e.deltaMode === 2 ? 800 : 1), -250, 250);
    zoomAbout(Math.exp(dy * 0.0012), e.clientX, e.clientY);
  }, { passive: false });
}
/** Each frame: the glide after a flung drag. */
function stepUser(dt) {
  if (user.held) return;          // (while a hand is on the map, the drag itself moves it)
  if (Math.abs(user.vx) + Math.abs(user.vy) < 5) { user.vx = user.vy = 0; return; }
  panBy(user.vx * dt, user.vy * dt);
  const f = Math.exp(-dt / 0.18);
  user.vx *= f; user.vy *= f;
}
function tap(x, y) {
  const pop = $("pop");
  let best = null, bd = 28;
  for (const h of placeHits) { const d = Math.hypot(h.x - x, h.y - y); if (d < bd) { bd = d; best = h; } }
  if (!best) { pop.hidden = true; return; }
  const p = best.p, name = FR ? p.fr : p.name;
  // (where it is today: only once the film has told it, at the very end)
  const told = S.gCtry > 0.5;
  const today = told && p.today ? (p.today.sea
    ? (FR ? `Aujourd'hui : en mer, au large de ${p.today.fr}` : `Today: at sea, off ${p.today.en}`)
    : (FR ? `Aujourd'hui : ${p.today.fr}` : `Today: ${p.today.en}`)) : "";
  pop.innerHTML = "";
  const b = document.createElement("b"); b.textContent = name; pop.appendChild(b);
  if (today) pop.appendChild(document.createTextNode(today));
  if (told && p.tolkien) { const i = document.createElement("i"); i.textContent = (FR ? "Tolkien : " : "Tolkien: ") + L(p.tolkien); pop.appendChild(i); }
  if (told && p.theory) { const i = document.createElement("i"); i.textContent = L(p.theory); pop.appendChild(i); }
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
// The Music of the Ainur under the film's first minute: the atlas's own (music.js), made in the browser. Its discord
// breaks in as Melkor comes against the Lamps, its second theme after their fall, its slow third with the Trees. Only
// from the film's start: browsers make sound only after a touch, and one in its first seconds starts it; later, the
// film is let be. Hushed by a pause or a jump; quieter under the reading voice.
if (T < 1 && !params.has("nomusic")) {
  music = buildMusic({ always: true, allow: () => T < 9 && playing, volume: voice ? 0.4 : 0.8,
    onHint: (show) => { musicHint.hidden = !show; } });
}
// (?speed=N with &dev: the film N times faster, for running through it while checking)
const SPEED = params.has("dev") ? Math.max(0.1, +params.get("speed") || 1) : 1;
const SET = params.has("dev") && params.get("set") ? params.get("set").split(",").map((kv) => kv.split(":")).map(([k, v]) => [k, +v]) : null;
let lastT = performance.now();
// Frames drawn: at most quality.fps a second (a screen refreshed 120 or 144 times a second drew the whole film that
// often, and a computer's fans ran), and 15 once the film is paused and nothing has moved for a while (the water and
// the Elves' lights still stir, gently). Any touch, click, wheel or key wakes it at once. (?fps: every refresh)
let lastDraw = 0, wokeAt = performance.now();
// (and a little coarser while the film plays: on a sharp screen, 2.4 million pixels lit and carved every frame for
// four minutes; a still picture, paused, at the full sharpness. ?pr: always the full)
const PR_PLAY = params.has("pr") ? DPR : Math.min(DPR, Math.max(1, quality.pixelRatio - 0.25));
let prNow = DPR;
const PACE = !params.has("fps");
for (const ev of ["pointerdown", "pointermove", "wheel", "keydown", "touchstart"]) addEventListener(ev, () => { wokeAt = performance.now(); }, { passive: true, capture: true });
const clock0 = lastT;
function frame() {
  const now = performance.now();
  if (PACE && opened) {
    const idle = !playing && !homing && !user.held && Math.abs(user.vx) + Math.abs(user.vy) < 1e-5 && now - wokeAt > 1500;
    if (now - lastDraw < 1000 / (idle ? Math.min(15, quality.idleFps) : quality.fps) - 3) return;
  }
  lastDraw = now;
  const prWant = playing && opened ? PR_PLAY : DPR;
  if (prWant !== prNow) { prNow = prWant; renderer.setPixelRatio(prNow); }
  // (the frame is drawn to the screen: the warm-up's compile sets its own render target and may leave it set)
  if (renderer.getRenderTarget() !== null) renderer.setRenderTarget(null);
  const rdt = Math.min(0.1, (now - lastT) / 1000), dt = rdt * SPEED;
  lastT = now;
  stepUser(rdt);
  if (!musicHint.hidden && T > 9) musicHint.hidden = true;
  // (a new chapter, while the film plays: the view the viewer moved goes back to the film's, gently, unless a hand is
  // still on it)
  if (homing) {
    if (user.touched > homing) homing = 0;
    else {
      const f = Math.exp(-rdt / 0.7);
      user.pan = [user.pan[0] * f, user.pan[1] * f];
      user.yaw *= f; user.pitch *= f; user.zoom = Math.exp(Math.log(user.zoom) * f);
      if (Math.abs(user.yaw) + Math.abs(user.pitch) + Math.abs(Math.log(user.zoom)) + Math.hypot(...user.pan) * 50 < 0.02) homing = 0;
    }
  }
  // (the film starts once a frame has been drawn with none of the opening's shaders pending; 20 s at most)
  if (!opened && ((pendingPipes === 0 && drawnFrames >= 2) || now > openBy)) { opened = true; warmUp(); }
  if (playing && opened) {
    const next = T + dt;
    const i = chapterAt(T);
    const edge = i + 1 < CHAPTERS.length ? CHAPTERS[i + 1].t : Infinity;
    if (!(waitingVoice && next >= edge)) T = Math.min(END, next);
    if (T >= END) setPlaying(false);
  }
  const ci = chapterAt(T);
  if (ci !== cur) {
    if (playing && cur >= 0) homing = performance.now();
    cur = ci; showCard();
  }
  fill.style.width = `${T / END * 100}%`;
  S = stateFor(T);
  warp.setW(S.w, S.wMe);
  for (const k of ["w", "wMe", "b", "bc", "bFar", "bcFar", "m", "lamps", "bel", "num", "fire", "ekkaia", "dim", "grid", "fade", "join", "ice", "spring", "barren", "pelGone", "wave", "eressea", "dark", "darkR"]) U[k].value = S[k];
  // (Middle-earth's ranges standing over Europe at the very end, with today's countries)
  U.meEnd.value = S.gCtry;
  // (dev: &set=bFar:0,b:1 holds world uniforms, to find what draws what)
  if (SET) for (const [k, v] of SET) if (U[k]) U[k].value = v;
  // (the relief drawn higher the farther the eye: seen whole, the ranges must still stand out)
  // (our Earth's own ranges less so: the Himalaya stood out of the globe's rim like a fin)
  // (and lower close up: at 18 times, a range seen from near stood up as a wall; the atlas draws its own nearer life-size)
  // (no lower than 0.6 of it: the atlas draws its ranges 9 times their height close up, and at ~5 the Misty Mountains,
  // dales carved, were a low grey bank)
  const far = clamp01(S.dist * user.zoom / KDIV, 0.6, 6);
  // (from afar as the distance to the power 0.65: in step with it, at the Third Age's view the ranges stood 40 times
  // their height, walls of stone with flat tops)
  U.k.value = S.k * (1 - 0.4 * S.m) * (1 - 0.3 * S.b * S.m) * (far > 1 ? Math.pow(far, KPOW) : far);
  // (the peaks grow less with the distance than the ground: drawn as tall as it, from afar the ranges stood like
  // palisades of stakes)
  U.kPeak.value = U.k.value / Math.pow(Math.max(far, 1), 0.4);
  U.ambient.value.setScalar(S.amb).multiply(new THREE.Color(lerp(1, 0.55, S.night), lerp(1, 0.62, S.night), lerp(1, 0.95, S.night)));
  U.sun.value = S.sun + 0.9 * S.m * (S.sun > 0.01 ? 0 : 1);
  starU.value = S.stars;
  rimU.value = S.ekkaia * S.fade * (1 - clamp01(S.m * 20));
  rim.visible = rimU.value > 0.01;
  airU.value = smooth(clamp01((S.m - 0.93) / 0.07)) * S.fade;
  air.visible = airU.value > 0.01;
  if (clouds) { cloudU.value = S.clouds * airU.value; clouds.visible = cloudU.value > 0.01; }
  postUniforms.night.value = S.night;
  // (the Lamps' glow is for the far view; close over the land between them it bleached the Spring of Arda to cream)
  const lampGlow = S.lampI * (0.3 + 0.7 * smooth(clamp01((S.dist * user.zoom - 0.8) / 1.6)));
  postUniforms.glow.value = 0.22 + 0.4 * Math.max(lampGlow, S.treesI * 0.25, S.fire);
  const pf = PROF ? performance.now() : 0;
  world.updateField(renderer);
  if (PROF) prof("field", pf);
  if (woods) {
    // (seen close: far off they would be specks, and cost as much)
    U.treesOn.value = smooth(clamp01((1.35 - S.dist * user.zoom) / 0.45));
    // (and smaller close up, with the pieces: at their full size the woods of Doriath stood over Menegroth like hills)
    woods.userData.size ??= U.treeSize.value;
    U.treeSize.value = woods.userData.size * clamp01(Math.pow(S.dist * user.zoom / 0.22, 0.7), 0.6, 1);
    for (const c of woods.children) c.visible = ((c.userData.kind >= 3 && !(NOPEAKS && c.userData.kind !== 4)) || U.treesOn.value > 0.01) && !(NOPEAKS_ALL && c.userData.kind >= 3);
  }
  let p0 = PROF ? performance.now() : 0;
  placeObjects(S, (now - clock0) / 1000);
  if (PROF) p0 = prof("objects", p0);
  placePieces(S, S.t);
  if (PROF) p0 = prof("pieces", p0);
  cameraAt(S);
  if (PROF) p0 = prof("camera", p0);
  placeRivers(S, S.gTA * (1 - S.gCtry), S.gBel * (1 - smooth(clamp01((S.bel - 0.1) / 0.45))) * clamp01((1.3 - S.dist) / 0.4));
  if (PROF) p0 = prof("rivers", p0);
  post.render();
  if (PROF) p0 = prof("render", p0);
  drawnFrames++;
  drawNames(S);
  if (PROF) { prof("names", p0); PROF.frames++; }
}
// (dev: &prof times the frame's parts, window.__prof: ms per part, summed, and frames)
const PROF = params.has("dev") && params.has("prof") ? (window.__prof = { frames: 0 }) : null;
function prof(k, t0) { const t = performance.now(); PROF[k] = (PROF[k] || 0) + t - t0; return t; }
let drawnFrames = 0;
// Once the film has opened, the shaders not yet built are compiled in the background (as the atlas's warmUp): the fine
// ground under a close view, the woods, the effects. Cold, the fine ground's took ~10 s: where it lies the world's mesh
// gives way, and the first close view (Angband) showed the pieces floating in black till it was ready. Hidden and
// culled objects are shown for the synchronous gather only, and compiled for the scene pass's render target (a shader
// is built for its target: three.js's own frame buffer would build copies never used; docs/PERFORMANCE.md rule 15).
let warmTarget = null;
function compileForPost(object) {
  const sp = post.scenePass;
  if (!sp) return renderer.compileAsync(object, camera, scene);
  const rt = renderer.getRenderTarget(), mrt = renderer.getMRT(), ctx = renderer.contextNode;
  if (!warmTarget) { warmTarget = sp.renderTarget.clone(); warmTarget.setSize(4, 4); }
  renderer.setRenderTarget(warmTarget);
  renderer.setMRT(sp.getMRT());
  if (sp.contextNode !== null && typeof sp._getContextNode === "function") renderer.contextNode = sp._getContextNode(renderer);
  try { return renderer.compileAsync(object, camera, scene); }
  finally { renderer.setRenderTarget(rt); renderer.setMRT(mrt); renderer.contextNode = ctx; }
}
async function warmUp() {
  if (params.has("nowarm")) return;
  await Promise.all([piecesLoaded, woodsLoaded]).catch(() => {});
  const t0 = performance.now(), undo = [];
  scene.traverse((o) => {
    if (o.isMesh && o.geometry && !o.geometry.attributes.position && !o.geometry.isInstancedBufferGeometry) return;
    if (!o.visible) { undo.push([o, "visible", false]); o.visible = true; }
    if ((o.isMesh || o.isSprite || o.isLine) && o.frustumCulled) { undo.push([o, "frustumCulled", true]); o.frustumCulled = false; }
    if (o.isInstancedMesh && o.count === 0) { undo.push([o, "count", 0]); o.count = 1; }
    if (o.geometry?.isInstancedBufferGeometry && o.geometry.instanceCount === 0) { undo.push([o.geometry, "instanceCount", 0]); o.geometry.instanceCount = 1; }
  });
  // (not the pieces: compiling uploads every one's geometry at once, which a phone cannot spare; a piece whose shader is
  // not ready only comes a moment late)
  undo.push([piecesRoot, "visible", piecesRoot.visible]);
  piecesRoot.visible = false;
  let compiling;
  try { compiling = compileForPost(scene); } catch (e) { console.warn("[earth] warm-up", e); }
  for (const [o, k, v] of undo.reverse()) o[k] = v;
  try { await compiling; } catch (e) { console.warn("[earth] warm-up", e); }
  renderer.setRenderTarget(null);
  console.info(`[earth] the rest compiled in the background in ${((performance.now() - t0) / 1000).toFixed(1)}s`);
}
renderer.setAnimationLoop(frame);
if (params.has("dev")) window.__earth = { PIECES, MARCHERS, U, camera, scene, stateAt, warp, F, WORLD, onA: (ll) => onA(ll), onE: (ll) => onE(ll), get globe() { return globeOnScreen; }, world, renderer, panBy, user, get cam() { return cam; }, lookAt: (e, zoom = 0.15) => { const q = piecePlane(e, S), c = cam.p; user.pan = [user.pan[0] + q[0] - c[0], user.pan[1] + q[1] - c[1]]; user.zoom = zoom; }, get ship() { return roadShip; }, get T() { return T; }, seek, get music() { return music; }, get boxes() { return boxes; }, postUniforms, };
