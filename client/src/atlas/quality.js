// How much the map draws: one place where every system reads its budget (docs/PERFORMANCE.md).
//
// Phones and small-memory devices start on "low": a phone's browser gives a page a few hundred MB before it kills
// the tab, and "high" uses ~1 GB of GPU memory. The choice is kept (the button in the sky clock) and ?quality=
// low|medium|high overrides it. Single features can be forced for testing: ?shadows=0|1|2|3, ?bloom=0|1, ?pr=1.25,
// ?fps=30, ?idlefps=60, ?terrain=1|2, ?weather=off.
const params = new URLSearchParams(location.search);
const KEY = "ardacarta.quality";

const ua = navigator.userAgent || "";
export const isPhone = /Android|iPhone|iPad|iPod|Mobile/i.test(ua) ||
  (matchMedia("(pointer: coarse)").matches && Math.min(screen.width, screen.height) < 900);
const smallMemory = (navigator.deviceMemory ?? 8) <= 4;

const TIERS = {
  // pixelRatio: the most device pixels per CSS pixel drawn; shadows: sun shadow cascades (0: none); shadowSize: their
  // resolution; bloom, tilt: post effects; fps: the most frames a second; idleFps: frames a second when nothing moves;
  // terrainStep: 2 keeps every other terrain sample (a quarter of the memory); setSize: ground texture size;
  // weather: rain, snow, storms and mist on by default; forest: share of the near woods' trees.
  high: { pixelRatio: 1.5, shadows: 3, shadowSize: 2048, bloom: true, tilt: true, fps: 60, idleFps: 30, terrainStep: 1, setSize: 1024, weather: true, forest: 1 },
  medium: { pixelRatio: 1.25, shadows: 2, shadowSize: 1024, bloom: true, tilt: false, fps: 60, idleFps: 30, terrainStep: 1, setSize: 1024, weather: true, forest: 0.8 },
  low: { pixelRatio: 1, shadows: 0, shadowSize: 1024, bloom: false, tilt: false, fps: 30, idleFps: 15, terrainStep: 2, setSize: 512, weather: false, forest: 0.55 },
};
export const TIER_NAMES = Object.keys(TIERS);

let stored = null;
try { stored = localStorage.getItem(KEY); } catch { /* private mode */ }
export const autoTier = isPhone || smallMemory ? "low" : "high";
export const tier = TIERS[params.get("quality")] ? params.get("quality") : TIERS[stored] ? stored : autoTier;

const num = (k) => (params.has(k) && Number.isFinite(Number(params.get(k))) ? Number(params.get(k)) : undefined);
const Q = { tier, ...TIERS[tier] };
if (num("shadows") !== undefined) Q.shadows = num("shadows");
if (num("bloom") !== undefined) Q.bloom = !!num("bloom");
if (num("pr") !== undefined) Q.pixelRatio = num("pr");
if (num("fps") !== undefined) Q.fps = num("fps");
if (num("idlefps") !== undefined) Q.idleFps = num("idlefps");
if (num("terrain") !== undefined) Q.terrainStep = num("terrain");
export const quality = Q;

/** Keep a tier for the next visits (the page reloads to apply it: textures and terrain are sized on load). */
export function chooseTier(t) {
  try { localStorage.setItem(KEY, t); } catch { /* private mode */ }
  const u = new URL(location.href);
  u.searchParams.delete("quality");
  location.href = u.href;
}

// The weather (rain, snow, storms, mist, rainbows) can be switched off on its own; the choice is kept.
const WKEY = "ardacarta.weather";
let wStored = null;
try { wStored = localStorage.getItem(WKEY); } catch { /* private mode */ }
export const weatherOn = params.get("weather") === "off" ? false : params.has("weather") ? true : wStored ? wStored === "on" : Q.weather;
export function keepWeather(on) { try { localStorage.setItem(WKEY, on ? "on" : "off"); } catch { /* private mode */ } }
