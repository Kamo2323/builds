"""All materials. Colours are linear. Lamps and windows read one shared night value."""
from __future__ import annotations

from pathlib import Path

import bpy

import config as C

TEX = C.ASSETS / "ph" / "tex"


def night_group():
    ng = bpy.data.node_groups.get("NightFac")
    if ng:
        return ng
    ng = bpy.data.node_groups.new("NightFac", "ShaderNodeTree")
    ng.interface.new_socket("Fac", in_out="OUTPUT", socket_type="NodeSocketFloat")
    v = ng.nodes.new("ShaderNodeValue")
    v.name = "V"
    v.outputs[0].default_value = 0.0
    out = ng.nodes.new("NodeGroupOutput")
    ng.links.new(v.outputs[0], out.inputs["Fac"])
    return ng


def set_night(n):
    night_group().nodes["V"].outputs[0].default_value = float(n)


def wave_group():
    """Light that runs out across the city from each great landing, and the one from the tree that lights the night."""
    ng = bpy.data.node_groups.get("Waves")
    if ng:
        return ng
    ng = bpy.data.node_groups.new("Waves", "ShaderNodeTree")
    for nm in ("Flash", "Dim", "Lift"):
        ng.interface.new_socket(nm, in_out="OUTPUT", socket_type="NodeSocketFloat")
    vals = {}
    for nm, v in (("T", 0.0), ("Gate", 0.0), ("Lift", 0.0)):
        nd = ng.nodes.new("ShaderNodeValue")
        nd.name = nm
        nd.outputs[0].default_value = v
        vals[nm] = nd.outputs[0]
    geo = ng.nodes.new("ShaderNodeNewGeometry")
    flat = _n(ng, "ShaderNodeVectorMath", operation="MULTIPLY")
    ng.links.new(geo.outputs["Position"], flat.inputs[0])
    flat.inputs[1].default_value = (1.0, 1.0, 0.0)

    def wave(x, y, t0, speed, decay):
        dist = _n(ng, "ShaderNodeVectorMath", operation="DISTANCE")
        ng.links.new(flat.outputs[0], dist.inputs[0])
        dist.inputs[1].default_value = (x, y, 0.0)
        age = _math(ng, "SUBTRACT", _math(ng, "SUBTRACT", vals["T"], t0), _math(ng, "DIVIDE", dist.outputs["Value"], speed))
        on = _math(ng, "GREATER_THAN", age, 0.0)
        fade = _math(ng, "EXPONENT", _math(ng, "MULTIPLY", _math(ng, "MAXIMUM", age, 0.0), -decay))
        return _math(ng, "MULTIPLY", fade, on), on

    flash = None
    for x, y, t0, speed in C.WAVES:
        f, _ = wave(x, y, t0, speed, 2.6)
        flash = f if flash is None else _math(ng, "MAXIMUM", flash, f)
    x, y, t0, speed = C.NIGHT_WAVE
    f, on = wave(x, y, t0, speed, 1.8)
    flash = _math(ng, "MAXIMUM", flash, _math(ng, "MULTIPLY", f, vals["Gate"]))
    dim = _math(ng, "SUBTRACT", 1.0, _math(ng, "MULTIPLY", _math(ng, "MULTIPLY", vals["Gate"], 0.9),
                                           _math(ng, "SUBTRACT", 1.0, on)))
    out = ng.nodes.new("NodeGroupOutput")
    ng.links.new(flash, out.inputs["Flash"])
    ng.links.new(dim, out.inputs["Dim"])
    ng.links.new(vals["Lift"], out.inputs["Lift"])
    return ng


def set_fx_time(t):
    g = wave_group()
    g.nodes["T"].outputs[0].default_value = 1000.0
    g.nodes["Gate"].outputs[0].default_value = 0.0
    g.nodes["Lift"].outputs[0].default_value = 0.0


def _waved(nt, strength, flash=0.0, lift=0.0):
    """Emission that waits for the night wave, flashes as any wave passes and burns brighter for the lift-off."""
    g = _n(nt, "ShaderNodeGroup")
    g.node_tree = wave_group()
    s = _math(nt, "MULTIPLY", strength, g.outputs["Dim"])
    s = _math(nt, "ADD", s, _math(nt, "MULTIPLY", g.outputs["Flash"], flash))
    if lift:
        s = _math(nt, "ADD", s, _math(nt, "MULTIPLY", g.outputs["Lift"], lift))
    return s


