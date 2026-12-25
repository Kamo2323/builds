"""The tea house at the head of the canal: screens that slide open, a painted ceiling, lattice light, and the
low table where time slows: steam, a wind chime, one petal touching the matcha, one ripple."""
from __future__ import annotations

import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

import config as C
import kit_arch as A
import kit_nature as N
import kit_roof as R
import lib
import mats
import teagarden as G
from lib import MB, TAU

Y0, Y1, HW = C.TEA_Y0, C.TEA_Y1, C.TEA_HALF
FL = C.TEA_FLOOR + 0.02
CEIL = C.TEA_CEIL
TABLE_H = 0.38
TOP = FL + TABLE_H
BOWL = (0.55, 171.4)
INCENSE = (-0.02, 172.02)
SURF = TOP + 0.102
TOUCH = (0.505, 171.385)
CHIME = (2.80, 172.30, 3.30)


# ---------------------------------------------------------------- materials
def _materials():
    G.materials()
    mats.textured("tatami_a", "japanese_cedar_planks", size=3.0, sat=0.0, gain=1.0, tint=(1, 1, 1), bump=0.0)
    for name, sx, sy in (("tatami_a", 180.0, 4.0), ("tatami_b", 4.0, 180.0)):
        m = bpy.data.materials.get(name)
        if m:
            bpy.data.materials.remove(m)
        m, nt, out = mats._new(name)
        b = mats._n(nt, "ShaderNodeBsdfPrincipled")
        nt.links.new(b.outputs[0], out.inputs["Surface"])
        geo = mats._n(nt, "ShaderNodeNewGeometry")
        mp = mats._n(nt, "ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (sx, sy, 1.0)
        nt.links.new(geo.outputs["Position"], mp.inputs["Vector"])
        straw = mats._noise(nt, mp.outputs["Vector"], 1.0, 2.0, 0.5)
        col = mats._mix_rgb(nt, "MIX", mats._math(nt, "MULTIPLY", mats._math(nt, "SUBTRACT", straw, 0.3), 2.2, clamp=True),
                            (0.20, 0.21, 0.11), (0.38, 0.37, 0.21))
        col = mats._variation(nt, col, 0.06)
        nt.links.new(col, b.inputs["Base Color"])
        b.inputs["Roughness"].default_value = 0.55
        bp = mats._n(nt, "ShaderNodeBump")
        bp.inputs["Strength"].default_value = 0.5
        bp.inputs["Distance"].default_value = 0.008
        nt.links.new(straw, bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    mats.paper("andon_soft", (0.9, 0.74, 0.5), day=0.34, night=1.2, emit=(1.0, 0.45, 0.14), trans=0.3)
    mats.paper("shoji_glow", (0.90, 0.80, 0.58), day=1.15, night=1.5, emit=(1.0, 0.56, 0.2), trans=0.4)
    mats.solid("heri", (0.008, 0.012, 0.07), rough=0.7, bump=0.3, bump_scale=200)
    mats.solid("silk", (0.015, 0.03, 0.13), rough=0.6, bump=0.3, bump_scale=300, noise=0.2, noise_scale=8)
    mats.solid("washi", (0.86, 0.81, 0.68), rough=0.85, noise=0.06, noise_scale=25, emit=(1.0, 0.8, 0.55), day=0.1, night=0.4)
    mats.solid("gold_leaf", (0.95, 0.66, 0.24), rough=0.34, metal=1.0, island=0.14, noise=0.18, noise_scale=6)
    for nm, col in (("paint_red", (0.60, 0.035, 0.012)), ("paint_blue", (0.012, 0.09, 0.42)), ("paint_aqua", (0.03, 0.40, 0.40)),
                    ("paint_green", (0.02, 0.22, 0.07)), ("paint_white", (0.85, 0.82, 0.74)), ("paint_pink", (0.90, 0.30, 0.42)),
                    ("paint_violet", (0.20, 0.07, 0.46)), ("paint_orange", (0.92, 0.33, 0.02))):
        mats.solid(nm, col, rough=0.5, noise=0.1, noise_scale=12, emit=col, day=0.04, night=0.04)
    mats.solid("sweet_pink", (0.93, 0.42, 0.50), rough=0.5, noise=0.05, noise_scale=60)
    mats.solid("sweet_white", (0.90, 0.86, 0.76), rough=0.5)
    mats.solid("sweet_green", (0.30, 0.50, 0.10), rough=0.55)
    mats.solid("sweet_yellow", (0.95, 0.62, 0.08), rough=0.45)
    mats.solid("bamboo_pale", (0.60, 0.42, 0.14), rough=0.35, coat=0.3, noise=0.2, noise_scale=40)
    mats.solid("coal", (0.02, 0.012, 0.01), rough=0.9, emit=(1.0, 0.18, 0.02), day=0.12, night=0.12)

    # matcha: deep green liquid with a fine froth
    m, nt, out = mats._new("matcha")
    b = mats._n(nt, "ShaderNodeBsdfPrincipled")
    nt.links.new(b.outputs[0], out.inputs["Surface"])
    geo = mats._n(nt, "ShaderNodeNewGeometry")
    mp = mats._n(nt, "ShaderNodeMapping")
    nt.links.new(geo.outputs["Position"], mp.inputs["Vector"])
    foam = mats._noise(nt, mp.outputs["Vector"], 38.0, 5.0, 0.68)
    fine = mats._noise(nt, mp.outputs["Vector"], 420.0, 1.0, 0.5)
    k = mats._math(nt, "MULTIPLY", mats._math(nt, "SUBTRACT", foam, 0.47), 3.4, clamp=True)
    col = mats._mix_rgb(nt, "MIX", k, (0.11, 0.245, 0.010), (0.36, 0.55, 0.085))
    col = mats._mix_rgb(nt, "MIX", mats._math(nt, "MULTIPLY", mats._math(nt, "SUBTRACT", fine, 0.62), 6.0, clamp=True),
                        col, (0.62, 0.74, 0.30))
    sep = mats._n(nt, "ShaderNodeSeparateXYZ")
    nt.links.new(geo.outputs["Position"], sep.inputs[0])
    dz = mats._math(nt, "DIVIDE", mats._math(nt, "SUBTRACT", sep.outputs["Z"], SURF), 0.0035)
    dx = mats._math(nt, "SUBTRACT", sep.outputs["X"], BOWL[0])
    dy = mats._math(nt, "SUBTRACT", sep.outputs["Y"], BOWL[1])
    rr = mats._math(nt, "POWER", mats._math(nt, "ADD", mats._math(nt, "MULTIPLY", dx, dx), mats._math(nt, "MULTIPLY", dy, dy)), 0.5)
    rim = mats._math(nt, "MULTIPLY", mats._math(nt, "SUBTRACT", rr, 0.075), 22.0, clamp=True)
    col = mats._mix_rgb(nt, "MIX", mats._math(nt, "SUBTRACT", 0.72, mats._math(nt, "MULTIPLY", rim, 0.72)), col, (0.085, 0.23, 0.006))
    nt.links.new(col, b.inputs["Base Color"])
    nt.links.new(mats._math(nt, "ADD", 0.035, mats._math(nt, "MULTIPLY", mats._math(nt, "MULTIPLY", k, rim), 0.3)), b.inputs["Roughness"])
    b.inputs["Specular IOR Level"].default_value = 0.55

    # black raku glaze mended with gold (kintsugi)
    m, nt, out = mats._new("kintsugi")
    b = mats._n(nt, "ShaderNodeBsdfPrincipled")
    nt.links.new(b.outputs[0], out.inputs["Surface"])
    geo = mats._n(nt, "ShaderNodeNewGeometry")
    warp = mats._n(nt, "ShaderNodeVectorMath", operation="ADD")
    nz = mats._n(nt, "ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 26.0
    nt.links.new(geo.outputs["Position"], nz.inputs["Vector"])
    sc = mats._n(nt, "ShaderNodeVectorMath", operation="SCALE")
    nt.links.new(nz.outputs["Color"], sc.inputs[0])
    sc.inputs["Scale"].default_value = 0.055
    nt.links.new(geo.outputs["Position"], warp.inputs[0])
    nt.links.new(sc.outputs[0], warp.inputs[1])
    vor = mats._n(nt, "ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE")
    vor.inputs["Scale"].default_value = 11.0
    nt.links.new(warp.outputs[0], vor.inputs["Vector"])
    seam = mats._math(nt, "LESS_THAN", vor.outputs["Distance"], 0.016)
    glaze = mats._noise(nt, warp.outputs[0], 30.0, 4.0, 0.6)
    base = mats._mix_rgb(nt, "MIX", mats._math(nt, "MULTIPLY", mats._math(nt, "SUBTRACT", glaze, 0.45), 4.0, clamp=True),
                         (0.006, 0.008, 0.02), (0.012, 0.05, 0.10))
    col = mats._mix_rgb(nt, "MIX", seam, base, (1.0, 0.66, 0.22))
    nt.links.new(col, b.inputs["Base Color"])
    nt.links.new(seam, b.inputs["Metallic"])
    nt.links.new(mats._math(nt, "ADD", 0.09, mats._math(nt, "MULTIPLY", seam, 0.16)), b.inputs["Roughness"])
    b.inputs["Coat Weight"].default_value = 0.4

    # wind-bell glass
    m, nt, out = mats._new("furin_glass")
    g = mats._n(nt, "ShaderNodeBsdfPrincipled")
    g.inputs["Base Color"].default_value = (0.55, 0.92, 0.95, 1)
    g.inputs["Transmission Weight"].default_value = 0.96
    g.inputs["Roughness"].default_value = 0.01
    g.inputs["IOR"].default_value = 1.45
    nt.links.new(g.outputs[0], out.inputs["Surface"])

    # steam: soft ribbons whose opacity is written per vertex
    m, nt, out = mats._new("steam")
    at = mats._n(nt, "ShaderNodeAttribute")
    at.attribute_name = "a"
    tr = mats._n(nt, "ShaderNodeBsdfTransparent")
    em = mats._n(nt, "ShaderNodeEmission")
    em.inputs["Color"].default_value = (1.0, 0.93, 0.86, 1)
    em.inputs["Strength"].default_value = 0.62
    mix = mats._n(nt, "ShaderNodeMixShader")
    nt.links.new(at.outputs["Fac"], mix.inputs["Fac"])
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])


# ---------------------------------------------------------------- carpentry
def kumiko(mb, plane, at, u0, u1, v0, v1, a=0.46, w=0.022, mat="wood_hinoki", frame=True):
    """Asanoha lattice (hemp leaf) on a wall. plane 'x' means the wall is at x=at and u runs along y."""
    def P(u, v):
        return (at, u, v) if plane == "x" else (u, at, v)

    h = a * math.sqrt(3) / 2
    seen = set()

    def bar(p, q, ww):
        k = tuple(sorted([(round(p[0], 3), round(p[1], 3)), (round(q[0], 3), round(q[1], 3))]))
        if k in seen:
            return
        seen.add(k)
        p = np.clip(p, [u0, v0], [u1, v1])
        q = np.clip(q, [u0, v0], [u1, v1])
        if np.linalg.norm(np.asarray(q) - p) > 0.02:
            mb.beam(P(*p), P(*q), ww, ww, mat, up=(1, 0, 0) if plane == "x" else (0, 1, 0))

    for j in range(int((v1 - v0) / h) + 2):
        for i in range(-1, int((u1 - u0) / a) + 2):
            x = u0 + i * a + (a / 2 if j % 2 else 0)
            y = v0 + j * h
            for tri in ([(x, y), (x + a, y), (x + a / 2, y + h)], [(x + a, y), (x + 3 * a / 2, y + h), (x + a / 2, y + h)]):
                c = np.mean(tri, axis=0)
                if not (u0 < c[0] < u1 and v0 < c[1] < v1):
                    continue
                for k in range(3):
                    bar(np.array(tri[k]), np.array(tri[(k + 1) % 3]), w)
                    bar(np.array(tri[k]), c, w * 0.6)
    if frame:
        for p, q in (((u0, v0), (u1, v0)), ((u0, v1), (u1, v1)), ((u0, v0), (u0, v1)), ((u1, v0), (u1, v1))):
            mb.beam(P(*p), P(*q), 0.09, 0.09, "wood_dark", up=(1, 0, 0) if plane == "x" else (0, 1, 0))


def flat_flower(mb, c, normal, r, mat, rot=0.0, heart="gold_leaf"):
    n = np.asarray(normal, float)
    n /= np.linalg.norm(n)
    a = np.cross(n, [0, 0, 1.0]) if abs(n[2]) < 0.9 else np.cross(n, [1.0, 0, 0])
    a /= np.linalg.norm(a)
    b = np.cross(n, a)
    for k in range(5):
        th = rot + TAU * k / 5
        u = a * math.cos(th) + b * math.sin(th)
        v = -a * math.sin(th) + b * math.cos(th)
        pts = [c, c + u * r * 0.55 + v * r * 0.42, c + u * r + v * r * 0.18, c + u * r * 0.86, c + u * r - v * r * 0.18,
               c + u * r * 0.55 - v * r * 0.42]
        mb.poly(np.array(pts) + n * 0.002 * (k % 2), mat)
    mb.disc(c + n * 0.006, n, r * 0.22, 8, heart)


def painted_branch(mb, rng, start, end, nrm, thick=0.035, flowers=40, fr=0.075, mats_=("paint_pink", "paint_white")):
    start, end = np.asarray(start, float), np.asarray(end, float)
    nrm = np.asarray(nrm, float)
    d = end - start
    side = np.cross(nrm, d / np.linalg.norm(d))
    pts = [start + d * u + side * math.sin(u * 7.0 + start[0]) * 0.11 * (1 - u * 0.4) for u in np.linspace(0, 1, 12)]
    mb.tube(np.array(pts), np.linspace(thick, thick * 0.25, 12), 6, "wood_dark")
    tips = []
    for u in (0.3, 0.5, 0.68, 0.82):
        i = int(u * 11)
        s = (1 if len(tips) % 2 else -1)
        q = pts[i] + side * s * rng.uniform(0.25, 0.55) + d * rng.uniform(0.05, 0.15)
        mb.tube(np.array([pts[i], (pts[i] + q) / 2 + side * 0.05 * s, q]), [thick * 0.4, thick * 0.25, thick * 0.12], 5, "wood_dark")
        tips.append(q)
    anchors = [pts[i] for i in (4, 6, 8, 9, 11)] + tips
    for i in range(flowers):
        base = anchors[rng.integers(len(anchors))]
        off = rng.normal(0, 0.16, 3)
        off -= nrm * np.dot(off, nrm)
        c = base + off + nrm * (0.012 + 0.002 * (i % 7))
        flat_flower(mb, c, nrm, fr * rng.uniform(0.6, 1.25), mats_[rng.integers(len(mats_))], rng.uniform(0, 6.3))


def seigaiha(mb, u0, u1, v0, rows, r, at_y, nrm_y=-1.0):
    """Blue wave scales, the classic pattern, on a wall facing -Y."""
    for j in range(rows):
        v = v0 + j * r * 0.5
        x = u0 + r + (r if j % 2 else 0)
        while x <= u1 - r + 1e-6:
            for k, (rr, mat) in enumerate(((1.0, "paint_blue"), (0.74, "paint_white"), (0.55, "paint_aqua"), (0.3, "gold_leaf"))):
                ang = np.linspace(0, math.pi, 13)
                pts = np.stack([x + np.cos(ang) * r * rr, np.full(13, at_y + nrm_y * (0.004 * (rows - j) + 0.0008 * k)),
                                v + np.sin(ang) * r * rr], axis=1)
                mb.poly(pts if nrm_y < 0 else pts[::-1], mat)
            x += 2 * r


def screen_panel(rng, w, h, idx):
    """A sliding paper screen, painted: flowering branch above, blue waves below. Origin at its centre bottom."""
    mb = MB()
    mb.box((0, 0, h / 2), (w, 0.04, h), "shoji_glow")
    for sx in (-1, 1):
        mb.box((sx * (w / 2 - 0.045), 0, h / 2), (0.09, 0.09, h), "lacquer_black")
    for z, t in ((0.05, 0.1), (h - 0.05, 0.1), (1.12, 0.05)):
        mb.box((0, 0, z), (w, 0.085, t), "lacquer_black")
    for k in (1, 2, 3):
        mb.box((-w / 2 + w * k / 4, 0, (h + 1.12) / 2), (0.018, 0.05, h - 1.12), "wood_dark")
    for k in (1, 2, 3, 4, 5):
        mb.box((0, 0, 1.12 + (h - 1.12) * k / 6), (w, 0.05, 0.018), "wood_dark")
    seigaiha(mb, -w / 2 + 0.07, w / 2 - 0.07, 0.12, 4, 0.2, -0.04)
    mirror = 1 if idx < 2 else -1
    y = -0.05
    painted_branch(mb, rng, (mirror * -w * 0.46, y, 1.5 + 0.5 * (idx % 2)), (mirror * w * 0.34, y, h - 0.55 - 0.4 * (idx % 2)),
                   (0, -1, 0), thick=0.05, flowers=52, fr=0.095)
    for sx in (-1, 1):
        mb.disc((mirror * w * 0.34 + sx * 0.001, -0.06, 1.55), (0, -1, 0), 0.07, 14, "gold")
    return mb


def byobu(mb, rng, origin, heading, panels=6, w=0.95, h=1.9, art="pine"):
    """Folding gold screen."""
    p = np.array(origin, float)
    base_ang = heading
    for i in range(panels):
        ang = base_ang + (0.5 if i % 2 else -0.5)
        d = np.array([math.cos(ang), math.sin(ang), 0])
        n = np.array([d[1], -d[0], 0])          # faces "right" of travel
        q = p + d * w
        mid = (p + q) / 2 + [0, 0, h / 2 + 0.08]
        mb.beam(p + [0, 0, h / 2 + 0.08], q + [0, 0, h / 2 + 0.08], 0.035, h, "gold_leaf")
        for z in (0.08, h + 0.08):
            mb.beam(p + [0, 0, z], q + [0, 0, z], 0.06, 0.05, "lacquer_black")
        for e in (p, q):
            mb.beam(e + [0, 0, 0.0], e + [0, 0, h + 0.11], 0.05, 0.05, "lacquer_black")
        face = mid + n * 0.026
        if art in ("pine", "sakura"):
            blossom = art == "sakura"
            painted_branch(mb, rng, face - d * w * 0.42 - [0, 0, 0.25], face + d * w * 0.36 + [0, 0, 0.45], n,
                           0.035 if blossom else 0.04, 46 if blossom else 40, 0.048 if blossom else 0.052,
                           ("paint_white", "paint_pink", "paint_white") if blossom else ("paint_green", "paint_green", "paint_aqua"))
            if i == 2:
                mb.disc(face + [0, 0, 0.55] - n * 0.004, n, 0.27, 28, "paint_red")
        else:
            painted_branch(mb, rng, face - d * w * 0.4 + [0, 0, 0.6], face + d * w * 0.25 - [0, 0, 0.35], n, 0.028, 34,
                           0.055, ("paint_violet", "paint_white", "paint_violet"))
        for k in range(5):
            u = (k + 0.5) / 5
            for r, mm in ((0.11, "paint_blue"), (0.075, "paint_white"), (0.05, "paint_aqua")):
                ang_ = np.linspace(0, math.pi, 10)
                c = p + d * (w * u) + [0, 0, 0.2]
                pts = c[None, :] + d[None, :] * (np.cos(ang_) * r)[:, None] + np.array([0, 0, 1.0]) * (np.sin(ang_) * r)[:, None]
                mb.poly(pts + n * (0.027 + 0.002 * (0.11 - r) * 40), mm)
        p = q


def cushion(mb, c, s, h, mat, rot=0.0):
    n = 14
    u = np.linspace(-1, 1, n)
    U, V = np.meshgrid(u, u, indexing="ij")
    puff = (1 - np.abs(U) ** 6) * (1 - np.abs(V) ** 6)
    dimple = 0.35 * np.exp(-(U ** 2 + V ** 2) * 14)
    sub = MB()
    for sgn in (1, -1):
        P = np.stack([U * s / 2, V * s / 2, h / 2 + sgn * (0.012 + h / 2 * puff - (h * dimple if sgn > 0 else 0))], axis=-1)
        sub.grid(P, mat, smooth=True, flip=sgn < 0)
    for sx in (-1, 1):
        for sy in (-1, 1):
            sub.sphere((sx * s / 2, sy * s / 2, h / 2), 0.028, 8, 6, "gold_soft")
    sub.sphere((0, 0, h * 0.74), 0.022, 8, 6, "gold_soft")
    mb.merge(sub, loc=c, rot=rot)


# ---------------------------------------------------------------- the house
def shell(rng):
    mb = MB()
    top = MB()
    w_room = 2 * HW
    # floor of tatami
    step = 0.955
    nx, ny = int(w_room / (2 * step)) + 1, int((Y1 - Y0) / (2 * step)) + 1
    for i in range(nx):
        for j in range(ny):
            x0, y0 = -HW + i * 2 * step, Y0 + j * 2 * step
            flip = (i + j) % 2
            for k in range(2):
                cx = x0 + (step * (k + 0.5) if flip else step)
                cy = y0 + (step if flip else step * (k + 0.5))
                sx, sy = (step, 2 * step) if flip else (2 * step, step)
                if cx > HW or cy > Y1:
                    continue
                sx, sy = min(sx, (HW - cx) * 2), min(sy, (Y1 - cy) * 2)
                if cx > G.X0 and cy + sy / 2 > G.PY0:
                    sy2 = G.PY0 - (cy - sy / 2)
                    if sy2 < 0.12:
                        continue
                    cy, sy = cy - sy / 2 + sy2 / 2, sy2
                mb.box((cx, cy, FL - 0.03), (sx - 0.008, sy - 0.008, 0.06), "tatami_b" if flip else "tatami_a")
                for s in (-1, 1):
                    if flip:
                        mb.box((cx + s * (sx / 2 - 0.028), cy, FL + 0.001), (0.05, sy - 0.01, 0.004), "heri")
                    else:
                        mb.box((cx, cy + s * (sy / 2 - 0.028), FL + 0.001), (sx - 0.01, 0.05, 0.004), "heri")
    mb.box((0, (Y0 + Y1) / 2, FL - 0.2), (w_room, Y1 - Y0, 0.28), "wood_dark")
    # engawa verandas
    for y in np.arange(Y0 - 2.4, Y0, 0.3):
        mb.box((0, y + 0.14, FL - 0.07), (w_room + 4.6, 0.28, 0.1), "wood_mid")
    for y in np.arange(Y1, Y1 + 2.4, 0.3):
        mb.box(((-HW - 2.3 + G.X0) / 2, y + 0.14, FL - 0.07), (G.X0 + HW + 2.3, 0.28, 0.1), "wood_mid")
    for x in np.arange(HW, HW + 2.3, 0.3):
        mb.box((-(x + 0.14), (Y0 + Y1) / 2, FL - 0.07), (0.28, Y1 - Y0, 0.1), "wood_mid")
    for x in np.arange(-HW - 2.2, HW + 2.3, 2.2):
        for y in (Y0 - 2.2,):
            mb.box((x, y, FL - 0.7), (0.26, 0.26, 1.2), "wood_dark")
    for s in (-1, 1):
        for x0, x1 in ((5.4, HW + 2.2),):
            y = Y0 - 2.3
            for x in np.arange(x0, x1 + 0.01, 0.85):
                mb.box((s * x, y, FL + 0.5), (0.1, 0.1, 1.0), "lacquer")
                mb.sphere((s * x, y, FL + 1.06), 0.08, 8, 6, "gold")
            for z in (0.45, 0.9):
                mb.box((s * (x0 + x1) / 2, y, FL + z), (x1 - x0, 0.07, 0.08), "lacquer")
    # posts and beams
    post_xy = [(x, y) for x in (-HW, -5.2, 5.2, HW) for y in (Y0, Y1)] + [(x, y) for x in (-HW, HW) for y in np.arange(Y0 + 4, Y1 - 1, 4.0)]
    for x, y in post_xy:
        mb.box((x, y, (FL + CEIL) / 2), (0.3, 0.3, CEIL - FL), "wood_dark")
        mb.box((x, y, FL + 0.08), (0.4, 0.4, 0.16), "stone_plain")
    for y in (Y0, Y1):
        mb.box((0, y, 6.32), (w_room + 0.3, 0.26, 0.26), "wood_dark")
        mb.box((0, y, CEIL + 0.14), (w_room + 0.6, 0.34, 0.32), "wood_dark")
    for x in (-HW, HW):
        mb.box((x, (Y0 + Y1) / 2, 6.32), (0.24, Y1 - Y0, 0.24), "wood_dark")
        mb.box((x, (Y0 + Y1) / 2, CEIL + 0.14), (0.34, Y1 - Y0, 0.32), "wood_dark")
    # transom lattice above both end openings
    for y in (Y0, Y1):
        for x0, x1 in ((-5.05, -0.1), (0.1, 5.05), (-HW + 0.2, -5.35), (5.35, HW - 0.2)):
            kumiko(mb, "y", y, x0, x1, 6.48, CEIL, a=0.42, w=0.024)
    # fixed screens at the south end only
    for y, sgn in ((Y0, -1),):
        for s in (-1, 1):
            xc = s * (HW + 5.2) / 2
            mb.box((xc, y + 0.1 * sgn * -1, (FL + 6.2) / 2), (HW - 5.2 - 0.3, 0.05, 6.2 - FL), "shoji")
            kumiko(mb, "y", y, s * 5.4 if s > 0 else -HW + 0.2, HW - 0.2 if s > 0 else -5.4, FL + 0.9, 6.15, a=0.62, w=0.02,
                   mat="wood_dark")
            mb.box((xc, y, FL + 0.45), (HW - 5.2 - 0.3, 0.1, 0.9), "wood_cherry")
    # the east side and the north end stand open to the canal; the shoji are stacked aside
    G.open_side(mb, rng)
    # west wall: round window, tokonoma, lattice
    cy_, cz_, rr = 166.0, 4.55, 1.55
    ang = np.linspace(0, TAU, 73)
    inner = np.stack([np.full(73, -HW), cy_ + np.cos(ang) * rr, cz_ + np.sin(ang) * rr], axis=1)
    k = 1.0 / np.maximum(np.abs(np.cos(ang)) / 4.0, np.maximum(np.sin(ang) / (6.2 - cz_), -np.sin(ang) / (cz_ - FL)))
    outer = np.stack([np.full(73, -HW), cy_ + np.cos(ang) * k, cz_ + np.sin(ang) * k], axis=1)
    mb.grid(np.stack([inner, outer], axis=1), "plaster_ochre", smooth=False)
    mb.tube(inner + [0.07, 0, 0], 0.11, 10, "wood_cherry", cap=False, up=(1, 0, 0))
    for off in (-0.7, -0.45, 0.9):
        half = math.sqrt(rr * rr - off * off)
        mb.box((-HW + 0.02, cy_ + off, cz_), (0.05, 0.05, 2 * half), "bamboo_pale")
    for off in (0.55, -0.85):
        half = math.sqrt(rr * rr - off * off)
        mb.box((-HW + 0.02, cy_, cz_ + off), (0.05, 2 * half, 0.05), "bamboo_pale")
    for a_, b_ in ((170.0, 172.0),):
        mb.box((-HW, (a_ + b_) / 2, (FL + 6.2) / 2), (0.1, b_ - a_, 6.2 - FL), "plaster_ochre")
    kumiko(mb, "x", -HW, Y0 + 0.2, Y0 + 2.0, FL + 0.9, 6.2, a=0.55, w=0.024)
    mb.box((-HW, Y0 + 1.1, FL + 0.45), (0.1, 1.9, 0.9), "wood_cherry")
    # tokonoma alcove
    tx0, ty0, ty1 = -HW, 172.2, 178.6
    mb.box((tx0 + 0.65, (ty0 + ty1) / 2, FL + 0.09), (1.3, ty1 - ty0, 0.18), "wood_cherry")
    mb.box((tx0 - 0.02, (ty0 + ty1) / 2, (FL + 6.2) / 2), (0.1, ty1 - ty0, 6.2 - FL), "plaster_indigo")
    mb.tube([(tx0 + 1.3, ty1, FL), (tx0 + 1.26, ty1 + 0.04, 4.3), (tx0 + 1.32, ty1, 6.3)], [0.17, 0.14, 0.15], 10, "bark_small")
    sx, sy_c = tx0 + 0.09, 175.0
    mb.box((sx, sy_c, 4.62), (0.02, 1.55, 3.0), "silk")
    mb.box((sx + 0.014, sy_c, 4.62), (0.012, 1.26, 2.38), "washi")
    for z in (3.12, 6.12):
        mb.tube([(sx + 0.02, sy_c - 0.86, z), (sx + 0.02, sy_c + 0.86, z)], 0.045, 8, "lacquer_black")
    mb.box((sx + 0.02, sy_c, 5.93), (0.012, 1.3, 0.16), "gold_leaf")
    mb.box((sx + 0.02, sy_c, 3.31), (0.012, 1.3, 0.16), "gold_leaf")
    ink = A.text_mb("一期一会", 0.46, "ink", "YujiSyuku-Regular.ttf", 0.004, True, spacing=1.06)
    mb.merge(ink, loc=(sx + 0.032, sy_c, 4.62), rot=math.pi / 2)
    mb.merge(MB().box((0, 0, 0), (0.13, 0.008, 0.13), "lacquer"), loc=(sx + 0.026, sy_c - 0.36, 3.62), rot=math.pi / 2)
    mb.box((-HW, 179.3, (FL + 6.2) / 2), (0.1, 1.4, 6.2 - FL), "plaster_ochre")
    kumiko(mb, "x", -HW, 180.1, Y1 - 0.2, FL + 0.9, 6.2, a=0.55, w=0.024)
    mb.box((-HW, (180.1 + Y1) / 2, FL + 0.45), (0.1, Y1 - 180.1, 0.9), "wood_cherry")
    # ceiling: coffers, each painted with a flower
    cols = ("paint_red", "paint_blue", "paint_green", "paint_violet", "paint_orange", "paint_aqua")
    flw = ("paint_white", "paint_pink", "paint_orange", "paint_aqua", "paint_white")
    cw = 1.2
    xs = np.arange(-HW, HW - 0.01, cw)
    yss = np.arange(Y0, Y1 - 0.01, cw)
    for i, x in enumerate(xs):
        for j, y in enumerate(yss):
            c = np.array([x + cw / 2, y + cw / 2, CEIL + 0.06])
            bg = cols[(i * 5 + j * 3 + (i * j) % 4) % len(cols)]
            top.box(c + [0, 0, 0.03], (cw - 0.02, cw - 0.02, 0.04), bg)
            mm = flw[(i + 2 * j) % len(flw)]
            flat_flower(top, c, (0, 0, -1), 0.43, mm, rot=rng.uniform(0, 6.3))
            flat_flower(top, c - [0, 0, 0.005], (0, 0, -1), 0.2, cols[(i + j) % len(cols)], rot=rng.uniform(0, 6.3))
    for x in list(xs) + [HW]:
        mb.box((x, (Y0 + Y1) / 2, CEIL), (0.09, Y1 - Y0, 0.14), "lacquer_black")
    for y in list(yss) + [Y1]:
        mb.box((0, y, CEIL - 0.004), (w_room, 0.09, 0.14), "lacquer_black")
    top.box((0, (Y0 + Y1) / 2, CEIL + 0.16), (w_room + 0.4, Y1 - Y0 + 0.4, 0.06), "wood_dark")
    for x in (-4.5, 4.5):
        mb.box((x, (Y0 + Y1) / 2, CEIL - 0.2), (0.3, Y1 - Y0, 0.3), "wood_dark")
    # noren over the north opening, the camera passes well below
    for k in range(10):
        x = -5.0 + k * 1.0 + 0.5
        mb.box((x, Y1 - 0.02, 5.98), (0.96, 0.025, 0.55), "fabric_indigo")
        mb.disc((x, Y1 - 0.04, 5.96), (0, -1, 0), 0.19, 20, "fabric_white")
        flat_flower(mb, np.array([x, Y1 - 0.045, 5.96]), (0, -1, 0), 0.15, "paint_pink", rot=math.pi / 2)
    # folding screens in the far corners
    byobu(mb, rng, (-HW + 0.55, 179.6, FL), 0.42, panels=4, art="pine")
    # outside: eave lanterns, entrance sign
    for x in (-8.2, -6.6, 6.6, 8.2):
        A.chochin(mb, (x, Y0 - 1.9, 6.1), 0.38, 0.95, "lantern_red", True, text="茶")
        mb.beam((x, Y0 - 1.9, 6.6), (x, Y0 - 1.9, CEIL + 0.2), 0.03, 0.03, "lacquer_black")
    A.signboard(mb, "花筏", (0, Y0 - 0.3, 7.05), size=0.62, vertical=False, board="lacquer_black", ink="gold")
    # roof
    R.irimoya(top, HW + 3.0, (Y1 - Y0) / 2 + 2.9, 5.6, loc=(0, (Y0 + Y1) / 2, CEIL + 0.35), tile="tile_teal", sp=0.5,
              detail=2, wall="plaster_white", overhang=1.3)
    return mb, top


# ---------------------------------------------------------------- the table
def table_things(mb, rng):
    cx, cy = 0.78, 171.55
    mb.box((cx, cy, TOP - 0.035), (1.85, 1.12, 0.07), "wood_cherry")
    mb.box((cx, cy, TOP - 0.11), (1.6, 0.9, 0.08), "lacquer_black")
    for sx in (-1, 1):
        for sy in (-1, 1):
            mb.box((cx + sx * 0.76, cy + sy * 0.42, (FL + TOP - 0.07) / 2), (0.12, 0.12, TOP - 0.07 - FL), "lacquer_black")
            mb.box((cx + sx * 0.88, cy + sy * 0.515, TOP + 0.001), (0.1, 0.1, 0.006), "gold")
    # the bowl
    bx, by = BOWL
    mb.lathe([(0.001, 0.0), (0.066, 0.0), (0.069, 0.014), (0.118, 0.022), (0.146, 0.062), (0.153, 0.102), (0.154, 0.134),
              (0.149, 0.141), (0.140, 0.138), (0.136, 0.115), (0.128, 0.092), (0.10, 0.05), (0.05, 0.032), (0.001, 0.03)],
             96, "kintsugi", c=(bx, by, TOP))
    mb.torus((bx, by, TOP + 0.1385), 0.1445, 0.0035, 96, 6, "gold")
    # whisk
    wx, wy = 0.93, 171.24
    mb.lathe([(0.001, 0.0), (0.032, 0.0), (0.033, 0.07), (0.028, 0.075)], 16, "bamboo_pale", c=(wx, wy, TOP))
    mb.torus((wx, wy, TOP + 0.074), 0.03, 0.005, 20, 6, "ink")
    for i in range(64):
        a = TAU * i / 64
        inner = i % 2
        r0, r1 = 0.026, 0.028 if inner else 0.062
        pts = [(wx + math.cos(a) * r0, wy + math.sin(a) * r0, TOP + 0.075),
               (wx + math.cos(a) * r1 * 1.1, wy + math.sin(a) * r1 * 1.1, TOP + 0.125),
               (wx + math.cos(a) * r1, wy + math.sin(a) * r1, TOP + 0.165),
               (wx + math.cos(a) * r1 * 0.55, wy + math.sin(a) * r1 * 0.55, TOP + 0.182)]
        mb.tube(pts, 0.0016, 3, "bamboo_pale", cap=False)
    # scoop
    mb.tube([(0.86, 171.08, TOP + 0.008), (1.08, 171.13, TOP + 0.008), (1.16, 171.15, TOP + 0.022), (1.19, 171.157, TOP + 0.04)],
            [0.009, 0.01, 0.01, 0.005], 6, "bamboo_pale")
    # tea caddy with gold blossoms
    nx_, ny_ = 1.16, 171.72
    mb.lathe([(0.001, 0), (0.07, 0), (0.082, 0.02), (0.082, 0.11), (0.078, 0.114), (0.083, 0.118), (0.083, 0.15),
              (0.066, 0.17), (0.001, 0.172)], 40, "lacquer_black", c=(nx_, ny_, TOP))
    for i in range(14):
        a = TAU * i / 14 + 0.2 * (i % 2)
        flat_flower(mb, np.array([nx_ + math.cos(a) * 0.0835, ny_ + math.sin(a) * 0.0835, TOP + 0.04 + 0.05 * (i % 2)]),
                    (math.cos(a), math.sin(a), 0), 0.017, "gold_leaf", heart="paint_red")
    # sweets on black lacquer
    px, py = 0.17, 171.82
    mb.box((px, py, TOP + 0.009), (0.36, 0.24, 0.016), "lacquer_black")
    mb.box((px, py, TOP + 0.02), (0.3, 0.19, 0.004), "fabric_white", rot=0.12)
    for i, (mat, heart) in enumerate((("sweet_pink", "sweet_yellow"), ("sweet_white", "sweet_pink"), ("sweet_green", "sweet_white"))):
        c = np.array([px - 0.095 + i * 0.095, py + (0.02 if i == 1 else -0.015), TOP + 0.022])
        th = np.linspace(0, TAU, 61)
        lob = 0.8 + 0.2 * np.abs(np.cos(th * 2.5)) ** 0.5
        rings = []
        for rr, z in ((0.55, 0.0), (0.98, 0.012), (1.0, 0.026), (0.82, 0.042), (0.45, 0.05), (0.06, 0.046)):
            rings.append(np.stack([c[0] + np.cos(th) * lob * rr * 0.043, c[1] + np.sin(th) * lob * rr * 0.043,
                                   np.full(61, c[2] + z)], axis=1))
        mb.grid(np.stack(rings, axis=1), mat, smooth=True, flip=True)
        mb.sphere(c + [0, 0, 0.05], 0.008, 8, 6, heart)
    G.table_flowers(mb, rng)
    # cushions
    cushion(mb, (-1.25, 171.5, FL), 0.95, 0.15, "fabric_indigo", 0.08)
    cushion(mb, (-1.75, 172.9, FL), 0.95, 0.15, "fabric_red", -0.05)
    cushion(mb, (2.85, 171.4, FL), 0.95, 0.15, "fabric_jade", 0.12)
    # brazier and iron kettle
    kx, ky = 2.35, 172.75
    mb.lathe([(0.001, 0), (0.24, 0), (0.33, 0.08), (0.35, 0.3), (0.3, 0.34), (0.26, 0.31), (0.001, 0.3)], 40, "bronze", c=(kx, ky, FL))
    for i in range(14):
        a = rng.uniform(0, TAU)
        r = rng.uniform(0, 0.19)
        mb.box((kx + math.cos(a) * r, ky + math.sin(a) * r, FL + 0.32), (0.07, 0.05, 0.05), "coal", rot=a)
    mb.lathe([(0.001, 0.37), (0.17, 0.37), (0.25, 0.45), (0.265, 0.55), (0.22, 0.64), (0.13, 0.68), (0.001, 0.685)], 48, "iron", c=(kx, ky, FL))
    mb.lathe([(0.11, 0.68), (0.11, 0.705), (0.03, 0.72), (0.025, 0.75), (0.035, 0.775), (0.001, 0.78)], 24, "iron", c=(kx, ky, FL))
    mb.tube([(kx - 0.22, ky, FL + 0.6), (kx - 0.33, ky, FL + 0.66), (kx - 0.37, ky, FL + 0.72)], [0.045, 0.028, 0.02], 8, "iron")
    ang = np.linspace(0, math.pi, 17)
    mb.tube(np.stack([kx + np.cos(ang) * 0.21, np.full(17, ky), FL + 0.62 + np.sin(ang) * 0.3], axis=1), 0.013, 8, "iron")
    for i in range(40):
        a = TAU * i / 40
        for z, r in ((0.5, 0.262), (0.56, 0.263)):
            mb.sphere((kx + math.cos(a) * r, ky + math.sin(a) * r, FL + z + 0.008 * (i % 2)), 0.008, 6, 4, "iron")


def wagasa(mb, c, r, mat, tilt, heading):
    """An open paper umbrella standing on the floor, seen as a disc of colour."""
    sub = MB()
    n = 32
    a = TAU * np.arange(n + 1) / n
    rim = np.stack([np.cos(a) * r, np.sin(a) * r, np.zeros(n + 1)], axis=1)
    apex = np.array([0, 0, r * 0.36])
    mid = rim * 0.62 + [0, 0, r * 0.19]
    for i in range(n):
        sub.poly([rim[i], rim[i + 1], mid[i + 1], mid[i]], mat)
        sub.poly([mid[i], mid[i + 1], apex], "paint_white" if mat != "paint_white" else "paint_red")
        if i % 2 == 0:
            sub.tube([apex + [0, 0, 0.012], mid[i] + [0, 0, 0.012], rim[i] + [0, 0, 0.012]], 0.008, 4, "bamboo_pale", cap=False)
            sub.tube([(0, 0, -r * 0.15), mid[i] * [1, 1, 0.5]], 0.006, 4, "bamboo_pale", cap=False)
    sub.tube([(0, 0, -r * 0.95), (0, 0, r * 0.45)], 0.022, 8, "wood_dark")
    ct, st = math.cos(tilt), math.sin(tilt)
    Rt = np.array([[1, 0, 0], [0, ct, -st], [0, st, ct]])
    ch, sh = math.cos(heading), math.sin(heading)
    Rh = np.array([[ch, -sh, 0], [sh, ch, 0], [0, 0, 1]])
    mb.merge(sub, loc=c, rot=Rh @ Rt)


def koto(mb, c, heading):
    sub = MB()
    u = np.linspace(-1, 1, 24)
    for sgn in (1, -1):
        v = np.linspace(-1, 1, 9)
        U, V = np.meshgrid(u, v, indexing="ij")
        Z = 0.34 + 0.05 * (1 - V ** 2) - 0.03 * U ** 2 if sgn > 0 else np.full(U.shape, 0.25) - 0.03 * U ** 2
        sub.grid(np.stack([U * 0.95, V * 0.16, Z], axis=-1), "wood_cherry", flip=sgn < 0)
    for x in (-0.95, 0.95):
        sub.box((x, 0, 0.29), (0.06, 0.34, 0.12), "lacquer_black")
        sub.box((x * 0.86, 0, 0.12), (0.08, 0.3, 0.24), "lacquer_black")
    for k in range(13):
        y = -0.135 + 0.0225 * k
        sub.tube([(-0.93, y, 0.40), (0.93, y, 0.40)], 0.0024, 3, "paint_white", cap=False)
        bx = -0.55 + 0.085 * k
        sub.lathe([(0.02, 0.36), (0.005, 0.41)], 6, "gold_soft", c=(bx, y, 0))
    mb.merge(sub, loc=c, rot=heading)


def tansu(mb, c, heading):
    sub = MB()
    sub.box((0, 0, 0.55), (1.9, 0.55, 1.1), "wood_cherry")
    for i, (x, z, w, h) in enumerate(((-0.47, 0.86, 0.86, 0.36), (0.47, 0.86, 0.86, 0.36), (0, 0.5, 1.8, 0.28),
                                     (-0.47, 0.18, 0.86, 0.3), (0.47, 0.18, 0.86, 0.3))):
        sub.box((x, -0.285, z), (w, 0.025, h), "wood_mid")
        sub.torus((x, -0.31, z), 0.05, 0.01, 16, 6, "iron", rot=rotx90())
        for sx in (-1, 1):
            for sz in (-1, 1):
                sub.box((x + sx * (w / 2 - 0.05), -0.302, z + sz * (h / 2 - 0.04)), (0.09, 0.012, 0.07), "iron")
    mb.merge(sub, loc=c, rot=heading)


def rotx90():
    return np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)


