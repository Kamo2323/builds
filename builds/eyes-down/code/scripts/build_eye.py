"""The eye: a wet eyeball with a photographed iris, fleshy lids that close and snap open, lashes,
an iron cradle with rotating rings, and the searchlight that finds you."""
import math

import bpy
from mathutils import Matrix, Vector, noise

import config as C
import lib as L
import walk
import build_city as city

V = Vector
R = C.EYE_R
IRIS = math.radians(28.5)
TILT = math.radians(13.0)       # the whole eye leans down toward the street
PARTS = {}


# ------------------------------------------------------------------ materials
def eyeball_material():
    mat, N, finish = L.material("eyeball", haze_amount=0.20)
    tc = N.add("ShaderNodeTexCoord")
    d = N.vmath("NORMALIZE", tc.outputs["Object"])
    sep = N.add("ShaderNodeSeparateXYZ")
    N.link(d, sep.inputs[0])
    dx, dy, dz = sep.outputs["X"], sep.outputs["Y"], sep.outputs["Z"]
    ang = N.math("ARCCOSINE", N.math("MINIMUM", N.math("MAXIMUM", N.math("MULTIPLY", dy, -1.0), -1.0), 1.0))
    r = N.math("DIVIDE", ang, IRIS)
    plane = N.math("MAXIMUM", N.math("SQRT", N.math("ADD", N.math("POWER", dx, 2.0), N.math("POWER", dz, 2.0))), 1e-5)
    ux, uz = N.math("DIVIDE", dx, plane), N.math("DIVIDE", dz, plane)
    pupil = N.value("pupil", 0.34)
    PUP_TEX = 0.255
    outer = N.math("ADD", PUP_TEX, N.math("MULTIPLY", N.math("DIVIDE", N.math("SUBTRACT", r, pupil), N.math("SUBTRACT", 1.0, pupil)), 1 - PUP_TEX))
    inner = N.math("MULTIPLY", N.math("DIVIDE", r, pupil), PUP_TEX)
    is_outer = N.math("GREATER_THAN", r, pupil)
    tex_r = N.math("ADD", N.math("MULTIPLY", is_outer, outer), N.math("MULTIPLY", N.math("SUBTRACT", 1.0, is_outer), inner))
    tex_r = N.math("MINIMUM", tex_r, 0.995)
    uv = N.add("ShaderNodeCombineXYZ")
    N.link(N.math("ADD", N.math("MULTIPLY", N.math("MULTIPLY", ux, tex_r), 0.5), 0.5), uv.inputs["X"])
    N.link(N.math("ADD", N.math("MULTIPLY", N.math("MULTIPLY", uz, tex_r), 0.5), 0.5), uv.inputs["Y"])
    iris = N.tex(L.image("tex_iris.png"), uv.outputs[0], extension="EXTEND")
    iris_mask = N.map_range(r, 0.955, 1.045, 1.0, 0.0)

    suv = N.add("ShaderNodeCombineXYZ")
    N.link(N.math("MULTIPLY", N.math("ARCTAN2", dx, N.math("MULTIPLY", dy, -1.0)), 0.62), suv.inputs["X"])
    N.link(N.math("ADD", N.math("MULTIPLY", dz, 0.75), 0.13), suv.inputs["Y"])
    scl = N.tex(L.image("tex_sclera.png"), suv.outputs[0])
    # veins get angrier and the white darker toward the corners
    corner = N.map_range(ang, math.radians(33), math.radians(72), 0.0, 1.0)
    white = N.mix_rgb(1.0, scl.outputs["Color"], (0.62, 0.55, 0.50), blend="MULTIPLY")
    red = N.mix_rgb(1.0, scl.outputs["Color"], (0.34, 0.10, 0.07), blend="MULTIPLY")
    white = N.mix_rgb(corner, white, red)
    limbus = N.math("EXPONENT", N.math("MULTIPLY", N.math("POWER", N.math("DIVIDE", N.math("SUBTRACT", r, 1.06), 0.09), 2.0), -1.0))
    white = N.mix_rgb(N.math("MULTIPLY", limbus, 0.8), white, (0.045, 0.018, 0.012))
    base = N.mix_rgb(iris_mask, white, iris.outputs["Color"])

    glow = N.value("iris_glow", 1.0)
    fire = N.mix_rgb(1.0, iris.outputs["Color"], (1.35, 0.72, 0.42), blend="MULTIPLY")
    emis = N.mix_rgb(iris_mask, N.mix_rgb(1.0, white, (0.30, 0.34, 0.36), blend="MULTIPLY"), fire)
    p = L.principled(N, Base_Color=N.mix_rgb(1.0, base, (0.55, 0.55, 0.55), blend="MULTIPLY"), Roughness=0.34,
                     Coat_Weight=1.0, Coat_Roughness=0.025, Coat_IOR=1.45, Emission_Color=emis,
                     Emission_Strength=N.math("MULTIPLY", glow, N.map_range(iris_mask, 0.0, 1.0, 0.9, 1.15)))
    return finish(p.outputs[0])


