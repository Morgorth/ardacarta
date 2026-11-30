// Buildings, towers, walls, bridges and landmarks placed by the pipeline
// (meta.structures), instanced per model from the architecture kit.
import * as THREE from "three/webgpu";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";

// Base URL built with plain string operations: Vite rewrites new URL(..., import.meta.url)
// calls (templates become one-level globs that miss map/free/, directories don't resolve).
const MODELS = import.meta.url.split("?")[0].replace(/[^/]*$/, "") + "assets/models/";

export async function buildStructures(region) {
  const items = region.meta.structures || [];
  const group = new THREE.Group();
  if (!items.length) return { group };
  // Dale's architecture kit plus the real-scale map pieces (Lake-town, gates, towers…).
  const kits = await Promise.all(["arch", "map/free", "map/shadow"].map(async (dir) => {
    try {
      const r = await fetch(MODELS + `${dir}/catalog.json`);
      return r.ok ? (await r.json()).map((e) => ({ ...e, dir })) : [];
    } catch { return []; }
  }));
  const byId = {};
  for (const e of kits.flat()) byId[e.id] ||= e;
  const loader = new GLTFLoader();
  const sharedTex = new Map();        // material name -> material (the kit embeds textures per file)

  const want = {};
  for (const it of items) (want[it.model] ||= []).push(it);
  const missing = Object.keys(want).filter((id) => !byId[id]);
  if (missing.length) console.warn("[Ardacarta] structures without a model:", missing);

  const m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), s = new THREE.Vector3(), p = new THREE.Vector3();
  const up = new THREE.Vector3(0, 1, 0);
  await Promise.all(Object.entries(want).filter(([id]) => byId[id]).map(async ([id, list]) => {
    const gltf = await loader.loadAsync(MODELS + `${byId[id].dir}/${byId[id].file}`);
    const stretchX = id.startsWith("wall-segment");
    gltf.scene.traverse((o) => {
      if (!o.isMesh) return;
      const mat = sharedTex.get(o.material.name) || o.material;
      sharedTex.set(o.material.name, mat);
      const im = new THREE.InstancedMesh(o.geometry, mat, list.length);
      list.forEach((it, k) => {
        p.set(it.x, it.y, it.z);
        q.setFromAxisAngle(up, it.rot);
        const sc = it.scale ?? 1;
        if (stretchX) s.set(sc, 1, 1); else s.setScalar(sc);
        m4.compose(p, q, s);
        im.setMatrixAt(k, m4);
      });
      im.castShadow = true;
      im.receiveShadow = true;
      im.computeBoundingSphere();
      group.add(im);
    });
  }));
  return { group, count: items.length };
}
