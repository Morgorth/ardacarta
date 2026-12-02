// Post-processing for the campaign map: bloom, tilt-shift miniature blur,
// colour grade and vignette, then anti-aliasing.
import * as THREE from "three/webgpu";
import { pass, uniform, screenUV, smoothstep, step, abs, mix, vec3, float, length, saturation } from "three/tsl";
import { bloom } from "three/addons/tsl/display/BloomNode.js";
import { gaussianBlur } from "three/addons/tsl/display/GaussianBlurNode.js";
import { fxaa } from "three/addons/tsl/display/FXAANode.js";

export const postUniforms = { tilt: uniform(0.0), glow: uniform(0.22) };

export function buildPost(renderer, scene, camera) {
  const pipeline = new THREE.RenderPipeline(renderer);
  const scenePass = pass(scene, camera);
  const color = scenePass.getTextureNode("output");
  // The sky does not glow. In low views it fills the top of the frame, and its light bloomed out
  // over the whole land as a white veil: washed-out greens, pale mountains, grey forest.
  // (with the logarithmic depth buffer the sky dome sits at depth ~0.98 or is the cleared 1;
  // the farthest land, some 5000 km off, at ~0.83)
  const land = float(1).sub(step(0.95, scenePass.getTextureNode("depth").r));
  const glow = bloom(color.mul(land), postUniforms.glow, 0.45, 0.82);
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