def skin_material():
    mat, N, finish = L.material("eyeskin", haze_amount=0.26)
    uv = N.add("ShaderNodeUVMap", uv_map="UVMap")
    t = N.tex(L.image("tex_skin.png"), uv.outputs["UV"])
    bw = N.add("ShaderNodeRGBToBW")
    N.link(t.outputs["Color"], bw.inputs[0])
    col = N.mix_rgb(1.0, t.outputs["Color"], (0.62, 0.47, 0.43), blend="MULTIPLY")
    bmp = N.add("ShaderNodeBump")
    bmp.inputs["Distance"].default_value = 0.9
    bmp.inputs["Strength"].default_value = 1.0
    N.link(bw.outputs[0], bmp.inputs["Height"])
    geo = N.add("ShaderNodeNewGeometry")
    wet = N.map_range(N.noise(geo.outputs["Position"], 0.35, 3.0), 0.45, 0.6, 0.42, 0.18)
    p = L.principled(N, Base_Color=col, Roughness=wet, Normal=bmp.outputs["Normal"], Coat_Weight=0.35, Coat_Roughness=0.1,
                     Emission_Color=col, Emission_Strength=0.035)
    return finish(p.outputs[0])


# ------------------------------------------------------------------ geometry
def eyeball_mesh(mat):
    nu, nv = 200, 140
    rows = []
    for j in range(nv + 1):
        th = math.pi * j / nv              # angle from the forward axis (-Y)
        row = []
        bulge = 0.0
        if th < IRIS * 1.15:
            k = max(0.0, 1 - (th / (IRIS * 1.15)) ** 2)
            bulge = 0.085 * k ** 1.6
        rad = R * (1 + bulge)
        for i in range(nu):
            ph = 2 * math.pi * i / nu
            row.append((rad * math.sin(th) * math.cos(ph), -rad * math.cos(th), rad * math.sin(th) * math.sin(ph)))
        rows.append(row)
    m = L.Mesh()
    m.grid(rows, mat, close_u=True)
    return m.data("eyeball")


WN, HT, HB = 0.94, 0.54, 0.42


def lid_edges(u, closed):
    f = max(0.0, 1 - (u / WN) ** 2)
    tilt = 0.055 * u
    top = HT * f ** 0.62 + tilt
    bot = -HB * f ** 0.78 + tilt
    meet = -0.13 * f ** 0.6 + tilt
    return (top + (meet + 0.004 - top) * closed, bot + (meet - 0.004 - bot) * closed)


def lid_surface(u, s, upper, closed):
    top, bot = lid_edges(u, closed)
    edge = top if upper else bot
    outer_r = 1.19
    w_out = math.sqrt(max(0.02, outer_r ** 2 - u * u)) * (1 if upper else -0.94)
    w = edge + (w_out - edge) * s ** 1.12
    sm = L.smoothstep
    rr = 1.025 + 0.095 * sm(0.0, 0.07, s) - 0.040 * sm(0.07, 0.2, s) + 0.055 * sm(0.55, 1.0, s)
    if upper:
        rr += -0.050 * math.exp(-((s - 0.34) / 0.045) ** 2) + 0.045 * math.exp(-((s - 0.47) / 0.09) ** 2)
    else:
        rr += -0.032 * math.exp(-((s - 0.26) / 0.05) ** 2) + 0.020 * math.exp(-((s - 0.50) / 0.1) ** 2)
    wr = noise.noise(V((u * 4.0, s * 21.0, 3.0 if upper else 9.0))) * 0.014 + noise.noise(V((u * 13.0, s * 38.0, 1.0))) * 0.005
    rr += wr * sm(0.05, 0.2, s)
    depth = math.sqrt(max(rr * rr - u * u - w * w, 0.0))
    y = -max(depth, 0.13 + 0.05 * sm(0.0, 0.07, s))
    return V((u * R, y * R, w * R))


