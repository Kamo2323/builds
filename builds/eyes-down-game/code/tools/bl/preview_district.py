"""Cycles stills of the district from player viewpoints, to catch layout and dressing faults before the engine.

    blender -b source_assets/district.blend --python tools/bl/preview_district.py -- <out_dir> [view,view...]

These are Blender previews with stand-in materials. They are not engine output.
"""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
argv = sys.argv[sys.argv.index("--") + 1:]
out = Path(argv[0])
out.mkdir(parents=True, exist_ok=True)
want = argv[1].split(",") if len(argv) > 1 else None
lay = json.loads((ROOT / "source_assets" / "layout.json").read_text(encoding="utf-8"))

sc = bpy.context.scene
w = bpy.data.worlds.new("sky")
sc.world = w
w.use_nodes = True
nt = w.node_tree
bg = nt.nodes["Background"]
tex = nt.nodes.new("ShaderNodeTexEnvironment")
tex.image = bpy.data.images.load(str(ROOT / "source_assets" / "textures" / "T_sky_C.png"))
nt.links.new(tex.outputs["Color"], bg.inputs["Color"])
bg.inputs["Strength"].default_value = 2.6

# haze: one large homogeneous volume over the district
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 110, 40))
box = bpy.context.object
box.scale = (130, 330, 100)
m = bpy.data.materials.new("haze")
m.use_nodes = True
m.node_tree.nodes.clear()
vo = m.node_tree.nodes.new("ShaderNodeVolumePrincipled")
vo.inputs["Color"].default_value = (0.55, 0.68, 0.80, 1)
vo.inputs["Density"].default_value = 0.0032
vo.inputs["Anisotropy"].default_value = 0.45
vo.inputs["Emission Strength"].default_value = 0.00055
vo.inputs["Emission Color"].default_value = (0.16, 0.27, 0.40, 1)
mo = m.node_tree.nodes.new("ShaderNodeOutputMaterial")
m.node_tree.links.new(vo.outputs["Volume"], mo.inputs["Volume"])
box.data.materials.append(m)
box.visible_shadow = False

for i, L in enumerate(lay["lights"]):
    kind = dict(point="POINT", spot="SPOT", rect="AREA")[L["type"]]
    ld = bpy.data.lights.new(f"L{i}", kind)
    ld.color = L["color"]
    ld.energy = L["lm"] * 0.14
    ld.use_shadow = bool(L["shadows"]) or kind == "AREA"
    if kind == "SPOT":
        # engine spot lights put all their lumens inside the cone; Blender's do not, so correct for it
        ld.energy *= 2.0 / (1.0 - math.cos(math.radians(min(L["cone"], 85))))
        ld.spot_size = math.radians(min(L["cone"] * 2, 175))
        ld.spot_blend = max(0.05, 1.0 - L["inner"] / L["cone"])
        ld.shadow_soft_size = 0.15
    elif kind == "AREA":
        ld.shape = "RECTANGLE"
        ld.size, ld.size_y = L["size"] or (0.5, 0.5)
    else:
        ld.shadow_soft_size = 0.08
    ob = bpy.data.objects.new(f"L{i}", ld)
    sc.collection.objects.link(ob)
    ob.location = L["p"]
    if L["dir"]:
        ob.rotation_euler = Vector(L["dir"]).to_track_quat("-Z", "Y").to_euler()

sun = bpy.data.lights.new("sky_fill", "SUN")
sun.color = (0.55, 0.70, 0.88)
sun.energy = 2.0
sun.angle = math.radians(40)
so = bpy.data.objects.new("sky_fill", sun)
sc.collection.objects.link(so)
so.rotation_euler = (math.radians(24), math.radians(12), 0)

prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "OPTIX"
prefs.get_devices()
for d in prefs.devices:
    d.use = d.type == "OPTIX"
sc.render.engine = "CYCLES"
sc.cycles.device = "GPU"
sc.cycles.samples = 40
sc.cycles.use_denoising = True
sc.cycles.max_bounces = 5
sc.cycles.transparent_max_bounces = 12
sc.cycles.volume_bounces = 0
sc.render.use_persistent_data = True
sc.render.resolution_x, sc.render.resolution_y = 1280, 720
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"
sc.view_settings.exposure = 0.25

VIEWS = {
    # name: (eye position, look at, horizontal fov)
    "spawn": ((0.0, 1.0, 1.66), (0.0, 20.0, 7.6), 90),
    "film": ((0.6, 4.0, 1.4), (0.0, 30.0, 12.0), 84),
    "eye": ((0.0, 40.0, 1.66), (0.0, 90.0, 31.0), 80),
    "back": ((0.0, 20.0, 1.66), (0.0, -10.0, 6.0), 90),
    "face": ((-1.25, 15.45, 1.55), (-2.3, 16.55, 1.42), 62),
    "wall": ((-4.4, 7.0, 1.66), (-7.4, 10.5, 1.9), 85),
    "alley": ((-6.6, 26.6, 1.66), (-20.0, 27.4, 3.0), 90),
    "shop": ((-15.9, 29.4, 1.82), (-12.6, 33.0, 1.3), 92),
    "stairs": ((-19.0, 29.4, 1.66), (-24.4, 34.0, 4.5), 92),
    "roof": ((-16.4, 36.5, 11.76), (0.0, 80.0, 24.0), 90),
    "metro_in": ((5.6, 32.6, 1.66), (14.0, 33.0, -2.0), 90),
    "platform": ((17.8, 27.0, -2.74), (23.0, 42.0, -3.2), 92),
    "train": ((19.3, 33.9, -2.75), (23.0, 31.9, -2.7), 70),
    "under": ((5.2, 9.6, 1.66), (1.0, 17.0, 1.6), 90),
}

cam_data = bpy.data.cameras.new("cam")
cam = bpy.data.objects.new("cam", cam_data)
sc.collection.objects.link(cam)
sc.camera = cam
cam_data.sensor_fit = "HORIZONTAL"
cam_data.clip_end = 3000
for name, (p, t, fov) in VIEWS.items():
    if want and name not in want:
        continue
    cam.location = p
    cam.rotation_euler = (Vector(t) - Vector(p)).to_track_quat("-Z", "Y").to_euler()
    cam_data.angle = math.radians(fov)
    sc.render.filepath = str(out / f"{name}.png")
    bpy.ops.render.render(write_still=True)
    print("VIEW DONE", name, flush=True)
