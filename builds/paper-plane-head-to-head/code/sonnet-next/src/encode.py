"""Turns out/frames into out/film.mp4 and the five stills, then reads the file back
and checks it against the spec: 1200 frames, 60 fps, 960x1080, H.264, yuv420p, no audio."""
import re
import shutil
import subprocess
import sys
from pathlib import Path

import imageio_ffmpeg

ROOT = Path(__file__).resolve().parent.parent
FRAMES = ROOT / "out" / "frames"
FILM = ROOT / "out" / "film.mp4"
STILLS = [2, 6, 11, 16, 19]


def main():
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    missing = [i for i in range(1200) if not (FRAMES / f"f{i:04d}.png").exists()]
    if missing:
        sys.exit(f"{len(missing)} frames missing, first is {missing[0]}")

    subprocess.run([
        ffmpeg, "-y", "-loglevel", "error",
        "-framerate", "60", "-start_number", "0", "-i", str(FRAMES / "f%04d.png"),
        "-frames:v", "1200",
        # convert RGB with the BT.709 matrix and say so, so players show the right reds
        "-vf", "scale=out_color_matrix=bt709:out_range=tv:flags=lanczos+accurate_rnd+full_chroma_int,format=yuv420p,"
               "setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv",
        "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p",
        "-an", "-movflags", "+faststart", str(FILM),
    ], check=True)

    for s in STILLS:
        shutil.copyfile(FRAMES / f"f{s * 60:04d}.png", ROOT / "out" / f"still-{s:02d}.png")

    probe = subprocess.run([ffmpeg, "-hide_banner", "-i", str(FILM), "-map", "0", "-f", "null", "-"],
                           capture_output=True, text=True).stderr
    video = next(line.strip() for line in probe.splitlines() if "Video:" in line)
    frames = int(re.findall(r"frame=\s*(\d+)", probe)[-1])
    duration = re.search(r"Duration: ([\d:.]+)", probe).group(1)
    print(video)
    print(f"decoded frames: {frames}   duration: {duration}   size: {FILM.stat().st_size / 1e6:.1f} MB")
    checks = {
        "1200 frames": frames == 1200,
        "20.0 s": duration == "00:00:20.00",
        "960x1080": "960x1080" in video,
        "60 fps": "60 fps" in video,
        "H.264": "h264" in video,
        "yuv420p": "yuv420p" in video,
        "no audio": "Audio:" not in probe,
    }
    for name, ok in checks.items():
        print(f"{'PASS' if ok else 'FAIL'}  {name}")
    sys.exit(0 if all(checks.values()) else 1)


if __name__ == "__main__":
    main()
