"""Tolkien's world turning into ours, for the "Arda and our Earth" page (client/earth.html).

    python -m tools.earth_morph          # writes client/src/earth/morph-{0,1,2}.png, earth-world.json; previews in build/earth/

The page opens on the whole of Arda as Tolkien arranged it in the Ambarkanta (The Shaping of Middle-earth): a flat,
round world in the Outer Sea, the West Land (Aman) a long strip down its western rim, the Great Sea, the Hither Lands
(Middle-earth) in the middle with the Inland Sea in the north-east, a gulf from the west and the East Sea from the
south-east leaving a southern lobe, the Dark Land beyond the East Sea, the East Land on the eastern rim. The shapes
here are our own, drawn from those relations (never traced), in a disc that fills the page's oval.

Every Arda landmark is paired with a place on the Earth (Aman's coasts with the Americas', the Helcaraxë with
Greenland, the gulf with the Mediterranean, the Inland Sea with the Caspian, the southern lobe with Africa, the Dark
Land with Australia...). A rigid moving-least-squares warp (Schaefer et al. 2006) through those pairs carries one map
onto the other. For a stage w (0 Arda, 1 Earth) the pairs sit at (1-w)A + wE; each pixel looks up both maps through
the warp and blends their signed distances, so coasts flow from one shape to the other instead of cross-fading.

Nine stages (w = 0, 1/8, ... 1) are stored as signed distance, three to a PNG (R, G, B), 128 at the shore, land below.
The page blends the two stages either side of its w.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "client" / "src" / "earth"
PREVIEW = ROOT / "build" / "earth"
NE = ROOT / "build" / "downloads" / "natural-earth" / "ne_50m_admin_0_countries.geojson"

C = 5.0          # the meridian at the middle of Arda's disc
S = 0.86         # the disc's size inside the oval (the rest is the Outer Sea)
TW, TH = 2048, 1024
R_SDF = 4.0      # degrees of signed distance either side of the shore that the PNGs keep
STAGES = 9
BELERIAND_LAST = 2   # the last stage with Beleriand above the sea
ALPHA = 1.0


# --- the disc ----------------------------------------------------------------------------------------------------

def disc_to_ll(u, v):
    """A point of Arda's disc (u east, v north, radius 1) -> lon, lat on the page's oval (Mollweide)."""
    u, v = np.asarray(u, float), np.asarray(v, float)
    th = np.arcsin(np.clip(v * S, -1, 1))
    lat = np.degrees(np.arcsin((2 * th + np.sin(2 * th)) / math.pi))
    lon = C + np.degrees(math.pi * u * S / np.cos(th))
    return lon, lat


def polar(phi_deg, r):
    a = math.radians(phi_deg)
    return r * math.cos(a), r * math.sin(a)


def catmull(pts, closed=True, n=10):
    """A smooth curve through the points."""
    P = list(pts)
    out = []
    m = len(P)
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


def wiggle(pts, amp=0.012, seed=1):
    """A hand-drawn shore: each point pushed along the normal by a little layered noise."""
    rng = np.random.default_rng(seed)
    ph = rng.uniform(0, 2 * math.pi, 4)
    a = np.array(pts)
    n = len(a)
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(a, axis=0).T))])
    d = np.roll(a, -1, 0) - np.roll(a, 1, 0)
    nrm = np.stack([d[:, 1], -d[:, 0]], 1)
    nrm /= np.maximum(np.hypot(*nrm.T), 1e-9)[:, None]
    off = sum(amp / (k + 1) * np.sin(s * (9 + 13 * k) + ph[k]) for k in range(4))
    return [tuple(p) for p in a + nrm * off[:, None]]


def band(phi0, phi1, r_in, r_out, n=60):
    """A strip along the rim from angle phi0 to phi1 (degrees), between two radii (functions of the angle)."""
    phis = np.linspace(phi0, phi1, n)
    outer = [polar(p, r_out(p)) for p in phis]
    inner = [polar(p, r_in(p)) for p in phis[::-1]]
    return outer + inner


def ll_poly(disc_pts):
    u, v = zip(*disc_pts)
    lon, lat = disc_to_ll(u, v)
    return Polygon(list(zip(lon, lat))).buffer(0)


def ll_line(disc_pts):
    u, v = zip(*disc_pts)
    lon, lat = disc_to_ll(u, v)
    return [[round(float(x), 2), round(float(y), 2)] for x, y in zip(lon, lat)]


def ll_pt(u, v):
    lon, lat = disc_to_ll(u, v)
    return [round(float(lon), 2), round(float(lat), 2)]


# --- Arda, after Tolkien's arrangement -----------------------------------------------------------------------------

def taper(phi, a0, a1, r_full, r_end, w=10):
    """A radius that narrows toward the strip's two ends."""
    k = min(1.0, (phi - a0) / w, (a1 - phi) / w)
    return r_end + (r_full - r_end) * max(0.0, k)


