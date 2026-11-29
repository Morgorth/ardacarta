// AAA campaign-map ground: aerial texture sets blended by the land masks, tinted
// by the painted colour map, lit physically; cross-fades into the parchment map
// when zoomed far out.
import * as THREE from "three/webgpu";
import {
  texture, vec2, vec3, float, color, uniform, positionWorld, mix, smoothstep, clamp, abs, normalize, max,
  mx_noise_float, mx_fractal_noise_float, transformNormalToView, dot, pow, fwidth,
} from "three/tsl";
import { paperColorNode } from "./map-material.js";

const FALLBACK = {
  grassland: 0x7c8c44, steppe: 0xa39d5c, farmland: 0x9a9655, "canopy-broadleaf": 0x3f5d2b, "canopy-conifer": 0x2d462b,
  "rock-crag": 0x7a736a, cliff: 0x6b645c, scree: 0x8b8378, snow: 0xeef2f5, sand: 0xd6bd86, marsh: 0x5c6b48,
  ash: 0x4a423d, heath: 0x7b6a5d,
};

export const groundUniforms = {
  far: uniform(0),          // 0 = full 3D, 1 = parchment map
  cloudShadow: uniform(0.4),
};

/** Sampler nodes for one texture set, read from the packed texture arrays
 * (albedo RGB + roughness A, normal RG) - 2 samplers for all sets. */
function layer(arrays, set, id, p) {
  if (!set) {
    return { albedo: color(FALLBACK[id] ?? 0x808080), normal: vec3(0, 0, 1), rough: float(0.9) };
  }
  const t = set.tile_km, li = set.layer;
  const uv1 = p.div(t);
  const rp = vec2(p.x.mul(0.8).sub(p.y.mul(0.6)), p.x.mul(0.6).add(p.y.mul(0.8)));
  const uv2 = rp.div(t * 7.0).add(0.37);                              // a macro scale for mid zoom
  const mixN = mx_noise_float(p.mul(0.35 / t)).mul(0.5).add(0.5);   // break up tiling
  const a1 = texture(arrays.albedo, uv1).depth(li);
  const a2 = texture(arrays.albedo, uv2).depth(li);
  // Detail near the camera, the macro scale further out (where the fine tile has blurred to tone).
  const near = smoothstep(fwidth(p.x).mul(1024 / t), float(0.5), float(1.6));
  const albedo = mix(a2.rgb, mix(a1.rgb, a2.rgb, smoothstep(0.3, 0.7, mixN).mul(0.45)), near.oneMinus().mul(0.75).add(0.25));
  const nrm = texture(arrays.normal, uv1).depth(li);
  return { albedo, normal: vec3(nrm.r.mul(2).sub(1), nrm.g.mul(2).sub(1), 1), rough: a1.a };
}

