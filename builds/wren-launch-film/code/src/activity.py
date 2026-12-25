"""Replay the film's simulation and record what the sand is doing on every frame.

The sound mix is driven by these curves, so the grains you hear are the grains you see:
landings, grains in flight and speed, each split into left and right as seen by the camera.
"""
from pathlib import Path

import numpy as np

import film as F

ROOT = Path(__file__).resolve().parents[1]
STRIDE = 7


def main():
    f = F.Film(320, 180, shadow=1024)
    frames = int(F.DURATION * 60)
    out = {k: np.zeros((frames, 2), "f4") for k in ("land", "air", "speed")}
    prev = f.eng.read("pos")[::STRIDE, :4].copy()
    was_fast = np.zeros(len(prev), bool)
    for n in range(frames):
        t = n / 60
        f.advance(t)
        pos = f.eng.read("pos")[::STRIDE, :4]
        cam = f.camera(t)
        fwd = np.subtract(cam.target, cam.eye)
        dist = np.linalg.norm(fwd)
        fwd /= dist
        right = np.cross(fwd, [0, 1, 0])
        right /= np.linalg.norm(right)
        half = dist * np.tan(np.radians(cam.fov) / 2) * 16 / 9
        d = pos[:, :3] - prev[:, :3]
        speed = np.minimum(np.linalg.norm(d, axis=1) * 60, 60)
        visible = (pos[:, 3] > 0) & (np.abs((pos[:, :3] - np.array(cam.target)) @ right) < half * 1.3)
        pan = np.clip(0.5 + 0.5 * ((pos[:, :3] - np.array(cam.target)) @ right) / half, 0, 1)
        fast = speed > 1.6
        landed = was_fast & (speed < 0.7) & visible
        flying = (pos[:, 1] > 0.12) & (speed > 0.8) & visible
        for key, w in (("land", landed.astype("f4")), ("air", flying.astype("f4")), ("speed", np.where(visible, speed, 0))):
            r = float((w * pan).sum())
            out[key][n] = (float(w.sum()) - r, r)
        was_fast = fast
        prev = pos.copy()
        if n % 240 == 0:
            print(f"t={t:5.1f} land={out['land'][n].sum():8.0f} air={out['air'][n].sum():8.0f}", flush=True)
    np.savez(ROOT / "work" / "activity.npz", onsets=np.array(f.audio.onsets), words=np.array(f.audio.words), **out)
    print("saved", ROOT / "work" / "activity.npz")


if __name__ == "__main__":
    main()