def aman_inner(phi):
    # Araman, the narrow north; Valinor, the wide middle, bowed in at the Bay of Eldamar; the long south (Avathar)
    if phi < 128: r = 0.885
    else: r = 0.80 + 0.03 * math.exp(-((phi - 172) / 7) ** 2)
    return min(0.975, r + max(0.0, (106 - phi) / 6) * 0.03 + max(0.0, (phi - 236) / 6) * 0.03)


ARDA_LANDS = {
    "aman": lambda: wiggle(band(104, 242, aman_inner, lambda p: 0.985, n=90), 0.008, 2),
    "hither": lambda: wiggle(catmull([
        (-0.06, 0.91), (0.02, 0.945), (0.20, 0.965), (0.40, 0.915), (0.55, 0.83), (0.66, 0.66), (0.70, 0.46),
        (0.66, 0.26), (0.58, 0.08), (0.49, 0.04), (0.43, 0.17), (0.33, 0.235), (0.23, 0.18), (0.185, 0.04),
        (0.16, -0.20), (0.10, -0.45), (0.02, -0.68), (-0.07, -0.55), (-0.13, -0.30), (-0.21, -0.06), (-0.30, 0.10),
        (-0.29, 0.25), (-0.22, 0.335), (-0.06, 0.305), (0.11, 0.315), (0.09, 0.40), (-0.03, 0.425), (-0.075, 0.45),
        (-0.08, 0.56), (-0.07, 0.68), (-0.065, 0.80), (-0.06, 0.87),
    ]), 0.012, 3),
    # (Beleriand, in the north-west corner, is the real one from our atlas: BELERIAND below, until the sea takes it)
    "dark": lambda: wiggle(catmull([
        (0.30, -0.10), (0.47, -0.07), (0.62, -0.17), (0.70, -0.38), (0.63, -0.62), (0.46, -0.78), (0.29, -0.72),
        (0.22, -0.50), (0.25, -0.28),
    ]), 0.014, 4),
    "east": lambda: wiggle(band(-42, 58, lambda p: taper(p, -42, 58, 0.86, 0.95), lambda p: 0.985, n=70), 0.008, 5),
    "eressea": lambda: wiggle(catmull([(-0.745, 0.215), (-0.725, 0.245), (-0.705, 0.225), (-0.715, 0.19), (-0.735, 0.185)]), 0.003, 6),
}

# Inland waters: drawn on the page over the land, not in the stages (they come and go with the story).
WATERS = {
    "helcar": catmull([(0.12, 0.585), (0.22, 0.62), (0.36, 0.60), (0.40, 0.56), (0.30, 0.53), (0.16, 0.545)]),
    "ringil": catmull([(0.00, -0.38), (0.05, -0.35), (0.08, -0.40), (0.04, -0.45), (-0.01, -0.43)]),
    "almaren-lake": catmull([(0.00, 0.14), (0.06, 0.17), (0.11, 0.13), (0.07, 0.08), (0.01, 0.09)]),
}

