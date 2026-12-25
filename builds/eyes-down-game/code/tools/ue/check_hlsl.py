"""Compile-checks the HLSL in make_materials.py with the Windows SDK's dxc, without Unreal.

    python tools/ue/check_hlsl.py

A stand-in `unreal` module records each custom node and what feeds it; every node is then wrapped in a
function with the matching argument types and compiled. It catches syntax and type mistakes, not Unreal
wiring mistakes.
"""
import glob
import os
import subprocess
import sys
import tempfile
import types

HERE = os.path.dirname(os.path.abspath(__file__))
CUSTOMS = []


class Any:
    """Accepts any attribute access or call, for enums and factories."""

    def __init__(self, name="x"):
        self.__dict__["_name"] = name

    def __getattr__(self, key):
        return Any(f"{self._name}.{key}")

    def __call__(self, *a, **k):
        return Obj(self._name)

    def __str__(self):
        return self._name


class Obj:
    def __init__(self, kind, material=""):
        self.kind, self.material, self.props, self.inputs = kind, material, {}, {}

    def set_editor_property(self, key, value):
        self.props[key] = value

    def get_editor_property(self, key):
        return self.props.get(key, Obj(key))

    def __getattr__(self, key):
        return lambda *a, **k: None


class Cls:
    def __init__(self, name):
        self.name = name

    def __call__(self, *a, **k):
        o = Obj(self.name)
        if a:
            o.props["args"] = a
        return o


class MEL:
    @staticmethod
    def create_material_expression(material, cls, x, y):
        o = Obj(cls.name, material.kind)
        if cls.name == "MaterialExpressionCustom":
            CUSTOMS.append(o)
        return o

    @staticmethod
    def connect_material_expressions(source, pin, target, name):
        target.inputs[name] = (source, pin)
        return True

    @staticmethod
    def connect_material_property(source, pin, prop):
        return True

    def __getattr__(self, key):
        return lambda *a, **k: None


class AssetTools:
    def create_asset(self, name, path, cls, factory):
        return Obj(name)

    def import_asset_tasks(self, tasks):
        pass


def fake_unreal():
    mod = types.ModuleType("unreal")

    def getattr_(name):
        if name == "MaterialEditingLibrary":
            m = MEL()
            return m
        if name == "AssetToolsHelpers":
            return types.SimpleNamespace(get_asset_tools=lambda: AssetTools())
        if name == "EditorAssetLibrary":
            return types.SimpleNamespace(does_asset_exist=lambda p: False, save_loaded_asset=lambda a: None, delete_asset=lambda p: None)
        if name == "load_asset":
            return lambda path: Obj(path.rsplit("/", 1)[-1])
        if name == "LinearColor":
            return lambda *a: a
        if name.startswith("MaterialExpression") or name.startswith("Material") and name.endswith("FactoryNew"):
            return Cls(name)
        if name in ("CustomInput", "CustomOutput", "CollectionScalarParameter", "CollectionVectorParameter"):
            return Cls(name)
        if name in ("log", "log_warning", "log_error"):
            return print
        return Any(name)

    mod.__getattr__ = getattr_
    sys.modules["unreal"] = mod


def type_of(source, pin):
    k = source.kind
    if k == "MaterialExpressionScalarParameter":
        return "float"
    if k == "MaterialExpressionComponentMask":
        return "float3"
    if k == "MaterialExpressionAppendVector":
        return "float4"
    if k == "MaterialExpressionCollectionParameter":
        name = source.props.get("parameter_name", "")
        return "float4" if name in ("ViewPos", "EyeCentre", "EyeGaze") or name.startswith("Ripple") else "float"
    if k in ("MaterialExpressionTextureCoordinate", "MaterialExpressionConstant2Vector"):
        return "float2"
    if k in ("MaterialExpressionPixelDepth", "MaterialExpressionFresnel", "MaterialExpressionTwoSidedSign"):
        return "float"
    if k == "MaterialExpressionTextureObjectParameter":
        return "texture"
    if k == "MaterialExpressionCustom":
        if pin:
            for o in source.props["additional_outputs"]:
                if o.props["output_name"] == pin:
                    return width(o.props["output_type"])
            raise RuntimeError(f"no output {pin}")
        return width(source.props["output_type"])
    return "float3"


def width(t):
    return {"CMOT_FLOAT1": "float", "CMOT_FLOAT2": "float2", "CMOT_FLOAT3": "float3"}[str(t).split(".")[-1]]


def find_dxc():
    hits = sorted(glob.glob(os.path.join(os.environ.get("ProgramFiles(x86)", ""), r"Windows Kits\10\bin\*\x64\dxc.exe")))
    if not hits:
        raise SystemExit("dxc.exe not found in the Windows SDK")
    return hits[-1]


def main():
    fake_unreal()
    sys.path.insert(0, HERE)
    import make_materials
    make_materials.build()
    dxc = find_dxc()
    failures = 0
    for index, node in enumerate(CUSTOMS):
        names = [i.props["input_name"] for i in node.props["inputs"]]
        args, textures, call = [], [], []
        missing = [n for n in names if n not in node.inputs]
        if missing:
            print(f"FAIL {node.material} node {index}: unconnected inputs {missing}")
            failures += 1
            continue
        for n in names:
            kind = type_of(*node.inputs[n])
            if kind == "texture":
                textures.append(f"Texture2D {n};\nSamplerState {n}Sampler;\n")
            else:
                args.append(f"{kind} {n}")
                call.append(f"({kind})seed")
        outs = []
        for o in node.props["additional_outputs"]:
            t = width(o.props["output_type"])
            args.append(f"out {t} {o.props['output_name']}")
            outs.append((t, o.props["output_name"]))
        ret = width(node.props["output_type"])
        decl = "".join(f"    {t} {n};\n" for t, n in outs)
        call += [n for _, n in outs]
        macros = ("#define Texture2DSample(t, s, uv) (t).Sample(s, uv)\n"
                  "#define Texture2DSampleLevel(t, s, uv, l) (t).SampleLevel(s, uv, l)\n")
        src = macros + "".join(textures) + f"{ret} Node({', '.join(args)})\n{{\n{node.props['code']}\n}}\n"
        src += "float4 main(float4 seed4 : TEXCOORD0) : SV_Target\n{\n    float seed = seed4.x;\n" + decl
        src += f"    {ret} r = Node({', '.join(call)});\n"
        total = "r" if ret == "float" else "dot(r, 1.0)"
        for t, n in outs:
            total += f" + {n}" if t == "float" else f" + dot({n}, 1.0)"
        src += f"    return {total};\n}}\n"
        path = os.path.join(tempfile.gettempdir(), f"ed_hlsl_{index}.hlsl")
        with open(path, "w", encoding="utf-8") as f:
            f.write(src)
        result = subprocess.run([dxc, "-T", "ps_6_0", "-E", "main", "-Fo", path + ".bin", path], capture_output=True, text=True)
        if result.returncode:
            failures += 1
            print(f"FAIL {node.material} node {index}")
            print(result.stderr[:2000])
        else:
            print(f"ok   {node.material} node {index}")
        for p in (path, path + ".bin"):
            if os.path.exists(p):
                os.remove(p)
    print(f"{len(CUSTOMS)} custom nodes, {failures} failed")
    raise SystemExit(1 if failures else 0)


main()
