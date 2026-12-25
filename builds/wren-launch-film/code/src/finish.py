"""Turn the rendered picture and the mix into deliverables, then check them.

usage:
  finish.py encode     out/wren_master_4k60.mov and out/wren_x_1080p60.mp4
  finish.py sheets     out/frame_sheet.png and work/phone_sheet_*.png
  finish.py verify     decode, frame count, loudness, sync; writes out/verification.txt
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import film as F

ROOT = Path(__file__).resolve().parents[1]
OUT, WORK = ROOT / "out", ROOT / "work"
MASTER = OUT / "wren_master_4k60.mov"
XCOPY = OUT / "wren_x_1080p60.mp4"


def run(*args, **kw):
    return subprocess.run(args, check=True, capture_output=True, text=True, **kw)


def encode():
    OUT.mkdir(exist_ok=True)
    run("ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(WORK / "picture.mp4"), "-i", str(WORK / "mix.wav"),
        "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-tag:v", "hvc1", "-c:a", "pcm_s24le", "-shortest", str(MASTER))
    run("ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(MASTER),
        "-vf", "scale=1920:1080:flags=lanczos+accurate_rnd:out_color_matrix=bt709:out_range=tv,format=yuv420p",
        "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-maxrate", "22M", "-bufsize", "44M",
        "-profile:v", "high", "-level", "4.2", "-g", "60", "-colorspace", "bt709", "-color_primaries", "bt709",
        "-color_trc", "bt709", "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-movflags", "+faststart", str(XCOPY))
    for p in (MASTER, XCOPY):
        print(p.name, f"{p.stat().st_size / 1e6:.0f} MB")


def grab(path, t, width):
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", f"{t:.3f}", "-i", str(path), "-frames:v", "1",
                          "-vf", f"scale={width}:-2:flags=lanczos", "-f", "image2pipe", "-vcodec", "png", "-"],
                         capture_output=True, check=True).stdout
    import io
    return Image.open(io.BytesIO(raw)).convert("RGB")


def sheet(path, times, width, cols, out, label=True):
    ims = [grab(path, t, width) for t in times]
    w, h = ims[0].size
    rows = (len(ims) + cols - 1) // cols
    canvas = Image.new("RGB", (cols * w + (cols + 1) * 8, rows * h + (rows + 1) * 8), (26, 24, 32))
    d = ImageDraw.Draw(canvas)
    font = ImageFont.truetype("arial.ttf", max(13, w // 40))
    for i, (t, im) in enumerate(zip(times, ims)):
        x, y = 8 + (i % cols) * (w + 8), 8 + (i // cols) * (h + 8)
        canvas.paste(im, (x, y))
        if label:
            d.text((x + 8, y + 6), f"{t:05.2f}s", fill=(255, 225, 90), font=font)
    canvas.save(out)
    print("wrote", out)


def sheets():
    times = [0.0, 0.5, 1.4, 2.2, 3.6, 5.0, 6.2, 7.6, 9.2, 10.0, 11.5, 12.7, 13.6, 14.9, 15.8,
             16.4, 17.4, 18.9, 20.4, 21.6, 22.4, 23.2, 23.8, 24.5, 25.7, 26.3, 27.0, 27.7, 28.2, 28.95]
    sheet(MASTER, times, 768, 5, OUT / "frame_sheet.png")
    every = [round(0.25 + i * 1.0, 2) for i in range(29)]
    sheet(XCOPY, every[:15], 390, 3, WORK / "phone_sheet_1.png")
    sheet(XCOPY, every[15:], 390, 3, WORK / "phone_sheet_2.png")


def verify():
    report = []

    def say(*a):
        line = " ".join(str(x) for x in a)
        report.append(line)
        print(line, flush=True)

    for p in (MASTER, XCOPY):
        info = json.loads(run("ffprobe", "-v", "error", "-count_frames", "-show_entries",
                              "stream=codec_name,profile,pix_fmt,width,height,r_frame_rate,nb_read_frames,sample_rate,channels,duration,color_space"
                              ":format=duration,size,bit_rate", "-of", "json", str(p)).stdout)
        say(f"== {p.name}")
        for s in info["streams"]:
            say("  stream", json.dumps(s))
        say("  format", json.dumps(info["format"]))
        r = subprocess.run(["ffmpeg", "-v", "error", "-xerror", "-i", str(p), "-f", "null", "-"], capture_output=True, text=True)
        say("  full decode:", "clean" if r.returncode == 0 and not r.stderr.strip() else r.stderr.strip()[:600])
        r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(p), "-vf",
                            "blackdetect=d=0.05:pix_th=0.03,freezedetect=n=-55dB:d=0.6", "-af", "ebur128=peak=true",
                            "-f", "null", "-"], capture_output=True, text=True)
        notes = [l.split("] ", 1)[-1] for l in r.stderr.splitlines() if "black_start" in l or "freeze_start" in l or "freeze_end" in l]
        say("  black/frozen stretches:", notes or "none")
        tail = r.stderr[r.stderr.rindex("Summary:"):]
        say("  loudness:", " ".join(tail.split()[1:]))

    # duplicated or dropped frames would show as identical neighbours while the sand is moving
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(MASTER), "-vf", "scale=240:135,format=gray",
                          "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    fr = np.frombuffer(raw, np.uint8).reshape(-1, 135, 240).astype(np.float32)
    diff = np.abs(np.diff(fr, axis=0)).mean((1, 2))
    say(f"frames decoded: {len(fr)} (expected {int(F.DURATION * 60)})")
    say(f"exact repeats between neighbours: {int((diff == 0).sum())}; largest single-frame change {diff.max():.1f}/255 "
        f"at {np.argmax(diff) / 60:.2f}s; mean {diff.mean():.2f}")

    # sync: key transients in the finished file against the frame where the picture reacts
    pcm = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(XCOPY), "-ac", "1", "-ar", "48000", "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    a = np.frombuffer(pcm, np.float32)
    from scipy.signal import correlate
    import mix
    say(f"audio length {len(a) / 48000:.3f}s, picture length {len(fr) / 60:.3f}s")
    say("sync (each event: where its sound is found in the finished X copy, against the picture's timeline)")
    keys = mix.thock(True).astype(np.float32)
    for at in [b for b in F.PRESS.values()]:
        lo, hi = int((at - 0.15) * 48000), int((at + 0.15) * 48000) + len(keys)
        c = correlate(a[lo:hi], keys, "valid")
        found = (lo + int(np.argmax(c))) / 48000
        say(f"  key press   expected {at:6.3f}s  found {found:6.3f}s  offset {1000 * (found - at):+5.1f} ms")
    for i, at in F.VO.items():
        v = mix.load(f"vo{i}.wav").astype(np.float32)
        v = v / np.abs(v).max()
        lo, hi = int(max(at - 0.3, 0) * 48000), int((at + 0.3) * 48000) + len(v)
        c = correlate(a[lo:hi], v, "valid", method="fft")
        found = (lo + int(np.argmax(np.abs(c)))) / 48000
        say(f"  spoken line {i} expected {at:6.3f}s  found {found:6.3f}s  offset {1000 * (found - at):+5.1f} ms")
    (OUT / "verification.txt").write_text("\n".join(report) + "\n", encoding="utf-8")


if __name__ == "__main__":
    {"encode": encode, "sheets": sheets, "verify": verify}[sys.argv[1]]()
