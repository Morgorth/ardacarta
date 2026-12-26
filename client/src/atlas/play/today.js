// "On this day": the map opened on a day the stories tell of (calendar.js) says so on a small slip of parchment, once a
// day, with a button to go and see. The menu has it all day, and on the other days the next one to come.
// (?today=03-25 opens the map as on that day.)
import { t, LANG } from "../../i18n.js";
import { onDay, nextDay, openParams } from "./calendar.js";

const KEY = "ardacarta.today";
const dayName = (m, d) => new Intl.DateTimeFormat(LANG === "fr" ? "fr-FR" : "en-GB", { day: "numeric", month: "long" }).format(new Date(2024, m - 1, d));

export function buildToday(rig, { menu }) {
  const asked = /^(\d\d?)-(\d\d?)$/.exec(rig.params.get("today") || ""), now = new Date();
  const m = asked ? +asked[1] : now.getMonth() + 1, d = asked ? +asked[2] : now.getDate();
  const e = onDay(m, d), next = e || nextDay(m, d), [title, words] = next[LANG];

  function go(entry) {
    const { atlas, when, ...rest } = openParams(entry);
    if (atlas === rig.ATLAS && when === rig.slug && rig.openHere(rest)) return;
    const u = new URL(location.pathname, location.origin);
    for (const [k, v] of Object.entries({ atlas, when, ...rest })) u.searchParams.set(k, v);
    location.href = u.href;
  }

  const b = document.createElement("button");
  b.className = "seal journey today-item";
  b.style.setProperty("--jc", "#6f5a8c");
  b.innerHTML = `<b>${e ? t("On this day") : dayName(next.m, next.d)}</b><small></small>`;
  b.querySelector("small").textContent = title;
  b.title = words;
  b.onclick = () => go(next);
  menu.querySelector(".play-items").append(b);

  function greet() {
    if (!e) return;
    const stamp = `${now.getFullYear()}-${m}-${d}`;
    try { if (!asked && localStorage.getItem(KEY) === stamp) return; localStorage.setItem(KEY, stamp); } catch { /* private mode */ }
    const slip = document.createElement("aside");
    slip.className = "today-slip parchment";
    slip.setAttribute("aria-label", t("On this day"));
    slip.innerHTML = `<button class="panel-close" aria-label="${t("Close")}">×</button><div class="jl"></div><b></b><p></p><button class="go">${t("Show me")} ▸</button>`;
    slip.querySelector(".jl").textContent = `${t("On this day")} · ${dayName(m, d)}${e.year ? ` ${t("TA {year}", { year: e.year })}` : ""}`;
    slip.querySelector("b").textContent = title;
    slip.querySelector("p").textContent = words;
    const away = () => { slip.classList.remove("on"); setTimeout(() => slip.remove(), 500); removeEventListener("ardacarta:story", away); };
    slip.querySelector(".panel-close").onclick = away;
    slip.querySelector(".go").onclick = () => { away(); go(e); };
    addEventListener("ardacarta:story", away);
    document.getElementById("menu-toggle")?.addEventListener("click", away, { once: true });
    // (a place's card would lie over it, or under: the slip gives way)
    new MutationObserver((_, o) => { if (!document.getElementById("panel").hidden) { o.disconnect(); away(); } })
      .observe(document.getElementById("panel"), { attributes: true, attributeFilter: ["hidden"] });
    document.body.append(slip);
    requestAnimationFrame(() => requestAnimationFrame(() => slip.classList.add("on")));
  }
  return { greet };
}
