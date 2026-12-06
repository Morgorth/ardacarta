// Weather over Middle-earth: fronts that drift in on the west wind, rain and snow, storms with lightning, morning
// mist in the wet lowlands, and the reek over Mordor. Felt only close in: from high above, the land is a map.
//
// The weather is a field over the map that moves with time, so flying across the land you pass through it: rain over
// Bree while the sun shines on Rohan. What falls depends on the place: snow on the high peaks and in the cold north
// (Caradhras's storm, FR II-3), little rain in the dry south, none in Mordor, where the reek of the Mountain darkens the
// sky (RotK VI-2).
import * as THREE from "three/webgpu";
import {
  instanceIndex, hash, time, fract, vec2, vec3, float, mix, smoothstep, uniform, sin, cos, uv, length, color, max,
  positionWorld, varying,
} from "three/tsl";
import { t } from "../i18n.js";
import { latitudeAt, latitudeNode, treeLightAt } from "./sky-cycle.js";
import { weatherMap, cloudUniforms } from "./clouds.js";

// ------------------------------------------------------------------ the field
const fade = (t) => t * t * t * (t * (t * 6 - 15) + 10);
function h3(x, y, z) {
  let n = (x * 374761393 + y * 668265263 + z * 2147483647) | 0;
  n = Math.imul(n ^ (n >>> 13), 1274126177);
  return ((n ^ (n >>> 16)) >>> 0) / 4294967295;
}
function vnoise(x, y, z) {
  const xi = Math.floor(x), yi = Math.floor(y), zi = Math.floor(z);
  const u = fade(x - xi), v = fade(y - yi), w = fade(z - zi);
  const L = (a, b, t) => a + (b - a) * t;
  return L(
    L(L(h3(xi, yi, zi), h3(xi + 1, yi, zi), u), L(h3(xi, yi + 1, zi), h3(xi + 1, yi + 1, zi), u), v),
    L(L(h3(xi, yi, zi + 1), h3(xi + 1, yi, zi + 1), u), L(h3(xi, yi + 1, zi + 1), h3(xi + 1, yi + 1, zi + 1), u), v), w);
}
const fbm = (x, y, z) => (vnoise(x, y, z) * 0.55 + vnoise(x * 2.1 + 17, y * 2.1 - 9, z * 1.7) * 0.3 + vnoise(x * 4.3 - 5, y * 4.3 + 3, z * 2.9) * 0.15);

export const MODES = ["auto", "clear", "cloud", "rain", "storm", "snow", "mist"];
const KEYS = ["cloud", "rain", "snow", "storm", "mist", "reek", "bright"];

export const weatherUniforms = {
  wet: uniform(0),                 // the ground's wetness after rain (0..1)
  snowy: uniform(0),               // snow lying on the ground (0..1) where the view is looking
  fresh: uniform(0),               // snow fallen there of late (0..1, faded with the distance like the weather)
  seasonC: uniform(25),            // the season's mean temperature at sea level at 38° (°C): winter's snow lies by it
  near: uniform(0),                // how close in the view is (winter's snow is the season's: it reads from afar too)
  altK: uniform(1000 / 30),        // metres per scene unit of height (1000 / the vertical exaggeration)
  mild: uniform(0),                // °C added to the season's cold: the First Age's Beleriand (main.js)
  mildWest: uniform(0),            // °C added west of `mildEdge` only: Beleriand on the map of all the Ages (main.js)
  mildEdge: uniform(-1e9),         // (scene x, km: the Blue Mountains)
  light: uniform(new THREE.Color(1, 1, 1)),   // the light falling on clouds and smoke
  autumn: uniform(0),              // the woods' autumn colours (0..1), from the season
  winter: uniform(0),              // the broadleaf woods dull and bare-looking in midwinter (0..1)
};

/**
 * How much snow lies at a point (0..1), by its own height and latitude: the season's cold there (the same reckoning
 * as weatherAt's), and the snow fallen of late where it is cold enough to stay. Not one value for the whole view: from
 * a peak of the Misty Mountains in midsummer, the vales below stay green. `cold`: °C colder still (the ice, the tundra).
 */
