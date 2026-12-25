"""Grade every rendered frame, then encode master and phone files. Run with Blender's python.

  python -I -B scripts/finish.py [--renders renders/final] [--out out] [--grade-only] [--encode-only]
"""
import json
import os
import subprocess
import sys
from multiprocessing import Pool

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
sys.path.insert(0, os.path.join(ROOT, "blender"))
import common  # noqa: E402

FFMPEG = os.environ.get("FFMPEG", "ffmpeg")


def arg(name, default):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


def shot_for(frame):
    for k, (a, b, _) in common.SHOTS.items():
        if a <= frame <= b:
            return k
    raise ValueError(frame)


def grade_one(job):
    src, dst, shot, frame = job
    import post
    if os.path.exists(dst) and os.path.getmtime(dst) > max(os.path.getmtime(src), os.path.getmtime(post.__file__)):
        return 0
    tmp = dst + ".tmp.png"
    post.write_png(tmp, post.develop(src, shot, frame))
    os.replace(tmp, dst)
    return 1


def main():
    renders = os.path.join(ROOT, arg("--renders", "renders/final"))
    out = os.path.join(ROOT, arg("--out", "out"))
    png = os.path.join(renders, "graded")
    os.makedirs(png, exist_ok=True)
    os.makedirs(out, exist_ok=True)
    jobs, missing = [], []
    for f in range(1, common.FRAMES + 1):
        shot = shot_for(f)
        src = os.path.join(renders, shot, f"f{f:05d}.exr")
        dst = os.path.join(png, f"f{f:05d}.png")
        if not os.path.exists(src):
            if not os.path.exists(dst):  # frames rendered on Colab arrive already graded
                missing.append(f)
            continue
        jobs.append((src, dst, shot, f))
    if missing:
        raise SystemExit(f"{len(missing)} frames missing, first {missing[:10]}")
    if "--encode-only" not in sys.argv:
        with Pool(3) as pool:
            done = sum(pool.imap_unordered(grade_one, jobs, chunksize=4))
        print("graded", done, "of", len(jobs), "local;", common.FRAMES - len(jobs), "delivered graded")
    if "--grade-only" in sys.argv:
        return

    seq = os.path.join(png, "f%05d.png")
    mix = os.path.join(ROOT, "audio", "mix.wav")
    color = ["-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-color_range", "tv"]
    to709 = "scale=in_range=pc:out_range=tv:out_color_matrix=bt709"
    base = [FFMPEG, "-v", "error", "-y", "-framerate", str(common.FPS), "-start_number", "1", "-i", seq, "-i", mix]
    master = os.path.join(out, "pompeii-ad79_master_prores.mov")
    subprocess.run(base + ["-vf", to709 + ",format=yuv422p10le", "-c:v", "prores_ks", "-profile:v", "3",
                           "-vendor", "apl0", *color, "-c:a", "pcm_s24le", "-shortest", master], check=True)
    meta = "h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1:video_full_range_flag=0"
    for name, ass in (("pompeii-ad79_1080p_captions.mp4", "audio/captions.ass"),
                      ("pompeii-ad79_1080p_clean.mp4", "audio/labels.ass")):
        # relative subtitle path and cwd=ROOT avoid drive-letter escaping inside the filter string
        subprocess.run(base + ["-vf", f"{to709},ass={ass},format=yuv420p", "-c:v", "libx264", "-preset", "slow",
                               "-crf", "17", "-maxrate", "24M", "-bufsize", "48M", "-profile:v", "high",
                               "-level", "4.2", *color, "-bsf:v", meta, "-c:a", "aac", "-b:a", "256k",
                               "-movflags", "+faststart", "-shortest", os.path.join(out, name)],
                       check=True, cwd=ROOT)
    print("encoded", master)


if __name__ == "__main__":
    main()
