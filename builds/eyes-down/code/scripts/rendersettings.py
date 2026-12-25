"""Cycles + OptiX settings shared by test and final renders."""
import bpy


def apply(samples=96, noise=0.02, scale=100, motion_blur=True, width=1920, shutter=0.5):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.get_devices()
    for d in prefs.devices:
        d.use = d.type == "OPTIX"
    c = sc.cycles
    c.device = "GPU"
    c.samples = samples
    c.use_adaptive_sampling = True
    c.adaptive_threshold = noise
    c.adaptive_min_samples = min(24, samples)
    c.use_denoising = True
    c.denoiser = "OPENIMAGEDENOISE"
    c.denoising_use_gpu = True
    c.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    c.denoising_prefilter = "ACCURATE"
    c.denoising_quality = "HIGH"
    c.max_bounces = 8
    c.diffuse_bounces = 2
    c.glossy_bounces = 4
    c.transmission_bounces = 4
    c.volume_bounces = 0
    c.transparent_max_bounces = 40
    c.sample_clamp_indirect = 6.0
    c.sample_clamp_direct = 0.0
    c.caustics_reflective = False
    c.caustics_refractive = False
    c.blur_glossy = 0.5
    c.use_light_tree = True
    c.volume_biased = True
    c.volume_step_rate = 1.0
    c.volume_max_steps = 192
    r = sc.render
    r.resolution_x, r.resolution_y = width, width * 9 // 16
    r.resolution_percentage = scale
    r.use_motion_blur = motion_blur
    r.motion_blur_shutter = shutter
    # Cycles smears the thin water strands into hard blocks when the camera itself is
    # blurred. Moving objects keep real motion blur; the camera's is added in post.py
    # from its exact rotation.
    if sc.camera:
        sc.camera.cycles.use_motion_blur = False
    r.use_persistent_data = True
    r.image_settings.media_type = "IMAGE"
    r.image_settings.file_format = "OPEN_EXR"
    r.image_settings.color_mode = "RGB"
    r.image_settings.color_depth = "16"
    r.image_settings.exr_codec = "DWAA"
    r.film_transparent = False
    r.use_file_extension = True
