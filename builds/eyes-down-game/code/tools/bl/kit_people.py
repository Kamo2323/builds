"""Citizens: cloth-draped ponchos over dressed bodies, sculpted porcelain masks and translucent hoods.

Bodies stand at the origin facing -Y. Heads and hoods share an origin at the neck pivot, z = 1.505.
"""
import math

import bpy
from mathutils import noise

from edlib import Mesh, V, T, RZ, RX, RY, S, rng, smoothstep, preview_material, weld

NECK_Z = 1.505


# ------------------------------------------------------------------ dressed body (opaque)
def _hand(m, s, hx, hy, hz, curl=0.35):
    m.sphere((hx, hy, hz), 0.034, "skin", 16, 12, scale=(0.62, 1.05, 1.3))
    for k, (dy, ln, rad) in enumerate(((-0.025, 0.070, 0.0095), (-0.008, 0.078, 0.010), (0.009, 0.074, 0.0096), (0.025, 0.058, 0.0085))):
        p0 = V((hx, hy + dy, hz - 0.028))
        p1 = p0 + V((-s * 0.004 * curl, 0, -ln * 0.45))
        p2 = p1 + V((-s * 0.014 * curl * 2, 0, -ln * 0.33))
        p3 = p2 + V((-s * 0.020 * curl * 2, 0, -ln * 0.20))
        m.tube([p0, p1, p2, p3], lambda q, rad=rad: rad * (1.0 - 0.22 * q), "skin", seg=8, caps=False)
        m.sphere(p3, rad * 0.79, "skin", 8, 6)
        m.sphere(p1, rad * 0.98, "skin", 8, 6)
    t0 = V((hx - s * 0.006, hy - 0.030, hz + 0.004))
    t1 = t0 + V((-s * 0.010, -0.014, -0.030))
    t2 = t1 + V((-s * 0.010, -0.002, -0.028))
    m.tube([t0, t1, t2], lambda q: 0.0125 - 0.004 * q, "skin", seg=8, caps=False)
    m.sphere(t2, 0.0085, "skin", 8, 6)


def _boot(m, bx, by, toe_yaw):
    m.push(T(bx, by, 0) @ RZ(toe_yaw))
    m.lathe([(0.082, 0.44), (0.078, 0.43), (0.068, 0.30), (0.058, 0.17), (0.064, 0.09), (0.060, 0.08)], "boot", seg=20)
    m.torus((0, 0, 0.44), 0.080, 0.007, "boot", axis="Z", nu=24, nv=6)
    m.torus((0, 0, 0.135), 0.064, 0.006, "boot", axis="Z", nu=24, nv=6)
    m.sphere((0, -0.055, 0.062), 0.068, "boot", 24, 14, scale=(0.95, 1.72, 0.80))
    m.sphere((0, 0.015, 0.075), 0.068, "boot", 20, 12, scale=(0.95, 1.05, 1.0))
    outline = []
    for k in range(24):
        a = 2 * math.pi * k / 24
        x, y = 0.072 * math.cos(a), 0.145 * math.sin(a)
        y = y - 0.04
        if y < -0.1:
            x *= 0.92
        outline.append((x, y))
    m.prism(outline, 0.030, "rubber", axis="Z", at=0.0)
    for k in range(6):
        m.box((0, -0.16 + k * 0.047, 0.006), (0.125, 0.018, 0.012), "rubber")
    for k in range(3):
        m.box((0, -0.052 - k * 0.012, 0.150 - k * 0.026), (0.062, 0.008, 0.006), "cable", rot=RX(-55))
    m.pop()


