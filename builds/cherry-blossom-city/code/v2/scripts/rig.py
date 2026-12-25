"""Cycles settings shared by look tests, preview and final, plus the camera."""
from __future__ import annotations

import math
import os
import sys

import bpy

import config as C


def settings(res=(1920, 1080), samples=96, noise=0.02, denoiser="OPENIMAGEDENOISE", motion_blur=True, shutter=0.42,
             volumes=True):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    # FALL_DEVICE can name CUDA or CPU on a machine without OptiX. A Mac uses Metal.
    kind = os.environ.get("FALL_DEVICE") or ("METAL" if sys.platform == "darwin" else "OPTIX")
    prefs.compute_device_type = "NONE" if kind == "CPU" else kind
    prefs.get_devices()
    for d in prefs.devices:
        d.use = d.type == kind
    names = [d.name for d in prefs.devices if d.use]
    if kind != "CPU" and not names:          # Cycles would fall back to the processor and take days, so stop here
        raise RuntimeError(f"no {kind} device found. On a machine without OptiX set FALL_DEVICE=CUDA")
    print("DEVICE", kind, names, flush=True)
    cy = sc.cycles
    cy.device = "CPU" if kind == "CPU" else "GPU"
    cy.samples = samples
    cy.use_adaptive_sampling = True
    cy.adaptive_threshold = noise
    cy.adaptive_min_samples = 12
    cy.use_denoising = True
    cy.denoiser = denoiser
    cy.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    cy.denoising_prefilter = "ACCURATE" if denoiser == "OPENIMAGEDENOISE" else "FAST"
    try:
        cy.denoising_use_gpu = True
    except Exception:
        pass
    cy.use_light_tree = True
    cy.max_bounces = 6
    cy.diffuse_bounces = 3
    cy.glossy_bounces = 4
    cy.transmission_bounces = 6
    cy.transparent_max_bounces = 64
    cy.volume_bounces = 1
    cy.caustics_reflective = False
    cy.caustics_refractive = False
    cy.blur_glossy = 0.6
    cy.sample_clamp_indirect = 8.0
    if hasattr(cy, "volume_biased"):
        cy.volume_biased = True          # ray-marched volumes: smooth steam at low sample counts
    cy.volume_step_rate = 0.5
    cy.volume_max_steps = 256
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.fps = C.FPS
    sc.render.use_motion_blur = motion_blur
    sc.render.motion_blur_shutter = shutter
    sc.render.use_persistent_data = True
    sc.render.film_transparent = False
    cy.filter_width = 1.3
    sc.view_settings.view_transform = "Standard"
    vl = bpy.context.view_layer
    vl.use_pass_mist = True
    vl.use_pass_z = True               # first solid surface; see-through cards do not count
    vl.use_pass_emit = True
    vl.use_pass_environment = True
    im = sc.render.image_settings
    im.media_type = "MULTI_LAYER_IMAGE" if hasattr(im, "media_type") else im.media_type
    im.file_format = "OPEN_EXR_MULTILAYER"
    im.color_depth = "16"
    im.exr_codec = "DWAA"
    return sc


def camera():
    cam = bpy.data.cameras.new("cam")
    cam.sensor_width = 36.0
    cam.clip_start = 0.05
    cam.clip_end = 60000.0
    ob = bpy.data.objects.new("cam", cam)
    bpy.context.scene.collection.objects.link(ob)
    ob.rotation_mode = "QUATERNION"
    bpy.context.scene.camera = ob
    return ob


def write_meta(path, cam, frame, extra=None):
    """Camera and time of day beside each EXR, so the post step can rebuild view rays."""
    import json
    R = cam.rotation_quaternion.to_matrix()
    meta = {"frame": int(frame), "pos": [float(v) for v in cam.location], "lens": float(cam.data.lens),
            "R": [[float(R[i][j]) for j in range(3)] for i in range(3)], "night": 0.0}
    meta.update(extra or {})
    path.write_text(json.dumps(meta))


def aim(cam, pos, target, lens=24.0, roll=0.0):
    from mathutils import Quaternion, Vector
    f = (Vector(target) - Vector(pos)).normalized()
    q = f.to_track_quat("-Z", "Y")
    if roll:
        q = Quaternion(f, math.radians(roll)) @ q
    cam.location = pos
    cam.rotation_quaternion = q
    cam.data.lens = lens
