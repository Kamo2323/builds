"""Paint the woven silk runner that lies under the tea bowl: colour, gold mask and thread height.
Run with system Python; the build reads tex/brocade_*.png."""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = Path(__file__).resolve().parents[1] / "tex"
W, H = 2304, 2458                 # 0.90 m by 0.96 m at 2560 px per metre
THREAD = 6                        # px per thread, about 2.3 mm


def noise(rng, h, w, cell):
    small = rng.random((h // cell + 3, w // cell + 3)).astype(np.float32)
    im = Image.fromarray((small * 255).astype(np.uint8)).resize(((w // cell + 3) * cell, (h // cell + 3) * cell), Image.BICUBIC)
    return np.asarray(im, np.float32)[:h, :w] / 255.0


def main():
    rng = np.random.default_rng(5)
    OUT.mkdir(exist_ok=True)
    col = Image.new("RGB", (W, H), (22, 34, 84))
    gold = Image.new("L", (W, H), 0)
    raised = Image.new("L", (W, H), 0)
    d, g, r = ImageDraw.Draw(col), ImageDraw.Draw(gold), ImageDraw.Draw(raised)

    # rows of overlapping waves, each a fan of arcs
    R = 86
    rows = int(H / (R * 0.52)) + 3
    for j in range(rows):
        y = j * R * 0.52
        off = R if j % 2 else 0
        for i in range(-1, W // (2 * R) + 2):
            x = i * 2 * R + off
            base = (20, 30 + int(rng.integers(0, 8)), 78 + int(rng.integers(0, 16)))
            d.ellipse((x - R, y - R, x + R, y + R), fill=base)
            g.ellipse((x - R, y - R, x + R, y + R), fill=0)
            r.ellipse((x - R, y - R, x + R, y + R), fill=0)
            for k, (rr, c, is_gold) in enumerate(((0.93, (178, 134, 54), True), (0.70, (46, 112, 128), False),
                                                  (0.47, (108, 148, 168), False), (0.22, (178, 134, 54), True))):
                q = R * rr
                d.arc((x - q, y - q, x + q, y + q), 180, 360, fill=c, width=7 if k < 2 else 6)
                r.arc((x - q, y - q, x + q, y + q), 180, 360, fill=150, width=7)
                if is_gold:
                    g.arc((x - q, y - q, x + q, y + q), 180, 360, fill=255, width=7)

    def petal_poly(cx, cy, ang, rad):
        pts = []
        for u, v in ((0, 0.12), (0.30, 0.42), (0.44, 0.74), (0.30, 0.98), (0.10, 1.0), (0.0, 0.86), (-0.10, 1.0),
                     (-0.30, 0.98), (-0.44, 0.74), (-0.30, 0.42)):
            x, y = u * rad, v * rad
            pts.append((cx + x * math.cos(ang) - y * math.sin(ang), cy + x * math.sin(ang) + y * math.cos(ang)))
        return pts

    # embroidered blossoms and leaves of gold, scattered in loose drifts
    for _ in range(75):
        cx, cy = rng.uniform(80, W - 80), rng.uniform(80, H - 80)
        rad = rng.uniform(26, 66)
        pale = [(236, 188, 202), (246, 224, 222), (214, 116, 146), (232, 160, 178)][int(rng.integers(4))]
        a0 = rng.uniform(0, 6.3)
        for p in range(5):
            poly = petal_poly(cx, cy, a0 + p * 2 * math.pi / 5, rad)
            d.polygon(poly, fill=pale, outline=(150, 108, 40))
            g.polygon(poly, fill=0, outline=200)
            r.polygon(poly, fill=235)
            for s in (-0.16, 0.0, 0.16):
                a = a0 + p * 2 * math.pi / 5 + s
                e = (cx - math.sin(a) * rad * 0.66, cy + math.cos(a) * rad * 0.66)
                d.line((cx, cy, *e), fill=tuple(int(c * 0.82) for c in pale), width=3)
        d.ellipse((cx - rad * 0.17, cy - rad * 0.17, cx + rad * 0.17, cy + rad * 0.17), fill=(196, 148, 56))
        g.ellipse((cx - rad * 0.17, cy - rad * 0.17, cx + rad * 0.17, cy + rad * 0.17), fill=255)
        r.ellipse((cx - rad * 0.17, cy - rad * 0.17, cx + rad * 0.17, cy + rad * 0.17), fill=255)

    # borders
    for inset, width, c, is_gold in ((26, 30, (180, 136, 52), True), (74, 10, (150, 36, 44), False), (96, 14, (180, 136, 52), True)):
        d.rectangle((inset, inset, W - inset, H - inset), outline=c, width=width)
        r.rectangle((inset, inset, W - inset, H - inset), outline=220, width=width)
        g.rectangle((inset, inset, W - inset, H - inset), outline=255 if is_gold else 0, width=width)

    col = np.asarray(col, np.float32) / 255.0
    gold = np.asarray(gold, np.float32) / 255.0
    raised = np.asarray(raised.filter(ImageFilter.GaussianBlur(1.6)), np.float32) / 255.0

    # the weave: warp over weft in a checker of threads, each thread a little different
    yy, xx = np.mgrid[0:H, 0:W]
    tx, ty = xx // THREAD, yy // THREAD
    over = ((tx + 2 * ty) % 4) < 2
    fx, fy = (xx % THREAD + 0.5) / THREAD, (yy % THREAD + 0.5) / THREAD
    warp_h, weft_h = np.sin(math.pi * fx), np.sin(math.pi * fy)
    weave = np.where(over, warp_h, weft_h)
    jx = rng.uniform(0.80, 1.20, W // THREAD + 1).astype(np.float32)[tx]
    jy = rng.uniform(0.80, 1.20, H // THREAD + 1).astype(np.float32)[ty]
    thread = np.where(over, jx, jy)
    slub = 0.86 + 0.28 * noise(rng, H, W, 90)
    fuzz = 0.93 + 0.14 * noise(rng, H, W, 3)
    shade = (0.66 + 0.42 * weave) * thread * slub * fuzz
    col = np.clip(col * shade[..., None], 0, 1)
    height = np.clip(0.35 * weave * thread + 0.55 * raised + 0.10 * noise(rng, H, W, 40), 0, 1)

    Image.fromarray((col * 255).astype(np.uint8)).save(OUT / "brocade_col.png")
    Image.fromarray((np.clip(gold * (0.7 + 0.3 * weave), 0, 1) * 255).astype(np.uint8)).save(OUT / "brocade_gold.png")
    Image.fromarray((height * 255).astype(np.uint8)).save(OUT / "brocade_hgt.png")
    print("textures written", col.shape)


if __name__ == "__main__":
    main()
