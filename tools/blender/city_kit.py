"""The builder's yard for the atlas's cities: houses with windows, doors and chimneys, courts, halls, domes, towers with
corbelled crowns, buttressed walls, gate-houses, squares with fountains, banners, quays and gardens.

Every city piece draws on these, each with its own `Style` (its people's stone, roofs, window shape and habits), so the
towns of one people belong together and no house is a blank box. Forms are plain and larger than life (a storey is
5.5 m, a window 2 m wide): the pieces are seen from the air, a few pixels to the metre. Original designs.

Frames: a house's `f` has its street front at +w (the frame's Z) and runs along u (its X); y0 is the ground.
The panes' dark glass is the exact colour the map lights at dusk (settlements.js).
"""
import math

import make_map_free as F
from ao_bake import GLASS
from make_map_free import (Frame, GOLD, PAINT, SLATE, THATCH, TIMBER, WHITE, STONE, ROCKP, beam, circle, cone, cyl, ico, mul,  # noqa: F401
                           obox, prism, revolve, smooth)

DARK = (0.055, 0.045, 0.04)          # the dark inside a gate or a door
LAWN = (0.34, 0.52, 0.2)             # (leaf() deepens it to the map trees' greens)


class Style:
    """One people's way of building."""

    def __init__(self, wall_mat=WHITE, walls=((1.0, 0.95, 0.86),), roof_mat=SLATE, roofs=((0.7, 0.72, 0.8),),
                 trim=(1.0, 0.97, 0.9), win="arch", pitch=(36, 46), hip=0.3, chimney=0.5, dormer=0.3, storey=5.5,
                 win_w=2.0, win_h=3.4, gap=5.2, door=(0.3, 0.19, 0.11), frame=None, shutters=None, front=0.25, trim_mat=None,
                 over=0.9, string=True, glass=GLASS, finial=(0.75, 0.55, 0.2)):
        self.finial = finial
        self.glass = glass                                              # (a dead city's windows take another colour: never lit at dusk)
        self.wall_mat, self.walls, self.roof_mat, self.roofs, self.trim = wall_mat, walls, roof_mat, roofs, trim
        self.win, self.pitch, self.hip, self.chimney, self.dormer, self.storey = win, pitch, hip, chimney, dormer, storey
        self.win_w, self.win_h, self.gap, self.door, self.frame, self.shutters = win_w, win_h, gap, door, frame, shutters
        self.front, self.over, self.string = front, over, string        # front: share of houses with a gable to the street
        self.trim_mat = wall_mat if trim_mat is None else trim_mat


# ------------------------------------------------------------ openings
def pane(b, at, s, y, w, h, kind="arch", out=0.3, col=GLASS, mat=PAINT):
    """One window or door on a wall; `at(s, y, out)` gives a point of the wall `s` along it, `out` before it."""
    n = at(s, y, 1.0) - at(s, y, 0.0)
    hw = w / 2
    if kind == "arch":
        q = [at(s - hw, y, out), at(s + hw, y, out), at(s + hw, y + h * 0.66, out), at(s, y + h, out), at(s - hw, y + h * 0.66, out)]
    elif kind == "round":
        q = [at(s - hw, y, out), at(s + hw, y, out), at(s + hw, y + h * 0.6, out), at(s + hw * 0.6, y + h * 0.92, out),
             at(s - hw * 0.6, y + h * 0.92, out), at(s - hw, y + h * 0.6, out)]
    else:
        q = [at(s - hw, y, out), at(s + hw, y, out), at(s + hw, y + h, out), at(s - hw, y + h, out)]
    b.face(q, mat, col, d=n)


def side(f, k, W, D):
    """The wall `k` of a W x D house as at(s, y, out), and its length: 0 front (+w), 1 back, 2 right (+u), 3 left."""
    if k == 0:
        return (lambda s, y, o: f(s, y, D / 2 + o)), W
    if k == 1:
        return (lambda s, y, o: f(-s, y, -D / 2 - o)), W
    if k == 2:
        return (lambda s, y, o: f(W / 2 + o, y, -s)), D
    return (lambda s, y, o: f(-W / 2 - o, y, s)), D


def windows(b, at, L, y0, y1, S, door=False, every=1.0, skip_ground=False):
    """Rows of windows over a wall L long between y0 and y1, a door in the midst of the lowest row if asked."""
    rng = b.rng
    rows = max(1, int((y1 - y0 + 0.6) / S.storey))
    cols = max(1, int((L - 1.6) / S.gap))
    fh = (y1 - y0) / rows
    for r in range(rows):
        for c in range(cols):
            s = (c - (cols - 1) / 2) * (L - 1.0) / cols
            if r == 0 and door and c == cols // 2:
                pane(b, at, s, y0 - 0.4, S.win_w * 1.35, S.win_h * 1.25, S.win, 0.32, S.door)
                continue
            if (r == 0 and skip_ground) or rng.random() > every:
                continue
            y = y0 + r * fh + (fh - S.win_h) * 0.55
            if S.shutters:
                sc = rng.choice(S.shutters)
                for sg in (-1, 1):
                    pane(b, at, s + sg * S.win_w * 0.82, y, S.win_w * 0.55, S.win_h * 0.95, "square", 0.22, sc)
            pane(b, at, s, y, S.win_w, S.win_h, S.win, col=S.glass)


# ------------------------------------------------------------ houses
def walls4(b, f, W, D, y0, y1, mat, col):
    obox(b, f, -W / 2, W / 2, y0, y1, -D / 2, D / 2, mat, col, top=False)


def roof_gable(b, f, W, D, h, pitch, mat, col, wmat, wcol, over=0.9, along=True):
    """A gable roof, its ridge along u (`along`) or toward the street; returns the ridge's height."""
    if not along:
        g = Frame(*f(0, 0, 0), math.atan2(f.Z.x, f.Z.z) + math.pi / 2)
        return roof_gable(b, g, D, W, h, pitch, mat, col, wmat, wcol, over)
    t = math.tan(math.radians(pitch))
    ry, ey = h + D / 2 * t, h - over * t
    for s in (-1, 1):
        b.face([f(-W / 2 - over, ey, s * (D / 2 + over)), f(W / 2 + over, ey, s * (D / 2 + over)), f(W / 2 + over, ry, 0),
                f(-W / 2 - over, ry, 0)], mat, mul(col, 1.0 if s > 0 else 0.86), away=f(0, h - 3, 0))
    for s in (-1, 1):
        b.face([f(s * W / 2, h, -D / 2), f(s * W / 2, h, D / 2), f(s * W / 2, ry, 0)], wmat, wcol, away=f(0, h, 0))
    return ry


def roof_hip(b, f, W, D, h, pitch, mat, col, over=0.9):
    t = math.tan(math.radians(pitch))
    hw, hd = W / 2 + over, D / 2 + over
    ey = h - over * t
    ry = ey + min(hw, hd) * t
    ru, rw = max(hw - hd, 0.0), max(hd - hw, 0.0)
    c = [f(-hw, ey, -hd), f(hw, ey, -hd), f(hw, ey, hd), f(-hw, ey, hd)]
    r0, r1 = f(-ru, ry, -rw), f(ru, ry, rw)
    cen = f(0, ey - 2, 0)
    if ru >= rw:
        fs = [([c[0], c[1], r1, r0], 0.86), ([c[1], c[2], r1], 0.94), ([c[2], c[3], r0, r1], 1.0), ([c[3], c[0], r0], 0.9)]
    else:
        fs = [([c[0], c[1], r0], 0.86), ([c[1], c[2], r1, r0], 0.94), ([c[2], c[3], r1], 1.0), ([c[3], c[0], r0, r1], 0.9)]
    for q, k in fs:
        pts = [q[0]]
        for p in q[1:]:
            if (p - pts[-1]).length > 1e-3:
                pts.append(p)
        if (pts[-1] - pts[0]).length < 1e-3:
            pts.pop()
        if len(pts) > 2:
            b.face(pts, mat, mul(col, k), away=cen)
    return ry


