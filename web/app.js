// Ardacarta viewer (v0). Reads what `python -m pipeline.build --all` writes to /build.
// Serve the repository root (e.g. `python -m http.server`) and open /web/.
import * as maplibregl from "https://unpkg.com/maplibre-gl@6.20.0/dist/maplibre-gl.mjs";

const R = 6378137;
const MI = 1609.344;
const HOBBITON_XY = [-300000, 1000000]; // Arda Grid metres, see data/reference/crs.json
const TG = "https://tolkiengateway.net";

// Where each age opens, in miles from Hobbiton (x east, y north) and zoom.
const AGE_VIEW = {
  beleriand: { at: [-470, 210], zoom: 4.4, blurb: "Beleriand" },
  numenor: { at: [-850, -200], zoom: 3.3, blurb: "Númenor" },
  "middle-earth": { at: [380, -260], zoom: 3.9, blurb: "Middle-earth" },
};
const MAJOR_TYPES = ["realm", "city", "fortress", "delving", "haven", "peak", "forest", "water", "range"];
const TYPE_COLOR = {
  realm: "#7a4b1c", city: "#8b1e1e", town: "#a0522d", village: "#b5763a", dwelling: "#b5763a",
  fortress: "#3b3b3b", delving: "#5a4a8a", haven: "#1f5f8b", ruin: "#7d7468", peak: "#4d4d4d",
  pass: "#6d6d6d", crossing: "#2f6f6f", forest: "#2f5f2a", water: "#1f5f8b", landmark: "#6b4f2a",
  battlefield: "#8b1e1e", range: "#4d4d4d", river: "#1f5f8b",
};

const lngLat = ([xMi, yMi]) => {
  const x = HOBBITON_XY[0] + xMi * MI, y = HOBBITON_XY[1] + yMi * MI;
  return [(x / R) * 180 / Math.PI, (2 * Math.atan(Math.exp(y / R)) - Math.PI / 2) * 180 / Math.PI];
};
// Absolute URL, keeping MapLibre's {z}/{x}/{y} placeholders un-encoded.
const abs = (p) => new URL(p, location.href).href.replace(/%7B/g, "{").replace(/%7D/g, "}");
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

const [index, biomes, placeTypes] = await Promise.all([
  fetch("../build/index.json").then((r) => r.json()),
  fetch("../data/reference/biomes.json").then((r) => r.json()),
  fetch("../data/reference/place-types.json").then((r) => r.json()),
]);
const typeLabel = Object.fromEntries(placeTypes.place_types.map((t) => [t.id, t.label]));

const map = new maplibregl.Map({
  container: "map",
  style: {
    version: 8,
    glyphs: "https://demotiles.maplibre.org/font/{fontstack}/{range}.pbf",
    sources: {},
    layers: [{ id: "bg", type: "background", paint: { "background-color": "#1d3a4a" } }],
  },
  center: lngLat(AGE_VIEW["middle-earth"].at),
  zoom: 3.9,
  minZoom: 3,
  maxZoom: 11,
  pitch: 50,
  maxPitch: 80,
  attributionControl: false,
  renderWorldCopies: false,
});
map.addControl(new maplibregl.NavigationControl({ visualizePitch: true }), "bottom-right");
map.addControl(new maplibregl.ScaleControl({ unit: "imperial" }), "bottom-left");
await new Promise((res) => map.on("load", res));

let current = null;
let layerMode = "natural";
let threeD = true;

function clearSnapshot() {
  map.setTerrain(null);
  for (const id of ["places-dot", "places-featured", "places-major", "places-minor", "natural", "biome"]) {
    if (map.getLayer(id)) map.removeLayer(id);
  }
  for (const id of ["places", "natural", "biome", "dem"]) if (map.getSource(id)) map.removeSource(id);
}

