"""Grades finished frames on several cores while the render runs.  python tools/gradeall.py DIR [CORES=6] [COUNT=1080]   Stops when COUNT frames are graded. It repeats a frame when its EXR is newer."""
import os, sys, time
from pathlib import Path; from multiprocessing import Pool
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT / 'src'))
def f(p):
    import cv2; cv2.setNumThreads(1); import post
    o = p.parent / 'png' / (p.stem + '.png'); t = o.with_name('_' + o.name)
    try: post.one(p, t); os.replace(t, o); return p.stem
    except Exception as e: return f'{p.stem} FAILED {e}'
if __name__ == '__main__':
    d = Path(sys.argv[1]); n = int(sys.argv[2]) if len(sys.argv) > 2 else 6; N = int(sys.argv[3]) if len(sys.argv) > 3 else 1080; (d / 'png').mkdir(parents=True, exist_ok=True)
    with Pool(n) as P:
        while True:
            t = time.time(); E = sorted(q for q in d.glob('*.exr') if q.stem.isdigit() and time.time() - q.stat().st_ctime > 4); L = [q for q in E if not (o := d / 'png' / (q.stem + '.png')).exists() or o.stat().st_mtime < q.stat().st_mtime]
            for r in P.imap_unordered(f, L[:120]):
                if 'FAILED' in r: print(r, flush=True)
            k = sum(1 for q in E if (d / 'png' / (q.stem + '.png')).exists()); print(time.strftime('%H:%M:%S'), 'graded', k, f'{(time.time() - t) / max(len(L[:120]), 1):.2f} s each', flush=True)
            if k >= N: break
            if not L: time.sleep(6)
