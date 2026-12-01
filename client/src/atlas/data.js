// Loads one atlas date: layers, the high-resolution eroded terrain, catalogs.
import * as THREE from "three/webgpu";
import { fetchBuffer } from "../packed.js";

/** A binary layer, joined back together when the site build split it into parts
 *  (meta.parts[name] = count; static hosts cap file size, see scripts/stage-site.mjs). */
async function fetchMaybeSplit(base, name, meta) {
  const n = meta.parts?.[name];
  if (!n) return fetch(`${base}/${name}`).then((r) => r.arrayBuffer());
  const parts = await Promise.all(Array.from({ length: n }, (_, i) =>
    fetch(`${base}/${name}.part${i}`).then((r) => {
      if (!r.ok) throw new Error(`${base}/${name}.part${i}: HTTP ${r.status}`);
      return r.arrayBuffer();
    })));
  const out = new Uint8Array(parts.reduce((s, p) => s + p.byteLength, 0));
  let at = 0;
  for (const p of parts) { out.set(new Uint8Array(p), at); at += p.byteLength; }
  return out.buffer;
}

/** `padsFor(meta)` may return level pads [{x, z, rIn, rOut}] (km) to flatten under hero models. */
export async function loadAtlas(atlasId, slug, padsFor = null) {
  const base = `/atlas/${atlasId}/${slug}`;
  const metaReady = fetch(`${base}/meta.json`).then((r) => r.json());
  const [meta, terrainBuf, treesBuf, paintTex, sdfTex, masksTex, masks2Tex, biomePx] = await Promise.all([
    metaReady,
    // (packed on the site: about 45% of its size; split into parts where a host caps file size)
    metaReady.then((m) => fetchBuffer(`${base}/terrain.u16`, () => fetchMaybeSplit(base, "terrain.u16", m))),
    fetch(`${base}/trees.bin`).then((r) => r.arrayBuffer()),
    tex(`${base}/paint.png`, true), tex(`${base}/sdf.png`), tex(`${base}/m7-masks.png`), tex(`${base}/m7-masks2.png`),
    pixels(`${base}/m7-biome.png`),
  ]);
  const T = meta.terrain;
  const q = new Uint16Array(terrainBuf);
  const heightsM = new Float32Array(q.length);                    // metres, sea floor negative
  const k = (T.hmax - T.hmin) / 65535;
  for (let i = 0; i < q.length; i++) heightsM[i] = T.hmin + q[i] * k;
  const pads = padsFor ? padsFor(meta) : [];
  // (landforms keep off the map's lakes and sea: their surface is the ground's own water colour)
  const wetNames = new Set(["lake", "ocean"]);
  const wetAt = (x, z) => {
    const c = Math.min(Math.max(Math.floor((x + meta.size_km[0] / 2) / meta.res_km), 0), meta.width - 1);
    const r = Math.min(Math.max(Math.floor((z + meta.size_km[1] / 2) / meta.res_km), 0), meta.height - 1);
    return wetNames.has((meta.biomes || [])[biomePx.data[(r * biomePx.width + c) * 4]]);
  };
  levelPads(heightsM, T, pads, meta.exaggeration, wetAt, meta.rivers || []);
  const padTex = padGroundTexture(meta, pads);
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
    meta, base, heightTex, normalCurvTex, padTex, heightsM, heightAt, biomeAt, biomeNames, sizeX, sizeZ, EX,
    terrain: { ...T, sizeX: tW, sizeZ: tH },
    paintTex, sdfTex, masksTex, masks2Tex, trees: new Float32Array(treesBuf),
  };
}

/**
 * Level the terrain under hero models that carry their own landform: flat at the
 * height of the hero's centre inside rIn, blending smoothly back to the land by rOut.
 */