def body(seed):
    r = rng(seed * 7 + 1)
    m = Mesh()
    # torso under the plastic
    nu = 28
    prof = [(0.78, 0.150, 0.105), (0.92, 0.140, 0.100), (1.05, 0.135, 0.095), (1.22, 0.165, 0.110), (1.34, 0.180, 0.108),
            (1.42, 0.160, 0.090), (1.47, 0.070, 0.062), (1.50, 0.045, 0.045)]
    rows = []
    for z, rx, ry in prof:
        rows.append([(rx * math.cos(2 * math.pi * i / nu), 0.012 + ry * math.sin(2 * math.pi * i / nu), z) for i in range(nu)])
    m.grid(rows, "jacket", close_u=True)
    m.sphere((0, 0.012, 0.80), 0.15, "trousers", 24, 12, scale=(1.02, 0.72, 0.62))
    for s in (-1, 1):
        sway = r.uniform(-0.012, 0.016)
        arm = [(s * 0.17, 0.005, 1.40), (s * 0.228, 0.0, 1.28), (s * 0.262, -0.004, 1.12), (s * 0.288, -0.012 + sway, 0.98),
               (s * 0.303, -0.030 + sway, 0.87), (s * 0.306, -0.038 + sway, 0.815)]
        fold = r.uniform(0, 6.0)
        m.tube(arm, lambda q, k=fold: 0.052 - 0.020 * q + 0.004 * math.sin(q * 26 + k) * (1 if q > 0.35 else 0), "jacket", seg=16, caps=False)
        m.torus((s * 0.306, -0.038 + sway, 0.818), 0.030, 0.007, "jacket", axis="Z", nu=18, nv=6)
        _hand(m, s, s * 0.308, -0.042 + sway, 0.772, curl=r.uniform(0.3, 0.8))
        lx = s * (0.092 + r.uniform(0, 0.014))
        leg = [(lx * 0.85, 0.012, 0.82), (lx, 0.008, 0.68), (lx * 1.05, -0.004, 0.52), (lx * 1.09, 0.004, 0.40), (lx * 1.10, 0.004, 0.33)]
        k2 = r.uniform(0, 6.0)
        m.tube(leg, lambda q, k=k2: 0.090 - 0.022 * q + 0.0045 * math.sin(q * 31 + k) * smoothstep(0.35, 0.9, q), "trousers", seg=18, caps=False)
        _boot(m, lx * 1.11, 0.0, s * r.uniform(2, 11))
    return m


# ------------------------------------------------------------------ poncho (cloth simulation)
def _mannequin():
    m = Mesh()
    nu = 40
    prof = [(0.45, 0.170, 0.110), (0.80, 0.175, 0.118), (1.00, 0.158, 0.110), (1.22, 0.185, 0.125), (1.34, 0.205, 0.120),
            (1.41, 0.200, 0.100), (1.455, 0.140, 0.085), (1.48, 0.060, 0.060), (1.56, 0.052, 0.052)]
    rows = [[(rx * math.cos(2 * math.pi * i / nu), 0.012 + ry * math.sin(2 * math.pi * i / nu), z) for i in range(nu)]
            for z, rx, ry in prof]
    m.grid(rows, "black", close_u=True)
    for s in (-1, 1):
        m.tube([(s * 0.15, 0.005, 1.405), (s * 0.235, 0.0, 1.31), (s * 0.275, -0.006, 1.10), (s * 0.31, -0.03, 0.86),
                (s * 0.315, -0.04, 0.76)], lambda q: 0.072 - 0.022 * q, "black", seg=20, caps=True)
        m.sphere((s * 0.19, 0.005, 1.385), 0.078, "black", 20, 14)
    return m


def _sheet(seed, nr=46, na=132):
    """Flat poncho: a squared-off sheet with a neck hole, pinned around the neck."""
    r = rng(900 + seed)
    Rx, Ry = r.uniform(0.61, 0.68), r.uniform(1.00, 1.09)
    back_extra = r.uniform(0.04, 0.12)
    yaw = math.radians(r.uniform(-4, 4))
    verts, faces = [], []
    for j in range(nr + 1):
        q = j / nr
        for i in range(na):
            a = 2 * math.pi * i / na
            ca, sa = math.cos(a), math.sin(a)
            outer = 1.0 / ((abs(ca) / Rx) ** 3.2 + (abs(sa) / (Ry + (back_extra if sa > 0 else 0))) ** 3.2) ** (1 / 3.2)
            inner = 1.0 / math.sqrt((ca / 0.086) ** 2 + (sa / 0.092) ** 2)
            rad = inner + (outer - inner) * q
            x, y = rad * ca, rad * sa
            xr = x * math.cos(yaw) - y * math.sin(yaw)
            yr = x * math.sin(yaw) + y * math.cos(yaw)
            z = 1.505 + 0.004 * noise.noise(V((x * 14, y * 14, seed)))
            verts.append((xr, yr + 0.004, z))
    for j in range(nr):
        for i in range(na):
            a, b = j * na + i, j * na + (i + 1) % na
            c, d = (j + 1) * na + (i + 1) % na, (j + 1) * na + i
            faces.append((a, d, c, b))
    pins = list(range(na))
    return verts, faces, pins, nr, na


