// The world of the "Arda and our Earth" film: one mesh that is first Tolkien's flat Arda and at the end our round
// Earth, its land flowing from one map into the other (client/earth.html, docs/EARTH.md).
//
//  * Frames (tools/earth_frames.py): every texture is stored by Earth longitude and latitude. The mesh is a polar grid
//    of the warp plane, azimuthal equidistant about the disc's centre PC. Flat, the plane's far ring is squeezed (the
//    Outer Sea round Tolkien's disc); round, the plane is wrapped onto the sphere, bending a little more each moment
//    (a disc of radius s curled onto a sphere of curvature m: at m = 1 it closes into the globe).
//  * The warp: pairs of points (a place of Arda as the film opens, the place of the Earth it becomes) sit at
//    (1 - w) A + w E. For every point of the plane, rigid moving least squares (Schaefer et al. 2006) through those pairs
//    says which point of Arda's map and which of the Earth's are there now. That field is rendered into a small
//    texture whenever w moves (the mesh and its pixels read it), not worked out for each vertex each frame.
//  * The land: each map's signed distance to the shore, blended by b (Arda's shapes to ours), so coasts flow instead of
//    cross-fading. b runs behind w: the lands drift toward their places long before they take our shapes. Middle-earth
//    (meAt: our atlas's Third Age map) follows b; the rest of the world follows bFar, which runs from the Third Age:
//    what Aman and the far lands were by then nobody knows, so they may take our shapes first.
//  * The one land of the Lamps (WORLD.pieces, tools/earth_world.py land_pieces): while `join` is above 0, Aman, the East
//    Land and the Dark Land are drawn slid in against the land in the middle (join x their offsets), and the sea where
//    they lay is open sea; as join goes to 0 they drift out to their places on Tolkien's map.
import * as THREE from "three/webgpu";
import {
  Fn, Loop, uniform, uniformArray, attribute, texture, vec2, vec3, vec4, float, mix, smoothstep, clamp, max, min, abs,
  sin, cos, asin, atan, length, normalize, dot, cross, fract, select, dFdx, dFdy, fwidth, positionWorld, cameraPosition,
  uv, time, mx_noise_float, mx_fractal_noise_float, pow, exp, varyingProperty, reflect, positionGeometry, If, Discard, sign,
  mx_worley_noise_vec2, sqrt, log2,
} from "three/tsl";
import { buildFarTrees } from "../atlas/tree-kit.js";

const CLEARINGS = 16;     // (woods cleared about this many pieces at once)

export const D = Math.PI / 180;

/** The frames, in JavaScript: the same as tools/earth_frames.py. */
export function makeFrames(WORLD) {
  const lon0 = WORLD.pc[0] * D, lat0 = WORLD.pc[1] * D, sl0 = Math.sin(lat0), cl0 = Math.cos(lat0);
  const { knee, w: dw, slope, max: dmax } = WORLD.disc;
  /** lon, lat (degrees) -> the warp plane (radians, x east, y north at PC). */
  function toPlane(lon, lat) {
    const l = lon * D - lon0, p = lat * D;
    const cc = Math.min(1, Math.max(-1, sl0 * Math.sin(p) + cl0 * Math.cos(p) * Math.cos(l)));
    const c = Math.acos(cc), k = c > 1e-9 ? c / Math.sin(c) : 1;
    return [k * Math.cos(p) * Math.sin(l), k * (cl0 * Math.sin(p) - sl0 * Math.cos(p) * Math.cos(l))];
  }
  /** The warp plane -> lon, lat (degrees). */
  function fromPlane(x, y) {
    const rho = Math.hypot(x, y);
    if (rho < 1e-12) return [WORLD.pc[0], WORLD.pc[1]];
    const s = Math.sin(rho), c = Math.cos(rho);
    const lat = Math.asin(Math.max(-1, Math.min(1, c * sl0 + y * s * cl0 / rho)));
    const lon = lon0 + Math.atan2(x * s, rho * cl0 * c - y * sl0 * s);
    return [((lon / D + 540) % 360) - 180, lat / D];
  }
  /** Radius on the flat disc of a point rho radians from the centre (tools/earth_frames.py disc_r). */
  function discR(rho) {
    const tt = Math.min(1, Math.max(0, (rho - (knee - dw)) / (2 * dw)));
    const S = tt ** 3 - tt ** 4 / 2;
    return rho - (1 - slope) * (2 * dw * S + Math.max(rho - (knee + dw), 0));
  }
  return { toPlane, fromPlane, discR, discMax: dmax, knee, discW: dw, discSlope: slope };
}

/** The pins of Middle-earth's own places (tools/earth_world.py TA_PAIRS). */
export const ME_PINS = new Set(["hobbiton", "grey-havens", "rivendell", "moria", "isengard", "edoras", "minas-tirith",
  "dol-amroth", "fornost", "bree", "erebor", "umbar", "barad-dur", "mount-doom", "morannon", "nurnen", "pelargir",
  "sea-of-rhun", "lothlorien", "menegroth", "numenor"]);

/** The warp in JavaScript (for names, pieces and the camera): the same moving least squares as the field. */
export function makeWarp(F, WORLD) {
  const NP = WORLD.pairs.length;
  const A = WORLD.pairs.map((p) => F.toPlane(...p.a)), E = WORLD.pairs.map((p) => F.toPlane(...p.e));
  const S = A.map((a) => [...a]);
  let w = 0, wMe = 0;
  const wt = new Float64Array(NP);
  // (Middle-earth's own pins, ME_PINS: they hold Tolkien's map whole until the Fourth Age, then move by wMe)
  const ME = WORLD.pairs.map((p) => (ME_PINS.has(p.id) || p.id.startsWith("numenor-") ? 1 : 0));
  function setW(x, xMe = x) {
    w = x; wMe = xMe;
    for (let i = 0; i < NP; i++) {
      const k = ME[i] ? wMe : w;
      S[i][0] = A[i][0] + (E[i][0] - A[i][0]) * k; S[i][1] = A[i][1] + (E[i][1] - A[i][1]) * k;
    }
  }
  /** At plane point p: the frame that carries it to Arda's map (dst A) or the Earth's (dst E). */
  function frame(p, dst) {
    let sw = 0, psx = 0, psy = 0, qx = 0, qy = 0;
    for (let i = 0; i < NP; i++) {
      const dx = p[0] - S[i][0], dy = p[1] - S[i][1];
      const k = 1 / (dx * dx + dy * dy + 1e-4);
      wt[i] = k; sw += k; psx += k * S[i][0]; psy += k * S[i][1]; qx += k * dst[i][0]; qy += k * dst[i][1];
    }
    psx /= sw; psy /= sw; qx /= sw; qy /= sw;
    let a = 0, b = 0;
    for (let i = 0; i < NP; i++) {
      const px = S[i][0] - psx, py = S[i][1] - psy, ux = dst[i][0] - qx, uy = dst[i][1] - qy;
      a += wt[i] * (px * ux + py * uy); b += wt[i] * (px * uy - py * ux);
    }
    const n = Math.max(Math.hypot(a, b), 1e-300);
    return { psx, psy, qx, qy, c: a / n, s: b / n };
  }
  const apply = (f, p) => { const vx = p[0] - f.psx, vy = p[1] - f.psy; return [f.c * vx - f.s * vy + f.qx, f.s * vx + f.c * vy + f.qy]; };
  /** Where a point of the map `dst` (in the plane) is now: the inverse, by a few rounds of the frame. */
  function invert(q, dst) {
    let p = [q[0], q[1]];
    for (let k = 0; k < 8; k++) {
      const f = frame(p, dst);
      const dx = q[0] - f.qx, dy = q[1] - f.qy;
      const np = [f.c * dx + f.s * dy + f.psx, -f.s * dx + f.c * dy + f.psy];
      if (Math.hypot(np[0] - p[0], np[1] - p[1]) < 1e-7) return np;
      p = np;
    }
    return p;
  }
  return {
    NP, A, E, ME, setW, get w() { return w; }, get wMe() { return wMe; },
    toA: (p) => apply(frame(p, A), p), toE: (p) => apply(frame(p, E), p),
    fromA: (q) => (w <= 0 ? q : invert(q, A)), fromE: (q) => (w >= 1 ? q : invert(q, E)),
  };
}

/** The surface at a plane point p (bent by m), lifted h world units: position and up. */
export function surface(F, p, m, h = 0) {
  const rho = Math.hypot(p[0], p[1]);
  const dx = rho > 1e-9 ? p[0] / rho : 0, dy = rho > 1e-9 ? p[1] / rho : 0;
  const s = F.discR(rho) + (rho - F.discR(rho)) * m;
  const k = Math.max(m, 0.0005);
  const hz = Math.sin(k * s) / k, vt = (Math.cos(k * s) - 1) / k;
  const n = new THREE.Vector3(dx * Math.sin(k * s), Math.cos(k * s), -dy * Math.sin(k * s));
  return { pos: new THREE.Vector3(dx * hz, vt, -dy * hz).addScaledVector(n, h), n };
}

/**
 * The world: the field pass and the mesh. `tex`: the eight textures (arda/earth x world/region x color/relief).
 * Returns { mesh, U (uniforms), updateField(renderer) }.
 */
