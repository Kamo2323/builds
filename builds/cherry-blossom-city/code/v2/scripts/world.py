"""Land and water: ground blocks cut by canals, the snow peak, wooded hills and floating gardens."""
from __future__ import annotations

import math

import bpy
from mathutils import Vector
import numpy as np

import config as C
import kit_arch as A
import kit_nature as N
import lib
import mats
from lib import MB, TAU

CITY_X = (-1100.0, 1100.0)
CITY_Y = (-1000.0, 1150.0)


def canal_strips():
    """(x0,x1,y0,y1) rectangles of open water (the river is separate, it bends)."""
    s = [(-C.CANAL_HALF, C.CANAL_HALF, CITY_Y[0], C.CANAL_Y1)]
    for x in C.SIDE_CANALS:
        s.append((x - C.SIDE_HALF, x + C.SIDE_HALF, CITY_Y[0], 430.0))
    for y in C.CROSS_CANALS:
        s.append((CITY_X[0], CITY_X[1], y - C.SIDE_HALF, y + C.SIDE_HALF))
    # ring pond around the giant tree
    s.append((-58.0, 58.0, 196.0, 222.0))
    s.append((-78.0, -52.0, 196.0, 344.0))
    s.append((52.0, 78.0, 196.0, 344.0))
    s.append((-58.0, 58.0, 322.0, 344.0))
    s.extend(C.PONDS)
    return s


_STRIPS = None


def is_water(x, y):
    global _STRIPS
    if _STRIPS is None:
        _STRIPS = canal_strips()
    if abs(x - C.river_x(y)) < C.RIVER_W / 2:
        return True
    for x0, x1, y0, y1 in _STRIPS:
        if x0 < x < x1 and y0 < y < y1:
            return True
    return False


def _water_spans(strips, ym, y0, y1):
    """Water across one thin row, as ((xa at y0, xa at y1), (xb at y0, xb at y1), xa mid, xb mid), merged."""
    spans = [((x0, x0), (x1, x1), x0, x1) for x0, x1, a, b in strips if a < ym < b]
    h = C.RIVER_W / 2
    r0, r1, rm = C.river_x(y0), C.river_x(y1), C.river_x(ym)
    spans.append(((r0 - h, r1 - h), (r0 + h, r1 + h), rm - h, rm + h))
    spans.sort(key=lambda s: s[2])
    out = [list(spans[0])]
    for s in spans[1:]:
        last = out[-1]
        if s[2] <= last[3]:
            if s[3] > last[3]:
                last[1], last[3] = s[1], s[3]
        else:
            out.append(list(s))
    return out


def _land_at(spans, end):
    """Land intervals along one edge of a row (end 0 = south edge, 1 = north edge)."""
    out, x = [], CITY_X[0]
    for a, b, _, _ in spans:
        if a[end] > x:
            out.append((x, a[end]))
        x = max(x, b[end])
    if CITY_X[1] > x:
        out.append((x, CITY_X[1]))
    return out


def _subtract(a, b):
    """Parts of intervals a not covered by intervals b."""
    out = []
    for x0, x1 in a:
        x = x0
        for u0, u1 in b:
            if u1 <= x or u0 >= x1:
                continue
            if u0 > x:
                out.append((x, u0))
            x = max(x, u1)
        if x < x1:
            out.append((x, x1))
    return [(u, v) for u, v in out if v - u > 0.05]


def _quay(mb, a, b, out_dir):
    """Wall, coping stones and (near the flight) a red rail along one water edge; out_dir points into the water."""
    z = C.BANK_Z
    (ax, ay), (bx, by) = a, b
    mb.poly([(ax, ay, -3.0), (bx, by, -3.0), (bx, by, z), (ax, ay, z)], "stone_wall")
    mb.beam((ax, ay, z + 0.1), (bx, by, z + 0.1), 0.75, 0.24, "stone_plain")
    L = math.hypot(bx - ax, by - ay)
    cx, cy = (ax + bx) / 2, (ay + by) / 2
    if not (abs(cx) < 120 and -520 < cy < 360) or L < 2:
        return
    ix, iy = -out_dir[0] * 0.55, -out_dir[1] * 0.55
    n = max(1, int(L / 2.4))
    for k in range(n + 1):
        px, py = ax + (bx - ax) * k / n + ix, ay + (by - ay) * k / n + iy
        mb.box((px, py, z + 0.6), (0.16, 0.16, 0.9), "lacquer")
        mb.box((px, py, z + 1.09), (0.2, 0.2, 0.1), "gold")
    for zz in (0.95, 0.62):
        mb.beam((ax + ix, ay + iy, z + zz), (bx + ix, by + iy, z + zz), 0.09, 0.09, "lacquer")


