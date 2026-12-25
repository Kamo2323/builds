"""The planted tower of the last climb and the terrace on top of it, where the film ends: a couple at the railing, flowers close to the lens, a leafy branch overhead.
The tower is built like a tulip. Thin white ribs carry round floors, glass rooms stand back behind balconies, and every fourth floor is a hanging garden in petal shaped trays."""
from core import *
import mats as M, arch as A, look
fresh(); random.seed(5); PL = lib('plants'); PE = lib('people', 'pair_view', 'idle_02', 'talk_01', 'talk_02'); k = A.mset(True); C = coll('start'); GEO = coll('start_geo', C); TOW, TOP = coll('start_tower', GEO), coll('start_top', GEO); LT, CG = k['lt'], k['cg']; S = A.Site(); rn = random.Random(3)
cx, cy, R, Z = -72.0, -436.0, 16.0, 138.0; hd = lambda a: (sin(radians(a)), cos(radians(a))); at = lambda a, r, z=Z: (cx + hd(a)[0] * r, cy + hd(a)[1] * r, z); cam = lambda h, d, z: (-61 + hd(h)[0] * d, -432 + hd(h)[1] * d, z)
def pol(a, r, z):
    """Points from angle (degrees, clockwise from +Y), radius and height above the terrace. Each may be an array."""
    a = np.radians(a); return np.stack(np.broadcast_arrays(cx + np.sin(a) * r, cy + np.cos(a) * r, Z + np.asarray(z, float)), -1)
def band(m, prof, mat, n=108, smooth=True, flip=False):
    """Ring round the axis through a profile of (radius, height). Both may change with the angle."""
    a = np.linspace(0, 360, n, endpoint=False); m.grid(np.stack([pol(a, r, z) for r, z in prof], 1), mat, cu=True, smooth=smooth, flip=flip)
def arcbed(m, a0, a1, rm, hw, h, mat, soil, z0=0.0, n=40, plinth=.05, crown=.05):
    """Planter along an arc with round ends: shadow gap at the foot, rounded rim, soil a hand below it. Returns a function that gives random places in it."""
    A_ = np.linspace(a0, a1, n); th = np.linspace(0, 180, 11)[1:-1]
    def ol(w): c1, c0 = pol(a1, rm, 0)[None, :2], pol(a0, rm, 0)[None, :2]; e = lambda c, q, t: c + w * np.stack([np.sin(np.radians(q + t)), np.cos(np.radians(q + t))], 1); return np.concatenate([pol(A_, rm + w, 0)[:, :2], e(c1, a1, th), pol(A_[::-1], rm - w, 0)[:, :2], e(c0, a0, 180 + th)])
    pr = [(-plinth, 0), (-plinth, .07), (0, .07), (0, h - .035), (-.012, h - .01), (-.04, h), (-.11, h), (-.135, h - .012), (-.145, h - .04), (-.145, h - .14)]; m.grid(np.stack([np.c_[ol(hw + o), np.full(2 * n + 18, Z + z0 + z)] for o, z in pr], 1), mat, cu=True, smooth=False, flip=True); o = ol(hw - .14); zs = Z + z0 + h - .11; g_ = ol(hw - plinth + .004); m.grid(np.stack([np.c_[g_, np.full(2 * n + 18, Z + z0 + z)] for z in (.035, .062)], 1), LT, cu=True, flip=True)
    m.grid(np.stack([np.c_[o[:n], np.full(n, zs)], np.c_[pol(A_, rm, 0)[:, :2], np.full(n, zs + crown)], np.c_[o[n + 9:2 * n + 9][::-1], np.full(n, zs)]], 1), soil); [m.ngon(np.c_[q, np.full(len(q), zs)][::-1], soil) for q in (np.concatenate([o[n - 1:n + 10]]), np.concatenate([o[2 * n + 8:], o[:1]]))]
    return lambda q=None, e=.16: pol(rn.uniform(a0, a1) if q is None else q, rm + rn.uniform(-hw + e, hw - e), z0 + h - .10)
# ---------------------------------------------------------------- materials of this part
RG = Z - 23.8      # floor of the highest hanging garden. The others hang 14.6 m apart below it
def polar(t):
    """Radius and angle of the shaded point round the axis of the tower."""
    x, y, _ = t.pos().vsub((cx, cy, 0)).xyz(); return t.vec(x, y, 0).length(), x._m('ARCTAN2', y)
def edge(x, w): return ((x.frac() - .5).abs() * -1 + .5) * w      # distance to the next joint when joints lie w apart
def cast(name, color, pu, rough=.46, wet=1.0):
    """White cast stone: panels with thin joints and slightly different tones, rain streaks that start below each planted tray, a trace of green where water drips."""
    def b(t):
        P = t.pos(); x, _, _ = t.uv().xyz(); z = P.xyz()[2]; near = t.node('CameraData', out='View Distance').step(70, 170, 1, 0); a = x / pu; r = t.white(t.vec(a.floor(), (z / 3.65).floor(), 5)); j = 1 - (1 - edge(a, pu).step(.008, .026)) * near
        n = t.noise(P, .35, 5, .62); g = t.noise(P, 2.6, 5, .65); f = t.noise(P, 17, 4, .7); st = t.noise(P.vmul((1.9, 1.9, .07)), 1.0, 5, .66).step(.47, .76); below = z * -1 + (Z + .1); top = (z > RG + 1.0); d = t.fmix(top, ((RG + .95 - z) / 14.6).frac() * 14.6, below)
        w = (d * -.42).exp() * st * wet; dirt = (w * .62 + st * .10 + g.step(.55, .85) * .10 + n.step(.50, .80) * .12).min(.62)
        c = t.mix(dirt, t.vec(*color), (.245, .215, .165)); c = t.mix((w * g.step(.42, .70)).min(1) * .40, c, (.105, .125, .055)); c = c.scale(((r - .5) * .12 + (f - .5) * .10 + (n - .5) * .12 + 1) * (j * .45 + .55))
        return t.pbr(c, g * .22 + rough - .11, normal=t.bump(j * .8 + f * .22 + g * .35, .010, .5), spec=.42)
    return material(name, b)
MW, MR = cast('StemWhite', (.720, .685, .630), 2.05), cast('StemRib', (.740, .705, .650), 3.65, .40, .55)
def soffit(t):
    """Ceiling of the balconies: thin oak slats that follow the curve, with a warm lamp hidden along the glass."""
    r, a = polar(t); z = t.pos().xyz()[2]; _, v, _ = t.uv().xyz(); far = t.node('CameraData', out='View Distance').step(28, 78); q = r / .150; p = a * (26 / (2 * pi)); w = t.white(t.vec(q.floor(), p.floor(), (z / 3.65).floor())); gap = t.fmix(far * .85, edge(q, .150).step(.007, .020), .86); pj = t.fmix(far * .7, edge(p, 1.0).step(.008, .022), 1)
    g = t.noise(t.vec(a * 26 + w * 30, r * 26, w * 7), 1.0, 4, .6, .3); c = t.mix(g.step(.28, .74), (.30, .150, .062), (.545, .330, .165)).scale(((w - .5) * .36 + 1) * (gap * .80 + .20) * (pj * .6 + .4))
    return t.add(t.pbr(c, g * .15 + .36, normal=t.bump(gap + g * .2, .008, .5), spec=.4), t.emit((1, .60, .27), (v * -2.3).exp() * (gap * .7 + .3) * .62))
