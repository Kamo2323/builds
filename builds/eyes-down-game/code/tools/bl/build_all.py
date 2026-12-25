"""Build the district, export every mesh to FBX, write layout.json and save a preview .blend.

    blender -b --factory-startup --python tools/bl/build_all.py
"""
import collections
import sys
import time
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import edlib
import district

T0 = time.time()
for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob)

D = district.build()
print(f"built in {time.time() - T0:.1f}s", flush=True)

out = edlib.ROOT / "source_assets"
lay = district.write_layout(out)

t1 = time.time()
for name, me in D.meshes.items():
    edlib.export_fbx(me, name)
print(f"exported {len(D.meshes)} meshes in {time.time() - t1:.1f}s", flush=True)

# preview scene: everything instanced, plus the actors that have a mesh
sc = bpy.context.scene
cols = {}


def col(name):
    if name not in cols:
        cols[name] = bpy.data.collections.new(name)
        sc.collection.children.link(cols[name])
    return cols[name]


def obj(name, mesh, m, group):
    ob = bpy.data.objects.new(name, D.meshes[mesh])
    ob.matrix_world = m
    col(group).objects.link(ob)
    return ob


for i, it in enumerate(D.inst):
    obj(f"{it['mesh']}_{i}", it["mesh"], it["m"], it["group"])
from mathutils import Matrix
from edlib import T, RX
for i, a in enumerate(D.actors):
    k = a["type"]
    if k == "citizen":
        m = a["m"]
        near = m.translation.y < 20
        obj(f"cb{i}", f"SM_cit_body{a['body']}", m, "people")
        obj(f"cp{i}", f"SM_cit_poncho{a['body']}" if near else f"SM_cit_poncho_far{a['body']}", m, "people")
        hm = m @ T(0, 0, 1.505) @ RX(a["bow"])
        obj(f"ch{i}", f"SM_cit_head{a['head']}", hm, "people")
        obj(f"cg{i}", f"SM_cit_hood{a['head']}" if near else f"SM_cit_hood_far{a['head']}", hm, "people")
    elif k == "eye":
        for part in ("ball", "lid_upper", "lid_lower", "socket", "ring"):
            obj(f"eye_{part}", a["parts"][part], a["m"] @ (T(0, 0.6, 0) if part == "ring" else Matrix.Identity(4)), "eye")
    elif k in ("screen", "banner", "canopy", "prop"):
        obj(f"{k}{i}", a["mesh"], a["m"], k)
    elif k == "glass":
        from edlib import S
        obj(f"glass{i}", "SM_glasspane", a["m"] @ S(1, a["w"] / 1.4, a["h"] / 1.5), "glass")

bpy.ops.wm.save_as_mainfile(filepath=str(out / "district.blend"), compress=False)

tris = {n: m["tris"] for n, m in lay["meshes"].items()}
count = collections.Counter(i["mesh"] for i in lay["instances"])
total = sum(tris[m] * c for m, c in count.items())
print(f"meshes {len(tris)}  unique tris {sum(tris.values()):,}  instances {len(lay['instances'])}  "
      f"instanced tris {total:,}  lights {len(lay['lights'])}  actors {len(lay['actors'])}  blockers {len(lay['blockers'])}")
print("actor types:", dict(collections.Counter(a["type"] for a in lay["actors"])))
print("heaviest meshes:", sorted(tris.items(), key=lambda kv: -kv[1])[:8])
print(f"BUILD DONE in {time.time() - T0:.1f}s")
