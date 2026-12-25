"""High resolution koi: overlapping scales cut into a smooth body, rayed translucent fins, eyes, lips and barbels,
with colours written per vertex, and the splash crown each leap leaves on the water."""
from __future__ import annotations

import math

import bpy
import numpy as np

import mats
from lib import MB, TAU


# ---------------------------------------------------------------- small helpers
def _smooth01(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def _spline(s, knots, vals):
    """Catmull-Rom through (knots, vals), so body profiles have no kinks."""
    knots, vals = np.asarray(knots, float), np.asarray(vals, float)
    m = np.gradient(vals, knots)
    i = np.clip(np.searchsorted(knots, s, side="right") - 1, 0, len(knots) - 2)
    h = knots[i + 1] - knots[i]
    u = (s - knots[i]) / h
    u2, u3 = u * u, u * u * u
    return (vals[i] * (2 * u3 - 3 * u2 + 1) + m[i] * h * (u3 - 2 * u2 + u) + vals[i + 1] * (-2 * u3 + 3 * u2)
            + m[i + 1] * h * (u3 - u2))


def _vnoise(P, scale, seed):
    """Value noise over an (n, 3) array of points."""
    rng = np.random.default_rng(seed)
    table = rng.random((32, 32, 32))
    q = P * scale + 7.31
    i = np.floor(q).astype(np.int64)
    f = q - i
    f = f * f * (3 - 2 * f)
    out = 0.0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (f[:, 0] if dx else 1 - f[:, 0]) * (f[:, 1] if dy else 1 - f[:, 1]) * (f[:, 2] if dz else 1 - f[:, 2])
                out = out + w * table[(i[:, 0] + dx) % 32, (i[:, 1] + dy) % 32, (i[:, 2] + dz) % 32]
    return out


def _fbm(P, scale, seed):
    return 0.65 * _vnoise(P, scale, seed) + 0.25 * _vnoise(P, scale * 2.1, seed + 1) + 0.10 * _vnoise(P, scale * 4.3, seed + 2)


class CMB(MB):
    """A mesh builder that also remembers a colour and an alpha for every vertex."""

    def __init__(self):
        super().__init__()
        self.cols: list[np.ndarray] = []
        self.alps: list[np.ndarray] = []
        self.cur = (1.0, 1.0, 1.0)
        self.cur_a = 1.0

    def add(self, verts, faces, mat, smooth=False):
        verts = np.asarray(verts, np.float32).reshape(-1, 3)
        before = self.nv
        super().add(verts, faces, mat, smooth)
        if self.nv != before:
            n = len(verts)
            self.cols.append(np.broadcast_to(np.asarray(self.cur, np.float32), (n, 3)).copy())
            self.alps.append(np.broadcast_to(np.asarray(self.cur_a, np.float32), (n,)).copy())
        return self

    def mesh(self, name, deform=None):
        if deform is not None:
            self.vchunks = [np.asarray(deform(v.astype(float)), np.float32) for v in self.vchunks]
        me = self.to_mesh(name)
        col = np.concatenate(self.cols)
        rgba = np.concatenate([col, np.ones((len(col), 1), np.float32)], axis=1)
        a = me.attributes.new("col", "FLOAT_COLOR", "POINT")
        a.data.foreach_set("color", rgba.astype(np.float32).ravel())
        b = me.attributes.new("al", "FLOAT", "POINT")
        b.data.foreach_set("value", np.concatenate(self.alps).astype(np.float32))
        return me


# ---------------------------------------------------------------- materials
def _attr(nt, name):
    n = nt.nodes.new("ShaderNodeAttribute")
    n.attribute_name = name
    return n


def materials():
    if "koi_skin" in bpy.data.materials:
        return
    for name, metal, rough in (("koi_skin", 0.06, 0.20), ("koi_skin_gold", 0.42, 0.22)):
        m, nt, out = mats._new(name)
        b = nt.nodes.new("ShaderNodeBsdfPrincipled")
        col = _attr(nt, "col")
        nt.links.new(col.outputs["Color"], b.inputs["Base Color"])
        b.inputs["Metallic"].default_value = metal
        b.inputs["Roughness"].default_value = rough
        b.inputs["Specular IOR Level"].default_value = 0.55
        b.inputs["Coat Weight"].default_value = 1.0
        b.inputs["Coat Roughness"].default_value = 0.025
        b.inputs["Coat IOR"].default_value = 1.4
        nt.links.new(col.outputs["Color"], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = 0.035
        nt.links.new(b.outputs[0], out.inputs["Surface"])

    m, nt, out = mats._new("koi_fin")
    col = _attr(nt, "col")
    al = _attr(nt, "al")
    b = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(col.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.16
    b.inputs["Coat Weight"].default_value = 0.6
    tl = nt.nodes.new("ShaderNodeBsdfTranslucent")
    nt.links.new(col.outputs["Color"], tl.inputs["Color"])
    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.inputs["Fac"].default_value = 0.55
    nt.links.new(b.outputs[0], mix.inputs[1])
    nt.links.new(tl.outputs[0], mix.inputs[2])
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix2 = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(al.outputs["Fac"], mix2.inputs["Fac"])
    nt.links.new(tr.outputs[0], mix2.inputs[1])
    nt.links.new(mix.outputs[0], mix2.inputs[2])
    nt.links.new(mix2.outputs[0], out.inputs["Surface"])

    mats.solid("koi_eye_gold", (0.9, 0.55, 0.06), rough=0.12, metal=0.7, coat=1.0)
    mats.solid("koi_pupil", (0.004, 0.003, 0.003), rough=0.03, coat=1.0, spec=1.0)
    mats.solid("koi_mouth", (0.10, 0.012, 0.01), rough=0.35, coat=0.5)

    m, nt, out = mats._new("crown_water")
    al = _attr(nt, "al")
    b = nt.nodes.new("ShaderNodeBsdfPrincipled")
    b.inputs["Base Color"].default_value = (0.82, 0.94, 0.98, 1)
    b.inputs["Roughness"].default_value = 0.04
    b.inputs["IOR"].default_value = 1.33
    b.inputs["Transmission Weight"].default_value = 0.85
    b.inputs["Emission Color"].default_value = (0.82, 0.93, 1.0, 1)
    b.inputs["Emission Strength"].default_value = 0.22
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(al.outputs["Fac"], mix.inputs["Fac"])
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(b.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])


# ---------------------------------------------------------------- the fish
KN = [0.0, 0.035, 0.09, 0.17, 0.27, 0.40, 0.55, 0.70, 0.84, 0.93, 1.0]
BELLY = [0.012, 0.050, 0.080, 0.112, 0.134, 0.136, 0.114, 0.082, 0.052, 0.042, 0.020]
BACK = [0.012, 0.048, 0.078, 0.110, 0.132, 0.130, 0.106, 0.074, 0.046, 0.038, 0.018]
WIDE = [0.014, 0.058, 0.082, 0.096, 0.104, 0.098, 0.076, 0.048, 0.024, 0.014, 0.012]
X0, X1 = 0.50, -0.36                     # nose and tail root along X


def _sx(x):
    return (X0 - x) / (X0 - X1)


def _profile(s):
    return (_spline(s, KN, WIDE), _spline(s, KN, BACK), _spline(s, KN, BELLY))


def _surface(s, th):
    """Body surface point for length fraction s and angle th (0 = +Y side, pi/2 = back)."""
    w, top, bot = _profile(s)
    c, si = np.cos(th), np.sin(th)
    y = w * np.sign(c) * np.abs(c) ** 0.92
    z = np.where(si >= 0, top, bot) * np.sign(si) * np.abs(si) ** 0.94
    return np.stack([X0 - s * (X0 - X1), y, z], axis=-1)


def _scales(s, th):
    """Overlapping scales: height of each one rising toward its free rear edge, and that edge's darkness."""
    rows, around = 27.0, 30.0
    u = (s - 0.2) / 0.77 * rows
    v = th / TAU * around
    height = np.zeros_like(s)
    rim = np.zeros_like(s)
    done = np.zeros(s.shape, bool)
    base = np.floor(u).astype(int)
    for dr in (-1, 0, 1):                     # rows nearest the head lie on top
        row = base + dr
        off = 0.5 * (row % 2)
        col = np.floor(v - off) + 0.5 + off
        du, dv = u - (row + 0.35), v - col
        d = np.sqrt((du / 1.02) ** 2 + (dv / 0.66) ** 2)
        hit = (d < 1.0) & ~done
        height = np.where(hit, np.clip((du + 0.9) / 1.9, 0, 1), height)
        rim = np.where(hit, _smooth01((d - 0.70) / 0.30) * (du > -0.2), rim)
        done |= hit
    fade = _smooth01((s - 0.19) / 0.05) * (1 - _smooth01((s - 0.93) / 0.05))
    return height * fade, rim * fade


def _paint(skin, P, th, s, seed):
    n = len(P)
    top = np.clip(np.sin(th), 0, 1)
    under = np.clip(-np.sin(th), 0, 1)
    warp = P + 0.05 * (np.stack([_vnoise(P, 9, seed + 5), _vnoise(P, 9, seed + 6), _vnoise(P, 9, seed + 7)], axis=1) - 0.5)
    if skin == "gold":
        col = np.tile((0.93, 0.36, 0.006), (n, 1))
        col = col * (1 - 0.55 * under[:, None]) + np.array((1.0, 0.72, 0.16)) * 0.55 * under[:, None]
        deep = _smooth01((_fbm(warp, 5.0, seed) - 0.50) / 0.10) * (0.35 + 0.65 * top)
        col = col * (1 - deep[:, None]) + np.array((0.82, 0.15, 0.002)) * deep[:, None]
        col = col * (1 - 0.4 * (top ** 3)[:, None]) + np.array((1.0, 0.62, 0.05)) * 0.4 * (top ** 3)[:, None]
        return col
    white = np.array((0.86, 0.83, 0.76))
    col = np.tile(white, (n, 1))
    red = _smooth01((_fbm(warp, 4.2 if skin == "kohaku" else 4.8, seed) - (0.485 if skin == "kohaku" else 0.52)) / 0.022)
    red *= _smooth01((np.sin(th) + 0.55) / 0.35)
    head = np.exp(-((s - 0.09) / 0.055) ** 2) * _smooth01((np.sin(th) - 0.45) / 0.25)
    red = np.maximum(red, head)
    hot = np.array((0.78, 0.045, 0.004)) * (0.85 + 0.45 * _vnoise(P, 16, seed + 9))[:, None]
    col = col * (1 - red[:, None]) + hot * red[:, None]
    if skin == "sanke":
        k = _smooth01((_fbm(warp, 8.0, seed + 20) - 0.615) / 0.018) * _smooth01((np.sin(th) + 0.1) / 0.3)
        col = col * (1 - k[:, None]) + np.array((0.010, 0.008, 0.012)) * k[:, None]
    belly = (under ** 1.5)[:, None]
    return col * (1 - 0.35 * belly) + np.array((0.93, 0.90, 0.86)) * 0.35 * belly


def _body(mb, skin, seed, mat):
    ns, nk = 190, 150
    s = np.linspace(0, 1, ns) ** 1.0
    th = np.linspace(0, TAU, nk + 1)
    S, T = np.meshgrid(s, th, indexing="ij")
    P = _surface(S, T)
    ds, dt = 1e-3, 1e-3
    du = _surface(np.clip(S + ds, 0, 1), T) - _surface(np.clip(S - ds, 0, 1), T)
    dv = _surface(S, T + dt) - _surface(S, T - dt)
    nrm = np.cross(dv, du)
    nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True) + 1e-12
    out = P - np.stack([P[..., 0], np.zeros_like(S), np.zeros_like(S)], axis=-1)
    nrm = np.where((np.sum(nrm * out, axis=-1) < 0)[..., None], -nrm, nrm)
    h, rim = _scales(S, T)
    side = np.abs(np.cos(T))
    disp = 0.0052 * h - 0.0012 * rim
    gill_s = 0.19 + 0.028 * np.sin(T) ** 2 - 0.02 * np.abs(np.cos(T))
    gill = np.exp(-((S - gill_s - 0.02) / 0.007) ** 2) * _smooth01((side - 0.2) / 0.4)
    plate = _smooth01((gill_s + 0.02 - S) / 0.02) * _smooth01((S - 0.08) / 0.05) * side
    disp = disp - 0.006 * gill + 0.0035 * plate
    ridge = np.exp(-((np.sin(T) - 1) / 0.01) ** 2) * _smooth01((S - 0.25) / 0.1) * (1 - _smooth01((S - 0.85) / 0.1))
    P = P + nrm * (disp + 0.002 * ridge)[..., None]
    flat = P.reshape(-1, 3)
    col = _paint(skin, flat, T.ravel(), S.ravel(), seed)
    shade = (1 - 0.34 * rim.ravel() + 0.13 * h.ravel() * (1 - rim.ravel()) - 0.45 * gill.ravel())
    col = np.clip(col * shade[:, None], 0, 1)
    mb.cur = col
    mb.grid(P, mat, smooth=True)
    mb.cur = (1, 1, 1)


def _fin(mb, roots, tips, base_col, tip_col, rays, ripple=0.006, a_root=0.93, a_tip=0.42, ray_r=0.0036, side=(0, 1, 0),
         scallop=0.07, nv=16):
    """A membrane stretched from a root curve to a tip outline, pleated between its rays."""
    nu = rays * 5 + 1
    u = np.linspace(0, 1, nu)

    def curve(pts):
        pts = np.asarray(pts, float)
        k = np.linspace(0, 1, len(pts))
        return np.stack([_spline(u, k, pts[:, i]) if len(pts) > 2 else np.interp(u, k, pts[:, i]) for i in range(3)], axis=1)

    R, T = curve(roots), curve(tips)
    v = np.linspace(0, 1, nv)
    cut = 1 - scallop * np.abs(np.sin(u * rays * math.pi)) ** 0.7
    V = v[None, :] * cut[:, None]
    P = R[:, None, :] + (T - R)[:, None, :] * V[..., None]
    side = np.array(side, float)
    wave = ripple * np.cos(u * rays * TAU)[:, None] * V + 0.012 * np.sin(u * 5.0 + 1.0)[:, None] * V ** 2 + 0.01 * np.sin(V * 4.2) * V
    P = P + side[None, None, :] * wave[..., None]
    col = np.asarray(base_col, float)[None, None, :] * (1 - V[..., None]) + np.asarray(tip_col, float)[None, None, :] * V[..., None]
    streak = np.abs(np.cos(u * rays * math.pi))[:, None] ** 8
    col = col * (1 + 0.20 * streak[..., None])
    al = a_root + (a_tip - a_root) * V ** 0.8 + 0.22 * streak * (1 - 0.3 * V)
    mb.cur = np.clip(col.reshape(-1, 3), 0, 1)
    mb.cur_a = np.clip(al.reshape(-1), 0, 1)
    mb.grid(P, "koi_fin", smooth=True)
    for r in range(rays + 1):
        i = min(nu - 1, r * 5)
        pts = P[i]
        mb.cur = np.clip(np.asarray(base_col, float) * 1.15, 0, 1)
        mb.cur_a = 0.95
        mb.tube(pts, np.linspace(ray_r, ray_r * 0.22, len(pts)), 5, "koi_fin", cap=False)
    mb.cur, mb.cur_a = (1, 1, 1), 1.0


def mesh(name, skin, seed, bend=0.055, phase=0.0):
    """Unit-length koi, nose toward +X, with its body caught mid swim."""
    mb = CMB()
    gold = skin == "gold"
    body_mat = "koi_skin_gold" if gold else "koi_skin"
    _body(mb, skin, seed, body_mat)
    root_c = (0.95, 0.38, 0.01) if gold else (0.92, 0.72, 0.62) if skin == "kohaku" else (0.80, 0.62, 0.58)
    tip_c = (1.0, 0.72, 0.20) if gold else (1.0, 0.95, 0.92)

    def top(x):
        return _profile(_sx(x))[1]

    def bot(x):
        return _profile(_sx(x))[2]

    def wid(x):
        return _profile(_sx(x))[0]

    # tail: two flowing lobes
    for sg in (1, -1):
        _fin(mb, [(-0.29, 0, sg * 0.040), (-0.325, 0, sg * 0.016), (-0.345, 0, -sg * 0.008)],
             [(-0.66, 0, sg * 0.235), (-0.58, 0, sg * 0.125), (-0.475, 0, sg * 0.012)], root_c, tip_c, 9, ripple=0.007,
             ray_r=0.004)
    xs = np.linspace(0.09, -0.19, 7)
    _fin(mb, [(x, 0, float(top(x)) - 0.008) for x in xs],
         [(0.00, 0, 0.235), (-0.07, 0, 0.228), (-0.14, 0, 0.19), (-0.22, 0, 0.135), (-0.265, 0, 0.09)], root_c, tip_c, 14,
         ripple=0.004, ray_r=0.0028, scallop=0.04)
    _fin(mb, [(-0.19, 0, -float(bot(-0.19)) + 0.008), (-0.26, 0, -float(bot(-0.26)) + 0.008)],
         [(-0.29, 0, -0.17), (-0.36, 0, -0.10)], root_c, tip_c, 7, ripple=0.004, ray_r=0.0028)
    for sd in (-1, 1):
        _fin(mb, [(0.235, sd * float(wid(0.235)) * 0.86, -0.052), (0.15, sd * float(wid(0.15)) * 0.86, -0.082)],
             [(0.14, sd * 0.252, -0.135), (0.045, sd * 0.232, -0.155), (-0.015, sd * 0.150, -0.130)], root_c, tip_c, 11,
             ripple=0.0045, side=(0, 0, 1), ray_r=0.0032, a_tip=0.32)
        _fin(mb, [(0.02, sd * 0.045, -float(bot(0.02)) + 0.014), (-0.05, sd * 0.04, -float(bot(-0.05)) + 0.014)],
             [(-0.07, sd * 0.13, -0.19), (-0.13, sd * 0.085, -0.17)], root_c, tip_c, 7, side=(0, 0, 1), ripple=0.003,
             ray_r=0.0026)
        # eye: gold iris proud of the head, black pupil, glossy
        ex = 0.405
        s_e = _sx(ex)
        th = 0.36 if sd > 0 else math.pi - 0.36
        p = _surface(np.array(s_e), np.array(th))
        n = np.array([0.34, sd * 0.90, 0.27])
        n /= np.linalg.norm(n)
        mb.sphere(p - n * 0.008, 0.0235, 24, 16, body_mat)
        mb.sphere(p + n * 0.002, 0.0195, 24, 16, "koi_eye_gold")
        mb.sphere(p + n * 0.0135, 0.0118, 20, 14, "koi_pupil")
        # barbels
        mb.cur = root_c
        for k, ln in enumerate((0.115, 0.065)):
            y0 = sd * (0.022 + 0.012 * k)
            mb.tube([(0.475 - 0.02 * k, y0, -0.030 - 0.008 * k), (0.49 - 0.02 * k, y0 + sd * 0.028, -0.052),
                     (0.475 - 0.03 * k, y0 + sd * 0.05, -0.052 - ln * 0.55), (0.45 - 0.04 * k, y0 + sd * 0.058, -0.052 - ln)],
                    [0.0065, 0.0048, 0.003, 0.001], 8, body_mat)
        mb.cur = (1, 1, 1)
    # mouth: a rounded pair of lips around a dark opening
    mb.cur = (0.92, 0.50, 0.30) if gold else (0.90, 0.62, 0.55)
    a = np.linspace(0, TAU, 33)
    ring = np.stack([np.full(33, 0.497) - 0.006 * np.sin(a) ** 2, 0.024 * np.cos(a), -0.008 + 0.019 * np.sin(a)], axis=1)
    mb.tube(ring, 0.0085, 12, body_mat, cap=False, up=(1, 0, 0))
    mb.cur = (1, 1, 1)
    mb.sphere((0.487, 0, -0.008), 0.019, 20, 12, "koi_mouth")

    def deform(V):
        u = np.clip((0.3 - V[:, 0]) / 0.96, 0, None)
        V[:, 1] += bend * 2.2 * u ** 2 * math.cos(phase) + bend * np.sin(u * 4.2 + phase) * u - bend * math.sin(phase) * u * 0.3
        return V

    return mb.mesh(name, deform)


# ---------------------------------------------------------------- the splash crown
CR_U, CR_V = 121, 12


def crown_object(name, coll):
    mb = MB().grid(np.zeros((CR_U, CR_V, 3)), "crown_water", smooth=True)
    ob = mb.to_object(name, coll)
    ob.data.attributes.new("al", "FLOAT", "POINT")
    ob.visible_shadow = False
    ob.hide_render = True
    return ob


def crown_update(ob, age, size, seed, life=0.62):
    """A wall of water thrown up in jagged fingers, flaring outward as it falls back."""
    rng = np.random.default_rng(seed)
    th = np.linspace(0, TAU, CR_U)
    k = np.clip(age / life, 0, 1)
    R = size * (0.30 + 0.85 * k ** 0.6)
    H = size * 0.85 * max(0.0, math.sin(math.pi * min(1.0, k * 0.92 + 0.06))) ** 0.9
    fingers = 17
    ph = rng.uniform(0, 6)
    jag = np.abs(np.sin(th * fingers / 2 + ph + 0.5 * np.sin(th * 3 + ph))) ** 5
    tall = 0.75 + 0.35 * np.sin(th * 3 + ph * 2) + 0.2 * np.sin(th * 7 + ph)
    hmax = H * (0.30 + 0.90 * jag * tall)
    v = np.linspace(0, 1, CR_V)
    rad = R * (1 + 0.55 * v[None, :] ** 2 * (0.5 + 0.7 * jag[:, None]))
    z = hmax[:, None] * v[None, :] + 0.02
    P = np.stack([np.cos(th)[:, None] * rad, np.sin(th)[:, None] * rad, z], axis=-1)
    al = (0.30 + 0.55 * v[None, :] * jag[:, None] + 0.15 * (1 - v[None, :])) * (1 - k ** 2.2)
    al = al * (1 - 0.85 * (v[None, :] ** 3) * (1 - jag[:, None]))
    me = ob.data
    me.vertices.foreach_set("co", P.astype(np.float32).ravel())
    me.attributes["al"].data.foreach_set("value", np.clip(al, 0, 1).astype(np.float32).ravel())
    me.update()
