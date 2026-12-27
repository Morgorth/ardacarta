// Landforms a miniature needs that the map's terrain lacks, shaped from the text when the atlas
// loads (heights in metres, before the pads under the pieces are levelled). Each is local: a
// box it may touch and a function from (x, z, height) to the new height.

const S = (e0, e1, x) => { const t = Math.min(Math.max((x - e0) / (e1 - e0), 0), 1); return t * t * (3 - 2 * t); };
function hash(i, j, seed) {
  let h = (i * 374761393 + j * 668265263 + seed * 1442695041) | 0;
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  return (((h ^ (h >>> 16)) >>> 0) / 4294967296) * 2 - 1;
}
/** Smooth value noise in [-1, 1]. */
function vnoise(x, z, seed) {
  const i = Math.floor(x), j = Math.floor(z), fx = x - i, fz = z - j;
  const sx = fx * fx * (3 - 2 * fx), sz = fz * fz * (3 - 2 * fz);
  const a = hash(i, j, seed), b = hash(i + 1, j, seed), c = hash(i, j + 1, seed), d = hash(i + 1, j + 1, seed);
  return (a + (b - a) * sx) + ((c + (d - c) * sx) - (a + (b - a) * sx)) * sz;
}
function fbm(x, z, seed, oct = 3) {
  let s = 0, a = 0.5, f = 1;
  for (let k = 0; k < oct; k++) { s += a * vnoise(x * f, z * f, seed + k * 17); a *= 0.5; f *= 2.03; }
  return s / (1 - Math.pow(0.5, oct));
}

/**
 * Cirith Gorgor, the Haunted Pass (TT IV-3): where the Ephel Dúath and the Ered Lithui come together,
 * high cliffs on either side and, across the mouth from cliff to cliff, the Black Gate's rampart; behind
 * it the pass runs back as a deep dale into Udûn (RotK VI-2). The map's two ranges end with an open
 * saddle between them: here their converging arms close it, funnelling in to the gate, and only the
 * dale is left through them. (x, z): the gate; bearing: the way it faces (its front, out of Mordor).
 */
export function cirithGorgor({ x: gx, z: gz, bearing, sample }) {
  const b = (bearing * Math.PI) / 180;
  const fx = Math.sin(b), fz = -Math.cos(b);        // in front of the gate (out of the pass)
  const rx = Math.cos(b), rz = Math.sin(b);         // across it
  const L = 24;                                     // km: the dale, from the gate back into Udûn
  const hG = sample(gx, gz);
  const hEnd = Math.min(sample(gx - fx * L, gz - fz * L), hG - 200);
  const MOUTH = 3.0;                                // km: half the mouth's width, the rampart's span
  const R = 36;
  return {
    box: [gx - R, gz - R, gx + R, gz + R],
    fn(x, z, h) {
      const dx = x - gx, dz = z - gz, v = dx * fx + dz * fz, u = dx * rx + dz * rz;
      if (Math.abs(u) > 25 || v > 16 || v < -L - 8) return h;
      const back = Math.max(-v, 0);
      // the dale: straight through the mouth, then winding a little, opening out into Udûn
      const c = 0.9 * Math.sin(back * 0.21 + 0.6) * S(1, 6, back);
      const halfW = MOUTH + 1.8 * S(3, 14, back) + 6 * S(L - 7, L + 2, back);
      const floor = hG + (hEnd - hG) * S(1, L, back) + 18 * fbm(x * 0.6, z * 0.6, 11);
      const e = Math.abs(u - c) - halfW;
      // the walls: the ranges' arms, crests and spurs, with sheer cliffs down to the dale
      const ridge = 1 - Math.abs(fbm(x * 0.15, z * 0.15, 21));
      const top = 1850 + 750 * ridge * ridge + 160 * fbm(x * 0.45, z * 0.45, 31);
      // (a sheer lower cliff, then steep broken slopes up to the crests)
      const k = fbm(x * 0.3, z * 0.3, 41) * 0.5 + 0.5;
      const cliff = 0.55 * S(0, 0.9 + 0.4 * k, e) + 0.45 * S(0.6, 3.2 + k, e);
      const wall = floor + (top - floor) * cliff * (1 - 0.4 * S(5, 14, e));
      // their front: a ragged funnel narrowing in to the gate, the arms reaching out on either hand
      const vF = 0.4 + 0.32 * Math.max(0, Math.abs(u) - MOUTH - 1.2) + 1.3 * fbm(u * 0.3, v * 0.25, 51) * S(MOUTH + 1, MOUTH + 4, Math.abs(u));
      const front = 1 - S(vF, vF + 2.4, v);
      const reach = (1 - S(16, 24, Math.abs(u))) * (1 - S(L - 3, L + 7, back));
      let out = h;
      const raise = reach * front * S(-0.4, 0.4, e);
      if (wall > out) out += (wall - out) * raise;                                  // never lower a range
      // the dale floor, cut down through the saddle; level at the gate's threshold
      const inDale = reach * (1 - S(-0.6, 0.3, e)) * (1 - S(-0.3, 0.6, v));
      out += (floor - out) * inDale;
      // before the gate: its apron, level with the threshold, falling away to the Dagorlad beyond
      const apron = (1 - S(MOUTH + 1.5, MOUTH + 5.5, Math.abs(u))) * (1 - S(5, 10, v)) * S(-0.6, 0.2, v) * (1 - raise * cliff);
      out += (hG - out) * apron;
      return out;
    },
  };
}

