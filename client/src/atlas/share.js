// Sharing what is on the screen: a postcard (the view in a parchment frame, its name under it) and a link that opens
// the map on the same thing: a place's card, a stop of a journey, a moment of a battle or of the realms, the stars, or
// just the view. One button, in the map's title bar, always in reach; the cards have one of their own as well.
//
//   what()    main.js: what is open now  → { params, title, sub, centre: [0..1, 0..1], names }
//   take()    main.js: draws a sharp frame → { canvas, scale } (canvas pixels a CSS pixel), in the frame it was drawn in
//
// The names over the land are the page's own elements, not the canvas's: they are read where they stand as the picture
// is taken and written on the postcard (always for a battle and the realms, whose colours say little without them; as
// the reader likes for the rest).
import { t } from "../i18n.js";

const INK = "#3b2a1a", SOFT = "#6b5236", RED = "#8c2f1c";

export const SHARE_ICON = '<svg viewBox="0 0 20 20" width="16" height="16" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M10 12.5V2.5M6.4 5.8L10 2.2l3.6 3.6M5.5 9H4v8.5h12V9h-1.5"/></svg>';
/** The share button of a story's card (battles.js, journeys.js, realms.js, stargazing.js: data-a="share"). */
export const shareButton = () => `<button data-a="share" class="share-btn" title="${t("Share")}" aria-label="${t("Share")}">${SHARE_ICON}</button>`;
/** Asks for the sheet, from anywhere. */
export const askShare = () => dispatchEvent(new CustomEvent("ardacarta:share"));

// ------------------------------------------------------------------ the names on the map, as they stand now
const NAMES = "#labels .al, .realm-name, .bmark.on";
function readNames() {
  const out = [];
  for (const el of document.querySelectorAll(NAMES)) {
    const cs = getComputedStyle(el), box = el.getBoundingClientRect();
    if (!box.width || cs.visibility === "hidden" || Number(cs.opacity) < 0.35) continue;
    if (box.right < 0 || box.left > innerWidth || box.bottom < 0 || box.top > innerHeight) continue;
    const span = el.querySelector("span") || el, ss = getComputedStyle(span), r = span.getBoundingClientRect();
    const svg = el.querySelector("svg"), sr = svg?.getBoundingClientRect();
    out.push({
      text: ss.textTransform === "uppercase" ? span.textContent.toUpperCase() : span.textContent,
      x: r.left + r.width / 2, y: r.top + r.height / 2, w: r.width, h: r.height,
      size: parseFloat(ss.fontSize) * (r.height && span.offsetHeight ? r.height / span.offsetHeight : 1),
      font: `${ss.fontStyle} ${ss.fontWeight}`, family: ss.fontFamily, spacing: parseFloat(ss.letterSpacing) || 0,
      colour: ss.color, alpha: Number(cs.opacity), boxed: el.classList.contains("bmark") ? getComputedStyle(el).getPropertyValue("--bc") || INK : null,
      icon: sr?.width ? { svg: svg.outerHTML, x: sr.left, y: sr.top, w: sr.width, h: sr.height } : null,
    });
  }
  return out;
}
/** An inline SVG as a picture (null if the browser will not have it). */
const picture = (html) => new Promise((ok) => {
  const im = new Image();
  im.onload = () => ok(im);
  im.onerror = () => ok(null);
  im.src = "data:image/svg+xml;charset=utf-8," + encodeURIComponent(html.replace("<svg", /xmlns=/.test(html) ? "<svg" : '<svg xmlns="http://www.w3.org/2000/svg"')
    .replace(/currentColor/g, INK));
});

// ------------------------------------------------------------------ the postcard
/** Text no wider than `max`: its size comes down until it fits. */
function fitText(c, text, font, size, max) {
  for (let s = size; ; s -= 1) {
    c.font = font(s);
    if (s <= size * 0.45 || c.measureText(text).width <= max) return s;
  }
}
function compass(c, x, y, r) {
  c.save();
  c.translate(x, y);
  c.scale(r / 54, r / 54);
  c.lineWidth = 1.6; c.strokeStyle = INK;
  c.beginPath(); c.arc(0, 0, 40, 0, 7); c.stroke();
  for (const [a, dark, light] of [[90, INK, SOFT], [180, INK, SOFT], [270, SOFT, INK], [0, RED, "#c9573a"]]) {
    c.save();
    c.rotate(a * Math.PI / 180);
    for (const [s, col] of [[1, dark], [-1, light]]) { c.fillStyle = col; c.beginPath(); c.moveTo(0, -54); c.lineTo(7 * s, -7); c.lineTo(0, 0); c.fill(); }
    c.restore();
  }
  c.restore();
}

