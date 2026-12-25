"""Frame-scored sound design for Kintsugi Ronin. Run from the project root."""
from pathlib import Path
from functools import lru_cache
import re
import subprocess
import numpy as np
from scipy import signal, ndimage
import soundfile as sf

SR, SPF = 48000, 800
N = SPF * 1170
rng = np.random.default_rng(8063)
pi = np.pi
mix = np.zeros((N, 2))
room = np.zeros(N)
clock = np.arange(N) / SPF


def seconds(d):
    return np.arange(round(SR * d)) / SR


def norm(x):
    return x / max(np.abs(x).max(), 1e-8)


def band(x, lo=24, hi=18000):
    return signal.sosfilt(signal.butter(2, (lo, hi), 'band', fs=SR, output='sos'), x)


def curve(keys):
    return np.interp(clock, *zip(*keys))


def place(f, x, gain, pan=0, wet=.23, anchor=0, env=None):
    a = round(f * SPF - anchor)
    b = min(N, a + len(x))
    i = max(0, a)
    if i >= b:
        return
    v = norm(x)[i-a:b-a] * gain
    if env is not None:
        v *= env[i:b]
    p = np.linspace(*pan, len(x))[i-a:b-a] if isinstance(pan, tuple) else pan
    angle = pi * (1+p) / 4
    mix[i:b, 0] += v * np.cos(angle)
    mix[i:b, 1] += v * np.sin(angle)
    room[i:b] += v * wet


@lru_cache(None)
def read(name):
    x, rate = sf.read(Path('sound/bank') / (name + '.wav'), always_2d=True)
    return signal.resample_poly(x.mean(axis=1), SR, rate)