export function snowAt(latDeg, altM, cold = float(0), x = null) {
  const U = weatherUniforms;
  if (x) cold = cold.sub(U.mildWest.mul(float(1).sub(smoothstep(U.mildEdge.sub(40), U.mildEdge.add(40), x))));
  // (a gentler lapse with height, and the south warmer still below 46°: the White Mountains and the ranges south of
  // them lay white from September at the plain lapse rate)
  const t = U.seasonC.add(U.mild).sub(latDeg.sub(38).mul(0.75)).add(max(float(46).sub(latDeg), 0).mul(1.5))
    .sub(altM.mul(0.0052)).sub(cold);
  const winter = float(1).sub(smoothstep(-4, 2.5, t)).mul(U.near);   // (a midwinter in the Shire, ~-1 °C: snow lies)
  // (fresh snow from the falling snow lies only where it is near freezing, as winter's does: it reached ~4 °C further
  // south, and the land whitened well past the season's snow line on zooming in, where the weather is felt)
  return max(winter, U.fresh.mul(float(1).sub(smoothstep(-2.5, 1.5, t))));
}
let groundHeightM = null;
/** The terrain's height (metres) at a point, a TSL function of xz (terrain-cdlod.js terrainSampler): set before the
 * trees and pieces are built, so their snow goes by the ground they stand on, not their tops (the pieces grow with
 * the zoom, and their crowns would count as mountain tops). */
export function setSnowGround(heightM) { groundHeightM = heightM; }
/** snowAt for a point in the scene (km; y the exaggerated height), worked out per vertex. */
export const snowAtWorld = (pw = positionWorld) => varying(snowAt(latitudeNode(pw.z),
  groundHeightM ? max(groundHeightM(pw.xz), 0) : max(pw.y, 0).mul(weatherUniforms.altK), float(0), pw.x));

/**
 * Snow lying on the tops of things, and autumn in the broadleaf woods, as a factor for a material's colour (it is
 * multiplied by the vertex colour `vc` afterwards, as three does). `up`: the face's upward normal (-1..1); `leaf`:
 * true for the trees (their leaves turn in autumn); `seed`: a per-tree number for the turning (0..1).
 */
export function seasonLook(vc, up, { leaf = false, seed = null, divide = true } = {}) {
  const one = vec3(1, 1, 1);
  const tgt = (c) => (divide && vc ? c.div(vc.max(0.02)) : c);
  let k = one;
  if (leaf && vc) {
    // broadleaf leaves: green and not blue-green (the conifers' needles keep their colour)
    const isLeaf = vc.y.greaterThan(vc.x.mul(1.5)).and(vc.z.lessThan(vc.y.mul(0.3))).select(float(1), float(0));
    const s = seed ?? float(0.5);
    // (linear colours: russet, orange, gold; a few trees stay green a while longer)
    const turn = mix(mix(vec3(0.3, 0.045, 0.01), vec3(0.48, 0.13, 0.01), smoothstep(0.25, 0.55, s)), vec3(0.5, 0.27, 0.015), smoothstep(0.6, 0.9, s));
    k = mix(k, divide ? tgt(turn) : turn, weatherUniforms.autumn.mul(isLeaf).mul(smoothstep(0.08, 0.3, s)).mul(0.92));
    const dull = vec3(0.075, 0.06, 0.04);                        // (winter: the leaves gone, the twigs grey-brown)
    k = mix(k, divide ? tgt(dull) : dull, weatherUniforms.winter.mul(isLeaf).mul(0.75));
  }
  // (the trees' crowns hold less of it, on their upper faces only: they stay trees, not snowballs)
  const here = snowAtWorld();
  const cover = leaf ? smoothstep(0.6, 0.92, up).mul(here).mul(0.7) : smoothstep(0.35, 0.75, up).mul(here).mul(0.9);
  return mix(k, tgt(vec3(0.88, 0.91, 0.96)), cover);
}

/** What the weather would be at a place (x, z km) at a time (hours since the start), 0..1 each; `day`: the day of
 * the year (1 January = 0), for the season. */
