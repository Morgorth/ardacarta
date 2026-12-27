// Life on the map: smoke where the stories put it, and birds on the wing.
// Everything is tied to the date shown: Smaug's smoke at the Front Gate in TA 2941,
// Mount Doom awake and Isengard's furnaces in TA 3018.
import * as THREE from "three/webgpu";
import {
  instanceIndex, hash, time, fract, vec3, float, mix, smoothstep, uniform, sin, cos, color, uv, length,
  positionLocal, positionGeometry, abs, mx_noise_float, vec2, attribute, max, select, sign, normalView,
  instancedBufferAttribute, cameraPosition,
} from "three/tsl";
import { loadModel } from "./creatures.js";
import { shine, glowUniforms } from "./tree-shine.js";
import { heroScale, yearsOf } from "./heroes.js";
import { facingOf } from "./settlements.js";
import { lampUniforms } from "./night-lights.js";

const PLUMES = [
  // place, from YS-date text, colour, height (scene units), width, rate, count
  // The beacons of Gondor ablaze from Amon Din to the Halifirien, calling Rohan (RotK V-1, V-3)
  ...["amon-din", "eilenach", "nardol", "erelas", "min-rimmon", "calenhad", "halifirien"].map((b) => (
    { place: `relief/${b}`, when: (y) => y >= 7040, col: 0x57504a, glow: 0xffa43a, h: 5.5, w: 0.9, rate: 0.05, n: 26, dy: 0.5 })),
  // The reek of Thangorodrim (Silm ch. 13), from each of its three towers (the piece's summits: 4,600 and 3,900 m at
  // 0.009 km/m up, 0.0045 across, from its origin; settlements.js SCALE_OVERRIDE) until it was broken (FA 587).
  ...[[0, 3.15, 41], [-19.35, 10.35, 35], [19.35, 10.35, 35]].map(([dx, dzN, dy]) => (
    { place: "place/thangorodrim", offset: [dx, -dzN], when: (y) => y < 588, col: 0x1e1918, glow: 0xff4a14, h: 26, w: 5,
      rate: 0.03, n: 70, dy })),
  // (its reek drifts west over the Ephel Duath toward Gondor, as the Darkness flows out of Mordor (RotK V-1, V-4): drifting
  // east, the column stood over Barad-dur, 47 km east-north-east, and hid the tower from every view from the south)
  // The smoke of Sauron's temple in Armenelos, where Nimloth was burnt first and then men, from SA 3262 (Akallabêth):
  // from the opening at its dome's crown (the piece's temple, 0.54 km south of the city's centre, its top 3.4 km up).
  { place: "place/armenelos", offset: [0, 0.54], when: (y) => y >= 591 + 3262 - 1 && y < 591 + 3319, col: 0x1c1816,
    glow: 0x7a3418, h: 14, w: 2.2, rate: 0.035, n: 50, dy: 2.6 },
  { place: "place/mount-doom", when: (y) => y >= 6986, col: 0x2a2220, glow: 0xff5a1a, h: 26, w: 5, rate: 0.03, n: 70, dy: 6, dir: [-1, 0.25] },
  { place: "place/front-gate", when: (y) => y < 6974, col: 0x6b6460, glow: 0xff8a3a, h: 9, w: 1.6, rate: 0.05, n: 40, dy: 0.6 },
  // Isengard's furnaces (TT III-8), from the stacks of its four great forge-halls: one column over the midst hid Orthanc
  ...[[2.5, 4.9], [4.9, -2.5], [-2.5, -4.9], [-4.9, 2.5]].map((offset) => (
    { place: "place/isengard", offset, when: (y) => y >= 7040, col: 0x3a3634, glow: 0xff7a2a, h: 6.5, w: 0.75, rate: 0.045, n: 20, dy: 0.62 })),
  { place: "place/hobbiton", when: () => true, col: 0xd9d6cf, h: 3, w: 0.35, rate: 0.06, n: 14, dy: 0.6, spread: 2.2 },
  { place: "place/lake-town", when: () => true, col: 0xcfcbc4, h: 3.4, w: 0.4, rate: 0.06, n: 16, dy: 0.5, spread: 2.0 },
  { place: "place/dale", when: () => true, col: 0xd2cec6, h: 3, w: 0.35, rate: 0.06, n: 14, dy: 0.5, spread: 2.0 },
  { place: "place/edoras", when: () => true, col: 0xd5d0c6, h: 3.2, w: 0.38, rate: 0.06, n: 14, dy: 2.2, spread: 2.2 },
  { place: "place/bree", when: () => true, col: 0xd5d0c6, h: 2.6, w: 0.32, rate: 0.06, n: 10, dy: 0.5, spread: 1.8 },
  // Spray rising where the falls land: the "roaring" of Rauros heard from Nen Hithoel (FR II-9, II-10).
  { place: "place/rauros", when: () => true, col: 0xf1f5f6, h: 1.0, w: 0.7, rate: 0.16, n: 46, dy: 0.12, spread: 2.4, mist: true, wind: 0.25,
    off: [0.25, 0.55] },   // (at the plunge pool, a little downstream of the lip: the falls face south-south-east)
];