def ground(coll):
    strips = canal_strips()
    ys = {CITY_Y[0], CITY_Y[1]}
    ys.update(v for s in strips for v in s[2:] if CITY_Y[0] <= v <= CITY_Y[1])
    ys.update(float(v) for v in np.arange(CITY_Y[0], CITY_Y[1], 8.0))
    ys = sorted(ys)
    mb = MB()
    z = C.BANK_Z
    prev = None
    for y0, y1 in zip(ys[:-1], ys[1:]):
        if y1 - y0 < 1e-3:
            continue
        spans = _water_spans(strips, (y0 + y1) / 2, y0, y1)
        # land between the water, as quads whose sides follow the banks
        left = (CITY_X[0], CITY_X[0])
        for a, b, _, _ in spans:
            if a[0] > left[0] + 0.05 or a[1] > left[1] + 0.05:
                mb.poly([(left[0], y0, z), (a[0], y0, z), (a[1], y1, z), (left[1], y1, z)], "stone_paving")
            left = b
        mb.poly([(left[0], y0, z), (CITY_X[1], y0, z), (CITY_X[1], y1, z), (left[1], y1, z)], "stone_paving")
        for a, b, _, _ in spans:
            _quay(mb, (a[0], y0), (a[1], y1), (1, 0))
            _quay(mb, (b[1], y1), (b[0], y0), (-1, 0))
        # walls across, where the row below and this row disagree about land and water
        here = _land_at(spans, 0)
        if prev is not None:
            for u, v in _subtract(prev, here):
                _quay(mb, (v, y0), (u, y0), (0, 1))
            for u, v in _subtract(here, prev):
                _quay(mb, (u, y0), (v, y0), (0, -1))
        prev = _land_at(spans, 1)
    mb.to_object("ground", coll)
    w = MB()
    w.poly([(CITY_X[0] - 40, CITY_Y[0] - 40, C.WATER_Z), (CITY_X[1] + 40, CITY_Y[0] - 40, C.WATER_Z),
            (CITY_X[1] + 40, CITY_Y[1], C.WATER_Z), (CITY_X[0] - 40, CITY_Y[1], C.WATER_Z)], "water")
    w.poly([(CITY_X[0] - 40, CITY_Y[0] - 40, -3.2), (CITY_X[1] + 40, CITY_Y[0] - 40, -3.2),
            (CITY_X[1] + 40, CITY_Y[1], -3.2), (CITY_X[0] - 40, CITY_Y[1], -3.2)], "stone_plain")
    w.to_object("water_surface", coll)
    # outer apron: rice-green plain out to the hills
    p = MB()
    zz = C.BANK_Z - 0.15
    for x0, x1, y0, y1 in ((-9000, CITY_X[0], -9000, 9000), (CITY_X[1], 9000, -9000, 9000),
                           (CITY_X[0], CITY_X[1], -9000, CITY_Y[0]), (CITY_X[0], CITY_X[1], CITY_Y[1], 9000)):
        p.poly([(x0, y0, zz), (x1, y0, zz), (x1, y1, zz), (x0, y1, zz)], "fields")
    p.to_object("plain", coll)


def embankment(coll, rng):
    """Close detail on the canal walls the flight skims: coursed stone blocks, a wet moss line, weeds and steps."""
    mb = MB()
    stairs = [(-1, -126.0), (1, -72.0), (-1, -24.0), (1, 22.0)]
    for side in (-1, 1):
        x = side * C.CANAL_HALF
        for row, (zc, h) in enumerate(((0.33, 0.62), (0.97, 0.62), (1.62, 0.62))):
            y = -200.0 + row * 0.7
            while y < 140.0:
                ln = rng.uniform(1.1, 2.4)
                out = rng.uniform(0.04, 0.2)
                mb.box((x - side * out / 2, y + ln / 2, zc), (out + 0.1, ln - 0.07, h - 0.06),
                       "stone_plain" if rng.random() < 0.8 else "moss")
                y += ln
        for y in np.arange(-200.0, 140.0, 0.9):
            if rng.random() < 0.55:
                mb.box((x - side * 0.2, y, 0.06), (0.16, rng.uniform(0.5, 1.0), rng.uniform(0.06, 0.2)), "moss")
    for side, y in stairs:
        x = side * C.CANAL_HALF
        for k in range(7):
            mb.box((x - side * (0.55 + 0.12), y + k * 0.62, 2.05 - k * 0.3), (1.5, 0.66, 0.34), "stone_plain")
    # reeds and iris at the foot of the walls
    for side in (-1, 1):
        for _ in range(150):
            y = rng.uniform(-190.0, 130.0)
            x = side * (C.CANAL_HALF - rng.uniform(0.35, 1.0))
            for _ in range(int(rng.integers(5, 11))):
                bx, by = x + rng.normal() * 0.18, y + rng.normal() * 0.35
                top = (bx + rng.normal() * 0.25, by + rng.normal() * 0.25, rng.uniform(0.5, 1.3))
                mb.tube([(bx, by, -0.1), ((bx + top[0]) / 2, (by + top[1]) / 2, top[2] * 0.62), top],
                        [0.03, 0.022, 0.003], 4, "leaf_willow")
                if rng.random() < 0.12:
                    mb.sphere(top, 0.07, 6, 4, "wisteria" if side > 0 else "petal_white")
    mb.to_object("embankment", coll)


