"""Draws the decal atlas. RGBA: R dark ink, G accent ink, B height (128 = flat, lower = engraved), A smudge (fingerprints, wipes). System Python + Pillow."""
import numpy as np, math, json, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter
OUT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'temp', 'rifle'))+'/'
def font(mm, px, wght=600):
    f = ImageFont.truetype(os.environ.get('DECAL_FONT', 'bahnschrift.ttf'), max(6, int(mm*px/.72)))
    try: f.set_variation_by_axes([wght, 100])
    except Exception: pass
    return f
SH = {}
class Sheet:
    """u right, v up, millimetres."""
    def __init__(s, name, u0, u1, v0, v1, px, ss=2):
        s.n, s.u0, s.v0, s.u1, s.v1, s.px, s.ss = name, u0, v0, u1, v1, px, ss; s.p = px*ss
        sz = (int((u1-u0)*s.p), int((v1-v0)*s.p)); s.im = {c: Image.new('L', sz, 128 if c == 'B' else 0) for c in 'RGBA'}; s.d = {c: ImageDraw.Draw(i) for c, i in s.im.items()}; SH[name] = s
    def P(s, u, v): return ((u-s.u0)*s.p, (s.v1-v)*s.p)
    def text(s, t, u, v, h, ch='R', val=255, anchor='lm', w=600, rot=0, track=0.):
        f = font(h, s.p, w); W = sum(f.getlength(c)+track*s.p for c in t) if track else f.getlength(t); H = int(h*s.p*2.2); im = Image.new('L', (int(W)+8, H), 0); d = ImageDraw.Draw(im)
        if track:
            x = 4
            for c in t: d.text((x, H/2), c, 255, f, 'lm'); x += f.getlength(c)+track*s.p
        else: d.text((4, H/2), t, 255, f, 'lm')
        if rot: im = im.rotate(rot, expand=True, resample=Image.BICUBIC)
        x, y = s.P(u, v); x -= {'l': 4, 'm': im.width/2, 'r': im.width-4}[anchor[0]] if not rot else im.width/2; s.im[ch].paste(val, (int(x), int(y-im.height/2)), im)
    def line(s, pts, w, ch='R', val=255):
        q = [s.P(*p) for p in pts]; s.d[ch].line(q, val, max(1, int(w*s.p)), 'curve')
        for x, y in (q[0], q[-1]): r = w*s.p/2; s.d[ch].ellipse((x-r, y-r, x+r, y+r), fill=val)
    def poly(s, pts, ch='R', val=255): s.d[ch].polygon([s.P(*p) for p in pts], fill=val)
    def rect(s, u0, v0, u1, v1, ch='R', val=255, r=0, w=0):
        a, b = s.P(min(u0, u1), max(v0, v1)), s.P(max(u0, u1), min(v0, v1))
        s.d[ch].rounded_rectangle((*a, *b), r*s.p, None if w else val, val if w else None, max(1, int(w*s.p)))
    def circ(s, u, v, r, ch='R', val=255, w=0):
        x, y = s.P(u, v); k = r*s.p; s.d[ch].ellipse((x-k, y-k, x+k, y+k), None if w else val, val if w else None, max(1, int(w*s.p)))
    def arrow(s, u, v, L, h, dirn=1, ch='R', val=255):
        s.poly([(u, v-h/2), (u, v+h/2), (u+dirn*L, v)], ch, val)
    def emblem(s, u, v, r, ch='R', val=255):
        """Lull mark: a drop falling up through a ring, over one wave."""
        s.circ(u, v, r, ch, val, r*.13); pts = []
        for i in range(41):
            a = 2*math.pi*i/40; k = r*.34; x = k*math.sin(a)*math.sin(a/2)**1.3; y = -k*1.35*math.cos(a); pts.append((u-x, v+r*.12-y*-1))
        s.poly(pts, ch, val)
        s.line([(u-r*.72+i*r*1.44/24, v-r*.50+r*.10*math.sin(i/24*4*math.pi)) for i in range(25)], r*.11, ch, val)
    def finger(s, u, v, rot, sc=1., a=200, seed=0):
        """One fingerprint with ridges and an uneven oily body."""
        rng = np.random.default_rng(seed); n = int(24*sc*s.p); y, x = np.mgrid[0:n, 0:n]/n*2-1; c, q = math.cos(rot), math.sin(rot); X, Y = (x*c-y*q)/.70, x*q+y*c
        R = np.hypot(X, Y); m = np.clip((1-R)*3.2, 0, 1); cx, cy = rng.uniform(-.15, .15), rng.uniform(-.1, .3); d = np.hypot(X-cx, (Y-cy)*(1+.5*(Y > cy)))+.06*np.sin(5*Y+rng.uniform(0, 6))+.05*np.sin(4*X+rng.uniform(0, 6))
        rid = .5+.5*np.sin(d*2*math.pi*11*sc); g = rng.normal(size=(7, 7)); body = np.array(Image.fromarray(((g-g.min())/np.ptp(g)*255).astype('u1')).resize((n, n), Image.BICUBIC))/255.
        val = m*(.35+.65*rid)*np.clip(body*1.6-.15, 0, 1)*a; px, py = s.P(u, v); px, py = int(px-n/2), int(py-n/2); A = s.im['A']; o = np.array(A.crop((px, py, px+n, py+n))).astype(float); A.paste(Image.fromarray(np.clip(np.maximum(o, val), 0, 255).astype('u1')), (px, py))
    def smear(s, u, v, L, W, rot, a=120, seed=0):
        rng = np.random.default_rng(seed); n, k = int(L*s.p), int(W*s.p); g = np.repeat(np.array(Image.fromarray((rng.random((k//3+2, 5))*255).astype('u1')).resize((n, k), Image.BICUBIC))[None], 1, 0)[0]/255.
        y, x = np.mgrid[0:k, 0:n]; m = np.clip(1-np.abs(y/k*2-1)**2, 0, 1)*np.clip(np.minimum(x/n*4, (1-x/n)*1.6), 0, 1); im = Image.fromarray((np.clip(g*1.7-.5, 0, 1)*m*a).astype('u1')).rotate(rot, expand=True, resample=Image.BICUBIC)
        px, py = s.P(u, v); b = (int(px-im.width/2), int(py-im.height/2)); o = np.array(s.im['A'].crop((*b, b[0]+im.width, b[1]+im.height))); s.im['A'].paste(Image.fromarray(np.maximum(o, np.array(im))), b)
    def done(s):
        sz = (int((s.u1-s.u0)*s.px), int((s.v1-s.v0)*s.px)); return Image.merge('RGBA', [s.im[c].resize(sz, Image.LANCZOS) for c in 'RGBA'])
ENG = 70
def both(s, *a, **k): s.text(*a, **k); k2 = dict(k); k2.update(ch='B', val=ENG); s.text(*a, **k2)
rng = np.random.default_rng(3)
# ------------------------------------------------ left side of the rifle: u = -y
L = Sheet('left', -530, 240, 4, 152, 6)
X = lambda y: -y
L.text('PRESSURE', X(128), 51.4, 4.2, track=.9); L.arrow(X(66), 51.4, 5, 4.2); L.arrow(X(59.5), 51.4, 5, 4.2); L.line([(X(128), 47.3), (X(54), 47.3)], .35, 'G'); L.text('MAX 40', X(150), 51.4, 2.8, 'G')
L.text('CHARGE', X(22), 58.7, 2.5, track=.3); L.arrow(X(4.0), 58.7, 3.2, 2.4); L.arrow(X(0), 58.7, 3.2, 2.4)
for i in range(13): L.line([(X(20-i*4), 70.4), (X(20-i*4), 72.4 if i % 4 == 0 else 71.5)], .35)
L.text('1', X(-10.2), 37.4, 2.6); L.text('2', X(-10.2), 31.8, 2.6, 'G'); L.text('LULL', X(-41), 34.5, 3.6, anchor='mm', track=.4)
L.text('07', X(112), 17.2, 7.6, anchor='mm', w=700); L.text('BOTTLE', X(112), 24.6, 2.0, anchor='mm', track=.3)
L.text('PRESSURE VESSEL', X(150), 62.6, 2.2, track=.4); L.text('07', X(41), 62.6, 2.6, 'G'); L.text('No 07', X(150), 40, 2.6); L.text('4471', X(133), 40, 2.6)
both(L, 'LULL', X(-160), 67, 8.6, anchor='lm', w=700, track=1.6); L.text('07', X(-144.3), 72.0, 5.2, 'G', w=700); L.rect(X(-199), 24, X(-201.5), 80, 'G'); L.text('PRESSURE', X(-165), 53.6, 2.4, track=.5)
L.line([(X(168), 58.5), (X(168), 86)], .3, 'B', 92); L.line([(X(384), 52), (X(384), 84)], .3, 'B', 92)
L.text('LULL', X(302), 86, 3.0, anchor='mm'); L.text('HOT', X(372), 48.5, 3.2, track=.4); L.arrow(X(361.5), 48.5, 3.6, 3.0); L.emblem(X(290), 78, 4.6)
for y in (232, 250, 268): L.line([(X(y), 46), (X(y), 80)], .28, 'B', 96)
# scribed panel lines on the lower receiver and optic side
L.line([(X(-57), 28.6), (X(-20), 26.4), (X(8), 26.4)], .3, 'B', 88); L.text('LULL', X(12), 131, 4.2, anchor='mm', rot=90, w=700); 
for u, v, r, k in ((X(4), 60, .4, 1), (X(-150), 72, .9, 2), (X(-172), 62, 1.3, 3), (X(100), 55, .2, 4), (X(300), 74, .5, 5), (X(110), 21, .3, 6), (X(236), 70, .2, 7), (X(12), 126, .1, 8)): L.finger(u, v, r, .8, 210, k)
for i in range(9): L.smear(rng.uniform(-380, 200), rng.uniform(40, 84), rng.uniform(25, 70), rng.uniform(6, 14), rng.uniform(-35, 35), 120, 20+i)
# ------------------------------------------------ left shoulder: u = -y, v along the slope
S = Sheet('shoulder', -165, 75, 0, 26, 9)
S.text('LULL', X(19.0), 14.6, 6.3, w=700, track=1.0); S.text('07', X(-8.2), 14.5, 6.3, 'G', w=700); S.emblem(X(24.4), 14.4, 3.6); S.line([(X(27), 8.4), (X(-18), 8.4)], .4, 'G'); S.text('PRESSURE RIFLE', X(19.0), 5.6, 2.1, track=.4)
S.finger(X(-12), 9, .7, .85, 230, 41); S.finger(X(-47), 12, 1.4, .8, 200, 42); S.smear(X(-20), 12, 50, 14, 12, 130, 43)
S.line([(X(26.5), 1), (X(26.5), 24)], .3, 'B', 90)
# ------------------------------------------------ right side: u = y
R = Sheet('right', -240, 530, 4, 152, 6)
R.text('LULL', -20, 66, 9, w=700, track=1.8); R.text('07', 20, 66, 9, 'G', w=700); R.text('OPEN', 108, 66, 3.0, track=.3); R.arrow(119, 66, 4, 3); R.text('PRESSURE', 60, 50.6, 3.0, track=.5); R.text('07', 112, 17.2, 7.6, anchor='mm', w=700); R.emblem(-40, 66, 5)
both(R, 'LULL', -190, 67, 8.6, w=700, track=1.6); R.text('HOT', 340, 50, 3.2); R.text('4471', 20, 34, 2.6)
for i in range(8): R.smear(rng.uniform(-200, 380), rng.uniform(40, 84), rng.uniform(25, 70), rng.uniform(6, 14), rng.uniform(-35, 35), 120, 50+i)
for i in range(7): R.finger(rng.uniform(-60, 300), rng.uniform(50, 80), rng.uniform(0, 3), .8, 200, 60+i)
# ------------------------------------------------ dials (centre 0,0). ink on white enamel
def dial(name, r, lo, hi, step, word, zone, big):
    D = Sheet(name, -r-.6, r+.6, -r-.6, r+.6, 26 if r > 14 else 34); a = lambda t: math.radians(225-270*t)
    n = int((hi-lo)/step); k = r/16.4
    for i in range(n*5+1):
        t = i/(n*5); c, s = math.cos(a(t)), math.sin(a(t)); m = i % 5 == 0; D.line([(c*r*.90, s*r*.90), (c*r*(.76 if m else .83), s*r*(.76 if m else .83))], (.62 if m else .28)*k)
        if m: D.text(str(int(lo+step*(i//5))), c*r*.585, s*r*.585, 2.75*k if not big else 3.3*k, anchor='mm', w=700)
    z = [(math.cos(a(t))*r*q, math.sin(a(t))*r*q) for q, T in ((.955, np.linspace(*zone, 40)), (.905, np.linspace(zone[1], zone[0], 40))) for t in T]; D.poly(z, 'G')
    D.text(word, 0, -r*.47, (.86 if len(word) > 6 else 1.05)*k, anchor='mm', track=.12*k, w=600); D.emblem(0, r*.30, r*.145); D.text('07', 0, -r*.68, 2.1*k, 'G', anchor='mm', w=700); D.circ(0, 0, r*.985, 'R', 255, .22); D.smear(r*.2, r*.1, r*1.5, r*.9, 30, 120, 71); D.finger(-r*.4, -r*.2, .5, .5*k, 160, 72); return D
dial('dial', 17.0, 0, 40, 10, 'PRESSURE', (.55, 1.), True); dial('dial2', 11.4, 0, 60, 10, 'DEPTH', (.0, .45), True)
# ------------------------------------------------ level scale on the glass cage: u = y, v = arc mm from 78 deg
arc = lambda d: math.radians(d-78)*20.7
G = Sheet('gauge', 95.4, 108.6, -.6, arc(228)+.6, 26)
for i in range(33):
    h = 16-i; q = max(-1, min(1, h/20.7)); d = 180-math.degrees(math.asin(q)); v = arc(228)-arc(d); m = i % 8 == 0; l = 4.6 if m else (3.2 if i % 4 == 0 else 1.9)
    for u0, sg in ((96.3, 1), (107.7, -1)): G.line([(u0, v), (u0+sg*(l if sg > 0 else l*.55), v)], .42 if m else .26); G.line([(u0, v), (u0+sg*(l if sg > 0 else l*.55), v)], .46 if m else .30, 'B', 40)
    if m and i < 32: G.text(str(i//8), 102.9, v, 2.7, anchor='mm', w=700); G.text(str(i//8), 102.9, v, 2.7, 'B', 40, 'mm', 700)
    if i == 32: G.text('4', 102.9, v+1.0, 2.5, anchor='mm', w=700); G.text('4', 102.9, v+1.0, 2.5, 'B', 40, 'mm', 700)
# ------------------------------------------------ bottle wrap: u = arc mm (0 = facing -x), v = z
W = 2*math.pi*20.6; Bt = Sheet('bottle', -W/2, W/2, -122, 2, 8)
for c in (-19.5, 19.5):
    Bt.text('LULL', c, -33, 7.2, anchor='mm', w=700, track=1.2); Bt.text('PRESSURE', c, -44, 3.5, anchor='mm', track=.35); Bt.line([(c-11, -39), (c+11, -39)], .5)
    Bt.text('07', c, -62, 14, anchor='mm', w=700)
    for k in range(3): Bt.poly([(c-3.4, -84+k*4.4), (c+3.4, -84+k*4.4), (c, -80.4+k*4.4)])
    Bt.text('THIS WAY UP', c, -90.6, 1.9, anchor='mm', track=.2)
for i in range(7): Bt.finger(rng.uniform(-50, 50), rng.uniform(-90, -25), rng.uniform(0, 3), .85, 210, 80+i)
for i in range(6): Bt.smear(rng.uniform(-40, 40), rng.uniform(-90, -25), 40, 12, rng.uniform(-60, 60), 130, 90+i)
# ------------------------------------------------ arm parts. bracer: u = arc mm (right when read by the player), v = toward the hand
Bz = Sheet('bracer', -34, 34, -58, 58, 12)
Bz.text('07', 0, -9, 15, 'G', anchor='mm', w=700); Bz.text('LULL', 0, 7.5, 5.6, anchor='mm', w=700, track=1.0); Bz.line([(-13, 2.2), (13, 2.2)], .4); Bz.emblem(0, 24, 5.4); Bz.text('EXPLORER', 0, -21.6, 2.5, anchor='mm', track=.5)
Bz.line([(-10.5, 41), (10.5, 41), (20.5, 20), (19, -18), (11, -36), (-11, -36), (-19, -18), (-20.5, 20), (-10.5, 41)], .45, 'B', 78)
Bz.finger(-9, 14, .5, .9, 220, 101); Bz.finger(8, -14, 1.2, .9, 200, 102); Bz.smear(0, 5, 70, 22, 40, 140, 103); Bz.smear(8, 30, 40, 12, -30, 130, 104)
RW = 2*math.pi*44.6; Rg = Sheet('ring', -RW/2, RW/2, 62, 76, 10)
for i in range(120): u = -RW/2+(i+.5)*RW/120; Rg.line([(u, 74.4), (u, 73.2 if i % 5 else 71.8)], .3)
for sg in (1, -1):
    Rg.arrow(sg*19, 66.4, sg*3.4, 2.8, 1, 'G'); Rg.arrow(sg*22.6, 66.4, sg*3.4, 2.8, 1, 'G'); Rg.text('LOCK', sg*46, 66.2, 2.8, anchor='mm', track=.4); Rg.text('OPEN', sg*66, 66.2, 2.8, 'G', anchor='mm', track=.4)
for u in (100, -100): Rg.text('07', u, 66.2, 3.0, anchor='mm')
Bk = Sheet('back', -38, 40, -92, -18, 10); Bk.emblem(1.5, -44, 5.4); Bk.text('07', 1.5, -67.5, 7.5, 'G', anchor='mm', w=700); Bk.finger(8, -50, .4, .9, 200, 120); Bk.smear(-5, -60, 50, 16, 30, 130, 121)
# ------------------------------------------------ pack
order = sorted(SH.values(), key=lambda s: -(s.v1-s.v0)*s.px); AW, AH = 6144, 4096; atlas = Image.new('RGBA', (AW, AH), (0, 0, 128, 0)); x = y = 24; row = 0; meta = {}
for s in order:
    im = s.done()
    if x+im.width+24 > AW: x = 24; y += row+24; row = 0
    assert y+im.height < AH, (s.n, y, im.size)
    atlas.paste(im, (x, y)); meta[s.n] = dict(u0=s.u0, v1=s.v1, px=s.px, x=x, y=y, W=AW, H=AH, box=[s.u0, s.v0, s.u1, s.v1]); x += im.width+24; row = max(row, im.height)
used = y+row+24; print('atlas used height', used); atlas.save(OUT+'decals.png', compress_level=1); json.dump(meta, open(OUT+'decals.json', 'w'))
b = np.array(atlas)[..., :3]; v = np.array(atlas); prev = np.clip(235-(v[..., 0:1]*[.8, .8, .75]).astype(float)-(v[..., 1:2]*[.9, .45, .4])-(128-v[..., 2:3].astype(float))*.9*[1, 1, 1]-v[..., 3:4]*.25, 0, 255).astype('u1'); Image.fromarray(prev[:used]).resize((2048, int(used/3)), Image.LANCZOS).save(OUT+'out/decals_preview.png')
