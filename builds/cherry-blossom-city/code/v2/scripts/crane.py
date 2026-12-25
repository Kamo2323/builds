"""Red-crowned cranes built feather by feather: a three-jointed wing (arm, forearm, hand) with overlapping
coverts, black secondaries and tertials and splayed white primaries, and a wingbeat that travels out along it."""
from __future__ import annotations

import math

import bpy
import numpy as np

import lib
import mats
from koi import CMB, _attr
from lib import TAU

WHITE = np.array((0.90, 0.89, 0.86))
CREAM = np.array((0.97, 0.94, 0.88))
SHADE = np.array((0.66, 0.68, 0.73))
BLACK = np.array((0.012, 0.013, 0.020))
L_ARM, L_FORE = 0.56, 0.74          # segment lengths along the span


def materials():
    if "crane_feather" in bpy.data.materials:
        return
    for name, trans, rough, emit in (("crane_feather", 0.32, 0.50, 0.035), ("crane_skin", 0.0, 0.42, 0.02)):
        m, nt, out = mats._new(name)
        col = _attr(nt, "col")
        b = nt.nodes.new("ShaderNodeBsdfPrincipled")
        nt.links.new(col.outputs["Color"], b.inputs["Base Color"])
        b.inputs["Roughness"].default_value = rough
        b.inputs["Sheen Weight"].default_value = 0.25
        b.inputs["Specular IOR Level"].default_value = 0.35
        nt.links.new(col.outputs["Color"], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = emit
        last = b
        if trans:
            tl = nt.nodes.new("ShaderNodeBsdfTranslucent")
            nt.links.new(col.outputs["Color"], tl.inputs["Color"])
            mix = nt.nodes.new("ShaderNodeMixShader")
            mix.inputs["Fac"].default_value = trans
            nt.links.new(b.outputs[0], mix.inputs[1])
            nt.links.new(tl.outputs[0], mix.inputs[2])
            last = mix
        nt.links.new(last.outputs[0], out.inputs["Surface"])
    mats.solid("crane_eye", (0.003, 0.002, 0.002), rough=0.02, coat=1.0, spec=1.0)


def feather(mb, root, tip, width, col, tip_col=None, up=(0, 0, 1), arch=0.20, droop=0.0, blunt=0.30, slot=0.0, lift=0.0,
            nv=10):
    """One vaned feather: rounded tip, shallow arch across, a shaft line and fine barring of the barbs.
    slot narrows the outer part (the splayed primaries); lift bends the tip upward."""
    root, tip = np.array(root, float), np.array(tip, float)
    d = tip - root
    ln = float(np.linalg.norm(d))
    u = d / ln
    s = np.cross(u, np.array(up, float))
    s /= np.linalg.norm(s) + 1e-9
    n = np.cross(s, u)
    if np.dot(n, up) < 0:
        s, n = -s, -n
    v = np.linspace(0, 1, nv)
    a = np.array([-1.0, -0.55, -0.06, 0.06, 0.55, 1.0])
    w = width / 2 * np.minimum(1.0, 0.45 + v * 2.2) * np.sqrt(np.clip(1 - np.clip((v - (1 - blunt)) / blunt, 0, 1) ** 2, 0.004, 1))
    w = w * (1 - slot * np.clip((v - 0.42) / 0.2, 0, 1))
    skew = np.where(a < 0, 0.72, 1.0)             # the outer vane is the narrower one
    P = (root[None, None, :] + u[None, None, :] * (v * ln)[:, None, None]
         + s[None, None, :] * (w[:, None] * a[None, :] * skew[None, :])[..., None]
         + n[None, None, :] * (arch * width * (1 - a[None, :] ** 2) * np.sin(math.pi * np.clip(v * 0.9 + 0.05, 0, 1))[:, None]
                               - droop * ln * (v ** 2)[:, None] + lift * ln * (np.clip(v - 0.4, 0, None) ** 2)[:, None])[..., None])
    c0 = np.asarray(col, float)
    c1 = c0 if tip_col is None else np.asarray(tip_col, float)
    k = np.clip((v - 0.35) / 0.65, 0, 1)[:, None, None]
    C_ = c0[None, None, :] * (1 - k) + c1[None, None, :] * k
    C_ = np.broadcast_to(C_, P.shape).copy()
    barb = 1 + 0.055 * np.sin(v[:, None] * 62 * ln + np.abs(a[None, :]) * 9)
    edge = 1 - 0.20 * (np.abs(a[None, :]) > 0.9)
    shaft = 1 - 0.30 * (np.abs(a[None, :]) < 0.1)
    root_shade = 0.74 + 0.26 * np.clip(v / 0.35, 0, 1)[:, None]
    C_ *= (barb * edge * shaft * root_shade)[..., None]
    mb.cur = np.clip(C_.reshape(-1, 3), 0, 1)
    mb.grid(P, "crane_feather", smooth=True)
    mb.cur = (1, 1, 1)


def _skin(mb, lead, trail, y, thick, col, sd):
    """The wing under its feathers: a thin airfoil between leading and trailing edge curves."""
    c = np.linspace(0, 1, 9)
    for face in (1, -1):
        P = np.zeros((len(y), len(c), 3))
        P[..., 0] = lead[:, None] + (trail - lead)[:, None] * c[None, :]
        P[..., 1] = sd * y[:, None]
        P[..., 2] = face * thick[:, None] * (np.sin(math.pi * np.clip(c * 0.92 + 0.04, 0, 1)) ** 0.8 * (1 - 0.6 * c))[None, :]
        mb.cur = col
        mb.grid(P, "crane_skin", smooth=True, flip=(sd < 0) ^ (face < 0))
    mb.cur = col
    mb.tube(np.stack([lead - 0.004, sd * y, np.zeros_like(y)], axis=1), thick * 0.78, 10, "crane_skin", cap=False)
    mb.cur = (1, 1, 1)


def _coverts(mb, rng, sd, span, lead, trail, rows, z_top):
    """Overlapping rows of small feathers, leading edge first, on the top and the underside."""
    for row, (c0, ln, wd, count, col) in enumerate(rows):
        for face in (1, -1):
            for i in range(count):
                q = (i + 0.5 + 0.5 * (row % 2)) / (count + 0.5)
                y = q * span
                x_lead = float(np.interp(q, [0, 1], lead))
                x_trail = float(np.interp(q, [0, 1], trail))
                x0 = x_lead + (x_trail - x_lead) * c0
                z = face * (z_top * (1 - 0.55 * c0) - 0.0035 * row)
                root = (x0, sd * y, z)
                tip = (x0 - ln * rng.uniform(0.9, 1.12), sd * (y + 0.028 + rng.uniform(-0.008, 0.012)), z - face * 0.010)
                feather(mb, root, tip, wd, col * rng.uniform(0.95, 1.03), CREAM if col[0] > 0.5 else col, up=(0, 0, face),
                        arch=0.16, nv=7)


def arm_mesh(sd, rng):
    """Shoulder to elbow: coverts and the long black tertials that droop over the tail."""
    mb = CMB()
    y = np.linspace(0.0, L_ARM, 9)
    lead = 0.30 + 0.05 * (y / L_ARM)
    trail = -0.26 - 0.06 * (y / L_ARM)
    _skin(mb, lead, trail, y, 0.050 - 0.016 * y / L_ARM, WHITE, sd)
    _coverts(mb, rng, sd, L_ARM, (0.31, 0.36), (-0.26, -0.32),
             [(0.02, 0.15, 0.085, 9, WHITE), (0.20, 0.20, 0.095, 8, WHITE), (0.42, 0.28, 0.105, 7, WHITE)], 0.060)
    for i in range(9):
        q = i / 8
        yy = 0.04 + q * (L_ARM - 0.06)
        feather(mb, (-0.10, sd * yy, 0.030 - 0.0025 * i), (-0.80 - 0.10 * rng.random() + 0.12 * q, sd * (yy - 0.06 + 0.14 * q), -0.04),
                0.135, BLACK, BLACK * 1.8, droop=0.20 - 0.10 * q, blunt=0.55)
    return mb


def fore_mesh(sd, rng):
    """Elbow to wrist: three covert rows and the black secondaries."""
    mb = CMB()
    y = np.linspace(0.0, L_FORE, 12)
    lead = 0.35 + 0.07 * np.sin(math.pi * y / L_FORE * 0.8)
    trail = -0.30 - 0.02 * np.sin(math.pi * y / L_FORE)
    _skin(mb, lead, trail, y, 0.036 - 0.014 * y / L_FORE, WHITE, sd)
    _coverts(mb, rng, sd, L_FORE, (0.37, 0.36), (-0.32, -0.30),
             [(0.02, 0.13, 0.075, 14, WHITE), (0.18, 0.19, 0.088, 12, WHITE), (0.38, 0.28, 0.098, 11, WHITE)], 0.046)
    for i in range(15):
        q = i / 14
        yy = 0.02 + q * L_FORE
        feather(mb, (-0.14, sd * yy, 0.016 - 0.0022 * (i % 3)), (-0.64 - 0.04 * math.sin(math.pi * q), sd * (yy + 0.03 + 0.06 * q), -0.012),
                0.108, BLACK, BLACK * 1.6, droop=0.05, blunt=0.40)
    return mb


def hand_mesh(sd, rng):
    """Wrist to tip: primary coverts and eleven primaries, the outer ones slotted and curling up."""
    mb = CMB()
    y = np.linspace(0.0, 0.34, 7)
    lead = 0.36 - 0.30 * (y / 0.34) ** 1.3
    trail = -0.22 + 0.10 * (y / 0.34)
    _skin(mb, lead, trail, y, 0.026 - 0.016 * y / 0.34, WHITE, sd)
    _coverts(mb, rng, sd, 0.34, (0.37, 0.10), (-0.26, -0.14), [(0.02, 0.12, 0.065, 8, WHITE), (0.24, 0.20, 0.072, 7, WHITE)],
             0.032)
    n = 11
    for i in range(n):
        q = i / (n - 1)                                  # 0 innermost, 1 the leading finger
        root = np.array((-0.20 + 0.30 * q, sd * (0.02 + 0.30 * q), 0.012 - 0.0018 * i))
        ang = math.radians(8 + 74 * q ** 0.9)            # from pointing aft to pointing outboard
        ln = 0.52 + 0.42 * math.sin(math.pi * min(1.0, q * 0.62 + 0.12))
        tip = root + np.array((-math.cos(ang) * ln, sd * math.sin(ang) * ln, 0.0))
        slot = 0.55 * max(0.0, q - 0.4) / 0.6
        feather(mb, root, tip, 0.105 - 0.025 * q, WHITE, CREAM, slot=slot, lift=0.14 * q ** 2, blunt=0.34, nv=14)
    for i in range(4):                                   # alula, the little thumb on the leading edge
        feather(mb, (0.22 - 0.02 * i, sd * (0.02 + 0.012 * i), 0.02), (0.06 - 0.03 * i, sd * (0.13 + 0.035 * i), 0.012),
                0.042, WHITE, SHADE, nv=6)
    return mb


def body_mesh(rng):
    mb = CMB()
    s = np.linspace(0, 1, 44)
    th = np.linspace(0, TAU, 45)
    xs = 0.66 - s * 1.52
    ry = np.interp(s, [0, 0.10, 0.30, 0.55, 0.80, 1.0], [0.072, 0.19, 0.272, 0.232, 0.115, 0.016])
    rz = np.interp(s, [0, 0.10, 0.30, 0.55, 0.80, 1.0], [0.072, 0.18, 0.245, 0.195, 0.085, 0.012])
    P = np.zeros((len(s), len(th), 3))
    P[..., 0] = xs[:, None]
    P[..., 1] = ry[:, None] * np.cos(th)[None, :]
    P[..., 2] = rz[:, None] * np.sin(th)[None, :]
    belly = np.clip(-np.sin(th), 0, 1)[None, :, None]
    C_ = WHITE * (1 - 0.35 * belly) + SHADE * 0.35 * belly
    mb.cur = np.broadcast_to(C_, P.shape).reshape(-1, 3)
    mb.grid(P, "crane_skin", smooth=True)
    mb.cur = (1, 1, 1)
    # mantle and flank feathers, laid aft over the body so the wing roots disappear into them
    for ring, x in enumerate(np.linspace(0.46, -0.52, 11)):
        sa = (0.66 - x) / 1.52
        wy = float(np.interp(sa, [0, 0.10, 0.30, 0.55, 0.80, 1.0], [0.072, 0.19, 0.272, 0.232, 0.115, 0.016]))
        wz = float(np.interp(sa, [0, 0.10, 0.30, 0.55, 0.80, 1.0], [0.072, 0.18, 0.245, 0.195, 0.085, 0.012]))
        for k in range(17):
            a = math.pi * (-0.12 + 1.24 * (k + 0.5 * (ring % 2)) / 17)
            out = np.array((0.0, math.cos(a), math.sin(a)))
            root = np.array((x, wy * math.cos(a), wz * math.sin(a))) + out * 0.008
            tip = root + np.array((-0.24, 0.02 * math.cos(a), -0.028 * math.sin(a))) * rng.uniform(0.9, 1.15) + out * 0.014
            feather(mb, root, tip, 0.085, WHITE * rng.uniform(0.95, 1.02), CREAM, up=out, arch=0.2, nv=6)
    for i in range(13):                                   # white tail fan
        a = (i - 6) / 6
        feather(mb, (-0.72, a * 0.045, 0.02), (-1.18 + 0.06 * a * a, a * 0.22, -0.02), 0.095, WHITE, CREAM, droop=0.06)

    # neck: a soft S, white behind, black at the throat
    ctrl = np.array([(0.55, 0.02), (0.80, 0.055), (1.02, 0.05), (1.26, 0.075), (1.50, 0.155), (1.72, 0.27), (1.88, 0.335)])
    k = np.linspace(0, 1, len(ctrl))
    q = np.linspace(0, 1, 40)
    nx, nz = np.interp(q, k, ctrl[:, 0]), np.interp(q, k, ctrl[:, 1])
    for _ in range(3):
        nx[1:-1] = (nx[:-2] + 2 * nx[1:-1] + nx[2:]) / 4
        nz[1:-1] = (nz[:-2] + 2 * nz[1:-1] + nz[2:]) / 4
    rad = np.interp(q, [0, 0.15, 0.5, 0.85, 1.0], [0.135, 0.085, 0.056, 0.054, 0.066])
    ring = np.linspace(0, TAU, 29)
    N_ = np.zeros((40, 29, 3))
    N_[..., 0] = nx[:, None] - (rad[:, None] * np.sin(ring)[None, :]) * 0.25
    N_[..., 1] = rad[:, None] * np.cos(ring)[None, :]
    N_[..., 2] = nz[:, None] + rad[:, None] * np.sin(ring)[None, :]
    dark = (np.clip((-np.sin(ring)[None, :] + 0.25) * 4, 0, 1) * np.clip((q[:, None] - 0.30) * 7, 0, 1))[..., None]
    mb.cur = (WHITE * (1 - dark) + BLACK * dark).reshape(-1, 3)
    mb.grid(N_, "crane_skin", smooth=True)
    # head: black face, white band behind the eye, the red crown on top
    hc = np.array((1.945, 0.0, 0.358))
    u_ = np.linspace(-math.pi / 2, math.pi / 2, 25)
    w_ = np.linspace(0, TAU, 37)
    H = np.zeros((25, 37, 3))
    H[..., 0] = hc[0] + 0.118 * np.sin(u_)[:, None] * np.ones((1, 37))
    H[..., 1] = hc[1] + 0.074 * np.cos(u_)[:, None] * np.cos(w_)[None, :]
    H[..., 2] = hc[2] + 0.072 * np.cos(u_)[:, None] * np.sin(w_)[None, :]
    rel = (H - hc) / np.array((0.118, 0.074, 0.072))
    col = np.broadcast_to(WHITE, H.shape).copy()
    face = (rel[..., 0] > 0.05) | (rel[..., 2] < -0.35)
    col[face] = BLACK
    crown = (rel[..., 2] > 0.55) & (rel[..., 0] > -0.45) & (rel[..., 0] < 0.72)
    col[crown] = (0.80, 0.02, 0.008)
    mb.cur = col.reshape(-1, 3)
    mb.grid(H, "crane_skin", smooth=True)
    for jaw, dz, r in ((1, 0.008, 0.030), (-1, -0.016, 0.022)):
        mb.cur = (0.36, 0.31, 0.14)
        mb.tube([(2.03, 0, 0.352 + dz), (2.17, 0, 0.342 + dz * 0.8), (2.32, 0, 0.322 + dz * 0.5), (2.43, 0, 0.308 + dz * 0.2)],
                [r, r * 0.62, r * 0.34, 0.003], 10, "crane_skin", up=(0, 0, 1))
    for sd in (-1, 1):
        mb.cur = (1, 1, 1)
        mb.sphere((1.995, sd * 0.062, 0.372), 0.0155, 14, 10, "crane_eye")
        mb.cur = (0.03, 0.03, 0.035)
        mb.tube([(-0.45, sd * 0.085, -0.135), (-1.0, sd * 0.08, -0.19), (-1.5, sd * 0.07, -0.205), (-1.92, sd * 0.065, -0.19)],
                [0.038, 0.022, 0.018, 0.016], 8, "crane_skin")
        for a in (-0.42, 0.0, 0.42):
            mb.tube([(-1.92, sd * 0.065, -0.19), (-2.06, sd * (0.065 + a * 0.10), -0.205), (-2.2, sd * (0.065 + a * 0.17), -0.235)],
                    [0.011, 0.007, 0.002], 5, "crane_skin")
    mb.cur = (1, 1, 1)
    return mb


# ---------------------------------------------------------------- the flock
def build(coll, count, seed=88):
    materials()
    rng = np.random.default_rng(seed)
    body = body_mesh(rng).mesh("m_crane_body")
    wm = {sd: (arm_mesh(sd, rng).mesh(f"m_arm{sd}"), fore_mesh(sd, rng).mesh(f"m_fore{sd}"), hand_mesh(sd, rng).mesh(f"m_hand{sd}"))
          for sd in (-1, 1)}
    for i in range(count):
        b = lib.instance(f"crane{i}", body, coll)
        b.rotation_mode = "QUATERNION"
        parts = [b]
        for sd, tag in ((-1, "r"), (1, "l")):
            a = lib.instance(f"crane{i}_{tag}1", wm[sd][0], coll, loc=(0.06, sd * 0.19, 0.10))
            a.parent = b
            f = lib.instance(f"crane{i}_{tag}2", wm[sd][1], coll, loc=(0.0, sd * (L_ARM - 0.02), 0.0))
            f.parent = a
            h = lib.instance(f"crane{i}_{tag}3", wm[sd][2], coll, loc=(0.0, sd * (L_FORE - 0.015), 0.0))
            h.parent = f
            parts += [a, f, h]
        for ob in parts:
            ob.cycles.motion_steps = 4


def part_names(i):
    return [f"crane{i}_{s}{k}" for s in ("r", "l") for k in (1, 2, 3)]


def pose(phi, amp):
    """Joint angles (x flap, y twist, z sweep) for one side: the beat starts at the shoulder and travels outward,
    and the wing folds a little on the way up."""
    up = max(0.0, math.cos(phi))                 # rising
    arm = (0.14 + amp * 0.46 * math.sin(phi), 0.05 * amp * math.cos(phi), 0.06 + 0.10 * amp * up)
    fore = (0.04 + amp * 0.30 * math.sin(phi - 0.75), 0.10 * amp * math.cos(phi - 0.75), -0.14 - 0.20 * amp * up)
    hand = (-0.02 + amp * 0.42 * math.sin(phi - 1.45), 0.20 * amp * math.cos(phi - 1.45), 0.08 + 0.46 * amp * up)
    return arm, fore, hand
