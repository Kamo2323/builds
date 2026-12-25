import sys; sys.path.insert(0,'src'); import post, numpy as np, concurrent.futures as cf; from pathlib import Path      # opens every frame in full, so a cut file cannot hide
def t(p):
    try: x=post.load(p); return p.stem, x.shape, bool(np.isfinite(x).all()), float(x.mean()), float(x[-40:].mean())
    except Exception as e: return p.stem, type(e).__name__, str(e)[:80], 0, 0
if __name__=='__main__':
    F=sorted(Path(sys.argv[1]).glob('f*.exr'))
    with cf.ThreadPoolExecutor(6) as ex: R=list(ex.map(t,F))
    bad=[r for r in R if r[1]!=(1080,1920,3) or not r[2] or r[4]<=1e-4]; print(len(R),'opened, bad:',bad[:20])
