"""The goalkeeper: an original character. Patched moon suit, wide oval helmet, oversized gloves, long scarf."""
from ink import *
_form = Frame.form
def _lifted(s, m, *a, **k):
    k.setdefault('flat', getattr(s, 'lift', 0)); return _form(s, m, *a, **k)
Frame.form = _lifted
def T(cx, cy, s=1, rot=0, flip=1, sx=1.):
    r = np.deg2rad(rot); c, n = np.cos(r), np.sin(r)
    def g(*pts):
        p = np.array(pts, float)*[flip*s*sx, s]; return np.stack([p[:, 0]*c-p[:, 1]*n+cx, p[:, 0]*n+p[:, 1]*c+cy], 1)
    return g
WHITE = dict(ramp=(BLACK, DARK, MID, LIGHT, PAPER)); SHADE = dict(ramp=(BLACK, DARK, DARK, MID, LIGHT))

def scarf(f, pts, w=40, warm=.9):
    f.form(f.limb(pts, [w*.8, w, w*.8, w*.95, w*.25]), inflate=w, warm=warm, **SHADE)
    p = spline(pts, 12)
    for k in (-.4, .15, .5):
        f.stroke(p[4:-4:4]+[0, k*w], w*.09, BLACK, dry=.5)

def helmet(f, cx, cy, r, rot=0, flip=1, face=None, crack=False):
    g = T(cx, cy, r, rot, flip)
    f.form(f.limb(g((-.55, .78), (0, .95), (.5, .76)), [r*.16]*3), inflate=r*.15, **SHADE)
    f.form(f.blob(g((-1.08, .08), (-.92, -.56), (-.3, -.9), (.42, -.86), (.96, -.46), (1.1, .12), (.86, .64), (.1, .86), (-.74, .68))), inflate=r*.9, outline=max(2, r*.02), **WHITE)
    f.stroke(g((-.95, -.4), (-.5, -.72), (.1, -.82)), r*.035, BLACK, dry=.3)
    f.form(f.oval(*g((-.9, .1))[0], r*.2, r*.27, rot), inflate=r*.16, outline=max(2, r*.02), **SHADE)
    f.form(f.oval(*g((-.9, .1))[0], r*.09, r*.13, rot), inflate=r*.1, outline=0, **SHADE)
    vis = f.blob(g((-.5, .02), (-.36, -.46), (.2, -.64), (.78, -.46), (.98, .06), (.76, .46), (.2, .6), (-.34, .46)))
    f.put(f.grow(vis, r*.045), BLACK); f.put(vis, BLACK)
    if face: face(f, g, r, vis)
    if crack:
        c = float(crack)
        for q, at in (([(.97, -.02), (.84, -.16), (.88, -.3), (.72, -.43), (.5, -.5)], 0), ([(.84, -.16), (.72, -.2), (.66, -.14)], .4), ([(.88, -.3), (.98, -.36)], .5), ([(.72, -.43), (.6, -.36), (.62, -.28)], .7)):
            n = len(q)-1
            for i, (u, v) in enumerate(zip(q, q[1:])):
                if c > at+(1-at)*i/n: f.stroke(g(u, v), r*.06, BLACK, dry=0, taper=(.8, 1, .7), clip=vis); f.stroke(g(u, v), r*.024, PAPER, dry=.1, taper=(.7, 1, .5), clip=vis)
    return vis

