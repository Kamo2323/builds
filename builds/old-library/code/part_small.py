"""Desk lamps, baskets, paintings, papers and the book someone left open.

build(g) returns the places of the lit bulbs. The grey preview gets a few plain boxes.
The film gets real meshes from objects(grey): woven rods, scanned gilt frames, turned brass.
Photos, scans and museum pictures are CC0 or public domain."""
from math import cos, sin, pi, tau, radians
from pathlib import Path
import numpy as np
import kit
import layout as L

PALETTE = {
    'brass': ((0.40, 0.235, 0.085), 0.45, 0.30),
    'bronze': ((0.085, 0.046, 0.022), 0.25, 0.30),
    'ebon': ((0.040, 0.022, 0.013), 0.25, 0.42),
    'gilt': ((0.42, 0.235, 0.080), 0.55, 0.42),
    'gilt1': ((0.42, 0.235, 0.080), 0.55, 0.42),
    'gilt2': ((0.42, 0.235, 0.080), 0.55, 0.42),
    'umber': ((0.123, 0.071, 0.036), 0.26, 0.71),
    'enamel': ((0.012, 0.062, 0.040), 0.35, 0.17),
    'white': ((0.62, 0.58, 0.48), 0.65, 0.25),
    'bulb': ((1.0, 0.57, 0.25), 0.84, 0.41),
    'cream': ((0.67, 0.5, 0.274), 0.65, 0.71),
    'cable': ((0.075, 0.043, 0.024), 0.2, 0.90),
    'black': ((0.012, 0.010, 0.009), 0.1, 0.32),
    'calf': ((0.150, 0.066, 0.030), 0.30, 0.46),
    'dark': ((0.055, 0.027, 0.016), 0.28, 0.46),
    'vellum': ((0.50, 0.385, 0.235), 0.58, 0.60),
    'edges': ((0.66, 0.52, 0.34), 0.5, 0.88),
    'title': ((0.135, 0.020, 0.013), 0.3, 0.42),
    'sheet': ((0.60, 0.50, 0.35), 0.6, 0.85),
    'leaf_left': ((0.55, 0.45, 0.30), 0.6, 0.85),
    'leaf_right': ((0.55, 0.45, 0.30), 0.6, 0.85),
    'leaf_next': ((0.55, 0.45, 0.30), 0.6, 0.85),
    'ribbon': ((0.17, 0.020, 0.016), 0.3, 0.55),
    'glasses': ((0.10, 0.09, 0.08), 0.3, 0.35),
    'lens': ((0.9, 0.9, 0.9), 0.6, 0.05),
    'wicker': ((0.20, 0.115, 0.055), 0.40, 0.55),
}
# The picture on each pier and its width divided by its height.
ART = {121946: .7988, 99429: .8023, 137195: .7465, 136680: .7767, 145450: .8663, 307326: .7566, 143206: .7767, 99443: .7907, 152263: .7419,
       302209: .8005, 160885: .7453, 136509: .8326, 142311: .648, 124092: .8279, 145999: .6574, 127573: .8166}
for _i in ART:
    PALETTE[f'art{_i}'] = ((0.10, 0.07, 0.04), 0.26, 0.40)
# Test pictures. frame gives the place on the walk. Only direction, lens and focus may change.
# With lens=50 a picture 960 wide has the same detail as the film.
ASSETS = Path(__file__).resolve().parent/'assets_small'
SHARED = Path(__file__).resolve().parent/'assets'
FACE = .073             # the plaster stands this far inside the wall line, see part_floor
TOP = .8192             # table top
HERO = (1, 2)           # the table at the end of the walk
OFF = (-1, 3)           # this lamp stays off
# Baskets: side, row, which side of the case, shift, height, foot and rim radius, uprights, tone, what is inside.
BASKETS = (
    (-1, 1, -1, (.00, .02), .335, .108, .158, 25, .42, 'waste'),       # stands in the lower left corner of frame 165
    (-1, 2, -1, (.05, -.05), .470, .118, .142, 23, .80, 'maps'),
    (-1, 4, 1, (.02, .06), .260, .150, .186, 29, .18, ''),
    (1, 3, -1, (-.02, .03), .350, .112, .150, 25, .66, 'waste'),
    (1, 5, -1, (.06, -.04), .300, .125, .172, 27, .30, ''),
)


# ---- Meshes ----
class Heap:
    """Collects vertices, faces, UV and two tone values per object and material."""
    def __init__(self):
        self.d = {}

    def add(self, label, key, V, F, UV=None, tone=None, smooth=True, at=None):
        V = np.asarray(V, float).reshape(-1, 3)
        if at is not None:
            V = at(V)
        F = np.asarray(F, int)
        UV = V[:, :2] if UV is None else np.asarray(UV, float).reshape(-1, 2)
        T = np.zeros((len(V), 2)) if tone is None else np.broadcast_to(np.asarray(tone, float), (len(V), 2))
        q = self.d.setdefault((label, key, F.shape[1], smooth), [0, [], [], [], []])
        q[1].append(V)
        q[2].append(F+q[0])
        q[3].append(UV)
        q[4].append(T)
        q[0] += len(V)

    def pieces(self):
        for (label, key, _, smooth), (_, V, F, UV, T) in self.d.items():
            yield label, key, np.concatenate(V), np.concatenate(F), np.concatenate(UV), np.concatenate(T), smooth


def quads(a, b, wrap_a=False, wrap_b=False):
    i, j = np.meshgrid(np.arange(a if wrap_a else a-1), np.arange(b if wrap_b else b-1), indexing='ij')
    i, j = i.ravel(), j.ravel()
    k, m = (i+1) % a, (j+1) % b
    return np.stack((i*b+j, i*b+m, k*b+m, k*b+j), 1)


def unit(v):
    return v/np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def tube(P, ra, rb, ref, sides=6):
    """A rod along P. ra is its half thickness towards ref, rb across. Both ends are closed."""
    P = np.asarray(P, float)
    n = len(P)
    ra, rb = np.broadcast_to(ra, n).copy(), np.broadcast_to(rb, n).copy()
    ref = np.broadcast_to(np.asarray(ref, float), P.shape)
    t = unit(np.gradient(P, axis=0))
    P, t, ref = (np.concatenate((q[:1], q, q[-1:])) for q in (P, t, ref))
    ra, rb = (np.concatenate(((1e-5,), q, (1e-5,))) for q in (ra, rb))
    a = unit(ref-(ref*t).sum(1, keepdims=True)*t)
    b = np.cross(t, a)
    f = np.arange(sides)*tau/sides
    V = P[:, None]+ra[:, None, None]*np.cos(f)[None, :, None]*a[:, None]+rb[:, None, None]*np.sin(f)[None, :, None]*b[:, None]
    s = np.concatenate(((0,), np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))))
    UV = np.stack(np.broadcast_arrays(np.abs(np.arange(sides)*2/sides-1)[None], s[:, None]), -1)
    return V.reshape(-1, 3), quads(n+2, sides, wrap_b=True), UV.reshape(-1, 2)


def curve(points, n=40):
    """A smooth line through the points."""
    p = np.asarray(points, float)
    q = np.concatenate((2*p[:1]-p[1:2], p, 2*p[-1:]-p[-2:-1]))
    u = np.linspace(0, len(p)-1-1e-9, n)
    i = u.astype(int)
    t = (u-i)[:, None]
    a, b, c, d = q[i], q[i+1], q[i+2], q[i+3]
    return .5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3)


