"""Linear EXR to finished frames: bloom, lens streaks, tone map, grade, vignette, grain.

    python scripts/post.py frames/exr frames/png            # all frames
    python scripts/post.py tests/r1 tests/r1 --jpg           # quick look
"""
import argparse
import sys
from multiprocessing import Pool
from pathlib import Path

import cv2
import numpy as np
import OpenEXR

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config as C
import walk

CAM_SHUTTER = 0.24          # fraction of a frame the shutter is open (crisp, like an action camera)
FOCAL = 21.5 / 36.0         # lens / sensor width, as set up in build_scene.camera()

AGX_IN = np.array([[0.842479062253094, 0.0784335999999992, 0.0792237451477643],
                   [0.0423282422610123, 0.878468636469772, 0.0791661274605434],
                   [0.0423756549057051, 0.0784336, 0.879142973793104]], np.float32)
AGX_OUT = np.array([[1.19687900512017, -0.0980208811401368, -0.0990297440797205],
                    [-0.0528968517574562, 1.15190312639708, -0.0989611768448433],
                    [-0.0529716355144438, -0.0980434501171241, 1.15107367264116]], np.float32)
LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)

# exposure over film time: (seconds, stops). The slam burns the frame; the blackout sinks it.
EXPOSURE = [(0.0, 0.78), (8.55, 0.78), (8.75, 0.60), (9.1, 0.72), (9.45, 1.22), (10.05, 1.22), (10.3, 0.82),
            (10.5, 0.70), (C.SLAM - 0.02, 0.66),
            (C.SLAM + 0.05, 2.0), (C.SLAM + 0.22, 1.1), (C.SLAM + 0.65, 0.72), (15.0, 0.78)]


def exposure_at(t):
    xs, ys = zip(*EXPOSURE)
    return float(np.interp(t, xs, ys))


def agx(x):
    v = np.maximum(x @ AGX_IN.T, 1e-10)
    lo, hi = -12.47393, 4.026069
    v = (np.clip(np.log2(v), lo, hi) - lo) / (hi - lo)
    v2 = v * v
    v4 = v2 * v2
    v = 15.5 * v4 * v2 - 40.14 * v4 * v + 31.96 * v4 - 6.868 * v2 * v + 0.4298 * v2 + 0.1191 * v - 0.00232
    return np.clip(v @ AGX_OUT.T, 0, 1)


def _rot(axis, deg):
    a = np.radians(deg)
    c, s = np.cos(a), np.sin(a)
    if axis == "x":
        return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def camera_rotation(t):
    """Same matrix build_scene.camera() keys onto the Blender camera."""
    _, yaw, pitch, roll = walk.pose(t)
    return _rot("z", -yaw) @ _rot("x", 90 + pitch) @ _rot("z", -roll)


def camera_blur(img, t):
    """Motion blur from the head turning: reproject the sharp frame along the shutter.

    A pure rotation moves every pixel by a homography whatever its depth, so this is exact
    for the look-ups and head turns. The 1 m/s walk adds only a few pixels and is ignored.
    """
    h, w = img.shape[:2]
    f = FOCAL * w
    to_ray = np.array([[1 / f, 0, -(w - 1) / 2 / f], [0, -1 / f, (h - 1) / 2 / f], [0, 0, -1.0]])
    to_px = np.linalg.inv(to_ray)
    r0 = camera_rotation(t)

    def homography(s):
        return to_px @ r0.T @ camera_rotation(t + s / C.FPS) @ to_ray

    pts = np.array([[0, 0, 1], [w, 0, 1], [0, h, 1], [w, h, 1], [w / 2, h / 2, 1.0]]).T

    def moved(s):
        q = homography(s) @ pts
        return q[:2] / q[2]

    smear = float(np.linalg.norm(moved(CAM_SHUTTER / 2) - moved(-CAM_SHUTTER / 2), axis=0).max())
    if smear < 0.8:
        return img
    n = min(72, int(smear / 1.1) + 2)
    acc = np.zeros_like(img)
    for s in np.linspace(-CAM_SHUTTER / 2, CAM_SHUTTER / 2, n):
        acc += cv2.warpPerspective(img, homography(s), (w, h), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP,
                                   borderMode=cv2.BORDER_REPLICATE)
    return acc / n