def river_bridges(coll):
    mb = MB()
    parts = A.bridge_parts(span=C.RIVER_W + 12.0, width=8.0, rise=7.5)
    for y in C.RIVER_BRIDGES:
        x = C.river_x(y)
        for _, m, c in parts:
            mb.merge(m, loc=(x + c[0], y + c[1], c[2]))
    mb.to_object("river_bridges", coll)


# ---------------------------------------------------------------- mountain and hills
def _mountain_material():
    m, nt, out = mats._new("mountain")
    N_, L = nt.nodes.new, nt.links.new
    b = N_("ShaderNodeBsdfPrincipled")
    L(b.outputs[0], out.inputs["Surface"])
    geo = N_("ShaderNodeNewGeometry")
    sep = N_("ShaderNodeSeparateXYZ")
    L(geo.outputs["Position"], sep.inputs[0])
    nsep = N_("ShaderNodeSeparateXYZ")
    L(geo.outputs["True Normal"], nsep.inputs[0])
    nz = N_("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 0.008
    nz.inputs["Detail"].default_value = 8.0
    nz.inputs["Roughness"].default_value = 0.65
    L(geo.outputs["Position"], nz.inputs["Vector"])
    streak = N_("ShaderNodeMapping")
    streak.inputs["Scale"].default_value = (0.02, 0.02, 0.0025)
    L(geo.outputs["Position"], streak.inputs["Vector"])
    nz2 = N_("ShaderNodeTexNoise")
    nz2.inputs["Scale"].default_value = 1.0
    nz2.inputs["Detail"].default_value = 6.0
    L(streak.outputs[0], nz2.inputs["Vector"])
    # snow where high, broken into gullies by stretched noise and by steepness
    h = mats._math(nt, "DIVIDE", sep.outputs["Z"], C.PEAK_H)
    s = mats._math(nt, "ADD", h, mats._math(nt, "MULTIPLY", mats._math(nt, "SUBTRACT", nz.outputs["Fac"], 0.5), 0.45))
    s = mats._math(nt, "ADD", s, mats._math(nt, "MULTIPLY", mats._math(nt, "SUBTRACT", nz2.outputs["Fac"], 0.5), 1.1))
    s = mats._math(nt, "ADD", s, mats._math(nt, "MULTIPLY", mats._math(nt, "SUBTRACT", nsep.outputs["Z"], 0.6), 0.45))
    snow = mats._math(nt, "MULTIPLY", mats._math(nt, "SUBTRACT", s, 0.40), 9.0, clamp=True)
    rock = mats._mix_rgb(nt, "MIX", nz2.outputs["Fac"], (0.035, 0.05, 0.095), (0.11, 0.11, 0.16))
    forest = mats._mix_rgb(nt, "MIX", nz.outputs["Fac"], (0.012, 0.05, 0.045), (0.04, 0.10, 0.06))
    low = mats._math(nt, "MULTIPLY", mats._math(nt, "SUBTRACT", 0.3, h), 6.0, clamp=True)
    col = mats._mix_rgb(nt, "MIX", low, rock, forest)
    col = mats._mix_rgb(nt, "MIX", snow, col, (0.86, 0.88, 0.95))
    L(col, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.65


def mountain(coll):
    _mountain_material()
    px, py, _ = C.PEAK_POS

    def peak(cx, cy, H, R, seed, name, na=560, nr=260):
        th = np.linspace(0, TAU, na + 1)
        rr = np.linspace(0, 1, nr + 1) ** 1.25
        T, Rr = np.meshgrid(th, rr, indexing="ij")
        ct, st = np.cos(T), np.sin(T)
        rad = Rr * R
        X, Y = ct * rad, st * rad
        p = np.stack([X.ravel(), Y.ravel(), np.zeros(X.size)], axis=1)
        ridge = N.fbm(np.stack([ct.ravel() * 3.2, st.ravel() * 3.2, Rr.ravel() * 1.3], axis=1), 5, seed, ridged=True)
        fine = N.fbm(p / (R * 0.11), 6, seed + 3, ridged=True)
        prof = (1 - Rr.ravel()) ** 1.75
        z = H * prof * (1 + 0.34 * ridge * np.clip(Rr.ravel() * 4, 0, 1) * (1 - 0.3 * Rr.ravel()))
        z += H * 0.085 * fine * np.clip(prof * 2.2, 0, 1) * np.clip(Rr.ravel() * 9, 0.15, 1)
        z[Rr.ravel() >= 0.999] = -10
        P = np.stack([X.ravel() + cx, Y.ravel() + cy, z], axis=1).reshape(na + 1, nr + 1, 3)
        mb = MB()
        mb.grid(P, "mountain", smooth=True, flip=True)
        mb.to_object(name, coll)

    peak(px, py, C.PEAK_H, 2500.0, 11, "peak")
    peak(px + 820, py + 250, C.PEAK_H * 0.62, 1500.0, 23, "peak_shoulder", 420, 180)
    peak(px - 2100, py - 200, C.PEAK_H * 0.42, 1600.0, 31, "peak_far_w", 300, 120)
    peak(px + 2600, py - 500, C.PEAK_H * 0.36, 1500.0, 47, "peak_far_e", 300, 120)
    far_ridges(coll)


def far_ridges(coll):
    """Two ragged ranges all the way round, so the plain never ends in a straight line against the sky."""
    for k, (r0, r1, h, seed) in enumerate(((2900.0, 4100.0, 250.0, 61), (4000.0, 5600.0, 520.0, 83))):
        th = np.linspace(0, TAU, 1081)
        t = np.linspace(0, 1, 72)
        T, S = np.meshgrid(th, t, indexing="ij")
        ct, st = np.cos(T).ravel(), np.sin(T).ravel()
        rad = r0 + (r1 - r0) * S.ravel()
        q = np.stack([ct * 7.0, st * 7.0, S.ravel() * 2.0], axis=1)
        crest = np.clip(0.60 + 0.8 * N.fbm(q * 0.8, 4, seed) + 0.16 * N.fbm(q * 3.0, 4, seed + 1, ridged=True), 0.22, 1.2)
        z = h * crest * np.sin(math.pi * S.ravel()) ** 1.2 + h * 0.10 * N.fbm(q * 11.0, 3, seed + 2) * np.sin(math.pi * S.ravel())
        ground = np.stack([ct * rad, st * rad, np.zeros_like(rad)], axis=1)
        spur = N.fbm(ground / 330.0, 4, seed + 3, ridged=True)           # spurs and gullies, so no slope reads as a flat sheet
        z = z * (0.80 + 0.30 * spur) + h * 0.055 * N.fbm(ground / 105.0, 3, seed + 4, ridged=True) * np.sin(math.pi * S.ravel()) ** 0.7
        z -= 4.0
        P = np.stack([ct * rad, st * rad + 150.0, z], axis=1).reshape(len(th), len(t), 3)
        mb = MB()
        mb.grid(P, "mountain", smooth=True, flip=True)
        mb.to_object(f"far_range{k}", coll)


def hill_points(rng):
    """Wooded ridges around the city. Returns the meshes' height function and tree positions."""
    hills = []
    for i in range(34):
        a = TAU * i / 34 + rng.uniform(-0.08, 0.08)
        r = rng.uniform(1400, 2100)
        hx, hy = r * math.sin(a) * 1.05, r * math.cos(a) * 1.0 + 150
        if abs(hx) < 500 and hy > 1100:
            hy += 500
        hills.append((hx, hy, rng.uniform(60, 190), rng.uniform(260, 520)))
    return hills


def hills(coll, rng):
    spec = hill_points(rng)
    trees = []
    for i, (hx, hy, H, R) in enumerate(spec):
        na, nr = 56, 18
        th = np.linspace(0, TAU, na + 1)
        rr = np.linspace(0, 1, nr + 1)
        T, Rr = np.meshgrid(th, rr, indexing="ij")
        X, Y = np.cos(T) * Rr * R, np.sin(T) * Rr * R
        p = np.stack([X.ravel() + hx, Y.ravel() + hy, np.zeros(X.size)], axis=1)
        z = H * np.clip(1 - Rr.ravel() ** 2, 0, 1) ** 1.4 * (1 + 0.45 * N.fbm(p / 130.0, 4, i)) - 2.0
        P = np.stack([p[:, 0], p[:, 1], z], axis=1).reshape(na + 1, nr + 1, 3)
        mb = MB()
        mb.grid(P, "forest_floor", smooth=True, flip=True)
        mb.to_object(f"hill{i}", coll)
        m = 1100
        u, v = rng.integers(0, na, m), rng.integers(1, nr, m)
        pts = P[u, v] + rng.normal(size=(m, 3)) * [9, 9, 0]
        trees.extend(pts)
    return np.array(trees)


def _fields_material():
    """Open country seen from above: meadows that run into one another along flowing lines, drifts of blossom and
    curved rows of planting. No hard patchwork."""
    m, nt, out = mats._new("fields")
    N_, L = nt.nodes.new, nt.links.new
    geo = N_("ShaderNodeNewGeometry")

    def noise(scale, detail, rough, vec):
        nz = N_("ShaderNodeTexNoise")
        nz.inputs["Scale"].default_value = scale
        nz.inputs["Detail"].default_value = detail
        nz.inputs["Roughness"].default_value = rough
        L(vec, nz.inputs["Vector"])
        return nz.outputs["Fac"]

    warp = N_("ShaderNodeVectorMath")
    warp.operation = "SCALE"
    lift = N_("ShaderNodeCombineXYZ")
    lift.inputs[0].default_value = lift.inputs[1].default_value = 1.0
    bend = mats._math(nt, "MULTIPLY", mats._math(nt, "SUBTRACT", noise(0.0035, 3.0, 0.5, geo.outputs["Position"]), 0.5), 420.0)
    L(bend, lift.inputs[0])
    L(mats._math(nt, "MULTIPLY", bend, -0.7), lift.inputs[1])
    add = N_("ShaderNodeVectorMath")
    add.operation = "ADD"
    L(geo.outputs["Position"], add.inputs[0])
    L(lift.outputs[0], add.inputs[1])
    ramp = N_("ShaderNodeValToRGB")
    els = ramp.color_ramp.elements
    els[0].position, els[0].color = 0.34, (0.018, 0.070, 0.030, 1)
    els[1].position, els[1].color = 0.66, (0.150, 0.160, 0.048, 1)
    for pos, col in ((0.43, (0.050, 0.130, 0.034, 1)), (0.50, (0.028, 0.098, 0.050, 1)), (0.57, (0.090, 0.155, 0.040, 1))):
        e = ramp.color_ramp.elements.new(pos)
        e.color = col
    L(noise(0.0085, 3.0, 0.55, add.outputs[0]), ramp.inputs["Fac"])
    rows = mats._math(nt, "SINE", mats._math(nt, "MULTIPLY", noise(0.0085, 2.0, 0.4, add.outputs[0]), 420.0))
    col = mats._mix_rgb(nt, "MULTIPLY", 1.0, ramp.outputs["Color"],
                        mats._mix_rgb(nt, "MIX", mats._math(nt, "ADD", mats._math(nt, "MULTIPLY", rows, 0.5), 0.5),
                                      (0.86, 0.86, 0.86), (1.14, 1.14, 1.14)))
    drift = mats._math(nt, "MULTIPLY", mats._math(nt, "SUBTRACT", noise(0.011, 6.0, 0.7, add.outputs[0]), 0.60), 9.0, clamp=True)
    col = mats._mix_rgb(nt, "MIX", drift, col, (0.46, 0.20, 0.25))
    col = mats._mix_rgb(nt, "MULTIPLY", 1.0, col,
                        mats._mix_rgb(nt, "MIX", noise(0.11, 6.0, 0.6, geo.outputs["Position"]), (0.6, 0.6, 0.6), (1.35, 1.35, 1.35)))
    b = N_("ShaderNodeBsdfPrincipled")
    L(col, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.85
    L(b.outputs[0], out.inputs["Surface"])


def forest(rng, count=44000):
    """Woods in clumps across the plain between the city and the hills."""
    a, r = rng.uniform(0, TAU, count * 3), np.sqrt(rng.uniform(900.0 ** 2, 2900.0 ** 2, count * 3))
    p = np.stack([r * np.sin(a), r * np.cos(a) + 100.0, np.full(count * 3, C.BANK_Z - 0.3)], axis=1)
    out = (np.abs(p[:, 0]) > CITY_X[1] + 10) | (p[:, 1] > CITY_Y[1] + 10) | (p[:, 1] < CITY_Y[0] - 10)
    clump = N.fbm(p * (1.0 / 170.0), 3, 61) > 0.02
    return p[out & clump][:count]


# ---------------------------------------------------------------- floating gardens
def _waterfall_material():
    m, nt, out = mats._new("waterfall")
    N_, L = nt.nodes.new, nt.links.new
    geo = N_("ShaderNodeNewGeometry")
    t = N_("ShaderNodeValue")
    t.name = "T"
    mp = N_("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (1.05, 1.05, 0.05)
    L(geo.outputs["Position"], mp.inputs["Vector"])
    cmb = N_("ShaderNodeCombineXYZ")
    L(mats._math(nt, "MULTIPLY", t.outputs[0], 1.6), cmb.inputs["Z"])
    add = N_("ShaderNodeVectorMath")
    add.operation = "ADD"
    L(mp.outputs[0], add.inputs[0])
    L(cmb.outputs[0], add.inputs[1])
    nz = N_("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 1.0
    nz.inputs["Detail"].default_value = 4.0
    L(add.outputs[0], nz.inputs["Vector"])
    alpha = mats._math(nt, "MULTIPLY", mats._math(nt, "SUBTRACT", nz.outputs["Fac"], 0.50), 4.0, clamp=True)
    tr = N_("ShaderNodeBsdfTransparent")
    d = N_("ShaderNodeBsdfDiffuse")
    d.inputs["Color"].default_value = (0.62, 0.75, 0.86, 1)
    em = N_("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0.5, 0.78, 0.95, 1)
    em.inputs["Strength"].default_value = 0.28
    ng_ = N_("ShaderNodeGroup")
    ng_.node_tree = mats.night_group()
    L(mats._math(nt, "SUBTRACT", 0.28, mats._math(nt, "MULTIPLY", ng_.outputs["Fac"], 0.2)), em.inputs["Strength"])
    ad = N_("ShaderNodeAddShader")
    L(d.outputs[0], ad.inputs[0])
    L(em.outputs[0], ad.inputs[1])
    mix = N_("ShaderNodeMixShader")
    L(mats._math(nt, "MULTIPLY", alpha, 0.46), mix.inputs["Fac"])
    L(tr.outputs[0], mix.inputs[1])
    L(ad.outputs[0], mix.inputs[2])
    L(mix.outputs[0], out.inputs["Surface"])


ISLANDS = [(-330.0, 210.0, 165.0, 56.0), (300.0, 420.0, 215.0, 70.0), (-210.0, 720.0, 250.0, 46.0)]


def islands(coll, rng, tree_meshes):
    """Floating gardens: mossy rock, a pagoda, a crown of blossom and long curtains of flowers off the rim."""
    _waterfall_material()
    rng = np.random.default_rng(4242)
    kit = lib.library("island_kit")
    vines = [N.cluster(rng, 1.0, 34, 0.34, mat, "open") for mat in ("wisteria", "petal", "petal_white", "petal_deep")]
    sources = list(tree_meshes) + vines
    for k, m in enumerate(sources):
        m.to_object(f"{k:02d}_isl", kit)
    n_tree = len(tree_meshes)
    for i, (x, y, z, r) in enumerate(ISLANDS):
        mb = MB()
        V, F = N._icosphere(5)
        n = N.fbm(V * 2.3 + i * 7, 5, 100 + i, ridged=True)
        W = V * (1 + 0.28 * n)[:, None]
        down = W[:, 2] < 0
        W[down, 2] *= 1.55 + 0.7 * np.clip(N.fbm(V[down] * 3.0, 3, 9) + 0.3, 0, 1)
        W[~down, 2] *= 0.12
        W[down, :2] *= (1 + W[down, 2] * 0.34)[:, None].clip(0.12, 1)
        W *= r
        F = np.asarray(F)
        height = W[F].mean(1)[:, 2] + r * 0.16 * N.fbm(V[F].mean(1) * 4.0, 3, 21 + i)
        green = height > -r * 0.30
        mb.add(W, F[green], "moss")
        mb.add(W, F[~green], "cliff")
        mb.lathe([(r * 0.98, -1.0), (r * 0.96, 3.5), (r * 0.9, 4.2), (0.1, 4.6)], 40, "moss")
        mb.torus((0, 0, -r * 0.22), r * 1.04, r * 0.028, 72, 6, "gold")
        mb.torus((0, 0, -r * 0.42), r * 0.8, r * 0.02, 72, 6, "gold_soft")
        body, crown, cz, th = A.pagoda(5, r * 0.34, r * 0.12, detail=1, tile="tile_teal")
        mb.merge(body, loc=(0, -r * 0.1, 3.5))
        mb.merge(crown, loc=(0, -r * 0.1, 3.5 + cz))
        a = np.linspace(0, TAU, 40, endpoint=False)
        for aa in a:
            A.chochin(mb, (r * 1.03 * math.cos(aa), r * 1.03 * math.sin(aa), -r * 0.27), r * 0.028, r * 0.066,
                      "lantern_red" if int(aa * 7) % 3 else "lantern_white", False)
        mb.to_object(f"island{i}", coll, loc=(x, y, z))

        # a soft fill on the flank the flight sees, so a backlit island is not a black shape
        lamp = bpy.data.lights.new(f"island_fill{i}", "AREA")
        away = Vector((-x, 240.0 - y, 0.0)).normalized()
        dist = 2.7 * r
        lamp.size, lamp.color = r * 0.9, (0.80, 0.88, 1.0)
        lamp.energy = 0.36 * math.pi * dist * dist
        lamp.spread = math.radians(58.0)
        fo = bpy.data.objects.new(f"island_fill{i}", lamp)
        coll.objects.link(fo)
        fo.location = Vector((x, y, z - r * 0.3)) + away * dist + Vector((0.0, 0.0, -r * 0.2))
        fo.rotation_euler = (Vector((x, y, z - r * 0.6)) - fo.location).to_track_quat("-Z", "Y").to_euler()
        fo.visible_camera = False
        fo.visible_glossy = False

        pos, idx, rz, scl = [], [], [], []
        for k in range(120):                      # trees, crowding the rim
            aa, rr = rng.uniform(0, TAU), r * (0.38 + 0.6 * rng.random() ** 0.35)
            if rr < r * 0.42:
                continue
            pos.append((x + rr * math.cos(aa), y + rr * math.sin(aa), z + 3.4))
            idx.append(int(rng.choice(n_tree, p=np.array([0.36, 0.14, 0.14, 0.24, 0.12]))))
            rz.append(rng.uniform(0, TAU))
            scl.append(rng.uniform(1.4, 2.6))
        for k in range(150):                      # curtains of flowers
            aa = rng.uniform(0, TAU)
            rr = r * rng.uniform(0.96, 1.07)
            length = r * rng.uniform(0.18, 0.95) ** 1.0
            mat = int(rng.choice(4, p=[0.46, 0.28, 0.16, 0.10]))
            m = max(3, int(length / 1.7))
            for j in range(m):
                u = j / m
                pos.append((x + (rr + rng.normal() * 0.4) * math.cos(aa), y + (rr + rng.normal() * 0.4) * math.sin(aa),
                            z + 3.0 - u * length))
                idx.append(n_tree + mat)
                rz.append(rng.uniform(0, TAU))
                scl.append((2.5 - 1.7 * u) * rng.uniform(0.8, 1.2))
        lib.static_scatter(f"island_garden{i}", kit, coll, np.array(pos), np.array(idx), np.array(rz), np.array(scl))

        for k in range(3):
            a0 = -math.pi / 2 + (k - 1) * 0.9 + rng.uniform(-0.2, 0.2)
            wa = rng.uniform(0.09, 0.2)
            v = np.linspace(0, 1, 30)
            a = a0 + np.linspace(-wa, wa, 8)[:, None] * (1 + v * 0.5)[None, :]
            rad = r * (1.04 + 0.06 * np.sqrt(v))[None, :]
            P = np.stack([np.cos(a) * rad, np.sin(a) * rad, np.broadcast_to(3.0 - v * (z - 6), a.shape)], axis=-1)
            w = MB()
            w.grid(P, "fall2")
            ob = w.to_object(f"island{i}_fall{k}", coll, loc=(x, y, z))
            al = (1 - np.linspace(-1, 1, 8) ** 2 * 0.9)[:, None] * np.clip(1.05 - 0.5 * v, 0, 1)[None, :]
            att = ob.data.attributes.new("a", "FLOAT", "POINT")
            att.data.foreach_set("value", al.reshape(-1).astype(np.float32))


# ---------------------------------------------------------------- what floats on the canals
def floating(coll):
    """Petal rafts (hanaikada) and drifting paper lanterns, so the water has something to fly over."""
    rng = np.random.default_rng(777)
    kit = lib.library("water_kit")
    shapes = []
    u = np.linspace(-1, 1, 5)
    v = np.linspace(0, 1, 6)
    U, Vv = np.meshgrid(u, v, indexing="ij")
    wd = np.sin(np.pi * np.clip(Vv * 0.84 + 0.04, 0, 1)) ** 0.7
    notch = 0.16 * np.exp(-(U / 0.25) ** 2) * (Vv > 0.99)
    P = np.stack([U * wd * 0.42, Vv - notch - 0.5, 0.05 * U ** 2 * wd], axis=-1)
    for mat in ("petal", "petal_white", "petal_deep"):
        shapes.append(MB().grid(P, mat, smooth=True))
    f = MB()
    N.add_flowers(f, [[0, 0, 0]], [[0, 0, 1]], 0.8, "petal_white", rng, cup=0.12)
    shapes.append(f)
    for paper_mat in ("andon", "lantern_red"):
        lan = MB()                                     # a round paper lantern riding a lotus of pink petals
        lan.lathe([(0.02, 0.02), (0.40, 0.02), (0.36, 0.10), (0.05, 0.11)], 14, "wood_mid")
        lan.lathe([(0.20, 0.12), (0.34, 0.24), (0.40, 0.45), (0.36, 0.68), (0.23, 0.80), (0.02, 0.81)], 16, paper_mat)
        lan.torus((0, 0, 0.14), 0.22, 0.025, 14, 4, "lacquer_black")
        lan.torus((0, 0, 0.80), 0.22, 0.025, 14, 4, "lacquer_black")
        for k in range(9):
            a = TAU * k / 9
            c, s_ = math.cos(a), math.sin(a)
            tip = np.array([[c * 0.30, s_ * 0.30, 0.06], [c * 0.55 - s_ * 0.17, s_ * 0.55 + c * 0.17, 0.14],
                            [c * 0.86, s_ * 0.86, 0.30], [c * 0.55 + s_ * 0.17, s_ * 0.55 - c * 0.17, 0.14]])
            lan.poly(tip, "petal", True)
        shapes.append(lan)
    for k, m in enumerate(shapes):
        m.to_object(f"{k:02d}_water", kit)

    pos, idx, rz, scl = [], [], [], []

    def raft(cx, cy, count, sx, sy):
        for _ in range(count):
            px, py = cx + rng.normal() * sx, cy + rng.normal() * sy
            pos.append((px, py, C.WATER_Z + 0.035 + rng.random() * 0.02))
            idx.append(int(rng.choice(4, p=[0.52, 0.26, 0.14, 0.08])))
            rz.append(rng.uniform(0, TAU))
            scl.append(rng.uniform(0.2, 0.42))

    for _ in range(520):                              # the main canal, thickest along the banks
        cy = rng.uniform(C.CANAL_Y0 + 20, C.CANAL_Y1 - 4)
        side = rng.choice([-1.0, 1.0])
        if rng.random() < 0.72:
            cx = side * (C.CANAL_HALF - 1.1 - abs(rng.normal()) * 2.0)
        else:
            cx = rng.uniform(-9, 9)
        raft(cx, cy, int(rng.integers(30, 150)), rng.uniform(0.25, 1.0), rng.uniform(1.2, 4.5))
    for x0 in C.SIDE_CANALS:
        for _ in range(150):
            raft(x0 + rng.uniform(-7, 7), rng.uniform(-500, 420), int(rng.integers(20, 70)), 0.7, 2.6)
    for x0, y0 in ((-65.0, 270.0), (65.0, 270.0), (0.0, 209.0), (0.0, 333.0)):
        for _ in range(60):
            raft(x0 + rng.uniform(-10, 10) * (1 if x0 else 5), y0 + rng.uniform(-60, 60) * (1 if x0 else 0.15),
                 int(rng.integers(20, 80)), 1.0, 1.6)
    for _ in range(150):                              # lanterns drift in loose lines near the banks and mid stream
        cy = rng.uniform(C.CANAL_Y0 + 20, C.CANAL_Y1 - 6)
        cx = rng.choice([-1.0, 1.0]) * rng.uniform(4.0, C.CANAL_HALF - 1.6)
        for j in range(int(rng.integers(1, 4))):
            pos.append((cx + rng.normal() * 0.9, cy + j * rng.uniform(1.8, 3.5), C.WATER_Z + 0.01))
            idx.append(4 if rng.random() < 0.7 else 5)
            rz.append(rng.uniform(0, TAU))
            scl.append(rng.uniform(0.75, 1.05))
    for x0 in C.SIDE_CANALS:
        for _ in range(110):
            pos.append((x0 + rng.uniform(-6, 6), rng.uniform(-500, 420), C.WATER_Z + 0.01))
            idx.append(4 if rng.random() < 0.7 else 5)
            rz.append(rng.uniform(0, TAU))
            scl.append(rng.uniform(1.0, 1.5))
    for _ in range(260):                              # rafts and lanterns along the river
        cy = rng.uniform(-520, 600)
        cx = C.river_x(cy) + rng.uniform(-C.RIVER_W / 2 + 3, C.RIVER_W / 2 - 3)
        if rng.random() < 0.6:
            raft(cx, cy, int(rng.integers(30, 110)), rng.uniform(0.6, 1.8), rng.uniform(1.5, 6))
        else:
            pos.append((cx, cy, C.WATER_Z + 0.01))
            idx.append(4 if rng.random() < 0.7 else 5)
            rz.append(rng.uniform(0, TAU))
            scl.append(rng.uniform(1.3, 2.0))
    lib.static_scatter("floating", kit, coll, np.array(pos), np.array(idx), np.array(rz), np.array(scl))
    return len(pos)
