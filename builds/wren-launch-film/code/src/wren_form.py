"""A dimensional wren built from the geometry of Wren's own logo (public/wren.svg).

Coordinates start in the logo's 64-unit grid (x right, y down) with z as depth, then map to world units.
Each grain gets a motion group (body, head, upper beak, lower beak) and a colour code.
"""
import numpy as np

SCALE = 0.235
ORIGIN = np.array([32.0, 57.6, 0.0])

# motion groups
BODY, HEAD, BEAK_UP, BEAK_LO, TAIL, WING = 0, 1, 2, 3, 4, 5
# colour codes (see LIGHT_FS)
SAND, TILE, DARK, LIGHT, SPARK, MID = 0, 1, 2, 3, 4, 5


def to_world(p):
    q = (p - ORIGIN) * SCALE
    q[:, 1] *= -1.0
    return q


def _capsule(p, a, b, ra, rb, zscale=1.0):
    a, b = np.array(a, float), np.array(b, float)
    q = p.copy()
    q[:, 2] = (q[:, 2] - a[2]) * zscale + a[2]
    ab = b - a
    t = np.clip(((q - a) @ ab) / (ab @ ab), 0, 1)
    return np.linalg.norm(q - a - t[:, None] * ab, axis=1) - (ra + (rb - ra) * t)


def _ellipsoid(p, c, r, rot=0.0):
    q = p - np.array(c, float)
    if rot:
        cs, sn = np.cos(rot), np.sin(rot)
        x = cs * q[:, 0] + sn * q[:, 1]
        y = -sn * q[:, 0] + cs * q[:, 1]
        q = np.stack([x, y, q[:, 2]], 1)
    r = np.array(r, float)
    k0 = np.linalg.norm(q / r, axis=1)
    k1 = np.linalg.norm(q / (r * r), axis=1)
    return k0 * (k0 - 1.0) / np.maximum(k1, 1e-6)


def _smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def sdf_trunk(p):
    d = _ellipsoid(p, (29.5, 38.5, 0), (15.6, 14.6, 12.6), rot=-0.12)
    d = _smin(d, _ellipsoid(p, (42.6, 27.0, 0), (9.9, 9.6, 8.8)), 5.0)
    d = _smin(d, _capsule(p, (35, 34, 0), (41.5, 28, 0), 8.0, 6.6), 3.0)
    return d


def sdf_tail(p):
    return _capsule(p, (22, 34, 0), (10.6, 13.2, 0), 6.0, 3.4, zscale=2.4)


def sdf_beak_up(p):
    return _capsule(p, (49.5, 25.4, 0), (60.6, 27.2, 0), 2.4, 0.18)


def sdf_beak_lo(p):
    return _capsule(p, (49.5, 28.0, 0), (58.0, 28.6, 0), 1.5, 0.14)


def sdf_wing(side):
    def f(p):
        return _ellipsoid(p, (27.0, 37.6, 11.0 * side), (13.0, 6.4, 2.7), rot=0.20)
    return f


def sdf_legs(p):
    d = np.full(len(p), 1e9)
    for x0, x1, z in ((27.2, 25.4, 3.6), (34.2, 34.8, -3.6)):
        d = np.minimum(d, _capsule(p, (x0, 50.0, z), (x1, 57.2, z), 0.95, 0.75))
        for dx, dz in ((3.6, 1.6), (3.9, -1.4), (-2.6, 0.0)):
            d = np.minimum(d, _capsule(p, (x1, 57.0, z), (x1 + dx, 57.7, z + dz), 0.62, 0.3))
    return d


