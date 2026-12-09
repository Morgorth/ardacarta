// Campaign-map forests: board-game tree miniatures (tree-kit.js) at map scale (trees ~180x
// life size, as on strategy-game maps), scattered in chunks around the camera from the
// land-type map. Far away, the canopy texture on the ground stands in for them.
import * as THREE from "three/webgpu";
import { seasonLook } from "./weather.js";
import { buildTreeKit, familyOf } from "./tree-kit.js";
import { attribute, uniform, float, vec3, sin, cos, smoothstep, mix, select, positionGeometry, positionLocal, instanceIndex, time, cameraPosition, normalGeometry, hash
} from "three/tsl";
import { quality } from "./quality.js";
import { latitudeAt } from "./sky-cycle.js";
import { shine, shineOn, starLift } from "./tree-shine.js";

const SCALE = 0.18;                 // scene units (km) per metre of tree
const CHUNK = 24;                   // km
// (lighter tiers draw the near woods out to a shorter distance, with smaller buffers: quality.js)
const REACH = Math.sqrt(quality.forest);
const FAR_LEVELS = [{ range: 110 * REACH, spacing: 1.2, k: 1 }, { range: 260 * REACH, spacing: 2.3, k: 1.3 }];
// Zoomed in on a town, trees at 180x life size would tower over the 18x models: near the
// camera they shrink to 40% and stand 2.5x closer, so woods keep the same cover.
const CLOSE_K = 0.42;
const CLOSE_LEVELS = [{ range: 50, spacing: 0.5, k: CLOSE_K }, ...FAR_LEVELS];
// Toward the edge of the close ring (and as the view widens toward the far mode) the close trees
// grow to full size and thin to the far level's density in the shader, so neither the ring nor
// the switch between the modes shows as a jump.
const RING = [26, 44];                       // km from the eye: close trees grown and thinned across this
const THIN = (0.5 / 1.2) ** 2;               // the share of close trees the far spacing keeps
const NEAR_PIECE = 7;                        // km beyond a clearing's edge over which close trees grow back to size
const STRIDE = 24;                           // per tree: matrix 16, colour 3, base xyz + baked k 4, rank 1
const CAPACITY = Math.round(26000 * quality.forest);

const SETS = {
  // Fangorn: old gnarled trees, a few dark firs, and Treebeard's rowans (TT III-4).
  fangorn: { "ent-a": 3, "ent-b": 3, "ent-c": 2.5, "oak-a": 0.8, fir: 0.6, rowan: 0.5 },
  // Mirkwood: dark gnarled trees, dark conifers in the south (Hobbit ch. 8).
  mirkwood: { "mirk-a": 3, "mirk-b": 3, "spruce-a": 1.2, "spruce-b": 1 },
  // The Old Forest: grey old trees, willows by the Withywindle (FR I-6).
  oldforest: { "old-a": 3, "ent-b": 1, willow: 1.5, "oak-b": 1 },
  mallorn: { "mallorn-a": 3, "mallorn-b": 2 },
  conifer: { "spruce-a": 3, "spruce-b": 2, fir: 2, "pine-a": 2, "pine-b": 1.5 },
  broadleaf: { "oak-a": 2.5, "oak-b": 2, "beech-a": 2, "beech-b": 1.8, "birch-a": 1.2, "birch-b": 1, rowan: 0.3 },
  woodland: { "birch-a": 2.5, "birch-b": 2, "oak-a": 1.5, "pine-a": 1, rowan: 0.4 },
  open: { "oak-a": 2, "oak-b": 1, "birch-a": 1, willow: 0.15 },
  // Ithilien and the warm south: groves of cedar, cypress, olive and holm-oak among glades (TT IV-4: "cedars,
  // cypresses ... tamarisk and pungent terebinth, olive and bay"); the kit's dark round oaks stand for the holm-oaks.
  south: { cedar: 1.8, cypress: 1.6, olive: 1.4, "pine-a": 1.2, "oak-b": 1.6, "oak-a": 0.5, fir: 0.4 },
  // the far south's shores (Umbar, the Harad coast): palms among the olives and cypresses
  palms: { "palm-a": 2.4, "palm-b": 2, olive: 1.4, cypress: 0.6 },
  // Hollin: "the land of Hollin ... holly-trees" (FR II-3, II-4), with its oaks
  hollin: { holly: 3, "oak-a": 1.4, "oak-b": 1, "beech-a": 0.6, "birch-a": 0.4 },
};
/** 0..1: groves and glades, a few km across (warm southern woods grow in clumps, not an even scatter). */
const grove = (x, z) => {
  const v = Math.sin(x * 0.23 + 2.1 * Math.sin(z * 0.11)) * Math.sin(z * 0.19 + 2.3 * Math.sin(x * 0.13 + 1.7));
  return Math.min(1, Math.max(0, (v + 0.15) * 1.6));
};