MS = material('StemSoffit', soffit)
MG = M.curtain('StemGlass', bay=1.5, fh=3.65, span=.10, rooms=3, refl=.20, tint=(.82, .93, .97), frame=(.17, .13, .095), fmet=.75, lit=.95, power=3.3, blinds=.24, depth=5.5)
MF = material('StemFloor', lambda t: t.pbr(t.vec(.40, .335, .255).scale(t.noise(t.pos(), 1.7, 4, .6) * .5 + .72), .5))
def mulch(t): P = t.pos(); n = t.noise(P, 11, 5, .75); g = t.noise(P, 1.3, 4, .6); return t.pbr(t.mix(n.step(.32, .72), (.028, .019, .013), (.135, .088, .052)).scale(g * .7 + .6), .92, normal=t.bump(n, .05, .9), spec=.2)
MU = material('Mulch', mulch)
BZ = material('Bronze', lambda t: t.pbr(t.mix(t.noise(t.pos(), 2.1, 4, .6).step(.35, .72), (.80, .575, .325), (.70, .480, .255)), t.noise(t.pos(), 23, 4, .7) * .16 + t.noise(t.pos(), 1.7, 3) * .12 + .15, 1))
SD = material('SteelDark', lambda t: t.pbr((.58, .57, .55), t.noise(t.pos(), 31, 3) * .15 + .22, 1))
GE = material('GlassEdge', lambda t: t.pbr((.20, .43, .36), .12, spec=.8))
def deck(t):
    """Teak laid like the deck of a yacht: narrow boards that follow the railing, black seams, long grain, places the sun has bleached."""
    P = t.pos(); r, a = polar(t); bw = .092; q = r / bw; row = q.floor(); h = t.white(t.vec(row, 3, 1)); arc = a * (row + .5) * bw; l = arc / 2.35 + h * 9; w = t.white(t.vec(row, l.floor(), 2)); w2 = t.white(t.vec(row, l.floor(), 7)); near = t.node('CameraData', out='View Distance').step(13, 38, 1, 0)
    seam = (1 - (1 - edge(q, bw).step(.0020, .0042)) * (near * .80 + .20)).min(1 - (1 - edge(l, 2.35).step(.0010, .0032)) * near); g = t.noise(t.vec(arc * 1.05 + w * 40, r * 36 + w2 * 7, w * 5), 1.0, 5, .62, .40); fg = t.noise(t.vec(arc * 6 + w * 11, r * 310, 2), 1.0, 3, .6); big = t.noise(P, .42, 4, .6)
    c = t.mix(g.step(.27, .74), (.205, .098, .040), (.500, .290, .138)).scale((w - .5) * .46 + (fg - .5) * .34 + 1); gr = (big.step(.42, .74) * .42 + (w2 > .84) * .26).min(.6); c = t.mix(gr, c, t.vec(.440, .375, .300).scale(g * .5 + .75)); c = t.mix(1 - seam, c, (.020, .018, .016))
    return t.pbr(c, fg * .18 + .27 + gr * .22, normal=t.bump(seam * .9 + g * .22 + fg * .16 + w * .30, .0035, .7), coat=.12, spec=.5)
DK = material('Deck', deck)
def pavers(t):
    """Honed travertine cut in rings: thin joints, soft bands and small pits, every slab a little different."""
    P = t.pos(); r, a = polar(t); q = r / .90; row = q.floor(); n = (row + .5) * (.90 * 2 * pi / 1.35) + .5; n = n.floor().max(4); p = (a / (2 * pi) + 1.5 + row * .317) * n; id_ = t.vec(row, p.floor(), 3); w = t.white(id_); w3 = t.white(id_, 1); near = t.node('CameraData', out='View Distance').step(16, 60, 1, 0); el = edge(p, 1.0) * (r * 2 * pi) / n
    j = 1 - (1 - edge(q, .90).min(el).step(.0025, .0085)) * (near * .75 + .25); q2 = P.vadd(w3.scale(9)); v = t.noise(q2.vmul((.7, 5.5, 1)), 1.6, 5, .62, .8); f = t.noise(q2, 21, 5, .72); pit = t.voro(q2.vmul((1, 3.2, 1)), 26).step(.10, .22); st = t.noise(P, .33, 5, .62).step(.48, .80)
    c = t.mix(v.step(.30, .72), (.405, .335, .250), (.610, .550, .460)).scale((w - .5) * .22 + (f - .5) * .20 + 1); c = t.mix((1 - pit) * near * .5, c, (.20, .155, .105)); c = t.mix(st * .26, c, (.30, .255, .195)); c = t.mix(1 - j, c, (.095, .080, .062))
    return t.pbr(c, f * .22 + .26 + st * .14, normal=t.bump(j * .8 + f * .18 + pit * near * .3 + w * .25, .005, .7), spec=.48)
TS = material('TerraceStone', pavers)
def planterstone(t):
    """Cladding of the planters and the curb: pale limestone with a photographed skin, joints, dark splash at the foot and dry streaks below the rim."""
    P = t.pos(); x, y, _ = t.uv().xyz(); a = x / 1.22; im = t.img(str(TEX_ / 'white_plaster_02_diff.jpg'), t.uv().scale(.62)).dot((.3, .5, .2)); f = t.noise(P, 19, 5, .72); n = t.noise(P, .9, 5, .62); v = t.noise(P.vmul((1.4, 1.4, 9)), 1.0, 5, .62, .6); h = P.xyz()[2] - Z; w = t.white(t.vec(a.floor(), 2, 5)); j = edge(a, 1.22).step(.0025, .0080)
    foot = h.step(.02, .30, 1, 0) * (f * .8 + .3) * (h > -.02); st = t.noise(P.vmul((2.6, 2.6, .14)), 1.0, 5, .66).step(.50, .80); c = t.mix(v.step(.30, .74), (.430, .372, .295), (.590, .540, .462)).scale((im - .5) * .5 + (w - .5) * .12 + (f - .5) * .20 + 1); c = t.mix((foot * .42 + st * .24 + n.step(.52, .82) * .14).min(.6), c, (.165, .135, .100)); c = t.mix(1 - j, c, (.085, .072, .056))
    return t.pbr(c, f * .25 + .34 + foot * .2, normal=t.bump(j * .8 + f * .25 + im * .7 + v * .2, .006, .65), spec=.42)
TEX_ = ASSETS / 'tex'; PS = material('PlanterStone', planterstone)
def grained(name, c0, c1, rough): return material(name, lambda t: (lambda P, g: t.pbr(t.mix(g.step(.30, .72), c0, c1).scale(t.noise(P, 1.1, 3) * .4 + .8), g * .2 + rough, normal=t.bump(g, .002, .4)))(t.pos(), t.noise(t.uv().vmul((3.0, 46, 1)).vadd(t.pos().scale(.7)), 1.0, 4, .62, .3)))
TK, RT = grained('Teak', (.225, .112, .048), (.480, .275, .130), .32), grained('RailTeak', (.300, .172, .080), (.570, .370, .200), .44)
def cloth(name, c, thin=0.0):
    def b(t):
        P = t.pos(); u, v, _ = t.uv().xyz(); wv = ((u * 420).sin() * (v * 420).sin()) * .5 + .5; n = t.noise(P, 2.3, 4, .6); near = t.node('CameraData', out='View Distance').step(6, 16, 1, 0); col = t.vec(*c).scale((n - .5) * .22 + 1 - (1 - wv) * near * .16); d = t.pbr(col, .92, normal=t.bump(n * 1.2 + wv * near * .10, .02, .5), spec=.25)
        return t.mixs(thin, d, t.node('BsdfTranslucent', Color=col)) if thin else d
    return material(name, b)
