"""python render.py workers ss [first last]. Renders every frame once, in both palettes."""
import sys, os, time
from multiprocessing import Pool
OUT, SSF = os.environ['OUT'], float(sys.argv[2]) if len(sys.argv) > 2 else 1.25
def job(n):
    import film; from cast import COLOR, MONO
    f = film.draw(n, SSF)
    for v, p in (('color', COLOR), ('bw', MONO)):
        im = f.render(p); im = im if SSF > .9 else im.resize((640, 360)); im.save(f'{OUT}/{v}/{n:04d}.jpg', quality=96, subsampling=0)
    return n
if __name__ == '__main__':
    import film; t0 = time.time(); [os.makedirs(f'{OUT}/{v}', exist_ok=True) for v in ('color', 'bw')]; a, b = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (0, film.NF)
    with Pool(int(sys.argv[1]), maxtasksperchild=60) as p:
        for k, _ in enumerate(p.imap(job, range(a, b), chunksize=4)): k % 100 or print(k, round(time.time()-t0), 's', flush=True)
    print(b-a, 'frames in', round(time.time()-t0), 's')