def furnish(mb, rng):
    wagasa(mb, (-7.4, 169.3, FL + 0.95), 1.15, "paint_red", 1.15, -1.35)
    wagasa(mb, (-7.8, 171.3, FL + 0.62), 0.8, "paint_violet", 1.3, -1.7)
    wagasa(mb, (7.3, 172.6, FL + 0.9), 1.1, "paint_aqua", 1.2, 1.5)
    wagasa(mb, (7.7, 170.4, FL + 0.6), 0.75, "paint_orange", 1.3, 1.2)
    koto(mb, (-6.7, 170.4, FL), 0.62)
    cushion(mb, (-4.3, 172.3, FL), 0.95, 0.15, "fabric_red", 0.62)
    tansu(mb, (8.3, 165.6, FL), -math.pi / 2)
    for k, (x, y) in enumerate(((3.9, 167.2), (5.0, 168.6))):
        mb.box((x, y, FL + 0.2), (0.9, 0.62, 0.05), "lacquer_black")
        for sx in (-0.36, 0.36):
            mb.box((x + sx, y, FL + 0.09), (0.08, 0.55, 0.18), "lacquer_black")
        cushion(mb, (x - 0.05, y - 0.85, FL), 0.9, 0.14, ("fabric_yellow", "fabric_indigo", "fabric_jade", "fabric_red")[k], 0.3 * k)
        mb.lathe([(0.001, 0), (0.06, 0), (0.09, 0.06), (0.095, 0.1), (0.085, 0.1), (0.001, 0.05)], 24, "tile_teal", c=(x - 0.15, y, FL + 0.225))
        for i, m in enumerate(("sweet_pink", "sweet_white", "sweet_green")):
            mb.sphere((x + 0.2, y, FL + 0.26 + i * 0.062), 0.035, 12, 8, m)
        mb.tube([(x + 0.2, y, FL + 0.22), (x + 0.2, y, FL + 0.44)], 0.006, 5, "bamboo_pale")
    # clusters of paper lanterns hung from the beams, the middle aisle stays clear
    mats_ = ("lantern_red", "lantern_white", "lantern_red", "lantern_sky")
    for x in (-6.6, -4.5, 4.5, 6.6):
        for j, y in enumerate(np.arange(Y0 + 2.6, Y1 - 1.0, 3.4)):
            if x > 0 and y > 171.0:
                continue
            drop = 0.55 + 0.45 * ((j + int(abs(x))) % 3)
            z = CEIL - 0.1 - drop
            mb.beam((x, y, CEIL), (x, y, z + 0.3), 0.012, 0.012, "lacquer_black")
            A.chochin(mb, (x, y, z), 0.24, 0.55 + 0.1 * (j % 2), mats_[(j + int(x > 0)) % 4], True)


