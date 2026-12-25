"""Frame-to-frame quality check: finds pops (sudden jumps) and flicker (luminance that
oscillates). The one intended cut is at frame 1080."""
import sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image

CUTS = {1080}


def load(p):
    im = Image.open(p).convert("RGB")
    im = im.resize((120, 135), Image.BOX)
    return np.asarray(im, np.float32)


def main(folder):
    files = sorted(Path(folder).glob("f*.png"))
    with ThreadPoolExecutor(8) as pool:
        a = np.stack(list(pool.map(load, files)))
    lum = a @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    mean = lum.mean((1, 2))
    diff = np.abs(np.diff(a, axis=0)).mean((1, 2, 3))
    print(f"{len(files)} frames, mean luminance {mean.min():.1f}..{mean.max():.1f}")
    # a pop is a step much larger than its neighbourhood
    pops = []
    for i in range(len(diff)):
        near = np.r_[diff[max(i - 8, 0):i], diff[i + 1:i + 9]]
        base = np.median(near) if len(near) else diff[i]
        if diff[i] > base * 1.6 + 1.2:
            pops.append((i + 1, float(diff[i]), float(base)))
    print("pops (frame, step, typical):")
    for f, d, b in pops:
        print(f"  {f:4d} t={f / 60:5.2f}  {d:6.2f}  {b:6.2f}  {'intended cut' if f in CUTS else ''}")
    if not pops:
        print("  none")
    # flicker: second difference of exposure
    d2 = np.abs(mean[2:] - 2 * mean[1:-1] + mean[:-2])
    d2[[i for c in CUTS for i in (c - 2, c - 1) if i < len(d2)]] = 0
    worst = np.argsort(d2)[::-1][:6]
    print("largest brightness flicker (frame, levels):", [(int(i) + 1, round(float(d2[i]), 2)) for i in worst])
    print("fastest motion (frame, mean step):", [(int(i) + 1, round(float(diff[i]), 1)) for i in np.argsort(diff)[::-1][:6]])


if __name__ == "__main__":
    main(sys.argv[1])
