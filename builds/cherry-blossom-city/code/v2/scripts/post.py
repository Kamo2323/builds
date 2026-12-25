"""Linear EXR from Cycles -> finished PNG: aerial haze and mist, sun shafts, bloom, tone curve, grade.

python scripts/post.py <exr or folder> <outdir> [--workers 4]
Each EXR has a .json next to it with the camera and time of day.
"""
from __future__ import annotations

import json
import math
import sys
from multiprocessing import Pool
from pathlib import Path

import cv2
import numpy as np
import OpenEXR

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config as C

MIST_DEPTH = 6000.0


def read_exr(path):
    with OpenEXR.File(str(path), separate_channels=True) as f:
        ch = {}
        for part in f.parts:
            for name, c in part.channels.items():
                ch[name] = c.pixels

    def get(suffix):
        for k, v in ch.items():
            if k.endswith(suffix):
                return v.astype(np.float32)
        return None

    rgb = np.stack([get("Combined.R"), get("Combined.G"), get("Combined.B")], axis=-1)
    mist = get("Mist.Z")
    if mist is None:
        mist = get("Mist.X")
    emit = None
    if get("Emission.R") is not None:
        emit = np.stack([get("Emission.R"), get("Emission.G"), get("Emission.B")], axis=-1)
    depth = get("Depth.Z")
    if depth is None:
        depth = get("Depth.V")
    assert depth is not None, "no depth pass in " + str(path)
    return rgb, mist, emit, depth


def rays(w, h, R, lens):
    xs = ((np.arange(w) + 0.5) / w - 0.5) * 36.0
    ys = (0.5 - (np.arange(h) + 0.5) / h) * 36.0 * h / w
    X, Y = np.meshgrid(xs, ys)
    d = np.stack([X, Y, np.full_like(X, -lens)], axis=-1).astype(np.float32)
    d /= np.linalg.norm(d, axis=-1, keepdims=True)
    return d @ np.asarray(R, np.float32).T


def mixf(a, b, t):
    return a + (b - a) * t


def atmosphere(rgb, mist, depth, r, meta):
    """Aerial perspective for a clear day: nothing near is touched, the far city turns gently blue."""
    o = np.asarray(meta["pos"], np.float32)
    sky = (mist > 0.9995) | (depth > 1.0e8)
    d = np.where(sky, 30000.0, np.minimum(mist * MIST_DEPTH, depth)).astype(np.float32)
    rz = r[..., 2]
    floor_d = np.where(rz < -1e-3, max(float(o[2]), 0.5) / np.maximum(-rz, 1e-3), 30000.0).astype(np.float32)
    d = np.minimum(d, floor_d)
    # The depth pass is one sample per pixel: a far sample on a near edge adds blue air to it and speckles the
    # foreground purple. A median of the neighbourhood drops those strays and keeps real edges where they are.
    d_air = cv2.medianBlur(cv2.medianBlur(d, 5), 5)
    far = np.maximum(d_air - 420.0, 0.0)
    k = np.clip(rz * far / 700.0, -40.0, 40.0)
    f = np.where(np.abs(k) < 1e-3, 1.0, -np.expm1(-k) / np.where(np.abs(k) < 1e-3, 1.0, k))
    tau = 0.000085 * meta.get("haze", 1.0) * math.exp(-max(o[2], -10.0) / 700.0) * far * f
    tau = np.where(sky, 0.0, tau)
    sun = np.asarray(C.sun_dir(), np.float32)
    lobe = np.clip(r @ sun, 0, 1)[..., None] ** 5
    air = np.array([0.20, 0.42, 0.78], np.float32) + lobe * np.array([0.55, 0.36, 0.14], np.float32)
    T = np.exp(-tau)[..., None]
    out = rgb * T + air * (1 - T)
    t = float(meta.get("t", 0.0))
    crown = max(0.0, min(1.0, (t - 20.6) / 0.7)) * max(0.0, min(1.0, (23.9 - t) / 0.6))
    if crown > 0:
        ds = d_air
        near = np.clip((ds - 17.0) / 75.0, 0.0, 1.0)
        away = 1.0 - 0.92 * np.clip((ds - 170.0) / 220.0, 0.0, 1.0)
        soft = mist.shape[1] / 300.0                # wide and soft, so the depth tiers never show as cut edges
        k = cv2.GaussianBlur((0.24 * crown * near ** 1.1 * away * (~sky)).astype(np.float32), (0, 0), soft)[..., None]
        deep = cv2.GaussianBlur((1.0 - 0.24 * crown * np.clip((34.0 - ds) / 24.0, 0.0, 1.0) * (~sky)).astype(np.float32),
                                (0, 0), soft)      # the nearest tier sits in shade
        out = out * deep[..., None]
        glow = np.array([0.86, 0.66, 0.74], np.float32) + lobe * np.array([0.35, 0.22, 0.10], np.float32)
        out = out * (1 - k) + glow * k
    return out, sky, d