def sample_surface(f, lo, hi, n, rng, shell=0.5):
    """n points on the zero surface of f, with a little inward thickness. Returns points and normals."""
    lo, hi = np.array(lo, float), np.array(hi, float)
    pts = []
    have = 0
    while have < n:
        c = rng.uniform(lo, hi, (max(n, 20000) * 2, 3))
        d = f(c)
        c = c[np.abs(d) < 1.6]
        for _ in range(4):
            d = f(c)
            g = _grad(f, c)
            c = c - g * d[:, None]
        c = c[np.abs(f(c)) < 0.08]
        pts.append(c)
        have += len(c)
        if len(c) == 0:
            raise RuntimeError("surface sampling failed")
    p = np.concatenate(pts)[:n]
    g = _grad(f, p)
    return p - g * (rng.random(n) ** 2 * shell)[:, None], g


def _grad(f, p, e=0.05):
    g = np.zeros_like(p)
    for k in range(3):
        d = np.zeros(3)
        d[k] = e
        g[:, k] = f(p + d) - f(p - d)
    return g / np.maximum(np.linalg.norm(g, axis=1), 1e-9)[:, None]


def _feathers(p, g, axis_from, axis_to, row_len, around, rng, height=0.95):
    """Displace surface points into overlapping scalloped feathers. Returns points and edge darkness."""
    a = np.array(axis_to, float) - np.array(axis_from, float)
    a /= np.linalg.norm(a)
    q = p - np.array(axis_from, float)
    along = q @ a
    u = np.cross(a, [0, 0, 1.0])
    u /= np.linalg.norm(u)
    v = np.cross(a, u)
    ang = np.arctan2(q @ v, q @ u)
    row = along / row_len
    col = ang * around / (2 * np.pi) + 0.5 * np.floor(row)
    lobe = np.sqrt(np.clip(1 - (2 * (col % 1.0) - 1) ** 2, 0, 1))
    t = (row - 0.55 * lobe) % 1.0
    out = p + g * (height * (t ** 1.5))[:, None]
    return out, t


