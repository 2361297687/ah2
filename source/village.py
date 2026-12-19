"""Sunlit village. Executed by model.py in the Blender mesh-building context.
X points east, Y north; the camera looks north, down thirty degrees.
"""

random.seed(7341)
CREAM = "f3e1b6"
HONEY = "f6b216"
CINNAMON = "a84a1c"
WALNUT = "663118"
LEAVES = ["399438", "499c29", "82c52a", "a3d529", "548d1d"]
BLOOMS = ["ff6688", "f94b8c", "fff8ea", "fffbea", "ffbe22", "bd7fff"]
ROOFS = [("f3590b", "ae300d", "ffcf25"), ("fec518", "e0780c", "fff275"), ("c5d822", "788716", "f6ef55")]


def village_mesh(name, smooth=True):
    obj = finish(name)
    if smooth:
        obj.data.update()
        obj.data.shade_smooth()
        obj.data.set_sharp_from_angle(angle=radians(44))
    return obj


def copy(obj, x, y, angle=0, z=0, scale=1):
    inst = obj.copy()
    bpy.context.collection.objects.link(inst)
    inst.location = (x, y, z)
    inst.rotation_euler.z = angle
    inst.scale = (scale,) * 3
    return inst


def band(x, y, z, r, h, color, n=32):
    taper(
        x,
        y,
        [(z, r * 0.968, r * 0.968), (z + h * 0.2, r, r), (z + h * 0.78, r, r), (z + h, r * 0.966, r * 0.966)],
        color,
        n,
    )


def leaf(x, y, z, a, r, h, col):
    dx, dy = cos(a) * r, sin(a) * r
    v = [
        (x + dx * t - dy * k, y + dy * t + dx * k, z + h * t + bulge * r)
        for t, k, bulge in [(0, 0, 0), (0.43, -0.27, 0.14), (0.55, 0, 0.27), (1, 0, 0), (0.43, 0.27, 0.14)]
    ]
    add(v, [(0, 1, 2), (1, 3, 2), (2, 3, 4), (0, 2, 4)], col, [0.53, 0.88, 1.31, 1.43, 0.92])


def rosette(x, y, z, r):
    for j in range(7):
        a = j * 2.4
        leaf(x, y, z, a, r * (1 - j * 0.072), r * u(0.27, 0.68) + 0.14 * r * j, pick(LEAVES))


def flower(x, y, z, r, c):
    # Petals are cupped toward the viewer and have a separate pollen centre.
    if r < 0.128:
        v = [(x, y, z)]
        for i in range(10):
            a = tau * i / 10
            q = r * (1 if i % 2 else 0.55)
            v.append((x + cos(a) * q, y + 0.64 * q * sin(a), z + 0.77 * q * sin(a)))
        add(v, [(0, i + 1, (i + 1) % 10 + 1) for i in range(10)], c, [1.52] + [1.19] * 10)
        panel(
            [
                (
                    x + r * 0.32 * cos(i * tau / 5),
                    y + r * (0.21 * sin(i * tau / 5) - 0.101),
                    z + r * (0.25 * sin(i * tau / 5) + 0.08),
                )
                for i in range(5)
            ],
            "ffce15",
        )
        return
    for j in range(5):
        v = []
        a = j * tau / 5 + 0.31
        for da, lift, bend in [
            (0, 0.08, 0),
            (-0.61, 0.61, 0.04),
            (-0.33, 0.98, 0.11),
            (0.26, 1, 0.12),
            (0.6, 0.67, 0.07),
        ]:
            dx = cos(a + da) * lift * r
            dz = sin(a + da) * lift * r
            v.append((x + dx, y + 0.69 * dz - r * bend, z + 0.73 * dz + r * bend))
        add(v, [(0, 1, 2, 3, 4)], c, [0.69, 1.08, 1.5, 1.36, 0.89])
    ball(x, y - r * 0.09, z + r * 0.14, r * 0.34, r * 0.32, r * 0.32, "ffba16")


def garden(x, y, z, r, n=5):
    for i in range(n):
        a = tau * i / n
        dx, dy = cos(a) * r * u(0.52, 0.96), sin(a) * r * u(0.45, 0.94)
        q = u(0.16, 0.27) * r
        ball(x + dx, y + dy, z + 0.12 * r, q * 1.64, q * 1.41, q * 1.56, pick(LEAVES))
        rosette(x + dx, y + dy, z + 0.09 * r, q * 1.74)
        flower(x + dx, y + dy - 0.1 * r, z + q * 2.16, q * 0.91, pick(BLOOMS))