def crisp(points, e=.0005):
    """Keeps the corners of a turned profile sharp under smooth shading."""
    p = np.asarray(points, float)
    out = [p[0]]
    for a, b in zip(p[:-1], p[1:]):
        l = np.linalg.norm(b-a)
        k = min(e/l, .3)
        out += [a+(b-a)*k, b-(b-a)*k]
    return np.array(out+[p[-1]])


def lathe(profile, n=64):
    """Turns (radius, height) round the upright axis. UV is the angle and the way along the profile."""
    p = np.asarray(profile, float)
    f = np.arange(n)*tau/n
    V = np.stack((p[:, :1]*np.cos(f), p[:, :1]*np.sin(f), np.broadcast_to(p[:, 1:], (len(p), n))), -1)
    s = np.concatenate(((0,), np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))))
    UV = np.stack(np.broadcast_arrays(f[None]/tau, s[:, None]), -1)
    return V.reshape(-1, 3), quads(len(p), n, wrap_b=True), UV.reshape(-1, 2)


def slab(x0, x1, y0, y1, z0, z1):
    """A box with its own corners on every side. UV is in metres."""
    V, UV = [], []
    lo, hi = np.array((x0, y0, z0), float), np.array((x1, y1, z1), float)
    for ax in range(3):
        u, v = ((1, 2), (0, 2), (0, 1))[ax]
        for end in (lo, hi):
            for a, b in ((0, 0), (1, 0), (1, 1), (0, 1)):
                p = end.copy()
                p[u], p[v] = (lo, hi)[a][u], (lo, hi)[b][v]
                V.append(p)
                UV.append((p[u], p[v]))
    return np.array(V), np.arange(24).reshape(6, 4), np.array(UV)


def frame(o, x, y, z):
    M = np.array((x, y, z), float)
    return lambda V: np.asarray(o, float)+V@M


def turned(a, move=(0, 0, 0)):
    """Rotation about the upright axis, then a shift."""
    M = np.array(((cos(a), sin(a), 0), (-sin(a), cos(a), 0), (0, 0, 1)))
    return lambda V: V@M+np.array(move, float)


def chain(*steps):
    def go(V):
        for f in steps:
            V = f(V)
        return V
    return go


def wander(rng, x, step, size):
    """Smooth random values along x."""
    k = np.arange(x.min()-2*step, x.max()+3*step, step)
    return np.interp(x, k, rng.normal(0, size, len(k)))


# ---- Baskets ----
def basket(rng, H, r0, r1, N, tone, fill):
    """Woven from single willow rods: uprights, rods that run over and under, three rows of twisted rods and a plaited rim."""
    out = []
    pitch, rod = .0050, .0036
    egg, lean = rng.uniform(.015, .04), rng.normal(0, .025, 2)
    f1, f2, f3, f4 = rng.uniform(0, tau, 4)
    push = rng.uniform(.012, .022)      # somebody kicked it once

    def bend(P):
        P = P.copy()
        t = np.clip(P[:, 2]/H, 0, 1.1)
        f = np.arctan2(P[:, 1], P[:, 0])
        d = np.angle(np.exp(1j*(f-f4)))
        r = np.hypot(P[:, 0], P[:, 1])
        k = 1+t*(egg*np.cos(2*(f-f1))+.010*np.sin(3*f+f2))-push/r1*t**2*np.exp(-(d/.55)**2)
        P[:, 0], P[:, 1] = P[:, 0]*k+lean[0]*P[:, 2], P[:, 1]*k+lean[1]*P[:, 2]
        P[:, 2] += t**2*(.007*np.sin(f-f3)-.010*np.exp(-(d/.6)**2))*np.minimum(1, r/r0)
        return P

    def radius(z):
        t = z/H
        return r0+(r1-r0)*t**.85+.004*np.sin(pi*t)

    def strand(f, z, off, r, tone_, squash=.86, sides=6):
        d = np.stack((np.cos(f), np.sin(f), 0*f), 1)
        P = d*(radius(z)+off)[:, None]
        P[:, 2] = z
        V, F, UV = tube(P, r*squash, r, d, sides)
        UV = np.stack((tone_*7.31+UV[:, 0]*.03, tone_*3.7+UV[:, 1]*2.6), 1)
        out.append(('wicker', bend(V), F, UV, (tone_, tone)))

    A = .0052
    z0, z1 = .024, H-.022
    end = tau*(z1-z0)/pitch
    s = 0.
    while s < end-1:
        l = min(rng.uniform(.9, 1.9)*tau, end-s+.3)
        f = np.linspace(s-.12, s+l+.14, max(8, int(l/tau*N*5)))
        u = (f-f[0])/(f[-1]-f[0])
        flip = rng.random() < .5        # thick end first or thin end first
        r = rod*np.interp(1-u if flip else u, (0, .7, 1), (1.12, .88, .52))
        near = np.exp(-(f-f[0])/.05), np.exp(-(f[-1]-f)/.05)
        off = A*np.cos(N*f/2)-.0045*near[0]+rng.uniform(.002, .007)*near[1]
        z = z0+pitch*np.clip(f, 0, end)/tau+wander(rng, f, .35, .00045)
        strand(f, z, off, r, rng.random())
        s += l
    for z, turns in ((.006, 1), (.017, 1), (H*.62, 1), (H-.018, 1), (H-.009, 1)):
        for k in range(3):
            a = rng.uniform(0, tau)
            f = np.linspace(a, a+tau*turns+.1, N*7)
            w = N*f/3+k*tau/3
            strand(f, z+.0026*np.sin(w), .0058*np.cos(w)+.0010, np.interp(f-a, (0, tau), (.0038, .0030)), rng.random())
    for k in range(N):
        z = np.linspace(.003, H-.002, 12)
        a = k*tau/N+rng.normal(0, .012)
        strand(a+wander(rng, z, .1, .006), z, 0*z, np.linspace(.0042, .0034, 12), rng.random(), 1.)
    # The rim: four rods plaited into a rope. Two of them are broken.
    gap = rng.uniform(0, tau)
    for k in range(4):
        cut = (.32, .13, 0, 0)[k]
        f = np.linspace(gap+cut, gap+tau-(.06 if cut else -.02), 380)
        w = N*.62*f+k*tau/4
        free = np.exp(-(f-f[0])/.045)+np.exp(-(f[-1]-f)/.045) if cut else 0*f
        z = H+.003+.0050*np.sin(w)*(1-.6*free)+rng.uniform(.002, .008)*free
        strand(f, z, .0055*np.cos(w)+.007*free, .0040*(1+wander(rng, f, .5, .06)), rng.random(), 1., 7)
    for k in range(4):      # ends of uprights that stick out where the rim is broken
        a = gap+rng.uniform(-.02, .30)
        l = rng.uniform(.012, .034)
        z = np.linspace(H-.006, H+l, 5)
        strand(a+rng.normal(0, 1.2)*(z-H+.006), z, rng.uniform(-.1, .45)*(z-H+.006), np.linspace(.0027, .0019, 5), rng.random(), 1.)
    f = np.arange(48)*tau/48
    ring = np.linspace(.0, 1., 9)
    P = np.stack((ring[:, None]*r0*np.cos(f), ring[:, None]*r0*np.sin(f), .010+0*ring[:, None]*f), -1).reshape(-1, 3)
    out.append(('wicker', P, quads(9, 48, wrap_b=True), np.stack((np.repeat(ring, 48)*.3, np.tile(f, 9)*.4), 1), (.2, .1)))
    if fill == 'waste':
        for k in range(4):
            r = rng.uniform(.038, .055)
            a = k*2.2+rng.uniform(0, .6)
            V, F = crumpled(rng, r)
            out.append(('sheet', V+(cos(a)*r1*.42, sin(a)*r1*.42, H*(.40+.10*(k % 2))), F, None, (rng.uniform(.55, 1.), 0), False))
    if fill == 'maps':
        for k, (l, r) in enumerate(((.60, .027), (.685, .020), (.545, .031))):
            a = k*2.1+rng.uniform(0, .5)
            f = np.linspace(0, rng.uniform(2.2, 3.2)*tau, 74)
            c = r*(.55+.45*f/f[-1])
            V = np.stack([np.stack((c*(1+.05*abs(z*2-1))*np.cos(f), c*np.sin(f), 0*f+z*l), -1) for z in np.linspace(0, 1, 7)])
            d = unit(np.array((cos(a)*.17, sin(a)*.17, 1.))+rng.normal(0, .03, 3))
            x = unit(np.cross(d, (0, 1., 0)))
            out.append(('sheet', frame((-cos(a)*.030, -sin(a)*.030, .02), x, np.cross(d, x), d)(V.reshape(-1, 3)), quads(7, 74), None, (.05+.13*k, 0)))
    return out


