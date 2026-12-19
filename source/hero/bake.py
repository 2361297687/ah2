"""Bake the approved Blender sculpture and poses for Godot 4 / WebGL 2.
Run with bpy 5.1 and numpy. The editor and exported game only need fighter.bin.
"""

import sys, struct, zlib
from pathlib import Path
import numpy as np

folder = Path(__file__).resolve().parent
sys.path.insert(0, str(folder))
sys.dont_write_bytecode = True
import motion

for script in ["setup", "body", "head", "hair"]:
    source = folder / (script + ".py")
    exec(compile(source.read_text(), str(source), "exec"))

# Keep the same voxel unions and weights as the preview. Reduce the surface
# before applying the pose solver so no two frames have different topology.
for ob, count in ((torso, 10500), (shorts, 4400)):
    mod = ob.modifiers.new("Mobile", "DECIMATE")
    mod.ratio = count / (len(ob.data.polygons) * 2)
    mod.use_collapse_triangulate = True


def grid(n, m, rows, cols, wrap=False):
    u = np.linspace(0, n - 1, rows).round().astype(int)
    v = np.linspace(0, m - 1, cols).round().astype(int) if not wrap else np.arange(cols) * m // cols
    index = (m * u[:, None] + v).ravel()
    q = np.arange(len(index)).reshape(rows, cols)
    if wrap:
        q = np.column_stack([q, q[:, 0]])
    a, b, c, d = q[:-1, :-1], q[:-1, 1:], q[1:, 1:], q[1:, :-1]
    return index, np.stack([a, b, c, a, c, d], axis=2).reshape(-1, 3)


def collect():
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    body = []
    head = []
    layer = 0
    for ob in scene.objects:
        eo = ob.evaluated_get(dg)
        m = eo.to_mesh()
        m.calc_loop_triangles()
        material = m.materials[0].name
        n = len(m.vertices)
        p = np.empty((n, 3), np.float32)
        m.vertices.foreach_get("co", p.reshape(-1))
        p /= K
        f = np.empty((len(m.loop_triangles), 3), np.int32)
        m.loop_triangles.foreach_get("vertices", f.reshape(-1))
        if "Paint" in m.color_attributes:
            c = np.empty((n, 4), np.float32)
            m.color_attributes["Paint"].data.foreach_get("color", c.reshape(-1))
            c = c[:, :3].copy()
        else:
            c = np.tile(
                m.materials[0].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value[:3],
                (n, 1),
            )
        eo.to_mesh_clear()
        if ob in headstart:
            kind = (
                "body"
                if ob == torso
                else "legs"
                if ob == shorts or ob.name.startswith("Hem")
                else "belt"
                if ob.name.startswith("Waist")
                else "cord"
            )
            # Sample the lathed cloth, ties and beads on a coarser grid.
            if ob not in (torso, shorts):
                width = 64 if kind == "legs" else 80 if kind == "belt" else 12 if ob.type == "CURVE" else 32
                if ob.type == "CURVE":
                    width = 2 * ob.data.bevel_resolution + 4
                assert n % width == 0, (ob.name, n, width)
                rows, cols = {"legs": (8, 32), "belt": (13, 40), "cord": (13, 6)}[kind]
                if ob.type == "CURVE":
                    rows = 24 if n // width > 42 else 10
                sel, f = grid(n // width, width, rows, cols, True)
                p, c = p[sel], c[sel]
            body.append((p, c, f, kind))
            continue
        tag = 1
        if material == hair.name:
            tag = 2
            dims = {41 * 113: (41, 113, 25, 113), 45 * 43: (45, 43, 29, 29), 28 * 25: (28, 25, 17, 17)}
            sel, f = grid(*dims[n])
        elif material == eye.name:
            tag = 3 if layer < 18 else 4
            cols = 21 if n == 73 * 21 else 15
            sel, f = grid(n // cols, cols, 43 if cols == 21 else 27, 11)
            if layer in (12, 13):
                blink = []
                for j in sel:
                    x = p[j, 0]
                    u = (abs(x) - 33) / 102
                    h = 381 - 17 * u + 5 * sin(pi * u) + (j % 21 / 20 - 0.5) * (1 + 9 * sin(u * pi))
                    blink.append(point(x + 440, h, 3.5))
                head.append((np.array(blink), c[sel], f, 5))
            layer += 1
        elif ob == faceobj:
            sel, f = grid(n // FACE_SIDES, FACE_SIDES, len(profile), FACE_SIDES, True)
        elif ob in ears:
            sel, f = grid(n // EAR_SIDES, EAR_SIDES, n // EAR_SIDES, EAR_SIDES, True)
        else:
            raise ValueError(f"Unexpected head part: {ob.name}")
        head.append((p[sel], c[sel], f, tag))
    return body, head


def merge(parts):
    xyz = []
    colors = []
    tris = []
    groups = []
    start = 0
    for p, c, f, g in parts:
        xyz.append(p)
        colors.append(c)
        tris.append(f + start)
        groups.extend([g] * len(p))
        start += len(p)
    return (
        np.concatenate(xyz).astype("f"),
        np.concatenate(colors),
        np.concatenate(tris).astype("<i4"),
        np.array(groups),
    )


def normals(v, t):
    n = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]])
    result = np.stack(
        [np.bincount(t.ravel(), np.repeat(n[:, i], 3), minlength=len(v)) for i in range(3)], axis=1
    )
    return result / np.maximum(1e-10, np.linalg.norm(result, axis=1, keepdims=True))


# Blender -Y is gameplay +Z. Only the player root is scaled at runtime.
axes = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], dtype="f")


