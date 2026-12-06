// Floating place labels (DOM) and the place panel with Tolkien Gateway text (in French, the place's French text).
import { canSpeak, speak, stopSpeaking } from "./speech.js";
import { summariseTG } from "./tg-summary.js";
import { t, tSummary, FR } from "./i18n.js";
import * as THREE from "three/webgpu";

const TG = "https://tolkiengateway.net";
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

export function buildLabels(region, onPick) {
  const root = document.getElementById("labels");
  const items = region.meta.places.map((pl) => {
    const el = document.createElement("div");
    el.className = "label";
    el.innerHTML = `<span>${esc(pl.label)}</span><i></i>`;
    el.onclick = () => onPick(pl);
    root.append(el);
    const y = region.heightAt(pl.x, pl.z);
    return { pl, el, pos: new THREE.Vector3(pl.x, y + 30, pl.z) };
  });
  const v = new THREE.Vector3();
  function update(camera, w, h) {
    for (const it of items) {
      v.copy(it.pos).project(camera);
      const dist = camera.position.distanceTo(it.pos);
      const visible = v.z < 1 && v.z > -1 && Math.abs(v.x) < 1.1 && Math.abs(v.y) < 1.1 && dist < 60000;
      it.el.style.display = visible ? "" : "none";
      if (!visible) continue;
      it.el.style.left = `${(v.x * 0.5 + 0.5) * w}px`;
      it.el.style.top = `${(-v.y * 0.5 + 0.5) * h}px`;
      it.el.style.opacity = String(THREE.MathUtils.clamp(1.4 - dist / 45000, 0.35, 1));
    }
  }
  return { update, items };
}

const cache = new Map();
async function intro(title) {
  if (!cache.has(title)) {
    const url = `${TG}/w/api.php?` + new URLSearchParams({
      action: "query", prop: "extracts", exintro: "1", explaintext: "1", redirects: "1", titles: title, format: "json", origin: "*",
    });
    cache.set(title, fetch(url).then((r) => r.json()).then((j) => Object.values(j.query.pages)[0]?.extract || ""));
  }
  return cache.get(title);
}

export async function showPlace(pl) {
  const panel = document.getElementById("panel"), body = document.getElementById("panel-body");
  const tg = pl.links?.tolkien_gateway;
  const others = (pl.names || []).filter((n) => n !== pl.label);
  const tgUrl = tg ? `${TG}/wiki/${encodeURIComponent(tg.replace(/ /g, "_"))}` : "";
  // In French the place's own French text (i18n.js tSummary: Ardacarta's, not Tolkien Gateway's), with a link to the
  // English article; without one, Tolkien Gateway's English summary as in English, marked as English for the readers.
  const fr = tg ? tSummary(tg) : null;
  const tgEnglish = FR && !fr && !!tg;
  const credit = fr
    ? `<p class="small">${t("Text by Ardacarta")} · <a href="${tgUrl}" target="_blank" rel="noopener" style="color:inherit">${t("Read the article (in English) on Tolkien Gateway →")}</a></p>`
    : tg ? `<p><a class="more" href="${tgUrl}" target="_blank" rel="noopener">${t("Read more on Tolkien Gateway →")}</a></p>
      <p class="small">${t("Summary from the Tolkien Gateway article “{title}” by its contributors, licensed {license}.", { title: esc(tg),
        license: '<a href="https://creativecommons.org/licenses/by-sa/4.0/" target="_blank" rel="noopener" style="color:inherit">CC BY-SA 4.0</a>' })}</p>` : "";
  const sketch = pl.confidence?.geometry === "sketch" ? ` · ${t("position is a sketch")}` : "";
  body.innerHTML = `
    <h2>${esc(pl.label)}${canSpeak ? ` <button class="say" title="${t("Read aloud")}" aria-label="${t("Read aloud")}">🔈</button>` : ""}</h2>
    ${others.length ? `<p class="aka">${t("also called {names}", { names: others.map(esc).join(", ") })}</p>` : ""}
    <div class="wiki">${fr ? paragraphs(fr) : `<p><em>${t("Asking Tolkien Gateway…")}</em></p>`}</div>
    ${credit}
    <p class="small">${t("Sources: {list}", { list: (pl.sources || []).map(esc).join(" · ") + sketch })}</p>`;
  panel.hidden = false;
  document.getElementById("panel-close").onclick = () => { panel.hidden = true; stopSpeaking(); };
  stopSpeaking();
  const sayBtn = body.querySelector("button.say");
  if (sayBtn) {
    sayBtn.onclick = () => {
      if (sayBtn.getAttribute("aria-pressed") === "true") { stopSpeaking(); sayBtn.setAttribute("aria-pressed", "false"); return; }
      // (a French page reads the French text only: Tolkien Gateway's English in a French voice would be gibberish)
      const said = tgEnglish ? [] : [...body.querySelectorAll(".wiki p")].slice(0, 2).map((p) => p.textContent);
      const text = [pl.label, ...said].join(". ");
      sayBtn.setAttribute("aria-pressed", "true");
      speak(text, () => sayBtn.setAttribute("aria-pressed", "false"));
    };
  }
  const wiki = body.querySelector(".wiki");
  if (fr) return;
  if (!tg) { wiki.innerHTML = `<p>${t("No description yet.")}</p>`; return; }
  try {
    const summary = summariseTG(await intro(tg));
    if (summary && tgEnglish) wiki.lang = "en";
    wiki.innerHTML = summary ? `<p>${esc(summary)}</p>` : `<p>${t("No description yet.")}</p>`;
  } catch {
    wiki.innerHTML = `<p>${t("Couldn't reach Tolkien Gateway right now.")}</p>`;
  }
}

/** A text's paragraphs (blank lines between them) as HTML. */
const paragraphs = (s) => String(s).split(/\n\s*\n/).map((p) => p.trim()).filter(Boolean).map((p) => `<p>${esc(p)}</p>`).join("");
