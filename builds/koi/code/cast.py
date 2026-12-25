"""Koi: cast and world. One golden fish, the dragon it becomes, a street cook, a wet city at night."""
from kit import *
from scipy.spatial import cKDTree
WINE, CRIM = 13, 14
COLOR = np.array([(7,9,13),(22,27,36),(70,78,92),(150,158,168),(238,238,230),
                  (74,34,6),(186,84,6),(246,146,14),(255,202,66),(255,247,216),
                  (5,34,44),(14,104,114),(134,226,214),(74,8,20),(206,28,40)], np.float32)
MONO = np.array([(9,)*3,(24,)*3,(58,)*3,(124,)*3,(236,)*3,(44,)*3,(104,)*3,(182,)*3,(226,)*3,(252,)*3,(26,)*3,(74,)*3,(176,)*3,(34,)*3,(92,)*3], np.float32)
GOLD = dict(ramp=(EMBER, RED, ORANGE, AMBER, HOT), cuts=(.2, .4, .62, .86), warm=0, cool=.85, flat=.12)
def mix(a, b, t): return a+(b-a)*t
def ease(t): t = np.clip(t, 0, 1); return t*t*(3-2*t)
def seg(t, a, b): return float(np.clip((t-a)/(b-a), 0, 1))
def out(t): return 1-(1-np.clip(t, 0, 1))**3
def shake(f, a): return tuple(f.rng.normal(0, a, 2))

def batch(f, polys):
    """Many small polygons in one mask."""
    surf = skia.Surface(f.w, f.h); c = surf.getCanvas(); c.clear(0xFF000000); c.scale(f.ss, f.ss)
    c.concat(skia.Matrix.MakeAll(float(f.R[0, 0]), float(f.R[0, 1]), float(f.t[0]), float(f.R[1, 0]), float(f.R[1, 1]), float(f.t[1]), 0, 0, 1)); p = skia.Paint(Color=0xFFFFFFFF, AntiAlias=True)
    for q in polys:
        h = skia.Path(); h.addPoly([skia.Point(float(a), float(b)) for a, b in q], True); c.drawPath(h, p)
    return surf.toarray()[:, :, 0] > 127

# ---------- scaled bodies ----------
def ribbon(f, pts, width, size, parts=1, seed=3, patch=.55, glow=1., belly=True, light=(-.3, -1), order=None, phase=0., fins=None):
    """A scaled body along a curve. width: radii along it. size: scale length. Drawn in chunks so loops can cross over."""
    p = spline(pts, 34); d = np.gradient(p, axis=0); L = np.hypot(d[:, 0], d[:, 1])+1e-6; n = np.stack([-d[:, 1], d[:, 0]], 1)/L[:, None]; s = np.cumsum(L)
    r = np.interp(np.linspace(0, 1, len(p)), np.linspace(0, 1, len(width)), width); cut = np.linspace(0, len(p)-1, parts+1).astype(int); L0 = np.array(light, float)/np.hypot(*light)
    for c in (order or range(parts)):
        a, b = cut[c], min(len(p), cut[c+1]+3); q, m, w = p[a:b], n[a:b], r[a:b]; o = max(2.5, w.max()*.05)
        if fins: fins(a/len(p), b/len(p), q, m, w)
        f.put(f.poly(np.vstack([q+m*(w+o)[:, None], (q-m*(w+o)[:, None])[::-1]])), BLACK); k = f.poly(np.vstack([q+m*w[:, None], (q-m*w[:, None])[::-1]])); ys, xs = np.where(k)
        if not len(ys): continue
        I = np.linalg.inv(f.R); P = (np.stack([xs, ys], 1)/f.ss-f.t)@I.T; _, i = cKDTree(q).query(P, workers=1); off = P-q[i]; v = (off*m[i]).sum(1)/w[i]; u = s[a:b][i]/size
        nrm = m[i]*v[:, None]; st = f.streak(None, 70, 1.6)[ys, xs]-.5; lit = .42*glow+.5*(nrm@L0)+.22*np.sqrt(np.clip(1-v*v, 0, 1))+st*.3
        rows = np.maximum(2., np.round(w[i]/size*1.15)); row = np.floor(u); x = u-row; y = v*rows+.5*(row % 2); y = y-np.floor(y)-.5; e = np.hypot(x*.92, y*1.5); edge = np.abs(e-.74) < .1; tip = (e < .34) & (x > .1)
        tone = np.full(len(ys), EMBER, np.uint8)
        for lim, t in ((.1, RED), (.36, ORANGE), (.66, AMBER), (.96, HOT)): tone[lit > lim] = t
        if patch: spot = f.tex(u*.5, v*1.1+seed, 3.2, seed) > patch; tone[spot & (lit > .12)] = LIGHT; tone[spot & (lit > .34)] = PAPER
        sc = edge & (np.abs(v) < .9); tone[sc & (lit > .36)] = RED; tone[sc & (lit <= .36)] = BLACK; tone[tip & (lit > .5) & ~sc] = HOT
        if belly: bl = v*np.sign((m[i]@-L0)+1e-6) > .62; tone[bl] = np.where((u*1.4 % 1) < .16, EMBER, np.where(lit[bl.nonzero()[0]] > .0, AMBER, ORANGE) if False else AMBER)[bl]
        f.ids[ys, xs] = tone
    return p, n, r
