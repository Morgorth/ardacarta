// Packs a miniature (.glb) for the website: "glbq", unpacked in the browser by src/glbq.js.
//
// The pieces were ~150 MB of float32 geometry and ~23 MB of textures, the same few textures embedded in fifty-odd
// files. Packed:
//   - each primitive's vertices are put in the order its triangles first use them (the triangles are the same, their
//     indices renumbered), so neighbouring vertices are near one another;
//   - float attributes are stored as integers over each component's own range (positions 16 bits, texture
//     coordinates 14, normals and colours 12: far below what shows), as differences from the vertex before;
//   - indices as "how far back from the newest vertex" (mostly 0, 1, 2: a new vertex or a recent one);
//   - every number split into byte planes (all low bytes, then all high bytes) for gzip;
//   - each embedded image written once to /assets/tex/<hash>.<ext> and fetched by every piece that uses it (the
//     browser keeps one copy).
// The glTF JSON is kept as it is, so the unpacked file is a normal .glb the loader reads as before; only the float
// values differ, by less than 1/8000 of each part's extent.
import { createHash } from "node:crypto";

const BITS = { POSITION: 16, NORMAL: 12, TANGENT: 12, COLOR_0: 12 };
const bitsFor = (name) => BITS[name] ?? (name.startsWith("TEXCOORD") ? 14 : null);
const COMPS = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4 };

function parseGlb(buf) {
  if (buf.readUInt32LE(0) !== 0x46546c67) throw new Error("not a glb");
  const jsonLen = buf.readUInt32LE(12);
  const jsonText = buf.subarray(20, 20 + jsonLen).toString("utf8");
  let bin = Buffer.alloc(0);
  const at = 20 + jsonLen;
  if (at + 8 <= buf.length && buf.readUInt32LE(at + 4) === 0x004e4942) bin = buf.subarray(at + 8, at + 8 + buf.readUInt32LE(at));
  return { json: JSON.parse(jsonText), jsonText, bin };
}

const zigzag = (d) => ((d << 1) ^ (d >> 31)) >>> 0;
/** Byte planes of unsigned values (2 or 4 bytes each). */
function planes(values, bytes) {
  const n = values.length, out = Buffer.alloc(n * bytes);
  for (let i = 0; i < n; i++) {
    const v = values[i];
    out[i] = v & 255;
    out[n + i] = (v >>> 8) & 255;
    if (bytes === 4) { out[2 * n + i] = (v >>> 16) & 255; out[3 * n + i] = v >>> 24; }
  }
  return out;
}

/**
 * @param {Buffer} glb
 * @param {(bytes: Buffer, mime: string) => string} saveImage  writes an image once, returns the url it is served at
 * @returns {Buffer} the packed container (to be gzipped)
 */
