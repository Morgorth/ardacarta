// Fireflies on warm summer nights over meadows, woods and marshes: little green-gold lights that drift low over the
// land and blink. Close in only; drawn larger than life, as the miniatures are.
import * as THREE from "three/webgpu";
import {
  instancedBufferAttribute, uniform, float, vec2, vec3, uv, length, smoothstep, sin, cos, time, max, cameraPosition, pow,
} from "three/tsl";
import { lampUniforms } from "./night-lights.js";

const N = 260;
const WHERE = new Set(["grassland", "farmland", "woodland", "broadleaf-forest", "wetland", "heath", "ancient-forest"]);

export function buildFireflies(atlas) {
  const pos = new THREE.InstancedBufferAttribute(new Float32Array(N * 4), 4);
  const amount = uniform(0), lift = uniform(0.02);
  const m = new THREE.SpriteNodeMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending });
  m.fog = false;
  const P = instancedBufferAttribute(pos), seed = P.w;
  // a slow wander about its spot, rising and sinking a little
  const wander = vec3(sin(time.mul(0.31).add(seed.mul(40))), sin(time.mul(0.5).add(seed.mul(17))).mul(0.5).add(0.5), cos(time.mul(0.27).add(seed.mul(23))))
    .mul(vec3(lift.mul(3), lift, lift.mul(3)));
  m.positionNode = P.xyz.add(wander);
  m.scaleNode = vec2(length(P.xyz.sub(cameraPosition)).mul(lampUniforms.pxK).mul(8));
  // each blinks now and then: a soft flash, dark between
  const blink = pow(max(float(0), sin(time.mul(seed.mul(1.3).add(0.7)).add(seed.mul(61)))), 4);
  const shown = smoothstep(seed.mul(0.9), seed.mul(0.9).add(0.1), amount);
  const d = length(uv().sub(0.5)).mul(2);
  const glow = smoothstep(1.0, 0.0, d).pow(2.5).mul(0.6).add(smoothstep(0.35, 0.0, d).mul(1.6));
  m.colorNode = vec3(0.85, 1.0, 0.35).mul(glow).mul(blink).mul(shown).mul(2.2);
  m.opacityNode = float(1);
  const sprite = new THREE.Sprite(m);
  sprite.count = N;
  sprite.frustumCulled = false;
  sprite.renderOrder = 7;
  sprite.visible = false;

  const at = new THREE.Vector2(1e9, 1e9);
  let atD = 0;
  /** Scatter them over open land about the focus (again once the view has moved on). */
  function scatter(focus, dist) {
    at.set(focus.x, focus.z);
    atD = dist;
    const R = dist * 0.7;
    let k = 0;
    for (let tries = 0; tries < N * 6 && k < N; tries++) {
      const a = Math.random() * Math.PI * 2, r = Math.sqrt(Math.random()) * R;
      const x = focus.x + Math.cos(a) * r, z = focus.z + Math.sin(a) * r;
      if (!WHERE.has(atlas.biomeNames[atlas.biomeAt(x, z)])) continue;
      pos.setXYZW(k++, x, atlas.heightAt(x, z) + dist * (0.004 + Math.random() * 0.012), z, Math.random());
    }
    for (; k < N; k++) pos.setXYZW(k, 0, -1e4, 0, 0);          // (none on the sea or bare rock)
    pos.needsUpdate = true;
  }

  return {
    sprite,
    /** `k`: how many are out (0..1): warm summer nights, no rain, close in. */
    update(k, focus, dist) {
      amount.value = k;
      sprite.visible = k > 0.01;
      if (!sprite.visible) return;
      lift.value = dist * 0.006;
      if (Math.hypot(focus.x - at.x, focus.z - at.y) > atD * 0.3 || dist / atD > 1.5 || atD / dist > 1.5) scatter(focus, dist);
    },
  };
}