def simulate_poncho(seed, frames=70):
    """Drape the sheet over the mannequin and return the settled vertex positions."""
    sc = bpy.context.scene
    verts, faces, pins, nr, na = _sheet(seed)
    man = bpy.data.objects.new("mannequin", _mannequin().data("mannequin"))
    sc.collection.objects.link(man)
    man.modifiers.new("collision", "COLLISION")
    man.collision.thickness_outer = 0.012
    man.collision.cloth_friction = 8.0
    me = bpy.data.meshes.new("sheet")
    me.from_pydata(verts, [], faces)
    me.update()
    ob = bpy.data.objects.new("sheet", me)
    sc.collection.objects.link(ob)
    grp = ob.vertex_groups.new(name="pin")
    grp.add(pins, 1.0, "REPLACE")
    mod = ob.modifiers.new("cloth", "CLOTH")
    s = mod.settings
    s.quality = 7
    s.mass = 0.22
    s.air_damping = 2.2
    s.tension_stiffness = 22
    s.compression_stiffness = 22
    s.shear_stiffness = 7
    s.bending_stiffness = 0.9
    s.tension_damping = 8
    s.compression_damping = 8
    s.shear_damping = 8
    s.bending_damping = 0.6
    s.vertex_group_mass = "pin"
    mod.collision_settings.collision_quality = 4
    mod.collision_settings.distance_min = 0.008
    mod.collision_settings.use_self_collision = True
    mod.collision_settings.self_distance_min = 0.006
    sc.frame_start, sc.frame_end = 1, frames
    mod.point_cache.frame_start, mod.point_cache.frame_end = 1, frames
    for f in range(1, frames + 1):
        sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    final = ev.to_mesh()
    out = [V(v.co) for v in final.vertices]
    ev.to_mesh_clear()
    bpy.data.objects.remove(ob)
    bpy.data.objects.remove(man)
    return out, faces, nr, na


def poncho(seed, far=False):
    pts, faces, nr, na = simulate_poncho(seed)
    key = "poncho_far" if far else "poncho"
    trim = "poncho_far" if far else "poncho_trim"
    m = Mesh()
    if far:                                             # half resolution for the distant crowd
        js = list(range(0, nr + 1, 2))
        is_ = list(range(0, na, 2))
        rows = [[pts[j * na + i] for i in is_] for j in js]
        m.grid(rows, key, close_u=True, flip=True, uv_scale=(5.0, 1.0))
    else:
        rows = [[pts[j * na + i] for i in range(na)] for j in range(nr + 1)]
        m.grid(rows, key, close_u=True, flip=True, uv_scale=(5.0, 1.0))
    hem = rows[-1] + [rows[-1][0]]
    m.tube(hem, 0.0030, trim, seg=5 if far else 7, caps=False)
    neck = rows[0] + [rows[0][0]]
    m.tube(neck, 0.0022, trim, seg=5 if far else 8, caps=False)
    if not far:                                         # press studs down the front
        front = (3 * len(rows[0])) // 4
        for j in range(3, int(len(rows) * 0.55), 5):
            p = rows[j][front]
            outward = V((p.x, p.y, 0)).normalized()
            m.sphere(p + outward * 0.004, 0.0085, "chrome", 8, 6)
    return m


# ------------------------------------------------------------------ porcelain mask
def _face_params(seed):
    r = rng(seed * 13 + 5)
    return dict(width=r.uniform(0.95, 1.06), nose=r.uniform(0.85, 1.2), lips=r.uniform(0.8, 1.3), slant=r.uniform(-0.09, 0.16),
                cheek=r.uniform(0.7, 1.35), chin=r.uniform(0.7, 1.3), eye=r.uniform(0.92, 1.1), mouth=r.uniform(0.9, 1.12),
                uvx=r.random(), uvy=r.random())


def _g(x, s):
    return math.exp(-(x / s) ** 2)