RANGES = {
    "pelori": [polar(p, aman_inner(p) + 0.03) for p in np.linspace(118, 236, 40)],
    "ered-engrin": catmull([(-0.07, 0.915), (0.05, 0.925), (0.18, 0.935), (0.32, 0.90), (0.45, 0.84)], closed=False, n=8),
    "orocarni": catmull([(0.47, 0.76), (0.48, 0.62), (0.46, 0.48), (0.47, 0.34)], closed=False, n=8),
    "south": catmull([(0.02, 0.05), (0.03, -0.15), (0.01, -0.33)], closed=False, n=8),
    "walls-of-the-sun": [polar(p, 0.875) for p in np.linspace(-30, 50, 30)],
}

# Arda's names on its own map (disc positions).
NAMES = {
    "aman": (-0.89, 0.22), "valinor": (-0.89, 0.20), "taniquetil": (-0.805, 0.215), "tol-eressea": (-0.725, 0.215),
    "araman": polar(116, 0.93), "helcaraxe": polar(100.5, 0.95), "avathar": polar(222, 0.89),
    "belegaer": (-0.55, 0.05), "hither": (0.16, 0.74), "helcar": (0.26, 0.575), "cuivienen": (0.37, 0.575),
    "utumno": (0.20, 0.90), "almaren": (0.055, 0.125), "illuin": (0.26, 0.575), "ormal": (0.04, -0.40),
    "east-sea": (0.33, 0.02), "dark-land": (0.46, -0.42), "east-land": polar(8, 0.92), "ekkaia": polar(205, 1.08),
}

