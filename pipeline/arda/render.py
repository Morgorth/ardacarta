"""Turn compiled layers into images and web map tiles."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

from .climate import BIOMES
from .grid import Grid, xy_to_lonlat, tile_span_m, HALF


def _hex(c: str) -> tuple[int, int, int]:
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


GROUND = np.array([_hex(b["ground_color"]) for b in BIOMES], dtype=np.float32) / 255.0
THEMATIC = np.array([_hex(b["map_color"]) for b in BIOMES], dtype=np.uint8)


def hillshade(elev: np.ndarray, res_m: float, azimuth=315.0, altitude=40.0, z_factor=None) -> np.ndarray:
    # Coarse grids flatten slopes, so exaggerate more as pixels get bigger
    # (the usual cartographic practice for small-scale relief shading).
    if z_factor is None:
        z_factor = max(1.6, (res_m / 25.0) ** 0.5)
    gy, gx = np.gradient(elev.astype(np.float32) * z_factor, res_m)
    slope = np.pi / 2 - np.arctan(np.hypot(gx, gy))
    aspect = np.arctan2(-gx, gy)
    az, alt = np.radians(360 - azimuth + 90), np.radians(altitude)
    shade = np.sin(alt) * np.sin(slope) + np.cos(alt) * np.cos(slope) * np.cos(az - aspect)
    return np.clip(shade, 0, 1).astype(np.float32)


def natural_color(elev, biome, slope_deg, temp, water, land, res_m, grid) -> np.ndarray:
    """A 'satellite-like' colour image: ground colour, exposed rock, snow, water, light."""
    rgb = GROUND[biome]
    # Soften the seams between biomes (keeps sea/land edges crisp below).
    rgb = np.stack([ndimage.gaussian_filter(rgb[..., i], 1.2) for i in range(3)], axis=-1)
    # Mottling: vegetation density varies, as on satellite imagery.
    from . import noise as _n
    mottle = 1.0 + 0.07 * 6.0 * _n.fbm(grid, 12.0, 4, 0.6, seed=303) \
                 + 0.05 * 6.0 * _n.fbm(grid, 60.0, 3, 0.5, seed=304)
    rgb = rgb * mottle[..., None]
    rock = np.array([0.43, 0.41, 0.39], dtype=np.float32)
    rock_w = np.clip((slope_deg - 22) / 18, 0, 1)[..., None] * land[..., None]
    rgb = rgb * (1 - rock_w) + rock * rock_w
    snow_w = (np.clip((-temp - 2) / 5, 0, 1) * np.clip((elev - 900) / 400, 0, 1))[..., None]
    rgb = rgb * (1 - snow_w) + np.array([0.94, 0.95, 0.97], dtype=np.float32) * snow_w
    # Water: shallow seas lighter than deep ones; lakes and rivers flat blue.
    depth = np.clip(-elev / 3000.0, 0, 1)[..., None]
    sea = np.array([0.20, 0.36, 0.45], dtype=np.float32) * (1 - depth) + np.array([0.10, 0.20, 0.30]) * depth
    inland_water = np.array([0.22, 0.38, 0.46], dtype=np.float32)
    rgb = np.where((~land)[..., None], sea, rgb)
    rgb = np.where((land & water)[..., None], inland_water, rgb)
    shade = hillshade(np.where(land, elev, 0), res_m)
    light = (0.55 + 0.75 * shade)[..., None]
    rgb = np.where(land[..., None] & ~water[..., None], rgb * light, rgb)
    return (np.clip(rgb, 0, 1) * 255).astype(np.uint8)


def thematic_biome(biome, elev, land, res_m) -> np.ndarray:
    rgb = THEMATIC[biome].astype(np.float32) / 255.0
    shade = hillshade(np.where(land, elev, 0), res_m)
    rgb = np.where(land[..., None], rgb * (0.7 + 0.45 * shade)[..., None], rgb)
    return (np.clip(rgb, 0, 1) * 255).astype(np.uint8)


def terrarium(elev: np.ndarray) -> np.ndarray:
    v = np.clip(elev + 32768.0, 0, 65535.99)
    r = np.floor(v / 256.0)
    g = np.floor(v - r * 256.0)
    b = np.floor((v - r * 256.0 - g) * 256.0)
    return np.stack([r, g, b], axis=-1).astype(np.uint8)


def mercator_height_correction(grid: Grid) -> np.ndarray:
    """Web map engines convert metres to map units with the latitude scale of the
    *displayed* position. Our world is planar, so pre-multiply heights by
    cos(display latitude) to keep true proportions everywhere."""
    _, ys = grid.px_centres_xy()
    _, lat = xy_to_lonlat(np.zeros_like(ys), ys)
    return np.cos(np.radians(lat)).astype(np.float32)[:, None]


def _downsample(a: np.ndarray, f: int, mode: str) -> np.ndarray:
    if f == 1:
        return a
    h, w = a.shape[:2]
    a = a[: h - h % f, : w - w % f]
    if mode == "mean":
        return a.reshape(h // f, f, w // f, f, *a.shape[2:]).mean(axis=(1, 3))
    return a[f // 2 :: f, f // 2 :: f]  # 'nearest' for categorical data


def write_tiles(img: np.ndarray, grid: Grid, out_dir: Path, zooms: range, fmt: str,
                mode: str = "mean", encode=None) -> int:
    """Slice an array aligned to `grid` into z/x/y tiles. Returns the tile count.
    `encode(level_array)` converts a downsampled level to uint8 RGB (e.g. Terrarium)."""
    n = 0
    for z in zooms:
        f = 2 ** (grid.zoom - z)
        if f < 1:
            raise ValueError("Upsampled zooms are not supported; raise base_zoom instead")
        level = _downsample(img.astype(np.float32) if mode == "mean" else img, f, mode)
        if encode is not None:
            level = encode(level, f)
        tx0, ty0 = grid.tile_origin(z)
        tp = grid.tile_px
        for j in range(level.shape[0] // tp):
            for i in range(level.shape[1] // tp):
                tile = level[j * tp:(j + 1) * tp, i * tp:(i + 1) * tp]
                p = out_dir / str(z) / str(tx0 + i) / f"{ty0 + j}.{fmt}"
                p.parent.mkdir(parents=True, exist_ok=True)
                Image.fromarray(tile.astype(np.uint8)).save(p, optimize=(fmt == "png"), quality=88)
                n += 1
    return n


def save_preview(img: np.ndarray, path: Path, max_px: int = 2400) -> None:
    im = Image.fromarray(img)
    im.thumbnail((max_px, max_px), Image.LANCZOS)
    path.parent.mkdir(parents=True, exist_ok=True)
    im.save(path)
