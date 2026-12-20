// Copies what the website actually loads into site/, ready to upload to a static host (Cloudflare Pages: at most
// 25 MiB per file, 20,000 files).
//
//   dist/*.html, dist/assets/       the built client (vite build)
//   build/atlas/, build/regions/    map data the client fetches (pipeline caches *.npz left out)
//   build/earth/                    the maps of the "Arda and our Earth" film (tools/earth_world.py)
//
// The map data is copied from build/ itself: Vite serves build/ in dev (its publicDir) but no longer copies it into
// dist/ (vite.config.js, copyPublicDir): that copy was every snapshot's .npy layers, downloads/ and the caches, ~6 GB
// written at each deploy for the ~1 GB the site uses. A file over the size limit is split into name.part0,
// name.part1, ... and its sibling meta.json gets parts[name] = count, which the client's loader reads to join the
// parts back together.
import { cpSync, existsSync, mkdirSync, readdirSync, readFileSync, rmSync, statSync, writeFileSync } from "node:fs";
import { dirname, join, relative, sep } from "node:path";
import { gzip } from "node:zlib";
import { promisify } from "node:util";
import { availableParallelism } from "node:os";
import { createHash } from "node:crypto";
import { fileURLToPath } from "node:url";
import { packGlb, imageName } from "./pack-glb.mjs";
import { buildPages } from "./build-pages.mjs";

process.env.UV_THREADPOOL_SIZE ||= String(Math.max(4, availableParallelism()));   // (before the first gzip starts the pool)
const gzipAsync = promisify(gzip);
const root = dirname(dirname(fileURLToPath(import.meta.url)));
const dist = join(root, "dist"), site = join(root, "site"), data = join(dirname(root), "build");
const MAX = 24 * 1024 * 1024;           // under Cloudflare's 25 MiB, with headroom
const MAX_FILES = 20000;

if (!existsSync(join(dist, "atlas.html"))) throw new Error("dist/ is empty: run `vite build` first");
rmSync(site, { recursive: true, force: true });
mkdirSync(site);

// (an atlas's height.u16 is for tools/earth_world.py, and a normal.png older than 20 December 2026 was never read:
// together some 55 MB of the widest sheet, uploaded at every deploy for nothing)
const unused = (p) => p.endsWith(".npz") || (/[\\/]atlas[\\/]/.test(p) && /[\\/](height\.u16|normal\.png)$/.test(p));
for (const name of readdirSync(dist)) {
  if (name.endsWith(".html") || name === "assets") cpSync(join(dist, name), join(site, name), { recursive: true });
}
for (const name of ["atlas", "regions", "earth"]) {
  if (existsSync(join(data, name))) cpSync(join(data, name), join(site, name), { recursive: true, filter: (p) => !unused(p) });
}

// Without a 404.html, Pages answers unknown paths with index.html and status 200, which turns
// a missing data file into a confusing JSON parse error instead of a plain 404.
writeFileSync(join(site, "404.html"), "<!doctype html><meta charset=utf-8><meta name=robots content=noindex><title>Not found · Ardacarta</title>"
  + "<p>Not found. <a href=\"/\">Ardacarta</a> · <a href=\"/atlas\">Open the map</a></p>\n");

