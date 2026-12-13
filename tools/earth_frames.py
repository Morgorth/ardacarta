"""The frames of the "Arda and our Earth" film (client/earth.html), shared by tools/earth_world.py.

  * Earth lon/lat (degrees): the frame every texture of the film is stored in (equirectangular).
  * Arda planar metres (pipeline/arda/grid.py): where our atlas's maps live. They are laid on the Earth by the West's
    rigid placement of tools/earth_data.py (Hobbiton at Oxford, Tolkien's Letters 294; Minas Tirith at Rome, this
    theory's choice): one turn and one scale for the whole of Tolkien's world, its true shape and size kept.
  * The warp plane: azimuthal equidistant about the disc's centre PC, in radians (|p| <= pi). The film's mesh is a
    polar grid of it, and the warp between Arda and the Earth is done in it.
  * The flat disc: the warp plane with its far ring squeezed (DISC), so that the Pacific makes Tolkien's Outer Sea a
    ring round the world, as in the Ambarkanta's map of Arda.
"""
from __future__ import annotations

import math

import numpy as np

from pipeline.arda.grid import lonlat_to_xy
from tools import earth_data as ED

PC = (22.0, 30.0)          # the disc's centre (lon, lat): the middle of Tolkien's Hither Lands
R_EARTH = ED.R_EARTH
OXFORD = ED.OXFORD
HX, HY = ED.HX, ED.HY


def _west():
    src = np.array([ED.place_xy(p) for p, _ in ED.WEST_ANCHORS])
    dst = np.array([ED.aeqd(*ll) for _, ll in ED.WEST_ANCHORS])
    zs, zd = src[:, 0] + 1j * src[:, 1], dst[:, 0] + 1j * dst[:, 1]
    a = (zd[1] - zd[0]) / (zs[1] - zs[0])
    return a, zd[0] - a * zs[0]


WEST_A, WEST_B = _west()


def aeqd_inv(x, y, lon0, lat0, R=1.0):
    """Azimuthal equidistant (x east, y north, in units of R) about (lon0, lat0) -> lon, lat (degrees)."""
    x, y = np.asarray(x, float) / R, np.asarray(y, float) / R
    rho = np.hypot(x, y)
    l0, p0 = math.radians(lon0), math.radians(lat0)
    with np.errstate(invalid="ignore", divide="ignore"):
        s = np.where(rho > 1e-12, np.sin(rho) / np.maximum(rho, 1e-12), 1.0)
        lat = np.arcsin(np.clip(np.cos(rho) * math.sin(p0) + y * s * math.cos(p0), -1, 1))
        lon = l0 + np.arctan2(x * np.sin(rho), rho * math.cos(p0) * np.cos(rho) - y * math.sin(p0) * np.sin(rho))
    lon = np.degrees(lon)
    return (lon + 180) % 360 - 180, np.degrees(lat)


def aeqd_fwd(lon, lat, lon0, lat0, R=1.0):
    """lon, lat (degrees) -> azimuthal equidistant about (lon0, lat0), x east, y north, in units of R."""
    l0, p0 = math.radians(lon0), math.radians(lat0)
    l, p = np.radians(np.asarray(lon, float)), np.radians(np.asarray(lat, float))
    cc = np.clip(math.sin(p0) * np.sin(p) + math.cos(p0) * np.cos(p) * np.cos(l - l0), -1, 1)
    c = np.arccos(cc)
    with np.errstate(invalid="ignore", divide="ignore"):
        k = np.where(c > 1e-9, c / np.maximum(np.sin(c), 1e-12), 1.0)
    return (R * k * np.cos(p) * np.sin(l - l0),
            R * k * (math.cos(p0) * np.sin(p) - math.sin(p0) * np.cos(p) * np.cos(l - l0)))


# --- Arda's maps onto the Earth -------------------------------------------------------------------------------------

def arda_to_ll(X, Y):
    """Arda planar metres -> Earth lon/lat, by the West's placement (Hobbiton on Oxford, Minas Tirith on Rome)."""
    z = WEST_A * ((np.asarray(X, float) - HX) + 1j * (np.asarray(Y, float) - HY)) + WEST_B
    return aeqd_inv(z.real, z.imag, *OXFORD, R=R_EARTH)


def ll_to_arda(lon, lat):
    """Earth lon/lat -> Arda planar metres (the inverse of arda_to_ll)."""
    x, y = aeqd_fwd(lon, lat, *OXFORD, R=R_EARTH)
    z = ((x + 1j * y) - WEST_B) / WEST_A
    return z.real + HX, z.imag + HY


def display_ll_to_ll(dlon, dlat):
    """A point of our atlas's display degrees (the sources' coordinates) -> Earth lon/lat."""
    X, Y = lonlat_to_xy(dlon, dlat)
    return arda_to_ll(X, Y)


# --- the warp plane and the flat disc ---------------------------------------------------------------------------------

def to_plane(lon, lat):
    return aeqd_fwd(lon, lat, *PC)


def from_plane(x, y):
    return aeqd_inv(x, y, *PC)


# The flat disc squeezes the far ring of the plane: rho (radians from PC) -> radius on the disc (radians too). Arda,
# at its true size, lies within some 70 degrees of the centre; beyond, the Outer Sea is squeezed into a ring (it is our
# Pacific, and the far side of the world: it unrolls when the world is made round).
DISC_KNEE, DISC_W, DISC_SLOPE = math.radians(70), math.radians(12), 0.08


def disc_r(rho):
    """Radius on the flat disc of a point rho radians from the centre: true out to the knee, then squeezed (the slope
    eases from 1 to DISC_SLOPE over DISC_W either side of the knee, smoothstep)."""
    r = np.asarray(rho, float)
    w = DISC_W
    tt = np.clip((r - (DISC_KNEE - w)) / (2 * w), 0, 1)
    S = tt ** 3 - tt ** 4 / 2          # the integral of smoothstep over [0, tt]
    return r - (1 - DISC_SLOPE) * (2 * w * S + np.maximum(r - (DISC_KNEE + w), 0))


DISC_MAX = float(disc_r(math.pi))


def to_disc(lon, lat):
    """lon, lat -> the flat disc (u east, v north), radius 1 at the rim."""
    x, y = to_plane(lon, lat)
    rho = np.hypot(x, y)
    with np.errstate(invalid="ignore", divide="ignore"):
        k = np.where(rho > 1e-12, disc_r(rho) / np.maximum(rho, 1e-12), 1.0) / DISC_MAX
    return x * k, y * k


_RHO = np.linspace(0, math.pi, 4097)
_DR = disc_r(_RHO) / DISC_MAX


def from_disc(u, v):
    u, v = np.asarray(u, float), np.asarray(v, float)
    r = np.hypot(u, v)
    rho = np.interp(r, _DR, _RHO)
    with np.errstate(invalid="ignore", divide="ignore"):
        k = np.where(r > 1e-12, rho / np.maximum(r, 1e-12), 0.0)
    return from_plane(u * k, v * k)
