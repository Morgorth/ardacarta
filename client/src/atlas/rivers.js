// Rivers as water ribbons following the terrain: deep in the middle, shallow and soft at the edges, the
// current running downstream in streaks (faster where the river falls), whitewater in the rapids, and
// wider the longer the river. Zoomed out they keep a bold width on screen, the Anduin broadest, as on a
// campaign map.
import * as THREE from "three/webgpu";
import {
  color, float, vec2, vec3, time, normalize, mx_noise_float, transformNormalToView, mix,
  attribute, smoothstep, abs, clamp, uniform, max, positionGeometry, texture, positionWorld,
} from "three/tsl";
import { groundUniforms } from "./ground-material.js";
import { flowWaves, waterColour, shows, grazing, rainRipples } from "./water-look.js";

// The Mouths of Anduin (RotK V-9, Appendix A): the arms of its delta drawn as broad as a great river's arms (km).
const DELTA_ARMS = { "hydro/ethir-anduin-west": 1.0, "hydro/ethir-anduin-middle": 0.9, "hydro/ethir-anduin-inner": 0.8,
  "hydro/ethir-anduin-east": 0.9 };

/** The ground as the terrain mesh draws it close up (terrain-cdlod.js): vertices on the height grid's texel corners,
 * each quad two flat triangles split along its anti-diagonal (it stands above the smooth height in places). */
export function meshHeight(atlas) {
  const TR = atlas.terrain, res = TR.res_km, tox = TR.offset_km[0] - TR.sizeX / 2, toz = TR.offset_km[1] - TR.sizeZ / 2;
  return (x, z) => {
    const u = (x - tox) / res, v = (z - toz) / res, i = Math.floor(u), j = Math.floor(v), fx = u - i, fz = v - j;
    const H = (a, b) => atlas.heightAt(tox + a * res, toz + b * res);
    const ha = H(i, j), hb = H(i, j + 1), hc = H(i + 1, j + 1), hd = H(i + 1, j);
    return fx + fz <= 1 ? ha + (hd - ha) * fx + (hb - ha) * fz : hc + (hb - hc) * (1 - fx) + (hd - hc) * (1 - fz);
  };
}

/** Per frame: `px` = km per screen pixel at the view's focus. Rivers never get thinner
 * than a few pixels (the great rivers bolder), and lift clear of the coarse far terrain. */
export const riverUniforms = { px: uniform(0.02) };

/** The current's base speed (km/s, at the map's scale): slow on the plains, faster where the river falls. */
const V0 = 0.09;
const speedAt = (drop) => 1 + Math.min(drop, 3) * 1.6;

/** `cuts`: [{x, z, r}] (km) where a hero model covers the river with water of its own.
 *  `falls`: [{x, z, r}] (km) where a miniature's falls land: the river leaves them white. */
/** `opening`: the rivers as the opening view shows them, map blue (see riverMaterial); `group.userData.full()` makes
 * the whole material, swapped in when built (main.js). */
