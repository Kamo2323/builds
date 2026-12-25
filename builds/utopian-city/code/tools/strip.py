"""Grade chosen test frames into one sheet: python tools/strip.py in_dir out.jpg cols width frame frame ..."""
import sys; sys.path.insert(0, 'src'); import post, cv2, numpy as np
d, out, cols, w = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); F = [int(q) for a in sys.argv[5:] for q in (range(*[int(v) for v in a.split(':')]) if ':' in a else [a])]; im = []
for f in F:
    y = post.grade(post.load(f'{d}/f{f:04d}.exr'), f, post.EV)[:, :, ::-1].copy(); y = cv2.resize(y, (w, w * 9 // 16), interpolation=cv2.INTER_AREA); cv2.putText(y, f'{f / 30:.1f}s', (8, 20), 0, .55, (0, 0, 255), 2); im.append(y)
while len(im) % cols: im.append(im[-1] * 0)
cv2.imwrite(out, np.vstack([np.hstack(im[i:i + cols]) for i in range(0, len(im), cols)]), [1, 92])