def lid_mesh(upper, closed, mat, lash_mat, wet_mat):
    nu, ns = 150, 46
    m = L.Mesh()
    us = [-1.13 + 2.26 * i / nu for i in range(nu + 1)]
    rows = []
    for j in range(ns + 1):
        s = (j / ns) ** 1.25
        rows.append([lid_surface(u, s, upper, closed) for u in us])
    m.grid(rows, mat, flip=not upper, uv_scale=(2.2, 1.35))
    # wet inner rim
    rim = [lid_surface(u, 0.004, upper, closed) + V((0, -0.015 * R, 0)) for u in us if abs(u) < WN * 0.99]
    m.tube(rim, lambda s: R * 0.017 * (0.35 + math.sin(math.pi * s) ** 0.5), wet_mat, seg=8)
    # lashes
    r = L.rng(11 if upper else 12)
    n = 120 if upper else 70
    for k in range(n):
        u = -WN * 0.93 + 1.86 * WN * (k + r.random() * 0.8) / n
        base = lid_surface(u, 0.045, upper, closed) + V((0, -0.01 * R, 0))
        length = R * (0.27 if upper else 0.13) * r.uniform(0.6, 1.15) * (1 - (u / WN) ** 4 * 0.55)
        up = 1 if upper else -1
        side = u * 0.35 + r.uniform(-0.12, 0.12)
        pts = []
        for i in range(7):
            q = i / 6
            pts.append(base + V((side * length * q, -length * 0.85 * math.sin(q * 1.9) , up * length * (0.55 * q * q - 0.20 * q))))
        m.tube(pts, lambda s, w=r.uniform(0.0095, 0.0150): R * w * (1 - s * 0.9), lash_mat, seg=5, caps=False)
    return m


def build_lid(col, parent, upper, mats):
    skin, lash, wet = mats
    openm = lid_mesh(upper, 0.0, skin, lash, wet)
    shut = lid_mesh(upper, 1.0, skin, lash, wet)
    ob = openm.obj("lid_upper" if upper else "lid_lower", col, parent=parent)
    ob.shape_key_add(name="Basis")
    k = ob.shape_key_add(name="shut")
    k.slider_min, k.slider_max = -0.4, 1.0
    for i, co in enumerate(shut.v):
        k.data[i].co = co
    return ob


