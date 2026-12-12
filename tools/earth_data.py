"""Data for the "Arda and our Earth" page (client/earth.html): the theory that Arda is our own world long ago.

    python -m tools.earth_data            # writes client/src/earth/earth-data.json and a preview PNG in build/earth/

Three parts, one JSON:

* Earth today: Natural Earth 1:50m countries (public domain, naturalearthdata.com), simplified, each tagged with its
  tectonic plate and its English and French names.
* Pangaea: one finite rotation per plate that carries today's continents back to the single land of about 200 million
  years ago. South America and North America to Africa are the classic fits (Bullard, Everett & Smith 1965; Klitgord &
  Schouten 1986), Europe to North America is Bullard's; Madagascar, India, Antarctica and Australia are fitted here by
  eye, from matching coasts, to the usual picture of Gondwana. It is a picture for children, not a reconstruction.
* Arda, laid on the Earth by Tolkien's own anchor (Letters 294): Hobbiton "at about the latitude of Oxford", Minas
  Tirith 600 miles south at that of Florence, Pelargir at that of ancient Troy. Every point keeps its true distance
  and bearing from Hobbiton (an azimuthal equidistant projection centred on Oxford, north up), so nothing is bent to
  fit: Minas Tirith then falls by the Adriatic on its own. Coasts are traced from our own built terrain (build/<age>/
  elevation.npy, sea level), ranges and rivers from data/sources, so the page shows the same lands as the atlas.
"""
from __future__ import annotations

import json
import math
import urllib.request
from pathlib import Path

import numpy as np
from shapely.geometry import LineString, MultiPolygon, Point, Polygon, box, mapping, shape
from shapely.ops import unary_union

from pipeline.arda.grid import lonlat_to_xy

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "build" / "downloads" / "natural-earth"
OUT = ROOT / "client" / "src" / "earth" / "earth-data.json"
PREVIEW = ROOT / "build" / "earth"
NE_URL = "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_50m_admin_0_countries.geojson"

R_EARTH = 6371000.0
OXFORD = (-1.26, 51.75)  # lon, lat

# --- plates -----------------------------------------------------------------------------------------------------

INDIA = {"IND", "PAK", "BGD", "LKA", "NPL", "BTN", "MDV"}
ARABIA = {"SAU", "YEM", "OMN", "ARE", "QAT", "BHR", "KWT", "JOR", "ISR", "PSE", "IRQ", "SYR", "LBN"}
AUSTRALIA = {"AUS", "PNG", "NCL", "SLB", "VUT", "FJI", "TLS"}
# Lands younger than the break-up (volcanic islands, the isthmus of Central America): they rise near the end.
YOUNG = {"ISL", "PAN", "CRI", "NIC", "HND", "SLV", "GTM", "BLZ", "CUB", "JAM", "HTI", "DOM", "BHS", "PRI", "VIR",
         "KNA", "ATG", "DMA", "LCA", "VCT", "GRD", "BRB", "ABW", "CUW", "TCA", "CYM", "VGB", "AIA", "MSR", "BLM",
         "MAF", "SXM", "FJI", "VUT", "SLB", "NCL", "PYF", "WSM", "TON", "KIR", "MHL", "FSM", "PLW", "NRU", "TUV",
         "NIU", "COK", "WLF", "ASM", "GUM", "MNP", "PCN", "CPV", "STP", "MUS", "SYC", "COM", "MDV", "BMU", "SGS",
         "HMD", "ATF", "SHN", "FRO", "SPM", "JPN"}


def plate_of(p) -> str:
    a, c = p["ADM0_A3"], p["CONTINENT"]
    if a in INDIA: return "IN"
    if a in ARABIA: return "AR"
    if a == "MDG": return "MG"
    if a == "NZL": return "NZ"
    if a in AUSTRALIA: return "AU"
    if a == "ATA": return "AN"
    if c == "Africa": return "AF"
    if c == "South America" or a == "TTO": return "SA"
    if c == "North America": return "NA"
    if c == "Oceania": return "AU"
    return "EU"


def young_ring(a: str, lon: float, lat: float) -> bool:
    """A far-flung island of an old land (Hawaii, the Azores, the Canaries, the Galápagos...)."""
    if a in YOUNG: return True
    if a == "USA" and lon < -150: return True
    if a == "PRT" and lon < -12: return True
    if a == "ESP" and lat < 30: return True
    if a == "ECU" and lon < -85: return True
    if a == "CHL" and lon < -78: return True
    return False


