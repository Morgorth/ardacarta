// Arda and our Earth (earth.html): the fan theory that Arda is our own world long ago, told as one animation.
//
// The story follows Arda's own history, and the Earth's geology moves underneath it: the Two Lamps on one land
// (Pangaea), the Lamps thrown down (Pangaea breaks), Aman beyond the Sundering Seas (the Americas beyond the
// Atlantic), the Helcaraxë (Greenland), Beleriand and its drowning, Númenor (near the Azores: Atalantë), the Downfall
// when the flat world is made round, and Middle-earth laid on Europe by Tolkien's own anchor (Letters 294).
//
// How it is drawn:
//  * The world is one WebGL mesh, a grid of longitude and latitude in the view's frame. Its vertex shader blends two
//    positions: the Mollweide map (the flat, oval world) and the sphere (the round one), so the Downfall literally
//    bends the map into a globe. The depth test hides the far side.
//  * The land is a texture in plain longitude and latitude (R land, G shelf, B Aman's light), redrawn whenever the
//    continents move: each country turns with its plate (tools/earth_data.py fitted the rotations), and the shader
//    paints it by latitude, so Antarctica only freezes once it reaches the pole.
//  * Everything Arda (coasts, ranges, rivers, names, the Lamps) is drawn over it on a 2D canvas, projected by the same
//    formulas in JavaScript.
import "@fontsource/cinzel/600.css";
import "@fontsource/cinzel/700.css";
import "@fontsource/im-fell-english/400.css";
import "@fontsource/im-fell-english/400-italic.css";
import "./earth.css";
import * as THREE from "three";
import DATA from "./earth-data.json";
import { FR, setLang } from "../i18n.js";
import { speak, stopSpeaking, canSpeak } from "../speech.js";

const L = (o) => (o ? (FR ? o.fr : o.en) : "");
const D = Math.PI / 180;
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const lerp = (a, b, t) => a + (b - a) * t;
const smooth = (t) => t * t * (3 - 2 * t);
const wrapPI = (a) => a - 2 * Math.PI * Math.floor((a + Math.PI) / (2 * Math.PI));

// --- the story -----------------------------------------------------------------------------------------------------

// Every number the picture depends on. A scene moves them from where the last one left them to its own `state`,
// over its first `trans` seconds (or over `timing[prop]`, [from, to] seconds, for one of them).
const START = {
  age: 250, m: 0, lon: -10, lat: 0, zoom: 1, lamps: 1, dark: 1, gLamps: 1, gPangaea: 1, gSunder: 0, aman: 0,
  gHelc: 0, gBel: 0, belSink: 0, gNum: 0, numRise: 0, numSink: 0, newlands: 0, gTA: 0, gCtry: 0, dim: 0,
};