export function buildRivers(atlas, cuts = [], falls = [], { opening = false } = {}) {
  const m = riverMaterial(atlas, opening);

  // The ground as the terrain mesh draws it close up (terrain-cdlod.js): vertices on the height grid's texel corners,
  // each quad two flat triangles split along its anti-diagonal. Where a levelled pad ends in a step across a river,
  // that surface stands well above the smooth height, and a ribbon laid on the smooth height was hidden under it.
  const meshAt = meshHeight(atlas);
  const group = new THREE.Group();
  for (const r of atlas.meta.rivers || []) {
    // Densify (~0.4 km), smooth, and keep only what lies on the map.
    const pts = [];
    for (let i = 0; i < r.points.length - 1; i++) {
      const [ax, az] = r.points[i], [bx, bz] = r.points[i + 1];
      const n = Math.max(1, Math.ceil(Math.hypot(bx - ax, bz - az) / 0.4));
      for (let k = 0; k < n; k++) pts.push([ax + (bx - ax) * k / n, az + (bz - az) * k / n]);
    }
    pts.push(r.points[r.points.length - 1]);
    // A river whose data ends just short of its lake or sea runs on to the shore, a little past it onto the water
    // (the Forest River stopped 2 km short of the Long Lake, by Lake-town).
    const names0 = atlas.biomeNames, wetAt = (x, z) => /^(lake|ocean)$/.test(names0[atlas.biomeAt(x, z)] || "");
    let reach = Infinity;
    {
      const n = pts.length, [ax, az] = pts[Math.max(0, n - 5)], [bx, bz] = pts[n - 1], L = Math.hypot(bx - ax, bz - az);
      if (L > 0.05 && !wetAt(bx, bz)) {
        const ux = (bx - ax) / L, uz = (bz - az) / L;
        let hit = -1;
        for (let t = 0.2; t <= 6; t += 0.2) if (wetAt(bx + ux * t, bz + uz * t)) { hit = t; break; }
        if (hit > 0) {
          // (two land-type cells past the first wet one: the drawn shore can lie well beyond the cells' edge, at the
          // Long Lake 1.4 km; the ribbon running on under the lake's edge is lost in its water)
          reach = n;
          for (let t = 0.4; t < hit + 2.4; t += 0.4) pts.push([bx + ux * t, bz + uz * t]);
          pts.push([bx + ux * (hit + 2.4), bz + uz * (hit + 2.4)]);
        }
      }
    }
    // (the pipeline already gives rivers their smooth natural course and carves the channel
    // along it: only a light smoothing here, so the ribbon stays in its channel)
    for (let pass = 0; pass < 1; pass++) {
      for (let i = 1; i < pts.length - 1; i++) {
        pts[i] = [(pts[i - 1][0] + 2 * pts[i][0] + pts[i + 1][0]) / 4, (pts[i - 1][1] + 2 * pts[i][1] + pts[i + 1][1]) / 4];
      }
    }
    const inside = pts.filter(([x, z]) => Math.abs(x) < atlas.sizeX / 2 - 5 && Math.abs(z) < atlas.sizeZ / 2 - 5);
    if (inside.length < 2) continue;
    // Width grows downstream to a maximum set by the river's length (the Anduin is broad).
    let lenKm = 0;
    for (let i = 1; i < pts.length; i++) lenKm += Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]);
    // (a great river's delta arms are the river itself, split: broad from their head, not streams from a spring)
    const arm = DELTA_ARMS[r.id];
    const wMax = arm ?? Math.min(2.2, Math.max(0.45, lenKm / 650));
    const pos = [], idx = [], acr = [], stp = [], flw = [], hlf = [], rnk = [], sd = [];
    const rk = Math.min(1, Math.max(0, (wMax - 0.45) / 1.75));     // 0 a stream .. 1 the Anduin
    // Where the river runs through a lake (or reaches the sea) the water surface takes over.
    const names = atlas.biomeNames;
    const wet = inside.map(([x, z], i) => { const n = names[atlas.biomeAt(x, z)];
      if (i >= reach && inside.length === pts.length) return false;          // (the run on to the shore is drawn)
      return n === "lake" || n === "ocean" || cuts.some((c) => (x - c.x) ** 2 + (z - c.z) ** 2 < c.r * c.r); });
    // The water surface only ever runs downhill: a profile that never rises (from the lowest of
    // centre and banks), so foam marks real falls, not a bank the ribbon brushed.
    const prof = new Float32Array(inside.length);
    for (let i = 0; i < inside.length; i++) {
      const [x, z] = inside[i];
      prof[i] = Math.min(atlas.heightAt(x, z), i > 0 ? prof[i - 1] : Infinity);
    }
    // Widths: a stream at the source, broad downstream; narrowed in a gorge, where the ground at its edges stands well
    // above the water (a broad ribbon there cut into the walls along the terrain's facets in a saw-tooth, the Anduin
    // below the Argonath), then smoothed along the river so it does not narrow and widen in steps.
    const tan = inside.map((_, i) => {
      const [nx, nz] = inside[Math.min(i + 1, inside.length - 1)], [px, pz] = inside[Math.max(i - 1, 0)];
      const L = Math.hypot(nx - px, nz - pz) || 1;
      return [(nx - px) / L, (nz - pz) / L];
    });
    const wide = new Float32Array(inside.length);
    for (let i = 0, d = 0; i < inside.length; i++) {
      const [x, z] = inside[i], [tx, tz] = tan[i];
      if (i > 0) d += Math.hypot(x - inside[i - 1][0], z - inside[i - 1][1]);
      let w = arm ? wMax : Math.min(wMax, 0.28 + d / 260);
      const c0 = atlas.heightAt(x, z);
      for (let k = 0; k < 5; k++) {
        const ex = -tz * w / 2, ez = tx * w / 2;
        if (Math.max(atlas.heightAt(x + ex, z + ez), atlas.heightAt(x - ex, z - ez)) - c0 > 0.35) w *= 0.8;
        else break;
      }
      wide[i] = w;
    }
    const wideS = wide.map((_, i) => {
      let sum = 0, n = 0;
      for (let k = Math.max(0, i - 4); k <= Math.min(inside.length - 1, i + 4); k++) { sum += wide[k]; n++; }
      return Math.min(sum / n, wide[i] * 1.25);
    });
    let s = 0, ft = 0, white = 0;
    for (let i = 0; i < inside.length; i++) {
      const [x, z] = inside[i];
      const [tx, tz] = tan[i];
      const [nx, nz] = inside[Math.min(i + 1, inside.length - 1)], [px, pz] = inside[Math.max(i - 1, 0)];
      const L = Math.hypot(nx - px, nz - pz) || 1;
      const ds = i > 0 ? Math.hypot(x - inside[i - 1][0], z - inside[i - 1][1]) : 0;
      s += ds;
      const w = wideS[i];
      const ox = -tz * w / 2, oz = tx * w / 2;
      // On the valley floor; where the banks rise steeply (a narrow valley in hill country) a little
      // up them, or the coarser terrain mesh seen from afar closes over the water in patches.
      const floor = Math.min(atlas.heightAt(x, z), atlas.heightAt(x + ox, z + oz), atlas.heightAt(x - ox, z - oz));
      const bankL = atlas.heightAt(x + ox * 3, z + oz * 3), bankR = atlas.heightAt(x - ox * 3, z - oz * 3);
      // (never under the ground at its own centre line: where it runs across a slope, one bank lower than the other,
      // the lowest of the three left it buried, the River Running vanishing below the Front Gate)
      // ...nor under the gullies the terrain shader adds on steep, rocky ground (up to ~0.17: terrain-cdlod.js)
      const e = 0.6, gx = (atlas.heightAt(x + e, z) - atlas.heightAt(x - e, z)) / (2 * e), gz = (atlas.heightAt(x, z + e) - atlas.heightAt(x, z - e)) / (2 * e);
      const sn = Math.hypot(gx, gz) / Math.sqrt(1 + gx * gx + gz * gz), rocky = Math.min(Math.max((sn - 0.12) / 0.33, 0), 1);
      // (a great river spans several cells; its data line wanders up to ~0.6 km off the carved channel, and lifted to
      // the ground at its centre the water humped over every bank the line crossed, the Anduin climbing below the
      // Harlond: the second-lowest of five samples across it stands for its bed)
      let centre;
      if (w < 1.0) centre = Math.max(atlas.heightAt(x, z), meshAt(x, z));
      else {
        const hs = [-1, -0.5, 0, 0.5, 1].map((k) => atlas.heightAt(x + ox * k, z + oz * k)).sort((a, b) => a - b);
        centre = hs[1];
      }
      const y = Math.max(floor + 0.12 + Math.min(0.6, 0.45 * Math.max(0, Math.min(bankL, bankR) - floor)),
        centre + 0.06 + 0.18 * rocky * rocky * (3 - 2 * rocky));   // (lifted, or its waterline sawed along the bank's facets)
      // Drop per km of river (exaggerated scene units): high where it runs through mountains.
      const ip = Math.max(i - 1, 0), inx = Math.min(i + 1, inside.length - 1);
      const drop = Math.abs(prof[ip] - prof[inx]) / Math.max(L, 0.01)
        / (1 + (w - 0.28) * 2.5);                       // great rivers need a real fall to foam
      pos.push(x + ox, y, z + oz, x - ox, y, z - oz);
      ft += ds / speedAt(drop);
      // (whitewater carries on below a fall, dying away over a few km, instead of stopping at its foot)
      white = Math.max(drop, white * Math.exp(-ds / 2.5));
      for (const f of falls) { const d = Math.hypot(x - f.x, z - f.z); if (d < f.r) white = Math.max(white, 3.2 * (1 - d / f.r)); }
      acr.push(-1, 1); stp.push(white, white); flw.push(ft, ft); hlf.push(w / 2, w / 2); rnk.push(rk, s / lenKm, rk, s / lenKm);
      sd.push(-tz, tx, -tz, tx);
      if (i > 0 && !wet[i] && !wet[i - 1]) { const a = (i - 1) * 2; idx.push(a, a + 2, a + 1, a + 1, a + 2, a + 3); }
    }
    // A great river's water never climbs downstream (beyond a whisker for the terrain's facets): where its bed rose
    // over a bank, the water held at the level upstream, the bank showing through rather than the river going up.
    if (wMax >= 1.0) {
      // (not in a gorge, where it runs narrowed between walls: there it keeps to its own bed)
      let lvl = Infinity;
      for (let i = 0; i < inside.length; i++) {
        const y = pos[i * 6 + 1];
        if (wet[i] || wideS[i] < 1.0) { lvl = wet[i] ? Infinity : y; continue; }
        const ds = i > 0 ? Math.hypot(inside[i][0] - inside[i - 1][0], inside[i][1] - inside[i - 1][1]) : 0;
        lvl = Math.min(y, lvl + 0.02 * ds);
        pos[i * 6 + 1] = pos[i * 6 + 4] = lvl;
      }
    }
    if (!idx.length) continue;
    const geo = new THREE.BufferGeometry();
    geo.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
    geo.setAttribute("rAcross", new THREE.Float32BufferAttribute(acr, 1));
    geo.setAttribute("rSteep", new THREE.Float32BufferAttribute(stp, 1));
    geo.setAttribute("rFlow", new THREE.Float32BufferAttribute(flw, 1));
    geo.setAttribute("rHalf", new THREE.Float32BufferAttribute(hlf, 1));
    geo.setAttribute("rRank", new THREE.Float32BufferAttribute(rnk, 2));
    geo.setAttribute("rSide", new THREE.Float32BufferAttribute(sd, 2));
    geo.setIndex(idx);
    geo.computeVertexNormals();
    const mesh = new THREE.Mesh(geo, m);
    mesh.receiveShadow = true;
    mesh.renderOrder = 2;
    group.add(mesh);
  }
  if (opening) group.userData.full = () => riverMaterial(atlas, false);
  return group;
}