function hash2(x, z, salt) {
  // (two rounds of mixing: with one, neighbouring trees' picks lined up in diagonal bands)
  let h = (Math.imul(x | 0, 374761393) + Math.imul(z | 0, 668265263) + Math.imul(salt, 1442695041)) | 0;
  h = Math.imul(h ^ (h >>> 15), 0x2c1b3c6d);
  h = Math.imul(h ^ (h >>> 12), 0x297a2d39);
  h = Math.imul(h ^ (h >>> 15), 1274126177);
  return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
}
/** A tree's colour: brightness and a warm or cool cast, so neighbours read apart. */
function tint(gx, gz) {
  const v = 0.8 + hash2(gx, gz, 31) * 0.4, w = hash2(gx, gz, 37) * 2 - 1;      // w: -1 cool .. 1 warm
  return [v * (1 + 0.07 * w), v * (1 + 0.02 * Math.abs(w)), v * (1 - 0.12 * w)];
}
function pick(set, u) {
  let total = 0; for (const k in set) total += set[k];
  let acc = 0; for (const k in set) { acc += set[k] / total; if (u <= acc) return k; }
  return Object.keys(set)[0];
}

/** Distance (km) from (x, z) to the edge of a clearing. The edge is a ragged woodland margin, bays and
 * tongues of open ground, not a drawn circle; it only ever reaches out past `r`, so no tree stands on a
 * piece's plate. Each clearing gets its own shape from its position. */
export function clearEdge(c, x, z) {
  const dx = x - c.x, dz = z - c.z, d = Math.hypot(dx, dz);
  if (d > c.r * 1.5 + 2) return d - c.r;
  const a = Math.atan2(dz, dx), k = c.x * 0.37 + c.z * 0.71;
  const w = 0.2 + 0.11 * Math.sin(3 * a + k) + 0.07 * Math.sin(5 * a + 1.7 * k) + 0.04 * Math.sin(9 * a + 2.3 * k);
  return d - c.r * (1 + Math.max(0, w));
}
/** `clear`: [{x, z, r}] (km) kept free of trees, e.g. the ground under town and hero models. */
/** `lanes`: polylines [[x, z], ...] (km), the roads: the near woods keep a verge clear along them (and step down
 * toward it), so a road through a wood is a ride between the trees, and a company on it can be seen. */
const VERGE = 0.22, VERGE_FADE = 0.7;          // km: clear, then trees stepping back up to full size
/** The top of the near wood at (x, z), km above the ground, once the forest is built (see `canopy` below). */
let canopyOf = null;
export const canopyAt = (x, z) => (canopyOf ? canopyOf(x, z) : 0);
/** A company on the map (journeys.js): the near trees standing between the eye and it, or about it, bow down to a
 * low thicket, so the figures are seen walking in the wood rather than hidden under its roof. `at`: the company's
 * middle (km); `r`: how far about it and about the line to the eye; `on`: 0..1, eased in and out. */
export const seeThrough = { at: uniform(new THREE.Vector3()), r: uniform(0.8), on: uniform(0) };
const SEE_LOW = 0.16;                          // (a tree in the way bows to a sixth of its height: a thicket, not a stump)
/** 1 for a tree left standing, down to LOW for one in the way of the view of the company (TSL, from its foot `b`). */
function seeFactor(b) {
  const P = seeThrough.at, E = cameraPosition;
  const ax = E.x.sub(P.x), az = E.z.sub(P.z), L2 = ax.mul(ax).add(az.mul(az)).max(1e-6);
  const bx = b.x.sub(P.x), bz = b.z.sub(P.z);
  // (the lane runs from the company to a little past the eye: a crown beside the eye would fill the view)
  const t = bx.mul(ax).add(bz.mul(az)).div(L2).clamp(0, 1.25);
  const dx = bx.sub(ax.mul(t)), dz = bz.sub(az.mul(t));
  const d = dx.mul(dx).add(dz.mul(dz)).sqrt();
  const R = seeThrough.r.mul(float(1).add(t.mul(0.35)));
  const inWay = float(1).sub(smoothstep(R.mul(0.6), R, d)).mul(float(1).sub(smoothstep(1.1, 1.25, t)));
  return mix(float(1), float(SEE_LOW), inWay.mul(seeThrough.on));
}

