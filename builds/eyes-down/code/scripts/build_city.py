"""The trench: flooded street, concrete walls, megablock towers, pipes, bridges, screens, far city, sky."""
import math

import bpy
from mathutils import Matrix, Vector

import config as C
import lib as L

V = Vector
M = {}          # shared materials
SIGNS = []      # materials whose state follows the story


# ------------------------------------------------------------------ materials
def window_material():
    mat, N, finish = L.material("window", haze_amount=0.8)
    uv = N.add("ShaderNodeUVMap", uv_map="UVMap")
    info = N.add("ShaderNodeObjectInfo")
    r = info.outputs["Random"]
    off_u = N.math("MULTIPLY", N.math("FLOOR", N.math("MULTIPLY", r, 4.0)), 0.25)
    off_v = N.math("MULTIPLY", N.math("FLOOR", N.math("MULTIPLY", N.math("FRACT", N.math("MULTIPLY", r, 7.31)), 4.0)), 0.25)
    comb = N.add("ShaderNodeCombineXYZ")
    N.link(off_u, comb.inputs["X"])
    N.link(off_v, comb.inputs["Y"])
    vec = N.vmath("ADD", uv.outputs["UV"], comb.outputs[0])
    t = N.tex(L.image("windows_grim.png"), vec)
    lit = N.math("GREATER_THAN", N.math("FRACT", N.math("MULTIPLY", r, 13.7)), 0.52)
    gain = N.math("ADD", N.math("MULTIPLY", lit, 1.9), 0.07)
    p = L.principled(N, Base_Color=(0.01, 0.012, 0.014), Roughness=0.08, Emission_Color=t.outputs["Color"],
                     Emission_Strength=gain)
    return finish(p.outputs[0])


def sign_material(name, base_file, strength=9.0):
    """Screen with three story states: normal, dead, alert."""
    mat, N, finish = L.material(name, haze_amount=0.55)
    uv = N.add("ShaderNodeUVMap", uv_map="UVMap")
    a = N.tex(L.image(base_file), uv.outputs["UV"], extension="EXTEND")
    b = N.tex(L.image("led_looked.png"), uv.outputs["UV"], extension="EXTEND")
    on = N.value("on", 1.0)
    alert = N.value("alert", 0.0)
    col = N.mix_rgb(alert, a.outputs["Color"], b.outputs["Color"])
    p = L.principled(N, Base_Color=(0.006, 0.006, 0.007), Roughness=0.12, Emission_Color=col,
                     Emission_Strength=N.math("MULTIPLY", on, strength))
    finish(p.outputs[0])
    SIGNS.append(mat)
    return mat