def append(path, keep=None):
    with bpy.data.libraries.load(str(path)) as (src, dst):
        dst.objects = [n for n in src.objects if keep is None or n in keep]
    return [o for o in dst.objects if o and o.type == "MESH"]


def place(coll, objs, pos, scale=1.0, rz=0.0):
    """Move a group of appended objects so their shared footprint centre sits at pos."""
    for o in objs:
        coll.objects.link(o)
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    mn = [min(p[i] for p in pts) for i in range(3)]
    mx = [max(p[i] for p in pts) for i in range(3)]
    c = Vector(((mn[0] + mx[0]) / 2, (mn[1] + mx[1]) / 2, mn[2]))
    M = Matrix.Translation(Vector(pos)) @ Matrix.Rotation(rz, 4, "Z") @ Matrix.Scale(scale, 4) @ Matrix.Translation(-c)
    for o in objs:
        o.parent = None
        o.matrix_world = M @ o.matrix_world


def dup(objs):
    out = []
    for o in objs:
        n = o.copy()
        out.append(n)
    return out


def assets(coll, rng):
    P = C.ASSETS / "ph" / "models"
    tea = P / "tea_set_01" / "tea_set_01.blend"
    pot = append(tea, {"tea_set_01_teapot_01", "tea_set_01_teapot_01_lid"})
    place(coll, pot, (1.42, 171.3, TOP), 1.15, 2.2)
    cup = append(tea, {"tea_set_01_cup_small_01"})
    place(coll, cup, (0.12, 171.14, TOP), 1.0, 0.7)
    cup2 = append(tea, {"tea_set_01_cup_small_02"})
    place(coll, cup2, (1.55, 171.85, TOP), 1.0, -1.9)
    lant = append(P / "wooden_lantern_01" / "wooden_lantern_01.blend")
    spots = [(-4.4, 168.0), (-6.0, 176.5), (-5.6, 181.0), (6.8, 164.0), (-6.6, 162.4)]
    for i, (x, y) in enumerate(spots):
        objs = lant if i == 0 else dup(lant)
        place(coll, objs, (x, y, FL), 2.6, rng.uniform(-0.6, 0.6))
    vase = append(P / "antique_ceramic_vase_01" / "antique_ceramic_vase_01.blend")
    place(coll, vase, (-HW + 0.75, 177.2, FL + 0.18), 2.2, 0.4)
    mb = MB()
    base = np.array([-HW + 0.75, 177.2, FL + 1.05])
    tips = []
    for d in ((0.5, -1.0, 1.25), (0.25, 0.35, 1.5), (0.75, -0.45, 0.55)):
        d = np.array(d, float)
        pts = [base + d * u + [0, 0, 0.18 * math.sin(u * 3)] for u in np.linspace(0, 1, 8)]
        mb.tube(np.array(pts), np.linspace(0.035, 0.008, 8), 6, "bark_small")
        tips += pts[2:]
    cts = np.array([tips[rng.integers(len(tips))] + rng.normal(0, 0.09, 3) for _ in range(110)])
    N.add_flowers(mb, cts, np.array([rng.normal(0, 1, 3) + [1.0, -0.2, 0.3] for _ in cts]), 0.062, "petal", rng, cup=0.4, shape=N.PETAL_ROUND)
    mb.to_object("ikebana", coll)