export function groundMaterial(atlas, sampler, sets, clouds) {
  const m = new THREE.MeshStandardNodeMaterial();
  const p = positionWorld.xz;
  const uvA = p.div(vec2(atlas.sizeX, atlas.sizeZ)).add(0.5);
  const n = sampler.normalAt(p);
  const hM = sampler.heightM(p);
  const slope = float(1).sub(n.y);
  const masks = texture(atlas.masksTex, uvA), masks2 = texture(atlas.masks2Tex, uvA);
  const paint = texture(atlas.paintTex, uvA).rgb;
  const sdf = texture(atlas.sdfTex, uvA);
  const coast = sdf.r.mul(255).sub(128).div(4);
  const riverD = sdf.b.mul(255).div(16);

  const nL = mx_fractal_noise_float(p.mul(0.012), 3, 2, 0.5).mul(0.5).add(0.5);
  const nM = mx_noise_float(p.mul(0.09)).mul(0.5).add(0.5);
  const nF = mx_noise_float(p.mul(0.8)).mul(0.5).add(0.5);

  const L = {};
  for (const id of Object.keys(FALLBACK)) L[id] = layer(sets.arrays, sets.byId?.[id], id, p);
  // Bare rock reads mid-grey-brown under a strong sun, not white.
  for (const [id, k] of [["rock-crag", 0.58], ["cliff", 0.6], ["scree", 0.62], ["sand", 0.85]]) {
    L[id] = { ...L[id], albedo: L[id].albedo.mul(k) };
  }

  // ---- weights
  const forestW = clamp(masks.r.mul(1.25), 0, 1);
  const coniferW = float(1).sub(smoothstep(0.34, 0.45, paint.r));
  const farmW = clamp(masks.g.mul(1.1), 0, 1);
  const wetW = smoothstep(0.45, 0.85, masks.a);
  const builtW = masks2.r, burntW = masks2.g, barrenW = masks2.b, dryW = masks2.a;
  const steppeW = clamp(smoothstep(0.06, 0.16, paint.r.sub(paint.g.mul(0.9))).add(dryW.mul(0.5)), 0, 1);
  const rockW = smoothstep(0.10, 0.26, slope.add(nF.sub(0.5).mul(0.08)));
  const cliffW = smoothstep(0.32, 0.5, slope);
  const screeW = smoothstep(0.06, 0.14, slope).mul(smoothstep(900, 1500, hM)).mul(float(1).sub(rockW));
  // Summer snow caps only the highest peaks (snowline ~3100-3700 m), never steep faces.
  const snowW = smoothstep(3100, 3700, hM.add(nM.sub(0.5).mul(500)).add(masks.b.mul(150)))
    .mul(float(1).sub(smoothstep(0.32, 0.55, slope)));

  // Terrain curvature from the eroded relief: valleys (concave) and ridges (convex), at two scales.
  const curv = (e) => {
    const h = sampler.height(p);
    return sampler.height(p.add(vec2(e, 0))).add(sampler.height(p.sub(vec2(e, 0))))
      .add(sampler.height(p.add(vec2(0, e)))).add(sampler.height(p.sub(vec2(0, e)))).sub(h.mul(4)).div(e);
  };
  const res = atlas.terrain.res_km;
  const c1 = curv(res), c2 = curv(res * 4);
  const valley = clamp(c1.mul(1.6).add(c2.mul(0.9)), 0, 1);
  const ridge = clamp(c1.mul(-1.6).add(c2.mul(-0.9)), 0, 1);

  // ---- albedo, normal, roughness
  const blend = (a, b, w) => ({
    albedo: mix(a.albedo, b.albedo, w), normal: mix(a.normal, b.normal, w), rough: mix(a.rough, b.rough, w),
  });
  let g = blend(L.grassland, L.steppe, steppeW);
  g = blend(g, L.sand, smoothstep(0.85, 0.98, dryW));                // dunes only in true deserts
  g = blend(g, L.heath, barrenW.mul(0.8));
  g = blend(g, L.farmland, farmW.mul(0.9));
  g = blend(g, L.marsh, wetW.mul(0.7));
  g = blend(g, blend(L["canopy-broadleaf"], L["canopy-conifer"], coniferW), forestW);
  g = blend(g, L.ash, burntW);
  g = blend(g, L.farmland, builtW.mul(0.6));
  g = blend(g, L.scree, screeW);
  g = blend(g, L["rock-crag"], rockW);
  g = blend(g, L.cliff, cliffW);
  g = blend(g, L.snow, snowW);

  // Tint by the painted colour map so regions keep their identity (rock and snow less so).
  const tintAmt = float(0.55).mul(float(1).sub(rockW.mul(0.6))).mul(float(1).sub(snowW));
  let albedo = mix(g.albedo, g.albedo.mul(paint).mul(1.65), tintAmt);
  albedo = albedo.mul(mix(float(0.82), float(1.14), nL));
  // Valleys darker and lusher, ridges lighter and barer: reads the erosion at any zoom.
  albedo = mix(albedo, albedo.mul(vec3(0.78, 0.86, 0.74)), valley.mul(0.8));
  albedo = mix(albedo, albedo.mul(1.18).add(0.02), ridge.mul(0.7).mul(float(1).sub(snowW)));

  // Water: lakes (water below the coast line but above sea level) and rivers.
  const lake = float(1).sub(smoothstep(-0.4, 0.4, coast)).mul(smoothstep(2, 8, hM));
  // Rivers are drawn as water ribbons (rivers.js); here only their damp banks.
  const banks = float(1).sub(smoothstep(0.3, 1.6, riverD)).mul(0.35);
  const waterW = clamp(lake, 0, 1);
  albedo = mix(albedo, albedo.mul(vec3(0.72, 0.82, 0.68)), banks);
  albedo = mix(albedo, mix(color(0x173c4a), color(0x22505c), nF), waterW);

  // Cloud shadows drifting over the land.
  if (clouds) albedo = albedo.mul(float(1).sub(clouds.shadowAt(positionWorld).mul(groundUniforms.cloudShadow)));

  // Detail normal (aerial texture relief) on top of the eroded terrain normal.
  const tn = g.normal;
  const detail = float(0.55).mul(float(1).sub(waterW));
  const nW = normalize(n.add(vec3(tn.x, 0, tn.y.negate()).mul(detail)));

  // ---- the parchment map takes over when zoomed far out
  const far = groundUniforms.far;
  m.colorNode = albedo.mul(float(1).sub(far));
  m.emissiveNode = paperColorNode(atlas, n, p).mul(far);
  m.roughnessNode = mix(mix(g.rough.mul(0.25).add(0.72), float(0.12), waterW), float(1), far);
  m.metalnessNode = float(0);
  m.normalNode = transformNormalToView(nW);
  return m;
}