/**
 * Imlad Morgul (TT IV-8): Minas Morgul at the head of a deep vale running back into the Ephel Dúath, high
 * on a rocky seat in the dark folds of the mountains, the dark arms of the hills about it; the vale's floor
 * runs down west to the road from the Cross-roads. The map's mountains have only an even flank here: the
 * vale is cut into it, its arms raised, and the seat set at its head. (x, z): the city; bearing: down the vale.
 */
export function imladMorgul({ x: cx, z: cz, bearing, sample, pass = null }) {
  const b = (bearing * Math.PI) / 180;
  const fx = Math.sin(b), fz = -Math.cos(b), rx = Math.cos(b), rz = Math.sin(b);
  const SEAT = 4.4;                                 // km: the seat's flat top (the city's walls ~4 km across)
  const DROP = 260;                                 // m: the seat stands this high over the vale floor before it
  const L = 24;                                     // km: the vale, from the city to its mouth
  const FLAT = SEAT + 7;                            // km: the floor lies level this far (the bridge comes down on it)
  // The city stands at the vale's head, deep in the folds of the mountains, not high on their flank: its seat is
  // cut down into the range (the data's point lies 1,600 m up the Ephel Dúath's western face).
  const hC = Math.min(sample(cx, cz), 1050);
  const hFoot = hC - DROP;
  const hMouth = Math.min(sample(cx + fx * L, cz + fz * L) + 40, hFoot - 300);
  // Behind the city the vale climbs on, narrowing, to the Morgul Pass and over the crest into Mordor.
  const vP = pass ? (pass[0] - cx) * fx + (pass[1] - cz) * fz : -14.5;   // (negative: behind the city)
  const hPass = 2050;
  const R = 30;
  return {
    box: [cx - R, cz - R, cx + R, cz + R],
    fn(x, z, h) {
      const dx = x - cx, dz = z - cz, v = dx * fx + dz * fz, u = dx * rx + dz * rz;
      if (Math.abs(u) > 17 || v > L + 7 || v < vP - 12) return h;
      let out = h;
      // the vale: a flat floor before the seat (where the bridge and the stream are), then down to its mouth
      const c = 0.7 * Math.sin(v * 0.24) * S(FLAT - 1, FLAT + 3, v);
      const halfW = 2.3 + 1.5 * S(SEAT + 2, L, v);
      const floor = hFoot + (hMouth - hFoot) * S(FLAT, L, v) + 14 * fbm(x * 0.6, z * 0.6, 61) * S(FLAT, FLAT + 3, v);
      const e = Math.abs(u - c) - halfW;
      // its arms: dark hills on either hand, where the mountains' own flank is lower than they
      const ridge = 1 - Math.abs(fbm(x * 0.17, z * 0.17, 71));
      const top = hC + 600 - (hC + 600 - (hMouth + 450)) * S(2, L + 3, v) + 260 * ridge * ridge - 100;
      const k = fbm(x * 0.3, z * 0.3, 81) * 0.5 + 0.5;
      const cliff = 0.5 * S(0, 0.8 + 0.4 * k, e) + 0.5 * S(0.5, 3.2 + k, e);
      const wall = floor + (top - floor) * cliff * (1 - 0.45 * S(3, 11, e));
      const reach = S(-3, 0.5, v) * (1 - S(L, L + 6, v)) * (1 - S(9, 15, Math.abs(u)));
      if (e > 0 && wall > out) out += (wall - out) * reach * S(0, 0.4, e);
      out += (floor - out) * reach * (1 - S(-0.4, 0.3, e));
      // behind the seat: the upper vale and the road's climb to the pass, a notch through the crest, and the way
      // down the far side; cut only (the mountains stand as they are about it)
      if (v < 0) {
        const t = S(-SEAT - 0.5, vP, v);                                     // 0 behind the seat, 1 at the pass
        const beyond = S(vP, vP - 8, v);                                     // down the far side into Mordor
        const gate = hC + (hPass - hC) * t - (hPass - 1300) * beyond;
        const half = 1.1 + 0.6 * (1 - t) + 1.2 * beyond;
        const ee = Math.abs(u - 0.6 * Math.sin(v * 0.3)) - half;
        const notch = gate + (h - gate) * S(0, 2.2, ee);                   // its own steep sides, up to the mountain
        const w = S(-SEAT, -SEAT - 1.5, v) * (1 - S(vP - 7, vP - 11, v));
        if (notch < out) out += (notch - out) * w;
      }
      // the seat at the vale's head: flat-topped, its faces sheer; behind it the upper vale climbs on
      const dS = Math.hypot(u, v) + 0.35 * fbm(u * 0.8, v * 0.8, 91);
      const seat = 1 - S(SEAT - 0.1, SEAT + 0.8, dS);
      out += (hC - out) * seat;
      return out;
    },
  };
}

/**
 * Cirith Ungol, the Spider's Cleft (TT IV-9, IV-10): at the top of the Stairs and the tunnel, a narrow cleft
 * through the crest of the Ephel Dúath, the tower on the far side below it. A notch is cut in the crest along
 * the way through (bearing: across the range, west to east). (x, z): the cleft.
 */
export function spiderCleft({ x: cx, z: cz, bearing, sample }) {
  const b = (bearing * Math.PI) / 180, fx = Math.sin(b), fz = -Math.cos(b), rx = Math.cos(b), rz = Math.sin(b);
  const hCleft = sample(cx, cz) - 320;
  return {
    box: [cx - 8, cz - 8, cx + 8, cz + 8],
    fn(x, z, h) {
      const dx = x - cx, dz = z - cz, v = dx * fx + dz * fz, u = dx * rx + dz * rz;
      const floor = hCleft - 120 * S(0, 4, Math.abs(v));                   // (falling a little either way)
      const w = (1 - S(0.35, 1.2, Math.abs(u))) * (1 - S(3, 5, Math.abs(v)));
      return floor < h ? h + (floor - h) * w : h;
    },
  };
}

