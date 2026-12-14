"""The two worlds of the "Arda and our Earth" film (client/earth.html): Tolkien's Arda and our Earth, painted in the
atlas's colours, as textures the page blends one into the other.

    python -m tools.earth_world              # build/earth/*.webp|png|bin (served at /earth/) and client/src/earth/earth-world.json
    python -m tools.earth_world --preview    # small, fast, for designing: previews in build/earth-preview/
    python -m tools.earth_world --json       # only earth-world.json (names, pairs, ranges), in seconds

Arda is our atlas's own map, laid on the Earth at its true size (tools/earth_frames.py: Hobbiton at Oxford):
  * the all-ages atlas sheet (paint, relief, coasts) where it reaches: Aman, the Helcaraxë, Beleriand, Númenor and
    the west of Middle-earth;
  * around it the built map of the Years of the Trees (build/yt-1490: elevation and biomes, coloured like the
    atlas): all of Aman, the northern ice, Middle-earth to the Orocarni and the deserts of the south;
  * beyond that, the rest of Tolkien's world after his map of Arda in the Ambarkanta (The Shaping of Middle-earth),
    redrawn from its relations, never traced: the Hither Lands running on east to the East Sea and south to the
    Sea of Ringil, the Dark Land beyond the East Sea, the East Land and the Walls of the Sun on the eastern rim, Aman
    running on south along the western rim, and the Outer Sea round it all.

Our Earth is drawn the same way: Natural Earth's land (public domain), with relief and biomes of our own making
(the great ranges and deserts by hand), coloured with the same palette, so one world can flow into the other.

Each world is two textures, a world one (equirectangular) and a sharper one of the region the story comes close to:
  *-color: the land's colour, its relief shaded in (the sea is the page's own);
  *-relief: R height (0-255: 0-8000 m), G signed distance to the shore (128 the shore, land below), and for Arda
    B the shore after the War of Wrath (Beleriand drowned, Númenor raised), A the shore in the days of the Lamps
    (no Helcar nor Ringil yet, the lake of Almaren).
And arda-trees.bin: the board-game trees of Arda's woods and the faceted peaks of its ranges (and of ours), as rows
of float32 (lon, lat, kind, seed or height); the page stands a piece on each.
"""
from __future__ import annotations

import argparse
import json
import math
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage
from shapely.geometry import Polygon, shape

from pipeline.arda.grid import lonlat_to_xy, R as _R_GRID
from tools import earth_data as ED
from tools.earth_frames import (PC, DISC_KNEE, DISC_SLOPE, DISC_W, arda_to_ll, display_ll_to_ll, ll_to_arda,
                                to_disc, from_disc, to_plane, from_plane)

Image.MAX_IMAGE_PIXELS = None
ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "build" / "earth"           # (served at /earth/: Vite serves build/, stage-site.mjs ships it)
SRC = ROOT / "client" / "src" / "earth"
PREVIEW = ROOT / "build" / "earth-preview"
NE = ROOT / "build" / "downloads" / "natural-earth" / "ne_50m_admin_0_countries.geojson"
SHEET = ROOT / "build" / "atlas" / "all-ages" / "all"
YT = ROOT / "build" / "yt-1490"
TA = ROOT / "build" / "ta-2941"

REGION = (-72.0, 56.0, 12.0, 78.0)     # lon0, lon1, lat0, lat1: where the story comes close (Aman to the Black Sea)
# (and, sharper, Beleriand and Middle-earth at about the atlas's own 1.2 km a pixel: the paint and heights of its
# sheets, not a third of them. Only for the full tiers: on phones the region's is enough, and memory is short)
DETAIL = (-24.0, 44.0, 26.0, 66.0)
DETAIL_STEP = 0.015
TA_NORTH_KM = 220.0                    # how far past the Third Age map's northern edge its shore is carried on
R_SDF = 3.0                            # degrees of signed distance kept either side of the shore
H_MAX = 8000.0                         # metres at 255

BIOMES = json.loads((ROOT / "data" / "reference" / "biomes.json").read_text(encoding="utf8"))
BIOME_IDS = [b["id"] for b in BIOMES] if isinstance(BIOMES, list) else [b["id"] for b in BIOMES["biomes"]]


def bid(name):
    return BIOME_IDS.index(name)


# --- grids ---------------------------------------------------------------------------------------------------------

class Grid:
    """A lon/lat grid, pixel centres, rows from the north."""

    def __init__(self, lon0, lon1, lat0, lat1, w, h):
        self.lon0, self.lon1, self.lat0, self.lat1, self.w, self.h = lon0, lon1, lat0, lat1, w, h
        self.dlon, self.dlat = (lon1 - lon0) / w, (lat1 - lat0) / h
        lon = lon0 + (np.arange(w) + 0.5) * self.dlon
        lat = lat1 - (np.arange(h) + 0.5) * self.dlat
        self.LON, self.LAT = np.meshgrid(lon, lat)

    def px(self, lon, lat):
        return (np.asarray(lon) - self.lon0) / self.dlon, (self.lat1 - np.asarray(lat)) / self.dlat

    def raster(self, polys, value=255, img=None):
        """Fill shapely polygons (lon/lat) into an L image of the grid."""
        img = img or Image.new("L", (self.w, self.h), 0)
        d = ImageDraw.Draw(img)
        for g in polys:
            for p in (g.geoms if hasattr(g, "geoms") else [g]):
                if p.is_empty: continue
                offs = (-360, 0, 360) if self.lon1 - self.lon0 >= 359 else (0,)
                for off in offs:
                    ring = list(zip(*self.px(np.array(p.exterior.coords)[:, 0] + off, np.array(p.exterior.coords)[:, 1])))
                    d.polygon(ring, fill=value)
                    for hole in p.interiors:
                        hc = np.array(hole.coords)
                        d.polygon(list(zip(*self.px(hc[:, 0] + off, hc[:, 1]))), fill=0)
        return img


def world_grid(w):
    return Grid(-180, 180, -90, 90, w, w // 2)


def detail_grid(step):
    lo0, lo1, la0, la1 = DETAIL
    return Grid(lo0, lo1, la0, la1, int(round((lo1 - lo0) / step)), int(round((la1 - la0) / step)))


def region_grid(step):
    lo0, lo1, la0, la1 = REGION
    return Grid(lo0, lo1, la0, la1, int(round((lo1 - lo0) / step)), int(round((la1 - la0) / step)))


def sdf(land, g):
    """Signed distance (degrees of latitude, land < 0) of a boolean grid, clipped to R_SDF."""
    deg = g.dlat
    wrap = g.lon1 - g.lon0 >= 359
    if wrap:   # (the world wraps round: pad a strip each side)
        pad = int(R_SDF / g.dlon) + 2
        land = np.concatenate([land[:, -pad:], land, land[:, :pad]], 1)
    out = ndimage.distance_transform_edt(~land, sampling=(1, g.dlon / g.dlat)) * deg
    inn = ndimage.distance_transform_edt(land, sampling=(1, g.dlon / g.dlat)) * deg
    s = np.where(land, -inn, out)
    if wrap: s = s[:, pad:-pad]
    return np.clip(s, -R_SDF, R_SDF).astype(np.float32)


def enc_sdf(s):
    return np.clip(np.round(128 + s / R_SDF * 127), 0, 255).astype(np.uint8)


def hillshade(h, g, exag=12.0):
    """Shaded relief (about 1 on the flat) of heights in metres, lit from the north-west as maps are."""
    lat = np.radians(g.LAT)
    dx = g.dlon * 111320 * np.maximum(np.cos(lat), 0.3)   # (near the poles the grid's columns crowd: no false relief)
    dy = g.dlat * 110570
    gy, gx = np.gradient(h.astype(np.float32))
    gx, gy = gx / dx * exag, -gy / dy * exag            # (rows run south)
    n = np.stack([-gx, -gy, np.ones_like(gx)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    L = np.array([-0.55, 0.55, 0.63]); L /= np.linalg.norm(L)
    d = n @ L
    flat = L[2]
    return np.clip(0.35 + 0.65 * d / flat, 0.25, 1.35)


def fbm(g, scale, octaves=5, seed=0):
    """Layered value noise on the sphere (by lon/lat; seamless enough at the scales used)."""
    rng = np.random.default_rng(seed)
    out = np.zeros(g.LON.shape, np.float32)
    amp, tot = 1.0, 0.0
    x = np.cos(np.radians(g.LAT)) * np.cos(np.radians(g.LON))
    y = np.cos(np.radians(g.LAT)) * np.sin(np.radians(g.LON))
    z = np.sin(np.radians(g.LAT))
    for o in range(octaves):
        f = scale * 2 ** o
        n = 64
        lat_t = rng.standard_normal((n, n, n)).astype(np.float32)
        lat_t = ndimage.gaussian_filter(lat_t, 1.0, mode="wrap")
        cx, cy, cz = ((x * f) % n), ((y * f) % n), ((z * f) % n)
        out += amp * ndimage.map_coordinates(lat_t, [cx.ravel(), cy.ravel(), cz.ravel()], order=1, mode="grid-wrap").reshape(out.shape)
        tot += amp
        amp *= 0.5
    out /= tot
    return (out - out.mean()) / (out.std() + 1e-6)


def sample(arr, cx, cy, order=1, cval=0.0):
    return ndimage.map_coordinates(arr, [np.ravel(cy), np.ravel(cx)], order=order, mode="constant", cval=cval).reshape(np.shape(cx))


def catmull(pts, closed=True, n=8):
    P, out, m = list(pts), [], len(pts)
    rng = range(m) if closed else range(m - 1)
    for i in rng:
        p0 = P[(i - 1) % m] if closed or i > 0 else P[0]
        p1, p2 = P[i], P[(i + 1) % m]
        p3 = P[(i + 2) % m] if closed or i + 2 < m else P[-1]
        for k in range(n):
            t = k / n
            t2, t3 = t * t, t * t * t
            out.append(tuple(0.5 * ((2 * p1[j]) + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t2
                                    + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t3) for j in range(2)))
    if not closed: out.append(P[-1])
    return out


def wiggle(pts, amp=0.6, seed=1, closed=True):
    """A hand-drawn shore (lon/lat degrees): each point pushed along the normal by a little layered noise."""
    rng = np.random.default_rng(seed)
    ph = rng.uniform(0, 2 * math.pi, 5)
    a = np.array(pts, float)
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(a, axis=0).T))])
    d = (np.roll(a, -1, 0) - np.roll(a, 1, 0)) if closed else np.gradient(a, axis=0)
    nrm = np.stack([d[:, 1], -d[:, 0]], 1)
    nrm /= np.maximum(np.hypot(*nrm.T), 1e-9)[:, None]
    off = sum(amp / (k + 1) ** 0.9 * np.sin(s * (0.35 + 0.55 * k) + ph[k]) for k in range(5))
    return [tuple(p) for p in a + nrm * off[:, None]]


def poly(pts, amp=0.6, seed=1, n=8):
    return Polygon(wiggle(catmull(pts, n=n), amp, seed)).buffer(0)


def line_dist(g, line):
    """Distance (degrees, roughly true: longitude scaled by the cosine) from each pixel to a polyline (lon/lat)."""
    pts = np.array(catmull(line, closed=False, n=6), float)
    best = np.full(g.LON.shape, 1e9, np.float32)
    along = np.zeros(g.LON.shape, np.float32)
    k = np.cos(np.radians(g.LAT))
    tot = 0.0
    seglen = np.hypot(np.diff(pts[:, 0]) * np.cos(np.radians(pts[:-1, 1])), np.diff(pts[:, 1]))
    acc = np.concatenate([[0], np.cumsum(seglen)])
    for i in range(len(pts) - 1):
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        dx = (x1 - x0) * k
        dy = y1 - y0
        px, py = (g.LON - x0) * k, g.LAT - y0
        L2 = dx * dx + dy * dy + 1e-12
        t = np.clip((px * dx + py * dy) / L2, 0, 1)
        d = np.hypot(px - t * dx, py - t * dy)
        m = d < best
        best = np.where(m, d, best)
        along = np.where(m, (acc[i] + t * seglen[i]) / max(acc[-1], 1e-9), along)
    return best, along


def ridges(g, ranges, noise):
    """Mountains from ranges: each (line, height m, half-width deg); a ridged crest that tapers at its ends."""
    h = np.zeros(g.LON.shape, np.float32)
    for line, hm, hw in ranges:
        d, along = line_dist(g, line)
        taper = np.clip(np.minimum(along, 1 - along) * 8, 0, 1) ** 0.6
        prof = np.clip(1 - d / hw, 0, 1) ** 1.6
        crest = 1 - np.abs(noise)                      # ridged: sharp crests, valleys between
        h = np.maximum(h, hm * prof * taper * (0.55 + 0.45 * crest) * (0.85 + 0.3 * np.clip(noise, -1, 1) * 0.5))
    return h


def earth_ridges(g, ranges, noise):
    """Our Earth's ranges: each (line, height m, half-width deg) a massif, not a tube: edges that wander, ridges and
    valleys over its body (two ridged noises, ~1 and ~0.5 degree), ends rounded and narrowed. Drawn as `ridges` draws
    Arda's, the Alborz at the reveal stood as a grey worm by the Caspian and the Zagros as a smooth dark band."""
    h = np.zeros(g.LON.shape, np.float32)
    wob = fbm(g, 22.0, 3, seed=31)
    r1 = 1 - np.abs(fbm(g, 55.0, 4, seed=33))
    r2 = 1 - np.abs(fbm(g, 120.0, 3, seed=34))
    rr = 0.65 * r1 ** 2 + 0.35 * r2 ** 2
    for line, hm, hw in ranges:
        d, along = line_dist(g, line)
        taper = np.clip(np.minimum(along, 1 - along) * 6, 0, 1)
        taper = taper * taper * (3 - 2 * taper)
        prof = np.clip(1 - d * (1 + 0.3 * wob) / (hw * 1.15 * (0.6 + 0.4 * taper)), 0, 1)
        prof = prof * prof * (3 - 2 * prof)
        crest = 1 - np.abs(noise)
        h = np.maximum(h, hm * prof * taper * (0.55 + 0.45 * crest) * (0.45 + 0.75 * rr))
    return h


def palette():
    """The atlas's paint colour of each biome (the median over the all-ages sheet)."""
    m = json.loads((SHEET / "meta.json").read_text(encoding="utf8"))
    bio = np.array(Image.open(SHEET / "m7-biome.png"))
    paint = np.array(Image.open(SHEET / "paint.png").convert("RGB"))
    pal = np.zeros((32, 3), np.float32)
    pal[:] = (190, 196, 114)
    for i, name in enumerate(m["biomes"]):
        sel = bio[::3, ::3] == i
        if sel.sum() > 50 and name in BIOME_IDS:
            pal[bid(name)] = np.median(paint[::3, ::3][sel], 0)
    return pal


