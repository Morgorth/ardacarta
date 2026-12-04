// The look all of the map's water shares: the rivers, the lakes, the sea and the miniatures' own water.
// Ripples are a height field differentiated numerically, so the sun glints where they really tilt.
// Everything is in km (scene units); `px` (km per screen pixel at the focus) fades out detail the
// screen cannot show, which would otherwise shimmer.
import { vec2, vec3, float, time, mx_noise_float, normalize, smoothstep, mix, color, uniform, clamp, cameraPosition, positionWorld, floor, fract, hash, cos, exp, length, If, Fn, dFdx, dFdy } from "three/tsl";

export const waterUniforms = { px: uniform(0.02), rain: uniform(0) };   // (rain: weather.js)

/** The ripples' normal from the screen derivatives of their height `h` over the plane coordinates `q` (km):
 * normalize(-k dh/dq.x, 1, -k dh/dq.y). One reading of the height instead of three (the derivative is the slope over
 * the pixel, where the finite difference took it over a fixed step): the water's shaders build in about half the time. */
export function slopeNormal(q, h, k) {
  const ax = dFdx(q), ay = dFdy(q), hx = dFdx(h), hy = dFdy(h);
  const det = ax.x.mul(ay.y).sub(ax.y.mul(ay.x));
  const ok = det.abs().greaterThan(1e-12);
  const gx = ok.select(hx.mul(ay.y).sub(hy.mul(ax.y)).div(det), float(0)), gy = ok.select(hy.mul(ax.x).sub(hx.mul(ay.x)).div(det), float(0));
  return normalize(vec3(gx.mul(k).negate(), 1, gy.mul(k).negate()));
}
/** The sea's and lakes' waves by screen slope (?waves=steps: the three readings, to compare). */
const WATER_SLOPE = typeof location === "undefined" || new URLSearchParams(location.search).get("waves") !== "steps";

/** Detail of `size` km shows only while it spans a few pixels. */
export const shows = (size) => float(1).sub(smoothstep(size / 6, size / 2.5, waterUniforms.px));

/**
 * Water running downstream. `q`: (across, along) in km, along increasing downstream; `speed` in km/s.
 * Returns { h, n } — the ripple height (about -1..1) and the normal in flow space (x across, y up, z along).
 * Three layers: long streaks drawn out along the current, a finer chop riding on them, and slow boils.
 */
export function flowWaves(q, speed, gain = 1, { slope = false } = {}) {
  const t = time.mul(speed);
  const streak = (r) => mx_noise_float(vec2(r.x.mul(3.2), r.y.mul(0.9).sub(t.mul(0.9))));
  const chop = (r) => mx_noise_float(vec2(r.x.mul(14.0), r.y.mul(7.0).sub(t.mul(7.0))));
  const boil = (r) => mx_noise_float(vec2(r.x.mul(1.4).add(t.mul(0.05)), r.y.mul(1.1).sub(t.mul(0.55))));
  const wC = shows(0.25), wB = shows(1.5);
  const H = (r) => streak(r).mul(0.6).add(chop(r).mul(0.22).mul(wC)).add(boil(r).mul(0.35).mul(wB));
  const h0 = H(q);
  if (slope) {
    // `slope`: the ripples' tilt from how the height changes across the pixel (screen derivatives), not from two more
    // readings of all three layers: a third of the noise, for the miniatures' little streams (docs/PERFORMANCE.md)
    return { h: h0, n: slopeNormal(q, h0, float(0.05).mul(gain)) };
  }
  const e = 0.02;
  const hx = H(q.add(vec2(e, 0))), hz = H(q.add(vec2(0, e)));
  const k = float(0.05).mul(gain).div(e);
  return { h: h0, n: normalize(vec3(h0.sub(hx).mul(k), 1, h0.sub(hz).mul(k))) };
}