/**
 * Caradhras the Redhorn (FR II-3), the greatest of the three mountains over Moria: its bare sides dull red as
 * if stained with blood, its head white with snow. It is raised as a horn above its neighbours, three great
 * arêtes running down from the summit (its red rock and its snow are the ground's: ground-material.js).
 */
export function redhorn({ x: cx, z: cz, sample }) {
  const HORN = 950, R = 9;
  return {
    box: [cx - R - 2, cz - R - 2, cx + R + 2, cz + R + 2],
    fn(x, z, h) {
      const dx = x - cx, dz = z - cz, d = Math.hypot(dx, dz);
      if (d > R * 1.3) return h;
      const a = Math.atan2(dz, dx);
      const aretes = Math.pow(0.5 + 0.5 * Math.cos(3 * (a - 0.5)), 2);
      const rr = d / (R * (0.62 + 0.45 * aretes + 0.08 * fbm(Math.cos(a) * 3, Math.sin(a) * 3, 251)));
      const prof = Math.pow(Math.max(0, 1 - rr), 1.45);
      const crag = 90 * Math.pow(1 - Math.abs(fbm(x * 0.7, z * 0.7, 261)), 2) * S(0.15, 0.4, prof) * (1 - S(0.8, 1, prof));
      return h + HORN * prof + crag;
    },
  };
}

/**
 * A hill raised out of the land about it: spurs, gullies and broken crags, its summit levelled for what
 * stands on it. `shoulder` [bearing, k]: it runs out that way, k times as far, into the hills it belongs to.
 */
function raisedHill({ x: cx, z: cz, sample, height, radius: R, flat, seed = 0, shoulder = null }) {
  const h0 = sample(cx, cz);
  const sb = shoulder ? (shoulder[0] * Math.PI) / 180 : 0, sx = Math.sin(sb), sz = -Math.cos(sb);
  const reach = shoulder ? shoulder[1] : 1;
  return {
    box: [cx - R * reach - 4, cz - R * reach - 4, cx + R * reach + 4, cz + R * reach + 4],
    fn(x, z, h) {
      const dx = x - cx, dz = z - cz, d = Math.hypot(dx, dz);
      if (d > R * 1.5 * reach) return h;
      const a = Math.atan2(dz, dx);
      // toward the shoulder the hill reaches further, and falls more gently
      const toward = shoulder ? Math.max(0, (dx * sx + dz * sz) / (d || 1)) ** 2 : 0;
      const lobes = (1 + 0.17 * Math.sin(5 * a + 1.3 + seed) + 0.08 * Math.sin(11 * a + 0.4 + seed)
        + 0.12 * fbm(Math.cos(a) * 2, Math.sin(a) * 2, 101 + seed)) * (1 + (reach - 1) * toward);
      const rr = d / (R * lobes);
      const prof = Math.pow(1 - S(0.22, 1.0, rr), 1.3 - 0.5 * toward);
      // gullies down its flanks and broken crags on the upper slopes
      const gully = 1 - 0.22 * Math.pow(Math.abs(Math.sin(a * 9 + seed + 2 * fbm(dx * 0.2, dz * 0.2, 111 + seed))), 3) * S(0.3, 0.6, rr);
      const crag = 0.13 * height * Math.pow(1 - Math.abs(fbm(x * 0.55, z * 0.55, 121 + seed)), 2) * S(0.28, 0.42, rr) * (1 - S(0.62, 0.9, rr));
      let out = h + (height * prof * gully + crag) * (1 - S(1.0, 1.45, rr));
      const top = 1 - S(flat - 0.2, flat + 0.6, d + 0.3 * fbm(dx * 0.7, dz * 0.7, 131 + seed));
      out += (h0 + height - out) * top;
      return out;
    },
  };
}

/**
 * Amon Lanc, the Naked Hill (UT; The Hobbit ch. 7, "the Necromancer's tower"): the highest hill of
 * southern Mirkwood, its top bare of trees, Dol Guldur upon it. (x, z): the summit.
 */
export function amonLanc({ x, z, sample }) {
  return raisedHill({ x, z, sample, height: 520, radius: 10, flat: 3.0 });
}

/**
 * The hill of Fornost Erain at the southern end of the North Downs (LotR Prologue; App. A I): a broad, uneven
 * down with a wide crown for the ruined city's ring. Raised in the terrain itself, so it meets the map's downs
 * along a soft foot instead of ending in the piece's own faceted grass. (x, z): the crown; it carries the
 * piece's hill at the piece's 0.018 km/m: 70 m of down over a 430 m radius, i.e. 1.26 km at the map's 9x relief.
 */
export function fornostDown({ x, z, sample }) {
  return raisedHill({ x, z, sample, height: 140, radius: 7.7, flat: 2.9, seed: 3, shoulder: [350, 1.5] });
}

/**
 * Henneth Annûn (TT IV-5): Ithilien falls west from the Ephel Dúath in hills and ravines; the Window of the
 * Sunset is a cave behind a fall, looking west, cut in a rocky hill-side above a stream's basin. The map's
 * Ithilien is a flat plain here, so a hill is raised behind the piece, its shoulder running east toward the
 * mountains; the pad levels the ground in front of it. (x, z): the piece; it faces west.
 */
