// Ardacarta atlas: an AAA-style campaign map of an age, in three.js (WebGPU).
// Far out it is a parchment map; zooming in, it becomes a living 3D world.
import "@fontsource/cinzel/600.css";
import "@fontsource/cinzel/700.css";
import "@fontsource/im-fell-english/400.css";
import "@fontsource/im-fell-english/400-italic.css";
import "@fontsource/im-fell-english-sc/400.css";
import "./atlas.css";
import * as THREE from "three/webgpu";
import { note, watchDevice, showDiag } from "./diag.js";
import { MapControls } from "three/addons/controls/MapControls.js";
import { SkyMesh } from "three/addons/objects/SkyMesh.js";
import { CSMShadowNode } from "three/addons/csm/CSMShadowNode.js";
import { loadAtlas, tex } from "./data.js";
import { terrainSampler, buildTerrain, terrainUniforms } from "./terrain-cdlod.js";
import { groundMaterial, groundUniforms, loadTextureSets } from "./ground-material.js";
import { buildOcean, oceanUniforms } from "./ocean.js";
import { buildClouds, cloudUniforms } from "./clouds.js";
import { buildForest } from "./forest.js";
import { buildSettlements, facingOf, calmWaters, prefetchModels } from "./settlements.js";
import { buildHills } from "./hills.js";
import { placePriority as priority, heroScale, datedPlaces, yearsOf } from "./heroes.js";
import { buildRoads, roadUniforms } from "./roads.js";
import { buildEffects } from "./effects.js";
import { shine } from "./tree-shine.js";
import { buildWalls } from "./walls.js";
import { buildJourneys, journeyUniforms } from "./journeys.js";
import { buildBattles } from "./battles.js";
import { buildRealms, politicalTexture } from "./realms.js";
import { buildPeriod, periodPads } from "./period.js";
import { loadHeroCatalog, datedHeroes, heroPads, areaGround, rangeGround, placeLandforms, extraRoutes, extraPoints, clearings, riverCuts,
  snapToRivers, roadCuts } from "./heroes.js";
import { extraJourneys } from "./more-journeys.js";
import { buildRivers, riverUniforms } from "./rivers.js";
import { tarnTexture } from "./tarns.js";
import { waterUniforms } from "./water-look.js";
import { buildLakes } from "./lakes.js";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";
import { fitCoasts } from "./coasts.js";
import { computeNormals } from "./normals.js";
import { buildSeaRocks } from "./searocks.js";
import { buildPost, postUniforms } from "./post.js";
import { buildSteer } from "./steer.js";
import { mapUniforms } from "./map-material.js";
import { showPlace } from "../labels.js";
import { buildStarsOfVarda } from "./stars-of-varda.js";
import { buildStargazing } from "./stargazing.js";
import { buildShare, askShare, SHARE_ICON } from "./share.js";
import { buildPlay } from "./play/index.js";
import { buildSkyCycle, hourName, dateName, sunsetHour, latitudeAt, setFrameShift, setTreesLight, treeHourName, treeHours, treesLight, parseDate } from "./sky-cycle.js";
import { stopSky, storyWeather } from "./story-skies.js";
import { buildWeather, weatherName, weatherUniforms, setSnowGround } from "./weather.js";
import { buildSkyCompass, WEATHERS } from "./sky-compass.js";
import { buildNightLights } from "./night-lights.js";
import { buildSounds } from "./sounds.js";
import { buildMusic } from "./music.js";
import { buildFireflies } from "./fireflies.js";
import { buildCreatures } from "./creatures.js";
import { effectUniforms } from "./effects.js";
import { lap, lapsLine } from "./timing.js";
import { quality as Q, tier, TIER_NAMES, chooseTier, autoTier, weatherOn, keepWeather } from "./quality.js";
import { step, breathe, finish, message, download, caption, musicHint } from "./progress.js";
import { setDownloadTracker } from "../packed.js";
import { loadLang, translateMeta, t, tName, FR, LANG, setLang } from "../i18n.js";
loadLang();                  // (the page's own HTML in its language; the dictionaries are loaded by then)

// The opening screen counts the bytes of the big files as they arrive (progress.js).
setDownloadTracker(download);
step("fetch");
// The Music of the Ainur as the map opens (music.js), its story told under "Eä" on the opening screen.
const music = buildMusic({ onCaption: caption, onHint: musicHint });

const params = new URLSearchParams(location.search);
// (start-up timing: one line in the console when the map opens, to keep the opening fast)
const ATLAS = params.get("atlas") || "third-age";
// Every age's atlas, oldest first. They share the Arda Grid, so the seals can cross between them.
const ATLASES = ["years-of-the-trees", "first-age", "second-age", "third-age", "all-ages"];
const indexes = (await Promise.all(ATLASES.map((id) => fetch(`/atlas/${id}/index.json`)
  .then((r) => (r.ok ? r.json() : null)).catch(() => null)))).filter(Boolean);
const index = indexes.find((ix) => ix.id === ATLAS) ?? await fetch(`/atlas/${ATLAS}/index.json`).then((r) => r.json());
// (latitudes, and so the climate's seasons, the sea ice and the trees' kinds, are anchored in the Third Age's frame)
{
  const third = indexes.find((ix) => ix.id === "third-age");
  if (index.id !== "third-age" && third?.origin_km && index.origin_km) setFrameShift(third.origin_km[1] - index.origin_km[1]);
}
const slug = params.get("when") || index.dates.find((d) => d.when === index.default)?.slug || index.dates[0].slug;

