"""The open side of the tea house: a shallow koi canal behind the table with a small red bridge and lilies,
the shoji slid back, and the close work on the table itself (woven runner, froth, real petals)."""
from __future__ import annotations

import math

import bpy
import numpy as np

import config as C
import kit_arch as A
import kit_nature as N
import koi
import lib
import mats
from lib import MB, TAU

Y1, HW = C.TEA_Y1, C.TEA_HALF
FL = C.TEA_FLOOR + 0.02
TOP = FL + 0.38
SURF = TOP + 0.102
BOWL = (0.55, 171.4)
X0, X1 = -4.6, 11.4                  # the pool
PY0, PY1 = 174.2, 195.0
PZ = FL + 0.06


def in_pool(x, y):
    return X0 - 0.05 < x < X1 and PY0 - 0.05 < y < PY1


# ---------------------------------------------------------------- materials
def materials():
    koi.materials()
    # clear water with moving ripples; shadow rays pass so the bed is sunlit
    m, nt, out = mats._new("water_pool")
    geo = mats._n(nt, "ShaderNodeNewGeometry")
    t = mats._n(nt, "ShaderNodeValue")
    t.name = "T"

    def mapped(s):
        mp = mats._n(nt, "ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (s, s * 0.8, s)
        nt.links.new(geo.outputs["Position"], mp.inputs["Vector"])
        return mp.outputs["Vector"]

    h = mats._math(nt, "ADD", mats._noise(nt, mapped(0.9), 1.0, 1.5, 0.5, w=mats._math(nt, "MULTIPLY", t.outputs[0], 0.5)),
                   mats._math(nt, "MULTIPLY", mats._noise(nt, mapped(3.4), 1.0, 1.0, 0.5,
                                                          w=mats._math(nt, "MULTIPLY", t.outputs[0], 1.1)), 0.28))
    bp = mats._n(nt, "ShaderNodeBump")
    bp.inputs["Strength"].default_value = 1.0
    bp.inputs["Distance"].default_value = 0.055
    nt.links.new(h, bp.inputs["Height"])
    glass = mats._n(nt, "ShaderNodeBsdfGlass")
    glass.inputs["Color"].default_value = (0.66, 0.90, 0.86, 1)
    glass.inputs["Roughness"].default_value = 0.008
    glass.inputs["IOR"].default_value = 1.40
    nt.links.new(bp.outputs["Normal"], glass.inputs["Normal"])
    gl = mats._n(nt, "ShaderNodeBsdfGlossy")
    gl.inputs["Color"].default_value = (0.9, 0.96, 1.0, 1)
    gl.inputs["Roughness"].default_value = 0.012
    nt.links.new(bp.outputs["Normal"], gl.inputs["Normal"])
    lw = mats._n(nt, "ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.5
    refl = mats._n(nt, "ShaderNodeMixShader")
    nt.links.new(mats._math(nt, "MULTIPLY", mats._math(nt, "POWER", lw.outputs["Facing"], 3.0), 0.75, clamp=True),
                 refl.inputs["Fac"])
    nt.links.new(glass.outputs[0], refl.inputs[1])
    nt.links.new(gl.outputs[0], refl.inputs[2])
    lp = mats._n(nt, "ShaderNodeLightPath")
    tr = mats._n(nt, "ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = (0.8, 0.95, 0.92, 1)
    sh = mats._n(nt, "ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Shadow Ray"], sh.inputs["Fac"])
    nt.links.new(refl.outputs[0], sh.inputs[1])
    nt.links.new(tr.outputs[0], sh.inputs[2])
    nt.links.new(sh.outputs[0], out.inputs["Surface"])

    mats.solid("pool_bed", (0.020, 0.085, 0.080), rough=0.8, noise=0.5, noise_scale=3.0, bump=0.4, bump_scale=14)
    for nm, col in (("pebble_a", (0.26, 0.24, 0.20)), ("pebble_b", (0.10, 0.12, 0.13)), ("pebble_c", (0.42, 0.30, 0.16)),
                    ("pebble_d", (0.55, 0.52, 0.45))):
        mats.solid(nm, col, rough=0.55, island=0.25)
    mats.solid("lily_pad", (0.060, 0.22, 0.045), rough=0.28, coat=0.5, noise=0.35, noise_scale=7, island=0.15)
    mats.solid("lily_vein", (0.20, 0.38, 0.08), rough=0.4)
    mats.foliage("lotus_pink", (0.92, 0.30, 0.46), (0.98, 0.58, 0.68), trans=0.45)
    mats.foliage("lotus_white", (0.90, 0.84, 0.80), (0.98, 0.94, 0.90), trans=0.45)
    mats.foliage("petal_pale3d", (0.93, 0.60, 0.68), (0.98, 0.80, 0.82), trans=0.42)
    mats.foliage("petal_white3d", (0.92, 0.82, 0.82), (0.98, 0.93, 0.91), trans=0.42)
    mats.foliage("petal_rose3d", (0.80, 0.22, 0.36), (0.90, 0.40, 0.52), trans=0.35)

    # froth: pale jade bubbles with a wet glint
    m, nt, out = mats._new("tea_foam")
    b = mats._n(nt, "ShaderNodeBsdfPrincipled")
    geo = mats._n(nt, "ShaderNodeNewGeometry")
    ramp = mats._n(nt, "ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.25, 0.43, 0.055, 1)
    ramp.color_ramp.elements[1].color = (0.55, 0.70, 0.22, 1)
    nt.links.new(geo.outputs["Random Per Island"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.16
    b.inputs["Specular IOR Level"].default_value = 0.6
    b.inputs["Coat Weight"].default_value = 1.0
    b.inputs["Subsurface Weight"].default_value = 0.0
    nt.links.new(b.outputs[0], out.inputs["Surface"])
    mats.solid("tea_foam_skin", (0.27, 0.45, 0.07), rough=0.42, noise=0.35, noise_scale=90.0, bump=0.6, bump_scale=420.0)
    _tea_petal_material()
    _cloth_material()


def _tea_petal_material():
    """One petal close up: deeper at the claw, pale at the tip, veins fanning out from where it grew."""
    m, nt, out = mats._new("tea_petal_mat")
    tc = mats._n(nt, "ShaderNodeTexCoord")
    sep = mats._n(nt, "ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs[0])
    y = mats._math(nt, "ADD", sep.outputs["Y"], 0.046)
    ang = mats._math(nt, "ARCTAN2", sep.outputs["X"], y)
    wob = mats._math(nt, "MULTIPLY", mats._math(nt, "SUBTRACT", mats._noise(nt, tc.outputs["Object"], 120.0, 2.0, 0.5), 0.5), 2.6)
    phase = mats._math(nt, "ADD", mats._math(nt, "MULTIPLY", ang, 17.0), wob)
    vein = mats._math(nt, "POWER", mats._math(nt, "ABSOLUTE", mats._math(nt, "SINE", phase)), 0.22)
    vein = mats._math(nt, "SUBTRACT", 1.0, vein, clamp=True)
    reach = mats._math(nt, "MULTIPLY", mats._math(nt, "SUBTRACT", 0.082, y), 22.0, clamp=True)
    vein = mats._math(nt, "MULTIPLY", vein, reach)
    k = mats._math(nt, "MULTIPLY", y, 12.5, clamp=True)
    col = mats._mix_rgb(nt, "MIX", k, (0.86, 0.30, 0.45), (0.98, 0.79, 0.82))
    col = mats._mix_rgb(nt, "MIX", mats._math(nt, "MULTIPLY", vein, 0.85), col, (0.78, 0.28, 0.42))
    b = mats._n(nt, "ShaderNodeBsdfPrincipled")
    nt.links.new(col, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.42
    b.inputs["Sheen Weight"].default_value = 0.4
    bp = mats._n(nt, "ShaderNodeBump")
    bp.inputs["Strength"].default_value = 0.6
    bp.inputs["Distance"].default_value = 0.0012
    nt.links.new(mats._math(nt, "ADD", vein, mats._math(nt, "MULTIPLY", mats._noise(nt, tc.outputs["Object"], 700.0, 1.0, 0.5), 0.3)),
                 bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    tl = mats._n(nt, "ShaderNodeBsdfTranslucent")
    nt.links.new(col, tl.inputs["Color"])
    mix = mats._n(nt, "ShaderNodeMixShader")
    mix.inputs["Fac"].default_value = 0.35
    nt.links.new(b.outputs[0], mix.inputs[1])
    nt.links.new(tl.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])


def _cloth_material():
    m, nt, out = mats._new("brocade_cloth")
    tex = C.ROOT / "tex"

    def img(name, data):
        n = mats._n(nt, "ShaderNodeTexImage")
        n.image = bpy.data.images.load(str(tex / name), check_existing=True)
        if data:
            n.image.colorspace_settings.name = "Non-Color"
        n.interpolation = "Cubic"
        n.extension = "EXTEND"
        return n

    col, gold, hgt = img("brocade_col.png", False), img("brocade_gold.png", True), img("brocade_hgt.png", True)
    b = mats._n(nt, "ShaderNodeBsdfPrincipled")
    nt.links.new(col.outputs["Color"], b.inputs["Base Color"])
    nt.links.new(mats._math(nt, "MULTIPLY", gold.outputs["Color"], 0.85), b.inputs["Metallic"])
    nt.links.new(mats._math(nt, "SUBTRACT", 0.68, mats._math(nt, "MULTIPLY", gold.outputs["Color"], 0.36)), b.inputs["Roughness"])
    b.inputs["Sheen Weight"].default_value = 0.35
    b.inputs["Sheen Roughness"].default_value = 0.4
    bp = mats._n(nt, "ShaderNodeBump")
    bp.inputs["Strength"].default_value = 0.9
    bp.inputs["Distance"].default_value = 0.0035
    nt.links.new(hgt.outputs["Color"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    nt.links.new(b.outputs[0], out.inputs["Surface"])
    mats.solid("fringe_gold", (0.72, 0.50, 0.14), rough=0.42, metal=0.55, island=0.2)
    mats.solid("fringe_ink", (0.02, 0.032, 0.11), rough=0.7, island=0.2)


# ---------------------------------------------------------------- petals and blossoms in the round
def _frame(n):
    n = np.array(n, float)
    n /= np.linalg.norm(n)
    a = np.cross(n, [0, 0, 1.0] if abs(n[2]) < 0.9 else [1.0, 0, 0])
    a /= np.linalg.norm(a)
    return a, np.cross(n, a), n


def petal3d(mb, c, u, w, n, length, width, mat, cup=0.3, curl=0.0, notch=0.12, thick=0.012, nu=7, nv=9):
    """One petal from its base point c: u along it, w across, n out of its face. Cupped, notched, two sided."""
    s = np.linspace(-1, 1, nu)[:, None]
    v = np.linspace(0.0, 1.0, nv)[None, :]
    half = width / 2 * np.sin(math.pi * np.clip(v * 0.80 + 0.06, 0, 1)) ** 0.75
    along = v - notch * np.exp(-(s / 0.26) ** 2) * (v ** 6)
    lift = cup * (v ** 1.8) + 0.16 * cup * (s ** 2) * np.sin(math.pi * v) + curl * np.clip(v - 0.6, 0, None) ** 2 * 6
    lift = lift + 0.018 * np.sin(s * 9 + v * 5) * v
    P = (np.asarray(c, float)[None, None, :] + np.asarray(u, float)[None, None, :] * (along * length)[..., None]
         + np.asarray(w, float)[None, None, :] * (s * half)[..., None]
         + np.asarray(n, float)[None, None, :] * (lift * length * np.ones_like(s))[..., None])
    off = np.asarray(n, float) * thick * length
    mb.grid(P + off / 2, mat, smooth=True, flip=False)
    mb.grid(P - off / 2, mat, smooth=True, flip=True)


def blossom(mb, c, normal, r, rng, mat="petal_pale3d", petals=5, cup=0.34):
    """A five petal blossom with a cup, darker throat and stamens."""
    a, b, n = _frame(normal)
    c = np.asarray(c, float)
    spin = rng.uniform(0, TAU)
    for p in range(petals):
        th = spin + TAU * p / petals + rng.uniform(-0.08, 0.08)
        u = a * math.cos(th) + b * math.sin(th)
        w = -a * math.sin(th) + b * math.cos(th)
        petal3d(mb, c + u * r * 0.06 + n * r * 0.02, u, w, n, r * rng.uniform(0.9, 1.05), r * 0.90, mat,
                cup=cup * rng.uniform(0.7, 1.3), notch=0.13)
        petal3d(mb, c + u * r * 0.04 + n * r * 0.055, u, w, n, r * 0.36, r * 0.20, "petal_rose3d", cup=cup * 0.8, notch=0.0, nu=3,
                nv=5)
    for i in range(14):
        th = rng.uniform(0, TAU)
        lean = rng.uniform(0.10, 0.42)
        u = a * math.cos(th) + b * math.sin(th)
        tip = c + u * r * lean + n * r * rng.uniform(0.30, 0.56)
        mb.tube([c + n * r * 0.04, (c + tip) / 2 + n * r * 0.08, tip], [r * 0.016, r * 0.012, r * 0.009], 4, "petal_white3d",
                cap=False)
        mb.sphere(tip, r * 0.038, 6, 4, "sweet_yellow")
    mb.sphere(c + n * r * 0.03, r * 0.11, 10, 6, "petal_rose3d", sz=0.7)


def fallen_petal(mb, c, r, rng, mat="petal_pale3d"):
    th = rng.uniform(0, TAU)
    n = np.array([rng.uniform(-0.22, 0.22), rng.uniform(-0.22, 0.22), 1.0])
    n /= np.linalg.norm(n)
    u = np.array([math.cos(th), math.sin(th), 0.0])
    u -= n * np.dot(u, n)
    u /= np.linalg.norm(u)
    w = np.cross(n, u)
    petal3d(mb, c, u, w, n, r, r * 0.82, mat, cup=rng.uniform(0.12, 0.34), curl=rng.uniform(-0.1, 0.25), thick=0.022)


def tea_petal_mesh():
    """The petal that lands on the tea: thick, curled, with raised veins (the material draws them too)."""
    nu, nv = 41, 53
    s = np.linspace(-1, 1, nu)[:, None]
    v = np.linspace(0, 1, nv)[None, :]
    half = 0.031 * np.sin(math.pi * np.clip(v * 0.82 + 0.05, 0, 1)) ** 0.72
    along = v - 0.15 * np.exp(-(s / 0.24) ** 2) * v ** 7
    x = s * half
    y = (along - 0.5) * 0.078
    ang = np.arctan2(x, y + 0.046)
    ribs = 0.00055 * np.abs(np.sin(ang * 17)) ** 0.25 * np.clip(v * 3, 0, 1) * (1 - 0.6 * v)
    z = (0.022 * (s ** 2) * (half / 0.031) + 0.070 * np.clip(v - 0.55, 0, None) ** 2 + 0.030 * np.clip(0.3 - v, 0, None) ** 2
         + 0.0016 * np.sin(s * 7 + v * 6) * v - ribs * 1.2 + 0.0 * s * v)
    P = np.stack([x + 0 * v, y + 0 * s, z], axis=-1)
    edge = (1 - np.abs(s) ** 4) * np.clip(np.minimum(v, 1 - v) * 12, 0, 1)
    thick = 0.0004 + 0.0016 * edge
    top, bot = P.copy(), P.copy()
    top[..., 2] += thick / 2
    bot[..., 2] -= thick / 2
    mb = MB()
    mb.grid(top, "tea_petal_mat", smooth=True, flip=False)
    mb.grid(bot, "tea_petal_mat", smooth=True, flip=True)
    return mb


# ---------------------------------------------------------------- on the table
def cloth(coll, rng):
    """The woven silk runner: a fine grid with soft creases, printed with tex/brocade, fringed at both ends."""
    x0, x1, y0, y1 = 0.10, 1.04, 171.01, 171.99
    z = TOP + 0.003
    nx, ny = 190, 200
    u, v = np.linspace(0, 1, nx), np.linspace(0, 1, ny)
    U, V = np.meshgrid(u, v, indexing="ij")
    wr = (0.0022 * np.sin(U * 11 + 3 * np.sin(V * 3)) ** 3 * np.exp(-((V - 0.2) / 0.25) ** 2)
          + 0.0016 * np.sin((U + V) * 23) * np.exp(-((U - 0.85) / 0.18) ** 2) + 0.0009 * np.sin(V * 41 + U * 7))
    X = x0 + (x1 - x0) * U + 0.004 * np.sin(V * 9)
    Y = y0 + (y1 - y0) * V + 0.003 * np.sin(U * 13)
    d = np.hypot(X - BOWL[0], Y - BOWL[1])
    Z = z + np.abs(wr) * np.clip((d - 0.16) / 0.1, 0, 1)
    P = np.stack([X, Y, Z], axis=-1)
    V3 = P.reshape(-1, 3)
    idx = np.arange(nx * ny).reshape(nx, ny)
    F = np.stack([idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]], axis=-1).reshape(-1, 4)
    me = bpy.data.meshes.new("tea_cloth")
    me.from_pydata(V3.tolist(), [], F.tolist())
    uv = me.uv_layers.new(name="UVMap")
    UV = np.stack([U, V], axis=-1).reshape(-1, 2)
    uv.data.foreach_set("uv", UV[F.ravel()].astype(np.float32).ravel())
    me.materials.append(bpy.data.materials["brocade_cloth"])
    me.polygons.foreach_set("use_smooth", np.ones(len(me.polygons), bool))
    me.update()
    ob = bpy.data.objects.new("tea_cloth", me)
    coll.objects.link(ob)
    mb = MB()
    for yy, out in ((y0, -1), (y1, 1)):
        for i, x in enumerate(np.arange(x0 + 0.008, x1 - 0.004, 0.011)):
            mat = "fringe_gold" if (i // 3) % 3 == 0 else "fringe_ink"
            bend = rng.uniform(-0.012, 0.012)
            ln = rng.uniform(0.04, 0.056)
            mb.tube([(x, yy, z), (x + bend * 0.4, yy + out * ln * 0.5, z + 0.001), (x + bend, yy + out * ln, z - 0.0005)],
                    [0.0030, 0.0022, 0.0009], 5, mat)
    mb.to_object("tea_fringe", coll)


def froth(coll, rng):
    """Fine matcha foam: a soft skin against the glaze and thousands of very small bubbles drifting inward, with a
    clear pool where the petal lands."""
    # the shared dice are thrown as they always were, so everything built after this stays where it was
    n = 24000
    r = 0.1335 * np.sqrt(rng.uniform(0, 1, n))
    a = rng.uniform(0, TAU, n)
    x, y = BOWL[0] + r * np.cos(a), BOWL[1] + r * np.sin(a)
    clump = N.fbm(np.stack([x * 34, y * 34, np.zeros(n)], axis=1), 3, 7)
    collar = np.clip((r - 0.092) / 0.03, 0, 1)
    keep = rng.random(n) < np.clip(collar * 0.95 + np.clip((clump - 0.02) * 2.6, 0, 1) * 0.55, 0, 1)
    keep &= np.hypot(x - 0.505, y - 171.385) > 0.050
    rng.random(2 * int(keep.sum()))

    own = np.random.default_rng(31)
    mb = MB()
    one = MB()
    one.sphere((0, 0, 0), 1.0, 6, 4, "tea_foam")
    n = 60000
    r = 0.1335 * np.sqrt(own.uniform(0, 1, n))
    a = own.uniform(0, TAU, n)
    x, y = BOWL[0] + r * np.cos(a), BOWL[1] + r * np.sin(a)
    clump = N.fbm(np.stack([x * 40, y * 40, np.zeros(n)], axis=1), 4, 7)
    collar = np.clip((r - 0.096) / 0.028, 0, 1)
    keep = own.random(n) < np.clip(collar * 0.9 + np.clip((clump - 0.04) * 3.0, 0, 1) * 0.5, 0, 1)
    keep &= np.hypot(x - 0.505, y - 171.385) > 0.052
    for xi, yi, ri, c in zip(x[keep], y[keep], r[keep], collar[keep]):
        sz = 0.00034 + 0.0011 * own.random() ** 6 + 0.00035 * c * own.random()
        sz = min(sz, max(0.0005, 0.1345 - ri))
        mb.merge(one, loc=(float(xi), float(yi), SURF + sz * 0.02), scale=(float(sz), float(sz), float(sz) * 0.72))
    # the skin of foam under the bubbles, ragged on its inner edge
    th = np.linspace(0, TAU, 241)
    u = np.linspace(0, 1, 8)
    T, U = np.meshgrid(th, u, indexing="ij")
    edge = 0.108 + 0.016 * N.fbm(np.stack([np.cos(th) * 4, np.sin(th) * 4, np.zeros_like(th)], axis=1), 3, 19)
    R = edge[:, None] + (0.1343 - edge[:, None]) * U
    mb.grid(np.stack([BOWL[0] + R * np.cos(T), BOWL[1] + R * np.sin(T), SURF + 0.00045 * np.sin(math.pi * U) + 0.00012], axis=-1),
            "tea_foam_skin", smooth=True)
    mb.to_object("tea_froth", coll)
    return int(keep.sum())


def table_flowers(mb, rng):
    """The blossom sprig beside the bowl and a few petals on the cloth, all modelled in the round."""
    q = [np.array(v, float) for v in ((0.02, 171.22, TOP + 0.016), (0.13, 171.33, TOP + 0.03), (0.20, 171.48, TOP + 0.02),
                                      (0.30, 171.62, TOP + 0.028))]
    mb.tube(np.array(q), [0.012, 0.009, 0.006, 0.003], 8, "bark_small")
    for k, ox, oy, r, mat in ((1, 0.035, -0.005, 0.036, "petal_pale3d"), (1, -0.040, 0.030, 0.030, "petal_white3d"),
                              (2, -0.030, -0.012, 0.038, "petal_pale3d"), (2, 0.042, 0.022, 0.028, "petal_white3d"),
                              (3, -0.020, 0.014, 0.027, "petal_pale3d")):
        c = q[k] + [ox, oy, 0.018]
        mb.tube([q[k], c], [0.0035, 0.0028], 5, "bark_small")
        blossom(mb, c, (rng.normal(0, 0.25) + 0.1, rng.normal(-0.45, 0.2), 1.0), r, rng, mat)
    blossom(mb, (1.02, 171.50, TOP + 0.022), (-0.2, -0.45, 1.0), 0.040, rng, "petal_pale3d")
    blossom(mb, (0.98, 171.68, TOP + 0.018), (0.2, -0.3, 1.0), 0.030, rng, "petal_white3d")
    for px, py in ((0.24, 171.16), (0.83, 171.13), (0.92, 171.40), (0.74, 171.84), (0.18, 171.66), (0.40, 171.93), (1.00, 171.93),
                   (1.30, 171.45), (0.30, 171.08), (1.12, 171.10), (0.62, 171.10), (1.40, 171.95)):
        fallen_petal(mb, (px + rng.uniform(-0.02, 0.02), py + rng.uniform(-0.02, 0.02), TOP + 0.012), rng.uniform(0.022, 0.034), rng)


# ---------------------------------------------------------------- the open side of the house
def shoji_stack(mb, rng, along, at, u0, width, n=3):
    """Panels slid back and stacked against each other."""
    for k in range(n):
        off = (k - (n - 1) / 2) * 0.075
        us = u0 + 0.11 * k
        z0, z1 = FL + 0.02, 6.2
        if along == "x":
            mb.box((us + width / 2, at + off, (z0 + z1) / 2), (width - 0.1, 0.012, z1 - z0 - 0.16), "shoji")
            for u in (us, us + width / 2, us + width):
                mb.box((u, at + off, (z0 + z1) / 2), (0.075 if u != us + width / 2 else 0.028, 0.05, z1 - z0), "wood_dark")
            for z in np.linspace(z0, z1, 8):
                mb.box((us + width / 2, at + off, z), (width, 0.04, 0.05 if z in (z0, z1) else 0.026), "wood_dark")
        else:
            mb.box((at + off, us + width / 2, (z0 + z1) / 2), (0.012, width - 0.1, z1 - z0 - 0.16), "shoji")
            for u in (us, us + width / 2, us + width):
                mb.box((at + off, u, (z0 + z1) / 2), (0.05, 0.075 if u != us + width / 2 else 0.028, z1 - z0), "wood_dark")
            for z in np.linspace(z0, z1, 8):
                mb.box((at + off, us + width / 2, z), (0.04, width, 0.05 if z in (z0, z1) else 0.026), "wood_dark")


def bridge(mb):
    """A small vermilion arched bridge over the canal."""
    xa, xb, yc, w = 0.4, 8.2, 186.6, 1.25
    xs = np.linspace(xa, xb, 27)
    zs = PZ + 0.10 + 0.82 * np.sin(math.pi * (xs - xa) / (xb - xa))
    for i in range(len(xs) - 1):
        mb.beam((xs[i] + 0.008, yc, zs[i]), (xs[i + 1] - 0.008, yc, zs[i + 1]), w, 0.07, "wood_cherry")
    for sy in (-1, 1):
        y = yc + sy * w / 2
        mb.tube(np.stack([xs, np.full(27, y), zs - 0.06], axis=1), 0.085, 10, "lacquer")
        for dz, rad in ((0.56, 0.05), (0.32, 0.028)):
            mb.tube(np.stack([xs, np.full(27, y), zs + dz], axis=1), rad, 10, "lacquer")
        for i in range(0, 27, 3):
            mb.tube([(xs[i], y, zs[i] - 0.05), (xs[i], y, zs[i] + 0.66)], 0.055, 10, "lacquer")
            mb.sphere((xs[i], y, zs[i] + 0.73), 0.075, 12, 8, "gold", sz=1.15)
            mb.tube([(xs[i], y, zs[i] + 0.64), (xs[i], y, zs[i] + 0.69)], 0.068, 10, "lacquer_black")
        for i in (3, 23):
            mb.tube([(xs[i], y, C.BANK_Z), (xs[i], y, zs[i])], 0.09, 10, "lacquer_black")


def pool(coll, rng):
    mb = MB()
    mb.poly([(X0, PY0, C.BANK_Z + 0.004), (X1, PY0, C.BANK_Z + 0.004), (X1, PY1, C.BANK_Z + 0.004), (X0, PY1, C.BANK_Z + 0.004)],
            "pool_bed")
    for _ in range(2600):
        x, y = rng.uniform(X0, X1), PY0 + (PY1 - PY0) * rng.random() ** 1.6
        rr = rng.uniform(0.025, 0.085)
        mb.sphere((x, y, C.BANK_Z + 0.004), rr, 7, 4, ("pebble_a", "pebble_b", "pebble_c", "pebble_d")[int(rng.integers(4))], sz=0.35)
    # coping along the floor side, rocks and grass where it meets the garden
    mb.box(((X0 + X1) / 2, PY0 - 0.06, PZ - 0.02), (X1 - X0, 0.12, 0.11), "lacquer_black")
    mb.box(((X0 + X1) / 2, PY0 - 0.06, PZ + 0.041), (X1 - X0, 0.05, 0.012), "gold_soft")
    mb.box((X0 - 0.06, (PY0 + PY1) / 2, PZ - 0.02), (0.12, PY1 - PY0, 0.11), "lacquer_black")
    edge = [(x, PY1) for x in np.arange(X0, X1, 0.42)] + [(X1, y) for y in np.arange(PY0, PY1, 0.42)]
    for x, y in edge:
        rr = rng.uniform(0.18, 0.42)
        mb.sphere((x + rng.uniform(-0.1, 0.1), y + rng.uniform(-0.1, 0.1), C.BANK_Z + 0.02), rr, 9, 5,
                  "stone_plain" if rng.random() < 0.6 else "moss", sz=rng.uniform(0.45, 0.75))
    bridge(mb)
    # lily pads with veins, lotus standing among them
    spots = []
    for cx, cy, n in ((-2.4, 176.2, 7), (4.7, 176.0, 8), (7.6, 180.0, 6), (-0.8, 182.0, 6), (9.0, 189.0, 6), (2.0, 191.0, 6),
                      (8.0, 174.9, 4)):
        for _ in range(n):
            px, py = cx + rng.normal(0, 0.65), cy + rng.normal(0, 0.45)
            rr = rng.uniform(0.13, 0.33)
            if not (X0 + rr < px < X1 - rr and PY0 + rr < py < PY1 - rr):
                continue
            if any(math.hypot(px - a, py - b) < (rr + c) * 0.8 for a, b, c in spots):
                continue
            spots.append((px, py, rr))
            th = np.linspace(0.16, TAU - 0.16, 37) + rng.uniform(0, TAU)
            wav = 1 + 0.035 * np.sin(th * 7)
            z = PZ + 0.004 + rng.uniform(0, 0.004)
            rings = [np.stack([px + np.cos(th) * rr * f * wav, py + np.sin(th) * rr * f * wav, np.full(37, z + 0.018 * f ** 4)], axis=1)
                     for f in (0.02, 0.5, 0.82, 1.0)]
            mb.grid(np.stack(rings, axis=1), "lily_pad", smooth=True, flip=True)
            for a in th[2::5]:
                mb.tube([(px, py, z + 0.004), (px + math.cos(a) * rr * 0.86, py + math.sin(a) * rr * 0.86, z + 0.012)],
                        [0.006, 0.0015], 4, "lily_vein", cap=False)
    for i, (px, py, mat) in enumerate(((-2.0, 176.6, "lotus_pink"), (5.0, 176.3, "lotus_white"), (4.3, 175.4, "lotus_pink"),
                                       (7.8, 180.4, "lotus_pink"), (-0.6, 182.3, "lotus_white"), (8.6, 188.6, "lotus_pink"))):
        c = np.array([px, py, PZ + 0.05])
        for tier, (count, ln, up) in enumerate(((11, 0.21, 0.28), (9, 0.17, 0.75), (6, 0.12, 1.4))):
            for p in range(count):
                th = TAU * p / count + tier * 0.3 + i
                u = np.array([math.cos(th), math.sin(th), 0.0])
                w = np.array([-math.sin(th), math.cos(th), 0.0])
                uu = u + np.array([0, 0, up * 0.55])
                uu /= np.linalg.norm(uu)
                nn = np.cross(uu, w)
                if nn[2] < 0:
                    nn = -nn
                petal3d(mb, c + u * 0.02, uu, w, nn, ln, ln * 0.52, mat, cup=0.30, notch=-0.05, thick=0.015)
        for p in range(22):
            th, rr = rng.uniform(0, TAU), rng.uniform(0, 0.045)
            mb.sphere(c + [math.cos(th) * rr, math.sin(th) * rr, 0.07], 0.011, 6, 4, "sweet_yellow")
    for _ in range(420):
        x, y = rng.uniform(X0 + 0.1, X1 - 0.1), rng.uniform(PY0 + 0.05, PY1 - 0.2)
        fallen_petal(mb, (x, y, PZ + 0.003), rng.uniform(0.03, 0.06), rng, "petal_pale3d" if rng.random() < 0.7 else "petal_white3d")
    mb.to_object("tea_pool_things", coll)
    w = MB()
    nx, ny = 2, 2
    w.poly([(X0, PY0, PZ), (X1, PY0, PZ), (X1, PY1, PZ), (X0, PY1, PZ)], "water_pool")
    w.to_object("tea_pool_water", coll)
    # koi resting just under the surface
    for i, (px, py, hd, ln, skin) in enumerate((
            (-1.5, 175.6, 0.35, 0.90, "kohaku"), (-0.2, 176.9, 0.75, 0.72, "gold"), (3.3, 175.3, -0.25, 0.95, "sanke"),
            (4.2, 178.6, 2.6, 0.80, "kohaku"), (1.6, 180.2, -2.8, 0.70, "gold"), (6.6, 177.2, 1.9, 0.85, "kohaku"),
            (-2.9, 179.0, -0.9, 0.75, "sanke"), (6.0, 183.0, 0.4, 0.9, "gold"))):
        me = koi.mesh(f"m_poolkoi{i}", skin, 101 + i, bend=0.07, phase=1.3 * i)
        ob = lib.instance(f"poolkoi{i}", me, coll, loc=(px, py, PZ - 0.037), rot=(0, 0, hd), scale=(ln, ln, ln * 0.45))
        ob.visible_shadow = False


def open_side(mb, rng):
    """Shoji stacked out of the way, so the garden stands open behind the table."""
    shoji_stack(mb, rng, "x", Y1 - 0.02, -5.0, 1.25)
    shoji_stack(mb, rng, "y", HW, 169.0, 1.25)
    shoji_stack(mb, rng, "y", HW, 180.3, 1.25)


def sun_lattice(coll):
    """Never seen, only felt: slats between the sun and the table, so the light falls across it in soft bands."""
    d = np.asarray(C.sun_dir(), float)
    d /= np.linalg.norm(d)
    a = np.cross(d, [0, 0, 1.0])
    a /= np.linalg.norm(a)
    b = np.cross(d, a)
    mid = np.array([BOWL[0] + 0.1, BOWL[1] + 0.1, TOP]) + d * 3.2
    u, v = (a + b * 0.55), (b - a * 0.55)
    u /= np.linalg.norm(u)
    v /= np.linalg.norm(v)
    mb = MB()
    for off in np.arange(-1.6, 1.61, 0.40):
        for p, q, w in ((u, v, 0.085), (v, u, 0.040)):
            c = mid + q * off * (1.0 if w > 0.05 else 1.7)
            mb.poly(np.stack([c - p * 1.7 - q * w / 2, c + p * 1.7 - q * w / 2, c + p * 1.7 + q * w / 2, c - p * 1.7 + q * w / 2]),
                    "wood_dark")
    ob = mb.to_object("tea_lattice", coll)
    for flag in ("visible_camera", "visible_diffuse", "visible_glossy", "visible_transmission"):
        setattr(ob, flag, False)


def build(coll, rng):
    sun_lattice(coll)
    pool(coll, rng)
    cloth(coll, rng)
    n = froth(coll, rng)
    return n
