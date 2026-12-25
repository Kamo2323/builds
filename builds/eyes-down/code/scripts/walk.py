"""The walker: a gait model that drives the camera and times every footstep.

Pure Python so the sound mix uses exactly the same footfalls as the picture.
Camera convention: yaw is degrees to the RIGHT, pitch degrees UP, roll degrees clockwise.
"""
import math

import config as C

# Hand-placed heel strikes (seconds). Cadence follows the story: steady, slowing to a
# frozen stop under the eye, then fast and short once the heads turn.
STEPS = [
    -0.36, 0.17, 0.72, 1.27, 1.81, 2.36, 2.91, 3.47, 4.02, 4.57, 5.18, 5.80, 6.39, 6.96, 7.51,
    8.07, 8.66, 9.38, 10.30, 12.98, 13.45, 13.88, 14.29, 14.69, 15.08,
]
# Steps that are only a shuffle or a foot settling (quieter, less bob).
SOFT_STEPS = {10.30: 0.35, 9.38: 0.7}

SPEED = [(-1.0, 1.22), (4.6, 1.22), (5.5, 0.92), (6.4, 1.10), (8.5, 1.15), (9.2, 0.55), (10.0, 0.22),
         (10.7, 0.06), (12.45, 0.03), (12.9, 0.35), (13.4, 1.45), (16.0, 1.75)]

LOOK = [  # t, yaw, pitch
    (-1.0, 0.0, 4.0), (0.0, 0.0, 4.0), (1.15, -0.5, 4.6), (2.25, -11.0, 0.5), (3.05, -7.0, 1.5),
    (3.95, 1.5, 5.0), (4.85, 4.0, 13.0), (5.70, 1.5, 33.0), (6.35, 3.0, 12.0), (7.00, 14.0, 3.0),
    (7.75, 19.0, 0.0), (8.55, 1.0, 3.5), (9.00, 0.0, 3.0), (9.65, 0.0, -30.0), (10.20, 0.3, -31.0),
    (10.92, 0.0, 33.0), (11.40, 0.3, 36.0), (11.52, 0.0, 33.5), (12.10, 0.0, 35.0), (12.78, -1.5, 0.0),
    (13.35, -8.0, 0.5), (14.15, 6.5, 0.3), (14.65, 0.0, 2.5), (15.0, 0.0, 3.0), (16.0, 0.0, 3.0),
]

# Lateral drift: edges away from the falling water.
DRIFT = [(-1.0, 0.0), (5.8, 0.0), (7.2, -0.42), (8.3, -0.48), (9.6, -0.12), (11.0, 0.0), (16.0, 0.0)]


def _pchip(points, t):
    """Shape-preserving cubic interpolation (Fritsch-Carlson), no overshoot."""
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    n = len(xs)
    if t <= xs[0]:
        return ys[0]
    if t >= xs[-1]:
        return ys[-1]
    d = [(ys[i + 1] - ys[i]) / (xs[i + 1] - xs[i]) for i in range(n - 1)]
    m = [0.0] * n
    for i in range(1, n - 1):
        if d[i - 1] * d[i] > 0:
            h0, h1 = xs[i] - xs[i - 1], xs[i + 1] - xs[i]
            w1, w2 = 2 * h1 + h0, h1 + 2 * h0
            m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])
    i = 0
    while t > xs[i + 1]:
        i += 1
    h = xs[i + 1] - xs[i]
    u = (t - xs[i]) / h
    u2, u3 = u * u, u * u * u
    return ((2 * u3 - 3 * u2 + 1) * ys[i] + (u3 - 2 * u2 + u) * h * m[i]
            + (-2 * u3 + 3 * u2) * ys[i + 1] + (u3 - u2) * h * m[i + 1])


def speed(t):
    return _pchip(SPEED, t)


_DIST_CACHE = {}


def distance(t):
    """Metres walked along +Y since t = 0 (negative during pre-roll)."""
    key = round(t * 600)
    if key not in _DIST_CACHE:
        if t >= 0:
            n = max(1, int(t * 400))
            h = t / n
            _DIST_CACHE[key] = sum(speed((i + 0.5) * h) for i in range(n)) * h
        else:
            _DIST_CACHE[key] = speed(0.0) * t
    return _DIST_CACHE[key]


def _noise(t, seed):
    return (math.sin(t * 2.31 + seed * 5.1) * 0.55 + math.sin(t * 5.87 + seed * 1.7) * 0.3
            + math.sin(t * 11.3 + seed * 9.2) * 0.15)


def _step_index(t):
    i = 0
    while i + 1 < len(STEPS) and STEPS[i + 1] <= t:
        i += 1
    return i


def _bump(t, centre, rise, fall):
    """0..1 envelope that rises over `rise` s into `centre` and decays over `fall` s."""
    d = t - centre
    if d < 0:
        return max(0.0, 1 + d / rise) ** 2
    return math.exp(-d / fall)


