// The map for children: everything put away but a row of big pictures, each a place of The Hobbit and The Lord of the
// Rings to fly to, told in two or three plain sentences and read aloud (speech.js). It is set in the year of Bilbo's
// journey, TA 2941, when the dragon still flies about the Lonely Mountain: from another map it opens that one.
// The pictures (pics/*.webp) are the map's own, small; they load with this file only.
import { t, LANG } from "../../i18n.js";
import { speak, canSpeak, stopSpeaking } from "../../speech.js";
import { card } from "./index.js";

const HOME = ["third-age", "ta-2941"];
const PICS = import.meta.glob("./pics/*.webp", { eager: true, query: "?url", import: "default" });
/** [the place's short name, English name and words, French name and words, the hour of the day it looks best at,
 *  how near to come (1: as its card does), and how steeply to look down, in degrees] */
export const PLACES = [
  ["hobbiton", "Bilbo's house", "Hobbits live here. They are small, they have hairy feet, and they love to eat. Bilbo's house is under the hill, with a round green door.",
    "La maison de Bilbo", "Ici vivent les hobbits. Ils sont petits, ils ont du poil aux pieds et ils adorent manger. La maison de Bilbo est sous la colline, avec une porte ronde et verte.", 15.5, 0.6, 24],
  ["stone-trolls", "The stone trolls", "Three big trolls wanted to eat Bilbo and his friends! But Gandalf the wizard kept them talking all night. The sun came up, and they turned to stone.",
    "Les trolls de pierre", "Trois gros trolls voulaient manger Bilbo et ses amis ! Mais Gandalf le magicien les a fait parler toute la nuit. Le soleil s'est levé, et ils ont été changés en pierre.", 9, 0.55, 22],
  ["rivendell", "The house of the Elves", "Elves live here, by the waterfalls. They sing, they tell stories, and they never grow old. Anyone who is tired can rest in this house.",
    "La maison des Elfes", "Ici vivent des Elfes, près des cascades. Ils chantent, ils racontent des histoires et ils ne vieillissent jamais. Tous ceux qui sont fatigués peuvent se reposer dans cette maison.", 16, 0.75, 28],
  ["beorns-hall", "The bear man", "Beorn lives here, with his animals and his bees. By day he is a very big man. At night he can turn into a very big bear!",
    "L'homme-ours", "Ici vit Beorn, avec ses animaux et ses abeilles. Le jour, c'est un très grand homme. La nuit, il peut se changer en un très grand ours !", 15.5, 0.7, 28],
  ["elvenking-halls", "The king in the forest", "This forest is so dark that people get lost in it. There are giant spiders! The king of the Elves lives here, in a cave with a magic door.",
    "Le roi de la forêt", "Cette forêt est si sombre qu'on s'y perd. Il y a des araignées géantes ! Le roi des Elfes vit ici, dans une grotte avec une porte magique.", 13, 0.8, 24],
  ["lake-town", "The town on the water", "This town stands on the lake, on long wooden legs. People go about in boats. Bilbo came here holding on to a barrel!",
    "La ville sur l'eau", "Cette ville est posée sur le lac, sur de longues pattes en bois. On s'y promène en bateau. Bilbo est arrivé ici accroché à un tonneau !", 15.5, 0.7, 26],
  ["erebor", "The dragon's mountain", "Can you see Smaug the dragon, flying round his mountain? Inside, he sleeps on a huge heap of gold. He stole it all from the Dwarves.",
    "La montagne du dragon", "Vois-tu Smaug, le dragon, qui vole autour de sa montagne ? Dedans, il dort sur un énorme tas d'or. Il a tout volé aux Nains.", 16, 1.9, 12],
  ["fangorn", "The trees that walk", "In this old forest, some trees can walk and talk. They are called Ents. They look after the other trees, and they never, ever hurry.",
    "Les arbres qui marchent", "Dans cette vieille forêt, certains arbres marchent et parlent. On les appelle les Ents. Ils prennent soin des autres arbres et ne se pressent jamais, jamais.", 14, 0.95, 18],
  ["edoras", "The king of the horses", "The people here love horses more than anything. Their king lives at the top of the hill, in a hall with a golden roof.",
    "Le roi des chevaux", "Ici, les gens aiment les chevaux plus que tout. Leur roi vit en haut de la colline, dans une grande maison au toit d'or.", 16.5, 0.8, 24],
  ["helms-deep", "The strong castle", "When enemies come, everybody runs to this castle. It has a very thick wall, and caves behind it to hide in.",
    "Le château fort", "Quand les ennemis arrivent, tout le monde court vers ce château. Il a un mur très épais et, derrière, des grottes pour se cacher.", 14, 0.5, 26],
  ["minas-tirith", "The white city", "This city has seven walls, one above the other, and a white tower at the top. Can you count the walls?",
    "La cité blanche", "Cette cité a sept murs, l'un au-dessus de l'autre, et une tour blanche tout en haut. Est-ce que tu peux compter les murs ?", 15.5, 0.85, 22],
  ["argonath", "The two stone kings", "Two giant kings made of stone stand on each side of the river. They hold up a hand to say: stop! Boats look tiny beside them.",
    "Les deux rois de pierre", "Deux rois géants en pierre se tiennent de chaque côté du fleuve. Ils lèvent la main pour dire : halte ! À côté d'eux, les bateaux sont tout petits.", 14, 0.7, 18],
  ["mount-doom", "The mountain of fire", "This mountain is full of fire. A bad ring was made here, long ago. It is also the only place where the ring can melt.",
    "La montagne de feu", "Cette montagne est pleine de feu. C'est ici qu'un anneau méchant a été fabriqué, il y a longtemps. C'est aussi le seul endroit où il peut fondre.", 16.5, 1, 20],
  ["grey-havens", "The harbour of ships", "White ships leave from here. They sail far, far over the sea, to a land where the Elves live happily.",
    "Le port des bateaux", "Des bateaux blancs partent d'ici. Ils vont loin, très loin sur la mer, vers un pays où les Elfes vivent heureux.", 17.5, 0.75, 22],
];

