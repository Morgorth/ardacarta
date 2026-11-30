// Vegetation and rocks, scattered at render time from the region's data layers.
//
// The world is cut into chunks. Each visible chunk is generated deterministically
// (same place -> same trees) at a level of detail chosen by its distance to the
// camera: dense near, sparse far. Species follow habitat rules driven by the
// biome, forest-density, wetness and slope layers built by the pipeline.
import * as THREE from "three/webgpu";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { positionLocal, positionGeometry, time, instanceIndex, sin, vec3, hash, float } from "three/tsl";

const CHUNK = 240;
const LEVELS = [
  { range: 750, spacing: 7.5, rocks: true, small: true },
  { range: 2000, spacing: 15, rocks: true, small: true },
  { range: 4500, spacing: 30, rocks: false, small: false },
];
const CAPACITY = 45000;      // per model

// Habitat -> species weights.
const SETS = {
  mirkwood: { "spruce-a": 3, "spruce-b": 3, fir: 2, "oak-a": 1.4, "oak-b": 1, "beech-a": 1, "beech-b": 0.8, hazel: 0.4 },
  broadleaf: { "oak-a": 2.5, "oak-b": 2, "beech-a": 2.2, "beech-b": 2, "birch-a": 1.2, "birch-b": 1, hazel: 1, alder: 0.4 },
  conifer: { "spruce-a": 3, "spruce-b": 2, fir: 2, "pine-a": 2, "pine-b": 1.5, juniper: 0.4 },
  woodland: { "birch-a": 2.5, "birch-b": 2, "oak-a": 1.5, "oak-b": 1, hazel: 2, juniper: 1, "pine-a": 0.6 },
  riverside: { willow: 3, alder: 3, "birch-a": 1, "birch-b": 0.8, hazel: 1 },
  open: { "oak-a": 1.5, "oak-b": 1, "birch-a": 0.8, hazel: 2.5, juniper: 2 },
  heights: { "pine-a": 2, "pine-b": 2, juniper: 3, "spruce-b": 0.6 },
  desolation: { "burnt-stump": 3, "dead-snag": 1.5 },
  barren: { "dead-snag": 1, "burnt-stump": 1, juniper: 1.2 },
};
const ROCKS = { "boulder-a": 2, "boulder-b": 2, "boulder-c": 3, "rock-slab": 1, scree: 1.5 };
const SMALL = new Set(["hazel", "juniper", "burnt-stump", "boulder-c", "scree"]);

function hash2(x, z, salt) {
  let h = (x * 374761393 + z * 668265263 + salt * 1442695041) | 0;
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
}
/** Smooth value noise in [0, 1] with ~260 m features (copses, glades). */
function clump(x, z) {
  const s = 260, fx = x / s, fz = z / s, ix = Math.floor(fx), iz = Math.floor(fz);
  const tx = fx - ix, tz = fz - iz, u = tx * tx * (3 - 2 * tx), v = tz * tz * (3 - 2 * tz);
  const a = hash2(ix, iz, 97), b = hash2(ix + 1, iz, 97), c = hash2(ix, iz + 1, 97), d = hash2(ix + 1, iz + 1, 97);
  return (a * (1 - u) + b * u) * (1 - v) + (c * (1 - u) + d * u) * v;
}
function pick(set, u) {
  let total = 0;
  for (const k in set) total += set[k];
  let acc = 0;
  for (const k in set) { acc += set[k] / total; if (u <= acc) return k; }
  return Object.keys(set)[0];
}