function weatherAt(atlas, x, z, hours, hour, sunY, day = 172) {
  const names = atlas.biomeNames;
  let dry = 0, wetBonus = 0, cold = 0, reek = 0, marsh = 0;
  const R = 25;
  for (const [dx, dz] of [[0, 0], [R, 0], [-R, 0], [0, R], [0, -R]]) {
    const b = names[atlas.biomeAt(x + dx, z + dz)];
    dry += { desert: 0.42, "semi-desert": 0.26, mediterranean: 0.1, barren: 0.12 }[b] || 0;
    wetBonus += { wetland: 0.06, "ancient-forest": 0.04, ocean: 0.03 }[b] || 0;
    cold += { ice: 18, tundra: 10, alpine: 5, taiga: 3 }[b] || 0;
    reek += b === "blasted" ? 1 : 0;
    marsh += b === "wetland" ? 1 : 0;
  }
  dry /= 5; wetBonus /= 5; cold /= 5; reek /= 5; marsh /= 5;
  // Fronts come in from the sea on the west wind, some 35 km an hour; the west is wetter.
  const n = fbm((x - 35 * hours) / 520, z / 520, hours * 0.035);
  const west = THREE.MathUtils.clamp((-x - 300) / 2000, 0, 0.08);
  // Under the Trees the Blessed Realm is fair: a passing cloud, seldom a soft rain, never a storm (the weather of
  // the Outer Lands comes back with distance from their light, and in whole after the Darkening)
  const blessed = treeLightAt(x, z);
  const wet = n + west + wetBonus - dry - 0.17 * blessed;
  const lat = latitudeAt(z);
  const altM = atlas.heightAt(x, z) / atlas.EX * 1000;
  const diurnal = Math.cos((hour - 15) / 24 * Math.PI * 2) * 4;
  // the seasons: coldest about the 20th of January, warmest in July
  const season = -8 * Math.cos((day - 20) / 365 * Math.PI * 2);
  const meanC = 17 + season - (lat - 38) * 0.75 - altM * 0.0065 - cold;
  const tempC = meanC + diurnal;
  const cloud = THREE.MathUtils.smoothstep(wet, 0.44, 0.6);
  const fall = THREE.MathUtils.smoothstep(wet, 0.56, 0.68);
  const snowy = 1 - THREE.MathUtils.smoothstep(tempC, -1, 2.5);   // (three's smoothstep wants its edges in order)
  const dawn = hour < 12 ? THREE.MathUtils.smoothstep(sunY, -0.2, -0.05) * (1 - THREE.MathUtils.smoothstep(sunY, 0.12, 0.3)) : 0;
  const night = 1 - THREE.MathUtils.smoothstep(sunY, -0.1, 0.05);
  const noReek = 1 - reek;
  return {
    cloud: Math.max(cloud, reek * 0.8),
    rain: fall * (1 - snowy) * noReek,
    snow: fall * snowy * noReek,
    storm: THREE.MathUtils.smoothstep(wet, 0.68, 0.76) * (1 - snowy * 0.6) * noReek * (1 - blessed),
    mist: Math.min(1, (dawn * THREE.MathUtils.smoothstep(wet, 0.36, 0.52) + marsh * (0.35 * night + 0.5 * dawn)) * noReek),
    reek,
    tempC,
    // snow lying through a hard winter, whether or not it is snowing now
    winterSnow: (1 - THREE.MathUtils.smoothstep(meanC, -6, 0.5)) * noReek,
  };
}

const FORCED = {
  dark: { cloud: 0.9, rain: 0, snow: 0, storm: 0, mist: 0, reek: 0.9 },
  clear: { cloud: 0, rain: 0, snow: 0, storm: 0, mist: 0, reek: 0 },
  cloud: { cloud: 0.9, rain: 0, snow: 0, storm: 0, mist: 0.05, reek: 0 },
  rain: { cloud: 0.85, rain: 0.8, snow: 0, storm: 0, mist: 0.1, reek: 0 },
  storm: { cloud: 1, rain: 1, snow: 0, storm: 1, mist: 0.1, reek: 0 },
  snow: { cloud: 0.85, rain: 0, snow: 0.9, storm: 0, mist: 0.15, reek: 0 },
  mist: { cloud: 0.35, rain: 0, snow: 0, storm: 0, mist: 1, reek: 0 },
};

/** A name for the weather, as a traveller would say it. */
export function weatherName(W) {
  if (W.storyName) return W.storyName;
  if (W.reek > 0.5) return t("The reek of Mordor");
  if (W.storm > 0.45) return W.snow > W.rain ? t("Blizzard") : t("Thunderstorm");
  if (W.snow > 0.4) return t("Snow");
  if (W.snow > 0.12) return t("Light snow");
  if (W.rain > 0.5) return t("Rain");
  if (W.rain > 0.12) return t("Showers");
  if (W.mist > 0.45) return t("Mist");
  if (W.cloud > 0.75) return t("Overcast");
  if (W.cloud > 0.35) return t("Clouds");
  if (W.bright > 0.4) return t("Clearing after rain");
  if (W.cloud > 0.1) return t("Fair");
  return t("Clear");
}

// ------------------------------------------------------------- falling things
const P = {
  centre: uniform(new THREE.Vector3()),
  half: uniform(new THREE.Vector3(1, 1, 1)),
  rain: uniform(0), snow: uniform(0),
  wind: uniform(new THREE.Vector2(0.18, 0.05)),   // slant, as a share of the fall
  upright: uniform(1),                             // 1 in a level view .. ~0.2 looking straight down
  dist: uniform(100),
};

