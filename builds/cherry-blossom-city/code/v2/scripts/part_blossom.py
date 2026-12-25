"""Part the blossom on the climb through the crown, so there is always something to see past it (C.PARTING).

Clumps inside a window are hidden. Nothing is rebuilt and no random draw changes, so the rest of the set is untouched.
build.py calls part() before it saves. `blender -b cache/fall.blend -P scripts/part_blossom.py -- --save` patches a
finished scene. Run it once on an unparted scene: a second run would shrink the clumps left on the limbs again."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import bmesh
import bpy
import numpy as np
from mathutils.kdtree import KDTree

import config as C
import kit_nature as N


def windows(pts, core=1.0):
    """Which world points stand inside a window. `core` shrinks every window, for the wood that may frame it."""
    pts = np.asarray(pts, float)
    d = np.load(C.CACHE / "camera.npz")
    times = d["times"]
    inside = np.zeros(len(pts), bool)
    rag = np.clip(N.fbm(pts * (1.0 / 4.5), 2, 31) * 2.2, -0.75, 0.75)       # ragged edges, never a drilled hole
    for w in C.PARTING:
        i = int(np.argmin(np.abs(times - w.get("at", w["t0"]))))
        f, u = d["fwd"][i], d["up"][i]
        k = 18.0 / float(d["lens"][i])
        if "target" in w:
            aim = np.array(w["target"], float)
        else:
            ray = f + np.cross(f, u) * w["sx"] * k + u * w["sy"] * k * 9 / 16
            aim = d["pos"][i] + ray / np.linalg.norm(ray) * w["dist"]
        angle = w["r"] * k * (1 + w.get("rag", 0.45) * rag) * core
        for t in np.arange(w["t0"], w["t1"] + 1e-6, 0.06):
            eye = d["pos"][int(np.argmin(np.abs(times - t)))]
            axis = aim - eye
            reach = float(np.linalg.norm(axis))
            axis = axis / reach
            rel = pts - eye
            along = rel @ axis
            off = np.linalg.norm(rel - axis * along[:, None], axis=1)
            far = reach - w["short"] if "short" in w else 1e9                # stop in front of the thing shown
            inside |= (along > 0.5) & (along < far) & (off < angle * along)
    return inside


def _framing(pts):
    """Clumps that frame the open view after the climb (C.PARTING_KEEP). The windows leave them alone."""
    d = np.load(C.CACHE / "camera.npz")
    keep = np.zeros(len(pts), bool)
    for t, depth in C.PARTING_KEEP:
        i = int(np.argmin(np.abs(d["times"] - t)))
        f, u, k = d["fwd"][i], d["up"][i], 18.0 / float(d["lens"][i])
        rel = pts - d["pos"][i]
        z = rel @ f
        x = rel @ np.cross(f, u) / np.maximum(z, 0.1) / k
        y = rel @ u / np.maximum(z, 0.1) / k * 16 / 9
        keep |= (z > depth) & (np.abs(x) < 1.05) & (np.abs(y) < 1.05)
    return keep


def _cloud_points(ob):
    me = ob.data
    n = len(me.vertices)
    co = np.empty(n * 3, np.float32)
    me.vertices.foreach_get("co", co)
    scl = np.empty(n * 3, np.float32)
    me.attributes["scl"].data.foreach_get("vector", scl)
    return co.reshape(n, 3).astype(float), scl.reshape(n, 3)


def _bark_tree():
    """A lookup of the limbs' own surface, in world metres."""
    ob = bpy.data.objects["giant_tree"]
    me = ob.data
    slot = [m.name for m in me.materials].index("bark")
    mat = np.empty(len(me.polygons), np.int32)
    me.polygons.foreach_get("material_index", mat)
    total = np.empty(len(me.polygons), np.int32)
    me.polygons.foreach_get("loop_total", total)
    loops = np.empty(len(me.loops), np.int32)
    me.loops.foreach_get("vertex_index", loops)
    verts = np.unique(loops[np.repeat(mat == slot, total)])[::3]
    co = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", co)
    M = np.array(ob.matrix_world)
    world = co.reshape(-1, 3)[verts] @ M[:3, :3].T + M[:3, 3]
    world = world[world[:, 2] > 60.0]
    tree = KDTree(len(world))
    for i, v in enumerate(world):
        tree.insert(v, i)
    tree.balance()
    return tree


