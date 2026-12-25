"""Camera path for the whole shot, third version: from the ring down to the terrace. Run with system Python.
Writes work/cam.npy: x y z yaw pitch roll lens focus fstop, 4 samples per frame.

This one flies like a helicopter or a crane with a steady head, not like a racing drone:
1. The flight is one smooth curve. The curve and the speed are planned apart, so the speed never sags at a waypoint.
2. The operator looks at things and not along the flight. The head can point sideways or backwards while the craft moves.
3. The horizon stays level. There is no lean into turns and only a trace of movement from the air."""
import numpy as np, sys
from scipy.interpolate import PchipInterpolator, CubicSpline
from scipy.ndimage import gaussian_filter1d
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); import layout as L
SUB = 4; N = L.NF; DT = 1 / (30 * SUB); END = N / 30
WAY = [     # second, position
 (0.0,  (-326.9, 142.3, 370.7)),     # over the lake on the ring, the same flight as 22 to 25 s of the first film
 (0.8,  (-351.8, 174.3, 364.9)),
 (1.6,  (-372.5, 209.7, 363.2)),
 (2.4,  (-390.3, 245.0, 362.4)),
 (2.85, (-398.5, 268.5, 363.8)),
 (3.25, (-399.5, 293.0, 365.5)),     # over the inner edge
 (3.7,  (-388.0, 322.0, 361.0)),
 (4.3,  (-356.0, 347.0, 346.0)),
 (5.0,  (-300.0, 352.0, 320.0)),     # a wide arc to the right, down through the middle of the ring
 (5.7,  (-240.0, 322.0, 291.0)),
 (6.4,  (-190.0, 268.0, 262.0)),
 (7.1,  (-152.0, 203.0, 235.0)),
 (7.8,  (-122.0, 136.0, 210.0)),
 (8.45, ( -94.0,  75.0, 188.0)),
 (9.05, ( -61.0,  28.0, 169.0)),
 (9.55, ( -30.0,   5.0, 156.0)),     # in under the petals
 (10.0, ( -11.0,   0.2, 144.5)),
 (10.5, (  -5.2,    .6, 126.0)),
 (11.3, (  -3.0,   1.0,  88.0)),
 (12.1, (  -3.4,    .4,  50.0)),
 (12.9, (  -5.6,  -4.0,  22.0)),
 (13.6, ( -12.5, -21.5,  10.4)),     # out through the gate
 (14.4, ( -25.0, -58.0,   7.2)),
 (15.3, ( -37.0, -97.0,   5.3)),
 (16.3, ( -41.5,-136.0,   4.8)),
 (17.2, ( -38.0,-168.0,   5.4)),
 (18.0, ( -27.0,-195.0,   5.6)),
 (18.8, ( -11.5,-228.0,   4.5)),
 (19.6, (   2.0,-265.0,   4.9)),     # under the bridge
 (20.4, (   9.5,-303.0,   8.0)),
 (21.1, (   8.0,-341.0,  15.5)),
 (21.6, (   4.5,-367.0,  21.5)),     # backwards through the flower ring
 (22.3, (    .0,-407.0,  30.0)),     # low for a moment longer, so the ring frames the tower
 (23.0, (  -5.0,-446.0,  43.0)),
 (23.7, ( -23.0,-481.0,  69.0)),     # climbing round the terrace tower, which slides across the city and covers the sun
 (24.4, ( -55.0,-501.0,  97.0)),
 (25.05,( -90.0,-497.0, 121.0)),
 (25.55,(-111.0,-481.0, 137.5)),
 (26.0, (-116.0,-461.0, 147.0)),     # above the terrace, coming in from behind
 (26.45,(-105.0,-447.0, 148.5)),
 (26.95,( -86.5,-439.0, 145.4)),
 (27.5, ( -70.5,-434.4, 142.1)),     # down beside the couple
 (28.05,( -63.3,-432.7, 140.6)),     # flowers pass close to the lens
 (28.7, ( -61.2,-432.0, 140.2)),     # and clear the view of the couple on the last hit of the music
 (30.0, ( -59.7,-431.1, 140.15)),
 (31.0, ( -59.0,-430.7, 140.1)),
]
# What the operator watches: (second when the view starts to move there, how long that takes, what, way round).
# what is ('at', x, y, z) a point | ('off', x, y, z, degrees) beside a point | ('dir', yaw, pitch) | ('ring',) the recorded view over the lake. way round is 1 for right, -1 for left, 0 for the short way
LOOK = [
 (0.0, 0.0, ('ring',), 0),
 (2.2, 1.9, ('dir', 22, -15), 1),               # over the edge: the city lies far below
 (3.0, 5.0, ('at', 0, 0, 186), 1),              # one long turn across the whole city until the tower stands in the middle
 (8.0, 1.6, ('dir', 90, -26), 0),               # into the opening under the petals
 (9.15,1.7, ('dir', 112, -64), 1),              # straight down the garden shaft
 (10.4,2.6, ('dir', 196, -60), 1),              # it turns slowly while we fall
 (11.8,2.0, ('dir', 206, -4), 1),               # the forest floor, then the gate
 (13.4,2.0, ('dir', 181, 3), 0),                # along the canopy
 (14.7,7.0, ('at', -4, 0, 78), -1),             # one long turn left: canopy, canal, garden towers, and back to the tower as we pass under the bridge
 (22.3,1.9, ('off', 0, 0, 118, -14), 0),        # toward the sun, where the stem of the terrace comes into the picture
 (23.95,2.4, ('off', 0, 0, 95, 13), 0),          # with the stem across the city to the mountains on the right
 (25.95,2.5, ('dir', 8.3, 6.1), 0),              # back to the picture that opened the first film
]
RING = [(0, -34.9, -13.0), (.4, -29.6, -10.4), (.8, -25.4, -7.6), (1.2, -21.8, -6.0), (1.6, -18.2, -4.8), (2.0, -15.4, -4.2), (2.4, -13.4, -4.2), (3.0, -12.0, -4.6), (30, -12, -4.6)]
LENS = [(0, 22), (2.8, 23), (4.5, 25), (7.0, 29), (8.4, 27), (9.6, 22), (12, 21.5), (13.6, 23), (15.5, 26), (18, 27), (20.5, 24.5), (24, 23.5), (27, 24), (30, 24)]
FOCUS = [(0, 40), (2.6, 60), (4, 300), (7.5, 200), (9.2, 40), (10, 18), (11.5, 24), (12.8, 26), (14, 30), (15, 16), (16.6, 17), (18.4, 45), (20, 60), (22, 220), (26, 260), (28, 90), (29, 60), (30, 60)]
FSTOP = [(0, 5.6), (9, 5.6), (10, 4), (13, 4), (14.6, 2.8), (17, 2.6), (19, 4), (22, 5.6), (26, 5.6), (28, 4), (30, 4)]
u = np.arange((N + 1) * SUB) * DT; sm = lambda a, s: gaussian_filter1d(a, s / DT, axis=0, mode='nearest')
sst = lambda x: (lambda q: q * q * q * (q * (6 * q - 15) + 10))(np.clip(x, 0, 1)); ease = lambda x: (lambda q: .45 * (.5 - .5 * np.cos(np.pi * q)) + .55 * q * q * q * (q * (6 * q - 15) + 10))(np.clip(x, 0, 1))      # a little gentler at the peak than sst
def ext(f, s):     # mirror the ends through their values so smoothing does not flatten the start speed
    n = int(3 * s / DT) + 1; a = 2 * f[0] - f[1:n + 1][::-1]; b = 2 * f[-1] - f[-n - 1:-1][::-1]; return sm(np.concatenate([a, f, b]), s)[n:-n]
