"""Sleeve folds: position based cloth in numpy. A tube cut too long for the arm buckles against an inner arm. System Python. Saves mm in the forearm frame."""
import numpy as np, math, time, os, sys
T = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'temp', 'rifle'))+'/'
t0 = time.time(); Z0, Z1 = 78., 540.; NA, NZ = 132, 210
rs = lambda z: np.interp(z, [70, 84, 110, 170, 300, 540], [38, 39.5, 43.5, 47, 52, 56])
rng = np.random.default_rng(int(sys.argv[1]) if len(sys.argv) > 1 else 5)
z = np.linspace(Z0, Z1, NZ); a = np.linspace(0, 2*math.pi, NA, endpoint=False); A, Z = np.meshgrid(a, z); R = rs(Z)
def lowf(nz, na, amp):
    g = rng.normal(size=(nz+3, na)); u = np.linspace(0, nz, NZ); v = np.arange(NA)*na/NA; i = u.astype(int); j = v.astype(int); f = (u-i)[:, None]; h = (v-j)[None]; f = f*f*(3-2*f); h = h*h*(3-2*h)
    G = lambda x, y: g[x][:, y % na]; return amp*((1-f)*(1-h)*G(i, j)+f*(1-h)*G(i+1, j)+(1-f)*h*G(i, j+1)+f*h*G(i+1, j+1))
seed = lowf(26, 6, 1.6)+lowf(48, 11, .9)+lowf(12, 3, 1.0); e = np.clip(np.minimum(Z-Z0, Z1-Z)/10, 0, 1); r = R+1.0+seed*e
P = np.stack([r*np.cos(A), r*np.sin(A), Z], -1); O = P.copy()
side = .5+.5*np.cos(A-1.9+(Z-Z0)/170)                      # folds gather on one side and wander round the arm
ex = np.interp(z, [78, 96, 130, 190, 300, 540], [1.24, 1.25, 1.15, 1.08, 1.05, 1.04])[:, None]; ex = 1+(ex-1)*(.35+1.75*side)*np.clip(1+.55*lowf(9, 4, 1.), .15, 2.2)
hz = z[1]-z[0]; Lz = hz*ex; La = (rs(Z)*1.045)*2*math.pi/NA; tw = .10*lowf(5, 2, 1.)
def lay(k): return np.sqrt(Lz**2+(La+k*tw*Lz)**2)
pin = np.ones((NZ, NA, 1)); pin[:2] = 0; pin[-2:] = 0
Rin = R-3.2; Rout = R+9.5
def con(P, C, W, di, dj, L, k, uni=False):
    """distance constraint between (i,j) and (i+di, j+dj)"""
    Q = np.roll(P, -dj, 1)[di:] if di else np.roll(P, -dj, 1); p = P[:NZ-di] if di else P; d = Q-p; l = np.sqrt((d*d).sum(-1))+1e-9; L = L[:NZ-di] if di else L; s = (l-L)/l*k*.5
    if uni: s = np.minimum(s, 0)
    c = d*s[..., None]; C[:NZ-di if di else NZ] += c; W[:NZ-di if di else NZ] += 1; b = np.roll(c, dj, 1); C[di:] -= b; W[di:] += 1
V = np.zeros_like(P); N = 480
for it in range(N):
    q = P+V*.93; C = np.zeros_like(P); W = np.zeros((NZ, NA, 1))
    con(q, C, W, 1, 0, Lz, 1.); con(q, C, W, 0, 1, La, 1.); con(q, C, W, 1, 1, lay(1), .5); con(q, C, W, 1, -1, lay(-1), .5)
    con(q, C, W, 3, 0, Lz*3*.90, .55, True); con(q, C, W, 0, 4, La*4*.93, .5, True); con(q, C, W, 7, 0, Lz*7*.80, .5, True); con(q, C, W, 4, 4, np.sqrt((4*Lz)**2+(4*La)**2)*.93, .4, True); con(q, C, W, 4, -4, np.sqrt((4*Lz)**2+(4*La)**2)*.93, .4, True)
    q = q+C/W*1.5*pin; q[..., 1] += .0012*pin[..., 0]*min(1, it/300)          # slight sag
    rr = np.hypot(q[..., 0], q[..., 1]); t = np.clip(rr, Rin, None); t = np.where(t > Rout, Rout+(t-Rout)*.7, t); k = (t/rr)[..., None]; q[..., :2] *= k
    q = np.where(pin > 0, q, O); V = q-P; P = q
rr = np.hypot(P[..., 0], P[..., 1]); print('std', (rr-R).std().round(2), 'range', (rr-R).min().round(1), (rr-R).max().round(1), 'time', round(time.time()-t0, 1))
# light smoothing removes solver jitter, keeps folds
for _ in range(2):
    s = (np.roll(P, 1, 1)+np.roll(P, -1, 1)); s[1:-1] += P[2:]+P[:-2]; s[1:-1] /= 4; s[0] /= 2; s[-1] /= 2; P = P+(s-P)*.5*pin
F = np.array([(i*NA+j, i*NA+(j+1) % NA, (i+1)*NA+(j+1) % NA, (i+1)*NA+j) for i in range(NZ-1) for j in range(NA)])
np.savez(T+'sleeve.npz', p=P.reshape(-1, 3), F=F, NA=NA, NZ=NZ)
