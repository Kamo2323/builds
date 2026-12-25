#!/usr/bin/env python3
"""Generate all audio assets for 'World in a Bottle' using earshot."""
import json
import os
import time
from pathlib import Path
from earshot import api

OUT_DIR = Path("bottle/audio/assets")
OUT_DIR.mkdir(parents=True, exist_ok=True)

ASSETS = [
    # 1. Desk & Exterior Room
    ("room_tone",       dict(sound="room_tone/quiet", dur=16.0, loop=True)),
    ("clock_tick",      dict(sound="clock/ticktock",  dur=16.0, loop=True, bright=-0.25)),
    ("cursor_press",    dict(sound="click/cursor",    seed=0, bright=-0.1)),
    ("cursor_release",  dict(sound="click/cursor",    seed=1, bright=0.25, size=-0.3)),
    ("orbit_drag_1",    dict(sound="slide/sweep",     seed=0, bright=-0.35, size=0.2)),
    ("orbit_drag_2",    dict(sound="slide/sweep",     seed=1, bright=-0.35, size=0.3)),
    ("glass_set",       dict(sound="glass/set",       seed=0, bright=-0.15, space=0.2)),
    ("glass_tap",       dict(sound="glass/tap",       seed=0, bright=0.1, space=0.3)),

    # 2. Ocean Storm & Weather Beds (16-18s so we can equal-power crossfade to seamless 12.000s)
    ("waves_rocks",     dict(sound="waves/rocks",     dur=18.0, loop=True, energy=0.35, size=0.3, width=0.5)),
    ("waves_pebbles",   dict(sound="waves/pebbles",   dur=18.0, loop=True, energy=0.25, bright=0.15, width=0.5)),
    ("wind_gale",       dict(sound="wind/gale",       dur=18.0, loop=True, energy=0.35, space=0.35, width=0.6)),
    ("wind_window",     dict(sound="wind/window",     dur=16.0, loop=True, bright=-0.2, energy=0.25, width=0.5)),
    ("rain_wood",       dict(sound="rain/wood",       dur=18.0, loop=True, energy=0.3, width=0.5)),
    ("rain_water",      dict(sound="rain/water",      dur=16.0, loop=True, energy=0.3, width=0.6)),
    ("rain_glass",      dict(sound="rain/window",     dur=16.0, loop=True, energy=0.25, width=0.4)),
    ("underwater",      dict(sound="underwater/deep", dur=16.0, loop=True, bright=-0.2, size=0.3)),

    # 3. Thunder & Lightning (6 bolts synced to FLASHES in main.js)
    ("thunder_crack_1", dict(sound="thunder/crack",   seed=0, energy=0.55, size=0.45, space=0.4)),
    ("thunder_crack_2", dict(sound="thunder/crack",   seed=1, energy=0.50, size=0.50, space=0.45)),
    ("thunder_clap_1",  dict(sound="thunder/clap",    seed=0, energy=0.45, size=0.35, space=0.4)),
    ("thunder_dist_1",  dict(sound="thunder/distant", seed=0, size=0.25, space=0.3)),
    ("thunder_dist_2",  dict(sound="thunder/roll",    seed=1, size=0.20, space=0.3)),
    ("thunder_dist_3",  dict(sound="thunder/distant", seed=2, size=0.20, space=0.3)),

    # 4. Glass Portal Transitions (3.95s IN, 9.80s OUT)
    ("dive_riser",      dict(sound="rise/breath",     seed=0, dur=1.25, size=0.35, bright=-0.1, space=0.3)),
    ("dive_whoosh",     dict(sound="whoosh_big/swell",seed=0, dur=1.15, size=0.50, bright=-0.15)),
    ("dive_sub",        dict(sound="sub_drop/pro",    seed=0, dur=1.40, size=0.35)),
    ("wine_glass_a4",   dict(sound="note/wine_glass", pitch="A4", dur=2.8, space=0.65, bright=-0.1)),
    ("wine_glass_d5",   dict(sound="note/wine_glass", pitch="D5", dur=2.6, space=0.65, bright=-0.15)),
    ("exit_swoosh",     dict(sound="swoosh/out",      seed=0, dur=0.95, size=0.35, bright=-0.15)),
    ("exit_whoosh",     dict(sound="whoosh/low",      seed=0, dur=1.45, size=0.35, bright=-0.25)),

    # 5. Sailing Ship Foley (4.0s - 5.8s)
    ("ship_creak_1",    dict(sound="floor/creak",     seed=0, size=0.65, bright=-0.45, space=0.25)),
    ("ship_creak_2",    dict(sound="door/creak",      seed=1, size=0.70, bright=-0.50, space=0.25)),
    ("sail_flap_1",     dict(sound="cloth/flag",      seed=0, size=0.45, energy=0.50, bright=-0.15)),
    ("sail_flap_2",     dict(sound="whoosh/cloth",    seed=1, size=0.55, energy=0.45, bright=-0.20)),
    ("rigging_whip",    dict(sound="whoosh/rope",     seed=0, size=0.25, energy=0.30, bright=-0.15)),
    ("bow_splash_1",    dict(sound="splash/big",      seed=0, size=0.55, energy=0.50, bright=-0.10)),
    ("bow_splash_2",    dict(sound="splash/big",      seed=1, size=0.45, energy=0.45, bright=-0.15)),
    ("cliff_splash_1",  dict(sound="splash/big",      seed=2, size=0.65, energy=0.55, bright=-0.20)),
    ("cliff_splash_2",  dict(sound="splash/plunge",   seed=0, size=0.50, energy=0.40, bright=-0.15)),

    # 6. Harbour Town, Chapel & Lighthouse Beam (6.2s - 9.6s)
    ("chapel_bell_d3",  dict(sound="note/church_bell",pitch="D3", dur=4.5, space=0.80, bright=-0.35)),
    ("chapel_bell_a3",  dict(sound="note/church_bell",pitch="A3", dur=4.0, space=0.80, bright=-0.40)),
    ("town_hearth",     dict(sound="fire/camp",       dur=16.0, loop=True, bright=-0.35)),
    ("town_tavern",     dict(sound="cafe/busy",       dur=16.0, loop=True, bright=-0.40)),
    ("beam_cymbal",     dict(sound="swell/cymbal",    seed=0, dur=2.2, bright=0.10, space=0.60)),
    ("beam_bowl",       dict(sound="note/singing_bowl",pitch="A4", dur=3.2, space=0.75, bright=-0.10)),
    ("beam_glass_pad",  dict(sound="pad/glass",       pitch="D4", dur=2.8, space=0.70, bright=0.05)),

    # 7. Cinematic Emotional Score (D minor -> Bbmaj7 -> F -> A -> Dm, real instruments + warm pads)
    ("drone_d2",        dict(sound="drone/dark",      pitch="D2", dur=6.0, bright=-0.45, space=0.5)),
    ("pad_strings_d3",  dict(sound="pad/strings",     pitch="D3", dur=4.2, bright=-0.25, space=0.75)),
    ("pad_strings_a3",  dict(sound="pad/strings",     pitch="A3", dur=4.0, bright=-0.25, space=0.75)),
    ("pad_warm_bb2",    dict(sound="pad/warm",        pitch="Bb2",dur=4.0, bright=-0.30, space=0.75)),
    ("pad_strings_f3",  dict(sound="pad/strings",     pitch="F3", dur=4.0, bright=-0.20, space=0.75)),
    ("pad_warm_c3",     dict(sound="pad/warm",        pitch="C3", dur=3.8, bright=-0.25, space=0.75)),
    ("pad_air_d4",      dict(sound="pad/air",         pitch="D4", dur=3.6, bright=-0.10, space=0.80)),

    # Delicate Felt Piano & Harp notes (warmth in the glowing town)
    ("piano_d3",        dict(sound="note/felt_piano", pitch="D3", dur=3.5, space=0.65, bright=-0.20)),
    ("piano_a3",        dict(sound="note/felt_piano", pitch="A3", dur=3.2, space=0.65, bright=-0.15)),
    ("piano_d4",        dict(sound="note/felt_piano", pitch="D4", dur=3.2, space=0.65, bright=-0.15)),
    ("piano_e4",        dict(sound="note/felt_piano", pitch="E4", dur=3.0, space=0.65, bright=-0.15)),
    ("piano_f4",        dict(sound="note/felt_piano", pitch="F4", dur=3.2, space=0.65, bright=-0.15)),
    ("piano_a4",        dict(sound="note/felt_piano", pitch="A4", dur=3.4, space=0.70, bright=-0.10)),
    ("piano_c5",        dict(sound="note/felt_piano", pitch="C5", dur=3.2, space=0.70, bright=-0.10)),
    ("piano_d5",        dict(sound="note/felt_piano", pitch="D5", dur=3.4, space=0.70, bright=-0.10)),

    ("harp_d4",         dict(sound="note/harp",       pitch="D4", dur=3.2, space=0.70, bright=-0.10)),
    ("harp_f4",         dict(sound="note/harp",       pitch="F4", dur=3.2, space=0.70, bright=-0.10)),
    ("harp_a4",         dict(sound="note/harp",       pitch="A4", dur=3.4, space=0.70, bright=-0.05)),
    ("harp_c5",         dict(sound="note/harp",       pitch="C5", dur=3.2, space=0.70, bright=-0.05)),
    ("harp_d5",         dict(sound="note/harp",       pitch="D5", dur=3.4, space=0.70, bright=-0.05)),
    ("harp_f5",         dict(sound="note/harp",       pitch="F5", dur=3.4, space=0.75, bright=-0.10)),
    ("celesta_a5",      dict(sound="note/celesta",    pitch="A5", dur=2.6, space=0.75, bright=-0.15)),
    ("celesta_d5",      dict(sound="note/celesta",    pitch="D5", dur=2.6, space=0.75, bright=-0.15)),
]

t0 = time.time()
manifest = {}
for name, kwargs in ASSETS:
    out_path = str(OUT_DIR / f"{name}.wav")
    if os.path.exists(out_path):
        print(f"  [skip] {name}")
        continue
    res = api.make(out=out_path, sr=48000, bits=24, **kwargs)
    take = res["takes"][0]
    manifest[name] = {
        "sound": kwargs["sound"],
        "dur_s": take.get("dur_s"),
        "peak_s": take.get("peak_s"),
        "onset_s": take.get("onset_s"),
        "lufs_max": take.get("lufs_max"),
        "ok": take.get("checks", {}).get("ok", True),
        "warnings": take.get("checks", {}).get("warnings", []),
    }
    warn = f" WARN:{manifest[name]['warnings']}" if manifest[name]["warnings"] else ""
    print(f"  [ok] {name:18s} <- {kwargs['sound']:18s} ({take.get('dur_s',0):.2f}s, peak@{take.get('peak_s',0):.2f}s){warn}")

with open(OUT_DIR / "manifest.json", "w") as f:
    json.dump(manifest, f, indent=2)
print(f"\nGenerated {len(manifest)} assets in {time.time()-t0:.1f}s")
