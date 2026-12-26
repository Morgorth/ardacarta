// The short name a journey, a battle or a story of the realms goes by in a link to it (?journey=there-and-back-again,
// ?battle=nirnaeth-arnoediad, ?realms=gondor-and-rohan): share.js writes these links, main.js opens them, and the
// website's pages (scripts/build-pages.mjs) use them too. From its id, or for the realms' stories (no id) its English title.
export const slugOf = (x) => (x.id ? x.id.replace(/^.*\//, "") : String(x.title?.en ?? x.title).normalize("NFD")
  .replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, ""));

/** The list's entry with that short name, and the stop asked for (counted from 1 in a link, from 0 in the code). */
export function findStory(list, slug, stop, count) {
  const k = list.findIndex((x) => slugOf(x) === slug);
  if (k < 0) return null;
  const n = Math.round(Number(stop)) || 1;
  return { k, story: list[k], i: Math.min(Math.max(n, 1), count(list[k])) - 1 };
}
