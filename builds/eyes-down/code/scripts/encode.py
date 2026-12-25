"""Encode the finished frames: both films, the four stills and the contact sheet.

    python scripts/encode.py [--frames frames/png] [--suffix png]
"""
import argparse
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config as C

ROOT = C.ROOT
OUT = ROOT / "out"


def run(cmd):
    print(" ".join(str(c) for c in cmd), flush=True)
    subprocess.run([str(c) for c in cmd], check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", default="frames/png")
    ap.add_argument("--suffix", default="png")
    ap.add_argument("--name", default="city-walk")
    ap.add_argument("--crf", default="16")
    ap.add_argument("--no-stills", action="store_true")
    args = ap.parse_args()
    src = ROOT / args.frames
    frames = [src / f"f{f:04d}.{args.suffix}" for f in range(C.F0, C.F_END + 1)]
    missing = [p.name for p in frames if not p.exists()]
    if missing:
        raise SystemExit(f"{len(missing)} frames missing, first {missing[:5]}")
    OUT.mkdir(exist_ok=True)
    for audio, name in ((OUT / "mix.wav", f"{args.name}.mp4"), (OUT / "sfx.wav", f"{args.name}-sfx.mp4")):
        run(["ffmpeg", "-y", "-v", "error", "-framerate", C.FPS, "-start_number", C.F0, "-i", src / f"f%04d.{args.suffix}",
             "-i", audio, "-vf", "scale=in_range=full:out_color_matrix=bt709:out_range=tv,format=yuv420p",
             "-c:v", "libx264", "-preset", "slow", "-crf", args.crf, "-profile:v", "high",
             "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-color_range", "tv",
             "-bsf:v", "h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1:video_full_range_flag=0",
             "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-t", C.DURATION, "-movflags", "+faststart", OUT / name])
    if args.no_stills:
        return
    for sec in (1, 5, 9, 13):
        Image.open(src / f"f{C.frame_of(sec):04d}.{args.suffix}").save(OUT / f"still-{sec:02d}.png")
    # contact sheet: one frame every half second
    picks = [C.frame_of(i * 0.5) for i in range(30)]
    tw, th, cols = 640, 360, 5
    rows = (len(picks) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * tw + (cols + 1) * 8, rows * th + (rows + 1) * 8), (8, 8, 10))
    try:
        font = ImageFont.truetype("consola.ttf", 22)
    except OSError:
        font = ImageFont.load_default()
    for i, f in enumerate(picks):
        im = Image.open(src / f"f{f:04d}.{args.suffix}").convert("RGB").resize((tw, th), Image.LANCZOS)
        d = ImageDraw.Draw(im)
        label = f"{C.time_of(f):.1f}s"
        d.rectangle([6, th - 34, 14 + len(label) * 13, th - 6], fill=(0, 0, 0))
        d.text((10, th - 32), label, fill=(255, 255, 255), font=font)
        sheet.paste(im, (8 + (i % cols) * (tw + 8), 8 + (i // cols) * (th + 8)))
    sheet.save(OUT / "contact-sheet.png")
    print("stills and contact sheet written")


if __name__ == "__main__":
    main()
