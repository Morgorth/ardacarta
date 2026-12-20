// The compass, and the sky with it: one round piece in the corner, as in a game.
//  - the rose turns with the view; drag it to turn the map, click it to put north at the top;
//  - the ring round it is the day: light for the hours of sun, dark for the night, the sun (or the moon) riding it
//    at the present hour, noon at the top; drag along the ring to change the hour;
//  - the small seals round it: sounds, stop or start the day, the weather, the season, watch the sun. The weather and
//    the season fan out into their choices;
//  - two lines of words beside it: the hour, then the weather and the date (or what the seal under the pointer does).
// It knows nothing of the map: main.js gives it what to show (update) and is told what was asked (the callbacks).
import { t } from "../i18n.js";

const ICON = (body) => `<svg viewBox="0 0 16 16" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.3" stroke-linecap="round" stroke-linejoin="round">${body}</svg>`;
const CLOUD = '<path d="M4.5 11.5h7a2.5 2.5 0 0 0 .2-5 3.5 3.5 0 0 0-6.6-.6A2.8 2.8 0 0 0 4.5 11.5z"/>';
const CLOUD_HI = '<path d="M4.5 8.5h7a2.3 2.3 0 0 0 .2-4.6 3.3 3.3 0 0 0-6.3-.5A2.5 2.5 0 0 0 4.5 8.5z"/>';
/** The weathers that can be chosen: [mode, name, icon]. "auto" is the land's own; "off" draws none (lighter to run). */
export const WEATHERS = [
  ["auto", t("As the land has it"), ICON('<circle cx="5.6" cy="5.4" r="2.2" fill="currentColor"/><path d="M5.6 1.2v1.1M1.4 5.4h1.1M2.6 2.4l.8.8M8.6 2.4l-.8.8"/><path d="M6.2 13h5.6a2.3 2.3 0 0 0 .2-4.6 3.2 3.2 0 0 0-6-.4A2.5 2.5 0 0 0 6.2 13z" style="fill:var(--hud-fill, #efe2c4)"/>')],
  ["clear", t("Sunny"), ICON('<circle cx="8" cy="8" r="2.8" fill="currentColor"/><path d="M8 1.5v2M8 12.5v2M1.5 8h2M12.5 8h2M3.4 3.4l1.4 1.4M11.2 11.2l1.4 1.4M3.4 12.6l1.4-1.4M11.2 4.8l1.4-1.4"/>')],
  ["cloud", t("Cloudy"), ICON(CLOUD)],
  ["rain", t("Rain"), ICON(CLOUD_HI + '<path d="M5.5 10.5l-1 2.5M8.5 10.5l-1 2.5M11.5 10.5l-1 2.5"/>')],
  ["storm", t("Thunderstorm"), ICON(CLOUD_HI + '<path d="M8.8 9 6.8 12h2.4l-1.6 3" stroke-width="1.5"/>')],
  ["snow", t("Snow"), ICON(CLOUD_HI + '<path d="M5 11.2v.1M8 11.2v.1M11 11.2v.1M6.5 13.6v.1M9.5 13.6v.1" stroke-width="1.9"/>')],
  ["mist", t("Mist"), ICON('<path d="M2 5c2-1.2 4-1.2 6 0s4 1.2 6 0M2 8.5c2-1.2 4-1.2 6 0s4 1.2 6 0M2 12c2-1.2 4-1.2 6 0s4 1.2 6 0"/>')],
  ["off", t("No weather (lighter to run)"), ICON('<circle cx="8" cy="8" r="6"/><path d="M3.8 12.2 12.2 3.8"/>')],
];
/** The seasons: [name, icon]. */
export const SEASON_ICONS = [
  [t("Spring"), ICON('<path d="M8 14.5V8.5"/><path d="M8 9.5C8 6.6 6.2 5 3 5c0 3 1.8 4.5 5 4.5z" fill="currentColor"/><path d="M8 7.5C8 4.6 9.8 3 13 3c0 3-1.8 4.5-5 4.5z"/>')],
  [t("Summer"), ICON('<circle cx="8" cy="8" r="3.6" fill="currentColor" fill-opacity=".35"/><circle cx="8" cy="8" r="3.6"/><path d="M8 .8v2M8 13.2v2M.8 8h2M13.2 8h2M2.9 2.9l1.4 1.4M11.7 11.7l1.4 1.4M2.9 13.1l1.4-1.4M11.7 4.3l1.4-1.4"/>')],
  [t("Autumn"), ICON('<path d="M3 13.5C3 7 6.5 3 13 2.5 13 9 9.5 13 3 13.5z" fill="currentColor" fill-opacity=".35"/><path d="M2.2 14.3 9.5 6.5M6.3 10V7.3M6.3 10H9"/>')],
  [t("Winter"), ICON('<path d="M8 1.5v13M2.4 4.75l11.2 6.5M2.4 11.25l11.2-6.5M6.5 2.5 8 4l1.5-1.5M6.5 13.5 8 12l1.5 1.5"/>')],
];
const PLAY = ICON('<path d="M5 3.2v9.6L12.5 8z" fill="currentColor"/>'), PAUSE = ICON('<path d="M5.5 3.5v9M10.5 3.5v9" stroke-width="2.2"/>');
const SPEAKER = (on) => ICON(`<path d="M2 6h3l4-3v10l-4-3H2z" fill="currentColor" stroke="none"/>${on
  ? '<path d="M11 5.5q1.6 2.5 0 5M12.8 3.8q3 4.2 0 8.4"/>' : '<path d="M11 6l4 4M15 6l-4 4"/>'}`);