const SCENES = [
  {
    when: { en: "The Spring of Arda · 250 million years ago", fr: "Le Printemps d'Arda · il y a 250 millions d'années" },
    title: { en: "The Two Lamps", fr: "Les Deux Lampes" },
    arda: {
      en: "In the beginning the world was flat, and all its land was one. The Valar set two great Lamps upon it: Illuin in the north, Ormal in the south. Between them, on the isle of Almaren, they lived in peace.",
      fr: "Au commencement, le monde était plat et toutes ses terres n'en faisaient qu'une. Les Valar y dressèrent deux immenses Lampes : Illuin au nord, Ormal au sud. Entre elles, sur l'île d'Almaren, ils vivaient en paix.",
    },
    earth: {
      en: "On our Earth too, about 250 million years ago, all the continents were joined in one: Pangaea, ringed by a single ocean.",
      fr: "Sur notre Terre aussi, il y a environ 250 millions d'années, tous les continents n'en formaient qu'un : la Pangée, entourée d'un seul océan.",
    },
    dur: 11, trans: 0.01, state: {},
  },
  {
    when: { en: "The fall of the Lamps · 200 million years ago", fr: "La chute des Lampes · il y a 200 millions d'années" },
    title: { en: "The Lamps fall", fr: "La chute des Lampes" },
    arda: {
      en: "Melkor came out of the dark and threw down the Lamps. Their fire burst over the land, the earth broke, and the seas rushed in.",
      fr: "Melkor surgit des ténèbres et renversa les Lampes. Leur feu se répandit, la terre se brisa et les mers s'engouffrèrent.",
    },
    earth: {
      en: "Pangaea began to tear apart. Long cracks opened and the sea filled them: the beginning of the Atlantic.",
      fr: "La Pangée commença à se déchirer. De longues failles s'ouvrirent et la mer les remplit : le début de l'Atlantique.",
    },
    dur: 11, trans: 10, state: { age: 150, lamps: 0, gLamps: 0, gPangaea: 0, dark: 0.55 },
    timing: { lamps: [1.2, 3.2], gLamps: [3, 5], age: [3, 11], dark: [3, 6], gPangaea: [4, 7] },
  },
  {
    when: { en: "The Years of the Trees · 150 to 50 million years ago", fr: "Les Années des Arbres · il y a 150 à 50 millions d'années" },
    title: { en: "The Sundering Seas", fr: "Les Mers qui séparent" },
    arda: {
      en: "The Valar went into the far West and made the land of Aman, walled by high mountains and lit by the Two Trees. Between Aman and Middle-earth lay the wide Great Sea, Belegaer.",
      fr: "Les Valar partirent tout à l'ouest et firent la terre d'Aman, gardée par de hautes montagnes et éclairée par les Deux Arbres. Entre Aman et la Terre du Milieu s'étendait la Grande Mer, Belegaer.",
    },
    earth: {
      en: "The Americas drifted west, away from Europe and Africa. The ocean between them, the Atlantic, grew wider and wider. It still does: a few centimetres every year.",
      fr: "Les Amériques dérivèrent vers l'ouest, loin de l'Europe et de l'Afrique. L'océan entre elles, l'Atlantique, devint de plus en plus large. Il s'élargit encore : de quelques centimètres chaque année.",
    },
    dur: 13, trans: 12, state: { age: 40, gSunder: 1, aman: 1, dark: 0 }, timing: { gSunder: [1, 4], aman: [1, 5], dark: [0, 4] },
  },
  {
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
    dur: 10, trans: 6, state: { age: 0, lon: -36, lat: 62, zoom: 4.5, gHelc: 1, gSunder: 0.6 }, timing: { gHelc: [3, 6] },
  },
  {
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
    dur: 12, trans: 5, state: { lon: -9, lat: 54, zoom: 12, gBel: 1, gHelc: 0, gSunder: 0, aman: 0.5, dim: 0.3 }, timing: { gBel: [2, 5] },
  },
  {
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
    dur: 11, trans: 8, state: { belSink: 1 }, timing: { belSink: [1.5, 8] },
  },
  {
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
    dur: 12, trans: 7, state: { lon: -31.5, lat: 41.6, zoom: 15, gNum: 1, numRise: 1, gBel: 0 }, timing: { gNum: [2, 3.5], numRise: [2, 7], gBel: [0, 2] },
  },
  {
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
    dur: 17, trans: 15, state: { numSink: 1, gNum: 0, aman: 0, newlands: 1, m: 1, lon: -25, lat: 22, zoom: 1, gSunder: 0, dim: 0 },
    // (Númenor sinks close up; then the whole flat world comes into view, and only then is it bent round)
    timing: { numSink: [0.5, 4], gNum: [3.5, 5], dim: [3, 6], aman: [5, 8], newlands: [7, 10], zoom: [3.5, 7.5], lon: [3.5, 7.5], lat: [3.5, 7.5], m: [8, 15] },
  },
  {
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
    dur: 14, trans: 7, state: { lon: 17, lat: 44.5, zoom: 4.6, gTA: 1, dim: 0.55, newlands: 0 }, timing: { gTA: [4, 7], dim: [4, 7] },
  },
  {
    when: { en: "Our time · about 6,000 years later", fr: "Notre époque · environ 6 000 ans plus tard" },
    title: { en: "Today", fr: "Aujourd'hui" },
    arda: {
      en: "Tolkien imagined about 6,000 years between the end of the Third Age and our own time. The coasts changed and the old names were forgotten…",
      fr: "Tolkien imaginait environ 6 000 ans entre la fin du Troisième Âge et notre époque. Les côtes ont changé et les vieux noms ont été oubliés…",
    },
    earth: {
      en: "…but if the theory is right, the Shire is in England, Rivendell in Germany, Isengard in the French Alps, Minas Tirith is Rome, Umbar lies by old Carthage, and Mount Doom smokes in Syria. Tap a place to see where it is today.",
      fr: "…mais si la théorie dit vrai, la Comté est en Angleterre, Fondcombe en Allemagne, l'Isengard dans les Alpes françaises, Minas Tirith est Rome, Umbar est près de l'ancienne Carthage, et la Montagne du Destin fume en Syrie. Touche un lieu pour voir où il est aujourd'hui.",
    },
    source: { en: "Letters, no. 211: \"I imagine the gap to be about 6000 years\"", fr: "Lettres, n° 211 : Tolkien imagine « environ 6 000 ans » d'écart" },
    dur: 16, trans: 5, state: { gCtry: 1, gTA: 0.75, dim: 0.15, zoom: 4.6, lon: 17, lat: 44 },
  },
];

