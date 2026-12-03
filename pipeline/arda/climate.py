"""Derive climate and a default biome; contributor polygons then override it.

Climate model (v0, intentionally simple and documented):
* Temperature: in-world latitude from Tolkien's Letter 294 anchoring (Hobbiton
  at the latitude of Oxford, Minas Tirith at that of Florence), fitted to
  present-day Oxford (~10.5 °C) and Florence (~15.2 °C), with a 6.5 °C/km lapse
  rate. The north is colder than its latitude: "the cold of Morgoth" lingers there
  (LotR Appendix A I, of the Lossoth of Forochel), so north Eriador is cool, Angmar
  and the feet of the Grey Mountains are taiga and tundra, and beyond them is ice.
* Precipitation: moist westerlies off the Great Sea, swept west to east row by
  row. Air loses moisture as it travels inland and rains out on windward
  slopes, which leaves rain shadows in the lee of mountains. South of the Mouths of
  Anduin (the latitude of Troy, Letter 294) the air dries: Harondor and Umbar are
  dry, Harad a desert.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from scipy import ndimage

from . import noise
from .grid import Grid, crs, geom_to_px
from .raster import polygon_mask
from .sources import at, load_layer, of_kind

BIOMES = json.loads((Path(__file__).resolve().parents[2] / "data" / "reference" / "biomes.json")
                    .read_text(encoding="utf-8"))["biomes"]
BIOME_IDS = [b["id"] for b in BIOMES]
COVER_WOBBLE_GAIN = 6.6   # scales noise to ~unit std; fixed so every grid agrees
BIOME_INDEX = {b: i for i, b in enumerate(BIOME_IDS)}


def latitude(grid: Grid) -> np.ndarray:
    a = crs()["latitude_anchor"]
    _, ys = grid.px_centres_xy()
    lat_rows = a["latitude"] + (ys - a["y_m"]) / 111_200.0
    return np.repeat(lat_rows[:, None], grid.width, axis=1).astype(np.float32)


def temperature(grid: Grid, elev: np.ndarray, land: np.ndarray) -> np.ndarray:
    lat = latitude(grid)
    t = 10.5 + 0.589 * (51.75 - lat)
    t -= np.clip(lat - 60.0, 0, None) * 0.9          # polar cold beyond ~60°
    # The cold of Morgoth (Appendix A I): growing north of the Shire, steeper past the Grey Mountains (~56°), so that
    # Forodwaith beyond them is an ice waste (sea level: ~8 °C at Fornost, ~4 at Erebor, -2 at Gundabad, -10 at 58°).
    # (its reach wanders by a degree or so, a few hundred km at a time, so the ice's margin runs in lobes and bays
    # instead of along a parallel)
    # (noise.fbm spreads only ~0.15 about 0: COVER_WOBBLE_GAIN brings it to ~1, so this wanders ~±1° (at most ~3°) in lobes of
    # some 350 km, with smaller bays ~±0.4°)
    lw = lat + COVER_WOBBLE_GAIN * (0.9 * noise.fbm(grid, 350.0, 3, 0.5, seed=103) + 0.35 * noise.fbm(grid, 110.0, 3, 0.5, seed=105))
    t -= (1.4 * np.clip(lw - 52.0, 0, None) + 3.5 * np.clip(lw - 55.5, 0, None)
          + 2.0 * np.clip(lw - 58.0, 0, None))
    t -= np.clip(elev, 0, None) * 0.0065            # lapse rate
    # Regional variation (±~1.5 °C) so biome limits don't follow parallels exactly.
    t += 1.5 * noise.fbm(grid, 300.0, 4, 0.5, seed=101)
    return t.astype(np.float32)


def precipitation(grid: Grid, elev: np.ndarray, land: np.ndarray) -> np.ndarray:
    km = grid.res / 1000.0
    h, w = elev.shape
    z = ndimage.gaussian_filter(np.clip(elev, 0, None), sigma=max(1.0, 15.0 / km))
    precip = np.zeros_like(elev, dtype=np.float32)
    moisture = np.ones(h, dtype=np.float32)
    prev = z[:, 0]
    P0, P_ORO = 900.0, 900.0      # mm/yr at the coast; extra on windward slopes
    L_DRY, L_ORO, L_SEA = 1500.0, 320.0, 300.0   # km scales: inland drying, rain-out, recharge
    dry_step = np.exp(-km / L_DRY)
    for c in range(w):
        zc = z[:, c]
        oro = np.clip((zc - prev) / (km * 1000.0) * 180.0, 0, 3.0)   # windward slope index
        sea = ~land[:, c]
        precip[:, c] = moisture * (P0 + P_ORO * oro)
        moisture = np.where(sea, np.minimum(1.0, moisture + km / L_SEA),
                            moisture * dry_step * np.exp(-oro * km / L_ORO))
        moisture = np.clip(moisture, 0.03, 1.0)
        prev = zc
    # Latitude: from the Mouths of Anduin (~40°) the air dries, the west wind's moisture too: Harondor half dry, Umbar
    # semi-desert, Harad south of ~36° a desert.
    lat = latitude(grid)
    # (its reach wanders too, so the dry lands' edge runs in tongues and bays, not along a parallel)
    lw = lat + COVER_WOBBLE_GAIN * 0.9 * noise.fbm(grid, 280.0, 3, 0.5, seed=104)
    dry = np.clip((40.3 - lw) / 4.5, 0.0, 1.0)
    precip *= 1.0 - 0.97 * dry ** 0.7
    precip *= np.where(lat > 62, 0.7, 1.0)
    precip *= 1.0 + 0.18 * noise.fbm(grid, 250.0, 4, 0.5, seed=102)
    return ndimage.gaussian_filter(precip, sigma=2).astype(np.float32)


def derive_biome(temp, precip, elev, land, water, slope_deg) -> np.ndarray:
    b = np.full(temp.shape, BIOME_INDEX["grassland"], dtype=np.uint8)

    def put(mask, name):
        b[mask] = BIOME_INDEX[name]

    put((temp >= 3) & (precip >= 500), "woodland")
    put((temp >= 3) & (temp < 18) & (precip >= 750), "broadleaf-forest")
    put((temp >= 3) & (temp < 7) & (precip >= 550), "conifer-forest")      # the cool north: pine, spruce and fir
    put((temp >= 14) & (precip >= 300) & (precip < 900), "mediterranean")
    put((temp >= 12) & (precip < 300), "semi-desert")
    put((temp >= 18) & (precip < 150), "desert")
    put((temp < 3) & (precip >= 350), "taiga")
    put(temp < -2, "tundra")
    put((elev > 1400) & (temp < 2), "alpine")
    put((slope_deg > 32) & (elev > 600), "bare-rock")
    put(temp < -8, "ice")
    put(~land, "ocean")
    put(land & water, "lake")
    return b


def apply_cover_overrides(grid: Grid, when: str, biome: np.ndarray, land: np.ndarray,
                          seed: int = 1, edge_km: float = 14.0) -> np.ndarray:
    """Contributor polygons in data/sources/cover win over derived biomes.
    Larger polygons are painted first so smaller, more specific ones win.
    Edges are warped by up to ~edge_km with noise so sketched outlines read
    as natural forest edges rather than straight lines; a polygon's own
    `edge_km` property overrides it."""
    km = grid.res / 1000.0
    feats = of_kind(at(load_layer("cover"), when), "cover")
    feats.sort(key=lambda f: -_approx_area(f))
    out = biome.copy()
    wobble = noise.fbm(grid, 70.0, None, 0.6, seed + 11) * COVER_WOBBLE_GAIN   # edges move ~±edge_km
    pad = int(edge_km * 3 / km) + 2
    h, w = biome.shape
    for f in feats:
        g = geom_to_px(f["geometry"], grid)
        m = polygon_mask([g], biome.shape)
        rows, cols = np.nonzero(m)
        if rows.size == 0:
            continue
        r0, r1 = max(0, rows.min() - pad), min(h, rows.max() + pad + 1)
        c0, c1 = max(0, cols.min() - pad), min(w, cols.max() + pad + 1)
        sub = m[r0:r1, c0:c1]
        signed = (ndimage.distance_transform_edt(sub) - ndimage.distance_transform_edt(~sub)) * km
        # (a polygon may set its own edge_km: a delta's fen is bounded by its sea and its channels, and the default
        # wander, some 14 km times a noise of about unit spread, ate the narrow lobe of the Ethir Anduin whole)
        ek = f["properties"].get("edge_km", edge_km)
        soft = (signed + ek * wobble[r0:r1, c0:c1]) > 0
        win = out[r0:r1, c0:c1]
        paint = soft & land[r0:r1, c0:c1] & (win != BIOME_INDEX["lake"])
        win[paint] = BIOME_INDEX[f["properties"]["biome"]]
    return out


def _approx_area(f):
    g = f["geometry"]
    polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
    area = 0.0
    for poly in polys:
        ring = np.array(poly[0])
        x, y = ring[:, 0], ring[:, 1]
        area += 0.5 * abs(np.dot(x, np.roll(y, 1)) - np.dot(y, np.roll(x, 1)))
    return area


def slope_degrees(elev: np.ndarray, res_m: float) -> np.ndarray:
    gy, gx = np.gradient(elev.astype(np.float32), res_m)
    return np.degrees(np.arctan(np.hypot(gx, gy)))
