// Turn a Tolkien Gateway intro into a short summary that is safe to show.
//
// Tolkien Gateway's CC BY-SA 4.0 licence covers its editors' own prose, not the words of
// J.R.R. Tolkien that its articles quote. So we show at most a couple of sentences of the
// editors' summary, drop any sentence that carries a quotation, skip verse, and link to the
// full article for the rest. Keep in sync with summariseTG() in web/app.js.

const MAX_SENTENCES = 2;
const MAX_CHARS = 320;
// A quotation: text in straight or curly double quotes running to five words or more.
// Shorter quoted spans ("the Shire", "Strider") are names or glosses and stay.
const LONG_QUOTE = /["“”]\s*(?:\S+\s+){4,}\S*?\s*["“”]/;
// Initials and abbreviations that end in a full stop without ending the sentence.
const NO_BREAK = /(?:\b[A-Z]|\b(?:c|ca|cf|e\.g|i\.e|vol|ch|pp?|St|Mt|Mr|Dr))\.$/;

function sentences(text) {
  const parts = text.split(/(?<=[.!?]["”’)]?)\s+(?=["“(]?[A-Z0-9])/);
  const out = [];
  for (const p of parts) {
    if (out.length && NO_BREAK.test(out[out.length - 1])) out[out.length - 1] += ` ${p}`;
    else out.push(p);
  }
  return out;
}

export function summariseTG(extract) {
  // Prose paragraphs only: verse and quoted epigraphs come through as short lines without a full stop.
  const prose = String(extract || "").split(/\n+/).map((p) => p.trim())
    .filter((p) => p.length >= 60 && /[.!?]["”)]?$/.test(p));
  const kept = [];
  for (const s of prose.flatMap(sentences)) {
    if (LONG_QUOTE.test(s)) continue;
    if (kept.length && kept.join(" ").length + s.length + 1 > MAX_CHARS) break;
    kept.push(s);
    if (kept.length >= MAX_SENTENCES) break;
  }
  let text = kept.join(" ");
  if (text.length > MAX_CHARS) text = `${text.slice(0, MAX_CHARS).replace(/\s+\S*$/, "")}…`;
  return text;
}