// The end state of every scene, so any scene can be entered directly.
const ENDS = [];
{
  let s = { ...START };
  for (const sc of SCENES) { s = { ...s, ...sc.state }; ENDS.push(s); }
}

function stateAt(i, t) {
  const sc = SCENES[i], from = i ? ENDS[i - 1] : START, out = { ...from };
  for (const k of Object.keys(sc.state)) {
    const [a, b] = sc.timing?.[k] ?? [0, sc.trans];
    out[k] = lerp(from[k], sc.state[k], smooth(clamp((t - a) / Math.max(1e-3, b - a))));
  }
  return out;
}

// --- plates ----------------------------------------------------------------------------------------------------------

function axisMat(lat, lon, angDeg) {
  const k = [Math.cos(lat * D) * Math.cos(lon * D), Math.cos(lat * D) * Math.sin(lon * D), Math.sin(lat * D)];
  const a = angDeg * D, c = Math.cos(a), s = Math.sin(a), t = 1 - c;
  const [x, y, z] = k;
  return [t * x * x + c, t * x * y - s * z, t * x * z + s * y,
    t * x * y + s * z, t * y * y + c, t * y * z - s * x,
    t * x * z - s * y, t * y * z + s * x, t * z * z + c];
}
const mul = (A, B) => {
  const r = new Array(9);
  for (let i = 0; i < 3; i++) for (let j = 0; j < 3; j++) r[i * 3 + j] = A[i * 3] * B[j] + A[i * 3 + 1] * B[3 + j] + A[i * 3 + 2] * B[6 + j];
  return r;
};
const SCHED = DATA.plates.schedule;
function frac(p, age) {
  const [s, e] = SCHED[p];
  return smooth(clamp((age - e) / (s - e)));
}
function plateMats(age) {
  const [a1, a2, a3] = DATA.plates.abs;
  const abs = axisMat(a1, a2, a3 * frac("AF", age));
  const out = {};
  for (const [p, [la, lo, an]] of Object.entries(DATA.plates.rel)) out[p] = mul(abs, axisMat(la, lo, an * frac(p, age)));
  return out;
}
const toVec = (lon, lat) => [Math.cos(lat * D) * Math.cos(lon * D), Math.cos(lat * D) * Math.sin(lon * D), Math.sin(lat * D)];
function turn(M, v) {
  const x = M[0] * v[0] + M[1] * v[1] + M[2] * v[2], y = M[3] * v[0] + M[4] * v[1] + M[5] * v[2], z = M[6] * v[0] + M[7] * v[1] + M[8] * v[2];
  return [Math.atan2(y, x) / D, Math.asin(clamp(z, -1, 1)) / D];
}

// Each country's rings as unit vectors, ready to turn.
const RINGS = [];
for (const c of DATA.countries) {
  for (const r of c.rings) {
    const n = r.c.length, v = new Float64Array(n * 3);
    r.c.forEach(([lo, la], i) => { const q = toVec(lo, la); v[i * 3] = q[0]; v[i * 3 + 1] = q[1]; v[i * 3 + 2] = q[2]; });
    // (Aman's light is on the Americas, not on Greenland: that is the Helcaraxë, and it stays ice)
    RINGS.push({ plate: c.plate, young: !!r.y, v, n, aman: (c.plate === "NA" || c.plate === "SA") && c.id !== "GRL" });
  }
}

// --- the land texture ----------------------------------------------------------------------------------------------

