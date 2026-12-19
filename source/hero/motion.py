import numpy as np, math
from math import sin, cos, pi, tau, sqrt, atan2, acos


def a(*c):
    return np.array(c, np.float32)


def rx(t):
    t = t * pi / 180
    c = cos(t)
    s = sin(t)
    return a([1, 0, 0], [0, c, -s], [0, s, c])


def ry(t):
    t = t * pi / 180
    c = cos(t)
    s = sin(t)
    return a([c, 0, s], [0, 1, 0], [-s, 0, c])


def rz(t):
    t = t * pi / 180
    c = cos(t)
    s = sin(t)
    return a([c, -s, 0], [s, c, 0], [0, 0, 1])


def curve(t, keys):
    i = np.searchsorted([q[0] for q in keys], t, side="right") - 1
    if i >= len(keys) - 1:
        return a(*keys[-1][1:])
    if i < 0:
        return a(*keys[0][1:])
    A, B, C, D = [a(*keys[k]) for k in [max(0, i - 1), i, i + 1, min(len(keys) - 1, i + 2)]]
    h = C[0] - B[0]
    u = (t - B[0]) / h
    m = (C - A) * h / (C[0] - A[0])
    n = (D - B) * h / (D[0] - B[0])
    return (B + (C - B) * (u * u * (3 - 2 * u)) + u * (1 - u) * ((1 - u) * m - u * n))[1:]


