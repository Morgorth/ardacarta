// Journeys through the stories: the company travelling the way from stop to stop with a short caption at each (or,
// "Along the way", the view alone going along the way low over the land; or "Fly over", a guided flight from stop to
// stop), and the route drawn across the land as it is travelled (data/journeys, via meta.journeys; the way and the
// company in travel.js).
import { canSpeak, speak, stopSpeaking, isSpeaking } from "../speech.js";
import * as THREE from "three/webgpu";
import { color, float, attribute, uniform, smoothstep, abs, fract, mix, time, positionGeometry, vec3, max } from "three/tsl";
import { makeRouter, buildCompany, legPlan, wayHeight, isTour } from "./travel.js";
import { buildWayMap } from "./waymap.js";
import { buildScenes } from "./scenes.js";
import { canopyAt, seeThrough } from "./forest.js";
import { localDate } from "./sky-cycle.js";
import { t, tName, FR } from "../i18n.js";
import { peekOnPhone } from "./card-peek.js";
import { askShare, shareButton } from "./share.js";
import { findStory, slugOf } from "./story-slug.js";

const DWELL = 9000;          // ms at each stop after arriving (auto-play)
const SPEEDS = [1, 2, 4];    // travel speed steps
// The three ways of following a journey (the choice remembered).
const MODES = [["travel", t("Company"), t("Travel along the way with the company")],
  ["follow", t("Along the way"), t("Go along the way yourself, low over the land, and look about as you go")],
  ["fly", t("Fly over"), t("Fly from place to place")]];
// Along the way: the pace in the books' leagues (three miles, 4.8 km) a second, chosen with - and + and remembered;
// the view looks at a point LIFT km above the way, from this far (km) behind it and this many degrees above it
// (raised over the treetops): the land ahead and the horizon both in the frame.
const LEAGUE = 4.828;
const PACES = [[1 / 8, "⅛"], [1 / 4, "¼"], [1 / 2, "½"], [1, "1"], [2, "2"], [4, "4"], [8, "8"]];
const VIEW_D = 3, VIEW_PITCH = 6, LIFT = 0.35;
const IDLE = 5000;           // ms after the reader last turned the view before it comes back round to look along the way
const W = 0.16;              // km: built width; widened per frame to stay a few pixels wide

/** Per frame: the route's half-width (km) for the current zoom. */
// lift: km above the ground; near: 0 close in, where the road or river itself shows the way and the ribbon hid the company
export const journeyUniforms = { halfWidth: uniform(W / 2), lift: uniform(0.25), near: uniform(1) };