export function hennethHill({ x, z, sample }) {
  return raisedHill({ x: x + 4.2, z, sample, height: 330, radius: 8.5, flat: 1.4, seed: 11, shoulder: [90, 2.4] });
}

/**
 * The halls of Dáin in the Iron Hills (Hobbit ch. 17; App. A III): the dwarves' gate opens south from a hill-face.
 * The map's hills are low and rounded here, so a steep hill is raised just behind (north of) the gate, its shoulder
 * running back north into the range; the pad levels the gate's terrace in front. (x, z): the gate.
 */
export function ironHall({ x, z, sample }) {
  return raisedHill({ x, z: z - 5.2, sample, height: 520, radius: 8.0, flat: 1.0, seed: 19, shoulder: [0, 2.0] });
}

/**
 * Weathertop, Amon Sûl (FR I-11): the southernmost of the Weather Hills and the highest, standing a little
 * apart, its top flattened, the ring of the old watch-tower's ruin upon it; its shoulder runs north into
 * the rest of the hills. (x, z): the summit.
 */
export function amonSul({ x, z, sample }) {
  return raisedHill({ x, z, sample, height: 430, radius: 6.2, flat: 1.15, seed: 7, shoulder: [0, 1.7] });
}

/**
 * Nan Curunír, the Wizard's Vale (TT III-8): at its head, under the last peak of the Misty Mountains, the
 * ring of Isengard stands out from the shelter of the mountain-side, which rises straight behind it; the
 * vale opens southward between the mountains' arms toward the Isen. The ring's plain is levelled; behind
 * it the mountain is cut back to a face; the vale's floor falls away south between raised arms.
 * (x, z): the ring's centre; bearing: down the vale (the ring's gate faces it); ring: its outer radius, km.
 */
export function nanCurunir({ x: cx, z: cz, bearing, ring: RING, sample }) {
  const b = (bearing * Math.PI) / 180;
  const fx = Math.sin(b), fz = -Math.cos(b), rx = Math.cos(b), rz = Math.sin(b);
  const hC = sample(cx, cz);
  const L = RING + 18;                              // km: from the ring's centre to the vale's mouth
  const hEnd = Math.min(sample(cx + fx * L, cz + fz * L) + 60, hC - 500);
  const R = L + 10;
  return {
    box: [cx - R, cz - R, cx + R, cz + R],
    fn(x, z, h) {
      const dx = x - cx, dz = z - cz, v = dx * fx + dz * fz, u = dx * rx + dz * rz, d = Math.hypot(dx, dz);
      if (d > R) return h;
      let out = h;
      // the vale before the ring: a broad floor falling south, arms of the mountains either side
      const halfW = RING * 0.95 + 2.5 * S(RING, L, v) + 3.2 * fbm(v * 0.12, Math.sign(u) * 3, 181) * S(RING * 0.6, RING * 1.2, v);
      const floor = hC + (hEnd - hC) * S(RING * 0.7, L, v) + 25 * fbm(x * 0.3, z * 0.3, 141);
      const e = Math.abs(u) - halfW;
      const ridge = 1 - Math.abs(fbm(x * 0.13, z * 0.13, 151));
      const top = hC + 380 - 420 * S(RING * 0.8, L + 4, v) + 320 * ridge * ridge + 160 * fbm(v * 0.2, Math.sign(u) * 5, 201);
      const k = fbm(x * 0.25, z * 0.25, 161) * 0.5 + 0.5;
      // (mountain flanks, steep but not sheer: spurs and gullies down to the floor)
      const spur = 1 + 0.25 * Math.sin(v * 0.55 + 4 * fbm(x * 0.2, z * 0.2, 191));
      const wall = floor + (top - floor) * (0.15 * S(0, 1.5 + k, e) + 0.85 * S(0.5, (8 + 3 * k) * spur, e)) * (1 - 0.35 * S(9, 17, e));
      const reach = S(-RING * 0.3, RING * 0.2, v) * (1 - S(L - 8, L + 4, v)) * (1 - S(12, 20, e));
      if (e > 0 && wall > out) out += (wall - out) * reach * S(0, 0.5, e);
      out += (floor - out) * reach * (1 - S(-1, 0.5, e));
      // the ring's plain, levelled; behind it the mountain-side, cut back to a face rising from the ring
      const plain = 1 - S(RING - 0.4, RING + 2.6 + 2.4 * (fbm(dx * 0.18, dz * 0.18, 171) * 0.5 + 0.5), d);
      out += (hC - out) * plain;
      return out;
    },
  };
}

/**
 * Imladris (FR II-1; The Hobbit ch. 3): the hidden valley. The road climbs from the Ford onto high moors, and
 * the land falls away suddenly at the edge of a deep, narrow valley; the Bruinen runs in its bottom, Elrond's
 * house on terraces on its southern side. The map has a low plain here: the moors are raised about the house
 * and the Bruinen's valley cut down through them along the map's own river, its walls matching the piece's
 * (the steep northern wall close to the river, the house's terraces on the south side, a wall behind them).
 * (x, z): the house; river: the Bruinen's points [[x, z], ...] (flowing downstream).
 */
