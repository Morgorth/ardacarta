// Reading aloud with the browser's own speech (for children not yet reading): a British English voice where
// there is one, a little slower than the default. One utterance at a time: a new one cuts off the last.
const synth = typeof speechSynthesis !== "undefined" ? speechSynthesis : null;

export const canSpeak = !!synth;

function pickVoice() {
  const vs = synth ? synth.getVoices() : [];
  return vs.find((v) => /en-GB/i.test(v.lang)) || vs.find((v) => /^en/i.test(v.lang)) || null;
}

/** Speak `text`, cutting off whatever was being read; `onEnd` when it finishes (not when cut off). */
export function speak(text, onEnd) {
  if (!synth) return;
  synth.cancel();
  if (!text) return;
  const u = new SpeechSynthesisUtterance(text);
  const v = pickVoice();
  if (v) { u.voice = v; u.lang = v.lang; }
  u.rate = 0.92;
  if (onEnd) u.onend = onEnd;
  synth.speak(u);
}

export function stopSpeaking() { synth?.cancel(); }

export function isSpeaking() { return !!synth?.speaking; }
