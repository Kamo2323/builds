"""The floating gardens beside the flight, their waterfalls, spray, mist and rainbow, and the thin cloud at the seam."""
from __future__ import annotations

import math

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

import config as C
import kit_arch as A
import kit_nature as N
import lib
import mats
from lib import MB, TAU

STATE = {}
N_SPRAY = 4800          # drops per waterfall
N_CLOUD = 18


# ---------------------------------------------------------------- materials
def _soft_puff(name, color, strength, density):
    """A soft, ragged patch of vapour on a card: transparent mixed with emission by noise and a radial falloff."""
    m, nt, out = mats._new(name)
    N_, L = nt.nodes.new, nt.links.new
    tc = N_("ShaderNodeTexCoord")
    info = N_("ShaderNodeObjectInfo")
    off = N_("ShaderNodeVectorMath")
    off.operation = "SCALE"
    off.inputs[0].default_value = (37.0, 17.0, 29.0)
    L(info.outputs["Random"], off.inputs["Scale"])
    add = N_("ShaderNodeVectorMath")
    add.operation = "ADD"
    L(tc.outputs["Object"], add.inputs[0])
    L(off.outputs[0], add.inputs[1])
    nz = N_("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 1.9
    nz.inputs["Detail"].default_value = 7.0
    nz.inputs["Roughness"].default_value = 0.68
    L(add.outputs[0], nz.inputs["Vector"])
    length = N_("ShaderNodeVectorMath")
    length.operation = "LENGTH"
    L(tc.outputs["Object"], length.inputs[0])
    fall = mats._math(nt, "SUBTRACT", 1.0, length.outputs["Value"], clamp=True)
    body = mats._math(nt, "MULTIPLY", mats._math(nt, "SUBTRACT", nz.outputs["Fac"], 0.40), 3.4, clamp=True)
    alpha = mats._math(nt, "MULTIPLY", mats._math(nt, "MULTIPLY", body, mats._math(nt, "POWER", fall, 1.4)), density, clamp=True)
    tr = N_("ShaderNodeBsdfTransparent")
    em = N_("ShaderNodeEmission")
    ramp = N_("ShaderNodeMix")
    ramp.data_type = "RGBA"
    ramp.inputs[6].default_value = (*[c * 0.95 for c in color[:2]], color[2], 1)
    ramp.inputs[7].default_value = (*color, 1)
    L(nz.outputs["Fac"], ramp.inputs[0])
    L(ramp.outputs[2], em.inputs["Color"])
    em.inputs["Strength"].default_value = strength
    mix = N_("ShaderNodeMixShader")
    L(alpha, mix.inputs["Fac"])
    L(tr.outputs[0], mix.inputs[1])
    L(em.outputs[0], mix.inputs[2])
    L(mix.outputs[0], out.inputs["Surface"])
    return m


def _fall_material():
    """Falling water: long bright streaks that travel down, clear gaps between them, a denser heart near the lip."""
    m, nt, out = mats._new("fall2")
    N_, L = nt.nodes.new, nt.links.new
    geo = N_("ShaderNodeNewGeometry")

    def value(name):
        v = N_("ShaderNodeValue")
        v.name = v.label = name
        return v.outputs[0]

    t1, t2, blend = value("T1"), value("T2"), value("W")

    def streak(clock, scale_xy, scale_z, speed, detail):
        mp = N_("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (scale_xy, scale_xy, scale_z)
        L(geo.outputs["Position"], mp.inputs["Vector"])
        cmb = N_("ShaderNodeCombineXYZ")
        L(mats._math(nt, "MULTIPLY", clock, speed * scale_z), cmb.inputs["Z"])
        add = N_("ShaderNodeVectorMath")
        add.operation = "ADD"
        L(mp.outputs[0], add.inputs[0])
        L(cmb.outputs[0], add.inputs[1])
        nz = N_("ShaderNodeTexNoise")
        nz.inputs["Scale"].default_value = 1.0
        nz.inputs["Detail"].default_value = detail
        L(add.outputs[0], nz.inputs["Vector"])
        return nz.outputs["Fac"]

    def pair(scale_xy, scale_z, speed, detail):
        a1 = streak(t1, scale_xy, scale_z, speed, detail)
        a2 = streak(t2, scale_xy, scale_z, speed, detail)
        return mats._math(nt, "ADD", mats._math(nt, "MULTIPLY", a1, blend),
                          mats._math(nt, "MULTIPLY", a2, mats._math(nt, "SUBTRACT", 1.0, blend)))

    a = pair(1.6, 0.07, 22.0, 3.0)
    b = pair(0.45, 0.11, 17.0, 4.0)
    s = mats._math(nt, "ADD", mats._math(nt, "MULTIPLY", a, 0.6), mats._math(nt, "MULTIPLY", b, 0.6))
    alpha = mats._math(nt, "MULTIPLY", mats._math(nt, "SUBTRACT", s, 0.55), 6.0, clamp=True)
    att = N_("ShaderNodeAttribute")
    att.attribute_name = "a"
    alpha = mats._math(nt, "MULTIPLY", alpha, att.outputs["Fac"])
    tr = N_("ShaderNodeBsdfTransparent")
    body = N_("ShaderNodeBsdfPrincipled")
    body.inputs["Base Color"].default_value = (0.80, 0.90, 0.95, 1)
    body.inputs["Roughness"].default_value = 0.12
    body.inputs["Emission Color"].default_value = (0.55, 0.80, 0.95, 1)
    body.inputs["Emission Strength"].default_value = 0.22
    mix = N_("ShaderNodeMixShader")
    L(alpha, mix.inputs["Fac"])
    L(tr.outputs[0], mix.inputs[1])
    L(body.outputs[0], mix.inputs[2])
    L(mix.outputs[0], out.inputs["Surface"])


def _rainbow_material(r0, r1):
    m, nt, out = mats._new("rainbow")
    N_, L = nt.nodes.new, nt.links.new
    tc = N_("ShaderNodeTexCoord")
    sep = N_("ShaderNodeSeparateXYZ")
    L(tc.outputs["Object"], sep.inputs[0])
    xy = N_("ShaderNodeCombineXYZ")
    L(sep.outputs["X"], xy.inputs["X"])
    L(sep.outputs["Y"], xy.inputs["Y"])
    ln = N_("ShaderNodeVectorMath")
    ln.operation = "LENGTH"
    L(xy.outputs[0], ln.inputs[0])
    s = mats._math(nt, "DIVIDE", mats._math(nt, "SUBTRACT", ln.outputs["Value"], r0), r1 - r0, clamp=True)
    ramp = N_("ShaderNodeValToRGB")
    els = ramp.color_ramp.elements
    els[0].position, els[0].color = 0.08, (0.30, 0.05, 0.85, 1)
    els[1].position, els[1].color = 0.92, (1.0, 0.04, 0.02, 1)
    for pos, col in ((0.25, (0.02, 0.20, 1.0, 1)), (0.40, (0.0, 0.75, 0.85, 1)), (0.55, (0.08, 0.90, 0.10, 1)),
                     (0.68, (1.0, 0.90, 0.02, 1)), (0.80, (1.0, 0.35, 0.01, 1))):
        e = ramp.color_ramp.elements.new(pos)
        e.color = col
    L(s, ramp.inputs["Fac"])
    bell = mats._math(nt, "MULTIPLY", mats._math(nt, "MULTIPLY", s, mats._math(nt, "SUBTRACT", 1.0, s)), 4.0, clamp=True)
    ends = mats._math(nt, "MULTIPLY", mats._math(nt, "DIVIDE", sep.outputs["Y"], r1), 1.25, clamp=True)
    bell = mats._math(nt, "POWER", bell, 1.7)
    alpha = mats._math(nt, "MULTIPLY", mats._math(nt, "MULTIPLY", bell, ends), 0.15)
    tr = N_("ShaderNodeBsdfTransparent")
    em = N_("ShaderNodeEmission")
    L(ramp.outputs["Color"], em.inputs["Color"])
    em.inputs["Strength"].default_value = 1.15
    mix = N_("ShaderNodeMixShader")
    L(alpha, mix.inputs["Fac"])
    L(tr.outputs[0], mix.inputs[1])
    L(em.outputs[0], mix.inputs[2])
    L(mix.outputs[0], out.inputs["Surface"])


def set_time(t):
    """The waterfall streaks repeat exactly over the film, so the loop stays clean."""
    m = bpy.data.materials.get("fall2")
    if m:
        t1 = t % 3.0
        for name, v in (("T1", t1), ("T2", (t + 1.5) % 3.0), ("W", 1.0 - abs(t1 / 1.5 - 1.0))):
            m.node_tree.nodes[name].outputs[0].default_value = float(v)


# ---------------------------------------------------------------- the garden itself
def _rock(mb, rng, r, seed, hero=False):
    """A tapering lump of cliff: strata, crags and a flat mossy top."""
    V, F = N._icosphere(6)
    crag = N.fbm(V * 2.4 + seed, 5, 100 + seed, ridged=True)
    fine = N.fbm(V * 9.0 + seed, 4, 200 + seed, ridged=True)
    P = V * (1 + 0.24 * crag + 0.07 * fine)[:, None]
    down = P[:, 2] < 0
    P[down, 2] *= 1.45 + 0.6 * np.clip(N.fbm(V[down] * 3.0, 3, 9 + seed) + 0.3, 0, 1)
    P[~down, 2] *= 0.10
    P[down, :2] *= (1 + P[down, 2] * 0.36)[:, None].clip(0.10, 1)
    step = 0.13
    led = P[:, 2] / step
    P[down, :2] *= (1 + 0.035 * np.sin(led[down] * TAU * 0.5) ** 8 + 0.05 * N.fbm(V[down] * 5.0, 3, 41 + seed))[:, None]
    if hero:
        # stacked beds of stone: each layer juts or recesses, with a dark undercut between them
        beds = np.random.default_rng(seed + 77).uniform(-1, 1, 64)
        zz = P[:, 2] / 0.095 + 1.3 * N.fbm(V * 1.7, 3, 61 + seed)
        k = np.floor(zz).astype(int) % 64
        frac = zz - np.floor(zz)
        jut = 1 + 0.085 * beds[k] - 0.11 * np.exp(-((frac - 0.06) / 0.09) ** 2)
        P[down, :2] *= jut[down, None]
    P *= r
    F = np.asarray(F)
    h = P[F].mean(1)[:, 2] + r * 0.14 * N.fbm(V[F].mean(1) * 4.0, 3, 21 + seed)
    green = h > -r * 0.14
    mb.add(P, F[green], "moss")
    mb.add(P, F[~green], "cliff")
    _ledges(mb, rng, r, P, F, ~green)
    if hero:
        _roots(mb, rng, r, P, F, ~green)
    mb.lathe([(r * 0.985, -0.02 * r), (r * 0.96, 0.06 * r), (r * 0.9, 0.095 * r), (0.1, 0.11 * r)], 48, "moss")


def _ledges(mb, rng, r, P, F, rock):
    """Hanging gardens on the cliff face: the lens passes close, so it must be alive, not a grey lump."""
    tri = P[F]
    cen = tri.mean(1)
    nrm = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    area = np.linalg.norm(nrm, axis=1)
    nrm = N.unit(nrm)
    nrm *= np.where((nrm[:, :2] * cen[:, :2]).sum(1) < 0, -1.0, 1.0)[:, None]
    w = area * rock * (cen[:, 2] > -r * 1.9)
    scale = math.sqrt(r / 20.0)
    for j, i in enumerate(rng.choice(len(F), size=int(r * 18), p=w / w.sum())):
        q = cen[i] + nrm[i] * 0.25
        mat = ("leaf_willow", "leaf_willow", "leaf_willow", "petal", "wisteria", "leaf_willow")[j % 6]
        k = 34
        cts = q + rng.normal(size=(k, 3)) * np.array([0.6, 0.6, 0.32]) * scale
        N.add_flowers(mb, cts, nrm[i] + rng.normal(size=(k, 3)) * 0.7 + [0, 0, 0.5], rng.uniform(0.26, 0.52, k) * scale, mat, rng,
                      heart=False, shape=N.LEAF if mat == "leaf_willow" else N.PETAL, petals=3 if mat == "leaf_willow" else 5)
        if j % 3 == 0:
            n = int(rng.integers(7, 15))
            u = np.linspace(0, 1, n)
            out = nrm[i] * [1, 1, 0]
            pts = q + out * (0.5 + 0.9 * np.sin(u * 1.5))[:, None] - np.outer(u * r * rng.uniform(0.14, 0.5), [0, 0, 1])
            mb.tube(pts, np.linspace(0.09, 0.02, n), 4, "leaf_willow")
            vm = ("wisteria", "leaf_willow", "petal_deep")[j % 9 // 3]
            c2 = np.repeat(pts[1:], 4, axis=0) + rng.normal(size=((n - 1) * 4, 3)) * 0.22
            N.add_flowers(mb, c2, rng.normal(size=c2.shape) + out, rng.uniform(0.16, 0.28, len(c2)), vm, rng, heart=False)


def _roots(mb, rng, r, P, F, rock):
    """Old roots that have found their way over the lip and down the stone, dividing as they hang."""
    cen = P[F].mean(1)
    cand = np.nonzero(rock & (cen[:, 2] > -r * 0.55) & (np.hypot(cen[:, 0], cen[:, 1]) > r * 0.55))[0]
    for i in rng.choice(cand, size=70):
        q = cen[i].copy()
        out = np.array([q[0], q[1], 0.0])
        out /= np.linalg.norm(out) + 1e-9
        length = r * rng.uniform(0.25, 1.05)
        n = 22
        u = np.linspace(0, 1, n)
        side = np.array([-out[1], out[0], 0.0])
        pts = (q + out * (0.35 + r * 0.06 * np.sin(u * 2.4))[:, None] - np.outer(u * length, [0, 0, 1])
               + side * (np.sin(u * rng.uniform(5, 11) + rng.uniform(0, 6)) * r * 0.022 * u)[:, None])
        rad = rng.uniform(0.09, 0.26)
        mb.tube(pts, np.linspace(rad, 0.02, n), 6, "bark_small")
        for _ in range(3):
            j = int(rng.integers(5, n - 3))
            d = side * rng.uniform(-1.2, 1.2) + out * rng.uniform(0, 0.4)
            br = pts[j] + np.outer(np.linspace(0, 1, 9), d) - np.outer(np.linspace(0, 1, 9) ** 1.6 * length * 0.3, [0, 0, 1])
            mb.tube(br, np.linspace(rad * 0.45, 0.012, 9), 4, "bark_small")


def _vines(mb, rng, r, leaf):
    """Curtains of wisteria, blossom and roots off the rim."""
    for i in range(int(r * 9)):
        a = rng.uniform(0, TAU)
        rr = r * rng.uniform(0.93, 1.05)
        length = r * rng.uniform(0.15, 0.85) ** 1.2
        n = max(4, int(length / 0.55))
        u = np.linspace(0, 1, n)
        sway = rng.normal(size=2) * 0.35
        pts = np.stack([rr * math.cos(a) + sway[0] * u * np.sin(u * 4 + i), rr * math.sin(a) + sway[1] * u * np.sin(u * 3 + i),
                        r * 0.05 - u * length], axis=1)
        mb.tube(pts, np.linspace(0.07, 0.02, n), 4, "bark_small" if i % 5 == 0 else "leaf_willow")
        kind = i % 4
        if kind == 3:
            continue
        mat = ("wisteria", "petal", "leaf_willow")[kind]
        cts = pts[1:] + rng.normal(size=(n - 1, 3)) * 0.18
        cts = np.repeat(cts, 3, axis=0) + rng.normal(size=((n - 1) * 3, 3)) * 0.22
        nrm = rng.normal(size=cts.shape) + np.array([math.cos(a), math.sin(a), 0]) * 1.2
        if mat == "leaf_willow":
            N.add_flowers(mb, cts, nrm, 0.2, mat, rng, heart=False, shape=N.LEAF, petals=3)
        else:
            N.add_flowers(mb, cts, nrm, rng.uniform(0.13, 0.2, len(cts)), mat, rng, heart=False)
    for i in range(14):                                       # twisting roots underneath
        a = rng.uniform(0, TAU)
        p = np.array([r * 0.6 * math.cos(a), r * 0.6 * math.sin(a), -r * 0.45])
        pts = [p]
        for k in range(10):
            p = p + [rng.normal() * r * 0.05 - p[0] * 0.04, rng.normal() * r * 0.05 - p[1] * 0.04, -r * rng.uniform(0.03, 0.1)]
            pts.append(p)
        mb.tube(np.array(pts), np.linspace(r * 0.025, 0.03, len(pts)), 6, "bark_small")


def _top(mb, rng, r, spill):
    """Pavilion, pond, little red bridge, lanterns, blossom and grass on the garden floor."""
    z = r * 0.1
    body, crown, cz, th = A.pagoda(3, r * 0.42, r * 0.15, detail=2, tile="tile_indigo")
    back = -np.array([math.cos(spill), math.sin(spill)])
    base = back * r * 0.34
    mb.box((base[0], base[1], z + 0.25), (r * 0.66, r * 0.66, 0.5), "stone_plain")
    mb.merge(body, loc=(base[0], base[1], z + 0.5))
    mb.merge(crown, loc=(base[0], base[1], z + 0.5 + cz))
    fwd = -back
    side = np.array([-fwd[1], fwd[0]])
    # stream from the pond to the lip
    for u in np.linspace(0.05, 1.0, 14):
        p = fwd * r * u
        mb.disc((p[0], p[1], z + 0.08), (0, 0, 1), r * (0.17 if u < 0.4 else 0.1), 18, "water")
    span = r * 0.46
    xs = np.linspace(-1, 1, 11)
    mid = fwd * r * 0.55
    for i in range(10):
        a = mid + side * span * 0.5 * xs[i]
        b = mid + side * span * 0.5 * xs[i + 1]
        za, zb = z + 0.3 + r * 0.09 * (1 - xs[i] ** 2), z + 0.3 + r * 0.09 * (1 - xs[i + 1] ** 2)
        mb.beam((a[0], a[1], za), (b[0], b[1], zb), r * 0.11, 0.16, "lacquer")
        for off in (-1, 1):
            pa, pb = a + fwd * off * r * 0.052, b + fwd * off * r * 0.052
            mb.beam((pa[0], pa[1], za + 0.62), (pb[0], pb[1], zb + 0.62), 0.09, 0.09, "lacquer")
            mb.box((pa[0], pa[1], za + 0.32), (0.11, 0.11, 0.64), "lacquer")
    for k in range(6):
        a = spill + math.pi * (0.35 + 0.26 * k)
        A.toro(mb, (r * 0.74 * math.cos(a), r * 0.74 * math.sin(a), z - 0.05), max(0.55, r * 0.055))
    trees = [N.sakura(rng, r * 0.46, mat="petal"), N.sakura(rng, r * 0.36, mat="petal_white"), N.pine(rng, r * 0.34),
             N.maple(rng, r * 0.3)]
    for k in range(13):
        a = spill + 0.55 + (TAU - 1.1) * k / 12
        rr = r * rng.uniform(0.62, 0.86)
        mb.merge(trees[int(rng.choice(4, p=[0.45, 0.25, 0.18, 0.12]))],
                 loc=(rr * math.cos(a), rr * math.sin(a), z - 0.2), rot=rng.uniform(0, TAU), scale=rng.uniform(0.75, 1.15))
    for _ in range(int(r * r * 2.2)):                         # grass tufts
        a, rr = rng.uniform(0, TAU), r * math.sqrt(rng.random()) * 0.97
        p = np.array([rr * math.cos(a), rr * math.sin(a), z - 0.1 - (rr / r) ** 6 * r * 0.05])
        for _ in range(4):
            tip = p + [rng.normal() * 0.22, rng.normal() * 0.22, rng.uniform(0.25, 0.6)]
            mb.tube([p, (p + tip) / 2 + [0, 0, 0.08], tip], [0.035, 0.025, 0.004], 3, "leaf_willow")
    cts = []
    for _ in range(int(r * 26)):
        a, rr = rng.uniform(0, TAU), r * math.sqrt(rng.random()) * 0.95
        cts.append((rr * math.cos(a), rr * math.sin(a), z + rng.uniform(0.05, 0.35)))
    N.add_flowers(mb, np.array(cts), rng.normal(size=(len(cts), 3)) * 0.4 + [0, 0, 1], 0.16, "petal_white", rng)
    # lanterns on chains under the lip
    for i in range(int(r * 1.7)):
        a = TAU * i / int(r * 1.7)
        p = (r * 1.02 * math.cos(a), r * 1.02 * math.sin(a), -r * 0.2 - 0.5 * (i % 3))
        mb.beam((p[0], p[1], -r * 0.02), p, 0.05, 0.05, "lacquer_black")
        A.chochin(mb, p, max(0.32, r * 0.032), max(0.75, r * 0.075), "lantern_red" if i % 3 else "lantern_white", r < 16)
    mb.torus((0, 0, -r * 0.04), r * 1.005, r * 0.02, 96, 8, "gold")
    mb.torus((0, 0, r * 0.012), r * 1.0, r * 0.012, 96, 6, "lacquer")


def _fall_path(spec, n):
    """Points down a waterfall from the lip to the water, thrown slightly outward."""
    x, y, z = spec["pos"]
    r, a = spec["r"], spec["spin"]
    lip = np.array([x + math.cos(a) * r * 0.99, y + math.sin(a) * r * 0.99, z + r * 0.09])
    u = np.linspace(0, 1, n)
    drop = lip[2] - C.WATER_Z
    out = np.array([math.cos(a), math.sin(a), 0.0])
    P = lip + out * (r * 0.28 * np.sqrt(u) + r * 0.05 * u)[:, None]
    P[:, 2] = lip[2] - drop * u ** 1.25
    return P, u, out


def _fall_mesh(spec, coll, name, rng):
    r = spec["r"]
    P, u, out = _fall_path(spec, 60)
    side = np.array([-out[1], out[0], 0.0])
    cols = 40
    v = np.linspace(-1, 1, cols)
    mb = MB()
    alphas = []
    fat = 1.35 if spec.get("hero") else 1.0
    for layer in range(3):
        width = (r * 0.19 + r * 0.22 * u ** 1.3) * (1.0, 0.7, 1.25)[layer] * fat
        wob = np.sin(u * 17 + layer * 2.0) * r * 0.012
        Q = P[:, None, :] + side[None, None, :] * (v[None, :] * width[:, None] + wob[:, None])[..., None]
        Q = Q + out[None, None, :] * ((layer - 1) * r * 0.025 + 0.02 * r * (1 - v ** 2))[None, :, None]
        mb.grid(Q, "fall2", smooth=True)
        al = (1 - np.abs(v) ** 2.2)[None, :] * np.clip(1.05 - 0.55 * u, 0, 1)[:, None] * (0.9, 1.0, 0.55)[layer]
        al = al * (0.78 + 0.34 * np.abs(np.sin(v * 9 + layer * 2.3)) * np.abs(np.sin(v * 23 + layer)))[None, :] * (1.15 if spec.get("hero") else 1.0)
        alphas.append(al.reshape(-1))
    ob = mb.to_object(name, coll)
    att = ob.data.attributes.new("a", "FLOAT", "POINT")
    att.data.foreach_set("value", np.concatenate(alphas).astype(np.float32))


def _card(n=1):
    """A unit disc card facing +Z (turned to the lens by whoever places it)."""
    mb = MB()
    u = np.linspace(-1, 1, 2)
    U, V = np.meshgrid(u, u, indexing="ij")
    mb.grid(np.stack([U, V, np.zeros_like(U)], axis=-1), "puff" if n else "mist", smooth=False)
    return mb


def build(coll, rng, info, log=print):
    _soft_puff("puff", (1.0, 1.0, 1.0), 2.05, 0.46)
    _soft_puff("mist", (0.92, 0.97, 1.0), 1.05, 0.4)
    m, nt, out = mats._new("droplet")
    b = nt.nodes.new("ShaderNodeBsdfPrincipled")
    b.inputs["Base Color"].default_value = (0.85, 0.93, 1.0, 1)
    b.inputs["Roughness"].default_value = 0.08
    b.inputs["Emission Color"].default_value = (0.75, 0.9, 1.0, 1)
    b.inputs["Emission Strength"].default_value = 0.45
    nt.links.new(b.outputs[0], out.inputs["Surface"])

    drops = lib.library("drop_kit")
    d = MB()
    d.sphere((0, 0, 0), 1.0, 6, 4, "droplet")
    d.to_object("00_drop", drops)
    puffs = lib.library("mist_kit")
    _card(0).to_object("00_mist", puffs)
    clouds = lib.library("cloud_kit")
    _card(1).to_object("00_cloud", clouds)

    for i, (name, spec) in enumerate(C.GARDENS.items()):
        r = spec["r"]
        g = np.random.default_rng(1000 + i)
        mb = MB()
        _rock(mb, g, r, 3 + i * 5, spec.get("hero", False))
        _vines(mb, g, r, "wisteria")
        _top(mb, g, r, spec["spin"])
        mb.to_object(f"garden_{name}", coll, loc=spec["pos"])
        # light thrown back up from the city and the water, so the rock underneath is never a black lump
        lamp = bpy.data.lights.new(f"bounce_{name}", "AREA")
        lamp.shape = "DISK"
        lamp.size = r * 2.0
        lamp.energy = 42.0 * r * r
        lamp.color = (0.72, 0.85, 1.0)
        ob = bpy.data.objects.new(f"bounce_{name}", lamp)
        coll.objects.link(ob)
        ob.location = (spec["pos"][0], spec["pos"][1], spec["pos"][2] - r * 2.6)
        ob.rotation_euler = (math.pi, 0.0, 0.0)
        ob.visible_camera = False
        ob.visible_glossy = False
        if name == "falls":
            fill = bpy.data.lights.new("cliff_fill", "AREA")
            fill.shape = "DISK"
            fill.size = r * 1.4
            fill.energy = 26.0 * r * r
            fill.color = (0.93, 0.95, 1.0)
            fo = bpy.data.objects.new("cliff_fill", fill)
            coll.objects.link(fo)
            at_ = Vector(spec["pos"]) + Vector((r * 2.1, -r * 1.3, -r * 0.2))
            fo.location = at_
            fo.rotation_euler = (Vector(spec["pos"]) + Vector((0, 0, -r * 0.6)) - at_).to_track_quat("-Z", "Y").to_euler()
            fo.visible_camera = False
            fo.visible_glossy = False
        if spec["fall"]:
            _fall_mesh(spec, coll, f"fall_{name}", g)
            sc = lib.Scatter(f"spray_{name}", drops, N_SPRAY, coll)
            sc.ob.visible_shadow = False
            P, _, _ = _fall_path(spec, 4)
            sc2 = lib.Scatter(f"mist_{name}", puffs, 70, coll)
            for o in (sc.ob, sc2.ob):
                o.visible_shadow = False
                o.visible_diffuse = False
        log(f"    garden {name}")

    # the rainbow hangs in the spray of the big fall, facing the lens as it dives past
    spec = C.GARDENS["falls"]
    P, _, out = _fall_path(spec, 40)
    centre = P[30] + out * spec["r"] * 0.1
    d = np.load(C.CACHE / "camera.npz")
    eye = d["pos"][int(4.7 * C.FPS * 4)]
    r0, r1 = 23.0, 30.0
    _rainbow_material(r0, r1)
    mb = MB()
    th = np.linspace(math.radians(6), math.radians(174), 90)
    rr = np.linspace(r0, r1, 8)
    T, R = np.meshgrid(th, rr, indexing="ij")
    mb.grid(np.stack([R * np.cos(T), R * np.sin(T), np.zeros_like(T)], axis=-1), "rainbow", smooth=True)
    ob = mb.to_object("rainbow", coll, loc=tuple(centre - np.array([0, 0, 6.0])))
    facing = Vector(tuple(eye - centre))
    facing.z *= 0.25
    ob.rotation_euler = facing.to_track_quat("Z", "Y").to_euler()
    ob.visible_shadow = False
    ob.visible_diffuse = False

    sc = lib.Scatter("cloud", clouds, N_CLOUD, coll)
    sc.ob.visible_shadow = False
    sc.ob.visible_diffuse = False
    sc.ob.visible_glossy = False


# ---------------------------------------------------------------- per frame
def _data():
    if "cam" not in STATE:
        STATE["cam"] = dict(np.load(C.CACHE / "camera.npz"))
        rng = np.random.default_rng(64)
        STATE["spray"] = {k: (rng.random(N_SPRAY), rng.normal(size=(N_SPRAY, 3)), rng.random(N_SPRAY)) for k in C.GARDENS}
        STATE["mist"] = {k: (rng.random(70), rng.normal(size=(70, 3)), rng.random(70)) for k in C.GARDENS}
        # banks in the four corners, never over the middle: (sx, sy) in frame half-widths and half-heights
        spots = np.array([(-1.06, -1.18), (-0.66, -1.42), (-1.26, -0.56), (-1.36, -1.30), (-0.82, -1.24),
                          (1.08, -1.16), (0.70, -1.42), (1.28, -0.52), (1.38, -1.28),
                          (-1.08, 1.02), (-0.72, 1.22), (-1.26, 0.56), (-1.32, 1.20), (-0.86, 0.98),
                          (1.12, 1.08), (0.82, 1.26), (1.28, 0.66), (1.36, 1.24)])
        STATE["cloud"] = dict(spot=spots, d0=rng.uniform(11.0, 24.0, N_CLOUD), size=rng.uniform(0.46, 0.72, N_CLOUD),
                              roll=rng.uniform(-0.35, 0.35, N_CLOUD))
    return STATE


def cam_frame(t):
    c = _data()["cam"]
    i = int(round((t % C.DUR) * C.FPS * 4)) % len(c["times"])
    f, u = c["fwd"][i], c["up"][i]
    return c["pos"][i], np.cross(f, u), u, f, Quaternion([float(v) for v in c["quat"][i]])


def _spray(t, bf):
    d = _data()
    pos_cam = cam_frame(t)[0]
    for name, spec in C.GARDENS.items():
        if not spec["fall"]:
            continue
        r = spec["r"]
        phase, jit, sz = d["spray"][name]
        P, u, out = _fall_path(spec, 120)
        side = np.array([-out[1], out[0], 0.0])
        drop = P[0, 2] - P[-1, 2]
        rate = max(1, int(round(C.DUR / max(1.0, math.sqrt(2 * drop / 26.0))))) / C.DUR   # whole falls per film

        def at(tt):
            k = (phase + tt * rate) % 1.0
            idx = np.clip(k * 119, 0, 119)
            i0 = np.floor(idx).astype(int)
            f = (idx - i0)[:, None]
            Q = P[i0] * (1 - f) + P[np.minimum(i0 + 1, 119)] * f
            w = r * (0.12 + 0.19 * k)
            Q = Q + side * (jit[:, 0] * w * 0.65)[:, None] + out * (np.abs(jit[:, 1]) * w * 0.3)[:, None]
            Q[:, 2] += jit[:, 2] * 0.9
            # near the bottom, drops bounce back up as spray
            splash = np.clip((k - 0.86) / 0.14, 0, 1)
            Q = Q + (out * np.abs(jit[:, 0:1]) * 1.0 + side * jit[:, 1:2]) * (splash * r * 0.3)[:, None]
            Q[:, 2] += np.sin(splash * math.pi) * r * 0.22 * np.abs(jit[:, 2])
            return Q, k

        Q, k = at(t)
        h = 0.25 / C.FPS
        Qa, ka = at(t - h)
        Qb, kb = at(t + h)
        vel = (Qb - Qa) / (2 * h * C.FPS)
        vel[np.abs(kb - ka) > 0.5] = 0
        dist = np.linalg.norm(Q - pos_cam, axis=1)
        size = (0.025 + 0.085 * sz ** 3) * np.clip(dist / 40.0, 0.6, 1.6) * np.clip(k / 0.04, 0, 1)
        sc = STATE["sc"][f"spray_{name}"]
        sc.set(pos=Q, idx=np.zeros(N_SPRAY, int), rot=np.zeros((N_SPRAY, 3)),
               scl=np.stack([size, size, size * 2.4], axis=1), vel=vel, spin=np.zeros((N_SPRAY, 3)))
        sc.set_f0(bf)

        # mist rolling where the water lands, and thin veils part way down
        phase, jit, sz = d["mist"][name]
        n = len(phase)
        life = (phase + t * (8 / C.DUR)) % 1.0
        foot = P[-1]
        M = foot + jit * np.array([0.22, 0.22, 0.05]) * r + out * (life * r * 0.5)[:, None]
        M[:, 2] = np.abs(M[:, 2] - foot[2]) * 0.4 + life * r * 0.45
        high = np.arange(n) >= 48
        idx = (40 + (phase * 70).astype(int)) % 120
        M[high] = P[idx[high]] + jit[high] * r * 0.09
        size = r * (0.2 + 0.3 * sz) * (0.5 + life) * np.sin(life * math.pi) ** 0.5
        if not spec.get("hero"):                                # far falls keep only a low cloud at the foot: veils read as smoke
            size = size * np.where(high, 0.0, 0.5)
        eul = cam_frame(t)[4].to_euler()
        sc = STATE["sc"][f"mist_{name}"]
        sc.set(pos=M, idx=np.zeros(n, int), rot=np.tile(np.array(eul), (n, 1)), scl=np.stack([size] * 3, axis=1),
               vel=np.zeros((n, 3)), spin=np.zeros((n, 3)))
        sc.set_f0(bf)


def _cloud(t, bf):
    """Soft banks just outside the corners of the frame, close to the lens. The lens passes through them in the first
    half second and meets them again in the last one, so the film loops. Frame 0 is the thumbnail, so it stays clear."""
    d = _data()["cloud"]
    sc = STATE["sc"]["cloud"]
    w = t if t < 2.0 else t - C.DUR
    sc.ob.hide_render = not (-1.1 < w < 0.8)
    if sc.ob.hide_render:
        return
    n = N_CLOUD
    lens = _data()["cam"]["lens"]

    def at(tt):
        ww = tt if tt < 2.0 else tt - C.DUR
        pos, right, up, fwd, _ = cam_frame(tt)
        spread = float(np.interp(ww, [-1.1, -0.5, 0.0, 0.2, 0.75], [2.2, 1.78, 1.52, 1.68, 2.2]))
        half = 18.0 / float(lens[int(round((tt % C.DUR) * C.FPS * 4)) % len(lens)])
        depth = d["d0"] - 5.0 * ww
        x = d["spot"][:, 0] * spread * depth * half
        y = d["spot"][:, 1] * spread * depth * half * 9 / 16
        return pos + right * x[:, None] + up * y[:, None] + fwd * depth[:, None], depth * half

    P, halfw = at(t)
    h = 0.25 / C.FPS
    vel = (at(t + h)[0] - at(t - h)[0]) / (2 * h * C.FPS)
    q = cam_frame(t)[4]
    rot = np.array([(q @ Quaternion((0, 0, 1), float(a))).to_euler() for a in d["roll"]])
    size = d["size"] * halfw * 0.78 * C.smooth(-1.1, -0.85, w) * (1 - C.smooth(0.55, 0.8, w))
    sc.set(pos=P, idx=np.zeros(n, int), rot=rot, scl=np.stack([size * 1.3, size * 0.82, size], axis=1), vel=vel,
           spin=np.zeros((n, 3)))
    sc.set_f0(bf)


def apply(t, bf):
    if "sc" not in STATE:
        names = [f"{p}_{n}" for n, s in C.GARDENS.items() if s["fall"] for p in ("spray", "mist")] + ["cloud"]
        STATE["sc"] = {k: lib.attach(bpy.data.objects[k]) for k in names}
    set_time(t)
    _spray(t, bf)
    _cloud(t, bf)
