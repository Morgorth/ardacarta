// Loads one atlas date: layers, the high-resolution eroded terrain, catalogs.
import * as THREE from "three/webgpu";

export async function loadAtlas(atlasId, slug) {
  const base = `/atlas/${atlasId}/${slug}`;
  const [meta, terrainBuf, treesBuf, paintTex, sdfTex, masksTex, masks2Tex, biomePx] = await Promise.all([
    fetch(`${base}/meta.json`).then((r) => r.json()),
    fetch(`${base}/terrain.u16`).then((r) => r.arrayBuffer()),
    fetch(`${base}/trees.bin`).then((r) => r.arrayBuffer()),
    tex(`${base}/paint.png`, true), tex(`${base}/sdf.png`), tex(`${base}/m7-masks.png`), tex(`${base}/m7-masks2.png`),
    pixels(`${base}/m7-biome.png`),
  ]);
  const T = meta.terrain;
  const q = new Uint16Array(terrainBuf);
  const heightsM = new Float32Array(q.length);                    // metres, sea floor negative
  const k = (T.hmax - T.hmin) / 65535;
  for (let i = 0; i < q.length; i++) heightsM[i] = T.hmin + q[i] * k;
  const heightTex = new THREE.DataTexture(heightsM, T.width, T.height, THREE.RedFormat, THREE.FloatType);
  heightTex.minFilter = heightTex.magFilter = THREE.NearestFilter;
  heightTex.generateMipmaps = false;
  heightTex.needsUpdate = true;

  // Normals and curvature of the exaggerated relief, computed once on the CPU so the
  // ground shader needs a single texture read instead of ~50 height fetches.
  const normalCurvTex = (() => {
    const W = T.width, H = T.height, e = T.res_km, ex = meta.exaggeration / 1000;
    const out = new Uint8Array(W * H * 4);
    const hAt = (c, r) => Math.max(heightsM[Math.min(Math.max(r, 0), H - 1) * W + Math.min(Math.max(c, 0), W - 1)], 0) * ex;
    for (let r = 0; r < H; r++) {
      for (let c = 0; c < W; c++) {
        const h = hAt(c, r), hl = hAt(c - 1, r), hr = hAt(c + 1, r), hu = hAt(c, r - 1), hd = hAt(c, r + 1);
        let nx = hl - hr, ny = 2 * e, nz = hu - hd;
        const L = Math.hypot(nx, ny, nz); nx /= L; nz /= L;
        const c1 = (hl + hr + hu + hd - 4 * h) / e;
        const c2 = (hAt(c - 4, r) + hAt(c + 4, r) + hAt(c, r - 4) + hAt(c, r + 4) - 4 * h) / (4 * e);
        const k = (r * W + c) * 4;
        out[k] = (nx * 0.5 + 0.5) * 255; out[k + 1] = (nz * 0.5 + 0.5) * 255;
        out[k + 2] = Math.min(Math.max(c1 * 60 + 128, 0), 255); out[k + 3] = Math.min(Math.max(c2 * 60 + 128, 0), 255);
      }
    }
    const t = new THREE.DataTexture(out, W, H, THREE.RGBAFormat, THREE.UnsignedByteType);
    t.colorSpace = THREE.NoColorSpace;
    t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter;
    t.generateMipmaps = true; t.needsUpdate = true;
    return t;
  })();
  const [sizeX, sizeZ] = meta.size_km;
  const tW = T.width * T.res_km, tH = T.height * T.res_km;
  const EX = meta.exaggeration;

  /** Terrain height in scene units (km, vertically exaggerated) at (x, z) km. */
  function heightAt(x, z) {
    const c = Math.min(Math.max((x - T.offset_km[0] + tW / 2) / T.res_km - 0.5, 0), T.width - 1.001);
    const r = Math.min(Math.max((z - T.offset_km[1] + tH / 2) / T.res_km - 0.5, 0), T.height - 1.001);
    const c0 = Math.floor(c), r0 = Math.floor(r), fc = c - c0, fr = r - r0, i = r0 * T.width + c0;
    const h = (heightsM[i] * (1 - fc) + heightsM[i + 1] * fc) * (1 - fr)
      + (heightsM[i + T.width] * (1 - fc) + heightsM[i + T.width + 1] * fc) * fr;
    return Math.max(h, 0) / 1000 * EX;
  }
  /** Biome name at (x, z) km from the 1.2 km land-type map. */
  const biomeNames = meta.biomes || [];
  function biomeAt(x, z) {
    const c = Math.min(Math.max(Math.floor((x + sizeX / 2) / meta.res_km), 0), meta.width - 1);
    const r = Math.min(Math.max(Math.floor((z + sizeZ / 2) / meta.res_km), 0), meta.height - 1);
    return biomePx.data[(r * biomePx.width + c) * 4];
  }
  return {
    meta, base, heightTex, normalCurvTex, heightsM, heightAt, biomeAt, biomeNames, sizeX, sizeZ, EX,
    terrain: { ...T, sizeX: tW, sizeZ: tH },
    paintTex, sdfTex, masksTex, masks2Tex, trees: new Float32Array(treesBuf),
  };
}

export async function loadJSON(url, fallback = null) {
  try {
    const r = await fetch(url);
    return r.ok ? await r.json() : fallback;
  } catch { return fallback; }
}

export async function tex(url, srgb = false, repeat = false) {
  const bmp = await createImageBitmap(await fetch(url).then((r) => r.blob()),
    { colorSpaceConversion: "none", premultiplyAlpha: "none" });
  const t = new THREE.Texture(bmp);
  t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace;
  t.flipY = false;
  t.generateMipmaps = true;
  t.minFilter = THREE.LinearMipmapLinearFilter;
  t.magFilter = THREE.LinearFilter;
  t.anisotropy = 8;
  if (repeat) t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.needsUpdate = true;
  return t;
}

async function pixels(url) {
  const bmp = await createImageBitmap(await fetch(url).then((r) => r.blob()), { colorSpaceConversion: "none", premultiplyAlpha: "none" });
  const cv = new OffscreenCanvas(bmp.width, bmp.height);
  const ctx = cv.getContext("2d", { willReadFrequently: true });
  ctx.drawImage(bmp, 0, 0);
  return { width: bmp.width, height: bmp.height, data: ctx.getImageData(0, 0, bmp.width, bmp.height).data };
}
