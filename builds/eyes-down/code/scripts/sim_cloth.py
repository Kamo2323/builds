"""Cloth: eight propaganda banners and the canopy tarp that gives way. Real Blender cloth with wind.

Bake (once):   blender -b --factory-startup --python scripts/sim_cloth.py
Scene build:   build() recreates the same meshes and plays the baked point caches.
"""
import math
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config as C
import pc2

V = Vector
BAN_W, BAN_H, BAN_TOP, BAN_IN = 1.55, 2.75, 7.95, 4.55
BANNERS = [(-1, 9.2), (1, 7.4), (-1, 21.5), (1, 24.5), (-1, 34.5), (1, 38.0), (-1, 49.5), (1, 55.0)]
CACHE_START = C.F0 - 3
CACHE_END = C.F_END + 2
WALL_Z = 4.12                 # canopy height where it meets the wall
DROP = 0.80                   # how far the near front corner falls when it gives way


def give_amount(t):
    """0..~1.1: the near corner of the canopy letting go, with a bounce."""
    keys = [(0.0, 0.0), (5.75, 0.0), (6.05, 0.10), (C.DUMP_START, 0.13), (C.DUMP_START + 0.20, 1.14),
            (C.DUMP_START + 0.38, 0.90), (C.DUMP_START + 0.56, 1.05), (C.DUMP_START + 0.80, 0.99), (30.0, 1.0)]
    if t <= keys[0][0]:
        return 0.0
    for (t0, a), (t1, b) in zip(keys, keys[1:]):
        if t0 <= t <= t1:
            u = (t - t0) / (t1 - t0)
            u = u * u * (3 - 2 * u)
            return a + (b - a) * u
    return 1.0


def banner_geometry(i):
    side, y = BANNERS[i]
    nx, nz = 18, 32
    x0 = BAN_IN if side > 0 else -(BAN_IN + BAN_W)
    verts, uvs, faces, pins = [], [], [], []
    for j in range(nz + 1):
        v = j / nz
        for k in range(nx + 1):
            u = k / nx
            wave = 0.035 * math.sin(v * 9.0 + i * 1.7 + u * 3.0) * (1 - v)
            verts.append((x0 + u * BAN_W, y + wave, BAN_TOP - BAN_H * (1 - v)))
            uvs.append((u, v))
            if j == nz:
                pins.append(len(verts) - 1)
    for j in range(nz):
        for k in range(nx):
            a = j * (nx + 1) + k
            faces.append((a, a + 1, a + nx + 2, a + nx + 1))
    return verts, faces, uvs, pins, None


def tarp_geometry():
    nu, nv, flap = 46, 28, 5
    y0, y1 = C.CANOPY_Y
    xw, xf = C.WALL_X - 0.04, C.CANOPY_EDGE_X
    verts, uvs, faces, pins, delta = [], [], [], [], []
    for i in range(nu + flap + 1):
        for j in range(nv + 1):
            v = j / nv
            y = y0 + (y1 - y0) * v
            if i <= nu:
                u = i / nu
                x = xw + (xf - xw) * u
                z = WALL_Z + (C.CANOPY_Z - WALL_Z) * u - 0.16 * math.sin(math.pi * u) * math.sin(math.pi * v)
                d = -DROP * (1 - v) * u - 0.20 * math.sin(math.pi * u) * math.sin(math.pi * v)
            else:
                f = (i - nu) / flap
                x = xf - 0.04 * f
                z = C.CANOPY_Z - 0.30 * f * (1.0 + 0.18 * math.sin(v * 31.0))
                d = -DROP * (1 - v)
            verts.append((x, y, z))
            uvs.append((v * 1.6, i / nu * 2.8))
            delta.append((0.0, 0.0, d))
            if i == 0 or i == nu or (j in (0, nv) and i % 9 == 0 and i < nu):
                pins.append(len(verts) - 1)
    w = nv + 1
    for i in range(nu + flap):
        for j in range(nv):
            a = i * w + j
            faces.append((a, a + w, a + w + 1, a + 1))
    return verts, faces, uvs, pins, delta


def make_object(name, geom, col):
    verts, faces, uvs, pins, delta = geom
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    layer = me.uv_layers.new(name="UVMap")
    li = 0
    for poly in me.polygons:
        for vi in poly.vertices:
            layer.data[li].uv = uvs[vi]
            li += 1
    for poly in me.polygons:
        poly.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    return ob, pins, delta


def names():
    return [f"banner_{i}" for i in range(len(BANNERS))] + ["canopy_tarp"]


def geometry(name):
    return tarp_geometry() if name == "canopy_tarp" else banner_geometry(int(name.split("_")[1]))