// Flocks circling a point: Great Eagles near their eyrie east of the Misty Mountains
// (Hobbit ch. 6), the ravens of Ravenhill (ch. 15), the crebain over Dunland (FR II-3), the Nazgul.
const FLOCKS = [
  { near: "relief/eagles-eyrie", offset: [3, 0], when: () => true, n: 5, span: 2.4, radius: 7, height: 9, speed: 0.11, col: 0x5a4632, flap: 0.35, model: "eagle" },
  // Thorondor's eagles over the Crissaegrim, watching the Encircling Mountains (Silm ch. 14, 15)
  { near: "place/crissaegrim", offset: [0, 0], when: () => true, n: 4, span: 3.0, radius: 9, height: 12, speed: 0.09, col: 0x5a4632, flap: 0.3, model: "eagle" },
  // The Eagles of Manwë circling the Meneltarma's summit, until the days of Tar-Ancalimon (UT; Akallabêth); the
  // Eagles' home about Sorontil in the north (UT); the pair in the eyrie atop the King's tower in Armenelos, from
  // Elros until Tar-Ancalimon (UT)
  { near: "place/meneltarma", offset: [0, 0], when: (y) => y < 591 + 2386, n: 3, span: 3.0, radius: 6, height: 5, speed: 0.07, col: 0x5a4632, flap: 0.3, model: "eagle" },
  { near: "place/sorontil", offset: [4, 0], when: () => true, n: 5, span: 2.6, radius: 8, height: 8, speed: 0.09, col: 0x5a4632, flap: 0.3, model: "eagle" },
  { near: "place/armenelos", offset: [-1.73, 0.61], when: (y) => y < 591 + 2386, n: 2, span: 1.6, radius: 2.2, height: 3, speed: 0.12, col: 0x5a4632, flap: 0.35, model: "eagle" },
  // Manwë's hawks and eagles, flying to and from his halls on Taniquetil (Silm: Valaquenta); the sea-birds of the
  // Teleri's shore, whose swans once drew their ships to Eldamar (Silm: Of Eldamar)
  { near: "place/taniquetil", offset: [0, 0], when: (y) => y < 1, n: 6, span: 3.2, radius: 11, height: 5, speed: 0.07, col: 0x5a4632, flap: 0.3, model: "eagle" },
  { near: "place/alqualonde", offset: [5, 3], when: (y) => y < 1, n: 12, span: 0.42, radius: 5, height: 2.6, speed: 0.2, col: 0xf4f3ee, flap: 1.1 },
  { near: "place/ravenhill", offset: [0, 0], when: () => true, n: 9, span: 0.9, radius: 3.6, height: 9, speed: 0.22, col: 0x141414, flap: 1.4 },
  { near: "place/dunland", offset: [8, -6], when: (y) => y >= 7040, n: 22, span: 0.6, radius: 5, height: 7, speed: 0.3, col: 0x111111, flap: 2.2 },
  // The Nazgul on their winged steeds in the War of the Ring, slow and dark over Minas Morgul and the Dark Tower
  // (TT IV-8, RotK V-4, VI-3): great naked wings, high in the air.
  { near: "place/minas-morgul", offset: [0, 0], when: (y) => y >= 7040, n: 3, span: 2.2, radius: 9, height: 15, speed: 0.07, col: 0x0b0a0a, flap: 0.45, model: "fellbeast" },
  { near: "place/barad-dur", offset: [0, 0], when: (y) => y >= 7040, n: 4, span: 2.6, radius: 15, height: 34, speed: 0.06, col: 0x0b0a0a, flap: 0.4, model: "fellbeast" },
  // Smaug, flying round the Mountain in the year of the Quest (Hobbit ch. 12): TA 2770-2941.
  { near: "place/erebor", offset: [0, 9], when: (y) => y >= 6801 && y < 6973, n: 1, span: 2.3, radius: 9, height: 4, speed: 0.07,
    col: 0x9a2c16, flap: 0.22, model: "smaug" },
];

// Ships on the water: the Elves' white ships at the Grey Havens (FR I-2, RotK VI-9), Gondor's
// ships at its haven of Pelargir (RotK V-9 names its quays and ships), and the Lake-men's boats
// on the Long Lake around Lake-town (Hobbit ch. 10). Each fleet sails slow circles on open water
// found near its haven.
const FLEETS = [
  { near: "place/grey-havens", when: () => true, n: 5, span: 0.9, radius: 7, speed: 0.012, kind: "elven" },
  { near: "place/pelargir", when: () => true, n: 4, span: 0.8, radius: 3, speed: 0.02, kind: "ship" },
  { near: "place/lake-town", when: () => true, n: 4, span: 0.3, radius: 2.2, speed: 0.03, kind: "boat" },
  // Círdan's ships off the havens of the Falas (Silm ch. 10, 14: "the Falathrim ... the first of all peoples to build
  // ships"), and the Noldor's ships about Vinyamar's shore
  { near: "place/eglarest", when: () => true, n: 4, span: 0.85, radius: 4, speed: 0.014, kind: "elven", from: 3 },
  { near: "place/brithombar", when: () => true, n: 3, span: 0.85, radius: 3.5, speed: 0.016, kind: "elven", from: 3 },
  // the fisher-folk of the Ethir (RotK V-1), their boats off the Mouths of Anduin
  { near: "place/ethir-anduin", when: () => true, n: 5, span: 0.7, radius: 7, speed: 0.022, kind: "boat", from: 3 },
  // the ships of Dol Amroth, Gondor's haven by the sea (RotK V-1, V-9)
  { near: "place/dol-amroth", when: () => true, n: 3, span: 0.8, radius: 3, speed: 0.018, kind: "ship" },
  // Númenor's ships (UT, Aldarion and Erendis): the Venturers at Rómenna and in its bay; Andúnië's ships; the white
  // ships of the Elves of Eressëa at Andúnië and Eldalondë, which came seldom after Ar-Adûnakhôr (SA 2899,
  // Akallabêth); the fisher-boats of Nindamos; Aldarion's ships at Vinyalondë
  { near: "place/romenna", when: () => true, n: 5, span: 0.9, radius: 6, speed: 0.014, kind: "ship", from: 4 },
  { near: "place/calmindon", when: () => true, n: 3, span: 0.9, radius: 5, speed: 0.016, kind: "ship", from: 3 },
  { near: "place/andunie", when: () => true, n: 3, span: 0.85, radius: 6, speed: 0.016, kind: "ship", from: 4 },
  { near: "place/andunie", when: (y) => y < 591 + 2899, n: 2, span: 0.85, radius: 9, speed: 0.012, kind: "elven", from: 6 },
  { near: "place/eldalonde", when: (y) => y < 591 + 2899, n: 3, span: 0.85, radius: 6, speed: 0.012, kind: "elven", from: 4 },
  { near: "place/nindamos", when: () => true, n: 4, span: 0.4, radius: 3, speed: 0.03, kind: "boat", from: 2 },
  { near: "place/vinyalonde", when: () => true, n: 3, span: 0.85, radius: 5, speed: 0.016, kind: "ship", from: 3 },
  // and out on the Great Sea between, the Númenóreans' ships going to and fro to Middle-earth (Akallabêth;
  // UT, Aldarion and Erendis), in the Second Age only
  { near: "place/belegaer", when: (y) => y >= 591 + 600 && y < 591 + 3319, n: 6, span: 0.5, radius: 110, speed: 0.0012, kind: "ship" },
  // the white swan-ships of the Teleri about Alqualondë and out in the Bay of Eldamar (Silm: Of Eldamar)
  { near: "place/alqualonde", when: (y) => y < 1, n: 5, span: 0.9, radius: 8, speed: 0.012, kind: "elven", from: 5 },
  { near: "place/bay-of-eldamar", when: (y) => y < 1, n: 5, span: 0.6, radius: 70, speed: 0.0016, kind: "elven" },
  // the Corsairs of Umbar, black-sailed (RotK V-9), at their haven: Gondor lost Umbar again after TA 1810 and the
  // Corsairs raid its coasts from TA 2758 (Appendix A); shown from TA 2000
  { near: "place/umbar", when: (y) => y >= 6031, n: 5, span: 0.85, radius: 4, speed: 0.016, kind: "corsair", from: 10 },   // (clear of the piece's mole)
];
const HULL = { elven: [0xe8e6dc, 0xf6f4ee], ship: [0x4a3424, 0xe9e2cf], boat: [0x6b4a2c, 0xd8c8a0], corsair: [0x2a1e18, 0x121010] };

