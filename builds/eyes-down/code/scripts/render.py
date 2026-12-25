"""Render Blender frames to half-float EXR, resumable.

    blender -b blend/scene.blend --python scripts/render.py -- --frames 100-549 --out frames/exr
"""
import argparse
import json
import sys
import time
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config as C
import rendersettings


def parse_frames(spec):
    out = []
    for part in spec.split(","):
        if "-" in part:
            a, b = part.split("-")
            step = 1
            if ":" in b:
                b, step = b.split(":")
            out.extend(range(int(a), int(b) + 1, int(step)))
        elif part.startswith("t"):
            out.append(C.frame_of(float(part[1:])))
        else:
            out.append(int(part))
    return out


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--samples", type=int, default=96)
    ap.add_argument("--noise", type=float, default=0.02)
    ap.add_argument("--scale", type=int, default=100)
    ap.add_argument("--width", type=int, default=1920)
    ap.add_argument("--no-blur", action="store_true")
    ap.add_argument("--shutter", type=float, default=0.5)
    ap.add_argument("--overwrite", action="store_true")
    args = ap.parse_args(argv)
    out = Path(args.out)
    if not out.is_absolute():
        out = C.ROOT / out
    out.mkdir(parents=True, exist_ok=True)
    rendersettings.apply(args.samples, args.noise, args.scale, not args.no_blur, args.width, args.shutter)
    sc = bpy.context.scene
    log = out / "times.jsonl"
    for f in parse_frames(args.frames):
        path = out / f"f{f:04d}.exr"
        if path.exists() and not args.overwrite:
            continue
        t0 = time.time()
        sc.frame_set(f)
        tmp = out / f"f{f:04d}.part.exr"
        sc.render.filepath = str(tmp)
        bpy.ops.render.render(write_still=True)
        tmp.replace(path)
        dt = time.time() - t0
        with open(log, "a") as fh:
            fh.write(json.dumps({"frame": f, "t": round(C.time_of(f), 3), "seconds": round(dt, 2),
                                 "samples": args.samples, "scale": args.scale, "width": args.width}) + "\n")
        print(f"[render] frame {f} (t={C.time_of(f):.2f}s) {dt:.1f}s", flush=True)


main()
