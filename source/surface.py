"""Build tileable meadow, limestone, grain and ambient shadows at the original resolution."""

import json
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter, map_coordinates
from scipy.spatial import cKDTree

out = Path(__file__).resolve().parents[1] / "art"
rng = np.random.default_rng(43)
N = 1024
y, x = np.indices((N, N), dtype=np.float32)


def noise(freq):
    a = rng.normal(0, 1, (freq, freq))
    return map_coordinates(a, [y * freq / N, x * freq / N], order=1, mode="grid-wrap").astype("f")


def fbm(k):
    return sum(noise(k * 2**i) * (0.63**i) for i in range(int(np.log2(N / k)) + 1))


def save(name, data):
    Image.fromarray(np.clip(data, 0, 255).astype("uint8")).save(out / (name + ".png"))


def stone(coarse, fine):
    # Staggered limestone setts with an irregular rounded bevel and a broad painted highlight.
    j, i = np.indices((19, 15))
    X = (i + (j % 2) * 0.5 + rng.uniform(-0.25, 0.25, j.shape)) * N / 15
    Y = (j + rng.uniform(-0.23, 0.23, j.shape)) * N / 19
    points = np.c_[X.ravel(), Y.ravel()] % N
    uv = np.stack([x + 1.55 * fbm(17) + 1.6 * coarse, y + 1.24 * fbm(21) + 1.78 * fbm(8)], 2)
    d, idx = cKDTree(points, boxsize=N).query(uv, k=3)
    edge = 0.53 * (d[:, :, 1] - d[:, :, 0])
    edge -= 2.2 * np.exp(-(d[:, :, 2] - d[:, :, 1]) / 4.0)
    rise = np.clip((gaussian_filter(edge, 1.2, mode="wrap") - 1.52 + 0.21 * fine) / 3.82, 0, 1)
    ht = gaussian_filter(rise * 4.65 + 0.15 * coarse, 1.35, mode="wrap")
    gy, gx = np.gradient(ht)
    hue = np.array(
        [
            [236, 218, 180],
            [236, 221, 190],
            [225, 211, 184],
            [217, 215, 198],
            [235, 214, 176],
            [238, 229, 203],
            [219, 213, 185],
            [210, 213, 201],
        ]
    )
    pigment = hue[rng.integers(0, len(hue), len(points))[idx[:, :, 0]]]
    grout = np.array([151, 146, 111])
    surface = grout + rise[..., None] * (pigment - grout)
    return surface + ((gy - 1.3 * gx) * 19 + coarse * 4.3 + fine * 1.9 + fbm(31) * 3)[..., None]


def meadow(coarse, fine):
    shade = fbm(5) * 0.74 + coarse * 0.38 + noise(34) * 0.25
    base = np.stack(
        [113 + shade * 24 + fine * 2.9, 194 + shade * 16 + fine * 3, 56 + shade * 3 + fine * 1.9], 2
    )
    # Small flat brush strokes under the mesh blades, wrapped at the tile seam.
    canvas = Image.fromarray(np.clip(base, 0, 255).astype("uint8"))
    draw = ImageDraw.Draw(canvas, "RGBA")
    for i in range(4920):
        px, py = rng.integers(0, N, 2)
        col = [(217, 250, 92, 91), (32, 147, 58, 79), (158, 226, 41, 87), (255, 236, 118, 77)][i % 4]
        for j in range(3):
            a = int(rng.integers(2, 8)) * (j - 1)
            b = int(rng.integers(4, 12))
            for X in [px, px + N if px < 10 else px - N]:
                for Y in [py, py - N if py > N - 14 else py + N]:
                    draw.polygon([(X, Y), (X + a - 2, Y + b), (X + a + 2, Y + b - 1)], col)
    return np.asarray(canvas)