# ---------------------------------------------------------------------------- bake
def bake():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.fps = C.FPS
    sc.frame_start, sc.frame_end = 1, CACHE_END
    col = sc.collection
    objs = []
    for name in names():
        ob, pins, delta = make_object(name, geometry(name), col)
        vg = ob.vertex_groups.new(name="pin")
        vg.add(pins, 1.0, "REPLACE")
        if delta:
            ob.shape_key_add(name="Basis")
            key = ob.shape_key_add(name="give")
            for i, d in enumerate(delta):
                key.data[i].co = ob.data.vertices[i].co + V(d)
            key.slider_max = 1.3
            for f in range(1, CACHE_END + 1):
                key.value = give_amount(C.time_of(f))
                key.keyframe_insert("value", frame=f)
        mod = ob.modifiers.new("cloth", "CLOTH")
        s = mod.settings
        tarp = name == "canopy_tarp"
        s.quality = 8
        idx = 0 if tarp else int(name.split("_")[1])
        s.mass = 0.35 if tarp else (0.24, 0.31, 0.20, 0.36, 0.27, 0.22, 0.33, 0.25)[idx]
        s.air_damping = 2.2 if tarp else 1.0 + 0.17 * ((idx * 5) % 8)
        s.tension_stiffness = 60 if tarp else 22
        s.compression_stiffness = 40 if tarp else 18
        s.shear_stiffness = 20 if tarp else 6
        s.bending_stiffness = 3.0 if tarp else 0.35
        s.vertex_group_mass = "pin"
        mod.collision_settings.use_collision = False
        mod.collision_settings.use_self_collision = False
        mod.point_cache.frame_start = 1
        mod.point_cache.frame_end = CACHE_END
        objs.append(ob)

    def wind(name, direction, noise):
        bpy.ops.object.effector_add(type="WIND", location=(0, 0, 6))
        ob = bpy.context.object
        ob.name = name
        ob.rotation_euler = V(direction).normalized().to_track_quat("Z", "Y").to_euler()
        ob.field.noise = noise
        ob.field.seed = len(name)
        ob.field.flow = 0.0
        return ob

    ambient = wind("wind_ambient", (0.22, -1.0, 0.05), 2.0)
    cross = wind("wind_cross", (1.0, 0.25, 0.0), 3.0)
    gust = wind("wind_gust", (0.12, 0.55, -0.83), 6.0)
    for f in range(1, CACHE_END + 1):
        t = C.time_of(f)
        a = 125 + 85 * math.sin(2 * math.pi * 0.41 * t + 0.4) + 60 * math.sin(2 * math.pi * 1.07 * t + 2.0)
        c = 75 * math.sin(2 * math.pi * 0.63 * t + 1.1) + 40 * math.sin(2 * math.pi * 1.7 * t)
        d = t - (C.SHIP_OVERHEAD + 0.30)
        g = 2100 * math.exp(-(d / (0.42 if d < 0 else 0.85)) ** 2) * (1.0 + 0.35 * math.sin(2 * math.pi * 5.3 * t))
        for ob, val in ((ambient, max(40.0, a)), (cross, c), (gust, g)):
            ob.field.strength = val
            ob.field.keyframe_insert("strength", frame=f)

    store = {ob.name: [] for ob in objs}
    t0 = time.time()
    for f in range(1, CACHE_END + 1):
        sc.frame_set(f)
        if f >= CACHE_START:
            dg = bpy.context.evaluated_depsgraph_get()
            for ob in objs:
                ev = ob.evaluated_get(dg)
                n = len(ev.data.vertices)
                co = np.empty(n * 3, np.float32)
                ev.data.vertices.foreach_get("co", co)
                store[ob.name].append(co.reshape(n, 3).copy())
        if f % 50 == 0:
            print(f"[cloth] frame {f} {time.time() - t0:.0f}s", flush=True)
    C.CACHE.mkdir(exist_ok=True)
    for ob in objs:
        arr = np.stack(store[ob.name])
        # play the simulation on the world's clock, so the cloth freezes when time does
        warped = np.empty_like(arr)
        for n in range(len(arr)):
            t = C.time_of(CACHE_START + n)
            pos = min(len(arr) - 1.001, max(0.0, C.F0 + C.world_time(t) * C.FPS - CACHE_START))
            i = int(pos)
            warped[n] = arr[i] * (1 - (pos - i)) + arr[i + 1] * (pos - i)
        arr = warped
        pc2.write(C.CACHE / f"cloth_{ob.name}.pc2", arr, CACHE_START)
        rest = np.array(geometry(ob.name)[0], np.float32)
        disp = np.linalg.norm(arr - rest[None], axis=2)
        speed = np.linalg.norm(np.diff(arr, axis=0), axis=2) * C.FPS
        print(f"[cloth] {ob.name:12s} verts={arr.shape[1]} displacement mean={disp.mean():.3f} max={disp.max():.3f} "
              f"speed mean={speed.mean():.3f} max={speed.max():.2f} finite={np.isfinite(arr).all()}", flush=True)


