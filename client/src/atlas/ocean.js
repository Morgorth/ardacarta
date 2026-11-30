// The sea: depth colour, rolling swell and fine ripples, sky reflections, sun
// glints and foam lines breaking on every coast. Blends into the parchment sea
// when zoomed far out.
import * as THREE from "three/webgpu";
import {
  texture, vec2, vec3, float, color, positionWorld, mix, smoothstep, clamp, sin, normalize, time,
  mx_fractal_noise_float, mx_noise_float, transformNormalToView, If, Fn, max,
} from "three/tsl";
import { groundUniforms, mapEdge } from "./ground-material.js";
import { uniform } from "three/tsl";

/** Sea roughness rises with altitude so the sun glint stays a glint, not a white glare. */
export const oceanUniforms = { roughness: uniform(0.2) };
import { paperColorNode } from "./map-material.js";

export function buildOcean(atlas, clouds, sampler) {
  const m = new THREE.MeshStandardNodeMaterial();
  const p = positionWorld.xz;
  const uvA = p.div(vec2(atlas.sizeX, atlas.sizeZ)).add(0.5);
  const sdf = texture(atlas.sdfTex, uvA.clamp(0.0005, 0.9995));
  const inside = smoothstep(0.0, 0.01, uvA.x).mul(smoothstep(1.0, 0.99, uvA.x)).mul(smoothstep(0.0, 0.01, uvA.y)).mul(smoothstep(1.0, 0.99, uvA.y));
  const coast = mix(float(-80), sdf.r.mul(255).sub(128).div(4), inside);      // km, negative at sea
  const depth = clamp(coast.negate().div(55), 0, 1);

  // Waves: big slow swell + fine ripples, as a height field differentiated numerically.
  const wave = (q) => mx_fractal_noise_float(q.mul(0.05).add(vec2(time.mul(0.012), time.mul(0.007))), 3, 2.0, 0.5).mul(1.0)
    .add(mx_noise_float(q.mul(0.55).add(vec2(time.mul(-0.05), time.mul(0.04)))).mul(0.18));
  const e = 0.35;
  const h0 = wave(p), hx = wave(p.add(vec2(e, 0))), hz = wave(p.add(vec2(0, e)));
  const n = normalize(vec3(h0.sub(hx).mul(0.16), float(e), h0.sub(hz).mul(0.16)));

  let col = mix(color(0x3aa3ad), color(0x0f3d59), smoothstep(0.0, 0.85, depth));
  col = mix(col, color(0x0a2c44), smoothstep(0.7, 1.0, depth));
  // Foam: lines rolling toward the shore, broken up by noise, and surf at the edge.
  const breakup = mx_noise_float(p.mul(0.6).add(time.mul(0.03))).mul(0.5).add(0.5);
  const lines = smoothstep(0.78, 0.97, sin(coast.mul(5.5).add(time.mul(1.4))).mul(0.5).add(0.5))
    .mul(smoothstep(-4.5, -0.8, coast)).mul(smoothstep(0.35, 0.75, breakup));
  const surf = smoothstep(-0.9, -0.05, coast).mul(smoothstep(0.25, 0.6, breakup.add(0.2)));
  const foam = clamp(lines.mul(0.75).add(surf), 0, 1);
  col = mix(col, color(0xf2f6f4), foam);
  if (clouds) col = col.mul(float(1).sub(clouds.shadowAt(positionWorld).mul(0.35)));

  const far = max(groundUniforms.far, mapEdge(atlas, p));
  m.colorNode = col.mul(float(1).sub(far));
  const paper = Fn(() => {
    const v = vec3(0).toVar();
    If(far.greaterThan(0.001), () => { v.assign(paperColorNode(atlas, vec3(0, 1, 0), p)); });
    return v;
  })();
  m.emissiveNode = paper.mul(far);
  m.roughnessNode = mix(mix(oceanUniforms.roughness, float(0.6), foam), float(1), far);
  m.metalnessNode = float(0);
  // Only where the map says sea: never through a river valley eroded below sea level.
  m.opacityNode = float(1).sub(smoothstep(0.2, 0.9, coast)).mul(sampler ? float(1).sub(smoothstep(2.0, 8.0, sampler.heightM(p))) : float(1));
  m.alphaTest = 0.5;
  m.normalNode = transformNormalToView(normalize(mix(n, vec3(0, 1, 0), far.add(foam.mul(0.6)).clamp(0, 1))));
  const mesh = new THREE.Mesh(new THREE.PlaneGeometry(12000, 12000, 1, 1).rotateX(-Math.PI / 2), m);
  mesh.position.set(atlas.terrain.offset_km[0], 0, atlas.terrain.offset_km[1]);
  mesh.receiveShadow = true;
  return mesh;
}
