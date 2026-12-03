// Day and night over Middle-earth: the sun on its true path for the place in view, the moon and the stars by night.
//
// The sun's path is worked out for the latitude under the view. Tolkien put Hobbiton at about the latitude of
// Oxford and Minas Tirith at about that of Florence (Letters 294): some 52 and 44 degrees north, 960 km apart
// on this map, so a degree of latitude is ~120 km along its z axis (north is -z, east is +x).
//
// Far out the atlas stays a map in its fixed north-west light: the hours belong to the living land close in.
import * as THREE from "three/webgpu";
import {
  Fn, uniform, vec3, float, mix, smoothstep, normalize, positionLocal, dot, clamp, floor, fract, hash, sin, time,
  length, max, pow, cross, sqrt, exp, abs, mx_fractal_noise_float, If,
} from "three/tsl";

const LAT_HOBBITON = 51.75, Z_HOBBITON = -506, DEG_PER_KM = (51.75 - 43.8) / (456 + 506);
// The latitudes are anchored in the Third Age atlas's frame (Hobbiton at Oxford's, Minas Tirith at Florence's: Letter
// 294). Another atlas (Beleriand) has its own centre: main.js sets how far its z lies from the Third Age's.
let zShift = 0;
export const frameShift = uniform(0);
/** `dz`: km to add to this atlas's z for the Third Age atlas's z (from the atlases' origin_km). */
export function setFrameShift(dz) { zShift = dz; frameShift.value = dz; }
/** Latitude (degrees north) of a point of the map. */
export const latitudeAt = (z) => LAT_HOBBITON - (z + zShift - Z_HOBBITON) * DEG_PER_KM;
/** The same in a shader, for a z node. */
export const latitudeNode = (z) => float(LAT_HOBBITON).sub(z.add(frameShift).sub(Z_HOBBITON).mul(DEG_PER_KM));

/** Direction toward a body (unit vector, scene axes) for an hour angle (hours from its noon), declination and latitude. */
function bodyDir(hourAngleH, declDeg, latDeg, out) {
  const H = THREE.MathUtils.degToRad(hourAngleH * 15), d = THREE.MathUtils.degToRad(declDeg), f = THREE.MathUtils.degToRad(latDeg);
  // horizontal coordinates: up, east, north
  const up = Math.sin(f) * Math.sin(d) + Math.cos(f) * Math.cos(d) * Math.cos(H);
  const east = -Math.cos(d) * Math.sin(H);
  const north = Math.cos(f) * Math.sin(d) - Math.sin(f) * Math.cos(d) * Math.cos(H);
  return out.set(east, up, -north).normalize();
}

// The look at key heights of the sun (its direction's y): the land's light, the sky's light, the haze.
const C = (h) => new THREE.Color(h);
const KEYS = [
  // y,   sun colour,        sun, hemi sky,        hemi ground,     hemi, fog,              env,  exposure
  // (by night a moonlit blue the eye can still read the land in, as in a film's night: not black)
  [-0.35, C(0xa8bcff), 0.0, C(0x5a72b8), C(0x2a3040), 1.5, C(0x24304c), 0.0, 1.12],
  [-0.12, C(0xa8bcff), 0.0, C(0x6478b0), C(0x2c2e3c), 1.35, C(0x34405e), 0.05, 1.06],
  [-0.03, C(0xffb080), 0.0, C(0x8e96c0), C(0x3a3a46), 0.9, C(0x7d7c96), 0.14, 0.95],
  [0.04, C(0xffc896), 1.7, C(0xbcc6de), C(0x5a5448), 0.6, C(0xd2c0b6), 0.3, 0.87],
  [0.16, C(0xffd6aa), 3.0, C(0xd8d6e2), C(0x6b5a45), 0.38, C(0xcbc6c8), 0.4, 0.83],
  [0.4, C(0xffe4c4), 3.5, C(0xc8daf0), C(0x6b5e45), 0.35, C(0xbfcbd6), 0.45, 0.82],
  [1.0, C(0xfff0de), 3.7, C(0xc8daf0), C(0x6b5e45), 0.35, C(0xbfcbd6), 0.45, 0.82],
];
const MAP_LOOK = { sunDir: new THREE.Vector3(-0.42, 0.62, -0.66).normalize(), sunCol: C(0xffeed8), sunI: 3.6,
  hemiSky: C(0xc8daf0), hemiGround: C(0x6b5e45), hemiI: 0.35, fog: C(0xbfcbd6), env: 0.45, exposure: 0.82 };

