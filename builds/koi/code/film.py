"""Koi. One continuous take, 60 beats at 140 BPM (25.7 s), animated on ones. One world, one camera path.
x runs along the street, y=1010 is the water surface, the ocean is below it, the sky is above."""
import sys, time
from cast import *
from scipy.interpolate import CubicSpline, PchipInterpolator
from scipy.ndimage import gaussian_filter1d
FPS = 24; DUR = 60*60/140; NF = round(DUR*FPS); SURF, GROUND, QUAY = 1010, 862, 5260
# ---------- the fish's path: T, x, y ----------
PATH = np.array([(-.9, -60, 900), (-.45, -70, 720), (0, 40, 440), (.42, 320, 215), (.95, 640, 640), (1.22, 780, 1010), (1.85, 1180, 1520), (2.45, 1600, 1540), (2.95, 1930, 1010), (3.45, 2240, 470), (3.95, 2560, 1010),
 (4.5, 2940, 1580), (5.05, 3330, 1010), (5.6, 3690, 300), (6.15, 4060, 1010), (6.75, 4480, 1700), (7.3, 4880, 1010), (7.95, 5380, 40), (8.65, 5980, 1010), (9.3, 6450, 1900), (9.9, 6700, 2500), (10.5, 6450, 2200), (11.0, 6230, 1010),
 (11.7, 6270, -420), (12.4, 6750, -1500), (13.0, 7450, -2000), (13.6, 7850, -2700), (14.2, 7350, -3250), (14.8, 6600, -3000), (15.3, 6500, -2350), (15.8, 7000, -1990), (16.4, 7620, -2300), (16.9, 7500, -2950), (17.5, 6650, -3100), (18.2, 5200, -2350),
 (18.9, 3400, -1050), (19.5, 2050, -60), (20.1, 1330, 400), (20.6, 1120, 520), (21.2, 1090, 545), (23, 1080, 540), (27, 1075, 535)])
_tt = np.linspace(-.9, 27, 5600); _cx, _cy = CubicSpline(PATH[:, 0], PATH[:, 1]), CubicSpline(PATH[:, 0], PATH[:, 2]); _px = np.where(_tt < 20.6, _cx(_tt), PchipInterpolator(PATH[:, 0], PATH[:, 1])(_tt)); _py = np.where(_tt < 20.6, _cy(_tt), PchipInterpolator(PATH[:, 0], PATH[:, 2])(_tt))
_px, _py = gaussian_filter1d(_px, 7), gaussian_filter1d(_py, 7); _s = np.concatenate([[0], np.cumsum(np.hypot(np.diff(_px), np.diff(_py)))]); _keep = np.concatenate([[True], np.diff(_s) > 1e-6])
def head(T): return np.array([np.interp(T, _tt, _px), np.interp(T, _tt, _py)])
def trail(T, L, n, wig=0., ph=0.):
    """Points from the head back along the route already travelled, so the body follows itself."""
    s0 = np.interp(T, _tt, _s); s = s0-np.linspace(0, L, n); S = _s[_keep]; p = np.stack([np.interp(s, S, _px[_keep]), np.interp(s, S, _py[_keep])], 1)
    lo = s < 0; p[lo] = p[lo]+np.outer(-s[lo], [0, 1.]); d = np.gradient(p, axis=0); d /= np.hypot(d[:, 0], d[:, 1])[:, None]+1e-6; u = np.linspace(0, 1, n)
    return p+np.stack([-d[:, 1], d[:, 0]], 1)*(wig*u*np.sin(ph-u*6.5))[:, None]
