"""Ardacarta map-scale models of the First Age: Thangorodrim and the gates of Angband.

Run headless:
  "C:\\Program Files\\Blender Foundation\\Blender 5.3\\blender.exe" -b --factory-startup \\
      -P tools/blender/make_map_first_age.py -- --out client/src/assets/models/map/first-age --preview <dir>

Same conventions as make_map_shadow.py, whose materials and helpers it reuses: real scale in
metres, +Y up, origin at the ground centre, front (+Z) facing south, one mesh per file, at most
4 materials. Thangorodrim is a landform piece: the atlas draws it like the terrain (wider than
life, its height at the land's 9x relief; settlements.js SCALE_OVERRIDE), on a plain levelled for
it (heroes.js), so its three towers ARE the map's Thangorodrim.

Every design is original and drawn from the text only (cited in the catalog notes); nothing is
copied from maps, films, games or paintings.
"""
import math
import os
import random
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_map_shadow as S  # noqa: E402
from make_map_shadow import (FOUND, TAU, drape_ribbon, ngon, nz, obox, polar_field, prism, pyramid, smooth,  # noqa: E402
                             spike, tower, tube)
import make_architecture as A  # noqa: E402


# ============================================================ Thangorodrim
# The three towers: (x, z) of the summit, base radius, height above the plain (m), seed.
# The middle one, over the gates, is the highest: "the highest of the hills of the world" (Silm ch. 13 note via
# TG) at 5,000 m on the map. The plain at their feet (Ard-galen) lies some 400 m up, so the towers rise ~4,600 m.
PEAKS = [(0.0, -700.0, 2500.0, 4600.0, 1.0), (-4300.0, -2300.0, 2100.0, 3900.0, 2.0), (4300.0, -2300.0, 2100.0, 3900.0, 3.0)]
# Lesser spires on the towers' shoulders, so each reads as a pile of towers, not a cone.
SPIRES = [(-1250.0, -350.0, 950.0, 2700.0, 4.0), (1300.0, -500.0, 900.0, 2400.0, 5.0), (300.0, -1900.0, 1000.0, 3000.0, 6.0),
          (-5400.0, -1500.0, 850.0, 2200.0, 7.0), (-3600.0, -3500.0, 800.0, 2500.0, 8.0),
          (5500.0, -1400.0, 850.0, 2100.0, 9.0), (3500.0, -3600.0, 800.0, 2600.0, 10.0)]
APRON_R = 7600.0
GATE_Z = 1700.0            # the south face of the bastion that holds the gates


def _peak_h(x, z, pk):
    """A tower of slag: a broad talus foot, then stepped cliffs and ledges rising to a jagged crown, ribbed by
    buttresses. 0 outside its foot."""
    px, pz, R, H, sd = pk
    dx, dz = x - px, z - pz
    r = math.hypot(dx, dz)
    a = math.atan2(dz, dx)
    Ra = R * (1 + 0.14 * nz(math.cos(a) * 900, math.sin(a) * 900, 0.0011, sd) + 0.07 * math.sin(5 * a + sd))
    t = r / Ra
    if t >= 1.0:
        return 0.0
    u = 1.0 - t
    stages = 6
    s = u * stages
    i = math.floor(s)
    f = s - i
    step = (i + smooth(0.45, 0.78, f)) / stages                 # ledges (flat), then cliffs (steep)
    prof = 0.72 * step + 0.28 * u
    h = H * prof ** 1.05
    rib = abs(math.sin(a * 9 + 1.7 * nz(dx, dz, 0.0016, sd + 4.0)))   # buttresses and the gullies between
    h *= 1 + 0.10 * (rib - 0.5) * smooth(0.05, 0.4, u) * (1 - smooth(0.85, 1.0, u))
    h += 45 * nz(dx, dz, 0.006, sd + 7.0) * smooth(0.0, 0.2, u)      # crags
    return max(h, 0.0)


def _apron_h(x, z):
    """The slag and rubble the towers stand on: mounds about their feet, falling to the plain at the rim."""
    r = math.hypot(x, z * 1.15)
    if r >= APRON_R:
        return -70.0
    h = 0.0
    for (px, pz, R, H, _) in PEAKS:
        d = math.hypot(x - px, z - pz)
        h = max(h, 0.12 * H * math.exp(-(d / (R * 1.3)) ** 2))
    h += 200 * (1 - r / APRON_R) ** 1.6
    h += 34 * nz(x, z, 0.0022, 11.0) + 14 * nz(x, z, 0.009, 12.0)          # heaps and runnels of slag
    # The rim sinks a little under the plain, so the map's own ground meets the slag in a ragged line, not a disc.
    return h * smooth(APRON_R, APRON_R * 0.75, r) - 70 * smooth(APRON_R * 0.55, APRON_R * 0.95, r)


