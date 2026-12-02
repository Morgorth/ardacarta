// Two more ways to move the view, beside the mouse and the fingers:
//  - the keyboard, as in games: ZQSD / WASD (by key position, so either layout) and the arrows walk over the map;
//    A / E (Q / E on a QWERTY keyboard) turn, R / F tilt toward the horizon or down, + / - zoom, Shift goes faster.
//  - the phone itself: held flat it looks straight down on the map, raised upright it looks across the land
//    to the horizon, and turning round turns the view.
import * as THREE from "three/webgpu";

const Y = new THREE.Vector3(0, 1, 0);
const KEYS = {
  ArrowUp: "fwd", KeyW: "fwd", ArrowDown: "back", KeyS: "back",
  ArrowLeft: "left", KeyA: "left", ArrowRight: "right", KeyD: "right",
  KeyQ: "turnL", KeyE: "turnR", KeyR: "up", KeyF: "down",
  PageUp: "in", NumpadAdd: "in", Equal: "in", PageDown: "out", NumpadSubtract: "out", Minus: "out",
};
const keyAction = (e) => KEYS[e.code] || (e.key === "+" ? "in" : e.key === "-" ? "out" : null);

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
 * @param {() => void} o.onUser   the person moved the view (a wheel zoom in progress gives way; a company's camera waits)
 */
export function buildSteer({ camera, controls, busy, onUser }) {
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
  btn.title = "Move the phone to look around";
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
        if (await ask.call(window.DeviceOrientationEvent) !== "granted") { say("The phone's motion was not allowed."); return; }
      } catch { say("The phone's motion is not available here."); return; }
    }
    setMotion(true);
    say("Hold the phone flat to look down, raise it to look across the land, turn to look round.", 4200);
    setTimeout(() => { if (motionOn && !reading) { setMotion(false); say("This device does not tell its motion."); } }, 1500);
  };
  if (canMotion) document.body.append(btn, hint);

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
    if (busy()) { vel.move.set(0, 0); vel.turn = vel.tilt = vel.zoom = 0; phoneHeading = null; return; }
    const k = 1 - Math.exp(-dt * 10);
    const h = (a) => (held.has(a) ? 1 : 0);
    const fast = held.has("fast") ? 2.5 : 1;
    vel.move.x += ((h("right") - h("left")) * fast - vel.move.x) * k;
    vel.move.y += ((h("fwd") - h("back")) * fast - vel.move.y) * k;
    vel.turn += ((h("turnL") - h("turnR")) * fast - vel.turn) * k;
    vel.tilt += ((h("up") - h("down")) * fast - vel.tilt) * k;
    vel.zoom += ((h("in") - h("out")) * fast - vel.zoom) * k;
    const keying = held.size > 0 || vel.move.lengthSq() + vel.turn ** 2 + vel.tilt ** 2 + vel.zoom ** 2 > 1e-6;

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
    if (touched) onUser();
  }

  return { update, setMotion, get motionOn() { return motionOn; } };
}
