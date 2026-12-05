// Lakes as water of their own, like the sea's: one flat sheet per lake at its level (the pipeline lays every lake
// flat), meeting its shores where the land rises through it. Wind ripples and glitter, clear shallows along the
// shore darkening to the deep middle, a line of lapping foam, and reflections kept in check so a lake seen low
// across the land stays blue instead of a sheet of white sky (Nen Hithoel above Rauros was).
import * as THREE from "three/webgpu";
import {
  texture, vec2, vec3, float, color, positionWorld, mix, smoothstep, clamp, normalize, time, sin,
  mx_noise_float, transformNormalToView, min,
} from "three/tsl";
import { groundUniforms } from "./ground-material.js";
import { windWaves, waterColour, shows, grazing, rainRipples } from "./water-look.js";

/** `opening`: calm lakes for the opening (see lakeMaterial); `group.userData.full()` makes the whole material. */
export function buildLakes(atlas, { opening = false } = {}) {
  const { meta } = atlas;
  const W = meta.width, H = meta.height, res = meta.res_km;
  const x0 = -atlas.sizeX / 2, z0 = -atlas.sizeZ / 2;
  // (inland lakes are often typed "ocean" in the land-type map, Nen Hithoel among them: any water standing above
  // the sea is a lake)
  const wet = new Uint8Array(256);
  for (const n of ["lake", "ocean"]) { const i = atlas.biomeNames.indexOf(n); if (i >= 0) wet[i] = 1; }
  const group = new THREE.Group();
  const isLake = new Uint8Array(W * H), isSea = new Uint8Array(W * H);
  // (the land-type map is on this very grid: each cell read straight from it, not through biomeAt)
  const bg = atlas.biomeGrid;
  // (most wet cells are open sea: where the four terrain samples heightAt would blend are all at or below sea level,
  // so is the blend, and the cell is sea without it. Half the widest sheet is sea: 0.5 s of the opening)
  const T = atlas.terrain, hs = atlas.heightsM, tW = T.sizeX, tH = T.sizeZ;
  const deep = (x, z) => {
    const cc = Math.min(Math.max((x - T.offset_km[0] + tW / 2) / T.res_km - 0.5, 0), T.width - 1.001);
    const rr = Math.min(Math.max((z - T.offset_km[1] + tH / 2) / T.res_km - 0.5, 0), T.height - 1.001);
    const i = Math.floor(rr) * T.width + Math.floor(cc);
    return hs[i] <= 0 && hs[i + 1] <= 0 && hs[i + T.width] <= 0 && hs[i + T.width + 1] <= 0;
  };
  for (let r = 0; r < H; r++) for (let c = 0; c < W; c++) {
    const x = x0 + (c + 0.5) * res, z = z0 + (r + 0.5) * res;
    if (!wet[bg ? bg.data[r * bg.width + c] : atlas.biomeAt(x, z)]) continue;
    if (hs && T.sizeX && deep(x, z)) { isSea[r * W + c] = 1; continue; }
    if (atlas.heightAt(x, z) > 0.005) isLake[r * W + c] = 1; else isSea[r * W + c] = 1;
  }
  // Each lake: its cells (4-connected), drawn with a margin of two cells so the sheet runs under the shore.
  const seen = new Uint8Array(W * H);
  const m = lakeMaterial(atlas, opening);
  for (let start = 0; start < W * H; start++) {
    if (!isLake[start] || seen[start]) continue;
    const cells = [], stack = [start];
    seen[start] = 1;
    let bySea = false;
    while (stack.length) {
      const i = stack.pop(); cells.push(i);
      const c = i % W, r = (i - c) / W;
      for (const [dc, dr] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
        const cc = c + dc, rr = r + dr;
        if (cc < 0 || rr < 0 || cc >= W || rr >= H) continue;
        const j = rr * W + cc;
        if (isSea[j]) bySea = true;
        if (isLake[j] && !seen[j]) { seen[j] = 1; stack.push(j); }
      }
    }
    // (water touching the open sea is the sea's: high ground standing in it, a headland's foot, is not a lake)
    if (bySea) continue;
    // Its level: the lowest ground among its cells' centres (the flat), never below the sea.
    const hs = cells.map((i) => { const c = i % W, r = (i - c) / W; return atlas.heightAt(x0 + (c + 0.5) * res, z0 + (r + 0.5) * res); })
      .sort((a, b) => a - b);
    const level = hs[Math.floor(hs.length * 0.2)];
    if (!(level > 0.005)) continue;                               // (an arm of the sea: the sea draws it)
    const want = new Set();
    for (const i of cells) {
      const c = i % W, r = (i - c) / W;
      for (let dr = -2; dr <= 2; dr++) for (let dc = -2; dc <= 2; dc++) {
        const cc = c + dc, rr = r + dr;
        if (cc >= 0 && rr >= 0 && cc < W && rr < H) want.add(rr * W + cc);
      }
    }
    const pos = [], idx = [], vid = new Map();
    const vert = (c, r) => {
      const k = r * (W + 1) + c;
      let v = vid.get(k);
      if (v === undefined) { v = pos.length / 3; vid.set(k, v); pos.push(x0 + c * res, level + 0.03, z0 + r * res); }   // (clear of the relief the terrain adds close in)
      return v;
    };
    for (const i of want) {
      const c = i % W, r = (i - c) / W;
      const a = vert(c, r), b = vert(c + 1, r), d = vert(c, r + 1), e = vert(c + 1, r + 1);
      idx.push(a, d, b, b, d, e);
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
    geo.setAttribute("normal", new THREE.Float32BufferAttribute(new Float32Array(pos.length).map((_, k) => (k % 3 === 1 ? 1 : 0)), 3));
    geo.setIndex(idx);
    const mesh = new THREE.Mesh(geo, m);
    mesh.receiveShadow = true;
    mesh.renderOrder = 1;
    group.add(mesh);
  }
  if (opening) group.userData.full = () => lakeMaterial(atlas, false);
  return group;
}

/** `opening`: no wind waves, lapping foam or rain: from the opening height they are under a pixel. */
function lakeMaterial(atlas, opening = false) {
  const m = new THREE.MeshPhysicalNodeMaterial({ transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -1 });
  const p = positionWorld.xz;
  const uvA = p.div(vec2(atlas.sizeX, atlas.sizeZ)).add(0.5);
  // km, negative on the water. The field is stored on the 1.2 km grid in 0.25 km steps: in a narrow arm (the Long
  // Lake's head) its zero line snapped to the cells in stairs, so it is read through a small blur that rounds them.
  const tx = 0.8 / atlas.meta.width, tz = 0.8 / atlas.meta.height;
  const sd = (o) => texture(atlas.sdfTex, uvA.add(o)).r;
  const coast = sd(vec2(0)).mul(2).add(sd(vec2(tx, tz))).add(sd(vec2(-tx, tz))).add(sd(vec2(tx, -tz))).add(sd(vec2(-tx, -tz)))
    .div(6).mul(255).sub(128).div(4);
  const off = coast.negate().max(0);
  const depthM = min(off.mul(14), float(120)).max(off.mul(3));
  const shallow = float(1).sub(smoothstep(2, 14, depthM));
  const w = opening ? { crest: float(0), n: vec3(0, 1, 0) } : windWaves(p, mix(float(0.5), float(0.3), shallow), 2.6);           // (shorter fetch than the sea's: smaller waves)
  // (darker and greener than the sea: inland water, peat and forest round it)
  let col = waterColour(depthM).mul(mix(vec3(0.62, 0.72, 0.6), vec3(0.42, 0.52, 0.5), smoothstep(4, 40, depthM)));
  col = mix(col, col.mul(1.3), smoothstep(0.2, 0.8, w.crest).mul(0.3));
  // Lapping at the shore: a thin, broken edge of foam that comes and goes.
  const breakup = mx_noise_float(p.mul(1.1).add(time.mul(0.03))).mul(0.5).add(0.5);
  const lap = sin(time.mul(0.9).add(breakup.mul(5.0))).mul(0.5).add(0.5);
  const edgeW = float(0.05).add(lap.mul(0.07));
  const fine = mix(float(0.5), mx_noise_float(vec3(p.mul(24.0), time.mul(0.35))).mul(0.5).add(0.5), shows(0.06));
  const amount = opening ? float(0) : smoothstep(edgeW.negate(), edgeW.negate().mul(0.3), coast).mul(smoothstep(0.35, 0.7, breakup)).mul(0.85);
  const foam = smoothstep(float(1).sub(amount), float(1.18).sub(amount), fine).mul(amount.mul(4).min(1));
  col = mix(col, color(0xeef3f1), foam);
  const far = groundUniforms.far;
  // rain on the water: rings spreading from each drop, their crests catching the light
  const drops = opening ? vec3(0) : rainRipples(p);
  col = col.add(drops.z.mul(0.07));
  m.colorNode = col;
  m.roughnessNode = mix(float(0.2), float(0.55), foam);
  m.metalnessNode = float(0);
  const gz = grazing();
  m.specularIntensityNode = mix(float(0.35), float(0.16), gz);
  m.specularColorNode = color(0xc6dcef);
  m.normalNode = transformNormalToView(normalize(mix(w.n.add(vec3(drops.x, 0, drops.y).mul(0.55)), vec3(0, 1, 0), foam.mul(0.6).add(gz.mul(0.6)).min(1))));
  // Only on the map's water, the shore softened; gone into the parchment far out.
  m.opacityNode = float(1).sub(smoothstep(-0.08, 0.18, coast)).mul(float(1).sub(far));
  return m;
}
