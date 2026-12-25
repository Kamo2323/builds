"""Assemble any shot from the sets (A), effects (B), camera and lights. Director-owned.

One recipe per shot; everything is rebuilt from code each time.
"""
import json
import os
import sys
import traceback

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for p in (ROOT, HERE, os.path.join(ROOT, "street"), os.path.join(ROOT, "fx")):
    if p not in sys.path:
        sys.path.insert(0, p)

import common  # noqa: E402
import lighting  # noqa: E402
import pdc  # noqa: E402
import tune  # noqa: E402

STREET_BOUNDS = ((-3.3, -6.0, 0.0), (3.3, 40.0, 0.0))


def _call(events, missing, module, name, *args, **kwargs):
    fn = getattr(module, name, None) if module else None
    if fn is None:
        missing.append(name)
        return None
    try:
        out = fn(*args, **kwargs) or {}
    except Exception:
        traceback.print_exc()
        missing.append(name + " (failed)")
        return None
    events.extend([list(e) for e in out.get("events", [])])
    return out


def _import(name):
    try:
        return __import__(name, fromlist=["_"])
    except Exception:
        traceback.print_exc()
        return None


def build(shot, use_fx=True, use_sets=True):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    sets = _import("street.sets") if use_sets else None
    fx = _import("fx.effects") if use_fx else None
    events, missing = [], []
    a, b = common.shot_frames(shot)
    scene.frame_start, scene.frame_end = a, b
    S = lambda name, *x, **k: _call(events, missing, sets, name, scene, *x, **k)
    F = lambda name, *x, **k: _call(events, missing, fx, name, scene, *x, **k)

    if shot == "S01":
        S("build_street", "ashfall")
        F("build_roof_collapse", t0_frame=1)
        F("add_pumice_blanket", STREET_BOUNDS, 0.45)
        F("add_pumice_fall", ((-4.0, -2.0, 0.0), (4.0, 22.0, 9.0)), 1.0, a, b, seed=11)
        F("add_pumice_fall", ((-1.6, 1.3, 0.0), (2.0, 6.5, 6.0)), 2.2, a, b, seed=77)  # streaks close to the lens
        F("add_eruption_column", common.SUMMIT, a, b, (a - 2000, a - 1400, a - 800))
    elif shot == "S02":
        S("build_street", "sunny")
        # the same porch, that morning: built far before its collapse and without its load of pumice
        roof = F("build_roof_collapse", t0_frame=b + 10000)
        if roof:
            events[:] = [e for e in events if e[0] <= b]
            for ob in bpy.data.objects:
                if ob.name.startswith("B_load"):
                    ob.hide_render = True
    elif shot == "S03":
        S("build_room", "morning")
        F("add_dust", ((0.0, 1.0, 2.0), (2.0, 5.0, 3.1)), common.TREMOR_ROOM, b, 0.8, seed=31)
    elif shot == "S04":
        S("build_vista")
        F("add_eruption_column", common.SUMMIT, a, b, (a, a + 56, a + 120))
    elif shot == "S05":
        S("build_room", "buried")
        F("add_room_pumice", a, b - 6)
    elif shot == "S06":
        S("build_room", "night")
        F("add_room_pumice", a - 400, a - 100)  # the kitchen behind the partition is already filled
        F("add_room_window_pumice")
        F("build_wall_failure", t0_frame=common.WALL_FAIL)
        F("add_oil_lamp_flame", (3.7, 2.45, 0.55), a, b, out_frame=common.LAMP_OUT)
    elif shot == "S07a":
        S("build_vista")
        F("add_eruption_column", common.SUMMIT, a, b, (a - 2000, a - 1400, a - 800))
        events.extend([list(e) for e in pdc.build(scene, "vista", (a, b))["events"]])
    elif shot == "S07b":
        S("build_street", "ashfall")
        F("add_pumice_blanket", STREET_BOUNDS, 2.4)
        events.extend([list(e) for e in pdc.build(scene, "street", (a, b))["events"]])
    elif shot == "S08":
        S("build_room", "excavated")

    if shot in ("S01", "S07a"):
        # the director's lit volume replaces the specialists' column; their lightning bolts stay
        for ob in bpy.data.objects:
            if ob.name.startswith(("B_billow", "B_envelope")):
                ob.hide_render = True
                ob.hide_viewport = True
        pdc.column(scene, (a, b), pdc.column_config(shot, (a, b)))

    tune.tune(scene, shot)
    common.make_camera(scene, shot, shake=shot not in ("S08",))
    light = lighting.light_shot(scene, shot)
    tune.after_light(scene, shot)
    events.extend([list(e) for e in light["events"]])
    scene.frame_set(a)
    info = {"shot": shot, "frames": [a, b], "exposure": light["exposure"], "events": events, "missing": missing}
    os.makedirs(os.path.join(ROOT, "renders", "events"), exist_ok=True)
    with open(os.path.join(ROOT, "renders", "events", shot + ".json"), "w") as fh:
        json.dump(info, fh, indent=1, default=str)
    print("[shots]", shot, "missing:", missing)
    return scene, info