# Arda -> Earth. Each pair: a point of the disc, and the lon, lat it becomes.
PAIRS = [
    # Beleriand (given in lon, lat: it is the atlas's own) and the north-west of the Hither Lands stay put
    ("bel-1", ("ll", -20.0, 56.0), None), ("bel-2", ("ll", -12.0, 61.0), None), ("bel-3", ("ll", -26.0, 52.0), None),
    ("bel-4", ("ll", -13.0, 49.5), None),
    ("west-coast", (-0.08, 0.56), (-9.0, 43.5)), ("west-coast-n", (-0.07, 0.68), (-5.0, 49.0)),
    # the gulf from the west: the Mediterranean
    ("gulf-mouth", (-0.13, 0.39), (-6.0, 36.0)), ("gulf-mid", (-0.05, 0.365), (15.0, 37.0)), ("gulf-end", (0.11, 0.35), (34.0, 33.5)),
    ("gulf-n", (-0.04, 0.43), (5.0, 43.5)), ("neck", (0.17, 0.29), (32.5, 30.0)),
    # the southern lobe: Africa
    ("bulge", (-0.30, 0.10), (-17.0, 14.5)), ("lobe-w", (-0.20, 0.27), (-10.0, 30.0)), ("lobe-sw", (-0.13, -0.30), (12.0, -12.0)),
    ("cape", (0.02, -0.68), (19.0, -34.5)), ("lobe-se", (0.10, -0.45), (35.0, -24.0)), ("lobe-e", (0.16, -0.20), (40.5, -12.0)),
    ("horn", (0.185, 0.04), (51.0, 11.0)), ("lobe-mid", (0.0, -0.10), (22.0, 3.0)),
    # the East Sea: the Indian Ocean
    ("east-sea-head", (0.32, 0.215), (62.0, 20.0)), ("east-sea", (0.33, 0.02), (75.0, -8.0)), ("east-sea-s", (0.18, -0.55), (75.0, -35.0)),
    ("india", (0.43, 0.17), (78.0, 10.0)), ("malaya", (0.56, 0.08), (103.0, 2.0)),
    # the Inland Sea, the Red Mountains and the north: the Caspian, Central Asia, Siberia
    ("helcar", (0.26, 0.575), (51.0, 42.0)), ("orocarni", (0.47, 0.52), (80.0, 42.0)),
    ("north", (0.02, 0.945), (18.0, 69.0)), ("north-2", (0.20, 0.965), (70.0, 73.0)), ("north-3", (0.40, 0.915), (110.0, 74.0)),
    ("ne", (0.55, 0.83), (140.0, 66.0)), ("east-coast", (0.70, 0.46), (121.0, 31.0)), ("east-coast-2", (0.66, 0.26), (108.0, 18.0)),
    ("heart", (0.08, 0.62), (30.0, 52.0)),
    # the Dark Land: Australia
    ("dark-n", (0.42, -0.10), (132.0, -12.0)), ("dark-w", (0.23, -0.45), (114.5, -26.0)), ("dark-e", (0.69, -0.36), (153.0, -28.0)),
    ("dark-s", (0.45, -0.76), (146.0, -42.0)), ("dark-mid", (0.46, -0.42), (134.0, -25.0)),
    # the East Land: the edge of Asia and its islands
    ("east-land-n", polar(48, 0.92), (150.0, 58.0)), ("east-land", polar(20, 0.92), (139.0, 37.0)),
    ("east-land-s", polar(-12, 0.92), (118.0, 4.0)), ("east-land-ss", polar(-36, 0.92), (142.0, -5.0)),
    # Aman: the Americas (its inner coast, by the Great Sea, becomes their Atlantic coast)
    ("helcaraxe", polar(100.5, 0.95), (-41.0, 72.0)), ("araman", polar(116, 0.93), (-80.0, 70.0)),
    ("aman-i-130", polar(130, 0.81), (-60.0, 54.0)), ("aman-i-150", polar(150, 0.80), (-71.0, 42.0)),
    ("aman-i-172", polar(172, 0.83), (-80.0, 27.0)), ("aman-i-190", polar(190, 0.80), (-61.0, 9.0)),
    ("aman-i-207", polar(207, 0.80), (-36.0, -7.0)), ("aman-i-225", polar(225, 0.80), (-48.0, -27.0)),
    ("aman-i-240", polar(240, 0.86), (-66.0, -54.0)),
    ("aman-o-130", polar(130, 0.98), (-150.0, 61.0)), ("aman-o-150", polar(150, 0.98), (-124.0, 46.0)),
    ("aman-o-170", polar(170, 0.98), (-108.0, 24.0)), ("aman-o-190", polar(190, 0.98), (-80.0, -1.0)),
    ("aman-o-210", polar(210, 0.98), (-72.0, -20.0)), ("aman-o-228", polar(228, 0.98), (-74.0, -42.0)),
    ("aman-mid", polar(160, 0.89), (-100.0, 40.0)), ("aman-mid-s", polar(215, 0.89), (-60.0, -12.0)),
    # the Great Sea: the Atlantic
    ("belegaer-n", (-0.35, 0.62), (-38.0, 48.0)), ("belegaer", (-0.55, 0.05), (-30.0, 10.0)), ("belegaer-s", (-0.40, -0.50), (-18.0, -35.0)),
]
# The Outer Sea's rim stays put (the Pacific, and the ice of the poles).
for k, phi in enumerate(range(0, 360, 24)):
    PAIRS.append((f"rim-{k}", polar(phi, 1.10), None))
PAIRS += [("pole-n", (0.0, 1.13), None), ("pole-s", (0.0, -1.13), None)]


def pairs():
    names, A, E = [], [], []
    for name, d, e in PAIRS:
        a = [d[1], d[2]] if d[0] == "ll" else ll_pt(*d)
        names.append(name)
        A.append(a)
        E.append(a if e is None else [e[0] + 360 * round((a[0] - e[0]) / 360), e[1]])   # (E on A's side of the seam)
    return names, np.array(A), np.array(E)


