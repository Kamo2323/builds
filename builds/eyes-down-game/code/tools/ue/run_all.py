"""Builds all content from source: textures, materials, meshes, sounds and the map.

    UnrealEditor-Cmd.exe EyesDown.uproject -run=pythonscript -script="<this file>"

tools/build.ps1 does that. Safe to run again: assets are replaced.
"""
import importlib
import os
import sys
import time

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import import_assets
import make_materials

importlib.reload(import_assets)
importlib.reload(make_materials)

MAP = "/Game/EyesDown/Maps/District"


def make_map():
    """The level is empty on purpose: the game builds the district from layout.json at begin play."""
    if unreal.EditorAssetLibrary.does_asset_exist(MAP):
        return
    levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    ok = levels.new_level(MAP) if levels else unreal.EditorLevelLibrary.new_level(MAP)
    if not ok:
        raise RuntimeError("could not create the map")
    if levels:
        levels.save_current_level()


def main():
    start = time.time()
    import_assets.import_textures()
    materials = make_materials.build()
    import_assets.import_meshes(materials)
    import_assets.import_audio()
    make_map()
    unreal.EditorAssetLibrary.save_directory("/Game/EyesDown", only_if_is_dirty=True, recursive=True)
    unreal.log(f"[EyesDown] content built in {time.time() - start:.0f}s")


main()