SIZE = PchipInterpolator([-1, 0, 1.2, 2.9, 3.9, 5.0, 6.1, 7.3, 8.7, 9.5], [46, 50, 52, 74, 78, 112, 118, 178, 190, 200]); CROSS = [(1.22, -1), (2.95, 1), (3.95, -1), (5.05, 1), (6.15, -1), (7.3, 1), (8.65, -1), (11.0, 1)]
# ---------- the camera: T, x, y, zoom, roll ----------
CAM = np.array([(-.5, 90, 470, 1.75, -9), (0, 110, 455, 1.7, -8), (.45, 300, 400, 1.3, -3), (.95, 620, 680, 1.15, 6), (1.35, 860, 1060, 1.05, 12), (1.9, 1200, 1420, 1.05, 8), (2.45, 1580, 1430, 1.05, -2), (2.95, 1930, 1050, 1., -10), (3.45, 2230, 760, 1., -4), (3.95, 2560, 960, 1., 8),
 (4.5, 2930, 1400, .95, 9), (5.05, 3310, 1040, .92, -10), (5.6, 3660, 660, .88, -4), (6.15, 4040, 950, .88, 9), (6.75, 4460, 1440, .82, 7), (7.3, 4870, 1000, .82, -11), (7.95, 5330, 560, .76, -3), (8.65, 5760, 820, .82, 6), (9.2, 5560, 800, 1.1, 3), (9.8, 5420, 760, 1.5, 0), (10.4, 5480, 780, 1.42, -2),
 (10.9, 5800, 830, 1.0, -4), (11.25, 6080, 380, .66, -8), (11.8, 6260, -560, .52, -13), (12.5, 6780, -1620, .47, -6), (13.3, 7200, -2330, .46, 8), (14.3, 7080, -2620, .47, 20), (15.3, 7020, -2560, .5, 12), (16.3, 7060, -2520, .5, -6), (17.1, 6900, -2700, .55, -14), (17.7, 6250, -2700, .62, -16), (18.3, 5050, -2100, .7, -12),
 (18.95, 3450, -950, .74, -9), (19.5, 2200, -40, .8, -5), (20.1, 1300, 400, .92, 0), (20.6, 1010, 470, 1.15, 3), (21.15, 900, 450, 1.55, 4), (21.45, 850, 450, 1.58, 3), (22.0, 350, 450, 1.8, -3), (22.35, 340, 455, 1.75, -2), (23.0, 590, 480, 1.2, 1), (24.1, 800, 330, .84, 0), (25.7, 960, 170, .66, -1), (27, 980, 150, .64, -1)])
_c = np.stack([gaussian_filter1d(PchipInterpolator(CAM[:, 0], CAM[:, k])(np.linspace(-.5, 27, 5500)), 24) for k in range(1, 5)], 1)
def cam(T): return [float(np.interp(T, np.linspace(-.5, 27, 5500), _c[:, k])) for k in range(4)]
CX = PchipInterpolator([-1, 1.0, 1.7, 2.95, 3.95, 5.05, 6.15, 7.3, 8.3, 9.0, 19.4, 20.3, 27], [-190, -190, 250, 1330, 1960, 2720, 3440, 4170, 4900, 5120, 5120, 265, 265])   # where the cook is

