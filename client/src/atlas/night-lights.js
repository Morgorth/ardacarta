// Lights in the windows by night: lamps and hearths in the towns and villages as dusk falls, most of them out again in
// the small hours; the elves' lamps silver-gold, the dwarves' forges orange, the Enemy's fortresses lit red.
//
// The lights are found on the miniatures themselves: their window panes (the dark glass the kits paint on walls) or,
// on pieces with no painted windows, here and there along their walls.
import * as THREE from "three/webgpu";
import {
  instancedBufferAttribute, uniform, float, vec3, uv, length, smoothstep, mx_noise_float, vec2, time, max, cameraPosition,
} from "three/tsl";

// How many lights a place has, by its kind.
const COUNT = { city: 90, town: 44, village: 26, dwelling: 12, haven: 36, fortress: 26, delving: 16 };
const COLOUR = { elf: 0xffe8b8, valar: 0xfff0c0, dwarf: 0xff9038, dark: 0xff3810, corsair: 0xffa050 };
const WARM = 0xffad55;
// Never lit: the dead, the ruined and the empty.
const DARK_PLACES = /ruin|weathertop|amon-hen|argonath|dead-marshes/;

export const lampUniforms = {
  lamps: uniform(0),          // 0 by day .. 1 at night: how many lights are lit
  late: uniform(0),           // 0 in the evening .. 1 in the small hours: households abed
  pxK: uniform(0.001),        // km per pixel at 1 km from the eye
};

/** Candidate spots (model metres) on one model: [x, y, z, nx, ny, nz] each, windows if it has them. */
function spotsOf(meshes) {
  const windows = [], walls = [], wallArea = [];
  const a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3(), n = new THREE.Vector3(), e1 = new THREE.Vector3(), e2 = new THREE.Vector3();
  for (const im of meshes) {
    const name = im.material.name || "";
    if (/grass|turf|heath|rock|water|glow|smoke|scree|ash|snow|holly|sail|gold|hide|lava|eye|map_/.test(name)) continue;
    const g = im.geometry, pos = g.attributes.position, col = g.attributes.color, index = g.index;
    const paint = /paint/.test(name) && col;
    const triCount = index ? index.count / 3 : pos.count / 3;
    for (let t = 0; t < triCount; t++) {
      const i0 = index ? index.getX(t * 3) : t * 3, i1 = index ? index.getX(t * 3 + 1) : t * 3 + 1, i2 = index ? index.getX(t * 3 + 2) : t * 3 + 2;
      a.fromBufferAttribute(pos, i0); b.fromBufferAttribute(pos, i1); c.fromBufferAttribute(pos, i2);
      n.crossVectors(e1.subVectors(b, a), e2.subVectors(c, a));
      const area = n.length() / 2;
      if (area < 1e-4) continue;
      n.normalize();
      if (Math.abs(n.y) > 0.3) continue;                              // upright faces only
      const cy = (a.y + b.y + c.y) / 3;
      if (cy < 0.8) continue;
      if (paint) {
        const r = col.getX(i0), gg = col.getY(i0), bb = col.getZ(i0);
        const lum = 0.3 * r + 0.55 * gg + 0.15 * bb;
        // (the hobbits' warm painted panes glow by themselves: see settlements.js. A lamp sprite sits in some, for the halo)
        const warmPane = Math.abs(r - 0.98) < 0.03 && Math.abs(gg - 0.86) < 0.03 && Math.abs(bb - 0.5) < 0.03;
        if (warmPane || (lum < 0.2 && gg < r * 1.4 + 0.04)) {        // dark glass, not dark leaves
          windows.push([(a.x + b.x + c.x) / 3, cy, (a.z + b.z + c.z) / 3, n.x, n.y, n.z]);
          continue;
        }
        if (/free_paint/.test(name)) continue;                          // (painted rock, earth and bark: no lights)
      }
      if (cy > 40) continue;                                             // (no lamps up the towers' spires)
      const u = Math.random(), v = Math.random(), su = Math.sqrt(u);
      const p = a.clone().multiplyScalar(1 - su).addScaledVector(b, su * (1 - v)).addScaledVector(c, su * v);
      walls.push([p.x, p.y, p.z, n.x, n.y, n.z]);
      wallArea.push(area);
    }
  }
  return { windows, walls, wallArea };
}

function pick(spots, k) {
  const { windows, walls, wallArea } = spots;
  const out = [];
  if (windows.length >= 8) {
    for (let i = 0; i < k; i++) out.push(windows[Math.floor(Math.random() * windows.length)]);
    return out;
  }
  if (!walls.length) return windows;
  let total = 0;
  const cum = wallArea.map((x) => (total += Math.sqrt(x)));
  for (let i = 0; i < k; i++) {
    const r = Math.random() * total;
    let lo = 0, hi = cum.length - 1;
    while (lo < hi) { const m = (lo + hi) >> 1; if (cum[m] < r) lo = m + 1; else hi = m; }
    out.push(walls[lo]);
  }
  return out.concat(windows);
}

