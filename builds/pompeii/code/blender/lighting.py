"""Skies, suns and interior lights for every shot. Director-owned."""
import math
import random

import bpy
from mathutils import Vector

import common


def _sun(scene, name, to_sun, energy, color, angle_deg=0.6):
    light = bpy.data.lights.new(name, "SUN")
    light.energy = energy
    light.color = color
    light.angle = math.radians(angle_deg)
    ob = bpy.data.objects.new(name, light)
    scene.collection.objects.link(ob)
    ob.rotation_mode = "QUATERNION"
    ob.rotation_quaternion = Vector(to_sun).normalized().to_track_quat("Z", "Y")
    return ob


def _area(scene, name, pos, target, size, energy, color, shape="RECTANGLE", size_y=None):
    light = bpy.data.lights.new(name, "AREA")
    light.shape = shape
    light.size = size
    light.size_y = size_y or size
    light.energy = energy
    light.color = color
    ob = bpy.data.objects.new(name, light)
    scene.collection.objects.link(ob)
    ob.location = pos
    ob.rotation_mode = "QUATERNION"
    ob.rotation_quaternion = (Vector(target) - Vector(pos)).to_track_quat("-Z", "Y")
    return ob


class _Tree:
    """Tiny node-building helper for world shaders."""

    def __init__(self, name):
        self.world = bpy.data.worlds.new(name)
        self.nt = self.world.node_tree
        self.nt.nodes.clear()
        self.out = self.nt.nodes.new("ShaderNodeOutputWorld")

    def node(self, kind, **props):
        n = self.nt.nodes.new(kind)
        for k, v in props.items():
            setattr(n, k, v)
        return n

    def link(self, a, b):
        self.nt.links.new(a, b)

    def math(self, op, a, b=None, clamp=False):
        n = self.node("ShaderNodeMath", operation=op, use_clamp=clamp)
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                self.link(v, n.inputs[i])
        return n.outputs[0]

    def mix(self, fac, a, b):
        n = self.node("ShaderNodeMix", data_type="RGBA")
        sockets = {s.identifier: s for s in n.inputs}
        for key, v in (("Factor_Float", fac), ("A_Color", a), ("B_Color", b)):
            s = sockets[key]
            if isinstance(v, (int, float)):
                s.default_value = v
            elif isinstance(v, tuple):
                s.default_value = (*v, 1.0)
            else:
                self.link(v, s)
        return next(o for o in n.outputs if o.identifier == "Result_Color")

    def ramp(self, fac, stops):
        n = self.node("ShaderNodeValToRGB")
        el = n.color_ramp.elements
        while len(el) < len(stops):
            el.new(0.5)
        for e, (pos, col) in zip(el, stops):
            e.position = pos
            e.color = (*col, 1.0)
        self.link(fac, n.inputs[0])
        return n.outputs[0]

    def finish(self, color, strength=1.0):
        bg = self.node("ShaderNodeBackground")
        bg.inputs["Strength"].default_value = strength
        self.link(color, bg.inputs["Color"])
        self.link(bg.outputs[0], self.out.inputs["Surface"])
        return self.world


def _direction(tree):
    """Outputs: direction vector socket and elevation (z) socket."""
    geo = tree.node("ShaderNodeTexCoord")
    sep = tree.node("ShaderNodeSeparateXYZ")
    tree.link(geo.outputs["Generated"], sep.inputs[0])
    return geo.outputs["Generated"], sep.outputs["Z"], sep