def cap(x, y, z, r, h, style, spots=True, segments=48):
    """Continuous lobed eave, pale gills and spots following the cap's surface."""
    col, edge, dot = ROOFS[style]
    # Corners roll under into a recessed ring of gills.
    profile = [
        (0.19, -0.14),
        (0.64, -0.11),
        (0.86, -0.056),
        (0.955, -0.029),
        (0.994, 0.012),
        (1, 0.087),
        (0.981, 0.192),
        (0.91, 0.33),
        (0.79, 0.466),
        (0.664, 0.61),
        (0.57, 0.754),
        (0.474, 0.873),
        (0.357, 0.947),
        (0.208, 0.991),
        (0.088, 1.005),
        (0.001, 1.005),
    ]

    def cap_point(a, j, extra=0):
        k = min(len(profile) - 2, int(j))
        w = j - k
        t, v = [b + (d - b) * w for b, d in zip(profile[k], profile[k + 1])]
        wave = (0.042 * sin(3 * a + 0.34) + 0.025 * cos(5 * a + 0.45) + 0.042 * cos(a + 0.3)) * t
        if style == 1:
            v = v + 0.196 * max(0.0, sin(v * pi))
        if style == 0 and r > 2:
            v = v - 0.109 * max(0.0, sin(v * pi * 1.4))
            wave *= 1.47
        if style == 2:
            wave *= 1.45
        size = r * (t * (1 + 0.025 * sin(a * 3 + 1.58) + 0.019 * cos(a * 4)) + extra * t)
        return (
            x + size * sin(a) + r * (0.13 if style != 1 else -0.1) * v * v,
            y - size * cos(a),
            z + h * (v + wave + extra),
        )

    for i, (paint, start, end) in enumerate([("ffe2ad", 0, 3), (edge, 3, 5), (col, 5, 15)]):
        v = []
        f = []
        tints = []
        for j in range(start, end + 1):
            for k in range(segments):
                a = k * tau / segments
                v.append(cap_point(a, j))
                index = (j - start) * segments + k
                if j > start:
                    n = (j - start) * segments + (k + 1) % segments
                    f.append((index - segments, n - segments, n, index))
                if i == 0:
                    tints.append((0.68 if k % 2 else 0.99) * (0.72 + 0.07 * j))
                elif i == 1:
                    tints.append(0.64 + 0.19 * (j - 3))
                else:
                    tints.append((0.598 + 0.54 * min((j - 5) * 0.306, 1)) * (1 + 0.024 * cos(20 * a)))
        add(v, f, paint, tints)
    if spots:
        for k in range(15 if r > 1 else 8):
            a = k * tau / 9 + 0.16 if k < 9 else (k - 9) * tau / 6 - 0.07
            j = (8.19 + 0.59 * sin(k * 4.2)) if k < 9 else (11.0 + 0.56 * cos(2 * k))
            size = (0.159 if k % 3 else 0.124) * (0.8 if style == 1 else 1)
            v = [cap_point(a, j, 0.012)]
            f = []
            for layer in range(1, 4):
                for m in range(16):
                    phi = m * tau / 16
                    v.append(
                        cap_point(
                            a + size * layer / 3 * cos(phi) * (0.224 * j - 1),
                            j + size * layer / 3 * 5.97 * sin(phi),
                            0.012,
                        )
                    )
                    i = 1 + 16 * (layer - 1) + m
                    n = 1 + 16 * (layer - 1) + (m + 1) % 16
                    f.append((0, i, n) if layer == 1 else (i - 16, i, n, n - 16))
            add(v, f, dot)
    # Narrow brass-coloured welt on the underside.
    if r > 2:
        for k in range(segments):
            beam(cap_point(k * tau / segments, 3), cap_point((k + 1) * tau / segments, 3), 0.037, WALNUT, n=5)


def shroom(x, y, z, r, style=0):
    surface(1.0)
    taper(
        x,
        y,
        [(z, 0.51 * r, 0.51 * r), (z + r * 0.63, 0.38 * r, 0.38 * r), (z + 1.05 * r, 0.275 * r, 0.275 * r)],
        "f1d8aa",
        10,
    )
    if r < 0.318:
        taper(
            x,
            y,
            [
                (z + 0.74 * r, r * 0.9, r * 0.9),
                (z + 0.93 * r, r, r),
                (z + 1.38 * r, 0.583 * r, 0.583 * r),
                (z + 1.56 * r, 0.193 * r, 0.193 * r),
            ],
            ROOFS[style][0],
            9,
        )
    else:
        cap(x, y, z + r * 0.89, r, 0.79 * r, style, True, 16)


def archway(x, y, z, w, h, col, d=0.1, n=16):
    """Rounded, solid extruded arch with a vertical lower panel."""
    outline = [(x - w, z), (x + w, z)]
    for j in range(n + 1):
        a = j * pi / n
        outline.append((x + w * cos(a), z + h + w * sin(a)))
    length = len(outline)
    v = [(xx, y + t, zz) for t in [0, d] for xx, zz in outline]
    f = [tuple(range(length)), tuple(reversed(range(length, length * 2)))]
    for i in range(length):
        j = (i + 1) % length
        f.append((i, i + length, j + length, j))
    add(v, f, col)


def awning(x, y, z, r, col):
    """Bent, cheerful little roof above a front door or attic window."""
    points = []
    faces_a = []
    for i in range(25):
        t = (i - 12) / 12
        zz = z + r * (0.28 * cos(t * pi) + 0.12 + 0.129 * abs(t) ** 6)
        for dy, dz in [
            (0, 0.012),
            (-0.08, 0.102),
            (-0.23, 0.12),
            (-0.67, 0.06),
            (-0.76, 0.008),
            (-0.758, -0.094),
            (-0.69, -0.13),
            (0, -0.12),
        ]:
            points.append((x + r * t, y + r * dy, zz + r * dz))
        if i:
            for k in range(8):
                a = i * 8 + k
                b = i * 8 + (k + 1) % 8
                faces_a.append((a - 8, b - 8, b, a))
    faces_a += [tuple(range(8)), tuple(reversed(range(192, 200)))]
    add(points, faces_a, col)
    for s in [-1, 1]:
        beam(
            (x + s * 0.845 * r, y - 0.05, z - r * 0.49),
            (x + s * 0.845 * r, y - 0.56 * r, z - 0.162 * r),
            0.065,
            oak,
        )


