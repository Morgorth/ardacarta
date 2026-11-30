// ArdaMap atlas: an AAA-style campaign map of an age, in three.js (WebGPU).
// Far out it is a parchment map; zooming in, it becomes a living 3D world.
import "@fontsource/cinzel/600.css";
import "@fontsource/cinzel/700.css";
import "@fontsource/im-fell-english/400.css";
import "@fontsource/im-fell-english/400-italic.css";
import "@fontsource/im-fell-english-sc/400.css";
import "./atlas.css";
import * as THREE from "three/webgpu";
import { MapControls } from "three/addons/controls/MapControls.js";
import { SkyMesh } from "three/addons/objects/SkyMesh.js";
import { CSMShadowNode } from "three/addons/csm/CSMShadowNode.js";
import { loadAtlas, tex } from "./data.js";
import { terrainSampler, buildTerrain, terrainUniforms } from "./terrain-cdlod.js";
import { groundMaterial, groundUniforms, loadTextureSets } from "./ground-material.js";
import { buildOcean, oceanUniforms } from "./ocean.js";
import { buildClouds, cloudUniforms } from "./clouds.js";
import { buildForest } from "./forest.js";
import { buildSettlements } from "./settlements.js";
import { buildHills } from "./hills.js";
import { placePriority as priority } from "./heroes.js";
import { buildRoads, roadUniforms } from "./roads.js";
import { buildEffects } from "./effects.js";
import { buildJourneys, journeyUniforms } from "./journeys.js";
import { loadHeroCatalog, heroPads, clearings, riverCuts } from "./heroes.js";
import { buildRivers, riverUniforms } from "./rivers.js";
import { buildPost, postUniforms } from "./post.js";
import { mapUniforms } from "./map-material.js";
import { showPlace } from "../labels.js";

const params = new URLSearchParams(location.search);
const ATLAS = params.get("atlas") || "third-age";
const index = await fetch(`/atlas/${ATLAS}/index.json`).then((r) => r.json());
const slug = params.get("when") || index.dates.find((d) => d.when === index.default)?.slug || index.dates[0].slug;
const loadingEl = document.getElementById("loading");

const heroCatalog = await loadHeroCatalog();
const atlas = await loadAtlas(ATLAS, slug, (meta) => heroPads(meta.places, heroCatalog));
const { meta } = atlas;
{ const lo = meta.places.find((p) => p.id === "place/lothlorien"); if (lo) groundUniforms.lorien.value.set(lo.x, lo.z); }
document.getElementById("atlas-title").textContent = meta.label.replace(/ of Middle-earth$/, "");
document.getElementById("atlas-sub").textContent = `of Middle-earth · Third Age ${meta.when.replace("TA ", "")}`;
const seals = document.getElementById("eras");
for (const d of index.dates) {
  const b = document.createElement("button");
  b.className = "seal";
  b.setAttribute("aria-pressed", String(d.slug === slug));
  b.innerHTML = `<b>${d.when}</b><small>${d.era}</small>`;
  b.onclick = () => {
    if (d.slug === slug) return;
    const u = new URL(location.href);
    u.searchParams.set("when", d.slug);
    const c = camera.position, t = controls.target;
    u.searchParams.set("view", [c.x, c.y, c.z, t.x, t.y, t.z].map((v) => v.toFixed(1)).join(","));
    location.href = u.href;
  };
  seals.append(b);
}

// --------------------------------------------------------------- renderer
const canvas = document.getElementById("view");
// The ground shader blends many texture sets: ask the GPU for more texture slots than the
// WebGPU default of 16 (most desktop GPUs allow 48+). TODO: texture arrays for small GPUs.
const adapter = await navigator.gpu?.requestAdapter();
const maxTex = adapter?.limits?.maxSampledTexturesPerShaderStage ?? 16;
const renderer = new THREE.WebGPURenderer({
  canvas, antialias: false, logarithmicDepthBuffer: true,
  requiredLimits: { maxSampledTexturesPerShaderStage: Math.min(maxTex, 64) },
});
renderer.setPixelRatio(Math.min(devicePixelRatio, 1.5));
renderer.setSize(innerWidth, innerHeight);
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 0.82;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFShadowMap;
await renderer.init();
const scene = new THREE.Scene();
const PAPER = new THREE.Color(0xefe2c4);
const camera = new THREE.PerspectiveCamera(34, innerWidth / innerHeight, 0.5, 30000);

