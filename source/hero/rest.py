"""Load the game-ready rest geometry in Blender alongside the town and hound."""

import struct, zlib
from pathlib import Path
import bpy
import numpy as np


def add_hero(filename):
    data = zlib.decompress(Path(filename).read_bytes()[8:])
    pos = 0
    for name in ("TravelerBody", "TravelerHead"):
        count, size = struct.unpack_from("<II", data, pos)
        pos += 8
        v = np.frombuffer(data, "<f4", count * 11, pos).reshape(-1, 11)
        pos += count * 44
        faces = np.frombuffer(data, "<i4", size, pos).reshape(-1, 3)
        pos += size * 4
        # Remove the closed-eyelid layer in the standing view.
        faces = faces[v[faces[:, 0], 9] != 5]
        used, mapped = np.unique(faces.ravel(), return_inverse=True)
        xyz = v[used, :3].copy()
        if name == "TravelerHead":
            xyz = xyz @ np.frombuffer(data, "<f4", 9, pos + 16).reshape(3, 3)
            xyz += np.frombuffer(data, "<f4", 3, pos + 4)
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata((xyz[:, [0, 2, 1]] * [1, -1, 1]).tolist(), [], mapped.reshape(-1, 3).tolist())
        mesh.update()
        mesh.polygons.foreach_set("use_smooth", np.ones(len(faces), bool))
        colors = mesh.color_attributes.new(name="Color", type="FLOAT_COLOR", domain="POINT")
        rgba = np.column_stack([v[used, 6:9] ** 2.2, np.ones(len(used))]).astype("f")
        colors.data.foreach_set("color", rgba.ravel())
        obj = bpy.data.objects.new(name, mesh)
        obj.scale = (0.798,) * 3
        bpy.context.scene.collection.objects.link(obj)
