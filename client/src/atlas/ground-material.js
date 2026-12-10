// AAA campaign-map ground: aerial texture sets blended by the land masks, tinted
// by the painted colour map, lit physically; cross-fades into the parchment map
// when zoomed far out.
import * as THREE from "three/webgpu";
import {
  texture, textureLoad, ivec2, mod, vec2, vec3, vec4, float, color, uniform, positionWorld, uv, mix, smoothstep, clamp, abs, normalize, max,
  mx_noise_float, mx_fractal_noise_float, transformNormalToView, dot, pow, fwidth, If, Fn, cameraPosition, dFdx, dFdy,
  mx_cell_noise_float, select, fract, min, mx_worley_noise_float, mx_worley_noise_vec2, log2, floor, exp2, sin, cos, step, time,
  hash, mx_noise_float as perlin, mx_fractal_noise_float as perlinFbm, mx_worley_noise_float as worleyF, mx_worley_noise_vec2 as worley2,
} from "three/tsl";

// Cheap stand-ins for the noises, for the opening ground only (groundMaterial's `flat`): a hashed value noise, a
// quarter of a gradient noise's code. The opening shader made ~100 gradient noises once inlined (46 calls, 18 of them
// three-octave sums): the driver took ~4.4 s to build it from cold. The blotches they make read alike from the
// opening height, and the whole ground, with the true noises, replaces it seconds later.
const vnoise = (q) => {
  const i = floor(q), f = fract(q), u = f.mul(f).mul(f.mul(-2).add(3));
  const h = (x, y) => hash(i.x.add(x).add(i.y.add(y).mul(57.13)));          // (a 3D point: its x and y)
  return mix(mix(h(0, 0), h(1, 0), u.x), mix(h(0, 1), h(1, 1), u.x), u.y).mul(1.4).sub(0.7);
};
const vfbm = (q, octaves = 3, lacunarity = 2, diminish = 0.5) => {
  let sum = vnoise(q);
  for (let k = 1; k < octaves; k++) sum = sum.add(vnoise(q.mul(lacunarity ** k)).mul(diminish ** k));
  return sum;
};
const CHEAP = {
  noise: vnoise, fbm: vfbm,
  worleyF: (q) => vnoise(q).mul(0.3).add(0.5),
  worley2: (q) => vec2(vnoise(q).mul(0.2).add(0.3), vnoise(q.add(17.3)).mul(0.2).add(0.7)),
};
import { cloudUniforms } from "./clouds.js";
import { detailHeight } from "./terrain-cdlod.js";
import { releaseAfterUpload } from "./data.js";
import { latitudeNode } from "./sky-cycle.js";
import { paperColorNode } from "./map-material.js";
import { snowAt } from "./weather.js";
import { shine, shineOn } from "./tree-shine.js";

const FALLBACK = {
  grassland: 0x7c8c44, steppe: 0xa39d5c, farmland: 0x9a9655, "canopy-broadleaf": 0x3f5d2b, "canopy-conifer": 0x2d462b,
  "rock-crag": 0x7a736a, cliff: 0x6b645c, scree: 0x8b8378, snow: 0xeef2f5, sand: 0xd6bd86, marsh: 0x5c6b48,
  ash: 0x4a423d, heath: 0x7b6a5d,
};

export const groundUniforms = {
  far: uniform(0),          // 0 = full 3D, 1 = parchment map
  fires: uniform(1),        // the fires of Orodruin in Gorgoroth's cracks: smouldering before TA 2954 (main.js)
  cloudShadow: uniform(0.4),
  wet: uniform(0),          // the land's wetness after rain (weather.js)
  snowy: uniform(0),        // snow lying on the land (weather.js)
  lorien: uniform(new THREE.Vector2(1e6, 1e6)),   // set from the place data (km)
  redhorn: uniform(new THREE.Vector3(1e6, 1e6, 1)),   // Caradhras: x, z, radius (km)
  political: uniform(0),    // the realms of the age washed over the land (realms.js), 0 when the history is closed
};

/** 0 on the map, 1 past its edge: the edges dissolve into the parchment (with a slightly
 * ragged, hand-cut line) instead of stopping at a hard border over empty sea. */
export function mapEdge(atlas, p) {
  const uvM = p.div(vec2(atlas.sizeX, atlas.sizeZ)).add(0.5);
  const inset = min(min(uvM.x, float(1).sub(uvM.x)), min(uvM.y, float(1).sub(uvM.y)));
  return Fn(() => {
    const v = float(0).toVar();
    If(inset.lessThan(0.045), () => {                       // the noise only where the edge is
      const rag = mx_fractal_noise_float(p.mul(0.004), 3, 2, 0.5).mul(0.008);
      v.assign(float(1).sub(smoothstep(0.004, 0.03, inset.add(rag))));
    });
    return v;
  })();
}

/** Sampler nodes for one texture set, read from the packed texture arrays
 * (albedo RGB + roughness A, normal RG) - 2 samplers for all sets. `gx`, `gy` are the
 * screen derivatives of `p`: sampling with explicit gradients lets a layer be skipped
 * (sampled inside a branch) wherever its weight is zero. Nodes are built lazily, so a
 * caller that reads only .albedo never samples the normal array, and vice versa. */
function layer(arrays, set, id, p, gx, gy, maxRung = 9, lite = false) {
  if (!set) {
    return { albedo: color(FALLBACK[id] ?? 0x808080), normal: vec3(0, 0, 1), rough: float(0.9) };
  }
  const t = set.tile_km, li = set.layer;
  // (the opening ground, lite === "flat": each photo by its average colour alone, as it reads from a few hundred km up;
  // a shader that builds in a fraction of the time while the full one builds behind it, see groundMaterial)
  if (lite === "flat") {
    const a = texture(arrays.albedo, vec2(0.5, 0.5)).depth(li).level(12);
    return { albedo: a.rgb, normal: vec3(0, 0, 1), rough: a.a };
  }
  // A ladder of scales: the photo is laid at its own size t, and again at 7t, 49t, 343t... Each
  // pixel uses the two rungs around its footprint (1-7 texels per pixel), cross-faded, so there
  // is photographic detail at every zoom instead of a flat average colour from afar. (Land
  // from the air is roughly self-similar: bushes read as copses, drainage lines as streams.)
  const tpp = abs(gx.x).add(abs(gy.x)).mul(1024 / t);               // texels per pixel at scale t
  const L7 = Math.log2(7);
  const lv = log2(tpp.max(1)).div(L7).min(maxRung);
  const k = floor(lv), f = fract(lv);
  const sA = exp2(k.mul(L7)).mul(t), sB = sA.mul(7);
  // Each rung is turned differently, so the grain of the photo doesn't line up between scales.
  const turn = (v, ang) => vec2(v.x.mul(cos(ang)).sub(v.y.mul(sin(ang))), v.x.mul(sin(ang)).add(v.y.mul(cos(ang))));
  const rung = (sc, kk) => {
    const ang = kk.mul(1.13).add(0.3);
    const q = turn(p, ang).div(sc), qx = turn(gx, ang).div(sc), qy = turn(gy, ang).div(sc);
    // No visible repeats: two copies at different offsets, chosen by a slow noise and blended
    // (after I. Quilez, "texture repetition").
    // (keep this a gradient noise: value noises here, hashed or baked, however spread, banded and softened the
    // photo across the slopes, for ~0.2 ms)
    const nn = mx_noise_float(q.mul(0.37).add(kk.mul(3.1))).mul(0.5).add(0.5).mul(5);
    const ia = floor(nn), fb = fract(nn);
    const oa = sin(vec2(3, 7).mul(ia)), ob = sin(vec2(3, 7).mul(ia.add(1)));
    const ca = texture(arrays.albedo, q.add(oa)).depth(li).grad(qx, qy);
    const cb = texture(arrays.albedo, q.add(ob)).depth(li).grad(qx, qy);
    return mix(ca, cb, smoothstep(0.25, 0.75, fb));
  };
  // (the "low" tier: one copy a rung, and the second rung read only where the two cross-fade; most pixels read once,
  // repeats a little more visible. Each rung keeps its own fixed scale: blending the scale itself instead, to save
  // the read, stretched the photo across the screen into fans of stripes that swam as the camera moved, the phones'
  // chevrons of December 2026)
  const once = (sc, kk) => {
    const ang = kk.mul(1.13).add(0.3);
    return texture(arrays.albedo, turn(p, ang).div(sc)).depth(li).grad(turn(gx, ang).div(sc), turn(gy, ang).div(sc));
  };
  let c;
  if (lite) {
    const wB = smoothstep(0.5, 0.9, f);
    const A = guarded(wB.lessThan(0.999), vec4(0), () => once(sA, k));
    const B = guarded(wB.greaterThan(0.001), vec4(0), () => once(sB, k.add(1)));
    c = mix(A, B, wB);
  }
  else {
    // Close in, the next rung up still shows through a little: large-scale variety under the detail.
    const wB = max(smoothstep(0.15, 0.85, f), float(0.3).mul(float(1).sub(smoothstep(0.0, 1.0, lv))));
    // (a rung wholly faded out is not read: a third of the land's pixels need only one)
    const A = guarded(wB.lessThan(0.999), vec4(0), () => rung(sA, k));
    const B = guarded(wB.greaterThan(0.001), vec4(0), () => rung(sB, k.add(1)));
    c = mix(A, B, wB);
  }
  // Seen from afar a texture is averaged down and its lights and darks fade: lift its contrast
  // about its own average there, so the detail still reads.
  const avg = texture(arrays.albedo, vec2(0.5, 0.5)).depth(li).level(12);
  const lift = mix(float(1), float(1.45), smoothstep(1.5, 40, tpp));
  c = vec4(avg.rgb.add(c.rgb.sub(avg.rgb).mul(lift)).max(0), c.a);
  const fineW = float(1).sub(smoothstep(0.7, 2.6, tpp));
  // (the photo's normal map only where it shows: it fades out by ~2.6 texels a pixel)
  const nrm = guarded(fineW.greaterThan(0.001), vec4(0.5, 0.5, 1, 1), () => texture(arrays.normal, p.div(t)).depth(li).grad(gx.div(t), gy.div(t)));
  return { albedo: c.rgb, normal: vec3(nrm.r.mul(2).sub(1).mul(fineW), nrm.g.mul(2).sub(1).mul(fineW), 1), rough: c.a };
}