// ------------------------------------------------------------- sky, light
const SUN = new THREE.Vector3(-0.42, 0.62, -0.66).normalize();      // afternoon light from the north-west-ish
const sky = new SkyMesh();
sky.scale.setScalar(25000);
sky.material.fog = false;
sky.turbidity.value = 3.2; sky.rayleigh.value = 1.3; sky.mieCoefficient.value = 0.004; sky.mieDirectionalG.value = 0.85;
sky.cloudCoverage.value = 0.25;
sky.sunPosition.value.copy(SUN);
scene.add(sky);
const pmrem = new THREE.PMREMGenerator(renderer);
const envScene = new THREE.Scene();
const envSky = new SkyMesh();
envSky.scale.setScalar(100);
envSky.turbidity.value = 3.2; envSky.rayleigh.value = 1.3; envSky.sunPosition.value.copy(SUN);
envScene.add(envSky);
scene.environment = pmrem.fromScene(envScene).texture;
scene.environmentIntensity = 0.45;

const sun = new THREE.DirectionalLight(0xffeed8, 3.6);
sun.position.copy(SUN).multiplyScalar(2000);
sun.castShadow = true;
sun.shadow.mapSize.set(2048, 2048);
sun.shadow.bias = -0.0003;
sun.shadow.normalBias = 0.02;
const csm = new CSMShadowNode(sun, { cascades: 3, maxFar: 1600, mode: "practical", lightMargin: 120 });
csm.fade = true;
sun.shadow.shadowNode = csm;
scene.add(sun, sun.target);
scene.add(new THREE.HemisphereLight(0xc8daf0, 0x6b5e45, 0.35));
mapUniforms.sun.value.set(-0.55, 0.62, -0.55).normalize();
cloudUniforms.sun.value.copy(SUN);
scene.fog = new THREE.FogExp2(0xbfcbd6, 0.00016);

// ---------------------------------------------------------------- world
const sets = await loadTextureSets();
const sampler = terrainSampler(atlas);
const clouds = buildClouds();
const terrain = buildTerrain(atlas, groundMaterial(atlas, sampler, sets, clouds), sampler);
scene.add(terrain.mesh, buildOcean(atlas, clouds, sampler), clouds.group, buildRivers(atlas, riverCuts(meta.places, heroCatalog)), buildRoads(atlas));
// The date shown, in years since the First Age began (FA 1 = 1, SA 1 = 591, TA 1 = 4032, FoA 1 = 7053).
const ERA_START = { FA: 1, SA: 591, TA: 4032, FoA: 7053 };
const [eraKey, eraYear] = String(meta.when).split(" ");
const ys = (ERA_START[eraKey] ?? 4032) + Number(eraYear) - 1;
const effects = buildEffects(atlas, ys);
scene.add(effects.group);
// Guided journeys: fly to each stop's miniature, arcing high over long distances.
const journeys = buildJourneys(atlas, { goTo: (pl, arrived) => {
  const c = closeUp(pl);
  const hop = Math.hypot(c.pl.x - controls.target.x, c.pl.z - controls.target.z);
  flyTo(c.pl.x, c.pl.z, c.dist, THREE.MathUtils.clamp(2000 + hop * 6, 2400, 6500), arrived, 32, Math.min(700, hop * 0.45));
} });
scene.add(journeys.group);
const [forest, settlements] = await Promise.all([buildForest(atlas, clearings(atlas.meta.places, heroCatalog)), buildSettlements(atlas, heroCatalog)]);
scene.add(forest.group, settlements.group);
const hills = buildHills(atlas);
scene.add(hills.group);

