"""Bookcases, desks, tables and chairs. The books on the shelves belong to part_books.

Every timber is its own board: grain along its length at true size, round worn edges, its own tone.
build(g) hands the boards to g and remembers grain, wear and tone. objects(grey) writes them into UV maps.
The oak comes from CC0 museum photos, the carvings from our own height maps."""
from math import sin, cos, pi, tau
from pathlib import Path
import numpy as np
import kit
import layout as L

PALETTE = {
    'oak': ((0.058, 0.032, 0.017), 0.30, 0.40),
    'carved': ((0.058, 0.032, 0.017), 0.30, 0.42),
    'board': ((0.050, 0.027, 0.014), 0.33, 0.44),
    'back': ((0.032, 0.0175, 0.009), 0.33, 0.66),
    'top': ((0.060, 0.033, 0.0175), 0.33, 0.42),
    'label': ((0.30, 0.23, 0.15), 0.50, 0.55),
    'paper': ((0.62, 0.50, 0.36), 0.60, 0.80),
    'brass': ((0.42, 0.25, 0.095), 0.45, 0.34),
}
ASSETS = Path(__file__).resolve().parent/'assets_cases'
TILE = (2.048, .512)    # metres of oak in one texture
X, Y, Z = np.eye(3)
MADE = {}               # object name -> grain, wear and tone of every face corner, and which faces are smooth


def soften(corners, r, m=3):
    """Round the corners of a closed outline. A corner may bring its own radius.
    Returns points, outward normals, wear (1 on an outer edge) and dirt (1 in an inner corner)."""
    c = np.array([p[:2] for p in corners], float)
    own = [p[2] if len(p) > 2 else r for p in corners]
    if np.sum(c[:, 0]*np.roll(c[:, 1], -1)-np.roll(c[:, 0], -1)*c[:, 1]) < 0:
        c, own = c[::-1], own[::-1]
    P, N, W, D = [], [], [], []
    def put(p, d, w, dirt):
        P.append(p); N.append((d[1], -d[0])); W.append(w); D.append(dirt)
    n = len(c)
    for i in range(n):
        a, b = c[i]-c[i-1], c[(i+1) % n]-c[i]
        la, lb = np.hypot(*a), np.hypot(*b)
        a, b = a/la, b/lb
        turn = np.arctan2(a[0]*b[1]-a[1]*b[0], a@b)
        if abs(turn) < .30 or own[i] <= 0:
            d = (a+b)/np.hypot(*(a+b))
            put(c[i], d, .25*(turn > .01), .4*(turn < -.05))
            continue
        t = min(own[i]*np.tan(abs(turn)/2), .42*la, .42*lb)
        s = min(.0025, .3*t+.001)
        # One more point just inside each flat side keeps the smooth shading of the flat side flat.
        if m > 1 and la > 2*t+4*s: put(c[i]-a*(t+s), a, 0., 0.)
        for j in range(m+1):
            u = j/m
            d = a*(1-u)+b*u
            d = d/np.hypot(*d)
            e = 1-.65*abs(2*u-1)
            put(c[i]-a*t*(1-u)**2+b*t*u*u, d, e*(turn > 0), e*(turn < 0))
        if m > 1 and lb > 2*t+4*s: put(c[i]+b*(t+s), b, 0., 0.)
    return np.array(P), np.array(N), np.array(W), np.array(D)


def rect(a0, a1, b0, b1):
    return [(a0, b0), (a1, b0), (a1, b1), (a0, b1)]


