"""Where and when everything happens. Plain numpy, so sound and checks can read it without Blender.
Units: 1 unit = 10 cm of the real model. The map is a disc of radius 40 around (0,0). z is up. 24 fps, 1080 frames, loop."""
import numpy as np
from math import *
FPS, NF, R_MAP = 24, 1080, 40.0
TREE, LAKE, SHOP, CLOCK = np.array([-19., -13., 0]), np.array([-15., 15., 0]), np.array([9., 21., 0]), np.array([0., 0., 0])
# ---- seconds of the beats. Sound and picture both read these.
T = dict(pull=2.0, trunk0=3.1, trunk1=5.9, tiers0=3.4, tiers1=6.7, candles0=6.3, candles1=7.7, star=7.9, drop=8.25, spiral1=9.55, road1_end=11.15,
         flake0=11.4, flake1=13.4, palace0=13.1, palace1=15.5, lake_leave=16.7, road2_end=19.2,
         shop0=19.2, shop1=21.5, win0=21.2, win1=23.4, train0=24.7, train1=31.0,
         tower0=31.1, tower1=33.0, strike0=33.15, strike1=34.65, ramp0=33.5, ramp1=34.9, launch=35.0, takeoff=35.8, high=39.6,
         plaque0=40.1, plaque1=41.05, letters0=40.75, letters1=41.5, iris0=42.95, iris1=43.9, end=45.0)
SWAP = 1004      # from this frame on the finale plays at the Great Tree in a small copy of plaque and rim (see finale.py)
SMALL = .175     # scale of that copy
Z_PLAQUE = 5.4   # height of the small copy above the Great Tree place
# ---- easing
def cl(x, a=0., b=1.): return min(max(x, a), b)
def lin(t, a, b): return cl((t - a) / (b - a))
def ease(t, a=0., b=1.): x = lin(t, a, b); return x * x * x * (x * (6 * x - 15) + 10)
def lock(t, a=0., b=1., k=1.35, n=.10):
    """A part that swings into place, passes the end a little and locks with a small shudder."""
    x = lin(t, a, b)
    if x >= 1: return 1 + n * .0
    y = 1 - (1 - x) ** 3 * (1 + 0 * x); s = sin(min(x / .72, 1) * pi / 2) ** 2 if x < .72 else 1 + n * sin((x - .72) / .28 * pi * 2) * (1 - (x - .72) / .28) * .5
    return s
def tick(t, per=.25, frac=.35):
    """Time that moves in clock ticks: it stands still, then jumps ahead by one period with a soft start and stop."""
    n = floor(t / per); x = (t / per - n); return (n + ease(x, 1 - frac, 1)) * per
# ---- the road. Three pieces of gold road and one railway.
def catmull(P, n=60):
    P = np.array(P, float); Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); out = []
    for i in range(1, len(Q) - 2):
        a, b, c, d = Q[i - 1:i + 3]; u = np.linspace(0, 1, n, endpoint=False)[:, None]
        out.append(.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u ** 2 + (3 * b - a - 3 * c + d) * u ** 3))
    return np.vstack(out + [P[-1:]])
class Path:
    def __init__(s, P):
        s.p = catmull(P); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(s.p, axis=0), axis=1))]; s.len = d[-1]; s.d = d
    def at(s, q):      # q in units along the path
        return np.array([np.interp(q, s.d, s.p[:, k]) for k in range(s.p.shape[1])])
    def dir(s, q, e=.25):
        v = s.at(min(q + e, s.len)) - s.at(max(q - e, 0)); return v / (np.linalg.norm(v) + 1e-9)
