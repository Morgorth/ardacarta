"""Rasterise GeoJSON geometries (already in pixel coordinates) with Pillow.

No GDAL needed. Polygons honour holes (inner rings are subtracted)."""
from __future__ import annotations

import numpy as np
from PIL import Image, ImageDraw


def _rings(geom: dict):
    t = geom["type"]
    if t == "Polygon":
        yield geom["coordinates"]
    elif t == "MultiPolygon":
        yield from geom["coordinates"]


def _lines(geom: dict):
    t = geom["type"]
    if t == "LineString":
        yield geom["coordinates"]
    elif t == "MultiLineString":
        yield from geom["coordinates"]
    elif t in ("Polygon", "MultiPolygon"):
        for poly in _rings(geom):
            yield from poly


def polygon_mask(geoms: list[dict], shape: tuple[int, int]) -> np.ndarray:
    """Boolean mask of the union of polygons. Coordinates must be pixel (col, row)."""
    h, w = shape
    img = Image.new("L", (w, h), 0)
    draw = ImageDraw.Draw(img)
    for g in geoms:
        for poly in _rings(g):
            outer, *holes = poly
            draw.polygon([tuple(p) for p in outer], fill=255)
            for hole in holes:
                draw.polygon([tuple(p) for p in hole], fill=0)
    return np.asarray(img) > 127


def line_mask(geoms: list[dict], shape: tuple[int, int], width_px: int = 1) -> np.ndarray:
    h, w = shape
    img = Image.new("L", (w, h), 0)
    draw = ImageDraw.Draw(img)
    for g in geoms:
        for line in _lines(g):
            if len(line) >= 2:
                draw.line([tuple(p) for p in line], fill=255, width=max(1, width_px))
            elif len(line) == 1:
                draw.point(tuple(line[0]), fill=255)
    return np.asarray(img) > 127


def line_values(lines: list[tuple[list, list[float]]], shape: tuple[int, int]) -> tuple[np.ndarray, np.ndarray]:
    """Burn per-vertex values along polylines (linearly interpolated per segment).

    `lines` is a list of (pixel_coords, values). Returns (value_raster, mask)."""
    h, w = shape
    val = np.full((h, w), np.nan, dtype=np.float32)
    for coords, values in lines:
        for (x0, y0), (x1, y1), v0, v1 in zip(coords[:-1], coords[1:], values[:-1], values[1:]):
            n = int(max(abs(x1 - x0), abs(y1 - y0)) * 2) + 2
            t = np.linspace(0.0, 1.0, n)
            xs = np.round(x0 + (x1 - x0) * t).astype(int)
            ys = np.round(y0 + (y1 - y0) * t).astype(int)
            vs = v0 + (v1 - v0) * t
            ok = (xs >= 0) & (xs < w) & (ys >= 0) & (ys < h)
            xs, ys, vs = xs[ok], ys[ok], vs[ok]
            # Where rivers meet, keep the lower value so water always flows downhill.
            cur = val[ys, xs]
            val[ys, xs] = np.where(np.isnan(cur), vs, np.minimum(cur, vs))
    return val, ~np.isnan(val)