/** Load the terrain texture sets and pack them into two texture arrays. */
export async function loadTextureSets() {
  const url = new URL("../assets/textures/terrain/catalog.json", import.meta.url).href;
  let catalog = [];
  try { const r = await fetch(url); if (r.ok) catalog = await r.json(); } catch { /* not built yet */ }
  if (!catalog.length) return { byId: {}, arrays: null };
  const S = 1024, n = catalog.length;
  const alb = new Uint8Array(S * S * 4 * n), nrm = new Uint8Array(S * S * 4 * n);
  const cv = new OffscreenCanvas(S, S), ctx = cv.getContext("2d", { willReadFrequently: true });
  const read = async (name) => {
    const bmp = await createImageBitmap(await fetch(new URL(`../assets/textures/terrain/${name}`, import.meta.url)).then((r) => r.blob()),
      { colorSpaceConversion: "none", premultiplyAlpha: "none", resizeWidth: S, resizeHeight: S });
    ctx.clearRect(0, 0, S, S);
    ctx.drawImage(bmp, 0, 0);
    return ctx.getImageData(0, 0, S, S).data;
  };
  const byId = {};
  for (const [i, e] of catalog.entries()) {
    const a = await read(e.albedo), r = await read(e.rough), nn = await read(e.normal);
    const o = i * S * S * 4;
    for (let k = 0; k < S * S; k++) {
      alb[o + k * 4] = a[k * 4]; alb[o + k * 4 + 1] = a[k * 4 + 1]; alb[o + k * 4 + 2] = a[k * 4 + 2];
      alb[o + k * 4 + 3] = r[k * 4];
      nrm[o + k * 4] = nn[k * 4]; nrm[o + k * 4 + 1] = nn[k * 4 + 1]; nrm[o + k * 4 + 2] = nn[k * 4 + 2]; nrm[o + k * 4 + 3] = 255;
    }
    byId[e.id] = { ...e, layer: i };
  }
  const mk = (data, srgb) => {
    const t = new THREE.DataArrayTexture(data, S, S, n);
    t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace;
    t.wrapS = t.wrapT = THREE.RepeatWrapping;
    t.generateMipmaps = true;
    t.minFilter = THREE.LinearMipmapLinearFilter;
    t.magFilter = THREE.LinearFilter;
    t.anisotropy = 8;
    t.needsUpdate = true;
    return t;
  };
  return { byId, arrays: { albedo: mk(alb, true), normal: mk(nrm, false) } };
}
