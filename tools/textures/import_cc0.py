"""Download CC0 photo-scanned PBR textures and import them for Ardacarta.

    python -I tools/textures/import_cc0.py                 # download (resumable) + import
    python -I tools/textures/import_cc0.py --no-download   # re-import from build/downloads only
    python -I tools/textures/import_cc0.py --preview <dir> # also write contact sheets

Sources (both CC0 1.0, verified Nov 2026):
  * Poly Haven  https://polyhaven.com/license   (individual 2K JPG maps via api.polyhaven.com/files)
  * ambientCG   https://docs.ambientcg.com/license/   (1K-JPG zips via ambientcg.com/get)

Outputs:
  client/src/assets/textures/ground/<id>_{albedo,normal,rough,ao}.webp + catalog.json
      Real-world-scale PBR sets for close views (Erebor region, near-ground atlas).
  client/src/assets/textures/terrain/<id>_*.webp for rock-crag, cliff, scree, snow, sand, ash
      Map-scale atlas sets: the procedural aerial texture blended with a photo scan
      (originals kept in terrain/_procedural/). Catalog entries gain source/license.

Security: downloads land in build/downloads/<source>/<asset>/ (one folder each);
only image files are read; zip members are filtered to images and flattened.
Nothing downloaded is ever executed.
"""
from __future__ import annotations

import argparse
import io
import json
import re
import shutil
import sys
import time
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[2]
DL = ROOT / "build" / "downloads"
GROUND = ROOT / "client" / "src" / "assets" / "textures" / "ground"
TERRAIN = ROOT / "client" / "src" / "assets" / "textures" / "terrain"
UA = "Ardacarta/0.1 (open-source non-commercial fan map; CC0 texture import)"
IMG_EXT = (".jpg", ".jpeg", ".png")

# id -> (source, asset, output size, notes)
GROUND_SETS = {
    "grass-lush":   ("ambientcg", "Grass004", 1024, "Dense green grass."),
    "grass-dry":    ("polyhaven", "grass_ground", 1024, "Dry grass and dead turf over dirt."),
    "meadow":       ("ambientcg", "Ground037", 1024, "Rough pasture: damp earth, grass and moss, overgrown."),
    "forest-floor": ("polyhaven", "forest_leaves_02", 1024, "Broadleaf leaf litter with moss and twigs."),
    "needles":      ("polyhaven", "forrest_ground_03", 1024, "Conifer floor: pine needles and debris."),
    "dirt":         ("polyhaven", "dirt_floor", 1024, "Bare earth / path."),
    "mud":          ("polyhaven", "brown_mud_leaves_01", 1024, "Wet mud with leaves and stones (marsh edges)."),
    "rock-granite": ("polyhaven", "rock_face_03", 2048, "Grey weathered rock face (granite-like)."),
    "rock-dark":    ("polyhaven", "dark_rock", 2048, "Dark fissured rock (basalt-like; Mordor, Ered Lithui)."),
    "cliff":        ("polyhaven", "dark_rock_02", 2048, "Stratified, fractured rock face for steep cliffs."),
    "scree":        ("polyhaven", "rocks_ground_06", 1024, "Broken rock and gravel."),
    "snow":         ("polyhaven", "snow_02", 1024, "Smooth powdery snowfield."),
    "sand":         ("polyhaven", "sand_01", 1024, "Dry trampled sand."),
    "ash":          ("polyhaven", "burned_ground_01", 1024, "Burnt ground and ash (the Desolation, Mordor)."),
    "moss-rock":    ("polyhaven", "mossy_rock", 1024, "Rock with moss and lichen."),
}
# atlas id -> photo asset used to enrich the procedural aerial texture
# (source, asset, photo colour weight, photo saturation kept, detail strength)
ATLAS_SETS = {
    "rock-crag": ("polyhaven", "aerial_rocks_02", 0.18, 0.15, 0.85),
    "cliff":     ("polyhaven", "dark_rock_02", 0.45, 0.6, 0.85),
    "scree":     ("polyhaven", "aerial_ground_rock", 0.3, 0.4, 0.8),
    "snow":      ("polyhaven", "snow_field_aerial", 0.08, 0.0, 0.45),
    "sand":      ("polyhaven", "aerial_sand", 0.35, 1.0, 0.8),
    "ash":       ("polyhaven", "burned_ground_01", 0.45, 0.7, 0.85),
}
PH_MAPS = {"albedo": "Diffuse", "normal": "nor_gl", "rough": "Rough", "ao": "AO"}
ACG_MAPS = {"albedo": "_Color", "normal": "_NormalGL", "rough": "_Roughness", "ao": "_AmbientOcclusion"}