def sun_screen(meta, w, h):
    R = np.asarray(meta["R"], float)
    s = np.asarray(C.sun_dir(C.SKY_AZ, C.SUN_EL), float)
    c = R.T @ s
    if c[2] > -0.15:
        return None
    x = c[0] / -c[2] * meta["lens"]
    y = c[1] / -c[2] * meta["lens"]
    return ((x / 36.0 + 0.5) * w, (0.5 - y / (36.0 * h / w)) * h, float(-c[2]))


def shafts(rgb, sky, meta):
    h, w = sky.shape
    p = sun_screen(meta, w, h)
    if p is None:
        return rgb
    sx, sy, facing = p
    sm = (w // 4, h // 4)
    lum = rgb @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    src = np.clip(lum - 0.55, 0, 4) * sky
    src = cv2.resize(src.astype(np.float32), sm, interpolation=cv2.INTER_AREA)
    yy, xx = np.mgrid[0:sm[1], 0:sm[0]].astype(np.float32)
    dist = np.hypot(xx - sx / 4, yy - sy / 4) / sm[0]
    src *= np.exp(-(dist / 0.55) ** 2)
    acc = src.copy()
    scale = 1.06
    for _ in range(5):
        M = np.float32([[scale, 0, (1 - scale) * sx / 4], [0, scale, (1 - scale) * sy / 4]])
        acc = 0.5 * (acc + cv2.warpAffine(acc, M, sm, flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE))
        scale = 1 + (scale - 1) * 1.9
    acc = cv2.GaussianBlur(acc, (0, 0), 2.0)
    acc = cv2.resize(acc, (w, h), interpolation=cv2.INTER_LINEAR)
    k = min(1.0, max(0.0, (facing - 0.15) / 0.35))
    return rgb + acc[..., None] * np.array([1.0, 0.62, 0.32], np.float32) * 0.18 * k


def pyramid_blur(img, levels=7):
    h, w = img.shape[:2]
    cur = img
    mips = []
    for i in range(levels):
        cur = cv2.resize(cur, (max(2, cur.shape[1] // 2), max(2, cur.shape[0] // 2)), interpolation=cv2.INTER_AREA)
        cur = cv2.GaussianBlur(cur, (0, 0), 1.1)
        mips.append(cur)
    acc = mips[-1]
    for i in range(levels - 2, -1, -1):
        acc = mips[i] + 0.82 * cv2.resize(acc, (mips[i].shape[1], mips[i].shape[0]), interpolation=cv2.INTER_LINEAR)
    norm = sum(0.82 ** i for i in range(levels))
    return cv2.resize(acc / norm, (w, h), interpolation=cv2.INTER_LINEAR)


def bloom(rgb, meta):
    lum = rgb @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    bright = rgb * (np.clip(lum - 1.25, 0, 30) / (lum + 1e-4))[..., None]
    glow = pyramid_blur(bright)
    soft = pyramid_blur(rgb, 6)
    out = rgb * 0.988 + soft * 0.012 + glow * 0.30
    h, w = lum.shape
    small = cv2.resize(bright, (w // 4, h // 4), interpolation=cv2.INTER_AREA)
    st = cv2.GaussianBlur(np.clip(small - 1.4, 0, None), (0, 0), sigmaX=w / 110, sigmaY=0.6)
    st = cv2.resize(st, (w, h), interpolation=cv2.INTER_LINEAR)
    return out + st * np.array([0.55, 0.72, 1.0], np.float32) * 0.07


def aces(x):
    a, b, c, d, e = 2.51, 0.03, 2.43, 0.59, 0.14
    return np.clip((x * (a * x + b)) / (x * (c * x + d) + e), 0, 1)


def tonemap(rgb):
    x = np.maximum(rgb, 0) * 0.80
    per = aces(x)
    m = x.max(axis=-1, keepdims=True) + 1e-6
    hue = x / m * aces(m)
    # very hot colours drift to white instead of turning into flat neon
    hot = np.clip((m - 1.5) / 6.0, 0, 1)
    out = mixf(per, hue, 0.5 * (1 - hot))
    return out


def srgb(x):
    return np.where(x <= 0.0031308, 12.92 * x, 1.055 * np.power(np.maximum(x, 1e-6), 1 / 2.4) - 0.055)


def grade(x, meta):
    # a firm S curve for crisp sun and deep shade
    x = np.clip((x - 0.014) / 0.986, 0, 1)
    s = x * x * (3 - 2 * x)
    x = mixf(x, s, meta.get("curve", 0.42))
    lum = x @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    x = lum[..., None] + (x - lum[..., None]) * meta.get("sat", 1.16)
    sh = np.clip(1 - lum * 1.9, 0, 1)[..., None]
    hi = np.clip((lum - 0.55) * 2.2, 0, 1)[..., None]
    x = x + sh * np.array([-0.022, 0.004, 0.026], np.float32)
    x = x + hi * np.array([0.020, 0.006, -0.024], np.float32)
    return np.clip(x, 0, 1)


def finish(rgb, mist, depth, meta, frame=0):
    h, w = mist.shape
    r = rays(w, h, meta["R"], meta["lens"])
    rgb = np.nan_to_num(rgb, nan=0.0, posinf=60.0, neginf=0.0)
    rgb = np.minimum(rgb, 80.0)
    warm = meta.get("warm", 0.0)
    rgb = rgb * np.array([1 + warm, 1 + 0.2 * warm, 1 - warm], np.float32)
    out, sky, d = atmosphere(rgb, mist, depth, r, meta)
    out = shafts(out, sky, meta)
    out = bloom(out, meta)
    out = out * (2.0 ** meta.get("ev", 0.0))
    x = srgb(tonemap(out)).astype(np.float32)
    x = grade(x, meta)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    cx, cy = w / 2, h / 2
    for ch, k in ((0, 1.0007), (2, 0.9993)):
        mx = (cx + (xx - cx) * k).astype(np.float32)
        my = (cy + (yy - cy) * k).astype(np.float32)
        x[..., ch] = cv2.remap(x[..., ch], mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    blur = cv2.GaussianBlur(x, (0, 0), 1.0)
    x = x + (x - blur) * 0.30
    rr = ((xx - cx) / w) ** 2 + ((yy - cy) / w) ** 2
    x *= (1.0 - 0.24 * np.clip(rr * 2.6, 0, 1) ** 1.3)[..., None]
    rng = np.random.default_rng(1000 + frame)
    g = rng.standard_normal((h, w)).astype(np.float32)
    lum = x.mean(axis=-1)
    x = x + (g * 0.0055 * (1 - 0.6 * lum))[..., None]
    return (np.clip(x, 0, 1) * 255 + 0.5).astype(np.uint8)


def process(job):
    exr, out = job
    exr, out = Path(exr), Path(out)
    meta = json.loads(exr.with_suffix(".json").read_text())
    rgb, mist, emit, depth = read_exr(exr)
    img = finish(rgb, mist, depth, meta, meta.get("frame", 0))
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(out.stem + ".part.png")
    cv2.imwrite(str(tmp), img[..., ::-1], [cv2.IMWRITE_PNG_COMPRESSION, 2])
    tmp.replace(out)
    return out.name


def main():
    src, outdir = Path(sys.argv[1]), Path(sys.argv[2])
    workers = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 4
    files = [src] if src.is_file() else sorted(src.glob("*.exr"))
    jobs = [(f, outdir / (f.stem + ".png")) for f in files]
    if "--skip" in sys.argv:
        jobs = [(a, b) for a, b in jobs if not b.exists()]
    cv2.setNumThreads(2)
    if workers > 1 and len(jobs) > 1:
        with Pool(workers) as p:
            for i, name in enumerate(p.imap_unordered(process, jobs)):
                if i % 40 == 0:
                    print("post", i + 1, "/", len(jobs), name, flush=True)
    else:
        for j in jobs:
            print("post", process(j), flush=True)


if __name__ == "__main__":
    main()
