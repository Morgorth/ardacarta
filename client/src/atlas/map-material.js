// The parchment look: a colourful map printed on paper, with engraved ink work.
// Used for the far-zoom view; computed per pixel so lines stay crisp at any zoom.
import * as THREE from "three/webgpu";
import {
  texture, vec2, float, color, uniform, mix, smoothstep, clamp, abs, fract, dot, normalize, max, min, fwidth,
  mx_noise_float, mx_fractal_noise_float,
} from "three/tsl";

export const mapUniforms = {
  sun: uniform(new THREE.Vector3(-0.55, 0.62, -0.55).normalize()),   // classic cartographic light from the north-west
};

const PAPER = 0xefe2c4, INK = 0x3b2a1a, SEA_INK = 0x2d5566;

/** Parchment-map colour at world position p (km) with surface normal n. */
export function paperColorNode(atlas, n, p) {
  const { sizeX, sizeZ, paintTex, sdfTex } = atlas;
  const uvA = p.div(vec2(sizeX, sizeZ)).add(0.5);
  const fw = max(fwidth(p.x), 0.0005);

  const paint = texture(paintTex, uvA).rgb;
  const sdf = texture(sdfTex, uvA);
  const coast = sdf.r.mul(255).sub(128).div(4);
  const forestD = sdf.g.mul(255).sub(128).div(4);
  const riverD = sdf.b.mul(255).div(16);
  const snow = sdf.a;

  const paper = color(PAPER), ink = color(INK), seaInk = color(SEA_INK);
  const grain = mx_noise_float(p.mul(3.1)).mul(0.035).add(mx_fractal_noise_float(p.mul(0.08), 3, 2, 0.5).mul(0.05));

  const lam = clamp(dot(n, mapUniforms.sun), 0, 1);
  const shade = mix(float(0.74), float(1.1), smoothstep(0.2, 0.85, lam));
  let land = mix(paint, paper, 0.16).mul(shade);
  const snowW = smoothstep(0.35, 0.6, snow.add(mx_noise_float(p.mul(0.4)).mul(0.15)));
  land = mix(land, mix(color(0xd9e1ea), color(0xfbfbf6), smoothstep(0.3, 0.8, lam)), snowW);
  const slope = float(1).sub(n.y);
  const dir = normalize(n.xz.add(vec2(0.0001, 0)));
  const across = dot(p, vec2(dir.y.negate(), dir.x));
  const spacing = fw.mul(6.5);
  const stroke = float(1).sub(smoothstep(0.18, 0.32, abs(fract(across.div(spacing)).sub(0.5))));
  const hatchW = smoothstep(0.05, 0.22, slope).mul(smoothstep(0.75, 0.35, lam)).mul(0.55);
  land = mix(land, ink, stroke.mul(hatchW).mul(float(1).sub(snowW.mul(0.6))));
  const dots = smoothstep(0.62, 0.7, mx_noise_float(p.div(fw.mul(3.2))).mul(0.5).add(0.5));
  land = mix(land, color(0x203a24), dots.mul(smoothstep(0.0, 1.5, forestD)).mul(0.35));
  const forestEdge = float(1).sub(smoothstep(fw.mul(0.6), fw.mul(1.6), abs(forestD)));
  land = mix(land, color(0x2a4a2c), forestEdge.mul(0.75));
  const rw = max(fw.mul(1.2), float(0.95));
  const river = float(1).sub(smoothstep(rw, rw.add(fw.mul(1.2)), riverD));
  const riverEdge = float(1).sub(smoothstep(rw.add(fw.mul(0.2)), rw.add(fw.mul(1.6)), riverD)).sub(river);
  land = mix(land, color(0x2f5f78), clamp(riverEdge, 0, 1).mul(0.8));
  land = mix(land, color(0x4f93b8), river);

  const depth = clamp(coast.negate().div(60), 0, 1);
  let sea = mix(color(0x8ec4c9), color(0x4e8ea6), depth);
  sea = mix(sea, paper, 0.14);
  const sp = float(2.2);
  const ripple = float(1).sub(smoothstep(fw.mul(0.5), fw.mul(1.3), abs(fract(coast.negate().div(sp)).sub(0.5)).mul(sp)));
  const rippleW = smoothstep(14, 2, coast.negate()).mul(smoothstep(fw.mul(9), fw.mul(4), sp)).mul(0.5);
  sea = mix(sea, seaInk, ripple.mul(rippleW));

  const isLand = smoothstep(fw.negate().mul(0.5), fw.mul(0.5), coast);
  let col = mix(sea, land, isLand);
  const coastline = float(1).sub(smoothstep(fw.mul(0.7), fw.mul(1.9), abs(coast)));
  col = mix(col, ink, coastline.mul(0.95));
  col = col.mul(float(1).add(grain));
  const edge = min(min(p.x.add(sizeX / 2), float(sizeX / 2).sub(p.x)), min(p.y.add(sizeZ / 2), float(sizeZ / 2).sub(p.y)));
  col = mix(paper.mul(float(1).add(grain)), col, smoothstep(18, 60, edge));
  const neat = float(1).sub(smoothstep(fw.mul(0.6), fw.mul(1.6), abs(edge.sub(30))))
    .add(float(1).sub(smoothstep(fw.mul(0.4), fw.mul(1.2), abs(edge.sub(36)))));
  return mix(col, ink, clamp(neat, 0, 1).mul(0.85));
}