function showSnapshot(snap, fly = true) {
  clearSnapshot();
  current = snap;
  const base = `../build/${snap.slug}/tiles`;
  const common = { tileSize: 256, minzoom: snap.minzoom, maxzoom: snap.maxzoom, bounds: snap.bounds };
  map.addSource("dem", { type: "raster-dem", encoding: "terrarium", tiles: [abs(`${base}/terrain/{z}/{x}/{y}.png`)], ...common });
  map.addSource("natural", { type: "raster", tiles: [abs(`${base}/natural/{z}/{x}/{y}.jpg`)], ...common });
  map.addSource("biome", { type: "raster", tiles: [abs(`${base}/biome/{z}/{x}/{y}.jpg`)], ...common });
  map.addLayer({ id: "natural", type: "raster", source: "natural", layout: { visibility: layerMode === "natural" ? "visible" : "none" } });
  map.addLayer({ id: "biome", type: "raster", source: "biome", layout: { visibility: layerMode === "biome" ? "visible" : "none" } });
  map.addSource("places", { type: "geojson", data: abs(`../build/${snap.slug}/places.geojson`) });

  const label = (id, filter, minzoom, size) => map.addLayer({
    id, type: "symbol", source: "places", minzoom, filter,
    layout: {
      "text-field": ["get", "label"], "text-font": ["Open Sans Semibold"], "text-size": size,
      "text-offset": [0, 0.9], "text-anchor": "top", "text-optional": false, "symbol-sort-key": ["case", ["get", "featured"], 0, 1],
    },
    paint: { "text-color": "#2b2418", "text-halo-color": "rgba(246,239,221,0.92)", "text-halo-width": 1.6 },
  });
  map.addLayer({
    id: "places-dot", type: "circle", source: "places",
    filter: ["any", ["==", ["get", "featured"], true], [">=", ["zoom"], 5]],
    paint: {
      "circle-radius": ["interpolate", ["linear"], ["zoom"], 3, ["case", ["get", "featured"], 4.5, 2.5], 8, 7],
      "circle-color": ["match", ["get", "type"], ...Object.entries(TYPE_COLOR).flat(), "#555"],
      "circle-stroke-color": "#fff", "circle-stroke-width": 1.5,
    },
  });
  label("places-featured", ["==", ["get", "featured"], true], 3, ["interpolate", ["linear"], ["zoom"], 3, 13, 8, 18]);
  label("places-major", ["all", ["!=", ["get", "featured"], true], ["in", ["get", "type"], ["literal", MAJOR_TYPES]]], 4.8, 13);
  label("places-minor", ["all", ["!=", ["get", "featured"], true], ["!", ["in", ["get", "type"], ["literal", MAJOR_TYPES]]]], 5.8, 12);

  if (threeD) map.setTerrain({ source: "dem", exaggeration: 2.2 });
  document.querySelectorAll(".age").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.slug === snap.slug)));
  const v = AGE_VIEW[snap.epoch.id];
  if (fly && v) map.flyTo({ center: lngLat(v.at), zoom: v.zoom, pitch: threeD ? 50 : 0, duration: 2200, essential: true });
  closePanel();
}

// ---------------------------------------------------------------- age buttons
const ages = document.getElementById("ages");
for (const snap of index.snapshots) {
  const b = document.createElement("button");
  b.className = "age";
  b.dataset.slug = snap.slug;
  b.innerHTML = `${esc(snap.epoch.label.split(":")[0])}<small>${esc(snap.epoch.label.split(":")[1] || "")} · ${esc(snap.when)}</small>`;
  b.title = snap.epoch.summary;
  b.onclick = () => showSnapshot(snap);
  ages.append(b);
}

// --------------------------------------------------------------------- tools
const btnLayer = document.getElementById("btn-layer");
btnLayer.onclick = () => {
  layerMode = layerMode === "natural" ? "biome" : "natural";
  map.setLayoutProperty("natural", "visibility", layerMode === "natural" ? "visible" : "none");
  map.setLayoutProperty("biome", "visibility", layerMode === "biome" ? "visible" : "none");
  btnLayer.setAttribute("aria-pressed", String(layerMode === "biome"));
  document.getElementById("legend").hidden = layerMode !== "biome";
};
const btn3d = document.getElementById("btn-3d");
btn3d.onclick = () => {
  threeD = !threeD;
  btn3d.setAttribute("aria-pressed", String(threeD));
  map.setTerrain(threeD ? { source: "dem", exaggeration: 2.2 } : null);
  map.easeTo({ pitch: threeD ? 55 : 0, duration: 800 });
};
document.getElementById("legend").innerHTML = biomes.biomes
  .filter((b) => !["ocean", "lake"].includes(b.id))
  .map((b) => `<div><i style="background:${b.map_color}"></i>${esc(b.kid_label)}</div>`).join("");

// --------------------------------------------------------------- place panel
const panel = document.getElementById("panel");
const panelBody = document.getElementById("panel-body");
function closePanel() { panel.hidden = true; }
document.getElementById("panel-close").onclick = closePanel;

const fmtRange = (v) => {
  if (!v) return null;
  const list = Array.isArray(v) ? v : [v];
  return list.map((r) => `${r.from ?? "the beginning"} – ${r.to ?? "today"}`).join(", then ");
};
const wikiCache = new Map();
async function wikiIntro(title) {
  if (wikiCache.has(title)) return wikiCache.get(title);
  const url = `${TG}/w/api.php?` + new URLSearchParams({
    action: "query", prop: "extracts", exintro: "1", explaintext: "1", redirects: "1",
    titles: title, format: "json", origin: "*",
  });
  const p = fetch(url).then((r) => r.json()).then((j) => Object.values(j.query.pages)[0]?.extract || "");
  wikiCache.set(title, p);
  return p;
}