def cradle(col, root):
    iron = L.surface_tex("cradle_iron", "tex_rust.png", 0.14, tint=(0.20, 0.21, 0.23), rough=(0.18, 0.44), metal=0.85, bump=0.6)
    rust = L.surface_tex("cradle_rust", "tex_rust.png", 0.21, tint=(0.52, 0.45, 0.41), rough=(0.22, 0.52), metal=0.7, bump=0.8)
    for mm in (iron, rust):
        for node in mm.node_tree.nodes:
            if node.type == "GROUP":
                node.inputs["Amount"].default_value = 0.34
    cable = city.M["cable"]
    lamp = city.M["lamp_red"]
    r = L.rng(41)
    m = L.Mesh()
    m.torus((0, -0.27 * R, 0), 1.215 * R, 0.100 * R, rust, nu=160, nv=16)
    m.torus((0, -0.37 * R, 0), 1.150 * R, 0.034 * R, iron, nu=160, nv=10)
    m.torus((0, -0.31 * R, 0), 1.300 * R, 0.022 * R, iron, nu=160, nv=8)
    m.torus((0, 0.10 * R, 0), 1.34 * R, 0.055 * R, iron, nu=120, nv=10)
    # bolted plates on the collar
    for k in range(44):
        a = 2 * math.pi * k / 44
        c = V((math.cos(a), 0, math.sin(a))) * 1.235 * R
        rot = Matrix.Rotation(-a, 3, "Y")
        m.box(c.x, -0.375 * R, c.z, 0.105 * R, 0.040 * R, 0.13 * R, iron, rot=rot)
        for dz in (-0.042, 0.042):
            p = c + rot @ V((0, 0, dz * R))
            m.sphere((p.x, -0.405 * R, p.z), 0.015 * R, rust, 8, 5)
        if k % 2 == 0:
            d = c.normalized()
            m.beam(d * 1.28 * R + V((0, -0.33 * R, 0)), d * 1.34 * R + V((0, 0.08 * R, 0)), 0.035 * R, iron)
    # struts out to the great ring
    for k in range(28):
        a = 2 * math.pi * (k + 0.5) / 28
        d = V((math.cos(a), 0, math.sin(a)))
        a2 = a + 2 * math.pi / 28
        d2 = V((math.cos(a2), 0, math.sin(a2)))
        m.beam(d * 1.3 * R + V((0, 0.08 * R, 0)), d * 1.56 * R, 0.040 * R, iron)
        m.beam(d * 1.3 * R + V((0, 0.08 * R, 0)), d2 * 1.56 * R, 0.022 * R, iron)
    # dome behind the eyeball
    rows = []
    for j in range(15):
        th = math.pi / 2 * j / 14
        rows.append([(1.24 * R * math.cos(th) * math.cos(a), 0.08 * R + 1.1 * R * math.sin(th), 1.24 * R * math.cos(th) * math.sin(a))
                     for a in (2 * math.pi * i / 64 for i in range(64))])
    m.grid(rows, rust, close_u=True, uv_scale=(6, 3))
    for k in range(16):
        a = 2 * math.pi * k / 16
        pts = [(1.27 * R * math.cos(th) * math.cos(a), 0.08 * R + 1.13 * R * math.sin(th), 1.27 * R * math.cos(th) * math.sin(a))
               for th in (math.pi / 2 * j / 10 for j in range(11))]
        m.tube(pts, 0.035 * R, iron, seg=7, caps=False)
    # side trunnions and hydraulic rams
    for s in (-1, 1):
        for dz in (-0.34, 0.34):
            m.tube([(s * 1.5 * R, 0.15 * R, dz * R), (s * 2.35 * R, 0.5 * R, dz * R * 1.5)], 0.075 * R, iron, seg=12)
            m.tube([(s * 2.0 * R, 0.38 * R, dz * R * 1.34), (s * 2.75 * R, 0.62 * R, dz * R * 1.72)], 0.045 * R, city.M["concrete_dark"], seg=10)
            m.torus((s * 1.55 * R, 0.17 * R, dz * R * 1.02), 0.11 * R, 0.03 * R, rust, axis="X", nu=20, nv=8)
    # cables: dripping underneath, taut above
    for _ in range(46):
        a = r.uniform(math.pi * 1.08, math.pi * 1.92)
        b = a + r.uniform(0.12, 0.7) * r.choice((-1, 1))
        rad = r.uniform(1.28, 1.58) * R
        p0 = (math.cos(a) * rad, r.uniform(-0.12, 0.2) * R, math.sin(a) * rad)
        p1 = (math.cos(b) * rad, r.uniform(-0.12, 0.3) * R, math.sin(b) * rad)
        m.tube(L.catenary(p0, p1, r.uniform(0.12, 0.62) * R, 22), r.uniform(0.007, 0.018) * R, cable, seg=5, caps=False)
    for _ in range(14):
        a = r.uniform(math.pi * 0.12, math.pi * 0.88)
        p0 = (math.cos(a) * 1.55 * R, 0.1 * R, math.sin(a) * 1.55 * R)
        p1 = (math.cos(a) * 3.2 * R + r.uniform(-4, 4), 0.9 * R, 4.2 * R)
        m.tube([p0, p1], r.uniform(0.008, 0.016) * R, cable, seg=5, caps=False)
    for _ in range(10):
        x = r.uniform(-1.1, 1.1) * R
        p0 = (x, 0.05 * R, -math.sqrt(max(0.1, (1.5 * R) ** 2 - x * x)))
        pts = [V(p0) + V((math.sin(i * 0.7 + x) * 0.35, i * 0.05, -i * r.uniform(0.8, 1.7))) for i in range(r.randint(4, 9))]
        m.tube(pts, 0.007 * R, cable, seg=5)
    m.box(0, 0.05 * R, -1.62 * R, 0.5 * R, 0.4 * R, 0.24 * R, rust)
    m.obj("cradle", col, parent=root)

    # the great ring, turning slowly, studded with lamps
    ring = L.Mesh()
    ring.torus((0, 0, 0), 1.575 * R, 0.05 * R, rust, nu=150, nv=12)
    ring.torus((0, -0.02 * R, 0), 1.69 * R, 0.022 * R, iron, nu=150, nv=8)
    for k in range(72):
        a = 2 * math.pi * k / 72
        d = V((math.cos(a), 0, math.sin(a)))
        rot = Matrix.Rotation(-a, 3, "Y")
        ring.beam(d * 1.58 * R, d * 1.69 * R, 0.016 * R, iron)
        if k % 6 == 0:
            c = d * 1.69 * R
            ring.box(c.x, -0.03 * R, c.z, 0.11 * R, 0.1 * R, 0.09 * R, iron, rot=rot)
            ring.sphere((c.x * 1.035, -0.085 * R, c.z * 1.035), 0.020 * R, lamp, 8, 6)
        elif k % 3 == 0:
            c = d * 1.575 * R
            ring.box(c.x, 0, c.z, 0.13 * R, 0.13 * R, 0.07 * R, rust, rot=rot)
    PARTS["ring"] = ring.obj("great_ring", col, parent=root)


