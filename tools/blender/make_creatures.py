"""Ardacarta creatures: beasts that wander the atlas (client/src/atlas/mumakil.js).

Run headless:
  "C:\\Program Files\\Blender Foundation\\Blender 5.3\\blender.exe" -b --factory-startup \\
      -P tools/blender/make_creatures.py -- --out client/src/assets/models/creatures --preview <dir>

The mûmak: worked out from the text only. Sam's Oliphaunt is "grey as a mouse, big as a house, nose like a snake",
with great tusks (TT IV-3, the rhyme); in Ithilien a beast "greater than a house", with "great tusks", its trunk
"like a huge serpent" (TT IV-4). No film, game or painting design is copied. Wild beasts of the South: no towers, no
harness.

Conventions (glTF side): real-world metres, +Y up, the head toward +Z, the feet at y = 0. The body is sculpted from
metaballs (one blended organic form), decimated to the board-game miniatures' faceted look, flat-shaded; the colour
is in the vertex colours (COLOR_0) over a white material. mumakil.js finds the legs, the trunk and the ears by where
they are (legs at x ±1.25, z +2.1 / -2.4 below the hip at y 3.3; the trunk in front of z 4.4; the ears out past
|x| 1.2), so keep the layout if you reshape the beast.
"""
import argparse
import math
import os
import sys

import bpy
import bmesh
from mathutils import Vector, noise


def B(x, y, z):
    """glTF axes (x, y up, z front) -> Blender axes (x, -z, y)."""
    return Vector((x, -z, y))


def clear():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)


def link(obj):
    bpy.context.scene.collection.objects.link(obj)
    return obj


def to_mesh(obj):
    """Apply an object's evaluated form (metaball, modifiers) as a plain mesh object."""
    dg = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(dg)
    me = bpy.data.meshes.new_from_object(ev)
    out = link(bpy.data.objects.new(obj.name + "_m", me))
    bpy.data.objects.remove(obj, do_unlink=True)
    return out


# ---------------------------------------------------------------- the body (metaballs)
def body():
    mb = bpy.data.metaballs.new("mumak")
    mb.resolution = 0.18
    mb.render_resolution = 0.18
    mb.threshold = 0.6
    obj = link(bpy.data.objects.new("mumak", mb))

    def ball(x, y, z, r, sx=1.0, sy=1.0, sz=1.0, stiff=2.0):
        e = mb.elements.new()
        e.type = "ELLIPSOID" if (sx, sy, sz) != (1.0, 1.0, 1.0) else "BALL"
        e.co = B(x, y, z)
        e.radius = r
        e.size_x, e.size_y, e.size_z = sx, sz, sy           # (Blender's y is the beast's z, its z the beast's y)
        e.stiffness = stiff
    # the barrel of the body, the high withers and the sloping back, the round rump
    ball(0, 3.8, -0.3, 2.3, 1.0, 0.95, 1.55)
    ball(0, 4.6, 0.9, 1.9, 1.0, 1.0, 1.1)
    ball(0, 4.3, -2.3, 1.85, 1.0, 1.0, 1.0)
    ball(0, 2.95, -0.2, 2.05, 0.95, 0.85, 1.5)               # the belly, hanging low
    # the head: domed brow, the cheeks, the base of the trunk
    ball(0, 4.9, 3.1, 1.35, 1.0, 1.15, 1.0)
    ball(0, 5.55, 3.25, 0.95)
    ball(0, 4.3, 3.6, 1.0, 1.05, 1.0, 1.0)
    # the legs: pillars, a little narrower at the knee, broad round feet (close-set balls: smooth, not knobbly)
    for x, z in ((-1.25, 2.1), (1.25, 2.1), (-1.2, -2.4), (1.2, -2.4)):
        for k in range(9):
            y = 0.35 + k * 0.38
            r = 0.9 - 0.12 * math.sin(min(1.0, y / 3.0) * math.pi) + (0.06 if y < 0.5 else 0.0)
            ball(x, y, z, r, stiff=3.0)
    return to_mesh(obj)



# ---------------------------------------------------------------- the horse (metaballs)
def horse_body():
    """A horse of the Mark: the Rohirrim's horses, "tall and clean-limbed" (TT III-2). Metres, glTF axes, head +Z."""
    mb = bpy.data.metaballs.new("horse")
    mb.resolution = 0.055
    mb.render_resolution = 0.055
    mb.threshold = 0.6
    obj = link(bpy.data.objects.new("horse", mb))

    def ball(x, y, z, r, sx=1.0, sy=1.0, sz=1.0, stiff=2.0):
        e = mb.elements.new()
        e.type = "ELLIPSOID" if (sx, sy, sz) != (1.0, 1.0, 1.0) else "BALL"
        e.co = B(x, y, z)
        e.radius = r
        e.size_x, e.size_y, e.size_z = sx, sz, sy
        e.stiffness = stiff
    ball(0, 1.32, 0.0, 0.42, 0.85, 0.95, 1.9)                # the barrel
    ball(0, 1.36, 0.62, 0.42, 0.9, 1.0, 1.0)                 # the chest and shoulders
    ball(0, 1.38, -0.62, 0.42, 0.92, 1.0, 1.0)               # the quarters
    # the neck, rising forward, and the long head, its muzzle down
    for k, (y, z, r) in enumerate(((1.55, 0.9, 0.3), (1.75, 1.08, 0.26), (1.95, 1.24, 0.22), (2.1, 1.36, 0.2))):
        ball(0, y, z, r, 0.8, 1.0, 1.0, stiff=2.5)
    for y, z, r in ((2.12, 1.48, 0.17), (2.0, 1.62, 0.15), (1.88, 1.76, 0.135), (1.8, 1.86, 0.13)):
        ball(0, y, z, r, 0.75, 1.0, 1.0, stiff=3.0)
    ball(0, 1.12, 0.1, 0.36, 0.8, 0.8, 1.6)                   # the belly, a little round
    ball(0, 1.62, -0.55, 0.3, 0.9, 0.8, 1.2)                  # the croup
    return to_mesh(obj)


HORSE_LEGS = ((-0.2, 0.68), (0.2, 0.68), (-0.2, -0.66), (0.2, -0.66))


def horse_legs(coat):
    """Slender legs: tubes from the body down, a knee forward (a hock back behind), the hooves."""
    out = []
    for k, (x, z) in enumerate(HORSE_LEGS):
        bend = 0.03 if z > 0 else -0.06
        leg = tube(f"leg{k}", [(x, 1.25, z), (x, 0.95, z - bend * 0.5), (x, 0.58, z + bend), (x, 0.25, z), (x, 0.04, z + 0.02)],
                   [0.16, 0.12, 0.085, 0.07, 0.085], sides=6)
        paint(leg, coat_col(coat), lambda p, k=k: k + 1)
        out.append(leg)
    return out

# ---------------------------------------------------------------- the parts not made of balls
def tube(name, path, radii, sides=7):
    """A tapering tube along `path` (glTF axes), closed at the tip."""
    bm = bmesh.new()
    rings = []
    for i, (p, r) in enumerate(zip(path, radii)):
        p = Vector(p)
        t = (Vector(path[min(i + 1, len(path) - 1)]) - Vector(path[max(i - 1, 0)])).normalized()
        a = Vector((1, 0, 0)) if abs(t.x) < 0.9 else Vector((0, 1, 0))
        nx = t.cross(a).normalized()
        ny = t.cross(nx).normalized()
        ring = [bm.verts.new(B(*(p + (nx * math.cos(k / sides * math.tau) + ny * math.sin(k / sides * math.tau)) * r)))
                for k in range(sides)]
        rings.append(ring)
    for r0, r1 in zip(rings[:-1], rings[1:]):
        for k in range(sides):
            bm.faces.new((r0[k], r0[(k + 1) % sides], r1[(k + 1) % sides], r1[k]))
    tip = bm.verts.new(B(*Vector(path[-1])) + (B(*Vector(path[-1])) - B(*Vector(path[-2]))).normalized() * radii[-1] * 0.8)
    for k in range(sides):
        bm.faces.new((rings[-1][k], rings[-1][(k + 1) % sides], tip))
    bm.faces.new(list(reversed(rings[0])))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return link(bpy.data.objects.new(name, me))


