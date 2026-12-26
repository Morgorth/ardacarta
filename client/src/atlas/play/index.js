// Things to play and to make with the map, beside the stories: the game "Where am I?" (game.js), how far it is from one
// place to another (measure.js), big buttons for children (kids.js), short films to share (clip.js), and what happened
// on this day (today.js). Only this file and the calendar are in the map's own download: the others are fetched when
// one is opened, from the menu or from a link: ?game=easy|hard, ?from=<place>&to=<place>, ?kids=1, ?film=1.
//
// `rig` (main.js) holds what they need of the map. Each one shows a card of its own like the stories' (.journey-bar)
// and takes the "one story at a time" event, so a journey started ends the game, and the game ends a journey.
import { t } from "../../i18n.js";
import { slugOf } from "../story-slug.js";
import { buildToday } from "./today.js";

const LOAD = { game: () => import("./game.js"), measure: () => import("./measure.js"), kids: () => import("./kids.js"), film: () => import("./clip.js") };

export function buildPlay(rig) {
  const { params } = rig;
  let on = null;                       // the one open: { kind, stop(), update?(dt), tap?(x, y), pick?(pl), frame?(), now?() }
  let opening = null;

  const ITEMS = [
    ["game", t("Where am I?"), t("find the places: a new round every day"), "#8c2f1c"],
    ["measure", t("How far is it?"), t("on foot, by pony or on an Eagle's back"), "#3f6f5a"],
    ["kids", t("For children"), t("big buttons and simple words"), "#b8862b"],
    ["film", t("Make a film"), t("a short video of the map, to share"), "#3a5aa8"],
  ];
  const menu = document.createElement("div");
  menu.className = "journeys play-menu";
  menu.innerHTML = `<span class="jl">${t("Play and explore")}</span><div class="play-items">${ITEMS.map(([k, name, sub, c]) =>
    `<button class="seal journey" data-play="${k}" style="--jc:${c}" aria-pressed="false"><b>${name}</b><small>${sub}</small></button>`).join("")}</div>`;
  const first = document.querySelector(".cartouche-inner .journeys");
  if (first) first.before(menu); else document.querySelector(".cartouche-inner")?.append(menu);
  const mark = () => menu.querySelectorAll("[data-play]").forEach((b) => b.setAttribute("aria-pressed", String(on?.kind === b.dataset.play)));

  function stop() {
    const was = on;
    on = null;
    was?.stop();
    mark();
  }
  async function open(kind, options = {}) {
    stop();
    // (the film records what is on the screen, a story told included: it stops nothing)
    if (kind !== "film") dispatchEvent(new CustomEvent("ardacarta:story", { detail: "play" }));
    const mine = opening = {};
    let mod;
    try { mod = await LOAD[kind](); } catch (e) { console.warn("[Ardacarta]", kind, e); return; }
    if (opening !== mine) return;
    on = { kind, ...mod.start(rig, { ...options, close: () => { if (on?.kind === kind) stop(); }, open }) };
    mark();
  }
  menu.addEventListener("click", (e) => {
    const b = e.target.closest("[data-play]");
    if (b) on?.kind === b.dataset.play ? stop() : open(b.dataset.play);
  });
  addEventListener("ardacarta:story", (e) => { if (e.detail !== "play" && on && on.kind !== "film") stop(); });

  const today = buildToday(rig, { menu });

  return {
    open, stop,
    update: (dt) => on?.update?.(dt),
    /** A tap on the map: true if it was for the one open. */
    tap: (x, y) => !!on?.tap?.(x, y),
    /** A place asked for (its name, the finder): true if the one open took it. */
    pick: (pl) => !!on?.pick?.(pl),
    /** After each frame is drawn, before the browser shows it (the film copies it then). */
    frame: () => on?.frame?.(),
    get sharp() { return on?.sharp?.() || 0; },
    now: () => on?.now?.() || null,
    /** What a link asks for; false if nothing. */
    fromLink() {
      if (params.has("game")) open("game", { level: params.get("game") });
      else if (params.has("from") || params.has("to")) open("measure", { from: params.get("from"), to: params.get("to") });
      else if (params.has("kids")) open("kids", { place: params.get("kids") });
      else if (params.has("film")) open("film");
      else return false;
      return true;
    },
    /** The map opened with nothing asked of it: what happened on this day, if anything did. */
    greet: () => today.greet(),
  };
}

/** Every card of these: the stories' own look. */
export function card(cls) {
  const bar = document.createElement("div");
  bar.className = `journey-bar play-bar ${cls} parchment`;
  document.body.append(bar);
  return bar;
}
export const short = (pl) => slugOf(pl);
