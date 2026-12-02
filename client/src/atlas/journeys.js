// Journeys through the stories: the company travelling the way from stop to stop with a short caption at each (or,
// "Fly over", a guided flight from stop to stop), and the route drawn across the land as it is travelled
// (data/journeys, via meta.journeys; the way and the company in travel.js).
import { canSpeak, speak, stopSpeaking, isSpeaking } from "../speech.js";
import * as THREE from "three/webgpu";
import { color, float, attribute, uniform, smoothstep, abs, fract, mix, time, positionGeometry, vec3, max } from "three/tsl";
import { makeRouter, buildCompany, legPlan } from "./travel.js";

const DWELL = 9000;          // ms at each stop after arriving (auto-play)
const SPEEDS = [1, 2, 4];    // travel speed steps
const W = 0.16;              // km: built width; widened per frame to stay a few pixels wide

/** Per frame: the route's half-width (km) for the current zoom. */
// lift: km above the ground; near: 0 close in, where the road or river itself shows the way and the ribbon hid the company
export const journeyUniforms = { halfWidth: uniform(W / 2), lift: uniform(0.25), near: uniform(1) };

/** A draped ribbon through the stops; `progress` (km along) lights the part already travelled. */
function routeRibbon(atlas, pts, col) {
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
  const pos = [], idx = [], acr = [], alg = [], stopAt = [], sd = [];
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
  m.opacityNode = float(1).sub(smoothstep(0.6, 1.0, edge)).mul(mix(dash.mul(0.35), float(0.95), done)).mul(journeyUniforms.near);
  const mesh = new THREE.Mesh(geo, m);
  mesh.renderOrder = 4;
  mesh.frustumCulled = false;
  return { mesh, progress, stopAt, length: s };
}