def lights(coll):
    for i, (x, y, e, col) in enumerate(((-3.5, 166.0, 90.0, (0.90, 0.94, 1.0)), (3.0, 177.0, 60.0, (0.92, 0.95, 1.0)))):
        l = bpy.data.lights.new(f"tea_fill{i}", "AREA")
        l.shape = "DISK"
        l.size = 5.0
        l.energy = e
        l.color = col
        ob = bpy.data.objects.new(f"tea_fill{i}", l)
        coll.objects.link(ob)
        ob.location = (x, y, CEIL - 0.45)
        ob.visible_camera = False
        ob.visible_glossy = False
    # a warm key on the table from the sunlit side
    l = bpy.data.lights.new("table_key", "AREA")
    l.size = 0.7
    l.energy = 12.0
    l.color = (1.0, 0.93, 0.82)
    ob = bpy.data.objects.new("table_key", l)
    coll.objects.link(ob)
    d = Vector((-1.0, 0.25, -0.62)).normalized()
    ob.location = Vector((BOWL[0], BOWL[1], TOP + 0.1)) - d * 2.1
    ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    ob.visible_camera = False


def rim_light(coll):
    l = bpy.data.lights.new("table_rim", "AREA")
    l.size = 0.5
    l.energy = 9.0
    l.color = (1.0, 0.90, 0.74)
    ob = bpy.data.objects.new("table_rim", l)
    coll.objects.link(ob)
    d = Vector((-0.8, -0.55, -0.34)).normalized()
    ob.location = Vector((BOWL[0], BOWL[1], TOP + 0.08)) - d * 2.4
    ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    ob.visible_camera = False


