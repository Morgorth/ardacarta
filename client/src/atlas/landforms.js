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
export function imladMorgul({ x: cx, z: cz, bearing, sample }) {
  const b = (bearing * Math.PI) / 180;
  const fx = Math.sin(b), fz = -Math.cos(b), rx = Math.cos(b), rz = Math.sin(b);
  const SEAT = 4.4;                                 // km: the seat's flat top (the city's walls ~4 km across)
  const DROP = 260;                                 // m: the seat stands this high over the vale floor before it
  const L = 24;                                     // km: the vale, from the city to its mouth
  const FLAT = SEAT + 7;                            // km: the floor lies level this far (the bridge comes down on it)
  const hC = sample(cx, cz);
  const hFoot = hC - DROP;
  const hMouth = Math.min(sample(cx + fx * L, cz + fz * L) + 40, hFoot - 300);
  const R = 30;
  return {
    box: [cx - R, cz - R, cx + R, cz + R],
    fn(x, z, h) {
      const dx = x - cx, dz = z - cz, v = dx * fx + dz * fz, u = dx * rx + dz * rz;
      if (Math.abs(u) > 17 || v > L + 7 || v < -8) return h;
      let out = h;
      // the vale: a flat floor before the seat (where the bridge and the stream are), then down to its mouth
      const c = 0.7 * Math.sin(v * 0.24) * S(FLAT - 1, FLAT + 3, v);
      const halfW = 2.3 + 1.5 * S(SEAT + 2, L, v);
      const floor = hFoot + (hMouth - hFoot) * S(FLAT, L, v) + 14 * fbm(x * 0.6, z * 0.6, 61) * S(FLAT, FLAT + 3, v);
      const e = Math.abs(u - c) - halfW;
      // its arms: dark hills rising from the floor, highest about the city, lower toward the mouth
      const ridge = 1 - Math.abs(fbm(x * 0.17, z * 0.17, 71));
      const top = hC + 450 - (hC + 450 - (hMouth + 450)) * S(2, L + 3, v) + 260 * ridge * ridge - 100;
      const k = fbm(x * 0.3, z * 0.3, 81) * 0.5 + 0.5;
      const cliff = 0.5 * S(0, 0.8 + 0.4 * k, e) + 0.5 * S(0.5, 3.2 + k, e);
      const wall = floor + (top - floor) * cliff * (1 - 0.45 * S(3, 11, e));
      const reach = S(-3, 0.5, v) * (1 - S(L, L + 6, v)) * (1 - S(9, 15, Math.abs(u)));
      if (e > 0 && wall > out) out += (wall - out) * reach * S(0, 0.4, e);
      out += (floor - out) * reach * (1 - S(-0.4, 0.3, e));
      // the seat at the vale's head: flat-topped, its faces sheer; behind it the mountain rises as it is
      const dS = Math.hypot(u, v) + 0.35 * fbm(u * 0.8, v * 0.8, 91);
      const seat = 1 - S(SEAT - 0.1, SEAT + 0.8, dS);
      out += (hC - out) * seat;
      return out;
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
  const L = RING + 22;                              // km: from the ring's centre to the vale's mouth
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
