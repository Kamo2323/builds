"""Builds every material in the game: the parameter collection, the master shaders and one instance per key.

Run inside the Unreal editor (tools/ue/run_all.py does it). Master shaders are small node graphs around
HLSL custom nodes, so the whole look is readable here rather than hidden in binary assets.
"""
import importlib
import os
import sys

import unreal

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "common"))
import materials_def
importlib.reload(materials_def)

MAT = "/Game/EyesDown/Materials"
TEX = "/Game/EyesDown/Textures"
MEL = unreal.MaterialEditingLibrary
AT = unreal.AssetToolsHelpers.get_asset_tools()

F1 = unreal.CustomMaterialOutputType.CMOT_FLOAT1
F2 = unreal.CustomMaterialOutputType.CMOT_FLOAT2
F3 = unreal.CustomMaterialOutputType.CMOT_FLOAT3
P = unreal.MaterialProperty


def tex(name):
    asset = unreal.load_asset(f"{TEX}/{name}")
    if asset is None:
        raise RuntimeError(f"texture {name} was not imported")
    return asset


def fresh(name, factory, cls):
    path = f"{MAT}/{name}"
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        unreal.EditorAssetLibrary.delete_asset(path)
    return AT.create_asset(name, MAT, cls, factory)


# ------------------------------------------------------------------ parameter collection
def make_collection():
    mpc = fresh("MPC_World", unreal.MaterialParameterCollectionFactoryNew(), unreal.MaterialParameterCollection)
    scalars = []
    for name, value in (("WorldTime", 11.0), ("RealTime", 0.0), ("Freeze", 0.0), ("ReleaseAge", 100.0), ("Lightning", 0.0), ("EyePupil", 0.5), ("EyeGlow", 1.0), ("Rain", 1.0)):
        p = unreal.CollectionScalarParameter()
        p.set_editor_property("parameter_name", name)
        p.set_editor_property("default_value", value)
        scalars.append(p)
    vectors = []
    for name in ["ViewPos"] + [f"Ripple{i}" for i in range(8)]:
        p = unreal.CollectionVectorParameter()
        p.set_editor_property("parameter_name", name)
        p.set_editor_property("default_value", unreal.LinearColor(0, 0, -1000, 0))
        vectors.append(p)
    # the eye: centre and radius in cm, then gaze direction and how far the lids are shut
    for name, value in (("EyeCentre", (9000.0, 0.0, 3300.0, 1300.0)), ("EyeGaze", (-1.0, 0.0, 0.0, 0.0))):
        p = unreal.CollectionVectorParameter()
        p.set_editor_property("parameter_name", name)
        p.set_editor_property("default_value", unreal.LinearColor(*value))
        vectors.append(p)
    mpc.set_editor_property("scalar_parameters", scalars)
    mpc.set_editor_property("vector_parameters", vectors)
    unreal.EditorAssetLibrary.save_loaded_asset(mpc)
    return mpc


