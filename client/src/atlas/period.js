// The map's pieces at the date of a moment of the political map (realms.js): the cities of Arnor and Osgiliath whole
// before their ruin, Minas Ithil before it became Minas Morgul, Carn Dûm while Angmar stood, no Shire before the
// Hobbits came, no Edoras before the Golden Hall was built. The rules are the realm file's `pieces` (data/realms,
// pipeline/realms.py; docs/REALMS.md). Each names its place(s) or a spot, and states: the first whose `from`
// (inclusive) and `until` (exclusive) hold the moment's year wins; its `model` is a catalogue model, null for none,
// absent for the map's own piece; its `label` names the place so at that date.
//
// The pieces for other dates are loaded the first time the political map is opened (settlements.addPieces) and placed
// hidden; a moment hides the map's own pieces it replaces and shows its own; closing the map puts the map's back.
import { yearsOf, SCALE } from "./heroes.js";
import { LANG } from "../i18n.js";

const L = (o) => (o && typeof o === "object" ? o[LANG] ?? o.en : o ?? "");

/** A moment's date ("TA 1601–1640", "TA 3019 – FoA 1") as years since the First Age began: its last year. */
export function momentYears(date) {
  let era = "TA", last = null;
  for (const m of String(date).matchAll(/(TA|FoA)?\s*(\d+)/g)) {
    if (m[1]) era = m[1];
    last = `${era} ${m[2]}`;
  }
  return last ? yearsOf(last) : null;
}

/** Small level pads under the kits the political map sets where the map has no place (a town of Cardolan, a fort on
 * the Weather Hills): without one their flat ground disc hangs pale over the slope. Too small to see without them. */
export function periodPads(meta, catalog) {
  const pads = [];
  for (const r of meta.history?.pieces || []) {
    if (!r.kit || !r.at) continue;
    const s = r.states.find((q) => q.model && catalog.byId[q.model]);
    if (!s) continue;
    const R = Math.max(...(catalog.byId[s.model].size_m || [300, 300])) / 2 * SCALE;
    pads.push({ id: `period/${r.id}`, x: r.at[0], z: r.at[1], R, rIn: R * 1.3, rOut: R * 2.4, last: false, sink: 0,
      front: null, behind: 0.62, back: null, riverCore: 0, ground: null, level: true, shape: null, over: null });
  }
  return pads;
}

const holds = (s, ys) => (!s.from || ys >= yearsOf(s.from)) && (!s.until || ys < yearsOf(s.until));

/**
 * @param settlements the map's pieces (settlements.js)
 * @param catalog the hero catalogue (heroes.js loadHeroCatalog)
 * @param names the map's place names (main.js): { rename(id, text|null), hide(id, on), add(id, text, x, z) }
 * @param onYear called with each moment's years, and null when the map's own date comes back (walls.js `date`)
 */
export function buildPeriod(atlas, settlements, catalog, names, onYear = () => {}) {
  const rules = atlas.meta.history?.pieces || [];
  if (!rules.length) return null;
  const claimed = new Set(rules.flatMap((r) => r.places || []));
  // Each rule's pieces on this map: its places' own pieces, or every kit (and, if `heroes`, hero) piece of its culture.
  const baseOf = new Map();
  for (const r of rules) {
    let list;
    if (r.culture) {
      list = settlements.pieces().filter((pc) => !pc.period && pc.culture === r.culture && (r.heroes || !pc.hero)
        && !(r.except || []).includes(pc.id) && !claimed.has(pc.id));
    } else list = (r.places || []).map((id) => settlements.pieceFor(id)).filter(Boolean);
    baseOf.set(r, list);
  }
  const hero = (r, s) => !(r.kit || s.kit);
  // Where each rule's own pieces stand: on its places' pieces, or at its spot (with its first place's facing and size).
  function spots(r) {
    const base = baseOf.get(r);
    if (base.length) return base.map((pc) => ({ id: pc.id, x: pc.x, z: pc.z, culture: pc.culture }));
    if (!r.at) return [];
    return [{ id: r.places?.[0] || `period/${r.id}`, x: r.at[0], z: r.at[1] }];
  }
  const alts = new Map();      // `${rule.id}|${model}` -> [pieces]
  let ready = null;
  function prepare() {
    if (ready) return ready;
    const want = [];
    for (const r of rules) {
      for (const s of r.states) {
        if (!s.model || !catalog.byId[s.model]) continue;
        const key = `${r.id}|${s.model}`;
        if (alts.has(key)) continue;
        // (no piece of its own where the map's piece is already this model)
        const at = spots(r).filter((p) => settlements.pieceFor(p.id)?.model !== s.model);
        alts.set(key, []);
        for (const p of at) want.push({ ...p, model: s.model, hero: hero(r, s), key });
      }
    }
    ready = settlements.addPieces(want).then((made) => {
      // (addPieces hands back its pieces in no set order: match them to their rule by model and spot)
      for (const w of want) {
        const pc = made.find((q) => q.model === w.model && Math.abs(q.x - w.x) < 1e-6 && Math.abs(q.z - w.z) < 1e-6 && !q.taken);
        if (pc) { pc.taken = true; alts.get(w.key).push(pc); }
      }
    });
    return ready;
  }
  const added = new Map();       // rule id -> name made for a place the map does not have
  let year = null;

  function apply(ys) {
    for (const r of rules) {
      const s = ys === null ? null : r.states.find((q) => holds(q, ys));
      const base = baseOf.get(r);
      const keep = !s || !("model" in s);                     // (the map's own piece)
      for (const pc of base) settlements.setGone(pc, !(keep || pc.model === s.model));
      for (const [key, list] of alts) {
        if (!key.startsWith(`${r.id}|`)) continue;
        const on = !keep && s.model && key === `${r.id}|${s.model}`;
        for (const pc of list) settlements.setGone(pc, !on);
      }
      // names: renamed at this date, hidden with their piece, given to a place the map does not have
      for (const id of r.places || base.map((pc) => pc.id)) {
        if (!settlements.pieceFor(id)) continue;
        names.rename(id, s?.label ? L(s.label) : null);
        names.hide(id, !!s && "model" in s && s.model === null);
      }
      if (r.label && !base.length && r.at) {
        const shown = !!s && !!s.model;
        if (shown && !added.has(r.id)) added.set(r.id, names.add(r.places?.[0] || `period/${r.id}`, L(r.label), r.at[0], r.at[1]));
        added.get(r.id)?.show(shown);
      }
    }
  }
  return {
    /** Set the pieces to a moment's date (years since the First Age began). */
    show(ys) {
      year = ys;
      settlements.boost = 1.5;
      onYear(ys);
      prepare().then(() => { if (year !== null) apply(year); });
      apply(ys);
    },
    /** The map's own pieces again (the political map closed). */
    reset() {
      year = null;
      settlements.boost = 1;
      onYear(null);
      apply(null);
    },
  };
}