def face(mood='fierce', look=(.12, 0), glow=None, reflect=0.):
    """reflect 0..1: how much of the visor the fire fills."""
    def d(f, g, r, vis):
        def P(*q): return g(*q)
        skin = f.blob(P((-.26, -.2), (-.1, -.5), (.28, -.58), (.62, -.44), (.74, -.06), (.66, .26), (.44, .5), (.2, .48), (-.1, .26))) & vis
        f.form(skin, ramp=(DARK, DARK, MID, MID, LIGHT), inflate=r*.5, outline=0, warm=1.05, cool=.9, warm_cut=(.06, .28, .56, .84), flat=.12)
        hair = f.blob(P((-.36, .12), (-.34, -.28), (-.1, -.6), (.3, -.68), (.66, -.54), (.8, -.2), (.68, -.3), (.5, -.4), (.36, -.36), (.2, -.43), (.04, -.32), (-.08, -.34), (-.12, -.14), (-.2, -.06))) & vis
        f.form(hair, ramp=(BLACK, BLACK, DARK, DARK, MID), inflate=r*.12, outline=r*.012, warm=.62, rough=.3, angle=50, flat=0)
        op, low = {'fierce': (.078, .085), 'strain': (.044, .12), 'soft': (.076, -.045), 'shock': (.125, -.06), 'shout': (.05, .12)}[mood]
        for ex, w in ((.12, .13), (.52, .112)):
            inn = 1 if ex < .3 else -1; hard = mood in ('fierce', 'strain', 'shout')
            e = f.blob(P((ex-w, -.055+(.02 if hard and inn < 0 else 0)), (ex-w*.2, -.06-op), (ex+w, -.055+(.02 if hard and inn > 0 else 0)), (ex, -.06+op*.75))) & vis
            f.put(f.grow(e, r*.018) & vis, BLACK)
            f.form(e, ramp=(MID, LIGHT, LIGHT, PAPER, PAPER), warm_ramp=(LIGHT, PAPER, PAPER, HOT), inflate=r*.07, outline=0, flat=.3)
            px, py = ex+look[0]*.35, -.06+look[1]; k = .7 if mood == 'shock' else 1
            f.put(f.oval(*P((px, py))[0], r*.056*k, r*.072*k) & e, BLACK); f.put(f.oval(*P((px+.02, py-.025))[0], r*.018, r*.02) & e, glow or PAPER)
            f.stroke(P((ex-w*1.3, -.2-op*.5+(low if inn < 0 else -low*.4)), (ex, -.2-op*.55), (ex+w*1.3, -.2-op*.5+(low if inn > 0 else -low*.4))), r*.066, BLACK, dry=.05, taper=(.5, 1, 1, .35), clip=vis)
        f.stroke(P((.34, -.02), (.41, .12), (.33, .155)), r*.026, BLACK, dry=.1, clip=vis)
        f.form(f.blob(P((.2, .015), (.33, .0), (.47, .035), (.46, .09), (.33, .06), (.21, .075))) & vis, ramp=(MID, LIGHT, PAPER, PAPER, PAPER), inflate=r*.03, outline=r*.01, warm=1, warm_ramp=(LIGHT, AMBER, AMBER, HOT), flat=.2)
        if mood == 'soft': f.stroke(P((.15, .25), (.33, .33), (.52, .215)), r*.034, BLACK, dry=0, clip=vis); f.stroke(P((.51, .18), (.56, .235)), r*.02, BLACK, dry=0, clip=vis)
        elif mood == 'shock': f.put(f.oval(*P((.33, .31))[0], r*.06, r*.05) & vis, BLACK)
        elif mood in ('strain', 'shout'):
            q = P((.04, .3), (.18, .19), (.5, .15), (.61, .24), (.5, .4), (.2, .42)) if mood == 'strain' else P((.08, .3), (.2, .17), (.5, .15), (.6, .28), (.48, .5), (.2, .5))
            m = f.blob(q) & vis; f.put(m, BLACK)
            f.put(f.poly(P((.14, .235), (.3, .2), (.54, .19), (.55, .235), (.42, .262), (.3, .252), (.16, .288))) & m, PAPER)
            if mood == 'strain': f.put(f.poly(P((.18, .385), (.34, .35), (.5, .345), (.46, .39), (.22, .41))) & m, LIGHT)
            f.stroke(P((.2, .1), (.06, .19), (.0, .31)), r*.026, BLACK, dry=.15, clip=vis); f.stroke(P((.5, .09), (.63, .15), (.66, .25)), r*.024, BLACK, dry=.15, clip=vis)
            f.stroke(P((.29, -.2), (.33, -.13)), r*.02, BLACK, dry=0, clip=vis); f.stroke(P((.36, -.2), (.35, -.14)), r*.02, BLACK, dry=0, clip=vis)
        else: f.stroke(P((.16, .315), (.33, .262), (.52, .3)), r*.042, BLACK, dry=0, clip=vis)
        if reflect:
            x, y = P((.74, -.36))[0]; R = r*(.07+.5*reflect)
            for k, t in ((1, RED), (.74, ORANGE), (.5, AMBER), (.28, HOT)):
                f.put(f.oval(x, y, R*k*1.15, R*k*.8, 34) & vis & ~f.grow(skin, 0.1) if reflect > .25 else f.oval(x, y, R*k*1.15, R*k*.8, 34) & vis, t)
    return d