function lookAt(y, out) {
  let i = 0;
  while (i < KEYS.length - 2 && y > KEYS[i + 1][0]) i++;
  const a = KEYS[i], b = KEYS[i + 1];
  const t = THREE.MathUtils.smoothstep(y, a[0], b[0]);
  out.sunCol.copy(a[1]).lerp(b[1], t);
  out.sunI = THREE.MathUtils.lerp(a[2], b[2], t);
  out.hemiSky.copy(a[3]).lerp(b[3], t);
  out.hemiGround.copy(a[4]).lerp(b[4], t);
  out.hemiI = THREE.MathUtils.lerp(a[5], b[5], t);
  out.fog.copy(a[6]).lerp(b[6], t);
  out.env = THREE.MathUtils.lerp(a[7], b[7], t);
  out.exposure = THREE.MathUtils.lerp(a[8], b[8], t);
  return out;
}

export const nightUniforms = {
  sun: uniform(new THREE.Vector3(0, 1, 0)),
  moon: uniform(new THREE.Vector3(0, -1, 0)),
  night: uniform(0),             // 0 by day .. 1 in full night (the stars' strength)
  veil: uniform(0),              // cloud cover hiding the stars
  flash: uniform(0),             // lightning lighting the clouds
  sunShown: uniform(1),          // the sun's disc: shown close in, where the hours are lived
  overcast: uniform(0),          // cloud over the whole sky (0..1)
  cloudCol: uniform(new THREE.Color(0.6, 0.62, 0.65)),
};

/** The night sky: a deep blue dome, two fields of stars, a faint band of the heavens, and the moon. Added over the day sky. */
function nightDome() {
  const m = new THREE.MeshBasicNodeMaterial({ side: THREE.BackSide, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending });
  m.fog = false;
  const d = normalize(positionLocal);
  const stars = (k, thresh, bright) => {
    const q = d.mul(k), cell = floor(q), r = hash(cell.x.add(cell.y.mul(157)).add(cell.z.mul(113)));
    const jit = vec3(hash(cell.x.add(7.1).add(cell.y.mul(3))), hash(cell.y.add(1.3).add(cell.z.mul(5))), hash(cell.z.add(4.7).add(cell.x.mul(11))));
    const off = fract(q).sub(jit.mul(0.6).add(0.2)).length();
    const tw = sin(time.mul(r.mul(3).add(1.5)).add(r.mul(80))).mul(0.25).add(0.75);
    return smoothstep(0.16, 0.0, off).mul(smoothstep(thresh, 1, r)).mul(bright).mul(tw);
  };
  const horizonUp = clamp(d.y, 0, 1);
  // the heavens' band: a great circle tilted across the sky, mottled
  const bandN = normalize(vec3(0.45, 0.35, 0.82));
  const band = exp(dot(d, bandN).mul(dot(d, bandN)).mul(-22)).mul(mx_fractal_noise_float(d.mul(9), 4, 2, 0.55).mul(0.6).add(0.55)).max(0);
  let col = mix(vec3(0.11, 0.15, 0.27), vec3(0.025, 0.04, 0.09), pow(horizonUp, 0.6));     // deep blue, paler to the horizon
  const starLight = stars(160, 0.965, 2.6).add(stars(330, 0.93, 1.0)).add(band.mul(0.08)).mul(smoothstep(0.0, 0.12, d.y));
  col = col.add(vec3(0.9, 0.93, 1.0).mul(starLight));
  // The moon: a disc lit from the sun's side, with a soft halo.
  const mo = nightUniforms.moon, R = 0.016;
  const md = dot(d, mo);
  const u = normalize(cross(mo, vec3(0, 1, 0)).add(vec3(0.0001, 0, 0))), v = cross(u, mo);
  const px = dot(d, u).div(R), py = dot(d, v).div(R), rr = px.mul(px).add(py.mul(py));
  const disc = Fn(() => {
    const c = vec3(0).toVar();
    If(md.greaterThan(0.99).and(rr.lessThan(1.0)), () => {
      const n = normalize(u.mul(px).add(v.mul(py)).sub(mo.mul(sqrt(float(1).sub(rr)))));
      const lit = clamp(dot(n, nightUniforms.sun).mul(3).add(0.5), 0.04, 1);   // (lit on the side toward the sun)
      const mare = mx_fractal_noise_float(vec3(px, py, 0).mul(2.2), 3, 2, 0.5).mul(0.35).add(0.85);
      c.assign(vec3(1.0, 0.97, 0.9).mul(mare).mul(lit).mul(smoothstep(1.0, 0.9, rr)).mul(2.2));
    });
    return c;
  })();
  const halo = smoothstep(0.985, 1.0, md).pow(3).mul(0.35).add(smoothstep(0.9, 1.0, md).pow(4).mul(0.12));
  const moonUp = smoothstep(-0.02, 0.06, mo.y);
  col = col.mul(float(1).sub(nightUniforms.veil.mul(0.85))).add(disc.add(vec3(0.75, 0.8, 0.95).mul(halo)).mul(moonUp)
    .mul(float(1).sub(nightUniforms.veil.mul(0.7))));
  // lightning: the whole sky lit from within the clouds
  col = col.add(vec3(0.55, 0.6, 0.75).mul(nightUniforms.flash).mul(smoothstep(-0.05, 0.3, d.y)));
  m.colorNode = col.mul(nightUniforms.night.max(nightUniforms.flash.mul(0.6)));
  m.opacityNode = float(1);
  const mesh = new THREE.Mesh(new THREE.SphereGeometry(1, 48, 24), m);
  mesh.scale.setScalar(20000);
  mesh.renderOrder = -1;
  mesh.frustumCulled = false;
  return mesh;
}

