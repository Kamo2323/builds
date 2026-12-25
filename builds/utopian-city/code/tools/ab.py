"""Before and after next to each other: python tools/ab.py OUT.jpg WIDTH before.png after.png [before after ...]"""
import sys, cv2, numpy as np; o, w, P = sys.argv[1], int(sys.argv[2]), sys.argv[3:]; R = []
for a, b in zip(P[::2], P[1::2]): R.append(np.hstack([cv2.resize(cv2.imread(p), (w, w * 9 // 16), interpolation=cv2.INTER_AREA) for p in (a, b)]))
cv2.imwrite(o, np.vstack(R), [cv2.IMWRITE_JPEG_QUALITY, 90])