def water_material():
    mat, N, finish = L.material("water", haze_amount=0.9)
    geo = N.add("ShaderNodeNewGeometry")
    pos = geo.outputs["Position"]
    floor = N.tex(L.image("tex_floor.png"), N.vmath("SCALE", pos, scale=1 / 5.0))
    bw = N.add("ShaderNodeRGBToBW")
    N.link(floor.outputs["Color"], bw.inputs[0])
    # where the floor pokes out of the water
    n = N.noise(N.vmath("MULTIPLY", pos, (1.0, 0.55, 1.0)), 0.55, 3.0, 0.5)
    dry = N.map_range(n, 0.545, 0.60, 0.0, 1.0)
    # small wind ripples drifting across the open water
    t = N.value("water_time", 0.0)
    comb = N.add("ShaderNodeCombineXYZ")
    N.link(N.math("MULTIPLY", t, 0.11), comb.inputs["X"])
    N.link(N.math("MULTIPLY", t, -0.23), comb.inputs["Y"])
    N.link(N.math("MULTIPLY", t, 0.17), comb.inputs["Z"])
    wind = N.noise(N.vmath("ADD", N.vmath("MULTIPLY", pos, (3.1, 2.2, 1.0)), comb.outputs[0]), 1.0, 2.0)
    gust = N.value("gust", 0.0)
    gnoise = N.noise(N.vmath("ADD", N.vmath("SCALE", pos, scale=9.0), N.vmath("SCALE", comb.outputs[0], scale=22.0)), 1.0, 2.0)
    sepP = N.add("ShaderNodeSeparateXYZ")
    N.link(pos, sepP.inputs[0])
    gy = N.value("gust_y", 0.0)
    near_ship = N.math("EXPONENT", N.math("MULTIPLY", N.math("POWER", N.math("DIVIDE", N.math("SUBTRACT", sepP.outputs["Y"], gy), 7.0), 2.0), -1.0))
    blown = N.math("MULTIPLY", gnoise, N.math("MULTIPLY", gust, near_ship))
    bump1 = N.add("ShaderNodeBump")
    bump1.inputs["Strength"].default_value = 1.0
    bump1.inputs["Distance"].default_value = 0.0021
    N.link(N.math("ADD", wind, N.math("MULTIPLY", blown, 3.2)), bump1.inputs["Height"])
    # baked wave simulation (rain hits, footfalls, the falling curtain)
    ripple = N.add("ShaderNodeTexImage", extension="CLIP", interpolation="Cubic")
    ripple.name = "ripples"
    sep = N.add("ShaderNodeSeparateXYZ")
    N.link(pos, sep.inputs[0])
    ru = N.math("DIVIDE", N.math("SUBTRACT", sep.outputs["X"], -4.2), 8.4)
    rv = N.math("DIVIDE", N.math("SUBTRACT", sep.outputs["Y"], 0.0), 28.0)
    rc = N.add("ShaderNodeCombineXYZ")
    N.link(ru, rc.inputs["X"])
    N.link(rv, rc.inputs["Y"])
    N.link(rc.outputs[0], ripple.inputs["Vector"])
    h = N.add("ShaderNodeRGBToBW")
    N.link(ripple.outputs["Color"], h.inputs[0])
    amp = N.value("ripple_amp", 0.0)          # switched on once the simulation is baked
    height = N.math("MULTIPLY", N.math("SUBTRACT", h.outputs[0], 0.5), N.math("MULTIPLY", ripple.outputs["Alpha"], amp))
    bump2 = N.add("ShaderNodeBump")
    bump2.inputs["Strength"].default_value = 1.0
    bump2.inputs["Distance"].default_value = 0.055
    N.link(height, bump2.inputs["Height"])
    N.link(bump1.outputs["Normal"], bump2.inputs["Normal"])
    bump3 = N.add("ShaderNodeBump")
    bump3.inputs["Distance"].default_value = 0.012
    N.link(N.math("MULTIPLY", dry, 1.0), bump3.inputs["Strength"])
    N.link(bw.outputs[0], bump3.inputs["Height"])
    N.link(bump2.outputs["Normal"], bump3.inputs["Normal"])
    nrm = bump3.outputs["Normal"]

    base = N.mix_rgb(dry, (0.004, 0.006, 0.008),
                     N.mix_rgb(1.0, floor.outputs["Color"], (0.20, 0.21, 0.23), blend="MULTIPLY"))
    rough = N.map_range(dry, 0.0, 1.0, 0.008, 0.16)
    p = L.principled(N, Base_Color=base, Roughness=rough, IOR=1.33, Normal=nrm)
    gl = N.add("ShaderNodeBsdfGlossy")
    gl.inputs["Color"].default_value = (0.78, 0.84, 0.88, 1)
    N.link(rough, gl.inputs["Roughness"])
    N.link(nrm, gl.inputs["Normal"])
    lw = N.add("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.5
    N.link(nrm, lw.inputs["Normal"])
    fac = N.math("ADD", N.math("MULTIPLY", N.math("POWER", lw.outputs["Facing"], 2.0), 0.82), 0.10)
    fac = N.math("MULTIPLY", fac, N.map_range(dry, 0.0, 1.0, 1.0, 0.35))
    mix = N.add("ShaderNodeMixShader")
    N.link(fac, mix.inputs[0])
    N.link(p.outputs[0], mix.inputs[1])
    N.link(gl.outputs[0], mix.inputs[2])
    return finish(mix.outputs[0])


def far_building_material():
    """Distant towers: a procedural grid of tiny windows."""
    mat, N, finish = L.material("far_tower", haze_amount=0.62)
    geo = N.add("ShaderNodeNewGeometry")
    sep = N.add("ShaderNodeSeparateXYZ")
    N.link(geo.outputs["Position"], sep.inputs[0])
    along = N.math("ADD", sep.outputs["X"], sep.outputs["Y"])
    cu = N.math("DIVIDE", along, 1.9)
    cv = N.math("DIVIDE", sep.outputs["Z"], 3.1)
    cell = N.add("ShaderNodeCombineXYZ")
    N.link(N.math("FLOOR", cu), cell.inputs["X"])
    N.link(N.math("FLOOR", cv), cell.inputs["Y"])
    wn = N.add("ShaderNodeTexWhiteNoise", noise_dimensions="2D")
    N.link(cell.outputs[0], wn.inputs["Vector"])
    lit = N.math("GREATER_THAN", wn.outputs["Value"], 0.925)
    inside_u = N.math("COMPARE", N.math("FRACT", cu), 0.5)
    inside_u.node.inputs[2].default_value = 0.24
    inside_v = N.math("COMPARE", N.math("FRACT", cv), 0.5)
    inside_v.node.inputs[2].default_value = 0.2
    mask = N.math("MULTIPLY", lit, N.math("MULTIPLY", inside_u, inside_v))
    sepc = N.add("ShaderNodeSeparateColor")
    N.link(wn.outputs["Color"], sepc.inputs[0])
    col = N.mix_rgb(sepc.outputs["Red"], (0.55, 0.85, 0.9), (1.0, 0.55, 0.22))
    p = L.principled(N, Base_Color=(0.012, 0.016, 0.019), Roughness=0.55, Emission_Color=col,
                     Emission_Strength=N.math("MULTIPLY", mask, 3.0))
    return finish(p.outputs[0])


def make_materials():
    M["concrete"] = L.surface_tex("concrete", "tex_concrete.png", 0.23, tint=(0.52, 0.56, 0.58), rough=(0.22, 0.72), bump=0.6, bump_dist=0.04)
    M["concrete_pale"] = L.surface_tex("concrete_pale", "tex_concrete.png", 0.31, tint=(0.80, 0.84, 0.86), rough=(0.25, 0.68), bump=0.5)
    M["concrete_dark"] = L.surface_tex("concrete_dark", "tex_concrete.png", 0.19, tint=(0.24, 0.27, 0.29), rough=(0.3, 0.75), bump=0.4)
    M["rust"] = L.surface_tex("rust", "tex_rust.png", 0.42, tint=(0.55, 0.55, 0.56), rough=(0.24, 0.55), metal=0.75, bump=0.7, bump_dist=0.025)
    M["iron"] = L.surface_tex("iron", "tex_rust.png", 0.16, tint=(0.28, 0.29, 0.31), rough=(0.2, 0.46), metal=0.85, bump=0.5)
    M["black"] = L.simple("void", (0.004, 0.005, 0.006), rough=0.7)
    M["cable"] = L.simple("cable", (0.008, 0.008, 0.009), rough=0.35)
    M["shutter"] = L.simple("shutter", (0.045, 0.05, 0.052), rough=0.32, metal=0.8)
    M["window"] = window_material()
    M["water"] = water_material()
    M["far"] = far_building_material()
    M["tube_cold"] = L.emitter("tube_cold", (0.72, 0.92, 1.0), 9.0)
    M["tube_sodium"] = L.emitter("tube_sodium", (1.0, 0.52, 0.16), 8.0)
    M["lamp_red"] = L.emitter("lamp_red", (1.0, 0.04, 0.02), 30.0)
    M["led_sign"] = sign_material("led_sign", "led_eyesdown.png", 7.5)
    M["led_still"] = sign_material("led_still", "led_still.png", 7.5)
    M["poster_watch"] = sign_material("poster_watch", "poster_watch.png", 1.7)
    M["poster_curfew"] = sign_material("poster_curfew", "poster_curfew.png", 3.2)


# ------------------------------------------------------------------ facade modules (face +X, y 0..6, z 0..3.2)
def _window(m, y0, y1, z0, z1, depth, r):
    """Recessed window with concrete reveals; UV picks one of 16 atlas cells."""
    ci, cj = r.randrange(4), r.randrange(4)
    p = 0.014
    u0, u1, v0, v1 = ci / 4 + p, (ci + 1) / 4 - p, cj / 4 + p, (cj + 1) / 4 - p
    x = -depth
    m.face([(x, y0, z0), (x, y1, z0), (x, y1, z1), (x, y0, z1)], M["window"], [(u0, v0), (u1, v0), (u1, v1), (u0, v1)])
    c = M["concrete_dark"]
    m.face([(x, y0, z0), (0, y0, z0), (0, y1, z0), (x, y1, z0)], c)
    m.face([(x, y0, z1), (x, y1, z1), (0, y1, z1), (0, y0, z1)], c)
    m.face([(x, y0, z0), (x, y0, z1), (0, y0, z1), (0, y0, z0)], c)
    m.face([(x, y1, z0), (0, y1, z0), (0, y1, z1), (x, y1, z1)], c)
    # frame bar
    m.box(x + 0.04, (y0 + y1) / 2, (z0 + z1) / 2, 0.05, 0.05, z1 - z0, M["black"])


def _wall_with_holes(m, holes, z_top, mat, width=6.0, z_bottom=0.0):
    """Wall plane at x=0 minus rectangular holes (y0, y1, z0, z1) sharing one z band."""
    z0 = min(h[2] for h in holes)
    z1 = max(h[3] for h in holes)

    def quad(a, b, c, d):
        if b - a > 1e-3 and d - c > 1e-3:
            m.face([(0, a, c), (0, b, c), (0, b, d), (0, a, d)], mat)

    quad(0, width, z_bottom, z0)
    quad(0, width, z1, z_top)
    y = 0.0
    for h in sorted(holes):
        quad(y, h[0], z0, z1)
        y = h[1]
    quad(y, width, z0, z1)


def facade_modules():
    mods = []
    H = 3.2
    for variant in range(10):
        r = L.rng(1000 + variant)
        m = L.Mesh()
        kind = variant % 5
        wall = M["concrete"] if variant % 3 else M["concrete_pale"]
        if kind == 0:       # balconies
            holes = [(0.45, 1.95, 0.75, 2.65), (2.35, 3.95, 0.75, 2.65), (4.35, 5.55, 0.75, 2.65)]
            _wall_with_holes(m, holes, H, wall)
            for h in holes:
                _window(m, *h, 0.32, r)
            m.box(0.48, 3.0, 0.12, 0.96, 6.0, 0.24, M["concrete_pale"])
            for k in range(13):
                m.box(0.92, 0.05 + k * 0.49, 0.72, 0.035, 0.035, 0.96, M["iron"])
            m.box(0.92, 3.0, 1.22, 0.07, 6.0, 0.06, M["iron"])
            if r.random() < 0.8:
                y = r.uniform(0.6, 5.0)
                m.box(0.32, y, 0.55, 0.5, 0.85, 0.6, M["shutter"])
        elif kind == 1:     # deep fins
            holes = [(0.35, 2.7, 0.8, 2.75), (3.3, 5.65, 0.8, 2.75)]
            _wall_with_holes(m, holes, H, wall)
            for h in holes:
                _window(m, *h, 0.4, r)
            m.box(0.3, 3.0, 0.18, 0.6, 6.0, 0.36, M["concrete_pale"])
            for y in (0.12, 3.0, 5.88):
                m.box(0.28, y, 1.6, 0.56, 0.24, 3.2, M["concrete"])
        elif kind == 2:     # services: AC units, conduits, one window
            holes = [(2.25, 3.55, 1.15, 2.35)]
            _wall_with_holes(m, holes, H, wall)
            _window(m, *holes[0], 0.2, r)
            for _ in range(r.randint(2, 4)):
                y, z = r.uniform(0.5, 5.5), r.uniform(0.5, 2.7)
                if 1.6 < y < 4.2:
                    continue
                m.box(0.2, y, z, 0.4, 0.8, 0.55, M["shutter"])
                m.box(0.41, y, z, 0.02, 0.6, 0.4, M["black"])
            for y in (0.55, 0.78, 5.2):
                m.tube([(0.1, y, 0), (0.1, y, H)], 0.055, M["rust"], seg=7, caps=False)
            m.box(0.16, 3.0, 0.1, 0.32, 6.0, 0.2, M["concrete_pale"])
        elif kind == 3:     # ribbon window
            holes = [(0.25, 5.75, 1.15, 2.25)]
            _wall_with_holes(m, holes, H, wall)
            _window(m, 0.25, 2.07, 1.15, 2.25, 0.25, r)
            _window(m, 2.09, 3.91, 1.15, 2.25, 0.25, r)
            _window(m, 3.93, 5.75, 1.15, 2.25, 0.25, r)
            m.box(0.22, 3.0, 1.02, 0.44, 6.0, 0.18, M["concrete_pale"])
            m.box(0.12, 3.0, 2.38, 0.24, 6.0, 0.16, M["concrete"])
        else:               # cells
            holes = [(0.35 + k * 1.45, 1.25 + k * 1.45, 1.0, 2.3) for k in range(4)]
            _wall_with_holes(m, holes, H, wall)
            for h in holes:
                _window(m, *h, 0.22, r)
            m.box(0.2, 3.0, 0.14, 0.4, 6.0, 0.28, M["concrete"])
            for k in range(4):
                m.box(0.22, 0.8 + k * 1.45, 2.42, 0.44, 1.1, 0.08, M["concrete_pale"])
        mods.append(m.data(f"facade_{variant}"))
    return mods


def tower(col, mods, side, xf, y0, y1, z0, z1, depth, seed, south=True):
    """A megablock: street face at x = side*xf, plus the south face the walker sees."""
    r = L.rng(seed)
    ncol = max(1, int(round((y1 - y0) / 6.0)))
    sy = (y1 - y0) / (ncol * 6.0)
    nfl = max(1, int((z1 - z0) / 3.2))
    column_style = [r.randrange(len(mods)) for _ in range(ncol)]
    for c in range(ncol):
        for f in range(nfl):
            style = column_style[c] if r.random() > 0.12 else r.randrange(len(mods))
            z = z0 + f * 3.2
            if side < 0:
                L.new_obj("fac", mods[style], col, loc=(-xf, y0 + c * 6 * sy, z), scale=(1, sy, 1))
            else:
                L.new_obj("fac", mods[style], col, loc=(xf, y0 + (c + 1) * 6 * sy, z), rot=(0, 0, math.pi), scale=(1, sy, 1))
    if south:
        nd = max(1, int(round(depth / 6.0)))
        sx = depth / (nd * 6.0)
        south_style = [r.randrange(len(mods)) for _ in range(nd)]
        for c in range(nd):
            for f in range(nfl):
                style = south_style[c] if r.random() > 0.15 else r.randrange(len(mods))
                x = (-(xf + depth) + c * 6 * sx) if side < 0 else (xf + c * 6 * sx)
                L.new_obj("fac_s", mods[style], col, loc=(x, y0, z0 + f * 3.2), rot=(0, 0, -math.pi / 2), scale=(1, sx, 1))
    # core, roof, protruding slab stacks, vertical risers
    m = L.Mesh()
    cx = side * (xf + depth / 2 + 0.25)
    m.box(cx, (y0 + y1) / 2 + 0.25, (z0 + z1) / 2, depth - 0.5, (y1 - y0) - 0.5, z1 - z0, M["black"])
    m.box(side * (xf + depth / 2), (y0 + y1) / 2, z0 + nfl * 3.2 + 0.4, depth + 1.2, (y1 - y0) + 1.2, 0.8, M["concrete_dark"])
    stacks = r.randint(1, 2)
    for _ in range(stacks):
        wy = r.uniform(4.0, max(4.5, (y1 - y0) * 0.6))
        yy = r.uniform(y0, max(y0 + 0.1, y1 - wy))
        base = r.uniform(z0 + 6, max(z0 + 7, z1 * 0.5))
        for k in range(r.randint(6, 14)):
            z = base + k * 3.2
            if z > z1 - 2:
                break
            proj = 1.5 if k % 2 == 0 else 1.15
            m.box(side * (xf - proj / 2), yy + wy / 2, z + 0.25, proj, wy, 0.5, M["concrete_pale"])
            m.box(side * (xf - proj + 0.06), yy + wy / 2, z + 0.95, 0.12, wy, 0.9, M["concrete"])
    for _ in range(r.randint(2, 4)):
        yy = r.uniform(y0 + 0.5, y1 - 0.5)
        rad = r.uniform(0.18, 0.42)
        top = r.uniform(z1 * 0.5, z1)
        m.tube([(side * (xf - rad - 0.12), yy, z0), (side * (xf - rad - 0.12), yy, top)], rad, M["rust"], seg=10)
        for k in range(int((top - z0) / 5)):
            m.torus((side * (xf - rad - 0.12), yy, z0 + 2 + k * 5), rad + 0.04, 0.07, M["iron"], axis="Z", nu=14, nv=6)
    for _ in range(3):
        px, py = side * (xf + r.uniform(1, depth - 1)), r.uniform(y0 + 1, y1 - 1)
        h = r.uniform(4, 14)
        m.beam((px, py, z1), (px, py, z1 + h), 0.18, M["iron"])
        m.sphere((px, py, z1 + h), 0.22, M["lamp_red"], 8, 6)
    m.obj("tower_extra", col)


# ------------------------------------------------------------------ street level
def podium_segment(variant):
    """Street wall, 6 m long, faces +X, y 0..6, z 0..10."""
    r = L.rng(2000 + variant)
    m = L.Mesh()
    wall = M["concrete"]
    if variant in (0, 3):          # lit doorway
        _wall_with_holes(m, [(1.9, 4.1, 0.0, 3.0)], 4.6, wall)
        m.face([(-1.6, 1.9, 0), (-1.6, 4.1, 0), (-1.6, 4.1, 3), (-1.6, 1.9, 3)], M["black"])
        for y in (1.9, 4.1):
            m.face([(-1.6, y, 0), (0, y, 0), (0, y, 3), (-1.6, y, 3)], M["concrete_dark"])
        m.face([(-1.6, 1.9, 3), (-1.6, 4.1, 3), (0, 4.1, 3), (0, 1.9, 3)], M["concrete_dark"])
        m.box(-0.8, 3.0, 2.9, 0.08, 1.4, 0.06, M["tube_cold"] if variant == 0 else M["tube_sodium"])
        m.box(0.16, 1.7, 1.5, 0.32, 0.35, 3.1, M["concrete_dark"])
        m.box(0.16, 4.3, 1.5, 0.32, 0.35, 3.1, M["concrete_dark"])
    elif variant in (1, 4):        # roller shutter
        _wall_with_holes(m, [(1.0, 5.0, 0.0, 3.0)], 4.6, wall)
        for k in range(20):
            z = 0.08 + k * 0.148
            m.box(-0.14 + (0.025 if k % 2 else 0), 3.0, z, 0.08, 4.0, 0.135, M["shutter"])
        m.box(0.1, 3.0, 3.15, 0.35, 4.4, 0.3, M["iron"])
    else:                          # blank wall with meter boxes
        m.face([(0, 0, 0), (0, 6, 0), (0, 6, 4.6), (0, 0, 4.6)], wall)
        for _ in range(4):
            y, z = r.uniform(0.6, 5.4), r.uniform(0.8, 3.2)
            sx, sz = r.uniform(0.35, 0.9), r.uniform(0.4, 1.0)
            m.box(0.14, y, z, 0.28, sx, sz, M["shutter"])
            m.tube([(0.07, y, z + sz / 2), (0.07, y, 4.4)], 0.03, M["cable"], seg=6, caps=False)
    # buttress
    m.box(0.35, 0.28, 2.3, 0.7, 0.56, 4.6, M["concrete_pale"])
    m.box(0.55, 0.28, 0.25, 1.1, 0.75, 0.5, M["concrete_dark"])
    # heavy overhanging deck with railing
    m.box(0.55, 3.0, 4.85, 1.5, 6.0, 0.55, M["concrete_pale"])
    m.box(1.22, 3.0, 4.72, 0.18, 6.0, 0.85, M["concrete"])
    for k in range(5):
        m.box(1.22, 0.3 + k * 1.35, 5.65, 0.05, 0.05, 1.05, M["iron"])
    for z in (5.75, 6.18):
        m.tube([(1.22, 0, z), (1.22, 6.0, z)], 0.032, M["iron"], seg=6, caps=False)
    # upper storey
    if variant % 2 == 0:
        _wall_with_holes(m, [(0.8, 2.6, 6.4, 8.0), (3.5, 5.3, 6.4, 8.0)], 10.0, wall, z_bottom=4.6)
        _window(m, 0.8, 2.6, 6.4, 8.0, 0.4, r)
        _window(m, 3.5, 5.3, 6.4, 8.0, 0.4, r)
    else:
        m.face([(0, 0, 4.6), (0, 6, 4.6), (0, 6, 10), (0, 0, 10)], wall)
        for k in range(7):
            m.box(0.12, 1.0 + k * 0.65, 7.6, 0.24, 0.16, 2.4, M["concrete_dark"])
    m.box(0.4, 3.0, 9.85, 0.8, 6.0, 0.5, M["concrete_pale"])
    # drain pipe and conduit
    m.tube([(0.2, 5.55, 0), (0.2, 5.55, 4.4)], 0.11, M["rust"], seg=8, caps=False)
    for z in (0.6, 2.2, 3.8):
        m.torus((0.2, 5.55, z), 0.13, 0.03, M["iron"], axis="Z", nu=10, nv=6)
    for k in range(3):
        z = 3.62 + k * 0.13
        m.tube(L.catenary((0.12, 0.5, z), (0.12, 6.4, z + r.uniform(-0.1, 0.1)), r.uniform(0.05, 0.45)), 0.022, M["cable"], seg=5, caps=False)
    return m.data(f"podium_{variant}")


def street(col, mods):
    segs = [podium_segment(v) for v in range(6)]
    r = L.rng(7)
    order = [2, 0, 1, 5, 3, 4, 0, 2, 1, 3, 5, 4]
    for side in (-1, 1):
        for i in range(-4, 24):
            y = i * 6.0
            v = order[(i + (0 if side < 0 else 5)) % len(order)]
            if side < 0:
                L.new_obj("pod", segs[v], col, loc=(-C.WALL_X, y, 0))
            else:
                L.new_obj("pod", segs[v], col, loc=(C.WALL_X, y + 6, 0), rot=(0, 0, math.pi))
    # ground
    m = L.Mesh()
    m.face([(-9.5, -30, 0), (9.5, -30, 0), (9.5, 420, 0), (-9.5, 420, 0)], M["water"])
    for s in (-1, 1):
        m.face([(s * 9.5, -30, -0.002), (s * 90, -30, -0.002), (s * 90, 420, -0.002), (s * 9.5, 420, -0.002)], M["water"])
    m.obj("ground", col)
    # giant service pipes overhead, both sides
    m = L.Mesh()
    for side in (-1, 1):
        for (xo, z, rad) in ((0.9, 11.4, 0.52), (0.55, 12.7, 0.34)):
            x = side * (C.WALL_X - xo + 0.7)
            ya, yb = -20.0, 25.0 if z > 12 else 19.0
            pts = [(x, ya + k * 2.0, z + 0.05 * math.sin(k)) for k in range(int((yb - ya) / 2) + 1)]
            pts += [(x + side * 0.5, yb + 1.0, z + 0.5), (x + side * 1.2, yb + 1.4, z + 2.0), (x + side * 1.4, yb + 1.4, z + 14.0)]
            m.tube(pts, rad, M["rust"], seg=18)
            for k in range(int((yb - ya) / 4.6)):
                yy = ya + 1.3 + k * 4.6
                m.torus((x, yy, z), rad + 0.035, 0.085, M["iron"], axis="Y", nu=28, nv=8)
                m.beam((x, yy, z), (side * (C.WALL_X + 0.2), yy, z - 0.9), 0.1, M["iron"])
    m.obj("pipes", col)


def led_panel(col, mat, side, y, z, w, h):
    """Screen on a wall, facing the street and angled toward the walker."""
    m = L.Mesh()
    m.face([(0, -w / 2, -h / 2), (0, w / 2, -h / 2), (0, w / 2, h / 2), (0, -w / 2, h / 2)], mat, [(0, 0), (1, 0), (1, 1), (0, 1)])
    m.box(-0.1, 0, 0, 0.16, w + 0.16, h + 0.16, M["black"])
    m.box(0.06, 0, h / 2 + 0.14, 0.34, w + 0.3, 0.07, M["iron"])
    yaw = math.radians(-24) if side < 0 else math.radians(180 + 24)
    ob = m.obj("screen", col, loc=(side * (C.WALL_X - 0.85), y, z), rot=(0, 0, yaw))
    light = bpy.data.lights.new("screen_spill", "AREA")
    light.shape = "RECTANGLE"
    light.size, light.size_y = w * 0.8, h * 0.8
    light.color = (1.0, 0.14, 0.07)
    light.energy = 38.0 * w * h / 2.0
    lo = L.new_obj("screen_light", light, col, parent=ob, loc=(0.12, 0, 0), rot=(0, math.radians(-90), 0))
    lo.visible_camera = False
    lo.visible_glossy = False
    return ob


def screens(col):
    for y in (14.5, 27.0, 41.0, 57.0, 76.0, 98.0):
        for side in (-1, 1):
            led_panel(col, M["led_sign"] if y not in (41.0, 76.0) else M["led_still"], side, y + (0.6 if side > 0 else 0), 3.55, 2.7, 1.02)
    # one close screen that fills with the new message beside the walker at the end
    led_panel(col, M["led_still"], -1, 21.0, 2.45, 1.7, 0.64)
    # big screens up on the towers
    for (mat, x, y, z, w, h, yaw) in (
        (M["poster_watch"], -14.4, 52.0, 15.0, 6.4, 8.5, math.radians(-34)),
        (M["poster_curfew"], 14.6, 58.0, 12.5, 9.0, 5.1, math.radians(214)),
        (M["poster_watch"], 22.5, 96.0, 17.0, 7.0, 9.3, math.radians(215)),
        (M["poster_curfew"], -22.0, 81.0, 20.0, 11.0, 6.2, math.radians(-30)),
    ):
        m = L.Mesh()
        m.face([(0, -w / 2, -h / 2), (0, w / 2, -h / 2), (0, w / 2, h / 2), (0, -w / 2, h / 2)], mat, [(0, 0), (1, 0), (1, 1), (0, 1)])
        m.box(-0.25, 0, 0, 0.4, w + 0.5, h + 0.5, M["iron"])
        m.obj("bigscreen", col, loc=(x, y, z), rot=(0, 0, yaw))


def street_lamps(col):
    for i, y in enumerate((8.0, 20.5, 33.0, 47.0, 63.0, 82.0, 104.0)):
        side = -1 if i % 2 == 0 else 1
        m = L.Mesh()
        x0 = side * C.WALL_X
        pts = [(x0, y, 7.4), (x0 - side * 0.9, y, 8.1), (x0 - side * 1.9, y, 8.25), (x0 - side * 2.5, y, 8.1)]
        m.tube(pts, 0.07, M["iron"], seg=8)
        m.box(x0 - side * 2.7, y, 8.02, 0.65, 0.3, 0.18, M["iron"])
        m.box(x0 - side * 2.72, y, 7.915, 0.46, 0.2, 0.03, M["tube_cold"])
        m.obj("streetlamp", col)
        light = bpy.data.lights.new("lamp", "SPOT")
        light.color = (0.70, 0.86, 1.0)
        light.energy = 520.0
        light.spot_size = math.radians(128)
        light.spot_blend = 0.7
        light.shadow_soft_size = 0.22
        L.new_obj("lamp_light", light, col, loc=(x0 - side * 2.72, y, 7.85))


def bridges(col):
    m = L.Mesh()

    def truss(y, z, x0, x1, h, w, bay):
        n = max(2, int((x1 - x0) / bay))
        step = (x1 - x0) / n
        for dy in (-w / 2, w / 2):
            m.beam((x0, y + dy, z), (x1, y + dy, z), 0.38, M["iron"])
            m.beam((x0, y + dy, z + h), (x1, y + dy, z + h), 0.38, M["iron"])
            for k in range(n + 1):
                x = x0 + k * step
                m.beam((x, y + dy, z), (x, y + dy, z + h), 0.22, M["iron"])
                if k < n:
                    a, b = (z, z + h) if k % 2 == 0 else (z + h, z)
                    m.beam((x, y + dy, a), (x + step, y + dy, b), 0.17, M["iron"])
        m.box((x0 + x1) / 2, y, z - 0.18, x1 - x0, w, 0.2, M["concrete_dark"])
        for k in range(n + 1):
            m.beam((x0 + k * step, y - w / 2, z + h), (x0 + k * step, y + w / 2, z + h), 0.18, M["iron"])

    truss(138.0, 9.5, -26, 26, 2.6, 3.0, 3.2)
    truss(178.0, 20.0, -30, 30, 3.0, 3.0, 3.6)
    truss(232.0, 12.0, -40, 40, 3.2, 3.4, 4.0)
    truss(300.0, 34.0, -50, 50, 4.0, 4.0, 5.0)
    # the two gantries that carry the eye
    truss(C.EYE_HOME[1] + 9.0, C.EYE_HOME[2] + 11.5, -36, 36, 3.4, 3.2, 3.6)
    truss(C.EYE_HOME[1] + 9.0, C.EYE_HOME[2] - 11.0, -36, 36, 2.8, 3.2, 3.6)
    for s in (-1, 1):
        for k in range(5):
            x = s * (17 + k * 3.5)
            m.tube(L.catenary((x, C.EYE_HOME[1] + 9, C.EYE_HOME[2] + 14.9), (x * 1.25, C.EYE_HOME[1] + 12, C.EYE_HOME[2] + 52), -1.0, 10), 0.16, M["cable"], seg=6)
    m.obj("bridges", col)


def cables(col):
    r = L.rng(31)
    m = L.Mesh()
    for _ in range(34):
        y = r.uniform(7, 95)
        z1, z2 = r.uniform(12.5, 30), r.uniform(12.5, 30)
        w = 9.0 if y < 30 else 18.0
        m.tube(L.catenary((-w, y + r.uniform(-3, 3), z1), (w, y + r.uniform(-3, 3), z2), r.uniform(0.6, 3.2), 28), r.uniform(0.018, 0.055), M["cable"], seg=5, caps=False)
    # bundles along the walls near the walker
    for side in (-1, 1):
        for _ in range(6):
            y = r.uniform(-2, 40)
            z = r.uniform(7.6, 9.2)
            m.tube(L.catenary((side * 7.35, y, z), (side * 6.2, y + r.uniform(3, 9), z + r.uniform(-0.4, 0.8)), r.uniform(0.3, 1.5), 20), 0.025, M["cable"], seg=5, caps=False)
    m.obj("cables", col)


def far_city(col):
    r = L.rng(99)
    cubes = []
    for variant in range(5):
        m = L.Mesh()
        m.box(0, 0, 0.5, 1, 1, 1, M["far"])
        if variant % 2:
            m.box(0, 0, 1.08, 0.7, 0.7, 0.16, M["far"])
            m.box(0.05, 0, 1.24, 0.35, 0.4, 0.16, M["far"])
        for k in range(variant + 2):
            z = (k + 1) / (variant + 3)
            m.box(0, 0, z, 1.08, 1.08, 0.012, M["far"])
        cubes.append(m.data(f"farblock_{variant}"))
    for _ in range(330):
        y = r.uniform(150, 470)
        x = r.uniform(-190, 190)
        if abs(x) < 15 + (y - 150) * 0.03:
            continue
        h = r.uniform(22, 120) * (1.0 if abs(x) > 40 else 0.75)
        if r.random() < 0.07:
            h *= 1.9
        L.new_obj("far", r.choice(cubes), col, loc=(x, y, -1), rot=(0, 0, r.uniform(-0.2, 0.2)), scale=(r.uniform(9, 24), r.uniform(9, 24), h))
    # a few giants straight down the axis so the street never ends in nothing
    for (x, y, w, h) in ((-9, 360, 16, 130), (14, 410, 22, 175), (-30, 300, 18, 150), (36, 330, 20, 118), (0, 465, 30, 96)):
        L.new_obj("far_giant", cubes[3], col, loc=(x, y, -1), scale=(w, w, h))
    # painted horizon
    mat, N, finish = L.material("matte", haze=False)
    uv = N.add("ShaderNodeUVMap", uv_map="UVMap")
    t = N.tex(L.image("matte_far.png"), uv.outputs["UV"], extension="EXTEND")
    sep = N.add("ShaderNodeSeparateXYZ")
    N.link(uv.outputs["UV"], sep.inputs[0])
    fade = N.map_range(sep.outputs["Y"], 0.62, 0.98, 1.0, 0.0)
    colr = N.mix_rgb(0.30, t.outputs["Color"], (0.16, 0.22, 0.26))
    em = N.add("ShaderNodeEmission")
    N.link(colr, em.inputs["Color"])
    em.inputs["Strength"].default_value = 0.62
    tr = N.add("ShaderNodeBsdfTransparent")
    mix = N.add("ShaderNodeMixShader")
    N.link(fade, mix.inputs[0])
    N.link(tr.outputs[0], mix.inputs[1])
    N.link(em.outputs[0], mix.inputs[2])
    finish(mix.outputs[0])
    mat.cycles.emission_sampling = "NONE"
    rows = []
    R = 540.0
    for j in range(2):
        z = -40 + j * 360
        rows.append([(R * math.sin(a), R * math.cos(a), z) for a in (math.radians(-72 + 144 * i / 48) for i in range(49))])
    m = L.Mesh()
    m.grid(rows, mat, uv_scale=(1, 1))
    m.obj("matte", col)


# ------------------------------------------------------------------ sky
def world():
    w = bpy.data.worlds.new("sky")
    bpy.context.scene.world = w
    tree = w.node_tree
    tree.nodes.clear()
    N = L.Nodes(tree)
    tc = N.add("ShaderNodeTexCoord")
    d = tc.outputs["Generated"]
    sep = N.add("ShaderNodeSeparateXYZ")
    N.link(d, sep.inputs[0])
    az = N.math("ARCTAN2", sep.outputs["X"], sep.outputs["Y"])
    u = N.math("ADD", N.math("MULTIPLY", az, 1.0 / math.pi * 0.8), 0.5)
    v = N.map_range(sep.outputs["Z"], 0.0, 0.95, 0.04, 0.96, smooth=False)
    comb = N.add("ShaderNodeCombineXYZ")
    N.link(u, comb.inputs["X"])
    N.link(v, comb.inputs["Y"])
    t = N.tex(L.image("sky_storm.png"), comb.outputs[0], extension="MIRROR")
    cloud = N.mix_rgb(1.0, t.outputs["Color"], (2.3, 2.5, 2.65), blend="MULTIPLY")
    haze = N.map_range(sep.outputs["Z"], 0.02, 0.50, 1.0, 0.0)
    col = N.mix_rgb(haze, cloud, (0.27, 0.37, 0.42))
    # the last band of daylight, low and cold, dead ahead
    band = N.math("EXPONENT", N.math("MULTIPLY", N.math("POWER", N.math("DIVIDE", N.math("SUBTRACT", sep.outputs["Z"], 0.17), 0.13), 2.0), -1.0))
    ahead = N.math("POWER", N.math("MAXIMUM", sep.outputs["Y"], 0.0), 6.0)
    glow = N.math("MULTIPLY", band, ahead)
    col = N.mix_rgb(N.math("MULTIPLY", glow, 0.85), col, (0.62, 0.74, 0.74))
    bg = N.add("ShaderNodeBackground")
    N.link(col, bg.inputs["Color"])
    gain = N.value("sky_gain", 1.0)
    N.link(gain, bg.inputs["Strength"])
    out = N.add("ShaderNodeOutputWorld")
    N.link(bg.outputs[0], out.inputs["Surface"])
    return w


def build():
    col = L.collection("city")
    make_materials()
    mods = facade_modules()
    street(col, mods)
    r = L.rng(5)
    # near megablocks, close and overbearing
    near = [(-26, -8, 10.8, 78), (-8, 7, 12.4, 58), (7, 19, 12.8, 92), (19, 31, 15.6, 70)]
    for i, (a, b, xf, h) in enumerate(near):
        for side in (-1, 1):
            tower(col, mods, side, xf + (0.5 if side > 0 else 0.0), a + (1.5 if side > 0 else 0), b + (1.5 if side > 0 else 0), 10.0,
                  h + r.uniform(-9, 14), 12.0, 100 + i * 2 + (side > 0), south=i > 0)
    # the canyon opens around the eye
    wide = [(33, 45, 19.0, 66), (47, 62, 22.0, 88), (64, 80, 24.0, 60), (82, 100, 27.0, 104),
            (104, 120, 31.0, 82), (124, 142, 22.0, 96), (146, 165, 17.0, 74), (170, 192, 25.0, 110),
            (200, 225, 20.0, 86), (235, 262, 28.0, 120)]
    for i, (a, b, xf, h) in enumerate(wide):
        for side in (-1, 1):
            off = 1.8 if side > 0 else 0.0
            tower(col, mods, side, xf + r.uniform(-1.0, 1.5), a + off, b + off, 0.0 if xf > 9 else 10.0,
                  h + r.uniform(-8, 22), 14.0, 300 + i * 2 + (side > 0))
    # second ring behind the near blocks
    for i, (a, b) in enumerate(((-14, 4), (10, 28), (30, 46), (56, 76))):
        for side in (-1, 1):
            tower(col, mods, side, 31.0 + r.uniform(0, 8), a, b, 0.0, r.uniform(95, 135), 12.0, 600 + i * 2 + (side > 0))
    screens(col)
    street_lamps(col)
    bridges(col)
    cables(col)
    far_city(col)
    world()
    return col
