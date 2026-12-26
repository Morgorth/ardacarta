// "Where am I?": the map sets you down close by a place with its name hidden, and you say which it is. Five places a
// round. Two levels: for everyone, four names to choose from (two tries); for the loremaster, a finger on the small map
// (the nearer the better). Today's round is the same for everybody (drawn from the date and the map), so a score can be
// shared and compared; after it, as many free rounds as you like.
import * as THREE from "three/webgpu";
import { t } from "../../i18n.js";
import { card } from "./index.js";

const ROUNDS = 5, LEAGUE = 4.828, KEY = "ardacarta.game";
// The Third Age's places with a face of their own (on the other maps: the ones the data features).
const FAMOUS = new Set(["minas-tirith", "helms-deep", "hobbiton", "rivendell", "front-gate", "lake-town", "isengard", "barad-dur", "minas-morgul",
  "morannon", "edoras", "weathertop", "argonath", "grey-havens", "caras-galadhon", "beorns-hall", "dol-guldur", "stone-trolls", "bree", "west-gate",
  "mount-doom", "elvenking-halls", "cirith-ungol", "pelargir", "dol-amroth", "rauros", "carrock", "umbar", "fangorn", "dunharrow", "erech"].map((s) => `place/${s}`));

/** A repeatable run of chance from some words (mulberry32). */
function chance(words) {
  let h = 2166136261;
  for (const c of words) h = Math.imul(h ^ c.codePointAt(0), 16777619);
  return () => {
    h = (h + 0x6d2b79f5) | 0;
    let x = Math.imul(h ^ (h >>> 15), 1 | h);
    x = (x + Math.imul(x ^ (x >>> 7), 61 | x)) ^ x;
    return ((x ^ (x >>> 14)) >>> 0) / 4294967296;
  };
}
const shuffled = (list, rnd) => { const a = [...list]; for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; };
const dayStamp = () => { const d = new Date(); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`; };
const kept = () => { try { return JSON.parse(localStorage.getItem(KEY)) || {}; } catch { return {}; } };
const keep = (o) => { try { localStorage.setItem(KEY, JSON.stringify(o)); } catch { /* private mode */ } };

export function start(rig, { level, close }) {
  const { atlas, meta, controls, camera, heroCatalog, ATLAS, slug } = rig;
  const far = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);
  // (sorted by id: the same list, in the same order, on every device and in every language)
  let pool = meta.places.filter((p) => heroCatalog.heroFor[p.id] && (FAMOUS.has(p.id) || (ATLAS !== "third-age" && p.featured)));
  if (pool.length < 9) pool = meta.places.filter((p) => heroCatalog.heroFor[p.id]);
  pool.sort((a, b) => (a.id < b.id ? -1 : 1));

  const bar = card("game-bar");
  const fog = document.createElement("div");
  fog.className = "play-fog";
  document.body.append(fog);
  document.body.classList.add("playing");
  document.getElementById("panel").hidden = true;
  const maxDist0 = controls.maxDistance;
  let G = null, home = null, sheet = null, gone = false;
  const timers = new Set();
  const later = (fn, ms) => { const id = setTimeout(() => { timers.delete(id); if (!gone) fn(); }, ms); timers.add(id); };

  // ------------------------------------------------------------------ a round
  function begin(lv) {
    const day = dayStamp(), was = kept();
    const daily = was[lv]?.day !== day || was[lv]?.map !== `${ATLAS}/${slug}`;
    const rnd = chance(daily ? `${ATLAS}/${slug}/${day}/${lv}` : `${Math.random()}/${Date.now()}`);
    const asked = [];
    for (const p of shuffled(pool, rnd)) if (asked.length < ROUNDS && asked.every((q) => far(p, q) > 60)) asked.push(p);
    G = { lv, daily, day, i: 0, points: [], asked: asked.map((p) => ({ p, turn: rnd() * 2 - 1,
      names: shuffled([p, ...shuffled(pool.filter((q) => far(p, q) > 60 && q.label !== p.label), rnd).slice(0, 3)], rnd) })) };
    ask();
  }

  function ask() {
    const { p, turn } = G.asked[G.i];
    G.tries = 0; G.pin = null; G.told = false;
    bar.hidden = true;
    fog.classList.add("on");
    later(() => {
      const c = rig.closeUp(p, true), h = c.heading ?? turn * Math.PI;
      controls.maxDistance = maxDist0;
      rig.cycle.clock.hour = 11 + Math.abs(turn) * 5;
      rig.flyTo(c.pl.x, c.pl.z, c.dist * 1.1, 1, () => {
        home = { x: controls.target.x, z: controls.target.z, r: c.dist * 0.9 };
        controls.maxDistance = c.dist * 1.7;
      }, 30, 0, h + (c.heading === null ? 0 : turn * 0.35));
      // (the place's own model may still be on its way: the mist waits for the picture)
      later(() => { fog.classList.remove("on"); show(); }, 1900);
    }, 550);
  }

  const total = () => G.points.reduce((a, b) => a + b, 0);
  const head = () => `<div class="jt"><b>${t("Where am I?")}</b><span>${G.daily ? `${t("Today's round")} · ` : ""}${G.i + 1} / ${G.asked.length} · ${t("{n} points", { n: total() })}</span></div>`;
  const quit = `<button data-g="quit" title="${t("Leave the game")}" aria-label="${t("Leave the game")}">×</button>`;

  function show() {
    const { p, names, struck = new Set() } = G.asked[G.i], last = G.i === G.asked.length - 1;
    bar.hidden = false;
    if (G.told) {
      const pts = G.points[G.i];
      const word = G.lv === "hard" && G.leagues !== undefined && pts < 10 ? t("{n} leagues away", { n: Math.round(G.leagues) }) : pts >= 8 ? t("Well done!") : pts > 0 ? t("Not bad!") : t("Not this time.");
      bar.innerHTML = `${head()}<p class="g-answer"><b></b><span>${word} +${pts}</span></p>
        <div class="jbtn"><button class="g-main" data-g="next">${last ? t("My score") : t("Next place")} ▸</button>${quit}</div>`;
      bar.querySelector(".g-answer b").textContent = p.label;
    } else if (G.lv === "easy") {
      bar.innerHTML = `${head()}<p>${G.tries ? t("Not there. One more try!") : t("Look around, then choose: which place is this?")}</p>
        <div class="g-names">${names.map((q, k) => `<button data-k="${k}" ${struck.has(k) ? "disabled" : ""}></button>`).join("")}</div><div class="jbtn">${quit}</div>`;
      bar.querySelectorAll("[data-k]").forEach((b) => { b.textContent = names[b.dataset.k].label; b.onclick = () => choose(+b.dataset.k); });
    } else {
      bar.innerHTML = `${head()}<p>${t("Look around, then show on the map where you are.")}</p>
        <div class="jbtn"><button class="g-main" data-g="map">${t("Open the map")}</button>${quit}</div>`;
    }
    bar.querySelectorAll("[data-g]").forEach((b) => { b.onclick = () => act(b.dataset.g); });
  }

  function choose(k) {
    const a = G.asked[G.i], right = a.names[k] === a.p;
    if (!right) { (a.struck ||= new Set()).add(k); if (++G.tries < 2) { show(); return; } }
    settle(right ? (G.tries ? 5 : 10) : 0);
  }
  function settle(points) {
    G.points[G.i] = points;
    G.told = true;
    show();
  }
  function act(a) {
    if (a === "quit") close();
    else if (a === "map") openSheet();
    else if (a === "next") { if (++G.i < G.asked.length) ask(); else end(); }
    else if (a === "again") begin(G.lv);
    else if (a === "other") begin(G.lv === "easy" ? "hard" : "easy");
    else if (a === "share") share();
  }

  // ------------------------------------------------------------------ the small map, to point on (the loremaster's)
  function openSheet() {
    sheet?.remove();
    sheet = document.createElement("div");
    sheet.className = "guess-map parchment";
    sheet.innerHTML = `<canvas></canvas><div class="jbtn"><button data-s="back">${t("Look again")}</button><button class="g-main" data-s="ok" disabled>${t("I am here")}</button></div>`;
    document.body.append(sheet);
    const cv = sheet.querySelector("canvas"), dpr = Math.min(devicePixelRatio || 1, 2), k = atlas.sizeX / atlas.sizeZ;
    let w = Math.min(innerWidth - 44, 760), h = w / k;
    const most = innerHeight - 130;
    if (h > most) { h = most; w = h * k; }
    cv.style.width = `${w}px`; cv.style.height = `${h}px`;
    cv.width = w * dpr; cv.height = h * dpr;
    const c = cv.getContext("2d"), px = (x, z) => [(x / atlas.sizeX + 0.5) * cv.width, (z / atlas.sizeZ + 0.5) * cv.height];
    const paint = new Image();
    const draw = () => {
      c.clearRect(0, 0, cv.width, cv.height);
      if (paint.naturalWidth) { c.filter = "sepia(0.25) saturate(0.85) brightness(1.04)"; c.drawImage(paint, 0, 0, cv.width, cv.height); c.filter = "none"; }
      c.strokeStyle = "rgba(60, 120, 150, .75)"; c.lineWidth = dpr;
      for (const r of meta.rivers || []) { c.beginPath(); r.points.forEach(([x, z], i) => { const [u, v] = px(x, z); i ? c.lineTo(u, v) : c.moveTo(u, v); }); c.stroke(); }
      const dot = (x, z, col) => { const [u, v] = px(x, z); c.beginPath(); c.arc(u, v, 7 * dpr, 0, 7); c.fillStyle = col; c.fill(); c.lineWidth = 2 * dpr; c.strokeStyle = "#fbeedd"; c.stroke(); };
      if (G.pin && G.told) {
        const { p } = G.asked[G.i];
        c.setLineDash([5 * dpr, 4 * dpr]); c.strokeStyle = "#3b2a1a"; c.lineWidth = 2 * dpr;
        c.beginPath(); c.moveTo(...px(G.pin.x, G.pin.z)); c.lineTo(...px(p.x, p.z)); c.stroke(); c.setLineDash([]);
        dot(p.x, p.z, "#3f8a3c");
      }
      if (G.pin) dot(G.pin.x, G.pin.z, "#8c2f1c");
    };
    paint.onload = draw;
    paint.src = `${atlas.base}/paint.png`;
    draw();
    const ok = sheet.querySelector('[data-s="ok"]'), back = sheet.querySelector('[data-s="back"]');
    cv.onclick = (e) => {
      if (G.told) return;
      const r = cv.getBoundingClientRect();
      G.pin = { x: ((e.clientX - r.left) / r.width - 0.5) * atlas.sizeX, z: ((e.clientY - r.top) / r.height - 0.5) * atlas.sizeZ };
      ok.disabled = false;
      draw();
    };
    const shut = () => { sheet?.remove(); sheet = null; };
    back.onclick = shut;
    ok.onclick = () => {
      if (G.told) { shut(); return; }
      const L = G.leagues = far(G.pin, G.asked[G.i].p) / LEAGUE;
      settle(L <= 10 ? 10 : L <= 30 ? 8 : L <= 60 ? 6 : L <= 120 ? 4 : L <= 220 ? 2 : 0);
      draw();
      ok.textContent = t("Go on");
      back.hidden = true;
    };
  }

  // ------------------------------------------------------------------ the score
  const SQUARE = (p) => (p >= 10 ? "🟩" : p >= 5 ? "🟨" : p > 0 ? "🟧" : "🟥");
  function end() {
    const n = total();
    if (G.daily) {
      const o = kept(), before = o[G.lv], y = new Date(); y.setDate(y.getDate() - 1);
      const eve = `${y.getFullYear()}-${String(y.getMonth() + 1).padStart(2, "0")}-${String(y.getDate()).padStart(2, "0")}`;
      G.run = before?.day === eve ? (before.run || 1) + 1 : 1;
      o[G.lv] = { day: G.day, map: `${ATLAS}/${slug}`, score: n, run: G.run };
      keep(o);
    }
    const rank = n >= 46 ? t("As wise as Gandalf") : n >= 36 ? t("A true Ranger") : n >= 21 ? t("A hobbit who has travelled") : t("Lost in the Old Forest");
    bar.innerHTML = `<div class="jt"><b>${t("Where am I?")}</b><span>${G.daily ? t("Today's round") : t("Free round")}</span></div>
      <p class="g-score"><b>${n} / ${G.asked.length * 10}</b><span>${rank}</span></p><p class="g-grid">${G.points.map(SQUARE).join("")}</p>
      ${G.daily ? `<p class="g-note">${G.run > 1 ? t("{n} days in a row!", { n: G.run }) + " " : ""}${t("Come back tomorrow: five new places.")}</p>` : ""}
      <div class="jbtn"><button class="g-main" data-g="share">${t("Share my score")}</button><button data-g="again">${t("Play again")}</button>
      <button data-g="other">${G.lv === "easy" ? t("Harder") : t("Easier")}</button>${quit}</div>`;
    bar.querySelectorAll("[data-g]").forEach((b) => { b.onclick = () => act(b.dataset.g); });
  }
  async function share() {
    const text = `Ardacarta · ${t("Where am I?")}${G.daily ? ` · ${G.day.split("-").reverse().slice(0, 2).join("/")}` : ""}\n${G.points.map(SQUARE).join("")} ${total()}/${G.asked.length * 10}\n${rig.link({ game: G.lv })}`;
    const b = bar.querySelector('[data-g="share"]');
    try {
      if (navigator.share && matchMedia("(pointer: coarse)").matches) { await navigator.share({ text }); return; }
      await navigator.clipboard.writeText(text);
      b.textContent = t("Copied");
    } catch (e) { if (e.name !== "AbortError") b.textContent = t("It could not be copied"); }
    later(() => { if (b.isConnected) b.textContent = t("Share my score"); }, 2000);
  }

  // ------------------------------------------------------------------ the way in
  function choice() {
    bar.innerHTML = `<div class="jt"><b>${t("Where am I?")}</b><span>${t("Five places to find")}</span></div>
      <p>${t("The map sets you down somewhere, with the names hidden. Can you tell where you are?")}</p>
      <div class="g-names"><button data-l="easy">${t("Easy: four names to choose from")}</button><button data-l="hard">${t("Loremaster: show it on the map")}</button></div><div class="jbtn">${quit}</div>`;
    bar.querySelectorAll("[data-l]").forEach((b) => { b.onclick = () => begin(b.dataset.l); });
    bar.querySelector('[data-g="quit"]').onclick = close;
  }
  if (level === "easy" || level === "hard") begin(level); else choice();

  const v = new THREE.Vector3();
  return {
    stop() {
      gone = true;
      for (const id of timers) clearTimeout(id);
      controls.maxDistance = maxDist0;
      document.body.classList.remove("playing");
      bar.remove(); fog.remove(); sheet?.remove();
    },
    /** The view stays about the place: wandering off would find a name, or the sea. */
    update() {
      if (!home || rig.flying()) return;
      v.set(controls.target.x - home.x, 0, controls.target.z - home.z);
      const d = v.length();
      if (d > home.r) { v.multiplyScalar(home.r / d - 1); controls.target.add(v); camera.position.add(v); }
    },
    tap: () => true,
    pick: () => true,
    now: () => ({ params: { game: G?.lv || "easy" }, title: t("Where am I?"), sub: "Ardacarta" }),
    // (dev: the answer, for the checks)
    peek: () => G && { i: G.i, id: G.asked[G.i]?.p.id, names: G.asked[G.i]?.names.map((p) => p.id), points: G.points, daily: G.daily },
  };
}
