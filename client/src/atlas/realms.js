// The realms of an age as a political map (data/realms, via meta.history; pipeline/realms.py, docs/REALMS.md). Its
// history is told in moments: for each, the realms that stood then are washed over the land in their colours, deeper
// in a band along their borders, the borders inked, the realms named across their lands; the hosts that moved are
// drawn as the battles' arrows and what befell as their marks; a caption tells it (read aloud if asked). A timeline
// on the card goes to any moment; playing, each is held a while and the next comes.
//
// The wash is drawn by the ground's own shader (ground-material.js: one texture, `atlas.politicalTex`, sampled only
// while a moment is shown), so it lies on the land itself, over hills and into valleys, and leaves the sea and the lakes.
import * as THREE from "three/webgpu";
import { arrowMesh, ICON, zoomW } from "./battles.js";
import { groundUniforms } from "./ground-material.js";
import { quality } from "./quality.js";
import { canSpeak, speak, stopSpeaking, isSpeaking } from "../speech.js";
import { t, LANG } from "../i18n.js";
import { peekOnPhone } from "./card-peek.js";
import { askShare, shareButton } from "./share.js";
import { findStory, slugOf } from "./story-slug.js";
import { momentYears } from "./period.js";

const L = (o) => (o && typeof o === "object" ? o[LANG] ?? o.en : o ?? "");
const LIFT = 1.4;              // km over the land, for the marks
const GROW = 2600, STAGGER = 700;
const DWELL = 16000;           // ms a moment is held, at least, once drawn (playing)
const PITCH = 60;
const FADE_OUT = 260, FADE_IN = 700;
const INK = [0x2a / 255, 0x1d / 255, 0x12 / 255];
const BAND = 7;                // texels: the depth of the stronger band inside a border
const WASH = 0.4, BAND_A = 0.4, INK_A = 0.95, HATCH_A = 0.08;

const lin = (c) => Math.pow(c / 255, 2.2);
const hexLin = (h) => { const n = parseInt(h.slice(1), 16); return [lin(n >> 16), lin((n >> 8) & 255), lin(n & 255)]; };

/**
 * The political map's texture, made before the ground's material (which samples it), so made whether or not the
 * history is opened: an RGBA8 map over the whole sheet, two cells of the 1.2 km land grid a texel (three on the light
 * tier), written again for each moment. Null for a sheet without a history.
 */
export function politicalTexture(atlas) {
  const meta = atlas.meta;
  if (!meta.history?.stories?.length) return null;
  const k = quality.tier === "low" ? 3 : 2;
  const W = Math.ceil(meta.width / k), H = Math.ceil(meta.height / k), res = meta.res_km * k;
  const data = new Uint8Array(W * H * 4);
  const tex = new THREE.DataTexture(data, W, H, THREE.RGBAFormat, THREE.UnsignedByteType);
  tex.colorSpace = THREE.NoColorSpace;
  tex.minFilter = tex.magFilter = THREE.NearestFilter;     // (read texel by texel by the ground's shader)
  tex.generateMipmaps = false;
  tex.needsUpdate = true;
  // (the sea and the lakes, from the land-type grid: the wash leaves them, and the coasts edge the realms)
  const wet = new Set(["ocean", "lake"].map((n) => (meta.biomes || []).indexOf(n)).filter((i) => i >= 0));
  const g = atlas.biomeGrid, water = new Uint8Array(W * H);
  if (g) for (let r = 0; r < H; r++) for (let c = 0; c < W; c++) {
    const gr = Math.min(g.height - 1, r * k + (k >> 1)), gc = Math.min(g.width - 1, c * k + (k >> 1));
    water[r * W + c] = wet.has(g.data[gr * g.width + gc]) ? 1 : 0;
  }
  atlas.politicalTex = tex;
  return { tex, data, W, H, res, water };
}

