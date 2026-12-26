// Looking at the stars of Varda (stars-of-varda.js): the view goes down near the land at nightfall, the weather clears,
// and the sky is yours to look round: a drag turns the view and lifts it up the sky or down to the land, a pinch (or
// the wheel) takes in more of the sky or less. Nothing is drawn over the stars. The card names the Elves' constellations
// above the horizon now and where to look; a tap on one turns the view to it and tells of it (read aloud if asked).
import * as THREE from "three/webgpu";
import { t, LANG } from "../i18n.js";
import { peekOnPhone } from "./card-peek.js";
import { askShare, shareButton } from "./share.js";
import { canSpeak, speak, stopSpeaking } from "../speech.js";
import { CONSTELLATIONS } from "./stars-of-varda.js";
import { sunsetHour, latitudeAt, nightUniforms } from "./sky-cycle.js";

const L = (o) => (o && typeof o === "object" ? o[LANG] ?? o.en : o ?? "");
const MIN_ALT = 0.17;         // (about 10 degrees up: lower, the hills and the haze have it)
const FOV = 64, FOV_MIN = 28, FOV_MAX = 90;
const PITCH_MIN = THREE.MathUtils.degToRad(-25), PITCH_MAX = THREE.MathUtils.degToRad(88);
const PITCH_START = THREE.MathUtils.degToRad(22);   // (the horizon low in the frame, the sky above it)
const POINTS = ["in the north", "in the north-east", "in the east", "in the south-east", "in the south", "in the south-west", "in the west", "in the north-west"];

/**
 * `rig`: { camera, controls, canvas, flyTo, flying(), onFov() }; `cycle` the sky's clock; `sky` the weather's handles
 * { get(), set(mode) } to clear it and give it back; `trees`: the Years of the Trees (no sun to wait for).
 */