// Packed copies of the big binaries (src/packed.js reads them): Pages compresses text but serves binaries as they are,
// and the terrain and the miniatures were ~140 MB of the ~145 MB the atlas downloaded. Each gets name.pk beside it
// (the plain file stays, for browsers without DecompressionStream), listed in /packed.json.
// Gzip at level 9 is slow (~55 s for one Third Age terrain, all but 1.5% of it for the last few percent): each packed
// copy is kept in .stage-cache/ under the hash of what was packed, so a deploy packs again only what changed (the
// first deploy after a rebuild of the maps takes minutes, the others seconds). Copies no deploy used are removed.
// The ones still to pack are gzipped side by side, on libuv's threads (UV_THREADPOOL_SIZE, set above: one a core).
const cacheDir = join(root, ".stage-cache"), cacheUsed = new Set();
mkdirSync(cacheDir, { recursive: true });
const gzipCached = async (bytes) => {
  const key = createHash("sha1").update(bytes).digest("hex") + ".gz", p = join(cacheDir, key);
  cacheUsed.add(key);
  if (existsSync(p)) return readFileSync(p);
  const gz = await gzipAsync(bytes, { level: 9 });
  writeFileSync(p, gz);
  return gz;
};
const packed = {};
const urlOf = (abs) => "/" + relative(site, abs).split(sep).join("/");
const packing = [];
let rawBytes = 0, packedBytes = 0;
const writePacked = (abs, bytes, entry) => {
  packed[urlOf(abs)] = entry;                     // (listed now, so packed.json keeps the files' order)
  packing.push(gzipCached(bytes).then((gz) => {
    if (gz.length > MAX) { console.log(`not packed (too large): ${urlOf(abs)}`); delete packed[urlOf(abs)]; return; }
    writeFileSync(`${abs}.pk`, gz);
    packedBytes += gz.length;
  }));
};
// The terrain: 16-bit heights, each stored as its difference from a prediction (west + north - north-west; the first
// row from the west, the first column from the north), low bytes then high bytes, then gzipped: ~34% of its size
// (differences along the row alone: ~41%). Beside it a half-size copy, each height the mean of four as the "low"
// tier makes it (data.js): the phones fetch a quarter of the bytes.
const grad16 = (u, width) => {
  const n = u.length, out = Buffer.alloc(n * 2);
  for (let i = 0; i < n; i++) {
    const x = i % width;
    const p = i < width ? (x ? u[i - 1] : 0) : x ? u[i - 1] + u[i - width] - u[i - width - 1] : u[i - width];
    const d = (u[i] - p) & 0xffff;
    out[i] = d & 0xff;
    out[n + i] = d >> 8;
  }
  return out;
};
const terrains = (dir) => readdirSync(dir).flatMap((n) => {
  const p = join(dir, n);
  return statSync(p).isDirectory() ? terrains(p) : n === "terrain.u16" ? [p] : [];
});
if (existsSync(join(site, "atlas"))) for (const p of terrains(join(site, "atlas"))) {
  const { width: W, height: H } = JSON.parse(readFileSync(join(dirname(p), "meta.json"), "utf8")).terrain;
  const raw = readFileSync(p), u = new Uint16Array(new Uint8Array(raw).buffer);
  rawBytes += raw.length;
  writePacked(p, grad16(u, W), { codec: "grad16", width: W });
  const w2 = W >> 1, h2 = H >> 1, half = new Uint16Array(w2 * h2);
  for (let r = 0; r < h2; r++) for (let c = 0; c < w2; c++) {
    const a = 2 * r * W + 2 * c;
    half[r * w2 + c] = (u[a] + u[a + 1] + u[a + W] + u[a + W + 1] + 2) >> 2;
  }
  const hp = join(dirname(p), "terrain-half.u16");
  writePacked(hp, grad16(half, w2), { codec: "grad16", width: w2, half: [w2, h2] });
}
// The forest tokens (trees.bin: float32 records [x, z, type, scale]): column by column, each column's bytes by plane,
// then gzipped ("shuf32"): about half their size, against two thirds gzipped as they are.
const shuf32 = (bytes, fields) => {
  const n = bytes.length / (4 * fields), out = Buffer.alloc(bytes.length);
  for (let f = 0; f < fields; f++) for (let k = 0; k < 4; k++) {
    const dst = (f * 4 + k) * n;
    for (let i = 0; i < n; i++) out[dst + i] = bytes[(i * fields + f) * 4 + k];
  }
  return out;
};
const treeFiles = (dir) => readdirSync(dir).flatMap((n) => {
  const p = join(dir, n);
  return statSync(p).isDirectory() ? treeFiles(p) : n === "trees.bin" ? [p] : [];
});
if (existsSync(join(site, "atlas"))) for (const p of treeFiles(join(site, "atlas"))) {
  const raw = readFileSync(p);
  if (raw.length % 16) { console.log(`not packed (not whole records): ${urlOf(p)}`); continue; }
  rawBytes += raw.length;
  writePacked(p, shuf32(raw, 4), { codec: "shuf32", fields: 4 });
}
// The miniatures: "glbq" (scripts/pack-glb.mjs, about a sixth of their size with their textures shared), each
// image once in assets/tex/.
const tex = join(site, "assets", "tex");
mkdirSync(tex, { recursive: true });
const saveImage = (bytes, mime) => {
  const name = imageName(bytes, mime), p = join(tex, name);
  if (!existsSync(p)) writeFileSync(p, bytes);
  return `/assets/tex/${name}`;
};
for (const n of readdirSync(join(site, "assets"))) {
  if (!n.endsWith(".glb")) continue;
  const p = join(site, "assets", n), raw = readFileSync(p);
  rawBytes += raw.length;
  let box = null;
  try { box = packGlb(raw, saveImage); } catch (e) { console.log(`not packed as glbq (${e.message}): ${n}`); }
  if (box) writePacked(p, box, { codec: "glbq" }); else writePacked(p, raw, { codec: "gzip" });
}
await Promise.all(packing);
writeFileSync(join(site, "packed.json"), JSON.stringify(packed));
for (const name of readdirSync(cacheDir)) if (!cacheUsed.has(name)) rmSync(join(cacheDir, name));
console.log(`packed ${Object.keys(packed).length} files: ${(rawBytes / 1048576).toFixed(0)} MB -> ${(packedBytes / 1048576).toFixed(0)} MB`);

// The built client's files carry a hash of their content in their name: browsers may keep them for good. (Without
// this, Pages asks every browser to re-check every file on every visit.)
writeFileSync(join(site, "_headers"), ["/assets/*", "  Cache-Control: public, max-age=31536000, immutable", ""].join("\n"));

// The website's own pages (the home page and a page about each map, in English and French; sitemap.xml, robots.txt),
// written from the maps' data just copied: scripts/build-pages.mjs.
buildPages(site);

let files = 0, bytes = 0;
const walk = (dir) => {
  for (const name of readdirSync(dir)) {
    const p = join(dir, name), st = statSync(p);
    if (st.isDirectory()) { walk(p); continue; }
    if (st.size > MAX) split(p, st.size);
    else { files++; bytes += st.size; }
  }
};
const split = (p, size) => {
  const metaPath = join(dirname(p), "meta.json");
  if (!existsSync(metaPath)) throw new Error(`${relative(site, p)} is over ${MAX} bytes and has no meta.json beside it to record its parts`);
  const name = p.slice(dirname(p).length + 1);
  const buf = readFileSync(p), n = Math.ceil(size / MAX);
  for (let i = 0; i < n; i++) writeFileSync(`${p}.part${i}`, buf.subarray(i * MAX, Math.min((i + 1) * MAX, size)));
  rmSync(p);
  const meta = JSON.parse(readFileSync(metaPath, "utf8"));
  meta.parts = { ...(meta.parts || {}), [name]: n };
  writeFileSync(metaPath, JSON.stringify(meta));
  files += n; bytes += size;
  console.log(`split ${relative(site, p)} into ${n} parts`);
};
walk(site);

if (files > MAX_FILES) throw new Error(`site/ has ${files} files, over the ${MAX_FILES} limit`);
console.log(`site/ ready: ${files} files, ${(bytes / 1024 / 1024).toFixed(0)} MB`);