def glove(f, cx, cy, s, rot=0, flip=1, spread=1., curl=0., sx=1., back=False, cuff=None):
    """Open goalkeeper glove, palm toward us, wrist at +y."""
    g = T(cx, cy, s, rot, flip, sx)
    f.form(f.limb(g((0, 1.2), (0, .78)), [s*.5, s*.46]), inflate=s*.4, outline=s*.03, **(cuff or SHADE))
    for x, a, L, w in [(-.5, -20, .92, .2), (-.18, -6, 1.12, .215), (.17, 7, 1.08, .215), (.49, 21, .86, .19)]:
        t = np.deg2rad(a*spread); L *= 1-curl; b = (x, -.38); m = (x+np.sin(t)*L*.5, -.38-np.cos(t)*L*.5); e = (x+np.sin(t*1.15)*L, -.38-np.cos(t*1.15)*L)
        f.form(f.limb(g(b, m, e), [s*w, s*w*1.05, s*w*.86]), inflate=s*w, outline=s*.028, **WHITE)
        for u in (.38, .7):
            q = np.array(b)*(1-u)+np.array(e)*u; n = np.array([np.cos(t), np.sin(t)])*w*.8
            f.stroke(g(q-n, q+[0, .04], q+n), s*.03, BLACK, dry=.15)
    f.form(f.limb(g((.45, .42), (.86, .12), (1.06, -.3)), [s*.27, s*.24, s*.19]), inflate=s*.24, outline=s*.028, **WHITE)
    f.form(f.blob(g((-.66, -.4), (-.2, -.56), (.25, -.55), (.66, -.36), (.7, .3), (.45, .8), (-.42, .8), (-.7, .3))), inflate=s*.5, outline=s*.028, **WHITE)
    if back:
        f.form(f.blob(g((-.46, -.3), (.46, -.3), (.4, .3), (-.4, .3))), inflate=s*.12, outline=s*.03, **SHADE)
    else:
        f.stroke(g((-.46, -.1), (0, .02), (.44, -.1)), s*.04, BLACK, dry=.25); f.stroke(g((.4, .0), (.12, .3), (.1, .68)), s*.04, BLACK, dry=.25)
    f.form(f.poly(g((-.56, .74), (.56, .74), (.54, .98), (-.54, .98))), inflate=s*.12, outline=s*.03, **SHADE)

def fist(f, cx, cy, s, rot=0, flip=1):
    """Closed fist punching toward +x."""
    g = T(cx, cy, s, rot, flip)
    f.form(f.limb(g((-1.3, .1), (-.75, .04)), [s*.46, s*.5]), inflate=s*.4, outline=s*.03, **SHADE)
    f.form(f.blob(g((-.8, -.5), (-.1, -.72), (.45, -.62), (.55, .5), (0, .72), (-.75, .55))), inflate=s*.5, outline=s*.03, **WHITE)
    for y, L in [(-.52, .62), (-.19, .72), (.15, .7), (.46, .58)]:
        f.form(f.limb(g((.1, y), (L*.75, y), (L, y+.02)), [s*.18, s*.2, s*.17]), inflate=s*.18, outline=s*.028, **WHITE)
    f.form(f.limb(g((-.45, .42), (-.05, .34), (.3, .12)), [s*.22, s*.21, s*.17]), inflate=s*.2, outline=s*.028, **WHITE)

