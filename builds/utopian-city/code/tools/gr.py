"""Grade any test frames in one folder: python tools/gr.py DIR OUT.jpg COLS WIDTH   Names end in fNNNN.exr, the number picks the exposure."""
import sys, glob, re; sys.path.insert(0, 'src'); import post, cv2, numpy as np; from pathlib import Path; from concurrent.futures import ThreadPoolExecutor
F = sorted(glob.glob(sys.argv[1] + '/*.exr')); c, w = int(sys.argv[3]), int(sys.argv[4])
def one(p):
    f = int(re.findall(r'f(\d{4})', Path(p).stem)[-1]); y = post.grade(post.load(p), f, post.EV)[:, :, ::-1]; cv2.imwrite(p[:-4] + '.png', y); y = cv2.resize(y, (w, w * 9 // 16), interpolation=cv2.INTER_AREA); cv2.putText(y, Path(p).stem.replace('_f0500', ''), (8, 22), 0, .6, (40, 40, 255), 2); return y
with ThreadPoolExecutor(5) as ex: Y = list(ex.map(one, F))
while len(Y) % c: Y.append(np.zeros_like(Y[0]))
cv2.imwrite(sys.argv[2], np.vstack([np.hstack(Y[i:i + c]) for i in range(0, len(Y), c)]), [cv2.IMWRITE_JPEG_QUALITY, 90])
