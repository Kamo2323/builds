"""The living eye and its iron cradle, adapted from the film's build_eye.py for a free camera.

All parts share one origin: the centre of the eyeball. The eye looks toward -Y.
Lids close by rotating about the X axis through that origin.
"""
import math

from mathutils import Matrix, noise

from edlib import Mesh, V, T, RZ, RX, RY, S, rng, catenary, smoothstep

R = 13.0
IRIS = math.radians(28.5)
WN, HT, HB = 0.94, 0.54, 0.42


def eyeball():
    m = Mesh()
    nu, nv = 220, 150
    rows = []
    for j in range(nv + 1):
        th = math.pi * j / nv                       # angle from the forward axis (-Y)
        bulge = 0.0
        if th < IRIS * 1.15:
            k = max(0.0, 1 - (th / (IRIS * 1.15)) ** 2)
            bulge = 0.085 * k ** 1.6
        rad = R * (1 + bulge)
        row = []
        for i in range(nu):
            ph = 2 * math.pi * i / nu
            row.append((rad * math.sin(th) * math.cos(ph), -rad * math.cos(th), rad * math.sin(th) * math.sin(ph)))
        rows.append(row)
    m.grid(rows, "eyeball", close_u=True)
    # planar front UVs so the iris reads in previews (Unreal computes its own from position)
    half = R * math.sin(IRIS)
    for fi, face in enumerate(m.f):
        m.uv[fi] = [(m.v[i][0] / (2 * half) + 0.5, m.v[i][2] / (2 * half) + 0.5) for i in face]
    return m


def lid_edges(u, closed=0.0):
    f = max(0.0, 1 - (u / WN) ** 2)
    tilt = 0.055 * u
    top = HT * f ** 0.62 + tilt
    bot = -HB * f ** 0.78 + tilt
    meet = -0.13 * f ** 0.6 + tilt
    return (top + (meet + 0.004 - top) * closed, bot + (meet - 0.004 - bot) * closed)


def lid_surface(u, s, upper):
    top, bot = lid_edges(u)
    edge = top if upper else bot
    outer_r = 1.19
    w_out = math.sqrt(max(0.02, outer_r ** 2 - u * u)) * (1 if upper else -0.94)
    w = edge + (w_out - edge) * s ** 1.12
    rr = 1.025 + 0.095 * smoothstep(0.0, 0.07, s) - 0.040 * smoothstep(0.07, 0.2, s) + 0.055 * smoothstep(0.55, 1.0, s)
    if upper:
        rr += -0.050 * math.exp(-((s - 0.34) / 0.045) ** 2) + 0.045 * math.exp(-((s - 0.47) / 0.09) ** 2)
    else:
        rr += -0.032 * math.exp(-((s - 0.26) / 0.05) ** 2) + 0.020 * math.exp(-((s - 0.50) / 0.1) ** 2)
    wr = noise.noise(V((u * 4.0, s * 21.0, 3.0 if upper else 9.0))) * 0.014 + noise.noise(V((u * 13.0, s * 38.0, 1.0))) * 0.005
    wr += noise.noise(V((u * 31.0, s * 9.0, 5.0))) * 0.0022
    rr += wr * smoothstep(0.05, 0.2, s)
    depth = math.sqrt(max(rr * rr - u * u - w * w, 0.0))
    y = -max(depth, 0.13 + 0.05 * smoothstep(0.0, 0.07, s))
    return V((u * R, y * R, w * R))


def lid(upper):
    nu, ns = 190, 64
    m = Mesh()
    us = [-1.13 + 2.26 * i / nu for i in range(nu + 1)]
    rows = [[lid_surface(u, (j / ns) ** 1.25, upper) for u in us] for j in range(ns + 1)]
    m.grid(rows, "eyeskin", flip=not upper, uv_scale=(2.2, 1.35))
    # fold-back under the rim so a moving lid never shows a paper edge
    back = [[lid_surface(u, 0.0, upper), lid_surface(u, 0.0, upper) * 0.985] for u in us]
    m.grid([[p[0] for p in back], [p[1] for p in back]], "eye_rim", flip=upper)
    rim = [lid_surface(u, 0.004, upper) + V((0, -0.012 * R, 0)) for u in us if abs(u) < WN * 0.99]
    m.tube(rim, lambda s: R * 0.019 * (0.35 + math.sin(math.pi * s) ** 0.5), "eye_rim", seg=12)
    r = rng(11 if upper else 12)
    n = 170 if upper else 100
    for k in range(n):
        u = -WN * 0.93 + 1.86 * WN * (k + r.random() * 0.8) / n
        base = lid_surface(u, 0.045, upper) + V((0, -0.01 * R, 0))
        length = R * (0.27 if upper else 0.13) * r.uniform(0.55, 1.15) * (1 - (u / WN) ** 4 * 0.55)
        up = 1 if upper else -1
        side = u * 0.35 + r.uniform(-0.12, 0.12)
        pts = []
        for i in range(8):
            q = i / 7
            pts.append(base + V((side * length * q, -length * 0.85 * math.sin(q * 1.9), up * length * (0.55 * q * q - 0.20 * q))))
        w = r.uniform(0.0075, 0.0125)
        m.tube(pts, lambda s, w=w: R * w * (1 - s * 0.92), "lash", seg=6, caps=False)
    if not upper:                                       # the caruncle in the inner corner
        for k, (du, rad) in enumerate(((-0.93, 0.062), (-0.875, 0.040), (-0.965, 0.036))):
            p = lid_surface(du, 0.0, False) + V((0, -0.015 * R, 0.035 * R))
            m.sphere(p, rad * R, "eye_rim", 24, 16, scale=(1.1, 0.7, 0.85))
    return m