curve = lambda K, s: ext(PchipInterpolator(*zip(*K))(np.minimum(u, END)), s)
# 1. the flight: a smooth curve through the waypoints, then a speed plan along its length
tw = np.array([w[0] for w in WAY]); P = np.array([w[1] for w in WAY], float); q = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1)**.5)]; fine = np.linspace(0, q[-1], 60001); C3 = CubicSpline(q, P)(fine)
C3 = gaussian_filter1d(C3, 90, axis=0, mode='nearest'); C3[0], C3[-1] = P[0], P[-1]; s_ = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C3, axis=0), axis=1))]; sw = np.interp(q, fine, s_)
v = np.gradient(PchipInterpolator(tw, sw)(u), DT); v = np.maximum(ext(v, .55), .7); S = np.cumsum(v) * DT; S = (S - S[0]) * np.interp(END, tw, sw) / np.interp(END, u, S - S[0]); pos = ext(np.stack([np.interp(S, s_, C3[:, j]) for j in range(3)], 1), .22)
vel = np.gradient(pos, DT, axis=0); sp = np.linalg.norm(vel, axis=1)
# 2. the operator
def aim(w):
    if w[0] == 'dir': return np.full(len(u), float(w[1])), np.full(len(u), float(w[2]))
    if w[0] == 'ring': k = list(zip(*RING)); return PchipInterpolator(k[0], k[1])(np.minimum(u, 30)), PchipInterpolator(k[0], k[2])(np.minimum(u, 30))
    d = np.array(w[1:4], float) - pos; o = w[4] if w[0] == 'off' else 0      # 'off' keeps the point that many degrees to the side
    return np.degrees(np.unwrap(np.arctan2(d[:, 0], d[:, 1]))) + o, np.degrees(np.arctan2(d[:, 2], np.hypot(d[:, 0], d[:, 1])))
