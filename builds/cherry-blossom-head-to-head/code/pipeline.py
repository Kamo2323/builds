"""Shared PC and Linux clip, preview and reference utilities. Run from the project root."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess as sp
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent
# Blender writes display-referred sRGB PNGs. Both primaries sets are identical.
# Apply the transfer conversion before the RGB-to-YUV matrix, including on
# distributions where FFmpeg has no libzimg. Quantize after the conversion.
s = np.arange(256,dtype=np.float64) / 255
linear = np.where(s <= .04045, s / 12.92, ((s + .055) / 1.055)**2.4)
BT709 = np.rint(255*np.where(linear < .018, 4.5*linear, 1.099*linear**.45-.099)).astype(np.uint8).tobytes()
ENCODE = [
    "-vf", "scale=in_range=full:out_range=tv:out_color_matrix=bt709:flags=lanczos+accurate_rnd,format=yuv420p,setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709",
    "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-profile:v", "high", "-level:v", "4.1",
    "-bf", "0", "-threads:v", "4", "-x264-params", "stitchable=1", "-pix_fmt", "yuv420p",
    "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
    "-r", "30", "-video_track_timescale", "30000", "-movflags", "+faststart",
]

def tool(name):
    exe = shutil.which(name + (".exe" if os.name == "nt" else ""))
    if not exe:
        raise RuntimeError(f"{name} missing from PATH")
    return exe

def inspect_png(path, size):
    with Image.open(path) as im:
        if im.format != "PNG" or im.mode != "RGB" or im.size != size:
            raise ValueError(f"Unexpected image {path}")
        im.verify()
    with Image.open(path) as im:
        im.load()

def verify_movie(path, count, audio=False):
    info = json.loads(sp.check_output([tool("ffprobe"), "-v", "error", "-count_frames",
            "-show_streams", "-show_format", "-of", "json", str(path)]))
    streams = info["streams"]
    v = streams[0]
    assert v["codec_name"] == "h264" and v["pix_fmt"] == "yuv420p"
    assert all(v[tag] == "bt709" for tag in ("color_space","color_transfer","color_primaries"))
    assert v["avg_frame_rate"] == "30/1" and int(v["nb_read_frames"]) == count
    assert (v["width"],v["height"]) == ((640,360) if audio else (1920,1080))
    assert abs(float(v["duration"]) - count/30) < .00001 and float(v["start_time"]) == 0
    assert len(streams) == 1 + int(audio)
    if audio:
        a = streams[1]
        assert a["codec_name"] == "aac" and int(a["sample_rate"]) == 48000 and a["channels"] == 2
        assert float(a["start_time"]) == 0 and abs(float(a["duration"])-30) < .0001
        assert float(info["format"]["duration"]) == 30
    return info

def encode(folder, start, end, output, preview=False):
    output = Path(output)
    if output.suffix.lower() != ".mp4":
        raise ValueError("Choose an .mp4 output file")
    output.parent.mkdir(exist_ok=True, parents=True)
    tmp = output.with_suffix(".partial.mp4")
    cmd = [tool("ffmpeg"), "-v", "error", "-xerror", "-nostdin", "-y", "-f", "rawvideo",
           "-framerate", "30", "-pixel_format", "rgb24", "-video_size", "640x360" if preview else "1920x1080",
           "-i", "pipe:0"]
    if preview:
        cmd.extend(["-i", "out/astra-cbc-score.wav", "-map", "0:v:0", "-map", "1:a:0",
                    "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-ac", "2"])
    else:
        cmd.append("-an")
    copies = 2 if preview else 1
    with sp.Popen(cmd + ENCODE + [str(tmp)], stdin=sp.PIPE) as proc:
        for i in range(start, end+1, copies):
            file = folder / f"f{i:04d}.png"
            inspect_png(file, (640,360) if preview else (1920,1080))
            with Image.open(file) as im:
                data = im.tobytes().translate(BT709)
            for _ in range(copies):
                proc.stdin.write(data)
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("FFmpeg failed. PNGs retained for resumption.")
    info = verify_movie(tmp, end-start+1, preview)
    tmp.replace(output)
    print("Verified",output,info["streams"][0]["nb_read_frames"],"frames",info["streams"][0]["duration"],"s")

def fingerprint(samples, threshold):
    h = hashlib.sha256(f"5.3.1/spp={samples}/th={threshold}".encode())
    for p in [*sorted(ROOT.glob("*.py")), ROOT/"work/path.npy", *sorted((ROOT/"assets").glob("*"))]:
        if p.is_file():
            h.update(p.relative_to(ROOT).as_posix().encode())
            h.update(p.read_bytes())
    return h.hexdigest()[:20]

def render(a):
    if not 0 <= a.start <= a.end <= 899 or a.samples < 1 or not 0 < a.threshold < 1:
        raise ValueError("Expected 0 <= start <= end <= 899, positive samples, threshold in (0,1)")
    cache = Path(os.environ.get("ASTRA_CACHE", "work/cache")) / fingerprint(a.samples,a.threshold)
    cache.mkdir(parents=True,exist_ok=True)
    missing = []
    for i in range(a.start,a.end+1):
        p = cache / f"f{i:04d}.png"
        if p.exists():
            try:
                inspect_png(p,(1920,1080))
                continue
            except (OSError,ValueError,SyntaxError):
                p.replace(p.with_suffix(".damaged"))
        missing.append(i)
    print("Cache",cache,"reused",a.end-a.start+1-len(missing),"needed",len(missing),flush=True)
    if missing:
        sp.run(["nvidia-smi","--query-gpu=name,memory.used,utilization.gpu,temperature.gpu","--format=csv"],check=True)
        sp.run([a.blender, "-b", "--factory-startup", "--python-exit-code", "1", "-P", "motion.py", "--",
                "--mode", "clip", "--start", str(a.start), "--end", str(a.end),
                "--samples", str(a.samples), "--threshold", str(a.threshold), "--dir", str(cache)],check=True)
    return cache

def compare(pc, target):
    for p in [pc,target]:
        inspect_png(p,(1920,1080))
    delta = np.asarray(Image.open(pc), dtype=np.float64) - np.asarray(Image.open(target), dtype=np.float64)
    rmse = float(np.sqrt(np.mean(delta**2)))
    print(f"Frame 450 RGB RMSE {rmse:.6f} / 255, normalized {rmse/255:.8f}, max {np.abs(delta).max():.0f}")
    return rmse

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("task",choices=["preview","clip","check"])
    parser.add_argument("--blender")
    parser.add_argument("--start",type=int)
    parser.add_argument("--end",type=int)
    parser.add_argument("--samples",type=int)
    parser.add_argument("--threshold",type=float)
    parser.add_argument("--out",type=Path)
    a = parser.parse_args()
    if a.out:
        a.out = a.out.absolute()
    os.chdir(ROOT)
    if a.task=="preview":
        encode(Path("work/preview"),0,899,"out/astra-cbc-preview.mp4",True)
        return
    if not a.blender:
        parser.error("--blender is required")
    if a.task=="check":
        a.start=a.end=450
        a.samples=64
        a.threshold=.025
        frame = render(a)/"f0450.png"
        compare(Path("ref_f0450.png"),frame)
        print("Inspect",frame,"against ref_f0450.png before assigning a range.")
    else:
        if None in [a.start,a.end,a.samples,a.threshold,a.out]:
            parser.error("Supply --start --end --samples --threshold --out")
        if not (0 <= a.start <= a.end <= 899 and a.out.suffix.lower()==".mp4"):
            parser.error("Invalid inclusive range or MP4 output")
        encode(render(a),a.start,a.end,a.out)

if __name__=="__main__":
    main()
