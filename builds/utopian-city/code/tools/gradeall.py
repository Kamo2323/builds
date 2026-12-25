"""Grade every new raw frame of a folder at full size: python tools/gradeall.py EXR_DIR PNG_DIR"""
import sys; sys.path.insert(0, 'src'); import post, cv2; from pathlib import Path; a, b = map(Path, sys.argv[1:3]); b.mkdir(parents=True, exist_ok=True)
for p in sorted(a.glob('f*.exr')):
    q = b / (p.stem + '.png')
    if q.exists() and q.stat().st_mtime > p.stat().st_mtime: continue
    cv2.imwrite(str(q), post.grade(post.load(p), int(p.stem[1:]), post.EV)[:, :, ::-1]); print(q.name)