def ear(side):
    """A great fan of an ear: a flattened, cupped disc at the side of the head, hanging low."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=7, radius=1.0)
    for v in bm.verts:
        x, y, z = v.co                       # Blender axes, unit sphere
        # thin across (beast x), tall (beast y), deep (beast z); cupped: the middle pushed back toward the head
        bx, by, bz = x * 0.16, z * 1.55, -y * 1.25
        bx -= 0.12 * (1 - (by / 1.55) ** 2 - (bz / 1.25) ** 2)
        by -= 0.25 * max(0.0, -bz)          # (the back edge droops)
        v.co = B(side * (1.3 + bx * side), 4.5 + by * 0.68, 2.8 + bz * 0.7)
    me = bpy.data.meshes.new(f"ear{side}")
    bm.to_mesh(me)
    bm.free()
    return link(bpy.data.objects.new(f"ear{side}", me))


def sphere(name, c, r, seg=6):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=max(3, seg // 2 + 1), radius=r)
    for v in bm.verts:
        v.co = v.co + B(*c)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return link(bpy.data.objects.new(name, me))


def decimate(obj, ratio):
    m = obj.modifiers.new("dec", "DECIMATE")
    m.ratio = ratio
    return to_mesh(obj)


# ---------------------------------------------------------------- colour
HIDE = (0.43, 0.40, 0.355)          # "grey as a mouse", dusty, a little warm
HIDE_LO = (0.29, 0.27, 0.24)
IVORY = (0.91, 0.86, 0.76)
DARK = (0.09, 0.08, 0.07)
EAR_IN = (0.47, 0.40, 0.37)


# The part each face belongs to, kept in the vertex colour's alpha (part / 10) for mumakil.js's walk: 0 the body (and
# tusks, eyes, tail), 1-4 the legs (front-left, front-right, back-left, back-right), 5 the trunk, 6-7 the ears.
def leg_of(p):
    if p.y > 3.4 or abs(p.x) < 0.35:
        return 0
    for k, (x, z) in enumerate(((-1.25, 2.1), (1.25, 2.1), (-1.2, -2.4), (1.2, -2.4))):
        if (p.x - x) ** 2 + (p.z - z) ** 2 < 1.15 ** 2:
            return k + 1
    return 0


def paint(obj, fn, part=lambda p: 0):
    """Colour each face (flat: one colour per facet) by fn(centre in glTF axes, normal in glTF axes); its part in alpha."""
    me = obj.data
    ca = me.color_attributes.new("Col", "BYTE_COLOR", "CORNER")
    out = [0.0] * (len(me.loops) * 4)
    for poly in me.polygons:
        c, n = poly.center, poly.normal
        pc = Vector((c.x, c.z, -c.y))
        col = fn(pc, Vector((n.x, n.z, -n.y)))
        a = part(pc) / 10.0
        for li in range(poly.loop_start, poly.loop_start + poly.loop_total):
            out[li * 4:li * 4 + 4] = (*col, a)
    ca.data.foreach_set("color_srgb", out)          # (the colours here are sRGB, as picked by eye)
    for poly in me.polygons:
        poly.use_smooth = False


def hide_col(p, n):
    """The hide: darker low and underneath; mottled, the folds of the skin across the legs and trunk."""
    t = max(0.0, min(1.0, (p.y - 0.5) / 5.0))
    c = [HIDE_LO[i] + (HIDE[i] - HIDE_LO[i]) * t for i in range(3)]
    k = 1 + 0.10 * noise.noise(p * 0.9) + 0.05 * noise.noise(p * 3.1)
    if n.y < -0.35:
        k *= 0.78
    if p.y < 0.28:                                           # the broad toenails round the foot
        return IVORY if abs(n.y) < 0.6 else [v * 0.7 for v in c]
    return [min(1.0, v * k) for v in c]


def ear_col(p, n):
    c = hide_col(p, n)
    inner = (n.x * (1 if p.x < 0 else -1)) > 0.3            # the side facing the head
    return [c[i] * 0.55 + EAR_IN[i] * 0.45 for i in range(3)] if inner else c


# ---------------------------------------------------------------- the horse's colours and parts
COATS = {"bay": ((0.36, 0.2, 0.11), (0.08, 0.06, 0.05)), "grey": ((0.68, 0.67, 0.64), (0.35, 0.33, 0.31)),
         "chestnut": ((0.5, 0.27, 0.13), (0.45, 0.25, 0.13)), "black": ((0.12, 0.1, 0.09), (0.07, 0.06, 0.05))}


def horse_leg(p):
    if p.y > 1.0:
        return 0
    for k, (x, z) in enumerate(((-0.2, 0.68), (0.2, 0.68), (-0.2, -0.66), (0.2, -0.66))):
        if (p.x - x) ** 2 + (p.z - z) ** 2 < 0.2 ** 2:
            return k + 1
    return 0


def horse_part(p):
    """legs 1-4; 5 the neck and head (it nods as it walks)."""
    leg = horse_leg(p)
    if leg:
        return leg
    return 5 if p.z > 0.82 and p.y > 1.45 else 0


def coat_col(coat):
    body_c, points = COATS[coat]

    def f(p, n):
        if p.y < 0.1:
            return (0.12, 0.1, 0.08)                          # the hooves
        c = points if p.y < 0.55 else body_c                  # dark legs below the knee (the "points")
        k = 1 + 0.06 * noise.noise(p * 4.0)
        if n.y < -0.35:
            k *= 0.8
        return [min(1.0, v * k) for v in c]
    return f



def material(name):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (1, 1, 1, 1)
    try:
        mat.use_nodes = True
        bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        bsdf.inputs["Base Color"].default_value = (1, 1, 1, 1)
        bsdf.inputs["Roughness"].default_value = 0.92
        vc = mat.node_tree.nodes.new("ShaderNodeVertexColor")
        vc.layer_name = "Col"
        mat.node_tree.links.new(vc.outputs["Color"], bsdf.inputs["Base Color"])
    except Exception as e:                                    # (vertex colours still go out as COLOR_0)
        print("material nodes:", e)
    return mat


def finish(parts, name, out, preview, views):
    """Join the parts into one mesh with one white material, export `name`.glb, render previews."""
    mat = material(name)
    for o in parts:
        o.data.materials.clear()
        o.data.materials.append(mat)
    bpy.ops.object.select_all(action="DESELECT")
    for o in parts:
        o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    obj.name = name
    tris = sum(len(p.vertices) - 2 for p in obj.data.polygons)
    print(f"{name}: {len(obj.data.polygons)} faces, ~{tris} triangles")
    path = os.path.join(out, f"{name}.glb")
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    op = bpy.ops.export_scene.gltf
    avail = set(op.get_rna_type().properties.keys())
    want = {
        "filepath": path, "export_format": "GLB", "use_selection": True, "export_yup": True, "export_apply": True,
        "export_materials": "EXPORT", "export_normals": True, "export_texcoords": False, "export_tangents": False,
        "export_vertex_color": "ACTIVE", "export_colors": True, "export_all_vertex_colors": False,
        "export_extras": False, "export_cameras": False, "export_lights": False, "export_animations": False,
        "export_skins": False, "export_morph": False,
    }
    op(**{k: v for k, v in want.items() if k in avail})
    print("wrote", path, os.path.getsize(path), "bytes")
    if preview:
        os.makedirs(preview, exist_ok=True)
        scene = bpy.context.scene
        scene.render.engine = "BLENDER_WORKBENCH"
        scene.display.shading.light = "STUDIO"
        scene.display.shading.color_type = "VERTEX"
        scene.render.resolution_x, scene.render.resolution_y = 1200, 800
        cam = bpy.data.cameras.new("cam")
        co = link(bpy.data.objects.new("cam", cam))
        for i, (eye, look) in enumerate(views):
            co.location = B(*eye)
            d = B(*look) - B(*eye)
            co.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
            scene.camera = co
            scene.render.filepath = os.path.join(preview, f"{name}_{i}.png")
            bpy.ops.render.render(write_still=True)
        bpy.data.objects.remove(co, do_unlink=True)
    bpy.data.objects.remove(obj, do_unlink=True)


def make_mumak(out, preview):
    parts = []
    b = decimate(body(), 0.09)
    paint(b, hide_col, leg_of)
    parts.append(b)
    # the trunk "like a huge serpent" (TT IV-4): from the face down nearly to the ground, its tip curling forward
    tr = tube("trunk", [(0, 4.3, 3.95), (0, 3.55, 4.65), (0, 2.75, 5.0), (0, 1.95, 5.12), (0, 1.25, 5.18), (0, 0.7, 5.35),
                        (0, 0.48, 5.7), (0, 0.6, 6.0)], [0.72, 0.6, 0.5, 0.42, 0.36, 0.31, 0.27, 0.22], sides=8)
    paint(tr, hide_col, lambda p: 5)
    parts.append(tr)
    # the tail, thin, with a dark tuft
    tl = tube("tail", [(0, 4.5, -3.55), (0, 3.9, -3.95), (0, 3.1, -4.1), (0, 2.45, -4.05)], [0.2, 0.15, 0.11, 0.15], sides=5)
    paint(tl, lambda p, n: DARK if p.y < 2.8 else hide_col(p, n))
    parts.append(tl)
    for s in (-1, 1):
        e = ear(s)
        paint(e, ear_col, lambda p, s=s: 6 if s < 0 else 7)
        parts.append(e)
        # the tusks: from the lip, sweeping forward, a little out, and up at the tips
        t = tube(f"tusk{s}", [(s * 0.6, 3.8, 3.9), (s * 0.78, 3.05, 4.75), (s * 0.9, 2.75, 5.6), (s * 0.86, 2.95, 6.35),
                              (s * 0.72, 3.4, 6.8)], [0.3, 0.27, 0.22, 0.15, 0.07])
        paint(t, lambda p, n: [v * (0.9 + 0.1 * max(0.0, n.y)) for v in IVORY])
        parts.append(t)
        eye = sphere(f"eye{s}", (s * 0.98, 5.0, 3.55), 0.11)
        paint(eye, lambda p, n: DARK)
        parts.append(eye)
    finish(parts, "mumak", out, preview, (((13, 6, 12), (0, 2.8, 1.0)), ((-14, 4, 3), (0, 2.8, 1.0))))


def make_horse(coat, out, preview):
    parts = []
    b = decimate(horse_body(), 0.12)
    paint(b, coat_col(coat), horse_part)
    parts.append(b)
    parts.extend(horse_legs(coat))
    _, mane_c = COATS[coat]
    # the mane along the crest of the neck, and the forelock; the tail, long, hanging
    mane = tube("mane", [(0, 1.62, 0.78), (0, 1.86, 0.98), (0, 2.08, 1.17), (0, 2.27, 1.33)], [0.07, 0.08, 0.07, 0.05], sides=4)
    paint(mane, lambda p, n: mane_c, lambda p: 5)
    parts.append(mane)
    tail = tube("tail", [(0, 1.62, -0.8), (0, 1.45, -1.02), (0, 1.1, -1.15), (0, 0.7, -1.14)], [0.08, 0.1, 0.11, 0.07], sides=5)
    paint(tail, lambda p, n: mane_c)
    parts.append(tail)
    for s in (-1, 1):
        e = tube(f"ear{s}", [(s * 0.07, 2.2, 1.38), (s * 0.09, 2.36, 1.36)], [0.04, 0.015], sides=4)
        paint(e, coat_col(coat), lambda p: 5)
        parts.append(e)
    finish(parts, f"horse-{coat}", out, preview, (((4.6, 2.3, 4.2), (0, 1.15, 0.3)), ((-5.2, 1.6, 0.8), (0, 1.15, 0.3))))


# ---------------------------------------------------------------- the flyers (effects.js): wings along x, head +Z
# Built at a working scale (the dragon's wingspan 3.5) and scaled at the end: the dragon keeps it, the eagle and the
# fell beast go to a wingspan of about 1 (effects.js sizes each flock by its `span`). Parts in the colour's alpha:
# 0 the body, 1 the left wing, 2 the right wing (they beat about a hinge along z at |x| = the shoulder), 3 the tail
# (it sways).
def poly_mesh(name, pts, faces):
    bm = bmesh.new()
    vs = [bm.verts.new(B(*p)) for p in pts]
    for f in faces:
        bm.faces.new([vs[i] for i in f])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return link(bpy.data.objects.new(name, me))


def lerp3(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def scale_obj(o, k):
    for v in o.data.vertices:
        v.co = v.co * k


def wing_part(p):
    return 1 if p.x < 0 else 2


def bat_wing(side, S, E, W, tips, attach, name):
    """A membrane wing: the arm (shoulder S, elbow E, wrist W), fingers out to `tips`, the web between them scalloped
    in toward the wrist, its inner edge back to the flank at `attach`. Returns (membrane, bones)."""
    f = lambda q: (side * q[0], q[1], q[2])
    S, E, W, A = f(S), f(E), f(W), f(attach)
    T = [f(t) for t in tips]
    pts = [S, E, W] + T
    faces = []
    for i in range(len(T) - 1):                          # the web between fingers, its trailing edge scalloped
        m = lerp3(lerp3(T[i], T[i + 1], 0.5), W, 0.2)
        pts.append(m)
        mi = len(pts) - 1
        faces += [(2, 3 + i, mi), (2, mi, 3 + i + 1)]
    m = lerp3(lerp3(T[-1], A, 0.5), E, 0.22)              # the inner web, from the last finger back to the flank
    pts += [m, A]
    mi, ai = len(pts) - 2, len(pts) - 1
    faces += [(2, 3 + len(T) - 1, mi), (2, mi, 1), (1, mi, ai), (1, ai, 0)]
    web = poly_mesh(name, pts, faces)
    bones = [tube(name + "arm", [S, E, W], [0.035, 0.03, 0.022], sides=5)]
    for k, t in enumerate(T):                            # the fingers, a horned claw just past the web
        bones.append(tube(f"{name}f{k}", [W, lerp3(W, t, 0.55), lerp3(W, t, 1.05)], [0.018, 0.011, 0.004], sides=4))
    return web, bones


def spine_at(spine, radii, z):
    for i in range(len(spine) - 1):
        a, b = spine[i], spine[i + 1]
        if b[2] <= z <= a[2]:
            t = (a[2] - z) / max(a[2] - b[2], 1e-6)
            return a[1] + (b[1] - a[1]) * t, radii[i] + (radii[i + 1] - radii[i]) * t
    return spine[-1][1], radii[-1]


def make_smaug(out, preview):
    """Smaug (The Hobbit): "a vast red-golden dragon" (ch. 12), his belly crusted with gems and gold from long lying on
    his bed of treasure, but for a bare patch in the hollow of his left breast (ch. 12); his wings "like an immeasurable
    bat" (ch. 12, as he lay); horns, a long tail, spines down the back. Flying: legs tucked, the tail streaming."""
    RED, RED_LO, GOLD, HORN, WEB = (0.56, 0.15, 0.06), (0.36, 0.08, 0.04), (0.86, 0.66, 0.26), (0.78, 0.7, 0.55), (0.42, 0.1, 0.05)
    spine = [(0, 0.10, 1.13), (0, 0.12, 1.02), (0, 0.15, 0.9), (0, 0.13, 0.77), (0, 0.1, 0.6), (0, 0.08, 0.42), (0, 0.07, 0.2),
             (0, 0.07, -0.05), (0, 0.06, -0.3), (0, 0.05, -0.55), (0, 0.04, -0.85), (0, 0.03, -1.15), (0, 0.015, -1.45),
             (0, 0.0, -1.7), (0, -0.01, -1.9)]
    radii = [0.03, 0.06, 0.075, 0.06, 0.075, 0.12, 0.15, 0.15, 0.13, 0.1, 0.075, 0.055, 0.04, 0.025, 0.01]

    def body_col(p, n):
        k = 1 + 0.12 * noise.noise(p * 9.0)
        if n.y < -0.25 and abs(p.x) < 0.16 and -0.6 < p.z < 0.75:         # the jewelled belly
            if p.x > 0.03 and 0.22 < p.z < 0.36:
                return RED_LO                                              # (the bare patch: his left breast)
            g = 1 + 0.35 * max(0.0, noise.noise(p * 40.0))
            return [min(1.0, v * g) for v in GOLD]
        c = RED if n.y > -0.1 else RED_LO
        return [min(1.0, v * k) for v in c]
    tail = lambda p: 3 if p.z < -0.55 else 0
    parts = []
    b = tube("smaug", spine, radii, sides=8)
    paint(b, body_col, tail)
    parts.append(b)
    jaw = tube("jaw", [(0, 0.07, 0.86), (0, 0.065, 0.98), (0, 0.075, 1.1)], [0.05, 0.04, 0.025], sides=6)
    paint(jaw, body_col)
    parts.append(jaw)
    for s in (-1, 1):
        h = tube(f"horn{s}", [(s * 0.04, 0.18, 0.88), (s * 0.07, 0.22, 0.78), (s * 0.09, 0.25, 0.66)], [0.024, 0.015, 0.004], sides=5)
        paint(h, lambda p, n: HORN)
        parts.append(h)
        e = sphere(f"eye{s}", (s * 0.055, 0.155, 0.97), 0.016, seg=5)
        paint(e, lambda p, n: (1.0, 0.62, 0.12))
        parts.append(e)
        for leg, (pts_, rr) in enumerate((([(s * 0.1, 0.03, 0.32), (s * 0.14, -0.07, 0.28), (s * 0.12, -0.12, 0.4)], [0.045, 0.032, 0.018]),
                                          ([(s * 0.1, 0.02, -0.3), (s * 0.15, -0.08, -0.38), (s * 0.12, -0.11, -0.56)], [0.06, 0.042, 0.02]))):
            lg = tube(f"leg{s}{leg}", pts_, rr, sides=5)
            paint(lg, lambda p, n: RED_LO)
            parts.append(lg)
        web, bones = bat_wing(s, (0.11, 0.13, 0.3), (0.55, 0.26, 0.2), (0.98, 0.28, 0.12),
                              [(1.75, 0.2, -0.02), (1.58, 0.13, -0.42), (1.25, 0.08, -0.68), (0.82, 0.05, -0.66)], (0.12, 0.06, -0.5), f"w{s}")
        paint(web, lambda p, n: [v * (1 + 0.1 * noise.noise(p * 5.0)) for v in WEB], wing_part)
        parts.append(web)
        for bo in bones:
            paint(bo, lambda p, n: RED, wing_part)
            parts.append(bo)
    z = 0.78                                                   # the spines down the back, smaller toward the tail
    while z > -1.65:
        y, r = spine_at(spine, radii, z)
        hgt = 0.02 + 0.5 * r
        sp = tube(f"spine{z:.2f}", [(0, y + r * 0.85, z), (0, y + r + hgt, z - 0.06)], [0.25 * r + 0.008, 0.002], sides=4)
        paint(sp, lambda p, n: RED_LO, tail)
        parts.append(sp)
        z -= 0.14
    finish(parts, "smaug", out, preview, (((3.2, 2.6, 3.0), (0, 0, -0.2)), ((0.0, -3.2, 1.2), (0, 0, -0.2))))