// Portals to detailed 3D regions: a golden frame on the map (only close in: from afar it
// would be a stray line across the land).
const portalFrames = [];
for (const pt of meta.portals) {
  const [[x0, z0], [x1, z1]] = pt.bounds;
  const pts = [];
  const corners = [[x0, z0], [x1, z0], [x1, z1], [x0, z1], [x0, z0]];
  for (let i = 0; i < 4; i++) for (let k = 0; k <= 40; k++) {
    const x = corners[i][0] + (corners[i + 1][0] - corners[i][0]) * k / 40;
    const z = corners[i][1] + (corners[i + 1][1] - corners[i][1]) * k / 40;
    pts.push(new THREE.Vector3(x, atlas.heightAt(x, z) + 0.6, z));
  }
  const frame = new THREE.Line(new THREE.BufferGeometry().setFromPoints(pts), new THREE.LineBasicNodeMaterial({ color: 0xe0b04a }));
  portalFrames.push(frame);
  scene.add(frame);
}

// ------------------------------------------------------------------ camera
const controls = new MapControls(camera, canvas);
controls.enableDamping = true;
controls.dampingFactor = 0.09;
controls.minDistance = 7;      // close enough to see Bag End's door
controls.maxDistance = 4200;
controls.maxPolarAngle = THREE.MathUtils.degToRad(78);
controls.zoomSpeed = 1.25;
const start = meta.places.find((p) => p.id === "place/mirkwood") || { x: 0, z: 0 };
controls.target.set(start.x - 330, 0, start.z + 330);
camera.position.set(start.x - 330, 1400, start.z + 330 + 1250);     // ~42 degrees from straight down
const view = params.get("view")?.split(",").map(Number);
if (view?.length === 6) { camera.position.set(view[0], view[1], view[2]); controls.target.set(view[3], view[4], view[5]); }
controls.update();