/**
 * The sun itself, as a body in the sky: a disc larger than life (as the moon is), golden high up, swelling orange and
 * red toward the horizon, with a glow about it. Behind the land, so the hills hide it at rising and setting; dimmed by
 * cloud. (The sky's own disc is the true size, a speck at this field of view.)
 */
function sunBody() {
  // (painted over the sky, not added to it: the sky about the sun is already near white, and added light only spread
  // the white further; a solid golden disc reads as the sun)
  const m = new THREE.MeshBasicNodeMaterial({ side: THREE.BackSide, transparent: true, depthWrite: false });
  m.fog = false;
  const d = normalize(positionLocal), s = nightUniforms.sun;
  const c = dot(d, s), ang = sqrt(max(float(0), float(2).mul(float(1).sub(c))));   // (the angle from the sun's centre)
  const low = float(1).sub(smoothstep(0.0, 0.3, s.y));                               // 1 at the horizon .. 0 high up
  const R = float(0.021).mul(low.mul(0.18).add(1));                                  // (a little larger near the horizon)
  const disc = smoothstep(R, R.mul(0.92), ang);
  const rim = smoothstep(R.mul(0.35), R, ang).mul(disc);                             // (a deeper colour at the edge)
  const glow = exp(ang.div(R).sub(1).max(0).mul(-1.6)).mul(0.45).mul(float(1).sub(disc));
  // (a storybook gold, deep enough to stand out against the white glare about it: brighter only washed it pale)
  const core = mix(vec3(1.9, 1.05, 0.16), vec3(1.7, 0.5, 0.07), low.pow(1.5));
  const edge = mix(vec3(1.6, 0.66, 0.08), vec3(1.3, 0.3, 0.04), low);
  const halo = mix(vec3(1.7, 1.05, 0.35), vec3(1.6, 0.55, 0.15), low);
  const up = smoothstep(-0.045, 0.005, s.y);                                         // (gone below the horizon)
  const clear = float(1).sub(nightUniforms.veil.mul(0.95));
  m.colorNode = mix(halo, mix(core, edge, rim.mul(0.6)), disc);
  m.opacityNode = disc.max(glow).mul(up).mul(clear).mul(nightUniforms.sunShown);
  const mesh = new THREE.Mesh(new THREE.SphereGeometry(1, 64, 32), m);
  mesh.scale.setScalar(19000);
  mesh.frustumCulled = false;
  return mesh;
}

/**
 * Cloud over the whole sky: the sky drawn over in the colour of the haze, so under heavy cloud and in a storm the sky
 * goes grey and dark with the air below it (the sky's own model knows only clear air). A little lighter low down.
 */
function overcast() {
  const m = new THREE.MeshBasicNodeMaterial({ side: THREE.BackSide, transparent: true, depthWrite: false });
  m.fog = false;
  const d = normalize(positionLocal);
  m.colorNode = nightUniforms.cloudCol.mul(float(1).add(float(1).sub(smoothstep(0.0, 0.5, d.y)).mul(0.12)));
  m.opacityNode = nightUniforms.overcast.mul(smoothstep(-0.2, 0.0, d.y).mul(0.15).add(0.85));
  const mesh = new THREE.Mesh(new THREE.SphereGeometry(1, 32, 16), m);
  mesh.scale.setScalar(19500);
  mesh.renderOrder = -2;
  mesh.frustumCulled = false;
  return mesh;
}