ROAD1 = Path([(-17.55, -10.3), (-14.6, -6.6), (-16.6, -2.2), (-20.6, 1.6), (-18.4, 5.4), (-15.6, 7.2)])
ROAD2 = Path([(-7.2, 17.6), (-3.4, 14.8), (.2, 15.6), (3.6, 17.2), (9., 17.4), (14.5, 17.3), (18.2, 16.0)])
RAIL = Path([(13.0, 18.6), (17.5, 17.2), (21.8, 13.4), (24.9, 8.), (26.2, 1.6), (25.4, -5.0), (22.2, -10.6), (17.0, -14.6), (11., -16.4), (5.4, -15.0)])
ROAD3 = Path([(5.4, -15.0), (2.2, -12.2), (2.6, -8.6), (.4, -5.6), (0., -3.4)])
RAIL_Z = 2.2      # height of the rails on the viaduct
def road_dist(x, y):
    """Distance to the nearest road or railway, for arrays."""
    d = np.full(np.shape(x), 1e9)
    for p in (ROAD1, ROAD2, RAIL, ROAD3):
        for q in p.p[::6]: d = np.minimum(d, (x - q[0]) ** 2 + (y - q[1]) ** 2)
    return np.sqrt(d)
FLAT = [(TREE, 4.5, 11), (LAKE, 9.6, 13.5), (SHOP, 8, 12), (CLOCK, 5, 10)]      # centre, radius that is level, radius where the hills are full
def height(x, y):
    """Height of the snowy land. Level at the places and along the roads, hills between them, small mountains near the rim."""
    x, y = np.asarray(x, float), np.asarray(y, float); r = np.hypot(x, y)
    n = np.sin(x * .33 + 1.3 * np.sin(y * .21)) * np.cos(y * .29 + 1.1 * np.sin(x * .17 + 2)) + .45 * np.sin(x * .81 + y * .53 + 1) * np.cos(y * .77 - x * .31)
    h = .75 * np.clip(n + .35, 0, 3) ** 1.2; ridge = np.abs(np.sin(x * .42 + 2 * np.sin(y * .23)) * np.cos(y * .47 + 1.7 * np.sin(x * .19))) ; m = np.clip((r - 31) / 4, 0, 1) * np.clip((39.0 - r) / 2.6, 0, 1); m = m * m * (3 - 2 * m) * np.clip((17 - x + .25 * np.abs(y)) / 7, 0, 1)      # no mountains in the east, the camera rides there beside the train
    h = h + m * (1.0 + 2.6 * (1 - ridge) ** 1.5)
    for c, a, b in FLAT: q = np.clip((np.hypot(x - c[0], y - c[1]) - a) / (b - a), 0, 1); h = h * q * q * (3 - 2 * q)
    q = np.clip((road_dist(x, y) - .7) / 3.2, 0, 1); return h * q * q * (3 - 2 * q)
# ---- the bauble
RB = .2                              # radius
Z_POIN = .60                         # height of the bauble's centre at frame 0, in the poinsettia on the closed medallion
Z_TOP = 5.45                         # its height when the trunk is up
TREE_TIERS = 11
def loop_t(f):
    """Seconds as the Great Tree sees them: the last frames of the film are the seconds before 0."""
    return f / FPS - 45. if f >= SWAP else f / FPS
def trunk(t): return Z_POIN + (Z_TOP - Z_POIN) * (.06 * ease(t, T['trunk0'], T['trunk0'] + .5) + .94 * ease(t, T['trunk0'] + .35, T['trunk1']))
def garland(u):
    """The gold garland that is also a rail: u 0 at the top of the tree, 1 on the ground at the start of the road. Returns the centre line on which the bauble rolls."""
    a1 = atan2(ROAD1.p[0][1] - TREE[1], ROAD1.p[0][0] - TREE[0]); turns = 3.25; a = a1 - (1 - u) * turns * 2 * pi; z = (Z_TOP - .55) * (1 - u) ** 1.02 + .0; R1 = hypot(*(ROAD1.p[0] - TREE[:2])); r = .55 + (R1 - .55) * u ** .92
    return TREE + np.array([r * cos(a), r * sin(a), z + .06])
