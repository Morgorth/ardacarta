// Loads a region built by `python -m pipeline.region <id>` (served from /regions/<id>/<date>/).
import * as THREE from "three/webgpu";

export async function loadIndex(id) {
  return fetch(`/regions/${id}/index.json`).then((r) => r.json());
}

export async function loadRegion(id, slug) {
  const base = `/regions/${id}/${slug}`;
  const [meta, heightBuf, normalTex, maskTex, mask2Tex, veg] = await Promise.all([
    fetch(`${base}/meta.json`).then((r) => r.json()),
    fetch(`${base}/height.u16`).then((r) => r.arrayBuffer()),
    loadDataTexture(`${base}/normal.png`),
    loadDataTexture(`${base}/masks.png`),
    loadDataTexture(`${base}/masks2.png`),
    loadPixels(`${base}/veg.png`),
  ]);
  const W = meta.width, H = meta.height;
  const heights = decodeHeights(heightBuf, meta.hmin, meta.hmax);
  const sizeX = W * meta.res_m, sizeZ = H * meta.res_m;

  /** Bilinear terrain height at local (x, z) in metres. */
  function heightAt(x, z) {
    const c = Math.min(Math.max((x + sizeX / 2) / meta.res_m - 0.5, 0), W - 1.001);
    const r = Math.min(Math.max((z + sizeZ / 2) / meta.res_m - 0.5, 0), H - 1.001);
    const c0 = Math.floor(c), r0 = Math.floor(r), fc = c - c0, fr = r - r0;
    const i = r0 * W + c0;
    return (heights[i] * (1 - fc) + heights[i + 1] * fc) * (1 - fr)
      + (heights[i + W] * (1 - fc) + heights[i + W + 1] * fc) * fr;
  }
  /** Vegetation map sample at local (x, z): { biome, forest 0..1, wet 0..1 }. */
  function vegAt(x, z) {
    const c = Math.min(Math.max(Math.floor((x + sizeX / 2) / meta.res_m), 0), W - 1);
    const r = Math.min(Math.max(Math.floor((z + sizeZ / 2) / meta.res_m), 0), H - 1);
    const k = (r * W + c) * 4;
    return { biome: veg.data[k], forest: veg.data[k + 1] / 255, wet: veg.data[k + 2] / 255 };
  }
  /** Ground slope (0 flat .. 1 vertical) at local (x, z). */
  function slopeAt(x, z) {
    const d = meta.res_m;
    const gx = (heightAt(x + d, z) - heightAt(x - d, z)) / (2 * d);
    const gz = (heightAt(x, z + d) - heightAt(x, z - d)) / (2 * d);
    return 1 - 1 / Math.sqrt(1 + gx * gx + gz * gz);
  }

  const region = { id, slug, meta, heights, veg, heightAt, vegAt, slopeAt, sizeX, sizeZ, normalTex, maskTex, mask2Tex };
  if (meta.context) region.context = await loadContext(base, meta.context);
  return region;
}

function decodeHeights(buf, hmin, hmax) {
  const q = new Uint16Array(buf), out = new Float32Array(q.length);
  const k = (hmax - hmin) / 65535;
  for (let i = 0; i < q.length; i++) out[i] = hmin + q[i] * k;
  return out;
}

/** The lower-resolution land around the region, out to the horizon. */
async function loadContext(base, c) {
  const [buf, normalTex, maskTex, mask2Tex] = await Promise.all([
    fetch(`${base}/context-height.u16`).then((r) => r.arrayBuffer()),
    loadDataTexture(`${base}/context-normal.png`),
    loadDataTexture(`${base}/context-masks.png`),
    loadDataTexture(`${base}/context-masks2.png`),
  ]);
  return { ...c, heights: decodeHeights(buf, c.hmin, c.hmax), normalTex, maskTex, mask2Tex, sizeX: c.size_m[0], sizeZ: c.size_m[1] };
}

async function loadDataTexture(url) {
  const blob = await fetch(url).then((r) => r.blob());
  const bmp = await createImageBitmap(blob, { colorSpaceConversion: "none", premultiplyAlpha: "none", imageOrientation: "none" });
  const tex = new THREE.Texture(bmp);
  tex.colorSpace = THREE.NoColorSpace;   // data, not colour
  tex.flipY = false;                      // row 0 = north edge = v 0
  tex.wrapS = tex.wrapT = THREE.ClampToEdgeWrapping;
  tex.minFilter = THREE.LinearMipmapLinearFilter;
  tex.magFilter = THREE.LinearFilter;
  tex.generateMipmaps = true;
  tex.anisotropy = 8;
  tex.needsUpdate = true;
  return tex;
}

/** Decode an OPAQUE image to RGBA bytes on the CPU. */
async function loadPixels(url) {
  const blob = await fetch(url).then((r) => r.blob());
  const bmp = await createImageBitmap(blob, { colorSpaceConversion: "none", premultiplyAlpha: "none" });
  const cv = new OffscreenCanvas(bmp.width, bmp.height);
  const ctx = cv.getContext("2d", { willReadFrequently: true, colorSpace: "srgb" });
  ctx.drawImage(bmp, 0, 0);
  return { width: bmp.width, height: bmp.height, data: ctx.getImageData(0, 0, bmp.width, bmp.height).data };
}
