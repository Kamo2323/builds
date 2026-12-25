"""System Python: turn the camera keys into a periodic path, 4 samples per frame, that Blender reads."""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
from scipy.interpolate import CubicHermiteSpline
from scipy.ndimage import gaussian_filter1d

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config as C

SUB = 4   # samples per frame


def periodic(t, v):
    """Cyclic Catmull-Rom through keys at times t (first key at 0, period DUR)."""
    tt = np.concatenate([t[-3:] - C.DUR, t, t[:3] + C.DUR])
    vv = np.concatenate([v[-3:], v, v[:3]])
    m = np.zeros_like(vv)
    for i in range(1, len(tt) - 1):
        h0, h1 = tt[i] - tt[i - 1], tt[i + 1] - tt[i]
        d0, d1 = (vv[i] - vv[i - 1]) / h0, (vv[i + 1] - vv[i]) / h1
        m[i] = (d0 * h1 + d1 * h0) / (h0 + h1)
        if 13.0 <= tt[i] <= 16.7:          # close work round the bowl: monotone, so it never overshoots
            same = d0 * d1 > 0
            w0, w1 = 2 * h1 + h0, h1 + 2 * h0
            m[i] = np.where(same, (w0 + w1) / (w0 / np.where(same, d0, 1.0) + w1 / np.where(same, d1, 1.0)), 0.0)
    m[0], m[-1] = m[1], m[-2]
    return CubicHermiteSpline(tt, vv, m)


def sample(times):
    K = C.CAMERA_KEYS
    t = np.array([k[0] for k in K], float)
    out = {}
    for name, idx in (("pos", 1), ("tgt", 2), ("roll", 3), ("lens", 4)):
        out[name] = periodic(t, np.array([k[idx] for k in K], float))(np.asarray(times) % C.DUR)
    return out


def bank_from_motion(dt, pos):
    """Lean into sideways acceleration, like a camera drone in a turn."""
    vel = (np.roll(pos, -1, 0) - np.roll(pos, 1, 0)) / (2 * dt)
    acc = (np.roll(vel, -1, 0) - np.roll(vel, 1, 0)) / (2 * dt)
    f = vel / (np.linalg.norm(vel, axis=1, keepdims=True) + 1e-6)
    right = np.cross(f, np.array([0.0, 0.0, 1.0]))
    right /= np.linalg.norm(right, axis=1, keepdims=True) + 1e-6
    lat = (acc * right).sum(1)
    bank = np.clip(np.degrees(np.arctan(lat / 90.0)) * 0.45, -10, 10)
    return gaussian_filter1d(bank, 0.35 / dt, mode="wrap")


def main():
    C.CACHE.mkdir(exist_ok=True)
    n = C.NFRAMES * SUB
    dt = 1.0 / (C.FPS * SUB)
    times = np.arange(n) * dt
    s = sample(times)
    # a little smoothing takes the corners off the speed changes; periodic, so the loop stays clean
    smooth = lambda a, sec: gaussian_filter1d(a, sec / dt, axis=0, mode="wrap")
    pos, tgt = smooth(s["pos"], 0.13), smooth(s["tgt"], 0.17)
    # beside the bowl a few centimetres matter, so there the keys are followed exactly
    ease = lambda a, b, x: np.clip((x - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((x - a) / (b - a), 0, 1))
    w = (ease(14.5, 15.05, times) * (1 - ease(15.95, 16.35, times)))[:, None]
    pos, tgt = pos * (1 - w) + s["pos"] * w, tgt * (1 - w) + s["tgt"] * w
    lens = smooth(s["lens"], 0.2)
    roll = np.radians(smooth(s["roll"], 0.2) + bank_from_motion(dt, pos))
    fwd = tgt - pos
    fwd /= np.linalg.norm(fwd, axis=1, keepdims=True)
    up = np.zeros_like(fwd)
    up[:, 2] = 1.0
    right = np.cross(fwd, up)
    right /= np.linalg.norm(right, axis=1, keepdims=True)
    up = np.cross(right, fwd)
    c, sn = np.cos(roll)[:, None], np.sin(roll)[:, None]
    r2 = right * c + up * sn
    u2 = -right * sn + up * c
    R = np.stack([r2, u2, -fwd], axis=2)          # camera X right, Y up, Z back
    quat = np.zeros((n, 4))
    for i in range(n):
        m = R[i]
        tr = np.trace(m)
        if tr > 0:
            S = math.sqrt(tr + 1.0) * 2
            q = [0.25 * S, (m[2, 1] - m[1, 2]) / S, (m[0, 2] - m[2, 0]) / S, (m[1, 0] - m[0, 1]) / S]
        else:
            k = int(np.argmax(np.diag(m)))
            i1, i2 = (k + 1) % 3, (k + 2) % 3
            S = math.sqrt(max(1e-12, 1.0 + m[k, k] - m[i1, i1] - m[i2, i2])) * 2
            q = [0, 0, 0, 0]
            q[0] = (m[i2, i1] - m[i1, i2]) / S
            q[1 + k] = 0.25 * S
            q[1 + i1] = (m[i1, k] + m[k, i1]) / S
            q[1 + i2] = (m[i2, k] + m[k, i2]) / S
        q = np.array(q)
        if i and np.dot(q, quat[i - 1]) < 0:
            q = -q
        quat[i] = q
    speed = np.linalg.norm(np.roll(pos, -1, 0) - np.roll(pos, 1, 0), axis=1) / (2 * dt)
    np.savez(C.CACHE / "camera.npz", times=times, pos=pos, fwd=fwd, up=u2, quat=quat, lens=lens, speed=speed, sub=SUB)
    print("frames", C.NFRAMES, "min height", pos[:, 2].min().round(2), "max speed", speed.max().round(1))
    for t in np.arange(0, C.DUR, 1.0):
        i = int(round(t * C.FPS * SUB))
        f = fwd[i]
        yaw, pitch = math.degrees(math.atan2(f[0], f[1])), math.degrees(math.asin(f[2]))
        print(f"t={t:4.1f} pos={pos[i].round(1)} speed={speed[i]:6.1f} yaw={yaw:6.1f} pitch={pitch:6.1f} lens={lens[i]:.1f}")


if __name__ == "__main__":
    main()
