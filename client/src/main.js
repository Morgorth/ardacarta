// Ardacarta premium client: one high-resolution region in three.js (WebGPU).
import * as THREE from "three/webgpu";
import { pass } from "three/tsl";
import { bloom } from "three/addons/tsl/display/BloomNode.js";
import { SkyMesh } from "three/addons/objects/SkyMesh.js";
import { MapControls } from "three/addons/controls/MapControls.js";
import { CSMShadowNode } from "three/addons/csm/CSMShadowNode.js";
import { loadIndex, loadRegion } from "./region.js";
import { buildTerrain } from "./terrain.js";
import { buildWater } from "./water.js";
import { buildVegetation } from "./vegetation.js";
import { buildGrass } from "./grass.js";
import { buildStructures } from "./structures.js";
import { patchSpecs, patchHoles, buildPatches } from "./patches.js";
import { loadGroundKit } from "./ground-kit.js";
import { buildLabels, showPlace } from "./labels.js";
import { loadLang, translateMeta, tName } from "./i18n.js";
import { localDate } from "./atlas/sky-cycle.js";

loadLang();                // (the page's own words in its language: i18n.js)
const params = new URLSearchParams(location.search);
const REGION = params.get("region") || "erebor";
const LATITUDE = 55.1;     // Letter 294 anchoring puts Erebor near 55° N
const DECLINATION = 12;    // late spring

const canvas = document.getElementById("view");
const renderer = new THREE.WebGPURenderer({ canvas, antialias: false, logarithmicDepthBuffer: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 1.5));
renderer.setSize(innerWidth, innerHeight);
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 0.85;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFShadowMap;
await renderer.init();
if (!renderer.backend.isWebGPUBackend) console.warn("[Ardacarta] WebGPU unavailable, running on WebGL2 fallback");

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(48, innerWidth / innerHeight, 0.5, 600000);

// ------------------------------------------------------------------ region
const index = await loadIndex(REGION);
const dateSlug = params.get("when") || index.dates.find((d) => d.when === index.default)?.slug || index.dates[0].slug;
const region = await loadRegion(REGION, dateSlug);
const { meta } = region;
translateMeta(meta);       // (the region's names in the page's language)
document.getElementById("region-title").textContent = meta.label;
document.title = `Ardacarta · ${meta.label}`;
document.getElementById("region-sub").textContent = `${localDate(meta.when)} · ${meta.era || ""}`;
document.getElementById("to-atlas").href = `/atlas.html?when=${dateSlug}`;
// Era switch: the same land in different years of the story.
const eras = document.getElementById("eras");
for (const d of index.dates) {
  const b = document.createElement("button");
  b.className = "era";
  b.setAttribute("aria-pressed", String(d.slug === dateSlug));
  const era = tName(d.era || "");
  b.innerHTML = `<b>${localDate(d.when)}</b><small>${era.split(":")[0].trim()}</small>`;
  b.title = era;
  b.onclick = () => {
    if (d.slug === dateSlug) return;
    const u = new URL(location.href);
    u.searchParams.set("when", d.slug);
    const c = window.ardacarta?.camera, t = window.ardacarta?.controls?.target;
    if (c && t) u.searchParams.set("view", [c.position.x, c.position.y, c.position.z, t.x, t.y, t.z].map((v) => v.toFixed(0)).join(","));
    document.getElementById("loading").classList.remove("done");
    setTimeout(() => (location.href = u.href), 350);
  };
  eras.append(b);
}

const kit = await loadGroundKit();
const patches = patchSpecs(region);
scene.add(buildTerrain(region, patchHoles(patches), kit));
scene.add(buildPatches(region, patches, kit));

// ------------------------------------------------------------- sky & sun
const sky = new SkyMesh();
sky.scale.setScalar(450000);
sky.material.fog = false;   // the sky is the backdrop, not something seen through haze
sky.turbidity.value = 2.6;
sky.rayleigh.value = 1.15;
sky.mieCoefficient.value = 0.004;
sky.mieDirectionalG.value = 0.86;
sky.cloudCoverage.value = 0.32;
sky.cloudDensity.value = 0.45;
scene.add(sky);

const sun = new THREE.DirectionalLight(0xfff0dc, 3.2);
sun.castShadow = true;
// Cascaded shadows: crisp tree and building shadows near the camera, mountain shadows far away.
sun.shadow.mapSize.set(2048, 2048);
sun.shadow.bias = -0.0002;
sun.shadow.normalBias = 1.5;
const csm = new CSMShadowNode(sun, { cascades: 4, maxFar: 40000, mode: "practical", lightMargin: 3000 });
csm.fade = true;
sun.shadow.shadowNode = csm;
scene.add(sun, sun.target);
const hemi = new THREE.HemisphereLight(0xbcd2ea, 0x4b4a36, 0.9);
scene.add(hemi);
scene.fog = new THREE.FogExp2(0xb7c4d0, 0.0000105);

const water = buildWater(region, new THREE.Vector3(0, 1, 0));
scene.add(water.group);

