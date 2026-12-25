"""Linear EXR to finished frame: haze, bloom, exposure, Blender's AgX, per-shot grade, vignette, grain.

Run with Blender's bundled python (has OpenImageIO, PyOpenColorIO, numpy):
  <blender>/5.3/python/bin/python.exe -I -B scripts/post.py IN_DIR OUT_DIR [--shot S01]
Stills: writes OUT_DIR/fNNNNN.png for every EXR in IN_DIR that has no newer PNG.
Also importable: develop(path, shot, frame) -> float32 HxWx3 in display space.
"""
import glob
import json
import os
import re
import sys

import numpy as np
import OpenImageIO as oiio
import PyOpenColorIO as ocio

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# the OCIO config inside Blender: <blender>/5.3/datafiles/colormanagement/config.ocio
OCIO_CFG = os.environ.get("POMPEII_OCIO", "config.ocio")

# exposure in stops; haze (linear colour, amount); bloom amount; lift/gamma/gain; saturation
# the lamp dies at frame 876: hold the dark for a beat, then let the eyes adjust
LAMP_OUT_FADE = {877: 0.03, 878: 0.06, 879: 0.11, 880: 0.20, 881: 0.33, 882: 0.50, 883: 0.68, 884: 0.83, 885: 0.94}
GRADE = {
    "S01": dict(ev=0.58, specks=True, haze=((0.17, 0.11, 0.085), 0.50), bloom=0.09, lift=(0.000, -0.001, 0.006),
                gamma=(1.00, 1.00, 1.00), gain=(1.015, 1.00, 0.985), sat=0.97),
    "S02": dict(ev=0.28, specks=True, haze=((0.46, 0.56, 0.72), 0.50), bloom=0.05, lift=(0.0, 0.0, 0.0),
                gamma=(1.00, 1.00, 1.00), gain=(1.02, 1.00, 0.98), sat=1.12),
    "S03": dict(ev=0.15, haze=None, bloom=0.08, lift=(0.004, 0.001, -0.002),
                gamma=(1.00, 1.00, 1.00), gain=(1.02, 1.00, 0.97), sat=1.05),
    "S04": dict(ev=-0.15, haze_band=(0.2, 0.71), haze=((0.40, 0.52, 0.72), 0.34), bloom=0.05, lift=(0.0, 0.0, 0.0),
                gamma=(1.00, 1.00, 1.00), gain=(1.01, 1.00, 0.99), sat=1.10),
    "S05": dict(ev=0.45, haze=None, bloom=0.05, lift=(0.0, 0.0, 0.002),
                gamma=(1.00, 1.00, 1.00), gain=(1.01, 0.99, 0.96), sat=0.86),
    "S06": dict(ev=0.30, fade=LAMP_OUT_FADE, haze=None, bloom=0.14, lift=(-0.002, 0.000, 0.008),
                gamma=(1.00, 1.00, 1.00), gain=(1.02, 1.00, 1.00), sat=1.02),
    "S07a": dict(ev=0.50, haze=None, bloom=0.06, lift=(0.0, 0.0, 0.003),
                 gamma=(1.00, 1.00, 1.00), gain=(1.02, 0.99, 0.95), sat=0.88),
    "S07b": dict(ev=0.55, haze=None, bloom=0.06, lift=(0.0, 0.0, 0.003),
                 gamma=(1.00, 1.00, 1.00), gain=(1.02, 0.99, 0.95), sat=0.86),
    "S08": dict(ev=0.0, haze=None, bloom=0.04, lift=(0.0, 0.0, 0.0),
                gamma=(1.00, 1.00, 1.00), gain=(1.01, 1.00, 0.99), sat=1.02),
}

_cpu = None


def _display_transform():
    global _cpu
    if _cpu is None:
        cfg = ocio.Config.CreateFromFile(OCIO_CFG)
        dt = ocio.DisplayViewTransform(src="scene_linear", display="sRGB", view="AgX")
        vp = ocio.LegacyViewingPipeline()
        vp.setDisplayViewTransform(dt)
        vp.setLooksOverrideEnabled(True)
        vp.setLooksOverride("AgX - Medium High Contrast")
        _cpu = vp.getProcessor(cfg, cfg.getCurrentContext()).getDefaultCPUProcessor()
    return _cpu


