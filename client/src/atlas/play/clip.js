// "Make a film": records what the map shows as a short video to share (YouTube Shorts, TikTok, Reels, a message to a
// friend): upright, square or wide, ten to thirty seconds, the camera turning about the place, coming closer, a whole
// day going by, or going as you move it, or as the story under way goes. The words of what is on the screen and
// ardacarta.com are written on it, the sounds of the land recorded with it. Nothing leaves the device: the video is
// made in the browser (MediaRecorder), and yours to save or send.
//
// The map is drawn by the GPU to its own canvas; each frame is copied, cropped, onto a second canvas in the frame it
// was drawn (`frame`, called by main.js right after the render), and that one is recorded.
import * as THREE from "three/webgpu";
import { t } from "../../i18n.js";
import { SHARE_ICON } from "../share.js";
import { card } from "./index.js";

const SHAPES = { tall: [1080, 1920, t("Tall")], square: [1080, 1080, t("Square")], wide: [1920, 1080, t("Wide")] };
const MOVES = { turn: t("Turn about the place"), near: t("Come closer"), day: t("A day goes by"), free: t("As I move it") };
const TYPES = ["video/mp4;codecs=avc1.640028,mp4a.40.2", "video/mp4;codecs=avc1.42E01E,mp4a.40.2", "video/mp4", "video/webm;codecs=vp9,opus", "video/webm;codecs=vp8,opus", "video/webm"];

