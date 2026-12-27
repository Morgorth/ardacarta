// The languages of the map: English, and French for children who read no English (the names are those of the French
// films and of Francis Ledoux's translation: Fondcombe, la Comté, Grands-Pas).
//
// The language is chosen once as the page opens: ?lang=fr|en, else the page's own if it is written in one (<html
// data-lang>), else the one last picked (localStorage), else the browser's own. Changing it reloads the page (setLang).
//
// Every string is written in English in the code and looked up by its English text:
//   t("Sunny")                          → "Ensoleillé"
//   t("{n} leagues", { n: 100 })        → "100 lieues"   (the English, with {name} holes, is the key)
//   tName("Rivendell")                  → "Fondcombe"     (names in the map's data: places, areas, rivers, journeys)
//   tText(caption)                      → the French of a long text in the data (a journey's caption)
//   tSummary("Rivendell")               → the French summary of that Tolkien Gateway article, or null
// A string with no French is shown in English (with ?dev, window.__i18nMissing lists them).
//
// The dictionaries are in src/i18n/: fr-ui.json (the interface), fr-names.json (names), fr-text.json (long texts),
// fr-summaries.json (short place descriptions written for Ardacarta in French, our own words, keyed by the Tolkien
// Gateway title the English card fetches). Only the French page loads them.

export const LANGS = ["en", "fr"];
const KEY = "ardacarta.lang";

function pick() {
  const q = new URLSearchParams(location.search).get("lang");
  if (LANGS.includes(q)) return q;
  const own = document.documentElement.dataset.lang;        // (a page written in one language: /fr/terre, <html data-lang="fr">)
  if (LANGS.includes(own)) return own;
  try { const s = localStorage.getItem(KEY); if (LANGS.includes(s)) return s; } catch { /* (private browsing) */ }
  return /^fr\b/i.test(navigator.language || "") ? "fr" : "en";
}

/** The page's language: "en" or "fr". */
export const LANG = pick();
export const FR = LANG === "fr";

let UI = {}, NAMES = {}, TEXT = {}, SUMMARIES = {};
const dev = new URLSearchParams(location.search).has("dev");
const missing = new Set();
if (dev && FR) window.__i18nMissing = missing;
const miss = (s) => { if (dev && FR && s && !missing.has(s)) missing.add(s); };

// The dictionaries load here, as this module is first imported (a top-level await): every module that imports it
// waits for them, so even the words a module builds as it loads (sky-compass.js's weathers) are in French.
if (FR) {
  const [ui, names, text, summaries] = await Promise.all([
    import("./i18n/fr-ui.json"), import("./i18n/fr-names.json"), import("./i18n/fr-text.json"), import("./i18n/fr-summaries.json"),
  ]);
  UI = ui.default; NAMES = names.default; TEXT = text.default; SUMMARIES = summaries.default;
}

/** The page's own HTML in its language (call once the page's script starts). */
export function loadLang() {
  document.documentElement.lang = LANG;
  translateStatic();
}

const fill = (s, vars) => (vars ? s.replace(/\{(\w+)\}/g, (m, k) => (k in vars ? String(vars[k]) : m)) : s);

/** An interface string, by its English text (with {name} holes filled from vars). */
export function t(s, vars) {
  if (!FR) return fill(s, vars);
  const r = UI[s];
  if (r === undefined) miss(s);
  return fill(r ?? s, vars);
}

/** A name from the map's data (a place, a region, a river, a road, a journey's title, an atlas or a date). */
export function tName(s) {
  if (!FR || s == null) return s;
  const r = NAMES[s];
  if (r === undefined) miss(s);
  return r ?? s;
}

/** A long text from the map's data (a journey's caption): its French, or the English. */
export function tText(s) {
  if (!FR || s == null) return s;
  const r = TEXT[s];
  if (r === undefined) miss(s);
  return r ?? s;
}

/** The French summary of a Tolkien Gateway article (by its title), or null (then the English one is shown). */
export function tSummary(title) {
  return FR ? SUMMARIES[title] ?? null : null;
}

/** Switches the language: remembered, and the page opens again in it. */
export function setLang(lang) {
  let kept = true;
  try { localStorage.setItem(KEY, lang); } catch { kept = false; /* (private browsing: ?lang carries it) */ }
  // (a page written in one language names its twin in the other, <link rel="alternate" hreflang>: go there)
  const twin = document.documentElement.dataset.lang && document.querySelector(`link[rel="alternate"][hreflang="${lang}"]`);
  if (twin) { location.replace(new URL(twin.href).pathname + (kept ? "" : `?lang=${lang}`)); return; }
  const u = new URL(location.href);
  u.searchParams.delete("lang");
  if (lang !== pick()) u.searchParams.set("lang", lang);    // (when nothing could be stored)
  location.replace(u);
}

/** An HTML string's text, as a key: its spaces and line breaks run together. */
const flat = (s) => s.trim().replace(/\s+/g, " ");

/**
 * The page's own HTML: an element marked data-i18n has its text looked up; data-i18n-html, its HTML (the key is
 * its inner HTML, spaces run together, links and all); data-i18n-attr="aria-label,title", those attributes.
 */
export function translateStatic(root = document) {
  if (!FR) return;
  for (const el of root.querySelectorAll("[data-i18n]")) el.textContent = t(flat(el.textContent));
  for (const el of root.querySelectorAll("[data-i18n-html]")) el.innerHTML = t(flat(el.innerHTML));
  for (const el of root.querySelectorAll("[data-i18n-attr]")) {
    for (const a of el.dataset.i18nAttr.split(",").map((x) => x.trim())) {
      const v = el.getAttribute(a);
      if (v) el.setAttribute(a, t(v));
    }
  }
}

/**
 * The map's data in the page's language, in place: the atlas's title, its places, areas, rivers, roads, portals and
 * journeys. (Ids are untouched; the code never matches on a label.) Each place keeps its English name among its
 * other names (the place card shows "also called …").
 */
export function translateMeta(meta) {
  if (!FR || !meta || meta.__lang === LANG) return meta;
  meta.__lang = LANG;
  for (const k of ["label", "subtitle", "age", "era"]) if (typeof meta[k] === "string") meta[k] = tName(meta[k]);
  for (const p of meta.places || []) {
    if (p.label) {
      const fr = tName(p.label);
      if (fr !== p.label) p.names = [...new Set([fr, ...(p.names || [p.label])])];
      p.label = fr;
    }
  }
  for (const a of meta.areas || []) if (a.label) a.label = tName(a.label);
  for (const r of [...(meta.rivers || []), ...(meta.roads || [])]) if (r.name) r.name = tName(r.name);
  for (const p of meta.portals || []) if (p.label) p.label = tName(p.label);
  for (const j of meta.journeys || []) {
    if (j.title) j.title = tName(j.title);
    if (j.subtitle) j.subtitle = tText(j.subtitle);
    for (const s of j.stops || []) if (s.caption) s.caption = tText(s.caption);
  }
  return meta;
}