const SUNRISE = ICON('<path d="M1.5 12h13"/><path d="M4.5 12a3.5 3.5 0 0 1 7 0" fill="currentColor"/><path d="M8 3v2.5M3.2 5.6l1.5 1.4M12.8 5.6l-1.5 1.4M1.6 9.3h1.6M12.8 9.3h1.6"/>');
const SKY = WEATHERS[0][2];
const STARS = ICON('<path d="M6 1.6l1.1 2.6 2.8.3-2.1 1.9.6 2.8L6 7.8 3.6 9.2l.6-2.8-2.1-1.9 2.8-.3z" fill="currentColor"/><path d="M12 9.2l.5 1.2 1.3.1-1 .9.3 1.3-1.1-.7-1.1.7.3-1.3-1-.9 1.3-.1zM12.6 2.4v.1M2.8 13.2v.1M8.4 13.6v.1" stroke-width="1.4"/>');

const RING = 57;                                           // (the day ring's middle, in the dial's own units: 140 across)
/** Where an hour stands on the ring: midnight at the foot, noon at the top, going round as a clock does. */
const onRing = (h) => { const a = h / 24 * Math.PI * 2; return [-RING * Math.sin(a), RING * Math.cos(a)]; };
/** The ring's arc from one hour on to another. */
function arc(h0, h1) {
  const span = (((h1 - h0) % 24) + 24) % 24;
  const [x0, y0] = onRing(h0), [x1, y1] = onRing(h1);
  return `M${x0.toFixed(2)} ${y0.toFixed(2)}A${RING} ${RING} 0 ${span > 12 ? 1 : 0} 1 ${x1.toFixed(2)} ${y1.toFixed(2)}`;
}

/**
 * @param {object} o
 * @param {boolean} o.trees       the Years of the Trees: no Sun to watch, no seasons; the ring is the Trees' hours
 * @param {boolean} o.soundOn     the sounds as the page opens
 * @param {(angle: number) => void} o.onTurn    the rose was dragged round by this much (radians, clockwise)
 * @param {() => void} o.onNorth                the rose was clicked
 * @param {(hour: number) => void} o.onHour     the ring was dragged to this hour
 * @param {(mode: string) => void} o.onWeather
 * @param {(index: number) => void} o.onSeason
 * @param {() => void} o.onPlay
 * @param {() => void} o.onWatch
 * @param {() => void} o.onStars               look at the stars of Varda (stargazing.js)
 * @param {() => boolean} o.onSound             toggles the sounds; returns whether they are now on
 */