FAB, LG, TC, TE = cloth('Linen', (.80, .765, .69), .45), cloth('Lounge', (.70, .655, .580)), cloth('Terracotta', (.52, .205, .095)), cloth('Teal', (.060, .215, .235))
SW = material('Straw', lambda t: (lambda w: t.pbr(t.mix(w, (.42, .27, .11), (.70, .52, .27)), .7, normal=t.bump(w, .003, .6)))(t.noise(t.pos().vmul((1, 1, 3)), 90, 3, .6)))
PF = material('PetalFall', lambda t: (lambda o: t.mixs(.4, t.node('BsdfDiffuse', Color=o), t.node('BsdfTranslucent', Color=o)))(t.mix(t.uv().xyz()[0], (.245, .135, .560), (.560, .420, .830))))
SK = material('Rubber', lambda t: t.pbr((.022, .021, .020), .55))
def railglass(t):
    """Clear panes: a mirror at flat angles, and a film of dust and dried drops that shows where the sun hits it."""
    P = t.pos(); y = t.uv().xyz()[1]; fr = t.node('Fresnel', IOR=1.5) * 1.6; n = t.noise(P, 2.1, 5, .7); d = t.voro(P.vmul((1, 1, .55)), 31).step(.09, .15, 1, 0) * (t.noise(P, 4, 3) > .55); dust = n.step(.46, .80) * .030 + y.step(.0, .24, 1, 0) * .055 + d * .06 + .004
    return t.mixs(dust / (fr + dust), t.node('BsdfGlossy', Color=(1, 1, 1), Roughness=.0), t.node('BsdfDiffuse', Color=(.74, .73, .69))), (fr + dust).min(1), (.90, .965, .945)
GL = material('RailGlass', railglass)
def pond(t):
    """Still, dark water a hand deep over black pebbles, with a breath of wind on it."""
    P = t.pos(); tm = t.time(); n = t.noise(P.vadd(t.vec(tm * .10, tm * .07, 0)), 2.6, 3, .5, w=tm * .22); s_ = t.voro(P, 13, out=1).xyz()[0]; e = t.voro(P, 13).step(.25, .62, 1, 0); c = t.mix(s_, (.010, .016, .014), (.050, .058, .046)).scale(e * .8 + .2)
    return t.pbr(c, .025, normal=t.bump(n, .010, .35), spec=.5)
WA = material('Pond', pond)
LI = material('LilyPad', lambda t: (lambda P: t.pbr(t.mix(t.noise(P, 5.5, 2).step(.3, .7), (.060, .125, .028), (.175, .230, .060)).scale(t.noise(P, 40, 3) * .5 + .75), .30, spec=.5))(t.pos()))
# ---------------------------------------------------------------- the tower
zz = np.array([-138, -120, -90, -60, -36, -22, -13, -7, -3.2, -1.3]); zf = np.linspace(-138, -1.3, 96); rf = np.interp(zf, zz, [12.0, 10.4, 8.7, 7.8, 7.6, 8.4, 10.2, 12.8, 15.0, 16.1]); rf = np.convolve(np.pad(rf, 5, 'edge'), np.hanning(13)[1:-1] / np.hanning(13).sum(), 'valid'); rib = lambda z: float(np.interp(z, zf, rf))
FH = 3.65; m = Mesh(); FU = Mesh(); N = 120; aa = np.linspace(0, 360, N, endpoint=False)
for i, q in enumerate(np.linspace(0, 360, 28, endpoint=False)):
    a = q + 26 * (1 + zf / 138) * (1 if i % 2 else -1); h = np.radians(a); m.sweep(pol(a, rf, zf), [(-.105, -.19), (-.06, -.27), (.06, -.27), (.105, -.19), (.105, .19), (.06, .27), (-.06, .27), (-.105, .19)], MR, scale=np.interp(zf, [-138, -20, -1], [1.25, 1.0, .82])[:, None], up=np.stack([np.sin(h), np.cos(h), 0 * h], 1))
rt = random.Random(11)      # own dice for the small plants, so the terrace keeps its planting when the tower changes
def tray(q, i):
    """How far the planted trays stand out at angle q: five petals with a notch between them, turned from floor to floor."""
    s_ = np.abs(np.sin(np.radians(q * 2.5 + i * 63))); return .70 + 1.95 * s_ ** .85, s_
def seat(p, a, sc=1.0, table=False):
    """Lounge chair, or a low round table, for balconies seen from far."""
    if table: FU.revolve([(0, .42), (.34, .42), (.34, .38), (.05, .36), (.05, .02), (.22, 0)], TK, p, 12); return
    r = -radians(a); f = lambda x, y, z: tuple(np.array(p) + (x * cos(r) - y * sin(r), x * sin(r) + y * cos(r), z)); FU.box(f(0, 0, .22), (.74 * sc, .74, .07), TK, (0, 0, r)); FU.box(f(0, .02, .33), (.62 * sc, .66, .15), LG, (0, 0, r), .05); FU.box(f(0, -.32, .56), (.62 * sc, .16, .44), LG, (-.22, 0, r), .05); [FU.box(f(x * .36 * sc, 0, .38), (.06, .72, .30), TK, (0, 0, r)) for x in (-1, 1)]
