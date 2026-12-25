"""Ground detail, street and interior props, metro, rooftop, cloth, glass, far city."""
import math

from mathutils import noise

from edlib import Mesh, V, T, RZ, RX, RY, S, rng, catenary
from kit_arch import railing, pipe_run, junction, vent, cable_sag


# ------------------------------------------------------------------ ground
def ground_quad(x0, x1, y0, y1, key="street", z=0.0, step=2.0):
    m = Mesh()
    nx, ny = max(1, int(math.ceil((x1 - x0) / step))), max(1, int(math.ceil((y1 - y0) / step)))
    for i in range(nx):
        for j in range(ny):
            a, b = x0 + (x1 - x0) * i / nx, x0 + (x1 - x0) * (i + 1) / nx
            c, d = y0 + (y1 - y0) * j / ny, y0 + (y1 - y0) * (j + 1) / ny
            m.face([(a, c, z), (b, c, z), (b, d, z), (a, d, z)], key, [(a, c), (b, c), (b, d), (a, d)])
    return m


def slab(seed):
    """A broken paving slab that stands a little proud of the water."""
    r = rng(300 + seed)
    m = Mesh()
    n = r.randint(6, 9)
    pts = []
    for k in range(n):
        a = 2 * math.pi * k / n + r.uniform(-0.25, 0.25)
        rad = r.uniform(0.28, 0.55)
        pts.append((rad * math.cos(a), rad * math.sin(a) * r.uniform(0.6, 0.9)))
    top = [(x * 0.94, y * 0.94) for x, y in pts]
    tz = [r.uniform(0.012, 0.035) for _ in pts]
    centre = (0, 0, 0.028)
    for i in range(n):
        j = (i + 1) % n
        a, b = (*top[i], tz[i]), (*top[j], tz[j])
        m.face([centre, a, b], "floor_stone", [(0, 0), (a[0], a[1]), (b[0], b[1])])
        m.face([(*pts[i], -0.01), (*pts[j], -0.01), b, a], "concrete_dark")
    return m


def grate():
    m = Mesh()
    m.box((0, 0, 0.004), (1.0, 0.62, 0.008), "black")
    for c, s in (((0, 0.33, 0.012), (1.08, 0.055, 0.026)), ((0, -0.33, 0.012), (1.08, 0.055, 0.026)),
                 ((0.52, 0, 0.012), (0.055, 0.66, 0.026)), ((-0.52, 0, 0.012), (0.055, 0.66, 0.026))):
        m.box(c, s, "iron", bevel=0.008)
    for k in range(13):
        m.box((-0.45 + k * 0.075, 0, 0.014), (0.024, 0.60, 0.022), "iron", bevel=0.005)
    return m


def manhole():
    m = Mesh()
    m.lathe([(0.46, 0.0), (0.455, 0.022), (0.41, 0.022), (0.40, 0.008), (0.385, 0.018), (0.0, 0.018)], "iron", seg=48)
    for i in range(-5, 6):
        for j in range(-5, 6):
            x, y = i * 0.065, j * 0.065
            if math.hypot(x, y) < 0.32 and (i + j) % 2 == 0:
                m.box((x, y, 0.022), (0.042, 0.042, 0.008), "rust", rot=RZ(45), bevel=0.004)
    return m


def debris(seed):
    """A scatter of grit, cap, butt and torn paper about 0.5 m across."""
    r = rng(400 + seed)
    m = Mesh()
    for _ in range(26):
        x, y = r.gauss(0, 0.16), r.gauss(0, 0.16)
        s = r.uniform(0.008, 0.035)
        m.sphere((x, y, s * 0.35), s, "concrete_dark", 6, 4, scale=(r.uniform(0.7, 1.4), r.uniform(0.7, 1.4), 0.55))
    for _ in range(5):
        x, y = r.gauss(0, 0.2), r.gauss(0, 0.2)
        w, h = r.uniform(0.05, 0.16), r.uniform(0.04, 0.12)
        m.push(T(x, y, 0.008) @ RZ(r.uniform(0, 360)))
        rows = [[(-w / 2 + w * i / 3, -h / 2 + h * j / 3, 0.006 * noise.noise(V((i * 1.3, j * 1.7, seed)))) for i in range(4)] for j in range(4)]
        m.grid(rows, "paper", smooth=False)
        m.pop()
    for _ in range(3):
        x, y, a = r.gauss(0, 0.2), r.gauss(0, 0.2), r.uniform(0, 3.14)
        m.tube([(x, y, 0.006), (x + 0.04 * math.cos(a), y + 0.04 * math.sin(a), 0.006)], 0.0045, "plaster", seg=8)
    return m


def curb(length=6.0):
    m = Mesh()
    k = 0.0
    r = rng(9)
    while k < length - 0.01:
        ln = min(r.uniform(0.9, 1.5), length - k)
        m.box((0.16, k + ln / 2, 0.045), (0.32, ln - 0.012, 0.11), "concrete_pale", bevel=0.018)
        k += ln
    return m


# ------------------------------------------------------------------ physics props (origin at centre of mass)
def crate():
    m = Mesh()
    s = 0.62
    m.box((0, 0, 0), (s - 0.07, s - 0.07, s - 0.07), "black")
    for axis in range(3):
        for side in (-1, 1):
            for k in range(4):
                c = [0, 0, 0]
                sz = [0.135, 0.135, 0.135]
                u, v = (axis + 1) % 3, (axis + 2) % 3
                c[axis] = side * (s / 2 - 0.030)
                c[u] = -0.225 + k * 0.15
                sz[axis], sz[u], sz[v] = 0.024, 0.138, s - 0.05
                m.box(c, sz, "wood", bevel=0.006)
    h = s / 2
    for a in (-1, 1):
        for b in (-1, 1):
            m.box((a * (h - 0.025), b * (h - 0.025), 0), (0.05, 0.05, s), "iron", bevel=0.008)
            m.box((a * (h - 0.025), 0, b * (h - 0.025)), (0.05, s, 0.05), "iron", bevel=0.008)
            m.box((0, a * (h - 0.025), b * (h - 0.025)), (s, 0.05, 0.05), "iron", bevel=0.008)
    return m


