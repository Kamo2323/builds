"""Checks that the exported FBX files have no closed piece facing inward. Unreal culls back faces.

    blender -b --factory-startup --python tools/bl/audit_normals.py
"""
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import edlib

folder = os.path.join(HERE, "..", "..", "source_assets", "fbx")
bad = 0
for name in sorted(os.listdir(folder)):
    if not name.lower().endswith(".fbx"):
        continue
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=os.path.join(folder, name))
    for mesh in bpy.data.meshes:
        n = sum(len(f) for f, closed in edlib.pieces(mesh) if closed and edlib.signed_volume(mesh, f) < -1e-7)
        if n:
            bad += 1
            print(f"AUDIT {name}: {n} faces still point inward")
print(f"AUDIT done, {bad} meshes with inward pieces")
