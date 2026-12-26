// The sounds of the land, made in the browser (no recordings): rain, wind, thunder after the lightning, crickets on
// warm nights, an owl now and then, birds by day, and near a herd a mûmak's trumpet, a horse's whinny or a sheep's bleat. Heard close
// in; from high above only the wind.
//
// Browsers let a page make sound only after a click or a key: the sounds start then. The choice to hear them or not
// is remembered.

const KEY = "ardacarta.sound";

function noiseBuffer(ctx, seconds, brown = false) {
  const n = Math.floor(ctx.sampleRate * seconds), buf = ctx.createBuffer(2, n, ctx.sampleRate);
  for (let ch = 0; ch < 2; ch++) {
    const d = buf.getChannelData(ch);
    let last = 0;
    for (let i = 0; i < n; i++) {
      const w = Math.random() * 2 - 1;
      if (brown) { last = (last + 0.02 * w) / 1.02; d[i] = last * 3.5; } else d[i] = w;
    }
  }
  return buf;
}

export function buildSounds() {
  let ctx = null, master = null, parts = null, analyser = null;
  let on = localStorage.getItem(KEY) !== "off";
  const listeners = new Set();

  function start() {
    if (ctx || !on) return;
    const AC = window.AudioContext || window.webkitAudioContext;
    if (!AC) return;
    ctx = new AC();
    master = ctx.createGain();
    master.gain.value = 0.0;
    master.connect(ctx.destination);
    analyser = ctx.createAnalyser();
    master.connect(analyser);
    const white = noiseBuffer(ctx, 4), brown = noiseBuffer(ctx, 6, true);
    const loop = (buf) => { const s = ctx.createBufferSource(); s.buffer = buf; s.loop = true; s.start(0, Math.random() * buf.duration); return s; };
    const gain = (v = 0) => { const g = ctx.createGain(); g.gain.value = v; return g; };
    const filter = (type, f, q = 0.7) => { const b = ctx.createBiquadFilter(); b.type = type; b.frequency.value = f; b.Q.value = q; return b; };

    // Rain: a hiss of many drops, and under heavy rain a soft roar.
    const rainG = gain(), rainHi = filter("highpass", 900), rainLo = filter("lowpass", 7000);
    loop(white).connect(rainHi).connect(rainLo).connect(rainG).connect(master);
    const roarG = gain(), roarF = filter("lowpass", 500);
    loop(brown).connect(roarF).connect(roarG).connect(master);
    // Wind: noise through a band that wanders, swelling and falling.
    const windG = gain(), windF = filter("bandpass", 420, 0.9);
    loop(brown).connect(windF).connect(windG).connect(master);
    // Crickets: a high trill in short pulses, three of them here and there.
    const crickets = [0, 1, 2].map((k) => {
      const o = ctx.createOscillator(); o.type = "sine"; o.frequency.value = 4300 + k * 370;
      const am = ctx.createOscillator(); am.frequency.value = 28 + k * 5;           // the trill
      const amG = gain(0.5); am.connect(amG); const g = gain(0); amG.connect(g.gain);
      const pan = ctx.createStereoPanner(); pan.pan.value = [-0.6, 0.5, 0.05][k];
      const out = gain(0);
      o.connect(g).connect(pan).connect(out).connect(master);
      o.start(); am.start();
      return { out, rate: 0.9 + k * 0.37, phase: Math.random() * 6 };
    });
    parts = { rainG, roarG, windG, windF, crickets, gain, filter, white, brown };
    for (const f of listeners) f();
  }
  // the first click or key wakes the sound (a browser's rule)
  const wake = () => { if (on) { start(); ctx?.resume(); } };
  addEventListener("pointerdown", wake, { capture: true });
  addEventListener("keydown", wake, { capture: true });

  const ease = (param, v, tau = 0.4) => param.setTargetAtTime(v, ctx.currentTime, tau);
  let birdT = 3, owlT = 20;

  /** A bird's call: a few quick whistled notes, sweeping. */
  function bird(vol) {
    const { gain } = parts, t0 = ctx.currentTime + 0.02, notes = 2 + Math.floor(Math.random() * 4);
    const base = 2600 + Math.random() * 2200, pan = ctx.createStereoPanner();
    pan.pan.value = Math.random() * 1.6 - 0.8;
    pan.connect(master);
    for (let i = 0; i < notes; i++) {
      const o = ctx.createOscillator(), g = gain(0), t = t0 + i * (0.09 + Math.random() * 0.06), d = 0.05 + Math.random() * 0.07;
      o.type = "sine";
      const f = base * (1 + (Math.random() - 0.4) * 0.35);
      o.frequency.setValueAtTime(f, t);
      o.frequency.exponentialRampToValueAtTime(f * (Math.random() < 0.5 ? 1.35 : 0.75), t + d);
      g.gain.setValueAtTime(0, t);
      g.gain.linearRampToValueAtTime(vol, t + 0.012);
      g.gain.exponentialRampToValueAtTime(0.0001, t + d);
      o.connect(g).connect(pan);
      o.start(t); o.stop(t + d + 0.05);
    }
  }
  /** An owl: "hoo ... hoo-hoo", low and soft. */
  function owl(vol) {
    const { gain, filter } = parts, t0 = ctx.currentTime + 0.05, pan = ctx.createStereoPanner();
    pan.pan.value = Math.random() * 1.4 - 0.7;
    const lp = filter("lowpass", 900);
    lp.connect(pan).connect(master);
    for (const [at, d] of [[0, 0.45], [0.75, 0.18], [1.0, 0.5]]) {
      const o = ctx.createOscillator(), g = gain(0), t = t0 + at;
      o.type = "triangle";
      o.frequency.setValueAtTime(390, t);
      o.frequency.linearRampToValueAtTime(360, t + d);
      g.gain.setValueAtTime(0, t);
      g.gain.linearRampToValueAtTime(vol, t + 0.06);
      g.gain.linearRampToValueAtTime(0, t + d);
      o.connect(g).connect(lp);
      o.start(t); o.stop(t + d + 0.05);
    }
  }
  /** A mûmak trumpeting: a rough, brassy blast that rises and falls, with a flutter in it. */
  function trumpet(vol) {
    const { gain, filter } = parts, t = ctx.currentTime + 0.05, pan = ctx.createStereoPanner();
    pan.pan.value = Math.random() * 1.2 - 0.6;
    const bp = filter("bandpass", 1100);
    bp.Q.value = 1.4;
    bp.connect(pan).connect(master);
    const o = ctx.createOscillator(), g = gain(0), lfo = ctx.createOscillator(), lg = gain(28);
    o.type = "sawtooth";
    lfo.frequency.value = 9 + Math.random() * 4;
    lfo.connect(lg).connect(o.frequency);
    const f = 300 + Math.random() * 120;
    o.frequency.setValueAtTime(f, t);
    o.frequency.exponentialRampToValueAtTime(f * 2.1, t + 0.35);
    o.frequency.exponentialRampToValueAtTime(f * 1.5, t + 1.1);
    g.gain.setValueAtTime(0, t);
    g.gain.linearRampToValueAtTime(vol, t + 0.12);
    g.gain.setValueAtTime(vol, t + 0.8);
    g.gain.exponentialRampToValueAtTime(0.0001, t + 1.25);
    o.connect(g).connect(bp);
    o.start(t); lfo.start(t); o.stop(t + 1.3); lfo.stop(t + 1.3);
  }
  /** A horse whinnying: a high fluttering neigh that falls away. */
  function whinny(vol) {
    const { gain, filter } = parts, t = ctx.currentTime + 0.05, pan = ctx.createStereoPanner();
    pan.pan.value = Math.random() * 1.2 - 0.6;
    const bp = filter("bandpass", 1600);
    bp.Q.value = 2;
    bp.connect(pan).connect(master);
    const o = ctx.createOscillator(), g = gain(0), lfo = ctx.createOscillator(), lg = gain(90);
    o.type = "sawtooth";
    lfo.frequency.value = 16 + Math.random() * 6;
    lfo.connect(lg).connect(o.frequency);
    const f = 1200 + Math.random() * 300;
    o.frequency.setValueAtTime(f, t);
    o.frequency.linearRampToValueAtTime(f * 1.15, t + 0.25);
    o.frequency.exponentialRampToValueAtTime(f * 0.45, t + 1.2);
    g.gain.setValueAtTime(0, t);
    g.gain.linearRampToValueAtTime(vol, t + 0.06);
    g.gain.exponentialRampToValueAtTime(0.0001, t + 1.25);
    o.connect(g).connect(bp);
    o.start(t); lfo.start(t); o.stop(t + 1.3); lfo.stop(t + 1.3);
  }
  /** A sheep bleating: a short nasal "baa", wavering, in two or three pulses. */
  function bleat(vol) {
    const { gain, filter } = parts, t = ctx.currentTime + 0.05, pan = ctx.createStereoPanner();
    pan.pan.value = Math.random() * 1.2 - 0.6;
    const bp = filter("bandpass", 1100);
    bp.Q.value = 3;
    bp.connect(pan).connect(master);
    const o = ctx.createOscillator(), g = gain(0), lfo = ctx.createOscillator(), lg = gain(0);
    o.type = "sawtooth";
    const f = 340 + Math.random() * 90, len = 0.55 + Math.random() * 0.3;
    o.frequency.setValueAtTime(f, t);
    o.frequency.linearRampToValueAtTime(f * 0.92, t + len);
    lfo.frequency.value = 7 + Math.random() * 2;              // the waver: the "baa-a-a"
    lfo.connect(lg).connect(g.gain);
    lg.gain.value = vol * 0.45;
    g.gain.setValueAtTime(0, t);
    g.gain.linearRampToValueAtTime(vol, t + 0.05);
    g.gain.setValueAtTime(vol, t + len * 0.7);
    g.gain.exponentialRampToValueAtTime(0.0001, t + len);
    o.connect(g).connect(bp);
    o.start(t); lfo.start(t); o.stop(t + len + 0.05); lfo.stop(t + len + 0.05);
  }
  /** A wolf's howl: a long rising, falling wail, a little breathy. */
  function howl(vol) {
    const { gain, filter } = parts, t = ctx.currentTime + 0.05, pan = ctx.createStereoPanner();
    pan.pan.value = Math.random() * 1.4 - 0.7;
    const bp = filter("bandpass", 700);
    bp.Q.value = 4;
    bp.connect(pan).connect(master);
    const o = ctx.createOscillator(), g = gain(0);
    o.type = "triangle";
    const f = 380 + Math.random() * 80, len = 1.8 + Math.random() * 0.8;
    o.frequency.setValueAtTime(f, t);
    o.frequency.linearRampToValueAtTime(f * 1.45, t + len * 0.35);
    o.frequency.linearRampToValueAtTime(f * 1.3, t + len * 0.7);
    o.frequency.exponentialRampToValueAtTime(f * 0.8, t + len);
    g.gain.setValueAtTime(0, t);
    g.gain.linearRampToValueAtTime(vol, t + 0.3);
    g.gain.setValueAtTime(vol, t + len * 0.75);
    g.gain.exponentialRampToValueAtTime(0.0001, t + len);
    o.connect(g).connect(bp);
    o.start(t); o.stop(t + len + 0.05);
  }
  /** An Ent's "hoom": a low hum, deep and slow, rising a little. */
  function hoom(vol) {
    const { gain, filter } = parts, t = ctx.currentTime + 0.05;
    const lp = filter("lowpass", 320);
    lp.connect(master);
    const o = ctx.createOscillator(), g = gain(0);
    o.type = "sawtooth";
    o.frequency.setValueAtTime(62, t);
    o.frequency.linearRampToValueAtTime(70, t + 0.9);
    g.gain.setValueAtTime(0, t);
    g.gain.linearRampToValueAtTime(vol * 1.4, t + 0.25);
    g.gain.exponentialRampToValueAtTime(0.0001, t + 1.4);
    o.connect(g).connect(lp);
    o.start(t); o.stop(t + 1.45);
  }
  /** Thunder: a crack close by, a long low rumble from far off; it comes after the flash. */
  function thunder(near, strength) {
    const { gain, filter, brown, white } = parts;
    const delay = 0.15 + (1 - near) * 2.6, t = ctx.currentTime + delay, len = 2.5 + (1 - near) * 2.5;
    const src = ctx.createBufferSource(); src.buffer = brown;
    const lp = filter("lowpass", 160 + near * 520), g = gain(0);
    src.connect(lp).connect(g).connect(master);
    const v = 0.9 * strength * (0.45 + 0.55 * near);
    g.gain.setValueAtTime(0, t);
    g.gain.linearRampToValueAtTime(v, t + 0.08 + (1 - near) * 0.4);
    g.gain.setTargetAtTime(v * 0.45, t + 0.5, 0.4);
    g.gain.setTargetAtTime(0, t + len * 0.55, len * 0.25);
    src.start(t, Math.random() * 3);
    src.stop(t + len + 2);
    if (near > 0.55) {                                             // the crack of a stroke close by
      const c = ctx.createBufferSource(); c.buffer = white;
      const hp = filter("highpass", 1200), cg = gain(0);
      c.connect(hp).connect(cg).connect(master);
      cg.gain.setValueAtTime(0.5 * strength * near, t - 0.05);
      cg.gain.exponentialRampToValueAtTime(0.001, t + 0.35);
      c.start(t - 0.06, Math.random() * 3); c.stop(t + 0.5);
    }
  }

  /**
   * Each frame. ctx: { dt, near (1 close in), dist, W (the weather here), night (0..1), live, strikes, tempC, open (0..1:
   * open land where birds sing) }.
   */
  let beastT = 6;
  function update({ dt, near, W, night, strikes, tempC, open, height, beast = null }) {
    if (!ctx || !parts) return;
    const p = parts;
    ease(master.gain, on ? 0.55 : 0, 0.3);
    if (!on) return;
    const rain = Math.max(W.rain, W.storm * 0.8) * near;
    ease(p.rainG.gain, 0.22 * rain, 0.6);
    ease(p.roarG.gain, 0.5 * Math.max(0, rain - 0.35) + 0.25 * W.storm * near, 0.8);
    // the wind: a breath on open ground, louder in storms and snow, and high up in the air
    const t = ctx.currentTime;
    const gust = 0.6 + 0.4 * Math.sin(t * 0.23) * Math.sin(t * 0.071 + 1.3);
    const wind = (0.05 + 0.35 * W.storm + 0.25 * W.snow + 0.1 * W.cloud) * near + 0.12 * height;
    ease(p.windG.gain, wind * gust * 0.9, 1.2);
    ease(p.windF.frequency, 300 + 260 * gust + 300 * W.storm, 1.5);
    // crickets on warm, dry nights
    const crick = near * night * Math.max(0, 1 - rain * 3) * Math.max(0, Math.min(1, (tempC - 8) / 6)) * open;
    for (const c of p.crickets) {
      const pulse = Math.sin(t * c.rate * Math.PI * 2 + c.phase) > 0.35 ? 1 : 0;
      ease(c.out.gain, 0.03 * crick * pulse, 0.03);
    }
    // birds by day, an owl by night, now and then
    const day = 1 - night;
    birdT -= dt;
    if (birdT < 0) {
      birdT = 1.5 + Math.random() * 5;
      const v = 0.05 * near * day * Math.max(0, 1 - rain * 2.5) * open * (1 - W.snow);
      if (v > 0.004) bird(v);
    }
    owlT -= dt;
    if (owlT < 0) {
      owlT = 18 + Math.random() * 30;
      const v = 0.08 * near * night * Math.max(0, 1 - rain * 3) * open;
      if (v > 0.006) owl(v);
    }
    for (const s of strikes) thunder(s.near, s.strength * near);
    // a herd close by: now and then one of them calls (`beast`: { id, k: 0..1, how near })
    beastT -= dt;
    if (beastT < 0) {
      beastT = 7 + Math.random() * 14;
      const v = beast ? 0.07 * beast.k * near * Math.max(0, 1 - rain * 2) : 0;
      const call = { mumakil: trumpet, sheep: bleat, wargs: howl, "wargs-hollin": howl, ents: hoom, horses: whinny, ponies: whinny, riders: whinny, "noldor-horses": whinny, "edain-flocks": bleat }[beast?.id];
      if (v > 0.006 && call) call(v);
    }
  }

  return {
    update,
    get on() { return on; },
    get state() { return ctx ? ctx.state : "not started"; },   // (dev)
    /** (dev) the loudness now, RMS of the mix */
    level() { if (!analyser) return 0; const a = new Float32Array(analyser.fftSize); analyser.getFloatTimeDomainData(a); return Math.sqrt(a.reduce((s, v) => s + v * v, 0) / a.length); },
    /** What is heard, as a stream to record with a film (play/clip.js); null while the sound is off. `stop()` when done. */
    tap() {
      if (!ctx || !on) return null;
      const d = ctx.createMediaStreamDestination();
      master.connect(d);
      return { stream: d.stream, stop: () => master.disconnect(d) };
    },
    toggle() {
      on = !on;
      localStorage.setItem(KEY, on ? "on" : "off");
      if (on) { start(); ctx?.resume(); }
      return on;
    },
  };
}
