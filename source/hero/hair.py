def cubic(a, b, c, d, t):
    r = 1 - t
    return a * r**3 + 3 * b * t * r * r + 3 * c * r * t * t + d * t**3


# Capsule below the separated locks
pts = []
colors = []
for j in range(41):
    for i in range(113):
        a = tau * i / 112
        temples = 0.115 * smooth((0.94 - cos(a)) / 0.39) + 0.052 * exp(-((cos(a) / 0.25) ** 2))
        temples += 0.145 * exp(-(((a - 0.82) / 0.22) ** 2))
        b = 0.002 + (1.727 + temples + 1.008 * smooth((0.57 - cos(a)) / 1.33)) * j / 40
        cut = 1 - 0.21 * exp(-((abs(cos(a)) / 0.23) ** 2) - ((b - 2.16) / 0.31) ** 2)
        # Let the individual points break the silhouette below the nape.
        taper = 1 - 0.045 * smooth((b - 2.15) / 0.56)
        # Restore the two soft peaks either side of the parting.
        x = cut * 209 * sin(b) * sin(a) * taper
        y = 10 - 196 * sin(b) * cos(a) * taper
        crown = 9.6 * exp(-(((abs(x) - 49) / 44) ** 2) - ((y + 8) / 100) ** 2) * smooth((0.87 - b) / 0.32)
        pts.append((x, y, (215 + crown + 8 * smooth((b - 2.25) / 0.45)) * cos(b)))
        # Shading on the underlayer, visible in profile while turning.
        comb = a + 0.18 * sin(1.6 * b)
        strand = 0.84 + 0.095 * cos(14 * comb) + 0.047 * cos(37 * comb) + 0.036 * cos(53 * comb)
        colors.append(tint(mix(rgb("ab7eeb"), rgb("4c247d"), j / 40), strand))
band(pts, colors, 113)


def blade(a, left, right, tip, hue, ridge, back=False):
    pts = []
    colors = []
    for j in range(45):
        t = (j + 0.002) / 44.004
        ax, ay = [cubic(a[i], left[i], left[i + 2], tip[i], t) for i in range(2)]
        bx, by = [cubic(a[i], right[i], right[i + 2], tip[i], t) for i in range(2)]
        for k in range(43):
            u = k / 42
            x = ax + (bx - ax) * u - 444
            z = 256 - ay - (by - ay) * u
            r = sqrt(x * x + z * z)
            ridge_curve = sin(pi * u) ** 0.64
            length = sin(pi * t) ** 0.6
            # Roll the perimeter inwards beneath the adjoining lock.
            d = sqrt(max(16.0, 219**2 - x * x - z * z)) * 1.0
            d += length * (ridge + 26 * ridge_curve - 30) + ridge * 0.31
            d += 0.42 * cos(40 * u + t)
            # Tuck the root edges under the crown in side view.
            top = smooth((z - 143) / 53)
            z += top * (16 * sin(pi * t) ** 0.45 - 11 * (1 - ridge_curve) ** 2)
            d *= 1 - top * 0.14 * (1 - ridge_curve)
            if r > 215:
                d *= 1 - 0.75 * smooth((r - 215) / 15)
            if back:
                p = V((-x, 10 + d, z))
                p = M.Rotation(-0.43, 3, "Z") @ p
                # The rear fan wraps under the swept temple locks.
                p.x *= 1 - 0.095 * smooth((abs(p.x) - 118) / 46) * smooth((100 - p.y) / 74)
            else:
                # Under the side part, the shorter fringe sinks into the cap.
                tuck = smooth((abs(x) - 126) / 53) * smooth((z + 80) / 115)
                if ridge == 1:
                    x *= 1 - 0.08 * smooth((z - 101) / 60)
                elif ridge < 12:
                    x *= 1 - 0.125 * tuck
                    d *= 1 - 0.08 * tuck
                p = V((x, 10 - d, z))
            pts.append(p)
            grain = 0.055 * cos(46 * u + 1.9 * t) + 0.064 * cos(26 * u - 2 * t) + 0.018 * cos(98 * u + 4 * t)
            light = 0.27 * exp(-(((t - 0.41 - 0.025 * cos(12 * u)) / 0.16) ** 2))
            c = mix(rgb(hue), rgb("62319c"), smooth((t - 0.34) * 1.54) * 0.68)
            colors.append(tint(c, (0.632 + 0.371 * ridge_curve + grain + light)))
    band(pts, colors, 43, hair, True, 1)


# Nape spikes and side layers
for i in range(1, 14):
    # Keep the ends behind the lobes on both sides of the head.
    a = 1.47 + i * 0.24 + 0.15 * cos((i - 1) * pi / 12)
    pts = []
    colors = []
    for j in range(28):
        t = j / 27
        b = 0.71 + (1.895 + 0.247 * cos(3.73 * i)) * t
        for k in range(25):
            u = (k - 12) / 12
            h = a + 0.13 * sin(4 * i) * t + 0.245 * u * (1.0 - 0.997 * t**4)
            r = 1.0 + (0.065 - 0.147 * u * u) * sin(pi * t) ** 0.45 + 0.095 * t**5
            r -= 0.251 * exp(-((abs(cos(h)) / 0.29) ** 2) - ((b - 2.18) / 0.26) ** 2)
            pts.append((r * 206 * sin(b) * sin(h), 9 - r * 193 * sin(b) * cos(h), r * 207 * cos(b)))
            colors.append(
                tint(mix(rgb("9571da"), rgb("482078"), t), 1.0 - 0.45 * u * u + 0.055 * cos(14 * u))
            )
    band(pts, colors, 25)
