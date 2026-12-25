"""Before and after of every key frame at full quality, side by side with labels: python tools/pairs.py BEFORE_DIR AFTER_DIR OUT_DIR [WIDTH]"""
import sys, cv2, numpy as np; from pathlib import Path; a, b, o = map(Path, sys.argv[1:4]); W = int(sys.argv[4]) if len(sys.argv) > 4 else 1600; o.mkdir(parents=True, exist_ok=True)
def pic(p, t):
    i = cv2.resize(cv2.imread(str(p)), (W, W * 9 // 16), interpolation=cv2.INTER_AREA); x = i[:64, :210].astype(float); i[:64, :210] = x * .45; cv2.putText(i, t, (18, 44), 0, 1.3, (255, 255, 255), 3, cv2.LINE_AA); return i
for p in sorted(b.glob('f*.png')):
    q = a / p.name
    if not q.exists(): print('no before picture for', p.name); continue
    n = int(p.stem[1:]); cv2.imwrite(str(o / f'{n:04d}_second_{n / 30:04.1f}.jpg'), np.hstack([pic(q, 'before'), np.full((W * 9 // 16, 8, 3), 255, np.uint8), pic(p, 'after')]), [cv2.IMWRITE_JPEG_QUALITY, 92]); print(n)
