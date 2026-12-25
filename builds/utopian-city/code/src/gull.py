"""Sea gulls: grey back, white body, black wing tips with white spots, yellow bill. Two part wings that bend at the wrist. gulls(n) gives n collections bird0.. with the wing beat at different moments, the last two only glide.
The paint reads two numbers per point from the UV map: u = place along the wing (arm 0 to 1, hand 1 to 2, body from 4 on), v = place from the front edge (0) to the back edge (1)."""
from core import *
import mats as M, look
from dove import blade
AL, HL = .29, .43      # length of arm and hand
def lead(a): return .058 * np.sin(np.clip(a, 0, 1) * pi / 2) * (1 - .12 * np.clip(a, 0, 1))      # front edge of the arm, bent forward to the wrist
def chord(a): return .255 - .040 * a
def plumage(t):
    """Grey above, white below, a white back edge, black on the outer primaries with a white spot near the tip."""
    q = t.uv().xyz(); u, v = q[0], q[1]; back = t.node('NewGeometry', out='Backfacing'); n = t.noise(t.ob(), 34, 3); grey, white, ink = (.73, .74, .75), (.95, .94, .91), (.085, .085, .09)      # a pale gull: from far away the flock has to read as white birds
    arm = u < 1; wing = u < 3; top = t.mix((v > .90 - .02 * (n - .5)) * (u < 1.5), grey, white); top = t.mix((v < .035) * 1.0, top, white)
    dark = (u > 1.55) * (v > 2.56 - .98 * u + (n - .5) * .03); spot = (u > 1.84) * (v > .84) * (v < .91) + (u > 1.55) * (v > .975)      # hand: the black begins further in on the outer feathers
    under = t.mix(.20, white, grey); k = t.mix(back * (v < .88), top, under); k = t.mix(dark * (1 - arm), k, ink); k = t.mix((spot * (1 - arm)).clamp(), k, white)
    b = t.mix((u > 4.5) * 1.0, white, grey); k = t.mix(wing * 1.0, b, k); k = k.scale(.90 + .16 * n)
    return t.mixs(.46 * (1 - dark * (1 - arm)), t.pbr(k, .55, spec=.3, emit=k, estr=.26), t.node('BsdfTranslucent', Color=k))      # the small glow stands for light from the sky and the water below
def plume(r, tip, w, curl=.02, blunt=.5, n=8):
    """A feather with a rounded, blunt end, so that the back edge of the wing stays smooth."""
    P = blade(r, tip, w, (0, 0, 1), curl, 2.0, n); k = np.ones(n); k[-1] = blunt; k[-2] = .5 + .48 * blunt + .2; return P[:, 2:3] + (P - P[:, 2:3]) * k[:, None, None].clip(0, 1)
def half(sg, F):
    """One wing: arm with smooth coverts and secondaries, hand with ten primaries that close to a point."""
    arm, hand = Mesh(), Mesh(); x = np.linspace(0, 1, 9); pr = np.array([(.0, 0), (.02, .55), (.10, .95), (.24, 1), (.42, .72), (.64, .25), (.64, -.02), (.36, -.28), (.12, -.42), (.02, -.30)]); vv = pr[:, 0]
    for m, L_, u0 in ((arm, AL, 0), (hand, HL * .62, 1)):      # rounded front part in the shape of an aerofoil, the feathers grow out of its back
        a = x if m is arm else x * 1.13 - .13; y0 = lead(a) if m is arm else lead(1) - .17 * np.clip(x, 0, 1)**1.55 * .5; c = chord(a) if m is arm else chord(1) * (1 - .55 * np.clip(x, 0, 1)**1.4); th = .021 * (1 - .35 * a) if m is arm else .0135 * (1 - .65 * x)
        P = np.stack([np.stack([np.full(len(pr), sg * L_ * a[i]), y0[i] - pr[:, 0] * c[i], pr[:, 1] * th[i] + .012 * sin(x[i] * pi) * (m is arm)], 1) for i in range(9)]); uv = np.stack([np.repeat((u0 + .98 * x * (1 if m is arm else .55))[:, None], len(pr), 1), np.repeat(vv[None] * .9, 9, 0)], -1); uv = np.concatenate([uv, uv[:, :1]], 1); m.grid(P, F, cv=True, uv=uv, flip=sg > 0)
    def feather(m, r, tip, w, u, v0, blunt=.6, curl=.02):
        P = plume(r, tip, w, curl, blunt); n = P.shape[0]; v = np.repeat(np.linspace(v0, 1, n)[:, None], 5, 1); m.grid(P, F, uv=np.stack([np.full_like(v, u), v], -1), flip=True)
    for i in range(12):      # secondaries and tertials
        a = (i + .4) / 12; y = lead(a); c = chord(a) * (1.10 - .10 * a); feather(arm, (sg * AL * a, y - .50 * c, .006 + .0014 * (i % 2)), (sg * (AL * a + .018 * a), y - c, -.004), .0215, a * .98, .5, .72)
    for i in range(10):      # primaries, the outermost makes the wing tip
        a = i / 9; tip = np.array([.025 + (HL - .025) * a**.94, lead(1) - chord(1) * (1.02 - .30 * a - .02 * sin(a * pi)) - .035 * a**2, .002 + .006 * a]); r0 = np.array([.012 + .20 * a, lead(1) - .070 - .012 * a + .02 * (1 - a), .003 + .0011 * i]); feather(hand, r0 * (sg, 1, 1), tip * (sg, 1, 1), .0200 - .0070 * a, 1 + max(a, .02) * .98, .40 if a < .5 else .12, .70 - .35 * a, -.03 * a)
    return arm, hand