/** A draped ribbon through the stops; `progress` (km along) lights the part already travelled. */
function routeRibbon(atlas, pts, col, under = []) {
  const dense = [];
  for (let i = 0; i < pts.length - 1; i++) {
    const [ax, az] = pts[i], [bx, bz] = pts[i + 1];
    const n = Math.max(1, Math.ceil(Math.hypot(bx - ax, bz - az) / 0.6));
    for (let k = 0; k < n; k++) dense.push([ax + (bx - ax) * k / n, az + (bz - az) * k / n]);
  }
  dense.push(pts[pts.length - 1]);
  for (let pass = 0; pass < 6; pass++) {
    for (let i = 1; i < dense.length - 1; i++) {
      dense[i] = [(dense[i - 1][0] + 2 * dense[i][0] + dense[i + 1][0]) / 4, (dense[i - 1][1] + 2 * dense[i][1] + dense[i + 1][1]) / 4];
    }
  }
  const pos = [], idx = [], acr = [], alg = [], stopAt = [], sd = [], und = [];
  let s = 0;
  for (let i = 0; i < dense.length; i++) {
    const [x, z] = dense[i];
    const [nx, nz] = dense[Math.min(i + 1, dense.length - 1)], [px, pz] = dense[Math.max(i - 1, 0)];
    let tx = nx - px, tz = nz - pz;
    const L = Math.hypot(tx, tz) || 1; tx /= L; tz /= L;
    if (i > 0) s += Math.hypot(x - dense[i - 1][0], z - dense[i - 1][1]);
    const ox = -tz * W / 2, oz = tx * W / 2;
    pos.push(x + ox, atlas.heightAt(x + ox, z + oz) + 0.25, z + oz, x - ox, atlas.heightAt(x - ox, z - oz) + 0.25, z - oz);
    acr.push(-1, 1); alg.push(s, s); sd.push(-tz, tx, -tz, tx);
    const u = under.some(([a, b]) => s > a && s < b) ? 1 : 0;
    und.push(u, u);
    if (i > 0) { const a = (i - 1) * 2; idx.push(a, a + 2, a + 1, a + 1, a + 2, a + 3); }
  }
  // Distance along the ribbon at each stop (nearest dense point).
  for (const [x, z] of pts) {
    let best = 0, bd = Infinity, acc = 0;
    for (let i = 0; i < dense.length; i++) {
      if (i > 0) acc += Math.hypot(dense[i][0] - dense[i - 1][0], dense[i][1] - dense[i - 1][1]);
      const d = Math.hypot(dense[i][0] - x, dense[i][1] - z);
      if (d < bd) { bd = d; best = acc; }
    }
    stopAt.push(best);
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
  geo.setAttribute("jAcross", new THREE.Float32BufferAttribute(acr, 1));
  geo.setAttribute("jAlong", new THREE.Float32BufferAttribute(alg, 1));
  geo.setAttribute("jSide", new THREE.Float32BufferAttribute(sd, 2));
  geo.setAttribute("jUnder", new THREE.Float32BufferAttribute(und, 1));
  geo.setIndex(idx);
  const progress = uniform(0);
  const m = new THREE.MeshBasicNodeMaterial({ transparent: true, depthWrite: false });
  const along = attribute("jAlong", "float"), across = attribute("jAcross", "float"), edge = abs(across);
  const side = attribute("jSide", "vec2");
  const grow = max(journeyUniforms.halfWidth.sub(W / 2), 0);              // edge -1 lies on +side
  // (built 0.25 km up, to clear the relief from afar; close in it is let down onto the road the company walks)
  // (and narrowed close in, where its built 160 m swamped the road the company walks: `halfWidth` alone sets the width)
  m.positionNode = positionGeometry.sub(vec3(side.x, 0, side.y).mul(across).mul(journeyUniforms.halfWidth.sub(W / 2))).add(vec3(0, grow.mul(0.6).add(journeyUniforms.lift).sub(0.25), 0));
  const done = float(1).sub(smoothstep(progress.sub(0.5), progress, along));
  // Travelled: bright, with a light running along it. Ahead: faint dashes.
  const dash = smoothstep(0.35, 0.5, fract(along.div(4.0))).mul(float(1).sub(smoothstep(0.75, 0.9, fract(along.div(4.0)))));
  const pulse = smoothstep(0.9, 1.0, fract(along.div(60).sub(time.mul(0.25)))).mul(done);
  m.colorNode = mix(color(col), color(0xfff4d0), pulse.mul(0.7));
  // (under the earth, the way the company cannot be seen to go: fine dots, fainter)
  const dots = smoothstep(0.3, 0.45, fract(along.div(1.2))).mul(float(1).sub(smoothstep(0.55, 0.7, fract(along.div(1.2)))));
  const deep = attribute("jUnder", "float");
  m.opacityNode = float(1).sub(smoothstep(0.6, 1.0, edge)).mul(mix(mix(dash.mul(0.35), float(0.95), done), dots.mul(mix(0.3, 0.7, done)), deep)).mul(journeyUniforms.near);
  const mesh = new THREE.Mesh(geo, m);
  mesh.renderOrder = 4;
  mesh.frustumCulled = false;
  return { mesh, progress, stopAt, length: s };
}

export function buildJourneys(atlas, { goTo, rig, effects }) {
  const list = atlas.meta.journeys || [];
  const group = new THREE.Group();
  const byId = Object.fromEntries([...atlas.meta.places, ...(atlas.meta.areas || [])].map((p) => [p.id, p]));   // (the Eagles' Eyrie is a named point)
  // (a stop on the road that is no named place: a point of its own, with the words the journey gives it)
  for (const j of atlas.meta.journeys || []) for (const s of j.stops) if (s.x !== undefined) byId[s.place] = { id: s.place, label: tName(s.label) || "", x: s.x, z: s.z };
  const host = document.querySelector(".cartouche-inner");
  const bar = document.createElement("div");
  bar.className = "journey-bar parchment";
  peekOnPhone(bar);
  bar.hidden = true;
  document.body.append(bar);
  if (!list.length || !host) return { group, update() {}, stop() {}, now: () => null, open: () => false };

  const menu = document.createElement("div");
  menu.className = "journeys";
  menu.innerHTML = `<span class="jl">${t("Journeys")}</span>`;
  host.append(menu);

  // Travel: the company goes along the way (travel.js), the camera following low behind it. Fly over: the guided
  // flight from stop to stop. Travel is the default; the choice is remembered.
  const route = makeRouter(atlas.meta);
  const company = buildCompany(atlas);
  group.add(company.group);
  // the little scenes at the great moments (Smaug, Weathertop, Mount Doom, Isengard), played while the company waits
  const scenes = buildScenes(atlas, { byId, company, effects, rig, ground: company.ground,
    // (the side a scene will be seen from, chosen when it starts: see watch)
    bearing: (T, d, elev) => (cine.watch = { b: sceneBearing(T, d, elev) }).b });
  group.add(scenes.group);
  let mode = localStorage.getItem("ardacarta.journeyMode");
  if (!MODES.some(([m]) => m === mode)) mode = "travel";
  let wanted = mode;           // (the reader's choice; a tour with no company is flown over while it is "Company")
  let speedK = 0, lastUser = 0;
  // (caught on the way down: the atlas's own wheel zoom stops the event before it reaches the canvas)
  if (rig?.canvas) for (const ev of ["pointerdown", "pointermove", "wheel"]) {
    addEventListener(ev, (e) => {
      if (e.target !== rig.canvas || (ev === "pointermove" && !e.buttons)) return;
      lastUser = performance.now();
      if (active) active.reset = false;
    }, { passive: true, capture: true });
  }
  // A tap or click on one of the company (not a drag): that figure's name, for a few seconds (travel.js pick).
  if (rig?.canvas) {
    let down = null;
    rig.canvas.addEventListener("pointerdown", (e) => { down = [e.clientX, e.clientY]; }, { passive: true });
    rig.canvas.addEventListener("pointerup", (e) => {
      if (active && mode === "travel" && down && Math.hypot(e.clientX - down[0], e.clientY - down[1]) < 6) company.pick(rig.camera, e.clientX, e.clientY);
      down = null;
    }, { passive: true });
  }
  // Along the way (no company): the height of the way, the pace, and from far out a seal on the land where you are.
  const heightOf = wayHeight(atlas);
  let paceK = THREE.MathUtils.clamp(Math.round(Number(localStorage.getItem("ardacarta.pace") ?? 2)) || 0, 0, PACES.length - 1);
  const seal = new THREE.Group();
  const sealMat = new THREE.MeshBasicNodeMaterial({ depthTest: false, transparent: true });
  seal.add(new THREE.Mesh(new THREE.CircleGeometry(1, 28).rotateX(-Math.PI / 2), new THREE.MeshBasicNodeMaterial({ color: 0xfbeedd, depthTest: false, transparent: true })),
    new THREE.Mesh(new THREE.CircleGeometry(0.7, 28).rotateX(-Math.PI / 2).translate(0, 0.01, 0), sealMat));
  seal.children.forEach((m) => { m.renderOrder = 6; m.frustumCulled = false; });
  seal.visible = false;
  group.add(seal);
  // ...the dark under the earth (Moria): the view goes black but for a faint light, with a line to say where you are...
  const dark = document.createElement("div");
  dark.className = "way-dark";
  dark.innerHTML = `<div class="glim"></div><p></p>`;
  (document.getElementById("labels") || rig?.canvas)?.after(dark);
  const setDark = (k, words) => {
    dark.style.opacity = k.toFixed(3);
    dark.style.visibility = k > 0.001 ? "visible" : "hidden";
    if (words && dark.lastChild.textContent !== words) dark.lastChild.textContent = words;
  };
  setDark(0);
  // ...a small map of the journey in the corner (a click on its way goes there)...
  const wayMap = buildWayMap(atlas, (k, c) => pick(k, c));
  // ...and what you are passing: a named place close by, or a stretch of country you are in.
  const NEAR_TYPES = new Set(["village", "landmark", "fortress", "crossing", "city", "dwelling", "haven", "pass", "town", "delving", "peak", "ruin", "battlefield"]);
  const nearPlaces = atlas.meta.places.filter((p) => NEAR_TYPES.has(p.type));
  const areas = (atlas.meta.areas || []).filter((a) => Array.isArray(a.ring) && a.ring.length > 2).map((a) => {
    const xs = a.ring.map((p) => p[0]), zs = a.ring.map((p) => p[1]);
    return { label: a.label, ring: a.ring, box: [Math.min(...xs) - 4, Math.max(...xs) + 4, Math.min(...zs) - 4, Math.max(...zs) + 4] };
  });
  const inRing = (ring, x, z) => {
    let inside = false;
    for (let a = 0, b = ring.length - 1; a < ring.length; b = a++) {
      const [xa, za] = ring[a], [xb, zb] = ring[b];
      if ((za > z) !== (zb > z) && x < (xb - xa) * (z - za) / (zb - za) + xa) inside = !inside;
    }
    return inside;
  };
  function passing(x, z) {
    let best = null, bd = 9;                                // km: a place this near is passed
    for (const p of nearPlaces) { const d = Math.hypot(p.x - x, p.z - z); if (d < bd) { bd = d; best = p.label; } }
    if (best) return best;
    for (const a of areas) if (x > a.box[0] && x < a.box[1] && z > a.box[2] && z < a.box[3] && inRing(a.ring, x, z)) return a.label;
    return null;
  }

  let active = null;          // { j, ribbon, i, arrivedAt, playing, plan, legs, legStart, s, following }
  const cine = { st: null, zoom: 1, base: 1.6, orbit0: 0, prevP: null, watch: null };   // (the camera with the company: see direct())
  // (dev: the journey under way, and a jump to `k` (0..1) along the present leg)
  if (new URLSearchParams(location.search).has("dev")) window.__journey = (k) => {
    const leg = active?.legs[active.i + 1];
    if (leg && k !== undefined) active.s = leg.L * k;
    return active && { i: active.i, s: active.s, L: leg?.L, moving: active.moving };
  };
  // Read aloud: each stop's place and caption spoken (for children not yet reading), the choice remembered.
  let voiceOn = canSpeak && localStorage.getItem("ardacarta.voice") === "1";
  const say = (text) => (voiceOn ? speak(text) : stopSpeaking());
  function stop() {
    stopSpeaking();
    scenes.stop(true);
    cine.st = null; cine.prevP = null; cine.zoom = 1;
    if (rig?.controls) rig.controls.minDistance = 7;
    if (active) group.remove(active.ribbon.mesh);
    active = null;
    company.clear();
    seal.visible = false;
    wayMap.show(false);
    setDark(0);
    bar.hidden = true;
    menu.querySelectorAll("button").forEach((b) => b.setAttribute("aria-pressed", "false"));
  }
  addEventListener("ardacarta:story", (e) => { if (e.detail !== "journey" && active) stop(); });
  const BY_WORD = { walk: t("on foot"), wild: t("on foot, off the road"), ride: t("riding"), boat: t("by boat"), barrels: t("in barrels"),
    eagles: t("borne by the Eagles"), ship: t("in the tall ships of Númenor"), isle: t("on the island Ulmo drew over the sea"), sail: t("in the swan-ships") };
  // (the pace: "⅛ league a second"; in French a fraction of a league is "⅛ de lieue")
  const paceWords = (k) => (FR && k < 3 ? t("{n} of a league a second", { n: PACES[k][1] })
    : t(k > 3 ? "{n} leagues a second" : "{n} league a second", { n: PACES[k][1] }));
  function show() {
    const { j, i } = active;
    const s = j.stops[i];
    const pl = byId[s.place];
    const onWay = mode !== "fly" && active.moving && i + 1 < j.stops.length;
    const next = onWay ? byId[j.stops[i + 1].place] : null;
    const where = onWay ? t("on the way to {place}, {how}", { place: next ? next.label : t("the next stop"), how: BY_WORD[active.plan[i + 1].by] || "" })
      : `${pl ? pl.label : ""}${s.date ? " · " + localDate(s.date) : ""}`;
    // (along the way, the caption folds away while going on, so more of the land shows; it opens at each stop)
    bar.classList.toggle("folded", mode === "follow" && onWay);
    bar.innerHTML = `
      <div class="jt"><b>${j.title}</b><span>${i + 1} / ${j.stops.length} · <span class="jwhere">${where}</span></span></div>
      <p>${s.caption}</p>
      <div class="jsrc">${(s.sources || []).join(" · ")}</div>
      <div class="jbtn">
        <span class="modes">${MODES.filter(([m]) => m !== "travel" || !isTour(j)).map(([m, label, title]) => `<button data-a="mode:${m}" aria-pressed="${mode === m}" title="${title}">${label}</button>`).join("")}</span>
        ${mode === "travel" ? `<button data-a="speed" title="${t("Travel faster")}">×${SPEEDS[speedK]}</button>` : ""}
        ${mode === "follow" ? `<span class="pace"><button data-a="slower" title="${t("Slower")}" ${paceK === 0 ? "disabled" : ""}>−</button><span title="${t("The pace along the way")}">${paceWords(paceK)}</span><button data-a="faster" title="${t("Faster")}" ${paceK === PACES.length - 1 ? "disabled" : ""}>+</button></span>
        <button data-a="view" title="${t("Look along the way again")}">◎</button>` : ""}
        <button data-a="prev" ${i === 0 ? "disabled" : ""}>◂</button>
        <button data-a="play">${active.playing ? "❚❚" : "▶"}</button>
        <button data-a="next" ${i === j.stops.length - 1 ? "disabled" : ""}>▸</button>
        ${canSpeak ? `<button data-a="voice" aria-pressed="${voiceOn}" title="${voiceOn ? t("Stop reading aloud") : t("Read aloud")}">${voiceOn ? "🔊" : "🔈"}</button>` : ""}
        ${shareButton()}
        <button data-a="stop" title="${t("End the journey")}">×</button>
      </div>`;
    bar.hidden = false;
    bar.querySelectorAll("button").forEach((b) => (b.onclick = () => act(b.dataset.a)));
  }

  // ---- travel: the way, leg by leg (leg i arrives at stop i)
  function prepareTravel() {
    const { j } = active;
    const P = j.stops.map((s) => byId[s.place]).map((p) => (p ? [p.x, p.z] : null));
    active.plan = legPlan(j);
    active.legs = j.stops.map((s, i) => {
      if (i === 0 || !P[i] || !P[i - 1]) return null;
      const via = [...(s.via || []), ...active.plan[i].via.map((id) => byId[id]).filter(Boolean).map((p) => [p.x, p.z])];
      const plan = active.plan[i];
      let pts, ends = null;
      if (plan.parts) {
        // (a leg in parts: each routed its own way, under the earth straight on)
        pts = []; ends = [];
        let A = P[i - 1];
        plan.parts.forEach((p, k) => {
          const last = k === plan.parts.length - 1, to = typeof p.to === "string" ? byId[p.to] : null;
          const B = last ? P[i] : to ? [to.x, to.z] : [P[i - 1][0] + p.to[0], P[i - 1][1] + p.to[1]];
          const seg = route(A, B, p.under ? "wild" : p.by || "walk", last ? via : []);
          pts.push(...(pts.length ? seg.slice(1) : seg));
          ends.push(pts.length - 1);
          A = B;
        });
      } else pts = route(P[i - 1], P[i], plan.by, via);
      const cum = [0];
      for (let k = 1; k < pts.length; k++) cum.push(cum[k - 1] + Math.hypot(pts[k][0] - pts[k - 1][0], pts[k][1] - pts[k - 1][1]));
      const full = cum[cum.length - 1];
      // (the company sets out from the edge of a stop's miniature and halts at the next one's, not inside them; but
      // into a gate under the earth from the gate itself)
      const rA = rig?.pieceR?.(j.stops[i - 1].place) || 0, rB = rig?.pieceR?.(s.place) || 0;
      const s0 = plan.parts?.[0].under ? 0 : Math.min(rA * 1.25, full * 0.35), s1 = full - Math.min(rB * 1.25, full * 0.35);
      // (the parts in km along the way, as travelled: from the trimmed start)
      let partWho = plan.who;
      const parts = ends && plan.parts.map((p, k) => ({ by: p.by || "walk", who: (partWho = p.who || partWho), under: !!p.under, words: p.words,
        a: (k ? cum[ends[k - 1]] : 0) - s0, b: cum[ends[k]] - s0 }));
      const under = (parts || []).filter((p) => p.under).map((p) => [p.a, p.b]);
      return { pts, cum, full, s0, L: Math.max(0.01, s1 - s0), parts, under };
    });
    active.legStart = [0];
    for (let i = 1; i < j.stops.length; i++) active.legStart.push(active.legStart[i - 1] + (active.legs[i]?.full || 0));
  }
  /** The part of a leg the company is in at u km (as `along`), or null for a leg gone one way. */
  const partAt = (leg, u) => leg.parts?.find((p) => u <= p.b) || leg.parts?.[leg.parts.length - 1] || null;
  /** How far under the earth at u km (0 out in the open, 1 deep in), and the words for it: coming on and lifting over
   * a `fade` km at each end. */
  const underAt = (leg, u, fade) => {
    const p = leg.parts?.find((q) => q.under && u > q.a && u < q.b);
    return p ? [THREE.MathUtils.clamp(Math.min(u - p.a, p.b - u) / fade, 0, 1), p.words] : [0, null];
  };
  /** Position at u km into a leg's travelled part (from its trimmed start). */
  const along = (leg) => (u) => {
    const { pts, cum } = leg;
    const s = Math.min(Math.max(leg.s0 + u, 0), leg.full);
    let lo = 0, hi = cum.length - 1;
    while (hi - lo > 1) { const m = (lo + hi) >> 1; if (cum[m] <= s) lo = m; else hi = m; }
    const t = (s - cum[lo]) / ((cum[hi] - cum[lo]) || 1);
    return [pts[lo][0] + (pts[hi][0] - pts[lo][0]) * t, pts[lo][1] + (pts[hi][1] - pts[lo][1]) * t];
  };
  /** The company at stop i, gathered before setting out on the next leg (or at the journey's end). */
  function arriveTravel(i, fly) {
    const { j } = active;
    scenes.stop();
    active.sceneTried = false;
    active.i = i;
    active.s = 0;
    active.moving = false;
    active.arrivedAt = null;
    const leg = active.legs[i + 1];
    const plan = active.plan[Math.min(i + 1, j.stops.length - 1)];
    const pl = byId[j.stops[i].place];
    const prev = active.legs[i];
    const here = leg ? along(leg) : prev ? ((u) => along(prev)(prev.L + u)) : () => [pl.x, pl.z];
    const alone = mode === "follow";
    if (alone) company.clear();
    else {
      // (waiting on foot for the Eagles, or to climb into the barrels: borne off as the leg begins)
      const onFoot = (by) => by === "eagles" || by === "barrels";
      company.build(plan.who, leg && !onFoot(plan.by) && !onFoot(plan.parts?.[0].by) ? plan.by : "walk");
      company.place(here, 0, leg ? leg.L : 0, performance.now() / 1000, false);
    }
    const settle = () => { if (active) { active.following = true; active.arrivedAt = performance.now(); } };
    if (fly && pl && rig) {
      active.following = false;
      active.prevPt = null;                                 // (no glide from where the flight began)
      rig.controls.minDistance = 0.8;                       // (or the flight in would stop 7 km off)
      const [x0, z0] = here(0), [x1, z1] = leg ? here(Math.min(3, leg.L)) : [x0, z0 - 1];
      // from ahead of them, looking back at the company with the place behind it (once they set out, the camera
      // swings round behind them)
      const heading = Math.atan2(x1 - x0, z1 - z0);
      const hop = Math.hypot(x0 - rig.controls.target.x, z0 - rig.controls.target.z), dur = THREE.MathUtils.clamp(2000 + hop * 6, 2400, 6500);
      if (alone) {
        // along the way: on the side come from, looking at the place (at the first stop, from behind, looking on
        // along the way ahead)
        const came = prev ? ((u) => along(prev)(prev.L + u)) : null;
        const [xa, za] = came ? came(0) : [x0, z0], [xb, zb] = came ? came(-3) : [x1, z1];
        active.yaw = came ? Math.atan2(xb - xa, zb - za) : heading + Math.PI;
        rig.flyTo(xa, za, VIEW_D, dur, settle, VIEW_PITCH, Math.min(700, hop * 0.45), active.yaw);
      } else {
        // (further back on a narrow, upright screen, whose view is as tall but much narrower)
        rig.flyTo(x0, z0, 1.5 * Math.max(1, 1.15 / rig.camera.aspect), dur, settle, 18, Math.min(700, hop * 0.45), heading);
      }
    } else settle();
    show();
    say(`${pl ? pl.label + ". " : ""}${j.stops[i].caption}`);
  }
  /** Along the way, from the little map: go on from `c` km into leg `active.mapLegs[k]` (the view flies there). */
  function pick(k, c) {
    if (!active || mode !== "follow" || !rig) return;
    const n = active.mapLegs[k], leg = active.legs[n];
    if (!leg) return;
    stopSpeaking();
    active.i = n - 1;
    active.s = THREE.MathUtils.clamp(c - leg.s0, 0, leg.L * 0.98);
    active.moving = true;
    active.arrivedAt = null;
    active.following = false;
    active.prevPt = null;
    const way = along(leg), [x0, z0] = way(active.s), [x1, z1] = way(Math.min(leg.L, active.s + 3));
    active.yaw = Math.atan2(x0 - x1, z0 - z1);
    const hop = Math.hypot(x0 - rig.controls.target.x, z0 - rig.controls.target.z);
    rig.controls.minDistance = 0.8;
    rig.flyTo(x0, z0, VIEW_D, THREE.MathUtils.clamp(1600 + hop * 5, 1800, 5000), () => { if (active) active.following = true; },
      VIEW_PITCH, Math.min(700, hop * 0.45), active.yaw);
    show();
  }
  function go(i) {
    const { j } = active;
    scenes.stop();
    i = Math.max(0, Math.min(j.stops.length - 1, i));
    if (mode !== "fly") { arriveTravel(i, true); return; }
    active.i = i;
    active.s = 0;
    active.arrivedAt = null;
    const pl = byId[j.stops[i].place];
    if (pl) goTo(pl, () => { if (active) active.arrivedAt = performance.now(); });
    show();
    say(`${pl ? pl.label + ". " : ""}${j.stops[i].caption}`);
  }
  function act(a) {
    if (!active) return;
    if (a === "prev") go(active.i - 1);
    else if (a === "next") go(active.i + 1);
    else if (a === "play") { active.playing = !active.playing; if (!active.moving) active.arrivedAt = performance.now(); show(); }
    else if (a === "stop") stop();
    else if (a === "share") askShare();
    else if (a === "speed") { speedK = (speedK + 1) % SPEEDS.length; show(); }
    else if (a === "slower" || a === "faster") {
      paceK = THREE.MathUtils.clamp(paceK + (a === "faster" ? 1 : -1), 0, PACES.length - 1);
      localStorage.setItem("ardacarta.pace", String(paceK));
      show();
    } else if (a === "view") active.reset = true;
    else if (a.startsWith("mode:")) {
      const m = a.slice(5);
      if (m === mode) return;
      wanted = mode = m;
      localStorage.setItem("ardacarta.journeyMode", mode);
      company.clear();
      seal.visible = false;
      if (mode === "fly" && rig?.controls) rig.controls.minDistance = 7;
      go(active.i);
    } else if (a === "voice") {
      voiceOn = !voiceOn;
      localStorage.setItem("ardacarta.voice", voiceOn ? "1" : "0");
      const s = active.j.stops[active.i], pl = byId[s.place];
      say(`${pl ? pl.label + ". " : ""}${s.caption}`);
      show();
    }
  }
  const begin = new Map();     // (each journey's start, from a stop: its seal's, and a link's)
  for (const j of list) {
    const b = document.createElement("button");
    b.className = "seal journey";
    b.style.setProperty("--jc", j.colour || "#8c2f1c");
    b.innerHTML = `<b>${j.title}</b><small>${j.subtitle || ""}</small>`;
    b.onclick = () => { if (active?.j === j) stop(); else begin.get(j)(0); };
    begin.set(j, (from) => {
      stop();
      dispatchEvent(new CustomEvent("ardacarta:story", { detail: "journey" }));      // (a battle under way ends: battles.js)
      mode = isTour(j) && wanted === "travel" ? "fly" : wanted;
      if (mode === "fly" && rig?.controls) rig.controls.minDistance = 7;
      active = { j, i: 0, arrivedAt: null, playing: true, s: 0 };
      prepareTravel();
      // the way as travelled (roads, rivers, the eagles' flight), drawn whichever way the journey is followed
      const way = [];
      active.legs.forEach((l) => { if (l) way.push(...(way.length ? l.pts.slice(1) : l.pts)); });
      if (way.length < 2) way.push(...j.stops.map((s) => byId[s.place]).filter(Boolean).map((p) => [p.x, p.z]));
      const under = [];
      active.legs.forEach((l, n) => { for (const [a, b] of l?.under || []) under.push([active.legStart[n - 1] + l.s0 + a, active.legStart[n - 1] + l.s0 + b]); });
      active.ribbon = routeRibbon(atlas, way, j.colour || "#8c2f1c", under);
      active.ribbon.k = active.ribbon.length / Math.max(1e-6, active.legStart[active.legStart.length - 1]);
      sealMat.color = new THREE.Color(j.colour || "#8c2f1c");
      active.mapLegs = active.legs.map((l, n) => (l ? n : -1)).filter((n) => n > 0);
      wayMap.setJourney(active.mapLegs.map((n) => active.legs[n].pts), j.stops.map((s) => byId[s.place]).filter(Boolean).map((p) => [p.x, p.z]),
        j.colour || "#8c2f1c");
      group.add(active.ribbon.mesh);
      b.setAttribute("aria-pressed", "true");
      go(from);
    });
    menu.append(b);
  }
  addEventListener("keydown", (e) => {
    if (!active || e.target?.tagName === "INPUT") return;
    if (e.key === "ArrowRight") act("next");
    else if (e.key === "ArrowLeft") act("prev");
    else if (e.key === "Escape") act("stop");
    else if (e.key === " ") { e.preventDefault(); act("play"); }
  });

  /** The eye keeps over the treetops: the near wood's crowns (forest.js) under it and a crown's width about it, or
   * 600 m over open land (as the atlas's own floor has it at this range). (A fixed 950 m over any wood left it among the
   * crowns of Mirkwood, which stand twice that.) */
  function treeFloor(x, z) {
    let top = atlas.heightAt(x, z) + 0.6;
    for (const [ox, oz] of [[0, 0], [0.35, 0], [-0.35, 0], [0, 0.35], [0, -0.35]]) {
      const c = canopyAt(x + ox, z + oz);
      if (c > 0) top = Math.max(top, atlas.heightAt(x + ox, z + oz) + c + 0.1);
    }
    return top;
  }
  // Along the way the view is held to the way, so a drag that pans the map did nothing: there a drag (left button, or
  // one finger) turns the view instead, to look about, and more gently; the map's own controls come back afterwards.
  let looking = false, savedButtons = null;
  function lookControls(on) {
    const c = rig?.controls;
    if (!c || on === looking) return;
    looking = on;
    if (on) {
      savedButtons = { left: c.mouseButtons.LEFT, one: c.touches.ONE, speed: c.rotateSpeed };
      c.mouseButtons.LEFT = THREE.MOUSE.ROTATE;
      c.touches.ONE = THREE.TOUCH.ROTATE;
      c.rotateSpeed = savedButtons.speed * 0.5;            // (a calmer turn: a sweep across the screen is about half round)
    } else if (savedButtons) {
      c.mouseButtons.LEFT = savedButtons.left;
      c.touches.ONE = savedButtons.one;
      c.rotateSpeed = savedButtons.speed;
    }
  }
  /** In a wood the company walks under crowns that stand far taller than they do (trees are drawn ~180 times life, the
   * figures far less): the trees between the eye and the company, and about them, bow down out of the way (forest.js
   * `seeThrough`), a clearing that goes along with them. Only with the company on the map, never in the other modes. */
  function seeCompany(dt) {
    const on = !!active && mode !== "fly" && mode !== "follow" && company.group.visible !== false && company.members.length > 0;
    if (on) {
      const c = seeThrough.at.value.set(0, 0, 0);
      let r = 0;
      for (const q of company.members) c.add(q.obj.position);
      c.divideScalar(company.members.length);
      for (const q of company.members) r = Math.max(r, Math.hypot(q.obj.position.x - c.x, q.obj.position.z - c.z));
      seeThrough.r.value = 0.55 + r;                            // (the band's own spread, and a crown's width about it)
    }
    seeThrough.on.value += ((on ? 1 : 0) - seeThrough.on.value) * Math.min(1, dt * 2.5);
    if (!on && seeThrough.on.value < 0.01) seeThrough.on.value = 0;
  }
  let lastT = performance.now();
  function update() {
    const now = performance.now(), dt = Math.min((now - lastT) / 1000, 0.1);
    lastT = now;
    seeCompany(dt);
    lookControls(!!active && mode === "follow");
    if (!active) return;
    wayMap.show(mode === "follow");
    if (mode !== "follow") setDark(0);
    company.tags(rig?.camera, false);
    const { ribbon, i, j } = active;
    // (reading aloud, the journey waits for the end of the caption before it moves on)
    const dwellDone = active.arrivedAt && now - active.arrivedAt > DWELL && !(voiceOn && isSpeaking());
    if (mode === "fly") {
      // The route lights up to the current stop.
      ribbon.progress.value += ((active.legStart[i] ?? 0) * ribbon.k - ribbon.progress.value) * 0.04;
      if (active.playing && dwellDone) {
        if (i < j.stops.length - 1) go(i + 1);
        else { active.playing = false; show(); }
      }
      return;
    }
    if (mode === "follow") { alongTheWay(now, dt); return; }
    // ---- travelling
    const leg = active.legs[i + 1];
    if (active.playing && !active.moving && dwellDone && !scenes.busy()) {
      scenes.stop();
      if (leg) { active.moving = true; active.arrivedAt = null; show(); } else { active.playing = false; show(); }
    }
    // (a stop's scene, once the company is gathered there and the view has come round to it)
    if (!active.moving && !active.sceneTried && active.following && active.arrivedAt && now - active.arrivedAt > 1500 && company.members.length) {
      active.sceneTried = true;
      const c = new THREE.Vector3();
      for (const q of company.members) c.add(q.obj.position);
      scenes.start(j.id, j.stops[i].place, c.divideScalar(company.members.length));
    }
    const camD0 = rig ? rig.camera.position.distanceTo(rig.controls.target) : 2;
    const grow = THREE.MathUtils.clamp(Math.pow(camD0 / 2, 0.8), 1, 30);
    if (!leg) {
      const view = scenes.update(now, dt, grow);
      if (active.following && rig) {
        rig.controls.minDistance = 0.8;
        const lead = company.group.children[0], D = byId[j.stops[i].place];
        if (view) watch(now, dt, view);
        else if (lead && D) direct(now, dt, lead.position, [0, 1], D, 0, false);
      }
      return;
    }
    const way = along(leg);
    // (a leg in parts: the company goes each part its own way; under the earth it is out of sight, the view darkened)
    const part = partAt(leg, active.s);
    if (part) company.build(part.who, part.by);                // (no change unless the part goes otherwise, or by others)
    else if (active.moving) company.build(active.plan[i + 1].who, active.plan[i + 1].by);
    const [deep, words] = underAt(leg, active.s, 2.5);
    setDark(0.78 * THREE.MathUtils.smoothstep(deep, 0, 1), words);
    if (active.playing && active.moving && active.following) {
      // ~25 s a leg at the first speed (long legs faster, short ones slower), easing in and out; under the earth faster
      // (under the earth: some seven seconds in the dark, however long the way, Moria or the Back Door's tunnel)
      const v0 = THREE.MathUtils.clamp(leg.L / 25, 2.5, Math.max(30, leg.L / 45));     // (a sea crossing: 45 s at most)
      const v = (part?.under && deep > 0 ? THREE.MathUtils.clamp((part.b - part.a) / 7, 1, v0 * 2.4) : v0) * SPEEDS[speedK];
      const ease = Math.min(1, 0.25 + Math.min(active.s, leg.L - active.s) / Math.max(4, leg.L * 0.06));
      active.s = Math.min(leg.L, active.s + v * ease * dt);
      if (active.s >= leg.L) { arriveTravel(i + 1, false); return; }
    }
    company.place(way, active.s, leg.L, now / 1000, active.moving && active.playing, grow,
      { under: leg.under, span: part ? [part.a, part.b] : null });
    const view = active.moving ? null : scenes.update(now, dt, grow);
    if (rig) company.tags(rig.camera, deep < 0.5);
    ribbon.progress.value = ((active.legStart[i] || 0) + leg.s0 + active.s) * ribbon.k;
    if (!active.following || !rig) return;
    rig.controls.minDistance = 0.8;                       // (close enough to walk beside them; 7 km again after)
    const lead = company.group.children[0];
    if (!lead) return;
    const [ax, az] = way(Math.max(0, active.s - 0.8)), [bx, bz] = way(Math.min(leg.L, active.s + 0.8)), hd = Math.hypot(bx - ax, bz - az) || 1;
    // (on the way, the stop ahead; waiting at a stop, that stop)
    const D = byId[j.stops[active.moving ? i + 1 : i].place];
    if (view) { watch(now, dt, view); return; }
    direct(now, dt, lead.position, [(bx - ax) / hd, (bz - az) / hd], D, active.moving ? Math.max(0, leg.L - active.s) : 0, active.moving);
  }
  // ---- the camera with the company: a little cinematic. Going along, low behind them and looking on ahead; nearing
  // a stop, it rises and comes round onto the line from the place through the company, so the place comes into view
  // ahead of them and grows as they come (Rivendell appearing in its valley); waiting there, it turns slowly about the
  // place. A drag or the wheel takes the view for a few seconds; the reader's zoom is kept when it comes back.
  const CHASE_D = 1.6, CHASE_E = 14, AHEAD = 0.3;
  const angTo = (a, b, k) => a + Math.atan2(Math.sin(b - a), Math.cos(b - a)) * k;
  const offset = (b, e, d) => new THREE.Vector3(Math.sin(b) * Math.cos(e) * d, Math.sin(e) * d, Math.cos(b) * Math.cos(e) * d);
  function direct(now, dt, P, H, D, r, moving) {
    const { camera, controls } = rig;
    cine.watch = null;
    const rel = camera.position.clone().sub(controls.target), curD = rel.length();
    if (now - lastUser < 3500) {                             // (the reader has the view: it stays on the company as they left it)
      const dx = P.x - controls.target.x, dy = P.y + 0.05 - controls.target.y, dz = P.z - controls.target.z;
      controls.target.x += dx; controls.target.y += dy; controls.target.z += dz;
      camera.position.x += dx; camera.position.y += dy; camera.position.z += dz;
      if (cine.st) cine.zoom = THREE.MathUtils.clamp(curD / Math.max(cine.base, 1e-3), 0.35, 3);
      cine.st = null; cine.prevP = null;
      return;
    }
    // (taking over from wherever the view is: after a flight, or the reader's own turn)
    cine.st ??= { b: Math.atan2(rel.x, rel.z), e: Math.asin(THREE.MathUtils.clamp(rel.y / Math.max(curD, 1e-6), -1, 1)), d: curD, T: controls.target.clone() };
    const st = cine.st;
    const R = Math.max(0.8, rig.pieceR?.(D?.id) || 0), dP = D ? Math.hypot(D.x - P.x, D.z - P.z) : 0;
    // how far into the arrival: 0 on the road, 1 at the stop (from some miles out, more for a great place)
    const a = !D ? 0 : moving ? 1 - THREE.MathUtils.smoothstep(r, R * 0.5, Math.max(9, R * 4.5)) : 1;
    const bChase = Math.atan2(-H[0], -H[1]);                 // (behind them, along the way)
    const bLine = D && dP > 0.05 ? Math.atan2(P.x - D.x, P.z - D.z) : bChase;
    if (moving) cine.orbit0 = 0; else cine.orbit0 ||= now;
    let b = angTo(bChase, bLine, a) + (moving ? 0 : (now - cine.orbit0) / 1000 * 0.045);   // (a slow turn while waiting)
    // (in a wood the company walks under the crowns: the eye stands further off and higher, to see down between them)
    let wood = 0;
    for (const f of [-0.6, -0.2, 0.2, 0.6, 1.0]) if (canopyAt(P.x + H[0] * f, P.z + H[1] * f) > 0) wood += 0.2;
    cine.wood = (cine.wood ?? wood) + (wood - (cine.wood ?? wood)) * (1 - Math.exp(-dt * 0.8));
    // (the crowns in the way bow down about the company (forest.js seeThrough), so the eye need not climb so steep: it
    // stays low enough to see the wood stand tall about them and ahead)
    const woodE = seeThrough.on.value > 0.5 ? 16 : 30;
    let e = THREE.MathUtils.degToRad(CHASE_E + 11 * a + woodE * cine.wood * (1 - a));
    const frameD = D ? THREE.MathUtils.clamp(Math.min(dP * 1.1 + R * 2.4, rig.frameDist?.(D) ?? 40), CHASE_D, 45) : CHASE_D;
    cine.base = THREE.MathUtils.lerp(CHASE_D * (1 + (seeThrough.on.value > 0.5 ? 0.5 : 0.9) * cine.wood), frameD, a);
    const d = cine.base * cine.zoom;
    // what is looked at: a little ahead of the company, drawn toward the place as they come to it
    const T = new THREE.Vector3(P.x + H[0] * AHEAD * (1 - a), P.y, P.z + H[1] * AHEAD * (1 - a));
    if (D) {
      const k = 0.55 * a, dy = atlas.heightAt(D.x, D.z);
      T.set(T.x + (D.x - T.x) * k, T.y + (dy - T.y) * k, T.z + (D.z - T.z) * k);
    }
    // (lifted till no ridge, nor the roof of a wood, stands between the eye and what it looks at)
    for (let tries = 0; tries < 9; tries++) {
      const C = T.clone().add(offset(b, e, d));
      let clear = true;
      for (const f of [0.12, 0.28, 0.44, 0.6, 0.74]) {      // (not the last stretch: the land the company stands on)
        const x = C.x + (T.x - C.x) * f, z = C.z + (T.z - C.z) * f, y = C.y + (T.y - C.y) * f;
        // (the crowns in the lane to the company have bowed out of the way: forest.js seeThrough)
        const crown = seeThrough.on.value > 0.5 ? 0.05 : canopyAt(x, z) + 0.05;
        if (atlas.heightAt(x, z) + Math.max(0.05, crown) > y) { clear = false; break; }
      }
      if (clear) break;
      e = Math.min(e + THREE.MathUtils.degToRad(5), THREE.MathUtils.degToRad(62));
    }
    // eased: the look carried along with the company, then drawn toward where it should be
    const k = 1 - Math.exp(-dt * 1.3);
    if (cine.prevP && cine.wasMoving === moving && P.distanceTo(cine.prevP) < 3) st.T.add(P.clone().sub(cine.prevP));   // (not across a jump to a stop's far side)
    cine.prevP = P.clone(); cine.wasMoving = moving;
    st.T.lerp(T, 1 - Math.exp(-dt * 2.2));
    st.b = angTo(st.b, b, k); st.e += (e - st.e) * k; st.d += (d - st.d) * k;
    controls.target.copy(st.T);
    camera.position.copy(st.T).add(offset(st.b, st.e, st.d));
    // (the eye above the land, and above the treetops: the near woods' crowns stand a quarter-mile high at the map's
    // scale, the great forests' more)
    const floor = Math.max(atlas.heightAt(camera.position.x, camera.position.z) + 0.4, treeFloor(camera.position.x, camera.position.z));
    if (camera.position.y < floor) camera.position.y = floor;
  }
  /** The view on a stop's scene: drawn to what it asks to see (`focus`, from `dist` km at `elev` degrees), turning
   * slowly about it, lifted over ridges between, shaken when the earth shakes. The reader's drag still takes it. */
  /** How far the eye must rise over `elev` to see `T` from bearing `b` at `d` km clear of the land and the woods. */
  function liftFor(T, b, e, d) {
    let lift = 0;
    for (; lift < 9; lift++) {
      const C = T.clone().add(offset(b, e + THREE.MathUtils.degToRad(5 * lift), d));
      let clear = C.y >= treeFloor(C.x, C.z);                // (the eye itself kept over the land: see treeFloor)
      for (const f of [0.1, 0.25, 0.4, 0.55, 0.7]) {
        const x = C.x + (T.x - C.x) * f, z = C.z + (T.z - C.z) * f, y = C.y + (T.y - C.y) * f;
        // (the woods' crowns only near the eye: about the scene itself the figures stand in the open, a dell or a
        // glade, and the token trees' crowns, far taller than the figures, would put the eye straight overhead)
        if (atlas.heightAt(x, z) + Math.max(0.05, f < 0.45 ? canopyAt(x, z) + 0.05 : 0) > y) { clear = false; break; }
      }
      if (clear) break;
    }
    return lift;
  }
  /** The side to see a scene from: the clearest near the present view (a hill between turned round, not looked over). */
  function sceneBearing(T, d, elev) {
    const { camera, controls } = rig;
    const b0 = Math.atan2(camera.position.x - controls.target.x, camera.position.z - controls.target.z), e = THREE.MathUtils.degToRad(elev);
    let best = b0, cost = Infinity;
    for (let k = 0; k < 16; k++) {
      const b = b0 + (k < 8 ? k : k - 16) * Math.PI / 8;
      const c = liftFor(T, b, e, d) + Math.abs(Math.atan2(Math.sin(b - b0), Math.cos(b - b0))) * 0.8;
      if (c < cost) { cost = c; best = b; }
    }
    return best;
  }
  function watch(now, dt, view) {
    const { camera, controls } = rig;
    if (now - lastUser < 3500) { cine.watch = null; return; }
    cine.st = null; cine.prevP = null;
    const rel = camera.position.clone().sub(controls.target), curD = rel.length();
    const bNow = Math.atan2(rel.x, rel.z), e0 = Math.asin(THREE.MathUtils.clamp(rel.y / Math.max(curD, 1e-6), -1, 1));
    cine.watch ??= { b: view.bearing ?? sceneBearing(view.focus, view.dist, view.elev ?? 24) };
    cine.watch.b += dt * 0.035;                              // (a slow turn about it)
    const kb = 1 - Math.exp(-dt * 1.0);
    const b0 = angTo(bNow, cine.watch.b, kb);
    const T = controls.target.lerp(view.focus, 1 - Math.exp(-dt * 1.6));
    const e = THREE.MathUtils.degToRad(view.elev ?? 24) + THREE.MathUtils.degToRad(5 * liftFor(T, b0, THREE.MathUtils.degToRad(view.elev ?? 24), view.dist));
    const k = 1 - Math.exp(-dt * 1.2);
    camera.position.copy(T).add(offset(b0, e0 + (Math.min(e, THREE.MathUtils.degToRad(62)) - e0) * k, curD + (view.dist - curD) * k));
    if (view.shake) camera.position.add(new THREE.Vector3(Math.random() - 0.5, Math.random() - 0.5, Math.random() - 0.5).multiplyScalar(view.shake * curD * 0.05));
    const floor = treeFloor(camera.position.x, camera.position.z);
    if (camera.position.y < floor) camera.position.y = floor;
  }
  /** Along the way: the view itself goes on along the way at the chosen pace, low over the land and looking ahead.
   * The reader may turn it about and zoom out to see where they are; it turns with the way's bends, and a moment
   * after they let it be it comes back round to look on along the way ("◎": at once, and back down to the ground). */
  function alongTheWay(now, dt) {
    const { ribbon, i } = active;
    const leg = active.legs[i + 1];
    const dwellDone = active.arrivedAt && now - active.arrivedAt > DWELL && !(voiceOn && isSpeaking());
    if (active.playing && !active.moving && dwellDone) {
      if (leg) { active.moving = true; active.arrivedAt = null; show(); } else { active.playing = false; show(); }
    }
    if (!leg) { seal.visible = false; if (active.following && rig) rig.controls.minDistance = 0.8; return; }
    const way = along(leg), part = partAt(leg, active.s), by = part ? part.by : active.plan[i + 1].by;
    // Waiting at a stop, the view stays on the side it came from, looking at the place while its caption shows; setting
    // out, it glides across the place's miniature to where the next leg begins, at its far edge.
    const came = !active.moving && active.legs[i] ? active.legs[i] : null;
    const W = came || leg, wayW = came ? along(came) : way, sW = came ? came.L : active.s;
    const pW = partAt(W, sW), byW = pW ? pW.by : came ? active.plan[i].by : by;
    // (a new pace is taken up over a second or so, not at a lurch)
    const want_v = PACES[paceK][0] * LEAGUE;
    active.v = (active.v ?? want_v) + (want_v - (active.v ?? want_v)) * Math.min(1, dt * 1.5);
    const v = active.v;
    if (active.playing && active.moving && active.following) {
      // (easing out of each stop and into the next over a couple of seconds' going)
      const ease = Math.min(1, 0.15 + Math.min(active.s, leg.L - active.s) / Math.max(0.6, v * 2.5));
      active.s = Math.min(leg.L, active.s + v * ease * dt);
      if (active.s >= leg.L) { arriveTravel(i + 1, false); return; }
    }
    // the point on the way, and the way's heading over a stretch before and after it (its small bends smoothed)
    const [x, z] = wayW(sW);
    const look = THREE.MathUtils.clamp(v * 1.5, 1.2, 6);
    const [ax, az] = wayW(Math.max(0, sW - look)), [bx, bz] = wayW(Math.min(W.L, sW + look));
    const hd = Math.hypot(bx - ax, bz - az) || 1;
    // (the Eagles' flight rises and falls over its own part of a leg)
    const [fa, fb] = pW ? [pW.a, pW.b] : [0, W.L], key = pW || W;
    key.mid ??= [0.25, 0.5, 0.75].map((f) => atlas.heightAt(...wayW(fa + (fb - fa) * f)));
    const y = heightOf(x, z, (bx - ax) / hd, (bz - az) / hd, byW, (sW - fa) / Math.max(fb - fa, 1e-6), key.mid);
    ribbon.progress.value = ((active.legStart[i] || 0) + leg.s0 + active.s) * ribbon.k;
    if (!rig) return;
    const { camera, controls } = rig;
    const camD = camera.position.distanceTo(controls.target);
    const kmPerPx = 2 * camD * Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)) / innerHeight;
    seal.visible = kmPerPx > 0.02;
    // (the route's ribbon only once zoomed out: close in the little map shows the way, and the ribbon, laid between
    // sampled heights, cut through ridges where no road runs)
    journeyUniforms.near.value = THREE.MathUtils.smoothstep(kmPerPx, 0.012, 0.03);
    seal.position.set(x, y + 0.05, z);
    seal.scale.setScalar(kmPerPx * 9);
    // (under the earth: dark, coming on and lifting over the first and last stretch)
    const fade = Math.max(3, v * 1.5);                      // (over a second and a half's going at least)
    const [deep, words] = active.moving ? underAt(leg, active.s, fade) : [0, null];
    const inDark = deep;
    setDark(THREE.MathUtils.smoothstep(inDark, 0, 1), words);
    // (a few times a second: what you are passing and how far on the next stop is; the little map)
    if (now - (active.hudAt || 0) > 250) {
      active.hudAt = now;
      const next = byId[active.j.stops[i + 1].place], left = Math.round((leg.L - active.s) / LEAGUE), by_ = inDark > 0.5 ? null : passing(x, z);
      const text = t("{how}, {far} to {place}", { how: BY_WORD[by] || "", far: left < 1 ? t("under a league") : t(left === 1 ? "{n} league" : "{n} leagues", { n: left }),
        place: next ? next.label : t("the next stop") })
        + (by_ && by_ !== next?.label ? t(" · passing {place}", { place: by_ }) : "");
      const w = bar.querySelector(".jwhere");
      if (w && active.moving && w.textContent !== text) w.textContent = text;
      const travelled = [];
      for (const n of active.mapLegs) {
        if (n <= i) travelled.push(active.legs[n].pts);
        else if (n === i + 1) {
          const upTo = leg.s0 + active.s, part = [];
          for (let k = 0; k < leg.pts.length && leg.cum[k] < upTo; k++) part.push(leg.pts[k]);
          part.push([x, z]);
          travelled.push(part);
        }
      }
      wayMap.draw(travelled, [x, z], Math.atan2(controls.target.x - camera.position.x, controls.target.z - camera.position.z));
    }
    // (a stop's miniature is crossed at a glide, not a jump: the next leg sets out from its far edge)
    if (active.prevPt && active.following) {
      const jx = x - active.prevPt[0], jy = y - active.prevPt[1], jz = z - active.prevPt[2];
      const jump = Math.hypot(jx, jz);
      if (jump > Math.max(0.6, v * dt * 3) && jump < 40) {   // (anything further is a move elsewhere, not a stop crossed)
        const g = active.glide || [0, 0, 0];
        active.glide = [g[0] - jx, g[1] - jy, g[2] - jz];
      }
    }
    active.prevPt = [x, y, z];
    let gx = 0, gy = 0, gz = 0;
    if (active.glide) {
      const f = Math.exp(-dt / 0.6);
      active.glide = active.glide.map((q) => q * f);
      [gx, gy, gz] = active.glide;
      if (Math.hypot(gx, gz) < 0.01) active.glide = null;
    }
    if (!active.following) return;
    controls.minDistance = 0.8;
    // The view goes on with the point, keeping the angle the reader turned it to...
    // (in a wood the point looked at rises to the treetops, so the view goes over the forest roof with the horizon
    // ahead, not down into the crowns; it comes down again where a road or river runs between the trees. And where
    // the land behind stands high, coming down off a pass or a ridge, it rises with it, so the eye keeps its low angle
    // and rides over the relief rather than looking steeply down into it.)
    const behind = camD < 30 ? treeFloor(camera.position.x, camera.position.z) - camD * Math.sin(THREE.MathUtils.degToRad(VIEW_PITCH)) - y : 0;
    const lift = Math.max(LIFT, treeFloor(x, z) - y - 0.1, behind);
    active.lift = (active.lift ?? lift) + (lift - (active.lift ?? lift)) * Math.min(1, dt * 1.2);
    const dx = x + gx - controls.target.x, dy = y + gy + active.lift - controls.target.y, dz = z + gz - controls.target.z;
    controls.target.x += dx; controls.target.y += dy; controls.target.z += dz;
    camera.position.x += dx; camera.position.y += dy; camera.position.z += dz;
    // ...turning with the way's bends (not when looking down on the map from far out)...
    // (the side the view is from: behind, over the way itself a view's length back, so on a winding road or river the
    // eye stays down in its lane between the trees rather than over the wood beside it; at a leg's start, the heading)
    const [qx, qz] = wayW(Math.max(0, sW - VIEW_D));
    const want = Math.hypot(qx - x, qz - z) > 1 ? Math.atan2(qx - x, qz - z) : Math.atan2(-(bx - ax), -(bz - az));
    active.yaw ??= want;
    let turn = Math.atan2(Math.sin(want - active.yaw), Math.cos(want - active.yaw)) * Math.min(1, dt * 1.2);
    active.yaw += turn;
    turn *= 1 - THREE.MathUtils.smoothstep(camD, 30, 150);
    const rh = Math.hypot(camera.position.x - controls.target.x, camera.position.z - controls.target.z);
    let az0 = Math.atan2(camera.position.x - controls.target.x, camera.position.z - controls.target.z) + turn;
    // ...and coming back round and down to look along the way a moment after the reader lets it be (the treetops may
    // have lifted it), or at once with the button, which also brings it back to its distance
    const back = active.reset ? 2.5 : active.moving && now - lastUser > IDLE && camD < 60 ? 0.6 : 0;
    if (back) az0 += Math.atan2(Math.sin(active.yaw - az0), Math.cos(active.yaw - az0)) * Math.min(1, dt * back);
    camera.position.x = controls.target.x + Math.sin(az0) * rh;
    camera.position.z = controls.target.z + Math.cos(az0) * rh;
    if (back) {
      const off = camera.position.clone().sub(controls.target), r = off.length(), k = Math.min(1, dt * back);
      const el = Math.asin(THREE.MathUtils.clamp(off.y / r, -1, 1));
      const r1 = active.reset ? r * Math.pow(VIEW_D / r, k) : r, el1 = el + (THREE.MathUtils.degToRad(VIEW_PITCH) - el) * k;
      camera.position.set(controls.target.x + Math.sin(az0) * Math.cos(el1) * r1, controls.target.y + Math.sin(el1) * r1,
        controls.target.z + Math.cos(az0) * Math.cos(el1) * r1);
      if (active.reset && Math.abs(r1 - VIEW_D) < 0.02 && Math.abs(Math.atan2(Math.sin(active.yaw - az0), Math.cos(active.yaw - az0))) < 0.02) active.reset = false;
    }
    const floor = treeFloor(camera.position.x, camera.position.z);
    if (camera.position.y < floor) camera.position.y += (floor - camera.position.y) * Math.min(1, dt * 6);
  }
  // (the keyboard and the phone's motion move the view too: the company's camera waits for them as for the fingers,
  // and along the way the view leaves the reader's angle be)
  return { group, update, stop, company, get active() { return active; },
    /** What a link to the present stop says, and its names (share.js). */
    now: () => {
      if (!active) return null;
      const { j, i } = active, s = j.stops[i];
      return { params: { journey: slugOf(j), stop: i + 1 }, title: byId[s.place]?.label || j.title, sub: `${j.title}${s.date ? ` · ${localDate(s.date)}` : ""}` };
    },
    /** Start a journey from a link's words; false if this map has no such journey. */
    open: (slug, stop) => {
      const f = findStory(list, slug, stop, (j) => j.stops.length);
      if (f) begin.get(f.story)(f.i);
      return !!f;
    },
    /** How far along the leg to the next stop (0..1), while the company or the view is on the way; else null. */
    progress: () => {
      const leg = active && mode !== "fly" && active.moving ? active.legs[active.i + 1] : null;
      return leg ? THREE.MathUtils.clamp(active.s / leg.L, 0, 1) : null;
    },
    userMoved: () => { lastUser = performance.now(); if (active) active.reset = false; } };
}