def _new(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    return m, nt, out


def _n(nt, typ, **props):
    nd = nt.nodes.new(typ)
    for k, v in props.items():
        setattr(nd, k, v)
    return nd


def _math(nt, op, a=None, b=None, clamp=False):
    nd = _n(nt, "ShaderNodeMath", operation=op, use_clamp=clamp)
    for i, v in enumerate((a, b)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            nd.inputs[i].default_value = v
        else:
            nt.links.new(v, nd.inputs[i])
    return nd.outputs[0]


def _mix_rgb(nt, blend, fac, a, b):
    nd = _n(nt, "ShaderNodeMix", data_type="RGBA", blend_type=blend)
    for sock, v in ((0, fac), (6, a), (7, b)):
        if isinstance(v, (int, float)):
            nd.inputs[sock].default_value = v
        elif isinstance(v, (tuple, list)):
            nd.inputs[sock].default_value = (*v[:3], 1.0)
        else:
            nt.links.new(v, nd.inputs[sock])
    return nd.outputs[2]


def _coords(nt, scale, obj=True):
    tc = _n(nt, "ShaderNodeTexCoord")
    mp = _n(nt, "ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (scale, scale, scale)
    nt.links.new(tc.outputs["Object" if obj else "Generated"], mp.inputs["Vector"])
    return mp.outputs["Vector"]


def _noise(nt, vec, scale, detail=3.0, rough=0.55, w=None):
    nd = _n(nt, "ShaderNodeTexNoise", noise_dimensions="4D" if w is not None else "3D")
    nd.inputs["Scale"].default_value = scale
    nd.inputs["Detail"].default_value = detail
    nd.inputs["Roughness"].default_value = rough
    if vec is not None:
        nt.links.new(vec, nd.inputs["Vector"])
    if w is not None:
        nt.links.new(w, nd.inputs["W"])
    return nd.outputs["Fac"]


def _variation(nt, color_socket, island=0.0, obj=0.0, hue=0.0):
    """Tint each tile/plank (island) and each instance (object) a little differently."""
    out = color_socket
    if island:
        geo = _n(nt, "ShaderNodeNewGeometry")
        v = _math(nt, "SUBTRACT", geo.outputs["Random Per Island"], 0.5)
        v = _math(nt, "ADD", _math(nt, "MULTIPLY", v, 2 * island), 1.0)
        hsv = _n(nt, "ShaderNodeHueSaturation")
        nt.links.new(out, hsv.inputs["Color"])
        nt.links.new(v, hsv.inputs["Value"])
        out = hsv.outputs["Color"]
    if obj or hue:
        oi = _n(nt, "ShaderNodeObjectInfo")
        v = _math(nt, "SUBTRACT", oi.outputs["Random"], 0.5)
        hsv = _n(nt, "ShaderNodeHueSaturation")
        nt.links.new(out, hsv.inputs["Color"])
        nt.links.new(_math(nt, "ADD", _math(nt, "MULTIPLY", v, 2 * obj), 1.0), hsv.inputs["Value"])
        nt.links.new(_math(nt, "ADD", _math(nt, "MULTIPLY", v, hue), 0.5), hsv.inputs["Hue"])
        out = hsv.outputs["Color"]
    return out


def solid(name, color, rough=0.5, metal=0.0, coat=0.0, spec=0.5, island=0.0, obj=0.0, hue=0.0,
          noise=0.0, noise_scale=1.5, bump=0.0, bump_scale=18.0, emit=None, day=0.0, night=0.0, flash=0.0, lift=0.0,
          bevel=0.0, rooms=0.0):
    m, nt, out = _new(name)
    b = _n(nt, "ShaderNodeBsdfPrincipled")
    nt.links.new(b.outputs[0], out.inputs["Surface"])
    rgb = _n(nt, "ShaderNodeRGB")
    rgb.outputs[0].default_value = (*color, 1)
    col = rgb.outputs[0]
    if noise:
        fac = _noise(nt, _coords(nt, 1.0), noise_scale, 4.0, 0.6)
        v = _math(nt, "ADD", _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", fac, 0.5), 2 * noise), 1.0)
        hsv = _n(nt, "ShaderNodeHueSaturation")
        nt.links.new(col, hsv.inputs["Color"])
        nt.links.new(v, hsv.inputs["Value"])
        col = hsv.outputs["Color"]
    col = _variation(nt, col, island, obj, hue)
    nt.links.new(col, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Coat Roughness"].default_value = 0.08
    b.inputs["Specular IOR Level"].default_value = spec
    if bump:
        h = _noise(nt, _coords(nt, 1.0), bump_scale, 3.0, 0.6)
        bp = _n(nt, "ShaderNodeBump")
        bp.inputs["Strength"].default_value = bump
        bp.inputs["Distance"].default_value = 0.03
        nt.links.new(h, bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    if bevel:
        bv = _n(nt, "ShaderNodeBevel", samples=4)
        bv.inputs["Radius"].default_value = bevel
        if bump:
            nt.links.new(bv.outputs["Normal"], bp.inputs["Normal"])
        else:
            nt.links.new(bv.outputs["Normal"], b.inputs["Normal"])
    if emit is not None:
        b.inputs["Emission Color"].default_value = (*emit, 1)
        ng = _n(nt, "ShaderNodeGroup")
        ng.node_tree = night_group()
        s = _math(nt, "ADD", day, _math(nt, "MULTIPLY", ng.outputs["Fac"], night - day))
        if flash or lift:
            s = _waved(nt, s, flash, lift)
        if rooms:                               # some rooms bright, some dim: something is going on behind the paper
            geo = _n(nt, "ShaderNodeNewGeometry")
            cell = _n(nt, "ShaderNodeVectorMath", operation="SNAP")
            nt.links.new(geo.outputs["Position"], cell.inputs[0])
            cell.inputs[1].default_value = (rooms, rooms, rooms * 1.6)
            wn = _n(nt, "ShaderNodeTexWhiteNoise", noise_dimensions="3D")
            nt.links.new(cell.outputs[0], wn.inputs["Vector"])
            v = _math(nt, "ADD", 0.22, _math(nt, "MULTIPLY", _math(nt, "POWER", wn.outputs["Value"], 2.0), 2.0))
            s = _math(nt, "MULTIPLY", s, v)
        nt.links.new(s, b.inputs["Emission Strength"])
    return m


def _image(nt, path, vec, non_color=False):
    nd = _n(nt, "ShaderNodeTexImage", projection="BOX", projection_blend=0.25)
    img = bpy.data.images.load(str(path), check_existing=True)
    if non_color:
        img.colorspace_settings.name = "Non-Color"
    nd.image = img
    nt.links.new(vec, nd.inputs["Vector"])
    return nd.outputs["Color"]


def textured(name, folder, size=2.0, tint=(1, 1, 1), tint_mode="MULTIPLY", gain=1.0, sat=1.0, rough=1.0,
             bump=0.6, bump_dist=0.04, island=0.0, obj=0.0, coat=0.0, flash=0.0, moss=0.0):
    """Box-projected Poly Haven texture, `size` metres per repeat."""
    m, nt, out = _new(name)
    b = _n(nt, "ShaderNodeBsdfPrincipled")
    nt.links.new(b.outputs[0], out.inputs["Surface"])
    vec = _coords(nt, 1.0 / size)
    d = TEX / folder
    col = _image(nt, next(d.glob("diff.*")), vec)
    hsv = _n(nt, "ShaderNodeHueSaturation")
    hsv.inputs["Saturation"].default_value = sat
    hsv.inputs["Value"].default_value = gain
    nt.links.new(col, hsv.inputs["Color"])
    col = _mix_rgb(nt, tint_mode, 1.0, hsv.outputs["Color"], tint)
    col = _variation(nt, col, island, obj)
    if moss:                                    # green settles on what faces up, in patches
        geo = _n(nt, "ShaderNodeNewGeometry")
        sn = _n(nt, "ShaderNodeSeparateXYZ")
        nt.links.new(geo.outputs["Normal"], sn.inputs[0])
        patch = _noise(nt, geo.outputs["Position"], 0.32, 5.0, 0.65)
        grow = _math(nt, "ADD", _math(nt, "MULTIPLY", sn.outputs["Z"], 0.35), _math(nt, "SUBTRACT", patch, 0.5))
        fac = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", grow, 7.0, clamp=True), moss)
        col = _mix_rgb(nt, "MIX", fac, col, (0.045, 0.12, 0.012))
    nt.links.new(col, b.inputs["Base Color"])
    r = _image(nt, next(d.glob("rough.*")), vec, True)
    sep = _n(nt, "ShaderNodeSeparateColor")
    nt.links.new(r, sep.inputs["Color"])
    nt.links.new(_math(nt, "MULTIPLY", sep.outputs[0], rough, clamp=True), b.inputs["Roughness"])
    disp = sorted(d.glob("disp.*"))
    if bump and disp:
        h = _image(nt, disp[0], vec, True)
        sh = _n(nt, "ShaderNodeSeparateColor")
        nt.links.new(h, sh.inputs["Color"])
        bp = _n(nt, "ShaderNodeBump")
        bp.inputs["Strength"].default_value = bump
        bp.inputs["Distance"].default_value = bump_dist
        nt.links.new(sh.outputs[0], bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Coat Roughness"].default_value = 0.06
    if flash:                                   # walls catch the passing light
        b.inputs["Emission Color"].default_value = (1.0, 0.55, 0.22, 1)
        g = _n(nt, "ShaderNodeGroup")
        g.node_tree = wave_group()
        nt.links.new(_math(nt, "MULTIPLY", g.outputs["Flash"], flash), b.inputs["Emission Strength"])
    return m


def foliage(name, c_a, c_b, trans=0.4, rough=0.55, obj=0.0, hue=0.0, glow=None, glow_night=0.0, glow_day=0.0):
    """Leaves and petals: diffuse plus translucency, colour drawn per island from a two-tone ramp."""
    m, nt, out = _new(name)
    geo = _n(nt, "ShaderNodeNewGeometry")
    ramp = _n(nt, "ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (*c_a, 1)
    ramp.color_ramp.elements[1].color = (*c_b, 1)
    nt.links.new(geo.outputs["Random Per Island"], ramp.inputs["Fac"])
    col = _variation(nt, ramp.outputs["Color"], 0.0, obj, hue)
    b = _n(nt, "ShaderNodeBsdfPrincipled")
    nt.links.new(col, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough
    b.inputs["Specular IOR Level"].default_value = 0.25
    if glow is not None:
        b.inputs["Emission Color"].default_value = (*glow, 1)
        ng = _n(nt, "ShaderNodeGroup")
        ng.node_tree = night_group()
        s = _math(nt, "ADD", glow_day, _math(nt, "MULTIPLY", ng.outputs["Fac"], glow_night - glow_day))
        nt.links.new(s, b.inputs["Emission Strength"])
    tl = _n(nt, "ShaderNodeBsdfTranslucent")
    nt.links.new(col, tl.inputs["Color"])
    mix = _n(nt, "ShaderNodeMixShader")
    mix.inputs["Fac"].default_value = trans
    nt.links.new(b.outputs[0], mix.inputs[1])
    nt.links.new(tl.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    return m


def paper(name, color, day=0.0, night=0.0, emit=(1.0, 0.62, 0.3), trans=0.55, fiber=0.08, flash=0.0, lift=0.0):
    """Washi: lets sunlight through, glows from inside at night."""
    m, nt, out = _new(name)
    rgb = _n(nt, "ShaderNodeRGB")
    rgb.outputs[0].default_value = (*color, 1)
    fac = _noise(nt, _coords(nt, 1.0), 60.0, 4.0, 0.7)
    v = _math(nt, "ADD", _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", fac, 0.5), 2 * fiber), 1.0)
    hsv = _n(nt, "ShaderNodeHueSaturation")
    nt.links.new(rgb.outputs[0], hsv.inputs["Color"])
    nt.links.new(v, hsv.inputs["Value"])
    d = _n(nt, "ShaderNodeBsdfDiffuse")
    nt.links.new(hsv.outputs["Color"], d.inputs["Color"])
    tl = _n(nt, "ShaderNodeBsdfTranslucent")
    nt.links.new(hsv.outputs["Color"], tl.inputs["Color"])
    mix = _n(nt, "ShaderNodeMixShader")
    mix.inputs["Fac"].default_value = trans
    nt.links.new(d.outputs[0], mix.inputs[1])
    nt.links.new(tl.outputs[0], mix.inputs[2])
    em = _n(nt, "ShaderNodeEmission")
    em.inputs["Color"].default_value = (*emit, 1)
    ng = _n(nt, "ShaderNodeGroup")
    ng.node_tree = night_group()
    s = _math(nt, "ADD", day, _math(nt, "MULTIPLY", ng.outputs["Fac"], night - day))
    if flash or lift:
        s = _waved(nt, s, flash, lift)
    nt.links.new(_math(nt, "MULTIPLY", s, v), em.inputs["Strength"])
    add = _n(nt, "ShaderNodeAddShader")
    nt.links.new(mix.outputs[0], add.inputs[0])
    nt.links.new(em.outputs[0], add.inputs[1])
    nt.links.new(add.outputs[0], out.inputs["Surface"])
    return m


def emitter(name, color, day, night, obj=0.0):
    m, nt, out = _new(name)
    em = _n(nt, "ShaderNodeEmission")
    em.inputs["Color"].default_value = (*color, 1)
    ng = _n(nt, "ShaderNodeGroup")
    ng.node_tree = night_group()
    s = _math(nt, "ADD", day, _math(nt, "MULTIPLY", ng.outputs["Fac"], night - day))
    if obj:
        oi = _n(nt, "ShaderNodeObjectInfo")
        s = _math(nt, "MULTIPLY", s, _math(nt, "ADD", 1.0 - obj, _math(nt, "MULTIPLY", oi.outputs["Random"], 2 * obj)))
    nt.links.new(s, em.inputs["Strength"])
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    return m


def water(name, deep, ripple=0.08, scale=1.0):
    """Turquoise canal: dark tinted body, sharp reflections, two layers of moving ripples."""
    m, nt, out = _new(name)
    b = _n(nt, "ShaderNodeBsdfPrincipled")
    nt.links.new(b.outputs[0], out.inputs["Surface"])
    geo = _n(nt, "ShaderNodeNewGeometry")
    t = _n(nt, "ShaderNodeValue")
    t.name = "T"
    pos = geo.outputs["Position"]

    def mapped(sx, sy):
        mp = _n(nt, "ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (sx * scale, sy * scale, scale)
        nt.links.new(pos, mp.inputs["Vector"])
        return mp.outputs["Vector"]

    big = _noise(nt, mapped(0.11, 0.07), 1.0, 2.0, 0.5, w=_math(nt, "MULTIPLY", t.outputs[0], 0.35))
    small = _noise(nt, mapped(0.9, 0.7), 1.0, 2.0, 0.5, w=_math(nt, "MULTIPLY", t.outputs[0], 0.9))
    mid = _noise(nt, mapped(0.33, 0.24), 1.0, 2.0, 0.5, w=_math(nt, "MULTIPLY", t.outputs[0], 0.6))
    h = _math(nt, "ADD", _math(nt, "ADD", big, _math(nt, "MULTIPLY", mid, 0.42)), _math(nt, "MULTIPLY", small, 0.17))
    bp = _n(nt, "ShaderNodeBump")
    bp.inputs["Strength"].default_value = 1.0
    bp.inputs["Distance"].default_value = ripple * 6
    nt.links.new(h, bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    # caustic-like shimmer in the body colour
    vor = _n(nt, "ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE", voronoi_dimensions="4D")
    vor.inputs["Scale"].default_value = 1.0
    nt.links.new(mapped(0.16, 0.16), vor.inputs["Vector"])
    nt.links.new(_math(nt, "MULTIPLY", t.outputs[0], 0.25), vor.inputs["W"])
    caus = _math(nt, "POWER", _math(nt, "SUBTRACT", 1.0, _math(nt, "MULTIPLY", vor.outputs["Distance"], 3.5, clamp=True)), 3.0)
    patch = _noise(nt, mapped(0.018, 0.018), 1.0, 2.0, 0.5)
    col = _mix_rgb(nt, "MIX", _math(nt, "MULTIPLY", _math(nt, "SUBTRACT", patch, 0.35), 2.2, clamp=True),
                   tuple(deep), tuple(c * 2.3 for c in deep))
    col = _mix_rgb(nt, "ADD", _math(nt, "MULTIPLY", caus, 0.09), col, tuple(min(1.0, c * 3 + 0.05) for c in deep))
    nt.links.new(col, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.035
    b.inputs["IOR"].default_value = 1.45
    b.inputs["Specular IOR Level"].default_value = 0.75
    b.inputs["Coat Weight"].default_value = 0.0
    b.inputs["Coat Roughness"].default_value = 0.02
    nt.links.new(bp.outputs["Normal"], b.inputs["Coat Normal"])
    return m


def set_water_time(t):
    for m in bpy.data.materials:
        if m.name.startswith("water") and m.node_tree and "T" in m.node_tree.nodes:
            m.node_tree.nodes["T"].outputs[0].default_value = float(t)


def windowed_tower(name, glass, frame_col, floor_h=3.2, bay=1.6, night=3.2):
    """Curtain wall drawn in the shader: floor bands, mullions, and per-window night lights."""
    m, nt, out = _new(name)
    b = _n(nt, "ShaderNodeBsdfPrincipled")
    nt.links.new(b.outputs[0], out.inputs["Surface"])
    tc = _n(nt, "ShaderNodeTexCoord")
    sep = _n(nt, "ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs[0])
    zf = _math(nt, "DIVIDE", sep.outputs["Z"], floor_h)
    # angle-ish coordinate so round towers get even bays
    hor = _math(nt, "ADD", sep.outputs["X"], sep.outputs["Y"])
    hf = _math(nt, "DIVIDE", hor, bay)
    fz = _math(nt, "FRACT", zf)
    fh = _math(nt, "FRACT", hf)
    band = _math(nt, "LESS_THAN", fz, 0.18)
    mull = _math(nt, "LESS_THAN", fh, 0.09)
    frame = _math(nt, "MAXIMUM", band, mull)
    col = _mix_rgb(nt, "MIX", frame, tuple(glass), tuple(frame_col))
    col = _variation(nt, col, 0.0, 0.1)
    nt.links.new(col, b.inputs["Base Color"])
    nt.links.new(_math(nt, "ADD", 0.06, _math(nt, "MULTIPLY", frame, 0.4)), b.inputs["Roughness"])
    nt.links.new(_math(nt, "ADD", 0.55, _math(nt, "MULTIPLY", frame, -0.55)), b.inputs["Metallic"])
    wn = _n(nt, "ShaderNodeTexWhiteNoise", noise_dimensions="2D")
    cmb = _n(nt, "ShaderNodeCombineXYZ")
    nt.links.new(_math(nt, "FLOOR", hf), cmb.inputs["X"])
    nt.links.new(_math(nt, "FLOOR", zf), cmb.inputs["Y"])
    nt.links.new(cmb.outputs[0], wn.inputs["Vector"])
    lit = _math(nt, "GREATER_THAN", wn.outputs["Value"], 0.45)
    lit = _math(nt, "MULTIPLY", lit, _math(nt, "SUBTRACT", 1.0, frame))
    ng = _n(nt, "ShaderNodeGroup")
    ng.node_tree = night_group()
    strength = _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", lit, ng.outputs["Fac"]),
                     _math(nt, "MULTIPLY", wn.outputs["Value"], night))
    warm = _mix_rgb(nt, "MIX", _math(nt, "GREATER_THAN", wn.outputs["Value"], 0.86), (1.0, 0.55, 0.2), (0.35, 0.75, 1.0))
    nt.links.new(warm, b.inputs["Emission Color"])
    g = _n(nt, "ShaderNodeGroup")
    g.node_tree = wave_group()
    strength = _math(nt, "MULTIPLY", strength, g.outputs["Dim"])
    strength = _math(nt, "ADD", strength, _math(nt, "MULTIPLY", _math(nt, "MULTIPLY", g.outputs["Flash"], 2.6), lit))
    nt.links.new(strength, b.inputs["Emission Strength"])
    return m


def build_all():
    # lacquer and metal
    solid("lacquer", (0.62, 0.045, 0.012), rough=0.32, coat=0.5, island=0.1, noise=0.22, noise_scale=0.7, bevel=0.14)
    solid("lacquer_deep", (0.33, 0.012, 0.012), rough=0.3, coat=0.5, island=0.1)
    solid("lacquer_black", (0.006, 0.005, 0.006), rough=0.18, coat=0.6, bevel=0.14)
    solid("gold", (1.0, 0.64, 0.22), rough=0.22, metal=1.0, noise=0.15, noise_scale=2.0)
    solid("gold_soft", (0.9, 0.62, 0.28), rough=0.42, metal=1.0, island=0.15)
    solid("bronze", (0.22, 0.12, 0.06), rough=0.4, metal=1.0, noise=0.3)
    solid("iron", (0.018, 0.017, 0.018), rough=0.52, metal=0.7, bump=0.5, bump_scale=60)
    solid("white_metal", (0.78, 0.8, 0.82), rough=0.18, metal=0.55, coat=0.4)
    solid("cap_white", (0.82, 0.78, 0.68), rough=0.6, island=0.08)
    solid("ink", (0.008, 0.008, 0.01), rough=0.55)
    # roof tiles, glazed
    for nm, col, rg, metal in (("teal", (0.010, 0.105, 0.115), 0.24, 0.1), ("indigo", (0.016, 0.034, 0.125), 0.22, 0.15),
                               ("charcoal", (0.040, 0.050, 0.068), 0.30, 0.25), ("copper", (0.018, 0.130, 0.130), 0.35, 0.15),
                               ("gold", (0.46, 0.27, 0.055), 0.30, 0.85), ("plum", (0.022, 0.024, 0.095), 0.24, 0.15),
                               ("red", (0.012, 0.050, 0.110), 0.26, 0.15)):
        solid(f"tile_{nm}", col, rough=rg, metal=metal, coat=0.35, island=0.22, noise=0.16, noise_scale=0.35)
    # walls and wood
    textured("plaster_white", "white_plaster_02", size=3.0, gain=0.95, sat=0.4, tint=(1.0, 0.95, 0.86), bump=0.3, obj=0.04, flash=0.3)
    textured("plaster_ochre", "white_plaster_02", size=3.0, tint=(0.78, 0.64, 0.45), bump=0.3, obj=0.08, flash=0.35)
    textured("plaster_indigo", "white_plaster_02", size=3.0, tint=(0.07, 0.13, 0.34), bump=0.3, obj=0.1)
    textured("plaster_rose", "white_plaster_02", size=3.0, tint=(0.74, 0.62, 0.55), bump=0.3, obj=0.08, flash=0.35)
    textured("plaster_jade", "white_plaster_02", size=3.0, tint=(0.24, 0.34, 0.38), bump=0.3, obj=0.08, flash=0.35)
    textured("wood_dark", "japanese_cedar_planks", size=1.8, tint=(0.34, 0.2, 0.13), sat=1.1, rough=0.85, island=0.18)
    textured("wood_mid", "japanese_cedar_planks", size=1.8, tint=(0.78, 0.55, 0.38), rough=0.8, island=0.15)
    textured("wood_hinoki", "hinoki_planks", size=1.6, gain=1.05, rough=0.7, island=0.1)
    textured("wood_cherry", "lacquered_cherry_wood", size=1.1, gain=0.8, sat=1.15, rough=0.45, coat=0.5, bump=0.1)
    textured("stone_wall", "japanese_stone_wall", size=4.0, gain=1.05, bump=1.0, bump_dist=0.25, moss=0.75)
    textured("stone_paving", "cobblestone_floor_08", size=4.0, gain=1.15, tint=(1.0, 0.93, 0.84), bump=0.6, bump_dist=0.08)
    textured("stone_plain", "rock_face_03", size=2.5, gain=1.2, sat=0.6, bump=0.8, bump_dist=0.1, moss=0.6)
    textured("cliff", "rock_face_03", size=7.0, gain=1.05, sat=0.9, tint=(0.80, 0.70, 0.66), bump=1.0, bump_dist=0.6, moss=0.8)
    textured("moss", "mossy_rock", size=6.0, gain=1.0, sat=1.2, tint=(0.75, 0.95, 0.55), bump=0.8, bump_dist=0.25)
    textured("gravel", "gravel_floor_02", size=3.0, gain=1.3, sat=0.5, bump=0.7, bump_dist=0.03)
    textured("bark", "sakura_bark", size=3.2, gain=2.2, sat=1.0, tint=(0.80, 0.60, 0.52), bump=1.0, bump_dist=0.5, moss=0.3)
    textured("bark_small", "japanese_zelkova_bark", size=1.0, tint=(0.6, 0.45, 0.4), bump=0.8, bump_dist=0.06)
    solid("forest_floor", (0.030, 0.095, 0.040), rough=0.92, noise=0.75, noise_scale=0.035, hue=0.0, bump=0.6, bump_scale=0.45)
    solid("straw_dark", (0.16, 0.10, 0.035), rough=0.8, island=0.2)
    solid("straw", (0.38, 0.26, 0.095), rough=0.75, bump=0.8, bump_scale=30, island=0.2, noise=0.25, noise_scale=3.0)
    # foliage
    foliage("petal", (0.93, 0.60, 0.65), (0.99, 0.85, 0.86), trans=0.52, obj=0.05, glow=(1.0, 0.56, 0.56), glow_night=0.055, glow_day=0.022)
    foliage("petal_white", (0.98, 0.83, 0.85), (1.0, 0.97, 0.96), trans=0.52, obj=0.03, glow=(1.0, 0.78, 0.74), glow_night=0.07, glow_day=0.03)
    foliage("wisteria", (0.30, 0.13, 0.66), (0.66, 0.48, 0.95), trans=0.42, obj=0.06, glow=(0.55, 0.30, 1.0), glow_night=0.14)
    foliage("petal_deep", (0.84, 0.42, 0.52), (0.96, 0.66, 0.71), trans=0.45, obj=0.05, glow=(1.0, 0.26, 0.34), glow_night=0.05, glow_day=0.008)
    foliage("flower_heart", (0.85, 0.42, 0.04), (0.75, 0.12, 0.10), trans=0.2)
    foliage("leaf_green", (0.028, 0.16, 0.025), (0.14, 0.38, 0.04), trans=0.35, obj=0.18, hue=0.04)
    foliage("leaf_pine", (0.008, 0.065, 0.035), (0.04, 0.17, 0.06), trans=0.15, obj=0.15)
    foliage("leaf_maple", (0.34, 0.016, 0.010), (0.55, 0.070, 0.012), trans=0.45, obj=0.15, hue=0.02)
    foliage("leaf_gold", (0.40, 0.22, 0.025), (0.62, 0.42, 0.07), trans=0.45, obj=0.12)
    foliage("leaf_young", (0.30, 0.10, 0.03), (0.50, 0.28, 0.05), trans=0.4)
    foliage("leaf_willow", (0.10, 0.30, 0.03), (0.34, 0.52, 0.07), trans=0.45, obj=0.1)
    foliage("wisteria", (0.16, 0.07, 0.52), (0.55, 0.36, 0.85), trans=0.45, obj=0.1, glow=(0.4, 0.2, 1.0), glow_night=0.25)
    # paper and lamps
    paper("shoji", (0.88, 0.82, 0.68), day=0.16, night=1.6, flash=1.6, lift=0.8)
    paper("shoji_lit", (0.95, 0.72, 0.42), day=1.7, night=2.6, emit=(1.0, 0.52, 0.16), trans=0.3)
    solid("washi_day", (0.90, 0.88, 0.80), rough=0.8)
    paper("andon", (0.9, 0.8, 0.6), day=1.4, night=3.0, trans=0.3)
    paper("lantern_red", (0.72, 0.05, 0.018), day=0.45, night=4.6, emit=(1.0, 0.09, 0.02), trans=0.3, fiber=0.05, flash=4.0, lift=1.5)
    paper("lantern_white", (0.92, 0.84, 0.66), day=0.35, night=3.4, emit=(1.0, 0.56, 0.2), trans=0.3, fiber=0.05, flash=3.5, lift=1.2)
    paper("lantern_sky", (0.95, 0.6, 0.25), day=1.5, night=4.2, emit=(1.0, 0.33, 0.05), trans=0.2, fiber=0.1)
    solid("window_glow", (0.015, 0.022, 0.03), rough=0.08, spec=0.8, emit=(1.0, 0.50, 0.14), day=0.55, night=2.8, obj=0.0, island=0.0, flash=6.0, lift=2.6, rooms=1.1)
    solid("window_glow_cool", (0.012, 0.03, 0.04), rough=0.08, spec=0.8, emit=(0.2, 0.75, 1.0), day=0.2, night=2.6, flash=3.0, lift=0.8)
    emitter("light_warm", (1.0, 0.55, 0.18), 0.4, 7.0)
    emitter("neon_pink", (1.0, 0.06, 0.36), 0.8, 15.0)
    emitter("neon_cyan", (0.03, 0.72, 1.0), 0.8, 13.0)
    emitter("neon_gold", (1.0, 0.52, 0.06), 0.8, 11.0)
    emitter("neon_violet", (0.38, 0.10, 1.0), 0.8, 18.0)
    emitter("neon_green", (0.08, 1.0, 0.45), 0.6, 8.0)
    emitter("neon_white", (0.9, 0.93, 1.0), 0.8, 9.0)
    emitter("beacon", (1.0, 0.75, 0.35), 3.0, 20.0)
    # fabric
    solid("fabric_red", (0.55, 0.016, 0.01), rough=0.85, bump=0.25, bump_scale=90, noise=0.1)
    solid("fabric_indigo", (0.012, 0.028, 0.16), rough=0.85, bump=0.25, bump_scale=90, noise=0.1)
    solid("fabric_white", (0.82, 0.78, 0.68), rough=0.85, bump=0.25, bump_scale=90)
    solid("fabric_yellow", (0.70, 0.48, 0.16), rough=0.85, bump=0.25, bump_scale=90)
    solid("fabric_jade", (0.02, 0.28, 0.20), rough=0.85, bump=0.25, bump_scale=90)
    foliage("parasol_red", (0.65, 0.02, 0.012), (0.72, 0.035, 0.015), trans=0.45)
    # water and glass
    water("water", (0.0, 0.052, 0.072), ripple=0.085)
    windowed_tower("tower_glass_teal", (0.012, 0.10, 0.12), (0.62, 0.5, 0.34))
    windowed_tower("tower_glass_white", (0.04, 0.09, 0.16), (0.8, 0.76, 0.7), floor_h=3.6, bay=2.2)
    windowed_tower("tower_glass_red", (0.05, 0.05, 0.08), (0.50, 0.05, 0.02), floor_h=3.0, bay=1.4)
    solid("glass_dark", (0.02, 0.06, 0.08), rough=0.04, metal=0.7)