// ------------------------------------------------------------------ labels
const ICONS = {
  city: '<path d="M3 15V7l2-2 2 2V4l3-3 3 3v3l2-2 2 2v8z" fill="#8c2f1c" stroke="#3b2a1a" stroke-width="1"/>',
  town: '<path d="M3 15V8l5-5 5 5v7z" fill="#a0522d" stroke="#3b2a1a" stroke-width="1"/>',
  village: '<circle cx="8" cy="9" r="3.6" fill="#b5763a" stroke="#3b2a1a" stroke-width="1"/>',
  dwelling: '<path d="M4 14V9l4-4 4 4v5z" fill="#b5763a" stroke="#3b2a1a" stroke-width="1"/>',
  fortress: '<path d="M5 15V4h1.5v2H8V4h1.5v2H11V4h1.5v11z" fill="#4a4038" stroke="#2b1e12" stroke-width="1"/>',
  delving: '<path d="M1 15L8 2l7 13z" fill="#7a6a58" stroke="#2b1e12" stroke-width="1"/><path d="M6 15v-3a2 2 0 0 1 4 0v3z" fill="#2b1e12"/>',
  haven: '<path d="M8 2v11M4 10c0 3 8 3 8 0M5 5h6" stroke="#2d5566" stroke-width="1.8" fill="none"/>',
  ruin: '<path d="M4 15V7h2v8M7 15V5h2v10M10 15V9h2v6" fill="#8a7b68" stroke="#3b2a1a" stroke-width="0.8"/>',
  peak: '<path d="M1 14L7 3l3 5 2-3 3 9z" fill="#9b8f7c" stroke="#2b1e12" stroke-width="1"/>',
  landmark: '<path d="M8 1l2 5h5l-4 3 1.6 5L8 11l-4.6 3L5 9 1 6h5z" fill="#c99a3c" stroke="#3b2a1a" stroke-width="0.8"/>',
  crossing: '<path d="M2 10q6-7 12 0" stroke="#3b2a1a" stroke-width="2" fill="none"/>',
  pass: '<path d="M2 13l4-8 2 4 2-4 4 8" stroke="#3b2a1a" stroke-width="1.6" fill="none"/>',
};
const labelRoot = document.getElementById("labels");
const portalAt = Object.fromEntries(meta.portals.map((pt) => [pt.anchor, pt]));
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const svg = (type) => `<svg viewBox="0 0 16 16">${ICONS[type] || ICONS.village}</svg>`;
const labels = meta.places.map((pl) => {
  const el = document.createElement("div");
  const area = ["realm", "range", "forest", "water"].includes(pl.type);
  el.className = `al ${area ? pl.type : "place"}${pl.featured ? " featured" : ""}`;
  // (Places with a real-scale region keep their "Explore in 3D" button in the place panel;
  // on the map they read like any other place: a click flies in to the miniature.)
  el.innerHTML = area ? esc(pl.label) : `${svg(pl.type)}<span>${esc(pl.label)}</span>`;
  if (portalAt[pl.id]) el.classList.add("featured");
  el.onclick = () => openPlace(pl);
  labelRoot.append(el);
  const rank = portalAt[pl.id] ? 0 : pl.type === "realm" ? 1 : pl.featured ? 2 : area ? 3 : 4;
  return { pl, el, area, rank, pri: priority(pl), pos: new THREE.Vector3(pl.x, atlas.heightAt(pl.x, pl.z) + (area ? 8 : 4), pl.z) };
});
// River names, written along the water as on the old maps (rivers of any length).
for (const r of meta.rivers || []) {
  const pts = r.points.filter(([x, z]) => Math.abs(x) < atlas.sizeX / 2 - 5 && Math.abs(z) < atlas.sizeZ / 2 - 5);
  if (pts.length < 2 || !r.name) continue;
  const seg = [];
  let total = 0;
  for (let i = 1; i < pts.length; i++) { const d = Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]); seg.push(d); total += d; }
  if (total < 60) continue;
  const name = r.name.split(",")[0].replace(/\s*\(.*\)/, "");          // "Anduin", "Brandywine"
  // One name for a river, several along a great one (about every 350 km).
  // A river with two names along its course ("Hoarwell and Greyflood") gets each in turn, source first.
  const parts = name.split(" and ");
  const n = Math.max(parts.length, Math.round(total / 350));
  for (let k = 0; k < n; k++) {
    let left = total * (n === 1 ? 0.42 : (k + 0.5) / n), i = 0;
    while (i < seg.length - 1 && left > seg[i]) { left -= seg[i]; i++; }
    const t = Math.min(1, left / seg[i]);
    const x = pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t, z = pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t;
    const el = document.createElement("div");
    el.className = "al water river";
    el.textContent = parts[Math.min(parts.length - 1, Math.floor(k * parts.length / n))];
    el.onclick = () => flyTo(x, z, Math.min(camera.position.distanceTo(controls.target), 300));
    labelRoot.append(el);
    labels.push({ pl: { id: `${r.id}#${k}`, label: name, type: "water" }, el, area: true, rank: 3, pri: 200 - total / 100, pos: new THREE.Vector3(x, atlas.heightAt(x, z) + 6, z) });
  }
}
// Named lands, woods, hills and peaks with no place of their own (meta.areas): written lightly
// across the land, the larger ones from further out.
for (const a of meta.areas || []) {
  const peak = a.kind === "peak";
  const el = document.createElement("div");
  el.className = peak ? "al place" : `al land k-${a.kind}`;
  el.innerHTML = peak ? `${svg("peak")}<span>${esc(a.label)}</span>` : esc(a.label);
  el.onclick = () => flyTo(a.x, a.z, Math.min(camera.position.distanceTo(controls.target), Math.max(140, a.size_km * 2.5)));
  labelRoot.append(el);
  labels.push({ pl: { id: a.id, label: a.label, type: peak ? "peak" : "land" }, el, area: !peak, rank: peak ? 4 : 3,
    pri: 300 - a.size_km / 10, maxDist: peak ? 700 : 300 + a.size_km * 14,
    pos: new THREE.Vector3(a.x, atlas.heightAt(a.x, a.z) + 6, a.z) });
}
labels.sort((a, b) => a.rank - b.rank || a.pri - b.pri);

