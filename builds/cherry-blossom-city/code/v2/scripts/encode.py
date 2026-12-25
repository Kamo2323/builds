"""python scripts/encode.py FRAMEDIR AUDIO.wav OUT.mp4 [--crf 18]
Makes the 30 s, 30 fps film from the f_XXXX.png frames. A preview that rendered every second frame holds each picture
for two frames, so the timing and the sound stay right."""
from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

NFRAMES, FPS = 900, 30


def main():
    frames, audio, out = (Path(a).resolve() for a in sys.argv[1:4])
    crf = sys.argv[sys.argv.index("--crf") + 1] if "--crf" in sys.argv else "18"
    have = sorted(frames.glob("f_*.png"))
    nums = [int(p.stem[2:]) for p in have]
    step = nums[1] - nums[0] if len(nums) > 1 else 1
    missing = sorted(set(range(0, NFRAMES, step)) - set(nums))
    if missing or len(nums) != len(range(0, NFRAMES, step)):
        raise SystemExit(f"frames do not make a whole film: {len(nums)} found, step {step}, missing {missing[:8]}")
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        listing = Path(tmp) / "frames.txt"
        rows = [f"file '{p.as_posix()}'\nduration {step / FPS:.6f}\n" for p in have]
        listing.write_text("".join(rows) + f"file '{have[-1].as_posix()}'\n", encoding="utf-8")
        cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(listing),
               "-i", str(audio), "-frames:v", str(NFRAMES), "-t", str(NFRAMES // FPS),
               "-vf", f"fps={FPS},scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p",
               "-c:v", "libx264", "-preset", "slow", "-crf", crf,
               "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
               "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", str(out)]
        subprocess.run(cmd, check=True)
    print(out.name, round(out.stat().st_size / 1e6, 1), "MB")


if __name__ == "__main__":
    main()
