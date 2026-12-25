"""The film's own gunship and sentry drones, lifted from final.blend and re-keyed to the game materials."""
import os
from pathlib import Path

import bpy

from edlib import preview_material

FILM_BLEND = str(Path(os.environ.get("EYESDOWN_FILM", Path(__file__).resolve().parents[2] / "film")) / "blend" / "final.blend")

KEYS = {"ship_hull": "gun_metal", "ship_dark": "gun_dark", "ship_glass": "black", "ship_engine": "engine_glow",
        "ship_strobe": "lamp_red", "ship_lamp": "lamp_white", "drone_hull": "gun_metal", "drone_dark": "gun_dark",
        "drone_iris": "lamp_red", "drone_ring": "lamp_white", "drone_red": "lamp_red"}

NAMES = {"gunship": "SM_gunship", "rotor": "SM_ship_rotor_big", "rotor.001": "SM_ship_rotor_small",
         "drone_body_0": "SM_drone", "drone_beacon_0": "SM_drone_beacon", "drone_rotor_0_0": "SM_drone_rotor"}


def load():
    """Returns {kit name: mesh data}. The film's file is opened read-only as a library."""
    with bpy.data.libraries.load(FILM_BLEND, link=False) as (src, dst):
        dst.objects = [n for n in src.objects if n in NAMES]
    out = {}
    for ob in dst.objects:
        me = ob.data.copy()
        me.name = NAMES[ob.name.split(".0")[0] if ob.name not in NAMES else ob.name]
        for i, mt in enumerate(me.materials):
            base = mt.name.split(".")[0]
            me.materials[i] = preview_material(KEYS.get(base, "gun_dark"))
        out[NAMES[ob.name]] = me
        bpy.data.objects.remove(ob)
    return out
