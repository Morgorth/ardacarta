// Continuous-distance LOD terrain (CDLOD, Strugar 2010) on the GPU.
// One 64x64 patch mesh is instanced for every selected quadtree node; the vertex
// shader places it, morphs odd vertices toward the parent grid as the node nears
// its LOD range (no cracks, no popping), and samples the height texture.
import * as THREE from "three/webgpu";
import {
  Fn, textureLoad, ivec2, vec2, vec3, float, floor, clamp, mix, uniform, attribute, positionLocal, fract,
  length, cameraPosition, normalize, texture, smoothstep, mx_noise_float, mx_fractal_noise_float, If,
} from "three/tsl";

/** How much dense forest is raised as a canopy mass (0 near, where real trees take over). */
export const terrainUniforms = { forestLift: uniform(0) };

/** Procedural relief finer than the 611 m data: gullies and spurs running downhill on rocky
 * ground (noise stretched along the slope direction), plus faint undulation everywhere. */
// Gullies run downhill. Rotating world coordinates by the local slope direction would
// swirl into fingerprints over broad slopes (a tiny turn moves far-off coordinates a lot),
// so gullies are drawn at four fixed bearings and blended by how well each runs downhill.
const BEARINGS = [[1, 0], [0.7071, 0.7071], [0, 1], [-0.7071, 0.7071]];
export const detailHeight = Fn(([w, rocky, nxz]) => {
  const dir = normalize(nxz.add(vec2(0.0001, 0.0001)));
  const gullyV = float(0).toVar(), wsum = float(0.0001).toVar();
  BEARINGS.forEach(([ox, oz], k) => {
    const wk = dir.dot(vec2(ox, oz)).abs().pow(6);
    // (a bearing under 1% of the weight is skipped: two of the four, about, and a noise each saved)
    If(wk.greaterThan(0.01), () => {
      const q = vec2(w.x.mul(-oz).add(w.y.mul(ox)).mul(2.4), w.x.mul(ox).add(w.y.mul(oz)).mul(0.55)).add(k * 13.7);
      gullyV.addAssign(float(1).sub(mx_noise_float(q).abs()).pow(2.2).mul(wk));
      wsum.addAssign(wk);
    });
  });
  const gully = gullyV.div(wsum);
  const fine = mx_fractal_noise_float(w.mul(1.6), 2, 2.0, 0.5);
  return gully.mul(0.075).add(fine.mul(0.035)).mul(rocky).add(mx_noise_float(w.mul(2.0)).mul(0.01));
});

const N = 64;               // quads per patch side
const RANGE_K = 2.3;        // LOD range = node size * RANGE_K
const MAX_NODES = 3000;

/** TSL helpers to read the terrain height (scene units) and normal anywhere. */
export function terrainSampler(atlas) {
  const T = atlas.terrain;
  const tex = atlas.heightTex;
  const exag = uniform(atlas.EX / 1000);
  const off = vec2(T.offset_km[0] - T.sizeX / 2, T.offset_km[1] - T.sizeZ / 2);
  const inv = 1 / T.res_km;
  const heightM = Fn(([xz]) => {
    const p = xz.sub(off).mul(inv).sub(0.5);
    const c = clamp(p, vec2(0, 0), vec2(T.width - 1.001, T.height - 1.001));
    const i = floor(c);
    const f = c.sub(i);
    const ix = i.x.toInt(), iy = i.y.toInt();
    const h00 = textureLoad(tex, ivec2(ix, iy)).r;
    const h10 = textureLoad(tex, ivec2(ix.add(1), iy)).r;
    const h01 = textureLoad(tex, ivec2(ix, iy.add(1))).r;
    const h11 = textureLoad(tex, ivec2(ix.add(1), iy.add(1))).r;
    return mix(mix(h00, h10, f.x), mix(h01, h11, f.x), f.y);
  });
  const height = Fn(([xz]) => heightM(xz).mul(exag));
  /** The height at the nearest grid point (one read, not four): enough where a 1.2 km step does not show. */
  const heightMNearest = Fn(([xz]) => {
    const c = clamp(xz.sub(off).mul(inv), vec2(0, 0), vec2(T.width - 1, T.height - 1));
    return textureLoad(tex, ivec2(c.x.toInt(), c.y.toInt())).r;
  });
  const e = T.res_km;
  const normalAt = Fn(([xz]) => {
    const hl = height(xz.sub(vec2(e, 0))), hr = height(xz.add(vec2(e, 0)));
    const hd = height(xz.sub(vec2(0, e))), hu = height(xz.add(vec2(0, e)));
    return normalize(vec3(hl.sub(hr), float(2 * e), hd.sub(hu)));
  });
  return { heightM, heightMNearest, height, normalAt, exag };
}