const sunDir = new THREE.Vector3();
const warm = new THREE.Color(0xffb46b), noon = new THREE.Color(0xfff3e2);
const hazeDay = new THREE.Color(0xb7c4d0), hazeDusk = new THREE.Color(0xd9a57e), hazeNight = new THREE.Color(0x1b2533);
function setTimeOfDay(hours) {
  const lat = THREE.MathUtils.degToRad(LATITUDE), dec = THREE.MathUtils.degToRad(DECLINATION);
  const H = THREE.MathUtils.degToRad((hours - 12) * 15);
  const el = Math.asin(Math.sin(lat) * Math.sin(dec) + Math.cos(lat) * Math.cos(dec) * Math.cos(H));
  let az = Math.atan2(Math.sin(H), Math.cos(H) * Math.sin(lat) - Math.tan(dec) * Math.cos(lat)) + Math.PI; // from north, clockwise
  sunDir.set(Math.sin(az) * Math.cos(el), Math.sin(el), -Math.cos(az) * Math.cos(el)).normalize();
  sky.sunPosition.value.copy(sunDir);
  sun.position.copy(sunDir).multiplyScalar(150000);
  sun.target.position.set(0, 0, 0);
  const e = Math.max(sunDir.y, 0);
  sun.intensity = 3.4 * THREE.MathUtils.smoothstep(e, 0.0, 0.12);
  sun.color.copy(warm).lerp(noon, THREE.MathUtils.smoothstep(e, 0.03, 0.45));
  hemi.intensity = 0.25 + 0.75 * THREE.MathUtils.smoothstep(e, -0.05, 0.3);
  // Simple auto-exposure: like a camera (or an eye), open up as the light fades.
  renderer.toneMappingExposure = 0.85 * (1 + 2.6 * (1 - THREE.MathUtils.smoothstep(sunDir.y, -0.06, 0.18)));
  const haze = hazeDusk.clone().lerp(hazeDay, THREE.MathUtils.smoothstep(e, 0.04, 0.35));
  scene.fog.color.copy(hazeNight.clone().lerp(haze, THREE.MathUtils.smoothstep(sunDir.y, -0.08, 0.06)));
  for (const w of water.lakes) w.sunDirection.value.copy(sunDir);
  const hh = Math.floor(hours), mm = Math.round((hours - hh) * 60);
  document.getElementById("sun-time").textContent = `${String(hh).padStart(2, "0")}:${String(mm).padStart(2, "0")}`;
}
const sunInput = document.getElementById("sun");
sunInput.oninput = () => setTimeOfDay(parseFloat(sunInput.value));
setTimeOfDay(parseFloat(sunInput.value));

// --------------------------------------------------------------- camera
const controls = new MapControls(camera, canvas);
controls.enableDamping = true;
controls.dampingFactor = 0.08;
controls.maxPolarAngle = THREE.MathUtils.degToRad(89);
controls.minDistance = 18;
controls.maxDistance = 120000;
controls.zoomSpeed = 1.2;

function placeCamera(target, distance, pitchDeg, headingDeg) {
  const p = THREE.MathUtils.degToRad(pitchDeg), hd = THREE.MathUtils.degToRad(headingDeg);
  controls.target.copy(target);
  camera.position.set(
    target.x + Math.sin(hd) * Math.cos(p) * distance,
    target.y + Math.sin(p) * distance,
    target.z - Math.cos(hd) * Math.cos(p) * distance,
  );
  controls.update();
}
const cam = meta.camera || {};
const startPlace = meta.places.find((p) => p.id === cam.target_place) || meta.places[0];
const startTarget = new THREE.Vector3(startPlace?.x ?? 0, 0, startPlace?.z ?? 0);
startTarget.y = region.heightAt(startTarget.x, startTarget.z);
placeCamera(startTarget, cam.distance_m || 25000, cam.pitch_deg || 25, cam.heading_deg || 200);
const view = params.get("view")?.split(",").map(Number);
if (view?.length === 6) { camera.position.set(view[0], view[1], view[2]); controls.target.set(view[3], view[4], view[5]); controls.update(); }

// Smooth fly-to when a place is picked.
let flight = null;
function flyTo(pl) {
  const to = new THREE.Vector3(pl.x, region.heightAt(pl.x, pl.z), pl.z);
  const dir = camera.position.clone().sub(controls.target).normalize();
  const dist = THREE.MathUtils.clamp(camera.position.distanceTo(controls.target) * 0.45, 2500, 9000);
  flight = {
    t0: performance.now(), dur: 2200,
    fromT: controls.target.clone(), toT: to,
    fromP: camera.position.clone(), toP: to.clone().add(dir.multiplyScalar(dist)).setY(to.y + dist * 0.42),
  };
}

// ------------------------------------------------------------- forest, labels
const [vegetation, structures] = await Promise.all([buildVegetation(region), buildStructures(region)]);
scene.add(vegetation.group, structures.group);
const grass = buildGrass(region, patchHoles(patches));
scene.add(grass.mesh);
const labels = buildLabels(region, (pl) => { showPlace(pl); flyTo(pl); });

// ------------------------------------------------------------- post-processing
const pipeline = new THREE.RenderPipeline(renderer);
const scenePass = pass(scene, camera, { samples: 4 });
const beauty = scenePass.getTextureNode("output");
pipeline.outputNode = beauty.add(bloom(beauty, 0.18, 0.35, 0.92));

// ------------------------------------------------------------------- loop
addEventListener("resize", () => {
  camera.aspect = innerWidth / innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(innerWidth, innerHeight);
  if (csm.camera) csm.updateFrustums();   // the cascades exist only after the first shadow render
});

const ease = (t) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);
renderer.setAnimationLoop(() => {
  if (flight) {
    const t = Math.min((performance.now() - flight.t0) / flight.dur, 1), k = ease(t);
    controls.target.lerpVectors(flight.fromT, flight.toT, k);
    camera.position.lerpVectors(flight.fromP, flight.toP, k);
    if (t >= 1) flight = null;
  }
  controls.update();
  // Never go underground.
  const ground = region.heightAt(camera.position.x, camera.position.z);
  if (camera.position.y < ground + 2.5) camera.position.y = ground + 2.5;
  vegetation.update(camera);
  grass.update(camera);
  labels.update(camera, innerWidth, innerHeight);
  pipeline.render();
});

document.getElementById("loading").classList.add("done");
window.ardacarta = { scene, camera, controls, region, renderer, setTimeOfDay, vegetation, structures, grass };
