// Journeys through the stories: a guided flight from stop to stop with a short caption,
// and the route drawn across the land as it is travelled (data/journeys, via meta.journeys).
import * as THREE from "three/webgpu";
import { color, float, attribute, uniform, smoothstep, abs, fract, mix, time, positionGeometry, vec3, max } from "three/tsl";

const DWELL = 9000;          // ms at each stop after arriving (auto-play)
const W = 0.16;              // km: built width; widened per frame to stay a few pixels wide

/** Per frame: the route's half-width (km) for the current zoom. */
export const journeyUniforms = { halfWidth: uniform(W / 2) };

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
  m.positionNode = positionGeometry.sub(vec3(side.x, 0, side.y).mul(across).mul(grow)).add(vec3(0, grow.mul(0.6), 0));
  const done = float(1).sub(smoothstep(progress.sub(0.5), progress, along));
  // Travelled: bright, with a light running along it. Ahead: faint dashes.
  const dash = smoothstep(0.35, 0.5, fract(along.div(4.0))).mul(float(1).sub(smoothstep(0.75, 0.9, fract(along.div(4.0)))));
  const pulse = smoothstep(0.9, 1.0, fract(along.div(60).sub(time.mul(0.25)))).mul(done);
  m.colorNode = mix(color(col), color(0xfff4d0), pulse.mul(0.7));
  m.opacityNode = float(1).sub(smoothstep(0.6, 1.0, edge)).mul(mix(dash.mul(0.35), float(0.95), done));
  const mesh = new THREE.Mesh(geo, m);
  mesh.renderOrder = 4;
  mesh.frustumCulled = false;
  return { mesh, progress, stopAt, length: s };
}

export function buildJourneys(atlas, { goTo }) {
  const list = atlas.meta.journeys || [];
  const group = new THREE.Group();
  const byId = Object.fromEntries(atlas.meta.places.map((p) => [p.id, p]));
  const host = document.querySelector(".cartouche-inner");
  const bar = document.createElement("div");
  bar.className = "journey-bar parchment";
  bar.hidden = true;
  document.body.append(bar);
  if (!list.length || !host) return { group, update() {} };

  const menu = document.createElement("div");
  menu.className = "journeys";
  menu.innerHTML = `<span class="jl">Journeys</span>`;
  host.append(menu);

  let active = null;          // { j, ribbon, i, arrivedAt, playing }
  // Read aloud: each stop's place and caption spoken (for children not yet reading), the choice remembered.
  const synth = typeof speechSynthesis !== "undefined" ? speechSynthesis : null;
  let voiceOn = !!synth && localStorage.getItem("ardamap.voice") === "1";
  const pickVoice = () => {
    const vs = synth ? synth.getVoices() : [];
    return vs.find((v) => /en-GB/i.test(v.lang)) || vs.find((v) => /^en/i.test(v.lang)) || null;
  };
  function speak(text) {
    if (!synth) return;
    synth.cancel();
    if (!voiceOn || !text) return;
    const u = new SpeechSynthesisUtterance(text);
    const v = pickVoice();
    if (v) { u.voice = v; u.lang = v.lang; }
    u.rate = 0.92;
    synth.speak(u);
  }
  function stop() {
    synth?.cancel();
    if (active) group.remove(active.ribbon.mesh);
    active = null;
    bar.hidden = true;
    menu.querySelectorAll("button").forEach((b) => b.setAttribute("aria-pressed", "false"));
  }
  function show() {
    const { j, i } = active;
    const s = j.stops[i];
    const pl = byId[s.place];
    bar.innerHTML = `
      <div class="jt"><b>${j.title}</b><span>${i + 1} / ${j.stops.length} · ${pl ? pl.label : ""}${s.date ? " · " + s.date : ""}</span></div>
      <p>${s.caption}</p>
      <div class="jsrc">${(s.sources || []).join(" · ")}</div>
      <div class="jbtn">
        <button data-a="prev" ${i === 0 ? "disabled" : ""}>◂</button>
        <button data-a="play">${active.playing ? "❚❚" : "▶"}</button>
        <button data-a="next" ${i === j.stops.length - 1 ? "disabled" : ""}>▸</button>
        ${synth ? `<button data-a="voice" aria-pressed="${voiceOn}" title="${voiceOn ? "Stop reading aloud" : "Read aloud"}">${voiceOn ? "🔊" : "🔈"}</button>` : ""}
        <button data-a="stop" title="End the journey">×</button>
      </div>`;
    bar.hidden = false;
    bar.querySelectorAll("button").forEach((b) => (b.onclick = () => act(b.dataset.a)));
  }
  function go(i) {
    const { j } = active;
    active.i = Math.max(0, Math.min(j.stops.length - 1, i));
    active.arrivedAt = null;
    const pl = byId[j.stops[active.i].place];
    if (pl) goTo(pl, () => { if (active) active.arrivedAt = performance.now(); });
    show();
    const s = j.stops[active.i];
    speak(`${pl ? pl.label + ". " : ""}${s.caption}`);
  }
  function act(a) {
    if (!active) return;
    if (a === "prev") go(active.i - 1);
    else if (a === "next") go(active.i + 1);
    else if (a === "play") { active.playing = !active.playing; active.arrivedAt = performance.now(); show(); }
    else if (a === "stop") stop();
    else if (a === "voice") {
      voiceOn = !voiceOn;
      localStorage.setItem("ardamap.voice", voiceOn ? "1" : "0");
      const s = active.j.stops[active.i], pl = byId[s.place];
      speak(voiceOn ? `${pl ? pl.label + ". " : ""}${s.caption}` : "");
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
      const pts = j.stops.map((s) => byId[s.place]).filter(Boolean).map((p) => [p.x, p.z]);
      const ribbon = routeRibbon(atlas, pts, j.colour || "#8c2f1c");
      group.add(ribbon.mesh);
      active = { j, ribbon, i: 0, arrivedAt: null, playing: true };
      b.setAttribute("aria-pressed", "true");
      go(0);
    };
    menu.append(b);
  }
  addEventListener("keydown", (e) => {
    if (!active) return;
    if (e.key === "ArrowRight") act("next");
    else if (e.key === "ArrowLeft") act("prev");
    else if (e.key === "Escape") act("stop");
  });

  function update() {
    if (!active) return;
    const { ribbon, i, j } = active;
    // The route lights up to the current stop.
    const target = ribbon.stopAt[i] ?? 0;
    ribbon.progress.value += (target - ribbon.progress.value) * 0.04;
    // (reading aloud, the journey waits for the end of the caption before it moves on)
    if (active.playing && active.arrivedAt && performance.now() - active.arrivedAt > DWELL && !(voiceOn && synth?.speaking)) {
      if (i < j.stops.length - 1) go(i + 1);
      else { active.playing = false; show(); }
    }
  }
  return { group, update, stop };
}