def vec(lon, lat):
    lo, la = np.radians(lon), np.radians(lat)
    return np.stack([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)], -1)


def rot(plat, plon, ang):
    k = vec(plon, plat)
    a = math.radians(ang)
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K


def fit(src, dst):
    """The rotation that best carries the points src onto dst (lon, lat pairs), by Kabsch."""
    A, B = vec(*np.array(src, float).T), vec(*np.array(dst, float).T)
    U, _, Vt = np.linalg.svd(A.T @ B)
    d = np.sign(np.linalg.det(Vt.T @ U.T))
    return Vt.T @ np.diag([1, 1, d]) @ U.T


def axis_angle(M):
    ang = math.degrees(math.acos(max(-1.0, min(1.0, (np.trace(M) - 1) / 2))))
    if ang < 1e-9: return [90.0, 0.0, 0.0]
    ax = np.array([M[2, 1] - M[1, 2], M[0, 2] - M[2, 0], M[1, 0] - M[0, 1]])
    ax /= np.linalg.norm(ax)
    return [round(math.degrees(math.asin(ax[2])), 4), round(math.degrees(math.atan2(ax[1], ax[0])), 4), round(ang, 4)]


def lonlat_of(v):
    return float(np.degrees(np.arctan2(v[1], v[0]))), float(np.degrees(np.arcsin(v[2])))


def pangaea():
    """Rotation of each plate from today to Pangaea, Africa held still (then Africa's own small move, ABS)."""
    rel = {"AF": np.eye(3)}
    rel["SA"] = rot(44.0, -30.6, 57.0)                       # Bullard et al. 1965
    rel["NA"] = rot(66.95, -12.02, 75.55)                    # Klitgord & Schouten 1986, ~175 Ma
    rel["EU"] = rel["NA"] @ rot(88.5, 27.7, -38.0)           # Bullard et al. 1965, Europe to North America
    rel["AR"] = rot(32.0, 23.0, -6.5)                        # the Red Sea closed
    rel["MG"] = fit([(49.3, -12.0), (45.1, -25.6), (50.4, -15.9)], [(45.0, 1.0), (40.6, -12.0), (46.5, -2.5)])
    e1 = lonlat_of(rel["MG"] @ vec(50.2, -15.5))
    e2 = lonlat_of(rel["MG"] @ vec(47.1, -24.9))
    rel["IN"] = fit([(72.8, 19.0), (76.2, 10.0), (68.5, 23.5)],
                    [(e1[0] + 2.2, e1[1] - 1.0), (e2[0] + 2.5, e2[1] - 0.5), (e1[0] + 1.8, e1[1] + 5.0)])
    rel["AN"] = fit([(0, -70), (-25, -75), (40, -69)], [(38, -26), (27, -35), (45.5, -15.5)])
    au_an = fit([(115, -34.4), (146.5, -43.6), (135, -34.9)], [(101, -64.5), (158, -70.5), (129, -66.3)])
    rel["AU"] = rel["AN"] @ au_an
    nz_au = fit([(172.7, -34.4), (166.5, -46.0)], [(157.5, -29.0), (153.0, -40.5)])
    rel["NZ"] = rel["AU"] @ nz_au
    # Africa itself: Pangaea sat a little further south and turned, straddling the equator.
    absolute = rot(0.0, 110.0, 12.0)
    return {k: axis_angle(v) for k, v in rel.items()}, axis_angle(absolute)


# Ages (millions of years ago) at which each plate starts to move away and reaches today's place.
SCHEDULE = {
    "AF": [200, 0], "NA": [195, 0], "EU": [190, 0], "SA": [140, 0], "AR": [30, 0], "MG": [165, 90],
    "IN": [150, 45], "AN": [180, 30], "AU": [100, 0], "NZ": [85, 0],
}

# --- countries --------------------------------------------------------------------------------------------------

EUROPE_BOX = box(-32, 25, 60, 72)  # finer outlines where Middle-earth lies


def q(x, n=2):
    return round(float(x), n)