def _feature_depth(x, z, p):
    """How far the face stands out toward the viewer at (x, z), in metres, on top of the base ovoid."""
    ax = abs(x)
    d = 0.0
    eye_z = 0.012
    ex = 0.0315
    d += 0.0058 * _g((ax - 0.030) / 1.0, 0.026) * _g(z - (eye_z + 0.022), 0.010)        # brow
    d -= 0.0125 * _g(ax - ex, 0.019) * _g(z - eye_z, 0.0135)                             # orbit
    d += 0.0052 * _g(ax - ex, 0.0115) * _g(z - eye_z - p["slant"] * (ax - ex), 0.0075)    # lid mound
    bridge = _g(x, 0.0085) * smoothstep(-0.040, -0.012, z) * (1 - smoothstep(eye_z + 0.008, eye_z + 0.040, z))
    d += 0.0075 * p["nose"] * bridge
    ramp = smoothstep(0.014, -0.030, z) * (1 - smoothstep(-0.031, -0.041, z))
    d += 0.0125 * p["nose"] * _g(x, 0.0088) * ramp
    d += 0.0055 * p["nose"] * _g(ax - 0.0098, 0.0058) * _g(z + 0.030, 0.0062)             # wings
    d -= 0.0028 * _g(ax - 0.0062, 0.0030) * _g(z + 0.0375, 0.0022)                        # nostrils
    d -= 0.0016 * _g(x, 0.0032) * _g(z + 0.046, 0.0065)                                   # philtrum
    mw = 0.0235 * p["mouth"]
    mz = -0.0575
    inside = max(0.0, 1 - (ax / mw) ** 2)
    bow = 0.0018 * _g(ax - 0.007, 0.006) - 0.0006 * _g(x, 0.004)
    d += 0.0050 * p["lips"] * math.sqrt(inside) * _g(z - (mz + 0.0048 + bow), 0.0040)      # upper lip
    d += 0.0056 * p["lips"] * math.sqrt(inside) * _g(z - (mz - 0.0060), 0.0048)            # lower lip
    d -= 0.0034 * _g(ax / mw, 0.95) ** 1 * _g(z - mz - 0.0004 * (ax / mw) ** 2, 0.0017) * (1 if ax < mw * 1.08 else 0)
    d -= 0.0030 * _g(x, 0.022) * _g(z + 0.074, 0.0058)                                     # under the lip
    d += 0.0062 * p["chin"] * _g(x, 0.020) * _g(z + 0.090, 0.012)
    d += 0.0060 * p["cheek"] * _g(ax - 0.047, 0.019) * _g(z + 0.016, 0.018)
    d -= 0.0030 * p["cheek"] * _g(ax - 0.040, 0.016) * _g(z + 0.052, 0.020)
    return d


def _eye_open(x, z, p):
    """Signed test for the almond eye opening: < 1 is inside."""
    s = 1 if x > 0 else -1
    ex = x - s * 0.0315
    ez = z - 0.012 - p["slant"] * ex * s
    w, h = 0.0140 * p["eye"], 0.0058 * p["eye"]
    u = ex / w
    if abs(u) >= 1:
        return 9.0
    lim = h * (1 - u * u) ** 0.75
    return abs(ez) / max(lim, 1e-6)


def _base_point(a, el, p):
    rx, ry, rz = 0.080 * p["width"], 0.094, 0.118
    d = V((math.cos(el) * math.sin(a), -math.cos(el) * math.cos(a), math.sin(el)))
    if d.z < -0.15:
        k = (d.z + 0.15) / 0.85
        rx *= 1 + k * 0.34
        ry *= 1 + k * 0.08
    return V((d.x * rx, d.y * ry, d.z * rz))


