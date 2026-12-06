// The opening screen's progress: a bar, a percentage and the step under way, while the map loads.
//
// The bar moves in two ways. While files download it follows the bytes received. Then each step of the build (raising
// the land, planting the forests, compiling the shaders that light the world...) moves it towards the step's end over
// the time that step took on this browser last time (kept in localStorage), as a CSS transition of a transform: the
// browser animates that on its compositor, so the bar keeps creeping forward even while the page's own thread is busy
// building (the long first frame compiles every shader at once). The percentage is read back from the bar whenever
// the page's thread is free, so the two always agree.
import { t } from "../i18n.js";

const root = document.getElementById("loading");
const bar = root?.querySelector(".ld-bar i");
const pctEl = root?.querySelector(".ld-pct");
const stepEl = root?.querySelector(".ld-step");
const titleEl = root?.querySelector(".ld-title");
const lineEl = root?.querySelector(".ld-line");
const musicEl = root?.querySelector(".ld-music");

const KEY = "ardacarta.loading.v1";
let remembered = {};
try { remembered = JSON.parse(localStorage.getItem(KEY) || "{}") || {}; } catch { /* private mode */ }

// Each step: its words, where it ends on the bar (%), and how long it takes (ms) when nothing is remembered yet.
const STEPS = {
  fetch: [t("Fetching the map"), 40, 2500],
  land: [t("Raising the mountains"), 52, 1200],
  inks: [t("Grinding the inks"), 58, 800],
  water: [t("Laying rivers, lakes and roads"), 66, 900],
  woods: [t("Planting the forests and building the towns"), 76, 1200],
  names: [t("Writing the names"), 80, 200],
  light: [t("Lighting the world"), 99, 4000],
};
const ORDER = Object.keys(STEPS);
const took = {};
let current = null, startedAt = performance.now(), startPct = 0, shown = -1, finished = false;

/** Where the bar is now, in % (read from its animated transform). */
function barPct() {
  if (!bar) return 0;
  const m = getComputedStyle(bar).transform.match(/matrix\(([^,]+)/);
  return m ? Number(m[1]) * 100 : 0;
}
function setBar(pct, ms) {
  if (!bar) return;
  bar.style.transition = `transform ${Math.max(0, ms)}ms ${ms > 400 ? "cubic-bezier(.25,.6,.45,1)" : "linear"}`;
  bar.style.transform = `scaleX(${Math.min(Math.max(pct, 0), 100) / 100})`;
}
function paintPct() {
  if (finished || !pctEl) return;
  const p = Math.floor(barPct());
  if (p !== shown) { pctEl.textContent = `${p}%`; shown = p; }
  requestAnimationFrame(paintPct);
}
requestAnimationFrame(paintPct);

/** Begin a step (a key of STEPS): the bar heads for its end over the time it took last time. */
export function step(key) {
  const now = performance.now();
  if (current) took[current] = now - startedAt;
  current = key;
  startedAt = now;
  const [words, end, ms] = STEPS[key];
  if (stepEl) stepEl.textContent = `${words}…`;
  startPct = barPct();
  if (key !== "fetch") setBar(end - 1, remembered[key] ?? ms);   // (a hair short: the step's own end snaps it on)
}

// Downloads: each tracked file adds its expected size; bytes received move the bar through the fetch step.
let want = 0, got = 0;
const fetchEnd = STEPS.fetch[1];
function fetchMoved() {
  if (current !== "fetch" || !want) return;
  setBar(startPct + (fetchEnd - startPct) * Math.min(got / want, 1), 250);
}
/** Track a download: `expect` bytes (a guess when the server gives no length); returns a counter for the bytes. */
export function download(expect = 0) {
  want += expect;
  let mine = 0;
  return {
    total(n) { want += n - expect; expect = n; fetchMoved(); },
    add(n) { mine += n; got += n; fetchMoved(); },
    done() { if (mine < expect) { got += expect - mine; mine = expect; } fetchMoved(); },
  };
}
/** Let the page paint (the step's words and the percentage) before the next long piece of work. */
export const breathe = () => new Promise((r) => requestAnimationFrame(() => setTimeout(r, 0)));

/** The map is open: fill the bar, fade the screen, remember how long each step took. */
export function finish() {
  if (finished) return;
  if (current) took[current] = performance.now() - startedAt;
  finished = true;
  setBar(100, 150);
  if (pctEl) pctEl.textContent = "100%";
  try { localStorage.setItem(KEY, JSON.stringify(Object.fromEntries(ORDER.map((k) => [k, Math.round(took[k] ?? remembered[k] ?? STEPS[k][2])])))); } catch { /* private mode */ }
  root?.classList.add("done");
}

/** Show the screen again with a message of its own (descending into a region). */
export function message(text) {
  if (!root) return;
  if (titleEl) titleEl.textContent = text;
  root.classList.add("plain");
  root.classList.remove("done");
}

/** The words under "Eä", as the opening Music tells its story (music.js): the old line fades, the new one comes. */
export function caption(text) {
  if (!lineEl) return;
  lineEl.style.opacity = "0";
  setTimeout(() => { lineEl.textContent = text; lineEl.style.opacity = "1"; }, 350);
}
/** Invite a touch for the Music (the browser lets a page make sound only after one), or stop inviting. */
export function musicHint(show) {
  if (musicEl) musicEl.hidden = !show;
}