LAKE_TRACK = 6.6      # radius of the engraved track on the ice that the bauble follows
def bauble(f):
    """Centre of the bauble at frame f."""
    t = loop_t(f)
    if t <= T['drop']: return np.array([TREE[0], TREE[1], trunk(t)])
    if t <= T['spiral1']:
        x = lin(t, T['drop'], T['spiral1']); u = x ** 1.7 * .9 + .1 * x; p = garland(u); p[2] += RB * .9 + .55 * max(0, 1 - x / .12) ; return p
    if t <= T['road1_end']:
        q = ROAD1.len * (1.35 * lin(t, T['spiral1'], T['road1_end']) - .35 * lin(t, T['spiral1'], T['road1_end']) ** 2) / 1.0; q = min(q, ROAD1.len); p = ROAD1.at(q); return np.array([p[0], p[1], RB + .08])
    if t <= T['lake_leave']:
        a0 = atan2(ROAD1.p[-1][1] - LAKE[1], ROAD1.p[-1][0] - LAKE[0]); a1 = atan2(ROAD2.p[0][1] - LAKE[1], ROAD2.p[0][0] - LAKE[0]); x = lin(t, T['road1_end'], T['lake_leave']); a = a0 + (a1 - a0) % (2 * pi) * (.75 * x + .25 * x ** 4)
        r = LAKE_TRACK + (hypot(*(ROAD1.p[-1] - LAKE[:2])) - LAKE_TRACK) * (1 - ease(x, 0, .12)) + (hypot(*(ROAD2.p[0] - LAKE[:2])) - LAKE_TRACK) * ease(x, .88, 1); return LAKE + np.array([r * cos(a), r * sin(a), RB + .04])
    if t <= T['train0']:
        x = lin(t, T['lake_leave'], T['road2_end']); q1 = 15.4; q = q1 * (x * x * (3 - 2 * x)) if t < T['road2_end'] else q1 + (ROAD2.len - .6 - q1) * lin(t, T['road2_end'], T['train0'] - .15) ** 1.0; p = ROAD2.at(q); return np.array([p[0], p[1], RB + .08])
    if t <= T['train1'] + .05:
        p = train_at(f, CUP); q = ease(t, T['train0'], T['train0'] + .7); a = ROAD2.at(ROAD2.len - .6); a = np.array([a[0], a[1], RB + .08]); return a * (1 - q) + p * q + np.array([0, 0, .9 * sin(pi * q)])
    if t <= T['launch'] - .9:
        x = lin(t, T['train1'], 32.5); q = ROAD3.len * (1 - (1 - x) ** 1.8); p = ROAD3.at(q); z = RAIL_Z * (1 - ease(x, 0, .35)); return np.array([p[0], p[1], RB + .08 + z])
    if t >= T['launch'] - .4: return sleigh(f)[0] + np.array([0, 0, .55])
    return _to_sleigh(f, t)
def _to_sleigh(f, t):
    a = np.array([*ROAD3.at(ROAD3.len), RB + .08]); b = sleigh(f)[0] + np.array([0, 0, .55]); q = ease(t, T['launch'] - .9, T['launch'] - .4); return a * (1 - q) + b * q + np.array([0, 0, 1.2 * sin(pi * q)])
# ---- the train. The front of the engine is at arc length train_s(f) on RAIL.
CUP = 3.9      # the wagon with the gold cup for the bauble rides this far behind the front of the engine
def train_s(f): t = f / FPS; return 4.4 + (RAIL.len - 5.0) * (.82 * lin(t, T['train0'], T['train1']) + .18 * ease(t, T['train0'], T['train1']))
def rail_z(q): return RAIL_Z * ease(q, 2.0, 9.5) * (1 - 0 * q)
def train_at(f, back=0.):
    q = max(train_s(f) - back, 0); p = RAIL.at(q); return np.array([p[0], p[1], rail_z(q) + RB + .42])
