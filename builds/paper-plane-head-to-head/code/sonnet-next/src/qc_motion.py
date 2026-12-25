"""Checks camera and plane motion at 60 fps: where the plane sits on screen, how fast
the view turns, and any frame-to-frame jerk that would read as jitter."""
import numpy as np
import anim

N = 1200
rows = []
for i in range(N):
    s = anim.state(i / 60)
    p = 0.5 * (s["plane_p0"] + s["plane_p1"])
    c = 0.5 * (s["cam_p0"] + s["cam_p1"])
    f, r, u = (0.5 * (s[f"cam_{k}0"] + s[f"cam_{k}1"]) for k in "fru")
    d = p - c
    th = np.tan(np.radians(s["fov"]) / 2)
    z = d @ f
    sx = 0.5 + 0.5 * (d @ r) / (z * th * 960 / 1080)
    sy = 0.5 - 0.5 * (d @ u) / (z * th)
    rows.append((sx, sy, np.linalg.norm(d), *c, *f, *s["plane_R0"][:, 2]))
a = np.array(rows)
screen, dist, cam, fwd, nose = a[:, :2], a[:, 2], a[:, 3:6], a[:, 6:9], a[:, 9:12]
cut = 1080


def jerk(x):
    d2 = np.linalg.norm(x[2:] - 2 * x[1:-1] + x[:-2], axis=-1)
    d2[cut - 2:cut] = 0
    return d2


for name, x, unit in (("camera position (m)", cam, 1), ("view direction (deg)", fwd, 57.3),
                      ("plane on screen (px)", screen * [960, 1080], 1), ("plane nose (deg)", nose, 57.3)):
    j = jerk(x) * unit
    w = np.argsort(j)[::-1][:4]
    print(f"{name:22s} median jerk {np.median(j):.4f}  worst " + ", ".join(f"t={(k + 1) / 60:.2f}:{j[k]:.3f}" for k in w))
turn = np.degrees(np.arccos(np.clip(np.sum(fwd[1:] * fwd[:-1], 1), -1, 1))) * 60
turn[cut - 1] = 0
print(f"fastest view turn {turn.max():.0f} deg/s at t={np.argmax(turn) / 60:.2f}")
off = [i for i in range(N) if not (0.04 < screen[i, 0] < 0.96 and 0.04 < screen[i, 1] < 0.96)]
print("frames with plane centre near or outside the edge:", len(off), (off[0], off[-1]) if off else "")
for t in np.arange(0, 20, 1.0):
    i = int(t * 60)
    print(f"  t={t:4.1f} screen=({screen[i, 0]:.2f},{screen[i, 1]:.2f}) dist={dist[i]:.2f}")