def chimney(b, f, u, y, w, h, mat, col, r=1.0):
    obox(b, f, u - r, u + r, y, y + h, w - r, w + r, mat, col, top=False)
    b.face([f(u - r, y + h, w - r), f(u + r, y + h, w - r), f(u + r, y + h, w + r), f(u - r, y + h, w + r)], PAINT, (0.1, 0.09, 0.08), d=(0, 1, 0))


def dormer(b, f, u, y, D, h, pitch, S, wc, rc, w=3.2, back=False):
    """A dormer standing out of the street slope of a roof with its ridge along u (y: how far up the slope)."""
    t = math.tan(math.radians(pitch))
    sg = -1 if back else 1
    z = D / 2 - y / t
    y0 = h + y - 0.4
    hh, zf = 3.4, z + 0.4
    zb = max(0.4, z - (hh + w * 0.5) / t)
    yr = y0 + hh + w * 0.5
    zr = max(0.2, D / 2 - (yr - h) / t)
    b.face([f(u - w / 2, y0, sg * zf), f(u + w / 2, y0, sg * zf), f(u + w / 2, y0 + hh, sg * zf), f(u, yr, sg * zf), f(u - w / 2, y0 + hh, sg * zf)],
           S.wall_mat, wc, d=f(0, 0, sg) - f(0, 0, 0))
    pane(b, lambda s, yy, o: f(u + s, yy, sg * (zf + o)), 0, y0 + 0.5, w * 0.55, hh * 0.9, "square")
    for s in (-1, 1):
        b.face([f(u + s * (w / 2 + 0.4), y0 + hh - 0.4, sg * (zf + 0.4)), f(u, yr, sg * (zf + 0.4)), f(u, yr, sg * zr), f(u + s * (w / 2 + 0.4), y0 + hh - 0.4, sg * zb)],
               S.roof_mat, mul(rc, 1.0 if s > 0 else 0.88), d=f(s, 1.0, 0) - f(0, 0, 0))
        b.face([f(u + s * w / 2, y0, sg * zf), f(u + s * w / 2, y0 + hh, sg * zf), f(u + s * w / 2, y0 + hh, sg * zb)], S.wall_mat, mul(wc, 0.9),
               d=f(s, 0, 0) - f(0, 0, 0))


def framing(b, at, L, y0, y1, col, gable=0.0):
    """Timber framing on a plastered wall: posts, rails and a brace or two, as thin dark strips."""
    def strip(s0, a0, s1, a1, w=0.42):
        ds, dy = s1 - s0, a1 - a0
        n = math.hypot(ds, dy) or 1
        ox, oy = -dy / n * w, ds / n * w
        b.face([at(s0 + ox, a0 + oy, 0.16), at(s0 - ox, a0 - oy, 0.16), at(s1 - ox, a1 - oy, 0.16), at(s1 + ox, a1 + oy, 0.16)], PAINT, col,
               d=at(0, 0, 1) - at(0, 0, 0))
    k = max(1, round(L / 6.0))
    for i in range(k + 1):
        s = -L / 2 + 0.4 + (L - 0.8) * i / k
        strip(s, y0, s, y1)
    strip(-L / 2, y1 - 0.4, L / 2, y1 - 0.4)
    strip(-L / 2, y0, L / 2, y0)
    strip(-L / 2 + 0.4, y0, -L / 2 + 0.4 + (L - 0.8) / k, y1)
    if gable:
        strip(0, y1, 0, y1 + gable * 0.94)


def house(b, f, W, D, H, S, base=-5.0, wc=None, rc=None, gable_front=None, hipped=None, wins=(True, True, True, True), door=True,
          chim=None, dorm=None, every=1.0, pitch=None):
    """A house W along the street (u) and D deep, its walls H high, with its windows, door, roof, dormers and chimney."""
    rng = b.rng
    wc = mul(rng.choice(S.walls), rng.uniform(0.93, 1.03)) if wc is None else wc
    rc = mul(rng.choice(S.roofs), rng.uniform(0.88, 1.08)) if rc is None else rc
    hipped = rng.random() < S.hip if hipped is None else hipped
    gf = (rng.random() < S.front) if gable_front is None else gable_front
    pitch = rng.uniform(*S.pitch) if pitch is None else pitch
    walls4(b, f, W, D, base, H, S.wall_mat, wc)
    if hipped:
        ry = roof_hip(b, f, W, D, H, pitch * 0.9, S.roof_mat, rc, S.over)
    else:
        ry = roof_gable(b, f, W, D, H, pitch, S.roof_mat, rc, S.wall_mat, wc, S.over, along=not gf)
    for k in range(4):
        if not wins[k]:
            continue
        at, L = side(f, k, W, D)
        g = 0.0
        if not hipped and ((k >= 2) != gf):
            g = ry - H
        if S.frame is not None:
            framing(b, at, L, 0.6 if H < 8 else S.storey, H, S.frame, g)
        windows(b, at, L, 0.8, H, S, door=door and k == 0, every=every if k == 0 else every * 0.8)
        if g > 5.5:
            pane(b, at, 0, H + 0.8, S.win_w * 0.9, S.win_h * 0.85, S.win)
    if chim if chim is not None else rng.random() < S.chimney:
        if gf or D > W:
            chimney(b, f, rng.choice((-1, 1)) * W * 0.22, ry - (ry - H) * 0.75, rng.uniform(-0.3, 0.3) * D, (ry - H) * 0.75 + 2.6, S.wall_mat, mul(wc, 0.86))
        else:
            chimney(b, f, rng.choice((-1, 1)) * W * 0.3, ry - (ry - H) * 0.5, -D * 0.12, (ry - H) * 0.5 + 2.8, S.wall_mat, mul(wc, 0.86))
    if not hipped and not gf and D > 9 and W > 9 and (dorm if dorm is not None else rng.random() < S.dormer):
        n = 1 if W < 15 else 2
        for i in range(n):
            dormer(b, f, (i - (n - 1) / 2) * W * 0.46, 1.4, D, H, pitch, S, wc, rc)
    return ry


def wing_house(b, f, W, D, H, S, **kw):
    """An L-shaped house: a main range along the street and a gabled wing behind or before it."""
    rng = b.rng
    wc = mul(rng.choice(S.walls), rng.uniform(0.93, 1.03))
    rc = mul(rng.choice(S.roofs), rng.uniform(0.88, 1.08))
    house(b, Frame(*f(0, 0, D * 0.12), _yaw(f)), W, D * 0.62, H, S, wc=wc, rc=rc, hipped=False, gable_front=False, **kw)
    s = rng.choice((-1, 1))
    house(b, Frame(*f(s * W * 0.27, 0, -D * 0.16), _yaw(f)), W * 0.42, D * 0.72, H * 0.86, S, wc=wc, rc=rc, hipped=False, gable_front=True, door=False,
          chim=False)


def _yaw(f):
    return math.atan2(f.Z.x, f.Z.z)


def court_house(b, f, W, D, H, S, wing=9.0, garden=True, rc=None, wc=None, tower=False, fountain=False):
    """A great house of four ranges about a court with a tree or a fountain; a gate arch in the front range."""
    rng = b.rng
    wc = mul(rng.choice(S.walls), rng.uniform(0.95, 1.03)) if wc is None else wc
    rc = mul(rng.choice(S.roofs), rng.uniform(0.9, 1.05)) if rc is None else rc
    y = _yaw(f)
    p = sum(S.pitch) / 2 * 0.86
    for (u, w, L, yy) in ((0, D / 2 - wing / 2, W, 0.0), (0, -D / 2 + wing / 2, W, math.pi)):
        house(b, Frame(*f(u, 0, w), y + yy), L, wing, H, S, wc=wc, rc=rc, hipped=True, pitch=p, chim=yy > 0, door=False)
    for s in (-1, 1):
        house(b, Frame(*f(s * (W / 2 - wing / 2), 0, 0), y + s * math.pi / 2), D - 2 * wing + 1.5, wing, H * 0.92, S, wc=wc, rc=rc, hipped=False,
              gable_front=False, pitch=p, chim=False, door=False)
    pane(b, lambda s, yy, o: f(s, yy, D / 2 + o), 0, -0.4, 5.0, min(8.0, H * 0.7), "arch", 0.4, DARK)
    cw, cd = W / 2 - wing, D / 2 - wing
    b.face([f(-cw, 0.6, -cd), f(cw, 0.6, -cd), f(cw, 0.6, cd), f(-cw, 0.6, cd)], PAINT, LAWN if garden else (0.62, 0.57, 0.48), d=(0, 1, 0))
    c = f(0, 0, 0)
    if fountain:
        fountain_(b, c.x, c.y + 0.6, c.z, min(cw, cd) * 0.55, S)
    elif garden:
        F.tree(b, c.x, c.y + 0.6, c.z, H * 1.0, min(cw, cd) * 0.7, rng.choice(F.GREENS))
    if tower:
        q = f(-W / 2 + wing / 2, 0, -D / 2 + wing / 2)
        square_tower(b, Frame(q.x, q.y, q.z, y), wing * 1.05, H * 2.0, S, rc=rc, wc=wc)