/** The shot and its names on a card: 3:2 on a wide screen, 4:5 on an upright one, with a strip of paper for the words. */
async function drawCard(shot, about, names) {
  const { canvas: src, scale } = shot;
  const tall = src.width < src.height, aspect = tall ? 4 / 5 : 3 / 2;
  let sw = src.width, sh = sw / aspect;
  if (sh > src.height) { sh = src.height; sw = sh * aspect; }
  const clamp = (v, max) => Math.min(Math.max(v, 0), max);
  const sx = clamp(src.width * about.centre[0] - sw / 2, src.width - sw), sy = clamp(src.height * about.centre[1] - sh / 2, src.height - sh);

  const W = tall ? 1080 : 1600, m = Math.round(W * 0.034), w = W - 2 * m, h = Math.round(w / aspect), foot = Math.round(tall ? 172 : 150);
  const card = document.createElement("canvas");
  card.width = W;
  card.height = m + h + foot;
  const c = card.getContext("2d");
  const paper = c.createRadialGradient(W / 2, card.height / 2, W * 0.2, W / 2, card.height / 2, W * 0.85);
  paper.addColorStop(0, "#f6ecd3"); paper.addColorStop(0.65, "#efe2c4"); paper.addColorStop(1, "#dcc79a");
  c.fillStyle = paper;
  c.fillRect(0, 0, W, card.height);
  c.imageSmoothingQuality = "high";
  c.drawImage(src, sx, sy, sw, sh, m, m, w, h);

  if (names) {
    const k = w / (sw / scale);                                     // (card pixels a CSS pixel)
    const X = (x) => m + (x - sx / scale) * k, Y = (y) => m + (y - sy / scale) * k;
    c.save();
    c.beginPath(); c.rect(m, m, w, h); c.clip();
    c.textAlign = "center"; c.textBaseline = "middle"; c.lineJoin = "round";
    for (const n of shot.names) {
      c.globalAlpha = n.alpha;
      if (n.boxed) {
        c.fillStyle = "rgba(251, 238, 221, .92)"; c.fillRect(X(n.x - n.w / 2), Y(n.y - n.h / 2), n.w * k, n.h * k);
        c.fillStyle = n.boxed; c.fillRect(X(n.x - n.w / 2), Y(n.y - n.h / 2), 3 * k, n.h * k);
      }
      const im = n.icon && await picture(n.icon.svg);
      if (im) c.drawImage(im, X(n.icon.x), Y(n.icon.y), n.icon.w * k, n.icon.h * k);
      c.font = `${n.font} ${(n.size * k).toFixed(1)}px ${n.family}`;
      if ("letterSpacing" in c) c.letterSpacing = `${(n.spacing * k).toFixed(2)}px`;
      if (!n.boxed) { c.strokeStyle = "rgba(244, 233, 207, .8)"; c.lineWidth = Math.max(2, n.size * k * 0.2); c.strokeText(n.text, X(n.x), Y(n.y)); }
      c.fillStyle = n.colour;
      c.fillText(n.text, X(n.x) + (n.boxed ? k : 0), Y(n.y));
    }
    c.restore();
    if ("letterSpacing" in c) c.letterSpacing = "0px";
  }
  // the ink round the picture, as the map's own neat line
  c.strokeStyle = SOFT; c.lineWidth = 3; c.strokeRect(m - 1.5, m - 1.5, w + 3, h + 3);
  c.lineWidth = 1.2; c.strokeRect(m - 8, m - 8, w + 16, h + 16);

  // the words: what it is on the left, the rose and the address on the right
  const cinzel = (s) => `700 ${s}px Cinzel, Georgia, serif`, fell = (s) => `italic 400 ${s}px "IM Fell English", Georgia, serif`;
  const base = m + h, mid = base + foot / 2 + 4;
  c.textBaseline = "alphabetic"; c.textAlign = "right";
  c.font = cinzel(tall ? 27 : 28);
  const site = "ardacarta.com", siteW = c.measureText(site).width, roseR = foot * 0.23;
  c.fillStyle = INK; c.fillText(site, W - m, mid + 10);
  compass(c, W - m - siteW - roseR - 18, mid, roseR);
  const room = w - siteW - roseR * 2 - 60;
  c.textAlign = "left";
  const s1 = fitText(c, about.title, cinzel, tall ? 50 : 54, room);
  c.fillStyle = RED; c.fillText(about.title, m, about.sub ? mid - 2 : mid + s1 * 0.34);
  if (about.sub) { const s2 = fitText(c, about.sub, fell, tall ? 33 : 32, room); c.fillStyle = SOFT; c.fillText(about.sub, m, mid + s2 + 8); }
  return card;
}

