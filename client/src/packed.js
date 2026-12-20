// Big binaries (the terrain, the miniatures) fetched in the compact form the site build stores them in.
// Cloudflare Pages compresses text but serves binaries as they are, so scripts/stage-site.mjs writes a packed copy
// beside each (name.pk: not .gz, which a host may serve with Content-Encoding and unpack before we do) and lists it in
// /packed.json; the browser unpacks it with its own DecompressionStream.
// In dev (no /packed.json), or in a browser without DecompressionStream, files are fetched as they are.
//
// Codecs: "gzip" (a gzipped copy); "delta16" (16-bit rows stored as differences along the row, low bytes then high
// bytes, then gzipped: smooth terrain packs to under half of plain gzip); "grad16" (the same with each height
// predicted from its west, north and north-west neighbours); "glbq" (a miniature, glbq.js); "shuf32" (records of
// `fields` 32-bit values stored column by column, each column's bytes by plane, then gzipped: the tree tokens).
import { unpackGlb } from "./glbq.js";

const manifest = fetch("/packed.json")
  .then((r) => (r.ok && /json/.test(r.headers.get("content-type") || "") ? r.json() : {}))
  .catch(() => ({}));
const canUnpack = typeof DecompressionStream !== "undefined";
const started = new Map();

const pathOf = (url) => new URL(url, location.href).pathname;

// A page may count the bytes of the files fetched here (the atlas's opening progress bar): setDownloadTracker(fn),
// fn(expectedBytes) -> { total(n), add(n), done() }.
let tracker = null;
export function setDownloadTracker(fn) { tracker = fn; }
/** The response with its body counted as it arrives (when a tracker is set). */
export function counted(response) {
  if (!tracker || !response.ok || !response.body || typeof TransformStream === "undefined") return response;
  const t = tracker(Number(response.headers.get("content-length")) || 0);
  const body = response.body.pipeThrough(new TransformStream({
    transform(chunk, ctl) { t.add(chunk.byteLength); ctl.enqueue(chunk); },
    flush() { t.done(); },
  }));
  return new Response(body, { status: response.status, headers: response.headers });
}
/** fetch(), counted. */
export const fetchCounted = (url, init) => fetch(url, init).then(counted);

async function gunzip(response) {
  return new Response(response.body.pipeThrough(new DecompressionStream("gzip"))).arrayBuffer();
}

/** Undo "delta16": bytes [lo..., hi...] of int16 differences along rows of `width` values. */
function undelta16(buf, width) {
  const b = new Uint8Array(buf), n = b.length >> 1, out = new Uint16Array(n);
  for (let i = 0, acc = 0; i < n; i++) {
    if (i % width === 0) acc = 0;
    const d = (b[i] | (b[n + i] << 8)) << 16 >> 16;          // sign-extend
    acc = (acc + d) & 0xffff;
    out[i] = acc;
  }
  return out.buffer;
}

/** Undo "grad16": each height stored as its difference from west + north - north-west (the first row from the west,
 * the first column from the north), low bytes then high bytes, wrapping at 16 bits. */
function ungrad16(buf, width) {
  const b = new Uint8Array(buf), n = b.length >> 1, out = new Uint16Array(n);
  for (let i = 0; i < n; i++) {
    const d = b[i] | (b[n + i] << 8), x = i % width;
    const p = i < width ? (x ? out[i - 1] : 0) : x ? out[i - 1] + out[i - width] - out[i - width - 1] : out[i - width];
    out[i] = (p + d) & 0xffff;
  }
  return out.buffer;
}

/** Undo "shuf32": n records of `fields` 4-byte values, stored as [field][byte][record]. */
function unshuf32(buf, fields) {
  const b = new Uint8Array(buf), n = b.length / (4 * fields), out = new Uint8Array(b.length);
  for (let f = 0; f < fields; f++) for (let k = 0; k < 4; k++) {
    const src = (f * 4 + k) * n;
    for (let i = 0; i < n; i++) out[(i * fields + f) * 4 + k] = b[src + i];
  }
  return out.buffer;
}

/** The file at `url` as an ArrayBuffer, fetched packed where the site has a packed copy. `fallback` fetches the
 * plain file when there is none (default: a plain fetch). Each url is fetched once: a prefetch is reused. `init`
 * goes to fetch() (the miniatures ask for { priority: "low" }: the land's own files first). */
export function fetchBuffer(url, fallback = null, init = undefined) {
  const path = pathOf(url);
  if (!started.has(path)) {
    started.set(path, (async () => {
      const entry = canUnpack ? (await manifest)[path] : null;
      if (entry) {
        const r = counted(await fetch(`${path}.pk`, init));
        if (r.ok) {
          const buf = await gunzip(r);
          if (entry.codec === "glbq") return unpackGlb(buf, (u) => fetchCounted(u, init).then((x) => x.arrayBuffer()));
          return entry.codec === "delta16" ? undelta16(buf, entry.width) : entry.codec === "grad16" ? ungrad16(buf, entry.width)
            : entry.codec === "shuf32" ? unshuf32(buf, entry.fields) : buf;
        }
      }
      if (fallback) return fallback();
      const r = counted(await fetch(url, init));
      if (!r.ok) throw new Error(`${url}: HTTP ${r.status}`);
      return r.arrayBuffer();
    })());
  }
  return started.get(path);
}

/** The packed copy's entry for `url` in /packed.json, or null (none, or no DecompressionStream to unpack it). */
export async function packedEntry(url) {
  return canUnpack ? (await manifest)[pathOf(url)] ?? null : null;
}

/** Drop the kept copy of a fetched file once it has been used (the terrain and the miniatures are tens of MB). */
export function forgetBuffer(url) { started.delete(pathOf(url)); }