const v = new THREE.Vector3();
/** Is the label hidden behind the land? March the sight line against the heightmap. */
function behindLand(pos) {
  const c = camera.position, n = 14;
  for (let i = 1; i < n; i++) {
    const t = i / n, x = c.x + (pos.x - c.x) * t, y = c.y + (pos.y - c.y) * t, z = c.z + (pos.z - c.z) * t;
    if (atlas.heightAt(x, z) > y + 0.3) return true;
  }
  return false;
}
function updateLabels(dist, kmPerPx) {
  const placed = [];
  for (const L of labels) {
    v.copy(L.pos).project(camera);
    const sx = (v.x * 0.5 + 0.5) * innerWidth;
    let sy = (-v.y * 0.5 + 0.5) * innerHeight;
    let show = v.z < 1 && Math.abs(v.x) < 1.05 && Math.abs(v.y) < 1.05 && (
      L.rank <= 1 ? dist > 100 : L.rank === 2 ? dist < 3200 : L.rank === 3 ? dist < 2600 : dist < 1700);
    if (L.maxDist && dist > L.maxDist) show = false;
    // Close in, name what is near the view, not places far off behind the mountains.
    if (show && L.rank > 0 && dist < 400) {
      show = camera.position.distanceTo(L.pos) < dist * (L.area ? 4 : 5) + 60 && (L.area || !behindLand(L.pos));
    }
    if (!show) { L.el.style.display = "none"; continue; }
    const size = L.pl.type === "realm" ? THREE.MathUtils.clamp(28000 / dist, 14, 30)
      : L.pl.type === "land" ? THREE.MathUtils.clamp(12000 / dist, 11, 16)
      : L.area ? THREE.MathUtils.clamp(16000 / dist, 12, 20) : null;
    if (size) L.el.style.fontSize = `${size}px`;
    // From afar a place with a landmark piece is named just below the piece (no sign on top of it).
    const pc = !L.area && settlements.pieceFor(L.pl.id);
    const under = !!(pc && pc.f > 1.05);
    L.el.classList.toggle("below", under);
    let pieceBox = null;
    if (under) {
      const r = (pc.R0 * pc.f) / kmPerPx;
      pieceBox = [sx, sy - r * 0.35, r * 0.8, r * 0.55];
      sy += r * 0.5 + 6;
    }
    const w = (L.el.offsetWidth || 90) / 2 + 6, h = (L.el.offsetHeight || 18) / 2 + 3;
    // A place's name sits right of its sign; if that is taken, try the left, as map-makers do.
    const hits = (x) => placed.some((b) => Math.abs(b[0] - x) < b[2] + w && Math.abs(b[1] - sy) < b[3] + h);
    let cx = L.area || L.rank === 0 || under ? sx : sx - 9 + w, left = false;
    if (L.rank > 0 && hits(cx)) {
      if (L.area || under || hits(sx + 9 - w)) { L.el.style.display = "none"; continue; }
      cx = sx + 9 - w; left = true;
    }
    if (!L.area) L.el.classList.toggle("left", left);
    placed.push([cx, sy, w, h]);
    if (pieceBox) placed.push(pieceBox);
    L.el.style.display = "";
    L.el.style.left = `${sx}px`;
    L.el.style.top = `${sy}px`;
  }
}