def pose(t):
    """Camera pose at film time t: ((x, y, z), yaw_deg, pitch_deg, roll_deg)."""
    i = _step_index(t)
    t0 = STEPS[i]
    t1 = STEPS[min(i + 1, len(STEPS) - 1)]
    span = max(0.2, t1 - t0)
    u = min(1.0, max(0.0, (t - t0) / span))
    side = 1 if i % 2 == 0 else -1
    gait = min(1.0, max(0.0, (speed(t) - 0.08) / 0.9))
    stride_len = min(span, 0.75)

    # Vertical: lowest at heel strike, highest over the planted leg.
    arc = math.sin(math.pi * min(1.0, (t - t0) / stride_len)) if t - t0 < stride_len else 0.0
    z = C.EYE_HEIGHT + gait * (0.052 * arc - 0.030)
    # Heel-strike jolt travelling up the spine.
    tau = t - t0
    amp = SOFT_STEPS.get(t0, 1.0) * (0.35 + 0.65 * gait)
    jolt = math.exp(-tau / 0.055) * math.sin(2 * math.pi * 9.0 * tau)
    z -= 0.011 * amp * jolt
    pitch_jolt = -0.55 * amp * math.exp(-tau / 0.07) * math.sin(math.pi * min(1.0, tau / 0.09))

    sway = side * 0.030 * gait * math.sin(math.pi * u)
    x = _pchip(DRIFT, t) + sway
    y = distance(t)

    yaw = _pchip([(p[0], p[1]) for p in LOOK], t)
    pitch = _pchip([(p[0], p[2]) for p in LOOK], t)
    roll = side * 0.65 * gait * math.sin(math.pi * u)
    yaw += side * 0.40 * gait * math.sin(math.pi * u)
    pitch += pitch_jolt

    # Breathing and hand-held life; heavier breathing when frozen under the eye.
    fear = _bump(t, 11.5, 1.6, 1.8)
    breath = math.sin(2 * math.pi * (0.28 * t + 0.45 * max(0.0, t - 9.0)))
    z += (0.004 + 0.007 * fear) * breath
    pitch += (0.10 + 0.22 * fear) * breath + 0.16 * _noise(t, 1.0)
    yaw += 0.20 * _noise(t, 2.0)
    roll += 0.12 * _noise(t, 3.0)

    # Gunship overhead: the ground shakes.
    ship = _bump(t, C.SHIP_OVERHEAD, 1.1, 0.55)
    if ship > 0.01:
        yaw += ship * 0.75 * _noise(t * 7.0, 4.0)
        pitch += ship * 0.90 * _noise(t * 7.7, 5.0)
        roll += ship * 0.70 * _noise(t * 6.3, 6.0)
        z += ship * 0.012 * _noise(t * 9.0, 7.0)
    # Searchlight slam: a flinch.
    slam = _bump(t, C.SLAM + 0.06, 0.06, 0.22)
    if slam > 0.01:
        y -= 0.10 * slam
        roll += slam * 1.6 * _noise(t * 9.0, 8.0)
        pitch += slam * 1.2 * _noise(t * 8.0, 9.0)
    # Gravity slams back: everything jumps.
    drop = _bump(t, C.RELEASE + 0.09, 0.07, 0.17)
    if drop > 0.01:
        z -= 0.035 * drop
        roll += drop * 1.5 * _noise(t * 10.0, 10.0)
        pitch += drop * 1.4 * _noise(t * 9.0, 11.0)
    # Every head turns: a small recoil.
    rec = _bump(t, C.HEADS_TURN + 0.28, 0.2, 0.28)
    y -= 0.14 * rec
    z += 0.015 * rec

    return (x, y, z), yaw, pitch, roll


def footfalls():
    """(time, world x, world y, strength, side) for every audible step."""
    out = []
    for i, t in enumerate(STEPS):
        if not -0.4 <= t < C.DURATION:
            continue
        side = 1 if i % 2 == 0 else -1
        (x, y, _), _, _, _ = pose(t)
        strength = SOFT_STEPS.get(t, 1.0) * (0.6 + 0.4 * min(1.0, speed(t) / 1.2))
        out.append((t, x + side * 0.13, y + 0.32, strength, side))
    return out


if __name__ == "__main__":
    for f in footfalls():
        print("t=%6.2f  x=%+.2f y=%6.2f strength=%.2f side=%+d" % f)
    for t in (0, 3, 6, 9, 10.2, 11, 12.8, 14.97):
        (p, yaw, pit, roll) = pose(t)
        print(f"t={t:5.2f} pos=({p[0]:+.2f},{p[1]:6.2f},{p[2]:.2f}) yaw={yaw:+6.1f} pitch={pit:+6.1f} roll={roll:+.2f}")
