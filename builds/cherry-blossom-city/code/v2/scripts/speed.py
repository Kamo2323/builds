"""Changes that make a frame sync faster without changing what it looks like."""
import collections

import bpy
from mathutils import Matrix

STATIC = ("city_static", "floating", "hill_trees", "plain_woods", "sprigs", "island_garden0", "island_garden1",
          "island_garden2", "canopy")


def still_scatter(skip=()):
    """Scatter objects that never move lose their Scene Time input, so they are not rebuilt every frame."""
    ng = bpy.data.node_groups.get("ScatterStill")
    if not ng:
        ng = bpy.data.node_groups["Scatter"].copy()
        ng.name = "ScatterStill"
        sp = next(n for n in ng.nodes if n.bl_idname == "GeometryNodeSetPosition")
        add = next(n for n in ng.nodes if n.bl_idname == "ShaderNodeVectorMath" and n.operation == "ADD")
        e2r = next(n for n in ng.nodes if n.bl_idname == "FunctionNodeEulerToRotation")
        iop = next(n for n in ng.nodes if n.bl_idname == "GeometryNodeInstanceOnPoints")
        gi = next(n for n in ng.nodes if n.bl_idname == "NodeGroupInput")
        rot = add.inputs[0].links[0].from_socket
        ng.links.new(gi.outputs["Geometry"], iop.inputs["Points"])
        ng.links.new(rot, e2r.inputs["Euler"])
        dead = [n for n in ng.nodes if n.bl_idname in ("GeometryNodeInputSceneTime", "ShaderNodeMath")]
        dead += [n for n in ng.nodes if n.bl_idname == "ShaderNodeVectorMath"] + [sp]
        for n in dead:
            ng.nodes.remove(n)
    done = []
    for name in STATIC:
        ob = bpy.data.objects.get(name)
        if ob and name not in skip and "scatter" in ob.modifiers:
            ob.modifiers["scatter"].node_group = ng
            done.append(name)
    return done


def instance_heavy(min_faces=2000):
    """Give every heavy single-user mesh a second user far below the city.
    Cycles writes the transform of a single-user mesh into its vertices and rebuilds that work every frame.
    With two users it keeps the mesh and its BVH between frames. The second copy only answers volume rays,
    so no camera, bounce or shadow ray and no light tree entry can see it."""
    scene = bpy.context.scene
    users = collections.Counter(o.data for o in scene.objects if o.type == "MESH")
    n = 0
    for o in list(scene.objects):
        if o.type != "MESH" or o.hide_render or o.modifiers or users[o.data] != 1 or len(o.data.polygons) < min_faces:
            continue
        d = o.copy()
        d.name = "twin_" + o.name
        d.parent = None
        d.animation_data_clear()
        d.constraints.clear()
        d.matrix_world = Matrix.Translation((0.0, 0.0, -50000.0))
        for a in ("visible_camera", "visible_diffuse", "visible_glossy", "visible_transmission", "visible_shadow"):
            setattr(d, a, False)
        scene.collection.objects.link(d)
        n += 1
    return n


def fast():
    """The two savings that leave the picture alone, checked on crops against a 384 sample reference.
    Glowing surfaces still glow and still light the scene by bounced rays. The sun and lamps keep all the light samples."""
    twins = instance_heavy()
    for m in bpy.data.materials:
        m.cycles.emission_sampling = "NONE"
    return twins