# ---------------------------------------------------------------- living things
SCREEN_X = [(-3.75, -6.35), (-1.25, -6.3), (1.25, 6.3), (3.75, 6.35)]


STEAM_N, STEAM_U, STEAM_V = 9, 9, 56


def steam(t, wt):
    """Rising wisps: each ribbon curls more and thins out as it climbs."""
    ob = bpy.data.objects["tea_steam"]
    cam = np.load(C.CACHE / "camera.npz") if "cam" not in _STEAM else None
    if cam is not None:
        _STEAM["cam"] = (cam["fwd"], cam["up"], len(cam["times"]))
    fwd, up, n = _STEAM["cam"]
    i = int(round(t * C.FPS * 4)) % n
    right = np.cross(fwd[i], up[i])
    right = np.array([right[0], right[1], 0.0])
    right /= np.linalg.norm(right) + 1e-9
    u = np.linspace(-1, 1, STEAM_U)[:, None]
    v = np.linspace(0, 1, STEAM_V)[None, :]
    co, al = [], []
    for k in range(STEAM_N):
        ph = k * 2.399
        r0 = 0.018 + 0.055 * ((k * 0.618) % 1.0)
        rise = v - wt * 0.11
        x = r0 * math.cos(ph) + v * (0.050 * np.sin(9 * rise + ph) + 0.022 * np.sin(23 * rise + 2 * ph))
        y = r0 * math.sin(ph) + v * (0.040 * np.sin(8 * rise + ph * 1.7) + 0.020 * np.sin(19 * rise + ph))
        z = v * (0.30 + 0.20 * ((k * 0.37) % 1.0))
        half = 0.007 + 0.030 * v + 0.010 * v * np.sin(14 * rise + ph)
        P = np.stack([x + u * half * right[0], y + u * half * right[1], z + 0.004 * np.sin(u * 3 + 11 * rise)], axis=-1)
        breaks = np.clip(0.55 + 0.45 * np.sin(12 * rise + ph * 3) + 0.25 * np.sin(31 * rise + u * 2.0 + ph), 0, 1)
        a = 0.17 * (1 - u ** 2) ** 1.6 * np.clip(v / 0.10, 0, 1) * (1 - v) ** 1.3 * breaks
        co.append(P.reshape(-1, 3))
        al.append(a.reshape(-1))
    me = ob.data
    me.vertices.foreach_set("co", np.concatenate(co).astype(np.float32).ravel())
    me.attributes["a"].data.foreach_set("value", np.concatenate(al).astype(np.float32))
    me.update()