def door(style):
    surface(TIMBER)
    for y, w, c in [
        (-2.96, 1.01, WALNUT),
        (-3.016, 0.94, "c57630"),
        (-3.04, 0.796, "492126"),
        (-3.065, 0.714, "94401a"),
    ]:
        archway(0, y, 0.055, w, 1.28, c, 0.42)
    for j in range(9):
        x = (j - 4) * 0.155
        h = 1.19 + sqrt(0.72**2 - x * x)
        cube(x, -3.083, 0.14 + h * 0.5, 0.143, 0.048, h, pick(["a4511e", "a95420", "a65024", "b96229"]))
    for j in (-1, 1):
        cube(0.88 * j, -3.05, 0.28, 0.242, 0.25, 0.49, "774025")
        cube(0.88 * j, -3.07, 0.546, 0.286, 0.235, 0.104, "da8735")
        for z in [0.35, 1.08]:
            cube(0.545 * j, -3.13, z, 0.348, 0.071, 0.064, "603032")
            ball(0.41 * j, -3.175, z, 0.042, 0.032, 0.042, gold)
    surface(GILT)
    ball(0.416, -3.22, 0.803, 0.094, 0.085, 0.094, gold, 2)
    # Glossy porthole with a solid rim.
    for y, r, c in [(-3.128, 0.344, "562618"), (-3.154, 0.303, "ffb526"), (-3.178, 0.237, "5a291a")]:
        beam((0, y + 0.03, 1.49), (0, y, 1.49), r, c, n=28)
    surface(1.0)
    beam((0, -3.18, 1.49), (0, -3.193, 1.49), 0.217, "4ebbd0", n=26)
    ball(-0.089, -3.218, 1.574, 0.058, 0.025, 0.044, "fffae1", 2)
    surface(TIMBER)
    awning(0, -2.88, 2.32, 1.28, ["ffae0b", "f07814", "f4ba0b"][style])
    surface(MASON)
    for i in range(2):
        cube(
            0,
            -3.16 + 0.157 * i,
            0.035 + i * 0.092,
            2.36 - i * 0.24,
            0.78 - i * 0.26,
            0.112,
            ["c0a494", "f1d4aa"][i],
        )
    surface(1.0)


def window(y, z, r, style, box=True):
    surface(TIMBER)
    for i, (delta, c) in enumerate([(0, WALNUT), (0.059, "d9882d"), (0.142, "713615"), (0.202, "295269")]):
        if i == 3:
            surface(1.0)
        archway(0, y - i * 0.04, z + delta, r - delta, r * 0.885, c, 0.38)
    surface(TIMBER)
    for s in [-1, 1]:
        ball(s * r * 0.275, y - 0.145, z + r * 1.189, r * 0.079, 0.039, r * 0.061, "d5fcfa", 2)
    cube(0, y - 0.153, z + r * 0.84, 0.074, 0.08, r * 1.53, "7c4018")
    cube(0, y - 0.158, z + r * 0.94, r * 1.52, 0.086, 0.073, "83451b")
    cube(0, y - 0.147, z - 0.029, r * 2.29, 0.38, 0.132, "ac5625")
    cube(0, y - 0.175, z + 0.029, r * 2.38, 0.38, 0.057, "f2ac47")
    if box:
        cube(0, y - 0.185, z + 0.102, r * 1.82, 0.431, 0.217, "924124")
        surface(1.0)
        for j in range(6):
            x = (j - 2.5) * r * 0.29
            ball(x, y - 0.24, z + 0.27, 0.155, 0.132, 0.164, pick(LEAVES))
            flower(x, y - 0.365, z + 0.34 + u(-0.08, 0.09), 0.109, pick(BLOOMS))
    surface(1.0)