def boot(f, x, y, s, rot=0, flip=1):
    g = T(x, y, s, rot, flip)
    f.form(f.blob(g((-.5, -.6), (.3, -.62), (.45, -.1), (1.05, .1), (1.2, .42), (-.55, .46))), inflate=s*.45, outline=max(2, s*.05), **WHITE)
    f.put(f.poly(g((-.6, .4), (1.22, .36), (1.2, .6), (-.58, .62))), BLACK); f.stroke(g((-.5, .42), (1.15, .4)), s*.07, LIGHT, dry=.3)
    f.form(f.limb(g((-.52, -.5), (.34, -.52)), [s*.17, s*.17]), inflate=s*.16, outline=max(2, s*.04), **SHADE); f.stroke(g((.3, -.2), (.52, .02), (.42, .34)), s*.07, BLACK, dry=.1); f.stroke(g((.62, -.02), (.78, .12), (.72, .36)), s*.06, BLACK, dry=.15)

def body(f, J, s):
    """J: joints in px. s: limb thickness in px. Far limbs first."""
    def arm(k):
        if k in J: f.form(f.limb(J[k], [s*.76, s*.72, s*.6]), inflate=s*.6, outline=max(2, s*.06), **(SHADE if k[0] == 'f' else WHITE)); bands(J[k], s*.55)
    def leg(k, b):
        if k in J:
            f.form(f.limb(J[k], [s*1.0, s*.92, s*.74]), inflate=s*.75, outline=max(2, s*.06), **(SHADE if k[0] == 'f' else WHITE)); bands(J[k], s*.7); q = J[k][1]; f.form(f.oval(q[0], q[1], s*.6, s*.66), inflate=s*.4, outline=max(2, s*.06), **SHADE)
            if b in J: boot(f, *J[b])
    def bands(q, w):
        p = spline(q, 20)
        for i in (8, 17, 24, 33):
            if i+1 < len(p):
                d = p[i+1]-p[i]; n = np.array([-d[1], d[0]])/(np.hypot(*d)+1e-6)*w
                f.stroke([p[i]-n*.9, p[i]+d*2, p[i]+n*.5], max(1.6, s*.07), BLACK, dry=.3)
    arm('farm'); leg('fleg', 'fboot')
    if 'pack' in J: f.form(f.blob(J['pack']), inflate=s*.6, outline=max(2, s*.06), **SHADE)
    leg('nleg', 'nboot')
    a, m, b = [np.array(q, float) for q in J['torso']]; ax = (b-a)/np.hypot(*(b-a)); n = np.array([-ax[1], ax[0]]); o = max(2, s*.06)
    f.form(f.blob([a-n*s*1.35-ax*s*.2, a-ax*s*.75, a+n*s*1.35-ax*s*.2, m+n*s*1.0, b+n*s*1.12, b+ax*s*.7, b-n*s*1.12, m-n*s*1.0]), inflate=s*1.05, outline=o, **WHITE)
    w = m*.35+b*.65; f.form(f.poly([w-n*s*1.2-ax*s*.16, w+n*s*1.2-ax*s*.16, w+n*s*1.2+ax*s*.2, w-n*s*1.2+ax*s*.2]) & f.limb(J['torso'], [s*1.3]*3), inflate=s*.2, outline=o, **SHADE)
    if 'rear' in J:
        f.form(f.blob([a-n*s*.8-ax*s*.3, a+n*s*.8-ax*s*.3, m+n*s*.8+ax*s*.15, m-n*s*.8+ax*s*.15]), inflate=s*.3, outline=o, **SHADE)
    for sg in (-1, 1): f.form(f.oval(*(a+n*sg*s*1.2), s*.62, s*.52, np.degrees(np.arctan2(ax[1], ax[0]))), inflate=s*.5, outline=o, **WHITE)
    if 'num' in J:
        x, y, k, r = J['num']; g = T(x, y, k, r)
        f.put(f.poly(g((-.28, -.55), (.05, -.9), (.28, -.9), (.28, .9), (-.06, .9), (-.06, -.42), (-.28, -.28))), BLACK)
    arm('narm')

