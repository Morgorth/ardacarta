// Two more ways to move the view, beside the mouse and the fingers:
//  - the keyboard, as in games: ZQSD / WASD (by key position, so either layout) and the arrows walk over the map;
//    A / E (Q / E on a QWERTY keyboard) turn, R / F tilt toward the horizon or down, + / - zoom, Shift goes faster.
//  - the phone itself: held flat it looks straight down on the map, raised upright it looks across the land
//    to the horizon, and turning round turns the view.
//  - a game controller (a gamepad), as in console games: the left stick walks over the map, the right stick looks
//    round (turn and tilt), the triggers zoom; the cross pad works the weather panel (left / right: the weather,
//    up / down: the season), the shoulder buttons wind the hour back or on; A stops or starts the day,
//    X watches the sun, Y puts north at the top, B closes the panel. (The browser sees a controller only once a
//    button has been pressed on it.)
import * as THREE from "three/webgpu";
import { t } from "../i18n.js";

const Y = new THREE.Vector3(0, 1, 0);
const KEYS = {
  ArrowUp: "fwd", KeyW: "fwd", ArrowDown: "back", KeyS: "back",
  ArrowLeft: "left", KeyA: "left", ArrowRight: "right", KeyD: "right",
  KeyQ: "turnL", KeyE: "turnR", KeyR: "up", KeyF: "down",
  PageUp: "in", NumpadAdd: "in", Equal: "in", PageDown: "out", NumpadSubtract: "out", Minus: "out",
};
const keyAction = (e) => KEYS[e.code] || (e.key === "+" ? "in" : e.key === "-" ? "out" : null);

// The controller's buttons in the browser's "standard" layout (Xbox names; on a PlayStation pad A is the cross,
// B the circle, X the square, Y the triangle).
const PAD_BUTTONS = { 0: "a", 1: "b", 2: "x", 3: "y", 4: "lb", 5: "rb", 8: "back", 9: "start", 12: "up", 13: "down", 14: "left", 15: "right" };
const PAD_REPEAT = { up: 1, down: 1, left: 1, right: 1 };    // (the cross pad steps again while held)
/** A stick's two axes, with the dead middle cut away and the rest rescaled (so a light push starts gently). */
function stick(x, y, dead = 0.16) {
  const m = Math.hypot(x, y);
  if (m < dead) return [0, 0];
  const k = Math.min(1, (m - dead) / (1 - dead)) ** 1.6 / m;
  return [x * k, y * k];
}
const pressed = (b) => (b ? (typeof b === "object" ? b.pressed || b.value > 0.5 : b === 1) : false);
const amount = (b) => (b ? (typeof b === "object" ? b.value : b) : 0);

/** The level direction a view faces: where it looks, or (looking straight down) where the top of the screen points. */
function facing(look, up, out) {
  out.copy(look).add(up).setY(0);
  return out.lengthSq() > 1e-8 ? out.normalize() : out.set(0, 0, -1);
}

/**
 * @param {object} o
 * @param {THREE.Camera} o.camera
 * @param {object} o.controls     the map controls (target, min/max distance and polar angle)
 * @param {() => boolean} o.busy  true while a flight moves the view (nothing is steered then)
 * @param {(by?: string) => void} o.onUser   the person moved the view (a wheel zoom in progress gives way; a company's
 *   camera waits); by is "pad" for the controller
 * @param {object} [o.pad]  what the controller's buttons do beyond moving the view:
 *   press(name) for a button just pressed ("a", "b", "x", "y", "up", "down", "left", "right", "start", "back"),
 *   hour(dh) while a shoulder button is held (hours to wind on, negative to wind back), connected(name)
 */
