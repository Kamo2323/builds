"""Assemble the whole set and save cache/fall.blend. Animation is applied per frame by anim.py at render time."""
from __future__ import annotations

import importlib
import math
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import bpy
import numpy as np

import config as C
import lib
import mats
import sky
import world
import city
import kit_arch as A
import kit_nature as N

T0 = time.time()


def log(*a):
    print(f"[{time.time() - T0:6.1f}s]", *a, flush=True)


def optional(name):
    try:
        return importlib.import_module(name)
    except ModuleNotFoundError as e:
        if e.name != name:
            raise
        log("not built yet:", name)
        return None


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    C.CACHE.mkdir(exist_ok=True)
    mats.build_all()
    import gardens
    gardens._fall_material()            # the far gardens use it before the near ones are built
    world._fields_material()
    log("materials")
    main_coll = lib.collection("set")
    rng = np.random.default_rng(20261219)

    world.ground(main_coll)
    world.mountain(main_coll)
    log("ground and peak")
    info = city.build(lib.collection("city"), rng, log)
    log("city")
    kit = info["kit"]
    pts = world.hills(main_coll, rng)
    idx_pool = np.array(info["tree_idx"]["sakf"] + info["tree_idx"]["pinef"] * 3 + info["tree_idx"]["maplef"])
    idx = idx_pool[rng.integers(0, len(idx_pool), len(pts))]
    lib.static_scatter("hill_trees", kit.coll, main_coll, pts - [0, 0, 1.0], idx, rng.uniform(0, 6.28, len(pts)),
                       rng.uniform(1.3, 2.3, len(pts)))
    pts = world.forest(rng)
    idx = idx_pool[rng.integers(0, len(idx_pool), len(pts))]
    lib.static_scatter("plain_woods", kit.coll, main_coll, pts, idx, rng.uniform(0, 6.28, len(pts)), rng.uniform(1.2, 2.4, len(pts)))
    log(f"hills and {len(pts)} trees on the plain")
    island_trees = [N.sakura(rng, 8.0, far=True), N.pine(rng, 8.0, far=True), N.maple(rng, 7.0, "leaf_gold", far=True),
                    N.sakura(rng, 8.0, far=True, mat="petal_white"), N.maple(rng, 7.0, far=True)]
    world.islands(main_coll, rng, island_trees)
    log(f"    {world.floating(main_coll)} things on the water")
    log("floating gardens")
    for name in ("teahouse", "bigtree", "town", "gardens", "life", "future"):
        mod = optional(name)
        if mod:
            mod.build(lib.collection(name), np.random.default_rng(sum(map(ord, name)) * 7919), info, log)
            log(name)

    sky.build_world()
    sky.build_lamps(lib.collection("lamps"))
    log("sky")
    import part_blossom
    part_blossom.part(log)
    bpy.ops.wm.save_as_mainfile(filepath=str(C.CACHE / "fall.blend"), compress=False)
    nv = sum(len(m.vertices) for m in bpy.data.meshes)
    log(f"saved; unique vertices {nv / 1e6:.2f} M, objects {len(bpy.data.objects)}")


if __name__ == "__main__":
    main()