const small = Math.min(innerWidth, innerHeight) < 700;
const TW = small ? 2048 : 4096, TH = TW / 2;
const landCanvas = document.createElement("canvas");
landCanvas.width = TW; landCanvas.height = TH;
const lc = landCanvas.getContext("2d");
function drawRing(xs, ys, n, net, poleLat) {
  const sx = TW / 360, sy = TH / 180;
  let min = Infinity, max = -Infinity;
  for (let i = 0; i < n; i++) { if (xs[i] < min) min = xs[i]; if (xs[i] > max) max = xs[i]; }
  for (const off of [-360, 0, 360]) {
    if (max + off < -180 || min + off > 180) continue;
    lc.moveTo((xs[0] + off + 180) * sx, (90 - ys[0]) * sy);
    for (let i = 1; i < n; i++) lc.lineTo((xs[i] + off + 180) * sx, (90 - ys[i]) * sy);
    if (Math.abs(net) > 180) {
      lc.lineTo((xs[n - 1] + off + 180) * sx, (90 - poleLat) * sy);
      lc.lineTo((xs[0] + off + 180) * sx, (90 - poleLat) * sy);
    }
    lc.closePath();
  }
}

let drawnKey = "";
let xsBuf = new Float64Array(8192), ysBuf = new Float64Array(8192);
function paintLand(age, aman) {
  const young = clamp((30 - age) / 25);
  const key = `${age.toFixed(2)}|${aman.toFixed(2)}|${young.toFixed(2)}`;
  if (key === drawnKey) return false;
  drawnKey = key;
  const M = plateMats(age);
  lc.globalCompositeOperation = "source-over";
  lc.fillStyle = "#000";
  lc.globalAlpha = 1;
  lc.fillRect(0, 0, TW, TH);
  // two passes: the shelf (a broad stroke in green), then the land (red, and blue where Aman shines)
  for (const pass of ["shelf", "land"]) {
    for (const r of RINGS) {
      const a = r.young ? young : 1;
      if (a <= 0.01) continue;
      const Mp = M[r.plate];
      if (r.n > xsBuf.length) { xsBuf = new Float64Array(r.n * 2); ysBuf = new Float64Array(r.n * 2); }
      let acc = 0, net = 0, sumLat = 0, prev = 0;
      for (let i = 0; i < r.n; i++) {
        const vx = r.v[i * 3], vy = r.v[i * 3 + 1], vz = r.v[i * 3 + 2];
        const x = Mp[0] * vx + Mp[1] * vy + Mp[2] * vz, y = Mp[3] * vx + Mp[4] * vy + Mp[5] * vz, z = Mp[6] * vx + Mp[7] * vy + Mp[8] * vz;
        const lon = Math.atan2(y, x) / D, lat = Math.asin(clamp(z, -1, 1)) / D;
        if (i === 0) acc = lon;
        else { let d = lon - prev; if (d > 180) d -= 360; else if (d < -180) d += 360; acc += d; net += d; }
        prev = lon;
        xsBuf[i] = acc; ysBuf[i] = lat; sumLat += lat;
      }
      lc.globalAlpha = a;
      lc.beginPath();
      drawRing(xsBuf, ysBuf, r.n, net, sumLat / r.n < 0 ? -90 : 90);
      if (pass === "shelf") {
        lc.strokeStyle = "#00ff00";
        lc.lineWidth = TW / 4096 * 7;
        lc.lineJoin = "round";
        lc.stroke();
      } else {
        lc.fillStyle = r.aman ? `rgb(255,255,${Math.round(aman * 255)})` : "#ffff00";
        lc.fill();
      }
    }
  }
  lc.globalAlpha = 1;
  return true;
}

// --- the world mesh --------------------------------------------------------------------------------------------------

const canvas = document.getElementById("globe");
const overlay = document.getElementById("overlay");
let oc = overlay.getContext("2d");      // (swapped for the fade canvas while a faded layer is drawn)
const fadeCanvas = document.createElement("canvas"), fc = fadeCanvas.getContext("2d");
const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
const DPR = Math.min(devicePixelRatio || 1, small ? 2 : 2);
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
  var geo = new THREE.BufferGeometry();
  geo.setAttribute("position", new THREE.BufferAttribute(new Float32Array((NX + 1) * (NY + 1) * 3), 3));
  geo.setAttribute("aLL", new THREE.BufferAttribute(ll, 2));
  geo.setAttribute("aFlat", new THREE.BufferAttribute(fl, 2));
  geo.setIndex(idx);
}

const landTex = new THREE.CanvasTexture(landCanvas);
landTex.wrapS = THREE.RepeatWrapping;
landTex.anisotropy = renderer.capabilities.getMaxAnisotropy();
landTex.colorSpace = THREE.NoColorSpace;