def fan(f, base, ang, L, spread, phase=0., rays=9, tone=ORANGE, rim=AMBER, curl=.3, torn=.22):
    """A fin: translucent membrane with rays, rippling."""
    b = np.array(base, float); tips = []; lines = []
    for i in range(rays):
        u = i/(rays-1)-.5; a = np.deg2rad(ang+u*spread); l = L*(1-.5*abs(u)**1.6)*(1+.1*np.sin(phase*1.3+i*1.9)); c = curl*np.sin(phase+u*3.2); m = b+np.array([np.cos(a), np.sin(a)])*l*.55; a2 = a+c; e = m+np.array([np.cos(a2), np.sin(a2)])*l*.45; tips.append(e); lines.append((b, m, e))
    k = f.poly(np.vstack([[b], spline(np.array(tips), 6), [b]])); f.put(f.grow(k, max(2, L*.016)) & ~k, BLACK)
    f.put(k, EMBER); f.put(k & (f.streak(ang, 70, 2) > torn), tone)
    for q in lines: f.stroke(q, max(1.6, L*.03), rim, dry=.1, taper=(1.3, 1, .5), clip=k)
    return k
def koi(f, pts, w, phase=0., seed=3, glow=1., mouth=0.):
    """pts run nose to tail. w is the thickest half-width."""
    p = spline(pts, 34); n = len(p); at = lambda u: p[int(u*(n-1))]
    dr = lambda u: np.degrees(np.arctan2(*(p[min(n-1, int(u*(n-1))+3)]-p[max(0, int(u*(n-1))-3)])[::-1])); sg = 1 if p[-1][0] < p[0][0] else -1
    t = dr(.98); fan(f, at(.95), t-26, w*3.1, 44, phase, 8); fan(f, at(.95), t+26, w*3.1, 44, phase+1, 8)
    fan(f, at(.42), dr(.42)+sg*62, w*2.5, 78, phase+.5, 10); fan(f, at(.66), dr(.66)-sg*48, w*1.5, 46, phase+2, 6)
    fan(f, at(.3), dr(.3)-sg*64, w*2.2, 60, phase+3, 8, tone=RED)
    ribbon(f, pts, [w*.34, w*.78, w*.98, w, w*.9, w*.68, w*.42, w*.3], w*.42, 1, seed, glow=glow, light=(0, -1))
    fan(f, at(.28)+np.array([0, w*.25]), dr(.28)-sg*30, w*2., 56, phase+1.6, 8)
    h = p[0]; a = np.deg2rad(dr(.04)+180); d = np.array([np.cos(a), np.sin(a)]); q = np.array([-d[1], d[0]])*(1 if d[0] > 0 else -1); g = lambda x, y: h-d*w*x+q*w*y
    f.form(f.blob([g(-.12, .02), g(.1, -.42), g(.72, -.8), g(1.25, -.82), g(1.5, -.1), g(1.3, .7), g(.6, .68), g(.08, .4)]), inflate=w*.7, outline=w*.04, **GOLD)
    f.stroke([g(1.3, -.75), g(1.56, 0), g(1.3, .7)], w*.09, EMBER, dry=.1)
    f.put(f.oval(*g(-.02, .16), w*(.12+.1*mouth), w*(.08+.2*mouth), np.degrees(a)), BLACK)
    for y, l in ((.3, 1.3), (.42, .9)): f.stroke([g(.06, y), g(-.3*l, y+.3), g(-.1-.3*l, y+.75*l+.1*np.sin(phase))], w*.08, AMBER, dry=0, taper=(1, .8, .2))
    e = g(.56, -.24); f.put(f.oval(*e, w*.25, w*.25), BLACK); f.put(f.oval(*e, w*.2, w*.2), PAPER); f.put(f.oval(*(e+d*w*.03), w*.12, w*.13), BLACK); f.put(f.oval(*(e+d*w*.07-q*w*.07), w*.045, w*.045), PAPER)

# ---------- the dragon ----------
def horn(f, g, s, far=False):
    r = dict(ramp=(BLACK, DARK, MID, LIGHT, PAPER), warm=0, cool=.95, flat=.16) if not far else dict(ramp=(BLACK, DARK, DARK, MID, LIGHT), warm=0, cool=.9, flat=.1)
    for q, w in (([(-.5, -.85), (-1.0, -1.65), (-1.75, -2.1), (-2.5, -2.2)], (.2, .17, .12, .03)), ([(-1.0, -1.6), (-.95, -2.15), (-1.2, -2.6)], (.13, .1, .02)), ([(-1.65, -2.05), (-1.75, -2.5), (-2.15, -2.8)], (.1, .08, .02))): f.form(f.limb(g(*q), [a*s for a in w]), inflate=s*.16, outline=s*.03, **r)