# ------------------------------------------------------------ halls, domes, colonnades
def buttress(b, at, s, y0, y1, w=1.6, d=2.4, mat=WHITE, col=1.0):
    """A stepped buttress against a wall."""
    o = -0.2
    c = at(s, (y0 + y1) / 2, o - 1)
    for a, e, dd in ((y0, y0 + (y1 - y0) * 0.55, d), (y0 + (y1 - y0) * 0.55, y1, d * 0.55)):
        q = lambda ss, y, oo: at(s + ss * w / 2, y, oo)                                       # noqa: E731
        b.face([q(-1, a, dd), q(1, a, dd), q(1, e, dd), q(-1, e, dd)], mat, col, away=c)
        for sg in (-1, 1):
            b.face([q(sg, a, o), q(sg, a, dd), q(sg, e, dd), q(sg, e, o)], mat, mul(col, 0.94), away=c)
        b.face([q(-1, e, dd), q(1, e, dd), q(1, e + dd * 0.9, o), q(-1, e + dd * 0.9, o)], mat, mul(col, 1.04), d=(0, 1, 0))


def hall(b, f, W, D, H, S, aisle=0.0, pitch=None, wc=None, rc=None, lantern=False, bays=None, porch=True, base=-5.0, tall=True, trim=None):
    """A great hall, long in depth (w): buttressed bays with tall windows, a steep roof along it, side aisles if asked,
    a porch and a rose or lancets in the street gable, a lantern on the ridge."""
    trim = S.trim if trim is None else trim
    wc = mul(S.walls[0], 1.02) if wc is None else wc
    rc = S.roofs[0] if rc is None else rc
    pitch = pitch or S.pitch[1] + 4
    g = Frame(*f(0, 0, 0), _yaw(f))
    walls4(b, g, W, D, base, H, S.wall_mat, wc)
    ry = roof_gable(b, g, W, D, H, pitch, S.roof_mat, rc, S.wall_mat, wc, S.over, along=False)
    n = bays or max(3, int(D / 9))
    for k in (2, 3):
        at, L = side(g, k, W, D)
        for i in range(n):
            s = (i - (n - 1) / 2) * L / n
            if tall:
                pane(b, at, s, H * 0.42 if aisle else H * 0.2, 2.6, H * (0.45 if aisle else 0.62), "arch")
        if not aisle:
            for i in range(n + 1):
                buttress(b, at, (i - n / 2) * (L - 1.6) / n, base, H * 0.86, mat=S.wall_mat, col=mul(wc, 0.98))
        else:
            sg = 1 if k == 2 else -1
            y1, y2 = H * 0.36, H * 0.6
            u0, u1 = W / 2, W / 2 + aisle
            for q in ([(u1, base, -D / 2), (u1, base, D / 2), (u1, y1, D / 2), (u1, y1, -D / 2)],):
                b.face([g(sg * u, y, w) for u, y, w in q], S.wall_mat, wc, d=g(sg, 0, 0) - g(0, 0, 0))
            b.face([g(sg * (u1 + 0.8), y1 - 0.3, -D / 2), g(sg * (u1 + 0.8), y1 - 0.3, D / 2), g(sg * u0, y2, D / 2), g(sg * u0, y2, -D / 2)], S.roof_mat,
                   mul(rc, 0.95), d=(0, 1, 0))
            for e in (-1, 1):
                b.face([g(sg * u0, base, e * D / 2), g(sg * u1, base, e * D / 2), g(sg * u1, y1, e * D / 2), g(sg * u0, y2, e * D / 2)], S.wall_mat, wc,
                       d=g(0, 0, e) - g(0, 0, 0))
            at2 = (lambda s, y, o, sg=sg: g(sg * (u1 + o), y, -sg * s))
            for i in range(n):
                pane(b, at2, (i - (n - 1) / 2) * L / n, y1 * 0.25, 2.2, y1 * 0.6, "arch")
    for k in (0, 1):
        at, L = side(g, k, W, D)
        m = max(1, int(W / 7))
        for i in range(m):
            s = (i - (m - 1) / 2) * W / m * 0.8
            hh = H * 0.5 + (1 - abs(s) / (W / 2)) * (ry - H) * 0.35
            pane(b, at, s, H * 0.45, 2.4, hh, "arch")
    if porch:
        pw, ph = W * 0.42, H * 0.42
        p = Frame(*g(0, 0, D / 2 + 2.6), _yaw(f))
        walls4(b, p, pw, 6.0, base, ph, S.wall_mat, mul(wc, 1.02))
        roof_gable(b, p, pw, 6.0, ph, 48, S.roof_mat, rc, S.wall_mat, wc, 0.6, along=False)
        pane(b, lambda s, y, o: p(s, y, 3.0 + o), 0, -0.4, pw * 0.5, ph * 0.95, "arch", 0.35, DARK)
    if lantern:
        q = g(0, ry - 1.5, 0)
        lr = W * 0.13
        cyl(b, q.x, q.z, lr, q.y, q.y + lr * 2.6, 8, S.trim_mat, trim, top=False)
        spire(b, q.x, q.z, lr * 1.15, q.y + lr * 2.6, lr * 4.6, 8, S.roof_mat, rc)
    return ry


def dome(b, x, z, y0, r, h, S, n=16, drum=None, rib=None, mat=None, col=None, wc=None, lantern=True, wins=True, squash=1.0, base=None):
    """A round domed hall: a drum `h` high with tall windows and a cornice, a dome of `n` sides, a lantern on top."""
    wc = S.trim if wc is None else wc
    mat = S.roof_mat if mat is None else mat
    col = S.roofs[0] if col is None else col
    y1 = y0 + h
    prism(b, circle(x, z, r, n, math.pi / n), y0 - 5 if base is None else base, y1, S.wall_mat, wc, top=False)
    prism(b, circle(x, z, r * 1.06, n, math.pi / n), y1 - 1.0, y1 + 1.0, S.trim_mat, S.trim)
    if wins:
        a = math.cos(math.pi / n)
        for i in range(n):
            th = math.tau * i / n
            fr = Frame(x + r * a * math.sin(th), y0, z + r * a * math.cos(th), th)
            pane(b, lambda s, y, o: fr(s, y, o), 0, h * 0.24, min(3.0, r * 0.2), h * 0.56, "arch")
    prof = [(r * 0.98 * math.cos(t), y1 + 1.0 + r * 0.92 * squash * math.sin(t)) for t in [math.pi / 2 * k / 5 for k in range(6)]]
    prof[-1] = (r * 0.12, prof[-1][1])
    for i in range(n):
        a0, a1 = math.tau * (i + 0.5) / n, math.tau * (i + 1.5) / n
        k = 1.0 if (rib is None or i % 2 == 0) else rib
        for (r0, h0), (r1, h1) in zip(prof[:-1], prof[1:]):
            b.face([(x + r0 * math.sin(a0), h0, z + r0 * math.cos(a0)), (x + r0 * math.sin(a1), h0, z + r0 * math.cos(a1)),
                    (x + r1 * math.sin(a1), h1, z + r1 * math.cos(a1)), (x + r1 * math.sin(a0), h1, z + r1 * math.cos(a0))], mat, mul(col, k),
                   away=(x, y1 - r * 0.3, z))
    top = prof[-1][1]
    if lantern:
        lr = r * 0.17
        cyl(b, x, z, lr, top - 0.6, top + lr * 2.0, 8, S.trim_mat, S.trim, top=False)
        cone(b, x, z, lr * 1.3, top + lr * 2.0, top + lr * 5.0, 8, mat, mul(col, 1.05))
        top += lr * 5
    return top