const U = {
  uM: { value: 0 }, uLat0: { value: 0 }, uLon0: { value: 0 }, uZoom: { value: 1 }, uFlatFit: { value: 1 }, uGlobeFit: { value: 1 },
  uFlatC: { value: 0 }, uRes: { value: new THREE.Vector2(1, 1) }, uTex: { value: landTex },
  uLampA: { value: new THREE.Vector3(1, 0, 0) }, uLampB: { value: new THREE.Vector3(-1, 0, 0) }, uLamp: { value: 1 },
  uDark: { value: 1 }, uDim: { value: 0 }, uShift: { value: 0 },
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
    uniform sampler2D uTex;
    uniform float uM, uLon0, uLamp, uDark, uDim;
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
      vec4 t = texture2D(uTex, uv);
      float land = t.r, shelf = t.g, aman = t.b;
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
      c = mix(c, vec3(0.90, 0.83, 0.56), aman * land * 0.5);          // Aman in the light of the Trees
      c *= 1.0 + aman * land * 0.12;
      c = mix(c, vec3(dot(c, vec3(0.33))) * 0.8, uDim);                 // faded under Middle-earth
      vec3 col = mix(sea, c, land);
      // faint lines of latitude and longitude every 30 degrees
      vec2 gdeg = vec2(lon, lat) / PI * 180.0 / 30.0;
      vec2 gw = fwidth(gdeg);
      vec2 gl = smoothstep(gw * 1.2, vec2(0.0), abs(fract(gdeg + 0.5) - 0.5));
      col = mix(col, vec3(0.75, 0.82, 0.9), max(gl.x, gl.y) * 0.10 * (1.0 - land * 0.6));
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
  // (on a tall phone the oval may run a little past the sides: Pangaea is in its middle)
  flatFit = Math.min(W * (W < H ? 1.3 : 0.96) / (4 * SQ2), avail / (2 * SQ2));
  globeFit = Math.min(W * 0.96, avail) * 0.48;
}
addEventListener("resize", resize);
resize();
new ResizeObserver(fit).observe(document.getElementById("card"));

