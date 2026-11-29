// AAA campaign-map ground: aerial texture sets blended by the land masks, tinted
// by the painted colour map, lit physically; cross-fades into the parchment map
// when zoomed far out.
import * as THREE from "three/webgpu";
import {
  texture, vec2, vec3, float, color, uniform, positionWorld, mix, smoothstep, clamp, abs, normalize, max,
  mx_noise_float, mx_fractal_noise_float, transformNormalToView, dot, pow, fwidth, If, Fn, cameraPosition,
} from "three/tsl";
import { cloudUniforms } from "./clouds.js";
import { detailHeight } from "./terrain-cdlod.js";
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
  const avg = texture(arrays.albedo, uv1).depth(li).level(12);       // the set's average colour
  // Texels per screen pixel decides which scales can still be resolved, so nothing
  // repeats visibly from afar: fine tile -> macro tile -> plain average.
  const tpp = fwidth(p.x).mul(1024 / t);
  const fineW = float(1).sub(smoothstep(0.7, 2.6, tpp));
  const macroW = float(1).sub(smoothstep(0.7, 2.6, tpp.div(7.0)));
  const detail = mix(a1.rgb, a2.rgb, smoothstep(0.3, 0.7, mixN).mul(0.45));
  const albedo = mix(avg.rgb, mix(a2.rgb, detail, fineW), macroW);
  const nrm = texture(arrays.normal, uv1).depth(li);
  return { albedo, normal: vec3(nrm.r.mul(2).sub(1).mul(fineW), nrm.g.mul(2).sub(1).mul(fineW), 1), rough: mix(avg.a, a1.a, fineW) };
}

/** Triplanar version for steep ground (crags, cliffs): with ~9x vertical exaggeration a
 * top-down projection smears rock into streaks on every mountainside. */
function triLayer(arrays, set, id, pw, n) {
  if (!set) return layer(arrays, set, id, pw.xz);
  const w = pow(abs(n), vec3(4)).toVar();
  const ws = w.div(w.x.add(w.y).add(w.z));
  const X = layer(arrays, set, id, pw.zy), Y = layer(arrays, set, id, pw.xz), Z = layer(arrays, set, id, pw.xy.add(17.3));
  const mixK = (k) => X[k].mul(ws.x).add(Y[k].mul(ws.y)).add(Z[k].mul(ws.z));
  // Side projections' tangent frames differ from the top one: keep their relief softer.
  const nrm = Y.normal.mul(ws.y).add(X.normal.add(Z.normal).mul(0.5).mul(ws.x.add(ws.z)).mul(0.6));
  return { albedo: mixK("albedo"), rough: mixK("rough"), normal: vec3(nrm.x, nrm.y, 1) };
}

