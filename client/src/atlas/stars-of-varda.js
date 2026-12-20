// The stars of Varda: the brightest stars of our sky in their true places, turning over the land with the hours and the
// seasons, and the constellations the Elves named (Silm: Of the Coming of the Elves; FotR I-3). The sky night dome's
// field of faint stars (sky-cycle.js) turns with them, by the same matrix.
//
// Which of our stars Tolkien meant: Valacirca is the seven stars of the Great Bear (the Plough, the Big Dipper), which
// the Hobbits call the Sickle; Menelvagor (Menelmacar) is Orion; Remmirath, the Netted Stars, the Pleiades; Borgil
// most likely Aldebaran, rising between them; Helluin is Sirius; Wilwarin, the Butterfly, is likely Cassiopeia (the
// last is the least sure). Eärendil is the evening and morning star, our Venus, only after he set sail into the sky
// (Silm ch. 24): not over the Years of the Trees or the First Age's Beleriand.
//
// Positions: right ascension (hours) and declination (degrees), J2000, and visual magnitude: facts of the sky.
import * as THREE from "three/webgpu";
import {
  attribute, uniform, vec3, float, smoothstep, exp, sin, time, positionWorld, cameraPosition, normalize, uv, vertexColor,
} from "three/tsl";
import { LANG } from "../i18n.js";
import { nightUniforms } from "./sky-cycle.js";

const L = (o) => (o && typeof o === "object" ? o[LANG] ?? o.en : o ?? "");
const hms = (h, m, s) => h + m / 60 + s / 3600;
const dms = (d, m, s) => Math.sign(d || 1) * (Math.abs(d) + m / 60 + s / 3600);