# ---- the sleigh. Position, forward direction and roll.
RAMP = Path([(3.4, 1.2, .35), (1.6, 2.6, .5), (-.6, 4.4, 1.1), (-2.6, 6.2, 2.5), (-3.9, 7.4, 4.4)])      # line of the launch ramp, it starts beside the tower
FLY = Path([tuple(RAMP.p[-1]), (-5.3, 9.6, 6.5), (-5.0, 13.4, 7.9), (-2.0, 16.6, 8.7), (2.6, 17.3, 9.3), (7.2, 15.2, 9.9), (10.6, 11.0, 11.2), (12.2, 5.2, 14.0), (11.4, -.8, 19.5), (8.0, -5.4, 28.), (2.5, -7.0, 40.), (-4., -4., 56.), (-6., 4., 76.), (0., 10., 98.), (14, 12, 122)])
_FV = np.array([(0, 21.), (.25, 14.), (.6, 10.5), (1.9, 11.), (2.4, 14.), (3.0, 26.), (3.8, 44.), (4.6, 50.), (9, 50.)])      # seconds after takeoff, speed
_FT = np.arange(0, 9, .005); _FQ = np.cumsum(np.interp(_FT, _FV[:, 0], _FV[:, 1])) * .005
def sleigh(f):
    t = f / FPS
    if t < T['takeoff']: q = RAMP.len * lin(t, T['launch'], T['takeoff']) ** 1.55; return RAMP.at(q), RAMP.dir(q)
    q = min(float(np.interp(t - T['takeoff'], _FT, _FQ)), FLY.len - .1); return FLY.at(q), FLY.dir(q, .8)
# ---- camera
def smooth(A, s):
    n = int(4 * s) + 1; k = np.exp(-(np.arange(-n, n + 1) / s) ** 2 / 2); k /= k.sum(); P = np.pad(A, ((n, n), (0, 0)), 'edge'); return np.stack([np.convolve(P[:, j], k, 'valid') for j in range(A.shape[1])], 1)
def pchip(t, V, x):
    t, V, x = np.array(t, float), np.array(V, float), np.asarray(x, float); h = np.diff(t)[:, None]; d = np.diff(V, axis=0) / h; m = np.zeros_like(V); w1, w2 = 2 * h[1:] + h[:-1], h[1:] + 2 * h[:-1]; ok = d[:-1] * d[1:] > 0
    with np.errstate(divide='ignore', invalid='ignore'): m[1:-1] = np.where(ok, (w1 + w2) / (w1 / d[:-1] + w2 / d[1:]), 0)
    m[0], m[-1] = d[0], d[-1]; i = np.clip(np.searchsorted(t, x) - 1, 0, len(t) - 2); u = ((x - t[i]) / (t[i + 1] - t[i]))[:, None]; H = h[i]
    return V[i] * (1 + 2 * u) * (1 - u) ** 2 + m[i] * H * u * (1 - u) ** 2 + V[i + 1] * u * u * (3 - 2 * u) + m[i + 1] * H * u * u * (u - 1)
