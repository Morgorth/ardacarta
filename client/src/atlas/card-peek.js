// On a phone the story card (journeys, battles, the realms, the stars) shows little of itself: its title, the moment's
// name and the first sentence of its tale, so the map keeps the screen. "More" opens the whole card (the tale, the
// legend, the timeline), "less" folds it again; the choice holds from moment to moment and story to story, for the visit.
// On a wide screen the card is whole and nothing here shows.
import { t } from "../i18n.js";

let open = false;

/** The first sentence of a text, and the rest (a sentence ends at . ! ? or … before a capital, a digit or a quote). */
export function firstSentence(s) {
  const m = /[.!?…]["”»)]*\s+(?=[«"“(\p{Lu}\d])/u.exec(s);
  return m && m.index > 12 ? [s.slice(0, m.index + m[0].length), s.slice(m.index + m[0].length)] : [s, ""];
}

function set(v) {
  open = v;
  document.body.classList.toggle("cards-open", v);
  for (const b of document.querySelectorAll(".journey-bar .peek-tog")) label(b);
}

function label(b) {
  b.textContent = open ? `${t("less")} ▴` : `${t("more")} ▾`;
  b.setAttribute("aria-expanded", String(open));
}

/** The card's tale, after each time the card is drawn: its first sentence, the rest that folds, and the button. */
function dress(bar) {
  const p = [...bar.querySelectorAll(":scope > p")].find((x) => !x.classList.contains("gloss") && !x.classList.contains("away"));
  if (!p || p.dataset.peek) return;
  p.dataset.peek = "1";
  let folds = !!bar.querySelector(":scope > .blegend, :scope > .rtl, :scope > .gloss, :scope > .away, :scope > .stars-up, :scope > .told");
  if (!p.children.length) {
    const [lead, rest] = firstSentence(p.textContent.trim());
    if (rest) {
      p.textContent = "";
      const r = document.createElement("span");
      r.className = "peek-rest";
      r.textContent = rest;
      p.append(lead, r);
      folds = true;
    }
  } else folds = true;              // (a tale with markup in it: cut short by its lines instead)
  if (p.textContent.length > 150) folds = true;
  p.onclick = () => { if (!open) set(true); };
  const row = bar.querySelector(":scope > .jbtn");
  if (!folds || !row) return;
  const b = document.createElement("button");
  b.className = "peek-tog";
  b.onclick = () => set(!open);
  label(b);
  row.prepend(b);
}

/** Folds this card on a phone, whatever draws it, each time it is drawn. */
export function peekOnPhone(bar) {
  new MutationObserver(() => dress(bar)).observe(bar, { childList: true });
  dress(bar);
}