# ----------------------------------------------------------------- download
def _get(url: str, timeout=120) -> bytes:
    host = urllib.parse.urlparse(url).hostname or ""
    if not (host.endswith("polyhaven.com") or host.endswith("polyhaven.org") or host.endswith("ambientcg.com")
            or host.endswith("backblazeb2.com")):
        raise ValueError(f"refusing non-allow-listed host: {host}")
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except Exception as e:  # noqa: BLE001
            if attempt == 3:
                raise
            print(f"    retry {url}: {e}")
            time.sleep(3 * (attempt + 1))
    raise RuntimeError("unreachable")


def _safe_name(name: str) -> str:
    base = Path(name.replace("\\", "/")).name
    base = re.sub(r"[^A-Za-z0-9._-]", "_", base)
    if not base.lower().endswith(IMG_EXT):
        raise ValueError(f"not an image: {name}")
    return base


def download_polyhaven(asset: str, res: str = "2k") -> dict:
    folder = DL / "polyhaven" / asset
    folder.mkdir(parents=True, exist_ok=True)
    info_path = folder / "_info.json"
    if not info_path.exists():
        info = json.loads(_get(f"https://api.polyhaven.com/info/{asset}"))
        files = json.loads(_get(f"https://api.polyhaven.com/files/{asset}"))
        info_path.write_text(json.dumps({"info": info, "files": files}), encoding="utf-8")
    meta = json.loads(info_path.read_text(encoding="utf-8"))
    out = {"info": meta["info"]}
    for role, key in PH_MAPS.items():
        entry = meta["files"].get(key, {}).get(res, {}).get("jpg")
        if not entry:
            continue
        name = _safe_name(entry["url"])
        p = folder / name
        if not p.exists():
            p.write_bytes(_get(entry["url"]))
            print(f"    {asset}/{name} {p.stat().st_size / 1e6:.1f} MB")
        out[role] = p
    return out


def download_ambientcg(asset: str, variant: str = "1K-JPG") -> dict:
    folder = DL / "ambientcg" / asset
    folder.mkdir(parents=True, exist_ok=True)
    info_path = folder / "_info.json"
    if not info_path.exists():
        q = urllib.parse.urlencode({"id": asset, "include": "downloadData,dimensionsData,tagData"})
        info = json.loads(_get(f"https://ambientcg.com/api/v2/full_json?{q}"))["foundAssets"][0]
        info_path.write_text(json.dumps(info), encoding="utf-8")
    info = json.loads(info_path.read_text(encoding="utf-8"))
    if not any(folder.glob(f"*{ACG_MAPS['albedo']}.*")):
        link = None
        for folder_v in info["downloadFolders"].values():
            for cat in folder_v["downloadFiletypeCategories"].values():
                for d in cat["downloads"]:
                    if d["attribute"] == variant:
                        link = d["downloadLink"]
        if not link:
            raise RuntimeError(f"{asset}: no {variant} download")
        data = _get(link, timeout=300)
        print(f"    {asset} {variant} zip {len(data) / 1e6:.1f} MB")
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            for m in z.infolist():
                if m.is_dir() or not m.filename.lower().endswith(IMG_EXT):
                    continue                       # only images, never anything else
                (folder / _safe_name(m.filename)).write_bytes(z.read(m))
    out = {"info": info}
    for role, suffix in ACG_MAPS.items():
        hits = sorted(folder.glob(f"*{suffix}.*"))
        if hits:
            out[role] = hits[0]
    return out


def fetch(source: str, asset: str, download: bool) -> dict:
    if not download:
        folder = DL / source / asset
        if not folder.exists():
            raise FileNotFoundError(f"{folder} missing; run without --no-download")
    return download_polyhaven(asset) if source == "polyhaven" else download_ambientcg(asset)