/** The texels inside a ring (km), as row spans [r, c0, c1, ...]: an even-odd scanline fill through the cells' centres. */
function spans(ring, P) {
  const [sx, sz] = P.size;
  const pts = ring.map(([x, z]) => [(x + sx / 2) / P.res, (z + sz / 2) / P.res]);
  let y0 = Infinity, y1 = -Infinity;
  for (const p of pts) { y0 = Math.min(y0, p[1]); y1 = Math.max(y1, p[1]); }
  const out = [], xs = [];
  for (let r = Math.max(0, Math.floor(y0)); r <= Math.min(P.H - 1, Math.ceil(y1)); r++) {
    const y = r + 0.5;
    xs.length = 0;
    for (let i = 0, j = pts.length - 1; i < pts.length; j = i++) {
      const [xa, ya] = pts[i], [xb, yb] = pts[j];
      if ((ya > y) !== (yb > y)) xs.push(xa + (y - ya) * (xb - xa) / (yb - ya));
    }
    xs.sort((a, b) => a - b);
    for (let q = 0; q + 1 < xs.length; q += 2) {
      const c0 = Math.max(0, Math.ceil(xs[q] - 0.5)), c1 = Math.min(P.W - 1, Math.floor(xs[q + 1] - 0.5));
      if (c1 >= c0) out.push(r, c0, c1);
    }
  }
  return out;
}

/**
 * Paint one moment into the texture: each realm's lands in order (a later one over an earlier), a wash of its colour,
 * deeper within BAND texels of its border or coast, hatched for a land held in name, fought over or occupied; an ink
 * line where two realms meet, or a realm and the unclaimed land. Returns each realm's pole (the texel deepest inside
 * it, where its name goes unless the data sets a point) and how deep that is, in km.
 */
function paint(P, H, m, landSpans) {
  const { W, H: Ht, data, water } = P;
  const n = W * Ht;
  const ids = new Uint8Array(n);
  m.realms.forEach((r, e) => {
    for (const lid of r.lands) {
      const sp = landSpans(lid);
      for (let q = 0; q < sp.length; q += 3) ids.fill(e + 1, sp[q] * W + sp[q + 1], sp[q] * W + sp[q + 2] + 1);
    }
  });
  // (a realm of several entries, its own and one it holds in name: no ink between them; the water is -1)
  const names = [...new Set(m.realms.map((r) => r.realm))];
  const kOf = new Int16Array(256);
  kOf[255] = -1;
  m.realms.forEach((r, e) => { kOf[e + 1] = names.indexOf(r.realm) + 1; });
  for (let i = 0; i < n; i++) if (water[i]) ids[i] = 255;
  // distance (texels) from a border or coast, chamfered (1, 1.4); the sheet's edges count as a border (for the poles)
  const d = new Float32Array(n).fill(1e6), ink = new Uint8Array(n);
  const OFF = [-1, 1, -W, W, -W - 1, -W + 1, W - 1, W + 1];
  for (let r = 0; r < Ht; r++) for (let c = 0; c < W; c++) {
    const i = r * W + c, a = ids[i];
    if (a === 255 || r === 0 || c === 0 || r === Ht - 1 || c === W - 1) { d[i] = 0; continue; }
    const ka = kOf[a];
    for (let q = 0; q < 8; q++) {
      const kb = kOf[ids[i + OFF[q]]];
      if (kb === ka) continue;
      d[i] = 0;
      if (kb !== -1) { ink[i] = 1; break; }   // (land against land: a border, inked; against the water: a coast, not)
    }
  }
  for (let r = 0; r < Ht; r++) for (let c = 0; c < W; c++) {
    const i = r * W + c;
    let v = d[i];
    if (c > 0) v = Math.min(v, d[i - 1] + 1);
    if (r > 0) { v = Math.min(v, d[i - W] + 1); if (c > 0) v = Math.min(v, d[i - W - 1] + 1.4); if (c < W - 1) v = Math.min(v, d[i - W + 1] + 1.4); }
    d[i] = v;
  }
  for (let r = Ht - 1; r >= 0; r--) for (let c = W - 1; c >= 0; c--) {
    const i = r * W + c;
    let v = d[i];
    if (c < W - 1) v = Math.min(v, d[i + 1] + 1);
    if (r < Ht - 1) { v = Math.min(v, d[i + W] + 1); if (c < W - 1) v = Math.min(v, d[i + W + 1] + 1.4); if (c > 0) v = Math.min(v, d[i + W - 1] + 1.4); }
    d[i] = v;
  }
  const cols = m.realms.map((r) => hexLin(H.realms[r.realm]?.colour || "#888888"));
  // (a dark realm, Angmar or Mordor, laid as thin as a bright one was lost on the land: it is laid deeper)
  const deep = cols.map((cl) => 1 + 0.45 * Math.max(0, 1 - 6 * (0.21 * cl[0] + 0.72 * cl[1] + 0.07 * cl[2])));
  const hatched = m.realms.map((r) => r.style === "contested" || r.style === "occupied" || r.style === "watched");
  const pole = m.realms.map(() => ({ d: -1, i: 0 }));
  for (let i = 0; i < n; i++) {
    const id = ids[i], o = i * 4;
    if (id === 255 || (id === 0 && !ink[i])) { data[o + 3] = 0; continue; }
    if (ink[i]) { data[o] = INK[0] * 255; data[o + 1] = INK[1] * 255; data[o + 2] = INK[2] * 255; data[o + 3] = (id ? INK_A : INK_A * 0.7) * 255; continue; }
    const e = id - 1, cl = cols[e];
    if (d[i] > pole[e].d) pole[e] = { d: d[i], i };
    const band = BAND_A * Math.pow(Math.max(0, 1 - d[i] / BAND), 1.5);
    let a = (WASH + band) * deep[e];
    if (hatched[e] && d[i] > BAND * 0.6) {
      const c = i % W, r = (i - c) / W;
      a = ((c + r) % 7 < 3 ? WASH + 0.12 : HATCH_A) * deep[e];
    }
    data[o] = cl[0] * 255; data[o + 1] = cl[1] * 255; data[o + 2] = cl[2] * 255; data[o + 3] = Math.min(1, a) * 255;
  }
  P.tex.needsUpdate = true;
  const [sx, sz] = P.size;
  return pole.map((p) => {
    const c = p.i % W, r = (p.i - c) / W;
    return { x: (c + 0.5) * P.res - sx / 2, z: (r + 0.5) * P.res - sz / 2, depth: Math.max(0, p.d) * P.res };
  });
}