/** A ship: a long hull (along +z), a mast and a square sail; vertex colours for hull and sail. */
export function shipGeometry(kind) {
  const v = [], c = [], idx = [];
  const [hc, sc] = HULL[kind].map((h) => new THREE.Color(h));
  const tri = (a, b, d, col) => { const k = v.length / 3; v.push(...a, ...b, ...d); for (let i = 0; i < 3; i++) c.push(col.r, col.g, col.b); idx.push(k, k + 1, k + 2); };
  const L = 0.5, W = kind === "boat" ? 0.11 : 0.13, H = 0.08;
  const bow = [0, H * 1.6, L * (kind === "elven" ? 1.25 : 1.05)], stern = [0, H * (kind === "elven" ? 1.8 : 1.3), -L];
  const keelF = [0, -H, L * 0.6], keelA = [0, -H, -L * 0.75];
  for (const s of [-1, 1]) {
    const mid = [s * W, H, 0], midF = [s * W * 0.8, H, L * 0.55], midA = [s * W * 0.85, H, -L * 0.6], low = [s * W * 0.6, -H * 0.6, 0];
    tri(bow, midF, keelF, hc); tri(midF, mid, low, hc); tri(midF, low, keelF, hc);
    tri(mid, midA, low, hc); tri(midA, keelA, low, hc); tri(midA, stern, keelA, hc);
    tri(bow, mid, midF, hc); tri(mid, stern, midA, hc);                      // the deck
    tri(bow, [0, H, 0], mid, hc); tri([0, H, 0], stern, mid, hc);
  }
  if (kind !== "boat") {
    const mh = kind === "elven" ? 0.95 : 0.8, sw = kind === "elven" ? 0.32 : 0.36;
    tri([-0.012, H, 0], [0.012, H, 0], [0, H + mh, 0], hc);                     // mast
    tri([-sw, H + mh * 0.3, 0.02], [sw, H + mh * 0.3, 0.02], [sw * 0.9, H + mh * 0.95, 0.02], sc);   // sail
    tri([-sw, H + mh * 0.3, 0.02], [sw * 0.9, H + mh * 0.95, 0.02], [-sw * 0.9, H + mh * 0.95, 0.02], sc);
  } else {
    tri([-0.15, H, 0.05], [0.15, H, 0.05], [0, H + 0.32, 0.05], sc);           // a small sail
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.Float32BufferAttribute(v, 3));
  g.setAttribute("color", new THREE.Float32BufferAttribute(c, 3));
  g.setIndex(idx);
  g.computeVertexNormals();
  return g;
}

/** Open water near a haven: the closest circle of the given radius lying wholly on water. */
function waterRing(atlas, pl, radius, from = 0) {
  const names = atlas.biomeNames;
  const wet = (x, z) => { const b = names[atlas.biomeAt(x, z)]; return b === "ocean" || b === "lake"; };
  let best = null;
  for (let r = from; r <= 40 + from; r += 1.5) {
    for (let a = 0; a < 24; a++) {
      const cx = pl.x + Math.cos(a / 24 * 6.283) * r, cz = pl.z + Math.sin(a / 24 * 6.283) * r;
      let ok = true;
      for (let k = 0; k < 16 && ok; k++) ok = wet(cx + Math.cos(k / 16 * 6.283) * radius, cz + Math.sin(k / 16 * 6.283) * radius) && wet(cx, cz);
      if (ok) { best = { x: cx, z: cz }; break; }
    }
    if (best) break;
  }
  return best;
}

function fleet(f, centre, waterY) {
  const m = new THREE.MeshStandardNodeMaterial({ vertexColors: true, roughness: 0.75, side: THREE.DoubleSide, flatShading: true });
  const im = new THREE.InstancedMesh(shipGeometry(f.kind), m, f.n);
  // the Blender ship (tools/blender/make_creatures.py --only ships) when it has loaded; the code-built one till then
  loadModel(`ship-${f.kind}`).then((g) => { if (g) { im.geometry.dispose(); im.geometry = g; } });
  im.frustumCulled = false;
  const obj = new THREE.Object3D();
  function update(t, landmark = 1) {
    for (let k = 0; k < f.n; k++) {
      const a = k / f.n * 6.283 + t * f.speed * (1 + (k % 2) * 0.15);
      const r = f.radius * (0.65 + 0.35 * ((k * 0.618) % 1));
      obj.position.set(centre.x + Math.cos(a) * r, waterY + 0.02, centre.z + Math.sin(a) * r);
      obj.rotation.set(Math.sin(t * 0.9 + k) * 0.04, -a, Math.sin(t * 0.7 + k * 2) * 0.06);   // heading along the circle, a gentle roll
      obj.scale.setScalar(f.span * (1 + (Math.min(landmark, 7) - 1) * 1.8));   // board-game pieces from afar
      obj.updateMatrix();
      im.setMatrixAt(k, obj.matrix);
    }
    im.instanceMatrix.needsUpdate = true;
  }
  return { mesh: im, update };
}