export function buildWorld(WORLD, F, warp, tex, { rings = 320, sectors = 640, fieldSize = 256, light = false, broad = true } = {}) {
  const BROAD_ON = broad;
  const LIGHT_ = light;
  const NP = warp.NP;
  const lon0 = WORLD.pc[0] * D, lat0 = WORLD.pc[1] * D;
  const sinL0 = Math.sin(lat0), cosL0 = Math.cos(lat0);
  const [rLo0, rLo1, rLa0, rLa1] = WORLD.region;
  // (Beleriand and Middle-earth sharper, at about the atlas's own resolution, where the detail maps were loaded)
  const [dLo0, dLo1, dLa0, dLa1] = WORLD.detail || [0, 0, 0, 0];
  const DET = !!(tex.ardaColD && tex.ardaRelD && WORLD.detail);
  const R = WORLD.rsdf, HMAX = WORLD.hmax;

  const U = {
    w: uniform(0), b: uniform(0), bc: uniform(0), m: uniform(0), k: uniform(1), kPeak: uniform(1), lamps: uniform(0), bel: uniform(0), num: uniform(0),
    ambient: uniform(new THREE.Color(1, 1, 1)), sunDir: uniform(new THREE.Vector3(-0.4, 0.8, 0.45).normalize()), sun: uniform(0),
    sunCol: uniform(new THREE.Color(1, 0.96, 0.88)),
    lampA: uniform(new THREE.Vector3()), lampB: uniform(new THREE.Vector3()), lampI: uniform(0), lampR: uniform(0.12),
    trees: uniform(new THREE.Vector3()), treesI: uniform(0), treesCol: uniform(new THREE.Color(1, 0.85, 0.5)), treesR: uniform(0.05),
    dark: uniform(0), darkR: uniform(0), fire: uniform(0), fireA: uniform(new THREE.Vector3(0, 0, 0)), fireB: uniform(new THREE.Vector3(0, 0, 0)), fireR: uniform(0.28), fireCut: uniform(0.08), ekkaia: uniform(1), dim: uniform(0), grid: uniform(0), fade: uniform(1),
    numC: uniform(new THREE.Vector2(WORLD.numenor[0] * D, WORLD.numenor[1] * D)), numR: uniform(WORLD.numenor[2] * D),
    join: uniform(0), bFar: uniform(0), bcFar: uniform(0), ice: uniform(0), spring: uniform(0), barren: uniform(0), pelGone: uniform(0), meEnd: uniform(0),
    eressea: uniform(1), eresC: uniform(new THREE.Vector2(WORLD.eressea[0] * D, WORLD.eressea[1] * D)),
    wave: uniform(0),
  };
  const pairsU = uniformArray(warp.A.map((a, i) => new THREE.Vector4(a[0], a[1], warp.E[i][0], warp.E[i][1])), "vec4");
  const meU = uniformArray(warp.ME.map((f) => f), "float");
  U.wMe = uniform(0);

  // --- the field: for each point of the plane, where it is on Arda's map and on the Earth's (offsets) -------------
  const field = new THREE.RenderTarget(fieldSize, fieldSize, { type: THREE.HalfFloatType, depthBuffer: false, generateMipmaps: false });
  field.texture.minFilter = field.texture.magFilter = THREE.LinearFilter;
  field.texture.wrapS = field.texture.wrapT = THREE.ClampToEdgeWrapping;
  const fieldMat = new THREE.MeshBasicNodeMaterial({ toneMapped: false, fog: false, transparent: true, blending: THREE.NoBlending, depthTest: false, depthWrite: false });
  fieldMat.fragmentNode = Fn(() => {
    const p = uv().sub(0.5).mul(2 * Math.PI);
    const sw = float(0).toVar(), ps = vec2(0).toVar(), qa = vec2(0).toVar(), qe = vec2(0).toVar();
    Loop(NP, ({ i }) => {
      const pr = pairsU.element(i);
      const src = mix(pr.xy, pr.zw, mix(U.w, U.wMe, meU.element(i)));
      const d = p.sub(src);
      const wt = float(1).div(dot(d, d).add(1e-4));
      sw.addAssign(wt); ps.addAssign(src.mul(wt)); qa.addAssign(pr.xy.mul(wt)); qe.addAssign(pr.zw.mul(wt));
    });
    ps.divAssign(sw); qa.divAssign(sw); qe.divAssign(sw);
    const ra = vec2(0).toVar(), re = vec2(0).toVar();
    Loop(NP, ({ i }) => {
      const pr = pairsU.element(i);
      const src = mix(pr.xy, pr.zw, mix(U.w, U.wMe, meU.element(i)));
      const d = p.sub(src);
      const wt = float(1).div(dot(d, d).add(1e-4));
      const ph = src.sub(ps), ha = pr.xy.sub(qa), he = pr.zw.sub(qe);
      ra.addAssign(vec2(ph.x.mul(ha.x).add(ph.y.mul(ha.y)), ph.x.mul(ha.y).sub(ph.y.mul(ha.x))).mul(wt));
      re.addAssign(vec2(ph.x.mul(he.x).add(ph.y.mul(he.y)), ph.x.mul(he.y).sub(ph.y.mul(he.x))).mul(wt));
    });
    const ca = normalize(ra), ce = normalize(re);
    const v = p.sub(ps);
    const a = vec2(ca.x.mul(v.x).sub(ca.y.mul(v.y)), ca.y.mul(v.x).add(ca.x.mul(v.y))).add(qa);
    const e = vec2(ce.x.mul(v.x).sub(ce.y.mul(v.y)), ce.y.mul(v.x).add(ce.x.mul(v.y))).add(qe);
    return vec4(a.sub(p), e.sub(p));
  })();
  const quad = new THREE.QuadMesh(fieldMat);
  let fieldW = -1, fieldMe = -1;
  function updateField(renderer, force = false) {
    if (!force && Math.abs(U.w.value - fieldW) < 1e-5 && Math.abs(U.wMe.value - fieldMe) < 1e-5) return;
    fieldW = U.w.value; fieldMe = U.wMe.value;
    const prev = renderer.getRenderTarget();
    renderer.setRenderTarget(field);
    quad.render(renderer);
    renderer.setRenderTarget(prev);
  }

  // --- reading the maps ---------------------------------------------------------------------------------------------
  const planeToLL = (q) => {
    const rho = max(length(q), 1e-6);
    const s = sin(rho), c = cos(rho);
    const lat = asin(clamp(c.mul(sinL0).add(q.y.mul(s).mul(cosL0).div(rho)), -1, 1));
    const lon = atan(q.x.mul(s), rho.mul(cosL0).mul(c).sub(q.y.mul(sinL0).mul(s))).add(lon0);
    return vec2(lon, lat);
  };
  const TAU = 2 * Math.PI;
  // (each map's texel, in km: a read at the vertex stage may ask for the mip level of the spacing of what samples it)
  const TEXEL = new Map();
  const texelKm = (t, latSpan) => { if (t?.image?.height) TEXEL.set(t, latSpan * 111.2 / t.image.height); };
  for (const t of [tex.ardaRelW, tex.ardaColW, tex.earthRelW, tex.earthColW]) texelKm(t, 180);
  for (const t of [tex.ardaRelR, tex.ardaColR, tex.earthRelR, tex.earthColR]) texelKm(t, rLa1 - rLa0);
  for (const t of [tex.ardaRelD, tex.ardaColD]) texelKm(t, (WORLD.detail?.[3] ?? 0) - (WORLD.detail?.[2] ?? 0));
  /** A world texture and its region's, blended at the region's edge; `lod`: a level (vertex stage): true for the
   * finest, or a node, the spacing in km of the vertices that read it, for the level that holds no finer detail
   * (read finer, a map's 1.6 km crests sampled by a grid moving with the camera every 4-9 km swam as one zoomed). */
  function read(tw, tr, ll, lod = false) {
    const t = ll.x.div(TAU).add(0.5);
    let uW;
    if (lod) uW = fract(t);
    else {
      // (the seam at the antimeridian: of two ways of wrapping, the one that does not jump here keeps its mip level)
      const u1 = fract(t), u2 = fract(t.add(0.5)).sub(0.5);
      uW = select(fwidth(u1).lessThanEqual(fwidth(u2).add(1e-6)), u1, u2);
    }
    const vW = float(0.5).sub(ll.y.div(Math.PI));
    const lonD = fract(t).mul(360).sub(180), latD = ll.y.div(D);
    const uR = lonD.sub(rLo0).div(rLo1 - rLo0), vR = float(rLa1).sub(latD).div(rLa1 - rLa0);
    const edge = min(min(lonD.sub(rLo0), float(rLo1).sub(lonD)), min(latD.sub(rLa0), float(rLa1).sub(latD)));
    const wR = smoothstep(0.5, 3.5, edge);
    const lv = (t) => (lod === true || !TEXEL.has(t) ? 0 : max(log2(max(lod, 1e-3).mul(0.8 / TEXEL.get(t))), 0));
    const a = lod ? texture(tw, vec2(uW, vW)).level(lv(tw)) : texture(tw, vec2(uW, vW));
    const b = lod ? texture(tr, vec2(uR, vR).clamp(0, 1)).level(lv(tr)) : texture(tr, vec2(uR, vR).clamp(0, 1));
    const td = !DET ? null : tr === tex.ardaColR ? tex.ardaColD : tr === tex.ardaRelR ? tex.ardaRelD : null;
    if (!td) return mix(a, b, wR);
    const uD = lonD.sub(dLo0).div(dLo1 - dLo0), vD = float(dLa1).sub(latD).div(dLa1 - dLa0);
    const edgeD = min(min(lonD.sub(dLo0), float(dLo1).sub(lonD)), min(latD.sub(dLa0), float(dLa1).sub(latD)));
    const wD = smoothstep(0.4, 2.5, edgeD);
    const d = lod ? texture(td, vec2(uD, vD).clamp(0, 1)).level(lv(td)) : texture(td, vec2(uD, vD).clamp(0, 1));
    return mix(mix(a, b, wR), d, wD);
  }
  const dec = (c) => c.mul(255).sub(128).div(127).mul(R);
  const fieldAt = (p, lod) => { const u = p.div(TAU).add(0.5); return lod ? texture(field.texture, u).level(0) : texture(field.texture, u); };

  /** The great wave of the Downfall at a point of Arda's map (radians): a ring running out from Númenor's middle as
   * U.wave goes 0 to 1, its crest 1, fading as it goes ("a great wave ... crowned with foam": Akallabêth). */
  const waveAt = (llA) => {
    const dn = length(vec2(llA.x.sub(U.numC.x).mul(cos(U.numC.y)), llA.y.sub(U.numC.y)));
    // (its crest uneven, as a wave's is: a perfect circle read as a drawn ring)
    const wob = mx_noise_float(vec3(llA.div(D).mul(0.35), 2.7)).mul(0.012);
    const r = U.wave.mul(0.42), x = dn.sub(r).add(wob).div(0.016);
    return exp(x.mul(x).negate()).mul(float(1).sub(U.wave)).mul(smoothstep(0, 0.04, U.wave));
  };
  /** The shore of Arda at this moment of its story: the Lamps' days, the drowning of Beleriand, Númenor. */
  function ardaShore(rel, llA) {
    let s = mix(dec(rel.g), dec(rel.b), U.bel);
    const dn = length(vec2(llA.x.sub(U.numC.x).mul(cos(U.numC.y)), llA.y.sub(U.numC.y)));
    const inN = float(1).sub(smoothstep(U.numR, U.numR.mul(1.35), dn));
    // (Númenor rises from its middle, the Meneltarma first, and sinks back the same way, the peak last: the land may be
    // only within a circle that grows from the mountain; still under the sea it lies deep)
    const grow = dn.sub(U.numR.mul(U.num).mul(1.4)).div(D);
    const sN = max(s, grow).add(float(1).sub(smoothstep(0, 0.12, U.num)).mul(R));
    s = mix(s, sN, inN);
    // (Tol Eressëa is not in the Bay of Eldamar till Ulmo brings it there with the Elves on it, Silmarillion 5: before,
    // it stood alone in the midst of the sea. The map's own isle is under water till then)
    const de = length(vec2(llA.x.sub(U.eresC.x).mul(cos(U.eresC.y)), llA.y.sub(U.eresC.y)));
    // (mixed toward deep sea inside its circle only: a max with 0 outside it put all Arda's land on its shore line)
    s = mix(s, max(s, R), float(1).sub(smoothstep(1.1 * D, 1.5 * D, de)).mul(float(1).sub(U.eressea)));
    return mix(s, dec(rel.a), U.lamps);
  }

  const squeeze = (h) => min(h, 1200).add(max(h.sub(1200), 0).mul(0.3));

  // --- the fine ground under the camera: the ranges as the atlas draws them ------------------------------------------
  // The world's mesh has a point every ~60 km: far too coarse for a range, so its heights are squeezed above ~1200 m and
  // faceted peak pieces stood on the ranges (which read as fences). Under the camera a second, fine mesh (a point every
  // few km, densest in the middle) takes over: the land at its full height with crests of ridges cut in, painted as the
  // atlas paints its heights (bare rock on the steep, snow on the crests). The world's mesh gives way inside it, and the
  // peak pieces go. U.patchC: its middle (plane), U.patchR: its half-size (0: none).
  U.patchC = uniform(new THREE.Vector2(0, 0)); U.patchR = uniform(0);
  const patchD = (p) => {
    const l = abs(p.sub(U.patchC)).div(max(U.patchR, 1e-6));
    return select(U.patchR.greaterThan(1e-5), max(l.x, l.y), float(9));
  };
  /** How much the fine ground draws a point of the plane: 1 well inside, 0 at its rim and beyond. */
  const detailAt = (p) => smoothstep(0.97, 0.72, patchD(p));
  /** A range at its height in the fine ground, ridges and gullies cut into it (h in m; llA: its point of Arda's map,
   * radians). (Not at its full height: with the film's 18x it stood as a wall; above 1200 m it rises at 0.55.) */
  // (`sp`: the spacing, in km, of what draws it, the fine ground's vertices or the light's step; each layer of ridges
  // finer than ~3 of those is laid flat to its mean. Sampled by vertices that move with the camera, the ~5 km ridges of a
  // grid 4-6 km apart swam and rippled as one zoomed or panned: the Pelóri waved like a sea)
  const PATCH_N = LIGHT_ ? 150 : 300;
  const mountain = (h, llA, sp = null) => {
    const q = vec3(llA.x.mul(cos(llA.y)), llA.y, 0).div(D).mul(4.2);
    const band = (P) => (sp ? smoothstep(P * 0.55, P * 0.3, sp) : float(1));
    const r1 = mix(float(0.7), float(1).sub(abs(mx_noise_float(q))), band(26));
    const r2 = mix(float(0.7), float(1).sub(abs(mx_noise_float(q.mul(2.3).add(7.1)))), band(11.5));
    const r3 = mix(float(0.7), float(1).sub(abs(mx_noise_float(q.mul(5.1).add(3.3)))), band(5.2));
    const rr = r1.mul(r1).mul(0.5).add(r2.mul(r2).mul(0.3)).add(r3.mul(r3).mul(0.2)), ridge = rr.sub(0.45);
    const hs = min(h, 1200).add(max(h.sub(1200), 0).mul(0.55));
    // (the range's height above its foothills scaled by the ridges, peaks and passes along it: added alone, they rode on
    // the atlas's flat band of a range, which close up stood as a straight dyke with a level top)
    const ex = max(hs.sub(700), 0), k = clamp(h.sub(700).div(1400), 0, 1);
    return hs.sub(ex).add(ex.mul(mix(float(1), float(0.4).add(rr.mul(1.1)), k))).add(ridge.mul(k).mul(500)).max(0);
  };
  // (the film's relief draws a range as a narrow strip: on its own, at its height, it stood as a wall. A point takes the
  // slope down from the crests near it, ~110 m a km out to ~16 km, so a range gets its foothills and its width, as on
  // the atlas's map; a dale wider than ~30 km keeps its floor. In m; `q` a point of Arda's map (plane), `h0` its own.)
  const BROAD = [];
  for (let i = 0; i < 6; i++) for (const r of [8, 16]) {
    const a = (i + (r > 10 ? 0.5 : 0)) * Math.PI / 3;
    BROAD.push([Math.cos(a) * r / 6371, Math.sin(a) * r / 6371, r * 110]);
  }
  // (and the world's mesh, a vertex every ~60 km: a range one vertex wide stood as a fence of tall thin triangles from
  // mid-distance. Its skirts reach farther, ~25 and ~50 km out at 22 m a km, so a range is a ridge three vertices wide;
  // at 55 m a km they made no difference to be seen)
  const BROAD_W = [];
  for (let i = 0; i < 6; i++) for (const r of [25, 50]) {
    const a = (i + (r > 30 ? 0.5 : 0)) * Math.PI / 3;
    BROAD_W.push([Math.cos(a) * r / 6371, Math.sin(a) * r / 6371, r * 22]);
  }
  const broadW = (q, h0) => {
    let hx = h0;
    for (const [ox, oy, drop] of BROAD_W) hx = max(hx, read(tex.ardaRelW, tex.ardaRelR, planeToLL(q.add(vec2(ox, oy))), true).r.mul(HMAX).sub(drop));
    return hx;
  };
  // (the skirts sampled round a point moved a little by a noise of ~30 km, up to ~9 km: taken round the point itself they
  // followed the crest exactly, and a range close up stood as a tube of one width all along; now it throws out spurs
  // and narrows and widens as a range does)
  // (wider as the fine ground stretches with the view: its vertices ~40 km apart from mid-distance, a warp of 9 km went
  // unseen there)
  const warpQ = (q) => {
    const a = U.patchR.mul(100).add(9).div(6371);
    const s = q.div(a.mul(3.5));
    return q.add(vec2(mx_noise_float(vec3(s, 1.7)), mx_noise_float(vec3(s, 5.3))).mul(a));
  };
  const broadH = (q, h0, sp = true) => {
    let hx = h0;
    const qw = warpQ(q);
    for (const [ox, oy, drop] of BROAD) hx = max(hx, read(tex.ardaRelW, tex.ardaRelR, planeToLL(qw.add(vec2(ox, oy))), sp).r.mul(HMAX).sub(drop));
    return hx;
  };
  /** The disc's radius on the flat world for a point at `rho` on the plane (F.discR). */
  const discT = (rho) => {
    const t = clamp(rho.sub(F.knee - F.discW).div(2 * F.discW), 0, 1);
    return rho.sub(float(1 - F.discSlope).mul(float(2 * F.discW).mul(pow(t, 3).sub(pow(t, 4).div(2))).add(max(rho.sub(F.knee + F.discW), 0))));
  };

  // --- the one land of the Lamps: the pieces that drift away when it breaks ------------------------------------------
  const PC_ = tex.pieces && WORLD.pieces;
  const offU = PC_ ? PC_.offsets.map((o) => uniform(new THREE.Vector2(o[0], o[1]))) : [];
  /** The piece a point of Arda's map (plane) belongs to: 0 the land in the middle, 1.. a piece (float). */
  const pieceAt = (q) => {
    const e = PC_.ext;
    return texture(tex.pieces, vec2(q.x.add(e).div(2 * e), float(e).sub(q.y).div(2 * e))).level(0).r.mul(255 / PC_.step).round();
  };
  /** How much a point of Arda's map (lon, lat radians) is Middle-earth: 1 on our atlas's Third Age map, 0 far off. */
  const meAt = (ll) => {
    const dx = ll.x.div(D).sub(6).div(22), dy = ll.y.div(D).sub(47).div(16);
    return float(1).sub(smoothstep(0.75, 1.25, dx.mul(dx).add(dy.mul(dy))));
  };
  /** The ranges broken at the end of the First Age (the green of the pieces mask): 1 on them. */
  const goneAt = (q) => {
    if (!PC_) return float(0);
    const e = PC_.ext;
    return texture(tex.pieces, vec2(q.x.add(e).div(2 * e), float(e).sub(q.y).div(2 * e))).level(0).g;
  };
  /** The ranges raised after the Lamps fell (the Pelóri: the blue of the pieces mask): 1 on them. */
  const laterAt = (q) => {
    if (!PC_) return float(0);
    const e = PC_.ext;
    return texture(tex.pieces, vec2(q.x.add(e).div(2 * e), float(e).sub(q.y).div(2 * e))).level(0).b;
  };
  /** The point of Arda's map seen where the plain warp says qA, at this moment: qA itself, or (while the land is one)
   * a piece slid in over it, or open sea where a piece has gone from. Its relief and its shore value. */
  function ardaPick(qA, lod) {
    const q = vec2(qA).toVar();
    const ll0 = planeToLL(qA);
    const r = read(tex.ardaRelW, tex.ardaRelR, ll0, lod).toVar();
    const s = ardaShore(r, ll0).toVar();
    if (PC_) If(U.join.greaterThan(1e-4), () => {
      s.assign(select(pieceAt(qA).greaterThan(0.5), float(R), s));
      offU.forEach((o, k) => {
        const qk = qA.sub(o.mul(U.join));
        const llk = planeToLL(qk);
        const rk = read(tex.ardaRelW, tex.ardaRelR, llk, lod);
        const sk = select(abs(pieceAt(qk).sub(k + 1)).lessThan(0.5), ardaShore(rk, llk), float(R));
        If(sk.lessThan(s), () => { s.assign(sk); q.assign(qk); r.assign(rk); });
      });
    });
    return { q, r, s };
  }

  // --- the mesh -----------------------------------------------------------------------------------------------------
  const NV = (rings + 1) * (sectors + 1);
  const aP = new Float32Array(NV * 2), aDisc = new Float32Array(NV);
  for (let j = 0, v = 0; j <= rings; j++) {
    const rho = Math.PI * j / rings, dr = F.discR(rho);
    for (let i = 0; i <= sectors; i++, v++) {
      const th = 2 * Math.PI * i / sectors;
      aP[v * 2] = rho * Math.cos(th); aP[v * 2 + 1] = rho * Math.sin(th); aDisc[v] = dr;
    }
  }
  const idx = new Uint32Array(rings * sectors * 6);
  for (let j = 0, q = 0; j < rings; j++) for (let i = 0; i < sectors; i++) {
    const a = j * (sectors + 1) + i, b = a + 1, c = a + sectors + 1, d = c + 1;
    idx[q++] = a; idx[q++] = c; idx[q++] = b; idx[q++] = b; idx[q++] = c; idx[q++] = d;
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute("position", new THREE.BufferAttribute(new Float32Array(NV * 3), 3));
  geo.setAttribute("aP", new THREE.BufferAttribute(aP, 2));
  geo.setAttribute("aDisc", new THREE.BufferAttribute(aDisc, 1));
  geo.setIndex(new THREE.BufferAttribute(idx, 1));

  /** The ground's material: the world's mesh, or (`detail`) the fine ground under the camera. */
  function groundMat(detail) {
  const mat = new THREE.MeshBasicNodeMaterial({ side: THREE.DoubleSide });
  const vN = varyingProperty("vec3", "vNormal"), vRho = varyingProperty("float", "vRho");
  const vP = varyingProperty("vec2", "vP"), vH = varyingProperty("float", "vH"), vLake = varyingProperty("float", "vLake");
  mat.positionNode = Fn(() => {
    let p, disc, spV = null;
    if (detail) {
      // (its grid, denser toward the middle: a point every ~0.4 of the even spacing there, 1.6 at the rim)
      const l = attribute("aL", "vec2");
      p = vec2(U.patchC).add(l.mul(abs(l).mul(0.6).add(0.4)).mul(U.patchR));
      // (its vertices' spacing there, in km: see mountain)
      spV = max(abs(l).x, abs(l).y).mul(1.2).add(0.4).mul(U.patchR).mul(2 * 6371 / PATCH_N);
      disc = discT(length(p));
    } else { p = attribute("aP", "vec2"); disc = attribute("aDisc", "float"); }
    vP.assign(p);
    const rho = length(p);
    const dir = p.div(max(rho, 1e-6));
    const sR = mix(disc, rho, U.m);
    const k = max(U.m, 0.0005);
    const ks = k.mul(sR);
    const n = vec3(dir.x.mul(sin(ks)), cos(ks), dir.y.negate().mul(sin(ks)));
    vN.assign(n); vRho.assign(rho);
    // the land's height (exaggerated: a relief map's)
    const f = fieldAt(p, true);
    const llE = planeToLL(p.add(f.zw));
    const A = ardaPick(p.add(f.xy), detail ? spV : true), rA = A.r;
    const bL = mix(U.bFar, U.b, meAt(planeToLL(p.add(f.xy))));
    const rE = read(tex.earthRelW, tex.earthRelR, llE, true);
    const s = mix(A.s, dec(rE.g), bL);
    const land = smoothstep(0.05, -0.12, s);
    // (the heights above ~1200 m squeezed: the ranges are drawn by their faceted peaks, the ground only lifts under them;
    // a broken range's ground laid down once Beleriand is drowned)
    const keepA = float(1).sub(goneAt(A.q).mul(U.bel)).mul(float(1).sub(laterAt(A.q).mul(U.pelGone)));
    // (the fine ground's foothills fade out toward its rim, where it meets the world's mesh)
    // (the fine ground stretches with the view: seen from mid-distance its vertices are ~40 km apart, and it takes the
    // world's wider skirts too)
    const h0A = rA.r.mul(HMAX);
    const bP = BROAD_ON && !LIGHT_ ? max(broadH(A.q, h0A, spV || true), mix(h0A, broadW(A.q, h0A), smoothstep(0.25, 0.7, U.patchR))) : broadH(A.q, h0A, spV || true);
    // (a range rising or going down, the Pelóri raised or the Iron Mountains broken: the whole range, carved, scaled up
    // or down; carved from its scaled height, its crests broke out in patches here and there as it rose, which, with
    // Aman drifting under the camera, rippled like a sea)
    const hAm = detail ? mix(h0A, bP, detailAt(p))
      : LIGHT_ || !BROAD_ON ? rA.r.mul(HMAX) : broadW(A.q, rA.r.mul(HMAX));
    const keepM = mix(keepA, float(1), bL);
    const hMF = mix(hAm, rE.r.mul(HMAX), bL), hM = hMF.mul(keepM);
    vH.assign(hM.mul(land));
    // (the fine ground: a hair above the world's mesh, which it covers)
    const hD = (detail ? mix(squeeze(hMF), mountain(hMF, planeToLL(A.q), spV), detailAt(p)) : squeeze(hMF)).mul(keepM);
    // (an inland water lies at its own level, the relief's there: at sea level it sank into a pit walled by its shores,
    // the Sea of Rhûn deepest; the sea itself has none)
    // (only a water of every age, a lake, not a sea over land that was: drowned Beleriand keeps its old heights)
    // (water now and in the First and Second Ages; not the Lamps' days, when the one land covered Rhûn and Helcar)
    // (already whole where the land starts to fade: between the two, the shore dipped to sea level, a moat round Rhûn)
    const lakeK = smoothstep(-0.2, -0.1, min(A.s, min(dec(rA.g), dec(rA.b)))).mul(float(1).sub(bL));
    // (its whole level, and the land's own lift: gated at 30-120 m, a lake 60 m up sat at a third of it, a pit again)
    const lakeW = smoothstep(5, 30, hM).mul(lakeK);
    vLake.assign(lakeW);
    const wl = max(land, lakeW);
    const h = hD.mul(wl).add(wl.mul(detail ? 70 : 40));
    // (the great wave of the Downfall, running out over the sea from where Númenor went down)
    const hW = waveAt(planeToLL(A.q)).mul(float(1).sub(land)).mul(2600);
    // (and none at the antipode, where the plane's rim closes up: see the colour stage)
    const lift = h.add(hW).div(6.371e6).mul(U.k).mul(float(1).sub(smoothstep(Math.PI - 0.05, Math.PI - 0.02, rho).mul(smoothstep(0.5, 0.9, U.m))));
    return vec3(dir.x.mul(sin(ks).div(k)), cos(ks).sub(1).div(k), dir.y.negate().mul(sin(ks).div(k))).add(n.mul(lift));
  })();

  mat.colorNode = Fn(() => {
    const p = vP;
    // (the world's mesh gives way where the fine ground is drawn)
    if (!detail) If(patchD(p).lessThan(0.93), () => { Discard(); });
    const f = fieldAt(p, false);
    const llE = planeToLL(p.add(f.zw));
    const A = ardaPick(p.add(f.xy), false);
    const rE = read(tex.earthRelW, tex.earthRelR, llE);
    const llA = planeToLL(A.q);
    const cA = read(tex.ardaColW, tex.ardaColR, llA).rgb.toVar(), cE = read(tex.earthColW, tex.earthColR, llE).rgb;
    // (a broken range, once Beleriand is drowned: painted as the land just north of it)
    if (PC_) If(U.bel.greaterThan(1e-3), () => {
      const g = goneAt(A.q).mul(U.bel);
      cA.assign(mix(cA, read(tex.ardaColW, tex.ardaColR, llA.add(vec2(0, 3.2 * D))).rgb, g));
    });
    // (the Pelóri not yet raised, while the land is one: painted as Valinor's plain just west of them)
    if (PC_) If(U.pelGone.greaterThan(1e-3), () => {
      const g = laterAt(A.q).mul(U.pelGone);
      cA.assign(mix(cA, read(tex.ardaColW, tex.ardaColR, llA.sub(vec2(3.0 * D, 0))).rgb, g));
    });
    // (Morgoth's shadow over Beleriand in his conquest, Silmarillion 18 to 23: spreading from Angband over the land
    // that the sea will take, the paint darkened toward ash; not Lindon, Ossiriand, which stood)
    if (PC_ && WORLD.conquest) If(U.dark.greaterThan(1e-3), () => {
      const c = WORLD.conquest.flame[0][0];
      const dA = length(vec2(llA.x.sub(c[0] * D).mul(Math.cos(c[1] * D)), llA.y.sub(c[1] * D)));
      const edge = mx_noise_float(vec3(llA.div(D).mul(0.8), 5.3)).mul(0.9 * D);
      const spread = smoothstep(U.darkR.mul(D), U.darkR.mul(D).sub(1.4 * D), dA.add(edge));
      const drowned = smoothstep(0.1, -0.2, dec(A.r.g)).mul(smoothstep(-0.05, 0.25, dec(A.r.b)));
      const w = spread.mul(drowned).mul(U.dark);
      cA.assign(mix(cA, cA.mul(vec3(0.42, 0.37, 0.34)).add(vec3(0.05, 0.035, 0.03)), w));
    });
    const meL = meAt(planeToLL(p.add(f.xy)));
    const bL = mix(U.bFar, U.b, meL), bcL = mix(U.bcFar, U.bc, meL);
    const s = mix(A.s, dec(rE.g), bL);
    const aa = max(fwidth(s).mul(0.9), 0.0015);
    // (round, the plane's rim closes up on one point, the world's middle's antipode, open sea in the South Pacific:
    // every direction of the plane meets there, the shore's width there is huge, and a grey half-land blot showed)
    const anti = smoothstep(Math.PI - 0.022, Math.PI - 0.008, vRho).mul(smoothstep(0.5, 0.9, U.m));
    const land = float(1).sub(smoothstep(aa.negate(), aa, s)).mul(float(1).sub(anti));
    // the land: the atlas's paint, its relief shaded in
    let ground = mix(cA, cE, bcL);
    // the fine ground's light: as the atlas lights its relief, from the heights at every pixel (the mesh's own facets
    // are a few km across: too coarse for a crest); its tangents from how the plane runs across the screen
    const pw = positionWorld;
    const nG = normalize(vN);
    const fx = normalize(cross(dFdx(pw), dFdy(pw)));
    const nF = select(dot(fx, nG).lessThan(0), fx.negate(), fx);
    let nD = nF;
    {
      const dpx = dFdx(p), dpy = dFdy(p), dwx = dFdx(pw), dwy = dFdy(pw);
      const det = dpx.x.mul(dpy.y).sub(dpx.y.mul(dpy.x));
      const ok = abs(det).greaterThan(1e-14);
      const sd = select(ok, det, float(1));
      // (d world / d plane x and y)
      const tX = dwx.mul(dpy.y).sub(dwy.mul(dpx.y)).div(sd), tY = dwy.mul(dpx.x).sub(dwx.mul(dpy.x)).div(sd);
      // (the light's step: the detail maps' own ~1.6 km where they are drawn, so the crests and dales of a range are
      // lit as the atlas lights them; 3.2 km elsewhere)
      // (and never finer than ~2 pixels on the screen: from the globe of the Third Age, lit at 3.2 km, a range's crests
      // and gullies crumpled into cobbles a pixel apart, all steep, all bare rock, and the Misty Mountains and the
      // ranges of the East stood as dry-stone walls round the lands; lit at the pixels' scale it is a massif, one
      // flank lit and one in shadow)
      const EPS = max(float((detail ? 1.6 : 3.2) / 6371), max(fwidth(p.x), fwidth(p.y)).mul(2.2));
      const kEff = U.k.div(6.371e6);
      // (a range broken, or not yet raised, is not lit as one: see the mesh's keepA)
      const keepF = float(1).sub(goneAt(A.q).mul(U.bel)).mul(float(1).sub(laterAt(A.q).mul(U.pelGone)));
      // (on the phones' tier the world's mesh skips the crests' noise: the plain relief, half the work)
      const hAt = !detail && LIGHT_ ? (q) => read(tex.ardaRelW, tex.ardaRelR, planeToLL(q), true).r.mul(HMAX).mul(keepF)
        : (q) => mountain(read(tex.ardaRelW, tex.ardaRelR, planeToLL(q), true).r.mul(HMAX), planeToLL(q), EPS.mul(6371)).mul(keepF);
      // (a step of EPS east and north on the plane, carried to each map by how its point runs across the screen: the
      // warp turns and stretches the maps under the plane)
      const toQ = (dqx, dqy) => [dqx.mul(dpy.y).sub(dqy.mul(dpx.y)).div(sd).mul(EPS), dqy.mul(dpx.x).sub(dqx.mul(dpy.x)).div(sd).mul(EPS)];
      // (each map's relief read only where it shows: the derivatives taken before the branches, as they must be)
      const [qAx, qAy] = toQ(dFdx(A.q), dFdy(A.q));
      const qE = p.add(f.zw);
      const [qEx, qEy] = toQ(dFdx(qE), dFdy(qE));
      const dA = vec2(0).toVar(), dE = vec2(0).toVar();
      If(bL.lessThan(0.999).and(land.greaterThan(0.001)), () => {
        const h0 = hAt(A.q);
        dA.assign(vec2(hAt(A.q.add(qAx)).sub(h0), hAt(A.q.add(qAy)).sub(h0)));
      });
      // (and our Earth's relief, lit the same way as its shapes take over)
      const hEAt = (q) => { const h = read(tex.earthRelW, tex.earthRelR, planeToLL(q), true).r.mul(HMAX); return min(h, 1200).add(max(h.sub(1200), 0).mul(0.55)); };
      If(bL.greaterThan(0.001).and(land.greaterThan(0.001)), () => {
        const e0 = hEAt(qE);
        dE.assign(vec2(hEAt(qE.add(qEx)).sub(e0), hEAt(qE.add(qEy)).sub(e0)));
      });
      const g2 = mix(dA, dE, bL).div(EPS).mul(kEff);
      const gx = g2.x, gy = g2.y;
      const nT = normalize(nG.sub(normalize(tX).mul(gx)).sub(normalize(tY).mul(gy)));
      const wD = select(ok, float(1), float(0)).mul(land);
      nD = normalize(mix(nF, nT, wD.mul(0.85)));
    }
    // the ground's grain, as the atlas's photographed ground has it close up: fields and copses in a mottle of greens
    // and straw, stuck to Arda's map (it rides the warp); faded where it would be finer than a pixel
    {
      const gq = vec2(llA.x.mul(cos(llA.y)), llA.y).div(D);
      const fw = max(fwidth(gq.x), fwidth(gq.y));
      const m1 = mx_noise_float(vec3(gq.mul(7.0), 1.7)), a1 = smoothstep(0.12, 0.04, fw);
      let mot = m1.mul(a1);
      if (!LIGHT_) {
        const m2 = mx_noise_float(vec3(gq.mul(26.0), 4.1)), a2 = smoothstep(0.035, 0.012, fw);
        mot = mot.add(m2.mul(a2).mul(0.6));
      }
      // (lighter and straw-coloured one way, a deeper green the other; none on the snows)
      const lum = dot(ground, vec3(0.3, 0.55, 0.15));
      const onGreen = smoothstep(0.75, 0.55, lum).mul(float(1).sub(bcL.mul(0.5)));
      ground = ground.mul(float(1).add(mot.mul(0.09).mul(onGreen)));
      ground = mix(ground, ground.mul(vec3(1.08, 1.04, 0.86)), max(mot, 0).mul(0.35).mul(onGreen));
    }
    // the heights as the atlas paints them: bare rock on the steep, scree below, snow on the crests
    {
      const slope = float(1).sub(abs(dot(nD, nG)));
      const nz = mx_noise_float(vec3(p.mul(180), 0.5)).mul(260);
      // (snow on the summits only, the steepest faces bare: with the line at ~3000 m the Misty Mountains, crests of
      // ~4000 m in a band ~80 km wide, were one white plateau from foot to foot. The atlas snows its crests, grey rock
      // on the flanks and green in the dales between)
      // (a high plain is not a mountain: Tibet, the Altiplano, Anatolia keep their own colour, with no scree, and snow
      // only far higher; all grey scree and speckled snow, Tibet was a slab of gravel)
      const flat = float(1).sub(smoothstep(0.03, 0.12, slope));
      // (bare rock and scree only where a pixel is finer than ~6 km: from the globe of the Third Age a range's flanks,
      // steep at its drawn height, were one dark grey-brown band, and with its peaks on top each range stood as a
      // dry-stone wall; from afar it keeps the atlas's paint, lit as a massif)
      const nearK = smoothstep(14 / 6371, 6 / 6371, max(fwidth(p.x), fwidth(p.y)));
      const rockW = smoothstep(0.04, 0.16, slope).mul(smoothstep(600, 1100, vH.add(nz))).mul(nearK);
      const screeW = smoothstep(1000, 1600, vH.add(nz)).mul(float(1).sub(rockW)).mul(float(1).sub(flat.mul(0.85))).mul(nearK);
      const snowLo = flat.mul(1900).add(3300);
      const snowW = smoothstep(snowLo, snowLo.add(600), vH.add(nz.mul(2.2))).mul(float(1).sub(smoothstep(0.25, 0.5, slope).mul(0.75)));
      ground = mix(ground, vec3(0.43, 0.40, 0.36), screeW.mul(0.55));
      ground = mix(ground, vec3(0.36, 0.33, 0.30), rockW.mul(0.8));
      ground = mix(ground, vec3(0.93, 0.94, 0.96), snowW.mul(float(1).sub(U.spring.mul(0.4))));
    }
    // (the snowfields and pale wastes textured: drifts, and long wind-streaks across them; flat, the Northern Waste was
    // a smear of white and beige over a third of the view)
    {
      const lumS = dot(ground, vec3(0.3, 0.55, 0.15)), sat = max(ground.x, max(ground.y, ground.z)).sub(min(ground.x, min(ground.y, ground.z)));
      // (by the colour's saturation for its lightness, in linear colour: the tundra's beige is ~0.45 of it, grass ~0.9,
      // Harad's sand ~1.1)
      const pale = smoothstep(0.38, 0.52, lumS).mul(smoothstep(0.62, 0.38, sat.div(max(lumS, 0.05))));
      const drift = mx_fractal_noise_float(vec3(p.mul(45), 4.1), 4, 2, 0.55);
      const streak = mx_noise_float(vec3(p.x.mul(40), p.y.mul(220), 6.7));
      ground = ground.mul(float(1).add(pale.mul(drift.mul(0.16).add(streak.mul(0.06)))));
      // (and the drifts whiter, the hollows a cold grey: lighter and darker alone, the waste still read as one flat tint)
      ground = mix(ground, vec3(0.95, 0.96, 0.98), pale.mul(smoothstep(0.05, 0.45, drift)).mul(0.45));
      ground = mix(ground, ground.mul(vec3(0.82, 0.86, 0.92)), pale.mul(smoothstep(-0.05, -0.4, drift)).mul(0.6));
    }
    // the Spring of Arda: under the Lamps the land was green and growing (not over the snows of the north)
    const lumG = dot(ground, vec3(0.3, 0.55, 0.15));
    // (a deep, young green, in meadows and darker swathes: pale, under the Lamps' bright light the land read as cream)
    const mead = mx_fractal_noise_float(vec3(p.mul(9), 0.7), 3, 2, 0.5);
    const greenG = mix(vec3(0.17, 0.34, 0.11), vec3(0.36, 0.53, 0.19), smoothstep(-0.35, 0.45, mead).mul(0.7).add(smoothstep(0.2, 0.7, lumG).mul(0.3)));
    // (the pale dry lands too, round the Great Lake where the Lamps' lights met: only the snows keep their white)
    // (the pale ring round the Great Lake too, its old shore's paint: only the far north's snows keep their white)
    const springOn = max(smoothstep(0.93, 0.84, lumG), smoothstep(50 * D, 44 * D, llA.y));
    ground = mix(ground, mix(ground, greenG, 0.85), U.spring.mul(springOn).mul(float(1).sub(bcL)));
    // (before the Lamps: nothing yet grew, Silm ch. 1. The land bare, earth and grey stone by its own lightness, in
    // broad patches; the snows keep their white)
    const bareN = mx_fractal_noise_float(vec3(p.mul(7), 2.3), 3, 2, 0.5);
    const bareG = mix(vec3(0.36, 0.27, 0.19), vec3(0.6, 0.5, 0.37), smoothstep(-0.4, 0.5, bareN).mul(0.6).add(smoothstep(0.25, 0.75, lumG).mul(0.4)));
    ground = mix(ground, bareG, U.barren.mul(springOn).mul(float(1).sub(bcL)).mul(0.9));
    ground = mix(ground, vec3(dot(ground, vec3(0.3, 0.55, 0.15))).mul(0.85), U.dim);
    // the sea: turquoise over the shelf, deep blue beyond; on the flat world the Outer Sea is darker and strange
    const off = clamp(s, 0, R);
    const shelf = smoothstep(0.9, 0.03, off);
    const nz = mx_fractal_noise_float(vec3(p.mul(60), time.mul(0.05)), 3, 2, 0.5);
    let sea = mix(vec3(0.045, 0.13, 0.25), vec3(0.11, 0.33, 0.42), shelf.add(nz.mul(0.04)));
    // (the surf; on a lake a narrow, faint one: the sea's wide pale band, seen close round the Sea of Rhûn, read as
    // the wall of a pit)
    sea = mix(sea, vec3(0.42, 0.62, 0.62), smoothstep(mix(float(0.12), float(0.035), vLake), 0.0, off).mul(mix(float(0.55), float(0.25), vLake)));
    const ek = smoothstep(F.knee - 0.06, F.knee + 0.05, vRho).mul(float(1).sub(U.m)).mul(U.ekkaia);
    // (the Outer Sea in slow swirls and rings of current round the world, not the fine grain of the seas inside: with
    // it, it read as a screen's static; only computed while the world is flat)
    const ekCol = vec3(0).toVar();
    If(ek.greaterThan(1e-3), () => {
      const nE = mx_fractal_noise_float(vec3(p.mul(7), time.mul(0.03)), 3, 2, 0.5);
      // (the rings for the far view: close, each was a broad stripe, and the sea read as brushed metal)
      const ringK = smoothstep(0.35, 1.4, fwidth(vRho.mul(150)));
      const ring = pow(sin(vRho.mul(150).add(nE.mul(7)).sub(time.mul(0.5))).mul(0.5).add(0.5), 4).mul(ringK);
      ekCol.assign(mix(vec3(0.03, 0.06, 0.16), vec3(0.10, 0.17, 0.33), nE.mul(0.6).add(0.5)).add(vec3(0.05, 0.08, 0.13).mul(ring)));
    });
    sea = mix(sea, ekCol, ek.mul(0.85));
    // the Grinding Ice: broken floes in the strait between Araman and the north of Middle-earth (on Arda's map, so
    // they ride the warp; thinning out toward the edges of the strait, gone as our Earth's shapes take over)
    // (a band along the strait itself, from Araman's shore to the Firth of Drengist, Fingolfin's way: an ellipse
    // stopped short of Aman, and his path set out over open sea)
    // (two legs, as his path runs: up Araman's coast to the north, then east over the strait)
    const qI = llA.div(D);
    const legI = (a, b) => {
      const t = clamp(dot(qI.sub(a), b.sub(a)).div(dot(b.sub(a), b.sub(a))), 0, 1);
      return qI.sub(mix(a, b, t)).div(5.2);
    };
    const d1 = legI(vec2(-55, 51), vec2(-45, 60)), d2 = legI(vec2(-45, 60), vec2(-22, 56.6));
    const dI = select(dot(d1, d1).lessThan(dot(d2, d2)), d1, d2);
    const inI = float(1).sub(smoothstep(0.55, 1.15, dot(dI, dI)));
    // (the noise only where there can be ice: elsewhere, and outside its years, nothing is computed)
    const ice = float(0).toVar(), iceCol = vec3(0).toVar();
    If(U.ice.greaterThan(1e-3).and(inI.greaterThan(1e-3)), () => {
      const nI = mx_fractal_noise_float(vec3(llA.div(D).mul(0.55), time.mul(0.004)), 3, 2.1, 0.55);
      // (drowned Beleriand's sea left open: with the land gone the floes spread down over it, far south of the strait;
      // thinned out southward, not faded: faded, they ended on a soft ruled line)
      const southI = smoothstep(58.5 * D, 53.5 * D, llA.y).mul(U.bel);
      const inS = inI.mul(float(1).sub(southI));
      const thI = mix(float(0.9), float(-0.3), inS);
      // (floes: the ice broken into plates by leads of dark water, each plate a little its own white; soft blobs alone
      // read as cotton on the sea)
      const wI = mx_worley_noise_vec2(vec3(qI.mul(1.7), 0.0));
      const lead = smoothstep(0.1, 0.03, wI.y.sub(wI.x));
      ice.assign(smoothstep(thI, thI.add(0.035), nI).mul(smoothstep(0.0, 0.2, inS)).mul(U.ice).mul(float(1).sub(bcL)).mul(smoothstep(0.7, 0.3, bL)).mul(float(1).sub(lead.mul(0.9))));
      iceCol.assign(mix(vec3(0.70, 0.79, 0.88), vec3(0.90, 0.94, 0.97), smoothstep(-0.1, 0.4, nI)).mul(float(0.92).add(wI.x.mul(0.12))));
    });
    sea = mix(sea, iceCol, ice);
    // (the great wave's foaming crest)
    sea = mix(sea, vec3(0.86, 0.93, 0.95), waveAt(llA).mul(0.85));
    // light
    const n = normalize(mix(nG, nD, land.mul(detail ? 1 : 0.8)));
    let light = vec3(U.ambient).toVar();
    light.addAssign(vec3(U.sunCol).mul(max(dot(n, U.sunDir), 0).mul(U.sun)));
    const lampAt = (L, I, rad, col) => {
      const d = L.sub(pw), dist = length(d);
      const att = I.div(float(1).add(pow(dist.div(rad), 2)));
      return col.mul(att.mul(max(dot(n, d.div(dist)), 0).mul(0.75).add(0.25)));
    };
    light.addAssign(lampAt(U.lampA, U.lampI, U.lampR, vec3(1.0, 0.86, 0.62)));
    light.addAssign(lampAt(U.lampB, U.lampI, U.lampR, vec3(1.0, 0.92, 0.75)));
    light.addAssign(lampAt(U.trees, U.treesI, U.treesR, vec3(U.treesCol)));
    // the glint of the light on the sea, broken by small waves (faded out where they would be finer than a pixel)
    const vdir = normalize(cameraPosition.sub(pw));
    let nS = nG;
    if (!LIGHT_) {
      const wf = float(260), e = float(0.35);
      const wp = pw.mul(wf).add(vec3(time.mul(0.12), 0, time.mul(0.07)));
      const n0 = mx_noise_float(wp);
      const grad = vec3(mx_noise_float(wp.add(vec3(e, 0, 0))).sub(n0), mx_noise_float(wp.add(vec3(0, e, 0))).sub(n0),
        mx_noise_float(wp.add(vec3(0, 0, e))).sub(n0)).div(e);
      const fine = smoothstep(0.012, 0.002, length(fwidth(pw)));
      nS = normalize(nG.sub(grad.sub(nG.mul(dot(grad, nG))).mul(fine.mul(0.22))));
    }
    // (the sparkle kept faint: bright, its specks read from afar as flotsam strewn on the sea)
    const glint = pow(max(dot(reflect(U.sunDir.negate(), nS), vdir), 0), 70).mul(U.sun).mul(0.12)
      .add(pow(max(dot(reflect(U.sunDir.negate(), nG), vdir), 0), 12).mul(U.sun).mul(0.06));
    const seaLit = sea.mul(light).mul(dot(nS, nG).mul(-4).add(5).clamp(0.9, 1.1));
    let col = mix(seaLit.add(glint.mul(float(1).sub(ice))), ground.mul(light), land);
    // fire where the Lamps fell
    // (the land breaks round where each fell: glowing cracks, thick near the Lamp, a few far off; the rest scorched)
    const nearL = max(float(1).div(float(1).add(pow(length(pw.sub(U.fireA)).div(U.fireR), 2))),
      float(1).div(float(1).add(pow(length(pw.sub(U.fireB)).div(U.fireR.mul(0.85)), 2))));
    // (the cracks thin out with distance and stop well short of the far coasts: a few bold ones, not a net)
    const cw = smoothstep(0.1, 0.75, nearL).mul(0.11);
    // (they run out from where each blow fell, as a pane breaks: jagged rays, with a few rings close in. Read on a
    // cylinder round the blow, angle by radius, so the rays wander a little and close up seamlessly all the way round)
    const rays = (c, R) => {
      const d = pw.sub(c), d2 = vec2(d.x, d.z), r = length(d2).add(1e-5), a = atan(d2.y, d2.x);
      const jag = mx_noise_float(vec3(d2.mul(float(5).div(R)), 3.1)).mul(0.16).add(mx_noise_float(vec3(d2.mul(float(16).div(R)), 7.3)).mul(0.04));
      const ray = abs(mx_noise_float(vec3(cos(a.add(jag)).mul(2.3), sin(a.add(jag)).mul(2.3), r.div(R).mul(1.3))));
      const ring = abs(mx_noise_float(vec3(cos(a).mul(0.8), sin(a).mul(0.8), r.div(R).mul(9))));
      const near = smoothstep(0.9, 0.25, r.div(R));
      return max(smoothstep(cw.add(1e-3), cw.mul(0.25), ray), smoothstep(cw.mul(0.8).add(1e-3), cw.mul(0.2), ring).mul(near));
    };
    const crack = max(rays(U.fireA, U.fireR), rays(U.fireB, U.fireR.mul(0.85))).mul(smoothstep(U.fireCut, U.fireCut.add(0.12), nearL));
    const glowF = crack.mul(2.4).add(nearL.mul(nearL).mul(0.9)).mul(U.fire).mul(land);
    col = mix(col, col.mul(0.55), smoothstep(0.1, 0.5, nearL).mul(U.fire).mul(land));
    col = col.add(vec3(1.0, 0.42, 0.1).mul(glowF).mul(mx_noise_float(vec3(p.mul(90), time.mul(1.2))).mul(0.35).add(0.9)));
    // the rift: while Aman and the East tear away, the new sea where they lay glows along both torn shores
    if (PC_) {
      // (only while they part: the three extra reads are skipped for the rest of the film)
      const riftG = float(0).toVar();
      If(U.join.greaterThan(1e-3).and(U.join.lessThan(0.999)), () => {
        // (the sea a piece lay on while the land was one: where the piece's own shape sits, slid in by its whole offset)
        let gap = float(0);
        offU.forEach((o, k) => {
          gap = max(gap, float(1).sub(smoothstep(0.3, 0.5, abs(pieceAt(p.add(f.xy).sub(o)).sub(k + 1)))));
        });
        const tear = smoothstep(0.0, 0.12, float(1).sub(U.join)).mul(smoothstep(0.0, 0.35, U.join));
        const edge = smoothstep(1.1, 0.0, off).mul(float(1).sub(land));
        riftG.assign(gap.mul(tear).mul(edge).mul(mx_noise_float(vec3(p.mul(70), time.mul(0.8))).mul(0.4).add(0.8)));
      });
      col = col.add(vec3(0.9, 0.22, 0.03).mul(riftG.mul(riftG).mul(1.3)));
    }
    // lines of latitude and longitude, once the world is ours
    const g = vec2(llE.x, llE.y).div(D * 30);
    // (longitude jumps by a full turn on the meridian opposite the world's middle, in the Pacific: there its width took
    // the jump, and a dashed line ran down the ocean. The same longitude wrapped to jump elsewhere keeps it narrow)
    const gx2 = fract(g.x.sub(lon0 / (D * 30)).div(12)).mul(12);
    const gw = vec2(min(fwidth(g.x), fwidth(gx2)), fwidth(g.y));
    const gl = smoothstep(gw.mul(1.2), vec2(0), abs(fract(g.add(0.5)).sub(0.5)));
    col = mix(col, vec3(0.75, 0.82, 0.9), max(gl.x, gl.y).mul(0.12).mul(U.grid).mul(float(1).sub(land.mul(0.5))).mul(float(1).sub(anti)));
    return col.mul(U.fade);
  })();
  // (the land's paint is in sRGB; the shader works in linear light: the textures are flagged so and decoded on read)

  return mat;
  }
  const mat = groundMat(false);
  const mesh = new THREE.Mesh(geo, mat);
  mesh.frustumCulled = false;

  // the fine ground under the camera (see patchD)
  const PN = light ? 150 : 300;
  const pGeo = new THREE.BufferGeometry();
  const aL = new Float32Array((PN + 1) * (PN + 1) * 2);
  for (let j = 0, v = 0; j <= PN; j++) for (let i = 0; i <= PN; i++, v++) { aL[v * 2] = i / PN * 2 - 1; aL[v * 2 + 1] = j / PN * 2 - 1; }
  const pIdx = new Uint32Array(PN * PN * 6);
  for (let j = 0, q = 0; j < PN; j++) for (let i = 0; i < PN; i++) {
    const a = j * (PN + 1) + i, b = a + 1, c = a + PN + 1, d = c + 1;
    pIdx[q++] = a; pIdx[q++] = c; pIdx[q++] = b; pIdx[q++] = b; pIdx[q++] = c; pIdx[q++] = d;
  }
  pGeo.setAttribute("position", new THREE.BufferAttribute(new Float32Array((PN + 1) * (PN + 1) * 3), 3));
  pGeo.setAttribute("aL", new THREE.BufferAttribute(aL, 2));
  pGeo.setIndex(new THREE.BufferAttribute(pIdx, 1));
  const patch = new THREE.Mesh(pGeo, groundMat(true));
  patch.frustumCulled = false;
  patch.visible = false;

  /**
   * The woods of Arda: a board-game tree on each point of `rows` (Float32Array of lon, lat, kind, seed: the texture
   * build's arda-trees.bin), stood where that point of Arda's map is now. The warp's field says where a point of the
   * plane comes from; a tree needs the inverse (where its point of Arda went), found by a few rounds of that field in
   * its vertex stage. A tree grows only on the land of the moment (Beleriand's woods go down with it) and fades as the
   * lands take our shapes. `size`: its height in world units, before U.treesOn.
   */
  function buildTrees(rows, { size = 0.0016, limit = Infinity } = {}) {
    // (`limit`: the most trees; thinned evenly over all the woods, every peak kept. Cut at the first `limit` rows, as
    // before, the Light tier lost whole woods and every peak of the close-up region)
    // (the Spring of Arda's trees, seeds over 2, are thinned on their own: they stand only while the Lamps do, when
    // the other woods are not drawn, so they never add to the others' load)
    const all = rows.length / 4;
    let nTrees = 0, nSpring = 0;
    for (let i = 0; i < all; i++) if (rows[i * 4 + 2] < 2.5) { if (rows[i * 4 + 3] > 1.5) nSpring++; else nTrees++; }
    const every = Math.max(1, Math.ceil(nTrees / limit)), everyS = Math.max(1, Math.ceil(nSpring / limit)), keep = new Uint8Array(all);
    for (let i = 0, t = 0, ts = 0; i < all; i++) {
      keep[i] = rows[i * 4 + 2] > 2.5 || (rows[i * 4 + 3] > 1.5 ? ts++ % everyS === 0 : t++ % every === 0) ? 1 : 0;
    }
    // (our Earth's peaks only on its great ranges: on the lower highlands, Ethiopia's or the Zagros, they gathered in
    // round scabs on the globe)
    // (and none at all now: at the end of the film the globe stood with the Himalaya's and the Andes' 3D peaks, ranges
    // the story never had; the ranges standing at the end are Middle-earth's, over Europe: see U.meEnd)
    for (let i = 0; i < all; i++) if (rows[i * 4 + 2] === 4) keep[i] = 0;
    const kits = treeKits();
    const group = new THREE.Group();
    const thinK = float(Math.min(1.7, Math.sqrt(every)));
    U.treesOn = uniform(0);
    // (clearings: the standing pieces' places in the plane and their reach, so no wood grows through a city; set each
    // frame by the page, the pieces nearest the camera first)
    U.clear = uniformArray(Array.from({ length: CLEARINGS }, () => new THREE.Vector4(9, 9, 1e-4, 0)), "vec4");
    U.treeSize = uniform(size);
    for (let kind = 0; kind < kits.length; kind++) for (let fam = 0; fam < kits[kind].length; fam++) {
      // (each kind's trees shared among its families by their seed)
      const nf = kits[kind].length, pick = [];
      for (let i = 0; i < all; i++) if (keep[i] && rows[i * 4 + 2] === kind && Math.min(nf - 1, Math.floor(rows[i * 4 + 3] * 7.31 % 1 * nf)) === fam) pick.push(i);
      if (!pick.length) continue;
      const g = new THREE.InstancedBufferGeometry();
      const kg = kits[kind][fam];
      g.index = kg.index;
      g.setAttribute("position", kg.attributes.position);
      g.setAttribute("color", kg.attributes.color);
      const iT = new Float32Array(pick.length * 4);
      pick.forEach((i, j) => { iT[j * 4] = rows[i * 4] * D; iT[j * 4 + 1] = rows[i * 4 + 1] * D; iT[j * 4 + 2] = rows[i * 4 + 3]; iT[j * 4 + 3] = kind; });
      g.setAttribute("iTree", new THREE.InstancedBufferAttribute(iT, 4));
      g.instanceCount = pick.length;
      const m = new THREE.MeshStandardNodeMaterial({ vertexColors: true, flatShading: true, roughness: 0.9, metalness: 0 });
      const vLand = varyingProperty("float", "vLand"), vDark = varyingProperty("float", "vDark");
      m.positionNode = Fn(() => {
        const it = attribute("iTree", "vec4");
        const llA = it.xy;                                         // (its place on Arda's map: lon, lat in radians)
        const onE = abs(it.w.sub(4)).lessThan(0.5);                // (a peak of our Earth: it follows the Earth's map)
        const broken = it.w.greaterThan(4.5);                      // (a peak of the Iron Mountains: gone with Beleriand)
        // its point of the plane on its map
        const cl = cos(llA.y), dl = llA.x.sub(lon0);
        const cc = clamp(float(sinL0).mul(sin(llA.y)).add(float(cosL0).mul(cl).mul(cos(dl))), -1, 1);
        const c = cc.acos(), kk = select(c.greaterThan(1e-6), c.div(sin(c)), float(1));
        const qa = vec2(kk.mul(cl).mul(sin(dl)), kk.mul(float(cosL0).mul(sin(llA.y)).sub(float(sinL0).mul(cl).mul(cos(dl)))));
        // (on a piece of the one land of the Lamps: slid in with it while the land is one)
        let qs = qa;
        if (PC_) {
          const pc = pieceAt(qa);
          let off = vec2(0);
          offU.forEach((o, k) => { off = off.add(o.mul(select(abs(pc.sub(k + 1)).lessThan(0.5), float(1), float(0)))); });
          qs = qa.add(select(onE, vec2(0), off.mul(U.join)));
        }
        // where that point is now: p + field(p).xy = qs, by a few rounds
        const p = qs.toVar();
        for (let r = 0; r < 4; r++) { const f = fieldAt(p, true); p.assign(qs.sub(select(onE, f.zw, f.xy))); }
        // the ground there, as the world's mesh has it
        const rA = read(tex.ardaRelW, tex.ardaRelR, llA, true), rE = read(tex.earthRelW, tex.earthRelR, llA, true);
        const sh = select(onE, dec(rE.g), ardaShore(rA, llA));
        const land = smoothstep(-0.03, -0.12, sh);
        // (Morgoth's shadow over Beleriand's woods as over its ground: see the mesh's colour)
        const cq = WORLD.conquest?.flame[0][0];
        if (cq) {
          const dA = length(vec2(llA.x.sub(cq[0] * D).mul(Math.cos(cq[1] * D)), llA.y.sub(cq[1] * D)));
          const drowned = smoothstep(0.1, -0.2, dec(rA.g)).mul(smoothstep(-0.05, 0.25, dec(rA.b)));
          vDark.assign(smoothstep(U.darkR.mul(D), U.darkR.mul(D).sub(1.4 * D), dA).mul(drowned).mul(U.dark));
        } else vDark.assign(0);
        const h = select(onE, rE.r, rA.r).mul(HMAX).toVar();
        // (under the fine ground, its foothills: see broadH)
        If(detailAt(p).greaterThan(1e-3).and(onE.not()), () => { h.assign(mix(h, broadH(qa, h), detailAt(p))); });
        // (at the very end Middle-earth's own ranges stand again over Europe, where the warp lays them: the Misty
        // Mountains, the White Mountains, the Mountains of Shadow; nowhere else; each on our Earth's ground there)
        const endK = U.meEnd.mul(meAt(llA)).mul(select(broken, float(0), float(1))).mul(select(it.w.greaterThan(2.5), float(1), float(0)));
        const hE = float(0).toVar(), landE = float(1).toVar();
        If(endK.greaterThan(1e-3), () => {
          const fP = fieldAt(p, true);
          const rP = read(tex.earthRelW, tex.earthRelR, planeToLL(p.add(fP.zw)), true);
          hE.assign(rP.r.mul(HMAX));
          // (and only where our Earth is land: the Mountains of Shadow's southern spurs stood in the Adriatic)
          landE.assign(smoothstep(-0.03, -0.12, dec(rP.g)));
        });
        const rho = max(length(p), 1e-6), dir = p.div(rho);
        // (on the ground as the mesh draws it while a range rises or goes down: see keepM)
        const keepP = float(1).sub(goneAt(qa).mul(U.bel)).mul(float(1).sub(laterAt(qa).mul(U.pelGone)));
        // (the fine ground's vertex spacing under it, so it stands on the ground as drawn: see mountain)
        const uP = max(abs(p.sub(U.patchC)).x, abs(p.sub(U.patchC)).y).div(max(U.patchR, 1e-6)).min(1);
        const spP = sqrt(uP.mul(2.4).add(0.16)).mul(U.patchR).mul(2 * 6371 / PATCH_N);
        const discR = rho.sub(float(1 - F.discSlope).mul(
          float(2 * F.discW).mul(pow(clamp(rho.sub(F.knee - F.discW).div(2 * F.discW), 0, 1), 3).sub(pow(clamp(rho.sub(F.knee - F.discW).div(2 * F.discW), 0, 1), 4).div(2)))
            .add(max(rho.sub(F.knee + F.discW), 0))));
        const sR = mix(discR, rho, U.m), k = max(U.m, 0.0005), ks = k.mul(sR);
        const n = vec3(dir.x.mul(sin(ks)), cos(ks), dir.y.negate().mul(sin(ks)));
        const base = vec3(dir.x.mul(sin(ks).div(k)), cos(ks).sub(1).div(k), dir.y.negate().mul(sin(ks).div(k)))
          .add(n.mul(mix(mix(squeeze(h), mountain(h, llA, spP), detailAt(p)).mul(keepP), squeeze(hE), endK).add(mix(float(40), float(70), detailAt(p))).div(6.371e6).mul(U.k)));
        const peak = it.w.greaterThan(2.5);
        // (a tree of the Spring of Arda: its seed raised by 2; it grows only while the Lamps stand)
        const spring = it.z.greaterThan(1.5), sd = fract(it.z);
        let open = float(1);
        for (let k = 0; k < CLEARINGS; k++) {
          const c = U.clear.element(k);
          open = open.mul(smoothstep(c.z.mul(0.55), c.z, length(p.sub(c.xy))));
        }
        // a tree: not on the heights, only seen close, gone once the lands are ours; a peak: Arda's until the shapes
        // become ours, then ours
        const bL = mix(U.bFar, U.b, meAt(llA));
        const ardaOn = float(1).sub(smoothstep(0.25, 0.55, bL)).mul(float(1).sub(goneAt(qa).mul(U.bel)))
          .mul(float(1).sub(laterAt(qa).mul(U.pelGone).mul(1.6)).max(0)).max(endK), earthOn = smoothstep(0.45, 0.75, bL);
        // (a peak gives way to the fine ground's own ranges under the camera)
        // (only Arda's: our Earth has no carved ranges in the fine ground, and close up its peaks went, leaving the
        // ranges as smooth tubes)
        const grow = land.mul(mix(float(1), landE, endK)).mul(select(peak, select(onE, earthOn, ardaOn.mul(select(broken, float(1).sub(U.bel), float(1)))
          .mul(mix(smoothstep(0.55, 0.15, detailAt(p)), float(1), endK))),
          smoothstep(3600, 2600, h).mul(ardaOn).mul(U.treesOn).mul(open).mul(select(spring, U.spring, float(1)))));
        vLand.assign(grow);
        // (a peak stands as high as the land over the squeezed ground, and about as wide; a tree is a token)
        // (on the globe, a range seen edge-on at its rim is laid down: drawn high to be seen from afar, it stood out of
        // the globe's outline like a fence)
        const edgeOn = smoothstep(0.04, 0.32, dot(n, normalize(cameraPosition.sub(base))));
        const ph = max(h.sub(squeeze(h)).add(700), 800).div(6.371e6).mul(U.kPeak).mul(select(onE, float(1.35), float(1.15)))
          .mul(mix(float(1), edgeOn, U.m));
        // (each peak its own height, width and turn, by its seed: all alike and all facing one way, a range read as a
        // fence of the same peak)
        const pv = fract(it.z.mul(7.31)), pa = it.z.mul(6.2832);
        // (crowns wider than tall, the old dark woods' widest: at one row a cell, round crowns on their trunks left the
        // ground between them, and Mirkwood read close up as an orchard)
        // (thinned for the Light tier, each crown wider by how many it stands for, up to 1.7: a phone's Mirkwood read as
        // a lawn with shrubs)
        // (the Spring's own trees 3.6x: seen from the dive over Almaren at 2.4x they were specks, and the "multitude of
        // growing things" (Silmarillion 1) read as a bare green plain)
        const wide = select(spring, float(3.6), select(it.w.greaterThan(1.5), float(1.75), float(1.4)).mul(thinK));
        const sx = select(peak, ph.mul(pv.mul(0.35).add(0.7)).max(U.treeSize.mul(1.6)), U.treeSize.mul(sd.mul(0.5).add(0.75)).mul(wide)).mul(grow);
        const sy = select(peak, ph.mul(it.z.mul(0.45).add(0.75)), U.treeSize.mul(sd.mul(0.5).add(0.75)).mul(select(spring, float(3.6), float(1)))).mul(grow);
        const t1 = normalize(cross(n, select(peak, vec3(cos(pa), 0.0, sin(pa)), vec3(0.31, 0.0, 0.95)))), t2 = cross(t1, n);
        const q = positionGeometry;
        // (and set a little off the crest line, either side: on it, every peak in one row, a range was a comb)
        const sideK = select(peak, pv.sub(0.5).mul(ph).mul(2.2), float(0));
        return base.sub(n.mul(select(peak, ph.mul(0.12), float(0)))).add(t1.mul(q.x.mul(sx).add(sideK))).add(n.mul(q.y.mul(sy))).add(t2.mul(q.z.mul(sx)));
      })();
      const tint = kind >= 3 ? float(1) : fract(attribute("iTree", "vec4").z).mul(0.25).add(0.88);
      m.colorNode = kind >= 3 ? attribute("color", "vec3").mul(tint)
        : mix(attribute("color", "vec3").mul(tint), vec3(0.16, 0.13, 0.11), vDark.mul(0.8));
      const im = new THREE.Mesh(g, m);
      im.frustumCulled = false;
      im.userData.kind = kind;
      group.add(im);
    }
    return group;
  }
  return { mesh, patch, U, updateField, field, buildTrees, CLEARINGS };
}

/** The film's three trees, faceted like the atlas's board-game woods (unit height, foot at 0): a round broadleaf, a
 * fir, and the dark gnarled tree of the old woods. Vertex colours, flat-shaded by the material. */
function treeKits() {
  const paint = (g, col) => {
    g = g.index ? g.toNonIndexed() : g;
    const n = g.attributes.position.count, c = new Float32Array(n * 3);
    for (let i = 0; i < n; i++) { const y = g.attributes.position.getY(i); const cc = col(y); c[i * 3] = cc[0]; c[i * 3 + 1] = cc[1]; c[i * 3 + 2] = cc[2]; }
    g.setAttribute("color", new THREE.BufferAttribute(c, 3));
    g.deleteAttribute("normal"); g.deleteAttribute("uv");
    return g;
  };
  const merge = (parts) => {
    let n = 0;
    for (const p of parts) n += p.attributes.position.count;
    const pos = new Float32Array(n * 3), col = new Float32Array(n * 3);
    let o = 0;
    for (const p of parts) { pos.set(p.attributes.position.array, o * 3); col.set(p.attributes.color.array, o * 3); o += p.attributes.position.count; }
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.BufferAttribute(pos, 3));
    g.setAttribute("color", new THREE.BufferAttribute(col, 3));
    g.setIndex([...Array(n).keys()]);
    return g;
  };
  const trunk = (h, r) => paint(new THREE.CylinderGeometry(r * 0.7, r, h, 5).translate(0, h / 2, 0), () => [0.36, 0.25, 0.15]);
  // the woods: the atlas's own trees (tree-kit.js), its light pieces as the far woods draw them; a few families for each
  // kind of wood, picked by each tree's seed. (The film's own ball-on-a-stick trees stood in for them before.)
  // (the barest of them, the phones' pieces, on every tier: the film's woods are tens of thousands of trees seen from
  // afar, and the fuller pieces made them some 16 million vertices a frame)
  const far = buildFarTrees({ lite: true });
  const unit = (g) => {
    g = g.clone();
    g.computeBoundingBox();
    const b = g.boundingBox, h = b.max.y - b.min.y;
    g.translate(-(b.min.x + b.max.x) / 2, -b.min.y, -(b.min.z + b.max.z) / 2).scale(1 / h, 1 / h, 1 / h);
    g.deleteAttribute("normal"); g.deleteAttribute("uv");
    // (the kit's colours are linear, as THREE.Color keeps them; this film's tree colours are written as seen: lifted
    // back, or under the film's lights the woods turned near black)
    const c = g.attributes.color;
    for (let i = 0; i < c.array.length; i++) c.array[i] = Math.pow(c.array[i], 1 / 2.2);
    return g;
  };
  const woods = [[far.broad, far.birch], [far.conifer, far.pine], [far.mirk, far.ancient]].map((fs) => fs.map(unit));
  const broad = merge([trunk(0.35, 0.07),
    paint(new THREE.IcosahedronGeometry(0.36, 0).scale(1, 0.9, 1).translate(0, 0.62, 0), (y) => (y > 0.7 ? [0.42, 0.62, 0.24] : [0.27, 0.47, 0.18]))]);
  const fir = merge([trunk(0.2, 0.05),
    paint(new THREE.ConeGeometry(0.3, 0.5, 6).translate(0, 0.42, 0), () => [0.16, 0.36, 0.22]),
    paint(new THREE.ConeGeometry(0.22, 0.42, 6).translate(0, 0.72, 0), () => [0.2, 0.42, 0.25])]);
  const old = merge([trunk(0.3, 0.09),
    paint(new THREE.DodecahedronGeometry(0.34, 0).scale(1.2, 0.8, 1.1).translate(0, 0.55, 0), (y) => (y > 0.6 ? [0.2, 0.34, 0.17] : [0.13, 0.24, 0.13])),
    paint(new THREE.DodecahedronGeometry(0.2, 0).translate(0.18, 0.8, 0.05), () => [0.22, 0.37, 0.18])]);
  // a peak: a main faceted cone with two shoulders, rock below, snow on top
  const rock = (y) => (y > 0.72 ? [0.93, 0.93, 0.9] : y > 0.45 ? [0.58, 0.54, 0.5] : [0.47, 0.42, 0.36]);
  const cone = (r, h, x, z, seg, rot) => paint(new THREE.ConeGeometry(r, h, seg).rotateY(rot).translate(x, h / 2, z), rock);
  const peak = merge([cone(0.5, 1, 0, 0, 5, 0.3), cone(0.32, 0.62, 0.32, 0.12, 5, 1.1), cone(0.28, 0.5, -0.26, -0.18, 4, 0.6)]);
  void broad; void fir; void old;
  return [...woods, [peak], [peak], [peak]];
}
