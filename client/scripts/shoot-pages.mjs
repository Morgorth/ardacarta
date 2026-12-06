// Pictures of each map for the website's pages (scripts/build-pages.mjs): opens every atlas in Chrome, waits until
// the map is open and settled, and saves the view as pages/img/<atlas>-<lang>.jpg (1600 x 900, also the picture a
// link to the page shows when it is shared), and <atlas>-<lang>-small.jpg (640 x 360).
//
//   npx vite --port 5205 --strictPort          (in client/, in another terminal)
//   node scripts/shoot-pages.mjs [http://127.0.0.1:5205] [atlas ...]
//
// Chrome is driven through its DevTools protocol (Node's own WebSocket), with a fresh profile in the temp folder.
import { spawn } from "node:child_process";
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const root = dirname(dirname(fileURLToPath(import.meta.url)));
const out = join(root, "pages", "img");
const base = process.argv[2] || "http://127.0.0.1:5205";
const only = process.argv.slice(3);
const CHROME = process.env.CHROME || "C:/Program Files/Google/Chrome/Application/chrome.exe";
const PORT = 9333, W = 1600, H = 900;
// (each map opens on its own view; these few frame it better for a picture: camera x,y,z then target x,y,z)
export const SHOTS = [
  { atlas: "years-of-the-trees" },
  { atlas: "first-age" },
  { atlas: "second-age", view: "-1440,1050,1290,-1440,0,380" },     // (Númenor, not the sea between)
  { atlas: "third-age" },
  { atlas: "all-ages" },
];

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
mkdirSync(out, { recursive: true });
const profile = mkdtempSync(join(tmpdir(), "ardacarta-shoot-"));
const chrome = spawn(CHROME, [`--remote-debugging-port=${PORT}`, `--user-data-dir=${profile}`, "--headless=new",
  "--enable-unsafe-webgpu", "--hide-scrollbars", "--mute-audio", "--no-first-run", `--window-size=${W},${H}`, "about:blank"],
  { stdio: "ignore" });

async function target() {
  for (let i = 0; i < 50; i++) {
    try {
      const list = await (await fetch(`http://127.0.0.1:${PORT}/json`)).json();
      const page = list.find((t) => t.type === "page");
      if (page) return page.webSocketDebuggerUrl;
    } catch { /* (not up yet) */ }
    await sleep(200);
  }
  throw new Error("Chrome did not start");
}

const ws = new WebSocket(await target());
await new Promise((r) => ws.addEventListener("open", r, { once: true }));
let seq = 0;
const waiting = new Map(), listeners = [];
ws.addEventListener("message", (e) => {
  const m = JSON.parse(e.data);
  if (m.id && waiting.has(m.id)) { const w = waiting.get(m.id); waiting.delete(m.id); m.error ? w.no(new Error(m.error.message)) : w.ok(m.result); }
  else for (const l of listeners) l(m);
});
const send = (method, params = {}) => new Promise((ok, no) => { const id = ++seq; waiting.set(id, { ok, no }); ws.send(JSON.stringify({ id, method, params })); });

await send("Page.enable");
await send("Runtime.enable");
await send("Emulation.setDeviceMetricsOverride", { width: W, height: H, deviceScaleFactor: 1, mobile: false });

for (const shot of SHOTS.filter((s) => !only.length || only.includes(s.atlas))) {
  for (const lang of ["en", "fr"]) {
    const url = `${base}/atlas.html?atlas=${shot.atlas}&lang=${lang}${shot.view ? `&view=${shot.view}` : ""}`;
    let opened = false;
    const seen = (m) => {
      if (m.method !== "Runtime.consoleAPICalled") return;
      const text = m.params.args.map((a) => a.value ?? "").join(" ");
      if (text.includes("[Ardacarta] map open")) opened = true;
    };
    listeners.push(seen);
    await send("Page.navigate", { url });
    const t0 = Date.now();
    while (!opened && Date.now() - t0 < 180000) await sleep(500);
    listeners.splice(listeners.indexOf(seen), 1);
    if (!opened) { console.log(`${shot.atlas} ${lang}: the map did not open in 3 minutes`); continue; }
    // (the whole ground, the trees and the miniatures come in after the opening frame)
    await sleep(20000);
    const { result } = await send("Runtime.evaluate", { expression: "window.atlas?.renderer?.backend?.isWebGPUBackend ? 'WebGPU' : 'WebGL'", returnByValue: true });
    const { data } = await send("Page.captureScreenshot", { format: "jpeg", quality: 82 });
    const file = join(out, `${shot.atlas}-${lang}.jpg`);
    writeFileSync(file, Buffer.from(data, "base64"));
    // (and a small one, 640 x 360, for the home page's list of maps)
    const small = await send("Page.captureScreenshot", { format: "jpeg", quality: 78, clip: { x: 0, y: 0, width: W, height: H, scale: 0.4 } });
    writeFileSync(file.replace(/\.jpg$/, "-small.jpg"), Buffer.from(small.data, "base64"));
    console.log(`${shot.atlas} ${lang}: ${file} (${result.value}, ${((Date.now() - t0) / 1000).toFixed(0)} s)`);
  }
}
ws.close();
chrome.kill();
await sleep(500);
try { rmSync(profile, { recursive: true, force: true }); } catch { /* (Chrome may still hold it) */ }