/** Triplanar version for steep ground (crags, cliffs): with ~9x vertical exaggeration a
 * top-down projection smears rock into streaks on every mountainside. */
function triLayer(arrays, set, id, pw, n, dx, dy, lite = false) {
  if (!set) return layer(arrays, set, id, pw.xz, dx.xz, dy.xz);
  const w = pow(abs(n), vec3(4));
  const ws = w.div(w.x.add(w.y).add(w.z));
  // (the "low" tier: each projection read once, not four times)
  // (no branch per projection: skipping the faint ones measured slower, 13.0 -> 14.4 ms at 520 km)
  const X = layer(arrays, set, id, pw.zy, dx.zy, dy.zy, 9, lite), Y = layer(arrays, set, id, pw.xz, dx.xz, dy.xz, 9, lite);
  const Z = layer(arrays, set, id, pw.xy.add(17.3), dx.xy, dy.xy, 9, lite);
  const mixK = (k) => X[k].mul(ws.x).add(Y[k].mul(ws.y)).add(Z[k].mul(ws.z));
  // Side projections' tangent frames differ from the top one: keep their relief softer.
  const nrm = Y.normal.mul(ws.y).add(X.normal.add(Z.normal).mul(0.5).mul(ws.x.add(ws.z)).mul(0.6));
  return { albedo: mixK("albedo"), rough: mixK("rough"), normal: vec3(nrm.x, nrm.y, 1) };
}

/**
 * The ground's slow noise, baked once into two map-sized textures (docs/PERFORMANCE.md): fields that change over
 * kilometres were worked out for every pixel of every frame, some 20 gradient-noise evaluations a pixel, the largest
 * share of the frame. Same functions, read back with a texture fetch. Values are stored as v * 0.25 + 0.5.
 * A: the border warp (x, y), the broad light-and-shade nL, the continent's hue drift nH. B: nM, the fields' warp, and
 * the open country's two patch fields from afar.
 */
function bakeMacro(renderer, atlas, size) {
  // (one texture of three panels: A, B, and C a copy of Mordor's mask (atlas.realmTex), its own sampler gone: a
  // fragment stage may use only 16 samplers)
  const S = vec2(atlas.sizeX, atlas.sizeZ);
  const W = size * 3 + CELL_TEX;
  const rt = new THREE.RenderTarget(W, size, { depthBuffer: false, generateMipmaps: false });
  rt.texture.minFilter = rt.texture.magFilter = THREE.LinearFilter;
  // (transparent with no blending: an opaque material writes its alpha as 1, and the alpha holds a field)
  const mat = new THREE.MeshBasicNodeMaterial({ toneMapped: false, fog: false, transparent: true, blending: THREE.NoBlending,
    depthTest: false, depthWrite: false });
  const u = uv(), px = u.mul(vec2(W, size)), k = floor(px.x.div(size));
  const pu = vec2(fract(px.x.div(size)), u.y);
  const q = pu.sub(0.5).mul(S);
  const A = vec4(mx_fractal_noise_float(q.mul(0.07), 2, 2, 0.5), mx_fractal_noise_float(q.mul(0.07).add(31.7), 2, 2, 0.5),
    mx_fractal_noise_float(q.mul(0.012), 3, 2, 0.5), mx_fractal_noise_float(q.mul(0.0035), 3, 2, 0.5));
  const wq = q.add(vec2(mx_fractal_noise_float(q.mul(0.006), 2, 2, 0.5), mx_fractal_noise_float(q.mul(0.006).add(9.1), 2, 2, 0.5)).mul(32));
  const B = vec4(mx_noise_float(q.mul(0.09)), mx_fractal_noise_float(q.mul(0.03), 2, 2, 0.5), mx_fractal_noise_float(wq.mul(0.011), 3, 2, 0.5), mx_fractal_noise_float(wq.mul(0.04), 2, 2, 0.5));
  const C = atlas.realmTex ? texture(atlas.realmTex, pu) : vec4(0);
  const D = cellTile(vec2(px.x.sub(size * 3), mod(px.y, CELL_TEX)).div(CELL_TEX).mul(CELLS));
  mat.colorNode = select(k.greaterThan(2.5), D, select(k.greaterThan(1.5), C, select(k.greaterThan(0.5), B, A).mul(0.25).add(0.5)));
  const quad = new THREE.QuadMesh(mat);
  const prev = renderer.getRenderTarget();
  renderer.setRenderTarget(rt);
  quad.render(renderer);
  renderer.setRenderTarget(prev);
  mat.dispose();
  // (Mordor's mask lives on in the third panel: its own texture goes once the GPU has read it)
  const q0 = renderer.backend?.device?.queue;
  if (atlas.realmTex && q0) q0.onSubmittedWorkDone().then(() => atlas.realmTex.dispose());
  return { tex: rt.texture, size };
}

/**
 * A tile of cells, baked once (docs/PERFORMANCE.md): the copses and the forest crowns from afar each worked out two
 * Worley noises a pixel (nine cells searched each), ~4 ms of a frame. 16 x 16 cells, wrapping, on 256 x 256 texels:
 * R the distance to the nearest cell's point (jitter 0.9, the copses), G the same with jitter 0.8 (the crowns),
 * B and A a wrapping value noise over 4 and 6 cells (the copses' drift, the crowns' tint). Baked as the fourth
 * panel of bakeMacro's texture (a strip CELL_TEX wide, the tile repeating down it) and read with textureLoad.
 */
/** `fn()` only where `cond` holds, else `fallback`: costly noise worked out only where it shows (docs/PERFORMANCE.md). */
const guarded = (cond, fallback, fn) => Fn(() => {
  const v = fallback.toVar();
  If(cond, () => { v.assign(fn()); });
  return v;
})();

const CELLS = 16, CELL_TEX = 256;
/** The cell tile's colour at the bake's q (in cells, 0..CELLS): see bakeMacro. */
function cellTile(q) {
  const wrap = (c, n) => mod(c.add(n * 64), n);                 // (cells wrap round the tile)
  const f1 = (jit) => {
    const c0 = floor(q);
    let d = float(9);
    for (let j = -1; j <= 1; j++) for (let i = -1; i <= 1; i++) {
      const c = c0.add(vec2(i, j)), w = wrap(c, CELLS);
      const pt = c.add(0.5).add(vec2(mx_cell_noise_float(w), mx_cell_noise_float(w.add(vec2(37.1, 11.3)))).sub(0.5).mul(jit));
      d = min(d, q.sub(pt).length());
    }
    return d;
  };
  const vnoise = (per) => {                                    // value noise wrapping over `per` lattice cells
    const x = q.mul(per / CELLS), i0 = floor(x), f = fract(x), u2 = f.mul(f).mul(float(3).sub(f.mul(2)));
    const h = (o) => mx_cell_noise_float(wrap(i0.add(o), per).add(vec2(91.7, 3.3)));
    return mix(mix(h(vec2(0, 0)), h(vec2(1, 0)), u2.x), mix(h(vec2(0, 1)), h(vec2(1, 1)), u2.x), u2.y);
  };
  return vec4(f1(0.9).div(1.5), f1(0.8).div(1.5), vnoise(4), vnoise(6));
}
/** The baked cells at q (in cells; any range): bilinear from four texel loads, wrapping. Returns vec4 as baked. */
function cellsAt(macro, q) {
  const t = fract(q.div(CELLS)).mul(CELL_TEX).sub(0.5), i0 = floor(t), f = fract(t);
  const ld = (o) => { const c = mod(i0.add(o).add(CELL_TEX), CELL_TEX); return textureLoad(macro.tex, ivec2(c.x.toInt().add(macro.size * 3), c.y.toInt())); };
  return mix(mix(ld(vec2(0, 0)), ld(vec2(1, 0)), f.x), mix(ld(vec2(0, 1)), ld(vec2(1, 1)), f.x), f.y);
}