/** Zoomed out, plumes and flyers grow with the models (1 close in .. ~2.4 far out). */
export const effectUniforms = { landmark: uniform(1), light: uniform(new THREE.Color(1, 1, 1)),   // (light: the day's, on smoke and spray)
  gold: uniform(0), silver: uniform(0) };   // (how far Laurelin and Telperion are in flower: main.js, from sky-cycle.js)

// The light of the Two Trees (Silm: Of the Beginning of Days), until the Darkening (YT 1495). About each crown a glow;
// under it a veil of light falling to the mound, in slow shafts; the dew of Telperion and the rain of Laurelin falling
// through it; sparks of light adrift among the leaves; a glow over each of the Wells of Varda, where the light is
// hoarded. All as bright as the Tree is in flower. Where things stand comes from the piece's own measures (its
// catalog entry's `extra`, written by tools/blender/aman_trees.py: model metres; the piece faces south, so its +X is
// east and its +Z south). The light these shed on the land is tree-shine.js; this file feeds it each frame.
const TREE_LOOK = {
  silver: { col: 0xb9cfff, fall: [0.028, 0.05], drop: 0.1, veil: 0.17, halo: 0.6 },      // a dew: slow, fine
  gold: { col: 0xffb944, fall: [0.05, 0.1], drop: 0.125, veil: 0.24, halo: 1.0 },       // a rain: quicker, heavier
};

function treeLights(extra, base, s, low) {
  const L = effectUniforms.landmark;
  const out = [], veils = [], hearts = {};
  const spriteMat = () => {
    const m = new THREE.SpriteNodeMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending });
    m.fog = false;
    return m;
  };
  const d = length(uv().sub(0.5)).mul(2);
  const soft = (p) => float(1).sub(smoothstep(0.0, 1.0, d)).pow(p);
  for (const key of ["silver", "gold"]) {
    const E = extra[key], look = TREE_LOOK[key], k = effectUniforms[key];
    const [cx, cy, cz, cr, ch] = E.crown.map((v) => v * s);
    const foot = E.foot[1] * s, r = cr * 0.8;
    const at = (x, y, z) => vec3(base.x, base.y, base.z).add(vec3(x, y, z).mul(L));
    hearts[key] = [cx, cy - ch * 0.25, cz];
    // the glow about the crown: wide and soft, a brighter heart within
    const hm = spriteMat();
    hm.positionNode = at(cx, cy, cz);
    hm.scaleNode = float(r * 5.2).mul(L).mul(sin(time.mul(0.55).add(key === "gold" ? 1.7 : 0)).mul(0.035).add(1));
    hm.colorNode = color(look.col).mul(1.5);
    hm.opacityNode = soft(2.3).mul(0.62).add(float(1).sub(smoothstep(0.0, 0.42, d)).pow(2).mul(0.3)).mul(k).mul(look.halo);
    const halo = new THREE.Sprite(hm);
    // the veil of light under the boughs: a cone from the crown to the mound, brightest seen through its heart,
    // slow shafts turning in it
    const top = cy - ch * 0.3, h = top - foot;
    const geo = new THREE.CylinderGeometry(r * 0.72, r * 1.2, h, 40, 1, true);
    geo.translate(cx, foot + h / 2, cz);
    const vm = new THREE.MeshBasicNodeMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide });
    vm.fog = false;
    const u = uv().x.mul(6.2832), v = uv().y;
    const shafts = sin(u.mul(5).add(time.mul(0.21))).mul(sin(u.mul(9).sub(time.mul(0.13)))).mul(0.4).add(0.6);
    vm.colorNode = color(look.col);
    vm.opacityNode = normalView.z.abs().pow(1.4).mul(smoothstep(0.0, 0.3, v)).mul(v.mul(0.6).add(0.4))
      .mul(float(1).sub(smoothstep(0.82, 1.0, v).mul(0.6))).mul(shafts).mul(k).mul(look.veil);
    const veil = new THREE.Mesh(geo, vm);
    veil.position.set(base.x, base.y, base.z);
    veils.push(veil);
    // the dew, the rain: motes of light falling from under the leaves to the grass
    const fm = spriteMat();
    const r1 = hash(instanceIndex), r2 = hash(instanceIndex.add(5)), r3 = hash(instanceIndex.add(11));
    const ang = r1.mul(6.283), rad = r2.sqrt().mul(r);
    const age = fract(time.mul(mix(float(look.fall[0]), float(look.fall[1]), r3)).add(r1.mul(7)));
    fm.positionNode = at(cx, 0, cz).add(vec3(cos(ang).mul(rad).add(sin(time.mul(0.4).add(r1.mul(30))).mul(0.05)),
      mix(float(cy - ch * 0.1), float(foot + 0.05), age.pow(1.35)), sin(ang).mul(rad)).mul(L));
    fm.scaleNode = float(look.drop).mul(r3.mul(0.7).add(0.65)).mul(L);
    fm.colorNode = color(look.col).mul(2.3);
    fm.opacityNode = float(1).sub(smoothstep(0.1, 1.0, d)).pow(1.5).mul(smoothstep(0.0, 0.12, age)).mul(float(1).sub(smoothstep(0.8, 1.0, age))).mul(k);
    const falling = new THREE.Sprite(fm);
    falling.count = low ? 48 : 120;
    out.push(halo, veil, falling);
    // the glow over the Tree's vat: hoarded light, bright while the Tree sleeps too
    const [wx, wy, wz, wr] = E.well.map((v) => v * s);
    const hoard = k.mul(0.45).add(0.4);
    const wm = spriteMat();
    wm.positionNode = at(wx, wy + wr * 0.4, wz);
    wm.scaleNode = float(wr * 4.4).mul(L);
    wm.colorNode = color(look.col).mul(1.4);
    wm.opacityNode = soft(2.2).mul(0.3).mul(hoard);
    out.push(new THREE.Sprite(wm));
    if (low) continue;
    // sparks adrift among the leaves and about the crown, each kindling and fading in its own time
    const sm = spriteMat();
    const q1 = hash(instanceIndex.add(21)), q2 = hash(instanceIndex.add(27)), q3 = hash(instanceIndex.add(33));
    const th = q1.mul(6.283).add(time.mul(q3.sub(0.5).mul(0.08))), ph = q2.mul(2).sub(1);
    const shell = float(r).mul(q3.mul(0.75).add(0.55)), flat = float(1).sub(ph.mul(ph)).sqrt();
    sm.positionNode = at(cx, cy, cz).add(vec3(cos(th).mul(flat).mul(shell), ph.mul(ch * 1.05).add(sin(time.mul(0.3).add(q1.mul(40))).mul(0.12)),
      sin(th).mul(flat).mul(shell)).mul(L));
    sm.scaleNode = float(0.11).mul(q2.mul(0.8).add(0.6)).mul(L);
    sm.colorNode = color(look.col).mul(2.6);
    sm.opacityNode = float(1).sub(smoothstep(0.1, 1.0, d)).pow(1.6).mul(sin(time.mul(q3.mul(1.4).add(0.5)).add(q1.mul(50))).mul(0.5).add(0.5).pow(3)).mul(k);
    const sparks = new THREE.Sprite(sm);
    sparks.count = 90;
    // light rising off the vat
    const rm = spriteMat();
    const a2 = hash(instanceIndex.add(41)).mul(6.283), d2 = hash(instanceIndex.add(47)).sqrt().mul(wr * 0.9);
    const up = fract(time.mul(hash(instanceIndex.add(53)).mul(0.06).add(0.05)).add(hash(instanceIndex.add(59))));
    rm.positionNode = at(wx, wy, wz).add(vec3(cos(a2).mul(d2), up.mul(wr * 2.6), sin(a2).mul(d2)).mul(L));
    rm.scaleNode = float(0.085).mul(L);
    rm.colorNode = color(look.col).mul(2.2);
    rm.opacityNode = float(1).sub(smoothstep(0.1, 1.0, d)).pow(1.5).mul(smoothstep(0.0, 0.15, up)).mul(float(1).sub(smoothstep(0.5, 1.0, up))).mul(hoard);
    const rising = new THREE.Sprite(rm);
    rising.count = 22;
    out.push(sparks, rising);
  }
  for (const o of out) { o.frustumCulled = false; o.renderOrder = 4; }
  return { objects: out, update(landmark) {
    for (const v of veils) v.scale.setScalar(landmark);
    // (what the land is lit by: tree-shine.js)
    for (const [key, at] of [["silver", shine.silverAt], ["gold", shine.goldAt]]) {
      const [x, y, z] = hearts[key];
      at.value.set(base.x + x * landmark, base.y + y * landmark, base.z + z * landmark);
    }
    shine.reach.value = landmark;
    shine.silver.value = glowUniforms.cool.value = effectUniforms.silver.value;
    shine.gold.value = glowUniforms.warm.value = effectUniforms.gold.value;
  } };
}