def house(style):
    begin()
    surface(MASON)
    # Tapered plaster and staggered stone footings.
    taper(
        0,
        0,
        [
            (-0.15, 3.34, 2.95),
            (0.36, 3.34, 2.95),
            (0.71, 3.28, 2.86),
            (1.71, 3.11, 2.78),
            (2.69, 3.06, 2.71),
            (3.36, 3.17, 2.76),
        ],
        CREAM,
        64,
    )
    for row in range(2):
        for k in range(26):
            a = (k + 0.49 * row) * tau / 26
            if min(a, tau - a) < 0.34:
                continue
            cube(
                3.268 * sin(a),
                -2.883 * cos(a),
                0.142 + row * 0.261,
                0.74,
                0.26,
                0.25,
                pick(["cf9064", "e4af7b", "e6c29c", "c2956b"]),
                a,
            )
    for k in range(10):
        a = k * tau / 10 + 0.45
        z = u(0.64, 1.53)
        for i in range(3):
            b = a + 0.105 * sin(i * 3.92)
            cube(
                (3.27 - z * 0.079) * sin(b),
                -(2.89 - z * 0.063) * cos(b),
                z + i * 0.22,
                0.477,
                0.096,
                0.19,
                pick(["ead09e", "f4ca95", "edcda1"]),
                b,
            )
    # Warm occlusion under the eave.
    for i, pt in enumerate(verts):
        if pt.z > 1.68:
            m = 1 - 0.56 * min(1, (pt.z - 1.68) / 0.93)
            cols[i] = (*[v * m for v in cols[i][:3]], cols[i][3])
    surface(TIMBER)
    for z, rx, ry, c in [(2.62, 3.125, 2.77, "9f4918"), (2.735, 3.235, 2.86, "71301a")]:
        taper(0, 0, [(z, rx, ry), (z + 0.173, rx, ry)], c, 48)
    surface(1.0)
    h = [2.211, 1.748, 2.03][style]
    cap(0, 0, 3.07, 3.93, h, style, style != 1, 72)
    door(style)
    # A flower vine trails down the sunniest section of the roof.
    for side in [-1, 1] if style == 2 else [1]:
        for i in range(19):
            t = i / 18.0
            a = side * (0.48 + 0.619 * t)
            d = 4.061 + 0.069 * sin(t * 9)
            p = V((d * sin(a), -d * cos(a), 3.41 - 0.774 * t + 0.139 * cos(8 * t)))
            if i > 0:
                beam(last, p, 0.04, "4e801e", n=5)
            last = p
            leaf(*p, a - 1.6 + pi * (i % 2), 0.266, 0.242 if i % 2 else -0.257, pick(LEAVES))
            if i % 4 == 2:
                flower(p.x, p.y - 0.06, p.z, 0.189, pick(BLOOMS))
    # Wall light.
    beam((1.274, -2.57, 1.94), (1.274, -2.979, 1.94), 0.044, WALNUT)
    pot(1.274, -2.949, 1.37, 0.134, 0.381, "ffce5e", n=8)
    pot(1.274, -2.949, 1.307, 0.095, 0.095, oak, 0.17, n=8)
    pot(1.274, -2.949, 1.75, 0.21, 0.2, CINNAMON, 0.053, n=8)
    # Each opening has actual trim and glazing, even at the back of the house.
    for side in [-1, 1]:
        for i, a in enumerate([0.766, 1.817, 2.674]):
            a *= side
            place(3.158 * sin(a), -2.853 * cos(a), 0, a)
            window(-0.09, 0.926, 0.6, style, i != 1)
            if i != 1:
                awning(0, 0.068, 2.128, 0.793, ROOFS[style][0])
    # Dormer nested into the roof.
    place(0, 0)
    archway(0, -4.084, 3.212, 0.747, 0.578, ROOFS[style][1], 1.79)
    archway(0, -4.129, 3.237, 0.662, 0.554, ROOFS[style][2], 0.096)
    window(-4.171, 3.331, 0.563, style, False)
    if style == 1:
        # Little round loft tower with a second, contrasting cap.
        x, y = -1.84, -1.611
        taper(x, y, [(3.298, 1.048, 1.048), (5.249, 0.942, 0.942)], CREAM, 36)
        band(x, y, 5.021, 1.047, 0.21, oak)
        cap(x, y, 5.246, 1.412, 0.981, 0, True, 36)
        place(x, y)
        window(-1.047, 4.331, 0.367, style, False)
    else:
        x, y = -1.97, 0.38
        taper(x, y, [(3.84, 0.421, 0.421), (5.62, 0.473, 0.473, 0.12, -0.15)], "e89452", 24)
        for k in range(4):
            band(
                x - 0.137,
                y + 0.12,
                5.03 + k * 0.199,
                0.52 if k < 3 else 0.588,
                0.127,
                "8d4123" if k < 3 else "b75c33",
            )
        pot(x - 0.137, y + 0.12, 5.74, 0.406, 0.027, "572723", n=24)
    place(0, 0)
    # Short cloth hanging to one side of each front door.
    flag(-1.378, -2.896, 2.115, 1.02, 0.489, wall_y=-2.398)
    for s in [-1, 1]:
        garden(1.94 * s, -2.413, 0.035, 0.687, 7)
        shroom(1.58 * s, -2.874, 0.017, 0.324, style)
        shroom(1.297 * s, -3.03, 0.018, 0.18, 1)
    return detail("Hall" + str(style), smooth=True, reach=0.79)


def houses():
    models = [house(i) for i in range(3)]
    # A low eave frames the initial view. Duplicate houses share the mesh.
    for n, (x, y, a) in enumerate(
        [
            (-10.37, 5.173, 0.39),
            (10.32, 5.339, -0.39),
            (-18.83, -1.7, 1.18),
            (19, -1.15, -1.15),
            (-15, -16, 2.21),
            (15, -16, -2.29),
            (16.94, -29.1, 2.97),
            (19, -21, -2),
            (-19.41, 16.45, 0.53),
            (17.5, 17, -0.5),
            (-10.84, 17.88, 0.14),
        ]
    ):
        block(x, y, 6.68, 5.89, 5.6, a)
        obj = models[n % 3]
        if n < 3:
            obj.location = (x, y, 0)
            obj.rotation_euler.z = a
        else:
            copy(obj, x, y, a)
        place(x, y, 0, a)
        # Bronze wall lanterns.
        flame(1.274, -2.961, 1.559, 0.105)


def crown(x, y, z, r, palette):
    # Scalloped canopy with a continuous light gradient. The tips of the
    # overlapping leaf sprays break up the edge without a field of spheres.
    leaves, indices = ico(4)
    v = []
    tint = []
    for a, b, c in leaves:
        t = 1 + u(-0.06, 0.061) + 0.056 * sin(a * 9 + 3 * b) * cos(c * 10)
        v.append((x + a * r * t, y + b * r * t, z + c * r * 0.941 * t))
        tint.append((1.02 + 0.59 * c - 0.35 * a) * u(0.79, 1.31))
    add(v, indices, palette[0], tint)
    for i in range(220):
        a = i * 2.398
        h = -0.87 + i * 0.00845
        w = sqrt(1 - h * h)
        dx = w * cos(a)
        dy = w * sin(a)
        normal = V((dx, dy, h))
        tangent = V((-sin(a), cos(a), 0))
        bitangent = normal.cross(tangent)
        root = V((x, y, z)) + normal * (r * (0.953 + 0.051 * sin(dx * 9 + 3 * dy) * cos(h * 10)))
        shine = h - 0.55 * dx - 0.38 * dy + u(-0.18, 0.18)
        col = palette[1 if shine > 0.73 else 2 if shine < -0.42 else 0]
        for j in [-1, 0, 1]:
            q = r * u(0.092, 0.186)
            udir = tangent * cos(i * 7 + j * 0.58) + bitangent * sin(i * 7 + j * 0.58)
            side = udir.cross(normal) * q * 0.395
            tip = root + (normal * 0.667 + udir) * q
            mid = (tip + root) * 0.5
            strip = [root, mid - side, tip, mid + side]
            if (strip[1] - root).cross(tip - root).dot(normal) < 0:
                strip.reverse()
            add(strip, [(0, 1, 2, 3)], col, [0.81, 1.031, 1.33, 1.0])


