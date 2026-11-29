// Grass and wildflowers near the camera, placed entirely on the GPU.
//
// A fixed grid of clumps follows the camera, snapped to world cells, so each clump
// keeps its place and look as the view moves. The vertex shader finds each clump's
// cell, reads a density map built from the region's data layers (biome, forest,
// wetness, slope, towns, water), sits it on the terrain triangles exactly as the
// terrain mesh draws them, and bends it in the wind. Clumps fade out with distance.
import * as THREE from "three/webgpu";
import {
  Fn, attribute, instanceIndex, uniform, vec2, vec3, float, uint, floor, fract, clamp, mix, smoothstep,
  select, textureLoad, texture, ivec2, hash, sin, cos, time, normalize, mx_noise_float, positionWorld,
  transformNormalToView, max, length,
} from "three/tsl";

const SPACING = 0.75;          // metres between clump centres
const N = 256;                 // clumps per side: a 192 m square
const FADE = 125;              // far ring: metres from the camera where it starts thinning out
const SHOW_BELOW = 230;        // camera height above ground that shows grass (the far ring ends at 220 m)

// Per-biome grass: density, dryness, flowers, height scale.
const BIOME_GRASS = {
  grassland: [1.0, 0.25, 0.55, 1.0], farmland: [0.85, 0.45, 0.2, 1.15], heath: [0.75, 0.55, 0.85, 0.6],
  wetland: [0.95, 0.05, 0.3, 1.7], woodland: [0.6, 0.3, 0.35, 0.9], "broadleaf-forest": [0.45, 0.25, 0.15, 0.8],
  "conifer-forest": [0.3, 0.35, 0.05, 0.7], taiga: [0.3, 0.4, 0.05, 0.6], "ancient-forest": [0.2, 0.2, 0.02, 0.7],
  tundra: [0.45, 0.55, 0.25, 0.45], alpine: [0.4, 0.45, 0.4, 0.4], mediterranean: [0.6, 0.6, 0.4, 0.8],
  "semi-desert": [0.2, 0.9, 0.05, 0.6], barren: [0.18, 0.95, 0.0, 0.55], blasted: [0.03, 1.0, 0.0, 0.4],
};

/** RGBA8 map: density, dryness, flowers, height scale (x0.5), one texel per terrain pixel. */
function grassMap(region, holes) {
  const { meta, heights, sizeX, sizeZ } = region;
  const W = meta.width, H = meta.height, res = meta.res_m;
  const veg = region.veg.data;
  const table = meta.biomes.map((b) => BIOME_GRASS[b] || [0, 0, 0, 0]);
  const out = new Uint8Array(W * H * 4);
  for (let r = 0; r < H; r++) {
    for (let c = 0; c < W; c++) {
      const i = r * W + c, k = i * 4, b = veg[k];
      if (b === 255) continue;                                    // town
      const g = table[b];
      if (!g || !g[0]) continue;
      const forest = veg[k + 1] / 255, wet = veg[k + 2] / 255, h = heights[i];
      const gx = (heights[r * W + Math.min(c + 1, W - 1)] - heights[r * W + Math.max(c - 1, 0)]) / (2 * res);
      const gz = (heights[Math.min(r + 1, H - 1) * W + c] - heights[Math.max(r - 1, 0) * W + c]) / (2 * res);
      const slope = 1 - 1 / Math.sqrt(1 + gx * gx + gz * gz);
      let d = g[0] * (1 - forest * 0.55);
      d *= 1 - THREE.MathUtils.smoothstep(slope, 0.18, 0.36);
      d *= 1 - THREE.MathUtils.smoothstep(h, 1350, 1650);
      out[k] = Math.round(255 * Math.min(1, d));
      out[k + 1] = Math.round(255 * Math.min(1, Math.max(0, g[1] - wet * 0.35 + (h - 600) / 4000)));
      out[k + 2] = Math.round(255 * g[2] * (1 - forest * 0.7));
      out[k + 3] = Math.round(255 * Math.min(1, g[3] * (1 + wet * 0.5) * 0.5));
    }
  }
  // No grass in patched areas (they carry their own ground) or in river beds.
  const clearRect = (x0, x1, z0, z1, test) => {
    const c0 = Math.max(0, Math.floor((x0 + sizeX / 2) / res)), c1 = Math.min(W - 1, Math.ceil((x1 + sizeX / 2) / res));
    const r0 = Math.max(0, Math.floor((z0 + sizeZ / 2) / res)), r1 = Math.min(H - 1, Math.ceil((z1 + sizeZ / 2) / res));
    for (let r = r0; r <= r1; r++) for (let c = c0; c <= c1; c++) {
      if (!test || test((c + 0.5) * res - sizeX / 2, (r + 0.5) * res - sizeZ / 2)) out[(r * W + c) * 4] = 0;
    }
  };
  for (const h of holes) clearRect(h.x0, h.x1, h.z0, h.z1);
  for (const rv of meta.water?.rivers || []) {
    const half = (rv.width_m || 20) / 2 + res * 0.6;
    const pts = rv.points;
    for (let s = 0; s + 1 < pts.length; s++) {
      const [ax, az] = pts[s], [bx, bz] = pts[s + 1];
      if (Math.max(ax, bx) < -sizeX / 2 || Math.min(ax, bx) > sizeX / 2 || Math.max(az, bz) < -sizeZ / 2 || Math.min(az, bz) > sizeZ / 2) continue;
      const dx = bx - ax, dz = bz - az, L2 = dx * dx + dz * dz || 1;
      clearRect(Math.min(ax, bx) - half, Math.max(ax, bx) + half, Math.min(az, bz) - half, Math.max(az, bz) + half, (x, z) => {
        const t = Math.min(1, Math.max(0, ((x - ax) * dx + (z - az) * dz) / L2));
        return Math.hypot(x - ax - t * dx, z - az - t * dz) < half;
      });
    }
  }
  const tex = new THREE.DataTexture(out, W, H);
  tex.colorSpace = THREE.NoColorSpace;
  tex.magFilter = THREE.LinearFilter;
  tex.minFilter = THREE.LinearFilter;
  tex.generateMipmaps = false;
  tex.needsUpdate = true;
  return tex;
}

