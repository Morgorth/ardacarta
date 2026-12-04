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
import { cloudUniforms } from "./clouds.js";
import { latitudeNode } from "./sky-cycle.js";
import { windWaves, waterColour, shows, grazing, rainRipples } from "./water-look.js";

/** Sea roughness rises with altitude so the sun glint stays a glint, not a white glare. */
export const oceanUniforms = { roughness: uniform(0.2) };

/** `calm`: circles [{x, z, r}] (km) of sheltered harbour water, without breakers or surf. `opening`: the sea the map
 * opens on (see oceanMaterial); `mesh.userData.full()` makes the whole one, swapped in when built (main.js). */
export function buildOcean(atlas, clouds, sampler, calm = [], { opening = false } = {}) {
  const mesh = new THREE.Mesh(new THREE.PlaneGeometry(12000, 12000, 1, 1).rotateX(-Math.PI / 2), oceanMaterial(atlas, clouds, sampler, calm, opening));
  mesh.position.set(atlas.terrain.offset_km[0], 0, atlas.terrain.offset_km[1]);
  mesh.receiveShadow = true;
  if (opening) mesh.userData.full = () => oceanMaterial(atlas, clouds, sampler, calm, false);
  return mesh;
}

/** The sea's material. `opening`: the sea as it reads from the opening height, its colour by depth, the glint, the
 * pack ice as a sheen: no waves, breakers, surf, caustics, cloud shadow or rain, all of them under a pixel from there
 * (their `shows()` weights are zero). It builds in a fraction of the time (docs/PERFORMANCE.md). */