def read_exr(path):
    inp = oiio.ImageInput.open(path)
    rgb = mist = None
    sub = 0
    while inp.seek_subimage(sub, 0):
        spec = inp.spec()
        names = list(spec.channelnames)
        data = inp.read_image(sub, 0, 0, spec.nchannels, "float")
        part = spec.getattribute("name") or ""
        full = [n if "." in n else f"{part}.{n}" for n in names]

        def pick(suffixes):
            out = []
            for s in suffixes:
                hit = [i for i, n in enumerate(full) if n.endswith(s)]
                if not hit:
                    return None
                out.append(hit[0])
            return data[..., out]

        c = pick(("Combined.R", "Combined.G", "Combined.B"))
        if c is None and rgb is None and part.endswith("Combined"):
            c = data[..., :3]
        if c is not None:
            rgb = np.array(c, dtype=np.float32)
        m = pick(("Mist.Z",)) if pick(("Mist.Z",)) is not None else pick(("Mist.V",))
        if m is None and part.endswith("Mist"):
            m = data[..., :1]
        if m is not None:
            mist = np.array(m[..., 0], dtype=np.float32)
        sub += 1
    inp.close()
    if rgb is None:
        raise RuntimeError("no Combined pass in " + path)
    return np.nan_to_num(rgb, nan=0.0, posinf=1000.0, neginf=0.0).clip(0.0, 1000.0), mist


def _blur(img, r):
    """Box blur applied three times (close to gaussian), via cumulative sums."""
    for _ in range(3):
        for ax in (0, 1):
            pad = [(r + 1, r) if i == ax else (0, 0) for i in range(img.ndim)]
            c = np.cumsum(np.pad(img, pad, mode="edge"), axis=ax, dtype=np.float64)
            n = img.shape[ax]
            hi = np.take(c, np.arange(2 * r + 1, 2 * r + 1 + n), axis=ax)
            lo = np.take(c, np.arange(0, n), axis=ax)
            img = ((hi - lo) / (2 * r + 1)).astype(np.float32)
    return img


