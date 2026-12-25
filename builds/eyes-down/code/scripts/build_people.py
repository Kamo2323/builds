"""The citizens: hooded translucent ponchos, heads bowed, until every blank face turns to the camera."""
import math

import bpy
from mathutils import Euler, Matrix, Vector, noise

import config as C
import lib as L
import walk

V = Vector
M = {}
PEOPLE = []        # dicts: body, head, pos, delay
BOW = 0.80


def poncho_material(name, tint, clear):
    """Thin wet plastic: see-through face on, milky and glossy at the edges."""
    mat, N, finish = L.material(name, haze_amount=1.0)
    geo = N.add("ShaderNodeNewGeometry")
    tc = N.add("ShaderNodeTexCoord")
    wr = N.noise(N.vmath("MULTIPLY", tc.outputs["Object"], (14.0, 14.0, 5.0)), 1.0, 2.0)
    drops = N.noise(tc.outputs["Object"], 110.0, 1.0)
    bmp = N.add("ShaderNodeBump")
    bmp.inputs["Distance"].default_value = 0.028
    bmp.inputs["Strength"].default_value = 0.85
    N.link(wr, bmp.inputs["Height"])
    bmp2 = N.add("ShaderNodeBump")
    bmp2.inputs["Distance"].default_value = 0.0022
    N.link(N.map_range(drops, 0.58, 0.7, 0.0, 1.0), bmp2.inputs["Height"])
    N.link(bmp.outputs["Normal"], bmp2.inputs["Normal"])
    p = L.principled(N, Base_Color=tint, Roughness=0.12, IOR=1.5, Specular_IOR_Level=1.0, Coat_Weight=1.0,
                     Coat_Roughness=0.035, Coat_Normal=bmp.outputs["Normal"], Normal=bmp2.outputs["Normal"])
    lw = N.add("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.35
    N.link(bmp.outputs["Normal"], lw.inputs["Normal"])
    see = N.math("MULTIPLY", N.math("SUBTRACT", 1.0, lw.outputs["Facing"]), clear)
    tr = N.add("ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = (0.82, 0.87, 0.9, 1)
    mix = N.add("ShaderNodeMixShader")
    N.link(see, mix.inputs[0])
    N.link(p.outputs[0], mix.inputs[1])
    N.link(tr.outputs[0], mix.inputs[2])
    return finish(mix.outputs[0])


def make_materials():
    M["poncho"] = [poncho_material("poncho_a", (0.17, 0.21, 0.235), 0.74),
                   poncho_material("poncho_b", (0.12, 0.15, 0.175), 0.68),
                   poncho_material("poncho_c", (0.23, 0.265, 0.28), 0.78)]
    M["cloth"] = L.simple("black_cloth", (0.010, 0.011, 0.013), rough=0.62)
    M["rubber"] = L.simple("rubber", (0.006, 0.006, 0.007), rough=0.22, coat=0.5)
    M["skin"] = L.simple("hand_skin", (0.20, 0.12, 0.095), rough=0.42)
    # the face sits in hood shadow until it is raised, then it is bone white
    mat, N, finish = L.material("porcelain", haze_amount=0.7)
    lit = N.value("lit", 0.0)
    col = N.mix_rgb(lit, (0.055, 0.050, 0.047), (0.80, 0.78, 0.73))
    p = L.principled(N, Base_Color=col, Roughness=0.17, Coat_Weight=1.0, Coat_Roughness=0.05,
                     Emission_Color=(0.78, 0.82, 0.85), Emission_Strength=N.math("MULTIPLY", lit, 0.055))
    M["porcelain"] = finish(p.outputs[0])
    # dark holes, until the very end, when every one of them lights up like the Eye
    M["socket"] = L.simple("socket", (0.003, 0.002, 0.002), rough=0.3, emit=(1.0, 0.035, 0.004), emit_strength=0.0)
    mat, N, finish = L.material("eyeglint", haze_amount=0.4)
    em = N.add("ShaderNodeEmission")
    em.inputs["Color"].default_value = (1.0, 0.10, 0.03, 1)
    N.link(N.value("strength", 0.0), em.inputs["Strength"])
    finish(em.outputs[0])
    M["glint"] = mat


PROFILE = [(1.545, 0.068, 0.075), (1.50, 0.135, 0.112), (1.435, 0.222, 0.137), (1.33, 0.246, 0.152), (1.12, 0.228, 0.158),
           (0.92, 0.246, 0.172), (0.70, 0.282, 0.198), (0.48, 0.322, 0.226)]


def _profile(z):
    for (z0, a0, b0), (z1, a1, b1) in zip(PROFILE, PROFILE[1:]):
        if z1 <= z <= z0:
            u = (z0 - z) / (z0 - z1)
            return a0 + (a1 - a0) * u, b0 + (b1 - b0) * u
    return PROFILE[-1][1], PROFILE[-1][2]


def poncho_rows(seed, nz=38, nu=64):
    r = L.rng(seed)
    ph1, ph2, ph3 = r.uniform(0, 6.3), r.uniform(0, 6.3), r.uniform(0, 6.3)
    hem = r.uniform(0.49, 0.58)
    rows = []
    for j in range(nz):
        q = j / (nz - 1)
        row = []
        for i in range(nu):
            a = 2 * math.pi * i / nu
            wave = math.sin(a * 2 + ph3) * 0.030 + math.sin(a * 5 + ph1) * 0.012
            z = 1.545 + (hem - 1.545) * q + wave * q ** 3
            rx, ry = _profile(z)
            amp = 0.020 + 0.150 * max(0.0, q - 0.20) ** 1.15
            ridge = (1.0 - abs(math.sin(a * 3.5 + ph1 + z * 2.2))) ** 3 - 0.25
            fold = (ridge * 0.9 + math.sin(a * 11 + ph2 - z * 6.0) * 0.16
                    + noise.noise(V((a * 2.6, z * 8.0, seed * 0.37))) * 0.55)
            k = 1 + amp * fold
            row.append((rx * k * math.cos(a), ry * k * math.sin(a), z))
        rows.append(row)
    return rows


def body_mesh(seed):
    r = L.rng(seed * 7 + 1)
    m = L.Mesh()
    poncho = M["poncho"][seed % 3]
    m.grid(poncho_rows(seed), poncho, close_u=True, flip=True)
    # torso under the plastic
    m.tube([(0, 0.012, 0.74), (0, 0.012, 0.92), (0, 0.012, 1.12), (0, 0.012, 1.30), (0, 0.012, 1.40), (0, 0.012, 1.47)],
           lambda q: float(__import__("numpy").interp(q, [0, 0.2, 0.4, 0.6, 0.8, 1.0], [0.125, 0.105, 0.105, 0.120, 0.095, 0.048])), M["cloth"], seg=16)
    for s in (-1, 1):
        sway = r.uniform(-0.015, 0.02)
        arm = [(s * 0.19, 0.0, 1.39), (s * 0.255, -0.005, 1.21), (s * 0.295, -0.015 + sway, 1.02),
               (s * 0.308, -0.035 + sway, 0.86), (s * 0.310, -0.045 + sway, 0.79)]
        m.tube(arm, lambda q: 0.052 - 0.022 * q, M["cloth"], seg=10)
        # plastic sleeve, creased at the elbow
        sleeve = [(s * 0.140, 0.0, 1.425), (s * 0.205, -0.002, 1.345), (s * 0.255, -0.006, 1.20), (s * 0.288, -0.012 + sway, 1.08),
                  (s * 0.304, -0.020 + sway, 0.98), (s * 0.314, -0.032 + sway, 0.885)]
        m.tube(sleeve, lambda q, k=r.uniform(0, 6): 0.045 + 0.025 * min(1.0, q * 3.5) - 0.012 * q + 0.008 * math.sin(q * 17 + k) * q, poncho, seg=16, caps=False)
        # hand with fingers
        hx, hy = s * 0.310, -0.047 + sway
        m.sphere((hx, hy, 0.755), 0.034, M["skin"], 10, 7, scale=(0.75, 1.05, 1.35))
        for k in range(4):
            fy = hy - 0.024 + k * 0.016
            m.tube([(hx, fy, 0.735), (hx - s * 0.004, fy, 0.700), (hx - s * 0.012, fy, 0.672)], lambda q: 0.0095 - 0.003 * q, M["skin"], seg=6)
        # leg and boot
        lx = s * (0.095 + r.uniform(0, 0.012))
        m.tube([(lx * 0.85, 0.01, 0.80), (lx, 0.005, 0.56), (lx * 1.08, 0.0, 0.36)], lambda q: 0.082 - 0.022 * q, M["cloth"], seg=12)
        bx = lx * 1.1
        m.tube([(bx, 0.0, 0.42), (bx, 0.0, 0.24), (bx, 0.005, 0.09)], lambda q: 0.072 - 0.012 * math.sin(q * math.pi), M["rubber"], seg=12)
        m.torus((bx, 0.0, 0.42), 0.070, 0.008, M["rubber"], axis="Z", nu=16, nv=6)
        m.sphere((bx, -0.045, 0.055), 0.072, M["rubber"], 14, 9, scale=(0.95, 1.75, 0.78))
        m.box(bx, -0.04, 0.012, 0.135, 0.25, 0.026, M["rubber"])
    return m.data(f"citizen_body_{seed}")


def head_mesh(seed):
    """Origin at the top of the neck pivot; the face looks down -Y."""
    r = L.rng(seed * 13 + 5)
    m = L.Mesh()
    m.tube([(0, 0.012, -0.04), (0, 0.004, 0.055)], 0.045, M["cloth"], seg=10)
    # porcelain face / skull
    nu, nv = 48, 36
    centre = V((0, -0.002, 0.135))
    pts = []
    for j in range(nv + 1):
        el = -math.pi / 2 + math.pi * j / nv
        row = []
        for i in range(nu):
            a = 2 * math.pi * i / nu - math.pi / 2          # i = 0 is dead ahead (-Y)
            d = V((math.cos(el) * math.cos(a), math.cos(el) * math.sin(a), math.sin(el)))
            rx, ry, rz = 0.086, 0.100, 0.122
            if d.z < -0.2:
                rx *= 1 + (d.z + 0.2) * 0.38            # jaw narrows
            p = V((d.x * rx, d.y * ry, d.z * rz))
            front = max(0.0, -d.y)
            for ex in (-0.031, 0.031):
                dist = math.hypot((p.x - ex) / 0.021, (p.z - 0.014) / 0.0125)
                p.y += 0.017 * front * math.exp(-dist ** 4)
                brow = math.hypot((p.x - ex) / 0.030, (p.z - 0.034) / 0.008)
                p.y -= 0.0055 * front * math.exp(-brow ** 2)
            nose = math.exp(-(p.x / 0.011) ** 2) * math.exp(-((p.z + 0.010) / 0.030) ** 2)
            p.y -= 0.016 * front * nose
            lips = math.exp(-(p.x / 0.025) ** 4) * math.exp(-((p.z + 0.058) / 0.007) ** 2)
            p.y -= 0.0035 * front * lips
            row.append(centre + p)
        pts.append(row)
    m.grid(pts, M["porcelain"], close_u=True)
    for ex in (-0.031, 0.031):
        m.sphere((ex, -0.0845, 0.149), 0.0115, M["socket"], 14, 8, scale=(1.55, 0.5, 0.78))
        m.sphere((ex, -0.0910, 0.149), 0.0036, M["glint"], 8, 5)
    # hood: open toward -Y, peaked at the back
    poncho = M["poncho"][seed % 3]
    rows = []
    n_a, n_p = 22, 56
    open_to = math.radians(128 + r.uniform(-4, 6))
    for j in range(n_a + 1):
        al = 0.02 + (open_to - 0.02) * j / n_a          # 0 = back of the head
        row = []
        for i in range(n_p):
            ph = 2 * math.pi * i / n_p
            top = max(0.0, math.sin(ph))
            low = max(0.0, -math.sin(ph))
            rx, ry, rz = 0.134, 0.150, 0.162
            x = rx * math.sin(al) * math.cos(ph)
            y = ry * math.cos(al)
            z = rz * math.sin(al) * math.sin(ph)
            peak = top ** 3 * math.exp(-((al - 0.75) / 0.42) ** 2)
            y += 0.030 * peak
            z += 0.045 * peak
            front = max(0.0, (al - 1.5) / 0.75)
            y -= 0.078 * front * top                     # brim juts forward over the brow
            z -= 0.075 * low ** 2 * math.sin(al)         # drapes onto the shoulders
            x *= 1 + 0.45 * low ** 2
            wr = 1 + 0.035 * noise.noise(V((ph * 3.0, al * 5.0, seed * 1.9)))
            row.append((x * wr, 0.018 + y * wr, 0.150 + z * wr))
        rows.append(row)
    m.grid(rows, poncho, close_u=True)
    rim = [rows[-1][i] for i in range(n_p)] + [rows[-1][0]]
    m.tube(rim, 0.0065, poncho, seg=6, caps=False)
    return m.data(f"citizen_head_{seed}")


def layout():
    r = L.rng(2024)
    spots = []
    for side in (-1, 1):
        for row, (x, keep, y0) in enumerate(((3.55, 1.0, 3.4), (4.75, 0.93, 2.9), (6.05, 0.62, 4.0))):
            y = y0 + (0.4 if side > 0 else 0.0) + row * 0.37
            while y < 150.0:
                if r.random() < keep and (row < 2 or y < 55):
                    spots.append((side * (x + r.uniform(-0.09, 0.09)), y + r.uniform(-0.08, 0.08), side, r.uniform(0.94, 1.06)))
                y += (1.16 if y < 60 else 1.45)
    # two standing closer in, waiting at arm's length for the end
    spots.append((-2.20, 16.4, -1, 1.04))
    spots.append((2.05, 17.9, 1, 0.98))
    return spots


def build():
    col = L.collection("people")
    make_materials()
    bodies = [body_mesh(i) for i in range(9)]
    heads = [head_mesh(i) for i in range(9)]
    r = L.rng(77)
    for i, (x, y, side, size) in enumerate(layout()):
        v = r.randrange(9)
        face = math.radians((64 if side < 0 else -64) + r.uniform(-5, 5))
        body = L.new_obj(f"cit_{i}", bodies[v], col, loc=(x, y, -0.012), rot=(0, 0, face), scale=(size, size, size))
        head = L.new_obj(f"cit_head_{i}", heads[(v // 3) * 3 + v % 3], col, parent=body, loc=(0, -0.022, 1.505))
        head.rotation_euler = (BOW + r.uniform(-0.05, 0.05), 0, r.uniform(-0.03, 0.03))
        PEOPLE.append(dict(body=body, head=head, pos=V((x, y, -0.012)), face=face, size=size,
                           delay=r.uniform(0.0, 0.075), bow=head.rotation_euler.copy(), phase=r.uniform(0, 6.28)))
    return col


def _ease_back(u):
    u = min(1.0, max(0.0, u))
    c1 = 1.35
    return 1 + (c1 + 1) * (u - 1) ** 3 + c1 * (u - 1) ** 2


def animate(frames):
    glint = L.mat_value(M["glint"], "strength")
    lit = L.mat_value(M["porcelain"], "lit")
    socket = next(n for n in M["socket"].node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Emission Strength"]
    frames = list(frames)
    cams = {f: V(walk.pose(C.time_of(f))[0]) for f in frames}
    for p in PEOPLE:
        body, head = p["body"], p["head"]
        start = C.HEADS_TURN + p["delay"]
        inv = Matrix.Rotation(-p["face"], 3, "Z")
        head.rotation_euler = p["bow"]
        head.keyframe_insert("rotation_euler", frame=frames[0])
        head.keyframe_insert("rotation_euler", frame=C.frame_of(start) - 1)
        prev = p["bow"].copy()
        for f in frames:
            t = C.time_of(f)
            if t < start:
                continue
            neck = p["pos"] + V((0, 0, 1.64 * p["size"]))
            local = inv @ (cams[f] - neck)
            yaw = math.atan2(local.x, -local.y)
            pitch = -math.atan2(local.z, math.hypot(local.x, local.y))
            u = _ease_back((t - start) / 0.19)
            e = Euler((p["bow"].x + (pitch - p["bow"].x) * u, 0.0, p["bow"].z + (yaw - p["bow"].z) * u), "XYZ")
            head.rotation_euler = e
            head.keyframe_insert("rotation_euler", frame=f)
        # breathing, only where it can be seen
        if p["pos"].y < 22:
            for f in frames[::3]:
                t = C.time_of(f)
                calm = 0.0 if t >= C.HEADS_TURN else 1.0
                s = p["size"]
                body.scale = (s, s, s * (1 + 0.0045 * calm * math.sin(t * 1.55 + p["phase"])))
                body.keyframe_insert("scale", frame=f)
    for f in frames:
        t = C.time_of(f)
        ignite = 0.0 if t < C.RELEASE - 0.005 else 1.0 + 0.9 * math.exp(-(t - C.RELEASE) / 0.08)
        L.key_value(glint, f, 7.0 * L.smoothstep(C.HEADS_TURN + 0.12, C.HEADS_TURN + 0.55, t) + 9.0 * ignite)
        L.key_value(socket, f, 5.2 * ignite)
        # the faces fall back into shadow so that only the eyes are left
        dim = 1.0 - 0.86 * L.smoothstep(C.RELEASE - 0.01, C.RELEASE + 0.07, t)
        L.key_value(lit, f, L.smoothstep(C.HEADS_TURN, C.HEADS_TURN + 0.20, t) * dim)
