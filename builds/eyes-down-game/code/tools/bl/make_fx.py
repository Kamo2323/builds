"""Meshes made of many tiny quads for rain, splashes, drips and steam. The motion is all in their materials.

    blender -b --factory-startup --python tools/bl/make_fx.py

Each quad sits at a base position (design metres); its corners are 1 cm apart so the importer keeps them.
UV0 = corner, UV1 and UV2 = four random numbers per quad.
"""
import math
import random
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import edlib

CORNERS = ((0, 0), (1, 0), (1, 1), (0, 1))


def field(name, slot, bases, seed, extra=None):
    r = random.Random(seed)
    verts, faces, uv0, uv1, uv2 = [], [], [], [], []
    for i, (x, y, z) in enumerate(bases):
        a, b, c, d = r.random(), r.random(), r.random(), r.random()
        if extra:
            a, b, c, d = extra(i, a, b, c, d)
        n = len(verts)
        for u, v in CORNERS:
            verts.append((x + (u - 0.5) * 0.01, y, z + (v - 0.5) * 0.01))
            uv0.extend((u, v))
            uv1.extend((a, b))
            uv2.extend((c, d))
        faces.append((n, n + 1, n + 2, n + 3))
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    mat = bpy.data.materials.new(slot)
    mat.name = slot
    me.materials.append(mat)
    for label, values in (("UVMap", uv0), ("Seed1", uv1), ("Seed2", uv2)):
        layer = me.uv_layers.new(name=label)
        layer.data.foreach_set("uv", values)
    me.update()
    edlib.export_fbx(me, name)
    print("FX", name, len(faces), flush=True)


def box(n, w, d, h, seed):
    """Evenly scattered points in a box centred on the origin (stratified so there are no clumps)."""
    r = random.Random(seed)
    k = max(1, round(n ** (1 / 3)))
    out = []
    for i in range(n):
        gx, gy, gz = i % k, (i // k) % k, (i // (k * k)) % k
        out.append((((gx + r.random()) / k - 0.5) * w, ((gy + r.random()) / k - 0.5) * d, ((gz + r.random()) / k - 0.5) * h))
    r.shuffle(out)
    return out


def main():
    r = random.Random(3)
    field("SM_fx_rain", "fx_rain", box(13000, 26.0, 26.0, 16.0, 1), 11)
    field("SM_fx_rain_near", "fx_rain_near", box(1200, 5.0, 5.0, 3.6, 2), 12)
    field("SM_fx_splash", "fx_splash", [((r.random() - 0.5) * 22.0, (r.random() - 0.5) * 22.0, 0.0) for _ in range(1400)], 13)
    field("SM_fx_burst", "fx_burst", [(0.0, 0.0, 0.0)] * 70, 14)
    # a curtain off the canopy edge: the line runs along design +Y from the actor
    field("SM_fx_runoff", "fx_runoff", [(r.uniform(-0.03, 0.03), r.uniform(0.0, 3.2), 0.0) for _ in range(300)], 15)
    field("SM_fx_drips", "fx_drip", [(r.uniform(-2.5, 2.5), r.uniform(-12.0, 12.0), 0.0) for _ in range(46)], 16)
    field("SM_fx_steam", "fx_steam", [(r.uniform(-0.25, 0.25), r.uniform(-0.25, 0.25), 0.0) for _ in range(22)], 17)


main()