def smooth(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def rot(p, R):
    return p @ R.T


def blend(p, q, w):
    return p + (q - p) * w[:, None]


def prepare(positions, groups):
    global p, x, z, waist, cord, chest, armwt, chestwt, shortwt, idx
    p, g = positions, groups
    x, y, z = p.T
    body = g == "body"
    waist = g == "belt"
    cord = g == "cord"
    chest = body & (z > 210)
    armwt = smooth((abs(x) - 63 - 0.19 * np.clip(z - 389, 0, 66) - 8 * smooth((390 - z) / 38)) / 19) * smooth(
        (477 - z) / 28
    )
    chestwt = smooth((z - 349) / 95)
    shortwt = smooth((307 - z) / 102) * smooth((abs(x) + np.clip(244 - z, 0, 25) * 1.1) / 28)
    idx = {}
    for s in (-1, 1):
        side = (x >= 0) if s == 1 else (x < 0)
        idx[s] = [
            np.flatnonzero(k & side)
            for k in (body & (z < 210), body & (z < 42), (g == "legs"), chest & (armwt > 0))
        ]


def relaxed():
    # Pull the heels together and let the hands hang just behind the hips.
    # Leave the original joint coordinates intact for the action solver.
    rest = p.copy()
    for s in (-1, 1):
        low, _, cloth, arm = idx[s]
        rest[low, 0] -= s * 23 * smooth((198 - z[low]) / 143)
        rest[cloth, 0] -= s * 5 * smooth((250 - z[cloth]) / 105)
        wrist = armwt[arm] * smooth((452 - z[arm]) / 153)
        rest[arm] += wrist[:, None] * a(-13 * s, 26, 10)
        rest[arm, 1] += 12 * armwt[arm] * np.exp(-(((z[arm] - 360) / 51) ** 2))
    return rest


# One stride per loop. The ankle is expressed relative to the hips in
# sculpture units. Negative Y is forward, lift is measured under the sole.
RUN_SAMPLES = 32
RUN_FOOT = [
    # phase, fore/aft, clearance, pitch
    (-0.06, -145, 41, -6),
    (0.00, -123, 0, -4),  # touch down
    (0.07, -57, 0, 0),
    (0.16, 18, 0, 3),  # support
    (0.25, 98, 0, 19),
    (0.32, 144, 0, 36),  # toe off
    (0.41, 166, 39, 56),
    (0.49, 147, 70, 69),
    (0.56, 111, 80, 75),  # fold the trailing shin
    (0.63, 62, 71, 65),
    (0.70, 24, 66, 47),
    (0.77, -19, 70, 27),  # lead with the knee
    (0.82, -64, 78, 13),
    (0.89, -131, 64, -3),
    (0.94, -145, 41, -6),
    (1.00, -123, 0, -4),
    (1.07, -57, 0, 0),
]


# Drive the pose in three dimensions, then skin the original mesh.
def pose(mode, i):
    Y = 0
    X = 0
    hips = 0
    roll = 0
    jerk = 0
    drift = 0
    foot = {}
    arm = {}
    if mode == -1:
        return relaxed(), a(0, 0, 701), rx(-2)
    if mode == 1:
        u = i / RUN_SAMPLES
        A = tau * u
        # Load the planted leg, drive up into flight, then absorb landing.
        # Hips lead shoulders. Keep the eyes steadier than the chest.
        compression = cos(2 * A - 1.64)
        X = 8 * sin(A + 0.47)
        Z = -24 - 26 * compression
        hips = -10 * cos(A + 0.34)
        spin = 14 * cos(A - 0.05)
        lean = 12 + 2.8 * cos(2 * A - 2.06)
        roll = 3.2 * sin(A - 0.30)
        gaze = 3 * cos(A - 0.52)
        nod = 3 + 2.4 * cos(2 * A - 2.55)
        drift = 13 * sin(2 * A - 1.85)
        for s in (-1, 1):
            v = (u + (0.5 if s == -1 else 0)) % 1
            fy, lift, tilt = curve(v, RUN_FOOT)
            foot[s] = (s * (52 + 8 * sin(tau * v) ** 2), fy, max(0, lift), tilt)
            # The elbow trails the shoulder, opening behind the body and
            # folding on the return. Bring the forward hand in toward the chest.
            swing = cos(tau * v - 0.16)
            bend = 80 - 14 * cos(tau * v - 0.64) - 5 * sin(2 * tau * v)
            arm[s] = (-22 - 47 * swing, bend, 0.36 + 0.035 * swing, 0.07 + 0.11 * swing)
    elif mode == 0:
        u = i / 24
        A = tau * u
        cy = cos(2 * A - 1.3)
        X = 8 * sin(A)
        Z = -16 - 11 * cy
        hips = -6 * cos(A)
        spin = 9 * cos(A - 0.24)
        lean = 5 + 1.4 * cy
        roll = 2 * sin(A)
        gaze = 2.5 * cos(A - 0.45)
        nod = -1 + 2.2 * sin(2 * A - 1.85)
        drift = 6 * sin(2 * A - 1.3)
        walk = [
            (-0.10, -94, 20, -14),
            (0, -101, 0, -12),
            (0.09, -70, 0, 0),
            (0.37, 39, 0, 0),
            (0.48, 80, 0, 7),
            (0.59, 111, 0, 22),
            (0.69, 84, 24, 24),
            (0.79, 4, 40, 11),
            (0.90, -94, 20, -14),
            (1, -101, 0, -12),
            (1.09, -70, 0, 0),
        ]
        for s in (-1, 1):
            v = (u + (0.5 if s == -1 else 0)) % 1
            fy, lift, tilt = curve(v, walk)
            arm[s] = (-7 - 24 * cos(tau * v - 0.18), 24 - 7 * cos(tau * v - 0.44), 0.35, 0.30)
            foot[s] = (s * 54, fy, lift, tilt)
    elif mode == 2:
        # Step-in jab, rear cross. Drive the feet, hips, torso and then fist.
        Y, Z, hips, spin, lean, nod, roll = curve(
            i,
            [
                (0, 12, -26, -10, -14, 5, -6, 0),
                (5, 18, -31, -9, -9, 4, -5, 0),
                (9, 39, -54, 5, 13, -3, -7, -3),
                (10, 34, -56, -3, 12, -3, -7, -3),
                (11, 12, -50, -13, 3, 3, -5, -2),
                (12, -40, -39, -19, -15, 11, -3, 1),
                (13, -77, -33, -21, -37, 16, -2, 3),
                (14, -78, -33, -21, -37, 16, -2, 3),
                (15, -75, -34, -19, -36, 15, -2, 3),
                (18, -42, -46, -16, -25, 9, -4, 0),
                (21, -13, -40, -10, -14, 5, -5, -2),
                (25, 44, -66, -24, -39, -6, -7, 3),
                (26, 39, -68, -9, -38, -6, -7, 4),
                (27, 9, -65, 9, -23, -1, -7, 3),
                (28, -55, -52, 20, 4, 9, -5, 0),
                (29, -104, -44, 25, 39, 19, 1, -7),
                (30, -104, -44, 25, 39, 19, 1, -7),
                (31, -103, -44, 25, 38, 19, 1, -7),
                (33, -94, -49, 20, 33, 16, 0, -6),
                (36, -48, -58, 10, 12, 10, -3, -3),
                (40, 2, -39, -9, -15, 5, -6, 0),
                (44, 13, -27, -10, -16, 4, -6, 1),
                (48, 12, -26, -10, -14, 5, -6, 0),
            ],
        )
        gaze = spin * 0.16
        jerk = curve(i, [(0, 0), (10, -9), (14, 14), (19, 0), (26, -10), (31, 16), (39, -3), (48, 0)])[0]
        step, lift, heel = curve(
            i,
            [
                (0, 0, 0, 0),
                (8, 0, 0, 0),
                (10, 12, 24, 0),
                (12, 53, 0, 10),
                (14, 55, 0, 18),
                (19, 55, 0, 0),
                (25, 55, 0, 0),
                (27, 55, 0, 12),
                (29, 55, 0, 37),
                (32, 55, 0, 37),
                (36, 55, 0, 18),
                (38, 46, 16, 6),
                (42, 0, 0, 0),
                (48, 0, 0, 0),
            ],
        )
        foot[1] = (87, -47 - np.clip(step, 0, 55), max(0, lift), 0)
        foot[-1] = (-87, 82 - 0.39 * max(0, heel), 0, max(0, heel))
        arm[1] = curve(
            i,
            [
                (0, 14, 98, 0.31, -0.12),
                (6, 9, 103, 0.34, -0.15),
                (10, -31, 120, 0.42, -0.02),
                (11, -17, 112, 0.40, -0.05),
                (12, 49, 45, 0.22, -0.11),
                (13, 86, 3, 0.14, 0.035),
                (14, 86, 3, 0.14, 0.035),
                (15, 84, 6, 0.16, 0.023),
                (17, 48, 48, 0.18, -0.13),
                (20, 13, 94, 0.34, -0.20),
                (25, 28, 74, 0.39, -0.22),
                (27, 23, 82, 0.38, -0.2),
                (29, -25, 110, 0.38, -0.23),
                (32, -23, 113, 0.39, -0.19),
                (36, 6, 101, 0.35, -0.09),
                (40, 13, 100, 0.34, -0.14),
                (48, 14, 98, 0.31, -0.12),
            ],
        )
        arm[-1] = curve(
            i,
            [
                (0, 2, 107, 0.42, -0.19),
                (9, 19, 92, 0.32, -0.09),
                (13, -17, 120, 0.42, -0.1),
                (16, -10, 121, 0.38, -0.14),
                (21, 2, 109, 0.48, -0.14),
                (25, -43, 107, 0.56, 0.12),
                (26, -46, 105, 0.6, 0.12),
                (27, -32, 106, 0.63, 0.12),
                (28, 47, 41, 0.37, 0.05),
                (29, 85, 4, 0.08, -0.19),
                (30, 85, 4, 0.08, -0.19),
                (31, 85, 4, 0.08, -0.19),
                (33, 76, 17, 0.11, -0.16),
                (36, 24, 81, 0.31, -0.12),
                (39, 0, 101, 0.42, -0.22),
                (43, 2, 105, 0.40, -0.19),
                (48, 2, 107, 0.42, -0.19),
            ],
        )
    else:
        # Stagger on contact and recover for the second strike.
        i = float(
            np.interp(
                i,
                [0, 11, 14, 15, 20, 25, 28, 30, 32, 37, 41, 45, 48],
                [0, 7, 11, 12, 16, 18, 19, 21, 22, 27, 32, 40, 48],
            )
        )
        Y, Z, spin, lean, nod, roll, jerk = curve(
            i,
            [
                (0, 0, -14, 5, 3, -6, 0, 0),
                (7, 0, -10, 3, 2, -6, 0, 0),
                (9, 1, -13, 2, 3, -6, 0, 0),
                (11, 42, -39, -13, -17, -27, 6, -12),
                (12, 44, -41, -14, -18, -29, 6, -11),
                (16, 26, -33, -7, -5, -12, 3, 2),
                (18, 9, -29, -1, 2, -6, 1, 1),
                (20, 55, -52, 19, -22, -33, -8, -15),
                (22, 57, -51, 17, -21, -31, -8, -13),
                (27, 27, -45, 8, 1, -8, -4, 2),
                (32, -6, -50, 0, 11, 6, 3, 8),
                (37, -3, -29, 2, 6, -1, 2, 3),
                (43, 0, -12, 5, 2, -6, 0, 0),
                (48, 0, -14, 5, 3, -6, 0, 0),
            ],
        )
        hips = spin * 0.27
        gaze = spin * 0.6
        for s in (-1, 1):
            foot[s] = (95 * s, 29 * s, 0, 0)
            fl, be, w = curve(
                i,
                [
                    (0, -8, 33, 0.39),
                    (8, -6, 31, 0.4),
                    (11, 19, 50, 0.69),
                    (13, 9, 45, 0.75),
                    (17, -8, 34, 0.53),
                    (19, 0, 39, 0.52),
                    (21, 24, 44, 0.86),
                    (23, 12, 36, 0.82),
                    (28, -18, 20, 0.61),
                    (32, -22, 39, 0.42),
                    (40, 1, 40, 0.34),
                    (48, -8, 33, 0.39),
                ],
            )
            arm[s] = (fl + s * roll * 2, be, w, w * 0.66)
    root = a(X, Y, Z + 278)
    hipR = rz(hips) @ rx(lean * 0.16)
    T = rz(spin) @ ry(roll) @ rx(lean)
    torso0 = root + a(0, 0, 52)

    def spine(q):
        return rot(q - a(0, 0, 330), T) + torso0

    out = p.copy()
    out[chest] = blend(rot(p[chest] - a(0, 0, 278), hipR) + root, spine(p[chest]), chestwt[chest])
    out[waist] = rot(p[waist] - a(0, 0, 278), hipR) + root
    out[cord] = (
        rot(rot(p[cord] - a(0, -68, 330), rx(drift + jerk) @ ry(-roll * 2)) + a(0, -69, 52), hipR) + root
    )
    neck = spine(a(0, 0, 488))
    if mode in (0, 1):
        neck[1] += 6 if mode == 0 else 9
    HR = rz(gaze) @ ry(roll * 0.52) @ rx(nod)

    for s in (-1, 1):
        low, sole, cloth, armid = idx[s]
        fx, fy, lift, tilt = foot[s]
        at = a(84 * s, -11 if s > 0 else 18, 38)
        FR = rz(s * 4) @ rx(tilt)
        base = rot(p[sole] - at, FR)
        fo = a(fx, fy, lift - min(base[:, 2]))
        ho = a(48 * s, 0, 278)
        ko = a(68 * s, 0, 158)
        h = root + hipR @ a(48 * s, 0, 0)
        d = fo - h
        L = sqrt(d[1] ** 2 + d[2] ** 2)
        if mode == 1:
            # Soften the last few units of extension to prevent a locked
            # knee snapping straight on contact. Keep the foot target fixed.
            L = 0.5 * (L + 236 - sqrt((L - 236) ** 2 + 10**2))
        beta = acos(min(0.99998, L / 240))
        alpha = atan2(-d[1], -d[2])
        k = (fo + h) * 0.5 + a(6 * s, -cos(alpha), sin(alpha)) * a(1, 120 * sin(beta), 120 * sin(beta))

        def limb(q, A, B, C, D):
            v = B - A
            w = D - C
            R = rx(-atan2(-w[1], -w[2]) * 180 / pi)
            return rot(q - A, R) + C + (((q - A) @ v) / (v @ v))[:, None] * (w - R @ v)

        calf = limb(p[low], ko, at, k, fo)
        shin = blend(calf, rot(calf - k, rx(-180 / pi * 0.58 * beta)) + k, smooth((z[low] - 111) / 55))
        calf = shin
        out[low] = blend(rot(p[low] - at, FR) + fo, calf, smooth((z[low] - 40) / 44))
        thigh = limb(p[cloth], ho, ko, h, k)
        # Rotate the cuff with part of the calf bend to maintain clearance
        u = smooth((238 - z[cloth]) / 60)
        r = rx(180 / pi * 0.50 * beta)
        top = blend(thigh, rot(thigh - k, r) + k, u)
        out[cloth] = blend(rot(p[cloth] - ho, hipR) + h, top, shortwt[cloth])
        # local arm directions; align original upper and lower segments with shoulder and elbow pivots
        aa, bb, w, q = arm[s]
        S = a(64 * s, 0, 447)
        E = a(99 * s, -1, 381)
        H = a(148 * s, -13, 266)
        joint = spine(S)
        drive = 0.0
        if mode == 2:
            drive = smooth((aa - 19) / 63)
            joint += a(s * 3, -26, 3) * drive

        def bone(B, angle, wide):
            return (
                rz(spin * (0.12 if mode == 2 else 0.72))
                @ rx(-angle)
                @ ry(-s * math.degrees(math.asin(wide)))
                @ ry(s * math.degrees(atan2(abs(B[0]), -B[2])))
                @ rx(math.degrees(atan2(-B[1], -B[2])))
            )

        U = bone(E - S, aa, w)
        F = bone(H - E, aa + bb, q)
        el = joint + U @ (E - S)
        if mode == 2:
            # Rotate the forearm about its own axis as the knuckles come forward.
            arm_axis = (H - E) / np.linalg.norm(H - E)
            xx, yy, zz = arm_axis
            cross = a([0, -zz, yy], [zz, 0, -xx], [-yy, xx, 0])
            angle = s * drive * 0.99
            turned = F @ (
                np.eye(3, dtype=np.float32)
                + math.sin(angle) * cross
                + (1 - math.cos(angle)) * (cross @ cross)
            )
        pp = p[armid]
        fore = rot(pp - E, F)
        if drive:
            fore = blend(fore, rot(pp - E, turned), smooth((371 - z[armid]) / 62))
        r = blend(rot(pp - S, U) + joint, fore + el, smooth((402 - z[armid]) / 45))
        out[armid] = blend(out[armid], r, armwt[armid])
    return out, neck + HR @ a(0, 0, 213), HR
