# Coordinates in sheet units with the origin between the feet.
segments = [
    lathe(
        [
            (298, 61, 46, 0, 0),
            (348, 68, 55, 0, -1),
            (377, 64, 52, 0, -2),
            (413, 60, 47, 0, 0),
            (442, 68, 52, 0, 1),
            (469, 82, 46, 0, 2),
            (479, 72, 41, 0, 3),
            (487, 49, 35, 0, 1),
            (495, 24, 24, 0, 1),
            (540, 24, 24, 0, 0),
        ]
    )
]
for s in [-1, 1]:
    segments.append(
        lathe(
            [
                (263, 20, 25, 144 * s, -8),
                (302, 26, 27, 141 * s, -6),
                (320, 24, 25, 137 * s, -4),
                (347, 30, 28, 121 * s, -2),
                (366, 29, 28, 110 * s, 0),
                (389, 23, 24, 99 * s, 0),
                (424, 28, 27, 78 * s, 0),
                (453, 29, 28, 66 * s, 0),
                (475, 27, 26, 55 * s, 0),
                (482, 16, 17, 50 * s, 0),
            ]
        )
    )
    segments.append(
        lathe(
            [
                (241, 15, 18, 141 * s, -9),
                (248, 26, 25, 148 * s, -11),
                (261, 39, 33, 150 * s, -12),
                (279, 40, 37, 150 * s, -11),
                (306, 32, 33, 145 * s, -8),
                (328, 19, 25, 136 * s, -4),
            ]
        )
    )
    for i in range(4):
        segments.append(ell((150 - 1 * i) * s, -31 + 14 * i, 254 + i * 2, 19, 11, 16))
    segments.append(ell(122 * s, -34, 268, 13, 14, 23))
    segments.append(ell(125 * s, -31, 283, 16, 17, 20))
    # Knees, calves and toes
    segments.append(
        lathe(
            [
                (18, 26, 34, 84 * s, 1),
                (40, 29, 34, 83 * s, 0),
                (66, 28, 30, 81 * s, 0),
                (100, 34, 37, 77 * s, 1),
                (129, 36, 37, 71 * s, 0),
                (187, 32, 34, 62 * s, 0),
            ]
        )
    )
    segments.append(
        lathe(
            [
                (2, 39, 48, 91 * s, -19),
                (4, 45, 56, 92 * s, -20),
                (18, 47, 60, 94 * s, -20),
                (30, 42, 56, 93 * s, -18),
                (41, 32, 45, 87 * s, -8),
                (58, 27, 31, 82 * s, 0),
            ]
        )
    )
    for i in range(5):
        segments.append(ell((72 + i * 14) * s, -74 + 4 * i, 14, 11.9 - i * 0.92, 28 - i * 1.8, 14 - i * 0.69))
torso = union(segments, "Body", skin, 1.20, 7)
for v in torso.data.vertices:
    x, y, z = v.co / K
    if z > 190:
        v.co.z -= 7 * K
    if z < 128:
        v.co.x += K * (y * 0.23 if x < 0 else -y * 0.07) * smooth((128 - z) / 85.0)
        v.co.y += K * (18 if x < 0 else -11) * smooth((128 - z) / 85.0)

for v in torso.data.vertices:
    x, y, z = v.co / K
    if y < 0 and 345 < z < 464:
        v.co.y += K * (
            3.3 * exp(-((x / 2.4) ** 2) - ((z - 355) / 3.0) ** 2)
            - 2 * exp(-(((abs(x) - 30) / 27) ** 2) - ((z - 433) / 15) ** 2)
        )
