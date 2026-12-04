// Round trip check for scripts/pack-glb.mjs and src/glbq.js: every miniature packed, unpacked and compared triangle
// by triangle with the original (node scripts/check-glbq.mjs).
import { readdirSync, readFileSync, statSync } from "node:fs";
import { join, dirname } from "node:path";
import { gzipSync } from "node:zlib";
import { fileURLToPath } from "node:url";
import { packGlb, imageName } from "./pack-glb.mjs";
import { unpackGlb } from "../src/glbq.js";

const root = join(dirname(dirname(fileURLToPath(import.meta.url))), "src", "assets", "models");
const files = [];
const walk = (d) => { for (const n of readdirSync(d)) { const p = join(d, n); if (statSync(p).isDirectory()) walk(p); else if (n.endsWith(".glb")) files.push(p); } };
walk(root);
const parse = (buf) => { const u = new Uint8Array(buf), dv = new DataView(buf); const jl = dv.getUint32(12, true); const json = JSON.parse(new TextDecoder().decode(u.subarray(20, 20 + jl))); const bl = dv.getUint32(20 + jl, true); return { json, bin: new DataView(buf, 28 + jl, bl) }; };
const COMPS = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4 };
const read = (g, ai, i, c) => { const a = g.json.accessors[ai], bv = g.json.bufferViews[a.bufferView], k = COMPS[a.type]; const off = (bv.byteOffset || 0) + (a.byteOffset || 0);
  const ct = a.componentType, sz = ct === 5126 || ct === 5125 ? 4 : ct === 5123 || ct === 5122 ? 2 : 1, st = bv.byteStride || sz * k, p = off + i * st + c * sz;
  return ct === 5126 ? g.bin.getFloat32(p, true) : ct === 5125 ? g.bin.getUint32(p, true) : ct === 5123 ? g.bin.getUint16(p, true) : ct === 5122 ? g.bin.getInt16(p, true) : g.bin.getUint8(p); };
let raw = 0, gz = 0, packed = 0, worst = 0, bad = 0;
const imgs = new Map();
for (const f of files) {
  const buf = readFileSync(f);
  raw += buf.length; gz += gzipSync(buf, { level: 9 }).length;
  const saved = new Map();
  const box = packGlb(buf, (bytes, mime) => { const n = imageName(bytes, mime); saved.set(`/assets/tex/${n}`, bytes); if (!imgs.has(n)) imgs.set(n, gzipSync(bytes).length); return `/assets/tex/${n}`; });
  packed += gzipSync(box, { level: 9 }).length;
  const back = await unpackGlb(box.buffer.slice(box.byteOffset, box.byteOffset + box.length), async (u) => { const b = saved.get(u); return b.buffer.slice(b.byteOffset, b.byteOffset + b.length); });
  const A = parse(buf.buffer.slice(buf.byteOffset, buf.byteOffset + buf.length)), B = parse(back);
  if (JSON.stringify(A.json) !== JSON.stringify(B.json)) { console.log("JSON differs", f); bad++; continue; }
  for (const m of A.json.meshes) for (const p of m.primitives) {
    const ia = p.indices, n = ia !== undefined ? A.json.accessors[ia].count : A.json.accessors[p.attributes.POSITION].count;
    for (const [name, ai] of Object.entries(p.attributes)) {
      const a = A.json.accessors[ai], k = COMPS[a.type];
      let ext = 0;
      for (let c = 0; c < k; c++) { let lo = Infinity, hi = -Infinity; for (let i = 0; i < a.count; i++) { const v = read(A, ai, i, c); if (v < lo) lo = v; if (v > hi) hi = v; } ext = Math.max(ext, hi - lo); }
      for (let t = 0; t < n; t++) {
        const va = ia !== undefined ? read(A, ia, t, 0) : t, vb = ia !== undefined ? read(B, ia, t, 0) : t;
        for (let c = 0; c < k; c++) {
          const e = Math.abs(read(A, ai, va, c) - read(B, ai, vb, c)) / Math.max(ext, 1e-6);
          if (e > worst) worst = e;
          if (e > 2.5e-4) { if (bad < 5) console.log("off", f, name, t, c, e); bad++; }
        }
      }
    }
  }
}
let ig = 0; for (const v of imgs.values()) ig += v;
console.log(`${files.length} files: raw ${(raw / 1e6).toFixed(1)} MB, gzip ${(gz / 1e6).toFixed(1)} MB, packed ${(packed / 1e6).toFixed(1)} MB + ${imgs.size} shared images ${(ig / 1e6).toFixed(1)} MB; worst error ${worst.toExponential(2)} of extent; ${bad} bad`);
