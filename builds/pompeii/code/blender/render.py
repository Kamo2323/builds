"""Resumable render of one shot to half-float EXR (linear). Existing frames are skipped.

  python scripts/blender_run.py --owner D -- blender/render.py --shot S01 --out renders/test --frames 1,48,96 --scale 50 --samples 48
"""
import argparse
import json
import os
import sys
import time

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shots  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--shot", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--frames", default="", help="comma list or a-b; default whole shot")
ap.add_argument("--step", type=int, default=1)
ap.add_argument("--scale", type=int, default=100)
ap.add_argument("--samples", type=int, default=96)
ap.add_argument("--noise", type=float, default=0.018)
ap.add_argument("--save-blend", action="store_true")
ap.add_argument("--no-render", action="store_true")
ap.add_argument("--no-fx", action="store_true")
ap.add_argument("--ingest", action="store_true", help="skip frames already delivered by Colab")
ap.add_argument("--biased", action="store_true", help="force ray-marched volumes")
ap.add_argument("--cpu", action="store_true", help="test frames while the GPU is busy")
ap.add_argument("--fast", action="store_true", help="deadline settings: fewer samples, coarser soft volumes")
args = ap.parse_args(sys.argv[sys.argv.index("--") + 1:])

t_build = time.time()
scene, info = shots.build(args.shot, use_fx=not args.no_fx)

prefs = bpy.context.preferences.addons["cycles"].preferences
for backend in ("OPTIX", "CUDA"):  # CUDA only where a rented GPU has no OptiX library
    try:
        prefs.compute_device_type = backend
        prefs.get_devices()
    except Exception as err:
        print("[render]", backend, "unavailable:", err)
        continue
    if any(d.type == backend for d in prefs.devices):
        break
for d in prefs.devices:
    d.use = d.type == backend
if not any(d.use for d in prefs.devices):
    raise SystemExit("no GPU found")
print("[render] device", backend, [d.name for d in prefs.devices if d.use], flush=True)

scene.render.engine = "CYCLES"
c = scene.cycles
c.device = "CPU" if args.cpu else "GPU"
c.samples = args.samples
c.use_adaptive_sampling = True
c.adaptive_threshold = args.noise
c.adaptive_min_samples = 16
c.use_denoising = True
c.denoiser = "OPENIMAGEDENOISE"
c.denoising_use_gpu = not args.cpu
c.denoising_input_passes = "RGB_ALBEDO_NORMAL"
c.max_bounces = 7
c.diffuse_bounces = 3
c.glossy_bounces = 3
c.transmission_bounces = 6
c.transparent_max_bounces = 24
c.volume_bounces = 1
c.volume_max_steps = 192
c.volume_step_rate = 1.0
if args.biased or args.shot in ("S01", "S07a", "S07b"):
    # ray marching is smoother than null scattering on dense ash, at the same sample count
    c.volume_biased = True
    c.volume_max_steps = 768
    for mat in bpy.data.materials:
        if mat.name.startswith("B_") and mat.cycles.volume_step_rate > 1.0:
            mat.cycles.volume_step_rate = 1.0
c.sample_clamp_indirect = 8.0
scene.render.use_persistent_data = True
scene.render.use_motion_blur = args.shot in ("S01", "S05", "S06", "S07a", "S07b")
scene.render.motion_blur_shutter = 0.5
scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
scene.render.resolution_percentage = args.scale
layer = scene.view_layers[0]
layer.use_pass_mist = args.shot in ("S01", "S02", "S04", "S07a", "S07b")
if scene.world:
    scene.world.mist_settings.start = 30.0
    scene.world.mist_settings.depth = 9000.0
    scene.world.mist_settings.falloff = "LINEAR"

if args.fast:
    c.adaptive_threshold = 0.035
    c.adaptive_min_samples = 8
    c.max_bounces = 5
    c.diffuse_bounces = 2
    c.glossy_bounces = 2
    for mat in bpy.data.materials:
        # soft dust tolerates long steps; the column and the current keep most of their detail
        if mat.name.startswith("B_dust"):
            mat.cycles.volume_step_rate = 3.0
        elif mat.name.startswith("D_"):
            mat.cycles.volume_step_rate *= 1.6

img = scene.render.image_settings
img.media_type = "MULTI_LAYER_IMAGE" if hasattr(img, "media_type") else img.media_type
img.file_format = "OPEN_EXR_MULTILAYER"
img.color_depth = "16"
img.exr_codec = "DWAA"

if args.save_blend:
    d = os.path.join(shots.ROOT, "blender", "scenes")
    os.makedirs(d, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(d, args.shot + ".blend"), compress=True)

a, b = info["frames"]
if args.frames and "-" in args.frames:
    lo, hi = (int(v) for v in args.frames.split("-"))
    frames = list(range(lo, hi + 1, args.step))
elif args.frames:
    frames = [int(v) for v in args.frames.split(",")]
else:
    frames = list(range(a, b + 1, args.step))

out = args.out if os.path.isabs(args.out) else os.path.join(shots.ROOT, args.out)
os.makedirs(out, exist_ok=True)
print(f"[render] built in {time.time() - t_build:.1f} s; {len(frames)} frames", flush=True)
if args.no_render:
    frames = []
ingest = None
if args.ingest:
    sys.path.insert(0, os.path.join(shots.ROOT, "scripts"))
    import ingest
for f in frames:
    path = os.path.join(out, f"f{f:05d}.exr")
    if os.path.exists(path):
        continue
    if ingest:
        ingest.ingest()
        if ingest.delivered(f):  # already rendered and graded on the rented GPU
            continue
    t0 = time.time()
    scene.frame_set(f)
    tmp = os.path.join(out, f"_tmp_{args.shot}.exr")
    scene.render.filepath = tmp
    bpy.ops.render.render(write_still=True)
    os.replace(tmp, path)
    dt = time.time() - t0
    print(f"[render] {args.shot} frame {f} {dt:.1f} s", flush=True)
    with open(os.path.join(out, "timing.jsonl"), "a") as fh:
        fh.write(json.dumps({"shot": args.shot, "frame": f, "s": round(dt, 1), "samples": args.samples,
                             "scale": args.scale, "exposure": info["exposure"]}) + "\n")
