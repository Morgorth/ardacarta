// Fetches, decodes and packs the ground's texture sets off the page's thread (ground-material.js, loadTextureSets).
// In: { sets: [{ albedo, rough, normal }] (urls), S }. Out: progress { got } as bytes arrive, then
// { alb, nrm }: S x S x sets RGBA layers, albedo with roughness in its alpha, and normals.
self.onmessage = async ({ data: { sets, S } }) => {
  const fetchBlob = async (url) => {
    const r = await fetch(url);
    if (!r.ok) throw new Error(`${url}: HTTP ${r.status}`);
    const total = Number(r.headers.get("content-length")) || 0;
    if (total) self.postMessage({ expect: total });
    const reader = r.body.getReader(), parts = [];
    for (;;) {
      const { done, value } = await reader.read();
      if (done) break;
      parts.push(value);
      self.postMessage({ got: value.byteLength });
    }
    return new Blob(parts);
  };
  const decode = async (url) => createImageBitmap(await fetchBlob(url),
    { colorSpaceConversion: "none", premultiplyAlpha: "none", resizeWidth: S, resizeHeight: S });
  try {
    // (all at once: the browser decodes them in parallel)
    const bmps = await Promise.all(sets.map((e) => Promise.all([decode(e.albedo), decode(e.rough), decode(e.normal)])));
    const n = sets.length, alb = new Uint8Array(S * S * 4 * n), nrm = new Uint8Array(S * S * 4 * n);
    const ctx = new OffscreenCanvas(S, S).getContext("2d", { willReadFrequently: true });
    const read = (bmp) => { ctx.clearRect(0, 0, S, S); ctx.drawImage(bmp, 0, 0); bmp.close(); return ctx.getImageData(0, 0, S, S).data; };
    bmps.forEach(([ba, br, bn], i) => {
      const a = read(ba), r = read(br), o = i * S * S * 4;
      alb.set(a, o);
      for (let k = 0; k < S * S; k++) alb[o + k * 4 + 3] = r[k * 4];          // roughness into the albedo's alpha
      const nn = read(bn);
      nrm.set(nn, o);
      for (let k = 0; k < S * S; k++) nrm[o + k * 4 + 3] = 255;
    });
    self.postMessage({ alb, nrm }, [alb.buffer, nrm.buffer]);
  } catch (e) {
    self.postMessage({ error: String(e) });
  }
};