# ----------------------------------------------------------------- images
def load(path: Path, size: int, mode="RGB") -> np.ndarray:
    im = Image.open(path)
    im = im.convert(mode)
    if im.size != (size, size):
        im = im.resize((size, size), Image.LANCZOS)
    return np.asarray(im).astype(np.float32) / 255.0


def seam_ratio(a: np.ndarray) -> float:
    """Wrap-edge discontinuity / mean interior neighbour difference (~1 = seamless)."""
    g = a if a.ndim == 2 else a.mean(-1)
    inner = np.abs(np.diff(g, axis=1)).mean() + np.abs(np.diff(g, axis=0)).mean()
    edge = np.abs(g[:, 0] - g[:, -1]).mean() + np.abs(g[0, :] - g[-1, :]).mean()
    return float(edge / max(inner, 1e-6))


def make_seamless(a: np.ndarray, border=0.12) -> np.ndarray:
    """Blend with a half-offset copy near the edges (classic offset-blend)."""
    h, w = a.shape[:2]
    b = np.roll(np.roll(a, h // 2, 0), w // 2, 1)
    y = np.minimum(np.arange(h), h - 1 - np.arange(h)) / (h * border)
    x = np.minimum(np.arange(w), w - 1 - np.arange(w)) / (w * border)
    m = np.clip(np.minimum.outer(y, x), 0, 1)
    m = m * m * (3 - 2 * m)
    if a.ndim == 3:
        m = m[..., None]
    return a * m + b * (1 - m)


def save(a: np.ndarray, path: Path, mode="RGB", q=90):
    arr = np.clip(np.round(a * 255), 0, 255).astype(np.uint8)
    im = Image.fromarray(arr, mode if mode != "L" else "L")
    path.parent.mkdir(parents=True, exist_ok=True)
    im.save(path, "WEBP", quality=q, method=6)


def renormal(n: np.ndarray) -> np.ndarray:
    v = n * 2 - 1
    v /= np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-6)
    return v * 0.5 + 0.5


def physical_tile_m(src: str, info: dict) -> float | None:
    if src == "polyhaven":
        d = info.get("dimensions")
        if d:
            return round(max(d) / 1000.0, 2)          # mm -> m
    else:
        dx = info.get("dimensionX")
        if dx:
            return round(dx / 100.0, 2)                # cm -> m
    return None


# ------------------------------------------------------------------ import
DEFAULT_TILE = {"grass-lush": 2.5, "grass-dry": 3.0, "meadow": 3.0, "forest-floor": 2.5, "needles": 2.5,
                "dirt": 2.5, "mud": 2.5, "rock-granite": 4.0, "rock-dark": 4.0, "cliff": 6.0, "scree": 3.0,
                "snow": 4.0, "sand": 3.0, "ash": 3.0, "moss-rock": 3.0}


def import_ground(download: bool) -> list[dict]:
    catalog = []
    for gid, (src, asset, size, notes) in GROUND_SETS.items():
        print(f"  ground {gid} <- {src}:{asset}")
        f = fetch(src, asset, download)
        if "albedo" not in f or "normal" not in f:
            print(f"    !! missing maps for {asset}, skipped")
            continue
        alb = load(f["albedo"], size)
        nrm = load(f["normal"], size)
        rough = load(f["rough"], size, "L") if "rough" in f else np.full((size, size), 0.85, np.float32)
        ao = load(f["ao"], size, "L") if "ao" in f else None
        sr = seam_ratio(alb)
        fixed = sr > 1.8
        if fixed:
            alb, nrm, rough = make_seamless(alb), renormal(make_seamless(nrm)), make_seamless(rough)
            if ao is not None:
                ao = make_seamless(ao)
        save(alb, GROUND / f"{gid}_albedo.webp", q=90)
        save(nrm, GROUND / f"{gid}_normal.webp", q=95)
        save(rough, GROUND / f"{gid}_rough.webp", "L", q=90)
        entry = {"id": gid, "albedo": f"{gid}_albedo.webp", "normal": f"{gid}_normal.webp",
                 "rough": f"{gid}_rough.webp"}
        if ao is not None:
            save(ao, GROUND / f"{gid}_ao.webp", "L", q=90)
            entry["ao"] = f"{gid}_ao.webp"
        tile = physical_tile_m(src, f["info"]) or DEFAULT_TILE.get(gid, 3.0)
        url = f"https://polyhaven.com/a/{asset}" if src == "polyhaven" else f"https://ambientcg.com/a/{asset}"
        entry.update({"tile_m": tile, "size": size, "source": "Poly Haven" if src == "polyhaven" else "ambientCG",
                      "asset": asset, "url": url, "license": "CC0 1.0",
                      "mean_albedo": [round(float(x), 3) for x in alb.reshape(-1, 3).mean(0)],
                      "notes": notes + (f" Seam blended (ratio {sr:.2f})." if fixed else f" Seam ratio {sr:.2f}.")})
        catalog.append(entry)
    GROUND.mkdir(parents=True, exist_ok=True)
    (GROUND / "catalog.json").write_text(json.dumps(catalog, indent=1, ensure_ascii=False), encoding="utf-8")
    return catalog


def _highpass(a: np.ndarray, sigma: float) -> np.ndarray:
    """Detail ratio a / blur(a), wrap-aware, in luminance."""
    lum = a.mean(-1)
    low = ndimage.gaussian_filter(lum, sigma, mode="wrap")
    return lum / np.maximum(low, 1e-3)


def import_atlas(download: bool) -> list[dict]:
    cat_path = TERRAIN / "catalog.json"
    catalog = json.loads(cat_path.read_text(encoding="utf-8"))
    byid = {e["id"]: e for e in catalog}
    backup = TERRAIN / "_procedural"
    backup.mkdir(exist_ok=True)
    changed = []
    for aid, (src, asset, cw, sat, dk) in ATLAS_SETS.items():
        e = byid.get(aid)
        if not e:
            print(f"  atlas {aid}: not in catalog, skipped")
            continue
        for k in ("albedo", "normal", "rough"):
            if not (backup / e[k]).exists():
                shutil.copy2(TERRAIN / e[k], backup / e[k])
        print(f"  atlas {aid} <- procedural + {src}:{asset}")
        f = fetch(src, asset, download)
        size = Image.open(backup / e["albedo"]).size[0]
        proc_a = load(backup / e["albedo"], size)
        proc_n = load(backup / e["normal"], size)
        proc_r = load(backup / e["rough"], size, "L")
        ph_a = load(f["albedo"], size)
        ph_n = load(f["normal"], size)
        ph_r = load(f["rough"], size, "L") if "rough" in f else proc_r
        if seam_ratio(ph_a) > 1.8:
            ph_a, ph_n, ph_r = make_seamless(ph_a), renormal(make_seamless(ph_n)), make_seamless(ph_r)
        # Colour: the procedural texture's large-scale structure and palette carry the map read;
        # the photo contributes its colour variation (matched to the procedural mean) and its
        # fine detail (high-pass luminance), multiplied in.
        # Desaturate the photo by `sat`, then scale its luminance to the procedural mean
        # (no per-channel matching: that shifts hues), mix in `cw` of it, and multiply
        # its high-pass luminance detail in with strength `dk`.
        lum = lambda x: x @ np.array([0.2126, 0.7152, 0.0722], np.float32)
        ph_l = lum(ph_a)[..., None]
        ph_d = ph_l + (ph_a - ph_l) * sat
        ph_d = ph_d * (lum(proc_a).mean() / max(float(lum(ph_d).mean()), 1e-3))
        base = proc_a * (1 - cw) + np.clip(ph_d, 0, 1) * cw
        detail = np.clip(_highpass(ph_a, size / 24), 0.55, 1.6) ** dk
        alb = np.clip(base * detail[..., None], 0, 1)
        alb = np.clip(alb * (lum(proc_a).mean() / max(float(lum(alb).mean()), 1e-3)), 0, 1)
        # Normals: whiteout blend of the two tangent-space normals.
        n1, n2 = proc_n * 2 - 1, ph_n * 2 - 1
        n = np.stack([n1[..., 0] + n2[..., 0] * 0.8, n1[..., 1] + n2[..., 1] * 0.8, n1[..., 2] * n2[..., 2]], -1)
        n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-6)
        rough = np.clip(proc_r * 0.5 + ph_r * 0.5, 0, 1)
        save(alb, TERRAIN / e["albedo"], q=90)
        save(n * 0.5 + 0.5, TERRAIN / e["normal"], q=95)
        save(rough, TERRAIN / e["rough"], "L", q=90)
        url = f"https://polyhaven.com/a/{asset}" if src == "polyhaven" else f"https://ambientcg.com/a/{asset}"
        e["source"] = f"procedural (tools/textures/make_terrain_textures.py) + {'Poly Haven' if src == 'polyhaven' else 'ambientCG'} {asset}"
        e["license"] = "CC0 1.0 (photo scan); procedural part: Ardacarta, CC BY-NC-SA 4.0"
        e["photo_url"] = url
        changed.append(aid)
    cat_path.write_text(json.dumps(catalog, indent=1, ensure_ascii=False), encoding="utf-8")
    return changed


