"""Steam from three street grates: Mantaflow gas simulation, re-timed onto the world's clock.

Mantaflow bakes every frame. Then each film frame's density grid is written out again by
sampling the bake at world time, so the steam stops mid-billow when the rain does.

Bake:  blender -b --factory-startup --python scripts/sim_smoke.py
"""
import math
import os
import shutil
import sys
import time
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config as C

VENTS = [(-2.55, 9.4), (2.60, 17.0), (-2.40, 27.5)]
SIZE = (2.6, 2.6, 4.4)
RES = 112
OUT = C.CACHE / "steam"


def raw_dir(i):
    return C.CACHE / f"smoke_raw_{i}"


def domain_min(i):
    x, y = VENTS[i]
    return (x - SIZE[0] / 2, y - SIZE[1] / 2, 0.0)


def bake_vent(i):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.fps = C.FPS
    sc.frame_start, sc.frame_end = 1, C.F_END
    x, y = VENTS[i]
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, SIZE[2] / 2))
    dom = bpy.context.object
    dom.scale = SIZE
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    m = dom.modifiers.new("fluid", "FLUID")
    m.fluid_type = "DOMAIN"
    d = m.domain_settings
    d.domain_type = "GAS"
    d.resolution_max = RES
    d.alpha = 0.9
    d.beta = 2.6
    d.vorticity = 0.16
    d.use_dissolve_smoke = True
    d.dissolve_speed = 80
    d.use_dissolve_smoke_log = True
    d.cache_type = "ALL"
    d.cache_directory = str(raw_dir(i))
    d.cache_frame_start, d.cache_frame_end = 1, C.F_END

    rng = np.random.default_rng(40 + i)
    for k in range(3):
        px, py = x + (k - 1) * 0.22 + rng.uniform(-0.05, 0.05), y + rng.uniform(-0.16, 0.16)
        bpy.ops.mesh.primitive_ico_sphere_add(radius=0.10, location=(px, py, 0.16))
        fl = bpy.context.object
        fm = fl.modifiers.new("fluid", "FLUID")
        fm.fluid_type = "FLOW"
        fs = fm.flow_settings
        fs.flow_type = "SMOKE"
        fs.flow_behavior = "INFLOW"
        fs.use_initial_velocity = True
        fs.velocity_coord = (rng.uniform(-0.1, 0.1), rng.uniform(-0.1, 0.1), rng.uniform(1.7, 2.4))
        fs.temperature = 1.0
        # puffs: the grate breathes
        for f in range(1, C.F_END + 1, 9):
            fs.density = float(max(0.0, rng.normal(0.70, 0.45)))
            fs.keyframe_insert("density", frame=f)

    def wind(direction):
        bpy.ops.object.effector_add(type="WIND", location=(x, y, 1.5))
        ob = bpy.context.object
        from mathutils import Vector
        ob.rotation_euler = Vector(direction).normalized().to_track_quat("Z", "Y").to_euler()
        ob.field.noise = 2.0
        ob.field.flow = 0.0
        return ob

    ambient = wind((0.45, -1.0, 0.0))
    gust = wind((-x, 0.7, -0.55))
    for f in range(1, C.F_END + 1, 2):
        t = C.time_of(f)
        ambient.field.strength = 0.16 + 0.12 * math.sin(2 * math.pi * 0.31 * t + i * 2.0)
        ambient.field.keyframe_insert("strength", frame=f)
        arrive = C.SHIP_OVERHEAD + 0.15 + (VENTS[i][1] - 9.4) * 0.045
        gust.field.strength = 6.0 * math.exp(-((t - arrive) / 0.55) ** 2)
        gust.field.keyframe_insert("strength", frame=f)

    bpy.context.view_layer.objects.active = dom
    t0 = time.time()
    bpy.ops.fluid.bake_all()
    print(f"[steam] vent {i} baked {C.F_END} frames in {time.time() - t0:.0f}s", flush=True)


def read_density(openvdb, i, frame, shape):
    grid = openvdb.read(str(raw_dir(i) / "data" / f"fluid_data_{frame:04d}.vdb"), "density")
    arr = np.zeros(shape, np.float32)
    grid.copyToArray(arr, ijk=(0, 0, 0))
    return arr