def barrel():
    m = Mesh()
    R, H = 0.29, 0.88
    prof = [(0.0, -H / 2), (R - 0.025, -H / 2), (R, -H / 2 + 0.02), (R, -H / 2 + 0.05), (R - 0.012, -H / 2 + 0.07)]
    for z in (-0.15, 0.15):
        prof += [(R - 0.012, z - 0.035), (R + 0.006, z), (R - 0.012, z + 0.035)]
    prof += [(R - 0.012, H / 2 - 0.07), (R, H / 2 - 0.05), (R, H / 2 - 0.015), (R - 0.02, H / 2), (R - 0.035, H / 2 - 0.02), (0.0, H / 2 - 0.02)]
    m.lathe(prof, "paint_teal", seg=36)
    m.lathe([(0.0, H / 2 - 0.02), (0.045, H / 2 - 0.02), (0.045, H / 2 - 0.004), (0.0, H / 2 - 0.004)], "chrome", seg=14, c=(0.13, 0.05, 0))
    return m


def bottle():
    m = Mesh()
    m.lathe([(0.0, -0.14), (0.034, -0.14), (0.038, -0.132), (0.038, 0.03), (0.030, 0.065), (0.014, 0.095), (0.014, 0.135),
             (0.017, 0.137), (0.017, 0.147), (0.0, 0.147)], "bottle", seg=20)
    m.lathe([(0.0385, -0.08), (0.0385, -0.01)], "paper", seg=20)
    return m


def can():
    m = Mesh()
    m.lathe([(0.0, -0.06), (0.027, -0.06), (0.033, -0.052), (0.033, 0.052), (0.028, 0.06), (0.026, 0.056), (0.0, 0.055)],
            "chrome", seg=22)
    m.lathe([(0.0333, -0.045), (0.0333, 0.045)], "paint_red", seg=22)
    m.torus((0.008, 0, 0.0575), 0.009, 0.0016, "chrome", axis="Z", nu=10, nv=4)
    return m


def cardboard():
    m = Mesh()
    r = rng(12)
    m.box((0, 0, 0), (0.5, 0.38, 0.32), "cardboard", bevel=0.012)
    m.box((0, 0, 0.161), (0.5, 0.07, 0.004), "paper", bevel=0.001)
    m.box((0.251, 0.0, 0.02), (0.003, 0.14, 0.09), "paper")
    for s in (-1, 1):
        m.box((0, s * 0.14, 0.17 + r.uniform(0, 0.008)), (0.48, 0.13, 0.008), "cardboard", rot=RX(s * r.uniform(3, 14)))
    return m


def bucket():
    m = Mesh()
    m.lathe([(0.0, -0.14), (0.11, -0.14), (0.115, -0.132), (0.14, 0.13), (0.15, 0.14), (0.135, 0.142), (0.128, 0.13), (0.104, -0.12), (0.0, -0.12)],
            "shutter", seg=28)
    m.torus((0, 0, 0.13), 0.148, 0.005, "chrome", axis="X", nu=28, nv=6, arc=(0, 180))
    return m


def trash_bag(seed):
    r = rng(500 + seed)
    m = Mesh()
    nu, nv = 40, 26
    rows = []
    for j in range(nv + 1):
        el = -math.pi / 2 + math.pi * j / nv
        row = []
        for i in range(nu):
            a = 2 * math.pi * i / nu
            d = V((math.cos(el) * math.cos(a), math.cos(el) * math.sin(a), math.sin(el)))
            k = 1 + 0.20 * noise.noise(d * 1.6 + V((seed * 3.1, 0, 0))) + 0.07 * noise.noise(d * 5.0)
            top = max(0.0, d.z) ** 3
            p = V((d.x * 0.34 * k * (1 - top * 0.55), d.y * 0.34 * k * (1 - top * 0.55), d.z * 0.30 * k + 0.12 * top))
            p.z = max(p.z, -0.2)
            row.append(p + V((0, 0, 0.2)))
        rows.append(row)
    m.grid(rows, "trashbag", close_u=True)
    for k in range(3):
        a = 2 * math.pi * k / 3 + r.random()
        m.tube([(0, 0, 0.60), (0.04 * math.cos(a), 0.04 * math.sin(a), 0.66), (0.09 * math.cos(a), 0.09 * math.sin(a), 0.655)],
               lambda q: 0.022 * (1 - q) + 0.004, "trashbag", seg=6)
    return m


def bollard():
    m = Mesh()
    m.lathe([(0.0, 0.0), (0.13, 0.0), (0.13, 0.03), (0.075, 0.06), (0.065, 0.85), (0.085, 0.88), (0.085, 0.92), (0.06, 0.96), (0.0, 0.975)],
            "iron", seg=24)
    m.lathe([(0.0705, 0.70), (0.0695, 0.80)], "paint_ochre", seg=24)
    for k in range(6):
        a = 2 * math.pi * k / 6
        m.sphere((0.108 * math.cos(a), 0.108 * math.sin(a), 0.035), 0.014, "rust", 8, 5)
    return m