def crumpled(rng, r):
    """A sheet squeezed in the fist: flat facets that meet in sharp creases."""
    a, b = np.linspace(.02, pi-.02, 40), np.arange(64)*tau/64
    d = np.stack((np.sin(a)[:, None]*np.cos(b), np.sin(a)[:, None]*np.sin(b), np.cos(a)[:, None]+0*b), -1).reshape(-1, 3)
    h = np.ones(len(d))
    for i in range(34):
        n = unit(rng.normal(size=3))
        h -= rng.uniform(.03, .13)*np.maximum(0, .22-np.abs(d@n-rng.uniform(-.8, .8)))/.22
    return d*(r*h)[:, None]*rng.uniform(.82, 1.15, 3), quads(40, 64, wrap_b=True)


# ---- Paintings ----
def scan(name, seen={}):
    if name not in seen:
        d = np.load(ASSETS/f'{name}.npz')
        seen[name] = {k: d[k] for k in d.files}
    return seen[name]


def moulding(w, h):
    """A dark Dutch frame with a gilt slip. Mitred corners. Yields key, vertices, faces, uv."""
    dark = crisp(np.concatenate((curve(((.010, .012), (.014, .020), (.022, .022)), 8), curve(((.0225, .017), (.034, .019), (.046, .030), (.056, .040)), 14),
                                 ((.0565, .045), (.066, .045)), curve(((.0665, .041), (.074, .036), (.078, .020), (.078, .0)), 10))), .0003)
    slip = crisp(((-.004, .004), (0., .007), (.007, .013), (.010, .013)), .0008)
    for key, p in (('ebon', dark), ('gilt', slip)):
        for a, b, x, y in ((w/2, h/2, 0, 1), (h/2, w/2, 1, 0)):
            for q in (-1, 1):
                t = np.linspace(-1, 1, 9)
                along = t[:, None]*(b+p[:, 0])
                out = np.broadcast_to(q*(a+p[:, 0]), along.shape)
                z = np.broadcast_to(p[:, 1], along.shape)
                V = np.stack((out, along, z) if not x else (along, out, z), -1)
                yield key, V.reshape(-1, 3), quads(9, len(p)), np.stack((along, np.broadcast_to(p[:, 0]+a*3, along.shape)), -1).reshape(-1, 2)


def painting(heap, rng, side, y, art, kind):
    """Hangs from a nail on a cord, leans forward a little and is never quite straight."""
    aspect = ART[art]
    limit = .775
    if kind == 3:
        w = min(limit-.156, rng.uniform(.54, .61))
        edge, back = .078, .012
    else:
        f = scan(f'frame{kind}')
        s = rng.uniform(1.6, 1.8) if kind == 1 else rng.uniform(.98, 1.04)
        hx, hy = f['half']
        edge = (np.abs(f['v'][:, 0]).max()-hx)*s
        w = min(limit-2*edge, .62)
        back = (.0068 if kind == 1 else .0095)*s
    h = w/aspect
    if h+2*edge > 1.08:
        h = 1.08-2*edge
        w = h*aspect
    H = h/2+edge
    lean, roll = radians(rng.uniform(1.8, 3.6)), radians(rng.normal(0, .55))
    z0 = min(rng.uniform(3.44, 3.66), 4.30-H)
    right, up, out = np.array((0, -side, 0.)), np.array((0, 0, 1.)), np.array((-side, 0, 0.))
    right, up = right*cos(roll)+up*sin(roll), up*cos(roll)-right*sin(roll)
    up2, out2 = up*cos(lean)+out*sin(lean), out*cos(lean)-up*sin(lean)
    foot = np.array((side*(L.HALF-FACE-.004), y, z0-H))
    at = frame(foot+up2*H, right, up2, out2)
    label = f'Painting {side} {y}'
    if kind == 3:
        for key, V, F, UV in moulding(w, h):
            heap.add(label, key, V, F, UV, (rng.random(), 0), at=at)
        heap.add(label, 'ebon', *slab(-w/2-.07, w/2+.07, -h/2-.07, h/2+.07, 0, .004), smooth=False, at=at)
    else:
        V = f['v'].astype(float)
        for ax, half, want in ((0, hx, w/2), (1, hy, h/2)):
            a = np.abs(V[:, ax])
            V[:, ax] = np.sign(V[:, ax])*np.where(a < half, a*want/half, want+(a-half)*s)
        V[:, 2] *= s
        heap.add(label, f'gilt{kind}', V, f['f'], f['uv'], (rng.random(), 0), at=at)
    # The canvas sags between its stretchers.
    a, b = np.linspace(-1, 1, 25), np.linspace(-1, 1, 31)
    a, b = np.meshgrid(a, b, indexing='ij')
    sag = -.0035*(1-a**2)*(1-b**2)+.0012*np.sin(2.3*a+rng.uniform(0, 6))*np.sin(1.9*b+rng.uniform(0, 6))
    V = np.stack((a*(w/2+.002), b*(h/2+.002), back-.001+sag), -1)
    heap.add(label, f'art{art}', V, quads(25, 31), np.stack((a/2+.5, b/2+.5), -1), at=at)
    # Cord and nail.
    top = at(np.array(((0, H, .0),)))[0]
    nail = np.array((side*(L.HALF-FACE-.012), y+rng.uniform(-.012, .012), top[2]+rng.uniform(.15, .21)))
    for q in (-1, 1):
        ring = at(np.array(((q*(w/2+edge*.4), H*.80, .002),)))[0]
        P = np.linspace(ring, nail, 9)
        P[:, 2] -= .004*np.sin(np.linspace(0, pi, 9))
        heap.add(label, 'cable', *tube(P, .0021, .0021, out, 6))
    heap.add(label, 'brass', *lathe(crisp(((0, .020), (.006, .019), (.0085, .014), (.0085, .011), (.003, .009), (.003, -.004)))), at=frame(nail-out*.004, right, np.cross(out, right), out))


# ---- Lamps ----
def bench(side, y):
    """The table's own directions: along the wall, into the room, up. Both sides of the hall are turned, not mirrored."""
    return frame((side*L.HALF, y, 0), (0, side, 0), (-side, 0, 0), (0, 0, 1))


def lamp_place(side, i):
    """Foot of the lamp, direction of its arm and tilt of its shade."""
    if (side, i) == HERO:
        return .385, .470, pi+.10, .07
    r = np.random.default_rng(900+31*i+(side > 0))
    return .385+r.uniform(-.03, .03), .47+r.uniform(-.05, .05), pi+r.uniform(-.5, .35), r.uniform(-.10, .12)


