"""Build the whole film set and its animation, then save blend/scene.blend.

    blender -b --factory-startup --python scripts/build_scene.py
"""
import math
import os
import sys
import time
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config as C
import lib as L
import walk
import rendersettings
import build_city
import build_eye
import build_people

V = Vector


def camera():
    col = L.collection("camera")
    cam = bpy.data.cameras.new("eyes")
    cam.lens = 21.5
    cam.sensor_width = 36.0
    cam.clip_start = 0.05
    cam.clip_end = 2500.0
    ob = L.new_obj("camera", cam, col)
    bpy.context.scene.camera = ob
    prev = None
    for f in range(1, C.F_END + 3):
        pos, yaw, pitch, roll = walk.pose(C.time_of(f))
        m = (Matrix.Rotation(math.radians(-yaw), 3, "Z") @ Matrix.Rotation(math.radians(90 + pitch), 3, "X")
             @ Matrix.Rotation(math.radians(-roll), 3, "Z"))
        e = m.to_euler("XYZ", prev) if prev else m.to_euler("XYZ")
        prev = e
        L.key(ob, f, loc=pos, rot=e)
    return ob


def lights():
    col = L.collection("lights")
    sun = bpy.data.lights.new("dying_day", "SUN")
    sun.color = (0.60, 0.80, 0.92)
    sun.energy = 2.2
    sun.angle = math.radians(12)
    so = L.new_obj("dying_day", sun, col)
    so.rotation_euler = V((-0.12, -1.0, -0.52)).to_track_quat("-Z", "Y").to_euler()

    def area(name, loc, size_x, size_y, energy, color, target=None):
        a = bpy.data.lights.new(name, "AREA")
        a.shape = "RECTANGLE"
        a.size, a.size_y = size_x, size_y
        a.energy = energy
        a.color = color
        o = L.new_obj(name, a, col, loc=loc)
        if target:
            o.rotation_euler = (V(target) - V(loc)).to_track_quat("-Z", "Y").to_euler()
        o.visible_camera = False
        o.visible_glossy = False
        return o

    # sky spilling down into the trench
    area("trench_fill_near", (0, 14, 30), 9, 40, 6200, (0.55, 0.74, 0.88))
    area("trench_fill_far", (0, 62, 60), 18, 60, 22000, (0.55, 0.74, 0.88))
    # cold wash up the tower walls so the architecture reads
    for s in (-1, 1):
        area(f"wall_wash_{s}", (s * 1.0, 46, 26), 3, 30, 5200, (0.50, 0.70, 0.85), target=(s * 24, 56, 38))
        area(f"near_wash_{s}", (-s * 4.0, 6, 17), 2, 16, 1900, (0.52, 0.72, 0.88), target=(s * 10.5, 16, 12))
        area(f"low_bounce_{s}", (s * 1.2, 13, 5.6), 0.7, 24, 230, (0.66, 0.80, 0.92), target=(s * 5.0, 13, 1.0))
        area(f"rim_{s}", (s * 7.0, 15, 4.2), 0.3, 22, 150, (0.70, 0.86, 1.0), target=(s * 3.0, 15, 1.1))
        area(f"deck_glow_{s}", (s * 7.6, 18, 9.0), 0.4, 34, 110, (0.55, 0.75, 0.90), target=(s * 14.0, 18, 16.0))
        area(f"far_bounce_{s}", (s * 1.2, 52, 7.5), 1.2, 44, 620, (0.66, 0.80, 0.92), target=(s * 5.0, 52, 1.0))
    # sheen: long strips that only the raincoats can see, so the wet plastic glistens
    # without putting rectangles in the mirror-flat water
    people = bpy.data.collections["people"]
    for s in (-1, 1):
        for i, (y, length, e) in enumerate(((12.0, 20.0, 520.0), (36.0, 24.0, 800.0))):
            strip = area(f"sheen_{s}_{i}", (s * 1.5, y, 4.4), 0.12, length, e, (0.74, 0.88, 1.0), target=(s * 4.4, y, 1.2))
            strip.visible_glossy = True
            strip.light_linking.receiver_collection = people
            back = area(f"sheen_back_{s}_{i}", (s * 7.0, y + 6.0, 2.9), 0.08, length, e * 0.55, (0.80, 0.90, 1.0), target=(s * 4.2, y + 4.0, 1.4))
            back.visible_glossy = True
            back.light_linking.receiver_collection = people
    # sodium pockets for warmth against the teal
    for (x, y, z, e) in ((-6.7, 6.5, 2.6, 28), (6.7, 24.0, 2.7, 40), (-6.7, 37.0, 2.7, 45), (6.7, 55.0, 2.7, 55), (-6.5, 72.0, 2.7, 60)):
        p = bpy.data.lights.new("sodium", "POINT")
        p.color = (1.0, 0.47, 0.13)
        p.energy = e
        p.shadow_soft_size = 0.12
        L.new_obj("sodium", p, col, loc=(x, y, z))


