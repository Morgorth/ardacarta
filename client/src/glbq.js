// Unpacks a miniature packed by scripts/pack-glb.mjs ("glbq") back into a normal .glb for the GLTFLoader.
// The container: "GLBQ", the header's length, the header (JSON: the glTF JSON as it was, the binary chunk's length,
// and its parts), then the packed parts. Images are fetched from /assets/tex/ once for every piece that uses them.

const images = new Map();
/** An image's bytes, fetched once (`get(url)` -> Promise<ArrayBuffer>). */
function image(url, get) {
  if (!images.has(url)) images.set(url, get(url).then((b) => new Uint8Array(b)));
  return images.get(url);
}

/**
 * @param {ArrayBuffer} packed  the unzipped container
 * @param {(url: string) => Promise<ArrayBuffer>} get  fetches an image
 * @returns {Promise<ArrayBuffer>} the .glb
 */
export async function unpackGlb(packed, get) {
  const all = new Uint8Array(packed), dv = new DataView(packed);
  if (String.fromCharCode(all[0], all[1], all[2], all[3]) !== "GLBQ") throw new Error("not a packed miniature");
  const hl = dv.getUint32(4, true);
  const header = JSON.parse(new TextDecoder().decode(all.subarray(8, 8 + hl)));
  const base = 8 + hl;
  const jsonBytes = new TextEncoder().encode(header.json);
  const jsonLen = (jsonBytes.length + 3) & ~3, binLen = (header.bin + 3) & ~3;
  const total = 12 + 8 + jsonLen + (header.bin ? 8 + binLen : 0);
  const out = new ArrayBuffer(total), o8 = new Uint8Array(out), ov = new DataView(out);
  ov.setUint32(0, 0x46546c67, true); ov.setUint32(4, 2, true); ov.setUint32(8, total, true);
  ov.setUint32(12, jsonLen, true); ov.setUint32(16, 0x4e4f534a, true);
  o8.set(jsonBytes, 20);
  o8.fill(0x20, 20 + jsonBytes.length, 20 + jsonLen);
  const b0 = 20 + jsonLen + 8;                        // where the binary chunk's bytes start
  if (header.bin) { ov.setUint32(20 + jsonLen, binLen, true); ov.setUint32(24 + jsonLen, 0x004e4942, true); }
  const bin = new DataView(out, b0, header.bin);
  const waits = [];
  for (const p of header.parts) {
    const src = base + (p.src ?? 0);
    if (p.k === "raw") o8.set(all.subarray(src, src + p.n), b0 + p.at);
    else if (p.k === "img") waits.push(image(p.url, get).then((b) => o8.set(b, b0 + p.at)));
    else if (p.k === "idx") {
      const n = p.count, w = p.wide ? 4 : 2;
      let hw = 0;
      for (let i = 0; i < n; i++) {
        let c = all[src + i] | (all[src + n + i] << 8);
        if (w === 4) c |= (all[src + 2 * n + i] << 16) | (all[src + 3 * n + i] << 24);
        const v = hw - (c >>> 0);
        if (v === hw) hw++;
        if (p.size === 4) bin.setUint32(p.at + i * 4, v, true);
        else if (p.size === 2) bin.setUint16(p.at + i * 2, v, true);
        else bin.setUint8(p.at + i, v);
      }
    } else if (p.k === "q") {
      const n = p.count, k = p.comps, plane = n * k;
      const f = new Float32Array(n * k);
      for (let c = 0; c < k; c++) {
        const lo = p.min[c], s = p.scale[c];
        let v = 0;
        for (let r = 0; r < n; r++) {
          const j = c * n + r, z = all[src + j] | (all[src + plane + j] << 8);
          v = (v + ((z >>> 1) ^ -(z & 1))) & 0xffff;
          f[r * k + c] = lo + v * s;
        }
      }
      o8.set(new Uint8Array(f.buffer), b0 + p.at);
    }
  }
  await Promise.all(waits);
  return out;
}