REACH, RIM, SOCKET = .205, 1.098, 1.212      # length of the arm, lower edge of the shade, its upper end


def bulb_place(side, i):
    x, v, a, tilt = lamp_place(side, i)
    p = np.array(((REACH-sin(tilt)*.075, 0, RIM+.036),))
    return tuple(float(q) for q in bench(side, L.BAYS[i])(turned(a, (x, v, 0))(p))[0])


def lamp(heap, side, i, on):
    x, v, a, tilt = lamp_place(side, i)
    label = f'Lamp {side} {i}'
    desk = bench(side, L.BAYS[i])
    at = chain(turned(a, (x, v, 0)), desk)
    def brass(profile, move=(0, 0, 0), key='brass', n=64, e=.0005, by=None):
        V, F, UV = lathe(crisp(profile, e) if e else profile, n)
        heap.add(label, key, (by(V) if by else V)+move, F, UV, (.5, 0), at=at)
    z = TOP
    brass(np.concatenate((((0, z), (.086, z), (.089, z+.003), (.089, z+.010), (.085, z+.013)), curve(((.080, z+.0135), (.060, z+.019), (.036, z+.027), (.021, z+.042), (.0145, z+.060)), 16),
                          ((.0175, z+.062), (.0175, z+.067), (.0125, z+.069), (.0105, z+.074)))), key='bronze', e=.0004)
    brass(((.0082, z+.070), (.0082, 1.020), (.0125, 1.022), (.0125, 1.042), (.0085, 1.045), (.0062, 1.047), (.0062, 1.165)))
    # Thumbscrew that holds the height.
    P = np.array(((0, .010, 1.032), (0, .024, 1.032)))
    heap.add(label, 'brass', *tube(P, .003, .003, (0, 0, 1.), 10), at=at)
    heap.add(label, 'brass', *tube(np.array(((0, .024, 1.032), (0, .027, 1.032), (0, .031, 1.032))), (.0085, .0095, .0085), (.0085, .0095, .0085), (0, 0, 1.), 18), at=at)
    # Swan neck, one bent tube.
    t = np.linspace(0, 1, 40)[:, None]
    q = np.array(((0, 0, 1.155), (0, 0, 1.305), (REACH, 0, 1.345), (REACH, 0, SOCKET+.040)))
    P = q[0]*(1-t)**3+3*q[1]*t*(1-t)**2+3*q[2]*t*t*(1-t)+q[3]*t**3
    heap.add(label, 'brass', *tube(P, .0056, .0056, (0, 1., 0), 14), at=at)
    c = np.array((REACH, 0, SOCKET+.040))
    knock = np.random.default_rng(31+i+20*(side > 0)).uniform(0, tau, 3)
    if (side, i) == HERO:
        knock[0] = 1.35      # on the side of the camera
    def hang(V):        # the shade hangs a little askew from its socket, and it has a dent
        low = np.exp(-(np.maximum(V[:, 2]-RIM, 0)/.030)**2)*(np.hypot(V[:, 0], V[:, 1]) > .06)
        f = np.arctan2(V[:, 1], V[:, 0])
        k = 1-low*(.075*np.exp(-(np.angle(np.exp(1j*(f-knock[0])))/.24)**2)+.008*np.sin(2*f+knock[1])+.004*np.sin(3*f+knock[2]))
        V = np.stack((V[:, 0]*k, V[:, 1]*k, V[:, 2]+low*.004*np.sin(2*f+knock[2])), 1)
        V = V-(0, 0, SOCKET+.040)
        return np.stack((V[:, 0]*cos(tilt)+V[:, 2]*sin(tilt), V[:, 1], V[:, 2]*cos(tilt)-V[:, 0]*sin(tilt)), 1)
    brass(((.0070, SOCKET+.046), (.0105, SOCKET+.043), (.0125, SOCKET+.034), (.0185, SOCKET+.028), (.0195, SOCKET+.020), (.0195, SOCKET-.004), (.0225, SOCKET-.006), (.0225, SOCKET-.012), (.016, SOCKET-.013)), c, by=hang)
    # Turn switch in black bakelite.
    P = np.array(((0, .018, SOCKET+.010), (0, .034, SOCKET+.010)))
    V, F, UV = tube(P, .0028, .0028, (0, 0, 1.), 10)
    heap.add(label, 'brass', hang(V)+c, F, UV, at=at)
    V, F, UV = tube(np.array(((0, .034, SOCKET+.010), (0, .036, SOCKET+.010), (0, .046, SOCKET+.010), (0, .048, SOCKET+.010))), (.007, .0085, .0085, .007), (.002, .0026, .0026, .002), (0, 0, 1.), 14)
    heap.add(label, 'black', hang(V)+c, F, UV, at=at)
    # Pressed steel shade: green enamel outside, white inside, rolled edge.
    p = curve(((.1405, RIM+.001), (.131, RIM+.017), (.112, RIM+.041), (.088, RIM+.064), (.062, RIM+.083), (.041, RIM+.096), (.0300, RIM+.105), (.0235, RIM+.113)), 44)
    brass(p, c, 'enamel', 96, 0, hang)
    brass(p-(.0014, .0004), c, 'white', 96, 0, hang)
    f = np.linspace(0, tau, 97)
    V, F, UV = tube(np.stack((.1412*np.cos(f), .1412*np.sin(f), 0*f+RIM), 1), .0024, .0024, (0, 0, 1.), 8)
    heap.add(label, 'enamel', hang(V)+c, F, np.stack((UV[:, 1]/.887, 0*UV[:, 0]), 1), at=at)
    g = curve(((.0105, RIM+.098), (.0125, RIM+.088), (.0165, RIM+.075), (.0265, RIM+.052), (.0300, RIM+.034), (.0270, RIM+.016), (.0150, RIM+.005), (.0002, RIM+.003)), 26)
    brass(g, c, 'bulb' if on else 'cream', 32, 0, hang)
    # Cloth cable off the end of the table, slack on the floor, up to a socket on the skirting.
    r = np.random.default_rng(77+i+20*(side > 0))
    j = r.uniform(-.02, .02, 4)
    P = curve(((x+.070, v-.045, z+.006), (x+.105, v-.075, z+.0034), (.545, .345+j[0], z+.0034), (.590, .352+j[0], z+.0038), (.6085, .354+j[0], z-.002), (.614, .354+j[0], z-.030),
               (.622+j[1]*.5, .345, .62), (.655+j[1], .318, .34), (.700+j[2], .285, .10), (.755+j[2], .245, .006), (.840, .215+j[3], .005), (.905, .185, .030), (.890, .166, .110), (.880, .160, .165)), 190)
    heap.add(label, 'cable', *tube(P, .0033, .0033, (.3, .2, 1.), 8), at=desk)
    V, F, UV = lathe(crisp(((0, .026), (.012, .026), (.022, .023), (.027, .015), (.028, .004), (.032, .003), (.032, 0))), 40)
    heap.add(label, 'black', V, F, UV, at=chain(frame((.880, .139, .185), (0, 0, 1), (1, 0, 0), (0, 1, 0)), desk))


