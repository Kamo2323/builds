"""Koi: all sound effects, synthesised in numpy. No samples, no music. python sound.py out.wav"""
import sys, numpy as np, wave
from scipy.signal import butter, sosfilt
SR = 48000; B = 60/140; DUR = 60*60/140; N = int(DUR*SR); mixb = np.zeros((N+SR*4, 2)); rg = np.random.default_rng(8)
def noise(d): return rg.standard_normal(int(d*SR))
def filt(x, lo=None, hi=None, o=2):
    if lo and hi: return sosfilt(butter(o, [lo, hi], 'band', fs=SR, output='sos'), x)
    return sosfilt(butter(o, lo or hi, 'high' if lo else 'low', fs=SR, output='sos'), x)
def env(n, a=.002, d=.3): t = np.arange(n)/SR; return np.minimum(1, t/a)*np.exp(-np.maximum(0, t-a)/d)
def add(x, at, g=1., pan=0.):
    i = int(at*SR); p = (pan+1)*np.pi/4; j = min(len(x), len(mixb)-i); mixb[i:i+j, 0] += x[:j]*g*np.cos(p)*1.2; mixb[i:i+j, 1] += x[:j]*g*np.sin(p)*1.2
def norm(x): return x/(np.abs(x).max()+1e-9)
def thump(f0=110, f1=38, d=.5, drop=.05):
    t = np.arange(int(d*4*SR))/SR; f = f1+(f0-f1)*np.exp(-t/drop); return np.tanh(1.8*np.sin(2*np.pi*np.cumsum(f)/SR)*env(len(t), .001, d))
def crackn(d=.12, lo=900, hi=9000): x = noise(d*5); return norm(filt(x, lo, hi)*env(len(x), .0006, d))
def whoosh(d, f0, f1, peak=.7, q=.5):
    n = int(d*SR); x = noise(d); o = np.zeros(n); u = np.linspace(0, 1, n); K = 14; c = np.geomspace(f0, f1, K); pos = u*(K-1)
    for k in range(K): o += filt(x, c[k]*(1-q*.5), min(21000, c[k]*(1+q)))*np.clip(1-np.abs(pos-k), 0, 1)
    e = np.where(u < peak, (u/peak)**2.2, ((1-u)/(1-peak))**1.4); return norm(o*e)
def debris(d, n, lo=300, hi=5000, fall=1.5):
    o = np.zeros(int((d+.4)*SR))
    for _ in range(n):
        i = int(d*rg.random()**fall*SR); c = np.exp(rg.uniform(np.log(lo), np.log(hi))); L = int(rg.uniform(.01, .07)*SR); t = np.arange(L)/SR; o[i:i+L] += (np.sin(2*np.pi*c*t)*.5+rg.standard_normal(L)*.5)*np.exp(-t/(L/SR/5))*rg.uniform(.15, 1)
    return norm(o)
def roar(d, lo=40, hi=420, rate=9):
    x = filt(noise(d), lo, hi)+.5*filt(noise(d), hi, hi*4); n = len(x); m = np.interp(np.arange(n), np.linspace(0, n, int(d*rate)+2), rg.uniform(.45, 1, int(d*rate)+2)); return norm(np.tanh(norm(x)*2.2*m))
def ramp(x, a, b, p=1.): return x*(a+(b-a)*np.linspace(0, 1, len(x))**p)
def fade(x, i=.02, o=.1): n = len(x); a, b = int(i*SR), int(o*SR); x = x.copy(); x[:a] *= np.linspace(0, 1, a); x[n-b:] *= np.linspace(1, 0, b); return x
def ring(fs, d, a=.001): t = np.arange(int(d*4*SR))/SR; return norm(sum(np.sin(2*np.pi*f*t+rg.random()*6)*np.exp(-t/(d*(1-.12*i)))/(1+i*.6) for i, f in enumerate(fs))*np.minimum(1, t/a))
def boom(g, at, size=1.):
    add(thump(170, 44, .5*size, .07), at, g*1.0); add(norm(np.tanh(3*filt(noise(1.6*size), 110, 700))*env(int(1.6*size*SR), .002, .38*size)), at, g*.6); add(norm(filt(noise(2.6*size), hi=900)*env(int(2.6*size*SR), .002, .5*size)), at, g*.75); add(crackn(.16, 1200, 12000), at, g*.5); add(thump(70, 36, .7*size, .2), at+.03, g*.35)

