"""Game textures from the film's own images. Run with Blender's Python (it has numpy):

    blender -b --factory-startup --python tools/make_textures.py

Outputs into source_assets/textures:
    T_<name>_C.png  colour (sRGB)
    T_<name>_N.png  normal, DirectX convention (what Unreal expects)
    T_<name>_D.png  data: R roughness variation, G height, B cavity
"""
import os
import sys
from pathlib import Path

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
SRC = Path(os.environ.get("EYESDOWN_FILM", ROOT / "film")) / "textures"
OUT = ROOT / "source_assets" / "textures"
OUT.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------------- io
def load(path, w, h):
    img = bpy.data.images.load(str(path))
    if tuple(img.size) != (w, h):
        img.scale(w, h)
    a = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(a)
    bpy.data.images.remove(img)
    return a.reshape(h, w, 4)[..., :3].copy()


def save(name, rgb, alpha=None):
    h, w = rgb.shape[:2]
    img = bpy.data.images.new(name, w, h, alpha=alpha is not None)
    img.colorspace_settings.name = "Non-Color"
    a = np.ones((h, w, 4), np.float32)
    a[..., :3] = np.clip(rgb, 0, 1)
    if alpha is not None:
        a[..., 3] = np.clip(alpha, 0, 1)
    img.pixels.foreach_set(a.ravel())
    img.filepath_raw = str(OUT / f"{name}.png")
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)
    print("wrote", name, w, h, flush=True)


# ---------------------------------------------------------------- tools
def lum(rgb):
    return rgb @ np.array([0.2126, 0.7152, 0.0722], np.float32)


def blur(a, sigma):
    """Periodic gaussian blur, so results stay tileable."""
    h, w = a.shape
    fy = np.fft.fftfreq(h)[:, None]
    fx = np.fft.rfftfreq(w)[None, :]
    g = np.exp(-2 * (np.pi * sigma) ** 2 * (fx * fx + fy * fy))
    return np.fft.irfft2(np.fft.rfft2(a) * g, s=a.shape).astype(np.float32)


def noise(w, h, scale, seed, octaves=4, persistence=0.55):
    """Tileable value noise in 0..1; scale = features across the image."""
    r = np.random.default_rng(seed)
    out = np.zeros((h, w), np.float32)
    amp, total, s = 1.0, 0.0, float(scale)
    for _ in range(octaves):
        gw, gh = max(2, int(round(s))), max(2, int(round(s * h / w)))
        g = r.random((gh, gw)).astype(np.float32)
        x = np.arange(w) / w * gw
        y = np.arange(h) / h * gh
        xi, yi = x.astype(int), y.astype(int)
        xf, yf = x - xi, y - yi
        xf, yf = xf * xf * (3 - 2 * xf), yf * yf * (3 - 2 * yf)
        x1, y1 = (xi + 1) % gw, (yi + 1) % gh
        a = g[np.ix_(yi, xi)] * (1 - xf) + g[np.ix_(yi, x1)] * xf
        b = g[np.ix_(y1, xi)] * (1 - xf) + g[np.ix_(y1, x1)] * xf
        out += amp * (a * (1 - yf[:, None]) + b * yf[:, None])
        total += amp
        amp *= persistence
        s *= 2
    out /= total
    lo, hi = np.percentile(out, 0.5), np.percentile(out, 99.5)
    return np.clip((out - lo) / (hi - lo + 1e-6), 0, 1).astype(np.float32)