// id: [RA h, Dec deg, magnitude, colour (B-V: blue-white < 0 .. red > 1.3)]
const STARS = {
  // Valacirca (the Great Bear's seven)
  dubhe: [hms(11, 3, 43.7), dms(61, 45, 3), 1.79, 1.06], merak: [hms(11, 1, 50.5), dms(56, 22, 57), 2.37, 0.03],
  phecda: [hms(11, 53, 49.8), dms(53, 41, 41), 2.44, 0.0], megrez: [hms(12, 15, 25.6), dms(57, 1, 57), 3.31, 0.08],
  alioth: [hms(12, 54, 1.7), dms(55, 57, 35), 1.77, -0.02], mizar: [hms(13, 23, 55.5), dms(54, 55, 31), 2.27, 0.02],
  alkaid: [hms(13, 47, 32.4), dms(49, 18, 48), 1.86, -0.19],
  // Menelvagor (Orion)
  betelgeuse: [hms(5, 55, 10.3), dms(7, 24, 25), 0.42, 1.85], rigel: [hms(5, 14, 32.3), dms(-8, 12, 6), 0.13, -0.03],
  bellatrix: [hms(5, 25, 7.9), dms(6, 20, 59), 1.64, -0.22], saiph: [hms(5, 47, 45.4), dms(-9, 40, 11), 2.06, -0.18],
  alnitak: [hms(5, 40, 45.5), dms(-1, 56, 34), 1.77, -0.21], alnilam: [hms(5, 36, 12.8), dms(-1, 12, 7), 1.69, -0.18],
  mintaka: [hms(5, 32, 0.4), -(17 / 60 + 57 / 3600), 2.23, -0.22], meissa: [hms(5, 35, 8.3), dms(9, 56, 3), 3.33, -0.16],
  ori42: [hms(5, 35, 23.2), dms(-4, 50, 18), 4.59, -0.2], ori_theta: [hms(5, 35, 16.5), dms(-5, 23, 23), 4.0, 0.0],
  ori_iota: [hms(5, 35, 26.0), dms(-5, 54, 36), 2.77, -0.24],
  // Remmirath (the Pleiades)
  alcyone: [hms(3, 47, 29.1), dms(24, 6, 18), 2.87, -0.09], atlas: [hms(3, 49, 9.7), dms(24, 3, 12), 3.62, -0.08],
  electra: [hms(3, 44, 52.5), dms(24, 6, 48), 3.7, -0.11], maia: [hms(3, 45, 49.6), dms(24, 22, 4), 3.87, -0.07],
  merope: [hms(3, 46, 19.6), dms(23, 56, 54), 4.18, -0.06], taygeta: [hms(3, 45, 12.5), dms(24, 28, 2), 4.3, -0.11],
  pleione: [hms(3, 49, 11.2), dms(24, 8, 12), 5.05, -0.08],
  // Borgil (Aldebaran) and the Hyades about it
  aldebaran: [hms(4, 35, 55.2), dms(16, 30, 33), 0.86, 1.54], tau_theta2: [hms(4, 28, 39.7), dms(15, 52, 15), 3.4, 0.18],
  tau_gamma: [hms(4, 19, 47.6), dms(15, 37, 39), 3.65, 0.99], tau_delta: [hms(4, 22, 56.1), dms(17, 32, 33), 3.76, 0.98],
  tau_epsilon: [hms(4, 28, 37.0), dms(19, 10, 50), 3.53, 1.01], elnath: [hms(5, 26, 17.5), dms(28, 36, 27), 1.65, -0.13],
  // Helluin (Sirius)
  sirius: [hms(6, 45, 8.9), dms(-16, 42, 58), -1.46, 0.0],
  // Wilwarin (Cassiopeia)
  caph: [hms(0, 9, 10.7), dms(59, 8, 59), 2.27, 0.34], schedar: [hms(0, 40, 30.4), dms(56, 32, 14), 2.24, 1.17],
  cas_gamma: [hms(0, 56, 42.5), dms(60, 43, 0), 2.47, -0.15], ruchbah: [hms(1, 25, 48.9), dms(60, 14, 7), 2.68, 0.13],
  segin: [hms(1, 54, 23.7), dms(63, 40, 12), 3.38, -0.15],
  // the other bright stars of the northern sky, unnamed in the tales
  polaris: [hms(2, 31, 49.1), dms(89, 15, 51), 1.98, 0.6], vega: [hms(18, 36, 56.3), dms(38, 47, 1), 0.03, 0.0],
  arcturus: [hms(14, 15, 39.7), dms(19, 10, 57), -0.05, 1.23], capella: [hms(5, 16, 41.4), dms(45, 59, 53), 0.08, 0.8],
  procyon: [hms(7, 39, 18.1), dms(5, 13, 30), 0.34, 0.42], altair: [hms(19, 50, 47.0), dms(8, 52, 6), 0.77, 0.22],
  deneb: [hms(20, 41, 25.9), dms(45, 16, 49), 1.25, 0.09], spica: [hms(13, 25, 11.6), dms(-11, 9, 41), 0.97, -0.23],
  antares: [hms(16, 29, 24.5), dms(-26, 25, 55), 1.06, 1.83], pollux: [hms(7, 45, 18.9), dms(28, 1, 34), 1.14, 1.0],
  castor: [hms(7, 34, 36.0), dms(31, 53, 18), 1.58, 0.03], regulus: [hms(10, 8, 22.3), dms(11, 58, 2), 1.35, -0.11],
  fomalhaut: [hms(22, 57, 39.0), dms(-29, 37, 20), 1.16, 0.09], denebola: [hms(11, 49, 3.6), dms(14, 34, 19), 2.13, 0.09],
  alphecca: [hms(15, 34, 41.3), dms(26, 42, 53), 2.22, -0.02], rasalhague: [hms(17, 34, 56.1), dms(12, 33, 36), 2.07, 0.15],
  mirfak: [hms(3, 24, 19.4), dms(49, 51, 40), 1.79, 0.48], algol: [hms(3, 8, 10.1), dms(40, 57, 20), 2.12, -0.05],
  hamal: [hms(2, 7, 10.4), dms(23, 27, 45), 2.0, 1.15], alpheratz: [hms(0, 8, 23.3), dms(29, 5, 26), 2.06, -0.11],
  mirach: [hms(1, 9, 43.9), dms(35, 37, 14), 2.05, 1.58], almach: [hms(2, 3, 54.0), dms(42, 19, 47), 2.1, 1.37],
  markab: [hms(23, 4, 45.7), dms(15, 12, 19), 2.49, -0.04], scheat: [hms(23, 3, 46.5), dms(28, 4, 58), 2.42, 1.67],
  algenib: [hms(0, 13, 14.2), dms(15, 11, 1), 2.83, -0.23], kochab: [hms(14, 50, 42.3), dms(74, 9, 20), 2.08, 1.47],
  eltanin: [hms(17, 56, 36.4), dms(51, 29, 20), 2.23, 1.52], sadr: [hms(20, 22, 13.7), dms(40, 15, 24), 2.23, 0.67],
  albireo: [hms(19, 30, 43.3), dms(27, 57, 35), 3.08, 1.13], gienah_cyg: [hms(20, 46, 12.7), dms(33, 58, 13), 2.48, 1.03],
  delta_cyg: [hms(19, 44, 58.5), dms(45, 7, 51), 2.87, -0.03], alderamin: [hms(21, 18, 34.8), dms(62, 35, 8), 2.45, 0.22],
  menkalinan: [hms(5, 59, 31.7), dms(44, 56, 51), 1.9, 0.08], adhara: [hms(6, 58, 37.5), dms(-28, 58, 20), 1.5, -0.21],
  mirzam: [hms(6, 22, 42.0), dms(-17, 57, 21), 1.98, -0.24], alphard: [hms(9, 27, 35.2), dms(-8, 39, 31), 1.98, 1.44],
  algieba: [hms(10, 19, 58.4), dms(19, 50, 29), 2.08, 1.13], izar: [hms(14, 44, 59.2), dms(27, 4, 27), 2.37, 0.97],
  nunki: [hms(18, 55, 15.9), dms(-26, 17, 48), 2.05, -0.13], kaus_australis: [hms(18, 24, 10.3), dms(-34, 23, 5), 1.85, -0.03],
  shaula: [hms(17, 33, 36.5), dms(-37, 6, 14), 1.62, -0.22], dschubba: [hms(16, 0, 20.0), dms(-22, 37, 18), 2.32, -0.12],
  menkar: [hms(3, 2, 16.8), dms(4, 5, 23), 2.54, 1.64], diphda: [hms(0, 43, 35.4), dms(-17, 59, 12), 2.04, 1.02],
};