def tree_model(kind):
    begin()
    surface(BARK)
    bark = "f6e7c0"
    foliage = [
        ("64ac29", "b3ee30", "35972b"),
        ("429b2b", "99dd28", "217441"),
        ("ec8321", "ffc930", "d8610c"),
    ][kind]
    taper(
        0,
        0,
        [
            (-0.05, 0.54, 0.47),
            (0.23, 0.37, 0.34),
            (1.2, 0.269, 0.27, 0, 0.053),
            (2.7, 0.211, 0.223, 0.045, -0.219),
            (4.7, 0.079, 0.126, 0.129, 0.06),
        ],
        bark,
        16,
    )
    for k in range(12):
        z = 0.21 + k * 0.178
        a = k * 2.52
        w = 0.346 - 0.064 * z
        dx = 0.06 - 0.16 * abs(z - 1)
        for m in range(3):
            t = a + 0.24 * m
            beam(
                (dx + w * sin(t), -w * cos(t), z),
                (dx + w * sin(t + 0.285), -w * cos(t + 0.285), z - 0.016),
                0.016,
                "996741",
                0.017,
                4,
            )
    for i in range(6):
        a = i * 2.39
        beam((0, 0, 0.48), (0.83 * cos(a), 0.74 * sin(a), 0.02), 0.19, bark, 0.059, 7)
    for x, y, z in [(-1.29, 0.21, 3.46), (1.14, -0.32, 3.79), (-0.23, 0.56, 4.26)]:
        a = (0.53 * x, 0.49 * y, z - 1.43)
        beam((-0.034, 0, z - 2.07), a, 0.17, bark, 0.14, 10)
        beam(a, (x, y, z), 0.14, bark, 0.084)
    surface(1.0)
    for dx, dy, z, r in [
        (-1.29, 0.12, 3.62, 1.235),
        (1.11, 0.11, 3.96, 1.353),
        (0.03, 0.28, 4.95, 1.669),
        (-0.12, -0.67, 3.72, 1.42),
    ]:
        crown(dx, dy, z, r, foliage)
    garden(0, 0, 0.03, 0.968, 9)
    shroom(0.52, -0.42, 0, 0.333, 0)
    return village_mesh("Birch" + str(kind))


def orchard():
    trees = [tree_model(i) for i in range(3)]
    sites = [
        (-4.35, 7.36, 0.76),
        (4.61, 7.699, 0.74),
        (12.3, -4.41, 0.93),
        (-5.66, -10.03, 0.81),
        (6.75, -11.4, 0.92),
        (-13.6, -3.73, 0.87),
        (14.22, 12.41, 0.94),
        (2.78, 18.71, 0.97),
        (-16.47, 10.81, 0.91),
        (8.7, 16, 0.83),
        (19.26, -9.31, 1.0),
        (-19.1, -7, 0.76),
        (-11.95, -32.93, 1.0),
        (12.61, -36.1, 1.04),
        (-9.3, -43.94, 0.765),
        (10.3, -45, 0.82),
        (12.628, -39.64, 0.76),
        (-12.348, -38.64, 0.71),
    ]
    for k, (x, y, s) in enumerate(sites):
        t = k % 2 if k not in [4, 6, 11, 16] else 2
        block(x, y, 0.72 * s, 0.72 * s, 4 * s)
        if k in [0, 1, 4]:
            obj = trees[t]
            obj.location = (x, y, 0)
            obj.scale = (s,) * 3
        else:
            copy(trees[t], x, y, k * 2.41, scale=s)
    for x in [-25, 25]:
        for j in range(7):
            copy(trees[j % 2], x, -19 + j * 6.1, j * 2.2, scale=u(0.614, 0.96))


def postbox(x, y):
    surface(TIMBER)
    pot(x, y, 0, 0.084, 1.02, oak)
    cube(x, y, 1.09, 0.734, 0.509, 0.398, "cb2015")
    surface(1.0)
    beam((x, y - 0.237, 1.287), (x, y + 0.239, 1.287), 0.361, "ed3321", n=28)
    cube(x, y - 0.272, 1.24, 0.52, 0.055, 0.091, "6b1920")
    cube(x, y - 0.298, 1.305, 0.555, 0.074, 0.041, "f4a735")
    cube(x, y - 0.267, 1.076, 0.32, 0.026, 0.168, "ffefce")
    for s in [-1, 1]:
        line((x, y - 0.296, 1.061), (x + 0.147 * s, y - 0.296, 1.153), 0.013, "d07541")
    beam((x + 0.385, y, 1.174), (x + 0.385, y, 1.805), 0.03, "80432b")
    cube(x + 0.523, y, 1.73, 0.28, 0.064, 0.169, "ffc227")