# ----------------------------------------------------------------- preview
def _lit(alb: np.ndarray, nrm: np.ndarray) -> np.ndarray:
    n = nrm * 2 - 1
    L = np.array([-0.5, 0.55, 0.67])                    # light from upper-left (OpenGL: +Y = up)
    L /= np.linalg.norm(L)
    shade = np.clip((n * L).sum(-1), 0, 1) * 0.8 + 0.3
    return np.clip(alb * shade[..., None], 0, 1)


def _tile2(a: np.ndarray) -> np.ndarray:
    return np.concatenate([np.concatenate([a, a], 1)] * 2, 0)


def preview(out_dir: Path, ground_cat: list[dict], atlas_ids: list[str]):
    out_dir.mkdir(parents=True, exist_ok=True)
    cell, pad = 300, 30
    cols = 5
    rows = (len(ground_cat) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * (cell + 10) + 10, rows * (cell + pad) + 10), (236, 228, 210))
    d = ImageDraw.Draw(sheet)
    for i, e in enumerate(ground_cat):
        a = load(GROUND / e["albedo"], 256)
        n = load(GROUND / e["normal"], 256)
        img = Image.fromarray((np.clip(_tile2(_lit(a, n)), 0, 1) * 255).astype(np.uint8)).resize((cell, cell))
        x, y = 10 + (i % cols) * (cell + 10), 10 + (i // cols) * (cell + pad)
        sheet.paste(img, (x, y + pad - 8))
        d.text((x, y), f"{e['id']}  ({e['asset']}, {e['tile_m']} m)", fill=(40, 30, 20))
    sheet.save(out_dir / "ground_textures.png")
    if atlas_ids:
        cat = {e["id"]: e for e in json.loads((TERRAIN / "catalog.json").read_text(encoding="utf-8"))}
        sh = Image.new("RGB", (2 * (cell + 10) + 10, len(atlas_ids) * (cell + pad) + 10), (236, 228, 210))
        d = ImageDraw.Draw(sh)
        for j, aid in enumerate(atlas_ids):
            e = cat[aid]
            for k, folder in enumerate([TERRAIN / "_procedural", TERRAIN]):
                a = load(folder / e["albedo"], 256)
                n = load(folder / e["normal"], 256)
                img = Image.fromarray((_tile2(_lit(a, n)) * 255).astype(np.uint8)).resize((cell, cell))
                x, y = 10 + k * (cell + 10), 10 + j * (cell + pad)
                sh.paste(img, (x, y + pad - 8))
                d.text((x, y), f"{aid} {'before' if k == 0 else 'after'}", fill=(40, 30, 20))
        sh.save(out_dir / "atlas_photo_before_after.png")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-download", action="store_true")
    ap.add_argument("--preview", type=Path)
    ap.add_argument("--only", choices=["ground", "atlas"])
    a = ap.parse_args()
    dl = not a.no_download
    gc, atl = [], []
    if a.only in (None, "ground"):
        print("Ground sets:")
        gc = import_ground(dl)
    else:
        gc = json.loads((GROUND / "catalog.json").read_text(encoding="utf-8"))
    if a.only in (None, "atlas"):
        print("Atlas photo upgrade:")
        atl = import_atlas(dl)
    if a.preview:
        preview(a.preview, gc, atl or list(ATLAS_SETS))
    total = sum(p.stat().st_size for p in DL.rglob("*") if p.is_file() and p.parent.parent.name in ("polyhaven", "ambientcg"))
    print(f"downloads on disk: {total / 1e6:.0f} MB")


if __name__ == "__main__":
    sys.exit(main())