/** A world position inside the box about the view, fixed to the land (it doesn't slide as the view moves). */
function boxed(r1, r2, yTop, drift) {
  const size = P.half.mul(2);
  const wx = r1.mul(size.x).add(drift.x), wz = r2.mul(size.z).add(drift.y);
  const x = fract(wx.sub(P.centre.x).div(size.x).add(0.5)).sub(0.5).mul(size.x).add(P.centre.x);
  const z = fract(wz.sub(P.centre.z).div(size.z).add(0.5)).sub(0.5).mul(size.z).add(P.centre.z);
  return vec3(x, yTop, z);
}

function rainSprites(n) {
  const m = new THREE.SpriteNodeMaterial({ transparent: true, depthWrite: false });
  const r1 = hash(instanceIndex), r2 = hash(instanceIndex.add(3)), r3 = hash(instanceIndex.add(7)), r4 = hash(instanceIndex.add(11)), r5 = hash(instanceIndex.add(19));
  const fallT = fract(r3.add(time.mul(r4.mul(0.35).add(1.15))));        // 0 at the top .. 1 at the bottom
  const h = P.half.y.mul(2);
  const y = P.centre.y.add(P.half.y).sub(fallT.mul(h));
  const drift = P.wind.mul(fallT.mul(h));
  m.positionNode = boxed(r1, r2, y, drift);
  m.scaleNode = vec2(P.dist.mul(0.0011), P.dist.mul(0.03).mul(P.upright.mul(0.85).add(0.15)).mul(r4.mul(0.5).add(0.75)));
  m.rotationNode = P.wind.x.mul(-0.9).mul(P.upright);
  const d = uv().sub(0.5).mul(vec2(2, 2));
  const streak = float(1).sub(smoothstep(0.2, 1.0, d.x.abs())).mul(float(1).sub(smoothstep(0.5, 1.0, d.y.abs())));
  m.colorNode = vec3(0.78, 0.83, 0.9).mul(weatherUniforms.light).mul(1.15);
  m.opacityNode = streak.mul(0.32).mul(smoothstep(0.0, 0.05, P.rain.sub(r5.mul(0.98))).mul(1));
  const s = new THREE.Sprite(m);
  s.count = n;
  s.frustumCulled = false;
  s.renderOrder = 20;
  return s;
}

function snowSprites(n) {
  const m = new THREE.SpriteNodeMaterial({ transparent: true, depthWrite: false });
  const r1 = hash(instanceIndex.add(31)), r2 = hash(instanceIndex.add(37)), r3 = hash(instanceIndex.add(41)), r4 = hash(instanceIndex.add(43)), r5 = hash(instanceIndex.add(47));
  const fallT = fract(r3.add(time.mul(r4.mul(0.05).add(0.1))));
  const h = P.half.y.mul(2);
  const y = P.centre.y.add(P.half.y).sub(fallT.mul(h));
  const sway = vec2(sin(time.mul(r4.add(0.6)).add(r1.mul(40))), cos(time.mul(r5.mul(0.8).add(0.5)).add(r2.mul(40)))).mul(P.dist.mul(0.012));
  const drift = P.wind.mul(fallT.mul(h)).mul(2.2).add(sway);
  m.positionNode = boxed(r1, r2, y, drift);
  m.scaleNode = vec2(P.dist.mul(0.0055).mul(r5.mul(0.8).add(0.6)));
  const d = length(uv().sub(0.5)).mul(2);
  m.colorNode = vec3(1, 1, 1).mul(weatherUniforms.light).mul(1.25);
  m.opacityNode = float(1).sub(smoothstep(0.3, 1.0, d)).mul(0.85).mul(smoothstep(0.0, 0.05, P.snow.sub(r5.mul(0.98))));
  const s = new THREE.Sprite(m);
  s.count = n;
  s.frustumCulled = false;
  s.renderOrder = 20;
  return s;
}