export function imladris({ x: cx, z: cz, bearing, sample, river }) {
  const pts = river.filter(([x, z]) => Math.hypot(x - cx, z - cz) < 45);
  const segs = [];
  let acc = 0;
  for (let i = 0; i + 1 < pts.length; i++) {
    const [ax, az] = pts[i], [bx, bz] = pts[i + 1], L = Math.hypot(bx - ax, bz - az) || 1e-6;
    segs.push({ ax, az, dx: (bx - ax) / L, dz: (bz - az) / L, L, s0: acc, h: sample(ax, az) });
    acc += L;
  }
  /** The nearest point of the river: distance, side (+1 north of its westward flow), distance along it. */
  function nearest(x, z) {
    let best = null;
    for (const g of segs) {
      const t = Math.min(Math.max((x - g.ax) * g.dx + (z - g.az) * g.dz, 0), g.L);
      const px = g.ax + g.dx * t, pz = g.az + g.dz * t, e = Math.hypot(x - px, z - pz);
      if (!best || e < best.e) best = { e, side: Math.sign(g.dx * (z - pz) - g.dz * (x - px)) || 1, s: g.s0 + t, h: g.h };
    }
    return best;
  }
  const home = nearest(cx, cz);
  const R = 26;
  // Alongside the house the walls follow the piece's own stream (model x = -40 + 10 sin(z / 90), metres
  // at 0.018 km each, +Z down the valley, +X to the south), set 0.12 km behind the piece's rock faces.
  const b = (bearing * Math.PI) / 180, Fx = Math.sin(b), Fz = -Math.cos(b), Xx = -Math.cos(b), Xz = -Math.sin(b);
  return {
    box: [cx - R, cz - R, cx + R, cz + R],
    fn(x, z, h) {
      const d = Math.hypot(x - cx, z - cz);
      if (d > R || !segs.length) return h;
      const n = nearest(x, z);
      const near = 1 - S(5.5, 8.5, Math.abs(n.s - home.s));                 // alongside the house
      const north = n.side > 0;
      // where each wall rises (km from the river) and how high (m): the piece's own walls near the house
      const e0 = near * (north ? 1.45 : 4.1) + (1 - near) * 1.2;
      const e1 = near * (north ? 2.45 : 5.1) + (1 - near) * (2.6 + 0.5 * fbm(x * 0.2, z * 0.2, 211));
      const top = near * (north ? 280 : 220) + (1 - near) * (300 + 60 * fbm(x * 0.15, z * 0.15, 221));
      const moor = 1 - S(13, 24, d);                                        // the high moors about the valley
      let wall = n.h + top * S(e0, e1, n.e + 0.25 * fbm(x * 0.5, z * 0.5, 231)) + 25 * fbm(x * 0.25, z * 0.25, 241) * S(e1, e1 + 3, n.e);
      const dx = x - cx, dz = z - cz, xm = (dx * Xx + dz * Xz) / 0.018, zm = (dx * Fx + dz * Fz) / 0.018;
      const eM = (xm - (-40 + 10 * Math.sin(zm / 90))) * 0.018;            // km from the piece's stream, + south
      const atHouse = (1 - S(4.6, 6.4, Math.abs(zm) * 0.018)) * (1 - S(6.5, 8.5, Math.abs(eM)));
      const own = home.h + (eM < 0 ? 300 * S(1.52, 2.42, -eM) : 236 * S(4.17, 5.02, eM));
      wall += (own - wall) * atHouse;
      return wall > h ? h + (wall - h) * moor : h;
    },
  };
}

/**
 * A beacon-hill of Gondor (RotK V-1): a rounded hill-top standing up from the White Mountains' northern foot,
 * its crown levelled for the beacon. (x, z): the crown.
 */
export function beaconHill({ x, z, sample, seed = 0 }) {
  return raisedHill({ x, z, sample, height: 330, radius: 3.6, flat: 0.55, seed: 13 + seed });
}

/** The nearest point of a river polyline [[x, z], ...]: distance e (km), side, distance along s (km), from `home`. */
function riverFrame(points, cx, cz, reach = 45) {
  const pts = points.filter(([x, z]) => Math.hypot(x - cx, z - cz) < reach);
  const segs = [];
  let acc = 0;
  for (let i = 0; i + 1 < pts.length; i++) {
    const [ax, az] = pts[i], [bx, bz] = pts[i + 1], L = Math.hypot(bx - ax, bz - az) || 1e-6;
    segs.push({ ax, az, dx: (bx - ax) / L, dz: (bz - az) / L, L, s0: acc });
    acc += L;
  }
  const near = (x, z) => {
    let best = null;
    for (const g of segs) {
      const t = Math.min(Math.max((x - g.ax) * g.dx + (z - g.az) * g.dz, 0), g.L);
      const px = g.ax + g.dx * t, pz = g.az + g.dz * t, e = Math.hypot(x - px, z - pz);
      if (!best || e < best.e) best = { e, side: Math.sign(g.dx * (z - pz) - g.dz * (x - px)) || 1, s: g.s0 + t };
    }
    return best;
  };
  const home = segs.length ? near(cx, cz) : { s: 0 };
  return { ok: segs.length > 0, near: (x, z) => { const n = near(x, z); n.s -= home.s; return n; } };
}

/**
 * The Gates of Argonath and the chasm beyond them (FR II-9): the Pillars of the Kings stand on great pedestals
 * founded in the deep waters at the river's gate; past them the Anduin runs swiftly between sheer walls in a
 * dark chasm, and so out into the long lake Nen Hithoel. Above the gate it comes down a narrowing ravine. Cut
 * along the map's own river: a broad pool at the gate, cliffs closing in below it. (x, z): the gate.
 */