def colonnade(b, f, L, H, n, mat=WHITE, col=(1.0, 0.97, 0.9), r=0.9, beam_h=1.6, deep=2.6, back=None, base=-3.0):
    """A row of `n` columns along u carrying a beam (a second, walled side at w = -deep if `back` is a colour)."""
    for i in range(n):
        p = f((i - (n - 1) / 2) * (L - 2 * r) / max(1, n - 1), 0, 0)
        cyl(b, p.x, p.z, r, p.y + base, p.y + H, 6, mat, col, top=False)
    obox(b, f, -L / 2, L / 2, H, H + beam_h, -deep if back is not None else -r * 1.2, r * 1.2, mat, col)


def statue(b, x, y, z, h, yaw=0.0, col=(0.82, 0.79, 0.72), mat=PAINT, plinth=0.5):
    """A standing king or captain on a plinth: robe, shoulders, head, a raised arm or a sword."""
    f = Frame(x, y, z, yaw)
    p = h * plinth
    obox(b, f, -h * 0.17, h * 0.17, -2, p, -h * 0.17, h * 0.17, mat, col)
    s = h - p
    prism(b, circle(x, z, s * 0.2, 6), y + p, y + p + s * 0.02, mat, col, top=False)
    c = f(0, 0, 0)
    revolve(b, x, y + p, z, [(s * 0.2, 0), (s * 0.12, s * 0.42), (s * 0.19, s * 0.7), (s * 0.06, s * 0.8)], 6, mat, col)
    ico(b, (c.x, y + p + s * 0.88, c.z), s * 0.085, mat, mul(col, 1.05), jitter=0.0)
    beam(b, f(s * 0.17, p + s * 0.68, 0), f(s * 0.24, p + s * 0.98, s * 0.12), s * 0.03, mat, col)


def fountain_(b, x, y, z, r, S=None, col=(0.9, 0.86, 0.78), mat=PAINT):
    """A round basin on two steps, a bowl on a stem in its midst, water in both."""
    prism(b, circle(x, z, r * 1.25, 10), y - 1, y + 0.5, mat, mul(col, 0.92))
    prism(b, circle(x, z, r, 10), y, y + 1.6, mat, col, top=False)
    b.face([(px, y + 1.65, pz) for px, pz in circle(x, z, r * 0.99, 10)], mat, col, d=(0, 1, 0))
    b.face([(px, y + 1.8, pz) for px, pz in circle(x, z, r * 0.84, 10)], PAINT, (0.3, 0.52, 0.66), d=(0, 1, 0))
    cyl(b, x, z, r * 0.12, y + 1, y + r * 0.8 + 1.4, 6, mat, col, top=False)
    revolve(b, x, y + r * 0.8 + 1.2, z, [(r * 0.1, 0), (r * 0.42, r * 0.22)], 8, mat, col)
    b.face([(px, y + r * 1.02 + 1.2, pz) for px, pz in circle(x, z, r * 0.4, 8)], PAINT, (0.42, 0.66, 0.8), d=(0, 1, 0))


# ------------------------------------------------------------ towers
def spire(b, x, z, r, y, h, n, mat, col, flare=0.24, finial=None):
    """A steep roof whose eaves kick outward (a witch's hat), with a gilt or iron finial."""
    pts = [(r * 1.1, y - r * 0.12), (r * 0.72, y + h * flare), (0.0, y + h)]
    P0, P1 = circle(x, z, pts[0][0], n, math.pi / n), circle(x, z, pts[1][0], n, math.pi / n)
    for i in range(n):
        j = (i + 1) % n
        k = 0.88 + 0.14 * math.cos(math.tau * i / n - 0.9)
        b.face([(P0[i][0], pts[0][1], P0[i][1]), (P0[j][0], pts[0][1], P0[j][1]), (P1[j][0], pts[1][1], P1[j][1]), (P1[i][0], pts[1][1], P1[i][1])], mat, mul(col, k),
               away=(x, y - h, z))
        b.face([(P1[i][0], pts[1][1], P1[i][1]), (P1[j][0], pts[1][1], P1[j][1]), (x, y + h, z)], mat, mul(col, k), away=(x, y - h, z))
    if finial is not None:
        cone(b, x, z, max(0.5, r * 0.07), y + h - max(1.2, r * 0.18), y + h * 1.16 + 1.2, 4, PAINT, finial)


def merlons(b, x, z, r, y, n, h, mat, col, thick=1.2):
    """Battlements round a tower top: one merlon in every other side of `n`."""
    for i in range(0, n, 2):
        a0, a1 = math.tau * i / n, math.tau * (i + 1) / n
        q = [(x + rr * math.sin(a), z + rr * math.cos(a)) for rr, a in ((r, a0), (r, a1), (r - thick, a1), (r - thick, a0))]
        prism(b, q, y, y + h, mat, col)


def round_tower(b, x, z, r, y0, h, S, roof=None, n=10, slits=3, wc=None, crown=1.22, batter=1.18, foot=None, top_h=None, roof_mat=None, floor=None):
    """A round tower: a battered foot, rings of slit windows, a corbelled crown with battlements, and a flared spire
    rising from within it when `roof` (a colour) is given."""
    wc = S.trim if wc is None else wc
    top = y0 + h
    foot = min(h * 0.22, r * 1.6) if foot is None else foot
    ph = math.pi / n
    prof = [(r * batter, y0 - 6), (r, y0 + foot), (r * 0.97, top - r * 0.5), (r * crown, top), (r * crown, top + r * 0.35)]
    for (r0, h0), (r1, h1) in zip(prof[:-1], prof[1:]):
        P0, P1 = circle(x, z, r0, n, ph), circle(x, z, r1, n, ph)
        for i in range(n):
            j = (i + 1) % n
            b.face([(P0[i][0], h0, P0[i][1]), (P0[j][0], h0, P0[j][1]), (P1[j][0], h1, P1[j][1]), (P1[i][0], h1, P1[i][1])], S.wall_mat, wc,
                   away=(x, (h0 + h1) / 2, z))
    ty = top + r * 0.35
    b.face([(px, ty, pz) for px, pz in circle(x, z, r * crown, n, ph)], S.wall_mat, mul(wc, 0.9), d=(0, 1, 0))
    if slits:
        a = math.cos(math.pi / n)
        for i in range(slits):
            for j in range(3):
                th = math.tau * (j / 3 + i * 0.17) + 0.4
                th = (round(th / (math.tau / n))) * math.tau / n
                yy = y0 + foot + (h - foot - r) * (i + 0.35) / slits
                fr = Frame(x + r * 0.985 * a * math.sin(th), yy, z + r * 0.985 * a * math.cos(th), th)
                pane(b, lambda s, y, o: fr(s, y, o), 0, 0, max(1.2, r * 0.2), max(3.0, r * 0.5), "arch", 0.35, S.glass)
    if roof is None:
        merlons(b, x, z, r * crown, ty, n * 2 if r > 9 else 12, max(2.2, r * 0.24), S.wall_mat, wc)
        return ty
    dh = r * 0.7
    cyl(b, x, z, r * 0.92, ty, ty + dh, n, S.wall_mat, wc, top=False)
    spire(b, x, z, r * 1.02, ty + dh, top_h or r * 2.9, n, S.roof_mat if roof_mat is None else roof_mat, roof, finial=S.finial)
    if r > 6:
        merlons(b, x, z, r * crown, ty, 16, r * 0.24, S.wall_mat, wc, thick=0.9)
    return ty + dh + (top_h or r * 2.9)