/** `lite` (quality.js's "low" tier): fewer texture reads and noise octaves; the same land, a little plainer close in. */
/** `flat`: the opening ground, every photo layer by its average colour (see layer()). */
export function groundMaterial(atlas, sampler, sets, clouds, { lite = false, renderer = null, flat = false } = {}) {
  // (the noises this material's own graph uses: the cheap ones on the opening ground)
  const mx_noise_float = flat ? CHEAP.noise : perlin, mx_fractal_noise_float = flat ? CHEAP.fbm : perlinFbm;
  const mx_worley_noise_float = flat ? CHEAP.worleyF : worleyF, mx_worley_noise_vec2 = flat ? CHEAP.worley2 : worley2;
  const m = new THREE.MeshPhysicalNodeMaterial();       // (physical only to cap the sheen: see specularIntensityNode)
  const p = positionWorld.xz;
  // The slow noise, baked (bakeMacro); without a renderer (tests) it is worked out here as before.
  // (baked once for the atlas: the opening ground and the full one share it)
  const macro = renderer ? (atlas.groundMacro ??= bakeMacro(renderer, atlas, lite ? 1024 : 2048)) : null;
  const cellTex = macro;
  const uvM = p.div(vec2(atlas.sizeX, atlas.sizeZ)).add(0.5);
  // (each panel read a texel clear of its seams)
  const edge = macro ? 1 / macro.size : 0;
  const panel = (uvq, i) => texture(macro.tex, vec2(uvq.x.clamp(edge, 1 - edge).add(i).mul(macro.size / (macro.size * 3 + CELL_TEX)), uvq.y));
  const mA = macro ? panel(uvM, 0).sub(0.5).mul(4) : null;
  const mB = macro ? panel(uvM, 1).sub(0.5).mul(4) : null;
  // Domain warp (a few km) so land-type borders from the 1.2 km rasters read as organic edges.
  const warp = mA ? mA.xy.mul(3.5) : lite ? vec2(mx_noise_float(p.mul(0.07)), mx_noise_float(p.mul(0.07).add(31.7))).mul(3.5)
    : vec2(mx_fractal_noise_float(p.mul(0.07), 2, 2, 0.5), mx_fractal_noise_float(p.mul(0.07).add(31.7), 2, 2, 0.5)).mul(3.5);
  const uvA = p.add(warp).div(vec2(atlas.sizeX, atlas.sizeZ)).add(0.5);
  const T = atlas.terrain;
  const uvT = p.sub(vec2(T.offset_km[0], T.offset_km[1])).div(vec2(T.sizeX, T.sizeZ)).add(0.5);
  const nc = texture(atlas.normalCurvTex, uvT);
  const nxz = nc.rg.mul(2).sub(1);
  const n0 = normalize(vec3(nxz.x, float(1).sub(nxz.dot(nxz)).max(0.0001).sqrt(), nxz.y));
  // Add the slope of the procedural detail relief (same function as the vertex shader).
  const rocky = smoothstep(0.12, 0.45, nxz.length());
  const de = 0.12;
  // Only near the camera, where the vertex shader adds the same relief (it fades by 300).
  // (the opening ground, `flat`, sees the land from its opening height: a constant distance, so the compiler drops
  // all that shows only within a few hundred km, the detail relief, the surf, the fen pools, the near ice and snow)
  const camD = flat ? float(1800) : positionWorld.distance(cameraPosition);
  const dd = Fn(() => {
    const v = vec2(0).toVar();
    If(camD.lessThan(310), () => {
      // (the gullies and the fine grain are scaled by how rocky the ground is: on gentle land only the last, faint
      // grain is left, a third of the work; the same sum as detailHeight's either way)
      If(rocky.greaterThan(0.005), () => {
        const d0 = detailHeight(p, rocky, nxz);
        v.assign(vec2(detailHeight(p.add(vec2(de, 0)), rocky, nxz).sub(d0), detailHeight(p.add(vec2(0, de)), rocky, nxz).sub(d0)));
      }).Else(() => {
        const g = (w) => mx_noise_float(w.mul(2.0)).mul(0.01);
        const d0 = g(p);
        v.assign(vec2(g(p.add(vec2(de, 0))).sub(d0), g(p.add(vec2(0, de))).sub(d0)));
      });
    });
    return v;
  })().mul(float(1).sub(smoothstep(120, 300, camD)));
  const hM = sampler.heightM(p);
  // Gullies belong to rock: on lower, grassed hillsides they would comb the turf into stripes.
  const gullyK = mix(float(0.3), float(1), smoothstep(700, 1900, hM));
  const n = normalize(n0.add(vec3(dd.x.negate().div(de), 0, dd.y.negate().div(de)).mul(gullyK.mul(0.6))));
  const slope = float(1).sub(n.y);
  const masks = texture(atlas.masksTex, uvA), masks2 = texture(atlas.masks2Tex, uvA);
  // Pads under hero models lay grass over whatever the land was (see heroes.js).
  // Unwarped: the pad must match the levelled ground exactly.
  const padS = texture(atlas.padTex, p.div(vec2(atlas.sizeX, atlas.sizeZ)).add(0.5));
  const padW = padS.r, blight = padS.g;
  const unpad = float(1).sub(padW);
  const paintRaw = mix(texture(atlas.paintTex, uvA).rgb, color(0xc2c96f), padW);
  // High country: deeper, cooler turf and rock (the painted alpine tone is chalk-pale up close).
  const paint = mix(paintRaw, paintRaw.mul(vec3(0.72, 0.74, 0.7)), smoothstep(1500, 2600, hM));
  const sdf = texture(atlas.sdfTex, uvA);
  const coast = sdf.r.mul(255).sub(128).div(4);
  const riverD = sdf.b.mul(255).div(16);

  const waterMask = float(1).sub(smoothstep(-0.6, 0.2, coast));
  const nL = (mA ? mA.z : mx_fractal_noise_float(p.mul(0.012), 3, 2, 0.5)).mul(0.5).add(0.5);
  const nM = (mB ? mB.x : mx_noise_float(p.mul(0.09))).mul(0.5).add(0.5);
  const nF = mx_noise_float(p.mul(0.8)).mul(0.5).add(0.5);

  // Screen derivatives of the world position, taken once in uniform control flow.
  const dPx = dFdx(positionWorld), dPy = dFdy(positionWorld);
  // Bare rock reads mid-grey-brown under a strong sun, not white.
  const DIM = { "rock-crag": 0.3, cliff: 0.28, scree: 0.38, sand: 0.88 };
  /** One land layer, built where it is used (inside the branch that needs it). */
  // Ash's photo is cinders and burnt twigs: laid even 7x its size it read as a field of giant straw over Gorgoroth,
  // so it stays at its own scale (from afar an even cinder tone, mottled below).
  const MAX_RUNG = { ash: 0 };
  const lay = (id) => {
    const src = id === "barren" ? "steppe" : id;
    const set = sets.byId?.[src];
    const l = id === "rock-crag" || id === "cliff"
      ? triLayer(sets.arrays, set, id, positionWorld, n, dPx, dPy, flat ? "flat" : lite)
      : layer(sets.arrays, set, src, p, dPx.xz, dPy.xz, MAX_RUNG[id] ?? 9, flat ? "flat" : lite);
    return DIM[id] ? { ...l, albedo: l.albedo.mul(DIM[id]) } : l;
  };

  // ---- weights
  const forestW = clamp(masks.r.mul(1.25), 0, 1).mul(unpad);      // (a pad's grass is open ground: no forest floor under it)
  const coniferW = float(1).sub(smoothstep(0.34, 0.45, paint.r));
  const farmW = clamp(masks.g.mul(1.1), 0, 1);
  const wetW = smoothstep(0.45, 0.85, masks.a);
  // (a pad's ash: Mordor's plains the data paints like steppe; its edge ragged, creeping out over the land)
  // (noise like this is worked out only where it shows: a fractal noise is costly, and most of the land has no ash)
  const ashPad = Fn(() => {
    const v = float(0).toVar();
    If(padS.b.greaterThan(0.002), () => { v.assign(smoothstep(0.25, 0.75, padS.b.add(mx_fractal_noise_float(p.mul(0.06), 3, 2, 0.5).mul(0.55)))); });
    return v;
  })();
  const builtW = masks2.r, burntW = max(masks2.g, ashPad), barrenW = masks2.b.mul(float(1).sub(ashPad)), dryW = masks2.a.mul(float(1).sub(ashPad));
  const steppeW = clamp(smoothstep(0.1, 0.22, paint.r.sub(paint.g.mul(0.9))).mul(0.8).add(dryW.mul(0.5)), 0, 1);
  // Slopes look ~9x steeper than they are (vertical exaggeration): low hills keep their
  // grass on all but the steepest faces; bare rock belongs to the high mountains.
  // (a little gentler on the convex spurs: benches and shoulders keep their alpine turf)
  const rockT = mix(float(0.3), float(0.14), smoothstep(500, 1800, hM));
  const rockW = smoothstep(rockT, rockT.add(0.16), slope.add(nF.sub(0.5).mul(0.08))).mul(unpad);
  const cliffW = smoothstep(rockT.add(0.2), rockT.add(0.38), slope).mul(unpad);
  const screeW = smoothstep(0.06, 0.14, slope).mul(smoothstep(1300, 1900, hM)).mul(float(1).sub(rockW)).mul(unpad);
  // Summer snow caps only the highest peaks (snowline ~3400-3950 m), never steep faces.
  // Snow lies in hollows and on gentle tops; ridges and faces stay windswept rock, and
  // the snowline breaks into patches rather than a sheet.
  // Terrain curvature (precomputed): valleys concave, ridges convex, at two scales.
  const c1 = nc.b.sub(128 / 255).mul(255 / 60), c2 = nc.a.sub(128 / 255).mul(255 / 60);
  const valley = clamp(c1.mul(1.6).add(c2.mul(0.9)), 0, 1);
  const ridge = clamp(c1.mul(-1.6).add(c2.mul(-0.9)), 0, 1);
  // The gullies the drainage carved (pipeline/arda/streampower.py): the fine-scale hollows.
  const gully = clamp(c1.mul(2.2), 0, 1);
  const snowNoise = nM.sub(0.5).mul(650).add(nF.sub(0.5).mul(220));
  // Snow lies longest in the gullies, where it drifts and the sun reaches least, so below the
  // caps it runs down them in streaks (couloirs, even on steep faces); spurs and ridges between
  // them stay windswept rock.
  // (the snowline rises toward the warm south: ~110 m a degree south of the Misty Mountains' latitude, so only the
  // White Mountains' highest tops keep snow; and Mordor's ranges, in the Shadow's heat and reek, keep none)
  const snowLat = latitudeNode(p.y);
  const snowRise = max(float(49.5).sub(snowLat), 0).mul(110);
  const noSnowMordor = float(1).sub(macro && atlas.realmTex ? smoothstep(0.08, 0.3, panel(uvM, 2).a) : float(0));
  let snowW = smoothstep(snowRise.add(3550), snowRise.add(4100), hM.add(snowNoise).add(masks.b.mul(120)).add(gully.mul(gully).mul(600)).sub(ridge.mul(300)))
    .mul(float(1).sub(smoothstep(gully.mul(0.4).add(0.2), gully.mul(0.4).add(0.4), slope)));
  snowW = snowW.mul(float(1).sub(ridge.mul(0.5))).mul(float(0.75).add(valley.mul(0.5)).min(1));
  // Caradhras the Redhorn (FR II-3): its bare sides dull red as if stained with blood, its head white with snow.
  const redD = p.sub(groundUniforms.redhorn.xy).length();
  const redhornW = float(1).sub(smoothstep(groundUniforms.redhorn.z.mul(0.6), groundUniforms.redhorn.z.mul(1.1),
    redD.add(nM.sub(0.5).mul(3))));
  snowW = snowW.max(smoothstep(4380, 4700, hM.add(snowNoise.mul(0.4))).mul(float(1).sub(smoothstep(0.55, 0.85, slope))).mul(redhornW));
  // Glaciers: where the climate holds snow (the cold northern and central ranges, not the Ephel
  // Dúath), ice fills the heads of the broad high valleys and creeps down them in tongues below
  // the snowline, deepest in the widest valleys. Not on steep faces: those shed their snow.
  const broad = clamp(c2.mul(1.4), 0, 1);
  const glacierW = smoothstep(snowRise.add(2950), snowRise.add(3450), hM.add(snowNoise.mul(0.5)).add(broad.mul(350)))
    .mul(smoothstep(0.2, 0.55, broad)).mul(float(1).sub(smoothstep(0.32, 0.55, slope)))
    .mul(smoothstep(0.3, 0.8, masks.b)).mul(unpad);
  // Above the snowline a glacier is buried in snow; below it, its tongue is bare blue-grey ice.
  const tongueW = glacierW.mul(float(1).sub(snowW));
  snowW = snowW.max(glacierW).mul(noSnowMordor);
  // The ice waste of the far north (Forodwaith, where the cold of Morgoth lingers: Appendix A I): the land-type map
  // paints ice near-white, a colour no other land has (its darkest channel ~0.84; tundra ~0.43, desert ~0.35). Snow and
  // ice lie over it, thinner in places where the wind scours the ground, never on steep rock.
  const iceW = smoothstep(0.62, 0.8, min(paintRaw.r, min(paintRaw.g, paintRaw.b))).mul(unpad)
    .mul(mix(float(0.72), float(1), smoothstep(0.25, 0.7, nM))).mul(float(1).sub(smoothstep(0.32, 0.6, slope)));
  snowW = snowW.max(iceW);
  // The tundra between the ice and the woods (the paint's darkest channel ~0.43: tundra alone): snow lying on in the
  // hollows and the lee of the hills in patches, bare brown-grey ground between.
  const tundraW = smoothstep(0.37, 0.43, min(paintRaw.r, min(paintRaw.g, paintRaw.b))).mul(float(1).sub(smoothstep(0.55, 0.7, min(paintRaw.r, min(paintRaw.g, paintRaw.b)))))
    .mul(unpad).mul(float(1).sub(smoothstep(0.3, 0.55, slope)));
  snowW = snowW.max(tundraW.mul(smoothstep(0.5, 0.75, nM.mul(0.65).add(valley.mul(0.7)).add(nF.mul(0.15)))).mul(0.85));

  // ---- Coasts: sand on the low, gentle ground along the sea, climbing further up some shores than others; shingle
  // and stones where the shore steepens and along rocky stretches. By true height (the waterline is where the land
  // crosses sea level) and the unwarped coast, so they meet the sea exactly.
  const coastU = texture(atlas.sdfTex, p.div(vec2(atlas.sizeX, atlas.sizeZ)).add(0.5)).r.mul(255).sub(128).div(4);
  // (only by the sea: these were worked out over the whole land, for nothing inland)
  const shoreNN = guarded(coastU.lessThan(3.6), vec2(0.5, 0.5),
    () => vec2(mx_noise_float(p.mul(0.22)), mx_noise_float(p.mul(0.8).add(7.3))).mul(0.5).add(0.5));
  const shoreN = shoreNN.x, shoreN2 = shoreNN.y;
  // (wider from afar, so a coast keeps its rim of sand a few pixels across, as a campaign map's do)
  const beachTop = mix(float(1.5), float(9), shoreN.mul(shoreN)).mul(float(1).add(smoothstep(90, 700, camD).mul(1.6)));
  const shoreW = float(1).sub(smoothstep(2.0, 3.5, coastU))                        // by the sea (not inland basins)
    .mul(float(1).sub(smoothstep(beachTop, beachTop.add(4), hM))).mul(smoothstep(-6, -1, hM))
    .mul(float(1).sub(smoothstep(0.07, 0.17, slope))).mul(unpad);
  const stony = smoothstep(0.55, 0.7, shoreN2.mul(0.7).add(shoreN.oneMinus().mul(0.3)).add(slope.mul(2.5)));
  const beachW = shoreW.mul(float(1).sub(stony));
  const shingleW = shoreW.mul(stony).mul(0.85);

  // ---- albedo, normal, roughness: layered from grass up, each layer sampled only where
  // its weight is above zero (most pixels need two or three of the thirteen sets).
  const NRM = (l) => l.normal;
  const canopy = (get) => mix(get(lay("canopy-broadleaf")), get(lay("canopy-conifer")), coniferW);
  const STACK = [
    ["steppe", steppeW], ["sand", smoothstep(0.85, 0.98, dryW)], ["barren", barrenW.mul(0.8)],
    ["farmland", farmW.mul(0.9)], ["marsh", wetW.mul(0.7)], [canopy, forestW], ["ash", burntW],
    ["farmland", builtW.mul(0.6)], ["sand", beachW], ["scree", shingleW], ["scree", screeW], ["rock-crag", rockW], ["cliff", cliffW],
    ["snow", snowW],
  ];
  /** Run the stack for one reading of the layers (`get`: the albedo and roughness, or the normal, of a layer). */
  // (a photo the stack lays twice, the sand, the farmland, the scree, and the barren land on the steppe's photo, is
  // built once, where either of its weights shows, and both mixes read it: each layer's code is long)
  const SAME = { barren: "steppe" };
  const keyOf = (what) => (typeof what === "function" ? null : SAME[what] ?? what);
  const stacked = (get, type) => Fn(() => {
    const ws = STACK.map(([, w]) => w.toVar());          // weights first, outside the branches
    const zero = type === "vec4" ? vec4(0) : vec3(0);
    const acc = zero.toVar();
    acc.assign(get(lay("grassland")));
    const shared = new Map();
    STACK.forEach(([what], i) => {
      const k = keyOf(what), at = STACK.flatMap(([w2], j) => (keyOf(w2) === k && k ? [j] : []));
      if (at.length < 2 || shared.has(k)) return;
      const v = zero.toVar();
      const any = at.map((j) => ws[j].greaterThan(0.003)).reduce((a, b) => a.or(b));
      If(any, () => { v.assign(get(lay(what))); });
      shared.set(k, v);
    });
    STACK.forEach(([what], i) => {
      If(ws[i].greaterThan(0.003), () => {
        const v = typeof what === "function" ? what(get) : shared.get(keyOf(what)) ?? get(lay(what));
        acc.assign(mix(acc, v, ws[i]));
      });
    });
    return acc;
  })();
  // The albedo and the roughness in one stack (a vec4: rgb the layer's albedo, its contrast lift and DIM included; a
  // its roughness, as before): mix() works channel by channel, so each comes out exactly as from a stack of its own, and
  // every layer's photo is read and built once instead of twice (the ground's shader was ~330 KB, some 15 s for a
  // laptop's driver to build from cold). (An earlier merge "came out lighter", docs/PERFORMANCE.md rule 13: check the
  // ash plains against ?ground=full on the old commit when changing this.)
  const AR = (l) => vec4(l.albedo, l.rough);
  const ar = stacked(AR, "vec4");
  const g = { albedo: ar.rgb, rough: ar.a, normal: stacked(NRM, "vec3") };

  // Barren land (the Brown Lands, the Dagorlad, the wastes of Mordor) uses the dry steppe photo,
  // dulled to dead brown ground (the heath photo is purple heather).
  g.albedo = mix(g.albedo, g.albedo.mul(vec3(0.92, 0.8, 0.62)), barrenW.mul(0.8));
  // Tint by the painted colour map so regions keep their identity (rock and snow less so).
  const tintAmt = float(0.55).mul(float(1).sub(rockW.add(screeW).min(1).mul(0.6))).mul(float(1).sub(snowW)).mul(float(1).sub(shoreW.mul(0.75)));
  let albedo = mix(g.albedo, g.albedo.mul(paint).mul(1.65), tintAmt);
  albedo = albedo.mul(mix(float(0.82), float(1.14), nL));
  // Continent-scale hue drift: no two regions share exactly the same green.
  const nH = (mA ? mA.w : mx_fractal_noise_float(p.mul(0.0035), 3, 2, 0.5)).mul(0.5).add(0.5);
  albedo = albedo.mul(mix(vec3(0.93, 1.02, 0.9), vec3(1.07, 0.98, 0.9), nH));
  // Valleys darker and lusher, ridges lighter and barer: reads the erosion at any zoom.
  albedo = mix(albedo, albedo.mul(vec3(0.78, 0.86, 0.74)), valley.mul(0.8));
  // The ash plains: drifts of darker cinder and rust-brown slag, a few km across, so the even cinder tone is not flat.
  const cinder = Fn(() => {
    const v = float(0.5).toVar();
    If(burntW.greaterThan(0.001), () => { v.assign(mx_fractal_noise_float(p.mul(0.11), 3, 2, 0.55).mul(0.5).add(0.5)); });
    return v;
  })();
  albedo = mix(albedo, mix(albedo.mul(vec3(0.62, 0.6, 0.6)), albedo.mul(vec3(1.18, 0.98, 0.84)), smoothstep(0.3, 0.75, cinder)),
    burntW.mul(0.85));
  albedo = mix(albedo, albedo.mul(1.18).add(0.02), ridge.mul(0.7).mul(float(1).sub(snowW)).mul(float(1).sub(rockW.mul(0.7))));
  // Bare rock reads cool grey-blue against the turf; its crests catch the light and its gullies
  // fall into shadow (a cheap ambient occlusion), so every spur stands out from an oblique view.
  const bare = rockW.max(cliffW).mul(float(1).sub(snowW));
  albedo = mix(albedo, albedo.mul(vec3(0.94, 1.0, 1.1)).mul(1.15), bare);
  albedo = albedo.mul(mix(float(1), float(1.3), ridge.mul(bare)));
  albedo = albedo.mul(float(1).sub(gully.mul(smoothstep(400, 1400, hM)).mul(mix(float(0.3), float(0.5), bare))));
  // Glacier ice: blue-white, whiter where it lies thickest, with faint bands across its flow
  // (ogives, ~1 km apart) where it pours down its valley.
  const along = dot(p, normalize(nxz.add(vec2(0.0001, 0.0001))));
  const ogive = sin(along.mul(Math.PI * 2 / 1.1).add(nM.mul(4))).mul(0.5).add(0.5);
  const iceCol = mix(color(0x6f93a8), color(0xaec6d3), ogive.mul(0.6).add(broad.mul(0.4)));
  albedo = mix(albedo, iceCol, tongueW.mul(0.9));

  // ---- From above: a stylised patchwork that survives zooming out (the photo textures fade
  // to their average colour there), like the fields, meadows and copses painted on a campaign map.
  const mid = smoothstep(60, 240, camD).mul(float(1).sub(groundUniforms.far));
  const open = float(1).sub(forestW).mul(float(1).sub(rockW)).mul(float(1).sub(snowW)).mul(float(1).sub(waterMask)).mul(float(1).sub(shoreW));
  // Fields: warped, rotated cells (~5 x 3.5 km, larger than life so they read) framed by hedgerows.
  const fwarp = (mB ? mB.y : mx_fractal_noise_float(p.mul(0.03), 2, 2, 0.5)).mul(1.3);
  const rp2 = vec2(p.x.mul(0.86).sub(p.y.mul(0.5)), p.x.mul(0.5).add(p.y.mul(0.86)));
  const fq = rp2.div(vec2(5.5, 3.6)).add(vec2(fwarp, fwarp.mul(0.7)));
  const cid = mx_cell_noise_float(fq);
  const ff = fract(fq);
  const edgeKm = min(min(ff.x, float(1).sub(ff.x)).mul(5.5), min(ff.y, float(1).sub(ff.y)).mul(3.6));
  const hedge = float(1).sub(smoothstep(0.1, 0.32, edgeKm));
  // (sRGB hex: color() converts to the linear space the shader works in.)
  // (mostly green: pasture and meadow, the Shire's "well-farmed countryside" with its hedgerows (Prologue); wheat,
  // hay and ploughland in fewer fields: in half gold and brown the farmland read dry and olive, not green)
  const fieldCol = select(cid.lessThan(0.14), color(0xa8933f),                      // ripening wheat
    select(cid.lessThan(0.58), color(0x5f8a33),                                      // pasture
      select(cid.lessThan(0.8), color(0x7c9c42),                                     // meadow
        select(cid.lessThan(0.9), color(0x9a9450), color(0x7d5f3c)))));              // hay, ploughed
  const farmMid = farmW.mul(open).mul(mid);
  albedo = mix(albedo, fieldCol.mul(mix(float(0.85), float(1.1), nM)), farmMid.mul(0.6));
  // close in too: the farm photo's straw cast turned toward green grass
  albedo = mix(albedo, albedo.mul(vec3(0.82, 1.08, 0.72)), farmW.mul(open).mul(0.75));
  albedo = mix(albedo, color(0x34482a), hedge.mul(farmMid).mul(0.55));
  // Meadows and copses on open grassland; a speckled canopy over the woods.
  const grassMid = float(1).sub(farmW).mul(open).mul(mid);
  const meadow = guarded(grassMid.greaterThan(0.004), float(0.5), () => mx_fractal_noise_float(p.mul(0.13), 3, 2, 0.5).mul(0.5).add(0.5));
  albedo = albedo.mul(mix(float(1), mix(float(0.86), float(1.12), meadow), grassMid));
  // Copses: round clumps a few pixels across at any zoom (two sizes cross-fade per doubling of
  // distance), gathered in drifts where the land is wooded-ish, sparse elsewhere.
  const copse = Fn(() => {
    const v = float(0).toVar();
    If(grassMid.greaterThan(lite ? 2 : 0.02), () => {       // (none on the "low" tier)
      const lv = log2(camD.mul(0.009).div(1.8)).max(0);
      const l0 = floor(lv), t = fract(lv);
      const clump = (sz) => {
        const q = p.div(sz).add(fwarp.mul(0.4));
        const ce = cellTex ? cellsAt(cellTex, q) : null;
        const d = ce ? ce.r.mul(1.5) : mx_worley_noise_float(q, 0.9);
        const drift = smoothstep(-0.15, 0.45, ce ? ce.b.mul(2).sub(1) : mx_noise_float(q.mul(0.21).add(5.3)));
        return float(1).sub(smoothstep(0.2, 0.3, d)).mul(drift);
      };
      const s0 = exp2(l0).mul(1.8);
      v.assign(mix(clump(s0), clump(s0.mul(2)), t));
    });
    return v;
  })();
  const lush = float(1).sub(steppeW).mul(float(1).sub(barrenW)).mul(float(1).sub(burntW)).mul(float(1).sub(smoothstep(0.4, 0.8, dryW)));
  albedo = mix(albedo, color(0x2c4424), copse.mul(grassMid).mul(lush).mul(0.7));   // no copses in dry or barren land

  // ---- Open country from afar: broad, soft patches (tens of km, domain-warped so their edges
  // wander) of lush green, olive, dry gold and sage over the photo texture, as open land varies
  // from high up. Multiplied in, so each region keeps its painted hue.
  const openFar = grassMid.mul(smoothstep(120, 600, camD)).mul(float(1).sub(wetW));
  const patch = Fn(() => {
    const v = vec3(1).toVar();
    If(openFar.greaterThan(0.01), () => {
      const wq = mB ? null : p.add(vec2(mx_fractal_noise_float(p.mul(0.006), 2, 2, 0.5), mx_fractal_noise_float(p.mul(0.006).add(9.1), 2, 2, 0.5)).mul(32));
      const n1 = (mB ? mB.z : mx_fractal_noise_float(wq.mul(0.011), 3, 2, 0.5)).mul(0.5).add(0.5);     // ~90 km
      const n2 = (mB ? mB.w : mx_fractal_noise_float(wq.mul(0.04), 2, 2, 0.5)).mul(0.5).add(0.5);      // ~25 km
      let pal = mix(color(0x5a8a30), color(0x86904a), smoothstep(0.3, 0.7, n1));          // lush .. olive
      pal = mix(pal, color(0xb0a457), smoothstep(0.56, 0.86, n2).mul(smoothstep(0.35, 0.65, n1).mul(0.6).add(0.4)));   // dry gold
      pal = mix(pal, color(0x6c8c62), smoothstep(0.62, 0.82, float(1).sub(n2)).mul(0.55));                              // sage
      v.assign(pal.div(color(0x7a8d45)));
    });
    return v;
  })();
  albedo = albedo.mul(mix(vec3(1), patch, openFar.mul(0.4)));     // light: the photo texture carries the detail now
  // The climate in the land's colour, from afar as close in (the painted map's tint alone was lost under the photo
  // textures): open land cooler, greyer and more olive toward the cold north (north Eriador, Angmar, the feet of the
  // Grey Mountains: the cold of Morgoth, Appendix A I), warmer and drier toward the hot south of Harondor and Harad.
  {
    const lat = latitudeNode(p.y);
    const openLand = float(1).sub(forestW.mul(0.7)).mul(float(1).sub(snowW)).mul(float(1).sub(waterMask)).mul(float(1).sub(rockW));
    const coldK = smoothstep(52.3, 56.5, lat).mul(openLand);
    const lumA = dot(albedo, vec3(0.3, 0.55, 0.15));
    albedo = mix(albedo, mix(albedo, vec3(lumA), 0.5).mul(vec3(0.95, 1.0, 0.96)), coldK.mul(0.6));
    const warmK = float(1).sub(smoothstep(37.5, 41.5, lat)).mul(openLand);
    albedo = mix(albedo, albedo.mul(vec3(1.1, 1.0, 0.78)), warmK.mul(0.4));
  }
  // ---- Mordor (the outlines from the pipeline, atlas.realmTex: R Mordor, G Gorgoroth, B Nurn). "A land of dust and
  // ash", dead and grey-brown under the reek; the plateau of Gorgoroth a waste of cinders and slag, pits and rubble,
  // cracked where the fires of Orodruin glow through (RotK VI-2, VI-3); the slave-fields of Nurn about its bitter sea,
  // tilled but joyless (RotK VI-2). The ash and blight textures alone read as a dark carpet and a green patchwork.
  let lavaGlow = float(0), mordorMatte = float(0);
  if (atlas.realmTex) {
    // (only within a box about Mordor: this noise ran over the whole map, for nothing outside it)
    const ob = (() => {
      const pts = (atlas.meta.outlines?.mordor || []).flatMap((poly) => (poly[0]?.length > 2 ? poly[0] : poly));
      if (!pts.length) return [1e5, 1e5, -1e5, -1e5];
      const xs = pts.map((q) => q[0]), zs = pts.map((q) => q[1]), M = 150;
      return [Math.min(...xs) - M, Math.min(...zs) - M, Math.max(...xs) + M, Math.max(...zs) + M];
    })();
    const inBox = p.x.greaterThan(ob[0]).and(p.y.greaterThan(ob[1])).and(p.x.lessThan(ob[2])).and(p.y.lessThan(ob[3]));
    // (the outlines are sketches with straight sides: read through a wide wander of their own, so the edge runs ragged;
    // the east is open, no mountains bound it: there the edge wanders wide and the ash creeps out in patches over
    // the land beyond, so no straight line shows; west, north and south the mountains are the edge)
    const openE = smoothstep(930, 1010, p.x);
    const realm = Fn(() => {
      const v = vec4(0).toVar();
      If(inBox, () => {
        const rw = vec2(mx_noise_float(p.mul(0.012)), mx_noise_float(p.mul(0.012).add(17.7))).mul(28)
          .add(vec2(mx_noise_float(p.mul(0.05).add(3.3)), mx_noise_float(p.mul(0.05).add(9.1))).mul(7));
        const rwE = vec2(mx_noise_float(p.mul(0.0055).add(5.5)), mx_noise_float(p.mul(0.0055).add(31.3))).mul(openE.mul(95));
        const ru = p.add(rw).add(rwE).div(vec2(atlas.sizeX, atlas.sizeZ)).add(0.5);
        v.assign(macro ? panel(ru, 2) : texture(atlas.realmTex, ru));
      });
      return v;
    })();
    const creep = Fn(() => {
      const v = float(0).toVar();
      If(realm.a.mul(openE).greaterThan(0.002), () => {
        v.assign(smoothstep(0.05, 0.45, mx_fractal_noise_float(p.mul(0.016).add(8.8), 3, 2, 0.5).mul(0.5).add(0.5).sub(0.25))
          .mul(realm.a).mul(openE).mul(0.75));
      });
      return v;
    })();
    const doomAt = (() => { const d = atlas.meta.places.find((q) => q.id === "place/mount-doom"); return d ? vec2(d.x, d.z) : vec2(1e5, 1e5); })();
    // (and the mountains about it, high up: the Ash Mountains and the Mountains of Shadow, grey, not green)
    const mordorK = max(max(realm.r, creep), realm.a.mul(smoothstep(500, 1100, hM)).mul(0.85)).mul(float(1).sub(waterMask));
    // (the colour so far goes in as an argument: read from outside, the branch's own result fed back into it)
    const out = Fn(([alb]) => {
      const v = vec4(alb, 0).toVar();
      If(mordorK.greaterThan(0.004), () => {
        const lumA = dot(alb, vec3(0.3, 0.55, 0.15));
        const dust = mx_fractal_noise_float(p.mul(0.085), 3, 2, 0.5).mul(0.5).add(0.5);
        const grit = mx_noise_float(p.mul(0.9)).mul(0.5).add(0.5);
        // dead land: the colour drained to ash-grey and dun, pale dust in drifts, darker stony ground between
        // (and wide stains across it, darker and browner, so it is no even grey felt from afar)
        const stain = mx_fractal_noise_float(p.mul(0.021).add(1.7), 3, 2, 0.5).mul(0.5).add(0.5);
        const ashen = vec3(lumA.mul(0.24).add(0.03)).mul(mix(vec3(1.0, 0.88, 0.78), vec3(0.95, 0.78, 0.62), stain))
          .mul(mix(float(0.62), float(1.18), smoothstep(0.3, 0.8, dust))).mul(mix(float(0.7), float(1.05), smoothstep(0.25, 0.7, stain)))
          .mul(mix(float(0.9), float(1.04), grit));
        let a = mix(alb, ashen, mordorK.mul(0.88));
        // Nurn: its fields kept, but grim: olive and dun, no green
        a = mix(a, vec3(0.085, 0.08, 0.042).mul(mix(float(0.75), float(1.2), dust)).mul(mix(float(0.85), float(1.1), stain)), realm.b.mul(0.7));
        // Gorgoroth: black cinder and slag, grey ash drifting over it, pits ringed with darker rubble
        const drift = mx_fractal_noise_float(p.mul(0.23).add(4.1), 3, 2, 0.55).mul(0.5).add(0.5);
        const pits = mx_worley_noise_vec2(p.mul(0.18));
        const pitRim = smoothstep(0.07, 0.0, pits.x).mul(0.22).mul(smoothstep(0.45, 0.7, drift));   // (a few, not a pattern)
        // (linear values: 0.13 already reads light grey under a full sun)
        const cinder = mix(vec3(0.026, 0.023, 0.022), vec3(0.046, 0.041, 0.038), smoothstep(0.55, 0.95, drift)).mul(float(1).sub(pitRim));
        const gorg = realm.g.mul(mordorK);
        a = mix(a, cinder, gorg);        // (all of it: a share of the pale land below showed through as white blotches)
        // the fissures: cracks in the slag where the fire beneath shows, hotter toward Orodruin
        // (jagged: the cells warped; sparse: only stretches of their borders; and only about the mountain)
        const wq = p.add(vec2(mx_noise_float(p.mul(0.6)), mx_noise_float(p.mul(0.6).add(4.4))).mul(1.4));
        const cells = mx_worley_noise_vec2(wq.mul(0.3).add(vec2(7.3, 1.9)));
        const sparse = smoothstep(0.55, 0.72, mx_noise_float(p.mul(0.12).add(2.2)).mul(0.5).add(0.5));
        const crack = smoothstep(0.03, 0.0, cells.y.sub(cells.x)).mul(sparse).mul(gorg);
        const nearDoom = float(1).sub(smoothstep(6, 70, p.sub(doomAt).length()));
        const glow = crack.mul(nearDoom).mul(groundUniforms.fires);
        a = a.mul(float(1).sub(crack.mul(0.5)));
        v.assign(vec4(a, glow));
      });
      return v;
    })(albedo);
    albedo = out.rgb;
    lavaGlow = out.a;
    mordorMatte = mordorK;                 // (dust and cinder take no sheen: the ash texture's own made pale glints)
  }
  // Caradhras's rock, scree and earth reddened (its snow stays white).
  const redRock = redhornW.mul(rockW.add(cliffW).add(screeW).add(0.35).min(1)).mul(float(1).sub(snowW));
  albedo = mix(albedo, dot(albedo, vec3(0.3, 0.55, 0.15)).mul(vec3(1.45, 0.6, 0.47)).add(vec3(0.025, 0.0, 0.0)),
    redRock.mul(0.85));
  // The golden wood: mallorn canopy over Lothlórien (the forest draws its trees gold there too).
  const lorienW = float(1).sub(smoothstep(42, 58, p.sub(groundUniforms.lorien).length())).mul(forestW);
  albedo = mix(albedo, mix(color(0x8a6a14), color(0xb88a24), nM), lorienW.mul(0.75));
  const canopyMid = guarded(forestW.mul(mid).greaterThan(0.004), float(0.5), () => mx_fractal_noise_float(p.mul(0.7), 2, 2, 0.5).mul(0.5).add(0.5));
  // Woods from afar: the trees themselves are drawn only within ~260 km of the eye, so beyond
  // that paint tree crowns a few pixels across (they grow with distance: two sizes cross-fade
  // per doubling), each lit from the north-west with a dark gap around it, as on a painted map.
  const crownW = forestW.mul(smoothstep(140, 320, camD)).mul(float(1).sub(groundUniforms.far));
  const crowns = Fn(() => {
    const v = float(1).toVar();
    If(crownW.greaterThan(0.02), () => {
      const lv = log2(camD.mul(0.011).div(0.5)).max(0);
      const l0 = floor(lv), t = fract(lv);
      const crown = (s) => {
        const q = p.div(s);
        const ce = cellTex ? cellsAt(cellTex, q.add(5.5)) : null;
        const d = ce ? ce.g.mul(1.5) : mx_worley_noise_float(q, 0.8);
        const dome = float(1).sub(smoothstep(0.3, 0.62, d));
        const tint = (ce ? ce.a.mul(2).sub(1) : mx_noise_float(q.mul(0.37))).mul(0.12);   // crown to crown, a little lighter or darker
        return mix(float(0.42), float(1.12), dome).add(tint.mul(dome));
      };
      const s0 = exp2(l0).mul(0.5);
      v.assign(mix(crown(s0), crown(s0.mul(2)), t));
    });
    return v;
  })();
  // (the fine speckle gives way to the painted crowns as they take over)
  albedo = albedo.mul(mix(float(1), mix(float(0.72), float(1.15), canopyMid), forestW.mul(mid).mul(0.8).mul(float(1).sub(crownW))));
  albedo = albedo.mul(mix(float(1), crowns, crownW.mul(0.9)));
  albedo = mix(albedo, albedo.mul(vec3(1.2, 1.42, 0.82)), crownW.mul(0.75).mul(float(1).sub(lorienW)));     // a living green canopy, not a teal ink blot

  // ---- From afar: shaded relief, as on a printed map. The land's slopes are far too gentle
  // to shade themselves at this scale, so for the shading only they are exaggerated (more the
  // further out), then softly limited so the mountains don't go black and white. Light from
  // the north-west, as the sun and the old maps have it.
  // Slopes are measured across a few pixels' footprint (wider further out), so the shading
  // shows the shape of the land, not the grain of the height grid.
  const reliefW = smoothstep(150, 900, camD);
  const hs = Fn(() => {
    const v = float(1).toVar();
    If(reliefW.greaterThan(0.01), () => {
      const d = camD.mul(0.0035).max(1.2);                                   // km
      const hx = sampler.heightM(p.add(vec2(d, 0))).sub(hM);              // forward differences (hM is here already)
      const hz = sampler.heightM(p.add(vec2(0, d))).sub(hM);
      const Z = mix(float(10), float(28), smoothstep(300, 2200, camD));
      const gS = vec2(hx, hz).div(d.mul(1000)).mul(Z);                        // exaggerated rise per run
      const gC = gS.div(gS.length().mul(0.45).add(1));
      const ne = normalize(vec3(gC.x.negate(), 1, gC.y.negate()));
      const Ld = normalize(vec3(-0.5, 0.75, -0.6));
      v.assign(clamp(dot(ne, Ld).div(Ld.y), 0.3, 1.45));
    });
    return v;
  })();
  albedo = albedo.mul(mix(float(1), hs, reliefW.mul(0.85).mul(float(1).sub(waterMask))));
  // A touch less saturated from afar: greens that read as land, not lime.
  // Blighted ground under a pad: drained of colour, grey-green and darker; its edge ragged and
  // mottled, so the blight creeps out over the land instead of lying on it as a disc.
  const blightE = Fn(() => {
    const v = float(0).toVar();
    If(blight.greaterThan(0.002), () => { v.assign(smoothstep(0.2, 0.8, blight.add(mx_fractal_noise_float(p.mul(0.45), 2, 2, 0.5).mul(0.6)))); });
    return v;
  })();
  albedo = mix(albedo, vec3(dot(albedo, vec3(0.3, 0.55, 0.15))).mul(vec3(0.6, 0.64, 0.58)), blightE.mul(0.85));
  const luma = dot(albedo, vec3(0.3, 0.55, 0.15));
  albedo = mix(albedo, mix(vec3(luma), albedo, 0.88), reliefW.mul(float(1).sub(waterMask)));

  // Water: lakes (water below the coast line but above sea level) and rivers.
  // (flat ground only: the coast field is coarse, and its lakes ran up the hillsides round them as pale water;
  // the water itself is the lakes' own sheet, lakes.js)
  // (and by the unwarped coast, as the lakes' sheets are: warped, it painted lagoons on the low shores behind beaches)
  const lake = float(1).sub(smoothstep(-0.4, 0.4, coastU)).mul(smoothstep(2, 8, hM)).mul(float(1).sub(smoothstep(0.03, 0.12, slope)));
  // Rivers are drawn as water ribbons (rivers.js); here only their damp banks.
  const banks = float(1).sub(smoothstep(0.3, 1.6, riverD)).mul(0.35);
  // Mountain tarns (tarns.js, from the pipeline's list of hollows and small lakes): their cells
  // on the height grid, the edge halfway to the dry neighbours.
  const tarnW = atlas.tarnTex ? smoothstep(0.38, 0.62, texture(atlas.tarnTex, uvT).r).mul(unpad) : float(0);
  // Fens: standing pools and reed-beds wherever the land is marsh (the Dead Marshes, TT IV-2; the Ethir Anduin; the
  // Wetwang, the Gladden Fields, Midgewater): still, peat-dark water in pools of every size, rushes round them. Worked
  // out only on marsh, flat ground; the small pools fade out with distance before they shimmer.
  const fen = guarded(wetW.greaterThan(0.004).and(camD.lessThan(500)), vec2(0, 0), () => {
    const n1 = mx_fractal_noise_float(p.mul(0.42).add(vec2(3.7, 1.9)), 2, 2, 0.5);
    const n2 = mx_noise_float(p.mul(1.7).add(vec2(5.3, 8.1)));
    const big = smoothstep(0.31, 0.37, n1);
    const small = smoothstep(0.5, 0.56, n2).mul(float(1).sub(smoothstep(30, 70, camD)));
    const reed = smoothstep(0.16, 0.3, n1).sub(big).max(smoothstep(0.38, 0.48, n2).sub(small).mul(0.6)).max(0);
    return vec2(big.max(small), reed);
  }).mul(wetW).mul(float(1).sub(smoothstep(0.05, 0.12, slope))).mul(unpad).mul(float(1).sub(smoothstep(250, 500, camD)));
  const fenW = fen.x;
  const stillW = tarnW.max(fenW);                                                // still water: level, glossy, no snow
  const waterW = clamp(lake, 0, 1).max(stillW);
  albedo = mix(albedo, albedo.mul(vec3(0.72, 0.82, 0.68)), banks);
  albedo = mix(albedo, mix(albedo, color(0x6e6a3c), 0.55), fen.y);             // (rushes and sedge, olive and straw)
  albedo = mix(albedo, mix(color(0x173c4a), color(0x22505c), nF), waterW);
  albedo = mix(albedo, mix(color(0x0f2c38), color(0x18414c), nF), tarnW);     // (deeper and colder up in the mountains)
  albedo = mix(albedo, mix(color(0x1b2b2a), color(0x26393a), nF), fenW);      // (brown with peat, the sky dull in it)

  // The waterline: sand darkened and glossy where the waves wet it, and the swash, a sheet of foam sliding up the
  // shore and back as each breaker lands (in time with the sea's surf, ocean.js).
  const breakupS = mx_noise_float(vec2(p.x.mul(0.55), p.y.mul(0.55)).add(time.mul(0.02))).mul(0.5).add(0.5);
  const surgeS = sin(time.mul(1.3).add(breakupS.mul(2.0))).mul(0.5).add(0.5);
  const seaEdge = float(1).sub(smoothstep(2.0, 3.5, coastU)).mul(smoothstep(-4, -0.5, hM));
  const wetSand = float(1).sub(smoothstep(0.6, 2.2, hM)).mul(seaEdge).mul(unpad);
  albedo = mix(albedo, albedo.mul(vec3(0.62, 0.6, 0.58)), wetSand.mul(0.85));
  const swash = Fn(() => {
    const v = float(0).toVar();
    If(seaEdge.mul(float(1).sub(smoothstep(0.5, 2.5, hM))).greaterThan(0.01).and(camD.lessThan(260)), () => {
      const lace = mx_noise_float(vec3(p.mul(20.0), time.mul(0.5))).mul(0.5).add(0.5);
      const reach = surgeS.mul(1.6).add(0.1);                                     // how far up the sand, m
      const sheet = float(1).sub(smoothstep(reach.sub(0.5), reach, hM)).mul(smoothstep(-0.2, 0.25, hM));
      v.assign(sheet.mul(smoothstep(0.35, 0.65, lace.add(float(1).sub(hM.div(reach.max(0.1))).mul(0.25)))).mul(seaEdge));
    });
    return v;
  })().mul(float(1).sub(smoothstep(160, 260, camD))).mul(float(1).sub(smoothstep(0.04, 0.12, slope)));   // (on beaches, not up a steep shore)
  albedo = mix(albedo, color(0xe6ecea), swash.mul(0.8));

  // Dunes in the deserts of Harad: long ridges across the west wind, ~4 km apart (larger than life, so they read
  // from high up), wandering a little; their windward faces in the sun, the lee in shade. Only on true desert.
  const duneW = smoothstep(0.86, 0.98, dryW).mul(unpad).mul(float(1).sub(rockW)).mul(float(1).sub(waterMask));
  const dune = Fn(() => {
    const v = vec2(0).toVar();
    If(duneW.greaterThan(0.01), () => {
      const wob = mx_noise_float(p.mul(0.04)).mul(6).add(mx_noise_float(p.mul(0.13)).mul(1.4));
      const ph = p.x.add(wob).mul(Math.PI * 2 / 4.2);
      v.assign(vec2(sin(ph), cos(ph)).mul(duneW));
    });
    return v;
  })();
  albedo = albedo.mul(float(1).add(dune.x.mul(0.13)));
  // The ice waste up close: not a blank sheet but drifts and blue hollows a few km across, ridges cut by the wind
  // (streaked along the west wind), a little less glare than fresh snow.
  const ice = Fn(() => {
    const v = vec4(1, 1, 1, 0).toVar();
    If(iceW.greaterThan(0.02), () => {
      const drift = mx_fractal_noise_float(p.mul(0.16), 3, 2, 0.5).mul(0.5).add(0.5);
      const ridge = mx_noise_float(vec2(p.x.mul(0.5), p.y.mul(2.6))).mul(0.5).add(0.5);
      // (strong: near white, the tone mapping flattens small differences)
      const col = mix(vec3(0.5, 0.63, 0.8), vec3(0.97, 0.98, 1.0), smoothstep(0.3, 0.75, drift))
        .mul(mix(float(0.68), float(1.0), smoothstep(0.2, 0.8, ridge))).toVar();
      const tilt = float(0).toVar();
      // Close in: sastrugi, the wind-cut ridges, some 400 m apart across the west wind (they shade as relief); and
      // crevasses, thin blue-black rifts, where the ice slopes enough to crack as it moves.
      If(camD.lessThan(160), () => {
        const near = float(1).sub(smoothstep(80, 160, camD));
        const wob = mx_noise_float(p.mul(0.09)).mul(2.2);
        const ph = p.y.add(wob).add(p.x.mul(0.08)).mul(Math.PI * 2 / 0.42);
        col.mulAssign(mix(float(1), sin(ph).mul(0.07).add(0.95), near));
        tilt.assign(cos(ph).mul(0.3).mul(near));
        const cells = mx_worley_noise_vec2(p.mul(0.7).add(vec2(wob, wob.mul(0.5))));
        const crev = smoothstep(0.06, 0.0, cells.y.sub(cells.x)).mul(smoothstep(0.03, 0.09, slope)).mul(near);
        col.assign(mix(col, vec3(0.16, 0.3, 0.45), crev.mul(0.85)));
      });
      // Rock through the ice where it is too steep to hold it: nunataks, dark against the white.
      const rock = smoothstep(0.17, 0.28, slope.add(mx_noise_float(p.mul(0.5)).mul(0.05)));
      col.assign(mix(col, vec3(0.25, 0.24, 0.24), rock));
      v.assign(vec4(col.mul(0.9), tilt));
    });
    return v;
  })();
  const iceLook = ice.rgb;

  // Cloud shadows drifting over the land.
  if (clouds) {
    const cs = Fn(() => {
      const v = float(0).toVar();
      If(cloudUniforms.fade.greaterThan(0.01), () => { v.assign(clouds.shadowAt(positionWorld)); });
      return v;
    })();
    albedo = albedo.mul(float(1).sub(cs.mul(groundUniforms.cloudShadow)));
  }

  // Detail normal (aerial texture relief) on top of the eroded terrain normal.
  const tn = g.normal;
  const detail = float(0.55).mul(float(1).sub(waterW));
  // Canopy relief: lumpy crowns and dark gaps over forests, strongest when the trees themselves aren't drawn.
  const canopyN = guarded(forestW.greaterThan(0.004), vec2(0, 0), () => vec2(mx_noise_float(p.mul(0.9)), mx_noise_float(p.mul(0.9).add(17.1))))
    .mul(0.55).mul(forestW).mul(float(1).sub(crownW.mul(0.85)));
  const nW = normalize(n.add(vec3(tn.x, 0, tn.y.negate()).mul(detail)).add(vec3(canopyN.x, 0, canopyN.y)).add(vec3(dune.y.mul(-0.32), 0, 0)).add(vec3(0, 0, ice.w.mul(iceW).negate())));
  const nWater = normalize(mix(nW, vec3(0, 1, 0), stillW));   // (still water lies level, whatever the bed beneath)

  // ---- the parchment map takes over when zoomed far out (and past the map's edges)
  const far = max(groundUniforms.far, mapEdge(atlas, p));
  // After rain the land is darker and has a sheen (not the snow and ice, nor the water).
  const wetG = groundUniforms.wet.mul(float(1).sub(far));
  albedo = albedo.mul(float(1).sub(wetG.mul(0.3)));
  // Fresh snow lies over the land, patchy where it is thin (not on water)
  // (by each point's own height and latitude: weather.js snowAt; the ice and the tundra colder still)
  const snowG = snowAt(latitudeNode(p.y), hM, iceW.mul(18).add(tundraW.mul(10)), p.x).mul(noSnowMordor).mul(float(1).sub(far)).mul(float(1).sub(clamp(stillW.add(wetSand), 0, 1)));
  const snowPatch = Fn(() => {
    const v = float(0).toVar();
    If(snowG.greaterThan(0.0005), () => {
      // (the fine breakup, 140 m across, only within ~80 km: further out it is under a pixel, and only aliased)
      const fine = float(0).toVar();
      If(camD.lessThan(80), () => { fine.assign(mx_fractal_noise_float(p.mul(7.0), 3, 2, 0.5).mul(0.3).mul(float(1).sub(smoothstep(40, 80, camD)))); });
      v.assign(smoothstep(0.42, 0.58, snowG.mul(1.25).add(fine).add(mx_noise_float(p.mul(0.7)).mul(0.12)).sub(0.12)));
    });
    return v;
  })();
  albedo = mix(albedo, vec3(0.86, 0.89, 0.94), snowPatch.mul(smoothstep(0.0, 0.06, snowG)).mul(0.85));   // (none at all without snow)
  // (the ice's look goes over the fresh snow: on the ice waste winter's snow always lies, and it blanked it)
  albedo = albedo.mul(mix(vec3(1), iceLook, iceW));
  // ---- the realms of the age as a political map (realms.js: atlas.politicalTex, painted for each moment of its
  // history): each realm's colour washed over its land, deeper along its borders, the borders inked; read only while
  // the history is told (the uniform is uniform across the draw, so the branch costs nothing when it is closed)
  const pol = atlas.politicalTex ? Fn(() => {
    const v = vec4(0).toVar();
    // (read texel by texel and blended here: the ground's shader already holds the 16 samplers a stage may have)
    If(groundUniforms.political.greaterThan(0.001), () => {
      const T = atlas.politicalTex, PW = T.image.width, PH = T.image.height;
      const q = clamp(uvA.mul(vec2(PW, PH)).sub(0.5), vec2(0, 0), vec2(PW - 1.001, PH - 1.001)), q0 = floor(q), f = q.sub(q0);
      const ix = q0.x.toInt(), iy = q0.y.toInt();
      const ld = (dx, dy) => textureLoad(T, ivec2(ix.add(dx), iy.add(dy)));
      v.assign(mix(mix(ld(0, 0), ld(1, 0), f.x), mix(ld(0, 1), ld(1, 1), f.x), f.y));
    });
    return v;
  })() : null;
  const polW = pol ? pol.a.mul(groundUniforms.political).mul(float(1).sub(mapEdge(atlas, p))) : null;   // (none past the sheet's ragged edge)
  if (pol) albedo = mix(albedo, pol.rgb.mul(mix(float(1), dot(albedo, vec3(0.3, 0.59, 0.11)).mul(3.2).clamp(0.6, 1.1), 0.35)), polW);
  m.colorNode = albedo.mul(float(1).sub(far));
  const paperRaw = Fn(() => {
    const v = vec3(0).toVar();
    If(far.greaterThan(0.001), () => { v.assign(paperColorNode(atlas, n, p)); });
    return v;
  })();
  const paper = pol ? mix(paperRaw, pol.rgb, polW.mul(0.85)) : paperRaw;
  // (the fires of Orodruin through the cracks of Gorgoroth: a dim red by day, glowing by night)
  m.emissiveNode = paper.mul(far).add(vec3(1.0, 0.22, 0.02).mul(lavaGlow).mul(0.75).mul(float(1).sub(far)));
  // (the light of the Two Trees lying on the land about Ezellohar: tree-shine.js; only where they stand alive)
  if (shine.on) m.emissiveNode = m.emissiveNode.add(shineOn(albedo, positionWorld, n, { noise: mx_noise_float }).mul(float(1).sub(far)));
  // (lakes have a water sheet of their own, lakes.js: where the ground shows at its rim it is a matte wet bed, not a
  // mirror of white sky; the tarns have no sheet, so they keep the glossy paint; ice has a soft sheen)
  m.roughnessNode = mix(mix(mix(mix(mix(mix(g.rough.mul(0.25).add(0.72), float(0.4), tongueW.mul(0.7)), float(0.32), wetSand.mul(0.8)),
    float(0.8), clamp(lake, 0, 1)), float(0.12), tarnW), float(0.34), fenW), float(1), far);   // (a fen's water dull, scummed)
  m.metalnessNode = float(0);
  // Turf, rock and soil are matte: at grazing angles toward the sun their Fresnel sheen rose to a white glare that
  // washed the far land out like haze in every low view looking sunward. Capped (it also caps the grazing
  // reflectance); water, wet sand and ice keep their full sheen.
  const wet = clamp(tarnW.add(fenW.mul(0.55)).add(wetSand.mul(0.8)).add(tongueW.mul(0.5)), 0, 1);
  m.specularIntensityNode = mix(float(0.18), float(1), wet).add(wetG.mul(0.35)).min(1);
  m.roughnessNode = mix(m.roughnessNode.mul(float(1).sub(wetG.mul(0.35))), float(1), mordorMatte);
  m.specularIntensityNode = m.specularIntensityNode.mul(float(1).sub(mordorMatte.mul(0.8)));
  m.normalNode = transformNormalToView(nWater);
  return m;
}