def pol(c, az, dist, z): return [c[0] + dist * cos(radians(az)), c[1] + dist * sin(radians(az)), z]
def cam_keys():
    """(seconds, eye, target, lens in mm, blur, focus point). blur is the size of far lights in percent of the picture width. camera() turns it into an f-number."""
    P0 = [TREE[0], TREE[1], Z_POIN]; X = TREE; K = []; k = lambda t, e, g, l, n, fo=None: K.append((t, *e, *g, l, n, *(fo or g)))
    B = lambda t: list(bauble(t * FPS))
    # the finale at small scale is written as seconds before 0
    k(-5.6, [X[0], X[1] - .0175, Z_PLAQUE + 113 * SMALL], [X[0], X[1], Z_PLAQUE], 24, .10); k(-3.5, [X[0], X[1] - .0175, Z_PLAQUE + 106 * SMALL], [X[0], X[1], Z_PLAQUE], 24, .10); k(-2.3, [X[0], X[1] - .0175, Z_PLAQUE + 98 * SMALL], [X[0], X[1], Z_PLAQUE], 24, .10); k(-1.55, [X[0], X[1] - .12, 13.4], [X[0], X[1], 1.4], 26, .5, P0); k(-1.05, [X[0] - .03, X[1] - .38, 6.2], [X[0], X[1], .9], 32, 1., P0); k(-.70, pol(X, -98, 1.30, 3.5), P0, 46, 2.2, P0)
    PF = [P0[0], P0[1] - .10, P0[2] + .04]; PT = [P0[0], P0[1], P0[2] + .03]; k(-.25, pol(X, -97, 2.86, 1.40), PT, 80, 4.2, PF)
    k(.0, pol(X, -96.1, 2.745, 1.25), PT, 82, 4.6, PF); k(.7, pol(X, -91, 2.42, 1.24), PT, 84, 4.8, PF); k(1.4, pol(X, -82, 2.08, 1.27), PT, 84, 4.8, PF); k(1.95, pol(X, -76, 2.00, 1.42), PT, 80, 4.2, PF); k(2.3, pol(X, -74.5, 2.3, 2.1), PT, 64, 2.6, PF)
    k(3.0, pol(X, -73, 4.0, 5.9), [X[0], X[1], .42], 38, 1.); k(3.9, pol(X, -66, 8.6, 6.6), [X[0], X[1], 1.0], 34, 1.); k(5.6, pol(X, -54, 13.4, 4.7), [X[0], X[1], 2.55], 35, 1.4); k(6.7, pol(X, -47, 14.4, 4.1), [X[0], X[1], 3.0], 36, 1.6); k(7.9, pol(X, -40, 14.0, 3.9), [X[0], X[1], 3.12], 37, 1.6); k(8.5, pol(X, -33, 12.8, 4.3), [X[0], X[1], 3.1], 36, 1.4)
    k(9.2, pol(X, 5, 8.0, 3.2), B(9.35), 28, .9); k(9.9, [-14.5, -9.5, 2.4], B(10.2), 24, .7); k(10.5, [-15.6, -.5, 5.0], B(10.9), 24, .6)
    L = LAKE; k(11.2, [L[0], L[1] - 2.2, 19.], [L[0], L[1], 0], 32, .5); k(12.7, [L[0] + .6, L[1] - 3.6, 16.2], [L[0], L[1], 0], 34, .6); k(14.0, pol(L, -76, 13., 8.6), [L[0], L[1], 1.4], 38, 1.1); k(15.4, pol(L, -58, 14.6, 3.4), [L[0], L[1], 2.5], 42, 1.5); k(16.6, pol(L, -38, 14.2, 3.2), [L[0], L[1], 2.6], 40, 1.5)
    k(17.4, [-3.6, 8.2, 4.8], [-3.0, 15.0, .4], 26, .7); k(18.2, [1.0, 9.5, 5.4], [5., 17.5, .6], 24, .7)
    S = SHOP; k(19.1, [S[0] - .5, S[1] - 12.5, 8.6], [S[0], S[1] - 1.8, .3], 30, .8); k(20.6, [S[0] - 3.4, S[1] - 14.0, 4.2], [S[0] - .3, S[1], 1.7], 36, 1.2); k(21.9, [S[0] - 3.2, S[1] - 13.2, 2.5], [S[0] - .2, S[1], 2.12], 40, 1.4); k(23.0, [S[0] - .9, S[1] - 7.7, 1.85], [S[0] - .1, S[1], 1.62], 44, 2.2, [S[0] - .3, S[1] - .8, 1.4])
    k(24.0, [S[0] + 1.5, S[1] - 7.0, 1.72], [S[0] + 2.0, S[1], 1.5], 44, 2.2, [S[0] + 1.8, S[1] - .8, 1.4]); k(24.75, [S[0] + 5.2, S[1] - 7.5, 1.9], [S[0] + 6.4, S[1] - 2.2, .9], 38, 1.8)
    k(25.1, [20.4, 13.87, 2.74], [17.64, 17.3, 1.52], 35, 1.8)      # over the railing at the start of the line
    # the train: first beside the driving wheels, then ahead of the engine with the arches rising in front of the lens. a is the distance ahead of the engine's front, o sideways, z over the rails, ga the point looked at
    for t, a, o, z, ga, gz, l, n in ((25.75, 2.4, 5.2, .9, -1.3, .45, 36, 1.8), (26.35, .5, 3.4, .28, -1.3, .30, 38, 2.0), (27.0, -.5, 2.75, .16, -1.7, .26, 40, 2.2), (27.55, .8, 2.7, .10, -1.2, .30, 38, 2.1), (28.1, 2.9, 2.45, -.05, -.6, .36, 36, 1.9), (28.8, 3.5, 2.2, .10, -.4, .34, 36, 1.9), (29.45, 3.3, 2.7, .55, -.6, .28, 36, 1.8), (30.1, 2.5, 4.4, 1.6, -1.6, .15, 33, 1.4)):
        q = train_s(t * FPS); u = min(q + a, RAIL.len); p = RAIL.at(u); d = RAIL.dir(u); e = p + np.array([-d[1], d[0]]) * o; g = RAIL.at(min(max(q + ga, 0), RAIL.len)); k(t, [e[0], e[1], rail_z(q) + z], [g[0], g[1], rail_z(q) + gz], l, n)
    C = CLOCK; k(31.0, [7.6, -17.5, 5.2], [1.6, -8., 1.4], 28, .8); k(31.9, pol(C, -76, 14.2, 2.6), [0, 0, 2.9], 28, 1.1); k(33.2, pol(C, -98, 11.6, 2.5), [0, 0, 4.5], 29, 1.5); k(34.4, pol(C, -122, 11.6, 3.0), [-.4, 1.0, 4.4], 28, 1.4)
    # the camera flies on the left side of the team: a ahead of the sleigh, o to the left, u up, then the point it looks at (ahead, up), lens and blur
    k(34.95, [-8.4, -3.4, 2.3], [-.4, 3.2, 2.1], 29, 1.3); p, d = sleigh(35.35 * FPS); k(35.35, [-8.3, 2.7, 2.5], list(p + d * 1.8 + np.array([0, 0, .5])), 32, 1.6); p, d = sleigh(35.62 * FPS); k(35.62, [-7.7, 5.7, 3.3], list(p + d * 1.9 + np.array([0, 0, .5])), 33, 1.7)
    G_ = [(35.88, 3.9, 3.5, -.75, 2.1, .55, 33, 1.8), (36.2, 4.0, 3.4, -.45, 2.2, .5, 34, 2.0), (36.7, 3.2, 3.4, .0, 2.1, .5, 35, 2.1), (37.3, 1.7, 3.6, .45, 1.4, .5, 35, 2.0), (37.8, .2, 4.2, 1.1, .8, .45, 34, 1.8), (38.2, -1.4, 5.4, 2.6, 1.0, .4, 30, 1.4), (38.55, -1.8, 7.0, 6.5, 1.4, .3, 27, .9)]
    gt = [q[0] for q in G_]; gv = np.array([q[1:] for q in G_])
    for t in np.r_[np.arange(35.88, 38.5, .11), 38.55]:
        a, o, u, ga, gz, l, n = pchip(gt, gv, [t])[0]; p, d = sleigh(t * FPS); h = np.array([d[0], d[1], 0.]) / (hypot(d[0], d[1]) + 1e-6); w = np.array([-h[1], h[0], 0.]); e = p + d * a + w * o + np.array([0, 0, u]); g = p + d * ga + np.array([0, 0, gz]); k(float(t), list(e), list(g), l, n)
    k(39.1, [6.5, -5., 52.], [2.5, .5, 8.], 25, .3); k(39.75, [1.2, -2.2, 92.], [.3, .2, 0], 24, .14); k(40.3, [0, -.1, 109.], [0, 0, 0], 24, .10); k(41.4, [0, -.1, 106.], [0, 0, 0], 24, .10); k(42.7, [0, -.1, 98.], [0, 0, 0], 24, .10); k(46, [0, -.1, 88.], [0, 0, 0], 24, .10)
    return sorted(K)