def make_fellbeast(out, preview):
    """A fell beast of the Nazgûl (RotK V-6): "if bird, then greater than all other birds, and it was naked, and
    neither quill nor feather did it bear, and its vast pinions were as webs of hide between horned fingers"; with
    beak and claw. Its rider black-mantled (TT IV-8, RotK V-4). Long-necked, the claws hanging."""
    HIDE_, UNDER, WEB_, BLACK = (0.17, 0.16, 0.15), (0.25, 0.23, 0.21), (0.1, 0.095, 0.09), (0.04, 0.04, 0.05)
    spine = [(0, 0.12, 1.25), (0, 0.13, 1.12), (0, 0.14, 1.02), (0, 0.12, 0.9), (0, 0.1, 0.7), (0, 0.08, 0.5), (0, 0.06, 0.3),
             (0, 0.05, 0.05), (0, 0.04, -0.2), (0, 0.03, -0.45), (0, 0.02, -0.75), (0, 0.01, -1.0), (0, 0.0, -1.2)]
    radii = [0.008, 0.035, 0.06, 0.035, 0.04, 0.055, 0.1, 0.11, 0.08, 0.05, 0.03, 0.015, 0.006]
    col = lambda p, n: [v * (1 + 0.1 * noise.noise(p * 8.0)) for v in (UNDER if n.y < -0.3 else HIDE_)]
    tail = lambda p: 3 if p.z < -0.35 else 0
    parts = []
    b = tube("fell", spine, radii, sides=7)
    paint(b, col, tail)
    parts.append(b)
    beak = tube("beak", [(0, 0.1, 1.02), (0, 0.085, 1.14), (0, 0.07, 1.24)], [0.03, 0.018, 0.004], sides=5)
    paint(beak, lambda p, n: (0.3, 0.27, 0.22))
    parts.append(beak)
    crest = tube("crest", [(0, 0.17, 1.0), (0, 0.22, 0.9), (0, 0.25, 0.8)], [0.02, 0.012, 0.003], sides=4)
    paint(crest, lambda p, n: (0.3, 0.27, 0.22))
    parts.append(crest)
    for s in (-1, 1):
        web, bones = bat_wing(s, (0.09, 0.1, 0.28), (0.6, 0.24, 0.22), (1.05, 0.27, 0.1),
                              [(1.75, 0.15, -0.1), (1.45, 0.08, -0.55), (1.0, 0.04, -0.72)], (0.09, 0.04, -0.3), f"w{s}")
        paint(web, lambda p, n: WEB_, wing_part)
        parts.append(web)
        for bo in bones:
            paint(bo, lambda p, n: (0.3, 0.27, 0.22) if bo.name.endswith(("f0", "f1", "f2")) else HIDE_, wing_part)
            parts.append(bo)
        claw = tube(f"claw{s}", [(s * 0.07, 0.0, 0.0), (s * 0.09, -0.12, -0.05), (s * 0.08, -0.21, 0.03)], [0.04, 0.025, 0.008], sides=5)
        paint(claw, col)
        parts.append(claw)
    # the rider, black-mantled and hooded, low on the beast's back at the root of the neck
    cloak = tube("rider", [(0, 0.12, 0.24), (0, 0.24, 0.22), (0, 0.33, 0.2)], [0.075, 0.05, 0.03], sides=6)
    paint(cloak, lambda p, n: BLACK)
    parts.append(cloak)
    hood = sphere("hood", (0, 0.36, 0.21), 0.04, seg=6)
    paint(hood, lambda p, n: BLACK)
    parts.append(hood)
    for o in parts:
        scale_obj(o, 1 / 3.5)
    finish(parts, "fellbeast", out, preview, (((0.9, 0.7, 0.9), (0, 0, -0.05)), ((0.0, -0.9, 0.35), (0, 0, -0.05))))