_STEAM: dict = {}


def movers(coll, rng):
    for i, (x, _) in enumerate(SCREEN_X):
        mb = screen_panel(rng, 2.52, 4.0, i)
        ob = mb.to_object(f"tea_screen{i}", coll)
        ob.location = (x, Y0 - 0.02 - 0.085 * (i in (1, 2)), FL)
    # matcha surface as rings, so ripples can be written into it
    nr, ns = 110, 160
    rad = 0.1345 * (np.arange(1, nr + 1) / nr)
    th = TAU * np.arange(ns) / ns
    P = np.zeros((nr, ns + 1, 3))
    th2 = np.append(th, th[0])
    P[..., 0] = rad[:, None] * np.cos(th2)[None, :]
    P[..., 1] = rad[:, None] * np.sin(th2)[None, :]
    mb = MB().grid(P, "matcha", smooth=True, flip=False)
    ob = mb.to_object("tea_matcha", coll)
    ob.location = (BOWL[0], BOWL[1], SURF)
    mb = MB()
    for _ in range(STEAM_N):
        mb.grid(np.zeros((STEAM_U, STEAM_V, 3)), "steam", smooth=True)
    ob = mb.to_object("tea_steam", coll)
    ob.data.attributes.new("a", "FLOAT", "POINT")
    ob.location = (BOWL[0], BOWL[1], SURF + 0.006)
    ob.visible_shadow = False
    ob.visible_glossy = False
    # wind bell: origin at the top of its cord
    top = CEIL - 0.07
    drop = top - CHIME[2]
    mb = MB()
    mb.tube([(0, 0, 0), (0, 0, -drop + 0.14)], 0.006, 5, "lacquer", cap=False)
    mb.sphere((0, 0, -drop + 0.15), 0.022, 10, 8, "gold")
    bell = [(0.018, 0.13), (0.07, 0.115), (0.115, 0.075), (0.13, 0.02), (0.128, -0.04), (0.14, -0.07), (0.133, -0.07),
            (0.12, -0.04), (0.122, 0.018), (0.108, 0.07), (0.066, 0.107), (0.018, 0.12)]
    mb.lathe(bell, 48, "furin_glass", c=(0, 0, -drop))
    mb.torus((0, 0, -drop - 0.068), 0.137, 0.005, 48, 6, "gold")
    for i in range(3):
        a = TAU * i / 3 + 0.6
        flat_flower(mb, np.array([math.cos(a) * 0.131, math.sin(a) * 0.131, -drop + 0.005]), (math.cos(a), math.sin(a), 0),
                    0.042, "paint_pink" if i else "paint_red")
    mb.tube([(0, 0, -drop + 0.12), (0, 0, -drop - 0.19)], 0.0025, 4, "ink", cap=False)
    mb.disc((0, 0, -drop - 0.03), (0, 0, 1), 0.032, 16, "gold")
    mb.box((0, 0, -drop - 0.36), (0.13, 0.004, 0.34), "washi")
    mb.box((0, -0.003, -drop - 0.2), (0.132, 0.003, 0.025), "paint_red")
    mb.merge(A.text_mb("春風", 0.082, "ink", "YujiSyuku-Regular.ttf", 0.002, True), loc=(0, -0.007, -drop - 0.375))
    ob = mb.to_object("tea_chime", coll)
    ob.location = (CHIME[0], CHIME[1], top)
    mb = G.tea_petal_mesh()
    ob = mb.to_object("tea_petal", coll)
    ob.location = (TOUCH[0], TOUCH[1], SURF + 0.5)