# ---- Books and papers ----
def closed_book(heap, label, rng, W, D, T, key, at):
    """W across, D from tail to head, T thick. The spine lies on the left. UV is in metres."""
    b, lip = .0027, .0050
    tone = (rng.random(), rng.random())
    shift = rng.uniform(0, 3, 2)
    for z in (0, T-b):
        V, F, UV = slab(-W/2, W/2, -D/2, D/2, z, z+b)
        heap.add(label, key, V, F, UV+shift, tone, False, at)
    V, F, UV = slab(-W/2+.002, W/2-lip, -D/2+lip, D/2-lip, b, T-b)
    heap.add(label, 'edges', V, F, V[:, [0, 2]]+V[:, [1, 1]]*(1, 0)+shift*(1, 0), tone, False, at)
    y, f = np.linspace(-D/2, D/2, 150), np.linspace(-pi/2, pi/2, 15)
    cords = np.linspace(-.36, .36, 5)*D
    raised = sum(np.maximum(0, 1-((y-c)/.0045)**2) for c in cords)*.0026
    a = T*.20+.004
    V = np.stack(np.broadcast_arrays(-W/2-(a+raised[:, None])*np.cos(f)**.8+.001, y[:, None], T/2+(T/2+raised[:, None]*.2)*np.sin(f)), -1)
    heap.add(label, key, V, quads(150, 15), np.stack(np.broadcast_arrays(f[None]*T/2, y[:, None]), -1)+shift, tone, True, at)
    # Red title label with a gilt line above and below it.
    lo, hi = cords[3]+.0065, cords[4]-.0065
    for k, y0, y1, up_ in (('title', lo, hi, .0005), ('gilt', lo+.002, lo+.0032, .0008), ('gilt', hi-.0032, hi-.002, .0008), ('gilt', (lo+hi)/2-.004, (lo+hi)/2-.0025, .0008), ('gilt', (lo+hi)/2+.002, (lo+hi)/2+.0035, .0008)):
        g = np.linspace(-1.05, 1.05, 13)*(1 if k == 'title' or y1-y0 < .0013 else .55)
        q = np.linspace(y0, y1, 4)
        V = np.stack(np.broadcast_arrays(-W/2-(a+up_)*np.cos(g[None])**.8+.001, q[:, None], T/2+(T/2+up_)*np.sin(g[None])), -1)
        heap.add(label, k, V, quads(4, 13), np.stack(np.broadcast_arrays(g[None]*T/2, q[:, None]), -1), tone, True, at)


def strip(heap, label, key, P, across, width, tone, at):
    """A ribbon or a slip of paper along P."""
    P = np.asarray(P, float)
    s = np.concatenate(((0,), np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))))
    q = np.linspace(-.5, .5, 4)
    V = P[:, None]+q[None, :, None]*width*unit(np.asarray(across, float))
    heap.add(label, key, V, quads(len(P), 4), np.stack(np.broadcast_arrays(q[None]*width, s[:, None]), -1), tone, True, at)


def open_book(heap, label, rng, at):
    """The flower book somebody was reading. A plate on the left, its text on the half turned leaf on the right."""
    W, D = .122, .220
    x = np.linspace(0, 1, 34)**1.6
    y = np.linspace(-.5, .5, 15)
    X, Y = np.meshgrid(x, y, indexing='ij')
    for q, T, key in ((-1, .017, 'leaf_left'), (1, .026, 'leaf_next')):
        Z = .0042+T*(1-np.exp(-X*W/.0125))*(1.05-.20*X)+.0011*np.sin(4.1*Y+q)*X+.0006*np.sin(9*Y+2*X)*X
        V = np.stack((q*X*W, Y*D, Z), -1)
        UV = np.stack((X if q > 0 else 1-X, Y+.5), -1)
        heap.add(label, 'sheet', V, quads(34, 15), UV, (.6, 0), at=at)
        # The open leaf doesn't lie flat. Its free edge stands off and one corner curls.
        lift = .0007+.0085*X**2.6*(1+.5*np.sin(2.4*Y+q))+.010*np.clip(X+q*Y*1.0-1.12, 0, 1)**1.4*4
        V2 = V+np.stack((-q*lift*.35, 0*lift, lift), -1)
        heap.add(label, key, V2, quads(34, 15), UV, at=at)
        # Page edges from the paper down to the board.
        for line, along in ((V[-1], Y[-1]*D), (V[:, 0], X[:, 0]*W), (V[:, -1], X[:, 0]*W)):
            k = np.linspace(0, 1, 6)
            P = np.stack([np.stack((line[:, 0]+(1-j)*q*.0010*np.sin(line[:, 1]*31), line[:, 1], .004+(line[:, 2]-.004)*j), -1) for j in k])
            heap.add(label, 'edges', P, quads(6, len(line)), np.stack((np.broadcast_to(along, (6, len(line))), P[..., 2]), -1), (.5, 0), at=at)
        if q > 0:
            # One leaf is still half turned. Stiff rag paper stands up at the sewing and falls over at its free edge.
            u = np.linspace(0, 1, 34)
            ang = 1.38-1.72*u[:, None]**1.25+.30*(u[:, None]*y[None]*2)+.10*np.sin(5*u[:, None]+2.2*y[None])
            P = np.stack((np.cumsum(np.cos(ang), 0)*W/34, y[None]*D+0*ang, .0060+np.cumsum(np.sin(ang), 0)*W/34), -1)
            heap.add(label, 'leaf_right', P, quads(34, 15), np.stack(np.broadcast_arrays(u[:, None], y[None]+.5), -1), at=at)
        V, F, UV = slab(min(0, q*(W+.005)), max(0, q*(W+.005)), -D/2-.004, D/2+.004, .0006, .0036)
        heap.add(label, 'dark', V, F, UV+1.3, (.3, .6), False, at)


def loose_sheet(heap, label, rng, w, h, at):
    """A blank sheet of old paper."""
    X, Y = np.meshgrid(np.linspace(-.5, .5, 21), np.linspace(-.5, .5, 27), indexing='ij')
    Z = .0007+.0022*np.clip(np.sin(5*Y+1)*np.cos(2.2*X), 0, 1)+.050*np.clip(-X-Y-.62, 0, 1)**1.5+.0035*np.exp(-(Y/.018)**2)*(X+.5)
    heap.add(label, 'sheet', np.stack((X*w, Y*h, Z), -1), quads(21, 27), np.stack((X+.5, Y+.5), -1), (.85, 0), at=at)


def pencil(heap, label, at):
    """A cedar pencil, half used."""
    P = np.array(((0, 0, 0), (.088, 0, 0), (.0885, 0, 0)))
    heap.add(label, 'dark', *tube(P, .0036, .0036, (0, 0, 1.), 6), smooth=False, at=at)
    heap.add(label, 'cream', *tube(np.array(((.0885, 0, 0), (.103, 0, 0))), (.0034, .0010), (.0034, .0010), (0, 0, 1.), 12), at=at)
    heap.add(label, 'black', *tube(np.array(((.103, 0, 0), (.1065, 0, 0))), (.0010, .0002), (.0010, .0002), (0, 0, 1.), 8), at=at)


