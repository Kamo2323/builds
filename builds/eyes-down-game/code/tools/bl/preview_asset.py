"""Quick Cycles renders of single assets, to judge quality before they reach the engine.

    blender -b --factory-startup --python tools/bl/preview_asset.py -- people|eye|player|props <out_dir>
"""
import math
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import edlib
from edlib import V

argv = sys.argv[sys.argv.index("--") + 1:]
WHAT, OUT = argv[0], Path(argv[1])
OUT.mkdir(parents=True, exist_ok=True)


def reset():
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob)


def setup(res=(1000, 1250), samples=96):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.get_devices()
    for d in prefs.devices:
        d.use = d.type == "OPTIX"
    sc.cycles.device = "GPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.view_settings.view_transform = "AgX"
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.05, 0.075, 0.095, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 1.0


def add(mesh, name, loc=(0, 0, 0), rot=(0, 0, 0)):
    ob = bpy.data.objects.new(name, mesh.data(name) if hasattr(mesh, "data") else mesh)
    bpy.context.scene.collection.objects.link(ob)
    ob.location, ob.rotation_euler = loc, rot
    return ob


def light(loc, energy, color, size=1.0, target=(0, 0, 1.2)):
    l = bpy.data.lights.new("l", "AREA")
    l.energy, l.color, l.size = energy, color, size
    ob = bpy.data.objects.new("l", l)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = (V(target) - V(loc)).to_track_quat("-Z", "Y").to_euler()


def shoot(name, pos, target, lens=50):
    sc = bpy.context.scene
    cam = sc.camera
    if cam is None:
        cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
        sc.collection.objects.link(cam)
        sc.camera = cam
    cam.data.lens = lens
    cam.data.clip_start = 0.01
    cam.location = pos
    cam.rotation_euler = (V(target) - V(pos)).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = str(OUT / f"{name}.png")
    bpy.ops.render.render(write_still=True)
    print("rendered", name, flush=True)


if WHAT == "people":
    import kit_people as P
    reset()
    setup()
    for i, x in enumerate((0.0, 1.1)):
        add(P.body(i), f"body{i}", loc=(x, 0, 0))
        add(P.poncho(i), f"poncho{i}", loc=(x, 0, 0))
        bow = 0.0 if i == 0 else 0.5
        for nm, fn in (("head", P.head), ("glint", P.glints), ("hood", P.hood)):
            add(fn(i), f"{nm}{i}", loc=(x, -0.0, P.NECK_Z), rot=(bow, 0, 0))
    light((-1.6, -1.8, 2.6), 70, (0.72, 0.86, 1.0), 0.8)
    light((2.4, -0.6, 1.9), 30, (1.0, 0.22, 0.10), 0.6)
    light((0.8, 1.8, 2.8), 120, (0.65, 0.82, 0.95), 1.2)
    shoot("people_full", (0.55, -3.6, 1.35), (0.55, 0, 0.98), lens=55)
    shoot("people_face", (-0.16, -0.62, 1.66), (0.0, 0.0, 1.63), lens=60)
    shoot("people_side", (-1.25, -0.9, 1.6), (0.0, 0.0, 1.35), lens=55)

elif WHAT == "eye":
    import kit_eye as E
    reset()
    setup((1200, 1000), 64)
    add(E.eyeball(), "eyeball")
    add(E.lid(True), "lidu")
    add(E.lid(False), "lidl")
    add(E.socket(), "socket")
    add(E.cradle(), "cradle")
    add(E.great_ring(), "ring", loc=(0, 0.6, 0))
    light((-30, -45, 25), 26000, (0.75, 0.86, 1.0), 14, (0, 0, 0))
    light((34, -30, -18), 9000, (1.0, 0.45, 0.3), 8, (0, 0, 0))
    shoot("eye_front", (0, -66, 0), (0, 0, 0), lens=55)
    shoot("eye_angle", (30, -40, -20), (0, 0, 0), lens=45)

elif WHAT == "player":
    import kit_player as K
    reset()
    setup((1400, 900), 96)
    K.preview_viewmodel(add)
    light((-1.0, -0.6, 0.9), 14, (0.72, 0.86, 1.0), 0.5, (0, 0.4, -0.2))
    light((1.2, 0.3, 0.4), 7, (1.0, 0.3, 0.12), 0.4, (0, 0.4, -0.2))
    light((0.0, 1.4, 0.8), 22, (0.65, 0.8, 0.95), 0.8, (0, 0.4, -0.2))
    shoot("player_view", (0, 0, 0), (0, 1.0, -0.08), lens=18)
    shoot("player_side", (-1.1, 0.35, 0.0), (0.1, 0.4, -0.25), lens=40)
    reset()
    light((-1.0, -0.6, 0.9), 14, (0.72, 0.86, 1.0), 0.5, (0, 0.2, -1.2))
    light((1.2, 0.8, -0.2), 9, (1.0, 0.3, 0.12), 0.4, (0, 0.2, -1.2))
    light((0.0, 1.4, 0.4), 26, (0.65, 0.8, 0.95), 0.8, (0, 0.2, -1.2))
    K.preview_legs(add)
    floor = edlib.Mesh()
    floor.face([(-3, -3, -1.66), (3, -3, -1.66), (3, 3, -1.66), (-3, 3, -1.66)], "floor_stone")
    add(floor, "floor")
    shoot("player_down", (0, 0.10, 0.0), (0, 0.55, -1.6), lens=18)

elif WHAT == "props":
    import kit_props as K
    import kit_arch as A
    reset()
    setup((1600, 1000), 64)
    items = [A.facade(0), A.facade(2), A.facade(5), A.podium(0), A.podium(2), A.podium(4)]
    for k, m in enumerate(items):
        z = 0 if k >= 3 else 0.0
        add(m, f"a{k}", loc=(0, k * 6.4, 0))
    light((9, 6, 9), 900, (0.75, 0.86, 1.0), 4, (0, 9, 2))
    light((5, 28, 6), 500, (0.8, 0.9, 1.0), 3, (0, 28, 2))
    shoot("arch_facades", (11.0, 3.0, 3.0), (0, 9.6, 1.8), lens=32)
    shoot("arch_podiums", (12.0, 36.0, 3.2), (0, 28.0, 3.2), lens=30)
    shoot("arch_close", (2.6, 21.0, 1.7), (0, 22.6, 1.9), lens=28)