def salon(mb, rng):
    """What the lens sees past the bowl: a red felt, incense, and out over the canal to the garden."""
    byobu(mb, rng, (-5.9, 170.4, FL), math.pi / 2 - 0.12, panels=6, w=0.92, h=2.1, art="wisteria")
    mb.box((0.75, 171.75, FL + 0.014), (3.7, 2.9, 0.026), "fabric_red")
    # incense burner and stick
    mb.lathe([(0.055, 0.0), (0.095, 0.035), (0.09, 0.085), (0.07, 0.1)], 24, "bronze", c=(INCENSE[0], INCENSE[1], TOP))
    mb.beam((INCENSE[0], INCENSE[1], TOP + 0.085), (INCENSE[0], INCENSE[1], TOP + 0.2), 0.004, 0.004, "bark_small")
    mb.sphere((INCENSE[0], INCENSE[1], TOP + 0.202), 0.004, 6, 4, "coal")
    # the garden beyond the open wall: stone lanterns, moss mounds and maples
    for x, y, s_ in ((-4.6, 187.6, 1.35), (4.1, 189.4, 1.1), (-7.4, 192.0, 1.0)):
        A.toro(mb, (x, y, FL - 0.5), s_)
    for x, y, r in ((-5.6, 188.6, 1.3), (5.0, 188.0, 1.0), (-3.4, 193.0, 1.7), (6.8, 193.5, 1.6)):
        mb.lathe([(r, 0.0), (r * 0.86, r * 0.28), (r * 0.5, r * 0.46), (0.05, r * 0.54)], 20, "moss", c=(x, y, C.BANK_Z - 0.05))
    small = [N.maple(rng, 4.6), N.sakura(rng, 4.2, mat="petal_white")]
    for i, (x, y) in enumerate(((-8.2, 188.0), (7.4, 188.6), (-6.0, 195.0), (8.6, 196.0))):
        mb.merge(small[i % 2], loc=(x, y, C.BANK_Z - 0.1), rot=i * 1.9)