def _bloom(rgb, amount):
    h, w, _ = rgb.shape
    hh, ww = h // 4 * 4, w // 4 * 4
    bright = np.maximum(rgb[:hh, :ww] - 1.0, 0.0)
    small = bright.reshape(hh // 4, 4, ww // 4, 4, 3).mean(axis=(1, 3))
    glow = _blur(small, 2) * 0.6 + _blur(small, 8) * 0.4 + _blur(small, 24) * 0.35
    up = np.repeat(np.repeat(glow, 4, axis=0), 4, axis=1)
    up = _blur(up, 2)
    out = rgb.copy()
    out[:hh, :ww] += up * amount * 4.0
    return out


def _reach(a, r, axis, pick):
    """Sliding max or min of radius r along one axis, built from a few doubling shifts."""
    done, n = 0, a.shape[axis]
    while done < r:
        s = min(2 * done + 1, r - done)
        back = np.take(a, np.maximum(np.arange(n) - s, 0), axis=axis)
        ahead = np.take(a, np.minimum(np.arange(n) + s, n - 1), axis=axis)
        a = pick(a, pick(back, ahead))
        done += s
    return a


def _specks(mist, r):
    """1 on small near things hanging in open sky (falling pumice, leaves). Their mist value is a blend with
    the sky, so the normal haze paints a flat patch round each one. Large shapes and skylines stay 0."""
    closed = mist
    for pick in (np.maximum, np.minimum):
        for ax in (0, 1):
            closed = _reach(closed, r, ax, pick)
    mask = ((closed >= 0.999) & (mist < 0.999)).astype(np.float32)
    for ax in (0, 1):
        mask = _reach(mask, 3, ax, np.maximum)
    return _blur(mask, 2)


def _solid_band_haze(mist, amount, lo, hi):
    """Haze only large solid shapes at middle distance (the mountain). The opening drops slivers such as
    pine needles, the upper limit keeps the eruption column dark, and soft edges avoid rims."""
    region = ((mist > lo) & (mist < hi)).astype(np.float32)
    for pick in (np.minimum, np.maximum):
        for ax in (0, 1):
            region = _reach(region, 3, ax, pick)
    depth = _blur(np.clip(mist, 0.0, hi), 3)
    return (1.0 - np.exp(-depth * 3.2)) * amount * _blur(region, 3)


def _nearest(mist):
    """3x3 minimum: an edge pixel takes the depth of the object on it, or haze rings every silhouette."""
    out = mist
    for ax in (0, 1):
        out = np.minimum(out, np.minimum(np.roll(out, 1, axis=ax), np.roll(out, -1, axis=ax)))
    return out


def develop(path, shot, frame, exposure=None):
    g = GRADE[shot]
    rgb, mist = read_exr(path)
    if g["haze"] and mist is not None:
        color, amount = g["haze"]
        speck = _specks(mist, round(mist.shape[1] / 48)) if g.get("specks") else 0.0
        mist = _nearest(mist)
        geo = (mist < 0.999).astype(np.float32)
        f = (1.0 - np.exp(-np.clip(mist, 0, 1) * 3.2)) * amount * geo * (1.0 - speck)
        if g.get("haze_band"):
            f = _solid_band_haze(mist, amount, *g["haze_band"])
        rgb = rgb * (1.0 - f[..., None]) + np.array(color, np.float32) * f[..., None]
    if g["bloom"]:
        rgb = _bloom(rgb, g["bloom"])
    rgb = np.ascontiguousarray(rgb * (2.0 ** g["ev"]), dtype=np.float32)
    h, w, _ = rgb.shape
    _display_transform().applyRGB(rgb)
    out = np.clip(rgb, 0.0, 1.0)
    lift = np.array(g["lift"], np.float32)
    gamma = np.array(g["gamma"], np.float32)
    gain = np.array(g["gain"], np.float32)
    out = np.clip((out * gain + lift * (1.0 - out)), 0.0, 1.0) ** (1.0 / gamma)
    luma = out @ np.array((0.2126, 0.7152, 0.0722), np.float32)
    out = luma[..., None] + (out - luma[..., None]) * g["sat"]
    out = out * g.get("fade", {}).get(frame, 1.0)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    r2 = ((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2
    out *= (1.0 - 0.13 * np.clip(r2 - 0.25, 0.0, 1.6))[..., None]
    rng = np.random.default_rng(frame * 9973 + 5)
    grain = rng.standard_normal((h, w)).astype(np.float32) * 0.009
    out += (grain * (1.0 - np.abs(luma - 0.45)))[..., None]
    return np.clip(out, 0.0, 1.0).astype(np.float32)


def write_png(path, img, bits=8):
    h, w, _ = img.shape
    if bits == 8:
        rng = np.random.default_rng(1)
        data = np.clip(img * 255.0 + rng.random((h, w, 1)), 0, 255).astype(np.uint8)
        spec = oiio.ImageSpec(w, h, 3, oiio.UINT8)
    else:
        data = (img * 65535.0 + 0.5).astype(np.uint16)
        spec = oiio.ImageSpec(w, h, 3, oiio.UINT16)
    out = oiio.ImageOutput.create(path)
    out.open(path, spec)
    out.write_image(data)
    out.close()


def shot_of(frame):
    sys.path.insert(0, os.path.join(ROOT, "blender"))
    import common
    for k, (a, b, _) in common.SHOTS.items():
        if a <= frame <= b:
            return k
    raise ValueError(frame)


def main():
    src, dst = sys.argv[1], sys.argv[2]
    forced = sys.argv[sys.argv.index("--shot") + 1] if "--shot" in sys.argv else None
    os.makedirs(dst, exist_ok=True)
    for path in sorted(glob.glob(os.path.join(src, "f*.exr"))):
        frame = int(re.search(r"f(\d+)\.exr", path).group(1))
        out = os.path.join(dst, f"f{frame:05d}.png")
        if os.path.exists(out) and os.path.getmtime(out) > os.path.getmtime(path) and "--force" not in sys.argv:
            continue
        write_png(out, develop(path, forced or shot_of(frame), frame))
        print("developed", out)


if __name__ == "__main__":
    main()
