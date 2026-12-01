// Photo-scanned CC0 ground textures (ambientCG, Poly Haven) for close views in a
// 3D region, packed into two texture arrays: albedo+roughness, and normal(xy)+AO.
import * as THREE from "three/webgpu";
import { texture, vec2, vec3, float, mix, smoothstep, fwidth, abs, normalize, mx_noise_float, pow } from "three/tsl";
import { assetUrl } from "./asset-urls.js";

const S = 1024;

export async function loadGroundKit() {
  const catalogUrl = assetUrl("textures/ground/catalog.json");
  let catalog = [];
  try { const r = catalogUrl && await fetch(catalogUrl); if (r?.ok) catalog = await r.json(); } catch { /* none */ }
  if (!catalog.length) return null;
  const n = catalog.length;
  const alb = new Uint8Array(S * S * 4 * n), nrm = new Uint8Array(S * S * 4 * n);
  const cv = new OffscreenCanvas(S, S), ctx = cv.getContext("2d", { willReadFrequently: true });
  const read = async (name) => {
    const url = name && assetUrl(`textures/ground/${name}`);
    if (!url) return null;
    const bmp = await createImageBitmap(await fetch(url).then((r) => r.blob()),
      { colorSpaceConversion: "none", premultiplyAlpha: "none", resizeWidth: S, resizeHeight: S, resizeQuality: "high" });
    ctx.clearRect(0, 0, S, S);
    ctx.drawImage(bmp, 0, 0);
    return ctx.getImageData(0, 0, S, S).data;
  };
  const byId = {};
  for (const [i, e] of catalog.entries()) {
    const [a, r, nn, ao] = await Promise.all([read(e.albedo), read(e.rough), read(e.normal), read(e.ao)]);
    const o = i * S * S * 4;
    for (let k = 0; k < S * S; k++) {
      alb[o + k * 4] = a[k * 4]; alb[o + k * 4 + 1] = a[k * 4 + 1]; alb[o + k * 4 + 2] = a[k * 4 + 2];
      alb[o + k * 4 + 3] = r ? r[k * 4] : 230;
      nrm[o + k * 4] = nn[k * 4]; nrm[o + k * 4 + 1] = nn[k * 4 + 1];
      nrm[o + k * 4 + 2] = ao ? ao[k * 4] : 255; nrm[o + k * 4 + 3] = 255;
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
  return { byId, albedo: mk(alb, true), normal: mk(nrm, false) };
}

/**
 * Sample one ground set at world position p (metres, xz) with fine and coarse scales
 * that fade to the set's average colour with distance. Returns albedo, roughness,
 * a tangent-space normal (xy) and AO.
 */
export function groundLayer(kit, id, p, opts = {}) {
  const e = kit?.byId[id];
  if (!e) return null;
  const li = e.layer;
  const t = (e.tile_m || 2) * (opts.scale ?? 2.2);
  const uv1 = p.div(t);
  const rp = vec2(p.x.mul(0.8).sub(p.y.mul(0.6)), p.x.mul(0.6).add(p.y.mul(0.8)));
  const uv2 = rp.div(t * 9.0).add(0.31);
  const a1 = texture(kit.albedo, uv1).depth(li), a2 = texture(kit.albedo, uv2).depth(li);
  const avg = texture(kit.albedo, uv1).depth(li).level(12);
  const n1 = texture(kit.normal, uv1).depth(li);
  const tpp = fwidth(p.x).mul(S / t);
  const fineW = float(1).sub(smoothstep(0.7, 2.6, tpp));
  const macroW = float(1).sub(smoothstep(0.7, 2.6, tpp.div(9.0)));
  const breakup = mx_noise_float(p.mul(0.4 / t)).mul(0.5).add(0.5);
  const detail = mix(a1.rgb, a2.rgb, smoothstep(0.35, 0.75, breakup).mul(0.4));
  return {
    albedo: mix(avg.rgb, mix(a2.rgb, detail, fineW), macroW),
    rough: mix(avg.a, a1.a, fineW),
    normal: vec2(n1.r.mul(2).sub(1), n1.g.mul(2).sub(1)).mul(fineW),
    ao: mix(float(1), n1.b, fineW.mul(0.85)),
  };
}

/** Triplanar sample for steep faces (cliffs), using the world normal n. */
export function groundTriplanar(kit, id, pw, n) {
  const e = kit?.byId[id];
  if (!e) return null;
  const w = pow(abs(n), vec3(4)).toVar();
  const ws = w.div(w.x.add(w.y).add(w.z));
  const X = groundLayer(kit, id, pw.zy), Y = groundLayer(kit, id, pw.xz), Z = groundLayer(kit, id, pw.xy);
  const blend = (k) => X[k].mul(ws.x).add(Y[k].mul(ws.y)).add(Z[k].mul(ws.z));
  return { albedo: blend("albedo"), rough: blend("rough"), normal: blend("normal"), ao: blend("ao") };
}