def barrier():
    """Checkpoint barrier 2.4 m long, along X."""
    m = Mesh()
    for x in (-1.1, 1.1):
        m.box((x, 0, 0.05), (0.22, 0.7, 0.1), "concrete_dark", bevel=0.02)
        m.box((x, 0, 0.6), (0.09, 0.09, 1.05), "iron", bevel=0.012)
        m.sphere((x, 0, 1.18), 0.055, "lamp_red", 12, 8)
    for z in (0.62, 1.02):
        m.box((0, 0, z), (2.2, 0.05, 0.17), "paint_white", bevel=0.012)
        for k in range(6):
            x = -0.95 + k * 0.38
            m.face([(x, -0.027, z - 0.082), (x + 0.16, -0.027, z - 0.082), (x + 0.26, -0.027, z + 0.082), (x + 0.10, -0.027, z + 0.082)], "paint_red")
            m.face([(x + 0.10, 0.027, z + 0.082), (x + 0.26, 0.027, z + 0.082), (x + 0.16, 0.027, z - 0.082), (x, 0.027, z - 0.082)], "paint_red")
    return m


def gate(width=15.0, height=4.2):
    """Steel checkpoint gate across the street, along X."""
    m = Mesh()
    n = int(width / 0.19)
    for k in range(n + 1):
        x = -width / 2 + width * k / n
        m.box((x, 0, height / 2), (0.045, 0.045, height), "iron", bevel=0.008)
        m.lathe([(0.026, 0.0), (0.0, 0.16)], "rust", seg=6, c=(x, 0, height))
    for z in (0.18, 1.55, height - 0.25):
        m.box((0, -0.04, z), (width, 0.09, 0.14), "iron", bevel=0.02)
        for k in range(0, n + 1, 3):
            m.sphere((-width / 2 + width * k / n, -0.09, z), 0.022, "rust", 8, 5)
    for x in (-width / 2, -width / 6, width / 6, width / 2):
        m.box((x, 0.06, height / 2 + 0.2), (0.3, 0.3, height + 0.4), "concrete_dark", bevel=0.04)
        m.sphere((x, 0.06, height + 0.52), 0.12, "lamp_red", 16, 10)
    m.face([(-1.3, -0.11, 2.1), (1.3, -0.11, 2.1), (1.3, -0.11, 2.75), (-1.3, -0.11, 2.75)], "plate_warning",
           [(0, 0), (1, 0), (1, 1), (0, 1)])
    m.box((0, -0.08, 2.425), (2.7, 0.05, 0.75), "iron", bevel=0.012)
    return m


def vending():
    m = Mesh()
    m.box((0, 0, 0.95), (0.85, 1.15, 1.9), "paint_teal", bevel=0.05)
    m.face([(0.431, -0.48, 0.75), (0.431, 0.25, 0.75), (0.431, 0.25, 1.75), (0.431, -0.48, 1.75)], "billboard_drink",
           [(0.05, 0.3), (0.95, 0.3), (0.95, 0.8), (0.05, 0.8)])
    for y in (-0.5, 0.27):
        m.box((0.437, y, 1.25), (0.022, 0.035, 1.04), "chrome", bevel=0.005)
    for z in (0.73, 1.77):
        m.box((0.437, -0.115, z), (0.022, 0.80, 0.035), "chrome", bevel=0.005)
    for k in range(8):
        m.box((0.437, 0.40, 1.62 - k * 0.09), (0.018, 0.09, 0.055), "chrome", bevel=0.008)
    m.box((0.437, 0.40, 0.78), (0.015, 0.11, 0.16), "black", bevel=0.01)
    m.box((0.436, -0.12, 0.38), (0.02, 0.6, 0.2), "black", bevel=0.01)
    m.box((0.42, 0.0, 1.85), (0.05, 1.0, 0.05), "tube_cold")
    return m


