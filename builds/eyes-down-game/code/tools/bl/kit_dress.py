"""Set dressing for the repair shop and the metro platform, built in world (design) coordinates."""
import math

from edlib import Mesh, rng, T, RX, RZ, catenary


def _cable(m, a, b, sag, rad=0.01, key="cable"):
    m.tube(catenary(a, b, sag, 16), rad, key, seg=6, caps=False)


def _face(m, c, r, x_sign=1.0):
    """A spare porcelain face on a board, looking along x_sign."""
    x, y, z = c
    m.sphere((x, y, z), r, "porcelain", 20, 14, scale=(0.5, 0.9, 1.2))
    for s in (-1, 1):
        m.sphere((x + x_sign * r * 0.48, y + s * r * 0.35, z + r * 0.22), r * 0.14, "socket", 8, 6, scale=(0.5, 1.3, 0.7))


def shop():
    """Repair shop interior: x -17.4..-11.4, y 28.9..34.9, floor 0.16, ceiling 3.45."""
    r = rng(4100)
    m = Mesh()
    x0, x1, y0, y1, fz = -17.4, -11.4, 28.9, 34.9, 0.16
    yc = (y0 + y1) / 2

    # painted boards to waist height with a wooden rail
    for x, s in ((x0, 1), (x1, -1)):
        m.box((x + s * 0.01, yc, fz + 0.55), (0.02, y1 - y0, 1.1), "paint_teal")
        m.box((x + s * 0.025, yc, fz + 1.13), (0.05, y1 - y0, 0.05), "wood", bevel=0.008)
    m.box(((x0 + x1) / 2, y1 - 0.01, fz + 0.55), (x1 - x0, 0.02, 1.1), "paint_teal")
    m.box(((x0 + x1) / 2, y1 - 0.025, fz + 1.13), (x1 - x0, 0.05, 0.05), "wood", bevel=0.008)

    # conduits, junction boxes and drooping leads
    for k, (z, key) in enumerate(((3.14, "iron"), (3.03, "rust"))):
        o = 0.08 + 0.035 * k
        m.tube([(x0 + o, y0 + 0.1, z), (x0 + o, y1 - o, z), (x1 - o, y1 - o, z), (x1 - o, y0 + 0.1, z)], 0.024, key, seg=8)
    for x in (-16.9, -15.9, -12.2):
        m.box((x, y1 - 0.07, 3.09), (0.22, 0.12, 0.26), "shutter", bevel=0.015)
        m.sphere((x, y1 - 0.135, 3.15), 0.014, "lamp_red", 8, 6)
        _cable(m, (x, y1 - 0.12, 2.96), (x + r.uniform(-0.45, 0.45), y1 - 0.34, 2.36), 0.18, 0.008)
    for _ in range(11):
        a = (x0 + 0.06, r.uniform(y0 + 0.4, y1 - 0.4), r.uniform(3.12, 3.30))
        b = (x1 - 0.06, r.uniform(y0 + 0.4, y1 - 0.4), r.uniform(3.12, 3.30))
        _cable(m, a, b, r.uniform(0.10, 0.34), r.uniform(0.006, 0.014))

    # a watcher's lens on two chains, waiting to be repaired
    cx, cy, cz = -15.1, 33.5, 2.55
    for s in (-0.34, 0.34):
        m.tube([(cx + s, cy, 3.45), (cx + s * 0.75, cy, cz + 0.28)], 0.008, "iron", seg=6)
    m.torus((cx, cy, cz), 0.40, 0.055, "cradle_iron", axis="Y", nu=64, nv=14)
    m.torus((cx, cy, cz), 0.31, 0.022, "cradle_rust", axis="Y", nu=56)
    m.torus((cx, cy, cz), 0.17, 0.028, "chrome", axis="Y", nu=48)
    m.sphere((cx, cy, cz), 0.30, "glass", 32, 16, scale=(1, 0.2, 1))
    m.sphere((cx, cy + 0.02, cz), 0.15, "black", 24, 12, scale=(1, 0.28, 1))
    m.sphere((cx, cy - 0.065, cz), 0.028, "lamp_red", 10, 8)
    for k in range(12):
        a = k * math.tau / 12
        m.box((cx + 0.40 * math.cos(a), cy, cz + 0.40 * math.sin(a)), (0.06, 0.11, 0.06), "iron", bevel=0.008)
    for k in range(5):
        _cable(m, (cx + r.uniform(-0.3, 0.3), cy + 0.04, cz - 0.3), (cx + r.uniform(-1.2, 1.2), cy + 0.5, 3.3), 0.5, 0.007)

    # tool wall above the workbench
    bx = x0 + 0.04
    m.box((bx, 31.95, 2.12), (0.04, 1.9, 1.3), "wood", bevel=0.01)
    y = 31.12
    while y < 32.8:
        z = 2.62 - r.uniform(0.0, 0.1)
        kind = r.randrange(4)
        if kind == 0:
            m.tube([(bx + 0.05, y, z), (bx + 0.05, y, z - 0.36)], 0.012, "chrome", seg=8)
            m.torus((bx + 0.05, y, z + 0.035), 0.035, 0.012, "chrome", axis="X", nu=18, nv=6)
        elif kind == 1:
            m.tube([(bx + 0.05, y, z), (bx + 0.05, y, z - 0.3)], 0.016, "wood", seg=8)
            m.box((bx + 0.055, y, z + 0.01), (0.04, 0.12, 0.05), "gun_metal", bevel=0.008)
        elif kind == 2:
            m.torus((bx + 0.05, y, z - 0.08), 0.08, 0.014, "cable", axis="X", nu=28, nv=8)
        else:
            m.torus((bx + 0.05, y, z - 0.06), 0.055, 0.012, "chrome", axis="X", nu=24, nv=8)
            m.sphere((bx + 0.045, y, z - 0.06), 0.045, "glass", 16, 8, scale=(0.25, 1, 1))
        y += r.uniform(0.17, 0.24)
    for k in range(6):
        _face(m, (bx + 0.05, 31.2 + k * 0.3, 1.72), 0.085)

    # notes pinned between the shelves and the conduits, clear of the sign at x -14.6
    for _ in range(26):
        x = r.uniform(x0 + 0.3, x1 - 0.3)
        if -15.95 < x < -13.25:
            continue
        m.box((x, y1 - 0.012, r.uniform(2.52, 2.88)), (r.uniform(0.1, 0.2), 0.006, r.uniform(0.12, 0.24)),
              r.choice(("paper", "paper", "cardboard", "paint_ochre")), bevel=0.001)

    # two monitors on the counter running the state broadcast
    for y, h in ((30.85, 0.26), (32.95, 0.30)):
        m.box((-12.45, y, 1.12 + h / 2), (0.34, 0.60, h), "shutter", bevel=0.03)
        xf = -12.625
        m.face([(xf, y + 0.26, 1.15), (xf, y - 0.26, 1.15), (xf, y - 0.26, 1.09 + h), (xf, y + 0.26, 1.09 + h)],
               "led", [(0, 0), (1, 0), (1, 1), (0, 1)])
        _cable(m, (-12.3, y, 1.2), (-12.0, y + 0.4, 0.17), 0.12, 0.008)

    # floor: rubber mat, loose leads, cartons in the dead corner
    m.box((-13.3, 31.9, fz + 0.006), (0.9, 2.6, 0.012), "rubber")
    for _ in range(4):
        ax, ay = r.uniform(-16.6, -14.8), r.uniform(33.4, 34.4)
        bx_, by_ = ax + r.uniform(1.0, 2.2), r.uniform(33.2, 34.5)
        phase = r.uniform(0, math.tau)
        pts = [(ax + (bx_ - ax) * i / 24, ay + (by_ - ay) * i / 24 + 0.16 * math.sin(phase + i * 0.55), fz + 0.014)
               for i in range(25)]
        m.tube(pts, 0.009, "cable", seg=6)
    m.box((-12.15, 34.55, fz + 0.2), (0.58, 0.52, 0.4), "cardboard", bevel=0.02)
    m.box((-12.1, 34.57, fz + 0.57), (0.44, 0.4, 0.34), "cardboard", bevel=0.02)
    m.lathe([(0.0, 0.0), (0.16, 0.0), (0.17, 0.62), (0.12, 0.68), (0.0, 0.68)], "rust", seg=20, c=(-11.75, 34.62, fz))
    return m