export function argonathGates({ x: cx, z: cz, sample, river, lakeAt = 4.4, wetAt = () => false }) {
  const rf = riverFrame(river, cx, cz);
  const hW = sample(cx, cz);                         // the river's level at the gate
  const R = 12;
  return {
    box: [cx - R, cz - R, cx + R, cz + R],
    fn(x, z, h) {
      if (!rf.ok || Math.hypot(x - cx, z - cz) > R || wetAt(x, z)) return h;     // (never into the lake)
      const n = rf.near(x, z);
      if (n.s < -2.5 || n.s > lakeAt + 1.5) return h;
      let out = h;
      // the pool at the gate, wide about the pedestals, at the river's own level
      const pool = (1 - S(1.7, 2.2, n.e)) * (1 - S(1.3, 2.3, Math.abs(n.s)));
      out += (Math.min(hW, h) - out) * pool;
      // sheer walls: short ones framing the gate (the statues stand clear of them, seen from upstream), then the
      // chasm closing in below, its walls lower than the kings' heads, ending before the lake opens
      const e0 = n.s < 0.6 ? 2.15 : 2.15 - 1.1 * S(0.6, 2.0, n.s);
      const e1 = e0 + 0.45 + 0.2 * (fbm(x * 0.4, z * 0.4, 271) * 0.5 + 0.5);
      const along = S(-1.6, -0.4, n.s) * (1 - S(lakeAt - 1.0, lakeAt + 0.6, n.s));
      const wall = hW + (170 + 60 * fbm(x * 0.3, z * 0.3, 281)) * S(e0, e1, n.e) * (1 - 0.4 * S(e1 + 0.8, e1 + 4, n.e));
      if (wall > out) out += (wall - out) * along * S(e0 - 0.05, e0 + 0.1, n.e);
      return out;
    },
  };
}

/**
 * The Barrow-downs (FR I-7, I-8): green, treeless downs, rounded hill beyond hill, their tops crowned with
 * barrows; in the midst a broad crown where the great barrow stands. Raised inside the data's outline of the
 * downs (`ring`, [[x, z], ...]), fading out over its last few kilometres. (x, z): the crown.
 */
export function barrowDowns({ x: cx, z: cz, ring, sample }) {
  const xs = ring.map((p) => p[0]), zs = ring.map((p) => p[1]);
  const inside = (x, z) => {
    let c = false;
    for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
      const [xi, zi] = ring[i], [xj, zj] = ring[j];
      if ((zi > z) !== (zj > z) && x < ((xj - xi) * (z - zi)) / (zj - zi) + xi) c = !c;
    }
    return c;
  };
  const edge = (x, z) => {                          // distance to the outline, km
    let m = 1e9;
    for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
      const [ax, az] = ring[j], [bx, bz] = ring[i], dx = bx - ax, dz = bz - az, L2 = dx * dx + dz * dz || 1e-9;
      const t = Math.min(Math.max(((x - ax) * dx + (z - az) * dz) / L2, 0), 1);
      m = Math.min(m, Math.hypot(x - ax - t * dx, z - az - t * dz));
    }
    return m;
  };
  const h0 = sample(cx, cz);
  return {
    box: [Math.min(...xs) - 1, Math.min(...zs) - 1, Math.max(...xs) + 1, Math.max(...zs) + 1],
    fn(x, z, h) {
      if (!inside(x, z)) return h;
      const k = S(0, 5, edge(x, z));
      // rounded downs: smooth swells, their tops broad and green
      const n = fbm(x * 0.16, z * 0.16, 291) * 0.5 + 0.5;
      const downs = 170 * Math.pow(S(0.25, 0.85, n), 1.4) + 40 * (fbm(x * 0.45, z * 0.45, 301) * 0.5 + 0.5);
      let out = h + downs * k;
      // the crown of the great barrow: a broad round hill-top, level for its barrows and stones
      const d = Math.hypot(x - cx, z - cz);
      const crownH = h0 + 230;
      const crown = (1 - S(4.7, 8.5, d)) * k;
      out = Math.max(out, out + (crownH - out) * crown);
      return out;
    },
  };
}

/**
 * The plain of Gorgoroth under Mount Doom: the map's terrain raises a mound of its own where the piece stands, and
 * the piece (base and cone, at the text's height, RotK VI-3) would stand on top of it. The mound is levelled to the
 * plain about it under the piece's footprint. (x, z): the mountain; r: its base radius, km.
 */
export function doomPlain({ x: cx, z: cz, r, sample }) {
  let plain = 0;
  for (let k = 0; k < 12; k++) { const t = (k * Math.PI) / 6; plain += sample(cx + 2.4 * r * Math.cos(t), cz + 2.4 * r * Math.sin(t)); }
  plain /= 12;
  const R = 2.6 * r;
  return {
    box: [cx - R, cz - R, cx + R, cz + R],
    fn(x, z, h) {
      const d = Math.hypot(x - cx, z - cz);
      if (d > R || h <= plain) return h;
      return h + (plain - h) * (1 - S(1.1 * r, 2.2 * r, d));
    },
  };
}

/**
 * The plain a landform piece stands on, levelled both ways (Thangorodrim on Ard-galen, Silm ch. 13): flat out to
 * rFull km, easing back into the land by rOut. Its level is the low fifth of the land round it, so the piece's rim
 * never stands proud where the land falls away (south, onto Ard-galen) nor drowns where it rises (the Iron
 * Mountains' foothills, north).
 */
export function slagPlain({ x: cx, z: cz, rFull, rOut, sample }) {
  const ring = [];
  for (let k = 0; k < 24; k++) { const t = (k * Math.PI) / 12; ring.push(sample(cx + rOut * Math.cos(t), cz + rOut * Math.sin(t))); }
  ring.sort((a, b) => a - b);
  const plain = ring[4];
  return {
    box: [cx - rOut, cz - rOut, cx + rOut, cz + rOut],
    fn(x, z, h) {
      const d = Math.hypot(x - cx, z - cz);
      if (d > rOut) return h;
      return h + (plain - h) * (1 - S(rFull, rOut, d + 2.5 * fbm(x * 0.15, z * 0.15, 517)));
    },
  };
}