# ------------------------------------------------------------------ graph helpers
class Graph:
    def __init__(self, name, mpc, **props):
        self.m = fresh(name, unreal.MaterialFactoryNew(), unreal.Material)
        self.mpc = mpc
        self.n = 0
        for key, value in dict(used_with_instanced_static_meshes=True, used_with_nanite=True).items():
            self.m.set_editor_property(key, value)
        for key, value in props.items():
            self.m.set_editor_property(key, value)

    def node(self, cls, **props):
        self.n += 1
        e = MEL.create_material_expression(self.m, cls, -900 + (self.n % 4) * 160, (self.n // 4) * 150)
        for key, value in props.items():
            e.set_editor_property(key, value)
        return e

    def scalar(self, name, value):
        return self.node(unreal.MaterialExpressionScalarParameter, parameter_name=name, default_value=float(value))

    def vector(self, name, value):
        v = list(value) + [1.0] * (4 - len(value))
        e = self.node(unreal.MaterialExpressionVectorParameter, parameter_name=name, default_value=unreal.LinearColor(*v))
        m = self.node(unreal.MaterialExpressionComponentMask, r=True, g=True, b=True, a=False)
        MEL.connect_material_expressions(e, "", m, "")
        return m

    def vector4(self, name, value):
        e = self.node(unreal.MaterialExpressionVectorParameter, parameter_name=name, default_value=unreal.LinearColor(*value))
        app = self.node(unreal.MaterialExpressionAppendVector)
        MEL.connect_material_expressions(e, "", app, "A")
        MEL.connect_material_expressions(e, "A", app, "B")
        return app

    def texobj(self, name, asset_name, kind="color"):
        sampler = dict(color=unreal.MaterialSamplerType.SAMPLERTYPE_COLOR, normal=unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL,
                       masks=unreal.MaterialSamplerType.SAMPLERTYPE_MASKS,
                       linear=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)[kind]
        return self.node(unreal.MaterialExpressionTextureObjectParameter, parameter_name=name, texture=tex(asset_name),
                         sampler_type=sampler)

    def world(self, name):
        return self.node(unreal.MaterialExpressionCollectionParameter, collection=self.mpc, parameter_name=name)

    def wpos(self, no_offsets=False):
        e = self.node(unreal.MaterialExpressionWorldPosition)
        if no_offsets:
            e.set_editor_property("world_position_shader_offset", unreal.WorldPositionIncludedOffsets.WPT_EXCLUDE_ALL_SHADER_OFFSETS)
        return e

    def normal(self):
        return self.node(unreal.MaterialExpressionVertexNormalWS)

    def uv(self, index=0):
        return self.node(unreal.MaterialExpressionTextureCoordinate, coordinate_index=index)

    def camera(self):
        return self.node(unreal.MaterialExpressionCameraPositionWS)

    def pixel_depth(self):
        return self.node(unreal.MaterialExpressionPixelDepth)

    def transform(self, source_node, src, dst, position=True):
        W = unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_WORLD
        L = unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_LOCAL
        I = unreal.MaterialPositionTransformSource.TRANSFORMPOSSOURCE_INSTANCE
        spaces = dict(world=W, local=L, instance=I)
        e = self.node(unreal.MaterialExpressionTransformPosition, transform_source_type=spaces[src], transform_type=spaces[dst])
        MEL.connect_material_expressions(source_node, "", e, "")
        return e

    def const3(self, x, y, z):
        return self.node(unreal.MaterialExpressionConstant3Vector, constant=unreal.LinearColor(x, y, z, 1))

    def custom(self, code, inputs, out=F3, extra=()):
        e = self.node(unreal.MaterialExpressionCustom)
        ins = []
        for key in inputs:
            ci = unreal.CustomInput()
            ci.set_editor_property("input_name", key)
            ins.append(ci)
        e.set_editor_property("inputs", ins)
        outs = []
        for name, kind in extra:
            co = unreal.CustomOutput()
            co.set_editor_property("output_name", name)
            co.set_editor_property("output_type", kind)
            outs.append(co)
        e.set_editor_property("additional_outputs", outs)
        e.set_editor_property("output_type", out)
        e.set_editor_property("code", code)
        for key, source in inputs.items():
            node, pin = source if isinstance(source, tuple) else (source, "")
            MEL.connect_material_expressions(node, pin, e, key)
        return e

    def out(self, prop, node, pin=""):
        MEL.connect_material_property(node, pin, prop)

    def finish(self):
        MEL.recompile_material(self.m)
        unreal.EditorAssetLibrary.save_loaded_asset(self.m)
        return self.m


# ------------------------------------------------------------------ shared HLSL
NOISE = "#define H21(p) frac(sin(dot(p, float2(127.1, 311.7))) * 43758.5453)\n"

# Samples a texture on the three world planes, weighted by the normal.
TRIPLANAR = """
float3 n0 = normalize(N);
float3 w = pow(abs(n0), 6.0); w /= (w.x + w.y + w.z);
float s = 1.0 / (Tile * 100.0);
float2 ux = float2(WPos.y, -WPos.z) * s;
float2 uy = float2(WPos.x, -WPos.z) * s;
float2 uz = float2(WPos.x, WPos.y) * s;
float3 cx = Texture2DSample(TexC, TexCSampler, ux).rgb;
float3 cy = Texture2DSample(TexC, TexCSampler, uy).rgb;
float3 cz = Texture2DSample(TexC, TexCSampler, uz).rgb;
float3 dx = Texture2DSample(TexD, TexDSampler, ux).rgb;
float3 dy = Texture2DSample(TexD, TexDSampler, uy).rgb;
float3 dz = Texture2DSample(TexD, TexDSampler, uz).rgb;
float2 nx = Texture2DSample(TexN, TexNSampler, ux).rg * 2.0 - 1.0;
float2 ny = Texture2DSample(TexN, TexNSampler, uy).rg * 2.0 - 1.0;
float2 nz = Texture2DSample(TexN, TexNSampler, uz).rg * 2.0 - 1.0;
float3 col = cx * w.x + cy * w.y + cz * w.z;
float3 data = dx * w.x + dy * w.y + dz * w.z;
float3 bend = float3(0.0, nx.x, -nx.y) * w.x + float3(ny.x, 0.0, -ny.y) * w.y + float3(nz.x, nz.y, 0.0) * w.z;
"""

SURFACE_CODE = TRIPLANAR + """
// rain water: more on upward faces, streaked down walls
float2 mu = float2((WPos.x + WPos.y) / 310.0, -WPos.z / 620.0);
float3 m1 = Texture2DSample(Masks, MasksSampler, mu).rgb;
float3 m2 = Texture2DSample(Masks, MasksSampler, WPos.xy / 430.0).rgb;
float up = saturate(n0.z);
float side = 1.0 - abs(n0.z);
float wet = saturate(Wet * (0.45 + 0.35 * m2.r + up * 0.4 + side * m1.b * 0.5));
float rough = lerp(RoughDry, RoughWet, wet) * (0.7 + 0.6 * data.r);
float3 base = col * Tint * lerp(1.0, 0.62, wet * 0.8);
base *= lerp(1.0, 0.55, side * m1.g * 0.8) * lerp(0.75, 1.0, data.b);
// a thin film creeping down vertical faces, on city time so it stops with the city
float2 fu = float2((WPos.x + WPos.y) / 57.0, (WPos.z + Time * 26.0) / 240.0);
float run = Texture2DSample(Masks, MasksSampler, fu).b;
float film = side * wet * smoothstep(0.45, 0.85, run);
rough = lerp(rough, 0.05, film * 0.8);
float3 nrm = normalize(n0 + bend * Strength * (1.0 - film * 0.5) + float3(film * (run - 0.6) * 0.5, film * (run - 0.6) * 0.5, 0.0));
OutRough = clamp(rough, 0.03, 1.0);
OutNormal = nrm;
return base;
"""

FLAT_CODE = """
float3 n0 = normalize(N);
float3 w = pow(abs(n0), 6.0); w /= (w.x + w.y + w.z);
float s = 1.0 / (Tile * 100.0);
float2 nx = Texture2DSample(TexN, TexNSampler, float2(WPos.y, -WPos.z) * s).rg * 2.0 - 1.0;
float2 ny = Texture2DSample(TexN, TexNSampler, float2(WPos.x, -WPos.z) * s).rg * 2.0 - 1.0;
float2 nz = Texture2DSample(TexN, TexNSampler, WPos.xy * s).rg * 2.0 - 1.0;
float3 bend = float3(0.0, nx.x, -nx.y) * w.x + float3(ny.x, 0.0, -ny.y) * w.y + float3(nz.x, nz.y, 0.0) * w.z;
OutNormal = normalize(n0 + bend * Strength);
float3 m1 = Texture2DSample(Masks, MasksSampler, float2(WPos.x + WPos.y, -WPos.z) / 170.0).rgb;
float wet = saturate(Wet * (0.4 + 0.6 * m1.r));
OutRough = clamp(Rough * lerp(1.35, 0.6, wet), 0.02, 1.0);
return Color * lerp(1.0, 0.75, wet * 0.5) * (0.9 + 0.2 * m1.g);
"""

STREET_CODE = NOISE + """
float2 p = WPos.xy;
float s = 1.0 / (Tile * 100.0);
float2 uv = float2(p.x, p.y) * s;
float3 col = Texture2DSample(TexC, TexCSampler, uv).rgb;
float3 data = Texture2DSample(TexD, TexDSampler, uv).rgb;
float2 tn = Texture2DSample(TexN, TexNSampler, uv).rg * 2.0 - 1.0;
float big = Texture2DSample(Masks, MasksSampler, p / 1300.0).r;
float small_ = Texture2DSample(Masks, MasksSampler, p / 370.0 + 0.37).r;
// the middle of the main street lies lower, so the water joins up into one sheet
float onStreet = saturate((680.0 - abs(p.y)) / 120.0) * step(-1000.0, p.x) * step(p.x, 8200.0);
float centre = saturate((460.0 - abs(p.y)) / 240.0) * onStreet;
float level = big * 0.65 + small_ * 0.35 - centre * 0.17;
// water stands where the ground is low: below the level is puddle, around it is soaked stone
float puddle = saturate(smoothstep(0.60, 0.44, level - Flood + (data.g - 0.5) * 0.35) * PuddleAmount * 1.6);
float damp = saturate(PuddleAmount + 0.25);
float2 ripple = 0.0;

// rain rings (city time: they hang still while the city is held); Rain is 0 when the player turns rain off
[branch] if (Rain > 0.001)
[unroll] for (int layer = 0; layer < 2; ++layer)
{
    float cell = layer == 0 ? 34.0 : 53.0;
    float2 q = p / cell + layer * 17.3;
    float2 g = floor(q); float2 f = q - g;
    [unroll] for (int i = -1; i <= 1; ++i)
    [unroll] for (int j = -1; j <= 1; ++j)
    {
        float2 o = float2(i, j);
        float2 h = float2(H21(g + o), H21(g + o + 19.19));
        float age = frac(Time * (1.15 + 0.5 * h.y) + h.x * 7.0);
        float2 d = f - o - h;
        float r = length(d) + 1e-4;
        float ring = r - age * 1.05;
        float amp = (1.0 - age) * (1.0 - age) * saturate(1.0 - abs(ring) * 8.0);
        float falls = step(frac(h.x * 13.13 + h.y * 7.77), RainShare * Rain);
        ripple += d / r * sin(ring * 34.0) * amp * 0.55 * falls;
    }
}
// the release: the rain comes down hard for a moment and a wave runs out from the player
float burst = saturate(1.0 - ReleaseAge / 0.9);
float spray = 0.0;
ripple *= 1.0 + 2.5 * burst;
if (burst > 0.0)
{
    float2 d = p - View.xy;
    float r = length(d) + 1e-3;
    float ring = r - ReleaseAge * 1900.0;
    float amp = exp(-ring * ring / 9000.0) * burst;
    ripple += d / r * sin(ring * 0.09) * amp * 1.4;
    spray = exp(-ring * ring / 6000.0) * burst * (0.35 + 0.65 * puddle) * Rain;
}
// rings from the player's steps and pulses (real time: these move even while the city is held)
float4 R[8] = { R0, R1, R2, R3, R4, R5, R6, R7 };
[unroll] for (int k = 0; k < 8; ++k)
{
    float age = RealT - R[k].z;
    if (R[k].w > 0.0 && age >= 0.0 && age < 2.4)
    {
        float2 d = p - R[k].xy;
        float r = length(d) + 1e-3;
        float ring = r - age * 105.0;
        float amp = exp(-ring * ring / 380.0) * exp(-age * 1.9) * R[k].w * saturate(r / 6.0);
        ripple += d / r * sin(ring * 0.36) * amp * 1.5;
    }
}
// running water drifting down the street toward the drains
float2 flow1 = Texture2DSample(WaterN, WaterNSampler, p / 230.0 + float2(-Time * 0.055, Time * 0.012)).rg * 2.0 - 1.0;
float2 flow2 = Texture2DSample(WaterN, WaterNSampler, p / 95.0 + float2(Time * 0.021, -Time * 0.09)).rg * 2.0 - 1.0;
float2 water = (flow1 * 0.11 + flow2 * 0.07) * puddle + ripple * (0.25 + 0.75 * puddle) * 0.5;

float3 nrm = normalize(float3(tn * Strength * (1.0 - puddle * 0.94) + water, 1.0));
float3 n0 = normalize(N);
OutNormal = normalize(nrm + float3(n0.xy, 0.0));
OutRough = lerp(lerp(0.55, 0.16, damp) * (0.55 + 0.9 * data.r), 0.018, puddle);

// The eye, mirrored in the standing water. At this range the engine's own reflections only resolve a
// smudge, so the water follows the reflected ray to the eye itself. Only for the player's camera: the
// lighting capture cameras would otherwise read this as a lamp in the road.
float3 glow = float3(0.55, 0.68, 0.82) * spray * 0.10;
float mine = step(length(Cam - View.xyz), 260.0);
if (puddle * onStreet * mine > 0.001)
{
    float3 V = normalize(Cam - WPos);
    float3 Nw = normalize(float3(water * 0.27, 1.0));
    float3 Rr = reflect(-V, Nw);
    float along = dot(EyeC.xyz - WPos, Rr);
    float3 miss = WPos + Rr * along - EyeC.xyz;
    float off = length(miss) / max(EyeC.w, 1.0);
    if (along > 0.0 && off < 1.8)
    {
        float3 G = normalize(EyeG.xyz);
        float3 right = normalize(cross(float3(0.0, 0.0, 1.0), G));
        float3 up = cross(G, right);
        float3 eye = 0.0;
        if (off < 1.0)
        {
            float3 hit = WPos + Rr * (along - sqrt(1.0 - off * off) * EyeC.w);
            float3 d = normalize(hit - EyeC.xyz);
            float r = acos(clamp(dot(d, G), -1.0, 1.0)) / 0.4974;
            float2 plane = float2(dot(d, right), dot(d, up));
            float2 dir = plane / max(length(plane), 1e-5);
            float pupilIn = lerp(0.14, 0.50, saturate(Pupil));
            float rr = r < pupilIn ? r / pupilIn * 0.30 : 0.30 + (r - pupilIn) / (1.0 - pupilIn) * 0.70;
            float3 iris = Texture2DSampleLevel(TexI, TexISampler, dir * float2(1.0, -1.0) * min(rr, 0.995) * 0.5 + 0.5, 0.5).rgb;
            float mask = saturate((1.03 - r) * 12.0);
            float dark = smoothstep(pupilIn * 0.92, pupilIn * 1.04, r);
            float limbus = 1.0 - 0.75 * exp(-pow((r - 1.02) * 11.0, 2.0));
            eye = lerp(float3(0.36, 0.27, 0.23) * limbus, iris * dark * EyeGlow * 1.35 * min(limbus + 0.15, 1.0), mask);
            // the lids close over it when it blinks
            float open = 0.66 * (1.0 - saturate(EyeG.w));
            float height = abs(dot(hit - EyeC.xyz, up)) / EyeC.w;
            float seen = 1.0 - smoothstep(open - 0.03, open + 0.05, height);
            eye = lerp(float3(0.040, 0.017, 0.011), eye, seen);
            eye += float3(0.42, 0.16, 0.09) * exp(-pow((height - open - 0.02) * 34.0, 2.0)) * step(open, 0.999);
        }
        else
        {
            // the iron socket around it and its ring of red lamps
            float2 around = float2(dot(miss, right), dot(miss, up));
            float turn = atan2(around.y, around.x);
            float lamps = smoothstep(0.90, 0.98, cos(turn * 16.0)) * saturate(1.0 - abs(off - 1.46) * 14.0);
            eye = float3(0.050, 0.019, 0.009) * smoothstep(1.8, 1.45, off) + float3(1.1, 0.10, 0.04) * lamps;
        }
        float facing = saturate(dot(V, Nw));
        float fres = 0.02 + 0.98 * pow(1.0 - facing, 5.0);
        glow += eye * (0.10 + fres) * puddle * onStreet * Shine;
    }
}
OutGlow = glow;
return col * Tint * lerp(lerp(1.0, 0.55, damp), 0.34, puddle) * lerp(0.7, 1.0, data.b);
"""


# ------------------------------------------------------------------ masters
def m_surface(mpc):
    g = Graph("M_Surface", mpc, tangent_space_normal=False)
    n = g.custom(SURFACE_CODE, dict(
        WPos=g.wpos(), N=g.normal(), Time=g.world("WorldTime"),
        TexC=g.texobj("TexC", "T_concrete_C"), TexN=g.texobj("TexN", "T_concrete_N", "normal"),
        TexD=g.texobj("TexD", "T_concrete_D", "masks"), Masks=g.texobj("Masks", "T_masks_D", "masks"),
        Tint=g.vector("Tint", (0.6, 0.6, 0.6)), Tile=g.scalar("Tile", 3.0), RoughWet=g.scalar("RoughWet", 0.15),
        RoughDry=g.scalar("RoughDry", 0.7), Wet=g.scalar("Wet", 1.0), Strength=g.scalar("Strength", 1.0)),
        extra=[("OutRough", F1), ("OutNormal", F3)])
    g.out(P.MP_BASE_COLOR, n)
    g.out(P.MP_ROUGHNESS, n, "OutRough")
    g.out(P.MP_NORMAL, n, "OutNormal")
    g.out(P.MP_METALLIC, g.scalar("Metal", 0.0))
    g.out(P.MP_SPECULAR, g.scalar("Spec", 0.5))
    return g.finish()


def m_flat(mpc):
    g = Graph("M_Flat", mpc, tangent_space_normal=False, two_sided=True)
    n = g.custom(FLAT_CODE, dict(
        WPos=g.wpos(), N=g.normal(), TexN=g.texobj("TexN", "T_concrete_N", "normal"), Masks=g.texobj("Masks", "T_masks_D", "masks"),
        Color=g.vector("Color", (0.05, 0.05, 0.05)), Rough=g.scalar("Rough", 0.4), Wet=g.scalar("Wet", 0.6),
        Strength=g.scalar("Strength", 0.25), Tile=g.scalar("Tile", 1.0)), extra=[("OutRough", F1), ("OutNormal", F3)])
    g.out(P.MP_BASE_COLOR, n)
    g.out(P.MP_ROUGHNESS, n, "OutRough")
    g.out(P.MP_NORMAL, n, "OutNormal")
    g.out(P.MP_METALLIC, g.scalar("Metal", 0.0))
    g.out(P.MP_SPECULAR, g.scalar("Spec", 0.5))
    return g.finish()


def m_emissive(mpc):
    g = Graph("M_Emissive", mpc, shading_model=unreal.MaterialShadingModel.MSM_UNLIT)
    n = g.custom("""
float cell = dot(floor(WPos / 140.0), float3(1.7, 3.1, 5.3));
float a = sin(Time * 23.0 + cell) * sin(Time * 7.3 + cell * 2.0);
float drop = step(0.82, sin(Time * 3.1 + cell) * sin(Time * 11.7 + cell * 0.7));
return Color * Strength * max(0.05, 1.0 + Flicker * (a * 0.25 - drop));
""", dict(WPos=g.wpos(), Time=g.world("WorldTime"), Color=g.vector("Color", (1, 1, 1)), Strength=g.scalar("Strength", 8.0),
          Flicker=g.scalar("Flicker", 0.0)))
    g.out(P.MP_EMISSIVE_COLOR, n)
    return g.finish()


def m_window(mpc):
    g = Graph("M_Window", mpc)
    n = g.custom("""
float3 t = Texture2DSample(Tex, TexSampler, UV).rgb;
OutGlow = t * Strength;
return t * 0.04 + 0.006;
""", dict(UV=g.uv(), Tex=g.texobj("Tex", "T_windows_C"), Strength=g.scalar("Strength", 2.5)), extra=[("OutGlow", F3)])
    g.out(P.MP_BASE_COLOR, n)
    g.out(P.MP_EMISSIVE_COLOR, n, "OutGlow")
    g.out(P.MP_ROUGHNESS, g.scalar("Rough", 0.07))
    return g.finish()


def m_far(mpc):
    g = Graph("M_FarTower", mpc)
    n = g.custom(NOISE + """
float3 n0 = normalize(N);
float side = 1.0 - step(0.5, abs(n0.z));
float along = abs(n0.x) > 0.5 ? WPos.y : WPos.x;
float2 q = float2(along / 210.0, WPos.z / 330.0);
float2 cell = floor(q); float2 f = frac(q);
float frame = step(0.18, f.x) * step(f.x, 0.82) * step(0.25, f.y) * step(f.y, 0.72);
float floorLit = step(0.55, H21(float2(cell.y, floor(cell.x / 7.0))));
float lit = step(1.0 - 0.11 * (0.4 + floorLit), H21(cell + floor(WPos.xy / 1900.0)));
float3 tint = lerp(float3(0.45, 0.72, 0.85), float3(1.0, 0.64, 0.30), step(0.72, H21(cell + 3.7)));
float band = step(f.y, 0.10);
OutGlow = tint * lit * frame * side * (0.35 + 1.1 * H21(cell + 9.1));
return float3(0.012, 0.017, 0.021) + band * side * 0.02;
""", dict(WPos=g.wpos(), N=g.normal()), extra=[("OutGlow", F3)])
    g.out(P.MP_BASE_COLOR, n)
    g.out(P.MP_EMISSIVE_COLOR, n, "OutGlow")
    g.out(P.MP_ROUGHNESS, g.scalar("Rough", 0.5))
    return g.finish()


def m_led(mpc):
    g = Graph("M_LED", mpc)
    n = g.custom(NOISE + """
float2 uv = UV;
float line_ = floor(uv.y * 22.0);
float jump = step(0.55, H21(float2(line_, floor(RealT * 24.0))));
uv.x += Glitch * (H21(float2(line_, floor(RealT * 17.0))) - 0.5) * 0.35 * jump;
float3 t = Texture2DSample(Image, ImageSampler, uv).rgb;
float scan = 0.92 + 0.08 * sin(uv.y * 420.0 + Time * 9.0);
float flick = 1.0 - Glitch * 0.6 * step(0.7, H21(float2(floor(RealT * 31.0), 1.0)));
return t * Strength * scan * flick;
""", dict(UV=g.uv(), Image=g.texobj("Image", "T_led_eyesdown_C"), Strength=g.scalar("Strength", 9.0), Glitch=g.scalar("Glitch", 0.0),
          Time=g.world("WorldTime"), RealT=g.world("RealTime")))
    g.out(P.MP_EMISSIVE_COLOR, n)
    g.out(P.MP_BASE_COLOR, g.const3(0.008, 0.006, 0.006))
    g.out(P.MP_ROUGHNESS, g.scalar("Rough", 0.12))
    return g.finish()


def m_card(mpc):
    g = Graph("M_Card", mpc)
    n = g.custom("""
float3 t = Texture2DSample(Tex, TexSampler, UV).rgb;
OutGlow = t * Strength;
return t * 0.45;
""", dict(UV=g.uv(), Tex=g.texobj("Tex", "T_poster_watch_C"), Strength=g.scalar("Strength", 1.0)), extra=[("OutGlow", F3)])
    g.out(P.MP_BASE_COLOR, n)
    g.out(P.MP_EMISSIVE_COLOR, n, "OutGlow")
    g.out(P.MP_ROUGHNESS, g.scalar("Rough", 0.12))
    return g.finish()


def m_street(mpc):
    g = Graph("M_Street", mpc, tangent_space_normal=False)
    inputs = dict(
        WPos=g.wpos(), N=g.normal(), Time=g.world("WorldTime"), RealT=g.world("RealTime"),
        TexC=g.texobj("TexC", "T_floor_C"), TexN=g.texobj("TexN", "T_floor_N", "normal"), TexD=g.texobj("TexD", "T_floor_D", "masks"),
        Masks=g.texobj("Masks", "T_masks_D", "masks"), WaterN=g.texobj("WaterN", "T_water_N", "normal"),
        Tint=g.vector("Tint", (0.40, 0.43, 0.47)), Tile=g.scalar("Tile", 5.0), Strength=g.scalar("Strength", 1.1),
        PuddleAmount=g.scalar("PuddleAmount", 0.75), Flood=g.scalar("Flood", 0.0),
        Cam=g.camera(), View=g.world("ViewPos"), ReleaseAge=g.world("ReleaseAge"), TexI=g.texobj("Iris", "T_iris_C"),
        EyeC=g.world("EyeCentre"), EyeG=g.world("EyeGaze"), Pupil=g.world("EyePupil"), EyeGlow=g.world("EyeGlow"),
        Shine=g.scalar("Shine", 1.6), Rain=g.world("Rain"), RainShare=g.scalar("RainShare", RING_SHARE))
    for i in range(8):
        inputs[f"R{i}"] = g.world(f"Ripple{i}")      # a collection vector is already float4
    n = g.custom(STREET_CODE, inputs, extra=[("OutRough", F1), ("OutNormal", F3), ("OutGlow", F3)])
    g.out(P.MP_BASE_COLOR, n)
    g.out(P.MP_ROUGHNESS, n, "OutRough")
    g.out(P.MP_NORMAL, n, "OutNormal")
    g.out(P.MP_EMISSIVE_COLOR, n, "OutGlow")
    g.out(P.MP_SPECULAR, g.scalar("Spec", 0.55))
    return g.finish()


def m_cloth(mpc, name, texture, wind_code, color_code, two=True, face=False):
    g = Graph(name, mpc, two_sided=two)
    move = g.custom(wind_code, dict(UV=g.uv(), WPos=g.wpos(True), Time=g.world("WorldTime"), Amount=g.scalar("Amount", 1.0)))
    inputs = dict(UV=g.uv(), Tex=g.texobj("Tex", texture), Color=g.vector("Color", (1, 1, 1)))
    if face:
        inputs["Face"] = g.node(unreal.MaterialExpressionTwoSidedSign)
    col = g.custom(color_code, inputs, extra=[("OutGlow", F3)])
    g.out(P.MP_WORLD_POSITION_OFFSET, move)
    g.out(P.MP_BASE_COLOR, col)
    g.out(P.MP_EMISSIVE_COLOR, col, "OutGlow")
    g.out(P.MP_ROUGHNESS, g.scalar("Rough", 0.3))
    return g.finish()


def m_cloths(mpc):
    banner_wind = """
float down = saturate(UV.y);              // 0 at the rod, 1 at the hem
float ph = WPos.y / 190.0 + WPos.x / 310.0;
float gust = 0.65 + 0.35 * sin(Time * 0.53 + ph);
float wave = sin(Time * 2.3 + ph * 3.0 - down * 4.2) * 0.7 + sin(Time * 4.1 + ph - down * 9.0 + UV.x * 3.0) * 0.3;
float swing = wave * gust * down * down * 22.0 * Amount;
return float3(swing, swing * 0.18, abs(swing) * 0.12);
"""
    banner_col = """
// printed on both sides: flip the back so the lettering never reads mirrored
float2 uv = float2(Face < 0.0 ? 1.0 - UV.x : UV.x, UV.y);
float3 t = Texture2DSample(Tex, TexSampler, uv).rgb;
OutGlow = t * 0.07;
return t * Color * 0.8;
"""
    canopy_wind = """
float free_ = saturate(UV.x);
float w = sin(Time * 3.1 + WPos.x / 61.0 + WPos.y / 47.0) * 0.6 + sin(Time * 5.7 + WPos.x / 29.0) * 0.4;
return float3(0.0, 0.0, w * 3.2 * sin(free_ * 3.14159) * Amount);
"""
    canopy_col = """
float3 t = Texture2DSample(Tex, TexSampler, UV * float2(3.0, 1.6)).rgb;
OutGlow = 0.0;
return t * Color;
"""
    m_cloth(mpc, "M_Banner", "T_banner_eye_C", banner_wind, banner_col, face=True)
    m_cloth(mpc, "M_Canopy", "T_tarp_C", canopy_wind, canopy_col)
    m_cloth(mpc, "M_Leaflet", "T_banner_eye_C", "return 0.0;", banner_col, face=True)


def m_glass(mpc):
    g = Graph("M_Glass", mpc, blend_mode=unreal.BlendMode.BLEND_TRANSLUCENT, two_sided=True,
              translucency_lighting_mode=unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
    fres = g.node(unreal.MaterialExpressionFresnel, exponent=3.0, base_reflect_fraction=0.05)
    op = g.custom("return saturate(Opacity + F * 0.45);", dict(Opacity=g.scalar("Opacity", 0.2), F=fres), out=F1)
    nrm = g.custom("""
float2 n = Texture2DSample(Drops, DropsSampler, UV * 1.4).rg * 2.0 - 1.0;
return normalize(float3(n * 0.6, 1.0));
""", dict(UV=g.uv(), Drops=g.texobj("Drops", "T_drops_N", "normal")))
    g.out(P.MP_BASE_COLOR, g.vector("Tint", (0.5, 0.7, 0.75)))
    g.out(P.MP_OPACITY, op)
    g.out(P.MP_NORMAL, nrm)
    g.out(P.MP_ROUGHNESS, g.scalar("Rough", 0.04))
    g.out(P.MP_SPECULAR, g.scalar("Spec", 0.9))
    g.out(P.MP_METALLIC, g.scalar("Metal", 0.0))
    g.out(P.MP_EMISSIVE_COLOR, g.custom("return Tint * Glint;", dict(Tint=g.vector("Tint", (0.5, 0.7, 0.75)),
                                                                     Glint=g.scalar("Glint", 0.0))))
    return g.finish()


def m_eye(mpc):
    g = Graph("M_Eyeball", mpc)
    local = g.transform(g.wpos(), "world", "local")
    n = g.custom("""
// angle from the gaze axis (local -X) picks iris or white
float3 d = normalize(LPos);
float ang = acos(clamp(-d.x, -1.0, 1.0));
float r = ang / 0.4974;                       // iris half angle, 28.5 degrees
float2 plane = float2(d.y, d.z);
float len = max(length(plane), 1e-5);
float2 dir = plane / len;
// the pupil: remap the radius so the dark centre can open and close
float pupilIn = lerp(0.14, 0.50, saturate(Pupil));
float rr = r < pupilIn ? r / pupilIn * 0.30 : 0.30 + (r - pupilIn) / (1.0 - pupilIn) * 0.70;
float2 iuv = dir * float2(1.0, -1.0) * min(rr, 0.995) * 0.5 + 0.5;
float3 iris = Texture2DSampleLevel(TexI, TexISampler, iuv, 0.0).rgb;
float2 suv = float2(atan2(d.y, -d.x) * 0.62 + 0.5, -d.z * 0.75 + 0.5);
float3 white_ = Texture2DSample(TexS, TexSSampler, suv).rgb * float3(0.52, 0.43, 0.39);
float mask = saturate((1.03 - r) * 12.0);
float dark = smoothstep(pupilIn * 0.92, pupilIn * 1.04, r);
float limbus = 1.0 - 0.55 * exp(-pow((r - 1.02) * 14.0, 2.0));
float3 col = lerp(white_ * limbus, iris * dark, mask);
float breathe = 0.93 + 0.07 * sin(RealT * 2.1);
OutGlow = col * (mask * 0.85 * Glow * breathe + 0.035);
return col * 0.85;
""", dict(LPos=local, TexI=g.texobj("Iris", "T_iris_C"), TexS=g.texobj("Sclera", "T_sclera_C"), Pupil=g.scalar("Pupil", 0.5),
          Glow=g.scalar("Glow", 1.0), RealT=g.world("RealTime")), extra=[("OutGlow", F3)])
    g.out(P.MP_BASE_COLOR, n)
    g.out(P.MP_EMISSIVE_COLOR, n, "OutGlow")
    g.out(P.MP_ROUGHNESS, g.scalar("Rough", 0.07))
    g.out(P.MP_SPECULAR, g.scalar("Spec", 0.7))
    return g.finish()


LOCAL_TRI = """
float3 p = LPos / (Tile * 100.0);
float3 w = pow(abs(normalize(cross(ddx(LPos), ddy(LPos)))), 4.0); w /= (w.x + w.y + w.z);
float3 t = Texture2DSample(TexC, TexCSampler, p.yz).rgb * w.x + Texture2DSample(TexC, TexCSampler, p.xz).rgb * w.y
         + Texture2DSample(TexC, TexCSampler, p.xy).rgb * w.z;
"""


def m_organic(mpc, name, texture, space, tile, tint, rough, spec, catch=0.0):
    g = Graph(name, mpc)
    local = g.transform(g.wpos(), "world", space)
    n = g.custom(LOCAL_TRI + """
float drip = smoothstep(0.55, 0.9, Texture2DSample(Masks, MasksSampler, float2(LPos.y / 30.0, (LPos.z + Time * 1.2) / 90.0)).b);
OutRough = lerp(Rough, 0.04, drip * 0.7);
return t * Tint;
""", dict(LPos=local, TexC=g.texobj("TexC", texture), Masks=g.texobj("Masks", "T_masks_D", "masks"), Time=g.world("WorldTime"),
          Tile=g.scalar("Tile", tile), Tint=g.vector("Tint", tint), Rough=g.scalar("Rough", rough)), extra=[("OutRough", F1)])
    g.out(P.MP_BASE_COLOR, n)
    g.out(P.MP_ROUGHNESS, n, "OutRough")
    g.out(P.MP_SPECULAR, g.scalar("Spec", spec))
    if catch > 0.0:
        # a soft key from above and beside the viewer, so a face walked up to stays modelled without
        # a real lamp washing out it and the plastic around it
        fill = g.custom("""
float3 V = normalize(Cam - WPos);
float3 side = cross(float3(0.0, 0.0, 1.0), V);
side /= max(length(side), 1e-4);
float3 L = normalize(V * 0.55 + float3(0.0, 0.0, 0.75) + side * 0.8);
float near = 1.0 - smoothstep(110.0, 460.0, length(Cam - WPos));
float key = saturate(dot(N, L));
float shine = pow(saturate(dot(N, normalize(L + V))), 80.0);
return (Base * (0.025 + key * key) + float3(0.55, 0.72, 0.95) * shine * 0.6) * near * Catch;
""", dict(Base=n, N=g.normal(), WPos=g.wpos(), Cam=g.node(unreal.MaterialExpressionCameraPositionWS),
          Catch=g.scalar("Catch", catch)))
        g.out(P.MP_EMISSIVE_COLOR, fill)
    return g.finish()


def m_small(mpc):
    g = Graph("M_Glint", mpc, shading_model=unreal.MaterialShadingModel.MSM_UNLIT)
    n = g.custom("return Color * (3.0 + 14.0 * Freeze);", dict(Color=g.vector("Color", (1.0, 0.1, 0.03)), Freeze=g.world("Freeze")))
    g.out(P.MP_EMISSIVE_COLOR, n)
    g.finish()

    g = Graph("M_EyeWet", mpc, blend_mode=unreal.BlendMode.BLEND_TRANSLUCENT,
              translucency_lighting_mode=unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
    g.out(P.MP_BASE_COLOR, g.const3(0.5, 0.45, 0.42))
    g.out(P.MP_OPACITY, g.scalar("Opacity", 0.12))
    g.out(P.MP_ROUGHNESS, g.scalar("Rough", 0.02))
    g.out(P.MP_SPECULAR, g.scalar("Spec", 1.0))
    g.finish()

    g = Graph("M_Poncho", mpc, blend_mode=unreal.BlendMode.BLEND_TRANSLUCENT, two_sided=True,
              translucency_lighting_mode=unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING)
    fres = g.node(unreal.MaterialExpressionFresnel, exponent=2.4, base_reflect_fraction=0.04)
    # This result feeds the Normal pin, so it must read the mesh normal, not the pixel normal.
    MEL.connect_material_expressions(g.node(unreal.MaterialExpressionVertexNormalWS), "", fres, "Normal")
    local = g.transform(g.wpos(), "world", "instance")
    n = g.custom("""
float2 d1 = Texture2DSample(Drops, DropsSampler, UV * float2(1.0, 1.6)).rg * 2.0 - 1.0;
float2 cr = Texture2DSample(Crease, CreaseSampler, UV * float2(0.55, 0.8) + 0.21).rg * 2.0 - 1.0;
// water running down the plastic
float run = Texture2DSample(Masks, MasksSampler, float2(LPos.y / 23.0, (LPos.z + Time * 9.0) / 130.0)).b;
float film = smoothstep(0.5, 0.85, run);
OutNormal = normalize(float3(d1 * 0.55 + cr * 0.5, 1.0));
// clearer close to the camera, so a face and the dark hood behind the plastic stay readable
float near = lerp(0.4, 0.82, saturate((length(Cam - WPos) - 60.0) / 240.0));
OutOpacity = saturate(Opacity * near + F * 0.45 + film * 0.07);
OutRough = lerp(Rough, 0.02, film);
return Tint * (0.9 + 0.3 * film);
""", dict(UV=g.uv(), F=fres, LPos=local, Time=g.world("WorldTime"), Drops=g.texobj("Drops", "T_drops_N", "normal"),
          WPos=g.wpos(), Cam=g.node(unreal.MaterialExpressionCameraPositionWS),
          Crease=g.texobj("Crease", "T_plastic_N", "normal"), Masks=g.texobj("Masks", "T_masks_D", "masks"),
          Tint=g.vector("Tint", (0.30, 0.38, 0.43)), Opacity=g.scalar("Opacity", 0.34), Rough=g.scalar("Rough", 0.09)),
        extra=[("OutNormal", F3), ("OutOpacity", F1), ("OutRough", F1)])
    g.out(P.MP_BASE_COLOR, n)
    g.out(P.MP_NORMAL, n, "OutNormal")
    g.out(P.MP_OPACITY, n, "OutOpacity")
    g.out(P.MP_ROUGHNESS, n, "OutRough")
    g.out(P.MP_SPECULAR, g.scalar("Spec", 1.0))
    g.finish()


# ------------------------------------------------------------------ weather and effects
# How much of the full rain falls by default: the share of drops, splashes and puddle rings that are drawn.
RAIN_SHARE, SPLASH_SHARE, RING_SHARE = 0.62, 0.65, 0.65
RAIN_WPO = """
float cu = UV0.x, cv = 1.0 - UV0.y;
float3 base = LPos - float3(0.0, cu - 0.5, cv - 0.5);
float speed = 820.0 + 300.0 * UV1.x;
float3 wind = float3(-40.0, 62.0, 0.0);
float3 p = base + (wind - float3(0.0, 0.0, speed)) * Time;
float3 box = float3(Box.x, Box.x, Box.y);
p.xy = View.xy + (frac((p.xy - View.xy) / box.xy + 0.5) - 0.5) * box.xy;
float low = View.z - box.z * 0.38;
p.z = low + frac((p.z - low) / box.z) * box.z;
// nothing falls where something is overhead, or below the ground
float2 design = p.yx / 100.0;
float2 cuv = (design - float2(Rect.x, Rect.z)) / float2(Rect.y - Rect.x, Rect.w - Rect.z);
float cover = Texture2DSampleLevel(Cover, CoverSampler, cuv, 0).r * 40.0;
float keep = step(max(cover * 100.0, 1.0), p.z);
keep *= step(UV2.y, Density * Amount);
float3 toCam = normalize(Cam - p);
float3 axis = normalize(wind - float3(0.0, 0.0, speed));
float3 side = normalize(cross(axis, toCam));
// held: each streak becomes the drop it really is
float3 upright = normalize(cross(toCam, side));
float3 along = normalize(lerp(axis, upright, Freeze));
float dist = length(Cam - p);
float wide = max(lerp(0.46, 0.95 + 0.6 * UV2.x, Freeze), dist * 0.00060);
float tall = lerp(speed * 0.036, wide * 1.25, Freeze);
float3 pos = p + (side * (cu - 0.5) * wide + along * (cv - 0.5) * tall) * keep;
return pos - WPos;
"""

RAIN_PIXEL = """
float2 q = float2(UV0.x, 1.0 - UV0.y) * 2.0 - 1.0;
float streak = saturate(1.0 - abs(q.x)) * smoothstep(-1.0, -0.25, q.y) * smoothstep(1.0, 0.35, q.y);
float d = length(q);
float body = smoothstep(1.0, 0.82, d);
float rim = body * smoothstep(0.35, 0.95, d);
// each held drop has its own highlight; a few catch the red of the signs
float h = frac(UV2.x * 43.7585);
float turn = (h - 0.5) * 2.4;
float2 where = float2(-0.28 * cos(turn) - 0.36 * sin(turn), -0.28 * sin(turn) + 0.36 * cos(turn));
float spark = smoothstep(0.28 + 0.16 * h, 0.0, length(q - where));
float bead = saturate(body * 0.28 + rim * 0.55 + spark);
float near_ = saturate((Depth - 10.0) / 35.0);
float a = lerp(streak * 0.55, bead * 0.88, Freeze) * near_;
float3 cool = float3(0.55, 0.72, 0.86);
float3 catchLight = h > 0.87 ? float3(1.0, 0.34, 0.18) : cool;
float burst = saturate(1.0 - Age / 0.55);
OutGlow = cool * (lerp(0.15, 0.10, Freeze) + rim * Freeze * 0.22 + Lightning * 1.2 + burst * 0.45) + catchLight * spark * Freeze * (0.4 + 2.6 * h * h);
OutOpacity = saturate(a * (1.0 + burst * 0.9));
return cool;
"""


def m_weather(mpc):
    translucent = dict(blend_mode=unreal.BlendMode.BLEND_TRANSLUCENT, two_sided=True,
                       translucency_lighting_mode=unreal.TranslucencyLightingMode.TLM_VOLUMETRIC_NON_DIRECTIONAL)
    for name, box in (("M_Rain", (2600.0, 1600.0)), ("M_RainNear", (500.0, 360.0))):
        g = Graph(name, mpc, **translucent)
        common = dict(UV0=g.uv(0), Freeze=g.world("Freeze"))
        move = g.custom(RAIN_WPO, dict(common, UV1=g.uv(1), UV2=g.uv(2), WPos=g.wpos(True),
                                       LPos=g.transform(g.wpos(True), "world", "local"), View=g.world("ViewPos"), Cam=g.camera(),
                                       Time=g.world("WorldTime"), Box=g.node(unreal.MaterialExpressionConstant2Vector, r=box[0], g=box[1]),
                                       Amount=g.world("Rain"), Density=g.scalar("Density", RAIN_SHARE),
                                       Cover=g.texobj("Cover", "T_cover_D", "linear"),
                                       Rect=g.vector4("Rect", (-48.0, 48.0, -40.0, 110.0))))
        pixel = g.custom(RAIN_PIXEL, dict(common, Depth=g.pixel_depth(), Lightning=g.world("Lightning"), UV2=g.uv(2),
                                          Age=g.world("ReleaseAge")),
                         extra=[("OutGlow", F3), ("OutOpacity", F1)])
        g.out(P.MP_WORLD_POSITION_OFFSET, move)
        g.out(P.MP_BASE_COLOR, pixel)
        g.out(P.MP_EMISSIVE_COLOR, pixel, "OutGlow")
        g.out(P.MP_OPACITY, pixel, "OutOpacity")
        g.finish()

    g = Graph("M_Splash", mpc, **translucent)
    move = g.custom("""
float cu = UV0.x, cv = 1.0 - UV0.y;
float3 p = LPos - float3(0.0, cu - 0.5, cv - 0.5);
p.xy = View.xy + (frac((p.xy - View.xy) / 2200.0 + 0.5) - 0.5) * 2200.0;
float2 design = p.yx / 100.0;
float2 cuv = (design - float2(Rect.x, Rect.z)) / float2(Rect.y - Rect.x, Rect.w - Rect.z);
float cover = Texture2DSampleLevel(Cover, CoverSampler, cuv, 0).r * 40.0;
bool roof = design.x > -17.4 && design.x < -7.3 && design.y > 28.9 && design.y < 45.8 && View.z > 900.0;
p.z = roof ? 1011.0 : 0.8;
float keep = (roof || cover < 0.5) ? 1.0 : 0.0;
keep *= step(frac(UV1.x * 13.7 + UV1.y * 7.3), Density * Amount);
float age = frac(Time / (0.36 + 0.4 * UV1.x) + UV1.y);
float3 toCam = normalize(Cam - p);
float3 pos;
if (UV2.x < 0.55)
{
    float size = 2.0 + age * 15.0;
    pos = p + float3((cu - 0.5) * size, (cv - 0.5) * size, 0.0) * keep;
}
else
{
    float3 side = normalize(cross(float3(0.0, 0.0, 1.0), toCam));
    float tall = 2.0 + 9.0 * sin(saturate(age * 1.6) * 3.14159) * (0.5 + UV2.y);
    pos = p + (side * (cu - 0.5) * (3.0 + age * 7.0) + float3(0.0, 0.0, cv * tall)) * keep;
}
return pos - WPos;
""", dict(UV0=g.uv(0), UV1=g.uv(1), UV2=g.uv(2), WPos=g.wpos(True), LPos=g.transform(g.wpos(True), "world", "local"),
          View=g.world("ViewPos"), Cam=g.camera(), Time=g.world("WorldTime"), Cover=g.texobj("Cover", "T_cover_D", "linear"),
          Rect=g.vector4("Rect", (-48.0, 48.0, -40.0, 110.0)),
          Amount=g.world("Rain"), Density=g.scalar("Density", SPLASH_SHARE)))
    pixel = g.custom("""
float2 q = float2(UV0.x, 1.0 - UV0.y) * 2.0 - 1.0;
float age = frac(Time / (0.36 + 0.4 * UV1.x) + UV1.y);
float a;
if (UV2.x < 0.55)
{
    a = smoothstep(0.16, 0.0, abs(length(q) - 0.78)) * (1.0 - age) * 0.55;
}
else
{
    float spikes = step(0.55, frac(q.x * 2.7 + UV2.y * 5.0)) * smoothstep(1.0, -0.2, q.y + abs(q.x) * 0.6);
    a = spikes * (1.0 - age) * 0.75;
}
OutGlow = float3(0.07, 0.10, 0.13);
OutOpacity = a * saturate((Depth - 25.0) / 60.0);
return float3(0.65, 0.78, 0.9);
""", dict(UV0=g.uv(0), UV1=g.uv(1), UV2=g.uv(2), Time=g.world("WorldTime"), Depth=g.pixel_depth()),
        extra=[("OutGlow", F3), ("OutOpacity", F1)])
    g.out(P.MP_WORLD_POSITION_OFFSET, move)
    g.out(P.MP_BASE_COLOR, pixel)
    g.out(P.MP_EMISSIVE_COLOR, pixel, "OutGlow")
    g.out(P.MP_OPACITY, pixel, "OutOpacity")
    g.finish()

    # falling water with a fixed home: canopy curtain and metro drips
    for name, drop, gap, follow in (("M_Runoff", 306.0, 0.0, 1.0), ("M_Drip", 375.0, 2.6, 0.0)):
        g = Graph(name, mpc, **translucent)
        move = g.custom("""
float cu = UV0.x, cv = 1.0 - UV0.y;
float3 p = WPos - float3(0.0, cu - 0.5, cv - 0.5);
float fall = sqrt(2.0 * Drop / 981.0);
float period = fall + Gap * UV1.x;
float tau = frac(Time / max(period, 0.1) + UV1.y) * period;
float keep = step(tau, fall) * step(frac(UV1.x * 13.7 + UV1.y * 7.3), lerp(1.0, Amount, Follow));
tau = min(tau, fall);
p.z -= 490.5 * tau * tau;
float speed = 981.0 * tau;
float3 toCam = normalize(Cam - p);
float3 side = normalize(cross(float3(0.0, 0.0, 1.0), toCam));
float3 up = normalize(cross(toCam, side));
float wide = max(lerp(0.45, 1.0, Freeze), length(Cam - p) * 0.0004);
float tall = max(lerp(speed * 0.022, 1.3, Freeze), wide);
float3 along = normalize(lerp(float3(0.0, 0.0, 1.0), up, Freeze));
float3 pos = p + (side * (cu - 0.5) * wide + along * (cv - 0.5) * tall) * keep;
return pos - WPos;
""", dict(UV0=g.uv(0), UV1=g.uv(1), WPos=g.wpos(True), Cam=g.camera(), Time=g.world("WorldTime"), Freeze=g.world("Freeze"),
          Drop=g.scalar("Drop", drop), Gap=g.scalar("Gap", gap),
          Amount=g.world("Rain"), Follow=g.scalar("Follow", follow)))
        pixel = g.custom(RAIN_PIXEL, dict(UV0=g.uv(0), Freeze=g.world("Freeze"), Depth=g.pixel_depth(), Lightning=g.world("Lightning"),
                                          UV2=g.uv(1), Age=g.world("ReleaseAge")),
                         extra=[("OutGlow", F3), ("OutOpacity", F1)])
        boost = g.custom("return saturate(A * 1.8);", dict(A=(pixel, "OutOpacity")), out=F1)
        g.out(P.MP_WORLD_POSITION_OFFSET, move)
        g.out(P.MP_BASE_COLOR, pixel)
        g.out(P.MP_EMISSIVE_COLOR, pixel, "OutGlow")
        g.out(P.MP_OPACITY, boost)
        g.finish()

    g = Graph("M_Steam", mpc, **translucent)
    move = g.custom("""
float cu = UV0.x, cv = 1.0 - UV0.y;
float scale = max(length(Up), 0.01);
float3 local_ = LPos - float3(0.0, cu - 0.5, cv - 0.5);
float a = frac(Time / 5.2 + UV1.y);
float3 p = Pivot + float3(local_.x, local_.y, 0.0) * scale * (1.0 + a) + float3(-26.0, 40.0, 215.0) * a * scale;
p.x += sin(a * 6.0 + UV1.x * 9.0) * 14.0 * a;
float size = (24.0 + 96.0 * a) * scale * (0.7 + 0.6 * UV2.x);
float3 toCam = normalize(Cam - p);
float3 side = normalize(cross(float3(0.0, 0.0, 1.0), toCam));
float3 up = normalize(cross(toCam, side));
return p + side * (cu - 0.5) * size + up * (cv - 0.5) * size - WPos;
""", dict(UV0=g.uv(0), UV1=g.uv(1), UV2=g.uv(2), WPos=g.wpos(True), LPos=g.transform(g.wpos(True), "world", "local"),
          Pivot=g.transform(g.const3(0, 0, 0), "local", "world"), Up=local_axis(g, (0, 0, 1)),
          Cam=g.camera(), Time=g.world("WorldTime")))
    pixel = g.custom("""
float2 uv = float2(UV0.x, 1.0 - UV0.y);
float a = frac(Time / 5.2 + UV1.y);
float puff = Texture2DSample(Tex, TexSampler, uv).r;
OutOpacity = puff * sin(saturate(a) * 3.14159) * 0.17 * saturate((Depth - 40.0) / 150.0);
OutGlow = float3(0.012, 0.018, 0.024);
return float3(0.75, 0.82, 0.9);
""", dict(UV0=g.uv(0), UV1=g.uv(1), Time=g.world("WorldTime"), Tex=g.texobj("Tex", "T_puff_D", "masks"), Depth=g.pixel_depth()),
        extra=[("OutGlow", F3), ("OutOpacity", F1)])
    g.out(P.MP_WORLD_POSITION_OFFSET, move)
    g.out(P.MP_BASE_COLOR, pixel)
    g.out(P.MP_EMISSIVE_COLOR, pixel, "OutGlow")
    g.out(P.MP_OPACITY, pixel, "OutOpacity")
    g.finish()

    g = Graph("M_Burst", mpc, **translucent)
    move = g.custom("""
float cu = UV0.x, cv = 1.0 - UV0.y;
float age = RealT - Start;
float a = UV1.x * 6.28318, phi = UV1.y * 1.25;
float3 d = float3(cos(a) * sin(phi), sin(a) * sin(phi), cos(phi));
float3 dir = normalize(BX * d.x + BY * d.y + BZ * d.z + 1e-4);
float size = length(BZ);
float speed = (70.0 + 270.0 * UV2.x) * size;
float3 p = Pivot + dir * speed * age - float3(0.0, 0.0, 490.0 * age * age);
float life = 0.28 + 0.4 * UV2.y;
float keep = (age >= 0.0 && age < life) ? 1.0 : 0.0;
float3 toCam = normalize(Cam - p);
float3 side = normalize(cross(float3(0.0, 0.0, 1.0), toCam));
float3 up = normalize(cross(toCam, side));
float wide = (0.9 + 1.5 * UV2.y) * (1.0 - saturate(age / life) * 0.6) * min(size, 1.4);
return p + (side * (cu - 0.5) + up * (cv - 0.5) * 1.8) * wide * keep - WPos;
""", dict(UV0=g.uv(0), UV1=g.uv(1), UV2=g.uv(2), WPos=g.wpos(True), Cam=g.camera(), RealT=g.world("RealTime"),
          Start=g.scalar("Start", -100.0), Pivot=g.transform(g.const3(0, 0, 0), "local", "world"),
          BX=local_axis(g, (1, 0, 0)), BY=local_axis(g, (0, 1, 0)), BZ=local_axis(g, (0, 0, 1))))
    pixel = g.custom("""
float2 q = float2(UV0.x, 1.0 - UV0.y) * 2.0 - 1.0;
OutOpacity = smoothstep(1.0, 0.3, length(q)) * saturate(Strength);
OutGlow = float3(0.10, 0.22, 0.30) * Strength;
return float3(0.7, 0.85, 0.95);
""", dict(UV0=g.uv(0), Strength=g.scalar("Strength", 1.0)), extra=[("OutGlow", F3), ("OutOpacity", F1)])
    g.out(P.MP_WORLD_POSITION_OFFSET, move)
    g.out(P.MP_BASE_COLOR, pixel)
    g.out(P.MP_EMISSIVE_COLOR, pixel, "OutGlow")
    g.out(P.MP_OPACITY, pixel, "OutOpacity")
    g.finish()

    g = Graph("M_Ring", mpc, blend_mode=unreal.BlendMode.BLEND_ADDITIVE, two_sided=True,
              shading_model=unreal.MaterialShadingModel.MSM_UNLIT)
    n = g.custom("""
float age = RealT - Start;
float r = length(UV * 2.0 - 1.0);
float front = 1.0 - exp(-age * 3.2);
float ring = exp(-pow((r - front * 0.93) * 17.0, 2.0)) + 0.5 * exp(-pow((r - front * 0.55) * 22.0, 2.0));
float core = exp(-r * r * 30.0) * exp(-age * 14.0);
float fade = exp(-age * 2.6) * step(0.0, age) * step(age, 1.6) * step(r, 1.0);
return float3(0.22, 0.72, 1.0) * (ring * 4.5 + core * 14.0) * fade * Strength;
""", dict(UV=g.uv(), RealT=g.world("RealTime"), Start=g.scalar("Start", -100.0), Strength=g.scalar("Strength", 1.0)))
    g.out(P.MP_EMISSIVE_COLOR, n)
    g.finish()

    g = Graph("M_Sky", mpc, shading_model=unreal.MaterialShadingModel.MSM_UNLIT, two_sided=True, is_sky=True)
    n = g.custom("""
float3 d = normalize(WPos - Cam);
float2 uv = float2(atan2(d.x, d.y) / 6.28318 + 0.5, acos(clamp(d.z, -1.0, 1.0)) / 3.14159);
float3 t = Texture2DSampleLevel(Tex, TexSampler, uv, 0.0).rgb;
return t * Strength + float3(0.55, 0.66, 0.9) * Lightning * 2.2 * saturate(d.z + 0.3);
""", dict(WPos=g.wpos(), Cam=g.camera(), Tex=g.texobj("Tex", "T_sky_C"), Strength=g.scalar("Strength", 0.85),
          Lightning=g.world("Lightning")))
    g.out(P.MP_EMISSIVE_COLOR, n)
    g.finish()


def local_axis(g, axis):
    """World direction (with scale) of one local axis."""
    W = unreal.MaterialVectorCoordTransformSource.TRANSFORMSOURCE_LOCAL
    T = unreal.MaterialVectorCoordTransform.TRANSFORM_WORLD
    v = g.const3(*axis)
    e = g.node(unreal.MaterialExpressionTransform, transform_source_type=W, transform_type=T)
    MEL.connect_material_expressions(v, "", e, "")
    return e


# ------------------------------------------------------------------ instances
def instance(name, parent, scalars=(), vectors=(), textures=()):
    mi = fresh(name, unreal.MaterialInstanceConstantFactoryNew(), unreal.MaterialInstanceConstant)
    MEL.set_material_instance_parent(mi, parent)
    for key, value in scalars:
        MEL.set_material_instance_scalar_parameter_value(mi, key, float(value))
    for key, value in vectors:
        v = list(value) + [1.0] * (4 - len(value))
        MEL.set_material_instance_vector_parameter_value(mi, key, unreal.LinearColor(*v))
    for key, value in textures:
        MEL.set_material_instance_texture_parameter_value(mi, key, tex(value))
    MEL.update_material_instance(mi)
    unreal.EditorAssetLibrary.save_loaded_asset(mi)
    return mi


EMISSIVE_GAIN = 1.0

MASTER_OF = dict(surface="M_Surface", flat="M_Flat", emissive="M_Emissive", window="M_Window", far_tower="M_FarTower",
                 led="M_LED", card="M_Card", street="M_Street", banner="M_Banner", leaflet="M_Leaflet", canopy="M_Canopy",
                 glass="M_Glass", eyeball="M_Eyeball", eyeskin="M_EyeSkin", eyewet="M_EyeWet", porcelain="M_Porcelain",
                 skin="M_Skin", glint="M_Glint", poncho="M_Poncho")


def build_instances():
    made = {}
    for key, d in materials_def.MATERIALS.items():
        kind = d["master"]
        parent = unreal.load_asset(f"{MAT}/{MASTER_OF[kind]}")
        s, v, t = [], [], []
        if kind == "surface":
            s = [("Tile", d["tile"]), ("RoughWet", d["rough"][0]), ("RoughDry", d["rough"][1]), ("Wet", d["wet"]),
                 ("Strength", d["normal"]), ("Metal", d["metal"]), ("Spec", d["spec"])]
            v = [("Tint", d["tint"])]
            t = [("TexC", f"T_{d['tex']}_C"), ("TexN", f"T_{d['tex']}_N"), ("TexD", f"T_{d['tex']}_D")]
        elif kind == "flat":
            s = [("Rough", d["rough"]), ("Metal", d["metal"]), ("Spec", d["spec"]), ("Wet", d["wet"]),
                 ("Strength", d["normal"]), ("Tile", d["tile"])]
            v = [("Color", d["color"])]
            t = [("TexN", f"T_{d['tex_normal']}_N")]
        elif kind == "emissive":
            s = [("Strength", d["strength"] * EMISSIVE_GAIN), ("Flicker", d["flicker"])]
            v = [("Color", d["color"])]
        elif kind in ("window", "led", "card"):
            s = [("Strength", d["strength"])]
            if "rough" in d:
                s.append(("Rough", d["rough"]))
            t = [("Image" if kind == "led" else "Tex", f"T_{d['tex']}_C")]
        elif kind == "street":
            s = [("Tile", d["tile"]), ("PuddleAmount", d.get("puddle", 0.75)), ("Flood", d.get("flood", 0.0))]
            t = [("TexC", f"T_{d['tex']}_C"), ("TexN", f"T_{d['tex']}_N"), ("TexD", f"T_{d['tex']}_D")]
        elif kind in ("banner", "leaflet", "canopy"):
            t = [("Tex", f"T_{d['tex']}_C")]
            if "color" in d:
                v = [("Color", d["color"])]
            elif kind == "canopy":
                v = [("Color", (0.36, 0.44, 0.46))]
        elif kind == "glass":
            s = [("Opacity", d["opacity"]), ("Rough", d["rough"]), ("Glint", d.get("glow", 0.0))]
            v = [("Tint", d["tint"])]
        elif kind == "glint":
            v = [("Color", d["color"])]
        elif kind == "poncho":
            s = [("Opacity", d["opacity"])]
            v = [("Tint", d["tint"])]
        elif kind == "skin":
            v = [("Tint", d["color"])]
        made[key] = instance(f"MI_{key}", parent, s, v, t)
    return made


def build():
    mpc = make_collection()
    m_surface(mpc)
    m_flat(mpc)
    m_emissive(mpc)
    m_window(mpc)
    m_far(mpc)
    m_led(mpc)
    m_card(mpc)
    m_street(mpc)
    m_cloths(mpc)
    m_glass(mpc)
    m_eye(mpc)
    m_organic(mpc, "M_EyeSkin", "T_skin_C", "local", 9.0, (0.62, 0.47, 0.43), 0.3, 0.55)
    m_organic(mpc, "M_Porcelain", "T_porcelain_C", "instance", 0.32, (0.90, 0.79, 0.77), 0.16, 0.7, catch=0.17)
    m_organic(mpc, "M_Skin", "T_skin_C", "instance", 0.14, (0.30, 0.17, 0.13), 0.38, 0.45)
    m_small(mpc)
    m_weather(mpc)
    made = build_instances()
    unreal.log(f"[EyesDown] materials: {len(made)} instances")
    return made


if __name__ == "__main__":
    build()
