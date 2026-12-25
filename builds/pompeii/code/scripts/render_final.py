"""Render every shot at full quality, resumable; restarts Blender after a crash.

  python scripts/render_final.py [--shots S01,S02] [--samples 96]
Progress: renders/final/progress.log. Delete a shot's EXR files to force a re-render.
"""
import ctypes
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "blender"))
import common  # noqa: E402
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import ingest  # noqa: E402


def arg(name, default):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


def log(msg):
    line = time.strftime("%H:%M:%S ") + msg
    print(line, flush=True)
    with open(os.path.join(ROOT, "renders", "final", "progress.log"), "a") as fh:
        fh.write(line + "\n")


def missing(shot):
    a, b, _ = common.SHOTS[shot]
    d = os.path.join(ROOT, "renders", "final", shot)
    ingest.ingest()
    return [f for f in range(a, b + 1)
            if not os.path.exists(os.path.join(d, f"f{f:05d}.exr")) and not ingest.delivered(f)]


def main():
    ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001)  # keep the PC awake
    os.makedirs(os.path.join(ROOT, "renders", "final"), exist_ok=True)
    shots = arg("--shots", "S01,S02,S03,S04,S05,S06,S07a,S07b,S08").split(",")
    samples = arg("--samples", "96")
    extra = ["--fast"] if "--fast" in sys.argv else []
    for shot in shots:
        tries = 0
        while missing(shot) and tries < 6:
            tries += 1
            todo = len(missing(shot))
            log(f"{shot}: {todo} frames to render (attempt {tries})")
            t0 = time.time()
            rc = subprocess.call(
                [sys.executable, os.path.join(ROOT, "scripts", "blender_run.py"), "--owner", "final", "--wait-min",
                 "240", "--", "blender/render.py", "--shot", shot, "--out", f"renders/final/{shot}",
                 "--samples", samples, "--save-blend", "--ingest", "--frames",
                 ",".join(str(f) for f in sorted(missing(shot), reverse="--reverse" in sys.argv)), *extra],
                cwd=ROOT, stdout=open(os.path.join(ROOT, "renders", "final", f"{shot}.log"), "a"),
                stderr=subprocess.STDOUT)
            log(f"{shot}: exit {rc}, {todo - len(missing(shot))} frames in {time.time() - t0:.0f} s")
            if rc and todo == len(missing(shot)) and tries >= 3:
                log(f"{shot}: no progress after {tries} attempts, moving on")
                break
    log("done; incomplete: " + ",".join(s for s in shots if missing(s)) )


if __name__ == "__main__":
    main()