class Shop:
    """The joiner's shop. Frames are (origin, right, up, out) in the space of one case or one chair."""
    def __init__(s, g, seed=4):
        s.g, s.rng, s.no, s.count = g, np.random.default_rng(seed), 0, 0
        s.level, s.tone = 1, 1.
        s.place()
        s.fresh()

    def fresh(s):
        s.no += 1
        s.count = 0
        s.name = 'Cases %03d' % s.no
        s.g.chunk(s.name)
        MADE[s.name] = []

    def place(s, origin=(0, 0, 0), axes=np.eye(3)):
        s.O, s.A = np.array(origin, float), np.array(axes, float)

    def emit(s, key, V, M, quads, uv, wear, caps=(), tone=None, smooth=True):
        """quads: (n,4) point numbers, uv and wear: (n,4,2). caps: (numbers, uv, wear) of one flat end each."""
        faces = len(quads)+len(caps)
        if s.count and s.count+faces > 26000:
            s.fresh()
        s.count += faces
        flip = np.linalg.det(np.array(M)@s.A) < 0
        W = s.O+V@s.A
        if flip:
            quads, uv, wear = quads[:, ::-1], uv[:, ::-1], wear[:, ::-1]
            caps = [(i[::-1], a[::-1], b[::-1]) for i, a, b in caps]
        if tone is None:
            tone = (float(s.rng.normal(0, .95)), float(s.rng.random()))
        corners = [uv.reshape(-1, 2)]+[a for _, a, _ in caps]
        worn = [wear.reshape(-1, 2)]+[b for _, _, b in caps]
        k = sum(map(len, corners))
        MADE[s.name].append((np.concatenate(corners).astype(np.float32), np.concatenate(worn).astype(np.float32),
                             np.tile(np.float32([.5+.25*tone[0]+(s.tone-1), tone[1]]), (k, 1)),
                             np.r_[np.full(len(quads), bool(smooth)), np.zeros(len(caps), bool)]))
        s.g.add(key, W.tolist(), quads.tolist()+[list(map(int, i)) for i, _, _ in caps])

    def wave(s, x, step):
        """Smooth random numbers from 0 to 1 along a board."""
        k = np.asarray(x)/step+s.rng.random()*50
        i = np.floor(k).astype(int)
        f = k-i
        v = s.rng.random(int(i.max()-i.min())+3)
        i = i-i.min()
        f = f*f*(3-2*f)
        return v[i]*(1-f)+v[i+1]*f

    def run(s, key, section, M, o, x0, x1, worn=1., wear=.0012, ends=.0008, mitre=(0, 0), cap=True,
            dirt=0., side_grain=False, dents=0., tone=None, seam=None, step=0., hands=None, sag=0.,
            lip=None, dusty=None, spots=None):
        """A board or moulding. M holds the directions of length, a and b. section is a softened outline in a, b.
        hands: weight of every outline point where hands rub it, in a few places along the board.
        spots: the places themselves (at, width, strength), when two boards share them.
        lip: weight of every outline point that sinks and wavers with the worn front edge.
        sag: the ends stand this much higher than the middle, against a. dusty: weight of points under dust."""
        P, N, W, D = section
        if seam is not None:
            # A joint between two planks is never rubbed. It holds dirt.
            k = np.exp(-(np.abs(P[:, 0]-seam)/.0035)**2)
            W, D = W*(1-.9*k), np.maximum(D, k)
        K = len(P)
        lv = s.level
        long = abs(x1-x0)
        n = 1 if lv <= 0 else max(1, min(int(long/(step or (.045 if lv > 1 else .16))), 90))
        x = np.linspace(x0, x1, n+1)
        hits = []
        if lv > 1 and dents:
            hits = s.rng.uniform(x0+.03, x1-.03, s.rng.poisson(dents*long))
            x = np.r_[x, [h+q for h in hits for q in (-.006, -.0025, 0, .003, .007)]]
        e = min(ends, long*.2)
        if lv > 0 and cap:
            x = np.r_[x, x0+e, x1-e]
        x = np.unique(np.round(x, 5))
        x = x[np.r_[True, np.diff(x) > .0004]]
        x[-1] = x1
        n = len(x)-1
        amount = .15+.85*(.6*s.wave(x, .31)+.4*s.wave(x, .06)) if lv > 0 else np.full(n+1, .5)
        inset = np.outer(amount, W)*wear*worn
        for h in hits:
            deep, wide, at = s.rng.uniform(.0008, .0026), s.rng.uniform(.002, .005), s.rng.integers(K)
            near = np.exp(-(np.hypot(*(P-P[np.argmax(W*s.rng.random(K))]).T)/.006)**2)
            inset += np.outer(np.exp(-((x-h)/wide)**2), near)*deep
        if lv > 0 and cap:
            inset[0] += e
            inset[-1] += e
        zone = np.zeros(n+1)
        if hands is not None and lv > 0:
            # Books leave the shelf at the same few places for centuries.
            if spots is None:
                spots = [(at, s.rng.uniform(.035, .13), s.rng.uniform(.35, 1.)) for at in s.rng.uniform(x0+.05, x1-.05, max(2, int(long*3.2)))]
            for at, wide, much in spots:
                zone += much*np.exp(-((x-at)/wide)**2)
            zone = np.clip(zone, 0, 1.15)*(.65+.5*s.wave(x, .03))
            inset += np.outer(zone, hands)*W*.0016
        a = P[None, :, 0]-N[None, :, 0]*inset
        b = P[None, :, 1]-N[None, :, 1]*inset
        t = ((x-x0)/long)[:, None]
        l = (x0-mitre[0]*a)*(1-t)+(x1+mitre[1]*a)*t
        if sag:
            a = a-sag*(1-np.abs(np.sin(pi*np.clip(t, 0, 1)))**.8)
        if lip is not None and lv > 0:
            dip = .0008+.0022*s.wave(x, .55)+.0012*s.wave(x, .13)+.0009*zone
            a = a+np.outer(dip, lip)
            b = b-np.outer(.0016*s.wave(x, .38)+.0011*s.wave(x, .09)+.0010*zone, lip)
        M = np.array(M, float)
        V = (np.array(o, float)+l[..., None]*M[0]+a[..., None]*M[1]+b[..., None]*M[2]).reshape(-1, 3)
        i, k = np.meshgrid(np.arange(n), np.arange(K), indexing='ij')
        j = (k+1) % K
        quads = np.stack([i*K+k, i*K+j, (i+1)*K+j, (i+1)*K+k], -1).reshape(-1, 4)
        arc = np.r_[0, np.cumsum(np.hypot(*(np.roll(P, -1, 0)-P).T))]
        # The dirtiest place of a board is where it meets its neighbour.
        joint = .80*np.exp(-np.minimum(x-x0, x1-x)/.011) if cap else np.zeros(n+1)
        worn_v = np.clip(np.outer(.35+.8*amount, W)*worn, 0, 1)
        if hands is not None:
            worn_v = np.clip(worn_v*(.30+.75*zone[:, None])+np.outer(zone, hands)*.80, 0, 1)
        if dusty is not None:
            # Below zero means dust instead of rubbed wood.
            worn_v = np.where(np.outer(np.ones(n+1), dusty) > .02, -np.outer(.55+.45*s.wave(x, .12), dusty), worn_v)
        dirt_v = np.clip(np.outer(np.full(n+1, .85), D)+dirt+joint[:, None], 0, 1)
        off, su, sv = s.rng.random(2)*TILE, *s.rng.choice((-1., 1.), 2)
        def corner(ii, kk, kv):
            if side_grain:
                return np.stack([arc[kv]*su, x[ii]*sv], -1)
            return np.stack([x[ii]*su, arc[kv]*sv], -1)
        uv = np.stack([corner(i, k, k), corner(i, j, k+1), corner(i+1, j, k+1), corner(i+1, k, k)], 2).reshape(-1, 4, 2)+off
        q = np.stack([worn_v, dirt_v], -1).reshape(-1, 2)
        caps = []
        if cap:
            flat = np.stack([P[:, 1], P[:, 0]], -1)+off if side_grain else np.stack([P[:, 1]*.05, P[:, 0]], -1)+off
            low = np.tile(np.float32([.0, .0 if side_grain else .42]), (K, 1))
            caps = [(np.arange(K)[::-1], flat[::-1], low), (n*K+np.arange(K), flat, low)]
        s.emit(key, V, M, quads, uv, q[quads], caps, tone)

    # Timbers in a frame that stands up like a wall: right, up, out.
    def rail(s, F, r0, r1, u0, u1, n0, n1, key='oak', r=.003, **k):
        o, R, U, N = F
        s.run(key, soften(rect(u0, u1, n0, n1), r, s.m), (R, U, N), o, r0, r1, **k)

    def stile(s, F, u0, u1, r0, r1, n0, n1, key='oak', r=.003, **k):
        o, R, U, N = F
        s.run(key, soften(rect(n0, n1, r0, r1), r, s.m), (U, N, R), o, u0, u1, **k)

    def plank(s, F, r0, r1, u0, u1, warp, shelves, heights):
        """An upright back board, seen from both sides. It cups and leans a little, and its lower edge over each
        shelf is dusty. The dust thins out within a hand's breadth."""
        o, R, U, N = F
        P, NN, W, D = soften(rect(-.010+min(warp, 0), .010+max(warp, 0), r0, r1), .0025, 1 if s.level < 0 else 2)
        # The two long edges stand at different depths, so each plank catches the light in its own way.
        P = P.copy()
        P[:, 0] = np.clip(P[:, 0], -.010, .010)+warp*((P[:, 1]-r0)/(r1-r0)-.5)*2
        K = len(P)
        u = np.unique(np.round(np.r_[u0, u1, [z+h for z in shelves for h in heights], [z-.03 for z in shelves]], 4))
        n = len(u)-1
        dust = np.zeros(n+1)
        for z in shelves:
            h = u-z
            dust = np.maximum(dust, np.where(h >= -.001, np.exp(-np.maximum(h, 0)/.075), 0))
        i, k = np.meshgrid(np.arange(n), np.arange(K), indexing='ij')
        j = (k+1) % K
        V = (np.array(o, float)+u[:, None, None]*U+P[None, :, :1]*N+P[None, :, 1:]*R).reshape(-1, 3)
        quads = np.stack([i*K+k, i*K+j, (i+1)*K+j, (i+1)*K+k], -1).reshape(-1, 4)
        arc = np.r_[0, np.cumsum(np.hypot(*(np.roll(P, -1, 0)-P).T))]
        off, f = s.rng.random(2)*TILE, float(s.rng.choice((-1., 1.)))
        c = lambda ii, kk: np.stack([u[ii], arc[kk]*f], -1)
        uv = np.stack([c(i, k), c(i, k+1), c(i+1, k+1), c(i+1, k)], 2).reshape(-1, 4, 2)+off
        joint = np.exp(-np.minimum(P[:, 1]-r0, r1-P[:, 1])/.004)
        q = np.stack([-np.outer(dust*.85, 1-joint), np.outer(np.full(n+1, .75), joint)+.10], -1).reshape(-1, 2)
        s.emit('back', V, (U, N, R), quads, uv, q[quads], tone=(float(s.rng.normal(0, 1.25)), float(s.rng.random())))

    @property
    def m(s):
        return (1, 1, 2, 3)[s.level+1]

    def sleeves(s, F, r0, r1, u0, u1, n0, n1, edge, spots, key='top', r=.003, **k):
        """A table board whose front edge is rubbed where people sat. edge: -1 when the front is at u0, 1 at u1."""
        o, R, U, N = F
        far = np.array((.006, .012, .026, .045, .070, .105, .150))
        far = far[(far > 2.4*r) & (far < u1-u0-.01)]
        top = [(u1-q, n1, 0) for q in far] if edge > 0 else [(u0+q, n1, 0) for q in far[::-1]]
        sec = soften([(u0, n0), (u1, n0), (u1, n1), *top, (u0, n1)], r, s.m)
        back = (u1-sec[0][:, 0]) if edge > 0 else sec[0][:, 0]-u0
        weight = np.exp(-(np.maximum(back, 0)/.085)**1.4)*(sec[0][:, 1] > (n0+n1)/2)
        s.run(key, sec, (R, U, N), o, r0, r1, hands=weight, spots=spots, **k)

    def around(s, F, r0, r1, u0, u1, outline, key='oak', r=.0015, **k):
        """A mitred moulding inside an opening. The outline runs from the frame inward (a) and outward (b)."""
        o, R, U, N = F
        o = np.array(o, float)
        sec = soften(outline, r, 1 if s.level < 2 else 2)
        for M, at, l in (((R, U, N), o+R*r0+U*u0, r1-r0), ((U, -R, N), o+R*r1+U*u0, u1-u0),
                         ((-R, -U, N), o+R*r1+U*u1, r1-r0), ((-U, R, N), o+R*r0+U*u1, u1-u0)):
            s.run(key, sec, M, at, 0, l, mitre=(-1, -1), cap=False, **k)

    def crown(s, cx, cy, a, b, outline, key='oak', r=.002, sides='NSEW', **k):
        """A mitred moulding round the outside of a case. The outline is (out, height)."""
        sec = soften(outline, r, 1 if s.level < 1 else 2)
        for name, out, half, off in (('N', Y, a, b), ('S', -Y, a, b), ('E', X, b, a), ('W', -X, b, a)):
            if name in sides:
                s.run(key, sec, (np.cross(out, Z), out, Z), np.array((cx, cy, 0.))+out*off, -half, half, mitre=(1, 1), cap=False, **k)

    def relief(s, F, r0, r1, u0, u1, H, step, key='carved', grain='r', n=0., tone=None):
        """A carved face. H holds height in mm, wear and dirt, one point per mm, first row on top.
        Fine carving keeps hard faces. Smooth shading over a grid of 2 mm rounds every cut, and then it looks like a cast."""
        o, R, U, N = F
        w, h = r1-r0, u1-u0
        if H is None or s.level < 0:
            c, d, H = 1, 1, np.zeros((2, 2, 3), np.float32)
        else:
            H = np.asarray(H, np.float32)
            c, d = max(2, int(w*1000/step[0])), max(2, int(h*1000/step[1]))
        hh, ww = H.shape[:2]
        # A narrower place takes the middle of a longer carving.
        span = min(ww-1, w*1000) if ww > 2 else 1
        tall = min(hh-1, h*1000) if hh > 2 else 1
        cu = (ww-1-span)/2+np.linspace(0, span, c+1)
        cv = (hh-1-tall)/2+np.linspace(tall, 0, d+1)
        q = 0.
        for du, dv in ((0, 0),) if min(step) < 1.6 or ww <= 2 else ((-.25, -.25), (.25, -.25), (-.25, .25), (.25, .25)):
            i = np.clip(np.rint(cv+dv*step[1]), 0, hh-1).astype(int)
            j = np.clip(np.rint(cu+du*step[0]), 0, ww-1).astype(int)
            q = q+H[np.ix_(i, j)]
        q = q/(1 if min(step) < 1.6 or ww <= 2 else 4)
        rr, uu = np.meshgrid(np.linspace(r0, r1, c+1), np.linspace(u0, u1, d+1))
        V = np.array(o, float)+rr[..., None]*R+uu[..., None]*U+(n+q[..., 0]*.001)[..., None]*N
        i, j = np.meshgrid(np.arange(d), np.arange(c), indexing='ij')
        k = c+1
        quads = np.stack([i*k+j, i*k+j+1, (i+1)*k+j+1, (i+1)*k+j], -1).reshape(-1, 4)
        grid = np.stack([rr, uu] if grain == 'r' else [uu, rr], -1).reshape(-1, 2)+s.rng.random(2)*TILE
        s.emit(key, V.reshape(-1, 3), (R, U, N), quads, grid[quads], q[..., 1:].reshape(-1, 2)[quads], tone=tone, smooth=key != 'carved' or max(step) > 4.)

    def turned(s, key, base, axis, profile, n=None, tone=None):
        """Wood from the lathe. profile: (height, radius) from bottom to top."""
        n = n or (8, 8, 12, 20)[s.level+1]
        p = np.array(profile, float)
        if s.level > 0:
            # Round the profile a little, as a gouge and three centuries of polish do.
            t = np.linspace(0, len(p)-1, (len(p)-1)*(3 if s.level > 1 else 2)+1)
            f = np.interp(t, np.arange(len(p)), p[:, 1])
            z = np.interp(t, np.arange(len(p)), p[:, 0])
            g = f.copy()
            g[1:-1] = .25*f[:-2]+.5*f[1:-1]+.25*f[2:]
            p = np.stack([z, g], -1)
        mean = np.convolve(np.pad(p[:, 1], 2, 'edge'), np.ones(5)/5, 'valid')
        high = np.clip((p[:, 1]-mean)/.003, -1, 1)
        w = np.array(axis, float)
        w /= np.linalg.norm(w)
        u = np.cross(w, Y if abs(w[1]) < .9 else X)
        u /= np.linalg.norm(u)
        v = np.cross(w, u)
        a = np.arange(n)*tau/n+(pi/n if n % 4 else 0)
        ring = np.cos(a)[:, None]*u+np.sin(a)[:, None]*v
        V = (np.array(base, float)+p[:, 0][:, None, None]*w+p[:, 1][:, None, None]*ring[None]).reshape(-1, 3)
        i, k = np.meshgrid(np.arange(len(p)-1), np.arange(n), indexing='ij')
        j = (k+1) % n
        quads = np.stack([i*n+k, i*n+j, (i+1)*n+j, (i+1)*n+k], -1).reshape(-1, 4)
        r = p[:, 1].mean()
        off = s.rng.random(2)*TILE
        c = lambda ii, kk: np.stack([p[ii, 0], kk*tau/n*r], -1)
        uv = np.stack([c(i, k), c(i, k+1), c(i+1, k+1), c(i+1, k)], 2).reshape(-1, 4, 2)+off
        q = np.repeat(np.stack([np.clip(high, 0, 1), np.clip(-high, 0, 1)], -1), n, 0)
        flat = np.zeros((n, 2))+off
        caps = [(np.arange(n)[::-1], flat, flat*0), ((len(p)-1)*n+np.arange(n), flat, flat*0)]
        s.emit(key, V, (u, v, w), quads, uv, q[quads], caps, tone)

    def peg(s, F, r, u, n):
        if s.level > 0:
            o, R, U, N = F
            t = s.rng.uniform(.0006, .0026)
            s.turned('oak', np.array(o)+R*(r+s.rng.uniform(-.002, .002))+U*(u+s.rng.uniform(-.002, .002))+N*(n-.004), N,
                     [(0, .0066), (.004+t*.6, .0064), (.004+t, .0050)], n=9 if s.level > 1 else 6, tone=(float(s.rng.choice((-1.9, -1.5, 1.6))), .3))