def make_eagle(out, preview):
    """A Great Eagle of the Misty Mountains (The Hobbit ch. 6-7; Gwaihir the Windlord, LotR): a vast bird, brown, the
    head and nape gold-brown, the great primaries spread like fingers as it soars; a hooked yellow beak."""
    BROWN, DARK_, GOLDEN, BEAK = (0.34, 0.22, 0.11), (0.13, 0.1, 0.08), (0.66, 0.48, 0.22), (0.86, 0.68, 0.18)
    parts = []
    body_ = tube("eagle", [(0, 0.04, 0.5), (0, 0.03, 0.3), (0, 0.02, 0.05), (0, 0.0, -0.2), (0, -0.01, -0.38)],
                 [0.09, 0.15, 0.16, 0.12, 0.06], sides=8)
    paint(body_, lambda p, n: GOLDEN if p.z > 0.38 else [v * (1.12 if n.y < -0.3 else 1.0) for v in BROWN])
    parts.append(body_)
    head = sphere("head", (0, 0.06, 0.58), 0.105, seg=7)
    paint(head, lambda p, n: GOLDEN)
    parts.append(head)
    beak = tube("beak", [(0, 0.05, 0.66), (0, 0.03, 0.75), (0, -0.03, 0.78)], [0.045, 0.028, 0.006], sides=5)
    paint(beak, lambda p, n: BEAK)
    parts.append(beak)
    th = 0.012                                                    # the tail: a spread fan, a thin slab
    fan = [(-0.08, -0.35), (-0.24, -0.86), (0.0, -0.92), (0.24, -0.86), (0.08, -0.35)]
    pts = [(x, -0.01 + th, z) for x, z in fan] + [(x, -0.01 - th, z) for x, z in fan]
    nf = len(fan)
    faces = [tuple(range(nf)), tuple(reversed(range(nf, 2 * nf)))] + [(i, (i + 1) % nf, nf + (i + 1) % nf, nf + i) for i in range(nf)]
    tl = poly_mesh("tail", pts, faces)
    paint(tl, lambda p, n: DARK_ if p.z < -0.74 else BROWN, lambda p: 3)
    parts.append(tl)
    for s in (-1, 1):
        # the arm of the wing: a cambered slab, broad, out to where the primaries spread
        st = [(0.10, 0.28, -0.25), (0.45, 0.33, -0.4), (0.8, 0.29, -0.42), (1.1, 0.19, -0.35), (1.3, 0.08, -0.27)]
        pts, faces = [], []
        for i, (x, zl, zt) in enumerate(st):
            u = i / (len(st) - 1)
            y, t = 0.03 + 0.05 * u, 0.05 - 0.035 * u
            zm = zl * 0.6 + zt * 0.4
            pts += [(s * x, y, zl), (s * x, y + t, zm), (s * x, y, zt), (s * x, y - t * 0.4, zm)]
        for i in range(len(st) - 1):
            a0, a1 = 4 * i, 4 * (i + 1)
            for k in range(4):
                faces.append((a0 + k, a1 + k, a1 + (k + 1) % 4, a0 + (k + 1) % 4))
        faces += [(0, 1, 2, 3), (4 * len(st) - 1, 4 * len(st) - 2, 4 * len(st) - 3, 4 * len(st) - 4)]
        w = poly_mesh(f"wing{s}", pts, faces)
        paint(w, lambda p, n: DARK_ if (p.z < -0.3 and abs(p.x) > 0.3) else [v * (1.1 if n.y < -0.3 else 1.0) for v in BROWN], wing_part)
        parts.append(w)
        # the primaries: five long feathers fanned from the wing's end like fingers
        bases = [0.06, 0.0, -0.08, -0.16, -0.23]
        tips = [(1.74, 0.03), (1.77, -0.07), (1.73, -0.16), (1.64, -0.24), (1.52, -0.3)]
        for k, (zb, (tx, tz)) in enumerate(zip(bases, tips)):
            wb, wt = 0.035, 0.016
            y0, y1 = 0.08, 0.12 - 0.01 * k
            fq = poly_mesh(f"prim{s}{k}", [(s * 1.27, y0, zb + wb), (s * tx, y1, tz + wt), (s * tx, y1, tz - wt), (s * 1.27, y0, zb - wb)],
                           [(0, 1, 2, 3)])
            paint(fq, lambda p, n: DARK_, wing_part)
            parts.append(fq)
    for o in parts:
        scale_obj(o, 1 / 3.5)
    finish(parts, "eagle", out, preview, (((0.9, 0.7, 0.9), (0, 0, -0.05)), ((0.0, -0.9, 0.35), (0, 0, -0.05))))