export function buildNightLights(settlements) {
  // the models: their meshes, and the placed pieces that use each
  const models = new Map();
  for (const { im, items } of settlements.instances) {
    const key = items[0]?.piece;
    if (!key) continue;
    if (!models.has(key)) models.set(key, { meshes: [], items: items.map(({ p, q, s, piece }) => ({ p, q, s, piece })) });
    models.get(key).meshes.push(im);
  }
  const lights = [];                                     // { item, local: Vector3, size (model metres), col, seed }
  for (const { meshes, items } of models.values()) {
    const lit = items.filter(({ piece }) => COUNT[piece.type] && !DARK_PLACES.test(piece.id));
    if (!lit.length) continue;
    const spots = spotsOf(meshes);
    for (const item of lit) {
      const pc = item.piece;
      const k = Math.round(COUNT[pc.type] * (pc.hero ? 1.4 : 1));
      const col = new THREE.Color(COLOUR[pc.culture] ?? WARM);
      for (const [x, y, z, nx, ny, nz] of pick(spots, k)) {
        lights.push({ item, local: new THREE.Vector3(x + nx * 0.35, y + ny * 0.35, z + nz * 0.35), size: 3.4, col, seed: Math.random(),
          always: pc.culture === "dark" ? 1 : 0 });
      }
    }
  }
  const N = Math.max(1, lights.length);
  const posA = new THREE.InstancedBufferAttribute(new Float32Array(N * 4), 4);
  const colA = new THREE.InstancedBufferAttribute(new Float32Array(N * 4), 4);
  lights.forEach((L, i) => colA.setXYZW(i, L.col.r, L.col.g, L.col.b, L.seed + L.always * 2));
  const m = new THREE.SpriteNodeMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending });
  m.fog = false;
  const P = instancedBufferAttribute(posA), Cc = instancedBufferAttribute(colA);
  const seed = Cc.w.fract(), always = Cc.w.greaterThan(1.5).select(float(1), float(0));
  m.positionNode = P.xyz;
  // at least a couple of pixels wide, however far: a town twinkles from afar
  const eyeD = length(P.xyz.sub(cameraPosition));
  m.scaleNode = vec2(max(P.w, eyeD.mul(lampUniforms.pxK).mul(3.4)));
  // lit one by one as dusk falls; most out again late at night
  const on = smoothstep(seed.mul(0.55).add(0.1), seed.mul(0.55).add(0.22), lampUniforms.lamps)
    .mul(float(1).sub(smoothstep(seed.mul(0.9), seed.mul(0.9).add(0.05), lampUniforms.late).mul(0.85)).max(always.mul(lampUniforms.lamps)));
  const flick = mx_noise_float(vec2(time.mul(1.7), seed.mul(97))).mul(0.18).add(0.92);
  const d = length(uv().sub(0.5)).mul(2);
  const core = smoothstep(0.45, 0.0, d), halo = smoothstep(1.0, 0.0, d).pow(2.2);
  m.colorNode = Cc.xyz.mul(core.mul(4.0).add(halo.mul(1.1))).mul(on).mul(flick);
  m.opacityNode = float(1);
  const sprite = new THREE.Sprite(m);
  sprite.count = lights.length;
  sprite.frustumCulled = false;
  sprite.renderOrder = 6;
  sprite.visible = false;
  // where the pieces stand now (they grow from afar)
  const m4 = new THREE.Matrix4(), sc = new THREE.Vector3(), w = new THREE.Vector3();
  let seen = -1;
  function place() {
    const tall = settlements.tall;
    for (let i = 0; i < lights.length; i++) {
      const { item: { p, q, s, piece }, local, size } = lights[i];
      const f = Math.max(piece.f, 1e-4);
      const ty = piece.f > 1.01 && !piece.land ? 1 + (tall - 1) * Math.min(1, (piece.f - 1) / 0.5) : 1;
      m4.compose(p, q, sc.copy(s).multiplyScalar(f).multiply(w.set(1, ty, 1)));
      w.copy(local).applyMatrix4(m4);
      posA.setXYZW(i, w.x, w.y, w.z, piece.f < 0.05 ? 0 : size * s.x * f);
    }
    posA.needsUpdate = true;
  }
  console.info(`[Ardacarta] night lights: ${lights.length}`);
  return {
    sprite,
    update(lamps, late, camera, visible) {
      lampUniforms.lamps.value = lamps;
      lampUniforms.late.value = late;
      lampUniforms.pxK.value = 2 * Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)) / innerHeight;
      sprite.visible = visible && lamps > 0.01 && lights.length > 0;
      if (sprite.visible && settlements.version !== seen) { seen = settlements.version; place(); }
    },
  };
}
