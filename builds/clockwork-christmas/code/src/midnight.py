"""MIDNIGHT: a clock tower telescopes out of a jewelled lid, strikes twelve, and a golden sleigh leaves the square over a ramp that unfolds.
Order in this file: helpers, materials, square, tower (nested sleeves on a chain of empties), heralds, ramp, sleigh and reindeer, sparks, light."""
from core import *
import look, mats, core as CORE
S4 = [rz(k * pi / 2) for k in range(4)]       # south, east, north, west: every side is made for the south (it looks to -Y) and turned
UP = rx(rad(90))                              # a flat plate becomes a wall that looks south: plate x stays x, plate y is the height, its thickness comes toward -Y
R2 = sqrt(2)
t2f = lambda t: t * FPS
ZF = .06                                      # top of the square
# ------------------------------------------------------------------ helpers
def octa(h, d):
    """Corners of a square of half width h whose corners are cut at distance d from the centre."""
    c = d * R2 - h; return [(h, -c), (h, c), (c, h), (-c, h), (-h, c), (-h, -c), (-c, -h), (c, -h)]
def loft8(prof, close=False):
    """Eight-sided lathe, prof = [(h, d, z), ...], up on the outside."""
    v = [(x, y, z) for h, d, z in prof for x, y in octa(h, d)]; n = len(prof); f = []
    for i in range(n if close else n - 1):
        a, b = i * 8, ((i + 1) % n) * 8; f += [[a + k, a + (k + 1) % 8, b + (k + 1) % 8, b + k] for k in range(8)]
    return np.array(v, float), f
def cap8(h, d, z, down=False): q = octa(h, d); f = [list(range(8))]; return np.array([(x, y, z) for x, y in q]), [f[0][::-1]] if down else f
def rect(w, h, x=0., y=0.): return [(x - w / 2, y - h / 2), (x + w / 2, y - h / 2), (x + w / 2, y + h / 2), (x - w / 2, y + h / 2)]
def arch(w, z0, h, pointed=False, x=0., n=9):
    r = w / 2
    if not pointed: top = [(x + r * cos(a), z0 + h - r + r * sin(a)) for a in np.linspace(0, pi, 2 * n)]
    else:
        zs = z0 + h - w * .866; top = [(x - r + w * cos(a), zs + w * sin(a)) for a in np.linspace(0, pi / 3, n)] + [(x + r - w * cos(a), zs + w * sin(a)) for a in np.linspace(pi / 3, 0, n)[1:]]
    return [(x - r, z0), (x + r, z0)] + top
def circ(r, n=48, x=0., y=0.): return [(x + r * cos(a), y + r * sin(a)) for a in np.linspace(0, TAU, n, endpoint=False)]
def inset(P, k):      # shrink an outline around its middle by an absolute amount
    P = np.array(P); c = (P.min(0) + P.max(0)) / 2; s = (P.max(0) - P.min(0)) / 2; return (c + (P - c) * (1 - k / s)).tolist()
def panel(g, P, y, mat, fr='gold', w=.022, d=.03, rivets=True):
    """Enamel panel in a raised gold frame on a wall that looks south. y is the plane of the wall."""
    M = loc(0, y, 0) @ UP; g.add(plate([P, inset(P, w)], d, .006), fr, M); g.add(plate([inset(P, w * .7)], d * .45, .003), mat, M)
    if rivets:
        P = np.array(P); a, b = P.min(0), P.max(0)
        for x in (a[0] + w / 2, b[0] - w / 2):
            for z in (a[1] + w / 2, b[1] - w / 2): g.add(ball(w * .42, 8), 'gold', loc(x, y - d, z))
def spiral(r, turns, n=26, a0=0., r0=.12, s=1): return [((r0 + (1 - r0) * i / n) * r * cos(a0 + s * TAU * turns * i / n), (r0 + (1 - r0) * i / n) * r * sin(a0 + s * TAU * turns * i / n), 0) for i in range(n + 1)]
def scales(g, h0, d0, z0, h1, d1, z1, rows, w, mat, mat2=None, th=.014):
    """Rows of pointed roof scales on an eight-sided roof."""
    A, B = np.array(octa(h0, d0)), np.array(octa(h1, d1)); V_ = {mat: [], mat2: []}; F_ = {mat: [], mat2: []}; rng = random.Random(3)
    for k in range(8):
        a0, a1, b0, b1 = [np.array([*q, z]) for q, z in ((A[k], z0), (A[(k + 1) % 8], z0), (B[k], z1), (B[(k + 1) % 8], z1))]; n = np.cross(a1 - a0, (b0 + b1) / 2 - (a0 + a1) / 2); n /= np.linalg.norm(n); ex = (a1 - a0) / np.linalg.norm(a1 - a0); up = np.cross(n, ex); H = np.linalg.norm((b0 + b1 - a0 - a1) / 2) / rows
        for j in range(rows):
            p, q = a0 + (b0 - a0) * j / rows, a1 + (b1 - a1) * j / rows; W = np.linalg.norm(q - p); m = max(int(round(W / w)), 1); s = W / m
            for i in range(m + (j % 2)):
                x = (i + (.5 if not j % 2 else 0)) * s; sw = s * .96; l_, r_ = max(x - sw / 2, 0), min(x + sw / 2, W); mx = (l_ + r_) / 2; hw = (r_ - l_) / 2
                if hw < .008: continue
                mt = mat2 if mat2 and rng.random() < .13 else mat; O = [(-1, 1.25), (-1, .35), (-.62, .02), (0, -.16), (.62, .02), (1, .35), (1, 1.25)]; base = len(V_[mt]); lift = lambda y: th * (1.15 - .8 * y)
                for ins, up_ in ((1., 0.), (1., .7), (.84, 1.)):
                    for ox, oy in O: V_[mt].append(p + ex * (mx + ox * hw * ins) + up * (((oy - .5) * ins + .5) * H) + n * (lift(oy) * up_ + .002))
                F = F_[mt]
                for L0 in (0, 7): F += [[base + L0 + c, base + L0 + (c + 1) % 7, base + L0 + 7 + (c + 1) % 7, base + L0 + 7 + c] for c in range(7)]
                F.append([base + 14 + c for c in range(7)])
    for mt in V_:
        if V_[mt]: g.add((np.array(V_[mt]), F_[mt]), mt)
    for a, b in zip(A, B): g.add(tube([(*a, z0), (*b, z1)], .013, 6), 'gold')
def snowring(h, d, z, r, seed=0, gap=0.):
    """Lumpy ridge of snow that lies on a ledge."""
    P = []; q = octa(h, d)
    for a, b in zip(q, q[1:] + q[:1]): n = max(int(hypot(b[0] - a[0], b[1] - a[1]) / .05), 2); P += [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n, z) for i in range(n)]
    R = [r * (.55 + .75 * abs(noise.noise(V((p[0] * 4 + seed, p[1] * 4, seed)))) * 1.6 + .2 * noise.noise(V((p[0] * 13, p[1] * 13, seed)))) for p in P]; v, f = tube(P, R, 8, True); v[:, 2] = z + np.maximum(v[:, 2] - z, -.01) * .75; return v, f
def heap(r, h, seed=0, n=22):
    def fn(u, v): a, q = TAU * u, v; x, y = r * q * cos(a), r * q * sin(a); return (x, y, h * (1 - q * q) ** 1.1 * (1 + .5 * noise.noise(V((x * 5 / r * .4 + seed, y * 5 / r * .4, seed)))))
    v, f = grid(fn, n, 7); return v, [q[::-1] for q in f]
def dirM(p, q, s=1.):
    """Matrix that lays a rod of length 1 along +Y from p to q."""
    d = V(q) - V(p); return loc(*p) @ look3(d) @ sc(s, max(d.length, 1e-4), s)
def look3(d): d = V(d); return D_look(d, (0, 0, 1) if abs(d.normalized().z) < .98 else (1, 0, 0))
from core import look as D_look      # the matrix helper of core, the name look belongs to the light module here
import look
def keyed(o, path, fn, f0, f1): fr = np.arange(f0, f1 + 1); curves(o, path, fr, np.array([fn(f) for f in fr]))
# ------------------------------------------------------------------ materials of this place
def materials():
    if D.materials.get('mn_lamp'): return
    def lamp(t):
        oi = t.n('ObjectInfo'); c = t.xyz(mats.S(t.nt, oi.outputs['Color']))[0]; b = mats.pbr(t, Base_Color=(.95, .60, .25), Roughness=.12, Transmission_Weight=.3, Emission_Color=(1., .56, .19)); t.links.new((c * 26. + .05).k, b.inputs['Emission Strength']); return b
    def dial(t):
        """Fired enamel, warm from the lamp behind it: fine crackle, stains near the edges, thin printed rings for the minutes."""
        p = t.obj(); x, y, z = t.xyz(p); r = (x * x + z * z)._m('SQRT') if False else (x * x + y * y)._m('SQRT'); q = t.P(); ro, h = mats.wear(t, q, .10, 1.); n = t.noise(q, 4., 5, .65); c = t.mix(n.step(.30, .72), (.44, .32, .18), (.68, .57, .39)); cr = t.voro(q, 13., 'DISTANCE_TO_EDGE').step(.0, .012); c = t.mix((1 - cr) * n.step(.42, .62) * .75, c, (.20, .11, .05))
        ring = (((r - .735).abs() < .0022) + ((r - .789).abs() < .0022) + ((r - .512).abs() < .0022)).clip(); c = t.mix(ring * .85, c, (.05, .035, .05)); ed = r.step(.70, .83); c = t.mix(ed * .5, c, (.42, .25, .10)); c = t.mix(t.ao(.05).step(.1, .8), (.22, .11, .035), c)
        return mats.pbr(t, Base_Color=c, Roughness=ro, Coat_Weight=1., Coat_Roughness=.05, Emission_Color=t.mix(.45, c, (1., .56, .20)), Emission_Strength=(1 - r.step(.35, .85) * .70) * .62, Normal=t.bump(h + cr * .4, .0014, .6))
    def floor(t):
        """Dark slate between the plates. Wind has left the snow in patches."""
        p = t.P(); n = t.noise(p, 1.5, 6, .62); f = t.noise(p, 26., 5, .7); m = (n + (f - .5) * .22).step(.47, .56); st = t.mix(t.noise(p, 9., 5, .7).step(.3, .7), (.016, .018, .030), (.060, .062, .085)); sn = t.mix(f, (.62, .68, .82), (.86, .89, .95)); return mats.pbr(t, Base_Color=t.mix(m, st, sn), Roughness=t.mix(m, .42, .75) if False else (m * .35 + .38), Normal=t.bump(m * 1.2 + f * .35, .012, .9))
    mats.new('mn_floor', floor)
    def frosted(c0, c1):
        """Enamel plate of the square on a winter night: worn gloss, hoar frost that creeps in from the edges."""
        def f(t):
            p = t.P(); r, h = mats.wear(t, p, .24, 1.); n = t.noise(p, 2.4, 5, .62); fi = t.noise(p, 38., 5, .72); m = ((n - .5) * 1.5 + (1 - t.ao(.10).step(.35, 1.)) * .55 + (fi - .5) * .9).step(.24, .80) * .58; c = t.mix(n.step(.3, .7), c1, c0); return mats.pbr(t, Base_Color=t.mix(m, c, (.60, .67, .82)), Metallic=(1 - m) * .55, Roughness=(r + .10 + m * .3).clip(), Coat_Weight=(1 - m) * .5, Coat_Roughness=.20, Normal=t.bump(m * .6 + fi * .3 + h * .3, .003, .7))
        return f
    for k, a, b in (('navy', (.022, .060, .30), (.006, .016, .085)), ('ruby', (.52, .012, .018), (.20, .0, .008)), ('teal', (.010, .22, .27), (.0, .05, .08)), ('ivory', (.62, .50, .32), (.40, .30, .18)), ('emerald', (.012, .32, .12), (.0, .08, .03))): mats.new('mn_f' + k, frosted(a, b))
    def glassy(cols, ku, kv, e):
        """Leaded glass with light behind it: diamonds in several colours between dark lead lines."""
        def f(t):
            x, y, z = t.xyz(t.obj()); u, v = (x + y) * ku, z * kv; a, b = u + v, u - v; wn = t.n('TexWhiteNoise', noise_dimensions='3D'); t.links.new(t.vec(a.floor(), b.floor(), 0.).k, wn.inputs['Vector']); r = mats.S(t.nt, wn.outputs['Value']); c = cols[0]
            for i, q in enumerate(cols[1:]): c = t.mix((r > .88) if i == len(cols) - 2 else (r > (.36 + .17 * i)), c, q)
            line = ((a.frac() - .5).abs() < .455) * ((b.frac() - .5).abs() < .455); n = t.noise(t.obj(), 5., 2).step(.25, .75); return mats.pbr(t, Base_Color=(.02, .015, .012), Roughness=.12, Emission_Color=c, Emission_Strength=line * (n * .8 + .45) * (r * .5 + .75) * e, Normal=t.bump(line, .004, .6))
        return f
    def engraved(t):
        p = t.P(); r, h = mats.wear(t, p, .20, 1.); x, y, z = t.xyz(t.obj()); u = x + y; e = ((u * 52. + (z * 21.).sin() * 2.2).sin() * (z * 52. + (u * 21.).sin() * 2.2).sin()).step(-.25, .25); c = t.mix(e, (.40, .19, .05), (1., .64, .25)); c = t.mix(t.ao(.05).step(.2, .9), (.12, .05, .015), c); return mats.pbr(t, Base_Color=c, Metallic=1., Roughness=r + (1 - e) * .2, Normal=t.bump(e + h * .3, .004, .8))
    mats.new('mn_stained', glassy(((1., .50, .13), (1., .30, .05), (.95, .035, .03), (.05, .55, .22), (.08, .25, .95)), 9., 6., 2.7)); mats.new('mn_win', glassy(((1., .43, .10), (1., .30, .05), (1., .54, .17)), 17., 11., 1.45)); mats.new('mn_engraved', engraved)
    mats.new('mn_lamp', lamp); mats.new('mn_dial', dial); mats.new('mn_spark', mats.light((1., .50, .12), 60., .6)); mats.new('mn_rail', mats.light((1., .44, .10), 3.2)); mats.new('mn_sack', mats.soft((.050, .012, .135), .9, 0, .12)); mats.new('mn_pit', mats.soft((.006, .008, .014), .7))
# ------------------------------------------------------------------ close-up kit: sculpted shells, chased metal, leather, bells, flames, swarms
class GeoU(Geo):
    """Geo that also carries texture coordinates for the chased parts."""
    def __init__(s): super().__init__(); s.uv = []
    def add(s, g, mat, M=None, flat=False, uv=None): super().add(g, mat, M, flat); s.uv.append(np.zeros((len(g[0]), 2)) if uv is None else np.asarray(uv, float)); return s
    def mesh(s, name='m', angle=38):
        m = super().mesh(name, angle); u = np.vstack(s.uv); i = np.empty(len(m.loops), np.int32); m.loops.foreach_get('vertex_index', i); m.uv_layers.new(name='UVMap').data.foreach_set('uv', u[i].astype(np.float32).ravel()); return m
def chase_map(N=1024):
    """Height of a chased pattern, drawn by code and tileable: raised scrolls with leaves on a ground of small punch marks."""
    im = D.images.get('chase')
    if im: return im
    H = np.zeros((N, N), np.float32); rng = np.random.default_rng(4)
    def stamp(x, y, r, h):
        R = int(r * N) + 2; cx, cy = x * N, y * N; ix, iy = np.arange(int(cx) - R, int(cx) + R + 1), np.arange(int(cy) - R, int(cy) + R + 1); d = np.hypot(ix[None] - cx, iy[:, None] - cy) / (r * N); v = h * np.sqrt(np.clip(1 - d * d, 0, 1)); k = np.ix_(iy % N, ix % N); H[k] = np.maximum(H[k], v)
    for i in range(5200): stamp(*rng.random(2), rng.uniform(.0032, .0052), .16)
    def stroke(P, r0, r1, h):
        P = np.array(P); L_ = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]; n = max(int(L_[-1] * N / 2.2), 2)
        for q in np.linspace(0, L_[-1], n): k = q / L_[-1]; stamp(np.interp(q, L_, P[:, 0]), np.interp(q, L_, P[:, 1]), r0 + (r1 - r0) * k, h)
    for cx, cy, R, s, a0 in ((.25, .25, .215, 1, 0.), (.75, .75, .215, 1, pi), (.75, .25, .20, -1, pi / 2), (.25, .75, .20, -1, -pi / 2), (.5, .5, .075, 1, 0), (0., 0., .075, -1, 0), (.5, 0., .07, 1, 2), (0., .5, .07, -1, 2)):
        A = np.linspace(0, TAU * 1.55, 90); rr = R * (1 - A / A[-1]) ** .85 + .014; P = [(cx + r * cos(a0 + s * a), cy + r * sin(a0 + s * a)) for a, r in zip(A, rr)]; stroke(P, .0165 * (R / .2) ** .5, .008, .85); stamp(*P[-1], .022 * (R / .2) ** .5, 1.)
        for j in range(4, 62, 7):      # leaves on the outside of the scroll
            a = a0 + s * A[j]; r = rr[j]; b = a + s * .75; l = .058 * (r / R) ** .6 * (R / .2) ** .7; p = (cx + r * cos(a), cy + r * sin(a)); stroke([p, (p[0] + l * .6 * cos(b), p[1] + l * .6 * sin(b)), (p[0] + l * cos(b + s * .7), p[1] + l * sin(b + s * .7))], .0125 * (R / .2) ** .5, .003, .72)
    im = D.images.new('chase', N, N, alpha=False, float_buffer=True, is_data=True); k = np.fft.fftfreq(N)[:, None] ** 2 + np.fft.fftfreq(N)[None] ** 2; B_ = np.real(np.fft.ifft2(np.fft.fft2(H) * np.exp(-2 * pi ** 2 * 8. ** 2 * k))).astype(np.float32); px = np.ones((N, N, 4), np.float32); px[..., 0] = H; px[..., 1] = np.clip((B_ - H) * 2.2, 0, 1); px[..., 2] = B_; im.pixels.foreach_set(px.ravel()); im.update(); im.pack(); return im