export function buildRealms(atlas, P, { rig }) {
  const H = atlas.meta.history;
  const group = new THREE.Group();
  const host = document.querySelector(".cartouche-inner");
  if (!H?.stories?.length || !P || !host) return { group, update() {}, stop() {}, now: () => null, open: () => false };
  P.size = atlas.meta.size_km;
  const cache = new Map();
  const landSpans = (lid) => { if (!cache.has(lid)) cache.set(lid, spans(H.lands[lid] || [], P)); return cache.get(lid); };

  const menu = document.createElement("div");
  menu.className = "journeys realms";
  menu.innerHTML = `<span class="jl">${t("Realms")}</span>`;
  host.append(menu);
  // one seal a story: the age's realms, then the stories told on the same lands (Gondor and Rohan)
  const seals = H.stories.map((st, k) => {
    const seal = document.createElement("button");
    seal.className = "seal journey realm";
    seal.style.setProperty("--jc", st.colour || "#2a56b0");
    const first = st.moments[0].date, last = st.moments[st.moments.length - 1].date;
    seal.innerHTML = `<b>${L(st.title)}</b><small>${date(first).replace(/[–-]\s*\d+$/, "")} – ${date(last).replace(/^.*– /, "")}</small>`;
    seal.title = st.subtitle ? L(st.subtitle) : t("The realms through the age, as a political map");
    seal.onclick = () => (active?.s === k ? stop() : start(0, k));
    menu.append(seal);
    return seal;
  });
  let S = H.stories[0];            // (the story told now)
  const bar = document.createElement("div");
  bar.className = "journey-bar battle-bar realms-bar parchment";
  peekOnPhone(bar);
  bar.hidden = true;
  document.body.append(bar);
  const layer = document.createElement("div");
  layer.className = "battle-marks realm-names";
  (document.getElementById("labels") || rig.canvas).after(layer);

  let active = null;      // { i, playing, t0, drawnAt, arrows, marks, names }
  let fade = null;        // { to, from, t0, dur, then }
  let voiceOn = canSpeak && localStorage.getItem("ardacarta.voice") === "1";

  function date(s) { return (s || "").replace(/\bTA\b/g, t("TA")).replace(/\bFoA\b/g, t("FoA")); }
  /** A moment's year on the timeline: its first year, or the Fourth Age's. */
  function short(s) { return /FoA/.test(s) ? date(s.replace(/^.*?(FoA \d+).*$/, "$1")) : (s.match(/\d+/) || [""])[0]; }

  function fadeTo(to, dur, then) {
    fade = { from: groundUniforms.political.value, to, t0: performance.now(), dur, then };
  }

  function clearMoment() {
    if (!active) return;
    for (const a of active.arrows) { group.remove(a.mesh); a.mesh.geometry.dispose(); a.mesh.material.dispose(); }
    active.arrows = [];
    layer.replaceChildren();
    active.marks = [];
    active.names = [];
  }

  function stop() {
    stopSpeaking();
    clearMoment();
    active = null;
    bar.hidden = true;
    seals.forEach((x) => x.setAttribute("aria-pressed", "false"));
    document.body.classList.remove("realms-open");
    api.period?.reset();
    fadeTo(0, FADE_OUT * 2);
  }
  addEventListener("ardacarta:story", (e) => { if (e.detail !== "realms" && active) stop(); });

  function start(i = 0, s = 0) {
    if (active) { stopSpeaking(); clearMoment(); }
    else dispatchEvent(new CustomEvent("ardacarta:story", { detail: "realms" }));
    S = H.stories[s];
    active = { s, i: 0, playing: true, arrows: [], marks: [], names: [] };
    seals.forEach((x, k) => x.setAttribute("aria-pressed", String(k === s)));
    document.body.classList.add("realms-open");       // (the map's own names of lands give way to the realms')
    go(i);
  }

  /** The land a moment is about: its view, or what it draws (at least a wide region), or the whole sheet. */
  function frame(m) {
    const [sx, sz] = P.size;
    if (m.view) return fit(m.view.at[0], m.view.at[1], m.view.span, m.view.span);
    const pts = [...m.arrows.flatMap((a) => a.path), ...m.marks.map((k) => k.at)];
    if (!pts.length) return fit(0, 0, Math.max(sx, sz) * 0.9, Math.max(sx, sz) * 0.9);
    const xs = pts.map((p) => p[0]), zs = pts.map((p) => p[1]);
    const x0 = Math.min(...xs), x1 = Math.max(...xs), z0 = Math.min(...zs), z1 = Math.max(...zs);
    return fit((x0 + x1) / 2, (z0 + z1) / 2, Math.max(1300, (z1 - z0) * 1.5 + 200), Math.max(1300, (x1 - x0) * 1.5 + 200));
  }

  /**
   * The view's centre and height (km) that show `spanZ` by `spanX` about (x, z) in the part of the screen the card
   * leaves free: beside it on a wide screen, above it on a phone, where it lies along the foot of the screen.
   */
  function fit(x, z, spanZ, spanX) {
    const W = innerWidth, Hs = innerHeight;
    if (W < 700) {
      const r = !bar.hidden && bar.offsetHeight ? bar.getBoundingClientRect() : null;
      const top = Math.max(Hs * 0.35, r ? r.top : Hs - 170);       // (before the card is up: the folded card's height)
      const vis = top / Hs;
      const span = Math.max(spanZ, spanX * top / W) / vis;
      return { x, z: z + span * (1 - vis) / 2, span };
    }
    const card = Math.min(0.3, (bar.offsetWidth || 360) / W + 0.02);
    const span = Math.max(spanZ, spanX / (W * (1 - card) / Hs));
    return { x: x - span * (W / Hs) * card * 0.5, z, span };
  }

  function go(i) {
    if (!active) return;
    i = THREE.MathUtils.clamp(i, 0, S.moments.length - 1);
    const m = S.moments[i];
    active.i = i;
    active.t0 = null;
    active.drawnAt = null;
    // the old moment fades off the land, the new one is painted and fades in
    fadeTo(0, groundUniforms.political.value > 0.01 ? FADE_OUT : 0, () => {
      if (active?.i !== i) return;
      clearMoment();
      api.period?.show(momentYears(m.date));          // (the pieces as they stood: period.js)
      const poles = paint(P, H, m, landSpans);
      active.arrows = m.arrows.map((a) => {
        const r = arrowMesh(atlas, a, H.sides[a.side] || { colour: "#888" });
        r.grow.value = 0;
        group.add(r.mesh);
        return r;
      });
      active.marks = m.marks.map((k) => {
        const s = H.sides[k.side] || { colour: "#888", edge: "#222" };
        const el = document.createElement("div");
        el.className = `bmark ${k.kind}`;
        el.innerHTML = `<svg viewBox="0 0 20 20" width="20" height="20" fill="${s.colour}" stroke="${s.edge}" stroke-width="1.2">${ICON[k.kind] || ICON.host}</svg><span>${L(k.label)}</span>`;
        layer.append(el);
        return { el, at: k.at, y: atlas.heightAt(k.at[0], k.at[1]) + LIFT };
      });
      // the realms' names, once each (a realm of several entries is named at its first that is named)
      const named = new Set();
      active.names = m.realms.map((r, e) => {
        if (r.label === false || named.has(r.realm)) return null;
        named.add(r.realm);
        const set = Array.isArray(r.label) ? r.label : H.realms[r.realm]?.label;     // (the moment's point, or the realm's)
        const at = set || [poles[e].x, poles[e].z];
        const el = document.createElement("div");
        el.className = "realm-name";
        el.textContent = L(H.realms[r.realm]?.name);
        layer.append(el);
        // (its weight: how deep the realm's land is, km; a realm drawn where the data says has a fair weight)
        const depth = Math.max(poles[e].depth, set ? 60 : 0);
        return { el, at, y: atlas.heightAt(at[0], at[1]) + LIFT, depth };
      }).filter(Boolean).sort((a, b) => b.depth - a.depth);
      fadeTo(1, FADE_IN);
    });
    const f = frame(m);
    const dist = f.span / 2 / Math.tan(THREE.MathUtils.degToRad(rig.camera.fov / 2)) * 1.05;
    rig.flyTo(f.x, f.z, THREE.MathUtils.clamp(dist, 200, rig.controls.maxDistance * 0.95), 2600, () => { if (active?.i === i) active.t0 = performance.now(); }, PITCH, 0, 0);
    show();
    say();
  }

  function say() {
    if (!active || !voiceOn) return;
    const m = S.moments[active.i];
    speak(`${L(m.title)}. ${L(m.caption)}`);
  }

  function show() {
    const { i } = active;
    const m = S.moments[i];
    const seen = new Set();
    const legend = m.realms.filter((r) => r.label !== false && !seen.has(r.realm) && seen.add(r.realm));
    bar.innerHTML = `
      <div class="jt"><b>${L(S.title)}</b><span>${i + 1} / ${S.moments.length} · ${date(m.date)}</span></div>
      <h4>${L(m.title)}</h4>
      <p>${L(m.caption)}</p>
      <div class="blegend">${legend.map((r) => `<span><i style="background:${H.realms[r.realm].colour}"></i>${L(H.realms[r.realm].name)}</span>`).join("")}</div>
      <div class="rtl" role="tablist">${S.moments.map((q, k) => `<button data-k="${k}" aria-pressed="${k === i}" title="${date(q.date)} · ${L(q.title).replace(/"/g, "&quot;")}"><i></i><span>${short(q.date)}</span></button>`).join("")}</div>
      <div class="jsrc">${(m.sources || []).join(" · ")}</div>
      <div class="jbtn">
        <button data-a="prev" ${i === 0 ? "disabled" : ""}>◂</button>
        <button data-a="play">${active.playing ? "❚❚" : "▶"}</button>
        <button data-a="next" ${i === S.moments.length - 1 ? "disabled" : ""}>▸</button>
        ${canSpeak ? `<button data-a="voice" aria-pressed="${voiceOn}" title="${voiceOn ? t("Stop reading aloud") : t("Read aloud")}">${voiceOn ? "🔊" : "🔈"}</button>` : ""}
        ${shareButton()}
        <button data-a="stop" title="${t("Close the map of the realms")}">×</button>
      </div>`;
    bar.hidden = false;
    bar.querySelectorAll(".jbtn button").forEach((x) => (x.onclick = () => act(x.dataset.a)));
    bar.querySelectorAll(".rtl button").forEach((x) => (x.onclick = () => { active.playing = false; go(Number(x.dataset.k)); }));
  }

  function act(a) {
    if (!active) return;
    if (a === "prev") { active.playing = false; go(active.i - 1); }
    else if (a === "next") { active.playing = false; go(active.i + 1); }
    else if (a === "play") {
      active.playing = !active.playing;
      if (active.playing && active.i === S.moments.length - 1) go(0);
      else { if (active.drawnAt) active.drawnAt = performance.now(); show(); }
    }
    else if (a === "stop") stop();
    else if (a === "share") askShare();
    else if (a === "voice") {
      voiceOn = !voiceOn;
      localStorage.setItem("ardacarta.voice", voiceOn ? "1" : "0");
      if (voiceOn) say(); else stopSpeaking();
      show();
    }
  }

  if (new URLSearchParams(location.search).has("dev")) {
    window.__realms = (i = 0, s = 0) => { if (active?.s !== s) start(i, s); else go(i); return { i, moments: S.moments.length }; };
  }

  const v = new THREE.Vector3();
  function update() {
    const now = performance.now();
    if (fade) {
      const f = fade.dur ? Math.min(1, (now - fade.t0) / fade.dur) : 1;
      groundUniforms.political.value = fade.from + (fade.to - fade.from) * (f * f * (3 - 2 * f));
      if (f >= 1) { const then = fade.then; fade = null; then?.(); }
    }
    if (!active) return;
    const { i } = active;
    if (active.t0 !== null && !fade) {
      const el = now - active.t0;
      active.arrows.forEach((a, k) => { a.grow.value = THREE.MathUtils.clamp((el - k * STAGGER) / GROW, 0, 1); });
      const done = el > (active.arrows.length ? (active.arrows.length - 1) * STAGGER + GROW * 0.8 : 600);
      if (done && !active.drawnAt) {
        active.drawnAt = now;
        active.marks.forEach((m, k) => setTimeout(() => m.el.classList.add("on"), k * 180));
      }
      if (active.playing && active.drawnAt && now - active.drawnAt > DWELL && !(voiceOn && isSpeaking())) {
        if (i < S.moments.length - 1) go(i + 1);
        else { active.playing = false; show(); }
      }
    }
    const cam = rig.camera, W = innerWidth, Hh = innerHeight;
    const dist = cam.position.distanceTo(rig.controls.target);
    zoomW.value = THREE.MathUtils.clamp(dist / 700, 0.7, 3);
    const kmPerPx = 2 * dist * Math.tan(THREE.MathUtils.degToRad(cam.fov / 2)) / Hh;
    const placed = [];
    const hit = (x, y, w, h) => placed.some((q) => x - w / 2 < q.x + q.w / 2 && q.x - q.w / 2 < x + w / 2 && Math.abs(q.y - y) < (h + q.h) / 2);
    // the realms' names first, the deepest first, where there is room; then the moment's marks, nudged clear of them
    for (const n of active.names) {
      const r = n.depth / kmPerPx;                  // (how deep the realm's land is, on the screen)
      v.set(n.at[0], n.y, n.at[1]).project(cam);
      let vis = r > 16 && v.z < 1 && Math.abs(v.x) < 1 && Math.abs(v.y) < 1;
      if (vis) {
        const px = THREE.MathUtils.clamp(r * 0.32, 11, 24);
        const x = (v.x + 1) / 2 * W, y = (1 - v.y) / 2 * Hh;
        if (n.px !== px) { n.el.style.fontSize = `${px}px`; n.px = px; n.w = null; }
        n.w ??= n.el.offsetWidth || 80;
        if (hit(x, y, n.w, px * 1.3)) vis = false;
        else {
          placed.push({ x, y, w: n.w, h: px * 1.3 });
          n.el.style.transform = `translate(${(x - n.w / 2).toFixed(1)}px, ${(y - px * 0.65).toFixed(1)}px)`;
        }
      }
      n.el.style.visibility = vis ? "" : "hidden";
    }
    for (const m of active.marks) {
      v.set(m.at[0], m.y, m.at[1]).project(cam);
      const vis = v.z < 1 && Math.abs(v.x) < 1.1 && Math.abs(v.y) < 1.1;
      m.el.style.visibility = vis ? "" : "hidden";
      if (!vis) continue;
      const x = (v.x + 1) / 2 * W;
      const y0 = (1 - v.y) / 2 * Hh;
      m.w ??= m.el.offsetWidth || 120;
      // (a step down or up, at most two, clear of what is placed; else where it belongs, the sign on its place)
      const y = [0, 23, -23, 46, -46].map((dy) => y0 + dy).find((yy) => !hit(x + m.w / 2, yy, m.w, 22)) ?? y0;
      placed.push({ x: x + m.w / 2, y, w: m.w, h: 22 });
      m.el.style.transform = `translate(${x.toFixed(1)}px, ${y.toFixed(1)}px)`;
    }
  }

  // (`period`: set by main.js once the pieces are placed, period.js)
  const api = { group, update, stop, period: null,
    /** What a link to the present moment says, and its names (share.js). */
    now: () => {
      if (!active) return null;
      const m = S.moments[active.i];
      return { params: { realms: slugOf(S), stop: active.i + 1 }, title: L(m.title), sub: `${L(S.title)} · ${date(m.date)}` };
    },
    /** Open a story of the realms from a link's words; false if this map has no such story. */
    open: (slug, stop) => {
      const f = findStory(H.stories, slug, stop, (s) => s.moments.length);
      if (f) start(f.i, f.k);
      return !!f;
    } };
  return api;
}
