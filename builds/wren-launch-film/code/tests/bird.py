import sys, time
from pathlib import Path
import numpy as np
from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from engine import Camera, Engine, Look
import wren_form as W
import gpu
gpu.wait_for_room(1300)
N = 1_400_000
eng = Engine(1920, 1080, count=N, shadow=3072)
eng.init_scatter(radius=0.022, half=(19, 11))
pos, attr = eng.read("pos"), eng.read("attr")
n = 1_000_000
rng = np.random.default_rng(1)
t0 = time.time()
pts, grp, col, tint = W.build(n)
print("built", round(time.time() - t0, 1), "s", pts.min(0).round(2), pts.max(0).round(2))
pos[:n, :3] = pts
pos[:n, 3] = 0.030 * np.exp(rng.normal(0, 0.18, n))
attr[:n, 1] = tint
attr[:n, 3] = grp * 16 + col
pos[n:, 3] *= np.where(rng.random(N - n) < 0.08, 1.0, 0.0)
eng.upload(pos=pos, prv=pos, attr=attr, tgt=pos)
for name, cam in (
    ("bird", Camera(eye=(3.0, 8.0, 25.0), target=(0.4, 5.2, 0), fov=30, aperture=0.18)),
    ("bird34", Camera(eye=(15.0, 9.5, 19.0), target=(0.6, 5.2, 0), fov=30, aperture=0.25)),
):
    look = Look(key_dir=(-0.62, 0.62, 0.45), rim_dir=(0.45, 0.35, -0.82), rim_col=(1.5, 1.0, 4.2))
    Image.fromarray(eng.render(cam, look, samples=48)).save(f"work/stills/{name}.png")
print("done", round(time.time() - t0, 1))