/** The rivers' material (`opening`: map blue, see buildRivers). */
function riverMaterial(atlas, opening) {
  const m = new THREE.MeshPhysicalNodeMaterial({ polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 });
  const px = riverUniforms.px;
  const across = attribute("rAcross", "float"), steep = attribute("rSteep", "float");
  // (rFlow: how far the water has travelled, in km at the base speed: the current's pattern runs along it at a
  // steady rate and so moves faster wherever the river is steep, without tearing where the speed changes)
  const flowT = attribute("rFlow", "float");
  // (rank and how far along the river, packed: WebGPU allows only 8 vertex buffers)
  const half = attribute("rHalf", "float"), rf = attribute("rRank", "vec2"), rank = rf.x, side = attribute("rSide", "vec2");
  // Screen-space minimum width, broadening from source to mouth: ~1.5 px for a brook up to ~10 px at the
  // Anduin's mouth (a campaign map's great river is a bold band, not a thread).
  const frac = rf.y;
  const pxHalf = mix(float(0.55), float(1), frac.sqrt()).mul(rank.mul(4.2).add(0.8));
  const want = max(half, px.mul(pxHalf));
  const grow = want.sub(half);                                    // edge -1 lies on +side
  m.positionNode = positionGeometry.sub(vec3(side.x, 0, side.y).mul(across).mul(grow))
    .add(vec3(0, px.mul(0.9).add(grow.mul(0.12)), 0));
  // zoomed out: read as map blue (the opening's rivers always are: the compiler drops the current, foam and rain)
  const farView = opening ? float(1) : smoothstep(0.05, 0.4, px);
  const edge = abs(across);
  // The current: flow space is (km across, km travelled).
  const q = vec2(across.mul(want), flowT.sub(time.mul(V0)));
  const w = opening ? { h: float(0), n: vec3(0, 1, 0) } : flowWaves(vec2(q.x, flowT), V0, 0.7);
  // Depth: deepest mid-stream, the great rivers deeper; shallows at the banks show their bed.
  const depthM = float(1).sub(edge.mul(edge)).mul(rank.mul(14).add(2.5));
  // (dark and a little green: under the blue sky light a water-blue albedo comes out a bright azure)
  let col = waterColour(depthM).mul(vec3(0.42, 0.48, 0.4));
  // streaks of the current catching the sky
  col = mix(col, col.mul(1.5).add(0.025), smoothstep(0.2, 0.7, w.h).mul(0.4));
  // Whitewater: streaks that run downstream where the river falls fast.
  const streak = mx_noise_float(vec2(across.mul(3.0), q.y.mul(1.6))).mul(0.5).add(0.5);
  const churn = mx_noise_float(vec2(across.mul(9.0), q.y.mul(6.0))).mul(0.5).add(0.5);
  // (light streaks where a mountain stream runs steadily downhill, so it still reads as a blue river; heavy
  // white only at real falls: the River Running below the Front Gate, ~120 m a km, was a white band like a road)
  const rapids = smoothstep(0.08, 0.6, steep).mul(0.4).add(smoothstep(1.2, 3.5, steep).mul(0.6));
  const foam = clamp(rapids.mul(smoothstep(0.45, 0.8, streak.mul(0.7).add(churn.mul(0.3)))), 0, 0.92);
  // a lace of foam along the banks, close in
  const lace = smoothstep(0.78, 0.97, edge).mul(smoothstep(0.55, 0.8, churn)).mul(shows(0.4)).mul(0.45);
  col = mix(col, color(0xe8f0ee), clamp(foam.add(lace), 0, 0.92));
  // Zoomed out: map blue with a darker rim, so the river reads as a band across the land.
  const mapCol = mix(color(0x3b86b4), color(0x1f557c), smoothstep(0.55, 0.9, edge));
  col = mix(col, mapCol, farView);
  const drops = opening ? vec3(0) : rainRipples(positionWorld.xz);   // rain on the river
  col = col.add(drops.z.mul(0.06));
  m.colorNode = col.mul(float(1).sub(groundUniforms.far));
  m.roughnessNode = mix(mix(float(0.13), float(0.55), foam), float(0.9), farView);
  m.metalnessNode = float(0);
  // (reflections a little tinted and dimmed, so a river seen low across the land stays blue, not milky sky)
  const gz = grazing();
  m.specularIntensityNode = mix(mix(float(0.18), float(0.12), gz), float(0.15), farView);
  m.specularColorNode = color(0xbcd8f0);
  const S = vec3(side.x, 0, side.y), T = vec3(side.y, 0, side.x.negate());
  const nW = S.mul(w.n.x.negate()).add(T.mul(w.n.z)).add(vec3(0, w.n.y, 0));
  m.normalNode = transformNormalToView(normalize(mix(nW.add(vec3(drops.x, 0, drops.y).mul(0.5)), vec3(0, 1, 0), farView.add(foam.mul(0.5)).add(gz.mul(0.5)).clamp(0, 1))));
  // (and melts into the lake or sea it runs into: the water sheets lie below its ribbon)
  const coast = texture(atlas.sdfTex, positionWorld.xz.div(vec2(atlas.sizeX, atlas.sizeZ)).add(0.5)).r.mul(255).sub(128).div(4);
  const mouth = smoothstep(-0.9, -0.1, coast);
  m.opacityNode = float(1).sub(smoothstep(mix(float(0.7), float(0.88), farView), 1.0, edge)).mul(float(1).sub(groundUniforms.far)).mul(mouth);
  m.transparent = true;
  m.depthWrite = false;
  return m;
}
