// What went wrong on this device, for a phone with no console to read: three.js's warnings and errors (a shader that
// would not build: the object is then left out of every frame without a word), the GPU's own errors, a lost device,
// a miniature that would not load. ?diag shows them in a panel over the map, with the GPU and its limits, to be read
// or copied on the phone itself.
import * as THREE from "three/webgpu";

const lines = [];
const t0 = performance.now();
export function note(kind, msg) {
  const s = String(msg ?? "").slice(0, 600);
  // (the same message again only counted: a failing shader is reported once a pipeline, a GPU error once a frame)
  const last = lines.find((l) => l.kind === kind && l.msg === s);
  if (last) { last.n++; return; }
  if (lines.length < 80) lines.push({ t: ((performance.now() - t0) / 1000).toFixed(1), kind, msg: s, n: 1 });
}

THREE.setConsoleFunction((type, message, ...params) => {
  (console[type] || console.log)(message, ...params);
  if (type === "log") return;
  const extra = params.map((p) => (p?.isStackTrace ? "" : p instanceof Error ? p.message : typeof p === "string" ? p : "")).filter(Boolean);
  note(type, [message, ...extra].join(" "));
});
addEventListener("error", (e) => note("page", e.message));
addEventListener("unhandledrejection", (e) => note("page", e.reason?.message ?? e.reason));

// (WebGL 2, three.js's fallback where there is no WebGPU: a shader that will not link is checked here, with ?diag
// only, once the driver says it is done, so the check never waits on a compile)
const programs = [];
if (new URLSearchParams(location.search).has("diag") && typeof WebGL2RenderingContext !== "undefined") {
  const link = WebGL2RenderingContext.prototype.linkProgram;
  WebGL2RenderingContext.prototype.linkProgram = function (p) { programs.push({ gl: this, p }); return link.call(this, p); };
}
function checkPrograms() {
  for (let i = programs.length - 1; i >= 0; i--) {
    const { gl, p } = programs[i];
    const par = gl.getExtension("KHR_parallel_shader_compile");
    if (par && !gl.getProgramParameter(p, par.COMPLETION_STATUS_KHR)) continue;
    programs.splice(i, 1);
    if (gl.getProgramParameter(p, gl.LINK_STATUS)) continue;
    const logs = gl.getAttachedShaders(p)?.map((s) => gl.getShaderInfoLog(s)).filter(Boolean) ?? [];
    note("webgl", `a shader would not link: ${gl.getProgramInfoLog(p) || ""} ${logs.join(" ")}`.trim());
  }
}

/** Listen to the device's own errors once the renderer has one. */
export function watchDevice(renderer) {
  const dev = renderer.backend?.device;
  if (!dev) return;
  dev.addEventListener?.("uncapturederror", (e) => note("gpu", e.error?.message));
  dev.lost?.then((info) => note("lost", `${info.reason}: ${info.message}`));
}

/** The panel (?diag): `facts()` gives the lines to show above the log, read again every two seconds. */
export function showDiag(facts) {
  const box = document.createElement("div");
  box.style.cssText = "position:fixed;left:6px;top:6px;right:6px;max-height:60vh;overflow:auto;z-index:99;padding:8px 10px;" +
    "background:rgba(255,250,238,.94);color:#2b1d0e;font:11px/1.35 ui-monospace,Menlo,Consolas,monospace;white-space:pre-wrap;" +
    "border:1px solid #6b5033;border-radius:6px;-webkit-user-select:text;user-select:text";
  const bar = document.createElement("div");
  bar.style.cssText = "display:flex;gap:8px;margin-bottom:6px";
  const btn = (label, fn) => { const b = document.createElement("button"); b.textContent = label; b.onclick = fn; b.style.font = "12px sans-serif"; bar.append(b); return b; };
  const pre = document.createElement("div");
  const text = () => [...facts(), "", ...(lines.length ? lines.map((l) => `${l.t}s ${l.kind}${l.n > 1 ? ` x${l.n}` : ""}: ${l.msg}`) : ["(no errors)"])].join("\n");
  const copy = btn("Copy", async () => { try { await navigator.clipboard.writeText(text()); copy.textContent = "Copied"; } catch { copy.textContent = "Select and copy"; } });
  btn("Hide", () => { box.style.display = "none"; });
  box.append(bar, pre);
  document.body.append(box);
  const draw = () => { checkPrograms(); pre.textContent = text(); };
  draw();
  setInterval(draw, 2000);
}
