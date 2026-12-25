"""The gunship that screams overhead: ducted fans, underside searchlights, strobes, downwash."""
import math

import bpy
from mathutils import Euler, Matrix, Vector

import config as C
import lib as L
import walk
import build_city as city
import build_eye

V = Vector
S = {"parts": [], "rotors": [], "lamps": [], "strobes": []}

PATH = [(3.0, (9.0, -75.0, 34.0)), (4.0, (4.0, -40.0, 22.0)), (4.85, (2.0, -12.0, 15.0)), (5.45, (0.9, 7.0, 12.6)),
        (6.0, (0.1, 19.5, 12.9)), (6.65, (-0.8, 33.0, 15.2)), (7.45, (-2.8, 52.0, 21.5)), (8.35, (-11.0, 72.0, 33.0)),
        (9.2, (-31.0, 86.0, 47.0)), (10.2, (-62.0, 96.0, 60.0))]


def path(t):
    """Catmull-Rom through the waypoints with true time spacing."""
    pts = PATH
    if t <= pts[0][0]:
        return V(pts[0][1])
    if t >= pts[-1][0]:
        return V(pts[-1][1])
    i = 0
    while t > pts[i + 1][0]:
        i += 1
    t0, p0 = pts[i][0], V(pts[i][1])
    t1, p1 = pts[i + 1][0], V(pts[i + 1][1])

    def tangent(k):
        a, b = max(0, k - 1), min(len(pts) - 1, k + 1)
        return (V(pts[b][1]) - V(pts[a][1])) / (pts[b][0] - pts[a][0])

    h = t1 - t0
    u = (t - t0) / h
    u2, u3 = u * u, u ** 3
    return (p0 * (2 * u3 - 3 * u2 + 1) + tangent(i) * ((u3 - 2 * u2 + u) * h)
            + p1 * (-2 * u3 + 3 * u2) + tangent(i + 1) * ((u3 - u2) * h))


def hull_material(name, tint, rough):
    mat, N, finish = L.material(name, haze_amount=0.7)
    tc = N.add("ShaderNodeTexCoord")
    vec = N.vmath("SCALE", tc.outputs["Object"], scale=0.38)
    t = N.tex(L.image("tex_rust.png"), vec, projection="BOX", blend=0.2)
    bw = N.add("ShaderNodeRGBToBW")
    N.link(t.outputs["Color"], bw.inputs[0])
    col = N.mix_rgb(1.0, t.outputs["Color"], tint, blend="MULTIPLY")
    bmp = N.add("ShaderNodeBump")
    bmp.inputs["Distance"].default_value = 0.03
    bmp.inputs["Strength"].default_value = 0.6
    N.link(bw.outputs[0], bmp.inputs["Height"])
    p = L.principled(N, Base_Color=col, Roughness=rough, Metallic=0.8, Normal=bmp.outputs["Normal"], Coat_Weight=0.4, Coat_Roughness=0.1)
    return finish(p.outputs[0])