# ---------- world ----------
def meteor(f, cx, cy, r, hot=(-1, .3), seed=2, plates=46, halo=1., heat=1., tail=1.1, spin=0., crack=1.):
    """Faceted boulder: big flat plates, molten seams, fire peeling off the leading side."""
    from scipy.spatial import cKDTree
    s = f.ss; yy, xx = f.world()[::-1]; dx, dy = (xx-cx)/r, (yy-cy)/r; d = np.hypot(dx, dy)
    h = np.array(hot, float); h /= np.hypot(*h); front = (dx*h[0]+dy*h[1])/(d+1e-3); rg = np.random.default_rng(seed)
    t = np.arctan2(dy, dx); lump = sum(a*np.sin(k*t+p) for k, a, p in zip((3, 5, 8, 13), (.03, .024, .016, .009), rg.uniform(0, 6, 4)))
    edge = 1+lump; st = f.streak(np.degrees(np.arctan2(h[1], h[0])), 190, 3.2)-.5
    reach = halo*(.07+.09*np.clip(front, 0, 1)+tail*np.clip(-front, 0, 1)**2); q = (d-edge)/reach+st*1.25; out = d >= edge
    for lim, c in ((1.0, EMBER), (.6, RED), (.33, ORANGE), (.15, AMBER), (.04, HOT)): f.ids[out & (q < lim)] = c
    ys, xs = np.where(~out)
    if not len(ys): return
    x, y = dx[ys, xs]/edge[ys, xs], dy[ys, xs]/edge[ys, xs]; z = np.sqrt(np.clip(1-x*x-y*y, 0, 1))
    P = rg.normal(size=(plates*2, 3)); P /= np.linalg.norm(P, axis=1)[:, None]; tilt = P+rg.normal(0, .3, P.shape); tilt /= np.linalg.norm(tilt, axis=1)[:, None]
    ca, sa = np.cos(spin), np.sin(spin); Q = np.array([[ca, 0, sa], [0, 1, 0], [-sa, 0, ca]]); P = P@Q.T; tilt = tilt@Q.T
    wob = f.tex(x, y, .09, seed)*.016
    dist, idx = cKDTree(P).query(np.stack([x+wob, y-wob, z], 1), k=2, workers=-1); gap = dist[:, 1]-dist[:, 0]; N = tilt[idx[:, 0]]
    v = (N[:, 0]*h[0]+N[:, 1]*h[1])*.85*heat+N[:, 2]*.08+st[ys, xs]*.2+(x*h[0]+y*h[1])*.25
    c = np.full(len(ys), BLACK, np.uint8)
    for lim, k in ((-.12, EMBER), (.5, RED), (.72, ORANGE), (.95, AMBER)): c[v > lim] = k
    glow = np.clip(.55+.6*(x*h[0]+y*h[1]), .12, 1.1)*heat; w = (.028+.03*f.tex(x, y, .3, seed+3).clip(-.7, 1.5))*glow*crack
    c[gap < w*2.1] = RED; c[gap < w*1.35] = ORANGE; c[gap < w*.7] = HOT
    f.ids[ys, xs] = c

def earth(f, cx, cy, r, sun=(-.6, -.6)):
    s = f.ss; yy, xx = f.world()[::-1]; dx, dy = (xx-cx)/r, (yy-cy)/r; d = np.hypot(dx, dy); m = d < 1
    nz = np.sqrt(np.clip(1-d*d, 0, 1)); st = f.streak(20, 110, 2)-.5; L = np.array(sun)/np.hypot(*sun)
    v = (dx*L[0]+dy*L[1])*.75+nz*.45+st*.2
    f.ids[(d >= .995) & (d < 1.022)] = BLUE; f.ids[(d >= .995) & (d < 1.008)] = ICE
    for lim, t in ((-9, BLACK), (.04, NAVY), (.34, BLUE)): f.ids[m & (v > lim)] = t
    land = f.tex(dx, dy, .5, 12) > .55; f.ids[m & land & (v > .22)] = NAVY; f.ids[m & land & (v > .8)] = BLUE
    cl = .62+.2*f.tex(dx*.4+dy*.1, dy*2.6-dx*.5, .3, 4)+st*.3; f.ids[m & (cl > .9) & (v > .3)] = ICE; f.ids[m & (cl > 1.0) & (v > .45)] = PAPER
    return m