def spring():
    # Mushroom spring with a turquoise pool and a ring of falling water.
    begin()
    x, y = 6.64, 1.77
    block(x, y, 2.91, 2.9, 3.9, -0.52)
    place(x, y, 0, -0.52)
    surface(MASON)
    band(0, 0, 0, 1.62, 0.26, "cba57b")
    band(0, 0, 0.23, 1.517, 0.37, "f3deb0")
    band(0, 0, 0.55, 1.59, 0.132, "ba855a")
    surface(1.0)
    pot(0, 0, 0.666, 1.485, 0.071, "22cdda", n=48)
    for i in range(24):
        a = i * tau / 24
        cube(1.512 * sin(a), -1.512 * cos(a), 0.717, 0.388, 0.208, 0.17, pick(stones), a)
    for k in range(8):
        a = k * tau / 8 + 0.16
        pts = []
        for j in range(12):
            t = j / 11
            r = 0.42 + 0.769 * t
            pts.append((r * cos(a), r * sin(a), 1.634 + t * 0.998 - t * t * 1.89))
        frame(pts, 0.03, "82f9fa")
        for j in range(4):
            r = u(1.09, 1.28)
            ball(
                r * cos(a) + u(-0.075, 0.075),
                r * sin(a) + u(-0.062, 0.062),
                u(0.742, 0.931),
                0.049,
                0.046,
                0.065,
                "dffafb",
            )
    taper(
        0, 0, [(0.73, 0.61, 0.61), (1.01, 0.368, 0.368), (1.52, 0.32, 0.32), (1.76, 0.601, 0.601)], CREAM, 24
    )
    band(0, 0, 1.573, 0.69, 0.167, gold)
    taper(0, 0, [(1.66, 0.423, 0.423), (2.67, 0.282, 0.282)], "f8db9a", 24)
    cap(0, 0, 2.56, 1.107, 0.977, 0, True, 36)
    garden(0, 0, 1.716, 0.51, 7)
    for s in [-1, 1]:
        flame(0.553 * s, -0.23, 1.84, 0.073)
    # Supports on the front side keep the cloth outside the basin.
    for i in [-1, 1]:
        pot(i * 0.609, -1.891, 0.02, 0.051, 1.26, "965125")
        ball(i * 0.609, -1.891, 1.32, 0.1, 0.1, 0.1, gold, 2)
    flag(0, -1.891, 1.26, 0.733, 0.935)
    village_mesh("Spring")


def fences():
    begin()
    for x, y, a in [
        (-6.25, -5.21, -0.68),
        (-3.13, 15, 0.42),
        (12, -9, 0.72),
        (17, 6, -0.7),
        (-17, 12, 0.94),
        (3.65, -15, 0.62),
    ]:
        place(x, y, 0, a)
        block(x, y, 4.39, 0.23, 0.89, a)
        surface(TIMBER)
        for z in [0.327, 0.744]:
            cube(0, 0, z, 4.425, 0.157, 0.119, "ae6f3b")
        for k in range(9):
            t = (k - 4) * 0.5
            h = u(0.886, 1.024)
            cube(t, -0.117, h * 0.5, 0.316, 0.12, h, "fff0ca")
            taper(t, -0.117, [(h - 0.015, 0.22, 0.09), (h + 0.19, 0.01, 0.01)], "f9ecba", 4)
            for z in [0.327, 0.744]:
                ball(t, -0.185, z, 0.028, 0.022, 0.028, "895340")
        surface(1.0)
        for j in range(3):
            garden(j * 1.43 - 1.5, -0.335, 0, 0.54, 4)
    for x, y, a in [(-6.35, 2, 0.32), (9, -5, -1), (-14, -5, 0.41), (-3, -15, 0.58), (2.98, 12.92, -0.46)]:
        place(x, y, 0, a)
        block(x, y, 0.41, 0.41, 2.7)
        pot(0, 0, 0, 0.114, 3.12, wood, 0.077)
        ball(0, 0, 3.23, 0.117, 0.117, 0.169, gold, 2)
        line((0, 0, 2.07), (0.73, 0, 2.91), 0.049, wood)
        line((-0.23, 0, 2.92), (1.337, 0, 2.92), 0.064, wood)
        flag(0.731, 0, 2.874, 1.56, 0.798, True)
        garden(0, 0, 0, 0.512, 5)
    for x, y in [(-3.67, 1.87), (-8, -15), (11, -7), (-12.62, 13), (6, 18)]:
        place(x, y)
        block(x, y, 1.62, 1.62, 1.28)
        for i in range(15):
            a = i * tau / 15
            ball(cos(a) * 0.857, sin(a) * 0.81, 0.1, 0.232, 0.198, 0.18, pick(stones), 2)
        ball(0, 0, 0.225, 0.901, 0.807, 0.272, "599f27", 2)
        garden(0, 0, 0.177, 0.81, 14)
        postbox(0, 0)
        shroom(-0.497, -0.26, 0.3, 0.355)
        shroom(0.413, -0.393, 0.309, 0.223, 1)
        flame(0.21, -0.118, 1.612, 0.071)
    for x, y in [
        (-7.26, 0.846),
        (-8.12, 0.904),
        (11.83, 1.235),
        (-16, 6.72),
        (15, -2),
        (-7.21, -3.12),
        (6.19, -10),
        (-10.95, 1.518),
    ]:
        place(0, 0)
        block(x, y, 0.78, 0.78, 1)
        barrel(x, y)
    village_mesh("Gardens")


