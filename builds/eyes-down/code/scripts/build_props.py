"""Propaganda leaflets dumped by the gunship: Bullet rigid bodies in turbulence.

They tumble down, some settle on the water, and the rest are still in the air when time
stops. The bake records every transform and replays it on the world's clock.

Bake:  blender -b --factory-startup --python scripts/build_props.py
"""
import math
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Euler, Quaternion, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config as C
import walk

V = Vector
N = 190
W, H, T = 0.17, 0.27, 0.004
CACHE = C.CACHE / "leaflets.npz"
START = C.F0 - 3
END = C.F_END + 2


def bake():
    import build_ship
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.fps = C.FPS
    sc.frame_start, sc.frame_end = 1, END
    rng = np.random.default_rng(99)

    me = bpy.data.meshes.new("leaf")
    hx, hy, hz = W / 2, H / 2, T / 2
    verts = [(-hx, -hy, -hz), (hx, -hy, -hz), (hx, hy, -hz), (-hx, hy, -hz),
             (-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz)]
    faces = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    me.from_pydata(verts, [], faces)

    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 20, -0.25))
    floor = bpy.context.object
    floor.scale = (30, 90, 0.5)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)

    leaves, release = [], []
    for i in range(N):
        ob = bpy.data.objects.new(f"leaf_{i}", me)
        sc.collection.objects.link(ob)
        leaves.append(ob)
    bpy.ops.rigidbody.world_add()
    rbw = sc.rigidbody_world
    rbw.substeps_per_frame = 12
    rbw.solver_iterations = 12
    rbw.point_cache.frame_start, rbw.point_cache.frame_end = 1, END

    bpy.context.view_layer.objects.active = floor
    floor.select_set(True)
    bpy.ops.rigidbody.object_add(type="PASSIVE")
    floor.rigid_body.collision_shape = "BOX"
    floor.rigid_body.friction = 0.9
    floor.rigid_body.restitution = 0.0
    floor.select_set(False)

    for i, ob in enumerate(leaves):
        bpy.context.view_layer.objects.active = ob
        ob.select_set(True)
        bpy.ops.rigidbody.object_add(type="ACTIVE")
        ob.select_set(False)
        rb = ob.rigid_body
        rb.mass = 0.02
        rb.collision_shape = "BOX"
        rb.use_margin = True
        rb.collision_margin = 0.002
        # air: heavy damping gives a paper-like terminal speed of roughly 1 to 2.5 m/s
        rb.linear_damping = float(rng.uniform(0.9945, 0.99985))
        rb.angular_damping = float(rng.uniform(0.25, 0.65))
        rb.restitution = 0.0
        rb.friction = 0.9

        t_rel = C.SHIP_OVERHEAD - 0.45 + float(rng.uniform(0.0, 1.35))
        f_rel = C.frame_of(t_rel)
        ship = np.array(build_ship.path(t_rel))
        start = ship + np.array([rng.uniform(-2.6, 2.6), rng.uniform(-2.0, 2.0), rng.uniform(-2.7, -1.1)])
        vel = np.array([rng.normal(0, 3.6), rng.uniform(-1.0, 7.5), rng.uniform(-4.6, 0.8)])
        base = np.array([rng.uniform(0, 6.28), rng.uniform(0, 6.28), rng.uniform(0, 6.28)])
        spin = rng.normal(0, 7.0, 3)
        rb.kinematic = True
        rb.keyframe_insert("kinematic", frame=1)
        ob.location = (i * 0.5 - 50, -60, 3)
        ob.keyframe_insert("location", frame=1)
        ob.keyframe_insert("location", frame=f_rel - 4)
        for k in (-3, -2, -1, 0, 1):
            ob.location = tuple(start + vel * (k / C.FPS))
            ob.rotation_euler = tuple(base + spin * (k / C.FPS))
            ob.keyframe_insert("location", frame=f_rel + k)
            ob.keyframe_insert("rotation_euler", frame=f_rel + k)
        rb.kinematic = True
        rb.keyframe_insert("kinematic", frame=f_rel)
        rb.kinematic = False
        rb.keyframe_insert("kinematic", frame=f_rel + 1)
        release.append(f_rel)

    bpy.ops.object.effector_add(type="TURBULENCE", location=(0, 15, 5))
    turb = bpy.context.object
    turb.field.strength = 0.55
    turb.field.size = 1.1
    turb.field.flow = 0.0
    turb.field.noise = 1.0

    raw = np.zeros((END, N, 7), np.float32)
    t0 = time.time()
    for f in range(1, END + 1):
        sc.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        for i, ob in enumerate(leaves):
            m = ob.evaluated_get(dg).matrix_world
            loc, q = m.to_translation(), m.to_quaternion()
            raw[f - 1, i] = (*loc, q.w, q.x, q.y, q.z)
        if f % 100 == 0:
            print(f"[leaflets] frame {f} {time.time() - t0:.0f}s", flush=True)

    # keep quaternions on one hemisphere so interpolation takes the short way
    for f in range(1, END):
        flip = np.sum(raw[f, :, 3:] * raw[f - 1, :, 3:], axis=1) < 0
        raw[f, flip, 3:] *= -1
    out = np.zeros((END - START + 1, N, 7), np.float32)
    visible = np.zeros((END - START + 1, N), bool)
    for n, frame in enumerate(range(START, END + 1)):
        src = min(END - 1.001, max(0.0, C.F0 + C.world_time(C.time_of(frame)) * C.FPS - 1))
        a = int(src)
        w = src - a
        out[n] = raw[a] * (1 - w) + raw[a + 1] * w
        for i in range(N):
            visible[n, i] = (a + 1) >= release[i] - 1
    out[:, :, 3:] /= np.linalg.norm(out[:, :, 3:], axis=2, keepdims=True)
    # no leaflet may slap the lens, or cover the eye while you are staring at it
    dropped = 0
    for i in range(N):
        for n, frame in enumerate(range(START, END + 1)):
            if not visible[n, i]:
                continue
            t = C.time_of(frame)
            (cx, cy, cz), yaw, pitch, _ = walk.pose(t)
            rel = out[n, i, :3] - np.array([cx, cy, cz])
            dist = float(np.linalg.norm(rel))
            ya, pa = math.radians(yaw), math.radians(pitch)
            fwd = np.array([math.sin(ya) * math.cos(pa), math.cos(ya) * math.cos(pa), math.sin(pa)])
            cosang = float(rel @ fwd) / (dist + 1e-6)
            staring = 10.9 < t < 12.4 or 9.4 < t < 10.7
            if dist < 0.85 or (staring and dist < 3.2 and cosang > math.cos(math.radians(24))):
                visible[:, i] = False
                dropped += 1
                break
    print(f"[leaflets] removed {dropped} that crossed the lens")
    C.CACHE.mkdir(exist_ok=True)
    np.savez_compressed(CACHE, xf=out, visible=visible)
    for t in (6.0, 8.0, 10.0, 11.5, 13.5, 14.9):
        n = C.frame_of(t) - START
        p = out[n, visible[n], :3]
        cam = np.array(walk.pose(t)[0])
        d = np.linalg.norm(p - cam, axis=1)
        print(f"[leaflets] t={t:4.1f} airborne={int((p[:, 2] > 0.15).sum()):3d} on water={int((p[:, 2] <= 0.15).sum()):3d} "
              f"median height={np.median(p[:, 2]):5.2f} y range {p[:, 1].min():5.1f}..{p[:, 1].max():5.1f} nearest to camera {d.min():.2f}m")
    print(f"[leaflets] finite={np.isfinite(out).all()} baked in {time.time() - t0:.0f}s")