def build(n, seed=11):
    """Return (world positions (n,3), group, colour, tint)."""
    rng = np.random.default_rng(seed)
    parts = []

    def add(p, group, colour, tint):
        parts.append((p, np.full(len(p), group), np.broadcast_to(colour, len(p)).copy(),
                      np.broadcast_to(tint, len(p)).copy()))

    # trunk and head, feathered
    n_trunk = int(n * 0.50)
    p, g = sample_surface(sdf_trunk, (12, 15, -13), (54, 55, 13), n_trunk, rng, shell=0.9)
    p, t = _feathers(p, g, (50, 25, 0), (14, 44, 0), 3.6, 17, rng)
    head = (np.linalg.norm(p[:, :2] - (43.0, 26.6), axis=1) < 11.6) & (p[:, 0] > 36.5)
    belly = (p[:, 1] - 0.55 * (p[:, 0] - 30) > 41.5)
    brow = head & (np.abs((p[:, 1] - 21.2) + 0.22 * (p[:, 0] - 45)) < 1.05) & (p[:, 0] > 39)
    colour = np.where(belly, LIGHT, SAND)
    colour = np.where((t < 0.16) & ~belly, MID, colour)
    colour = np.where(brow, SPARK, colour)
    tint = np.where(belly, 0.0, 0.25 + 0.55 * (1 - t))
    # eye: a dark bead on each side with a bright catch-light
    dx, dy = p[:, 0] - 45.6, p[:, 1] - 24.6
    eye = (dx * dx + dy * dy < 2.35 ** 2) & (np.abs(p[:, 2]) > 3)
    colour = np.where(eye, DARK, colour)
    glint = eye & ((p[:, 0] - 46.4) ** 2 + (p[:, 1] - 23.8) ** 2 < 0.72 ** 2)
    colour = np.where(glint, SPARK, colour)
    grp = np.where(head, HEAD, BODY)
    for gid in (BODY, HEAD):
        m = grp == gid
        add(p[m], gid, colour[m], tint[m])

    # cocked tail: five flat barred feathers, slightly fanned
    n_tail = int(n * 0.14) // 5
    for k in range(-2, 3):
        ang = np.radians(29.0 + 8.0 * k)
        length = 25.0 - 1.1 * abs(k)
        base = np.array([22.0, 34.5, 1.1 * k])
        tip = base + np.array([-np.sin(ang) * length, -np.cos(ang) * length, 1.5 * k])

        # parametric flat feather: rounded tip, faint central quill
        axis = tip - base
        across = np.cross(axis, [0.0, 0.0, 1.0])
        across /= np.linalg.norm(across)
        u = rng.random(n_tail) ** 0.85
        v = rng.uniform(-1, 1, n_tail)
        width = 2.55 * np.where(u < 0.86, 0.55 + 0.45 * u / 0.86, np.sqrt(np.clip(1 - ((u - 0.86) / 0.14) ** 2, 0, 1)))
        face = np.where(rng.random(n_tail) < 0.5, 1.0, -1.0)
        quill = 0.55 * np.clip(1 - np.abs(v) * 5.0, 0, 1) + 0.22 * ((v * 7.0 + u * 9.0) % 1.0)
        p = base + axis * u[:, None] + across * (v * width)[:, None]
        p[:, 2] += face * (0.42 + quill) - rng.random(n_tail) * 0.25 * face
        g = np.zeros_like(p)
        g[:, 2] = face
        d = np.linalg.norm(p[:, :2] - (22, 34), axis=1)
        bars = np.sin(d * 1.7 + 0.5 * k) > 0.38
        add(p, TAIL, np.where(bars, DARK, MID), 0.55 + 0.1 * k)

    # wings with flight-feather bars
    for side in (1, -1):
        nw = int(n * 0.12)
        p, g = sample_surface(sdf_wing(side), (12, 28, 11 * side - 4), (43, 48, 11 * side + 4), nw, rng, shell=0.4)
        cs, sn = np.cos(0.2), np.sin(0.2)
        lx = cs * (p[:, 0] - 27) + sn * (p[:, 1] - 37.6)
        ly = -sn * (p[:, 0] - 27) + cs * (p[:, 1] - 37.6)
        rows = (ly / 2.1 + 0.035 * lx * lx / 3.0) % 1.0
        p = p + g * (0.75 * rows)[:, None]
        taper = np.clip((lx + 13.0) / 12.0, 0.18, 1.0)
        p[:, 1] = 37.6 + (p[:, 1] - 37.6) * taper + (1 - taper) * 1.5
        bars = (np.sin(lx * 1.5 + ly * 0.5) > 0.45) & (lx < 3)
        add(p, WING, np.where(bars, DARK, np.where(rows < 0.2, SPARK if side else MID, MID)), 0.55)

    n_beak = int(n * 0.022)
    p, _ = sample_surface(sdf_beak_up, (46, 22, -3), (62, 31, 3), n_beak, rng, shell=0.3)
    add(p, BEAK_UP, LIGHT, 0.0)
    p, _ = sample_surface(sdf_beak_lo, (46, 25, -2), (60, 31, 2), int(n_beak * 0.6), rng, shell=0.25)
    add(p, BEAK_LO, LIGHT, 0.2)

    used = sum(len(q[0]) for q in parts)
    p, _ = sample_surface(sdf_legs, (20, 48, -7), (41, 59, 7), n - used, rng, shell=0.25)
    add(p, BODY, MID, 0.8)

    pos = np.concatenate([q[0] for q in parts])
    group = np.concatenate([q[1] for q in parts])
    colour = np.concatenate([q[2] for q in parts])
    tint = np.concatenate([q[3] for q in parts])
    order = rng.permutation(len(pos))
    return to_world(pos[order]).astype("f4"), group[order], colour[order], tint[order].astype("f4")


def pivot_world(x, y):
    return to_world(np.array([[x, y, 0.0]]))[0]


HEAD_PIVOT = pivot_world(38.0, 31.0)
BEAK_PIVOT = pivot_world(49.5, 26.8)
BEAK_TIP = pivot_world(61.0, 27.4)
TAIL_PIVOT = pivot_world(22.0, 34.5)
SHOULDER = pivot_world(36.0, 33.0)
