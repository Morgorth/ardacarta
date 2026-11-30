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