/**
 * A river widened about an isle in its stream (Cair Andros, RotK V-1; 'Cirion and Eorl'): a broad channel at the
 * river's level, a little longer and wider than the isle, so the water runs round it. (x, z): the isle; bearing:
 * downstream along the isle; len, wide: its half-length and half-width, km.
 */
export function isleChannel({ x: cx, z: cz, bearing, len, wide, sample }) {
  const b = (bearing * Math.PI) / 180, fx = Math.sin(b), fz = -Math.cos(b), rx = Math.cos(b), rz = Math.sin(b);
  const hW = sample(cx, cz) - 6;
  const R = len + 6;
  return {
    box: [cx - R, cz - R, cx + R, cz + R],
    fn(x, z, h) {
      const dx = x - cx, dz = z - cz, v = dx * fx + dz * fz, u = dx * rx + dz * rz;
      const e = Math.hypot(v / (len + 1.8), u / (wide + 1.6));
      if (e > 1.6 || h <= hW) return h;
      return h + (hW - h) * (1 - S(1.0, 1.45, e + 0.08 * fbm(x * 0.4, z * 0.4, 311)));
    },
  };
}

/**
 * The Mountain's southern arms (The Hobbit ch. 11, 13, 14; Thror's map): the Front Gate opens at the head of a valley
 * between two great spurs running south from Erebor, the River Running coming out of the Gate between them; the
 * western arm ends at Ravenhill, the old watch-post looking over Dale. The map's Mountain is a lone cone, so the gate's
 * cliff piece stood out of its slope as a block, its sides bare. The arms are raised here (never lowering the land),
 * their crests falling from the Mountain's shoulder toward the vale. (x, z): the gate; it faces south (+z).
 * Offsets in km from the gate; heights in metres above the gate's ground.
 */
export function ereborArms({ x: gx, z: gz, sample }) {
  const h0 = sample(gx, gz);
  const ARMS = [
    { a: [-4.9, -5.0], b: [-6.6, 17.5], top: 560, end: 200, w: 2.7, seed: 41 },   // west, to Ravenhill
    { a: [4.9, -5.0], b: [8.4, 10.5], top: 540, end: 150, w: 2.5, seed: 47 },      // east, ending above Dale
  ];
  return {
    box: [gx - 14, gz - 10, gx + 14, gz + 22],
    fn(x, z, h) {
      let out = h;
      for (const A of ARMS) {
        const ax = gx + A.a[0], az = gz + A.a[1], bx = gx + A.b[0], bz = gz + A.b[1];
        const vx = bx - ax, vz = bz - az, L2 = vx * vx + vz * vz;
        const t = ((x - ax) * vx + (z - az) * vz) / L2, tc = Math.min(Math.max(t, 0), 1);
        const d = Math.hypot(x - (ax + vx * tc), z - (az + vz * tc));
        // the crest wanders a little and is broken by crags; the arm ends in a rounded nose
        const w = A.w * (1 + 0.18 * fbm(x * 0.35, z * 0.35, A.seed));
        const along = 1 - S(1.0, 1.0 + 2.6 / Math.sqrt(L2), t);
        const prof = Math.pow(1 - S(0, 1, d / w), 1.6) * along;
        if (prof <= 0) continue;
        const crest = A.top + (A.end - A.top) * Math.pow(tc, 0.9);
        const crag = 0.1 * crest * Math.pow(1 - Math.abs(fbm(x * 0.8, z * 0.8, A.seed + 5)), 3) * S(0.2, 0.6, prof);
        // (where the land lies below the gate's ground, the arm's foot comes down to it)
        out = Math.max(out, h0 + (crest + crag) * prof + Math.min(h - h0, 0) * (1 - prof));
      }
      return out;
    },
  };
}

/**
 * Bree-hill (FR I-9): the village of stone houses on the hill's western side, the hill rising behind it to the east,
 * the dike and hedge about it. The terrain carries the piece's own hill, to the very shape the piece was built on
 * (tools/blender/make_map_free.py bree(): an oval 215 by 185 m, 60 m high, its crown 150 m behind the piece's centre,
 * the dike a groove 6 m deep), so the houses stand on the map's ground and the hill is shaded as the land is, not as a
 * faceted green dome. Laid over the levelled pad. (x, z): the piece; bearing: its front; k: km per model metre.
 */
export function breeHill({ x: cx, z: cz, bearing, k, sample }) {
  const h0 = sample(cx, cz);
  const b = (bearing * Math.PI) / 180, fx = Math.sin(b), fz = -Math.cos(b);       // the piece's +Z, on the map
  const rx = fz, rz = -fx;                                                        // its +X (settlements.js turns it by PI - bearing)
  const sm = (e0, e1, v) => { const t = Math.min(Math.max((v - e0) / (e1 - e0), 0), 1); return t * t * (3 - 2 * t); };
  const EX = 9;                                                                   // (the map's relief: metres of terrain per metre of piece, over k)
  const hillM = (lx, lz) => {                                                     // the piece's hill, model metres
    const d = Math.hypot(lx / 215, (lz + 150) / 185);
    let y = 60 * Math.pow(1 - sm(0.1, 1.05, d), 1.15);
    const r = Math.hypot(lx, lz - 10);
    if (lz > -80) y -= 6 * Math.exp(-(((r - 232) / 6) ** 2));
    return Math.max(y, 0);
  };
  const R = 330 * k;
  return {
    box: [cx - R, cz - R, cx + R, cz + R],
    fn(x, z, h) {
      const dx = x - cx, dz = z - cz;
      const lx = (dx * rx + dz * rz) / k, lz = (dx * fx + dz * fz) / k;
      const yM = hillM(lx, lz);
      if (yM <= 0) return h;
      // model metres -> scene km (k) -> terrain metres before the map's exaggeration (1000 / EX per km)
      return Math.max(h, h0 + yM * k * 1000 / EX);
    },
  };
}

