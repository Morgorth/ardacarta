// A small map of the journey in the corner, while going along the way alone: the land as painted (paint.png), the
// rivers, the way (the part travelled drawn solid), the stops, and where you are, with a wedge for the way you are
// looking. A click on the way takes you there.
import { t } from "../i18n.js";

const LONG = 250, SHORT = 130;   // CSS px: the long side, and the least the short side may be (shaped to the journey)

export function buildWayMap(atlas, onPick) {
  const el = document.createElement("div");
  el.className = "waymap parchment";
  el.hidden = true;
  el.title = t("Where you are on the journey (click the way to go there)");
  const cv = document.createElement("canvas");
  el.append(cv);
  document.body.append(el);
  const dpr = Math.min(devicePixelRatio || 1, 2);
  const ctx = cv.getContext("2d");
  const base = document.createElement("canvas");
  // (fetched at the first journey only: most visits walk none, and the opening already downloads the map's textures)
  const paint = new Image();
  const { sizeX, sizeZ } = atlas;
  const res = atlas.meta.res_km;

  let J = null;              // { legs: [[x, z][]], colour, x0, z0, k }
  const px = (x, z) => [(x - J.x0) * J.k, (z - J.z0) * J.k];

  function drawBase() {
    const b = base.getContext("2d"), W = base.width, H = base.height;
    b.clearRect(0, 0, W, H);
    // the land as painted, toned to the parchment
    b.filter = "sepia(0.35) saturate(0.75) brightness(1.04)";
    if (paint.complete && paint.naturalWidth) {
      b.drawImage(paint, (J.x0 + sizeX / 2) / res, (J.z0 + sizeZ / 2) / res, W / J.k / res, H / J.k / res, 0, 0, W, H);
    }
    b.filter = "none";
    // the rivers
    b.strokeStyle = "rgba(60, 120, 150, 0.8)";
    b.lineWidth = 1 * dpr;
    for (const r of atlas.meta.rivers || []) {
      b.beginPath();
      r.points.forEach(([x, z], i) => { const [u, v] = px(x, z); i ? b.lineTo(u, v) : b.moveTo(u, v); });
      b.stroke();
    }
    // the way ahead, dashed; the stops
    b.setLineDash([3 * dpr, 3 * dpr]);
    b.strokeStyle = J.colour;
    b.globalAlpha = 0.7;
    b.lineWidth = 1.5 * dpr;
    for (const pts of J.legs) {
      b.beginPath();
      pts.forEach(([x, z], i) => { const [u, v] = px(x, z); i ? b.lineTo(u, v) : b.moveTo(u, v); });
      b.stroke();
    }
    b.setLineDash([]);
    b.globalAlpha = 1;
    for (const [x, z] of J.stops) {
      const [u, v] = px(x, z);
      b.beginPath(); b.arc(u, v, 2.6 * dpr, 0, Math.PI * 2);
      b.fillStyle = "#fbeedd"; b.fill();
      b.lineWidth = 1.2 * dpr; b.strokeStyle = "#3a2a1a"; b.stroke();
    }
  }
  paint.onload = () => { if (J) drawBase(); };
  const loadPaint = () => { if (!paint.src) paint.src = `${atlas.base}/paint.png`; };

  /** A journey's legs (each a list of [x, z] km), its stops, and its colour. */
  function setJourney(legs, stops, colour) {
    const all = legs.flat().concat(stops);
    let x0 = Math.min(...all.map((p) => p[0])), x1 = Math.max(...all.map((p) => p[0]));
    let z0 = Math.min(...all.map((p) => p[1])), z1 = Math.max(...all.map((p) => p[1]));
    const sx = Math.max(x1 - x0, 60) * 1.14, sz = Math.max(z1 - z0, 60) * 1.14;   // (with a margin)
    const a = sx / sz, w = a >= 1 ? LONG : Math.max(SHORT, LONG * a), h = a >= 1 ? Math.max(SHORT, LONG / a) : LONG;
    cv.width = base.width = Math.round(w * dpr);
    cv.height = base.height = Math.round(h * dpr);
    cv.style.width = `${w}px`;
    cv.style.height = `${h}px`;
    const k = Math.min(cv.width / sx, cv.height / sz), cx = (x0 + x1) / 2, cz = (z0 + z1) / 2;
    J = { legs, stops, colour, x0: cx - cv.width / k / 2, z0: cz - cv.height / k / 2, k };
    loadPaint();
    drawBase();
  }

  /** Draw the travelled way (lists of [x, z]), you at `pos`, looking toward `look` (radians, atan2(dx, dz)). */
  function draw(travelled, pos, look) {
    if (!J) return;
    ctx.clearRect(0, 0, cv.width, cv.height);
    ctx.drawImage(base, 0, 0);
    ctx.strokeStyle = J.colour;
    ctx.lineWidth = 3 * dpr;
    ctx.lineCap = ctx.lineJoin = "round";
    for (const pts of travelled) {
      if (pts.length < 2) continue;
      ctx.beginPath();
      pts.forEach(([x, z], i) => { const [u, v] = px(x, z); i ? ctx.lineTo(u, v) : ctx.moveTo(u, v); });
      ctx.stroke();
    }
    const [u, v] = px(pos[0], pos[1]);
    // the wedge of the view
    const r = 26 * dpr, a = Math.atan2(Math.cos(look), Math.sin(look)), half = 0.32;   // (canvas angle: +x right, +y down = +z)
    const g = ctx.createRadialGradient(u, v, 0, u, v, r);
    g.addColorStop(0, "rgba(255, 244, 208, 0.85)");
    g.addColorStop(1, "rgba(255, 244, 208, 0)");
    ctx.beginPath(); ctx.moveTo(u, v); ctx.arc(u, v, r, a - half, a + half); ctx.closePath();
    ctx.fillStyle = g; ctx.fill();
    ctx.beginPath(); ctx.arc(u, v, 4.5 * dpr, 0, Math.PI * 2);
    ctx.fillStyle = J.colour; ctx.fill();
    ctx.lineWidth = 1.8 * dpr; ctx.strokeStyle = "#fbeedd"; ctx.stroke();
  }

  cv.addEventListener("click", (e) => {
    if (!J) return;
    const rc = cv.getBoundingClientRect();
    const x = J.x0 + (e.clientX - rc.left) * dpr / J.k, z = J.z0 + (e.clientY - rc.top) * dpr / J.k;
    // the nearest point of the way, if the click was near it
    let best = null, bd = 14 * dpr / J.k;
    J.legs.forEach((pts, li) => {
      let c = 0;
      pts.forEach(([px_, pz], k) => {
        if (k) c += Math.hypot(px_ - pts[k - 1][0], pz - pts[k - 1][1]);
        const d = Math.hypot(px_ - x, pz - z);
        if (d < bd) { bd = d; best = [li, c]; }
      });
    });
    if (best) onPick(...best);
  });

  return { el, setJourney, draw, show(on) { el.hidden = !on; } };
}
