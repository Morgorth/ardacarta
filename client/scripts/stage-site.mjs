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
import { dirname, join, relative } from "node:path";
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
