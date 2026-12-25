"""Art direction stills. usage: stills.py <name> [width]"""
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from engine import Camera, Engine, Look  # noqa: E402
import targets as T  # noqa: E402
import gpu  # noqa: E402

gpu.wait_for_room(1300)

OUT = Path(__file__).resolve().parents[1] / "work" / "stills"
OUT.mkdir(parents=True, exist_ok=True)

name = sys.argv[1] if len(sys.argv) > 1 else "words"
W = int(sys.argv[2]) if len(sys.argv) > 2 else 1920
H = W * 9 // 16
N = 1_400_000
t0 = time.time()
eng = Engine(W, H, count=N, shadow=3072)
rng = np.random.default_rng(3)
eng.init_scatter(radius=0.022, half=(19, 11))
pos = eng.read("pos")


def words_scene(lines, cap=2.5, n_text=900_000, dust=9_000):
    mask, ppu = T.text_mask(lines, cap, weight=760)
    pts, _ = T.sample_mask(mask, ppu, n_text, rng, slope=0.62, cap_h=0.42)
    pos[:n_text, :3] = pts
    pos[:n_text, 1] += pos[:n_text, 3]
    pos[n_text + dust:, 3] = 0.0
    d = pos[n_text:n_text + dust]
    near = T.sample_mask(mask, ppu, dust, rng)[0]
    d[:, :3] = near + np.c_[rng.standard_t(2, dust) * 0.9, np.zeros(dust), rng.standard_t(2, dust) * 0.9]
    d[:, 3] *= rng.uniform(0.6, 1.5, dust)
    d[:, 1] = d[:, 3]
    eng.upload(pos=pos, prv=pos, tgt=pos)


if name == "words":
    words_scene(["Some thoughts are", "faster than your fingers."], cap=1.95)
    cam = Camera(eye=(0, 44, 13.0), target=(0, 0, 0.25), fov=22, aperture=0.22)
    look = Look()
elif name == "macro":
    words_scene(["faster than", "your fingers."], cap=2.8)
    cam = Camera(eye=(-9.5, 3.4, 6.8), target=(-5.0, 0.1, 0.4), fov=34, aperture=0.16)
    look = Look(key_dir=(-0.82, 0.30, -0.28))
elif name in ("chladni", "chladni_low"):
    for k in range(150):
        eng.step(1, 1 / 60, k / 60, loud=1.0, lift=8.5, jitter=1.0,
                 modeA=(5, 2, -1, 0.085), modeB=(5, 2, -1, 0.085))
    if name == "chladni":
        cam = Camera(eye=(0, 25, 17), target=(0, 0, 0.6), fov=34, aperture=0.14)
    else:
        cam = Camera(eye=(-3.0, 3.2, 10.5), target=(0.4, 0.9, 0.0), fov=36, aperture=0.22)
    look = Look()
else:
    raise SystemExit("unknown still")

t1 = time.time()
img = eng.render(cam, look, samples=int(sys.argv[3]) if len(sys.argv) > 3 else 64, shutter=0.6, frame_seed=1)
t2 = time.time()
Image.fromarray(img).save(OUT / f"{name}.png")
print(f"setup {t1 - t0:.1f}s render {t2 - t1:.2f}s -> {OUT / (name + '.png')}")
