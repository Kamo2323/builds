"""Per-frame state of the film. Film frame f (0..899) is Blender frame f+1."""
from __future__ import annotations

import math

import bpy
import numpy as np
from mathutils import Quaternion

import config as C
import mats

_cache = {}
MODULES = ("teahouse", "town", "gardens", "life", "future")


def _camera_data():
    if "cam" not in _cache:
        _cache["cam"] = dict(np.load(C.CACHE / "camera.npz"))
    return _cache["cam"]


def _camera(f, bf):
    d = _camera_data()
    cam = bpy.context.scene.camera
    cam.animation_data_clear()
    cam.data.animation_data_clear()
    cam.rotation_mode = "QUATERNION"
    n = len(d["times"])
    i0 = f * 4
    q0 = d["quat"][i0 % n]
    for k in (-4, -2, -1, 0, 1, 2, 4):
        i = (i0 + k) % n
        q = d["quat"][i]
        if np.dot(q, q0) < 0:
            q = -q
        cam.location = d["pos"][i]
        cam.rotation_quaternion = Quaternion([float(v) for v in q])
        cam.data.lens = float(d["lens"][i])
        fr = bf + k / 4
        cam.keyframe_insert("location", frame=fr)
        cam.keyframe_insert("rotation_quaternion", frame=fr)
        cam.data.keyframe_insert("lens", frame=fr)


def inside_tea(t):
    return C.smooth(13.2, 13.8, t) * (1 - C.smooth(16.5, 17.1, t))


def _dof(t):
    """Shallow focus only where something small and near is the subject."""
    cam = bpy.context.scene.camera
    d = _camera_data()
    p = d["pos"][int(round(t * C.FPS * 4)) % len(d["times"])]
    tea = C.smooth(14.3, 15.0, t) * (1 - C.smooth(15.9, 16.4, t))
    bloom = C.smooth(20.6, 21.2, t) * (1 - C.smooth(23.2, 23.8, t))
    crane = C.smooth(24.8, 25.2, t) * (1 - C.smooth(25.9, 26.4, t))
    cam.data.dof.use_dof = max(tea, bloom, crane) > 0.01
    if not cam.data.dof.use_dof:
        return
    if tea > 0.01:
        cam.data.dof.focus_distance = float(np.linalg.norm(np.array([0.55, 171.4, 2.71]) - p))
        cam.data.dof.aperture_fstop = float(4.5 / max(0.02, tea))
    elif bloom > 0.01:
        cam.data.dof.focus_distance = 13.0
        cam.data.dof.aperture_fstop = float(0.75 / max(0.05, bloom))
    else:
        cam.data.dof.focus_distance = 9.6
        cam.data.dof.aperture_fstop = float(2.4 / max(0.05, crane))
    cam.data.dof.aperture_blades = 9


def meta(f):
    t = f / C.FPS
    ins = inside_tea(t)
    crown = C.smooth(20.4, 21.2, t) * (1 - C.smooth(23.4, 24.0, t))
    dive = C.smooth(3.0, 4.2, t) * (1 - C.smooth(6.0, 7.0, t))
    return {"t": t, "night": 0.0, "haze": 1.0 - 0.93 * ins, "ev": 0.24 * ins + 0.22 * crown + 0.92 * dive, "sat": 1.09,
            "curve": 0.42 - 0.28 * dive, "warm": 0.13 * dive}   # the dive looks down on blue roofs: lift and warm it


def water_clock(t):
    """A clock for the ripples that comes back to where it began. It turns round at the seam and in the tea house,
    where no water can be read, and runs at an even rate everywhere else."""
    return 15.0 / math.pi * math.asin(0.996 * math.cos(2 * math.pi * t / C.DUR))


def apply(f):
    t = f / C.FPS
    bf = f + 1
    sc = bpy.context.scene
    if bpy.context.preferences.edit.keyframe_new_interpolation_type != "LINEAR":
        bpy.context.preferences.edit.keyframe_new_interpolation_type = "LINEAR"
    _camera(f, bf)
    _dof(t)
    # a short shutter keeps the canal crisp
    canal = C.smooth(5.6, 6.6, t) * (1 - C.smooth(12.8, 13.6, t))
    climb = C.smooth(19.6, 20.6, t) * (1 - C.smooth(23.6, 24.4, t))
    sc.render.motion_blur_shutter = 0.26 - 0.11 * canal - 0.10 * climb - 0.06 * C.smooth(20.6, 21.2, t) * (1 - C.smooth(23.2, 23.8, t)) - 0.14 * C.smooth(24.0, 24.6, t) * (1 - C.smooth(26.8, 27.6, t)) - 0.13 * C.smooth(3.4, 4.2, t) * (1 - C.smooth(6.0, 6.8, t))
    mats.set_water_time(water_clock(t))
    mats.set_fx_time(t)
    for name in MODULES:
        mod = _cache.get(name)
        if mod is None:
            mod = __import__(name)
            _cache[name] = mod
        mod.apply(t, bf)
    sc.frame_set(bf)