def platform():
    """Metro platform: x 17..25, y 20..50, floor -4.4, ceiling -0.55."""
    r = rng(4200)
    m = Mesh()
    pz, cz = -4.4, -0.55

    # pipes below the ceiling beams along the tiled wall
    for k, (x, rad, key) in enumerate(((17.32, 0.07, "rust"), (17.6, 0.05, "iron"), (17.82, 0.032, "paint_red"))):
        m.tube([(x, 20.1, cz - 0.4 - 0.03 * k), (x, 49.9, cz - 0.4 - 0.03 * k)], rad, key, seg=10)
    for i in range(10):
        y = 21.0 + i * 3.1
        m.box((17.58, y, cz - 0.33), (0.72, 0.05, 0.03), "iron", bevel=0.004)
        for x in (17.2, 17.93):
            m.box((x, y, cz - 0.16), (0.03, 0.05, 0.34), "iron")

    # the two columns: plinth, red bands, riveted corner angles, help point
    for y in (28.5, 40.5):
        x = 20.9
        m.box((x, y, pz + 0.12), (0.56, 0.56, 0.24), "tile_dark", bevel=0.03)
        for z in (pz + 1.25, pz + 1.45):
            m.box((x, y, z), (0.45, 0.45, 0.07), "paint_red", bevel=0.01)
        m.box((x, y, cz - 0.42), (0.6, 0.6, 0.14), "concrete_pale", bevel=0.03)
        for dx in (-0.215, 0.215):
            for dy in (-0.215, 0.215):
                m.box((x + dx, y + dy, pz + 1.85), (0.035, 0.035, 3.2), "rust", bevel=0.006)
                for k in range(11):
                    m.sphere((x + dx * 1.09, y + dy * 1.09, pz + 0.45 + k * 0.28), 0.012, "iron", 6, 4)
        m.box((x - 0.26, y, pz + 1.85), (0.1, 0.26, 0.36), "shutter", bevel=0.02)
        m.sphere((x - 0.315, y, pz + 1.96), 0.028, "lamp_red", 10, 8)

    # rods for the hanging station sign at y 34
    for x in (18.75, 20.05):
        m.tube([(x, 34.0, cz), (x, 34.0, cz - 0.52)], 0.012, "iron", seg=6)

    # a station clock stopped at 3:17, readable from both directions
    c = (19.8, 29.9, cz - 0.95)
    m.tube([(c[0], c[1], cz), (c[0], c[1], c[2] + 0.32)], 0.018, "iron", seg=8)
    m.torus(c, 0.31, 0.04, "iron", axis="Y", nu=56, nv=10)
    m.sphere(c, 0.29, "paint_white", 40, 16, scale=(1, 0.24, 1))
    for side in (-1, 1):
        yf = c[1] + side * 0.075
        for k in range(12):
            a = k * math.tau / 12
            m.sphere((c[0] + 0.24 * math.sin(a), yf, c[2] + 0.24 * math.cos(a)), 0.011, "black", 6, 4)
        for length, minutes, width in ((0.14, 98.5 / 6, 0.022), (0.22, 17.0, 0.014)):
            a = minutes * math.tau / 60
            m.beam((c[0], yf, c[2]), (c[0] - side * length * math.sin(a), yf, c[2] + length * math.cos(a)), width, "black")

    # drain gratings beside the platform edge
    for i in range(8):
        y = 22.0 + i * 3.7
        m.box((21.3, y, pz + 0.003), (0.24, 0.62, 0.006), "black")
        for k in range(9):
            m.box((21.3, y - 0.26 + k * 0.065, pz + 0.009), (0.24, 0.018, 0.008), "iron", bevel=0.002)

    # litter drifted against the wall and the edge
    for _ in range(110):
        x = r.choice((r.uniform(17.08, 17.7), r.uniform(17.1, 18.5), r.uniform(20.3, 21.7)))
        y = r.uniform(20.3, 49.7)
        w = r.uniform(0.05, 0.17)
        m.push(T(x, y, pz + 0.004 + r.random() * 0.006) @ RZ(r.uniform(0, 360)))
        m.box((0, 0, 0), (w, w * r.uniform(0.4, 0.9), 0.002),
              r.choice(("paper", "cardboard", "cardboard", "paint_ochre", "rubber")))
        m.pop()
    return m
