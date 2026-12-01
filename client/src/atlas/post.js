// Post-processing for the campaign map: bloom, tilt-shift miniature blur,
// colour grade and vignette, then anti-aliasing.
import * as THREE from "three/webgpu";
import { pass, uniform, screenUV, smoothstep, abs, mix, vec3, float, length, saturation } from "three/tsl";
import { bloom } from "three/addons/tsl/display/BloomNode.js";
import { gaussianBlur } from "three/addons/tsl/display/GaussianBlurNode.js";
import { fxaa } from "three/addons/tsl/display/FXAANode.js";

export const postUniforms = { tilt: uniform(0.0), glow: uniform(0.22) };

export function buildPost(renderer, scene, camera) {
  const pipeline = new THREE.RenderPipeline(renderer);
  const scenePass = pass(scene, camera);
  const color = scenePass.getTextureNode("output");
  // (strength set per frame: in low views the bright horizon sky must not glow down over the distant land)
  const glow = bloom(color, postUniforms.glow, 0.45, 0.82);
  const lit = color.add(glow);
  // Tilt-shift: blur grows toward the top and bottom of the frame.
  const blurred = gaussianBlur(lit, null, 5, { resolutionScale: 0.5 });   // half resolution: it is a blur
  const band = smoothstep(0.24, 0.5, abs(screenUV.y.sub(0.55))).mul(postUniforms.tilt);
  let out = mix(lit, blurred, band);
  // Grade: a touch more saturation, warm highlights, soft vignette.
  out = saturation(out, 1.12).mul(vec3(1.035, 1.0, 0.955));
  const vig = float(1).sub(smoothstep(0.45, 1.05, length(screenUV.sub(0.5)).mul(1.35)).mul(0.32));
  out = out.mul(vig);
  pipeline.outputNode = fxaa(out);
  return pipeline;
}