# ---------------------------------------------------------------- the ships (effects.js FLEETS): keel along z, bow +Z
# A loft of U-shaped sections (gunwale, bilge, keel); a deck; a mast with a yard and a billowing square sail. About
# 1.1 long (effects.js sizes each fleet by its `span`). No part ids: the whole ship rolls together.
def hull(name, stations, ribs=7):
    """stations: (z, half-width, depth below the waterline, gunwale height). A closed, faceted hull with a deck."""
    bm = bmesh.new()
    rings = []
    for z, w, d, h in stations:
        ring = []
        for k in range(ribs):                                # port gunwale -> keel -> starboard gunwale
            a = math.pi * k / (ribs - 1)
            x = -w * math.cos(a)
            y = h - (h + d) * math.sin(a) ** 0.8
            ring.append(bm.verts.new(B(x, y, z)))
        rings.append(ring)
    for r0, r1 in zip(rings[:-1], rings[1:]):
        for k in range(ribs - 1):
            bm.faces.new((r0[k], r0[k + 1], r1[k + 1], r1[k]))
    for r0, r1 in zip(rings[:-1], rings[1:]):                # the deck
        bm.faces.new((r0[-1], r1[-1], r1[0], r0[0]))
    bm.faces.new(rings[0])                                   # stern transom
    bm.faces.new(list(reversed(rings[-1])))                  # (the bow: closed small)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    return link(bpy.data.objects.new(name, me))


def sail(name, x0, x1, y0, y1, z, belly, nu=5, nv=4):
    """A square sail, billowing forward (+z) in the middle."""
    pts, faces = [], []
    for j in range(nv + 1):
        v = j / nv
        for i in range(nu + 1):
            u = i / nu
            bz = belly * math.sin(u * math.pi) * math.sin(v * math.pi * 0.9 + 0.1)
            pts.append((x0 + (x1 - x0) * u, y0 + (y1 - y0) * v, z + bz))
    for j in range(nv):
        for i in range(nu):
            k = j * (nu + 1) + i
            faces.append((k, k + 1, k + nu + 2, k + nu + 1))
    return poly_mesh(name, pts, faces)


SHIPS = {
    # hull colour, deck colour, sail colour, trim; length scale; sheer (bow, stern rise); a swan prow?
    "elven": dict(hull=(0.93, 0.92, 0.88), deck=(0.78, 0.74, 0.66), sail=(0.97, 0.96, 0.92), trim=(0.62, 0.7, 0.78),
                  bow=0.34, stern=0.22, swan=True, mast=0.95),
    "ship": dict(hull=(0.33, 0.22, 0.14), deck=(0.5, 0.38, 0.25), sail=(0.9, 0.86, 0.76), trim=(0.2, 0.22, 0.3),
                 bow=0.2, stern=0.26, swan=False, mast=0.82),
    "corsair": dict(hull=(0.16, 0.12, 0.1), deck=(0.3, 0.22, 0.15), sail=(0.07, 0.065, 0.065), trim=(0.45, 0.12, 0.08),
                    bow=0.24, stern=0.2, swan=False, mast=0.86, oars=True),
    "boat": dict(hull=(0.42, 0.29, 0.17), deck=(0.55, 0.42, 0.27), sail=(0.85, 0.78, 0.62), trim=(0.3, 0.2, 0.12),
                 bow=0.1, stern=0.08, swan=False, mast=0.36, small=True),
}