def materials2():
    if D.materials.get('mn_chased'): return
    im = chase_map()
    def hmap(t, k=1.): n = t.n('TexImage'); n.image = im; uv = mats.S(t.nt, t.n('TexCoord').outputs['UV']); t.links.new(t.scale(uv, k).k, n.inputs[0]); q = t.n('SeparateColor'); t.links.new(n.outputs[0], q.inputs[0]); return mats.S(t.nt, q.outputs[0]), mats.S(t.nt, q.outputs[1])
    def chased(hi, lo, dark, k=1.):
        """Fire gilt metal: raised scrolls are worn bright, the punched ground is a little duller, dirt sits only in the creases beside the scrolls."""
        def f(t):
            p = t.P(); r, h = mats.wear(t, p, .20, 1.); e, cv = hmap(t, k); w = t.noise(p, 9., 4, .6); gr = 1 - e.step(.18, .55); c = t.mix(gr * (.62 + (w - .5) * .7), hi, lo); c = t.mix((cv.step(.12, .75) * (.80 + (w - .5) * .5)).clip(), c, dark); c = t.mix(t.ao(.03).step(.15, .85), dark, c)
            return mats.pbr(t, Base_Color=c, Metallic=1., Roughness=(r + gr * .16 + cv * .2).clip(), Normal=t.bump(e + h * .10, .0085, 1.))
        return f
    mats.new('mn_chased', chased((1., .73, .34), (.86, .50, .16), (.13, .055, .015))); mats.new('mn_rose', chased((.93, .46, .22), (.52, .185, .075), (.07, .018, .008), 1.25))
    def champ(t):
        """Champleve: violet enamel sunk into the ground, the gold scrolls stand free and polished."""
        p = t.P(); r, h = mats.wear(t, p, .16, 1.); e, cv = hmap(t, 1.25); g = e.step(.42, .56); x, y, z = t.xyz(t.obj()); ray = (y * 420. + (z * 90.).sin() * 2.).sin() * .5 + .5; n = t.noise(p, 6., 3); en = t.mix((ray * .45 + n * .55).step(.15, .85), (.016, .008, .085), (.135, .070, .52)); en = t.mix(cv.step(.25, .9) * .6, en, (.006, .003, .03)); c = t.mix(g, en, (1., .72, .33))
        return mats.pbr(t, Base_Color=c, Metallic=.95, Roughness=t.mix(g, .30, r) if False else (r * .9 + (1 - g) * .10).clip(), Normal=t.bump(e * .9 + ray * (1 - g) * .10 + h * .06, .0060, 1.), Coat_Weight=(1 - g) * 1., Coat_IOR=1.5, Coat_Roughness=.05)
    mats.new('mn_champ', champ)
    def guil(t):
        p = t.P(); r, h = mats.wear(t, p, .05, 1.); x, y, z = t.xyz(t.obj()); a = (y * 520. + (z * 260.).sin() * 1.6).sin(); b = (z * 520. + (y * 260.).sin() * 1.6).sin(); w = (a * b) * .5 + .5; c = t.mix(w.step(.1, .9), (.008, .006, .075), (.075, .050, .36)); return mats.pbr(t, Base_Color=c, Metallic=.95, Roughness=.28, Normal=t.bump(w, .0011, .8), Coat_Weight=1., Coat_IOR=1.52, Coat_Roughness=r)
    mats.new('mn_guil', guil)
    def brushed(col, col2, k, rough=.27):
        """Satin brushed metal: the lines are finer than the eye can count, so they show in the shine and not as stripes of colour."""
        def f(t):
            p = t.P(); r, h = mats.wear(t, p, rough, 1.); g = t.noise(t.scale(p, tuple(q * 4.2 for q in k)), 1., 3, .75); w = t.noise(p, 11., 4, .6); c = t.mix((w * .75 + g * .25).step(.3, .7), col2, col); c = t.mix(t.ao(.030).step(.2, .9), tuple(q * .20 for q in col2), c); return mats.pbr(t, Base_Color=c, Metallic=1., Roughness=(r + (g - .5) * .30 + (w - .5) * .12).clip(), Normal=t.bump(g + h * .5, .00034, .8))
        return f
    mats.new('mn_brushz', brushed((.95, .66, .29), (.74, .46, .17), (260., 260., 5.))); mats.new('mn_brushy', brushed((.97, .67, .29), (.78, .48, .17), (260., 5., 260.))); mats.new('mn_copperz', brushed((.56, .25, .10), (.33, .13, .05), (260., 260., 5.), .22)); mats.new('mn_steelz', brushed((.62, .65, .70), (.44, .47, .53), (260., 260., 5.), .22))
    def legz(t):
        """Leg plates: engraved leaf work rubbed with dark wax, polished where hands and joints wear it, bright near the pivots."""
        p = t.P(); r, h = mats.wear(t, p, .19, 1.); x, y, z = t.xyz(t.obj()); w = t.noise(p, 10., 4, .6); e = ((y * 250. + (z * 105.).sin() * 2.3).sin() * (z * 235. + (y * 130.).sin() * 2.4).sin()); g = e.step(-.16, .02); rim = 1 - e.abs().step(.05, .20); c = t.mix(g * .85 + w * .15, (.66, .39, .135), (.95, .64, .26)); c = t.mix(rim * .42, c, (.16, .072, .020)); c = t.mix(t.ao(.030).step(.2, .9), (.07, .030, .010), c); return mats.pbr(t, Base_Color=c, Metallic=1., Roughness=(r + (1 - g) * .14 + (w - .5) * .12).clip(), Normal=t.bump(g + h * .2, .0008, .8))
    mats.new('mn_legz', legz)
    def leather(t):
        p = t.P(); v = t.voro(p, 240., 'DISTANCE_TO_EDGE').step(0., .14); n = t.noise(p, 26., 5, .65); w = t.noise(p, 7., 3); c = t.mix(n.step(.3, .75), (.030, .007, .006), (.095, .018, .012)); c = t.mix(w.step(.60, .80) * .45, c, (.22, .07, .035)); c = t.mix(t.ao(.02).step(.2, .9), (.012, .004, .003), c); return mats.pbr(t, Base_Color=c, Roughness=.42 + n * .22, Coat_Weight=.25, Coat_Roughness=.3, Normal=t.bump(v * .5 + n * .8, .0022, .8))
    mats.new('mn_leather', leather); mats.new('mn_thread', mats.soft((.80, .62, .36), .7))
    def bell(t): p = t.P(); r, h = mats.wear(t, p, .20, 1.); n = t.noise(p, 12., 5, .65); c = t.mix(n.step(.35, .7), (.62, .37, .12), (1., .70, .28)); c = t.mix(t.ao(.02).step(.25, .9), (.035, .018, .006), c); return mats.pbr(t, Base_Color=c, Metallic=1., Roughness=(r + n * .18).clip(), Normal=t.bump(n * .5 + h * .4, .0012, .8))
    mats.new('mn_bell', bell)
    def antler(t): p = t.P(); n = t.noise(t.scale(p, (1., 1., .25)), 60., 4, .65); w = t.noise(p, 14., 4, .6); r, h = mats.wear(t, p, .26, 1.); e = (n * .5 + w * .6); c = t.mix(e.step(.38, .66), (.12, .048, .016), (1., .66, .28)); return mats.pbr(t, Base_Color=c, Metallic=1., Roughness=(r + (1 - e) * .25).clip(), Normal=t.bump(n + w * .4, .003, .9))
    mats.new('mn_antler', antler)
    def eye(t): x, y, z = t.xyz(t.obj()); return mats.pbr(t, Base_Color=(.30, .085, .012), Roughness=.05, Coat_Weight=1., Coat_Roughness=.0, Emission_Color=(1., .32, .05), Emission_Strength=.28, Specular_IOR_Level=.8)
    mats.new('mn_eye', eye)
    def rubyc(t):
        """Basse-taille: clear ruby enamel over the chased gold. Thin over the raised scrolls and bright there, deep in the ground."""
        p = t.P(); r, h = mats.wear(t, p, .02, 1.); e, cv = hmap(t, 1.9); x, y, z = t.xyz(t.obj()); ray = ((y * 150. + (z * 60.).sin() * 1.5).sin() * .5 + .5); n = t.noise(p, 5., 3); c = t.mix((e * .8 + ray * .16 + n * .12).step(.12, .92), (.095, .0, .006), (.95, .030, .022)); c = t.mix(cv.step(.2, .9) * .6, c, (.05, .0, .003)); c = t.mix(e.step(.60, .74), c, (1., .70, .30)); c = t.mix(t.ao(.05).step(.15, .8), (.035, 0., .002), c); b = t.voro(p, 85.); bub = (1 - b.step(.0, .07)) * .4
        return mats.pbr(t, Base_Color=c, Metallic=.9, Roughness=.27, Normal=t.bump(e * .8 + ray * .25, .006, .9), Coat_Weight=.55, Coat_IOR=1.50, Coat_Roughness=(r * .8 + .02).clip(), Coat_Normal=t.bump(h + bub * .5, .0012, .5))
    mats.new('mn_rubyc', rubyc)
    def flame(t):
        x, y, z = t.xyz(t.obj()); f = 1 - t.facing(.35); c = t.mix(z.step(.02, .26), (.05, .16, 1.), (1., .46, .10)); c = t.mix(z.step(.16, .42) * (1 - z.step(.55, .98)) * f.step(.25, .8), c, (1., .74, .36)); c = t.mix(z.step(.62, 1.), c, (1., .24, .03)); e = t.n('Emission'); t.put(e, Color=c, Strength=(z.step(0., .35) * 9. + 1.6) * (f.step(.1, .8) * .8 + .2) * (1 - z.step(.75, 1.05) * .75)); tr = t.n('BsdfTransparent'); m = t.n('MixShader'); t.links.new((f.step(.04, .55) * (z.step(-.02, .22) * .75 + .25)).k, m.inputs[0]); t.links.new(tr.outputs[0], m.inputs[1]); t.links.new(e.outputs[0], m.inputs[2]); return m
    mats.new('mn_flame', flame); mats.new('mn_dust', lambda t: mats.pbr(t, Base_Color=(.90, .94, 1.), Roughness=.45, Subsurface_Weight=.3, Subsurface_Radius=(.02, .03, .05), Emission_Color=(.7, .82, 1.), Emission_Strength=.03))
def flamemesh():
    m = D.meshes.get('Flame')
    if m: return m
    P = [(0, 0), (.055, .012), (.105, .06), (.142, .14), (.155, .23), (.145, .34), (.115, .47), (.078, .61), (.044, .75), (.018, .88), (0, 1.0)]; return Geo().add(lathe(P, 20), 'mn_flame').mesh('Flame', 180)
def flicker(o, M, s, f0, f1, seed=0, on=None):
    """A flame at M with height s that breathes and leans a little. on(f) scales it, for lighting up."""
    n = lambda f, k: noise.noise(V((f * .23, seed * 3.7, k))); anim(o, lambda f: M @ ry(n(f, 0) * .16) @ rx(n(f, 5) * .16) @ sc(max(s * (1 - .10 * n(f, 9)) * (on(f) if on else 1), 1e-4), max(s * (1 - .10 * n(f, 9)) * (on(f) if on else 1), 1e-4), max(s * (1 + .24 * n(f, 2)) * (on(f) if on else 1), 1e-4)), f0, f1)
def plate2(g, pl, M, face='mn_brushz', edge='gold'):
    """A flat plate whose broad faces are brushed and whose chamfers are polished, as on a real movement."""
    v, f = pl; k = [abs(np.cross(v[q[1]] - v[q[0]], v[q[2]] - v[q[0]])[2]) > .98 * np.linalg.norm(np.cross(v[q[1]] - v[q[0]], v[q[2]] - v[q[0]])) + 1e-12 for q in f]
    for m, w in ((face, True), (edge, False)):
        F = [q for q, a in zip(f, k) if a == w]
        if F: u = sorted({i for q in F for i in q}); ix = {a: i for i, a in enumerate(u)}; g.add((v[u], [[ix[i] for i in q] for q in F]), m, M)
class Loft:
    """A body along +Y made of rows (y, centre height, half height, half width) with muscles that bulge to the side. a runs around it: 0 top, pi/2 the right side (+x), pi the belly."""
    def __init__(s, K, mus=(), sq=.94): K = np.array(K, float); s.y = np.linspace(K[0, 0], K[-1, 0], 260); s.t = L.pchip(K[:, 0], K[:, 1:], s.y); s.mus = mus; s.sq = sq
    def p(s, y, a, off=0.):
        c, h, w = (np.interp(y, s.y, s.t[:, j]) for j in range(3)); sa, ca = sin(a), cos(a); x = (w + off) * copysign(abs(sa) ** s.sq, sa); z = c + (h + off) * copysign(abs(ca) ** s.sq, ca)
        for y0, z0, r, m in s.mus: x += copysign(1, sa) * min(abs(sa) * 2.5, 1) * m * exp(-((y - y0) ** 2 + (z - z0) ** 2) / r ** 2)
        return np.array([x, y, z])
    def M(s, y, a, off=0.):
        e = 2e-3; o = s.p(y, a, off); ty = s.p(y + e, a, off) - s.p(y - e, a, off); ta = s.p(y, a + e * 6, off) - s.p(y, a - e * 6, off); n = np.cross(ta, ty); n /= np.linalg.norm(n) + 1e-12; ty /= np.linalg.norm(ty) + 1e-12; x = np.cross(ty, n); return Matrix(((x[0], ty[0], n[0], o[0]), (x[1], ty[1], n[1], o[1]), (x[2], ty[2], n[2], o[2]), (0, 0, 0, 1)))
    def shell(s, g, y0, y1, a0, a1, mat, h=.010, base=0., nu=24, nv=16, r=.011, R=.15, k=2., seam=None):
        """A raised panel with rounded rims between two seams. seam(a) shifts the two y ends so that seams can be curved."""
        full = a1 - a0 > TAU - 1e-6; ed = [0, .0016, .004, .0075]; ln, la = y1 - y0, (a1 - a0) * R; Y = [q for q in ed] + list(np.linspace(r, ln - r, nv)) + [ln - q for q in ed[::-1]]; A = list(np.linspace(0, la, nu * 2)) if full else [q for q in ed] + list(np.linspace(r, la - r, nu)) + [la - q for q in ed[::-1]]; v = []; uv = []
        for y in Y:
            for q in A: d = min(y, ln - y, *(() if full else (q, la - q))); o = h * sqrt(max(1 - (1 - min(d / r, 1)) ** 2, 0)); a = a0 + q / R; yy = y0 + y + (seam(a) if seam else 0); v.append(s.p(yy, a, base + o)); uv.append((yy * k, a * R * k))
        w = len(A); g.add((np.array(v), [[j * w + i, j * w + i + 1, (j + 1) * w + i + 1, (j + 1) * w + i] for j in range(len(Y) - 1) for i in range(w - 1)]), mat, uv=uv)
    def core(s, g, y0, y1, mat, off=0., n=36, m=30):
        Y = np.linspace(y0, y1, m); v = [s.p(y, TAU * i / n, off) for y in Y for i in range(n)]; f = [[j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i] for j in range(m - 1) for i in range(n)] + [list(range(n))[::-1], [(m - 1) * n + i for i in range(n)]]; g.add((np.array(v), f), mat)
def ribbon(P, N, w, th, closed=False):
    """Flat strap along P that lies on a surface with normals N."""
    P, N = np.array(P, float), np.array(N, float); T_ = np.roll(P, -1, 0) - np.roll(P, 1, 0) if closed else np.gradient(P, axis=0); S_ = np.cross(T_, N); S_ /= np.linalg.norm(S_, axis=1)[:, None] + 1e-12; e = min(th * .5, w * .1); C_ = [(-w / 2, 0), (-w / 2, th * .6), (-w / 2 + e, th), (w / 2 - e, th), (w / 2, th * .6), (w / 2, 0)]; m = len(P); v = (P[:, None] + S_[:, None] * np.array([c[0] for c in C_])[None, :, None] + N[:, None] * np.array([c[1] for c in C_])[None, :, None]).reshape(-1, 3)
    f = [[i * 6 + j, i * 6 + (j + 1) % 6, ((i + 1) % m) * 6 + (j + 1) % 6, ((i + 1) % m) * 6 + j] for i in range(m if closed else m - 1) for j in range(6)]; f = [q[::-1] for q in f]; return v, f + ([] if closed else [list(range(6)), [(m - 1) * 6 + j for j in range(6)][::-1]])
def strap(g, lo, path, w=.030, off=.011, closed=False, th=.006, step=.013, mat='mn_leather'):
    """Leather strap on a Loft with two rows of stitches. path = [(y, a), ...]"""
    F = [lo.M(y, a, off) for y, a in path]; P = np.array([list(M.translation) for M in F]); N = np.array([list(M.to_3x3().col[2]) for M in F]); g.add(ribbon(P, N, w, th, closed), mat); Q = np.vstack([P, P[:1]]) if closed else P; NN = np.vstack([N, N[:1]]) if closed else N; d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]
    st = box(.0024, .0075, .0022, .0007)
    for q in np.arange(step / 2, d[-1], step):
        at = lambda z, A: np.array([np.interp(z, d, A[:, j]) for j in range(3)]); p, n = at(q, Q), at(q, NN); n /= np.linalg.norm(n); t_ = at(min(q + .004, d[-1]), Q) - at(max(q - .004, 0), Q); t_ /= np.linalg.norm(t_); s_ = np.cross(t_, n); B = Matrix(((s_[0], t_[0], n[0], 0), (s_[1], t_[1], n[1], 0), (s_[2], t_[2], n[2], 0), (0, 0, 0, 1)))
        for sd in (-1, 1): c = p + n * th + s_ * sd * (w / 2 - .0052); g.add(st, 'mn_thread', loc(*c) @ B)
def buckle(g, M, w=.030):
    """Brass buckle with a tongue, lying on a strap that runs along x of M."""
    a, b = w * .62, w * .55; P = [(a * copysign(abs(cos(q)) ** .5, cos(q)), b * copysign(abs(sin(q)) ** .5, sin(q)), .008) for q in np.linspace(0, TAU, 28, endpoint=False)]; g.add(tube(P, .0036, 8, True), 'mn_bell', M); g.add(tube([(-a, 0, .009), (0, 0, .0125), (a * 1.05, 0, .0115)], [.0026, .0024, .0018], 8), 'steel', M); g.add(tube([(-a, -b, .008), (-a, b, .008)], .0046, 8), 'mn_bell', M)
    for x in (w * 1.0, w * 1.45): g.add(ball(.0026, 8, squash=.5), 'black', M @ loc(x, 0, .0062))
def bellmesh():
    """Sleigh bell: two halves with a rolled seam, a cross slit with round ends, a loop on top. Hangs from z 0."""
    g = Geo(); r = .024; c = -.034; g.add(ball(r, 28, (0, 0, c)), 'mn_bell'); g.add(tube(ring_pts(r * 1.01, 28, c), .0022, 6, True), 'mn_bell'); g.add(tube(ring_pts(r * .72, 24, c + r * .72), .0012, 5, True), 'mn_bell'); g.add(tube([(.007 * cos(a), 0, -.007 + .007 * sin(a)) for a in np.linspace(0, TAU, 14, endpoint=False)], .0024, 6, True), 'mn_bell')
    for k in (0, 1):
        g.add(tube([(r * 1.004 * sin(a) * (1 - k), r * 1.004 * sin(a) * k, c - r * 1.004 * cos(a)) for a in np.linspace(-1.05, 1.05, 13)], .0019, 5), 'black')
        for s in (-1, 1): g.add(ball(.0040, 8), 'black', loc(r * .985 * sin(1.08) * s * (1 - k), r * .985 * sin(1.08) * s * k, c - r * .985 * cos(1.08)))
    return g.mesh('Bell_')
def pin(g, M, r=.013, h=.006, col='steel'): g.add(disc(r * 1.45, h * .5, .001, 20), 'gold', M); g.add(screw(r, h), col, M @ loc(0, 0, h * .45))
def swarm(name, me, P0, V0, T0, LIFE, SIZE, grav=-1.1, drag=1.4, f0=0, f1=None, seed=1):
    """Thousands of small things that leave P0 at second T0 with velocity V0, slow down, sink and shrink. One object, moved by nodes from the time of the scene."""
    rng = np.random.default_rng(seed); n_ = len(P0); p = D.meshes.new(name); p.vertices.add(n_); p.vertices.foreach_set('co', np.asarray(P0, np.float32).ravel()); ax = rng.normal(size=(n_, 3))
    for k, t, A in (('vel', 'FLOAT_VECTOR', V0), ('ax', 'FLOAT_VECTOR', ax), ('t0', 'FLOAT', T0), ('life', 'FLOAT', LIFE), ('size', 'FLOAT', SIZE), ('om', 'FLOAT', rng.uniform(-9, 9, n_))): p.attributes.new(k, t, 'POINT').data.foreach_set('vector' if t == 'FLOAT_VECTOR' else 'value', np.asarray(A, np.float32).ravel())
    src = D.objects.new(name + '_src', me); hid = D.collections.get('sources') or D.collections.new('sources'); hid.objects.link(src); g = D.node_groups.new(name, 'GeometryNodeTree'); g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry'); N = g.nodes.new; K = g.links.new
    def m(op, *a, clamp=False):
        n = N('ShaderNodeMath'); n.operation = op; n.use_clamp = clamp
        for i, x in enumerate(a): setattr(n.inputs[i], 'default_value', x) if isinstance(x, (int, float)) else K(x, n.inputs[i])
        return n.outputs[0]
    def attr(k, t='FLOAT'): n = N('GeometryNodeInputNamedAttribute'); n.data_type = t; n.inputs['Name'].default_value = k; return n.outputs['Attribute']
    i, o = N('NodeGroupInput'), N('NodeGroupOutput'); age = m('SUBTRACT', N('GeometryNodeInputSceneTime').outputs['Seconds'], attr('t0')); t = m('MAXIMUM', age, 0.); life = attr('life'); s = m('MULTIPLY', attr('size'), m('MULTIPLY', m('DIVIDE', age, .05, clamp=True), m('POWER', m('SUBTRACT', 1., m('DIVIDE', t, life, clamp=True)), .5))); s = m('MAXIMUM', s, 1e-5); q = m('DIVIDE', m('SUBTRACT', 1., m('EXPONENT', m('MULTIPLY', t, -drag))), drag)
    vs = N('ShaderNodeVectorMath'); vs.operation = 'SCALE'; K(attr('vel', 'FLOAT_VECTOR'), vs.inputs[0]); K(q, vs.inputs['Scale']); cz = N('ShaderNodeCombineXYZ'); K(m('MULTIPLY', m('MULTIPLY', t, q), grav * .7), cz.inputs[2]); ad = N('ShaderNodeVectorMath'); K(vs.outputs[0], ad.inputs[0]); K(cz.outputs[0], ad.inputs[1]); mp = N('GeometryNodeMeshToPoints'); K(i.outputs[0], mp.inputs['Mesh']); sp = N('GeometryNodeSetPosition'); K(mp.outputs[0], sp.inputs['Geometry']); K(ad.outputs[0], sp.inputs['Offset'])
    rt = N('FunctionNodeAxisAngleToRotation'); K(attr('ax', 'FLOAT_VECTOR'), rt.inputs[0]); K(m('MULTIPLY', t, attr('om')), rt.inputs[1]); ob = N('GeometryNodeObjectInfo'); ob.inputs['Object'].default_value = src; ob.inputs['As Instance'].default_value = True; ip = N('GeometryNodeInstanceOnPoints'); K(sp.outputs[0], ip.inputs['Points']); K(ob.outputs['Geometry'], ip.inputs['Instance']); K(rt.outputs[0], ip.inputs['Rotation']); K(s, ip.inputs['Scale']); K(ip.outputs[0], o.inputs[0]); ob_ = put(name, p); ob_.modifiers.new('swarm', 'NODES').node_group = g
    if f0: show(ob_, int(f0), int(f1) if f1 else None)
    return ob_