/**
 * A mountain wall behind a gate cut in a cliff: the Doors of Durin stand in the sheer face where the Misty Mountains'
 * western walls come down to the valley of the Sirannon (FR II-4). The map's range rose some 4 km further back, so
 * the gate's rock stood alone in the foothill forest like a spire. The land behind the gate is raised (never lowered)
 * into a steep wall running along the face, folding back into the range at its ends. (x, z): the gate; bearing: the
 * way it faces; half: the wall's half length (km); rise: its height (m) a few km behind the face; depth: how far
 * back it reaches that height (km).
 */
export function cliffBehind({ x: gx, z: gz, bearing, half = 9, rise = 650, depth = 2.6, seed = 61, sample }) {
  const h0 = sample(gx, gz);
  const b = (bearing * Math.PI) / 180, fx = Math.sin(b), fz = -Math.cos(b);
  const R = half + depth + 3;
  return {
    box: [gx - R, gz - R, gx + R, gz + R],
    fn(x, z, h) {
      const dx = x - gx, dz = z - gz;
      const u = -(dx * fx + dz * fz), v = dx * fz - dz * fx;          // behind the face; along it
      if (u < -0.5) return h;
      // the face bows back toward its ends, so the wall folds into the range instead of ending square
      const bow = 1.6 * (v / half) ** 2 + 0.35 * fbm(v * 0.4, 0, seed);
      const uu = u - bow;
      const along = 1 - S(half * 0.65, half, Math.abs(v));
      const prof = S(-0.2, depth, uu) * along;
      if (prof <= 0) return h;
      const crag = 0.12 * rise * Math.pow(1 - Math.abs(fbm(x * 0.7, z * 0.7, seed + 3)), 3) * S(0.15, 0.6, prof);
      return Math.max(h, h0 + (rise + crag) * Math.pow(prof, 0.85));
    },
  };
}

/**
 * Harrowdale below Dunharrow (RotK V-3): the Firienfeld lies on the mountains' lap high above the deep-delved
 * Snowbourn, and the zig-zag road climbs the cliff between. The map's land rose in front of the field and buried the
 * cliff and its road; it is cut away (never raised) to the dale's floor at the cliff's foot, and the dale closes again
 * on either side. (x, z): the field's centre; bearing: the way it looks; brink, foot: where the cliff begins and ends
 * (km before the centre); floor: how far the dale's floor lies under the field (m); far: where the cut ends (km);
 * back, side: how far the field runs behind the centre and to either side (km).
 */
export function harrowdale({ x: gx, z: gz, bearing, brink = 1.8, foot = 3.55, floor = 205, far = 9.5, back = 6.1, side = 5.8, sample }) {
  const h0 = sample(gx, gz);
  const b = (bearing * Math.PI) / 180, fx = Math.sin(b), fz = -Math.cos(b), R = far + 1;
  return {
    box: [gx - R, gz - R, gx + R, gz + R],
    fn(x, z, h) {
      const dx = x - gx, dz = z - gz, u = dx * fx + dz * fz, v = Math.abs(dx * fz - dz * fx);
      if (u > far) return h;
      if (u < brink) {                                              // the field itself, clear of the slopes about it as far as the black wall
        const w = (1 - S(back - 0.25, back, -u)) * (1 - S(side, side + 1.8, v));
        return Math.min(h, h * (1 - w) + (h0 + 4) * w);
      }
      const t = (u - brink) / (foot - brink);
      const to = h0 - floor * Math.min(1, t) - 30 * Math.min(1, 5 * t) + 60 * S(6.0, far, u);
      const w = (1 - S(3.4, 7.2, v + 0.5 * fbm(x * 0.5, z * 0.5, 83))) * (1 - S(6.4, far, u));
      return Math.min(h, h * (1 - w) + to * w);
    },
  };
}

/**
 * A little steep-walled bay cut into a mountain's flank (the Back Door, The Hobbit ch. 11): the land inside it brought
 * down to the floor, never raised, with steep sides; the piece's own rocks stand against them. (x, z): the bay's
 * middle; bearing: the way it opens; back, front, side: how far its floor runs (km); edge: how far its sides take to rise.
 */
export function steepBay({ x: gx, z: gz, bearing, back, front, side, edge = 0.3, sample }) {
  const h0 = sample(gx, gz);
  const b = (bearing * Math.PI) / 180, fx = Math.sin(b), fz = -Math.cos(b), R = Math.max(back, front, side) + 2 * edge;
  return {
    box: [gx - R, gz - R, gx + R, gz + R],
    fn(x, z, h) {
      const dx = x - gx, dz = z - gz, u = dx * fx + dz * fz, v = Math.abs(dx * fz - dz * fx);
      const w = (1 - S(back, back + edge, -u)) * (1 - S(front, front + 2 * edge, u)) * (1 - S(side, side + edge, v));
      return Math.min(h, h * (1 - w) + h0 * w);
    },
  };
}