function oceanMaterial(atlas, clouds, sampler, calm, opening) {
  const m = new THREE.MeshPhysicalNodeMaterial();
  const p = positionWorld.xz;
  const uvA = p.div(vec2(atlas.sizeX, atlas.sizeZ)).add(0.5);
  const sdf = texture(atlas.sdfTex, uvA.clamp(0.0005, 0.9995));
  const inside = smoothstep(0.0, 0.01, uvA.x).mul(smoothstep(1.0, 0.99, uvA.x)).mul(smoothstep(0.0, 0.01, uvA.y)).mul(smoothstep(1.0, 0.99, uvA.y));
  const coast = mix(float(-80), sdf.r.mul(255).sub(128).div(4), inside);      // km, negative at sea
  // Depth (m): the sea floor's own, and the open deep beyond the map. The land's height decides where the water
  // ends (it is fitted to the map's coastline, coasts.js); distances off the shore come from the depth too (the
  // floor shelves some 20-30 m a km), so breakers and surf follow the shore the land really makes.
  const bedM = sampler ? sampler.heightM(p).toVar() : coast.mul(40);
  const depthM = mix(float(3000), bedM.negate().max(0), inside);
  const shoreKm = depthM.div(30);
  const shallow = float(1).sub(smoothstep(2, 14, depthM));

  let still = float(0);                                                         // inside a harbour's moles
  for (const c of calm) still = still.max(smoothstep(c.r, c.r * 0.8, p.sub(vec2(c.x, c.z)).length()));
  // Waves: calmer in the shallows and the lee of the shore, and in harbours.
  const w = opening ? { h: float(0), crest: float(0), n: vec3(0, 1, 0) }
    : windWaves(p, mix(float(1), float(0.45), shallow).mul(float(1).sub(still.mul(0.5))));
  let col = waterColour(depthM).mul(mix(vec3(0.85, 0.95, 0.9), vec3(0.5, 0.72, 0.74), smoothstep(4, 60, depthM)));
  col = mix(col, col.mul(1.25), smoothstep(0.2, 0.8, w.crest).mul(0.35));       // the lit faces of the waves
  // Caustics: the sun's net of light on the sandy bed, seen through the shallows close in.
  // (bright along the cells' borders, where the nearest two feature points are equally near)
  // (two 2D nets drifting apart, and only where they can show: 3D cells cost three times as much)
  const causticW = shallow.mul(shows(0.12));
  const caustic = opening ? float(0) : Fn(() => {
    const v = float(0).toVar();
    If(causticW.greaterThan(0.01), () => {
      const c1 = mx_worley_noise_vec2(p.mul(7.0).add(vec2(time.mul(0.05), time.mul(0.03))));
      const c2 = mx_worley_noise_vec2(p.mul(9.5).add(vec2(time.mul(-0.04), time.mul(0.05)).add(3.1)));
      v.assign(smoothstep(0.16, 0.0, c1.y.sub(c1.x)).mul(0.6).add(smoothstep(0.14, 0.0, c2.y.sub(c2.x)).mul(0.4)).mul(causticW));
    });
    return v;
  })();
  col = col.add(vec3(0.16, 0.2, 0.17).mul(caustic));

  // Breakers: lines of foam rolling in towards the shore, in sets, broken up along their length.
  const breakup = mx_noise_float(vec2(p.x.mul(0.55), p.y.mul(0.55)).add(time.mul(0.02))).mul(0.5).add(0.5);
  const lace = mx_noise_float(p.mul(4.0).add(vec2(time.mul(0.12), 0))).mul(0.5).add(0.5);
  const phase = shoreKm.mul(-9.0).sub(time.mul(1.3)).add(breakup.mul(2.0));   // crests move shoreward
  const crest = smoothstep(0.86, 0.985, sin(phase).mul(0.5).add(0.5));
  const set = smoothstep(-0.3, 0.6, sin(shoreKm.mul(-1.3).sub(time.mul(0.19)).add(breakup.mul(3.0))));
  const lines = crest.mul(float(1).sub(smoothstep(1.4, 2.8, shoreKm))).mul(smoothstep(0.04, 0.25, shoreKm)).mul(smoothstep(0.3, 0.7, breakup)).mul(set.mul(0.6).add(0.4))
    .mul(smoothstep(0.25, 0.65, lace));
  // Surf: the white edge, surging up the shore as each breaker lands and drawing back between.
  const surge = sin(time.mul(1.3).add(breakup.mul(2.0))).mul(0.5).add(0.5);
  const surfM = float(0.8).add(surge.mul(2.8));                                // how deep the white water reaches, m
  // (and a narrow band along the coastline itself, so waves still break white against a steep, rocky shore)
  const surf = float(1).sub(smoothstep(surfM.mul(0.35), surfM, depthM)).max(smoothstep(surge.mul(-0.12).sub(0.08), -0.02, coast).mul(0.75)).mul(smoothstep(0.3, 0.7, lace.mul(0.6).add(breakup.mul(0.6)))).mul(0.9);
  // Whitecaps out on the open sea, close in.
  const caps = smoothstep(0.68, 0.84, w.crest).mul(smoothstep(0.55, 0.75, lace)).mul(shows(0.3)).mul(smoothstep(3, 6, shoreKm)).mul(0.6);
  // Foam dissolves through a fine lace: thin foam frays into threads, only the thickest is solid white.
  const fine = mx_noise_float(vec3(p.mul(22.0), time.mul(0.4))).mul(0.5).add(0.5);
  const fray = mix(float(0.5), fine, shows(0.06));
  // Pack ice in the far north: the Icebay of Forochel, where Arvedui's ship was held fast in the ice (RotK Appendix
  // A I), and the sea along Forodwaith. Floes cracked apart by leads of dark water, from ~58° (just south of Forochel)
  // and closing northward; drifting very slowly.
  const iceN = smoothstep(57.8, 59.3, latitudeNode(p.y)).mul(float(1).sub(still));
  const pack = Fn(() => {
    const v = float(0).toVar();
    If(iceN.greaterThan(0.01), () => {
      const c = opening ? null : mx_worley_noise_vec2(p.mul(0.75).add(vec2(time.mul(0.002), 0)));
      const plate = opening ? float(0.8) : smoothstep(0.015, 0.06, c.y.sub(c.x));          // (from afar: floes and leads blended)
      const cover = smoothstep(0.2, 0.6, iceN.add(mx_noise_float(p.mul(0.05)).mul(0.35)));
      v.assign(plate.mul(cover));
    });
    return v;
  })();
  const amount = opening ? float(0) : clamp(lines.mul(0.8).add(surf).add(caps), 0, 1).mul(float(1).sub(still)).mul(float(1).sub(pack));
  const foam = smoothstep(float(1).sub(amount), float(1.18).sub(amount), fray).mul(amount.mul(4).min(1));
  col = mix(col, color(0xf2f6f4), foam);
  col = mix(col, mix(color(0xb9ccd8), color(0xeef4f7), lace), pack);
  // (the clouds' shadow only while the clouds show: it is a fractal noise a pixel)
  if (clouds && !opening) {
    const shade = Fn(() => {
      const v = float(0).toVar();
      If(cloudUniforms.fade.greaterThan(0.01), () => { v.assign(clouds.shadowAt(positionWorld)); });
      return v;
    })();
    col = col.mul(float(1).sub(shade.mul(0.35)));
  }

  const far = max(groundUniforms.far, mapEdge(atlas, p));
  // rain on the water: rings spreading from each drop, their crests catching the light
  const drops = opening ? vec3(0) : rainRipples(p);
  col = col.add(drops.z.mul(0.07));
  m.colorNode = col.mul(float(1).sub(far));
  const paper = Fn(() => {
    const v = vec3(0).toVar();
    If(far.greaterThan(0.001), () => { v.assign(paperColorNode(atlas, vec3(0, 1, 0), p)); });
    return v;
  })();
  m.emissiveNode = paper.mul(far);
  m.roughnessNode = mix(mix(mix(oceanUniforms.roughness.mul(0.5).max(0.12), float(0.6), foam), float(0.55), pack), float(1), far);
  m.metalnessNode = float(0);
  // (reflections a little tinted and dimmed, so the sea seen low across stays blue rather than sky-white)
  const gz = grazing();
  m.specularIntensityNode = mix(mix(float(0.55), float(0.28), gz), float(0.2), far);
  m.specularColorNode = color(0xcfe4f5);
  // Only near the map's sea: never through a river valley eroded below sea level far inland.
  m.opacityNode = float(1).sub(smoothstep(1.0, 2.0, coast)).mul(sampler ? float(1).sub(smoothstep(2.0, 8.0, bedM)) : float(1));
  m.alphaTest = 0.5;
  m.normalNode = transformNormalToView(normalize(mix(w.n.add(vec3(drops.x, 0, drops.y).mul(0.55)), vec3(0, 1, 0), far.add(foam.mul(0.6)).add(gz.mul(0.45)).add(pack).clamp(0, 1))));
  return m;
}