export function buildSteer({ camera, controls, busy, onUser, pad = {} }) {
  const held = new Set();
  const typing = (e) => e.target instanceof HTMLElement && (e.target.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName));
  addEventListener("keydown", (e) => {
    if (e.ctrlKey || e.metaKey || e.altKey || typing(e)) return;
    const a = keyAction(e);
    if (!a) return;
    held.add(a);
    if (e.shiftKey) held.add("fast");
    e.preventDefault();
  });
  addEventListener("keyup", (e) => {
    const a = keyAction(e);
    if (a) held.delete(a);
    if (e.key === "Shift") held.delete("fast");
  });
  addEventListener("blur", () => held.clear());

  // Keyboard motion eases in and out (a quick ramp, not a jolt).
  const vel = { move: new THREE.Vector2(), turn: 0, tilt: 0, zoom: 0 };
  const off = new THREE.Vector3(), look = new THREE.Vector3(), up = new THREE.Vector3(), fwd = new THREE.Vector3(), right = new THREE.Vector3();
  const sph = new THREE.Spherical();

  // ---- the phone
  const canMotion = typeof window.DeviceOrientationEvent !== "undefined" && matchMedia("(pointer: coarse)").matches;
  let motionOn = false, reading = null, phoneHeading = null, phonePolar = null;
  const euler = new THREE.Euler(), q = new THREE.Quaternion(), q0 = new THREE.Quaternion();
  const qScreen = new THREE.Quaternion(-Math.sqrt(0.5), 0, 0, Math.sqrt(0.5));   // (the camera looks out of the back of the phone)
  const Z = new THREE.Vector3(0, 0, 1), pLook = new THREE.Vector3(), pUp = new THREE.Vector3(), pFace = new THREE.Vector3();
  const onOrient = (e) => { if (e.beta !== null) reading = e; };

  const btn = document.createElement("button");
  btn.className = "motion-toggle";
  btn.setAttribute("aria-pressed", "false");
  btn.title = t("Move the phone to look around");
  btn.setAttribute("aria-label", btn.title);
  btn.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="7" y="2.5" width="10" height="19" rx="2" fill="none" stroke="currentColor" stroke-width="1.6"/>' +
    '<path d="M3.5 8.5c-1.4 2-1.4 5 0 7M20.5 8.5c1.4 2 1.4 5 0 7" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/>' +
    '<circle cx="12" cy="18.2" r="1" fill="currentColor"/></svg>';
  const hint = document.createElement("div");
  hint.className = "motion-hint";
  hint.hidden = true;
  let hintTimer = 0;
  const say = (text, ms = 3200) => {
    hint.textContent = text;
    hint.hidden = false;
    clearTimeout(hintTimer);
    hintTimer = setTimeout(() => { hint.hidden = true; }, ms);
  };
  function setMotion(on) {
    motionOn = on;
    btn.setAttribute("aria-pressed", String(on));
    reading = null; phoneHeading = null; phonePolar = null;
    if (on) addEventListener("deviceorientation", onOrient);
    else removeEventListener("deviceorientation", onOrient);
  }
  btn.onclick = async () => {
    if (motionOn) { setMotion(false); return; }
    // (iPhones ask the person first, and only from a tap)
    const ask = window.DeviceOrientationEvent?.requestPermission;
    if (ask) {
      try {
        if (await ask.call(window.DeviceOrientationEvent) !== "granted") { say(t("The phone's motion was not allowed.")); return; }
      } catch { say(t("The phone's motion is not available here.")); return; }
    }
    setMotion(true);
    say(t("Hold the phone flat to look down, raise it to look across the land, turn to look round."), 4200);
    setTimeout(() => { if (motionOn && !reading) { setMotion(false); say(t("This device does not tell its motion.")); } }, 1500);
  };
  if (canMotion) document.body.append(btn);
  document.body.append(hint);

  // ---- the controller
  const padWas = {}, padNext = {};                       // (each button's last state; when a held cross pad steps again)
  const padMove = new THREE.Vector2(), padLook = new THREE.Vector2();
  let padZoom = 0, padIndex = -1, padClock = 0;
  addEventListener("gamepadconnected", (e) => {
    say(t("Controller ready: left stick to travel, right stick to look round, triggers to zoom, the cross pad for the weather and the season."), 6000);
    pad.connected?.(e.gamepad.id);
  });
  addEventListener("gamepaddisconnected", (e) => { if (e.gamepad.index === padIndex) padIndex = -1; });
  /** Reads the controller (the one last used, or the first there is) into padMove, padLook, padZoom; fires its buttons. */
  function readPad(dt) {
    padMove.set(0, 0); padLook.set(0, 0); padZoom = 0;
    const pads = navigator.getGamepads ? navigator.getGamepads() : [];
    if (!pads || !pads.length) return false;
    let g = pads[padIndex];
    if (!g || !g.connected) { g = [...pads].find((p) => p && p.connected); padIndex = g ? g.index : -1; }
    if (!g) return false;
    const ax = g.axes;
    const [mx, my] = stick(ax[0] || 0, ax[1] || 0), [lx, ly] = stick(ax[2] || 0, ax[3] || 0);
    padMove.set(mx, -my);                                 // (pushed up: forward)
    padLook.set(-lx, -ly);                                // (right: turn right; pushed up: look up, toward the horizon)
    const lt = amount(g.buttons[6]), rt = amount(g.buttons[7]);
    padZoom = (rt > 0.05 ? rt : 0) - (lt > 0.05 ? lt : 0);
    padClock += dt;
    const live = !busy();
    for (const [i, name] of Object.entries(PAD_BUTTONS)) {
      const on = pressed(g.buttons[i]);
      if (on && !padWas[name]) { if (live || name === "b") pad.press?.(name); padNext[name] = padClock + 0.45; }
      else if (on && PAD_REPEAT[name] && padClock >= padNext[name]) { if (live) pad.press?.(name); padNext[name] = padClock + 0.3; }
      padWas[name] = on;
    }
    const hourDir = (padWas.rb ? 1 : 0) - (padWas.lb ? 1 : 0);
    if (hourDir && live) pad.hour?.(hourDir * 3 * dt);   // (three hours a second)
    return true;
  }

  /** The phone's view: how far from straight down it looks, and which way it faces. */
  function phoneView() {
    const r = THREE.MathUtils.degToRad;
    const orient = r(screen.orientation?.angle ?? window.orientation ?? 0);
    euler.set(r(reading.beta), r(reading.alpha || 0), -r(reading.gamma || 0), "YXZ");
    q.setFromEuler(euler).multiply(qScreen).multiply(q0.setFromAxisAngle(Z, -orient));
    pLook.set(0, 0, -1).applyQuaternion(q);
    pUp.set(0, 1, 0).applyQuaternion(q);
    facing(pLook, pUp, pFace);
    return { polar: Math.acos(THREE.MathUtils.clamp(-pLook.y, -1, 1)), heading: Math.atan2(pFace.x, pFace.z) };
  }

  /** One frame: before the controls' own update, after their polar limit is set for this distance. */
  function update(dt) {
    const padOn = readPad(dt);
    if (busy()) { vel.move.set(0, 0); vel.turn = vel.tilt = vel.zoom = 0; phoneHeading = null; return; }
    const k = 1 - Math.exp(-dt * 10);
    const h = (a) => (held.has(a) ? 1 : 0);
    const fast = held.has("fast") ? 2.5 : 1;
    // (the controller's sticks add to the keys: a full push is as fast as Shift with a key)
    const P = 1.6;
    vel.move.x += ((h("right") - h("left")) * fast + padMove.x * P - vel.move.x) * k;
    vel.move.y += ((h("fwd") - h("back")) * fast + padMove.y * P - vel.move.y) * k;
    vel.turn += ((h("turnL") - h("turnR")) * fast + padLook.x * P - vel.turn) * k;
    vel.tilt += ((h("up") - h("down")) * fast + padLook.y * P - vel.tilt) * k;
    vel.zoom += ((h("in") - h("out")) * fast + padZoom * 1.2 - vel.zoom) * k;
    const padding = padOn && (padMove.lengthSq() + padLook.lengthSq() > 0 || padZoom !== 0);
    const keying = held.size > 0 || padding || vel.move.lengthSq() + vel.turn ** 2 + vel.tilt ** 2 + vel.zoom ** 2 > 1e-6;

    let phone = null;
    if (motionOn && reading) phone = phoneView();
    if (!keying && !phone) return;

    off.copy(camera.position).sub(controls.target);
    const d = off.length();
    let touched = false;
    if (keying) {
      // walk: about a screen's height a second, whatever the zoom
      camera.getWorldDirection(look);
      up.set(0, 1, 0).applyQuaternion(camera.quaternion);
      facing(look, up, fwd);
      right.crossVectors(fwd, Y);
      const step = d * 0.9 * dt;
      const mx = (fwd.x * vel.move.y + right.x * vel.move.x) * step, mz = (fwd.z * vel.move.y + right.z * vel.move.x) * step;
      controls.target.x += mx; controls.target.z += mz;
      off.applyAxisAngle(Y, vel.turn * 1.5 * dt);
      sph.setFromVector3(off);
      sph.phi = THREE.MathUtils.clamp(sph.phi + vel.tilt * 0.9 * dt, 0.02, Math.max(0.02, controls.maxPolarAngle));
      sph.radius = THREE.MathUtils.clamp(sph.radius * Math.exp(-vel.zoom * 1.4 * dt), controls.minDistance, controls.maxDistance);
      off.setFromSpherical(sph);
      touched = true;
    }
    if (phone) {
      // the tilt follows the phone's own; the turn follows the phone's turning (so fingers and keys can still turn too)
      const s = 1 - Math.exp(-dt * 9);
      if (phonePolar === null) phonePolar = phone.polar;
      if (phoneHeading === null) phoneHeading = phone.heading;     // (after a flight too: no jump for the turning done meanwhile)
      phonePolar += (phone.polar - phonePolar) * s;
      let dh = phone.heading - phoneHeading;
      dh = Math.atan2(Math.sin(dh), Math.cos(dh));
      phoneHeading += dh * s;
      const turn = dh * s;
      sph.setFromVector3(off);
      const want = THREE.MathUtils.clamp(phonePolar, 0.02, Math.max(0.02, controls.maxPolarAngle));
      const before = sph.phi;
      sph.phi += (want - sph.phi) * s;
      off.setFromSpherical(sph).applyAxisAngle(Y, turn);
      if (Math.abs(turn) > 0.002 || Math.abs(sph.phi - before) > 0.002) touched = true;
    }
    camera.position.copy(controls.target).add(off);
    if (touched) onUser(padding ? "pad" : undefined);
  }

  return { update, setMotion, get motionOn() { return motionOn; } };
}
