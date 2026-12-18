headstart = set(scene.objects)
# Cross-sections run from the small chin to the crown. The cheek and nose
# relief are used by both the head and the curved inlays for the eyes.
profile = [
    (470.3, 1, 4, -64),
    (469, 15, 38, -61),
    (466, 33, 70, -53),
    (461, 59, 97, -45),
    (455, 79, 115, -38),
    (448, 94, 130, -33),
    (440, 106, 138, -30),
    (432, 115, 146, -27),
    (421, 124, 152, -24),
    (410, 130, 156, -22),
    (399, 135, 160, -21),
    (379, 143, 167, -17),
    (356, 149, 174, -13),
    (333, 154, 179, -10),
    (303, 163, 185, -7),
    (250, 187, 180, 0),
    (205, 182, 165, 3),
    (160, 155, 148, 6),
    (111, 95, 101, 11),
    (85, 55, 49, 13),
]
for _ in range(2):
    profile = (
        [profile[0]]
        + [mix(a, b, t) for a, b in zip(profile, profile[1:]) for t in (0.25, 0.75)]
        + [profile[-1]]
    )


def relief(x, v):
    return (
        6.2 * exp(-(((abs(x) - 76) / 40) ** 2) - ((v - 380) / 36) ** 2)
        - 3.3 * exp(-(((abs(x) - 79) / 47) ** 2) - ((v - 417) / 21) ** 2)
        - 2.6 * exp(-(((x + 2) / 11) ** 2) - ((v - 412) / 4.8) ** 2)
        - 2 * exp(-(((x + 1) / 28) ** 2) - ((v - 437) / 14) ** 2)
    )


faceobj = lathe(
    [(256 - v, w, d, 0, y) for v, w, d, y in profile],
    mat("Warm face", "ffddc2", 0.7, 0.05, 0.444),
    256,
    sub=0,
)
for vert in faceobj.data.vertices:
    x, y, z = vert.co / K
    if y < -46:
        vert.co.y += K * relief(x, 256 - z) * smooth((-46 - y) / 35)


def point(x, v, layer):
    x -= 440
    v -= 1
    for a, b in zip(profile, profile[1:]):
        if v >= b[0]:
            _, w, d, y = mix(a, b, (v - a[0]) / (b[0] - a[0]))
            return (x, y - d * sqrt(max(0.0, 1 - (x / w) ** 2)) + relief(x, v) - layer, 256 - v)


for s in [-1, 1]:
    lathe(
        [
            (256 - v, w, d, x * s, y)
            for v, w, d, x, y in [
                (394, 4, 9, 146, -15),
                (387, 12, 26, 150, -11),
                (365, 19, 30, 159, -11),
                (336, 14, 25, 169, -7),
                (315, 5, 11, 168, -5),
            ]
        ],
        skin,
        50,
    )
# Layer the eye shapes on the face in sheet coordinates.
eye = mat("Painted features", None, 0.69, 0.007, 0.721)


def region(x1, x2, edges, depth, col, n=72, rows=20):
    pts = []
    colors = []
    for j in range(n + 1):
        u = 0.5 - 0.5 * cos(pi * j / n)
        x = x1 + u * (x2 - x1)
        l, h = edges(x, u)
        for i in range(rows + 1):
            t = i / rows
            y = l + (h - l) * t
            pts.append(point(x, y, depth))
            colors.append(col(x, y, u, t) if callable(col) else rgb(col))
    band(pts, colors, rows + 1, eye, True, 0)


def oval(x, y, rx, ry, depth, col, skew=0):
    def edge(X, u):
        r = ry * sqrt(max(0.00001, 1 - (2 * u - 1) ** 2))
        return y + skew * (2 * u - 1) - r, y + skew * (2 * u - 1) + r

    region(x - rx, x + rx, edge, depth, col, 40, 14)


def spline(p):
    def sample(x):
        if x <= p[0][0]:
            return p[0][1]
        for i, (a, b) in enumerate(zip(p, p[1:])):
            if x <= b[0]:
                prev = p[max(i - 1, 0)]
                c = p[min(i + 2, len(p) - 1)]
                k = b[0] - a[0]
                t = (x - a[0]) / k
                m = k * (b[1] - prev[1]) / (b[0] - prev[0])
                n = k * (c[1] - a[1]) / (c[0] - a[0])
                return a[1] + (b[1] - a[1]) * smooth(t) + t * (1 - t) * ((1 - t) * m - t * n)
        return p[-1][1]

    return sample