def whisker(f, a, s, phase, L=4.2, up=-1, dir=(-1, 0)):
    d = np.array(dir, float); q = np.array([-d[1], d[0]])*up; pts = [np.array(a)+d*s*L*u+q*s*(1.1*np.sin(u*5-phase)*u**.7+.6*u) for u in np.linspace(0, 1, 7)]
    f.put(f.limb(pts, [s*.14, s*.11, s*.08, s*.03]), BLACK); f.put(f.limb(pts, [s*.09, s*.075, s*.05, s*.015]), AMBER); f.stroke(pts[:5], s*.05, HOT, dry=.2)
def dragon_head(f, x, y, s, rot=0, flip=1, jaw=.4, phase=0., look=(0, 0), lid=0., soft=False, noodle=False):
    """Profile facing +x. Koi face grown huge: barbels, round gold eye, white forehead patch."""
    g = T(x, y, s, rot, flip); back = lambda a: (180+a+rot) if flip > 0 else (-a+rot)
    for i, (px, py, a, L) in enumerate(((-.9, -.75, 22, 2.7), (-1.2, -.2, 4, 3.1), (-1.1, .45, -14, 2.8), (-.8, .9, -34, 2.2))): fan(f, g((px, py))[0], back(a), s*L, 40, phase+i*.9, 7, tone=(ORANGE, RED)[i % 2], curl=.5)
    horn(f, T(x+.28*s*flip, y-.1*s, s*.94, rot, flip), s, far=True)
    o = jaw*30; h = T(*g((-.35, .42))[0], s, rot+o*flip, flip); f.form(f.blob(h((-.5, -.1), (.5, -.12), (1.5, -.22), (2.15, -.2), (2.2, .1), (1.5, .36), (.4, .58), (-.45, .5))), inflate=s*.4, outline=s*.04, **GOLD)
    m = f.poly(np.vstack([g((-.35, .2), (.6, .24), (2.15, .12)), h((2.1, -.2), (.9, -.12), (-.3, .1))])); f.put(m, WINE); f.put(m & (f.streak(rot, 60, 2) > .6), CRIM)
    if jaw > .15: f.form(f.limb(h((.1, -.02), (.9, -.26*jaw-.1), (1.6, -.1)), [s*.16, s*.15, s*.04]) & f.grow(m, s*.05), ramp=(WINE, CRIM, CRIM, LIGHT, PAPER), inflate=s*.15, outline=0, warm=0)
    for tx in (.5, .85, 1.2, 1.5): f.put(f.poly(h((tx, -.12), (tx+.22, -.16), (tx+.13, -.16-.28*min(1, .35+jaw)))), PAPER)
    f.form(f.blob(g((-1.25, -.2), (-.9, -.85), (-.2, -1.02), (.55, -.72), (1.2, -.5), (1.75, -.66), (2.35, -.42), (2.42, .02), (2.1, .24), (1.2, .22), (.3, .36), (-.6, .6), (-1.15, .4))), inflate=s*.75, outline=s*.045, **GOLD)
    for tx, l in ((2.12, .5), (1.75, .34), (1.4, .28), (1.05, .34), (.7, .24)): f.put(f.poly(g((tx-.13, .16), (tx+.12, .14), (tx-.02, .16+l*min(1, .45+jaw)))), PAPER)
    f.put(f.blob(g((-.55, -.96), (-.1, -1.0), (.35, -.8), (.2, -.62), (-.25, -.68), (-.6, -.75))), PAPER)
    for i in range(9): a = i/8; q = g((-1.0+.35*(i % 3)*.9, -.35+.3*(i//3)))[0]; f.stroke([q+[-s*.1, -s*.1], q+[s*.03*flip, 0], q+[-s*.1, s*.1]], s*.05, RED, dry=.05, taper=(.6, 1, .6))
    f.form(f.oval(*g((2.1, -.42))[0], s*.26, s*.2, rot), inflate=s*.18, outline=s*.03, **GOLD); f.put(f.oval(*g((2.2, -.4))[0], s*.1, s*.06, rot+20*flip), BLACK)
    for q in ([(1.75, -.1), (1.2, -.02), (.6, .02)], [(1.5, -.3), (1.1, -.26), (.75, -.3)]): f.stroke(g(*q), s*.05, RED, dry=.15)
    e = g((.28, -.32))[0]; f.put(f.oval(*e, s*.42, s*.38, rot), BLACK); E_ = f.oval(*e, s*.34, s*.31, rot); f.put(E_, AMBER); f.put(f.oval(*e, s*.27, s*.25, rot) & E_, HOT); pu = g((.28+look[0]*.16, -.32+look[1]*.14))[0]
    f.put(f.oval(*pu, s*(.15 if soft else .065), s*(.19 if soft else .24), rot) & E_, BLACK); f.put(f.oval(*(pu+[s*.07, -s*.09]), s*.05, s*.05) & E_, PAPER)
    if lid: f.put(E_ & f.poly(g((-.2, -.75), (.8, -.75), (.8, -.63+.62*lid), (-.2, -.63+.62*lid))), ORANGE); f.stroke(g((-.1, -.63+.62*lid), (.28, -.6+.64*lid), (.68, -.63+.62*lid)), s*.05, BLACK, dry=0)
    f.form(f.limb(g(*([(-.3, -.5), (.2, -.78), (.8, -.6)] if soft else [(-.3, -.72), (.25, -.68), (.86, -.4)])), [s*.1, s*.16, s*.08]), inflate=s*.14, outline=s*.03, **GOLD)
    horn(f, g, s); whisker(f, g((2.2, -.12))[0], s, phase, up=-flip, dir=(-flip*.82, -.3)); whisker(f, g((2.0, .1))[0], s, phase+1.4, 3.4, up=flip, dir=(-flip*.75, .5))

# ---------- the cook ----------
SKIN = dict(ramp=(BLACK, DARK, MID, MID, LIGHT), cool=.8, flat=.16, warm_cut=(.08, .3, .56, .84)); CLOTH = dict(ramp=(BLACK, DARK, MID, LIGHT, PAPER), flat=.14); DIM = dict(ramp=(BLACK, DARK, DARK, MID, LIGHT), flat=.16)
def cook_head(f, x, y, r, rot=0, flip=1, mood='shock', shine=.6, look=(0, 0), phase=0.):
    """Round glasses, white moustache, knotted red headcloth. shine: how much gold sits in the lenses."""
    g = T(x, y, r, rot, flip)
    for a, L in ((150, 1.0), (178, .8)): f.form(f.limb([g((-.72, -.42))[0], g((-.72+np.cos(np.deg2rad(a))*L*.5, -.42+np.sin(np.deg2rad(a))*L*.4+.08*np.sin(phase)))[0], g((-.72+np.cos(np.deg2rad(a))*L, -.3+np.sin(np.deg2rad(a))*L*.3+.2*np.sin(phase-1)))[0]], [r*.08, r*.13, r*.04]), ramp=(WINE, WINE, CRIM, CRIM, CRIM), warm_ramp=(WINE, CRIM, CRIM, ORANGE), inflate=r*.1, outline=r*.02)
    f.form(f.limb(g((-.1, .7), (-.15, 1.25)), [r*.4, r*.46]), inflate=r*.4, outline=r*.02, **DIM)
    f.form(f.blob(g((-.8, -.3), (-.5, -.85), (.15, -.98), (.72, -.7), (.86, -.1), (.78, .45), (.45, .9), (.02, .98), (-.5, .72), (-.78, .25))), inflate=r*.7, outline=r*.025, **SKIN)
    f.form(f.oval(*g((-.8, .04))[0], r*.16, r*.25, rot), inflate=r*.12, outline=r*.02, **SKIN)
    f.form(f.blob(g((-.88, -.28), (-.74, -.82), (-.1, -1.14), (.52, -1.02), (.86, -.56), (.88, -.36), (.3, -.56), (-.4, -.5))), ramp=(WINE, WINE, CRIM, CRIM, PAPER), warm_ramp=(WINE, CRIM, CRIM, ORANGE), inflate=r*.4, outline=r*.025, flat=.16)
    for q in ([(-.7, -.6), (0, -.82), (.7, -.64)], [(-.5, -.82), (.05, -.98), (.5, -.86)]): f.stroke(g(*q), r*.03, BLACK, dry=.3)
    up = {'shock': .16, 'awe': .12, 'grit': -.06, 'smile': .07}[mood]
    if mood == 'shock': m = f.blob(g((.06, .46), (.34, .4), (.6, .48), (.56, .84), (.3, .92), (.1, .8)))
    elif mood == 'awe': m = f.blob(g((.18, .56), (.36, .52), (.52, .57), (.48, .74), (.34, .78), (.22, .72)))
    elif mood == 'grit': m = f.blob(g((.0, .56), (.34, .5), (.68, .56), (.6, .74), (.3, .76), (.06, .72)))
    else: m = f.blob(g((-.02, .5), (.34, .6), (.7, .46), (.58, .74), (.34, .84), (.1, .74)))
    f.put(m, BLACK)
    if mood in ('grit', 'smile'): f.put(f.poly(g((.06, .56), (.34, .6), (.64, .54), (.6, .63), (.34, .69), (.1, .65))) & m, PAPER)
    if mood == 'shock': f.put(f.oval(*g((.34, .82))[0], r*.16, r*.09) & m, CRIM)
    f.form(f.blob(g((.24, -.02), (.46, .0), (.62, .2), (.5, .34), (.24, .33), (.16, .2))), inflate=r*.16, outline=r*.015, **SKIN)
    for sg in (-1, 1): w = .1*np.sin(phase*1.1+sg); f.form(f.limb(g((.36, .4), (.36+sg*.3, .4-.02), (.36+sg*.56, .52+w*(1 if mood == 'shock' else .4))), [r*.12, r*.12, r*.03]), ramp=(DARK, MID, LIGHT, PAPER, PAPER), warm_ramp=(LIGHT, PAPER, AMBER, HOT), inflate=r*.1, outline=r*.02, flat=.3)
    for ex, rr in ((.02, .29), (.64, .25)):
        c = g((ex, -.1))[0]; f.put(f.oval(*c, r*(rr+.055), r*(rr+.065), rot), BLACK); ln = f.oval(*c, r*rr, r*(rr+.01), rot); f.put(ln, DARK)
        op = {'shock': .16, 'awe': .15, 'grit': .09, 'smile': .05}[mood]
        if mood == 'smile': f.stroke(g((ex-.14, -.05), (ex, -.16), (ex+.14, -.05)), r*.05, PAPER, dry=0, clip=ln)
        else: f.put(f.oval(*c, r*.17, r*op, rot) & ln, PAPER); f.put(f.oval(*g((ex+look[0]*.08, -.1+look[1]*.08))[0], r*(.05 if mood == 'shock' else .075), r*(.06 if mood == 'shock' else .085)) & ln, BLACK)
        if shine:
            for k, t in ((1, RED), (.72, ORANGE), (.45, AMBER), (.22, HOT)): q = g((ex+.36*rr/.29*.55, -.1-.15*rr/.29))[0]; f.put(f.oval(*q, r*rr*k*shine*1.1, r*rr*k*shine*.8, 30) & ln, t)
        f.stroke(g((ex-rr*.7, -.1-rr*.2), (ex-rr*.4, -.1-rr*.75)), r*.035, PAPER, dry=0, clip=ln)
        f.form(f.limb(g((ex-.22, -.46-up+(.1 if mood != 'grit' else -.02)*(1 if ex < .3 else 0)), (ex, -.5-up), (ex+.22, -.46-up+(.1 if ex > .3 and mood != 'grit' else 0)+(.14 if mood == 'grit' and ex < .3 else 0))), [r*.05, r*.08, r*.04]), ramp=(MID, LIGHT, PAPER, PAPER, PAPER), warm_ramp=(LIGHT, PAPER, PAPER, HOT), inflate=r*.06, outline=r*.015, flat=.4)
    f.stroke(g((.29, -.14), (.36, -.18), (.42, -.14)), r*.05, BLACK, dry=0, taper=(1, 1)); f.stroke(g((-.26, -.12), (-.74, -.06)), r*.045, BLACK, dry=0, taper=(1, 1))
def cook_bust(f, x, y, r, **k):
    """Shoulders and apron under the head."""
    f.form(f.blob([(x-2.0*r, y+3.2*r), (x-1.75*r, y+1.6*r), (x-.8*r, y+1.05*r), (x+.5*r, y+1.05*r), (x+1.45*r, y+1.6*r), (x+1.7*r, y+3.2*r)]), inflate=r*.8, outline=r*.03, **DIM)
    f.form(f.poly([(x-.72*r, y+1.75*r), (x+.62*r, y+1.75*r), (x+.95*r, y+3.4*r), (x-1.0*r, y+3.4*r)]), inflate=r*.3, outline=r*.03, **CLOTH)
    for a, b in ((-.6, -.5), (.5, .36)): f.form(f.limb([(x+a*r, y+1.85*r), (x+b*r, y+1.12*r)], [r*.09, r*.09]), inflate=r*.08, outline=r*.02, **CLOTH)
    cook_head(f, x, y, r, **k)
def cook(f, x, y, s, phase=0., run=1., flip=1, lean=14, arms=None, mood='shock', shine=.5, ladle=True, back=False):
    """Full figure. (x, y) is the hip."""
    g = T(x, y, s, lean*flip, flip); sw = np.sin(phase)
    def leg(p, w):
        a = np.deg2rad(6+46*np.sin(p)*run); b = a-np.deg2rad(12+70*max(0, np.cos(p))*run); k = np.array([np.sin(a)*1.9, .3+np.cos(a)*1.9]); e = k+[np.sin(b)*1.9, np.cos(b)*1.9]; f.form(f.limb(g((0, .3), k, e), [s*.8, s*.62, s*.4]), inflate=s*.55, outline=s*.07, **w); t = np.degrees(b)
        h = T(*g(e)[0], s, (lean-t)*flip, flip); f.form(f.blob(h((-.35, -.1), (.4, -.15), (1.0, .18), (1.0, .4), (-.4, .4))), inflate=s*.25, outline=s*.06, **w)
    def arm(q, w): f.form(f.limb(g(*q), [s*.5, s*.46, s*.34]), inflate=s*.4, outline=s*.07, **w); e = g(q[-1])[0]; f.form(f.oval(*e, s*.48, s*.44), inflate=s*.35, outline=s*.06, **SKIN); return e
    A = arms or ([(.1, -2.5), (1.2+.6*sw, -1.6), (2.4+.5*sw, -2.2-.6*sw)], [(.1, -2.5), (-1.0-.6*sw, -1.5), (-.4-1.2*sw, -.5)])
    arm(A[1], DIM); leg(phase+np.pi, DIM); leg(phase, CLOTH)
    f.form(f.blob(g((-.95, -2.6), (0, -3.1), (.95, -2.5), (1.3, -1.0), (1.05, .5), (-.95, .6), (-1.15, -.9))), inflate=s*1.0, outline=s*.07, **DIM)
    if not back: f.form(f.poly(g((-.1, -2.4), (.9, -2.3), (1.34, -.9), (1.25, 1.7+.2*sw), (-.3, 1.6-.2*sw), (-.2, -.8))), inflate=s*.5, outline=s*.06, **CLOTH)
    else:
        f.stroke(g((-1.0, -.7), (0, -.6), (1.15, -.75)), s*.22, LIGHT, dry=.1, taper=(1, 1)); f.stroke(g((0, -.6), (-.35, .2), (-.5, .9)), s*.16, LIGHT, dry=.1)
    h = g((.35, -4.2))[0]
    if back: f.form(f.oval(*h, s*1.2, s*1.3), inflate=s, outline=s*.06, **SKIN); f.form(f.blob(T(*h, s*1.35, lean*flip, flip)((-.95, .1), (-.8, -.7), (0, -1.02), (.8, -.7), (.95, .1), (0, -.1))), ramp=(WINE, WINE, CRIM, CRIM, PAPER), warm_ramp=(WINE, CRIM, CRIM, ORANGE), inflate=s*.6, outline=s*.06, flat=.14)
    else: cook_head(f, h[0], h[1], s*1.35, lean*.5*flip, flip, mood, shine, phase=phase*1.4)
    e = arm(A[0], CLOTH)
    if ladle: q = g(np.array(A[0][-1])+[.9, -2.1])[0]; f.stroke([e, q], s*.17, LIGHT, dry=0, taper=(1, 1)); f.form(f.oval(*q, s*.62, s*.44, 20*flip), inflate=s*.3, outline=s*.07, **CLOTH)

# ---------- the city ----------
def rain(f, n=240, ang=100, box=(-400, -400, 2400, 1500), L=(40, 130), w=1.5, light=None, rad=700):
    r = f.rng; a = np.deg2rad(ang); d = np.array([np.cos(a), np.sin(a)]); q = np.array([-d[1], d[0]]); P = [[], []]
    for _ in range(n):
        p = np.array([r.uniform(box[0], box[2]), r.uniform(box[1], box[3])]); l = r.uniform(*L); k = w*r.uniform(.5, 1.5); near = light is not None and np.hypot(*(p-light)) < rad*r.uniform(.5, 1.2); P[int(near)].append((p, p+d*l*.7+q*k*.5, p+d*l, p+d*l*.7-q*k*.5))
    if P[0]: f.put(batch(f, P[0]), MID)
    if P[1]: f.put(batch(f, P[1]), AMBER)
def ripples(f, x, y, r, n=3, tone=AMBER, sq=.26, w=6):
    a = np.linspace(0, 2*np.pi, 40)
    for i in range(n): R = r*(1-.26*i); f.stroke(np.stack([x+np.cos(a)*R, y+np.sin(a)*R*sq], 1)[f.rng.integers(0, 6):-f.rng.integers(1, 6)], w*(1-.2*i), tone, dry=.25, taper=(.3, 1, 1, .3))
def crown(f, x, y, r, h, k=1., tones=(BLUE, ICE, AMBER, HOT), n=17):
    """Splash crown: ragged jets leaning outward, drawn back to front."""
    for j, tone in enumerate(tones):
        q = 1-.2*j; top = []
        for i in range(n*2+1):
            u = i/(n*2)*2-1; e = (1 if i % 2 else .42)*f.rng.uniform(.6, 1.15); top.append((x+u*r*(1+.55*k*abs(u)*(i % 2))*q, y-h*k*q*e*(1-.45*u*u)))
        m = f.poly([(x-r*q*.8, y+r*.1)]+top+[(x+r*q*.8, y+r*.1), (x, y+r*.2)]); f.put(m & (f.streak(90, 60, 2.2) > .2), tone)
def drops_up(f, x, y, r, n, size=(2, 12), tone=HOT):
    P = []
    for _ in range(n): a = f.rng.uniform(-np.pi*.95, -np.pi*.05); d = f.rng.uniform(.2, 1)*r; s = size[0]+(size[1]-size[0])*f.rng.random()**3; c = np.array([x+np.cos(a)*d, y+np.sin(a)*d]); t = np.array([np.cos(a), np.sin(a)]); q = np.array([-t[1], t[0]]); P.append((c-t*s*2.6, c+q*s*.8, c+t*s*.9, c-q*s*.8))
    f.put(batch(f, P), tone)
def wet(f, y0, lights, depth=650, seed=0):
    """Wet ground below y0: every light leaves a broken vertical streak. lights: (x, width, tones dark to bright, strength)."""
    xx, yy = f.world(); m = yy > y0; d = np.clip((yy-y0)/depth, 0, 1); st = f.streak(0, 130, 3.2); f.ids[m] = BLACK; f.ids[m & (st > .86-.1*d)] = DARK; wob = f.tex(yy*2.4, xx*.2, 60, seed+int(f.seed) % 5)
    for x, w, tones, k in lights:
        e = np.abs(xx-x+wob*w*.5)/(w*(1+1.6*d)); v = k*(1.12-e)*(1-.55*d)+(st-.5)*1.15
        for i, t in enumerate(tones): f.ids[m & (e < 1.25) & (v > .34+.2*i)] = t
def lantern(f, x, y, s, sway=0., lit=1):
    g = T(x, y, s, sway); f.stroke(g((0, -2.4), (0, -1)), s*.08, MID, dry=0, taper=(1, 1)); f.form(f.oval(*g((0, 0))[0], s*.86, s*1.02, sway), ramp=(WINE, CRIM, CRIM, ORANGE, AMBER) if lit else (BLACK, WINE, WINE, WINE, CRIM), cuts=(.12, .5, .84, .97), warm=0, cool=1, inflate=s*.8, outline=s*.06, flat=.1)
    for u in (-.5, 0, .5): f.stroke(g((u*.9, -.85), (u*1.35, 0), (u*.9, .85)), s*.05, WINE, dry=.1)
    for yy in (-1, 1): f.form(f.poly(g((-.42, yy*1.02-.12), (.42, yy*1.02-.12), (.42, yy*1.02+.12), (-.42, yy*1.02+.12))), inflate=s*.1, outline=0, **DIM)
    f.stroke(g((0, 1.1), (.1*np.sin(sway), 1.9)), s*.13, CRIM, dry=.3)
def wall(f, x0, x1, top, bot, seed, side=1, lit=.3, tone=DARK, sign=True):
    """A facade in perspective. x0 is the near edge, x1 the far edge. top and bot are (near, far) heights."""
    r = np.random.default_rng(seed); Q = lambda u, v: np.array([mix(x0, x1, u), mix(mix(top[0], top[1], u), mix(bot[0], bot[1], u), v)]); P = {BLACK: [], tone: [], ORANGE: [], AMBER: [], BLUE: []}; f.put(f.poly([Q(0, 0), Q(1, 0), Q(1, 1), Q(0, 1)]), BLACK)
    f.put(f.poly([Q(0, 0), Q(1, 0), Q(1, 1), Q(0, 1)]) & (f.streak(90, 160, 3) > .72), tone); nx, ny = 6, 9
    for i in range(nx):
        for j in range(ny):
            if r.random() < .16: continue
            a, b = (i+.2)/nx, (i+.8)/nx; c, d = (j+.2)/ny*.86, (j+.72)/ny*.86; k = r.random(); P[ORANGE if k < lit*.45 else AMBER if k < lit*.6 else BLUE if k < lit*.8 else tone].append((Q(a, c), Q(b, c), Q(b, d), Q(a, d)))
    for t, q in P.items():
        if q: f.put(batch(f, q), t)
    f.stroke([Q(0, 0), Q(.5, 0), Q(1, 0)], 5, MID, dry=.3, taper=(1, 1))
    if sign:
        for k in range(2):
            u = r.uniform(.1, .8); v = r.uniform(.25, .6); p = Q(u, v); w = (1-u*.75)*62*r.uniform(.7, 1.2); h = w*r.uniform(2.2, 3.4); x = p[0]+side*w*.7; t = [CRIM, BLUE, ORANGE][int(r.integers(3))]; m = f.poly([(x-w/2, p[1]), (x+w/2, p[1]), (x+w/2, p[1]+h), (x-w/2, p[1]+h)]); f.put(f.grow(m, 5), BLACK); f.put(m, {CRIM: WINE, BLUE: NAVY, ORANGE: EMBER}[t]); S = []
            for c in range(3):      # abstract strokes, no real writing
                cy = p[1]+h*(c+.5)/3
                for _ in range(4): a = r.uniform(-.3, .3)*w; b = cy+r.uniform(-.11, .11)*h; l = r.uniform(.12, .3)*w; S.append([(x+a-l, b), (x+a+l, b+r.uniform(-.1, .1)*w)] if r.random() < .6 else [(x+a, b-l), (x+a+r.uniform(-.1, .1)*w, b+l)])
            for q in S: f.stroke(q, max(2, w*.075), t, dry=0, taper=(1, .9))
def street(f, n=0, vy=470, warm=True, lan=True, lights=(), lit=.3):
    """The market street. Vanishing point (960, vy)."""
    f.ids[:] = BLACK; xx, yy = f.world(); sky = f.tex(xx, yy, 420, 5)+f.streak(8, 200, 3)*.8; f.ids[(yy < vy+60) & (sky > .95)] = DARK; H2 = []
    for i in range(16): r = np.random.default_rng(i+40); x = 660+i*38; h = r.uniform(90, 300); H2.append([(x, vy+60), (x, vy-h), (x+34, vy-h), (x+34, vy+60)])
    f.put(batch(f, H2), DARK); W_ = []
    for i in range(60): r = np.random.default_rng(i+90); x = r.uniform(665, 1250); y = r.uniform(vy-150, vy+20); W_.append([(x, y), (x+7, y), (x+7, y+9), (x, y+9)])
    f.put(batch(f, W_), RED); V = lambda x, y, u: (mix(x, 960, u), mix(y, vy, u))
    for sd, seeds in ((-1, (11, 12, 13, 14)), (1, (21, 22, 23, 24))):
        for k, (a, b, h) in reversed(list(enumerate(((-.25, .28, -900), (.3, .52, -620), (.54, .7, -980), (.72, .83, -700))))): X = 960+sd*1150; wall(f, V(X, 0, a)[0], V(X, 0, b)[0], (V(X, h, a)[1], V(X, h, b)[1]), (V(X, 1010, a)[1], V(X, 1010, b)[1]), seeds[k], -sd, lit)
    L = [(500, 60, (WINE, CRIM), .9), (1420, 60, (WINE, CRIM), .9), (960, 150, (EMBER, RED), .55), (760, 34, (NAVY, BLUE), .9), (1210, 40, (NAVY, BLUE), .85)]+list(lights); wet(f, vy+78, L)
    if lan:
        for i, u in enumerate((.66, .5, .32, .1)):
            for sd in (-1, 1): x, y = V(960+sd*760, -40, u); lantern(f, x, y, 64*(1-u)+6, 7*np.sin(n*.35+i+sd))
            a, b = V(960-1000, -260, u), V(960+1000, -260, u); f.stroke([a, (960, (a[1]+b[1])/2+90*(1-u)), b], 4*(1-u)+1.5, MID, dry=.1, taper=(1, 1))
def stall(f, x, y, s, n=0, steam=True):
    """Noodle stall: striped awning, counter, pot."""
    g = T(x, y, s); f.form(f.poly(g((-3.2, 0), (3.2, 0), (3.1, 2.1), (-3.1, 2.1))), inflate=s*.4, outline=s*.05, **DIM)
    for i in range(7): f.stroke(g((-2.9+i*.97, .25), (-2.9+i*.97, 1.95)), s*.05, BLACK, dry=.2, taper=(1, 1))
    f.form(f.poly(g((-3.45, -.22), (3.45, -.22), (3.45, .12), (-3.45, .12))), inflate=s*.14, outline=s*.05, **CLOTH)
    for sx in (-3.1, 3.1): f.form(f.limb(g((sx, -.2), (sx, -4.1)), [s*.09, s*.09]), inflate=s*.09, outline=s*.04, **DIM)
    for i in range(8): a, b = -3.8+i*.95, -3.8+(i+1)*.95; m = f.blob(g((a*.86, -4.9), (b*.86, -4.9), (b, -3.95), ((a+b)/2, -3.62+.05*np.sin(n*.5+i)), (a, -3.95))); f.form(m, inflate=s*.5, outline=s*.04, **(dict(ramp=(WINE, WINE, CRIM, CRIM, CRIM), warm_ramp=(WINE, CRIM, CRIM, ORANGE), flat=.2) if i % 2 else CLOTH))
def pot(f, x, y, s, n=0):
    g = T(x, y, s); f.form(f.blob(g((-1, -.5), (1, -.5), (.95, .35), (.5, .75), (-.5, .75), (-.95, .35))), inflate=s*.6, outline=s*.05, **DIM); f.form(f.oval(*g((0, -.52))[0], s*1.04, s*.2), inflate=s*.1, outline=s*.04, **CLOTH); f.put(f.oval(*g((0, -.52))[0], s*.88, s*.13), EMBER); f.put(f.oval(*g((.1, -.52))[0], s*.6, s*.07), ORANGE)
    for i, dx in enumerate((-.45, 0, .5)): f.stroke([g((dx+.22*k**.6*np.sin(n*.4+i*2-k), -.7-k*.75))[0] for k in range(5)], s*(.3-.05*i), (MID, LIGHT, MID)[i], dry=.72, taper=(.3, 1, .9, .5, 0))
def bowl(f, x, y, s, n=0, steam=True):
    g = T(x, y, s)
    if steam:
        for i, dx in enumerate((-.4, .1, .5)): f.stroke([g((dx+.2*k**.6*np.sin(n*.4+i*2-k), -.4-k*.6))[0] for k in range(5)], s*.2, (MID, LIGHT, MID)[i], dry=.72, taper=(.3, 1, .9, .5, 0))
    f.form(f.blob(g((-1, -.3), (1, -.3), (.78, .42), (.4, .72), (-.4, .72), (-.78, .42))), ramp=(WINE, WINE, CRIM, CRIM, PAPER), warm_ramp=(WINE, CRIM, CRIM, ORANGE), inflate=s*.6, outline=s*.05, flat=.18); f.put(f.oval(*g((0, -.3))[0], s*1.0, s*.26), PAPER); f.put(f.oval(*g((0, -.3))[0], s*.88, s*.2), RED)
    for i in range(7): f.stroke(g((-.7+i*.18, -.32), (-.5+i*.18, -.46-.05*(i % 2)), (-.28+i*.17, -.26)), s*.07, HOT if i % 2 else AMBER, dry=0, taper=(1, 1, 1))
    for a in (0, .12): f.stroke(g((.3+a, -.35), (1.25+a, -1.15)), s*.07, LIGHT, dry=0, taper=(1, .8))
