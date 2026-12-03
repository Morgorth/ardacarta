// Drifting clouds over the campaign map, and the shadows they cast on the land.
import * as THREE from "three/webgpu";
import {
  Fn, If, vec2, vec3, vec4, float, uniform, positionWorld, smoothstep, clamp, mix, mx_fractal_noise_float, time, texture,
} from "three/tsl";
import { quality } from "./quality.js";

/** The weather over the whole map (weather.js fills it): r cloud, g rain or snow, b storm, a the reek; 0..255.
 * The clouds thicken and darken over the weather, so from high up you see the storms before you go down into them. */
export const weatherMap = (() => {
  const W = 72, H = 80;
  const t = new THREE.DataTexture(new Uint8Array(W * H * 4).fill(0), W, H);
  for (let i = 0; i < W * H; i++) t.image.data[i * 4] = 70;     // (until the weather has been worked out: a little cloud)
  t.magFilter = t.minFilter = THREE.LinearFilter;
  t.wrapS = t.wrapT = THREE.ClampToEdgeWrapping;
  t.needsUpdate = true;
  return t;
})();

export const cloudUniforms = {
  coverage: uniform(0.28),
  focus: uniform(new THREE.Vector2()),                // the view's focus: the clouds part over it
  clearR: uniform(60),                                // km: clear radius about the focus
  fade: uniform(1),                                   // set per frame from the camera distance
  sun: uniform(new THREE.Vector3(-0.5, 0.7, -0.4).normalize()),
  wind: uniform(new THREE.Vector2(9, 3)),             // km per second of animation time (sped up)
  light: uniform(new THREE.Color(1, 1, 1)),           // the day's light on them: white at noon, rose at sunset, dim by night
  mapSize: uniform(new THREE.Vector2(3000, 3300)),    // km, for reading the weather map
};
const weatherHere = (xz) => texture(weatherMap, xz.div(cloudUniforms.mapSize).add(0.5));
// heights in scene units; the "low" tier draws one layer, with fewer octaves of noise (quality.js)
const LAYERS = quality.tier === "low" ? [82] : [74, 82, 90];
const OCTAVES = quality.tier === "low" ? 3 : 5;

const densityN = (octaves) => Fn(([xz, h]) => {
  const q = xz.add(cloudUniforms.wind.mul(time)).add(vec2(h.mul(3.1), h.mul(-2.3)));
  const n = mx_fractal_noise_float(q.mul(0.0042), octaves, 2.0, 0.55).mul(0.5).add(0.5);
  // (fair weather: a few clouds; under a front: a thick deck)
  const c = cloudUniforms.coverage.mul(0.45).add(weatherHere(xz).r.mul(0.62)).min(0.9);
  return smoothstep(float(1).sub(c).sub(0.06), float(1).sub(c).add(0.22), n);
});
const density = densityN(OCTAVES);
// (the density toward the sun only shades the cloud's brightness: three octaves are enough for that)
const densityLit = densityN(Math.min(OCTAVES, 3));

export function buildClouds() {
  const group = new THREE.Group();
  for (const [i, y] of LAYERS.entries()) {
    const m = new THREE.MeshBasicNodeMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide });
    const xz = positionWorld.xz;
    // rain clouds slate-grey and heavy; storm clouds darker still; the reek of Mordor brown-black
    const w = weatherHere(xz);
    // Thin enough to see through; parted over whatever the view is looking at.
    const part = smoothstep(cloudUniforms.clearR, cloudUniforms.clearR.mul(2.4), xz.sub(cloudUniforms.focus).length());
    // (over rain the clouds part only half-way: from above you see the weather where you are looking)
    const reach = cloudUniforms.fade.mul(part.max(w.g.mul(0.55)));
    // The noise (two fractal densities, ten octaves a layer) only where the layer can show: not in the parting over
    // the view's focus, which fills much of the screen. (It was ~6 ms a frame of a laptop's GPU at the overview.)
    const cloud = Fn(() => {
      const out = vec4(0).toVar();
      // (nor where the sky is clear: with the cover under ~0.04 the density's threshold is above the noise's reach,
      // and a clear day computed thirty noise octaves a pixel for nothing, ~4 ms at 500 km)
      const cover = cloudUniforms.coverage.mul(0.45).add(w.r.mul(0.62));
      If(reach.greaterThan(0.002).and(cover.greaterThan(0.04)), () => {
        const d = density(xz, float(i));
        If(d.greaterThan(0.002), () => {                    // (the clear sky between the clouds needs no shading)
          const lit = densityLit(xz.add(cloudUniforms.sun.xz.mul(14)), float(i));
          const bright = clamp(float(1.05).sub(lit.sub(d).mul(2.2)), 0.55, 1.08);
          let col = mix(vec3(0.62, 0.66, 0.74), vec3(1.0, 0.98, 0.95), bright);
          col = mix(col, col.mul(vec3(0.6, 0.63, 0.68)), w.g.mul(0.8)).mul(float(1).sub(w.b.mul(0.35)));
          col = mix(col, vec3(0.3, 0.24, 0.2).mul(bright), w.a.mul(0.85));
          out.assign(vec4(col, d.mul(w.g.mul(0.35).add(w.a.mul(0.3)).add(0.36 - i * 0.08)).min(0.9).mul(reach)));
        });
      });
      return out;
    })();
    m.colorNode = cloud.rgb.mul(cloudUniforms.light);
    m.opacityNode = cloud.a;
    m.fog = true;
    const mesh = new THREE.Mesh(new THREE.PlaneGeometry(9000, 9000).rotateX(-Math.PI / 2), m);
    mesh.position.y = y;
    mesh.renderOrder = 10 + i;
    group.add(mesh);
  }
  /** How much cloud lies between this point and the sun (0..1). */
  const shadowAt = (pw) => {
    const s = cloudUniforms.sun;
    const L = Math.min(1, LAYERS.length - 1);              // (the Light tier has only the one layer)
    const xz = pw.xz.add(s.xz.mul(float(LAYERS[L]).sub(pw.y).div(s.y)));
    // (no noise under a clear sky: see the layers' cover)
    return Fn(() => {
      const v = float(0).toVar();
      If(cloudUniforms.coverage.mul(0.45).add(weatherHere(xz).r.mul(0.62)).greaterThan(0.04), () => {
        v.assign(density(xz, float(L)).mul(cloudUniforms.fade).mul(0.9));
      });
      return v;
    })();
  };
  return { group, shadowAt };
}