yaw = pit = None
for t0, dur, w, way in LOOK:
    a, b = aim(w)
    if yaw is None: yaw, pit = a, b; continue
    i0, i1 = int(t0 / DT), min(int((t0 + dur) / DT), len(u) - 1); k = ease((u - t0) / dur); g = a - yaw; m = g[(i0 + i1) // 2]; turn = -360 * np.round(m / 360)      # choose the way round at the middle of the move
    if way > 0 and m + turn < 0: turn += 360
    if way < 0 and m + turn > 0: turn -= 360
    yaw = yaw + (g + turn) * k; pit = pit + (b - pit) * k
yaw, pit = ext(yaw, .20), ext(pit, .20)
# 3. a level horizon, with a trace of air
turn_ = ext(np.gradient(yaw, DT), .5); roll = 1.6 * np.tanh(turn_ / 45)
def drift(seed, bands):
    """Uneven movement of the air: slow and wide, quick and tiny."""
    r = np.random.default_rng(seed); n = len(u); f = np.fft.rfftfreq(2 * n, DT); y = np.zeros(n)
    for f0, f1, a in bands: X = (r.normal(size=len(f)) + 1j * r.normal(size=len(f))) * ((f >= f0) & (f < f1)) / np.maximum(f, .05)**.8; z = np.fft.irfft(X)[:n]; y += z / z.std() * a
    return y
yaw = yaw + drift(1, [(.08, .35, .26), (.45, 1.4, .035)]); pit = pit + drift(2, [(.08, .35, .18), (.45, 1.4, .03)]); roll = roll + drift(3, [(.06, .3, .22)])
near = np.interp(u, [0, 3, 5, 9, 10, 13, 18, 22, 26, 30], [.12, .2, .4, .3, .08, .08, .1, .3, .10, .04]); pos = pos + np.stack([drift(7 + j, [(.10, .5, 1.0)]) for j in range(3)], 1) * near[:, None]
lens = curve(LENS, .4); foc = np.exp(curve([(a, np.log(b)) for a, b in FOCUS], .2)); fs = curve(FSTOP, .25)
out = np.c_[pos, yaw, pit, roll, lens, foc, fs]; Path('work').mkdir(exist_ok=True); np.save('work/cam.npy', out)
if __name__ == '__main__':
    vel = np.gradient(pos, DT, axis=0); sp = np.linalg.norm(vel, axis=1); ac = np.linalg.norm(np.gradient(sm(vel, .05), DT, axis=0), axis=1); vy, vp = np.gradient(yaw, DT), np.gradient(pit, DT)
    for s in np.arange(0, END, .5): i = int(s / DT); print(f'{s:4.1f}s pos {pos[i,0]:7.1f}{pos[i,1]:7.1f}{pos[i,2]:7.1f} yaw {yaw[i]:6.1f} pitch {pit[i]:5.1f} roll {roll[i]:5.1f} speed {sp[i]:5.1f} accel {ac[i]:5.1f} turn {vy[i]:6.1f} tilt {vp[i]:6.1f}')
    print('max speed', sp.max().round(1), 'max accel', ac.max().round(1), 'at', u[ac.argmax()].round(2), 'max turn', abs(vy).max().round(1), 'at', u[abs(vy).argmax()].round(2))
