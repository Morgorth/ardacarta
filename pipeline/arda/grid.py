"""The Arda Grid: one planar coordinate system for every age.

* Canonical coordinates are planar metres (x east, y north), numerically equal
  to Web Mercator (EPSG:3857) metres. Arda was flat until the Downfall of
  Númenor, so a plane is not even a simplification for the early ages.
* Source GeoJSON stores the inverse-Mercator 'display lon/lat' of those metres,
  so geojson.io, QGIS and GitHub's map preview open the files unchanged.
  Those lon/lat values are NOT Earth positions.
* The modelling domain is a block of Web Mercator tiles at `domain.zoom`, so
  every raster built at `base_zoom` slices into map tiles with no resampling.
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np

REF = Path(__file__).resolve().parents[2] / "data" / "reference" / "crs.json"
R = 6378137.0
HALF = math.pi * R  # 20 037 508.34 m


def tile_span_m(z: int) -> float:
    return 2 * HALF / (2 ** z)


def lonlat_to_xy(lon, lat):
    lon, lat = np.asarray(lon, dtype=np.float64), np.asarray(lat, dtype=np.float64)
    x = R * np.radians(lon)
    y = R * np.log(np.tan(np.pi / 4 + np.radians(lat) / 2))
    return x, y


def xy_to_lonlat(x, y):
    x, y = np.asarray(x, dtype=np.float64), np.asarray(y, dtype=np.float64)
    lon = np.degrees(x / R)
    lat = np.degrees(2 * np.arctan(np.exp(y / R)) - np.pi / 2)
    return lon, lat


@dataclass(frozen=True)
class Grid:
    """A raster grid aligned to the Web Mercator tile pyramid."""
    zoom: int          # zoom whose 256-px tile pixels are this grid's pixels
    tile_px: int
    x0: float          # west edge (m)
    y1: float          # north edge (m)
    width: int         # pixels
    height: int

    @property
    def res(self) -> float:
        return tile_span_m(self.zoom) / self.tile_px

    @property
    def shape(self) -> tuple[int, int]:
        return self.height, self.width

    def xy_to_px(self, x, y):
        """Planar metres -> fractional (col, row)."""
        return (np.asarray(x) - self.x0) / self.res, (self.y1 - np.asarray(y)) / self.res

    def lonlat_to_px(self, lon, lat):
        return self.xy_to_px(*lonlat_to_xy(lon, lat))

    def px_centres_xy(self):
        cols = self.x0 + (np.arange(self.width) + 0.5) * self.res
        rows = self.y1 - (np.arange(self.height) + 0.5) * self.res
        return cols, rows

    def window(self, r0: int, r1: int, c0: int, c1: int) -> "Grid":
        """A sub-grid (same resolution) covering rows r0:r1, cols c0:c1."""
        return Grid(self.zoom, self.tile_px, self.x0 + c0 * self.res, self.y1 - r0 * self.res, c1 - c0, r1 - r0)

    def tile_origin(self, z: int) -> tuple[int, int]:
        """Index (tx, ty) of the tile at zoom z whose NW corner is this grid's NW corner."""
        span = tile_span_m(z)
        return round((self.x0 + HALF) / span), round((HALF - self.y1) / span)


@lru_cache(maxsize=1)
def crs() -> dict:
    return json.loads(REF.read_text(encoding="utf-8"))


def domain_grid(zoom: int | None = None) -> Grid:
    """The full modelling domain at `zoom` (defaults to crs.json base_zoom)."""
    c = crs()
    d = c["domain"]
    z = c["base_zoom"] if zoom is None else zoom
    span = tile_span_m(d["zoom"])
    x0 = -HALF + d["tiles_x"][0] * span
    y1 = HALF - d["tiles_y"][0] * span
    ntx = d["tiles_x"][1] - d["tiles_x"][0] + 1
    nty = d["tiles_y"][1] - d["tiles_y"][0] + 1
    scale = 2 ** (z - d["zoom"])
    tp = c["tile_px"]
    return Grid(z, tp, x0, y1, ntx * scale * tp, nty * scale * tp)


def geom_to_px(geom: dict, grid: Grid) -> dict:
    """Return a copy of a GeoJSON geometry with lon/lat converted to grid pixels."""
    def conv(coords):
        if isinstance(coords[0], (int, float)):
            c, r = grid.lonlat_to_px(coords[0], coords[1])
            return [float(c), float(r)]
        return [conv(c) for c in coords]
    return {"type": geom["type"], "coordinates": conv(geom["coordinates"])}


def true_latitude(y_m, grid_anchor_y: float, anchor_lat: float, m_per_degree: float = 111_200.0):
    """In-world latitude (for sun and climate), from Tolkien's Letter 294 anchoring."""
    return anchor_lat + (np.asarray(y_m) - grid_anchor_y) / m_per_degree