/**
 * The clock and the light. `hour` runs 0..24 (12 = the sun due south); one day passes in `dayLength` seconds.
 * Each frame `update(dt, focus, live)` works out the look for the place in view (`live`: 1 close in, 0 for the
 * fixed light of the far map) into `state`, which the weather then changes; `apply()` sets it on the scene.
 */
export function buildSkyCycle({ renderer, scene, sky, envScene, envSky, pmrem, sun, hemi, params }) {
  const clock = {
    hour: params.has("hour") ? Number(params.get("hour")) : 15.5,
    playing: !params.has("pause"),
    dayLength: Number(params.get("daylen")) || 16 * 60,       // seconds for a whole day: an hour is 40 s
    day: 172,                                                  // the day of the year (1 January = 0): the season
    year: 3018,                                                // the year of the Third Age (for the story's dates)
  };
  if (params.has("day")) clock.day = Number(params.get("day"));
  const dome = nightDome();
  scene.add(dome);
  const sunDisc = sunBody(), cloudSky = overcast();
  scene.add(sunDisc, cloudSky);
  sky.showSunDisc.value = 0;
  const S = {
    sunDir: new THREE.Vector3(), moonDir: new THREE.Vector3(), lightDir: new THREE.Vector3(),
    sunCol: new THREE.Color(), sunI: 0, hemiSky: new THREE.Color(), hemiGround: new THREE.Color(), hemiI: 0,
    fog: new THREE.Color(), env: 0, exposure: 0.82, night: 0, live: 1, lat: 50, rawSunY: 0,
    lightCol: new THREE.Color(), lightI: 0, skySun: new THREE.Vector3(),
  };
    const moonLook = new THREE.Color(0xa9bcff);
  const envTarget = { rt: null, at: new THREE.Vector3(9, 9, 9), t: 0 };

  function update(dt, focus, live) {
    if (clock.playing) clock.hour = (clock.hour + dt * 24 / clock.dayLength) % 24;
    S.live = live;
    S.lat = THREE.MathUtils.clamp(latitudeAt(focus.z), 20, 70);
    // the sun's declination through the year: high at midsummer, low at midwinter
    const decl = 23.44 * Math.sin((clock.day - 80) / 365 * Math.PI * 2);
    bodyDir(clock.hour - 12, decl, S.lat, S.sunDir);
    // The moon: about full, so opposite the sun, a little behind it.
    bodyDir(clock.hour - 0.8, -decl * 0.8, S.lat, S.moonDir);
    S.rawSunY = S.sunDir.y;
    lookAt(S.sunDir.y, S);
    S.night = 1 - THREE.MathUtils.smoothstep(S.sunDir.y, -0.16, 0.0);
    // One light casts the shadows: the sun by day, the moon by night. They swap while both are faint.
    const moonI = 1.5 * S.night * THREE.MathUtils.smoothstep(S.moonDir.y, 0.0, 0.18);
    if (S.sunDir.y > -0.03) { S.lightDir.copy(S.sunDir); S.lightCol.copy(S.sunCol); S.lightI = S.sunI; }
    else { S.lightDir.copy(S.moonDir); S.lightCol.copy(moonLook); S.lightI = moonI; }
    // (never lower than ~10 degrees: the shadow cascades smear at grazing angles, and the land fills with shadow)
    if (S.lightDir.y < 0.17) { S.lightDir.y = 0.17; S.lightDir.normalize(); }
    // Far out: the map's own fixed light.
    if (live < 1) {
      const k = 1 - live;
      S.lightDir.lerp(MAP_LOOK.sunDir, k).normalize();
      S.lightCol.lerp(MAP_LOOK.sunCol, k);
      S.lightI = THREE.MathUtils.lerp(S.lightI, MAP_LOOK.sunI, k);
      S.hemiSky.lerp(MAP_LOOK.hemiSky, k); S.hemiGround.lerp(MAP_LOOK.hemiGround, k);
      S.hemiI = THREE.MathUtils.lerp(S.hemiI, MAP_LOOK.hemiI, k);
      S.fog.lerp(MAP_LOOK.fog, k);
      S.env = THREE.MathUtils.lerp(S.env, MAP_LOOK.env, k);
      S.exposure = THREE.MathUtils.lerp(S.exposure, MAP_LOOK.exposure, k);
      S.night *= live;
      S.skySun.copy(S.sunDir).lerp(MAP_LOOK.sunDir, k).normalize();
    } else S.skySun.copy(S.sunDir);
    return S;
  }

  /** Set the look on the scene (after the weather has had its say). */
  function apply(camera) {
    sun.position.copy(S.lightDir).multiplyScalar(2000);
    sun.color.copy(S.lightCol);
    sun.intensity = S.lightI;
    hemi.color.copy(S.hemiSky);
    hemi.groundColor.copy(S.hemiGround);
    hemi.intensity = S.hemiI;
    sky.sunPosition.value.copy(S.skySun);
    scene.environmentIntensity = S.env;
    renderer.toneMappingExposure = S.exposure;
    nightUniforms.sun.value.copy(S.sunDir);
    nightUniforms.moon.value.copy(S.moonDir);
    nightUniforms.night.value = S.night;
    dome.position.copy(camera.position);
    dome.visible = sky.visible && (S.night > 0.002 || nightUniforms.flash.value > 0.002);
    sunDisc.position.copy(camera.position);
    cloudSky.position.copy(camera.position);
    nightUniforms.cloudCol.value.copy(S.fog);
    cloudSky.visible = sky.visible && nightUniforms.overcast.value > 0.01;
    nightUniforms.sunShown.value = S.live;
    sunDisc.visible = sky.visible && S.live > 0.01 && S.sunDir.y > -0.05 && nightUniforms.veil.value < 0.98;
    // The sky's light on the land (reflections, sheen): drawn again when the sun has moved a little.
    envTarget.t += 1;
    if (envTarget.at.distanceToSquared(S.skySun) > 4e-4 && envTarget.t > 20) {
      envTarget.at.copy(S.skySun);
      envTarget.t = 0;
      envSky.sunPosition.value.copy(S.skySun);
      // (into the same target each time: no new textures)
      envTarget.rt = pmrem.fromScene(envScene, 0, 0.1, 1000, { renderTarget: envTarget.rt });
      scene.environment = envTarget.rt.texture;
    }
  }

  /** Cloud cover hides the stars and the moon; lightning lights the sky. */
  function veil(cover, flash = 0) {
    nightUniforms.veil.value = cover; nightUniforms.flash.value = flash;
    // (a sky of broken cloud keeps its blue; only heavy cloud covers it)
    nightUniforms.overcast.value = THREE.MathUtils.smoothstep(cover, 0.35, 0.95) * 0.92 * S.live;
  }

  return { clock, state: S, update, apply, veil, dome };
}