def ring_coords(ring, n=2):
    out, last = [], None
    for x, y in ring.coords:
        p = (q(x, n), q(y, n))
        if p != last: out.append(p)
        last = p
    return out


COAST_BOX = box(-45, 25, 52, 72)  # crisp coasts where the story zooms in (the Atlantic and Europe)


def coastline(shapes):
    """Today's shores in COAST_BOX as lines (the countries' union, without its land borders)."""
    land = unary_union([g.intersection(COAST_BOX) for *_, g in shapes if g.intersects(COAST_BOX)])
    lines = land.boundary.difference(COAST_BOX.exterior.buffer(0.01))
    out = []
    for l in (lines.geoms if hasattr(lines, "geoms") else [lines]):
        l = l.simplify(0.015)
        if l.length < 0.15: continue
        out.append([[q(x), q(y)] for x, y in l.coords])
    return out


def countries():
    CACHE.mkdir(parents=True, exist_ok=True)
    path = CACHE / "ne_50m_admin_0_countries.geojson"
    if not path.exists():
        urllib.request.urlretrieve(NE_URL, path)
    data = json.loads(path.read_text(encoding="utf8"))
    out, shapes = [], []
    for f in data["features"]:
        p = f["properties"]
        g = shape(f["geometry"])
        polys = list(g.geoms) if isinstance(g, MultiPolygon) else [g]
        plate = plate_of(p)
        rings = []
        for poly in polys:
            c = poly.representative_point()
            in_eu = poly.intersects(EUROPE_BOX)
            if poly.area < (0.02 if in_eu else 0.25): continue
            s = poly.simplify(0.03 if in_eu else 0.12, preserve_topology=True)
            if s.is_empty or not isinstance(s, Polygon): continue
            coords = ring_coords(s.exterior)
            if len(coords) < 4: continue
            rings.append({"c": coords, "y": 1 if young_ring(p["ADM0_A3"], c.x, c.y) else 0})
        if not rings: continue
        name_fr = (p.get("NAME_FR") or p["NAME_EN"]).strip()
        out.append({"id": p["ADM0_A3"], "en": p["NAME_EN"], "fr": name_fr, "plate": plate, "rank": p["LABELRANK"],
                    "label": [q(p["LABEL_X"]), q(p["LABEL_Y"])], "rings": rings})
        shapes.append((p["ADM0_A3"], p["NAME_EN"], name_fr, g))
    return out, shapes


# --- Arda onto the Earth ------------------------------------------------------------------------------------------

def hobbiton_xy():
    for f in json.loads((ROOT / "data/sources/places/v0-sketch.geojson").read_text(encoding="utf8"))["features"]:
        if f["properties"]["id"] == "place/hobbiton":
            x, y = lonlat_to_xy(*f["geometry"]["coordinates"])
            return float(x), float(y)
    raise SystemExit("no Hobbiton")


HX, HY = hobbiton_xy()


def aeqd(lon, lat):
    """Earth lon/lat -> metres east and north of Oxford (azimuthal equidistant)."""
    lam0, phi0 = math.radians(OXFORD[0]), math.radians(OXFORD[1])
    lam, phi = math.radians(lon), math.radians(lat)
    c = math.acos(math.sin(phi0) * math.sin(phi) + math.cos(phi0) * math.cos(phi) * math.cos(lam - lam0))
    k = c / math.sin(c) if c > 1e-12 else 1.0
    return (R_EARTH * k * math.cos(phi) * math.sin(lam - lam0),
            R_EARTH * k * (math.cos(phi0) * math.sin(phi) - math.sin(phi0) * math.cos(phi) * math.cos(lam - lam0)))


def place_xy(pid, layer="v0-sketch"):
    for f in json.loads((ROOT / f"data/sources/places/{layer}.geojson").read_text(encoding="utf8"))["features"]:
        if f["properties"]["id"] == f"place/{pid}":
            x, y = lonlat_to_xy(*f["geometry"]["coordinates"])
            return float(x) - HX, float(y) - HY
    raise SystemExit(f"no {pid}")