export async function buildVegetation(region) {
  const catalog = await fetch(new URL("./assets/models/veg/catalog.json", import.meta.url)).then((r) => r.json());
  const loader = new GLTFLoader();
  const models = {};      // id -> { parts: InstancedMesh[], count }
  const group = new THREE.Group();
  await Promise.all(catalog.map(async (e) => {
    const gltf = await loader.loadAsync(new URL(`./assets/models/veg/${e.file}`, import.meta.url).href);
    const parts = [];
    gltf.scene.traverse((o) => {
      if (!o.isMesh) return;
      const im = new THREE.InstancedMesh(o.geometry, swayMaterial(o.material, e.kind !== "rock"), CAPACITY);
      im.count = 0;
      im.frustumCulled = false;
      im.castShadow = true;
      im.receiveShadow = true;
      im.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
      parts.push(im);
      group.add(im);
    });
    models[e.id] = { parts, entry: e, buf: new Float32Array(CAPACITY * 16), col: new Float32Array(CAPACITY * 3), n: 0 };
  }));

  const biomeNames = region.meta.biomes;
  const cache = new Map();      // "level|i|j" -> chunk
  const m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), s = new THREE.Vector3(), p = new THREE.Vector3();
  const up = new THREE.Vector3(0, 1, 0);

  function habitatAt(x, z, h, slope) {
    const v = region.vegAt(x, z);
    if (v.biome === 255) return null;                  // inside a town
    const name = biomeNames[v.biome];
    if (name === "ocean" || name === "lake") return null;
    if (name === "blasted") return { set: SETS.desolation, density: 0.05 };
    if (name === "barren") return { set: SETS.barren, density: 0.025 };
    if (slope > 0.32 || h > 1650) return null;
    if (h > 1150) return { set: SETS.heights, density: 0.08 * (1 - slope * 2) };
    if (v.forest > 0.25) {
      const set = name === "ancient-forest" ? SETS.mirkwood
        : name === "conifer-forest" || name === "taiga" ? SETS.conifer
          : name === "woodland" ? SETS.woodland : SETS.broadleaf;
      return { set, density: Math.min(1, v.forest * 1.1) * (1 - slope * 1.5) };
    }
    if (v.wet > 0.4) return { set: SETS.riverside, density: 0.3 * v.wet };
    // Open land stays open: trees gather in copses and hedgerows.
    const c = clump(x, z);
    return { set: SETS.open, density: 0.0015 + 0.09 * Math.max(0, c - 0.66) / 0.34 };
  }

  function buildChunk(level, ci, cj) {
    const L = LEVELS[level], sp = L.spacing;
    const x0 = ci * CHUNK - region.sizeX / 2, z0 = cj * CHUNK - region.sizeZ / 2;
    const per = {};
    const n = Math.round(CHUNK / sp);
    let ymin = Infinity, ymax = -Infinity;
    for (let a = 0; a < n; a++) {
      for (let b = 0; b < n; b++) {
        const gx = Math.round((x0 + (a + 0.5) * sp) / sp), gz = Math.round((z0 + (b + 0.5) * sp) / sp);
        const x = gx * sp + (hash2(gx, gz, 1 + level) - 0.5) * sp * 0.9;
        const z = gz * sp + (hash2(gx, gz, 7 + level) - 0.5) * sp * 0.9;
        if (Math.abs(x) > region.sizeX / 2 - 20 || Math.abs(z) > region.sizeZ / 2 - 20) continue;
        const h = region.heightAt(x, z), slope = region.slopeAt(x, z);
        ymin = Math.min(ymin, h); ymax = Math.max(ymax, h);
        // Coarser levels stand for more trees each: boost their acceptance a little.
        const hab = habitatAt(x, z, h, slope);
        let id = null;
        if (hab && hash2(gx, gz, 13 + level) < hab.density * (level === 0 ? 1 : 1.15)) {
          id = pick(hab.set, hash2(gx, gz, 29));
          if (!L.small && SMALL.has(id)) id = null;
        }
        if (!id && L.rocks) {
          const rockP = Math.max(0, (slope - 0.1) * 0.35) + (h > 1200 ? 0.02 : 0);
          if (hash2(gx, gz, 41 + level) < rockP) id = pick(ROCKS, hash2(gx, gz, 53));
        }
        if (!id || !models[id]) continue;
        const rock = models[id].entry.kind === "rock";
        const sc = rock ? 0.6 + hash2(gx, gz, 61) * 1.4 : 0.75 + hash2(gx, gz, 67) * 0.5;
        p.set(x, h - (rock ? 0.25 * sc : 0.15), z);
        q.setFromAxisAngle(up, hash2(gx, gz, 71) * Math.PI * 2);
        if (rock) q.multiply(new THREE.Quaternion().setFromEuler(new THREE.Euler((hash2(gx, gz, 73) - 0.5) * 0.4, 0, (hash2(gx, gz, 79) - 0.5) * 0.4)));
        s.set(sc, sc * (0.9 + hash2(gx, gz, 83) * 0.25), sc);
        m4.compose(p, q, s);
        (per[id] ||= []).push(...m4.elements, 0.82 + hash2(gx, gz, 89) * 0.3);
      }
    }
    const out = {};
    for (const id in per) out[id] = new Float32Array(per[id]);
    const box = new THREE.Box3(new THREE.Vector3(x0, ymin - 5, z0), new THREE.Vector3(x0 + CHUNK, ymax + 30, z0 + CHUNK));
    return { level, per: out, box };
  }

  const frustum = new THREE.Frustum(), pv = new THREE.Matrix4();
  let lastPos = new THREE.Vector3(1e9, 0, 0), lastDir = new THREE.Vector3();
  const camDir = new THREE.Vector3();

  function update(camera, force = false) {
    camera.getWorldDirection(camDir);
    if (!force && camera.position.distanceTo(lastPos) < 20 && camDir.dot(lastDir) > 0.9985) return;
    lastPos.copy(camera.position); lastDir.copy(camDir);
    pv.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse);
    frustum.setFromProjectionMatrix(pv);
    for (const k in models) models[k].n = 0;
    const maxR = LEVELS[LEVELS.length - 1].range;
    const cx = camera.position.x, cz = camera.position.z;
    const ground = region.heightAt(cx, cz), alt = Math.max(0, camera.position.y - ground);
    const i0 = Math.floor((cx - maxR + region.sizeX / 2) / CHUNK), i1 = Math.floor((cx + maxR + region.sizeX / 2) / CHUNK);
    const j0 = Math.floor((cz - maxR + region.sizeZ / 2) / CHUNK), j1 = Math.floor((cz + maxR + region.sizeZ / 2) / CHUNK);
    const list = [];
    for (let i = i0; i <= i1; i++) {
      for (let j = j0; j <= j1; j++) {
        const mx = i * CHUNK - region.sizeX / 2 + CHUNK / 2, mz = j * CHUNK - region.sizeZ / 2 + CHUNK / 2;
        const d = Math.hypot(mx - cx, mz - cz, alt);
        const level = LEVELS.findIndex((L) => d < L.range);
        if (level < 0) continue;
        list.push([d, level, i, j]);
      }
    }
    list.sort((a, b) => a[0] - b[0]);
    let built = 0;
    for (const [, level, i, j] of list) {
      const key = `${level}|${i}|${j}`;
      let ch = cache.get(key);
      if (!ch) {
        if (built > 40 && !force) continue;     // spread generation over frames
        ch = buildChunk(level, i, j);
        cache.set(key, ch);
        built++;
      }
      if (!frustum.intersectsBox(ch.box)) continue;
      for (const id in ch.per) {
        const mdl = models[id], src = ch.per[id];
        const cnt = src.length / 17;
        for (let k = 0; k < cnt && mdl.n < CAPACITY; k++) {
          mdl.buf.set(src.subarray(k * 17, k * 17 + 16), mdl.n * 16);
          const t = src[k * 17 + 16];
          mdl.col[mdl.n * 3] = t; mdl.col[mdl.n * 3 + 1] = t; mdl.col[mdl.n * 3 + 2] = t;
          mdl.n++;
        }
      }
    }
    if (cache.size > 6000) {        // forget far chunks
      for (const [k] of cache) { cache.delete(k); if (cache.size < 4000) break; }
    }
    for (const id in models) {
      const mdl = models[id];
      for (const im of mdl.parts) {
        im.instanceMatrix.array.set(mdl.buf.subarray(0, mdl.n * 16));
        im.instanceMatrix.needsUpdate = true;
        if (!im.instanceColor) im.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(CAPACITY * 3), 3);
        im.instanceColor.array.set(mdl.col.subarray(0, mdl.n * 3));
        im.instanceColor.needsUpdate = true;
        im.count = mdl.n;
      }
    }
    if (built > 40) lastPos.set(1e9, 0, 0);   // more chunks to build: keep updating next frame
  }
  return { group, update, stats: () => Object.fromEntries(Object.entries(models).map(([k, m]) => [k, m.n])) };
}

/** glTF material -> node material with gentle wind sway (trees) or none (rocks). */
function swayMaterial(src, sway) {
  const m = new THREE.MeshStandardNodeMaterial();
  for (const k of ["name", "map", "normalMap", "roughnessMap", "metalnessMap", "alphaMap", "vertexColors",
    "alphaTest", "side", "transparent", "roughness", "metalness"]) {
    if (src[k] !== undefined && src[k] !== null) m[k] = src[k];
  }
  m.color.copy(src.color);
  if (src.alphaTest > 0) m.alphaToCoverage = true;
  if (sway) {
    const ph = hash(instanceIndex).mul(6.283);
    // Instancing runs before positionNode, so use the raw geometry's height above the base.
    const h = positionGeometry.y.max(0);
    const bend = sin(time.mul(1.15).add(ph)).mul(h.pow(1.5)).mul(0.0032)
      .add(sin(time.mul(3.1).add(ph.mul(2.0))).mul(h).mul(0.002));
    m.positionNode = positionLocal.add(vec3(bend, float(0), bend.mul(0.6)));
  }
  return m;
}
