// Pictures for the website's pages (scripts/build-pages.mjs), named as pages/content.mjs's PICTURES and FILM say:
//   - each map whole, in each language (the map's own words on it): <name>.jpg, 1600 x 900, also the picture a link
//     to the page shows when it is shared, and <name>-small.jpg, 640 x 360, for the home page's list of maps;
//   - close-ups of the places people look for pictures of, with the map's words hidden (one picture for both
//     languages): <name>.jpg, 1600 x 900, and <name>-small.jpg;
//   - moments of the stories, for their page (a battle's arrows on the field, a company on its road), words hidden;
//   - a still of the "Arda and our Earth" film (earth.html), words hidden: <name>.jpg and <name>-small.jpg.
//
//   npx vite --port 5205 --strictPort          (in client/, in another terminal)
//   node scripts/shoot-pages.mjs [http://127.0.0.1:5205] [atlas | hub | stories | closeups | film | <place> ...]
//
// Chrome is driven through its DevTools protocol (Node's own WebSocket), with a fresh profile in the temp folder.
import { spawn } from "node:child_process";
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { MAPS, HUB, STORIES, PICTURES, FILM } from "../pages/content.mjs";

const root = dirname(dirname(fileURLToPath(import.meta.url)));
const out = join(root, "pages", "img");
const base = process.argv[2] || "http://127.0.0.1:5205";
const only = process.argv.slice(3);
const CHROME = process.env.CHROME || "C:/Program Files/Google/Chrome/Application/chrome.exe";
const PORT = 9333, W = 1600, H = 900;
// (each map opens on its own view; these few frame it better for a picture: camera x,y,z then target x,y,z)
const VIEWS = {
  "second-age": "-1440,1050,1290,-1440,0,380",     // (Númenor, not the sea between)
};
const HUB_VIEW = process.env.HUB_VIEW || "0,2250,1500,0,0,80";      // (the page about Middle-earth: the whole of the West, names and all)
const FILM_AT = Number(process.env.FILM_AT) || 22;          // (seconds into the film: the flat world under the Two Lamps; nothing of the reveal)
// (everything over the map's canvas: the cartouche, the cards, the buttons, the names)
const HIDE_WORDS = `(() => { const s = document.createElement("style");
  s.textContent = "body > :not(canvas) { visibility: hidden !important; } canvas#overlay { visibility: hidden !important; }";
  document.head.append(s); })()`;

/** Where a place is, and the first of its map's dates that has it. */
function placeOf(atlas, id) {
  const dir = join(root, "..", "build", "atlas", atlas);
  const index = JSON.parse(readFileSync(join(dir, "index.json"), "utf8"));
  for (const d of index.dates) {
    const p = JSON.parse(readFileSync(join(dir, d.slug, "meta.json"), "utf8")).places.find((q) => q.id === `place/${id}`);
    if (p) return { ...p, slug: d.slug };
  }
  throw new Error(`no place/${id} on ${atlas}`);
}

// ------------------------------------------------------------------ what to take
const jobs = [];
for (const m of MAPS) {
  const P = PICTURES[m.atlas];
  for (const lang of ["en", "fr"]) {
    jobs.push({ kind: "atlas", tags: [m.atlas], file: P[lang].file, wait: "map",
      url: `${base}/atlas.html?atlas=${m.atlas}&lang=${lang}&weather=clear${VIEWS[m.atlas] ? `&view=${VIEWS[m.atlas]}` : ""}` });
  }
  for (const c of P.closeups) {
    const p = placeOf(m.atlas, c.place);
    const [ax, az] = c.at ?? [0, 0], x = p.x + ax, z = p.z + az;
    const view = [x, c.h, z + c.d, x, 0, z].map((v) => +v.toFixed(1)).join(",");
    jobs.push({ kind: "closeups", tags: [m.atlas, c.place], file: c.file, wait: "map", hide: true,
      url: `${base}/atlas.html?atlas=${m.atlas}&when=${p.slug}&lang=en&weather=clear&view=${view}` });
  }
}
for (const lang of ["en", "fr"]) {
  jobs.push({ kind: "hub", tags: [], file: HUB.picture[lang].file, wait: "map",
    url: `${base}/atlas.html?atlas=${HUB.atlas}&when=${HUB.slug}&lang=${lang}&weather=clear&view=${HUB_VIEW}` });
}
for (const c of [STORIES.picture, ...STORIES.pictures]) {
  const [kind, [atlas, slug, story, stop]] = c.battle ? ["battle", c.battle] : ["journey", c.journey];
  jobs.push({ kind: "stories", tags: [], file: c.file, wait: "map", hide: true,
    url: `${base}/atlas.html?atlas=${atlas}&when=${slug}&lang=en&weather=clear&dev&${kind}=${story}&stop=${stop}`, view: c.view, still: true });
}
jobs.push({ kind: "film", tags: [], file: FILM.file, wait: 45000, hide: true, url: `${base}/earth.html?t=${FILM_AT}&lang=en` });

// ------------------------------------------------------------------ Chrome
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

const wanted = (j) => !only.length || only.includes(j.kind) || j.tags.some((t) => only.includes(t));
for (const job of jobs.filter(wanted)) {
  const t0 = Date.now();
  if (job.wait === "map") {
    let opened = false;
    const seen = (m) => {
      if (m.method !== "Runtime.consoleAPICalled") return;
      if (m.params.args.map((a) => a.value ?? "").join(" ").includes("[Ardacarta] map open")) opened = true;
    };
    listeners.push(seen);
    await send("Page.navigate", { url: job.url });
    while (!opened && Date.now() - t0 < 180000) await sleep(500);
    listeners.splice(listeners.indexOf(seen), 1);
    if (!opened) { console.log(`${job.file}: the map did not open in 3 minutes`); continue; }
    // (a story is held at its stop once its arrows are drawn: it would go on to the next)
    if (job.still) { await sleep(6000); await send("Runtime.evaluate", { expression: `document.querySelector('.journey-bar:not([hidden]) [data-a="play"]')?.click()` }); }
    // (the whole ground, the trees and the miniatures come in after the opening frame)
    await sleep(job.still ? 12000 : 20000);
    if (job.view) {
      const [x, z, dist, tilt, heading] = job.view;
      await send("Runtime.evaluate", { expression: `__sky.flyTo(${x ?? "__sky.controls.target.x"}, ${z ?? "__sky.controls.target.z"}, ${dist}, 1, null, ${tilt}, 0, ${heading})` });
      await sleep(3000);
    }
  } else {
    await send("Page.navigate", { url: job.url });
    await sleep(job.wait);
  }
  if (job.hide) { await send("Runtime.evaluate", { expression: HIDE_WORDS }); await sleep(600); }
  const { data } = await send("Page.captureScreenshot", { format: "jpeg", quality: 82 });
  const file = join(out, `${job.file}.jpg`);
  writeFileSync(file, Buffer.from(data, "base64"));
  const small = await send("Page.captureScreenshot", { format: "jpeg", quality: 78, clip: { x: 0, y: 0, width: W, height: H, scale: 0.4 } });
  writeFileSync(join(out, `${job.file}-small.jpg`), Buffer.from(small.data, "base64"));
  console.log(`${job.file}.jpg (${((Date.now() - t0) / 1000).toFixed(0)} s)`);
}
ws.close();
chrome.kill();
await sleep(500);
try { rmSync(profile, { recursive: true, force: true }); } catch { /* (Chrome may still hold it) */ }
