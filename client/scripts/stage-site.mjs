// Copies the parts of dist/ the website actually loads into site/, ready to upload to a
// static host (Cloudflare Pages: at most 25 MiB per file, 20,000 files).
//
//   dist/*.html, dist/assets/      the built client
//   dist/atlas/, dist/regions/     map data the client fetches (pipeline caches *.npz left out)
//
// Everything else Vite copied from build/ (numeric .npy layers, downloads/, the MapLibre
// tiles) is pipeline output the 3D client never requests. A file over the size limit is
// split into name.part0, name.part1, ... and its sibling meta.json gets parts[name] = count,
// which the client's loader reads to join the parts back together.
import { cpSync, existsSync, mkdirSync, readdirSync, readFileSync, rmSync, statSync, writeFileSync } from "node:fs";
import { dirname, join, relative, sep } from "node:path";
import { gzipSync } from "node:zlib";
import { fileURLToPath } from "node:url";

const root = dirname(dirname(fileURLToPath(import.meta.url)));
const dist = join(root, "dist"), site = join(root, "site");
const MAX = 24 * 1024 * 1024;           // under Cloudflare's 25 MiB, with headroom
const MAX_FILES = 20000;

if (!existsSync(join(dist, "index.html"))) throw new Error("dist/ is empty: run `vite build` first");
rmSync(site, { recursive: true, force: true });
mkdirSync(site);

for (const name of readdirSync(dist)) {
  const from = join(dist, name);
  const keep = name.endsWith(".html") || ["assets", "atlas", "regions"].includes(name);
  if (keep) cpSync(from, join(site, name), { recursive: true, filter: (p) => !p.endsWith(".npz") });
}

// Without a 404.html, Pages answers unknown paths with index.html and status 200, which turns
// a missing data file into a confusing JSON parse error instead of a plain 404.
writeFileSync(join(site, "404.html"), "<!doctype html><meta charset=utf-8><title>Not found</title><p>Not found. <a href=\"/atlas.html\">Open the atlas</a></p>\n");

// Packed copies of the big binaries (src/packed.js reads them): Pages compresses text but serves binaries as they are,
// and the terrain and the miniatures were ~140 MB of the ~145 MB the atlas downloaded. Each gets name.pk beside it
// (the plain file stays, for browsers without DecompressionStream), listed in /packed.json.
const packed = {};
const urlOf = (abs) => "/" + relative(site, abs).split(sep).join("/");
const writePacked = (abs, bytes, entry) => {
  const gz = gzipSync(bytes, { level: 9 });
  if (gz.length > MAX) { console.log(`not packed (too large): ${urlOf(abs)}`); return 0; }
  writeFileSync(`${abs}.pk`, gz);
  packed[urlOf(abs)] = entry;
  return gz.length;
};
let rawBytes = 0, packedBytes = 0;
// The terrain: 16-bit heights along rows, stored as differences along the row (low bytes, then high bytes), then
// gzipped: smooth ground makes small differences, and it packs to ~45% of its size (plain gzip: ~75%).
const terrains = (dir) => readdirSync(dir).flatMap((n) => {
  const p = join(dir, n);
  return statSync(p).isDirectory() ? terrains(p) : n === "terrain.u16" ? [p] : [];
});
if (existsSync(join(site, "atlas"))) for (const p of terrains(join(site, "atlas"))) {
  const width = JSON.parse(readFileSync(join(dirname(p), "meta.json"), "utf8")).terrain.width;
  const raw = readFileSync(p), u = new Uint16Array(new Uint8Array(raw).buffer), n = u.length, out = Buffer.alloc(n * 2);
  for (let i = 0; i < n; i++) {
    const d = (u[i] - (i % width ? u[i - 1] : 0)) & 0xffff;
    out[i] = d & 0xff;
    out[n + i] = d >> 8;
  }
  rawBytes += raw.length;
  packedBytes += writePacked(p, out, { codec: "delta16", width });
}
// The miniatures: plain gzip (about a third of their size).
for (const n of readdirSync(join(site, "assets"))) {
  if (!n.endsWith(".glb")) continue;
  const p = join(site, "assets", n), raw = readFileSync(p);
  rawBytes += raw.length;
  packedBytes += writePacked(p, raw, { codec: "gzip" });
}
writeFileSync(join(site, "packed.json"), JSON.stringify(packed));
console.log(`packed ${Object.keys(packed).length} files: ${(rawBytes / 1048576).toFixed(0)} MB -> ${(packedBytes / 1048576).toFixed(0)} MB`);

// The built client's files carry a hash of their content in their name: browsers may keep them for good. (Without
// this, Pages asks every browser to re-check every file on every visit.)
writeFileSync(join(site, "_headers"), ["/assets/*", "  Cache-Control: public, max-age=31536000, immutable", ""].join("\n"));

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