function levelPads(h, T, pads, EXAG = 9, wetAt = () => false, rivers = []) {
  const W = T.width, H = T.height, res = T.res_km;
  const x0 = T.offset_km[0] - (W * res) / 2, z0 = T.offset_km[1] - (H * res) / 2;
  // How far each cell near a pad lies from a river's course (km, up to RIV): a pad's shoulder never fills a
  // river's channel, or the river runs buried under the raised ground (the Snowbourn under Edoras's pad).
  const RIV = 1.8, rdist = new Map();
  const lev = pads.filter((p) => p.level !== false);
  for (const rv of rivers) {
    const P = rv.points;
    for (let k = 0; k < P.length - 1; k++) {
      const [ax, az] = P[k], [bx, bz] = P[k + 1];
      const n = Math.max(1, Math.ceil(Math.hypot(bx - ax, bz - az) / (res * 0.5)));
      for (let j = 0; j <= n; j++) {
        const x = ax + (bx - ax) * j / n, z = az + (bz - az) * j / n;
        if (!lev.some((p) => Math.abs(x - p.x) < p.rOut + RIV && Math.abs(z - p.z) < p.rOut + RIV)) continue;
        const cc = (x - x0) / res - 0.5, rr = (z - z0) / res - 0.5, m = Math.ceil(RIV / res);
        for (let r = Math.max(0, Math.round(rr) - m); r <= Math.min(H - 1, Math.round(rr) + m); r++) {
          for (let c = Math.max(0, Math.round(cc) - m); c <= Math.min(W - 1, Math.round(cc) + m); c++) {
            const d = Math.hypot((c - cc) * res, (r - rr) * res);
            if (d < RIV && d < (rdist.get(r * W + c) ?? RIV)) rdist.set(r * W + c, d);
          }
        }
      }
    }
  }
  const sample = (x, z) => {
    const c = Math.min(Math.max((x - x0) / res - 0.5, 0), W - 1.001), r = Math.min(Math.max((z - z0) / res - 0.5, 0), H - 1.001);
    const c0 = Math.floor(c), r0 = Math.floor(r), fc = c - c0, fr = r - r0, i = r0 * W + c0;
    return (h[i] * (1 - fc) + h[i + 1] * fc) * (1 - fr) + (h[i + W] * (1 - fc) + h[i + W + 1] * fc) * fr;
  };
  // Landforms first (heights in metres): the levelling then works on the land they shape.
  for (const p of pads) {
    const lf = p.shape?.(sample, wetAt);
    if (!lf) continue;
    const [bx0, bz0, bx1, bz1] = lf.box;
    for (let r = Math.max(0, Math.floor((bz0 - z0) / res)); r <= Math.min(H - 1, Math.ceil((bz1 - z0) / res)); r++) {
      for (let c = Math.max(0, Math.floor((bx0 - x0) / res)); c <= Math.min(W - 1, Math.ceil((bx1 - x0) / res)); c++) {
        const i = r * W + c;
        if (h[i] > 0) h[i] = lf.fn(x0 + (c + 0.5) * res, z0 + (r + 0.5) * res, h[i]);
      }
    }
  }
  for (const p of pads) {
    if (p.level === false) continue;                // ground-only pads
    const level0 = sample(p.x, p.z);
    if (!(level0 > 0)) continue;                    // never level the sea
    const level = Math.max(1, level0 - (p.sink || 0) * 1000 / EXAG);   // sunk heroes sit in a hollow
    const c0 = Math.max(0, Math.floor((p.x - p.rOut - x0) / res)), c1 = Math.min(W - 1, Math.ceil((p.x + p.rOut - x0) / res));
    const r0 = Math.max(0, Math.floor((p.z - p.rOut - z0) / res)), r1 = Math.min(H - 1, Math.ceil((p.z + p.rOut - z0) / res));
    for (let r = r0; r <= r1; r++) {
      for (let c = c0; c <= c1; c++) {
        const dx = x0 + (c + 0.5) * res - p.x, dz = z0 + (r + 0.5) * res - p.z;
        // A valley-shaped pad (p.across < 1): narrower across the piece's front axis than along it.
        const d = p.across && p.front
          ? Math.hypot((dx * p.front[0] + dz * p.front[1]), (-dx * p.front[1] + dz * p.front[0]) / p.across)
          : Math.hypot(dx, dz);
        if (d >= p.rOut) continue;
        const t = Math.min(Math.max((d - p.rIn) / (p.rOut - p.rIn), 0), 1);
        let w = 1 - t * t * (3 - 2 * t);
        if (p.front) {                              // only in front of a hero set into a slope
          const fw = (x0 + (c + 0.5) * res - p.x) * p.front[0] + (z0 + (r + 0.5) * res - p.z) * p.front[1];
          const u = Math.min(Math.max((fw + (p.behind ?? 0.62) * p.R) / (0.3 * p.R), 0), 1);   // reach just behind the cliff face
          w *= u * u * (3 - 2 * u);
        }
        if (p.back) {                               // only behind the front edge (the land in front left as it is)
          const fw = (x0 + (c + 0.5) * res - p.x) * p.back[0] + (z0 + (r + 0.5) * res - p.z) * p.back[1];
          const u = Math.min(Math.max((fw - p.back[2]) / (p.back[3] - p.back[2]), 0), 1);
          w *= 1 - u * u * (3 - 2 * u);
        }
        const i = r * W + c;
        // (outside the piece's own plate, the ground in and beside a river's channel is never raised)
        if (level > h[i] && d > p.R && rdist.has(i)) {
          const u = Math.min(Math.max((rdist.get(i) - 0.4) / (RIV - 0.4), 0), 1);
          w *= u * u * (3 - 2 * u);
        }
        if (h[i] > 0) h[i] = h[i] * (1 - w) + level * w;
      }
    }
  }
}