def hand(f):
    """Slight weight of a hand on the camera, six slow waves between -1 and 1 that close after 45 seconds and are zero at frame 0."""
    return np.array([sum(a * (sin(2 * pi * n * f / NF + p) - sin(p)) for n, a, p in ((11 + k * 3, .5, k * 1.7), (23 + 2 * k, .32, 1 + k), (41 + k * 5, .18, 2.2 * k))) * .8 for k in range(6)])
def camera(sub=1):
    """Arrays for frames 0 to NF (exclusive) times sub: eye 3, target 3, lens, f-number, focus distance."""
    K = cam_keys(); f = np.arange(NF * sub) / sub; g = np.arange(-6 * FPS * sub, 45 * FPS * sub) / sub / FPS; o = 6 * FPS * sub
    A_ = smooth(pchip([k[0] for k in K], np.array([k[1:] for k in K]), g), 3.2 * sub); A = np.array([A_[i + o] if fr < SWAP else A_[i + o - NF * sub] for i, fr in enumerate(f)])
    for i, fr in enumerate(f):      # just after the swap the small camera copies the big one, so the change of scale cannot be seen
        if SWAP <= fr < SWAP + 24:
            w = ease(fr, SWAP + 4, SWAP + 24); b = A_[i + o].copy(); c = TREE + [0, 0, Z_PLAQUE]; b[:3] = c + b[:3] * SMALL; b[3:6] = c + b[3:6] * SMALL; b[8:11] = c + b[8:11] * SMALL; A[i] = b * (1 - w) + A[i] * w
    c0 = np.array([-19.29206, -15.72324, 1.25044, -19., -13., .62995, 81.85032]); e0 = c0 - A[0, :7]      # frame 0 is exactly the approved picture
    for i, fr in enumerate(f): x = min(fr, NF - fr); A[i, :7] += e0 * (1 - ease(x, 0, 14))
    w = np.array([hand(fr) for fr in f]) * (np.array([1 - ease(fr / FPS, 38.3, 39.3) if fr < SWAP else ease(fr / FPS, 43.3, 44.2) for fr in f]))[:, None]; dst = np.linalg.norm(A[:, 3:6] - A[:, :3], axis=1)[:, None]; A[:, :3] += w[:, :3] * dst * .0030; A[:, 3:6] += w[:, 3:] * dst * .0026
    foc = np.linalg.norm(A[:, 8:11] - A[:, :3], axis=1); A[:, 7] = A[:, 6] ** 2 / (360 * np.maximum(A[:, 7], .02) * foc); return np.c_[A[:, :8], foc]
