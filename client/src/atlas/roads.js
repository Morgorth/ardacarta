// Roads as worn earth ribbons draped on the terrain: a pale, trodden middle with
// grassy, broken edges, so they read like tracks across the land, not paint.
import * as THREE from "three/webgpu";
import { color, float, vec2, vec3, positionWorld, positionGeometry, mix, attribute, smoothstep, abs, mx_noise_float, uniform, fract, step, max } from "three/tsl";
import { groundUniforms } from "./ground-material.js";

const WIDTH = 0.32;     // km: a miniature road, as wide as the town models expect

/** Per-frame: `halfWidth` (km) keeps roads a couple of pixels wide when zoomed out;
 * `dash` (km) keeps the parchment map's dashes the same size on screen. */
export const roadUniforms = { halfWidth: uniform(WIDTH / 2), dash: uniform(8), lift: uniform(0) };

/** `cuts`: circles [{x, z, r}] (km) the roads stop short of, where a piece's own paving takes over. */
export function buildRoads(atlas, cuts = []) {
  const m = new THREE.MeshStandardNodeMaterial({ polygonOffset: true, polygonOffsetFactor: -3, polygonOffsetUnits: -3 });
  const across = attribute("rdAcross", "float"), side = attribute("rdSide", "vec2"), along = attribute("rdAlong", "float");
  // Widen from the centre line as the camera pulls back (geometry is built at WIDTH).
  const grow = max(roadUniforms.halfWidth.sub(WIDTH / 2), 0);
  // Edge -1 lies on +side. Lifted with distance: the log depth buffer ignores polygon offset,
  // and far terrain LODs are coarser than the height map the road was draped on.
  m.positionNode = positionGeometry.sub(vec3(side.x, 0, side.y).mul(across).mul(grow)).add(vec3(0, roadUniforms.lift, 0));
  const p = positionWorld.xz;
  const grit = mx_noise_float(p.mul(9.0)).mul(0.5).add(0.5);
  const wear = mx_noise_float(p.mul(1.3)).mul(0.5).add(0.5);
  const edge = abs(across);
  // Two wheel ruts and a grassy crown, fraying at the sides.
  const ruts = smoothstep(0.18, 0.32, abs(edge.sub(0.45))).oneMinus().mul(0.25);
  let col = mix(color(0xb59f78), color(0x9c8461), grit);
  col = col.mul(float(1).sub(ruts));
  const far = groundUniforms.far;
  // Zoomed out, the tracks darken toward ink-brown so they read against the green.
  col = mix(col, color(0x6a4826), smoothstep(0.25, 1.0, roadUniforms.halfWidth));
  m.colorNode = col.mul(float(1).sub(far));
  // On the parchment map: dashed red ink, as roads are drawn on the old maps.
  m.emissiveNode = color(0x8a2a18).mul(far);
  m.roughnessNode = float(0.95);
  m.metalnessNode = float(0);
  const fray = smoothstep(0.55, 1.0, edge.add(wear.sub(0.5).mul(0.35)));
  const dashes = step(0.42, fract(along.div(roadUniforms.dash))).mul(float(1).sub(smoothstep(0.55, 1.0, edge)));
  m.opacityNode = mix(float(1).sub(fray).mul(0.92), dashes, far);
  m.transparent = true;
  m.depthWrite = false;

  const group = new THREE.Group();
  for (const r of atlas.meta.roads || []) {
    // Densify (~0.3 km) and smooth so roads curve rather than kink at waypoints.
    const pts = [];
    for (let i = 0; i < r.points.length - 1; i++) {
      const [ax, az] = r.points[i], [bx, bz] = r.points[i + 1];
      const n = Math.max(1, Math.ceil(Math.hypot(bx - ax, bz - az) / 0.3));
      for (let k = 0; k < n; k++) pts.push([ax + (bx - ax) * k / n, az + (bz - az) * k / n]);
    }
    pts.push(r.points[r.points.length - 1]);
    for (let pass = 0; pass < 10; pass++) {
      for (let i = 1; i < pts.length - 1; i++) {
        pts[i] = [(pts[i - 1][0] + 2 * pts[i][0] + pts[i + 1][0]) / 4, (pts[i - 1][1] + 2 * pts[i][1] + pts[i + 1][1]) / 4];
      }
    }
    const runs = [[]];
    for (const p of pts) {
      const out = Math.abs(p[0]) >= atlas.sizeX / 2 - 5 || Math.abs(p[1]) >= atlas.sizeZ / 2 - 5 ||
        cuts.some((c) => Math.hypot(p[0] - c.x, p[1] - c.z) < c.r);
      if (out) { if (runs[runs.length - 1].length) runs.push([]); } else runs[runs.length - 1].push(p);
    }
    for (const inside of runs) {
      if (inside.length < 2) continue;
      const pos = [], idx = [], acr = [], sd = [], alg = [];
      let s = 0;
      for (let i = 0; i < inside.length; i++) {
        const [x, z] = inside[i];
        const [nx, nz] = inside[Math.min(i + 1, inside.length - 1)], [px, pz] = inside[Math.max(i - 1, 0)];
        let tx = nx - px, tz = nz - pz;
        const L = Math.hypot(tx, tz) || 1; tx /= L; tz /= L;
        const ox = -tz * WIDTH / 2, oz = tx * WIDTH / 2;
        if (i > 0) s += Math.hypot(x - inside[i - 1][0], z - inside[i - 1][1]);
        // Each edge follows the ground under it, so the road drapes over hills.
        pos.push(x + ox, atlas.heightAt(x + ox, z + oz) + 0.05, z + oz, x - ox, atlas.heightAt(x - ox, z - oz) + 0.05, z - oz);
        acr.push(-1, 1); sd.push(-tz, tx, -tz, tx); alg.push(s, s);
        if (i > 0) { const a = (i - 1) * 2; idx.push(a, a + 2, a + 1, a + 1, a + 2, a + 3); }
      }
      const geo = new THREE.BufferGeometry();
      geo.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
      geo.setAttribute("rdAcross", new THREE.Float32BufferAttribute(acr, 1));
      geo.setAttribute("rdSide", new THREE.Float32BufferAttribute(sd, 2));
      geo.setAttribute("rdAlong", new THREE.Float32BufferAttribute(alg, 1));
      geo.setIndex(idx);
      geo.computeVertexNormals();
      const mesh = new THREE.Mesh(geo, m);
      mesh.receiveShadow = true;
      mesh.renderOrder = 1;
      mesh.name = r.id;
      group.add(mesh);
    }
  }
  return group;
}