/** RGBA8 map on the 1.2 km land grid: how much a pad lays grass over the painted land (R), how much it
 * blights it (G: the drained, deathly ground of Morgul Vale and the like), and how much it lays the
 * ash of Mordor (B: the ash texture of Gorgoroth, for plains of ash the data paints like steppe). */
function padGroundTexture(meta, pads) {
  const W = meta.width, H = meta.height, res = meta.res_km, [sx, sz] = meta.size_km;
  const out = new Uint8Array(W * H * 4);
  for (const p of pads) {
    const ch = p.ground === "grass" ? 0 : p.ground === "blight" ? 1 : p.ground === "ash" ? 2 : -1;
    if (ch < 0) continue;
    const r1 = p.rOut * 0.95, r0 = p.rIn, rb = r1 * 1.45;   // (rb: the ragged margin's reach)
    const c0 = Math.max(0, Math.floor((p.x - rb + sx / 2) / res)), c1 = Math.min(W - 1, Math.ceil((p.x + rb + sx / 2) / res));
    const q0 = Math.max(0, Math.floor((p.z - rb + sz / 2) / res)), q1 = Math.min(H - 1, Math.ceil((p.z + rb + sz / 2) / res));
    for (let r = q0; r <= q1; r++) for (let c = c0; c <= c1; c++) {
      const dx = -sx / 2 + (c + 0.5) * res - p.x, dz = -sz / 2 + (r + 0.5) * res - p.z;
      const d = p.across && p.front
        ? Math.hypot((dx * p.front[0] + dz * p.front[1]), (-dx * p.front[1] + dz * p.front[0]) / p.across)
        : Math.hypot(dx, dz);
      // (a ragged margin, the laid ground reaching out in bays and tongues, not a drawn disc)
      const a = Math.atan2(dz, dx), k = p.x * 0.53 + p.z * 0.29;
      const wob = 1 + Math.max(0, 0.16 + 0.1 * Math.sin(3 * a + k) + 0.07 * Math.sin(5 * a + 1.9 * k) + 0.04 * Math.sin(8 * a + 2.6 * k));
      const t = Math.min(Math.max((d / wob - r0) / (r1 - r0), 0), 1);
      const i = (r * W + c) * 4 + ch;
      out[i] = Math.max(out[i], Math.round(255 * (1 - t * t * (3 - 2 * t))));
    }
  }
  const t = new THREE.DataTexture(out, W, H, THREE.RGBAFormat, THREE.UnsignedByteType);
  t.colorSpace = THREE.NoColorSpace;
  t.minFilter = t.magFilter = THREE.LinearFilter;
  t.generateMipmaps = false;
  t.needsUpdate = true;
  return t;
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
