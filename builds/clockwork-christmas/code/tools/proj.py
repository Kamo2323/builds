"""Where points land in the picture. python tools/proj.py   x and y run from -1 to 1 inside the frame."""
import sys; sys.path.insert(0, 'src'); import numpy as np, layout as L
STAR = np.array([0, 0, float(sys.argv[1])])
def pr(a, p):
    f = a[3:6] - a[:3]; f = f / np.linalg.norm(f); r = np.cross(f, (0, 0, 1)); r /= np.linalg.norm(r); u = np.cross(r, f); d = np.array(p) - a[:3]; z = d @ f; k = a[6] / 18; return round(d @ r / z * k, 2), round(d @ u / z * k * 16 / 9, 2), round(z, 1)
A = L.camera()
for f in range(780, 896, 6):
    s, d = L.sleigh(f); s = np.array(s); d = np.array(d); print(f, 'star', pr(A[f], STAR), 'sleigh', pr(A[f], s), 'lead', pr(A[f], s + d / np.linalg.norm(d) * 4.4), 'eye', np.round(A[f][:3], 1), 'sl', np.round(s, 1))