def cart(x, y, a):
    begin()
    place(x, y, 0, a)
    block(x, y, 2.31, 3.14, 1.65, a)
    surface(TIMBER)
    for k in range(7):
        cube((k - 3) * 0.264, 0, 0.674, 0.256, 2.68, 0.159, pick(woods))
    for i in [-1, 1]:
        for j in range(3):
            cube(i * 0.92, 0, 0.81 + j * 0.211, 0.118, 2.68, 0.194, pick(woods))
            cube(0, i * 1.288, 0.81 + j * 0.211, 1.85, 0.097, 0.194, pick(woods))
        for j in [-1, 1]:
            cube(i * 0.92, 1.264 * j, 0.924, 0.169, 0.195, 1.036, wood)
            X = i * 1.106
            Y = 0.79 * j
            for k in range(14):

                def p(l):
                    return (X, Y + cos(l * tau / 14) * 0.608, 0.62 + sin(l * tau / 14) * 0.608)

                line(p(k), p(k + 1), 0.076, wood)
                if k % 2 == 0:
                    line((X, Y, 0.62), p(k), 0.053, "c4722c")
            beam((X - 0.156, Y, 0.62), (X + 0.156, Y, 0.62), 0.147, gold)
    surface(1.0)
    for j in range(4):
        for i in range(3):
            pumpkin((i - 1) * 0.58, (j - 1.5) * 0.586, 1.396 + u(-0.09, 0.09), 0.359)
    for j in range(3):
        pumpkin(u(-0.44, 0.42), j * 0.693 - 0.7, 1.79, 0.407)
    village_mesh("PumpkinCart")


def pumpkin(x, y, z, r):
    col = pick(["f89011", "eb570b", "ffb415"])
    for i in range(8):
        a = i * tau / 8
        ball(x + 0.496 * r * cos(a), y + 0.496 * r * sin(a), z, r * 0.543, r * 0.51, r * 0.724, col, 2)
    beam((x, y, z + 0.38 * r), (x + 0.09, y, z + 1.01 * r), 0.077, "62781e", 0.044)
    leaf(x, y, z + r * 0.62, u(0, tau), 0.76 * r, 0.16 * r, "8bb223")


def bridge():
    begin()
    for s in [-1, 1]:
        # Keep the crossing flush with the play plane.
        block(3.92 * s, 10.94, 4.04, 2.83, 0.22)
        block(1.64 * s, 10.94, 0.19, 3.868, 0.79)
        for k in range(18):
            a = k * pi / 17
            x = s * (4.47 + 1.42 * sin(a))
            y = 10.94 - 1.4 * cos(a)
            ball(x, y, 0.037, 0.261, 0.247, 0.171, pick(stones), 2)
            if k % 3 == 0:
                rosette(x, y, 0.082, 0.465)
        for k in range(8):
            x = s * (1.944 + 0.326 * k)
            for y in [9.568, 12.32]:
                ball(x, y, 0.06, 0.262, 0.202, u(0.133, 0.309), pick(stones), 2)
        for i in range(7):
            x = s * u(2.19, 5.13)
            y = u(10.22, 11.71)
            pot(x, y, 0.014, u(0.183, 0.38), 0.016, "6ebe39")
            if i % 2 == 0:
                flower(x, y, 0.051, 0.223, "ff8eb0")
        surface(TIMBER)
        for k in range(4):
            y = 8.988 + 1.301 * k
            pot(1.597 * s, y, 0, 0.119, 1.083, oak)
            band(1.597 * s, y, 0.924, 0.152, 0.162, HONEY, 12)
            ball(1.597 * s, y, 1.145, 0.132, 0.123, 0.161, "f58918", 2)
        for h in [0.415, 0.843]:
            cube(1.598 * s, 10.94, h, 0.118, 3.964, 0.119, "d36121")
        surface(1.0)
    surface(TIMBER)
    for k in range(17):
        cube(0, 8.841 + k * 0.267, -0.032, 3.329, 0.249, 0.081, pick(woods))
        for s in [-1, 1]:
            ball(1.38 * s, 8.841 + k * 0.267, 0.009, 0.051, 0.049, 0.012, "5e321b")
    for s in [-1, 1]:
        cube(1.587 * s, 10.978, 0.067, 0.154, 4.548, 0.145, "934220")
    village_mesh("LilyBridge")


def bank(angle, n):
    # Low turf-topped stone banks along the water.
    if n in [1, 3]:
        copy(bpy.data.objects["MeadowBank0"], 0, 0, angle)
        return
    begin()
    place(0, 0, 0, angle)
    for s in [-1, 1]:
        start = 3.34 if n == 2 else 0
        length = 24 - start
        cube(s * (start + length * 0.5), 23.28, 0.37, length, 1.1, 0.773, "787c83")
        for i in range(int(length * 1.5) + 1):
            x = s * (start + i * 0.668)
            for j in range(2):
                ball(x + 0.15 * j, 23.28, 0.152 + j * 0.385, 0.531, 0.721, 0.324, pick(stones), 2)
            ball(x, 23.262, 0.774, 0.725, 0.924, 0.252, pick(["83c938", "75bb23", "80c132"]), 2)
            for j in range(7):
                X = x + j * 0.095
                for side in [1, -1]:
                    h = u(0.092, 0.282)
                    y = 23.28 + side * 0.778
                    add(
                        [
                            (X - 0.12, y, 0.846),
                            (X, y + side * 0.099, 0.806 - h),
                            (X + 0.12, y, 0.842),
                            (X + 0.025, y - 0.226 * side, 0.994),
                        ],
                        [(0, 1, 2, 3)],
                        pick(LEAVES),
                        [1, 0.76, 1, 1.53],
                    )
            if i % 3 == 0:
                flower(x, 22.714, 1.016, 0.148, pick(BLOOMS))
            for j in range(3):
                leaf(x, 22.614, 0.83, u(0, tau), 0.304, 0.381, pick(LEAVES))
    village_mesh("MeadowBank" + str(n))


