"""Turn type, shapes and forms into grain target positions."""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[1]
FONT = str(ROOT / "assets" / "fonts" / "Inter-var.ttf")


def font(size, weight=700):
    f = ImageFont.truetype(FONT, size)
    f.set_variation_by_axes([weight])
    return f


def text_mask(lines, cap_units, weight=720, px_per_unit=80, line_gap=0.62, tracking=-0.012,
              align="center"):
    """Render lines of type. Returns (mask, px_per_unit). cap_units is cap height in world units."""
    probe = font(1000, weight)
    cap = probe.getbbox("H")[3] - probe.getbbox("H")[1]
    size = int(cap_units * px_per_unit * 1000 / cap)
    f = font(size, weight)
    track = tracking * size
    widths = [sum(f.getlength(ch) + track for ch in ln) for ln in lines]
    cap_px = cap_units * px_per_unit
    step = cap_px * (1 + line_gap)
    W = int(max(widths) + size)
    H = int(step * (len(lines) - 1) + cap_px + size)
    img = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(img)
    top = f.getbbox("H")[1]
    for i, (ln, w) in enumerate(zip(lines, widths)):
        x = (W - w) / 2 if align == "center" else size / 2
        y = size / 2 + i * step - top
        for k, ch in enumerate(ln):
            # pair-kerned advance keeps spacing natural while adding tracking
            d.text((x, y), ch, font=f, fill=255)
            nxt = ln[k + 1] if k + 1 < len(ln) else ""
            adv = f.getlength(ch + nxt) - f.getlength(nxt) if nxt else f.getlength(ch)
            x += adv + track
    return np.asarray(img, np.float32) / 255.0, px_per_unit


def sample_mask(mask, ppu, n, rng, slope=0.55, cap_h=0.30, edge_bias=0.16):
    """Sample n grain positions inside a mask, piled like sand (angle of repose).

    Returns (n,3) positions centred on the mask centre, plus the normalised x of each grain.
    """
    solid = mask > 0.5
    dist = ndimage.distance_transform_edt(solid) / ppu
    ys, xs = np.nonzero(solid)
    d = dist[ys, xs]
    w = 1.0 + edge_bias * 6.0 * np.exp(-d / (2.0 / ppu * 2))
    w /= w.sum()
    idx = rng.choice(len(xs), size=n, p=w)
    jx = rng.uniform(-0.5, 0.5, n)
    jy = rng.uniform(-0.5, 0.5, n)
    px = xs[idx] + jx
    py = ys[idx] + jy
    H, W = mask.shape
    out = np.empty((n, 3), "f4")
    out[:, 0] = (px - W / 2) / ppu
    out[:, 2] = (py - H / 2) / ppu
    heap = np.minimum(d[idx] * slope, cap_h)
    depth = rng.random(n) ** 3
    out[:, 1] = heap * (1.0 - depth) + rng.random(n) * 0.012
    return out, px / W


def scatter_ring(n, rng, inner, outer, center=(0, 0)):
    a = rng.uniform(0, 2 * np.pi, n)
    r = np.sqrt(rng.uniform(inner ** 2, outer ** 2, n))
    out = np.zeros((n, 3), "f4")
    out[:, 0] = center[0] + r * np.cos(a)
    out[:, 2] = center[1] + r * np.sin(a)
    return out
