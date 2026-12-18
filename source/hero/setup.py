import bpy, bmesh, os, sys
from math import *
from mathutils import Vector as V, Matrix as M
from functools import lru_cache

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
objs = []
K = 1 / 463


@lru_cache(None)
def rgb(c):
    return tuple(((int(c[i : i + 2], 16) / 255 + 0.055) / 1.055) ** 2.4 for i in (0, 2, 4))


def mat(tag, color, rough=0.6, spec=0.17, fill=0.16):
    m = bpy.data.materials.new(tag)
    m.use_nodes = True
    n = m.node_tree.nodes
    l = m.node_tree.links
    b = n.get("Principled BSDF")
    b.inputs["Roughness"].default_value = rough
    b.inputs["Specular IOR Level"].default_value = spec
    if color:
        for k in ("Base Color", "Emission Color"):
            b.inputs[k].default_value = (*rgb(color), 1)
    else:
        a = n.new("ShaderNodeVertexColor")
        a.layer_name = "Paint"
        for k in ("Base Color", "Emission Color"):
            l.new(a.outputs["Color"], b.inputs[k])
    b.inputs["Emission Strength"].default_value = fill
    return m


skin = mat("Apricot porcelain", "ffddc5", 0.67, 0.1, 0.376)
hair = mat("Amethyst silk", None, 0.49, 0.068, 0.239)
eye = mat("Iris", None, 0.66, 0.025, 0.63)
ink = mat("Umber", "28181d", 0.6, 0.016, 0.58)
trunks = mat("Mulberry", "45264f", 0.69, 0.18, 0.082)
belt = mat("Ribbed plum", "53325b", 0.6, 0.17)
stripe = mat("Wisteria", "bf7bcd", 0.58, 0.25)
string = mat("Braided drawstring", "eed9ef")
bead = mat("Beads", "a266a2", 0.37, 0.35)


def obj(tag, v, f, material, col=None, sub=0):
    m = bpy.data.meshes.new(tag)
    m.from_pydata([V(p) * K for p in v], [], f)
    m.update()
    m.materials.append(material)
    if col:
        a = m.color_attributes.new(name="Paint", type="FLOAT_COLOR", domain="POINT")
        a.data.foreach_set("color", [q for c in col for q in (*c, 1)])
    for face in m.polygons:
        face.use_smooth = True
    o = bpy.data.objects.new(tag, m)
    scene.collection.objects.link(o)
    return o


def lathe(rows, material=skin, n=48, tag="Body", sub=1):
    if sub:
        for _ in range(3):
            rows = (
                [rows[0]] + [mix(a, b, t) for a, b in zip(rows, rows[1:]) for t in [0.25, 0.75]] + [rows[-1]]
            )
    vs = []
    fs = []
    for j, row in enumerate(rows):
        z, w, d, x, y, *off = row
        for i in range(n):
            a = tau * i / n
            vs.append((x + w * sin(a), y - d * cos(a), z + (off[0] * sin(a) if off else 0)))
            if j:
                k = (j - 1) * n + i
                l = (j - 1) * n + (i + 1) % n
                fs.append((k, l, l + n, k + n))
    fs += [tuple(reversed(range(n))), tuple(range(len(vs) - n, len(vs)))]
    return obj(tag, vs, fs, material, sub=sub)


def ell(x, y, z, w, d, h, material=skin):
    return lathe(
        [
            (z + h * sin(t), w * cos(t), d * cos(t), x, y)
            for t in [-pi / 2 + 0.003 + q * (pi - 0.006) / 24 for q in range(25)]
        ],
        material,
        32,
        sub=0,
    )


def union(parts, tag, material, voxel=1.65, smooth=5):
    print("start union", tag, flush=True)
    bpy.ops.object.select_all(action="DESELECT")
    for o in parts:
        bpy.context.view_layer.objects.active = o
        o.select_set(True)
        for mod in list(o.modifiers):
            bpy.ops.object.modifier_apply(modifier=mod.name)
    o = parts[0]
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.join()
    o.name = tag
    o.data.remesh_voxel_size = voxel * K
    print("pre remesh", o.dimensions, o.data.remesh_voxel_size, flush=True)
    bpy.ops.object.voxel_remesh()
    print("remeshed", len(o.data.vertices), flush=True)
    o.data.materials.clear()
    o.data.materials.append(material)
    bpy.ops.object.shade_smooth()
    sm = o.modifiers.new("Blend", "SMOOTH")
    sm.factor = 0.89
    sm.iterations = smooth
    return o


def rope(coords, r, mat):
    curve = bpy.data.curves.new("Cord", "CURVE")
    curve.dimensions = "3D"
    curve.resolution_u = 16
    curve.bevel_depth = r * K
    curve.bevel_resolution = 4
    curve.use_fill_caps = True
    s = curve.splines.new("BEZIER")
    s.bezier_points.add(len(coords) - 1)
    for b, co in zip(s.bezier_points, coords):
        b.co = V(co) * K
        b.handle_left_type = "AUTO"
        b.handle_right_type = "AUTO"
    curve.materials.append(mat)
    o = bpy.data.objects.new("Cord", curve)
    scene.collection.objects.link(o)
    return o


def band(pts, colors, n, material=hair, rev=False, sub=1):
    fs = []
    for k in range(n, len(pts)):
        if k % n:
            q = (k - n - 1, k - 1, k, k - n)
            fs.append(q[::-1] if rev else q)
    return obj(material.name, pts, fs, material, colors, sub=sub)


def smooth(z):
    t = max(0, min(1, z))
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    return tuple(u * (1 - t) + v * t for u, v in zip(a, b))


def tint(a, t):
    return tuple(u * t for u in a)