def world(p):
    return (p @ axes.T / 463).astype("<f4")


def occlusion(v, triangles, n, tags):
    """Bake soft contact shadows into the rest mesh. The eye layers receive
    shadow from the bangs but never cast shadows onto one another."""
    from mathutils.bvhtree import BVHTree

    solids = triangles[tags[triangles[:, 0]] < 3]
    tree = BVHTree.FromPolygons(v.tolist(), solids.tolist(), all_triangles=True)
    # The open locks can wind either way. Sample their outward hemisphere.
    flip = (tags == 2) & (np.sum(v * n, axis=1) < 0)
    outward = np.where(flip[:, None], -n, n)
    origins = [V(p) for p in v + 0.002 * outward]
    blocked = np.zeros(len(v))
    total = np.zeros(len(v))
    rays = 96
    radius = 0.29
    for i in range(rays):
        y = 2 * (i + 0.5) / rays - 1
        r = sqrt(1 - y * y)
        direction = V((r * cos(i * 2.399963), y, r * sin(i * 2.399963)))
        weights = np.maximum(0, outward @ direction) * (1 + 0.78 * y)
        total += weights
        for j in np.flatnonzero(weights):
            d = tree.ray_cast(origins[j], direction, radius)[3]
            if d is not None:
                blocked[j] += weights[j] * (1 - d / radius)
    # Filter only across connected faces, preserving painted boundaries.
    shadow = blocked / np.maximum(total, 1e-6)
    neighbors = np.roll(triangles, 1, axis=1).ravel()
    ids = triangles.ravel()
    for _ in range(2):
        shadow = 0.5 * (
            shadow
            + np.bincount(ids, shadow[neighbors], minlength=len(v))
            / np.maximum(1, np.bincount(ids, minlength=len(v)))
        )
    return shadow


def mesh(parts, animated):
    v, c, f, g = merge(parts)
    if animated:
        motion.prepare(v, g)
        v = motion.relaxed()
        tags = np.zeros(len(v))
    else:
        tags = g
        mask = g == 2
        v[mask, 2] -= 7 * motion.smooth((v[mask, 2] - 194) / 22) * motion.smooth((-v[mask, 1] - 10) / 48)
        # Only the hair is drawn at the original sheet depth. Facial rings
        # and their inlays already define the final three-dimensional profile.
        depth = v[mask, 1]
        nape = motion.smooth((depth + 70) / 210)
        # Full crown, tucked fringe and a rounded occiput above the neck.
        fringe = motion.smooth((-v[mask, 2] - 20) / 95)
        v[mask, 1] *= 0.895 + 0.018 * nape - 0.032 * fringe * (1 - nape)
        v[mask, 2] += 8 * nape * motion.smooth((-v[mask, 2] - 105) / 108)
    v = world(v)
    # Store sRGB pigment for the unshaded shader; preserve dark eye detail.
    pigment = np.where(c < 0.0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - 0.055)
    n = normals(v, f)
    shade = occlusion(v, f, n, tags)
    if animated:
        # Long triangles on the legs and waist can span both hidden and
        # exposed skin. Taper these contacts analytically in the shader.
        limb = (g == "body") & (v[:, 1] < 0.9) & (np.abs(v[:, 0]) < 0.235)
        shade[limb] *= 1 - 0.85 * motion.smooth((v[limb, 1] - 0.09) / 0.12)
    data = np.column_stack([v, n, pigment, tags, shade]).astype("<f4")
    print("Body" if animated else "Head", len(v), "vertices", len(f), "triangles", flush=True)
    return struct.pack("<II", len(v), f.size) + data.tobytes() + f.tobytes(), f


def encode(q, f):
    # One RGBA8 texel for coarse XYZ + octahedral normal X, one for the low bytes + Y.
    v = world(q)
    assert np.abs(v).max() < 2
    xyz = np.rint((v + 2) * 16383.75).astype(np.uint16)
    n = normals(v, f)
    n /= np.maximum(1e-9, np.abs(n).sum(axis=1, keepdims=True))
    xy = np.where(n[:, 2:] < 0, (1 - abs(n[:, 1::-1])) * np.where(n[:, :2] >= 0, 1, -1), n[:, :2])
    octant = np.rint(127.5 * (xy + 1))
    return np.column_stack([xyz >> 8, octant[:, 0], xyz & 255, octant[:, 1]]).astype("u1")


bodyparts, headparts = collect()
bodydata, faces = mesh(bodyparts, True)
headdata, _ = mesh(headparts, False)
samples = [(-1, 0)] + [(m, i) for m, n in enumerate([24, motion.RUN_SAMPLES, 48]) for i in range(n)]
samples += [(3, i) for i in [*range(10, 20), *range(26, 43)]]
keys = []
atlas = []
for m, i in samples:
    q, center, R = motion.pose(m, i)
    keys.append([*world(center), *(axes @ R @ axes.T).T.ravel()])
    atlas.append(encode(q, faces))
# Group consecutive samples of each vertex to improve compression.
texels = np.stack(atlas).reshape(len(keys), -1, 2, 4).transpose(2, 1, 0, 3).reshape(-1, 4)
texels = np.pad(texels, ((0, (-len(texels)) % 2048), (0, 0)))
assert len(texels) <= 2048**2
raw = bodydata + headdata + struct.pack("<I", len(keys)) + np.array(keys, "<f4").tobytes() + texels.tobytes()
out = folder.parents[1] / "art" / "fighter.bin"
out.write_bytes(b"AH11" + struct.pack("<I", len(raw)) + zlib.compress(raw, 9))
print(out, len(keys), out.stat().st_size)
