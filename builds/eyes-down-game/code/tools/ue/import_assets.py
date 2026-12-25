"""Imports textures, meshes and sounds from source_assets into /Game/EyesDown and wires their materials."""
import json
import os

import unreal

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SRC = os.path.join(ROOT, "source_assets")
GAME = "/Game/EyesDown"
AT = unreal.AssetToolsHelpers.get_asset_tools()
LIB = unreal.EditorAssetLibrary

# Meshes drawn with world position offset keep the classic pipeline, as do translucent ones.
NO_NANITE_SLOTS = {"banner", "leaflet", "canopy", "laundry", "glass", "glass_dirty", "bottle", "poncho", "eyewet"}


def command(text):
    unreal.SystemLibrary.execute_console_command(None, text)


def files(folder, ext):
    d = os.path.join(SRC, folder)
    return sorted(os.path.join(d, f) for f in os.listdir(d) if f.lower().endswith(ext))


def task(path, destination, options=None):
    t = unreal.AssetImportTask()
    t.set_editor_property("filename", path)
    t.set_editor_property("destination_path", destination)
    t.set_editor_property("automated", True)
    t.set_editor_property("replace_existing", True)
    t.set_editor_property("save", False)
    if options is not None:
        t.set_editor_property("options", options)
    return t


def import_textures():
    AT.import_asset_tasks([task(p, f"{GAME}/Textures") for p in files("textures", ".png")])
    for p in files("textures", ".png"):
        name = os.path.splitext(os.path.basename(p))[0]
        t = unreal.load_asset(f"{GAME}/Textures/{name}")
        if t is None:
            unreal.log_error(f"[EyesDown] texture failed: {name}")
            continue
        if name == "T_cover_D":
            t.set_editor_property("srgb", False)
            t.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_VECTOR_DISPLACEMENTMAP)
            t.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
            t.set_editor_property("address_x", unreal.TextureAddress.TA_CLAMP)
            t.set_editor_property("address_y", unreal.TextureAddress.TA_CLAMP)
            t.set_editor_property("never_stream", True)
        elif name.endswith("_N"):
            t.set_editor_property("srgb", False)
            t.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
        elif name.endswith("_D"):
            t.set_editor_property("srgb", False)
            t.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_MASKS)
        elif name == "T_sky_C":
            t.set_editor_property("never_stream", True)
        elif name == "T_iris_C":
            t.set_editor_property("address_x", unreal.TextureAddress.TA_CLAMP)
            t.set_editor_property("address_y", unreal.TextureAddress.TA_CLAMP)
        LIB.save_loaded_asset(t)


def mesh_options(skip_degenerates):
    ui = unreal.FbxImportUI()
    ui.set_editor_property("import_mesh", True)
    ui.set_editor_property("import_as_skeletal", False)
    ui.set_editor_property("import_materials", False)
    ui.set_editor_property("import_textures", False)
    ui.set_editor_property("mesh_type_to_import", unreal.FBXImportType.FBXIT_STATIC_MESH)
    d = ui.get_editor_property("static_mesh_import_data")
    d.set_editor_property("combine_meshes", True)
    d.set_editor_property("auto_generate_collision", False)
    d.set_editor_property("generate_lightmap_u_vs", False)
    d.set_editor_property("build_nanite", False)
    d.set_editor_property("remove_degenerates", skip_degenerates)
    d.set_editor_property("normal_import_method", unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    d.set_editor_property("vertex_color_import_option", unreal.VertexColorImportOption.IGNORE)
    return ui


def import_meshes(materials):
    command("Interchange.FeatureFlags.Import.FBX 0")
    with open(os.path.join(SRC, "layout.json"), encoding="utf-8") as f:
        layout = json.load(f)
    simple = {a["mesh"] for a in layout["actors"] if a["type"] == "prop"}
    simple |= {s["mesh"] for s in layout["shards"]} | {"SM_glasspane"}
    cloth = {a["mesh"] for a in layout["actors"] if a["type"] in ("banner", "canopy")}

    paths = files("fbx", ".fbx")
    for p in paths:
        fx = os.path.basename(p).startswith("SM_fx_")
        AT.import_asset_tasks([task(p, f"{GAME}/Meshes", mesh_options(not fx))])

    # The command-line editor does not load this module by itself, and without it the subsystem is None.
    unreal.load_module("StaticMeshEditor")
    sm = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
    fx_materials = dict(fx_rain="M_Rain", fx_rain_near="M_RainNear", fx_splash="M_Splash", fx_burst="M_Burst",
                        fx_runoff="M_Runoff", fx_drip="M_Drip", fx_steam="M_Steam")
    missing = set()
    for p in paths:
        name = os.path.splitext(os.path.basename(p))[0]
        mesh = unreal.load_asset(f"{GAME}/Meshes/{name}")
        if mesh is None:
            unreal.log_error(f"[EyesDown] mesh failed: {name}")
            continue
        fx = name.startswith("SM_fx_")
        slots = []
        for i, slot in enumerate(mesh.get_editor_property("static_materials")):
            key = str(slot.get_editor_property("material_slot_name")).split(".")[0]
            slots.append(key)
            if key in fx_materials:
                material = unreal.load_asset(f"{GAME}/Materials/{fx_materials[key]}")
            else:
                material = materials.get(key)
            if material is None:
                missing.add(key)
                continue
            mesh.set_material(i, material)

        nanite = not fx and not (set(slots) & NO_NANITE_SLOTS)
        settings = sm.get_nanite_settings(mesh)
        settings.set_editor_property("enabled", nanite)
        sm.set_nanite_settings(mesh, settings, apply_changes=True)

        if fx:
            build = sm.get_lod_build_settings(mesh, 0)
            build.set_editor_property("use_full_precision_u_vs", True)
            build.set_editor_property("remove_degenerates", False)
            sm.set_lod_build_settings(mesh, 0, build)
        elif name in simple:
            sm.remove_collisions(mesh)
            sm.add_simple_collisions(mesh, unreal.ScriptCollisionShapeType.BOX)
        else:
            body = mesh.get_editor_property("body_setup")
            body.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        LIB.save_loaded_asset(mesh)
    if missing:
        unreal.log_warning(f"[EyesDown] slots without a material: {sorted(missing)}")
    unreal.log(f"[EyesDown] meshes: {len(paths)} ({len(simple)} with box collision, {len(cloth)} cloth)")


def import_audio():
    paths = files("audio", ".wav")
    AT.import_asset_tasks([task(p, f"{GAME}/Audio") for p in paths])
    for p in paths:
        name = os.path.splitext(os.path.basename(p))[0]
        s = unreal.load_asset(f"{GAME}/Audio/{name}")
        if s is None:
            unreal.log_error(f"[EyesDown] sound failed: {name}")
            continue
        if name.endswith("_loop"):
            s.set_editor_property("looping", True)
            s.set_editor_property("virtualization_mode", unreal.VirtualizationMode.PLAY_WHEN_SILENT)
        LIB.save_loaded_asset(s)
    unreal.log(f"[EyesDown] sounds: {len(paths)}")