export function buildStargazing({ varda, cycle, rig, sky, trees }) {
  const { camera, controls, canvas } = rig;
  const S = {
    on: false, k: 0, fov0: camera.fov, fov: FOV, dayLength: 0, playing: false, weather: null,
    look: false, eye: new THREE.Vector3(), target: new THREE.Vector3(), yaw: 0, pitch: 0, goal: null,
    pick: null, upKey: "",
  };
  const voice = () => canSpeak && localStorage.getItem("ardacarta.voice") === "1";

  const bar = document.createElement("div");
  bar.className = "journey-bar battle-bar stars-bar parchment";
  peekOnPhone(bar);
  bar.hidden = true;
  document.body.append(bar);

  /** The constellations above the land now, from the highest, each with where to look. */
  function upNow() {
    const v = new THREE.Vector3();
    const out = [];
    for (const c of CONSTELLATIONS) {
      const d = varda.dir(c.id, v);
      if (!d || d.y <= MIN_ALT) continue;
      const az = Math.atan2(d.x, -d.z);                                 // (from the north, clockwise: x east, z south)
      const where = d.y > 0.94 ? "high overhead" : POINTS[((Math.round(az / (Math.PI / 4)) % 8) + 8) % 8];
      out.push({ c, y: d.y, where, yaw: Math.atan2(d.x, d.z), pitch: Math.asin(THREE.MathUtils.clamp(d.y, -1, 1)) });
    }
    return out.sort((a, b) => b.y - a.y);
  }

  function set(on) {
    if (on === S.on) return;
    S.on = on;
    if (on) {
      dispatchEvent(new CustomEvent("ardacarta:story", { detail: "stars" }));
      S.dayLength = cycle.clock.dayLength;
      S.playing = cycle.clock.playing;
      cycle.clock.dayLength = 30 * 60;                 // (an hour every 75 s: the sky turns, slowly enough to watch)
      cycle.clock.playing = true;
      S.weather = sky.get();
      sky.set("clear");
      if (!trees) {
        // the deep of the night, if it is not yet: three hours after sunset (midnight, where summer nights are short),
        // the twilight gone and every star out
        const set = sunsetHour(cycle.clock.day, latitudeAt(controls.target.z));
        const h = cycle.clock.hour, dark = h >= set + 2.8 || h <= 24 - set - 2.8;
        if (!dark) cycle.clock.hour = set + 3 >= 23.9 ? 0 : set + 3;
      }
      S.look = false;
      S.pick = null;
      S.goal = null;
      S.fov = FOV;
      S.upKey = "";
      const d = camera.position.distanceTo(controls.target);
      rig.flyTo(controls.target.x, controls.target.z, THREE.MathUtils.clamp(d, 14, 40), 1800, null, 8);
      document.body.classList.add("stars-open");
      show();
    } else {
      cycle.clock.dayLength = S.dayLength;
      cycle.clock.playing = S.playing;
      if (S.weather) sky.set(S.weather);
      stopSpeaking();
      bar.hidden = true;
      document.body.classList.remove("stars-open");
      if (S.look) {
        // back to the map, from where the eye stood, looking down at the place it stood over
        S.look = false;
        camera.position.copy(S.eye);
        controls.target.copy(S.target);
        camera.lookAt(S.target);
        controls.enabled = true;
        document.body.classList.remove("stars-look");
      }
      S.drag = null;
      S.pinch = null;
      touches.clear();
    }
  }
  addEventListener("ardacarta:story", (e) => { if (e.detail !== "stars" && S.on) set(false); });

  function show() {
    const up = upNow();
    const items = up.map((u) => `<button data-c="${u.c.id}" aria-pressed="${S.pick === u.c.id}">${L(u.c.name)} <i>${t(u.where)}</i></button>`).join("");
    const c = S.pick && CONSTELLATIONS.find((x) => x.id === S.pick);
    bar.innerHTML = `
      <div class="jt"><b>${t("The stars of Varda")}</b></div>
      <p>${t("Drag to look round the sky; pinch, or scroll, to take in more of it or less.")}</p>
      ${up.length ? `<div class="stars-up">${items}</div>` : `<p class="gloss">${t("None of the Elves' constellations is above the horizon now. The sky turns with the hours and the seasons.")}</p>`}
      ${c ? `<div class="told"><h4>${L(c.name)}</h4><p class="gloss">${L(c.gloss)}</p><p class="gloss">${L(c.text)}</p><div class="jsrc">${c.sources.join(" · ")}</div></div>` : ""}
      <div class="jbtn">
        ${canSpeak ? `<button data-a="voice" aria-pressed="${voice()}" title="${voice() ? t("Stop reading aloud") : t("Read aloud")}">${voice() ? "🔊" : "🔈"}</button>` : ""}
        ${shareButton()}
        <button data-a="stop" title="${t("Stop looking at the stars")}">×</button>
      </div>`;
    bar.hidden = false;
    bar.querySelectorAll(".jbtn button").forEach((x) => (x.onclick = () => act(x.dataset.a)));
    bar.querySelectorAll(".stars-up button").forEach((x) => (x.onclick = () => pick(x.dataset.c)));
  }

  /** Turn the view to a constellation, and tell of it. */
  function pick(id) {
    const u = upNow().find((x) => x.c.id === id);
    S.pick = id;
    if (u && S.look) S.goal = { yaw: u.yaw, pitch: Math.min(u.pitch, PITCH_MAX - 0.05) };
    show();
    const c = CONSTELLATIONS.find((x) => x.id === id);
    if (c && voice()) speak(`${L(c.name)}. ${L(c.gloss).replace(" · ", ". ")}. ${L(c.text)}`);
  }

  function act(a) {
    if (a === "stop") set(false);
    else if (a === "share") askShare();
    else if (a === "voice") {
      const on = !voice();
      localStorage.setItem("ardacarta.voice", on ? "1" : "0");
      if (!on) stopSpeaking();
      show();
    }
  }

  // ---- looking round: one finger or the mouse turns the view, two fingers or the wheel take in more sky or less
  const touches = new Map();
  canvas.addEventListener("pointerdown", (e) => {
    if (!S.look) return;
    touches.set(e.pointerId, { x: e.clientX, y: e.clientY });
    S.goal = null;
    if (touches.size === 1) S.drag = { id: e.pointerId, x: e.clientX, y: e.clientY };
    else if (touches.size === 2) {
      const [p, q] = [...touches.values()];
      S.drag = null;
      S.pinch = { d: Math.hypot(q.x - p.x, q.y - p.y), fov: S.fov };
    }
  });
  addEventListener("pointermove", (e) => {
    const p0 = touches.get(e.pointerId);
    if (!S.look || !p0) return;
    p0.x = e.clientX; p0.y = e.clientY;
    if (S.pinch && touches.size === 2) {
      const [p, q] = [...touches.values()];
      const d = Math.max(1, Math.hypot(q.x - p.x, q.y - p.y));
      S.fov = THREE.MathUtils.clamp(S.pinch.fov * S.pinch.d / d, FOV_MIN, FOV_MAX);
    } else if (S.drag && S.drag.id === e.pointerId) {
      // (the sky follows the finger: as many degrees as the finger moves across the view)
      const k = THREE.MathUtils.degToRad(camera.fov) / Math.max(1, canvas.clientHeight);
      S.yaw += (e.clientX - S.drag.x) * k;
      S.pitch = THREE.MathUtils.clamp(S.pitch + (e.clientY - S.drag.y) * k, PITCH_MIN, PITCH_MAX);
      S.drag.x = e.clientX; S.drag.y = e.clientY;
    }
  });
  const lift = (e) => {
    touches.delete(e.pointerId);
    if (S.drag?.id === e.pointerId) S.drag = null;
    if (touches.size < 2) S.pinch = null;
  };
  addEventListener("pointerup", lift);
  addEventListener("pointercancel", lift);
  canvas.addEventListener("wheel", (e) => {
    if (!S.look) return;
    S.fov = THREE.MathUtils.clamp(S.fov * Math.exp(e.deltaY * 0.0012), FOV_MIN, FOV_MAX);
  }, { passive: true });

  const f = new THREE.Vector3(), at = new THREE.Vector3();
  /** One frame, after the controls' update: the eye, where it looks, and the card's list as the sky turns. */
  function step(dt) {
    S.k += ((S.on ? 1 : 0) - S.k) * (1 - Math.exp(-dt / 0.7));
    nightUniforms.gaze.value = S.k;
    if (S.k < 0.002 && !S.on) {
      S.k = 0;
      if (camera.fov !== S.fov0) { camera.fov = S.fov0; camera.updateProjectionMatrix(); rig.onFov?.(); }
      return;
    }
    if (S.on) {
      if (!S.look && !rig.flying()) {
        // down near the land: the eye stays where the flight left it, and from here on looks where it is turned
        S.look = true;
        S.eye.copy(camera.position);
        S.target.copy(controls.target);
        camera.getWorldDirection(f);
        S.yaw = Math.atan2(f.x, f.z);
        S.pitch = Math.asin(THREE.MathUtils.clamp(f.y, -1, 1));
        S.goal = { yaw: S.yaw, pitch: PITCH_START };
        controls.enabled = false;
        document.body.classList.add("stars-look");
      } else if (S.look && rig.flying()) {
        // (a flight elsewhere, from a place's card or a double tap: the map takes the view back)
        S.look = false;
        controls.enabled = true;
        document.body.classList.remove("stars-look");
        set(false);
        return;
      }
      // the card's list, again whenever the sky has turned one in or out (or round to another point)
      const key = upNow().map((u) => u.c.id + u.where).join();
      if (key !== S.upKey) { S.upKey = key; show(); }
    }
    if (S.look) {
      if (S.goal) {
        const a = 1 - Math.exp(-dt / 0.6);
        let dy = S.goal.yaw - S.yaw;
        dy = Math.atan2(Math.sin(dy), Math.cos(dy));
        S.yaw += dy * a;
        S.pitch += (S.goal.pitch - S.pitch) * a;
        if (Math.abs(dy) < 1e-3 && Math.abs(S.goal.pitch - S.pitch) < 1e-3) S.goal = null;
      }
      const cp = Math.cos(S.pitch);
      f.set(Math.sin(S.yaw) * cp, Math.sin(S.pitch), Math.cos(S.yaw) * cp);
      camera.position.copy(S.eye);
      controls.target.copy(S.target);                  // (the land around stays drawn for where the eye stands)
      camera.lookAt(at.copy(S.eye).add(f));
      camera.updateMatrixWorld();
    }
    const fov = THREE.MathUtils.lerp(S.fov0, S.fov, S.k);
    if (Math.abs(camera.fov - fov) > 0.01) { camera.fov = fov; camera.updateProjectionMatrix(); rig.onFov?.(); }
  }

  return { set, step, get on() { return S.on; } };
}
