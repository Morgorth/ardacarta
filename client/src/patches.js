// High-resolution terrain patches around hero landmarks. The base terrain is
// 38-76 m per cell, too coarse for a gate cut into a cliff; a patch re-samples
// the ground at a few metres and applies a landmark-specific "stamp".
import * as THREE from "three/webgpu";
import { buildTerrainMesh, terrainMaterial } from "./terrain.js";

const smooth = (a, b, x) => { const t = Math.min(Math.max((x - a) / (b - a), 0), 1); return t * t * (3 - 2 * t); };
function vnoise(x, z, s) {
  const h = (i, j) => { let n = Math.imul(i, 374761393) + Math.imul(j, 668265263); n = Math.imul(n ^ (n >>> 13), 1274126177); return ((n ^ (n >>> 16)) >>> 0) / 4294967296; };
  const fx = x / s, fz = z / s, ix = Math.floor(fx), iz = Math.floor(fz), tx = fx - ix, tz = fz - iz;
  const u = tx * tx * (3 - 2 * tx), v = tz * tz * (3 - 2 * tz);
  return (h(ix, iz) * (1 - u) + h(ix + 1, iz) * u) * (1 - v) + (h(ix, iz + 1) * (1 - u) + h(ix + 1, iz + 1) * u) * v;
}

/** Stamps by landmark model. (du, dv) = metres in front of / beside the landmark. */
const STAMPS = {
  // A sheer rock face burying the gate's rock mass, with a terrace in front.
  "front-gate": (base, du, dv, y, x, z) => {
    const rough = vnoise(x, z, 9) * 7 + vnoise(x, z, 3) * 2.5 - 4;
    const halfW = 48 + vnoise(x, z, 35) * 26;
    const lat = 1 - smooth(halfW, halfW + 22, Math.abs(dv));
    const behind = smooth(-1, -8, du);
    // A ledge at the height of the gate's rock mass that meets the natural slope
    // wherever the mountain rises above it: a cliff in front, mountain behind.
    // ...then a rocky shoulder falling back gently into the mountain behind.
    const ledge = y + 54 + rough - Math.max(0, -du - 25) * 0.3;
    let h = Math.max(base, base + Math.max(0, ledge - base) * lat * behind);
    const terrace = (1 - smooth(26, 42, Math.abs(dv))) * (1 - smooth(32, 70, du)) * smooth(-3, 1, du);
    return h + (y - 0.4 - h) * terrace;
  },
};

export function patchSpecs(region) {
  const out = [];
  for (const s of region.meta.structures || []) {
    const key = Object.keys(STAMPS).find((k) => s.model === k || s.model === `${k}-ruin`);
    if (key) out.push({ key, s, size: 820, step: 4 });
  }
  return out;
}

/** World-space rectangles to cut out of the base terrain (slightly inside each patch). */
export function patchHoles(specs) {
  return specs.map(({ s, size }) => ({ x0: s.x - size / 2 + 80, x1: s.x + size / 2 - 80, z0: s.z - size / 2 + 80, z1: s.z + size / 2 - 80 }));
}

export function buildPatches(region, specs, kit = null) {
  const group = new THREE.Group();
  for (const { key, s, size, step } of specs) {
    const n = Math.round(size / step) + 1;
    const heights = new Float32Array(n * n);
    const fx = Math.sin(s.rot), fz = Math.cos(s.rot);     // landmark front (+Z) in world
    const lx = Math.cos(s.rot), lz = -Math.sin(s.rot);    // its right-hand side
    for (let j = 0; j < n; j++) {
      for (let i = 0; i < n; i++) {
        const x = s.x - size / 2 + (i + 0.5) * step, z = s.z - size / 2 + (j + 0.5) * step;
        const base = region.heightAt(x, z);
        const du = (x - s.x) * fx + (z - s.z) * fz, dv = (x - s.x) * lx + (z - s.z) * lz;
        // Fade the stamp out toward the patch edge so it meets the base terrain.
        const edge = smooth(size / 2 - 20, size / 2 - 90, Math.max(Math.abs(x - s.x), Math.abs(z - s.z)));
        heights[j * n + i] = base + (STAMPS[key](base, du, dv, s.y, x, z) - base) * edge;
      }
    }
    const mesh = buildTerrainMesh({
      heights, width: n, height: n, res: step, sizeX: n * step, sizeZ: n * step, offsetX: s.x, offsetZ: s.z,
      normalTex: region.normalTex, maskTex: region.maskTex, mask2Tex: region.mask2Tex,
    }, { stride: 1, skirt: 40, geomNormals: true, kit });
    // The material samples the region's masks: give it the region's frame, not the patch's.
    mesh.material = terrainMaterial({ sizeX: region.sizeX, sizeZ: region.sizeZ, normalTex: region.normalTex,
      maskTex: region.maskTex, mask2Tex: region.mask2Tex }, true, kit);
    group.add(mesh);
  }
  return group;
}