def incense(t, wt):
    """One thin thread of smoke that sways and curls apart as it rises."""
    ob = bpy.data.objects["tea_incense"]
    u = np.linspace(-1, 1, 3)[:, None]
    v = np.linspace(0, 1, 90)[None, :]
    co, al = [], []
    for k in range(2):
        rise = v - wt * 0.16 + k * 0.37
        x = v ** 1.5 * (0.085 * np.sin(8 * rise + k * 2.1) + 0.03 * np.sin(21 * rise))
        y = v ** 1.5 * (0.050 * np.sin(6 * rise + k))
        z = v * 0.82
        half = 0.0025 + 0.016 * v ** 1.4
        co.append(np.stack([x + u * half, y + 0 * u, z + 0 * u], axis=-1).reshape(-1, 3))
        a = 0.34 * (1 - u ** 2 * 0.85) * np.clip(v / 0.04, 0, 1) * (1 - v) ** 1.1
        al.append(np.broadcast_to(a, (3, 90)).reshape(-1))
    me = ob.data
    me.vertices.foreach_set("co", np.concatenate(co).astype(np.float32).ravel())
    me.attributes["a"].data.foreach_set("value", np.concatenate(al).astype(np.float32))
    me.update()


def build(coll, rng, info, log=print):
    _materials()
    house, top = shell(rng)
    house.to_object("teahouse_shell", coll)
    ob = top.to_object("teahouse_top", coll)
    # seen by the lens only: the sun and the open sky light the room as if the roof were a pergola
    for flag in ("visible_shadow", "visible_diffuse", "visible_glossy", "visible_transmission"):
        setattr(ob, flag, False)
    mb = MB()
    salon(mb, rng)
    mb.to_object("tea_salon", coll)
    mb = MB()
    for _ in range(2):
        mb.grid(np.zeros((3, 90, 3)), "steam", smooth=True)
    ob = mb.to_object("tea_incense", coll)
    ob.data.attributes.new("a", "FLOAT", "POINT")
    ob.location = (INCENSE[0], INCENSE[1], TOP + 0.2)
    ob.visible_shadow = False
    mb = MB()
    furnish(mb, rng)
    mb.to_object("tea_furnishings", coll)
    for x, y, s_ in ((-8.6, 190.5, 7.5), (9.4, 191.5, 7.0)):
        N.shidare(rng, s_).to_object(f"tea_weeping{int(x)}", coll, loc=(x, y, C.BANK_Z))
    mb = MB()
    table_things(mb, rng)
    mb.to_object("tea_table", coll)
    log(f"  froth bubbles {G.build(coll, rng)}")
    rim_light(coll)
    assets(coll, rng)
    lights(coll)
    movers(coll, rng)


def _petal_pose(wt, wt_touch):
    """Falls swaying, touches the tea at wt_touch, then drifts."""
    dt = wt_touch - wt
    if dt > 0:
        h = min(dt * 0.62, 1.7)
        x = TOUCH[0] - 0.09 * math.sin(dt * 4.2) * min(1.0, dt * 1.6) - 0.05 * dt
        y = TOUCH[1] - 0.05 * math.sin(dt * 2.7) * min(1.0, dt * 1.6)
        rx = 0.75 * math.sin(dt * 5.0) * min(1.0, dt * 3)
        ry = 0.55 * math.cos(dt * 3.6) * min(1.0, dt * 3) - 0.0
        rz = 0.8 + dt * 2.0
        return (x, y, SURF + 0.003 + h), (rx, ry, rz)
    a = -dt
    bob = 0.0022 * math.exp(-a * 5) * math.sin(a * 30)
    return (TOUCH[0] + 0.012 * a, TOUCH[1] + 0.006 * a, SURF + 0.0035 + bob), (0.02, -0.02, 0.8 - a * 0.5)


def apply(t, bf):
    ob = bpy.data.objects
    wt = C.world_time(t)
    wt_touch = C.world_time(C.T_PETAL_TOUCH)

    def open_(tt):
        return C.smooth(C.T_SCREENS[0], C.T_SCREENS[1], tt) * (1 - C.smooth(18.0, 19.0, tt))

    for i, (x0, x1) in enumerate(SCREEN_X):
        o = ob[f"tea_screen{i}"]
        y, z = o.location.y, o.location.z
        lib.key(o, "location", lambda tt: (x0 + (x1 - x0) * open_(tt), y, z), bf, C.FPS, t)

    def swing(tt):
        w = C.world_time(tt)
        gust = math.exp(-((tt - 9.9) / 0.9) ** 2)
        return (0.008 * math.sin(w * 3.1) + 0.02 * gust * math.sin(w * 8.0),
                0.007 * math.sin(w * 2.3 + 1.0) + 0.014 * gust * math.sin(w * 6.5),
                0.35 * math.sin(w * 0.9) - 0.25)

    o = ob["tea_chime"]
    lib.key(o, "rotation_euler", swing, bf, C.FPS, t)
    pos, rot = _petal_pose(wt, wt_touch)
    o = ob["tea_petal"]
    lib.key(o, "location", lambda tt: _petal_pose(C.world_time(tt), wt_touch)[0], bf, C.FPS, t)
    lib.key(o, "rotation_euler", lambda tt: _petal_pose(C.world_time(tt), wt_touch)[1], bf, C.FPS, t)

    steam(t, wt)
    incense(t, wt)

    # one ripple, spreading from where the petal touched
    me = ob["tea_matcha"].data
    n = len(me.vertices)
    co = np.zeros(n * 3, np.float32)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    age = wt - wt_touch
    z = np.zeros(n, np.float32)
    if age > 0:
        r = np.hypot(co[:, 0] - (TOUCH[0] - BOWL[0]), co[:, 1] - (TOUCH[1] - BOWL[1]))
        front = 0.012 + 0.50 * age
        lam = 0.016
        for k, (lag, amp) in enumerate(((0.0, 1.0), (0.030, 0.70), (0.058, 0.45))):
            x = r - (front - lag)
            z += (amp * 0.0030 * math.exp(-age * 0.7) * np.exp(-(x / 0.0072) ** 2) * np.cos(TAU * x / lam)).astype(np.float32)
        z *= np.clip((0.1345 - np.hypot(co[:, 0], co[:, 1])) / 0.02, 0, 1)
    co[:, 2] = z
    me.vertices.foreach_set("co", co.ravel())
    me.update()
