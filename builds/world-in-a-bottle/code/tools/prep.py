"""Turn the raw Nano Banana 3 downloads in assets/raw into web textures in assets/tex.

Cutouts are cropped to their alpha bounding box and have edge colours bled into the
transparent area, so texture filtering does not pull in dark fringes. No pixels are drawn.
"""
import json, os, sys
import numpy as np
from PIL import Image, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW, OUT = os.path.join(ROOT, "assets", "raw"), os.path.join(ROOT, "assets", "tex")
manifest = {}

def raw(name):
    for ext in ("png", "jpeg", "jpg"):
        p = os.path.join(RAW, f"{name}.{ext}")
        if os.path.exists(p):
            return Image.open(p)
    raise FileNotFoundError(name)

def bleed(im):
    """Fill transparent pixels with nearby opaque colours (alpha unchanged)."""
    a = np.asarray(im.getchannel("A"), dtype=np.float32) / 255.0
    rgb = np.asarray(im.convert("RGB"), dtype=np.float32)
    out = rgb.copy()
    known = a > 0.5
    for radius in (3, 8, 20, 48):
        pm = Image.fromarray((rgb * a[..., None]).astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius))
        am = Image.fromarray((a * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius))
        pmn, amn = np.asarray(pm, dtype=np.float32), np.asarray(am, dtype=np.float32) / 255.0
        fill = pmn / np.maximum(amn[..., None], 1e-3)
        take = (~known) & (amn > 0.02)
        out[take] = fill[take]
        known = known | take
    res = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).convert("RGBA")
    res.putalpha(im.getchannel("A"))
    return res

def cutout(name, max_side, blur=0.0, pad=0.02):
    im = raw(name).convert("RGBA")
    a = np.asarray(im.getchannel("A"))
    ys, xs = np.where(a > 12)
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    p = int(max(im.size) * pad)
    box = (max(x0 - p, 0), max(y0 - p, 0), min(x1 + p, im.size[0]), min(y1 + p, im.size[1]))
    src_size = im.size
    im = bleed(im).crop(box)
    if max(im.size) > max_side:
        s = max_side / max(im.size)
        im = im.resize((round(im.size[0] * s), round(im.size[1] * s)), Image.LANCZOS)
    if blur > 0:
        # soft focus for props that sit behind or in front of the focal plane
        r, g, b, al = im.split()
        rgbp = Image.merge("RGB", (r, g, b))
        arr = np.asarray(rgbp, dtype=np.float32) * (np.asarray(al, dtype=np.float32)[..., None] / 255.0)
        pm = Image.fromarray(arr.astype(np.uint8)).filter(ImageFilter.GaussianBlur(blur))
        ab = al.filter(ImageFilter.GaussianBlur(blur))
        pmn, abn = np.asarray(pm, dtype=np.float32), np.asarray(ab, dtype=np.float32) / 255.0
        col = np.clip(pmn / np.maximum(abn[..., None], 1e-3), 0, 255).astype(np.uint8)
        im = Image.fromarray(col).convert("RGBA"); im.putalpha(ab)
        im = bleed(im)
    im.save(os.path.join(OUT, f"{name}.png"), optimize=True)
    manifest[name] = {"w": im.size[0], "h": im.size[1], "aspect": im.size[0] / im.size[1],
                      "crop": [box[0] / src_size[0], box[1] / src_size[1], box[2] / src_size[0], box[3] / src_size[1]]}
    print(name, im.size)

def plain(name, max_side, quality=88, blur=0.0):
    im = raw(name).convert("RGB")
    if max(im.size) > max_side:
        s = max_side / max(im.size)
        im = im.resize((round(im.size[0] * s), round(im.size[1] * s)), Image.LANCZOS)
    if blur > 0:
        im = im.filter(ImageFilter.GaussianBlur(blur))
    im.save(os.path.join(OUT, f"{name}.jpg"), quality=quality)
    manifest[name] = {"w": im.size[0], "h": im.size[1], "aspect": im.size[0] / im.size[1]}
    print(name, im.size)

cutout("ship", 2048)
cutout("island", 2048)
cutout("clouds1", 2048)
cutout("clouds2", 2048)
cutout("books", 1024, blur=5)
cutout("lamp", 1024, blur=7)
cutout("map", 1024, blur=2.5)
cutout("cursor", 256, pad=0.04)
plain("lightning", 2048, 90)
plain("sky", 2048)
plain("room", 2048, blur=2)
plain("desk", 2048)
plain("foam", 1024)
plain("caustics", 1024)
plain("droplets", 1024)
plain("rain", 1024)
plain("cork", 512)
plain("spray", 1024)

# where the lighthouse lamp sits inside the cropped island texture (u from left, v from top)
isl = Image.open(os.path.join(OUT, "island.png")).convert("RGBA")
arr = np.asarray(isl, dtype=np.float32)
top = arr[: int(arr.shape[0] * 0.33)]
warm = (top[..., 0] > 225) & (top[..., 1] > 190) & (top[..., 2] < 170) & (top[..., 3] > 200)
ys, xs = np.where(warm)
manifest["island"]["lamp"] = [float(xs.mean() / arr.shape[1]), float(ys.mean() / arr.shape[0])]
print("lamp uv", manifest["island"]["lamp"], "pixels", len(xs))
json.dump(manifest, open(os.path.join(OUT, "manifest.json"), "w"), indent=1)