/** A name for the hour, by the sun's height (so it matches what is seen) and by morning or afternoon. */
export function hourName(hour, sunY) {
  const am = hour < 12;
  if (Math.abs(hour - 12) < 1.0 && sunY > 0.3) return "Midday";
  if (sunY < -0.22) return hour > 22.5 || hour < 1.5 ? "Midnight" : "Night";
  if (sunY < -0.05) return am ? "Before dawn" : "Dusk";
  if (sunY < 0.1) return am ? "Sunrise" : "Sunset";
  if (sunY < 0.35) return am ? "Morning" : hour < 15 ? "Afternoon" : "Evening";
  return am ? "Morning" : "Afternoon";
}

const MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
const MDAYS = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31];
/** "23 September" for a day of the year (1 January = 0). The books give their dates in our months (RotK Appendix D). */
export function dateName(day, short = false) {
  let d = ((Math.round(day) % 365) + 365) % 365, m = 0;
  while (d >= MDAYS[m]) { d -= MDAYS[m]; m++; }
  if (m === 5 && d >= 20 && d <= 22) return "Midsummer";
  if (m === 11 && d >= 20 && d <= 22) return "Midwinter";
  return `${d + 1} ${short ? MONTHS[m].slice(0, 3) : MONTHS[m]}`;
}
/** The day of the year of a date such as "TA 3018, 23 September" (and the year), or null. */
export function parseDate(text) {
  const m = /TA\s*(\d+)\s*,\s*(\d+)\s+([A-Za-z]+)/.exec(String(text || ""));
  if (!m) return null;
  const mi = MONTHS.findIndex((n) => n.toLowerCase().startsWith(m[3].toLowerCase().slice(0, 3)));
  if (mi < 0) return null;
  let day = Number(m[2]) - 1;
  for (let k = 0; k < mi; k++) day += MDAYS[k];
  return { year: Number(m[1]), day: Math.min(day, 364) };
}

/** The hour the sun sets on a day of the year at a latitude (degrees); it rises at 24 minus that. */
export function sunsetHour(day, lat) {
  const d = THREE.MathUtils.degToRad(23.44 * Math.sin((day - 80) / 365 * Math.PI * 2)), f = THREE.MathUtils.degToRad(lat);
  const c = THREE.MathUtils.clamp(-Math.tan(f) * Math.tan(d), -1, 1);
  return 12 + THREE.MathUtils.radToDeg(Math.acos(c)) / 15;
}
