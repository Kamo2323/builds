"""Numbered contact sheet.  python tools/gs.py DIR out.jpg cols f1 f2-f3/step ..."""
import sys, cv2, numpy as np
d, out, n = sys.argv[1], sys.argv[2], int(sys.argv[3]); F = []
for q in sys.argv[4:]: a, _, r = q.partition('-'); b, _, s = r.partition('/'); F += range(int(a), int(b or a) + 1, int(s or 1))
T = []
for f in F:
    x = next((y for y in (cv2.imread(f'{d}/{f:04d}.{e}') for e in ('jpg', 'png')) if y is not None), np.zeros((270, 480, 3), np.uint8)); x = cv2.resize(x, (480, 270), interpolation=3); cv2.putText(x, str(f), (8, 20), 0, .6, (0, 255, 255), 2); T.append(x)
T += [np.zeros_like(T[0])] * (-len(T) % n); cv2.imwrite(out, np.vstack([np.hstack(T[i:i + n]) for i in range(0, len(T), n)]), [1, 85])