def head(seed):
    """Porcelain mask and neck. Origin at the neck pivot; the face looks down -Y."""
    p = _face_params(seed)
    m = Mesh()
    centre = V((0, -0.004, 0.130))
    m.tube([(0, 0.014, -0.045), (0, 0.010, 0.02), (0, 0.000, 0.065)], 0.053, "jacket", seg=16, caps=False)
    nu, nv = 190, 200
    a_max, el_lo, el_hi = math.radians(104), math.radians(-84), math.radians(78)

    def point(i, j):
        a = -a_max + 2 * a_max * i / nu
        a = math.copysign(abs(a / a_max) ** 1.25 * a_max, a)          # denser toward the middle of the face
        el = el_lo + (el_hi - el_lo) * j / nv
        b = _base_point(a, el, p)
        front = smoothstep(math.radians(95), math.radians(30), abs(a))
        b.y -= _feature_depth(b.x, b.z, p) * front
        return b

    rows = [[point(i, j) for i in range(nu + 1)] for j in range(nv + 1)]
    base = len(m.v)
    m.v.extend(tuple(centre + q) for row in rows for q in row)
    slot_uv = lambda q: (q.x * 4.6 + p["uvx"], q.z * 4.6 + p["uvy"])
    for j in range(nv):
        for i in range(nu):
            quad = [rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]]
            mid = (quad[0] + quad[1] + quad[2] + quad[3]) * 0.25
            if mid.y < 0 and _eye_open(mid.x, mid.z, p) < 1.0:
                continue                                                # the eye holes
            a = base + j * (nu + 1) + i
            m._emit([a, a + 1, a + nu + 2, a + nu + 1], "porcelain", [slot_uv(q) for q in quad], True)
    for s in (-1, 1):
        # a rolled porcelain lid around each opening
        rim = []
        w, h = 0.0140 * p["eye"], 0.0058 * p["eye"]
        for k in range(41):
            t = 2 * math.pi * k / 40
            u = math.cos(t)
            ex = u * w
            ez = math.copysign(h * (1 - u * u) ** 0.75, math.sin(t)) if abs(u) < 1 else 0.0
            x = s * 0.0315 + ex
            z = 0.012 + p["slant"] * ex * s + ez
            zz = max(-0.99, min(0.99, z / 0.118))
            el = math.asin(zz)
            a = math.asin(max(-0.99, min(0.99, x / (0.080 * p["width"] * math.cos(el)))))
            q = _base_point(a, el, p)
            q.y -= _feature_depth(q.x, q.z, p)
            rim.append(centre + q + V((0, -0.0004, 0)))
        m.tube(rim, lambda q: 0.00150, "porcelain", seg=8, caps=False)
        # something dark and wet behind the opening
        by = _base_point(math.asin(s * 0.0315 / (0.080 * p["width"])), 0.1, p).y - _feature_depth(s * 0.0315, 0.012, p)
        m.sphere(centre + V((s * 0.0315, by + 0.0135, 0.012)), 0.0128, "socket", 28, 18, scale=(1.2, 0.85, 0.85))
    _cowl(m, centre, seed)
    _scarf(m, seed)
    return m


def _cowl(m, centre, seed):
    """A dark cloth hood under the plastic one. It covers the skull and frames the mask."""
    nu, nv = 72, 48
    rows = []
    for j in range(nv + 1):
        el = math.radians(-82 + 170 * j / nv)
        row = []
        for i in range(nu):
            a = 2 * math.pi * i / nu
            d = V((math.cos(el) * math.sin(a), -math.cos(el) * math.cos(a), math.sin(el)))
            w = 1 + 0.035 * noise.noise(V((d.x * 3.1, d.y * 3.1, d.z * 5.0 + seed)))
            row.append(centre + V((0, 0.012, 0.004)) + V((d.x * 0.093, d.y * 0.108, d.z * 0.132)) * w)
        rows.append(row)

    def covers_face(q):
        off = q - centre
        return off.y < 0.0 and (off.x / 0.073) ** 2 + (off.z / 0.110) ** 2 < 1.0

    base = len(m.v)
    m.v.extend(tuple(q) for row in rows for q in row)
    for j in range(nv):
        for i in range(nu):
            n = (i + 1) % nu
            quad = [rows[j][i], rows[j][n], rows[j + 1][n], rows[j + 1][i]]
            if covers_face((quad[0] + quad[1] + quad[2] + quad[3]) * 0.25):
                continue
            ids = [base + j * nu + i, base + j * nu + n, base + (j + 1) * nu + n, base + (j + 1) * nu + i]
            m._emit(ids, "jacket", [(q.x * 4.0, q.z * 4.0) for q in quad], True)
    rim = []                                                   # a rolled edge round the face opening
    for k in range(49):
        t = 2 * math.pi * k / 48
        x, z = 0.073 * math.cos(t), 0.110 * math.sin(t)
        y = -0.108 * math.sqrt(max(0.0, 1 - (x / 0.093) ** 2 - (z / 0.132) ** 2))
        rim.append(centre + V((x, 0.012 + y, z + 0.004)))
    m.tube(rim, 0.0046, "jacket", seg=8, caps=False)


