// The coasts: the land made to meet the sea where the map's coastline says it does.
//
// The coast field (sdf.png) is canon: the coastlines are drawn from the text and the land types, the forests and
// the trees all follow it. The eroded terrain does not quite: on its coarse grid, smoothed and cut, the true
// waterline (where the land crosses sea level) wanders up to a couple of km off it, often inland, the shore
// ground already tens of metres under the sea. Then the sea either stops short in a wall over sunken land or,
// filled to the true waterline, drowns the forests. So, once on load, before anything is built from the heights:
// - right along the coastline the ground takes a shore profile through sea level, so the waterline follows it;
// - on the land side, ground that lies too low rises into that profile, climbing gently inland (beaches and low
//   shores, ~15 m within 2 km);
// - on the sea side, ground standing too high sinks below the waves, shelving off.
// Pads levelled under miniatures are left as they are. Normals and curvature are recomputed where it changed.

const smooth = (a, b, x) => { const t = Math.min(Math.max((x - a) / (b - a), 0), 1); return t * t * (3 - 2 * t); };

/** `pads`: [{x, z, rOut, level}] levelled under miniatures (km). */
export function fitCoasts(atlas, pads = []) {
  const img = atlas.sdfTex.image;
  const SW = img.width, SH = img.height;
  const gl = new OffscreenCanvas(SW, SH).getContext("webgl2");
  if (!gl) return 0;
  const t = gl.createTexture();
  gl.bindTexture(gl.TEXTURE_2D, t);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, img);
  gl.bindFramebuffer(gl.FRAMEBUFFER, gl.createFramebuffer());
  gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, t, 0);
  const px = new Uint8Array(SW * SH * 4);
  gl.readPixels(0, 0, SW, SH, gl.RGBA, gl.UNSIGNED_BYTE, px);
  gl.getExtension("WEBGL_lose_context")?.loseContext();
  /** Signed km to the coast (negative at sea), bilinear like the GPU's sampling. */
  const coastAt = (x, z) => {
    const u = (x / atlas.sizeX + 0.5) * SW - 0.5, v = (z / atlas.sizeZ + 0.5) * SH - 0.5;
    const c = Math.min(Math.max(Math.floor(u), 0), SW - 2), r = Math.min(Math.max(Math.floor(v), 0), SH - 2);
    const fu = Math.min(Math.max(u - c, 0), 1), fv = Math.min(Math.max(v - r, 0), 1);
    const g = (cc, rr) => (px[(rr * SW + cc) * 4] - 128) / 4;
    return (g(c, r) * (1 - fu) + g(c + 1, r) * fu) * (1 - fv) + (g(c, r + 1) * (1 - fu) + g(c + 1, r + 1) * fu) * fv;
  };

  atlas.coastAt = coastAt;                                  // (kept: the sea rocks are placed by it, searocks.js)
  const T = atlas.terrain, W = T.width, H = T.height, res = T.res_km, hs = atlas.heightsM;
  const x0 = T.offset_km[0] - T.sizeX / 2, z0 = T.offset_km[1] - T.sizeZ / 2;
  const level = pads.filter((p) => p.level !== false);
  const onPad = (x, z) => level.some((p) => (x - p.x) ** 2 + (z - p.z) ** 2 < (p.rOut + 0.6) ** 2);
  const changed = new Uint8Array(W * H);
  let n = 0;
  for (let r = 0; r < H; r++) {
    const z = z0 + (r + 0.5) * res;
    if (Math.abs(z) > atlas.sizeZ / 2) continue;
    for (let c = 0; c < W; c++) {
      const x = x0 + (c + 0.5) * res;
      if (Math.abs(x) > atlas.sizeX / 2) continue;
      const i = r * W + c, h = hs[i];
      if (h > 26 || h < -60) continue;                     // (well inland or well out: and never a lake up in the hills)
      const k = coastAt(x, z);
      if (k > 3 || k < -3) continue;
      // One profile across the coastline, through sea level at the coastline itself: the shore climbing ~15 m in two
      // km, the bed shelving to ~45 m two km out. Right by the coast every cell takes it, so the waterline (where
      // the land crosses sea level between cells) runs along the coastline instead of stepping cell by cell;
      // further off it only lifts land lying too low, or sinks bed standing too high, fading out by 3 km.
      const prof = k > 0 ? 0.8 * k + 14.5 * smooth(0, 2.2, k) : -(1.6 * -k + 44 * smooth(0, 2.2, -k));
      let want = h;
      if (k > 0 ? h < prof : h > prof) want = h + (prof - h) * (1 - smooth(2, 3, Math.abs(k)));
      const exact = 1 - smooth(0.5, 0.9, Math.abs(k));
      want = want + (prof - want) * exact;
      if (want === h || onPad(x, z)) continue;
      hs[i] = want;
      changed[i] = 1;
      n++;
    }
  }
  if (!n) return 0;
  atlas.heightTex.needsUpdate = true;

  // Normals and curvature where the heights changed (the formula of data.js, over the cells within reach of it).
  const nc = atlas.normalCurvTex.image.data, ex = atlas.EX / 1000;
  const hAt = (c, r) => Math.max(hs[Math.min(Math.max(r, 0), H - 1) * W + Math.min(Math.max(c, 0), W - 1)], 0) * ex;
  const near = new Uint8Array(W * H);
  for (let r = 0; r < H; r++) for (let c = 0; c < W; c++) {
    if (!changed[r * W + c]) continue;
    for (let dr = -4; dr <= 4; dr++) for (let dc = -4; dc <= 4; dc++) {
      const rr = r + dr, cc = c + dc;
      if (rr >= 0 && cc >= 0 && rr < H && cc < W) near[rr * W + cc] = 1;
    }
  }
  for (let r = 0; r < H; r++) for (let c = 0; c < W; c++) {
    if (!near[r * W + c]) continue;
    const h = hAt(c, r), hl = hAt(c - 1, r), hr = hAt(c + 1, r), hu = hAt(c, r - 1), hd = hAt(c, r + 1);
    let nx = hl - hr, nz = hu - hd;
    const L = Math.hypot(nx, 2 * res, nz); nx /= L; nz /= L;
    const c1 = (hl + hr + hu + hd - 4 * h) / res;
    const c2 = (hAt(c - 4, r) + hAt(c + 4, r) + hAt(c, r - 4) + hAt(c, r + 4) - 4 * h) / (4 * res);
    const k = (r * W + c) * 4;
    nc[k] = (nx * 0.5 + 0.5) * 255; nc[k + 1] = (nz * 0.5 + 0.5) * 255;
    nc[k + 2] = Math.min(Math.max(c1 * 60 + 128, 0), 255); nc[k + 3] = Math.min(Math.max(c2 * 60 + 128, 0), 255);
  }
  atlas.normalCurvTex.needsUpdate = true;
  return n;
}