// The lamps of Tirion: a soft silver glow on every light of crystal the piece carries (its catalogue lists them,
// extra.lights: x, y, z in the model's metres and a size in tenths, one after another): the lamps along its ways, the
// lights in its belvederes and on its towers' points. Faint while Laurelin blazes, bright in Telperion's hours; one
// draw for them all, and on a phone (no bloom there) they are what makes the city's lamps shine.
function tirionLights(list, s, bearing) {
  const n = Math.floor(list.length / 4);
  const b = THREE.MathUtils.degToRad(bearing ?? 180), cb = Math.cos(b), sb = Math.sin(b);
  const off = new THREE.InstancedBufferAttribute(new Float32Array(n * 4), 4);
  for (let i = 0; i < n; i++) {
    const lx = list[i * 4], ly = list[i * 4 + 1], lz = list[i * 4 + 2];
    off.setXYZW(i, -cb * lx + sb * lz, ly, -sb * lx - cb * lz, list[i * 4 + 3] / 10);
  }
  const O = instancedBufferAttribute(off);
  const at = uniform(new THREE.Vector3()), k = uniform(1), tall = uniform(1), lit = uniform(0);
  const m = new THREE.SpriteNodeMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending });
  m.fog = false;
  const P = at.add(vec3(O.x.mul(k), O.y.mul(k).mul(tall), O.z.mul(k)));
  m.positionNode = P;
  // (never under a couple of pixels: from afar the city is a cluster of small lights)
  m.scaleNode = vec2(max(O.w.mul(k).mul(8.0), length(P.sub(cameraPosition)).mul(lampUniforms.pxK).mul(2.4)));
  const d = length(uv().sub(0.5)).mul(2);
  const core = smoothstep(0.4, 0.0, d), halo = smoothstep(1.0, 0.0, d).pow(2.4);
  const twinkle = sin(time.mul(1.3).add(hash(instanceIndex).mul(40))).mul(0.1).add(0.9);
  const strength = effectUniforms.silver.mul(0.8).add(0.2).mul(lit).mul(twinkle);
  m.colorNode = vec3(0.74, 0.86, 1.0).mul(core.mul(1.6).add(halo.mul(0.55))).mul(strength);
  m.opacityNode = float(1);
  const object = new THREE.Sprite(m);
  object.count = n;
  object.frustumCulled = false;
  object.renderOrder = 4;
  return { object, update(S) {
    const pc = S?.pieceFor?.("place/tirion");
    if (!pc) return;
    const f = pc.f;
    at.value.set(pc.x, pc.h0 + pc.lift, pc.z);
    k.value = s * f;
    tall.value = f > 1.01 && !pc.land ? 1 + ((S.tall ?? 1) - 1) * Math.min(1, (f - 1) / 0.5) : 1;
    lit.value = f > 0.01 && !pc.gone ? 1 : 0;
  } };
}