def gulls(n=6):
    F = M.material('GullFeather', plumage); BL = M.plain('GullBill', 'e0a020', .35); EY = M.plain('GullEye', '15100c', .1); LG = M.plain('GullLeg', 'd99a90', .5); out = []
    for v in range(n):
        c = hidden(f'bird{v}'); m = Mesh(); K = np.array([(-.185, .012, .006), (-.15, .011, .024), (-.09, .003, .045), (-.02, -.005, .059), (.05, -.006, .061), (.11, .001, .053), (.155, .012, .041), (.190, .020, .034), (.222, .026, .0315), (.250, .027, .0285), (.272, .025, .0215), (.286, .022, .012), (.291, .020, .004)])
        s_ = np.linspace(0, 1, 28); i_ = np.linspace(0, 1, len(K)); yy, zz, rr = (np.interp(s_, i_, K[:, j]) for j in range(3)); k3 = np.array([1, 2, 1]) / 4; zz, rr = (np.r_[q[0], np.convolve(q, k3, 'valid'), q[-1]] for q in (zz, rr)); a = np.linspace(0, 2 * pi, 20, endpoint=False)
        P = np.stack([np.stack([r * np.cos(a), np.full(20, y), z + r * np.sin(a) * (1.02 if y > .13 else .92)], 1) for y, z, r in zip(yy, zz, rr)]); g = np.r_[a, 2 * pi]; mantle = np.clip(.5 + 1.6 * (np.sin(g)[None] - .22 - 1.1 * np.clip((yy[:, None] - .055) / .07, 0, 2)**2 - .8 * np.clip((-.12 - yy[:, None]) / .05, 0, 2)**2), 0, 1); m.grid(P, F, cv=True, flip=True, uv=np.stack([4 + mantle, np.repeat(s_[:, None], 21, 1)], -1))      # the back is grey, the rest white
        m.tube([(0, .280, .0215), (0, .305, .0205), (0, .327, .0175), (0, .338, .0105)], [.0098, .0082, .0070, .0018], BL, 8); [m.ball((sg * .0225, .259, .034), .0050, EY, 8) for sg in (-1, 1)]
        for sg in (-1, 1): m.tube([(sg * .018, -.045, -.046), (sg * .015, -.12, -.030), (sg * .012, -.205, -.012)], [.0042, .003, .0024], LG, 6); m.raw([(sg * .012 - .004, -.198, -.012), (sg * .012 + .004, -.198, -.012), (sg * .012 + .008, -.238, -.010), (sg * .012 - .008, -.238, -.010)], [(0, 1, 2, 3)], LG)
        for i in range(11): q = (i - 5) / 5; an = radians(19 * q); l = .150 - .010 * q * q; h = .0013 * (5 - abs(i - 5)); r = (.017 * q, -.150, .010 + h); P = plume(r, (r[0] + l * sin(an), r[1] - l * cos(an), .003 + h - .005 * abs(q)), .0165, .02, .75, 6); m.grid(P, F, uv=np.full((6, 5, 2), 4.), flip=True)      # white tail fan
        m.make(f'bird{v}_body', c); f = np.arange(0, 900, 1.0); w = f / 30
        if v < n - 2 or n < 3: ph = w * 2 * pi * (2.75 + .13 * (v % 3)) + v * 1.7; gl = np.clip((.5 + .5 * np.sin(w * 1.1 + v * 2)) * 1.6, .12, 1)      # strokes that come and go
        else: ph = w * 2 * pi * .31 + v; gl = 0 * f + .07      # gliding, with small corrections
        up = .27 + .66 * np.sin(ph) * gl + .06 * (1 - gl); bend = -.24 - .42 * np.clip(np.cos(ph + .35), 0, 1) * gl + .20 * np.clip(-np.cos(ph + .35), 0, 1) * gl; sw = .05 + .34 * np.clip(np.cos(ph + .2), 0, 1) * gl
        for sg in (-1, 1):
            A_, H_ = half(sg, F); oa = A_.make(f'bird{v}_arm', c, (sg * .030, .055, .026)); oh = H_.make(f'bird{v}_hand', c, (sg * AL, 0, 0)); oh.parent = oa
            look.curves(oa, 'rotation_euler', f, np.stack([.09 * np.cos(ph) * gl + .03, -sg * up, 0 * f], 1)); look.curves(oh, 'rotation_euler', f, np.stack([0 * f, -sg * bend, -sg * sw], 1))
        out.append(c)
    return out