def fog(f):
    """Distance where the night air starts and the distance over which it thickens."""
    t = f / FPS; hi = ease(t, 38.1, 39.5) if f < SWAP else 0; return 9 + 400 * hi, 34 + 4000 * hi
SHOW = dict(land=[(0, 1080)], tree=[(0, 330), (840, 1080)], lake=[(200, 480), (700, SWAP)], shop=[(380, SWAP)], train=[(410, SWAP)], midnight=[(560, SWAP)], finale=[(926, 1080)])      # frames in which each part is on. A part may only switch while the camera does not see its place
def shown(part, f): return any(a <= f < b for a, b in SHOW.get(part, [(0, NF)]))
if __name__ == '__main__':
    A = camera(); v = np.linalg.norm(np.diff(A[:, :3], axis=0), axis=1) * FPS
    for s in np.arange(0, 45, 1.5): i = int(s * FPS); print(f'{s:5.1f}', np.round(A[i], 2), 'v', round(v[min(i, len(v) - 1)], 1), 'b', np.round(bauble(i), 2))
    cl_ = A[:, 2] - height(A[:, 0], A[:, 1]); print('lowest clearance', cl_.min(), 'at', cl_.argmin(), 'seam', A[0, :3] - A[-1, :3], 'swap', A[SWAP - 1], A[SWAP])
    print('roads', ROAD1.len, ROAD2.len, RAIL.len, ROAD3.len, RAMP.len, FLY.len)
