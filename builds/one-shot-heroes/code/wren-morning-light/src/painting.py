# Prepare a painting for the hero: trim, light grade, save. For the Monet also cut a matte of the poplar
# so type can sit behind it.
import sys, json
import numpy as np
from PIL import Image, ImageFilter
Image.MAX_IMAGE_PIXELS = None
name = sys.argv[1]
CFG = {
  "monet":   dict(src="dl/monet-poppyfield-hi/monet-poppyfield-hi.jpg", crop=(0.004, 0.006, 0.996, 0.994), sat=1.04, con=1.03, top=(0.00, 0.0)),
  "cropsey": dict(src="dl/cropsey-wyoming/cropsey-wyoming.jpg", crop=(0.012, 0.016, 0.988, 0.984), sat=1.06, con=1.04, top=(0.0, 0.0)),
  "gifford": dict(src="dl/gifford-kauterskill/gifford-kauterskill.jpg", crop=(0.01, 0.008, 0.99, 0.992), sat=1.0, con=1.0, top=(0.0, 0.0)),
  "sisley":  dict(src="dl/sisley-meadow/sisley-meadow.jpg", crop=(0.004, 0.004, 0.996, 0.996), sat=1.05, con=1.03, top=(0.0, 0.0)),
  "kuindzhi":dict(src="dl/kuindzhi-dnieper/kuindzhi-dnieper.jpg", crop=(0.0, 0.0, 1.0, 1.0), sat=1.0, con=1.0, top=(0.0, 0.0)),
}
c = CFG[name]
im = Image.open(c["src"]).convert("RGB")
W, H = im.size
x0, y0, x1, y1 = c["crop"]
im = im.crop((round(W*x0), round(H*y0), round(W*x1), round(H*y1)))
a = np.asarray(im).astype(np.float32) / 255
lum = (a * [0.2126, 0.7152, 0.0722]).sum(2, keepdims=True)
a = lum + (a - lum) * c["sat"]
a = (a - 0.5) * c["con"] + 0.5
a = np.clip(a, 0, 1)
if name == "monet":
    # light grade: lean the sky blues a few degrees toward periwinkle (Wren's lavender), leave greens and pinks alone
    hsv = np.asarray(Image.fromarray((a * 255).astype(np.uint8)).convert("HSV")).astype(np.float32)
    hue = hsv[..., 0] * 360 / 255
    wgt = np.clip(1 - np.abs(hue - 215) / 42, 0, 1)[..., None] * np.clip(hsv[..., 1:2] / 60, 0, 1)
    th = np.deg2rad(9.0); c_, s_ = np.cos(th), np.sin(th)
    # hue rotation about the grey axis
    M = np.array([[c_ + (1 - c_) / 3, (1 - c_) / 3 - s_ / np.sqrt(3), (1 - c_) / 3 + s_ / np.sqrt(3)],
                  [(1 - c_) / 3 + s_ / np.sqrt(3), c_ + (1 - c_) / 3, (1 - c_) / 3 - s_ / np.sqrt(3)],
                  [(1 - c_) / 3 - s_ / np.sqrt(3), (1 - c_) / 3 + s_ / np.sqrt(3), c_ + (1 - c_) / 3]], np.float32)
    rot = a @ M.T
    a = np.clip(a * (1 - wgt) + rot * wgt, 0, 1)
    # and deepen those same blues so white type holds on the sky; trees, clouds and the field keep their light.
    # A little deeper again toward the top of the canvas, as a sky is.
    hh = a.shape[0]
    zen = 1 - 0.07 * np.clip(1 - (np.arange(hh) / hh) / 0.16, 0, 1)[:, None, None]
    k = float(sys.argv[2]) if len(sys.argv) > 2 else 0.85
    dk = a * (k * zen)
    g_ = (dk * [0.2126, 0.7152, 0.0722]).sum(2, keepdims=True)
    dk = np.clip(g_ + (dk - g_) * 1.14, 0, 1)        # keep it a deeper blue, not a greyer one
    a = a * (1 - wgt) + dk * wgt
out = Image.fromarray((a * 255 + 0.5).astype(np.uint8))
if name == "monet":
    # the hero shows it 1904 css px wide at 2x: resample once, here, so the browser maps it 1:1
    out = out.resize((3808, round(out.height * 3808 / out.width)), Image.LANCZOS)
out.save(f"assets/{name}.jpg", quality=93, subsampling=0)
print(name, out.size, round(out.width / out.height, 4))

if name == "monet":
    A = np.asarray(out).astype(np.float32)
    h, w, _ = A.shape
    # sky colour per row, read from columns either side of the poplar
    side = np.concatenate([A[:, int(w*0.455):int(w*0.535)], A[:, int(w*0.635):int(w*0.70)]], axis=1)
    sky = np.median(side, axis=1)                       # h x 3
    sky = np.asarray(Image.fromarray(sky[None].astype(np.uint8)).resize((h, 1)))[0].astype(np.float32)
    # smooth the row colours a little
    k = 41; pad = np.pad(sky, ((k//2, k//2), (0, 0)), mode="edge")
    sky = np.stack([np.convolve(pad[:, i], np.ones(k)/k, mode="valid") for i in range(3)], 1)
    d = np.sqrt(((A - sky[:, None, :]) ** 2).sum(2))
    # the poplar is darker and greener than the sky; pink cloud is lighter, so require "not lighter"
    L = (A * [0.2126, 0.7152, 0.0722]).sum(2); Ls = (sky * [0.2126, 0.7152, 0.0722]).sum(1)[:, None]
    darker = np.clip((Ls - L + 6) / 18, 0, 1)
    t = np.clip((d - 34) / (78 - 34), 0, 1); t = t*t*(3-2*t)
    alpha = t * darker
    # only the poplar column, feathered
    xs = np.arange(w) / w
    win = np.clip((xs - 0.545) / 0.012, 0, 1) * np.clip((0.628 - xs) / 0.012, 0, 1)
    ys = np.arange(h) / h
    winy = np.clip((0.60 - ys) / 0.05, 0, 1)
    alpha = alpha * win[None, :] * winy[:, None]
    m = Image.fromarray((alpha * 255).astype(np.uint8)).filter(ImageFilter.MedianFilter(5)).filter(ImageFilter.GaussianBlur(1.1))
    # close small sky-coloured pinholes inside the tree so letters do not sparkle through it
    solid = m.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.MinFilter(9)).filter(ImageFilter.GaussianBlur(1.5))
    m = Image.fromarray(np.maximum(np.asarray(m), (np.asarray(solid).astype(np.float32) * 0.92).astype(np.uint8)))
    rgba = np.dstack([np.asarray(out), np.asarray(m)])
    pop = Image.fromarray(rgba, "RGBA")
    pop.save("assets/monet-poplar.png")
    # preview on magenta
    pv = Image.new("RGBA", pop.size, (255, 0, 200, 255)); pv.alpha_composite(pop)
    pv.crop((int(w*0.50), 0, int(w*0.68), int(h*0.62))).convert("RGB").save("work/v-poplar.jpg", quality=90)
