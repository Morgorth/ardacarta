// The great battles as a military map (data/battles, via meta.battles; pipeline/battles.py). A battle is told in
// phases: the view comes over the field from above, north up, and each host's movement is drawn across the land as a
// broad inked arrow in its side's colour, growing from where it set out to where it struck; then the marks come up
// on the land (a host and its leader, a clash, a stronghold held or taken, a lord fallen) and the land set on fire
// burns. The caption tells what happened (and is read aloud if asked). Earlier phases' arrows stay, faded, so the
// whole course of the battle can be read at the end, as on a printed campaign map.
import * as THREE from "three/webgpu";
import { color, float, attribute, uniform, smoothstep, abs, fract, mix, time, sin, positionWorld, positionGeometry, vec3 } from "three/tsl";
import { canSpeak, speak, stopSpeaking, isSpeaking } from "../speech.js";
import { t, LANG } from "../i18n.js";
import { peekOnPhone } from "./card-peek.js";
import { askShare, shareButton } from "./share.js";
import { findStory, slugOf } from "./story-slug.js";
import { localDate } from "./sky-cycle.js";

const L = (o) => (o && typeof o === "object" ? o[LANG] ?? o.en : o ?? "");
const MI = 1.609344;           // km in a mile (the data's widths are in miles)
const LIFT = 1.4;              // km over the land: the arrows lie over the relief (drawn on top of it in any case)
/** How high over the land an arrow lies: a narrow one, for a field a few miles over, is seen from close by and keeps near it. */
const liftFor = (w) => LIFT * THREE.MathUtils.clamp(w / 8, 0.12, 1);
const GROW = 2600;             // ms for an arrow to be drawn, from its tail to its head
const STAGGER = 700;           // ms between one arrow and the next in a phase
const DWELL = 14000;           // ms a phase is held, at least, once drawn (playing)
const PITCH = 58;              // degrees: the view on the field, steep enough to read it as a map
/** The arrows widen as the view draws back (their widths are for a field some 700 km off), so a wide phase's
 * arrows read as well as a near one's. */
export const zoomW = uniform(1);

/** Chaikin's corner cutting: a few passes round off the data's corners into a sweeping line, keeping the ends. */
function smoothLine(pts, passes = 3) {
  let p = pts;
  for (let k = 0; k < passes; k++) {
    const q = [p[0]];
    for (let i = 0; i < p.length - 1; i++) {
      const [ax, az] = p[i], [bx, bz] = p[i + 1];
      q.push([ax * 0.75 + bx * 0.25, az * 0.75 + bz * 0.25], [ax * 0.25 + bx * 0.75, az * 0.25 + bz * 0.75]);
    }
    q.push(p[p.length - 1]);
    p = q;
  }
  return p;
}

/** Evenly spaced points along a polyline, and its length. */
function resample(pts, step) {
  const seg = [], acc = [0];
  for (let i = 1; i < pts.length; i++) { const d = Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]); seg.push(d); acc.push(acc[i - 1] + d); }
  const len = acc[acc.length - 1], n = Math.max(2, Math.ceil(len / step)), out = [];
  let j = 0;
  for (let k = 0; k <= n; k++) {
    const s = len * k / n;
    while (j < seg.length - 1 && acc[j + 1] < s) j++;
    const f = seg[j] ? (s - acc[j]) / seg[j] : 0;
    out.push([pts[j][0] + (pts[j + 1][0] - pts[j][0]) * f, pts[j][1] + (pts[j + 1][1] - pts[j][1]) * f, s]);
  }
  return { pts: out, len };
}

/**
 * One host's movement: a broad ribbon over the land, narrow at its tail, widening to a barbed head, its fill in the
 * side's colour with an ink edge, and a light running along it the way it goes. `kind`: "retreat" (dashed, a host
 * falling back or fleeing), "front" (a held line: no head, dashed), or an advance (the default).
 */