def square_tower(b, f, W, H, S, roof=True, rc=None, wc=None, crown=True, wins=True, base=-5.0, pitch=58, D=None):
    """A square tower with a corbelled head, windows in its sides, and a steep hipped roof or battlements."""
    rng = b.rng
    D = D or W
    wc = S.trim if wc is None else wc
    rc = rng.choice(S.roofs) if rc is None else rc
    y = _yaw(f)
    walls4(b, f, W, D, base, H, S.wall_mat, wc)
    top = H
    if crown:
        e = max(0.8, W * 0.08)
        obox(b, f, -W / 2 - e, W / 2 + e, H, H + W * 0.32, -D / 2 - e, D / 2 + e, S.wall_mat, mul(wc, 1.02), bottom=True)
        top = H + W * 0.32
    if wins:
        n = max(1, int(H / 11))
        for k in range(4):
            at, L = side(f, k, W, D)
            for i in range(n):
                m = max(1, int(L / 11))                                       # (a great keep has rows of windows, not greater ones)
                for j in range(m):
                    pane(b, at, (j - (m - 1) / 2) * L / m, H * (i + 0.45) / n, min(2.8, max(1.6, W * 0.16)), min(6.0, max(3.0, W * 0.34)), S.win, col=S.glass)
    if roof:
        return roof_hip(b, Frame(*f(0, 0, 0), y), W + (W * 0.1 if crown else 0), D + (W * 0.1 if crown else 0), top, pitch, S.roof_mat, rc, 0.6)
    e = W / 2 + max(0.8, W * 0.08)
    k = max(3, int(2 * e / 6.5))
    mw, mh = min(1.7, W * 0.1), min(3.2, W * 0.22)
    for s1 in range(4):
        g = Frame(*f(0, 0, 0), y + s1 * math.pi / 2)
        for i in range(k):
            u = (i - (k - 1) / 2) * (2 * e - 2 * mw) / (k - 1)
            obox(b, g, u - mw, u + mw, top, top + mh, e - 1.1, e, S.wall_mat, wc)
    return top


def banner(b, x, y, z, h, col, L=8.0, W=4.0, pole=(0.24, 0.2, 0.16), yaw=0.6, swallow=True):
    """A flagstaff with a streaming banner."""
    obox(b, Frame(x, y, z, 0), -0.3, 0.3, 0, h, -0.3, 0.3, PAINT, pole, top=False)
    dx, dz = math.sin(yaw), math.cos(yaw)
    p = lambda t, v, w=0.0: (x + dx * L * t + dz * w, y + h - 0.4 - v * W - t * W * 0.12, z + dz * L * t - dx * w)     # noqa: E731
    pts = [p(0, 0), p(0.5, 0.0, 0.7), p(1, 0.05), p(0.82, 0.5, 0.2), p(1, 0.95), p(0.5, 1.0, 0.7), p(0, 1)] if swallow else [p(0, 0), p(0.5, 0, 0.7), p(1, 0), p(1, 1), p(0.5, 1, 0.7), p(0, 1)]
    a, c = [pts[0], pts[1], pts[-2], pts[-1]], pts[1:-1]
    for q in (a, c):
        b.face(q, PAINT, col, d=(dz, 0, -dx))
        b.face(q, PAINT, mul(col, 0.8), d=(-dz, 0, dx))


def drape(b, at, s, y, w, h, col, out=0.5):
    """A long banner hung down a wall, its foot cut to a point."""
    q = [at(s - w / 2, y, out), at(s + w / 2, y, out), at(s + w / 2, y - h * 0.84, out), at(s, y - h, out), at(s - w / 2, y - h * 0.84, out)]
    b.face(q, PAINT, col, d=at(s, y, 1) - at(s, y, 0))


# ------------------------------------------------------------ walls and gates
def wall_run(b, p, q, y0, y1, thick, S, wc=None, merlon=7.0, mh=2.8, inner=None, base=None, slits=0.0, pier=0.0, batter=0.0, ends=True, string=True, ext=0.0):
    """A straight stretch of wall from p to q [(x, z)], its outer face on the left of the way (looking along it, the
    side of -n); battlements on the outer edge, a string course, piers every `pier` m, slits every `slits` m."""
    wc = S.trim if wc is None else wc
    L = math.hypot(q[0] - p[0], q[1] - p[1])
    if L < 0.5:
        return
    yaw = math.atan2(q[0] - p[0], q[1] - p[1])
    f = Frame((p[0] + q[0]) / 2, 0, (p[1] + q[1]) / 2, yaw - math.pi / 2)       # u runs against the way; +w faces outward
    base = y0 - 6 if base is None else base
    iy = y0 if inner is None else inner
    h2, t = L / 2 + ext, thick / 2                                             # (ext: past its ends, to close a bend)
    at = lambda s, y, o: f(s, y, t + o)                                         # noqa: E731
    yb = y0 + (y1 - y0) * 0.4
    if batter:
        b.face([f(-h2, base, t + batter), f(h2, base, t + batter), f(h2, yb, t), f(-h2, yb, t)], S.wall_mat, wc, d=f(0, 0, 1) - f(0, 0, 0))
        b.face([f(-h2, yb, t), f(h2, yb, t), f(h2, y1, t), f(-h2, y1, t)], S.wall_mat, wc, d=f(0, 0, 1) - f(0, 0, 0))
    else:
        b.face([f(-h2, base, t), f(h2, base, t), f(h2, y1, t), f(-h2, y1, t)], S.wall_mat, wc, d=f(0, 0, 1) - f(0, 0, 0))
    b.face([f(-h2, iy, -t), f(h2, iy, -t), f(h2, y1, -t), f(-h2, y1, -t)], S.wall_mat, mul(wc, 0.93), d=f(0, 0, -1) - f(0, 0, 0))
    b.face([f(-h2, y1, -t), f(h2, y1, -t), f(h2, y1, t), f(-h2, y1, t)], S.wall_mat, mul(wc, 0.88), d=(0, 1, 0))
    if ends:
        for s in (-1, 1):
            b.face([f(s * h2, base, -t), f(s * h2, base, t), f(s * h2, y1, t), f(s * h2, y1, -t)], S.wall_mat, mul(wc, 0.95), d=f(s, 0, 0) - f(0, 0, 0))
    if string:
        obox(b, f, -h2, h2, y1 - 1.5, y1 - 0.5, t, t + 0.6, S.wall_mat, mul(wc, 1.05), sides=(False, False, True, False), bottom=True)
    if merlon:
        k = max(1, round(L / merlon))
        for i in range(k):
            u = (i - (k - 1) / 2) * L / k
            obox(b, f, u - L / k * 0.29, u + L / k * 0.29, y1, y1 + mh, t - 1.1, t + 0.1, S.wall_mat, mul(wc, 1.02))
    if pier:
        k = max(1, round(L / pier))
        for i in range(k):
            buttress(b, at, (i - (k - 1) / 2) * L / k, base, y1 - 2.5, 2.2, 2.2, S.wall_mat, wc)
    if slits:
        k = max(1, round(L / slits))
        for i in range(k):
            pane(b, at, (i - (k - 1) / 2 + 0.25) * L / k, y0 + (y1 - y0) * 0.55, 1.1, 3.2, "arch", 0.3)


