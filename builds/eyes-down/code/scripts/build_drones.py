"""Three sentry drones, the eye's little ones. They come over the walker's head in the first
second, light up the crowd as they pass and fly back to the eye, shrinking against it.
"""
import math

import bpy
from mathutils import Matrix, Vector

import build_eye
import config as C
import lib as L

V = Vector

# (time, position). Plain literals: the sound mix reads this list to pan and Doppler each drone.
DRONES = [
    [(-0.6, (-2.6, -10.0, 5.6)), (0.40, (-1.9, 0.6, 4.3)), (1.05, (-1.5, 7.2, 4.1)), (2.05, (-3.0, 19.5, 6.6)),
     (3.20, (-4.6, 36.0, 15.0)), (4.50, (-7.0, 52.0, 25.0)), (5.60, (-11.0, 62.0, 31.0))],
    [(-0.4, (2.9, -11.5, 5.0)), (0.78, (2.3, 1.6, 4.0)), (1.45, (1.9, 8.6, 4.2)), (2.50, (2.9, 20.5, 6.3)),
     (3.75, (6.0, 38.0, 17.0)), (5.00, (9.0, 55.0, 29.0)), (5.90, (12.0, 66.0, 36.0))],
    [(0.0, (0.9, -15.0, 8.0)), (1.30, (0.5, 2.2, 5.6)), (2.05, (-0.2, 11.0, 6.0)), (3.00, (-1.6, 27.0, 11.5)),
     (4.15, (-0.5, 49.0, 22.0)), (5.20, (2.5, 64.0, 30.0)), (6.00, (6.0, 74.0, 38.0))],
]
SIZE = [1.0, 0.92, 1.12]
S = []


def path(i, t):
    """Catmull-Rom through drone i's waypoints with true time spacing."""
    pts = DRONES[i]
    if t <= pts[0][0]:
        return V(pts[0][1])
    if t >= pts[-1][0]:
        return V(pts[-1][1])
    k = 0
    while t > pts[k + 1][0]:
        k += 1

    def tangent(n):
        a, b = max(0, n - 1), min(len(pts) - 1, n + 1)
        return (V(pts[b][1]) - V(pts[a][1])) / (pts[b][0] - pts[a][0])

    t0, t1 = pts[k][0], pts[k + 1][0]
    h = t1 - t0
    u = (t - t0) / h
    u2, u3 = u * u, u ** 3
    return (V(pts[k][1]) * (2 * u3 - 3 * u2 + 1) + tangent(k) * ((u3 - 2 * u2 + u) * h)
            + V(pts[k + 1][1]) * (-2 * u3 + 3 * u2) + tangent(k + 1) * ((u3 - u2) * h))


def body(col, i, mats):
    hull, dark, ring, iris, red = mats
    root = L.empty(f"drone_{i}", col)
    parts = []
    m = L.Mesh()
    m.sphere((0, 0, 0), 0.27, hull, 28, 18, scale=(1.0, 1.15, 0.78))
    m.sphere((0, -0.04, 0.13), 0.19, dark, 20, 12, scale=(1.0, 1.35, 0.55))
    # the eye it looks with: a red iris behind a black bezel, facing backwards at the walker
    m.torus((0, -0.315, -0.015), 0.115, 0.030, dark, axis="Y", nu=48, nv=10)
    m.torus((0, -0.322, -0.015), 0.070, 0.016, iris, axis="Y", nu=40, nv=8)
    m.sphere((0, -0.318, -0.015), 0.022, iris, 10, 8)
    for sx in (-1, 1):
        for sy in (-1, 1):
            cx, cy = sx * 0.55, sy * 0.46
            m.beam((sx * 0.17, sy * 0.17, 0.03), (sx * 0.40, sy * 0.33, 0.055), 0.065, hull)
            m.torus((cx, cy, 0.06), 0.245, 0.044, hull, axis="Z", nu=40, nv=12)
            m.torus((cx, cy, 0.022), 0.215, 0.010, ring, axis="Z", nu=40, nv=6)
            m.sphere((cx, cy, 0.06), 0.045, dark, 10, 8)
            for a in (0.0, 2.094, 4.189):
                m.beam((cx, cy, 0.045), (cx + 0.23 * math.cos(a), cy + 0.23 * math.sin(a), 0.045), 0.014, dark)
    for x, y, drop in ((-0.12, 0.1, 0.42), (0.13, -0.02, 0.30), (0.02, 0.2, 0.55)):
        m.tube([(x, y, -0.16), (x * 1.3, y - 0.05, -0.16 - drop)], 0.006, dark, seg=5, caps=False)
    m.box(0, 0.05, -0.23, 0.22, 0.30, 0.09, dark)
    m.sphere((0, 0.17, -0.27), 0.055, ring, 12, 8)
    parts.append(m.obj(f"drone_body_{i}", col, parent=root))
    beacon = L.Mesh()
    beacon.sphere((0, 0.0, 0.27), 0.032, red, 10, 8)
    beacon.sphere((0, 0.36, 0.0), 0.024, red, 10, 8)
    parts.append(beacon.obj(f"drone_beacon_{i}", col, parent=root))
    rotors = []
    for k, (sx, sy) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
        rm = L.Mesh()
        for a in (0.0, math.pi):
            d = V((math.cos(a), math.sin(a), 0))
            side = V((-d.y, d.x, 0))
            rm.face([d * 0.04 + side * 0.012, d * 0.205 + side * 0.030 + V((0, 0, 0.008)),
                     d * 0.205 - side * 0.006 - V((0, 0, 0.008)), d * 0.04 - side * 0.012], dark)
        ob = rm.obj(f"drone_rotor_{i}_{k}", col, parent=root, loc=(sx * 0.55, sy * 0.46, 0.065))
        rotors.append((ob, 1 if (sx * sy) > 0 else -1))
        parts.append(ob)
    return root, parts, rotors


