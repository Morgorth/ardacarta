// Loads one atlas date: layers, the high-resolution eroded terrain, catalogs.
import * as THREE from "three/webgpu";
import { fetchBuffer, fetchCounted, forgetBuffer, packedEntry } from "../packed.js";
import { step, breathe } from "./progress.js";
import { lap } from "./timing.js";

/** A binary layer, joined back together when the site build split it into parts
 *  (meta.parts[name] = count; static hosts cap file size, see scripts/stage-site.mjs). */
async function fetchMaybeSplit(base, name, meta) {
  const n = meta.parts?.[name];
  if (!n) return fetchCounted(`${base}/${name}`).then((r) => r.arrayBuffer());
  const parts = await Promise.all(Array.from({ length: n }, (_, i) =>
    fetchCounted(`${base}/${name}.part${i}`).then((r) => {
      if (!r.ok) throw new Error(`${base}/${name}.part${i}: HTTP ${r.status}`);
      return r.arrayBuffer();
    })));
  const out = new Uint8Array(parts.reduce((s, p) => s + p.byteLength, 0));
  let at = 0;
  for (const p of parts) { out.set(new Uint8Array(p), at); at += p.byteLength; }
  return out.buffer;
}

/** `padsFor(meta)` may return level pads [{x, z, rIn, rOut}] (km) to flatten under hero models. */
/** `terrainStride` 2 keeps a quarter of the terrain's samples (each the mean of four): the "low" tier's terrain, 27 MB
 * of heights instead of 108 (quality.js). */