def surface(x, z):
    return max(_apron_h(x, z), *(_peak_h(x, z, pk) for pk in PEAKS + SPIRES))


def _downhill(x, z, steps=40, step=140.0, hfn=surface):
    """A path down the surface from (x, z), for rivers of fire."""
    path = [(x, z)]
    for _ in range(steps):
        e = 30.0
        gx = (hfn(x + e, z) - hfn(x - e, z)) / (2 * e)
        gz = (hfn(x, z + e) - hfn(x, z - e)) / (2 * e)
        g = math.hypot(gx, gz)
        if g < 1e-3 or hfn(x, z) < 20:
            break
        x, z = x - gx / g * step, z - gz / g * step
        path.append((x, z))
    return path


def thangorodrim(M):
    b = A.Builder(1501)
    rng = random.Random(1501)

    def rock_mat(c, n):
        return "dark_rock" if n.y < 0.62 else "ash_rock"

    def shade(c, n):
        return (0.42 + 0.58 * max(n.y, 0) ** 1.1) * (0.9 + 0.25 * min(c.y / 3000, 1))

    # --- the apron of slag, and the three towers on it
    polar_field(b, 0, 0, [0, 700, 1400, 2100, 2800, 3500, 4200, 4900, 5600, 6200, 6700, 7150, APRON_R], 112,
                lambda r, a: _apron_h(r * math.cos(a), r * math.sin(a)), lambda c, n: "ash_rock" if n.y > 0.8 else "dark_rock",
                shade_fn=shade, centre_h=_apron_h(0, 0))
    for pk in PEAKS + SPIRES:
        px, pz, R, H, sd = pk
        big = R > 2000
        radii = [R * f for f in ((0, .016, .04, .072, .108, .152, .2, .256, .316, .38, .448, .52, .596, .676, .76, .848, .94, 1.18)
                                 if big else (0, .04, .1, .18, .28, .4, .54, .7, .86, 1.1))]
        polar_field(b, px, pz, radii, 104 if big else 48, lambda r, a, pk=pk: _peak_h(pk[0] + r * math.cos(a), pk[1] + r * math.sin(a), pk),
                    rock_mat, shade_fn=shade, centre_h=pk[3] * 0.97, skirt=None)
        # the crown: jagged spires of slag about the summit, the reek rising between them (the map adds the smoke)
        for q in range(14 if R > 2000 else 6):
            a = TAU * q / 14 + rng.uniform(-0.15, 0.15)
            rr = rng.uniform(40, 260) * R / 2500
            x, z = px + rr * math.cos(a), pz + rr * math.sin(a)
            spike(b, x, surface(x, z) - 30, z, rng.uniform(40, 95), rng.uniform(180, 520), "dark_rock", n=5,
                  lean=(rng.uniform(-60, 60), rng.uniform(-60, 60)), shade=0.55, a0=rng.random())
        for q in range(5):                                                  # glowing vents in the crown
            a = rng.random() * TAU
            x, z = px + 120 * math.cos(a), pz + 120 * math.sin(a)
            prism(b, ngon(x, z, rng.uniform(25, 45), 6, rng.random()), surface(x, z) - 20, surface(x, z) + 6, "lava_glow", 1.0)
        # buttress spurs and slag spikes along the ledges, and watch-posts upon them
        for lev in range(1, 6):
            for q in range(10 if R > 2000 else 4):
                a = TAU * (q + rng.random() * 0.6) / 10
                rr = R * (1 - (lev + 0.15) / 6.4)
                x, z = px + rr * math.cos(a), pz + rr * math.sin(a)
                y = surface(x, z)
                if rng.random() < 0.55:
                    spike(b, x, y - 20, z, rng.uniform(25, 60), rng.uniform(90, 260), "dark_rock", n=4,
                          lean=(math.cos(a) * 40, math.sin(a) * 40), shade=0.5, a0=a)
                elif rng.random() < 0.5:
                    tw = rng.uniform(28, 42)
                    tower(b, x, z, tw, y - 30, y + rng.uniform(110, 200), "dark_rock", n=6, taper=0.82, crown=(5, 14),
                          spikes=5, spike_mat="shadow_iron", shade=0.45, a0=a)
                    obox(b, (x + math.cos(a) * tw * 0.86, y + 60, z + math.sin(a) * tw * 0.86), (10, 20, 4),
                         "lava_glow", 1.0, yaw=-a + math.pi / 2)
                else:
                    prism(b, ngon(x, z, rng.uniform(30, 55), 6, rng.random()), y - 15, y + 5, "lava_glow", 1.0)

    # --- rivers of fire down the flanks and over the apron (the reek and fires of Thangorodrim, Silm ch. 13, 18)
    for (pk, angs) in zip(PEAKS, ([1.1, 2.1, 0.5], [1.9, 2.7], [1.2, 0.4])):
        px, pz, R, H, _ = pk
        for a in angs:
            x, z = px + R * 0.33 * math.cos(a), pz + R * 0.33 * math.sin(a)
            path = _downhill(x, z, steps=60, step=150.0)
            if len(path) > 4:
                drape_ribbon(b, path, lambda t: 70 * (1 - 0.6 * t) + 18, surface, "lava_glow", lift=8.0)

    # --- the gates of Angband: a bastion at the middle tower's southern foot
    gy = surface(0, GATE_Z + 40)
    top = gy + 900
    # the bastion's block, set back into the tower
    prism(b, [(-760, GATE_Z), (760, GATE_Z), (900, GATE_Z - 1100), (-900, GATE_Z - 1100)], FOUND, top, "dark_rock", 0.5,
          poly_top=[(-700, GATE_Z - 40), (700, GATE_Z - 40), (840, GATE_Z - 1100), (-840, GATE_Z - 1100)])
    # the arch: a vast pointed opening, its iron doors, the darkness beyond
    W, Hh = 420.0, 640.0
    arch = [(-W / 2, gy), (W / 2, gy), (W / 2, gy + Hh * 0.62), (W * 0.33, gy + Hh * 0.86), (0, gy + Hh),
            (-W * 0.33, gy + Hh * 0.86), (-W / 2, gy + Hh * 0.62)]
    frame = [(x * 1.22, gy + (y - gy) * 1.12) for (x, y) in arch]
    b.face([(x, y, GATE_Z + 6) for (x, y) in frame], "shadow_iron", 0.35, d=(0, 0, 1))
    b.face([(x, y, GATE_Z + 9) for (x, y) in arch], "dark_rock", 0.04, d=(0, 0, 1))
    for s in (-1, 1):                                                       # the two leaves, half open
        x0 = s * W * 0.04
        b.face([(x0, gy, GATE_Z + 10), (s * W * 0.47, gy, GATE_Z + 70), (s * W * 0.47, gy + Hh * 0.6, GATE_Z + 70),
                (x0, gy + Hh * 0.78, GATE_Z + 10)], "shadow_iron", 0.62, d=(0, 0, 1))
        for k in range(5):                                                  # their iron bands
            yk = gy + Hh * (0.1 + 0.13 * k)
            obox(b, (s * W * 0.26, yk, GATE_Z + 42), (W * 0.44, 14, 10), "shadow_iron", 0.9, yaw=-s * 0.15)
    obox(b, (0, gy + 3, GATE_Z + 4), (W * 0.9, 6, 30), "lava_glow", 0.8)       # firelight on the threshold
    for k in range(13):                                                     # spikes over the arch
        t = (k - 6) / 6
        x = t * W * 0.6
        y = gy + Hh * 1.12 * (1 - 0.35 * t * t) + 20
        spike(b, x, y, GATE_Z + 10, 16, 110 + 50 * (k % 2), "shadow_iron", n=4, lean=(t * 40, 30))
    # the great flanking towers and the battlements along the bastion
    for s in (-1, 1):
        x = s * 600
        tower(b, x, GATE_Z + 40, 190, FOUND, top + 520, "dark_rock", n=8, taper=0.76, crown=(16, 40), merlon=(26, 30),
              spikes=8, spike_mat="shadow_iron", shade=0.55, a0=0.2)
        pyramid(b, ngon(x, GATE_Z + 40, 120, 8, 0.2), top + 520, (x, top + 900, GATE_Z + 40), "shadow_iron", 0.6)
        for lv in range(6):                                                 # their lit slits
            for q in range(3):
                a = math.pi / 2 + (q - 1) * 0.45
                rr = 190 * (1 - 0.24 * (lv / 6)) + 2
                obox(b, (x + rr * math.cos(a), gy + 180 + lv * 170, GATE_Z + 40 + rr * math.sin(a)), (12, 34, 4),
                     "lava_glow", 1.0, yaw=-a + math.pi / 2)
    for k in range(22):                                                     # merlons on the bastion's lip
        x = -680 + 1360 * (k + 0.5) / 22
        obox(b, (x, top + 24, GATE_Z - 30), (34, 48, 26), "dark_rock", 0.55)
    for k in range(3):                                                      # towers on the bastion's top
        x = (k - 1) * 380
        tower(b, x, GATE_Z - 520, 95, top - 20, top + 360 + 80 * (k == 1), "dark_rock", n=6, taper=0.78, crown=(10, 26),
              spikes=6, spike_mat="shadow_iron", shade=0.5, a0=0.4)

    # --- the forecourt and the road out across Ard-galen, lined with iron spikes
    road = [(0.0, GATE_Z + 80)]
    for k in range(1, 46):
        z = GATE_Z + 80 + k * 190
        road.append((90 * math.sin(k * 0.21), z))
    road = [p for p in road if math.hypot(p[0], p[1] * 1.15) < APRON_R * 0.97]
    prism(b, [(-560, GATE_Z + 10), (560, GATE_Z + 10), (420, GATE_Z + 520), (-420, GATE_Z + 520)], gy - 40, gy + 6,
          "dark_rock", 0.42)
    drape_ribbon(b, road, lambda t: 150, surface, "dark_rock", lift=5.0, shade=0.38)
    for i, (x, z) in enumerate(road[2:], 2):
        if i % 2:
            continue
        for s in (-1, 1):
            xx = x + s * 110
            spike(b, xx, surface(xx, z) - 4, z, 9, rng.uniform(60, 95), "shadow_iron", n=4,
                  lean=(s * 18, -10), shade=0.6)
    for zt in (GATE_Z + 2600, GATE_Z + 4300):                               # gatehouses on the road
        x = 90 * math.sin(((zt - GATE_Z - 80) / 190) * 0.21)
        y = surface(x, zt)
        for s in (-1, 1):
            tower(b, x + s * 150, zt, 60, y - 30, y + 230, "dark_rock", n=6, taper=0.8, crown=(8, 20), merlon=(14, 14),
                  spikes=6, spike_mat="shadow_iron", shade=0.5)
        obox(b, (x, y + 170, zt), (240, 40, 50), "dark_rock", 0.5)

    # --- the outer wall between the towers' feet, with its towers
    wall = [(-6900, -1000), (-6100, 900), (-4600, 2300), (-2500, 3150), (-800, 3400),
            (800, 3400), (2500, 3150), (4600, 2300), (6100, 900), (6900, -1000)]
    for (x0, z0), (x1, z1) in zip(wall[:-1], wall[1:]):
        L = math.hypot(x1 - x0, z1 - z0)
        n = max(1, int(L / 220))
        yaw = math.atan2(-(z1 - z0), x1 - x0)
        for k in range(n):
            t0, t1 = k / n, (k + 1) / n
            xa, za = x0 + (x1 - x0) * (t0 + t1) / 2, z0 + (z1 - z0) * (t0 + t1) / 2
            y = surface(xa, za)
            obox(b, (xa, y + 30, za), (L / n + 6, 160, 46), "dark_rock", 0.48, yaw=yaw)
            obox(b, (xa, y + 122, za + 0), (L / n * 0.45, 26, 50), "dark_rock", 0.55, yaw=yaw)   # merlon rhythm
        y = surface(x1, z1)
        tower(b, x1, z1, 70, y - 40, y + 260, "dark_rock", n=6, taper=0.82, crown=(9, 22), merlon=(16, 16),
              spikes=6, spike_mat="shadow_iron", shade=0.5, a0=rng.random())
    # the wall's own gate on the road, where it crosses
    zx = 3400
    for s in (-1, 1):
        y = surface(s * 170, zx)
        tower(b, s * 170, zx, 80, y - 40, y + 330, "dark_rock", n=8, taper=0.8, crown=(10, 26), merlon=(18, 18),
              spikes=8, spike_mat="shadow_iron", shade=0.52)

    # --- forges beneath: chimneys and vents breaking through the slag (Angband 'a great fortress and armoury')
    placed = 0
    while placed < 46:
        r = rng.uniform(2200, APRON_R * 0.82)
        a = rng.random() * TAU
        x, z = r * math.cos(a), r * math.sin(a) / 1.15
        if abs(x) < 400 and z > GATE_Z - 200:
            continue                                                       # keep the road clear
        y = surface(x, z)
        if y > 900:
            continue
        rad = rng.uniform(22, 40)
        hgt = rng.uniform(120, 300)
        tube(b, (x, y - 20, z), (x, y + hgt, z), rad, rad * 0.8, 6, "dark_rock", 0.4)
        prism(b, ngon(x, z, rad * 0.75, 6), y + hgt - 4, y + hgt + 3, "lava_glow", 1.0)
        placed += 1
    for _ in range(120):                                                    # fire-pits and fissures in the slag
        r = rng.uniform(1500, APRON_R * 0.9)
        a = rng.random() * TAU
        x, z = r * math.cos(a), r * math.sin(a) / 1.15
        y = surface(x, z)
        if abs(x) < 300 and z > GATE_Z - 200:
            continue
        rr = rng.uniform(25, 90)
        prism(b, ngon(x, z, rr, 6, rng.random(), rz=rr * rng.uniform(0.4, 1.0)), y - 12, y + 3, "lava_glow", 1.0)
    # --- slag heaps, boulders and spikes: the rubble of the delving (Silm ch. 13: 'the slag and rubble')
    for _ in range(70):
        r = rng.uniform(1600, APRON_R * 0.92)
        a = rng.random() * TAU
        x, z = r * math.cos(a), r * math.sin(a) / 1.15
        y = surface(x, z)
        rr = rng.uniform(80, 220)
        pyramid(b, ngon(x, z, rr, 7, rng.random(), jitter=0.2, rng=rng), y - 20,
                (x + rng.uniform(-30, 30), y + rr * rng.uniform(0.6, 1.1), z + rng.uniform(-30, 30)), "dark_rock", 0.42)
    for _ in range(420):
        r = APRON_R * 0.95 * math.sqrt(rng.random())
        a = rng.random() * TAU
        x, z = r * math.cos(a), r * math.sin(a) / 1.15
        if abs(x) < 220 and z > GATE_Z - 200:
            continue
        y = surface(x, z)
        b.boulder((x, y - 8, z), rng.uniform(25, 110), "dark_rock" if rng.random() < 0.6 else "ash_rock",
                  rng.uniform(0.35, 0.65))
    for _ in range(260):
        r = APRON_R * 0.9 * math.sqrt(rng.random())
        a = rng.random() * TAU
        x, z = r * math.cos(a), r * math.sin(a) / 1.15
        if abs(x) < 220 and z > GATE_Z - 200:
            continue
        y = surface(x, z)
        spike(b, x, y - 10, z, rng.uniform(12, 30), rng.uniform(60, 180), "dark_rock", n=4,
              lean=(rng.uniform(-40, 40), rng.uniform(-40, 40)), shade=0.45, a0=rng.random())

    # darker low down, the lit summits catching the light
    b.dark_fn = lambda p: 0.82 + 0.3 * min(max(p.y / 3500, 0), 1)
    return b, [2 * APRON_R, 2 * APRON_R / 1.15], PEAKS[0][3]


CAT = [
    ("thangorodrim", thangorodrim, "dark", "volcano", "place/thangorodrim", None,
     "Silm ch. 3 'Of the Coming of the Elves', ch. 13 'Of the Return of the Noldor', ch. 18 'Of the Ruin of "
     "Beleriand': Thangorodrim, three towers reared by Morgoth above the gates of Angband from the slag and rubble of "
     "his delving, vast and dark, smoking, with sheer precipices; the highest hills of the world. Stepped, buttressed "
     "towers of slag above an apron of rubble with fire-pits and rivers of fire; the gates of Angband in a bastion at "
     "the middle tower's southern foot, with iron doors, flanking towers and spikes; a road across Ard-galen lined "
     "with iron spikes; a wall with towers between the towers' feet; forge chimneys, slag heaps, boulders and spikes "
     "(the hundreds of small pieces). Landform piece, drawn at the terrain's scale. Original design."),
]


if __name__ == "__main__":
    S.CAT = CAT
    S.main()
