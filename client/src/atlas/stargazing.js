// Looking at the stars of Varda (stars-of-varda.js): the view goes down near the land at nightfall, the weather clears,
// and it turns from one of the Elves' constellations to the next among those above the horizon, its stars threaded in
// gold and named, with a card telling of it (read aloud if asked). A drag looks round freely; ◂ ▸ turn to the next.
import * as THREE from "three/webgpu";
import { t, LANG } from "../i18n.js";
import { peekOnPhone } from "./card-peek.js";
import { canSpeak, speak, stopSpeaking, isSpeaking } from "../speech.js";
import { CONSTELLATIONS } from "./stars-of-varda.js";
import { sunsetHour, latitudeAt } from "./sky-cycle.js";

const L = (o) => (o && typeof o === "object" ? o[LANG] ?? o.en : o ?? "");
const DWELL = 15000;          // ms on each constellation, at least
const MIN_ALT = 0.17;         // (about 10 degrees up: lower, the hills and the haze have it)

/**
 * `rig`: { camera, controls, canvas, flyTo, flying(), heightAt(x, z) }; `cycle` the sky's clock; `sky` the weather's
 * handles { get(), set(mode) } to clear it and give it back; `trees`: the Years of the Trees (no sun to wait for).
 */
export function buildStargazing({ varda, cycle, rig, sky, trees }) {
  const S = { on: false, k: 0, aim: true, i: 0, at: 0, fov: rig.camera.fov, dayLength: 0, weather: null, list: [] };
  const voice = () => canSpeak && localStorage.getItem("ardacarta.voice") === "1";

  const bar = document.createElement("div");
  bar.className = "journey-bar battle-bar stars-bar parchment";
  peekOnPhone(bar);
  bar.hidden = true;
  document.body.append(bar);
  const layer = document.createElement("div");
  layer.className = "star-names";
  (document.getElementById("labels") || rig.canvas).after(layer);
  const names = CONSTELLATIONS.map((c) => {
    const el = document.createElement("div");
    el.className = "star-name";
    el.innerHTML = `<b>${L(c.name)}</b>`;
    el.onclick = () => { const k = S.list.indexOf(c); if (k >= 0) { S.i = k; S.aim = true; S.at = performance.now(); show(); } };
    layer.append(el);
    return { c, el, v: new THREE.Vector3() };
  });

  /** The constellations above the land now, from the highest. */
  function visible() {
    const v = new THREE.Vector3();
    return CONSTELLATIONS.filter((c) => (c.id === "earendil" ? varda.earendilUp : varda.dir(c.id, v)?.y ?? -1) > MIN_ALT);
  }

  function set(on) {
    if (on === S.on) return;
    S.on = on;
    if (on) {
      dispatchEvent(new CustomEvent("ardacarta:story", { detail: "stars" }));
      S.dayLength = cycle.clock.dayLength;
      S.playing = cycle.clock.playing;
      cycle.clock.dayLength = 30 * 60;                 // (an hour every 75 s: the sky turns, slowly enough to read it)
      cycle.clock.playing = true;
      S.weather = sky.get();
      sky.set("clear");
      if (!trees) {
        // nightfall, if it is day: an hour and a half after sunset, when Eärendil stands low in the west
        const set = sunsetHour(cycle.clock.day, latitudeAt(rig.controls.target.z));
        const h = cycle.clock.hour, dark = h > set + 1.3 || h < 24 - set - 1.3;
        if (!dark) cycle.clock.hour = (set + 1.5) % 24;
      }
      S.aim = true;
      S.i = 0;
      S.list = [];
      S.at = 0;
      const d = rig.camera.position.distanceTo(rig.controls.target);
      rig.flyTo(rig.controls.target.x, rig.controls.target.z, THREE.MathUtils.clamp(d, 14, 40), 1800, null, 8);
      document.body.classList.add("stars-open");
    } else {
      cycle.clock.dayLength = S.dayLength;
      cycle.clock.playing = S.playing;
      if (S.weather) sky.set(S.weather);
      stopSpeaking();
      bar.hidden = true;
      document.body.classList.remove("stars-open");
    }
  }
  addEventListener("ardacarta:story", (e) => { if (e.detail !== "stars" && S.on) set(false); });
  for (const ev of ["pointerdown", "wheel"]) rig.canvas.addEventListener(ev, () => { if (S.on) S.aim = false; }, { passive: true });

  function show() {
    const c = S.list[S.i];
    if (!c) {
      bar.innerHTML = `<div class="jt"><b>${t("The stars of Varda")}</b></div><p>${t("Clouds or daylight hide the stars here. Wait for the night, or look again in a while.")}</p>
        <div class="jbtn"><button data-a="stop" title="${t("Close")}">×</button></div>`;
    } else {
      const away = CONSTELLATIONS.filter((x) => !S.list.includes(x));
      bar.innerHTML = `
        <div class="jt"><b>${t("The stars of Varda")}</b><span>${S.i + 1} / ${S.list.length}</span></div>
        <h4>${L(c.name)}</h4>
        <p class="gloss">${L(c.gloss)}</p>
        <p>${L(c.text)}</p>
        ${away.length ? `<p class="away">${t("Not in the sky now: {names}. The sky turns with the hours and the seasons.", { names: away.map((x) => L(x.name)).join(", ") })}</p>` : ""}
        <div class="jsrc">${c.sources.join(" · ")}</div>
        <div class="jbtn">
          <button data-a="prev" ${S.list.length < 2 ? "disabled" : ""}>◂</button>
          <button data-a="next" ${S.list.length < 2 ? "disabled" : ""}>▸</button>
          ${canSpeak ? `<button data-a="voice" aria-pressed="${voice()}" title="${voice() ? t("Stop reading aloud") : t("Read aloud")}">${voice() ? "🔊" : "🔈"}</button>` : ""}
          <button data-a="stop" title="${t("Stop looking at the stars")}">×</button>
        </div>`;
      if (voice()) speak(`${L(c.name)}. ${L(c.gloss).replace(" · ", ". ")}. ${L(c.text)}`);
    }
    bar.hidden = false;
    bar.querySelectorAll(".jbtn button").forEach((x) => (x.onclick = () => act(x.dataset.a)));
    for (const n of names) n.el.classList.toggle("now", n.c === c);
  }

  function act(a) {
    const n = S.list.length;
    if (a === "prev" || a === "next") { S.i = (S.i + (a === "next" ? 1 : n - 1)) % n; S.aim = true; S.at = performance.now(); show(); }
    else if (a === "stop") set(false);
    else if (a === "voice") {
      const on = !voice();
      localStorage.setItem("ardacarta.voice", on ? "1" : "0");
      if (!on) stopSpeaking();
      show();
    }
  }

  const v = new THREE.Vector3(), sph = new THREE.Spherical(), off = new THREE.Vector3();
  /** One frame, after the controls' update: the tour, the turn toward the constellation, and the names. */
  function step(dt) {
    const { camera, controls } = rig;
    S.k += ((S.on ? 1 : 0) - S.k) * (1 - Math.exp(-dt / 0.7));
    varda.lineK.value = S.k;
    if (S.k < 0.002 && !S.on) {
      S.k = 0;
      if (camera.fov !== S.fov) { camera.fov = S.fov; camera.updateProjectionMatrix(); rig.onFov?.(); }
      layer.hidden = true;
      return;
    }
    layer.hidden = false;
    const now = performance.now();
    if (S.on) {
      // the tour: what is up now; the next one once this one has been seen (and heard) long enough
      const up = visible();
      const cur = S.list[S.i];
      const same = up.length === S.list.length && up.every((c) => S.list.includes(c));
      if (!same) { S.list = up; S.i = Math.max(0, up.indexOf(cur)); if (!S.at || !up.includes(cur)) { S.at = now; show(); } }
      else if (!S.at) { S.at = now; show(); }
      if (S.aim && S.list.length > 1 && now - S.at > DWELL && !(voice() && isSpeaking())) act("next");
    }
    const c = S.list[S.i];
    const body = c ? (c.id === "earendil" ? varda.dir("earendil", v) : varda.dir(c.id, v)) : null;
    if (S.on && S.aim && body && !rig.flying()) {
      // turn about the place looked at so that the constellation stands before the eye
      off.copy(camera.position).sub(controls.target);
      sph.setFromVector3(off);
      let dth = Math.atan2(-body.x, -body.z) - sph.theta;
      dth = Math.atan2(Math.sin(dth), Math.cos(dth));
      sph.theta += dth * (1 - Math.exp(-dt / 1.4));
      sph.phi += (Math.min(controls.maxPolarAngle, THREE.MathUtils.degToRad(80)) - sph.phi) * (1 - Math.exp(-dt / 1.4));
      camera.position.copy(controls.target).add(off.setFromSpherical(sph));
      camera.lookAt(controls.target);
    }
    const fov = THREE.MathUtils.lerp(S.fov, 64, S.k);
    if (Math.abs(camera.fov - fov) > 0.01) { camera.fov = fov; camera.updateProjectionMatrix(); rig.onFov?.(); }
    if (S.aim && body) {
      // look up to it, the horizon kept low in the frame while it is low
      const half = THREE.MathUtils.degToRad(fov / 2);
      const elev = Math.asin(THREE.MathUtils.clamp(body.y, -1, 1));
      const pitch = Math.asin(THREE.MathUtils.clamp(camera.getWorldDirection(off).y, -1, 1));
      const want = THREE.MathUtils.clamp(elev - half * 0.15, half * 0.5, THREE.MathUtils.degToRad(72));
      S.pitch = S.pitch === undefined ? pitch : S.pitch + (want - S.pitch) * (1 - Math.exp(-dt / 1.2));
      camera.rotateX((Math.max(S.pitch, pitch) - pitch) * S.k);
      camera.updateMatrixWorld();
    } else S.pitch = undefined;
    // the names, over their stars
    const W = innerWidth, H = innerHeight;
    for (const n of names) {
      const d = n.c.id === "earendil" ? varda.dir("earendil", n.v) : varda.dir(n.c.id, n.v);
      let vis = !!d && S.k > 0.5 && d.y > 0.02;
      if (vis) {
        v.copy(d).multiplyScalar(5000).add(camera.position).project(camera);
        vis = v.z < 1 && Math.abs(v.x) < 0.95 && Math.abs(v.y) < 0.95;
        if (vis) n.el.style.transform = `translate(${((v.x + 1) / 2 * W).toFixed(1)}px, ${((1 - v.y) / 2 * H + 12).toFixed(1)}px) translateX(-50%)`;
      }
      n.el.style.visibility = vis ? "" : "hidden";
    }
  }

  return { set, step, get on() { return S.on; } };
}
