// Campaign-map forests: the Blender tree kit at map scale (trees ~180x life size,
// as on strategy-game maps), scattered in chunks around the camera from the
// land-type map. Far away, the canopy texture on the ground stands in for them.
import * as THREE from "three/webgpu";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";

const SCALE = 0.18;                 // scene units (km) per metre of tree
const CHUNK = 24;                   // km
const FAR_LEVELS = [{ range: 110, spacing: 1.05, k: 1 }, { range: 260, spacing: 2.1, k: 1.35 }];
// Zoomed in on a town, trees at 180x life size would tower over the 18x models: near the
// camera they shrink to 40% and stand 2.5x closer, so woods keep the same cover.
const CLOSE_LEVELS = [{ range: 45, spacing: 0.42, k: 0.4 }, ...FAR_LEVELS];
const CAPACITY = 26000;

const SETS = {
  mirkwood: { "spruce-a": 3, "spruce-b": 3, fir: 2, "oak-a": 1.2, "beech-b": 0.6 },
  mallorn: { "beech-a": 3, "beech-b": 2 },
  conifer: { "spruce-a": 3, "spruce-b": 2, fir: 2, "pine-a": 2, "pine-b": 1.5 },
  broadleaf: { "oak-a": 2.5, "oak-b": 2, "beech-a": 2, "beech-b": 1.8, "birch-a": 1.2, "birch-b": 1 },
  woodland: { "birch-a": 2.5, "birch-b": 2, "oak-a": 1.5, "pine-a": 1 },
  open: { "oak-a": 2, "oak-b": 1, "birch-a": 1 },
};
const TINT = { mirkwood: [0.62, 0.74, 0.66], mallorn: [3.3, 1.25, 0.25] };   // mallorns: gold (the green leaves shifted well past yellow; FR II-6)

function hash2(x, z, salt) {
  let h = (x * 374761393 + z * 668265263 + salt * 1442695041) | 0;
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
}
function pick(set, u) {
  let total = 0; for (const k in set) total += set[k];
  let acc = 0; for (const k in set) { acc += set[k] / total; if (u <= acc) return k; }
  return Object.keys(set)[0];
}