STATE = {}


def build():
    import lib as L
    import sim_cloth
    if not CACHE.exists():
        raise FileNotFoundError(f"{CACHE} missing: bake with blender -b --factory-startup --python scripts/build_props.py")
    col = L.collection("leaflets")
    mat = sim_cloth.cloth_material("leaflet_paper", "banner_eye.png", 0.40, (0.90, 0.85, 0.82), 0.075, 0.30)
    me = bpy.data.meshes.new("leaflet")
    hx, hy = W / 2, H / 2
    nx, ny = 3, 4
    verts, faces, uvs = [], [], []
    for j in range(ny + 1):
        for i in range(nx + 1):
            u, v = i / nx, j / ny
            # paper curls a little
            verts.append((-hx + W * u, -hy + H * v, 0.016 * math.sin(v * 3.1) - 0.012 * (u - 0.5) ** 2 * 4))
            uvs.append((u, v))
    for j in range(ny):
        for i in range(nx):
            a = j * (nx + 1) + i
            faces.append((a, a + 1, a + nx + 2, a + nx + 1))
    me.from_pydata(verts, [], faces)
    layer = me.uv_layers.new(name="UVMap")
    li = 0
    for poly in me.polygons:
        poly.use_smooth = True
        for vi in poly.vertices:
            layer.data[li].uv = uvs[vi]
            li += 1
    me.materials.append(mat)
    objs = []
    for i in range(N):
        ob = L.new_obj(f"leaflet_{i}", me, col)
        ob.rotation_mode = "QUATERNION"
        objs.append(ob)
    STATE["objs"] = objs


def animate(frames):
    data = np.load(CACHE)
    xf, visible = data["xf"], data["visible"]
    for i, ob in enumerate(STATE["objs"]):
        was = None
        for f in frames:
            n = int(np.clip(f - START, 0, len(xf) - 1))
            ob.location = tuple(float(v) for v in xf[n, i, :3])
            ob.rotation_quaternion = tuple(float(v) for v in xf[n, i, 3:])
            ob.keyframe_insert("location", frame=f)
            ob.keyframe_insert("rotation_quaternion", frame=f)
            hidden = not bool(visible[n, i])
            if hidden != was:
                ob.hide_render = hidden
                ob.hide_viewport = hidden
                ob.keyframe_insert("hide_render", frame=f)
                ob.keyframe_insert("hide_viewport", frame=f)
                was = hidden


if __name__ == "__main__":
    bake()