/**
 * One clump: seven tapered blades leaning outwards, plus a flower on a stem that the
 * shader shows only on some clumps. Attributes: blade height 0..1 (for colour and wind)
 * and a flower flag.
 */
function clumpGeometry() {
  const pos = [], tip = [], flw = [], idx = [];
  let s = 7;
  const rnd = () => ((s = (s * 16807) % 2147483647) / 2147483647);
  const blade = (x, z, ang, lean, hgt, w, isFlower) => {
    const base = pos.length / 3;
    const ca = Math.cos(ang), sa = Math.sin(ang);
    const lx = Math.cos(ang + Math.PI / 2), lz = Math.sin(ang + Math.PI / 2);
    const rows = [[0, 1], [0.45, 0.78], [0.8, 0.42], [1, 0]];
    for (const [t, wk] of rows) {
      const bend = lean * t * t;
      const cx = x + ca * bend, cz = z + sa * bend, y = hgt * t * (1 - 0.15 * lean / hgt * t);
      if (wk === 0) { pos.push(cx, y, cz); tip.push(t); flw.push(isFlower); continue; }
      pos.push(cx - lx * w * wk, y, cz - lz * w * wk, cx + lx * w * wk, y, cz + lz * w * wk);
      tip.push(t, t); flw.push(isFlower, isFlower);
    }
    // rows 0..2 have two verts each (indices 0..5), the tip is 6
    idx.push(base, base + 1, base + 2, base + 1, base + 3, base + 2, base + 2, base + 3, base + 4,
      base + 3, base + 5, base + 4, base + 4, base + 5, base + 6);
  };
  for (let b = 0; b < 7; b++) {
    const a = rnd() * Math.PI * 2, r = 0.05 + rnd() * 0.33;
    blade(Math.cos(a) * r, Math.sin(a) * r, a + (rnd() - 0.5) * 1.2, 0.08 + rnd() * 0.16, 0.38 + rnd() * 0.3, 0.028 + rnd() * 0.012, 0);
  }
  // Flower: a thin stem and two crossed petal quads at its top.
  const fx = 0.12, fz = -0.06, fh = 0.5;
  blade(fx, fz, 0.4, 0.03, fh, 0.006, 1);
  for (const a of [0, Math.PI / 2]) {
    const base = pos.length / 3, r = 0.045, ca = Math.cos(a) * r, sa = Math.sin(a) * r;
    pos.push(fx - ca, fh - 0.01, fz - sa, fx + ca, fh - 0.01, fz + sa, fx + ca, fh + 0.05, fz + sa, fx - ca, fh + 0.05, fz - sa);
    tip.push(1, 1, 1, 1); flw.push(2, 2, 2, 2);
    idx.push(base, base + 1, base + 2, base, base + 2, base + 3);
  }
  // A flat cap so the flower reads from above.
  { const base = pos.length / 3, r = 0.05;
    pos.push(fx - r, fh + 0.03, fz, fx, fh + 0.03, fz - r, fx + r, fh + 0.03, fz, fx, fh + 0.03, fz + r);
    tip.push(1, 1, 1, 1); flw.push(2, 2, 2, 2);
    idx.push(base, base + 1, base + 2, base, base + 2, base + 3); }
  const geo = new THREE.InstancedBufferGeometry();
  geo.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
  geo.setAttribute("normal", new THREE.Float32BufferAttribute(new Float32Array(pos.length).map((_, i) => (i % 3 === 1 ? 1 : 0)), 3));
  geo.setAttribute("gTip", new THREE.Float32BufferAttribute(tip, 1));
  geo.setAttribute("gFlower", new THREE.Float32BufferAttribute(flw, 1));
  geo.setIndex(idx);
  geo.instanceCount = N * N;
  return geo;
}

