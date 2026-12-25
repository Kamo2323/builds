"""Everything that moves with a life of its own: koi and their splashes, petals on the wind, the maglev,
the white cranes, and the close sprigs of blossom the flight brushes past."""
from __future__ import annotations

import math

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

import bigtree
import config as C
import crane
import kit_nature as N
import koi
import lib
import mats
from lib import MB, TAU

STATE = {}
DROPS = 260             # per splash
G = 13.0                # a slightly floaty gravity, so leaps read
N_AIR = 1700
N_GUST = 1100
CRANES = 17


# ---------------------------------------------------------------- materials
def _koi_material(name, base, patch, cut, scale, black=0.0):
    m, nt, out = mats._new(name)
    N_, L = nt.nodes.new, nt.links.new
    tc = N_("ShaderNodeTexCoord")
    info = N_("ShaderNodeObjectInfo")
    add = N_("ShaderNodeVectorMath")
    add.operation = "ADD"
    L(tc.outputs["Object"], add.inputs[0])
    sc = N_("ShaderNodeVectorMath")
    sc.operation = "SCALE"
    sc.inputs[0].default_value = (11.0, 7.0, 5.0)
    L(info.outputs["Random"], sc.inputs["Scale"])
    L(sc.outputs[0], add.inputs[1])

    def noise(s, detail):
        nz = N_("ShaderNodeTexNoise")
        nz.inputs["Scale"].default_value = s
        nz.inputs["Detail"].default_value = detail
        L(add.outputs[0], nz.inputs["Vector"])
        return nz.outputs["Fac"]

    fac = mats._math(nt, "MULTIPLY", mats._math(nt, "SUBTRACT", noise(scale, 2.0), cut), 22.0, clamp=True)
    col = mats._mix_rgb(nt, "MIX", fac, base, patch)
    if black:
        k = mats._math(nt, "MULTIPLY", mats._math(nt, "SUBTRACT", noise(scale * 2.6, 1.0), 0.66), 30.0, clamp=True)
        col = mats._mix_rgb(nt, "MIX", mats._math(nt, "MULTIPLY", k, black), col, (0.012, 0.01, 0.012))
    vor = N_("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 36.0
    L(tc.outputs["Object"], vor.inputs["Vector"])
    bump = N_("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.22
    bump.inputs["Distance"].default_value = 0.025
    L(vor.outputs["Distance"], bump.inputs["Height"])
    b = N_("ShaderNodeBsdfPrincipled")
    L(col, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.2
    b.inputs["Coat Weight"].default_value = 0.8
    b.inputs["Coat Roughness"].default_value = 0.05
    L(bump.outputs["Normal"], b.inputs["Normal"])
    L(b.outputs[0], out.inputs["Surface"])


def _foam_material():
    """Ripple rings: white water whose strength is the object's alpha."""
    m, nt, out = mats._new("foam")
    N_, L = nt.nodes.new, nt.links.new
    info = N_("ShaderNodeObjectInfo")
    att = N_("ShaderNodeAttribute")
    att.attribute_name = "a"
    alpha = mats._math(nt, "MULTIPLY", att.outputs["Fac"], info.outputs["Alpha"], clamp=True)
    tr = N_("ShaderNodeBsdfTransparent")
    b = N_("ShaderNodeBsdfPrincipled")
    b.inputs["Base Color"].default_value = (0.82, 0.92, 0.95, 1)
    b.inputs["Roughness"].default_value = 0.15
    b.inputs["Emission Color"].default_value = (0.7, 0.88, 0.95, 1)
    b.inputs["Emission Strength"].default_value = 0.3
    mix = N_("ShaderNodeMixShader")
    L(alpha, mix.inputs["Fac"])
    L(tr.outputs[0], mix.inputs[1])
    L(b.outputs[0], mix.inputs[2])
    L(mix.outputs[0], out.inputs["Surface"])


def _materials():
    _koi_material("koi_kohaku", (0.86, 0.80, 0.70), (0.90, 0.060, 0.002), 0.47, 2.3)
    _koi_material("koi_gold", (0.95, 0.34, 0.008), (1.0, 0.62, 0.06), 0.50, 2.2)
    _koi_material("koi_sanke", (0.88, 0.84, 0.76), (0.80, 0.05, 0.004), 0.50, 2.0, black=1.0)
    _foam_material()
    for name, col, rough in (("crane_white", (0.86, 0.87, 0.86), 0.55), ("crane_black", (0.008, 0.009, 0.012), 0.4),
                             ("crane_red", (0.72, 0.012, 0.006), 0.45), ("crane_beak", (0.34, 0.30, 0.16), 0.35),
                             ("crane_leg", (0.035, 0.035, 0.04), 0.5)):
        mats.solid(name, col, rough=rough, island=0.06 if name == "crane_white" else 0.0)
    mats.foliage("fin", (1.0, 0.50, 0.03), (1.0, 0.74, 0.22), trans=0.72)
    mats.foliage("fin_pale", (0.95, 0.70, 0.62), (1.0, 0.95, 0.92), trans=0.78)
    mats.foliage("feather", (0.78, 0.79, 0.80), (0.97, 0.96, 0.93), trans=0.30, obj=0.02)


# ---------------------------------------------------------------- koi
def _loft(mb, xs, ry, rz, zc, mat, k=26):
    th = np.linspace(0, TAU, k + 1)
    P = np.zeros((len(xs), k + 1, 3))
    P[..., 0] = xs[:, None]
    P[..., 1] = ry[:, None] * np.cos(th)[None, :]
    P[..., 2] = zc[:, None] + rz[:, None] * np.sin(th)[None, :]
    mb.grid(P, mat, smooth=True, flip=False)


def _fan(mb, root, spread_a, spread_b, length, mat, n=9, curl=0.0, side=(0, 1, 0)):
    """A rayed fin: ridged triangle fan between two directions."""
    root = np.array(root, float)
    a, b = np.array(spread_a, float), np.array(spread_b, float)
    side = np.array(side, float)
    pts = []
    n = int(n * 1.8)
    for i in range(n * 2 + 1):
        u = i / (n * 2)
        d = a * (1 - u) + b * u
        d = d / np.linalg.norm(d)
        ln = length * (1.0 - 0.34 * math.sin(math.pi * u)) * (1.0 if i % 2 == 0 else 0.93)
        pts.append(root + d * ln + side * (curl * math.sin(u * math.pi * 3) + (0.005 if i % 2 else -0.005)) * length)
    for i in range(len(pts) - 1):
        mid_a, mid_b = (root + pts[i]) / 2, (root + pts[i + 1]) / 2
        mb.poly(np.array([root, mid_a, mid_b]), mat, False)
        mb.poly(np.array([mid_a, pts[i], pts[i + 1], mid_b]), mat, False)


def koi_mesh(skin):
    """Unit-length koi, nose toward +X."""
    mb = MB()
    fin = "fin" if skin == "koi_gold" else "fin_pale"
    s = np.linspace(0, 1, 34)
    xs = 0.5 - s * 0.86
    belly = np.interp(s, [0, 0.05, 0.16, 0.34, 0.55, 0.75, 0.9, 1.0], [0.012, 0.058, 0.105, 0.135, 0.112, 0.068, 0.038, 0.034])
    wide = np.interp(s, [0, 0.05, 0.16, 0.34, 0.55, 0.75, 0.9, 1.0], [0.012, 0.062, 0.094, 0.098, 0.072, 0.040, 0.018, 0.012])
    zc = np.interp(s, [0, 0.3, 0.7, 1.0], [-0.008, 0.0, 0.006, 0.01])
    _loft(mb, xs, wide, belly, zc, skin)
    _fan(mb, (-0.34, 0, 0.008), (-0.75, 0, 0.66), (-0.75, 0, -0.66), 0.27, fin, n=12, curl=0.06)
    _fan(mb, (0.02, 0, 0.12), (0.1, 0, 1.0), (-1.0, 0, 0.28), 0.17, fin, n=8, curl=0.03)
    _fan(mb, (-0.16, 0, -0.085), (-0.45, 0, -1.0), (-1.0, 0, -0.4), 0.11, fin, n=5)
    for sd in (-1, 1):
        _fan(mb, (0.18, sd * 0.082, -0.08), (-0.55, sd * 0.62, -0.62), (-1.0, sd * 0.28, -0.42), 0.14, fin, n=7, curl=0.02,
             side=(0, 0, 1))
        _fan(mb, (-0.04, sd * 0.055, -0.1), (-0.3, sd * 0.6, -0.75), (-1.0, sd * 0.3, -0.4), 0.11, fin, n=4, side=(0, 0, 1))
        mb.sphere((0.415, sd * 0.052, 0.022), 0.02, 12, 8, "gold")
        mb.sphere((0.421, sd * 0.063, 0.022), 0.013, 10, 8, "ink")
        for k, ln in enumerate((0.11, 0.07)):
            mb.tube([(0.47, sd * 0.024, -0.02 - 0.012 * k), (0.47 + ln * 0.3, sd * (0.05 + 0.02 * k), -0.05),
                     (0.45 + ln * 0.2, sd * (0.075 + 0.02 * k), -0.09 - 0.02 * k)], [0.006, 0.004, 0.0015], 5, fin)
    mb.torus((0.488, 0, -0.012), 0.017, 0.006, 14, 6, skin)
    return mb


def _cam():
    if "cam" not in STATE:
        STATE["cam"] = dict(np.load(C.CACHE / "camera.npz"))
    return STATE["cam"]


def cam_frame(t):
    c = _cam()
    n = len(c["times"])
    x = (t % C.DUR) * C.FPS * 4                 # between samples, exactly as the camera's own linear keys run
    i = int(math.floor(x))
    w = x - i
    i, j = i % n, (i + 1) % n
    pos = c["pos"][i] * (1 - w) + c["pos"][j] * w
    f = c["fwd"][i] * (1 - w) + c["fwd"][j] * w
    u = c["up"][i] * (1 - w) + c["up"][j] * w
    return pos, np.cross(f, u), u, f, Quaternion([float(v) for v in c["quat"][i]])


def koi_specs():
    """Leaps placed in the water just ahead of where the lens will be at the top of each one."""
    out = []
    for i, (t0, x, dy, vx, vy, peak, length) in enumerate(C.KOI):
        T = 2 * math.sqrt(2 * peak / G)
        y = float(cam_frame(t0 + T * 0.55)[0][1]) + dy
        out.append(dict(t0=t0, T=T, x=x, y=y - vy * 0.5, vx=vx / T, vy=vy / T, peak=peak, length=length * 1.75))
    return out


def koi_pose(k, t):
    u = (t - k["t0"]) / k["T"]
    x = k["x"] + k["vx"] * (t - k["t0"])
    y = k["y"] + k["vy"] * (t - k["t0"])
    z = C.WATER_Z - 0.35 + (k["peak"] + 0.35) * 4 * u * (1 - u)
    vz = (k["peak"] + 0.35) * 4 * (1 - 2 * u) / k["T"]
    vh = math.hypot(k["vx"], k["vy"])
    heading = math.atan2(k["vy"], k["vx"]) + 0.16 * math.sin(14 * (t - k["t0"]))
    pitch = math.atan2(vz, max(vh, 1.5))
    roll = 0.35 * math.sin(6 * (t - k["t0"]) + k["x"])
    q = Quaternion((0, 0, 1), heading) @ Quaternion((0, 1, 0), -pitch) @ Quaternion((1, 0, 0), roll)
    return (x, y, z), q.to_euler(), u


# ---------------------------------------------------------------- cranes
def crane_specs():
    """Camera-space flight lines: (time at centre, x, y, depth, vx, vy, vdepth, size, flap phase)."""
    rng = np.random.default_rng(88)
    # where each bird sits in the frame at 25.6 s: across, up (both -1..1 of the frame), metres ahead
    spots = [(-0.14, 0.16, 9.6), (0.46, 0.40, 15.0), (-0.58, 0.46, 18.0), (0.72, -0.14, 21.0), (0.14, 0.58, 24.0),
             (-0.34, 0.22, 27.0), (0.52, 0.16, 30.0), (-0.76, 0.02, 32.0), (0.04, 0.30, 36.0), (0.88, 0.52, 28.0),
             (-0.46, 0.64, 34.0), (0.30, 0.04, 42.0), (-0.14, 0.44, 46.0), (0.64, 0.30, 50.0), (-0.90, 0.36, 44.0),
             (1.15, 0.12, 38.0), (-0.64, -0.24, 40.0)]
    out = []
    for i, (u, v, depth) in enumerate(spots[:CRANES]):
        hw = depth * 0.857                                     # half frame width at the 21 mm lens used here
        hero = i == 0
        out.append((25.6, u * hw, v * hw * 9 / 16, depth, -8.5 + (0.0 if hero else rng.uniform(-0.8, 0.8)),
                    0.7 if hero else rng.uniform(0.5, 1.2), 0.6 if hero else rng.uniform(0.0, 1.2),
                    1.25 if hero else rng.uniform(1.05, 1.3), 1.9 if hero else rng.uniform(0, TAU)))
    return out


# ---------------------------------------------------------------- sprigs of blossom close to the flight
def _sprig(rng, length=3.4):
    """A twig loaded with real five-petal flowers and buds."""
    mb = MB()
    anchors = []

    def twig(p, d, ln, r, depth):
        pts = [p]
        for _ in range(5):
            d = N.unit(d + rng.normal(size=3) * 0.28)
            pts.append(pts[-1] + d * ln / 5)
        mb.tube(np.array(pts), np.linspace(r, r * 0.4, len(pts)), 6, "bark_small")
        anchors.extend(pts[1:])
        if depth:
            for _ in range(3):
                i = int(rng.integers(1, len(pts)))
                nd = N.unit(d + rng.normal(size=3) * 0.9)
                twig(pts[i], nd, ln * 0.55, r * 0.55, depth - 1)

    twig(np.zeros(3), np.array([1.0, 0.0, 0.1]), length, 0.07, 2)
    a = np.array(anchors)
    cts = a[rng.integers(len(a), size=420)] + rng.normal(size=(420, 3)) * 0.14
    for mat, lo, hi in (("petal", 0, 210), ("petal_white", 210, 360), ("petal_deep", 360, 420)):
        c = cts[lo:hi]
        N.add_flowers(mb, c, rng.normal(size=c.shape) + [0, 0, 0.6], rng.uniform(0.1, 0.165, len(c)), mat, rng, cup=0.34)
    for _ in range(45):
        p = a[int(rng.integers(len(a)))] + rng.normal(size=3) * 0.12
        mb.sphere(p, 0.035, 6, 5, "petal_deep")
    return mb


def sprigs(coll, rng):
    kit = lib.library("sprig_kit")
    for i in range(4):
        _sprig(rng).to_object(f"{i:02d}_sprig", kit)
    d = _cam()
    pos, idx, rot, scl = [], [], [], []
    path = d["pos"][::6]
    ts = d["times"][::6]
    for t in np.arange(20.1, 22.7, 0.11):          # inside the crown only, never against open sky
        p, right, up, fwd, _ = cam_frame(float(t))
        for _ in range(4):
            for _try in range(12):
                lateral = rng.uniform(3.2, 13.0) * (1 if rng.random() < 0.5 else -1)
                vert = rng.uniform(-7.0, 8.0)
                q = p + right * lateral + up * vert + fwd * rng.uniform(3.0, 16.0)
                if np.linalg.norm(path - q, axis=1).min() > 3.4 and not bigtree.in_gap(q, 2.0)[0]:
                    pos.append(q)
                    idx.append(int(rng.integers(4)))
                    rot.append(rng.uniform(-0.5, 0.5, 3) + [0, 0, rng.uniform(0, TAU)])
                    scl.append(rng.uniform(0.7, 1.25))
                    break
    keep = ~bigtree.wall22(np.array(pos), 0.05, 30.0) | (np.arange(len(pos)) % 4 == 0)
    pos, idx, rot, scl = ([v for v, k in zip(a, keep) if k] for a in (pos, idx, rot, scl))
    # every sprig grows out of the tree: run a twig to its root and point it on along that line, or leave it out
    dice = np.random.default_rng(6)
    wood = bigtree.STATE["wood"]
    mb, held = MB(), []
    order = np.argsort(bigtree.nearest(np.array(pos), wood)[0])
    for i in order:
        d, q = bigtree.nearest(np.array([pos[i]]), wood)
        if d[0] > 11.0:
            continue
        if d[0] > 0.6:
            pts = bigtree.bough(dice, q[0], pos[i])
            if np.linalg.norm(path - pts[:, None], axis=2).min() < 2.6 or bigtree.in_gap(pts, 0.3).any():
                continue
            bigtree.draw_bough(mb, pts)
            a = pts[-1] - pts[-2]
            a = a / np.linalg.norm(a)
            rot[i] = np.array([0.0, -math.asin(float(np.clip(a[2], -1, 1))), math.atan2(a[1], a[0])])
            wood = np.concatenate([wood, pts])
        held.append(i)
    mb.to_object("sprig_twigs", coll)
    pos, idx, rot, scl = ([a[i] for i in held] for a in (pos, idx, rot, scl))
    lib.static_scatter("sprigs", kit, coll, np.array(pos), np.array(idx), np.zeros(len(pos)), np.array(scl), rot=np.array(rot))
    return len(pos)


# ---------------------------------------------------------------- the maglev
def _car(c):
    """One car of five; c = 0 is the nose, c = 4 the tail. Origin at its front, pointing +Y."""
    mb = MB()
    car = 15.0
    u = np.linspace(0, 1, 30)
    y = -car * u
    taper = np.ones_like(u)
    if c == 0:
        taper = np.clip(u / 0.62, 0.001, 1) ** 0.55
    if c == 4:
        taper = np.clip((1 - u) / 0.62, 0.001, 1) ** 0.55
    th = np.linspace(0, TAU, 37)
    ct, st = np.cos(th), np.sin(th)
    sx_ = np.sign(ct) * np.abs(ct) ** 0.7 * 1.55
    sz_ = np.sign(st) * np.abs(st) ** 0.7 * 1.45
    P = np.zeros((len(u), len(th), 3))
    P[..., 0] = sx_[None, :] * taper[:, None]
    P[..., 1] = y[:, None]
    P[..., 2] = sz_[None, :] * (0.35 + 0.65 * taper[:, None]) - (1 - taper[:, None]) * 0.75
    mb.grid(P, "white_metal", smooth=True, flip=True)
    for sx in (-1, 1):
        for zz, h, mat, out in ((0.42, 0.66, "glass_dark", 1.012), (0.86, 0.05, "gold", 1.008), (-0.02, 0.05, "gold", 1.015),
                                (-0.3, 0.22, "lacquer", 1.014), (-0.82, 0.09, "neon_cyan", 0.99)):
            line = np.stack([sx * 1.55 * taper * out, y, np.full(len(u), zz) * (0.35 + 0.65 * taper) - (1 - taper) * 0.75], axis=1)
            strip = np.stack([line - [0, 0, h / 2], line + [0, 0, h / 2]], axis=1)
            mb.grid(strip, mat, smooth=False, flip=sx > 0)
        for k in range(1, 12):
            yy = -car * k / 12
            i = int(round(-yy / car * 29))
            if taper[i] > 0.95:
                mb.box((sx * 1.585, yy, 0.42), (0.03, 0.14, 0.68), "white_metal")
                if k % 4 == 1:
                    mb.box((sx * 1.592, yy - 0.55, 0.1), (0.012, 0.035, 1.5), "iron")
    if c in (1, 2, 3):
        mb.box((0, -car / 2, 1.5), (1.5, car * 0.7, 0.14), "white_metal")
        for k in range(5):
            mb.box((0, -car * 0.25 - k * car * 0.125, 1.62), (0.9, 0.5, 0.16), "iron")
    mb.box((0, -0.2, -0.55), (0.5, 0.2, 0.2), "neon_white")
    return mb


def train_offset(t):
    ks = np.array([9.3, 10.2, 11.0, 12.0, 13.0, 14.2])
    off = np.array([-95.0, -6.0, 30.0, 40.0, 70.0, 190.0])
    return float(np.mean([np.interp(t + e, ks, off) for e in np.linspace(-0.35, 0.35, 9)]))


def car_pose(c, t):
    cy = float(cam_frame(min(t, 13.0))[0][1]) + max(0.0, t - 13.0) * 70.0
    y = cy + train_offset(t) - c * 19.4
    x = C.guide_x(y)
    ahead = C.guide_x(y + 4.0) - C.guide_x(y - 4.0)
    return (x, y, 14.4), (0.0, 0.0, -math.atan2(ahead, 8.0))


# ---------------------------------------------------------------- petals
def _petal_mesh(mat):
    u = np.linspace(-1, 1, 5)
    v = np.linspace(0, 1, 6)
    U, V = np.meshgrid(u, v, indexing="ij")
    w = np.sin(np.pi * np.clip(V * 0.84 + 0.04, 0, 1)) ** 0.7
    notch = 0.16 * np.exp(-(U / 0.25) ** 2) * (V > 0.99)
    P = np.stack([U * w * 0.5, V - notch - 0.5, 0.16 * U ** 2 * w + 0.1 * (V - 0.5) ** 2], axis=-1)
    return MB().grid(P, mat, smooth=True)


def build(coll, rng, info, log=print):
    _materials()
    koi.materials()
    skins = ("kohaku", "gold", "sanke", "kohaku", "gold", "sanke")
    for i, k in enumerate(C.KOI):
        me = koi.mesh(f"m_koi{i}", skins[i % len(skins)], 11 + 7 * i, bend=0.05 + 0.02 * (i % 3), phase=1.9 * i)
        ob = lib.instance(f"koi{i}", me, coll)
        ob.rotation_mode = "XYZ"

    m, nt, out = mats._new("splash_water")
    bs = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bs.inputs["Base Color"].default_value = (0.86, 0.95, 1.0, 1)
    bs.inputs["Roughness"].default_value = 0.04
    bs.inputs["IOR"].default_value = 1.33
    bs.inputs["Transmission Weight"].default_value = 0.92
    bs.inputs["Emission Color"].default_value = (0.75, 0.9, 1.0, 1)
    bs.inputs["Emission Strength"].default_value = 0.16
    nt.links.new(bs.outputs[0], out.inputs["Surface"])
    drops = lib.library("splash_kit")
    one = MB()
    one.sphere((0, 0, 0), 1.0, 10, 6, "splash_water")
    one.to_object("00_splash", drops)
    n_splash = len(C.KOI) * 2
    for i in range(n_splash):
        sc = lib.Scatter(f"splash{i}", drops, DROPS, coll)
        sc.ob.visible_shadow = False
        ring = MB()
        th = np.linspace(0, TAU, 97)
        rr = np.array([0.80, 0.9, 0.96, 1.0, 1.04])
        al = np.array([0.0, 0.12, 0.55, 0.35, 0.0])
        T, R = np.meshgrid(th, rr, indexing="ij")
        wob = 1 + 0.025 * np.sin(T * 9 + i) + 0.015 * np.sin(T * 23)
        ring.grid(np.stack([R * np.cos(T) * wob, R * np.sin(T) * wob, np.zeros_like(T)], axis=-1), "foam", smooth=True)
        ob = ring.to_object(f"ring{i}", coll)
        a = ob.data.attributes.new("a", "FLOAT", "POINT")
        a.data.foreach_set("value", np.broadcast_to(al, T.shape).reshape(-1).astype(np.float32))
        ob.visible_shadow = False
        lib.instance(f"ringb{i}", ob.data, coll)
        bpy.data.objects[f"ringb{i}"].visible_shadow = False
        koi.crown_object(f"crown{i}", coll)

    petals = lib.library("petal_kit")
    for i, mat in enumerate(("petal", "petal_white", "petal_deep")):
        _petal_mesh(mat).to_object(f"{i:02d}_pt", petals)
    for name, n in (("petals_air", N_AIR), ("petals_gust", N_GUST)):
        sc = lib.Scatter(name, petals, n, coll)
        sc.ob.visible_shadow = False

    for c in range(5):
        _car(c).to_object(f"car{c}", coll, loc=(23.0, -900.0, 15.6), scale=(1.38, 1.29, 1.38))

    crane.build(coll, CRANES)

    log(f"    {sprigs(coll, rng)} blossom sprigs")


# ---------------------------------------------------------------- per frame
def _data():
    if "koi" not in STATE:
        rng = np.random.default_rng(12)
        STATE["koi"] = koi_specs()
        STATE["drops"] = [(rng.uniform(0, TAU, DROPS), rng.random(DROPS) ** 0.7, rng.random(DROPS), rng.random(DROPS))
                          for _ in range(len(C.KOI) * 2)]
        d = _cam()
        # petals adrift all along the flight
        i = rng.integers(0, len(d["times"]), N_AIR)
        base = d["pos"][i] + d["fwd"][i] * rng.uniform(5, 55, N_AIR)[:, None] + rng.normal(size=(N_AIR, 3)) * [12, 12, 7]
        base = base[:]
        base[:, 2] = np.maximum(base[:, 2], 1.0)
        near = np.min(np.linalg.norm(base[:, None, :] - d["pos"][None, ::40, :], axis=2), axis=1)
        STATE["air"] = dict(p=base, ph=rng.random((N_AIR, 3)), rot=rng.uniform(0, TAU, (N_AIR, 3)),
                            spin=rng.integers(-4, 5, (N_AIR, 3)), s=rng.uniform(0.14, 0.26, N_AIR) * (near > 5.0),
                            i=rng.integers(0, 2, N_AIR))
        STATE["gust"] = dict(x=rng.uniform(-42, 30, N_GUST), y=rng.normal(0, 4.2, N_GUST), d=2.0 + 30 * rng.random(N_GUST) ** 1.3,
                             v=rng.uniform(13, 24, N_GUST), t0=rng.normal(11.4, 0.55, N_GUST), ph=rng.uniform(0, TAU, N_GUST),
                             rot=rng.uniform(0, TAU, (N_GUST, 3)), spin=rng.uniform(-9, 9, (N_GUST, 3)),
                             s=rng.uniform(0.12, 0.26, N_GUST), i=rng.integers(0, 3, N_GUST))
        STATE["cranes"] = crane_specs()
        STATE["sc"] = {n: lib.attach(bpy.data.objects[n]) for n in
                       ["petals_air", "petals_gust"] + [f"splash{i}" for i in range(len(C.KOI) * 2)]}
    return STATE


def _koi(t, bf):
    d = _data()
    ob = bpy.data.objects
    for i, k in enumerate(d["koi"]):
        o = ob[f"koi{i}"]
        u = (t - k["t0"]) / k["T"]
        o.hide_render = not (-0.03 < u < 1.03)
        o.scale = (k["length"],) * 3
        if not o.hide_render:
            lib.key(o, "location", lambda tt: koi_pose(k, tt)[0], bf, C.FPS, t)
            lib.key(o, "rotation_euler", lambda tt: koi_pose(k, tt)[1], bf, C.FPS, t)
        for j, (ts, big) in enumerate(((k["t0"], 1.0), (k["t0"] + k["T"], 1.3))):
            n = i * 2 + j
            age = t - ts
            sc = d["sc"][f"splash{n}"]
            x = k["x"] + k["vx"] * (ts - k["t0"])
            y = k["y"] + k["vy"] * (ts - k["t0"])
            live = 0.0 <= age < 1.3
            sc.ob.hide_render = not live
            cr = ob[f"crown{n}"]
            cr.hide_render = not (0.0 <= age < 0.62)
            if not cr.hide_render:
                cr.location = (x, y, C.WATER_Z)
                koi.crown_update(cr, age, 0.55 * k["length"] * big ** 0.5, 31 + n)
            for r_i, (nm, lag, grow) in enumerate(((f"ring{n}", 0.0, 4.6), (f"ringb{n}", 0.2, 3.4))):
                ro = ob[nm]
                a = age - lag
                ro.hide_render = not (0.0 < a < 1.6)
                if not ro.hide_render:
                    rad = (0.35 + grow * a ** 0.7) * big * k["length"] * 0.36
                    ro.location = (x, y, C.WATER_Z + 0.07 + 0.01 * r_i)
                    ro.scale = (rad, rad, rad)
                    ro.color = (1, 1, 1, float(max(0.0, 1 - a / 1.6) ** 1.6 * 0.8))
            if not live:
                continue
            ang, sp, up, sz = d["drops"][n]
            vh = (0.5 + 3.6 * sp) * big
            vz = (2.0 + 7.5 * up * (1 - sp * 0.6)) * big
            start = np.stack([x + np.cos(ang) * 0.3 * k["length"] * sp, y + np.sin(ang) * 0.3 * k["length"] * sp,
                              np.full(DROPS, C.WATER_Z)], axis=1)
            vel = np.stack([np.cos(ang) * vh, np.sin(ang) * vh, vz - G * age], axis=1)
            P = start + np.stack([np.cos(ang) * vh * age, np.sin(ang) * vh * age, vz * age - 0.5 * G * age * age], axis=1)
            size = (0.012 + 0.055 * sz ** 2.5) * big * (P[:, 2] > 0.0) * min(1.0, (1.3 - age) * 3)
            sc.set(pos=P, idx=np.zeros(DROPS, int), rot=np.zeros((DROPS, 3)), scl=np.stack([size, size, size * 2.0], axis=1),
                   vel=vel / C.FPS, spin=np.zeros((DROPS, 3)))
            sc.set_f0(bf)


def _petals(t, bf):
    d = _data()
    h = 0.25 / C.FPS
    a = d["air"]

    def at(tt):
        ph = (tt / C.DUR) % 1.0
        P = a["p"].copy()
        P[:, 0] += 1.6 * np.sin(TAU * (ph * 5 + a["ph"][:, 0]))
        P[:, 1] += 1.3 * np.sin(TAU * (ph * 4 + a["ph"][:, 1]))
        u = (a["ph"][:, 2] + ph * 6) % 1.0
        P[:, 2] += (0.5 - u) * 9.0
        P[:, 2] = np.maximum(P[:, 2], 0.2)
        return P, a["rot"] + TAU * a["spin"] * ph, u

    P, rot, u = at(t)
    Pa, ra, ua = at(t - h)
    Pb, rb, ub = at(t + h)
    span = 2 * h * C.FPS
    vel = (Pb - Pa) / span
    vel[np.linalg.norm(vel, axis=1) > 0.8] = 0
    fade = np.clip(np.minimum(u, 1 - u) / 0.06, 0, 1)
    sc = d["sc"]["petals_air"]
    sc.set(pos=P, idx=a["i"], rot=rot, scl=a["s"] * fade, vel=vel, spin=(rb - ra) / span)
    sc.set_f0(bf)

    g = d["gust"]
    sc = d["sc"]["petals_gust"]
    sc.ob.hide_render = not (10.0 < t < 13.4)
    if sc.ob.hide_render:
        return

    def gust(tt):
        pos, right, up, fwd, _ = cam_frame(tt)
        age = tt - g["t0"]
        x = g["x"] + g["v"] * (age + 0.35)
        y = g["y"] + 1.6 * np.sin(g["ph"] + age * 4.0) - 1.2 * age
        return pos + right * x[:, None] + up * y[:, None] + fwd * g["d"][:, None]

    P = gust(t)
    vel = (gust(t + h) - gust(t - h)) / span
    s = g["s"] * np.clip((g["d"] - 1.5) / 2.0, 0, 1) * (np.abs(t - g["t0"]) < 1.6)
    sc.set(pos=P, idx=g["i"], rot=g["rot"] + g["spin"] * t, scl=s, vel=vel, spin=g["spin"] / C.FPS)
    sc.set_f0(bf)


def _train(t, bf):
    ob = bpy.data.objects
    on = 9.3 < t < 14.4
    for c in range(5):
        o = ob[f"car{c}"]
        o.hide_render = not on
        if on:
            lib.key(o, "location", lambda tt: car_pose(c, tt)[0], bf, C.FPS, t)
            lib.key(o, "rotation_euler", lambda tt: car_pose(c, tt)[1], bf, C.FPS, t)


def _cranes(t, bf):
    d = _data()
    ob = bpy.data.objects
    for i, (tc, x, y, depth, vx, vy, vd, size, phase) in enumerate(d["cranes"]):
        body = ob[f"crane{i}"]
        parts = [ob[n] for n in crane.part_names(i)]
        on = C.T_CRANES[0] < t < C.T_CRANES[1] and abs(t - tc) < 3.0
        body.hide_render = not on
        for p in parts:
            p.hide_render = not on
        if not on:
            continue
        body.scale = (size,) * 3
        rate = 1.02 + 0.46 * ((i * 0.618) % 1.0)                 # wingbeats per second, different for each bird
        amp = 1.0 if i == 0 else (0.30 if i % 6 == 4 else 0.70 + 0.45 * ((i * 0.37) % 1.0))     # some just glide
        yaw = 0.0 if i == 0 else 0.55 * (((i * 0.71) % 1.0) - 0.5)
        bank = -0.50 if i == 0 else -0.42 + 0.50 * (((i * 0.29) % 1.0) - 0.5)
        ph = phase if i else 2.05 - TAU * rate * tc

        def place(tt):
            pos, right, up, fwd, _ = cam_frame(tt)
            a = tt - tc
            wob = 0.16 * amp * math.sin(TAU * rate * tt + ph)
            return pos + right * (x + vx * a) + up * (y + vy * a - wob) + fwd * (depth + vd * a)

        def orient(tt):
            _, right, up, fwd, _ = cam_frame(tt)
            head = right * vx + up * (vy * 1.5) + fwd * (vd + 2.5)
            head = Vector(tuple(head + fwd * yaw * 8.0)).normalized()
            return head.to_track_quat("X", "Z") @ Quaternion((1, 0, 0), bank)

        q0 = orient(t)
        for off in (-0.3, -0.15, 0.0, 0.15, 0.3):
            tt = t + off / C.FPS
            q = orient(tt)
            if q.dot(q0) < 0:
                q.negate()
            body.location = place(tt)
            body.rotation_quaternion = q
            body.keyframe_insert("location", frame=bf + off)
            body.keyframe_insert("rotation_quaternion", frame=bf + off)
            angles = crane.pose(TAU * rate * tt + ph, amp)
            for k, p in enumerate(parts):
                sd = -1.0 if k < 3 else 1.0
                flap, twist, sweep = angles[k % 3]
                p.rotation_euler = (sd * flap, twist, sd * sweep)
                p.keyframe_insert("rotation_euler", frame=bf + off)


def apply(t, bf):
    _koi(t, bf)
    _petals(t, bf)
    _train(t, bf)
    _cranes(t, bf)