/** Wind waves on open water (the sea, the lakes): `p` world xz km. Wind from the west-south-west. */
export function windWaves(p, gain = 1, scale = 1, { slope = WATER_SLOPE } = {}) {
  const W = vec2(0.92, -0.38);                                   // the way the waves run
  const P = vec2(W.y.negate(), W.x);
  const t = time;
  const rot = (r) => vec2(r.dot(W), r.dot(P)).mul(scale);       // (downwind, across); `scale` > 1: smaller waves
  // long swell, wind waves stretched across the wind, a fine chop
  const swell = (r) => mx_noise_float(vec2(r.x.mul(0.06).sub(t.mul(0.02)), r.y.mul(0.025)));
  const wave = (r) => mx_noise_float(vec2(r.x.mul(0.5).sub(t.mul(0.16)), r.y.mul(0.18).add(t.mul(0.01))));
  const chop = (r) => mx_noise_float(vec2(r.x.mul(2.6).sub(t.mul(0.55)), r.y.mul(1.6)));
  const fine = (r) => mx_noise_float(vec2(r.x.mul(9.0).sub(t.mul(1.3)), r.y.mul(7.0).add(t.mul(0.3))));
  const w1 = shows(1.5 / scale), w2 = shows(0.35 / scale), w3 = shows(0.1 / scale);
  const H = (r) => { const s = rot(r); return swell(s).mul(4.0).add(wave(s).mul(0.9).mul(w1)).add(chop(s).mul(0.2).mul(w2)).add(fine(s).mul(0.05).mul(w3)); };
  const h0 = H(p);
  if (slope) {
    // (the tilt from the screen derivatives of the height: see flowWaves)
    const n = slopeNormal(p, h0, float(0.022).mul(gain));
    return { h: h0, crest: wave(rot(p)), n };
  }
  const e = 0.05;
  const hx = H(p.add(vec2(e, 0))), hz = H(p.add(vec2(0, e)));
  const k = float(0.022).mul(gain).div(e);
  return { h: h0, crest: wave(rot(p)), n: normalize(vec3(h0.sub(hx).mul(k), 1, h0.sub(hz).mul(k))) };
}

/** The colour of water `depth` metres deep over a sandy bed (clear and green-blue in the shallows). */
export function waterColour(depthM) {
  const d = clamp(depthM, 0, 4000);
  let c = mix(color(0x4f9f95), color(0x23788a), smoothstep(0.5, 6, d));        // the bed showing through
  c = mix(c, color(0x125468), smoothstep(5, 40, d));                              // the shelf
  c = mix(c, color(0x0d3d5a), smoothstep(40, 400, d));
  c = mix(c, color(0x082a45), smoothstep(400, 2500, d));                          // the deep sea
  return c;
}

/** 1 where the view skims the water (seen low across a lake), 0 looking down on it. Ripples seen that low
 * flash the bright sky back as white chips: games calm them and dim the reflection there. */
export function grazing() {
  const v = normalize(cameraPosition.sub(positionWorld));
  return smoothstep(0.42, 0.08, v.y);
}

/**
 * Rings spreading where raindrops strike still water (`p` world xz km), as a tilt to add to the water's normal (x, z),
 * and their crests (0..1) to lighten. Drawn larger than life, as the miniatures are, and only while it rains.
 */
export function rainRipples(p) {
  return Fn(() => {
  const out = vec3(0).toVar();
  If(waterUniforms.rain.greaterThan(0.01).and(waterUniforms.px.lessThan(0.04)), () => {
    const ring = (cell, seed, speed) => {
      const q = p.div(cell).add(seed), id = floor(q), f = fract(q).sub(0.5);
      const h1 = hash(id.x.add(id.y.mul(57.13)).add(seed * 7.1)), h2 = hash(id.y.add(id.x.mul(31.7)).add(seed * 3.3));
      const c = vec2(h1, h2).sub(0.5).mul(0.3);
      const ph = fract(time.mul(speed).add(h1.mul(9.7)));          // 0 at the strike .. 1 faded
      const d = length(f.sub(c)), r = ph.mul(0.32);
      const x = d.sub(r);
      const g = cos(x.mul(70)).mul(exp(x.mul(x).mul(-900))).mul(float(1).sub(ph)).mul(h2.greaterThan(float(1).sub(waterUniforms.rain)).select(float(1), float(0)));
      const dir = f.sub(c).div(d.max(1e-4));
      return vec3(dir.x.mul(g), dir.y.mul(g), g.max(0).mul(float(1).sub(ph)));
    };
    const a = ring(0.09, 0.0, 0.8), b = ring(0.13, 0.37, 0.65);
    out.assign(a.add(b).mul(shows(0.06)));
  });
  return out;
  })();
}