/** The constellations the Elves named: their stars' lines, where the name goes, and our words about them. */
export const CONSTELLATIONS = [
  {
    id: "valacirca", lines: [["alkaid", "mizar"], ["mizar", "alioth"], ["alioth", "megrez"], ["megrez", "phecda"], ["phecda", "merak"], ["merak", "dubhe"], ["dubhe", "megrez"]],
    name: { en: "Valacirca", fr: "Valacirca" },
    gloss: { en: "The Sickle of the Valar · our Great Bear", fr: "La Faucille des Valar · notre Grande Ourse" },
    text: {
      en: "Seven bright stars that Varda set high in the north, as a challenge to Morgoth and a sign of his doom. The Hobbits call them the Sickle. Look for them all year: in the north they never set.",
      fr: "Sept étoiles brillantes que Varda plaça haut dans le nord, comme un défi à Morgoth et un signe de sa perte. Les Hobbits l'appellent la Faucille. On la voit toute l'année : dans le nord, elle ne se couche jamais.",
    },
    sources: ["Silm: Of the Coming of the Elves", "LotR: Index (Sickle)"],
  },
  {
    id: "menelvagor", lines: [["meissa", "betelgeuse"], ["meissa", "bellatrix"], ["betelgeuse", "alnitak"], ["bellatrix", "mintaka"], ["mintaka", "alnilam"], ["alnilam", "alnitak"], ["alnitak", "saiph"], ["mintaka", "rigel"], ["ori42", "ori_theta"], ["ori_theta", "ori_iota"]],
    name: { en: "Menelvagor", fr: "Menelvagor" },
    gloss: { en: "The Swordsman of the Sky · our Orion", fr: "L'Épéiste du Ciel · notre Orion" },
    text: {
      en: "A great swordsman with a shining belt of three stars. The Elves say he foretells the Last Battle at the end of days. Frodo saw him climb over the rim of the world, the night he met the Elves in the Shire.",
      fr: "Un grand guerrier à l'épée, avec une ceinture brillante de trois étoiles. Les Elfes disent qu'il annonce la Dernière Bataille, à la fin des jours. Frodon le vit monter au bord du monde, la nuit où il rencontra les Elfes dans le Comté.",
    },
    sources: ["Silm: Of the Coming of the Elves", "FotR I-3"],
  },
  {
    id: "remmirath", lines: [], name: { en: "Remmirath", fr: "Remmirath" },
    gloss: { en: "The Netted Stars · our Pleiades", fr: "Les Étoiles en Filet · nos Pléiades" },
    text: {
      en: "A little cluster of stars caught together as if in a net of silver. In the Shire, Frodo, Sam and Pippin watched them rise with the Elves of Gildor.",
      fr: "Un petit groupe d'étoiles prises ensemble comme dans un filet d'argent. Dans le Comté, Frodon, Sam et Pippin les virent se lever avec les Elfes de Gildor.",
    },
    sources: ["FotR I-3"],
  },
  {
    id: "borgil", lines: [["aldebaran", "tau_theta2"], ["tau_theta2", "tau_gamma"], ["tau_gamma", "tau_delta"], ["tau_delta", "tau_epsilon"]],
    name: { en: "Borgil", fr: "Borgil" },
    gloss: { en: "Red as a jewel of fire · our Aldebaran", fr: "Rouge comme un joyau de feu · notre Aldebaran" },
    text: {
      en: "A red star. In the Shire, after the Netted Stars, Frodo saw it rise above the mists, \"glowing like a jewel of fire\", just before the Swordsman of the Sky.",
      fr: "Une étoile rouge. Dans le Comté, après les Étoiles en Filet, Frodon la vit se lever au-dessus des brumes, « brillant comme un joyau de feu », juste avant l'Épéiste du Ciel.",
    },
    sources: ["FotR I-3"],
  },
  {
    id: "helluin", lines: [], name: { en: "Helluin", fr: "Helluin" },
    gloss: { en: "The blue star · our Sirius", fr: "L'étoile bleue · notre Sirius" },
    text: {
      en: "The Elves named it Helluin, the blue star: the brightest star of all the night, blue-white and low in the south on winter evenings, following the Swordsman of the Sky.",
      fr: "Les Elfes la nommèrent Helluin, l'étoile bleue : la plus brillante de toute la nuit, d'un blanc bleuté, basse dans le sud les soirs d'hiver, à la suite de l'Épéiste du Ciel.",
    },
    sources: ["Silm: Index of Names (Helluin)"],
  },
  {
    id: "wilwarin", lines: [["caph", "schedar"], ["schedar", "cas_gamma"], ["cas_gamma", "ruchbah"], ["ruchbah", "segin"]],
    name: { en: "Wilwarin", fr: "Wilwarin" },
    gloss: { en: "The Butterfly · likely our Cassiopeia", fr: "Le Papillon · sans doute notre Cassiopée" },
    text: {
      en: "One of the great stars Varda gathered into signs in the heavens, before the Elves awoke. Its name means the Butterfly: five stars like open wings, across the north from the Sickle.",
      fr: "L'une des grandes figures que Varda forma dans les cieux, avant l'éveil des Elfes. Son nom veut dire le Papillon : cinq étoiles comme des ailes ouvertes, dans le nord, en face de la Faucille.",
    },
    sources: ["Silm: Of the Coming of the Elves"],
  },
  {
    id: "earendil", lines: [], name: { en: "Eärendil", fr: "Eärendil" },
    gloss: { en: "The evening star · our Venus", fr: "L'étoile du soir · notre Vénus" },
    text: {
      en: "Eärendil the Mariner sails the sky in his white ship, with a Silmaril bound on his brow. Seen low in the west after sunset, or in the east before the dawn, it is the Star of Hope. Galadriel caught its light in the phial she gave Frodo.",
      fr: "Eärendil le Marin navigue dans le ciel sur son navire blanc, un Silmaril au front. On le voit bas à l'ouest après le coucher du soleil, ou à l'est avant l'aube : c'est l'Étoile de l'Espoir. Galadriel enferma sa lumière dans la fiole qu'elle donna à Frodon.",
    },
    sources: ["Silm: Of the Voyage of Eärendil", "FotR II-8"],
  },
];
const NAMED_STAR = { remmirath: "alcyone", borgil: "aldebaran", helluin: "sirius" };