export async function buildForest(atlas, clear = [], lanes = []) {
  // the lanes' segments, bucketed by chunk
  const laneBuckets = new Map();
  for (const pts of lanes) for (let i = 0; i + 1 < pts.length; i++) {
    const [ax, az] = pts[i], [bx, bz] = pts[i + 1];
    const pad = VERGE + VERGE_FADE;
    for (let cx = Math.floor((Math.min(ax, bx) - pad) / CHUNK); cx <= Math.floor((Math.max(ax, bx) + pad) / CHUNK); cx++) {
      for (let cz = Math.floor((Math.min(az, bz) - pad) / CHUNK); cz <= Math.floor((Math.max(az, bz) + pad) / CHUNK); cz++) {
        const k = `${cx},${cz}`;
        if (!laneBuckets.has(k)) laneBuckets.set(k, []);
        laneBuckets.get(k).push([ax, az, bx, bz]);
      }
    }
  }
  const laneDist = (segs, x, z) => {
    let d = Infinity;
    for (const [ax, az, bx, bz] of segs) {
      const dx = bx - ax, dz = bz - az, L2 = dx * dx + dz * dz || 1e-9;
      const t = Math.min(1, Math.max(0, ((x - ax) * dx + (z - az) * dz) / L2));
      d = Math.min(d, Math.hypot(ax + dx * t - x, az + dz * t - z));
    }
    return d;
  };
  const kit = buildTreeKit();
  const want = new Set(Object.values(SETS).flatMap((s) => Object.keys(s)));
  const models = {};
  const group = new THREE.Group();
  // (physical, with a low specular: leaves seen against the sun lit up white, a pale veil over every far wood)
  const treeMat = new THREE.MeshPhysicalNodeMaterial({ vertexColors: true, roughness: 0.88, flatShading: true, specularIntensity: 0.2 });
  const farMat = treeMat.clone();
  const NU = { wide: uniform(0) };            // 0 zoomed in .. 1 the view about to leave the close mode
  {
    // (the instance transform is already applied here: scale about the tree's foot)
    const iB = attribute("iBase", "vec4"), rank = attribute("iRank", "float");
    const t = smoothstep(RING[0], RING[1], iB.xyz.sub(cameraPosition).length()).max(NU.wide);
    const keep = mix(float(1), float(THIN), t);
    const f = select(iB.w.lessThan(0.5), mix(iB.w, float(1), t).div(iB.w).mul(float(1).sub(smoothstep(keep.mul(0.75), keep, rank))), float(1));
    // A breath of wind: crowns sway a little, each tree in its own time, more toward the top.
    const ph = float(instanceIndex).mul(2.399), up = positionGeometry.y.div(22).clamp(0, 2.5);
    const sway = vec3(sin(time.mul(1.3).add(ph)), 0, cos(time.mul(0.9).add(ph.mul(1.7))).mul(0.6)).mul(up.mul(up).mul(0.016));
    treeMat.positionNode = positionLocal.sub(iB.xyz).add(sway).mul(f.mul(seeFactor(iB.xyz))).add(iB.xyz);
    // autumn in the broadleaf woods, snow on the crowns (weather.js)
    treeMat.colorNode = seasonLook(attribute("color", "vec3"), normalGeometry.y, { leaf: true, seed: hash(instanceIndex.add(311)) });
    farMat.colorNode = treeMat.colorNode;
    // (the woods about Ezellohar take the Trees' light: by each tree's foot, worked out at its corners)
    if (shine.on) farMat.emissiveNode = treeMat.emissiveNode = shineOn(attribute("color", "vec3"), iB.xyz, null, { dapple: false, sheen: 0.15 }).add(starLift(attribute("color", "vec3"))).toVarying();
  }
  for (const id of want) {
    if (!kit.near[id]) continue;
    const matA = new THREE.InstancedBufferAttribute(new Float32Array(CAPACITY * 16), 16);
    const colA = new THREE.InstancedBufferAttribute(new Float32Array(CAPACITY * 3), 3);
    const baseA = new THREE.InstancedBufferAttribute(new Float32Array(CAPACITY * 4), 4);
    const rankA = new THREE.InstancedBufferAttribute(new Float32Array(CAPACITY), 1);
    kit.near[id].setAttribute("iBase", baseA);
    kit.near[id].setAttribute("iRank", rankA);
    const im = new THREE.InstancedMesh(kit.near[id], treeMat, CAPACITY);
    im.instanceMatrix = matA;
    im.instanceColor = colA;
    im.count = 0;
    im.visible = false;              // (an empty instanced mesh still costs the renderer ~1 ms a frame: hidden while empty)
    im.frustumCulled = false;
    im.castShadow = false;           // map-scale trees: receive the terrain's shadows, don't cast
    im.receiveShadow = true;
    group.add(im);
    models[id] = { parts: [im], buf: matA.array, col: colA.array, matA, colA, baseA, rankA, n: 0, prevN: 0 };
  }

  const names = atlas.biomeNames;
  const lorien = atlas.meta.places.find((p) => p.id === "place/lothlorien");
  const hollin = atlas.meta.places.find((p) => p.id === "place/hollin");
  const PALM_LAT = 39.5;                                             // palms below this latitude (Umbar ~38°)
  // The ancient woods, told apart by the nearest of them.
  const ANCIENT = [["place/fangorn", "fangorn"], ["place/mirkwood", "mirkwood"], ["place/old-forest", "oldforest"]]
    .map(([id, set]) => { const p = atlas.meta.places.find((q) => q.id === id); return p && { x: p.x, z: p.z, set }; }).filter(Boolean);
  const ancientSet = (x, z) => {
    let best = "mirkwood", bd = Infinity;
    for (const a of ANCIENT) { const d = (x - a.x) ** 2 + (z - a.z) ** 2; if (d < bd) { bd = d; best = a.set; } }
    return best;
  };
  const habitat = (x, z) => {
    if (atlas.realmAt(x, z) > 0.3) return null;                     // (no woods in Mordor, within its mountains,
    if (atlas.realmNearAt(x, z) > 0.35 && atlas.heightAt(x, z) / atlas.EX > 0.7) return null;   // nor high on them)
    const b = names[atlas.biomeAt(x, z)];
    const wood = b === "ancient-forest" || b === "broadleaf-forest" || b === "woodland" || b === "conifer-forest";
    if (wood && lorien && Math.hypot(x - lorien.x, z - lorien.z) < 55) return ["mallorn", 0.8];   // the Golden Wood
    if (hollin && Math.hypot(x - hollin.x, z - hollin.z) < 75 && (b === "woodland" || b === "broadleaf-forest" ||
      b === "grassland" || b === "heath")) return ["hollin", b === "woodland" || b === "broadleaf-forest" ? 0.7 : 0.03];
    if (b === "ancient-forest") { const set = ancientSet(x, z); return [set, set === "fangorn" ? 0.8 : 0.92]; }
    if (b === "conifer-forest" || b === "taiga") return ["conifer", 0.9];
    if (b === "broadleaf-forest") return ["broadleaf", 0.9];
    if (b === "woodland") return ["woodland", 0.5];
    if (b === "mediterranean") return [latitudeAt(z) < PALM_LAT ? "palms" : "south", 0.04 + 0.4 * grove(x, z)];
    // (farmland's hedgerow trees, oaks in the lanes: the Shire's "well-ordered and well-farmed countryside", Prologue)
    if (b === "farmland") return ["open", 0.03];
    if (b === "grassland" || b === "heath") return ["open", 0.012];
    if (b === "tundra") return ["conifer", 0.006];                               // (the odd stunted spruce)
    return null;
  };

  const m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), s = new THREE.Vector3(), p = new THREE.Vector3();
  const up = new THREE.Vector3(0, 1, 0);
  const cache = new Map();
  function chunk(L, ci, cj) {
    const sp = L.spacing, n = Math.round(CHUNK / sp), level = Math.round(sp * 100);
    const x0 = ci * CHUNK, z0 = cj * CHUNK;
    const per = {};
    let ymin = Infinity, ymax = -Infinity;
    const segs = laneBuckets.get(`${ci},${cj}`) || [];
    const zones = clear.filter((c) => c.x + c.r + NEAR_PIECE > x0 && c.x - c.r - NEAR_PIECE < x0 + CHUNK &&
      c.z + c.r + NEAR_PIECE > z0 && c.z - c.r - NEAR_PIECE < z0 + CHUNK);
    for (let a = 0; a < n; a++) for (let b = 0; b < n; b++) {
      const gx = Math.round((x0 + (a + 0.5) * sp) / sp), gz = Math.round((z0 + (b + 0.5) * sp) / sp);
      const x = gx * sp + (hash2(gx, gz, 1 + level) - 0.5) * sp * 0.9;
      const z = gz * sp + (hash2(gx, gz, 5 + level) - 0.5) * sp * 0.9;
      const hab = habitat(x, z);
      if (!hab || hash2(gx, gz, 9 + level) > hab[1]) continue;
      let edge = Infinity;                       // km to the nearest clearing's edge
      for (const c of zones) edge = Math.min(edge, clearEdge(c, x, z));
      if (edge < 0) continue;
      const lane = segs.length ? laneDist(segs, x, z) : Infinity;
      if (lane < VERGE) continue;
      // No trees on crags: test the slope of the (exaggerated) relief.
      const e = 0.6, gxs = atlas.heightAt(x + e, z) - atlas.heightAt(x - e, z), gzs = atlas.heightAt(x, z + e) - atlas.heightAt(x, z - e);
      if (Math.hypot(gxs, gzs) / (2 * e) > 0.85) continue;
      const id = pick(SETS[hab[0]], hash2(gx, gz, 17));
      if (!models[id]) continue;
      const y = atlas.heightAt(x, z);
      ymin = Math.min(ymin, y); ymax = Math.max(ymax, y);
      // Close by, the trees step down toward a town's or landmark's clearing, to the scale of
      // the piece's own trees, so the wood doesn't tower over the miniature.
      const nearPiece = L.k < 0.5 ? (0.3 + 0.7 * THREE.MathUtils.smoothstep(edge, 0, NEAR_PIECE)) * (0.35 + 0.65 * THREE.MathUtils.smoothstep(lane, VERGE, VERGE + VERGE_FADE)) : 1;   // (stepping down: close levels only)
      const sc = SCALE * (0.8 + hash2(gx, gz, 23) * 0.45) * L.k * nearPiece;
      p.set(x, y - 0.05, z);
      q.setFromAxisAngle(up, hash2(gx, gz, 29) * 6.283);
      s.setScalar(sc);
      m4.compose(p, q, s);
      (per[id] ||= []).push(...m4.elements, ...tint(gx, gz), x, y - 0.05, z, L.k * nearPiece, hash2(gx, gz, 61));
    }
    const out = {};
    for (const id in per) out[id] = new Float32Array(per[id]);
    return { per: out, box: new THREE.Box3(new THREE.Vector3(x0, ymin - 1, z0), new THREE.Vector3(x0 + CHUNK, ymax + 6, z0 + CHUNK)) };
  }

  // ---- From afar: the woods as a board-game forest. The pipeline's tree points (one every
  // ~3.5 km across the whole map) are thinned and scaled up as the view widens, so a wood
  // still reads as trees when the whole of Rhovanion is in view (the near levels only reach
  // ~260 km from the eye). Sorted by a random rank: thinning keeps a prefix of the list.
  const GIANT_FROM = 200;                                         // view distance, km (beyond it the near levels leave the far view bare)
  // From afar the trees are drawn with a light board-game piece (~100 triangles instead of
  // ~10,000): layered cones for conifers, a lumpy crown on a short trunk for broadleaves.
  const FAR_CAP = 40000;
  // km from the eye: beyond this a tree is under ~10 px tall (on the Light tier ~20 px: a phone's GPU draws the near
  // woods' detailed trees, ~1,000 triangles each, with the least to spare)
  const LIGHT_FROM = quality.tier === "low" ? 120 : 220;
  const camPos = new THREE.Vector3();
  const tmp = new THREE.Matrix4();
  /** Draw one tree (instance matrix of the detailed model) with the light piece instead. */
  function pushLight(id, el, r, g, b) {
    const fk = far[farKind(id)];
    if (fk.n >= FAR_CAP) return;
    tmp.fromArray(el);
    tmp.scale(s.set(TREE_M, TREE_M, TREE_M));
    fk.im.setMatrixAt(fk.n, tmp);
    fk.im.instanceColor.setXYZ(fk.n, r, g, b);
    fk.n++;
  }
  const far = {};
  for (const kind in kit.far) {
    const im = new THREE.InstancedMesh(kit.far[kind], farMat, FAR_CAP);
    im.count = 0;
    im.visible = false;
    im.frustumCulled = false;
    im.receiveShadow = true;
    im.instanceMatrix;
    im.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(FAR_CAP * 3), 3);
    group.add(im);
    far[kind] = { im, n: 0, prevN: 0 };
  }
  const farKind = familyOf;
  const TREE_M = 1;                      // the light pieces are in metres, like the near ones

  const giant = [];
  const T = atlas.trees || new Float32Array(0);
  for (let i = 0; i + 3 < T.length; i += 4) {
    const x = T[i], z = T[i + 1];
    const hab = habitat(x, z);
    if (!hab || hab[0] === "open") continue;
    const gx = Math.round(x * 10), gz = Math.round(z * 10);
    const e = 0.8, gxs = atlas.heightAt(x + e, z) - atlas.heightAt(x - e, z), gzs = atlas.heightAt(x, z + e) - atlas.heightAt(x, z - e);
    if (Math.hypot(gxs, gzs) / (2 * e) > 0.85) continue;
    const id = pick(SETS[hab[0]], hash2(gx, gz, 17));
    if (!models[id]) continue;
    // Mallorns are the greatest of trees: larger, and kept more densely as the view thins the woods.
    const great = hab[0] === "mallorn";
    giant.push({ x, y: atlas.heightAt(x, z), z, id, rot: hash2(gx, gz, 29) * 6.283, sc: (0.8 + hash2(gx, gz, 23) * 0.45) * (great ? 0.85 : 1),
      col: tint(gx, gz), r: hash2(gx, gz, 41) * (great ? 0.15 : 1) });
  }
  giant.sort((a, b) => a.r - b.r);

  // Copses and lone trees across open country (from afar the plains get small woods that break
  // up the green), gathered in loose clusters; none on dry, barren or wet land.
  const SCATTER = 5;                                                // km grid
  const scatter = [];
  const OPEN = new Set(["grassland", "farmland", "heath", "mediterranean", "woodland", "tundra"]);
  // The kinds follow the climate: conifers and birch toward the cold north (and alone on the tundra's edge, sparse),
  // broadleaves in the middle lands, pines and dark round oaks (for the holm-oaks) in the warm south.
  const kindAt = (z, b, u) => {
    const lat = latitudeAt(z);
    if (b === "tundra") return u < 0.8 ? "conifer" : "birch";
    if (lat < PALM_LAT && b !== "tundra") return u < 0.55 ? "palm" : "broad";
    const cold = THREE.MathUtils.smoothstep(lat, 51.5, 55.5), warm = 1 - THREE.MathUtils.smoothstep(lat, 38, 42);
    const conifer = 0.22 + 0.45 * cold + 0.18 * warm, birch = 0.14 + 0.16 * cold - 0.12 * warm;
    return u < conifer ? "conifer" : u < conifer + birch ? "birch" : "broad";
  };
  for (let x = -atlas.sizeX / 2 + SCATTER / 2; x < atlas.sizeX / 2; x += SCATTER) {
    for (let z = -atlas.sizeZ / 2 + SCATTER / 2; z < atlas.sizeZ / 2; z += SCATTER) {
      const gx = Math.round(x / SCATTER), gz = Math.round(z / SCATTER);
      const px = x + (hash2(gx, gz, 51) - 0.5) * SCATTER * 0.9, pz = z + (hash2(gx, gz, 52) - 0.5) * SCATTER * 0.9;
      const bName = names[atlas.biomeAt(px, pz)];
      if (!OPEN.has(bName) || atlas.realmAt(px, pz) > 0.3) continue;
      if (atlas.realmNearAt(px, pz) > 0.35 && atlas.heightAt(px, pz) / atlas.EX > 0.7) continue;
      const clump = 0.5 + 0.5 * Math.sin(px * 0.021 + Math.sin(pz * 0.017) * 2.1) * Math.sin(pz * 0.019 + Math.cos(px * 0.013) * 1.7);
      if (hash2(gx, gz, 53) > (0.008 + 0.34 * clump ** 5) * (bName === "tundra" ? 0.35 : 1)) continue;   // groves here and there
      const v = 0.8 + hash2(gx, gz, 54) * 0.35;
      scatter.push({ x: px, y: atlas.heightAt(px, pz), z: pz, rot: hash2(gx, gz, 55) * 6.283, sc: 0.55 + hash2(gx, gz, 56) * 0.35,
        kind: kindAt(pz, bName, hash2(gx, gz, 58)), col: [v, v * 1.02, v * 0.9], r: hash2(gx, gz, 57) });
    }
  }
  scatter.sort((a, b) => a.r - b.r);
  /** Upload only the first n instances of an attribute (and nothing when it stays empty).
   * (The buffers are not marked DynamicDrawUsage: three.js's WebGPU renderer uploads such a buffer whole at every draw
   * of every pass, shadows included, ~2 s of every 3 with the near woods' 26,000-tree buffers. A version bump with an
   * update range uploads just the trees placed, once, when they change.) */
  function push(attr, n, prevN) {
    if (n === 0 && prevN === 0) return;
    attr.clearUpdateRanges();
    attr.addUpdateRange(0, Math.max(n, 1) * attr.itemSize);
    attr.needsUpdate = true;
  }
  function uploadFar() {
    for (const kind in far) {
      const fk = far[kind];
      push(fk.im.instanceMatrix, fk.n, fk.prevN);
      push(fk.im.instanceColor, fk.n, fk.prevN);
      fk.im.count = fk.n;
      fk.im.visible = fk.n > 0;
      fk.prevN = fk.n;
    }
  }

  // ---- The far forest, entirely on the GPU. Every tree point is uploaded once, in tiles
  // (frustum-culled as wholes), each tile sorted by its thinning rank so the trees kept at a
  // given zoom are a prefix: per frame only two uniforms and the tiles' instance counts change.
  // Trees about to be thinned out shrink away smoothly in the shader (no popping), and those
  // near a town shrink before a grown tree could stand on it.
  const FU = { k: uniform(1), keep: uniform(1) };
  const giantMat = new THREE.MeshPhysicalNodeMaterial({ roughness: 0.9, flatShading: true, specularIntensity: 0.2 });
  {
    const ip = attribute("iPos", "vec3"), pr = attribute("iPrm", "vec4"), ic = attribute("iCol", "vec3");
    const fade = float(1).sub(smoothstep(FU.keep.mul(0.7), FU.keep, pr.z)).mul(smoothstep(FU.k, FU.k.mul(1.4), pr.w));
    const sc = pr.y.mul(FU.k).mul(SCALE * TREE_M).mul(fade).mul(seeFactor(ip));
    const c = cos(pr.x), sn = sin(pr.x), g = positionGeometry.mul(sc);
    giantMat.positionNode = vec3(g.x.mul(c).add(g.z.mul(sn)), g.y, g.z.mul(c).sub(g.x.mul(sn))).add(ip);
    const gc = attribute("color", "vec3").mul(ic);
    giantMat.colorNode = gc.mul(seasonLook(gc, normalGeometry.y, { leaf: true, seed: hash(instanceIndex.add(311)) }));
    if (shine.on) giantMat.emissiveNode = shineOn(gc, ip, null, { dapple: false, sheen: 0.15 }).add(starLift(gc)).toVarying();
  }
  const ZC = 60, zones = new Map();
  for (const c of clear) {
    const key = `${Math.floor(c.x / ZC)},${Math.floor(c.z / ZC)}`;
    if (!zones.has(key)) zones.set(key, []);
    zones.get(key).push(c);
  }
  /** Distance from (x, z) to the edge of the nearest clearing (capped at 60 km). */
  function margin(x, z) {
    let m = 60;
    const i0 = Math.floor(x / ZC), j0 = Math.floor(z / ZC);
    for (let i = i0 - 1; i <= i0 + 1; i++) for (let j = j0 - 1; j <= j0 + 1; j++) {
      for (const c of zones.get(`${i},${j}`) || []) m = Math.min(m, clearEdge(c, x, z));
    }
    return m;
  }
  // km: few, large tiles (each is a draw call; vertices are cheaper than draws). On the Light tier (phones, whose
  // page thread is the bottleneck) larger still: ~60 draws from afar became ~20.
  const TILE = quality.tier === "low" ? 1400 : 700;
  const giantGroup = new THREE.Group();
  group.add(giantGroup);
  const farGeo = kit.far;
  const buckets = new Map();
  const add = (it, kind, rr) => {
    const key = `${kind}|${Math.floor(it.x / TILE)},${Math.floor(it.z / TILE)}`;
    if (!buckets.has(key)) buckets.set(key, []);
    buckets.get(key).push({ it, rr });
  };
  for (const g of giant) add(g, farKind(g.id), g.r / (3.5 * 3.5));          // kept while r < (3.5 km / spacing)^2
  for (const g of scatter) add(g, g.kind, g.r / (SCATTER * SCATTER));
  const tiles = [];
  for (const [key, list] of buckets) {
    list.sort((a, b) => a.rr - b.rr);
    const kind = key.split("|")[0], n = list.length;
    const geo = new THREE.InstancedBufferGeometry();
    for (const name of ["position", "color", "normal"]) geo.setAttribute(name, farGeo[kind].attributes[name]);
    const pos = new Float32Array(n * 3), prm = new Float32Array(n * 4), col = new Float32Array(n * 3), rr = new Float32Array(n);
    const lo = new THREE.Vector3(1e9, 1e9, 1e9), hi = new THREE.Vector3(-1e9, -1e9, -1e9);
    list.forEach(({ it, rr: r }, i) => {
      pos.set([it.x, it.y - 0.05, it.z], i * 3);
      prm.set([it.rot, it.sc, r, margin(it.x, it.z)], i * 4);
      col.set(it.col, i * 3);
      rr[i] = r;
      lo.min(p.set(it.x, it.y, it.z)); hi.max(p);
    });
    geo.setAttribute("iPos", new THREE.InstancedBufferAttribute(pos, 3));
    geo.setAttribute("iPrm", new THREE.InstancedBufferAttribute(prm, 4));
    geo.setAttribute("iCol", new THREE.InstancedBufferAttribute(col, 3));
    geo.instanceCount = 0;
    const centre = lo.clone().add(hi).multiplyScalar(0.5);
    geo.boundingSphere = new THREE.Sphere(centre, lo.distanceTo(hi) / 2 + 150);       // + the tallest tree from afar
    geo.boundingBox = new THREE.Box3(lo.clone().subScalar(150), hi.clone().addScalar(150));
    const mesh = new THREE.Mesh(geo, giantMat);
    mesh.receiveShadow = true;
    giantGroup.add(mesh);
    tiles.push({ geo, rr, mesh });
  }
  function updateGiant(viewDist) {
    // km between trees on screen: from afar a wood is a crowd of small trees (a few giant crowns read as lollipops)
    // (the Light tier: a third wider apart, each tree larger: about half the trees for the same wood)
    const S = Math.max(2.1, viewDist / 110) * (quality.tier === "low" ? 1.3 : 1);
    FU.k.value = S / 1.15;
    FU.keep.value = 1 / (S * S);
    for (const t of tiles) {
      let lo = 0, hi = t.rr.length;                               // trees kept: rank < keep (a prefix)
      while (lo < hi) { const mid = (lo + hi) >> 1; if (t.rr[mid] < FU.keep.value) lo = mid + 1; else hi = mid; }
      t.geo.instanceCount = lo;
      t.mesh.visible = lo > 0;
    }
  }

  const frustum = new THREE.Frustum(), pv = new THREE.Matrix4();
  const last = new THREE.Vector3(1e9, 0, 0), lastDir = new THREE.Vector3(), dir = new THREE.Vector3();
  let close = false, isGiant = false;
  function update(camera, visible, viewDist = 1e9) {
    group.visible = visible;
    if (!visible) return;
    const wantClose = close ? viewDist < 75 : viewDist < 55;       // hysteresis
    if (wantClose !== close) { close = wantClose; last.set(1e9, 0, 0); }
    NU.wide.value = THREE.MathUtils.smoothstep(viewDist, 38, 55);
    const wantGiant = isGiant ? viewDist > GIANT_FROM - 20 : viewDist > GIANT_FROM;
    if (wantGiant !== isGiant) {
      isGiant = wantGiant;
      last.set(1e9, 0, 0);
      if (isGiant) {                                                  // the near trees give way
        for (const k in models) models[k].n = 0;
        for (const k in far) far[k].n = 0;
        upload(); uploadFar();
      }
    }
    giantGroup.visible = isGiant;
    if (isGiant) { updateGiant(viewDist); return; }
    const LEVELS = close ? CLOSE_LEVELS : FAR_LEVELS;
    camera.getWorldDirection(dir);
    const moveTol = close ? 0.8 : isGiant ? viewDist * 0.004 : 2;
    if (camera.position.distanceTo(last) < moveTol && dir.dot(lastDir) > 0.9995) return;
    last.copy(camera.position); lastDir.copy(dir);
    pv.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse);
    frustum.setFromProjectionMatrix(pv);
    camPos.copy(camera.position);
    for (const k in models) models[k].n = 0;
    for (const k in far) far[k].n = 0;
    const cx = camera.position.x, cz = camera.position.z, cy = camera.position.y;
    const R = LEVELS[LEVELS.length - 1].range;
    const list = [];
    for (let i = Math.floor((cx - R) / CHUNK); i <= Math.floor((cx + R) / CHUNK); i++) {
      for (let j = Math.floor((cz - R) / CHUNK); j <= Math.floor((cz + R) / CHUNK); j++) {
        const d = Math.hypot(i * CHUNK + CHUNK / 2 - cx, j * CHUNK + CHUNK / 2 - cz, cy);
        const L = LEVELS.find((l) => d < l.range);
        if (L) list.push([d, L, i, j]);
      }
    }
    list.sort((a, b) => a[0] - b[0]);
    let built = 0;
    for (const [, L, i, j] of list) {
      const key = `${L.spacing}|${i}|${j}`;
      let ch = cache.get(key);
      if (!ch) { if (built++ > 24) continue; ch = chunk(L, i, j); cache.set(key, ch); }
      if (!frustum.intersectsBox(ch.box)) continue;
      const light = ch.box.distanceToPoint(camPos) > LIGHT_FROM;
      for (const id in ch.per) {
        const mdl = models[id], src = ch.per[id], cnt = src.length / STRIDE;
        if (light) {
          for (let k = 0; k < cnt; k++) { const o = k * STRIDE; pushLight(id, src.subarray(o, o + 16), src[o + 16], src[o + 17], src[o + 18]); }
          continue;
        }
        for (let k = 0; k < cnt && mdl.n < CAPACITY; k++) {
          const o = k * STRIDE;
          mdl.buf.set(src.subarray(o, o + 16), mdl.n * 16);
          mdl.col.set(src.subarray(o + 16, o + 19), mdl.n * 3);
          mdl.baseA.array.set(src.subarray(o + 19, o + 23), mdl.n * 4);
          mdl.rankA.array[mdl.n] = src[o + 23];
          mdl.n++;
        }
      }
    }
    if (built > 24) last.set(1e9, 0, 0);
    if (cache.size > 5000) for (const [k] of cache) { cache.delete(k); if (cache.size < 3000) break; }
    upload();
    uploadFar();
  }
  function upload() {
    for (const id in models) {
      const mdl = models[id];
      push(mdl.matA, mdl.n, mdl.prevN);
      push(mdl.colA, mdl.n, mdl.prevN);
      push(mdl.baseA, mdl.n, mdl.prevN);
      push(mdl.rankA, mdl.n, mdl.prevN);
      for (const im of mdl.parts) { im.count = mdl.n; im.visible = mdl.n > 0; }
      mdl.prevN = mdl.n;
    }
  }
  // The top of the near wood at (x, z), in km above the ground: its tallest kind of tree at the largest size it is drawn
  // close by, stepped down beside a road or river as the trees there are (0 in open country, where trees stand alone).
  // (a view going low along the way keeps above it, not in the crowns)
  const setTop = {};
  for (const [set, ids] of Object.entries(SETS)) {
    setTop[set] = Math.max(0, ...Object.keys(ids).filter((id) => kit.near[id]).map((id) => {
      const g = kit.near[id];
      if (!g.boundingBox) g.computeBoundingBox();
      return g.boundingBox.max.y;
    }));
  }
  function canopy(x, z) {
    const hab = habitat(x, z);
    if (!hab || hab[1] < 0.3) return 0;
    const segs = laneBuckets.get(`${Math.floor(x / CHUNK)},${Math.floor(z / CHUNK)}`) || [];
    const lane = segs.length ? laneDist(segs, x, z) : Infinity;
    return setTop[hab[0]] * SCALE * 1.25 * CLOSE_K * (0.35 + 0.65 * THREE.MathUtils.smoothstep(lane, VERGE, VERGE + VERGE_FADE));
  }
  canopyOf = canopy;
  return { group, update, canopy, count: () => Object.values(models).reduce((a, m) => a + m.n, 0) + Object.values(far).reduce((a, f) => a + f.n, 0) +
    (giantGroup.visible ? tiles.reduce((a, t) => a + t.geo.instanceCount, 0) : 0) };
}