def _scarf(m, seed):
    """Folds of cloth that close the gap between the chin and the collar."""
    nu, nv = 64, 14
    rows = []
    for j in range(nv + 1):
        q = j / nv
        row = []
        for i in range(nu):
            a = 2 * math.pi * i / nu
            ca, sa = math.cos(a), math.sin(a)
            top = 0.040 + 0.028 * max(0.0, sa)                  # lower under the chin, higher behind
            z = -0.075 + (top + 0.075) * q
            rad = 0.080 - 0.016 * q ** 0.8                       # stays inside the poncho's neck hole
            rad += (0.0055 * math.sin(q * 19 + 2.0 * math.sin(a * 2 + seed)) + 0.004 * noise.noise(V((a * 3, q * 7, seed)))) * (0.3 + 0.7 * q)
            row.append((rad * ca, 0.006 + rad * sa * 0.92, z))
        rows.append(row)
    m.grid(rows, "jacket", close_u=True)


def glints(seed):
    """Two small red points that wake inside the eye holes."""
    p = _face_params(seed)
    m = Mesh()
    centre = V((0, -0.004, 0.130))
    for s in (-1, 1):
        by = _base_point(math.asin(s * 0.0315 / (0.080 * p["width"])), 0.1, p).y - _feature_depth(s * 0.0315, 0.012, p)
        m.sphere(centre + V((s * 0.0315, by + 0.0024, 0.012)), 0.0024, "glint", 12, 8)
    return m


# ------------------------------------------------------------------ hood
def hood(seed, far=False):
    r = rng(1300 + seed)
    m = Mesh()
    key = "poncho_far" if far else "poncho"
    n_a, n_p = (14, 40) if far else (34, 96)
    open_to = math.radians(127 + r.uniform(-4, 6))
    lean = r.uniform(-0.01, 0.012)
    rows = []
    for j in range(n_a + 1):
        al = 0.02 + (open_to - 0.02) * j / n_a                  # 0 = back of the head
        row = []
        for i in range(n_p):
            ph = 2 * math.pi * i / n_p
            top = max(0.0, math.sin(ph))
            low = max(0.0, -math.sin(ph))
            rx, ry, rz = 0.119, 0.138, 0.156
            x = rx * math.sin(al) * math.cos(ph)
            y = ry * math.cos(al)
            z = rz * math.sin(al) * math.sin(ph)
            peak = top ** 3 * math.exp(-((al - 0.75) / 0.42) ** 2)
            y += (0.026 + lean) * peak
            z += 0.040 * peak
            front = max(0.0, (al - 1.5) / 0.75)
            y -= front * (0.064 * top + 0.034 * (1 - top) * (1 - low))  # brim juts over the brow and past the cheeks
            z -= 0.078 * low ** 2 * math.sin(al)                # drapes onto the shoulders
            x *= 1 + 0.46 * low ** 2
            wr = 1 + (0.040 - 0.024 * smoothstep(1.6, 2.2, al)) * noise.noise(V((ph * 3.0, al * 5.0, seed * 1.9))) + 0.013 * noise.noise(V((ph * 11.0, al * 13.0, seed)))
            gather = 1 + 0.03 * math.sin(ph * 14 + seed) * smoothstep(1.7, 2.2, al)
            row.append((x * wr * gather, 0.014 + y * wr, 0.146 + z * wr * gather))
        rows.append(row)
    m.grid(rows, key, close_u=True, uv_scale=(3.0, 1.0))
    rim = rows[-1] + [rows[-1][0]]
    m.tube(rim, 0.0022, "poncho_far" if far else "poncho_trim", seg=5 if far else 8, caps=False)
    if not far:
        for s in (-1, 1):                                        # drawstrings
            i = int(n_p * (0.75 + s * 0.09)) % n_p
            q = V(rows[-1][i])
            m.tube([q, q + V((s * 0.008, -0.012, -0.07)), q + V((s * 0.004, -0.016, -0.155))], 0.0022, "cable", seg=6, caps=False)
            m.lathe([(0.0, 0), (0.005, 0.002), (0.004, 0.02), (0.0, 0.022)], "chrome", seg=8, c=q + V((s * 0.004, -0.016, -0.175)))
    return m