export function buildSkyCompass(o) {
  const el = document.createElement("div");
  el.className = `hud${o.trees ? " trees" : ""}`;
  el.id = "compass";
  // The seals, from the left of the dial round to its top; the weather's and the season's choices fan out beyond them.
  const seals = [
    ["sound", t("Sounds of the land"), SPEAKER(o.soundOn)],
    ["play", o.trees ? t("Stop or start the hours") : t("Stop or start the day"), PAUSE],
    ["weather", t("The weather"), SKY],
    ...(o.trees ? [] : [["season", t("The season"), SEASON_ICONS[1][1]], ["watch", t("Watch the sun cross the sky"), SUNRISE]]),
    ["stars", t("The stars of Varda"), STARS],
  ];
  const STEP = seals.length > 5 ? 18 : 22.5, first = 45 - (seals.length - 1) * STEP / 2;          // (degrees up from the left; evenly about 45)
  const unit = (deg) => { const a = deg * Math.PI / 180; return `--ux:${(-Math.cos(a)).toFixed(4)};--uy:${(-Math.sin(a)).toFixed(4)}`; };
  const angleOf = Object.fromEntries(seals.map(([k], i) => [k, first + i * STEP]));
  // A fan: its choices on a wider arc, centred on its seal as far as the quarter from the left to the top allows.
  const fan = (key, items) => {
    const FSTEP = items.length > 5 ? 13 : 16, span = (items.length - 1) * FSTEP;
    const from = Math.min(Math.max(angleOf[key] - span / 2, 0), 92 - span);
    return `<div class="hud-fan" data-for="${key}" role="group" aria-label="${key === "weather" ? t("Weather") : t("Season")}">${items.map(([v, name, icon], i) =>
      `<button class="hud-btn" data-v="${v}" title="${name}" aria-label="${name}" tabindex="-1" style="${unit(from + i * FSTEP)};--i:${i}">${icon}</button>`).join("")}</div>`;
  };
  el.innerHTML = `
    <svg class="hud-dial" viewBox="-70 -70 140 140" role="img" aria-label="${t("Compass and hour of the day")}">
      <circle class="hud-plate" r="68"/>
      <circle class="hud-night" r="${RING}"/>
      <path class="hud-day" d=""/>
      <g class="hud-ticks">${[0, 3, 6, 9, 12, 15, 18, 21].map((h) => { const [x, y] = onRing(h), k = h % 6 ? 0.07 : 0.13;
        return `<path d="M${(x * (1 - k)).toFixed(1)} ${(y * (1 - k)).toFixed(1)}L${(x * (1 + k)).toFixed(1)} ${(y * (1 + k)).toFixed(1)}"/>`; }).join("")}</g>
      <circle class="hud-rim" r="49.5"/><circle class="hud-rim" r="64.5"/>
      <g class="hud-rose">
        <circle r="33" fill="none" stroke="#3b2a1a" stroke-width="1"/><circle r="28.5" fill="none" stroke="#3b2a1a" stroke-width=".5"/>
        <path d="M0,-40 L5.2,-5.2 L0,0 Z" fill="#8c2f1c"/><path d="M0,-40 L-5.2,-5.2 L0,0 Z" fill="#c9573a"/>
        <path d="M0,40 L5.2,5.2 L0,0 Z" fill="#3b2a1a"/><path d="M0,40 L-5.2,5.2 L0,0 Z" fill="#6b5236"/>
        <path d="M40,0 L5.2,5.2 L0,0 Z" fill="#3b2a1a"/><path d="M40,0 L5.2,-5.2 L0,0 Z" fill="#6b5236"/>
        <path d="M-40,0 L-5.2,5.2 L0,0 Z" fill="#6b5236"/><path d="M-40,0 L-5.2,-5.2 L0,0 Z" fill="#3b2a1a"/>
        <text y="-40.5" text-anchor="middle" font-size="8.5" font-weight="700" fill="#8c2f1c" font-family="Cinzel">N</text>
      </g>
      <circle class="hud-zone hud-zone-rose" r="48.5"><title>${t("Drag to turn the map · click for north at the top")}</title></circle>
      <circle class="hud-zone hud-zone-ring" r="${RING}"><title>${o.trees ? t("Drag to turn the hours of the Trees") : t("Drag to change the hour of the day")}</title></circle>
      <circle class="hud-body sun" r="6.2"/>
    </svg>
    ${seals.map(([k, title, icon]) => `<button class="hud-btn hud-seal" data-k="${k}" title="${title}" aria-label="${title}" style="${unit(angleOf[k])}">${icon}</button>`).join("")}
    ${fan("weather", WEATHERS)}
    ${o.trees ? "" : fan("season", SEASON_ICONS.map(([n, ic], i) => [i, n, ic]))}
    <button class="hud-btn hud-more" title="${t("The hour, the weather and the season")}" aria-label="${t("The hour, the weather and the season")}" aria-expanded="false" style="${unit(45)}">${SKY}</button>
    <div class="hud-words" aria-live="off"><b class="hud-hour"></b><span class="hud-line"></span></div>`;

  const $ = (q) => el.querySelector(q);
  const rose = $(".hud-rose"), day = $(".hud-day"), body = $(".hud-body"), night = $(".hud-night");
  const hourEl = $(".hud-hour"), lineEl = $(".hud-line"), more = $(".hud-more");
  const btn = Object.fromEntries(seals.map(([k]) => [k, $(`.hud-seal[data-k="${k}"]`)]));
  const fans = Object.fromEntries([...el.querySelectorAll(".hud-fan")].map((f) => [f.dataset.for, f]));

  // ---- the words: what the seal under the pointer does, in place of the weather and the date
  let line = "", hint = null;
  const showLine = () => { const t = hint ?? line; if (lineEl.textContent !== t) lineEl.textContent = t; lineEl.classList.toggle("hint", hint !== null); };
  el.addEventListener("pointerover", (e) => {
    if (e.pointerType === "touch") return;
    const b = e.target.closest(".hud-btn"), z = e.target.closest(".hud-zone");
    hint = b ? b.getAttribute("aria-label") : z ? (z.classList.contains("hud-zone-rose") ? t("Drag to turn · click for north") : o.trees ? t("Drag to turn the hours") : t("Drag to change the hour")) : null;
    showLine();
  });
  el.addEventListener("pointerleave", () => { hint = null; showLine(); });

  // ---- the fans
  let open = null, peekTimer = 0;
  function setOpen(key) {
    clearTimeout(peekTimer);
    open = key;
    for (const [k, f] of Object.entries(fans)) {
      f.classList.toggle("open", k === key);
      btn[k].setAttribute("aria-expanded", String(k === key));
      f.querySelectorAll("button").forEach((b) => { b.tabIndex = k === key ? 0 : -1; });
    }
  }
  setOpen(null);
  // On a phone the seals fold away behind one (the map is small): it opens them; a touch on the map folds them again.
  const small = matchMedia("(max-width: 760px), (max-height: 520px) and (pointer: coarse)");
  const setFolded = (on) => {
    el.classList.toggle("folded", on);
    more.setAttribute("aria-expanded", String(!on));
    if (on) setOpen(null);
  };
  setFolded(small.matches);
  small.addEventListener("change", () => setFolded(small.matches));
  more.onclick = () => setFolded(false);

  btn.sound.onclick = () => { btn.sound.innerHTML = SPEAKER(o.onSound()); };
  btn.play.onclick = () => o.onPlay();
  btn.weather.onclick = () => setOpen(open === "weather" ? null : "weather");
  if (btn.season) btn.season.onclick = () => setOpen(open === "season" ? null : "season");
  if (btn.watch) btn.watch.onclick = () => { setOpen(null); o.onWatch(); };
  btn.stars.onclick = () => { setOpen(null); o.onStars(); };
  fans.weather.addEventListener("click", (e) => { const b = e.target.closest("button"); if (b) o.onWeather(b.dataset.v); });
  fans.season?.addEventListener("click", (e) => { const b = e.target.closest("button"); if (b) o.onSeason(Number(b.dataset.v)); });
  addEventListener("keydown", (e) => { if (e.key === "Escape" && open) setOpen(null); });

  // ---- the rose: dragged round, the map turns with it; a click puts north at the top
  const centre = () => { const r = $(".hud-dial").getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2, r.width / 140]; };
  const roseZone = $(".hud-zone-rose"), ringZone = $(".hud-zone-ring");
  let turn = null;                                         // { id, a: the pointer's last angle about the centre, moved, x, y }
  roseZone.addEventListener("pointerdown", (e) => {
    if (e.button) return;
    const [cx, cy] = centre();
    turn = { id: e.pointerId, a: Math.atan2(e.clientY - cy, e.clientX - cx), moved: false, x: e.clientX, y: e.clientY };
    roseZone.setPointerCapture(e.pointerId);
    el.classList.add("turning");
    e.preventDefault();
  });
  roseZone.addEventListener("pointermove", (e) => {
    if (!turn || e.pointerId !== turn.id) return;
    if (!turn.moved && Math.hypot(e.clientX - turn.x, e.clientY - turn.y) < 4) return;
    const [cx, cy, k] = centre();
    const a = Math.atan2(e.clientY - cy, e.clientX - cx);
    // (at the very middle the angle swings wildly: nothing turns there)
    if (turn.moved && Math.hypot(e.clientX - cx, e.clientY - cy) > 7 * k) {
      const d = Math.atan2(Math.sin(a - turn.a), Math.cos(a - turn.a));
      if (d) o.onTurn(d);
    }
    turn.a = a;
    turn.moved = true;
  });
  const turnEnd = (e) => {
    if (!turn || e.pointerId !== turn.id) return;
    const clicked = !turn.moved && e.type === "pointerup";
    turn = null;
    el.classList.remove("turning");
    if (clicked) o.onNorth();
  };
  roseZone.addEventListener("pointerup", turnEnd);
  roseZone.addEventListener("pointercancel", turnEnd);

  // ---- the ring: the hour where the pointer is
  let dragHour = null;
  const hourAt = (e) => { const [cx, cy] = centre(); return ((Math.atan2(-(e.clientX - cx), e.clientY - cy) / (Math.PI * 2) * 24) + 24) % 24; };
  ringZone.addEventListener("pointerdown", (e) => {
    if (e.button) return;
    dragHour = e.pointerId;
    ringZone.setPointerCapture(e.pointerId);
    o.onHour(hourAt(e));
    e.preventDefault();
  });
  ringZone.addEventListener("pointermove", (e) => { if (dragHour === e.pointerId) o.onHour(hourAt(e)); });
  const hourEnd = (e) => { if (dragHour === e.pointerId) dragHour = null; };
  ringZone.addEventListener("pointerup", hourEnd);
  ringZone.addEventListener("pointercancel", hourEnd);

  let heading = "", dayKey = "", shown = {};
  return {
    el,
    /** Any fan or (on a phone) the seals themselves are open. */
    get busy() { return open !== null; },
    /**
     * A controller changed the weather or the season: its fan opens for a moment, with the choice's name in the words.
     * @param {"weather"|"season"|null} key  the fan to show (null: none, just the words)
     * @param {string} text
     */
    peek(key, text) {
      if (el.classList.contains("folded")) setFolded(false);
      if (key && fans[key]) setOpen(key);
      hint = text;
      showLine();
      clearTimeout(peekTimer);
      peekTimer = setTimeout(() => { if (key) setOpen(null); hint = null; showLine(); }, 2600);
    },
    /** Closes the fans (a controller's B). */
    close() { if (open) setOpen(null); },
    /** The map was touched: the fans close, and on a phone the seals fold away. */
    dismiss() { if (open) setOpen(null); if (small.matches && !el.classList.contains("folded")) setFolded(true); },
    /** Each frame: the rose points where north is (degrees, clockwise). */
    setHeading(deg) {
      const t = `rotate(${deg.toFixed(1)})`;
      if (t !== heading) { heading = t; rose.setAttribute("transform", t); }
    },
    /**
     * What to show (called when something changed).
     * @param {object} s  hourName, line, hour, up (the sun, or Laurelin: gold on the ring), bodyHidden,
     *   sunrise, sunset (hours), dark (no day at all), playing, watching, weather (the mode chosen, or "off"), far,
     *   season (index, or -1)
     */
    update(s) {
      if (hourEl.textContent !== s.hourName) hourEl.textContent = s.hourName;
      line = s.line;
      showLine();
      const k = `${s.sunrise.toFixed(2)}|${s.sunset.toFixed(2)}|${s.dark}`;
      if (k !== dayKey) {
        dayKey = k;
        const len = s.sunset - s.sunrise;
        // (a day with no night, or none at all, in the far north: the whole ring, or nothing)
        day.setAttribute("d", s.dark || len < 0.1 ? "" : len > 23.9 ? `${arc(0, 12)}${arc(12, 24).replace("M", "L")}` : arc(s.sunrise, s.sunset));
        night.classList.toggle("dead", !!s.dark);
      }
      const [x, y] = onRing(s.hour);
      body.setAttribute("cx", x.toFixed(1));
      body.setAttribute("cy", y.toFixed(1));
      const cls = `hud-body ${s.up ? "sun" : "moon"}`;
      if (body.getAttribute("class") !== cls) body.setAttribute("class", cls);
      body.style.display = s.bodyHidden ? "none" : "";
      if (shown.playing !== s.playing) btn.play.innerHTML = s.playing ? PAUSE : PLAY;
      if (btn.watch) btn.watch.setAttribute("aria-pressed", String(!!s.watching));
      btn.stars.setAttribute("aria-pressed", String(!!s.gazing));
      if (shown.weather !== s.weather) {
        const w = WEATHERS.find(([m]) => m === s.weather) || WEATHERS[0];
        btn.weather.innerHTML = w[2];
        fans.weather.querySelectorAll("button").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.v === s.weather)));
      }
      fans.weather.classList.toggle("far", !!s.far);
      if (btn.season && shown.season !== s.season) {
        btn.season.innerHTML = (SEASON_ICONS[s.season] || SEASON_ICONS[1])[1];
        fans.season.querySelectorAll("button").forEach((b) => b.setAttribute("aria-pressed", String(Number(b.dataset.v) === s.season)));
      }
      shown = { playing: s.playing, weather: s.weather, season: s.season };
    },
  };
}