// The silver lamp of the Mindon Eldaliéva, which "shone far out into the mists of the sea" (Silm ch. 5): a glow about
// the lamp at the tower's head and, from afar, a star with four fine rays that keeps its size on the screen. Where
// the lamp stands comes from the piece's own measures (tirion's catalog `extra.lamp`, written by
// tools/blender/tirion_city.py: model metres x, y, z and the lamp's radius); the piece's place, size and stretch from
// settlements.js each frame (`S`). Brightest in Telperion's hours; it shines on while Laurelin blazes, fainter.
function mindonLamp(lamp, s, bearing, low) {
  const [lx, ly, lz, lr] = lamp;
  const b = THREE.MathUtils.degToRad(bearing ?? 180);             // (model +X -> (-cos b, -sin b), +Z -> (sin b, -cos b))
  const ox = -Math.cos(b) * lx + Math.sin(b) * lz, oz = -Math.sin(b) * lx - Math.cos(b) * lz;
  const at = uniform(new THREE.Vector3()), size = uniform(1), lit = uniform(0);
  const d = length(uv().sub(0.5)).mul(2);
  const mat = () => {
    const m = new THREE.SpriteNodeMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending });
    m.fog = false;
    return m;
  };
  const k = effectUniforms.silver.mul(0.5).add(0.5).mul(lit);
  const pulse = sin(time.mul(0.7)).mul(0.05).add(1);
  const hm = mat();
  hm.positionNode = at;
  hm.scaleNode = size.mul(lr * 30).mul(pulse);
  hm.colorNode = color(0xcfe0ff).mul(1.4);
  hm.opacityNode = float(1).sub(smoothstep(0.0, 1.0, d)).pow(2.6).mul(0.6).mul(k);
  const sm = mat();
  sm.sizeAttenuation = false;
  sm.positionNode = at;
  const q = abs(uv().sub(0.5)).mul(2);
  const rays = float(1).sub(smoothstep(0.0, 0.045, q.x.min(q.y))).mul(float(1).sub(smoothstep(0.08, 1.0, q.x.max(q.y))));
  sm.scaleNode = float(low ? 0.045 : 0.055).mul(pulse);
  sm.colorNode = color(0xe6eeff).mul(1.8);
  sm.opacityNode = float(1).sub(smoothstep(0.0, 0.3, d)).pow(2).add(rays.mul(0.45)).mul(k);
  const objects = [new THREE.Sprite(hm), new THREE.Sprite(sm)];
  for (const o of objects) { o.frustumCulled = false; o.renderOrder = 4; }
  return { objects, update(S) {
    const pc = S?.pieceFor?.("place/tirion");
    if (!pc) return;
    const f = pc.f, tall = f > 1.01 && !pc.land ? 1 + ((S.tall ?? 1) - 1) * Math.min(1, (f - 1) / 0.5) : 1;
    at.value.set(pc.x + ox * s * f, pc.h0 + pc.lift + ly * s * f * tall, pc.z + oz * s * f);
    size.value = s * f;
    lit.value = f > 0.01 && !pc.gone ? 1 : 0;
  } };
}

/** One rising, drifting, fading plume of soft sprites. */
function plume(p, base) {
  const m = new THREE.SpriteNodeMaterial({ transparent: true, depthWrite: false });
  const i = float(instanceIndex), r1 = hash(instanceIndex), r2 = hash(instanceIndex.add(7)), r3 = hash(instanceIndex.add(13));
  const age = fract(time.mul(p.rate).add(i.div(p.n)));                  // 0 at the vent .. 1 gone
  const wind = vec3(p.dir?.[0] ?? 1.0, 0, p.dir?.[1] ?? 0.35).mul(age.pow(1.6)).mul(p.h * (p.wind ?? 0.35));
  const wobble = vec3(sin(time.mul(0.7).add(r1.mul(6.28))), 0, cos(time.mul(0.6).add(r2.mul(6.28)))).mul(age).mul(p.w * 0.4);
  const spread = (p.spread ? vec3(r1.sub(0.5), 0, r2.sub(0.5)).mul(p.spread) : vec3(0)).add(vec3(p.off?.[0] ?? 0, 0, p.off?.[1] ?? 0));
  const L = effectUniforms.landmark;
  m.positionNode = vec3(base.x, base.y + (p.dy || 0), base.z).add(spread.add(vec3(0, age.mul(p.h), 0)).add(wind).add(wobble).mul(L));
  m.scaleNode = float(p.w).mul(age.mul(2.2).add(0.35)).mul(r3.mul(0.5).add(0.75)).mul(L);
  // Soft round puff with a little inner texture.
  const d = length(uv().sub(0.5)).mul(2);
  const puff = float(1).sub(smoothstep(0.35, 1.0, d)).mul(mx_noise_float(uv().mul(3).add(r1.mul(9))).mul(0.35).add(0.75));
  const fade = smoothstep(0.0, 0.08, age).mul(float(1).sub(smoothstep(0.55, 1.0, age)));
  let c = color(p.col).mul(effectUniforms.light);
  if (p.glow) c = mix(color(p.glow).mul(2.2), c, smoothstep(0.0, 0.18, age));    // lit from below by fire
  m.colorNode = c;
  m.opacityNode = puff.mul(fade).mul(p.mist ? 0.38 : p.spread ? 0.55 : 0.8);
  const s = new THREE.Sprite(m);
  s.count = p.n;
  s.frustumCulled = false;
  s.renderOrder = 3;
  return s;
}

// Lights over the Dead Marshes: pale flames like candles, here and there among the pools, that lure the
// unwary down to the faces of the dead (TT IV-2); the marsh spread over the field of Dagorlad (SA 3434). Seen only close in.
const WISPS = [{ place: "place/dead-marshes", when: (y) => y >= 4024, n: 46, r: 3.4, col: 0xb9e06a, size: 0.1 }];

