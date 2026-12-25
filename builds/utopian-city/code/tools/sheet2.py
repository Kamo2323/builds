"""Contact sheet of finished pictures: python tools/sheet2.py dir out.jpg cols width frame frame ... or a:b:step"""
import sys, cv2, numpy as np
d, out, cols, w = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); F = [int(q) for a in sys.argv[5:] for q in (range(*[int(v) for v in a.split(':')]) if ':' in a else [a])]; im = []
for f in F:
    y = cv2.imread(f'{d}/f{f:04d}.jpg'); y = np.zeros((w * 9 // 16, w, 3), np.uint8) if y is None else cv2.resize(y, (w, w * 9 // 16), interpolation=cv2.INTER_AREA); cv2.putText(y, f'{f / 30:.1f}s', (8, 20), 0, .55, (0, 0, 255), 2); im.append(y)
while len(im) % cols: im.append(im[-1] * 0)
cv2.imwrite(out, np.vstack([np.hstack(im[i:i + cols]) for i in range(0, len(im), cols)]), [1, 90])