# --- Arda: the built maps --------------------------------------------------------------------------------------------

def _raw(build):
    man = json.loads((build / "manifest.json").read_text(encoding="utf8"))
    w, s, e, n = man["bounds"]
    (x0, y0), (x1, y1) = lonlat_to_xy(w, s), lonlat_to_xy(e, n)
    return float(x0), float(y0), float(x1), float(y1)


class Built:
    """Our atlas's maps of Arda, read once."""

    def __init__(self):
        t = time.time()
        self.yt_box = _raw(YT)
        self.yt_elev = np.load(YT / "elevation.npy")
        self.yt_bio = np.load(YT / "biome.npy")
        self.ta_box = _raw(TA)
        self.ta_elev = np.load(TA / "elevation.npy", mmap_mode="r")[::2, ::2].astype(np.float32)
        m = json.loads((SHEET / "meta.json").read_text(encoding="utf8"))
        self.sheet = m
        self.paint = np.array(Image.open(SHEET / "paint.png").convert("RGB")).astype(np.float32)
        self.sheet_h = np.fromfile(SHEET / "height.u16", dtype="<u2").reshape(m["height"], m["width"]).astype(np.float32) / 65535 * m["hmax"]
        self.sheet_sdf = np.array(Image.open(SHEET / "sdf.png"))
        self.sheet_bio = np.array(Image.open(SHEET / "m7-biome.png"))          # (its indexes are biomes.json's)
        print(f"  read the built maps ({time.time() - t:.0f}s)")

    def yt(self, X, Y):
        x0, y0, x1, y1 = self.yt_box
        H, W = self.yt_elev.shape
        cx, cy = (X - x0) / (x1 - x0) * W - 0.5, (y1 - Y) / (y1 - y0) * H - 0.5
        inside = (cx >= 0) & (cx <= W - 1) & (cy >= 0) & (cy <= H - 1)
        edge = np.minimum(np.minimum(cx, W - 1 - cx), np.minimum(cy, H - 1 - cy)) / max(W, H) * 22   # (~0 at the edge)
        # (above the northern ice the built map is open sea: there our Northern Waste goes on to the rim)
        dlat = np.degrees(2 * np.arctan(np.exp(Y / _R_GRID)) - np.pi / 2)
        edge = np.minimum(edge, np.clip((27.0 - dlat) / 2.5, 0, 1))
        elev = sample(self.yt_elev, cx, cy, 1, -1000.0)
        bio = sample(self.yt_bio, cx, cy, 0, 0).astype(np.int32)
        return inside, np.clip(edge, 0, 1), elev, bio

    def ta_land(self, X, Y):
        """The Third Age map's land, and where that map has anything to say (inside its box)."""
        x0, y0, x1, y1 = self.ta_box
        H, W = self.ta_elev.shape
        cx, cy = (X - x0) / (x1 - x0) * W - 0.5, (y1 - Y) / (y1 - y0) * H - 0.5
        inside = (cx >= 0) & (cx <= W - 1) & (cy >= 0) & (cy <= H - 1)
        return sample(self.ta_elev, cx, cy, 1, -1000.0) > 0, inside

    def sheet_at(self, X, Y):
        m = self.sheet
        cxk, cyk = m["origin_km"]
        sx, sz = m["size_km"]
        res = m["res_km"]
        xk, zk = X / 1000 - cxk, cyk - Y / 1000
        col, row = (xk + sx / 2) / res - 0.5, (zk + sz / 2) / res - 0.5
        W, H = m["width"], m["height"]
        inside = (col >= 0) & (col <= W - 1) & (row >= 0) & (row <= H - 1)
        e = np.minimum(np.minimum(col, W - 1 - col), np.minimum(row, H - 1 - row)) * res   # km to the sheet's edge
        wgt = np.clip((e - 20) / 160, 0, 1) * inside
        col = np.clip(col, 0, W - 1); row = np.clip(row, 0, H - 1)
        paint = np.stack([sample(self.paint[..., k], col, row) for k in range(3)], -1)
        h = sample(self.sheet_h, col, row)
        coast = sample(self.sheet_sdf[..., 0].astype(np.float32), col, row)
        bio = sample(self.sheet_bio.astype(np.float32), col, row, 0).astype(np.int32)
        return wgt, paint, h, coast >= 127.5, bio


def region_mask(region_id, g):
    """A region of data/reference/all-ages.json (miles from Hobbiton) as a mask of grid g."""
    reg = next(r for r in json.loads((ROOT / "data/reference/all-ages.json").read_text(encoding="utf8"))["regions"]
               if r["id"] == region_id)
    m = np.asarray(reg["polygon"], float) * 1609.344
    lon, lat = arda_to_ll(m[:, 0] + ED.HX, m[:, 1] + ED.HY)
    return np.array(g.raster([Polygon(list(zip(lon, lat))).buffer(0)])) > 127


# --- Arda: the rest of Tolkien's world, after the Ambarkanta ---------------------------------------------------------
# Drawn on the flat disc (u east, v north, radius 1 at the rim; tools/earth_frames.py), where Tolkien's map of Arda is
# a disc too. Our built maps fill its north-west (Aman, Beleriand, Middle-earth to the Orocarni, the northern ice);
# these shapes carry on from them. Each: control points (smoothed), and the biome it is painted.

def _band(th0, th1, r_in, r_out, n=40):
    ths = np.radians(np.linspace(th0, th1, n))
    outer = [(r_out(t) * math.cos(t), r_out(t) * math.sin(t)) for t in ths]
    inner = [(r_in(t) * math.cos(t), r_in(t) * math.sin(t)) for t in ths[::-1]]
    return outer + inner


def _taper(t, t0, t1, full, end, k=0.35):
    a = min(1.0, (t - t0) / k, (t1 - t) / k)
    return end + (full - end) * max(0.0, a)


DISC_LANDS = {
    # the Hither Lands go on east to the East Sea and south in a long lobe (Tolkien's south of Middle-earth)
    "hither": ([(0.05, 0.50), (0.25, 0.53), (0.40, 0.47), (0.51, 0.37), (0.57, 0.23), (0.55, 0.09), (0.47, 0.00),
                (0.38, -0.05), (0.31, -0.12), (0.27, -0.23), (0.24, -0.36), (0.19, -0.50), (0.13, -0.62), (0.05, -0.69),
                (-0.04, -0.66), (-0.11, -0.56), (-0.17, -0.43), (-0.23, -0.31), (-0.28, -0.21), (-0.27, -0.13),
                (-0.21, -0.08), (-0.10, -0.05), (0.00, 0.00), (0.05, 0.25)], 0.010, 3),
    # the Northern Waste, round the pole to the rim, where Utumno was delved
    "north": ([(-0.32, 0.56), (-0.27, 0.70), (-0.10, 0.82), (0.12, 0.84), (0.33, 0.76), (0.48, 0.62), (0.52, 0.48),
               (0.30, 0.42), (0.05, 0.42), (-0.20, 0.50)], 0.010, 4),
    # the Dark Land beyond the East Sea
    "dark": ([(0.33, -0.30), (0.45, -0.25), (0.56, -0.31), (0.63, -0.44), (0.60, -0.58), (0.50, -0.69), (0.37, -0.70),
              (0.29, -0.60), (0.29, -0.44)], 0.012, 5),
}
# (bands along the rim: the East Land, Aman's long south)
DISC_BANDS = {
    "east": (-38, 52, lambda t: _taper(t, math.radians(-38), math.radians(52), 0.745, 0.83), lambda t: 0.855, 0.006, 6),
    "aman-south": (171, 247, lambda t: 0.715 if t < math.radians(232) else _taper(t, math.radians(171), math.radians(247), 0.715, 0.80, 0.25),
                   lambda t: min(0.765 + 0.08 * max(0.0, (t - math.radians(171)) / 0.3), 0.85) - 0.025 * max(0.0, (t - math.radians(232)) / 0.26), 0.006, 7),
}
# what each is painted: (biome, [(region polygon, biome), ...] painted over it)
DISC_BIOMES = {
    "hither": ("grassland", [
        ([(0.22, 0.45), (0.50, 0.45), (0.56, 0.15), (0.34, 0.18), (0.24, 0.30)], "semi-desert"),     # Rhûn's steppes run on east
        ([(-0.30, -0.05), (0.25, -0.05), (0.26, -0.28), (0.05, -0.33), (-0.30, -0.25)], "desert"),    # the Great Desert of Harad
        ([(-0.30, -0.25), (0.05, -0.33), (0.26, -0.28), (0.22, -0.40), (-0.20, -0.42)], "semi-desert"),
        ([(0.03, -0.42), (0.22, -0.38), (0.18, -0.58), (0.06, -0.62), (0.00, -0.52)], "ancient-forest"),  # the forests of the south
        ([(-0.16, -0.42), (0.03, -0.44), (0.02, -0.66), (-0.12, -0.58)], "woodland"),
        ([(0.38, -0.02), (0.56, 0.10), (0.57, 0.24), (0.45, 0.20), (0.33, 0.05)], "woodland"),          # the green east coast
    ]),
    "north": ("tundra", [([(-0.35, 0.66), (-0.10, 0.70), (0.20, 0.72), (0.45, 0.62), (0.55, 0.75), (0.0, 0.95), (-0.40, 0.80)], "ice"),
                         ([(0.20, 0.50), (0.48, 0.48), (0.46, 0.56), (0.22, 0.58)], "taiga")]),
    "dark": ("ancient-forest", [([(0.44, -0.42), (0.55, -0.42), (0.55, -0.56), (0.45, -0.58)], "heath"),
                                ([(0.31, -0.40), (0.40, -0.32), (0.46, -0.36), (0.36, -0.46)], "conifer-forest")]),
    "east": ("barren", [([(0.25, 0.85), (0.80, 0.30), (0.95, 0.40), (0.40, 0.95)], "taiga"),
                        ([(0.60, -0.70), (0.95, -0.40), (0.95, 0.05), (0.60, -0.05)], "desert")]),     # the Burnt Land
    "aman-south": ("grassland", [([(-0.85, -0.10), (-0.60, -0.10), (-0.60, -0.40), (-0.85, -0.40)], "woodland"),
                                 ([(-0.70, -0.40), (-0.40, -0.80), (-0.30, -0.70), (-0.60, -0.30)], "broadleaf-forest")]),
}
# ranges: (control points on the disc, height m, half-width in degrees)
DISC_RANGES = {
    "walls-of-the-sun": ([(0.80 * math.cos(math.radians(t)), 0.80 * math.sin(math.radians(t))) for t in range(-34, 52, 6)], 5200, 2.2),
    "pelori-south": ([(0.745 * math.cos(math.radians(t)), 0.745 * math.sin(math.radians(t))) for t in range(184, 244, 6)], 5500, 1.8),
    "orocarni-south": ([(0.07, 0.10), (0.12, 0.02), (0.16, -0.06), (0.20, -0.12)], 3800, 1.8),
    "ered-engrin-east": ([(0.22, 0.50), (0.32, 0.55), (0.42, 0.52), (0.48, 0.44)], 4200, 2.0),
    "mountains-of-the-east": ([(0.50, 0.30), (0.52, 0.18), (0.48, 0.06)], 3200, 1.6),
    "mountains-of-the-south": ([(-0.20, -0.36), (-0.10, -0.47), (-0.02, -0.56)], 3000, 1.6),
    "dark-spine": ([(0.40, -0.33), (0.48, -0.45), (0.50, -0.60)], 2600, 1.6),
}
# Inland waters that come and go with the story: the lake of Almaren (only in the days of the Lamps), Helcar and
# Ringil (made when the Lamps fell, where they had stood). Disc centre and radius.
LAMPS_LAKE = ((0.0, -0.165), 0.062, 21)      # the Great Lake, with the isle of Almaren in its middle
ALMAREN_ISLE = ((0.0, -0.165), 0.017, 23)
RINGIL = ((0.04, -0.47), 0.045, 22)
HELCAR_FILL = 0.06                           # (radius round the built Sea of Helcar filled as land before the fall)
# The Sea of Helcar after the fall, wider than the built map's lake: on Tolkien's map it is a great inland sea where
# Illuin stood. Here it can only grow between Mordor (west, at u -0.064) and Cuiviénen on its eastern shore (u 0.043).
HELCAR_SEA = ((-0.003, 0.175), 0.029, 24)


def disc_poly(pts, amp, seed, smooth=True):
    """A shore drawn on the disc: smoothed, then wiggled as a coast is on a map. (wiggle() works in degrees: the disc's
    unit is ~80 of them, so the points go there and back, twice: broad bays and capes, then a ragged edge; without that its waves were longer than the lands and every
    shore came out a smooth curve, the Dark Land a perfect egg.)"""
    pts = catmull(pts, n=40) if smooth else [tuple(a + (b - a) * f) for a, b in zip(np.array(pts)[:-1], np.array(pts)[1:])
                                             for f in (0, 0.25, 0.5, 0.75)] + [tuple(pts[-1])]
    if amp:
        K = 22.0                       # (bays and capes a few hundred km across, a ragged edge on them)
        pts = [(x / K, y / K) for x, y in wiggle([(x * K, y * K) for x, y in pts], amp * K * 2.2, seed)]
        pts = [(x / 90, y / 90) for x, y in wiggle([(x * 90, y * 90) for x, y in pts], amp * 90 * 0.35, seed + 50)]
    u, v = np.array(pts).T
    return u, v


# The lands that may go over the built maps' open sea (the Hither Lands meet the built Middle-earth: there the built
# coasts hold).
OVER_BUILT = {"north", "aman-south", "east", "dark"}


def disc_raster(n):
    """The procedural lands on an n x n image of the disc: biome (255: none, 128+: may go over the built maps)."""
    def px(u, v):
        return list(zip((np.asarray(u) + 1) / 2 * n, (1 - np.asarray(v)) / 2 * n))
    bio = Image.new("L", (n, n), 255)
    d = ImageDraw.Draw(bio)
    shapes = {}
    for k, (pts, amp, seed) in DISC_LANDS.items():
        shapes[k] = disc_poly(pts, amp, seed)
    for k, (t0, t1, rin, rout, amp, seed) in DISC_BANDS.items():
        shapes[k] = disc_poly(_band(t0, t1, rin, rout, 60), amp, seed, smooth=False)
    for k, (u, v) in shapes.items():
        base, over = DISC_BIOMES[k]
        mask = Image.new("L", (n, n), 0)
        ImageDraw.Draw(mask).polygon(px(u, v), fill=255)
        layer = Image.new("L", (n, n), bid(base))
        ld = ImageDraw.Draw(layer)
        for i, (pts, b) in enumerate(over):
            uu, vv = disc_poly(pts, 0.02, 40 + i)
            ld.polygon(px(uu, vv), fill=bid(b))
        layer = layer.filter(ImageFilter.ModeFilter(5))
        if k in OVER_BUILT: layer = layer.point(lambda x: x + 128)
        bio.paste(layer, (0, 0), mask)
    return np.array(bio), shapes