def _along_wood(pts, hit):
    """Which of the parted clumps stay, smaller, so that no limb is left standing bare."""
    d = np.load(C.CACHE / "camera.npz")
    path = d["pos"][(d["times"] > 19.8) & (d["times"] < 22.6)][::4]
    tree = _bark_tree()
    stay = np.zeros(len(pts), bool)
    dice = np.random.default_rng(12).random(len(pts))
    for i in np.flatnonzero(hit & (dice < 0.75)):
        stay[i] = tree.find(pts[i])[2] < 2.6 and np.linalg.norm(path - pts[i], axis=1).min() > 17.0
    return stay


def _hide_points(name, log, dress=False):
    ob = bpy.data.objects[name]
    pts, scl = _cloud_points(ob)
    hit = windows(pts) & ~_framing(pts) & (scl[:, 0] > 0)
    if dress:
        stay = _along_wood(pts, hit)
        scl[stay] = np.minimum(scl[stay], 1.0) * 0.8
        hit &= ~stay
        log(f"    {name}: kept {int(stay.sum())} smaller clumps on the limbs")
    scl[hit] = 0.0
    ob.data.attributes["scl"].data.foreach_set("vector", scl.reshape(len(pts) * 3))
    ob.data.update()
    log(f"    {name}: parted {int(hit.sum())} of {len(pts)} clumps")
    return scl[:, 0]


def _pieces(me):
    """A label for each vertex: vertices joined by edges carry the same one. One twig is one piece."""
    e = np.empty(len(me.edges) * 2, np.int32)
    me.edges.foreach_get("vertices", e)
    a, b = e[0::2], e[1::2]
    lab = np.arange(len(me.vertices))
    while True:
        low = np.minimum(lab[a], lab[b])
        new = lab.copy()
        np.minimum.at(new, a, low)
        np.minimum.at(new, b, low)
        new = new[new]
        if np.array_equal(new, lab):
            return lab
        lab = new


def _cut_twigs(name, log):
    """Remove every twig that reaches into a window, whole, so no stub is left hanging in the sky.
    Returns the world points of what went."""
    ob = bpy.data.objects[name]
    me = ob.data
    n = len(me.vertices)
    co = np.empty(n * 3, np.float32)
    me.vertices.foreach_get("co", co)
    M = np.array(ob.matrix_world)
    world = co.reshape(n, 3) @ M[:3, :3].T + M[:3, 3]
    lab = _pieces(me)
    hit = np.isin(lab, np.unique(lab[windows(world, core=0.6) & ~_framing(world)]))
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.verts[i] for i in np.flatnonzero(hit)], context="VERTS")
    bm.to_mesh(me)
    bm.free()
    me.update()
    log(f"    {name}: cut {int(hit.sum())} of {n} twig vertices")
    return world[hit]


def _hide_orphans(name, gone, size, log):
    """The small blossoms that grew along a cut twig go with it."""
    ob = bpy.data.objects[name]
    pts, scl = _cloud_points(ob)
    tree = KDTree(len(gone))
    for i, v in enumerate(gone):
        tree.insert(v, i)
    tree.balance()
    orphan = np.zeros(len(pts), bool)
    for i in np.flatnonzero((scl[:, 0] > 0) & (scl[:, 0] < size)):
        orphan[i] = tree.find(pts[i])[2] < 0.9
    scl[orphan] = 0.0
    ob.data.attributes["scl"].data.foreach_set("vector", scl.reshape(len(pts) * 3))
    ob.data.update()
    log(f"    {name}: {int(orphan.sum())} small clumps went with the twigs")
    return scl[:, 0]


def part(log=print, write=True):
    bpy.context.view_layer.update()                 # a fresh build has not placed the tree yet
    _hide_points("canopy", log, dress=True)
    _hide_points("sprigs", log)
    gone = _cut_twigs("crown_twigs", log)
    _cut_twigs("sprig_twigs", log)
    canopy = _hide_orphans("canopy", gone, 0.65, log)
    if not write:
        return
    path = C.CACHE / "tree.npz"                      # version B poses the crown from this file
    tree = dict(np.load(path))
    assert len(tree["size"]) == len(canopy)
    tree["size"] = canopy
    np.savez(path, **tree)


if __name__ == "__main__" and "--save" in sys.argv:
    part()
    bpy.ops.wm.save_as_mainfile(filepath=str(C.CACHE / "fall.blend"), compress=False)
    print("Saved the parted crown", flush=True)