export function buildJourneys(atlas, { goTo, rig }) {
  const list = atlas.meta.journeys || [];
  const group = new THREE.Group();
  const byId = Object.fromEntries([...atlas.meta.places, ...(atlas.meta.areas || [])].map((p) => [p.id, p]));   // (the Eagles' Eyrie is a named point)
  const host = document.querySelector(".cartouche-inner");
  const bar = document.createElement("div");
  bar.className = "journey-bar parchment";
  bar.hidden = true;
  document.body.append(bar);
  if (!list.length || !host) return { group, update() {}, stop() {} };

  const menu = document.createElement("div");
  menu.className = "journeys";
  menu.innerHTML = `<span class="jl">Journeys</span>`;
  host.append(menu);

  // Travel: the company goes along the way (travel.js), the camera following low behind it. Fly over: the guided
  // flight from stop to stop. Travel is the default; the choice is remembered.
  const route = makeRouter(atlas.meta);
  const company = buildCompany(atlas);
  group.add(company.group);
  let travelMode = localStorage.getItem("ardacarta.journeyMode") !== "fly";
  let speedK = 0, lastUser = 0;
  if (rig?.canvas) for (const ev of ["pointerdown", "wheel"]) rig.canvas.addEventListener(ev, () => { lastUser = performance.now(); }, { passive: true });

  let active = null;          // { j, ribbon, i, arrivedAt, playing, plan, legs, legStart, s, following }
  // Read aloud: each stop's place and caption spoken (for children not yet reading), the choice remembered.
  let voiceOn = canSpeak && localStorage.getItem("ardacarta.voice") === "1";
  const say = (text) => (voiceOn ? speak(text) : stopSpeaking());
  function stop() {
    stopSpeaking();
    if (rig?.controls) rig.controls.minDistance = 7;
    if (active) group.remove(active.ribbon.mesh);
    active = null;
    company.clear();
    bar.hidden = true;
    menu.querySelectorAll("button").forEach((b) => b.setAttribute("aria-pressed", "false"));
  }
  const BY_WORD = { walk: "on foot", ride: "riding", boat: "by boat", barrels: "in barrels", eagles: "borne by the Eagles" };
  function show() {
    const { j, i } = active;
    const s = j.stops[i];
    const pl = byId[s.place];
    const onWay = travelMode && active.moving && i + 1 < j.stops.length;
    const next = onWay ? byId[j.stops[i + 1].place] : null;
    const where = onWay ? `on the way to ${next ? next.label : "the next stop"}, ${BY_WORD[active.plan[i + 1].by] || ""}`
      : `${pl ? pl.label : ""}${s.date ? " · " + s.date : ""}`;
    bar.innerHTML = `
      <div class="jt"><b>${j.title}</b><span>${i + 1} / ${j.stops.length} · ${where}</span></div>
      <p>${s.caption}</p>
      <div class="jsrc">${(s.sources || []).join(" · ")}</div>
      <div class="jbtn">
        <button data-a="mode" class="mode" title="${travelMode ? "Fly from place to place instead" : "Travel along the way with the company"}">${travelMode ? "Fly over" : "Travel with them"}</button>
        ${travelMode ? `<button data-a="speed" title="Travel faster">×${SPEEDS[speedK]}</button>` : ""}
        <button data-a="prev" ${i === 0 ? "disabled" : ""}>◂</button>
        <button data-a="play">${active.playing ? "❚❚" : "▶"}</button>
        <button data-a="next" ${i === j.stops.length - 1 ? "disabled" : ""}>▸</button>
        ${canSpeak ? `<button data-a="voice" aria-pressed="${voiceOn}" title="${voiceOn ? "Stop reading aloud" : "Read aloud"}">${voiceOn ? "🔊" : "🔈"}</button>` : ""}
        <button data-a="stop" title="End the journey">×</button>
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
      const pts = route(P[i - 1], P[i], active.plan[i].by);
      const cum = [0];
      for (let k = 1; k < pts.length; k++) cum.push(cum[k - 1] + Math.hypot(pts[k][0] - pts[k - 1][0], pts[k][1] - pts[k - 1][1]));
      const full = cum[cum.length - 1];
      // (the company sets out from the edge of a stop's miniature and halts at the next one's, not inside them)
      const rA = rig?.pieceR?.(j.stops[i - 1].place) || 0, rB = rig?.pieceR?.(s.place) || 0;
      const s0 = Math.min(rA * 1.25, full * 0.35), s1 = full - Math.min(rB * 1.25, full * 0.35);
      return { pts, cum, full, s0, L: Math.max(0.01, s1 - s0) };
    });
    active.legStart = [0];
    for (let i = 1; i < j.stops.length; i++) active.legStart.push(active.legStart[i - 1] + (active.legs[i]?.full || 0));
  }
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
    active.i = i;
    active.s = 0;
    active.moving = false;
    active.arrivedAt = null;
    const leg = active.legs[i + 1];
    const plan = active.plan[Math.min(i + 1, j.stops.length - 1)];
    company.build(plan.who, leg ? plan.by : "walk");
    const pl = byId[j.stops[i].place];
    const prev = active.legs[i];
    const here = leg ? along(leg) : prev ? ((u) => along(prev)(prev.L + u)) : () => [pl.x, pl.z];
    company.place(here, 0, leg ? leg.L : 0, performance.now() / 1000, false);
    const settle = () => { if (active) { active.following = true; active.arrivedAt = performance.now(); } };
    if (fly && pl && rig) {
      active.following = false;
      rig.controls.minDistance = 0.8;                       // (or the flight in would stop 7 km off)
      const [x0, z0] = here(0), [x1, z1] = leg ? here(Math.min(3, leg.L)) : [x0, z0 - 1];
      // from ahead of them, looking back at the company with the place behind it (once they set out, the camera
      // swings round behind them)
      const heading = Math.atan2(x1 - x0, z1 - z0);
      const hop = Math.hypot(x0 - rig.controls.target.x, z0 - rig.controls.target.z);
      // (further back on a narrow, upright screen, whose view is as tall but much narrower)
      rig.flyTo(x0, z0, 1.5 * Math.max(1, 1.15 / rig.camera.aspect), THREE.MathUtils.clamp(2000 + hop * 6, 2400, 6500), settle, 18, Math.min(700, hop * 0.45), heading);
    } else settle();
    show();
    say(`${pl ? pl.label + ". " : ""}${j.stops[i].caption}`);
  }
  function go(i) {
    const { j } = active;
    i = Math.max(0, Math.min(j.stops.length - 1, i));
    if (travelMode) { arriveTravel(i, true); return; }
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
    else if (a === "speed") { speedK = (speedK + 1) % SPEEDS.length; show(); }
    else if (a === "mode") {
      travelMode = !travelMode;
      localStorage.setItem("ardacarta.journeyMode", travelMode ? "travel" : "fly");
      if (!travelMode) { company.clear(); if (rig?.controls) rig.controls.minDistance = 7; }
      go(active.i);
    } else if (a === "voice") {
      voiceOn = !voiceOn;
      localStorage.setItem("ardacarta.voice", voiceOn ? "1" : "0");
      const s = active.j.stops[active.i], pl = byId[s.place];
      say(`${pl ? pl.label + ". " : ""}${s.caption}`);
      show();
    }
  }
  for (const j of list) {
    const b = document.createElement("button");
    b.className = "seal journey";
    b.style.setProperty("--jc", j.colour || "#8c2f1c");
    b.innerHTML = `<b>${j.title}</b><small>${j.subtitle || ""}</small>`;
    b.onclick = () => {
      const was = active?.j === j;
      stop();
      if (was) return;
      active = { j, i: 0, arrivedAt: null, playing: true, s: 0 };
      prepareTravel();
      // the way as travelled (roads, rivers, the eagles' flight), drawn whichever way the journey is followed
      const way = [];
      active.legs.forEach((l) => { if (l) way.push(...(way.length ? l.pts.slice(1) : l.pts)); });
      if (way.length < 2) way.push(...j.stops.map((s) => byId[s.place]).filter(Boolean).map((p) => [p.x, p.z]));
      active.ribbon = routeRibbon(atlas, way, j.colour || "#8c2f1c");
      active.ribbon.k = active.ribbon.length / Math.max(1e-6, active.legStart[active.legStart.length - 1]);
      group.add(active.ribbon.mesh);
      b.setAttribute("aria-pressed", "true");
      go(0);
    };
    menu.append(b);
  }
  addEventListener("keydown", (e) => {
    if (!active || e.target?.tagName === "INPUT") return;
    if (e.key === "ArrowRight") act("next");
    else if (e.key === "ArrowLeft") act("prev");
    else if (e.key === "Escape") act("stop");
    else if (e.key === " ") { e.preventDefault(); act("play"); }
  });

  let lastT = performance.now();
  function update() {
    const now = performance.now(), dt = Math.min((now - lastT) / 1000, 0.1);
    lastT = now;
    if (!active) return;
    const { ribbon, i, j } = active;
    // (reading aloud, the journey waits for the end of the caption before it moves on)
    const dwellDone = active.arrivedAt && now - active.arrivedAt > DWELL && !(voiceOn && isSpeaking());
    if (!travelMode) {
      // The route lights up to the current stop.
      ribbon.progress.value += ((active.legStart[i] ?? 0) * ribbon.k - ribbon.progress.value) * 0.04;
      if (active.playing && dwellDone) {
        if (i < j.stops.length - 1) go(i + 1);
        else { active.playing = false; show(); }
      }
      return;
    }
    // ---- travelling
    const leg = active.legs[i + 1];
    if (active.playing && !active.moving && dwellDone) {
      if (leg) { active.moving = true; active.arrivedAt = null; show(); } else { active.playing = false; show(); }
    }
    if (!leg) { if (active.following && rig) rig.controls.minDistance = 0.8; return; }
    const way = along(leg);
    if (active.playing && active.moving && active.following) {
      // ~25 s a leg at the first speed (long legs faster, short ones slower), easing in and out
      const v = THREE.MathUtils.clamp(leg.L / 25, 2.5, 30) * SPEEDS[speedK];
      const ease = Math.min(1, 0.25 + Math.min(active.s, leg.L - active.s) / Math.max(4, leg.L * 0.06));
      active.s = Math.min(leg.L, active.s + v * ease * dt);
      if (active.s >= leg.L) { arriveTravel(i + 1, false); return; }
    }
    const camD = rig ? rig.camera.position.distanceTo(rig.controls.target) : 2;
    company.place(way, active.s, leg.L, now / 1000, active.moving && active.playing, THREE.MathUtils.clamp(Math.pow(camD / 2, 0.8), 1, 30));
    ribbon.progress.value = ((active.legStart[i] || 0) + leg.s0 + active.s) * ribbon.k;
    if (!active.following || !rig) return;
    rig.controls.minDistance = 0.8;                       // (close enough to walk beside them; 7 km again after)
    // The camera keeps its place about the company; let alone a moment, it swings round behind them.
    const lead = company.group.children[0];
    if (!lead) return;
    const { camera, controls } = rig;
    const dx = lead.position.x - controls.target.x, dy = lead.position.y + 0.05 - controls.target.y, dz = lead.position.z - controls.target.z;
    controls.target.x += dx; controls.target.y += dy; controls.target.z += dz;
    camera.position.x += dx; camera.position.y += dy; camera.position.z += dz;
    if (now - lastUser > 2500 && active.moving) {
      const [ax, az] = way(Math.max(0, active.s - 0.8)), [bx, bz] = way(Math.min(leg.L, active.s + 0.8));
      const want = Math.atan2(-(bx - ax), -(bz - az));
      const rx = camera.position.x - controls.target.x, rz = camera.position.z - controls.target.z, rh = Math.hypot(rx, rz);
      let a = Math.atan2(rx, rz), d = want - a;
      d = Math.atan2(Math.sin(d), Math.cos(d));
      a += d * Math.min(1, dt * 0.7);
      camera.position.x = controls.target.x + Math.sin(a) * rh;
      camera.position.z = controls.target.z + Math.cos(a) * rh;
    }
    // (above the treetops: the near woods' crowns stand a quarter-mile high at the map's scale, the great forests' more)
    const wood = /forest|woodland|taiga/.test(atlas.biomeNames[atlas.biomeAt(camera.position.x, camera.position.z)] || "");
    const floor = atlas.heightAt(camera.position.x, camera.position.z) + (wood ? 0.95 : 0.4);
    if (camera.position.y < floor) camera.position.y += (floor - camera.position.y) * Math.min(1, dt * 6);
  }
  // (the keyboard and the phone's motion move the view too: the company's camera waits for them as for the fingers)
  return { group, update, stop, company, get active() { return active; }, userMoved: () => { lastUser = performance.now(); } };
}