def tileable(rgb, margin=0.12):
    """Hide the seam: blend a half-offset copy in over the borders."""
    h, w = rgb.shape[:2]
    shifted = np.roll(rgb, (h // 2, w // 2), axis=(0, 1))

    def ramp(n):
        t = np.minimum(np.arange(n), np.arange(n)[::-1]) / (n * margin)
        t = np.clip(t, 0, 1)
        return (t * t * (3 - 2 * t)).astype(np.float32)

    m = ramp(h)[:, None] * ramp(w)[None, :]
    return rgb * m[..., None] + shifted * (1 - m[..., None])


def normal_from_height(height, strength):
    dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * 0.5      # axis 0 points up
    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * 0.5
    n = np.stack([-dx * strength, dy * strength, np.ones_like(height)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return n * 0.5 + 0.5


def norm01(a):
    lo, hi = np.percentile(a, 1), np.percentile(a, 99)
    return np.clip((a - lo) / (hi - lo + 1e-6), 0, 1)


def surface(name, src, size=2048, strength=6.0, fine=1.0, coarse=6.0, rough_from_dark=0.6, seam=True, seed=1):
    rgb = load(SRC / src, size, size)
    if seam:
        rgb = tileable(rgb)
    l = lum(rgb).astype(np.float32)
    height = norm01(blur(l, fine) * 0.65 + blur(l, coarse) * 0.35)
    height = (height + (noise(size, size, 220, seed, 2) - 0.5) * 0.10).astype(np.float32)
    cavity = np.clip(1.0 - np.maximum(0.0, blur(height, 9.0) - height) * 3.2, 0, 1)
    rough = np.clip(norm01(l) * rough_from_dark + noise(size, size, 9, seed + 5) * (1 - rough_from_dark), 0, 1)
    save(f"T_{name}_C", rgb)
    save(f"T_{name}_N", normal_from_height(height, strength))
    save(f"T_{name}_D", np.stack([rough, np.clip(height, 0, 1), cavity], -1))


def colour(name, src, w, h):
    save(f"T_{name}_C", load(SRC / src, w, h))


def droplets(size=1024, seed=9):
    """Beads of water sitting on a surface: a height field of small domes and short runs."""
    r = np.random.default_rng(seed)
    hgt = np.zeros((size, size), np.float32)

    def stamp(cx, cy, rx, ry, amp):
        x0, x1 = int(cx - rx - 1), int(cx + rx + 2)
        y0, y1 = int(cy - ry - 1), int(cy + ry + 2)
        xs, ys = np.arange(x0, x1), np.arange(y0, y1)
        d = ((xs[None, :] - cx) / rx) ** 2 + ((ys[:, None] - cy) / ry) ** 2
        dome = np.sqrt(np.clip(1 - d, 0, 1)) * amp
        idx = np.ix_(ys % size, xs % size)
        hgt[idx] = np.maximum(hgt[idx], dome.astype(np.float32))

    for _ in range(5200):
        rad = 1.4 + r.random() ** 3 * 8.0
        stamp(r.random() * size, r.random() * size, rad, rad * r.uniform(1.0, 1.25), rad / 9.0)
    for _ in range(70):                       # runs
        x, y = r.random() * size, r.random() * size
        for k in range(int(r.uniform(20, 90))):
            x += r.uniform(-0.8, 0.8)
            stamp(x, y + k * 2.0, 2.0, 2.6, 0.22)
        stamp(x, y - 3, 5.0, 6.5, 0.7)
    mask = np.clip(hgt * 6, 0, 1)
    save("T_drops_N", normal_from_height(blur(hgt, 0.7), 9.0))
    save("T_drops_D", np.stack([mask, hgt, mask], -1))


def water_normal(size=1024):
    h = (noise(size, size, 9, 3, 4, 0.6) + noise(size, size, 37, 4, 2) * 0.35).astype(np.float32)
    save("T_water_N", normal_from_height(blur(h, 1.5), 9.0))
    # masks: R puddle noise, G grime blotches, B vertical streaks
    puddle = noise(size, size, 5, 11, 5)
    grime = noise(size, size, 14, 12, 5, 0.65)
    streak_src = noise(size, 64, 90, 13, 3)
    ys = (np.arange(size) * 64 // size)
    streak = streak_src[ys, :] * 0.7 + noise(size, size, 30, 14, 3) * 0.3
    streak = blur(streak.astype(np.float32), 1.2)
    save("T_masks_D", np.stack([puddle, grime, norm01(streak)], -1))


def plastic_wrinkles(size=1024):
    """Creased thin plastic for the ponchos."""
    a = noise(size, size, 6, 21, 4, 0.6)
    b = noise(size, size, 13, 22, 3, 0.55)
    ridged = 1.0 - np.abs(a * 2 - 1)
    ridged2 = 1.0 - np.abs(b * 2 - 1)
    h = (ridged ** 3 * 0.7 + ridged2 ** 4 * 0.4 + noise(size, size, 60, 23, 2) * 0.05).astype(np.float32)
    save("T_plastic_N", normal_from_height(blur(h, 1.0), 14.0))


def craquelure(size=1024, seed=31):
    """Glaze cracks for the porcelain faces: thin voronoi edges."""
    r = np.random.default_rng(seed)
    n = 11
    pts = (np.stack(np.meshgrid(np.arange(n), np.arange(n)), -1) + r.random((n, n, 2))) / n
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32) / size
    xx = xx + (noise(size, size, 24, 32, 3) - 0.5) * 0.035
    yy = yy + (noise(size, size, 24, 33, 3) - 0.5) * 0.035
    d1 = np.full((size, size), 9.0, np.float32)
    d2 = np.full((size, size), 9.0, np.float32)
    for j in range(n):
        for i in range(n):
            dx = np.abs((xx % 1.0) - pts[j, i, 0])
            dy = np.abs((yy % 1.0) - pts[j, i, 1])
            dx = np.minimum(dx, 1 - dx)
            dy = np.minimum(dy, 1 - dy)
            d = np.sqrt(dx * dx + dy * dy)
            nearer = d < d1
            d2 = np.where(nearer, d1, np.minimum(d2, d))
            d1 = np.where(nearer, d, d1)
    edge = np.clip(1.0 - (d2 - d1) * size / 1.6, 0, 1)
    edge *= np.clip((noise(size, size, 7, 34) - 0.35) * 2.2, 0, 1)
    stain = noise(size, size, 6, 35, 5)
    col = np.ones((size, size, 3), np.float32) * np.array([0.80, 0.785, 0.74], np.float32)
    col *= (0.92 + 0.08 * stain)[..., None]
    col *= (1.0 - edge * 0.55)[..., None]
    save("T_porcelain_C", col)
    save("T_porcelain_N", normal_from_height(blur(-edge.astype(np.float32) * 0.4 + noise(size, size, 16, 36) * 0.5, 0.8), 3.0))
    save("T_porcelain_D", np.stack([edge * 0.6 + stain * 0.2, 1 - edge, 1 - edge], -1))


def fabric_weave(size=512):
    x = np.arange(size) / size * 2 * np.pi * 96
    h = (np.sin(x)[None, :] * np.cos(x)[:, None]).astype(np.float32) * 0.5 + 0.5
    h = h * 0.6 + noise(size, size, 80, 41, 3) * 0.4
    save("T_weave_N", normal_from_height(h.astype(np.float32), 1.6))


def smoke_puff(size=512):
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32) / size * 2 - 1
    r = np.sqrt(xx * xx + yy * yy)
    n = noise(size, size, 6, 51, 5, 0.65)
    a = np.clip(1.0 - r - (n - 0.5) * 0.7, 0, 1) ** 1.6
    save("T_puff_D", np.stack([a, noise(size, size, 11, 52, 4), n], -1))


if __name__ == "__main__":
    surface("concrete", "tex_concrete.png", strength=7.0, seed=1)
    surface("floor", "tex_floor.png", strength=9.0, seed=2)
    surface("rust", "tex_rust.png", strength=8.0, fine=0.8, seed=3)
    surface("tile", "ceramic_wall.png", strength=9.0, fine=1.0, coarse=3.0, seed=4)
    surface("paving", "paving.png", strength=8.0, seed=5)
    surface("tarp", "tex_tarp.png", size=1024, strength=6.0, seed=6)
    surface("skin", "tex_skin.png", size=2048, strength=7.0, seed=7)
    colour("iris", "tex_iris.png", 2048, 2048)
    surface("sclera", "tex_sclera.png", strength=2.0, seam=False, seed=8)
    colour("windows", "windows_grim.png", 2048, 2048)
    colour("windows_warm", "windows_atlas.png", 2048, 2048)
    colour("sky", "sky_storm.png", 4096, 2048)
    colour("matte", "matte_far.png", 4096, 1024)
    for k in ("noodle", "repair", "tea", "books", "bakery", "flora"):
        colour(f"shop_{k}", f"shop_{k}.png", 2048, 1024)
    colour("banner_eye", "banner_eye.png", 1024, 2048)
    colour("poster_watch", "poster_watch.png", 1024, 2048)
    colour("poster_curfew", "poster_curfew.png", 2048, 1024)
    colour("billboard_drink", "billboard_drink.png", 1024, 2048)
    colour("billboard_eye", "billboard_eye.png", 1024, 1024)
    for k in ("noodle", "vesper"):
        colour(f"neon_{k}", f"sign_{k}.png", 512, 1024)
    for k in ("tide", "orbit", "quay"):
        colour(f"neon_{k}", f"sign_{k}.png", 1024, 512)
    droplets()
    water_normal()
    plastic_wrinkles()
    craquelure()
    fabric_weave()
    smoke_puff()
    print("TEXTURES DONE")