// ------------------------------------------------------------ place panel
// Where a click on a place takes the camera: close enough to see its miniature.
const FRAME_AT = { "place/erebor": "place/front-gate", "place/moria": "place/west-gate" };
function closeUp(pl) {
  if (["realm", "range", "forest", "water"].includes(pl.type)) return { pl, dist: Math.min(camera.position.distanceTo(controls.target), 420) };
  const at = meta.places.find((p) => p.id === FRAME_AT[pl.id]) || pl;
  const hero = heroCatalog.heroFor[at.id];
  const R = hero ? Math.max(...(heroCatalog.byId[hero].size_m || [400, 400])) / 2 * 0.018 : 3;
  return { pl: at, dist: THREE.MathUtils.clamp(R * 3.6, 16, 75) * (FRAME_AT[pl.id] ? 1.8 : 1) };
}
async function openPlace(pl) {
  await showPlace(pl);
  const pt = portalAt[pl.id];
  if (pt) {
    // The real-scale region stays available, but the atlas close-up is the main view.
    const btn = document.createElement("button");
    btn.className = "enter";
    btn.textContent = "Explore in 3D ▸";
    btn.onclick = () => dive(pt);
    document.getElementById("panel-body").querySelector("h2").after(btn);
  }
  const c = closeUp(pl);
  flyTo(c.pl.x, c.pl.z, c.dist, 2200, null, ["realm", "range", "forest", "water"].includes(pl.type) ? null : 32);
}
let flight = null;
/** Fly the view to (x, z) at `dist`; with `pitch` (degrees) keep the heading but settle at that tilt. */
function flyTo(x, z, dist, dur = 1800, then, pitch = null, arc = 0) {
  let dir = camera.position.clone().sub(controls.target).normalize();
  if (pitch !== null) {
    const h = Math.atan2(dir.x, dir.z), pr = THREE.MathUtils.degToRad(pitch);
    dir = new THREE.Vector3(Math.sin(h) * Math.cos(pr), Math.sin(pr), Math.cos(h) * Math.cos(pr));
  }
  const to = new THREE.Vector3(x, atlas.heightAt(x, z), z);
  flight = { t0: performance.now(), dur, fromT: controls.target.clone(), toT: to,
    fromP: camera.position.clone(), toP: to.clone().add(dir.multiplyScalar(dist)), then, arc };
}
function dive(pt) {
  flyTo(pt.x, pt.z, 35, 2600, () => {
    loadingEl.textContent = `Descending to ${pt.label}…`;
    loadingEl.classList.remove("done");
    setTimeout(() => { location.href = `/index.html?region=${pt.region}&when=${pt.when_slug}`; }, 700);
  });
}

// ------------------------------------------------------------ compass/scale
const rose = document.getElementById("compass-rose");
const bar = document.getElementById("scale-bar"), barLabel = document.getElementById("scale-label");
function updateHud(dist) {
  const d = camera.position.clone().sub(controls.target);
  rose.setAttribute("transform", `rotate(${THREE.MathUtils.radToDeg(Math.atan2(d.x, d.z)).toFixed(1)})`);
  const kmPerPx = (2 * dist * Math.tan(THREE.MathUtils.degToRad(camera.fov / 2))) / innerHeight;
  const leagueKm = 4.828;
  const leagues = [1, 2, 5, 10, 20, 50, 100, 200, 500].find((l) => (l * leagueKm) / kmPerPx > 90) || 500;
  bar.style.width = `${(leagues * leagueKm) / kmPerPx}px`;
  barLabel.textContent = `${leagues} league${leagues > 1 ? "s" : ""}`;
}

