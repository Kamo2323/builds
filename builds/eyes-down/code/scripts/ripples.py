"""Water: a damped, slightly dispersive wave equation on the flooded street.

Two layers. The rain layer takes every drop and cascade impact logged by the particle
sim and runs on the world's clock, so it freezes when time does. The walker layer takes
each footfall and the searchlight's blow, and never stops: you are the only thing moving.
Writes one 16-bit height image per film frame to cache/ripples/.

    python scripts/ripples.py
"""
import math
import sys
import time
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config as C
import walk

X0, X1, Y0, Y1 = -4.2, 4.2, 0.0, 28.0        # must match the water shader's mapping
DX = 0.0125
NX, NY = int(round((X1 - X0) / DX)), int(round((Y1 - Y0) / DX))
SUB = 4
DT = 1.0 / (C.FPS * SUB)
SPEED2 = 0.27 ** 2
CAPILLARY = 9.0e-6
SPAN = 0.055                                  # metres covered by the 0..1 pixel range


class Water:
    def __init__(self, damping):
        self.h = np.zeros((NY, NX), np.float32)
        self.prev = self.h.copy()
        self.damp = damping

    def step(self):
        lap = cv2.Laplacian(self.h, cv2.CV_32F, ksize=1, borderType=cv2.BORDER_REFLECT)
        bih = cv2.Laplacian(lap, cv2.CV_32F, ksize=1, borderType=cv2.BORDER_REFLECT)
        new = self.h + (self.h - self.prev) * (1.0 - self.damp)
        new += lap * (SPEED2 * DT * DT / DX ** 2)
        new -= bih * (CAPILLARY * DT * DT / DX ** 4)
        self.prev, self.h = self.h, new

    def drop(self, x, y, radius, amp, ry=None):
        """Volume-preserving dimple (a ring of raised water around a hole)."""
        ry = ry or radius
        ci, cj = (x - X0) / DX, (y - Y0) / DX
        ri, rj = int(3 * radius / DX) + 1, int(3 * ry / DX) + 1
        i0, i1 = max(0, int(ci) - ri), min(NX, int(ci) + ri + 1)
        j0, j1 = max(0, int(cj) - rj), min(NY, int(cj) + rj + 1)
        if i0 >= i1 or j0 >= j1:
            return
        xs = (np.arange(i0, i1) - ci) * DX / radius
        ys = (np.arange(j0, j1) - cj) * DX / ry
        d2 = xs[None, :] ** 2 + ys[:, None] ** 2
        k = (amp * (1.0 - d2) * np.exp(-d2)).astype(np.float32)
        self.h[j0:j1, i0:i1] -= k
        self.prev[j0:j1, i0:i1] -= k * 0.35


def main():
    hits = np.load(C.CACHE / "rain_hits.npz")["hits"]
    inside = (hits[:, 1] > X0) & (hits[:, 1] < X1) & (hits[:, 2] > Y0) & (hits[:, 2] < Y1)
    water_hits = inside & np.isin(hits[:, 4].astype(int), (0, 3, 4))
    hits = hits[water_hits]
    hits = hits[np.argsort(hits[:, 0], kind="stable")]
    rng = np.random.default_rng(7)
    hits = hits[(hits[:, 4] != 3) | (rng.random(len(hits)) < 0.55)]
    steps = walk.footfalls()
    out_dir = C.CACHE / "ripples"
    out_dir.mkdir(parents=True, exist_ok=True)

    rain, own = Water(0.016), Water(0.007)
    t = -1.4
    k = 0
    clock = 0.0
    si = 0
    steps = sorted(steps)
    slam_done = False
    t_begin = time.time()
    peak = 0.0
    for frame in range(C.F0 - 42, C.F_END + 1):
        for sub in range(SUB):
            t = C.time_of(frame + sub / SUB)
            # the rain eases off after the blackout, so the street turns to a mirror for the eye
            ease = 1.0 - 0.90 * max(0.0, min(1.0, (t - C.BLACKOUT) / 0.7)) if t < C.RELEASE else 1.0
            own_damp = max(0.0, min(1.0, (t - C.BLACKOUT) / 0.5))
            rain.damp = 0.016 + 0.020 * own_damp * (t < C.FREEZE_START)
            while k < len(hits) and hits[k, 0] <= t:
                _, x, y, _, kind, size = hits[k]
                size = size * ease
                if kind == 0:
                    rain.drop(x, y, 0.017, 0.0021 * size)
                elif kind == 3:
                    rain.drop(x, y, 0.030, 0.0036 * size)
                else:
                    rain.drop(x, y, 0.028, 0.0065 * size)
                k += 1
            while si < len(steps) and steps[si][0] <= t:
                _, x, y, strength, _ = steps[si]
                own.drop(x, y, 0.085, 0.016 * strength, ry=0.15)
                for _n in range(14):
                    a, r = rng.uniform(0, 2 * math.pi), rng.uniform(0.12, 0.34)
                    own.drop(x + r * math.cos(a), y + r * math.sin(a), 0.022, 0.0036 * strength)
                si += 1
            if not slam_done and t >= C.SLAM:
                (px, py, _), _, _, _ = walk.pose(C.SLAM)
                for a in np.linspace(0, 2 * math.pi, 90, endpoint=False):
                    own.drop(px + 0.75 * math.cos(a), py + 2.3 + 0.75 * math.sin(a), 0.07, 0.0022)
                slam_done = True
            own.step()
            clock += C.time_rate(t)
            while clock >= 1.0:
                rain.step()
                clock -= 1.0
        if frame >= C.F0:
            h = rain.h + own.h
            peak = max(peak, float(np.abs(h).max()))
            img = (np.clip(0.5 + h / SPAN, 0, 1) * 65535).astype(np.uint16)
            cv2.imwrite(str(out_dir / f"r_{frame:04d}.png"), img[::-1], [cv2.IMWRITE_PNG_COMPRESSION, 1])
        if frame % 90 == 0:
            print(f"[ripples] frame {frame} t={C.time_of(frame):+.1f} impacts={k} "
                  f"rms={float(np.sqrt(np.mean((rain.h + own.h) ** 2))) * 1000:.3f}mm {time.time() - t_begin:.0f}s", flush=True)
    assert np.isfinite(rain.h).all() and np.isfinite(own.h).all(), "wave solver blew up"
    print(f"[ripples] done: {C.F_END - C.F0 + 1} frames, {k} impacts, {len(steps)} footfalls, "
          f"peak height {peak * 1000:.1f}mm, {time.time() - t_begin:.0f}s")


if __name__ == "__main__":
    main()