def mls(x, src, dst, alpha=ALPHA, chunk=1 << 16):
    """Rigid moving least squares: carries points x (N, 2) by the map that sends src to dst."""
    out = np.empty_like(x)
    for i in range(0, len(x), chunk):
        v = x[i:i + chunk]
        d2 = ((v[:, None, :] - src[None]) ** 2).sum(-1)
        w = 1.0 / np.maximum(d2 / 100.0, 1e-9) ** alpha
        w /= w.sum(1, keepdims=True)
        ps = (w[..., None] * src[None]).sum(1)
        qs = (w[..., None] * dst[None]).sum(1)
        ph = src[None] - ps[:, None]
        qh = dst[None] - qs[:, None]
        vp = v - ps
        # the best rotation for each point: from the weighted cross and dot of ph, qh
        a = (w * (ph[..., 0] * qh[..., 0] + ph[..., 1] * qh[..., 1])).sum(1)
        b = (w * (ph[..., 0] * qh[..., 1] - ph[..., 1] * qh[..., 0])).sum(1)
        n = np.maximum(np.hypot(a, b), 1e-300)
        c, s = a / n, b / n
        out[i:i + chunk, 0] = c * vp[:, 0] - s * vp[:, 1] + qs[:, 0]
        out[i:i + chunk, 1] = s * vp[:, 0] + c * vp[:, 1] + qs[:, 1]
    return out


# --- signed distance ---------------------------------------------------------------------------------------------

def sdf_of(polys, w=TW * 2, h=TH * 2):
    """Signed distance in degrees (land < 0) on a lon/lat grid twice the stages' size, lon from C-180."""
    im = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(im)
    sx, sy = w / 360, h / 180
    for g in polys:
        for p in (g.geoms if hasattr(g, "geoms") else [g]):
            if p.is_empty: continue
            for off in (-360, 0, 360):
                ring = [((x - (C - 180) + off) * sx, (90 - y) * sy) for x, y in p.exterior.coords]
                d.polygon(ring, fill=255)
                for hole in p.interiors:
                    d.polygon([((x - (C - 180) + off) * sx, (90 - y) * sy) for x, y in hole.coords], fill=0)
    land = np.array(im) > 127
    deg = 360 / w
    out = ndimage.distance_transform_edt(~land) * deg
    inn = ndimage.distance_transform_edt(land) * deg
    return np.where(land, -inn, out).astype(np.float32)


def sample(field, lon, lat):
    h, w = field.shape
    x = ((lon - (C - 180)) % 360) / 360 * w - 0.5
    y = (90 - lat) / 180 * h - 0.5
    return ndimage.map_coordinates(field, [y, x], order=1, mode="grid-wrap")


def earth_land():
    data = json.loads(NE.read_text(encoding="utf8"))
    from shapely.geometry import shape
    polys = []
    for f in data["features"]:
        g = shape(f["geometry"])
        for p in (g.geoms if hasattr(g, "geoms") else [g]):
            if p.area > 0.05: polys.append(p)
    return polys