def desk_things(heap, side, i):
    rng = np.random.default_rng(4100+17*i+(side > 0))
    label = f'Table things {side} {i}'
    desk = bench(side, L.BAYS[i])
    # The reader sits on the room side. In a reader's own directions right is -along and up is towards the wall.
    def lay(x, v, z, a=0.):
        return chain(turned(a), frame((x, v, z), (-1, 0, 0), (0, -1, 0), (0, 0, 1)), desk)
    if (side, i) == HERO:
        closed_book(heap, label, rng, .252, .352, .050, 'vellum', lay(-.385, .455, TOP, .07))
        q = lay(-.385, .485, TOP+.0502, pi/2-.13)
        closed_book(heap, label, rng, .176, .236, .040, 'calf', q)
        # Its ribbon hangs down beside the folio.
        strip(heap, label, 'ribbon', curve(((.02, .10, .020), (.025, -.118, .019), (.028, -.128, .010), (.032, -.139, -.006), (.036, -.143, -.026), (.034, -.144, -.044)), 30), (1, .15, 0), .006, (.5, 0), q)
        for x, l, b in ((-.03, .034, .010), (.045, .020, -.004)):
            strip(heap, label, 'sheet', curve(((x, .10, .018), (x, .118, .018), (x+b*.3, .118+l*.6, .020), (x+b, .118+l, .015)), 14), (1, 0, 0), .013, (.9, 0), q)
        open_book(heap, label, rng, lay(.005, .505, TOP, -.10))
        loose_sheet(heap, label, rng, .150, .205, lay(.232, .500, TOP, .16))
        pencil(heap, label, lay(.262, .535, TOP+.0046, 1.05))
        for name, key in (('glasses', 'glasses'), ('glasses_lens', 'lens')):
            f = scan(name)
            heap.add(label, key, f['v']*.92, f['f'], f['uv'], at=lay(-.150, .345, TOP+.0215, 2.75))
        return
    if rng.random() < .30:
        return
    x, z = -.36+rng.uniform(-.06, .06), TOP
    for k in range(int(rng.integers(1, 4))):
        W = rng.uniform(.15, .25)
        T = rng.uniform(.022, .055)
        key = ('calf', 'dark', 'vellum')[int(rng.integers(3))]
        closed_book(heap, label, rng, W, W*rng.uniform(1.3, 1.45), T, key, lay(x+rng.uniform(-.02, .02), .45+rng.uniform(-.03, .03), z, rng.normal(0, .16)))
        z += T+.0003


def slope(row, way, x, up, a):
    """A place on the sloping desk of a bookcase, as the reader in front of it sees it. up runs up the slope. See desk_top in part_cases."""
    U, N = np.array((0, -way*.9915, .1299)), np.array((0, way*.1299, .9915))
    return chain(turned(a), frame(np.array((x, L.ROWS[row]+way*.497, .8468))+U*up, np.cross(U, N), U, N))


def bench_things(heap):
    rng = np.random.default_rng(66)
    # Papers somebody fetched to read, still tied up.
    at, z = slope(1, 1, 4.86, -.035, .16), 0.
    for k in range(13):
        t = rng.uniform(.0008, .0024)
        w, h = .205+rng.uniform(-.008, .008), .292+rng.uniform(-.012, .012)
        c, d = rng.normal(0, .0022, 2)
        V, F, UV = slab(-w/2, w/2, -h/2, h/2, z, z+t)
        heap.add('Bench papers', 'sheet', V, F, UV, (rng.uniform(.45, 1.), 0), False, chain(turned(rng.normal(0, .014), (c, d, 0)), at))
        z += t+.0001
    loose_sheet(heap, 'Bench papers', rng, .203, .288, chain(turned(.02, (.002, -.003, z)), at))
    top = z+.0032
    for half, across, x in ((.108, (0, 1., 0), .012), (.152, (1., 0, 0), -.016)):
        t = np.concatenate((((-half-.001, .001), (-half, z*.6)), [(q, top) for q in np.linspace(-half*.97, half*.97, 14)], ((half, z*.6), (half+.001, .001))))
        P = np.stack((t[:, 0], 0*t[:, 0]+x, t[:, 1]), 1) if across[1] else np.stack((0*t[:, 0]+x, t[:, 0], t[:, 1]), 1)
        strip(heap, 'Bench papers', 'ribbon', P, across, .009, (.5, 0), at)
    for a in (.7, 2.5):
        f = np.linspace(0, pi, 14)
        l = .034*np.sin(f)
        P = np.stack((-.016+l*cos(a)+.004*np.cos(f), .012+l*sin(a), top+.001+.010*np.sin(f)**2), 1)
        strip(heap, 'Bench papers', 'ribbon', P, (-sin(a), cos(a), .2), .008, (.5, 0), at)
    # No book lies on the left bench.


# ---- Entry points ----
def boxes(g):
    """Plain stand-ins for the grey preview."""
    for side in (-1, 1):
        for i, y in enumerate(L.ROWS):
            g.space((side*L.HALF, y, 0), (0, 1), (-side, 0))
            g.box('gilt', 0, .10, 3.55, .74, .05, .95)
            g.box('umber', 0, .128, 3.55, .56, .01, .74)
        for i, y in enumerate(L.BAYS):
            if i:
                x, v, a, _ = lamp_place(side, i)
                g.space((side*L.HALF, y, 0), (0, side), (-side, 0))
                g.rod('brass', (x, v, TOP), (x, v, TOP+.02), .088, .03, n=16)
                g.rod('brass', (x, v, TOP+.02), (x, v, 1.27), .008, n=8)
                c = (x+cos(a)*REACH, v+sin(a)*REACH)
                g.rod('enamel', (*c, RIM), (*c, SOCKET), .141, .024, n=20)
                g.box('calf', -.37, .46, TOP+.03, .24, .34, .056)
    for side, row, way, shift, H, r0, r1, *_ in BASKETS:
        x, y = basket_place(side, row, way, shift)
        g.space((x, y, 0))
        g.rod('wicker', (0, 0, .002), (0, 0, H), r0, r1, n=18)


def basket_place(side, row, way, shift):
    return side*(L.AISLE+.180+shift[0]), L.ROWS[row]+way*(L.CASE_DEPTH/2+.288+shift[1])


def build(g):
    g.chunk('Small things')
    if g.grey:
        boxes(g)
    g.space()
    return [bulb_place(s, i) for s in (-1, 1) for i in range(1, len(L.BAYS)) if (s, i) != OFF]


def everything():
    heap = Heap()
    rng = np.random.default_rng(8121)
    kinds = (1, 2, 3, 1, 3, 2, 1, 3, 2, 3, 1, 2, 1, 3, 2, 1)
    # East wall first: pictures 0 to 7 hang there and the film sees them longest.
    for n, (art, kind) in enumerate(zip(ART, kinds)):
        painting(heap, rng, 1 if n < 8 else -1, L.ROWS[n % 8], art, kind)
    for s in (-1, 1):
        for i in range(1, len(L.BAYS)):
            lamp(heap, s, i, (s, i) != OFF)
            desk_things(heap, s, i)
    bench_things(heap)
    for n, (side, row, way, shift, H, r0, r1, N, tone, fill) in enumerate(BASKETS):
        r = np.random.default_rng(500+n)
        x, y = basket_place(side, row, way, shift)
        at = turned(r.uniform(0, tau), (x, y, .001))
        for key, V, F, UV, t, *flat in basket(r, H, r0, r1, N, tone, fill):
            heap.add(f'Basket {n}', key, V, F, UV, t, not flat, at)
    return heap


def objects(grey):
    if grey:
        return
    import bpy
    made = {}
    for label, key, V, F, UV, T, smooth in everything().pieces():
        if key not in made:
            made[key] = finish(key, grey)
        mesh = bpy.data.meshes.new(label)
        mesh.from_pydata(V.tolist(), [], F.tolist())
        mesh.materials.append(made[key])
        mesh.polygons.foreach_set('use_smooth', [smooth]*len(F))
        for name, values in (('UVMap', UV), ('Tone', T)):
            data = mesh.uv_layers.new(name=name).data
            flat = values[F.ravel()]
            if hasattr(data, 'foreach_set'):
                data.foreach_set('uv', flat.astype(np.float32).ravel())
            else:
                for d, q in zip(data, flat.tolist()):
                    d.uv = q
        mesh.update()
        ob = bpy.data.objects.new(f'Hall | {label} {key}', mesh)
        ob['part'] = 'part_small'
        bpy.context.scene.collection.objects.link(ob)


