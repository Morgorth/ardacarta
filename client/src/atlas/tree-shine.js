// The light the Two Trees shed about them (Silm: Of the Beginning of Days): "all the land about was filled with their
// light". The scene's one great light already comes from the Trees (sky-cycle.js); this is the light close by, which
// that one cannot give: a pool of silver under Telperion and of gold under Laurelin, lying on the mound, on the plain,
// on Valmar's western gate and on the woods about, brightest under the boughs and failing over some forty kilometres,
// dappled under the crowns as the leaves stir, waxing and waning with each Tree.
//
// It is added to what a surface already shows (its own colour times this light), in the ground, the pieces and the
// trees of the map. Only in an atlas where the Trees stand alive (`shine.on`, set before any material is built):
// elsewhere no shader carries it.
import * as THREE from "three/webgpu";
import { uniform, vec2, vec3, float, smoothstep, normalize, dot, length, clamp, time, mix, mx_noise_float } from "three/tsl";

export const shine = {
  on: false,
  silverAt: uniform(new THREE.Vector3()), goldAt: uniform(new THREE.Vector3()),   // the hearts of the crowns (scene km)
  silver: uniform(0), gold: uniform(0),      // how far Telperion and Laurelin are in flower, 0..1
  reach: uniform(1),                         // the pieces' size at this zoom (they grow as the view draws back)
  star: uniform(0),                          // 1 where the view is under the stars alone (Middle-earth, the dark shores)
};
/** The light of a piece's "glow" material: its warm colours follow `warm`, its cool ones `cool` (1: fully lit). Under
 * the Trees these are Laurelin's and Telperion's hours; any other lamp of the kind is simply lit. */
export const glowUniforms = { warm: uniform(1), cool: uniform(1) };

export const SILVER = [0.66, 0.8, 1.0], GOLD = [1.0, 0.72, 0.26];
const NEAR = 4.6, FAR = 46, POOL = 3.6, STRENGTH = 3.0;   // km at the pieces' true size
const WIDE = 24, WIDE_K = 0.16;                            // a second, fainter pool: the country about, brighter toward them
const UNDER = 1.4;                                        // how much brighter under the boughs themselves

/**
 * The Trees' light on a point: `pw` its place (scene km), `n` its normal if it has one (faces turned to a Tree take
 * more). `noise`: the material's own noise, for the dapple under the crowns (the opening ground has a cheaper one).
 */
export function treeShine(pw, n = null, { noise = mx_noise_float, dapple = true } = {}) {
  const one = (at, k, col, drift) => {
    const v = at.sub(pw);
    const dh = length(v.xz).div(shine.reach);
    let w = float(1).div(dh.div(NEAR).mul(dh.div(NEAR)).add(1)).add(float(WIDE_K).div(dh.div(WIDE).mul(dh.div(WIDE)).add(1)))
      .mul(float(1).sub(smoothstep(FAR * 0.45, FAR, dh)));
    if (n) w = w.mul(clamp(dot(n, normalize(v)).mul(0.6).add(0.4), 0, 1));
    if (dapple) {
      // the earth beneath dappled with the shadows of the fluttering leaves
      const q = pw.xz.div(shine.reach).mul(2.6).add(vec2(time.mul(drift), time.mul(drift * -0.7)));
      const under = float(1).sub(smoothstep(POOL * 0.45, POOL * 1.25, dh));
      w = w.mul(mix(float(1), noise(q).mul(0.4).add(0.86), under)).mul(under.mul(UNDER).add(1));
    }
    return vec3(...col).mul(w).mul(k);
  };
  return one(shine.silverAt, shine.silver, SILVER, 0.21).add(one(shine.goldAt, shine.gold, GOLD, 0.27)).mul(STRENGTH);
}

/**
 * What a surface of this colour gives back of the Trees' light. Not its colour times the light alone: a share of it
 * (`sheen`) is given back uncoloured, as from dew, so that grass under Telperion is silvered and under Laurelin
 * gilded, where its own green would only have grown brighter.
 */
export function shineOn(albedo, pw, n = null, { sheen = 0.36, ...opts } = {}) {
  const grey = dot(albedo, vec3(0.3, 0.55, 0.15)).mul(1.2);
  return mix(albedo, vec3(grey), sheen).mul(treeShine(pw, n, opts));
}

/**
 * Starlight on the pieces and the woods of the lands the Trees do not reach. The scene's one light is dim there, and
 * dark rock under it went black (Utumno, Menegroth's hill, the cliffs of Cuiviénen): a surface gives back a little
 * more of its own colour, cool, most on what faces the sky. Nothing where the Trees shine (`shine.star` is 0 there).
 */
export function starLift(albedo, n = null) {
  const up = n ? clamp(n.y.mul(0.5).add(0.5), 0, 1) : float(0.7);
  return albedo.mul(vec3(0.62, 0.76, 1.0)).mul(mix(float(0.14), float(0.4), up)).mul(shine.star);
}