def main():
    names, A, E = pairs()
    arda = {k: ll_poly(f()) for k, f in ARDA_LANDS.items()}
    # Beleriand, as the page draws it (tools/earth_data.py): Tolkien's map has it until the War of Wrath, which falls
    # between stages 2 and 3, so the page's blend of those two is the sea coming in over it
    ED = json.loads((OUT_DIR / "earth-data.json").read_text(encoding="utf8"))["arda"]["fa"]
    beleriand = [Polygon(p).buffer(0) for p in ED["land"] if len(p) > 3]
    print("building the maps' signed distance...")
    sA_bel = sdf_of(list(arda.values()) + beleriand)
    sA = sdf_of(list(arda.values()))
    sE = sdf_of(earth_land())

    # the stages' pixels (the texture runs from lon -180), each lon taken into the disc's frame (C-180 to C+180)
    lon = (-180 + (np.arange(TW) + 0.5) / TW * 360 - (C - 180)) % 360 + (C - 180)
    lat = 90 - (np.arange(TH) + 0.5) / TH * 180
    LON, LAT = np.meshgrid(lon, lat)
    X = np.stack([LON.ravel(), LAT.ravel()], 1)
    stages = []
    for k in range(STAGES):
        w = k / (STAGES - 1)
        P = (1 - w) * A + w * E
        a = X if w == 0 else mls(X, P, A)
        e = X if w == 1 else mls(X, P, E)
        s = (1 - w) * np.clip(sample(sA_bel if k <= BELERIAND_LAST else sA, a[:, 0], a[:, 1]), -R_SDF, R_SDF) + w * np.clip(sample(sE, e[:, 0], e[:, 1]), -R_SDF, R_SDF)
        stages.append(s.reshape(TH, TW))
        print(f"  stage {k}: w = {w:.3f}")
    enc = [np.clip(np.round(128 + s / R_SDF * 127), 0, 255).astype(np.uint8) for s in stages]
    while len(enc) % 3: enc.append(enc[-1])
    for i in range(len(enc) // 3):
        Image.fromarray(np.stack(enc[i * 3:i * 3 + 3], -1), "RGB").save(OUT_DIR / f"morph-{i}.png", optimize=True)
        print(f"  morph-{i}.png: {(OUT_DIR / f'morph-{i}.png').stat().st_size / 1024:.0f} KB")

    # Tolkien's map's lines and names, in the disc's lon/lat (the page carries them with the warp)
    world = {
        "$comment": "Built by tools/earth_morph.py: Arda after Tolkien's arrangement in the Ambarkanta (redrawn, not traced), and its pairing with the Earth.",
        "c": C, "stages": STAGES, "beleriandLast": BELERIAND_LAST, "rsdf": R_SDF, "alpha": ALPHA,
        "pairs": {"a": A.round(2).tolist(), "e": E.round(2).tolist()},
        "waters": {k: [ll_line(v)] for k, v in WATERS.items()},
        "ranges": {**{k: ll_line(v) for k, v in RANGES.items()}, **{f"ered-luin-{i}": l for i, l in enumerate(ED["blue"])}},
        "names": {k: ll_pt(*v) for k, v in NAMES.items()},
        "rim": ll_line([polar(p, 1.0) for p in np.linspace(0, 360, 121)]),
    }
    (OUT_DIR / "earth-world.json").write_text(json.dumps(world, ensure_ascii=False, separators=(",", ":")), encoding="utf8")
    print(f"earth-world.json: {(OUT_DIR / 'earth-world.json').stat().st_size / 1024:.0f} KB")
    preview(stages, world)


def preview(stages, world):
    """Each stage on a Mollweide oval, for checking by eye."""
    PREVIEW.mkdir(parents=True, exist_ok=True)
    W, H = 900, 450
    ys, xs = np.mgrid[0:H, 0:W]
    x = (xs + 0.5) / W * 4 * math.sqrt(2) - 2 * math.sqrt(2)
    y = math.sqrt(2) - (ys + 0.5) / H * 2 * math.sqrt(2)
    inside = (x / (2 * math.sqrt(2))) ** 2 + (y / math.sqrt(2)) ** 2 <= 1
    th = np.arcsin(np.clip(y / math.sqrt(2), -1, 1))
    lat = np.degrees(np.arcsin(np.clip((2 * th + np.sin(2 * th)) / math.pi, -1, 1)))
    lon = C + np.degrees(math.pi * x / (2 * math.sqrt(2) * np.cos(th)))
    tiles = []
    for k in (0, 2, 4, 6, 8):
        s = stages[k]
        h, w = s.shape
        px = ((lon + 180) % 360) / 360 * w
        py = (90 - lat) / 180 * h
        v = ndimage.map_coordinates(s, [py.ravel(), px.ravel()], order=1, mode="grid-wrap").reshape(H, W)
        im = np.zeros((H, W, 3), np.uint8)
        im[:] = (12, 14, 22)
        im[inside] = (30, 60, 95)
        im[inside & (v < 1.2)] = (45, 90, 120)
        im[inside & (v < 0)] = (120, 150, 80)
        tiles.append(Image.fromarray(im))
    sheet = Image.new("RGB", (W, H * len(tiles)))
    for i, t in enumerate(tiles): sheet.paste(t, (0, i * H))
    sheet.save(PREVIEW / "morph-stages.png")
    print(f"preview: {PREVIEW / 'morph-stages.png'}")


if __name__ == "__main__":
    main()