def make_ship(kind, out, preview):
    """The ships of the text: the Elves' white ships at the Grey Havens (FR I-2, RotK VI-9), swan-prowed as the Teleri's
    were (Silm ch. 5); Gondor's ships at Pelargir and Dol Amroth (RotK V-9); the Corsairs of Umbar with their black
    sails (RotK V-9: "the black fleet"), oared; the Lake-men's boats on the Long Lake (Hobbit ch. 10)."""
    S = SHIPS[kind]
    L = 0.36 if S.get("small") else 0.55
    W = 0.12 if S.get("small") else 0.13
    st = []
    n = 9
    for i in range(n):
        t = i / (n - 1)                                       # 0 stern .. 1 bow
        z = -L + 2 * L * t
        w = W * (math.sin(math.pi * (0.06 + 0.88 * t)) ** 0.75) * (0.75 if t > 0.5 else 1.0) ** (t > 0.5) + 0.004
        d = 0.08 * (0.4 + 0.6 * math.sin(math.pi * t))
        h = 0.07 + S["bow"] * max(0.0, t - 0.75) ** 2 * 16 + S["stern"] * max(0.0, 0.25 - t) ** 2 * 16
        st.append((z, w, d, h))
    parts = []
    hl = hull(f"hull_{kind}", st)
    deck_c, hull_c, trim_c = S["deck"], S["hull"], S["trim"]
    paint(hl, lambda p, nn: deck_c if nn.y > 0.85 else (trim_c if p.y > 0.04 and abs(nn.y) < 0.7 and p.y < 0.075 else hull_c))
    parts.append(hl)
    mh = S["mast"]
    mz = 0.02 if not S.get("small") else 0.04
    m = tube(f"mast_{kind}", [(0, 0.06, mz), (0, 0.06 + mh, mz)], [0.014, 0.008], sides=5)
    paint(m, lambda p, nn: (0.25, 0.18, 0.12))
    parts.append(m)
    sw = 0.3 if not S.get("small") else 0.17
    yard = tube(f"yard_{kind}", [(-sw * 1.05, 0.06 + mh * 0.93, mz + 0.01), (sw * 1.05, 0.06 + mh * 0.93, mz + 0.01)], [0.008, 0.008], sides=4)
    paint(yard, lambda p, nn: (0.25, 0.18, 0.12))
    parts.append(yard)
    sl = sail(f"sail_{kind}", -sw, sw, 0.06 + mh * 0.3, 0.06 + mh * 0.92, mz + 0.02, 0.07 if not S.get("small") else 0.04)
    sail_c = S["sail"]
    paint(sl, lambda p, nn: sail_c)
    parts.append(sl)
    if S["swan"]:
        # the swan prow: a long white neck curving up from the stem, the head and a golden bill (the Teleri's ships)
        neck = tube("swan", [(0, st[-1][3] - 0.02, L - 0.02), (0, st[-1][3] + 0.08, L + 0.06), (0, st[-1][3] + 0.2, L + 0.06),
                             (0, st[-1][3] + 0.27, L + 0.0), (0, st[-1][3] + 0.28, L + 0.07)], [0.035, 0.03, 0.024, 0.026, 0.012], sides=6)
        paint(neck, lambda p, nn: (0.97, 0.97, 0.95) if p.z < L + 0.055 or p.y < st[-1][3] + 0.26 else (0.86, 0.66, 0.2))
        parts.append(neck)
        # and a raised curving stern
        tail = tube("swantail", [(0, st[0][3] - 0.02, -L + 0.02), (0, st[0][3] + 0.08, -L - 0.03), (0, st[0][3] + 0.13, -L + 0.02)],
                    [0.03, 0.022, 0.01], sides=5)
        paint(tail, lambda p, nn: (0.95, 0.95, 0.93))
        parts.append(tail)
    if S.get("oars"):
        for side in (-1, 1):                                  # a bank of oars along each side
            for k in range(6):
                z = -L * 0.55 + k * L * 0.2
                o = tube(f"oar{side}{k}", [(side * W * 0.9, 0.06, z), (side * (W + 0.17), -0.02, z - 0.02)], [0.006, 0.006], sides=3)
                paint(o, lambda p, nn: (0.35, 0.26, 0.16))
                parts.append(o)
    if not S.get("small"):
        # a banner at the masthead (the trim colour)
        fl = poly_mesh(f"flag_{kind}", [(0, 0.06 + mh, mz), (0, 0.06 + mh + 0.05, mz - 0.12), (0, 0.06 + mh - 0.04, mz - 0.1)], [(0, 1, 2)])
        paint(fl, lambda p, nn: trim_c)
        parts.append(fl)
    finish(parts, f"ship-{kind}", out, preview, (((1.3, 0.9, 1.4), (0, 0.3, 0)), ((-1.6, 0.6, -0.4), (0, 0.3, 0))))


# ---------------------------------------------------------------- sheep (the Shire's farms)
def make_sheep(out, preview):
    """A sheep of the Shire's farms ("a well-ordered and well-farmed countryside", LotR Prologue): a round fleece of
    lumps, a dark face and dark legs. Metres, head +Z, feet at 0. Parts as the horse's: legs 1-4, 5 the head."""
    mb = bpy.data.metaballs.new("sheep")
    mb.resolution = 0.04
    mb.render_resolution = 0.04
    mb.threshold = 0.6
    obj = link(bpy.data.objects.new("sheep", mb))

    def ball(x, y, z, r, sx=1.0, sy=1.0, sz=1.0, stiff=2.0):
        e = mb.elements.new()
        e.type = "ELLIPSOID" if (sx, sy, sz) != (1.0, 1.0, 1.0) else "BALL"
        e.co = B(x, y, z)
        e.radius = r
        e.size_x, e.size_y, e.size_z = sx, sz, sy
        e.stiffness = stiff
    ball(0, 0.6, 0.0, 0.4, 0.95, 0.85, 1.4)                   # the fleece
    import random as _r
    rr = _r.Random(7)
    for _ in range(22):                                       # its lumps
        a = rr.random() * math.tau
        h = rr.uniform(-0.5, 1.0)
        ball(0.24 * math.cos(a) * (1 - 0.3 * h * h), 0.6 + 0.17 * h, 0.36 * math.sin(a), rr.uniform(0.11, 0.15), stiff=2.0)
    body_ = decimate(to_mesh(obj), 0.2)
    WOOL, FACE = (0.86, 0.83, 0.74), (0.12, 0.1, 0.09)
    paint(body_, lambda p, n: [v * (0.92 + 0.08 * noise.noise(p * 12.0)) * (0.85 if n.y < -0.4 else 1.0) for v in WOOL])
    parts = [body_]
    head = tube("head", [(0, 0.7, 0.44), (0, 0.7, 0.55), (0, 0.63, 0.65)], [0.085, 0.075, 0.045], sides=6)
    paint(head, lambda p, n: FACE, lambda p: 5)
    parts.append(head)
    for s_ in (-1, 1):
        e = tube(f"ear{s_}", [(s_ * 0.06, 0.74, 0.52), (s_ * 0.14, 0.72, 0.5)], [0.026, 0.01], sides=4)
        paint(e, lambda p, n: FACE, lambda p: 5)
        parts.append(e)
    for k, (x, z) in enumerate(((-0.14, 0.3), (0.14, 0.3), (-0.14, -0.3), (0.14, -0.3))):
        lg = tube(f"leg{k}", [(x, 0.5, z), (x, 0.2, z), (x, 0.02, z)], [0.045, 0.035, 0.035], sides=5)
        paint(lg, lambda p, n: FACE, lambda p, k=k: k + 1)
        parts.append(lg)
    finish(parts, "sheep", out, preview, (((1.6, 1.0, 1.6), (0, 0.5, 0)), ((-1.8, 0.8, 0.4), (0, 0.5, 0))))


# ---------------------------------------------------------------- more beasts: wargs, Beorn, the Ents, the Black Riders
def mb_body(name, balls, res):
    """A metaball body from (x, y, z, r, sx, sy, sz, stiffness) in glTF axes; returned as a mesh."""
    mb = bpy.data.metaballs.new(name)
    mb.resolution = res
    mb.render_resolution = res
    mb.threshold = 0.6
    obj = link(bpy.data.objects.new(name, mb))
    for (x, y, z, r, sx, sy, sz, st) in balls:
        e = mb.elements.new()
        e.type = "ELLIPSOID" if (sx, sy, sz) != (1, 1, 1) else "BALL"
        e.co = B(x, y, z)
        e.radius = r
        e.size_x, e.size_y, e.size_z = sx, sz, sy
        e.stiffness = st
    return to_mesh(obj)


