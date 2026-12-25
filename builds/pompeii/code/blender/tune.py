"""Director's per-shot adjustments to the specialists' output. Applied after the build, never edits their files."""
import bpy
from bpy_extras import anim_utils


def _remap(ob, path, fn):
    """Apply fn(axis, value) to an object's location or scale, keyed or not."""
    ad = ob.animation_data
    keyed = False
    if ad and ad.action:
        bag = anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot)
        for fc in (bag.fcurves if bag else []):
            if fc.data_path != path:
                continue
            keyed = True
            for kp in fc.keyframe_points:
                kp.co.y = fn(fc.array_index, kp.co.y)
                kp.handle_left.y = fn(fc.array_index, kp.handle_left.y)
                kp.handle_right.y = fn(fc.array_index, kp.handle_right.y)
            fc.update()
    if not keyed:
        value = getattr(ob, path)
        setattr(ob, path, [fn(i, value[i]) for i in range(3)])

DUST = {"S01": 0.36, "S03": 1.0, "S06": 0.22}


def _dust(factor):
    for mat in bpy.data.materials:
        if not mat.name.startswith("B_dust"):
            continue
        for node in mat.node_tree.nodes:
            if node.type != "VOLUME_SCATTER":
                continue
            for link in node.inputs["Density"].links:
                for sock in link.from_node.inputs:
                    if not sock.is_linked:
                        sock.default_value = sock.default_value * factor


def _rubble(shot):
    """Smaller fallen clumps and a warmer, less snow-like pumice bed."""
    for ob in bpy.data.objects:
        if ob.name.startswith("B_load"):
            _remap(ob, "scale", lambda i, v: v * 0.74)
    for mat in bpy.data.materials:
        if not mat.name.startswith(("B_bank", "B_stone")):
            continue
        for node in mat.node_tree.nodes:
            if node.type == "VALTORGB":
                for el in node.color_ramp.elements:
                    r, g, b, a = el.color
                    el.color = (r * 0.80, g * 0.76, b * 0.70, a)


def _lamp(prefix, factor):
    """Scale a specialist light's keyed energy (oil lamp keeps the terracotta colour, flashes stay readable)."""
    for light in bpy.data.lights:
        if not light.name.startswith(prefix):
            continue
        ad = light.animation_data
        bag = anim_utils.action_get_channelbag_for_slot(ad.action, ad.action_slot) if ad and ad.action else None
        for fc in (bag.fcurves if bag else []):
            if fc.data_path == "energy":
                for kp in fc.keyframe_points:
                    for p in (kp.co, kp.handle_left, kp.handle_right):
                        p.y *= factor
                fc.update()


def _fine_fall():
    """Falling stones read as white bars against the sky at full size; make them finer."""
    for ob in bpy.data.objects:
        if ob.name.startswith("B_lapillus"):
            _remap(ob, "scale", lambda i, v: v * 0.62)


def _multiply_base(prefix, rgb):
    """Multiply a material's base colour, whether it is a value or a node link."""
    for mat in bpy.data.materials:
        if not mat.name.startswith(prefix) or not mat.node_tree:
            continue
        nt = mat.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if not bsdf:
            continue
        sock = bsdf.inputs["Base Color"]
        if not sock.is_linked:
            c = sock.default_value
            sock.default_value = (c[0] * rgb[0], c[1] * rgb[1], c[2] * rgb[2], 1.0)
            continue
        source = sock.links[0].from_socket
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "MULTIPLY"
        mix.inputs["Factor"].default_value = 1.0
        nt.links.new(source, mix.inputs["A"])
        mix.inputs["B"].default_value = (*rgb, 1.0)
        nt.links.new(mix.outputs["Result"], sock)


def tune(scene, shot):
    _rubble(shot)
    if shot == "S01":
        _fine_fall()
    if shot in ("S01", "S07a", "S07b"):
        # under the ash cloud the mountain is a dark silhouette, not a pale one
        _multiply_base("A_vineyard", (0.42, 0.40, 0.40))
    _lamp("B_lamp", 0.55)
    if shot in ("S01", "S07a"):
        _lamp("B_in_cloud", 0.18)
    if shot in DUST:
        _dust(DUST[shot])


def after_light(scene, shot):
    """The low sun under the ash picks out every ridge and reads as snow; keep it off the mountain."""
    if shot not in ("S01", "S07b"):
        return
    sun = next((o for o in scene.objects if o.type == "LIGHT" and o.data.type == "SUN"), None)
    hills = [o for o in scene.objects if o.type == "MESH"
             and any(m and m.name.startswith("A_vineyard") for m in o.data.materials)]
    if not sun or not hills:
        return
    group = bpy.data.collections.new("D_unsunned")
    for ob in hills:
        group.objects.link(ob)
    for item in group.collection_objects:
        item.light_linking.link_state = "EXCLUDE"
    sun.light_linking.receiver_collection = group
    print("[tune] sun excluded from", [o.name for o in hills])
