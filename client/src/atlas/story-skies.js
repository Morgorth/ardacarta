// The skies the books give: the season, the hour and the weather at the moments the journeys stop at, and weather tied
// to a place and a time in the story. Dates in the journeys' data come from RotK Appendix B; the Hobbit's stops carry no
// dates, so only the seasons its text names are used, and the stops between take the season between them.
import { parseDate } from "./sky-cycle.js";
import { t } from "../i18n.js";

// Days of the year (1 January = 0).
const MIDSUMMER = 171;
// The Hobbit's journey: the seasons its text names.
const HOBBIT = {
  // they reach Rivendell on Midsummer's Eve, when Elrond reads the moon-letters (Hobbit ch. 3)
  "place/rivendell": { day: MIDSUMMER - 1 },
  // high in the Misty Mountains, soon after leaving Rivendell, a thunderstorm drives them into the cave (ch. 4)
  "place/front-porch": { day: MIDSUMMER + 8, hour: 23, weather: "storm" },
  // Durin's Day: the first day of the last moon of autumn, the last light of the setting sun on the door (ch. 3, ch. 11)
  "place/back-door": { day: 300, hour: "sunset" },
  // the Battle of Five Armies late in the year: going home, Bilbo keeps Yule at Beorn's house (ch. 18)
  "place/ravenhill": { day: 326 },
};
// Hours and weather the books give at a stop of any journey (whatever its date).
const AT_STOP = {
  // the trolls argue all night and the dawn turns them to stone (Hobbit ch. 2)
  "place/stone-trolls": { hour: 4.6 },
  // the attack on Weathertop comes at night, under the moon (FR I-11)
  "place/weathertop": { hour: 22.5 },
  // they reach the Doors of Durin as night falls, the moon over the pool (FR II-4)
  "place/west-gate": { hour: 19.5 },
  // the battle of the Hornburg: through the night, in a storm of rain and lightning (TT III-7)
  "place/helms-deep": { hour: 23, weather: "storm", journeys: ["journey/war-and-the-ring"] },
  // out of the mountain at the Stone of Erech at midnight (RotK V-2)
  "place/erech": { hour: 0 },
  // the candles of the dead flicker over the Marshes in the dark (TT IV-2)
  "place/dead-marshes": { hour: 21.5, journeys: ["journey/road-to-mount-doom"] },
  // they come before the Black Gate as the day comes, and lie hidden watching it (TT IV-3)
  "place/morannon": { hour: 7.5, journeys: ["journey/road-to-mount-doom"] },
  // the setting sun breaks through and lights the fallen king's head at the Cross-roads (TT IV-7)
  "place/cross-roads": { hour: "sunset", journeys: ["journey/road-to-mount-doom"] },
  // The Years of the Trees (the clock's noon is Laurelin's full flower, its midnight Telperion's; sky-cycle.js): the
  // tour opens at the mingling of the lights, sees Valmar under the gold and Lórien, where Estë sleeps by day, under the silver.
  "place/two-trees": { hour: 18, journeys: ["journey/the-light-of-valinor"] },
  "place/valmar": { hour: 12, journeys: ["journey/the-light-of-valinor"] },
  "place/lorellin": { hour: 0.5, journeys: ["journey/the-light-of-valinor"] },
  "place/tirion": { hour: 11, journeys: ["journey/the-light-of-valinor"] },
};