def moon(f, line, warm=1., seed=4, slide=0.):
    """Ground below a horizon polyline, lit by f.warm with brush streaks and craters."""
    p = spline(line, 30); yy, xx = f.world()[::-1]
    hy = np.interp(xx, p[:, 0], p[:, 1])+f.tex(xx+slide, xx*0, 60, seed)*5; m = yy > hy
    dep = (yy-hy)/420; st = f.streak(f.angle*.3, 150, 2.)-.5; n = f.tex(xx+slide, yy*4, 260, seed)
    v = .3+n*.1+st*.5-dep*.25; f.ids[m] = BLACK; f.ids[m & (v > .36)] = DARK; f.ids[m & (v > .58)] = MID
    if f.warm is not None and warm:
        d = np.hypot((xx-f.warm[0])/900, (yy-hy)/260); w = warm*np.exp(-d*1.1)+st*.4+n*.07
        for lim, t in ((.36, EMBER), (.54, RED), (.74, ORANGE), (.97, AMBER)): f.ids[m & (w > lim)] = t
    return m

def crater(f, x, y, rx, ry, rim=LIGHT):
    f.put(f.oval(x, y, rx, ry), BLACK); a = np.linspace(.1*np.pi, .9*np.pi, 7)
    f.stroke(np.stack([x+np.cos(a)*rx*1.03, y+np.sin(a)*ry*1.1], 1), max(2, ry*.28), rim, dry=.35)

def speed(f, cx, cy, n, r0, r1, tones=(PAPER, LIGHT, ORANGE), w=(1, 5), arc=(0, 360)):
    for _ in range(n):
        a = np.deg2rad(f.rng.uniform(*arc)); R = f.rng.uniform(r0, r1); L = f.rng.uniform(.15, .5)*R; b = a+.04
        f.stroke([(cx+np.cos(a)*R, cy+np.sin(a)*R), (cx+np.cos((a+b)/2)*(R+L/2), cy+np.sin((a+b)/2)*(R+L/2)), (cx+np.cos(b)*(R+L), cy+np.sin(b)*(R+L))], f.rng.uniform(*w), int(f.rng.choice(tones)), dry=.3)

GLYPH = {'K': [[(0, 0), (.04, 1)], [(.62, 0), (.06, .52)], [(.2, .42), (.68, 1)]], 'R': [[(0, 0), (.03, 1)], [(0, .03), (.55, .06), (.5, .46), (.04, .5)], [(.22, .5), (.66, 1)]], 'A': [[(.34, 0), (0, 1)], [(.34, 0), (.7, 1)], [(.13, .64), (.56, .62)]]}
def lettering(f, word, x, y, s, rot, tone, w=.16, grow=1.):
    for ch in word:
        g = T(x, y, s, rot)
        for q in GLYPH[ch]:
            p = g(*q); f.put(ndi.binary_dilation(f.limb(p, [s*w*.62, s*w*.5]), iterations=int(s*.025*f.ss)), BLACK)
        for q in GLYPH[ch]: f.put(f.limb(g(*q), [s*w*.5, s*w*.56, s*w*.36]), tone)
        x += np.cos(np.deg2rad(rot))*s*.86; y += np.sin(np.deg2rad(rot))*s*.86; s *= grow

def burst(f, cx, cy, r0, r1, n, tone, squash=.7, rot=0):
    a = np.linspace(0, 2*np.pi, n*2, endpoint=False)+rot; R = np.where(np.arange(n*2) % 2, r0, r1)*f.rng.uniform(.65, 1.25, n*2)
    f.put(f.poly(np.stack([cx+np.cos(a)*R, cy+np.sin(a)*R*squash], 1)), tone)