def crumb(mat, name, seed=0):
    """Small irregular crumb of snow, 20 faces."""
    r = random.Random(seed); G_ = 1.618; v = np.array([(-1, G_, 0), (1, G_, 0), (-1, -G_, 0), (1, -G_, 0), (0, -1, G_), (0, 1, G_), (0, -1, -G_), (0, 1, -G_), (G_, 0, -1), (G_, 0, 1), (-G_, 0, -1), (-G_, 0, 1)], float) / 1.902; v = v * [[r.uniform(.62, 1.15)] for _ in range(12)] * (1., .85, .70)
    return Geo().add((v, [[0, 11, 5], [0, 5, 1], [0, 1, 7], [0, 7, 10], [0, 10, 11], [1, 5, 9], [5, 11, 4], [11, 10, 2], [10, 7, 6], [7, 1, 8], [3, 9, 4], [3, 4, 2], [3, 2, 6], [3, 6, 8], [3, 8, 9], [4, 9, 5], [2, 4, 11], [6, 2, 10], [8, 6, 7], [9, 8, 1]]), mat).mesh(name)
def flakemesh(mat, name, seed=0, sq=.55): r = random.Random(seed); v = np.array([(1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0), (0, 0, sq), (0, 0, -sq)], float) * [[r.uniform(.6, 1.2)] for _ in range(6)]; return Geo().add((v, [[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4], [1, 0, 5], [2, 1, 5], [3, 2, 5], [0, 3, 5]]), mat, flat=True).mesh(name)
# ------------------------------------------------------------------ the line of the sleigh: ramp and flight as one path
class Way:
    def __init__(s):
        s.R = L.RAMP.len; ds = .05; q = np.arange(0, s.R + L.FLY.len, ds); P = np.array([L.RAMP.at(x) if x < s.R else L.FLY.at(x - s.R) for x in q]); d0 = P[0] - L.RAMP.dir(.3)[None] * np.arange(30, 0, -1)[:, None] * ds * [1, 1, .4]; P = np.vstack([d0, P]); s.q = np.r_[-np.arange(30, 0, -1) * ds, q]
        k = np.exp(-(np.arange(-24, 25) / 9.) ** 2 / 2); k /= k.sum(); G = np.gradient(P, axis=0); G /= np.linalg.norm(G, axis=1)[:, None]; G = np.stack([np.convolve(np.pad(G[:, j], 24, 'edge'), k, 'valid') for j in range(3)], 1); G /= np.linalg.norm(G, axis=1)[:, None]; u = np.array([0, 0, 1.]); U = []
        for g, x in zip(G, s.q):
            if x < s.R - 1: u = np.array([0, 0, 1.])
            u = u - g * (g @ u); u /= np.linalg.norm(u); U.append(u)
        s.P, s.G, s.U = P, G, np.array(U)
    def lean(s):
        """Up vectors for the whole way: level on the ramp, in the air the sleigh banks into the turn like a heavy sledge and keeps its last heading when the path goes straight up, so it is never upside down."""
        fr = np.arange(840, L.SWAP); qs = np.array([sq(f) for f in fr]) + np.arange(len(fr)) * 1e-6; Pf = np.array([s.at(q) for q in qs]); k = np.exp(-(np.arange(-9, 10) / 3.2) ** 2 / 2); k /= k.sum(); sm = lambda X: np.stack([np.convolve(np.pad(X[:, j], 9, 'edge'), k, 'valid') for j in range(3)], 1); vv = np.gradient(sm(Pf), axis=0) * FPS; ac = np.gradient(sm(vv), axis=0) * FPS
        g = vv / (np.linalg.norm(vv, axis=1)[:, None] + 1e-9); r = np.cross(g, (0, 0, 1.)); n = np.linalg.norm(r, axis=1); r /= n[:, None] + 1e-9; lat = (ac * r).sum(1) * np.clip(n * 1.6 - .3, 0, 1); lat[qs < s.R] = 0; ref = np.percentile(abs(lat[(qs > s.R) & (fr < 940)]), 80) + 1e-6; b = np.radians(33.) * np.tanh(lat / ref); b = np.convolve(np.pad(b, 9, 'edge'), k, 'valid'); u = None; U = []; bq = np.interp(s.q, qs, b)
        for g_, q, be in zip(s.G, s.q, bq):
            h = np.array([0, 0, 1.]) - g_ * g_[2]; n = np.linalg.norm(h); w = 1. if u is None else float(np.clip((n - .22) / .4, 0, 1)); w = w * w * (3 - 2 * w)
            if u is None: u = h / n
            u = u - g_ * (g_ @ u); u /= np.linalg.norm(u); u = u * (1 - .25 * w) + h / max(n, 1e-6) * .25 * w if w < 1 and q > s.R else h / max(n, 1e-6); u /= np.linalg.norm(u); x = np.cross(g_, u); e = float(np.clip((q - s.R + .3) / 3., 0, 1)); U.append(u * cos(be * e) + x * sin(be * e))
        s.U = np.array(U)
    def _i(s, A, q): return np.array([np.interp(q, s.q, A[:, j]) for j in range(3)])
    def at(s, q): return s._i(s.P, q)
    def M(s, q, roll=0.): return loc(*s.at(q)) @ D_look(V(s._i(s.G, q)), V(s._i(s.U, q))) @ ry(roll)
F_OUT = [940]
def last_seen():
    """The frame when the team has left the picture for good."""
    A = L.camera(); out = 0
    for f in range(int(T['takeoff'] * FPS), L.SWAP):
        e, g = A[f, :3], A[f, 3:6]; z = (g - e) / np.linalg.norm(g - e); x = np.cross(z, (0, 0, 1.)); x /= np.linalg.norm(x) + 1e-9; y = np.cross(x, z)
        for a in (-1., 0., 1.8, 3.8):
            d = W.at(sq(f) + a) - e; w = d @ z; k = A[f, 6] / 18.
            if w > .1 and abs(d @ x / w * k) < 1.25 and abs(d @ y / w * k * 16 / 9) < 1.3 and w < 120: out = f
    return out + 3
_SQ = []
def sq(f):
    """Arc length of the sleigh at frame f. It is read from layout.sleigh, so a change of path or speed there needs no change here."""
    if not _SQ:
        i = int(np.argmin(abs(W.q))); out = []
        for h in np.arange(800, L.SWAP + .5, .5): p = L.sleigh(h)[0]; j = i + int(np.argmin(np.linalg.norm(W.P[i:i + 160] - p, axis=1))); a, b = W.P[max(j - 1, 0)], W.P[min(j + 1, len(W.P) - 1)]; d = b - a; u = cl(float((p - a) @ d / (d @ d + 1e-12))); out.append(W.q[max(j - 1, 0)] + (W.q[min(j + 1, len(W.q) - 1)] - W.q[max(j - 1, 0)]) * u); i = max(j - 1, i)
        _SQ.append(np.array(out))
    return max(float(np.interp(f, np.arange(800, L.SWAP + .5, .5), _SQ[0])), 0.) if f > T['launch'] * FPS else 0.
Q0, Q1 = -1.05, 4.05      # the lift under sleigh and team covers this stretch of the ramp line
HALF = .45                # half width of ramp and lift
def slot_dist(x, y):
    a, b = np.array(W.at(Q0)[:2]), np.array(W.at(Q1)[:2]); p = np.array([x, y]); k = cl((p - a) @ (b - a) / ((b - a) @ (b - a))); return np.linalg.norm(p - a - (b - a) * k)
def ramp_dist(x, y): return min(np.linalg.norm(np.array([x, y]) - W.at(q)[:2]) for q in np.arange(Q0, L.RAMP.len, .3))
# ------------------------------------------------------------------ the square
def ringgear(r, teeth, r0, h, b=.008):
    d = TAU * r / teeth * .36; P = []
    for i in range(teeth):
        for u, q in ((-.27, -1), (-.17, .45), (-.09, 1), (.09, 1), (.17, .45), (.27, -1)): a = TAU * (i + u) / teeth; P.append(((r + d * q) * cos(a), (r + d * q) * sin(a)))
    return plate([P, circ(r0, 160)], h, b)
def capsule(hw, q0, q1, n=9):
    a, b = W.at(q0)[:2], W.at(q1)[:2]; an = atan2(b[1] - a[1], b[0] - a[0]); return [(a[0] + hw * cos(an + x), a[1] + hw * sin(an + x)) for x in np.linspace(pi / 2, 3 * pi / 2, n)] + [(b[0] + hw * cos(an + x), b[1] + hw * sin(an + x)) for x in np.linspace(-pi / 2, pi / 2, n)]