def build():
    col = L.collection("ship")
    hull = hull_material("ship_hull", (0.30, 0.32, 0.35), 0.27)
    dark = hull_material("ship_dark", (0.10, 0.10, 0.11), 0.35)
    glass = L.simple("ship_glass", (0.01, 0.015, 0.02), rough=0.03, coat=1.0)
    lamp = L.emitter("ship_lamp", (0.85, 0.93, 1.0), 38.0)
    engine = L.emitter("ship_engine", (0.45, 0.70, 1.0), 5.0)
    strobe = L.emitter("ship_strobe", (1.0, 0.03, 0.01), 60.0)
    S["strobe_mat"] = strobe
    root = L.empty("ship_root", col, loc=PATH[0][1])
    S["root"] = root

    m = L.Mesh()
    sections = [(-7.0, 0.30, 0.28, 0.42), (-5.4, 0.85, 0.60, 0.32), (-3.0, 1.75, 1.05, 0.10), (-0.5, 2.15, 1.30, 0.0),
                (1.8, 2.05, 1.22, 0.0), (3.9, 1.60, 0.98, -0.10), (5.6, 0.98, 0.58, -0.30), (7.1, 0.28, 0.18, -0.46)]
    rows = []
    n = 28
    for (y, hw, hh, zc) in sections:
        row = []
        for i in range(n):
            a = 2 * math.pi * i / n
            cx, sx = math.cos(a), math.sin(a)
            x = hw * math.copysign(abs(cx) ** 0.55, cx)
            z = hh * math.copysign(abs(sx) ** 0.55, sx)
            if z < 0:
                z *= 0.82
            row.append((x, y, zc + z))
        rows.append(row)
    m.grid(rows, hull, close_u=True, smooth=False, flip=True)
    m.face(rows[0], dark)
    m.face(rows[-1][::-1], dark)
    # cockpit
    m.sphere((0, 4.0, 0.62), 1.0, glass, 20, 12, scale=(0.95, 1.9, 0.55))
    # armour plates, ribs, belly gear
    r = L.rng(52)
    for y in (-3.6, -2.0, -0.4, 1.2, 2.8):
        for s in (-1, 1):
            m.box(s * 2.08, y, 0.15, 0.22, 1.25, 0.9, dark)
            m.box(s * 2.2, y, -0.45, 0.14, 0.7, 0.28, hull)
    for _ in range(40):
        y = r.uniform(-3.6, 3.4)
        x = r.uniform(-1.5, 1.5)
        m.box(x, y, -1.07 - r.uniform(0, 0.14), r.uniform(0.15, 0.7), r.uniform(0.2, 0.9), r.uniform(0.08, 0.28), dark)
    for x in (-0.9, -0.5, 0.55, 0.95):
        m.tube([(x, -3.8, -1.05), (x, 0.0, -1.28), (x * 0.8, 3.6, -1.0)], 0.07, hull, seg=8)
    m.box(0, 0.2, -1.45, 1.5, 2.6, 0.45, dark)
    # wings and ducts
    for s in (-1, 1):
        m.box(s * 3.3, 0.1, 0.15, 2.6, 1.9, 0.24, hull)
        m.box(s * 3.3, -0.6, 0.0, 2.7, 0.45, 0.4, dark)
        for (cx, cy, R, z) in ((s * 6.1, 0.1, 2.0, 0.2), (s * 3.15, -5.5, 1.15, 0.65)):
            m.torus((cx, cy, z), R, 0.30, hull, axis="Z", nu=56, nv=14)
            m.torus((cx, cy, z + 0.22), R * 0.97, 0.13, dark, axis="Z", nu=56, nv=8)
            m.torus((cx, cy, z - 0.28), R * 0.92, 0.07, dark, axis="Z", nu=56, nv=8)
            for k in range(4):
                a = math.pi / 4 + k * math.pi / 2
                m.beam((cx, cy, z - 0.2), (cx + R * math.cos(a), cy + R * math.sin(a), z - 0.2), 0.1, dark)
            m.sphere((cx, cy, z), R * 0.22, dark, 14, 9, scale=(1, 1, 1.4))
            m.torus((cx, cy, z - 0.33), R * 0.60, 0.035, engine, axis="Z", nu=40, nv=6)
            for k in range(10):
                a = 2 * math.pi * k / 10
                m.box(cx + (R + 0.29) * math.cos(a), cy + (R + 0.29) * math.sin(a), z, 0.14, 0.14, 0.36, dark, rot=Matrix.Rotation(a, 3, "Z"))
        m.beam((s * 1.0, -4.6, 0.5), (s * 2.2, -5.5, 0.65), 0.4, hull)
        # tail fins
        fin = [(s * 0.55, -5.2, 0.7), (s * 1.9, -7.9, 2.7), (s * 2.0, -8.7, 2.7), (s * 0.5, -6.8, 0.6)]
        m.face(fin, hull)
        m.face(fin[::-1], dark)
        m.sphere((s * 8.45, 0.1, 0.2), 0.14, strobe, 10, 7)
        m.sphere((s * 1.98, -8.35, 2.75), 0.12, strobe, 10, 7)
        for y in (1.9, 2.9):
            m.tube([(s * 1.7, y - 0.8, -0.95), (s * 1.7, y + 0.8, -0.95)], 0.2, dark, seg=10)
    m.sphere((0, 6.95, -0.62), 0.16, strobe, 10, 7)
    m.tube([(0.3, -6.9, 0.7), (0.35, -8.8, 1.1)], 0.04, dark, seg=6)
    m.tube([(0, -1.0, 1.25), (0, -2.0, 2.5)], 0.035, dark, seg=6)
    # underside lamps
    for (x, y, z, rad) in ((-1.15, 3.55, -1.0, 0.30), (1.15, 3.55, -1.0, 0.30), (0.0, -1.2, -1.72, 0.22), (-1.7, -2.4, -0.85, 0.13), (1.7, -2.4, -0.85, 0.13)):
        m.sphere((x, y, z), rad, lamp, 16, 10, scale=(1, 1, 0.45))
        m.torus((x, y, z - 0.02), rad * 1.15, rad * 0.2, dark, axis="Z", nu=24, nv=8)
    body = m.obj("gunship", col, parent=root)
    S["parts"].append(body)

    # rotors
    for s in (-1, 1):
        for (cx, cy, R, z) in ((s * 6.1, 0.1, 2.0, 0.2), (s * 3.15, -5.5, 1.15, 0.65)):
            rm = L.Mesh()
            for k in range(11):
                a = 2 * math.pi * k / 11
                d = V((math.cos(a), math.sin(a), 0))
                side = V((-math.sin(a), math.cos(a), 0))
                w = R * 0.17
                rm.face([d * R * 0.2 + side * w * 0.3 + V((0, 0, 0.07)), d * R * 0.88 + side * w + V((0, 0, 0.09)),
                         d * R * 0.88 - side * w * 0.2 - V((0, 0, 0.07)), d * R * 0.2 - side * w * 0.3 - V((0, 0, 0.05))], dark)
            rot = rm.obj("rotor", col, parent=root, loc=(cx, cy, z))
            S["rotors"].append((rot, s))
            S["parts"].append(rot)

    for i, (x, y) in enumerate(((-1.15, 3.55), (1.15, 3.55))):
        light = bpy.data.lights.new(f"ship_search_{i}", "SPOT")
        light.color = (0.85, 0.93, 1.0)
        light.spot_size = math.radians(21)
        light.spot_blend = 0.5
        light.shadow_soft_size = 0.2
        light.energy = 22000.0
        lo = L.new_obj(f"ship_search_{i}", light, col)
        cone, cmat = build_eye.beam_cone(col, f"ship_beam_{i}", (0.80, 0.90, 1.0))
        S["lamps"].append((lo, cone, cmat, V((x, y, -1.15))))
        S["parts"] += [lo, cone]
    under = bpy.data.lights.new("ship_glow", "AREA")
    under.shape = "RECTANGLE"
    under.size, under.size_y = 3.0, 7.0
    under.color = (0.55, 0.72, 1.0)
    under.energy = 260.0
    ug = L.new_obj("ship_glow", under, col, parent=root, loc=(0, 0, -2.1))
    S["parts"].append(ug)
    red = bpy.data.lights.new("ship_red", "POINT")
    red.color = (1.0, 0.04, 0.02)
    red.energy = 0.0
    red.shadow_soft_size = 0.3
    ro = L.new_obj("ship_red", red, col, parent=root, loc=(0, -3.0, -2.2))
    S["red"] = red
    S["parts"].append(ro)