# Locks sweep from a common part along asymmetric paths.
for start, l, r, end, h in [
    ((453, 74), (382, -5, 240, 101), (346, 93, 302, 168), (212, 240), 1),
    ((422, 62), (265, 50, 196, 232), (260, 120, 247, 280), (243, 326), 4),
    ((408, 79), (222, 106, 232, 298), (287, 133, 290, 317), (278, 338), 7),
    ((498, 82), (617, 158, 586, 334), (717, 202, 624, 306), (625, 337), 3),
    ((498, 68), (545, 177, 598, 297), (674, 171, 663, 301), (613, 342), 7),
    ((451, 74), (243, 43, 204, 277), (323, 74, 277, 237), (303, 344), 12),
    ((448, 74), (563, 66, 561, 333), (531, -6, 637, 155), (674, 311), 18),
    ((450, 74), (254, 28, 215, 293), (357, 108, 325, 235), (381, 339), 26),
    ((448, 74), (410, 135, 433, 385), (558, 18, 569, 273), (627, 342), 32),
    ((448, 74), (301, 58, 309, 362), (466, 110, 422, 259), (528, 346), 43),
]:
    blade(start, l, r, end, "946ad3", h)
for start, l, r, end, h in [
    ((326, 186), (256, 228, 252, 312), (356, 245, 308, 307), (331, 433), 9),
    ((392, 191), (313, 255, 291, 368), (431, 242, 372, 364), (432, 472), 15),
    ((517, 171), (405, 224, 450, 348), (611, 206, 574, 379), (431, 463), 13),
    ((336, 150), (238, 212, 279, 338), (422, 212, 322, 325), (356, 437), 9),
    ((408, 147), (325, 225, 309, 302), (510, 265, 396, 337), (469, 458), 8),
    ((549, 150), (516, 237, 612, 311), (661, 257, 593, 393), (510, 439), 10),
    ((433, 72), (251, 38, 164, 270), (277, 168, 315, 298), (322, 352), 13),
    ((441, 72), (523, 118, 617, 197), (594, 40, 660, 206), (659, 265), 8),
    ((455, 72), (512, 213, 649, 178), (679, 134, 676, 346), (517, 367), 20),
    ((434, 73), (253, 60, 220, 341), (397, 162, 293, 253), (398, 372), 21),
    ((443, 74), (435, 148, 476, 285), (574, 88, 607, 268), (480, 418), 24),
    ((447, 71), (291, 75, 324, 300), (487, 102, 405, 271), (487, 326), 33),
]:
    blade(start, l, r, end, "956bd8", h, True)
# Flow over the side of the crown into the temple and the nape. Each
# lock overlaps the next one at its root and narrows to a swept tip.
for side in (-1, 1):
    for azimuth, tip, sweep in [
        (1.04, 1.92, -0.18),
        (1.31, 2.02, -0.26),
        (1.46, 2.38, -0.32),
        (1.77, 1.78, -0.32),
        (2.07, 2.19, -0.22),
        (2.38, 2.38, -0.26),
    ]:
        pts = []
        colors = []
        for row in range(28):
            t = row / 27
            b = 0.09 + (tip - 0.09) * t
            for col in range(25):
                u = col / 12 - 1
                h = azimuth + sweep * t**2 + 0.044 * side * sin(pi * t)
                h += 0.33 * u * (1 - t**4)
                crest = (1 - u * u) * sin(pi * t) ** 0.55
                r = 194 + 31 * crest + 22 * t**5
                # The long temple strand curls back underneath the cheek.
                lock = smooth((t - 0.60) / 0.4) if 1.4 < azimuth < 1.6 else 0
                x = side * (r * sin(b) * sin(h) + 8 * lock + 8 * crest * lock)
                y = 9 - r * sin(b) * cos(h) - 14 * lock
                z = (210 + 10 * crest + 18 * crest * smooth((1 - b) / 0.6)) * cos(b)
                pts.append((x, y, z))
                grain = 0.048 * cos(19 * u + 2 * t) + 0.052 * cos(11 * u - t) + 0.022 * cos(36 * u + t)
                c = mix(rgb("a77ce7"), rgb("693aa6"), smooth(t))
                colors.append(tint(c, 0.72 + 0.39 * crest + grain + 0.22 * exp(-(((t - 0.46) / 0.16) ** 2))))
        band(pts, colors, 25, hair, side < 0)
# Shape the hair around both ears.
for ob in scene.objects:
    if ob.type != "MESH" or ob.data.materials[0] != hair:
        continue
    for v in ob.data.vertices:
        x, y, z = v.co / K
        # Shape a soft arch over the ear. Keep the lobe connected to the
        # cheek even from behind, with a separate strand in front of it.
        if abs(x) > 111 and -182 < z < -28 and abs(y - 12) < 74:
            arch = smooth((64 - abs(y - 12)) / 34) * smooth((78 - abs(z + 106)) / 43)
            edge = 148 - 22 * smooth((-z - 87) / 78)
            v.co.x = K * copysign(abs(x) - arch * max(0, abs(x) - edge), x)