// ------------------------------------------------------------------ lightning
/** A jagged forked bolt from the cloud base down to the land, as a flat ribbon turned to the eye. */
function boltGeometry(top, bottom, toEye, width) {
  const pos = [], idx = [];
  const side = new THREE.Vector3().crossVectors(new THREE.Vector3(0, 1, 0), toEye).normalize();
  function strand(a, b, w, depth) {
    const pts = [a.clone()];
    const N = 14, len = a.distanceTo(b);
    for (let i = 1; i < N; i++) {
      const p = a.clone().lerp(b, i / N);
      p.addScaledVector(side, (Math.random() - 0.5) * len * 0.12);
      p.x += (Math.random() - 0.5) * len * 0.04; p.z += (Math.random() - 0.5) * len * 0.04;
      pts.push(p);
    }
    pts.push(b.clone());
    for (let i = 0; i < pts.length; i++) {
      const k = pos.length / 3, ww = w * (1 - i / pts.length * 0.6);
      pos.push(...pts[i].clone().addScaledVector(side, -ww).toArray(), ...pts[i].clone().addScaledVector(side, ww).toArray());
      if (i) idx.push(k - 2, k - 1, k, k - 1, k + 1, k);
      // a fork now and then, shorter and thinner
      if (depth < 2 && i > 2 && i < pts.length - 3 && Math.random() < 0.18) {
        const end = pts[i].clone().add(new THREE.Vector3((Math.random() - 0.5) * len * 0.5, -len * (0.2 + Math.random() * 0.25), (Math.random() - 0.5) * len * 0.2));
        strand(pts[i], end, w * 0.5, depth + 1);
      }
    }
  }
  strand(top, bottom, width, 0);
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
  g.setIndex(idx);
  return g;
}

/**
 * The weather. Each frame `update(dt, ctx)` with ctx = { focus, near, dist, camera, kmPerPx, clock, state } eases the
 * weather toward what the field says for the place in view, and changes the sky cycle's `state` (light, haze).
 */
/** `on`: whether the weather runs at all (quality.js: off by default on phones). Off, the sky stays clear: no rain,
 * snow, storms, mist or rainbows, and the weather over the whole map is no longer worked out. */
