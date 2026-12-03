// Big binaries (the terrain, the miniatures) fetched in the compact form the site build stores them in.
// Cloudflare Pages compresses text but serves binaries as they are, so scripts/stage-site.mjs writes a packed copy
// beside each (name.pk: not .gz, which a host may serve with Content-Encoding and unpack before we do) and lists it in
// /packed.json; the browser unpacks it with its own DecompressionStream.
// In dev (no /packed.json), or in a browser without DecompressionStream, files are fetched as they are.
//
// Codecs: "gzip" (a gzipped copy); "delta16" (16-bit rows stored as differences along the row, low bytes then high
// bytes, then gzipped: smooth terrain packs to under half of plain gzip).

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

/** The file at `url` as an ArrayBuffer, fetched packed where the site has a packed copy. `fallback` fetches the
 * plain file when there is none (default: a plain fetch). Each url is fetched once: a prefetch is reused. */
export function fetchBuffer(url, fallback = null) {
  const path = pathOf(url);
  if (!started.has(path)) {
    started.set(path, (async () => {
      const entry = canUnpack ? (await manifest)[path] : null;
      if (entry) {
        const r = counted(await fetch(`${path}.pk`));
        if (r.ok) {
          const buf = await gunzip(r);
          return entry.codec === "delta16" ? undelta16(buf, entry.width) : buf;
        }
      }
      if (fallback) return fallback();
      const r = counted(await fetch(url));
      if (!r.ok) throw new Error(`${url}: HTTP ${r.status}`);
      return r.arrayBuffer();
    })());
  }
  return started.get(path);
}

/** Drop the kept copy of a fetched file once it has been used (the terrain and the miniatures are tens of MB). */
export function forgetBuffer(url) { started.delete(pathOf(url)); }