parts = [
    lathe(
        [
            (238, 3, 21, 0, 0),
            (250, 43, 45, 0, 0),
            (286, 87, 60, 0, 0),
            (320, 81, 59, 0, 0),
            (338, 66, 51, 0, 0),
        ],
        trunks,
    )
]
for s in [-1, 1]:
    parts.append(
        lathe(
            [
                (147, 60, 64, 72 * s, 0, 12 * s),
                (161, 62, 65, 70 * s, 0, 12 * s),
                (209, 56, 61, 62 * s, 0, 8 * s),
                (256, 54, 59, 51 * s, 0, 5 * s),
                (303, 49, 55, 42 * s, 0),
                (337, 38, 52, 33 * s, 0),
            ],
            trunks,
        )
    )
shorts = union(parts, "Shorts", trunks, 1.37, 18)
for v in shorts.data.vertices:
    x, y, z = v.co / K
    if abs(y) > 19 and z > 234:
        k = smooth((z - 234) / 59) * smooth((359 - z) / 11)
        target = 61 * sqrt(max(0.02, 1 - (x / 91) ** 2))
        v.co.y += K * k * (copysign(target, y) - y)
    if y < -10:
        u = abs(x)
        v.co.y += (
            K
            * smooth((z - 255) / 25)
            * smooth((325 - z) / 15)
            * 2.6
            * exp(-(((u + (z - 285) * 0.45 - 76) / 3.4) ** 2))
        )
        v.co.y += (
            K
            * smooth((-y - 10) / 28)
            * (
                2.9
                * sin(0.237 * (z - 0.49 * u))
                * exp(-(((z - 213 - 0.49 * u) / 23) ** 2) - ((u - 46) / 27) ** 2)
                + 1.9 * sin(0.24 * u + 0.07 * z) * exp(-(((z - 298) / 22) ** 2))
            )
        )
    if abs(y) > 28 and z > 238:
        v.co.y -= copysign(
            K * (3 * exp(-((x / 2) ** 2)) + 1.4 * sin(x * 0.38 + 0.045 * z) * smooth((z - 285) / 40)), y
        )
for s in [-1, 1]:
    for z, m in [(142, stripe), (153, trunks), (163, stripe)]:
        part = lathe(
            [
                (
                    z + h,
                    66 - (z - 143) * 0.113 + dr,
                    69 - (z - 143) * 0.082 + dr,
                    s * (71 - (z - 143) * 0.157),
                    0,
                    13 * s,
                )
                for h, dr in [(0, -2), (0.55, 0.7), (2, 1.5), (9.8, 1), (11, -0.5), (12, -2)]
            ],
            m,
            64,
            "Hem",
        )
lathe(
    [
        (z, w, d, 0, 0)
        for z, w, d in [
            (312, 70, 57),
            (315, 77, 65),
            (322, 78, 66),
            (330, 74, 65),
            (332, 73, 64),
            (334, 76, 65),
            (342, 77, 65),
            (350, 75, 63),
            (353, 70, 56),
            (350, 64, 50),
        ]
    ],
    belt,
    80,
    "Waist",
    2,
)
for o in list(scene.objects):
    if o.name.startswith("Hem"):
        for v in o.data.vertices:
            x, y, z = v.co / K
            v.co.z += K * (7 * ((abs(x) - 70) / 64) ** 2 - 5)
for s in [-1, 1]:
    rope(
        [
            (0, -68, 333),
            (13 * s, -74, 329),
            (25 * s, -77, 310),
            (23 * s, -77, 301),
            (17 * s, -78, 298),
            (9 * s, -78, 306),
            (2 * s, -78, 330),
        ],
        3.6,
        string,
    )
    rope([(0, -72, 332), (6 * s, -79, 316), (12 * s, -79, 282)], 3.4, string)
    ell(12 * s, -79, 277, 4, -0 + 4, 8, bead)
    ell(12 * s, -79, 282, 4.8, 4.8, 2.5, bead)
ell(0, -78, 332, 6.5, 6, 9, string)
for v in shorts.data.vertices:
    x, y, z = v.co / K
    if z > 304:
        r = 1 - 0.19 * smooth((z - 304) / 17)
        v.co.x *= r
        v.co.y *= r
