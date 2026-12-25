"""Web textures for the 3D models, all derived from Nano Banana 3 images in assets/raw.

Writes assets/tex/<name>.jpg (colour), <name>_n.jpg (normal map from the painted light and dark)
and, for the lit window sheets, <name>_e.jpg (only the glowing parts). No pixels are drawn.
"""
import os, sys
import numpy as np
from PIL import Image, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW, OUT = os.path.join(ROOT, "assets", "raw"), os.path.join(ROOT, "assets", "tex")

def normal_from(im, strength, blur=0.8, wrap=True):
    g = np.asarray(im.convert("L").filter(ImageFilter.GaussianBlur(blur)), dtype=np.float32) / 255.0
    if wrap:
        dx = (np.roll(g, -1, 1) - np.roll(g, 1, 1)) * 0.5
        dy = (np.roll(g, -1, 0) - np.roll(g, 1, 0)) * 0.5
    else:
        dy, dx = np.gradient(g)
    nx, ny, nz = -dx * strength, dy * strength, np.ones_like(g)
    l = np.sqrt(nx * nx + ny * ny + nz * nz)
    n = np.stack([nx / l, ny / l, nz / l], -1) * 0.5 + 0.5
    return Image.fromarray((n * 255).astype(np.uint8))

def tile(name, size=1024, strength=6.0, quality=90):
    im = Image.open(os.path.join(RAW, name + ".png")).convert("RGB").resize((size, size), Image.LANCZOS)
    im.save(os.path.join(OUT, name + ".jpg"), quality=quality)
    normal_from(im, strength).save(os.path.join(OUT, name + "_n.jpg"), quality=92)
    print(name, im.size)

def lit(name, size=2048, strength=5.0):
    im = Image.open(os.path.join(RAW, name + ".png")).convert("RGB").resize((size, size), Image.LANCZOS)
    im.save(os.path.join(OUT, name + ".jpg"), quality=90)
    normal_from(im, strength, wrap=False).save(os.path.join(OUT, name + "_n.jpg"), quality=92)
    a = np.asarray(im, dtype=np.float32)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    m = np.clip((r - 150) / 70, 0, 1) * np.clip((g - 95) / 60, 0, 1) * np.clip((r - b - 45) / 50, 0, 1)
    m = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2)), dtype=np.float32) / 255.0
    Image.fromarray((a * m[..., None]).astype(np.uint8)).save(os.path.join(OUT, name + "_e.jpg"), quality=90)
    print(name, im.size, "lit share", round(float(m.mean()), 4))

for n, s in [("hullwood", 7), ("deckwood", 6), ("sail", 3), ("rock", 9), ("grass", 5), ("plaster", 6), ("roof", 8), ("stonewall", 8), ("cobble", 9), ("iron", 5), ("rope", 7), ("paintwood", 6)]:
    tile(n, strength=s)
lit("facades"); lit("stern")

# cloud puffs keep their alpha. Edge colours are bled outward so filtering has no dark fringe.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
def sprites(name):
    im = Image.open(os.path.join(RAW, name + ".png")).convert("RGBA")
    a = np.asarray(im.getchannel("A"), dtype=np.float32) / 255.0
    rgb = np.asarray(im.convert("RGB"), dtype=np.float32)
    out, known = rgb.copy(), a > 0.5
    for radius in (3, 8, 20, 48):
        pm = np.asarray(Image.fromarray((rgb * a[..., None]).astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius)), dtype=np.float32)
        am = np.asarray(Image.fromarray((a * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius)), dtype=np.float32) / 255.0
        take = (~known) & (am > 0.02)
        out[take] = (pm / np.maximum(am[..., None], 1e-3))[take]; known |= take
    res = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).convert("RGBA"); res.putalpha(im.getchannel("A"))
    res.resize((1024, 1024), Image.LANCZOS).save(os.path.join(OUT, name + ".png"), optimize=True)
    print(name, "alpha coverage", round(float(a.mean()), 3))

sprites("puffs"); sprites("plants")