# ---- Finishes ----
def finish(key, grey):
    if grey or key in ('cream', 'umber'):
        return kit.simple(key, PALETTE[key], grey)
    if key == 'bulb':
        return bulb()
    if key == 'lens':
        return lens()
    from shade import Shade
    rgb, _, rough = PALETTE[key]
    s = Shade('Hall | small '+key)
    s.mat.diffuse_color = (*rgb, 1)
    # Each finish gets only the inputs it reads, so no node is left unused.
    tones = key in ('wicker', 'calf', 'dark', 'vellum', 'sheet')
    facing = key not in ('edges', 'sheet', 'leaf_left', 'leaf_right', 'leaf_next', 'cable', 'ribbon', 'title', 'black', 'glasses') and not key.startswith('art')
    p = uv = up = a = b = 0.
    if key not in ('cable', 'glasses') or facing:
        geo = s.node('NewGeometry')
        p = geo.outputs['Position']
        if facing:
            n = s.node('SeparateXYZ')
            s.plug(n, 0, geo.outputs['Normal'])
            up = n.outputs[2]
    if key not in ('brass', 'bronze', 'gilt', 'ribbon', 'title', 'black', 'glasses'):
        uv = s.node('Attribute', attribute_name='UVMap').outputs['Vector']
    if tones:
        n = s.node('SeparateXYZ')
        s.plug(n, 0, s.node('Attribute', attribute_name='Tone').outputs['Vector'])
        a, b = n.outputs[0], n.outputs[1]
    look = PAINT.get(key) or (picture if key.startswith('art') else gilding if key.startswith('gilt') else leather if key in ('calf', 'dark', 'vellum') else paper)
    return look(s, key, (*rgb, 1.), rough, p, uv, a, b, up)


def hollow(s, distance, dark=.35, low=.25, high=.85):
    """Dirt where no cloth gets in."""
    n = s.node('AmbientOcclusion', samples=4, only_local=False)
    s.plug(n, 'Distance', distance)
    return s.smooth(n.outputs['AO'], low, high, dark, 1.)


def dusted(s, colour, rough, p, up, amount):
    d = s.mul(s.smooth(up, .45, .98, 0., amount), s.smooth(s.noise(p, 16., 5., .65), .30, .66, .35, 1.))
    return s.mix(colour, (.20, .165, .125, 1.), d), s.op('MINIMUM', s.add(rough, s.mul(d, .7)), .95)


def wicker(s, key, rgb, rough, p, uv, rod, age, up):
    """The bark of real willow. Every rod has its own brown, every basket its own age."""
    c = s.photo(ASSETS/'wicker.jpg', uv, True)
    c = s.tone(c, s.smooth(rod, 0., 1., 1.25, 2.5))
    # Some rods were peeled and stayed pale, some kept their dark bark.
    hue = s.op('FRACT', s.mul(rod, 7.13))
    c = s.mix(c, (1.20, 1.0, .76, 1.), s.smooth(hue, .15, .8, .35, 1.), 'MULTIPLY')
    c = s.mix(c, (.50, .42, .36, 1.), s.smooth(hue, .02, .09, 1., 0.), 'MULTIPLY')
    c = s.tone(c, s.smooth(age, 0., 1., .52, 1.35))
    c = s.tone(c, s.smooth(s.noise(p, 19., 4., .6), .3, .7, .68, 1.18))
    c = s.tone(c, hollow(s, .012, .10, .22, .85))
    g = s.line(s.noise(p, 60., 4., .6), .34, .30)
    c, g = dusted(s, c, g, p, up, .45)
    n = s.bump(s.noise(s.stretch(uv, (180., 9., 1.)), 1., 4., .6), .0004, .8)
    return s.surface(s.principled(c, g, n, Specular_IOR_Level=.42))


def picture(s, key, rgb, rough, p, uv, a, b, up):
    """Oil paint under brown varnish. The varnish is uneven, cracked and mirrors the windows in patches."""
    c = s.photo(ASSETS/f'art_{key[3:]}.jpg', uv, True)
    c = s.mix(c, (.80, .56, .30, 1.), 1., 'MULTIPLY')
    c = s.mix(c, (.040, .026, .013, 1.), .10)
    c = s.tone(c, s.smooth(s.noise(uv, 2.6, 4., .6), .3, .7, .72, 1.15))
    crack = s.smooth(s.cells(s.shift(s.stretch(uv, (34., 42., 1.)), (3.1, 1.7, 0.)), 1., True), .0, .035, 1., 0.)
    crack = s.mul(crack, s.smooth(s.noise(uv, 5., 3., .6), .42, .60))
    c = s.tone(c, s.line(crack, -.35, 1.))
    c = s.tone(c, hollow(s, .03, .55))
    g = s.add(s.smooth(s.noise(uv, 6., 5., .65), .30, .70, .24, .50), s.mul(crack, .3))
    n = s.bump(s.noise(uv, 7., 3., .5), .0022, .5)
    n = s.bump(s.noise(uv, 120., 3., .6), .00025, .5, n)
    n = s.bump(crack, -.0003, .7, n)
    return s.surface(s.principled(c, g, n, Specular_IOR_Level=.5))


def gilding(s, key, rgb, rough, p, uv, a, b, up):
    """Leaf gold on red clay: bright on the high places, brown in the hollows, grey with dust on top."""
    if key == 'gilt':
        c, g, n = rgb, .42, s.bump(s.noise(p, 150., 4., .6), .0004, .6)
    else:
        f = 'frame'+key[4]
        c = s.photo(ASSETS/f'{f}.jpg', uv, True)
        g = s.line(s.photo(ASSETS/f'{f}_r.jpg', uv), .8, .10)
        m = s.node('NormalMap', space='TANGENT', uv_map='UVMap')
        s.plug(m, 'Color', s.photo(ASSETS/f'{f}_n.jpg', uv))
        n = m.outputs[0]
    c = s.mix(c, (.66, .53, .36, 1.), 1., 'MULTIPLY')
    worn = s.smooth(s.noise(p, 38., 6., .7), .50, .64)
    c = s.mix(c, (.115, .038, .018, 1.), s.mul(worn, .55))
    c = s.tone(c, hollow(s, .022, .18))
    c, g = dusted(s, c, g, p, up, .60)
    return s.surface(s.principled(c, g, n, Metallic=.42, Specular_IOR_Level=.45))


def ebony(s, key, rgb, rough, p, uv, a, b, up):
    c = s.photo(SHARED/'oak'/'diff.jpg', s.stretch(uv, (.8, .8, 1.)), True)
    c = s.mix(c, (.285, .21, .15, 1.), 1., 'MULTIPLY')
    c = s.mix(c, (.13, .075, .042, 1.), s.mul(s.smooth(s.noise(p, 30., 5., .7), .58, .68), .6))
    c = s.tone(c, hollow(s, .015, .35))
    c, g = dusted(s, c, s.line(s.noise(p, 21., 4., .6), .3, .22), p, up, .55)
    return s.surface(s.principled(c, g, s.bump(s.noise(s.stretch(uv, (4., 160., 1.)), 1., 4., .6), .0004, .6)))


def brass(s, key, rgb, rough, p, uv, a, b, up):
    """Lacquer has worn off where hands go. The rest turned brown, with spots."""
    tarnish = s.smooth(s.noise(p, 24., 6., .68), .36, .64)
    c = s.mix(rgb, (.105, .052, .020, 1.), s.mul(tarnish, .80))
    c = s.mix(c, (.045, .027, .014, 1.), s.mul(s.smooth(s.noise(p, 170., 4., .6), .60, .70), .7))
    c = s.tone(c, hollow(s, .012, .22))
    g = s.line(tarnish, .22, .15)
    c, g = dusted(s, c, g, p, up, .30)
    n = s.bump(s.noise(p, 45., 3., .5), .0005, .35)
    return s.surface(s.principled(c, g, s.bump(s.noise(p, 420., 3., .6), .00008, .6, n), Metallic=.94))


