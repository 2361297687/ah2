headstart = set(scene.objects)
# Registered to the front portrait. Each ring specifies the image row, half
# width, forward pole and centre. Keeping width independent from depth lets
# the jaw taper back to the neck without changing the front silhouette.
profile = [
    (470.3, 1, 78, 76),
    (469, 16, 92, 72),
    (466, 36, 105, 67),
    (461, 58, 118, 60),
    (455, 78, 129, 54),
    (450, 90, 136, 49),
    (447, 96, 139, 46),
    (444, 102, 141.6, 43),
    (441, 107, 144, 40),
    (436, 114, 146.7, 35),
    (429, 121, 149.5, 29),
    (422, 128, 151, 23),
    (417, 131.7, 151.7, 20),
    (413, 134, 152, 18),
    (410, 135.6, 152, 17),
    (405, 138, 151.8, 15),
    (399, 140.5, 151.5, 14),
    (379, 147, 151.2, 10),
    (356, 151, 153, 8),
    (333, 155, 155, 6),
    (303, 163, 158, 4),
    (250, 180, 151, 0),
    (205, 182, 142, -2),
    (160, 155, 121, -5),
    (111, 95, 72, -9),
    (85, 55, 32, -11),
]
for _ in range(2):
    profile = (
        [profile[0]]
        + [mix(a, b, t) for a, b in zip(profile, profile[1:]) for t in (0.25, 0.75)]
        + [profile[-1]]
    )


def face_depth(x, v, width, pole, center):
    # A rounded orbital plane keeps the near iris legible in profile.
    # Blend into the temple and chin without a crease at the side seam.
    u = min(1.0, abs(x) / width)
    c = sqrt(1 - u * u)
    plane = smooth((v - 270) / 63) * smooth((464 - v) / 72)
    arc = 1 - 0.39 * u**2 - 0.61 * (1 - c) ** 3
    base = center + (pole - center) * (c + plane * (arc - c))

    def bump(dx, y, w, h):
        return exp(-((dx / w) ** 2) - ((v - y) / h) ** 2)

    # Socket, gently rounded eye surface and the cheek under the lower lid.
    eye_x = abs(x) - 80
    volume = (
        -4.8 * bump(eye_x, 373, 54, 44)
        + 3.7 * bump(eye_x, 376, 37, 34)
        + 5.2 * bump(abs(x) - 76, 416, 47, 22)
    )
    # Small bridge and tip, then a dip above the compressed lips.
    volume += (
        1.5 * bump(x, 398, 18, 21)
        + 1.6 * bump(x, 410, 14, 10.1)
        - 0.6 * bump(x, 423, 14, 7)
        + 1.4 * bump(x, 436, 17, 5.4)
        + 1.0 * bump(x, 444, 17, 4.1)
        - 0.42 * bump(x, 440, 15, 2.1)
    )
    return base + volume * smooth(c / 0.42)


FACE_SIDES = 192
faceobj = lathe(
    [(256 - v, width, pole - center, 0, -center) for v, width, pole, center in profile],
    mat("Warm face", None, 0.7, 0.05, 0.444),
    FACE_SIDES,
    sub=0,
)
skin_colors = faceobj.data.color_attributes.new(name="Paint", type="FLOAT_COLOR", domain="POINT")
for vert in faceobj.data.vertices:
    v, width, pole, center = profile[vert.index // FACE_SIDES]
    x, y, z = vert.co / K
    cheek = exp(-(((abs(x) - 97) / 49) ** 2) - ((v - 411) / 21) ** 2)
    blush = 0.49 * cheek * smooth((-y - center + 8) / 37)
    skin_colors.data[vert.index].color = (*mix(rgb("ffddc2"), rgb("ff8389"), blush), 1)
    if y < -center:
        vert.co.y = -K * face_depth(x, v, width, pole, center)
    # Continue the chin into the jaw hinge, fading out before the eye inlays.
    lift = smooth((v - 332) / 110) * smooth((vert.co.y / K + 80) / 119)
    vert.co.z += K * 14 * lift


def point(x, v, layer):
    # Every painted layer, including the closed lids, follows the same
    # sculpt. Thin inlays keep the highlights attached at grazing angles.
    x -= 440
    v -= 1
    for a, b in zip(profile, profile[1:]):
        if v >= b[0]:
            _, w, pole, center = mix(a, b, (v - a[0]) / (b[0] - a[0]))
            depth = face_depth(x, v, w, pole, center)
            return (x, -depth - (0.27 + 0.57 * layer), 256 - v)


# Rounded outer rim, recessed bowl and a curved inner ridge. Tilt the
# lobes toward the cheeks so the ears join the skull below the temple.
EAR_SIDES = 48


def ear(side):
    pts, colors, faces = [], [], []
    for row in range(33):
        phi = pi * (row + 0.001) / 32.002
        for j in range(EAR_SIDES):
            theta = -side * tau * j / EAR_SIDES
            r = cos(theta) * sin(phi)
            up = sin(theta) * sin(phi)
            radius = hypot(r, up - 0.04)
            outer = smooth(cos(phi) / 0.38)
            rim = 6 * exp(-(((radius - 0.735) / 0.142) ** 2))
            bowl = exp(-(((r + 0.08) / 0.48) ** 2) - ((up - 0.08) / 0.55) ** 2)
            fold = 4 * exp(-(((r - 0.19 + 0.76 * up**2) / 0.145) ** 2) - (up / 0.45) ** 2)
            lobe = 3 * exp(-(((up + 0.68) / 0.33) ** 2))
            x = 159 + 20 * cos(phi) + 8 * r + 8 * up
            x += outer * (rim - 10 * bowl + fold + lobe)
            y = 13 + r * (29 + 5 * up) + 8 * up
            pts.append((side * x, y, 38 * up - 93))
            colors.append(mix(rgb("ffceb9"), rgb("d16c6e"), outer * bowl * 0.79))
            if row:
                k = (row - 1) * EAR_SIDES + j
                l = (row - 1) * EAR_SIDES + (j + 1) % EAR_SIDES
                faces.append((k, l, l + EAR_SIDES, k + EAR_SIDES))
    return obj("Ear", pts, faces, skin, colors)


ears = [ear(side) for side in (-1, 1)]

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
    c = mix(rgb("130909"), rgb("a6502c"), v * v * v)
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
    oval(x, y - 3, 34.5, 39.2, 1.8, "1d0e0b")
    oval(x, y - 4, 32.2, 39, 2.3, brown)
    oval(x, y - 1, 17.2, 22.8, 2.8, lambda X, Y, u, t: mix(rgb("100706"), rgb("32120c"), t * t))
    oval(glx, gly, 6.8, 7.1, 3.4, "fffaff", 1.4)
    oval(x + 12, y + 23, 2.7, 4.7, 3.5, lambda X, Y, u, t: mix(rgb("deac98"), rgb("99574b"), t), 3.7)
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
    [(427, 443), (432, 440.5), (438, 439.7), (444, 440.5), (450, 443.4)],
    [(427, 443), (438, 441.65), (450, 443.4)],
    1.8,
    "632e24",
)