def carving(name, seen={}):
    """Our own carvings as height maps, cut stroke by stroke by prep/cases/make_cuts.py. They are missing when only the script is
    checked. Then the face stays flat."""
    if name not in seen:
        p = ASSETS/f'cut_{name}.npy'
        seen[name] = np.load(p).astype(np.float32) if p.exists() else None
    return seen[name]


def flutes(w, h, count=5, seen={}):
    """Stopped flutes on a pilaster, w and h in mm. The long edges fall away."""
    if (w, h) not in seen:
        y, x = np.mgrid[0:h+1, 0:w+1].astype(np.float32)
        pitch = (w-16)/count
        z = np.zeros_like(x)
        for i in range(count):
            c = 8+pitch*(i+.5)
            half = pitch*.36
            d = np.hypot(x-c, np.maximum(np.maximum(26-y, y-(h-26)), 0))
            z = np.maximum(z, np.sqrt(np.clip(1-(d/half)**2, 0, 1)))
        side = np.minimum(x, w-x)
        edge = np.clip(1-side/3.5, 0, 1)
        lip = np.clip(1-np.abs(z-.18)/.25, 0, 1)
        seen[w, h] = np.stack([-5.*z-5.*edge**2, np.clip(edge+.8*lip, 0, 1)*(z < .4), np.clip(z*1.1-.25, 0, 1)], -1)
    return seen[w, h]


# Outlines. Panel mouldings: a runs into the opening, b comes out of the frame.
SURROUND = [(0, -.020), (.021, -.020), (.021, -.013), (.0175, -.0115), (.0150, -.0070), (.0105, -.0035), (.0068, -.0030),
            (.0055, -.0050), (.0040, -.0025), (0, -.0015)]
FLATTER = [(0, -.016), (.014, -.016), (.014, -.011), (.009, -.005), (.004, -.003), (0, -.002)]
BED = [(-.02, 2.262), (.006, 2.262), (.006, 2.268), (.0105, 2.272), (.018, 2.279), (.0225, 2.288), (.0235, 2.294), (.030, 2.294), (.030, 2.301), (-.02, 2.301)]
CORONA = [(-.02, 2.329), (.030, 2.329), (.030, 2.334), (.078, 2.334), (.078, 2.366), (.0845, 2.366), (.0845, 2.373), (.087, 2.382),
          (.0945, 2.391), (.1035, 2.399), (.109, 2.409), (.110, 2.415), (.116, 2.415), (.116, 2.430), (-.02, 2.430)]
ARCHITRAVE = [(-.03, 2.146), (.008, 2.146), (.008, 2.155), (.0125, 2.158), (.0165, 2.165), (.0175, 2.172), (.0175, 2.177), (-.03, 2.177)]
PLINTH = [(-.03, 0.), (.046, 0.), (.046, .140), (.043, .149), (.036, .156), (.030, .165), (.027, .176), (.021, .184), (.014, .190), (-.03, .190)]