def bloom(img):
    lum = img @ LUMA
    soft = np.clip(lum - 0.75, 0, None)
    weight = (soft / (soft + 1.0))[..., None]
    hot = np.minimum(img * weight, 60.0)
    h, w = lum.shape
    acc = np.zeros_like(img)
    cur = hot
    for level, gain in enumerate((0.34, 0.26, 0.20, 0.15, 0.12, 0.10)):
        cur = cv2.resize(cur, (max(2, cur.shape[1] // 2), max(2, cur.shape[0] // 2)), interpolation=cv2.INTER_AREA)
        blurred = cv2.GaussianBlur(cur, (0, 0), 1.6)
        acc += cv2.resize(blurred, (w, h), interpolation=cv2.INTER_LINEAR) * gain
    # anamorphic streak from the hottest points only
    core = np.clip((img @ LUMA) - 6.0, 0, 80.0).astype(np.float32)
    small = cv2.resize(core, (w // 4, h // 4), interpolation=cv2.INTER_AREA)
    streak = cv2.GaussianBlur(small, (0, 0), sigmaX=w / 55, sigmaY=0.7)
    streak = cv2.resize(streak, (w, h), interpolation=cv2.INTER_LINEAR)
    return acc, streak[..., None] * np.array([0.35, 0.62, 1.0], np.float32)


def finish(path_in, path_out, frame, jpg=False):
    with OpenEXR.File(str(path_in)) as exr:
        raw = np.array(exr.channels()["RGB"].pixels, dtype=np.float32)
    img = np.nan_to_num(raw, nan=0.0, posinf=500.0, neginf=0.0)
    img = np.clip(img, 0, 500)
    h, w = img.shape[:2]
    t = C.time_of(frame)
    img = camera_blur(img, t)
    glow, streak = bloom(img)
    img = img + glow * 0.55 + streak * 0.16
    img *= 2.0 ** exposure_at(t)
    # lateral chromatic aberration
    cx, cy = w / 2, h / 2
    out = img.copy()
    for ch, s in ((0, 1.0016), (2, 0.9984)):
        m = np.float32([[s, 0, cx * (1 - s)], [0, s, cy * (1 - s)]])
        out[..., ch] = cv2.warpAffine(img[..., ch], m, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    img = out
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    r2 = ((xx - cx) / cx) ** 2 * 0.75 + ((yy - cy) / cy) ** 2 * 0.55
    img *= (1.0 - 0.30 * np.clip(r2, 0, 1.3) ** 1.35)[..., None]
    v = agx(img.reshape(-1, 3)).reshape(h, w, 3)
    # grade: more contrast, cold shadows, warm highlights, richer reds
    lum = (v @ LUMA)[..., None]
    v = v + 0.10 * np.sin((v - 0.5) * np.pi) * 0.55
    v = np.clip(v, 0, 1) ** 1.07
    shadow = np.clip(1 - lum * 2.2, 0, 1)
    high = np.clip((lum - 0.45) * 2.0, 0, 1)
    v += shadow * np.array([-0.010, 0.004, 0.014], np.float32)
    v += high * np.array([0.018, 0.004, -0.014], np.float32)
    lum = (v @ LUMA)[..., None]
    sat = np.full(v.shape, 1.16, np.float32)
    reddish = np.clip((v[..., 0] - np.maximum(v[..., 1], v[..., 2])) * 4.0, 0, 1)[..., None]
    v = lum + (v - lum) * (sat + 0.22 * reddish)
    # gentle local contrast
    blur = cv2.GaussianBlur(v, (0, 0), 1.1)
    v = v + (v - blur) * 0.28
    # film grain
    rng = np.random.default_rng(1000 + frame)
    g = rng.standard_normal((h, w)).astype(np.float32)
    g = cv2.GaussianBlur(g, (0, 0), 0.6) * 1.6
    mid = 1.0 - np.abs((v @ LUMA) - 0.35)
    v += (g * 0.016 * np.clip(mid, 0.2, 1))[..., None]
    v += (rng.random((h, w, 1)).astype(np.float32) - 0.5) / 255.0
    u8 = (np.clip(v, 0, 1) * 255.0 + 0.5).astype(np.uint8)[..., ::-1]
    if jpg:
        cv2.imwrite(str(path_out), u8, [cv2.IMWRITE_JPEG_QUALITY, 95])
    else:
        cv2.imwrite(str(path_out), u8, [cv2.IMWRITE_PNG_COMPRESSION, 3])


def _job(args):
    finish(*args)
    return args[2]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("dst")
    ap.add_argument("--jpg", action="store_true")
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--overwrite", action="store_true")
    args = ap.parse_args()
    src, dst = C.ROOT / args.src, C.ROOT / args.dst
    dst.mkdir(parents=True, exist_ok=True)
    jobs = []
    for p in sorted(src.glob("f*.exr")):
        if ".part" in p.name:
            continue
        frame = int(p.stem[1:])
        out = dst / (f"f{frame:04d}.jpg" if args.jpg else f"f{frame:04d}.png")
        if out.exists() and not args.overwrite and out.stat().st_mtime > p.stat().st_mtime:
            continue
        jobs.append((p, out, frame, args.jpg))
    print(f"post: {len(jobs)} frames", flush=True)
    if len(jobs) <= 2:
        for j in jobs:
            _job(j)
    else:
        with Pool(args.workers) as pool:
            for _ in pool.imap_unordered(_job, jobs, chunksize=2):
                pass
    print("post: done", flush=True)


if __name__ == "__main__":
    main()