// `halfMaps`: the painted colour map and the land masks decoded at half size (the "low" tier: 81 MB less GPU memory;
// the coast field stays whole, the coasts and lakes are read from it, but for the widest sheet: see below).
export async function loadAtlas(atlasId, slug, padsFor = null, { terrainStride = 1, onMeta = null, halfMaps = false } = {}) {
  const base = `/atlas/${atlasId}/${slug}`;
  const metaReady = fetch(`${base}/meta.json`).then((r) => r.json());
  if (onMeta) metaReady.then(onMeta).catch(() => {});          // (e.g. start fetching the models it places)
  // (the "low" tier fetches the site's half-size copy where there is one: a quarter of the bytes, the same heights it
  // would make from the whole file)
  const halfUrl = `${base}/terrain-half.u16`, fullUrl = `${base}/terrain.u16`;
  const halfReady = terrainStride === 2 ? packedEntry(halfUrl) : Promise.resolve(null);
  let fetchedHalf = false;
  // (the terrain and the coast field are the largest files: their downloads start at once, not after meta.json, which
  // on the widest sheet is half a megabyte and held them back by a second or more on a first visit)
  const [meta, terrainBuf, treesBuf, paintTex, sdfTex, masksTex, masks2Tex, biomePx] = await Promise.all([
    metaReady,
    // (packed on the site: about a third of its size; split into parts where a host caps file size)
    halfReady.then((half) => {
      fetchedHalf = !!half;
      return half ? fetchBuffer(halfUrl) : fetchBuffer(fullUrl, () => metaReady.then((m) => fetchMaybeSplit(base, "terrain.u16", m)));
    }),
    // (packed on the site, its columns' bytes shuffled: half its size)
    fetchBuffer(`${base}/trees.bin`),
    tex(`${base}/paint.png`, true, false, halfMaps),
    // (a sheet as wide as Aman and Middle-earth together: the coast field too at half size on the "low" tier, 78 MB whole)
    tex(`${base}/sdf.png`, false, false, halfMaps ? metaReady.then((m) => m.width * m.height > 12e6) : false),
    tex(`${base}/m7-masks.png`, false, false, halfMaps),
    tex(`${base}/m7-masks2.png`, false, false, halfMaps),
    redPixels(`${base}/m7-biome.png`),
  ]);
  lap("atlas fetched", true);
  forgetBuffer(fetchedHalf ? halfUrl : fullUrl);
  forgetBuffer(`${base}/trees.bin`);
  step("land");
  await breathe();
  let T = meta.terrain;
  let q = new Uint16Array(terrainBuf);
  if (terrainStride === 2) {
    const W = T.width, w2 = W >> 1, h2 = T.height >> 1, half = fetchedHalf ? q : new Uint16Array(w2 * h2);
    if (!fetchedHalf) for (let r = 0; r < h2; r++) for (let c = 0; c < w2; c++) {
      const a = 2 * r * W + 2 * c;
      half[r * w2 + c] = (q[a] + q[a + 1] + q[a + W] + q[a + W + 1] + 2) >> 2;
    }
    if (half.length !== w2 * h2) throw new Error(`terrain-half: ${half.length} heights, expected ${w2 * h2}`);
    // (the same west and north edges: the cells' centres fall half a coarse cell in, as before half a fine one)
    const res = T.res_km * 2, x0 = T.offset_km[0] - (W * T.res_km) / 2, z0 = T.offset_km[1] - (T.height * T.res_km) / 2;
    T = { ...T, width: w2, height: h2, res_km: res, offset_km: [x0 + (w2 * res) / 2, z0 + (h2 * res) / 2] };
    q = half;
  }
  const heightsM = new Float32Array(q.length);                    // metres, sea floor negative
  const k = (T.hmax - T.hmin) / 65535;
  for (let i = 0; i < q.length; i++) heightsM[i] = T.hmin + q[i] * k;
  lap("heights to float", true);
  const pads = padsFor ? padsFor(meta) : [];
  lap("pads", true);
  // (landforms keep off the map's lakes and sea: their surface is the ground's own water colour)
  const wetNames = new Set(["lake", "ocean"]);
  const wetAt = (x, z) => {
    const c = Math.min(Math.max(Math.floor((x + meta.size_km[0] / 2) / meta.res_km), 0), meta.width - 1);
    const r = Math.min(Math.max(Math.floor((z + meta.size_km[1] / 2) / meta.res_km), 0), meta.height - 1);
    return wetNames.has((meta.biomes || [])[biomePx.data[r * biomePx.width + c]]);
  };
  levelPads(heightsM, T, pads, meta.exaggeration, wetAt, meta.rivers || []);
  lap("level pads", true);
  const padTex = padGroundTexture(meta, pads, halfMaps);
  releaseAfterUpload(padTex);
  const realm = realmTexture(meta);
  lap("pad texture", true);
  const heightTex = new THREE.DataTexture(heightsM, T.width, T.height, THREE.RedFormat, THREE.FloatType);
  heightTex.minFilter = heightTex.magFilter = THREE.NearestFilter;
  heightTex.generateMipmaps = false;
  heightTex.needsUpdate = true;

  // Normals and curvature of the exaggerated relief: filled by normals.js once the heights are final (after the
  // coasts are fitted), in workers.
  const normalCurvTex = new THREE.DataTexture(new Uint8Array(T.width * T.height * 4), T.width, T.height, THREE.RGBAFormat, THREE.UnsignedByteType);
  normalCurvTex.colorSpace = THREE.NoColorSpace;
  normalCurvTex.minFilter = THREE.LinearMipmapLinearFilter; normalCurvTex.magFilter = THREE.LinearFilter;
  normalCurvTex.generateMipmaps = true;
  releaseAfterUpload(normalCurvTex);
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
    return biomePx.data[r * biomePx.width + c];
  }
  return {
    meta, base, heightTex, normalCurvTex, padTex, heightsM, heightAt, biomeAt, biomeNames, sizeX, sizeZ, EX,
    biomeGrid: biomePx,                       // (the land-type map itself, one byte a cell: the type, for whole-map scans)
    realmTex: realm?.tex ?? null,             // (Mordor, Gorgoroth, Nurn: see realmTexture)
    realmAt: realm?.at ?? (() => 0),
    realmNearAt: realm?.nearAt ?? (() => 0),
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
        // (outside what the piece draws, the ground in and beside a river's channel is never raised)
        if (level > h[i] && d > p.R * (p.riverCore ?? 1) && rdist.has(i)) {
          const u = Math.min(Math.max((rdist.get(i) - 0.4) / (RIV - 0.4), 0), 1);
          w *= u * u * (3 - 2 * u);
        }
        if (h[i] > 0) h[i] = h[i] * (1 - w) + level * w;
      }
    }
  }
  // Landforms laid over a levelled pad (p.over): a piece's own hill raised in the terrain on its flat ground, to the
  // piece's own shape, so its houses stand on the map's land (Bree-hill).
  for (const p of pads) {
    const lf = p.over?.(sample);
    if (!lf) continue;
    const [bx0, bz0, bx1, bz1] = lf.box;
    for (let r = Math.max(0, Math.floor((bz0 - z0) / res)); r <= Math.min(H - 1, Math.ceil((bz1 - z0) / res)); r++) {
      for (let c = Math.max(0, Math.floor((bx0 - x0) / res)); c <= Math.min(W - 1, Math.ceil((bx1 - x0) / res)); c++) {
        const i = r * W + c;
        if (h[i] > 0) h[i] = lf.fn(x0 + (c + 0.5) * res, z0 + (r + 0.5) * res, h[i]);
      }
    }
  }
}