def square():
    slot = capsule(HALF + .03, Q0, Q1); A_OCT = 1.5; pit = octa(A_OCT + .01, A_OCT + .01); g = Geo()
    g.add(plate([circ(4.52, 160), pit, slot], .035, .004), 'mn_floor'); g.add(plate([circ(4.56, 160), circ(4.40, 160)], .062, .008), 'gold'); g.add(plate([octa(1.60, 1.60), pit], ZF, .008), 'gold'); g.add(plate([capsule(HALF + .09, Q0, Q1), slot], ZF + .004, .006), 'gold'); g.add(plate([circ(1.56, 48)], .012), 'mn_pit'); g.add(plate([capsule(HALF + .05, Q0, Q1)], .012), 'mn_pit'); g.add(plate([circ(5.03, 128), circ(4.5, 128)], .012), 'iron')
    def tile(P, m, rim='brass', h=ZF):
        c = np.mean(np.array(P), 0)
        if min(slot_dist(*q) for q in P + [tuple(c)]) < HALF + .12: return
        g.add(plate([P], h - .012, .005), rim); g.add(plate([inset(P, .028)], h, .005), 'mn_f' + m)
    pol = lambda r, a: (r * cos(a), r * sin(a))
    for i in range(16):      # a star with sixteen rays, smaller kites between them, and a band of trapezoids
        a = TAU * (i + .5) / 16; s = TAU / 16; tile([pol(1.70, a), pol(2.72, a + s * .36), pol(4.02, a), pol(2.72, a - s * .36)], 'navy' if i % 2 else 'ruby'); b = a + s / 2; tile([pol(2.95, b), pol(3.72, b + s * .34), pol(4.02, b + s * .22), pol(4.02, b - s * .22), pol(3.72, b - s * .34)], 'teal'); tile([pol(1.70, b - s * .16), pol(1.70, b + s * .16), pol(2.70, b)], 'ivory')
    for i in range(48):
        a = TAU * i / 48; w = TAU / 48 * .40; tile([pol(4.09, a - w), pol(4.36, a - w), pol(4.36, a + w), pol(4.09, a + w)], 'navy' if i % 4 else 'emerald', 'gold')
        if min(slot_dist(*pol(4.48, a)), 9) > .7: g.add(ball(.026, 10), 'gold', loc(*pol(4.48, a), .066))
    g.make('Square')
    g = Geo(); g.add(ringgear(4.94, 132, 4.60, .05), 'brass')
    for i in range(66): a = TAU * i / 66; g.add(disc(.045, .012, .004, 12), ['gemruby', 'gold', 'gememerald'][i % 3] if i % 2 else 'gold', loc(4.74 * cos(a), 4.74 * sin(a), .048))
    spin(g.make('RingGear'), loc(0, 0, .004), 1 / 66., f0=t2f(29), f1=NF); r = 4.94 * 14 / 132; pm = Geo().add(gear(r, 14, .06, 5), 'gold').add(screw(.07, .04), 'bluesteel', loc(0, 0, .06)).mesh('pinion'); p2 = Geo().add(gear(.30, 16, .05, 4), 'copper').add(screw(.05, .03), 'steel', loc(0, 0, .05)).mesh('pinion2')
    for a in (28, 158, 205, 236, 306, 338): a = rad(a); spin(put('Pinion', pm), loc((4.94 + r) * cos(a), (4.94 + r) * sin(a), .012) @ rz(a + TAU / 28), -132 / 14 / 66., f0=t2f(29), f1=NF); spin(put('Pinion2', p2), loc((4.94 + r) * cos(a), (4.94 + r) * sin(a), .075), -132 / 14 / 66., f0=t2f(29), f1=NF)
    # the lid: eight petals that turn over on hinges and lie on the square as a star
    for k in range(8):
        h, r0 = A_OCT, .45; w = tan(pi / 8); P = [(-h * w + .008, 0), (h * w - .008, 0), (r0 * w - .004, h - r0), (-r0 * w + .004, h - r0)]; g = Geo(); g.add(plate([P], .045, .008), 'gold', loc(0, 0, -.045)); Q = inset(P, .04)
        for z, m in ((-.004, 'ruby' if k % 2 else 'navy'), (-.049, 'navy' if k % 2 else 'ruby')): g.add(plate([Q], .008, .003), m, loc(0, 0, z)); c = .42; [g.add(ball(q, 12, squash=.6), gm, loc(0, y, z + (.01 if z > -.01 else -.002))) for y, q, gm in ((.22, .05, 'gemice'), (.45, .07, 'gemruby' if not k % 2 else 'gememerald'), (.70, .045, 'gemice'), (.88, .03, 'gold'))]
        for z in (.004, -.049):
            for s in (-1, 1): g.add(tube([(s * .10 + s * x * .30, .16 + y, z) for x, y, _ in spiral(.8, .9, 16)], .007, 5), 'gold')
        for x in (-.4, 0, .4): g.add(tube([(x - .07, 0, 0), (x + .07, 0, 0)], .016, 8), 'steel')
        a = TAU * k / 8; B = rz(a - pi / 2) @ loc(0, h, ZF) @ rz(pi); t0 = T['tower0'] + .03 * ((k * 3) % 8); anim(g.make('Petal'), lambda f, B=B, t0=t0: B @ rx(-pi * lock(f / FPS, t0, t0 + .36)), t2f(31), t2f(31.9))
    # trap doors over the lift
    a, b = W.at(Q0), W.at(Q1); mid = (a + b) / 2; an = atan2(b[1] - a[1], b[0] - a[0]); ln = hypot(*(b - a)[:2])
    for s in (-1, 1):
        g = Geo(); P = [(-ln / 2, 0)] + [(-ln / 2 - HALF * sin(x), HALF * (1 - cos(x)) * 0 + HALF * cos(x)) for x in np.linspace(pi / 2, 0, 7)] + [(ln / 2 + HALF * sin(x), HALF * cos(x)) for x in np.linspace(0, pi / 2, 7)]; g.add(plate([P], .03, .005), 'brass')
        for i in range(9): x = -ln / 2 + ln * (i + .5) / 9; g.add(plate([rect(ln / 9 * .82, HALF * .72, x, HALF * .46)], .036, .004), 'ruby_w' if i % 2 else 'navy_w'); g.add(screw(.02, .012), 'gold', loc(x + ln / 18, .06, .03))
        o = g.make('TrapDoor'); B = loc(mid[0], mid[1], .018) @ rz(an) @ (sc(1, 1, 1) if s > 0 else rz(pi)); anim(o, lambda f, B=B: B @ loc(0, .50 * ease(f / FPS, 33.55, 33.85), -.004 * ease(f / FPS, 33.5, 33.6)), t2f(33.4), t2f(34))
    # lamp posts, firs in tubs
    g = Geo(); g.add(lathe([(0, 0), (.13, 0), (.14, .03), (.12, .06), (.07, .08), (.055, .14), (.075, .17), (.035, .22), (.024, .5), (.036, .53), (.036, .56), (.022, .60), (.020, .98), (.045, 1.0), (.03, 1.04), (.018, 1.06), (.018, 1.10), (.07, 1.12), (.085, 1.14), (.085, 1.155), (0, 1.155)], 20), 'gold')
    for k in range(6): a = TAU * k / 6; g.add(tube([(.075 * cos(a), .075 * sin(a), 1.15), (.095 * cos(a), .095 * sin(a), 1.36)], .007, 5), 'gold'); g.add(tube([(.03 * cos(a), .03 * sin(a), .98 - .0), (.11 * cos(a), .11 * sin(a), .94), (.13 * cos(a), .13 * sin(a), 1.0), (.10 * cos(a), .10 * sin(a), 1.03)], .006, 5), 'brass')
    g.add(lathe([(.028, 1.155), (.030, 1.17), (.016, 1.18), (.012, 1.20), (0, 1.20)], 14), 'gold'); g.add(tube([(0, 0, 1.19), (0, 0, 1.215)], .004, 5), 'black'); g.add(lathe([(.115, 1.355), (.12, 1.37), (.05, 1.45), (.02, 1.47), (.03, 1.50), (0, 1.54)], 18), 'emerald'); g.add(heap(.105, .05, 3), 'snow', loc(0, 0, 1.385)); lm = g.mesh('LampPost'); posts = []
    for a in (-128, -52, -161, -20, 8, 78, 176, 146):
        x, y = 4.25 * cos(rad(a)), 4.25 * sin(rad(a))
        if ramp_dist(x, y) > .85: put('LampPost', lm, loc(x, y, ZF)); flicker(put('PostFlame', flamemesh()), loc(x, y, ZF + 1.198), .145, t2f(30.5), t2f(39), len(posts)); posts.append((x, y))
    g = Geo(); g.add(lathe([(0, 0), (.15, 0), (.17, .02), (.17, .05), (.155, .07), (.19, .24), (.21, .26), (.21, .29), (.17, .29), (.16, .25), (0, .25)], 24), 'gold'); g.add(lathe([(.162, .075), (.183, .20)], 24), 'ruby'); g.add(heap(.17, .05, 1), 'snow', loc(0, 0, .25)); g.add(tube([(0, 0, .2), (0, 0, 1.0)], .025, 6), 'brassdark')
    for j in range(7):
        z, r, n = .42 + j * .105, .30 * (1 - j / 7.4), 13; v = [(0, 0, z + .20)]
        for i in range(2 * n): a = TAU * (i + j * .5) / (2 * n); q = r * (1. if i % 2 else .62); v.append((q * cos(a), q * sin(a), z - (.05 if i % 2 else 0)))
        g.add((np.array(v), [[0, 1 + i, 1 + (i + 1) % (2 * n)] for i in range(2 * n)] + [[1 + i for i in range(2 * n)][::-1]]), 'emerald')
        for i in range(1, 2 * n, 2):
            p = v[1 + i]
            if (i // 2 + j) % 3 == 0: g.add(ball(.017, 8), ['gold', 'gemruby', 'warm2'][(i + j) % 3], loc(p[0], p[1], p[2] - .012))
            elif (i // 2 + j) % 3 == 1: g.add(ball(.032, 8, squash=.45), 'snow', loc(p[0] * .85, p[1] * .85, p[2] + .035))
    g.add(ball(.03, 10), 'gold', loc(0, 0, 1.27)); fm = g.mesh('TubFir')
    for i, a in enumerate((-146, -34, -176, -6, 166, 20, 92, 62)):
        x, y = 3.86 * cos(rad(a)), 3.86 * sin(rad(a))
        if ramp_dist(x, y) > .75: put('TubFir', fm, loc(x, y, ZF) @ rz(a) @ sc(.86 + .1 * (i % 3)))
def drifts():
    rng = random.Random(8); ms = [Geo().add(heap(1., .55, i * 3 + 1, 30), 'snow').mesh(f'Drift{i}') for i in range(4)]; out = []
    for i in range(420):
        a = rng.random() * TAU; r = rng.choice((rng.uniform(4.12, 4.40), rng.uniform(1.75, 4.3))); x, y = r * cos(a), r * sin(a); s = rng.uniform(.04, .13) * (1.5 if r > 4.1 else .8)
        if (abs(x) < .75 and y < 0) or slot_dist(x, y) < HALF + .30 or ramp_dist(x, y) < .8 or (abs(y) < 1. and r < 2.7) or (abs(x) < 1. and r < 2.7) or r < 2.62: continue
        out.append(loc(x, y, ZF - .012) @ rz(a + pi / 2 + rng.gauss(0, .3)) @ sc(s * rng.uniform(1.1, 2.0), s, s * rng.uniform(.8, 1.5)))
    for o in D.collections['midnight'].objects:
        if o.name.startswith(('LampPost', 'TubFir')): p = o.matrix_local.translation; out.append(loc(p.x, p.y, ZF - .01) @ rz(rng.random() * 6) @ sc(.30, .25, .15))
    scatter('Drift', ms, out)
# ------------------------------------------------------------------ the tower. A chain of empties, every sleeve hangs on the one before.
H_PL, Z_SH, Z_CL, DIAL = 1.35, .70, 2.65, 1.25
def stagez():
    k = lambda t, a, b: lock(t, T['tower0'] + a, T['tower0'] + b, n=.03)
    return dict(plinth=lambda t: -1.42 * (1 - k(t, .14, .62)), shaft=lambda t: -1.08 + 1.78 * k(t, .46, 1.0), clock=lambda t: -.05 + 2.0 * k(t, .74, 1.28), belfry=lambda t: 1.05 + 1.35 * k(t, 1.05, 1.5), spB=lambda t: .50 * k(t, 1.35, 1.68), spC=lambda t: .47 * k(t, 1.52, 1.85))
LOCKED = dict(plinth=(.56, .10), shaft=(.93, .16), clock=(1.20, .30), belfry=(1.44, .22), spB=(1.63, .25), spC=(1.80, .3))
def quake(t, n):
    a, amp = LOCKED[n]; d = t - T['tower0'] - a; q = rad(amp) * exp(-8.5 * d) * sin(TAU * 5.5 * d) if d > 0 else 0; return rx(q) @ ry(q * .7)
def tower():
    Z = stagez(); E = {}; par = None; f0, f1 = t2f(31), t2f(33.2)
    for n, base in (('plinth', 0), ('shaft', 0), ('clock', 0), ('belfry', 0), ('spB', 1.0), ('spC', 0)):
        e = put('Stage_' + n, None, None, par); e.empty_display_size = .1; anim(e, lambda f, n=n, b=base: loc(0, 0, b + Z[n](f / FPS)) @ quake(f / FPS, n), f0, f1 + 8); E[n] = par = e
    plinth(E['plinth']); shaft(E['shaft']); clockstage(E['clock']); belfry(E['belfry']); spire(E['belfry'], E['spB'], E['spC']); clamps(E); return E
def plinth(par):
    g = Geo(); g.add(loft8([(1.20, 1.44, 0), (1.235, 1.475, .02), (1.235, 1.475, .10), (1.21, 1.45, .13), (1.21, 1.45, .30), (1.23, 1.47, .32), (1.23, 1.47, .36), (1.21, 1.45, .385), (1.12, 1.36, .385)]), 'gold'); g.add(loft8([(1.12, 1.38, .30), (1.205, 1.445, .30)]), 'brassdark')
    g.add(loft8([(1.11, 1.36, 1.20), (1.205, 1.45, 1.20), (1.215, 1.46, 1.23), (1.235, 1.475, 1.24), (1.235, 1.475, 1.29), (1.21, 1.45, 1.31), (1.19, 1.43, 1.345), (1.11, 1.36, 1.345), (1.11, 1.36, 1.20)]), 'gold'); g.add(loft8([(1.11, 1.36, .35), (1.11, 1.36, 1.22)]), 'brassdark'); c = 1.46 * R2 - 1.21
    D_ = arch(.56, .385, .78); wall = plate([rect(2 * c - .01, .84, 0, .80), D_], .075, .006)
    for M in S4:
        g.add(wall, 'navy', M @ loc(0, -1.12, 0) @ UP)
        for r_, w_, m in ((.0, .05, 'gold'), (.055, .022, 'ruby')): A_ = arch(.56 + 2 * r_ + 2 * w_, .385, .78 + r_ + w_); g.add(plate([A_, arch(.56 + 2 * r_, .37, .78 + r_ + .015)], .055 - r_ * .3, .008), m, M @ loc(0, -1.185, 0) @ UP)
        g.add(ball(.045, 14, squash=.7), 'gemruby', M @ loc(0, -1.235, 1.19) @ rx(rad(90)))
        for s in (-1, 1):      # paired columns and a small lit window on either side of the door
            for x in (.40, .81): g.add(lathe([(.045, 0), (.05, .03), (.036, .05), (.028, .07), (.026, .68), (.034, .70), (.03, .72), (.05, .77), (.05, .80), (0, .80)], 14), 'gold', M @ loc(s * x, -1.205, .39))
            P = arch(.24, .50, .56, True, s * .605); g.add(plate([inset(P, -.03), P], .04, .006), 'gold', M @ loc(0, -1.19, 0) @ UP); g.add(plate([inset(P, -.01)], .012, .002), 'mn_win', M @ loc(0, -1.19, 0) @ UP); g.add(tube([(s * .605, -1.215, .5), (s * .605, -1.215, 1.03)], .008, 6), 'gold', M)
            for z in (.62, .76, .90): g.add(tube([(s * .605 - .11, -1.212, z), (s * .605 + .11, -1.212, z)], .006, 5), 'gold', M)
        for i in range(13): x = -.80 + 1.6 * i / 12; g.add(box(.06, .03, .05, .006), 'ruby' if i % 2 else 'gold', M @ loc(x, -1.225, 1.265))
        for i in range(9): x = -.78 + 1.56 * i / 8; g.add(box(.155, .02, .12, .008), 'ruby' if i % 2 else 'navy', M @ loc(x, -1.212, .215))
    for k in range(4):      # cut corners with a tall niche
        M = rz(pi / 4 + k * pi / 2); q = Geo(); w = (1.21 - c) * R2; panel(g, rect(w * .8, .72, 0, .80), 0, 'emerald', d=.03) if False else None
        g.add(plate([rect(w - .012, .84, 0, .80)], .07, .006), 'ruby', M @ loc(0, -1.37, 0) @ UP); P = rect(w * .72, .66, 0, .80); g.add(plate([P, inset(P, .025)], .025, .005), 'gold', M @ loc(0, -1.44, 0) @ UP); g.add(ball(.05, 14, squash=.6), 'gememerald', M @ loc(0, -1.445, .80) @ rx(rad(90)))
        for s in (-1, 1): g.add(tube([(x * .16, y * .16 + s * .0, 0) for x, y, _ in spiral(1, 1.1, 20, s * pi / 2, .15)], .008, 5), 'gold', M @ loc(0, -1.45, .80 + s * .17) @ UP)
    g.add(snowring(1.17, 1.41, 1.345, .035, 2), 'snow'); g.make('Plinth', None, par)
    # door leaves, steps that slide out, curved rail
    dl = Geo(); h = .28; P = [(0, .39), (h - .006, .39), (h - .006, .885)] + [(h - .28 * sin(a) + 0, .885 + .28 * cos(a)) for a in np.linspace(0, pi / 2, 9)][0:0] ; A_ = [p for p in arch(.55, .39, .77) if p[0] <= .001]; leaf = [(p[0] + .275, p[1]) for p in A_] + ([(.275, 1.16)] if A_[-1][0] < -.001 else []); leaf = sorted(leaf[1:-1], key=lambda p: 0) if False else [(.0, .39)] + [(.275 - .275 * cos(a), .885 + .275 * sin(a)) for a in np.linspace(0, pi / 2, 9)] + [(.272, .39)]
    dl.add(plate([leaf], .028, .005), 'ruby'); dl.add(plate([inset(leaf, .02), inset(leaf, .045)], .036, .005), 'gold')
    for z in (.52, .70, .88): dl.add(box(.21, .012, .018, .004), 'gold', loc(.137, z, .034) @ rx(rad(90)))
    dl.add(ball(.014, 10), 'gold', loc(.245, .72, .045)); lm = dl.mesh('DoorLeaf')
    for k, M in enumerate(S4):
        t0 = 32.85 + .05 * k
        for s in (-1, 1): B = M @ loc(s * -.276, -1.165, 0) @ (sc(1, 1, 1) if s > 0 else sc(-1, 1, 1)); anim(put('DoorLeaf', lm, None, par), lambda f, B=B, t0=t0: B @ rz(rad(-112) * ease(f / FPS, t0, t0 + .3)) @ UP, t2f(32.6), t2f(33.5))
    st = []
    for j in range(5):
        r = .62 + (4 - j) * .10; z = .125 + j * .055; g = Geo(); P = [(r * cos(a), r * sin(a)) for a in np.linspace(pi, TAU, 33)] + [(r, .1), (-r, .1)]; g.add(plate([P], .052, .01), 'gold' if j % 2 == 0 else 'brass'); g.add(plate([[(x * .965, y * .965 if y < 0 else y) for x, y in P]], .056, .004), 'navy' if j < 4 else 'ruby')
        if j < 4: P2 = [(r * .93 * cos(a), r * .93 * sin(a), .054) for a in np.linspace(pi * 1.06, TAU * .97, 40)]; g.add(tube(P2, [max(.002, .055 * (noise.noise(V((p[0] * 5 + j * 3.1, p[1] * 5, j * 1.7))) + .10 + .5 * abs(p[0] / r) ** 3)) for p in P2], 8), 'snow')
        else:
            for s in (-1, 1): g.add(tube([(p[0], p[1], .062) for p in [np.array(rail(x, s)) - (0, -1.2) for x in np.linspace(0, 1, 26)]], .010, 6), 'steel')
        st.append(g.mesh(f'Step{j}'))
    for M in S4:
        for j, m in enumerate(st): z = .10 + j * .055; t0 = 32.0 + .07 * (4 - j); anim(put('Step', m, None, par), lambda f, M=M, z=z, t0=t0: M @ loc(0, -1.2 + 1.12 * (1 - lock(f / FPS, t0, t0 + .4, n=.03)), z), t2f(31.9), t2f(32.8))
def rail(x, s):
    """Rail of a herald on the terrace: straight out of the door, then a curve to the side."""
    a = cl(x / .45); b = cl((x - .45) / .55); r = .30; return (s * (.055 + .0 * a) + s * r * (1 - cos(b * pi / 2)), -.55 - .62 * a - r * sin(b * pi / 2) * .95)
def shaft(par):
    H = 2.2; h, d = .775, .915; c = d * R2 - h; g = Geo(); g.add(loft8([(.70, .84, H - .02), (.70, .84, 0), (.76, .90, 0)]), 'brassdark'); W_ = arch(.50, .62, 1.0, True); wall = plate([rect(2 * c, H, 0, H / 2), W_], .06, .005)
    tr = [arch(.50, .62, 1.0, True), arch(.20, .65, .60, True, -.118), arch(.20, .65, .60, True, .118), circ(.088, 20, 0, 1.33)] + [[(x, 1.285 + .03 * k) for x, k in ((s * .10, 0), (s * .155, .0), (s * .17, 1.), (s * .115, 1.6))] for s in (-1, 1)]; trac = plate(tr, .035, .007); pane = plate([W_], .008, .001)
    for k, M in enumerate(S4):
        B = lambda y: M @ loc(0, y, 0) @ UP; g.add(wall, 'mn_engraved', B(-.70)); g.add(trac, 'gold', B(-.715)); g.add(pane, 'mn_stained', B(-.705)); g.add(plate([inset(W_, -.035), W_], .045, .008), 'brass', B(-.745)); q = Geo()
        for P, m in ((rect(.70, .20, 0, .47), 'ruby'), (rect(.70, .15, 0, 1.80), 'navy')): panel(q, P, -.76, m)
        for s in (-1, 1):
            panel(q, rect(.15, .50, s * .425, .90), -.76, 'navy'); panel(q, rect(.15, .46, s * .425, 1.42), -.76, 'ruby'); q.add(ball(.028, 12, squash=.7), 'gemruby', loc(s * .425, -.785, .90) @ rx(rad(90))); q.add(ball(.028, 12, squash=.7), 'gemice', loc(s * .425, -.785, 1.42) @ rx(rad(90)))
            q.add(tube([(x * .10, y * .10, 0) for x, y, _ in spiral(1, 1.3, 22, 0, .1, s)], .007, 5), 'gold', loc(s * .17, -.782, .47) @ UP); q.add(tube([(x * .065, y * .065, 0) for x, y, _ in spiral(1, 1.3, 20, 0, .1, s)], .006, 5), 'gold', loc(s * .20, -.782, 1.80) @ UP)
        q.add(ball(.045, 14, squash=.6), 'gememerald', loc(0, -.785, .47) @ rx(rad(90))); q.add(ball(.032, 14, squash=.6), 'gemruby', loc(0, -.785, 1.80) @ rx(rad(90)))
        for v, f, mi, fl in [(np.vstack(q.v), q.f, q.m, q.flat)]:
            n0 = g.n; mv, _ = move((v, []), M); g.v.append(mv); g.f += [[i + n0 for i in x] for x in f]; g.n += len(mv)
            for nm in q.names:
                if nm not in g.names: g.names.append(nm)
            g.m += [g.names.index(q.names[i]) for i in mi]; g.flat += fl
    for k in range(4):
        M = rz(pi / 4 + k * pi / 2); w = (h - c) * R2; g.add(plate([rect(w, H, 0, H / 2)], .06, .005), 'navy_w', M @ loc(0, -.85, 0) @ UP); P = [(.055, 0), (.055, .30)]
        for z in np.linspace(.34, 1.86, 7): P += [(.034, z - .05), (.034, z - .03), (.05, z - .015), (.05, z + .015), (.034, z + .03)]
        P += [(.034, 1.95), (.055, 1.99), (.055, H - .02), (0, H - .02)]; g.add(lathe(P, 14), 'gold', M @ loc(0, -.875, 0))
    for z in (.31, 1.93): g.add(loft8([(.76, .91, z - .03), (.80, .945, z - .02), (.815, .955, z), (.80, .945, z + .02), (.76, .91, z + .03)]), 'gold')
    g.make('Shaft', None, par)
def edge(s, size, off, h): return CORE.glyphs(('edge', s, size, off, h), lambda: edge_(s, size, off, h))
def edge_(s, size, off, h):
    c = D.curves.new('edge', 'FONT'); c.body = s; c.font = D.fonts.load('C:/Windows/Fonts/constanb.ttf', check_existing=True); c.size = size; c.extrude = h / 2; c.offset = off; c.align_x = 'CENTER'; c.align_y = 'CENTER'; c.space_character = .92; c.resolution_u = 4; v, f = CORE._curve(c); v[:, 2] += h / 2; return v, f
def dialmesh():
    g = Geo(); g.add(lathe([(.30, .012), (.30, .030), (.31, .034), (.835, .034), (.84, .02)], 128), 'mn_dial'); g.add(lathe([(.30, .03), (.302, .046), (.315, .050), (.33, .046), (.332, .03)], 72), 'gold'); g.add(lathe([(.335, .034), (.34, .040), (.475, .040), (.48, .034)], 96), 'navy'); g.add(lathe([(.475, .034), (.478, .047), (.487, .050), (.496, .047), (.50, .034)], 96), 'gold')
    g.add(lathe([(.80, .03), (.81, .06), (.825, .066), (.84, .060), (.845, .05), (.86, .055), (.87, .085), (.90, .096), (.945, .088), (.965, .065), (.972, .02), (.972, -.02)], 128), 'gold'); g.add(lathe([(.845, .058), (.852, .062), (.859, .058)], 96), 'ruby')
    for i, s in enumerate('XII I II III IIII V VI VII VIII IX X XI'.split()): a = TAU * i / 12; X = rz(-a) @ loc(0, .628, .032) @ sc(.92 if len(s) > 2 else 1.05, 1.28, 1); g.add(edge(s, .190, .011, .010), 'bluesteel', X); g.add(text(s, .190, .024, .005, space=.92), 'gold', X @ loc(0, 0, .004)); g.add(plate([[(0, .345), (.022, .40), (0, .47), (-.022, .40)]], .012, .003), 'gold', rz(-a) @ loc(0, 0, .038))
    for i in range(60): a = TAU * i / 60; g.add(ball(.0115 if i % 5 else .019, 8, squash=.7), 'gold', loc(.762 * sin(a), .762 * cos(a), .036))
    for i in range(24): a = TAU * (i + .5) / 24; g.add(plate([circ(.010, 8)], .012, .003), 'gemice' if i % 2 else 'gemruby', loc(.41 * sin(a), .41 * cos(a), .038))
    return g.mesh('Dial', 34)
def handmesh(l, w, big):
    """Filigree hand of blued steel, pointing along +Y."""
    out = [(-w * .28, .0), (-w * .34, l * .30), (-w, l * .46), (-w * 1.15, l * .56), (-w * .55, l * .68), (-w * .22, l * .74), (-w * .30, l * .80), (0, l), (w * .30, l * .80), (w * .22, l * .74), (w * .55, l * .68), (w * 1.15, l * .56), (w, l * .46), (w * .34, l * .30), (w * .28, 0)]; hole = [(0, l * .40), (w * .62, l * .50), (w * .72, l * .56), (w * .25, l * .655), (0, l * .67), (-w * .25, l * .655), (-w * .72, l * .56), (-w * .62, l * .50)]
    big_ = lambda P, k: [(x + k * (1 if x > 1e-6 else -1 if x < -1e-6 else 0), y + (k * 1.6 if y > l * .99 else -k if y < 1e-6 else 0)) for x, y in P]
    g = Geo(); g.add(plate([big_(out, .011), [(x * .72, l * .54 + (y - l * .54) * .80) for x, y in hole]], .012, .003), 'black'); g.add(plate([out, hole], .012, .005), 'gold', loc(0, 0, .011)); g.add(plate([[(0, l * .47), (w * .30, l * .555), (0, l * .62), (-w * .30, l * .555)]], .02, .005), 'gemruby', loc(0, 0, .006)); g.add(tube([(0, l * .38, .014), (0, l * .69, .014)], .006, 6), 'gold')
    T_ = [(-w * .25, 0), (w * .25, 0), (w * .5, -l * .20), (0, -l * .26), (-w * .5, -l * .20)]; g.add(plate([[(x * 1.45, y * 1.08) for x, y in T_]], .012, .003), 'black'); g.add(plate([T_], .012, .005), 'gold', loc(0, 0, .011)); g.add(disc(.045 if big else .058, .026, .006, 28), 'bluesteel'); return g.mesh('Hand')
def clockstage(par):
    h, d = .975, 1.125; c = d * R2 - h; H = 2.2; g = Geo(); g.add(loft8([(.86, 1.0, 2.1), (.86, 1.0, -.01), (h - .01, d - .01, -.01)]), 'brassdark'); wall = plate([rect(2 * c, 2.09, 0, 1.035), circ(.335, 48, 0, DIAL)], .05, .004); cw = plate([rect((h - c) * R2, 2.09, 0, 1.035)], .05, .004)
    for M in S4: g.add(wall, 'ruby', M @ loc(0, -h + .05, 0) @ UP); g.add(cw, 'ruby', M @ rz(pi / 4) @ loc(0, -d + .05, 0) @ UP); g.add(lathe([(.305, .002), (.30, .010), (.306, .016)], 48), 'mn_rail', M @ loc(0, -h + .018, DIAL) @ UP)
    g.add(loft8([(h, d, -.02), (1.0, 1.145, -.01), (1.0, 1.145, .02), (h, d, .03)]), 'gold'); g.add(loft8([(h, d, 2.02), (1.0, 1.15, 2.05), (1.0, 1.15, 2.08), (1.03, 1.18, 2.11), (1.055, 1.205, 2.13), (1.055, 1.205, 2.18), (1.03, 1.18, 2.20), (.95, 1.09, 2.22)]), 'gold'); scales(g, 1.0, 1.145, 2.205, .655, .755, 2.50, 5, .115, 'emerald', 'gememerald'); g.add(loft8([(1.0, 1.145, 2.2), (.655, .755, 2.49)]), 'brassdark'); g.add(loft8([(.665, .765, 2.46), (.69, .79, 2.48), (.69, .79, 2.52), (.64, .74, 2.53), (.625, .725, 2.45)]), 'gold'); g.add(snowring(1.02, 1.165, 2.20, .042, 5), 'snow')
    cor = []
    for s in (-1, 1):      # filigree on the wall between dial and cornice
        for sz in (-1, 1): cor.append(tube([(s * (.52 + .12 * x), sz * (.86 + .055 * y), 0) for x, y, _ in spiral(1, 1.4, 24, 0, .1, s * sz)], .010, 6))
    for M in S4:
        for q in cor: g.add(q, 'gold', M @ loc(0, -h - .008, DIAL - .06) @ UP)
    for k in range(4):
        M = rz(pi / 4 + k * pi / 2); w = (h - c) * R2; q = Geo(); P = arch(w * .50, .42, 1.42, True); g.add(plate([inset(P, -.035), P], .03, .007), 'gold', M @ loc(0, -d, 0) @ UP); g.add(plate([inset(P, -.01)], .010, .002), 'mn_win', M @ loc(0, -d, 0) @ UP)
        for z in np.arange(.55, 1.75, .16): g.add(tube([(-w * .25, -d - .016, z), (w * .25, -d - .016, z)], .007, 5), 'gold', M)
        g.add(tube([(0, -d - .018, .42), (0, -d - .018, 1.8)], .008, 5), 'gold', M)
    g.make('ClockStage', None, par)
    # dials, lamps, hands, escapement
    dm = dialmesh(); hm, mm = handmesh(.47, .078, False), handmesh(.735, .060, True); lamp = flamemesh(); g = Geo(); g.add(lathe([(.058, -.012), (.062, 0), (.056, .012), (.040, .004), (.030, -.004)], 16), 'gold')
    for i in range(6): a = TAU * i / 6; g.add(tube([(.056 * cos(a), .056 * sin(a), .0), (.050 * cos(a), .050 * sin(a), .024), (.032 * cos(a), .032 * sin(a), .044)], .005, 5), 'gold')
    cup = g.mesh('LampCup'); ew = Geo().add(gear(.20, 24, .014, 6, depth=.026, b=.003), 'gold').add(ball(.022, 12, squash=.6), 'gemruby', loc(0, 0, .016)).mesh('EscapeWheel'); g = Geo(); g.add(plate([circ(.215, 48), circ(.185, 48)], .016, .004), 'brass')
    for i in range(3): a = TAU * i / 3; g.add(box(.012, .19, .01, .003), 'brass', rz(a) @ loc(0, .095, .008))
    for i in range(10): a = TAU * i / 10; g.add(ball(.011, 8), 'gold', loc(.219 * cos(a), .219 * sin(a), .008))
    g.add(tube([(x, y, .018) for x, y, _ in spiral(.13, 5, 110, 0, .15)], .0028, 4), 'bluesteel'); g.add(ball(.018, 12), 'gemruby', loc(0, 0, .018)); bw = g.mesh('Balance'); back = Geo().add(disc(.31, .01, .002, 48), 'navy').add(lathe([(.24, .01), (.25, .016), (.26, .01)], 48), 'gold').add(tube([(-.30, .06, .058), (-.1, .02, .060), (.1, -.02, .060), (.30, -.06, .058)], .013, 8), 'gold').add(gear(.13, 18, .012, 5, b=.003), 'copper', loc(-.15, .13, .014)).add(gear(.10, 14, .012, 4, b=.003), 'steel', loc(.17, -.12, .014)).mesh('Heart')
    run = lambda t: -TAU * 4 * (1 - ease(t, 31.95, T['strike0']) ** .9) + .10 * sin(min(max(t - T['strike0'], 0), .3) / .3 * TAU) * (1 - lin(t, T['strike0'], T['strike0'] + .3)) * (t > T['strike0'])
    for k, M in enumerate(S4):
        B = M @ loc(0, -h - .004, DIAL) @ UP; put('Dial', dm, B, par); put('Heart', back, B @ loc(0, 0, -.092), par)
        for me, w, z in ((hm, 1 / 12, .054), (mm, 1., .074)): anim(put('Hand', me, None, par), lambda f, B=B, w=w, z=z: B @ loc(0, 0, z) @ rz(-run(f / FPS) * w), t2f(31.6), t2f(33.7))
        put('HandCap', Geo().add(lathe([(.03, 0), (.032, .02), (.02, .034), (0, .038)], 20), 'gold').mesh('HandCap') if k == 0 else D.meshes['HandCap'], B @ loc(0, 0, .09), par); anim(put('EscapeWheel', ew, None, par), lambda f, B=B: B @ loc(-.05, .06, -.062) @ rz(-TAU / 24 * tick(f / FPS, .125) / .125), t2f(31.5), NF); anim(put('Balance', bw, None, par), lambda f, B=B: B @ loc(.06, -.07, -.022) @ rz(1.9 * sin(TAU * f / 12.)), t2f(31.5), NF)
        for i in range(12):
            a = TAU * i / 12; X = B @ loc(.912 * sin(a), .912 * cos(a), .088); put('LampCup', cup, X, par); n = i if i else 12; ft = round(t2f(T['strike0'])) + 3 * (n - 1); FM = X @ rz(TAU * i / 12 * 0) @ loc(0, -.022, .030) @ rx(rad(-90)); flicker(put('Lamp', lamp, None, par), FM, .098, ft - 2, t2f(38), i + 20 * k, lambda f, ft=ft: 0. if f < ft else 1. + .8 * exp(-(f - ft) / 2.5))
    # balcony: decks fold down, railings fold up, corner turrets swing out
    dk = Geo(); dk.add(plate([rect(1.72, .27, 0, .135)], .035, .008), 'gold'); dk.add(plate([rect(1.62, .19, 0, .135)], .040, .004), 'navy'); dk.add(plate([rect(1.62, .19, 0, .135)], .008, .003), 'ruby', loc(0, 0, -.006))
    for x in np.linspace(-.75, .75, 7): dk.add(plate([[(0, 0), (.17, 0), (.15, .03), (.05, .06), (.03, .15), (0, .17)]], .03, .006), 'gold', loc(x + .015, 0.01, 0) @ ry(rad(-90)) @ rz(0) @ rx(0) if False else loc(x, .02, -.012))
    dm_ = dk.mesh('Deck'); rl = Geo(); rl.add(tube([(-.86, .20, .02), (.86, .20, .02)], .016, 8), 'gold'); rl.add(tube([(-.86, .03, .02), (.86, .03, .02)], .010, 6), 'gold')
    for i in range(22): x = -.83 + 1.66 * i / 21; rl.add(lathe([(.006, .02), (.013, .06), (.006, .09), (.013, .12), (.006, .15), (.006, .195)], 8), 'gold' if i % 3 else 'ruby', loc(x, 0, .02) @ rx(rad(-90)))
    P = [(-.84 + 1.68 * i / 40, .222, .02) for i in range(41)]; rl.add(tube(P, [.014 + .012 * abs(noise.noise(V((p[0] * 7, 2, 1)))) for p in P], 6), 'snow'); rm = rl.mesh('Railing')
    for k, M in enumerate(S4):
        a0 = T['tower0'] + 1.22 + .03 * k; dp = lambda f, M=M, a0=a0: M @ loc(0, -h - .012, .02) @ rx(rad(90) * (1 - 0)) @ rx(rad(90) * lock(f / FPS, a0, a0 + .32)); o = put('Deck', dm_, None, par); anim(o, dp, t2f(32), t2f(33)); anim(put('Railing', rm, None, par), lambda f, dp=dp, a0=a0: dp(f) @ loc(0, .262, .002) @ rx(rad(-180) + rad(90) * lock(f / FPS, a0 + .15, a0 + .45)), t2f(32), t2f(33.2))
    g = Geo(); g.add(lathe([(0, -.26), (.02, -.25), (.012, -.22), (.05, -.16), (.055, -.13), (.09, -.05), (.105, -.03), (.105, .0), (.09, .02), (.088, .10)], 20), 'gold'); g.add(lathe([(.084, .08), (.084, .56)], 8), 'navy')
    for i in range(8): a = TAU * (i + .5) / 8; g.add(tube([(.086 * cos(a), .086 * sin(a), .10), (.086 * cos(a), .086 * sin(a), .55)], .009, 6), 'gold'); b = TAU * (i + 1) / 8; g.add(plate([arch(.036, .20, .24, True)], .006, .001), 'mn_win', rz(b + pi / 2) @ loc(0, -.0785, 0) @ UP)
    g.add(lathe([(.084, .54), (.10, .56), (.106, .58), (.10, .60), (.07, .61)], 20), 'gold'); g.add(lathe([(.104, .60), (.075, .70), (.040, .85), (.012, .98), (0, 1.0)], 8), 'emerald')
    for i in range(8): a = TAU * i / 8; g.add(tube([(.104 * cos(a), .104 * sin(a), .60), (.075 * cos(a), .075 * sin(a), .70), (.040 * cos(a), .040 * sin(a), .85), (.0, 0, 1.0)], .006, 5), 'gold')
    g.add(ball(.022, 10), 'gold', loc(0, 0, 1.0)); g.add(tube([(0, 0, 1.0), (0, 0, 1.10)], [.008, .002], 6), 'gold'); P = ring_pts(.095, 24, .612); g.add(tube(P, [.012 + .014 * abs(noise.noise(V((p[0] * 30, p[1] * 30, 1)))) for p in P], 6, True), 'snow'); tm = g.mesh('Turret'); bk = Geo().add(box(.05, .34, .035, .008, (0, -.14, 0)), 'gold').add(box(.03, .30, .05, .008, (0, -.14, -.03)), 'ruby').mesh('Bracket')
    for k in range(4):
        M = rz(pi / 4 + k * pi / 2); a0 = T['tower0'] + 1.30 + .05 * k; q = lambda f, a0=a0: lock(f / FPS, a0, a0 + .38, n=.06); anim(put('Turret', tm, None, par), lambda f, M=M, q=q: M @ loc(0, -1.238 - .36 * q(f), .06) @ rx(rad(16) * sin(pi * cl(q(f)))), t2f(32), t2f(33.2)); anim(put('Bracket', bk, None, par), lambda f, M=M, q=q: M @ loc(0, -.98 - .34 * q(f), .06), t2f(32), t2f(33.2))
def hits(): return [round(t2f(T['strike0'])) + 3 * i for i in range(12)]
def belfry(par):
    h, d = .555, .645; c = d * R2 - h; g = Geo(); g.add(loft8([(.50, .59, .24), (h, d, .24), (h + .01, d + .01, .22), (h, d, .20), (h, d, .02), (.50, .59, .02)]), 'gold')
    for k, M in enumerate(S4):
        g.add(plate([rect(2 * c, .74, 0, .60), arch(.52, .22, .70)], .05, .006), 'gold', M @ loc(0, -h + .05, 0) @ UP); A_ = arch(.56, .22, .72); g.add(plate([inset(A_, -.02), inset(A_, .015)], .022, .005), 'ruby', M @ loc(0, -h, 0) @ UP); g.add(ball(.026, 12), 'gemruby', M @ loc(0, -h - .02, .945))
        for i in range(5): x = -.22 + .11 * i; g.add(lathe([(.008, 0), (.016, .03), (.007, .06), (.014, .09), (.007, .11)], 8), 'gold', M @ loc(x, -h + .02, .23))
        g.add(tube([(-.26, -h + .02, .345), (.26, -h + .02, .345)], .010, 6), 'gold', M); M2 = M @ rz(pi / 4); w = (h - c) * R2; g.add(plate([rect(w, .74, 0, .60), arch(w * .66, .30, .60, True)], .04, .005), 'navy', M2 @ loc(0, -d + .04, 0) @ UP); [g.add(lathe([(.030, .24), (.030, .27), (.017, .29), (.015, .86), (.027, .89), (.030, .93)], 12), 'gold', M2 @ loc(q * w / 2, -d + .012, 0)) for q in (-1, 1)]
    g.add(loft8([(.46, .54, .93), (h, d, .93), (h + .03, d + .03, .95), (h + .055, d + .055, .97), (h + .055, d + .055, 1.0), (.46, .54, 1.0)]), 'gold'); g.add(snowring(h + .02, d + .02, .235, .018, 7), 'snow'); g.add(tube([(-.46, 0, .88), (.46, 0, .88)], .022, 10), 'steel'); g.make('Belfry', None, par)
    g = Geo(); g.add(lathe([(0, 0), (.05, -.005), (.085, -.03), (.10, -.07), (.115, -.17), (.145, -.26), (.195, -.325), (.21, -.345), (.21, -.36), (.195, -.365), (.17, -.33), (.12, -.24), (.09, -.10), (0, -.04)][::-1], 40), 'gold')
    for z, r in ((-.09, .108), (-.255, .147), (-.30, .182)): g.add(tube(ring_pts(r, 40, z), .006, 6, True), 'ruby' if z == -.255 else 'gold')
    g.add(tube([(-.03, 0, .0), (-.03, 0, .05), (.03, 0, .05), (.03, 0, 0)], .012, 8), 'gold'); g.add(ball(.032, 12, (0, 0, -.35)), 'steel'); H = hits()
    def swing(f):
        a = lin(f, H[0] - 5, H[0]) * (1 - lin(f, H[-1], H[-1] + 40)) if f < H[-1] + 40 else 0; return rad(17) * a * cos(pi * (f - H[0]) / 3.)
    anim(g.make('Bell', None, par), lambda f: loc(0, 0, .84) @ ry(swing(f)), t2f(32), H[-1] + 45); g = Geo(); g.add(tube([(0, 0, 0), (0, 0, -.27)], .010, 8), 'steel'); g.add(lathe([(0, -.03), (.028, -.028), (.032, 0), (.028, .028), (0, .03)], 14), 'bluesteel', loc(0, 0, -.28) @ ry(rad(90)))
    def hit(f):
        q = 0.
        for x in H:
            if -2 <= f - x < 2: q = max(q, 1 - abs(f - x) / 1.6)
        return cl(q)
    for s in (-1, 1): anim(g.make('Hammer', None, par), lambda f, s=s: loc(s * .36, 0, .84) @ ry(s * (rad(-34) + rad(48) * (hit(f) if (round((f - H[0]) / 3) % 2 == (0 if s > 0 else 1)) else 0))), t2f(32), H[-1] + 10)
    bulb((0, 0, .34), 34, (1, .55, .20), .08, 'BelfryLight', par)
def spire(a, b, c):
    A = lambda z: .625 * (1 - z / 1.62)      # half width of the whole spire at height z above the eaves
    sec = ((a, 1.0, 0, .56, 5, .105), (b, 0, 0, .56, 6, .085), (c, 0, 0, .56, 7, .06))
    for i, (par, z0, _, H, rows, w) in enumerate(sec):
        g = Geo(); u0, u1 = i * .50, i * .50 + .53; h0, h1 = A(u0) - .012 * i, max(A(u1) - .012 * i, .02); g.add(loft8([(h0 - .01, h0 + .02, z0), (h1 - .01, h1 - .004, z0 + .53)]), 'brassdark'); scales(g, h0, h0 * 1.05, z0 + .01, h1, h1 * 1.05, z0 + .53, rows, w, 'emerald', 'gememerald', .012); g.add(loft8([(h0 - .02, h0, z0 - .005), (h0 + .012, h0 * 1.05 + .014, z0), (h0 + .018, h0 * 1.05 + .02, z0 + .015), (h0 + .006, h0 * 1.05 + .008, z0 + .03)]), 'gold'); g.add(snowring(h0 + .004, h0 * 1.05 + .006, z0 + .03, .026 - .005 * i, i + 9), 'snow')
        if i == 0:
            for M in S4:      # dormers with a lit window
                g.add(plate([arch(.17, 0, .26, True)], .10, .008), 'gold', M @ loc(0, -h0 + .06, z0 + .10) @ UP); g.add(plate([arch(.10, .04, .17, True)], .006, .001), 'mn_win', M @ loc(0, -h0 - .038, z0 + .10) @ UP); g.add(ball(.05, 12, squash=.45), 'snow', M @ loc(0, -h0 + .02, z0 + .365))
        g.make(f'Spire{i}', None, par)
    g = Geo(); P = []
    for i in range(16): a_ = TAU * i / 16; r = (.40 if i % 4 == 0 else .30 if i % 2 == 0 else .13); P.append((r * cos(a_), r * sin(a_)))
    v = [(0, 0, .055)] + [(x, y, 0) for x, y in P] + [(0, 0, -.055)]; g.add((np.array(v), [[0, 1 + i, 1 + (i + 1) % 16] for i in range(16)] + [[17, 1 + (i + 1) % 16, 1 + i] for i in range(16)]), 'gold', flat=True); g.add(lathe([(.085, -.05), (.10, -.03), (.10, .03), (.085, .05), (.07, .06)], 24), 'gold'); g.add(ball(.075, 20, squash=.95), 'mn_lamp'); [g.add(ball(.017, 10), 'gemruby', loc(.14 * cos(q), .14 * sin(q), s * .036)) for q in np.linspace(0, TAU, 8, endpoint=False) for s in (-1, 1)]
    o = g.make('StarFinial', None, c); az = rad(-112) + pi / 2; k = lambda f: lock(f / FPS, T['tower0'] + 1.55, T['tower0'] + 1.92, n=.05); anim(o, lambda f: loc(0, 0, .555 + .47 * cl(k(f))) @ rz(az) @ rx(rad(90) * k(f)) @ rz(rad(90)), t2f(32), t2f(33.2)); keyed(o, 'color', lambda f: (.0 if f < t2f(32.95) else .5 + 1.2 * exp(-(f - t2f(32.95)) / 5.), 0, 0, 1), t2f(32.9), t2f(35)); g = Geo(); g.add(tube([(0, 0, .50), (0, 0, .60)], .012, 8), 'gold'); g.add(ball(.034, 14), 'gold', loc(0, 0, .57)); g.make('Mast', None, c)
def clamps(E):
    """Small latches that fall into place around every joint of the tower."""
    g = Geo(); g.add(box(.075, .035, .13, .008, (0, -.012, .055)), 'steel'); g.add(box(.05, .045, .03, .006, (0, -.016, .115)), 'gold'); g.add(tube([(-.05, 0, 0), (.05, 0, 0)], .016, 8), 'gold'); g.add(screw(.014, .008), 'bluesteel', loc(0, -.030, .055) @ UP); m = g.mesh('Clamp')
    for st, y, z, xs, t0, fl in (('plinth', 1.0, 1.36, (-.62, -.22, .22, .62), .98, 0), ('clock', .90, 2.545, (-.4, .4), 1.48, 0), ('clock', .885, -.03, (-.42, .42), 1.26, 1)):
        yy = {1.36: .835, 2.545: .60, -.03: .85}[z]
        for k, M in enumerate(S4):
            for i, x in enumerate(xs):
                if z == 2.545: x *= .55
                a0 = T['tower0'] + t0 + .02 * ((i + k) % 4); B = M @ loc(x, -yy - (.05 if not fl else .03), z) @ (ry(pi) if fl else loc()); anim(put('Clamp', m, None, E[st]), lambda f, B=B, a0=a0: B @ rx(rad(82) * (1 - lock(f / FPS, a0, a0 + .16))), t2f(31.8), t2f(33.1))
# ------------------------------------------------------------------ heralds with trumpets
def heralds(E):
    g = Geo(); g.add(lathe([(0, 0), (.075, 0), (.08, .015), (.07, .03), (.03, .035), (.03, .05), (.10, .055), (.105, .07), (.085, .15), (.055, .235), (.06, .25), (.075, .30), (.07, .345), (.035, .365), (.022, .375), (.022, .39)], 26), 'ruby'); g.add(tube(ring_pts(.103, 30, .066), .008, 6, True), 'gold'); g.add(tube(ring_pts(.058, 24, .243), .009, 6, True), 'gold'); g.add(ball(.045, 20, (0, 0, .43), 1.15), 'gold'); g.add(lathe([(.05, .455), (.075, .46), (.05, .47), (.042, .53), (.046, .54), (0, .545)], 22), 'navy'); g.add(tube([(0, .03, .52), (0, .06, .59), (0, .11, .60)], [.012, .02, .006], 8), 'gemruby')
    for i in range(4): g.add(ball(.008, 8), 'gold', loc(0, -.072 + .004 * i, .33 - .025 * i))
    g.add(gear(.045, 12, .012, 4, b=.002), 'brass', loc(0, .075, .30) @ rx(rad(90)) @ loc(0, 0, -.012)); [g.add(ball(.026, 12), 'gold', loc(s * .078, 0, .335)) for s in (-1, 1)]; body = g.mesh('Herald'); g = Geo()
    for s in (-1, 1): g.add(tube([(s * .078, 0, 0), (s * .085, -.06, -.045), (s * .02, -.135, .055)], [.018, .016, .012], 8), 'gold'); g.add(ball(.018, 10), 'copper', loc(s * .085, -.06, -.045))
    g.add(tube([(0, -.05, .085), (0, -.32, .085)], .007, 8), 'gold'); g.add(lathe([(.007, 0), (.010, .04), (.022, .075), (.048, .095), (.044, .092), (.012, .05)], 20), 'gold', loc(0, -.32, .085) @ rx(rad(90))); g.add(sheet(lambda u, v: (.004 * sin(v * 9), -.16 - .11 * u, .078 - .13 * v * (1 - .25 * abs(2 * u - 1))), 6, 10, .003), 'navy'); g.add(ball(.014, 8), 'gold', loc(0, -.215, .02)); arms = g.mesh('Trumpet')
    for k in (0, 3):
        for s in (-1, 1):
            t0 = 33.1 + (.08 if s > 0 else 0) + (.06 if k else 0); q = lambda f, t0=t0: ease(f / FPS, t0, t0 + .75)
            def M_(f, k=k, s=s, q=q): x = q(f); a, b = np.array(rail(x, s)), np.array(rail(min(x + .02, 1), s)); d = b - a; an = atan2(d[1], d[0]) + pi / 2 if x < .97 else s * pi / 2; an = (an + pi) % TAU - pi; return S4[k] @ loc(a[0], a[1], .382) @ rz(an * (1 - ease(x, .8, 1)) + s * rad(12) * ease(x, .8, 1))
            o = put('Herald', body, None, E['plinth']); anim(o, M_, t2f(33), t2f(34.2)); anim(put('Trumpet', arms, None, o), lambda f, t0=t0: loc(0, -.005, .335) @ rx(rad(40) - rad(58) * lock(f / FPS, t0 + .55, t0 + .95) + rad(3) * sin(f * TAU / 6) * lin(f / FPS, t0 + .9, t0 + 1.)), t2f(33), NF if False else t2f(35.5))
# ------------------------------------------------------------------ ramp and lift
def track(g, qa, qb, Mi, lift=False):
    """A stretch of the ramp between two arc lengths, in the frame Mi (inverse matrix)."""
    n = max(int((qb - qa) / .16), 3); q = np.linspace(qa, qb, n + 1); F = [Mi @ W.M(x) for x in q]; P = lambda x, z: [tuple((M @ V((x, 0, z)))) for M in F]
    for s in (-1, 1):
        for x, z, r, m in ((s * HALF, -.075, .030, 'gold'), (s * (HALF - .0), -.15, .016, 'brass'), (s * .30, -.028, .014, 'mn_rail'), (s * .345, -.04, .016, 'gold'), (s * .255, -.04, .016, 'gold')): g.add(tube(P(x, z), r, 8), m)
        for M in F[::2]: g.add(tube([tuple(M @ V((s * HALF, 0, -.08))), tuple(M @ V((s * HALF, .10, -.15)))], .010, 6), 'gold')
    m = max(int(round((qb - qa) / .125)), 4)
    for i in range(m):
        x = qa + (qb - qa) * (i + .5) / m; M = Mi @ W.M(x); w = (qb - qa) / m; g.add(box(.84, w * .86, .03, .007, (0, 0, -.078)), 'ruby_w' if i % 2 else 'navy_w', M); g.add(box(.17, w * .5, .012, .004, (0, 0, -.058)), 'gold', M)
        for s in (-1, 1): g.add(ball(.011, 8), 'gold', M @ loc(s * .39, 0, -.062))
def ramp():
    R = L.RAMP.len; N = 7; q = np.linspace(Q1, R - .02, N + 1); J = np.array([W.at(x) for x in q]); seg = J[1:] - J[:-1]; ln = np.linalg.norm(seg, axis=1); yaw = np.arctan2(seg[:, 1], seg[:, 0]); pit = np.arcsin(seg[:, 2] / ln); T0, T1 = T['ramp0'], T['ramp1'] - .1; z0 = .20
    def chain(f):
        t = f / FPS; k = [ease(t, T0 + .10 * i * .9, T0 + .10 * i * .9 + .72) for i in range(N)]; p = np.array([J[0][0], J[0][1], z0 + (J[0][2] - z0) * k[0]]); out = [p]
        for i in range(N): a = pit[i] * k[i] * (1 + .10 * sin(pi * k[i])); p = p + ln[i] * np.array([cos(a) * cos(yaw[i]), cos(a) * sin(yaw[i]), sin(a)]); out.append(p)
        return out
    fr = np.arange(int(t2f(T0)) - 1, int(t2f(T1)) + 6); C = {float(f): chain(f) for f in fr}; ch = lambda f: C[float(f)]; f0, f1 = fr[0], fr[-1]; lights = []
    jm = Geo().add(tube([(-HALF - .07, 0, 0), (HALF + .07, 0, 0)], .034, 12), 'steel').add(disc(.055, .03, .006, 18), 'gold', loc(HALF + .05, 0, 0) @ ry(rad(90))).add(disc(.055, .03, .006, 18), 'gold', loc(-HALF - .05, 0, 0) @ ry(rad(-90))).add(gear(.085, 14, .02, 5, b=.004), 'brass', loc(HALF + .085, 0, 0) @ ry(rad(90))).add(gear(.085, 14, .02, 5, b=.004), 'brass', loc(-HALF - .085, 0, 0) @ ry(rad(-90))).mesh('RampHinge'); lm = Geo().add(ball(.030, 12), 'mn_lamp').mesh('RampLamp'); lc = Geo().add(lathe([(.02, -.03), (.036, -.02), (.034, .0), (.026, .004)], 12), 'gold').mesh('RampLampCup')
    B = lambda p, r: loc(*p) @ D_look(V(r - p))
    for i in range(N):
        Mi = B(J[i], J[i + 1]).inverted(); g = Geo(); track(g, q[i] + .03, q[i + 1] - .03, Mi); o = g.make(f'RampSeg{i}'); anim(o, lambda f, i=i: B(ch(f)[i], ch(f)[i + 1]), f0, f1); dz = -.10; anim(put('RampHinge', jm), lambda f, i=i: B(ch(f)[i], ch(f)[i + 1]) @ loc(0, 0, dz), f0, f1)
        for s in (-1, 1):
            for u in (.2, .5, .8): x = q[i] + (q[i + 1] - q[i]) * u; X = Mi @ W.M(x) @ loc(s * (HALF + .035), 0, -.03); l = put('RampLamp', lm, X, o); put('RampLampCup', lc, X, o); lights.append((l, x))
    # scissor lattice under every joint
    bars = {}
    for i in range(1, N + 1):
        gx, gy = J[i][:2]; zg = max(float(L.height(gx, gy)), 0) + .04; hf = J[i][2] - .17 - zg
        if hf < .25: continue
        n = max(int(ceil(hf / .85)), 1); hl = hf / n; w0 = .42; b = hypot(hl, w0); key = round(b, 3); d = (seg[i - 1] + seg[min(i, N - 1)])[:2]; d /= np.linalg.norm(d); nrm = np.array([-d[1], d[0]])
        g = Geo(); g.add(box(.022, b, .05, .006, (0, b / 2, 0)), 'gold'); [g.add(disc(.030, .034, .005, 12), 'steel', loc(-.017, y, 0) @ ry(rad(90))) for y in (0, b / 2, b)]; bm_ = g.mesh('ScissorBar')
        def ends(f, i=i, n=n, b=b, zg=zg, d=d):
            p = ch(f)[i]; h = max((p[2] - .17 - zg) / n, .012); w = sqrt(max(b * b - h * h, 1e-4)); return p, h, w
        for lv in range(n):
            for s in (-1, 1):
                for c_ in (-1, 1):
                    def Mb(f, lv=lv, s=s, c_=c_, zg=zg, d=d, nrm=nrm, ends=ends): p, h, w = ends(f); o_ = nrm * s * (HALF - .05 + .018 * c_); a = (p[0] - c_ * d[0] * w / 2 + o_[0], p[1] - c_ * d[1] * w / 2 + o_[1], zg + lv * h); e = (p[0] + c_ * d[0] * w / 2 + o_[0], p[1] + c_ * d[1] * w / 2 + o_[1], zg + (lv + 1) * h); return loc(*a) @ D_look(V(e) - V(a))
                    anim(put('ScissorBar', bm_), Mb, f0, f1)
        rod = Geo().add(tube([(-HALF - .02, 0, 0), (HALF + .02, 0, 0)], .016, 8), 'brass').mesh('ScissorRod')
        for lv in range(n + 1): anim(put('ScissorRod', rod), lambda f, lv=lv, zg=zg, d=d, ends=ends: loc(ends(f)[0][0] , ends(f)[0][1], zg + (lv + (.5 if lv < n else 0)) * ends(f)[1]) @ D_look(V((*d, 0))), f0, f1)
        ft = Geo().add(box(1.06, .62, .05, .012), 'brassdark').add(box(1.0, .10, .062, .01), 'gold').mesh('Foot'); put('Foot', ft, loc(gx, gy, zg - .045) @ D_look(V((*d, 0))))
    # lift
    g = Geo(); track(g, Q0, Q1 - .03, loc()); zf = float(W.at(Q0)[2]); O = capsule(HALF - .02, Q0 + .0, Q1 - .3)
    g.add(plate([O], .10, .015), 'brassdark', loc(0, 0, .06)); g.add(plate([capsule(HALF + .01, Q0, Q1 - .3), capsule(HALF - .05, Q0, Q1 - .3)], .05, .012), 'gold', loc(0, 0, .14)); a, b = W.at(Q0), W.at(Q1)
    for i in range(26):
        x = Q0 + (Q1 - .3 - Q0) * i / 25; M = W.M(x); p = W.at(x)
        for s in (-1, 1): e = M @ V((s * (HALF - .03), 0, 0)); g.add(tube([(e.x, e.y, -.35), (e.x, e.y, p[2] - .08)], .014, 6), 'gold')
    lf = g.make('Lift'); anim(lf, lambda f: loc(0, 0, zlift(f)), t2f(33.4), t2f(34.6))
    for s in (-1, 1):
        for x in np.arange(Q0 + .1, Q1 - .1, .33): X = W.M(x) @ loc(s * (HALF + .035), 0, -.03); l = put('RampLamp', lm, X, lf); put('RampLampCup', lc, X, lf); lights.append((l, x))
    ta, tb = T['ramp1'] - .55, T['launch'] + .5
    def chase(f, x):
        t = f / FPS
        if t < ta: return 0.
        k = lin(t, ta, ta + .3); p = (x - (t - ta) * 13.) / 3.2; w = 1 - (p - floor(p)); return k * (.10 + 1.0 * w ** 5) if t < T['takeoff'] + .1 else .30
    for l, x in lights: keyed(l, 'color', lambda f, x=x: (chase(f, x), 0, 0, 1), int(t2f(ta)) - 1, int(t2f(T['takeoff'])) + 6)
def zlift(f): return -2.75 * (1 - ease(f / FPS, 33.80, T['launch'] - .6))
# ------------------------------------------------------------------ sleigh
def hull(u, v, off=0.):
    """Surface of the sleigh body: u across from rim to rim, v from the back to the front."""
    y = -.74 + 1.44 * v; w = .335 * (1 - .30 * max(0, (v - .62) / .38) ** 2 - .10 * max(0, (.15 - v) / .15) ** 2); bot = .27 + .30 * max(0, (v - .70) / .30) ** 2.0 + .16 * max(0, (.22 - v) / .22) ** 2; top = .50 + .46 * max(0, (.40 - v) / .40) ** 1.25 + .26 * max(0, (v - .66) / .34) ** 1.5; a = (u * 2 - 1) * pi / 2; s, c = sin(a), cos(a); x = (w + off) * copysign(abs(s) ** .62, s); z = top - (top - bot + off) * abs(c) ** .55; return (x, y + .06 * (v - .5) * abs(s), z)
def sleighmesh():
    g = GeoU(); uv = [(j / 60 * 1.44 * 1.9, i / 30 * .95 * 1.9) for j in range(61) for i in range(31)]; g.add(sheet(lambda u, v: hull(u, v), 30, 60, .022), 'mn_rubyc', uv=uv * 2); g.add(sheet(lambda u, v: hull(u, v, -.03), 18, 24, .010), 'velvet')
    for u in (0., 1.): P = [np.array(hull(u, v)) for v in np.linspace(0, 1, 44)]; g.add(tube(P, .024, 10), 'gold'); P = [np.array(hull(u + (.07 if u < .5 else -.07), v, .008)) for v in np.linspace(.0, 1, 44)]; g.add(tube(P, .009, 6), 'gold')
    for v in (0., 1.): g.add(tube([hull(u, v) for u in np.linspace(0, 1, 26)], .024, 10), 'gold')
    P = [np.array(hull(1., 1.)) * [0, 1, 1] + [0, 0, 0]]; e = P[0]; g.add(tube([(x * hull(1., 1.)[0], e[1] + .0, e[2]) for x in np.linspace(-1, 1, 7)], .024, 8), 'gold')
    for o in (-1, 1):
        for k in (-1, 1): g.add(tube([(o * .13 + k * .03, .700 + .016 * cos(a), .795 + .016 * sin(a)) for a in np.linspace(0, TAU, 18, endpoint=False)], .0040, 7, True), 'mn_bell')
        g.add(ball(.030, 14, squash=.9), 'gold', loc(o * .10, .560, .408)); g.add(tube([(o * .10, .560, .408), (o * .10, .640, .404)], .019, 12), 'mn_bell')
    e = np.array(hull(0., 0.)); g.add(tube([(x * -e[0], e[1] - .03 * (1 - x * x), e[2] + .10 * (1 - x * x)) for x in np.linspace(-1, 1, 15)], .026, 8), 'gold')
    for s in (0, 1):      # scrolls of filigree that lie on the side
        U = lambda k: k if s == 0 else 1 - k
        for v0, r, a0, sg in ((.13, .105, 0, 1), (.30, .085, 2, -1), (.46, .055, .5, 1), (.61, .06, 2, -1), (.77, .085, 0, 1), (.91, .05, 1, -1)):
            Q = [(v0 + r * .72 * x, .175 + r * y * 1.0) for x, y, _ in spiral(1, 1.7, 34, a0, .08, sg)]; g.add(tube([hull(U(cl(k, .02, .45)), cl(v), .012) for v, k in Q], .0085, 6), 'gold'); g.add(ball(.016, 10), 'gemice' if sg > 0 else 'gememerald', loc(*hull(U(.175), v0, .016)))
        for v in np.linspace(.06, .96, 25): g.add(ball(.008, 8), 'gold', loc(*hull(U(.035), v, .010)))
    for s in (-1, 1):      # runners with a swan's neck
        P = catm([(-.98, .20), (-.93, .07), (-.78, .022), (-.4, .020), (.2, .020), (.62, .022), (.86, .08), (.98, .24), (.95, .44), (.86, .60), (.84, .76), (.92, .86), (1.00, .845)], 6); R = np.interp(np.arange(len(P)), [0, 6, 60, 66, len(P) - 7, len(P) - 1], [.012, .022, .024, .034, .020, .026]); x = s * .30; g.add(tube([(x, a, b) for a, b in P], R, 14), 'mn_brushy'); g.add(ribbon([(x, a, b - .021) for a, b in P[10:62]], [(0, 0, -1)] * 52, .030, .008), 'mn_steelz'); g.add(ball(.040, 14, (x, 1.0, .85), .85), 'gold'); g.add(tube([(x, 1.03, .848), (x, 1.10, .82)], [.018, .004], 8), 'copper'); [g.add(ball(.009, 8), 'gemruby', loc(x + q * .034, 1.012, .862)) for q in (-1, 1)]
        g.add(tube([(x, -.99 + .10 * (1 - cos(a)) , .22 + .10 * sin(a)) for a in np.linspace(0, 4.4, 16)], .012, 8), 'gold')
        for y0, y1, z1 in ((-.62, -.44, .31), (-.24, -.36, .30), (.18, .06, .30), (.42, .52, .36)): e_ = hull(.5 + s * .27, (y1 + .74) / 1.44, -.012); Q = catm([(x, y0, .03), (x * 1.02, y0 * .75 + y1 * .25 + .012, .11), (x * .99, y0 * .3 + y1 * .7, .21), e_], 5); g.add(tube(Q, np.interp(np.linspace(0, 1, len(Q)), [0, .5, 1], [.017, .0105, .015]), 10), 'mn_brushz'); g.add(ball(.024, 12, squash=.8), 'gold', loc(x, y0, .036)); g.add(ball(.022, 12, squash=.8), 'gold', loc(*e_))
        for y in np.linspace(-.72, .6, 9): g.add(ball(.010, 8), 'steel', loc(x + s * .022, y, .022))
    for y in (-.5, 0.02, .5): g.add(tube([(-.30, y, .06), (0, y, .12), (.30, y, .06)], .012, 8), 'brass')
    g.add(box(.52, .20, .10, .035, (0, -.30, .43)), 'velvet'); g.add(sheet(lambda u, v: ((u - .5) * .54, -.40 - .05 * v - .02 * sin(pi * u), .46 + .34 * v + .05 * sin(pi * u) * v), 12, 8, .035), 'mn_leather'); BT = [((u - .5) * .55, -.45 - .02 * sin(pi * u) - .018, .80 + .05 * sin(pi * u) + .006) for u in np.linspace(0, 1, 17)]; g.add(tube([(BT[0][0], -.402, .47)] + BT + [(BT[-1][0], -.402, .47)], .0125, 10), 'gold'); [g.add(ball(.010, 10, squash=.5), 'mn_bell', loc(x, -.300 - .02 * (1 - (x / .25) ** 2), .60 + .10 * k) @ rx(rad(-98)) @ loc(0, .0, .0)) for x in (-.2, -.1, 0, .1, .2) for k in (0, 1)]
    g.add(lathe([(0, .295), (.07, .30), (.03, .315), (.022, .325), (.04, .335), (.12, .355), (.172, .40), (.198, .452), (.205, .47), (.212, .468), (.203, .43), (.176, .385), (.12, .345), (.04, .325)], 32), 'gold')
    for i in range(6): a = TAU * (i + .5) / 6; g.add(tube([(r * cos(a), r * sin(a), z) for r, z in ((.205, .46), (.224, .52), (.224, .58), (.206, .635), (.194, .655))], [.016, .015, .013, .011, .008], 8), 'gold'); g.add(ball(.014, 8), 'gemruby', loc(.222 * cos(a), .222 * sin(a), .47))
    def sack(u, v):
        a = TAU * u; r = .27 * (1 - (abs(v - .42) / .62) ** 2.4) ** .5 if v < .86 else .11 + .16 * (v - .86) / .14; pull = ease(v, .45, .88); wob = noise.noise(V((cos(a) * 1.7, sin(a) * 1.7, v * 2.2))); fold = abs(sin(a * 9 + wob * 3.5)) ** .7; q = 1 + .10 * wob * (1 - pull) - (.05 + .20 * pull) * (1 - fold) + .03 * noise.noise(V((cos(a) * 5, sin(a) * 5, v * 9))); sag = -.03 * (1 - pull) * wob
        return (r * q * cos(a), r * q * sin(a) * .82, .62 * v + sag * (v > .02))
    v, f = grid(sack, 132, 46); g.add((v, f), 'mn_sack', loc(0, -.60, .40)); g.add(tube([(.118 * cos(a), .097 * sin(a), 0) for a in np.linspace(0, TAU, 24, endpoint=False)], .016, 6, True), 'gold', loc(0, -.60, .935)); rng = random.Random(4)
    for i, (x, y, z, s, m) in enumerate(((-.07, -.62, 1.06, .16, 'emerald'), (.09, -.57, 1.04, .14, 'navy'), (.0, -.68, 1.10, .13, 'ruby'), (.02, -.55, 1.15, .11, 'gold'), (-.20, .33, .52, .15, 'emerald'), (.17, .36, .52, .17, 'navy'), (.0, .42, .60, .14, 'gold'))): gift(g, loc(x, y, z) @ rz(rng.random() * 3) @ rx(rng.random() * .5 - .25) @ ry(rng.random() * .5 - .25), s, m)
    for s in (-1, 1): g.add(tube(catm([(s * .300, .575, .62), (s * .325, .600, .76), (s * .338, .640, .860), (s * .345, .700, .895), (s * .345, .745, .868)], 6), .0095, 8), 'gold'); g.add(ball(.014, 10), 'gemruby', loc(s * .302, .572, .625))
    snowcap = lambda P, r: g.add(tube(P, [r * (.45 + 1.1 * abs(noise.noise(V((p[0] * 9, p[1] * 11, p[2] * 9))))) for p in P], 7), 'snow'); snowcap([(x * -hull(0., 0.)[0], hull(0., 0.)[1] - .03 * (1 - x * x), hull(0., 0.)[2] + .10 * (1 - x * x) + .022) for x in np.linspace(-.9, .9, 26)], .020)
    for s in (-1, 1): snowcap([(s * .30, y, .044) for y in np.linspace(-.74, .56, 50)], .012)
    return g.mesh('Sleigh')
def gift(g, M, s, m):
    k = s * .85; g.add(box(s, s, k, .008), m, M); rb = 'ruby' if m in ('gold', 'emerald') else 'gold'; g.add(box(s * .2, s * 1.03, k * 1.04, .004), rb, M); g.add(box(s * 1.03, s * .2, k * 1.04, .004), rb, M)
    for q in (-1, 1): g.add(tube([(q * s * .30 * sin(a), s * .06 * sin(2 * a), k * .52 + s * .22 * sin(a) ** 2 * (1 if a < pi else -1) + s * .0) for a in np.linspace(0.05, pi - .05, 10)], s * .05, 6), rb, M)
def catm(P, n): return [tuple(p) for p in L.catmull(P, n)]
# ------------------------------------------------------------------ reindeer. +Y is forward, hooves stand on z 0. Built like a real brass automaton: raised shells over a dark frame, legs of paired side plates with steel screws.
PX = Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))      # a flat plate stands along the body: plate x is forward, plate y is up, its thickness goes to the right
BODY = Loft([(-.47, .765, .02, .015), (-.445, .768, .075, .050), (-.38, .765, .128, .088), (-.27, .757, .160, .112), (-.14, .747, .150, .104), (-.04, .735, .146, .102), (.08, .722, .162, .112), (.22, .712, .184, .120), (.33, .722, .172, .106), (.41, .742, .130, .080), (.45, .758, .075, .046), (.47, .765, .02, .015)], ((-.25, .74, .13, .010), (.26, .73, .12, .008)))
HEAD = Loft([(-.070, .000, .012, .010), (-.055, .002, .040, .034), (-.015, .000, .060, .050), (.035, -.008, .058, .050), (.080, -.020, .047, .038), (.130, -.032, .035, .027), (.180, -.040, .031, .026), (.212, -.043, .025, .022), (.226, -.044, .008, .008)], ((.020, .012, .030, .004),))
LEG = dict(f=((.161, .27, .70), .31, .28), r=((.171, -.27, .74), .21, .22, .27)); STEP, NECK = .062, 6; NB = (0, .335, .80); WAIST = (0, -.04, .74)
def links(l, r0, r1, wm, gap, th, single=False, slot=True, face='mn_brushz', chase=False):
    """One leg link: two side plates with polished chamfers, spacers between them, slotted steel screws at both pivots."""
    ts = np.linspace(0, 1, 15); hw = L.pchip([0, .22, .6, 1], [[r0], [r0 * .80 + wm * .2], [wm], [r1]], ts)[:, 0]; O = [(r0 * cos(a), r0 * sin(a)) for a in np.linspace(0, pi, 16)] + [(-w, -t * l) for t, w in zip(ts[1:-1], hw[1:-1])] + [(r1 * cos(a), -l + r1 * sin(a)) for a in np.linspace(pi, TAU, 14)] + [(w * 1.05, -t * l) for t, w in zip(ts[1:-1][::-1], hw[1:-1][::-1])]; out = [O]
    if slot: t2 = np.linspace(.24, .80, 10); h2 = np.interp(t2, ts, hw) * .40; out.append([(-w, -t * l) for t, w in zip(t2, h2)] + [(w, -t * l) for t, w in zip(t2[::-1], h2[::-1])])
    g = GeoU(); pl = plate(out, th, th * .28, 2); X = [(-th / 2, 0)] if single else [(gap / 2, 1), (-gap / 2 - th, -1)]
    for x, s in X: plate2(g, pl, loc(x, 0, 0) @ PX, face)
    o = th / 2 if single else gap / 2 + th
    for z, r in ((0, r0), (-l, r1)):
        g.add(tube([(-o + .001, 0, z), (o - .001, 0, z)], r * .42, 12), 'steel')
        for s in (-1, 1): pin(g, loc(s * o, 0, z) @ ry(s * rad(90)), min(r * .46, .017), .006, 'bluesteel' if z == 0 else 'steel')
    if not single:
        for t in (.14, .87): g.add(tube([(-gap / 2, 0, -t * l), (gap / 2, 0, -t * l)], .0055, 8), 'mn_copperz')
    if chase:
        for s in (-1, 1): P = [(x * .74, z * .74 + .004) for x, z in O[:16]] + [(-hw[3] * .66, -l * .20), (0, -l * .245), (hw[3] * .66, -l * .20)]; v, f = plate([P], .006, .0025, 2); g.add((v, f), 'mn_chased', (loc(o - .001, 0, 0) if s > 0 else loc(-o + .001, 0, 0) @ sc(-1, 1, 1)) @ PX, uv=v[:, :2] * 2.6)
    return g