def bubbles(d, n, lo=260, hi=1500):
    o = np.zeros(int((d+.3)*SR))
    for _ in range(n): i = int(rg.random()*d*SR); L = int(rg.uniform(.03, .11)*SR); t = np.arange(L)/SR; f = np.exp(rg.uniform(np.log(lo), np.log(hi))); o[i:i+L] += np.sin(2*np.pi*(f*t+f*2.2*t*t))*np.sin(np.pi*t/t[-1])**2*rg.uniform(.2, 1)
    return norm(o)
def sploosh(size):
    """Water hit: low slap, wide wash, then falling drops."""
    n = int((.7+.9*size)*SR); w = filt(rg.standard_normal(n), 260/size**.4, 7000)*env(n, .012, .16+.2*size); o = np.zeros(n+int(SR*1.2)); o[:n] += norm(w)*.8; t = thump(150/size**.5, 46, .14+.1*size); o[:len(t)] += t[:len(o)]*.75
    b = bubbles(.5+.5*size, int(16+22*size), 300, 2400); o[2000:2000+len(b)] += b[:len(o)-2000]*.3; dr = debris(.6+.6*size, int(40+50*size), 1800, 9000, 1.6); k = int(.1*SR); o[k:k+len(dr)] += dr[:len(o)-k]*.16; return norm(o)
def drone(fs, d, wob=.004): t = np.arange(int(d*SR))/SR; return norm(sum(np.sin(2*np.pi*f*t+wob*f*np.sin(2*np.pi*(.7+.2*i)*t))/(1+i*.5) for i, f in enumerate(fs)))
def growl(d, f0, f1, rough=27):
    n = int(d*SR); t = np.arange(n)/SR; f = np.geomspace(f0, f1, n); p = 2*np.pi*np.cumsum(f)/SR; x = sum(np.sin(p*k+.6*np.sin(p*.5))/k for k in range(1, 12)); x = x*(.62+.38*np.sin(2*np.pi*rough*t+2*np.sin(9*t)))+.5*filt(noise(d), 200, 1800)[:n]; return norm(filt(np.tanh(x*1.5), 60, 2600))