export function buildTerrain(atlas, material, sampler) {
  const T = atlas.terrain;
  // ---- patch geometry, instanced per node
  const base = new THREE.PlaneGeometry(1, 1, N, N).rotateX(-Math.PI / 2).translate(0.5, 0, 0.5);
  const geo = new THREE.InstancedBufferGeometry();
  geo.index = base.index;
  geo.setAttribute("position", base.getAttribute("position"));
  geo.setAttribute("uv", base.getAttribute("uv"));
  const nodeAttr = new THREE.InstancedBufferAttribute(new Float32Array(MAX_NODES * 4), 4);
  const morphAttr = new THREE.InstancedBufferAttribute(new Float32Array(MAX_NODES * 2), 2);
  geo.setAttribute("cdNode", nodeAttr);
  geo.setAttribute("cdMorph", morphAttr);
  geo.instanceCount = 0;

  // ---- vertex placement + morphing
  const node = attribute("cdNode", "vec4");      // x0, z0, size, level
  const morph = attribute("cdMorph", "vec2");    // morph start, end distance
  const local = positionLocal.xz;
  const w0 = node.xy.add(local.mul(node.z));
  const d = length(vec3(w0.x, sampler.height(w0), w0.y).sub(cameraPosition));
  const k = clamp(d.sub(morph.x).div(morph.y.sub(morph.x)), 0, 1);
  const frac = fract(local.mul(N * 0.5)).mul(2 / N);
  const w = node.xy.add(local.sub(frac.mul(k)).mul(node.z));
  // Far away, dense forest reads as a raised, lumpy canopy mass (as on strategy maps).
  const uvA = w.div(vec2(atlas.sizeX, atlas.sizeZ)).add(0.5);
  const forest = smoothstep(0.35, 0.85, texture(atlas.masksTex, uvA).level(0).r);
  const lumps = mx_noise_float(w.mul(0.6)).mul(0.5).add(0.75);
  const lift = forest.mul(lumps).mul(terrainUniforms.forestLift);
  // Rocky = steep in the precomputed normals; detail fades out beyond ~400 km where it can't be seen.
  const TR = atlas.terrain;
  const uvT = w.sub(vec2(TR.offset_km[0], TR.offset_km[1])).div(vec2(TR.sizeX, TR.sizeZ)).add(0.5);
  const nxz = texture(atlas.normalCurvTex, uvT).level(0).rg.mul(2).sub(1);
  const rocky = smoothstep(0.12, 0.45, length(nxz));
  const near = float(1).sub(smoothstep(120, 300, d));      // gullies are under a pixel beyond ~300 km
  material.positionNode = vec3(w.x, sampler.height(w).add(lift).add(detailHeight(w, rocky, nxz).mul(near)), w.y);

  const mesh = new THREE.Mesh(geo, material);
  mesh.frustumCulled = false;
  mesh.castShadow = true;
  mesh.receiveShadow = true;

  // ---- min/max height pyramid for culling (scene units)
  const S0 = N * T.res_km;
  const nx0 = Math.ceil(T.width / N), nz0 = Math.ceil(T.height / N);
  const EXU = atlas.EX / 1000;
  const levels = [];
  {
    const mn = new Float32Array(nx0 * nz0).fill(Infinity), mx = new Float32Array(nx0 * nz0).fill(-Infinity);
    const h = atlas.heightsM;
    for (let r = 0; r < T.height; r++) {
      const j = (r / N) | 0;
      for (let c = 0; c < T.width; c++) {
        const v = h[r * T.width + c], i = j * nx0 + ((c / N) | 0);
        if (v < mn[i]) mn[i] = v;
        if (v > mx[i]) mx[i] = v;
      }
    }
    levels.push({ nx: nx0, nz: nz0, mn, mx });
    while (levels[levels.length - 1].nx > 1 || levels[levels.length - 1].nz > 1) {
      const p = levels[levels.length - 1];
      const nx = Math.ceil(p.nx / 2), nz = Math.ceil(p.nz / 2);
      const mn2 = new Float32Array(nx * nz).fill(Infinity), mx2 = new Float32Array(nx * nz).fill(-Infinity);
      for (let j = 0; j < p.nz; j++) for (let i = 0; i < p.nx; i++) {
        const s = j * p.nx + i, t = (j >> 1) * nx + (i >> 1);
        mn2[t] = Math.min(mn2[t], p.mn[s]); mx2[t] = Math.max(mx2[t], p.mx[s]);
      }
      levels.push({ nx, nz, mn: mn2, mx: mx2 });
    }
  }
  const LMAX = levels.length - 1;
  const ranges = levels.map((_, l) => S0 * 2 ** l * RANGE_K);
  const ox = T.offset_km[0] - T.sizeX / 2, oz = T.offset_km[1] - T.sizeZ / 2;

  const frustum = new THREE.Frustum(), pv = new THREE.Matrix4(), box = new THREE.Box3();
  const nodeArr = nodeAttr.array, morphArr = morphAttr.array;
  let count = 0;

  function add(i, j, level) {
    if (count >= MAX_NODES) return;
    const size = S0 * 2 ** level;
    nodeArr.set([ox + i * size, oz + j * size, size, level], count * 4);
    const end = ranges[level];
    morphArr.set([end * 0.62, end * 0.98], count * 2);
    count++;
  }
  function visit(i, j, level, cam) {
    const L = levels[level];
    if (i >= L.nx || j >= L.nz) return;
    const size = S0 * 2 ** level;
    const x0 = ox + i * size, z0 = oz + j * size;
    const lo = Math.max(L.mn[j * L.nx + i], 0) * EXU, hi = Math.max(L.mx[j * L.nx + i], 0) * EXU + 0.5;
    box.min.set(x0, Math.min(lo, -0.5), z0);
    box.max.set(x0 + size, hi, z0 + size);
    if (!frustum.intersectsBox(box)) return;
    if (level === 0) { add(i, j, 0); return; }
    if (box.distanceToPoint(cam) > ranges[level - 1]) { add(i, j, level); return; }
    for (let dj = 0; dj < 2; dj++) for (let di = 0; di < 2; di++) visit(i * 2 + di, j * 2 + dj, level - 1, cam);
  }
  function update(camera) {
    pv.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse);
    frustum.setFromProjectionMatrix(pv);
    count = 0;
    visit(0, 0, LMAX, camera.position);
    geo.instanceCount = count;
    nodeAttr.needsUpdate = true;
    morphAttr.needsUpdate = true;
    nodeAttr.clearUpdateRanges(); morphAttr.clearUpdateRanges();
    nodeAttr.addUpdateRange(0, count * 4); morphAttr.addUpdateRange(0, count * 2);
  }
  /** The height of the ground as drawn at (x, z) seen from `cam` (scene units), where it is not the land's own: from
   * afar the patches' vertices are kilometres apart (1.2 km at the finest, ~20 km from the opening's height), and a
   * valley between hills fills in. A miniature placed on the land's own height was buried there: Minas Tirith under
   * Mindolluin 3 km deep from 1000 km, Helm's Deep 11 km, Rivendell, Edoras and Isengard ~2 km. The level as visit()
   * picks it by distance, and the morph toward the next one up, as the vertex shader does. */
  const hAt = atlas.heightAt;
  function gridHeight(x, z, s) {
    const fi = (x - ox) / s, fj = (z - oz) / s, i = Math.floor(fi), j = Math.floor(fj), fx = fi - i, fz = fj - j;
    const x0 = ox + i * s, z0 = oz + j * s;
    return (hAt(x0, z0) * (1 - fx) + hAt(x0 + s, z0) * fx) * (1 - fz) + (hAt(x0, z0 + s) * (1 - fx) + hAt(x0 + s, z0 + s) * fx) * fz;
  }
  function surfaceAt(x, z, cam, h0 = hAt(x, z)) {
    const d = Math.hypot(x - cam.x, h0 - cam.y, z - cam.z);
    let l = 0;
    while (l < LMAX && d > ranges[l]) l++;
    if (l === 0 && d < ranges[0] * 0.62) return h0;               // (the finest grid: the land's own height)
    const s = S0 * 2 ** l / N, k = Math.min(1, Math.max(0, (d - ranges[l] * 0.62) / (ranges[l] * 0.36)));
    const a = gridHeight(x, z, s);
    return k > 0 ? a + (gridHeight(x, z, s * 2) - a) * k : a;
  }
  return { mesh, update, surfaceAt, stats: () => ({ nodes: count }) };
}