export function groundMaterial(atlas, sampler, sets, clouds) {
  const m = new THREE.MeshStandardNodeMaterial();
  const p = positionWorld.xz;
  // Domain warp (a few km) so land-type borders from the 1.2 km rasters read as organic edges.
  const warp = vec2(mx_fractal_noise_float(p.mul(0.07), 2, 2, 0.5), mx_fractal_noise_float(p.mul(0.07).add(31.7), 2, 2, 0.5)).mul(3.5);
  const uvA = p.add(warp).div(vec2(atlas.sizeX, atlas.sizeZ)).add(0.5);
  const T = atlas.terrain;
  const uvT = p.sub(vec2(T.offset_km[0], T.offset_km[1])).div(vec2(T.sizeX, T.sizeZ)).add(0.5);
  const nc = texture(atlas.normalCurvTex, uvT);
  const nxz = nc.rg.mul(2).sub(1);
  const n0 = normalize(vec3(nxz.x, float(1).sub(nxz.dot(nxz)).max(0.0001).sqrt(), nxz.y));
  // Add the slope of the procedural detail relief (same function as the vertex shader).
  const rocky = smoothstep(0.12, 0.45, nxz.length());
  const de = 0.12;
  // Only near the camera, where the vertex shader adds the same relief (it fades by 600).
  const camD = positionWorld.distance(cameraPosition);
  const dd = Fn(() => {
    const v = vec2(0).toVar();
    If(camD.lessThan(620), () => {
      const d0 = detailHeight(p, rocky, nxz);
      v.assign(vec2(detailHeight(p.add(vec2(de, 0)), rocky, nxz).sub(d0), detailHeight(p.add(vec2(0, de)), rocky, nxz).sub(d0)));
    });
    return v;
  })().mul(float(1).sub(smoothstep(250, 600, camD)));
  const n = normalize(n0.add(vec3(dd.x.negate().div(de), 0, dd.y.negate().div(de)).mul(0.6)));
  const hM = sampler.heightM(p);
  const slope = float(1).sub(n.y);
  const masks = texture(atlas.masksTex, uvA), masks2 = texture(atlas.masks2Tex, uvA);
  // Pads under hero models lay grass over whatever the land was (see heroes.js).
  // Unwarped: the pad must match the levelled ground exactly.
  const padW = texture(atlas.padTex, p.div(vec2(atlas.sizeX, atlas.sizeZ)).add(0.5)).r;
  const unpad = float(1).sub(padW);
  const paint = mix(texture(atlas.paintTex, uvA).rgb, color(0xc2c96f), padW);
  const sdf = texture(atlas.sdfTex, uvA);
  const coast = sdf.r.mul(255).sub(128).div(4);
  const riverD = sdf.b.mul(255).div(16);

  const nL = mx_fractal_noise_float(p.mul(0.012), 3, 2, 0.5).mul(0.5).add(0.5);
  const nM = mx_noise_float(p.mul(0.09)).mul(0.5).add(0.5);
  const nF = mx_noise_float(p.mul(0.8)).mul(0.5).add(0.5);

  const L = {};
  for (const id of Object.keys(FALLBACK)) {
    L[id] = id === "rock-crag" || id === "cliff" ? triLayer(sets.arrays, sets.byId?.[id], id, positionWorld, n)
      : layer(sets.arrays, sets.byId?.[id], id, p);
  }
  // Bare rock reads mid-grey-brown under a strong sun, not white.
  for (const [id, k] of [["rock-crag", 0.72], ["cliff", 0.72], ["scree", 0.7], ["sand", 0.88]]) {
    L[id] = { ...L[id], albedo: L[id].albedo.mul(k) };
  }

  // ---- weights
  const forestW = clamp(masks.r.mul(1.25), 0, 1);
  const coniferW = float(1).sub(smoothstep(0.34, 0.45, paint.r));
  const farmW = clamp(masks.g.mul(1.1), 0, 1);
  const wetW = smoothstep(0.45, 0.85, masks.a);
  const builtW = masks2.r, burntW = masks2.g, barrenW = masks2.b, dryW = masks2.a;
  const steppeW = clamp(smoothstep(0.1, 0.22, paint.r.sub(paint.g.mul(0.9))).mul(0.8).add(dryW.mul(0.5)), 0, 1);
  // Slopes look ~9x steeper than they are (vertical exaggeration): low hills keep their
  // grass on all but the steepest faces; bare rock belongs to the high mountains.
  const rockT = mix(float(0.3), float(0.11), smoothstep(500, 1800, hM));
  const rockW = smoothstep(rockT, rockT.add(0.16), slope.add(nF.sub(0.5).mul(0.08))).mul(unpad);
  const cliffW = smoothstep(rockT.add(0.2), rockT.add(0.38), slope).mul(unpad);
  const screeW = smoothstep(0.06, 0.14, slope).mul(smoothstep(1300, 1900, hM)).mul(float(1).sub(rockW)).mul(unpad);
  // Summer snow caps only the highest peaks (snowline ~3400-3950 m), never steep faces.
  const snowW = smoothstep(3400, 3950, hM.add(nM.sub(0.5).mul(500)).add(masks.b.mul(120)))
    .mul(float(1).sub(smoothstep(0.24, 0.42, slope)));

  // Terrain curvature (precomputed): valleys concave, ridges convex, at two scales.
  const c1 = nc.b.sub(128 / 255).mul(255 / 60), c2 = nc.a.sub(128 / 255).mul(255 / 60);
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
  // Continent-scale hue drift: no two regions share exactly the same green.
  const nH = mx_fractal_noise_float(p.mul(0.0035), 3, 2, 0.5).mul(0.5).add(0.5);
  albedo = albedo.mul(mix(vec3(0.93, 1.02, 0.9), vec3(1.07, 0.98, 0.9), nH));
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
  if (clouds) {
    const cs = Fn(() => {
      const v = float(0).toVar();
      If(cloudUniforms.fade.greaterThan(0.01), () => { v.assign(clouds.shadowAt(positionWorld)); });
      return v;
    })();
    albedo = albedo.mul(float(1).sub(cs.mul(groundUniforms.cloudShadow)));
  }

  // Detail normal (aerial texture relief) on top of the eroded terrain normal.
  const tn = g.normal;
  const detail = float(0.55).mul(float(1).sub(waterW));
  // Canopy relief: lumpy crowns and dark gaps over forests, strongest when the trees themselves aren't drawn.
  const canopyN = vec2(mx_noise_float(p.mul(0.9)), mx_noise_float(p.mul(0.9).add(17.1))).mul(0.55).mul(forestW);
  const nW = normalize(n.add(vec3(tn.x, 0, tn.y.negate()).mul(detail)).add(vec3(canopyN.x, 0, canopyN.y)));

  // ---- the parchment map takes over when zoomed far out
  const far = groundUniforms.far;
  m.colorNode = albedo.mul(float(1).sub(far));
  const paper = Fn(() => {
    const v = vec3(0).toVar();
    If(far.greaterThan(0.001), () => { v.assign(paperColorNode(atlas, n, p)); });
    return v;
  })();
  m.emissiveNode = paper.mul(far);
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