# How Middle-earth is laid on the Earth. Two anchors set the West (one rigid piece, its true shape and size): Hobbiton
# at Oxford is Tolkien's (Letters 294), Minas Tirith at Rome is the user's choice for this theory (2026-12-12). Mordor
# is a second rigid piece, the same way up, with Barad-dûr in the Middle East (also the user's choice). Pins hold each
# piece; between them the map bends smoothly (moving least squares, rigid: Schaefer, McPhail & Warren 2006), so only
# the country between the two pieces stretches: Osgiliath, Ithilien and the Anduin's crossing.
WEST_ANCHORS = [("hobbiton", OXFORD), ("minas-tirith", (12.4964, 41.9028))]
MORDOR_AT = ("barad-dur", (38.0, 32.8))
WEST_PINS = ["hobbiton", "grey-havens", "rivendell", "moria", "lothlorien", "isengard", "edoras", "minas-tirith",
             "dol-amroth", "fornost", "bree", "carn-dum", "dunharrow", "erech"]
MORDOR_PINS = ["barad-dur", "mount-doom", "morannon", "minas-morgul", "cirith-ungol", "nurnen", "durthang",
               "isenmouthe"]


def _pins():
    src_w = np.array([place_xy(p) for p, _ in WEST_ANCHORS])
    dst_w = np.array([aeqd(*ll) for _, ll in WEST_ANCHORS])
    zs, zd = src_w[:, 0] + 1j * src_w[:, 1], dst_w[:, 0] + 1j * dst_w[:, 1]
    a = (zd[1] - zd[0]) / (zs[1] - zs[0])           # the West's turn and scale (about 1: Oxford to Rome is true)
    b = zd[0] - a * zs[0]
    west = lambda z: a * z + b
    m = place_xy(MORDOR_AT[0]); mz = m[0] + 1j * m[1]
    md = aeqd(*MORDOR_AT[1]); mdz = md[0] + 1j * md[1]
    mordor = lambda z: a * (z - mz) + mdz            # same turn and scale, Barad-dûr where it is put
    src, dst = [], []
    for ids, f in ((WEST_PINS, west), (MORDOR_PINS, mordor)):
        for pid in ids:
            x, y = place_xy(pid)
            z = f(x + 1j * y)
            src.append((x, y)); dst.append((z.real, z.imag))
    return np.array(src), np.array(dst)


P_SRC, P_DST = _pins()
ALPHA = 2.0


def bend(dx, dy):
    """Arda metres from Hobbiton -> metres from Oxford on the Earth's plane, by the pins (rigid MLS)."""
    v = np.stack([np.ravel(dx), np.ravel(dy)], -1)
    d2 = ((v[:, None, :] - P_SRC[None]) ** 2).sum(-1)
    w = 1.0 / np.maximum(d2 / 1e10, 1e-12) ** ALPHA        # (distances in 100 km, so the weights stay in range)
    w /= w.sum(1, keepdims=True)
    ps, qs = w @ P_SRC, w @ P_DST
    ph = P_SRC[None] - ps[:, None]
    qh = P_DST[None] - qs[:, None]
    # the rotation that best turns the pins' spokes onto their places: arg of sum w q^ conj(p^)
    re = (w * (qh[..., 0] * ph[..., 0] + qh[..., 1] * ph[..., 1])).sum(1)
    im = (w * (qh[..., 1] * ph[..., 0] - qh[..., 0] * ph[..., 1])).sum(1)
    n = np.hypot(re, im)
    c, s_ = re / np.maximum(n, 1e-300), im / np.maximum(n, 1e-300)
    rx, ry = v[:, 0] - ps[:, 0], v[:, 1] - ps[:, 1]
    out = np.stack([c * rx - s_ * ry + qs[:, 0], s_ * rx + c * ry + qs[:, 1]], -1)
    return out[:, 0].reshape(np.shape(dx)), out[:, 1].reshape(np.shape(dx))


def to_earth(x, y):
    """Arda planar metres -> Earth lon/lat: bent by the pins, then laid out from Oxford (azimuthal equidistant)."""
    dx, dy = bend(np.asarray(x, float) - HX, np.asarray(y, float) - HY)
    rho = np.hypot(dx, dy)
    c = rho / R_EARTH
    lam0, phi0 = math.radians(OXFORD[0]), math.radians(OXFORD[1])
    with np.errstate(invalid="ignore", divide="ignore"):
        lat = np.arcsin(np.cos(c) * math.sin(phi0) + np.where(rho > 0, dy * np.sin(c) * math.cos(phi0) / rho, 0))
        lon = lam0 + np.arctan2(dx * np.sin(c), rho * math.cos(phi0) * np.cos(c) - dy * math.sin(phi0) * np.sin(c))
    return np.degrees(lon), np.degrees(lat)