// Tolkien Gateway's CC BY-SA licence covers its editors' prose, not Tolkien's own words quoted in it:
// show at most two sentences of summary, skip any sentence carrying a quotation and any verse.
// Same logic as client/src/tg-summary.js (this viewer has no bundler); keep the two in sync.
function summariseTG(extract) {
  const LONG_QUOTE = /["“”]\s*(?:\S+\s+){4,}\S*?\s*["“”]/;
  const NO_BREAK = /(?:\b[A-Z]|\b(?:c|ca|cf|e\.g|i\.e|vol|ch|pp?|St|Mt|Mr|Dr))\.$/;
  const sentences = (t) => t.split(/(?<=[.!?]["”’)]?)\s+(?=["“(]?[A-Z0-9])/).reduce((out, p) => {
    if (out.length && NO_BREAK.test(out[out.length - 1])) out[out.length - 1] += ` ${p}`; else out.push(p);
    return out;
  }, []);
  const prose = String(extract || "").split(/\n+/).map((p) => p.trim())
    .filter((p) => p.length >= 60 && /[.!?]["”)]?$/.test(p));
  const kept = [];
  for (const s of prose.flatMap(sentences)) {
    if (LONG_QUOTE.test(s)) continue;
    if (kept.length && kept.join(" ").length + s.length + 1 > 320) break;
    kept.push(s);
    if (kept.length >= 2) break;
  }
  const text = kept.join(" ");
  return text.length > 320 ? `${text.slice(0, 320).replace(/\s+\S*$/, "")}…` : text;
}

async function showPlace(props) {
  const names = JSON.parse(props.names_json || "[]");
  const links = JSON.parse(props.links_json || "{}");
  const sources = JSON.parse(props.sources_json || "[]");
  const conf = typeof props.confidence === "string" ? JSON.parse(props.confidence) : props.confidence || {};
  const valid = typeof props.valid === "string" ? JSON.parse(props.valid) : props.valid;
  const others = names.map((n) => n.name).filter((n) => n !== props.label);
  const tg = links.tolkien_gateway;
  panelBody.innerHTML = `
    <h2>${esc(props.label)}</h2>
    ${others.length ? `<p class="aka">also called ${others.map(esc).join(", ")}</p>` : ""}
    <div class="chips">
      <span class="chip">${esc(typeLabel[props.type] || props.type)}</span>
      ${valid ? `<span class="chip">${esc(fmtRange(valid))}</span>` : ""}
      ${conf.geometry === "sketch" || conf.geometry === "speculative" ? `<span class="chip warn" title="The position on this map is a rough first sketch">position: ${esc(conf.geometry)}</span>` : ""}
    </div>
    <div class="wiki">${tg ? "<p><em>Asking Tolkien Gateway…</em></p>" : "<p>No description yet.</p>"}</div>
    ${tg ? `<a class="more" href="${TG}/wiki/${encodeURIComponent(tg.replace(/ /g, "_"))}" target="_blank" rel="noopener">Read more on Tolkien Gateway →</a>
      <p class="attrib">Summary from the Tolkien Gateway article “${esc(tg)}”, by its contributors, licensed
      <a href="https://creativecommons.org/licenses/by-sa/4.0/" target="_blank" rel="noopener">CC BY-SA 4.0</a>.</p>` : ""}
    <div class="sources">Sources for this place: <ul>${sources.map((s) => `<li>${esc(s)}</li>`).join("")}</ul>
      ${links.wikidata ? `Wikidata: <a href="https://www.wikidata.org/wiki/${esc(links.wikidata)}" target="_blank" rel="noopener">${esc(links.wikidata)}</a>` : ""}
    </div>`;
  panel.hidden = false;
  if (tg) {
    try {
      const summary = summariseTG(await wikiIntro(tg));
      panelBody.querySelector(".wiki").innerHTML = summary ? `<p>${esc(summary)}</p>` : "<p>No description yet.</p>";
    } catch {
      panelBody.querySelector(".wiki").innerHTML = "<p>Couldn't reach Tolkien Gateway right now.</p>";
    }
  }
}

for (const id of ["places-dot", "places-featured", "places-major", "places-minor"]) {
  map.on("click", id, (e) => showPlace(e.features[0].properties));
  map.on("mouseenter", id, () => (map.getCanvas().style.cursor = "pointer"));
  map.on("mouseleave", id, () => (map.getCanvas().style.cursor = ""));
}

// Start in the Third Age (the most familiar map for kids).
const start = index.snapshots.find((s) => s.epoch.id === "middle-earth") || index.snapshots[0];
showSnapshot(start, false);
window.ardacarta = { map, showSnapshot, index };
