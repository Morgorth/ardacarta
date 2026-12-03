// Normals and curvature of the exaggerated relief for a band of the terrain's rows (normals.js shares the work out).
// In: { h: Float32Array of rows r0-4 .. r1+4 (clamped to the grid), first: the first row in h, r0, r1, W, H, e, ex }.
// Out: { out: Uint8Array (r1 - r0) x W x RGBA: normal x, normal z, near curvature, broad curvature }.
self.onmessage = ({ data: { h, first, r0, r1, W, H, e, ex } }) => {
  const out = new Uint8Array((r1 - r0) * W * 4);
  // (heights above the sea, exaggerated: sea floor reads as flat sea level, as on the map)
  const g = new Float32Array(h.length);
  for (let i = 0; i < h.length; i++) g[i] = h[i] > 0 ? h[i] * ex : 0;
  const row = (r) => (Math.min(Math.max(r, 0), H - 1) - first) * W;
  const ny2 = 2 * e, inv1 = 60 / e, inv4 = 60 / (4 * e);
  let k = 0;
  for (let r = r0; r < r1; r++) {
    const o = row(r), oU = row(r - 1), oD = row(r + 1), oU4 = row(r - 4), oD4 = row(r + 4);
    for (let c = 0; c < W; c++) {
      const cl = c > 0 ? c - 1 : 0, cr = c < W - 1 ? c + 1 : W - 1;
      const cl4 = c > 3 ? c - 4 : 0, cr4 = c < W - 4 ? c + 4 : W - 1;
      const hc = g[o + c], hl = g[o + cl], hr = g[o + cr], hu = g[oU + c], hd = g[oD + c];
      const nx = hl - hr, nz = hu - hd;
      const L = Math.sqrt(nx * nx + ny2 * ny2 + nz * nz);
      const c1 = (hl + hr + hu + hd - 4 * hc) * inv1 + 128;
      const c2 = (g[o + cl4] + g[o + cr4] + g[oU4 + c] + g[oD4 + c] - 4 * hc) * inv4 + 128;
      out[k] = (nx / L * 0.5 + 0.5) * 255;
      out[k + 1] = (nz / L * 0.5 + 0.5) * 255;
      out[k + 2] = c1 < 0 ? 0 : c1 > 255 ? 255 : c1;
      out[k + 3] = c2 < 0 ? 0 : c2 > 255 ? 255 : c2;
      k += 4;
    }
  }
  self.postMessage({ out, r0 }, [out.buffer]);
};