export function buildGrass(region, holes = []) {
  const { meta, sizeX, sizeZ } = region;
  const W = meta.width, H = meta.height, res = meta.res_m;
  const hTex = new THREE.DataTexture(region.heights, W, H, THREE.RedFormat, THREE.FloatType);
  hTex.minFilter = hTex.magFilter = THREE.NearestFilter;
  hTex.generateMipmaps = false;
  hTex.needsUpdate = true;
  const gTex = grassMap(region, holes);

  const u = {
    cam: uniform(new THREE.Vector3()),
    wind: uniform(1.0),
  };

  // Terrain height exactly as the stride-2 terrain mesh draws it (two triangles per quad).
  const STRIDE = 2, nx = Math.floor((W - 1) / STRIDE) + 1, nz = Math.floor((H - 1) / STRIDE) + 1;
  const terrainY = Fn(([xz]) => {
    const g = xz.add(vec2(sizeX / 2, sizeZ / 2)).div(res).sub(0.5).div(STRIDE);
    const c = clamp(g, vec2(0, 0), vec2(nx - 1.001, nz - 1.001));
    const i = floor(c), f = c.sub(i);
    const ix = i.x.toInt().mul(STRIDE), iy = i.y.toInt().mul(STRIDE);
    const a = textureLoad(hTex, ivec2(ix, iy)).r;
    const b = textureLoad(hTex, ivec2(ix.add(STRIDE), iy)).r;
    const cc = textureLoad(hTex, ivec2(ix, iy.add(STRIDE))).r;
    const d = textureLoad(hTex, ivec2(ix.add(STRIDE), iy.add(STRIDE))).r;
    const lower = a.add(b.sub(a).mul(f.x)).add(cc.sub(a).mul(f.y));
    const upper = d.add(cc.sub(d).mul(float(1).sub(f.x))).add(b.sub(d).mul(float(1).sub(f.y)));
    return select(f.x.add(f.y).lessThan(1), lower, upper);
  });

  const geo = clumpGeometry();
  const gTip = attribute("gTip", "float"), gFlower = attribute("gFlower", "float");
  const nTex = region.normalTex;

  /**
   * One ring of clumps. Near: dense, full detail. Far: sparser clumps spread wider, so
   * the meadow carries on past the near ring and thins out gradually instead of ending
   * on a line. Clumps thin out at random as they fade, never all at once.
   */
  function field({ spacing, n, fadeIn = null, fadeOut, spread = 1 }) {
    const origin = uniform(new THREE.Vector2());
    const g = geo.clone();
    g.instanceCount = n * n;
    const m = new THREE.MeshStandardNodeMaterial({ side: THREE.DoubleSide });
    const ix = instanceIndex.mod(uint(n)).toFloat(), iz = instanceIndex.div(uint(n)).toFloat();
    const cell = origin.add(vec2(ix, iz));
    const salt = Math.round(spacing * 1000);
    const seed = cell.x.add(300000).toUint().mul(uint(73856093)).bitXor(cell.y.add(300000).toUint().mul(uint(19349663))).add(uint(salt));
    const r1 = hash(seed), r2 = hash(seed.add(uint(1))), r3 = hash(seed.add(uint(2))), r4 = hash(seed.add(uint(3)));
    const r5 = hash(seed.add(uint(4)));
    const centre = cell.add(vec2(0.5)).add(vec2(r1, r2).sub(0.5).mul(0.9)).mul(spacing);
    const gm = texture(gTex, centre.div(vec2(sizeX, sizeZ)).add(0.5)).level(0);
    const groundY = terrainY(centre);
    const dist = length(vec3(centre.x, groundY, centre.y).sub(u.cam));
    let fade = float(1).sub(smoothstep(fadeOut[0], fadeOut[1], dist));
    if (fadeIn) fade = fade.mul(smoothstep(fadeIn[0], fadeIn[1], dist));
    const grow = clamp(gm.r.sub(r3).mul(5), 0, 1);
    const visible = grow.greaterThan(0.08).and(r5.lessThan(fade));
    const hScale = gm.a.mul(2).mul(r4.mul(0.6).add(0.7)).mul(grow.mul(0.4).add(0.6)).mul(fade.mul(0.35).add(0.65));
    const hasFlower = gm.b.mul(0.5).greaterThan(r4.mul(0.9).add(hash(seed.add(uint(5))).mul(0.6)));
    const keep = select(gFlower.greaterThan(0.5), select(hasFlower, float(1), float(0)), float(1));
    // Blades widen with distance so the far field stays full instead of shimmering.
    const widen = float(1).add(dist.div(55));
    const local = attribute("position", "vec3");
    const ang = r3.mul(6.283);
    const ca = cos(ang), sa = sin(ang);
    let lp = vec3(local.x.mul(ca).sub(local.z.mul(sa)), local.y, local.x.mul(sa).add(local.z.mul(ca)));
    // Spread the clump's footprint, not its blades: blade width only grows with distance.
    const foot = vec2(lp.x, lp.z).mul(spread);
    lp = vec3(foot.x.add(lp.x.mul(widen.sub(1)).mul(0.25)), lp.y.mul(hScale), foot.y.add(lp.z.mul(widen.sub(1)).mul(0.25)));
    // Wind: a steady sway plus gusts rolling across the field.
    const gust = mx_noise_float(vec3(centre.mul(0.018).sub(vec2(time.mul(0.35), time.mul(0.12))), 0)).mul(0.5).add(0.5);
    const sway = sin(time.mul(2.1).add(centre.x.mul(0.21)).add(centre.y.mul(0.13)).add(r1.mul(6.283))).mul(0.25).add(gust.mul(0.9));
    const bend = gTip.mul(gTip).mul(sway).mul(u.wind).mul(0.22).mul(hScale);
    const world = vec3(centre.x, groundY.sub(0.04), centre.y).add(lp).add(vec3(bend, bend.mul(-0.35), bend.mul(0.45)));
    m.positionNode = select(visible.and(keep.greaterThan(0.5)), world, vec3(0, -1e5, 0));

    // Colour: lush to dry green, darker at the root, a sunlit tip; flowers in four colours.
    const dry = clamp(gm.g.add(r1.sub(0.5).mul(0.3)), 0, 1).toVarying();
    const tipV = gTip.toVarying(), flowerV = gFlower.toVarying(), pick = r2.toVarying();
    const lush = mix(vec3(0.115, 0.2, 0.045), vec3(0.2, 0.29, 0.07), r4.toVarying());
    const hay = vec3(0.42, 0.38, 0.17);
    let col = mix(lush, hay, dry);
    col = col.mul(mix(float(0.35), float(1.15), tipV));
    col = mix(col, col.add(vec3(0.07, 0.07, 0.02)), smoothstep(0.75, 1.0, tipV));
    const petal = select(pick.lessThan(0.38), vec3(0.85, 0.66, 0.06),            // buttercup
      select(pick.lessThan(0.66), vec3(0.86, 0.85, 0.8),                          // daisy
        select(pick.lessThan(0.86), vec3(0.45, 0.2, 0.55), vec3(0.22, 0.32, 0.75)))); // heather, cornflower
    m.colorNode = select(flowerV.greaterThan(1.5), petal, col);
    m.roughnessNode = float(0.78);
    m.metalnessNode = float(0);
    // Shade blades with the ground's normal so the field lights like the land under it.
    const nW = normalize(texture(nTex, positionWorld.xz.div(vec2(sizeX, sizeZ)).add(0.5)).xyz.mul(2).sub(1));
    m.normalNode = transformNormalToView(normalize(nW.add(vec3(0, 0.6, 0))));

    const mesh = new THREE.Mesh(g, m);
    mesh.frustumCulled = false;
    mesh.receiveShadow = true;
    mesh.castShadow = false;
    return { mesh, origin, spacing, n };
  }

  const rings = [
    field({ spacing: SPACING, n: N, fadeOut: [62, 92] }),
    field({ spacing: 2.0, n: 224, fadeIn: [58, 90], fadeOut: [150, FADE + 95], spread: 2.2 }),
  ];
  const group = new THREE.Group();
  for (const r of rings) group.add(r.mesh);

  function update(camera) {
    const ground = region.heightAt(camera.position.x, camera.position.z);
    group.visible = camera.position.y - ground < SHOW_BELOW;
    if (!group.visible) return;
    // Each ring is a square centred on the camera, snapped to its own cells.
    for (const r of rings) {
      r.origin.value.set(Math.floor(camera.position.x / r.spacing) - r.n / 2, Math.floor(camera.position.z / r.spacing) - r.n / 2);
    }
    u.cam.value.copy(camera.position);
  }
  return { mesh: group, update, uniforms: u };
}