export function buildWeather(atlas, params, on = true) {
  weatherUniforms.altK.value = 1000 / atlas.EX;
  const group = new THREE.Group();
  const rain = rainSprites(9000), snow = snowSprites(12000);
  group.add(rain, snow);
  const boltMat = new THREE.MeshBasicNodeMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide });
  const boltK = uniform(0);
  boltMat.colorNode = color(0xdfe8ff).mul(6).mul(boltK);
  boltMat.fog = false;
  const bolt = new THREE.Mesh(new THREE.BufferGeometry(), boltMat);
  bolt.frustumCulled = false;
  bolt.visible = false;
  group.add(bolt);

  // The rainbow: a ring 42 degrees about the point opposite the sun, red outside, violet inside, faint.
  const bowK = uniform(0);
  const bow = (() => {
    const N = 160, pos = [], uvs = [], idx = [];
    const r0 = Math.tan(THREE.MathUtils.degToRad(40.4)), r1 = Math.tan(THREE.MathUtils.degToRad(42.6));
    for (let i = 0; i <= N; i++) {
      const a = (i / N) * Math.PI * 2, c = Math.cos(a), sn = Math.sin(a);
      for (const [r, v] of [[r0, 0], [r1, 1]]) {
        const d = new THREE.Vector3(c * r, sn * r, -1).normalize();
        pos.push(d.x, d.y, d.z); uvs.push(i / N, v);
      }
      if (i) { const k = i * 2; idx.push(k - 2, k - 1, k, k - 1, k + 1, k); }
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
    g.setAttribute("uv", new THREE.Float32BufferAttribute(uvs, 2));
    g.setIndex(idx);
    const m = new THREE.MeshBasicNodeMaterial({ transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide });
    m.fog = false;
    const v = uv().y;
    // the spectrum across the band, soft at its edges
    const spec = vec3(smoothstep(0.45, 0.95, v), smoothstep(0.15, 0.55, v).mul(float(1).sub(smoothstep(0.6, 0.95, v))), float(1).sub(smoothstep(0.1, 0.5, v)))
      .mul(smoothstep(0.0, 0.15, v).mul(float(1).sub(smoothstep(0.85, 1.0, v))));
    m.colorNode = spec.mul(bowK).mul(0.5);
    const mesh = new THREE.Mesh(g, m);
    mesh.frustumCulled = false;
    mesh.renderOrder = 19;
    mesh.visible = false;
    return mesh;
  })();
  group.add(bow);

  const want = MODES.includes(params.get("weather")) ? params.get("weather") : "auto";
  const W = Object.fromEntries(KEYS.map((k) => [k, 0]));       // the weather now, at the place in view
  let T = { ...W }, mode = want, hours = 0, lastHour = null, first = true, enabled = on, mapCleared = false;
  const OFF = Object.fromEntries(KEYS.map((k) => [k, 0]));
  const strikes = [];
  let nextStrike = 4, strikeT = -10, flash = 0, wetness = 0, lying = 0, winterLying = 0, first2 = true;
  const grey = new THREE.Color(), reekCol = new THREE.Color(0x4a3428), tmp = new THREE.Color(), white = new THREE.Color(0xdfe6ff);

  // The weather over the whole map, for the clouds seen from high up: worked out a few rows a frame.
  cloudUniforms.mapSize.value.set(atlas.sizeX, atlas.sizeZ);
  const MW = weatherMap.image.width, MH = weatherMap.image.height, md = weatherMap.image.data;
  let row = 0;
  function mapRows(n, hoursNow, hour, sunY, day) {
    const f = mode === "auto" ? null : FORCED[mode];
    for (let k = 0; k < n; k++, row = (row + 1) % MH) {
      const z = ((row + 0.5) / MH - 0.5) * atlas.sizeZ;
      for (let c = 0; c < MW; c++) {
        const x = ((c + 0.5) / MW - 0.5) * atlas.sizeX;
        const w = f || weatherAt(atlas, x, z, hoursNow, hour, sunY, day);
        const i = (row * MW + c) * 4;
        md[i] = Math.round(255 * w.cloud); md[i + 1] = Math.round(255 * Math.min(1, w.rain + w.snow));
        md[i + 2] = Math.round(255 * w.storm); md[i + 3] = Math.round(255 * (w.reek || 0));
      }
      if (row === MH - 1) weatherMap.needsUpdate = true;
    }
  }

  let qf = null;
  function quick0(focus, dist, dt) {
    const sp = qf ? Math.hypot(focus.x - qf.x, focus.z - qf.y) / Math.max(dt, 1e-3) : 0;
    (qf ||= new THREE.Vector2()).set(focus.x, focus.z);
    return sp > Math.max(8, dist * 0.6);
  }

  function flashAt(t) {
    // a stroke and its return strokes: two or three bright flickers within half a second
    if (t < 0 || t > 1.2) return 0;
    return Math.exp(-t / 0.05) + (t > 0.13 ? 0.75 * Math.exp(-(t - 0.13) / 0.07) : 0) + (t > 0.32 ? 0.45 * Math.exp(-(t - 0.32) / 0.12) : 0);
  }

  let rainMemory = 0, lastFocus = null;
  /**
   * `story`: weather the books give for the place and date in view (story-skies.js), or null: { w (0..1), name,
   * cloud, rain, snow, storm, mist, reek }.
   */
  function update(dt, { focus, near, dist, camera, clock, state: S, story = null }) {
    if (lastHour !== null) { let dh = clock.hour - lastHour; if (dh < -12) dh += 24; hours += Math.max(0, dh); }
    lastHour = clock.hour;
    const hoursNow = hours + (Number(params.get("wseed")) || 0);
    const here = weatherAt(atlas, focus.x, focus.z, hoursNow, clock.hour, S.rawSunY, clock.day);
    if (enabled) { mapRows(first ? MH : 6, hoursNow, clock.hour, S.rawSunY, clock.day); mapCleared = false; }
    else if (!mapCleared) { md.fill(0); weatherMap.needsUpdate = true; mapCleared = true; }
    T = !enabled ? { ...OFF } : mode === "auto" ? { ...here } : { ...FORCED[mode], reek: 0 };
    if (!enabled) rainMemory = 0;
    if (enabled && mode === "auto" && story && story.w > 0) for (const key of KEYS) if (key in story) T[key] = THREE.MathUtils.lerp(T[key], story[key], story.w);
    W.storyName = enabled && mode === "auto" && story && story.w > 0.5 ? story.name : "";
    W.tempC = here.tempC;
    // A bright spell after rain: once the rain has passed, the sun breaks through and the washed air is clear.
    if (W.rain > 0.35 || W.storm > 0.3) rainMemory = 1;
    else rainMemory = Math.max(0, rainMemory - dt / 150);
    if (quick0(focus, dist, dt)) rainMemory = 0;   // (not a rainbow over a place where it never rained)
    T.bright = rainMemory * (1 - THREE.MathUtils.smoothstep(Math.max(T.rain, T.snow), 0.03, 0.2)) * (T.reek > 0.3 ? 0 : 1);
    if (T.bright > 0) T.cloud *= 1 - 0.75 * T.bright;
    const k = first ? 1 : 1 - Math.exp(-dt / 2.5);
    first = false;
    for (const key of KEYS) W[key] += (T[key] - W[key]) * k;

    // What is felt in the view: only close in.
    const e = Object.fromEntries(KEYS.map((key) => [key, W[key] * near]));
    const cl = Math.max(e.cloud, e.rain * 0.9, e.storm);
    const day = 1 - S.night;
    // Lightning in a storm: now and then a stroke, somewhere in the view.
    strikeT += dt;
    if (e.storm > 0.25) {
      nextStrike -= dt * e.storm;
      if (nextStrike <= 0) {
        nextStrike = 1.6 + Math.random() * 5;
        strikeT = 0;
        // (in front of the eye, about the place looked at or beyond it, so the bolt is seen and not only its flash)
        const fwd = new THREE.Vector3(focus.x - camera.position.x, 0, focus.z - camera.position.z);
        if (fwd.lengthSq() < 1e-6) fwd.set(0, 0, -1);
        fwd.normalize();
        const along = (Math.random() - 0.3) * dist * 0.8, across = (Math.random() - 0.5) * dist * 0.9;
        const x = focus.x + fwd.x * along - fwd.z * across, z = focus.z + fwd.z * along + fwd.x * across, g = atlas.heightAt(x, z);
        const r = Math.hypot(along, across);
        strikes.push({ near: THREE.MathUtils.clamp(1 - r / (dist * 0.7), 0, 1), strength: Math.min(1, e.storm * 1.5) });   // (for the thunder)
        const toEye = camera.position.clone().sub(new THREE.Vector3(x, g, z)).setY(0).normalize();
        bolt.geometry.dispose();
        bolt.geometry = boltGeometry(new THREE.Vector3(x, g + dist * 0.55, z), new THREE.Vector3(x, g, z), toEye, dist * 0.005);
      }
    }
    flash = flashAt(strikeT) * Math.min(1, e.storm * 1.5);
    bolt.visible = flash > 0.02;
    boltK.value = Math.min(flash, 1.2);

    // The light under cloud: the sun dimmed, the sky's light grey and even; the haze greyer and closer.
    S.lightI *= Math.max(0.04, 1 - 0.9 * cl - 0.15 * e.reek);
    S.exposure *= 1 - 0.18 * cl - 0.24 * e.storm;   // (a thunderstorm darkens the day)
    S.hemiI *= 1 + 0.25 * cl;
    const lum = S.hemiSky.r * 0.3 + S.hemiSky.g * 0.55 + S.hemiSky.b * 0.15;
    S.hemiSky.lerp(grey.setRGB(lum * 0.95, lum, lum * 1.08), cl * 0.75);
    const fl = S.fog.r * 0.3 + S.fog.g * 0.55 + S.fog.b * 0.15;
    const dim = 1 - 0.3 * e.rain - 0.25 * e.storm;
    S.fog.lerp(grey.setRGB(fl * 0.88 * dim, fl * 0.92 * dim, fl * 0.97 * dim), cl * 0.8);
    S.fog.lerp(tmp.copy(reekCol).multiplyScalar(0.35 + 0.65 * day), e.reek * 0.75);
    S.hemiSky.lerp(tmp.setRGB(0.55, 0.4, 0.32).multiplyScalar(0.4 + 0.6 * day), e.reek * 0.6);
    S.lightCol.lerp(tmp.setRGB(1, 0.6, 0.4), e.reek * 0.6);
    S.env *= (1 - 0.45 * cl) * (1 - 0.55 * e.reek);
    // the reek, or the Darkness out of Mordor: a brown dusk at noon (RotK V-1, V-4)
    S.exposure *= 1 - 0.32 * e.reek;
    S.hemiI *= 1 - 0.4 * e.reek;
    // mist: the land fades white close by; snow lightens the air
    S.fog.lerp(tmp.setRGB(0.8, 0.82, 0.84).multiplyScalar(0.25 + 0.75 * day), Math.max(e.mist * 0.7, e.snow * 0.5));
    S.hemiI += flash * 2.2;
    S.hemiSky.lerp(white, Math.min(1, flash));
    S.fog.lerp(white, Math.min(0.6, flash * 0.4));
    // Haze density (per km), measured against the view's distance so it reads the same close in or further out.
    const fogK = (0.04 * cl + 0.2 * e.rain + 0.32 * e.snow + 0.5 * e.mist + 0.22 * e.reek) * (1 - 0.6 * e.bright);
    // after rain: the sun a little stronger, the colours fresher (see `clearAir` below)
    S.lightI *= 1 + 0.12 * e.bright;
    // The ground wets in rain over a minute and dries more slowly. Wet ground and lying snow belong to the place:
    // flying fast or far to somewhere else, or seen from high up, they are that place's own at once.
    const speed = lastFocus ? Math.hypot(focus.x - lastFocus.x, focus.z - lastFocus.z) / Math.max(dt, 1e-3) : 0;
    (lastFocus ||= new THREE.Vector2()).set(focus.x, focus.z);
    const quick = speed > Math.max(8, dist * 0.6) || near < 0.3;
    const tauK = (t) => (quick ? 1.5 : t);
    const rainNow = Math.max(W.rain, W.storm * 0.8);
    wetness += (rainNow - wetness) * (1 - Math.exp(-dt / tauK(rainNow > wetness ? 25 : 70)));
    weatherUniforms.wet.value = wetness * near;
    // Snow settles over a minute or two of snowfall, and melts slowly once it stops (faster if it turns to rain).
    // (and in a hard winter it lies anyway: that is already there when you arrive)
    const snowNow = W.snow;
    const winterNow = here.winterSnow;   // (the season's, whatever the weather chosen for today)
    winterLying += (winterNow - winterLying) * (first2 ? 1 : 1 - Math.exp(-dt / 4));
    first2 = false;
    lying += (snowNow - lying) * (1 - Math.exp(-dt / tauK(snowNow > lying ? 45 : W.rain > 0.2 ? 30 : 120)));
    weatherUniforms.snowy.value = Math.max(lying, winterLying) * near;
    weatherUniforms.fresh.value = lying * near;
    weatherUniforms.near.value = 1 - THREE.MathUtils.smoothstep(dist, 1600, 3200);
    const seasonNow = 17 - 8 * Math.cos((clock.day - 20) / 365 * Math.PI * 2);
    weatherUniforms.seasonC.value += (seasonNow - weatherUniforms.seasonC.value) * Math.min(1, dt / 1.2);
    // The light on clouds, smoke and spray: the sun's share and the sky's.
    weatherUniforms.light.value.copy(S.lightCol).multiplyScalar(Math.min(1, S.lightI / 3.5) * 0.7)
      .add(tmp.copy(S.hemiSky).multiplyScalar(Math.min(1.4, S.hemiI * 2.0) * 0.45));

    // Rain and snow fill a box about the view, between the eye and the point looked at.
    const show = e.rain > 0.01 || e.snow > 0.01;
    rain.visible = e.rain > 0.01;
    snow.visible = e.snow > 0.01;
    if (show) {
      const t = new THREE.Vector3().lerpVectors(camera.position, focus, 0.55);
      P.centre.value.copy(t);
      P.half.value.set(dist * 0.75, dist * 0.45, dist * 0.75);
      P.dist.value = dist;
      P.rain.value = e.rain;
      P.snow.value = e.snow;
      const elev = Math.asin(THREE.MathUtils.clamp((camera.position.y - focus.y) / Math.max(dist, 1e-6), -1, 1));
      P.upright.value = THREE.MathUtils.clamp(Math.cos(elev) * 1.25, 0.2, 1);
      P.wind.value.set(0.12 + 0.25 * e.storm, 0.04);
    }
    // (the grade: colours drained under heavy cloud)
    const gloom = Math.min(1, 0.45 * cl + 0.35 * e.storm + 0.3 * e.reek) - 0.25 * e.bright;
    // The rainbow: in the bright spell, with the sun low behind the eye (it stands 42 degrees from the point opposite the sun).
    const sunUp = S.rawSunY;
    const bowW = e.bright * day * THREE.MathUtils.smoothstep(sunUp, 0.02, 0.1) * (1 - THREE.MathUtils.smoothstep(sunUp, 0.5, 0.66));
    bow.visible = bowW > 0.01;
    if (bow.visible) {
      bowK.value = bowW;
      bow.position.copy(camera.position);
      bow.quaternion.setFromUnitVectors(new THREE.Vector3(0, 0, -1), new THREE.Vector3(-S.sunDir.x, -S.sunDir.y, -S.sunDir.z));
      bow.scale.setScalar(dist * 0.42);   // (between the eye and the land: the rain it shines in is near)
    }
    return { fogK, cloudCover: cl, flash, gloom, bright: e.bright };
  }

  return {
    group, W, update,
    /** Lightning strokes since last asked: { near 0..1, strength 0..1 } each. */
    takeStrikes() { return strikes.splice(0); },
    get mode() { return mode; },
    get enabled() { return enabled; },
    set enabled(v) { enabled = !!v; },
    set mode(m) { mode = m; },
    nextMode() { mode = MODES[(MODES.indexOf(mode) + 1) % MODES.length]; return mode; },
  };
}