/** The lands drawn with a look of their own, from the outlines the pipeline writes (meta.outlines: polygons in km):
 * an RGBA8 map on the 1.2 km land grid, soft-edged (blurred ~11 km): R all of Mordor within its mountains, G the cinder
 * plain of Gorgoroth, B the slave-fields of Nurn, A Mordor blurred wide (~35 km), reaching up its mountains (the Ash
 * Mountains, the Mountains of Shadow). `at(x, z)`: Mordor's share at a point (0..1); `nearAt`: the wide one. */
function realmTexture(meta) {
  const O = meta.outlines;
  if (!O || typeof OffscreenCanvas === "undefined") return null;
  // (at half the land grid, 2.4 km: every edge is blurred over 11 km or more, and the four blurs of the whole map took
  // ~1.2 s of the page's thread at full size)
  const W = Math.ceil(meta.width / 2), H = Math.ceil(meta.height / 2), res = meta.res_km * 2, [sx, sz] = meta.size_km;
  const out = new Uint8Array(W * H * 4);
  // (drawn and blurred only over the outlines' box and the widest blur's reach, three times its 14 px: on the widest
  // sheet the four blurs of the whole map took 0.7 s of the opening for a land that fills a corner of it)
  let bx0 = Infinity, by0 = Infinity, bx1 = -Infinity, by1 = -Infinity;
  for (const key of Object.keys(O)) for (const poly of O[key]) for (const [x, z] of poly) {
    const px = (x + sx / 2) / res, py = (z + sz / 2) / res;
    bx0 = Math.min(bx0, px); by0 = Math.min(by0, py); bx1 = Math.max(bx1, px); by1 = Math.max(by1, py);
  }
  if (!(bx1 >= bx0)) return null;
  const M = 48;
  bx0 = Math.max(0, Math.floor(bx0) - M); by0 = Math.max(0, Math.floor(by0) - M);
  bx1 = Math.min(W, Math.ceil(bx1) + M); by1 = Math.min(H, Math.ceil(by1) + M);
  const BW = bx1 - bx0, BH = by1 - by0;
  if (BW <= 0 || BH <= 0) return null;
  const cv = new OffscreenCanvas(BW, BH), ctx = cv.getContext("2d", { willReadFrequently: true });
  ["mordor", "gorgoroth", "nurn", "mordor"].forEach((key, ch) => {
    if (!O[key]) return;
    ctx.clearRect(0, 0, BW, BH);
    ctx.filter = ch === 3 ? "blur(14px)" : "blur(4.5px)";
    ctx.fillStyle = "#fff";
    for (const poly of O[key]) {
      ctx.beginPath();
      poly.forEach(([x, z], i) => { const px = (x + sx / 2) / res - bx0, py = (z + sz / 2) / res - by0; if (i) ctx.lineTo(px, py); else ctx.moveTo(px, py); });
      ctx.closePath();
      ctx.fill();
    }
    const a = ctx.getImageData(0, 0, BW, BH).data;
    for (let r = 0; r < BH; r++) for (let c = 0; c < BW; c++) out[((r + by0) * W + c + bx0) * 4 + ch] = a[(r * BW + c) * 4 + 3];
  });
  const mordor = new Uint8Array(W * H), near = new Uint8Array(W * H);
  for (let i = 0; i < W * H; i++) { mordor[i] = out[i * 4]; near[i] = out[i * 4 + 3]; }
  const t = new THREE.DataTexture(out, W, H, THREE.RGBAFormat, THREE.UnsignedByteType);
  t.colorSpace = THREE.NoColorSpace;
  t.minFilter = t.magFilter = THREE.LinearFilter;
  t.generateMipmaps = false;
  t.needsUpdate = true;
  releaseAfterUpload(t);
  const cell = (x, z) => Math.min(Math.max(Math.floor((z + sz / 2) / res), 0), H - 1) * W + Math.min(Math.max(Math.floor((x + sx / 2) / res), 0), W - 1);
  return { tex: t, at: (x, z) => mordor[cell(x, z)] / 255, nearAt: (x, z) => near[cell(x, z)] / 255 };
}

/** RGBA8 map on the 1.2 km land grid: how much a pad lays grass over the painted land (R), how much it
 * blights it (G: the drained, deathly ground of Morgul Vale and the like), and how much it lays the
 * ash of Mordor (B: the ash texture of Gorgoroth, for plains of ash the data paints like steppe). */