const heroCatalog = await loadHeroCatalog();
datedHeroes(heroCatalog, index.dates.find((d) => d.slug === slug)?.when);
lap("hero catalog", true);
// The miniatures and the ground's texture sets download alongside the terrain, not after it.
const setsReady = loadTextureSets(download, Q.setSize);
let pads = [];
const atlas = await loadAtlas(ATLAS, slug, (meta) => {
  // (a place in the margin, where the edge of the sheet has gone to parchment, is not on this map: Dunharrow on the Second Age's)
  const inset = (p) => 0.5 - Math.max(Math.abs(p.x) / meta.size_km[0], Math.abs(p.z) / meta.size_km[1]);
  meta.places = meta.places.filter((p) => inset(p) > 0.01);
  if (meta.when === "ALL") datedPlaces(heroCatalog, meta.places);     // (all the Ages: each place's piece at its own date)
  snapToRivers(meta, heroCatalog);
  extraRoutes(meta, heroCatalog);
  extraPoints(meta, heroCatalog);
  extraJourneys(meta);
  return (pads = [...heroPads(meta.places, heroCatalog, meta), ...areaGround(meta.areas), ...rangeGround(meta.places),
    ...placeLandforms(meta.places, meta.areas), ...periodPads(meta, heroCatalog)]);
}, { terrainStride: Q.terrainStep, halfMaps: Q.tier === "low", onMeta: (m) => prefetchModels(m, heroCatalog) });
// The land meets the sea where the map's coastline says (coasts.js), before anything is built on the heights.
lap("atlas loaded", true);
console.info(`[Ardacarta] coasts: ${fitCoasts(atlas, pads)} cells fitted`);
lap("coasts", true);
// Normals and curvature of the final heights, in workers while the rest is built (awaited before the first frame).
const normalsReady = computeNormals(atlas);
const { meta } = atlas;
translateMeta(meta);         // (in the page's language: the names, the journeys' words; i18n.js)
{ const lo = meta.places.find((p) => p.id === "place/lothlorien"); if (lo) groundUniforms.lorien.value.set(lo.x, lo.z); }
{ const rh = meta.places.find((p) => p.id === "place/caradhras"); if (rh) groundUniforms.redhorn.value.set(rh.x, rh.z, 10); }
// (in French the names come with their article, "les Terres de l'Ouest", "le Troisième Âge": a title starts with a
// capital, and the age before its year goes without its article, "Troisième Âge 2941")
const cap = (s) => (FR && s ? s[0].toUpperCase() + s.slice(1) : s);
const bare = (s) => (FR && s ? cap(s.replace(/^(?:le |la |les |l['’])/i, "")) : s);
const ageName = meta.age ?? tName("Third Age"), subName = meta.subtitle ?? tName("of Middle-earth");
document.getElementById("atlas-title").textContent = !FR ? meta.label.replace(/ of Middle-earth$/, "")
  : cap(meta.label.endsWith(` ${subName}`) ? meta.label.slice(0, -subName.length - 1) : meta.label.replace(/ de la Terre du Milieu$/, ""));
document.title = `Ardacarta · ${cap(meta.label)} · ${cap(ageName)}`;
const ALL_AGES = meta.when === "ALL";     // the map of all the Ages (data/reference/all-ages.json)
document.getElementById("atlas-sub").textContent = ALL_AGES ? `${meta.subtitle}`
  : `${subName} · ${bare(ageName)} ${meta.when.split(" ")[1]}`;
/** A date of the story, "TA 2941", as the seals write it (French: "T.A. 2941"). */
function whenName(when) {
  if (when === "ALL") return t("All Ages");
  const [era, year] = String(when).split(" ");
  switch (era) {
    case "YT": return t("YT {year}", { year });
    case "FA": return t("FA {year}", { year });
    case "SA": return t("SA {year}", { year });
    case "TA": return t("TA {year}", { year });
    case "FoA": return t("FoA {year}", { year });
    default: return when;
  }
}
// The page's language (i18n.js): FR | EN in the cartouche's bar; the page opens again in the other.
for (const b of document.querySelectorAll(".lang-switch button[data-lang]")) {
  b.setAttribute("aria-pressed", String(b.dataset.lang === LANG));
  b.onclick = () => { if (b.dataset.lang !== LANG) setLang(b.dataset.lang); };
}
const seals = document.getElementById("eras");
for (const ix of indexes.length ? indexes : [index]) {
  for (const d of ix.dates) {
    const here = ix.id === ATLAS && d.slug === slug;
    const b = document.createElement("button");
    b.className = "seal";
    b.setAttribute("aria-pressed", String(here));
    b.innerHTML = `<b>${whenName(d.when)}</b><small>${cap(tName(d.era))}</small>`;
    b.onclick = () => {
      if (here) return;
      const u = new URL(location.href);
      u.searchParams.set("when", d.slug);
      u.searchParams.set("atlas", ix.id);
      for (const k of ["place", "journey", "battle", "realms", "stop", "stars", "game", "from", "to", "kids", "film", "today"]) u.searchParams.delete(k);     // (a link's story, told: not again)
      // The same spot of Arda in the other atlas's frame (x east, z south, km from its centre).
      const o0 = index.origin_km, o1 = ix.origin_km;
      const dx = ix.id === ATLAS ? 0 : o0 && o1 ? o0[0] - o1[0] : null;
      const dz = ix.id === ATLAS ? 0 : o0 && o1 ? o1[1] - o0[1] : null;
      const c = camera.position, t = controls.target;
      if (dx === null) u.searchParams.delete("view");
      else u.searchParams.set("view", [c.x + dx, c.y, c.z + dz, t.x + dx, t.y, t.z + dz].map((v) => v.toFixed(1)).join(","));
      location.href = u.href;
    };
    seals.append(b);
  }
}

// --------------------------------------------------------------- renderer
const canvas = document.getElementById("view");
// The ground shader blends many texture sets: ask the GPU for more texture slots than the
// WebGPU default of 16 (most desktop GPUs allow 48+). TODO: texture arrays for small GPUs.
// (?nofeature=float32-filterable,...: a device without these features, as many phones' GPUs are)
if (params.get("nofeature") && typeof GPUAdapter !== "undefined") {
  const drop = new Set(params.get("nofeature").split(","));
  const rd = GPUAdapter.prototype.requestDevice;
  GPUAdapter.prototype.requestDevice = function (d = {}) {
    return rd.call(this, { ...d, requiredFeatures: [...(d.requiredFeatures || [])].filter((f) => !drop.has(f)) });
  };
}
const adapter = await navigator.gpu?.requestAdapter();
// (?maxtex=16 asks for what most phones allow, to see the map as they draw it)
const maxTex = Math.min(adapter?.limits?.maxSampledTexturesPerShaderStage ?? 16, Number(params.get("maxtex")) || Infinity);
const renderer = new THREE.WebGPURenderer({
  canvas, antialias: false, logarithmicDepthBuffer: true,
  requiredLimits: { maxSampledTexturesPerShaderStage: Math.min(maxTex, 64) },
  trackTimestamp: params.has("gputime"),           // dev: ?gputime measures GPU time per frame
  forceWebGL: params.has("webgl"),                 // (?webgl: three.js's WebGL 2 fallback, what a browser without WebGPU draws with)
});
renderer.setPixelRatio(Math.min(devicePixelRatio, Q.pixelRatio));
renderer.setSize(innerWidth, innerHeight);
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 0.82;
// (no sun shadows on the "low" tier: three more passes over the land and the pieces every frame; quality.js)
renderer.shadowMap.enabled = Q.shadows > 0;
renderer.shadowMap.type = THREE.PCFShadowMap;
await renderer.init();
lap("renderer init", true);
watchDevice(renderer);
// Leaving the page (another Age from the menu, a reload) lets go of the GPU at once. Left to the browser, the old
// page's device and its hundreds of MB were torn down while the next page opened: on the laptop its first frame came
// ~3 s later and its background shaders took ~6 s more (7 s against 1 s). A page shown again from the back/forward
// cache has no device left, and loads afresh.
addEventListener("pagehide", () => { try { renderer.backend.device?.destroy(); } catch { /* gone already */ } });
addEventListener("pageshow", (e) => { if (e.persisted) location.reload(); });
// Opaque materials flagged userData.plainShadow (the miniatures) cast a plain shadow: three.js otherwise wraps every
// material's colour graph into a shadow graph of its own (to read its alpha), one more shader build per material.
// Any other opaque material (no cut-out, no mask) casts its shape alone: the ground's shadow pass carried its whole
// colour graph, read only for an alpha that opaque ground never uses (a 176 KB shader, ~7 s to build on a laptop).
if (typeof renderer._getShadowNodes === "function") {
  const shadowNodes = renderer._getShadowNodes, PLAIN = Object.freeze({ colorNode: null, depthNode: null, positionNode: null });
  const shapes = new WeakMap();
  renderer._getShadowNodes = function (material) {
    if (material.userData?.plainShadow) return PLAIN;
    const cut = material.transparent || material.alphaTest > 0 || material.map?.isTexture || material.alphaMap
      || material.castShadowNode || material.maskShadowNode || material.maskNode || material.depthNode;
    if (cut) return shadowNodes.call(this, material);
    let s = shapes.get(material);
    if (!s || s.version !== material.version) {
      s = { version: material.version, colorNode: null, depthNode: null,
        positionNode: material.castShadowPositionNode ?? material.positionNode ?? null };
      shapes.set(material, s);
    }
    return s;
  };
}
const scene = new THREE.Scene();
const PAPER = new THREE.Color(0xefe2c4);
// (near plane 50 m: with the logarithmic depth buffer it costs no precision, and close in the
// tall landmark pieces are no longer cut by it)
const camera = new THREE.PerspectiveCamera(34, innerWidth / innerHeight, 0.05, 30000);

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
lap("pmrem", true);
scene.environmentIntensity = 0.45;

const sun = new THREE.DirectionalLight(0xffeed8, 3.6);
sun.position.copy(SUN).multiplyScalar(2000);
sun.castShadow = Q.shadows > 0;
sun.shadow.mapSize.set(Q.shadowSize, Q.shadowSize);
sun.shadow.bias = -0.0003;
sun.shadow.normalBias = 0.02;
const csm = Q.shadows > 0 ? new CSMShadowNode(sun, { cascades: Q.shadows, maxFar: 1600, mode: "practical", lightMargin: 120 }) : null;
if (csm) { csm.fade = true; sun.shadow.shadowNode = csm; }
scene.add(sun, sun.target);
const hemi = new THREE.HemisphereLight(0xc8daf0, 0x6b5e45, 0.35);
scene.add(hemi);
mapUniforms.sun.value.set(-0.55, 0.62, -0.55).normalize();
cloudUniforms.sun.value.copy(SUN);
scene.fog = new THREE.FogExp2(0xbfcbd6, 0.00016);
// The hours of the day and the weather (sky-cycle.js, weather.js): ?hour=21.5 starts at that hour, ?pause holds it,
// ?weather=rain|storm|snow|mist|clear sets the weather.
lap("lights", true);
// The Years of the Trees have no Sun: the light is the Two Trees', until the Darkening (sky-cycle.js).
const TREES = String(meta.when).startsWith("YT");
if (TREES) {
  const at = (id) => meta.places.find((p) => p.id === id);
  const tt = at("place/two-trees"), pass = at("place/calacirya") ?? at("place/tirion");
  const dark = Number(String(meta.when).split(" ")[1]) >= 1495;
  if (tt && pass) setTreesLight({ x: tt.x, z: tt.z, passX: pass.x, passZ: pass.z, dark });
  shine.on = !!tt && !dark;       // (the light they shed on the land about them: tree-shine.js; before any material is built)
}
// On the map of all the Ages the Sun shines on every land, and the Two Trees, alive in Valinor, light the land about
// them by their own hours as well.
if (ALL_AGES) shine.on = !!meta.places.find((p) => p.id === "place/two-trees");
const cycle = buildSkyCycle({ renderer, scene, sky, envScene, envSky, pmrem, sun, hemi, params });
// The season of the date shown: The Hobbit at Midsummer (Rivendell, Hobbit ch. 3); The Lord of the Rings on the
// 23rd of September 3018, the day Frodo leaves Bag End (RotK Appendix B). A journey's stops set their own dates.
cycle.clock.year = Number(String(meta.when).split(" ")[1]) || 3018;
// (No season turns in Aman before the Sun: the land is shown in its summer. The clock opens on Laurelin's hours.)
if (!params.has("day")) cycle.clock.day = TREES ? 171 : cycle.clock.year === 2941 ? 171 : 265;
if (TREES && !params.has("hour")) cycle.clock.hour = 13.5;
// The stars of Varda in their places, turning with the hours and the seasons (Eärendil only once he sailed the sky).
const varda = buildStarsOfVarda({ earendil: !/^(YT|FA)/.test(String(meta.when)) });
scene.add(varda.group);

// ---------------------------------------------------------------- world
lap("data");
step("inks");
await breathe();
const sets = await setsReady;
lap("textures");
step("water");
await breathe();
const sampler = terrainSampler(atlas);
setSnowGround(sampler.heightMNearest);   // (one read a vertex: the trees are many)
// Beleriand in the days of the Siege lies at 53-57° on this map's latitudes, and the Third Age's gradients (with "the
// cold of Morgoth" in the north) buried its uplands in snow by September. Its airs were milder: the Edain tilled
// Dorthonion's slopes and the Dwarves' roads ran over the Blue Mountains (Silm ch. 10, 14, 17).
weatherUniforms.mild.value = ATLAS === "first-age" ? 5 : 0;
// (on the map of all the Ages the same mildness, west of the Blue Mountains only)
if (ALL_AGES) {
  const luin = meta.places.find((p) => p.id === "place/blue-mountains");
  if (luin) { weatherUniforms.mildWest.value = 5; weatherUniforms.mildEdge.value = luin.x + 25; }
}
lap("sampler", true);
const clouds = buildClouds();
lap("clouds", true);
atlas.tarnTex = tarnTexture(atlas);
lap("tarns", true);   // mountain tarns, painted as water by the ground shader
// The ground opens with a lighter shader: every photo layer by its average colour, as the land reads from the opening
// height (the same weights, tints, snow and coasts). The full ground's shader (~330 KB, some 15 s for a laptop's driver
// to build from cold, longer on a phone) is built in the background after the first frame and swapped in (warmUp).
// (the realms of the age as a political map: its texture is sampled by the ground's shader, so made before it)
const political = politicalTexture(atlas);
const groundOpts = { lite: Q.tier === "low", renderer };
const openingGround = params.get("ground") === "full" ? null : groundMaterial(atlas, sampler, sets, clouds, { ...groundOpts, flat: true });
const terrain = buildTerrain(atlas, openingGround ?? groundMaterial(atlas, sampler, sets, clouds, groundOpts), sampler);
// (the water too opens calm, its waves, foam and rain under a pixel from the opening height, and is made whole after)
const opening = { opening: !!openingGround };
const ocean = buildOcean(atlas, clouds, sampler, calmWaters(meta.places), opening);
const rivers = buildRivers(atlas, riverCuts(meta.places, heroCatalog), riverFalls(meta.places), opening);
const lakes = buildLakes(atlas, opening);
// One mesh per material for the rivers, the lakes and the roads (each river, lake and road was a draw of its own: ~45 a
// frame, each some 50 µs of the page's thread in three.js).
const IDENTITY = new THREE.Matrix4();
function mergeByMaterial(group) {
  const by = new Map();
  for (const o of group.children) {
    if (!o.isMesh || o.isInstancedMesh || o.children.length) continue;
    o.updateMatrix();
    if (!o.matrix.equals(IDENTITY)) continue;
    if (!by.has(o.material)) by.set(o.material, []);
    by.get(o.material).push(o);
  }
  for (const [mat, list] of by) {
    if (list.length < 2) continue;
    const geo = mergeGeometries(list.map((o) => o.geometry));
    if (!geo) continue;                                  // (attributes differ: left as they are)
    const m = new THREE.Mesh(geo, mat), a = list[0];
    m.renderOrder = a.renderOrder; m.castShadow = a.castShadow; m.receiveShadow = a.receiveShadow; m.frustumCulled = a.frustumCulled;
    for (const o of list) { group.remove(o); o.geometry.dispose(); }
    group.add(m);
  }
  return group;
}
scene.add(terrain.mesh, ocean, clouds.group, mergeByMaterial(rivers), mergeByMaterial(lakes), mergeByMaterial(buildRoads(atlas, roadCuts(meta.places))));
lap("terrain+ocean+rivers+lakes+roads", true);
const seaRocks = buildSeaRocks(atlas);
lap("sea rocks", true);
scene.add(seaRocks.group);
lap("land");
// Where a miniature's falls land on the map's river: Rauros, whose foot is the piece's origin (FR II-10).
function riverFalls(places) {
  return places.filter((p) => p.id === "place/rauros").map((p) => ({ x: p.x, z: p.z, r: 1.6 }));
}
// The date shown, in years since the First Age began (FA 1 = 1, SA 1 = 591, TA 1 = 4032, FoA 1 = 7053).
const ERA_START = { YT: -1499, FA: 1, SA: 591, TA: 4032, FoA: 7053 };
const [eraKey, eraYear] = String(meta.when).split(" ");
const ys = ALL_AGES ? yearsOf("TA 3018") : (ERA_START[eraKey] ?? 4032) + Number(eraYear) - 1;   // (all the Ages: Middle-earth's)
const effects = buildEffects(atlas, ys, heroCatalog, Q.tier === "low");
// Orodruin burst into flame again in TA 2954 (Appendix B): before then its fires only smoulder in Gorgoroth's cracks.
groundUniforms.fires.value = ys >= ERA_START.TA + 2954 - 1 ? 1 : 0.25;
lap("effects", true);
scene.add(effects.group);
const walls = buildWalls(atlas, ys);
scene.add(walls.group);
// Guided journeys: fly to each stop's miniature, arcing high over long distances.
const journeys = buildJourneys(atlas, { goTo: (pl, arrived) => {
  const c = closeUp(pl, true);
  const hop = Math.hypot(c.pl.x - controls.target.x, c.pl.z - controls.target.z);
  flyTo(c.pl.x, c.pl.z, c.dist, THREE.MathUtils.clamp(2000 + hop * 6, 2400, 6500), arrived, 32, Math.min(700, hop * 0.45), c.heading);
},
// travelling with the company: the camera follows it (the controls are made below, so read when used)
rig: { canvas, get camera() { return camera; }, get controls() { return controls; }, flyTo: (...a) => flyTo(...a),
  pieceR: (id) => { const pc = settlements.pieceFor(id); return pc ? pc.R0 : 0; },
  // (how far off a place's miniature is framed whole, km: as a click on it frames it)
  frameDist: (pl) => closeUp(pl, true).dist }, effects });
scene.add(journeys.group);
// The great battles as a military map (the First Age's and the Third's): phases of inked arrows, marks and burning land.
const battles = buildBattles(atlas, { effects, rig: { canvas, get camera() { return camera; }, get controls() { return controls; }, flyTo: (...a) => flyTo(...a) } });
scene.add(battles.group);
// The realms through the age as a political map (the Third Age's): moment by moment, washed over the land.
const realms = buildRealms(atlas, political, { rig: { canvas, get camera() { return camera; }, get controls() { return controls; }, flyTo: (...a) => flyTo(...a) } });
scene.add(realms.group);
// A door to another page: the fan theory that Arda is our own Earth long ago (earth.html, src/earth/main.js).
{
  const host = document.querySelector(".cartouche-inner");
  if (host) {
    const menu = document.createElement("div");
    menu.className = "journeys earth-door";
    menu.innerHTML = `<span class="jl">${t("Arda and our Earth")}</span>`;
    const a = document.createElement("a");
    a.className = "seal journey";
    a.href = "/earth.html";
    a.style.cssText = "text-decoration:none;color:inherit;display:inline-block";
    a.innerHTML = `<b>${t("From the Two Lamps to today")}</b><small>${t("a fan theory, as an animation")}</small>`;
    menu.append(a);
    host.append(menu);
  }
}
lap("walls+journeys", true);
step("woods");
await breathe();
const [forest, settlements] = await Promise.all([buildForest(atlas, [...clearings(atlas.meta.places, heroCatalog), ...areaGround(meta.areas).map((p) => ({ x: p.x, z: p.z, r: p.rOut * 0.9 }))],
  // (roads and rivers keep open verges close in)
  [...(meta.roads || []), ...(meta.rivers || [])].map((r) => r.points)), buildSettlements(atlas, heroCatalog)]);
scene.add(forest.group, settlements.group);
lap("woods and pieces");
const hills = buildHills(atlas);
lap("hills", true);
scene.add(hills.group);
const nightLights = buildNightLights(settlements);
scene.add(nightLights.sprite);
lap("night lights", true);
const weather = buildWeather(atlas, params, weatherOn);
lap("weather", true);
scene.add(weather.group);
const sounds = buildSounds();
const fireflies = buildFireflies(atlas);
scene.add(fireflies.sprite);
// Herds wandering the land: wild mûmakil in Harad, the horses of the Mark in Rohan (creatures.js).
const creatures = await buildCreatures(atlas, ys);
scene.add(creatures.group);
lap("sounds+fireflies", true);
step("names");
// where birds sing and crickets chirp: not over the sea, the ice, bare rock or the blasted lands
const QUIET = { ocean: 0, lake: 0, ice: 0, "bare-rock": 0.2, blasted: 0, desert: 0.3, barren: 0.3, alpine: 0.4 };

// Portals to detailed 3D regions: a golden frame on the map. Not drawn: even close in it read as a stray line across
// the land; the region stays reachable from the place's card ("Explore in 3D"). ?frames shows them (dev).
const portalFrames = [];
for (const pt of params.has("frames") ? meta.portals : []) {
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
controls.maxDistance = Math.max(4200, atlas.sizeX * 0.6);      // (a sheet with Aman and Middle-earth on it is seen whole from farther)
controls.maxPolarAngle = THREE.MathUtils.degToRad(78);
controls.zoomSpeed = 1.25;
// (the map opens on the place its atlas names, `start`; else south-west of Greenwood, or on the middle of the sheet)
const opensOn = meta.start && meta.places.find((p) => p.id === meta.start);
const start = opensOn ? { x: opensOn.x + 330, z: opensOn.z - 330 } : meta.places.find((p) => p.id === "place/mirkwood") || { x: 0, z: 0 };
controls.target.set(start.x - 330, 0, start.z + 330);
camera.position.set(start.x - 330, 1400, start.z + 330 + 1250);     // ~42 degrees from straight down
const view = params.get("view")?.split(",").map(Number);
if (view?.length === 6) { camera.position.set(view[0], view[1], view[2]); controls.target.set(view[3], view[4], view[5]); }
controls.update();
// The keyboard (ZQSD / WASD, arrows), a game controller (sticks; its cross pad works the weather panel, padPress)
// and, on a phone, the phone's own motion.
const steer = buildSteer({
  camera, controls, busy: () => !!flight,
  onUser: (by) => { zoomGoal = null; journeys.userMoved(); if (by === "pad" && watch.on) setWatch(false); },
  pad: { press: (b) => padPress(b), hour: (dh) => { cycle.clock.hour = (((cycle.clock.hour + dh) % 24) + 24) % 24; } },
});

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
// Named as prominently as the data's featured places: the Black Gate, where the last battle is fought (RotK V-10).
const FEATURED_TOO = new Set(["place/morannon"]);
const labels = meta.places.map((pl) => {
  const el = document.createElement("div");
  const area = ["realm", "range", "forest", "water"].includes(pl.type);
  const featured = pl.featured || FEATURED_TOO.has(pl.id);
  el.className = `al ${area ? pl.type : "place"}${featured ? " featured" : ""}`;
  // (Places with a real-scale region keep their "Explore in 3D" button in the place panel;
  // on the map they read like any other place: a click flies in to the miniature.)
  el.innerHTML = area ? esc(pl.label) : `${svg(pl.type)}<span>${esc(pl.label)}</span>`;
  if (portalAt[pl.id]) el.classList.add("featured");
  el.onclick = () => openPlace(pl);
  labelRoot.append(el);
  const rank = portalAt[pl.id] ? 0 : pl.type === "realm" ? 1 : featured ? 2 : area ? 3 : 4;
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
lap("label elements", true);

// ------------------------------------------------------------------ finder
// "Find a place": type a few letters of any name on the map (accents optional: "annun" finds Henneth Annûn),
// pick it, and the map goes there as if its name had been clicked.
{
  const fold = (t) => String(t).normalize("NFD").replace(/\p{M}/gu, "").toLowerCase();   // (accents dropped)
  const seen = new Set(), entries = [];
  for (const L of labels) {
    const name = L.pl.label;
    if (!name || seen.has(name)) continue;               // (a great river's name, written several times along it, once)
    seen.add(name);
    const kind = L.pl.type === "water" ? "water" : L.pl.type === "land" ? "land" : L.pl.type;
    entries.push({ L, name, key: fold(name), kind });
  }
  // The herds (creatures.js): found by their names, they fly to the nearest herd and tell of them.
  for (const f of creatures.finder) {
    const goHerd = () => {
      placeShown = null;
      showPlace(f.card);
      // (to where the herd is now: it walks on slowly while the view flies)
      const h0 = f.nearest(controls.target.x, controls.target.z);
      flyTo(h0.x, h0.z, 18, 2600, null, 30, 300);
    };
    for (const name of f.names) entries.push({ L: { el: { onclick: goHerd }, rank: 4 }, name, key: fold(name), kind: "landmark" });
  }
  const box = document.createElement("div");
  box.className = "finder";
  box.innerHTML = `<input type="search" placeholder="${t("Find a place…")}" aria-label="${t("Find a place")}" autocomplete="off" spellcheck="false"><ul role="listbox" hidden></ul>`;
  document.querySelector(".cartouche-inner").append(box);
  const input = box.querySelector("input"), list = box.querySelector("ul");
  let hits = [], sel = 0;
  const KIND_WORD = { realm: t("land"), range: t("mountains"), forest: t("forest"), water: t("water"), land: t("land"), peak: t("peak") };
  function render() {
    list.innerHTML = hits.map((h, i) => `<li role="option" aria-selected="${i === sel}" data-i="${i}">${svg(h.kind)}<span>${esc(h.name)}</span>` +
      `${KIND_WORD[h.kind] ? `<small>${KIND_WORD[h.kind]}</small>` : ""}</li>`).join("");
    list.hidden = !hits.length;
  }
  function search() {
    const q = fold(input.value.trim());
    if (!q) { hits = []; render(); return; }
    const score = (e) => (e.key.startsWith(q) ? 0 : e.key.split(/[\s'-]+/).some((w) => w.startsWith(q)) ? 1 : e.key.includes(q) ? 2 : 9);
    hits = entries.map((e) => [score(e), e]).filter(([k]) => k < 9)
      .sort((a, b) => a[0] - b[0] || a[1].L.rank - b[1].L.rank || a[1].name.length - b[1].name.length).slice(0, 7).map(([, e]) => e);
    sel = 0;
    render();
  }
  function go(h) {
    if (!h) return;
    input.value = "";
    hits = [];
    render();
    input.blur();
    h.L.el.onclick();
  }
  input.addEventListener("input", search);
  input.addEventListener("keydown", (e) => {
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      e.preventDefault();
      if (hits.length) { sel = (sel + (e.key === "ArrowDown" ? 1 : hits.length - 1)) % hits.length; render(); }
    } else if (e.key === "Enter") { e.preventDefault(); go(hits[sel]); }
    else if (e.key === "Escape") { input.value = ""; search(); input.blur(); }
  });
  // (pointerdown, not click: the list must not vanish on the input's blur before the pick lands)
  list.addEventListener("pointerdown", (e) => { const li = e.target.closest("li"); if (li) { e.preventDefault(); go(hits[+li.dataset.i]); } });
  input.addEventListener("blur", () => setTimeout(() => { list.hidden = true; }, 120));
  input.addEventListener("focus", () => { if (hits.length) list.hidden = false; });
}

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
// Labels are laid out without ever reading the page's layout mid-frame (sizes are measured once
// per font size, in a batch), moved with GPU-composited transforms instead of left/top, and faded
// in and out rather than switched. Collisions are sticky: a name already on screen keeps its place
// against equal-ranked newcomers, and a newcomer needs a little extra room to appear, so names
// don't flicker as the view moves.
for (const L of labels) { L.shown = false; L.fs = 0; L.w = 0; L.h = 0; L.tf = ""; L.off = ""; L.el.style.opacity = "0"; L.el.style.display = "none"; }
// Placement order by rank: portals, then the featured places, then realm names (a region's name
// gives way to a town's, as on printed maps), then the rest.
const RANK_ORDER = [0, 2, 1, 3, 4];
// Screen boxes of the map's furniture, as [cx, cy, halfW, halfH, rank]; measured again only when the page's layout
// may have changed (a resize, the panel or a journey bar opening), never mid-frame otherwise.
const HUD_SEL = [".cartouche-inner", ".hud-dial", ".hud-seal", ".hud-more", ".hud-words", ".motion-toggle", ".scale", "#panel:not([hidden])", ".journey-bar:not([hidden])", ".waymap:not([hidden])"];
let hudCache = null, hudKey = "";
function hudBoxes() {
  const key = `${innerWidth}x${innerHeight}|${document.getElementById("panel").hidden}|${!!document.querySelector(".journey-bar:not([hidden])")}|${document.querySelector(".cartouche").classList.contains("open")}|${document.getElementById("compass")?.className}|${!!document.querySelector(".waymap:not([hidden])")}`;
  if (key !== hudKey) {
    hudKey = key;
    hudCache = [];
    for (const sel of HUD_SEL) for (const el of document.querySelectorAll(sel)) {
      const r = el.getBoundingClientRect();
      if (r.width && r.height) hudCache.push([r.left + r.width / 2, r.top + r.height / 2, r.width / 2 + 4, r.height / 2 + 4, -2]);
    }
  }
  return hudCache.slice();
}
const rankGroups = RANK_ORDER.map((r) => labels.filter((L) => L.rank === r)).filter((g) => g.length);
// The names as the political map's moments have them (period.js): renamed at a date, hidden, or given to a place
// this sheet does not have (Tharbad, Carn Dûm), shown only while the political map shows its piece.
const placeNames = {
  rename(id, text) {
    const L = labels.find((q) => q.pl.id === id);
    const span = L?.el.querySelector("span");
    if (!span || span.textContent === (text ?? L.pl.label)) return;
    span.textContent = text ?? L.pl.label;
    L.w = 0;
  },
  hide(id, on) { const L = labels.find((q) => q.pl.id === id); if (L) L.gone = on; },
  add(id, text, x, z) {
    const pl = { id, label: text, type: "city", x, z };
    const el = document.createElement("div");
    el.className = "al place";
    el.innerHTML = `${svg("city")}<span>${esc(text)}</span>`;
    labelRoot.append(el);
    const L = { pl, el, area: false, rank: 4, pri: 150, gone: true, shown: false, pos: new THREE.Vector3(x, atlas.heightAt(x, z) + 4, z) };
    labels.push(L);
    (rankGroups.find((g) => g[0]?.rank === 4) || (rankGroups.push([]), rankGroups.at(-1))).push(L);
    return { show(on) { L.gone = !on; } };
  },
};
realms.period = buildPeriod(atlas, settlements, heroCatalog, placeNames, (y) => walls.date(y));
const OFF = { centre: "-50%,-50%", place: "-9px,-50%", below: "-50%,0", left: "calc(-100% + 9px),-50%" };
function updateLabels(dist, kmPerPx) {
  const W = innerWidth, H = innerHeight;
  // ---- 1. where each label would go, and its font size (writes only)
  const measure = [];
  for (const L of labels) {
    v.copy(L.pos).project(camera);
    L.sx = (v.x * 0.5 + 0.5) * W;
    L.sy = (-v.y * 0.5 + 0.5) * H;
    let want = v.z < 1 && Math.abs(v.x) < 1.05 && Math.abs(v.y) < 1.05 && (
      L.rank <= 1 ? dist > 100 : L.rank === 2 ? dist < 3200 : L.rank === 3 ? dist < 2600 : dist < 1700);
    if (L.maxDist && dist > L.maxDist) want = false;
    if (L.gone) want = false;                                   // (not there at the political map's date: period.js)
    // Close in, name what is near the view, not places far off behind the mountains.
    if (want && L.rank > 0 && dist < 400) {
      // (lands and rivers too: Lamedon, beyond the White Mountains, was named through them from the plain of Edoras)
      want = camera.position.distanceTo(L.pos) < dist * (L.area ? 4 : 5) + 60 && (L.pl.type === "realm" || !behindLand(L.pos));
    }
    L.want = want;
    if (!want) continue;
    const size = L.pl.type === "realm" ? THREE.MathUtils.clamp(28000 / dist, 14, 30)
      : L.pl.type === "land" ? THREE.MathUtils.clamp(12000 / dist, 11, 16)
      : L.area ? THREE.MathUtils.clamp(16000 / dist, 12, 20) : 0;
    const fs = size ? Math.round(size) : -1;                     // whole pixels: fewer repaints while zooming
    if (fs !== L.fs) {
      if (fs > 0) L.el.style.fontSize = `${fs}px`;
      L.fs = fs;
      L.w = 0;
    }
    if (L.el.style.display === "none") { L.el.style.display = ""; L.w = 0; }
    if (!L.w) measure.push(L);
  }
  // ---- 2. measure what changed, in one go (a single layout)
  for (const L of measure) { L.w = L.el.offsetWidth || 90; L.h = L.el.offsetHeight || 18; }
  // ---- 3. place: by rank, names already shown first; then write transforms and opacity
  // (the cartouche, compass, scale and any open panel are taken ground: no name is written under them)
  const placed = hudBoxes();
  // (a newcomer needs a few pixels more room than a name already shown, against names of its own rank)
  const hits = (x, y, w, h, pad, rank) => placed.some((b) => { const q = b[4] === rank ? pad : 0; return Math.abs(b[0] - x) < b[2] + w + q && Math.abs(b[1] - y) < b[3] + h + q; });
  for (const group of rankGroups) {
    for (const pass of [true, false]) {
      for (const L of group) {
        if (L.shown !== pass) continue;
        let ok = L.want, sx = L.sx, sy = L.sy, off = L.area || L.rank === 0 ? OFF.centre : OFF.place;
        let pieceBox = null, cx = sx;
        if (ok) {
          // From afar a place with a landmark piece is named just below the piece.
          const pc = !L.area && settlements.pieceFor(L.pl.id);
          const under = !!(pc && pc.f > 1.05);
          if (under) {
            const rr = (pc.R0 * pc.f) / kmPerPx;
            pieceBox = [sx, sy - rr * 0.35, rr * 0.8, rr * 0.55];
            sy += rr * 0.5 + 6;
            off = OFF.below;
          }
          const w = L.w / 2 + 6, h = L.h / 2 + 3, pad = pass ? 0 : 3;
          const cy = under ? sy + L.h / 2 : sy;                     // a name below its piece hangs from sy
          cx = L.area || L.rank === 0 || under ? sx : sx - 9 + w;
          if (L.rank > 0 && hits(cx, cy, w, h, pad, L.rank)) {
            // A place's name sits right of its sign; if that is taken, try the left, as map-makers do.
            if (L.area || under || hits(sx + 9 - w, cy, w, h, pad, L.rank)) ok = false;
            else { cx = sx + 9 - w; off = OFF.left; }
          }
          if (ok) {
            placed.push([cx, cy, w, h, L.rank]);
            if (pieceBox) placed.push([...pieceBox, -1]);
          }
        }
        if (ok) {
          if (off !== L.off) {
            L.el.classList.toggle("left", off === OFF.left);
            L.el.classList.toggle("below", off === OFF.below);
            L.off = off;
            L.w = 0;                                                 // its width changes: measure again next frame
          }
          const tf = `translate3d(${sx.toFixed(1)}px,${sy.toFixed(1)}px,0) translate(${off})`;
          if (tf !== L.tf) { L.el.style.transform = tf; L.tf = tf; }
          // its box on screen, for clicks and hover (the names themselves never take the pointer)
          const bw = L.w || 90, bh = L.h || 18;
          const x0 = off === OFF.place ? sx - 9 : off === OFF.left ? sx + 9 - bw : sx - bw / 2;
          const y0 = off === OFF.below ? sy : sy - bh / 2;
          L.box = [x0, y0, x0 + bw, y0 + bh];
        }
        if (ok !== L.shown) {
          L.el.style.opacity = ok ? "1" : "0";
          L.shown = ok;
        }
      }
    }
  }
  // Labels that left the view or the zoom range: hide outright once faded.
  for (const L of labels) if (!L.want && !L.shown && L.el.style.display !== "none" && L.el.style.opacity === "0") {
    if (!L.fadeT) L.fadeT = performance.now();
    else if (performance.now() - L.fadeT > 300) { L.el.style.display = "none"; L.fadeT = 0; }
  } else L.fadeT = 0;
}

// ---------------------------------------------------------------- pointer
// Names never take the pointer (atlas.css), so the wheel, drags and pinches always reach the map,
// wherever the pointer is. A click or tap that didn't move is matched against the names on screen;
// hovering one lights it.
function labelAt(x, y, slop = 3) {
  // (a fingertip is wide: on touch the names catch taps a little way off, the nearest first, then the smallest box)
  let best = null, bestD = Infinity, bestA = Infinity;
  for (const L of labels) {
    if (!L.shown || !L.box) continue;
    const [x0, y0, x1, y1] = L.box;
    if (x < x0 - slop || x > x1 + slop || y < y0 - slop || y > y1 + slop) continue;
    const d = Math.hypot(Math.max(x0 - x, 0, x - x1), Math.max(y0 - y, 0, y - y1));
    const a = (x1 - x0) * (y1 - y0);               // the smallest box under the pointer: a town's name over its realm's
    if (d < bestD - 0.5 || (Math.abs(d - bestD) <= 0.5 && a < bestA)) { best = L; bestD = d; bestA = a; }
  }
  return best;
}
let press = null, hoverL = null, pointer = null;
function setHover(L) {
  if (L === hoverL) return;
  hoverL?.el.classList.remove("hover");
  L?.el.classList.add("hover");
  hoverL = L;
  canvas.style.cursor = L ? "pointer" : "";
}
canvas.addEventListener("pointerdown", (e) => { press = { x: e.clientX, y: e.clientY, id: e.pointerId }; });
canvas.addEventListener("pointerup", (e) => {
  const p = press;
  press = null;
  if (pointer) pointer.down = false;
  const touch = e.pointerType === "touch";
  if (!p || p.id !== e.pointerId || e.button > 0 || Math.hypot(e.clientX - p.x, e.clientY - p.y) > (touch ? 12 : 6)) return;
  if (play.tap(e.clientX, e.clientY)) return;          // (the game, the measure: play/index.js)
  const L = labelAt(e.clientX, e.clientY, touch ? 12 : 3);
  if (L) { L.el.onclick(); return; }
  // ...or on a beast (a mûmak, a horse): fly to the herd and tell of them
  {
    const dist = camera.position.distanceTo(controls.target);
    const m = creatures.pickNear(e.clientX, e.clientY, camera, 2 * dist * Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)) / innerHeight);
    if (m) { placeShown = null; showPlace(m.card); flyTo(m.x, m.z, Math.min(dist, 14), 2200, null, 30); return; }
  }
  // ...or on a miniature itself: fly to it and open its place (a named land's piece just flies there)
  ndc.set((e.clientX / innerWidth) * 2 - 1, -(e.clientY / innerHeight) * 2 + 1);
  ray.setFromCamera(ndc, camera);
  const id = settlements.pickAt(ray);
  if (!id) return;
  const pl = meta.places.find((q) => q.id === id);
  if (pl) openPlace(pl);
  else { const ar = (meta.areas || []).find((q) => q.id === id); if (ar) flyTo(ar.x, ar.z, 22, 2000, null, 32); }
});
/** The id of the miniature under a screen position (null: none). */
function pieceAt(x, y) {
  ndc.set((x / innerWidth) * 2 - 1, -(y / innerHeight) * 2 + 1);
  ray.setFromCamera(ndc, camera);
  return settlements.pickAt(ray);
}
canvas.addEventListener("pointermove", (e) => { pointer = e.pointerType === "touch" ? null : { x: e.clientX, y: e.clientY, down: !!e.buttons }; });
canvas.addEventListener("pointerleave", () => { pointer = null; });
/** Each frame: the name under the mouse (the names move under a still pointer as the view moves); and, every few
 * frames once the pointer has moved, whether a miniature is under it (a hand: the piece itself can be clicked). */
let hoverTick = 0, lastPick = "";
function updateHover() {
  const L = pointer && !pointer.down ? labelAt(pointer.x, pointer.y) : null;
  setHover(L);
  if (L || !pointer || pointer.down || ++hoverTick % 6) return;
  const key = `${pointer.x},${pointer.y},${camera.position.x.toFixed(2)},${camera.position.z.toFixed(2)}`;
  if (key === lastPick) return;
  lastPick = key;
  ndc.set((pointer.x / innerWidth) * 2 - 1, -(pointer.y / innerHeight) * 2 + 1);
  ray.setFromCamera(ndc, camera);
  const kmPx = 2 * camera.position.distanceTo(controls.target) * Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)) / innerHeight;
  canvas.style.cursor = settlements.pickAt(ray) || creatures.pickNear(pointer.x, pointer.y, camera, kmPx) ? "pointer" : "";
}

// The wheel zooms smoothly toward the point under the cursor, about 30% a notch. (The controls' own
// wheel zoom went 6% a notch toward the middle of the view: some 70 notches from the whole map down
// to a miniature.) Pinch and the other gestures stay with the controls.
let zoomGoal = null;                                   // { d: the distance wanted, p: the point kept under the cursor }
const ray = new THREE.Raycaster(), ndc = new THREE.Vector2();
/** The point of the land under a screen position, marching the view ray against the heightmap. */
function groundUnder(cx, cy) {
  ndc.set((cx / innerWidth) * 2 - 1, -(cy / innerHeight) * 2 + 1);
  ray.setFromCamera(ndc, camera);
  const o = ray.ray.origin, d = ray.ray.direction;
  const hitAt = (t) => o.y + d.y * t <= atlas.heightAt(o.x + d.x * t, o.z + d.z * t);
  const far = camera.position.distanceTo(controls.target) * 4 + 60, step = Math.max(0.15, far / 500);
  for (let t = step; t < far; t += step) {
    if (!hitAt(t)) continue;
    let a = t - step, b = t;
    for (let i = 0; i < 12; i++) { const m = (a + b) / 2; if (hitAt(m)) b = m; else a = m; }
    return new THREE.Vector3(o.x + d.x * b, o.y + d.y * b, o.z + d.z * b);
  }
  return null;
}
// (while looking round the stars, stargazing.js, the wheel, the fingers and the double tap are its own: body.stars-look)
const starsLook = () => document.body.classList.contains("stars-look");
addEventListener("wheel", (e) => {
  if (e.target !== canvas || starsLook()) return;      // over a panel: let it scroll
  e.preventDefault();
  e.stopPropagation();                                 // (the controls' own wheel zoom never sees it)
  if (flight) return;
  const dy = THREE.MathUtils.clamp(e.deltaY * (e.deltaMode === 1 ? 33 : e.deltaMode === 2 ? 800 : 1), -250, 250);
  const d = zoomGoal?.d ?? camera.position.distanceTo(controls.target);
  zoomGoal = { d: THREE.MathUtils.clamp(d * Math.pow(1.0027, dy), controls.minDistance, controls.maxDistance),
    p: groundUnder(e.clientX, e.clientY) || controls.target.clone() };
}, { passive: false, capture: true });
/** One frame of the wheel zoom: scale the view about the point under the cursor, easing to the goal. */
function stepZoom(dt) {
  if (!zoomGoal || flight) { zoomGoal = null; return; }
  const d = camera.position.distanceTo(controls.target);
  const nd = d * Math.pow(zoomGoal.d / d, 1 - Math.exp(-dt / 0.085));
  const s = nd / d, P = zoomGoal.p;
  camera.position.sub(P).multiplyScalar(s).add(P);
  controls.target.sub(P).multiplyScalar(s).add(P);
  if (Math.abs(Math.log(zoomGoal.d / nd)) < 0.003) zoomGoal = null;
}

// ------------------------------------------------------------------ touch
// Touch, as in any map app: one finger drags the map (the controls); two fingers pinch to zoom about the point
// between them, twist to turn the map, and slide up or down together to tilt it; a double tap zooms in on the spot.
// (The controls' own two-finger gesture zoomed about the middle of the screen and orbited as the fingers moved.)
controls.touches.TWO = null;
const touches = new Map();                             // pointerId -> { x, y }
let gesture = null;                                    // two fingers down: { mode, d, a, my, G, s1, s2 }
const twoFingers = () => {
  const [p, q] = [...touches.values()];
  return { p, q, d: Math.hypot(q.x - p.x, q.y - p.y), a: Math.atan2(q.y - p.y, q.x - p.x), mx: (p.x + q.x) / 2, my: (p.y + q.y) / 2 };
};
const turnAbout = (P, ang) => {                        // rotate the view about the vertical through P
  const c = Math.cos(ang), s = Math.sin(ang);
  for (const v of [camera.position, controls.target]) {
    const x = v.x - P.x, z = v.z - P.z;
    v.x = P.x + x * c + z * s;
    v.z = P.z - x * s + z * c;
  }
};
let lastTap = null;
canvas.addEventListener("pointerdown", (e) => {
  if (e.pointerType !== "touch" || starsLook()) return;
  touches.set(e.pointerId, { x: e.clientX, y: e.clientY });
  if (touches.size === 2) {
    const g = twoFingers();
    gesture = { mode: null, d: g.d, a: g.a, my: g.my, G: groundUnder(g.mx, g.my) || controls.target.clone(),
      s1: { ...g.p }, s2: { ...g.q }, d0: g.d };
    zoomGoal = null;
  }
});
addEventListener("pointermove", (e) => {
  const t = touches.get(e.pointerId);
  if (!t) return;
  t.x = e.clientX; t.y = e.clientY;
  if (touches.size !== 2 || !gesture || flight) return;
  const g = twoFingers();
  if (!gesture.mode) {
    // Which gesture, decided once the fingers have moved a little: both sliding the same way up or down, their
    // spacing kept, is a tilt; anything else a pinch and twist.
    // (forgiving: fingers never move alike. A tilt is the pair's shared rise or fall clearly outweighing both the change
    // in their spacing and any twist; the old rule wanted both to move the same, spacing kept, and seldom saw one)
    const dy1 = g.p.y - gesture.s1.y, dy2 = g.q.y - gesture.s2.y, dd = Math.abs(g.d - gesture.d0);
    let twist = g.a - gesture.a;
    twist = Math.abs(Math.atan2(Math.sin(twist), Math.cos(twist))) * g.d / 2;
    const my = (dy1 + dy2) / 2;
    if (Math.max(Math.abs(dy1), Math.abs(dy2), dd, twist) < 10) return;
    gesture.mode = Math.abs(my) > 8 && Math.abs(my) > 1.4 * dd && Math.abs(my) > 1.4 * twist ? "tilt" : "pinch";
    gesture.d = g.d; gesture.a = g.a; gesture.my = g.my;
    return;
  }
  if (gesture.mode === "pinch") {
    const P = gesture.G, dist = camera.position.distanceTo(controls.target);
    const s = THREE.MathUtils.clamp(dist * gesture.d / Math.max(g.d, 1), controls.minDistance, controls.maxDistance) / dist;
    camera.position.sub(P).multiplyScalar(s).add(P);
    controls.target.sub(P).multiplyScalar(s).add(P);
    let da = g.a - gesture.a;
    da = Math.atan2(Math.sin(da), Math.cos(da));
    turnAbout(P, da);                                  // (the map turns with the fingers)
  } else {
    // two fingers up: the view tilts toward the horizon; down: back toward straight down
    const off = camera.position.clone().sub(controls.target), sph = new THREE.Spherical().setFromVector3(off);
    sph.phi = THREE.MathUtils.clamp(sph.phi - (g.my - gesture.my) * 0.006, 0.05, controls.maxPolarAngle);
    camera.position.copy(controls.target).add(off.setFromSpherical(sph));
  }
  gesture.d = g.d; gesture.a = g.a; gesture.my = g.my;
});
// A tilt slider for fingers (shown on touch screens, atlas.css): up toward the horizon, down to the map seen from
// straight above. Two fingers sliding up or down do the same, but few find that.
const tiltCtl = document.createElement("div");
tiltCtl.className = "tilt-ctl";
tiltCtl.setAttribute("role", "slider");
tiltCtl.setAttribute("aria-label", t("Tilt the view"));
tiltCtl.innerHTML = '<span class="tilt-ico tilt-up" aria-hidden="true"></span><div class="tilt-track"><div class="tilt-thumb"></div></div>'
  + '<span class="tilt-ico tilt-down" aria-hidden="true"></span>';
document.body.append(tiltCtl);
const tiltTrack = tiltCtl.querySelector(".tilt-track"), tiltThumb = tiltCtl.querySelector(".tilt-thumb");
let tiltDrag = false;
const TILT_MIN = 0.05;
function tiltTo(clientY) {
  const r = tiltTrack.getBoundingClientRect();
  const u = THREE.MathUtils.clamp((r.bottom - clientY) / r.height, 0, 1);      // 0 at the foot: straight down
  const off = camera.position.clone().sub(controls.target), sph = new THREE.Spherical().setFromVector3(off);
  sph.phi = TILT_MIN + u * (controls.maxPolarAngle - TILT_MIN);
  camera.position.copy(controls.target).add(off.setFromSpherical(sph));
  zoomGoal = null;
}
tiltCtl.addEventListener("pointerdown", (e) => {
  if (flight) return;
  tiltDrag = true;
  tiltCtl.setPointerCapture(e.pointerId);
  tiltTo(e.clientY);
  e.preventDefault();
});
tiltCtl.addEventListener("pointermove", (e) => { if (tiltDrag) tiltTo(e.clientY); });
const tiltUp = () => { tiltDrag = false; };
tiltCtl.addEventListener("pointerup", tiltUp);
tiltCtl.addEventListener("pointercancel", tiltUp);
/** Each frame: the thumb where the view's tilt is. */
function updateTiltCtl() {
  const phi = new THREE.Spherical().setFromVector3(camera.position.clone().sub(controls.target)).phi;
  const u = THREE.MathUtils.clamp((phi - TILT_MIN) / Math.max(controls.maxPolarAngle - TILT_MIN, 1e-3), 0, 1);
  const y = `${((1 - u) * 100).toFixed(1)}%`;
  if (tiltThumb.style.top !== y) tiltThumb.style.top = y;
}
const touchEnd = (e) => {
  if (!touches.has(e.pointerId)) return;
  touches.delete(e.pointerId);
  if (touches.size < 2) gesture = null;
};
addEventListener("pointerup", (e) => {
  if (e.pointerType === "touch" && touches.size === 1 && !gesture && !starsLook()) {
    // a double tap zooms in on the spot (a single tap still opens a name, as a click does)
    const now = performance.now();
    if (lastTap && now - lastTap.t < 320 && Math.hypot(e.clientX - lastTap.x, e.clientY - lastTap.y) < 30 && !flight) {
      const d = zoomGoal?.d ?? camera.position.distanceTo(controls.target);
      zoomGoal = { d: Math.max(controls.minDistance, d * 0.4), p: groundUnder(e.clientX, e.clientY) || controls.target.clone() };
      lastTap = null;
    } else lastTap = { t: now, x: e.clientX, y: e.clientY };
  }
  touchEnd(e);
});
addEventListener("pointercancel", touchEnd);

// ------------------------------------------------------------------ the menu (small screens)
const panelEl = document.getElementById("panel");      // (the place's card: see updateViewOffset)
// On a phone the cartouche is a small bar; its button opens the dates, journeys, search and credits. Choosing
// something, or touching the map, folds it away again.
{
  const cart = document.querySelector(".cartouche"), toggle = document.getElementById("menu-toggle");
  const foot = document.querySelector(".foot");
  // How much the map draws (quality.js): the page reloads to apply it, since the terrain and textures are sized on load.
  const DETAIL = [["low", t("Light"), t("Lighter to run: for phones and small laptops")], ["medium", t("Medium"), t("Fewer shadows and effects")],
    ["high", t("Fine"), t("Every shadow and effect")]];
  const detail = document.createElement("div");
  detail.className = "menu-detail";
  detail.setAttribute("role", "group");
  detail.setAttribute("aria-label", t("Detail"));
  detail.innerHTML = `<span class="jl">${t("Detail")}</span>${DETAIL.map(([k, n, tip]) =>
    `<button data-t="${k}" title="${k === autoTier ? t("{tip} (this device's default)", { tip }) : tip}" aria-pressed="${k === tier}">${n}</button>`).join("")}`;
  detail.querySelectorAll("button").forEach((b) => { b.onclick = () => { if (b.dataset.t !== tier) chooseTier(b.dataset.t); }; });
  document.querySelector(".cartouche-inner").append(detail);
  if (foot) {
    // the whole notice in the menu; on the map itself, a single short line
    const credits = document.createElement("div");
    credits.className = "menu-credits";
    credits.innerHTML = foot.innerHTML;
    document.querySelector(".cartouche-inner").append(credits);
    // ("Ardacarta" leads to the site's home page, /; then the notice)
    // (and the source code on GitHub)
    const home = foot.querySelector('a[href^="/"]'), notice = foot.querySelector('a[href*="NOTICE"]');
    const source = foot.querySelector('a[href$="github.com/Morgorth/ardacarta"]');
    foot.textContent = t("Ardacarta · unofficial fan project · ");
    if (home && foot.firstChild) { foot.firstChild.textContent = foot.firstChild.textContent.replace(/^Ardacarta/, ""); foot.prepend(home); }
    if (notice) foot.append(notice);
    if (source) foot.append(" · ", source);
  }
  const setOpen = (open) => {
    cart.classList.toggle("open", open);
    toggle.setAttribute("aria-expanded", String(open));
    toggle.setAttribute("aria-label", open ? t("Close the menu") : t("Open the menu"));
  };
  toggle.addEventListener("click", () => {
    const open = !cart.classList.contains("open");
    setOpen(open);
    // (on a phone the menu and a place's card would cover each other: opening one closes the other)
    if (open && innerWidth <= 760 && !panelEl.hidden) document.getElementById("panel-close").click();
  });
  new MutationObserver(() => { if (!panelEl.hidden && innerWidth <= 760) setOpen(false); })
    .observe(panelEl, { attributes: true, attributeFilter: ["hidden"] });
  cart.addEventListener("click", (e) => { if (e.target.closest(".seal")) setOpen(false); });
  cart.addEventListener("keydown", (e) => { if (e.key === "Enter" && e.target.closest(".finder")) setOpen(false); });
  cart.addEventListener("pointerdown", (e) => { if (e.target.closest(".finder li")) setTimeout(() => setOpen(false), 0); });
  canvas.addEventListener("pointerdown", () => setOpen(false));
  // "/" opens the menu at "Find a place", as in many games and sites
  addEventListener("keydown", (e) => {
    if (e.key !== "/" || e.ctrlKey || e.metaKey || e.altKey || e.target.closest?.("input, textarea")) return;
    e.preventDefault();
    setOpen(true);
    cart.querySelector(".finder input")?.focus();
  });
  if (matchMedia("(pointer: fine)").matches) cart.querySelector(".finder input")?.setAttribute("placeholder", t("Find a place…   ( / )"));
}

// ------------------------------------------------------------ place panel
// Where a click on a place takes the camera: close enough to see its miniature.
const FRAME_AT = { "place/erebor": "place/front-gate", "place/moria": "place/west-gate" };
// Pieces framed closer than their plate's size would have it: the Back Door's little bay on the Mountain's flank.
const FRAME_DIST = { "place/back-door": 8, "place/fangorn": 30, "place/two-trees": 30 };   // (Treebeard stands tall on his hill: framed whole)
// ...and aimed elsewhere than at the place's point (km east, south): Elrond's house stands on the valley's side, off the
// river the point is on, and on a phone's narrow screen it was half out of the view.
const FRAME_SHIFT = { "place/rivendell": [0.2, 2.7] };
function closeUp(pl, piece = false) {
  // (a journey stopping in a forest with a piece of its own, Mirkwood's spiders, closes in on the piece)
  if (["realm", "range", "forest", "water"].includes(pl.type) && !(piece && heroCatalog.heroFor[pl.id])) {
    return { pl, dist: Math.min(camera.position.distanceTo(controls.target), 420) };
  }
  const at = meta.places.find((p) => p.id === FRAME_AT[pl.id]) || pl, [dx, dz] = FRAME_SHIFT[at.id] ?? [0, 0];
  const hero = heroCatalog.heroFor[at.id];
  const R = hero ? Math.max(...(heroCatalog.byId[hero].size_m || [400, 400])) / 2 * heroScale(at.id) : 3;
  const f = facingOf(at.id);
  return { pl: dx || dz ? { ...at, x: at.x + dx, z: at.z + dz } : at, dist: FRAME_DIST[at.id] ?? THREE.MathUtils.clamp(R * 3.6, 16, 75) * (FRAME_AT[pl.id] ? 1.8 : 1),
    heading: f === null ? null : Math.PI - THREE.MathUtils.degToRad(f) };
}
let placeShown = null;         // (the place whose card is up, for a link to it: share.js; a beast's card has none)
async function openPlace(pl) {
  if (play.pick(pl)) return;
  placeShown = pl;
  const card = showPlace(pl);
  {
    const b = document.createElement("button");
    b.className = "say share-btn";
    b.title = t("Share");
    b.setAttribute("aria-label", t("Share"));
    b.innerHTML = SHARE_ICON;
    b.onclick = askShare;
    document.getElementById("panel-body").querySelector("h2").append(" ", b);
  }
  await card;
  const pt = portalAt[pl.id];
  if (pt) {
    // The real-scale region stays available, but the atlas close-up is the main view.
    const btn = document.createElement("button");
    btn.className = "enter";
    btn.textContent = t("Explore in 3D ▸");
    btn.onclick = () => dive(pt);
    document.getElementById("panel-body").querySelector("h2").after(btn);
  }
  const c = closeUp(pl);
  flyTo(c.pl.x, c.pl.z, c.dist, 2200, null, ["realm", "range", "forest", "water"].includes(pl.type) ? null : 32, 0, c.heading);
}
let flight = null;
/** Fly the view to (x, z) at `dist`; with `pitch` (degrees) keep the heading but settle at that tilt. */
function flyTo(x, z, dist, dur = 1800, then, pitch = null, arc = 0, heading = null) {
  let dir = camera.position.clone().sub(controls.target).normalize();
  if (pitch !== null) {
    // (a piece with a front is seen from in front of it: up the Deeping-coomb to Helm's Deep, up the vale to Minas Morgul)
    const h = heading ?? Math.atan2(dir.x, dir.z), pr = THREE.MathUtils.degToRad(pitch);
    dir = new THREE.Vector3(Math.sin(h) * Math.cos(pr), Math.sin(pr), Math.cos(h) * Math.cos(pr));
  }
  const to = new THREE.Vector3(x, atlas.heightAt(x, z), z);
  zoomGoal = null;
  flight = { t0: performance.now(), dur, fromT: controls.target.clone(), toT: to,
    fromP: camera.position.clone(), toP: to.clone().add(dir.multiplyScalar(dist)), then, arc };
}
function dive(pt) {
  flyTo(pt.x, pt.z, 35, 2600, () => {
    message(t("Descending to {place}…", { place: pt.label }));
    setTimeout(() => { location.href = `/region.html?region=${pt.region}&when=${pt.when_slug}`; }, 700);
  });
}

// ------------------------------------------------------------ compass/scale
const bar = document.getElementById("scale-bar"), barLabel = document.getElementById("scale-label");
// In the books' own measures: furlongs and miles close in, then leagues (three miles each).
const SCALE_STEPS = (() => {
  const mileKm = 1.609, leagueKm = 4.828;
  const furlongKm = 0.2012;                                  // (an eighth of a mile, a measure the books use)
  return [[furlongKm / 2, t("½ furlong")], [furlongKm, t("1 furlong")], [mileKm / 4, t("2 furlongs")], [mileKm / 2, t("½ mile")], [mileKm, t("1 mile")],
    ...[1, 2, 5, 10, 20, 50, 100, 200, 500].map((l) => [l * leagueKm, l > 1 ? t("{n} leagues", { n: l }) : t("1 league")])];
})();
function updateHud(dist) {
  const d = camera.position.clone().sub(controls.target);
  hud.setHeading(THREE.MathUtils.radToDeg(Math.atan2(d.x, d.z)));
  const kmPerPx = (2 * dist * Math.tan(THREE.MathUtils.degToRad(camera.fov / 2))) / innerHeight;
  const steps = SCALE_STEPS;
  const [km, label] = steps.find(([k]) => k / kmPerPx > 90) || steps[steps.length - 1];
  const w = `${(km / kmPerPx).toFixed(0)}px`;
  if (bar.style.width !== w) bar.style.width = w;
  if (barLabel.textContent !== label) barLabel.textContent = label;
}

// ------------------------------------------------------- compass and sky
// The compass and the sky are one piece in the corner (sky-compass.js): drag the rose to turn the map (a click puts
// north at the top), drag the ring of the day to change the hour; the seals round it give the sounds, stop or start
// the day, and fan out the weather and the season.
// the seasons, the day each one picks (1 January = 0: late April, Midsummer, mid-October, Midwinter), and its span
const SEASONS = [[t("Spring"), 110, 60, 152], [t("Summer"), 171, 152, 244], [t("Autumn"), 285, 244, 335], [t("Winter"), 355, 335, 425]];
const skyActions = {
  trees: TREES,
  soundOn: sounds.on,
  onTurn: (ang) => {
    if (flight) return;
    if (watch.on) setWatch(false);
    zoomGoal = null;
    turnAbout(controls.target, ang);
    journeys.userMoved();
  },
  onNorth: () => {
    if (flight) return;
    if (watch.on) setWatch(false);
    const off = camera.position.clone().sub(controls.target), d = off.length();
    const pitch = THREE.MathUtils.radToDeg(Math.asin(THREE.MathUtils.clamp(off.y / d, -1, 1)));
    flyTo(controls.target.x, controls.target.z, d, 900, null, pitch, 0, 0);
  },
  onHour: (h) => { cycle.clock.hour = h; },
  onWeather: (m) => {
    weather.enabled = m !== "off";
    if (m !== "off") weather.mode = m;
    keepWeather(weather.enabled);
  },
  onSeason: (i) => { cycle.clock.day = SEASONS[i][1]; },
  onPlay: () => { cycle.clock.playing = !cycle.clock.playing; },
  onWatch: () => setWatch(!watch.on),
  onStars: () => { if (watch.on) setWatch(false); gaze.set(!gaze.on); },
  onSound: () => { const on = sounds.toggle(); if (!on) music.stop(); return on; },
};
const hud = buildSkyCompass(skyActions);
document.body.append(hud.el);
canvas.addEventListener("pointerdown", () => hud.dismiss());
const MODE_WORD = Object.fromEntries(WEATHERS.map(([m, t]) => [m, t]));

// A game controller's buttons (steer.js reads the sticks): the cross pad steps through the weathers (left / right)
// and the seasons (up / down; under the Trees, with no seasons, it winds the hour), and the panel shows each choice.
function padPress(b) {
  if (b === "left" || b === "right") {
    const modes = WEATHERS.map(([m]) => m);
    const now = modes.indexOf(weather.enabled ? weather.mode : "off");
    const m = modes[(Math.max(0, now) + (b === "right" ? 1 : modes.length - 1)) % modes.length];
    skyActions.onWeather(m);
    hud.peek("weather", MODE_WORD[m]);
  } else if (b === "up" || b === "down") {
    if (TREES) { cycle.clock.hour = (cycle.clock.hour + (b === "up" ? 1 : 23)) % 24; return; }
    const d = cycle.clock.day % 365, dd = d < 60 ? d + 365 : d, now = SEASONS.findIndex((x) => dd >= x[2] && dd < x[3]);
    const i = ((now < 0 ? 0 : now) + (b === "up" ? 1 : 3)) % 4;
    cycle.clock.day = SEASONS[i][1];
    hud.peek("season", t(SEASONS[i][0]));
  } else if (b === "a") {
    cycle.clock.playing = !cycle.clock.playing;
    hud.peek(null, cycle.clock.playing ? t("The day goes on") : t("The day stands still"));
  } else if (b === "x" && !TREES) setWatch(!watch.on);
  else if (b === "y") skyActions.onNorth();
  else if (b === "b") { hud.close(); if (watch.on) setWatch(false); }
}

// Watching the sun: the view goes down near the land and turns to the sun (or, by night, the moon), looks up to keep
// it in sight with a wider eye, and the day runs faster, so it rises in the east, climbs and sets in the west in a
// couple of minutes. Any drag, wheel or key gives the view back.
const watch = { on: false, k: 0, fov: camera.fov, dayLength: cycle.clock.dayLength };
function setWatch(on) {
  if (on === watch.on) return;
  watch.on = on;
  if (on) {
    gaze.set(false);
    watch.dayLength = cycle.clock.dayLength;
    cycle.clock.dayLength = 4 * 60;                    // (an hour every 10 s)
    cycle.clock.playing = true;
    // the whole day: from just before sunrise
    cycle.clock.hour = 24 - sunsetHour(cycle.clock.day, latitudeAt(controls.target.z)) - 0.6;
    const d = camera.position.distanceTo(controls.target);
    // (down to the land, the eye turned east, where the sun comes up; it follows the sun from there)
    flyTo(controls.target.x, controls.target.z, THREE.MathUtils.clamp(d, 18, 70), 1800, null, 6, -Math.PI / 2);
  } else cycle.clock.dayLength = watch.dayLength;
}
// Looking at the stars of Varda (stargazing.js): down near the land at nightfall, turning from one of the Elves'
// constellations to the next, named and told on a card.
const gaze = buildStargazing({
  varda, cycle, trees: TREES,
  rig: { camera, controls, canvas, flyTo: (...a) => flyTo(...a), flying: () => !!flight, onFov: () => { if (csm?.camera) csm.updateFrustums(); } },
  sky: { get: () => (weather.enabled ? weather.mode : "off"), set: (m) => { weather.enabled = m !== "off"; if (m !== "off") weather.mode = m; } },
});
// Sharing what is on the screen (share.js): the place whose card is up, the story under way, the stars, or the view.
const onScreen = () => {
  const year = ALL_AGES ? "" : `${bare(ageName)} ${meta.when.split(" ")[1]}`;
  const land = cap(meta.label), on = [ALL_AGES ? `${land} ${meta.subtitle}` : land, year].filter(Boolean).join(" · ");
  const p = controls.target.clone().project(camera), mid = [(p.x + 1) / 2, (1 - p.y) / 2];
  // (the middle of what the story's card leaves free, where the battles and the realms are framed)
  const card = document.querySelector(".journey-bar:not([hidden])")?.getBoundingClientRect();
  const free = !card ? [0.5, 0.5] : innerWidth < 700 ? [0.5, card.top / 2 / innerHeight] : [(card.right + innerWidth) / 2 / innerWidth, 0.5];
  // (the view itself, with its hour and its season)
  const view = { view: [...camera.position.toArray(), ...controls.target.toArray()].map((v) => v.toFixed(1)).join(","),
    hour: (cycle.clock.hour % 24).toFixed(1), day: Math.floor(cycle.clock.day % 365) };
  if (gaze.on) return { params: { ...view, stars: 1 }, title: t("The stars of Varda"), sub: on, centre: [0.5, 0.5] };
  const played = play.now();
  if (played) return { ...played, centre: mid };
  const journey = journeys.now(), told = battles.now() || realms.now();
  if (journey) return { ...journey, centre: mid };
  if (told) return { ...told, centre: free, names: true };
  if (placeShown && !panelEl.hidden) {
    return { params: { place: placeShown.id.replace(/^place\//, "") }, title: cap(placeShown.label), sub: on, centre: mid };
  }
  // (named for the place the view is on, close in)
  const d = camera.position.distanceTo(controls.target);
  const off = (q) => Math.hypot(q.x - controls.target.x, q.z - controls.target.z);
  const near = d < 150 ? meta.places.filter((q) => off(q) < d * 0.3).sort((a, b) => off(a) - off(b))[0] : null;
  return { params: view, title: near ? cap(near.label) : land, sub: near ? on : year || meta.subtitle, centre: [0.5, 0.5] };
};
const share = buildShare({ atlas: ATLAS, when: slug, take: takeShot, what: onScreen });
// Things to play and make: the game, how far it is, the map for children, short films, this day (play/index.js).
const play = buildPlay({ params, ATLAS, slug, meta, atlas, controls, canvas, scene, renderer, cycle, weather, sounds, settlements, heroCatalog,
  get camera() { return camera; }, flyTo: (...a) => flyTo(...a), flying: () => !!flight, closeUp, groundUnder,
  labelAt: (x, y) => labelAt(x, y, matchMedia("(pointer: coarse)").matches ? 12 : 3), pieceAt,
  named: (id) => labels.some((L) => L.pl.id === id && L.shown), link: (p) => share.linkTo(p), what: onScreen, story: () => journeys.now() || battles.now() || realms.now(),
  openHere: (q) => (q.place ? openPlaceNamed(q.place) : openStory(q)) });
if (params.has("dev")) window.__play = play;
// (dev: ?dev puts the sky's handles on window.__sky, for testing from the console)
if (params.has("dev")) window.__sky = { cycle, weather, setWatch, gaze, varda, camera, controls, sky, renderer, scene, flyTo: (...a) => flyTo(...a) };
for (const ev of ["pointerdown", "wheel"]) canvas.addEventListener(ev, () => { if (watch.on && !flight) setWatch(false); }, { passive: true });
addEventListener("keydown", (e) => { if (watch.on && !e.target.closest?.("input, textarea") && !e.ctrlKey && !e.metaKey && !e.altKey) setWatch(false); });
const watchV = new THREE.Vector3(), watchSph = new THREE.Spherical();
/** One frame of watching (after the controls' update): turn toward the body, and look up to it. */
function stepWatch(dt, L) {
  watch.k += ((watch.on ? 1 : 0) - watch.k) * (1 - Math.exp(-dt / 0.7));
  if (watch.k < 0.002 && !watch.on) {
    watch.k = 0;
    if (camera.fov !== watch.fov) { camera.fov = watch.fov; camera.updateProjectionMatrix(); if (csm?.camera) csm.updateFrustums(); }
    return;
  }
  const body = L.sunDir.y > -0.06 ? L.sunDir : L.moonDir;
  if (watch.on && !flight) {
    // turn about the place looked at so that the body stands before the eye, and stay low over the land
    watchV.copy(camera.position).sub(controls.target);
    watchSph.setFromVector3(watchV);
    let dth = Math.atan2(-body.x, -body.z) - watchSph.theta;
    dth = Math.atan2(Math.sin(dth), Math.cos(dth));
    watchSph.theta += dth * (1 - Math.exp(-dt / 0.9));
    // (high enough to see over the land toward the body: in the mountains the peaks would hide its rising)
    const bx = -Math.sin(watchSph.theta), bz = -Math.cos(watchSph.theta);
    let over = -1e9;
    for (let i = 0; i <= 24; i++) {
      const r = 2 + i * i * 0.2;                                 // (out to ~120 km beyond the place looked at)
      const hh = atlas.heightAt(controls.target.x + bx * r, controls.target.z + bz * r);
      if (hh > over) over = hh;
    }
    const lift = THREE.MathUtils.clamp((over + 0.3 - controls.target.y) / watchSph.radius, Math.cos(THREE.MathUtils.degToRad(84)), Math.cos(THREE.MathUtils.degToRad(70)));
    const wantPhi = Math.min(controls.maxPolarAngle, Math.acos(lift));
    watchSph.phi += (wantPhi - watchSph.phi) * (1 - Math.exp(-dt / 1.2));
    camera.position.copy(controls.target).add(watchV.setFromSpherical(watchSph));
    camera.lookAt(controls.target);
  }
  // a wider eye, looking up to the body but keeping the horizon at the foot of the frame
  const fov = THREE.MathUtils.lerp(watch.fov, 62, watch.k);
  if (Math.abs(camera.fov - fov) > 0.01) { camera.fov = fov; camera.updateProjectionMatrix(); if (csm?.camera) csm.updateFrustums(); }
  const half = THREE.MathUtils.degToRad(fov / 2);
  const elev = Math.asin(THREE.MathUtils.clamp(body.y, -1, 1));
  const pitch = Math.asin(THREE.MathUtils.clamp(camera.getWorldDirection(watchV).y, -1, 1));
  const wantPitch = THREE.MathUtils.clamp(elev - half * 0.6, pitch, half * 0.62);   // (the land keeps a quarter of the frame)
  camera.rotateX((wantPitch - pitch) * watch.k);
  camera.updateMatrixWorld();
}

let scLast = "", lastStop = "", stopWeather = null, legSky = null;
function updateSkyClock(S) {
  const h = cycle.clock.hour;
  const near = camera.position.distanceTo(controls.target) < 480;
  const auto = weather.mode === "auto";
  const wName = !weather.enabled ? t("No weather") : !near && !auto ? t("Come closer to see it") : auto ? weatherName(weather.W) : MODE_WORD[weather.mode];
  const day = cycle.clock.day;
  const [hName, hPhase] = TREES ? treeHourName(h) : [hourName(h, S.rawSunY)];
  const lat = TREES ? 0 : latitudeAt(controls.target.z);
  const key = `${hName}|${wName}|${near}|${cycle.clock.playing}|${Math.round(h * 20)}|${Math.round(day)}|${weather.mode}|${watch.on}|${gaze.on}|${weather.enabled}|${Math.round(lat)}`;
  if (key === scLast) return;
  scLast = key;
  // the date beside the weather; under the Trees, the Valar's day of twelve hours, ending with the second mingling
  // (Silm: Of the Beginning of Days)
  const when = TREES ? (treesLight.dark ? hPhase : `${hPhase} · ${t("hour {n} of 12", { n: Math.floor(treeHours(h).th) + 1 })}`) : dateName(day, true);
  const set = TREES ? 18 : sunsetHour(day, lat);
  const dd = day < 60 ? day + 365 : day;
  hud.update({
    hourName: hName, line: `${wName} · ${when}`, hour: h,
    up: TREES ? h >= 6 && h < 18 : S.rawSunY > -0.03,      // (under the Trees: gold on the ring, then silver)
    bodyHidden: TREES && treesLight.dark, dark: TREES && treesLight.dark,
    sunrise: 24 - set, sunset: set,
    playing: cycle.clock.playing, watching: watch.on, gazing: gaze.on,
    weather: weather.enabled ? weather.mode : "off", far: !near,
    season: TREES ? -1 : SEASONS.findIndex((x) => dd >= x[2] && dd < x[3]),
  });
  document.body.classList.toggle("night", S.night * S.live > 0.5);
}

// ------------------------------------------------------------------- loop
const pipeline = buildPost(renderer, scene, camera, Q);
addEventListener("resize", () => {
  camera.aspect = innerWidth / innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(innerWidth, innerHeight);
  if (csm?.camera) csm.updateFrustums();   // the cascades exist only after the first shadow render
});
// While the view moves (wheel, drag, flight) the frame is drawn a little less sharp, so motion keeps the
// display's pace on high-density screens; full sharpness returns a quarter-second after it stops.
const PR_FULL = Math.min(devicePixelRatio, Q.pixelRatio), PR_MOVE = Math.min(PR_FULL, Math.max(0.75, Q.pixelRatio * 0.7));
const lastPos = new THREE.Vector3(), lastQuat = new THREE.Quaternion();
let prNow = PR_FULL, stillFor = 0, gpuLimited = false;
// The pace of the frames while the view moves: as many as quality.js allows (60 on every tier since 4 December; the
// "low" tier drew 30), held there only while the device keeps up. Moving at 60 with frames taking 25-30 ms judders
// worse than a steady 30, so after a second of slow frames it settles at 30, and tries 60 again a while later if the
// page's own work leaves room for it. (?fps= fixes it.)
const pace = (() => {
  const fixed = params.has("fps"), top = Q.fps;
  let fps = top, slowFor = 0, ema = 1000 / top, workEma = 4, retryAt = 0;
  return {
    get fps() { return fps; },
    /** An interval between two drawn frames while moving (ms); `moving`: the view moved this frame. */
    drawn(ms, moving) {
      if (fixed || !moving || ms > 250) return;
      ema += (ms - ema) * 0.1;
      if (fps > 30 && ema > 1000 / fps * 1.3) { slowFor += ms; if (slowFor > 1000) { fps = 30; ema = 33; slowFor = 0; retryAt = performance.now() + 20000; } }
      else slowFor = 0;
      if (fps < top && performance.now() > retryAt && workEma < 7) { fps = top; ema = 1000 / top; }
    },
    /** The frame loop's own work this frame (ms). */
    work(ms) { workEma += (ms - workEma) * 0.05; },
    get workMs() { return workEma; },
    get frameMs() { return ema; },
  };
})();
// A picture of the view for a postcard (share.js), at more than the screen's resolution on a phone: the next frame is
// drawn at ~2 to 3 million pixels, copied off the canvas before the browser shows it (a WebGPU canvas is empty after),
// and the one after is back at the screen's own.
let shot = null;
const PR_SHOT = () => THREE.MathUtils.clamp(Math.sqrt((Q.tier === "low" ? 2.1e6 : 3.2e6) / (innerWidth * innerHeight)), PR_FULL, 2);
function takeShot(readNames) {
  wokeAt = performance.now();
  return new Promise((ok) => {
    const mine = shot = { readNames, ok };
    setTimeout(() => { if (shot === mine) { shot = null; ok(null); } }, 5000);        // (no frame came: the link alone)
  });
}
function developShot() {
  const { readNames, ok } = shot;
  shot = null;
  const c = document.createElement("canvas");
  c.width = canvas.width;
  c.height = canvas.height;
  try { c.getContext("2d").drawImage(canvas, 0, 0); } catch (e) { console.warn("[Ardacarta] postcard", e); ok(null); return; }
  ok({ canvas: c, scale: c.width / innerWidth, names: readNames() });
}
function adaptResolution(dt) {
  if (shot) { const pr = PR_SHOT(); if (prNow !== pr) { prNow = pr; renderer.setPixelRatio(pr); } return; }
  // (a film being recorded: sharp enough for its frame, and one size from its start to its end)
  if (play.sharp) { const pr = Math.max(PR_FULL, play.sharp); if (prNow !== pr) { prNow = pr; renderer.setPixelRatio(pr); } return; }
  if (window.__sheetBusy) { if (prNow !== PR_FULL) { prNow = PR_FULL; renderer.setPixelRatio(PR_FULL); } return; }   // (dev contact sheets)
  const d = camera.position.distanceTo(controls.target);
  const moving = camera.position.distanceTo(lastPos) > d * 2e-4 || 1 - Math.abs(camera.quaternion.dot(lastQuat)) > 1e-7;
  lastPos.copy(camera.position);
  lastQuat.copy(camera.quaternion);
  stillFor = moving ? 0 : stillFor + dt;
  // (the lower resolution while moving only when the GPU is what holds the frames back: frames slower than the pace
  // with the page's own work well inside them. Switching resizes every render target, a hitch at each start and stop,
  // and spares nothing when the page's thread is the limit; ?pr= or ?movepr=1 forces it)
  // (once found GPU-bound, the device stays so for the visit: deciding it afresh each time would switch mid-movement)
  if (moving && pace.frameMs > 1000 / pace.fps * 1.2 && pace.workMs < pace.frameMs * 0.6) gpuLimited = true;
  const want = stillFor > 0.25 || !(gpuLimited || params.has("movepr")) ? PR_FULL : PR_MOVE;
  if (want !== prNow) { prNow = want; renderer.setPixelRatio(want); }
}
// The place's card covers part of the screen: the bottom half on a phone, the right side on a computer. The view's
// centre (where a flight puts the place) moves to the middle of what is left uncovered, by shifting the camera's
// projection (setViewOffset): the place stands clear of the card, and names, clicks and the rest follow on their own,
// since they go through the same camera.
const viewShift = { x: 0, y: 0 };
function updateViewOffset(dt) {
  let gx = 0, gy = 0;
  const cover = !panelEl.hidden ? panelEl : document.querySelector(".kids-bar, .game-bar:not([hidden])");
  if (cover) {
    const r = cover.getBoundingClientRect();
    if (r.width > innerWidth * 0.85 && r.top > innerHeight * 0.25) gy = (innerHeight - r.top) / 2;      // a bottom sheet
    else if (r.left > innerWidth * 0.4) gx = (innerWidth - r.left) / 2;                                  // a side panel
  }
  const k = 1 - Math.exp(-dt * 6);
  viewShift.x += (gx - viewShift.x) * k;
  viewShift.y += (gy - viewShift.y) * k;
  if (Math.abs(viewShift.x - gx) < 0.5) viewShift.x = gx;
  if (Math.abs(viewShift.y - gy) < 0.5) viewShift.y = gy;
  const W = innerWidth, H = innerHeight;
  if (viewShift.x === 0 && viewShift.y === 0) {
    if (camera.view?.enabled) { camera.clearViewOffset(); }
    return;
  }
  const v = camera.view;
  if (!v?.enabled || v.offsetX !== viewShift.x || v.offsetY !== viewShift.y || v.fullWidth !== W || v.fullHeight !== H) {
    camera.setViewOffset(W, H, viewShift.x, viewShift.y, W, H);
  }
}
const ease = (x) => (x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2);
const skyCol = new THREE.Color(0xbfcbd6);
// Dev profiling: set window.__prof = {} in the console; per-section milliseconds accumulate there.
const prof = (name, fn) => { const P = window.__prof; if (!P) return fn(); const t = performance.now(); const r = fn(); P[name] = (P[name] || 0) + performance.now() - t; return r; };
// (the first frame builds every shader the opening view needs: the longest single step)
step("light");
await normalsReady;
lap("normals", true);
await breathe();
let lastT = performance.now(), lastDraw = 0;
// Frames drawn: at most quality.fps a second, and quality.idleFps once the view has been still for a while (the water,
// clouds and smoke still move, at a gentler pace; a phone stays cool). Any touch, click, wheel or key wakes it at once.
let wokeAt = performance.now();
for (const ev of ["pointerdown", "pointermove", "wheel", "keydown", "touchstart"]) addEventListener(ev, () => { wokeAt = performance.now(); }, { passive: true, capture: true });
asyncPipelines();
renderer.setAnimationLoop(() => {
  {
    const t = performance.now();
    const idle = stillFor > 1.5 && !flight && !zoomGoal && !watch.on && t - wokeAt > 1500 && opened;
    if (t - lastDraw < 1000 / (idle ? Q.idleFps : pace.fps) - 3) return;
    if (!idle && opened && lastDraw) pace.drawn(t - lastDraw, stillFor === 0);
    lastDraw = t;
  }
  const loopT0 = performance.now();
  // (the frame is drawn to the screen: three.js's background compile sets its own render target for each shader it
  // gathers, the warm-up's copy of the scene pass's target, and left it set between them and after, so the frames
  // went into that copy and the screen kept its last picture while only the names moved: see compileForMap)
  if (renderer.getRenderTarget() !== null) renderer.setRenderTarget(null);
  if (window.__prof) window.__prof.frames = (window.__prof.frames || 0) + 1;
  const now = performance.now(), dt = Math.min((now - lastT) / 1000, 0.1);
  lastT = now;
  stepZoom(dt);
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
  // (close in, down to 5 degrees above the horizon: a view across the land as a traveller sees it)
  controls.maxPolarAngle = THREE.MathUtils.degToRad(85 - 7 * S(d0, 40, 350) - 36 * S(d0, 350, 2200) - 26 * S(d0, 2600, 3300));
  steer.update(dt);
  // Keep the view over the map (camera and target move together, so the view doesn't swivel).
  // (to within 2% of the edge: at 8%, Nevrast at the far west of Beleriand, Vinyamar and Mount Taras, could not be reached)
  const tx = THREE.MathUtils.clamp(controls.target.x, -atlas.sizeX * 0.49, atlas.sizeX * 0.49) - controls.target.x;
  const tz = THREE.MathUtils.clamp(controls.target.z, -atlas.sizeZ * 0.49, atlas.sizeZ * 0.49) - controls.target.z;
  if (tx || tz) { controls.target.x += tx; controls.target.z += tz; camera.position.x += tx; camera.position.z += tz; }
  // (the controls' damping is applied once a frame: scaled to the frame's length, a drag glides the same at 30 frames
  // a second as at 60, and keeps its feel when the pace changes)
  controls.dampingFactor = 1 - Math.pow(1 - 0.09, Math.min(dt, 0.1) * 60);
  controls.update();
  // Never inside the land: stay a little above the ground under the camera.
  // (the margin shrinks close in: travelling with a company the eye goes down near the ground)
  const floorY = atlas.heightAt(camera.position.x, camera.position.z) + Math.min(1.2, 0.1 + 0.15 * d0);
  if (camera.position.y < floorY) camera.position.y = floorY;
  const dist = camera.position.distanceTo(controls.target);
  // Far out: the parchment map. Close in: the living world.
  const far = THREE.MathUtils.smoothstep(dist, 2750, 3350);
  groundUniforms.far.value = far;
  // Roads stay ~2.5 px wide however far out; parchment dashes keep their size on screen.
  const kmPerPx = 2 * dist * Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)) / innerHeight;
  roadUniforms.halfWidth.value = Math.max(0.16, kmPerPx * (1.3 + far * 0.6));
  // clear the detail relief (some 10 m on open ground, up to ~110 m on rocky slopes, and only within a few hundred km);
  // close in a road lifted 120 m floated at a walker's chest height
  roadUniforms.lift.value = Math.max(0.025, kmPerPx * 0.8);
  journeyUniforms.halfWidth.value = Math.max(0.02, kmPerPx * 2.2);
  journeyUniforms.lift.value = THREE.MathUtils.clamp(kmPerPx * 0.9, 0.015, 0.25);
  journeyUniforms.near.value = THREE.MathUtils.smoothstep(kmPerPx, 0.004, 0.015);
  riverUniforms.px.value = kmPerPx;
  waterUniforms.px.value = kmPerPx;
  roadUniforms.dash.value = Math.max(1.5, kmPerPx * 14);
  cloudUniforms.fade.value = THREE.MathUtils.smoothstep(dist, 260, 700) * (1 - THREE.MathUtils.smoothstep(dist, 1100, 1900));
  clouds.group.visible = cloudUniforms.fade.value > 0.002;          // (faded out: not drawn at all)
  cloudUniforms.focus.value.set(controls.target.x, controls.target.z);
  cloudUniforms.clearR.value = dist * 0.22;
  terrainUniforms.forestLift.value = 0.45 * THREE.MathUtils.smoothstep(dist, 220, 700);
  oceanUniforms.roughness.value = THREE.MathUtils.lerp(0.18, 0.5, THREE.MathUtils.smoothstep(dist, 300, 2200));
  // The miniature's tilt-shift blur belongs to views looking down on the table: in a low view the top of the frame is
  // the distance and the horizon, which it blurred into haze. It fades out below ~35 degrees of elevation.
  const elev = Math.asin(THREE.MathUtils.clamp((camera.position.y - controls.target.y) / Math.max(dist, 1e-6), -1, 1));
  postUniforms.tilt.value = (1 - THREE.MathUtils.smoothstep(dist, 300, 1400)) * 0.3 * THREE.MathUtils.smoothstep(elev, 0.42, 0.65);
  sky.visible = far < 0.95;
  scene.background = far > 0.5 ? PAPER : null;
  // The hour and the weather: lived close in; far out the map keeps its own steady light, and the weather is
  // felt only below ~450 km (from higher up the land is a map, not a place to stand in).
  // (a view wide enough to hold Valinor is lit as Valinor is: not one over Middle-earth, an ocean away under the stars)
  treesLight.wide = THREE.MathUtils.smoothstep(dist, 180, 650) * (1 - THREE.MathUtils.smoothstep(controls.target.x - treesLight.passX, 900, 1900));
  const L = cycle.update(dt, controls.target, 1 - THREE.MathUtils.smoothstep(dist, 1400, 2700));
  // the story's skies: the date, hour and weather of the journey's stop, and weather the books tie to places and dates
  const ja = journeys.active, fought = ja ? null : battles.sky();
  const stopKey = ja ? `${ja.j.id}:${ja.i}` : fought ? fought.key : "";
  if (stopKey !== lastStop) {
    lastStop = stopKey;
    stopWeather = null;
    legSky = null;
    if (ja) {
      const st = stopSky(ja.j, ja.i);
      if (st.day !== undefined) { cycle.clock.day = st.day; cycle.clock.year = st.year ?? cycle.clock.year; }
      const pl = meta.places.find((q) => q.id === ja.j.stops[ja.i].place);
      if (st.hour === "sunset") cycle.clock.hour = sunsetHour(cycle.clock.day, latitudeAt(pl ? pl.z : controls.target.z)) - 0.2;
      else if (typeof st.hour === "number") cycle.clock.hour = st.hour;
      stopWeather = st.weather ? { id: st.weather, w: 1 } : null;
    } else if (fought) {
      // (a battle's phase: its date, and the hour and the weather its chapter gives)
      const d = parseDate(fought.date) || (fought.day !== undefined ? { day: fought.day } : null);
      if (d) { cycle.clock.day = d.day; cycle.clock.year = d.year ?? cycle.clock.year; }
      if (fought.hour === "sunset") cycle.clock.hour = sunsetHour(cycle.clock.day, latitudeAt(controls.target.z)) - 0.4;
      else if (typeof fought.hour === "number") cycle.clock.hour = fought.hour;
      stopWeather = fought.weather ? { id: fought.weather, w: 1 } : null;
    }
  }
  // On the way between two stops the sky goes with them: the hour runs on from the one stop's to the next's (through
  // the night and the dawn from Weathertop to Rivendell, into the dusk at the Doors of Durin), the days pass, and the
  // weather of a stop gathers as they come to it and clears as they leave it.
  const prog = journeys.progress?.();
  if (ja && prog !== null && prog !== undefined && ja.i + 1 < ja.j.stops.length) {
    if (!legSky) {
      const a = { day: cycle.clock.day, year: cycle.clock.year, hour: cycle.clock.hour, weather: stopSky(ja.j, ja.i).weather || null };
      const b = stopSky(ja.j, ja.i + 1), pl = meta.places.find((q) => q.id === ja.j.stops[ja.i + 1].place);
      const bDay = b.day ?? a.day, bYear = b.year ?? a.year;
      let days = (bYear - a.year) * 365 + bDay - a.day;
      if (days < 0 || days > 400) days = 0;
      const bHour = b.hour === "sunset" ? sunsetHour(bDay, latitudeAt(pl ? pl.z : controls.target.z)) - 0.2 : typeof b.hour === "number" ? b.hour : null;
      // (forward to the next stop's hour; with none given, half a day on)
      let dh = bHour === null ? 12 : ((bHour - a.hour) % 24 + 24) % 24;
      if (dh < 1.5 && days >= 1) dh += 24;
      legSky = { a, days, dh, wB: b.weather || null };
    }
    const k = THREE.MathUtils.smootherstep(prog, 0, 1);
    const tot = legSky.a.day + legSky.days * k;
    cycle.clock.day = ((tot % 365) + 365) % 365;
    cycle.clock.year = legSky.a.year + Math.floor(tot / 365);
    cycle.clock.hour = (legSky.a.hour + legSky.dh * k) % 24;
    const wA = legSky.a.weather ? 1 - THREE.MathUtils.smoothstep(prog, 0, 0.3) : 0, wB = legSky.wB ? THREE.MathUtils.smoothstep(prog, 0.6, 0.95) : 0;
    stopWeather = wB >= wA ? (legSky.wB ? { id: legSky.wB, w: wB } : null) : { id: legSky.a.weather, w: wA };
  } else if (legSky && ja) {
    legSky = null;
  }
  weatherUniforms.autumn.value = THREE.MathUtils.smoothstep(cycle.clock.day, 250, 282) * (1 - THREE.MathUtils.smoothstep(cycle.clock.day, 318, 338));
  { const dd = cycle.clock.day; weatherUniforms.winter.value = Math.max(THREE.MathUtils.smoothstep(dd, 318, 345), 1 - THREE.MathUtils.smoothstep(dd, 70, 110)); }
  const wx = weather.update(dt, { focus: controls.target, near: 1 - THREE.MathUtils.smoothstep(dist, 160, 480), dist, camera, clock: cycle.clock, state: L,
    story: storyWeather(meta, controls.target, cycle.clock, stopWeather) });
  if (fought) L.exposure *= 1 + 0.5 * wx.cloudCover;                      // (nor may the dark out of Mordor hide the hosts)
  // On a journey the night is a storybook's: moonlit enough to see the company and what befalls them (the Riders at
  // Weathertop, the Hornburg's night), even under cloud; the map's own nights, looked about at leisure, stay dark.
  if (((journeys.active && journeys.active.j) || fought) && L.night > 0) {
    const n = L.night * L.live;
    // (a battle is read as a map: lighter still, its sides' colours to be told apart)
    L.hemiI *= 1 + (fought ? 1.6 : 0.9) * n;
    L.exposure *= 1 + (fought ? 0.7 : 0.35) * n;
    if (L.lightDir.y > 0) L.lightI = Math.max(L.lightI, 0.85 * n);
  }
  cycle.apply(camera);
  varda.update(camera, cycle.clock.hour, cycle.clock.day, cycle.state.lat);
  varda.group.visible = cycle.dome.visible;
  stepWatch(dt, L);
  gaze.step(dt);
  {
    const bio = atlas.biomeNames[atlas.biomeAt(controls.target.x, controls.target.z)];
    sounds.update({ dt, near: 1 - THREE.MathUtils.smoothstep(dist, 60, 420), W: weather.W, night: L.night * L.live, strikes: weather.takeStrikes(),
      tempC: weather.W.tempC ?? 15, open: QUIET[bio] ?? 1, height: THREE.MathUtils.smoothstep(dist, 300, 2500),
      beast: (() => { const c = creatures.closest(controls.target.x, controls.target.z); return c && { id: c.id, k: 1 - THREE.MathUtils.smoothstep(c.d, 4, 30) }; })() });
  }
  cloudUniforms.sun.value.copy(L.lightDir);   // (the clouds' shading and shadows follow the sun, or the moon)
  cycle.veil(wx.cloudCover, wx.flash);
  sky.cloudCoverage.value = 0.25 + 0.6 * wx.cloudCover;
  groundUniforms.wet.value = weatherUniforms.wet.value;
  waterUniforms.rain.value = Math.max(weather.W.rain, weather.W.storm) * (1 - THREE.MathUtils.smoothstep(dist, 160, 480));
  groundUniforms.snowy.value = weatherUniforms.snowy.value;
  // (unlit smoke and cloud stood out pale against the moonlit land: dimmer by night)
  cloudUniforms.light.value.copy(weatherUniforms.light.value).multiplyScalar(1 - 0.55 * L.night);
  effectUniforms.light.value.copy(cloudUniforms.light.value);
  if (ALL_AGES) { const th = treeHours(cycle.clock.hour); effectUniforms.gold.value = th.gold; effectUniforms.silver.value = th.silver; }
  else { effectUniforms.gold.value = L.gold; effectUniforms.silver.value = L.silver; }   // (the Two Trees' own glow, by their hours)
  const lamps = Math.max(1 - THREE.MathUtils.smoothstep(L.rawSunY, -0.06, 0.08), wx.cloudCover * 0.35 * (1 - THREE.MathUtils.smoothstep(L.rawSunY, 0.1, 0.3))) * L.live;
  const h = cycle.clock.hour, late = TREES ? 0 : h >= 22 || h < 5 ? THREE.MathUtils.smoothstep(h < 12 ? h + 24 : h, 22, 26.5) * (1 - THREE.MathUtils.smoothstep(h < 12 ? h : -1, 3.5, 5)) : 0;
  nightLights.update(lamps, late, camera, settlements.group.visible);
  {
    // fireflies: warm, dry summer nights, close in (from June into August)
    const d = cycle.clock.day, summer = THREE.MathUtils.smoothstep(d, 145, 165) * (1 - THREE.MathUtils.smoothstep(d, 225, 245));
    const warm = THREE.MathUtils.smoothstep(weather.W.tempC ?? 0, 9, 14), dry = 1 - Math.min(1, (weather.W.rain + weather.W.snow + weather.W.storm) * 4);
    fireflies.update(L.night * L.live * summer * warm * dry * (1 - THREE.MathUtils.smoothstep(dist, 25, 90)), controls.target, dist);
  }
  postUniforms.night.value = L.night * L.live * (fought ? 0.35 : 1);
  shine.star.value = treesLight.on ? THREE.MathUtils.smoothstep(L.night, 0.45, 0.95) * L.live : 0;   // (tree-shine.js: starLift)
  postUniforms.gloom.value = wx.gloom * (fought ? 0.4 : 1);
  skyCol.copy(L.fog);
  scene.fog.color.copy(skyCol).lerp(PAPER, far);
  // Haze is for looking across the land; looking down from high up the air is clear.
  scene.fog.density = (0.00016 * THREE.MathUtils.lerp(1, 0.12, THREE.MathUtils.smoothstep(dist, 500, 2400)) + wx.fogK / Math.max(dist, 5)) * (1 - far);
  updateSkyClock(L);
  prof("terrain", () => terrain.update(camera));
  prof("forest", () => forest.update(camera, far < 0.5, dist));
  prof("hills", () => hills.update(dist));
  seaRocks.update(dist);
  creatures.update(dist, kmPerPx, far);
  for (const f of portalFrames) f.visible = dist < 160;
  if (far > 0.5) hills.group.visible = false;
  effects.group.visible = far < 0.3;
  // Smoke and flyers grow with the models, and keep growing from afar so Mount Doom's plume reads.
  prof("effects", () => effects.update(1 + 1.4 * THREE.MathUtils.smoothstep(dist, 150, 700) + Math.max(0, kmPerPx - 0.45) * 2.6, settlements));
  journeys.update();
  battles.update();
  realms.update();
  play.update(dt);
  settlements.group.visible = far < 0.6;
  walls.group.visible = dist < 900;
  prof("settlements", () => settlements.update(dist, kmPerPx, controls.target, terrain.surfaceAt, camera.position));
  prof("labels", () => updateLabels(dist, kmPerPx));
  updateHover();
  updateHud(dist);
  updateTiltCtl();
  adaptResolution(dt);
  pace.work(performance.now() - loopT0);
  updateViewOffset(dt);
  prof("render", () => pipeline.render());
  if (shot) developShot();
  play.frame();
  if (!opened) requestAnimationFrame(onFirstFrame);
  const gpuT = window.__gpuT;
  if (gpuT && renderer.backend.trackTimestamp) {
    renderer.resolveTimestampsAsync("render").then((ms) => { if (ms) { gpuT.ms += ms; gpuT.n++; } });
  }
});
lap("labels");
// The map opens on its first drawn frame (which compiles what that view needs). Everything else (hidden and
// off-screen pieces, one instance of every empty instanced mesh) is compiled in the background just after, so a
// forest, a miniature or a hill piece first coming into view mid-flight does not stall the frame. Its render list is
// gathered synchronously when compileAsync starts, so the forced visibility is undone at once and never drawn.
// Shaders are compiled for a render target: compileAsync builds for whatever target is set, by default three.js's own
// frame buffer, while the map is drawn into the post-processing's scene pass (another colour space). Compiled that
// way, the warm-up built a copy of every shader that was never used (17-27 s of a first visit's background), and each
// real one was still built when it first came into view (the freezes). Here the scene pass's target is set for the
// synchronous gather, as PassNode.compileAsync does, and restored at once.
let warmTarget = null;
function compileForMap(object, targetScene = null) {
  const sp = pipeline.scenePass;
  if (!sp || params.has("oldwarm")) return renderer.compileAsync(object, camera, targetScene);
  const rt = renderer.getRenderTarget(), mrt = renderer.getMRT(), ctx = renderer.contextNode;
  // (a small copy of the pass's target, the same formats, colour space and depth: a pipeline depends on those, not on
  // the size; the pass's own target is resized as the resolution adapts, which freed textures the compile still held)
  if (!warmTarget) { warmTarget = sp.renderTarget.clone(); warmTarget.setSize(4, 4); }
  renderer.setRenderTarget(warmTarget);
  renderer.setMRT(sp.getMRT());
  if (sp.contextNode !== null && typeof sp._getContextNode === "function") renderer.contextNode = sp._getContextNode(renderer);
  try { return renderer.compileAsync(object, camera, targetScene); }
  finally { renderer.setRenderTarget(rt); renderer.setMRT(mrt); renderer.contextNode = ctx; }
}
// The opening's lighter shaders replaced by the whole ones once these are built (each compiled for the map's target
// on one of its meshes, then swapped on all that share it). ?ground=full opens on the whole ones; ?ground=flat keeps
// the opening's.
// (three.js's compileAsync cannot run twice at once, they share its state: one gather for all, compiled in parallel)
function prepare(root, make, keepPosition = false) {
  if (!make) return null;
  const meshes = [];
  root.traverse((o) => { if (o.isMesh) meshes.push(o); });
  if (!meshes.length) return null;
  const from = meshes[0].material, full = make();
  if (keepPosition) full.positionNode = from.positionNode;
  return { meshes, from, full };
}
async function warmUp() {
  const t0 = performance.now(), undo = [];
  const ups = openingGround ? [
    prepare(ocean, ocean.userData.full), prepare(lakes, lakes.userData.full), prepare(rivers, rivers.userData.full),
    prepare(terrain.mesh, () => groundMaterial(atlas, sampler, sets, clouds, groundOpts), true),
  ].filter(Boolean) : [];
  for (const u of ups) { undo.push([u.meshes[0], "material", u.from]); u.meshes[0].material = u.full; }
  scene.traverse((o) => {
    // (a mesh with no vertices yet, filled at run time, is built when first drawn)
    if (o.isMesh && o.geometry && !o.geometry.attributes.position && !o.geometry.isInstancedBufferGeometry) return;
    if (!o.visible) { undo.push([o, "visible", false]); o.visible = true; }
    if ((o.isMesh || o.isSprite || o.isLine) && o.frustumCulled) { undo.push([o, "frustumCulled", true]); o.frustumCulled = false; }
    if (o.isInstancedMesh && o.count === 0) { undo.push([o, "count", 0]); o.count = 1; }
    if (o.isSprite && o.count === 0) { undo.push([o, "count", 0]); o.count = 1; }
    if (o.geometry?.isInstancedBufferGeometry && o.geometry.instanceCount === 0) { undo.push([o.geometry, "instanceCount", 0]); o.geometry.instanceCount = 1; }
  });
  let compiling;
  try { compiling = compileForMap(scene); } catch (e) { console.warn("[Ardacarta] warm-up", e); }
  for (const [o, k, v] of undo.reverse()) o[k] = v;
  try { await compiling; } catch (e) { console.warn("[Ardacarta] warm-up", e); }
  renderer.setRenderTarget(null);
  // the whole ground and water in place of the opening's (?ground=flat keeps the opening's)
  if (params.get("ground") !== "flat") for (const u of ups) for (const o of u.meshes) if (o.material === u.from) o.material = u.full;
  console.info(`[Ardacarta] whole ground and water, and the rest, compiled in the background in ${((performance.now() - t0) / 1000).toFixed(1)}s`);
  // (compiling uploaded every piece's geometry: their CPU copies can go)
  // (?keepcpu keeps them, to compare)
  if (!params.has("keepcpu")) try { settlements.releaseCpu(); } catch (e) { console.warn("[Ardacarta] release", e); }
}
let opened = false, sawFrames = 0;
// No shader is ever built while a frame waits for it. three.js builds a pipeline it has not seen synchronously
// (createRenderPipeline), and the GPU process then compiles each one, one after another, on its own main thread when
// the frame is drawn: the opening view's ~50 took ~19 s from cold on a laptop with the page "open" but frozen, and a
// piece first seen mid-flight froze the view. Built asynchronously instead, they compile in parallel off that thread
// and frames go on; an object whose shader is not ready yet is left out of the frame (three.js checks
// Pipelines.isReady) and appears a moment later. The opening screen stays up until a frame is drawn with nothing
// pending. (?syncpipes keeps three.js's way.)
// The map opens once the land, the sea, the sky and the screen's own passes can be drawn; the pieces, the woods and
// the rest come in as their shaders are ready, a second or two later (?waitall waits for them too).
let pendingPipes = 0;
const later = () => [settlements.group, forest.group, hills.group, effects.group, walls.group, creatures.group, journeys.group,
  seaRocks.group, weather.group, nightLights.sprite, fireflies.sprite];
function essential(o) {
  if (params.has("waitall")) return true;
  const skip = later();
  for (let q = o; q; q = q.parent) if (skip.includes(q)) return false;
  return true;
}
function asyncPipelines() {
  const be = renderer.backend;
  if (params.has("syncpipes") || typeof be.createRenderPipeline !== "function") return;
  const make = be.createRenderPipeline.bind(be);
  be.createRenderPipeline = (renderObject, promises) => {
    const mine = [];
    make(renderObject, mine);
    Promise.all(mine).then(() => { if (be.get(renderObject.pipeline)?.error) pipelineFailed(renderObject); });
    if (promises) { promises.push(...mine); return; }          // (compileAsync's own, awaited by it)
    if (opened || !essential(renderObject.object)) return;
    for (const p of mine) { pendingPipes++; p.finally(() => { pendingPipes--; }); }
  };
}
// A shader that will not build on this GPU leaves its object out of every frame, silently (three.js logs it). On a
// phone in December 2026 every miniature was missing, the land and woods drawn round their labels. A piece's own
// material, without the map's graph (the plate fading into the land, the water, the snow), is drawn instead: a plainer
// piece, not none. (diag.js keeps three.js's message, for ?diag)
function pipelineFailed(renderObject) {
  const o = renderObject.object, m = renderObject.material;
  let inPieces = false;
  for (let q = o; q; q = q.parent) if (q === settlements.group) { inPieces = true; break; }
  note("shader", `${inPieces ? "miniature" : o?.name || o?.type || "object"} (${m?.name || m?.type}) did not build${inPieces ? ": drawn plain" : ""}`);
  if (inPieces) settlements.fallBack(m);
}

/** The story a link asks for (share.js, and the website's pages): ?journey=, ?battle= or ?realms=<name>&stop=<from 1>,
 * or ?stars. One this map does not have is let be: the map opens as it would. */
function openStory(q = Object.fromEntries(params)) {
  for (const [k, stories] of [["journey", journeys], ["battle", battles], ["realms", realms]]) {
    if (q[k] && stories.open(q[k], q.stop)) return true;
  }
  if (q.stars === undefined) return false;
  gaze.set(true);
  return true;
}
function openPlaceNamed(name) {
  const pl = meta.places.find((p) => p.id === `place/${name}`);
  if (pl) openPlace(pl);
  return !!pl;
}

function onFirstFrame() {
  if (opened) return;
  // (two frames drawn with nothing essential pending: the land and sea are all there; a minute at most)
  sawFrames = pendingPipes > 0 ? 0 : sawFrames + 1;
  if (sawFrames < 2 && performance.now() < 60000) return;
  opened = true;
  lap("first frame");
  finish();
  // (?place=minas-tirith: the map opens on that place and its card, as the site's pages about each map link to it)
  setTimeout(() => {
    if (params.get("place") && openPlaceNamed(params.get("place"))) return;
    if (openStory() || play.fromLink()) return;
    if (!params.has("view")) play.greet();               // (nothing asked for: what happened on this day)
  }, 500);
  console.info(`[Ardacarta] map open: ${lapsLine()}`);
  // (the whole ground and water first: they are what the eye misses; the rest of the warm-up alongside them)
  setTimeout(warmUp, 400);
}
window.atlas = { pipeline, quality: Q, creatures, sounds, cycle, weather, scene, camera, controls, steer, meta, atlas, terrain, forest, settlements, hills, effects, renderer, groundUniforms, cloudUniforms, weatherUniforms, seaRocks, journeys };
if (params.has("dev")) import("./devsheet.js").then((m) => m.installDevSheet(window.atlas));
// (?diag: what this device draws with, and what went wrong, in a panel over the map: see diag.js)
if (params.has("diag")) {
  const be = renderer.backend, info = adapter?.info ?? {}, lim = be.device?.limits ?? {};
  showDiag(() => [
    navigator.userAgent,
    `${be.isWebGPUBackend ? "WebGPU" : "WebGL 2 (no WebGPU here)"} · ${[info.vendor, info.architecture, info.device, info.description].filter(Boolean).join(" ") || "GPU unnamed"}`,
    `tier ${Q.tier} · ${innerWidth}x${innerHeight} @${renderer.getPixelRatio()} · pieces ${settlements.count} placed, ${settlements.failed()} on the plain material`,
    be.isWebGPUBackend ? `textures ${lim.maxSampledTexturesPerShaderStage}, samplers ${lim.maxSamplersPerShaderStage}, varyings ${lim.maxInterStageShaderVariables}, ` +
      `vertex attributes ${lim.maxVertexAttributes}, 2D ${lim.maxTextureDimension2D}, buffer ${Math.round((lim.maxBufferSize ?? 0) / 1048576)} MB · ` +
      `${[...(be.device?.features ?? [])].filter((f) => /float32|texture-compression|shader-f16/.test(f)).join(", ")}` : "",
    `open: ${opened ? "yes" : "no"} · shaders waiting ${pendingPipes} · ${(renderer.info.memory?.geometries ?? "?")} geometries, ${(renderer.info.memory?.textures ?? "?")} textures`,
  ].filter(Boolean));
}
