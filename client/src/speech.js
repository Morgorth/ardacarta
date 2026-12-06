// Reading aloud with the browser's own speech (for children not yet reading): in the page's language (i18n.js), a
// British English or a French voice where there is one, a little slower than the default. One utterance at a time: a
// new one cuts off the last.
import { FR } from "./i18n.js";

const synth = typeof speechSynthesis !== "undefined" ? speechSynthesis : null;

export const canSpeak = !!synth;

function pickVoice() {
  const vs = synth ? synth.getVoices() : [];
  // (French: a voice of France before a Canadian or a Belgian one; among them a natural ("Natural", "Premium",
  // "Enhanced", Google) voice before the plain robotic one)
  const good = (v) => /natural|premium|enhanced|google|neural/i.test(v.name);
  const best = (list) => list.find(good) || list[0] || null;
  if (FR) return best(vs.filter((v) => /^fr[-_]FR/i.test(v.lang))) || best(vs.filter((v) => /^fr/i.test(v.lang)));
  return best(vs.filter((v) => /en[-_]GB/i.test(v.lang))) || vs.find((v) => /^en/i.test(v.lang)) || null;
}

/** Speak `text`, cutting off whatever was being read; `onEnd` when it finishes (not when cut off). */
export function speak(text, onEnd) {
  if (!synth) return;
  synth.cancel();
  if (!text) return;
  const u = new SpeechSynthesisUtterance(text);
  const v = pickVoice();
  if (v) { u.voice = v; u.lang = v.lang; } else u.lang = FR ? "fr-FR" : "en-GB";
  u.rate = 0.92;
  if (onEnd) u.onend = onEnd;
  synth.speak(u);
}

export function stopSpeaking() { synth?.cancel(); }

export function isSpeaking() { return !!synth?.speaking; }