def legs4(name, spots, top, knee, r, col, part_base=1, sides=5):
    """Four legs, tubes from `top` down to the ground at each (x, z), a knee forward in front, back behind."""
    out = []
    for k, (x, z) in enumerate(spots):
        bend = 0.04 if z > 0 else -0.06
        leg = tube(f"{name}leg{k}", [(x, top, z), (x, knee, z + bend), (x, knee * 0.45, z - bend * 0.3), (x, 0.03, z + 0.03)],
                   [r, r * 0.75, r * 0.6, r * 0.7], sides=sides)
        paint(leg, col, lambda p, k=k: k + part_base)
        out.append(leg)
    return out


def make_warg(out, preview):
    """A warg (The Hobbit ch. 6): a great grey wolf, "the wolves that live beyond the Edge of the Wild", gathered in a
    pack in a glade. Lean, long-legged, the head low, ears up, a bushy tail. ~2 m long. Head +Z."""
    GREY, DARK_ = (0.46, 0.43, 0.4), (0.22, 0.2, 0.18)
    col = lambda p, n: [v * (0.85 if n.y < -0.3 else 1.0) * (0.92 + 0.08 * noise.noise(p * 6.0)) for v in (DARK_ if p.y > 0.95 else GREY)]
    b = mb_body("warg", [(0, 0.82, 0.05, 0.3, 0.8, 0.85, 1.9, 2), (0, 0.88, 0.45, 0.3, 0.9, 1, 1, 2), (0, 0.85, -0.42, 0.27, 0.85, 0.9, 1, 2),
                         (0, 0.98, 0.78, 0.2, 0.8, 1, 1, 2.5), (0, 0.98, 0.98, 0.17, 0.85, 0.9, 1.1, 3), (0, 0.93, 1.18, 0.11, 0.8, 0.8, 1.2, 3)], 0.05)
    b = decimate(b, 0.15)
    paint(b, col, lambda p: 5 if p.z > 0.7 else 0)
    parts = [b] + legs4("w", ((-0.14, 0.5), (0.14, 0.5), (-0.14, -0.45), (0.14, -0.45)), 0.75, 0.42, 0.07, lambda p, n: GREY)
    for s_ in (-1, 1):
        e = tube(f"ear{s_}", [(s_ * 0.07, 1.08, 0.92), (s_ * 0.09, 1.24, 0.9)], [0.05, 0.01], sides=4)
        paint(e, lambda p, n: DARK_, lambda p: 5)
        parts.append(e)
        ey = sphere(f"eye{s_}", (s_ * 0.075, 1.03, 1.08), 0.02, seg=4)
        paint(ey, lambda p, n: (0.9, 0.62, 0.1), lambda p: 5)   # (yellow eyes)
        parts.append(ey)
    tail = tube("tail", [(0, 0.88, -0.62), (0, 0.72, -0.85), (0, 0.5, -0.98)], [0.08, 0.1, 0.05], sides=5)
    paint(tail, lambda p, n: GREY)
    parts.append(tail)
    finish(parts, "warg", out, preview, (((3.2, 1.6, 3.0), (0, 0.7, 0.2)), ((-3.4, 1.2, 0.6), (0, 0.7, 0.2))))


def make_bear(out, preview):
    """Beorn in bear's shape (The Hobbit ch. 7, 18): a huge black bear. Heavy, humped at the shoulders, the head broad,
    small round ears. ~2.8 m long. Head +Z."""
    FUR, LO = (0.13, 0.1, 0.08), (0.08, 0.06, 0.05)
    col = lambda p, n: [v * (0.8 if n.y < -0.3 else 1.0) * (0.9 + 0.12 * noise.noise(p * 5.0)) for v in FUR]
    b = mb_body("bear", [(0, 1.0, 0.0, 0.55, 0.95, 0.9, 1.6, 2), (0, 1.22, 0.45, 0.5, 1, 1, 1, 2), (0, 1.05, -0.55, 0.48, 1, 0.95, 1, 2),
                         (0, 1.2, 0.98, 0.3, 1, 0.95, 1, 2.5), (0, 1.12, 1.22, 0.18, 0.8, 0.8, 1.1, 3)], 0.07)
    b = decimate(b, 0.14)
    paint(b, col, lambda p: 5 if p.z > 0.85 else 0)
    parts = [b] + legs4("b", ((-0.3, 0.55), (0.3, 0.55), (-0.3, -0.6), (0.3, -0.6)), 0.85, 0.48, 0.17, lambda p, n: LO, sides=6)
    for s_ in (-1, 1):
        e = sphere(f"ear{s_}", (s_ * 0.19, 1.38, 0.9), 0.08, seg=5)
        paint(e, lambda p, n: FUR, lambda p: 5)
        parts.append(e)
    nose = sphere("nose", (0, 1.12, 1.3), 0.06, seg=5)
    paint(nose, lambda p, n: (0.03, 0.03, 0.03), lambda p: 5)
    parts.append(nose)
    finish(parts, "bear", out, preview, (((4.4, 2.2, 4.0), (0, 0.9, 0.2)), ((-4.6, 1.6, 0.8), (0, 0.9, 0.2))))


def make_ent(out, preview):
    """An Ent (TT III-4): "a large Man-like, almost Troll-like, figure, at least fourteen foot high", the body like grey
    bark, the arms ending in many-fingered hands, a long beard "bushy, almost twiggy at the roots, thin and mossy at the
    ends", deep eyes. ~4.5 m. Two legs (parts 1 and 2, they stride in turn), arms (6, they sway). Head +Z."""
    BARK, BARK2, MOSS, LEAF = (0.33, 0.3, 0.25), (0.24, 0.21, 0.17), (0.32, 0.38, 0.2), (0.2, 0.34, 0.14)
    col = lambda p, n: [v * (0.9 + 0.12 * noise.noise(p * 3.0)) for v in (BARK if (int(p.y * 6) % 2) else BARK2)]
    parts = []
    body = tube("ent", [(0, 1.9, 0), (0, 2.6, 0.02), (0, 3.3, 0.05), (0, 3.8, 0.08), (0, 4.15, 0.1)], [0.42, 0.46, 0.44, 0.36, 0.3], sides=7)
    paint(body, col)
    parts.append(body)
    head = tube("head", [(0, 4.1, 0.12), (0, 4.45, 0.15), (0, 4.7, 0.12)], [0.3, 0.28, 0.16], sides=6)
    paint(head, col)
    parts.append(head)
    for s_ in (-1, 1):
        lg = tube(f"leg{s_}", [(s_ * 0.2, 2.0, 0), (s_ * 0.24, 1.1, 0.04), (s_ * 0.26, 0.15, 0.0), (s_ * 0.27, 0.02, 0.14)],
                  [0.2, 0.17, 0.15, 0.12], sides=6)
        paint(lg, col, lambda p, s_=s_: 1 if s_ < 0 else 2)
        parts.append(lg)
        arm = tube(f"arm{s_}", [(s_ * 0.4, 3.75, 0.05), (s_ * 0.62, 3.1, 0.12), (s_ * 0.66, 2.4, 0.22), (s_ * 0.62, 1.95, 0.28)],
                   [0.14, 0.12, 0.1, 0.08], sides=5)
        paint(arm, col, lambda p: 6)
        parts.append(arm)
        for f_ in range(3):                                 # the many-fingered hands: twigs
            a_ = (f_ - 1) * 0.5
            tw = tube(f"twig{s_}{f_}", [(s_ * 0.62, 1.95, 0.28), (s_ * (0.62 + 0.12 * math.sin(a_)), 1.72, 0.28 + 0.12 * math.cos(a_))],
                      [0.04, 0.01], sides=3)
            paint(tw, col, lambda p: 6)
            parts.append(tw)
        eye = sphere(f"eye{s_}", (s_ * 0.11, 4.42, 0.4), 0.05, seg=5)
        paint(eye, lambda p, n: (0.55, 0.5, 0.2))
        parts.append(eye)
    beard = tube("beard", [(0, 4.25, 0.36), (0, 3.85, 0.42), (0, 3.4, 0.38), (0, 3.05, 0.3)], [0.2, 0.22, 0.16, 0.05], sides=6)
    paint(beard, lambda p, n: [v * (0.9 + 0.15 * noise.noise(p * 8.0)) for v in MOSS])
    parts.append(beard)
    for k, (x, y, z, r) in enumerate([(0, 4.85, 0.05, 0.34), (-0.25, 4.7, -0.1, 0.26), (0.26, 4.72, -0.05, 0.25), (0, 4.62, -0.28, 0.24)]):
        lf = sphere(f"leaf{k}", (x, y, z), r, seg=6)            # a crown of leaves, like twigs, on the head
        paint(lf, lambda p, n: [v * (0.85 + 0.2 * max(0.0, n.y)) for v in LEAF])
        parts.append(lf)
    finish(parts, "ent", out, preview, (((6.5, 4.0, 6.5), (0, 2.6, 0)), ((-7, 3, 2), (0, 2.6, 0))))


