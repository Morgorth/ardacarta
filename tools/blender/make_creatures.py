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


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--preview", default=None)
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    clear()
    make_mumak(a.out, a.preview)
    for coat in COATS:
        make_horse(coat, a.out, a.preview)


main()