# What each aisle end carries: upper panel, lower panel, and what the years did to it. No two that the camera passes are alike.
ENDS = {(-1, 0): ('strap', 'lozenge', 'split knob'), (1, 0): ('linen', 'linen_low', 'list'), (-1, 1): ('scrolls', 'roundel', 'new knob'), (1, 1): ('arch', 'lozenge', 'split'),
        (-1, 2): ('linen', 'roundel', 'list'), (1, 2): ('strap', 'linen_low', 'broken'), (-1, 3): ('scrolls', 'linen_low', 'broken'), (1, 3): ('arch', 'roundel', 'split'),
        (-1, 4): ('strap', 'roundel', ''), (1, 4): ('linen', 'lozenge', 'list')}


def end_of(side, row):
    return ENDS.get((side, row)) or (('arch', 'linen', 'scrolls', 'strap')[(row+2*(side > 0)) % 4], ('roundel', 'lozenge', 'linen_low')[(row+(side > 0)) % 3], '')


def split(H, seed):
    """A panel that shrank in its frame and tore along the grain."""
    if H is None:
        return None
    H, g = np.array(H), np.random.default_rng(seed)
    h, w = H.shape[:2]
    y = np.arange(h)
    end = h*g.uniform(.55, .85)
    knots = np.arange(0, h+60, 60)
    line = w*g.uniform(.27, .36)+np.interp(y, knots, np.cumsum(g.normal(0, 3.2, len(knots))))
    wide = 2.6*np.clip((end-y)/end, 0, 1)**.5
    k = np.clip(1.6-np.abs(np.arange(w)[None]-line[:, None])/np.maximum(wide[:, None], .01), 0, 1)*(y < end)[:, None]
    H[..., 0] -= 7.*k
    H[..., 1] *= 1-k
    H[..., 2] = np.maximum(H[..., 2], k)
    # One side of the tear stands a little proud.
    H[..., 0] += 1.3*(np.arange(w)[None] > line[:, None])*np.exp(-np.abs(np.arange(w)[None]-line[:, None])/45)*(y < end)[:, None]
    return H


def shelf_list(s, F, u, n):
    """The list of the books on this case, in a thin oak frame on a nail."""
    o, R, U, N = F
    w, h = .125, .172
    q = np.array([(-w, -h), (w, -h), (w, h), (-w, h)])
    V = np.array(o, float)+q[:, :1]*R+(q[:, 1:]+u)*U+(n+.007)*N
    s.emit('paper', V, (R, U, N), np.array([[0, 1, 2, 3]]), ((q/(w, h)+1)/2)[None], np.zeros((1, 4, 2)), tone=(0., .5))
    s.rail(F, -w-.004, w+.004, u-h-.004, u+h+.004, n-.004, n+.005, r=.001)
    s.around(F, -w-.018, w+.018, u-h-.018, u+h+.018, [(0, n-.004), (.0225, n-.004), (.0225, n+.010), (.017, n+.013), (.013, n+.019), (.004, n+.020), (0, n+.016)], wear=.002, tone=(1.5, .7))
    s.turned('brass', np.array(o, float)+U*(u+h+.040)+N*(n-.006), N, [(0, .003), (.020, .003), (.021, .008), (.026, .007), (.029, .001)])
    for q in (-1, 1):
        a, b = np.array(o, float)+R*q*.075+U*(u+h+.014)+N*(n+.011), np.array(o, float)+U*(u+h+.043)+N*(n+.013)
        s.turned('brass', a, b-a, [(0, .0013), (float(np.linalg.norm(b-a)), .0013)], n=5)


def label(s, F, r, u, n, w, h, at, thick, key):
    """A small plate or card. at is its place on the sheet from make_labels.py, in pixels: left, top, width, height."""
    o, R, U, N = F
    q = np.array([(-1, -1), (1, -1), (1, 1), (-1, 1)])/2
    a = float(s.rng.normal(0, .012))
    turn = np.array(((cos(a), sin(a)), (-sin(a), cos(a))))
    V = np.array(o, float)+((q*(w, h))@turn)@np.array((R, U))+R*r+U*u+N*n
    x, y, dx, dy = at
    uv = np.stack([(x+(q[:, 0]+.5)*dx)/2048, 1-(y+(.5-q[:, 1])*dy)/1376], -1)
    s.emit('label', V, (R, U, N), np.array([[0, 1, 2, 3]]), uv[None], np.zeros((1, 4, 2)), tone=(0., .5))
    s.rail(F, r-w/2-.0006, r+w/2+.0006, u-h/2-.0006, u+h/2+.0006, n-thick, n-.0003, key=key, r=.0004)


