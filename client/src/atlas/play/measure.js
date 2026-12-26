// "How far is it?": two places, and the map draws the way between them, in the books' leagues (three miles), with the
// days it takes on foot, by pony, with the Riders of Rohan and on an Eagle's back. The way on the ground follows the
// map's roads where they are no great detour (travel.js, as the journeys do); the Eagles go straight.
//
// The paces (leagues a day). From the text: Aragorn, Legolas and Gimli ran forty-five leagues in four days (TT III-2);
// the Rohirrim rode the hundred leagues and two from Edoras to Minas Tirith in five days (RotK V-3, Appendix B). A
// hobbit's steady walk, a pony's day and the Eagles' are ours, set beside those.
import * as THREE from "three/webgpu";
import { t, FR } from "../../i18n.js";
import { arrowMesh, zoomW } from "../battles.js";
import { makeRouter } from "../travel.js";
import { card, short } from "./index.js";

const LEAGUE = 4.828, MILE = 1.609344;
const PACES = [["🚶", t("On foot, at a hobbit's pace"), 6], ["🐴", t("On a pony"), 9], ["🏃", t("Running, like the Three Hunters"), 11.25], ["🐎", t("With the Riders of Rohan"), 20]];
const EAGLE = ["🦅", t("On an Eagle's back"), 110], SHIP = ["⛵", t("By ship, with a fair wind"), 40];
const LINE = { colour: "#a8321c", edge: "#fbeedd" };
const fold = (s) => String(s).normalize("NFD").replace(/\p{M}/gu, "").toLowerCase().trim();
const num = (n) => new Intl.NumberFormat(FR ? "fr-FR" : "en-GB", { maximumFractionDigits: n < 10 ? 1 : 0 }).format(n);