def bracket(g, s, x, y, z, dy, dz):
    """Round bearing plate over shoulder or hip with a small lobe for the pinion, held by three screws."""
    A = [(.070 * cos(a), .070 * sin(a)) for a in np.linspace(0, TAU, 40)] + [(dy + .030 * cos(a), dz + .030 * sin(a)) for a in np.linspace(0, TAU, 24)]; H = []
    for p in sorted(set(A)):      # convex outline around both circles
        while len(H) > 1 and (H[-1][0] - H[-2][0]) * (p[1] - H[-2][1]) - (H[-1][1] - H[-2][1]) * (p[0] - H[-2][0]) <= 0: H.pop()
        H.append(p)
    U_ = []
    for p in sorted(set(A), reverse=True):
        while len(U_) > 1 and (U_[-1][0] - U_[-2][0]) * (p[1] - U_[-2][1]) - (U_[-1][1] - U_[-2][1]) * (p[0] - U_[-2][0]) <= 0: U_.pop()
        U_.append(p)
    plate2(g, plate([H[:-1] + U_[:-1]], .006, .0018, 2), loc(s * x if s > 0 else -x - .006, y, z) @ PX, 'mn_guil'); g.add(tube([(s * (x - .05), y, z), (s * x, y, z)], .016, 12), 'steel')
    for a in (2.3, 3.7, 5.2): g.add(screw(.0062, .004), 'bluesteel', loc(s * (x + .006), y + .0625 * cos(a), z + .0625 * sin(a)) @ ry(s * rad(90)))