def chime(f, d=.5): return ring((f, f*2.01, f*3.02, f*4.2), d, .004)
def mixin(x, at, g=1., pan=0., i=.02, o=.1): add(fade(x, i, o), at, g, pan)
# rain over the whole take. It dulls under water and thins out above the clouds
R = filt(noise(DUR), 900, 9000); t = np.arange(len(R))/SR; above = np.interp(t, [0, 1.2, 1.35, 2.85, 3.0, 3.95, 4.1, 5.0, 5.1, 6.15, 6.3, 7.2, 7.35, 12.4, 13.2, 18.2, 19.2, 25.7], [1, 1, .12, .12, 1, 1, .12, .12, 1, 1, .12, .12, 1, 1, .05, .05, 1, .8]); add(norm(R)*above, 0, .12, -.1); add(norm(filt(noise(DUR), 120, 500))*(1-above)*(t < 12), 0, .17)
for k in range(46): add(chime(rg.choice([1900, 2400, 3100]), .02), rg.uniform(0, 25), .02, rg.uniform(-.8, .8))
# 0 s: out of the pot
add(sploosh(.5), 0, .75, -.2); add(crackn(.04, 900, 8000), .02, .4); add(whoosh(.6, 500, 3200, .45), .05, .45, .1)
for k, f in enumerate((784, 988, 1175, 1568)): add(chime(f, .35), .06+.07*k, .085, .1)
add(ring((610, 1530, 2710, 4010), .22), .3, .16, -.5)
# every time it breaks the surface: bigger water, lower voice, a chord that climbs
C = [(1.22, 0, .6), (2.95, 1, .75), (3.95, 0, .85), (5.05, 1, 1.05), (6.15, 0, 1.2), (7.3, 1, 1.5), (8.65, 0, 1.9)]
for i, (a, up, z) in enumerate(C):
    add(sploosh(z), a, .62+.16*z, .1*(-1)**i); add(whoosh(.5, 300, 2600, .9), a-.46, .3, 0)
    if up: [add(chime(f*(1+.122*(i//2)), .45), a+.05*k, .075) for k, f in enumerate((523, 659, 784, 1047))]; add(whoosh(.95, 260, 1500+300*z, .5), a+.05, .32+.1*z)
    else: d = (C[i+1][0]-a-.1) if i < 6 else .9; mixin(bubbles(d, int(34*d*z)), a+.12, .2); mixin(filt(drone((55, 82.5, 110, 165), d), hi=420), a+.05, .3, 0, .1, .12)
# the cook runs after it
x = 1.6
while x < 8.6: add(thump(150, 70, .05), x, .24, -.4); add(sploosh(.2), x, .13, -.4); x += .205
# 9.2 to 10.9: the river goes quiet, then something very large turns over
for k in (9.55, 10.25): add(filt(thump(72, 40, .15), hi=150), k, .9); add(filt(thump(66, 37, .13), hi=140), k+.19, .6)
t = np.arange(int(1.35*SR))/SR; mixin(drone((36, 54, 72, 108), 1.35)*(t/t[-1])**2, 9.65, .8, 0, .05, .005); mixin(bubbles(1., 60, 120, 700), 9.95, .35)
# 11 s: the dragon
boom(1.15, 11.0, 1.35); add(sploosh(2.6), 11.0, 1.1); add(growl(1.5, 88, 190)*np.interp(np.arange(int(1.5*SR)), [0, 5000, 45000, 72000], [0, 1, .9, 0]), 11.12, .8); add(whoosh(1.9, 140, 3600, .5), 11.05, .7); add(debris(1.6, 150, 1500, 8000, 1.4), 11.4, .22)
# above the clouds: wind, one open chord, slow wing beats
mixin(norm(filt(noise(5.4), 250, 1300))*np.interp(np.linspace(0, 1, int(5.4*SR)), [0, .3, .6, .8, 1], [.2, 1, .6, 1, .9]), 12.5, .2, .2, .5, .5); mixin(drone((73.4, 110, 146.8, 220, 293.7, 440), 5.2, .003), 12.7, .25, 0, 1.1, .7)
for k in range(8): add(whoosh(.55, 130, 620, .45), 12.7+.6*k, .34, .7*np.sin(k*1.3))
for k, f in enumerate((587, 740, 880, 1175, 1480)): add(chime(f, .9), 13.3+.14*k, .06, -.4+.2*k)
add(growl(.8, 120, 78, 21)*np.interp(np.arange(int(.8*SR)), [0, 6000, 38400], [0, 1, 0]), 14.7, .32, -.3)
# the dive, the brake
mixin(whoosh(2.75, 160, 6800, .96), 17.75, 1.0, 0, .02, .01); mixin(ramp(roar(2.6, 60, 700, 15), .05, 1, 2), 17.9, .6, 0, .05, .02); add(growl(.9, 95, 160)*np.interp(np.arange(int(.9*SR)), [0, 5000, 43200], [0, 1, .1]), 19.45, .65)
boom(.7, 20.45, .7); add(whoosh(1.0, 3000, 200, .08), 20.45, .75); [add(ring((rg.uniform(700, 1500), rg.uniform(2200, 3600)), .12), 20.5+.07*k, .06, rg.uniform(-.8, .8)) for k in range(9)]
# nose to nose: breath, blink, bowl, noodles
b = filt(noise(.75), 70, 520); add(norm(b*np.sin(np.pi*np.linspace(0, 1, len(b)))**1.4), 20.85, .5, .3); add(crackn(.012, 1500, 6000), 21.22, .16, .3); add(ring((880, 2310, 3900), .12), 21.8, .16, -.2); add(growl(.55, 130, 210, 18)*np.hanning(int(.55*SR)), 22.2, .22, .3)
n = int(1.2*SR); u = np.linspace(0, 1, n); s = np.zeros(n); K = 12
for k in range(K): c = np.geomspace(500, 2600, K)[k]; s += filt(noise(1.2), c*.85, c*1.18)[:n]*np.clip(1-np.abs(u*(K-1)-k), 0, 1)
add(norm(s*(.45+.55*np.abs(np.sin(2*np.pi*13*u*1.2)))*np.minimum(1, u*12)*np.minimum(1, (1-u)*14)), 22.95, .5, .15); add(thump(420, 160, .03, .02), 24.14, .4, .1); add(crackn(.02, 700, 3000), 24.14, .2, .1)
for k in range(3): add(filt(crackn(.04, 200, 1300), hi=1500), 24.36+.33*k, .22, .2)
h = growl(1.25, 92, 112, 16); add(filt(h*np.hanning(len(h)), hi=520), 24.35, .4, .2)
for k, f in enumerate((523, 659, 784, 988, 1175)): add(chime(f, .8), 24.2+.11*k, .075, -.3+.15*k)
m = mixb[:N]; d = int(.047*SR); wet = np.zeros_like(m)
for k, g in ((1, .16), (2.3, .11), (4.1, .08), (7, .05)): q = int(d*k); wet[q:] += m[:-q, ::-1]*g
m = np.stack([filt(c, lo=34) for c in (m+wet).T], 1); m = np.tanh(m*.9); m[-int(.3*SR):] *= np.linspace(1, 0, int(.3*SR))[:, None]; m *= .9/np.abs(m).max()
with wave.open(sys.argv[1], 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((m*32767).astype('<i2').tobytes())
print('sound', round(N/SR, 2), 's')