def boom(col):
    """Telescopic truss from the gantry to the back of the eye (unit length along +Y)."""
    m = L.Mesh()
    iron = city.M["iron"]
    n = 22
    for sx in (-1, 1):
        for sz in (-1, 1):
            m.beam((sx * 2.2, 0, sz * 2.2), (sx * 2.2, 1, sz * 2.2), 0.55, iron, 0.55)
    for k in range(n):
        y0, y1 = k / n, (k + 1) / n
        for sx in (-1, 1):
            m.beam((sx * 2.2, y0, -2.2), (sx * 2.2, y1, 2.2), 0.24, iron, 0.02)
            m.beam((sx * 2.2, y1, -2.2), (sx * 2.2, y1, 2.2), 0.24, iron, 0.02)
        m.beam((-2.2, y0, 2.2), (2.2, y1, 2.2), 0.24, iron, 0.02)
    m.tube([(0, 0, 0), (0, 1, 0)], 1.1, city.M["rust"], seg=12, caps=False)
    PARTS["boom"] = m.obj("boom", col)


def beam_cone(col, name, color):
    """Unit cone (apex at origin, opening along -Z) filled with an emissive, drifting volume."""
    mat, N, finish = L.material(name, haze=False)
    tc = N.add("ShaderNodeTexCoord")
    sep = N.add("ShaderNodeSeparateXYZ")
    N.link(tc.outputs["Object"], sep.inputs[0])
    along = N.math("MAXIMUM", N.math("MULTIPLY", sep.outputs["Z"], -1.0), 0.002)
    rad = N.math("SQRT", N.math("ADD", N.math("POWER", sep.outputs["X"], 2.0), N.math("POWER", sep.outputs["Y"], 2.0)))
    q = N.math("DIVIDE", rad, along)
    core = N.math("POWER", N.math("MAXIMUM", N.math("SUBTRACT", 1.0, N.math("POWER", q, 2.0)), 0.0), 1.45)
    fall = N.map_range(along, 0.0, 1.0, 1.0, 0.16, smooth=False)
    t = N.value("beam_time", 0.0)
    geo = N.add("ShaderNodeNewGeometry")
    comb = N.add("ShaderNodeCombineXYZ")
    N.link(N.math("MULTIPLY", t, 0.5), comb.inputs["X"])
    N.link(N.math("MULTIPLY", t, 3.0), comb.inputs["Z"])
    smoke = N.noise(N.vmath("ADD", geo.outputs["Position"], comb.outputs[0]), 0.23, 3.0, 0.65)
    smoke = N.map_range(smoke, 0.32, 0.72, 0.45, 1.6)
    k = N.value("beam", 0.02)
    s = N.math("MULTIPLY", N.math("MULTIPLY", core, fall), N.math("MULTIPLY", smoke, k))
    em = N.add("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*color, 1)
    N.link(s, em.inputs["Strength"])
    finish(None, volume=em.outputs[0])
    mat.cycles.volume_step_rate = 1.0
    mat.cycles.emission_sampling = "NONE"
    m = L.Mesh()
    n = 40
    ring = [(math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n), -1.0) for i in range(n)]
    tip = [(0.004 * math.cos(2 * math.pi * i / n), 0.004 * math.sin(2 * math.pi * i / n), -0.001) for i in range(n)]
    m.grid([tip, ring], mat, close_u=True, smooth=False, flip=True)
    m.face(ring[::-1], mat)
    m.face(tip, mat)
    ob = m.obj(name, col)
    ob.visible_shadow = False
    ob.visible_diffuse = False
    return ob, mat


def aim(ob, origin, target):
    d = V(target) - V(origin)
    q = d.to_track_quat("-Z", "Y")
    return q.to_euler(), d.length