export function start(rig, { close }) {
  const { canvas, camera, controls, cycle } = rig;
  const bar = card("film-bar");
  const can = typeof MediaRecorder !== "undefined" && !!HTMLCanvasElement.prototype.captureStream;
  const type = can ? TYPES.find((x) => MediaRecorder.isTypeSupported(x)) : null;
  const told = () => rig.story();                       // (a journey, a battle or the realms under way)
  const S = { shape: innerWidth < innerHeight ? "tall" : "tall", secs: 12, move: told() ? "free" : "turn", words: true };
  const frameEl = document.createElement("div");        // (what the film will hold, outlined on the screen)
  frameEl.className = "film-frame";
  document.body.append(frameEl);
  let rec = null, url = null, file = null, done = false;

  /** The part of the map's canvas the film holds: the largest of its shape, in the middle. */
  function crop(w, h) {
    const [W, H] = SHAPES[S.shape], k = Math.min(w / W, h / H);
    return [(w - W * k) / 2, (h - H * k) / 2, W * k, H * k];
  }
  function outline() {
    const [x, y, w, h] = crop(innerWidth, innerHeight);
    Object.assign(frameEl.style, { left: `${x}px`, top: `${y}px`, width: `${w}px`, height: `${h}px` });
    frameEl.hidden = done;
  }
  const row = (name, key, list) => `<div class="f-row"><span>${name}</span><div>${list.map(([k, w]) => `<button data-f="${key}" data-v="${k}" aria-pressed="${String(S[key]) === String(k)}">${w}</button>`).join("")}</div></div>`;
  const quit = `<button data-f="quit" title="${t("Close")}" aria-label="${t("Close")}">×</button>`;

  function show() {
    outline();
    if (!type) {
      bar.innerHTML = `<div class="jt"><b>${t("Make a film")}</b></div><p>${t("This browser cannot record a video. A recent Chrome, Edge, Firefox or Safari can.")}</p><div class="jbtn">${quit}</div>`;
    } else if (rec) {
      bar.innerHTML = `<div class="jt"><b><i class="f-dot"></i> ${t("Recording…")}</b><span class="f-left"></span></div><div class="jbtn"><button data-f="cut">${t("Stop here")}</button></div>`;
    } else {
      bar.innerHTML = `<div class="jt"><b>${t("Make a film")}</b></div><p>${t("Set the view as you like it, then record. What is inside the frame is filmed.")}</p>
        ${row(t("Shape"), "shape", Object.entries(SHAPES).map(([k, v]) => [k, v[2]]))}
        ${row(t("Camera"), "move", Object.entries(MOVES))}
        ${row(t("Length"), "secs", [6, 12, 20, 30].map((n) => [n, `${n} s`]))}
        ${row(t("Words"), "words", [[true, t("Yes")], [false, t("No")]])}
        <div class="jbtn"><button class="g-main" data-f="go">● ${t("Record")}</button>${quit}</div>`;
    }
    bar.querySelectorAll("[data-f]").forEach((b) => { b.onclick = () => act(b.dataset.f, b.dataset.v); });
  }
  function act(a, v) {
    if (a === "quit") close();
    else if (a === "go") begin();
    else if (a === "cut") finish();
    else { S[a] = a === "secs" ? +v : a === "words" ? v === "true" : v; show(); }
  }

  // ------------------------------------------------------------------ recording
  function begin() {
    const [W, H] = SHAPES[S.shape];
    const film = document.createElement("canvas");
    film.width = W; film.height = H;
    const c = film.getContext("2d", { alpha: false });
    c.imageSmoothingQuality = "high";
    const stream = film.captureStream(30), sound = rig.sounds.tap?.();
    if (sound) for (const tr of sound.stream.getAudioTracks()) stream.addTrack(tr);
    const chunks = [];
    let mr;
    try { mr = new MediaRecorder(stream, { mimeType: type, videoBitsPerSecond: 14e6 }); }
    catch (e) { console.warn("[Ardacarta] film", e); sound?.stop(); return; }
    mr.ondataavailable = (e) => { if (e.data.size) chunks.push(e.data); };
    mr.onstop = () => { sound?.stop(); for (const tr of stream.getTracks()) tr.stop(); if (chunks.length) result(new Blob(chunks, { type: type.split(";")[0] })); };
    mr.onerror = () => finish();
    const off = camera.position.clone().sub(controls.target);
    rec = { mr, c, W, H, t0: null, last: null, dist: off.length(), hour: cycle.clock.hour, about: rig.what() };
    document.body.classList.add("filming");
    show();
  }
  function finish() {
    if (!rec) return;
    const { mr, hour } = rec;
    rec = null;
    document.body.classList.remove("filming");
    if (S.move === "day") cycle.clock.hour = hour;
    if (mr.state !== "inactive") mr.stop();
  }
  function result(blob) {
    done = true;
    outline();
    if (url) URL.revokeObjectURL(url);
    url = URL.createObjectURL(blob);
    const ext = blob.type.includes("mp4") ? "mp4" : "webm";
    file = new File([blob], `ardacarta-film.${ext}`, { type: blob.type });
    const send = navigator.canShare?.({ files: [file] });
    bar.innerHTML = `<div class="jt"><b>${t("Your film")}</b><span>${(blob.size / 1048576).toFixed(1)} ${t("MB")}</span></div>
      <video src="${url}" controls autoplay loop muted playsinline></video>
      <div class="jbtn"><button class="g-main" data-r="save">${t("Save the film")}</button>${send ? `<button data-r="send">${SHARE_ICON} ${t("Share")}</button>` : ""}<button data-r="more">${t("Another")}</button>${quit}</div>`;
    bar.querySelector('[data-f="quit"]').onclick = close;
    bar.querySelector('[data-r="save"]').onclick = () => { const a = document.createElement("a"); a.href = url; a.download = file.name; a.click(); };
    bar.querySelector('[data-r="more"]').onclick = () => { done = false; show(); };
    if (send) bar.querySelector('[data-r="send"]').onclick = () => navigator.share({ files: [file], text: "https://ardacarta.com" }).catch(() => {});
  }

  /** The words on the film: what it shows, and where to find it. */
  function write(c, W, H, about, k) {
    const m = W * 0.055, grad = c.createLinearGradient(0, H * 0.78, 0, H);
    grad.addColorStop(0, "rgba(28, 18, 8, 0)"); grad.addColorStop(1, "rgba(28, 18, 8, .72)");
    c.fillStyle = grad; c.fillRect(0, H * 0.78, W, H * 0.22);
    // (upright, the foot of the screen is under the apps' own buttons: the words stand higher)
    const base = H - (S.shape === "tall" ? H * 0.115 : m);
    const fit = (text, font, size, max) => { let s = size; for (c.font = font(s); s > size * 0.45 && c.measureText(text).width > max; ) c.font = font(--s); return s; };
    c.textAlign = "left"; c.textBaseline = "alphabetic"; c.shadowColor = "rgba(0, 0, 0, .6)"; c.shadowBlur = 12;
    c.globalAlpha = Math.min(1, k * 2);
    const s2 = about.sub ? 38 : 0;
    fit(about.title, (s) => `700 ${s}px Cinzel, Georgia, serif`, 68, W - 2 * m);
    c.fillStyle = "#fbeedd"; c.fillText(about.title, m, base - s2 - 56);
    if (about.sub) { fit(about.sub, (s) => `italic 400 ${s}px "IM Fell English", Georgia, serif`, 40, W - 2 * m); c.fillText(about.sub, m, base - 50); }
    c.font = "700 30px Cinzel, Georgia, serif"; c.fillStyle = "#f0c878"; c.fillText("ardacarta.com", m, base);
    c.globalAlpha = 1; c.shadowBlur = 0;
  }

  /** The eye lifted, gently and in good time, over a hill that would come between it and the place as it turns. */
  const lifted = new THREE.Spherical(), probe = new THREE.Vector3();
  function clear(o, dt) {
    lifted.setFromVector3(o);
    let need = -1;
    for (const ahead of S.move === "turn" ? [0, 0.25, 0.5] : [0]) {
      const th = lifted.theta + ahead;
      for (let i = 2; i <= 12; i++) {
        const r = lifted.radius * i / 12;
        probe.set(controls.target.x + Math.sin(th) * r, 0, controls.target.z + Math.cos(th) * r);
        need = Math.max(need, (rig.atlas.heightAt(probe.x, probe.z) + lifted.radius * 0.03 - controls.target.y) / r);
      }
    }
    const most = Math.PI / 2 - Math.min(Math.atan(need), 1.2);
    if (lifted.phi > most) { lifted.phi += (most - lifted.phi) * (1 - Math.exp(-dt * 1.6)); o.setFromSpherical(lifted); }
    return o;
  }

  const off = new THREE.Vector3(), UP = new THREE.Vector3(0, 1, 0);
  addEventListener("resize", outline);
  show();
  return {
    stop() {
      if (rec) { rec.mr.onstop = null; finish(); }
      document.body.classList.remove("filming");
      removeEventListener("resize", outline);
      if (url) URL.revokeObjectURL(url);
      bar.remove(); frameEl.remove();
    },
    /** The camera's part, before each frame is drawn. */
    update(dt) {
      if (!rec || S.move === "free") return;
      const k = rec.t0 === null ? 0 : Math.min(1, (performance.now() - rec.t0) / (S.secs * 1000));
      off.copy(camera.position).sub(controls.target);
      if (S.move === "turn") off.applyAxisAngle(UP, dt * (Math.PI * 2 / Math.max(S.secs * 1.6, 16)));
      else if (S.move === "near") { off.applyAxisAngle(UP, dt * 0.03); off.setLength(Math.max(controls.minDistance, rec.dist * (1.25 - 0.8 * THREE.MathUtils.smootherstep(k, 0, 1)))); }
      else if (S.move === "day") { cycle.clock.hour = (rec.hour + 24 * k) % 24; off.applyAxisAngle(UP, dt * 0.04); }
      camera.position.copy(controls.target).add(clear(off, dt));
    },
    frame() {
      if (!rec) return;
      const now = performance.now();
      if (rec.t0 === null) { rec.t0 = now; rec.mr.start(1000); }
      const el = (now - rec.t0) / 1000;
      const { c, W, H } = rec, [x, y, w, h] = crop(canvas.width, canvas.height);
      try { c.drawImage(canvas, x, y, w, h, 0, 0, W, H); } catch { finish(); return; }
      if (S.words) write(c, W, H, told() ? rig.what() : rec.about, el);
      const left = Math.max(0, Math.ceil(S.secs - el));
      if (left !== rec.last) { rec.last = left; const n = bar.querySelector(".f-left"); if (n) n.textContent = `${left} s`; }
      if (el >= S.secs) finish();
    },
    /** While recording the map is drawn sharp enough for the film's crop (device pixels a CSS pixel). */
    sharp() { if (!rec) return 0; const [, , w] = crop(innerWidth, innerHeight); return Math.min(2.2, SHAPES[S.shape][0] / w); },
    peek: () => ({ recording: !!rec, type, size: file?.size || 0, name: file?.name }),
  };
}
