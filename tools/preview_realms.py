"""Draw an atlas's political history (data/realms) over its painted map, one PNG per moment, to check the borders
by eye before looking at them in 3D. Built the way the client draws them (client/src/atlas/realms.js): each realm's
lands painted in order (a later realm over an earlier one), only the land washed, an inked line wherever one realm
meets another or the unclaimed land.

    python -m tools.preview_realms third-age [out_dir] [--lands]

`--lands` draws instead every land's outline and id on one sheet. Out: build/preview/realms-<atlas>/ by default.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

from pipeline.realms import realms_for

ROOT = Path(__file__).resolve().parents[1]
SCALE = 2          # preview px per atlas paint px (downsampled)


def hexrgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def main(aid: str, out: Path | None, lands_only: bool) -> None:
    date_dir = sorted((ROOT / "build" / "atlas" / aid).glob("*/meta.json"))[-1].parent
    meta = json.loads((date_dir / "meta.json").read_text(encoding="utf-8"))
    cx, cy = meta["origin_km"][0] * 1000, meta["origin_km"][1] * 1000
    H = realms_for(aid, cx, cy)
    paint = Image.open(date_dir / "paint.png").convert("RGB")
    W0, H0 = paint.size
    paint = paint.resize((W0 // SCALE, H0 // SCALE), Image.LANCZOS)
    w, h = paint.size
    sx, sz = meta["size_km"]
    # (R: signed coast distance, 128 at the shore; split off first: a resize of the RGBA would premultiply by its alpha)
    coast = Image.open(date_dir / "sdf.png").split()[0].resize((w, h), Image.BILINEAR)
    land = np.asarray(coast).astype(np.float32) > 128

    def px(p):
        return ((p[0] + sx / 2) / sx * w, (p[1] + sz / 2) / sz * h)

    out = out or ROOT / "build" / "preview" / f"realms-{aid}"
    out.mkdir(parents=True, exist_ok=True)
    try:
        font = ImageFont.truetype("arial.ttf", 13)
        big = ImageFont.truetype("arialbd.ttf", 15)
    except OSError:
        font = big = ImageFont.load_default()
    base = Image.fromarray((np.asarray(paint).astype(np.float32) * 0.85 + 255 * 0.15).astype(np.uint8))
    bd = ImageDraw.Draw(base)
    for r in meta["rivers"]:
        bd.line([px(p) for p in r["points"]], fill=(70, 120, 170), width=1)
    for pl in meta["places"]:
        if pl["type"] in ("city", "fortress", "town", "elven-realm", "dwarf-realm", "realm") or pl.get("featured"):
            x, y = px((pl["x"], pl["z"]))
            bd.ellipse([x - 2, y - 2, x + 2, y + 2], fill=(30, 30, 30))
            bd.text((x + 3, y - 7), pl["label"], fill=(30, 30, 30), font=font)

    if lands_only:
        im = base.copy()
        d = ImageDraw.Draw(im)
        for i, (lid, ring) in enumerate(H["lands"].items()):
            c = hexrgb(["#c0392b", "#2266cc", "#228833", "#aa7700", "#8833aa", "#007788"][i % 6])
            d.line([px(p) for p in ring] + [px(ring[0])], fill=c, width=2)
            xs, ys = zip(*[px(p) for p in ring])
            d.text((sum(xs) / len(xs), sum(ys) / len(ys)), lid, fill=c, font=big)
        im.save(out / "lands.png")
        print(out / "lands.png")
        return

    every = [(k, n, m) for k, st in enumerate(H["stories"]) for n, m in enumerate(st["moments"])]
    for k_story, n, m in every:
        ids = np.zeros((h, w), np.int32)
        cols = [(0, 0, 0)]
        for k, r in enumerate(m["realms"], start=1):
            mask = Image.new("L", (w, h), 0)
            md = ImageDraw.Draw(mask)
            for lid in r["lands"]:
                md.polygon([px(p) for p in H["lands"][lid]], fill=255)
            ids[np.asarray(mask) > 0] = k
            cols.append(hexrgb(H["realms"][r["realm"]]["colour"]))
        ids[~land] = 0
        cols = np.array(cols, np.float32)
        img = np.asarray(base).astype(np.float32)
        tint = cols[ids]
        a = np.where(ids > 0, 0.42, 0.0)[..., None]
        # the hatched realms (lost, contested): every other stripe
        for k, r in enumerate(m["realms"], start=1):
            if r.get("style") in ("contested", "occupied", "watched"):
                yy, xx = np.mgrid[0:h, 0:w]
                stripe = ((xx + yy) // 5) % 2 == 0
                a[(ids == k) & stripe] = 0.08
        img = img * (1 - a) + tint * a
        edge = np.zeros((h, w), bool)
        edge[:, 1:] |= ids[:, 1:] != ids[:, :-1]
        edge[1:, :] |= ids[1:, :] != ids[:-1, :]
        edge &= ndimage.binary_dilation(land, iterations=1)
        edge &= ndimage.binary_erosion(land, iterations=1) | (ids > 0)
        img[edge] = img[edge] * 0.2 + np.array([40, 25, 15]) * 0.8
        im = Image.fromarray(img.clip(0, 255).astype(np.uint8))
        d = ImageDraw.Draw(im)
        for k, r in enumerate(m["realms"], start=1):
            if r.get("label") is False:
                continue
            if "label" in r:
                x, y = px(r["label"])
            else:
                dist = ndimage.distance_transform_edt(ids == k)
                if dist.max() == 0:
                    continue
                y, x = np.unravel_index(np.argmax(dist), dist.shape)
            name = H["realms"][r["realm"]]["name"]["en"]
            d.text((x, y), name.upper(), fill=(20, 12, 8), font=big, anchor="mm")
        for a_ in m["arrows"]:
            c = hexrgb(H["sides"][a_["side"]]["colour"])
            pts = [px(p) for p in a_["path"]]
            d.line(pts, fill=c, width=4)
            (x0, y0), (x1, y1) = pts[-2], pts[-1]
            d.ellipse([x1 - 5, y1 - 5, x1 + 5, y1 + 5], fill=c)
        for mk in m["marks"]:
            x, y = px(mk["at"])
            d.rectangle([x - 3, y - 3, x + 3, y + 3], fill=(200, 30, 20))
            d.text((x + 5, y + 2), mk.get("label", {}).get("en", mk["kind"]), fill=(120, 10, 5), font=font)
        d.rectangle([0, 0, w, 24], fill=(245, 235, 210))
        d.text((8, 4), f"{n}: {m['date']} - {m['title']['en']}", fill=(20, 12, 8), font=big)
        f = out / (f"{n:02d}.png" if k_story == 0 else f"s{k_story}-{n:02d}.png")
        im.save(f)
        print(f)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    main(args[0] if args else "third-age", Path(args[1]) if len(args) > 1 else None, "--lands" in sys.argv)