# ---------- the world ----------
def view(f): I = np.linalg.inv(f.R); c = np.array([I@(np.array(p)-f.t) for p in ((-40, -40), (W+40, -40), (W+40, H+40), (-40, H+40))]); return c[:, 0].min(), c[:, 1].min(), c[:, 0].max(), c[:, 1].max()
def facade(f, i, T, v, lit_x):
    """One building on the street front."""
    r = np.random.default_rng(700+i); x0 = i*460; w = 440; top = GROUND-r.uniform(820, 1500)
    if x0 > v[2] or x0+w < v[0] or v[1] > GROUND or x0+w > QUAY-60: return
    body_ = f.poly([(x0, top), (x0+w, top), (x0+w, GROUND), (x0, GROUND)]); f.put(body_, BLACK); f.put(body_ & (f.streak(90, 160, 3) > .76), DARK); P = {}
    for a in range(5):
        for b in range(int((GROUND-260-top)//118)):
            k = r.random(); x, y = x0+34+a*78, top+46+b*118; on = x < lit_x-r.uniform(-60, 260); t = (AMBER if k < .4 else ORANGE if k < .72 else RED) if on and k < .86 else (DARK if k < .78 else BLUE if k < .9 else RED); P.setdefault(t, []).append([(x, y), (x+46, y), (x+46, y+74), (x, y+74)])
            if k < .25: P.setdefault(MID, []).append([(x-8, y+80), (x+54, y+80), (x+54, y+86), (x-8, y+86)])
    for t, q in P.items(): f.put(batch(f, q), t)
    s = [CRIM, BLUE, ORANGE][i % 3]; on = x0+200 < lit_x; sh = f.poly([(x0+26, GROUND-190), (x0+w-26, GROUND-190), (x0+w-26, GROUND-6), (x0+26, GROUND-6)]); f.put(sh, {CRIM: WINE, BLUE: NAVY, ORANGE: EMBER}[s]); f.put(sh & (f.streak(90, 50, 2.5) > (.42 if on else .72)), ORANGE if on else {CRIM: WINE, BLUE: BLUE, ORANGE: EMBER}[s])
    for a in range(1, 4): f.stroke([(x0+26+a*97, GROUND-190), (x0+26+a*97, GROUND-6)], 7, BLACK, dry=0, taper=(1, 1))
    for a in range(6): q = f.poly([(x0+12+a*70, GROUND-250), (x0+82+a*70, GROUND-250), (x0+88+a*71, GROUND-186), (x0+10+a*71, GROUND-186)]); f.put(q, (s if on or s != ORANGE else RED) if a % 2 else (LIGHT if on else MID))
    sx, sy = x0+w-30, top+r.uniform(150, 360); sg = f.poly([(sx, sy), (sx+62, sy), (sx+62, sy+250), (sx, sy+250)]); f.put(f.grow(sg, 6), BLACK); f.put(sg, {CRIM: WINE, BLUE: NAVY, ORANGE: EMBER}[s])
    for c in range(3):          # abstract marks, no real writing
        for _ in range(4): a, b, l = sx+31+r.uniform(-16, 16), sy+42+c*82+r.uniform(-24, 24), r.uniform(9, 18); q = [(a-l, b), (a+l, b+3)] if r.random() < .6 else [(a, b-l), (a+3, b+l)]; f.stroke([(min(max(u, sx+6), sx+56), z) for u, z in q], 6, s, dry=0, taper=(1, .9))
def skyline(f, T, v, p, seed, hmax, tone, glow, cx):
    """Distant rows move slower than the camera. glow 0..1: how many windows have turned gold."""
    if v[1] > GROUND: return
    off = cx*(1-p); B_, W_, G_ = [], [], []; st = 190 if p > .4 else 120
    for i in range(int((v[0]-off)//st)-1, int((v[2]-off)//st)+2):
        r = np.random.default_rng([seed, i+500]); x = i*st+off; h = r.uniform(.35, 1)*hmax; y = GROUND+20-h; B_.append([(x, GROUND+20), (x, y), (x+st*.9, y), (x+st*.9, GROUND+20)])
        if r.random() < .3: B_.append([(x+st*.4, y), (x+st*.43, y-h*.25), (x+st*.46, y)])
        for _ in range(int(h/34)): a, b = x+r.uniform(.06, .78)*st, y+r.uniform(.04, .95)*h; z = 9 if p > .4 else 6; (G_ if r.random() < glow else W_).append([(a, b), (a+z, b), (a+z, b+z*1.5), (a, b+z*1.5)])
    f.put(f.grow(batch(f, B_), 2), BLACK); f.put(batch(f, B_), tone)
    if W_: f.put(batch(f, W_[::3] or W_), MID if tone == DARK else DARK)
    if G_: f.put(batch(f, G_), AMBER if p > .4 else ORANGE)
def world(f, T, n, v, h, w, c):
    xx, yy = f.world(); f.ids[:] = BLACK; d = np.hypot(xx-h[0], yy-h[1]); rise = ease(seg(T, 11, 12.6)); hi = v[1] < GROUND
    if hi:
        cl = f.tex((xx-c[0]*.3)*.6, yy, 520, 5)+(f.streak(6, 220, 3.4)-.5)*.8; m = yy < GROUND; f.ids[m & (cl > .75)] = DARK
        if v[1] < -1300:      # through the cloud deck: the moon and the clear sky above it
            up = -1250+170*f.tex(xx*.7, yy*0, 700, 3); a = yy < up; f.ids[a] = BLACK; r = np.random.default_rng(4); S = []
            for _ in range(420): q = (r.uniform(2500, 9800), r.uniform(-4300, -1300)); z = r.uniform(1.5, 5); S.append([(q[0]-z, q[1]), (q[0], q[1]-z), (q[0]+z, q[1]), (q[0], q[1]+z)])
            f.put(batch(f, S) & a, LIGHT); mx, my, R = 7080, -2620, 560; e = np.hypot(xx-mx, yy-my)/R; st = f.streak(-20, 120, 2)-.5; f.ids[e < 1.5+st*.5] = NAVY; f.ids[e < 1.2+st*.25] = BLUE; f.ids[e < 1.] = ICE; f.ids[(e < .985) & ((xx-mx)*-.5+(yy-my)*-.6 > R*(-.42+st*.3))] = PAPER; f.ids[(e < .97) & (f.tex(xx-mx, yy-my, 330, 9) > .85)] = ICE
    g = ease(seg(T, 11, 13)); skyline(f, T, v, .3, 1, 900, DARK, .04+.8*g, c[0]); skyline(f, T, v, .6, 2, 620, BLACK, .08+.85*g, c[0])
    if v[1] < -500 and v[3] > -2100:  # cloud deck, lit by the dragon
        den = f.tex(xx, yy*2.1, 620, 6)+1.35-np.abs(yy+1330)/330+(f.streak(4, 200, 3)-.5)*.8; q = den > .9; gl = np.exp(-d/900)*1.25*(.4+rise)+(f.streak(4, 160, 3)-.5)*.5; f.ids[q] = DARK; f.ids[q & (den > 1.55)] = MID
        for lim, t in ((.2, EMBER), (.42, RED), (.64, ORANGE), (.86, AMBER)): f.ids[q & (gl > lim)] = t
    lit_x = np.interp(T, [0, 1.2, 8.6], [-500, 620, 5900])
    for i in range(int(v[0]//460)-1, int(v[2]//460)+1): facade(f, i, T, v, lit_x)
    if v[3] > GROUND:         # wet pavement, then the cutaway of the sea beneath it
        st = f.streak(0, 140, 3.2); gr = (yy >= GROUND) & (yy < SURF) & (xx < QUAY); f.ids[gr] = BLACK; f.ids[gr & (st > .74)] = DARK; k = np.floor(xx/153); hue = (k % 3).astype(int); rs = .5+.3*f.tex(xx, yy*3, 90, 2); gold = xx < lit_x
        for a, t, t2 in ((0, CRIM, AMBER), (1, BLUE, ORANGE), (2, WINE, AMBER)): z = gr & (hue == a) & (np.abs(xx/153-k-.5) < .3) & (st*rs > .3); f.ids[z] = t; f.ids[z & gold & (st > .6)] = t2
        sea = yy >= SURF; dep = (yy-SURF)/900; ray = f.tex(xx*.9+yy*.45-T*60, xx*0, 330, 8)+(f.streak(62, 260, 4)-.5)*.9; f.ids[sea] = BLACK; lum = 1.0-dep*1.1+ray*.42; f.ids[sea & (lum > .62)] = NAVY; f.ids[sea & (lum > 1.22)] = BLUE
        mir = sea & (dep < .42) & (np.abs(xx/153-k-.5+.16*f.tex(xx*.2, yy*2.2+T*90, 70, 6)) < .3-.3*dep) & (st > .46+dep*1.1); f.ids[mir & gold] = ORANGE; f.ids[mir & ~gold & (hue == 0)] = WINE
        gl = np.exp(-d/(w*4.6))*1.35+(f.streak(0, 120, 3)-.5)*.42; gl = np.where(T > 8.7, gl*(1-.75*seg(T, 8.9, 9.6)+1.3*seg(T, 10.1, 11)), gl)
        for lim, t in ((.3, EMBER), (.5, RED), (.74, ORANGE), (.98, AMBER)): f.ids[sea & (gl > lim)] = t
        wl = np.abs(yy-SURF-7*np.sin(xx*.018+T*6)-4*np.sin(xx*.047-T*9)); ln = (wl < 5+3*st) & ((xx > QUAY) | (st > .3)); f.ids[ln] = np.where(d < w*9, AMBER, ICE)[ln]
        r = np.random.default_rng(12); P = []
        for _ in range(150): x = r.uniform(400, 7200); y = SURF+60+(r.uniform(0, 1500)-T*170*r.uniform(.6, 1.5)) % 1500; z = r.uniform(2, 9); P.append([(x+np.cos(q)*z, y+np.sin(q)*z) for q in np.linspace(0, 6.28, 9)[:-1]])
        f.put(batch(f, P), ICE)
    if v[2] > QUAY-400 and v[3] > 500 and v[0] < QUAY+300:
        f.form(f.poly([(QUAY-30, GROUND+24), (QUAY+46, GROUND+24), (QUAY+46, SURF+700), (QUAY-30, SURF+700)]), inflate=30, outline=6, **DIM)
        for x in range(QUAY-420, QUAY+60, 92): f.form(f.limb([(x, GROUND+30), (x, GROUND-104)], [9, 9]), inflate=9, outline=4, **DIM)
        f.form(f.limb([(QUAY-460, GROUND-104), (QUAY+46, GROUND-104)], [11, 11]), inflate=11, outline=4, **CLOTH)
def strings(f, T, n, v, h):
    """Lantern lines over the street. They swing as the fish goes by."""
    if v[1] > 500: return
    for i in range(int(v[0]//620)-1, int(v[2]//620)+2):
        x = i*620
        if x > QUAY-500: continue
        y = 130+40*(i % 3); near = np.exp(-((h[0]-x-310)/700)**2)*(1 if h[1] > -700 else 0); f.stroke([(x, y-70), (x+310, y+20), (x+620, y-70)], 5, MID, dry=.05, taper=(1, 1))
        for j in (.22, .5, .78): lantern(f, x+620*j, y+20-90*(2*j-1)**2+92, 38, (5+34*near)*np.sin(T*7+i*2+j*5))
def walkers(f, T, v, h):
    for i in range(16):
        x = 620+i*296+60*np.sin(i*5.1)
        if not v[0]-150 < x < v[2]+150 or v[1] > 1000: continue
        s = 38+5*(i % 3); hop = 26*np.exp(-((h[0]-x)/260)**2); y = GROUND+58-hop; g = T_(x, y, s, 12*np.exp(-((h[0]-x-200)/420)**2)); D_ = dict(ramp=(BLACK, BLACK, DARK, DARK, MID), flat=.12, warm=.5, warm_cut=(.3, .4, .47, .7)); st = .35*np.sin(i*2.3)
        for lx in (-.38, .38): f.form(f.limb(g((lx, -1.2), (lx*1.2+st*np.sign(lx), .75)), [s*.34, s*.24]), inflate=s*.3, outline=4, **D_)
        f.form(f.blob(g((-1.0, -.6), (-.85, -2.6), (-.5, -3.5), (.5, -3.5), (.85, -2.6), (1.0, -.6), (0, -.4))), inflate=s*.7, outline=4, **D_); f.form(f.oval(*g((.05, -4.15))[0], s*.55, s*.62), inflate=s*.45, outline=4, **D_); f.stroke(g((.5, -2.4), (.62, -6.2)), s*.12, MID, dry=0, taper=(1, 1))
        if i % 4 != 1: c = [(WINE, WINE, CRIM, CRIM, CRIM), (BLACK, NAVY, BLUE, BLUE, ICE), (BLACK, DARK, MID, MID, LIGHT)][i % 3]; f.form(f.blob(g((-2.5, -4.9), (-1.7, -6.1), (0, -6.8), (1.7, -6.1), (2.5, -4.9), (1.2, -5.15), (0, -4.95), (-1.2, -5.15))), ramp=c, inflate=s*1.2, outline=4, flat=.18, warm=.6, warm_cut=(.3, .42, .5, .75))
T_ = T
def splash(f, T, v):
    for tc, up in CROSS:
        a = (T-tc)/(.62 if tc < 11 else 1.1)
        if not -.04 < a < 1: continue
        a = max(a, 0); w = float(SIZE(tc))*(1 if tc < 11 else 1.9); x = head(tc)[0]; k = np.sin(np.pi*min(1, a*1.15+.1)); crown(f, x, SURF+6, w*(1.5+2.2*out(a)), w*(3.4 if up > 0 else 2.8)*k, 1+.5*a); drops_up(f, x, SURF-w*2.2*a, w*(2+5*out(a)), int(60*(1-a))+6, (3, w*.16)); ripples(f, x, SURF-16, w*(2+6*out(a)), 3, AMBER, .12, 7)
def dragon(f, T, n, v):
    w = 150*ease(seg(T, 10.6, 11.4))+20; L = float(np.clip(np.interp(T, _tt, _s)-np.interp(9.75, _tt, _s), 300, 4300)); pts = trail(T, L, 46, 70*min(1, L/3000), T*5); pts = pts[::-1]; ph = T*7
    def fin(a, b, q, m, wr):
        i = len(q)//2; s = np.sign(m[i]@np.array([.15, -1]))or 1; fan(f, q[i]+m[i]*s*wr[i]*.72, np.degrees(np.arctan2(*(m[i]*s)[::-1]))-26*s*(1 if q[-1][0] > q[0][0] else -1), wr[i]*1.35, 70, ph-a*20, 6, curl=.45)
        if abs(a-.36) < .02 or abs(a-.74) < .02: fan(f, q[i]-m[i]*s*wr[i]*.5, np.degrees(np.arctan2(*(-m[i]*s)[::-1]))+24, wr[i]*2.7, 74, ph*.8+a*9, 9, tone=RED, curl=.6)
    p0, p1 = pts[0], pts[2]; t = np.degrees(np.arctan2(*(p0-p1)[::-1])); on = v[0]-900 < p0[0] < v[2]+900 and v[1]-900 < p0[1] < v[3]+900
    if on: [fan(f, p0, t+q, w*4.2, 46, ph+i, 10, curl=.7) for i, q in enumerate((-40, 0, 40))]
    ribbon_cull(f, pts, [w*.2, w*.55, w*.82, w*.98, w*1.04, w, w*.9, w*.82], w*.46, 26, v, fins=fin, light=(-.2, -1))
    h, b = pts[-1], pts[-4]; ang = np.degrees(np.arctan2(*(h-b)[::-1])); flip = 1 if T < 16.95 else -1; rot = ang if flip > 0 else ang-180; rot = (rot+180) % 360-180; st = ease(seg(T, 19.9, 20.7)); rot = mix(rot, -3+2*np.sin(T*2.2), st)
    jaw = np.interp(T, [11, 11.6, 12.6, 13.5, 15, 16, 18.5, 19.8, 20.6, 21.2, 22.6, 22.9, 23.1, 24.1, 24.3], [1.1, 1.2, .5, .3, .9, .3, .5, 1.2, .9, .25, .2, .45, .16, .16, .05]); chew = .1*abs(np.sin(T*9))*seg(T, 24.2, 24.4)*(1-seg(T, 25, 25.3)); lid = np.interp(T, [20.9, 21.15, 21.3, 21.45, 24.1, 24.5], [0, 0, .9, 0, 0, .92])
    look = (0, 0) if T < 20.5 else (.5, .45) if T > 21.5 else (.6, .1); dragon_head(f, h[0], h[1]+10*np.sin(T*2.4)*st, w*1.5, rot, flip, jaw+chew, ph*.8, look, lid, soft=T > 21.3)
def ribbon_cull(f, pts, width, size, parts, v, fins=None, light=(-.3, -1)):
    """Draw only the parts of a long body that the camera can see."""
    m = 700; k = len(pts); see = []
    for c in range(parts): q = pts[int(c*(k-1)/parts):int((c+1)*(k-1)/parts)+2]; see += [c] if ((q[:, 0] > v[0]-m) & (q[:, 0] < v[2]+m) & (q[:, 1] > v[1]-m) & (q[:, 1] < v[3]+m)).any() else []
    if see: ribbon(f, pts, width, size, parts, 5, .62, 1., light=light, order=see, fins=fins)
def cook_at(f, T, n, v, h):
    x = float(CX(T)); s = 60
    if not v[0]-400 < x < v[2]+400 or v[1] > 1000 or v[3] < 200: return
    run = min(1, abs(float(CX(T+.04)-CX(T-.04)))/.08/420); ph = x/64; y = 702-14*abs(np.sin(ph))*run; sh = .35+.55*np.exp(-np.hypot(h[0]-x, h[1]-500)/900)
    if T < 1.05: r = T*3; cook(f, x, 660, s*1.12, T*9, 0, 1, -6, [[(.1, -2.5), (1.3, -2.9-.4*np.sin(T*16)), (1.9, -4.1)], [(.1, -2.5), (-1.5, -2.7), (-2.0, -4.0-.3*np.sin(T*16))]], 'shock', .95, ladle=False)
    elif T < 9.0: cook(f, x, y, s, ph, run, 1, 16*run, None, 'grit' if T > 1.6 else 'shock', sh)
    elif T < 19: g = seg(T, 10.5, 11.1); cook(f, x, 702, s, 0, .12, 1, mix(10, -12, g), [[(.1, -2.5), (1.1, -1.5), (2.1, -1.9-.6*g)], [(.1, -2.5), (-.9, -1.4), (-.5, -.4-1.8*g)]], 'grit' if T < 9.7 else 'awe' if T < 10.7 else 'shock', .35+.65*seg(T, 10.2, 11))
    else:
        a = ease(seg(T, 21.75, 22.35)); wind = np.exp(-max(0, T-20.4)*3); mood = 'shock' if T < 21.75 else 'awe' if T < 22.5 else 'smile'; lean = mix(-14-10*wind, 8, a); shk = 1.5*np.sin(T*50)*(T < 21.8); hx, hy = mix(1.5, 2.5, a), mix(-1.2, -2.1, a)
        g = T_(x+shk, 702, s, lean); e = g((hx+.55, hy-.1))[0]; cook(f, x+shk, 702, s, 0, .1, 1, lean, [[(.1, -2.5), (1.2, -1.5), (hx, hy)], [(-.1, -2.5), (.9, -1.2), (hx+.5, hy+.3)]], mood, .8, ladle=False)
        if T > 21.2: bowl(f, e[0]+20, e[1]-8, 52, n, True)
        if 22.9 < T < 24.15:     # the slurp
            k = seg(T, 22.9, 23.15); m = np.array([655., 620.+4*np.sin(T*20)]); b = e+[20, -22]; j = 1-seg(T, 23.75, 24.15); q0 = mix(m, b, 1-k) if k < 1 else m
            for i in range(5): o = (i-2)*7; st_ = mix(m, b, j); f.stroke([st_+[o, 0], (st_+q0)/2+[o*1.4+9*np.sin(T*22+i), 44*j*k], q0+[0, o*.3]], 9, (AMBER, HOT)[i % 2], dry=0, taper=(1, 1, 1))
def draw(n, ss=1.):
    T = n/FPS; f = Frame(3000+n//2, ss, -8); f.rng = np.random.default_rng(3000+n//2); c = cam(T); kick = sum((14+6*i)*np.exp(-(T-tc)*9) for i, (tc, _) in enumerate(CROSS) if T >= tc)+30*np.exp(-abs(T-20.45)*8); a = np.array([np.sin(T*61), np.cos(T*53)])*kick*.6
    f.camera(c[0], c[1], c[2], c[3], tuple(a)); v = view(f); h = head(T); w = float(SIZE(T)) if T < 10.7 else 190.; f.lift = .16; f.cool = (-.4, -.85, .3); f.warm = (h[0], h[1], 170+w*.7)
    world(f, T, n, v, h, w, c); strings(f, T, n, v, h)
    if v[0] < 900 and v[3] > 100: stall(f, -170, 720, 116, T*8); pot(f, -70, 660, 84, T*9)
    walkers(f, T, v, h); front = T < 1.1
    if not front and T < 19: cook_at(f, T, n, v, h)
    if front: cook_at(f, T, n, v, h); f.form(f.poly([(-575, 694), (235, 694), (235, 735), (-575, 735)]), inflate=16, outline=6, **CLOTH); pot(f, -70, 660, 84, T*9)
    if T < 10.6 and h[1]-w*8 < v[3]+200: koi(f, trail(T, w*7.6, 12, w*.42, T*17), w, T*13, mouth=.5+.5*np.sin(T*9))
    if T >= 10.6: dragon(f, T, n, v)
    if T > 19: cook_at(f, T, n, v, h)
    splash(f, T, v); sp = np.hypot(*(head(T+.02)-head(T-.02)))/.04
    if sp > 1900 and T > 11:     # wind past the camera
        u = (head(T)-head(T-.03)); u /= np.hypot(*u); P = []; q = np.array([-u[1], u[0]]); R = f.rng
        for _ in range(int(min(70, sp/45))): p = np.array([R.uniform(v[0], v[2]), R.uniform(v[1], v[3])]); l = R.uniform(120, 520); k = R.uniform(1.5, 5)/c[2]; P.append([p, p-u*l*.4+q*k, p-u*l, p-u*l*.4-q*k])
        f.put(batch(f, P[::2]), LIGHT); f.put(batch(f, P[1::2]), AMBER)
    if v[1] < SURF:
        sky = v[1] < -1500; box = (v[0], max(v[1], -1250), v[2], SURF); r = np.random.default_rng(88); P, G = [], []; warm_end = seg(T, 22.4, 24)
        if box[3] > box[1]:
            area = (box[2]-box[0])*(box[3]-box[1])/1e6; m = int(np.clip(area*120, 0, 520)); tw = box[2]-box[0]; th = box[3]-box[1]
            for _ in range(m): l = r.uniform(40, 130); x = v[0]+(r.uniform(0, tw)-T*260-c[0]) % tw; y = box[1]+(r.uniform(0, th)+T*2300*r.uniform(.8, 1.2)-c[1]) % th; k = r.uniform(.8, 2.1)/c[2]**.6; (G if np.hypot(x-h[0], y-h[1]) < w*6 or r.random() < warm_end else P).append([(x, y), (x-l*.11+k, y+l*.6), (x-l*.18, y+l), (x-l*.11-k, y+l*.6)])
            if P: f.put(batch(f, P), MID)
            if G: f.put(batch(f, G), AMBER)
    return f
if __name__ == '__main__':     # python film.py sheet t0 t1 count
    from PIL import Image
    t0, t1, k = float(sys.argv[2]), float(sys.argv[3]), int(sys.argv[4]); cols = 5; im = []; a = time.time()
    for q in np.linspace(t0, t1, k): im.append(draw(min(NF-1, int(q*FPS)), .4).render(COLOR).resize((480, 270), Image.LANCZOS))
    s = Image.new('RGB', (480*cols, 270*-(-k//cols))); [s.paste(m, (j % cols*480, j//cols*270)) for j, m in enumerate(im)]; s.save(sys.argv[5]); print(NF, 'frames', round((time.time()-a)/k, 2), 's per drawing')