def enamel(s, key, rgb, rough, p, uv, a, b, up):
    """Glass on steel. Knocks at the rim left dark rusty chips with a pale edge."""
    xy = s.node('SeparateXYZ')
    s.plug(xy, 0, uv)
    away = xy.outputs[1]
    knocks = s.add(s.noise(p, 41., 4., .60), s.smooth(away, 0., .030, .185, -.10))
    chip, halo = s.smooth(knocks, .655, .668), s.smooth(knocks, .630, .652)
    c = s.tone(rgb, s.smooth(s.noise(p, 12., 4., .6), .3, .7, .82, 1.12))
    c = s.mix(c, (.34, .33, .29, 1.), s.mul(halo, .8 if key == 'enamel' else .2))
    c = s.mix(c, s.mix((.022, .015, .012, 1.), (.13, .045, .016, 1.), s.smooth(s.noise(p, 210., 3., .6), .45, .6)), chip)
    g = s.add(s.smooth(s.noise(p, 26., 5., .65), .35, .7, rough, rough+.26), s.mul(chip, .55))
    c, g = dusted(s, c, g, p, up, .42 if key == 'enamel' else .0)
    n = s.bump(s.noise(p, 34., 2., .5), .0005, .30)     # sprayed enamel is never quite flat
    return s.surface(s.principled(c, g, s.bump(chip, -.0004, 1., n), Specular_IOR_Level=.55))


def leather(s, key, rgb, rough, p, uv, tone, hue, up):
    """Calf or vellum with rubbed corners."""
    f = SHARED/'leather'
    at = s.stretch(uv, (3.2, 3.2, 1.))
    grain = s.node('RGBToBW')
    s.plug(grain, 0, s.photo(f/'diff.jpg', at, True))
    c = s.tone(rgb, s.smooth(tone, 0., 1., .72, 1.25))
    pale = key == 'vellum'      # vellum is smooth and even, calf is stained
    c = s.tone(c, s.smooth(s.noise(uv, 9., 5., .65, .4), .28, .72, .80 if pale else .52, 1.10 if pale else 1.32))
    c = s.tone(c, s.smooth(grain.outputs[0], .02, .30, .93 if pale else .80, 1.05 if pale else 1.18))
    e = s.node('AmbientOcclusion', samples=4, inside=True, only_local=True)
    s.plug(e, 'Distance', .006)
    rubbed = s.mul(s.smooth(e.outputs['AO'], .45, .80, 1., 0.), s.smooth(s.noise(p, 70., 5., .7), .38, .60))
    c = s.mix(c, (.36, .20, .10, 1.) if key != 'vellum' else (.22, .13, .06, 1.), s.mul(rubbed, .75))
    c = s.tone(c, hollow(s, .008, .40))
    g = s.add(s.line(s.photo(f/'rough.jpg', at), .35, rough-.18), s.smooth(s.noise(uv, 14., 4., .6), .3, .7, -.06, .14))
    c, g = dusted(s, c, g, p, up, .20)
    n = s.bump(grain.outputs[0], .0005, .6)
    r = s.node('Bevel', samples=4)
    s.plug(r, 'Radius', .0016)
    s.plug(r, 'Normal', n)
    return s.surface(s.principled(c, g, r.outputs[0], Specular_IOR_Level=.42))


def edges(s, key, rgb, rough, p, uv, tone, hue, up):
    """Hundreds of cut leaves, browner outside than inside."""
    leaves = s.noise(s.stretch(uv, (5., 2600., 1.)), 1., 3., .7)
    groups = s.noise(s.stretch(uv, (2., 260., 1.)), 1., 3., .6)
    c = s.tone(rgb, s.mul(s.smooth(leaves, .30, .70, .60, 1.18), s.smooth(groups, .32, .68, .70, 1.12)))
    c = s.tone(c, s.smooth(s.noise(p, 28., 4., .6), .3, .7, .72, 1.1))
    return s.surface(s.principled(s.tone(c, hollow(s, .008, .45)), .9, s.bump(leaves, .0004, .8), Specular_IOR_Level=.2))


def paper(s, key, rgb, rough, p, uv, tone, hue, up):
    """Rag paper. The printed pages are scans of a real flower book from 1806."""
    if key == 'sheet':
        c = s.tone(rgb, s.smooth(tone, 0., 1., .30, 1.05))
    else:
        c = s.photo(ASSETS/f'{key}.jpg', uv, True)
        c = s.mix(c, c, .35, 'MULTIPLY')
    c = s.tone(c, s.smooth(s.noise(p, 30., 5., .6), .3, .7, .88, 1.05))
    n = s.bump(s.noise(p, 55., 4., .55), .0012, .35)
    base = s.principled(s.tone(c, hollow(s, .006, .60)), .88, s.bump(s.noise(p, 700., 2., .5), .00008, .7, n), Specular_IOR_Level=.22)
    through = s.node('BsdfTranslucent')
    s.plug(through, 'Color', s.mix(c, (1., .82, .56, 1.), 1., 'MULTIPLY'))
    m = s.node('MixShader')
    for i, v in enumerate((.26, base, through.outputs[0])):
        s.plug(m, i, v)
    return s.surface(m.outputs[0])


def plain(s, key, rgb, rough, p, uv, a, b, up):
    """Cloth cable, ribbon, bakelite and the horn of the spectacles."""
    if key == 'cable':
        braid = s.noise(s.stretch(uv, (6., 620., 1.)), 1., 2., .5)
        c = s.tone(rgb, s.smooth(braid, .35, .65, .55, 1.5))
        return s.surface(s.principled(c, rough, s.bump(braid, .0006, 1.), Specular_IOR_Level=.2, Sheen_Weight=.25))
    if key == 'glasses':
        return s.surface(s.principled(rgb, .28, Metallic=.7))
    c = s.tone(rgb, s.smooth(s.noise(p, 90., 4., .6), .3, .7, .75, 1.2))
    return s.surface(s.principled(c, rough, s.bump(s.noise(p, 300., 3., .6), .0001, .6)))


PAINT = {'bronze': brass, 'wicker': wicker, 'ebon': ebony, 'brass': brass, 'enamel': enamel, 'white': enamel, 'edges': edges, 'cable': plain, 'ribbon': plain, 'title': plain, 'black': plain, 'glasses': plain}


def bulb():
    """Pearl glass. The light itself is a lamp in daylight.py, so the glass lets its rays through."""
    from shade import Shade
    s = Shade('Hall | small bulb')
    glow = s.node('Emission')
    s.plug(glow, 'Color', (1., .62, .30, 1.))
    s.plug(glow, 'Strength', 16.)
    m = s.node('MixShader')
    for i, v in enumerate((s.node('LightPath').outputs['Is Camera Ray'], s.node('BsdfTransparent').outputs[0], glow.outputs[0])):
        s.plug(m, i, v)
    return s.surface(m.outputs[0])


def lens():
    from shade import Shade
    s = Shade('Hall | small lens')
    f = s.node('Fresnel')
    s.plug(f, 'IOR', 1.5)
    m = s.node('MixShader')
    clear = s.node('BsdfTransparent')
    s.plug(clear, 'Color', (.94, .96, .94, 1.))
    for i, v in enumerate((f.outputs[0], clear.outputs[0], s.principled((.9, .9, .9, 1.), .03, Metallic=1.))):
        s.plug(m, i, v)
    return s.surface(m.outputs[0])