/** RA/Dec to a unit vector in the sky's own frame (x toward RA 0h, y toward 6h, z the north pole). */
function eq(raH, decDeg, out = new THREE.Vector3()) {
  const a = raH * Math.PI / 12, d = THREE.MathUtils.degToRad(decDeg);
  return out.set(Math.cos(d) * Math.cos(a), Math.cos(d) * Math.sin(a), Math.sin(d));
}

/** A star's colour from its B-V index: blue-white to orange-red, kept pale. */
function tint(bv) {
  const c = new THREE.Color();
  if (bv < 0) c.setRGB(0.8, 0.88, 1.0);
  else if (bv < 0.5) c.setRGB(0.95, 0.96, 1.0);
  else if (bv < 1.1) c.setRGB(1.0, 0.92, 0.78);
  else c.setRGB(1.0, 0.72, 0.5);
  return c;
}

const R_SKY = 19600;

/**
 * The stars, their lines and names. `update(clock, lat, camera, night)` turns them for the hour, the day and the
 * latitude; `lines` (0..1) shows the constellations' lines; `rot` is the sky's turn (the night dome's field uses its
 * inverse); `dir(id)` a constellation's direction now, in the scene's axes (null when it has none).
 */
export function buildStarsOfVarda({ earendil = true } = {}) {
  const group = new THREE.Group();
  group.matrixAutoUpdate = false;
  group.frustumCulled = false;

  // ---- the stars: one small quad each, facing the middle of the sky, drawn as a soft point of light
  const ids = Object.keys(STARS);
  const pos = [], col = [], uvs = [], tw = [], index = [];
  const at = {};
  const t1 = new THREE.Vector3(), t2 = new THREE.Vector3(), up = new THREE.Vector3(0, 0, 1), side = new THREE.Vector3(1, 0, 0);
  const quad = (p, size, c, phase) => {
    t1.crossVectors(Math.abs(p.z) > 0.9 ? side : up, p).normalize().multiplyScalar(size);
    t2.crossVectors(p, t1);
    const base = pos.length / 3;
    for (const [a, b] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) {
      pos.push(p.x + t1.x * a + t2.x * b, p.y + t1.y * a + t2.y * b, p.z + t1.z * a + t2.z * b);
      col.push(c.r, c.g, c.b);
      uvs.push(a * 0.5 + 0.5, b * 0.5 + 0.5);
      tw.push(phase);
    }
    index.push(base, base + 1, base + 2, base, base + 2, base + 3);
  };
  for (const id of ids) {
    const [ra, dec, mag, bv] = STARS[id];
    const p = eq(ra, dec);
    at[id] = p;
    // (brightness by magnitude, a little flattened so the faint ones of a figure still read; size grows with it)
    const b = Math.min(3.2, Math.pow(10, -0.4 * (mag - 1.2)) * 1.5 + 0.35);
    const size = 0.008 + 0.009 * Math.min(1, Math.max(0, (3.6 - mag) / 4.6));
    quad(p, size, tint(bv).multiplyScalar(b), (id.length * 7.31 + ra * 3.7) % 6.28);
  }
  // Eärendil: a quad of its own, moved with the sun (below)
  const eaIndex = pos.length / 3;
  if (earendil) quad(new THREE.Vector3(1, 0, 0), 0.02, new THREE.Color(1.0, 0.98, 0.9).multiplyScalar(3.2), 1.0);
  const geo = new THREE.BufferGeometry();
  geo.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
  geo.setAttribute("color", new THREE.Float32BufferAttribute(col, 3));
  geo.setAttribute("uv", new THREE.Float32BufferAttribute(uvs, 2));
  geo.setAttribute("tw", new THREE.Float32BufferAttribute(tw, 1));
  geo.setIndex(index);
  const mat = new THREE.MeshBasicNodeMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide });
  mat.fog = false;
  const q = uv().sub(0.5).mul(2), r2 = q.dot(q);
  const glow = exp(r2.mul(-18)).mul(1.4).add(exp(r2.mul(-4)).mul(0.22)).mul(smoothstep(1.0, 0.7, r2));
  const look = normalize(positionWorld.sub(cameraPosition));
  const above = smoothstep(-0.01, 0.05, look.y);
  const twinkle = sin(time.mul(2.3).add(attribute("tw", "float").mul(9))).mul(0.12).add(0.88);
  const clear = float(1).sub(nightUniforms.veil.mul(0.95));
  // (in the sky's own colour scale: the night dome adds its stars the same way, by night alone)
  mat.colorNode = vertexColor().mul(glow).mul(twinkle).mul(above).mul(clear).mul(nightUniforms.night);
  mat.opacityNode = float(1);
  const stars = new THREE.Mesh(geo, mat);
  stars.frustumCulled = false;
  stars.renderOrder = -1;
  group.add(stars);

  // ---- the constellations' lines: faint gold threads, shown while looking at the stars
  const lp = [];
  for (const c of CONSTELLATIONS) for (const [a, b] of c.lines) {
    const pa = at[a].clone().multiplyScalar(0.999), pb = at[b].clone().multiplyScalar(0.999);
    // (stopped short of each star, so the star stands clear of its thread)
    const d = pb.clone().sub(pa), n = d.length(), cut = Math.min(0.004, n * 0.2) / n;
    const a2 = pa.clone().addScaledVector(d, cut), b2 = pb.clone().addScaledVector(d, -cut);
    lp.push(a2.x, a2.y, a2.z, b2.x, b2.y, b2.z);
  }
  const lineK = uniform(0);
  const lg = new THREE.BufferGeometry();
  lg.setAttribute("position", new THREE.Float32BufferAttribute(lp, 3));
  const lm = new THREE.LineBasicNodeMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending });
  lm.fog = false;
  const lookL = normalize(positionWorld.sub(cameraPosition));
  lm.colorNode = vec3(0.95, 0.78, 0.45).mul(lineK).mul(nightUniforms.night).mul(smoothstep(-0.01, 0.05, lookL.y)).mul(clear).mul(0.55);
  lm.opacityNode = float(1);
  const lines = new THREE.LineSegments(lg, lm);
  lines.frustumCulled = false;
  lines.renderOrder = -1;
  group.add(lines);

  // where each constellation's name goes: its stars' middle, or its one star
  const centre = {};
  for (const c of CONSTELLATIONS) {
    if (c.id === "earendil") continue;
    const set = c.lines.length ? [...new Set(c.lines.flat())] : [NAMED_STAR[c.id]];
    const m = new THREE.Vector3();
    for (const s of set) m.add(at[s]);
    centre[c.id] = m.normalize();
  }
  if (!earendil) CONSTELLATIONS.splice(CONSTELLATIONS.findIndex((c) => c.id === "earendil"), 1);

  // ---- the turning sky
  const M = new THREE.Matrix3(), rot = new THREE.Matrix3(), M4 = new THREE.Matrix4();
  const ea = new THREE.Vector3(), tmp = new THREE.Vector3();
  let eaUp = 0;
  /**
   * Turn the sky: `hour` 0..24 (12: the sun due south), `day` of the year, `lat` degrees north. The sun's right
   * ascension by the day (0 h at the March equinox, day 80), the sidereal time from it and the hour.
   */
  function update(camera, hour, day, lat) {
    const sunRA = (((day - 80) / 365.25) * 24 + 24) % 24;
    const lst = (sunRA + hour - 12) * Math.PI / 12;
    const f = THREE.MathUtils.degToRad(lat), c = Math.cos(lst), s = Math.sin(lst);
    // the sky's frame to the scene's (x east, y up, z south): the turn by the sidereal time, then the tilt of the pole
    const A = new THREE.Matrix3().set(0, 1, 0, Math.cos(f), 0, Math.sin(f), Math.sin(f), 0, -Math.cos(f));
    const R = new THREE.Matrix3().set(c, s, 0, -s, c, 0, 0, 0, 1);
    M.multiplyMatrices(A, R);
    rot.copy(M).transpose();
    nightUniforms.skyRot.value.copy(rot);
    M4.setFromMatrix3(M).scale(tmp.setScalar(R_SKY)).setPosition(camera.position);
    group.matrix.copy(M4);
    group.matrixWorldNeedsUpdate = true;
    // Eärendil: some forty degrees east of the sun along its path through the year (an evening star)
    if (earendil) {
      const lam = ((day - 80) / 365.25) * Math.PI * 2 + THREE.MathUtils.degToRad(40);
      const dec = Math.asin(Math.sin(THREE.MathUtils.degToRad(23.44)) * Math.sin(lam)), ra = Math.atan2(Math.cos(THREE.MathUtils.degToRad(23.44)) * Math.sin(lam), Math.cos(lam));
      ea.set(Math.cos(dec) * Math.cos(ra), Math.cos(dec) * Math.sin(ra), Math.sin(dec));
      const p = geo.attributes.position;
      const s2 = 0.02;
      t1.crossVectors(Math.abs(ea.z) > 0.9 ? side : up, ea).normalize().multiplyScalar(s2);
      t2.crossVectors(ea, t1);
      [[-1, -1], [1, -1], [1, 1], [-1, 1]].forEach(([a, b], k) => p.setXYZ(eaIndex + k, ea.x + t1.x * a + t2.x * b, ea.y + t1.y * a + t2.y * b, ea.z + t1.z * a + t2.z * b));
      p.needsUpdate = true;
      eaUp = tmp.copy(ea).applyMatrix3(M).y;
    }
  }

  /** A constellation's direction now (scene axes, unit), or null. */
  function dir(id, out = new THREE.Vector3()) {
    if (id === "earendil") return earendil ? out.copy(ea).applyMatrix3(M) : null;
    return centre[id] ? out.copy(centre[id]).applyMatrix3(M) : null;
  }

  return { group, update, dir, lineK, get earendilUp() { return eaUp; } };
}

export { L as starText };