def disc_lookup(g, img, order=0, cval=255):
    u, v = to_disc(g.LON, g.LAT)
    n = img.shape[0]
    return sample(img.astype(np.float32), (u + 1) / 2 * n - 0.5, (1 - v) / 2 * n - 0.5, order, cval)


def disc_dist(g, centre, r, seed=0):
    """A lake on the disc as a mask of grid g: round-ish, its shore wandering."""
    u, v = to_disc(g.LON, g.LAT)
    a = np.arctan2(v - centre[1], u - centre[0])
    rng = np.random.default_rng(seed)
    ph, amp = rng.uniform(0, 6.3, 4), [0.18, 0.10, 0.06, 0.04]
    k = 1 + sum(amp[i] * np.sin((i + 2) * a + ph[i]) for i in range(4))
    k = k * np.where(np.abs(np.cos(a)) > 0, 1.25, 1)                           # (longer east-west)
    return np.hypot((u - centre[0]) / 1.25, v - centre[1]) / (r * k) < 1


# The atlas's paint is never one flat colour: woods in the grass, stony ground in the desert. Patches of a neighbour
# biome, where a noise runs high (or low).
PATCHES = {
    "grassland": [("woodland", 0.75), ("heath", -1.0), ("farmland", 1.6)],
    "semi-desert": [("desert", 0.6), ("grassland", -0.9)],
    "desert": [("semi-desert", 0.95), ("barren", -1.1)],
    "ancient-forest": [("broadleaf-forest", 0.55), ("wetland", -1.9)],
    "broadleaf-forest": [("ancient-forest", 0.8), ("woodland", -0.8)],
    "woodland": [("broadleaf-forest", 0.6), ("grassland", -0.6)],
    "tundra": [("ice", 0.5), ("heath", -1.7)],     # (heath rarer: its brown blots on the snows of the far north read as a hide)
    "taiga": [("conifer-forest", 0.4), ("tundra", -0.9)],
    "barren": [("desert", 0.5), ("semi-desert", -0.7)],
    "heath": [("blasted", 1.1), ("tundra", -0.9)],
}


def patches(g, b, seed=0):
    n1, n2 = fbm(g, 9.0, 4, seed=seed), fbm(g, 18.0, 3, seed=seed + 1)
    out = b.copy()
    for base, alts in PATCHES.items():
        sel = b == bid(base)
        for k, (alt, th) in enumerate(alts):
            n = n1 if k % 2 == 0 else n2
            out = np.where(sel & ((n > th) if th > 0 else (n < th)), bid(alt), out)
    return out


def disc_to_lls(u, v):
    lon, lat = from_disc(np.asarray(u), np.asarray(v))
    return list(zip(np.asarray(lon).tolist(), np.asarray(lat).tolist()))


def fill_lakes(h, land, edge_ok=None):
    """Each landlocked water (not joined to the grid's edge, the open sea) raised to its shores' level, their lowest
    quarter: at sea level, the film's ground sank a pit for it walled by its shores, the Sea of Rhûn's deepest.
    edge_ok: where the counted shore may not be (a water touching it is not a lake)."""
    lab, n = ndimage.label(~land)
    edge = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]])).tolist())
    if edge_ok is not None:
        edge |= set(np.unique(lab[ndimage.binary_dilation(edge_ok, iterations=2)]).tolist())
    out = h.copy()
    for i, sl in enumerate(ndimage.find_objects(lab), 1):
        if i in edge or sl is None:
            continue
        sl = tuple(slice(max(0, q.start - 2), q.stop + 2) for q in sl)
        comp = lab[sl] == i
        ring = ndimage.binary_dilation(comp, iterations=2) & ~comp & land[sl]
        if ring.any():
            out[sl][comp] = float(np.percentile(h[sl][ring], 25))
    return out


FOOT_DEG, FOOT_K = 0.2, 0.8   # the foothills' blur (degrees) and how much of it stands
MASSIF_DEG = 0.5              # the blur (degrees) a range is seen through from afar: its massif's tint and light


def arda(g, B, pal, bio_img):
    """Arda on grid g: colour (shaded, H x W x 3 float), height (m), and the land of each age."""
    t = time.time()
    X, Y = ll_to_arda(g.LON, g.LAT)
    ins, wB, elev, bio = B.yt(X, Y)
    lake = bio == bid("lake")
    b_land = ins & (elev > 0) & ~lake
    b_col = pal[np.clip(bio, 0, 31)]
    # (softened across its biomes' edges, as the rest of the world's are: where the atlas's paint does not cover it,
    # each biome was one flat colour, and the far north's ice and tundra read as a cow's hide)
    sigB = 0.25 / g.dlat
    wlB = ndimage.gaussian_filter(b_land.astype(np.float32), sigB)
    softB = np.stack([ndimage.gaussian_filter(b_col[..., k] * b_land, sigB) for k in range(3)], -1) / np.maximum(wlB, 1e-3)[..., None]
    b_col = np.where(b_land[..., None] & (wlB[..., None] > 0.05), softB, b_col)
    del softB, wlB
    b_h = np.maximum(elev, 0)
    wS, paint, hS, landS, bioS = B.sheet_at(X, Y)
    b_col = b_col * (1 - wS[..., None]) + paint * wS[..., None]
    b_h = b_h * (1 - wS) + hS * wS
    b_land = np.where(wS > 0.5, landS, b_land)
    # the rest of Tolkien's world
    nz = fbm(g, 3.0, 5, seed=11)
    pb = disc_lookup(g, bio_img).astype(np.int32)
    p_land = pb != 255
    over = p_land & (pb >= 128)
    pb = patches(g, np.where(p_land, pb % 128, 0), seed=13)
    p_col = pal[pb]
    # (softened across its biomes' edges, as our Earth's: flat, they read as camouflage from afar)
    sig = 0.3 / g.dlat
    wl = ndimage.gaussian_filter(p_land.astype(np.float32), sig)
    soft = np.stack([ndimage.gaussian_filter(p_col[..., k] * p_land, sig) for k in range(3)], -1) / np.maximum(wl, 1e-3)[..., None]
    p_col = np.where(p_land[..., None], soft, p_col) * (1 + 0.05 * nz[..., None])
    del soft, wl
    p_h = np.where(p_land, 120 + 90 * np.clip(nz + 0.8, 0, 3) + 160 * np.clip(fbm(g, 40.0, 3, seed=14) + 0.5, 0, 3), 0)
    rng = [([tuple(q) for q in disc_to_lls(*np.array(pts).T)], hm, hw) for pts, hm, hw in DISC_RANGES.values()]
    p_h = np.where(p_land, np.maximum(p_h, ridges(g, rng, fbm(g, 14.0, 4, seed=12))), 0)
    # put together: the built maps inside their domain, blended into ours along its edge
    wB = np.where(ins, wB, 0)
    land = np.where(wB > 0.995, b_land | over, (b_land & ins) | p_land)
    both = b_land & p_land
    wc = np.where(both, np.where(over, 0.0, wB), np.where(b_land, 1.0, 0.0))
    col = b_col * wc[..., None] + p_col * (1 - wc[..., None])
    biome = np.where(wc >= 0.5, np.where(wS > 0.5, bioS, bio), pb)
    h = np.where(land, b_h * wc + p_h * (1 - wc), 0)
    # (foothills: each range given a broad skirt of high ground, the heights blurred over ~20 km and kept where above
    # the land. At the film's few km a pixel the atlas's ranges were a crest a few pixels wide straight off the plain,
    # and read as walls of stone; a mountain rises from its foothills, as the atlas's own relief does)
    # (peaks and passes along every range: the built maps' crests ran level for hundreds of km, and from afar, drawn
    # many times their height, the ranges stood as dry-stone walls round the lands. Above ~900 m a range's height is
    # raised or lowered by a noise of ~50 km: summits to a quarter higher, saddles down to a third)
    pk = fbm(g, 150.0, 3, seed=31)
    over = np.clip((h - 900) / 500, 0, 1)
    h = np.where(land, h + over * np.maximum(h - 900, 0) * (np.clip(0.9 + 0.35 * pk, 0.35, 1.25) - 1), h)
    del pk, over
    hb = ndimage.gaussian_filter(h.astype(np.float32), (FOOT_DEG / g.dlat, FOOT_DEG / g.dlon))
    h = np.where(land, np.maximum(h, FOOT_K * hb), 0)
    del hb
    h = fill_lakes(h, land)
    # snow on the heights, rock below it (the built maps paint their own)
    hi = np.clip((h - 3600) / 1600, 0, 1) * (1 - wc)
    col = col * (1 - hi[..., None]) + np.array([236, 236, 230]) * hi[..., None]
    # the ages
    num = region_mask("numenor", g)
    bel = region_mask("beleriand", g)
    ta, ta_in = B.ta_land(X, Y)
    u, v = to_disc(g.LON, g.LAT)
    ringil = disc_dist(g, *RINGIL)
    almaren = disc_dist(g, *LAMPS_LAKE)
    hel_c = to_disc(*display_ll_to_ll(14.74, 3.89))
    helcar_fill = np.hypot(u - hel_c[0], v - hel_c[1]) < HELCAR_FILL
    helcar_sea = disc_dist(g, *HELCAR_SEA)
    land_fa = land & ~num & ~ringil & ~helcar_sea
    # (only where the Third Age map has data: past its box, which Beleriand's region overruns in the far north, it
    # read as sea, and Arda's northern land ended in a ruler-straight coast once the world was round)
    # (and north of the Firth of Drengist, where Beleriand's region meets the old Northern Waste, the two coasts are
    # blended over a few degrees in from its edge: switched, they met in another straight line)
    # (all of Middle-earth takes the Third Age map's shore, not Beleriand's region alone: measured in from that region's
    # edge, which runs down Lindon, the blend kept a hook of old land west of the Blue Mountains and a strip north of
    # Lindon. Now the blend runs in from the Third Age map's own edge, and from the open sea where it ends)
    # (and past that map's northern edge its shore is carried on north, its last row repeated, a few hundred km: the
    # blend then ends out in the northern ice, not in a strip of old land along the edge)
    x0, _, x1, y1 = B.ta_box
    # (its far edge ragged: a smooth one showed as a ruler-drawn coast in the ice. Not farther: on Tolkien's map of the
    # world after Morgoth's fall, the northern lands still join Middle-earth to the west)
    rag = fbm(g, 5.0, 3, seed=24)
    rag = 0.55 + 0.45 * np.clip(rag / max(float(rag.std()), 1e-6) / 2, -1, 1)
    north = (X > x0) & (X < x1) & (Y >= y1) & (Y < y1 + TA_NORTH_KM * 1000 * rag)
    del rag
    ta_n, _ = B.ta_land(X, np.minimum(Y, y1 - 2000.0))
    ta_ok = ta_in | north
    ta_me = np.where(ta_in, ta, ta_n) & ta_ok & ~lake
    del ta_n
    near = ndimage.distance_transform_edt(~ta_me, sampling=(1, g.dlon / g.dlat)) * g.dlat < 8.0
    rep = (bel | near) & ta_ok & ~num
    del near
    w_in = ndimage.distance_transform_edt(rep, sampling=(1, g.dlon / g.dlat)) * g.dlat
    # (the distance in is wobbled by noise: blending two solid coasts alone only moves the straight line inward)
    wob = fbm(g, 1.2, 3, seed=21) + 0.35 * fbm(g, 6.0, 3, seed=22)
    w_in = np.where(rep, w_in + 1.5 + 4.5 * wob / max(float(wob.std()), 1e-6), 0)
    del wob
    w_ta = np.clip(w_in / 7.0, 0, 1)
    # (and the old land kept whole toward the carried-on shore's far edge: cut off there, the ice showed its smooth line)
    w_ta = w_ta * np.clip(ndimage.distance_transform_edt(ta_ok, sampling=(1, g.dlon / g.dlat)) * g.dlat / 2.5, 0, 1)
    land_sa = np.where(w_ta >= 1, ta_me, np.where(w_ta <= 0, land, (w_ta * sdf(ta_me, g) + (1 - w_ta) * sdf(land, g)) < 0)) & ~ringil
    del w_in, w_ta
    # (past the map's edge, slivers of sea thinner than ~0.7 degrees closed: where the carried-on shore met the old
    # ice it cut thin, smooth cracks)
    r = max(1, int(round(0.35 / g.dlat)))
    yy, xx = np.mgrid[-r:r + 1, -r:r + 1]
    disk = (xx * g.dlon) ** 2 + (yy * g.dlat) ** 2 <= (r * g.dlat) ** 2
    out = north & ~ta_in
    if out.any():
        thin = ~land_sa & ~ndimage.binary_opening(~land_sa, structure=disk)
        land_sa = land_sa | (thin & out & land)
        del thin
    del out
    land_lamps = ((land_fa | helcar_sea | (helcar_fill & lake) | ringil) & ~almaren) | disc_dist(g, *ALMAREN_ISLE)
    # (and the built map's lakes, the Sea of Rhûn, Núrnen: its lake biome, which the later shores keep as water, while
    # their beds are at 0 on every map)
    h0 = h
    h = fill_lakes(h, ~lake)
    # (shaded at their level too: at 0, the paint carried a lit and shadowed pit wall round the Sea of Rhûn, which read
    # as a cliff on the flat film ground)
    shade = hillshade(np.where(land | (h != h0), h, 0), g)
    del h0
    col = np.clip(col * shade[..., None], 0, 255)
    # (a range seen from afar as a massif, not a wall: the atlas paints a range as a strip of grey rock a few km wide
    # straight off the green plain, and from the globe the Misty Mountains and the Iron Hills stood as dry-stone walls.
    # The heights blurred over ~50 km tint the land toward a dry upland olive as it rises to a range, and light it from
    # the north-west, a shadowed flank and a lit one, as a relief map draws its massifs. Not over the snows and ice)
    hm = ndimage.gaussian_filter(np.where(land, h, 0).astype(np.float32), (MASSIF_DEG / g.dlat, MASSIF_DEG / g.dlon))
    pale = np.clip((235 - col.mean(-1)) / 40, 0, 1)
    up = np.clip((hm - 250) / 700, 0, 1) * 0.55 * pale * land
    col = col * (1 - up[..., None]) + np.array([150, 138, 104]) * up[..., None]
    col = np.where(land[..., None], np.clip(col * (0.3 + 0.7 * hillshade(hm, g, exag=30.0))[..., None], 0, 255), col)
    del hm, pale, up
    print(f"  Arda on {g.w}x{g.h} ({time.time() - t:.0f}s)")
    return col, h, land_fa, land_sa, land_lamps, np.where(land, biome, 0)