/** `clear`: [{x, z, r}] (km) kept free of trees, e.g. the ground under town and hero models. */
export async function buildForest(atlas, clear = []) {
  const catalog = await fetch(new URL("../assets/models/veg/catalog.json", import.meta.url)).then((r) => r.json());
  const want = new Set(Object.values(SETS).flatMap((s) => Object.keys(s)));
  const loader = new GLTFLoader();
  const models = {};
  const group = new THREE.Group();
  await Promise.all(catalog.filter((e) => want.has(e.id)).map(async (e) => {
    const gltf = await loader.loadAsync(new URL(`../assets/models/veg/${e.file}`, import.meta.url).href);
    const parts = [];
    gltf.scene.traverse((o) => {
      if (!o.isMesh) return;
      const mat = o.material.clone();
      if (mat.alphaTest > 0) mat.alphaToCoverage = true;
      const im = new THREE.InstancedMesh(o.geometry, mat, CAPACITY);
      im.count = 0;
      im.frustumCulled = false;
      im.castShadow = false;           // map-scale trees: receive the terrain's shadows, don't cast
      im.receiveShadow = true;
      im.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(CAPACITY * 3), 3);
      parts.push(im);
      group.add(im);
    });
    models[e.id] = { parts, buf: new Float32Array(CAPACITY * 16), col: new Float32Array(CAPACITY * 3), n: 0 };
  }));

  const names = atlas.biomeNames;
  const lorien = atlas.meta.places.find((p) => p.id === "place/lothlorien");
  const habitat = (x, z) => {
    const b = names[atlas.biomeAt(x, z)];
    const wood = b === "ancient-forest" || b === "broadleaf-forest" || b === "woodland" || b === "conifer-forest";
    if (wood && lorien && Math.hypot(x - lorien.x, z - lorien.z) < 55) return ["mallorn", 0.97];   // the Golden Wood
    if (b === "ancient-forest") return ["mirkwood", 0.95];
    if (b === "conifer-forest" || b === "taiga") return ["conifer", 0.9];
    if (b === "broadleaf-forest") return ["broadleaf", 0.9];
    if (b === "woodland") return ["woodland", 0.5];
    if (b === "grassland" || b === "farmland" || b === "heath") return ["open", 0.012];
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
    const zones = clear.filter((c) => c.x + c.r > x0 && c.x - c.r < x0 + CHUNK && c.z + c.r > z0 && c.z - c.r < z0 + CHUNK);
    for (let a = 0; a < n; a++) for (let b = 0; b < n; b++) {
      const gx = Math.round((x0 + (a + 0.5) * sp) / sp), gz = Math.round((z0 + (b + 0.5) * sp) / sp);
      const x = gx * sp + (hash2(gx, gz, 1 + level) - 0.5) * sp * 0.9;
      const z = gz * sp + (hash2(gx, gz, 5 + level) - 0.5) * sp * 0.9;
      const hab = habitat(x, z);
      if (!hab || hash2(gx, gz, 9 + level) > hab[1]) continue;
      if (zones.some((c) => (x - c.x) ** 2 + (z - c.z) ** 2 < c.r * c.r)) continue;
      // No trees on crags: test the slope of the (exaggerated) relief.
      const e = 0.6, gxs = atlas.heightAt(x + e, z) - atlas.heightAt(x - e, z), gzs = atlas.heightAt(x, z + e) - atlas.heightAt(x, z - e);
      if (Math.hypot(gxs, gzs) / (2 * e) > 0.85) continue;
      const id = pick(SETS[hab[0]], hash2(gx, gz, 17));
      if (!models[id]) continue;
      const y = atlas.heightAt(x, z);
      ymin = Math.min(ymin, y); ymax = Math.max(ymax, y);
      const sc = SCALE * (0.8 + hash2(gx, gz, 23) * 0.45) * L.k;
      p.set(x, y - 0.05, z);
      q.setFromAxisAngle(up, hash2(gx, gz, 29) * 6.283);
      s.setScalar(sc);
      m4.compose(p, q, s);
      const t = TINT[hab[0]] || [1, 1, 1], v = 0.85 + hash2(gx, gz, 31) * 0.3;
      (per[id] ||= []).push(...m4.elements, t[0] * v, t[1] * v, t[2] * v);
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
  const LIGHT_FROM = 220;               // km from the eye: beyond this a tree is under ~10 px tall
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
  function farTree(conifer) {
    const parts = [];
    const trunk = new THREE.CylinderGeometry(0.035, 0.05, 0.3, 5).translate(0, 0.15, 0);
    parts.push([trunk, 0x4a3a26, 0x4a3a26]);
    if (conifer) {
      [[0.36, 0.5, 0.42], [0.28, 0.42, 0.66], [0.18, 0.34, 0.86]].forEach(([r, h, y]) =>
        parts.push([new THREE.ConeGeometry(r, h, 7).translate(0, y, 0), 0x1a2e1c, 0x2f4a2b]));
    } else {
      const crown = new THREE.IcosahedronGeometry(0.34, 1);
      const pa = crown.attributes.position;
      for (let i = 0; i < pa.count; i++) {
        const x = pa.getX(i), y = pa.getY(i), z = pa.getZ(i);
        const l = 1 + 0.12 * Math.sin(x * 17 + z * 11) + 0.1 * Math.sin(y * 23);
        pa.setXYZ(i, x * l * 1.05, y * l * 0.85, z * l * 1.05);
      }
      parts.push([crown.translate(0, 0.62, 0), 0x2a4322, 0x4c6a2e]);
    }
    const geos = parts.map(([g, lo, hi]) => {
      g = g.index ? g.toNonIndexed() : g;
      const pos = g.attributes.position, col = new Float32Array(pos.count * 3), a = new THREE.Color(lo), b = new THREE.Color(hi), c = new THREE.Color();
      for (let i = 0; i < pos.count; i++) { c.copy(a).lerp(b, THREE.MathUtils.clamp(pos.getY(i), 0, 1)); col.set([c.r, c.g, c.b], i * 3); }
      g.setAttribute("color", new THREE.BufferAttribute(col, 3));
      g.deleteAttribute("uv");
      return g;
    });
    const merged = new THREE.BufferGeometry();
    const P = [], C = [];
    for (const g of geos) { P.push(...g.attributes.position.array); C.push(...g.attributes.color.array); }
    merged.setAttribute("position", new THREE.Float32BufferAttribute(P, 3));
    merged.setAttribute("color", new THREE.Float32BufferAttribute(C, 3));
    merged.computeVertexNormals();
    return merged;
  }
  const far = {};
  for (const kind of ["conifer", "broad"]) {
    const im = new THREE.InstancedMesh(farTree(kind === "conifer"), new THREE.MeshStandardNodeMaterial({ vertexColors: true, roughness: 0.9, flatShading: true }), FAR_CAP);
    im.count = 0;
    im.frustumCulled = false;
    im.receiveShadow = true;
    im.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(FAR_CAP * 3), 3);
    group.add(im);
    far[kind] = { im, n: 0 };
  }
  const farKind = (id) => (/spruce|fir|pine/.test(id) ? "conifer" : "broad");
  const TREE_M = 15;                     // metres: the far piece stands as tall as a typical tree model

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
    const t = TINT[hab[0]] || [1, 1, 1], v = 0.85 + hash2(gx, gz, 31) * 0.3;
    // Mallorns are the greatest of trees: larger, and kept more densely as the view thins the woods.
    const great = hab[0] === "mallorn";
    giant.push({ x, y: atlas.heightAt(x, z), z, id, rot: hash2(gx, gz, 29) * 6.283, sc: (0.8 + hash2(gx, gz, 23) * 0.45) * (great ? 1.3 : 1),
      col: [t[0] * v, t[1] * v, t[2] * v], r: hash2(gx, gz, 41) * (great ? 0.4 : 1) });
  }
  giant.sort((a, b) => a.r - b.r);

  // Copses and lone trees across open country (from afar the plains get small woods that break
  // up the green), gathered in loose clusters; none on dry, barren or wet land.
  const SCATTER = 5;                                                // km grid
  const scatter = [];
  const OPEN = new Set(["grassland", "farmland", "heath", "mediterranean", "woodland"]);
  for (let x = -atlas.sizeX / 2 + SCATTER / 2; x < atlas.sizeX / 2; x += SCATTER) {
    for (let z = -atlas.sizeZ / 2 + SCATTER / 2; z < atlas.sizeZ / 2; z += SCATTER) {
      const gx = Math.round(x / SCATTER), gz = Math.round(z / SCATTER);
      const px = x + (hash2(gx, gz, 51) - 0.5) * SCATTER * 0.9, pz = z + (hash2(gx, gz, 52) - 0.5) * SCATTER * 0.9;
      if (!OPEN.has(names[atlas.biomeAt(px, pz)])) continue;
      const clump = 0.5 + 0.5 * Math.sin(px * 0.021 + Math.sin(pz * 0.017) * 2.1) * Math.sin(pz * 0.019 + Math.cos(px * 0.013) * 1.7);
      if (hash2(gx, gz, 53) > 0.008 + 0.34 * clump ** 5) continue;            // groves here and there, open grass between
      const v = 0.8 + hash2(gx, gz, 54) * 0.35;
      scatter.push({ x: px, y: atlas.heightAt(px, pz), z: pz, rot: hash2(gx, gz, 55) * 6.283, sc: 0.55 + hash2(gx, gz, 56) * 0.35,
        kind: hash2(gx, gz, 58) < 0.25 ? "conifer" : "broad", col: [v, v * 1.02, v * 0.9], r: hash2(gx, gz, 57) });
    }
  }
  scatter.sort((a, b) => a.r - b.r);
  const sphere = new THREE.Sphere();
  function updateGiant(viewDist) {
    const S = Math.max(2.1, viewDist / 80);                       // km between trees on screen
    const keep = Math.min(1, (3.5 / S) ** 2);
    const k = S / 1.15;
    for (const g of giant) {
      if (g.r > keep) break;
      p.set(g.x, g.y - 0.05, g.z);
      if (!frustum.intersectsSphere(sphere.set(p, 3 * k))) continue;
      if (clear.some((c) => (g.x - c.x) ** 2 + (g.z - c.z) ** 2 < (c.r + 1.2 * k) ** 2)) continue;
      q.setFromAxisAngle(up, g.rot);
      const fk = far[farKind(g.id)];
      if (fk.n >= FAR_CAP) continue;
      s.setScalar(SCALE * TREE_M * g.sc * k);
      m4.compose(p, q, s);
      fk.im.setMatrixAt(fk.n, m4);
      fk.im.instanceColor.setXYZ(fk.n, g.col[0], g.col[1], g.col[2]);
      fk.n++;
    }
  }
  function updateScatter(viewDist) {
    const S = Math.max(2.1, viewDist / 80), k = S / 1.15;
    const keep = Math.min(1, (SCATTER / S) ** 2);
    for (const g of scatter) {
      if (g.r > keep) break;
      p.set(g.x, g.y - 0.05, g.z);
      if (!frustum.intersectsSphere(sphere.set(p, 3 * k))) continue;
      if (clear.some((c) => (g.x - c.x) ** 2 + (g.z - c.z) ** 2 < (c.r + 1.2 * k) ** 2)) continue;
      const fk = far[g.kind];
      if (fk.n >= FAR_CAP) continue;
      q.setFromAxisAngle(up, g.rot);
      s.setScalar(SCALE * TREE_M * g.sc * k);
      m4.compose(p, q, s);
      fk.im.setMatrixAt(fk.n, m4);
      fk.im.instanceColor.setXYZ(fk.n, g.col[0], g.col[1], g.col[2]);
      fk.n++;
    }
  }
  function uploadFar() {
    for (const kind in far) {
      const fk = far[kind];
      fk.im.count = fk.n;
      fk.im.instanceMatrix.needsUpdate = true;
      fk.im.instanceColor.needsUpdate = true;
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
    const wantGiant = isGiant ? viewDist > GIANT_FROM - 20 : viewDist > GIANT_FROM;
    if (wantGiant !== isGiant) { isGiant = wantGiant; last.set(1e9, 0, 0); }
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
    if (isGiant) { updateGiant(viewDist); updateScatter(viewDist); upload(); uploadFar(); return; }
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
        const mdl = models[id], src = ch.per[id], cnt = src.length / 19;
        if (light) {
          for (let k = 0; k < cnt; k++) pushLight(id, src.subarray(k * 19, k * 19 + 16), src[k * 19 + 16], src[k * 19 + 17], src[k * 19 + 18]);
          continue;
        }
        for (let k = 0; k < cnt && mdl.n < CAPACITY; k++) {
          mdl.buf.set(src.subarray(k * 19, k * 19 + 16), mdl.n * 16);
          mdl.col.set(src.subarray(k * 19 + 16, k * 19 + 19), mdl.n * 3);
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
      for (const im of mdl.parts) {
        im.instanceMatrix.array.set(mdl.buf.subarray(0, mdl.n * 16));
        im.instanceMatrix.needsUpdate = true;
        im.instanceColor.array.set(mdl.col.subarray(0, mdl.n * 3));
        im.instanceColor.needsUpdate = true;
        im.count = mdl.n;
      }
    }
  }
  return { group, update, count: () => Object.values(models).reduce((a, m) => a + m.n, 0) + far.conifer.n + far.broad.n };
}
