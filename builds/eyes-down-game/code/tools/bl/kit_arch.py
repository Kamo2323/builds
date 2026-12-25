"""Modular architecture. Wall modules face +X, span y 0..6 and start at z 0."""
import math

from edlib import Mesh, V, T, RZ, RX, RY, S, rng, catenary

W = 6.0


# ------------------------------------------------------------------ shared details
def wall(m, holes, z0, z1, key, width=W, x=0.0):
    """Flat wall at x with rectangular holes (y0, y1, z0, z1)."""
    ys = sorted({0.0, width, *[h[0] for h in holes], *[h[1] for h in holes]})
    zs = sorted({z0, z1, *[h[2] for h in holes], *[h[3] for h in holes]})
    for a, b in zip(ys, ys[1:]):
        for c, d in zip(zs, zs[1:]):
            if b - a < 1e-4 or d - c < 1e-4:
                continue
            cy, cz = (a + b) / 2, (c + d) / 2
            if any(h[0] < cy < h[1] and h[2] < cz < h[3] for h in holes):
                continue
            m.face([(x, a, c), (x, b, c), (x, b, d), (x, a, d)], key, [(a, c), (b, c), (b, d), (a, d)])


def reveals(m, h, depth, key, x=0.0):
    y0, y1, z0, z1 = h
    a, b = x - depth, x
    m.quad((a, y0, z0), (b, y0, z0), (b, y1, z0), (a, y1, z0), key)
    m.quad((a, y0, z1), (a, y1, z1), (b, y1, z1), (b, y0, z1), key)
    m.quad((a, y0, z0), (a, y0, z1), (b, y0, z1), (b, y0, z0), key)
    m.quad((a, y1, z0), (b, y1, z0), (b, y1, z1), (a, y1, z1), key)