# --- the woods: where the film's little trees stand --------------------------------------------------------------------
# One tree at most in each cell of a coarse grid (~10 km), by the biome there, nudged off the grid; the page stands a
# board-game tree on each (the atlas's way of drawing a wood), drawn far larger than life.
TREE_KIND = {          # biome: (chance of a tree in a cell, kind: 0 broadleaf, 1 conifer, 2 old dark wood)
    "ancient-forest": (0.95, 2), "broadleaf-forest": (0.9, 0), "conifer-forest": (0.9, 1), "woodland": (0.55, 0),
    "taiga": (0.35, 1), "wetland": (0.08, 0), "mediterranean": (0.1, 0), "farmland": (0.04, 0), "grassland": (0.025, 0),
    "heath": (0.03, 1),
}


def woods(g, biome, land, step, keep=None, seed=0):
    """Trees on grid g, every `step` pixels: (lon, lat, kind, seed) rows. keep: where they may stand."""
    rng = np.random.default_rng(seed)
    b = biome[::step, ::step]
    ok = land[::step, ::step] if keep is None else land[::step, ::step] & keep[::step, ::step]
    lon, lat = g.LON[::step, ::step], g.LAT[::step, ::step]
    chance, kind = np.zeros(b.shape, np.float32), np.zeros(b.shape, np.float32)
    for name, (c, k) in TREE_KIND.items():
        sel = b == bid(name)
        chance[sel], kind[sel] = c, k
    pick = ok & (rng.random(b.shape) < chance)
    dlon = abs(float(g.LON[0, step] - g.LON[0, 0])) if g.w > step else 0.1
    dlat = abs(float(g.LAT[step, 0] - g.LAT[0, 0])) if g.h > step else 0.1
    n = int(pick.sum())
    out = np.stack([lon[pick] + (rng.random(n) - 0.5) * dlon * 0.9, lat[pick] + (rng.random(n) - 0.5) * dlat * 0.9,
                    kind[pick], rng.random(n)], 1).astype(np.float32)
    return out


def spring_woods(step=0.3, seed=11):
    """The Spring of Arda (Silmarillion 1: under the Lamps "a multitude of growing things", forests among them): woods
    in patches over the one land about Almaren, read from the built world maps (its Lamps-era land, its paint for the
    snows of the north). Rows as woods(), each seed raised by 2: the page shows these only while the Lamps stand."""
    rel = np.array(Image.open(PUBLIC / "arda-world-relief.png"))
    col = np.array(Image.open(PUBLIC / "arda-world-color.webp").convert("RGB")).astype(np.float32)
    H, W = rel.shape[:2]
    rng = np.random.default_rng(seed)
    lon0, lat0 = at_disc(0.0, -0.165)[:2]         # (Almaren, as the names have it)
    out = []
    lons = np.arange(-180, 180, step) + step / 2
    lats = np.arange(-90, 90, step) + step / 2
    LON, LAT = np.meshgrid(lons, lats)
    # (great-circle distance from Almaren: the land the dive shows, and a little round it)
    c = np.sin(np.radians(LAT)) * np.sin(np.radians(lat0)) + np.cos(np.radians(LAT)) * np.cos(np.radians(lat0)) * np.cos(np.radians(LON - lon0))
    near = np.degrees(np.arccos(np.clip(c, -1, 1))) < 40
    px = np.clip(((LON + 180) / 360 * W).astype(int), 0, W - 1)
    py = np.clip(((90 - LAT) / 180 * H).astype(int), 0, H - 1)
    land = rel[py, px, 3] < 118                       # (well inside the Lamps' one land, not on its shore)
    hm = rel[py, px, 0] / 255 * H_MAX
    lum = col[py, px].mean(-1)
    ok = near & land & (hm < 2200) & (lum < 200)
    # (woods in patches: a smoothed noise, thick in its highs, open country between)
    patch = ndimage.gaussian_filter(rng.random(LON.shape), 4 / step * 0.3, mode="wrap")
    patch = (patch - patch[ok].mean()) / (patch[ok].std() + 1e-9)
    chance = np.clip(0.15 + 0.45 * patch, 0, 0.9)
    pick = ok & (rng.random(LON.shape) < chance)
    n = int(pick.sum())
    kind = np.where(LAT[pick] > 36, 1.0, np.where(patch[pick] > 1.3, 2.0, 0.0))
    out = np.stack([LON[pick] + (rng.random(n) - 0.5) * step * 0.9, LAT[pick] + (rng.random(n) - 0.5) * step * 0.9,
                    kind, rng.random(n) + 2], 1).astype(np.float32)
    out.tofile(PUBLIC / "arda-spring.bin")
    print(f"  arda-spring.bin: {n} trees")