def display_to_earth(coords):
    a = np.asarray(coords, float)
    x, y = lonlat_to_xy(a[:, 0], a[:, 1])
    lon, lat = to_earth(x, y)
    return np.stack([lon, lat], -1)


def miles_region(region_id):
    reg = next(r for r in json.loads((ROOT / "data/reference/all-ages.json").read_text(encoding="utf8"))["regions"]
               if r["id"] == region_id)
    m = np.asarray(reg["polygon"], float) * 1609.344
    return Polygon(np.stack([m[:, 0] + HX, m[:, 1] + HY], -1))


def land_of(age, step=4):
    """Land polygons (Arda planar metres) of a built age, from its elevation above sea level."""
    man = json.loads((ROOT / "build" / age / "manifest.json").read_text(encoding="utf8"))
    w, s, e, n = man["bounds"]
    x0, y0 = lonlat_to_xy(w, s)
    x1, y1 = lonlat_to_xy(e, n)
    elev = np.load(ROOT / "build" / age / "elevation.npy", mmap_mode="r")
    H, W = elev.shape
    sub = np.asarray(elev[step // 2::step, step // 2::step]) > 0
    rx, ry = (float(x1) - float(x0)) / W * step, (float(y1) - float(y0)) / H * step
    boxes = []
    for r in range(sub.shape[0]):
        row = sub[r]
        d = np.diff(np.concatenate([[0], row.astype(np.int8), [0]]))
        for a, b in zip(np.flatnonzero(d == 1), np.flatnonzero(d == -1)):
            top = float(y1) - r * ry
            boxes.append(box(float(x0) + a * rx, top - ry, float(x0) + b * rx, top))
    land = unary_union(boxes).buffer(rx * 0.6).buffer(-rx * 0.6).simplify(rx * 0.8)
    domain = box(float(x0), float(y0), float(x1), float(y1))
    return land, domain, rx


def earth_polys(geom, min_area):
    """Polygons in Arda metres -> lists of Earth lon/lat rings (outer ring only; lakes are drawn as water)."""
    polys = list(geom.geoms) if hasattr(geom, "geoms") else [geom]
    out = []
    for p in polys:
        if not isinstance(p, Polygon) or p.area < min_area: continue
        ll = display_free(np.asarray(p.exterior.coords))
        out.append([[q(x, 3), q(y, 3)] for x, y in ll])
    return out


def display_free(xy):
    lon, lat = to_earth(xy[:, 0], xy[:, 1])
    return np.stack([lon, lat], -1)


def coast_lines(geom, domain, rx, region=None, outside=None):
    """The true shoreline of geom: its boundary without the straight cuts along the edge of the built domain
    (or of the region it was clipped to; or, with `outside`, only the part beyond that region)."""
    inner = domain.buffer(-rx * 2.5)
    if region is not None: inner = inner.intersection(region.buffer(-rx * 2.5))
    if outside is not None: inner = inner.difference(outside)
    lines = geom.boundary.intersection(inner)
    parts = list(lines.geoms) if hasattr(lines, "geoms") else [lines]
    out = []
    for l in parts:
        if not isinstance(l, LineString) or l.length < rx * 3: continue
        ll = display_free(np.asarray(l.coords))
        out.append([[q(x, 3), q(y, 3)] for x, y in ll])
    return out


def lines_from(path, kinds, ids=None):
    out = []
    for f in json.loads((ROOT / path).read_text(encoding="utf8"))["features"]:
        p, g = f["properties"], f["geometry"]
        if g["type"] != "LineString" or p.get("kind") not in kinds: continue
        if ids and p["id"] not in ids: continue
        ll = display_to_earth(g["coordinates"])
        out.append([[q(x, 3), q(y, 3)] for x, y in LineString(ll).simplify(0.02).coords])
    return out


# The name shown, where the data's latest name is not the one a child knows (Deadmen's Dike, Elenna...).
NAME = {"fornost": "Fornost", "numenor": "Númenor", "meneltarma": "Meneltarma", "rhovanion": "Rhovanion",
        "lothlorien": "Lórien"}
FR_NAMES = json.loads((ROOT / "client/src/i18n/fr-names.json").read_text(encoding="utf8"))


def places_from(path, wanted):
    out = []
    for f in json.loads((ROOT / path).read_text(encoding="utf8"))["features"]:
        p = f["properties"]
        pid = p["id"].replace("place/", "")
        if pid not in wanted: continue
        names = p.get("names") or [{"name": pid}]
        name = NAME.get(pid, names[-1]["name"])
        lon, lat = display_to_earth([f["geometry"]["coordinates"]])[0]
        out.append({"id": pid, "name": name, "fr": FR_NAMES.get(name, name), "kind": wanted[pid],
                    "at": [q(lon, 3), q(lat, 3)]})
    return out


# Which places each age shows: "big" is a land's name in capitals, "place" a dot and a name.
TA_PLACES = {
    "eriador": "big", "rohan": "big", "gondor": "big", "mordor": "big", "harad": "big", "rhovanion": "big",
    "the-shire": "place", "bree": "place", "rivendell": "place", "grey-havens": "place", "moria": "place",
    "lothlorien": "place", "isengard": "place", "edoras": "place", "minas-tirith": "place", "pelargir": "place",
    "mount-doom": "place", "erebor": "place", "umbar": "place", "dol-amroth": "place", "sea-of-rhun": "water",
    "mirkwood": "big",
}
FA_PLACES = {"doriath": "big", "hithlum": "big", "ossiriand": "big", "dorthonion": "big", "nargothrond": "place",
             "gondolin": "place", "menegroth": "place", "angband": "place", "havens-of-sirion": "place"}
SA_PLACES = {"numenor": "big", "meneltarma": "place", "armenelos": "place", "andunie": "place"}

# Where a place's Earth twin was named: Tolkien's own words (Letters 294), or this theory's choice.
TOLKIEN_SAID = {
    "the-shire": {"en": "Hobbiton: \"at about the latitude of Oxford\"", "fr": "Hobbitebourg : « à peu près à la latitude d'Oxford »"},
}
THEORY_SAID = {
    "minas-tirith": {"en": "In this theory, Minas Tirith is Rome", "fr": "Dans cette théorie, Minas Tirith est Rome"},
    "mount-doom": {"en": "In this theory, Mordor lies in the Middle East", "fr": "Dans cette théorie, le Mordor est au Moyen-Orient"},
}


def where_today(at, shapes):
    """The country a point falls in today, or the nearest one (off its coast) within ~300 km."""
    pt = Point(at)
    best, bd = None, 1e9
    for a, en, fr, g in shapes:
        if g.contains(pt): return {"en": en, "fr": fr, "sea": False}
        d = g.distance(pt)
        if d < bd: best, bd = (en, fr), d
    if best and bd < 3.0: return {"en": best[0], "fr": best[1], "sea": True}
    return None


def main():
    rel, absolute = pangaea()
    ctry, shapes = countries()

    ta_land, ta_dom, rx = land_of("ta-2941")
    fa_land, fa_dom, _ = land_of("fa-450")
    sa_land, sa_dom, _ = land_of("sa-3300")
    bel_reg, num_reg = miles_region("beleriand"), miles_region("numenor")
    bel = fa_land.intersection(bel_reg)
    num = sa_land.intersection(num_reg)
    min_area = (rx * 3) ** 2

    ta_places = places_from("data/sources/places/v0-sketch.geojson", TA_PLACES)
    for p in ta_places:
        p["today"] = where_today(p["at"], shapes)
        if p["id"] in TOLKIEN_SAID: p["tolkien"] = TOLKIEN_SAID[p["id"]]
        if p["id"] in THEORY_SAID: p["theory"] = THEORY_SAID[p["id"]]

    ta_ids = {f"relief/{i}" for i in ["ephel-duath", "ered-lithui", "ered-luin-far-north", "ered-luin-north",
                                      "ered-luin-south", "ered-luin-unbroken", "grey-mountains", "iron-hills",
                                      "misty-mountains", "mountains-of-angmar", "mountains-of-mirkwood",
                                      "white-mountains", "white-mountains-west", "white-mountains-north-arm"]}
    river_ids = {f"hydro/{i}" for i in ["anduin", "baranduin", "mitheithel-gwathlo", "isen", "entwash", "celduin",
                                        "carnen", "lhun", "bruinen", "forest-river", "poros", "morthond"]}
    arda = {
        "anchor": {"oxford": OXFORD, "source": "Letters 294"},
        "ta": {
            "land": earth_polys(ta_land, min_area),
            "coast": coast_lines(ta_land, ta_dom, rx),
            "ranges": lines_from("data/sources/relief/v0-sketch.geojson", {"ridge"}, ta_ids),
            "rivers": lines_from("data/sources/hydro/v0-sketch.geojson", {"river"}, river_ids),
            "places": ta_places,
        },
        "fa": {
            # Beleriand (it sinks) and the rest of the First Age's lands east of the Blue Mountains (they stay)
            "land": earth_polys(bel, min_area),
            "coast": coast_lines(fa_land, fa_dom, rx, bel_reg),
            "rest": earth_polys(fa_land.difference(bel_reg), min_area),
            "restCoast": coast_lines(fa_land, fa_dom, rx, outside=bel_reg),
            "ranges": lines_from("data/sources/relief/beleriand.geojson", {"ridge"}),
            "blue": lines_from("data/sources/relief/v0-sketch.geojson", {"ridge"},
                               {f"relief/{i}" for i in ["ered-luin-far-north", "ered-luin-north", "ered-luin-south", "ered-luin-unbroken"]}),
            "places": places_from("data/sources/places/beleriand.geojson", FA_PLACES),
        },
        "sa": {
            "land": earth_polys(num, min_area),
            "coast": coast_lines(sa_land, sa_dom, rx, num_reg),
            "ranges": lines_from("data/sources/relief/numenor.geojson", {"ridge"}),
            "places": places_from("data/sources/places/numenor.geojson", SA_PLACES),
        },
    }
    out = {
        "$comment": "Built by tools/earth_data.py: see its docstring. Countries: Natural Earth (public domain). Arda: Ardacarta's own data, CC BY-SA 4.0.",
        "plates": {"rel": rel, "abs": absolute, "schedule": SCHEDULE},
        "countries": ctry,
        "coast": coastline(shapes),
        "arda": arda,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf8")
    print(f"{OUT.relative_to(ROOT)}: {OUT.stat().st_size / 1024:.0f} KB, {len(ctry)} countries")
    for p in ta_places:
        t = p.get("today")
        print(f"  {p['name']:<16} {p['at']}  {t and t['en']}{' (off the coast)' if t and t['sea'] else ''}")
    for k in ("fa", "sa"):
        for p in arda[k]["places"]: print(f"  {k} {p['name']:<16} {p['at']}")
    preview(ctry, arda)


def preview(ctry, arda):
    from PIL import Image, ImageDraw
    PREVIEW.mkdir(parents=True, exist_ok=True)
    W, H = 1400, 1000
    lon0, lon1, lat0, lat1 = -45, 50, 18, 72
    def px(c): return [((x - lon0) / (lon1 - lon0) * W, (lat1 - y) / (lat1 - lat0) * H) for x, y in c]
    im = Image.new("RGB", (W, H), (28, 52, 84))
    d = ImageDraw.Draw(im)
    for c in ctry:
        for r in c["rings"]: d.polygon(px(r["c"]), fill=(70, 90, 70), outline=(110, 130, 110))
    for k, col in (("fa", (90, 160, 220)), ("sa", (220, 120, 90)), ("ta", (230, 200, 120))):
        for poly in arda[k]["land"]: d.polygon(px(poly), fill=tuple(v // 3 for v in col))
        for l in arda[k].get("coast", []): d.line(px(l), fill=col, width=2)
        for l in arda[k].get("ranges", []): d.line(px(l), fill=(200, 200, 200), width=2)
        for l in arda[k].get("rivers", []): d.line(px(l), fill=(120, 180, 255), width=1)
        for p in arda[k]["places"]:
            x, y = px([p["at"]])[0]
            d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=col)
            d.text((x + 5, y - 6), p["name"], fill=(255, 255, 255))
    im.save(PREVIEW / "arda-on-earth.png")
    print(f"preview: {PREVIEW / 'arda-on-earth.png'}")


if __name__ == "__main__":
    main()