def make_rider(out, preview):
    """A Black Rider (FR I-3, I-4): "a black horse... on it sat a large man... wrapped in a great black cloak and hood";
    the horse black too. On the roads of the Shire on the night Frodo left Bag End (23 September 3018). The horse's
    parts as the horses' (legs 1-4, 5 the neck and head)."""
    parts = []
    hb = decimate(horse_body(), 0.12)
    paint(hb, coat_col("black"), horse_part)
    parts.append(hb)
    parts.extend(horse_legs("black"))
    _, mane_c = COATS["black"]
    tail = tube("tail", [(0, 1.62, -0.8), (0, 1.45, -1.02), (0, 1.1, -1.15), (0, 0.7, -1.14)], [0.08, 0.1, 0.11, 0.07], sides=5)
    paint(tail, lambda p, n: mane_c)
    parts.append(tail)
    CLOAK = (0.05, 0.05, 0.055)
    # the rider: a cloak falling from the shoulders over the horse's flanks, the hood high; no face to be seen
    cloak = tube("cloak", [(0, 1.62, 0.05), (0, 1.95, 0.1), (0, 2.22, 0.15), (0, 2.38, 0.17)], [0.4, 0.32, 0.24, 0.16], sides=7)
    paint(cloak, lambda p, n: CLOAK)
    parts.append(cloak)
    hood = tube("hood", [(0, 2.34, 0.16), (0, 2.56, 0.22), (0, 2.66, 0.16)], [0.16, 0.14, 0.04], sides=6)
    paint(hood, lambda p, n: CLOAK)
    parts.append(hood)
    skirt = tube("skirt", [(0, 1.75, 0.0), (0, 1.45, -0.05), (0, 1.15, -0.1)], [0.34, 0.47, 0.52], sides=8)
    paint(skirt, lambda p, n: CLOAK)
    parts.append(skirt)
    finish(parts, "black-rider", out, preview, (((4.6, 2.8, 4.2), (0, 1.5, 0.3)), ((-5.2, 2.0, 0.8), (0, 1.5, 0.3))))


def make_ungoliant(out, preview):
    """Ungoliant (The Silmarillion ch. 8, Of the Darkening of Valinor): she "took shape as a spider of monstrous form",
    weaving "a cloak of darkness", "an Unlight", and her eyes many. Black, the abdomen huge and round, eight long legs
    bent high at the knee, a cluster of pale eyes. Drawn from the text only. ~6 m across the legs. Head +Z."""
    BLACK, LO, EYE = (0.07, 0.065, 0.075), (0.035, 0.03, 0.04), (0.78, 0.74, 0.62)
    col = lambda p, n: [v * (0.75 if n.y < -0.3 else 1.0) * (0.9 + 0.15 * noise.noise(p * 2.5)) for v in BLACK]
    b = mb_body("ungoliant", [(0, 1.55, -1.35, 1.15, 1.0, 0.9, 1.15, 2),       # the great abdomen, round, behind
                              (0, 1.75, -1.0, 0.85, 0.95, 0.85, 1.0, 2),
                              (0, 1.15, 0.35, 0.55, 1.0, 0.7, 1.1, 2.5),       # the head and thorax, low in front
                              (0, 1.15, 0.85, 0.38, 0.9, 0.75, 1.0, 3)], 0.09)
    b = decimate(b, 0.18)
    paint(b, col)
    parts = [b]
    # eight legs from the thorax, out and up to a high knee, then down to the ground, splayed fore and aft
    for k in range(4):
        a = math.radians(-58 + k * 38)                          # front pair forward, back pair backward
        for s_ in (-1, 1):
            ox, oz = s_ * 0.3, 0.45 - k * 0.12
            dx, dz = s_ * math.cos(a), -math.sin(a)
            knee = (ox + dx * 1.5, 2.35 - abs(k - 1.5) * 0.12, oz + dz * 1.5)
            foot = (ox + dx * 3.0, 0.02, oz + dz * 3.0)
            mid = ((ox + knee[0]) / 2, 1.85, (oz + knee[2]) / 2)
            shin = ((knee[0] + foot[0]) / 2 + dx * 0.15, 1.2, (knee[2] + foot[2]) / 2 + dz * 0.15)
            lg = tube(f"leg{k}{s_}", [(ox, 1.2, oz), mid, knee, shin, foot], [0.13, 0.11, 0.1, 0.07, 0.035], sides=5)
            paint(lg, lambda p, n: [v * (0.85 + 0.1 * max(0.0, n.y)) for v in LO])
            parts.append(lg)
    for k, (x, y, z, r) in enumerate([(-0.14, 1.42, 1.12, 0.09), (0.14, 1.42, 1.12, 0.09), (-0.3, 1.33, 1.0, 0.065),
                                      (0.3, 1.33, 1.0, 0.065), (-0.07, 1.55, 1.0, 0.05), (0.07, 1.55, 1.0, 0.05)]):
        ey = sphere(f"eye{k}", (x, y, z), r, seg=5)               # many eyes, pale, catching the last light
        paint(ey, lambda p, n: EYE)
        parts.append(ey)
    for s_ in (-1, 1):                                             # the fangs
        f = tube(f"fang{s_}", [(s_ * 0.12, 1.0, 1.15), (s_ * 0.1, 0.72, 1.3)], [0.06, 0.01], sides=4)
        paint(f, lambda p, n: (0.2, 0.18, 0.17))
        parts.append(f)
    finish(parts, "ungoliant", out, preview, (((7.0, 4.5, 7.0), (0, 1.2, 0)), ((-6, 3.0, -5), (0, 1.2, 0))))


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--preview", default=None)
    ap.add_argument("--only", default=None, help="comma-separated: mumak, horses, smaug, eagle, fellbeast, ships")
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    clear()
    want = set(a.only.split(",")) if a.only else None
    on = lambda k: want is None or k in want
    if on("mumak"):
        make_mumak(a.out, a.preview)
    if on("horses"):
        for coat in COATS:
            make_horse(coat, a.out, a.preview)
    if on("smaug"):
        make_smaug(a.out, a.preview)
    if on("eagle"):
        make_eagle(a.out, a.preview)
    if on("fellbeast"):
        make_fellbeast(a.out, a.preview)
    if on("sheep"):
        make_sheep(a.out, a.preview)
    if on("warg"):
        make_warg(a.out, a.preview)
    if on("bear"):
        make_bear(a.out, a.preview)
    if on("ent"):
        make_ent(a.out, a.preview)
    if on("rider"):
        make_rider(a.out, a.preview)
    if on("ungoliant"):
        make_ungoliant(a.out, a.preview)
    if on("ships"):
        for kind in SHIPS:
            make_ship(kind, a.out, a.preview)


main()