def animate(frames):
    root = S["root"]
    water = city.M["water"]
    gust = L.mat_value(water, "gust")
    gust_y = L.mat_value(water, "gust_y")
    strobe = L.mat_value(S["strobe_mat"], "strength")
    prev_yaw = 0.0
    for f in frames:
        t = C.time_of(f)
        p = path(t)
        v = (path(t + 0.06) - path(t - 0.06)) / 0.12
        a = (path(t + 0.15) - 2 * p + path(t - 0.15)) / 0.0225
        yaw = math.atan2(-v.x, v.y) if v.length > 1 else prev_yaw
        prev_yaw = yaw
        climb = math.atan2(v.z, math.hypot(v.x, v.y))
        pitch = -math.radians(7) + climb * 0.5
        roll = max(-0.45, min(0.45, math.atan2(-a.x, 30.0) * 1.6))
        shake = Vector((math.sin(t * 47) * 0.025, 0, math.sin(t * 61) * 0.03))
        rot = (Matrix.Rotation(yaw, 3, "Z") @ Matrix.Rotation(pitch, 3, "X") @ Matrix.Rotation(roll, 3, "Y")).to_euler("XYZ")
        L.key(root, f, loc=p + shake, rot=rot)
        for rotor, s in S["rotors"]:
            L.key(rotor, f, rot=(0, 0, s * t * 61.0))
        visible = 3.3 <= t <= 9.6
        mat = Matrix.Translation(p) @ rot.to_matrix().to_4x4()
        # While the ship is still behind the walker its beams would fill the frame as flat
        # haze, so they thicken only as it passes overhead.
        ahead = min(1.0, max(0.0, (p.y - walk.pose(t)[0][1] + 6.0) / 18.0))
        ahead = ahead * ahead * (3 - 2 * ahead)
        beam = 0.16 * (0.08 + 0.92 * ahead)
        for i, (lo, cone, cmat, local) in enumerate(S["lamps"]):
            origin = mat @ local
            sweep = math.sin(t * 4.2 + i * 2.6)
            target = V((origin.x + (-3.5 if i == 0 else 3.5) + 3.0 * sweep, origin.y + 7.0 + 4.0 * math.cos(t * 3.1 + i), 0.0))
            r, length = build_eye.aim(lo, origin, target)
            L.key(lo, f, loc=origin, rot=r)
            lo.data.energy = 22000.0 * (0.12 + 0.88 * ahead)
            lo.data.keyframe_insert("energy", frame=f)
            radius = math.tan(math.radians(9.0)) * length
            L.key(cone, f, loc=origin, rot=r, scale=(radius, radius, length))
            L.key_value(L.mat_value(cmat, "beam"), f, beam if visible else 0.0)
            L.key_value(L.mat_value(cmat, "beam_time"), f, t * 3.0)
        blink = 1.0 if (t * 2.6) % 1.0 < 0.22 else 0.06
        L.key_value(strobe, f, 70.0 * blink)
        S["red"].energy = 900.0 * blink
        S["red"].keyframe_insert("energy", frame=f)
        for ob in S["parts"]:
            ob.hide_render = not visible
            ob.hide_viewport = not visible
            ob.keyframe_insert("hide_render", frame=f)
            ob.keyframe_insert("hide_viewport", frame=f)
        near = math.exp(-((t - C.SHIP_OVERHEAD - 0.25) / 0.75) ** 2)
        L.key_value(gust, f, near)
        L.key_value(gust_y, f, p.y)