export function arrowMesh(atlas, a, side) {
  const w = (a.w ?? 6) * MI, lift = liftFor(w);
  const { pts, len } = resample(smoothLine(a.path), Math.max(Math.min(0.8, w * 0.3), w * 0.25));
  const head = a.kind === "front" ? 0 : Math.min(w * 2.6, len * 0.4), headW = w * 1.2;
  const pos = [], acr = [], alg = [], sd = [], idx = [];
  let level = null, at0 = 0;
  const ring = (x, z, nx, nz, hw, s) => {
    const n = pos.length / 3;
    for (const sgn of [-1, 1]) {
      const px = x + nx * hw * sgn, pz = z + nz * hw * sgn;
      pos.push(px, (level ? level[at0] : atlas.heightAt(px, pz)) + lift, pz);
      acr.push(sgn); alg.push(s); sd.push(nx * hw * sgn, nz * hw * sgn);
    }
    return n;
  };
  // A narrow arrow (a field a few miles over) lies level across its width on the ground's height evened out along it:
  // draped point by point it broke into shards on a mountain's spurs.
  if (w < 5) {
    const h = pts.map(([x, z]) => atlas.heightAt(x, z)), n = Math.max(2, Math.round(pts.length / 14));
    level = h.map((_, i) => { let s = 0, c = 0; for (let j = Math.max(0, i - n); j <= Math.min(h.length - 1, i + n); j++) { s += h[j]; c++; } return Math.max(s / c, h[i] * 0.5 + (s / c) * 0.5); });
  }
  let prev = -1;
  for (let i = 0; i < pts.length; i++) {
    const [x, z, s] = pts[i];
    at0 = i;
    const [bx, bz] = pts[Math.min(i + 1, pts.length - 1)], [fx, fz] = pts[Math.max(i - 1, 0)];
    let tx = bx - fx, tz = bz - fz;
    const l = Math.hypot(tx, tz) || 1; tx /= l; tz /= l;
    const nx = -tz, nz = tx;
    const body = (0.3 + 0.2 * Math.min(1, s / Math.max(len - head, 1e-3))) * w;     // (the tail narrower)
    let cur;
    if (head && s >= len - head) {
      if (prev >= 0 && pts[i - 1][2] < len - head) {                                // (the head's barbs: a step out)
        const at = ring(x, z, nx, nz, body, s); idx.push(prev, prev + 1, at, at, prev + 1, at + 1);
        prev = at;
      }
      cur = ring(x, z, nx, nz, Math.max(0.02, headW * (len - s) / head), s);
    } else cur = ring(x, z, nx, nz, body, s);
    if (prev >= 0) idx.push(prev, prev + 1, cur, cur, prev + 1, cur + 1);
    prev = cur;
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
  geo.setAttribute("bAcross", new THREE.Float32BufferAttribute(acr, 1));
  geo.setAttribute("bAlong", new THREE.Float32BufferAttribute(alg, 1));
  geo.setAttribute("bSide", new THREE.Float32BufferAttribute(sd, 2));
  geo.setIndex(idx);
  const grow = uniform(0), alpha = uniform(1);
  const m = new THREE.MeshBasicNodeMaterial({ transparent: true, depthTest: false, depthWrite: false, side: THREE.DoubleSide });
  const along = attribute("bAlong", "float"), edge = abs(attribute("bAcross", "float"));
  const off = attribute("bSide", "vec2").mul(zoomW.sub(1));
  m.positionNode = positionGeometry.add(vec3(off.x, 0, off.y));
  const ink = smoothstep(0.66, 0.8, edge);
  // (a light running along it, the way the host goes: chevrons of paler colour)
  const run = smoothstep(0.75, 1, fract(along.div(w * 2.2).sub(time.mul(0.55)))).mul(0.32).mul(float(1).sub(ink));
  const fill = color(side.colour), edgeC = color(side.edge || "#1a1410");
  m.colorNode = mix(mix(fill, color(0xfff6e0), run), edgeC, ink);
  const drawn = float(1).sub(smoothstep(grow.mul(len).sub(w * 0.6), grow.mul(len), along));
  const dashed = a.kind === "retreat" || a.kind === "front"
    ? smoothstep(0.1, 0.2, fract(along.div(w * 1.6))).mul(float(1).sub(smoothstep(0.62, 0.72, fract(along.div(w * 1.6))))).max(ink.mul(0.6)).max(smoothstep(len - head - Math.min(1, w * 0.5), len - head, along))
    : float(1);
  m.opacityNode = float(1).sub(smoothstep(0.93, 1, edge)).mul(drawn).mul(dashed).mul(alpha).mul(0.92);
  const mesh = new THREE.Mesh(geo, m);
  mesh.renderOrder = 8;
  mesh.frustumCulled = false;
  return { mesh, grow, alpha, len };
}

/** Land set on fire (the Bragollach's rivers of flame over Ard-galen): a draped sheet that flickers, then lies as ash. */
function fireMesh(atlas, ring) {
  const xs = ring.map((p) => p[0]), zs = ring.map((p) => p[1]);
  // (k: the fire's grain, for a field some 150 km over; a besieged city's trenches are drawn finer)
  const k = THREE.MathUtils.clamp(Math.max(Math.max(...xs) - Math.min(...xs), Math.max(...zs) - Math.min(...zs)) / 150, 0.06, 1);
  const x0 = Math.min(...xs) - 6 * k, x1 = Math.max(...xs) + 6 * k, z0 = Math.min(...zs) - 6 * k, z1 = Math.max(...zs) + 6 * k;
  const step = Math.max(1.5 * k, Math.max(x1 - x0, z1 - z0) / 110);
  const nx = Math.ceil((x1 - x0) / step) + 1, nz = Math.ceil((z1 - z0) / step) + 1;
  // signed distance to the ring (km, positive inside), for a ragged soft edge
  const inside = (x, z) => {
    let inn = false, d = Infinity;
    for (let a = 0, b = ring.length - 1; a < ring.length; b = a++) {
      const [xa, za] = ring[a], [xb, zb] = ring[b];
      if ((za > z) !== (zb > z) && x < (xb - xa) * (z - za) / (zb - za) + xa) inn = !inn;
      const dx = xb - xa, dz = zb - za, L2 = dx * dx + dz * dz || 1e-9;
      const tt = Math.min(1, Math.max(0, ((x - xa) * dx + (z - za) * dz) / L2));
      d = Math.min(d, Math.hypot(xa + dx * tt - x, za + dz * tt - z));
    }
    return inn ? d : -d;
  };
  const pos = [], ins = [], idx = [];
  for (let j = 0; j < nz; j++) for (let i = 0; i < nx; i++) {
    const x = x0 + i * step, z = z0 + j * step;
    pos.push(x, atlas.heightAt(x, z) + 0.35 * k, z);
    const wob = 3 * Math.sin((x * 0.21 + z * 0.13) / k) + 2 * Math.sin((z * 0.37 - x * 0.11) / k);
    ins.push(THREE.MathUtils.smoothstep(inside(x, z) / k + wob, -2, 6));
    if (i && j) { const a = j * nx + i; idx.push(a - nx - 1, a - 1, a - nx, a - nx, a - 1, a); }
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
  geo.setAttribute("bIn", new THREE.Float32BufferAttribute(ins, 1));
  geo.setIndex(idx);
  const burn = uniform(1), alpha = uniform(0);
  const m = new THREE.MeshBasicNodeMaterial({ transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -4 });
  const p = positionWorld.div(k);
  // (cheap flames: smouldering ground cut by a net of glowing cracks that wander and flicker, from crossed sines)
  const wa = sin(p.x.mul(0.083).add(sin(p.z.mul(0.051)).mul(3.1)).add(time.mul(0.35)));
  const wb = sin(p.z.mul(0.097).sub(sin(p.x.mul(0.064).add(1.3)).mul(2.7)).sub(time.mul(0.28)));
  const wc = sin(p.x.mul(0.31).add(p.z.mul(0.27)).add(sin(p.z.mul(0.19)).mul(2)).add(time.mul(1.6)));
  const crack = float(1).sub(smoothstep(0.0, 0.22, abs(wa.mul(wb))));
  const glow = crack.mul(wc.mul(0.25).add(0.75));
  const n = glow.max(wc.mul(0.12).add(0.12));
  const flame = mix(mix(color(0x3a0a04), color(0xe8400c), smoothstep(0.05, 0.55, n)), color(0xffd468), smoothstep(0.6, 0.95, n));
  const ash = mix(color(0x1e1a18), color(0x3a302a), crack.mul(0.5));
  m.colorNode = mix(ash, flame, burn);
  m.opacityNode = attribute("bIn", "float").mul(mix(float(0.72), n.mul(0.3).add(0.62), burn)).mul(alpha);
  const mesh = new THREE.Mesh(geo, m);
  mesh.renderOrder = 6;
  mesh.frustumCulled = false;
  return { mesh, burn, alpha, ring };
}

// The marks' little signs, in the side's colours (inline SVG, so they read the same on every device).
export const ICON = {
  host: '<path d="M5 2.5v15" stroke-width="1.6" fill="none"/><path d="M5.5 3.5h10l-3 3.6 3 3.6h-10z"/>',
  clash: '<path d="M3.5 3.5l13 13M16.5 3.5l-13 13" stroke-width="2.4" fill="none"/><path d="M2.5 11.5l6 6M17.5 11.5l-6 6" stroke-width="1.8" fill="none"/>',
  death: '<path d="M10 1.5l2.2 6.3 6.3 2.2-6.3 2.2L10 18.5l-2.2-6.3L1.5 10l6.3-2.2z"/>',
  fall: '<path d="M3.5 18V7h2V5h2v2h1.5V5h2v2h1.5V5h2v2h2v11z"/><path d="M4 4l12 12M16 4L4 16" stroke="#c0281a" stroke-width="2.2" fill="none"/>',
  hold: '<path d="M10 1.8l7 2.6v5.2c0 4.4-3 7.2-7 8.6-4-1.4-7-4.2-7-8.6V4.4z"/>',
  taken: '<circle cx="10" cy="10" r="6.6" fill="none" stroke-width="2.6"/><path d="M5.3 14.7l9.4-9.4" stroke-width="2.2" fill="none"/>',
  fire: '<path d="M10 1.5c1 3.4 5.4 5.6 5.4 10.2a5.4 5.4 0 01-10.8 0c0-2.4 1.4-3.8 2.4-5 .2 1.6.8 2.6 1.8 3.2C8.6 7 9.4 4.2 10 1.5z"/>',
};

export function buildBattles(atlas, { rig, effects }) {
  const list = atlas.meta.battles || [];
  const group = new THREE.Group();
  const host = document.querySelector(".cartouche-inner");
  if (!list.length || !host) return { group, update() {}, stop() {}, now: () => null, open: () => false, sky: () => null };

  const menu = document.createElement("div");
  menu.className = "journeys battles";
  menu.innerHTML = `<span class="jl">${t("Battles")}</span>`;
  host.append(menu);
  const bar = document.createElement("div");
  bar.className = "journey-bar battle-bar parchment";
  peekOnPhone(bar);
  bar.hidden = true;
  document.body.append(bar);
  const layer = document.createElement("div");
  layer.className = "battle-marks";
  (document.getElementById("labels") || rig.canvas).after(layer);

  let active = null;      // { b, i, arrows: [[{mesh, grow, alpha}]], fires, marks: [[el]], t0, playing, drawnAt }
  let voiceOn = canSpeak && localStorage.getItem("ardacarta.voice") === "1";

  function stop() {
    stopSpeaking();
    if (active) {
      for (const ph of active.arrows) for (const a of ph) { group.remove(a.mesh); a.mesh.geometry.dispose(); a.mesh.material.dispose(); }
      for (const f of active.fires) { group.remove(f.mesh); f.mesh.geometry.dispose(); f.mesh.material.dispose(); }
      for (const m of active.b.hide || []) effects?.hide(m, false);
    }
    layer.replaceChildren();
    active = null;
    bar.hidden = true;
    menu.querySelectorAll("button").forEach((b) => b.setAttribute("aria-pressed", "false"));
  }
  // (one story at a time: a journey started stops the battle, and a battle stops the journey)
  addEventListener("ardacarta:story", (e) => { if (e.detail !== "battle") stop(); });

  function start(b, from = 0) {
    stop();
    dispatchEvent(new CustomEvent("ardacarta:story", { detail: "battle" }));
    const arrows = b.phases.map((ph) => ph.arrows.map((a) => {
      const r = arrowMesh(atlas, a, b.sides[a.side] || { colour: "#888" });
      r.mesh.visible = false;
      group.add(r.mesh);
      return r;
    }));
    const fires = b.phases.flatMap((ph, i) => (ph.fires || []).map((f) => {
      const r = fireMesh(atlas, f.ring);
      r.phase = i;
      r.mesh.visible = false;
      group.add(r.mesh);
      return r;
    }));
    const marks = b.phases.map((ph) => ph.marks.map((m) => {
      const s = b.sides[m.side] || { colour: "#888", edge: "#222" };
      const el = document.createElement("div");
      el.className = `bmark ${m.kind}`;
      el.innerHTML = `<svg viewBox="0 0 20 20" width="20" height="20" fill="${s.colour}" stroke="${s.edge}" stroke-width="1.2">${ICON[m.kind] || ICON.host}</svg><span>${L(m.label)}</span>`;
      el.style.setProperty("--bc", s.colour);
      layer.append(el);
      return { el, at: m.at, y: atlas.heightAt(m.at[0], m.at[1]) + liftFor(Math.min(...ph.arrows.map((a) => a.w ?? 6), 6) * MI) };
    }));
    active = { b, i: 0, arrows, fires, marks, playing: true };
    for (const m of b.hide || []) effects?.hide(m, true);              // (Smaug is dead by the Battle of Five Armies)
    menu.querySelectorAll("button").forEach((x) => x.setAttribute("aria-pressed", String(x.dataset.id === b.id)));
    go(from);
  }

  /** The field a phase is fought over: what it draws, framed from above (north up). */
  function frame(ph) {
    if (ph.view) return { x: ph.view.at[0], z: ph.view.at[1], span: ph.view.span };
    const P = [...ph.arrows.flatMap((a) => a.path), ...ph.marks.map((m) => m.at), ...(ph.fires || []).flatMap((f) => f.ring)];
    const xs = P.map((p) => p[0]), zs = P.map((p) => p[1]);
    const x0 = Math.min(...xs), x1 = Math.max(...xs), z0 = Math.min(...zs), z1 = Math.max(...zs);
    // (the card covers the screen's lower left: the field is framed in what is left, a little to the right of the
    // middle; the land beyond the field, toward the top of the view, is foreshortened, so its middle sits north)
    // (on a phone the card lies along the foot of the screen: the field is framed in the middle, above it)
    const foot = innerWidth < innerHeight && (bar.offsetWidth || 360) > innerWidth * 0.6;
    const card = foot ? 0 : Math.min(0.3, (bar.offsetWidth || 360) / innerWidth + 0.02);
    const aspect = innerWidth * (1 - card) / innerHeight;
    // (a field a few miles over has a margin of its own measure, not eighty kilometres)
    const wide = Math.max(z1 - z0, (x1 - x0) / aspect), span = wide * 1.22 + Math.min(80, wide * 0.45);
    // (seen from the north, up the Deeping-coomb to Helm's Deep, the screen's left is the east)
    const s = active?.b.heading === 180 ? -1 : 1;
    return { x: (x0 + x1) / 2 - s * span * (innerWidth / innerHeight) * card * 0.5, z: (z0 + z1) / 2 - s * ((z1 - z0) * 0.04 - (foot ? span * 0.12 : 0)), span };
  }

  function go(i) {
    if (!active) return;
    const { b } = active;
    active.i = i = THREE.MathUtils.clamp(i, 0, b.phases.length - 1);
    const ph = b.phases[i];
    // the arrows: earlier phases' stay, faded; this phase's are drawn in turn once the view is over the field
    // (told close in, the wide phases before it would lie over the field like roads: only arrows of its own measure stay)
    const own = Math.max(...ph.arrows.map((a) => a.w ?? 6), 0.5);
    active.arrows.forEach((as, k) => as.forEach((a, n) => {
      a.mesh.visible = k === i || (k < i && (own >= 3 || (b.phases[k].arrows[n].w ?? 6) <= own * 1.3));
      a.alpha.value = k < i ? 0.3 : 1;
      a.grow.value = k < i ? 1 : 0;
    }));
    for (const f of active.fires) { f.mesh.visible = f.phase <= i; f.burn.value = f.phase === i ? 1 : 0; f.alpha.value = f.phase < i ? 1 : 0; }
    active.marks.forEach((ms, k) => ms.forEach((m) => { m.el.classList.toggle("on", false); m.el.hidden = k !== i; }));
    active.t0 = null;
    active.drawnAt = null;
    const f = frame(ph);
    const dist = f.span / 2 / Math.tan(THREE.MathUtils.degToRad(rig.camera.fov / 2)) * 1.05;
    rig.flyTo(f.x, f.z, THREE.MathUtils.clamp(dist, 22, rig.controls.maxDistance * 0.95), 2400, () => { if (active?.i === i) active.t0 = performance.now(); }, PITCH, 0, THREE.MathUtils.degToRad(b.heading || 0));
    show();
    say();
  }

  function say() {
    if (!active || !voiceOn) return;
    const ph = active.b.phases[active.i];
    speak(`${L(ph.title)}. ${L(ph.caption)}`);
  }

  function show() {
    const { b, i } = active;
    const ph = b.phases[i];
    const used = [...new Set([...ph.arrows.map((a) => a.side), ...ph.marks.map((m) => m.side)])].filter((s) => b.sides[s]);
    bar.innerHTML = `
      <div class="jt"><b>${L(b.title)}</b><span>${i + 1} / ${b.phases.length}${ph.date ? " · " + localDate(ph.date) : ""}</span></div>
      <h4>${L(ph.title)}</h4>
      <p>${L(ph.caption)}</p>
      <div class="blegend">${used.map((s) => `<span><i style="background:${b.sides[s].colour};border-color:${b.sides[s].edge}"></i>${L(b.sides[s].name)}</span>`).join("")}</div>
      <div class="jsrc">${(ph.sources || b.sources || []).join(" · ")}</div>
      <div class="jbtn">
        <button data-a="prev" ${i === 0 ? "disabled" : ""}>◂</button>
        <button data-a="play">${active.playing ? "❚❚" : "▶"}</button>
        <button data-a="next" ${i === b.phases.length - 1 ? "disabled" : ""}>▸</button>
        ${canSpeak ? `<button data-a="voice" aria-pressed="${voiceOn}" title="${voiceOn ? t("Stop reading aloud") : t("Read aloud")}">${voiceOn ? "🔊" : "🔈"}</button>` : ""}
        ${shareButton()}
        <button data-a="stop" title="${t("End the battle")}">×</button>
      </div>`;
    bar.hidden = false;
    bar.querySelectorAll("button").forEach((x) => (x.onclick = () => act(x.dataset.a)));
  }

  function act(a) {
    if (!active) return;
    if (a === "prev") go(active.i - 1);
    else if (a === "next") go(active.i + 1);
    else if (a === "play") { active.playing = !active.playing; if (active.drawnAt) active.drawnAt = performance.now(); show(); }
    else if (a === "stop") stop();
    else if (a === "share") askShare();
    else if (a === "voice") {
      voiceOn = !voiceOn;
      localStorage.setItem("ardacarta.voice", voiceOn ? "1" : "0");
      if (voiceOn) say(); else stopSpeaking();
      show();
    }
  }

  for (const b of list) {
    const x = document.createElement("button");
    x.className = "seal journey battle";
    x.dataset.id = b.id;
    x.style.setProperty("--jc", b.colour || "#8c2f1c");
    x.innerHTML = `<b>${L(b.title)}</b><small>${L(b.when)}</small>`;
    x.title = L(b.subtitle);
    x.onclick = () => (active?.b === b ? stop() : start(b));
    menu.append(x);
  }
  if (new URLSearchParams(location.search).has("dev")) {
    window.__battle = (id, i = 0) => {
      const b = list.find((q) => q.id === id || q.id === `battle/${id}`) || list[0];
      if (active?.b !== b) start(b);
      if (i) go(i);
      return active && { id: active.b.id, i: active.i, phases: active.b.phases.length };
    };
  }

  const v = new THREE.Vector3();
  function update() {
    if (!active) return;
    const now = performance.now(), { i } = active;
    // drawing: each arrow in turn, then the marks
    if (active.t0 !== null) {
      const el = now - active.t0;
      active.arrows[i].forEach((a, k) => { a.grow.value = THREE.MathUtils.clamp((el - k * STAGGER) / GROW, 0, 1); });
      for (const f of active.fires) if (f.phase === i) f.alpha.value = THREE.MathUtils.clamp(el / 1500, 0, 1);
      const done = el > (active.arrows[i].length ? (active.arrows[i].length - 1) * STAGGER + GROW * 0.8 : 600);
      if (done && !active.drawnAt) {
        active.drawnAt = now;
        active.marks[i].forEach((m, k) => setTimeout(() => m.el.classList.add("on"), k * 180));
      }
      // (playing: on to the next phase once it has been looked at, and read)
      if (active.playing && active.drawnAt && now - active.drawnAt > DWELL && !(voiceOn && isSpeaking())) {
        if (i < active.b.phases.length - 1) go(i + 1);
        else { active.playing = false; show(); }
      }
    }
    const cam = rig.camera, W = innerWidth, H = innerHeight;
    zoomW.value = THREE.MathUtils.clamp(cam.position.distanceTo(rig.controls.target) / 700, 0.7, 3);
    // the marks over the land, each nudged down clear of those already placed (a label is wider than its sign)
    const placed = [];
    for (const m of active.marks[i]) {
      v.set(m.at[0], m.y, m.at[1]).project(cam);
      const vis = v.z < 1 && Math.abs(v.x) < 1.1 && Math.abs(v.y) < 1.1;
      m.el.style.visibility = vis ? "" : "hidden";
      if (!vis) continue;
      const x = (v.x + 1) / 2 * W;
      let y = (1 - v.y) / 2 * H;
      m.w ??= m.el.offsetWidth || 120;
      // (a label that would run off the screen's right edge is written on the sign's left)
      const left = x + m.w > W - 8 && x > m.w * 0.8;
      if (left !== !!m.left) { m.left = left; m.el.classList.toggle("left", left); }
      const from = left ? x - m.w + 20 : x;
      for (let k = 0; k < 6 && placed.some((q) => from < q.x + q.w && q.x < from + m.w && Math.abs(q.y - y) < 22); k++) y += 23;
      placed.push({ x: from, y, w: m.w });
      m.el.style.transform = `translate(${x.toFixed(1)}px, ${y.toFixed(1)}px)`;
    }
  }

  return { group, update, stop,
    /** The hour and the weather the phase told gives ({ key, date, day, hour, weather }), or null (main.js). */
    sky: () => (active ? { key: `${active.b.id}:${active.i}`, date: active.b.phases[active.i].date, ...active.b.phases[active.i].sky } : null),
    /** What a link to the present moment says, and its names (share.js). */
    now: () => {
      if (!active) return null;
      const { b, i } = active, ph = b.phases[i];
      return { params: { battle: slugOf(b), stop: i + 1 }, title: L(b.title), sub: `${L(ph.title)}${ph.date ? ` · ${localDate(ph.date)}` : ""}` };
    },
    /** Start a battle from a link's words; false if this map has no such battle. */
    open: (slug, stop) => {
      const f = findStory(list, slug, stop, (b) => b.phases.length);
      if (f) start(f.story, f.i);
      return !!f;
    } };
}
