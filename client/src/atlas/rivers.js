// Rivers as water ribbons following the terrain: deep in the middle, shallow and soft at
// the edges, whitewater where they drop steeply, and wider the longer the river.
import * as THREE from "three/webgpu";
import {
  color, float, vec2, vec3, positionWorld, time, normalize, mx_noise_float, transformNormalToView, mix,
  attribute, smoothstep, abs, clamp, uniform, max, positionGeometry,
} from "three/tsl";
import { groundUniforms } from "./ground-material.js";

/** Per frame: `px` = km per screen pixel at the view's focus. Rivers never get thinner
 * than a few pixels (the great rivers bolder), and lift clear of the coarse far terrain. */
export const riverUniforms = { px: uniform(0.02) };

/** `cuts`: [{x, z, r}] (km) where a hero model covers the river with water of its own. */
export function buildRivers(atlas, cuts = []) {
  const m = new THREE.MeshStandardNodeMaterial({ polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 });
  const p = positionWorld.xz;
  const across = attribute("rAcross", "float"), steep = attribute("rSteep", "float"), along = attribute("rAlong", "float");
  // (rank and how far along the river, packed: WebGPU allows only 8 vertex buffers)
  const half = attribute("rHalf", "float"), rf = attribute("rRank", "vec2"), rank = rf.x, side = attribute("rSide", "vec2");
  // Screen-space minimum width, tapering from source to mouth: ~1 px for a brook's springs
  // up to ~4 px at the Anduin's mouth (a map's rivers thicken as they gather water).
  const frac = rf.y;
  const want = max(half, riverUniforms.px.mul(rank.mul(1.35).add(0.75)).mul(mix(float(0.5), float(1), frac.sqrt())));
  const grow = want.sub(half);                                    // edge -1 lies on +side
  m.positionNode = positionGeometry.sub(vec3(side.x, 0, side.y).mul(across).mul(grow))
    .add(vec3(0, max(riverUniforms.px.mul(0.9), 0.0), 0));
  const farView = smoothstep(0.05, 0.4, riverUniforms.px);        // zoomed out: read as map blue
  const flow = mx_noise_float(p.mul(2.2).add(vec2(time.mul(0.25), time.mul(0.18))));
  const edge = abs(across);
  let col = mix(color(0x1d4f5f), color(0x2f6a72), flow.mul(0.5).add(0.5));
  col = mix(col, color(0x5b8f86), smoothstep(0.45, 1.0, edge));                // shallows
  // Whitewater: streaks that run downstream where the river falls fast.
  const streak = mx_noise_float(vec2(across.mul(3.0), along.mul(1.6).sub(time.mul(1.4)))).mul(0.5).add(0.5);
  // (light streaks where a mountain stream runs steadily downhill, so it still reads as a blue river; heavy
  // white only at real falls: the River Running below the Front Gate, ~120 m a km, was a white band like a road)
  const foam = smoothstep(0.08, 0.6, steep).mul(0.35).add(smoothstep(1.4, 4.0, steep).mul(0.6)).mul(smoothstep(0.45, 0.8, streak));
  col = mix(col, color(0xe8f0ee), clamp(foam, 0, 0.9));
  col = mix(col, color(0x2a6a9c), farView);
  m.colorNode = col.mul(float(1).sub(groundUniforms.far));
  m.roughnessNode = mix(mix(float(0.14), float(0.6), foam), float(0.9), farView);
  m.metalnessNode = float(0);
  m.normalNode = transformNormalToView(normalize(vec3(flow.mul(0.12), 1, flow.mul(0.08))));
  m.opacityNode = float(1).sub(smoothstep(0.7, 1.0, edge)).mul(float(1).sub(groundUniforms.far));
  m.transparent = true;
  m.depthWrite = false;

  // The ground as the terrain mesh draws it close up (terrain-cdlod.js): vertices on the height grid's texel corners,
  // each quad two flat triangles split along its anti-diagonal. Where a levelled pad ends in a step across a river,
  // that surface stands well above the smooth height, and a ribbon laid on the smooth height was hidden under it.
  const TR = atlas.terrain, res = TR.res_km, tox = TR.offset_km[0] - TR.sizeX / 2, toz = TR.offset_km[1] - TR.sizeZ / 2;
  const meshAt = (x, z) => {
    const u = (x - tox) / res, v = (z - toz) / res, i = Math.floor(u), j = Math.floor(v), fx = u - i, fz = v - j;
    const H = (a, b) => atlas.heightAt(tox + a * res, toz + b * res);
    const ha = H(i, j), hb = H(i, j + 1), hc = H(i + 1, j + 1), hd = H(i + 1, j);
    return fx + fz <= 1 ? ha + (hd - ha) * fx + (hb - ha) * fz : hc + (hb - hc) * (1 - fx) + (hd - hc) * (1 - fz);
  };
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
    const wMax = Math.min(2.2, Math.max(0.45, lenKm / 650));
    const pos = [], idx = [], acr = [], stp = [], alg = [], hlf = [], rnk = [], sd = [];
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
      let w = Math.min(wMax, 0.28 + d / 260);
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
    let s = 0;
    for (let i = 0; i < inside.length; i++) {
      const [x, z] = inside[i];
      const [tx, tz] = tan[i];
      const [nx, nz] = inside[Math.min(i + 1, inside.length - 1)], [px, pz] = inside[Math.max(i - 1, 0)];
      const L = Math.hypot(nx - px, nz - pz) || 1;
      if (i > 0) s += Math.hypot(x - inside[i - 1][0], z - inside[i - 1][1]);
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
      const y = Math.max(floor + 0.12 + Math.min(0.6, 0.45 * Math.max(0, Math.min(bankL, bankR) - floor)),
        (w < 1.0 ? Math.max(atlas.heightAt(x, z), meshAt(x, z)) : atlas.heightAt(x, z)) + 0.06 + 0.18 * rocky * rocky * (3 - 2 * rocky));   // (a great river spans several cells: lifted, its waterline sawed along the bank's facets)
      // Drop per km of river (exaggerated scene units): high where it runs through mountains.
      const ip = Math.max(i - 1, 0), inx = Math.min(i + 1, inside.length - 1);
      const drop = Math.abs(prof[ip] - prof[inx]) / Math.max(L, 0.01)
        / (1 + (w - 0.28) * 2.5);                       // great rivers need a real fall to foam
      pos.push(x + ox, y, z + oz, x - ox, y, z - oz);
      acr.push(-1, 1); stp.push(drop, drop); alg.push(s, s); hlf.push(w / 2, w / 2); rnk.push(rk, s / lenKm, rk, s / lenKm);
      sd.push(-tz, tx, -tz, tx);
      if (i > 0 && !wet[i] && !wet[i - 1]) { const a = (i - 1) * 2; idx.push(a, a + 2, a + 1, a + 1, a + 2, a + 3); }
    }
    if (!idx.length) continue;
    const geo = new THREE.BufferGeometry();
    geo.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
    geo.setAttribute("rAcross", new THREE.Float32BufferAttribute(acr, 1));
    geo.setAttribute("rSteep", new THREE.Float32BufferAttribute(stp, 1));
    geo.setAttribute("rAlong", new THREE.Float32BufferAttribute(alg, 1));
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
  return group;
}
