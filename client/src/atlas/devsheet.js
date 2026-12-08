// Development aid (loaded only with ?dev): contact sheets of map pieces, for reviewing many
// miniatures in place at once. window.__sheet(ids, opts) frames each place in turn and copies
// the rendered view into a grid drawn over the page; window.__hide() removes the grid.
// An id may be [id, distanceFactor, bearingDeg, elevationDeg, bare] to choose the view (bare hides the piece).
export function installDevSheet(A) {
  const frames = async (n) => { for (let i = 0; i < n; i++) await new Promise((r) => requestAnimationFrame(r)); };
  /** Look at (x, z) from distance d (km), bearing b and elevation e (degrees). */
  window.__look = (x, z, d, b = 165, e = 32) => {
    const y = A.atlas.heightAt(x, z), br = b * Math.PI / 180, er = e * Math.PI / 180;
    A.controls.target.set(x, y, z);
    A.camera.position.set(x + Math.sin(br) * Math.cos(er) * d, y + Math.sin(er) * d, z - Math.cos(br) * Math.cos(er) * d);
    A.controls.update();
  };
  window.__h = (x, z) => A.atlas.heightAt(x, z);                 // (the land's height, km)
  window.__place = (id) => [...A.meta.places, ...(A.meta.areas || [])].find((p) => p.id === id);
  /** Look at a place's piece from k times its radius (at least 22 km), bearing b, elevation e. */
  window.__lk = (id, k = 3.2, b = 165, e = 32) => {
    const p = window.__place(id), pc = A.settlements.pieceFor(id), R = pc ? pc.R0 : 5;
    window.__look(p.x, p.z, Math.max(22, R * k), b, e);
    return [id, R];
  };
  window.__hide = () => { const o = document.getElementById("__ov"); if (o) o.style.display = "none"; };
  window.__heroes = () => A.meta.places.filter((p) => { const pc = A.settlements.pieceFor(p.id); return pc && pc.hero; }).map((p) => p.id);
  window.__sheet = async (ids, { cols = 4, rows = 2, k = 3.2, elev = 32, bearing = 165, minD = 22 } = {}) => {
    const W = innerWidth, H = innerHeight, tw = Math.floor(W / cols), th = Math.floor(H / rows);
    let ov = document.getElementById("__ov");
    if (!ov) {
      ov = document.createElement("canvas");
      ov.id = "__ov";
      ov.style.cssText = "position:fixed;left:0;top:0;z-index:99999;pointer-events:none";
      document.body.append(ov);
    }
    ov.width = W; ov.height = H; ov.style.display = "none";
    const g = ov.getContext("2d");
    g.fillStyle = "#222"; g.fillRect(0, 0, W, H);
    // (named lands' pieces too: the beacons, the downs, the eyrie)
    const P = Object.fromEntries([...A.meta.places, ...(A.meta.areas || [])].map((p) => [p.id, p]));
    window.__sheetBusy = true;                                  // (the view keeps full resolution: no re-sizing per shot)
    let n = 0;
    for (let i = 0; i < ids.length && i < cols * rows; i++) {
      const [id, kk, bb, ee, bare] = Array.isArray(ids[i]) ? ids[i] : [ids[i]];
      const p = P[id];
      if (!p) continue;
      const pc = A.settlements.pieceFor(id);
      if (pc) pc.off = !!bare;                                  // [.., true]: the bare map, piece hidden
      const R = pc ? pc.R0 : 5, d = Math.max(minD, R * (kk ?? k));
      const b = (bb ?? bearing) * Math.PI / 180, e = (ee ?? elev) * Math.PI / 180;
      const y = A.atlas.heightAt(p.x, p.z);
      A.controls.target.set(p.x, y, p.z);
      A.camera.position.set(p.x + Math.sin(b) * Math.cos(e) * d, y + Math.sin(e) * d, p.z - Math.cos(b) * Math.cos(e) * d);
      A.controls.update();
      await frames(40);
      await new Promise((r) => requestAnimationFrame(() => {
        const c = A.renderer.domElement, sw = c.width, sh = c.height, ar = tw / th;
        let cw = sw, ch = sw / ar;
        if (ch > sh) { ch = sh; cw = sh * ar; }
        g.drawImage(c, (sw - cw) / 2, (sh - ch) / 2, cw, ch, (i % cols) * tw, Math.floor(i / cols) * th, tw - 2, th - 2);
        r();
      }));
      if (pc) pc.off = false;
      g.fillStyle = "rgba(0,0,0,.55)"; g.fillRect((i % cols) * tw, Math.floor(i / cols) * th, tw - 2, 20);
      g.fillStyle = "#fff"; g.font = "13px sans-serif";
      g.fillText(`${i + 1}. ${p.label}`, (i % cols) * tw + 6, Math.floor(i / cols) * th + 14);
      n++;
    }
    ov.style.display = "block";
    window.__sheetBusy = false;
    return n;
  };
  window.__ready = true;
}