def peaks(g, h, land, step, keep=None, seed=0, kind=3, low=1500.0, rise=None):
    """The mountains' faceted peaks (the atlas draws its ranges as pieces, its heightmap only a band under them): one
    in a cell where the land is high, the highest point of the cell, its height in the 4th column (0..1 of H_MAX).
    rise: (metres, degrees) - only where the cell's top stands that far over the land around it, smoothed over that
    many degrees: the high plateaus (Tibet, the Altiplano) are not ranges, and a peak in every cell of them made a
    field of grey gravel."""
    rng = np.random.default_rng(seed)
    H, W = h.shape
    hh, ww = H // step * step, W // step * step
    blk = np.where(land, h, 0)[:hh, :ww].reshape(hh // step, step, ww // step, step)
    top = blk.max(axis=(1, 3))
    arg = blk.transpose(0, 2, 1, 3).reshape(hh // step, ww // step, -1).argmax(-1)
    ry, rx = np.divmod(arg, step)
    ok = (top > low) & (rng.random(top.shape) < np.clip((top - low) / 1500, 0.25, 0.85))
    if rise is not None:
        sig = rise[1] / abs(float(g.LAT[1, 0] - g.LAT[0, 0]))
        hl = np.where(land, h, 0).astype(np.float32)
        base = ndimage.gaussian_filter(hl, sig, mode="nearest")[:hh, :ww].reshape(hh // step, step, ww // step, step).mean(axis=(1, 3))
        ok &= top - base > rise[0]
    if keep is not None:
        ok &= keep[:hh:step, :ww:step]
    iy, ix = np.nonzero(ok)
    yy, xx = iy * step + ry[iy, ix], ix * step + rx[iy, ix]
    return np.stack([g.LON[yy, xx], g.LAT[yy, xx], np.full(len(iy), kind, np.float32),
                     top[iy, ix] / H_MAX], 1).astype(np.float32)


def preview_disc(g, col, land, path, n=1100, sea=(52, 92, 120)):
    ys, xs = np.mgrid[0:n, 0:n]
    u = (xs + 0.5) / n * 2 - 1; v = 1 - (ys + 0.5) / n * 2
    inside = np.hypot(u, v) <= 1
    lon, lat = from_disc(u, v)
    px, py = g.px(lon, lat)
    px = np.clip(px.astype(int), 0, g.w - 1); py = np.clip(py.astype(int), 0, g.h - 1)
    out = np.zeros((n, n, 3), np.uint8); out[:] = sea
    L = land[py, px]
    out[L] = col[py, px][L].astype(np.uint8)
    out[~inside] = (10, 10, 16)
    Image.fromarray(out).save(path)


# --- our Earth ---------------------------------------------------------------------------------------------------------
# The land is Natural Earth's; the relief and the biomes are drawn by hand from the great ranges, plateaus, deserts and
# forests everyone knows (as a picture for children, not a survey).

E_RANGES = [   # (line, height m, half-width degrees)
    ([(5.5, 44.0), (7.0, 45.8), (9.5, 46.4), (12.0, 46.8), (14.5, 47.2), (16.0, 47.6)], 3400, 1.2),           # Alps
    ([(-1.8, 43.1), (0.5, 42.7), (3.0, 42.5)], 2600, 0.7),                                                      # Pyrenees
    ([(-6.5, 43.0), (-4.0, 43.1), (-2.0, 43.0)], 1800, 0.6), ([(-5.5, 37.0), (-3.0, 37.1)], 2500, 0.5),
    ([(-5.0, 40.4), (-1.5, 40.8)], 1600, 0.6),
    ([(9.5, 44.3), (12.5, 43.2), (14.5, 42.0), (16.0, 40.0), (16.0, 38.5)], 2000, 0.6),                        # Apennines
    ([(13.5, 46.0), (16.5, 44.5), (19.0, 42.5), (20.5, 41.0), (21.5, 39.5), (22.0, 38.0)], 2200, 0.9),          # Dinarides
    ([(22.0, 48.8), (24.5, 47.9), (26.0, 46.5), (25.5, 45.5), (23.0, 45.4), (22.2, 45.0)], 2000, 0.8),          # Carpathians
    ([(22.5, 42.8), (26.5, 42.7)], 2000, 0.5),
    ([(5.5, 59.0), (8.0, 61.5), (11.5, 63.0), (14.5, 66.0), (18.0, 68.5), (21.0, 69.6)], 1800, 1.4),            # Scandes
    ([(-5.5, 57.0), (-4.0, 57.6)], 1100, 0.6), ([(-21.0, 64.5), (-16.5, 64.6)], 1800, 1.2),                     # Highlands, Iceland
    ([(37.5, 44.0), (41.5, 43.2), (44.5, 42.5), (47.5, 41.5), (49.5, 40.5)], 4500, 0.9),                        # Caucasus
    ([(59.0, 68.5), (60.0, 64.0), (59.0, 58.0), (58.5, 54.0), (58.0, 51.5)], 1500, 1.0),                        # Urals
    ([(-9.5, 30.5), (-6.0, 32.0), (-2.0, 33.5), (3.0, 35.5), (8.0, 36.0), (10.0, 36.5)], 3200, 1.1),            # Atlas
    ([(35.5, 31.0), (36.0, 33.0), (36.5, 35.5)], 2500, 0.6),
    ([(30.5, 37.0), (34.0, 37.2), (38.0, 38.0), (42.0, 38.5), (44.0, 38.0)], 3000, 1.0),                        # Taurus
    ([(44.5, 37.5), (47.0, 34.5), (50.5, 31.5), (54.0, 29.5), (57.0, 27.5)], 3500, 1.4),                        # Zagros
    ([(49.0, 36.8), (52.5, 36.0), (56.0, 37.2), (60.0, 36.5)], 4000, 0.7),                                      # Alborz
    ([(35.5, 29.0), (38.5, 24.0), (40.5, 20.0), (43.0, 15.0), (44.0, 13.0)], 2200, 1.0),                        # Hejaz
    ([(56.5, 24.5), (58.5, 23.0)], 2500, 0.5),
    ([(37.0, 14.5), (38.5, 11.0), (39.5, 8.0), (37.5, 6.0)], 3800, 2.0),                                        # Ethiopia
    ([(29.5, -1.0), (30.0, -4.0), (31.0, -8.5), (34.0, -10.5)], 2500, 1.0),
    ([(36.0, 1.0), (37.0, -3.0), (36.5, -6.0)], 3600, 1.0),                                                     # Kenya, Kilimanjaro
    ([(27.0, -31.5), (29.0, -30.0), (30.5, -27.0), (31.0, -24.0)], 2700, 1.0),                                  # Drakensberg
    ([(12.0, 4.5), (9.5, 6.5)], 2500, 0.6), ([(17.0, 21.0), (18.5, 20.0)], 2500, 0.8), ([(5.5, 23.5), (6.5, 22.5)], 2400, 0.8),
    ([(48.5, -13.0), (47.0, -20.0), (46.5, -24.0)], 1800, 0.9),                                                 # Madagascar
    ([(73.0, 35.0), (77.0, 33.5), (80.0, 31.0), (84.0, 28.8), (88.0, 27.8), (92.0, 27.8), (95.5, 28.5)], 7200, 1.6),   # Himalaya
    ([(67.0, 35.0), (70.5, 35.8), (74.0, 36.5)], 5500, 1.0), ([(74.5, 36.0), (77.5, 35.5)], 7000, 0.8),
    ([(77.0, 36.5), (82.0, 36.0), (88.0, 36.2), (94.0, 35.5), (99.0, 34.5)], 5600, 1.2),                        # Kunlun
    ([(69.5, 41.0), (75.0, 41.5), (80.0, 42.0), (85.0, 43.0), (89.0, 43.2)], 4800, 1.1),                        # Tian Shan
    ([(71.0, 39.0), (74.5, 38.5)], 6000, 0.9),
    ([(83.0, 50.0), (88.0, 49.5), (92.0, 48.5), (97.0, 46.5)], 3500, 1.2), ([(91.0, 51.5), (98.0, 51.0), (104.0, 51.5)], 2500, 1.0),
    ([(98.0, 28.0), (99.0, 24.0), (98.5, 20.0), (99.0, 16.0), (98.5, 12.0)], 3500, 1.2),
    ([(104.5, 34.0), (108.5, 33.8), (111.0, 33.5)], 2800, 0.8), ([(105.0, 40.0), (111.0, 40.5), (117.0, 41.5), (121.0, 42.0)], 1800, 1.0),
    ([(118.5, 49.5), (121.0, 45.5)], 1500, 1.0), ([(127.5, 61.5), (134.0, 64.5), (137.0, 67.0)], 2200, 1.4),
    ([(141.0, 62.0), (146.0, 65.0), (152.0, 67.0)], 2500, 1.3), ([(156.0, 51.5), (158.5, 54.5), (160.5, 57.5)], 3000, 1.0),
    ([(130.0, 32.5), (132.5, 34.3), (136.0, 35.5), (138.5, 36.2), (140.0, 38.5), (141.0, 41.0), (142.5, 43.5)], 2800, 0.8),
    ([(126.5, 38.5), (128.5, 36.5)], 1500, 0.6), ([(102.5, 22.0), (105.0, 19.0), (107.5, 16.0), (108.5, 13.0)], 2000, 0.8),
    ([(73.5, 20.0), (74.0, 16.0), (75.0, 12.5), (76.8, 9.0)], 1500, 0.7),
    ([(95.5, 5.0), (100.5, 2.0), (102.5, -1.5), (105.0, -5.0)], 3000, 0.7), ([(106.5, -7.0), (110.0, -7.5), (114.0, -8.0)], 3000, 0.5),
    ([(116.0, 6.0), (115.5, 3.0), (114.0, 1.0)], 2500, 0.8), ([(137.0, -4.0), (141.0, -5.0), (145.0, -6.0)], 4500, 1.0),
    ([(121.0, 17.5), (121.3, 15.0)], 2500, 0.6), ([(120.9, 23.0), (121.3, 24.6)], 3500, 0.5),
    ([(145.5, -16.0), (146.5, -20.0), (148.5, -24.0), (151.0, -29.0), (150.0, -33.0), (148.5, -36.5), (146.0, -37.5)], 1500, 1.2),
    ([(167.5, -45.5), (169.0, -44.0), (171.0, -43.0), (172.5, -42.0)], 3000, 0.6), ([(117.0, -23.0), (119.0, -22.5)], 1000, 1.0),
    ([(-152.0, 62.5), (-145.0, 62.5), (-140.0, 61.0)], 4800, 1.3), ([(-160.0, 68.0), (-150.0, 68.5), (-142.0, 69.0)], 2200, 1.0),
    ([(-137.0, 60.0), (-130.0, 56.0), (-125.0, 51.0)], 3000, 1.3),
    ([(-128.0, 58.0), (-122.0, 54.0), (-117.0, 51.0), (-114.0, 47.0), (-111.0, 43.5), (-107.0, 40.0), (-106.0, 37.0), (-105.5, 34.0)], 3800, 2.2),
    ([(-121.5, 48.5), (-121.8, 45.5), (-122.0, 42.0)], 3200, 0.8), ([(-120.5, 39.5), (-118.5, 36.5), (-117.5, 35.0)], 3500, 0.8),
    ([(-109.0, 31.0), (-106.0, 27.0), (-104.5, 23.5), (-103.0, 20.5)], 2800, 1.3), ([(-101.0, 26.0), (-99.5, 22.5), (-97.5, 19.5)], 2600, 1.0),
    ([(-104.5, 19.5), (-100.0, 19.3), (-97.0, 19.0)], 4000, 0.7),
    ([(-92.5, 15.5), (-90.0, 14.8), (-87.0, 14.0), (-85.5, 12.5), (-84.0, 9.8)], 2800, 0.7),
    ([(-85.0, 34.0), (-82.0, 36.5), (-79.0, 38.5), (-77.0, 40.8), (-74.0, 42.5), (-72.0, 44.0), (-69.0, 46.0)], 1300, 1.2),  # Appalachians
    ([(-73.0, 11.0), (-75.5, 7.0), (-77.0, 3.0), (-78.5, -1.0), (-79.0, -4.0), (-77.0, -9.0), (-74.0, -13.5), (-70.0, -16.5),
      (-68.5, -20.0), (-68.5, -25.0), (-70.0, -30.0), (-70.5, -35.0), (-71.5, -40.0), (-72.5, -45.0), (-73.5, -49.5),
      (-72.5, -52.5), (-69.0, -55.0)], 5600, 1.8),                                                                # Andes
    ([(-66.0, -16.0), (-65.5, -20.0), (-65.5, -24.0)], 4000, 1.2), ([(-71.5, 10.0), (-69.0, 9.0), (-66.0, 10.2)], 3000, 0.7),
    ([(-47.0, -15.5), (-44.0, -19.0), (-43.0, -22.5), (-46.0, -23.0)], 1400, 1.2), ([(-64.0, 5.0), (-61.0, 5.2)], 2000, 0.8),
    ([(-50.0, 70.0), (-42.0, 76.0), (-35.0, 70.0)], 1200, 3.0),
]
E_PLATEAUS = [   # (outline, height m, softening degrees)
    ([(78, 35), (85, 34.5), (92, 34), (98, 33), (100, 30), (97, 28.5), (90, 28.5), (84, 29.5), (79, 31.5)], 4600, 1.2),
    ([(-70, -15), (-66, -16.5), (-66, -22), (-68.5, -23), (-70, -19)], 3800, 0.8),
    ([(50, 35), (57, 36), (62, 33), (61, 28), (55, 29), (50, 32)], 1100, 1.5),
    ([(30, 39.5), (35, 40), (40, 39.5), (44, 39.5), (42, 38), (35, 37.5), (30, 38)], 1200, 1.0),
    ([(88, 48), (100, 50), (115, 48), (117, 44), (105, 41), (92, 43)], 1400, 2.0),
    ([(36, 14), (40, 13), (42, 9), (40, 6), (36, 6), (35, 10)], 2200, 1.0),
    ([(29, 2), (36, 3), (39, -4), (36, -10), (31, -10), (29, -4)], 1300, 1.5),
    ([(14, -17), (25, -17), (33, -22), (31, -30), (22, -33), (17, -29), (14, -22)], 1200, 1.5),
    ([(73, 22), (80, 22), (80, 16), (77, 11), (74, 14)], 600, 1.2),
    ([(-107, 29), (-102, 30), (-99, 24), (-99, 20), (-104, 20), (-106, 24)], 1800, 1.0),
    ([(-120, 43), (-112, 44), (-106, 40), (-106, 35), (-112, 34), (-117, 36), (-120, 40)], 1700, 1.5),
    ([(-106, 50), (-100, 50), (-98, 35), (-104, 32)], 1000, 2.5),
    ([(38, 28), (45, 26), (47, 20), (44, 16), (40, 18), (37, 24)], 900, 1.5),
    ([(-55, -8), (-42, -8), (-40, -18), (-48, -24), (-55, -20)], 700, 2.0),
    ([(90, 68), (110, 70), (115, 62), (100, 58), (92, 62)], 700, 2.0),
]
E_BIOMES = [   # (outline, biome), painted in order over the belts of latitude
    ([(30, 48), (50, 52), (80, 53), (85, 48), (70, 44), (50, 45), (35, 46)], "grassland"),            # the steppe
    ([(88, 48), (100, 50), (118, 49), (117, 44), (105, 42), (92, 44)], "semi-desert"),
    ([(-112, 54), (-97, 52), (-96, 30), (-104, 30), (-110, 40)], "grassland"),                         # the Great Plains
    ([(-64, -30), (-57, -31), (-57, -39), (-64, -39)], "grassland"),
    ([(-98, 37), (-84, 37), (-82, 42), (-92, 45), (-98, 43)], "farmland"),
    ([(74, 31), (88, 26), (88, 22), (80, 24), (75, 27)], "farmland"), ([(113, 40), (119, 38), (120, 33), (114, 33)], "farmland"),
    ([(-97, 32), (-75, 36), (-70, 44), (-80, 47), (-92, 47), (-97, 40)], "broadleaf-forest"),
    ([(104, 22), (122, 30), (122, 40), (115, 41), (105, 32)], "broadleaf-forest"),
    ([(-5, 44), (10, 44), (28, 46), (40, 52), (30, 57), (15, 55), (-2, 52)], "broadleaf-forest"),
    ([(-10, 30), (-5, 37), (10, 37.5), (20, 41), (30, 41), (36, 37), (35, 31), (20, 31), (10, 33), (0, 34)], "mediterranean"),
    ([(-10, 36), (-8, 44), (3, 44), (16, 46), (24, 44), (28, 41), (20, 38), (10, 38)], "mediterranean"),
    ([(-124, 42), (-120, 40), (-117, 33), (-119, 34), (-122, 37)], "mediterranean"), ([(-72, -30), (-70, -30), (-71, -37), (-73, -37)], "mediterranean"),
    ([(-17, 19), (38, 19), (42, 12), (-17, 13)], "semi-desert"),                                      # the Sahel
    ([(-17, 13), (40, 13), (44, 3), (41, -8), (37, -18), (31, -26), (24, -26), (14, -17), (12, -5), (9, 4), (-5, 7), (-17, 10)], "woodland"),
    ([(8, 4), (18, 5), (28, 4), (30, -1), (27, -5), (18, -5), (12, -4), (9, 0)], "ancient-forest"),
    ([(-13, 9), (-7, 8), (0, 7), (8, 6), (8, 4), (-2, 4.5), (-8, 4.5), (-13, 7)], "ancient-forest"),
    ([(-16, 26), (-12, 29), (-5, 31), (10, 32), (20, 31), (30, 31.5), (33, 28), (33, 22), (25, 18), (15, 16), (5, 17), (-5, 17), (-16, 19)], "desert"),
    ([(36, 31), (46, 31), (52, 25), (56, 22), (52, 17), (45, 17), (40, 20), (37, 26)], "desert"),
    ([(54, 34), (60, 34), (62, 30), (58, 28), (54, 30)], "desert"), ([(69, 29), (74, 29), (74, 25), (70, 24)], "desert"),
    ([(54, 41), (64, 42), (66, 38), (58, 37), (54, 38)], "desert"), ([(76, 40), (88, 41), (90, 38), (80, 37)], "desert"),
    ([(92, 45), (110, 45), (112, 42), (103, 40), (94, 41)], "desert"),
    ([(12, -18), (22, -19), (25, -24), (20, -28), (15, -29), (13, -23)], "semi-desert"),
    ([(114, -20), (124, -19), (136, -21), (141, -26), (139, -30), (130, -31), (122, -30), (115, -27)], "desert"),
    ([(113, -18), (142, -16), (151, -26), (149, -34), (139, -36), (116, -33), (113, -25)], "semi-desert"),
    ([(122, -12), (137, -12), (143, -11), (145, -18), (130, -16), (122, -16)], "woodland"),
    ([(-120, 41), (-112, 41), (-109, 33), (-111, 28), (-115, 29), (-117, 33), (-119, 36)], "desert"),
    ([(-107, 31), (-102, 31), (-101, 26), (-104, 25), (-106, 28)], "semi-desert"),
    ([(-71, -18), (-69, -18), (-69, -27), (-71, -27)], "desert"), ([(-71, -38), (-64, -39), (-66, -50), (-71, -50)], "semi-desert"),
    ([(-79, 1), (-70, 4), (-60, 4), (-52, 2), (-48, -2), (-50, -8), (-60, -12), (-70, -12), (-76, -8), (-79, -3)], "ancient-forest"),
    ([(-55, -8), (-42, -6), (-40, -18), (-48, -24), (-58, -20), (-60, -12)], "woodland"),
    ([(-92, 18), (-88, 18), (-83, 10), (-77, 8), (-80, 8), (-87, 13), (-91, 15)], "ancient-forest"),
    ([(95, 22), (108, 22), (110, 12), (106, 9), (100, 5), (98, 10), (94, 16)], "broadleaf-forest"),
    ([(95, 6), (106, -6), (116, -9), (142, -9), (150, -6), (140, -1), (130, 0), (120, 6), (110, 6), (100, 6)], "ancient-forest"),
    ([(70, 22), (88, 22), (86, 15), (80, 8), (74, 12)], "woodland"),
]
GREENLAND = Polygon([(-74, 76), (-60, 82), (-30, 84), (-12, 81), (-17, 70), (-35, 60), (-48, 59.5), (-56, 66), (-66, 75)])


def earth_polys():
    data = json.loads(NE.read_text(encoding="utf8"))
    out = []
    for f in data["features"]:
        g = shape(f["geometry"])
        for p in (g.geoms if hasattr(g, "geoms") else [g]):
            if p.area > 0.004: out.append(p)
    return out


def earth(g, pal):
    """Our Earth on grid g: colour (shaded), height (m), land."""
    t = time.time()
    land = np.array(g.raster(earth_polys())) > 127
    # (Antarctica's ring runs round the pole in Natural Earth: fill the bottom rows under it)
    land |= g.LAT < -84
    nz = fbm(g, 3.0, 5, seed=21)
    hills = 150 + 110 * np.clip(nz + 0.7, 0, 3) + 220 * np.clip(fbm(g, 40.0, 3, seed=22) + 0.4, 0, 3)
    h = earth_ridges(g, E_RANGES, fbm(g, 14.0, 4, seed=23))
    for pts, hm, soft in E_PLATEAUS:
        m = np.array(g.raster([Polygon(pts).buffer(0)])).astype(np.float32) / 255
        m = ndimage.gaussian_filter(m, soft / g.dlat)
        h = np.maximum(h, hm * np.clip(m * 1.3, 0, 1) * (0.9 + 0.1 * nz))
    # the ice sheets: domes rising inland
    inland = ndimage.distance_transform_edt(land, sampling=(1, g.dlon / g.dlat)) * g.dlat * 111
    grl = np.array(g.raster([GREENLAND])) > 127
    ice_sheet = land & (grl | (g.LAT < -60))
    h = np.where(ice_sheet, np.maximum(h, np.minimum(inland * 7, 3000)), h)
    h = np.where(land, np.maximum(h, hills * np.clip(inland / 80, 0.25, 1)), 0)
    # biomes: belts of latitude, then the great regions
    al = np.abs(g.LAT) + 2.5 * nz
    b = np.full(g.LON.shape, bid("grassland"), np.int32)
    b = np.where(al > 42, bid("broadleaf-forest"), b)
    b = np.where((al > 50) & (g.LAT > 0), bid("taiga"), b)
    b = np.where(al > 64, bid("tundra"), b)
    b = np.where((g.LAT > 70) | (g.LAT < -55), bid("tundra"), b)
    img = Image.new("L", (g.w, g.h), 255)
    for pts, name in E_BIOMES:
        g.raster([poly(pts, 1.4, sum(map(ord, name)) % 97 + len(pts), n=8)], value=bid(name), img=img)
    bb = np.array(img).astype(np.int32)
    b = np.where(bb != 255, bb, b)
    b = patches(g, b, seed=24)
    b = np.where(ice_sheet & (inland > 40), bid("ice"), b)
    # (a painter's wash over each biome, broad and finer: one flat colour a region read from afar as a chart's)
    wash = 0.05 * nz + 0.06 * fbm(g, 11.0, 3, seed=25)
    col = pal[b] * (1 + wash[..., None])
    # (the biomes' edges softened over the land only: painted, not cut out. At 0.22 degrees the reveal's Europe was
    # a patchwork of flat greens cut along straight edges, France against Germany)
    sig = 0.6 / g.dlat
    wl = ndimage.gaussian_filter(land.astype(np.float32), sig)
    soft = np.stack([ndimage.gaussian_filter(col[..., k] * land, sig) for k in range(3)], -1) / np.maximum(wl, 1e-3)[..., None]
    col = np.where(land[..., None], soft, col)
    # heights: bare rock and snow
    snow_line = 4300 - 60 * np.maximum(np.abs(g.LAT) - 30, 0)
    rock = np.clip((h - snow_line + 1500) / 900, 0, 1) * (b != bid("ice"))
    snow = np.clip((h - snow_line) / 500, 0, 1)
    col = col * (1 - rock[..., None]) + pal[bid("alpine")] * rock[..., None]
    col = col * (1 - snow[..., None]) + np.array([240, 240, 236]) * snow[..., None]
    shade = hillshade(h, g)
    col = np.clip(col * shade[..., None], 0, 255)
    print(f"  Earth on {g.w}x{g.h} ({time.time() - t:.0f}s)")
    return col, h, land


# --- the pairs that carry one map onto the other --------------------------------------------------------------------
# Each: a point of Arda as the film opens (lon, lat where our atlas lays it, or a point of the disc), and the point of
# the Earth it becomes. The warp (rigid moving least squares) carries everything else between them.

def _src_places():
    pts = {}
    for f in ["aman", "beleriand", "elder-days", "v0-sketch", "numenor"]:
        for ft in json.loads((ROOT / f"data/sources/places/{f}.geojson").read_text(encoding="utf8"))["features"]:
            if ft["geometry"]["type"] == "Point":
                pts.setdefault(ft["properties"]["id"].replace("place/", ""), ft["geometry"]["coordinates"][:2])
    # (and the middle of each range's line, by its length: "relief:<id>")
    for f in ["aman", "beleriand", "elder-days", "v0-sketch"]:
        for ft in json.loads((ROOT / f"data/sources/relief/{f}.geojson").read_text(encoding="utf8"))["features"]:
            if ft["geometry"]["type"] != "LineString":
                continue
            c = np.array(ft["geometry"]["coordinates"])[:, :2]
            d = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))]
            mid = [float(np.interp(d[-1] / 2, d, c[:, k])) for k in (0, 1)]
            pts.setdefault("relief:" + ft["properties"]["id"].replace("relief/", ""), mid)
    # (and a land's cover, "cover:<id>": the middle of its seaward half, east of its middle. Avathar's point lies half a
    # degree off the Pelóri's crest line, its cover is a strip hugging their eastern feet, and at either the name sat on
    # the range or its Valinor side; Avathar runs between the mountains and the sea, Silmarillion 8)
    for ft in json.loads((ROOT / "data/sources/cover/aman.geojson").read_text(encoding="utf8"))["features"]:
        if ft["geometry"]["type"] == "Polygon":
            c = np.array(ft["geometry"]["coordinates"][0])[:, :2]
            e = c[c[:, 0] >= np.median(c[:, 0])]
            pts.setdefault("cover:" + ft["properties"]["id"].replace("cover/", ""), [float(c[:, 0].max() - 0.25), float(e[:, 1].mean())])
    return pts


