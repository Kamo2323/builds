"""python scripts/drive.py NAME [--b] [--final|--preview] [--frames 0-449,600] [--jobs N] [render.py options]
Renders into render/NAME and finishes each frame as it lands. Run it again with the same NAME to carry on.
A frame depends only on its own number, so two machines can render two ranges and their PNGs go into one folder.
On the PC it waits for the shared GPU and gives it back between 17 minute turns. Elsewhere it renders without a break.
BLENDER names the Blender to use. FALL_OUT names a folder for the PNGs, such as a mounted Drive."""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import time
from multiprocessing import get_context
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import config as C
import gpulock
import post

CHUNK_MIN = 17          # never hold the shared GPU longer than 20 minutes at a stretch
GAP_S = 70              # and leave it free for other programs in between
BLENDER = os.environ.get("BLENDER") or shutil.which("blender")
QUIET = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def finish_ready(pool, exr, png):
    todo = []
    for f in sorted(exr.glob("f_*.exr")):
        p = png / (f.stem + ".png")
        if not p.exists() or p.stat().st_mtime < f.stat().st_mtime:
            todo.append((f, p))
    if todo:
        list(pool.imap_unordered(post.process, todo))
    return len(todo)


def take(args, name, default=None):
    """Remove `name value` from args and return the value."""
    if name not in args:
        return default
    i = args.index(name)
    value = args[i + 1]
    del args[i:i + 2]
    return value


def main():
    if not BLENDER:
        raise SystemExit("Blender not found. Set BLENDER to the path of Blender 5.3.1.")
    name, rest = sys.argv[1], sys.argv[2:]
    jobs = int(take(rest, "--jobs", "1"))
    spec = take(rest, "--frames")
    step = int(take(rest, "--step", "2" if "--preview" in rest else "1"))
    frames = C.frames(spec, step)
    root = C.ROOT / "render" / name
    exr = root / "exr"
    png = Path(os.environ["FALL_OUT"]) / name / "png" if os.environ.get("FALL_OUT") else root / "png"
    exr.mkdir(parents=True, exist_ok=True)
    png.mkdir(parents=True, exist_ok=True)
    status = root / "status.txt"
    more = exr / "MORE"
    blend = C.CACHE / ("fall_b.blend" if "--b" in rest else "fall.blend")

    def done(f):
        return (png / f"f_{f:04d}.png").exists()

    def mine():
        """The frames this machine renders: all asked for, below the boundary in exr/UPTO if there is one."""
        try:
            upto = int((exr / "UPTO").read_text().split()[0])
        except (FileNotFoundError, IndexError):
            upto = C.NFRAMES
        return [f for f in frames if f < upto]

    post.cv2.setNumThreads(2)
    start = time.time()
    crashes, chunk, said = 0, 0, 0.0
    already = sum(done(f) for f in frames)
    print(f"{name}: {len(frames)} frames, {already} already finished, {jobs} Blender at a time", flush=True)
    with get_context("spawn").Pool(2) as pool:
        finish_ready(pool, exr, png)
        while crashes < 6:
            left = [f for f in mine() if not done(f)]
            if not left:
                break
            gpulock.acquire(poll=15)
            chunk += 1
            held = time.time()
            more.unlink(missing_ok=True)
            procs = []
            for k in range(min(jobs, len(left))):
                log = open(root / (f"blender-{k}.log" if k else "blender.log"), "a", encoding="utf-8")
                cmd = [BLENDER, "-b", str(blend), "--python-exit-code", "1", "-P", str(HERE / "render.py"), "--",
                       "--out", str(exr), "--budget", str(CHUNK_MIN if gpulock.SHARED else 0),
                       "--frames", ",".join(map(str, left[k::jobs]))] + rest
                procs.append(subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT, creationflags=QUIET))
            while any(p.poll() is None for p in procs):
                finish_ready(pool, exr, png)
                n = sum(done(f) for f in frames)
                line = f"running, chunk {chunk}, {n}/{len(frames)} frames finished, {(time.time() - start) / 60:.1f} min"
                status.write_text(line + "\n")
                if time.time() - said > 60:
                    said = time.time()
                    print(line, flush=True)
                time.sleep(4)
            gpulock.release()                       # the card is free while the last frames are post-processed
            codes = [p.returncode for p in procs]
            print(f"chunk {chunk}: ran {(time.time() - held) / 60:.1f} min, exit codes {codes}", flush=True)
            finish_ready(pool, exr, png)
            if any(codes):
                crashes += 1
                print(f"Blender stopped with an error. The end of {root / 'blender.log'}:", flush=True)
                print("".join((root / "blender.log").read_text(errors="ignore").splitlines(True)[-15:]), flush=True)
            if (any(codes) or more.exists()) and gpulock.SHARED:
                time.sleep(GAP_S)
    want = mine()
    n = sum(done(f) for f in want)
    status.write_text(f"finished, {n}/{len(want)} frames, {(time.time() - start) / 60:.1f} min\n")
    print(status.read_text().strip(), flush=True)
    if n < len(want):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
