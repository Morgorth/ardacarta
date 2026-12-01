// The sea: clear turquoise over the shelf, deepening to navy over the sea floor's true depths; wind waves
// that run before a west wind with sun glitter on them; caustics in the shallows; lines of breakers rolling
// in to every coast and surf that surges up the shore as each one lands. Blends into the parchment sea
// when zoomed far out.
import * as THREE from "three/webgpu";
import {
  texture, vec2, vec3, float, color, positionWorld, mix, smoothstep, clamp, sin, normalize, time,
  mx_noise_float, mx_worley_noise_vec2, transformNormalToView, If, Fn, max, min, uniform,
} from "three/tsl";
import { groundUniforms, mapEdge } from "./ground-material.js";
import { paperColorNode } from "./map-material.js";
import { windWaves, waterColour, shows, grazing } from "./water-look.js";

/** Sea roughness rises with altitude so the sun glint stays a glint, not a white glare. */
export const oceanUniforms = { roughness: uniform(0.2) };

export function buildOcean(atlas, clouds, sampler) {
  const m = new THREE.MeshPhysicalNodeMaterial();
  const p = positionWorld.xz;
  const uvA = p.div(vec2(atlas.sizeX, atlas.sizeZ)).add(0.5);
  const sdf = texture(atlas.sdfTex, uvA.clamp(0.0005, 0.9995));
  const inside = smoothstep(0.0, 0.01, uvA.x).mul(smoothstep(1.0, 0.99, uvA.x)).mul(smoothstep(0.0, 0.01, uvA.y)).mul(smoothstep(1.0, 0.99, uvA.y));
  const coast = mix(float(-80), sdf.r.mul(255).sub(128).div(4), inside);      // km, negative at sea
  const off = coast.negate().max(0);                                           // km out from the shore
  // Depth (m): the sea floor's own, never deeper than a gentle shelf off the shore would make it (the floor
  // falls away steeply, and the shallows would be a hairline), and the open deep beyond the map.
  const bedM = sampler ? sampler.heightM(p) : coast.mul(40);
  const depthM = mix(float(3000), min(bedM.negate().max(0), off.mul(11)).max(off.mul(2.5)), inside);
  const shallow = float(1).sub(smoothstep(2, 14, depthM));

  // Waves: calmer in the shallows and the lee of the shore.
  const w = windWaves(p, mix(float(1), float(0.45), shallow));
  let col = waterColour(depthM).mul(mix(vec3(0.85, 0.95, 0.9), vec3(0.5, 0.72, 0.74), smoothstep(4, 60, depthM)));
  col = mix(col, col.mul(1.25), smoothstep(0.2, 0.8, w.crest).mul(0.35));       // the lit faces of the waves
  // Caustics: the sun's net of light on the sandy bed, seen through the shallows close in.
  // (bright along the cells' borders, where the nearest two feature points are equally near)
  const c1 = mx_worley_noise_vec2(vec3(p.mul(7.0), time.mul(0.35))), c2 = mx_worley_noise_vec2(vec3(p.mul(9.5).add(3.1), time.mul(0.28)));
  const caustic = smoothstep(0.16, 0.0, c1.y.sub(c1.x)).mul(0.6).add(smoothstep(0.14, 0.0, c2.y.sub(c2.x)).mul(0.4))
    .mul(shallow).mul(shows(0.12));
  col = col.add(vec3(0.16, 0.2, 0.17).mul(caustic));

  // Breakers: lines of foam rolling in towards the shore, in sets, broken up along their length.
  const breakup = mx_noise_float(vec2(p.x.mul(0.55), p.y.mul(0.55)).add(time.mul(0.02))).mul(0.5).add(0.5);
  const lace = mx_noise_float(p.mul(4.0).add(vec2(time.mul(0.12), 0))).mul(0.5).add(0.5);
  const phase = coast.mul(9.0).sub(time.mul(1.3)).add(breakup.mul(2.0));      // crests move shoreward
  const crest = smoothstep(0.86, 0.985, sin(phase).mul(0.5).add(0.5));
  const set = smoothstep(-0.3, 0.6, sin(coast.mul(1.3).sub(time.mul(0.19)).add(breakup.mul(3.0))));
  const lines = crest.mul(smoothstep(-3.2, -0.5, coast)).mul(smoothstep(0.3, 0.7, breakup)).mul(set.mul(0.6).add(0.4))
    .mul(smoothstep(0.25, 0.65, lace));
  // Surf: the white edge, surging up the shore as each breaker lands and drawing back between.
  const surge = sin(time.mul(1.3).add(breakup.mul(2.0))).mul(0.5).add(0.5);
  const surfW = float(0.1).add(surge.mul(0.16));
  const surf = smoothstep(surfW.negate(), surfW.negate().mul(0.35), coast).mul(smoothstep(0.3, 0.7, lace.mul(0.6).add(breakup.mul(0.6)))).mul(0.9);
  // Whitecaps out on the open sea, close in.
  const caps = smoothstep(0.68, 0.84, w.crest).mul(smoothstep(0.55, 0.75, lace)).mul(shows(0.3)).mul(smoothstep(-4, -8, coast)).mul(0.6);
  // Foam dissolves through a fine lace: thin foam frays into threads, only the thickest is solid white.
  const fine = mx_noise_float(vec3(p.mul(22.0), time.mul(0.4))).mul(0.5).add(0.5);
  const fray = mix(float(0.5), fine, shows(0.06));
  const amount = clamp(lines.mul(0.8).add(surf).add(caps), 0, 1);
  const foam = smoothstep(float(1).sub(amount), float(1.18).sub(amount), fray).mul(amount.mul(4).min(1));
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
  m.roughnessNode = mix(mix(oceanUniforms.roughness.mul(0.5).max(0.12), float(0.6), foam), float(1), far);
  m.metalnessNode = float(0);
  // (reflections a little tinted and dimmed, so the sea seen low across stays blue rather than sky-white)
  const gz = grazing();
  m.specularIntensityNode = mix(mix(float(0.55), float(0.28), gz), float(0.2), far);
  m.specularColorNode = color(0xcfe4f5);
  // Only where the map says sea: never through a river valley eroded below sea level.
  m.opacityNode = float(1).sub(smoothstep(0.2, 0.9, coast)).mul(sampler ? float(1).sub(smoothstep(2.0, 8.0, sampler.heightM(p))) : float(1));
  m.alphaTest = 0.5;
  m.normalNode = transformNormalToView(normalize(mix(w.n, vec3(0, 1, 0), far.add(foam.mul(0.6)).add(gz.mul(0.6)).clamp(0, 1))));
  const mesh = new THREE.Mesh(new THREE.PlaneGeometry(12000, 12000, 1, 1).rotateX(-Math.PI / 2), m);
  mesh.position.set(atlas.terrain.offset_km[0], 0, atlas.terrain.offset_km[1]);
  mesh.receiveShadow = true;
  return mesh;
}