def pot(p, h, r, mat, kind, sc): FU.revolve([(r * .72, 0), (r, h), (r * .86, h), (r * .84, h - .06)], mat, p, 12); FU.revolve([(r * .85, h - .05), (0, h - .04)], MU, p, 12); S.add(kind, (p[0], p[1], p[2] + h - .05), sc)
for j in range(-31, 6):
    z = -23.8 + FH * j; rs = rib(z) - .20; rg = rs - (1.75 if z < -14 else 2.3); garden = j % 4 == 0 and j < 4; top = z + FH - .36 if j < 5 else -1.45; near = z > -82
    nb = round(2 * pi * rg / 1.5); u = -np.linspace(0, nb * 1.5, N + 1); m.grid(np.stack([pol(aa, rg, z), pol(aa, rg, top)], 1), MG, cu=True, uv=np.stack([np.stack([u, np.full(N + 1, (j + 40) * FH)], 1), np.stack([u, np.full(N + 1, (j + 40) * FH + top - z)], 1)], 1), flip=True)
    band(m, [(rg - .1, z), (rs - .05, z)], MF, N); band(m, [(rg - .1, z - .36), (rs - .05, z - .36)], MS, N, flip=True)
    if garden:
        f, s_ = tray(aa, j // 4); r = rib(z); H = .50 + .42 * s_; pr = cat([(-.9, -1.0, 0), (-.2, -.98, .05), (0, -.72, .40), (0, -.22, .78), (0, .30, .96), (0, 1.0, 1.0)], 12)      # third number: share of the way out
        Q = [(r + o + fr * f, z + (h * H if h > 0 else h * (.45 + .75 * s_))) for o, h, fr in pr] + [(r + f - .02, z + H + .05), (r + f - .06, z + H + .065), (r + f - .12, z + H + .05), (r + f - .14, z + H - .12)]
        band(m, Q[::-1], MW, N); band(m, [(r - .62, z + .34), (r + f * .5, z + H * .8 + .02), (r + f - .13, z + H - .10)], MU, N); band(m, [(r - .74, z), (r - .74, z + .52), (r - .60, z + .52), (r - .60, z + .3)], MW, N, smooth=False, flip=True)
        fq = lambda q: tuple(float(x) for x in tray(q, j // 4)); mids = [(90 + 180 * t - (j // 4) * 63) / 2.5 for t in range(5)]
        for c in mids: q = c + 36; m.tube([at(q, r + o, Z + z + h) for o, h in ((.1, .10), (.95, .04), (1.12, -.03), (1.15, -.16))], .042, SD, 8)      # drain spouts in the notches
        for t, c in enumerate(mids):       # one planting idea per petal, so colours come in drifts and not as confetti
            col = rn.choice((('bougain', 'bush_magenta'), ('bougain_coral', 'bush_gold'), ('bush_white', 'lavender'), ('bush_purple', 'lavender'), ('bougain', 'bush_white')))
            for _ in range(15): q = c + rn.gauss(0, 15); f_, s__ = fq(q); S.add(rn.choice(col), at(q, r + f_ - rn.uniform(.10, .75), Z + z + .40 + .42 * s__), .42 + .58 * rn.random() ** 1.5)
            for _ in range(13): q = c + rn.uniform(-35, 35); f_, s__ = fq(q); S.add(rn.choice(('bush', 'bush', 'fern', 'grass')), at(q, r + rn.uniform(-.4, max(.1, f_ - .4)), Z + z + .38 + .3 * s__), rn.uniform(.65, 1.35))
            for _ in range(26): q = c + rt.uniform(-37, 37); f_, s__ = fq(q); S.add(rt.choice((*col, 'bush', 'fern', 'grass', 'lavender', 'bush')), at(q, r + f_ - rt.uniform(.06, .95) * min(1, f_), Z + z + .38 + .42 * s__), rt.uniform(.24, .60))      # small plants close the gaps
            w = rn.uniform(8, 16); kd = 'vine_flower' if (t + j // 4) % 5 in (0, 2) else 'vine'; c2 = c + rn.uniform(-12, 12)
            for _ in range(rn.randint(5, 8)): q = c2 + rn.gauss(0, w * .6); f_, s__ = fq(q); S.add(kd if rn.random() < .75 else 'vine', at(q, r + f_ - .04, Z + z + .52 + .42 * s__), rn.uniform(.55, 1.0) + 1.15 * exp(-((q - c2) / w) ** 2) * rn.random(), -radians(q))
            for _ in range(4): q = c + rn.uniform(-36, 36); f_, s__ = fq(q); S.add('vine', at(q, r + f_ - .04, Z + z + .50 + .42 * s__), rn.uniform(.30, .60), -radians(q))
            if t % 5 != j % 5 and near: kd, lo_, hi_ = rn.choice((('tree_orange', .44, .62), ('tree_green', .20, .27), ('tree_jaca', .24, .31))); S.add(kd, at(c + rn.uniform(-6, 6), r + .85, Z + z + .5), rn.uniform(lo_, hi_))
        continue
    band(m, [(rs - .06, z), (rs - .01, z - .03), (rs, z - .08), (rs, z - .30), (rs - .02, z - .35), (rs - .07, z - .36)], MW, N); band(m, [(rs - .13, z), (rs - .13, z + 1.02)], CG, 60); m.tube(pol(aa[::2], rs - .13, z + 1.05), .032, BZ, 6, closed=True)
    if not near: continue
    for q in np.arange(0, 360, 360 / 14):       # what people keep on their balconies
        q = q + (j % 2) * 9 + rn.uniform(-5, 5); r = rs - .75; e = rn.random(); p = at(q, r, Z + z)
        if e < .26: seat(at(q - 4.5, r, Z + z), q + rn.uniform(-30, 30)); seat(at(q + 4.5, r, Z + z), q + rn.uniform(-30, 30)); seat(at(q, r + .1, Z + z), 0, table=True)
        elif e < .60: kd, lo_, hi_ = rn.choice((('tree_orange', .30, .42), ('tree_green', .14, .19), ('tree_orange', .30, .42), ('bush', .5, .8), ('bush_white', .45, .7), ('lavender', .7, 1.0), ('grass', .8, 1.2))); pot(p, rn.uniform(.35, .6), rn.uniform(.2, .32), rn.choice((MW, PS, TC)), kd, rn.uniform(lo_, hi_))
        elif e < .80: b = np.linspace(-1, 1, 25) * rn.uniform(4, 9) + q; h_ = np.linspace(z + .06, z + FH - .40, 2); FU.grid(np.stack([pol(b, rs - .34 + .05 * np.sin(np.arange(25) * 1.9), h) for h in h_], 1), FAB)
        elif e < .86: inst(PE[rn.choice(('idle_02', 'talk_01', 'talk_02', 'pair_view'))], at(q, rs - .55, Z + z), -radians(q) + rn.uniform(-.4, .4), 1, TOW)
        else:       # a trough at the edge, with something that trails over it
            FU.box(at(q, rs - .33, Z + z + .23), (1.5, .30, .44), PS, (0, 0, -radians(q)), .03); kd = rn.choice(('bush_white', 'lavender', 'bush_magenta', 'bush', 'bush_purple'))
            for d_ in (-2.6, -.9, .9, 2.6): S.add(kd if rn.random() < .7 else 'bush', at(q + d_, rs - .33, Z + z + .38), rn.uniform(.30, .46))
            for d_ in (-2.2, .3, 2.4): S.add('vine', at(q + d_ + rn.uniform(-.5, .5), rs + .03, Z + z + .03), rn.uniform(.20, .42), -radians(q))
# under the terrace: fins like the gills of a mushroom, and the rounded rim
band(m, [(10.5, -1.45), (13.6, -1.45), (R + .3, -1.22)], MS, N, flip=True)
for q in np.linspace(0, 360, 84, endpoint=False):
    r_ = np.linspace(12.6, R + .55, 8); lo = np.interp(r_, [12.6, 14.2, 15.6, R + .55], [-2.15, -1.95, -1.55, -1.18]); hi = np.interp(r_, [12.6, R + .55], [-1.40, -1.10]); e = np.degrees(.045 / r_); m.grid(np.stack([pol(q - e, r_, hi), pol(q - e, r_, lo), pol(q + e, r_, lo), pol(q + e, r_, hi)], 1), MW, smooth=False)
m.make('terrace_stem', TOW); FU.make('stem_things', TOW); S.flush(TOW, PL, 'stem'); FU, S = Mesh(), A.Site()
# ---------------------------------------------------------------- the terrace
m = Mesh(); view = lambda a: 1 - smooth((np.abs((np.asarray(a, float) - 20 + 180) % 360 - 180) - 58) / 14)      # 1 where the last picture looks out: planting stays low there
hv = .06 + .30 * (1 - view(aa)); band(m, [(R + .02, .10), (R + .03, .02), (R + .04, -.18)], MW, N); band(m, [(R + .04, -.16), (R + .55, hv * .5 - .14), (R + 1.02, hv - .14)], MU, N); band(m, [(R + .985, hv - .16), (R + .985, hv - .012), (R + .997, hv), (R + 1.188, hv), (R + 1.20, hv - .012), (R + 1.20, hv - .062), (R + 1.17, hv - .072), (R + 1.17, -.44)], PS, N, smooth=False); band(m, [(R + 1.155, -.44), (R + 1.155, -.475)], LT, N); band(m, [(R + 1.17, -.475), (R + 1.0, -.80), (R + .7, -1.04), (R + .3, -1.24)], MW, N)
band(m, [(0, 0), (3.97, 0)], TS, N); band(m, [(4.03, 0), (7.5, 0), (11.34, 0)], TS, N); band(m, [(11.46, 0), (13.5, 0), (15.60, 0)], DK, N)
for r in (4.0, 11.4): e = .03 if r < 5 else .06; band(m, [(r - e, 0), (r - .018, .001)], SD, N, smooth=False); band(m, [(r - .018, .002), (r + .018, .002)], LT, N); band(m, [(r + .018, .001), (r + e, 0)], SD, N, smooth=False)       # light lines flush with the floor, in a steel frame
band(m, [(15.60, -.02), (15.60, .036)], SD, N); band(m, [(15.585, .006), (15.585, .026)], LT, N); band(m, [(15.60, .036), (15.505, .036), (15.50, .042), (15.50, .102), (15.512, .115), (16.02, .115), (16.03, .0)], PS, N, smooth=False)
# railing: thin bronze uprights, a pane between each two, a flat bar and an oval teak handrail
RR = R - .32; np_ = 62; st = 360 / np_; m.sweep(pol(aa, RR, 1.112), [(.040 * cos(t), .028 * sin(t)) for t in np.linspace(0, 2 * pi, 14, endpoint=False)], RT, closed=True); m.sweep(pol(aa, RR, 1.080), [(-.022, -.006), (.022, -.006), (.022, .006), (-.022, .006)], BZ, closed=True)
for i in range(np_):
    q = i * st + 2.2; b = radians(-q); m.box(at(q, RR, Z + .595), (.014, .060, .97), BZ, (0, 0, b)); m.box(at(q, RR, Z + .125), (.09, .13, .02), BZ, (0, 0, b)); [m.box(at(q + e, RR + o, Z + .138), (.016, .016, .010), SD, (0, 0, b)) for e in (-.10, .10) for o in (-.045, .045)]
    a_ = np.linspace(q + .16, q + st - .16, 5); m.grid(np.stack([pol(a_, RR, .16), pol(a_, RR, 1.02)], 1), GL, uv=np.stack([np.stack([a_ * .27, 0 * a_], 1), np.stack([a_ * .27, 0 * a_ + .86], 1)], 1)); m.grid(np.stack([pol(a_, RR - .006, 1.02), pol(a_, RR + .006, 1.02)], 1), GE)
    for e in (q + .16, q + st - .16): m.box(at(e, RR, Z + .59), (.010, .014, .86), GE, (0, 0, b))
    [m.box(at(q, RR, Z + h), (.075, .034, .05), SD, (0, 0, b)) for h in (.32, .86)]
    if i % 3 == 0: m.sweep(pol(np.linspace(q - .03, q + .03, 3), RR, 1.112), [(.0418 * cos(t), .0298 * sin(t)) for t in np.linspace(0, 2 * pi, 14, endpoint=False)], BZ)       # sleeve where two lengths of the handrail meet
# planting beds. Light glows from the gap under their edge, a thin black drip line lies on the soil
def drift(q, w, pal):
    """What grows at angle q: one idea for each stretch of a bed, so colours come in drifts and not as confetti. A third stays green."""
    return rn.choice(('bush', 'fern', 'grass', 'bush')) if rn.random() < .30 else rn.choice(pal[int((q + 720 + rn.gauss(0, w * .12)) // w * 5) % len(pal)])
PINK, WHITE, BLUE, CORAL = ('bush_magenta', 'bush_magenta', 'bush_white'), ('bush_white', 'lavender', 'bush_white'), ('lavender', 'bush_purple', 'lavender'), ('bush_coral', 'bush_gold', 'bush_coral')
def bed(a0, a1, rm, hw, h, pal, n, sc, n_=40, w=11):
    f = arcbed(m, a0, a1, rm, hw, h, PS, MU, n=n_); m.tube(pol(np.linspace(a0 + 1, a1 - 1, 60), rm - hw * .55 + .05 * np.sin(np.arange(60) * .9), h - .085), .009, SK, 5)
    for i in range(n): q = rn.uniform(a0, a1); S.add(drift(q, w, pal), tuple(f(q)), rn.uniform(*sc))
bed(-58, 18, 14.25, .85, .62, (BLUE, WHITE, PINK, WHITE, CORAL), 130, (.5, .95)); bed(56, 100, 14.25, .85, .70, (PINK, WHITE, BLUE), 0, (.55, .95)); bed(-10, 37, 9.25, 1.2, .50, (WHITE, BLUE, ('grass', 'bush_white', 'fern')), 84, (.5, .9))
for a0, a1, rm, hw in ((114, 164, 13.6, 1.45), (176, 230, 13.6, 1.45), (242, 294, 14.1, .95), (122, 170, 7.0, 1.6), (186, 234, 7.0, 1.6)): bed(a0, a1, rm, hw, .55, (PINK, WHITE, CORAL, BLUE, WHITE), int((a1 - a0) * hw * 2.6), (.6, 1.15), 30, 15)
for q, r, kd, sc in ((128, 7.0, 'tree_orange', .66), (156, 13.4, 'tree_jaca', .42), (208, 13.5, 'tree_green', .34), (222, 7.0, 'tree_orange', .55), (185, 13.6, 'tree_orange', .5), (-9, 9.2, 'tree_jaca', .56)): S.add(kd, at(q, r, Z + .4), sc)
b_ = np.linspace(-10, 37, 40); [FU.grid(np.stack([pol(b_, 10.57 + o, h) for o, h in ((x, .43), (x, .49), (x + .085, .49), (x + .085, .43))], 1), TK, smooth=False, flip=True) for x in (0, .1, .2, .3, .4)]; [FU.box(at(q, 10.8, Z + .25), (.05, .46, .36), BZ, (0, 0, -radians(q))) for q in np.linspace(-9, 36, 9)]      # a long curved bench on the sunny side of the bed
hp = np.array(at(13, 10.80, Z + .49)); FU.revolve([(.215, .012), (.20, .004), (.105, .012), (.098, .075), (.080, .110), (0, .118)], SW, tuple(hp), 24, sy=1.12); FU.box(tuple(np.array(at(15.6, 10.76, Z + .505))), (.21, .145, .026), TE, (0, 0, .5)); FU.box(tuple(np.array(at(15.6, 10.76, Z + .505)) + (.004, .002, 0)), (.205, .150, .018), FAB, (0, 0, .5))      # a straw hat and a book somebody left on the bench
# lily pond
arcbed(m, -112, -24, 6.1, 1.35, .26, PS, WA, crown=0)
for i in range(120):
    c = rn.choice((-101, -96, -62, -58, -33)); p = pol(c + rn.gauss(0, 7), 6.1 + rn.gauss(0, .55), .156); d = np.hypot(p[0] - cx, p[1] - cy)
    if 4.98 < d < 7.22 and -110 < np.degrees(np.arctan2(p[0] - cx, p[1] - cy)) < -26: r = rn.uniform(.07, .20); w = rn.uniform(0, 6.28); t = np.linspace(.18, 2 * pi - .18, 12); m.ngon(np.concatenate([p[None], np.c_[p[0] + r * np.cos(t + w), p[1] + r * np.sin(t + w), np.full(12, p[2] + .004 * rn.random())]]), LI)
for c, n in ((-107, 9), (-28, 6)): [S.add(rn.choice(('grass', 'grass', 'fern')), tuple(pol(c + rn.uniform(-3, 3), 6.1 + rn.uniform(-.9, .9), .13)), rn.uniform(.8, 1.3)) for _ in range(n)]
# lounge between pond and deck, under a parasol
def sofa(a, r, w, face):
    p = at(a, r); t = -radians(face); f = lambda x, y, z: tuple(np.array(p) + (x * cos(t) - y * sin(t), x * sin(t) + y * cos(t), z)); FU.box(f(0, 0, .16), (w, .90, .12), TK, (0, 0, t)); n = max(1, round(w / .8)); c = (w - .1) / n
    for i in range(n): x = -w / 2 + .05 + c * (i + .5); FU.box(f(x, .05, .31), (c - .02, .80, .20), LG, (0, 0, t), .07); FU.box(f(x, -.33, .60), (c - .03, .20, .46), LG, (-.20, 0, t), .08)
    [FU.box(f(x + rn.uniform(-.05, .05), -.17, .58), (.46, .14, .42), rn.choice((TC, TE, FAB)), (-.35, rn.uniform(-.1, .1), t + rn.uniform(-.2, .2)), .06) for x in ((-w / 2 + .32, w / 2 - .34) if w > 1.2 else (0,))]
    [FU.box(f(s_ * (w / 2 + .03), 0, .36), (.07, .90, .46), TK, (0, 0, t)) for s_ in (-1, 1)]; FU.box(f(0, -.47, .44), (w, .05, .52), TK, (-.16, 0, t))
lc = np.array(at(-60, 9.7)); ang = lambda p: (np.degrees(np.arctan2(p[0] - cx, p[1] - cy)), np.hypot(p[0] - cx, p[1] - cy))
sofa(*ang(lc + (1.35, -.15, 0)), 2.4, -92); sofa(*ang(lc + (-.15, 1.55, 0)), 2.4, 178); sofa(*ang(lc + (-.35, -1.45, 0)), 1.0, 12); FU.revolve([(0, .34), (.55, .34), (.55, .29), (.12, .27), (.12, .02), (.34, 0)], TK, tuple(lc), 28); FU.revolve([(0, .345), (.17, .35), (.20, .385), (.19, .385), (.16, .36), (0, .355)], BZ, tuple(lc), 20)
for x, y in ((.30, .12), (.22, -.24)): FU.revolve([(0, .345), (.032, .345), (.036, .43), (.030, .43), (.028, .36), (0, .355)], GE, tuple(lc + (x, y, 0)), 10)
pc = lc + (.75, .75, 0); PR = 1.95; ribs_ = [2 * pi * i / 8 + .2 for i in range(8)]; tt = np.linspace(0, 1, 7); cl = []
for i in range(8):       # canopy: eight fields of cloth that sag a little between the ribs
    for e in np.linspace(0, 1, 6)[:-1]: k_ = (1 - e) * np.array([cos(ribs_[i]), sin(ribs_[i])]) + e * np.array([cos(ribs_[i] + pi / 4), sin(ribs_[i] + pi / 4)]); sg_ = 4 * e * (1 - e); cl.append(np.stack([pc[0] + k_[0] * PR * tt * (1 - .05 * sg_ * tt), pc[1] + k_[1] * PR * tt * (1 - .05 * sg_ * tt), pc[2] + 2.95 - .62 * tt ** 1.15 - .07 * sg_ * tt], 1))
FU.grid(np.stack(cl), FAB, cu=True); [FU.tube(cl[i * 5] + (0, 0, .004), .009, LG, 5) for i in range(8)]; FU.tube(np.stack(cl)[:, -1], .011, LG, 5, closed=True); [FU.tube([pc + (0, 0, 2.90), pc + (cos(w) * PR * .99, sin(w) * PR * .99, 2.31)], .012, BZ, 5) for w in ribs_]; mp = np.array(at(-44, 10.9)); FU.tube(bez(mp, mp + (0, 0, 2.6), mp + (0, 0, 3.35), pc + (0, 0, 2.98), n=20), .035, BZ, 10); FU.box(tuple(mp + (0, 0, .05)), (.8, .8, .10), PS, (0, 0, .4))
FU.revolve([(0, 3.03), (.03, 3.01), (.022, 2.97), (.05, 2.955), (.05, 2.93)], BZ, tuple(pc), 12)
for q, r, h, w, mt, kd, sc in ((-65.5, 14.3, .62, .36, TC, 'tree_orange', .42), (-70, 14.6, .42, .26, PS, 'lavender', .8), (22.5, 13.9, .5, .3, TC, 'bush_white', .55), (104, 14.3, .62, .36, PS, 'tree_orange', .34), (107.5, 14.6, .42, .26, TC, 'bush_gold', .6), (-20, 9.0, .55, .34, TC, 'broad', 1.5), (110, 8.0, .6, .36, PS, 'tree_orange', .36)): pot(at(q, r), h, w, mt, kd, sc)
# blossoms the wind has brought down: blue ones under the tree, pink ones by the railing
for i in range(620):
    if i < 520: w = rn.uniform(0, 6.28); d = abs(rn.gauss(0, 2.1)); p = np.array(at(-9, 9.2)) + (d * cos(w) + .5, d * sin(w) - .2, 0); u_ = 0
    else: p = np.array(at(rn.uniform(22, 62), 15.45 - abs(rn.gauss(0, .55)))); u_ = 1
    r = np.hypot(p[0] - cx, p[1] - cy); a = np.degrees(np.arctan2(p[0] - cx, p[1] - cy))
    if (-13 < a < 40 and 8.0 < r < 11.1) or (r > 13.35 and a < 20) or r > 15.48: continue
    w = rn.uniform(0, 6.28); s_ = rn.uniform(.012, .022); x, y = np.array([cos(w), sin(w), 0]) * s_, np.array([-sin(w), cos(w), 0]) * s_ * .6; z = np.array([0, 0, 1]); m.raw([p - x + z * .006, p - y + z * .003, p + x + z * rn.uniform(.004, .014), p + y + z * .003], [(0, 1, 2, 3)], PF, [[u_, 0]] * 4)
# planting outside the railing. In the last picture it stays below the glass
for i in range(230): q = rn.uniform(0, 360); v = float(view(q)); S.add(rn.choice(('bush', 'fern', 'lavender', 'bush_white', 'grass')) if v > .5 else drift(q, 24, (('bougain', 'bush_magenta'), WHITE, ('bougain', 'bush_purple'), ('bush_white', 'bush'), ('bougain_coral', 'bush_coral'))), at(q, R + rn.uniform(.35, .95), Z + (.0 if v > .5 else .2)), rn.uniform(.26, .40) if v > .5 else rn.uniform(.7, 1.35))
for i in range(110): q = rn.uniform(-40, 80); S.add(rn.choice(('fern', 'grass', 'fern', 'bush', 'lavender')), at(q, R + rn.uniform(.22, .92), Z - .04), rn.uniform(.24, .46))
for c in np.arange(4, 360, 21.5):
    w = rn.uniform(4, 8); kd = 'vine_flower' if rn.random() < .4 else 'vine'; v = float(view(c)); hv_ = .06 + .30 * (1 - v)
    for _ in range(rn.randint(4, 7)): q = c + rn.gauss(0, w * .7); S.add(kd if rn.random() < .7 else 'vine', at(q, R + 1.10, Z + hv_ + .02), (rn.uniform(.55, .9) + 1.1 * exp(-((q - c) / w) ** 2) * rn.random()) * (1 if v < .5 else .55), -radians(q))
    for _ in range(3): q = c + rn.uniform(-11, 11); S.add('vine', at(q, R + 1.10, Z + hv_), rn.uniform(.28, .5), -radians(q))
m.make('terrace', TOP)
# ---------------------------------------------------------------- flowers close to the lens, branch, people
# dice and the seed repeat the dice of the first version, so every flower that the last picture shows stays where it was. The first loop only turns the dice on
dice = random.Random(3); random.seed(5); SF = A.Site(); [(dice.uniform(0, 1), dice.choice(range(7)), dice.uniform(0, 1), dice.uniform(0, 1), random.uniform(0, 1)) for _ in range(120)]
for i in range(90): q = dice.uniform(57, 99); SF.add(dice.choice(('bush', 'bush_magenta', 'bush_coral', 'bush_white', 'lavender', 'bush_gold')), at(q, dice.uniform(13.7, 14.8), Z + .6), dice.uniform(.55, .95))
# tall on the left edge, low under the pair, a coral group at the lower right corner. The first shrub of the row with fixed numbers gets the tall kind (scatter draws the kinds by the number of plants), so it stands low. Higher up it hid the tower from frame 848 to 857, one second after the lock
E = 140.15; lo = lambda h: np.interp(h, [-46, -33, -27, -20, -8], [.34, .16, -.42, -1.10, -1.3])
for i in range(44): h = dice.uniform(-36, -27.5); d = dice.uniform(2.8, 4.2); SF.add('bloom' if dice.random() < .8 or h > -42 else 'bougain', cam(h, d, E + lo(h) * d / 3 - dice.uniform(.05, .5) - .72), dice.uniform(1.15, 1.45))
for i in range(80): h = dice.uniform(-35, -22.5); d = dice.uniform(3.0, 4.2); SF.add('bloom', cam(h, d, E + lo(h) * d / 3 - dice.uniform(.1, .4) - .70), dice.uniform(1.0, 1.3))
for h, d, z, sc in ((-39, 3.0, -1.10, 1.05), (-36, 3.5, -.95, 1.25), (-34, 3.1, -1.35, 1.0), (-41, 2.8, -1.2, 1.25), (-32, 3.7, -1.75, .95), (-37, 2.7, -1.7, 1.0), (-37, 3.2, -.72, 1.05), (-35, 3.0, -1.05, .95)): SF.add('bougain', cam(h, d, E + z), sc)
for i in range(60): h = dice.uniform(34, 56); d = dice.uniform(3.4, 5.0); SF.add('bloom' if dice.random() < .75 else 'bougain_coral', cam(h, d, E - np.interp(h, [34, 44, 56], [1.25, .95, .8]) * d / 3.4 - .7 - dice.uniform(0, .3)), dice.uniform(1.0, 1.35))
# a round bowl of cast stone under the flower group on the left, with low plants between the stems
bp = np.array(cam(-32.5, 3.45, Z)); FU.revolve([(.62, 0), (.66, .03), (.92, .55), (1.02, .70), (1.03, .735), (1.015, .75), (.965, .75), (.95, .735), (.94, .62)], PS, tuple(bp), 48); FU.revolve([(.945, .63), (.5, .69), (0, .72)], MU, tuple(bp), 32); FU.revolve([(.60, .0), (.60, .035)], SD, tuple(bp), 32)
for i in range(34): w = rn.uniform(0, 6.28); d = .94 * rn.random() ** .35; S.add(rn.choice(('bush', 'bush_magenta', 'fern', 'bush_magenta')), tuple(bp + (d * cos(w), d * sin(w), .66)), rn.uniform(.22, .42))
FU.make('terrace_things', TOP); S.flush(TOP, PL, 'terrace'); SF.flush(TOP, PL, 'front')
# branches overhead, moving a little in the wind. Each one grows out of a bough that comes down from above the picture, and the bough starts thin inside the limb and follows it past its open end, so no edge shows. They appear only when the camera is under them, from outside they would hang in the air
F = np.arange(0, 904, 4)
def bark(t):
    """Old bark: long ridges with dark cracks between them, dry plates, and pale lichen on some sides."""
    u, v, _ = t.uv().xyz(); q = t.vec(u * 2.2, v * 15, t.rand() * 9); n = t.noise(q, 1.6, 5, .65); cr = (n - .5).abs().step(.0, .055).max(1 - u.step(.15, .85)); pl = t.noise(t.vec(u * 9, v * 26, 3), 1.0, 4, .6); li = t.noise(t.vec(u * 3.1, v * 4.4, 7), 1.0, 4, .7).step(.56, .68) * u.step(.5, 1.1)
    return t.pbr(t.mix(li * .7, t.mix(cr, (.030, .022, .017), t.mix(pl, (.105, .080, .060), (.230, .190, .150))), (.34, .36, .27)), .88, normal=t.bump(cr * .7 + pl * .35 + li * .2, .010, .9))
BK = material('Bough', bark); top = np.array(at(44, 7.2, Z + 10.5))
def hang(o, i, ry, rz):
    t = F / L.FPS; look.curves(o, 'rotation_euler', F, np.stack([.02 * np.sin(t * 1.9 + i), ry + .018 * np.sin(t * 1.4 + i * 2), rz + .02 * np.sin(t * 1.1 + i)], 1)); look.curves(o, 'hide_render', np.array([0, 819, 820, 904]), np.array([[1], [1], [0], [0]]))
for i, (h, d, z, ry, rz, sc) in enumerate(((-60, 4.2, 142.55, .06, .40, 1.05), (-54, 4.5, 143.15, .12, .26, 1.10), (-69, 4.0, 142.40, .00, .66, .80))):
    one = D.collections.new(f'limb{i}'); one.objects.link(PL['limb'].objects[i % len(PL['limb'].objects)]); o = inst(one, cam(h, d, z), 0, sc, TOP); hang(o, i, ry, rz)
    c, s_, c1, s1 = cos(rz), sin(rz), cos(ry), sin(ry); Ro = np.array([[c * c1, -s_, c * s1], [s_ * c1, c, s_ * s1], [-s1, 0, c1]]); T_ = Ro.T @ (top + (.5 * cos(i * 2.1), .5 * sin(i * 2.1), 0) - np.array(cam(h, d, z))) / sc
    q = bez((-.22, 0, .006), (-.95, 0, .03), (-1.62, .03, .22), (-1.95, .10, 1.55 + .2 * i), .55 * T_ + (-.6, 0, .3), T_, n=91); le = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; foot = np.stack([-.22 - le, 0 * le, .005 + .039 * le], 1); q = foot + (q - foot) * smooth((le - .36) / .55)[:, None]; w = np.linspace(0, 1, 91); kn = np.interp(w, np.linspace(0, 1, 11), [0, 0, 0, .05, -.045, .05, -.05, .06, -.05, .04, 0]); q += np.stack([kn * cos(i * 1.7), kn * sin(i * 1.7 + .6), .4 * kn], 1); an = np.linspace(0, 2 * pi, 25)[None]; tg = np.gradient(q, axis=0); tg /= np.linalg.norm(tg, axis=1)[:, None]; sd = np.cross(tg, (.2, 1, .1)); sd /= np.linalg.norm(sd, axis=1)[:, None]; le = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))][:, None]
    rr_ = ((.026 + .0245 * smooth(le[:, 0] / .34) + .029 * w) * (1 + .11 * np.exp(-((w * 10 - np.round(w * 10)) / .16) ** 2) * (w > .12)))[:, None]; rr_ = rr_ * (1 + smooth(w[:, None] / .10) * (.050 * np.sin(3 * an + 5 * le + i) + .035 * np.sin(5 * an - 3.1 * le + 2 * i) + .025 * np.sin(8 * an + 9 * le) + .035 * np.sin(2 * an - 11 * le + i))); rr_ = rr_ * (1 - .34 * smooth(w[:, None] / .3)); bm = Mesh(); bm.grid(q[:, None] + rr_[..., None] * (np.cos(an)[..., None] * sd[:, None] + np.sin(an)[..., None] * np.cross(tg, sd)[:, None]), BK, uv=np.stack(np.broadcast_arrays(le, an * .07), -1)); b = bm.make(f'bough{i}', TOP, cam(h, d, z)); b.scale = (sc,) * 3; hang(b, i, ry, rz)
    for k_, sz, a in [(j + n_ * 4, s * (1 - .12 * n_), a_ + 2.7 * n_) for j, s, a_ in ((27 + i, .30, 1.3 - rz - .3 * i), (42 + i, .36, .5 - rz + .4 * i), (34 - i, .32, -1.0 - rz + .5 * i), (50 - i, .40, 2.3 - rz + .3 * i), (58 + i, .42, -.4 - rz - .4 * i), (67 - i, .46, 1.5 - rz + .5 * i)) for n_ in (0, 1)]: tw = inst(one, tuple(q[k_] + (.24 * cos(a), .24 * sin(a), .02)), (0, -.25, a), sz, TOP); tw.parent = b; look.curves(tw, 'hide_render', np.array([0, 819, 820, 904]), np.array([[1], [1], [0], [0]]))      # leafy side shoots
# the pair at the railing, two friends behind them
pa = 38.0; rr = RR - PE['pair_view'].get('rail_y', .4); inst(PE['pair_view'], at(pa, rr), -radians(pa), 1, TOP)
inst(PE['talk_01'], at(-22, 12.2), 1.2, 1, TOP); inst(PE['talk_02'], at(-28, 11.6), -1.9, 1, TOP)
# loose petals in the wind, at the places and with the drift of the first version. Now each one is a small curved blade that tumbles by itself
PA = material('PetalAir', lambda t: (lambda c: t.mixs(.45, t.node('BsdfDiffuse', Color=c), t.node('BsdfTranslucent', Color=c)))(t.mix(t.uv().xyz()[0].step(.02, .55), t.mix(t.uv().xyz()[1], (.830, .560, .640), (.880, .700, .640)), t.mix(t.uv().xyz()[1], (.640, .070, .260), (.800, .170, .270)))))
def blade(i):
    """One petal, 1 long: narrow at the foot, wide and round at the end, hollow across and bent along its length."""
    u = np.linspace(0, 1, 9)[:, None]; v = np.linspace(-1, 1, 6)[None]; w = .37 * (u + .015) ** .55 * np.sqrt(np.clip(1.02 - u ** 5, 0, 1)); q = Mesh(); k_ = (.55, .9, .3, 1.1)[i]; h = k_ * ((u - .4) ** 2 * .75 + v * v * w * .55) + .025 * v * np.sin(7 * u + i) + (.10 - .06 * i) * v * w * (u - .5); q.grid(np.stack(np.broadcast_arrays(u - .5 - .05 * np.abs(v) ** 3 * u, v * w, h), -1), PA, uv=np.stack(np.broadcast_arrays(u, i / 3 + 0 * v), -1)); o = q.make(f'startpetal{i}', TOP); me = o.data; D.objects.remove(o); return me
r = np.random.default_rng(2); f = np.arange(0, L.NF, 6); eye = np.load(WORK / 'cam.npy')[f * 4, :3]; b0, b1 = np.array([-66, -431, 139.5]), np.array([-52, -412, 146.]); mid = (b0 + b1) / 2; fk = np.arange(690, 908, 3); BL = [blade(i) for i in range(4)]
def fly(g, t): return mid + np.array((.55, .5, -.18)) * (1 + .25 * g) * (t - 27.5)[:, None] + np.stack([np.sin(t * (.9 + .2 * g) + g), np.cos(t * .7 + g * 2), np.sin(t * 1.3 + g)], 1) * .35
for g in range(3):
    P = r.uniform(b0, b1, (30, 3)) - mid; P = P[np.linalg.norm(P[:, None] + (fly(g, f / L.FPS) - eye)[None], axis=2).min(1) > 2.6]; a = r.normal(0, 1, (len(P), 3)); b = r.normal(0, 1, (len(P), 3)); s_ = .06 * r.uniform(.6, 1.3, len(P)); t = fk / L.FPS
    ex, ey, ez = .05 * np.sin(t * .8 + g), .05 * np.cos(t * .6), .02 * t; cz, sz = np.cos(ez), np.sin(ez); Rm = np.stack([np.stack([cz, -sz, cz * ey + sz * ex], 1), np.stack([sz, cz, sz * ey - cz * ex], 1), np.stack([-ey, ex, 1 + 0 * t], 1)], 1)
    for i in range(len(P)):
        o = put(f'startpetal{g}_{i}', BL[i % 4], TOP, scale=float(s_[i])); w = 1.6 + abs(a[i, 0]) * 1.5; ph = a[i, 1] * 3; look.curves(o, 'location', fk, fly(g, t) + Rm @ P[i] + np.stack([np.sin(t * w * .8 + ph), np.cos(t * w * .7 + ph), .5 * np.sin(t * w * 1.6)], 1) * .035)
        look.curves(o, 'rotation_euler', fk, np.stack([ph + np.sign(a[i, 2]) * w * t + .5 * np.sin(1.3 * w * t), b[i, 0] + .4 * np.sin(.8 * w * t + ph), b[i, 1] * 3 + .5 * b[i, 2] * t], 1))
# ---------------------------------------------------------------- light
def lamp(name, kind, energy, color, loc, aim, size=0.0, span=None):
    """Light that the camera never sees directly. With span=(from, to) it comes up between two frames, while the camera looks elsewhere."""
    l_ = D.lights.new(name, kind); l_.color = color; l_.energy = energy; o = bpy.data.objects.new(name, l_); C.objects.link(o); o.visible_camera = False; o.location = loc; o.rotation_euler = (V(aim) - V(loc)).to_track_quat('-Z', 'Y').to_euler()
    if kind == 'AREA': l_.shape = 'DISK'; l_.size = size; o.visible_glossy = False
    if span: fr_ = np.arange(span[0], span[1] + 1, 5.); w_ = smooth((fr_ - span[0]) / (span[1] - span[0])); look.curves(l_, 'energy', fr_, (energy * w_)[:, None])
    return o
# This part has its own evening sun, lamps with a parallel beam (a spread of 0) that light nothing else. The tower gets it from the side where the camera comes from, the terrace with more light from the front, where the sun stands in the last picture. They stand 56 and 36 m away, where no building can come between. They are far wider than the tower, because Cycles picks the lamp for each sample by size and energy. By calculation every sixth sample would go to this sun with 170 and 110 m, and more than every third goes to it with 400 and 600 m.
# Sun lamps with a list of the things that may shade them look the same, but with such a list Cycles follows one more ray through every leaf after every bounce. The last picture then took 7.9 s instead of 3.8 s at 960 pixels. Five beams, spread over the width of the sun, make the soft shadow edges near the camera
for nm, az, el, own, z0, off, wide, n in (('KeyStem', -112, 23, TOW, 80, 56, 400, 1), ('KeyTop', -62, 19, TOP, Z, 36, 600, 5)):
    for j in range(n):
        q = 2 * pi * j / n; dv = .21 * (n > 1); d = V(L.direction(az + dv * cos(q) / cos(radians(el)), el + dv * sin(q))); ks = lamp(f'{nm}{j}', 'AREA', 15 / n * wide * wide, (1, .825, .62), tuple(V((cx, cy, z0)) + d * off), (cx, cy, z0), wide, (585, 645))
        ks.data.shape = 'SQUARE'; ks.data.spread = 0; ks.visible_glossy = True; ks.light_linking.receiver_collection = own
# KeyShade keeps the sun of the city off this part, so nothing here is lit twice, whether a cloud stands over it or not. Only shadow rays can see it, and it stops only those that go toward that sun, so the light of the sky comes through. It has the outline that the tower turns to the sun, so the city gets no other shadow than the one of the tower itself. Before frame 585 it lies below the ground
K_ = np.array(L.KEY); K_ = K_ / np.linalg.norm(K_); SH = material('SunShade', lambda t: t.node('BsdfTransparent', Color=t.mix(t.inc().dot(tuple(float(q) for q in K_)).abs() > cos(radians(2.5)), (1, 1, 1), (0, 0, 0))), fog=False); tn = K_[2] / np.hypot(K_[0], K_[1]); e_ = np.array([K_[0], K_[1]]) / np.hypot(K_[0], K_[1]); far_ = 70.0; hz = np.linspace(-100, 11, 226); half = np.interp(hz, [-100, -60, -36, -22, -13, -7, -3, 0, 3, 6, 8, 11], [13.5, 12.5, 12.5, 13, 14.5, 16.5, 18, 18.4, 17.5, 13, 9, 8.5])      # half width of the tower with its plants, by height above the terrace
rows = [(h, sqrt(w)) for h in np.arange(-78, 42, 1.5) for w in [(half ** 2 - (far_ - (h - hz) / tn) ** 2).max()] if w > 0]; m = Mesh(); m.grid(np.stack([np.array([[cx + e_[0] * far_ + e_[1] * x * (w + .7), cy + e_[1] * far_ - e_[0] * x * (w + .7), Z + h] for h, w in rows]) for x in (-1, 1)], 1), SH)
ko = m.make('KeyShade', C); ko.visible_camera = ko.visible_diffuse = ko.visible_glossy = ko.visible_transmission = ko.visible_volume_scatter = False; look.curves(ko, 'location', np.array([0., 584, 585, 900]), np.array([[0, 0, -4000.], [0, 0, -4000], [0, 0, 0], [0, 0, 0]]))
# a soft white reflector behind the camera, as a film crew would hold up, so the flowers on the shaded side keep their colour
lamp('Bounce', 'AREA', 45, (1, .92, .82), cam(-120, 3.2, 142.6), cam(-34, 3.4, 139.8), 3.4)
# big soft lights on the shaded side of the flower ring and of the tower
for nm, loc, aim, size, E, co in (('FillRing', (4, -442, 44), (0, -366, 24), 30, 3.0, (1, .92, .82)), ('FillStem', (20, -520, 76), (-72, -436, 95), 40, .35, (.86, .93, 1))): lamp(nm, 'AREA', E * pi * (V(aim) - V(loc)).length_squared, co, loc, aim, size, (585, 640))
save('start')
