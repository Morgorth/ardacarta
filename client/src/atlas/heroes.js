// The map-scale model catalogues (free peoples, shadow) shared by the terrain, which
// levels a pad under heroes that bring their own landform, and by the settlements.

export const SCALE = 0.012;        // scene units (km) per metre: town kits, ~12x life size
export const HERO_SCALE = 0.018;   // hero pieces read as landmarks

// Heroes modelled on their own ground (a hill, a rock, a ring-wall, a dell) that need
// level land under them. Heroes cut into a cliff or set in water keep the terrain as is.
export const PADDED = new Set([
  "place/edoras", "place/minas-tirith", "place/hobbiton", "place/bree", "place/caras-galadhon",
  "place/beorns-hall", "place/isengard", "place/dol-guldur", "place/weathertop", "place/fornost",
  "place/barad-dur", "place/rivendell", "place/dale", "place/dale-ruins", "place/ravenhill", "place/erech",
]);

export async function loadHeroCatalog() {
  const lists = await Promise.all(["free", "shadow"].map(async (k) => {
    try {
      const r = await fetch(new URL(`../assets/models/map/${k}/catalog.json`, import.meta.url));
      return r.ok ? (await r.json()).map((e) => ({ ...e, dir: k })) : [];
    } catch { return []; }
  }));
  const all = lists.flat();
  const byId = Object.fromEntries(all.map((e) => [e.id, e]));
  const heroFor = Object.fromEntries(all.filter((e) => e.hero_for).flatMap((e) =>
    (Array.isArray(e.hero_for) ? e.hero_for : [e.hero_for]).map((h) => [h, e.id])));
  return { all, byId, heroFor };
}

// Ground laid under a pad (default: the land as it is).
const GRASS = new Set(["place/edoras", "place/minas-tirith", "place/hobbiton", "place/bree", "place/caras-galadhon",
  "place/beorns-hall", "place/weathertop", "place/fornost", "place/rivendell", "place/dale", "place/dale-ruins",
  "place/ravenhill", "place/erech"]);

/** Level pads (km) under padded heroes: flat inside `rIn`, blending back by `rOut`. */
export function heroPads(places, catalog) {
  const pads = [];
  for (const pl of places) {
    const id = catalog.heroFor[pl.id];
    if (!id || !PADDED.has(pl.id)) continue;
    const size = catalog.byId[id].size_m || [400, 400];
    const R = Math.max(size[0], size[1]) / 2 * HERO_SCALE;
    pads.push({ id: pl.id, x: pl.x, z: pl.z, rIn: R * 0.6, rOut: R * 1.25, ground: GRASS.has(pl.id) ? "grass" : null });
  }
  return pads;
}
