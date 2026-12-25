"""A clear day: a photographed partly cloudy sky (deep blue overhead) and one warm, hard sun."""
from __future__ import annotations

import math

import bpy
from mathutils import Vector

import config as C

HDRI = C.ASSETS / "ph" / "hdri" / "kloofendal_48d_partly_cloudy_puresky_8k.hdr"
HDRI_SUN_PHI = -34.2          # direction of the sun inside the photograph, degrees (atan2 of its u position)
SUN_STRENGTH = 6.2


def build_world(strength=0.92):
    w = bpy.data.worlds.new("world")
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    N, L = nt.nodes.new, nt.links.new
    out = N("ShaderNodeOutputWorld")
    bg = N("ShaderNodeBackground")
    L(bg.outputs[0], out.inputs["Surface"])
    tc = N("ShaderNodeTexCoord")
    mp = N("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value = (0, 0, math.radians(HDRI_SUN_PHI) - (math.pi / 2 - C.SKY_AZ))
    L(tc.outputs["Generated"], mp.inputs["Vector"])
    env = N("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(str(HDRI), check_existing=True)
    L(mp.outputs["Vector"], env.inputs["Vector"])
    # the lamp is the sun, so the photograph's own sun disk is capped
    cap = N("ShaderNodeVectorMath")
    cap.operation = "MINIMUM"
    L(env.outputs["Color"], cap.inputs[0])
    cap.inputs[1].default_value = (3.2, 3.2, 3.2)
    hsv = N("ShaderNodeHueSaturation")
    hsv.inputs["Saturation"].default_value = 1.30
    L(cap.outputs[0], hsv.inputs["Color"])
    sep = N("ShaderNodeSeparateXYZ")
    L(tc.outputs["Generated"], sep.inputs[0])
    ramp = N("ShaderNodeValToRGB")
    els = ramp.color_ramp.elements
    els[0].position, els[0].color = 0.0, (0.80, 0.93, 1.10, 1)
    els[1].position, els[1].color = 1.0, (0.36, 0.58, 1.05, 1)
    for pos, col in ((0.10, (0.72, 0.90, 1.12, 1)), (0.30, (0.54, 0.77, 1.12, 1))):
        e = ramp.color_ramp.elements.new(pos)
        e.color = col
    L(sep.outputs["Z"], ramp.inputs["Fac"])

    def mix(blend, fac, a, b):
        nd = N("ShaderNodeMix")
        nd.data_type = "RGBA"
        nd.blend_type = blend
        for sock, v in ((0, fac), (6, a), (7, b)):
            if isinstance(v, (int, float)):
                nd.inputs[sock].default_value = v
            elif isinstance(v, tuple):
                nd.inputs[sock].default_value = (*v, 1.0)
            else:
                L(v, nd.inputs[sock])
        return nd.outputs[2]

    col = mix("MULTIPLY", 1.0, hsv.outputs["Color"], ramp.outputs["Color"])
    col = mix("MULTIPLY", 1.0, col, (strength, strength, strength))
    # what the sky pours into the shade is a little dimmer and bluer than what the lens sees
    lp = N("ShaderNodeLightPath")
    col = mix("MIX", lp.outputs["Is Diffuse Ray"], col, mix("MULTIPLY", 1.0, col, (0.62, 0.72, 0.86)))
    L(col, bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 1.0
    w.mist_settings.start = 0.0
    w.mist_settings.depth = 6000.0
    w.mist_settings.falloff = "LINEAR"
    w.cycles.sampling_method = "AUTOMATIC"
    w.cycles.sample_map_resolution = 2048
    return w


def look_rotation(direction):
    return Vector(direction).normalized().to_track_quat("Z", "Y")


def build_lamps(coll):
    sun = bpy.data.lights.new("sun", "SUN")
    sun.color = (1.0, 0.80, 0.55)
    sun.energy = SUN_STRENGTH
    sun.angle = math.radians(0.55)
    so = bpy.data.objects.new("sun", sun)
    coll.objects.link(so)
    so.rotation_mode = "QUATERNION"
    so.rotation_quaternion = look_rotation(C.sun_dir())
    return so
