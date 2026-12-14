// The Music of the Ainur, played as the map opens: made in the browser, no recordings, about a minute long.
//
// It follows the opening of the Ainulindalë. Out of the Void, Ilúvatar gives a theme, one clear voice, and the Ainur
// take it up one by one until it is a great music, with bright threads woven above it. Melkor's discord breaks in: a
// low, harsh figure, loud and endlessly repeated, and the Ainur falter. Ilúvatar raises a second theme, like the first
// and yet unlike it, over the uproar; then a third, slow, deep and sorrowful, that takes the discord's own figure into
// its pattern, made consonant. The Music ends in one chord, from the deepest note to the highest, and then silence.
//
// Everything is scheduled on the audio thread at once, so it plays on while the page is busy building the map.
// Browsers let a page make sound only after a touch, a click or a key: the opening screen invites one. It plays once
// per visit (a browser tab; ?music plays it again), and not at all while the sound is off.

import { t } from "../i18n.js";

const KEY = "ardacarta.sound", HEARD = "ardacarta.music.heard";

const PC = { C: 0, D: 2, E: 4, F: 5, G: 7, A: 9, B: 11 };
const midi = (n) => {
  const m = /^([A-G])([#b]?)(-?\d)$/.exec(n);
  return 12 * (Number(m[3]) + 1) + PC[m[1]] + (m[2] === "#" ? 1 : m[2] === "b" ? -1 : 0);
};
const hz = (n) => 440 * 2 ** ((midi(n) - 69) / 12);
/** "D4:1 A4:1.5 -:1 | …" → [{ n, at, len }] in beats ("-" is a rest, "|" a bar line for the eye). Chords too ("Bm:2"). */
function score(s) {
  const out = [];
  let at = 0;
  for (const tok of s.trim().split(/\s+/)) {
    if (tok === "|") continue;
    const [n, l] = tok.split(":"), len = Number(l);
    if (n !== "-") out.push({ n, at, len });
    at += len;
  }
  return out;
}
const lengthOf = (s) => score(s).reduce((m, x) => Math.max(m, x.at + x.len), 0);

// ---- the score ----
const B1 = 0.65, B3 = 0.8;                       // seconds a beat: the first two themes, the third (slower)
// Ilúvatar's theme: it climbs a fifth and an octave, and comes home.
const THEME1 = "D4:1 A4:1.5 G4:0.5 A4:1 | D5:2 C#5:1 B4:1 | A4:2 B4:1 G4:1 | F#4:1 E4:1 D4:2";
const PROG1 = "D:4 | Bm:2 A:1 G:1 | D:2 G:1 Em:1 | Bm:1 A:1 D:2";
const DESCANT1 = "-:8 | F#5:2 G5:1 G5:1 | F#5:1 E5:1 F#5:2";
// The second theme, like the first and yet unlike it: the same steps, from B, a sixth higher, and home to D.
const THEME2 = "B4:1 F#5:1.5 E5:0.5 F#5:1 | G5:2 F#5:1 E5:1 | D5:2 E5:1 C#5:1 | D5:4";
const PROG2 = "Bm:4 | G:2 D:1 A:1 | G:2 A:2 | D:4";
// The third: slow, low and sorrowful, in D minor, turning at the end to A, from which the last chord rises.
const THEME3 = "D4:2 F4:1 E4:1 | D4:1 C4:1 A3:2 | Bb3:2 A3:1 G3:1 | A3:4";
const PROG3 = "Dm:2 F:1 C:1 | Bb:1 F:1 Dm:2 | Gm:2 Fl:1 Cl:1 | A:4";
// Melkor's figure: two short blows and a long one, on the notes farthest from D. In the third theme the same figure
// returns on the chords' own roots and fifths: his triumph taken into the pattern.
const DISCORD = "Ab1:0.5 Ab1:0.5 Eb2:1";
const WOVEN = "D2:0.5 D2:0.5 A1:1 D2:0.5 D2:0.5 A1:1 | Bb1:0.5 Bb1:0.5 F2:1 D2:0.5 D2:0.5 A1:1 | G1:0.5 G1:0.5 D2:1 F1:0.5 F1:0.5 C2:1 | A1:0.5 A1:0.5 E2:1 A1:0.5 A1:0.5 E2:1";

const VOICING = {                                // the Ainur's chords (under the tune), and the strings' root
  D: [["A2", "D3", "F#3", "A3"], "D2"], Bm: [["B2", "D3", "F#3", "B3"], "B1"], A: [["A2", "C#3", "E3", "A3"], "A1"],
  G: [["G2", "B2", "D3", "G3"], "G1"], Em: [["G2", "B2", "E3", "G3"], "E2"],
  Dm: [["D3", "F3", "A3"], "D2"], F: [["C3", "F3", "A3"], "F1"], C: [["C3", "E3", "G3"], "C2"], Bb: [["D3", "F3", "Bb3"], "Bb1"],
  Gm: [["G2", "Bb2", "D3"], "G1"], Fl: [["F2", "A2", "C3"], "F1"], Cl: [["E2", "G2", "C3"], "C2"],
};

// When each part begins (seconds from the start).
const T = {};
T.one = 2.5;                                     // after a breath of the Void
T.ainur = T.one + lengthOf(THEME1) * B1;
T.discord = T.ainur + lengthOf(THEME1) * B1;
T.two = T.discord + 12 * B1;
T.three = T.two + lengthOf(THEME2) * B1;
T.chord = T.three + lengthOf(THEME3) * B3;
T.cut = T.chord + 5;
T.end = T.cut + 4.5;                             // the hall's echo dying away

/** The words under "Eä" on the opening screen, as the Music goes (our own telling, after the Ainulindalë). */
export const CAPTIONS = [
  [0, t("Before all things there was Ilúvatar, the One")],
  [T.one, t("He gave the Ainur a theme")],
  [T.one + 4 * B1, t("and one by one they began to sing")],
  [T.ainur, t("Their voices joined in a great Music")],
  [T.discord, t("But Melkor sang thoughts of his own, and discord arose")],
  [T.two, t("Ilúvatar raised a second theme")],
  [T.three, t("and a third, deep and sorrowful, that took the discord into itself")],
  [T.chord, t("The Music ended in one great chord")],
  [T.cut + 0.6, t("Eä! Let it be: and the World was")],
];

/** A tiny seeded random, so the Music is the same each time. */
function seeded(seed) {
  return () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/** A great hall's echo: noise dying away, darker as it dies. */
function hall(ctx, secs, rnd) {
  const n = Math.floor(ctx.sampleRate * secs), pre = Math.floor(ctx.sampleRate * 0.025), buf = ctx.createBuffer(2, n, ctx.sampleRate);
  for (let ch = 0; ch < 2; ch++) {
    const d = buf.getChannelData(ch);
    let lp = 0;
    for (let i = pre; i < n; i++) {
      const k = i / n;
      lp += ((rnd() * 2 - 1) - lp) * (0.55 - 0.45 * k);
      d[i] = lp * (1 - k) ** 2.4;
    }
  }
  return buf;
}

/**
 * Lay the whole Music onto `ctx` (an AudioContext, or an OfflineAudioContext to render it), into `dest`, starting at
 * `t0` (the context's time). Returns { end } in seconds after t0. (dev) `only`: play just these parts (to mix them).
 */
export function compose(ctx, dest, t0, { only = null } = {}) {
  const rnd = seeded(1977);
  const stopAt = t0 + T.end;
  const gain = (v) => { const g = ctx.createGain(); g.gain.value = v; return g; };
  const filt = (type, f, q = 0.7) => { const b = ctx.createBiquadFilter(); b.type = type; b.frequency.value = f; b.Q.value = q; return b; };
  const panner = (p) => { const s = ctx.createStereoPanner(); s.pan.value = p; return s; };

  // the mix: each part dry and into the hall, then gently held under a ceiling
  // (the parts go in well under the compressor, which only rounds the loudest moments: the score makes the swells)
  const mix = gain(0.5), comp = ctx.createDynamicsCompressor();
  comp.threshold.value = -12; comp.knee.value = 10; comp.ratio.value = 3; comp.attack.value = 0.02; comp.release.value = 0.35;
  const limit = ctx.createDynamicsCompressor();                  // (and a hard ceiling for the loudest blows)
  limit.threshold.value = -2; limit.knee.value = 0; limit.ratio.value = 20; limit.attack.value = 0.002; limit.release.value = 0.12;
  mix.connect(comp).connect(limit).connect(dest);
  const verb = ctx.createConvolver();
  verb.buffer = hall(ctx, 3.6, rnd);
  verb.connect(mix);
  function bus(dry, send, level, part) {
    const inp = gain(only && !only.includes(part) ? 0 : level), d = gain(dry), s = gain(send);
    inp.connect(d).connect(mix);
    inp.connect(s).connect(verb);
    return inp;
  }
  // The Ainur's voices: bright reeds shaped into a sung vowel (three formants, and the body of the chest under them).
  const VOWELS = { a: [[730, 1, 6], [1090, 0.55, 8], [2440, 0.3, 12]], o: [[570, 1, 6], [840, 0.5, 8], [2410, 0.14, 12]], u: [[300, 1, 5], [870, 0.3, 8], [2240, 0.08, 12]] };
  function choirBus(vowel, dry, send, level) {
    const out = bus(dry, send, level, "choir"), inp = gain(1), lp = filt("lowpass", 3200);
    inp.connect(lp);
    for (const [f, a, q] of VOWELS[vowel]) lp.connect(filt("bandpass", f, q)).connect(gain(a * 2.2)).connect(out);
    lp.connect(filt("lowpass", 520)).connect(gain(0.45)).connect(out);
    return inp;
  }
  const choirA = choirBus("a", 0.55, 0.75, 2.85), choirO = choirBus("o", 0.5, 0.8, 2.85), hum = choirBus("u", 0.5, 0.8, 2.85);
  const strings = bus(0.6, 0.6, 1, "strings");
  const stringTone = filt("lowpass", 1500, 0.5);
  stringTone.connect(strings);
  const soloBus = bus(0.7, 0.7, 1, "solo");
  // Melkor: rough and loud, driven into distortion, dark
  const melkor = bus(0.85, 0.35, 0.63, "melkor"), shaper = ctx.createWaveShaper();
  const curve = new Float32Array(1024);
  for (let i = 0; i < 1024; i++) curve[i] = Math.tanh(3.5 * (i / 511.5 - 1));
  shaper.curve = curve;
  const melkorIn = gain(1);
  melkorIn.connect(shaper).connect(filt("lowpass", 1300, 2.5)).connect(melkor);
  const drums = bus(0.9, 0.45, 0.8, "drums"), bells = bus(0.45, 0.9, 2.5, "bells");

  // a slow shared waver (in cents) for the many voices, three of them so they do not move as one
  const vib = [4.7, 5.3, 5.9].map((f) => {
    const o = ctx.createOscillator(), d = gain(9);
    o.frequency.value = f;
    o.connect(d);
    o.start(t0); o.stop(stopAt);
    return d;
  });
  let nv = 0;

  /** A sustained voice of two reeds a little apart, into `into` (a choir or the strings). */
  function sing(into, note, at, len, vel, { attack = 0.5, release = 0.8, pan = 0, cut = false } = {}) {
    const t = t0 + at, f = hz(note), env = gain(0), oscs = [];
    env.connect(panner(pan)).connect(into);
    for (const d of [-7, 6]) {
      const o = ctx.createOscillator();
      o.type = "sawtooth";
      o.frequency.value = f;
      o.detune.value = d + (rnd() - 0.5) * 6;
      vib[nv++ % 3].connect(o.detune);
      o.connect(env);
      o.start(t); o.stop(t + len + (cut ? 0.3 : release * 4));
      oscs.push(o);
    }
    env.gain.setValueAtTime(0, t);
    env.gain.linearRampToValueAtTime(vel, t + Math.min(attack, len * 0.85));
    env.gain.setValueAtTime(vel, t + len);
    env.gain.setTargetAtTime(0, t + len, cut ? 0.015 : release / 3);
    return { env, oscs, t };
  }
  // Ilúvatar's voice: one pure, clear singer, gliding from note to note, the vibrato growing into each.
  const VOICE = ctx.createPeriodicWave(new Float32Array(7), new Float32Array([0, 1, 0.34, 0.15, 0.07, 0.035, 0.015]));
  function solo(line, at, beat, vel, { pan = 0, cut = false } = {}) {
    const ns = score(line);
    if (!ns.length) return;
    const t = t0 + at, last = ns[ns.length - 1], end = t + (last.at + last.len) * beat;
    const o = ctx.createOscillator(), lfo = ctx.createOscillator(), depth = gain(0), env = gain(0);
    o.setPeriodicWave(VOICE);
    lfo.frequency.value = 5.1;
    lfo.connect(depth).connect(o.detune);
    o.connect(env).connect(panner(pan)).connect(soloBus);
    o.frequency.setValueAtTime(hz(ns[0].n), t + ns[0].at * beat);
    let prevEnd = null;
    for (const x of ns) {
      const ts = t + x.at * beat;
      if (prevEnd !== null && ts - prevEnd > 0.05) env.gain.setTargetAtTime(0, prevEnd - 0.05, 0.08);   // a rest
      if (prevEnd !== null) o.frequency.setTargetAtTime(hz(x.n), ts - 0.035, 0.03);                    // the glide
      env.gain.setTargetAtTime(vel * (prevEnd === null || ts - prevEnd > 0.05 ? 0 : 0.7), ts - 0.03, 0.02);
      env.gain.setTargetAtTime(vel, ts + 0.02, x === ns[0] ? 0.12 : 0.07);
      depth.gain.setTargetAtTime(0, ts, 0.05);
      depth.gain.setTargetAtTime(13, ts + 0.22, 0.25);
      prevEnd = ts + x.len * beat;
    }
    env.gain.setTargetAtTime(0, end - (cut ? 0 : 0.1), cut ? 0.015 : 0.22);
    o.start(t); lfo.start(t); o.stop(end + 1.5); lfo.stop(end + 1.5);
  }
  /** One of Melkor's blows: a rasping reed and a hollow one, slightly apart, hard at the start. */
  function growl(note, at, len, vel) {
    const t = t0 + at, f = hz(note), env = gain(0);
    env.connect(melkorIn);
    for (const [type, k] of [["sawtooth", 1], ["square", 1.013], ["sawtooth", 2.005]]) {
      const o = ctx.createOscillator();
      o.type = type;
      o.frequency.value = f * k;
      o.connect(type === "square" ? gain(0.6) : gain(k > 1.5 ? 0.35 : 1)).connect(env);
      o.start(t); o.stop(t + len + 0.6);
    }
    env.gain.setValueAtTime(0, t);
    env.gain.linearRampToValueAtTime(vel, t + 0.02);
    env.gain.setTargetAtTime(vel * 0.6, t + 0.05, 0.12);
    env.gain.setTargetAtTime(0, t + len * 0.9, 0.08);
  }
  /** A great drum: a low blow, its pitch falling. */
  function drum(at, vel, pitch = 1) {
    const t = t0 + at, o = ctx.createOscillator(), env = gain(0);
    o.frequency.setValueAtTime(92 * pitch, t);
    o.frequency.exponentialRampToValueAtTime(41 * pitch, t + 0.35);
    o.connect(env).connect(drums);
    env.gain.setValueAtTime(0, t);
    env.gain.linearRampToValueAtTime(vel, t + 0.008);
    env.gain.exponentialRampToValueAtTime(0.0005, t + 1.4);
    o.start(t); o.stop(t + 1.5);
  }
  /** A bell, high and clear. */
  function bell(note, at, vel, pan = 0) {
    const t = t0 + at, f = hz(note), out = panner(pan);
    out.connect(bells);
    for (const [k, a, d] of [[1, 1, 3.2], [2.01, 0.32, 1.8], [3.0, 0.16, 1.1], [4.18, 0.1, 0.7]]) {
      const o = ctx.createOscillator(), env = gain(0);
      o.frequency.value = f * k;
      o.connect(env).connect(out);
      env.gain.setValueAtTime(0, t);
      env.gain.linearRampToValueAtTime(vel * a, t + 0.004);
      env.gain.exponentialRampToValueAtTime(0.0003, t + d);
      o.start(t); o.stop(t + d + 0.05);
    }
  }
  /** Chords of a progression through a choir, with the strings on the roots. */
  function chords(prog, at, beat, into, vel, { attack = 0.25, release = 0.5, strings: sv = 0.07 } = {}) {
    for (const c of score(prog)) {
      const t = at + c.at * beat, len = c.len * beat + 0.08, [notes, root] = VOICING[c.n];
      notes.forEach((n, i) => sing(into, n, t, len, vel, { attack, release, pan: (i / (notes.length - 1) - 0.5) * 1.1 }));
      if (sv) sing(stringTone, root, t, len, sv, { attack: attack + 0.1, release });
    }
  }

  // ---- the Void: a deep, dark stir before anything is ----
  {
    const n = Math.floor(ctx.sampleRate * 6), buf = ctx.createBuffer(1, n, ctx.sampleRate), d = buf.getChannelData(0);
    let last = 0;
    for (let i = 0; i < n; i++) { last = (last + 0.02 * (rnd() * 2 - 1)) / 1.02; d[i] = last * 3.5; }
    const src = ctx.createBufferSource(), env = gain(0);
    src.buffer = buf;
    src.connect(filt("lowpass", 260)).connect(env).connect(bus(0.7, 0.6, 1, "void"));
    env.gain.setValueAtTime(0, t0);
    env.gain.linearRampToValueAtTime(0.55, t0 + 2.2);
    env.gain.setTargetAtTime(0, t0 + 3.5, 1.4);
    src.start(t0); src.stop(t0 + 6);
    sing(stringTone, "D2", 0, 4.5, 0.05, { attack: 2.2, release: 2 });
  }

  // ---- the first theme: Ilúvatar alone, and the Ainur joining one by one ----
  solo(THEME1, T.one, B1, 0.16);
  sing(hum, "D3", T.one + 4 * B1, 12 * B1 + 0.3, 0.024, { attack: 2, release: 0.8, pan: -0.35 });
  sing(hum, "A3", T.one + 8 * B1, 8 * B1 + 0.3, 0.022, { attack: 1.8, release: 0.8, pan: 0.35 });
  sing(hum, "F#3", T.one + 12 * B1, 4 * B1 + 0.3, 0.02, { attack: 1.2, release: 0.8, pan: 0 });
  bell("A5", T.one + 12 * B1, 0.035, 0.4);

  // ---- the Ainur take it up: the theme in full harmony, a descant over it, bright threads above ----
  chords(PROG1, T.ainur, B1, choirA, 0.066, { strings: 0.08 });
  for (const x of score(THEME1)) sing(choirA, x.n, T.ainur + x.at * B1, x.len * B1 + 0.06, 0.088, { attack: 0.07, release: 0.3, pan: 0.1 });
  solo(DESCANT1, T.ainur, B1, 0.13, { pan: -0.2 });
  const SPARKS = ["D6", "E6", "F#6", "A6", "B6", "D7", "A5"];
  for (let k = 0; k < 32; k++) {
    if (rnd() < 0.42) bell(SPARKS[Math.floor(rnd() * SPARKS.length)], T.ainur + k * B1 / 2 + rnd() * 0.04, 0.018 + rnd() * 0.014, rnd() * 1.4 - 0.7);
  }

  // ---- Melkor's discord: the Ainur's chord falters and goes out of tune, some voices bend to his ----
  ["A2", "D3", "F#3", "A3", "D4", "F#4"].forEach((n, i) => {
    const v = sing(choirA, n, T.discord, 12 * B1 + 0.2, 0.052, { attack: 0.15, release: 1, pan: (i / 5 - 0.5) * 1.2 });
    v.env.gain.setTargetAtTime(0.024, v.t + 3 * B1, 1.8);
    for (const o of v.oscs) o.detune.setTargetAtTime(o.detune.value + (rnd() - 0.5) * 70, v.t + 3 * B1, 2.2);
  });
  sing(choirA, "Eb3", T.discord + 6 * B1, 6 * B1 + 0.2, 0.03, { attack: 1.2, release: 0.6, pan: -0.4 });
  sing(choirA, "Ab3", T.discord + 8 * B1, 4 * B1 + 0.2, 0.03, { attack: 1.0, release: 0.6, pan: 0.4 });
  for (let r = 0; r < 6; r++) {
    const at = T.discord + r * 2 * B1, loud = 0.55 + 0.45 * (r / 5);
    for (const x of score(DISCORD)) {
      growl(x.n, at + x.at * B1, x.len * B1, 0.11 * loud);
      growl(x.n.replace(/\d$/, (o) => String(Number(o) + 1)), at + x.at * B1, x.len * B1, 0.065 * loud);
    }
    drum(at + B1, 0.45 * loud);
  }

  // ---- the second theme: Ilúvatar rises over the uproar, the Ainur rally, the discord contends ----
  solo(THEME2, T.two, B1, 0.2);
  chords(PROG2, T.two, B1, choirA, 0.062, { strings: 0.085 });
  for (const x of score(THEME2).slice(7)) {                       // (its last two bars, the Ainur an octave under)
    sing(choirA, x.n.replace(/\d$/, (o) => String(Number(o) - 1)), T.two + x.at * B1, x.len * B1 + 0.06, 0.07, { attack: 0.08, release: 0.35 });
  }
  for (let r = 0; r < 7; r++) {
    const at = T.two + r * 2 * B1, loud = r < 5 ? 0.6 + 0.08 * r : 0.9 - 0.25 * (r - 4);
    for (const x of score(DISCORD)) growl(x.n, at + x.at * B1, x.len * B1, 0.085 * loud);
    drum(at + B1, 0.36 * loud);
  }
  drum(T.two + 12 * B1, 0.5, 1.1);

  // ---- the third theme: slow and deep, the strings singing low, the Ainur on a dark vowel, the discord woven in ----
  for (const x of score(THEME3)) {
    const at = T.three + x.at * B3, len = x.len * B3 + 0.1;
    sing(stringTone, x.n, at, len, 0.095, { attack: 0.35, release: 0.7, pan: 0.15 });
    sing(stringTone, x.n.replace(/\d$/, (o) => String(Number(o) - 1)), at, len, 0.06, { attack: 0.4, release: 0.7, pan: -0.15 });
  }
  chords(PROG3, T.three, B3, choirO, 0.062, { attack: 0.7, release: 0.9, strings: 0 });
  solo("-:8 | Bb4:2 A4:1 G4:1 | A4:4", T.three, B3, 0.15, { pan: 0.1 });
  for (const x of score(WOVEN)) {
    sing(stringTone, x.n, T.three + x.at * B3, x.len * B3 * 0.85, 0.075, { attack: 0.03, release: 0.25 });
    if (x.len === 1) drum(T.three + x.at * B3, 0.22, 0.9);
  }

  // ---- one chord, deeper than the Abyss and higher than the Firmament; then silence ----
  {
    const at = T.chord, len = T.cut - T.chord;
    ["D2", "A2", "D3", "F#3", "A3", "D4", "F#4", "A4", "D5"].forEach((n, i) =>
      sing(choirA, n, at, len, 0.095, { attack: 3.6, pan: (i / 8 - 0.5) * 1.3, cut: true }));
    for (const n of ["D1", "D2", "A2"]) sing(stringTone, n, at, len, 0.14, { attack: 3, cut: true });
    solo(`A5:${len}`, at, 1, 0.14, { pan: -0.25, cut: true });
    solo(`D6:${len}`, at + 0.8, 1, 0.12, { pan: 0.25, cut: true });
    for (const k of [0, 2.4]) { bell("D6", at + k, 0.05, -0.4); bell("A6", at + k + 0.15, 0.04, 0.4); bell("D7", at + k + 0.3, 0.03, 0); }
    drum(at, 0.55);
    for (let i = 0; i < 14; i++) drum(at + len - 2 + i * (2 / 14), 0.05 + 0.2 * (i / 13), 1.05);   // a roll, swelling
    drum(T.cut - 0.01, 0.55, 0.9);
  }
  return { end: T.end };
}

/**
 * The Music, ready to play. `onCaption(text)`: the words to show as it goes; `onHint(show)`: whether to invite a touch
 * (the browser has not let the page make sound yet).
 */
export function buildMusic({ onCaption = () => {}, onHint = () => {}, always = false, allow = () => true, volume = 1 } = {}) {
  let ctx = null, out = null, started = false;
  const timers = [];
  const soundOn = () => localStorage.getItem(KEY) !== "off";
  // (`always`: every visit, not once a tab, as the Arda and our Earth film opens on it; `allow()`: whether a touch may
  // still start it, `volume` its level)
  const again = always || new URLSearchParams(location.search).has("music");
  let heard = false;
  try { heard = sessionStorage.getItem(HEARD) === "1"; } catch { /* private mode */ }
  const EVENTS = ["pointerdown", "pointerup", "touchend", "click", "keydown"];

  function play() {
    if (started || !ctx || ctx.state !== "running") return;
    started = true;
    for (const e of EVENTS) removeEventListener(e, wake, true);
    try { sessionStorage.setItem(HEARD, "1"); } catch { /* private mode */ }
    onHint(false);
    out = ctx.createGain();
    out.gain.value = volume;
    out.connect(ctx.destination);
    const lead = 0.12, { end } = compose(ctx, out, ctx.currentTime + lead);
    for (const [at, text] of CAPTIONS) timers.push(setTimeout(() => onCaption(text), (at + lead) * 1000));
    timers.push(setTimeout(() => { ctx?.close(); ctx = null; }, (end + lead + 0.5) * 1000));
  }
  function wake() {
    if (started || !soundOn()) return;
    if (!allow()) { for (const e of EVENTS) removeEventListener(e, wake, true); onHint(false); started = true; return; }
    if (!ctx) open();
    ctx?.resume().then(play, () => {});
  }
  function open() {
    const AC = window.AudioContext || window.webkitAudioContext;
    if (AC) ctx = new AC();
  }

  if (soundOn() && (again || !heard)) {
    open();                                        // (some browsers let a page play at once)
    if (ctx?.state === "running") play();
    else if (ctx) {
      onHint(true);
      for (const e of EVENTS) addEventListener(e, wake, true);
    }
  }
  return {
    get playing() { return started && !!ctx; },
    /** Its level, 0..1, eased. */
    volume(v) { if (ctx && out) out.gain.setTargetAtTime(v, ctx.currentTime, 0.3); },
    /** Hush it (the sound was turned off): a quick fade. */
    stop() {
      for (const e of EVENTS) removeEventListener(e, wake, true);
      onHint(false);
      for (const t of timers) clearTimeout(t);
      if (ctx && out) {
        out.gain.setTargetAtTime(0, ctx.currentTime, 0.25);
        const c = ctx;
        setTimeout(() => c.close(), 1500);
      } else ctx?.close();
      ctx = null;
      started = true;                              // (not again this visit)
    },
  };
}
