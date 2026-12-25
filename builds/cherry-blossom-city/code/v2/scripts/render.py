"""blender -b cache/fall.blend -P scripts/render.py -- --out DIR --res WxH --samples N --noise X [--frames a,b-c] [--step N] [--b]
--preview is 640x360, every second frame. --no-blur drops motion blur. --final is 1920x1080, 96 samples.
Renders in passes (every 4th frame first), skips finished frames, publishes each EXR atomically. --budget MINUTES stops cleanly before the next frame
would overrun and leaves a MORE file, so the GPU can be handed over between chunks."""
from __future__ import annotations

import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import bpy

import importlib

import config as C
import rig
import speed

argv = sys.argv[sys.argv.index("--") + 1:]
anim = importlib.import_module("anim_b" if "--b" in argv else "anim")


def arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default


def boundary(out):
    """A file out/UPTO holding N hands frames N and up to another machine, also while this one is rendering."""
    try:
        return int((out / "UPTO").read_text().split()[0])
    except (FileNotFoundError, IndexError):
        return C.NFRAMES


def check_files():
    """A texture or font that is missing renders as flat magenta without an error, so look before rendering."""
    used = [(i.name, i.filepath) for i in bpy.data.images if i.source == "FILE" and i.users and not i.packed_file]
    used += [(f.name, f.filepath) for f in bpy.data.fonts if f.users and not f.packed_file and f.filepath != "<builtin>"]
    missing = [path for _, path in used if not os.path.isfile(bpy.path.abspath(path))]
    if missing:
        raise RuntimeError(f"{len(missing)} files the scene reads are missing, the first: {missing[:6]}")
    print("FILES", len(used), "found", flush=True)


# name: resolution, max samples, noise threshold, frame step
PRESETS = {"--preview": ("640x360", "16", "0.05", "2"), "--final": ("1920x1080", "96", "0.02", "1")}
PRESET = next((v for k, v in PRESETS.items() if k in argv), ("960x540", "32", "0.04", "1"))
STEP = int(arg("--step", PRESET[3]))
STARTED = time.time()


def main():
    check_files()
    if "--check" in argv:                  # load, check the files and pose a few frames, without a graphics card
        rig.camera()
        for f in C.frames(arg("--frames"), STEP):
            anim.apply(f)
            print("CHECKED", f, flush=True)
        return
    out = Path(arg("--out"))
    out.mkdir(parents=True, exist_ok=True)
    res = tuple(int(v) for v in arg("--res", PRESET[0]).split("x"))
    sc = rig.settings(res, samples=int(arg("--samples", PRESET[1])), noise=float(arg("--noise", PRESET[2])),
                      motion_blur="--no-blur" not in argv)
    print("TWINS", speed.fast(), flush=True)
    cam = rig.camera()
    budget = float(arg("--budget", "0")) * 60
    slowest = 0.0
    for f in C.frames(arg("--frames"), STEP):
        if f >= boundary(out):
            print("BOUNDARY reached, another machine takes it from", f, flush=True)
            return
        final = out / f"f_{f:04d}.exr"
        meta = out / f"f_{f:04d}.json"
        if final.exists() and meta.exists():
            continue
        if budget and slowest and time.time() - STARTED + slowest * 1.25 > budget:
            (out / "MORE").write_text("more\n")
            print("BUDGET reached, stopping", flush=True)
            return
        t0 = time.time()
        anim.apply(f)
        tmp = out / f"tmp_{f:04d}.exr"
        sc.render.filepath = str(tmp)
        bpy.ops.render.render(write_still=True)
        rig.write_meta(meta, cam, f, anim.meta(f))
        os.replace(tmp, final)
        for a in [a for a in bpy.data.actions if a.users == 0]:
            bpy.data.actions.remove(a)
        slowest = max(slowest, time.time() - t0)
        print(f"DONE {f} {time.time() - t0:.1f}s", flush=True)


main()