// ------------------------------------------------------------------ the sheet
/** `atlas`, `when`: the map and the date shown, for the link. */
export function buildShare({ atlas, when, what, take }) {
  const dlg = document.createElement("dialog");
  dlg.className = "share-sheet parchment";
  dlg.setAttribute("aria-label", t("Share"));
  document.body.append(dlg);
  // (the map's own keys, the journeys' arrows and Escape, stay out of it while it is open)
  for (const ev of ["keydown", "keyup"]) dlg.addEventListener(ev, (e) => e.stopPropagation());
  dlg.addEventListener("click", (e) => { if (e.target === dlg) dlg.close(); });       // (the dark round the sheet)

  const linkTo = (params) => {
    const u = new URL(location.pathname, location.origin);
    for (const [k, v] of Object.entries({ atlas, when, ...params })) u.searchParams.set(k, v);
    return u.href.replace(/%2C/g, ",");
  };

  let busy = false, preview = null;
  dlg.addEventListener("close", () => { if (preview) URL.revokeObjectURL(preview); preview = null; dlg.replaceChildren(); });

  async function open() {
    if (busy || dlg.open) return;
    busy = true;
    try {
      const about = what(), link = linkTo(about.params);
      const [shot] = await Promise.all([take(readNames), document.fonts.load("700 40px Cinzel"), document.fonts.load('italic 30px "IM Fell English"')]);
      let names = !!about.names, file = null;
      const said = t("{title}, on Ardacarta, a 3D map of Tolkien's world", { title: about.title });
      dlg.innerHTML = `
        <button class="panel-close" data-s="close" aria-label="${t("Close")}">×</button>
        <img class="share-pic" alt="">
        <div class="share-link"><input readonly aria-label="${t("The link")}"><button data-s="copy">${t("Copy the link")}</button></div>
        <div class="share-btns">
          ${navigator.share ? `<button class="main" data-s="share">${SHARE_ICON} ${t("Share")}</button>` : ""}
          <button data-s="save">${t("Save the picture")}</button>
          ${shot?.names.length ? `<button data-s="names" aria-pressed="${names}">${t("Names on the picture")}</button>` : ""}
        </div>`;
      const pic = dlg.querySelector(".share-pic"), input = dlg.querySelector("input"), btn = (k) => dlg.querySelector(`[data-s="${k}"]`);
      input.value = link;
      input.onfocus = () => input.select();
      pic.alt = about.title;
      const draw = async () => {
        const card = shot && await drawCard(shot, about, names);
        const blob = card && await new Promise((ok) => card.toBlob(ok, "image/jpeg", 0.9));
        if (!blob) { pic.hidden = true; btn("save").hidden = true; return; }       // (the link is still good)
        const slug = about.title.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
        file = new File([blob], `ardacarta-${slug || "map"}.jpg`, { type: "image/jpeg" });
        if (preview) URL.revokeObjectURL(preview);
        pic.width = card.width; pic.height = card.height;
        pic.src = preview = URL.createObjectURL(blob);
      };
      await draw();
      const flash = (b, words) => { const was = b.textContent; b.textContent = words; setTimeout(() => { b.textContent = was; }, 1800); };
      const copy = async () => {
        try { await navigator.clipboard.writeText(link); flash(btn("copy"), t("Copied")); }
        catch { input.focus(); input.select(); }                    // (no clipboard: the link is selected, ready to copy)
      };
      btn("close").onclick = () => dlg.close();
      btn("copy").onclick = copy;
      btn("save").onclick = () => { const a = document.createElement("a"); a.href = preview; a.download = file.name; a.click(); };
      if (btn("names")) btn("names").onclick = async () => { names = !names; btn("names").setAttribute("aria-pressed", String(names)); await draw(); };
      if (btn("share")) btn("share").onclick = async () => {
        // (with a picture, many apps drop the link's own field: it goes in the words)
        const withPic = file && { files: [file], text: `${said}\n${link}` };
        const data = withPic && navigator.canShare?.(withPic) ? withPic : { title: about.title, text: said, url: link };
        try { await navigator.share(data); } catch (e) { if (e.name !== "AbortError") copy(); }
      };
      dlg.showModal();
      (btn("share") || btn("copy")).focus({ preventScroll: true });
    } finally { busy = false; }
  }
  addEventListener("ardacarta:share", open);

  // the button in the title bar, before the menu's
  const b = document.createElement("button");
  b.className = "share-toggle";
  b.title = t("Share");
  b.setAttribute("aria-label", t("Share"));
  b.innerHTML = SHARE_ICON;
  b.onclick = open;
  document.getElementById("menu-toggle")?.before(b);
  return { open, linkTo };
}