def gate():
    begin()
    for s in [-1, 1]:
        x = 4.412 * s
        block(x, -24, 2.27, 2.24, 4.93)
        place(x, -24)
        taper(
            0,
            0,
            [(0, 1.231, 1.231), (1.114, 1.13, 1.13), (3.158, 0.936, 0.936), (3.894, 1.024, 1.024)],
            CREAM,
            36,
        )
        for z, r in [(0, 1.296), (0.39, 1.224), (2.117, 1.108), (3.68, 1.169)]:
            band(0, 0, z, r, 0.219, "b46c2b")
        cap(0, 0, 4.056, 1.693, 1.262, 0 if s < 0 else 1, True, 36)
        window(-1.023, 2.515, 0.44, 0)
        flag(0, -1.296, 1.997, 1.504, 0.846, wall_y=-0.86)
        flame(-s * 1.112, -0.385, 2.211, 0.11)
        for j in [-1, 1]:
            garden(j * 0.873, -0.843, 0, 0.641)
        place(0, 0)
        for i in range(11):
            x = s * u(9.1, 11.62)
            y = -28.0 - 1.56 * i
            block(x, y, 0.89, 0.761, 1.26)
            ball(x, y, 0.138, 0.69, 0.654, 0.52, pick(LEAVES), 2)
            garden(x, y, 0.236, 0.737, 6)
            if i == 5:
                postbox(x, y)
                flame(x, y, 1.697, 0.094)
            elif i % 3 == 0:
                shroom(x, y, 0.319, 0.714, 1 if i % 2 else 0)
            else:
                pumpkin(x, y, 0.71, 0.461)
        # Bluffs at the edge of the southern clearing.
        for i in range(40):
            y = -25.0 - i * 0.501
            x = s * (12.533 + 0.23 * sin(y * 1.06))
            ball(x, y, 0.097, 0.747, 0.538, 0.46, pick(stones), 2)
            ball(x, y, 0.34, 0.651, 0.57, 0.351, pick(LEAVES), 2)
    for j in range(48):
        x = (j - 24) * 0.545
        ball(x, -44.762, 0.01, 0.634, 0.562, 0.419, pick(stones), 2)
        if j % 3 == 0:
            rosette(x, -44.467, 0.18, 0.461)
    village_mesh("HoneyGate")


def meadow():
    # Scatter in local batches to keep hidden patches outside the draw list.
    for by in range(-45, 23, 12):
        for bx in range(-24, 24, 12):
            begin()
            for k in range(146):
                x, y = u(bx, bx + 12), u(by, by + 12)
                if abs(x) > 21.96 or y > 22.01 or y < -44 or (y < -23 and abs(x) > 11.8):
                    continue
                if abs(x) < 6.34 and 8.9 < y < 13.08:
                    continue
                road = min(abs(x - y), abs(x + y)) * 0.707
                if y < -7.5:
                    road = abs(x - 0.97 * sin(0.56 * y))
                if road < 2.04 or hypot(x, y) < 4.442:
                    continue
                if abs(x - 0.97 * sin(0.56 * y)) < 1.56 and -8.7 < y < 0:
                    continue
                if any(hypot(x - lx, y - ly) < 3.32 for lx, ly, *_ in obs[:11]):
                    continue
                if y > 2 and abs(x) < 1.548:
                    continue
                if k % 14 == 0 and road > 2.59:
                    shroom(x, y, 0, u(0.143, 0.313), pick([0, 1]))
                    shroom(x + 0.25, y - 0.15, 0, 0.112, 0)
                elif k % 3 == 0:
                    rosette(x, y, 0, u(0.177, 0.37))
                    for j in range(3):
                        flower(
                            x + u(-0.245, 0.245),
                            y + u(-0.172, 0.172),
                            u(0.157, 0.296),
                            u(0.064, 0.123),
                            pick(BLOOMS),
                        )
                else:
                    for j in range(4):
                        leaf(x, y, 0.02, u(0, tau), u(0.104, 0.312), u(0.093, 0.282), pick(LEAVES))
            if verts:
                village_mesh("Wildflowers", False)


def shoreline():
    # Lily rafts and rock gardens sit beyond the playable banks.
    begin()
    for side in [-1, 1]:
        for i in range(9):
            x = side * (u(27.6, 32.1) if i < 6 else u(16.5, 21.1))
            y = -17 + i * 6.46 if i < 6 else -34 - (i - 6) * 5.6
            place(x, y)
            for k in range(5):
                a = k * 2.39
                r = u(0.48, 1.0)
                ball(r * cos(a), r * sin(a), -0.094, r * 0.891, r * 0.72, r * 0.941, pick(stones), 2)
            ball(0, 0, 0.355, 0.847, 0.719, 0.388, "5caa2a", 2)
            garden(0, 0, 0.525, 0.665, 5)
            shroom(-0.07, 0, 0.695, 0.516, i % 2)
            shroom(0.356, -0.306, 0.572, 0.257, 1)
    for j in range(61):
        if j < 20:
            x, y = u(-15.6, 15.6), u(-50.17, -45.937)
        else:
            y = u(-44, 20)
            x = (-1) ** j * ((13.6 if y < -26.0 else 26.0) + u(1.094, 4.5))
        place(x, y)
        for k in range(4):
            dx, dy = cos(2.4 * k) * 0.477, sin(2.4 * k) * 0.477
            r = u(0.241, 0.578)
            pot(dx, dy, 0.01 + k * 0.009, r, 0.013, pick(["3ebd63", "61c444", "96d540"]))
            if k == 3:
                flower(dx, dy, 0.087, 0.225, pick(["ff759a", "fff7e7"]))
    village_mesh("WaterGarden")


houses()
orchard()
bridge()
spring()
fences()
cart(-10.146, -2.69, -0.78)
cart(10.91, -1.371, 0.431)
for i in range(4):
    bank(i * pi / 2, i)
gate()
meadow()
assert len(fires) == 22
shoreline()