def skyline():
    # Northern backdrop. Render a repeating landscape strip in projection space.
    w, h = 3072, 448
    X = np.arange(w) / w
    Y = np.arange(h)[:, None] / h
    pic = np.zeros((h, w, 3))
    t = np.clip(Y * 1.98, 0, 1)
    pic[:] = np.array([17, 157, 251]) + t[..., None] * np.array([180, 83, 3])
    img = Image.fromarray(pic.astype("uint8"))
    draw = ImageDraw.Draw(img)
    for i in range(19):
        px = rng.integers(0, w)
        py = rng.integers(32, 153)
        shape = rng.uniform(0.53, 1.18)
        for layer in range(2):
            for j in range(7):
                x0 = px + 23 * j
                r = (9 + int(np.sin(np.pi * j / 6) * rng.uniform(13, 45))) * shape
                for ox in [-w, 0, w]:
                    yy = py - layer * 8
                    draw.ellipse(
                        [x0 - r + ox, yy - 1.41 * r, x0 + r + ox, yy + r * 0.36],
                        fill=["#c6e5ff", "#fffef9"][layer],
                    )
    pic = np.array(img, dtype=float)
    for i in range(2):
        phase = (X * (21 - 3 * i) + i * 0.29) % 1
        wave = 0.069 * np.cos(X * np.pi * 14) + 0.039 * np.sin(X * np.pi * 22)
        ridge = (
            0.264
            + wave
            + 0.294 * abs(phase * 2 - 1)
            + 0.103 * i
            + 0.015 * np.sin(X * 534)
            + 0.006 * np.sin(X * 1075)
        )
        sun = np.clip((0.5 - phase) * 12, 0, 1)[None, :, None]
        facet = (np.sin(X * 462 - Y * 16) * 7 + np.cos(X * 868 + Y * 13) * 5 + np.sin(X * 1568 + Y * 41) * 4)[
            ..., None
        ]
        c = (
            np.array([64, 154, 213])
            + sun * np.array([59, 54, 26])
            + np.clip((Y - 0.4) * 2, 0, 1)[..., None] * 54
            + facet
        )
        c = np.where(
            (Y < ridge + 0.036 + 0.025 * np.cos(X * 632))[..., None], np.array([202, 235, 255]) + facet, c
        )
        if i == 0:
            c = 0.54 * c + 0.46 * np.array([204, 239, 254])
        pic = np.where((Y > ridge)[..., None], c, pic)
    for i in range(3):
        crest = (
            0.581
            + 0.109 * i
            + 0.053 * np.cos(X * 18 * np.pi + 2 * i)
            + 0.067 * np.sin(2 * np.pi * X * (9 + i) + i)
        )
        rise = np.exp(-np.maximum(0, Y - crest) * 12)
        color = [(46, 176, 161), (42, 168, 88), (62, 162, 66)][i] + rise[..., None] * np.array([83, 52, -4])
        color = color + (rng.normal(0, 5, (h, w, 1)) + np.sin(X * 335 + Y * 16)[..., None] * 4)
        pic = np.where((Y > crest)[..., None], color, pic)
        img = Image.fromarray(np.clip(pic, 0, 255).astype("uint8"))
        draw = ImageDraw.Draw(img)
        for j in range(196):
            x0 = rng.integers(24, w - 24)
            y0 = int(h * (crest[x0] + rng.uniform(0.0, 0.19)))
            r = (0.54 + 0.31 * i) * rng.uniform(0.55, 1.16)
            if i == 1 and j % 17 == 0:
                draw.rectangle([x0 - 15, y0 - 19, x0 + 15, y0], fill="#fbe2ac")
                draw.ellipse([x0 - 21, y0 - 43, x0 + 21, y0 - 14], fill="#fc8922")
                draw.ellipse([x0 - 4, y0 - 13, x0 + 4, y0 - 3], fill="#75421d")
            elif j % 3:
                for k in range(3):
                    q = (13 - 2 * k) * r
                    yy = y0 - (3 + 10 * k) * r
                    draw.polygon(
                        [(x0 - q, yy), (x0 + q, yy), (x0, yy - 32 * r)],
                        fill=["#239798", "#218664", "#1b7153"][i],
                    )
                    draw.polygon(
                        [(x0 - q, yy), (x0 - 1, yy - 3), (x0, yy - 32 * r)],
                        fill=["#60bd9c", "#6ac736", "#87bd37"][i],
                    )
            else:
                m = 20 * r
                draw.ellipse([x0 - m, y0 - m, x0 + m, y0 + 4], fill="#35862b")
                draw.ellipse([x0 - m * 0.92, y0 - m * 1.39, x0 + m * 0.43, y0 - 5], fill="#8cce28")
        pic = np.array(img, dtype=float)
    save("horizon", gaussian_filter(pic, (2.1, 2.46, 0), mode="wrap"))


def occlusion():
    mask = np.ones((N, N), dtype="f")
    for X, Y, w, d, a, h in json.loads((out / "walls.json").read_text()):
        r = int((w + d + h + 4) * N / 80)
        i, j = int((X + 40) * N / 80), int((40 - Y) * N / 80)
        sl = np.s_[max(0, j - r) : j + r, max(0, i - r) : i + r]
        U = x[sl] * 80 / N - 40 - X
        V = 40 - y[sl] * 80 / N - Y
        for f in [0, 0.27, 0.57]:
            A = U - h * f * 0.8
            B = V - h * f * 0.48
            dist = np.hypot(
                np.maximum(0, abs(A * np.cos(a) + B * np.sin(a)) - w * 0.5),
                np.maximum(0, abs(B * np.cos(a) - A * np.sin(a)) - d * 0.5),
            )
            if w > 4.8 or (abs(w - d) < 0.1 and w > 1.3):
                dist = np.maximum(0, np.hypot(A / w, B / d) - 0.49) * min(w, d)
            if w == d and w < 1 and h > 2:
                dist = np.minimum(dist, np.maximum(0, np.hypot(U - 1.83, V - 1.06) - h * 0.49) + 0.22)
            mask[sl] = np.minimum(mask[sl], 0.48 + f * 0.287 + dist * 0.473)
    save("shade", gaussian_filter(mask, 1.9) * 255)


if "--shade" not in sys.argv:
    coarse = fbm(8)
    fine = fbm(128)
    save("grain", np.stack([128 + coarse * 18, 128 + fine * 13, 128 + noise(1024) * 9], 2))
    save("paving", stone(coarse, fine))
    save("earth", meadow(coarse, fine))
    skyline()
occlusion()