def build():
    col = L.collection("drones")
    mats = (L.simple("drone_hull", (0.055, 0.060, 0.068), rough=0.28, metal=0.85, coat=0.6),
            L.simple("drone_dark", (0.010, 0.011, 0.012), rough=0.35, metal=0.5, coat=0.5),
            L.emitter("drone_ring", (0.72, 0.88, 1.0), 14.0),
            L.emitter("drone_iris", (1.0, 0.10, 0.02), 26.0),
            L.emitter("drone_red", (1.0, 0.03, 0.01), 40.0))
    S.clear()
    for i in range(len(DRONES)):
        root, parts, rotors = body(col, i, mats)
        light = bpy.data.lights.new(f"drone_search_{i}", "SPOT")
        light.color = (0.82, 0.92, 1.0)
        light.spot_size = math.radians(30)
        light.spot_blend = 0.45
        light.shadow_soft_size = 0.06
        light.energy = 1500.0
        lo = L.new_obj(f"drone_search_{i}", light, col)
        cone, cmat = build_eye.beam_cone(col, f"drone_beam_{i}", (0.80, 0.90, 1.0))
        under = bpy.data.lights.new(f"drone_glow_{i}", "POINT")
        under.color = (0.60, 0.80, 1.0)
        under.energy = 45.0
        under.shadow_soft_size = 0.25
        uo = L.new_obj(f"drone_glow_{i}", under, col, parent=root, loc=(0, 0, -0.55))
        S.append(dict(root=root, parts=parts + [lo, cone, uo], rotors=rotors, light=lo, cone=cone, cmat=cmat))


def animate(frames):
    import walk
    for i, d in enumerate(S):
        end = DRONES[i][-1][0]
        for f in frames:
            t = C.time_of(f)
            p = path(i, t)
            v = (path(i, t + 0.05) - path(i, t - 0.05)) / 0.1
            a = (path(i, t + 0.12) - 2 * p + path(i, t - 0.12)) / 0.0144
            # hover jitter: a heavy machine holding itself up in wind
            p = p + V((math.sin(t * 9.1 + i * 2.0) * 0.035, 0.0, math.sin(t * 12.7 + i * 4.1) * 0.045))
            yaw = math.atan2(-v.x, v.y) if v.length > 1 else 0.0
            pitch = -min(0.42, math.hypot(v.x, v.y) * 0.022)        # nose down to go forward
            roll = max(-0.6, min(0.6, math.atan2(-a.x, 9.8) * 0.9))
            rot = (Matrix.Rotation(yaw, 3, "Z") @ Matrix.Rotation(pitch, 3, "X") @ Matrix.Rotation(roll, 3, "Y"))
            k = SIZE[i]
            L.key(d["root"], f, loc=p, rot=rot.to_euler("XYZ"), scale=(k, k, k))
            for rotor, spin in d["rotors"]:
                L.key(rotor, f, rot=(0, 0, spin * t * 37.0 + i))
            origin = p + rot @ V((0, 0.17, -0.30))
            sweep = math.sin(t * 5.0 + i * 2.2)
            target = V((p.x * 0.7 + (-1 if i == 0 else 1 if i == 1 else 0) * 2.4 + 1.6 * sweep,
                        p.y + 4.5 + 1.5 * math.cos(t * 3.7 + i), 0.0))
            r, length = build_eye.aim(d["light"], origin, target)
            L.key(d["light"], f, loc=origin, rot=r)
            radius = math.tan(math.radians(13.5)) * length
            L.key(d["cone"], f, loc=origin, rot=r, scale=(radius, radius, length))
            ahead = L.smoothstep(2.5, 9.0, p.y - walk.pose(t)[0][1])
            far = 1.0 - L.smoothstep(1.85, 2.7, t)       # or three far beams stack into one white pillar
            shown = DRONES[i][0][0] <= t <= end
            L.key_value(L.mat_value(d["cmat"], "beam"), f, 0.17 * ahead * far if shown else 0.0)
            L.key_value(L.mat_value(d["cmat"], "beam_time"), f, t * 3.0 + i)
            for ob in d["parts"]:
                hide = not shown or (ob in (d["cone"], d["light"]) and far < 0.01)
                ob.hide_render = hide
                ob.hide_viewport = hide
                ob.keyframe_insert("hide_render", frame=f)
                ob.keyframe_insert("hide_viewport", frame=f)
            for ob in (d["root"],):
                ob.hide_viewport = False
