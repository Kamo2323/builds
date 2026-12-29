"""Takes the regularity out of a drawn carving before make_cuts.py cuts it."""
import numpy as np
def by_hand(H, name):
    """No two turns are cut alike: the line wanders a little, some turns are shallower,
    the gouge leaves small flats, and here and there an edge is worn or knocked off."""
    H = np.asarray(H, np.float32)
    h, w = H.shape[:2]
    g = np.random.default_rng(sum(map(ord, name)))
    def soft(step, rows=1):
        a = g.normal(0, 1, (rows+3, w//step+4))
        y, x = np.meshgrid(np.linspace(.5, rows+1.5, h) if rows > 1 else np.full(h, 1.), np.linspace(1, a.shape[1]-2.01, w), indexing='ij')
        i, j = y.astype(int), x.astype(int)
        u, v = [t*t*(3-2*t) for t in (y-i, x-j)]
        return (a[i, j]*(1-u)*(1-v)+a[i, j+1]*(1-u)*v+a[i+1, j]*u*(1-v)+a[i+1, j+1]*u*v).astype(np.float32)
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    inside = np.clip(np.minimum(y, h-1-y)/6, 0, 1)
    x1 = np.clip(x+(1.5*soft(38)+.8*soft(13, 3))*inside, 0, w-1.01)
    y1 = np.clip(y+(1.0*soft(31)+.6*soft(11, 3))*inside, 0, h-1.01)
    i, j = y1.astype(int), x1.astype(int)
    u, v = (y1-i)[..., None], (x1-j)[..., None]
    Q = H[i, j]*(1-u)*(1-v)+H[i, j+1]*(1-u)*v+H[i+1, j]*u*(1-v)+H[i+1, j+1]*u*v
    base = np.median(Q[..., 0])
    Q[..., 0] = base+(Q[..., 0]-base)*(1+.13*soft(34)+.07*soft(9, 4))+.13*soft(6, 8)*inside
    for _ in range(w//170):
        cx, cy, r = g.uniform(0, w), g.uniform(.2, .8)*h, g.uniform(2.5, 6.5)
        hit = np.clip(1-((x-cx)**2/(r*g.uniform(1., 2.2))**2+(y-cy)**2/r**2), 0, 1)**.7
        cut = np.minimum(Q[..., 0], np.quantile(Q[..., 0], .55))
        Q[..., 0] += (cut-Q[..., 0])*hit
        Q[..., 1] = np.maximum(Q[..., 1], .6*hit)
    return Q