def _noise(tree, vec, scale, detail, rough, squash=(1.0, 1.0, 3.0), offset=(0.0, 0.0, 0.0), drift=None):
    mapping = tree.node("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = squash
    mapping.inputs["Location"].default_value = offset
    tree.link(vec, mapping.inputs["Vector"])
    if drift:
        scene = bpy.context.scene
        for frame, loc in drift:
            mapping.inputs["Location"].default_value = tuple(o + d for o, d in zip(offset, loc))
            mapping.inputs["Location"].keyframe_insert("default_value", frame=frame)
    n = tree.node("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = scale
    n.inputs["Detail"].default_value = detail
    n.inputs["Roughness"].default_value = rough
    tree.link(mapping.outputs[0], n.inputs["Vector"])
    return n.outputs["Fac"]


def ash_sky(shot, horizon=(1.05, 0.46, 0.16), mid=(0.16, 0.085, 0.062), top=(0.012, 0.011, 0.016), strength=1.0):
    """Low amber light under a heavy, lumpy ash canopy."""
    t = _Tree("ash_" + shot)
    vec, z, _ = _direction(t)
    a, b = common.shot_frames(shot)
    base = t.ramp(t.math("ADD", z, 0.0), [(0.0, horizon), (0.07, tuple(c * 0.75 for c in horizon)),
                                          (0.2, mid), (0.62, top)])
    n1 = _noise(t, vec, 2.1, 9.0, 0.62, (1.0, 1.0, 2.6), (3.1, 1.7, 0.0), drift=((a, (0, 0, 0)), (b, (0.0, -0.10, 0.05))))
    n2 = _noise(t, vec, 6.0, 8.0, 0.66, (1.0, 1.0, 2.2), (9.0, 4.0, 2.0), drift=((a, (0, 0, 0)), (b, (0.03, -0.18, 0.08))))
    lumps = t.math("ADD", t.math("MULTIPLY", n1, 0.7), t.math("MULTIPLY", n2, 0.3))
    shade = t.math("MULTIPLY", t.math("SUBTRACT", lumps, 0.40), 5.0, clamp=True)
    heavy = t.mix(shade, tuple(c * 0.45 for c in mid), top)
    canopy = t.math("MULTIPLY", t.math("SUBTRACT", z, 0.11), 4.2, clamp=True)
    col = t.mix(canopy, base, heavy)
    lit_edge = t.math("MULTIPLY", t.math("SUBTRACT", 0.47, lumps), 9.0, clamp=True)
    edge_band = t.math("MULTIPLY", lit_edge, t.math("SUBTRACT", 1.0, t.math("MULTIPLY", z, 2.6, clamp=True)))
    col = t.mix(edge_band, col, (0.62, 0.27, 0.11))
    return t.finish(col, strength)


def clear_sky(shot, to_sun, strength=0.12, clouds=0.0):
    """Physical sky without a sun disc; the sun is a separate lamp so shadows stay controllable."""
    t = _Tree("clear_" + shot)
    sky = t.node("ShaderNodeTexSky")
    sky.sky_type = "MULTIPLE_SCATTERING"
    d = Vector(to_sun).normalized()
    sky.sun_disc = False
    sky.sun_elevation = math.asin(d.z)
    sky.sun_rotation = math.atan2(d.x, d.y)
    sky.altitude = 40.0
    sky.air_density = 1.0
    sky.aerosol_density = 1.3
    sky.ozone_density = 2.0
    col = sky.outputs[0]
    bg = t.node("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = strength
    t.link(col, bg.inputs["Color"])
    t.link(bg.outputs[0], t.out.inputs["Surface"])
    return t.world


def grey_sky(shot, horizon=(0.20, 0.19, 0.19), top=(0.035, 0.038, 0.048), strength=1.0):
    t = _Tree("grey_" + shot)
    vec, z, _ = _direction(t)
    base = t.ramp(z, [(0.0, horizon), (0.35, tuple((h + q) * 0.4 for h, q in zip(horizon, top))), (0.9, top)])
    a, b = common.shot_frames(shot)
    n = _noise(t, vec, 2.6, 9.0, 0.64, drift=((a, (0, 0, 0)), (b, (0.05, -0.2, 0.05))))
    shade = t.math("MULTIPLY", t.math("SUBTRACT", n, 0.42), 4.0, clamp=True)
    col = t.mix(t.math("MULTIPLY", shade, 0.6), base, top)
    return t.finish(col, strength)


def lightning(scene, shot, position, flashes, energy=4.0e8, color=(0.62, 0.70, 1.0)):
    """Brief point flashes far away. flashes: [(global_frame, strength 0..1)]."""
    light = bpy.data.lights.new("bolt_" + shot, "POINT")
    light.color = color
    light.shadow_soft_size = 120.0
    ob = bpy.data.objects.new("bolt_" + shot, light)
    scene.collection.objects.link(ob)
    ob.location = position
    a, b = common.shot_frames(shot)
    values = {f: 0.0 for f in range(a, b + 1)}
    for f, s in flashes:
        for k, m in enumerate((1.0, 0.25, 0.7, 0.3, 0.1)):
            if f + k in values:
                values[f + k] = max(values[f + k], s * m)
    for f, v in values.items():
        light.energy = energy * v
        light.keyframe_insert("energy", frame=f)
    return ob


def set_world(scene, world):
    scene.world = world


def light_shot(scene, shot):
    """Sky plus lamps for one shot. Returns {"exposure": stops, "events": [...]}."""
    info = {"exposure": 0.0, "events": []}
    rng = random.Random(shot)
    if shot == "S01":
        set_world(scene, ash_sky(shot))
        _sun(scene, "sun_low", (-0.52, 0.72, 0.46), 11.0, (1.0, 0.60, 0.28), 1.6)
        _area(scene, "sky_fill", (2.0, -3.0, 7.0), (0.0, 6.0, 0.0), 6.0, 520.0, (0.58, 0.60, 0.72))
        _area(scene, "cam_fill", (1.8, -3.5, 2.6), (-1.5, 4.0, 1.6), 2.0, 70.0, (1.0, 0.74, 0.52))
        _area(scene, "street_top", (0.0, 14.0, 9.0), (0.0, 14.0, 0.0), 8.0, 900.0, (1.0, 0.72, 0.48))
        info["exposure"] = 0.1
    elif shot == "S02":
        to_sun = (0.34, -0.46, 0.80)
        set_world(scene, clear_sky(shot, to_sun, strength=0.17))
        _sun(scene, "sun_am", to_sun, 5.6, (1.0, 0.85, 0.63), 0.55)
        _area(scene, "porch_bounce", (-0.3, 3.0, 0.3), (-3.0, 4.5, 1.8), 2.2, 65.0, (1.0, 0.76, 0.52), size_y=0.8)
        _area(scene, "cam_fill", (1.2, -3.0, 2.8), (-1.0, 6.0, 1.2), 2.4, 80.0, (1.0, 0.90, 0.78))
        info["exposure"] = -0.1
    elif shot in ("S04",):
        to_sun = (-0.62, -0.18, 0.66)
        set_world(scene, clear_sky(shot, to_sun, strength=0.11))
        _sun(scene, "sun_noon", to_sun, 4.8, (1.0, 0.93, 0.82), 0.55)
    elif shot == "S03":
        to_sun = (-0.18, 0.62, 0.62)
        set_world(scene, clear_sky(shot, to_sun, strength=0.12))
        _sun(scene, "sun_door", to_sun, 7.0, (1.0, 0.82, 0.58), 0.9)
        _area(scene, "door_soft", (0.8, 5.6, 1.7), (0.5, 2.5, 0.4), 1.1, 70.0, (1.0, 0.86, 0.66), size_y=1.9)
        _area(scene, "window_soft", (5.35, 3.5, 2.1), (1.0, 2.8, 0.6), 0.8, 30.0, (0.62, 0.72, 1.0))
        _area(scene, "bounce", (1.6, 1.0, 2.9), (0.3, 3.2, 0.4), 1.4, 16.0, (1.0, 0.78, 0.56))
        info["exposure"] = 0.15
    elif shot == "S05":
        set_world(scene, grey_sky(shot, (0.34, 0.26, 0.19), (0.05, 0.043, 0.04)))
        door = _area(scene, "door_dim", (0.8, 5.7, 1.8), (0.5, 2.5, 0.3), 1.1, 110.0, (1.0, 0.72, 0.45), size_y=1.9)
        fill = _area(scene, "fill_dim", (1.9, 0.5, 2.7), (0.3, 3.4, 0.3), 1.2, 14.0, (0.55, 0.62, 0.78))
        a, b = common.shot_frames(shot)
        for ob, e0, e1 in ((door, 110.0, 26.0), (fill, 16.0, 9.0)):
            ob.data.energy = e0
            ob.data.keyframe_insert("energy", frame=a)
            ob.data.energy = e1
            ob.data.keyframe_insert("energy", frame=b)
        info["exposure"] = 0.25
    elif shot == "S06":
        set_world(scene, grey_sky(shot, (0.10, 0.12, 0.17), (0.012, 0.016, 0.03)))
        dawn = _area(scene, "dawn_window", (5.5, 3.5, 2.2), (3.0, 3.2, 0.6), 0.75, 30.0, (0.46, 0.60, 1.0), size_y=0.9)
        bounce = _area(scene, "cool_bounce", (3.6, 4.9, 2.6), (2.2, 3.0, 0.8), 1.0, 3.0, (0.50, 0.62, 0.95))
        # once the lamp is out the grey morning has to carry the fallen wall on a small screen
        for ob, low, high in ((dawn, 30.0, 52.0), (bounce, 3.0, 11.0)):
            for f, energy in ((common.LAMP_OUT - 1, low), (common.LAMP_OUT + 5, high)):
                ob.data.energy = energy
                ob.data.keyframe_insert("energy", frame=f)
        # the lamp's warm throw on the painted wall, set out from the pot so the pot does not burn out
        throw = bpy.data.lights.new("lamp_throw", "POINT")
        throw.color, throw.shadow_soft_size = (1.0, 0.50, 0.17), 0.22
        holder = bpy.data.objects.new("lamp_throw", throw)
        holder.location = (3.42, 2.80, 1.12)
        scene.collection.objects.link(holder)
        flicker = random.Random(98)
        for f in range(common.SHOTS["S06"][0], common.LAMP_OUT, 3):
            throw.energy = 17.0 * flicker.uniform(0.82, 1.17)
            throw.keyframe_insert("energy", frame=f)
        throw.energy = 15.0
        throw.keyframe_insert("energy", frame=common.LAMP_OUT - 1)
        throw.energy = 0.0
        throw.keyframe_insert("energy", frame=common.LAMP_OUT)
        info["exposure"] = 0.3
    elif shot == "S07a":
        set_world(scene, grey_sky(shot, (0.46, 0.29, 0.19), (0.030, 0.028, 0.034)))
        _sun(scene, "sun_veiled", (-0.80, 0.30, 0.22), 2.2, (1.0, 0.58, 0.34), 4.0)
    elif shot == "S07b":
        set_world(scene, grey_sky(shot, (0.40, 0.26, 0.18), (0.028, 0.026, 0.032)))
        _sun(scene, "sun_veiled", (-0.78, 0.40, 0.26), 2.6, (1.0, 0.56, 0.32), 3.0)
        _area(scene, "sky_fill", (1.5, -3.0, 8.0), (0.0, 8.0, 2.0), 6.0, 120.0, (0.45, 0.50, 0.66))
    elif shot == "S08":
        to_sun = (0.74, -0.24, 0.46)
        set_world(scene, clear_sky(shot, to_sun, strength=0.13))
        _sun(scene, "sun_today", to_sun, 4.6, (1.0, 0.82, 0.58), 0.8)
        _area(scene, "soft_top", (2.6, 2.4, 4.0), (0.4, 3.2, 0.3), 2.4, 45.0, (0.86, 0.90, 1.0))
    # lightning inside the column
    if shot == "S01":
        for f, s in ((6, 0.8), (58, 0.5), (112, 1.0)):
            lightning(scene, shot, (-600.0, 6400.0, 2600.0), [(f, s)])
            info["events"].append((f, "lightning", s))
    return info