def fx(name, f, gain, speed=1, pan=0, wet=.22, rev=False, lo=45, hi=16500,
       length=None, fade=.04, env=None, align=True):
    x = read(name)
    if speed != 1:
        x = signal.resample_poly(x, 100, round(speed * 100))
    if length:
        x = x[:round(SR * length)]
    x = band(x, lo, hi)
    if rev:
        x = x[::-1].copy()
    h = min(len(x)//3, round(fade*SR))
    x[-h:] *= np.linspace(1, 0, h)
    x[:45] *= np.linspace(0, 1, 45)
    peak = np.argmax(ndimage.uniform_filter1d(x*x, 290)) if align else 0
    place(f, x, gain, pan, wet, peak, env)


def metal(f, hz, gain, d, pan=0, rev=False, bow=False):
    t = seconds(d)
    s = np.zeros(len(t))
    for k, a in [(1,.95), (1.004,.34), (2.015,.42), (2.718,.24), (4.144,.13), (6.12,.11)]:
        if k * hz > 15000:
            break
        phase = 2*pi*hz*k*t + .17*np.sin(29*t)
        s += a * np.sin(phase) * np.exp(-t/d*(3.7+k))
    s *= (1-np.exp(-t/(.19 if bow else .001))) * np.minimum(1, (d-t)*35)
    place(f, s[::-1] if rev else s, gain, pan, .55, len(t) if rev else 0)


def drum(f, freq, gain, d):
    t = seconds(d)
    hit = band(rng.normal(size=len(t)), 200, 3200)
    s = np.zeros_like(t)
    for k, a in [(1,1), (1.52,.47), (2.07,.26), (3.29,.21), (4.92,.17)]:
        phase = 2*pi*freq*k*(t + .009*(1-np.exp(-t*54)) + .019*(1-np.exp(-t*5)))
        s += a*np.sin(phase)*np.exp(-t*(3.9+k)/d)
    s += 1.65*hit*np.exp(-56*t)
    place(f, np.tanh(s)*(1-np.exp(-t*900))*np.minimum(1,(d-t)*45), gain, 0, .29)


def breath(f, hz, gain, d, pan):
    t = seconds(d)
    air = rng.normal(size=len(t))
    flutter = norm(band(air, 5, 28))
    bend = 1 - .072*np.exp(-t*18) + .005*np.sin(31*t)*t/d + .004*flutter - .052*(t/d)**6
    phase = np.cumsum(2*pi*hz/SR*bend)
    tone = np.sin(phase) + .27*np.sin(2*phase+.3) + .12*np.sin(3*phase)
    sound = (.42+.22*flutter)*tone + band(air, hz*1.1, hz*5.2)*(.72+2*np.exp(-t*10))
    place(f, sound*(1-np.exp(-t*19))*np.sin(pi*(t/d)**.69)**.68, gain, pan, .74)


def gust(f, d, g, pan):
    t = seconds(d)
    source = rng.normal(size=len(t))
    env = np.sin(pi*t/d)**2.4
    x = band(source, 58, 280) + band(source, 380, 1850)*env*.156 + band(source, 2350, 8500)*.023
    place(f, env*x, g, pan, .23, len(t)//2)


def drop(f, hz, g, pan):
    t = seconds(.094)
    air = band(rng.normal(size=len(t)), 1500, 11800)
    phase = 2*pi*hz*(t + .73*t*t)
    x = np.sin(phase)*np.exp(-78*t) + .21*np.sin(phase*2.7)*np.exp(-133*t)
    place(f, (x + .58*air*np.exp(-147*t))*(1-np.exp(-1650*t)), g, pan, .35)


# The wind falls away twice, just before the sweep and as the fragments hang.
air = curve([(0,1), (55,.93), (85,.12), (118,.15), (154,.61), (216,.23), (336,.29),
             (423,.68), (449,.11), (465,.75), (551,1.25), (611,.64), (690,.76),
             (732,.31), (831,.22), (849,.05), (956,.05), (981,.57), (1038,.32), (1169,.1)])
fx('wind_trees', 0, .18, pan=-.46, align=False, env=air, wet=.03, lo=100)
fx('wind_mountain', 0, .115, .61, .54, align=False, env=air, lo=95)
fx('stream_brook', 0, .075, pan=.37, align=False, env=air, hi=5900)
fx('gong_hit', 0, .21, .84, -.12, length=1.38, fade=.54, align=False)
drum(1, 68, .47, 1.3)
metal(2, 587.33, .117, 1.36, -.31)
fx('whoosh_cloth', 9, .22, .89, .64)
fx('cloth_flag', 32, .14, .87, .43)
fx('cloth_rustle', 23, .15, .81, -.12)
for f, p in [(22,-.16), (29,.13), (59,.06)]:
    fx('plate_ceramic', f, .091, .63+f*.004, p, length=.58, fade=.12)
fx('chain_rattle', 47, .094, .68, -.3, length=.68, fade=.19)
breath(4, 293.66, .16, 1.26, (-.41,.03))
gust(65, .68, .156, (.46,-.32))

# A narrow gap separates the sweep from the porcelain impact.
fx('sword_draw', 98, .43, 1.09, (.26,-.36), .16, length=.72, fade=.13, align=False)
fx('shine_blade', 107, .26, .92, .23)
fx('whoosh_heavy', 118, .52, 1.18, (.74,-.54))
fx('whoosh_pipe', 119, .34, 1.25, (.47,-.96))
fx('whoosh_blade', 118, .35, .91, (.25,-.94))
fx('paper_page', 118, .15, 1.4, -.57)
fx('splash_small', 115, .16, .83, -.28)
drum(115, 86, .41, .4)
fx('sub_drop_punch', 121, .49, 1.25, length=.32, fade=.14)
fx('whoosh_stick', 124, .165, .81, -.68)
metal(124, 1174.66, .149, .6, -.48)


def break_apart(f, level, speed):
    for name, dt, g, rate, pan in [
        ('plate_break',0,1.08,.96,0), ('ice_crack',1,.61,.8,-.22),
        ('glass_break',4,.37,.87,.37), ('plate_break',6,.67,.59,-.51),
        ('plate_break',10,.27,1.37,.68), ('impact_deep',5,.73,1,0),
        ('boom_heavy',6,.45,.87,0), ('impact_blast',7,.29,.88,0),
        ('sub_drop_punch',5,.59,.79,0), ('ice_crack',26,.24,.52,.36),
        ('glass_break',31,.135,.55,-.58)]:
        fx(name, f+dt/speed, g*level, rate*speed, pan, .33,
           hi=13500, length=2.26/speed, fade=.14)
    drum(f+4, 48, .8*level, 1.91/speed)


break_apart(141, 1, 1)
fx('gong_hit', 164, .194, .69, .08, .58, length=4, fade=1.6)
fx('whoosh_pass', 182, .21, .71, (-.91, .87))
metal(194, 293.66, .16, 3.7, (-.75,.54), bow=True)
metal(219, 440, .086, 2.8, (.85,-.2), bow=True)
breath(221, 220, .153, 1.58, (.57,.13))
breath(306, 293.66, .135, 1.28, (-.1,-.55))
fx('stream_brook', 0, .136, 1.38, pan=(-.42,.51), lo=740, hi=8200, align=False,
   env=curve([(180,0),(240,.67),(307,1),(422,.67),(453,0)]))
fx('coins_handful', 201, .083, .58, (-.85,.3), .64)
fx('coins_handful', 322, .061, .7, (.92,-.31), .54, rev=True)
drop(304, 1560, .125, 0)
metal(304, 880, .125, 1.93)
fx('whoosh_airy', 287, .135, .57, (.78,-.31))
fx('whoosh_pass', 358, .178, .78, (.92,-.63))
fx('glass_clink', 353, .113, .74, -.51, .47)
for base, end, size in [(171,447,1), (1043,1138,.67)]:
    f = base
    while f < end:
        spread = min(1,(end-f)/44)
        pan = rng.uniform(-.88,.88)*spread
        hz = rng.choice([587.33, 880, 1174.66, 1318.51, 1760, 2349.32])
        g = rng.uniform(.021,.071)*size
        metal(f, hz*rng.uniform(.997,1.003), g, rng.uniform(.24,1.05)*size, pan)
        if rng.random() < .47:
            fx('glass_tap', f+2, g*.92, rng.uniform(.52,1.28), pan, .46)
        f += rng.uniform(2,11)*(.42+.75*spread)


def recall(f, level, speed):
    for name, vol, rate, side in [('plate_break',.42,.77,.13), ('glass_break',.24,.69,-.39),
                                  ('chain_rattle',.17,1.19,.47), ('riser_snatch',.28,.72,0)]:
        fx(name, f-2, vol*level, rate*speed, (side,0), .28, rev=True, fade=.01, length=1.13/speed)
    metal(f, 587.33, .18*level, 1.05/speed, (.41,0), rev=True)
    fx('whoosh_heavy', f-3, .46*level, .83*speed, (-.54,.21), .35)
    fx('plate_ceramic', f+1, .46*level, 1.02*speed, .04, .26)
    fx('glass_clink', f+2, .245*level, .71*speed, -.12, .21)
    drum(f, 65, .74*level, 1.12/speed)
    metal(f+1, 587.33, .192*level, 1.68/speed)


recall(453, 1, 1)
fx('boom_heavy', 453, .52, 1.18, length=1.12, fade=.35)
fx('whoosh_pipe', 487, .115, 1.42, (.1,.53))
drop(499, 1085, .314, .27)
drop(500, 1776, .17, .41)
fx('splash_plunge', 500, .206, .92, .31)
for f, s in [(508,1.61), (517,1.32), (531,1.81)]:
    drop(f, 1400*s, .104-(f-508)*.003, rng.uniform(-.15,.59))
fx('whoosh_big_cape', 548, .35, .89, (-.76,.66))
fx('cloth_flag', 555, .153, .95, (.16,.73))
for f in [524, 537, 550, 567, 651]:
    fx('paper_page', f, .113, rng.uniform(.93,1.36), (-.8,.73))
fx('fire_whoosh', 594, .27, 1.12, .07, .42)
gust(587, 1.19, .181, (-.19,.25))
fx('shine_air', 579, .195, .81, .02)
metal(595, 880, .119, .65, rev=True)
drum(594, 55, .59, 1.66)
metal(597, 1174.66, .18, 2.54)
metal(598, 293.66, .15, 2.35, .07)
breath(579, 440, .14, 1.76, (-.29,.34))
fx('whoosh_cloth', 650, .12, .71, .59)

# Transition into the dry, smaller sound of the controls.
gust(708, .95, .295, (.5,-.51))
fx('whoosh_airy', 715, .189, .77, (-.41,.2))
drum(730, 92, .21, .37)
gust(771, 1.12, .164, (-.8,.82))
fx('whoosh_pass', 771, .094, 1.36, (-.76,.7), .13)
fx('cloth_rustle', 787, .114, .88, .61)
for f, s, g, pan in [(744,1,.15,.13), (792,1.18,.12,-.22), (831,1.1,.24,-.39),
                     (877,1.04,.24,-.31), (924,.91,.26,-.26),
                     (971,1,.24,-.47), (1023,.89,.34,.45)]:
    fx('click_cursor', f, g*.55, s*.78, pan, .024)
    fx('tap_tone', f, g*.37, s*.46, pan, .035, length=.094)
    fx('click_trackpad', f, g*1.34, s*1.09, pan, .03, length=.096, fade=.018)
    if 800 < f < 1000:
        metal(f, 1174.66, .033, .115, pan)
fx('shine_air', 833, .134, 1.42, -.14)
metal(877, 1174.66, .065, .71, -.18)
fx('coins_handful', 879, .071, 1.2, -.06)
fx('plate_ceramic', 924, .148, .65, -.12, .08, length=.53, fade=.11)
fx('whoosh_cloth', 974, .22, 1.18, (.1,.72))
metal(974, 587.33, .058, .76)
break_apart(1030, .64, 1.35)
metal(1061, 440, .119, 1.23, (-.41,.21), bow=True)
metal(1143, 1174.66, .13, .78, rev=True)
recall(1145, .76, 1.56)

# Two independent stone courtyard returns. A short predelay keeps the transients dry.
for ch in range(2):
    t = seconds(1.72)
    tail = band(rng.normal(size=len(t)), 170, 6000) * np.exp(-5.1*t)*np.minimum(1,t*21)
    tail[:800] = 0
    tail *= .69 / np.linalg.norm(tail)
    for lag, amp in [(27,.31),(43,.24),(78,.17),(119,.13)]:
        tail[lag*48+int(rng.uniform(-170,170))] += amp
    mix[:,ch] += signal.oaconvolve(room,tail)[:N]
    mix[:,ch] = band(mix[:,ch], 29, 18400)
mix *= curve([(0,0),(.5,1),(1152,1),(1164,.22),(1169,0)])[:,None]

# Linked lookahead across both channels, with a soft knee on the loudest hits.
def render(db):
    hot = 10**(db/20)*mix
    peak = ndimage.maximum_filter1d(np.max(abs(hot),axis=1), size=1181)
    control = np.maximum(0, np.log(np.maximum(peak, .74)/.74))
    smooth = ndimage.uniform_filter1d(control, 840)
    hot *= np.exp(-smooth[:,None])
    sf.write('sound/mix.wav', hot, SR, subtype='PCM_24')
    log = subprocess.run(['ffmpeg','-hide_banner','-i','sound/mix.wav','-af','ebur128=peak=true',
                          '-f','null','-'],capture_output=True, text=True).stderr
    print(round(db,2), log.split('Summary:')[-1].strip())
    return float(re.findall(r'I:\s+(-?[0-9.]+) LUFS',log)[-1])


db = 1
for _ in range(6):
    delta = -14-render(db)
    if abs(delta) < .099:
        break
    db += delta*1.16