SRC_PLACES = _src_places()


def at_place(pid):
    lon, lat = display_ll_to_ll(*SRC_PLACES[pid])
    return [float(lon), float(lat)]


def at_disc(u, v):
    lon, lat = from_disc(u, v)
    return [float(lon), float(lat)]


def _polar(th, r):
    return r * math.cos(math.radians(th)), r * math.sin(math.radians(th))


PAIRS = [
    # Aman: the Americas. Its inner coast, by the Great Sea, becomes their Atlantic coast; Valinor runs on west to
    # their far side; its long south becomes South America.
    ("araman", "araman", (-68.0, 57.0)), ("oiomure", "oiomure", (-62.0, 66.0)),
    ("alqualonde", "alqualonde", (-70.5, 42.5)), ("tirion", "tirion", (-74.5, 40.0)), ("taniquetil", "taniquetil", (-79.0, 38.0)),
    ("valmar", "valmar", (-90.0, 38.0)), ("formenos", "formenos", (-92.0, 47.0)), ("mandos", "halls-of-mandos", (-106.0, 36.0)),
    ("hyarmentir", "hyarmentir", (-84.0, 32.0)), ("avathar", "avathar", (-81.0, 26.5)),
    ("aman-w1", ("disc", -0.655, 0.49), (-128.0, 54.0)), ("aman-w2", ("disc", -0.78, 0.30), (-123.0, 40.0)),
    ("aman-w3", ("disc", -0.755, 0.145), (-112.0, 26.0)), ("aman-tip", ("disc", -0.73, 0.036), (-88.0, 14.0)),
    ("aman-s1", ("disc", *_polar(195, 0.78)), (-77.0, 3.0)), ("aman-s2", ("disc", *_polar(208, 0.79)), (-65.0, -8.0)),
    ("aman-s3", ("disc", *_polar(222, 0.79)), (-60.0, -24.0)), ("aman-s4", ("disc", *_polar(236, 0.79)), (-67.0, -42.0)),
    ("aman-s5", ("disc", *_polar(245, 0.80)), (-70.0, -53.0)), ("aman-si1", ("disc", *_polar(203, 0.715)), (-38.0, -7.0)),
    ("aman-si2", ("disc", *_polar(226, 0.715)), (-47.0, -26.0)), ("aman-so1", ("disc", *_polar(212, 0.85)), (-80.0, -12.0)),
    # the Grinding Ice: Greenland; Angband's mountains: Iceland's fire
    ("helcaraxe", "helcaraxe", (-41.0, 71.0)), ("angband", "angband", (-19.0, 64.8)),
    # the Great Sea: the Atlantic, wider and wider
    ("belegaer-n", ("disc", -0.35, 0.35), (-36.0, 46.0)), ("belegaer", ("disc", -0.45, 0.05), (-38.0, 22.0)),
    ("belegaer-s", ("disc", -0.45, -0.30), (-25.0, -15.0)), ("belegaer-ss", ("disc", -0.50, -0.55), (-18.0, -40.0)),
    ("numenor", "meneltarma", (-28.5, 38.6)),
    # the Inland Sea and the Red Mountains: the Black Sea and the Caucasus
    ("helcar", "sea-of-helcar", (34.0, 43.3)), ("cuivienen", "cuivienen", (37.0, 45.6)), ("orocarni", "orocarni", (44.0, 43.0)),
    # the lakes of the Lamps: Almaren's lake, Lake Chad (once an inland sea); Ringil, Lake Victoria
    ("almaren", ("disc", 0.0, -0.165), (14.5, 13.0)), ("ringil", ("disc", 0.04, -0.47), (33.0, -1.0)),
    # the south of the Hither Lands: Africa
    ("bulge", ("disc", -0.28, -0.21), (-17.0, 14.5)), ("guinea", ("disc", -0.17, -0.43), (8.0, 4.0)),
    ("angola", ("disc", -0.11, -0.56), (12.5, -12.0)), ("cape", ("disc", 0.05, -0.69), (19.5, -34.5)),
    ("natal", ("disc", 0.13, -0.62), (32.0, -28.0)), ("mozambique", ("disc", 0.19, -0.50), (40.5, -15.0)),
    ("horn", ("disc", 0.27, -0.23), (51.0, 11.0)), ("sudan", ("disc", 0.10, -0.25), (30.0, 8.0)),
    # the east of the Hither Lands: Arabia, India and the coasts of Asia
    ("arabia", ("disc", 0.31, -0.12), (57.0, 21.0)), ("indus", ("disc", 0.38, -0.05), (66.0, 25.0)),
    ("india", ("disc", 0.47, 0.00), (76.0, 12.0)), ("bengal", ("disc", 0.55, 0.09), (90.0, 21.0)),
    ("indochina", ("disc", 0.57, 0.23), (106.0, 13.0)), ("china", ("disc", 0.51, 0.37), (120.0, 30.0)),
    ("manchuria", ("disc", 0.40, 0.47), (133.0, 45.0)), ("okhotsk", ("disc", 0.25, 0.53), (140.0, 58.0)),
    ("tibet", ("disc", 0.33, 0.20), (86.0, 33.0)), ("steppe", ("disc", 0.20, 0.35), (65.0, 48.0)),
    # the north: Siberia's shore; the pole stays
    ("taymyr", ("disc", 0.20, 0.72), (100.0, 76.0)), ("kolyma", ("disc", 0.42, 0.62), (155.0, 70.0)),
    ("pole", ("disc", 0.0, 0.7614), None),
    # the East Land and the Walls of the Sun: the islands and arcs of the east of Asia
    ("east-n", ("disc", *_polar(42, 0.80)), (158.0, 55.0)), ("east-1", ("disc", *_polar(24, 0.80)), (141.0, 40.0)),
    ("east-2", ("disc", *_polar(6, 0.80)), (124.0, 15.0)), ("east-3", ("disc", *_polar(-14, 0.80)), (122.0, -2.0)),
    ("east-s", ("disc", *_polar(-34, 0.80)), (140.0, -6.0)),
    # the Dark Land: Australia; the East Sea: the Indian Ocean
    ("dark-nw", ("disc", 0.33, -0.30), (114.0, -22.0)), ("dark-n", ("disc", 0.45, -0.25), (131.0, -12.5)),
    ("dark-ne", ("disc", 0.56, -0.31), (142.5, -11.0)), ("dark-e", ("disc", 0.63, -0.44), (153.0, -27.0)),
    ("dark-se", ("disc", 0.60, -0.58), (150.0, -37.0)), ("dark-s", ("disc", 0.50, -0.69), (140.0, -38.0)),
    ("dark-sw", ("disc", 0.37, -0.70), (124.0, -34.0)), ("dark-w", ("disc", 0.29, -0.60), (115.0, -33.0)),
    ("dark-mid", ("disc", 0.46, -0.47), (134.0, -25.0)),
    ("east-sea", ("disc", 0.33, -0.15), (75.0, -5.0)), ("east-sea-s", ("disc", 0.20, -0.66), (65.0, -38.0)),
]
# Middle-earth's own places pin it: the West stays where it lies (Hobbiton on Oxford, Minas Tirith on Rome), Mordor
# goes to Turkey, and the places between follow tools/earth_data.py's bend (the names of the map of today).
TA_PAIRS = ["hobbiton", "grey-havens", "rivendell", "moria", "isengard", "edoras", "minas-tirith", "dol-amroth",
            "fornost", "bree", "erebor", "umbar", "barad-dur", "mount-doom", "morannon", "nurnen", "pelargir",
            "sea-of-rhun", "lothlorien", "menegroth"]


NUMENOR_RIM = ["andunie", "forostar", "orrostar", "hyarrostar", "hyarnustar"]


def pairs():
    out = []
    for pid, src, dst in PAIRS:
        a = at_place(src) if isinstance(src, str) else at_disc(src[1], src[2])
        out.append({"id": pid, "a": a, "e": list(dst) if dst else list(a)})
    # (Númenor held whole by pins round its five promontories, carried with its middle: one pin alone left the island
    # to its neighbours, Aman's drifting north and the Great Sea's west, and its north was drawn out 2.4 times)
    n = next(p for p in out if p["id"] == "numenor")
    ca, ce = math.cos(math.radians(n["a"][1])), math.cos(math.radians(n["e"][1]))
    for place in NUMENOR_RIM:
        a = at_place(place)
        out.append({"id": f"numenor-{place}", "a": a,
                    "e": [n["e"][0] + (a[0] - n["a"][0]) * ca / ce, n["e"][1] + (a[1] - n["a"][1])]})
    for pid in TA_PAIRS:
        try:
            x, y = ED.place_xy(pid)
        except SystemExit:
            x, y = ED.place_xy(pid, "beleriand")
        a = arda_to_ll(x + ED.HX, y + ED.HY)
        e = ED.to_earth(np.array([x + ED.HX]), np.array([y + ED.HY]))
        out.append({"id": pid, "a": [float(a[0]), float(a[1])], "e": [float(e[0][0]), float(e[1][0])]})
    # the far side of the world stays put: a ring round the antipode, and the poles' ice
    for k in range(12):
        th = k * 30
        lon, lat = from_disc(*_polar(th, 0.985))
        out.append({"id": f"rim-{k}", "a": [float(lon), float(lat)], "e": [float(lon), float(lat)]})
    for lon in (-150, -90, -30, 30, 90, 150):
        out.append({"id": f"south-{lon}", "a": [lon, -78.0], "e": [lon, -78.0]})
    for p in out:
        p["a"] = [round(p["a"][0], 3), round(p["a"][1], 3)]
        p["e"] = [round(p["e"][0], 3), round(p["e"][1], 3)]
    return out


# --- names of Arda --------------------------------------------------------------------------------------------------
# Where each of Arda's names stands as the film opens. kind: "big" a land's name, "sea", "place" a dot and a name,
# "lamp". The page shows each in its own part of the story (era).

def _fr(name):
    return ED.FR_NAMES.get(name, name)


ARDA_NAMES = [
    # (id, where, en, fr or None (the French list), kind, era)
    ("aman", ("disc", -0.70, 0.36), "Aman", None, "big", "arda"),
    ("valinor", "valinor", "Valinor", None, "big", "trees"),
    ("taniquetil", "taniquetil", "Taniquetil", None, "place", "trees"),
    ("tirion", "tirion", "Tirion", None, "place", "trees"),
    ("two-trees", "two-trees", "The Two Trees", "Les Deux Arbres", "place", "trees"),
    ("alqualonde", "alqualonde", "Alqualondë", None, "place", "trees"),
    ("tol-eressea", "tol-eressea", "Tol Eressëa", None, "place", "trees"),
    ("avathar", "cover:avathar", "Avathar", None, "place", "trees"),
    ("helcaraxe", "helcaraxe", "Helcaraxë", None, "big", "ice"),
    ("belegaer", ("disc", -0.47, 0.10), "Belegaer, the Great Sea", "Belegaer, la Grande Mer", "sea", "arda"),
    # (on the ring's near side, south, as the film opens: on its west rim the name hung half off the world)
    ("ekkaia", ("disc", *_polar(-105, 0.885)), "Ekkaia, the Outer Sea", "Ekkaia, la Mer Extérieure", "sea", "flat"),
    ("hither", ("disc", 0.13, -0.10), "Middle-earth", "Terre du Milieu", "big", "arda"),
    ("helcar", "sea-of-helcar", "Helcar", None, "sea", "helcar"),
    ("cuivienen", "cuivienen", "Cuiviénen", None, "place", "trees"),
    ("utumno", "utumno", "Utumno", None, "place", "arda"),
    ("orocarni", "relief:orocarni", "Orocarni, the Red Mountains", "Orocarni, les Montagnes Rouges", "range", "arda"),
    ("pelori", "relief:pelori", "the Pelóri", "les Pelóri", "range", "arda"),
    ("ered-engrin", "relief:ered-engrin", "Ered Engrin, the Iron Mountains", "Ered Engrin, les Montagnes de Fer", "range", "arda"),
    # (named on its northern half: on "unbroken", the stretch that crossed the Gulf of Lune, the name hid the gulf once
    # Beleriand was drowned)
    ("ered-luin", "relief:ered-luin-north", "Ered Luin, the Blue Mountains", "Ered Luin, les Montagnes Bleues", "range", "arda"),
    ("misty-mountains", "relief:misty-mountains", "the Misty Mountains", "les Monts Brumeux", "range", "arda"),
    ("east-sea", ("disc", 0.33, -0.17), "the East Sea", "la Mer de l'Est", "sea", "arda"),
    ("dark-land", ("disc", 0.46, -0.50), "the Dark Land", "la Terre Sombre", "big", "arda"),
    ("east-land", ("disc", *_polar(10, 0.80)), "the East Land", "la Terre de l'Est", "big", "arda"),
    ("walls-of-the-sun", ("disc", *_polar(-20, 0.83)), "Walls of the Sun", "Murs du Soleil", "place", "arda"),
    ("almaren", ("disc", 0.0, -0.165), "Almaren", None, "place", "lamps"),
    ("illuin", "sea-of-helcar", "Illuin", None, "lamp", "lamps"),
    ("ormal", ("disc", 0.04, -0.47), "Ormal", None, "lamp", "lamps"),
    ("ringil", ("disc", 0.04, -0.47), "Ringil", None, "sea", "helcar"),
    ("beleriand", "doriath", "Beleriand", None, "big", "fa"),
    ("angband", "angband", "Angband", None, "place", "fa"),
    ("menegroth", "menegroth", "Menegroth", None, "place", "fa"),
    ("gondolin", "gondolin", "Gondolin", None, "place", "fa"),
    ("nargothrond", "nargothrond", "Nargothrond", None, "place", "fa"),
    ("numenor", "meneltarma", "Númenor", None, "big", "sa"),
    ("armenelos", "armenelos", "Armenelos", None, "place", "sa"),
    ("andunie", "andunie", "Andúnië", None, "place", "sa"),
    ("ost-in-edhil", "ost-in-edhil", "Ost-in-Edhil", None, "place", "arda"),
]