/** Load the terrain texture sets and pack them into two texture arrays. The files are fetched, decoded and packed by
 * a worker (texture-sets.worker.js), alongside the terrain's download and build rather than after it on the page's
 * thread (one at a time there, they took some 1.5 s). `track` counts their bytes on the opening screen. */
export async function loadTextureSets(track = null, size = 1024) {
  const url = new URL("../assets/textures/terrain/catalog.json", import.meta.url).href;
  let catalog = [];
  try { const r = await fetch(url); if (r.ok) catalog = await r.json(); } catch { /* not built yet */ }
  if (!catalog.length) return { byId: {}, arrays: null };
  const S = size, n = catalog.length;
  const at = (name) => new URL(`../assets/textures/terrain/${name}`, import.meta.url).href;
  const { alb, nrm } = await new Promise((resolve, reject) => {
    const w = new Worker(new URL("./texture-sets.worker.js", import.meta.url), { type: "module" });
    const t = track ? track(0) : null;
    let want = 0;
    w.onmessage = ({ data }) => {
      if (data.expect) { want += data.expect; t?.total(want); }
      else if (data.got) t?.add(data.got);
      else { t?.done(); w.terminate(); if (data.error) reject(new Error(data.error)); else resolve(data); }
    };
    w.onerror = (e) => { w.terminate(); reject(e); };
    w.postMessage({ sets: catalog.map((e) => ({ albedo: at(e.albedo), rough: at(e.rough), normal: at(e.normal) })), S });
  });
  const byId = {};
  for (const [i, e] of catalog.entries()) byId[e.id] = { ...e, layer: i };
  const mk = (data, srgb) => {
    const t = new THREE.DataArrayTexture(data, S, S, n);
    t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace;
    t.wrapS = t.wrapT = THREE.RepeatWrapping;
    t.generateMipmaps = true;
    t.minFilter = THREE.LinearMipmapLinearFilter;
    t.magFilter = THREE.LinearFilter;
    t.anisotropy = 8;
    t.needsUpdate = true;
    releaseAfterUpload(t);
    return t;
  };
  return { byId, arrays: { albedo: mk(alb, true), normal: mk(nrm, false) } };
}