def socket():
    """Skin behind the lids, so rotating them never opens a gap onto bare eyeball."""
    m = Mesh()
    rows = []
    for j in range(20):
        th = math.radians(50) + (math.radians(104) - math.radians(50)) * j / 19
        rad = R * (1.008 + 0.05 * smoothstep(0, 1, j / 19))
        rows.append([(rad * math.sin(th) * math.cos(a) * 1.0, -rad * math.cos(th), rad * math.sin(th) * math.sin(a))
                     for a in (2 * math.pi * i / 120 for i in range(120))])
    m.grid(rows, "eyeskin", close_u=True, uv_scale=(6, 1))
    return m


def cradle():
    r = rng(41)
    m = Mesh()
    iron, rust = "cradle_iron", "cradle_rust"
    m.torus((0, -0.27 * R, 0), 1.215 * R, 0.100 * R, rust, nu=180, nv=20)
    m.torus((0, -0.37 * R, 0), 1.150 * R, 0.034 * R, iron, nu=180, nv=12)
    m.torus((0, -0.31 * R, 0), 1.300 * R, 0.022 * R, iron, nu=180, nv=10)
    m.torus((0, 0.10 * R, 0), 1.34 * R, 0.055 * R, iron, nu=140, nv=12)
    for k in range(44):
        a = 2 * math.pi * k / 44
        c = V((math.cos(a), 0, math.sin(a))) * 1.235 * R
        rot = Matrix.Rotation(-a, 3, "Y")
        m.box((c.x, -0.375 * R, c.z), (0.105 * R, 0.040 * R, 0.13 * R), iron, rot=rot, bevel=0.09)
        for dz in (-0.042, 0.042):
            for dx in (-0.026, 0.026):
                p = c + rot @ V((dx * R, 0, dz * R))
                m.sphere((p.x, -0.400 * R, p.z), 0.011 * R, rust, 10, 6)
        if k % 2 == 0:
            d = c.normalized()
            m.beam(d * 1.28 * R + V((0, -0.33 * R, 0)), d * 1.34 * R + V((0, 0.08 * R, 0)), 0.035 * R, iron, bevel=0.06)
    for k in range(28):
        a = 2 * math.pi * (k + 0.5) / 28
        d = V((math.cos(a), 0, math.sin(a)))
        a2 = a + 2 * math.pi / 28
        d2 = V((math.cos(a2), 0, math.sin(a2)))
        m.beam(d * 1.3 * R + V((0, 0.08 * R, 0)), d * 1.56 * R, 0.040 * R, iron, bevel=0.07)
        m.beam(d * 1.3 * R + V((0, 0.08 * R, 0)), d2 * 1.56 * R, 0.022 * R, iron, bevel=0.04)
    rows = []
    for j in range(17):
        th = math.pi / 2 * j / 16
        rows.append([(1.24 * R * math.cos(th) * math.cos(a), 0.08 * R + 1.1 * R * math.sin(th), 1.24 * R * math.cos(th) * math.sin(a))
                     for a in (2 * math.pi * i / 72 for i in range(72))])
    m.grid(rows, rust, close_u=True, uv_scale=(6, 3))
    for k in range(16):
        a = 2 * math.pi * k / 16
        pts = [(1.27 * R * math.cos(th) * math.cos(a), 0.08 * R + 1.13 * R * math.sin(th), 1.27 * R * math.cos(th) * math.sin(a))
               for th in (math.pi / 2 * j / 12 for j in range(13))]
        m.tube(pts, 0.035 * R, iron, seg=8, caps=False)
    for s in (-1, 1):
        for dz in (-0.34, 0.34):
            m.tube([(s * 1.5 * R, 0.15 * R, dz * R), (s * 2.35 * R, 0.5 * R, dz * R * 1.5)], 0.075 * R, iron, seg=16)
            m.tube([(s * 2.0 * R, 0.38 * R, dz * R * 1.34), (s * 2.75 * R, 0.62 * R, dz * R * 1.72)], 0.045 * R, "chrome", seg=14)
            m.torus((s * 1.55 * R, 0.17 * R, dz * R * 1.02), 0.11 * R, 0.03 * R, rust, axis="X", nu=28, nv=10)
    for _ in range(46):
        a = r.uniform(math.pi * 1.08, math.pi * 1.92)
        b = a + r.uniform(0.12, 0.7) * r.choice((-1, 1))
        rad = r.uniform(1.28, 1.58) * R
        p0 = (math.cos(a) * rad, r.uniform(-0.12, 0.2) * R, math.sin(a) * rad)
        p1 = (math.cos(b) * rad, r.uniform(-0.12, 0.3) * R, math.sin(b) * rad)
        m.tube(catenary(p0, p1, r.uniform(0.12, 0.62) * R, 26), r.uniform(0.007, 0.018) * R, "cable", seg=6, caps=False)
    for _ in range(14):
        a = r.uniform(math.pi * 0.12, math.pi * 0.88)
        p0 = (math.cos(a) * 1.55 * R, 0.1 * R, math.sin(a) * 1.55 * R)
        p1 = (math.cos(a) * 3.2 * R + r.uniform(-4, 4), 0.9 * R, 4.2 * R)
        m.tube([p0, p1], r.uniform(0.008, 0.016) * R, "cable", seg=6, caps=False)
    for _ in range(10):
        x = r.uniform(-1.1, 1.1) * R
        p0 = V((x, 0.05 * R, -math.sqrt(max(0.1, (1.5 * R) ** 2 - x * x))))
        pts = [p0 + V((math.sin(i * 0.7 + x) * 0.35, i * 0.05, -i * r.uniform(0.8, 1.7))) for i in range(r.randint(4, 9))]
        m.tube(pts, 0.007 * R, "cable", seg=6)
    m.box((0, 0.05 * R, -1.62 * R), (0.5 * R, 0.4 * R, 0.24 * R), rust, bevel=0.3)
    return m