/** Everything the story says about this stop: { day?, year?, hour? ("sunset" or a number), weather? }. */
export function stopSky(journey, i) {
  const st = journey.stops[i], out = {};
  const d = parseDate(st.date);
  if (d) Object.assign(out, d);
  else if (journey.id === "journey/there-and-back-again") {
    // the named seasons, and the stops between them in between (Bilbo sets out in spring, ch. 2, and is home the next
    // summer, ch. 19)
    const known = journey.stops.map((s, k) => (HOBBIT[s.place] ? HOBBIT[s.place].day
      : k === 0 ? 118 : k === journey.stops.length - 1 ? 365 + 172 : null));
    if (known[i] === null) {
      let a = i - 1, b = i + 1;
      while (a > 0 && known[a] === null) a--;
      while (b < known.length - 1 && known[b] === null) b++;
      const kb = known[b] < known[a] ? known[b] + 365 : known[b];
      out.day = known[a] + (kb - known[a]) * (i - a) / (b - a);
    } else out.day = known[i];
    out.year = 2941 + Math.floor(out.day / 365);
    out.day %= 365;
  }
  const h = HOBBIT[st.place], at = AT_STOP[st.place];
  if (journey.id === "journey/there-and-back-again" && h) { if (h.hour !== undefined) out.hour = h.hour; if (h.weather) out.weather = h.weather; }
  if (at && (!at.journeys || at.journeys.includes(journey.id))) { if (at.hour !== undefined) out.hour = at.hour; if (at.weather) out.weather = at.weather; }
  // A stop the books give no hour, after one they do: back to the afternoon, or the hour held for the rest of the
  // journey (Frodo and Sam came to Cormallen in April at the Cross-roads' sunset, and the Isenmouthe was black).
  if (out.hour === undefined && i > 0 && journey.stops.slice(0, i).some((_, k) => givenHour(journey, k))) out.hour = 14.5;
  return out;
}

/** Whether the books give the hour at a journey's k-th stop. */
function givenHour(journey, k) {
  const st = journey.stops[k], at = AT_STOP[st.place], h = HOBBIT[st.place];
  if (at && at.hour !== undefined && (!at.journeys || at.journeys.includes(journey.id))) return true;
  return journey.id === "journey/there-and-back-again" && !!h && h.hour !== undefined;
}

const STORY_WEATHER = {
  storm: { cloud: 1, rain: 1, snow: 0, storm: 1, mist: 0.1, reek: 0, name: t("Thunderstorm") },
  snowstorm: { cloud: 1, rain: 0, snow: 1, storm: 0.8, mist: 0.2, reek: 0, name: t("Snowstorm") },
  clear: { cloud: 0.12, rain: 0, snow: 0, storm: 0, mist: 0, reek: 0, name: t("Clear") },     // (the wind from the Sea clears the sky: RotK V-5)
  dark: { cloud: 1, rain: 0, snow: 0, storm: 0, mist: 0, reek: 0.9, name: t("The Darkness out of Mordor") },
};

/**
 * Weather the books tie to a place and a time: { w (0..1), name, ...weather } or null.
 * `clock`: { day, year }; `stopWeather`: the journey's weather at a stop, or coming on or clearing on the way to or
 * from one: { id, w }.
 */
export function storyWeather(meta, focus, clock, stopWeather) {
  if (stopWeather && STORY_WEATHER[stopWeather.id] && stopWeather.w > 0.02) return { ...STORY_WEATHER[stopWeather.id], w: stopWeather.w };
  // Caradhras the Cruel: snow drives the Company back from the Redhorn Gate in January 3019 (FR II-3). In winter the
  // mountain is snowbound and storming.
  const rh = byId(meta, "place/caradhras");
  const winter = clock.day > 320 || clock.day < 60;
  if (rh && winter) {
    const d = Math.hypot(focus.x - rh.x, focus.z - rh.z);
    const w = 1 - smooth(d, 22, 45);
    if (w > 0) return { w, ...STORY_WEATHER.snowstorm, name: t("Snowstorm on Caradhras") };
  }
  // The Dawnless Day: from 10 March 3019 a darkness out of Mordor covers Gondor and Rohan, lifting on the 15th, when the
  // wind turns at the Pelennor (RotK V-1 to V-6, Appendix B).
  if (clock.year === 3019 && clock.day >= 68 && clock.day <= 74) {
    const k = (clock.day - 68) / 6;
    // (over the lands east of the Misty Mountains and south of the Brown Lands, thinning toward the west)
    const w = smooth(focus.x, -320, -120) * smooth(focus.z, -150, 50) * (1 - smooth(focus.z, 900, 1100)) * (k > 0.85 ? 1 - (k - 0.85) / 0.15 : 1);
    if (w > 0.02) return { w, ...STORY_WEATHER.dark };
  }
  return null;
}

const ids = new WeakMap();
function byId(meta, id) {
  if (!ids.has(meta)) ids.set(meta, Object.fromEntries(meta.places.map((p) => [p.id, p])));
  return ids.get(meta)[id];
}
function smooth(x, a, b) { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); }
