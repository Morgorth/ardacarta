// Drifting clouds over the campaign map, and the shadows they cast on the land.
import * as THREE from "three/webgpu";
import {
  Fn, vec2, vec3, float, uniform, positionWorld, smoothstep, clamp, mix, mx_fractal_noise_float, time,
} from "three/tsl";

export const cloudUniforms = {
  coverage: uniform(0.28),
  focus: uniform(new THREE.Vector2()),                // the view's focus: the clouds part over it
  clearR: uniform(60),                                // km: clear radius about the focus
  fade: uniform(1),                                   // set per frame from the camera distance
  sun: uniform(new THREE.Vector3(-0.5, 0.7, -0.4).normalize()),
  wind: uniform(new THREE.Vector2(9, 3)),             // km per second of animation time (sped up)
  light: uniform(new THREE.Color(1, 1, 1)),           // the day's light on them: white at noon, rose at sunset, dim by night
};
const LAYERS = [74, 82, 90];                            // heights in scene units

const density = Fn(([xz, h]) => {
  const q = xz.add(cloudUniforms.wind.mul(time)).add(vec2(h.mul(3.1), h.mul(-2.3)));
  const n = mx_fractal_noise_float(q.mul(0.0042), 5, 2.0, 0.55).mul(0.5).add(0.5);
  const c = cloudUniforms.coverage;
  return smoothstep(float(1).sub(c).sub(0.06), float(1).sub(c).add(0.22), n);
});

export function buildClouds() {
  const group = new THREE.Group();
  for (const [i, y] of LAYERS.entries()) {
    const m = new THREE.MeshBasicNodeMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide });
    const xz = positionWorld.xz;
    const d = density(xz, float(i));
    const lit = density(xz.add(cloudUniforms.sun.xz.mul(14)), float(i));
    const bright = clamp(float(1.05).sub(lit.sub(d).mul(2.2)), 0.55, 1.08);
    m.colorNode = mix(vec3(0.62, 0.66, 0.74), vec3(1.0, 0.98, 0.95), bright).mul(cloudUniforms.light);
    // Thin enough to see through; parted over whatever the view is looking at.
    const part = smoothstep(cloudUniforms.clearR, cloudUniforms.clearR.mul(2.4), xz.sub(cloudUniforms.focus).length());
    m.opacityNode = d.mul(0.36 - i * 0.08).mul(cloudUniforms.fade).mul(part);
    m.fog = true;
    const mesh = new THREE.Mesh(new THREE.PlaneGeometry(9000, 9000).rotateX(-Math.PI / 2), m);
    mesh.position.y = y;
    mesh.renderOrder = 10 + i;
    group.add(mesh);
  }
  /** How much cloud lies between this point and the sun (0..1). */
  const shadowAt = (pw) => {
    const s = cloudUniforms.sun;
    const xz = pw.xz.add(s.xz.mul(float(LAYERS[1]).sub(pw.y).div(s.y)));
    return density(xz, float(1)).mul(cloudUniforms.fade).mul(0.9);
  };
  return { group, shadowAt };
}
