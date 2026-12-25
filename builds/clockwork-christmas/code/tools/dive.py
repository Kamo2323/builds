"""The last dive must go through the middle of the iris: distance from its centre when the camera passes the plaque."""
import sys; sys.path.insert(0, 'src'); import layout as L, numpy as np
A = L.camera(); X = np.array(L.TREE)
for f in range(1040, 1080, 2 if len(sys.argv) > 1 else 40): print(f, 'z', A[f][2].round(2), 'off', np.hypot(*(A[f][:2] - X[:2])).round(2), 'speed', (np.linalg.norm(A[min(f + 1, 1079)][:3] - A[f][:3]) * 24).round(1), 'lens', A[f][6].round(0))
q = [f for f in range(L.SWAP + 24, 1080) if abs(A[f][2] - L.Z_PLAQUE) < .45]; o = max(np.hypot(*(A[f][:2] - X[:2])) for f in q) if q else 0; print('passes the plaque at', q, 'largest distance from the centre', round(float(o), 2), 'PASS' if o < .85 else 'FAIL')