def rosette(g, M, r=.016): g.add(lathe([(r, 0), (r * 1.02, .002), (r * .86, .005), (r * .80, .0035)], 24), 'gold', M); g.add(ball(r * .78, 16, (0, 0, .001), .5), 'mn_rubyc', M)
def deermeshes():
    m = {}; B = BODY; S2 = lambda s, a: (a, TAU - a)[s < 0]
    # ---- chest
    g = GeoU(); B.core(g, -.02, .467, 'brassdark', -.006); wave = lambda a: .012 * cos(2 * a)
    for i, y in enumerate((-.112, -.070, -.028)): B.shell(g, y, y + .050, 0, TAU, 'mn_rose', .008, -.012 + .002 * i, nu=34, nv=5, r=.008)      # overlapping bands at the waist
    B.shell(g, .020, .425, -.62, .62, 'mn_chased', nu=22, nv=26, seam=lambda a: .010 * cos(a * 2.4)); B.shell(g, .425, .4695, 0, TAU, 'mn_rose', .008, nu=26, nv=6, r=.008)
    for s in (-1, 1): a0, a1 = sorted((S2(s, .66), S2(s, 1.98))); B.shell(g, .020, .420, a0, a1, 'mn_brushy' if False else 'mn_chased', nu=22, nv=26)
    B.shell(g, .020, .418, 2.02, TAU - 2.02, 'mn_champ', nu=22, nv=20)
    for y in np.arange(.045, .42, .034):      # rivets along the seams
        for a in (.64, 2.0):
            for s in (-1, 1): g.add(ball(.0042, 8, squash=.6), 'steel', B.M(y, S2(s, a), .003))
    for s in (-1, 1):
        bracket(g, s, .186, .27, .70, .046, .070); M = B.M(.128, S2(s, 1.40), .008); g.add(lathe([(.044, -.006), (.046, .004), (.050, .010), (.055, .011), (.058, .007), (.059, -.006)], 48), 'gold', M); g.add(disc(.045, .003, .0005, 40), 'navy', M); g.add(tube([(x, y, .0065) for x, y, _ in spiral(.041, 6.2, 150, 0, .16)], .0017, 5), 'bluesteel', M); g.add(ball(.0085, 12, squash=.8), 'gold', M @ loc(0, 0, .004)); g.add(ball(.0045, 10), 'gemruby', M @ loc(0, 0, .011))
        for a in np.linspace(0, TAU, 6, endpoint=False): g.add(screw(.0036, .0024), 'steel', M @ loc(.0545 * cos(a), .0545 * sin(a), .0105))
        F = lambda y, a: (y, S2(s, a)); strap(g, B, [F(y, 1.18) for y in np.linspace(.0455, -.075, 14)], .020); strap(g, B, [F(y, 1.16 + .5 * ((y - .05) / .3) ** 2) for y in np.linspace(.055, .345, 24)], .020, .0125)
        buckle(g, B.M(.045, S2(s, 1.72), .017) , .030); rosette(g, B.M(.045, S2(s, 1.17), .017)); rosette(g, B.M(.352, S2(s, 1.42), .019), .014)
    strap(g, B, [(.045, a) for a in np.linspace(0, TAU, 72, endpoint=False)], .034, closed=True); strap(g, B, [(.345 - .075 * cos(a), a) for a in np.linspace(0, TAU, 72, endpoint=False)], .036, closed=True)
    B.shell(g, .075, .215, -.70, .70, 'mn_rubyc', .008, .010, nu=22, nv=16, r=.010, k=2.); E_ = [(y, a) for y, a in [(.075, a) for a in np.linspace(-.7, .7, 14)] + [(y, .7) for y in np.linspace(.075, .215, 10)[1:]] + [(.215, a) for a in np.linspace(.7, -.7, 14)[1:]] + [(y, -.7) for y in np.linspace(.215, .075, 10)[1:-1]]]; g.add(tube([B.p(y, a, .0155) for y, a in E_], .0055, 8, True), 'gold')
    for i, (y, a) in enumerate(E_[::3]): g.add(ball(.0048, 8), 'gemice' if i % 2 else 'gold', loc(*B.p(y, a, .021)))
    t0 = B.p(.145, 0, .016)[2]; g.add(tube([(.055 * cos(a), .145, t0 + .090 * sin(a)) for a in np.linspace(0, pi, 20)], .0050, 8), 'gold'); g.add(ball(.010, 12, squash=1.4), 'gold', loc(0, .145, t0 + .100)); [g.add(disc(.013, .006, .0015, 16), 'gold', loc(s * .055, .145, t0 - .004)) for s in (-1, 1)]; m['crest'] = (0, .145, t0 + .086); m['ring'] = [(s * .040, .185, t0 + .010) for s in (-1, 1)]
    for q in m['ring']: g.add(tube([(q[0], q[1] + .010 * cos(a), q[2] + .010 * sin(a)) for a in np.linspace(0, TAU, 16, endpoint=False)], .0022, 6, True), 'mn_bell')
    m['collar'] = [tuple(B.p(.292, S2(s, .92), .034)) for s in (-1, 1)]
    for s, q in zip((-1, 1), m['collar']): g.add(tube([(q[0], q[1] + .010 * cos(a), q[2] + .010 * sin(a)) for a in np.linspace(0, TAU, 16, endpoint=False)], .0022, 6, True), 'mn_bell'); g.add(tube([tuple(B.p(.292, S2(s, .92), .008)), (q[0], q[1], q[2] - .010)], .0036, 8), 'gold')
    m['chest'] = g.mesh('DeerChest', 40)
    # ---- rump
    g = GeoU(); B.core(g, -.467, -.085, 'brassdark', -.006); B.shell(g, -.425, -.085, -.62, .62, 'mn_chased', nu=22, nv=24, seam=lambda a: -.008 * cos(a * 2.4)); B.shell(g, -.4695, -.425, 0, TAU, 'mn_rose', .008, nu=26, nv=6, r=.008); B.shell(g, -.420, -.085, 2.02, TAU - 2.02, 'mn_champ', nu=22, nv=18)
    for s in (-1, 1):
        a0, a1 = sorted((S2(s, .66), S2(s, 1.98))); B.shell(g, -.420, -.085, a0, a1, 'mn_chased', nu=22, nv=24); bracket(g, s, .196, -.27, .74, -.052, .066); strap(g, B, [(y, S2(s, 1.18)) for y in np.linspace(-.080, -.415, 26)], .020); rosette(g, B.M(-.335, S2(s, .62), .017), .015); M = B.M(-.150, S2(s, 1.02), .010); g.add(lathe([(.020, -.004), (.021, .004), (.016, .008), (.010, .008), (.010, .02), (0, .02)], 24), 'gold', M)
    strap(g, B, [(-.335 + .045 * cos(a), a) for a in np.linspace(0, TAU, 72, endpoint=False)], .030, closed=True); strap(g, B, [(y, 0) for y in np.linspace(-.085, -.30, 16)], .024, .0125); buckle(g, B.M(-.18, 0, .019) @ rz(rad(90)), .024)
    for y in np.arange(-.41, -.09, .034):
        for a in (.64, 2.0):
            for s in (-1, 1): g.add(ball(.0042, 8, squash=.6), 'steel', B.M(y, S2(s, a), .003))
    P = catm([(0, -.455, .82), (0, -.500, .845), (0, -.530, .815), (0, -.535, .765)], 6); g.add(tube(P, np.interp(np.arange(len(P)), [0, 8, len(P) - 1], [.020, .030, .004]), 12), 'mn_antler'); m['hip'] = [tuple(B.p(-.300, S2(s, .34), .046)) for s in (-1, 1)]
    for s, q in zip((-1, 1), m['hip']): g.add(tube([(q[0], q[1] + .010 * cos(a), q[2] + .010 * sin(a)) for a in np.linspace(0, TAU, 16, endpoint=False)], .0022, 6, True), 'mn_bell'); g.add(tube([tuple(B.p(-.300, S2(s, .34), .008)), (q[0], q[1], q[2] - .010)], .0036, 8), 'gold')
    m['rump'] = g.mesh('DeerRump', 40)
    # ---- wheels, key, bells
    g = GeoU(); plate2(g, gear(.054, 24, .007, 5, b=.0014), loc(), 'mn_brushy', 'gold'); pin(g, loc(0, 0, .007), .014, .007, 'bluesteel'); m['gear'] = g.mesh('DeerGear'); g = GeoU(); plate2(g, gear(.018 * 1.5, 12, .008, 0, b=.0014), loc(), 'mn_steelz', 'steel'); pin(g, loc(0, 0, .008), .008, .005, 'steel'); m['pinion'] = g.mesh('DeerPinion'); g = GeoU(); g.add(lathe([(0, 0), (.0085, 0), (.0085, .030), (.0065, .032), (0, .032)], 14), 'steel')
    for s in (-1, 1): g.add(tube([(s * (.0215 + .0165 * cos(a)), 0, .044 + .0135 * sin(a)) for a in np.linspace(0, TAU, 22, endpoint=False)], .0050, 8, True), 'gold')
    g.add(box(.018, .009, .020, .003, (0, 0, .038)), 'gold'); m['key'] = g.mesh('WindKey'); m['bell'] = bellmesh()
    # ---- neck: six bands that slide over each other
    for i in range(NECK):
        u = i / (NECK - 1); rx_, ry_ = .086 - .038 * u ** .8, .132 - .068 * u ** .75; g = GeoU(); R = [(.90, -.020), (1.02, -.016), (1.075, -.008), (1.09, .002), (1.07, .010), (1.035, .013), (1.02, .016), (.985, .040), (.955, .062), (.93, .078), (.80, .080)]; n = 40; v = []; uv = []
        for k, z in R:
            for a in np.linspace(0, TAU, n + 1): v.append((k * rx_ * cos(a), k * ry_ * sin(a) * (1 + .10 * (sin(a) < 0)), z)); uv.append((a * .085 * 2.4, z * 2.4 + i * .17))
        w = n + 1; g.add((np.array(v), [[j * w + q, j * w + q + 1, (j + 1) * w + q + 1, (j + 1) * w + q] for j in range(len(R) - 1) for q in range(n)]), 'mn_champ' if i in (1, 4) else 'mn_chased', uv=uv)
        for s in (-1, 1): pin(g, loc(s * rx_ * 1.07, 0, .003) @ ry(s * rad(90)), .0085, .005, 'bluesteel')
        for a in np.linspace(0, TAU, 14, endpoint=False): g.add(ball(.0032, 6), 'gold', loc(1.092 * rx_ * cos(a), 1.092 * ry_ * sin(a) * (1 + .10 * (sin(a) < 0)), .002))
        m[f'neck{i}'] = g.mesh(f'DeerNeck{i}', 40)
    # ---- head
    g = GeoU(); H = HEAD; H.core(g, -.068, .224, 'brassdark', -.004, 30, 34); H.shell(g, -.066, .150, -1.55, 1.55, 'mn_chased', .0055, nu=26, nv=22, r=.006, R=.05, k=3.2); H.shell(g, -.050, .150, 1.60, TAU - 1.60, 'mn_rose', .0055, nu=20, nv=18, r=.006, R=.05, k=3.2); H.shell(g, .152, .225, 0, TAU, 'mn_brushy', .0045, nu=22, nv=10, r=.006, R=.035)
    for s in (-1, 1):
        M = H.M(.036, S2(s, 1.33), .0045); g.add(ball(.0205, 26, (0, 0, .0010), .80), 'mn_eye', M); g.add(ball(.0118, 18, (0, 0, .0108), .60), 'black', M); g.add(ball(.0022, 8, (.0045, .0050, .0175)), 'white', M); g.add(tube(ring_pts(.0214, 30, .003), .0034, 8, True), 'gold', M); P = [tuple(H.p(.036 + .031 * sin(a), S2(s, 1.33 - .54 * cos(a)), .010)) for a in np.linspace(-1.2, 1.2, 12)]; g.add(tube(P, np.interp(np.linspace(-1, 1, 12), [-1, 0, 1], [.0015, .0045, .0015]), 8), 'gold')
        g.add(ball(.0062, 10, squash=.5), 'black', H.M(.212, S2(s, 1.05), .003)); g.add(tube([tuple(H.p(y, S2(s, 1.98 - .5 * (y > .19) * (y - .19) / .03), .006)) for y in np.linspace(.155, .215, 9)], .0016, 6), 'black')
        e0 = np.array((s * .040, -.036, .036)); ax = np.array((s * .80, -.34, .50)); ax /= np.linalg.norm(ax); sd = np.cross(ax, (0, 1, .25)); sd /= np.linalg.norm(sd); up = np.cross(sd, ax)
        for off, k, mt in ((0, 1., 'mn_rose'), (.0035, .78, 'mn_chased')): g.add(sheet(lambda u, v, k=k, off=off: tuple(e0 + ax * .092 * (v * k + (1 - k) * .4) + sd * (2 * u - 1) * s * .026 * k * sin(pi * min(v * .86 + .14, 1)) ** .8 + np.array(up) * s * (-1) * ((2 * u - 1) ** 2 * .014 * (1 - v) - off)), 10, 14, .0028), mt, uv=[(q % 11 / 11 * .15, q // 11 / 15 * .3) for q in range(2 * 11 * 15)])
        pin(g, H.M(-.020, S2(s, 1.62), .005), .0085, .005, 'bluesteel')
        # antlers of worn gold with a burr at the root
        X = [(.022, -.028, .052), (.045, -.070, .115), (.100, -.128, .195), (.158, -.128, .290), (.172, -.062, .385), (.140, .022, .455)]; Mb = [(s * a, b, c) for a, b, c in catm(X, 8)]; n = len(Mb); rr = np.interp(np.arange(n), [0, 3, n * .6, n - 1], [.0175, .0140, .0115, .0045]); rr = [r * (1 + .16 * noise.noise(V((p[0] * 60, p[1] * 60, p[2] * 60)))) for r, p in zip(rr, Mb)]; g.add(tube(Mb, rr, 10), 'mn_antler'); g.add(tube([(s * .024 + .0175 * cos(a), -.031 + .0175 * sin(a), .058 + .004 * sin(5 * a)) for a in np.linspace(0, TAU, 22, endpoint=False)], .0045, 7, True), 'mn_antler')
        for i, mid, tip, r in ((4, (.050, .015, .120), (.040, .085, .175), .0095), (12, (.115, -.055, .245), (.092, .010, .300), .0090), (19, (.200, -.165, .330), (.232, -.190, .405), .0090), (27, (.208, -.080, .430), (.238, -.055, .505), .0085), (33, (.165, .000, .480), (.182, .040, .545), .0070), (37, (.122, .050, .480), (.086, .085, .500), .0060)):
            p = Mb[min(i, n - 1)]; c = catm([p, (s * mid[0], mid[1], mid[2]), (s * tip[0], tip[1], tip[2])], 7); g.add(tube(c, [q * (1 + .12 * noise.noise(V((z[0] * 70, z[1] * 70, z[2] * 70)))) for q, z in zip(np.interp(np.arange(len(c)), [0, len(c) - 1], [r, .0022]), c)], 8), 'mn_antler')
        strap(g, H, [(y, S2(s, 1.98 - .22 * (y / .12))) for y in np.linspace(-.022, .118, 16)], .013, .0065, th=.004, step=.010); rosette(g, H.M(-.022, S2(s, 1.42), .010), .012); M = H.M(.120, S2(s, 1.76), .010); g.add(tube(ring_pts(.0105, 18, .002), .0022, 6, True), 'mn_bell', M)
    strap(g, H, [(-.022 + .008 * cos(a), a) for a in np.linspace(0, TAU, 44, endpoint=False)], .014, .0065, True, .004, .010); strap(g, H, [(.120, a) for a in np.linspace(0, TAU, 36, endpoint=False)], .014, .0065, True, .004, .010); buckle(g, H.M(.045, S2(-1, 1.6), .0105) @ rz(rad(90)), .016) if False else None; rosette(g, H.M(.040, 0, .005), .012); m['bit'] = [tuple(H.p(.120, S2(s, 1.76), .012)) for s in (-1, 1)]; m['head'] = g.mesh('DeerHead', 40)
    # ---- legs
    m['fu'] = links(.31, .050, .026, .030, .026, .008, chase=True, face='mn_legz').mesh('LegFU'); m['fl'] = links(.28, .0235, .0165, .0125, .008, .007, slot=False, face='mn_copperz').mesh('LegFL'); m['ru'] = links(.21, .074, .036, .050, .032, .009, chase=True, face='mn_legz').mesh('LegRU'); m['rs'] = links(.22, .034, .022, .025, .016, .006, face='mn_copperz').mesh('LegRS'); m['rl'] = links(.27, .021, .0165, .0125, .0, .013, single=True, slot=False, face='mn_legz').mesh('LegRL')
    g = GeoU(); g.add(tube([(0, 0, .0), (0, .012, -.040)], [.011, .013], 12), 'mn_copperz'); g.add(tube([(.0155 * cos(a), .012 + .019 * sin(a), -.042 + .003 * sin(a)) for a in np.linspace(0, TAU, 20, endpoint=False)], .0042, 8, True), 'gold')
    for s in (-1, 1): g.add(move(lathe([(0, -.056), (.0150, -.056), (.0165, -.052), (.0135, -.020), (.0090, 0), (0, .002)], 18), loc(s * .0115, .020, -.040) @ rx(rad(-14)) @ sc(.80, 1.65, 1)), 'mn_antler' if False else 'brassdark')
    m['hoof'] = g.mesh('DeerHoof', 40); return m
def cyc(K, n=240):
    """A closed curve through (phase, value) keys, rounded, as a function of phase."""
    x = np.arange(n) / n; y = np.interp(x, [k[0] for k in K], [k[1] for k in K], period=1.); k = np.exp(-(np.arange(-24, 25) / 9.) ** 2 / 2); k /= k.sum(); y = np.convolve(np.r_[y[-24:], y, y[:24]], k, 'valid'); return lambda p: float(np.interp((p % 1.) * n, np.arange(n + 1), np.r_[y, y[0]]))
GF = [cyc(q) for q in (((0, .98), (.18, .38), (.36, -.55), (.50, -.62), (.66, .12), (.82, .92)), ((0, -.10), (.18, -.04), (.36, -.12), (.50, -.95), (.66, -1.85), (.82, -1.30)), ((0, -.10), (.18, .25), (.36, .05), (.50, -.65), (.66, -.75), (.82, -.50)))]
GR = [cyc(q) for q in (((0, 1.18), (.20, .66), (.42, -.22), (.56, -.16), (.75, .74)), ((0, -.75), (.20, -.72), (.42, -.28), (.56, -1.05), (.75, -1.50)), ((0, .46), (.20, .50), (.42, .10), (.56, .85), (.75, 1.25)), ((0, -.10), (.20, .20), (.42, -.75), (.56, -.80), (.75, -.30)))]
PER = 15.      # frames of one gallop stride
_G = {}
def gait(f, ph, g):
    """Pose of one reindeer: joint angles of the four legs (front left, front right, rear left, rear right), bob, pitch, bend of the waist, nod. g 0 stands, 1 gallops."""
    key = (round(f * 4), round(ph * 1000))
    if key in _G: return _G[key]
    w = f / PER + ph; paw = max(0, sin(f * TAU / 26. + ph * 9)) ** 2 * (1 if ph in (0., .32) else 0); mx = lambda R, A: [r * (1 - g) + a * g for r, a in zip(R, A)]; F = [mx(q, [c(w + o) for c in GF]) for q, o in (((.03 + .62 * paw, -.05 - 1.25 * paw, -.4 * paw), .50), ((.02, -.04, .02), .61))]; R = [mx(q, [c(w + o) for c in GR]) for q, o in (((.46, -1.02, .60, -.04), 0.), ((.40, -.96, .60, -.04), .10))]
    zf = [LEG['f'][0][2] - .31 * cos(a) - .28 * cos(a + b) - .096 * cos(a + b + c) for a, b, c in F]; zr = [LEG['r'][0][2] - .21 * cos(a) - .22 * cos(a + b) - .27 * cos(a + b + c) - .096 * cos(a + b + c + d) for a, b, c, d in R]; foot = -min(zf + zr); gather = cos(TAU * (w - .02)); _G[key] = (F + R, foot, .035 * sin(TAU * w + .9) * g, .085 * sin(TAU * w + .3) * g, (.13 * gather + .02) * g, g * (.05 + .15 * sin(TAU * w + 1.9)) + (1 - g) * (.03 * sin(f / 9. + ph * 9)) - rad(12) * ease(f / FPS, T['launch'] + .05, T['launch'] + .35) * (1 - ease(f / FPS, T['takeoff'] + .05, T['takeoff'] + .5))); return _G[key]      # they throw their heads up on the climb
def neckjoint(i, nd): return (loc(*NB) @ rx(rad(-36) - nd / NECK)) if i == 0 else (loc(0, 0, STEP) @ rx(rad(4.2) - nd / NECK))
def headjoint(nd): return loc(0, 0, STEP + .030) @ rx(rad(-9) + nd * .55) @ loc(0, .028, .012)
def headM(nd):
    M = loc()
    for i in range(NECK): M = M @ neckjoint(i, nd)
    return M @ headjoint(nd)
def swing(f, ph, g, k): return g * (.42 * sin(TAU * (f / PER * k + ph)) + .16 * sin(TAU * (f / PER * 2.3 + ph * 3))) + (1 - g) * .05 * sin(f / 5. + ph * 20)
TEAM = ((1.80, -.255, .0), (1.80, .255, .14), (3.20, -.235, .32), (3.20, .235, .49))
def team():
    f0, f1 = int(t2f(T['launch'] - 1.25)), F_OUT[0]; g01 = lambda f: ease(f / FPS, T['launch'] - .10, T['launch'] + .22); objs = []; air = lambda f: lin(f / FPS, T['takeoff'] - .15, T['takeoff'] + .10)
    def P(n, d, M=None, par=None): o = put(n, d, M, par); objs.append(o); return o
    shake = lambda f: .012 * sin(f * 2.1) * lin(f / FPS, T['launch'], T['launch'] + .1) * (1 - air(f)); sway = lambda f: rad(2.2) * sin(f / 9.) * air(f)
    pose = lambda f, a, x=0., bob=0., roll=0.: loc(0, 0, zlift(f)) @ W.M(sq(f) + a, roll) @ loc(x, 0, bob); sl = lambda f: pose(f, 0, 0, .012 * sin(f / 5.) * air(f), sway(f) + shake(f)) @ rx(.012 * sin(f * 1.7) * lin(f / FPS, T['launch'], T['launch'] + .1) * (1 - air(f)) + .02 * sin(f / 7.) * air(f))
    root = P('SleighRoot', None); anim(root, sl, f0, f1); P('Sleigh', sleighmesh(), None, root); lan = lanternmesh(); fl = flamemesh()
    for s in (-1, 1):
        lq = lambda f, s=s: .10 * sin(f / 4.1 + s) * (air(f) + .3) + .05 * sin(f / 2.3); LM = loc(s * .345, .745, .865); o = P('Lantern', lan, None, root); anim(o, lambda f, LM=LM, lq=lq: LM @ rx(lq(f)) @ ry(lq(f + 9) * .6), f0, f1); q = P('LanternFlame', fl, None, o); flicker(q, loc(0, 0, -.118), .070, f0, f1, 3 + s)
    m = deermeshes(); DR = []; r90 = lambda s: ry(s * rad(90)); hang = [(.345 - .075 * cos(a), a) for a in (.95, 1.45, 2.05, 2.65, TAU - .95, TAU - 1.45, TAU - 2.05, TAU - 2.65)]
    for j, (a, x, ph) in enumerate(TEAM):
        G_ = lambda f, ph=ph: gait(f, ph, g01(f)); md = lambda f, a=a, x=x, G_=G_: pose(f, a, x, G_(f)[1] * (1 - air(f)) + G_(f)[2] * (.35 + .65 * air(f)), sway(f - 4)) @ rx(G_(f)[3]); r = P('Deer', None); anim(r, md, f0, f1); DR.append((md, G_, a, x)); P('DeerChest', m['chest'], None, r); rp = P('DeerRump', m['rump'], None, r); anim(rp, lambda f, G_=G_: hinge(WAIST, (1, 0, 0), G_(f)[4]), f0, f1); par = r
        for i in range(NECK): n = P('DeerNeck', m[f'neck{i}'], None, par); anim(n, lambda f, i=i, G_=G_: neckjoint(i, G_(f)[5]), f0, f1); par = n
        anim(P('DeerHead', m['head'], None, par), lambda f, G_=G_: headjoint(G_(f)[5]), f0, f1)
        for i, (s, kind) in enumerate(((-1, 'f'), (1, 'f'), (-1, 'r'), (1, 'r'))):
            c = LEG[kind]; (lx, ly, lz), ln = c[0], c[1:]; par = r if kind == 'f' else rp; ms = ('fu', 'fl', 'hoof') if kind == 'f' else ('ru', 'rs', 'rl', 'hoof'); B0 = loc(s * lx, ly, lz) @ ry(s * rad(4))
            for k, n in enumerate(ms): o = P('Leg', m[n], None, par); Bk = B0 if k == 0 else loc(0, 0, -ln[k - 1]); anim(o, lambda f, Bk=Bk, i=i, k=k, G_=G_: Bk @ rx(G_(f)[0][i][k]), f0, f1); par = o
            wx, dy, dz, w = (.192, .046, .070, .9) if kind == 'f' else (.202, -.052, .066, .75); th = (lambda f, w=w: TAU * w * (f / FPS)); par = r if kind == 'f' else rp; k = hypot(dy, dz) / .081; anim(P('DeerGear', m['gear'], None, par), lambda f, s=s, wx=wx, ly=ly, lz=lz, th=th: loc(s * wx, ly, lz) @ r90(s) @ rz(th(f)), f0, f1); anim(P('DeerPinion', m['pinion'], None, par), lambda f, s=s, wx=wx, ly=ly, lz=lz, dy=dy, dz=dz, k=k, th=th: loc(s * wx, ly + dy / k, lz + dz / k) @ r90(s) @ rz(-2 * th(f) + .13), f0, f1)
        for s in (-1, 1): KM = BODY.M(-.150, 1.02 if s > 0 else TAU - 1.02, .024); anim(P('WindKey', m['key'], None, rp), lambda f, KM=KM, s=s: KM @ rz(s * TAU * .55 * f / FPS), f0, f1)
        for i, (y, an) in enumerate(hang): p = BODY.p(y, an, .020); q = (i * .37 + ph) % 1; anim(P('Bell_', m['bell'], None, r), lambda f, p=p, q=q, y=y: loc(*p) @ rx(swing(f, q, g01(f), 1.)) @ ry(swing(f, q + .3, g01(f), .7) * .6), f0, f1)
        anim(P('Bell_', m['bell'], None, r), lambda f, ph=ph: loc(*m['crest']) @ rx(swing(f, ph, g01(f), 1.) * 1.2) @ sc(1.25), f0, f1)
    # reins of leather, traces
    rod = Geo().add(ribbon([(0, 0, 0), (0, 1, 0)], [(1, 0, 0), (1, 0, 0)], .014, .004), 'mn_leather').mesh('Rein'); rodg = Geo().add(tube([(0, 0, 0), (0, 1, 0)], .0105, 10), 'mn_brushy').add(tube([(0, 0, 0), (0, .06, 0)], .015, 10), 'mn_bell').add(tube([(0, .94, 0), (0, 1, 0)], .015, 10), 'mn_bell').mesh('Shaft')
    def line(pa, pb, sag, n, me, name):
        for i in range(n):
            def M_(f, i=i): a, b = V(pa(f)), V(pb(f)); p = lambda u: a.lerp(b, u) + V((0, 0, -sag * (1 + .45 * sin(f / PER * TAU - 5. * u)) * 4 * u * (1 - u))); return dirM(p(i / n), p((i + 1) / n))
            anim(P(name, me), M_, f0, f1)
    for i, (md, G_, a, x) in enumerate(DR):
        o = -1 if x < 0 else 1
        for k, s in enumerate((-1, 1)):
            on = lambda key, md=md, k=k: (lambda f: md(f) @ V(m[key][k])); ring, col = on('ring'), on('collar'); hip = lambda f, md=md, k=k, G_=G_: md(f) @ hinge(WAIST, (1, 0, 0), G_(f)[4]) @ V(m['hip'][k]); bit = lambda f, md=md, k=k, G_=G_: md(f) @ headM(G_(f)[5]) @ V(m['bit'][k])
            back = (lambda f, o=o, s=s: sl(f) @ V((o * .13 + s * .03, .70, .797))) if i < 2 else on('collar', DR[i - 2][0])
            for pa, pb, sag, n in ((back, hip, .030, 9), (hip, ring, .004, 4), (ring, col, 0., 2), (col, bit, .022, 6)): line(pa, pb, sag, n, rod, 'Rein')
        side = lambda f, md=md, s=-o: md(f) @ V((s * .108, .06, .66)); line((lambda f, o=o: sl(f) @ V((o * .10, .60, .406))) if i < 2 else (lambda f, b=DR[i - 2][0], s=-o: b(f) @ V((s * .108, .10, .66))), side, .0, 1, rodg, 'Shaft')
    for o in objs:
        if o.data: show(o, f0, f1 + 1)
    # one warm key on the lantern side, one cool rim on the far side. The lens is on the left of the team.
    fade = lambda f: lin(f / FPS, T['launch'] - 1., T['launch'] - .6)
    for n, p, q, sx, sy, col, e0, e1 in (('TeamLight', (-2.1, 3.5, 2.8), (0, 1.9, .62), 1.7, 4.6, (1., .67, .36), 110, 350), ('TeamRim', (2.1, 1.7, 2.7), (0, 1.9, .75), .7, 4.8, (.44, .43, 1.), 80, 560)):
        l = D.lights.new(n, 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y = sx, sy; l.energy = 1; l.color = col; o = put(n, l, None, root); p, q = V(p), V(q); d = (q - p).normalized(); Z_ = -d; Y_ = (V((0, 1, 0)) - Z_ * Z_.y).normalized(); X_ = Y_.cross(Z_); o.matrix_local = Matrix(((X_.x, Y_.x, Z_.x, p.x), (X_.y, Y_.y, Z_.y, p.y), (X_.z, Y_.z, Z_.z, p.z), (0, 0, 0, 1))); o.visible_camera = False; glow(o, lambda f, e0=e0, e1=e1: (e0 + (e1 - e0) * lin(f / FPS, T['launch'] + .2, T['takeoff'])) * fade(f) * (1 - lin(f, f1 - 5, f1)), f0, f1 + 1)
    b = bulb((-.345, .745, .775), 5, (1., .52, .20), .02, 'LanternPool', root); glow(b, lambda f: 5 * fade(f) * (1 + .22 * noise.noise(V((f * .31, 0, 0)))), f0, f1); return sl
def lanternmesh():
    """Small glazed lantern, hangs from z 0, the flame stands at z -.118."""
    g = Geo(); g.add(tube([(.010 * cos(a), 0, -.010 + .010 * sin(a)) for a in np.linspace(0, TAU, 16, endpoint=False)], .0028, 7, True), 'mn_bell'); g.add(lathe([(.044, -.052), (.046, -.049), (.034, -.036), (.016, -.027), (.014, -.022), (.008, -.018), (0, -.017)], 6), 'gold'); g.add(lathe([(0, -.142), (.030, -.142), (.036, -.138), (.036, -.132), (.043, -.129), (.043, -.123), (.012, -.120), (.010, -.116), (0, -.116)], 6), 'gold')
    for k in range(6): a = TAU * k / 6; c, s = cos(a), sin(a); g.add(tube([(.039 * c, .039 * s, -.125), (.040 * c, .040 * s, -.052)], .0026, 6), 'gold'); g.add(ball(.0048, 8), 'gemruby', loc(.040 * c, .040 * s, -.050))
    g.add(ball(.006, 8, (0, 0, -.146)), 'gold'); g.add(tube([(0, 0, -.118), (0, 0, -.108)], .0016, 5), 'black'); return g.mesh('Lantern')
def trail():
    """Snow dust from runners and hooves, and a short trail of sparks behind the runners."""
    rng = np.random.default_rng(5); r = random.Random(5); dur = F_OUT[0] / FPS - T['launch']; vel = lambda f: (W.at(sq(f + .5)) - W.at(sq(f - .5))) * FPS
    def cloud(n, hoof, keep, up, life, size, spread, tpow=1.):
        out = []
        for i in range(n):
            t = T['launch'] + .02 + dur * r.random() ** tpow; f = t * FPS; sv = vel(f); fly = lin(t, T['takeoff'], T['takeoff'] + .2)
            if r.random() < hoof: a, x, ph = r.choice(TEAM); q = V((x + r.choice((-1, 1)) * .16 + r.gauss(0, .03), r.choice((-.42, .40)) + r.gauss(0, .10), .03 + .22 * fly * r.random()))
            else: a = 0; q = V((r.choice((-1, 1)) * .30 + r.gauss(0, .018), -.95 + 1.3 * r.random() ** 2.2, .02))
            M = W.M(sq(f) + a); u = M.to_3x3(); p = M @ q; w = u @ V((r.gauss(0, spread), r.gauss(0, spread * .6), abs(r.gauss(up * (1 - .6 * fly), spread * .7)))); k = r.uniform(*keep); out.append((*p, *(np.array(w) + sv * k), t, r.uniform(*life), r.uniform(*size) * (1.8 if r.random() < .06 else 1)))
        return np.array(out)
    A = cloud(16000, .50, (.74, .99), .8, (.35, 1.15), (.0032, .0098), .40); swarm('SnowDust', crumb('mn_dust', 'DustFlake', 2), A[:, :3], A[:, 3:6], A[:, 6], A[:, 7], A[:, 8], -1.3, 1.6, t2f(T['launch']), F_OUT[0] + 20, 1); A = cloud(5200, 0., (.70, .97), .30, (.22, .85), (.0038, .0105), .30); swarm('Sparks', flakemesh('mn_spark', 'SparkFlake', 5, .4), A[:, :3], A[:, 3:6], A[:, 6], A[:, 7], A[:, 8], -1.0, 1.2, t2f(T['launch']), F_OUT[0] + 14, 2)
def settle():
    """Snow that is shaken off when heavy parts lock."""
    r = random.Random(9); A = []; t0 = T['tower0']
    def ring(t, n, h, z, out=.5, dz=.0):
        for i in range(n): a = r.random() * TAU; k = max(abs(cos(a)), abs(sin(a))); q = min(1 / k, 1.16); A.append((h * q * cos(a), h * q * sin(a), z + r.random() * .04, cos(a) * abs(r.gauss(out, .25)), sin(a) * abs(r.gauss(out, .25)), r.gauss(.25, .25) + dz, t + r.random() * .10, r.uniform(.6, 1.35), r.uniform(.006, .017)))
    ring(t0 + .36, 500, 2.2, .10, .7, .5); ring(t0 + .55, 420, 1.28, .10, .9, .4); ring(t0 + .56, 420, 1.24, 1.34, .35); ring(t0 + 1.0, 380, 1.24, 1.38, .3); ring(t0 + 1.27, 520, 1.05, 4.86, .35); ring(t0 + 1.5, 420, .66, 6.05, .3); ring(t0 + 1.52, 420, 1.28, 2.70, .3); ring(t0 + 1.67, 260, .42, 6.6, .3); ring(t0 + 1.85, 220, .24, 7.05, .3)
    for i, x in enumerate(np.linspace(Q1, L.RAMP.len, 8)):      # the ramp drops its snow when each joint is up
        t = T['ramp0'] + .09 * min(i, 6) + .72; p = W.at(x)
        for k in range(150): A.append((p[0] + r.gauss(0, .25), p[1] + r.gauss(0, .25), p[2] - .08, r.gauss(0, .25), r.gauss(0, .25), r.gauss(.1, .2), t + r.random() * .1, r.uniform(.5, 1.3), r.uniform(.006, .016)))
    A = np.array(A); swarm('ShakenSnow', crumb('mn_dust', 'ShakenFlake', 7), A[:, :3], A[:, 3:6], A[:, 6], A[:, 7], A[:, 8], -2.2, 1.1, t2f(t0), t2f(T['launch'] + .8), 3)
# ------------------------------------------------------------------ light
def lights(E):
    pol = lambda a, d, z: (d * cos(rad(a)), d * sin(rad(a)), z)
    for o in (area(pol(-166, 9., 10.5), (0, 0, 3.6), 2.2, 6., 1000, (1., .70, .40), 'Key'), area(pol(-42, 9.5, 5.), (0, 0, 3.6), .8, 7.5, 420, (1., .56, .26), 'Kick')): curves(o.data, 'energy', [560, 604], [0, o.data.energy])      # they reach the workshop, so they fade in instead of jumping on at 560
    rl = area(pol(118, 9., 9.), (0, 0, 4.5), 1.8, 8., 1050, (.36, .55, 1.), 'RimL'); a_, b_ = T['launch'] + .25, T['takeoff'] - .15; fr = [560, 604] + list(range(int(t2f(a_)) - 1, int(t2f(T['takeoff'] + 1.4)) + 2)); curves(rl.data, 'energy', fr, [0 if f == 560 else 1050 * (1 - ease(f / FPS, a_, b_) * (1 - ease(f / FPS, T['takeoff'] + .75, T['takeoff'] + 1.4))) for f in fr])      # the team flies past this lamp, so it dims while they are near; area(pol(18, 9., 8.), (0, 0, 4.5), 1.6, 8., 1200, (.36, .58, 1.), 'RimR'); area((0, -1.5, 15.), (0, 0, 0), 5., 5., 420, (.80, .88, 1.), 'Top')
    b = bulb((0, 0, .75), 16, (1, .50, .17), .12, 'PlinthLight'); glow(b, lambda f: 30 * lin(f / FPS, 32.7, 33.1), int(t2f(32.6)), int(t2f(33.2)))
    b = bulb((*W.at(6.5)[:2], 1.1), 30, (1, .50, .16), .2, 'RampLight'); glow(b, lambda f: 45 * lin(f / FPS, 33.6, 34.6), int(t2f(33.5)), int(t2f(34.7)))
W = None
def build():
    global W
    W = Way(); _SQ.clear(); _G.clear(); W.lean(); F_OUT[0] = last_seen(); materials(); materials2(); square(); drifts(); E = tower(); heralds(E); ramp(); team(); trail(); settle(); lights(E); print('INFO sleigh is shown until frame', F_OUT[0])
    dg = [o for o in (D.collections.get('midnight').objects if D.collections.get('midnight') else [])]; n = sum(len(m.polygons) for m in {o.data for o in dg if o.type == 'MESH'}); print('INFO midnight objects', len(dg), 'faces in unique meshes', n)