def power_cut(frames):
    """At the blackout the whole street loses power; the eye's light brings it back."""
    keys = [(0.0, 1.0), (C.BLACKOUT - 0.16, 1.0), (C.BLACKOUT - 0.12, 0.45), (C.BLACKOUT - 0.08, 0.95), (C.BLACKOUT - 0.02, 0.9),
            (C.BLACKOUT + 0.05, 0.20), (C.LIDS_OPEN, 0.20), (C.LIDS_WIDE, 0.42), (C.SLAM - 0.04, 0.50), (C.SLAM, 1.20),
            (C.SLAM + 0.5, 1.0), (30.0, 1.0)]

    def level(t):
        for (t0, a), (t1, b) in zip(keys, keys[1:]):
            if t0 <= t <= t1:
                return a + (b - a) * (t - t0) / (t1 - t0)
        return 1.0

    def lamp_level(t):
        # street lamps and tubes stay completely dark until the searchlight slams on
        if C.BLACKOUT + 0.05 <= t < C.SLAM - 0.01:
            return 0.0
        return max(0.0, (level(t) - 0.2) / 0.8)

    fills = list(bpy.data.collections["lights"].objects)
    lamps = [ob for ob in bpy.data.objects if ob.type == "LIGHT" and ob.name.startswith("lamp_light")]
    for ob in fills + lamps:
        light = ob.data
        base = light.energy
        for f in frames:
            k = level(C.time_of(f))
            if ob in lamps:
                k = lamp_level(C.time_of(f))
            light.energy = base * k
            light.keyframe_insert("energy", frame=f)
    for name in ("tube_cold", "tube_sodium"):
        value = L.mat_value(build_city.M[name], "strength")
        base = value.default_value
        for f in frames:
            L.key_value(value, f, base * lamp_level(C.time_of(f)))


def story_screens(frames):
    """Every screen reads EYES DOWN, dies at the blackout, and returns as the alarm."""
    water = build_city.M["water"]
    wt = L.mat_value(water, "water_time")
    for f in frames:
        t = C.time_of(f)
        on, alert = 1.0, 0.0
        if t >= C.BLACKOUT:
            on = 0.0
        elif t > C.BLACKOUT - 0.14:
            on = 0.2 if (f % 2) else 1.0
        if t >= C.SLAM + 0.08:
            alert = 1.0
            beat = (t - C.SLAM - 0.08) % 0.46
            on = 1.45 if beat < 0.30 else 0.12
        if 2.02 < t < 2.12 or 5.55 < t < 5.62 or 5.74 < t < 5.78:
            on *= 0.25
        for mat in build_city.SIGNS:
            L.key_value(L.mat_value(mat, "on"), f, on)
            L.key_value(L.mat_value(mat, "alert"), f, alert)
        L.key_value(wt, f, C.world_time(t))


def main():
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.fps = C.FPS
    sc.frame_start = 1
    sc.frame_end = C.F_END
    rendersettings.apply()
    frames = range(C.F0 - 3, C.F_END + 2)
    for name, fn in (("city", build_city.build), ("eye", build_eye.build), ("people", build_people.build),
                     ("camera", camera), ("lights", lights)):
        t = time.time()
        fn()
        print(f"[build] {name:8s} {time.time() - t:6.1f}s", flush=True)
    extras = []
    for modname in ("build_ship", "build_drones", "build_props", "sim_cloth", "sim_rain", "sim_smoke"):
        if (Path(__file__).parent / f"{modname}.py").exists() and modname not in os.environ.get("SKIP", ""):
            mod = __import__(modname)
            t = time.time()
            mod.build()
            extras.append(mod)
            print(f"[build] {modname:8s} {time.time() - t:6.1f}s", flush=True)
    t = time.time()
    build_eye.animate(frames)
    build_people.animate(frames)
    story_screens(frames)
    power_cut(frames)
    for mod in extras:
        if hasattr(mod, "animate"):
            mod.animate(frames)
    print(f"[build] animate  {time.time() - t:6.1f}s", flush=True)
    sc.frame_set(C.F0)
    C.BLEND.mkdir(exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(C.BLEND / "scene.blend"))
    n_obj = len(bpy.data.objects)
    print(f"[build] saved blend/scene.blend with {n_obj} objects in {time.time() - t0:.1f}s", flush=True)


main()