export function packGlb(glb, saveImage) {
  const { json, jsonText, bin } = parseGlb(glb);
  const parts = [], payload = [];
  let payloadLen = 0;
  const push = (b) => { const src = payloadLen; payload.push(b); payloadLen += b.length; return src; };
  const covered = new Uint8Array(bin.length);          // bytes written by a part
  const cover = (at, n) => covered.fill(1, at, at + n);
  const views = json.bufferViews || [], accs = json.accessors || [];

  // images: out of the file, shared
  for (const im of json.images || []) {
    if (im.bufferView === undefined) continue;
    const bv = views[im.bufferView], at = bv.byteOffset || 0, n = bv.byteLength;
    parts.push({ k: "img", at, n, url: saveImage(bin.subarray(at, at + n), im.mimeType || "image/png") });
    cover(at, n);
  }

  // how often each accessor is referenced (a primitive's vertices are renumbered only if no one else reads them)
  const refs = new Map();
  const ref = (i) => refs.set(i, (refs.get(i) || 0) + 1);
  for (const m of json.meshes || []) for (const p of m.primitives) {
    for (const a of Object.values(p.attributes)) ref(a);
    if (p.indices !== undefined) ref(p.indices);
    for (const t of p.targets || []) for (const a of Object.values(t)) ref(a);
  }
  for (const s of json.skins || []) if (s.inverseBindMatrices !== undefined) ref(s.inverseBindMatrices);
  for (const an of json.animations || []) for (const s of an.samplers) { ref(s.input); ref(s.output); }

  const tight = (a) => {
    const bv = views[a.bufferView];
    const size = (a.componentType === 5126 || a.componentType === 5125 ? 4 : a.componentType === 5123 || a.componentType === 5122 ? 2 : 1) * COMPS[a.type];
    return a.bufferView !== undefined && !a.sparse && (!bv.byteStride || bv.byteStride === size) ? size : 0;
  };
  // (texture coordinates spread over many repeats are kept exact: 14 bits of a range of 300 would move a texture by
  // a few texels)
  const span = (a) => {
    const [at, n] = range(a), k = COMPS[a.type], f = new Float32Array(bin.buffer.slice(bin.byteOffset + at, bin.byteOffset + at + n));
    let w = 0;
    for (let c = 0; c < k; c++) { let lo = Infinity, hi = -Infinity; for (let i = c; i < f.length; i += k) { if (f[i] < lo) lo = f[i]; if (f[i] > hi) hi = f[i]; } w = Math.max(w, hi - lo); }
    return w;
  };
  const range = (a) => [(views[a.bufferView].byteOffset || 0) + (a.byteOffset || 0), a.count * tight(a)];
  const done = new Set();

  /** A float attribute, quantised, in `order` (new position -> old vertex), as differences. */
  function floats(ai, name, order) {
    const a = accs[ai], comps = COMPS[a.type], [at, n] = range(a);
    const f = new Float32Array(bin.buffer.slice(bin.byteOffset + at, bin.byteOffset + at + n));
    const bits = bitsFor(name), top = 2 ** bits - 1, count = a.count;
    const min = [], scale = [], q = new Uint32Array(count * comps);
    for (let c = 0; c < comps; c++) {
      let lo = Infinity, hi = -Infinity;
      for (let i = 0; i < count; i++) { const v = f[i * comps + c]; if (v < lo) lo = v; if (v > hi) hi = v; }
      if (!Number.isFinite(lo)) { lo = 0; hi = 0; }
      const s = hi > lo ? (hi - lo) / top : 1;
      min.push(lo); scale.push(s);
      // (differences modulo 2^16, as signed 16-bit numbers zigzagged: unpacked with the same wrap, exact)
      let prev = 0;
      for (let r = 0; r < count; r++) {
        const v = Math.min(top, Math.max(0, Math.round((f[order[r] * comps + c] - lo) / s)));
        let d = (v - prev) & 0xffff;
        if (d >= 32768) d -= 65536;
        q[c * count + r] = zigzag(d) & 0xffff;
        prev = v;
      }
    }
    parts.push({ k: "q", at, count, comps, bits, min, scale, src: push(planes(q, 2)) });
    cover(at, n);
    done.add(ai);
  }

  for (const m of json.meshes || []) for (const p of m.primitives) {
    const attrs = Object.entries(p.attributes);
    const ia = p.indices !== undefined ? accs[p.indices] : null;
    const nv = accs[p.attributes.POSITION]?.count ?? 0;
    const own = ia && tight(ia) && [p.indices, ...attrs.map(([, a]) => a)].every((a) => refs.get(a) === 1 && !done.has(a))
      && attrs.every(([, a]) => accs[a].count === nv && tight(accs[a])) && !(p.targets?.length);
    let order = null;
    if (own) {
      // renumber the vertices in the order the triangles first use them
      const [iat, in_] = range(ia);
      const idx = ia.componentType === 5125 ? new Uint32Array(bin.buffer.slice(bin.byteOffset + iat, bin.byteOffset + iat + in_))
        : ia.componentType === 5123 ? new Uint16Array(bin.buffer.slice(bin.byteOffset + iat, bin.byteOffset + iat + in_))
        : new Uint8Array(bin.buffer.slice(bin.byteOffset + iat, bin.byteOffset + iat + in_));
      const map = new Int32Array(nv).fill(-1);
      order = new Uint32Array(nv);
      let next = 0;
      for (const v of idx) if (map[v] < 0) { map[v] = next; order[next++] = v; }
      for (let v = 0; v < nv; v++) if (map[v] < 0) { map[v] = next; order[next++] = v; }
      // indices: distance back from the newest vertex (0 = a new one)
      const codes = new Uint32Array(idx.length);
      let hw = 0;
      for (let i = 0; i < idx.length; i++) { const v = map[idx[i]]; codes[i] = hw - v; if (v === hw) hw++; }
      const size = ia.componentType === 5125 ? 4 : ia.componentType === 5123 ? 2 : 1;
      parts.push({ k: "idx", at: iat, count: idx.length, size, wide: nv > 65535 ? 1 : 0, src: push(planes(codes, nv > 65535 ? 4 : 2)) });
      cover(iat, in_);
      done.add(p.indices);
    }
    for (const [name, ai] of attrs) {
      if (done.has(ai)) continue;
      const a = accs[ai];
      if (a.componentType === 5126 && bitsFor(name) && tight(a) && a.type !== "SCALAR" && !(name.startsWith("TEXCOORD") && span(a) > 4)) {
        floats(ai, name, order && own ? order : identity(a.count));
      } else if (order && own) {
        // (an attribute kept exact, e.g. integer colours: still renumbered with the rest)
        const [at, n] = range(a), el = tight(a), src = bin.subarray(at, at + n), out = Buffer.alloc(n);
        for (let r = 0; r < a.count; r++) src.copy(out, r * el, order[r] * el, order[r] * el + el);
        parts.push({ k: "raw", at, n, src: push(out) });
        cover(at, n);
        done.add(ai);
      }
    }
  }

  // everything else exactly as it was (animations, unshared accessors, padding)
  for (let i = 0; i < bin.length;) {
    if (covered[i]) { i++; continue; }
    let j = i;
    while (j < bin.length && !covered[j]) j++;
    parts.push({ k: "raw", at: i, n: j - i, src: push(bin.subarray(i, j)) });
    i = j;
  }

  const header = Buffer.from(JSON.stringify({ json: jsonText, bin: bin.length, parts }), "utf8");
  const head = Buffer.alloc(8);
  head.write("GLBQ", 0, "latin1");
  head.writeUInt32LE(header.length, 4);
  return Buffer.concat([head, header, ...payload]);
}

const ids = new Map();
function identity(n) {
  if (!ids.has(n)) { const a = new Uint32Array(n); for (let i = 0; i < n; i++) a[i] = i; ids.set(n, a); }
  return ids.get(n);
}

/** A content hash for an image's file name. */
export const imageName = (bytes, mime) => `${createHash("sha256").update(bytes).digest("hex").slice(0, 20)}.${mime === "image/jpeg" ? "jpg" : mime === "image/webp" ? "webp" : "png"}`;
