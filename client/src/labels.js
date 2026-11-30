// Floating place labels (DOM) and the place panel with Tolkien Gateway text.
import { canSpeak, speak, stopSpeaking } from "./speech.js";
import { summariseTG } from "./tg-summary.js";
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
  body.innerHTML = `
    <h2>${esc(pl.label)}${canSpeak ? ` <button class="say" title="Read aloud" aria-label="Read aloud">🔈</button>` : ""}</h2>
    ${others.length ? `<p class="aka">also called ${others.map(esc).join(", ")}</p>` : ""}
    <div class="wiki"><p><em>Asking Tolkien Gateway…</em></p></div>
    ${tg ? `<p><a class="more" href="${TG}/wiki/${encodeURIComponent(tg.replace(/ /g, "_"))}" target="_blank" rel="noopener">Read more on Tolkien Gateway →</a></p>
      <p class="small">Summary from the Tolkien Gateway article “${esc(tg)}” by its contributors, licensed
      <a href="https://creativecommons.org/licenses/by-sa/4.0/" target="_blank" rel="noopener" style="color:inherit">CC BY-SA 4.0</a>.</p>` : ""}
    <p class="small">Sources: ${(pl.sources || []).map(esc).join(" · ")}${pl.confidence?.geometry === "sketch" ? " · position is a sketch" : ""}</p>`;
  panel.hidden = false;
  document.getElementById("panel-close").onclick = () => { panel.hidden = true; stopSpeaking(); };
  stopSpeaking();
  const sayBtn = body.querySelector("button.say");
  if (sayBtn) {
    sayBtn.onclick = () => {
      if (sayBtn.getAttribute("aria-pressed") === "true") { stopSpeaking(); sayBtn.setAttribute("aria-pressed", "false"); return; }
      const text = [pl.label, ...[...body.querySelectorAll(".wiki p")].slice(0, 2).map((p) => p.textContent)].join(". ");
      sayBtn.setAttribute("aria-pressed", "true");
      speak(text, () => sayBtn.setAttribute("aria-pressed", "false"));
    };
  }
  if (!tg) { body.querySelector(".wiki").innerHTML = "<p>No description yet.</p>"; return; }
  try {
    const summary = summariseTG(await intro(tg));
    body.querySelector(".wiki").innerHTML = summary ? `<p>${esc(summary)}</p>` : "<p>No description yet.</p>";
  } catch {
    body.querySelector(".wiki").innerHTML = "<p>Couldn't reach Tolkien Gateway right now.</p>";
  }
}