def retime(i):
    import openvdb
    OUT.mkdir(parents=True, exist_ok=True)
    voxel = max(SIZE) / RES
    shape = tuple(int(round(s / voxel)) for s in SIZE)
    lo = domain_min(i)
    cache = {}

    def get(frame):
        if frame not in cache:
            cache[frame] = read_density(openvdb, i, frame, shape)
            while len(cache) > 4:
                cache.pop(next(iter(cache)))
        return cache[frame]

    last_src, last_path = None, None
    peak = 0.0
    for frame in range(C.F0, C.F_END + 1):
        src = min(C.F_END - 0.001, C.F0 + C.world_time(C.time_of(frame)) * C.FPS)
        path = OUT / f"vent{i}_{frame:04d}.vdb"
        if last_src is not None and abs(src - last_src) < 0.04:
            shutil.copyfile(last_path, path)
            continue
        a = int(src)
        w = src - a
        arr = get(a) * (1 - w) + get(a + 1) * w
        peak = max(peak, float(arr.max()))
        grid = openvdb.FloatGrid()
        grid.copyFromArray(arr, tolerance=0.004)
        grid.name = "density"
        grid.saveFloatAsHalf = True
        grid.transform = openvdb.createLinearTransform(matrix=[[voxel, 0, 0, 0], [0, voxel, 0, 0], [0, 0, voxel, 0],
                                                               [lo[0], lo[1], lo[2], 1]])
        openvdb.write(str(path), grids=[grid])
        last_src, last_path = src, path
    size = sum(f.stat().st_size for f in OUT.glob(f"vent{i}_*.vdb")) / 1e6
    print(f"[steam] vent {i} retimed {C.N_FRAMES} frames, peak density {peak:.2f}, {size:.0f} MB", flush=True)


def bake():
    only = [int(a) for a in sys.argv[sys.argv.index("--") + 1:]] if "--" in sys.argv else range(len(VENTS))
    for i in only:
        bake_vent(i)
        retime(i)
        shutil.rmtree(raw_dir(i), ignore_errors=True)     # large, and fully reproducible


MATS = {}


def steam_material():
    import lib as L
    mat, N, finish = L.material("steam", haze=False)
    attr = N.add("ShaderNodeAttribute")
    attr.attribute_name = "density"
    amount = N.value("amount", 1.0)
    dens = N.math("MULTIPLY", N.math("POWER", attr.outputs["Fac"], 1.25), amount)
    scatter = N.add("ShaderNodeVolumeScatter")
    scatter.inputs["Color"].default_value = (0.80, 0.86, 0.90, 1)
    scatter.inputs["Anisotropy"].default_value = 0.35
    N.link(N.math("MULTIPLY", dens, 2.6), scatter.inputs["Density"])
    glow = N.add("ShaderNodeEmission")
    glow.inputs["Color"].default_value = (0.42, 0.55, 0.64, 1)
    N.link(N.math("MULTIPLY", dens, 0.17), glow.inputs["Strength"])
    add = N.add("ShaderNodeAddShader")
    N.link(scatter.outputs[0], add.inputs[0])
    N.link(glow.outputs[0], add.inputs[1])
    mat.cycles.emission_sampling = "NONE"
    MATS["steam"] = mat
    return finish(None, volume=add.outputs[0])


def animate(frames):
    """Thin the plume once the searchlight is on, or the nearest vent glows like cotton wool."""
    import lib as L
    for f in frames:
        t = C.time_of(f)
        k = 1.0 - 0.55 * L.smoothstep(C.SLAM - 0.05, C.SLAM + 0.3, t)
        L.key_value(L.mat_value(MATS["steam"], "amount"), f, k)


def build():
    import lib as L
    import build_city as city
    col = L.collection("steam")
    mat = steam_material()
    for i, (x, y) in enumerate(VENTS):
        first = OUT / f"vent{i}_{C.F0:04d}.vdb"
        if not first.exists():
            raise FileNotFoundError(f"{first} missing: bake with blender -b --factory-startup --python scripts/sim_smoke.py")
        vol = bpy.data.volumes.new(f"steam_{i}")
        vol.filepath = str(first)
        vol.is_sequence = True
        vol.frame_start = C.F0
        vol.frame_duration = C.N_FRAMES
        vol.frame_offset = C.F0 - 1
        vol.materials.append(mat)
        ob = L.new_obj(f"steam_{i}", vol, col)
        ob.visible_shadow = False
        ob.visible_diffuse = False
        # the grate it comes out of
        m = L.Mesh()
        m.box(x, y, 0.004, 0.95, 0.66, 0.012, city.M["black"])
        for k in range(9):
            m.box(x - 0.40 + k * 0.10, y, 0.022, 0.034, 0.68, 0.026, city.M["iron"])
        for s in (-1, 1):
            m.box(x, y + s * 0.35, 0.022, 0.99, 0.05, 0.034, city.M["iron"])
            m.box(x + s * 0.48, y, 0.022, 0.05, 0.74, 0.034, city.M["iron"])
        m.obj(f"grate_{i}", col)


if __name__ == "__main__":
    bake()