// ------------------------------------------------------------------- loop
const pipeline = buildPost(renderer, scene, camera);
addEventListener("resize", () => {
  camera.aspect = innerWidth / innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(innerWidth, innerHeight);
  if (csm.camera) csm.updateFrustums();   // the cascades exist only after the first shadow render
});
const ease = (x) => (x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2);
const skyCol = new THREE.Color(0xbfcbd6);
renderer.setAnimationLoop(() => {
  if (flight) {
    const k = Math.min((performance.now() - flight.t0) / flight.dur, 1), e = ease(k);
    controls.target.lerpVectors(flight.fromT, flight.toT, e);
    camera.position.lerpVectors(flight.fromP, flight.toP, e);
    camera.position.y += (flight.arc || 0) * Math.sin(Math.PI * e);
    if (k >= 1) { const then = flight.then; flight = null; then?.(); }
  }
  // Like a globe app: close in the camera may tilt towards the horizon; zoomed out it looks
  // more and more straight down, so the far view is never haze, sky or the map's edge.
  const d0 = camera.position.distanceTo(controls.target);
  const S = THREE.MathUtils.smoothstep;
  // (two stages: ~42 degrees over the whole land, so trees, towers and peaks keep their
  // silhouettes; nearly straight down only when the parchment sheet takes over)
  controls.maxPolarAngle = THREE.MathUtils.degToRad(78 - 36 * S(d0, 350, 2200) - 26 * S(d0, 2600, 3300));
  // Keep the view over the map (camera and target move together, so the view doesn't swivel).
  const tx = THREE.MathUtils.clamp(controls.target.x, -atlas.sizeX * 0.46, atlas.sizeX * 0.46) - controls.target.x;
  const tz = THREE.MathUtils.clamp(controls.target.z, -atlas.sizeZ * 0.46, atlas.sizeZ * 0.46) - controls.target.z;
  if (tx || tz) { controls.target.x += tx; controls.target.z += tz; camera.position.x += tx; camera.position.z += tz; }
  controls.update();
  // Never inside the land: stay a little above the ground under the camera.
  const floorY = atlas.heightAt(camera.position.x, camera.position.z) + 1.2;
  if (camera.position.y < floorY) camera.position.y = floorY;
  const dist = camera.position.distanceTo(controls.target);
  // Far out: the parchment map. Close in: the living world.
  const far = THREE.MathUtils.smoothstep(dist, 2750, 3350);
  groundUniforms.far.value = far;
  // Roads stay ~2.5 px wide however far out; parchment dashes keep their size on screen.
  const kmPerPx = 2 * dist * Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)) / innerHeight;
  roadUniforms.halfWidth.value = Math.max(0.16, kmPerPx * (1.3 + far * 0.6));
  roadUniforms.lift.value = Math.max(0.12, kmPerPx * 0.8);   // clear the detail relief close in
  journeyUniforms.halfWidth.value = Math.max(0.08, kmPerPx * 2.2);
  riverUniforms.px.value = kmPerPx;
  roadUniforms.dash.value = Math.max(1.5, kmPerPx * 14);
  cloudUniforms.fade.value = THREE.MathUtils.smoothstep(dist, 260, 700) * (1 - THREE.MathUtils.smoothstep(dist, 1100, 1900));
  cloudUniforms.focus.value.set(controls.target.x, controls.target.z);
  cloudUniforms.clearR.value = dist * 0.22;
  terrainUniforms.forestLift.value = 0.45 * THREE.MathUtils.smoothstep(dist, 220, 700);
  oceanUniforms.roughness.value = THREE.MathUtils.lerp(0.18, 0.5, THREE.MathUtils.smoothstep(dist, 300, 2200));
  postUniforms.tilt.value = (1 - THREE.MathUtils.smoothstep(dist, 300, 1400)) * 0.3;
  sky.visible = far < 0.95;
  scene.background = far > 0.5 ? PAPER : null;
  scene.fog.color.copy(skyCol).lerp(PAPER, far);
  // Haze is for looking across the land; looking down from high up the air is clear.
  scene.fog.density = 0.00016 * (1 - far) * THREE.MathUtils.lerp(1, 0.12, THREE.MathUtils.smoothstep(dist, 500, 2400));
  terrain.update(camera);
  forest.update(camera, far < 0.5, dist);
  hills.update(dist);
  for (const f of portalFrames) f.visible = dist < 160;
  if (far > 0.5) hills.group.visible = false;
  effects.group.visible = far < 0.3;
  // Smoke and flyers grow with the models, and keep growing from afar so Mount Doom's plume reads.
  effects.update(1 + 1.4 * THREE.MathUtils.smoothstep(dist, 150, 700) + Math.max(0, kmPerPx - 0.45) * 2.6);
  journeys.update();
  settlements.group.visible = far < 0.6;
  settlements.update(dist, kmPerPx);
  updateLabels(dist, kmPerPx);
  updateHud(dist);
  pipeline.render();
});
loadingEl.classList.add("done");
window.atlas = { scene, camera, controls, meta, atlas, terrain, forest, settlements, renderer, groundUniforms, cloudUniforms };