def end_panel(s, x0, r, look, letter):
    """The carved end that faces the aisle."""
    F = (np.array((x0, 0, 0.)), -Y, Z, -X)
    w, c = r+.015, .247
    face = .030
    upper, lower, years = look
    rails = ((.190, .330), (.842, .990), (1.952, 2.150))
    for q in (-1, 1):
        a, b = sorted((q*c, q*w))
        s.stile(F, .188, 2.152, a, b, -.002, face, r=.0045, wear=.0022, dents=2.5)
    for u0, u1 in rails:
        s.rail(F, -c+s.rng.uniform(.0006, .0024), c-s.rng.uniform(.0006, .0024), u0, u1, -.002, face-s.rng.uniform(.0004, .0024), r=.002, dents=1.5)
        for q in (-1, 1):
            for u in (u0+.026, u1-.026):
                s.peg(F, q*(c+.026), u, face)
    fine = {2: (1.8, 1.8) if s.O[1] in L.ROWS[1:3] and s.A[0][0] > 0 else (2.5, 2.5), 1: (4., 4.), 0: (8., 8.)}.get(s.level, (9., 9.))
    for u0, u1, name in ((.330, .842, lower), (.990, 1.952, upper)):
        s.around(F, -c, c, u0, u1, [(a, b+face) for a, b in SURROUND], wear=.0008)
        H = carving(name)
        if 'split' in years and name == upper:
            H = split(H, len(name)+int(abs(s.O[1])*10))
        # A later joiner replaced a rotten panel. The new wood never caught up with the old.
        tone = (2.0, .1) if 'new' in years and name == lower else None
        s.relief(F, -c+.020, c-.020, u0+.020, u1-.020, H, fine, grain='u', n=.009, tone=tone)
    # The painted letter of the case, on the post that a visitor reaches first.
    label(s, F, (c+w)/2, 1.60, face+.0065, .074, .097, (letter % 8*256+3, letter//8*336+3, 250, 330), .008, 'board')
    if 'list' in years:
        shelf_list(s, F, 1.49, .021)
    bands = ((.889, .943, 'guilloche'), (2.012, 2.098, 'lunette'))
    if upper == 'linen':
        bands = ()          # The plain older pattern has plain rails.
    elif upper == 'strap':
        bands = ((.889, .943, 'guilloche'),)
    elif upper == 'scrolls':
        bands = ((.873, .958, 'lunette'), (2.028, 2.082, 'guilloche'))
    for u0, u1, name in bands:
        s.relief(F, -c+.004, c-.004, u0, u1, carving(name), fine, n=face-.0015)
        for a, b in ((u0-.012, u0), (u1, u1+.012)):
            s.rail(F, -c+.001, c-.001, a, b, face-.004, face+.008, r=.0055)
    s.rail(F, -c+.001, c-.001, .990-.016, .990-.001, face-.004, face+.011, r=.006)
    # The frieze runs round the corner under the cornice.
    s.rail(F, -r-.0130, r+.0130, 2.146, 2.420, -.004, .0135, r=.001)
    s.relief(F, -r+.0385, r-.0385, 2.1775, 2.2625, carving('vine'), fine, n=.0135)
    for q in (-1, 1):
        s.stile(F, 2.177, 2.263, *sorted((q*(r-.038), q*(r+.0215))), 0., .0225, r=.003)


def cresting(s, x0, r, years):
    """A low shaped board with two turned knobs on top of the aisle end."""
    half = [(.300, 0), (.300, .016), (.284, .030), (.262, .033), (.246, .026), (.234, .036), (.221, .062), (.196, .078), (.168, .073),
            (.150, .056), (.132, .054), (.122, .070), (.116, .098), (.098, .122), (.070, .131), (.046, .124), (.032, .134), (.022, .152)]
    other = half
    if 'broken' in years:
        # One scroll came off along the grain long ago.
        other = [(.226, 0), (.219, .012), (.203, .019), (.187, .034), (.165, .038), (.150, .051), (.137, .052)]+half[11:]
    outline = half+[(0, .160)]+[(-a, b) for a, b in other[::-1]]
    # Outline counterclockwise in (out of the wall, up): length runs through the thickness of the board.
    s.run('oak', soften(outline, .004, 1 if s.level < 2 else 2), (-X, -Y, Z), (x0+.012, 0, 2.428), 0, .026, side_grain=True, ends=.003, wear=.0015)
    for q in (-1, 1):
        if q < 0 and 'knob' in years:
            # The knob is lost. Its peg still stands there.
            s.turned('oak', (x0-.004, q*(r-.012), 2.428), Z, [(0, .030), (.012, .030), (.015, .024), (.016, .009), (.027, .008), (.029, .004)], tone=(1.2, .2))
            continue
        s.turned('oak', (x0-.004, q*(r-.012), 2.428), Z, [(0, .030), (.012, .030), (.016, .021), (.026, .017), (.036, .021), (.050, .030), (.066, .0335),
                 (.082, .030), (.094, .020), (.099, .012), (.106, .011), (.114, .008), (.119, .002)])


def desk_top(z=.8465, y=.189, k=-.131):
    """Frame of the sloping desk: right, up the slope, out of the wood. The books of part_books lie on it."""
    a = np.array((0, 1, k))/np.hypot(1, k)
    return a, np.cross(X, a), z, y


def front(s, x0, xc, x1, r, d, near, letter):
    """One long side of a case. d points at the reader."""
    out = Y*d
    F = (np.zeros(3), np.cross(Z, out), Z, out)
    sg = F[1][0]                        # right on the wall is +x or -x
    def span(a, b):
        return sorted((a*sg, b*sg))
    posts = (x0+.055, xc, x1-.055)
    for i, x in enumerate(posts):
        a, b = span(x-.050, x+.050)
        s.stile(F, .188, 2.150, a, b, .03, r+.017, r=.002, dirt=.12)
        a, b = span(x-.052, x+.052)
        fine = {2: (2., 14.), 1: (3., 24.), 0: (6.5, 60.)}.get(s.level, (50., 50.))
        s.relief(F, a, b, 1.004, 2.066, flutes(104, 1062), fine, key='oak', grain='u', n=r+.0245, tone=(float(s.rng.normal(-.35, .55)), float(s.rng.random())))
        s.stile(F, .872, 1.004, a-.002, b+.002, r-.01, r+.029, r=.0035, wear=.002, dents=3)
        s.stile(F, 2.066, 2.148, a-.002, b+.002, r-.01, r+.030, r=.003)
        for u, h, p in ((.996, .013, .034), (2.060, .010, .034), (2.074, .008, .032)):
            s.rail(F, a-.006, b+.006, u, u+h, r-.01, r+p, r=.0045, ends=.004)
    bays = ((x0+.107, xc-.052), (xc+.052, x1-.107))
    fine = {2: (3., 3.), 1: (6.5, 5.), 0: (12., 9.)}.get(s.level, (9., 9.))
    for i, (a, b) in enumerate(bays):
        a, b = span(a, b)
        for j, z in enumerate(L.LEVELS):
            hero = near and d < 0 and j == 1 and i == 1
            # The shelf and its lip. Its ends stand higher, because the middle has sunk under the books. The books
            # keep their height, so they still stand on the wood. The shelf of the floating book stays level.
            q = r+.018
            sec = soften([(-z+.034, r-.05), (-z+.027, r-.045), (-z+.027, .022), (-z, .022), (-z, r-.075), (-z, r-.030), (-z, r-.008), (-z, q, .0046),
                          (-z+.0135, q, .0016), (-z+.0155, q-.0022, .0008), (-z+.0175, q-.0002, .002), (-z+.030, q-.0005, .0042), (-z+.034, q-.006, .003)], .002, s.m)
            P = sec[0]
            front_ = np.clip((P[:, 1]-(r-.012))/.020, 0, 1)
            over = P[:, 0] < -z+.004
            under = np.clip((-z+.034-P[:, 0])/.016, 0, 1)
            s.run('oak', sec, (F[1], *lip_axes(F)), np.zeros(3), a+.0005, b-.0005, wear=.0026, dents=0. if hero else 9., step=.03 if s.level > 1 else 0.,
                  hands=front_*under, lip=front_*front_*(3-2*front_), sag=0. if hero or s.level < 0 else (s.rng.uniform(.003, .007), .005)[1],     # same sag as part_books.SAG. The draw stays, so nothing else shifts.
                 
                  dusty=np.where(over, np.clip((r+.002-P[:, 1])/.030, 0, .8), 0.), tone=(float(s.rng.normal(-1.1, .55)), float(s.rng.random())))
            if s.level > 0 and letter < 8:
                # A paper number in a thin brass holder. The one near the floating book sits further along.
                at = a+(b-a)*(.80 if i else .30) if sg > 0 else b-(b-a)*(.80 if i else .30)
                label(s, F, at+s.rng.uniform(-.03, .03), z-.0205, r+.0196, .036, .0165, (letter*256+2, 672+(2-j+3*i)*117+2, 252, 113), .012, 'brass')
        # Rail between the desk and the lowest shelf.
        s.rail(F, a, b, .866, .997, .20, r-.010, r=.002)
        # 1.5 mm steps, or the small flowers melt into round knobs.
        s.relief(F, a+.002, b-.002, .908, .962, carving('guilloche'), (1.5, 1.5) if s.level == 2 else fine, n=r-.0105)
        for u in (.896, .962):
            s.rail(F, a, b, u, u+.012, r-.014, r-.001, r=.0055)
        # Frame and panels under the desk.
        s.rail(F, a, b, .190, .272, r-.055, r-.016, r=.002, dents=1.5)
        s.rail(F, a, b, .690, .800, r-.055, r-.016, r=.002)
        n = 4
        w = (b-a)/n
        for t in range(n):
            if t:
                s.stile(F, .272, .690, a+w*t-.036, a+w*t+.036, r-.055, r-.016, r=.002)
            p, e = a+w*t+(.036 if t else 0), a+w*(t+1)-(.036 if t < n-1 else 0)
            s.around(F, p, e, .272, .690, [(q0, q1+r-.016) for q0, q1 in FLATTER])
            s.stile(F, .268, .694, p-.004, e+.004, r-.050, r-.030, key='board', r=.001)
    # Frieze above the books.
    s.rail(F, *span(x0-.012, x1+.012), 2.146, 2.420, r-.06, r+.0135, r=.002)
    for a, b in ((x0-.010, xc), (xc, x1+.010)):
        s.relief(F, *span(a+.0515, b-.0515), 2.1775, 2.2625, carving('vine'), fine, n=r+.0135)
    for x in (x0+.016, xc, x1-.016):
        s.stile(F, 2.177, 2.263, *span(x-.052 if x == xc else x-.030, x+.052 if x == xc else x+.036), r, r+.022, r=.003)
    if s.level >= 0:
        # Dentils, cut by hand, so their gaps differ.
        a, b = span(x0-.05, x1+.05)
        step = .038 if s.level > 0 else .076
        for t in np.arange(a+.02, b-.02, step):
            t += s.rng.uniform(-.0014, .0014)
            q = s.level
            s.level = min(q, 0)
            s.rail(F, t, t+step*.58, 2.301, 2.3295, r+.010, r+.040+s.rng.uniform(-.001, .001), r=.0015, tone=(.1, .5))
            s.level = q
    # The sloping desk: two planks, cleated ends, a lip that stops the book.
    a, up, z0, y0 = desk_top()
    G = (np.array((0, d*(r+y0-.012), z0)), F[1], np.array((0, -d*a[1], -a[2])), np.array((0, d*up[1], up[2])))
    lo, hi = span(x0+.078, x1-.078)
    gap = .0007
    s.rail(G, lo, hi, .004+gap, .200, -.033, 0., key='top', r=.0022, wear=.0012, dents=1., seam=.004+gap)
    # Readers sat at the same two or three places. Their sleeves rubbed the front edge pale there.
    spots = [(lo+(hi-lo)*(i+s.rng.uniform(.35, .65))/3, s.rng.uniform(.13, .26), s.rng.uniform(.55, 1.)) for i in range(3)]+[((lo+hi)/2, 3., .38)]
    s.sleeves(G, lo, hi, -.190, .004, -.033, -.0006, -1, spots, r=.0022, wear=.0012, dents=1.5, seam=.004)
    for p, e in ((x0+.021, x0+.0775), (x1-.0775, x1-.021)):
        s.stile(G, -.190, .199, *span(p, e), -.0335, .0004, r=.004, wear=.003, dents=8)
    lip = soften([(-.218, -.040), (-.186, -.040), (-.186, .0125, .006), (-.192, .0155, .006), (-.206, .0150, .007), (-.217, .006, .006), (-.2185, -.012, .003), (-.2145, -.017, .002), (-.219, -.024, .005)], .003, s.m)
    s.run('oak', lip, G[1:], G[0], *span(x0+.016, x1-.016), wear=.0032, worn=1.2, dents=6., ends=.004, spots=spots,
          hands=np.clip((lip[0][:, 1]+.012)/.024, 0, 1))
    # The apron runs over the brackets and stops at their outer cheeks.
    s.rail(F, *span(x0+.028, x1-.028), .672, .776, r+.330, r+.352, r=.003, dents=1.)
    # Shaped brackets carry the desk at each post.
    shape = [(r-.02, .800), (r-.02, .395), (r+.022, .395), (r+.040, .412), (r+.044, .440), (r+.040, .470), (r+.048, .508), (r+.074, .548),
             (r+.112, .580), (r+.160, .600), (r+.205, .608), (r+.230, .622), (r+.238, .645), (r+.262, .662), (r+.300, .668), (r+.328, .680), (r+.328, .765)]
    sec = soften(shape, .003, 1 if s.level < 2 else 2)
    for x in posts:
        s.run('oak', sec, bracket_axes(out), (x, 0, 0), -.024, .024, side_grain=True, ends=.003, wear=.002)


def lip_axes(F):
    """Length along the wall, a downward, b outward. Right-handed for a frame (right, up, out)."""
    return -F[2], F[3]


def bracket_axes(out):
    """Length across the bracket, a outward, b up."""
    return np.cross(out, Z), out, Z


def case(s, side, row, chairs):
    r = L.CASE_DEPTH/2
    x0, x1 = L.AISLE, L.HALF-.385
    xc = (x0+x1)/2
    y = L.ROWS[row]
    s.place((0, y, 0), (X*side, Y, Z))
    grey = s.g.grey
    s.tone = 1+float(s.rng.uniform(-.16, .16))
    # The camera looks straight at four aisle ends. Those get the finest carving.
    base = -1 if grey else 2 if (side, row) in ((-1, 0), (1, 0), (-1, 1), (1, 1), (1, 2)) else 1 if row <= 3 else 0
    s.level = base
    look = end_of(side, row)
    end_panel(s, x0, r, look, row*2+(side > 0))
    cresting(s, x0, r, look[2])
    s.level = -1 if grey else min(base, 1)
    wall = (np.array((x1, 0, 0.)), Y, Z, X)
    s.stile(wall, .188, 2.150, -r-.015, r+.015, -.03, .004, key='board')
    s.rail(wall, -r-.0130, r+.0130, 2.146, 2.420, -.004, .0135, key='board', r=.001)
    s.level = -1 if grey else base
    mid, a, b = (x0+x1)/2, (x1-x0)/2, r
    s.crown(mid, 0, a, b, PLINTH, wear=.0035, worn=1.1, dents=2.)
    s.level = -1 if grey else min(base, 1)
    for outline in (ARCHITRAVE, BED, CORONA):
        s.crown(mid, 0, a+.014, b+.0135, outline)
    top = (np.array((0, 0, 2.424)), X, Y, Z)
    s.rail(top, x0-.05, x1+.05, -r-.06, r+.06, -.02, 0., key='board', r=.001, dirt=.3)
    s.rail(top, x0+.01, x1-.01, -r+.03, r-.03, -.290, -.270, key='back', r=.001, dirt=.3)
    # The boards at the back of the shelves stand upright, with open joints.
    s.level = -1 if grey else 0
    back = (np.zeros(3), -X, Z, Y)
    at = -x1+.05
    heights = np.array([0., .02, .05, .10, .17, .26])
    while at < -x0-.06:
        wide = min(float(s.rng.uniform(.135, .265)), -x0-.05-at)
        gap, warp = float(s.rng.uniform(.0006, .0032)), float(s.rng.uniform(-.004, .004))
        s.plank(back, at+gap/2, at+wide-gap/2, .2, 2.14, warp, L.LEVELS, heights)
        at += wide
    for d in (-1, 1):
        near = side == 1 and (row, d) in ((1, 1), (2, -1))
        s.level = -1 if grey else 2 if near else 1 if row <= 3 else 0
        front(s, x0, xc, x1, r, d, near, row*2+(side > 0))


def seats(rng):
    """Where the chairs stand. The aisle and both sides of the action bay stay clear."""
    chairs = []
    for side in (-1, 1):
        for row, y in enumerate(L.ROWS):
            for direction in (-1, 1):
                x, offset = rng.uniform(2.4, 2.91), rng.uniform(1.038, 1.141)
                if (row, direction) in ((1, 1), (2, -1)) and side == 1:
                    if row == 1:
                        continue
                    x, offset = 2.673, .877
                if row == len(L.ROWS)-1 and direction == 1:
                    offset = .966
                if rng.random() < .78:
                    chairs.append((side*x, y+direction*offset, (0 if direction == 1 else pi)+rng.uniform(-.32, .32)))
                if rng.random() < .42 and not (row in (1, 2) and side == 1):
                    chairs.append((side*rng.uniform(4.09, 4.52), y+direction*offset,
                                   (0 if direction == 1 else pi)+rng.uniform(-.18, .18)))
    return chairs


LEG = [(0, .0155), (.010, .019), (.026, .0205), (.040, .016), (.048, .0125), (.054, .017), (.060, .017), (.066, .0125), (.090, .0155),
       (.120, .0205), (.146, .0205), (.158, .015), (.164, .012), (.170, .017), (.177, .017), (.184, .0135)]


def chair(s, x, y, a, level):
    """An oak chair with turned front legs. Its back points along local +Y."""
    s.level = level
    s.tone = 1+float(s.rng.uniform(-.08, .08))
    s.place((x, y, 0), ((cos(a), sin(a), 0), (-sin(a), cos(a), 0), Z))
    up = (np.zeros(3), X, Z, -Y)        # seen from the front
    for q in (-1, 1):
        cx = q*.180
        # Front leg: block, turning, block, foot.
        s.stile(up, .360, .430, cx-.021, cx+.021, .144, .186, r=.0025, wear=.002, dents=4)
        s.turned('oak', (cx, -.165, .176), Z, LEG)
        s.stile(up, .106, .178, cx-.021, cx+.021, .144, .186, r=.003, wear=.002, dents=4)
        s.turned('oak', (cx, -.165, .003), Z, [(0, .015), (.012, .0205), (.040, .0215), (.066, .017), (.076, .013), (.084, .0175), (.094, .0175), (.104, .014)])
        # Back post: straight to the seat, then it leans back.
        s.stile(up, .003, .452, cx-.020, cx+.020, -.187, -.147, r=.003, wear=.002, dents=3)
        lean = np.array((0, .118, 1.))/np.hypot(.118, 1.)
        post = (np.array((cx, .167, .450)), X, lean, np.cross(X, lean))
        s.stile(post, 0, .440, -.019, .019, -.019, .017, r=.004, wear=.0028, dents=5)
        s.turned('oak', np.array((cx, .167, .450))+lean*.440, lean, [(0, .013), (.005, .009), (.011, .015), (.020, .0185), (.029, .0165), (.036, .009), (.040, .002)])
        # Side stretchers and rails.
        side = (np.array((cx, 0, 0.)), -Y*q, Z, X*q)
        s.rail(side, -.150, .150, .118, .150, -.012, .011, r=.004, wear=.003, dents=5)
        s.rail(side, -.150, .150, .366, .430, -.013, .012, r=.002)
    for n0, n1, u0, u1, w in ((.153, .178, .124, .158, .0045), (.153, .177, .366, .430, .001), (-.176, -.154, .366, .430, .001), (-.176, -.156, .150, .180, .002)):
        s.rail(up, -.160, .160, u0, u1, n0, n1, r=.004, wear=w, dents=4)
    seat = (np.array((0, 0, .4605)), X, Y, Z)
    s.rail(seat, -.209, .209, -.2035, .000, -.022, 0., key='top', r=.007, wear=.0035, worn=1.2, dents=5, ends=.004, seam=0.)
    s.rail(seat, -.209, .209, .0006, .148, -.022, -.0004, key='top', r=.006, wear=.002, dents=2, ends=.004, seam=.0006)
    lean = np.array((0, .118, 1.))/np.hypot(.118, 1.)
    back = (np.array((0, .167, .450)), -X, lean, np.cross(-X, lean))
    crest = [(-.162, .335), (.162, .335), (.162, .392), (.140, .404), (.112, .402), (.090, .412), (.062, .430), (.030, .439), (0, .441),
             (-.030, .439), (-.062, .430), (-.090, .412), (-.112, .402), (-.140, .404), (-.162, .392)]
    s.run('oak', soften(crest, .004, s.m), (back[3], back[1], back[2]), back[0], -.012, .010, side_grain=True, ends=.004, wear=.0025)
    s.rail(back, -.162, .162, .096, .134, -.011, .011, r=.004, wear=.002, dents=3)
    for i in range(-2, 3):
        s.turned('oak', back[0]+back[1]*i*.058+back[2]*.130, back[2], [(0, .0068), (.018, .0075), (.024, .0105), (.030, .0075), (.070, .0095), (.105, .0105), (.140, .0090),
                 (.176, .0070), (.182, .0105), (.188, .0070), (.208, .0065)], n=(6, 6, 8, 12)[s.level+1])


TABLE_LEG = [(0, .022), (.012, .027), (.030, .029), (.046, .022), (.054, .018), (.062, .025), (.072, .025), (.080, .0185), (.120, .0225), (.180, .028), (.240, .0315),
             (.290, .031), (.325, .024), (.340, .0185), (.350, .026), (.360, .026), (.368, .019)]


def table(s, side, y, level):
    """The table in front of a side window. The lamp stands on it, so its top stays at 0.819 m."""
    s.level = level
    s.tone = 1+float(s.rng.uniform(-.06, .06))
    # Local X runs along the wall, local Y into the room.
    s.place((side*L.HALF, y, 0), (Y, -X*side, Z))
    top = (np.array((0, 0, .819)), X, Y, Z)
    for y0, y1, z in ((.119, .3995, -.0005), (.4005, .684, 0.)):
        if y1 < .5:
            s.rail(top, -.548, .548, y0, y1, -.031, z, key='top', r=.003, wear=.003, worn=1.1, dents=4., seam=y1)
        else:
            s.sleeves(top, -.548, .548, y0, y1, -.031, z, 1, [(-.22, .12, .7), (.20, .15, .8), (0., 2., .3)], r=.009, wear=.003, worn=1.1, dents=4., seam=y0)
    for q in (-1, 1):
        a, b = sorted((q*.5485, q*.604))
        s.stile(top, .118, .6845, a, b, -.0315, .0004, r=.007, wear=.004, dents=8.)
    F = (np.array((0, .630, 0.)), -X, Z, Y)
    B = (np.array((0, .160, 0.)), X, Z, -Y)
    for f in (F, B):
        for q in (-1, 1):
            s.stile(f, .640, .788, q*.500-.031, q*.500+.031, -.031, .031, r=.003, wear=.002)
            s.turned('oak', np.array(f[0])+f[1]*q*.500+Z*.274, Z, TABLE_LEG)
            s.stile(f, .142, .276, q*.500-.030, q*.500+.030, -.030, .030, r=.004, wear=.003, dents=5)
            s.turned('oak', np.array(f[0])+f[1]*q*.500+Z*.003, Z, [(0, .020), (.014, .029), (.050, .031), (.090, .026), (.104, .018), (.114, .024), (.128, .024), (.140, .018)])
        s.rail(f, -.469, .469, .160, .212, -.018, .016, r=.005, wear=.005, worn=1.1, dents=5.)
    s.rail(B, -.469, .469, .666, .786, -.014, .012, r=.002)
    # Front rail with one drawer, a lipped edge and a turned brass knob on each half.
    s.rail(F, -.469, .469, .764, .787, -.016, .017, r=.002)
    s.rail(F, -.469, .469, .660, .682, -.016, .017, r=.003, wear=.002)
    for q in (-1, 1):
        a, b = sorted((q*.402, q*.469))
        s.stile(F, .682, .764, a, b, -.016, .0165, r=.002)
        s.turned('brass', np.array(F[0])+F[1]*q*.217+Z*.722+Y*.014, Y, [(0, .0125), (.003, .0125), (.0045, .006), (.012, .0055), (.017, .010), (.023, .0135), (.029, .0125), (.034, .007), (.0355, .001)])
        side_rail = (np.array((q*.500, .395, 0.)), Y*q, Z, X*q)
        s.rail(side_rail, -.204, .204, .666, .786, -.016, .014, r=.002)
        s.rail(side_rail, -.205, .205, .160, .206, -.017, .015, r=.005, wear=.003, dents=3.)
    s.rail(F, -.4005, .4005, .6835, .7625, -.012, .0145, r=.0035, wear=.0015, dents=3.)


def build(g):
    MADE.clear()
    s = Shop(g)
    chairs = seats(np.random.default_rng(23778))
    for side in (-1, 1):
        for row in range(len(L.ROWS)):
            case(s, side, row, chairs)
    for side in (-1, 1):
        for i, y in enumerate(L.BAYS[1:]):
            level = -1 if g.grey else 2 if side == 1 and i == 1 else 1 if i < 3 else 0
            table(s, side, y, level)
            chairs.append((side*(L.HALF-1.024), y-.053, -side*pi/2+.088*sin(y)))
    for x, y, a in chairs:
        chair(s, x, y, a, -1 if g.grey else 2 if x > 0 and 6.8 < y < 10. else 1 if y < 14 else 0)
    s.place()


def objects(grey):
    """Runs in Blender after build. Gives every mesh its grain, wear and tone, and smooth round edges."""
    if grey:
        return
    import bpy
    for o in bpy.data.objects:
        name = o.name[7:]
        if name not in MADE:
            continue
        mesh, made = o.data, MADE[name]
        for i, label in enumerate(('UVMap', 'Wear', 'Tone')):
            values = np.concatenate([m[i] for m in made])
            assert len(values) == len(mesh.loops), (name, len(values), len(mesh.loops))
            data = mesh.uv_layers.new(name=label).data
            if hasattr(data, 'foreach_set'):
                data.foreach_set('uv', values.ravel())
            else:
                data[0].uv = values[0]
        smooth = np.concatenate([m[3] for m in made])
        assert len(smooth) == len(mesh.polygons), name
        mesh.polygons.foreach_set('use_smooth', smooth.tolist())
        mesh.update()


def finish(key, grey):
    if grey:
        return kit.simple(key, PALETTE[key], grey)
    return brass() if key == 'brass' else paper(key) if key in ('paper', 'label') else oak(key)


# Darkest and lightest board of each material, as a factor on the photo.
BOARDS = {'oak': (.38, 1.20), 'carved': (.38, 1.14), 'board': (.30, .86), 'back': (.18, .54), 'top': (.36, .92)}


def oak(key):
    """Waxed oak, three hundred years old. The photo gives grain, pores and stains. Wear, dirt and dust come from the shape.
    Wear and dirt multiply the photo, so the grain stays visible under both."""
    from shade import Shade
    rgb, _, rough = PALETTE[key]
    s = Shade('Hall | old '+key)
    s.mat.diffuse_color = (*rgb, 1)
    def layer(name):
        n = s.node('SeparateXYZ')
        s.plug(n, 0, s.node('Attribute', attribute_name=name).outputs['Vector'])
        return n.outputs[0], n.outputs[1]
    geo = s.node('NewGeometry')
    p = geo.outputs['Position']
    uv = s.node('Attribute', attribute_name='UVMap').outputs['Vector']
    rubbed, dirt = layer('Wear')
    tone, hue = layer('Tone')
    wear = s.op('MAXIMUM', rubbed, 0.)
    dusty = s.op('MAXIMUM', s.mul(rubbed, -1.), 0.)
    file = 'rail'     # The rays in the photo of the board read as carved squiggles in low sun, so the back boards use the straight grain too. oak_calm is the same photo with softer light flecks, made by prep/cases/calm_oak.py
    at = s.stretch(uv, (1/TILE[0], 1/TILE[1], 1.))
    colour = s.photo(ASSETS/f'oak_calm.jpg', at, True)
    pores = s.photo(ASSETS/f'oak_{file}_height.jpg', at)
    # Each board has its own tone, redder or greyer than the next one.
    # Boards behind the books never saw a cloth or much light. They are darker than the rails.
    # The numbers bring the mean of every material to a measured table of real reflectances.
    # In the sun a lighter oak turns the same peach as leather and paper.
    colour = s.tone(colour, s.smooth(tone, -.15, 1.15, *BOARDS[key]))
    colour = s.mix(colour, (1.10, .96, .84, 1.), s.mul(hue, .75), 'MULTIPLY')
    colour = s.mix(colour, (.70, .78, .86, 1.), s.smooth(hue, .0, .45, .85, 0.), 'MULTIPLY')
    # Growth rings as broad bands, or the grain is gone when the case is more than two metres away.
    colour = s.tone(colour, s.smooth(s.noise(s.stretch(uv, (.55, 34., 1.)), 1., 5., .62), .32, .68, .68, 1.46))
    colour = s.tone(colour, s.smooth(s.noise(s.stretch(uv, (2.2, 170., 1.)), 1., 4., .6, .5), .36, .60, .60, 1.16))
    # Long thin cracks where the wood dried.
    grain = s.op('ABSOLUTE', s.line(s.noise(s.stretch(uv, (.7, 26., 1.)), 1., 3., .5), 1., -.5))
    crack = s.mul(s.smooth(grain, .003, .011, 1., 0.), s.smooth(s.noise(s.stretch(uv, (1.1, 7., 1.)), 1., 2., .5), .55, .62))
    colour = s.tone(colour, s.line(crack, -.80, 1.))
    colour = s.tone(colour, s.smooth(s.noise(p, 1.6, 4., .6), .28, .72, .78, 1.22))
    if key in ('oak', 'carved', 'top'):
        # Red: scratches. Green: ink and cup rings. Blue: where the wax went dull. make_marks.py draws them.
        marks = s.node('SeparateXYZ')
        s.plug(marks, 0, s.photo(ASSETS/'desk_marks.png', s.stretch(uv, (1/4.2, 1/.9, 1.))))
        scratch, ink, dull = marks.outputs
        if key == 'top':
            colour = s.mix(colour, (1.25, 1.28, 1.32, 1.), s.mul(dull, .75), 'MULTIPLY')
    # High places are rubbed to a lighter wood. The grain stays.
    rub = s.mul(wear, s.smooth(s.noise(p, 38., 5., .66), .30, .62, .25, 1.))
    # Hands and furniture touch some places all the time and others never.
    rub = s.mul(rub, s.smooth(s.noise(p, 2.7, 3., .6), .38, .60, .12, 1.))
    colour = s.mix(colour, (1.60, 1.65, 1.70, 1.), s.mul(rub, .85), 'MULTIPLY')
    if key in ('oak', 'carved'):
        colour = s.mix(colour, (.092, .054, .031, 1.), s.mul(scratch, .55))
        # Everyone who turns into a bay takes hold of the corner. Skin and wax made it dark and smooth there.
        place = s.node('SeparateXYZ')
        s.plug(place, 0, p)
        height = place.outputs[2]
        held = s.mul(s.smooth(s.op('ABSOLUTE', place.outputs[0]), 1.68, 1.98, 1., 0.), s.mul(s.smooth(height, .70, 1.10), s.smooth(height, 1.40, 1.95, 1., 0.)))
        held = s.mul(held, s.smooth(s.noise(p, 6.5, 4., .6), .34, .60))
        colour = s.mix(colour, (.54, .48, .43, 1.), s.mul(held, .80), 'MULTIPLY')
        # Shoes and brooms knocked the wax off the plinth.
        kicked = s.mul(s.smooth(height, .13, .24, 1., 0.), s.smooth(s.noise(s.stretch(p, (5., 5., 48.)), 1., 5., .7), .53, .66))
        colour = s.mix(colour, (.084, .052, .031, 1.), s.mul(kicked, .72))
        colour = s.tone(colour, s.smooth(height, .0, .10, .45, 1.))
    if key == 'top':
        colour = s.mix(colour, (.100, .061, .036, 1.), s.mul(scratch, .80))
        colour = s.mix(colour, (.006, .006, .010, 1.), s.mul(ink, .88))
    # Old wax and soot in the low places.
    soot = s.op('MULTIPLY', dirt, s.line(s.noise(p, 55., 4., .62), 1.1, .35), True)
    # On the boards behind the books the edge of the soot showed as black squiggles, so there it is weaker.
    colour = s.mix(colour, (.17, .185, .205, 1.), s.mul(soot, .38 if key == 'back' else .6 if key == 'board' else .92), 'MULTIPLY')
    near = s.node('AmbientOcclusion', samples=3, only_local=False)
    s.plug(near, 'Distance', .028)
    colour = s.tone(colour, s.smooth(near.outputs['AO'], .20, .80, .34, 1.))
    # Dust on everything that faces up above the height of a hand, and where the boards say so.
    up, high = s.node('SeparateXYZ'), s.node('SeparateXYZ')
    s.plug(up, 0, geo.outputs['Normal'])
    s.plug(high, 0, p)
    dust = s.mul(s.smooth(up.outputs[2], .55, .97), s.smooth(high.outputs[2], 1.95, 2.25, .05, .62))
    dust = s.op('MAXIMUM', dust, s.mul(dusty, .60))
    dust = s.mul(dust, s.smooth(s.noise(p, 13., 5., .66), .28, .68, .30, 1.))
    colour = s.mix(colour, (.026, .020, .014, 1.) if key == 'back' else (.072, .058, .043, 1.), dust)
    # Wax is patchy: smooth where hands rub, dull in dirt, dust and open pores.
    patchy = s.add(s.line(s.noise(p, 5.5, 4., .62), .50, -.25), s.line(s.noise(p, 31., 4., .6), .26, -.13))
    gloss = s.add(s.add(rough+.04, patchy), s.line(pores, -.20, .10))
    gloss = s.add(gloss, s.add(s.mul(rub, -.03), s.mul(soot, .22)))
    gloss = s.op('MAXIMUM', s.op('MINIMUM', s.add(gloss, s.add(s.mul(dust, .65), s.add(s.mul(held, -.07), s.mul(kicked, .20))) if key in ('oak', 'carved') else s.line(dull, .30, -.12) if key == 'top' else .34), .94), {'oak': .56, 'carved': .46}.get(key, .33))
    # The plane left shallow hollows along the grain. They make a reflection on the board wobble.
    planed = s.noise(s.stretch(uv, (2.4, 30., 1.)), 1., 2., .5)
    normal = s.bump(planed, .0007, .8)
    if key != 'carved':
        # In low sun these soft lumps turn cut wood into plaster. The carving has real tool marks instead.
        normal = s.bump(s.noise(p, 70., 3., .55), .00035, .6, normal)
    # The light flecks of quartered oak lie flush with the board. Only the open pores of the rails are deep.
    normal = s.bump(pores, .00005 if key in ('back', 'board') else .00022, 1., normal)
    if key in ('oak', 'carved', 'top'):
        normal = s.bump(scratch, -.0003, 1., normal)
    # The sun stands 16 degrees high behind the walker, so an upright board mirrors it straight into the lens. That made
    # up most of the light on the posts and lips, and no colour of wood helped. Old wax on upright wood is dull. The desks and the
    # high parts of the carving, which hands polish, keep their shine.
    shine = {'back': .10, 'board': .14, 'top': .36, 'oak': .07}.get(key) or s.add(.11, s.mul(rub, .22))
    if key == 'top':
        # At 6.5 s the near left desk and its chair stand between the eye and a bright window. The wax mirrored it so strongly
        # that the wood looked like white marble. These two are duller. They are only in the picture from frame 188 to 207.
        spot = s.node('SeparateXYZ')
        s.plug(spot, 0, p)
        here = s.mul(s.mul(s.smooth(spot.outputs[0], -5.26, -5.24), s.smooth(spot.outputs[0], -1.50, -1.45, 1., 0.)), s.mul(s.smooth(spot.outputs[1], 3.60, 3.62), s.smooth(spot.outputs[1], 4.95, 4.97, 1., 0.)))
        gloss, shine = s.add(gloss, s.mul(here, .17)), s.line(here, -.35, .36)
    return s.surface(s.principled(colour, gloss, normal, Specular_IOR_Level=shine))


def brass():
    """Old brass that is only bright where fingers touch it."""
    from shade import Shade
    rgb, _, rough = PALETTE['brass']
    s = Shade('Hall | old brass')
    s.mat.diffuse_color = (*rgb, 1)
    p = s.node('NewGeometry').outputs['Position']
    spots = s.smooth(s.noise(p, 90., 5., .65), .40, .66)
    colour = s.mix((*rgb, 1.), (.115, .062, .024, 1.), s.mul(spots, .75))
    return s.surface(s.principled(colour, s.line(spots, .26, rough-.06), Metallic=.92))


def paper(key):
    """The shelf list, and the sheet of case letters and shelf numbers. make_marks.py and make_labels.py draw them."""
    from shade import Shade
    s = Shade('Hall | old '+key)
    s.mat.diffuse_color = (*PALETTE[key][0], 1)
    colour = s.photo(ASSETS/('shelf_list.jpg' if key == 'paper' else 'labels.png'), s.node('Attribute', attribute_name='UVMap').outputs['Vector'], True)
    return s.surface(s.principled(colour, .82 if key == 'paper' else .55))
