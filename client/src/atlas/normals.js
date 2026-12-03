// Normals and curvature of the exaggerated relief, computed once on load so the ground shader needs a single texture
// read instead of ~50 height fetches. 27 million cells (the 611 m grid): shared out among a few workers
// (normals.worker.js) in bands of rows, alongside the rest of the build, instead of 1.6 s on the page's thread.

/** Fill atlas.normalCurvTex from atlas.heightsM (after every change to the heights: pads, coasts). */
export async function computeNormals(atlas) {
  const T = atlas.terrain, W = T.width, H = T.height, hs = atlas.heightsM;
  const tex = atlas.normalCurvTex, out = tex.image.data;
  const jobs = Math.max(1, Math.min(4, (navigator.hardwareConcurrency || 4) - 1));
  const rows = Math.ceil(H / jobs);
  await Promise.all(Array.from({ length: jobs }, (_, j) => new Promise((resolve, reject) => {
    const r0 = j * rows, r1 = Math.min(H, r0 + rows);
    if (r0 >= r1) { resolve(); return; }
    const first = Math.max(0, r0 - 4), last = Math.min(H, r1 + 4);
    // (the URL written inside new Worker(...), where the build looks for workers to bundle)
    const w = new Worker(new URL("./normals.worker.js", import.meta.url), { type: "module" });
    w.onmessage = ({ data }) => { out.set(data.out, data.r0 * W * 4); w.terminate(); resolve(); };
    w.onerror = (e) => { w.terminate(); reject(e); };
    // (a copy of the band and its halo goes to the worker; the heights stay with the page)
    w.postMessage({ h: hs.slice(first * W, last * W), first, r0, r1, W, H, e: T.res_km, ex: atlas.EX / 1000 });
  })));
  tex.needsUpdate = true;
}