/** Small flickering lights drifting a little above the ground: bright, so the bloom gives them a halo. */
function wisps(p, base) {
  const m = new THREE.SpriteNodeMaterial({ transparent: true, depthWrite: false });
  const r1 = hash(instanceIndex), r2 = hash(instanceIndex.add(5)), r3 = hash(instanceIndex.add(11)), r4 = hash(instanceIndex.add(17));
  const ang = r1.mul(6.283), rad = r2.sqrt().mul(p.r);
  const drift = vec3(sin(time.mul(0.11).add(r3.mul(6.28))), 0, cos(time.mul(0.09).add(r4.mul(6.28)))).mul(0.35);
  const bob = sin(time.mul(r3.mul(0.8).add(0.5)).add(r4.mul(9))).mul(0.04).add(0.09);
  m.positionNode = vec3(base.x, base.y, base.z).add(vec3(cos(ang).mul(rad), bob, sin(ang).mul(rad))).add(drift);
  // each light wakes, burns a while and goes out; a faint flutter while it burns
  const life = sin(time.mul(r2.mul(0.35).add(0.18)).add(r1.mul(40))).mul(0.5).add(0.5);
  const flick = mx_noise_float(vec2(time.mul(3.0), r3.mul(50))).mul(0.25).add(0.85);
  const on = smoothstep(0.45, 0.8, life).mul(flick);
  const close = float(1).sub(smoothstep(1.15, 1.6, effectUniforms.landmark));
  m.scaleNode = float(p.size).mul(on.mul(0.5).add(0.6));
  const d = length(uv().sub(0.5)).mul(2);
  m.colorNode = color(p.col).mul(2.0);
  m.opacityNode = float(1).sub(smoothstep(0.15, 1.0, d)).pow(1.6).mul(on).mul(close);
  const s = new THREE.Sprite(m);
  s.count = p.n;
  s.frustumCulled = false;
  s.renderOrder = 4;
  return s;
}

/** A simple bird (the ravens, the crebain): a body and two wings, their part in `part` (1 left, 2 right). */
function birdGeometry(col) {
  const g = new THREE.BufferGeometry();
  const v = [
    // body (a thin diamond along +z)
    0, 0, 0.5, 0.06, 0, 0, 0, 0, -0.45, -0.06, 0, 0,
    // left wing
    -0.05, 0, 0.12, -0.5, 0, -0.05, -0.05, 0, -0.12,
    // right wing
    0.05, 0, 0.12, 0.5, 0, -0.05, 0.05, 0, -0.12,
  ];
  const c = new THREE.Color(col), rgb = [];
  for (let i = 0; i < 10; i++) rgb.push(c.r, c.g, c.b);
  g.setAttribute("position", new THREE.Float32BufferAttribute(v, 3));
  g.setAttribute("color", new THREE.Float32BufferAttribute(rgb, 3));
  g.setAttribute("part", new THREE.Float32BufferAttribute([0, 0, 0, 0, 1, 1, 1, 2, 2, 2], 1));
  g.setIndex([0, 1, 2, 0, 2, 3, 4, 5, 6, 7, 9, 8]);
  g.computeVertexNormals();
  return g.toNonIndexed();
}

// The flyers' models (tools/blender/make_creatures.py): where the wing hinges (|x| of the shoulder), its half span,
// how far it beats (radians), how far the tail sways. The bird stands in while a model loads.
export const FLYERS = {
  bird: { hinge: 0.05, half: 0.5, amp: 0.6, sway: 0 },
  eagle: { hinge: 0.029, half: 0.5, amp: 0.3, sway: 0 },
  fellbeast: { hinge: 0.026, half: 0.5, amp: 0.42, sway: 0.08 },
  smaug: { hinge: 0.11, half: 1.75, amp: 0.36, sway: 0.1, metal: 0, rough: 0.85, tint: [0.9, 0.75, 0.7] },   // red-gold scales (any sheen read salmon-pink from above)
};

/** Flyers circling a point, worked out on the GPU: each one's circle, height and phase set once; the wings beat about
 * their hinge, the tail sways, the body banks into the turn. Nothing is uploaded per frame. */
