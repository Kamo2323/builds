"""python scripts/final.py NAME AUDIO.wav OUT.mp4 [--b]
The whole final in one process: render in ascending order from frame 0, wait for any range another machine renders
(render/NAME/exr/UPTO holds the first frame that is theirs; copy their PNGs into render/NAME/png), and encode.
Run it again to carry on. It keeps the PC awake until it ends."""
from __future__ import annotations

import ctypes
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import config as C

QUIET = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def run(*cmd):
    print(time.strftime("%H:%M:%S"), "run", " ".join(map(str, cmd)), flush=True)
    return subprocess.run([str(c) for c in cmd], cwd=C.ROOT, creationflags=QUIET, stdout=sys.stdout, stderr=sys.stdout).returncode


def main():
    name, audio, out, *rest = sys.argv[1:]
    if os.name == "nt":
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001)    # ends with this process
    root = C.ROOT / "render" / name
    png, upto = root / "png", root / "exr" / "UPTO"

    def missing():
        return [f for f in range(C.NFRAMES) if not (png / f"f_{f:04d}.png").exists()]

    def boundary():
        return upto.read_text().strip() if upto.exists() else ""

    failures = 0
    while missing():
        held = boundary()
        rc = run(sys.executable, HERE / "drive.py", name, "--final", "--frames", f"0-{C.NFRAMES - 1}",
                 *(["--b"] if "--b" in rest else []))
        if rc:
            failures += 1
            if failures > 2:
                raise SystemExit("the render stopped three times; see blender.log")
            time.sleep(60)
            continue
        if missing() and held:
            print(f"{len(missing())} frames are another machine's, waiting for them in {png}", flush=True)
            while missing() and boundary() == held:        # a changed or removed boundary sends us back to rendering
                time.sleep(60)
    if run(sys.executable, HERE / "encode.py", png, audio, out, "--crf", "16"):
        raise SystemExit("encode failed")
    print("FINAL DONE", flush=True)


if __name__ == "__main__":
    main()
