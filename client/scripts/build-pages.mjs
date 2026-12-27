// The website's own pages, for readers and for search engines: the 3D map is a canvas with almost no text, so these
// plain pages say what Ardacarta is and what is on each map. Called by stage-site.mjs once site/ holds the maps' data.
//
//   /                         the home page (English)       /fr/                       (French)
//   /middle-earth/            Middle-earth itself           /fr/terre-du-milieu/
//   /stories/                 the stories, and a year of days   /fr/recits/
//   /maps/<atlas>/            a page about each map         /fr/cartes/<slug>/
//   /earth                    the film (earth.html)         /fr/terre                  (its French twin, written here)
//   /sitemap.xml, /robots.txt, /_redirects, and the pages' stylesheet, fonts and pictures in /pages/
//
// The words are in pages/content.mjs; the places, journeys and dates come from site/atlas/<atlas>/<date>/meta.json,
// their French names from src/i18n/. The pictures (pages/img/, named in content.mjs's PICTURES and FILM) are taken
// from the map by scripts/shoot-pages.mjs.
import { copyFileSync, existsSync, mkdirSync, readFileSync, readdirSync, writeFileSync, appendFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { MAPS, HUB, STORIES, WORDS, GROUP_OF, EN_SUMMARIES, SITE, PICTURES, FILM } from "../pages/content.mjs";
import { slugOf } from "../src/atlas/story-slug.js";
import { extraJourneys } from "../src/atlas/more-journeys.js";
import { CALENDAR } from "../src/atlas/play/calendar.js";

const root = dirname(dirname(fileURLToPath(import.meta.url)));
const json = (p) => JSON.parse(readFileSync(p, "utf8"));
const FR_NAMES = json(join(root, "src/i18n/fr-names.json"));
const FR_TEXT = json(join(root, "src/i18n/fr-text.json"));
const FR_SUMMARIES = json(join(root, "src/i18n/fr-summaries.json"));
const LANGS = ["en", "fr"];

const esc = (s) => String(s ?? "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
/** A page's heading: "Middle-earth" never broken at its hyphen, on a phone. */
const title = (s) => esc(s).replace(/Middle-earth/g, '<span class="whole">$&</span>');
const name = (s, lang) => (lang === "fr" ? FR_NAMES[s] ?? s : s);
const text = (s, lang) => (lang === "fr" ? FR_TEXT[s] ?? FR_NAMES[s] ?? s : s);
const colon = (lang) => (lang === "fr" ? " : " : ": ");
const summary = (tg, lang) => (tg ? (lang === "fr" ? FR_SUMMARIES[tg] : EN_SUMMARIES[tg]) : null);
const AGES = {
  en: { YT: "Years of the Trees", FA: "First Age", SA: "Second Age", TA: "Third Age" },
  fr: { YT: "Années des Arbres", FA: "Premier Âge", SA: "Deuxième Âge", TA: "Troisième Âge" },
};
/** "TA 2941" -> "Third Age 2941" (the Years of the Trees: "Year of the Trees 1490"). */
function when(w, lang) {
  const [age, year] = w.split(" ");
  if (!year) return null;
  if (age === "YT") return lang === "fr" ? `An ${year} des Arbres` : `Year of the Trees ${year}`;
  return `${AGES[lang][age] ?? age} ${year}`;
}
/** The 3D map's address: an atlas, a date, a place or a story (`story`: ["journey" | "battle" | "realms", its short
 * name], as share.js writes them; `stop`: from 1), or any other thing the map can be asked for, in a language.
 * What to open goes after "#", not "?": a search engine drops what follows "#", so these two thousand links are all
 * links to the one page /atlas, and none is fetched as a page of its own. atlas.html reads "#" as it reads "?". */
function mapUrl(atlas, lang, { slug, place, story, stop, ask } = {}) {
  const q = new URLSearchParams({ atlas });
  if (slug) q.set("when", slug);
  if (place) q.set("place", place.replace(/^place\//, ""));
  if (story) q.set(story[0], story[1]);
  if (stop) q.set("stop", stop);
  for (const [k, v] of Object.entries(ask || {})) q.set(k, v);
  q.set("lang", lang);
  return esc(`/atlas#${q}`);   // (ready for an href: & as &amp;)
}
/** A picture's address: a map whole (in a language), or a close-up or the film's still (by its file name). */
const pic = (file, small) => `/pages/img/${file}${small ? "-small" : ""}.jpg`;
const img = (atlas, lang, small) => pic(PICTURES[atlas][lang].file, small);
const altOf = (atlas, lang) => PICTURES[atlas][lang].alt;
/** Every picture a page shows, for the sitemap: path -> [address]. */
const shown = new Map();
const show = (path, ...srcs) => shown.set(path, [...new Set([...(shown.get(path) || []), ...srcs])]);

// ------------------------------------------------------------------ the maps' data
/** Each map's dates, places (all its dates together), featured places and journeys. */
function readMap(site, atlas) {
  const index = json(join(site, "atlas", atlas, "index.json"));
  const dates = index.dates.map((d) => ({ ...d, meta: json(join(site, "atlas", atlas, d.slug, "meta.json")) }));
  // (the default date first: a place in several dates is linked to the one the map opens on)
  const order = [...dates].sort((a, b) => (b.when === index.default) - (a.when === index.default));
  const places = new Map(), areas = new Set(), named = new Map(), journeys = new Map(), battles = new Map(), realms = new Map(), featured = new Map();
  for (const d of order) {
    extraJourneys(d.meta);                           // (the journeys the map itself adds, and its edits)
    for (const p of d.meta.places) {
      if (!places.has(p.id)) places.set(p.id, { ...p, slug: d.slug });
      const tg = p.links?.tolkien_gateway;
      if (p.featured && !featured.has(tg ?? p.id)) featured.set(tg ?? p.id, { ...p, slug: d.slug });
    }
    for (const a of d.meta.areas || []) { areas.add(a.id); named.set(a.id, a.label); }
    for (const p of d.meta.places) named.set(p.id, p.label);
    for (const j of d.meta.journeys || []) if (!journeys.has(j.id)) journeys.set(j.id, { ...j, slug: d.slug });
    for (const b of d.meta.battles || []) if (!battles.has(b.id)) battles.set(b.id, { ...b, slug: d.slug });
    for (const s of d.meta.history?.stories || []) if (!realms.has(slugOf(s))) realms.set(slugOf(s), { ...s, slug: d.slug });
  }
  // (featured places in the order of the data, which runs west to east within each sheet)
  return { index, dates, named, places: [...places.values()], areas: areas.size, journeys: [...journeys.values()], battles: [...battles.values()], realms: [...realms.values()], featured: [...featured.values()] };
}

// ------------------------------------------------------------------ page parts
function head({ lang, title, description, path, alt, image, jsonld }) {
  const W = WORDS[lang], url = SITE + path;
  return `<!doctype html>
<html lang="${lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>${esc(title)}</title>
<meta name="description" content="${esc(description)}">
<meta name="robots" content="max-image-preview:large">
<link rel="canonical" href="${url}">
<link rel="alternate" hreflang="${lang}" href="${url}">
<link rel="alternate" hreflang="${W.other}" href="${SITE + alt}">
<link rel="alternate" hreflang="x-default" href="${SITE + (lang === "en" ? path : alt)}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Ardacarta">
<meta property="og:title" content="${esc(title)}">
<meta property="og:description" content="${esc(description)}">
<meta property="og:url" content="${url}">
<meta property="og:image" content="${SITE + image}">
<meta property="og:image:width" content="1600">
<meta property="og:image:height" content="900">
<meta property="og:locale" content="${W.locale}">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/pages/favicon.svg" type="image/svg+xml">
<link rel="preload" href="/pages/fonts/cinzel-latin-600-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/pages/pages.css">
${path === "/" ? `<script>if (new URLSearchParams(location.search).has("region")) location.replace("/region.html" + location.search);</script>\n` : ""}<script type="application/ld+json">${JSON.stringify(jsonld).replace(/</g, "\\u003c")}</script>
</head>
<body>
`;
}

function header(lang, alt, current) {
  const W = WORDS[lang];
  const home = lang === "en" ? "/" : "/fr/";
  const links = `<a href="${HUB.path[lang]}"${current === "hub" ? ' aria-current="page"' : ""}>${esc(HUB[lang].nav)}</a><a href="${STORIES.path[lang]}"${current === "stories" ? ' aria-current="page"' : ""}>${esc(STORIES[lang].nav)}</a>` + MAPS.map((m) => `<a href="${m.path[lang]}"${m.atlas === current ? ' aria-current="page"' : ""}>${esc(m[lang].nav)}</a>`).join("")
    + `<a href="${FILM.path[lang]}">${esc(FILM[lang].nav)}</a>`;
  return `<header class="top">
  <a class="brand" href="${home}">Ardacarta</a>
  <nav class="maps-nav" aria-label="${esc(W.mapsHeading)}">${links}</nav>
  <a class="lang" href="${alt}" hreflang="${W.other}" lang="${W.other}">${W.otherName}</a>
</header>
`;
}

function footer(lang) {
  const W = WORDS[lang];
  return `<footer class="foot">
  <p>${esc(W.footer)}</p>
  <p><a href="https://github.com/Morgorth/ardacarta/blob/main/NOTICE.md" rel="noopener">${esc(W.notice)}</a> · <a href="https://github.com/Morgorth/ardacarta" rel="noopener">${esc(W.source)}</a></p>
</footer>
</body>
</html>
`;
}

/** A map's stories, each a link that opens the 3D map on it: { journeys, battles, realms }, each a list or "". */
function stories(lang, atlas, data) {
  const W = WORDS[lang], L = (o) => (typeof o === "string" ? o : o?.[lang] ?? o?.en ?? "");
  const li = (kind, s, title, sub, n) => `<li><a href="${mapUrl(atlas, lang, { slug: s.slug, story: [kind, slugOf(s)] })}" rel="nofollow">${esc(title)}</a>${sub ? `${colon(lang)}${esc(sub)}` : ""} <span class="small">(${esc(n)})</span></li>`;
  const ul = (list) => (list.length ? `<ul>${list.join("")}</ul>` : "");
  return {
    journeys: ul(data.journeys.map((j) => li("journey", j, name(j.title, lang), j.subtitle && text(j.subtitle, lang), W.stops(j.stops.length)))),
    battles: ul(data.battles.map((b) => li("battle", b, L(b.title), L(b.subtitle), W.moments(b.phases.length)))),
    realms: ul(data.realms.map((s) => li("realms", s, L(s.title), L(s.subtitle), W.moments(s.moments.length)))),
  };
}

const canDo = (lang) => `<section class="can-do">
  <h2>${esc(WORDS[lang].canDoHeading)}</h2>
  <ul>${WORDS[lang].canDo.map((s) => `<li>${esc(s)}</li>`).join("")}</ul>
</section>
`;

/** The "Arda and our Earth" film: its still, its words, a link. */
function film(lang, path) {
  const F = FILM[lang];
  show(path, pic(FILM.file));
  const href = FILM.path[lang];
  return `<section class="film">
  <a href="${href}"><img src="${pic(FILM.file, true)}" width="640" height="360" loading="lazy" alt="${esc(F.alt)}"></a>
  <div>
    <h2>${esc(F.heading)}</h2>
    <p>${esc(F.text)}</p>
    <p><a class="button" href="${href}">${esc(F.link)}</a></p>
  </div>
</section>
`;
}

const hero = (lang, atlas, alt, href, label, src = img(atlas, lang)) => `<figure class="hero">
  <a href="${href}"><img src="${src}" width="1600" height="900" alt="${esc(alt)}" fetchpriority="high"></a>
</figure>
<p class="cta"><a class="button" href="${href}">${esc(label)}</a></p>
`;

/** A map in a list of maps: its picture, its name, its words. */
function mapCard(lang, m, data) {
  const M = m[lang];
  return `<li class="map-card">
    <a href="${m.path[lang]}"><img src="${img(m.atlas, lang, true)}" width="640" height="360" loading="lazy" alt="${esc(altOf(m.atlas, lang))}"></a>
    <h3><a href="${m.path[lang]}">${esc(M.h1)}</a></h3>
    <p>${esc(M.tagline)}.</p>
    <p class="small">${esc(WORDS[lang].counts(data.places.length, data.areas))}</p>
  </li>`;
}

// ------------------------------------------------------------------ the page about Middle-earth
function hubPage(lang, maps) {
  const W = WORDS[lang], M = HUB[lang], path = HUB.path[lang], alt = HUB.path[W.other], P = HUB.picture[lang], home = lang === "en" ? "/" : "/fr/";
  const byAtlas = Object.fromEntries(MAPS.map((m) => [m.atlas, m]));
  const main = maps[HUB.atlas], open = mapUrl(HUB.atlas, lang, { slug: HUB.slug });
  const closeups = PICTURES[HUB.atlas].closeups;
  show(path, pic(P.file), ...HUB.ages.map((a) => img(a, lang)), ...closeups.map((c) => pic(c.file)));
  const image = { "@type": "ImageObject", url: SITE + pic(P.file), width: 1600, height: 900, caption: P.alt };
  const jsonld = { "@context": "https://schema.org", "@graph": [
    { "@type": "WebPage", "@id": SITE + path, url: SITE + path, name: `${M.title} · Ardacarta`, description: M.description, inLanguage: lang,
      isPartOf: { "@type": "WebSite", name: "Ardacarta", url: SITE + home }, primaryImageOfPage: image,
      mainEntity: { "@type": "Map", name: M.h1, description: M.tagline, url: SITE + path, image: image.url, isAccessibleForFree: true, inLanguage: lang,
        about: { "@type": "Place", name: M.nav, sameAs: "https://en.wikipedia.org/wiki/Middle-earth" } } },
    { "@type": "BreadcrumbList", itemListElement: [
      { "@type": "ListItem", position: 1, name: "Ardacarta", item: SITE + home },
      { "@type": "ListItem", position: 2, name: M.h1, item: SITE + path },
    ] },
  ] };
  const lands = M.lands.map(([h, words], i) => {
    const p = main.places.find((q) => q.id === `place/${HUB.lands[i]}`);
    if (!p) throw new Error(`no place/${HUB.lands[i]} on ${HUB.atlas} (content.mjs, HUB.lands)`);
    return `<li class="place">
    <h3>${esc(h)}</h3>
    <p>${esc(words)}</p>
    <p class="small"><a href="${mapUrl(HUB.atlas, lang, { slug: HUB.slug, place: p.id })}" rel="nofollow">${esc(name(p.label, lang))} ▸</a></p>
  </li>`;
  }).join("\n  ");
  const tales = HUB.stories.map((a) => {
    const s = stories(lang, a, maps[a]), m = byAtlas[a];
    return `<h3><a href="${m.path[lang]}">${esc(m[lang].nav)}</a></h3>\n  ${s.journeys}${s.battles}${s.realms}`;
  }).join("\n  ");
  const pictures = closeups.map((c) => `<li><figure>
    <a href="${mapUrl(HUB.atlas, lang, { slug: HUB.slug, place: c.place })}" rel="nofollow"><img src="${pic(c.file, true)}" width="640" height="360" loading="lazy" alt="${esc(c[lang].alt)}"></a>
    <figcaption>${esc(c[lang].caption)}</figcaption>
  </figure></li>`).join("\n  ");
  const filmLink = `<a href="${FILM.path[lang]}">${esc(FILM[lang].heading)}</a>`;
  return head({ lang, title: `${M.title} · Ardacarta`, description: M.description, path, alt, image: pic(P.file), jsonld })
    + header(lang, alt, "hub")
    + `<main>
<div class="intro">
  <h1>${title(M.h1)}</h1>
  <p class="lead">${esc(M.tagline)}</p>
</div>
${hero(lang, HUB.atlas, P.alt, open, W.open, pic(P.file))}
${M.intro.map((p) => `<p>${esc(p)}</p>`).join("\n")}
<section>
  <h2>${esc(M.landsHeading)}</h2>
  <ul class="places">
  ${lands}
  </ul>
</section>
<section>
  <h2>${esc(M.agesHeading)}</h2>
  <p>${esc(M.agesIntro)}</p>
  <ul class="map-cards">
  ${HUB.ages.map((a) => mapCard(lang, byAtlas[a], maps[a])).join("\n  ")}
  </ul>
</section>
<section class="tales">
  <h2>${esc(M.storiesHeading)}</h2>
  <p>${esc(M.storiesIntro)}</p>
  ${tales}
  <p>${esc(M.storiesLine[0])}<a href="${STORIES.path[lang]}">${esc(M.storiesLine[1])}</a>${esc(M.storiesLine[2])}</p>
</section>
<section>
  <h2>${esc(W.closeupsHeading)}</h2>
  <ul class="gallery">
  ${pictures}
  </ul>
</section>
${canDo(lang)}<section class="faq">
  <h2>${esc(M.questionsHeading)}</h2>
  ${M.questions.map(([q, a]) => `<h3>${esc(q)}</h3>\n  <p>${esc(a)}</p>`).join("\n  ")}
  <p>${esc(M.earth[0])}${filmLink}${esc(M.earth[1])}</p>
</section>
<p class="cta"><a class="button" href="${open}">${esc(W.open)}</a></p>
</main>
` + footer(lang);
}

// ------------------------------------------------------------------ the page of the stories
const DAY = (lang, m, d) => new Intl.DateTimeFormat(lang === "fr" ? "fr-FR" : "en-GB", { day: "numeric", month: "long" }).format(new Date(2024, m - 1, d));
function storiesPage(lang, maps) {
  const W = WORDS[lang], M = STORIES[lang], path = STORIES.path[lang], alt = STORIES.path[W.other], P = STORIES.picture, home = lang === "en" ? "/" : "/fr/";
  const L = (o) => (typeof o === "string" ? o : o?.[lang] ?? o?.en ?? "");
  const open = (kind, [atlas, slug, story, stop]) => mapUrl(atlas, lang, { slug, story: [kind, story], stop });
  show(path, pic(P.file), ...STORIES.pictures.map((c) => pic(c.file)));
  /** A story: its name, its words, and its stops in order, each a way in. */
  const tale = (kind, atlas, s, title, sub, stops) => `<li class="tale" id="${slugOf(s)}">
    <h3><a href="${mapUrl(atlas, lang, { slug: s.slug, story: [kind, slugOf(s)] })}" rel="nofollow">${esc(title)}</a></h3>
    ${sub ? `<p>${esc(sub)}</p>` : ""}
    <ol class="stops">${stops.map((n, i) => `<li><a href="${mapUrl(atlas, lang, { slug: s.slug, story: [kind, slugOf(s)], stop: i + 1 })}" rel="nofollow">${esc(n)}</a></li>`).join("")}</ol>
  </li>`;
  const names = [];
  const age = (atlas) => {
    const data = maps[atlas], stopName = (s) => (s.label ? text(s.label, lang) : name(data.named.get(s.place) ?? s.place, lang));
    const parts = [
      [W.journeys, data.journeys.map((j) => tale("journey", atlas, j, name(j.title, lang), j.subtitle && text(j.subtitle, lang), j.stops.map(stopName)))],
      [W.battles, data.battles.map((b) => tale("battle", atlas, b, L(b.title), L(b.subtitle), b.phases.map((p) => L(p.title))))],
      [W.realms, data.realms.map((r) => tale("realms", atlas, r, L(r.title), L(r.subtitle), r.moments.map((m) => L(m.title))))],
    ].filter(([, list]) => list.length);
    names.push(...data.journeys.map((j) => [atlas, "journey", j, name(j.title, lang)]), ...data.battles.map((b) => [atlas, "battle", b, L(b.title)]));
    return `<section>
  <h2>${esc(M.ages[atlas])}</h2>
  ${parts.map(([h, list]) => `<p class="kind">${esc(h)}</p>\n  <ul class="tale-list">${list.join("\n  ")}</ul>`).join("\n  ")}
</section>`;
  };
  const ages = STORIES.atlases.map(age).join("\n");
  const image = { "@type": "ImageObject", url: SITE + pic(P.file), width: 1600, height: 900, caption: P[lang] };
  const jsonld = { "@context": "https://schema.org", "@graph": [
    { "@type": "CollectionPage", "@id": SITE + path, url: SITE + path, name: `${M.title} · Ardacarta`, description: M.description, inLanguage: lang,
      isPartOf: { "@type": "WebSite", name: "Ardacarta", url: SITE + home }, primaryImageOfPage: image,
      mainEntity: { "@type": "ItemList", numberOfItems: names.length, itemListElement: names.map(([, , s, n], i) => ({ "@type": "ListItem", position: i + 1, name: n, url: `${SITE + path}#${slugOf(s)}` })) } },
    { "@type": "BreadcrumbList", itemListElement: [
      { "@type": "ListItem", position: 1, name: "Ardacarta", item: SITE + home },
      { "@type": "ListItem", position: 2, name: M.h1, item: SITE + path },
    ] },
  ] };
  const pictures = STORIES.pictures.map((c) => {
    const href = c.battle ? open("battle", c.battle) : open("journey", c.journey);
    return `<li><figure>
    <a href="${href}" rel="nofollow"><img src="${pic(c.file, true)}" width="640" height="360" loading="lazy" alt="${esc(c[lang].alt)}"></a>
    <figcaption><a href="${href}" rel="nofollow">${esc(c[lang].caption)}</a></figcaption>
  </figure></li>`;
  }).join("\n  ");
  const year = CALENDAR.map((e) => {
    const { stop, ...what } = e.open, [[kind, story]] = Object.entries(what), [h, words] = e[lang];
    const href = mapUrl(e.atlas, lang, { slug: e.when, stop, ...(kind === "place" ? { place: story } : { story: [kind, story] }) });
    return `<li><p class="day">${esc(DAY(lang, e.m, e.d))}${e.year ? ` <span>${esc(lang === "fr" ? `T.A. ${e.year}` : `TA ${e.year}`)}</span>` : ""}</p>
    <div><h3>${esc(h)}</h3><p>${esc(words)} <a href="${href}" rel="nofollow">${esc(M.show)} ▸</a></p></div></li>`;
  }).join("\n  ");
  const play = M.play.map(([ask, h, words]) => `<li class="place">
    <h3><a href="${mapUrl("third-age", lang, { slug: ask.kids ? "ta-2941" : "ta-3018", ask })}" rel="nofollow">${esc(h)}</a></h3>
    <p>${esc(words)}</p>
  </li>`).join("\n  ");
  const stars = mapUrl("third-age", lang, { slug: "ta-3018", ask: { stars: 1 } });
  return head({ lang, title: `${M.title} · Ardacarta`, description: M.description, path, alt, image: pic(P.file), jsonld })
    + header(lang, alt, "stories")
    + `<main>
<div class="intro">
  <h1>${title(M.h1)}</h1>
  <p class="lead">${esc(M.tagline)}</p>
</div>
${hero(lang, "third-age", P[lang], open("battle", P.battle), W.open, pic(P.file))}
${M.intro.map((p) => `<p>${esc(p)}</p>`).join("\n")}
<ul class="gallery">
  ${pictures}
</ul>
${ages}
<section>
  <h2>${esc(M.sky[0])}</h2>
  <p>${esc(M.sky[1])} <a href="${stars}" rel="nofollow">${esc(M.show)} ▸</a></p>
</section>
<section>
  <h2>${esc(M.playHeading)}</h2>
  <ul class="places">
  ${play}
  </ul>
</section>
<section>
  <h2>${esc(M.yearHeading)}</h2>
  <p>${esc(M.yearIntro)}</p>
  <ol class="year">
  ${year}
  </ol>
</section>
<section class="faq">
  <h2>${esc(M.questionsHeading)}</h2>
  ${M.questions.map(([q, a]) => `<h3>${esc(q)}</h3>\n  <p>${esc(a)}</p>`).join("\n  ")}
</section>
</main>
` + footer(lang);
}

// ------------------------------------------------------------------ the home page
function homePage(lang, maps) {
  const W = WORDS[lang], path = lang === "en" ? "/" : "/fr/", alt = lang === "en" ? "/fr/" : "/";
  const jsonld = { "@context": "https://schema.org", "@type": "WebSite", name: "Ardacarta", alternateName: ["Arda Carta", "ardacarta.com"], url: SITE + path, inLanguage: lang,
    description: W.homeDescription, image: SITE + img("third-age", lang), author: { "@type": "Person", name: "Nathan Rudman" },
    sameAs: ["https://github.com/Morgorth/ardacarta"] };
  const cards = MAPS.map((m) => mapCard(lang, m, maps[m.atlas])).join("\n  ");
  show(path, img("third-age", lang), ...MAPS.map((m) => img(m.atlas, lang)));
  const all = MAPS.find((m) => m.atlas === "all-ages").path[lang], [b4, word, after] = W.ardaLine, [h0, h1, h2] = W.hubLine, [s0, s1, s2] = W.storiesLine;
  const faq = W.faq.map(([q, a]) => `<h3>${esc(q)}</h3>\n  <p>${esc(a)}</p>`).join("\n  ");
  return head({ lang, title: W.homeTitle, description: W.homeDescription, path, alt, image: img("third-age", lang), jsonld })
    + header(lang, alt, null)
    + `<main>
<div class="intro">
  <h1>${esc(W.homeH1)}</h1>
  <p class="lead">${esc(W.homeLead)}</p>
</div>
${hero(lang, "third-age", altOf("third-age", lang), mapUrl("third-age", lang), W.open)}
${W.homeIntro.map((p) => `<p>${esc(p)}</p>`).join("\n")}
<p>${esc(h0)}<a href="${HUB.path[lang]}">${esc(h1)}</a>${esc(h2)}</p>
<p>${esc(s0)}<a href="${STORIES.path[lang]}">${esc(s1)}</a>${esc(s2)}</p>
<p>${esc(b4)}<a href="${all}">${esc(word)}</a>${esc(after)}</p>
<section>
  <h2>${esc(W.mapsHeading)}</h2>
  <ul class="map-cards">
  ${cards}
  </ul>
</section>
${film(lang, path)}${canDo(lang)}<section class="faq">
  <h2>${esc(W.faqHeading)}</h2>
  ${faq}
</section>
</main>
` + footer(lang);
}

// ------------------------------------------------------------------ a page about a map
function mapPage(lang, m, data) {
  const W = WORDS[lang], M = m[lang], other = W.other, path = m.path[lang], alt = m.path[other];
  const P = PICTURES[m.atlas];
  show(path, img(m.atlas, lang), ...P.closeups.map((c) => pic(c.file)));
  const jsonld = { "@context": "https://schema.org", "@graph": [
    { "@type": "WebPage", "@id": SITE + path, url: SITE + path, name: `${M.title} · Ardacarta`, description: M.description, inLanguage: lang,
      isPartOf: { "@type": "WebSite", name: "Ardacarta", url: SITE + (lang === "en" ? "/" : "/fr/") },
      primaryImageOfPage: { "@type": "ImageObject", url: SITE + img(m.atlas, lang), width: 1600, height: 900, caption: altOf(m.atlas, lang) },
      image: P.closeups.map((c) => ({ "@type": "ImageObject", url: SITE + pic(c.file), width: 1600, height: 900, caption: c[lang].alt })) },
    { "@type": "BreadcrumbList", itemListElement: [
      { "@type": "ListItem", position: 1, name: "Ardacarta", item: SITE + (lang === "en" ? "/" : "/fr/") },
      { "@type": "ListItem", position: 2, name: M.h1, item: SITE + path },
    ] },
  ] };
  const dates = data.dates.map((d) => {
    const w = when(d.when, lang);
    return `<li><a href="${mapUrl(m.atlas, lang, { slug: d.slug })}" rel="nofollow">${esc(name(d.era, lang))}</a>${w ? ` · ${esc(w)}` : ""}</li>`;
  }).join("");
  const told = stories(lang, m.atlas, data);
  const tales = [["journeys", W.journeys], ["battles", W.battles], ["realms", W.realms]].filter(([k]) => told[k])
    .map(([k, h]) => `<h3>${esc(h)}</h3>${told[k]}`).join("\n    ") || `<h3>${esc(W.journeys)}</h3><p>${esc(W.journeysNone)}</p>`;
  const featured = data.featured.map((p) => {
    const s = summary(p.links?.tolkien_gateway, lang);
    return `<li class="place">
    <h3>${esc(name(p.label, lang))}</h3>
    ${s ? `<p>${esc(s)}</p>` : ""}
    <p class="small"><a href="${mapUrl(m.atlas, lang, { slug: p.slug, place: p.id })}" rel="nofollow">${esc(W.seeOnMap)} ▸</a></p>
  </li>`;
  }).join("\n  ");
  const groups = Object.keys(W.groups).map((g) => {
    const list = data.places.filter((p) => (GROUP_OF[p.type] ?? "heights") === g)
      .map((p) => ({ p, n: name(p.label, lang) }))
      .sort((a, b) => a.n.replace(/^(the|les?|la|l')\s*/i, "").localeCompare(b.n.replace(/^(the|les?|la|l')\s*/i, ""), lang));
    if (!list.length) return "";
    return `<div class="group">
    <h3>${esc(W.groups[g])}</h3>
    <ul class="names">${list.map(({ p, n }) => `<li><a href="${mapUrl(m.atlas, lang, { slug: p.slug, place: p.id })}" rel="nofollow">${esc(n)}</a></li>`).join("")}</ul>
  </div>`;
  }).join("\n  ");
  const questions = (M.questions || []).map(([q, a]) => `<h2>${esc(q)}</h2>\n<p>${esc(a)}</p>`).join("\n");
  const closeups = P.closeups.map((c) => {
    const p = data.places.find((x) => x.id === `place/${c.place}`);
    const href = p ? mapUrl(m.atlas, lang, { slug: p.slug, place: p.id }) : mapUrl(m.atlas, lang);
    return `<li><figure>
    <a href="${href}" rel="nofollow"><img src="${pic(c.file, true)}" width="640" height="360" loading="lazy" alt="${esc(c[lang].alt)}"></a>
    <figcaption><a href="${href}" rel="nofollow">${esc(c[lang].caption)}</a></figcaption>
  </figure></li>`;
  }).join("\n  ");
  const others = `<li><a href="${HUB.path[lang]}">${esc(HUB[lang].h1)}</a>${colon(lang)}${esc(HUB[lang].tagline)}.</li><li><a href="${STORIES.path[lang]}">${esc(STORIES[lang].h1)}</a>${colon(lang)}${esc(STORIES[lang].tagline)}.</li>` + MAPS.filter((o) => o !== m).map((o) => `<li><a href="${o.path[lang]}">${esc(o[lang].h1)}</a>: ${esc(o[lang].tagline)}.</li>`).join("");
  const open = mapUrl(m.atlas, lang);
  return head({ lang, title: `${M.title} · Ardacarta`, description: M.description, path, alt, image: img(m.atlas, lang), jsonld })
    + header(lang, alt, m.atlas)
    + `<main>
<div class="intro">
  <h1>${title(M.heading ?? M.h1)}</h1>
  <p class="lead">${esc(M.tagline)}</p>
</div>
${hero(lang, m.atlas, altOf(m.atlas, lang), open, W.openThis)}
${M.intro.map((p) => `<p>${esc(p)}</p>`).join("\n")}
<p class="small">${esc(M.books)}</p>
${questions ? `<section class="questions">\n${questions}\n</section>\n` : ""}
<section class="on-map">
  <h2>${esc(W.onThisMap)}</h2>
  <p>${esc(W.counts(data.places.length, data.areas))}</p>
  <div class="cols">
    <div><h3>${esc(W.dates)}</h3><ul>${dates}</ul></div>
    <div>${tales}</div>
  </div>
</section>
${data.featured.length ? `<section>
  <h2>${esc(W.featuredHeading)}</h2>
  <ul class="places">
  ${featured}
  </ul>
</section>
` : ""}${closeups ? `<section>
  <h2>${esc(W.closeupsHeading)}</h2>
  <ul class="gallery">
  ${closeups}
  </ul>
</section>
` : ""}${canDo(lang)}<section class="all-places">
  <h2>${esc(W.allPlacesHeading)}</h2>
  <p class="small">${esc(W.allPlacesNote)}</p>
  ${groups}
</section>
${m.atlas === "all-ages" ? film(lang, path) : ""}<section>
  <h2>${esc(W.otherMaps)}</h2>
  <ul>${others}</ul>
</section>
<p class="cta"><a class="button" href="${open}">${esc(W.openThis)}</a></p>
</main>
` + footer(lang);
}

// ------------------------------------------------------------------ the film's page, in each language
/** earth.html as the client's build left it becomes the English page (/earth) and its French twin (/fr/terre): each
 * with its own title, description and address, each naming the other, and the twin with its words in French already
 * in the HTML (earth.html carries them in data-fr; the page's script sets them too, for a French reader of /earth). */
function filmPages(site) {
  const src = join(site, "earth.html");
  if (!existsSync(src)) { console.log("pages: no earth.html in the site, the film's pages are not written"); return false; }
  const built = readFileSync(src, "utf8");
  const one = (html, re, to) => { if (!re.test(html)) throw new Error(`earth.html: nothing matches ${re}`); return html.replace(re, () => to); };
  for (const lang of LANGS) {
    const F = FILM[lang], url = SITE + FILM.path[lang], home = lang === "en" ? "/" : "/fr/", name = `${F.title} · Ardacarta`;
    const jsonld = { "@context": "https://schema.org", "@graph": [
      { "@type": "WebPage", "@id": url, url, name, description: F.description, inLanguage: lang,
        isPartOf: { "@type": "WebSite", name: "Ardacarta", url: SITE + home },
        primaryImageOfPage: { "@type": "ImageObject", url: SITE + pic(FILM.file), width: 1600, height: 900, caption: F.alt } },
      { "@type": "BreadcrumbList", itemListElement: [
        { "@type": "ListItem", position: 1, name: "Ardacarta", item: SITE + home },
        { "@type": "ListItem", position: 2, name: F.heading, item: url },
      ] },
    ] };
    let html = built;
    html = one(html, /<title>[^<]*<\/title>/, `<title>${esc(name)}</title>`);
    html = one(html, /<meta name="description" content="[^"]*">/, `<meta name="description" content="${esc(F.description)}">`);
    html = one(html, /<meta property="og:title" content="[^"]*">/, `<meta property="og:title" content="${esc(name)}">`);
    html = one(html, /<meta property="og:description" content="[^"]*">/, `<meta property="og:description" content="${esc(F.description)}">`);
    html = one(html, /<meta property="og:url" content="[^"]*">/, `<meta property="og:url" content="${url}">`);
    html = one(html, /<link rel="canonical" href="[^"]*">/, `<link rel="canonical" href="${url}">
  <link rel="alternate" hreflang="en" href="${SITE + FILM.path.en}">
  <link rel="alternate" hreflang="fr" href="${SITE + FILM.path.fr}">
  <link rel="alternate" hreflang="x-default" href="${SITE + FILM.path.en}">
  <script type="application/ld+json">${JSON.stringify(jsonld).replace(/</g, "\\u003c")}</script>`);
    html = html.replace(/href="\/atlas\.html"/g, 'href="/atlas"');                  // (its address on the site: no redirect on the way)
    if (lang === "fr") {
      html = one(html, /<html lang="en">/, '<html lang="fr" data-lang="fr">');     // (data-lang: i18n.js shows this page in French whatever the browser)
      html = html.replace(/(<[^>]*\bdata-fr="([^"]*)"[^>]*>)[^<]*/g, "$1$2");        // (each element's own French, already escaped in its attribute)
    }
    const out = join(site, `${FILM.path[lang].slice(1)}.html`);
    mkdirSync(dirname(out), { recursive: true });
    writeFileSync(out, html);
  }
  return true;
}

// ------------------------------------------------------------------ write them out
export function buildPages(site) {
  const maps = Object.fromEntries(MAPS.map((m) => [m.atlas, readMap(site, m.atlas)]));
  const write = (path, html) => {
    const dir = join(site, path);
    mkdirSync(dir, { recursive: true });
    writeFileSync(join(dir, "index.html"), html);
  };
  const urls = [];
  for (const lang of LANGS) {
    write(lang === "en" ? "" : "fr", homePage(lang, maps));
    urls.push([lang === "en" ? "/" : "/fr/", lang === "en" ? "/fr/" : "/"]);
    write(HUB.path[lang], hubPage(lang, maps));
    urls.push([HUB.path[lang], HUB.path[WORDS[lang].other]]);
    write(STORIES.path[lang], storiesPage(lang, maps));
    urls.push([STORIES.path[lang], STORIES.path[WORDS[lang].other]]);
    for (const m of MAPS) {
      write(m.path[lang], mapPage(lang, m, maps[m.atlas]));
      urls.push([m.path[lang], m.path[WORDS[lang].other]]);
    }
  }

  const film = filmPages(site);

  // the stylesheet, the fonts, the pictures
  const pages = join(site, "pages");
  mkdirSync(join(pages, "fonts"), { recursive: true });
  mkdirSync(join(pages, "img"), { recursive: true });
  for (const f of ["pages.css", "favicon.svg"]) copyFileSync(join(root, "pages", f), join(pages, f));
  copyFileSync(join(root, "pages", "favicon.ico"), join(site, "favicon.ico"));       // (asked for by name by some crawlers and browsers)
  const fonts = { cinzel: ["cinzel-latin-600-normal.woff2"], "im-fell-english": ["im-fell-english-latin-400-italic.woff2"] };
  for (const [pkg, files] of Object.entries(fonts)) for (const f of files) copyFileSync(join(root, "node_modules/@fontsource", pkg, "files", f), join(pages, "fonts", f));
  const imgs = join(root, "pages", "img");
  for (const f of readdirSync(imgs)) copyFileSync(join(imgs, f), join(pages, "img", f));
  for (const m of MAPS) for (const lang of LANGS) for (const small of [false, true]) {
    if (!existsSync(join(site, img(m.atlas, lang, small)))) throw new Error(`missing picture ${img(m.atlas, lang, small)}: run scripts/shoot-pages.mjs`);
  }
  for (const file of [FILM.file, ...LANGS.map((l) => HUB.picture[l].file), STORIES.picture.file, ...STORIES.pictures.map((c) => c.file), ...MAPS.flatMap((m) => PICTURES[m.atlas].closeups.map((c) => c.file))]) for (const small of [false, true]) {
    if (!existsSync(join(site, pic(file, small)))) throw new Error(`missing picture ${pic(file, small)}: run scripts/shoot-pages.mjs`);
  }

  // what search engines read: every page, with its other language
  const today = new Date().toISOString().slice(0, 10);
  for (const lang of LANGS) show(FILM.path[lang], pic(FILM.file));
  const pictures = (path) => (shown.get(path) || []).map((src) => `\n  <image:image><image:loc>${SITE}${src}</image:loc></image:image>`).join("");
  writeFileSync(join(site, "sitemap.xml"), `<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">
${urls.map(([p, a]) => {
  const en = p.startsWith("/fr/") ? a : p, fr = p.startsWith("/fr/") ? p : a;
  return `<url><loc>${SITE}${p}</loc><lastmod>${today}</lastmod>
  <xhtml:link rel="alternate" hreflang="en" href="${SITE}${en}"/><xhtml:link rel="alternate" hreflang="fr" href="${SITE}${fr}"/><xhtml:link rel="alternate" hreflang="x-default" href="${SITE}${en}"/>${pictures(p)}</url>`;
}).join("\n")}
${(film ? LANGS : []).map((lang) => `<url><loc>${SITE}${FILM.path[lang]}</loc><lastmod>${today}</lastmod>
  <xhtml:link rel="alternate" hreflang="en" href="${SITE}${FILM.path.en}"/><xhtml:link rel="alternate" hreflang="fr" href="${SITE}${FILM.path.fr}"/><xhtml:link rel="alternate" hreflang="x-default" href="${SITE}${FILM.path.en}"/>${pictures(FILM.path[lang])}</url>`).join("\n")}
</urlset>
`);
  // (the map's data files are not pages: no need to crawl them)
  writeFileSync(join(site, "robots.txt"), `User-agent: *
Disallow: /atlas/
Disallow: /regions/
Disallow: /assets/models/

Sitemap: ${SITE}/sitemap.xml
`);
  // The maps' pictures had other names until 20 December 2026 (<atlas>-<lang>.jpg): search engines and shared links
  // still ask for those, so each old address leads to the picture's new one.
  writeFileSync(join(site, "_redirects"), MAPS.flatMap((m) => LANGS.flatMap((lang) => [false, true].map((small) =>
    `/pages/img/${m.atlas}-${lang}${small ? "-small" : ""}.jpg ${img(m.atlas, lang, small)} 301`))).join("\n") + "\n");
  // The same site answers at ardacarta.pages.dev: only ardacarta.com is to be listed. The pages' pictures and fonts
  // may be kept a day (their names do not change when they do).
  appendFileSync(join(site, "_headers"), [
    "https://:project.pages.dev/*", "  X-Robots-Tag: noindex",
    "/pages/*", "  Cache-Control: public, max-age=86400", ""].join("\n"));
  console.log(`pages: ${urls.length} written (home, Middle-earth, the stories and ${MAPS.length} maps, in ${LANGS.join(" and ")})`);
}