def arda_names():
    out = []
    for nid, where, en, fr, kind, era in ARDA_NAMES:
        a = at_place(where) if isinstance(where, str) else at_disc(where[1], where[2])
        out.append({"id": nid, "a": [round(a[0], 3), round(a[1], 3)], "en": en, "fr": fr or _fr(en), "kind": kind, "era": era})
    return out


def lake_centres():
    return {k: at_disc(*c[0]) + [c[1]] for k, c in (("almaren", LAMPS_LAKE), ("ringil", RINGIL))}


# --- writing ----------------------------------------------------------------------------------------------------------

def save_rgb(a, path, q=88):
    Image.fromarray(np.clip(np.round(a), 0, 255).astype(np.uint8)).save(path, quality=q, method=6)


def save_rgba(chs, path):
    chs = list(chs) + [np.zeros_like(chs[0])] * (3 - len(chs))
    Image.fromarray(np.stack([c.astype(np.uint8) for c in chs], -1)).save(path, optimize=True)


def fill_under_sea(col, land):
    """The land's colour carried out under the sea (the page decides where the shore is; a blend never shows sea-blue
    land)."""
    if land.all() or not land.any(): return col
    _, (iy, ix) = ndimage.distance_transform_edt(~land, return_indices=True)
    return col[iy, ix]


def paint_lakes(col, land):
    """Each landlocked water (not joined to the grid's edge) painted the even colour of its shores: carried out from
    the nearest shore, as under the sea, its bed was a fan of streaks, which the page showed round the Sea of Rhûn
    where its shore and the paint's differ by a pixel or two."""
    lab, n = ndimage.label(~land)
    edge = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]])).tolist())
    lakes = np.zeros_like(land)
    col = col.copy()
    for i, sl in enumerate(ndimage.find_objects(lab), 1):
        if i in edge or sl is None:
            continue
        sl = tuple(slice(max(0, q.start - 3), q.stop + 3) for q in sl)
        comp = lab[sl] == i
        ring = ndimage.binary_dilation(comp, iterations=3) & ~comp & land[sl]
        if ring.any():
            col[sl][comp] = np.median(col[sl][ring], axis=0)
            lakes[sl] |= comp
    return col, lakes


def enc_h(h):
    return np.clip(np.round(h / H_MAX * 255), 0, 255)


def write(name, g, col, h, lands, sizes):
    """col, h, and the land masks; written at the grid's size and halved (for phones)."""
    # (the land of any age keeps its own colour and height: Númenor is land only in the Second Age)
    every = np.logical_or.reduce(lands)
    col, lakes = paint_lakes(col, every)
    base = fill_under_sea(col, every | lakes)
    # (Arda's lakes keep their height, their water's level: fill_lakes; its sea's is 0 already)
    chans = [enc_h(h if name.startswith("arda") else np.where(every, h, 0))] + [enc_sdf(sdf(L, g)) for L in lands]
    for tag, f in sizes:
        if f == 1:
            c, ch = base, chans
        else:
            W2, H2 = g.w // f, g.h // f
            c = np.array(Image.fromarray(np.clip(base, 0, 255).astype(np.uint8)).resize((W2, H2), Image.LANCZOS)).astype(np.float32)
            ch = [np.array(Image.fromarray(x.astype(np.uint8)).resize((W2, H2), Image.BILINEAR)) for x in chans]
        save_rgb(c, PUBLIC / f"{name}-color{tag}.webp")
        save_rgba(ch, PUBLIC / f"{name}-relief{tag}.png")
        print(f"  {name}{tag}: {(PUBLIC / f'{name}-color{tag}.webp').stat().st_size / 1024:.0f} KB colour, "
              f"{(PUBLIC / f'{name}-relief{tag}.png').stat().st_size / 1024:.0f} KB relief")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--json", action="store_true", help="only the pairs and names (earth-world.json)")
    ap.add_argument("--detail", action="store_true", help="only Arda's sharper detail maps (arda-detail-*)")
    ap.add_argument("--spring", action="store_true", help="only the Spring of Arda's woods (arda-spring.bin), from the built maps")
    ap.add_argument("--earth", action="store_true", help="only our Earth's maps (earth-world-*, earth-region-*)")
    args = ap.parse_args()
    if args.json:
        return write_json()
    PUBLIC.mkdir(parents=True, exist_ok=True)
    PREVIEW.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    pal = palette()
    B = Built()
    bio_img, _ = disc_raster(4096)
    if args.spring:
        return spring_woods()
    if args.detail:
        return write_detail(B, pal, bio_img, t0)
    if args.earth:
        for g, tag in ((world_grid(4096), "world"), (region_grid(0.03), "region")):
            col, h, land = earth(g, pal)
            write(f"earth-{tag}", g, col, h, [land], [("", 1), ("-half", 2)])
        return
    wg = world_grid(1024 if args.preview else 4096)
    rg = region_grid(0.12 if args.preview else 0.03)
    sizes = [("", 1)] if args.preview else [("", 1), ("-half", 2)]
    trees = []
    for g, tag in ((wg, "world"), (rg, "region")):
        col, h, fa, sa, lamps, biome = arda(g, B, pal, bio_img)
        write(f"arda-{tag}", g, col, h, [fa, sa, lamps], sizes)
        # (the woods: in the region from its sharper grid, elsewhere from the world's)
        lo0, lo1, la0, la1 = REGION
        inR = (g.LON > lo0) & (g.LON < lo1) & (g.LAT > la0) & (g.LAT < la1)
        step = max(1, round(0.09 / abs(float(g.LON[0, 1] - g.LON[0, 0]))))
        if tag == "region":    # (trees are drawn only close up, and the film comes close only inside the region)
            trees.append(woods(g, biome, fa | sa, step, inR, seed=len(trees) + 3))
        pstep = max(1, round(0.14 / abs(float(g.LON[0, 1] - g.LON[0, 0]))))
        trees.append(peaks(g, h, fa | sa, pstep, ~inR if tag == "world" else inR, seed=len(trees) + 3))
        del biome
        if tag == "world":
            preview_disc(g, col, fa, PREVIEW / "arda-disc.png")
            preview_disc(g, col, lamps, PREVIEW / "arda-lamps.png")
        del col, h
        col, h, land = earth(g, pal)
        write(f"earth-{tag}", g, col, h, [land], sizes)
        # (our Earth's peaks: sparser on the world map, and none on the ice domes of the poles)
        pstep = max(1, round((0.45 if tag == "world" else 0.2) / abs(float(g.LON[0, 1] - g.LON[0, 0]))))
        trees.append(peaks(g, h, land, pstep, (~inR if tag == "world" else inR) & (np.abs(g.LAT) < 62), seed=len(trees) + 3,
                           kind=4, low=2200.0 if tag == "world" else 1800.0, rise=(900.0, 1.2)))
        if tag == "world":
            preview_disc(g, col, land, PREVIEW / "earth-disc.png")
    tr = np.concatenate(trees)
    tr.tofile(PUBLIC / "arda-trees.bin")
    # (and the Spring of Arda's woods, read from the maps just written)
    if not args.preview:
        spring_woods()
    print(f"  {len(tr)} trees and peaks: {(PUBLIC / 'arda-trees.bin').stat().st_size / 1024:.0f} KB")
    if not args.preview:
        write_detail(B, pal, bio_img, t0)
    write_json()
    print(f"({time.time() - t0:.0f}s in all)")


def write_detail(B, pal, bio_img, t0):
    """Arda's detail maps: Beleriand and Middle-earth at about the atlas's resolution (no halved copy: phones skip them)."""
    dg = detail_grid(DETAIL_STEP)
    col, h, fa, sa, lamps, biome = arda(dg, B, pal, bio_img)
    del biome
    write("arda-detail", dg, col, h, [fa, sa, lamps], [("", 1)])
    print(f"  detail: {dg.w} x {dg.h} ({time.time() - t0:.0f}s)")


# The places of the film's lesser pieces (the atlas's miniatures: client/src/earth/main.js PIECES, `at`), by the place
# layer they are in: where they are on Arda's map as the film opens and, for Middle-earth's, on ours.
PIECE_PLACES = {
    "v0-sketch": ["grey-havens", "bree", "helms-deep", "osgiliath-ruins", "pelargir", "lake-town", "elvenking-halls",
                  "dol-guldur", "west-gate", "minas-morgul", "morannon", "argonath", "weathertop", "fornost",
                  "beorns-hall", "iron-hills", "dunharrow", "tharbad", "white-towers", "ost-in-edhil", "fangorn",
                  "carn-dum", "dale", "cirith-ungol", "rhosgobel", "cair-andros", "carrock", "durthang", "isenmouthe",
                  "erech", "annuminas"],
    "beleriand": ["himring", "barad-eithel", "eglarest", "brithombar", "nogrod", "belegost", "tol-sirion", "vinyamar",
                  "eithel-ivrin", "hirilorn", "house-of-hador", "barad-nimras", "haladin", "ladros", "losgar",
                  "amon-ethir", "bar-en-danwedh", "haudh-en-arwen", "sarn-athrad"],
    "numenor": ["romenna", "eldalonde", "emerie", "tower-of-meneldur", "nindamos", "hyarastorni"],
    "aman": ["formenos", "halls-of-mandos", "mahanaxar", "lorellin", "mansions-of-aule", "halls-of-nienna",
             "house-of-ingwe", "white-tree-of-eressea", "doom-of-mandos"],
}


def piece_places():
    out = {}
    for layer, ids in PIECE_PLACES.items():
        feats = {f["properties"]["id"].replace("place/", ""): f
                 for f in json.loads((ROOT / f"data/sources/places/{layer}.geojson").read_text(encoding="utf8"))["features"]}
        for pid in ids:
            c = feats[pid]["geometry"]["coordinates"][:2]
            x, y = ED.lonlat_to_xy(c[0], c[1])
            lon, lat = arda_to_ll(np.asarray(x), np.asarray(y))
            e = ED.display_to_earth([c])[0] if layer == "v0-sketch" else None
            out[pid] = {"a": [round(float(lon), 3), round(float(lat), 3)],
                        "e": None if e is None else [round(float(e[0]), 3), round(float(e[1]), 3)]}
    return out


# The Ring's road in the Third Age, from Bag End to Mount Doom: the stops of the atlas's own journeys (data/journeys,
# "The Ring Goes South" and "The Road to Mount Doom"), at their places of its Third Age map.
RING_ROAD = ["hobbiton", "bree", "weathertop", "rivendell", "west-gate", "caras-galadhon", "argonath", "rauros",
             "dead-marshes", "morannon", "henneth-annun", "minas-morgul", "mount-doom"]


def ring_road():
    feats = {f["properties"]["id"].split("/", 1)[1]: f
             for f in json.loads((ROOT / "data/sources/places/v0-sketch.geojson").read_text(encoding="utf8"))["features"]
             if f["properties"]["id"].startswith("place/")}
    out = []
    for pid in RING_ROAD:
        c = feats[pid]["geometry"]["coordinates"]
        while isinstance(c[0], list):       # (a mountain's outline: its first point is near enough at this scale)
            c = c[0]
        x, y = ED.lonlat_to_xy(c[0], c[1])
        lon, lat = arda_to_ll(np.asarray(x), np.asarray(y))
        out.append([round(float(lon), 3), round(float(lat), 3)])
    return out


def ta_arda():
    """Middle-earth's places of the page (earth-data.json) where our atlas lays them as the film opens."""
    out = {}
    for p in json.loads((SRC / "earth-data.json").read_text(encoding="utf8"))["arda"]["ta"]["places"]:
        try:
            x, y = ED.place_xy(p["id"])
        except SystemExit:
            continue
        lon, lat = arda_to_ll(x + ED.HX, y + ED.HY)
        out[p["id"]] = [round(float(lon), 3), round(float(lat), 3)]
    return out


# The Third Age's great rivers, from our atlas's own hydro layer: where they run on Arda's map and, bent with the
# land, on ours (the film draws them over Middle-earth while its names show).
# (of Ossiriand's six streams only the first and last: at this scale all six drew a ladder of straight rungs)
FA_RIVERS = ["sirion", "gelion", "narog", "aros", "celon", "esgalduin", "teiglin", "mindeb", "brithon", "nenning",
             "ascar", "adurant", "little-gelion", "malduin"]
RIVERS = ["anduin", "baranduin", "isen", "entwash", "mitheithel-gwathlo", "celduin", "carnen", "lhun", "bruinen",
          "glanduin", "gladden", "celebrant", "limlight", "forest-river", "snowbourn", "erui", "sirith", "gilrain",
          "ringlo", "morthond", "poros"]
# (and the smaller ones the atlas draws, now that the rivers wind as the atlas's do: the Ethir's mouths, the Shire's)
RIVERS_MORE = ["ethir-anduin-east", "ethir-anduin-inner", "ethir-anduin-middle", "ethir-anduin-west", "the-water",
               "shirebourn", "celos", "serni", "ciril", "mering", "entwash-mouths-middle", "entwash-mouths-south"]