def great_ring():
    m = Mesh()
    m.torus((0, 0, 0), 1.575 * R, 0.05 * R, "cradle_rust", nu=180, nv=14)
    m.torus((0, -0.02 * R, 0), 1.69 * R, 0.022 * R, "cradle_iron", nu=180, nv=10)
    for k in range(72):
        a = 2 * math.pi * k / 72
        d = V((math.cos(a), 0, math.sin(a)))
        rot = Matrix.Rotation(-a, 3, "Y")
        m.beam(d * 1.58 * R, d * 1.69 * R, 0.016 * R, "cradle_iron", bevel=0.03)
        if k % 6 == 0:
            c = d * 1.69 * R
            m.box((c.x, -0.03 * R, c.z), (0.11 * R, 0.1 * R, 0.09 * R), "cradle_iron", rot=rot, bevel=0.12)
            m.sphere((c.x * 1.035, -0.085 * R, c.z * 1.035), 0.020 * R, "lamp_red", 12, 8)
        elif k % 3 == 0:
            c = d * 1.575 * R
            m.box((c.x, 0, c.z), (0.13 * R, 0.13 * R, 0.07 * R), "cradle_rust", rot=rot, bevel=0.15)
    return m


def boom(length=22.0):
    """Truss from the back of the eye (origin) to the gantry along +Y."""
    m = Mesh()
    n = 10
    for sx in (-1, 1):
        for sz in (-1, 1):
            m.box((sx * 2.2, length / 2, sz * 2.2), (0.55, length, 0.55), "cradle_iron", bevel=0.07)
    for k in range(n):
        y0, y1 = k * length / n, (k + 1) * length / n
        for sx in (-1, 1):
            m.beam((sx * 2.2, y0, -2.2), (sx * 2.2, y1, 2.2), 0.24, "cradle_iron", bevel=0.03)
            m.beam((sx * 2.2, y1, -2.2), (sx * 2.2, y1, 2.2), 0.24, "cradle_iron", bevel=0.03)
        m.beam((-2.2, y0, 2.2), (2.2, y1, 2.2), 0.24, "cradle_iron", bevel=0.03)
    m.tube([(0, 0, 0), (0, length, 0)], 1.1, "cradle_rust", seg=20, caps=False)
    for k in range(5):
        m.torus((0, 2.0 + k * length / 5.2, 0), 1.18, 0.14, "cradle_iron", axis="Y", nu=36, nv=8)
    return m