def kiosk():
    """Public terminal with a screen on +X."""
    m = Mesh()
    m.box((0, 0, 0.06), (0.62, 0.80, 0.12), "concrete_dark", bevel=0.025)
    m.box((-0.02, 0, 0.75), (0.26, 0.42, 1.3), "iron", bevel=0.04)
    m.box((0.0, 0, 1.66), (0.30, 0.95, 0.62), "iron", bevel=0.05)
    m.face([(0.152, -0.42, 1.42), (0.152, 0.42, 1.42), (0.152, 0.42, 1.91), (0.152, -0.42, 1.91)], "led",
           [(0, 0), (1, 0), (1, 1), (0, 1)])
    m.box((0.06, 0, 2.01), (0.42, 1.02, 0.05), "shutter", rot=RY(8), bevel=0.01)
    m.box((0.14, 0, 1.18), (0.12, 0.40, 0.06), "shutter", rot=RY(24), bevel=0.012)
    for k in range(12):
        m.box((0.165 + (k // 4) * 0.022, -0.12 + (k % 4) * 0.08, 1.222 - (k // 4) * 0.01), (0.016, 0.05, 0.008), "chrome", rot=RY(24), bevel=0.002)
    return m


# ------------------------------------------------------------------ interior
def counter(length=2.6):
    m = Mesh()
    m.box((0, 0, 0.45), (0.55, length, 0.9), "wood", bevel=0.012)
    m.box((0.03, 0, 0.93), (0.70, length + 0.1, 0.06), "iron", bevel=0.012)
    for k in range(int(length / 0.42)):
        y = -length / 2 + 0.26 + k * 0.42
        m.box((0.282, y, 0.46), (0.016, 0.34, 0.68), "wood", bevel=0.006)
        m.sphere((0.30, y + 0.11, 0.62), 0.014, "chrome", 8, 5)
    m.tube([(0.36, -length / 2, 0.18), (0.36, length / 2, 0.18)], 0.022, "chrome", seg=10)
    return m


def stool():
    m = Mesh()
    m.lathe([(0.0, 0.215), (0.16, 0.215), (0.17, 0.235), (0.16, 0.262), (0.0, 0.27)], "rubber", seg=24)
    m.lathe([(0.022, -0.27), (0.022, 0.21)], "chrome", seg=12)
    m.torus((0, 0, -0.06), 0.13, 0.009, "chrome", axis="Z", nu=24, nv=6)
    for k in range(4):
        a = math.pi / 2 * k
        m.tube([(0, 0, -0.12), (0.19 * math.cos(a), 0.19 * math.sin(a), -0.27)], 0.015, "iron", seg=8)
        m.tube([(0, 0, -0.06), (0.13 * math.cos(a), 0.13 * math.sin(a), -0.06)], 0.007, "chrome", seg=6)
    return m


def shelf_unit(seed, length=2.2):
    """Wall shelving facing +X full of lenses, jars, parts and porcelain heads."""
    r = rng(600 + seed)
    m = Mesh()
    for y in (-length / 2, 0.0, length / 2):
        m.box((0.16, y, 1.15), (0.32, 0.045, 2.3), "wood", bevel=0.008)
    for level, z in enumerate((0.28, 0.82, 1.36, 1.90)):
        m.box((0.16, 0, z), (0.34, length, 0.035), "wood", bevel=0.007)
        y = -length / 2 + 0.14
        while y < length / 2 - 0.12:
            kind = r.randrange(6)
            x = 0.17 + r.uniform(-0.05, 0.05)
            zz = z + 0.018
            if kind == 0:
                h = r.uniform(0.12, 0.28)
                m.lathe([(0.0, 0), (0.055, 0), (0.058, h - 0.03), (0.04, h), (0.0, h)], "bottle", seg=14, c=(x, y, zz))
            elif kind == 1:
                rad = r.uniform(0.05, 0.085)
                m.torus((x, y, zz + rad + 0.02), rad, 0.012, "chrome", axis="X", nu=28, nv=8)
                m.sphere((x, y, zz + rad + 0.02), rad - 0.008, "glass", 20, 10, scale=(0.3, 1, 1))
                m.lathe([(0.04, 0), (0.0, 0.03)], "iron", seg=12, c=(x, y, zz))
            elif kind == 2:
                m.box((x, y, zz + 0.07), (0.2, 0.17, 0.14), "shutter", bevel=0.012)
                m.box((x + 0.105, y, zz + 0.09), (0.008, 0.07, 0.03), "paper", bevel=0.001)
            elif kind == 3:                                  # a porcelain head on a stand
                m.lathe([(0.05, 0), (0.035, 0.025), (0.028, 0.08)], "iron", seg=12, c=(x, y, zz))
                m.sphere((x, y, zz + 0.175), 0.082, "porcelain", 24, 16, scale=(0.95, 0.85, 1.2))
                for s in (-1, 1):
                    m.sphere((x + 0.07, y + s * 0.028, zz + 0.19), 0.013, "socket", 10, 6, scale=(0.5, 1.3, 0.7))
                m.sphere((x + 0.079, y, zz + 0.165), 0.011, "porcelain", 8, 6, scale=(1.1, 0.8, 1.6))
            elif kind == 4:
                for k in range(3):
                    m.box((x, y + k * 0.035, zz + 0.09), (0.17, 0.03, r.uniform(0.15, 0.19)), "cardboard" if k % 2 else "paint_red", bevel=0.004)
            else:
                m.torus((x, y, zz + 0.022), r.uniform(0.04, 0.08), 0.018, "cable", axis="Z", nu=24, nv=8)
            y += r.uniform(0.17, 0.3)
    return m


def hanging_lamp():
    m = Mesh()
    m.tube([(0, 0, 0), (0, 0, -0.55)], 0.006, "cable", seg=5)
    m.lathe([(0.03, -0.54), (0.06, -0.58), (0.20, -0.70), (0.205, -0.715), (0.19, -0.71), (0.05, -0.62), (0.0, -0.61)], "paint_ochre", seg=28)
    m.sphere((0, 0, -0.665), 0.055, "lamp_warm", 16, 10)
    return m


def workbench():
    m = Mesh()
    m.box((0, 0, 0.86), (0.75, 1.7, 0.06), "wood", bevel=0.012)
    for x in (-0.32, 0.32):
        for y in (-0.78, 0.78):
            m.box((x, y, 0.42), (0.06, 0.06, 0.84), "iron", bevel=0.01)
    m.box((0, 0, 0.25), (0.68, 1.6, 0.03), "wood", bevel=0.006)
    r = rng(71)
    for _ in range(16):
        x, y = r.uniform(-0.25, 0.25), r.uniform(-0.72, 0.72)
        if r.random() < 0.5:
            a = r.uniform(0, 6.28)
            m.tube([(x, y, 0.9), (x + 0.16 * math.cos(a), y + 0.16 * math.sin(a), 0.9)], 0.009, "chrome", seg=8)
        else:
            m.lathe([(0.0, 0.0), (r.uniform(0.02, 0.05), 0.0), (0.02, r.uniform(0.02, 0.07)), (0.0, 0.07)], "gun_metal", seg=14, c=(x, y, 0.89))
    # magnifier on an arm
    m.tube([(-0.3, 0.55, 0.89), (-0.22, 0.45, 1.32), (0.02, 0.22, 1.36)], 0.014, "chrome", seg=8)
    m.torus((0.06, 0.18, 1.34), 0.1, 0.016, "paint_white", axis="Z", nu=36, nv=8)
    m.sphere((0.06, 0.18, 1.34), 0.092, "glass", 24, 10, scale=(1, 1, 0.16))
    return m


# ------------------------------------------------------------------ fire escape, stairs, roof
def stair_flight(steps=16, rise=0.2, run=0.28, width=1.1):
    """Open steel stair climbing along +Y from the origin."""
    m = Mesh()
    for k in range(steps):
        z = (k + 1) * rise
        y = k * run + run / 2
        m.box((0, y, z - 0.014), (width, run + 0.02, 0.028), "iron", bevel=0.005)
        m.box((0, y - run / 2 + 0.012, z + 0.001), (width, 0.024, 0.012), "paint_ochre", bevel=0.002)
        for j in range(3):
            m.box((0, y - 0.06 + j * 0.065, z + 0.003), (width - 0.1, 0.014, 0.006), "rust", bevel=0.001)
    top = V((0, steps * run, steps * rise))
    for x in (-width / 2 - 0.02, width / 2 + 0.02):
        m.beam((x, 0, 0), (x, top.y, top.z), 0.035, "iron", h=0.22, bevel=0.006)
        m.tube([(x, 0, 1.0), (x, top.y, top.z + 1.0)], 0.025, "iron", seg=10)
        for k in range(0, steps + 1, 3):
            z = min(k, steps) * rise
            m.box((x, k * run, z + 0.5), (0.025, 0.025, 1.0), "iron", bevel=0.004)
    return m


def landing(w=2.4, d=1.2):
    """Grated platform centred on the origin, top at z 0."""
    m = Mesh()
    for k in range(int(w / 0.06)):
        m.box((-w / 2 + 0.03 + k * 0.06, 0, -0.012), (0.026, d, 0.024), "iron", bevel=0.003)
    for y in (-d / 2, 0.0, d / 2):
        m.box((0, y, -0.04), (w, 0.05, 0.07), "iron", bevel=0.008)
    for x in (-w / 2, w / 2):
        m.box((x, 0, -0.04), (0.05, d, 0.07), "iron", bevel=0.008)
    return m


def rail_piece(length):
    m = Mesh()
    railing(m, 0.0, 0.0, length, 0.0, h=1.05, post=0.6)
    return m


def water_tank():
    m = Mesh()
    for x in (-0.9, 0.9):
        for y in (-0.9, 0.9):
            m.box((x, y, 0.8), (0.14, 0.14, 1.6), "iron", bevel=0.02)
    for y in (-0.9, 0.9):
        m.beam((-0.9, y, 0.15), (0.9, y, 1.45), 0.07, "iron")
        m.beam((0.9, y, 0.15), (-0.9, y, 1.45), 0.07, "iron")
    prof = [(0.0, 1.6), (1.25, 1.6), (1.28, 1.66)]
    for k in range(5):
        z = 1.75 + k * 0.45
        prof += [(1.28, z - 0.02), (1.31, z), (1.28, z + 0.02)]
    prof += [(1.28, 3.9), (1.34, 3.93), (1.34, 3.98), (0.0, 4.55)]
    m.lathe(prof, "rust", seg=48)
    m.tube([(1.3, 0.2, 1.7), (1.55, 0.2, 1.4), (1.55, 0.2, 0.0)], 0.07, "rust", seg=12)
    for k in range(12):
        m.box((1.33, -0.3, 1.8 + k * 0.18), (0.03, 0.4, 0.03), "iron")
    return m


def roof_fan():
    m = Mesh()
    m.box((0, 0, 0.35), (1.5, 1.5, 0.7), "shutter", bevel=0.05)
    m.lathe([(0.66, 0.70), (0.68, 0.90), (0.62, 0.92), (0.60, 0.72)], "iron", seg=48)
    m.lathe([(0.0, 0.705), (0.60, 0.705)], "black", seg=48)
    m.lathe([(0.0, 0.72), (0.14, 0.72), (0.09, 0.84), (0.0, 0.85)], "rust", seg=20)
    for k in range(6):
        m.push(RZ(k * 60))
        m.box((0.35, 0.0, 0.78), (0.46, 0.24, 0.012), "rust", rot=RX(24))
        m.pop()
    for i in range(1, 6):
        m.torus((0, 0, 0.915), 0.12 * i, 0.007, "iron", axis="Z", nu=48, nv=5)
    for k in range(4):
        m.box((0.752, -0.5 + k * 0.33, 0.35), (0.012, 0.2, 0.42), "black")
    return m


def antenna():
    m = Mesh()
    m.box((0, 0, 0.1), (0.6, 0.6, 0.2), "concrete_dark", bevel=0.03)
    m.tube([(0, 0, 0.2), (0, 0, 6.0)], lambda q: 0.055 - 0.035 * q, "iron", seg=10)
    for z, w in ((2.6, 1.3), (3.8, 0.9), (4.9, 0.6)):
        m.tube([(-w / 2, 0, z), (w / 2, 0, z)], 0.014, "iron", seg=6)
        for k in range(5):
            x = -w / 2 + w * k / 4
            m.tube([(x, -0.14, z), (x, 0.14, z)], 0.007, "chrome", seg=5)
    m.sphere((0, 0, 6.05), 0.07, "lamp_red", 12, 8)
    m.push(T(0.12, 0, 1.6) @ RY(65))
    m.lathe([(0.0, 0.0), (0.2, 0.025), (0.36, 0.09), (0.38, 0.11), (0.34, 0.10), (0.0, 0.03)], "paint_white", seg=32)
    m.tube([(0, 0, 0.02), (0, 0, 0.32)], 0.01, "iron", seg=6)
    m.sphere((0, 0, 0.33), 0.035, "gun_dark", 10, 6)
    m.pop()
    return m


def parapet(length=6.0):
    """Roof edge wall along +Y, inner face toward -X."""
    m = Mesh()
    m.box((0, length / 2, 0.45), (0.3, length, 0.9), "concrete", bevel=0.03)
    k = 0.0
    while k < length - 0.01:
        m.box((0, k + 0.74, 0.945), (0.42, 1.47, 0.09), "concrete_pale", bevel=0.02)
        k += 1.5
    return m


# ------------------------------------------------------------------ metro
def tile_wall(length=6.0, height=3.4):
    """Tiled wall facing +X with a skirting, a dado band and a cable tray."""
    m = Mesh()
    m.face([(0, 0, 0), (0, length, 0), (0, length, height), (0, 0, height)], "tile", [(0, 0), (length, 0), (length, height), (0, height)])
    m.box((0.02, length / 2, 0.1), (0.05, length, 0.2), "tile_dark", bevel=0.012)
    m.box((0.02, length / 2, 1.25), (0.04, length, 0.11), "paint_red", bevel=0.01)
    m.box((0.07, length / 2, height - 0.3), (0.16, length, 0.035), "iron", bevel=0.006)
    for k in range(5):
        cable_sag(m, (0.04 + k * 0.022, 0.0, height - 0.255), (0.04 + k * 0.022, length, height - 0.255), 0.004, rad=0.012)
    for k in range(int(length / 1.2)):
        y = 0.6 + k * 1.2
        m.box((0.06, y, height - 0.35), (0.14, 0.03, 0.06), "iron", bevel=0.004)
    return m


def platform_edge(length=6.0):
    """Edge along +Y at x 0, platform on -X."""
    m = Mesh()
    m.box((-0.2, length / 2, -0.06), (0.5, length, 0.12), "concrete_pale", bevel=0.025)
    m.box((-0.52, length / 2, 0.004), (0.14, length, 0.008), "paint_ochre")
    y = 0.05
    while y < length:
        for x in (-0.66, -0.73, -0.80):
            m.lathe([(0.022, 0.0), (0.016, 0.008), (0.0, 0.009)], "paint_ochre", seg=8, c=(x, y, 0))
        y += 0.075
    m.box((-0.02, length / 2, -0.7), (0.12, length, 1.16), "concrete_dark", bevel=0.02)
    return m


def track(length=6.0):
    m = Mesh()
    m.face([(-1.2, 0, 0), (1.2, 0, 0), (1.2, length, 0), (-1.2, length, 0)], "floor_stone", [(-1.2, 0), (1.2, 0), (1.2, length), (-1.2, length)])
    y = 0.2
    while y < length:
        m.box((0, y, 0.05), (2.0, 0.22, 0.1), "wood", bevel=0.015)
        y += 0.6
    for x in (-0.72, 0.72):
        m.box((x, length / 2, 0.11), (0.14, length, 0.02), "rust", bevel=0.004)
        m.box((x, length / 2, 0.155), (0.035, length, 0.08), "rust")
        m.box((x, length / 2, 0.21), (0.075, length, 0.035), "chrome", bevel=0.01)
    m.box((1.05, length / 2, 0.16), (0.09, length, 0.09), "paint_ochre", bevel=0.012)
    return m


def train_car(length=14.0):
    """Stalled car along +Y, doors facing -X, rail height z 0."""
    m = Mesh()
    w, h, z0 = 2.5, 2.55, 0.95
    m.box((0.0, length / 2, z0 - 0.06), (w, length, 0.12), "iron", bevel=0.02)
    m.box((0.0, length / 2, z0 + h + 0.1), (w - 0.08, length, 0.28), "paint_white", bevel=0.13)
    m.box((w / 2 - 0.04, length / 2, z0 + h / 2), (0.08, length, h), "paint_teal", bevel=0.02)
    for end in (0.04, length - 0.04):
        m.box((0, end, z0 + h / 2), (w, 0.08, h), "paint_teal", bevel=0.02)
    x = -w / 2 + 0.04
    openings = []
    y = 0.6
    while y < length - 2.4:
        openings.append((y, y + 1.4, "door"))
        openings.append((y + 1.75, y + 3.55, "window"))
        y += 4.1
    last = 0.0
    for a, b, kind in openings:
        m.box((x, (last + a) / 2, z0 + h / 2), (0.08, a - last, h), "paint_teal", bevel=0.02)
        m.box((x, (a + b) / 2, z0 + h - 0.22), (0.08, b - a, 0.44), "paint_teal", bevel=0.02)
        if kind == "window":
            m.box((x, (a + b) / 2, z0 + 0.45), (0.08, b - a, 0.9), "paint_teal", bevel=0.02)
            m.box((x + 0.005, (a + b) / 2, z0 + 1.52), (0.012, b - a, 1.2), "glass_dirty")
            for yy in (a, b):
                m.box((x - 0.045, yy, z0 + 1.52), (0.02, 0.05, 1.24), "chrome", bevel=0.005)
            for zz in (z0 + 0.9, z0 + 2.12):
                m.box((x - 0.045, (a + b) / 2, zz), (0.02, b - a, 0.05), "chrome", bevel=0.005)
        else:
            for s in (-1, 1):
                c = (a + b) / 2 + s * 0.35
                m.box((x + 0.03, c, z0 + 0.5), (0.04, 0.68, 1.0), "paint_white", bevel=0.01)
                m.box((x + 0.03, c, z0 + 1.55), (0.012, 0.52, 0.9), "glass_dirty")
                for yy in (c - 0.30, c + 0.30):
                    m.box((x + 0.03, yy, z0 + 1.55), (0.045, 0.08, 1.12), "paint_white", bevel=0.006)
                m.box((x - 0.01, c - s * 0.29, z0 + 1.05), (0.02, 0.025, 0.4), "chrome", bevel=0.006)
        last = b
    m.box((x, (last + length) / 2, z0 + h / 2), (0.08, length - last, h), "paint_teal", bevel=0.02)
    for k in range(int(length / 1.5)):
        yy = 0.9 + k * 1.5
        m.box((-0.45, yy, z0 + h - 0.11), (0.09, 1.0, 0.03), "tube_metro")
        m.box((0.75, yy, z0 + 0.45), (0.55, 1.05, 0.1), "rubber", bevel=0.03)
        m.box((1.02, yy, z0 + 0.82), (0.09, 1.05, 0.55), "rubber", bevel=0.03)
    for yy in (0.0, length * 0.25, length * 0.5, length * 0.75, length - 0.1):
        m.tube([(-0.75, yy + 0.05, z0), (-0.75, yy + 0.05, z0 + h)], 0.022, "chrome", seg=10)
    m.face([(x - 0.042, length / 2 - 1.0, z0 + h - 0.36), (x - 0.042, length / 2 + 1.0, z0 + h - 0.36),
            (x - 0.042, length / 2 + 1.0, z0 + h - 0.08), (x - 0.042, length / 2 - 1.0, z0 + h - 0.08)], "led_amber",
           [(1, 0), (0, 0), (0, 1), (1, 1)])
    # red waist stripe, rivet lines and roof ducts
    m.box((x - 0.046, length / 2, z0 + 0.78), (0.012, length, 0.09), "paint_red")
    for z in (z0 + 0.12, z0 + h - 0.40):
        yy = 0.14
        while yy < length:
            m.sphere((x - 0.043, yy, z), 0.012, "chrome", 6, 4)
            yy += 0.28
    for yy in (3.0, 7.4, 11.6):
        m.box((0, yy, z0 + h + 0.27), (1.5, 2.2, 0.16), "shutter", bevel=0.04)
        for k in range(8):
            m.box((0, yy - 0.77 + k * 0.22, z0 + h + 0.355), (1.3, 0.05, 0.02), "iron")
    for yc in (2.6, length - 2.6):
        m.box((0, yc, 0.62), (1.9, 2.6, 0.35), "black", bevel=0.05)
        for dy in (-0.85, 0.85):
            for xx in (-0.74, 0.74):
                m.push(T(xx, yc + dy, 0.46) @ RY(90))
                m.lathe([(0.0, -0.07), (0.3, -0.07), (0.34, -0.04), (0.34, 0.05), (0.26, 0.07), (0.0, 0.09)], "iron", seg=28)
                m.pop()
    return m


def turnstile():
    m = Mesh()
    m.box((0, 0, 0.55), (0.34, 1.0, 1.1), "shutter", bevel=0.05)
    m.box((0, 0, 1.12), (0.36, 1.02, 0.05), "chrome", bevel=0.012)
    m.box((0.17, 0.3, 0.95), (0.012, 0.16, 0.1), "lamp_red", bevel=0.002)
    for k in range(3):
        z = 0.82 - k * 0.0
        a = math.radians(90 * k - 90)
        m.tube([(0.2, -0.1, z), (0.2 + 0.55 * math.cos(a) * 0.9, -0.1 + 0.05 * k, z + 0.55 * math.sin(a) * 0.3)], 0.025, "chrome", seg=10)
    return m


def bench():
    m = Mesh()
    for y in (-0.75, 0.75):
        m.box((0, y, 0.22), (0.45, 0.06, 0.44), "iron", bevel=0.012)
        m.beam((-0.2, y, 0.44), (-0.32, y, 0.95), 0.05, "iron")
    for k in range(4):
        m.box((-0.15 + k * 0.11, 0, 0.46), (0.09, 1.8, 0.035), "wood", bevel=0.008)
    for k in range(3):
        m.box((-0.255 - k * 0.022, 0, 0.62 + k * 0.13), (0.03, 1.8, 0.09), "wood", bevel=0.008)
    return m


# ------------------------------------------------------------------ cloth-like
def banner_cloth(w=1.5, h=2.7, nx=14, nz=26):
    """Hangs from z 0 downwards, face toward -Y. UV v = 1 at the top, so the shader pins it there."""
    m = Mesh()
    rows = []
    for j in range(nz + 1):
        q = j / nz
        rows.append([(-w / 2 + w * i / nx,
                      0.035 * math.sin(i / nx * 9.0 + q * 4.0) * q + 0.02 * math.sin(i / nx * 23.0) * q,
                      -h * q - 0.03 * math.sin(math.pi * i / nx) * q) for i in range(nx + 1)])
    base = len(m.v)
    m.v.extend(tuple(p) for row in rows for p in row)
    for j in range(nz):
        for i in range(nx):
            a = base + j * (nx + 1) + i
            u0, u1 = i / nx, (i + 1) / nx
            v0, v1 = 1 - j / nz, 1 - (j + 1) / nz
            m._emit([a, a + nx + 1, a + nx + 2, a + 1], "banner", [(u0, v0), (u0, v1), (u1, v1), (u1, v0)], True)
    return m


def banner_hardware(w=1.5, h=2.7):
    m = Mesh()
    m.tube([(-w / 2 - 0.12, 0, 0.02), (w / 2 + 0.12, 0, 0.02)], 0.035, "iron", seg=12)
    for s in (-1, 1):
        m.sphere((s * (w / 2 + 0.13), 0, 0.02), 0.052, "rust", 12, 8)
        m.tube([(s * w * 0.3, 0, 0.05), (s * w * 0.12, 0, 0.8)], 0.008, "cable", seg=5)
    for k in range(6):
        m.torus((-w / 2 + 0.1 + k * (w - 0.2) / 5, 0, 0.0), 0.045, 0.008, "chrome", axis="X", nu=16, nv=6)
    return m


def canopy_cloth(width=6.1, depth=3.3, nx=44, ny=26):
    """Tarp from the wall at x=0 out to x=-width, spanning y 0..depth, sagging toward the free edge."""
    m = Mesh()
    rows = []
    for j in range(ny + 1):
        v = j / ny
        row = []
        for i in range(nx + 1):
            u = i / nx
            sag = 0.42 * math.sin(math.pi * u) * (0.35 + 0.65 * math.sin(math.pi * v) ** 0.8)
            belly = 0.30 * math.exp(-((u - 0.85) / 0.17) ** 2) * math.sin(math.pi * v)
            wr = 0.022 * noise.noise(V((u * 7.0, v * 5.0, 2.0))) + 0.008 * noise.noise(V((u * 23.0, v * 19.0, 5.0)))
            row.append((-width * u, depth * v, 0.55 * (1 - u) - sag - belly * 0.6 + wr))
        rows.append(row)
    m.grid(rows, "canopy", smooth=True, uv_scale=(3.0, 1.6))
    return m


def canopy_frame(width=6.1, depth=3.3):
    m = Mesh()
    for y in (0.0, depth):
        m.tube([(0.1, y, 0.55), (-width, y, 0.0)], 0.04, "iron", seg=10)
        m.tube([(0.0, y, 1.6), (-width * 0.82, y, 0.14)], 0.012, "cable", seg=6)
    m.tube([(-width, -0.05, 0.0), (-width, depth + 0.05, 0.0)], 0.045, "rust", seg=12)
    m.tube([(0.05, -0.05, 0.55), (0.05, depth + 0.05, 0.55)], 0.05, "iron", seg=10)
    for k in range(9):
        y = depth * k / 8
        m.torus((-width, y, 0.0), 0.062, 0.009, "chrome", axis="Y", nu=16, nv=6)
    return m


def leaflet():
    m = Mesh()
    rows = [[(-0.11 + 0.22 * i / 3, -0.15 + 0.30 * j / 4, 0.008 * math.sin(j / 4 * 3.14) + 0.004 * math.sin(i * 2.0)) for i in range(4)] for j in range(5)]
    m.grid(rows, "leaflet", smooth=True)
    return m


# ------------------------------------------------------------------ glass
def glass_pane(w=1.4, h=1.5):
    m = Mesh()
    m.box((0, 0, 0), (0.012, w, h), "glass_dirty")
    return m


def glass_shards(w=1.4, h=1.5, seed=3):
    """Pre-cut pieces of the pane: a radial fracture pattern. Each is returned about its own centre."""
    r = rng(700 + seed)
    hw, hh = w / 2, h / 2
    cx, cz = r.uniform(-0.15, 0.15), r.uniform(-0.15, 0.15)
    n = 13
    angles = sorted((2 * math.pi * (k + r.uniform(-0.3, 0.3)) / n) % (2 * math.pi) for k in range(n))

    def edge_hit(a):
        dx, dz = math.cos(a), math.sin(a)
        ts = []
        if dx > 1e-6:
            ts.append((hw - cx) / dx)
        if dx < -1e-6:
            ts.append((-hw - cx) / dx)
        if dz > 1e-6:
            ts.append((hh - cz) / dz)
        if dz < -1e-6:
            ts.append((-hh - cz) / dz)
        t = min(ts)
        return (cx + dx * t, cz + dz * t)

    corners = [(math.atan2(sz * hh - cz, sx * hw - cx) % (2 * math.pi), (sx * hw, sz * hh)) for sx, sz in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
    rings = []
    for a in angles:
        outer = edge_hit(a)
        f1, f2 = r.uniform(0.16, 0.30), r.uniform(0.48, 0.66)
        rings.append([(cx, cz), (cx + (outer[0] - cx) * f1, cz + (outer[1] - cz) * f1),
                      (cx + (outer[0] - cx) * f2, cz + (outer[1] - cz) * f2), outer])
    pieces = []
    for i in range(n):
        j = (i + 1) % n
        a, b = rings[i], rings[j]
        a0, a1 = angles[i], angles[j]
        between = sorted(((ca - a0) % (2 * math.pi), pt) for ca, pt in corners if 0 < (ca - a0) % (2 * math.pi) < (a1 - a0) % (2 * math.pi))
        pieces.append([a[0], a[1], b[1]])
        pieces.append([a[1], a[2], b[2], b[1]])
        pieces.append([a[2], a[3], *[p for _, p in between], b[3], b[2]])
    out = []
    for poly in pieces:
        mx = sum(p[0] for p in poly) / len(poly)
        mz = sum(p[1] for p in poly) / len(poly)
        m = Mesh()
        front = [(0.005, p[0] - mx, p[1] - mz) for p in poly]
        back = [(-0.005, p[0] - mx, p[1] - mz) for p in poly]
        m.face(front, "glass_dirty")
        m.face(back[::-1], "glass_dirty")
        for i in range(len(poly)):
            j = (i + 1) % len(poly)
            m.face([back[i], back[j], front[j], front[i]], "glass_edge")
        out.append((m, (0.0, mx, mz)))
    return out


# ------------------------------------------------------------------ distance
def far_block(variant):
    m = Mesh()
    m.box((0, 0, 0.5), (1, 1, 1), "far_tower")
    if variant % 2:
        m.box((0, 0, 1.08), (0.7, 0.7, 0.16), "far_tower")
        m.box((0.05, 0, 1.24), (0.35, 0.4, 0.16), "far_tower")
    for k in range(variant + 3):
        m.box((0, 0, (k + 1) / (variant + 4)), (1.06, 1.06, 0.008), "far_tower")
    for x, y in ((-0.5, -0.5), (0.5, 0.5), (-0.5, 0.5), (0.5, -0.5)):
        if (variant + int(x * 2) + int(y * 2)) % 3 == 0:
            m.box((x, y, 0.55), (0.09, 0.09, 1.15), "far_tower")
    return m