def build():
    col = L.collection("eye")
    root = L.empty("eye_root", col, loc=C.EYE_HOME)
    PARTS["root"] = root
    ball_mat = eyeball_material()
    skin = skin_material()
    lash = L.simple("lash", (0.008, 0.006, 0.005), rough=0.45)
    wet = L.simple("waterline", (0.28, 0.07, 0.055), rough=0.08, coat=1.0, emit=(1.0, 0.13, 0.025), emit_strength=0.0)
    PARTS["seam"] = next(n for n in wet.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Emission Strength"]
    gaze = L.empty("gaze", col, parent=root)
    PARTS["gaze"] = gaze
    ball = L.new_obj("eyeball", eyeball_mesh(ball_mat), col, parent=gaze)
    PARTS["ball_mat"] = ball_mat
    PARTS["lid_u"] = build_lid(col, root, True, (skin, lash, wet))
    PARTS["lid_l"] = build_lid(col, root, False, (skin, lash, wet))
    cradle(col, root)
    boom(col)

    spill = bpy.data.lights.new("eye_spill", "AREA")
    spill.shape = "DISK"
    spill.size = R * 1.1
    spill.color = (1.0, 0.36, 0.17)
    spill.energy = 5000.0
    so = L.new_obj("eye_spill", spill, col, parent=root, loc=(0, -R * 1.35, 0), rot=(math.radians(90 - 20), 0, 0))
    so.rotation_euler = (math.radians(70), 0, 0)
    so.visible_camera = False
    so.visible_glossy = False
    PARTS["spill"] = spill

    # a soft cold key so lids and iron have shape against the sky
    key = bpy.data.lights.new("eye_key", "AREA")
    key.shape = "DISK"
    key.size = 14.0
    key.color = (0.62, 0.78, 0.9)
    key.energy = 42000.0
    ko = L.new_obj("eye_key", key, col, parent=root, loc=(-17, -27, 24))
    ko.rotation_euler = V((17, 27, -24)).to_track_quat("-Z", "Y").to_euler()
    ko.visible_camera = False
    ko.visible_glossy = False

    sl = bpy.data.lights.new("searchlight", "SPOT")
    sl.color = (0.86, 0.93, 1.0)
    sl.spot_size = math.radians(9.5)
    sl.spot_blend = 0.45
    sl.shadow_soft_size = 0.35
    sl.energy = 0.0
    PARTS["search"] = L.new_obj("searchlight", sl, col)
    PARTS["search"].visible_glossy = False    # the beam and pupil lamp carry the reflection
    PARTS["beam"], PARTS["beam_mat"] = beam_cone(col, "searchbeam", (0.80, 0.90, 1.0))

    glare_mat = L.emitter("pupil_lamp", (0.92, 0.96, 1.0), 0.0, haze=False)
    gm = L.Mesh()
    gm.sphere((0, 0, 0), 0.42, glare_mat, 20, 12)
    PARTS["pupil_lamp"] = gm.obj("pupil_lamp", col)
    PARTS["pupil_lamp"].visible_shadow = False
    PARTS["glare_mat"] = glare_mat
    return col


# ------------------------------------------------------------------ performance
def eye_position(t):
    h, n = V(C.EYE_HOME), V(C.EYE_NEAR)
    u = L.smoothstep(C.DESCEND_START, C.DESCEND_END, t)
    p = h.lerp(n, u)
    # the mass overshoots and rocks on its cradle when it stops
    d = t - (C.DESCEND_END - 0.25)
    if d > 0:
        w = math.exp(-d * 2.2) * math.sin(d * 9.0)
        p += V((0, -0.9 * w, -0.55 * w))
    p.z += 0.25 * math.sin(t * 0.9) + 0.1 * math.sin(t * 2.3)
    p.x += 0.2 * math.sin(t * 0.57)
    return p


# (time the eye starts to move, point it looks at)
# Frame 0 is the hook: the eye is looking straight into the lens (None), then flicks away.
GLANCES = [(-5.0, None), (0.92, (11.0, 50.0, 0.0)), (1.9, (-9.0, 40.0, 0.0)), (3.35, (5.0, 63.0, 0.0)),
           (4.55, (1.0, 35.0, 14.0)), (5.9, (0.0, 55.0, 30.0)), (6.6, (4.0, 70.0, 36.0)), (7.35, (-5.0, 46.0, 0.0)),
           (8.1, (3.0, 38.0, 0.0))]


def gaze_target(t):
    cam = V(walk.pose(t)[0])
    if t >= C.LIDS_OPEN - 0.05:
        tremor = V((math.sin(t * 31) * 0.12, 0, math.sin(t * 43) * 0.09)) * (1.0 if t < C.SLAM else 0.4)
        return cam + tremor
    cur = cam.copy()
    for start, pt in GLANCES[1:]:
        u = L.smoothstep(start, start + 0.16, t)     # saccade
        cur = cur.lerp(V(pt), u)
    drift = L.smoothstep(GLANCES[1][0], GLANCES[1][0] + 0.2, t)
    return cur + V((math.sin(t * 1.7) * 1.2, math.sin(t * 1.1) * 1.5, 0)) * drift


def seam_glow(t):
    """Red light leaking between the shut lids, throbbing with the heartbeat in the mix."""
    if t < C.BLACKOUT + 0.2 or t > C.LIDS_OPEN + 0.25:
        return 0.0
    base = 2.2 * L.smoothstep(C.BLACKOUT + 0.2, C.LIDS_SHUT + 0.1, t)
    beat = sum(g * math.exp(-((t - b) / 0.075) ** 2) for b, g in ((9.22, 1.0), (9.41, 0.55), (9.96, 1.25), (10.15, 0.7)))
    return (base + 9.0 * beat) * (1.0 - L.smoothstep(C.LIDS_OPEN + 0.02, C.LIDS_OPEN + 0.25, t))


def lid_value(t):
    # held a little wider than normal while it stares at the opening frame
    v = -0.13 * (1.0 - L.smoothstep(0.9, 1.2, t))
    # one slow blink early on, so the viewer knows it is alive
    blink = math.exp(-((t - 2.72) / 0.11) ** 2)
    v = v + (1.0 - v) * blink
    if t >= C.BLACKOUT:
        v = L.smoothstep(C.BLACKOUT + 0.06, C.LIDS_SHUT, t)
    if t >= C.LIDS_OPEN:
        u = L.smoothstep(C.LIDS_OPEN, C.LIDS_WIDE, t)
        v = 1.0 + (-0.24 - 1.0) * u
        d = t - C.LIDS_WIDE
        if d > 0:
            v += 0.07 * math.exp(-d * 8) * math.sin(d * 30)
    return v


def pupil_value(t):
    p = 0.36 + 0.02 * math.sin(t * 2.1) + 0.012 * math.sin(t * 5.3)
    if t >= C.LIDS_OPEN:
        p = 0.60
        p = p + (0.13 - p) * L.smoothstep(C.SLAM - 0.42, C.SLAM - 0.04, t)
        p += 0.03 * math.sin((t - C.SLAM) * 21) * math.exp(-max(0, t - C.SLAM) * 2.5) if t > C.SLAM else 0.0
        if t > C.HEADS_TURN:
            p = 0.13 + 0.09 * L.smoothstep(C.HEADS_TURN, C.HEADS_TURN + 0.8, t)
    return p


def search_state(t):
    """(power 0..1, aim point, cone half angle in degrees)"""
    cam = V(walk.pose(t)[0])
    if t < C.BLACKOUT:
        # sweeping the street ahead, dipping toward the walker, never quite reaching
        x = 8.5 * math.cos(t * 0.62) + 5.0 * math.sin(t * 1.9) * math.exp(-t * 0.25) + 1.0
        y = 66.0 - 8.0 * math.sin(t * 0.46 + 0.2) - max(0.0, t - 6.0) * 3.5
        flick = 1.0 if t < C.BLACKOUT - 0.09 else (0.15 if int(t * 60) % 2 else 0.8)
        return flick, V((x, y, 0.0)), 6.8
    if t < C.SLAM:
        return 0.0, V((0, 40, 0)), 6.8
    d = t - C.SLAM
    power = min(1.0, d / 0.05)
    wob = V((math.sin(t * 3.3) * 0.5, math.sin(t * 2.1) * 0.5, 0))
    aim_pt = cam + V((0, 3.2, -1.66)) + wob
    half = 6.8
    if t > C.HEADS_TURN + 0.25:
        aim_pt = aim_pt.lerp(cam + V((0, 9.0, -1.66)), L.smoothstep(C.HEADS_TURN + 0.25, C.HEADS_TURN + 1.3, t))
    return power, aim_pt, half


def animate(frames):
    root, gaze = PARTS["root"], PARTS["gaze"]
    lid_u = PARTS["lid_u"].data.shape_keys.key_blocks["shut"]
    lid_l = PARTS["lid_l"].data.shape_keys.key_blocks["shut"]
    pupil = L.mat_value(PARTS["ball_mat"], "pupil")
    glow = L.mat_value(PARTS["ball_mat"], "iris_glow")
    beam_k = L.mat_value(PARTS["beam_mat"], "beam")
    beam_t = L.mat_value(PARTS["beam_mat"], "beam_time")
    glare = L.mat_value(PARTS["glare_mat"], "strength")
    search, beam, lamp = PARTS["search"], PARTS["beam"], PARTS["pupil_lamp"]
    ring, boom_ob = PARTS["ring"], PARTS["boom"]
    prev_e = None
    anchor = V((0.0, C.EYE_HOME[1] + 9.0, C.EYE_HOME[2] + 11.5))
    for f in frames:
        t = C.time_of(f)
        pos = eye_position(t)
        L.key(root, f, loc=pos, rot=(TILT * (1.0 + 0.55 * L.smoothstep(C.DESCEND_START, C.DESCEND_END, t)), 0, 0))
        tilt = root.rotation_euler.to_matrix()
        # gaze: aim the eyeball's -Y at the target, within what the lids allow
        tgt = gaze_target(t)
        local = tilt.inverted() @ (tgt - pos)
        yaw = math.atan2(local.x, -local.y)
        pit = math.atan2(local.z, math.hypot(local.x, local.y))
        yaw = max(-0.42, min(0.42, yaw))
        pit = max(-0.40, min(0.30, pit))
        e = (-pit, 0.0, yaw)
        eu = (Matrix.Rotation(yaw, 3, "Z") @ Matrix.Rotation(-pit, 3, "X")).to_euler("XYZ")
        L.key(gaze, f, rot=eu)
        lid = lid_value(t)
        for k, amount in ((lid_u, 1.0), (lid_l, 1.0)):
            k.value = lid
            k.keyframe_insert("value", frame=f)
        L.key_value(PARTS["seam"], f, seam_glow(t))
        L.key_value(pupil, f, pupil_value(t))
        g = 1.0
        if C.BLACKOUT <= t < C.LIDS_OPEN:
            g = 0.5
        if t >= C.LIDS_OPEN:
            g = 1.0 + 1.1 * L.smoothstep(C.LIDS_OPEN, C.LIDS_WIDE, t) + 0.9 * L.smoothstep(C.SLAM - 0.3, C.SLAM, t) - 0.8 * L.smoothstep(C.SLAM + 0.1, C.SLAM + 0.7, t)
        L.key_value(glow, f, g)
        PARTS["spill"].energy = 4200.0 * g * max(0.05, 1.0 - max(0.0, lid))
        PARTS["spill"].keyframe_insert("energy", frame=f)
        spin = 0.07 * t + 1.15 * max(0.0, t - C.LIDS_OPEN) ** 1.35 * 0.35
        L.key(ring, f, rot=(0, spin, 0))
        # boom from the gantry to the back of the eye
        back = pos + tilt @ V((0, R * 1.05, 0.2 * R))
        d = anchor - back
        L.key(boom_ob, f, loc=back, rot=d.to_track_quat("Y", "Z").to_euler(), scale=(1, d.length, 1))
        # searchlight from the pupil
        power, aim_pt, half = search_state(t)
        eye_fwd = tilt @ (eu.to_matrix() @ V((0, -1, 0)))
        origin = pos + eye_fwd * (R * 1.13)
        rot, length = aim(search, origin, aim_pt)
        L.key(search, f, loc=origin, rot=rot)
        data = search.data
        slam_boost = L.smoothstep(C.SLAM, C.SLAM + 0.05, t)
        after = math.exp(-max(0.0, t - C.SLAM) * 3.0) if t >= C.SLAM else 0.0
        data.energy = power * (520000.0 if t < C.SLAM else 150000.0 + 330000.0 * after)
        data.spot_size = math.radians(half * 2)
        data.keyframe_insert("energy", frame=f)
        data.keyframe_insert("spot_size", frame=f)
        L_len = length * 1.04
        radius = math.tan(math.radians(half * 0.94)) * L_len
        L.key(beam, f, loc=origin, rot=rot, scale=(radius, radius, L_len))
        L.key_value(beam_k, f, power * (0.050 + slam_boost * (0.012 + 0.09 * after) if t >= C.SLAM else 0.185))
        L.key_value(beam_t, f, t)
        beam.hide_render = power <= 0.001
        beam.hide_viewport = beam.hide_render
        beam.keyframe_insert("hide_render", frame=f)
        beam.keyframe_insert("hide_viewport", frame=f)
        L.key(lamp, f, loc=pos + eye_fwd * (R * 1.095))
        calm = 1.0 - 0.78 * L.smoothstep(C.SLAM + 0.75, C.HEADS_TURN, t)     # glare dies so the iris reads again
        L.key_value(glare, f, power * (28.0 + slam_boost * (45.0 + 260.0 * after)) * calm)