# ---------------------------------------------------------------------------- scene
def cloth_material(name, tex, rough, tint, glow, translucent, scale=1.0):
    import lib as L
    mat, N, finish = L.material(name, haze_amount=0.8)
    uv = N.add("ShaderNodeUVMap")
    vec = N.vmath("SCALE", uv.outputs["UV"], scale=scale)
    t = N.tex(L.image(tex), vec)
    col = N.mix_rgb(1.0, t.outputs["Color"], tint, blend="MULTIPLY")
    noise = N.noise(N.vmath("SCALE", uv.outputs["UV"], scale=7.0), 1.0, 3.0)
    wet_rough = N.map_range(noise, 0.4, 0.62, rough * 0.55, rough * 1.5)
    bmp = N.add("ShaderNodeBump")
    bmp.inputs["Distance"].default_value = 0.012
    bmp.inputs["Strength"].default_value = 0.7
    N.link(noise, bmp.inputs["Height"])
    p = L.principled(N, Base_Color=col, Roughness=wet_rough, Coat_Weight=0.35, Coat_Roughness=0.12,
                     Normal=bmp.outputs["Normal"], Emission_Color=col, Emission_Strength=glow)
    tr = N.add("ShaderNodeBsdfTranslucent")
    N.link(col, tr.inputs["Color"])
    mix = N.add("ShaderNodeMixShader")
    mix.inputs[0].default_value = translucent
    N.link(p.outputs[0], mix.inputs[1])
    N.link(tr.outputs[0], mix.inputs[2])
    return finish(mix.outputs[0])


def build():
    import lib as L
    import build_city as city
    col = L.collection("cloth")
    banner_mat = cloth_material("banner_cloth", "banner_eye.png", 0.42, (0.86, 0.80, 0.78), 0.050, 0.22)
    tarp_mat = cloth_material("tarp_cloth", "tex_tarp.png", 0.22, (0.30, 0.34, 0.33), 0.0, 0.28)
    for name in names():
        cache = C.CACHE / f"cloth_{name}.pc2"
        if not cache.exists():
            raise FileNotFoundError(f"{cache} missing: bake with blender -b --factory-startup --python scripts/sim_cloth.py")
        ob, _, _ = make_object(name, geometry(name), col)
        ob.data.materials.append(tarp_mat if name == "canopy_tarp" else banner_mat)
        pc2.attach(ob, cache, CACHE_START)

    # matte, or the searchlight turns the rail into a glowing tube
    iron = L.simple("canopy_iron", (0.018, 0.020, 0.022), rough=0.66, metal=0.35)
    m = L.Mesh()
    for i, (side, y) in enumerate(BANNERS):
        m.tube([(side * (C.WALL_X - 0.02), y, BAN_TOP + 0.03), (side * (BAN_IN - 0.15), y, BAN_TOP + 0.03)], 0.04, iron, seg=8)
        m.sphere((side * (BAN_IN - 0.18), y, BAN_TOP + 0.03), 0.07, iron, 10, 7)
        m.beam((side * (C.WALL_X - 0.02), y, BAN_TOP + 1.2), (side * (BAN_IN + 0.5), y, BAN_TOP + 0.05), 0.03, iron)
    y0, y1 = C.CANOPY_Y
    xw, xf = C.WALL_X - 0.04, C.CANOPY_EDGE_X
    m.tube([(xw, y0 - 0.1, WALL_Z + 0.02), (xw, y1 + 0.1, WALL_Z + 0.02)], 0.06, iron, seg=8)
    m.tube([(xw, y1 + 0.06, WALL_Z - 0.03), (xf, y1 + 0.06, C.CANOPY_Z - 0.03)], 0.045, iron, seg=8)
    m.beam((xw, y1 + 0.06, WALL_Z + 0.9), (xf + 1.6, y1 + 0.06, C.CANOPY_Z + 0.25), 0.025, iron)
    m.obj("cloth_hardware", col)

    # the near strut and the front rail, which swing down when the canopy gives way
    strut = L.Mesh()
    strut.tube([(0, 0, 0), (xf - xw, 0, C.CANOPY_Z - WALL_Z)], 0.045, iron, seg=8)
    so = strut.obj("canopy_strut", col, loc=(xw, y0 - 0.04, WALL_Z - 0.03))
    rail = L.Mesh()
    rail.tube([(0, 0.06, 0), (0, y0 - y1 - 0.12, 0)], 0.05, iron, seg=8)
    ro = rail.obj("canopy_rail", col, loc=(xf, y1, C.CANOPY_Z + 0.015))
    SWING.update(strut=so, rail=ro)


SWING = {}


def animate(frames):
    y0, y1 = C.CANOPY_Y
    for f in frames:
        g = give_amount(C.time_of(f))
        run = C.WALL_X - 0.04 - C.CANOPY_EDGE_X
        import lib as L
        L.key(SWING["strut"], f, rot=(0, -math.atan2(DROP * g, run), 0))
        L.key(SWING["rail"], f, rot=(math.atan2(DROP * g, y1 - y0), 0, 0))


if __name__ == "__main__":
    bake()