def window(m, h, depth, r, key="window", mullions=1, transom=True, sill=True, bars=False):
    """Recessed window: lit atlas cell, steel frame, mullions, concrete sill with a drip lip."""
    y0, y1, z0, z1 = h
    reveals(m, h, depth, "concrete_dark")
    x = -depth
    ci, cj = r.randrange(4), r.randrange(4)
    p = 0.008
    u0, u1, v0, v1 = ci / 4 + p, (ci + 1) / 4 - p, cj / 4 + p, (cj + 1) / 4 - p
    m.face([(x, y0, z0), (x, y1, z0), (x, y1, z1), (x, y0, z1)], key, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
    cy, cz, wy, wz = (y0 + y1) / 2, (z0 + z1) / 2, y1 - y0, z1 - z0
    f = 0.055
    for c, s in (((x + 0.035, cy, z0 + f / 2), (0.07, wy, f)), ((x + 0.035, cy, z1 - f / 2), (0.07, wy, f)),
                 ((x + 0.035, y0 + f / 2, cz), (0.07, f, wz)), ((x + 0.035, y1 - f / 2, cz), (0.07, f, wz))):
        m.box(c, s, "shutter", bevel=0.006)
    for k in range(1, mullions + 1):
        m.box((x + 0.03, y0 + wy * k / (mullions + 1), cz), (0.05, 0.035, wz - 2 * f), "shutter", bevel=0.004)
    if transom:
        m.box((x + 0.03, cy, z0 + wz * 0.72), (0.05, wy - 2 * f, 0.035), "shutter", bevel=0.004)
    if bars:
        n = max(3, int(wy / 0.13))
        for k in range(1, n):
            m.tube([(x + 0.11, y0 + wy * k / n, z0), (x + 0.11, y0 + wy * k / n, z1)], 0.009, "iron", seg=6, caps=False)
        for z in (z0 + wz * 0.3, z0 + wz * 0.72):
            m.box((x + 0.12, cy, z), (0.012, wy, 0.03), "iron")
    if sill:
        m.box((0.035, cy, z0 - 0.045), (0.11, wy + 0.16, 0.09), "concrete_pale", bevel=0.014)
        m.box((0.075, cy, z0 - 0.100), (0.025, wy + 0.16, 0.025), "concrete_dark", bevel=0.005)
    m.box((0.02, cy, z1 + 0.07), (0.06, wy + 0.24, 0.12), "concrete", bevel=0.012)


def tie_holes(m, r, z0, z1, width=W, step=1.2, skip=()):
    y = 0.45
    while y < width:
        for z in (z0 + 0.35, z1 - 0.35):
            if not any(a - 0.15 < y < b + 0.15 and c - 0.15 < z < d + 0.15 for a, b, c, d in skip):
                m.push(T(0.0, y, z) @ RY(90))
                m.lathe([(0.028, 0.0), (0.028, 0.004), (0.017, 0.004), (0.012, -0.006), (0.0, -0.006)], "concrete_dark", seg=10)
                m.pop()
        y += step


def joint(m, p0, p1, key="black"):
    """A dark recessed panel joint drawn as a hairline strip just proud of the wall."""
    (y0, z0), (y1, z1) = p0, p1
    if abs(y1 - y0) > abs(z1 - z0):
        m.box((0.002, (y0 + y1) / 2, z0), (0.004, abs(y1 - y0), 0.016), key)
    else:
        m.box((0.002, y0, (z0 + z1) / 2), (0.004, 0.016, abs(z1 - z0)), key)


def pipe_run(m, x, y, z0, z1, rad, key="rust", bracket=1.1, seg=12):
    m.tube([(x, y, z0), (x, y, z1)], rad, key, seg=seg, caps=False)
    z = z0 + 0.3
    while z < z1 - 0.1:
        m.torus((x, y, z), rad + 0.008, 0.014, "iron", axis="Z", nu=seg + 4, nv=6)
        m.box((x - rad / 2 - 0.02, y, z), (max(0.02, x), 0.025, 0.04), "iron", bevel=0.004)
        z += bracket
    z = z0 + bracket * 1.6
    while z < z1 - 0.3:
        m.lathe([(rad + 0.004, -0.035), (rad + 0.022, -0.028), (rad + 0.022, 0.028), (rad + 0.004, 0.035)], key,
                seg=seg + 4, c=(x, y, z))
        for k in range(6):
            a = math.pi * 2 * k / 6
            m.box((x + math.cos(a) * (rad + 0.026), y + math.sin(a) * (rad + 0.026), z), (0.016, 0.016, 0.03), "iron", bevel=0.003)
        z += bracket * 2.4


def ac_unit(m, x, y, z, w=0.82, h=0.56, d=0.34, r=None):
    """Condenser box with a round fan grille, on two angle brackets."""
    m.box((x + d / 2, y, z), (d, w, h), "paint_white", bevel=0.025)
    fx = x + d + 0.004
    cy = y - w * 0.12
    rad = h * 0.40
    m.push(T(fx - 0.012, cy, z) @ RY(90))
    m.lathe([(rad, 0.0), (rad * 0.98, 0.008), (0.0, 0.008)], "black", seg=28)
    for k in range(5):
        m.push(RZ(k * 72))
        m.box((rad * 0.5, 0.0, 0.012), (rad * 0.85, rad * 0.34, 0.006), "shutter", rot=RX(22))
        m.pop()
    m.pop()
    for i in range(5):
        m.torus((fx + 0.012, cy, z), rad * (0.25 + 0.19 * i), 0.0045, "iron", axis="X", nu=36, nv=5)
    for a in range(0, 180, 30):
        ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
        m.tube([(fx + 0.016, cy - ca * rad, z - sa * rad), (fx + 0.016, cy + ca * rad, z + sa * rad)], 0.0035, "iron", seg=4, caps=False)
    for k in range(7):
        m.box((fx, y + w * 0.36, z - h * 0.3 + k * h * 0.1), (0.012, w * 0.2, 0.018), "black")
    for s in (-1, 1):
        yy = y + s * w * 0.34
        m.box((x + d / 2, yy, z - h / 2 - 0.02), (d, 0.04, 0.035), "iron", bevel=0.005)
        m.beam((x, yy, z - h / 2 - 0.34), (x + d * 0.85, yy, z - h / 2 - 0.035), 0.028, "iron")
    m.tube(catenary((x + 0.03, y + w / 2 - 0.05, z - h / 2), (x + 0.02, y + w / 2 + 0.28, z - h / 2 - 0.55), 0.08, 10), 0.011, "cable", seg=6)


def cable_sag(m, p0, p1, sag, rad=0.014, seg=6, n=20):
    m.tube(catenary(p0, p1, sag, n), rad, "cable", seg=seg, caps=False)


def junction(m, x, y, z, w, h, d, r):
    m.box((x + d / 2, y, z), (d, w, h), "shutter", bevel=0.012)
    m.box((x + d + 0.006, y, z), (0.012, w - 0.06, h - 0.06), "paint_white" if r.random() < 0.35 else "shutter", bevel=0.004)
    for dy in (-w / 2 + 0.03, w / 2 - 0.03):
        for dz in (-h / 2 + 0.03, h / 2 - 0.03):
            m.sphere((x + d + 0.012, y + dy, z + dz), 0.008, "iron", 8, 5)
    m.box((x + d + 0.016, y + w * 0.25, z), (0.008, 0.03, 0.09), "iron", bevel=0.003)
    for k in range(r.randint(1, 3)):
        yy = y - w / 3 + k * w / 3
        m.tube([(x + 0.04, yy, z + h / 2), (x + 0.04, yy, z + h / 2 + r.uniform(0.3, 1.1))], 0.016, "cable", seg=6, caps=False)


def vent(m, x, y, z, w, h):
    m.box((x + 0.03, y, z), (0.06, w, h), "shutter", bevel=0.01)
    n = max(3, int(h / 0.065))
    for k in range(n):
        zz = z - h / 2 + 0.04 + (h - 0.08) * k / (n - 1)
        m.box((x + 0.068, y, zz), (0.022, w - 0.08, 0.028), "iron", rot=RY(32))


def railing(m, x, y0, y1, z, h=1.02, post=0.5, key="iron"):
    n = max(2, int(round((y1 - y0) / post)))
    for k in range(n + 1):
        y = y0 + (y1 - y0) * k / n
        m.box((x, y, z + h / 2), (0.03, 0.03, h), key, bevel=0.005)
        m.box((x, y, z + 0.012), (0.09, 0.07, 0.024), key, bevel=0.004)
    m.tube([(x, y0, z + h), (x, y1, z + h)], 0.032, key, seg=10)
    for zz in (z + h * 0.62, z + h * 0.24):
        m.tube([(x, y0, zz), (x, y1, zz)], 0.012, key, seg=6, caps=False)


def laundry(m, r, x, y0, y1, z):
    cable_sag(m, (x, y0, z), (x, y1, z), 0.06, rad=0.004, seg=4)
    y = y0 + 0.2
    while y < y1 - 0.5:
        w = r.uniform(0.3, 0.6)
        h = r.uniform(0.45, 0.85)
        rows = []
        for j in range(9):
            q = j / 8
            rows.append([(x + 0.025 * math.sin(i * 1.7 + j) * q, y + w * i / 8, z - 0.05 * math.sin(math.pi * (y - y0) / (y1 - y0)) - h * q)
                         for i in range(9)])
        m.grid(rows, "jacket" if r.random() < 0.6 else "laundry", smooth=True)
        y += w + r.uniform(0.12, 0.4)


def pot(m, x, y, z, r):
    m.lathe([(0.0, 0.0), (0.085, 0.0), (0.12, 0.2), (0.135, 0.21), (0.11, 0.2), (0.0, 0.19)], "rust", seg=16, c=(x, y, z))
    for _ in range(14):
        a, b = r.uniform(0, 6.28), r.uniform(0.3, 1.2)
        L = r.uniform(0.12, 0.34)
        d = V((math.cos(a) * math.sin(b), math.sin(a) * math.sin(b), math.cos(b)))
        base = V((x, y, z + 0.2))
        m.tube([base, base + d * L * 0.6, base + d * L + V((0, 0, -0.05))], lambda q: 0.006 * (1 - q) + 0.001, "paint_teal", seg=4, caps=False)


# ------------------------------------------------------------------ upper facade modules
def facade(variant):
    r = rng(1000 + variant)
    m = Mesh()
    H = 3.2
    body = "concrete" if variant % 3 else "concrete_pale"
    if variant == 0:        # balcony
        holes = [(0.45, 1.95, 0.30, 2.62), (2.35, 3.95, 0.95, 2.62), (4.35, 5.55, 0.95, 2.62)]
        wall(m, holes, 0, H, body)
        for i, h in enumerate(holes):
            window(m, h, 0.30, r, mullions=1, sill=i > 0)
        m.box((0.48, 3.0, 0.12), (0.96, 6.0, 0.22), "concrete_pale", bevel=0.025)
        m.box((0.93, 3.0, -0.02), (0.05, 6.0, 0.07), "concrete_dark", bevel=0.01)
        railing(m, 0.90, 0.04, 5.96, 0.23, h=0.98)
        ac_unit(m, 0.0, 4.9, 0.56, r=r)
        pot(m, 0.6, 0.35, 0.23, r)
        pot(m, 0.68, 2.2, 0.23, r)
        laundry(m, r, 0.55, 1.0, 4.2, 2.2)
    elif variant == 1:      # deep fins
        holes = [(0.35, 2.70, 0.80, 2.72), (3.30, 5.65, 0.80, 2.72)]
        wall(m, holes, 0, H, body)
        for h in holes:
            window(m, h, 0.42, r, mullions=2)
        m.box((0.3, 3.0, 0.18), (0.6, 6.0, 0.34), "concrete_pale", bevel=0.03)
        for y in (0.12, 3.0, 5.88):
            m.box((0.28, y, 1.6), (0.56, 0.22, 3.2), "concrete", bevel=0.025)
            joint(m, (y - 0.14, 0.0), (y - 0.14, H))
        for k in range(4):
            m.box((0.30, 3.0, 2.98 + k * 0.055), (0.42 - k * 0.07, 5.9, 0.018), "iron", rot=RY(18))
        ac_unit(m, 0.0, 1.55, 0.53, w=0.7, h=0.4, d=0.26)
    elif variant == 2:      # services
        holes = [(2.25, 3.55, 1.15, 2.35)]
        wall(m, holes, 0, H, body)
        window(m, holes[0], 0.22, r, mullions=1, bars=True)
        ac_unit(m, 0.0, 0.85, 1.75)
        ac_unit(m, 0.0, 4.55, 0.95, w=0.95, h=0.62)
        for y in (1.62, 1.80, 5.45):
            pipe_run(m, 0.11, y, 0.0, H, 0.045 if y < 5 else 0.085)
        junction(m, 0.0, 4.35, 2.35, 0.45, 0.6, 0.14, r)
        junction(m, 0.0, 3.95, 0.55, 0.30, 0.3, 0.10, r)
        vent(m, 0.0, 5.0, 2.55, 0.6, 0.42)
        m.box((0.16, 3.0, 0.1), (0.32, 6.0, 0.2), "concrete_pale", bevel=0.025)
        cable_sag(m, (0.10, 0.0, 2.95), (0.10, 3.4, 2.90), 0.14)
        cable_sag(m, (0.13, 3.4, 2.90), (0.10, 6.0, 3.02), 0.28, rad=0.022)
        tie_holes(m, r, 0.2, H, skip=holes)
    elif variant == 3:      # ribbon window
        holes = [(0.25, 2.07, 1.05, 2.30), (2.09, 3.91, 1.05, 2.30), (3.93, 5.75, 1.05, 2.30)]
        wall(m, holes, 0, H, body)
        for h in holes:
            window(m, h, 0.24, r, mullions=2, sill=False)
        m.box((0.22, 3.0, 0.92), (0.44, 6.0, 0.16), "concrete_pale", bevel=0.025)
        m.box((0.40, 3.0, 0.83), (0.04, 6.0, 0.05), "concrete_dark", bevel=0.01)
        m.box((0.14, 3.0, 2.46), (0.28, 6.0, 0.14), "concrete", bevel=0.022)
        for k in range(7):
            m.beam((0.0, 0.2 + k * 0.93, 2.90), (0.26, 0.2 + k * 0.93, 2.52), 0.03, "iron")
        pipe_run(m, 0.09, 5.86, 0.0, H, 0.06, key="shutter")
        for k in range(3):
            cable_sag(m, (0.08, 0.0, 0.5 + k * 0.07), (0.08, 6.0, 0.55 + k * 0.05), 0.05 + 0.07 * k)
        for y in (0.9, 2.9, 5.0):
            joint(m, (y, 0.0), (y, 0.84))
    elif variant == 4:      # cells
        holes = [(0.35 + k * 1.45, 1.25 + k * 1.45, 1.0, 2.30) for k in range(4)]
        wall(m, holes, 0, H, body)
        for i, h in enumerate(holes):
            window(m, h, 0.22, r, mullions=1, transom=False, bars=i % 3 == 1)
        m.box((0.2, 3.0, 0.14), (0.4, 6.0, 0.28), "concrete", bevel=0.03)
        for k in range(4):
            m.box((0.22, 0.8 + k * 1.45, 2.54), (0.44, 1.1, 0.06), "concrete_pale", bevel=0.012)
        ac_unit(m, 0.0, 1.55 + 1.45, 0.62, w=0.5, h=0.38, d=0.24)
        for y in (0.12, 1.75, 3.2, 4.65, 5.9):
            joint(m, (y, 0.28), (y, H))
        tie_holes(m, r, 0.2, H, step=1.45, skip=holes)
    elif variant == 5:      # big extract fan
        holes = [(3.7, 5.5, 0.9, 2.4)]
        wall(m, holes, 0, H, body)
        window(m, holes[0], 0.3, r, mullions=1, bars=True)
        m.box((0.16, 1.7, 1.6), (0.32, 2.3, 2.3), "shutter", bevel=0.035)
        m.push(T(0.33, 1.7, 1.6) @ RY(90))
        m.lathe([(0.98, -0.01), (0.98, 0.07), (0.90, 0.07), (0.86, -0.01), (0.0, -0.01)], "iron", seg=48)
        m.lathe([(0.0, 0.0), (0.16, 0.0), (0.12, 0.09), (0.0, 0.10)], "rust", seg=20)
        for k in range(7):
            m.push(RZ(k * 360 / 7))
            m.box((0.49, 0.0, 0.02), (0.68, 0.30, 0.012), "rust", rot=RX(26), bevel=0.003)
            m.pop()
        m.pop()
        for i in range(1, 6):
            m.torus((0.43, 1.7, 1.6), 0.165 * i, 0.008, "iron", axis="X", nu=48, nv=5)
        for a in range(0, 180, 45):
            ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
            m.tube([(0.44, 1.7 - ca * 0.9, 1.6 - sa * 0.9), (0.44, 1.7 + ca * 0.9, 1.6 + sa * 0.9)], 0.009, "iron", seg=5)
        m.box((0.28, 3.25, 2.75), (0.56, 0.7, 0.5), "shutter", bevel=0.05)
        m.box((0.28, 4.6, 2.85), (0.56, 2.0, 0.42), "shutter", bevel=0.05)
        for k in range(4):
            m.box((0.28, 3.75 + k * 0.5, 2.85), (0.60, 0.035, 0.46), "iron", bevel=0.006)
        pipe_run(m, 0.12, 3.2, 0.0, 2.5, 0.07)
        vent(m, 0.0, 4.6, 0.45, 1.3, 0.45)
    elif variant == 6:      # loggia
        holes = [(1.1, 4.9, 0.22, 2.90)]
        wall(m, holes, 0, H, body)
        reveals(m, holes[0], 1.15, "concrete_dark")
        inner = [(1.45, 2.45, 0.22, 2.45), (3.0, 4.6, 1.0, 2.35)]
        m.push(T(-1.15, 0, 0))
        ys = [1.1, 1.45, 2.45, 3.0, 4.6, 4.9]
        for a, b in zip(ys, ys[1:]):
            zs = [0.22, 1.0, 2.35, 2.45, 2.90]
            for c, d in zip(zs, zs[1:]):
                cy, cz = (a + b) / 2, (c + d) / 2
                if any(h[0] < cy < h[1] and h[2] < cz < h[3] for h in inner):
                    continue
                m.face([(0, a, c), (0, b, c), (0, b, d), (0, a, d)], "plaster", [(a, c), (b, c), (b, d), (a, d)])
        window(m, inner[1], 0.08, r, key="window_warm", mullions=2, sill=False)
        m.box((-0.03, 1.95, 1.33), (0.06, 0.96, 2.2), "paint_teal", bevel=0.012)
        m.sphere((0.02, 2.28, 1.2), 0.028, "chrome")
        m.pop()
        m.box((0.05, 3.0, 0.13), (0.22, 4.0, 0.18), "concrete_pale", bevel=0.02)
        railing(m, 0.08, 1.14, 4.86, 0.22, h=1.0, post=0.19)
        laundry(m, r, -0.3, 1.3, 4.7, 2.55)
        m.box((-0.5, 3.0, 2.86), (0.05, 0.9, 0.05), "tube_sodium")
        pipe_run(m, 0.1, 0.55, 0.0, H, 0.09)
        junction(m, 0.0, 5.45, 1.5, 0.5, 0.7, 0.16, r)
    else:                   # precast panels
        holes = [(2.2, 3.8, 0.85, 2.45)]
        wall(m, holes, 0, H, body)
        window(m, holes[0], 0.34, r, mullions=1)
        for y in (0.04, 1.5, 4.5, 5.96):
            joint(m, (y, 0.0), (y, H))
            m.box((0.035, y + 0.09 if y < 3 else y - 0.09, 1.6), (0.07, 0.10, 3.2), "concrete_pale", bevel=0.02)
        joint(m, (0.0, 0.04), (6.0, 0.04))
        joint(m, (0.0, 2.95), (6.0, 2.95))
        tie_holes(m, r, 0.0, H, step=0.9, skip=holes)
        pipe_run(m, 0.12, 0.85, 0.0, H, 0.075)
        junction(m, 0.0, 4.95, 1.3, 0.55, 0.75, 0.18, r)
        cable_sag(m, (0.2, 4.95, 0.92), (0.06, 6.0, 0.5), 0.2)
    return m


# ------------------------------------------------------------------ street-level wall modules (z 0..10)
def _deck(m, r, variant):
    """Overhanging walkway with drip edge, brackets and railing, then the upper storey."""
    m.box((0.55, 3.0, 4.85), (1.5, 6.0, 0.5), "concrete_pale", bevel=0.04)
    m.box((1.24, 3.0, 4.70), (0.14, 6.0, 0.80), "concrete", bevel=0.03)
    m.box((1.24, 3.0, 4.27), (0.07, 6.0, 0.06), "concrete_dark", bevel=0.01)
    for y in (0.9, 3.0, 5.1):
        m.prism([(0.0, 3.85), (0.95, 4.6), (0.0, 4.6)], 0.14, "concrete_dark", axis="Y", at=y - 0.07)
    for y in (2.0, 4.0):
        joint_x = 1.312
        m.box((joint_x, y, 4.70), (0.006, 0.018, 0.80), "black")
    railing(m, 1.22, 0.04, 5.96, 5.10, h=1.05, post=0.74)
    if variant % 2 == 0:
        holes = [(0.8, 2.6, 6.4, 8.1), (3.5, 5.3, 6.4, 8.1)]
        wall(m, holes, 4.6, 10.0, "concrete")
        for h in holes:
            window(m, h, 0.38, r, mullions=1, bars=r.random() < 0.3)
        ac_unit(m, 0.0, 3.05, 5.75, w=0.7, h=0.45)
    else:
        wall(m, [], 4.6, 10.0, "concrete")
        for k in range(7):
            m.box((0.13, 1.0 + k * 0.65, 7.6), (0.26, 0.17, 2.4), "concrete_dark", bevel=0.025)
        m.box((0.16, 3.0, 8.95), (0.32, 4.6, 0.14), "concrete_pale", bevel=0.02)
        vent(m, 0.0, 3.0, 5.75, 2.2, 0.55)
    m.box((0.4, 3.0, 9.85), (0.8, 6.0, 0.5), "concrete_pale", bevel=0.05)
    for y in (0.3, 5.7):
        pipe_run(m, 0.14, y, 4.6, 10.0, 0.085, bracket=1.4)


def _buttress(m):
    m.box((0.35, 0.28, 2.3), (0.7, 0.56, 4.6), "concrete_pale", bevel=0.045)
    m.box((0.55, 0.28, 0.25), (1.1, 0.75, 0.5), "concrete_dark", bevel=0.05)
    m.box((0.72, 0.28, 1.55), (0.04, 0.44, 0.9), "paint_ochre", bevel=0.008)
    for k in range(4):
        m.box((0.745, 0.28, 1.22 + k * 0.22), (0.004, 0.42, 0.06), "black", rot=RX(30))
    for z in (0.62, 4.25):
        for y in (0.12, 0.44):
            m.sphere((0.705, y, z), 0.022, "iron", 10, 6)


def podium(variant):
    r = rng(2000 + variant)
    m = Mesh()
    body = "concrete"
    _buttress(m)
    if variant == 0:                            # steel door in a deep doorway
        holes = [(1.9, 4.1, 0.0, 3.0)]
        wall(m, holes, 0, 4.6, body)
        reveals(m, holes[0], 0.9, "concrete_dark")
        m.box((-0.90, 3.0, 1.45), (0.06, 2.14, 2.9), "black")
        m.box((-0.84, 3.0, 1.36), (0.07, 1.5, 2.68), "shutter", bevel=0.015)
        for z in (0.25, 1.36, 2.5):
            m.box((-0.80, 3.0, z), (0.02, 1.36, 0.10), "iron", bevel=0.006)
            for k in range(8):
                m.sphere((-0.785, 2.38 + k * 0.178, z), 0.014, "rust", 8, 5)
        m.box((-0.795, 3.0, 1.95), (0.014, 0.5, 0.22), "black", bevel=0.004)
        m.box((-0.785, 3.0, 1.95), (0.006, 0.42, 0.14), "glass_dirty")
        for k in range(9):                      # pressed ribs
            m.box((-0.803, 2.38 + k * 0.155, 0.78), (0.022, 0.05, 0.86), "shutter", bevel=0.008)
        for k in range(14):                     # worn hazard band on the kick plate
            y = 2.3 + k * 0.102
            m.face([(-0.792, y, 0.02), (-0.792, y + 0.05, 0.02), (-0.792, y + 0.11, 0.2), (-0.792, y + 0.06, 0.2)],
                   "paint_ochre" if k % 2 else "black")
        for z in (0.55, 2.2):                   # hinges
            m.tube([(-0.79, 2.27, z), (-0.79, 2.27, z + 0.24)], 0.032, "rust", seg=10)
        m.torus((-0.74, 3.42, 1.22), 0.17, 0.018, "rust", axis="X", nu=28, nv=8)
        for k in range(3):
            a = k * 2.094 + 0.4
            m.tube([(-0.74, 3.42, 1.22), (-0.74, 3.42 + 0.17 * math.cos(a), 1.22 + 0.17 * math.sin(a))], 0.012, "rust", seg=8)
        m.tube([(-0.80, 3.42, 1.22), (-0.73, 3.42, 1.22)], 0.04, "iron", seg=12)
        for y, z, w, h, key in ((2.55, 2.34, 0.34, 0.48, "poster_watch"), (3.42, 2.3, 0.3, 0.42, "poster_curfew")):
            m.face([(-0.768, y - w / 2, z - h / 2), (-0.768, y + w / 2, z - h / 2), (-0.768, y + w / 2, z + h / 2), (-0.768, y - w / 2, z + h / 2)],
                   key, [(0, 0), (1, 0), (1, 1), (0, 1)])
        m.torus((-0.76, 3.55, 1.75), 0.04, 0.01, "chrome", axis="X", nu=18, nv=8)
        m.box((0.02, 1.62, 1.45), (0.05, 0.22, 0.36), "shutter", bevel=0.01)
        m.sphere((0.05, 1.62, 1.55), 0.018, "lamp_red", 8, 5)
        for k in range(9):
            m.box((0.047, 1.59 + (k % 3) * 0.03, 1.32 + (k // 3) * 0.035), (0.006, 0.02, 0.024), "chrome", bevel=0.002)
        for y in (1.72, 4.28):
            m.box((0.12, y, 1.5), (0.24, 0.3, 3.06), "concrete_dark", bevel=0.03)
        m.box((0.16, 3.0, 3.17), (0.36, 2.9, 0.28), "concrete_pale", bevel=0.035)
        m.box((0.20, 3.0, 3.52), (0.14, 0.62, 0.14), "iron", bevel=0.02)
        m.box((0.275, 3.0, 3.50), (0.012, 0.52, 0.08), "tube_cold")
        vent(m, 0.0, 5.1, 3.6, 0.9, 0.5)
        junction(m, 0.0, 5.0, 1.6, 0.6, 0.85, 0.2, r)
        for k in range(3):
            m.box((-0.45 + k * 0.45 - 0.0, 3.0, -0.02), (0.4, 2.2, 0.04), "floor_stone", bevel=0.008)
    elif variant == 1:                          # roller shutter
        holes = [(1.0, 5.0, 0.0, 3.0)]
        wall(m, holes, 0, 4.6, body)
        reveals(m, holes[0], 0.24, "concrete_dark")
        m.box((-0.25, 3.0, 1.5), (0.02, 4.0, 3.0), "black")
        for k in range(30):
            z = 0.06 + k * 0.0985
            m.push(T(-0.13, 3.0, z))
            m.prism([(-0.046, -0.012), (-0.020, 0.010), (0.020, 0.010), (0.046, -0.012), (0.046, -0.022), (-0.046, -0.022)],
                    0.001, "shutter", axis="Y", at=0.0)
            m.pop()
            m.box((-0.13, 3.0, z), (0.035, 3.94, 0.088), "shutter", bevel=0.016)
        for y in (1.02, 4.98):
            m.box((-0.06, y, 1.5), (0.09, 0.07, 3.0), "iron", bevel=0.01)
        m.box((0.10, 3.0, 3.18), (0.36, 4.4, 0.36), "iron", bevel=0.05)
        m.box((-0.09, 3.0, 0.07), (0.07, 3.94, 0.11), "iron", bevel=0.012)
        for y in (1.7, 4.3):
            m.torus((-0.045, y, 0.10), 0.04, 0.009, "chrome", axis="X", nu=14, nv=6)
            m.box((-0.04, y, 0.045), (0.05, 0.075, 0.085), "rust", bevel=0.012)
        for y in (0.82, 5.3):
            junction(m, 0.0, y, 2.2, 0.26, 0.5, 0.12, r)
        for k in range(6):
            cable_sag(m, (0.06, 1.0 + 0.66 * k, 3.45), (0.06, 1.66 + 0.66 * k, 3.42), 0.09, rad=0.01)
        vent(m, 0.0, 3.0, 3.85, 1.4, 0.4)
    elif variant == 2:                          # open shop front with a lit interior
        holes = [(0.95, 5.35, 0.55, 3.05)]
        wall(m, holes, 0, 4.6, body)
        reveals(m, holes[0], 1.7, "concrete_dark")
        m.face([(-1.7, 0.95, 0.55), (-1.7, 5.35, 0.55), (-1.7, 5.35, 3.05), (-1.7, 0.95, 3.05)], "shop_repair",
               [(0.08, 0.06), (0.92, 0.06), (0.92, 0.94), (0.08, 0.94)])
        m.box((-0.75, 3.15, 0.52), (1.5, 4.4, 0.06), "wood", bevel=0.01)
        for k in range(9):
            y = 1.3 + k * 0.47 + r.uniform(-0.05, 0.05)
            x = -0.5 - r.uniform(0, 0.6)
            kind = r.randrange(3)
            if kind == 0:
                m.lathe([(0.0, 0), (0.07, 0), (0.075, 0.14), (0.04, 0.19), (0.03, 0.24), (0.0, 0.24)], "bottle", seg=14, c=(x, y, 0.55))
            elif kind == 1:
                m.lathe([(0.0, 0), (0.05, 0), (0.03, 0.04), (0.02, 0.22), (0.11, 0.3), (0.10, 0.31), (0.0, 0.28)], "gun_metal", seg=18, c=(x, y, 0.55))
                m.sphere((x, y, 0.82), 0.035, "lamp_warm", 10, 6)
            else:
                m.box((x, y, 0.68), (0.24, 0.3, 0.26), "shutter", bevel=0.02)
                m.torus((x + 0.125, y, 0.68), 0.07, 0.012, "chrome", axis="X", nu=18, nv=8)
        for y in (0.95, 3.15, 5.35):
            m.box((0.0, y, 1.8), (0.09, 0.09, 2.5), "iron", bevel=0.012)
        for z in (0.55, 3.05):
            m.box((0.0, 3.15, z), (0.10, 4.5, 0.09), "iron", bevel=0.012)
        m.box((0.02, 3.15, 0.27), (0.08, 4.4, 0.5), "tile_dark", bevel=0.012)
        m.push(T(0.0, 3.15, 3.25))
        m.prism([(0.0, 0.34), (0.85, 0.0), (0.85, -0.07), (0.0, 0.22)], 4.6, "paint_teal", axis="Y", at=-2.3)
        m.pop()
        for y in (0.9, 5.4):
            m.beam((0.0, y, 3.75), (0.8, y, 3.27), 0.035, "iron")
        m.face([(0.10, 1.85, 3.75), (0.10, 4.45, 3.75), (0.10, 4.45, 4.25), (0.10, 1.85, 4.25)], "plate_shop",
               [(0, 0), (1, 0), (1, 1), (0, 1)])
        m.box((0.05, 3.15, 4.0), (0.08, 2.72, 0.62), "iron", bevel=0.015)
        m.box((-0.3, 3.15, 2.98), (0.08, 3.4, 0.05), "tube_sodium")
    elif variant == 3:                          # meters and services
        wall(m, [], 0, 4.6, body)
        for k, (y, z, sx, sz) in enumerate(((1.35, 1.55, 0.75, 1.1), (2.35, 1.35, 0.55, 0.7), (3.2, 1.75, 0.65, 0.8),
                                             (4.15, 1.4, 0.8, 1.2), (5.25, 1.9, 0.5, 0.6))):
            junction(m, 0.0, y, z, sx, sz, 0.22, r)
            for j in range(2):
                cz = z + sz / 2 - 0.2 - j * 0.3
                m.push(T(0.236, y - sx * 0.18, cz) @ RY(90))
                m.lathe([(0.0, 0), (0.075, 0.0), (0.075, 0.025), (0.06, 0.035), (0.0, 0.035)], "chrome", seg=20)
                m.pop()
        for y in (1.0, 1.95, 2.75, 3.65, 4.7):
            pipe_run(m, 0.07, y, 2.4, 4.4, 0.024, key="shutter", bracket=0.7, seg=8)
        m.tube([(0.14, 0.7, 0.55), (0.14, 5.9, 0.55)], 0.07, "paint_red", seg=14)
        for y in (1.7, 4.6):
            m.torus((0.29, y, 0.55), 0.11, 0.014, "paint_red", axis="X", nu=28, nv=8)
            for a in range(0, 360, 90):
                m.tube([(0.29, y, 0.55), (0.29, y + 0.11 * math.cos(math.radians(a)), 0.55 + 0.11 * math.sin(math.radians(a)))],
                       0.008, "paint_red", seg=5)
            m.tube([(0.14, y, 0.55), (0.29, y, 0.55)], 0.022, "iron", seg=8)
        for k in range(4):
            cable_sag(m, (0.1, 0.55, 3.35 + k * 0.09), (0.1, 6.0, 3.4 + k * 0.07), 0.12 + k * 0.11, rad=0.016 + 0.006 * (k % 2))
        m.face([(0.012, 2.1, 2.55), (0.012, 3.9, 2.55), (0.012, 3.9, 3.0), (0.012, 2.1, 3.0)], "plate_warning",
               [(0, 0), (1, 0), (1, 1), (0, 1)])
        tie_holes(m, r, 0.3, 4.4, step=1.1)
    elif variant == 4:                          # drainage stack
        holes = [(2.6, 4.4, 1.6, 3.0)]
        wall(m, holes, 0, 4.6, body)
        window(m, holes[0], 0.28, r, mullions=2, bars=True)
        pipe_run(m, 0.27, 1.25, 0.0, 4.6, 0.19, bracket=1.3, seg=18)
        pipe_run(m, 0.18, 1.75, 0.0, 4.6, 0.09, bracket=1.0)
        pipe_run(m, 0.13, 5.35, 0.0, 4.6, 0.065, bracket=0.9)
        m.tube([(0.27, 1.25, 0.62), (0.45, 1.25, 0.5), (0.6, 1.25, 0.28), (0.62, 1.25, 0.14)], 0.15, "rust", seg=16, caps=False)
        m.torus((0.62, 1.25, 0.14), 0.155, 0.02, "iron", axis="Z", nu=20, nv=6)
        junction(m, 0.0, 4.95, 2.1, 0.5, 0.65, 0.17, r)
        m.torus((0.09, 3.5, 1.0), 0.28, 0.035, "rubber", axis="X", nu=40, nv=8)
        m.torus((0.13, 3.5, 1.0), 0.23, 0.035, "rubber", axis="X", nu=36, nv=8)
        cable_sag(m, (0.13, 3.5, 0.75), (0.45, 2.9, 0.03), 0.02, rad=0.028)
        for k in range(3):
            cable_sag(m, (0.1, 0.55, 3.7 + k * 0.1), (0.1, 6.0, 3.65 + k * 0.1), 0.1 + 0.08 * k)
    else:                                        # posters on a blank wall
        wall(m, [], 0, 4.6, body)
        for k, (y, key, w, h) in enumerate(((1.0, "poster_watch", 1.25, 1.95), (2.45, "poster_watch", 1.25, 1.95),
                                            (3.95, "plate_warning", 1.7, 0.5))):
            z = 1.0 + (0.9 if k == 2 else 0.0)
            tilt = r.uniform(-0.012, 0.012)
            m.face([(0.006, y, z + tilt), (0.006, y + w, z - tilt), (0.006, y + w, z + h - tilt), (0.006, y, z + h + tilt)],
                   key, [(0, 0), (1, 0), (1, 1), (0, 1)])
            for yy, zz in ((y + 0.03, z + 0.04), (y + w - 0.03, z + h - 0.04)):
                m.box((0.012, yy, zz), (0.006, 0.09, 0.05), "paper", rot=RX(40))
        m.box((0.2, 3.0, 3.35), (0.4, 5.3, 0.1), "iron", bevel=0.015)
        for k in range(3):
            m.box((0.34, 1.4 + k * 1.6, 3.27), (0.08, 0.9, 0.05), "iron", bevel=0.01)
            m.box((0.34, 1.4 + k * 1.6, 3.24), (0.05, 0.8, 0.012), "tube_cold")
        junction(m, 0.0, 5.45, 1.5, 0.35, 0.6, 0.14, r)
        for k in range(14):
            y, z = r.uniform(0.7, 5.6), r.uniform(0.05, 0.75)
            m.box((0.008, y, z), (0.004, r.uniform(0.08, 0.25), r.uniform(0.1, 0.3)), "paper", rot=RX(r.uniform(-25, 25)))
    _deck(m, r, variant)
    return m


# ------------------------------------------------------------------ pipes, trusses, lamps, screens
def big_pipe(rad=0.5, length=6.0):
    """Horizontal service main along +Y, origin at its start."""
    m = Mesh()
    m.tube([(0, k * length / 6, 0) for k in range(7)], rad, "rust", seg=28, caps=False)
    for y in (0.08, length * 0.5):
        m.push(T(0, y, 0) @ RX(-90))
        m.lathe([(rad + 0.005, -0.09), (rad + 0.09, -0.075), (rad + 0.09, 0.075), (rad + 0.005, 0.09)], "iron", seg=36)
        for k in range(14):
            a = 2 * math.pi * k / 14
            m.box(((rad + 0.055) * math.cos(a), (rad + 0.055) * math.sin(a), 0.0), (0.045, 0.045, 0.21), "rust", bevel=0.008)
        m.pop()
    m.torus((0, length * 0.78, 0), rad + 0.012, 0.018, "iron", axis="Y", nu=36, nv=6)
    m.box((rad * 0.4, length * 0.5, -rad - 0.14), (0.26, 0.18, 0.26), "iron", bevel=0.02)
    return m


def truss(length=12.0, h=2.6, w=3.0, bay=2.0, deck=True):
    """Box truss along +X centred on the origin."""
    m = Mesh()
    n = max(2, int(round(length / bay)))
    step = length / n
    x0 = -length / 2
    for dy in (-w / 2, w / 2):
        m.box((0, dy, 0), (length, 0.30, 0.30), "iron", bevel=0.035)
        m.box((0, dy, h), (length, 0.30, 0.30), "iron", bevel=0.035)
        for k in range(n + 1):
            x = x0 + k * step
            m.box((x, dy, h / 2), (0.18, 0.18, h), "iron", bevel=0.025)
            for z in (0.16, h - 0.16):
                m.box((x, dy, z), (0.46, 0.34, 0.035), "rust", bevel=0.006)
                for dx in (-0.16, -0.06, 0.06, 0.16):
                    m.sphere((x + dx, dy + (0.175 if dy > 0 else -0.175), z), 0.028, "rust", 8, 5)
            if k < n:
                a, b = (0.0, h) if k % 2 == 0 else (h, 0.0)
                m.beam((x, dy, a), (x + step, dy, b), 0.13, "iron", bevel=0.015)
    for k in range(n + 1):
        x = x0 + k * step
        m.beam((x, -w / 2, h), (x, w / 2, h), 0.14, "iron", bevel=0.015)
        m.beam((x, -w / 2, 0), (x, w / 2, 0), 0.14, "iron", bevel=0.015)
        if k < n:
            m.beam((x, -w / 2, h), (x + step, w / 2, h), 0.08, "iron")
    if deck:
        m.box((0, 0, -0.19), (length, w, 0.08), "concrete_dark", bevel=0.015)
        for dy in (-w / 2 + 0.1, w / 2 - 0.1):
            m.tube([(x0, dy, 1.1), (x0 + length, dy, 1.1)], 0.03, "iron", seg=8)
    return m


def street_lamp():
    """Bracket arm from the wall at the origin, reaching +X."""
    m = Mesh()
    m.box((0.03, 0, 0), (0.06, 0.28, 0.5), "iron", bevel=0.015)
    pts = [(0.05, 0, -0.1), (0.9, 0, 0.62), (1.9, 0, 0.80), (2.55, 0, 0.66)]
    m.tube(pts, 0.055, "iron", seg=12, caps=False)
    m.tube([(0.05, 0, -0.45), (1.0, 0, 0.62)], 0.028, "iron", seg=8, caps=False)
    m.box((2.75, 0, 0.56), (0.70, 0.30, 0.16), "iron", bevel=0.06)
    m.box((2.78, 0, 0.47), (0.52, 0.22, 0.035), "iron", bevel=0.008)
    m.box((2.78, 0, 0.448), (0.44, 0.16, 0.014), "tube_cold")
    for k in range(5):
        m.box((2.56 + k * 0.11, 0, 0.435), (0.008, 0.22, 0.012), "iron")
    for k in range(3):
        cable_sag(m, (0.1, 0.04 * k, 0.2), (2.4, 0.03 * k, 0.66), 0.14 + 0.07 * k, rad=0.008, seg=5)
    return m


def screen(w=2.7, h=1.02, key="led"):
    """Screen face on the +X side, centred on the origin."""
    m = Mesh()
    m.face([(0.07, -w / 2, -h / 2), (0.07, w / 2, -h / 2), (0.07, w / 2, h / 2), (0.07, -w / 2, h / 2)], key,
           [(0, 0), (1, 0), (1, 1), (0, 1)])
    t = 0.07
    for c, s in (((0.03, 0, h / 2 + t / 2), (0.16, w + 2 * t, t)), ((0.03, 0, -h / 2 - t / 2), (0.16, w + 2 * t, t)),
                 ((0.03, w / 2 + t / 2, 0), (0.16, t, h)), ((0.03, -w / 2 - t / 2, 0), (0.16, t, h))):
        m.box(c, s, "iron", bevel=0.014)
    m.box((-0.02, 0, 0), (0.08, w + 0.1, h + 0.1), "black", bevel=0.01)
    m.box((0.14, 0, h / 2 + 0.16), (0.36, w + 0.34, 0.045), "shutter", rot=RY(9), bevel=0.008)
    for y in (-w * 0.36, w * 0.36):
        m.beam((-0.5, y, 0.1), (-0.04, y, 0.0), 0.08, "iron", bevel=0.01)
        for z in (-h / 2 - 0.02, h / 2 + 0.02):
            m.sphere((0.115, y, z), 0.016, "rust", 8, 5)
        cable_sag(m, (-0.06, y, -h / 2 - 0.06), (-0.42, y + 0.3, -h / 2 - 0.5), 0.12, rad=0.012)
    return m


def cable_span(width, sag, rad, seed):
    """Loose cables crossing the street along X, centred on the origin."""
    r = rng(seed)
    m = Mesh()
    for k in range(r.randint(1, 3)):
        dy, dz = r.uniform(-0.2, 0.2), r.uniform(-0.25, 0.25)
        m.tube(catenary((-width / 2, dy, dz), (width / 2, dy * -0.5, -dz), sag * r.uniform(0.8, 1.25), 36),
               rad * r.uniform(0.6, 1.2), "cable", seg=6, caps=False)
    for k in range(r.randint(0, 3)):
        x = r.uniform(-width * 0.35, width * 0.35)
        z = -sag * (1 - (2 * x / width) ** 2)
        if r.random() < 0.5:
            m.tube([(x, 0, z), (x + r.uniform(-0.1, 0.1), 0, z - r.uniform(0.3, 1.2))], rad * 0.5, "cable", seg=5)
        else:
            m.box((x, 0, z - 0.1), (0.22, 0.14, 0.18), "shutter", bevel=0.025)
    return m