function flock(f, centre, groundAt) {
  const F = FLYERS[f.model] || FLYERS.bird;
  const m = new THREE.MeshStandardNodeMaterial({ vertexColors: true, roughness: F.rough ?? 0.9, metalness: F.metal ?? 0,
    side: THREE.DoubleSide, flatShading: true });
  if (F.tint) m.color.setRGB(...F.tint);                   // (multiplies the vertex colours)
  const land = uniform(1);
  const iA = new Float32Array(f.n * 4), iB = new Float32Array(f.n * 4);
  for (let k = 0; k < f.n; k++) {
    const a = Math.sin(k * 12.9898) * 0.5 + 0.5, b = Math.sin(k * 78.233) * 0.5 + 0.5;
    const r = f.radius * (0.55 + 0.6 * a), w = f.speed * (0.8 + 0.4 * b) * (k % 3 === 0 ? -1 : 1);
    let floor = -Infinity;                                   // never through a mountain: the circle's highest ground
    for (let j = 0; j < 48; j++) {
      const q = j / 48 * 6.283;
      floor = Math.max(floor, groundAt(centre.x + Math.cos(q) * r, centre.z + Math.sin(q) * r));
    }
    const y = Math.max(centre.y + f.height * (0.75 + 0.4 * b), floor + f.span * 0.9 + 1.6);
    iA.set([r, w, a * 6.283, y], k * 4);
    iB.set([f.span * (0.85 + 0.3 * b), b * 6.283 + k, 0, 0], k * 4);
  }
  const ia = attribute("iA", "vec4"), ib = attribute("iB", "vec4"), part = attribute("part", "float");
  const g = positionGeometry, phase = ib.y;
  const beat = sin(time.mul(f.flap * 6).add(phase)).mul(0.5).add(sin(time.mul(0.4).add(phase)).mul(0.3));
  // the wing about its hinge: the tip beating a little further than the arm
  const isWing = part.greaterThan(0.5).and(part.lessThan(2.5));
  const d = max(abs(g.x).sub(F.hinge), 0);
  const ang = beat.mul(F.amp).mul(d.div(F.half).mul(0.5).add(0.75));
  const wx = sign(g.x).mul(d.mul(cos(ang)).add(F.hinge)), wy = g.y.add(d.mul(sin(ang)));
  // the tail streaming, swaying side to side behind
  const isTail = part.greaterThan(2.5);
  const sway = sin(time.mul(1.3).add(phase).add(g.z.mul(2.5))).mul(F.sway).mul(max(g.z.negate().sub(0.1), 0));
  const lx = select(isWing, wx, g.x.add(select(isTail, sway, float(0))));
  const ly = select(isWing, wy, g.y);
  const sc = ib.x.mul(land);
  const L = vec3(lx, ly, g.z).mul(sc);
  // banked into the turn (about its length), then turned along the circle (about the vertical)
  const dir = sign(ia.y), bank = dir.mul(0.35), cb = cos(bank), sb = sin(bank);
  const B = vec3(L.x.mul(cb).sub(L.y.mul(sb)), L.x.mul(sb).add(L.y.mul(cb)), L.z);
  const around = time.mul(ia.y).add(ia.z);
  const yaw = around.negate().add(select(dir.greaterThan(0), float(Math.PI), float(0)));
  const cy = cos(yaw), sy = sin(yaw);
  const R = vec3(B.x.mul(cy).add(B.z.mul(sy)), B.y, B.z.mul(cy).sub(B.x.mul(sy)));
  const bob = sin(time.mul(0.3).add(phase)).mul(0.6);
  m.positionNode = R.add(vec3(cos(around).mul(ia.x).add(centre.x), ia.w.add(bob), sin(around).mul(ia.x).add(centre.z)));
  const attrA = new THREE.InstancedBufferAttribute(iA, 4), attrB = new THREE.InstancedBufferAttribute(iB, 4);
  const geoFrom = (base) => {
    const geo = new THREE.InstancedBufferGeometry();
    for (const k of ["position", "normal", "color", "part"]) if (base.attributes[k]) geo.setAttribute(k, base.attributes[k]);
    geo.setAttribute("iA", attrA);
    geo.setAttribute("iB", attrB);
    geo.instanceCount = f.n;
    return geo;
  };
  const mesh = new THREE.Mesh(geoFrom(birdGeometry(f.col)), m);
  mesh.frustumCulled = false;
  if (f.model) loadModel(f.model).then((base) => { if (base) { mesh.geometry.dispose(); mesh.geometry = geoFrom(base); } });
  return { mesh, update: (t, landmark = 1) => { land.value = landmark; } };
}

/** `ys`: the date shown, in years since the First Age began (see timeline.json). */
export function buildEffects(atlas, ys, heroCatalog = null, low = false) {
  const group = new THREE.Group();
  const byId = Object.fromEntries([...atlas.meta.places, ...(atlas.meta.areas || [])].map((p) => [p.id, p]));
  // (on the map of all the Ages each place keeps its own date: Orodruin's fires as in the War of the Ring, beside
  // Beleriand in the Siege)
  const at = (pl) => (pl?.when ? yearsOf(pl.when) : ys);
  for (const p of PLUMES) {
    const pl = byId[p.place];
    if (!pl || !p.when(at(pl))) continue;
    // (offset: km east and south of the place, where a piece's summit stands off its origin; dy then lifts the
    // plume from the ground there to the summit)
    const x = pl.x + (p.offset?.[0] ?? 0), z = pl.z + (p.offset?.[1] ?? 0);
    group.add(plume(p, { x, y: atlas.heightAt(x, z), z }));
  }
  let trees = null;
  {
    const pl = byId["place/two-trees"], extra = heroCatalog?.byId["two-trees"]?.extra;
    if (pl && extra && shine.on) {
      trees = treeLights(extra, { x: pl.x, y: atlas.heightAt(pl.x, pl.z), z: pl.z }, heroScale(pl.id), low);
      group.add(...trees.objects);
    }
  }
  let mindon = null, cityLights = null;
  {
    const pl = byId["place/tirion"], lamp = heroCatalog?.byId["tirion"]?.extra?.lamp;
    if (pl && lamp) {
      mindon = mindonLamp(lamp, heroScale(pl.id), facingOf(pl.id), low);
      group.add(...mindon.objects);
    }
    const lights = heroCatalog?.byId["tirion"]?.extra?.lights;
    if (pl && lights?.length) {
      cityLights = tirionLights(lights, heroScale(pl.id), facingOf(pl.id));
      group.add(cityLights.object);
    }
  }
  for (const p of WISPS) {
    const pl = byId[p.place];
    if (!pl || !p.when(at(pl))) continue;
    group.add(wisps(p, { x: pl.x, y: atlas.heightAt(pl.x, pl.z), z: pl.z }));
  }
  const flocks = [];
  for (const f of FLOCKS) {
    const pl = byId[f.near];
    if (!pl || !f.when(at(pl))) continue;
    const x = pl.x + f.offset[0], z = pl.z + f.offset[1];
    const fl = flock(f, { x, y: atlas.heightAt(x, z), z }, atlas.heightAt);
    fl.model = f.model;
    flocks.push(fl);
    group.add(fl.mesh);
  }
  for (const f of FLEETS) {
    const pl = byId[f.near];
    if (!pl || !f.when(at(pl))) continue;
    const c = waterRing(atlas, pl, f.radius, f.from ?? 0);
    if (!c) continue;
    const fl = fleet(f, c, Math.max(0, atlas.heightAt(c.x, c.z)));
    flocks.push(fl);
    group.add(fl.mesh);
  }
  const t0 = performance.now();
  return { group, update: (landmark = 1, settlements = null) => {
    effectUniforms.landmark.value = landmark;
    trees?.update(landmark);
    mindon?.update(settlements);
    cityLights?.update(settlements);
    const t = (performance.now() - t0) / 1000;
    for (const f of flocks) f.update(t, landmark);
  },
  /** Hide (or show again) the flocks of one model: Smaug circling the Mountain while a journey's scene has him fly
   * to Lake-town and fall (scenes.js). */
  hide(model, on) { for (const f of flocks) if (f.model === model) f.mesh.visible = !on; } };
}