// `half` (the "low" tier): at half the grid, each cell the most of its four (a small pad still lays its ground). The map
// is mostly empty, and whole it was the largest texture of the widest sheet (87 MB).
function padGroundTexture(meta, pads, half = false) {
  const k = half ? 2 : 1;
  const W = Math.ceil(meta.width / k), H = Math.ceil(meta.height / k), res = meta.res_km * k;
  const [sx, sz] = meta.size_km, sub = half ? [0.25, 0.75] : [0.5];
  const out = new Uint8Array(W * H * 4);
  for (const p of pads) {
    const ch = p.ground === "grass" ? 0 : p.ground === "blight" ? 1 : p.ground === "ash" ? 2 : -1;
    if (ch < 0) continue;
    const r1 = p.rOut * 0.95, r0 = p.rIn, rb = r1 * 1.45;   // (rb: the ragged margin's reach)
    const c0 = Math.max(0, Math.floor((p.x - rb + sx / 2) / res)), c1 = Math.min(W - 1, Math.ceil((p.x + rb + sx / 2) / res));
    const q0 = Math.max(0, Math.floor((p.z - rb + sz / 2) / res)), q1 = Math.min(H - 1, Math.ceil((p.z + rb + sz / 2) / res));
    for (let r = q0; r <= q1; r++) for (let c = c0; c <= c1; c++) for (const fr of sub) for (const fc of sub) {
      const dx = -sx / 2 + (c + fc) * res - p.x, dz = -sz / 2 + (r + fr) * res - p.z;
      const d = p.across && p.front
        ? Math.hypot((dx * p.front[0] + dz * p.front[1]), (-dx * p.front[1] + dz * p.front[0]) / p.across)
        : Math.hypot(dx, dz);
      const i = (r * W + c) * 4 + ch;
      // (the margin's wobble lies between 1 and 1.37: beyond r1 × 1.37 nothing is laid, within r0 all of it; only the
      // ring between needs the angle and its sines, most of the opening's 0.8 s here)
      if (r1 > r0 && d >= r1 * 1.37) continue;
      if (r1 > r0 && d <= r0) { out[i] = 255; continue; }
      // (a ragged margin, the laid ground reaching out in bays and tongues, not a drawn disc)
      const a = Math.atan2(dz, dx), k = p.x * 0.53 + p.z * 0.29;
      const wob = 1 + Math.max(0, 0.16 + 0.1 * Math.sin(3 * a + k) + 0.07 * Math.sin(5 * a + 1.9 * k) + 0.04 * Math.sin(8 * a + 2.6 * k));
      const t = Math.min(Math.max((d / wob - r0) / (r1 - r0), 0), 1);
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

// (`half` may be a promise: the file is fetched at once, and decoded at the size it settles on)
export async function tex(url, srgb = false, repeat = false, half = false) {
  const [blob, halved] = await Promise.all([fetchCounted(url).then((r) => r.blob()), half]);
  let bmp = await createImageBitmap(blob, { colorSpaceConversion: "none", premultiplyAlpha: "none" });
  if (halved) {
    // (decoded again from the file at half size: resizing the decoded bitmap could premultiply the alpha, and the
    // masks keep data in it)
    const w = bmp.width >> 1, h = bmp.height >> 1;
    bmp.close();
    bmp = await createImageBitmap(blob, { colorSpaceConversion: "none", premultiplyAlpha: "none", resizeWidth: w, resizeHeight: h,
      resizeQuality: "medium" });
  }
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

/** An image's red channel, one byte a pixel (the land-type map: kept whole as RGBA it was 87 MB of the page on the
 * widest sheet, three quarters of it never read). */
async function redPixels(url) {
  const bmp = await createImageBitmap(await fetchCounted(url).then((r) => r.blob()), { colorSpaceConversion: "none", premultiplyAlpha: "none" });
  const W = bmp.width, H = bmp.height, out = new Uint8Array(W * H);
  const cv = new OffscreenCanvas(W, Math.min(H, 512));
  const ctx = cv.getContext("2d", { willReadFrequently: true });
  for (let y0 = 0; y0 < H; y0 += 512) {                   // (in bands: never the whole RGBA copy at once)
    const h = Math.min(512, H - y0);
    ctx.clearRect(0, 0, W, h);
    ctx.drawImage(bmp, 0, y0, W, h, 0, 0, W, h);
    const d = ctx.getImageData(0, 0, W, h).data;
    for (let i = 0, o = y0 * W, n = W * h; i < n; i++) out[o + i] = d[i * 4];
  }
  bmp.close();
  return { width: W, height: H, data: out };
}

/** Let go of a data texture's CPU copy once it is on the GPU (only for textures never updated again: three.js would
 * need the data for another upload). The terrain's normals and the ground's texture sets are ~220 MB of the page. */
export function releaseAfterUpload(t) {
  t.onUpdate = () => { t.onUpdate = null; if (t.image) t.image.data = null; };
}
