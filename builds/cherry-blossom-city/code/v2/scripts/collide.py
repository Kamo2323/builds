"""blender -b cache/fall.blend -P scripts/collide.py : does the lens ever pass through or brush geometry?"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy
import numpy as np
from mathutils import Vector
import anim
import config as C
import rig

rig.settings((64, 36), samples=1, motion_blur=False)
rig.camera()
SKIP = {"petals_air", "petals_storm", "glints", "bursts", "arches", "spray", "a_curtain", "fireworks", "tea_steam", "tea_incense", "tea_matcha"}
d = dict(np.load(C.CACHE / "camera.npz"))
dirs = []
for x in (-1, 0, 1):
    for y in (-1, 0, 1):
        for z in (-1, 0, 1):
            if x or y or z:
                dirs.append(Vector((x, y, z)).normalized())
hits = []
sc = bpy.context.scene
lo, hi = (int(v) for v in sys.argv[sys.argv.index("--") + 1:][:2]) if "--" in sys.argv else (0, C.NFRAMES)
for f in range(lo, hi):
    fine = 9.0 < f / C.FPS < 12.6
    if not fine and f % 2:
        continue
    anim.apply(f)
    dg = bpy.context.evaluated_depsgraph_get()
    p0 = Vector([float(v) for v in d["pos"][f * 4]])
    p1 = Vector([float(v) for v in d["pos"][(f * 4 + (4 if fine else 8)) % len(d["pos"])]])
    seg = p1 - p0
    found = None
    if seg.length > 1e-4 and abs(f / C.FPS - C.T_CUT_NIGHT) > 0.1:
        ok, loc, nrm, idx, ob, mw = sc.ray_cast(dg, p0, seg.normalized(), distance=seg.length)
        if ok and ob.name not in SKIP:
            found = ("THROUGH", ob.name, 0.0)
    if not found:
        best = 9.0
        for v in dirs:
            ok, loc, nrm, idx, ob, mw = sc.ray_cast(dg, p0, v, distance=0.55)
            if ok and ob.name not in SKIP and (loc - p0).length < best:
                best, name = (loc - p0).length, ob.name
        if best < 0.55:
            found = ("NEAR", name, best)
    if found:
        hits.append((f, round(f / C.FPS, 2), found[0], found[1], round(found[2], 2)))
print("HITS", len(hits))
for h in hits:
    print("HIT", *h)
