// Beasts that wander the atlas in herds: board-game miniatures made in Blender (tools/blender/make_creatures.py,
// models/creatures/*.glb: each face's part in its colour's alpha), drawn larger than life (as the near trees are) and
// larger still from afar so a herd still reads, walking (legs, and each kind's own trunk, ears or nodding head, all in
// the vertex shader) slowly about their grazing grounds. A click on one, or its name in the place finder, flies there
// and opens its Tolkien Gateway card.
//
// - Mûmakil: the great beasts of the South. The books show them tamed by the Haradrim for war, Sam's "Oliphaunt"
//   "greater than a house" with great tusks and a trunk like a serpent (TT IV-3, IV-4), and at the Pelennor (RotK V-6);
//   here, far south in Harad, they go wild in small herds of cows and calves.
// - Horses of the Mark: the Rohirrim are the Horse-lords (TT III-2); their herds at grass on the wide plains of Rohan,
//   bay, chestnut, grey and black.
import * as THREE from "three/webgpu";
import { attribute, positionGeometry, vec3, float, sin, cos, time, max, select, uniform } from "three/tsl";
import { latitudeAt } from "./sky-cycle.js";
import { sharedLoader } from "./gltf-shared.js";
import { tName, FR } from "../i18n.js";

function rng(seed) {
  let s = (seed * 2654435761) >>> 0 || 1;
  return () => { s = (s + 0x6d2b79f5) | 0; let t = Math.imul(s ^ (s >>> 15), 1 | s); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}

/** The legs' walk, shared by every kind: diagonal pairs swing together (front-left with back-right), from the hip;
 * the foot lifts on the way forward. Returns { isLeg, swing, lift } nodes (model metres). */
function legs(g, part, walk, stride, hip, swingM, liftM) {
  const isLeg = part.greaterThan(0.5).and(part.lessThan(4.5));
  const off = select(part.lessThan(1.5).or(part.greaterThan(3.5)), float(0), float(Math.PI));
  const below = max(float(0), float(1).sub(g.y.div(hip)));
  return {
    isLeg,
    swing: sin(walk.add(off)).mul(swingM).mul(below).mul(stride),
    lift: max(float(0), cos(walk.add(off))).mul(liftM).mul(below).mul(stride),
  };
}

const KINDS = [
  {
    id: "mumakil", models: [["mumak", 1]], lenM: 9, hip: 3.7, walkRate: 1.5, swingM: 0.55, liftM: 0.22, bobM: 0.06,
    herds: 9, members: [3, 7], radius: [14, 32], gap: 2.4, scaleMin: 0.06, scaleMax: 0.3, showTo: 900,
    biomes: new Set(["semi-desert", "desert", "mediterranean", "grassland", "woodland"]),
    // from Harondor south (by latitude, not the map's edge: Beleriand lies far to the north and has none)
    // (and in Middle-earth: none in Aman, which lies as far south beyond the Sundering Seas)
    region: (atlas, x, z) => latitudeAt(z) <= 39 && !(lookup(atlas, "place/valmar")?.x + 1500 > x),
    calf: 0.35,
    // the trunk sways, more toward its tip; the ears flap now and then (part 5 the trunk, 6 and 7 the ears)
    extra: (g, part, pr) => {
      const tip = max(float(0), float(4.3).sub(g.y)).div(4);
      const sway = sin(time.mul(0.9).add(pr.y.mul(1.7))).mul(0.45).mul(tip).mul(tip);
      const flap = sin(time.mul(2.4).add(pr.y)).mul(sin(time.mul(0.37).add(pr.y)).max(0)).mul(0.5).mul(max(float(0), g.z.sub(2.2).negate().add(0.6)));
      const isTrunk = part.greaterThan(4.5).and(part.lessThan(5.5)), isEar = part.greaterThan(5.5);
      const earSign = select(part.lessThan(6.5), float(-1), float(1));
      return vec3(select(isTrunk, sway, float(0)).add(select(isEar, flap.mul(earSign), float(0))), float(0), float(0));
    },
    card: { id: "creature/mumakil", label: "Mûmakil", names: ["Mûmakil", "Oliphaunts"], type: "landmark",
      links: { tolkien_gateway: "Mûmakil" }, sources: ["LotR: TT IV-3 (Sam's rhyme), IV-4 (Ithilien)", "RotK V-6 (the Pelennor)"] },
  },
  {
    id: "horses", models: [["horse-bay", 4], ["horse-chestnut", 3], ["horse-grey", 1.5], ["horse-black", 1]],
    lenM: 2.4, hip: 1.3, walkRate: 2.8, swingM: 0.2, liftM: 0.08, bobM: 0.03,
    herds: 9, members: [6, 12], radius: [7, 16], gap: 1.7, scaleMin: 0.12, scaleMax: 0.5, showTo: 700,   // (twice the mûmakil's scale: they read beside them)
    biomes: new Set(["grassland", "heath"]),
    // the plains of Rohan: within reach of Edoras, north of the White Mountains and the Ered Nimrais' feet
    region: (atlas, x, z) => {
      const e = atlas.meta.places.find((p) => p.id === "place/edoras");
      return !!e && (x - e.x) ** 2 + (z - e.z) ** 2 < 230 * 230 && z < e.z + 30;
    },
    calf: 0.15,
    // the head nods with the stride (part 5: the neck and head, more toward the muzzle)
    extra: (g, part, pr, walk, stride) => {
      const nod = sin(walk.mul(2).add(0.6)).mul(0.07).mul(max(float(0), g.z.sub(0.8))).mul(stride);
      return vec3(float(0), select(part.greaterThan(4.5).and(part.lessThan(5.5)), nod, float(0)), float(0));
    },
    card: { id: "creature/horses", label: "Horses of the Mark", names: ["Horses of the Mark", "Horses of Rohan"], type: "landmark",
      links: { tolkien_gateway: "Horses" }, sources: ["LotR: TT III-2 (the Riders of Rohan)", "RotK Appendix A II (the House of Eorl)"] },
  },
  {
    // the Shire's flocks: "a well-ordered and well-farmed countryside" (Prologue, Concerning Hobbits)
    id: "sheep", models: [["sheep", 1]], lenM: 1.1, hip: 0.5, walkRate: 2.2, swingM: 0.07, liftM: 0.035, bobM: 0.01,
    herds: 10, members: [5, 10], radius: [2.5, 5], gap: 1.3, scaleMin: 0.13, scaleMax: 0.45, showTo: 450, placeGap: 7,
    biomes: new Set(["farmland", "grassland"]),
    region: (atlas, x, z) => shireAt(atlas, x, z),
    calf: 0.3,
    // the head down to the grass now and then (part 5)
    extra: (g, part, pr) => {
      const graze = max(float(0), sin(time.mul(0.45).add(pr.y.mul(2.3)))).mul(0.22).mul(max(float(0), g.z.sub(0.35)).mul(3));
      return vec3(float(0), select(part.greaterThan(4.5).and(part.lessThan(5.5)), graze.negate(), float(0)), float(0));
    },
    card: { id: "creature/sheep", label: "Flocks of the Shire", names: ["Sheep", "Flocks of the Shire"], type: "landmark",
      links: { tolkien_gateway: "The Shire" }, sources: ["LotR: Prologue (Concerning Hobbits)"] },
  },
  {
    // hobbits' ponies: Merry's five ponies for the journey (FR I-5), Bill the pony from Bree (FR I-11)
    id: "ponies", models: [["horse-bay", 3], ["horse-chestnut", 2], ["horse-grey", 1]],
    lenM: 1.9, hip: 1.05, walkRate: 3.0, swingM: 0.17, liftM: 0.07, bobM: 0.025,
    herds: 6, members: [2, 4], radius: [2.5, 5], gap: 1.6, scaleMin: 0.12, scaleMax: 0.45, showTo: 450, placeGap: 7,
    biomes: new Set(["farmland", "grassland"]),
    region: (atlas, x, z) => shireAt(atlas, x, z),
    calf: 0.2,
    extra: (g, part, pr, walk, stride) => {
      const nod = sin(walk.mul(2).add(0.6)).mul(0.07).mul(max(float(0), g.z.sub(0.8))).mul(stride);
      return vec3(float(0), select(part.greaterThan(4.5).and(part.lessThan(5.5)), nod, float(0)), float(0));
    },
    card: { id: "creature/ponies", label: "Ponies of the Shire", names: ["Ponies", "Ponies of the Shire"], type: "landmark",
      links: { tolkien_gateway: "Pony" }, sources: ["LotR: FR I-5 (A Conspiracy Unmasked)", "FR I-11 (Bill the pony)"] },
  },
  {
    // the wargs: "the wolves that live beyond the Edge of the Wild", their glade below the Eagles' eyrie (Hobbit ch. 6)
    id: "wargs", models: [["warg", 1]], lenM: 2.0, hip: 0.75, walkRate: 3.4, swingM: 0.15, liftM: 0.07, bobM: 0.02,
    herds: 3, members: [5, 8], radius: [3, 6], gap: 1.2, scaleMin: 0.13, scaleMax: 0.45, showTo: 500, placeGap: 6,
    biomes: new Set(["grassland", "heath", "woodland", "broadleaf-forest", "conifer-forest", "taiga"]),
    region: (atlas, x, z) => near(atlas, "relief/eagles-eyrie", x, z, 95, (dx) => dx > 0),
    calf: 0.15,
    extra: () => vec3(0, 0, 0),
    card: { id: "creature/wargs", label: "Wargs", names: ["Wargs", "Wolves"], type: "landmark",
      links: { tolkien_gateway: "Wargs" }, sources: ["The Hobbit: ch. 6 (Out of the Frying-Pan)"] },
  },
  {
    // the wolves of Hollin that beset the Fellowship by night (FR II-4), in the year of the War of the Ring
    id: "wargs-hollin", models: [["warg", 1]], lenM: 2.0, hip: 0.75, walkRate: 3.4, swingM: 0.15, liftM: 0.07, bobM: 0.02,
    herds: 2, members: [5, 8], radius: [3, 6], gap: 1.2, scaleMin: 0.13, scaleMax: 0.45, showTo: 500, placeGap: 6,
    when: (ys) => ys >= 7040 && ys < 7060,
    biomes: new Set(["grassland", "heath", "woodland", "broadleaf-forest", "conifer-forest", "taiga"]),
    region: (atlas, x, z) => near(atlas, "place/hollin", x, z, 60),
    calf: 0.15,
    extra: () => vec3(0, 0, 0),
    card: { id: "creature/wargs-hollin", label: "Wolves of Hollin", names: ["Wolves of Hollin"], type: "landmark",
      links: { tolkien_gateway: "Wargs" }, sources: ["LotR: FR II-4 (A Journey in the Dark)"] },
  },
  {
    // Beorn in bear's shape, about his house and his fields in the year of the Quest (Hobbit ch. 7, 18)
    id: "beorn", models: [["bear", 1]], lenM: 2.8, hip: 0.9, walkRate: 2.0, swingM: 0.22, liftM: 0.08, bobM: 0.04,
    herds: 1, members: [1, 1], radius: [3, 5], gap: 1, scaleMin: 0.13, scaleMax: 0.45, showTo: 500, placeGap: 4,
    when: (ys) => ys >= 6900 && ys < 7000,
    biomes: new Set(["grassland", "woodland", "heath"]),
    region: (atlas, x, z) => near(atlas, "place/beorns-hall", x, z, 22),
    calf: 0,
    extra: () => vec3(0, 0, 0),
    card: { id: "creature/beorn", label: "Beorn", names: ["Beorn", "The great bear"], type: "landmark",
      links: { tolkien_gateway: "Beorn" }, sources: ["The Hobbit: ch. 7 (Queer Lodgings), ch. 18"] },
  },
  {
    // the Ents, the shepherds of the trees, striding at the eaves of Fangorn (TT III-4): slow, "hoom, hom". (Out on
    // the open ground at the forest's edge: under Fangorn's own canopy they could not be seen at all.)
    id: "ents", models: [["ent", 1]], lenM: 4.5, hip: 2.0, walkRate: 1.1, swingM: 0.5, liftM: 0.18, bobM: 0.05,
    herds: 3, members: [1, 3], radius: [2.5, 5], gap: 1.6, scaleMin: 0.13, scaleMax: 0.4, showTo: 500, placeGap: 6,
    biomes: new Set(["grassland", "woodland", "heath"]),
    region: (atlas, x, z) => near(atlas, "place/fangorn", x, z, 80),
    calf: 0,
    // the arms (part 6) swing with the stride, more toward the hands
    extra: (g, part, pr, walk, stride) => {
      const isArm = part.greaterThan(5.5).and(part.lessThan(6.5));
      const sw = sin(walk.add(select(g.x.lessThan(0), float(Math.PI), float(0)))).mul(0.12).mul(max(float(0), float(3.8).sub(g.y))).mul(stride);
      return vec3(float(0), float(0), select(isArm, sw, float(0)));
    },
    card: { id: "creature/ents", label: "Ents", names: ["Ents", "Onodrim", "Shepherds of the Trees"], type: "landmark",
      links: { tolkien_gateway: "Ents" }, sources: ["LotR: TT III-4 (Treebeard)"] },
  },
  {
    // the Black Riders in the Shire on the night Frodo left Bag End, 23 September 3018 (FR I-3, I-4)
    id: "riders", models: [["black-rider", 1]], lenM: 2.4, hip: 1.3, walkRate: 2.6, swingM: 0.2, liftM: 0.08, bobM: 0.03,
    herds: 3, members: [1, 3], radius: [3, 7], gap: 1.8, scaleMin: 0.12, scaleMax: 0.45, showTo: 500, placeGap: 6,
    when: (ys) => ys >= 7040 && ys < 7060,
    biomes: new Set(["farmland", "grassland", "woodland", "heath"]),
    region: (atlas, x, z) => near(atlas, "place/hobbiton", x, z, 70),
    calf: 0,
    extra: (g, part, pr, walk, stride) => {
      const nod = sin(walk.mul(2).add(0.6)).mul(0.07).mul(max(float(0), g.z.sub(0.8))).mul(stride);
      return vec3(float(0), select(part.greaterThan(4.5).and(part.lessThan(5.5)), nod, float(0)), float(0));
    },
    card: { id: "creature/riders", label: "Black Riders", names: ["Black Riders", "Nazgûl", "Ringwraiths"], type: "landmark",
      links: { tolkien_gateway: "Nazgûl" }, sources: ["LotR: FR I-3 (Three is Company)", "FR I-4"] },
  },
  {
    // the horses of the Noldor on Ard-galen in the days of the Siege: "the horsemen of Fingolfin" kept watch over
    // the green plain before Angband (Silm ch. 13, 18); and the herds of the sons of Fëanor in Lothlann (Silm ch. 14)
    id: "noldor-horses", models: [["horse-grey", 3], ["horse-bay", 2], ["horse-black", 1], ["horse-chestnut", 1]],
    lenM: 2.4, hip: 1.3, walkRate: 2.8, swingM: 0.2, liftM: 0.08, bobM: 0.03,
    herds: 8, members: [6, 11], radius: [7, 16], gap: 1.7, scaleMin: 0.12, scaleMax: 0.5, showTo: 700,
    biomes: new Set(["grassland", "heath"]),
    region: (atlas, x, z) => near(atlas, "region/ard-galen", x, z, 110) || near(atlas, "region/lothlann", x, z, 90),
    calf: 0.15,
    extra: (g, part, pr, walk, stride) => {
      const nod = sin(walk.mul(2).add(0.6)).mul(0.07).mul(max(float(0), g.z.sub(0.8))).mul(stride);
      return vec3(float(0), select(part.greaterThan(4.5).and(part.lessThan(5.5)), nod, float(0)), float(0));
    },
    card: { id: "creature/noldor-horses", label: "Horses of the Noldor", names: ["Horses of the Noldor"], type: "landmark",
      links: { tolkien_gateway: "Ard-galen" }, sources: ["Silm ch. 13 (Of the Return of the Noldor)", "ch. 14, 18"] },
  },
  {
    // the Edain of Dor-lómin, the house of Hador, at their farms: horses and flocks (Silm ch. 17, 18; UT Narn)
    id: "edain-flocks", models: [["sheep", 3], ["horse-bay", 1]],
    lenM: 1.1, hip: 0.5, walkRate: 2.2, swingM: 0.07, liftM: 0.035, bobM: 0.01,
    herds: 6, members: [5, 9], radius: [2.5, 5], gap: 1.3, scaleMin: 0.13, scaleMax: 0.45, showTo: 450, placeGap: 7,
    biomes: new Set(["grassland", "woodland", "heath", "farmland"]),
    region: (atlas, x, z) => near(atlas, "place/house-of-hador", x, z, 70) || near(atlas, "place/ladros", x, z, 40),
    calf: 0.3,
    extra: () => vec3(0, 0, 0),
    card: { id: "creature/edain-flocks", label: "Flocks of the Edain", names: ["Flocks of the Edain"], type: "landmark",
      links: { tolkien_gateway: "Dor-lómin" }, sources: ["Silm ch. 17 (Of the Coming of Men into the West)"] },
  },
  {
    // the sheep of the Mittalmar: Emerië's green rolling hills, where many sheep were kept, and the downs of Hallatan
    // the Sheep-lord at Hyarastorni (UT, A Description of Númenor; Aldarion and Erendis)
    id: "numenor-flocks", models: [["sheep", 1]],
    lenM: 1.1, hip: 0.5, walkRate: 2.2, swingM: 0.07, liftM: 0.035, bobM: 0.01,
    herds: 10, members: [6, 11], radius: [2.5, 5], gap: 1.3, scaleMin: 0.13, scaleMax: 0.45, showTo: 450, placeGap: 7,
    biomes: new Set(["grassland", "farmland", "heath"]),
    region: (atlas, x, z) => near(atlas, "place/emerie", x, z, 75) || near(atlas, "place/hyarastorni", x, z, 55),
    calf: 0.3,
    extra: (g, part, pr) => {
      const graze = max(float(0), sin(time.mul(0.45).add(pr.y.mul(2.3)))).mul(0.22).mul(max(float(0), g.z.sub(0.35)).mul(3));
      return vec3(float(0), select(part.greaterThan(4.5).and(part.lessThan(5.5)), graze.negate(), float(0)), float(0));
    },
    card: { id: "creature/numenor-flocks", label: "Flocks of Emerië", names: ["Flocks of Emerië", "Sheep of the Mittalmar"],
      type: "landmark", links: { tolkien_gateway: "Emerië" },
      sources: ["UT: A Description of Númenor", "UT: Aldarion and Erendis"] },
  },
];
// The cards in the page's language (as i18n.js's translateMeta does for the places): the name looked up, the English
// names kept among the others so the place finder finds a herd by either.
if (FR) {
  for (const { card } of KINDS) {
    const fr = tName(card.label);
    card.names = [...new Set([fr, ...card.names.map(tName), ...card.names])];
    card.label = fr;
  }
}

/** Whether (x, z) lies within `r` km of a named place or point (and passes `side`, given dx = x - its x). */
// (the place or area an id names, looked up once: the herds' search asks some 40,000 times a kind)
const found = new WeakMap();
function lookup(atlas, id) {
  let m = found.get(atlas.meta);
  if (!m) found.set(atlas.meta, (m = new Map()));
  if (!m.has(id)) m.set(id, atlas.meta.places.find((q) => q.id === id) || (atlas.meta.areas || []).find((q) => q.id === id || q.id.endsWith("/" + id.split("/")[1])) || null);
  return m.get(id);
}
function near(atlas, id, x, z, r, side = null) {
  const p = lookup(atlas, id);
  if (!p) return false;
  const dx = x - p.x, dz = z - p.z;
  return dx * dx + dz * dz < r * r && (!side || side(dx, dz));
}

/** The Shire's farmland: within some 100 km of Hobbiton (none in Beleriand: no Hobbiton there). */
function shireAt(atlas, x, z) {
  const h = lookup(atlas, "place/hobbiton");
  return !!h && (x - h.x) ** 2 + (z - h.z) ** 2 < 100 * 100;
}

/** Where a herd is at time t (s): wandering a slow loop about its grazing ground. */
function at(g, t, out) {
  const w = t * 0.004 + g.seed;
  out.x = g.x + Math.sin(w) * g.radius + Math.sin(w * 2.3 + 1.1) * g.radius * 0.35;
  out.z = g.z + Math.cos(w * 0.8) * g.radius + Math.cos(w * 1.7 + 0.4) * g.radius * 0.35;
  return out;
}

/** Grazing grounds for a kind: on its open land, each loop wholly on open, gentle, inland ground, apart from the
 * places and from each other. */
function findGrounds(atlas, K, seed) {
  const open = (x, z) => {
    if (!K.region(atlas, x, z) || !K.biomes.has(atlas.biomeNames[atlas.biomeAt(x, z)])) return false;
    const h = atlas.heightAt(x, z);
    if (h < 0.05 || h > 6) return false;                                   // (not the shore, not the mountains)
    if (Math.abs(atlas.heightAt(x + 3, z) - atlas.heightAt(x - 3, z)) > 0.6) return false;
    return (atlas.coastAt?.(x, z) ?? 99) >= 20;                           // inland
  };
  const q = { x: 0, z: 0 }, out = [], r = rng(seed);
  const spacing = K.radius[1] * 3.2;
  for (let tries = 0; tries < 40000 && out.length < K.herds; tries++) {
    const x = (r() - 0.5) * atlas.sizeX * 0.92, z = (r() - 0.5) * (atlas.sizeZ - 80);
    if (!open(x, z)) continue;
    const pg = K.placeGap ?? 25;
    if (atlas.meta.places.some((p) => (p.x - x) ** 2 + (p.z - z) ** 2 < pg * pg)) continue;
    if (out.some((g) => (g.x - x) ** 2 + (g.z - z) ** 2 < spacing * spacing)) continue;
    const g = { x, z, n: K.members[0] + Math.floor(r() * (K.members[1] - K.members[0] + 1)), seed: r() * 1000,
      radius: K.radius[0] + r() * (K.radius[1] - K.radius[0]) };
    let ok = true;
    for (let k = 0; k < 48 && ok; k++) { at(g, (k / 48) * 1571 * 4, q); ok = open(q.x, q.z); }   // (the loop, over its whole course)
    if (ok) out.push(g);
  }
  return out;
}

/** A Blender beast: position, normal, colour (RGB) and its part (from the colour's alpha), or null. */
export async function loadModel(name) {
  try {
    const gltf = await sharedLoader().loadAsync(new URL(`../assets/models/creatures/${name}.glb`, import.meta.url).href);
    let mesh = null;
    gltf.scene.traverse((o) => { if (o.isMesh && !mesh) mesh = o; });
    if (!mesh) return null;
    const g = mesh.geometry.index ? mesh.geometry.toNonIndexed() : mesh.geometry;
    const col = g.attributes.color, n = g.attributes.position.count;
    const rgb = new Float32Array(n * 3), part = new Float32Array(n);
    for (let i = 0; i < n; i++) {
      rgb[i * 3] = col.getX(i); rgb[i * 3 + 1] = col.getY(i); rgb[i * 3 + 2] = col.getZ(i);
      part[i] = col.itemSize === 4 ? Math.round(col.getW(i) * 10) : 0;
    }
    const out = new THREE.BufferGeometry();
    out.setAttribute("position", g.attributes.position);
    out.setAttribute("normal", g.attributes.normal);
    out.setAttribute("color", new THREE.BufferAttribute(rgb, 3));
    out.setAttribute("part", new THREE.BufferAttribute(part, 1));
    return out;
  } catch (e) {
    console.warn(`[Ardacarta] creature model ${name}`, e);
    return null;
  }
}

/** One kind's herds: its meshes (one a model), and the beasts in each. */
async function buildKind(atlas, K, seed) {
  const grounds = findGrounds(atlas, K, seed);
  if (!grounds.length) return null;
  const bases = await Promise.all(K.models.map(([name]) => loadModel(name)));
  const models = K.models.map(([name, w], i) => ({ name, w, base: bases[i], beasts: [] })).filter((m) => m.base);
  if (!models.length) return null;
  const total = models.reduce((s, m) => s + m.w, 0);
  const pickModel = (u) => { for (const m of models) { if (u < m.w / total) return m; u -= m.w / total; } return models[models.length - 1]; };
  for (const g of grounds) {
    const r = rng(Math.round(g.seed * 7) + 1);
    for (let i = 0; i < g.n; i++) {
      const young = i > 1 && r() < K.calf;
      // a loose file behind the lead beast, a little to either side
      pickModel(r()).beasts.push({ g, back: i * 0.55 + r() * 0.3, side: (r() - 0.5) * 0.9, phase: r() * 6.283, size: young ? 0.58 : 0.88 + r() * 0.22 });
    }
  }
  const U = { scale: uniform(0.06), stride: uniform(1) };       // km per metre; how hard they walk (0 standing .. 1)
  const m = new THREE.MeshStandardNodeMaterial({ vertexColors: true, roughness: 0.92, flatShading: true });
  {
    const ip = attribute("iPos", "vec4"), pr = attribute("iPrm", "vec2"), part = attribute("part", "float");
    const g = positionGeometry;
    const walk = time.mul(K.walkRate).add(pr.y);
    const L = legs(g, part, walk, U.stride, K.hip, K.swingM, K.liftM);
    const ex = K.extra(g, part, pr, walk, U.stride);
    const local = vec3(g.x.add(ex.x), g.y.add(select(L.isLeg, L.lift, float(0))).add(ex.y), g.z.add(select(L.isLeg, L.swing, float(0))).add(ex.z))
      .mul(pr.x).mul(U.scale);
    // turned to its heading (about the vertical), set on the land; the body bobs a little with the stride
    const c = cos(ip.w), s = sin(ip.w);
    const bob = sin(walk.mul(2)).mul(K.bobM).mul(U.stride).mul(pr.x).mul(U.scale);
    m.positionNode = vec3(local.x.mul(c).add(local.z.mul(s)), local.y.add(bob), local.z.mul(c).sub(local.x.mul(s))).add(ip.xyz);
  }
  const group = new THREE.Group();
  for (const md of models) {
    const n = md.beasts.length;
    const geo = new THREE.InstancedBufferGeometry();
    for (const k of ["position", "normal", "color", "part"]) geo.setAttribute(k, md.base.attributes[k]);
    md.iPos = new THREE.InstancedBufferAttribute(new Float32Array(Math.max(n, 1) * 4), 4);       // x, y, z, heading
    md.iPrm = new THREE.InstancedBufferAttribute(new Float32Array(Math.max(n, 1) * 2), 2);       // size, walk phase
    geo.setAttribute("iPos", md.iPos);
    geo.setAttribute("iPrm", md.iPrm);
    geo.instanceCount = n;
    md.mesh = new THREE.Mesh(geo, m);
    md.mesh.frustumCulled = false;
    md.mesh.castShadow = true;
    md.mesh.receiveShadow = true;
    md.mesh.visible = false;
    group.add(md.mesh);
  }
  const count = models.reduce((s, md) => s + md.beasts.length, 0);
  console.info(`[Ardacarta] ${K.id}: ${count} in ${grounds.length} herds`);
  return { K, U, grounds, models, group, count };
}

/** `ys`: the date shown (years since the First Age began); a kind with `when` lives only at some dates. */
export async function buildCreatures(atlas, ys = 0) {
  const kinds = (await Promise.all(KINDS.map((K, i) => (!K.when || K.when(ys) ? buildKind(atlas, K, 4021 + i * 977) : null))))
    .filter(Boolean);
  const group = new THREE.Group();
  for (const k of kinds) group.add(k.group);
  const p0 = { x: 0, z: 0 }, p1 = { x: 0, z: 0 }, v = new THREE.Vector3();

  /** Each frame: `dist` the view's distance, `kmPerPx` the scale on screen, `far` the parchment's share. */
  function update(dist, kmPerPx, far) {
    const t = performance.now() / 1000;
    for (const k of kinds) {
      const shown = dist < k.K.showTo && far < 0.3;
      for (const md of k.models) md.mesh.visible = shown && md.beasts.length > 0;
      if (!shown) continue;
      // as large as the near trees close in; from afar some fourteen pixels long, so a herd reads on the plain
      k.U.scale.value = THREE.MathUtils.clamp((kmPerPx * 14) / k.K.lenM, k.K.scaleMin, k.K.scaleMax);
      const len = k.U.scale.value * k.K.lenM;              // km: one beast's length, for the spacing in the file
      for (const md of k.models) {
        md.beasts.forEach((a, i) => {
          // the herd walks along its loop; each beast some lengths behind the lead, a little aside
          const speed = a.g.radius * 0.0048;                                    // km a second along the loop (roughly)
          const lag = (a.back * len * k.K.gap) / speed;
          at(a.g, t - lag, p0);
          at(a.g, t - lag + 2, p1);
          const dx = p1.x - p0.x, dz = p1.z - p0.z, L = Math.hypot(dx, dz) || 1;
          const x = p0.x - (dz / L) * a.side * len * 2.2, z = p0.z + (dx / L) * a.side * len * 2.2;
          md.iPos.setXYZW(i, x, atlas.heightAt(x, z) - 0.002, z, Math.atan2(dx, dz));
          md.iPrm.setXY(i, a.size, a.phase);
        });
        md.iPos.needsUpdate = true;
        md.iPrm.needsUpdate = true;
      }
    }
  }
  /** The beast nearest a screen point (px), within its size on screen (at least `minPx`): { x, z, card }, or null. */
  function pickNear(sx, sy, camera, kmPerPx, minPx = 14) {
    let best = null, bd = Infinity;
    for (const k of kinds) {
      const r = Math.max(minPx, (k.U.scale.value * k.K.lenM * 0.6) / kmPerPx);
      for (const md of k.models) {
        if (!md.mesh.visible) continue;
        for (let i = 0; i < md.beasts.length; i++) {
          v.set(md.iPos.getX(i), md.iPos.getY(i) + k.U.scale.value * k.K.hip, md.iPos.getZ(i)).project(camera);
          if (v.z > 1) continue;
          const dx = (v.x * 0.5 + 0.5) * innerWidth - sx, dy = (-v.y * 0.5 + 0.5) * innerHeight - sy, d = dx * dx + dy * dy;
          if (d < r * r && d < bd) { bd = d; best = { x: md.iPos.getX(i), z: md.iPos.getZ(i), card: k.K.card }; }
        }
      }
    }
    return best;
  }
  /** For the place finder: each kind's names, and where its nearest herd's lead beast is now. */
  const finder = kinds.map((k) => ({
    names: k.K.card.names, card: k.K.card,
    nearest(x, z) {
      const g = k.grounds.reduce((a, b) => ((a.x - x) ** 2 + (a.z - z) ** 2 < (b.x - x) ** 2 + (b.z - z) ** 2 ? a : b));
      return at(g, performance.now() / 1000, { x: 0, z: 0 });
    },
  }));
  /** The herd nearest (x, z) km: { id, d (km) }, or null. */
  function closest(x, z) {
    let best = null;
    for (const k of kinds) for (const g of k.grounds) {
      const p = at(g, performance.now() / 1000, p0), d = Math.hypot(p.x - x, p.z - z);
      if (!best || d < best.d) best = { id: k.K.id, d };
    }
    return best;
  }
  return { group, update, pickNear, finder, kinds, closest };
}