def patch(top, btm, d, c):
    a = spline(top)
    b = spline(btm)
    region(top[0][0], top[-1][0], lambda x, u: (a(x), b(x)), d, c)


def brown(x, y, u, t):
    v = smooth((y - 351) / 54)
    c = mix(rgb("130909"), rgb("813d29"), v * v * v)
    return tint(c, 0.71 + 0.29 * sin(pi * u) + 0.046 * cos(u * 42))


def white(x, y, u, t):
    return mix(rgb("605b5d"), rgb("ece8ea"), smooth((t + 0.03) * 1.06))


liner = lambda x, y, u, t: mix(rgb("291c18"), rgb("160f0f"), t)
patch(
    [(316, 352), (321, 346), (356, 345), (386, 353), (398, 362), (400, 374)],
    [
        (316, 352),
        (317, 371),
        (322, 390),
        (338, 402),
        (353, 408),
        (372, 409),
        (387, 407),
        (395, 401),
        (399, 390),
        (400, 374),
    ],
    1,
    white,
)
patch(
    [(477, 377), (480, 362), (513, 346), (561, 346), (566, 350)],
    [
        (477, 377),
        (479, 392),
        (488, 405),
        (507, 411),
        (528, 410),
        (549, 403),
        (558, 390),
        (564, 369),
        (566, 350),
    ],
    1,
    white,
)
for x, y, glx, gly in [(358.5, 374, 338, 364.5), (520, 375, 498.5, 369.5)]:
    oval(x, y - 3, 31.8, 39.2, 1.8, "1d0e0b")
    oval(x, y - 4, 29.5, 39, 2.3, brown)
    oval(x, y - 1, 15.6, 22.1, 2.8, lambda X, Y, u, t: mix(rgb("100706"), rgb("32120c"), t * t))
    oval(glx, gly, 6.15, 6.4, 3.4, "dddbde", 1.4)
    oval(x + 12, y + 23, 2.6, 4.6, 3.5, lambda X, Y, u, t: mix(rgb("ac7567"), rgb("724133"), t), 3.7)
patch(
    [(304, 334), (319, 331), (346, 333), (374, 340), (392, 349), (401, 359), (404, 371)],
    [
        (304, 334),
        (307, 348),
        (311, 362),
        (315, 374),
        (316, 362),
        (317, 354),
        (323, 349),
        (338, 347),
        (363, 349),
        (386, 356),
        (404, 371),
    ],
    4.1,
    liner,
)
patch(
    [(472, 371), (477, 359), (489, 349), (523, 337), (556, 333), (575, 335)],
    [
        (472, 371),
        (491, 356),
        (523, 349),
        (557, 350),
        (564, 353),
        (565, 363),
        (566, 375),
        (572, 352),
        (575, 335),
    ],
    4.1,
    liner,
)
patch([(373, 341), (394, 350), (405, 362)], [(373, 341), (395, 355), (405, 362)], 4.5, "2a1b16")
patch([(471, 362), (486, 348), (509, 340)], [(471, 362), (486, 353), (509, 340)], 4.5, "2a1b16")
patch([(321, 390), (330, 399), (341, 405)], [(321, 390), (326, 398), (334, 403), (341, 405)], 3.9, "271410")
patch([(541, 406), (551, 398), (560, 390)], [(541, 406), (552, 400), (560, 390)], 3.9, "271410")
patch(
    [(316, 305), (321, 298), (354, 301), (383, 311), (408, 327)],
    [(316, 305), (321, 312), (345, 310), (389, 326), (401, 328), (408, 327)],
    1.7,
    "241510",
)
patch(
    [(472, 327), (507, 306), (544, 296), (566, 303)],
    [(472, 327), (483, 329), (524, 316), (566, 303)],
    1.7,
    "241510",
)
patch(
    [(364, 407), (376, 407), (380, 407)],
    [(364, 407), (366, 426), (371, 443), (372.8, 446), (373, 433), (375, 418), (380, 409)],
    0.64,
    lambda x, y, u, t: mix(rgb("a86652"), rgb("d68e7c"), t),
)
patch(
    [(427, 446), (432, 443.5), (438, 442.7), (444, 443.5), (450, 446.4)],
    [(427, 446), (438, 444.65), (450, 446.4)],
    1.8,
    "632e24",
)
