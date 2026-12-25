"""Shared timing, cameras and small helpers. Owned by the director; specialists import, never edit."""
import math
import os
import random

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FPS = 24
FRAMES = 1188

# shot id: (first frame, last frame, set)
SHOTS = {
    "S01": (1, 144, "street"),
    "S02": (145, 288, "street"),
    "S03": (289, 420, "room"),
    "S04": (421, 588, "vista"),
    "S05": (589, 720, "room"),
    "S06": (721, 888, "room"),
    "S07a": (889, 960, "vista"),
    "S07b": (961, 996, "street"),
    "S08": (997, 1188, "room"),
}

# Story beats in global frames
ROOF_CRACK = 24
ROOF_FAIL = 48
TREMOR_ROOM = 372
WALL_FAIL = 852
LAMP_OUT = 876
PDC_HIT = 984
SUMMIT = (-400.0, 7000.0, 1150.0)

# Camera keys: (frame offset from shot start, position, look-at target, lens mm, roll degrees)
CAMERAS = {
    "S01": [
        (0, (0.14, -1.95, 1.62), (-0.18, 10.0, 3.10), 22, 0.0),
        (40, (0.08, -0.78, 1.50), (-0.38, 10.0, 2.90), 22, 0.0),
        (54, (0.12, -0.80, 1.47), (-0.55, 9.0, 2.75), 22, 0.6),
        (70, (0.30, -1.20, 1.34), (-0.70, 8.0, 2.05), 22, 2.2),
        (96, (0.42, -1.42, 1.33), (-0.50, 8.5, 1.85), 22, 1.2),
        (143, (0.36, -1.25, 1.42), (-0.30, 10.0, 2.25), 22, 0.4),
    ],
    "S02": [
        (0, (0.10, -0.90, 1.50), (-0.25, 10.0, 2.85), 22, 0.0),
        (143, (0.02, 0.70, 1.55), (-0.10, 11.0, 2.55), 23, 0.0),
    ],
    "S03": [
        (0, (1.80, 0.55, 1.55), (0.30, 3.05, 0.62), 26, 0.0),
        (131, (1.55, 1.00, 1.30), (0.22, 3.45, 0.55), 28, 0.0),
    ],
    "S04": [
        (0, (0.0, -6.0, 14.0), (-1.2, 100.0, 27.0), 21, 0.0),
        (167, (1.6, -2.5, 14.8), (-1.6, 100.0, 33.0), 20, 0.0),
    ],
    "S05": [
        (0, (1.62, 0.90, 1.38), (0.30, 3.60, 0.55), 27, 0.0),
        (131, (1.50, 1.30, 1.18), (0.28, 3.95, 0.50), 30, 0.0),
    ],
    "S06": [
        (0, (4.98, 2.10, 1.34), (2.55, 3.62, 0.62), 22, 0.0),
        (120, (4.70, 2.15, 1.13), (2.45, 3.45, 0.70), 23, 0.0),
        (167, (4.76, 2.11, 1.11), (2.50, 3.34, 0.58), 23, 1.5),
    ],
    "S07a": [
        (0, (1.6, -2.5, 14.8), (-6.0, 100.0, 24.0), 24, 0.0),
        (71, (1.4, -4.0, 14.6), (-4.0, 100.0, 26.0), 22, 0.5),
    ],
    "S07b": [
        (0, (0.20, -1.00, 4.10), (-0.10, 12.0, 4.90), 22, 0.0),
        (35, (0.30, -1.55, 3.90), (-0.20, 12.0, 4.70), 22, 2.5),
    ],
    "S08": [
        (0, (1.05, 1.62, 0.95), (0.22, 2.45, 0.55), 40, 0.0),
        (84, (1.45, 1.00, 1.45), (0.25, 3.00, 0.50), 30, 0.0),
        (191, (1.78, 0.48, 1.55), (0.34, 3.20, 0.42), 30, 0.0),
    ],
}


def shot_frames(shot):
    a, b, _ = SHOTS[shot]
    return a, b


def make_camera(scene, shot, shake=True, seed=7):
    """Create the animated camera for a shot and make it the scene camera."""
    import bpy
    from mathutils import Vector, Euler, Quaternion

    a, b = shot_frames(shot)
    keys = CAMERAS[shot]
    cam_data = bpy.data.cameras.new(f"cam_{shot}")
    cam_data.sensor_width = 36.0
    cam = bpy.data.objects.new(f"cam_{shot}", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam

    def lerp_keys(off):
        if off <= keys[0][0]:
            return keys[0][1:]
        for k0, k1 in zip(keys, keys[1:]):
            if k0[0] <= off <= k1[0]:
                t = (off - k0[0]) / max(1, k1[0] - k0[0])
                t = t * t * (3 - 2 * t)
                mix = lambda x, y: x + (y - x) * t
                return (
                    tuple(mix(p, q) for p, q in zip(k0[1], k1[1])),
                    tuple(mix(p, q) for p, q in zip(k0[2], k1[2])),
                    mix(k0[3], k1[3]),
                    mix(k0[4], k1[4]),
                )
        return keys[-1][1:]

    rng = random.Random(seed)
    phases = [(rng.uniform(0, 6.28), rng.uniform(0, 6.28), rng.uniform(0, 6.28)) for _ in range(3)]

    def noise(t, i):
        p = phases[i]
        return (math.sin(t * 7.3 + p[0]) * 0.5 + math.sin(t * 13.1 + p[1]) * 0.3 + math.sin(t * 23.7 + p[2]) * 0.2)

    def quake(frame):
        """Impact shake, 0..1, from the story beats."""
        amp = 0.0
        for start, strength, decay in ((ROOF_CRACK, 0.25, 8.0), (ROOF_FAIL, 0.6, 14.0), (ROOF_FAIL + 16, 1.0, 22.0),
                                       (TREMOR_ROOM, 0.35, 24.0), (WALL_FAIL, 0.9, 20.0), (PDC_HIT, 0.7, 30.0)):
            d = frame - start
            if d >= 0:
                amp += strength * math.exp(-d / decay)
        return min(amp, 1.2)

    for f in range(a, b + 1):
        pos, tgt, lens, roll = lerp_keys(f - a)
        pos = Vector(pos)
        tgt = Vector(tgt)
        q = quake(f) if shake else 0.0
        t = f / FPS
        pos += Vector((noise(t, 0), noise(t, 1), noise(t, 2))) * (0.028 * q)
        direction = tgt - pos
        quat = direction.to_track_quat("-Z", "Y")
        jitter = Euler((noise(t * 1.3, 1) * 0.013 * q, noise(t * 1.1, 2) * 0.011 * q,
                        math.radians(roll) + noise(t * 0.9, 0) * 0.010 * q))
        quat = quat @ jitter.to_quaternion()
        cam.location = pos
        cam.rotation_mode = "QUATERNION"
        cam.rotation_quaternion = quat
        cam.keyframe_insert("location", frame=f)
        cam.keyframe_insert("rotation_quaternion", frame=f)
        cam_data.lens = lens
        cam_data.keyframe_insert("lens", frame=f)
    cam_data.clip_start = 0.05
    cam_data.clip_end = 60000.0
    scene.frame_start, scene.frame_end = a, b
    scene.render.fps = FPS
    scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
    return cam