export function start(rig, { place, close, open }) {
  if (rig.ATLAS !== HOME[0] || rig.slug !== HOME[1]) {
    const u = new URL(location.pathname, location.origin);
    u.searchParams.set("atlas", HOME[0]); u.searchParams.set("when", HOME[1]); u.searchParams.set("kids", "1");
    location.href = u.href;
    return { stop() {} };
  }
  const { cycle, weather, meta } = rig;
  const list = PLACES.map(([id, en, enW, fr, frW, hour, near, tilt]) => ({ id, near, tilt, name: LANG === "fr" ? fr : en, words: LANG === "fr" ? frW : enW, hour,
    pl: meta.places.find((p) => p.id === `place/${id}`), pic: PICS[`./pics/${id}.webp`] })).filter((p) => p.pl);
  const was = { mode: weather.mode, enabled: weather.enabled, hour: cycle.clock.hour };
  document.body.classList.add("kids");
  document.getElementById("panel").hidden = true;
  const bar = card("kids-bar");
  let at = null, aloud = canSpeak, night = false, storm = false;
  const icon = (d) => `<svg viewBox="0 0 24 24" aria-hidden="true">${d}</svg>`;
  bar.innerHTML = `<div class="k-told" aria-live="polite"><div><b></b><p></p></div></div>
    <div class="k-tiles">${list.map((p, i) => `<button data-i="${i}" aria-pressed="false">${p.pic ? `<img src="${p.pic}" alt="" draggable="false">` : ""}<span>${p.name}</span></button>`).join("")}</div>
    <div class="k-row">
      <button data-k="luck">${icon('<rect x="4" y="4" width="16" height="16" rx="4"/><circle cx="9" cy="9" r="1.4" fill="currentColor"/><circle cx="15" cy="15" r="1.4" fill="currentColor"/><circle cx="15" cy="9" r="1.4" fill="currentColor"/><circle cx="9" cy="15" r="1.4" fill="currentColor"/>')}<span>${t("Surprise!")}</span></button>
      <button data-k="night" aria-pressed="false">${icon('<path d="M19 14.5A8 8 0 0 1 9.5 5 8 8 0 1 0 19 14.5z" fill="currentColor"/>')}<span>${t("Night")}</span></button>
      <button data-k="storm" aria-pressed="false">${icon('<path d="M7 14a4 4 0 0 1 .5-8A5.5 5.5 0 0 1 18 8a3 3 0 0 1 0 6z"/><path d="m12 13-3 4h4l-2 4" />')}<span>${t("Storm")}</span></button>
      <button data-k="game">${icon('<circle cx="11" cy="11" r="6.5"/><path d="m16 16 5 5M11 13.5v.1M9.3 9.2a1.8 1.8 0 1 1 2.6 1.6c-.6.3-.9.6-.9 1.2"/>')}<span>${t("Play")}</span></button>
      ${canSpeak ? `<button data-k="voice" aria-pressed="true">${icon('<path d="M4 9.5v5h3.5L12 18.5v-13L7.5 9.5z" fill="currentColor"/><path d="M15 9a4 4 0 0 1 0 6M17.5 6.5a8 8 0 0 1 0 11"/>')}<span>${t("Voice")}</span></button>` : ""}
      <button data-k="quit">${icon('<path d="m6 6 12 12M18 6 6 18"/>')}<span>${t("Leave")}</span></button>
    </div>`;
  const told = bar.querySelector(".k-told"), tiles = bar.querySelector(".k-tiles");
  const press = (k, on) => bar.querySelector(`[data-k="${k}"]`)?.setAttribute("aria-pressed", String(on));
  const say = (name, words) => {
    told.querySelector("b").textContent = name;
    told.querySelector("p").textContent = words;
    if (aloud) speak(`${name}. ${words}`);
  };
  const hourFor = (p) => (night ? 23 : p ? p.hour : 11);

  function go(i) {
    const p = list[i];
    at = i;
    tiles.querySelectorAll("[data-i]").forEach((b) => b.setAttribute("aria-pressed", String(+b.dataset.i === i)));
    const b = tiles.querySelector(`[data-i="${i}"]`);
    tiles.scrollTo({ left: b.offsetLeft - (tiles.clientWidth - b.offsetWidth) / 2, behavior: "smooth" });
    say(p.name, p.words);
    cycle.clock.hour = hourFor(p);
    const c = rig.closeUp(p.pl, true);
    // (upright, further back; Treebeard's hill less so, beyond some 40 km its piece gives way to the forest: the eye
    // looks past it instead, so that the head stands clear of the top)
    const up = innerWidth < innerHeight, ent = up && p.id === "fangorn";
    rig.flyTo(c.pl.x, c.pl.z - (ent ? 8 : 0), c.dist * p.near * (ent ? 1.25 : up ? 1.5 : 1), 2600, null, p.tilt, 0, c.heading);
  }
  // a finger sweeps the row (the browser's own scroll on touch; with a mouse, a drag or the wheel)
  tiles.addEventListener("wheel", (e) => { tiles.scrollLeft += e.deltaY + e.deltaX; e.preventDefault(); }, { passive: false });
  bar.addEventListener("click", (e) => {
    const b = e.target.closest("button");
    if (!b) return;
    if (b.dataset.i) { go(+b.dataset.i); return; }
    const k = b.dataset.k;
    if (k === "luck") { let i; do i = Math.floor(Math.random() * list.length); while (i === at && list.length > 1); go(i); }
    else if (k === "night") { night = !night; press(k, night); cycle.clock.hour = hourFor(list[at]); }
    else if (k === "storm") { storm = !storm; press(k, storm); weather.enabled = storm || was.enabled; weather.mode = storm ? "storm" : was.mode; }
    else if (k === "voice") { aloud = !aloud; press(k, aloud); if (aloud && at !== null) speak(`${list[at].name}. ${list[at].words}`); else stopSpeaking(); }
    else if (k === "game") open("game", { level: "easy" });
    else if (k === "quit") close();
  });
  const first = list.findIndex((p) => p.id === place);
  if (first >= 0) go(first);
  // (no voice before a first touch: browsers keep it silent)
  else { told.querySelector("b").textContent = t("Where shall we go?"); told.querySelector("p").textContent = t("Touch a picture, and we fly there!"); }

  return {
    stop() {
      stopSpeaking();
      document.body.classList.remove("kids");
      weather.mode = was.mode; weather.enabled = was.enabled;
      if (night) cycle.clock.hour = was.hour;
      bar.remove();
    },
    tap: () => true,                                     // (no cards with long words over it)
    pick: () => true,
    now: () => ({ params: { kids: at === null ? 1 : list[at].id }, title: at === null ? t("Middle-earth for children") : list[at].name, sub: "Ardacarta" }),
  };
}