const user = { lon: 0, lat: 0, zoom: 1 };
let V = null;   // the view this frame: { m, lon0, lat0, cl, sl, zoom, cy, flatC }
function setView(S) {
  const lon0 = (S.lon + user.lon) * D;
  const lat0 = clamp(S.lat + user.lat, -80, 80) * D;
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

// --- drawing the overlay -------------------------------------------------------------------------------------------

function polyline(pts, close = false) {
  let on = false, last = null;
  for (const [lo, la] of pts) {
    const q = proj(lo, la);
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
  if (earth) {
    oc.font = `italic ${Math.round(14 * k)}px "IM Fell English", Georgia, serif`;
    const ey = arda ? y + (opts.big ? 18 : 15) * k : y;
    oc.lineWidth = 3.5; oc.strokeStyle = "rgba(5,12,20,.8)";
    oc.strokeText(earth, x, ey);
    oc.fillStyle = "#cfe6f5";
    oc.fillText(earth, x, ey);
  }
}

// Labels that ride on a plate (present lon/lat) or sit between two (mid).
const LABELS = [
  { g: "gLamps", plate: "AF", at: [-4, 14], arda: { en: "Almaren", fr: "Almaren" }, earth: null },
  { g: "gLamps", plate: "EU", at: [80, 66], arda: { en: "Illuin", fr: "Illuin" }, lamp: "A" },
  { g: "gLamps", plate: "AN", at: [40, -76], arda: { en: "Ormal", fr: "Ormal" }, lamp: "B" },
  { g: "gPangaea", plate: "AF", at: [22, -8], earth: { en: "Pangaea", fr: "la Pangée" }, size: 1.5 },
  { g: "gPangaea", fixed: [-105, -42], arda: { en: "Ekkaia, the Outer Sea", fr: "Ekkaia, la Mer Extérieure" }, earth: { en: "Panthalassa, the one ocean", fr: "Panthalassa, l'océan unique" } },
  { g: "gSunder", not: "newlands", plate: "NA", at: [-102, 44], arda: { en: "Aman", fr: "Aman" }, earth: { en: "North America", fr: "Amérique du Nord" }, big: true },
  { g: "gSunder", not: "newlands", plate: "SA", at: [-60, -12], arda: { en: "Avathar", fr: "Avathar" }, earth: { en: "South America", fr: "Amérique du Sud" } },
  { g: "gSunder", mid: [["NA", -70, 22], ["AF", -16, 12]], arda: { en: "Belegaer, the Great Sea", fr: "Belegaer, la Grande Mer" }, earth: { en: "the Atlantic", fr: "l'Atlantique" } },
  { g: "gSunder", plate: "EU", at: [72, 54], arda: { en: "Middle-earth", fr: "Terre du Milieu" }, earth: { en: "Europe and Asia", fr: "Europe et Asie" }, big: true },
  { g: "gSunder", plate: "AF", at: [20, 6], arda: { en: "Harad, the South", fr: "Harad, le Sud" }, earth: { en: "Africa", fr: "Afrique" } },
  { g: "gSunder", plate: "AU", at: [134, -25], arda: { en: "the Dark Land?", fr: "la Terre Sombre ?" }, earth: { en: "Australia", fr: "Australie" } },
  { g: "gHelc", plate: "NA", at: [-41, 73], arda: { en: "Helcaraxë", fr: "Helcaraxë" }, earth: { en: "Greenland", fr: "Groenland" }, big: true },
  { g: "gHelc", plate: "NA", at: [-98, 66], arda: { en: "Araman", fr: "Araman" }, earth: { en: "the Canadian Arctic", fr: "l'Arctique canadien" } },
  { g: "gHelc", plate: "EU", at: [-18.5, 64.8], arda: null, earth: { en: "Iceland", fr: "Islande" } },
  { g: "newlands", plate: "NA", at: [-100, 42], arda: { en: "The New Lands", fr: "Les Terres Nouvelles" }, earth: { en: "the Americas", fr: "les Amériques" }, big: true },
  { g: "gNum", fixed: [-28.7, 38.6], arda: null, earth: { en: "the Azores", fr: "les Açores" } },
];

function labelPos(lb, M) {
  if (lb.fixed) return lb.fixed;
  if (lb.mid) {
    const a = toVec(...turn(M[lb.mid[0][0]], toVec(lb.mid[0][1], lb.mid[0][2]))), b = toVec(...turn(M[lb.mid[1][0]], toVec(lb.mid[1][1], lb.mid[1][2])));
    return turn([1, 0, 0, 0, 1, 0, 0, 0, 1], [a[0] + b[0], a[1] + b[1], a[2] + b[2]]);
  }
  return turn(M[lb.plate], toVec(...lb.at));
}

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

// Europe's countries to name in the last scene.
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
function drawOverlay(S, M, time) {
  boxes = [];
  oc.setTransform(DPR, 0, 0, DPR, 0, 0);
  oc.clearRect(0, 0, W, H);
  placeHits = [];
  const k = clamp(Math.sqrt(S.zoom * user.zoom) / 1.4, 1, 1.35) * (small ? 0.85 : 1.1);

  // the rim of the flat world, and the glow of air round the round one
  if (S.m > 0.02) {
    const R = globeFit * V.zoom;
    const g = oc.createRadialGradient(W / 2, V.cy, R * 0.98, W / 2, V.cy, R * 1.12);
    g.addColorStop(0, `rgba(120,180,255,${0.35 * S.m})`);
    g.addColorStop(1, "rgba(120,180,255,0)");
    oc.fillStyle = g;
    oc.beginPath(); oc.arc(W / 2, V.cy, R * 1.12, 0, 2 * Math.PI); oc.fill();
  }

  // today's shores, crisp where the story comes close (the texture alone is soft there)
  const close = clamp((V.zoom - 1.6) / 1.2) * clamp((4 - S.age) / 3);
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
      oc.beginPath(); for (const p of A.fa.rest) polyline(p, true); oc.fill();
      oc.globalAlpha = S.gBel;
      oc.strokeStyle = "#e8c66a"; oc.lineWidth = 1.4;
      oc.beginPath(); for (const l of A.fa.restCoast) polyline(l); oc.stroke();
      oc.globalAlpha = a;
      oc.fillStyle = S.belSink > 0 ? `rgb(${Math.round(lerp(125, 60, S.belSink))},${Math.round(lerp(150, 110, S.belSink))},${Math.round(lerp(89, 130, S.belSink))})` : "#7d9659";
      oc.beginPath(); for (const p of A.fa.land) polyline(p, true); oc.fill();
      oc.beginPath(); for (const l of A.fa.coast) polyline(l); oc.stroke();
      ranges(A.fa.ranges, 1);
      oc.globalAlpha = S.gBel;
      ranges(A.fa.blue, 1);
    }, [[-12, 57.5, -12, 61], [-2, 55, 3, 55], [-6, 49.5, -6, 46.5]]);
    if (S.belSink > 0.01 && S.belSink < 0.99) waves(BEL_C, S.belSink, time, 9);
    const q = proj(...BEL_TITLE);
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
    const q0 = proj(...NUM_C);
    const sc = lerp(0.15, 1, S.numRise) * lerp(1, 0.6, S.numSink);
    oc.save();
    oc.globalAlpha = a * clamp(S.numRise * 2);
    oc.translate(q0.x, q0.y); oc.scale(sc, sc); oc.translate(-q0.x, -q0.y);
    oc.fillStyle = "#8aa361";
    oc.beginPath(); for (const p of A.sa.land) polyline(p, true); oc.fill();
    oc.strokeStyle = "#e8c66a"; oc.lineWidth = 1.4 / sc;
    oc.beginPath(); for (const l of A.sa.coast || []) polyline(l); oc.stroke();
    ranges(A.sa.ranges, 1);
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
    const ctr = proj(17, 44), edge = proj(17, 27);
    const R = Math.hypot(edge.x - ctr.x, edge.y - ctr.y);
    const g = oc.createRadialGradient(ctr.x, ctr.y, R * 0.3, ctr.x, ctr.y, R * 1.05);
    g.addColorStop(0, "rgba(232,198,106,.16)"); g.addColorStop(1, "rgba(232,198,106,0)");
    oc.fillStyle = g;
    oc.beginPath(); for (const p of A.ta.land) polyline(p, true); oc.fill();
    oc.strokeStyle = "rgba(118,170,214,.85)"; oc.lineWidth = 1.1;
    oc.beginPath(); for (const l of A.ta.rivers) polyline(l); oc.stroke();
    ranges(A.ta.ranges, 1);
    oc.strokeStyle = "#f0c864"; oc.lineWidth = 1.6;
    oc.beginPath(); for (const l of A.ta.coast) polyline(l); oc.stroke();
    oc.restore();
  }

  // today's countries
  if (S.gCtry > 0.01) {
    oc.save();
    oc.globalAlpha = S.gCtry * 0.55;
    oc.strokeStyle = "#dfeefa"; oc.lineWidth = 0.8;
    oc.beginPath(); for (const r of BORDERS) polyline(r, true); oc.stroke();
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
        const q = proj(...cn.label);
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
    // Tolkien's anchors and their lines of latitude
    const a = S.gTA * (1 - S.gCtry * 0.6);
    oc.save();
    oc.globalAlpha = a;
    for (const an of ANCHORS) {
      const q = proj(...an.at);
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

  // the plate labels and the Lamps
  for (const lb of LABELS) {
    let a = S[lb.g] ?? 0;
    if (lb.not) a *= 1 - (S[lb.not] ?? 0);
    if (lb.lamp) a = Math.max(a, 0);
    const pos = labelPos(lb, M);
    const q = proj(...pos);
    if (!seen(q)) continue;
    if (lb.lamp && S.lamps > 0.01) lampGlow(q, S, time);
    if (a < 0.01) continue;
    oc.globalAlpha = a;
    label(q.x, q.y + (lb.lamp ? 30 * k : 0), L(lb.arda), L(lb.earth), { big: lb.big, size: (lb.size || 1) * k });
    oc.globalAlpha = 1;
  }
  // the fall: a flash where each Lamp stood
  if (S._flash > 0) {
    for (const lb of LABELS.filter((l) => l.lamp)) {
      const q = proj(...labelPos(lb, M));
      const r = 40 + 400 * (1 - S._flash);
      const g = oc.createRadialGradient(q.x, q.y, 0, q.x, q.y, r);
      g.addColorStop(0, `rgba(255,240,200,${0.9 * S._flash})`); g.addColorStop(0.4, `rgba(255,170,80,${0.5 * S._flash})`); g.addColorStop(1, "rgba(255,120,40,0)");
      oc.globalCompositeOperation = "lighter";
      oc.fillStyle = g; oc.beginPath(); oc.arc(q.x, q.y, r, 0, 2 * Math.PI); oc.fill();
      oc.globalCompositeOperation = "source-over";
    }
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
    const a = proj(lo0, la0), b = proj(lo1, la1);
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

function ranges(lines, a) {
  oc.save();
  oc.globalAlpha *= a;
  oc.lineCap = "round"; oc.lineJoin = "round";
  oc.strokeStyle = "rgba(60,40,25,.75)"; oc.lineWidth = 4.5;
  oc.beginPath(); for (const l of lines) polyline(l); oc.stroke();
  oc.strokeStyle = "rgba(225,210,180,.9)"; oc.lineWidth = 1.8;
  oc.beginPath(); for (const l of lines) polyline(l); oc.stroke();
  oc.restore();
}

function waves(at, t, time, n) {
  const q = proj(...at);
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
  const q = proj(...p.at);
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
    // to the right of the dot, else to the left, else no name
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

let cur = 0, t = 0, playing = true, voice = false, waitingVoice = false;
const $ = (id) => document.getElementById(id);
const dots = $("dots");
SCENES.forEach((sc, i) => {
  const b = document.createElement("button");
  b.type = "button";
  b.title = L(sc.title);
  b.addEventListener("click", () => go(i));
  dots.appendChild(b);
});

function showCard() {
  const sc = SCENES[cur];
  $("when").textContent = L(sc.when);
  $("scene-title").textContent = L(sc.title);
  $("text-arda").textContent = L(sc.arda);
  $("text-earth").textContent = L(sc.earth);
  $("source").textContent = L(sc.source);
  [...dots.children].forEach((b, i) => { b.className = i === cur ? "on" : i < cur ? "done" : ""; });
  if (voice) {
    waitingVoice = true;
    speak(`${L(sc.title)}. ${L(sc.arda)} ${L(sc.earth)}`, () => { waitingVoice = false; });
  }
}

function go(i) {
  cur = clamp(i, 0, SCENES.length - 1);
  t = 0;
  user.lon = 0; user.lat = 0; user.zoom = 1;
  $("pop").hidden = true;
  showCard();
}

function setPlaying(p) {
  playing = p;
  $("play").textContent = p ? "❚❚" : "▶";
  $("play").setAttribute("aria-label", p ? (FR ? "Pause" : "Pause") : (FR ? "Lecture" : "Play"));
}

$("prev").addEventListener("click", () => go(cur - 1));
$("next").addEventListener("click", () => go(cur + 1));
$("play").addEventListener("click", () => {
  if (!playing && cur === SCENES.length - 1 && t >= SCENES[cur].dur) go(0);
  setPlaying(!playing);
});
if (!canSpeak) $("voice").hidden = true;
$("voice").addEventListener("click", () => {
  voice = !voice;
  $("voice").setAttribute("aria-pressed", String(voice));
  if (voice) showCard(); else { stopSpeaking(); waitingVoice = false; }
});
addEventListener("keydown", (e) => {
  if (e.key === "ArrowRight") go(cur + 1);
  else if (e.key === "ArrowLeft") go(cur - 1);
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
  $("prev").setAttribute("aria-label", "Précédent");
  $("next").setAttribute("aria-label", "Suivant");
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
  const sc = SCENES[cur];
  if (playing) {
    t += dt;
    if (t >= sc.dur) {
      if (cur < SCENES.length - 1 && !waitingVoice) go(cur + 1);
      else t = sc.dur;
      if (cur === SCENES.length - 1 && t >= sc.dur) setPlaying(false);
    }
  }
  const S = stateAt(cur, t);
  // the Lamps' fall flashes once, in the second scene
  S._flash = cur === 1 ? clamp(1 - Math.abs(t - 1.6) / 1.2) * (t < 1.6 ? clamp((t - 0.4) / 1.2) : 1) : 0;

  setView(S);
  const M = plateMats(S.age);
  if (paintLand(S.age, S.aman)) landTex.needsUpdate = true;
  // lamps: their place rides the plates
  const la = LABELS.find((l) => l.lamp === "A"), lb = LABELS.find((l) => l.lamp === "B");
  U.uLampA.value.set(...toVec(...labelPos(la, M)));
  U.uLampB.value.set(...toVec(...labelPos(lb, M)));
  U.uLamp.value = S.lamps;
  U.uDark.value = S.dark;
  U.uDim.value = S.dim;
  // (the overlay centres the world above the card: the mesh moves up with it)
  U.uShift.value = (H / 2 - V.cy) / (H / 2);
  renderer.render(scene, camera);
  drawOverlay(S, M, (now - clock0) / 1000);
  requestAnimationFrame(frame);
}
// ?scene=N opens at that scene; ?t=S holds it at S seconds (for checking a moment by eye)
{
  const qs = new URLSearchParams(location.search);
  if (qs.has("scene")) cur = clamp(+qs.get("scene") || 0, 0, SCENES.length - 1);
  if (qs.has("t")) { t = +qs.get("t") || 0; setPlaying(false); }
}
showCard();
requestAnimationFrame(frame);