export function start(rig, { from, to, close }) {
  const { atlas, meta, controls, camera, scene } = rig;
  const bar = card("measure-bar");
  const group = new THREE.Group();
  scene.add(group);
  const layer = document.createElement("div");
  layer.className = "battle-marks measure-marks";
  (document.getElementById("labels") || rig.canvas).after(layer);
  const route = makeRouter(meta);
  const places = meta.places.filter((p) => p.label);
  const byName = new Map(places.map((p) => [fold(p.label), p]));
  /** A place from a link's word: its short name, or "@x,z" for a spot with no name. */
  const read = (w) => {
    if (!w) return null;
    const m = /^@(-?[\d.]+),(-?[\d.]+)$/.exec(w);
    if (m) return spot(+m[1], +m[2]);
    return places.find((p) => short(p) === w) || null;
  };
  const spot = (x, z) => (Math.abs(x) < atlas.sizeX / 2 && Math.abs(z) < atlas.sizeZ / 2 ? { id: null, label: t("this spot"), x, z } : null);
  const word = (p) => (p.id ? short(p) : `@${p.x.toFixed(1)},${p.z.toFixed(1)}`);

  const S = { a: read(from) || (to ? null : places.find((p) => p.id === "place/hobbiton") || null), b: read(to), slot: "b" };
  if (!S.a) S.slot = "a";
  let marks = [], line = null, result = null;

  bar.innerHTML = `<div class="jt"><b>${t("How far is it?")}</b><span></span></div>
    <div class="m-ends"><label><span>${t("From")}</span><input data-end="a" list="m-places" autocomplete="off" spellcheck="false" placeholder="${t("a place, or a tap on the map")}"></label>
    <label><span>${t("To")}</span><input data-end="b" list="m-places" autocomplete="off" spellcheck="false" placeholder="${t("a place, or a tap on the map")}"></label></div>
    <datalist id="m-places"></datalist><div class="m-out"></div>
    <div class="jbtn"><button data-m="swap" title="${t("The other way round")}" aria-label="${t("The other way round")}">⇅</button><button data-m="share">${t("Share")}</button><button data-m="quit" title="${t("Close")}" aria-label="${t("Close")}">×</button></div>`;
  bar.querySelector("datalist").append(...[...new Set(places.map((p) => p.label))].sort((a, b) => a.localeCompare(b)).map((n) => { const o = document.createElement("option"); o.value = n; return o; }));
  const input = (k) => bar.querySelector(`[data-end="${k}"]`), out = bar.querySelector(".m-out");
  for (const k of ["a", "b"]) {
    const i = input(k);
    for (const ev of ["keydown", "keyup"]) i.addEventListener(ev, (e) => e.stopPropagation());
    i.onfocus = () => { S.slot = k; i.select(); };
    i.onchange = () => { const p = byName.get(fold(i.value)); if (p) set(k, p); else show(); };
    // (a name picked from the list counts at once, without leaving the field)
    i.oninput = (e) => { if (e.inputType && e.inputType !== "insertReplacementText") return; const p = byName.get(fold(i.value)); if (p) { set(k, p); i.blur(); } };
  }
  bar.querySelector('[data-m="quit"]').onclick = close;
  bar.querySelector('[data-m="share"]').onclick = () => dispatchEvent(new CustomEvent("ardacarta:share"));
  bar.querySelector('[data-m="swap"]').onclick = () => { [S.a, S.b] = [S.b, S.a]; draw(false); };

  function set(k, p) {
    S[k] = p;
    S.slot = k === "a" && !S.b ? "b" : k === "a" ? "b" : "b";
    draw(true);
  }

  /** How much of a way lies on the sea. */
  const atSea = (pts) => {
    let wet = 0, n = 0;
    for (let i = 1; i < pts.length; i++) {
      const [ax, az] = pts[i - 1], [bx, bz] = pts[i], d = Math.hypot(bx - ax, bz - az), m = Math.max(1, Math.round(d / 4));
      for (let k = 0; k < m; k++) { n += d / m; if (atlas.biomeNames[atlas.biomeAt(ax + (bx - ax) * k / m, az + (bz - az) * k / m)] === "ocean") wet += d / m; }
    }
    return n ? wet / n : 0;
  };
  const length = (pts) => pts.reduce((s, p, i) => (i ? s + Math.hypot(p[0] - pts[i - 1][0], p[1] - pts[i - 1][1]) : 0), 0);
  const time = (leagues, pace) => {
    const d = leagues / pace;
    if (d < 0.12) return t("about an hour");
    if (d < 0.9) return t("{n} hours", { n: Math.max(2, Math.round(d * 10)) });         // (a day's going is some ten hours)
    const n = d < 10 ? Math.round(d * 2) / 2 : Math.round(d);
    return n <= 1 ? t("a day") : t("{n} days", { n: num(n) });
  };

  function clear() {
    if (line) { group.remove(line.mesh); line.mesh.geometry.dispose(); line.mesh.material.dispose(); line = null; }
    layer.replaceChildren();
    marks = [];
    result = null;
  }
  function draw(fly) {
    clear();
    for (const [k, p] of [["a", S.a], ["b", S.b]]) if (p) {
      const el = document.createElement("div");
      el.className = "bmark on m-mark";
      el.innerHTML = `<i class="${k}"></i><span></span>`;
      el.querySelector("span").textContent = p.label;
      layer.append(el);
      marks.push({ el, id: p.id, v: new THREE.Vector3(p.x, atlas.heightAt(p.x, p.z) + 0.4, p.z) });
    }
    if (S.a && S.b && Math.hypot(S.a.x - S.b.x, S.a.z - S.b.z) > 0.3) {
      const A = [S.a.x, S.a.z], B = [S.b.x, S.b.z], straight = Math.hypot(A[0] - B[0], A[1] - B[1]);
      let way = route(A, B, "walk");
      const sea = atSea(way), byShip = sea > 0.04;
      if (byShip) way = [A, [(A[0] + B[0]) / 2, (A[1] + B[1]) / 2], B];
      const road = byShip ? straight : length(way);
      result = { straight: straight / LEAGUE, road: road / LEAGUE, byShip };
      line = arrowMesh(atlas, { path: way, w: THREE.MathUtils.clamp(road / MILE / 75, 0.12, 5), kind: "retreat" }, LINE);
      group.add(line.mesh);
      line.t0 = performance.now();
      if (fly) {
        // (both ends in what the card leaves free: beside it on a wide screen, above it on a phone)
        const P = way.concat([A, B]), xs = P.map((p) => p[0]), zs = P.map((p) => p[1]);
        const x0 = Math.min(...xs), x1 = Math.max(...xs), z0 = Math.min(...zs), z1 = Math.max(...zs), foot = innerWidth < innerHeight;
        show();
        const r = bar.getBoundingClientRect(), W = innerWidth, H = innerHeight;
        const left = foot ? W * 0.12 : r.right + 40, right = W * 0.88 - (foot ? 0 : 60), top = foot ? 80 : 70, low = foot ? r.top - 30 : H - 90;
        const span = Math.max((z1 - z0) / Math.max((low - top) / H, 0.2), (x1 - x0) / Math.max((right - left) / W, 0.25) / (W / H), 14);
        const dist = THREE.MathUtils.clamp(span / 2 / Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)), 14, controls.maxDistance);
        const dx = span * ((left + right) / 2 - W / 2) / H, dz = span * ((top + low) / 2 - H / 2) / H;
        rig.flyTo((x0 + x1) / 2 - dx, (z0 + z1) / 2 - dz, dist, 2200, null, 60, 0, 0);
      }
    } else if (fly && (S.a || S.b)) {
      const p = S.b || S.a;
      rig.flyTo(p.x, p.z, Math.max(120, Math.min(600, camera.position.distanceTo(controls.target))), 1500, null, 55, 0, 0);
    }
    show();
  }
  const dist = (L) => (FR ? t("{l} leagues ({k} km)", { l: num(L), k: num(L * LEAGUE) }) : `${num(L)} leagues (${num(L * 3)} miles, ${num(L * LEAGUE)} km)`);
  function show() {
    for (const k of ["a", "b"]) if (document.activeElement !== input(k) || S[k]) input(k).value = S[k]?.label ?? "";
    bar.querySelector('[data-m="share"]').hidden = !result;
    if (!result) { out.innerHTML = `<p>${S.a ? t("Now tap a place on the map, or type its name.") : t("Tap a place on the map, or type its name.")}</p>`; return; }
    const { straight, road, byShip } = result, rows = byShip ? [[SHIP, road]] : PACES.map((p) => [p, road]);
    out.innerHTML = `<p class="m-far"><b>${dist(byShip ? straight : road)}</b>${byShip ? ` <span>${t("over the sea")}</span>` : road > straight * 1.04 ? ` <span>${t("as the crow flies: {n} leagues", { n: num(straight) })}</span>` : ""}</p>
      <ul>${[...rows, [EAGLE, straight]].map(([[ico, name, pace], L]) => `<li><i>${ico}</i><span>${name}</span><b>${time(L, pace)}</b></li>`).join("")}</ul>
      <p class="jsrc">${byShip ? t("The paces are ours.") : t("The runners' pace is from The Two Towers III-2, the Riders' from The Return of the King V-3; the others are ours.")}</p>`;
  }
  draw(!!(S.a && S.b));

  const v = new THREE.Vector3();
  return {
    stop() { clear(); scene.remove(group); layer.remove(); bar.remove(); },
    tap(x, y) {
      const L = rig.labelAt(x, y), id = L ? null : rig.pieceAt(x, y);
      const pl = L ? places.find((p) => p.id === L.pl.id) || { id: null, label: L.pl.label, x: L.pos.x, z: L.pos.z } : id && places.find((p) => p.id === id);
      const g = pl ? null : rig.groundUnder(x, y);
      const p = pl || (g && spot(g.x, g.z));
      if (p) set(S.slot, p);
      return true;
    },
    pick(pl) { set(S.slot, pl); return true; },
    update() {
      zoomW.value = THREE.MathUtils.clamp(camera.position.distanceTo(controls.target) / 700, 0.7, 3);
      if (line) line.grow.value = Math.min(1, (performance.now() - line.t0) / 2600);
      for (const m of marks) {
        v.copy(m.v).project(camera);
        const vis = v.z < 1 && Math.abs(v.x) < 1.05 && Math.abs(v.y) < 1.05, x = (v.x + 1) / 2 * innerWidth, y = (1 - v.y) / 2 * innerHeight;
        m.el.style.visibility = vis ? "" : "hidden";
        if (!vis) continue;
        m.el.lastChild.hidden = !!m.id && rig.named(m.id);       // (the map's own name is there already)
        m.el.classList.toggle("left", x + m.el.offsetWidth > innerWidth - 8);
        m.el.style.transform = `translate(${x.toFixed(1)}px, ${y.toFixed(1)}px)`;
      }
    },
    now: () => result && { params: { from: word(S.a), to: word(S.b) }, title: `${S.a.label} → ${S.b.label}`,
      sub: `${t("{n} leagues", { n: num(result.road) })} · ${result.byShip ? `${SHIP[1]}${FR ? " : " : ": "}${time(result.road, SHIP[2])}` : `${PACES[0][1]}${FR ? " : " : ": "}${time(result.road, PACES[0][2])}`}` },
    peek: () => result,
  };
}
