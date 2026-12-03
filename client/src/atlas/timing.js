// Start-up timing: named laps since the page began, one console line when the map opens (to keep the opening fast).
// ?timing logs every fine-grained step as it happens. ?profile (dev server only: it sends the Document-Policy header
// the JS Self-Profiling API needs) samples the main thread; window.__profile() stops it and sums the hot spots.
const T0 = performance.now(), laps = [];
const params = new URLSearchParams(location.search);
const verbose = params.has("timing");
let last = T0;

export function lap(name, fine = false) {
  const now = performance.now();
  if (!fine) laps.push(`${name} ${((now - T0) / 1000).toFixed(1)}s`);
  if (verbose) console.info(`[timing] ${name}: +${(now - last).toFixed(0)} ms (at ${((now - T0) / 1000).toFixed(2)} s)`);
  last = now;
}
export const lapsLine = () => laps.join(", ");

if (params.has("profile") && typeof Profiler !== "undefined") {
  let profiler = null;
  try { profiler = new Profiler({ sampleInterval: 2, maxBufferSize: 400000 }); } catch (e) { console.warn("[timing] no profiler", e); }
  /** Stop sampling; the functions with the most time of their own, and with the most time under them (ms). */
  let trace = null;
  window.__profile = async (top = 40) => {
    trace ||= await profiler.stop();
    const self = new Map(), total = new Map();
    const name = (fi) => { const f = trace.frames[fi]; const r = trace.resources[f.resourceId] ?? ""; return `${f.name || "(anon)"} ${String(r).replace(/^.*\/(src|deps)\//, "")}:${f.line}`; };
    let prev = null;
    for (const s of trace.samples) {
      const dt = prev ? s.timestamp - prev.timestamp : 0;
      if (prev && prev.stackId !== undefined) {
        let st = trace.stacks[prev.stackId], first = true;
        const seen = new Set();
        while (st) {
          const n = name(st.frameId);
          if (first) { self.set(n, (self.get(n) || 0) + dt); first = false; }
          if (!seen.has(n)) { total.set(n, (total.get(n) || 0) + dt); seen.add(n); }
          st = st.parentId !== undefined ? trace.stacks[st.parentId] : null;
        }
      }
      prev = s;
    }
    const fmt = (m) => [...m].sort((a, b) => b[1] - a[1]).slice(0, top).map(([n, t]) => `${t.toFixed(0).padStart(6)} ${n}`).join("\n");
    return `SELF\n${fmt(self)}\n\nTOTAL\n${fmt(total)}`;
  };
}