def rivers():
    """The rivers as our atlas's all-ages sheet draws them (its meta: winding courses, every km or two), kept every
    ~5 km; on Arda's map and, bent with the land, on ours. (They were the hydro layer's few control points before:
    straight runs from bend to bend.)"""
    from pipeline.arda.grid import xy_to_lonlat
    m = json.loads((SHEET / "meta.json").read_text(encoding="utf8"))
    cxk, cyk = m["origin_km"]
    out = []
    for r in m["rivers"]:
        rid = r["id"].replace("hydro/", "")
        era = "fa" if rid in FA_RIVERS else "ta" if rid in RIVERS + RIVERS_MORE else None
        if era is None or len(r["points"]) < 2: continue
        pts = np.asarray(r["points"], float)
        step = np.r_[0, np.cumsum(np.hypot(*np.diff(pts, axis=0).T))]
        keep = np.unique(np.r_[np.searchsorted(step, np.arange(0, step[-1], 5.0)), len(pts) - 1])
        pts = pts[keep]
        X, Y = (pts[:, 0] + cxk) * 1000, (cyk - pts[:, 1]) * 1000
        lon, lat = arda_to_ll(X, Y)
        dlon, dlat = xy_to_lonlat(X, Y)
        e = ED.display_to_earth(np.stack([dlon, dlat], -1))
        out.append({"id": rid, "era": era, "big": rid in ("anduin", "sirion"),
                    "a": [[round(float(a), 3), round(float(b), 3)] for a, b in zip(lon, lat)],
                    "e": [[round(float(a), 3), round(float(b), 3)] for a, b in e]})
    return out


def gone_ranges():
    """The ranges broken at the end of the First Age (the Iron Mountains of Morgoth): their lines, where our atlas lays
    them, so the page can take their peaks away with Beleriand."""
    out = []
    for f, ids in (("beleriand", ["relief/ered-engrin"]), ("elder-days", ["relief/ered-engrin-east"])):
        for ft in json.loads((ROOT / f"data/sources/relief/{f}.geojson").read_text(encoding="utf8"))["features"]:
            if ft["properties"]["id"] in ids and ft["geometry"]["type"] == "LineString":
                c = np.array(ft["geometry"]["coordinates"])[:, :2]
                lon, lat = display_ll_to_ll(c[:, 0], c[:, 1])
                out.append([[round(float(a), 3), round(float(b), 3)] for a, b in zip(lon, lat)])
    # (and Tolkien's own line of them on the disc, east of our maps)
    pts, _, _ = DISC_RANGES["ered-engrin-east"]
    out.append([[round(float(a), 3), round(float(b), 3)] for a, b in disc_to_lls(*np.array(catmull(pts, closed=False, n=6)).T)])
    return out


def later_ranges():
    """The ranges raised after the Lamps fell: the Pelóri, which the Valar piled up on Aman's eastern shore when they
    went into the West (Silmarillion 1), and the Misty Mountains. While the land is one they lie flat."""
    out = []
    for ft in json.loads((ROOT / "data/sources/relief/aman.geojson").read_text(encoding="utf8"))["features"]:
        if ft["properties"]["id"].startswith("relief/pelori") and ft["geometry"]["type"] == "LineString":
            c = np.array(ft["geometry"]["coordinates"])[:, :2]
            lon, lat = display_ll_to_ll(c[:, 0], c[:, 1])
            out.append([[round(float(a), 3), round(float(b), 3)] for a, b in zip(lon, lat)])
    pts, _, _ = DISC_RANGES["pelori-south"]
    out.append([[round(float(a), 3), round(float(b), 3)] for a, b in disc_to_lls(*np.array(catmull(pts, closed=False, n=6)).T)])
    # (and the Misty Mountains, which Melkor raised after the Lamps fell, to hinder the riding of Oromë (Silmarillion,
    # index: Hithaeglir); under the Lamps the film showed them)
    for ft in json.loads((ROOT / "data/sources/relief/v0-sketch.geojson").read_text(encoding="utf8"))["features"]:
        if ft["properties"]["id"] == "relief/misty-mountains" and ft["geometry"]["type"] == "LineString":
            c = np.array(ft["geometry"]["coordinates"])[:, :2]
            lon, lat = display_ll_to_ll(c[:, 0], c[:, 1])
            out.append([[round(float(a), 3), round(float(b), 3)] for a, b in zip(lon, lat)])
    return out


# --- the one land of the Lamps ---------------------------------------------------------------------------------------
# In the days of the Lamps there was one land: no Aman, no lands beyond the East Sea. When the Lamps fell it broke, and
# Aman, the East Land and the Dark Land drifted away to where Tolkien's map has them (the film's telling, the user's
# story, 2026-12-13). Each piece is a land of the built map, moved whole (its shape kept) by join x its offset: the
# offset slides it toward the middle land until a good stretch of its shore lies against that land's (inland seas stay
# between, as Pangaea had). The page reads a mask of the pieces on the warp plane (arda-pieces.png: 0 the middle land,
# PIECE_STEP x the piece's number; each piece keeps the sea along its shore, so its shelf goes with it).
PIECES = [("aman", "tirion", 0.75), ("east", (92.4, 21.1), 0.5), ("dark", (55.9, -12.4), 0.45)]   # (a place in it; how much shore meets)
PIECE_N, PIECE_EXT, PIECE_STEP = 1024, 1.6, 60
PIECE_HALO = math.radians(1.3)      # (the sea that goes with a piece: past the shelf, which ends ~0.9 degrees out)
GONE_IN, GONE_OUT = math.radians(1.3), math.radians(2.3)   # (a broken range's ground: wholly gone within, untouched beyond)


def land_pieces():
    """The pieces of the one land of the Lamps, from the built relief: the mask (written to PUBLIC), each piece's
    offset (plane radians) and a lookup of the piece a point of Arda is in."""
    rel_path = PUBLIC / "arda-world-relief.png"
    if not rel_path.exists():
        return None
    rel = np.array(Image.open(rel_path))
    H, W = rel.shape[:2]
    n, ext = PIECE_N, PIECE_EXT
    px_r = 2 * ext / n
    ys, xs = np.mgrid[0:n, 0:n]
    x = (xs + 0.5) * px_r - ext
    y = ext - (ys + 0.5) * px_r
    lon, lat = (np.asarray(a) for a in from_plane(x, y))
    px = np.clip(((lon + 180) / 360 * W).astype(int), 0, W - 1)
    py = np.clip(((90 - lat) / 180 * H).astype(int), 0, H - 1)
    land = rel[py, px, 1] < 128
    lab, _ = ndimage.label(land)

    def label_at(pid):
        X, Y = to_plane(*(at_place(pid) if isinstance(pid, str) else pid))
        return lab[int((ext - Y) / (2 * ext) * n), int((X + ext) / (2 * ext) * n)]
    main = label_at("hobbiton")
    ids = [label_at(pl) for _, pl, _ in PIECES]
    assert main and all(ids) and len({main, *ids}) == 4, (main, ids)
    # each sea pixel goes with its nearest land, out to the halo
    dist, (iy, ix) = ndimage.distance_transform_edt(lab == 0, return_indices=True)
    near = np.where(lab > 0, lab, lab[iy, ix])
    near = np.where(dist * px_r <= PIECE_HALO, near, 0)
    mask = np.zeros((n, n), np.uint8)
    for k, L in enumerate(ids, 1):
        mask[near == L] = k * PIECE_STEP
    # (green: the ranges broken at the end of the First Age, gone_ranges(); the page lays their ground down and paints
    # it as the land beyond them once Beleriand is drowned)
    lines = Image.new("L", (n, n), 0)
    dl = ImageDraw.Draw(lines)
    for line in gone_ranges():
        X, Y = to_plane(*np.array(line).T)
        dl.line(list(zip((np.asarray(X) + ext) / px_r, (ext - np.asarray(Y)) / px_r)), fill=255, width=2)
    dg = ndimage.distance_transform_edt(np.array(lines) == 0) * px_r
    gone = np.clip((GONE_OUT - dg) / (GONE_OUT - GONE_IN), 0, 1)
    # (blue: the ranges raised later, later_ranges(); the page lays them down while the land is one)
    lines = Image.new("L", (n, n), 0)
    dl = ImageDraw.Draw(lines)
    for line in later_ranges():
        X, Y = to_plane(*np.array(line).T)
        dl.line(list(zip((np.asarray(X) + ext) / px_r, (ext - np.asarray(Y)) / px_r)), fill=255, width=2)
    dl2 = ndimage.distance_transform_edt(np.array(lines) == 0) * px_r
    later = np.clip((GONE_OUT - dl2) / (GONE_OUT - GONE_IN), 0, 1)
    Image.fromarray(np.stack([mask, (gone * 255).astype(np.uint8), (later * 255).astype(np.uint8)], -1)).save(PUBLIC / "arda-pieces.png", optimize=True)
    # the offsets: toward the middle land's centre (or up to 40 degrees off it), the shortest slide that brings `meet`
    # of the piece's land within ~50 km of the middle land's shore (on a coarser grid: quick)
    f = 4
    mainc = ndimage.binary_dilation(lab[::f, ::f] == main, iterations=2)
    cm = np.array(ndimage.center_of_mass(lab[::f, ::f] == main))
    offs = []
    for (_, _, meet), L in zip(PIECES, ids):
        m = (lab[::f, ::f] == L).astype(np.uint8)
        d = cm - np.array(ndimage.center_of_mass(m)); d /= np.linalg.norm(d)
        best = None
        for ang in np.radians(np.arange(-40, 41, 5)):
            dd = np.array([[math.cos(ang), -math.sin(ang)], [math.sin(ang), math.cos(ang)]]) @ d
            for s in np.arange(0.5, 100, 0.5):
                if best and s >= best[0]: break
                if (ndimage.shift(m, dd * s, order=0).astype(bool) & mainc).sum() > meet * m.sum():
                    best = (s, dd * s)
                    break
        di, dj = best[1] * f
        offs.append([round(float(dj * px_r), 4), round(float(-di * px_r), 4)])      # (rows run south: y is -row)

    def piece_of(ll):
        X, Y = to_plane(*ll)
        i, j = int((ext - Y) / (2 * ext) * n), int((X + ext) / (2 * ext) * n)
        return int(mask[i, j]) // PIECE_STEP if 0 <= i < n and 0 <= j < n else 0
    return {"ext": ext, "step": PIECE_STEP, "ids": [k for k, _, _ in PIECES], "offsets": offs}, piece_of


# Morgoth's conquest of Beleriand (First Age 455 to 510), drawn over the Beleriand of the film before the War of Wrath:
# the hosts' ways and the marks from the atlas's own battle maps (data/battles/first-age.json: points are place ids or
# miles from Hobbiton), and the ways to the realms that fell after them (Silmarillion 18 to 23).
CONQUEST_ARROWS = {
    "flame": [("battle/dagor-bragollach", 0, None)],
    "host": [("battle/dagor-bragollach", 1, None), ("battle/dagor-bragollach", 3, 0), ("battle/dagor-bragollach", 6, 0),
             ("battle/nirnaeth-arnoediad", 6, 1)],
}
CONQUEST_MARKS = {"ard-galen": ("battle/dagor-bragollach", 0, 0), "glaurung": ("battle/dagor-bragollach", 1, 0),
                  "hill-of-slain": ("battle/nirnaeth-arnoediad", 6, 0)}
# (Glaurung to Nargothrond by the Pass of Sirion and over the Teiglin, Silmarillion 21; the host on Gondolin over the
# Encircling Mountains from the north, Silmarillion 23. Doriath fell to the Dwarves and the sons of Fëanor, not to a host
# of Morgoth's: no way is drawn to it)
CONQUEST_WAYS = {"nargothrond": ["place/angband", "place/tol-sirion", [-668, 250], "place/nargothrond"],
                 "gondolin": ["place/angband", [-626, 420], [-634, 340], "place/gondolin"]}


def _battle_pt(p):
    if isinstance(p, str):
        return [round(v, 3) for v in at_place(p.split("/", 1)[1])]
    lon, lat = arda_to_ll(np.asarray(p[0] * 1609.344 + ED.HX), np.asarray(p[1] * 1609.344 + ED.HY))
    return [round(float(lon), 3), round(float(lat), 3)]


def conquest():
    bs = {b["id"]: b for b in json.loads((ROOT / "data/battles/first-age.json").read_text(encoding="utf8"))["battles"]}
    out = {k: [] for k in CONQUEST_ARROWS}
    for side, picks in CONQUEST_ARROWS.items():
        for bid, ph, i in picks:
            arrows = bs[bid]["phases"][ph]["arrows"]
            for a in (arrows if i is None else [arrows[i]]):
                out[side].append([_battle_pt(q) for q in a["path"]])
    out["marks"] = {k: _battle_pt(bs[bid]["phases"][ph]["marks"][i]["at"]) for k, (bid, ph, i) in CONQUEST_MARKS.items()}
    out["ways"] = {k: [_battle_pt(q) for q in path] for k, path in CONQUEST_WAYS.items()}
    return out


def write_json():
    from tools.earth_frames import DISC_MAX
    lo0, lo1, la0, la1 = REGION
    world = {
        "$comment": "Built by tools/earth_world.py: Arda (our atlas's maps at their true size, and the rest of Tolkien's world after the Ambarkanta, redrawn) and the Earth, and the pairs that carry one onto the other.",
        "pc": list(PC), "disc": {"knee": DISC_KNEE, "w": DISC_W, "slope": DISC_SLOPE, "max": DISC_MAX},
        "region": [lo0, lo1, la0, la1], "detail": list(DETAIL), "rsdf": R_SDF, "hmax": H_MAX,
        "pairs": pairs(), "names": arda_names(), "lakes": lake_centres(), "ta": ta_arda(), "places": piece_places(), "ring": ring_road(),
        "numenor": at_place("meneltarma") + [4.5], "beleriand": at_place("doriath") + [9.0],
        "trees": at_place("two-trees"), "eressea": at_place("tol-eressea"),
        "gone": gone_ranges(), "rivers": rivers(), "conquest": conquest(),
    }
    got = land_pieces()
    if got:
        world["pieces"], piece_of = got
        for nm in world["names"]:
            k = piece_of(nm["a"])
            if k: nm["piece"] = k
    else:
        print("  (no arda-world-relief.png yet: the one land of the Lamps left out)")
    (SRC / "earth-world.json").write_text(json.dumps(world, ensure_ascii=False, separators=(",", ":")), encoding="utf8")
    print(f"earth-world.json: {(SRC / 'earth-world.json').stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    main()