def ring_pts(cx, cz, r, a0, a1, n):
    """Points round a circle, angles from +Z toward +X; walking them from a0 to a1 keeps the outside on wall_run's outer side."""
    return [(cx + r * math.sin(a0 + (a1 - a0) * i / n), cz + r * math.cos(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


def gatehouse(b, f, W, H, S, depth=14.0, tower_r=None, roof=None, arch_w=None, wc=None, drapes=None, arch_h=None, n=10, door=None, base=None):
    """A gate-house facing +w: two round towers either side of a deep arch, a machicolated room over it with a row of
    windows and battlements, the doors standing dark within; banners hung on the towers if asked."""
    wc = S.trim if wc is None else wc
    r = tower_r or W * 0.24
    aw = arch_w or (W - 2 * r) * 0.62
    ah = arch_h or H * 0.56
    t = W / 2 - r
    y = _yaw(f)
    base = -6.0 if base is None else base
    # the arch: piers, a pointed head, the vault's dark within
    for s in (-1, 1):
        obox(b, f, s * aw / 2 if s > 0 else -t, t if s > 0 else -aw / 2, base, H, -depth / 2, depth / 2, S.wall_mat, wc, top=False)
    for w, s in ((depth / 2, 1), (-depth / 2, -1)):
        d = f(0, 0, s) - f(0, 0, 0)
        for sg in (-1, 1):
            b.face([f(sg * aw / 2, ah * 0.62, w), f(sg * aw * 0.32, ah * 0.86, w), f(0, ah, w), f(0, H, w), f(sg * aw / 2, H, w)], S.wall_mat, wc, d=d)
    b.face([f(-aw / 2, base, 0), f(aw / 2, base, 0), f(aw / 2, ah, 0), f(-aw / 2, ah, 0)], PAINT, door or DARK, d=f(0, 0, 1) - f(0, 0, 0))
    b.face([f(-aw / 2, base, 0), f(aw / 2, base, 0), f(aw / 2, ah, 0), f(-aw / 2, ah, 0)], PAINT, door or DARK, d=f(0, 0, -1) - f(0, 0, 0))
    for sg in (-1, 1):                                     # the vault's soffit, in shadow
        b.face([f(sg * aw / 2, ah * 0.62, -depth / 2), f(sg * aw / 2, ah * 0.62, depth / 2), f(0, ah, depth / 2), f(0, ah, -depth / 2)], S.wall_mat, mul(wc, 0.4), d=(-sg * 0.5, -1, 0))
    e = 1.2
    obox(b, f, -t, t, H, H + 6.5, -depth / 2 - e, depth / 2 + e, S.wall_mat, mul(wc, 1.02), bottom=True)
    k = max(2, int((2 * t - r) / 4.5))
    for sg in (1, -1):
        for i in range(k):
            pane(b, lambda s, yy, o: f(sg * s, yy, sg * (depth / 2 + e + o)), (i - (k - 1) / 2) * (2 * t - r * 1.4) / k, H + 1.6, 1.5, 3.4, "arch")
        for i in range(k):
            u = (i - (k - 1) / 2) * (2 * t - r) / k
            obox(b, f, u - 1.2, u + 1.2, H + 6.5, H + 9, *((depth / 2 + e - 1, depth / 2 + e) if sg > 0 else (-depth / 2 - e, -depth / 2 - e + 1)), S.wall_mat, wc)
    for s in (-1, 1):
        q = f(s * t, 0, depth * 0.18)
        round_tower(b, q.x, q.z, r, q.y, H + r * 0.9 + 5, S, roof=roof, n=n, wc=wc, slits=2)
        if drapes is not None:
            drape(b, lambda ss, yy, o: f(s * t + ss, yy, depth * 0.18 + r * 0.98 + o), 0, H * 0.95, r * 0.6, H * 0.5, drapes, 0.6)


# ------------------------------------------------------------ ground and streets
def pave(b, pts, width, y_fn, col=(0.62, 0.57, 0.48), mat=PAINT, lift=0.45, step=12.0):
    """A paved way along [(x, z)], its joints mitred so that it bends without gaps."""
    P = [pts[0]]
    for (ax, az), (bx, bz) in zip(pts[:-1], pts[1:]):
        n = max(1, int(math.hypot(bx - ax, bz - az) / step))
        P += [(ax + (bx - ax) * k / n, az + (bz - az) * k / n) for k in range(1, n + 1)]
    E = []
    for i, (x, z) in enumerate(P):
        a, c = P[max(0, i - 1)], P[min(len(P) - 1, i + 1)]
        L = math.hypot(c[0] - a[0], c[1] - a[1]) or 1
        nx, nz = -(c[1] - a[1]) / L * width / 2, (c[0] - a[0]) / L * width / 2
        E.append(((x + nx, z + nz), (x - nx, z - nz)))
    for i in range(len(P) - 1):
        q = [E[i][0], E[i + 1][0], E[i + 1][1], E[i][1]]
        b.face([(x, y_fn(x, z) + lift, z) for x, z in q], mat, mul(col, 0.95 + 0.1 * ((i * 7) % 3) / 2), d=(0, 1, 0))


def disc(b, x, y, z, r, col, n=16, mat=PAINT):
    b.face([(px, y, pz) for px, pz in circle(x, z, r, n)], mat, col, d=(0, 1, 0))


def stall(b, x, y, z, yaw, col, w=5.0):
    """A market stall: a striped awning on posts over a counter."""
    f = Frame(x, y, z, yaw)
    obox(b, f, -w / 2, w / 2, 0, 1.6, -0.6, 1.2, PAINT, (0.36, 0.24, 0.14))
    for i in range(4):
        u0, u1 = -w / 2 - 0.3 + (w + 0.6) * i / 4, -w / 2 - 0.3 + (w + 0.6) * (i + 1) / 4
        b.face([f(u0, 4.6, -1.8), f(u1, 4.6, -1.8), f(u1, 3.2, 2.2), f(u0, 3.2, 2.2)], PAINT, col if i % 2 else (0.92, 0.88, 0.78), d=(0, 1, 0))


def cypress(b, x, y, z, h, col=(0.24, 0.4, 0.2)):
    """A slim dark tree for avenues and gardens."""
    r = h * 0.14
    revolve(b, x, y, z, [(r * 0.5, 0), (r, h * 0.25), (r * 0.7, h * 0.65), (0.05, h)], 6, PAINT, col)


def green(b, x, y, z, h, r=None, col=None):
    """A small round tree of the towns' courts and gardens."""
    rng = b.rng
    F.tree(b, x, y, z, h, r or h * 0.36, col or rng.choice(F.GREENS))


class Plots:
    """Which ground is taken: oriented rectangles, tested before a house is set down."""

    def __init__(self):
        self.R = []

    def add(self, x, z, W, D, yaw):
        self.R.append((x, z, W / 2, D / 2, yaw, math.hypot(W, D) / 2))

    def free(self, x, z, W, D, yaw, gap=0.0):
        W, D = W / 2 + gap, D / 2 + gap
        r = math.hypot(W, D)
        cs = [(math.cos(yaw), -math.sin(yaw)), (math.sin(yaw), math.cos(yaw))]
        for (x2, z2, w2, d2, y2, r2) in self.R:
            dx, dz = x2 - x, z2 - z
            if dx * dx + dz * dz > (r + r2) ** 2:
                continue
            c2 = [(math.cos(y2), -math.sin(y2)), (math.sin(y2), math.cos(y2))]
            apart = False
            for ax in cs + c2:
                p = abs(dx * ax[0] + dz * ax[1])
                ra = W * abs(cs[0][0] * ax[0] + cs[0][1] * ax[1]) + D * abs(cs[1][0] * ax[0] + cs[1][1] * ax[1])
                rb = w2 * abs(c2[0][0] * ax[0] + c2[0][1] * ax[1]) + d2 * abs(c2[1][0] * ax[0] + c2[1][1] * ax[1])
                if p > ra + rb:
                    apart = True
                    break
            if not apart:
                return False
        return True

    def take(self, x, z, W, D, yaw, gap=0.0):
        if not self.free(x, z, W, D, yaw, gap):
            return False
        self.add(x, z, W, D, yaw)
        return True


def street(b, pts, S, plots, y_fn, width=9.0, W=(12, 20), D=(11, 15), H=(9, 16), sides=(1, -1), ok=None, gap=(0.0, 1.6), miss=0.05, paving=(0.62, 0.57, 0.48),
           build=None, lift=0.45, every=1.0, back_wins=True):
    """A street of houses standing shoulder to shoulder on both sides of the way (or one: `sides`), each fronting it.
    `ok(x, z)`: where a house may stand; `build(b, f, W, D, H, S)`: another builder than house()."""
    rng = b.rng
    if paving is not None:
        pave(b, pts, width, y_fn, paving, lift=lift)
    seg = []
    for (a, c) in zip(pts[:-1], pts[1:]):
        L = math.hypot(c[0] - a[0], c[1] - a[1])
        if L > 1e-6:
            seg.append((a, c, L))
    total = sum(s[2] for s in seg)

    def at(s):
        for a, c, L in seg:
            if s <= L:
                break
            s -= L
        t = min(1.0, s / L)
        return a[0] + (c[0] - a[0]) * t, a[1] + (c[1] - a[1]) * t, (c[0] - a[0]) / L, (c[1] - a[1]) / L
    count = 0
    for sg in sides:
        s = rng.uniform(0, 3)
        while s < total - W[0] * 0.5:
            w, d, h = rng.uniform(*W), rng.uniform(*D), rng.uniform(*H)
            x0, z0, tx, tz = at(s + w / 2)
            nx, nz = -tz * sg, tx * sg                                        # away from the street
            o = width / 2 + d / 2 + 0.4
            x, z = x0 + nx * o, z0 + nz * o
            yaw = math.atan2(-nx, -nz)                                        # the front faces the street
            s += w + rng.uniform(*gap)
            if rng.random() < miss or (ok is not None and not ok(x, z)):
                continue
            if not plots.take(x, z, w * 0.9, d * 0.8, yaw):
                s -= w * 0.75                                                 # (try again a little further on)
                continue
            f = Frame(x, y_fn(x, z), z, yaw)
            if build is not None:
                build(b, f, w, d, h, S)
            else:
                house(b, f, w, d, h, S, every=every, wins=(True, back_wins, True, True))
            count += 1
    return count


def arc(cx, cz, r, a0, a1, step=14.0):
    n = max(2, int(abs(a1 - a0) * r / step))
    return ring_pts(cx, cz, r, a0, a1, n)


def fan(b, S, plots, cx, cz, arcs, radials, r0, r1, y_fn, a0, a1, W=(13, 21), D=(11, 14), H=(8, 15), ok=None, width=8.0, rad_w=11.0,
        paving=(0.62, 0.57, 0.48), rad_paving=None, mat=PAINT, miss=0.06, build=None, lift=0.4):
    """A town laid out like a fan about (cx, cz): streets of houses along arcs, avenues along `radials` (angles) from
    r0 to r1 kept open between them."""
    for a in radials:
        p, q = F.P(a, r0, cx, cz), F.P(a, r1, cx, cz)
        pave(b, [p, q], rad_w, y_fn, rad_paving or mul(paving, 1.15), mat, lift + 0.12)
        plots.add((p[0] + q[0]) / 2, (p[1] + q[1]) / 2, rad_w + 1, r1 - r0, a)
    for r in arcs:
        pts = arc(cx, cz, r, a0, a1)
        pave(b, pts, width, y_fn, paving, mat, lift)
    for r in arcs:
        street(b, arc(cx, cz, r, a0, a1), S, plots, y_fn, width=width, W=W, D=D, H=H, ok=ok, miss=miss, paving=None, build=build)


def plate(b, pts, y, mat, col, skirt=None, skirt_col=None, cells=26.0, y_fn=None):
    """A city's paved ground: a convex outline [(x, z)] laid at y in cells (so the contact shading has corners to
    work with), a skirt hung from its edge."""
    n = len(pts)
    cx, cz = sum(p[0] for p in pts) / n, sum(p[1] for p in pts) / n
    R = max(math.hypot(x - cx, z - cz) for x, z in pts)
    k = max(2, int(R / cells))
    P = [[(cx + (x - cx) * j / k, cz + (z - cz) * j / k) for x, z in pts] for j in range(k + 1)]
    yf = y_fn or (lambda x, z: y)
    for j in range(k):
        for i in range(n):
            a, c = P[j][i], P[j][(i + 1) % n]
            e, g = P[j + 1][(i + 1) % n], P[j + 1][i]
            q = [a, c, e, g] if j else [a, e, g]
            b.face([(x, yf(x, z), z) for x, z in q], mat, mul(col, b.rng.uniform(0.94, 1.05)), d=(0, 1, 0))
    if skirt is not None:
        for i in range(n):
            a, c = P[k][i], P[k][(i + 1) % n]
            b.face([(a[0], yf(*a), a[1]), (c[0], yf(*c), c[1]), (c[0], skirt, c[1]), (a[0], skirt, a[1])], mat, skirt_col or mul(col, 0.8), away=(cx, y - 5, cz))


def wall_loop(b, pts, y_fn, h, thick, S, closed=False, tower_r=8.5, tower_h=None, roof=None, gates=(), wc=None, merlon=7.0, skip=(), slits=26.0, n=10, foot=6.0,
              alt=True, **kw):
    """Walls along [(x, z)] with a round tower on every corner (roofed on each other one if `alt`); `skip`: stretches
    left open; walk the points so that the outside lies on wall_run's outer side (clockwise seen from above, +X toward +Z reversed)."""
    m = len(pts) - (0 if closed else 1)
    for i in range(m):
        if i in skip:
            continue
        p, q = pts[i], pts[(i + 1) % len(pts)]
        y0 = min(y_fn(*p), y_fn(*q))
        wall_run(b, p, q, y0, max(y_fn(*p), y_fn(*q)) + h, thick, S, wc=wc, merlon=merlon, base=y0 - foot, slits=slits, ends=False, **kw)
    if tower_r:
        for i, (x, z) in enumerate(pts):
            rf = None if roof is None or (alt and i % 2) else (b.rng.choice(roof) if isinstance(roof, list) else roof)
            round_tower(b, x, z, tower_r, y_fn(x, z), tower_h or h * 1.6, S, roof=rf, n=n, wc=wc, slits=2)


def tall_ship(b, x, y, z, yaw, L, hull=(0.42, 0.27, 0.15), sail=(0.95, 0.92, 0.84), stripe=None, masts=2, furled=False, mat=PAINT):
    """A sea-going ship: a sheered hull with a stern-castle, two masts with bellied sails, pennants."""
    f = Frame(x, y, z, yaw)
    w = L * 0.13
    secs = [(-0.5, 0.62, 0.2), (-0.36, 0.95, 0.14), (0.0, 1.0, 0.09), (0.3, 0.72, 0.12), (0.5, 0.06, 0.24)]
    R = []
    for t, k, sh in secs:
        R.append([f(-w * k, L * sh, L * t), f(-w * k * 0.6, -L * 0.03, L * t * 0.94), f(w * k * 0.6, -L * 0.03, L * t * 0.94), f(w * k, L * sh, L * t)])
    for a, c in zip(R[:-1], R[1:]):
        for i in range(3):
            b.face([a[i], a[i + 1], c[i + 1], c[i]], mat, mul(hull, 0.9 + 0.1 * i), d=((a[i] + a[i + 1]) / 2 - f(0, L * 0.12, 0)))
        b.face([a[0] - Frame_up(L * 0.025), a[3] - Frame_up(L * 0.025), c[3] - Frame_up(L * 0.025), c[0] - Frame_up(L * 0.025)], mat, (0.6, 0.46, 0.3), d=(0, 1, 0))
        for s in (0, 3):                                                       # the inside of the bulwarks
            b.face([a[s], c[s], c[s] - Frame_up(L * 0.03), a[s] - Frame_up(L * 0.03)], mat, mul(hull, 0.7), d=f(1 if s == 0 else -1, 0, 0) - f(0, 0, 0))
    b.face(R[0], mat, hull, d=f(0, 0, -1) - f(0, 0, 0))
    # the stern-castle: planked like the hull, a rail about its deck, a lantern at the stern; the stem and stern posts sweep up
    obox(b, f, -w * 0.6, w * 0.6, L * 0.1, L * 0.205, -L * 0.46, -L * 0.31, mat, mul(hull, 0.95))
    b.face([f(s * w * 0.6, L * 0.206, L * t) for s, t in ((-1, -0.46), (1, -0.46), (1, -0.31), (-1, -0.31))], mat, (0.5, 0.37, 0.22), d=(0, 1, 0))
    for u0, u1, t0, t1 in ((-0.66, -0.56, -0.47, -0.3), (0.56, 0.66, -0.47, -0.3), (-0.66, 0.66, -0.475, -0.455), (-0.66, 0.66, -0.31, -0.295)):
        obox(b, f, w * u0, w * u1, L * 0.2, L * 0.235, L * t0, L * t1, mat, stripe or mul(hull, 0.7))
    obox(b, f, -L * 0.012, L * 0.012, L * 0.235, L * 0.275, -L * 0.47, -L * 0.446, mat, (0.98, 0.86, 0.5))
    for z0, y0, z1, y1 in ((0.47, 0.2, 0.56, 0.34), (0.56, 0.34, 0.545, 0.4), (-0.5, 0.19, -0.545, 0.31)):
        beam(b, f(0, L * y0, L * z0), f(0, L * y1, L * z1), L * 0.013, mat, mul(hull, 0.8))
    for i in range(masts):
        t = {1: (0.02,), 2: (-0.12, 0.2), 3: (0.02, 0.25, -0.22)}[masts][i]
        h = L * (0.86, 0.72, 0.64)[i]
        obox(b, f, -L * 0.01, L * 0.01, L * 0.06, h, L * t - L * 0.01, L * t + L * 0.01, mat, (0.36, 0.26, 0.17), top=False)
        sw = L * (0.25, 0.21, 0.17)[i]
        y0, y1 = L * 0.26, h * 0.9
        obox(b, f, -sw, sw, y1, y1 + L * 0.014, L * t - L * 0.008, L * t + L * 0.008, mat, (0.36, 0.26, 0.17))
        if furled:
            obox(b, f, -sw * 0.96, sw * 0.96, y1 - L * 0.03, y1, L * t - L * 0.014, L * t + L * 0.016, mat, mul(sail, 0.92))
        else:
            k = 4
            for j in range(k):
                v0, v1 = j / k, (j + 1) / k
                q = [f(s * sw * (1 - 0.06 * v), y1 + (y0 - y1) * v, L * (t + 0.02 + 0.085 * math.sin(math.pi * v))) for s, v in ((-1, v0), (1, v0), (1, v1), (-1, v1))]
                c = stripe if stripe is not None and j % 2 else sail
                b.face(q, mat, c, d=f(0, 0.2, 1) - f(0, 0, 0))
                b.face(q, mat, mul(c, 0.82), d=f(0, -0.2, -1) - f(0, 0, 0))
        banner(b, *f(0, h - L * 0.02, L * t), L * 0.07, stripe or (0.75, 0.2, 0.14), L=L * 0.12, W=L * 0.035, yaw=yaw + 0.2)


def Frame_up(k):
    return F.Vector((0, k, 0))


def crane(b, x, y, z, yaw, h=15.0, col=(0.42, 0.3, 0.19)):
    """A treadwheel crane on a quay."""
    f = Frame(x, y, z, yaw)
    obox(b, f, -2.6, 2.6, 0, h * 0.34, -2.6, 2.6, PAINT, col, top=False)
    roof_hip(b, Frame(*f(0, h * 0.34, 0), yaw), 5.4, 5.4, 0, 45, PAINT, (0.35, 0.22, 0.14), 0.3)
    beam(b, f(0, h * 0.3, 0), f(0, h, h * 0.55), 0.45, PAINT, col)
    beam(b, f(0, h, h * 0.55), f(0, h * 0.45, h * 0.55), 0.12, PAINT, (0.7, 0.62, 0.45))
    obox(b, f, -1.2, 1.2, h * 0.32, h * 0.46, h * 0.55 - 1.2, h * 0.55 + 1.2, PAINT, (0.62, 0.45, 0.26))


def cargo(b, x, y, z, n=6, r=5.0):
    """Barrels, bales and crates heaped on a quay."""
    rng = b.rng
    for _ in range(n):
        px, pz = x + rng.uniform(-r, r), z + rng.uniform(-r, r)
        if rng.random() < 0.5:
            cyl(b, px, pz, 0.9, y, y + 2.0, 6, PAINT, (0.5, 0.34, 0.2))
        else:
            s = rng.uniform(0.8, 1.5)
            obox(b, Frame(px, y, pz, rng.uniform(0, 3)), -s, s, 0, s * 1.6, -s, s, PAINT, rng.choice([(0.66, 0.5, 0.3), (0.72, 0.62, 0.42), (0.5, 0.3, 0.2)]))


def terraces(b, at, hill, ts, n, paint):
    """Round ground in rings: `at(t, a)` gives (x, z), the rings at each t of `ts` (from 0), `n` sides; paint(x, z, y, normal, t) -> (material, colour).
    A terraced hill needs its rings just at the terraces' edges: a square grid cuts them into spikes."""
    for t0, t1 in zip(ts[:-1], ts[1:]):
        for i in range(n):
            a0, a1 = math.tau * i / n, math.tau * (i + 1) / n
            q = [at(t0, a0), at(t0, a1), at(t1, a1), at(t1, a0)]
            if t0 == 0:
                q = [q[0], q[2], q[3]]
            P = [F.Vector((x, hill(x, z), z)) for x, z in q]
            nn = F.arch.newell(P)
            nn = nn / max(nn.length, 1e-9)
            nn = nn if nn.y >= 0 else -nn
            cx, cz = sum(p.x for p in P) / len(P), sum(p.z for p in P) / len(P)
            m, c = paint(cx, cz, sum(p.y for p in P) / len(P), nn, (t0 + t1) / 2)
            b.face(P, m, c, d=(0, 1, 0) if nn.y > 0.02 else (cx, 0, cz))


def gate_pts(w, h, kind, n=5):
    """Half-width `w`, height `h`: the outline of an opening from its left foot over the head to its right foot."""
    if kind == "cut":                                                          # the Dwarves': canted shoulders, a flat head
        return [(-w, 0), (-w, h * 0.72), (-w * 0.45, h), (w * 0.45, h), (w, h * 0.72), (w, 0)]
    s = h - w * 1.35                                                           # a pointed arch: two arcs meeting over the middle
    L = [(-w * math.cos(math.pi / 2 * (k / n) ** 0.9), s + w * 1.35 * math.sin(math.pi / 2 * k / n)) for k in range(n + 1)]
    return [(-w, 0)] + L + [(-x, y) for x, y in L[-2::-1]] + [(w, 0)]


def deep_gate(b, f, w, h, kind="arch", rings=3, step=2.6, depth=3.6, mat=STONE, col=(0.9, 0.84, 0.76), dark=DARK, glow=None):
    """A great gate in a wall whose face is at w = 0: `rings` jambs one within another, each stepping inward, the innermost open on darkness.
    `w`, `h`: the opening itself; the jambs stand out before the wall by `depth`."""
    R = [gate_pts(w + step * (rings - k), h + step * 1.15 * (rings - k), kind) for k in range(rings + 1)]
    Z = [0.25 + depth * (rings - k) / rings for k in range(rings + 1)]
    out = f(0, 0, 1) - f(0, 0, 0)
    for k in range(rings):
        a, c = R[k], R[k + 1]
        cc = mul(col, 1.06 if k % 2 == 0 else 0.86) if glow is None or k != rings - 1 else glow
        for i in range(len(a) - 1):
            b.face([f(*a[i], Z[k]), f(*a[i + 1], Z[k]), f(*c[i + 1], Z[k]), f(*c[i], Z[k])], mat if glow is None or k != rings - 1 else PAINT, cc, d=out)
            b.face([f(*c[i], Z[k]), f(*c[i + 1], Z[k]), f(*c[i + 1], Z[k + 1]), f(*c[i], Z[k + 1])], mat, mul(col, 0.62), to=f(0, h * 0.45, Z[k]))
    a = R[0]
    for i in range(len(a) - 1):                                                # the outermost jamb's own side
        b.face([f(*a[i], Z[0]), f(*a[i + 1], Z[0]), f(*a[i + 1], -0.6), f(*a[i], -0.6)], mat, mul(col, 0.95), away=f(0, h * 0.45, Z[0]))
    b.face([f(x, y, Z[-1]) for x, y in R[-1]], PAINT, dark, d=out)
