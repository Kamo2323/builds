"""The mail train: viaduct that snaps up ahead of a brass engine, five wagons, steam, station.
Module coordinates of track parts: x to the right of travel, y along the line, z up with the rail top at H. warp() bends them onto L.RAIL.
Coordinates of engine and wagons: +y forward, rail top at z 0. The camera is on the left side (x < 0) from frame 604 on."""
from core import *
import look, mats, sys
H, QA, NSEG = 2.2, 4.6, 21          # height of the rails, start of the first arch, number of arches
SEG = (L.RAIL.len - QA) / NSEG
LEAD = float(os.environ.get('LEAD', '.07'))      # seconds between the click of an arch's roadway and the engine's front at its near end; the pier under it clicks BODY earlier
BODY = .17
def click(i):
    """Second at which the roadway of arch i clicks. Arches 1 and 2 are early, because the lens flies over them from frame 600 to 606."""
    return arrive(QA + i * SEG) / FPS - LEAD - {1: .12, 2: .36}.get(i, 0.)
F0, F1 = 592, 756
FS = L.T['train1'] * FPS
def TS(f):
    """Arc length of the engine's front. Same as the layout, but at the end the train coasts .42 further into the buffer instead of stopping dead."""
    return L.train_s(f) + (.42 * (1 - exp(-(f - FS) / 1.6)) if f > FS else 0.)
# ------------------------------------------------------------------ the line
_q = np.arange(-14, L.RAIL.len + 8, .05); _p = L.RAIL.p; _d0 = (_p[6] - _p[0]) / np.linalg.norm(_p[6] - _p[0]); _d1 = (_p[-1] - _p[-7]) / np.linalg.norm(_p[-1] - _p[-7])
_h = lambda q: atan2(_d0[1], _d0[0]) * max(0., 1 + q / 1.1); _back = np.cumsum([(cos(_h(-i * .05)), sin(_h(-i * .05))) for i in range(300)], axis=0) * .05
_X = np.array([_p[0] - _back[int(round(-q / .05))] if q < 0 else _p[-1] + _d1 * (q - L.RAIL.len) if q > L.RAIL.len else L.RAIL.at(q) for q in _q]); _k = np.exp(-(np.arange(-24, 25) / 7.) ** 2 / 2); _k /= _k.sum()
_X = np.stack([np.convolve(np.pad(_X[:, i], 24, 'reflect', reflect_type='odd'), _k, 'valid') for i in (0, 1)], 1); _T = np.gradient(_X, axis=0); _T /= np.linalg.norm(_T, axis=1)[:, None]
_Z = np.array([sqrt(L.rail_z(max(q, 0)) ** 2 + .03 ** 2) - 1.45 * ease(-q, .05, 2.3) for q in _q])
def at(q): return np.stack([np.interp(q, _q, a) for a in (_X[:, 0], _X[:, 1], _Z)], -1)
def tan(q): t = np.stack([np.interp(q, _q, a) for a in (_T[:, 0], _T[:, 1])], -1); return t / np.linalg.norm(t, axis=-1, keepdims=True)
def warp(v, q0):
    v = np.asarray(v, float); q = q0 + v[:, 1]; P = at(q); t = tan(q); z = v[:, 2]; lo = np.maximum(P[:, 2] - .45, .02)
    return np.stack([P[:, 0] + t[:, 1] * v[:, 0], P[:, 1] - t[:, 0] * v[:, 0], np.where(z > H - .45, P[:, 2] - H + z, z / (H - .45) * lo)], 1)
def pose(q, x=0., z=0.):
    """Matrix on the line, y along the travel."""
    P = at(q); t = tan(q); return Matrix(((t[1], t[0], 0, P[0] + t[1] * x), (-t[0], t[1], 0, P[1] - t[0] * x), (0, 0, 1, z), (0, 0, 0, 1)))
_fr = np.arange(F0, F1, .1); _s = np.array([TS(f) for f in _fr])
def arrive(q): return float(np.interp(q, _s, _fr))
# ------------------------------------------------------------------ small tools
def sweep(P, u0, u1, n=10):
    """Closed profile [(x, z)] counterclockwise seen along +y, pulled along y."""
    P = np.array(P, float); m = len(P); U = np.linspace(u0, u1, n + 1); v = np.concatenate([np.c_[P[:, 0], np.full(m, u), P[:, 1]] for u in U])
    return v, [[i * m + j, (i + 1) * m + j, (i + 1) * m + (j + 1) % m, i * m + (j + 1) % m] for i in range(n) for j in range(m)] + [list(range(m)), [n * m + j for j in range(m)][::-1]]
def rp(x0, x1, z0, z1, b=.01): return [(x0 + b, z0), (x1 - b, z0), (x1, z0 + b), (x1, z1 - b), (x1 - b, z1), (x0 + b, z1), (x0, z1 - b), (x0, z0 + b)]
def flat(x, y, z, s=-1):
    """Puts a plate drawn in (a, b) upright: a along the line, b up, thickness toward s (-1 is left, the camera side)."""
    return Matrix(((0, 0, s, x), (1, 0, 0, y), (0, 1, 0, z), (0, 0, 0, 1)))
def front(x, y, z): return Matrix(((-1, 0, 0, x), (0, 0, 1, y), (0, 1, 0, z), (0, 0, 0, 1)))      # plate faces +y
def along(x, y, z, s=1): return Matrix(((1, 0, 0, x), (0, 0, s, y), (0, 1, 0, z), (0, 0, 0, 1)))      # axis of a lathe along y
def side(x, y, z, s=-1): return Matrix(((0, 0, s, x), (1, 0, 0, y), (0, 1, 0, z), (0, 0, 0, 1)))      # axis of a lathe along x
def rect(a, b, n=1, r=0.):
    if r: return [(sx * (a / 2 - r) + r * cos(w), sy * (b / 2 - r) + r * sin(w)) for sx, sy, w0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)) for w in [rad(w0 + 22.5 * i) for i in range(5)]]
    return [(-a / 2, -b / 2), (a / 2, -b / 2), (a / 2, b / 2), (-a / 2, b / 2)]
def shift(P, x, y): return [(p[0] + x, p[1] + y) for p in P]
def hoop(r, w, n=32, k=6): return tube([(r * cos(TAU * i / n), r * sin(TAU * i / n), 0) for i in range(n)], w, k, True)
def drift(x0, x1, y0, y1, z, h, seed=0, nu=6, nv=24, amp=.55):
    """Heap of snow with an uneven rim."""
    def fn(u, v): e = min(u, 1 - u) * 2; w = min(v, 1 - v) * 2 * nv / 6; k = min(e, 1) ** .45 * min(w, 1) ** .5; n = noise.noise(V((u * 1.7 + seed, v * (y1 - y0) * 5, seed * 3.1))); return (x0 + (x1 - x0) * u, y0 + (y1 - y0) * v, z + h * k * (1 + amp * n * 1.6))
    return grid(fn, nu, nv)
def curl(r, turns=1.6, w=.012, s=1, n=26):
    """Scroll of wire, thinner toward the middle."""
    P = [(s * (r * (1 - .82 * i / n)) * cos(TAU * turns * i / n) - s * r, (r * (1 - .82 * i / n)) * sin(TAU * turns * i / n), w) for i in range(n + 1)]; return tube(P, [w * (1 - .5 * i / n) for i in range(n + 1)], 6)
class Bend(Geo):
    """Geo in module coordinates that is bent onto the line."""
    def unit(s, name, q0, O):
        g = Geo(); g.v = [warp(np.vstack(s.v), q0) - O]; g.f = s.f; g.m = s.m; g.names = s.names; g.flat = s.flat; return g.mesh(name)
# ------------------------------------------------------------------ materials of this part
def side_enamel(col, deep, kind='d', k=1.):
    """Enamel whose engraving lies in the plane of the wagon sides (y, z)."""
    def f(t):
        p = t.P(); r, h = mats.wear(t, p, .025, 1.); x, y, z = t.xyz(t.obj()); y = y + x
        if kind == 'd': e = ((y + z) * 130 * k).sin() * ((y - z) * 130 * k).sin() * .5 + .5
        else: u = z * 24 * k; row = u.floor(); q = ((y * 24 * k + row * .5).frac() - .5); w = u.frac(); e = ((q * q * 4 + (w - 1) * (w - 1))._m('SQRT') * 13).sin() * .5 + .5
        c = t.mix(e * .55 + t.noise(p, 3, 3).step(.3, .75) * .45, deep, col); c = t.mix(t.ao(.05).step(.15, .8), tuple(q * .25 for q in deep), c) if mats.AO else c
        return mats.pbr(t, Base_Color=c, Metallic=.92, Roughness=.28, Normal=t.bump(e, .006 / k, .9), Coat_Weight=1., Coat_IOR=1.55, Coat_Roughness=(r * .8).clip(), Coat_Normal=t.bump(h, .0012, .5))
    return f
def lampmat(col, e, cast=1.):
    """Lamp that the object colour switches on. cast: how much stronger it lights its surroundings than it looks to the lens."""
    def f(t): x = t.n('Emission'); t.put(x, Color=col, Strength=t.xyz(S(t.nt, t.n('ObjectInfo').outputs['Color']))[0] * (cast - S(t.nt, t.n('LightPath').outputs['Is Camera Ray']) * (cast - 1)) * e); return x
    return f
S = mats.S
def steam(t):
    """Soft puff on a card that always faces the camera. The card carries the normals of a lumpy ball, so the lamps shape it like a real cloud, and its rim dissolves."""
    c = t.xyz(S(t.nt, t.n('ObjectInfo').outputs['Color'])); o = t.obj(); p = t.P(); x, y, z = t.xyz(o); n1 = t.n('TexNoise'); t.put(n1, Vector=t.pos(), Scale=2.6, Detail=5., Roughness=.60); own = t.noise(p, 1.4, 6, .66, .5); tear = t.noise(p, 3.6, 7, .72, 1.1); nc = S(t.nt, n1.outputs['Color']); nx, ny, nz = t.xyz(nc)
    r = (x * x + y * y)._m('SQRT'); q = r + (own - .5) * .8 + (nz - .5) * .9; a = (1 - q.step(-.10, .92)) * (1 - r.step(.35, .85)) * (tear.step(.30, .62) * .85 + .15 + (1 - r.step(.0, .45)) * .25).clip() * c[0]
    up = (1 - (x * x + y * y)).clip()._m('SQRT'); v = t.vec(x * .45 + (nx - .5) * 2.6, y * .75 + (ny - .5) * 2.6, up * .5 + .55); vt = t.n('VectorTransform', vector_type='NORMAL', convert_from='OBJECT', convert_to='WORLD'); t.links.new(v.k, vt.inputs[0]); N = S(t.nt, vt.outputs[0])
    d, tr, em, tp = t.n('BsdfDiffuse'), t.n('BsdfTranslucent'), t.n('Emission'), t.n('BsdfTransparent'); nzw = t.xyz(N)[2].step(-.75, .75); tint = t.mix(nzw, (.96, .80, .64), (.66, .80, .99)); t.put(d, Color=tint, Normal=N); t.put(tr, Color=tint, Normal=N); t.put(em, Color=(1., .44, .13), Strength=c[1] + c[2] * (1 - nzw)); m1, m2, ad = t.n('MixShader'), t.n('MixShader'), t.n('AddShader')
    m1.inputs[0].default_value = .35; K = t.links.new; K(d.outputs[0], m1.inputs[1]); K(tr.outputs[0], m1.inputs[2]); K(m1.outputs[0], ad.inputs[0]); K(em.outputs[0], ad.inputs[1]); K(a.k, m2.inputs[0]); K(tp.outputs[0], m2.inputs[1]); K(ad.outputs[0], m2.inputs[2]); return m2
def stone(t):
    """Carved ivory-coloured stone, waxed: warm in the light, dark in the grooves, with fine veins and tool marks."""
    p = t.P(); a = t.noise(p, 2.6, 5, .6, .8); v = t.noise(p, 1.3, 6, .62, 2.2); vein = 1 - (v - .5).abs().step(.0, .035); g = t.noise(p, 60, 3, .7); r, h = mats.wear(t, p, .34, 1.)
    c = t.mix(a.step(.3, .7), (.60, .46, .29), (.86, .75, .56)); c = t.mix(vein * .45, c, (.42, .27, .13)); c = t.mix(t.ao(.07).step(.15, .9), (.12, .065, .03), c) if mats.AO else c
    return mats.pbr(t, Base_Color=c, Roughness=r, Subsurface_Weight=.12, Subsurface_Radius=(.05, .03, .015), Subsurface_Scale=1., Coat_Weight=.35, Coat_Roughness=.22, Normal=t.bump(a * .5 + g * .22 + h * .2, .008, .6))
def edge(t, r=.004):
    """1 on sharp edges, 0 on flat faces."""
    b = t.n('Bevel', samples=4); b.inputs['Radius'].default_value = r; g = t.n('NewGeometry'); d = t.n('VectorMath', operation='DOT_PRODUCT'); t.links.new(b.outputs[0], d.inputs[0]); t.links.new(g.outputs['Normal'], d.inputs[1]); return (1 - S(t.nt, d.outputs['Value'])).step(.015, .22)
def machined(kind, lo=(.40, .41, .43), hi=(.80, .81, .82), oil=.55):
    """Bare working steel. rod: brushed along y. tyre: turned on a lathe around x. Dark oil sits in patches and corners, edges are rubbed bright."""
    def f(t):
        p = t.P(); x, y, z = t.xyz(t.obj()); big = t.noise(p, 5.5, 4, .62)
        if kind == 'rod': b = t.noise(t.scale(p, (210, 5, 210)), 1., 3, .65)
        else: rr = (y * y + z * z)._m('SQRT'); b = t.noise(t.vec(rr * 420, x * 420, 0.), 1., 2, .6)
        ao = t.ao(.045).step(.25, .95) if mats.AO else S(t.nt, t.n('Value').outputs[0]) * 0 + 1; e = edge(t); o = ((big.step(.46, .66) * oil + (1 - ao) * .85).clip() * (1 - e * .8)).clip(); sr = t.tex('scratches.jpg', p, 1.6)
        c = t.mix(b.step(.25, .75), lo, hi); c = t.mix(o, c, (.075, .045, .022)); c = t.mix(e * .7, c, (.95, .94, .90)); r = (.17 + (b - .5) * .16 + sr * .2 + o * .10 - e * .05).clip()
        return mats.pbr(t, Base_Color=c, Metallic=1., Roughness=r, Anisotropic=.45, Coat_Weight=o * .9, Coat_Roughness=.05, Coat_IOR=1.5, Normal=t.bump(b * .5 - sr * .8, .0007, .7))
    return f
def blued(t):
    """Heat-blued steel under clear varnish: deep blue that runs to violet, straw-coloured where the flame was hottest, bright rubbed edges."""
    p = t.P(); n = t.noise(p, 2.4, 4, .6, .6); e = edge(t); r, h = mats.wear(t, p, .13, 1.); c = t.mix(n.step(.35, .62), (.010, .040, .235), (.050, .022, .190)); c = t.mix(n.step(.66, .80) * .45, c, (.30, .13, .05)); c = t.mix((1 - t.ao(.06).step(.2, .95)) * .8 if mats.AO else n * 0, c, (.006, .006, .012)); c = t.mix(e * .7, c, (.62, .60, .62))
    return mats.pbr(t, Base_Color=c, Metallic=1., Roughness=(r * .9).clip(), Coat_Weight=1., Coat_Roughness=.05, Normal=t.bump(h, .0008, .5))
def rail(t):
    """Rail: the head is run bright, flanks and foot carry brown rust and frost."""
    p = t.P(); g = t.n('NewGeometry'); up = t.xyz(S(t.nt, g.outputs['Normal']))[2].step(.75, .97) * (1 - t.noise(p, 3., 3).step(.62, .8) * .35); n = t.noise(p, 26, 5, .7); c = t.mix(n.step(.3, .72), (.050, .026, .014), (.20, .105, .055)); c = t.mix(up, c, (.80, .81, .83))
    return mats.pbr(t, Base_Color=c, Metallic=up * .85 + .15, Roughness=(.62 - up * .50 + n * .10).clip(), Normal=t.bump(n * (1 - up), .003, .7))
def frame_paint(t):
    """Deep red coach paint under varnish. Road dirt climbs from below, oil has run down from the bearings."""
    p = t.P(); x, y, z = t.xyz(t.obj()); n = t.noise(p, 7, 5, .65); run = t.noise(t.scale(p, (34, 34, 3.2)), 1., 3, .6).step(.50, .72); d = ((1 - z.step(.12, .36)) * .75 * (n * 1.3) + run * .40 + (1 - t.ao(.06).step(.2, .95) if mats.AO else 0.) * .8).clip(); e = edge(t, .005); r, h = mats.wear(t, p, .16, 1.)
    c = t.mix(n, (.42, .008, .012), (.56, .013, .017)); c = t.mix(d, c, (.030, .014, .009)); c = t.mix(e * n.step(.42, .62) * .8, c, (.85, .55, .22)); return mats.pbr(t, Base_Color=c, Metallic=.15, Roughness=(r + d * .3).clip(), Coat_Weight=1., Coat_Roughness=(.05 + d * .3).clip(), Normal=t.bump(t.noise(p, 42, 3, .6), .0010, .5))
def ironwork(t):
    """Black iron, oily, with rust in the pores and worn edges."""
    p = t.P(); n = t.noise(p, 18, 5, .7); e = edge(t); c = t.mix(n.step(.45, .7), (.030, .030, .034), (.105, .052, .026)); c = t.mix(e * .75, c, (.55, .50, .44)); return mats.pbr(t, Base_Color=c, Metallic=.85, Roughness=(.30 + n * .25).clip(), Coat_Weight=.5, Coat_Roughness=.12, Normal=t.bump(n, .003, .8))
def coal(t):
    """Glowing bed of coal: yellow cracks, red lumps, black crust. Lights its surroundings harder than it looks to the lens."""
    p = t.P(); v = t.voro(t.pos() if 0 else p, 55, 'DISTANCE_TO_EDGE'); n = t.noise(p, 16, 4, .6); h = ((1 - v.step(.0, .28)) * .8 + n.step(.35, .75) * .6).clip(); x = t.n('Emission'); cam = S(t.nt, t.n('LightPath').outputs['Is Camera Ray']); t.put(x, Color=t.mix(h, (1., .10, .008), (1., .46, .10)), Strength=(h * h * h * 15 + .22) * cam + (1 - cam) * 34.); return x
def icicle(t):
    """Clear ice with a milky core and ripples."""
    p = t.P(); n = t.noise(p, 34, 3, .6); m = t.noise(p, 11, 3).step(.45, .75); return mats.pbr(t, Base_Color=t.mix(m, (.93, .98, 1.), (.78, .90, 1.)), Transmission_Weight=1 - m * .45, Roughness=(.03 + m * .28).clip(), IOR=1.31, Coat_Weight=.6, Coat_Roughness=.03, Normal=t.bump(n, .006, .7))
def flicker(t):
    v = t.n('Value'); d = v.outputs[0].driver_add('default_value').driver; d.type = 'SCRIPTED'; d.expression = 'frame/24'; n = t.n('TexNoise', noise_dimensions='1D'); t.put(n, Scale=1., Detail=0.); t.links.new((S(t.nt, v.outputs[0]) * 3.2 + t.rnd() * 217.).k, n.inputs['W']); return S(t.nt, n.outputs[0]).step(.2, .8) * .26 + .85
def flamelamp(zb, zt, rad_, half, e, cast):
    """Pane of a lantern. Behind the glass stands a real flame at the axis: every view ray is followed to the axis of the lamp, so the flame keeps its place when the camera moves. No transparent layers.
    zb, zt: foot and tip of the flame in object space, rad_ its radius, half the radius of the glass."""
    def f(t):
        x, y, z = t.xyz(t.obj()); g = t.n('NewGeometry'); vt = t.n('VectorTransform', vector_type='VECTOR', convert_from='WORLD', convert_to='OBJECT'); t.links.new(g.outputs['Incoming'], vt.inputs[0]); dx, dy, dz = t.xyz(S(t.nt, vt.outputs[0])); q = dx * dx + dy * dy + 1e-5; k = (x * dx + y * dy) / q * -1; miss = (x * dy - y * dx).abs() / q._m('SQRT')
        fl = flicker(t); u = ((z + k * dz) - zb) / ((zt - zb) * (fl * .25 + .78)); uc = u.clip(); w = uc._m('SQRT') * (1 - uc) * (2.2 * rad_) + 1e-4; ins = (u > 0.) * (u < 1.); core = (1 - (miss / w).step(.45, 1.05)) * ins; hot = (1 - (miss / w).step(.0, .75)) * ins * uc.step(.12, .40)
        m2 = miss / (half * .62); a = (u - .42) * .95; glow = ((m2 * m2 + a * a) * -1)._m('EXPONENT'); blue = core * (1 - uc.step(.05, .24)); on = t.xyz(S(t.nt, t.n('ObjectInfo').outputs['Color']))[0]; cam = S(t.nt, t.n('LightPath').outputs['Is Camera Ray'])
        c = t.mix(core, (1., .33, .055), (1., .56, .17)); c = t.mix(hot, c, (1., .76, .42)); c = t.mix(blue, c, (.10, .26, 1.)); st = (core * (1 - blue * .8) * e + hot * e * 1.5 + glow * e * .17 + e * .012) * fl; st = (st * cam + (1 - cam) * (e * .45 * cast)) * on
        n = t.noise(t.P(), 30, 3); return mats.pbr(t, Base_Color=(.05, .025, .010), Roughness=(.05 + n * .16).clip(), Specular_IOR_Level=.7, Coat_Weight=1., Coat_Roughness=.04, Emission_Color=c, Emission_Strength=st)
    return f
def headlens(cx, cz):
    """Ribbed lens in front of a mirror: hot filament, bright rings, dark outer edge."""
    def f(t):
        x, y, z = t.xyz(t.obj()); a, b = x - cx, z - cz; r = (a * a + b * b)._m('SQRT'); ring = (r * 620.).sin() * .5 + .5; core = 1 - r.step(.004, .022); e = core * 60 + (1 - r.step(.010, .054)) * (3.5 + ring * 6.5) + .5; cam = S(t.nt, t.n('LightPath').outputs['Is Camera Ray'])
        return mats.pbr(t, Base_Color=(.04, .03, .02), Roughness=.05, Coat_Weight=1., Coat_Roughness=.02, Emission_Color=t.mix(r.step(.0, .046), (1., .84, .58), (1., .44, .11)), Emission_Strength=e * cam + (1 - cam) * 30, Normal=t.bump(ring, .004, .6))
    return f
def dust(t):
    """Powder snow. Every grain is its own island and goes out by itself: channel 0 of the object colour is the share that is already gone."""
    g = t.n('NewGeometry'); on = S(t.nt, g.outputs['Random Per Island']) > t.xyz(S(t.nt, t.n('ObjectInfo').outputs['Color']))[0]; d, r, tp, m, a = t.n('BsdfDiffuse'), t.n('BsdfTranslucent'), t.n('BsdfTransparent'), t.n('MixShader'), t.n('MixShader'); t.put(d, Color=(.93, .95, 1.)); t.put(r, Color=(.93, .95, 1.)); K = t.links.new
    m.inputs[0].default_value = .45; K(d.outputs[0], m.inputs[1]); K(r.outputs[0], m.inputs[2]); K(on.k, a.inputs[0]); K(tp.outputs[0], a.inputs[1]); K(m.outputs[0], a.inputs[2]); return a
def materials():
    mats.new('rodsteel', machined('rod')); mats.new('tyre', machined('tyre', (.46, .47, .49), (.86, .87, .88), .35)); mats.new('rodoil', machined('rod', (.10, .085, .07), (.22, .19, .16), 1.)); mats.new('rail', rail); mats.new('blued', blued); mats.new('framered', frame_paint); mats.new('ironwork', ironwork); mats.new('coal', coal); mats.new('icicle', icicle); mats.new('dust', dust, False)
    mats.new('stone', stone); mats.new('archlamp', flamelamp(-.246, -.186, .0125, .040, 26., 18.)); mats.new('bulbw', mats.light((1., .56, .20), 26.)); mats.new('bulbr', mats.light((1., .05, .02), 16.)); mats.new('emberp', mats.light((1., .34, .06), 40.))
    mats.new('ruby_boiler', mats.enamel((.78, .012, .018), (.26, .0, .008), 'r', 3.)); mats.new('ruby_side', side_enamel((.74, .012, .018), (.24, .0, .008), 'd', 2.3)); mats.new('emerald_side', side_enamel((.012, .42, .14), (.0, .10, .04), 'd', 2.3)); mats.new('navy_side', side_enamel((.02, .09, .36), (.004, .016, .085), 's'))
    mats.new('trainlamp', flamelamp(.350, .418, .0125, .033, 26., 4.)); mats.new('trainred', mats.light((1., .035, .015), 16.)); mats.new('steam', steam, False); mats.new('lens', headlens(0., ZB + .330)); mats.new('slot', mats.soft((.004, .004, .006), .9)); mats.new('fire', coal)
    for n, c in dict(stone=(.9, .84, .7), ruby_boiler=(.7, .03, .05), trainlamp=(1, .75, .35), steam=(.9, .9, .95)).items(): D.materials[n].diffuse_color = (*c, 1)
# ------------------------------------------------------------------ viaduct
def deck(g, l, y0=0., seed=0, cut=0.):
    """Cornice, slab, sleepers, rack, rails, parapet, snow."""
    n = max(int(l / .24), 4); y1 = y0 + l
    g.add(sweep([(-.36, 1.99), (.36, 1.99), (.38, 2.01), (.43, 2.035), (.47, 2.05), (.47, 2.075), (.455, 2.085), (-.455, 2.085), (-.47, 2.075), (-.47, 2.05), (-.43, 2.035), (-.38, 2.01)], y0, y1, n), 'gold')
    g.add(sweep(rp(-.45, .45, 2.08, 2.11), y0, y1, n), 'brassdark')
    m = round(l / .1); den = box(.05, .045, .05, .006)
    for i in range(m):
        for s in (-1, 1): g.add(den, 'goldsatin', loc(s * .405, y0 + (i + .5) * l / m, 1.985))
    m = round(l / .2); sl, ch = box(.60, .10, .045, .008), box(.075, .07, .02, .005); stud = lathe([(.012, 0), (.010, .009), (0, .011)], 7)
    for i in range(m):
        y = y0 + (i + .5) * l / m; g.add(sl, 'walnut', loc(0, y, 2.130))
        for s in (-1, 1): g.add(ch, 'brass', loc(s * .18, y, 2.158)); g.add(stud, 'gold', loc(s * .255, y, 2.150))
    for s in (-1, 1):
        x = s * .18; g.add(sweep([(x - .026, 2.155), (x + .026, 2.155), (x + .026, 2.163), (x + .007, 2.169), (x + .007, 2.182), (x + .016, 2.187), (x + .016, 2.197), (x + .012, H), (x - .012, H), (x - .016, 2.197), (x - .016, 2.187), (x - .007, 2.182), (x - .007, 2.169), (x - .026, 2.163)], y0, y1, n), 'rail')
    g.add(sweep(rp(-.03, .03, 2.15, 2.166, .004), y0, y1, n), 'brass'); m = round(l / .05); th = box(.044, .024, .026, .005)
    for i in range(m): g.add(th, 'gold', loc(0, y0 + (i + .5) * l / m, 2.176))
    m = round(l / .2); post = lathe([(.016, 0), (.016, .012), (.007, .02), (.010, .05), (.006, .09), (.007, .125), (.013, .132), (.013, .142), (.006, .148), (.012, .160), (0, .176)], 6); rg = hoop(.040, .0055, 12, 4)
    for s in (-1, 1):
        ce = l - (cut if s > 0 else 0)
        for i in range(m):
            y = y0 + (i + .5) * l / m
            if y - y0 > ce: continue
            g.add(post, 'gold', loc(s * .452, y, 2.108)); g.add(rg, 'brass', flat(s * .452, y + .5 * l / m, 2.190)) if i < m - 1 and y - y0 + l / m <= ce else None
        for z, r in ((2.238, .0085), (2.142, .006)): g.add(tube([(s * .452, y0 + ce * i / n, z) for i in range(n + 1)], r, 6), 'gold')
        g.add(drift(*((-.445, -.30) if s < 0 else (.30, .445)), y0, y1, 2.098, .055, seed + s, 5, int(l * 14)), 'snow')
def snowflake(r, h=.012):
    """Six arms with side branches, cut from plate."""
    P = []; w = r * .075; hp = [(w, w * 1.75), (w, r * .38), (r * .30, r * .55), (r * .26, r * .64), (w, r * .52), (w, r * .66), (r * .20, r * .78), (r * .16, r * .87), (w, r * .80), (w * .8, r)]; hp = hp + [(-x, y) for x, y in hp[::-1]]
    for i in range(6): a = -TAU * i / 6; P += [(x * cos(a) - y * sin(a), x * sin(a) + y * cos(a)) for x, y in hp[::-1]] if 0 else [(x * cos(a) + y * -sin(a), x * sin(a) + y * cos(a)) for x, y in hp[::-1]]
    return plate([P], h, .003)
def lgear(r, n, h, w=4):
    """Light gear for ornaments."""
    d = r * .13; P = [((r + d * q) * cos(TAU * (i + u) / n), (r + d * q) * sin(TAU * (i + u) / n)) for i in range(n) for u, q in ((-.25, -1), (-.13, 1), (.13, 1), (.25, -1))]
    W = [[(R * cos(TAU * (i + a) / w), R * sin(TAU * (i + a) / w)) for R, A in ((r * .70, (.10, .37, .63, .90)), (r * .32, (.80, .20))) for a in A] for i in range(w)]; return plate([P] + W, h, .004, 0)
HX, HZ = -.372, 1.945      # hinge line of the roadway on the camera side of the arch
def arch(seed, cut=0.):
    """Returns the pier with its arch, and the roadway that is hinged to it."""
    g = Bend(); d = Bend(); l = SEG; pw = .245; R = l / 2 - pw; zc = H - .45 - R; c = l / 2; rnd = random.Random(seed)
    arc = [(c - R * cos(pi * i / 28), zc + R * sin(pi * i / 28)) for i in range(29)]; ztop = 2.005
    out = [(0, 0), (pw, 0), (pw, zc * .5)] + arc + [(l - pw, zc * .5), (l - pw, 0), (l, 0), (l, .6), (l, 1.2)] + [(l * (1 - i / 10), ztop) for i in range(11)] + [(0, 1.2), (0, .6)]
    g.add(plate([out], .66, .014), 'stone', flat(-.33, 0, 0, 1))
    deck(d, l, 0, seed, cut)
    for i in range(1, 7):      # hinges between the brackets: two gold knuckles on the pier, a copper one on the roadway, steel pin, leaf with screws
        y = i * l / 7; k = lambda u0, u1, r, n=12: tube([(HX, y + u0, HZ), (HX, y + u1, HZ)], r, n); g.add(k(-.088, -.034, .022), 'gold'); g.add(k(.034, .088, .022), 'gold'); d.add(k(-.032, .032, .021), 'copper'); d.add(k(-.104, .104, .010, 8), 'rodsteel'); [d.add(ball(.0145, 8), 'rodsteel', loc(HX, y + q * .104, HZ)) for q in (-1, 1)]
        g.add(box(.016, .176, .075, .005), 'goldsatin', loc(-.340, y, HZ - .050)); [g.add(ball(.0095, 6, squash=.6), 'rodsteel', side(-.348, y + q, HZ - .060)) for q in (-.065, 0, .065)]; d.add(box(.075, .060, .012, .003), 'copper', loc(HX - .006, y, HZ + .040))
    vs = 15; a = pi / vs; wedge = lambda r0, r1, k=.46: [(r0 * cos(q), r0 * sin(q)) for q in (-a * k, 0, a * k)] + [(r1 * cos(q), r1 * sin(q)) for q in (a * k, 0, -a * k)]; w1 = plate([wedge(R + .004, R + .105)], .036, .008); w2 = plate([wedge(R + .004, R + .118)], .046, .010)
    for s in (-1, 1):
        x = s * .326
        for i in range(vs):
            if i != vs // 2: q = a * (i + .5); g.add(w2 if i % 2 else w1, 'copper' if i % 2 else 'brassdark', flat(x, c, zc, s) @ rz(q))
        g.add(tube([(x + s * .012, c - (R + .128) * cos(pi * i / 24), zc + (R + .128) * sin(pi * i / 24)) for i in range(25)], .012, 6), 'gold')
        g.add(plate([[(-.052, -.03), (.052, -.03), (.085, .205), (.0, .225), (-.085, .205)]], .085, .014), 'gold', flat(x, c, zc + R - .01, s)); g.add(lathe([(.044, 0), (.044, .012), (.034, .018), (.034, .008)], 20), 'gold', side(x + s * .085, c, zc + R + .10, s)); g.add(ball(.034, 14, squash=.75), 'gemruby', side(x + s * .092, c, zc + R + .10, s))
        for e in (0, 1):
            m = -1 if e else 1; y0 = l if e else 0; u = lambda q: y0 + m * q
            for i in range(5): g.add(box(.03, .225 if i % 2 else .165, .108, .010, (0, 0, 0)), 'stone', loc(x, u(.120 if i % 2 else .09), .20 + i * .118 + .02))
            g.add(box(.035, .16, .30, .010), 'gold', loc(x, u(.115), 1.02)); g.add(box(.035, .115, .255, .006), 'emerald_side', loc(x + s * .006, u(.115), 1.02)); g.add(box(.02, .05, .05, .006), 'gold', loc(x + s * .022, u(.115), 1.02) @ rx(pi / 4))
            M = side(x, u(.232), 1.605, s) @ sc(.90, .90, 1); g.add(lathe([(.128, 0), (.128, .018), (.118, .028), (.106, .028), (.100, .014), (.100, 0)], 24 if s < 0 else 14), 'gold', M); g.add(disc(.100, .010, .002, 28), 'navy', M); g.add(lgear(.066, 12, .022), 'gold', M @ loc(0, 0, .010)) if s < 0 else None; g.add(ball(.018, 10), 'gemice', M @ loc(0, 0, .034))
            ar = [(c - 1.125 * cos(q), zc + 1.125 * sin(q)) for q in np.linspace(.46, 1.165, 12)]; fr_ = [(ar[0][0] - .0, ar[0][1])] + ar[1:] + [(.115, ar[-1][1]), (.115, ar[0][1] - .02)]; g.add(tube([(x + s * .001, u(q[0]), q[1]) for q in fr_], .0075, 5, True), 'gold')
            if s < 0: g.add(curl(.040, 1.5, .008, m, 18), 'gold', flat(x + s * .002, u(.53), 1.755, s)); g.add(curl(.028, 1.4, .006, -m, 16), 'gold', flat(x + s * .002, u(.53), 1.760, s))
            g.add(box(.05, .035, .20, .01), 'gold', loc(x + s * .012, u(.06), 1.86)); g.add(ball(.022, 10), 'gold', loc(x + s * .04, u(.06), 1.74))
        for i in range(7):      # corbels under the cornice
            y = (i + .5) * l / 7; g.add(plate([[(0, 0), (.075, 0), (.07, -.03), (.045, -.055), (.03, -.10), (.0, -.13)]], .05, .008), 'goldsatin', Matrix(((s, 0, 0, x), (0, 0, 1, y - .025), (0, 1, 0, 1.985), (0, 0, 0, 1))))
        for i in range(24 if s < 0 else 8):
            y = rnd.uniform(.03, l - .03); h = rnd.uniform(.04, .10) + (.16 * rnd.random() ** 3); d.add(lathe([(0, -h), (.0035, -h * .8), (.0036, -h * .66), (.0068, -h * .5), (.0064, -h * .4), (.0100, -h * .2), (.013, 0)], 6), 'icicle', loc(s * .462, y, 2.055))
        d.add(drift(*((-.475, -.40) if s < 0 else (.40, .475)), 0, l, 2.078, .022, seed + 9 * s, 4, 26), 'snow')
    for e in (0, 1):
        y = l - .1275 if e else .1275; g.add(tube([(-.435, y - .10, .045), (-.435, y + .10, .045)], .034, 12), 'gold'); g.add(tube([(-.435, y - .118, .045), (-.435, y + .118, .045)], .015, 8), 'steel')
        g.add(box(.80, .255, .10, .014), 'bluesteel', loc(0, y, .05)); g.add(box(.76, .250, .035, .010), 'gold', loc(0, y, .115)); g.add(box(.735, .250, .04, .014), 'gold', loc(0, y, .845)); g.add(box(.77, .262, .035, .010), 'stone', loc(0, y, .882)); g.add(box(.70, .248, .022, .007), 'gold', loc(0, y, 1.215)); g.add(box(.70, .248, .022, .007), 'gold', loc(0, y, .165)); g.add(drift(-.385, .385, y - .13, y + .13, .892, .035, seed + e, 14, 5), 'snow')
        M = Matrix(((1, 0, 0, 0), (0, 0, 1 if e else -1, l if e else 0), (0, 1, 0, 0), (0, 0, 0, 1))) @ loc(0, 0, -.004); g.add(plate([shift(rect(.56, .80, r=.05), 0, 1.44), shift(rect(.49, .73, r=.035), 0, 1.44)], .012, .003, 0), 'gold', M); g.add(plate([shift(rect(.52, .76, r=.04), 0, 1.44)], .007, .002, 0), 'bluesteel', M); g.add(plate([shift(rect(.56, .52, r=.05), 0, .50), shift(rect(.49, .45, r=.035), 0, .50)], .012, .003, 0), 'gold', M); g.add(plate([shift(rect(.52, .48, r=.04), 0, .50)], .007, .002, 0), 'emerald', M)
        if not e: continue      # the near face touches the finished arch behind it, nobody sees it
        for x, z, q, n, mt in ((-.075, 1.36, .135, 22, 'gold'), (.115, 1.52, .100, 16, 'brass'), (-.06, 1.665, .075, 12, 'copper')): g.add(lgear(q, n, .012, 5), mt, M @ loc(x, z, 0)); g.add(ball(.016, 8, squash=.5), 'gemruby', M @ loc(x, z, .010))
        for x in (-.21, .21): [g.add(lathe([(.030, 0), (.030, .010), (.020, .013), (0, .013)], 12), 'copper', M @ loc(x, z, 0)) for z in (.32, .68, 1.14, 1.74)]
    fl = snowflake(.105)
    for e in (0, 1):      # enamel panel with a snowflake on the faces inside the opening
        y = l - pw if e else pw; sg = -1 if e else 1; M = Matrix(((-sg, 0, 0, 0), (0, 0, sg, y - sg * .006), (0, 1, 0, .505), (0, 0, 0, 1))); g.add(plate([rect(.50, .56, r=.04)], .016, .005), 'navy', M); g.add(plate([rect(.54, .60, r=.05), rect(.47, .53, r=.035)], .030, .008), 'gold', M); g.add(fl, 'gold', M @ loc(0, .06, .014)); g.add(ball(.024, 10, squash=.6), 'gemice', M @ loc(0, .06, .026)); [g.add(ball(.013, 6), 'gold', M @ loc(a * .20, b * .225, .018)) for a in (-1, 1) for b in (-1, 1)]; [g.add(curl(.045, 1.4, .007, k, 13), 'gold', M @ loc(k * .005, -.16, .012)) for k in (-1, 1)]
    for i in range(2, 15):
        for x in (-.11, .11): q = pi * i / 16; g.add(ball(.017, 6), 'gold', loc(x, c - (R - .002) * cos(q), zc + (R - .002) * sin(q)))
    for x in (-.22, 0, .22): g.add(tube([(x, c - (R - .004) * cos(pi * i / 24), zc + (R - .004) * sin(pi * i / 24)) for i in range(25)], .014, 6), 'gold')
    return g, d
def lantern():
    """Post with a six-sided lamp, foot at z 0. Returns metal and light."""
    g = Geo(); g.add(lathe([(.030, 0), (.030, .02), (.016, .035), (.011, .06), (.011, .20), (.017, .21), (.017, .225), (.009, .24), (.009, .30), (.02, .315), (.036, .33), (.036, .342), (.0, .342)], 10), 'gold')
    for i in range(6): a = TAU * i / 6; g.add(tube([(.033 * cos(a), .033 * sin(a), .335), (.043 * cos(a), .043 * sin(a), .43)], .0045, 5), 'gold')
    g.add(lathe([(.052, .428), (.054, .436), (.040, .455), (.018, .478), (.010, .49), (.014, .50), (.006, .515), (0, .53)], 6), 'brassdark'); g.add(ball(.05, 10, (0, 0, .466), .35), 'snow')
    b = Geo(); b.add(lathe([(0, .345), (.026, .345), (.035, .425), (0, .425)], 6), 'trainlamp'); return g.mesh('lantern'), b.mesh('lanternlight')
def hanging():
    g = Geo(); g.add(hoop(.018, .004, 10, 4), 'gold', loc(0, 0, -.018) @ ry(pi / 2)); g.add(tube([(0, 0, -.03), (0, 0, -.13)], .005, 6), 'gold'); g.add(lathe([(.0, -.300), (.012, -.292), (.050, -.280), (.050, -.270), (.0, -.268)], 8), 'gold'); g.add(lathe([(.058, -.170), (.060, -.162), (.036, -.135), (.012, -.125), (0, -.120)], 8), 'gold')
    for i in range(8): a = TAU * i / 8; g.add(tube([(.047 * cos(a), .047 * sin(a), -.275), (.055 * cos(a), .055 * sin(a), -.22), (.050 * cos(a), .050 * sin(a), -.168)], .0045, 5), 'gold')
    b = Geo(); b.add(ball(.040, 12, (0, 0, -.220), 1.1), 'archlamp'); return g.mesh('hanging'), b.mesh('hanginglight')
def snapin(t, tr, dur=.52, k=.040):
    """0 folded, 1 upright. Speeds up, hits the stop at tr and rebounds a little."""
    if t <= tr: return lin(t, tr - dur, tr) ** 1.9
    d = t - tr; return 1 - k * abs(sin(pi * d / .075)) * exp(-d / .055)
def viaduct():
    mods = [arch(s) for s in (1, 2, 3)]; LM, LL = lantern(); HM, HL = hanging(); base = Geo()
    base.add(disc(.66, .035, .01, 48), 'brassdark').add(lathe([(.60, .03), (.62, .045), (.585, .05), (.565, .03)], 48), 'gold').add(lathe([(.50, .03), (.50, .04), (.44, .04), (.44, .03)], 48), 'navy')
    for i in range(12): base.add(screw(.025, .015), 'gold', rz(TAU * i / 12) @ loc(.53, 0, .034))
    bm = base.mesh('socket')
    for i in range(NSEG):
        q0 = QA + i * SEG; ta = arrive(q0) / FPS; tr = click(i); f1 = int(ta * FPS) + 5
        tb = tr - BODY; f0 = int((tb - .64) * FPS) - 1; pier, road = arch(2, .75) if i == 1 else mods[i % 3]
        # the pier shoots out of its slot in the ground, far end last, with the roadway folded upright on it: nothing leaves the strip of the line, houses stand 1 unit beside it
        O = warp([(-.485, 0, 0)], q0)[0] * [1, 1, 0]; t_ = tan(q0); ax = V((t_[1], -t_[0], 0)); rise = float(at(q0 + SEG)[2]) + 1.0; o = put(f'Arch{i}', pier.unit(f'arch{i}', q0, O))
        away = .29 if i in (7, 8, 15) else 0.      # beside these three stands a house: the pier comes up a little to the right and slides home while the roadway closes
        anim(o, lambda f, tr=tb, td=tr, O=O, ax=ax, rise=rise, away=away: loc(O[0] + ax[0] * away * (1 - snapin(f / FPS, td, .34, .0)), O[1] + ax[1] * away * (1 - snapin(f / FPS, td, .34, .0)), -rise * (1 - snapin(f / FPS, tr, .62, .022))) @ Matrix.Rotation((snapin(f / FPS, tr, .62, .10) - 1) * rad(11), 4, ax), f0, f1, .5); show(o, f0)
        a, b = [warp([(HX, y, HZ)], q0)[0] for y in (0, SEG)]; Q = a; ah = V(b - a).normalized(); dk = put(f'Deck{i}', road.unit(f'deck{i}', q0, Q), None, o); W = O; O = Q
        anim(dk, lambda f, tr=tr, D_=Q - W, ah=ah: loc(*D_) @ Matrix.Rotation((snapin(f / FPS, tr, .34) - 1) * pi / 2, 4, ah), int((tr - .36) * FPS) - 1, f1, .5); show(dk, f0)
        P = warp([(0, SEG / 2, H - .452)], q0)[0]; t = tan(q0 + SEG / 2); B = loc(*(P - W)) @ Matrix(((t[1], t[0], 0, 0), (-t[0], t[1], 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)))
        if P[2] > .5:
            h = put(f'Hang{i}', HM, B, o); e = put(f'HangLight{i}', HL, None, h); anim(h, lambda f, B=B, tr=tb: B @ ry(.60 * exp(-max(f / FPS - tr, 0) / .55) * sin(TAU * 1.5 * max(f / FPS - tr, 0))), int(tb * FPS) - 1, int(tb * FPS) + 66); show(h, f0); show(e, f0); fr = np.arange(int(tb * FPS) - 1, int(tb * FPS) + 16); k = [0 if f / FPS < tb else 1 + 1.8 * exp(-(f / FPS - tb) / .10) for f in fr]; curves(e, 'color', fr, np.stack([k, k, k, np.ones(len(k))], 1))
        put(f'Socket{i}', bm, pose(q0, 0, -.012))
        for s in (-1, 1):      # lanterns fold up from the parapet
            if i == 2 and s > 0: continue      # the lens passes here
            P = warp([(s * .47, .10, 2.10)], q0)[0]; t = tan(q0 + .1); B = loc(*(P - O)) @ Matrix(((t[1], t[0], 0, 0), (-t[0], t[1], 0, 0), (0, 0, 1, 0), (0, 0, 0, 1))); tl = tr - .05 + .02 * (s > 0); p = put(f'Lamp{i}', LM, B, dk); e = put(f'LampLight{i}', LL, None, p)
            anim(p, lambda f, B=B, tl=tl: B @ rx(-(1 - lock(f / FPS, tl - .30, tl + .10)) * rad(88)), int((tl - .3) * FPS) - 1, int((tl + .1) * FPS) + 2, .5); show(p, f0); show(e, f0)
            fr = np.arange(int(tl * FPS) - 2, int(tl * FPS) + 14); k = [0 if f / FPS < tl else 1 + 1.6 * exp(-(f / FPS - tl) / .08) for f in fr]; curves(e, 'color', fr, np.stack([k, k, k, np.ones(len(k))], 1))
    # the end of the line: buffer stop on a round pier
    g = Geo(); g.add(lathe([(.0, 0), (.62, 0), (.62, .12), (.56, .15), (.52, .18), (.50, 1.85), (.56, 1.92), (.62, 2.0), (.62, 2.09), (0, 2.09)], 48), 'stone')
    for z in (.2, .8, 1.4, 1.84): g.add(hoop(.52, .022, 48), 'gold', loc(0, 0, z))
    g.add(hoop(.62, .03, 48), 'gold', loc(0, 0, 2.03)); g.add(box(.5, .06, .1, .015), 'ruby', loc(0, -.05, 2.42))
    for s in (-1, 1): g.add(box(.05, .06, .42, .01), 'gold', loc(s * .18, 0, 2.28)); g.add(box(.05, .06, .5, .01), 'brass', loc(s * .18, .17, 2.25) @ rx(rad(35))); g.add(lathe([(.02, 0), (.02, .06), (.05, .065), (.05, .085), (0, .09)], 20), 'steel', along(s * .18, -.08, 2.42, -1))
    fl = snowflake(.12)
    for i in range(8):
        M = rz(TAU * i / 8 + .39) @ along(0, .500, 1.12); g.add(plate([rect(.25, .44, r=.04)], .030, .005), 'navy', M); g.add(plate([rect(.29, .48, r=.05), rect(.23, .42, r=.035)], .042, .008), 'gold', M); g.add(fl, 'gold', M @ loc(0, 0, .028)); g.add(ball(.022, 8, squash=.6), 'gemice', M @ loc(0, 0, .040)); M = rz(TAU * i / 8) @ along(0, .505, 0)
        for j in range(12): g.add(box(.13 if j % 2 else .09, .115, .05, .012), 'stone', M @ loc(0, .28 + j * .135, .01))
        g.add(plate([rect(.13, .24, r=.03)], .030, .005), 'emerald', rz(TAU * i / 8 + .39) @ along(0, .505, .50)); g.add(plate([rect(.16, .27, r=.035), rect(.115, .225, r=.025)], .040, .007), 'gold', rz(TAU * i / 8 + .39) @ along(0, .505, .50))
    g.add(disc(.56, .012, .003, 48), 'snow', loc(0, .0, 2.088)); g.add(drift(-.50, .50, .10, .50, 2.09, .06, 7, 14, 10), 'snow')
    g.add(ball(.04, 16, (0, -.05, 2.52)), 'trainred'); g.add(drift(-.25, .25, -.09, .0, 2.465, .03, 3, 14, 5), 'snow'); g.make('Buffer', pose(L.RAIL.len + .36, 0, 0))
# ------------------------------------------------------------------ rolling stock
def slack(back, f): return 1.55 * (1 - ease(f, 594, 628)) if back > 4.5 else 0.
def follow(name, back, half, off=0.):
    """Empty on two bogies at back -+ half behind the engine's front, its origin off units ahead of their middle. Wagons that are still inside the tunnel mountain wait below the ground."""
    o = put(name)
    def fn(f):
        s = TS(f) - back - slack(back, f); a, b = at(s + half), at(s - half); d = V(a - b); z = 0 if s > -3.2 else -2.5; m = (a + b) / 2; return loc(m[0], m[1], m[2] + z) @ look_(d) @ loc(0, off, 0)
    anim(o, fn, F0, F1); return o
def look_(d): return globals()['LOOKM'](d)
from core import look as LOOKM
import look
def wheel(r, ns, w=.045, crank=None, rim='steel', sp='gold', cw=False):
    """Spoked wheel in the plane z 0, outside face at +w."""
    g = Geo(); ri = r * .84; rt = r * .905; N = 72 if r > .15 else 40; g.add(lathe([(rt, .0), (r + .014, .0), (r + .014, .010), (r, .014), (r, w - .004), (r - .004, w), (rt + .002, w), (rt, w - .003), (rt, 0)], N), 'tyre' if rim == 'steel' else rim); g.add(lathe([(rt, .004), (rt, w * .86), (ri, w * .86), (ri - .006, w * .5), (ri, .004), (rt, .004)], N), 'framered'); g.add(hoop(rt - .002, r * .013, N, 5), 'gold', loc(0, 0, w * .88))
    if r > .15: [g.add(lathe([(.0062, 0), (.0062, .004), (.003, .006), (0, .006)], 6), 'rodsteel', loc((rt + ri) / 2 * cos(a), (rt + ri) / 2 * sin(a), w * .84)) for a in np.linspace(0, TAU, 24, endpoint=False)]
    g.add(lathe([(0, .0), (r * .22, .0), (r * .22, w * .9), (r * .15, w * 1.15), (0, w * 1.15)], 20), 'gold'); g.add(screw(r * .10, r * .05), 'steel', loc(0, 0, w * 1.14))
    for i in range(ns): a = TAU * i / ns; g.add(tube([(r * .18 * cos(a), r * .18 * sin(a), w * .55), (ri * cos(a), ri * sin(a), w * .5)], [r * .050, r * .034], 6), sp)
    if cw: P = [(ri * cos(a), ri * sin(a)) for a in np.linspace(pi - .75, pi + .75, 12)] + [(r * .45 * cos(a), r * .45 * sin(a)) for a in np.linspace(pi + .5, pi - .5, 6)]; g.add(plate([P], w * .7, .004), 'ruby', loc(0, 0, w * .2))
    if crank: g.add(tube([(0, 0, w * .6), (crank, 0, w * .6)], [r * .19, r * .14], 14), 'rodsteel'); g.add(lathe([(.020, 0), (.020, .085), (.014, .09), (0, .09)], 20), 'rodsteel', loc(crank, 0, w * .5))
    return g
def axle(r, ns, x=.16, crank=None, ph=0., cw=False):
    """Two wheels and the axle, turning around the x axis. ph is the lead of the right crank."""
    g = Geo()
    for s in (-1, 1):
        w = wheel(r, ns, crank=crank, cw=cw); M = side(s * x, 0, 0, s) @ rz(0 if s < 0 else ph)
        for v, fa, m0 in ((np.vstack(w.v), w.f, w.m),): v2, f2 = move((v, fa), M); g.v.append(v2); g.f += [[i + g.n for i in q] for q in f2]; g.n += len(v2); g.names += [n for n in w.names if n not in g.names]; g.m += [g.names.index(w.names[i]) for i in m0]; g.flat += [False] * len(fa)
    g.add(tube([(-x, 0, 0), (x, 0, 0)], r * .13, 10), 'steel'); return g
_small = []
def bogies(root, half, back, w=.12):
    """Four small wheelsets with their frames."""
    if not _small: _small.append(axle(.09, 8).mesh('axle')); g = Geo(); [g.add(box(.025, .36, .035, .008), 'brass', loc(s * .225, 0, .09)).add(box(.03, .06, .07, .008), 'gold', loc(s * .232, y, .09)).add(screw(.014, .01), 'steel', side(s * .247, y, .09, s)) for s in (-1, 1) for y in (-.115, .115)]; g.add(box(.44, .06, .04, .01), 'brassdark', loc(0, 0, .13)); [g.add(tube([(s * .235, .02 * cos(a), .115 + .035 * a / 12) for a in np.linspace(0, 12, 26)], .006, 5), 'steel') for s in (-1, 1)]; _small.append(g.mesh('bogie'))
    for y in (-half, half):
        put('Bogie', _small[1], loc(0, y, 0), root)
        for d in (-.115, .115): o = put('Axle', _small[0], loc(0, y + d, .09), root); anim(o, lambda f, y=y + d: loc(0, y, .09) @ rx(-(TS(f) - slack(back, f) + y * 9) / .09), F0, F1, .5)
def string(g, P, n, sag=.012):
    """Small lamps on a wire along the points P."""
    P = np.array(P, float); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    for i in range(n): q = d[-1] * (i + .5) / n; p = [np.interp(q, d, P[:, k]) for k in range(3)]; g.add(lathe([(.006, 0), (.006, .010), (0, .012)], 6), 'gold', loc(p[0], p[1], p[2] - .012)); g.add(ball(.0085, 6, (p[0], p[1], p[2] - .019), 1.25), 'bulbr' if i % 4 == 3 else 'bulbw')
def chassis(g, l, w=.30, z=.17):
    g.add(box(w * 2 - .1, l - .02, .05, .012), 'iron', loc(0, 0, z)); g.add(box(w * 2, l, .022, .008), 'gold', loc(0, 0, z + .035))
    for s in (-1, 1):
        g.add(box(.03, l, .05, .008), 'ruby_side', loc(s * (w - .03), 0, z)); m = int(l / .09)
        for i in range(m): g.add(ball(.0075, 6), 'gold', loc(s * (w - .014), (i + .5) * l / m - l / 2, z))
        for y in (-1, 1): g.add(lathe([(.018, 0), (.018, .035), (.034, .04), (.036, .052), (0, .058)], 14), 'steel', along(s * .16, y * l / 2, z - .01, y))
    for y in (-1, 1): g.add(hoop(.02, .006, 12, 5), 'steel', loc(0, y * (l / 2 + .035), z - .01) @ ry(pi / 2))
def envelope():
    g = Geo(); a, b = .15, .10; g.add(plate([rect(a, b, r=.004)], .007, .0015), 'paper'); g.add(plate([[(-a * .48, b * .47), (0, -b * .08), (a * .48, b * .47)]], .003, .001), 'paper', loc(0, 0, .0065)); g.add(lathe([(.013, 0), (.0145, .002), (.012, .005), (.008, .004), (0, .0045)], 12), 'gemwax', loc(0, -b * .02, .009)); return g.mesh('envelope')
def parcelheap(root, sx, sy, z, h, n, seed, me):
    """Heap of envelopes in a box, highest in the middle."""
    r = random.Random(seed); Ms = []
    for i in range(n):
        x, y = r.uniform(-1, 1), r.uniform(-1, 1); top = h * (1 - .75 * abs(x) ** 2.2) * (1 - .7 * abs(y) ** 3); k = i / n; zz = z + top * (.35 + .65 * k); Ms.append(loc(x * sx * .84, y * sy * .90, zz) @ rz(r.uniform(0, TAU)) @ rx(r.gauss(0, .38)) @ ry(r.gauss(0, .38)) @ (rx(pi) if r.random() < .12 else rx(0)))
    for o in scatter(f'Mail{seed}', me, Ms, [r.randrange(len(me)) for _ in Ms]): o.parent = root
def panel_wall(g, l, h, z, x, mat, win=(), trim='gold'):
    """Side wall with framed openings. win: list of (y, z, width, height)."""
    for s in (-1, 1):
        W = [shift(rect(w, hh, r=min(w, hh) * .22), y, zz) for y, zz, w, hh in win]; g.add(plate([rect(l, h)] + W, .03, .006), mat, flat(s * (x - .03), 0, z + h / 2, s))
        for y, zz, w, hh in win: g.add(plate([shift(rect(w + .035, hh + .035, r=min(w, hh) * .25), y, zz), shift(rect(w - .004, hh - .004, r=min(w, hh) * .22), y, zz)], .014, .004), trim, flat(s * (x - .006), 0, z + h / 2, s))
        for zz in (z + .012, z + h - .012): g.add(box(.02, l, .022, .006), trim, loc(s * x, 0, zz))
def roof(g, l, w, z, rise, mat='navy', snow=1.):
    n = 14; f = lambda u: ((u * 2 - 1) * w, rise * (1 - (u * 2 - 1) ** 2)); P = [(f(i / n)[0], z + f(i / n)[1]) for i in range(n + 1)]; Q = P[::-1] + [(p[0] * .96, p[1] - .022) for p in P]; g.add(sweep(Q, -l / 2, l / 2, 2), mat)
    for y in np.linspace(-l / 2 + .01, l / 2 - .01, max(int(l / .22), 3)): g.add(tube([(p[0], y, p[1] + .003) for p in P], .009, 6), 'gold')
    for s in (-1, 1): g.add(tube([(s * w, -l / 2, z), (s * w, l / 2, z)], .013, 8), 'gold'); string(g, [(s * (w + .004), -l / 2 + .02, z - .010), (s * (w + .004), l / 2 - .02, z - .010)], int(l / .062))
    if snow: g.add(grid(lambda u, v: (f(.06 + .88 * u)[0], (v - .5) * l * .985, z + f(.06 + .88 * u)[1] + .008 + .042 * snow * (min(u, 1 - u) * 6 if min(u, 1 - u) < 1 / 6 else 1) ** .5 * (min(v, 1 - v) * 12 if min(v, 1 - v) < 1 / 12 else 1) ** .5 * (1 + 1.1 * noise.noise(V((u * 4, v * l * 5, l * 7 + z))))), 14, int(l * 26)), 'snow')
def wagons():
    mats.new('gemwax', mats.soft((.62, .012, .02), .28, .1)); mats.new('paper2', mats.soft((.93, .90, .82), .6, .1)); mats.new('paper3', mats.soft((.62, .10, .09), .6, .05)); env = [envelope()]
    for n in ('paper2', 'paper3'): m = env[0].copy(); m.materials[0] = mats.mat(n); env.append(m)
    env = [env[0], env[1], env[1], env[0], env[2]]; out = {}
    def car(name, back, l): r = follow(name, back, l * .29); bogies(r, l * .29, back); g = Geo(); chassis(g, l); out[name] = r; return r, g
    # tender
    l = .86; r, g = car('Tender', 2.80, l); panel_wall(g, l - .04, .30, .21, .29, 'ruby_side');
    for y in (-1, 1): g.add(box(.56, .03, .30, .006), 'ruby', loc(0, y * (l / 2 - .035), .36))
    g.add(plate([rect(.66, l + .02, r=.03), rect(.54, l - .10, r=.02)], .03, .008), 'gold', loc(0, 0, .505))
    for s in (-1, 1): M = side(s * .29, 0, .36, s); g.add(lathe([(.10, 0), (.10, .012), (.09, .02), (.08, .02), (.075, .006), (.0, .006)], 32), 'gold', M); g.add(plate([[((.066 if i % 2 == 0 else .030) * cos(TAU * i / 16 + pi / 2), (.066 if i % 2 == 0 else .030) * sin(TAU * i / 16 + pi / 2)) for i in range(16)]], .014, .004), 'gold', M @ loc(0, 0, .008)); g.add(ball(.02, 12, squash=.7), 'gemruby', M @ loc(0, 0, .022)); [g.add(curl(.05, 1.5, .007, k), 'gold', M @ loc(k * .19, .0, 0)) for k in (-1, 1)]
    [string(g, [(s * .335, -l / 2, .500), (s * .335, l / 2, .500)], 13) for s in (-1, 1)]; g.make('TenderBody', None, r); parcelheap(r, .27, .37, .36, .27, 230, 1, env)
    # cup wagon, the claw holds the bauble
    l = 1.02; r, g = car('Cup', L.CUP, l); zb = RBZ = L.RB + .42; g.add(box(.52, l - .06, .02, .006), 'navy_side', loc(0, 0, .215)); g.add(lathe([(.23, .222), (.23, .240), (.20, .256), (.12, .270), (.075, .30), (.06, .33), (.075, .355), (.12, .378), (.125, .39), (.06, .398), (0, .398)], 40), 'gold'); g.add(gear(.255, 40, .022, 0), 'brass', loc(0, 0, .222))
    for i in range(7):
        a = TAU * i / 7; R = L.RB + .013; P = [(R * sin(q), 0, zb - R * cos(q)) for q in np.linspace(.35, 1.72, 14)]; P.append((R + .02, 0, zb + .065)); P.append((R + .04, 0, zb + .072)); g.add(tube(P, [.021 - .011 * i / 15 for i in range(16)], 8), 'gold', rz(a)); g.add(ball(.016, 10), 'gemruby', rz(a) @ loc(R + .042, 0, zb + .070))
    g.add(hoop(.222, .010, 40), 'gold', loc(0, 0, zb - .075))
    for s in (-1, 1):
        for y in (-.42, -.28, .28, .42): g.add(lathe([(.012, 0), (.007, .02), (.007, .10), (.013, .115), (0, .13)], 8), 'gold', loc(s * .27, y, .22))
        for y in (-.35, .35): g.add(tube([(s * .27, y - .07, .30), (s * .27, y + .07, .30)], .006, 6), 'gold')
        for y in (-1, 1): g.add(curl(.05, 1.6, .009, y), 'gold', flat(s * .27, y * .22, .27, s)); g.add(drift(s * .15 - .08, s * .15 + .08, y * .39 - .09, y * .39 + .09, .222, .05, s + y * 3, 6, 6), 'snow')
    g.make('CupBody', None, r)
    # open mail wagon
    l = 1.14; r, g = car('Mail', 5.08, l);
    for s in (-1, 1):
        for i in range(4): g.add(box(.022, l - .04, .062, .008), 'walnut', loc(s * .285, 0, .245 + i * .069))
        for i in range(6): y = (i - 2.5) * (l - .08) / 5; g.add(box(.018, .03, .30, .006), 'gold', loc(s * .303, y, .35)); [g.add(screw(.009, .006), 'steel', side(s * .312, y, .245 + j * .069, s)) for j in range(4)]
        g.add(box(.045, l, .022, .008), 'gold', loc(s * .287, 0, .512))
        for i in range(5): y = (i - 2) * (l - .08) / 5; P = [(s * .303, y - .10 + .20 * j / 10, .505 - .075 * sin(pi * j / 10)) for j in range(11)]; g.add(tube(P, .013, 6), 'emerald'); [g.add(ball(.014, 8), 'gemruby' if j % 2 else 'gold', loc(*V(P[j]) + V((s * .012, 0, 0)))) for j in (2, 4, 6, 8)]
    for y in (-1, 1): M = along(0, y * (l / 2 - .006), .36, y); g.add(plate([rect(.42, .19, r=.03)], .012, .004), 'emerald_side', M); g.add(plate([rect(.45, .22, r=.035), rect(.40, .17, r=.025)], .020, .005), 'gold', M); g.add(snowflake(.070), 'gold', M @ loc(0, 0, .010)); g.add(box(.56, .025, .30, .008), 'walnut', loc(0, y * (l / 2 - .02), .36)); g.add(box(.62, .04, .022, .008), 'gold', loc(0, y * (l / 2 - .02), .512))
    g.make('MailBody', None, r); parcelheap(r, .265, .53, .36, .34, 420, 2, env)
    # closed mail car
    l = 1.40; r, g = car('Post', 6.50, l); W = [(y, .055, .155, .20) for y in (-.52, -.30, .30, .52)]; panel_wall(g, l - .06, .56, .21, .30, 'navy_side', W)
    for s in (-1, 1):
        for y, zz, w, h in W: g.add(box(.008, w, h, .002), 'win', loc(s * .272, y, .49 + zz)); g.add(box(.012, .010, h, .003), 'gold', loc(s * .28, y, .49 + zz)); g.add(box(.012, w, .010, .003), 'gold', loc(s * .28, y, .49 + zz + .03)); g.add(drift(s * .315 - .02, s * .315 + .02, y - .085, y + .085, .49 + zz - .115, .028, y * 7 + s, 4, 8), 'snow')
        g.add(plate([rect(.26, .44, r=.03)], .02, .006), 'ruby_side', flat(s * .298, 0, .50, s)); g.add(plate([rect(.28, .46, r=.035), rect(.245, .425, r=.03)], .026, .006), 'gold', flat(s * .298, 0, .50, s)); g.add(plate([rect(.17, .055, r=.012), rect(.125, .018, r=.006)], .014, .004), 'gold', flat(s * .316, 0, .60, s)); g.add(box(.006, .125, .02, .002), 'black', loc(s * .318, 0, .60)); s < 0 and g.add(text('MAIL', .075, .010, .003, res=0), 'gold', Matrix(((0, 0, -1, -.316), (-1, 0, 0, 0), (0, 1, 0, .50), (0, 0, 0, 1)))); M = side(s * .316, 0, .40, s); g.add(lathe([(.045, 0), (.045, .008), (.036, .012), (.036, .004), (0, .004)], 24), 'gold', M); g.add(ball(.028, 12, squash=.5), 'gemruby', M @ loc(0, 0, .008))
        for y in (-.66, -.41, -.18, .18, .41, .66): g.add(box(.018, .022, .56, .005), 'gold', loc(s * .306, y, .49))
        s < 0 and g.add(text('NORTH POLE EXPRESS', .066, .008, .002, res=0), 'gold', Matrix(((0, 0, s, s * .302), (s, 0, 0, 0), (0, 1, 0, .262), (0, 0, 0, 1))))
    for y in (-1, 1): g.add(box(.54, .03, .56, .008), 'navy', loc(0, y * (l / 2 - .045), .49))
    roof(g, l + .02, .335, .775, .11, 'ruby'); [g.add(lathe([(.03, 0), (.03, .05), (.045, .06), (.02, .085), (0, .09)], 14), 'brass', loc(0, y, .88)) for y in (-.35, .35)]; g.make('PostBody', None, r); bulb((0, 0, .5), 9, (1, .55, .2), .1, 'PostLight', r)
    # guard's van
    l = 1.10; r, g = car('Van', 7.90, l); W = [(y, .05, .16, .19) for y in (-.16, .12)]; h = Geo(); panel_wall(h, .72, .54, .21, .29, 'emerald_side', W); g.add((np.vstack(h.v), h.f), 'gold') if 0 else None
    for v, f_, i0 in ((np.vstack(h.v) + [0, .15, 0], h.f, h.m),): g.v.append(v); g.f += [[i + g.n for i in q] for q in f_]; g.n += len(v); g.names += [n for n in h.names if n not in g.names]; g.m += [g.names.index(h.names[i]) for i in i0]; g.flat += h.flat
    for s in (-1, 1):
        for y, zz, w, hh in W: g.add(box(.008, w, hh, .002), 'win', loc(s * .262, y + .15, .48 + zz)); g.add(box(.012, .010, hh, .003), 'gold', loc(s * .27, y + .15, .48 + zz))
        for y in (-.52, -.40, -.28): g.add(lathe([(.014, 0), (.008, .02), (.008, .14), (.014, .155), (.006, .165), (.006, .54), (.012, .55), (0, .56)], 8) if y == -.52 else lathe([(.012, 0), (.007, .02), (.007, .15), (.012, .16), (0, .17)], 8), 'gold', loc(s * .27, y, .21))
        g.add(tube([(s * .27, -.52, .37), (s * .27, -.21, .37)], .008, 6), 'gold')
    for y in (-.20, .50): g.add(box(.53, .03, .54, .008), 'emerald', loc(0, y, .48))
    roof(g, l + .04, .325, .755, .10, 'ruby'); g.add(lathe([(.03, 0), (.026, .12), (.04, .13), (.04, .15), (.0, .17)], 14), 'brassdark', loc(.12, .2, .82)); g.add(lathe([(.03, 0), (.036, .01), (.036, .075), (.02, .095), (0, .10)], 14), 'brass', loc(-.2, -.56, .56)); g.add(ball(.032, 16), 'trainred', loc(-.2, -.59, .60)); g.add(ball(.032, 16), 'trainred', loc(.2, -.59, .60)); g.make('VanBody', None, r); return out, env
# ------------------------------------------------------------------ the engine
RD, RC, YD, ZB, RB_ = .20, .085, (-.80, -1.235, -1.67), .625, .222      # driving wheel, crank, axles, height and radius of the boiler
def engine():
    root = follow('Engine', .97, .63, .97); g = Geo(); AX = lambda y, r=0: along(0, y, ZB, 1)
    # frame, front beam, cow catcher
    for s in (-1, 1): g.add(plate([[(-.14, .16), (-.14, .40), (-2.26, .40), (-2.26, .22), (-2.0, .15)]], .025, .006), 'framered', flat(s * .115, 0, 0, s)); [g.add(ball(.0062, 6, squash=.6), 'framered', side(s * .1405, y, z, s)) for y in np.linspace(-.22, -2.18, 50) for z in (.375, .245)]; g.add(box(.022, 2.0, .018, .005), 'gold', loc(s * .13, -1.16, .395))
    g.add(box(.64, .05, .12, .012), 'ruby', loc(0, -.13, .20)); g.add(box(.66, .056, .016, .005), 'gold', loc(0, -.13, .262)); g.add(box(.66, .056, .016, .005), 'gold', loc(0, -.13, .138))
    for s in (-1, 1): BU = along(s * .22, -.105, .20); g.add(lathe([(.030, 0), (.030, .020), (.021, .026), (.021, .05), (.040, .054), (.040, .060)], 28), 'ironwork', BU); g.add(lathe([(.038, .052), (.051, .054), (.052, .068), (.047, .073), (.041, .070)], 36), 'gold', BU); g.add(lathe([(.042, .066), (.030, .0695), (.029, .0675), (.018, .0700), (.017, .0680), (.008, .0705), (0, .071)], 36), 'rodoil', BU)
    for i in range(11): x = (i - 5) * .056; g.add(tube([(x * 1.02, -.12, .15), (x * .92, -.005 - abs(x) * .28, .035)], [.011, .008], 6), 'gold')
    g.add(tube([(x * .92, -.005 - abs(x) * .28, .035) for x in np.linspace(-.29, .29, 11)], .013, 8), 'gold')
    # brakes, sand pipes, ash pan, snow on the frame
    for s in (-1, 1):
        for y in YD:
            sh = [(r_ * cos(a), r_ * sin(a)) for r_, A in ((.2025, np.linspace(rad(152), rad(200), 9)), (.2225, np.linspace(rad(200), rad(152), 9))) for a in A]; g.add(plate([sh], .036, .003), 'ironwork', flat(s * .158, y, RD, s)); g.add(tube([(s * .206, y - .19, .415), (s * .206, y - .214, .30), (s * .206, y - .208, .17)], .0075, 8), 'ironwork'); [g.add(screw(.011, .008), 'rodsteel', side(s * .211, y - q, z, s)) for q, z in ((.214, .285), (.2095, .19))]
        g.add(tube([(s * .188, YD[0] - .25, .082), (s * .188, -1.96, .082)], .0065, 8), 'rodsteel')
        for P in ([(.24, -.585, .415), (.215, -.575, .30), (.180, -.600, .10), (.178, -.618, .025)], [(.24, -1.905, .415), (.225, -1.915, .27), (.182, -1.885, .10), (.178, -1.870, .025)]): g.add(tube([(s * a, b, c) for a, b, c in P], .0075, 8), 'copper'); g.add(lathe([(.012, -.008), (.012, .008), (.0075, .010)], 12), 'gold', loc(s * P[0][0], P[0][1], P[0][2] - .02))
        W = [shift(rect(.022, .088, r=.009), x, -.004) for x in np.linspace(-.120, .120, 8)]; g.add(plate([rect(.32, .165, r=.018)] + W, .010, .003), 'ironwork', flat(s * .205, -2.075, .205, s)); g.add(plate([rect(.30, .12)], .004, .001), 'coal', flat(s * .196, -2.075, .205, s)); [g.add(ball(.0070, 8, squash=.6), 'gold', side(s * .217, -2.075 + a * .148, .205 + b * .070, s)) for a in (-1, 0, 1) for b in (-1, 1)]
        g.add(box(.022, .34, .016, .004), 'gold', loc(s * .205, -2.075, .296))
    g.add(box(.40, .31, .17, .008), 'ironwork', loc(0, -2.075, .205)); g.add(box(.26, .24, .006, .001), 'coal', loc(0, -2.075, .116)); g.add(box(.16, .9, .006, .001), 'coal', loc(0, -1.40, .146)); g.add(box(.21, .96, .010, .002), 'ironwork', loc(0, -1.40, .158))
    g.add(drift(-.31, .31, -.160, -.106, .268, .024, 8, 26, 5), 'snow')
    # running boards
    for s in (-1, 1):
        g.add(sweep(rp(*sorted((s * .13, s * .365)), .418, .438, .006), -1.62, -.16, 2), 'brass'); g.add(tube([(s * .368, -1.62, .428), (s * .368, -.16, .428)], .011, 8), 'gold'); g.add(drift(*((-.36, -.235) if s < 0 else (.235, .36)), -1.60, -.52, .436, .040, 4 + s, 6, 34), 'snow')
        for y in np.linspace(-1.55, -.55, 6): g.add(plate([[(0, 0), (.20, 0), (.0, -.07)]], .012, .003), 'gold', Matrix(((s, 0, 0, s * .15), (0, 0, 1, y), (0, 1, 0, .418), (0, 0, 0, 1))))
        g.add(tube([(s * .245, -1.60, .74), (s * .245, -.20, .74)], .0075, 6), 'gold'); [g.add(lathe([(.012, 0), (.012, .03), (0, .034)], 10), 'gold', side(s * .215, y, .74, s)) for y in (-1.5, -.68, -.24)]
    # smokebox with door and wreath
    g.add(lathe([(0, 0), (RB_ - .004, 0), (RB_ + .012, .012), (RB_ + .012, .33), (RB_, .345)], 72), 'blued', AX(-.52)); [g.add(lathe([(RB_ + .008, 0), (RB_ + .024, .006), (RB_ + .024, .030), (RB_ + .008, .036)], 56), 'gold', AX(y)) for y in (-.535, -.205)]
    for i in range(24): a = TAU * i / 24; [g.add(ball(.0085, 6), 'gold', loc((RB_ + .012) * cos(a), y, ZB + (RB_ + .012) * sin(a))) for y in (-.47, -.24)]
    g.add(lathe([(.21, 0), (.21, .012), (.19, .030), (.12, .046), (.04, .054), (0, .055)], 56), 'navy', AX(-.175)); g.add(snowflake(.118, .008), 'gold', AX(-.129)); g.add(hoop(.122, .0050, 48, 6), 'gold', AX(-.128)); [g.add(ball(.0075, 8, squash=.6), 'gemice', AX(-.121) @ rz(TAU * i / 6 + TAU / 12) @ loc(.088, 0, 0)) for i in range(6)]; g.add(hoop(.198, .010, 48), 'gold', AX(-.155)); g.add(lathe([(.035, 0), (.035, .02), (.02, .035), (0, .04)], 16), 'gold', AX(-.122))
    rnd = random.Random(5); leaf = sheet(lambda u, v: ((u - .5) * .040 * sin(pi * min(v * 1.05, 1)) ** .7, v * .075, .014 * sin(pi * v) - .012 * (u * 2 - 1) ** 2), 2, 5, .003)
    for i in range(96): a = TAU * i / 96 * 1.0; R = .150 + rnd.uniform(-.018, .018); g.add(leaf, 'emerald' if i % 3 else 'gememerald' if i % 9 == 0 else 'emerald_s', AX(-.128 + rnd.uniform(-.004, .02)) @ rz(a) @ loc(R, 0, 0) @ rz(rnd.uniform(-.7, .7)) @ rx(rnd.uniform(.1, .6)) @ ry(rnd.uniform(-.5, .5)) @ sc(1.05))
    for i in range(18): a = TAU * i / 18 + .1; g.add(ball(.0125, 10), 'gemruby' if i % 3 else 'gold', AX(-.100) @ loc((.150 + .014 * (-1) ** i) * cos(a), (.150 + .014 * (-1) ** i) * sin(a), 0))
    for s in (-1, 1): g.add(sheet(lambda u, v, s=s: (s * .075 * v * (1 + .1 * sin(u * 6)), (u - .5) * .055 * sin(pi * min(v + .12, 1)) , .018 * sin(pi * v)), 3, 8, .004), 'ruby_s', loc(0, -.098, ZB - .152) @ along(0, 0, 0)); g.add(sheet(lambda u, v, s=s: (s * (.012 + .045 * v) + (u - .5) * .024, -.10 * v, .008 * sin(5 * v)), 2, 8, .004), 'ruby_s', loc(0, -.100, ZB - .155) @ along(0, 0, 0))
    g.add(ball(.017, 12), 'gold', loc(0, -.088, ZB - .152))
    # chimney with a crown
    g.add(lathe([(.105, .19), (.098, .215), (.070, .235), (.060, .26), (.056, .33), (.062, .40), (.082, .435), (.098, .45), (.104, .462), (.104, .478), (.080, .486), (.062, .484), (.052, .45), (.048, .30)], 40), 'gold', loc(0, -.36, ZB)); g.add(lathe([(.062, .27), (.069, .278), (.069, .30), (.0615, .308)], 40), 'ruby', loc(0, -.36, ZB))
    for i in range(10): a = TAU * i / 10; g.add(sheet(lambda u, v: ((.100 + .022 * v) * cos((u - .5) * .56 * (1 - v ** 1.5)), (.100 + .022 * v) * sin((u - .5) * .56 * (1 - v ** 1.5)), .475 + .060 * v), 4, 4, .006), 'gold', loc(0, -.36, ZB) @ rz(a)); g.add(ball(.009, 8), 'gemruby' if i % 2 else 'gemice', loc(0, -.36, ZB) @ rz(a) @ loc(.123, 0, .540))
    # boiler shell in two closed parts and one with a window onto the works
    b = Geo(); wa, wb = -1.46, -.74; rr = RB_; ring = lambda h: [(rr, 0), (rr, h), (rr - .014, h), (rr - .014, 0), (rr, 0)]; b.add(lathe(ring(.22), 56), 'ruby_boiler', loc(0, 0, wb)); b.add(lathe(ring(.18), 56), 'ruby_boiler', loc(0, 0, wa - .18)); b.add(lathe(ring(wb - wa), 16, rad(232), rad(308)), 'ruby_boiler', loc(0, 0, wa)); b.add(lathe(ring(wb - wa), 22, rad(30), rad(150)), 'ruby_boiler', loc(0, 0, wa)); b.make('Boiler', loc(0, 0, ZB) @ rx(-pi / 2), root)
    for y in (-.545, -.66, wb, wa, -1.63): g.add(lathe([(rr - .002, 0), (rr + .010, .004), (rr + .010, .026), (rr - .002, .030)], 56), 'gold', AX(y - .015)); [g.add(ball(.006, 6), 'gold', loc((rr + .012) * cos(a), y, ZB + (rr + .012) * sin(a))) for a in np.linspace(0, TAU, 20, endpoint=False)]
    for a in (rad(150), rad(232), rad(30), rad(308)): x, z = rr * cos(a), -rr * sin(a); g.add(tube([(x * 1.01, wa, ZB + z * 1.01), (x * 1.01, wb, ZB + z * 1.01)], .013, 8), 'gold')
    back = put('WorksBack', None, loc(0, wa + wb, 0) @ rz(pi), root); g.add(box(.030, wb - wa - .01, .36, .004), 'blued', loc(0, (wa + wb) / 2, ZB)); [g.add(box(.30, .012, .30, .003), 'brassdark', loc(0, y, ZB)) for y in (wa + .01, wb - .01)]; gw = Geo()
    B = (-1.305, ZB - .012, .125, 42); G1 = (B[0] + .200, B[1] + .045, .080, 27); G2 = (G1[0] + .130, G1[1] - .030, .0535, 18); G3 = (G2[0] + .095, G2[1] + .055, .058, 20); fix = lambda y, z, x0, x1, r=.010: gw.add(tube([(x0, y, z), (x1, y, z)], r, 8), 'steel')
    def works(name, y, z, x, geo, w, per=None, osc=None):
        M = side(x, y, z, -1); me = geo.mesh(name)
        for pa in (root, back): o = put(name, me, None, pa); anim(o, (lambda f: M @ rz(osc * sin(TAU * w * f / FPS))) if osc else (lambda f: M @ rz(TAU * w * (tick(f / FPS, per) if per else f / FPS))), 470, F1 + 30, .5 if osc else 1)
    q = Geo(); q.add(gear(B[2], B[3], .018, 0), 'gold'); q.add(lathe([(.102, .018), (.102, .040), (.096, .046), (.092, .040), (.092, .020)], 40), 'brass'); q.add(disc(.092, .006, .002, 40), 'brassdark', loc(0, 0, .018)); n = 150; q.add(tube([((.018 + .070 * i / n) * cos(i * .36), (.018 + .070 * i / n) * sin(i * .36), .032) for i in range(n + 1)], .0042, 5), 'bluesteel'); q.add(lathe([(.018, .02), (.018, .05), (.010, .056), (0, .056)], 16), 'gold'); works('Barrel', B[0], B[1], -.060, q, .45)
    q = Geo(); q.add(gear(G1[2], G1[3], .018, 5), 'brass'); q.add(gear(.030, 10, .03, 0), 'steel', loc(0, 0, .015)); q.add(ball(.011, 10), 'gemruby', loc(0, 0, .046)); works('Gear1', G1[0], G1[1], -.060, q, -.45 * B[2] / G1[2])
    q = Geo(); q.add(gear(G2[2], G2[3], .016, 5), 'gold'); q.add(ball(.010, 10), 'gemruby', loc(0, 0, .022)); works('Gear2', G2[0], G2[1], -.061, q, .45 * B[2] / G2[2])
    q = Geo(); q.add(hoop(.062, .0065, 36, 8), 'gold'); [q.add(tube([(0, 0, 0), (.062 * cos(a), .062 * sin(a), 0)], .004, 6), 'gold') for a in (0, TAU / 3, 2 * TAU / 3)]; [q.add(ball(.009, 8), 'steel', loc(.069 * cos(a), .069 * sin(a), 0)) for a in np.linspace(0, TAU, 8, endpoint=False)]; q.add(tube([((.006 + .028 * i / 60) * cos(i * .42), (.006 + .028 * i / 60) * sin(i * .42), -.010) for i in range(61)], .0018, 4), 'bluesteel'); q.add(ball(.010, 10), 'gemruby', loc(0, 0, .008)); works('Balance', G3[0], G3[1], -.118, q, 3., None, 2.4)
    for y, z in (B[:2], G1[:2], G2[:2], G3[:2]): fix(y, z, -.01, -.115); gw.add(lathe([(.020, 0), (.020, .004), (.010, .006), (0, .006)], 14), 'gemruby', side(-.026, y, z))
    gw.add(plate([[(-.07, -.013), (.20, .03), (.205, .055), (-.07, .013)]], .010, .003), 'gold', flat(-.128, B[0], B[1], -1)); gw.add(screw(.014, .008), 'bluesteel', side(-.138, B[0] + .185, B[1] + .040)); gw.add(screw(.014, .008), 'bluesteel', side(-.138, B[0], B[1])); gw = gw.mesh('worksfix'); [put('WorksFix', gw, None, pa) for pa in (root, back)]
    # dome, bell, whistle, pipes
    g.add(lathe([(.120, .195), (.110, .225), (.088, .245), (.084, .29), (.080, .325), (.060, .362), (.030, .380), (.014, .386), (.020, .398), (.012, .412), (0, .418)], 40), 'gold', loc(0, -.92, ZB)); g.add(hoop(.086, .010, 40), 'ruby', loc(0, -.92, ZB + .262))
    g.add(tube([(-.055, -.66, ZB + .20), (-.055, -.66, ZB + .33), (-.03, -.66, ZB + .368), (.03, -.66, ZB + .368), (.055, -.66, ZB + .33), (.055, -.66, ZB + .20)], .009, 8), 'gold'); g.add(box(.15, .05, .02, .006), 'brass', loc(0, -.66, ZB + .225))
    q = Geo(); q.add(lathe([(.047, -.098), (.050, -.094), (.040, -.075), (.030, -.045), (.026, -.022), (.012, -.010), (0, -.008)], 24), 'gold'); q.add(ball(.010, 10, (0, 0, -.098)), 'steel'); o = q.make('Bell', None, root); anim(o, lambda f: loc(0, -.66, ZB + .366) @ rx(.55 * sin(TAU * 1.5 * f / FPS)), 560, F1 + 10)
    for s in (-1, 1): g.add(tube([(s * .10, -.92, ZB + .245), (s * .19, -.80, ZB + .16), (s * .238, -.62, ZB + .06), (s * .25, -.45, ZB - .06), (s * .27, -.38, .34)], .014, 8), 'copper')
    # turning key
    q = Geo(); q.add(lathe([(.030, -.02), (.030, .02), (.018, .03), (.014, .05), (.014, .13), (.022, .14), (.022, .15), (0, .155)], 16), 'goldsatin'); kp = [(cos(a), sin(a)) for a in np.linspace(0, TAU, 30, endpoint=False)]; q.add(plate([[(-.012 + .0, -.03), (.012, -.03), (.012, .02), (-.012, .02)]], .012, .003), 'goldsatin', loc(0, .006, .16) @ rx(pi / 2)); [q.add(plate([[(s * .062 + .052 * a, .035 + .042 * b_) for a, b_ in kp], [(s * .066 + .026 * a, .035 + .020 * b_) for a, b_ in kp]], .016, .005), 'goldsatin', loc(0, .008, .155) @ rx(pi / 2)) for s in (-1, 1)]; o = q.make('Key', None, root); anim(o, lambda f: loc(0, -1.30, ZB + rr) @ rz(TAU * .55 * f / FPS), 470, F1 + 30); g.add(lathe([(.055, -.02), (.055, .008), (.045, .016), (.032, .016)], 24), 'brass', loc(0, -1.30, ZB + rr))
    # headlamp
    g.add(box(.15, .13, .022, .006), 'gold', loc(0, -.215, ZB + .245)); g.add(lathe([(.060, 0), (.064, .01), (.064, .10), (.078, .118), (.078, .130), (.060, .130), (.050, .09), (0, .06)], 32), 'gold', along(0, -.27, ZB + .330)); g.add(lathe([(.0, .0), (.054, 0), (.050, .012), (.030, .022), (0, .026)], 28), 'lens', along(0, -.170, ZB + .330)); g.add(lathe([(.022, 0), (.026, .02), (.036, .03), (.012, .048), (0, .05)], 12), 'gold', loc(0, -.215, ZB + .39))
    # cab
    cy, cl_, cz, ch = -1.93, .60, .42, .52; cab = Geo(); panel_wall(cab, cl_, ch, cz, .325, 'emerald_side', [(-.12, .09, .20, .25), (.14, .09, .20, .25)]); cab.add(box(.62, cl_, .025, .006), 'walnut', loc(0, 0, cz))
    cab.add(plate([rect(.60, ch), shift(rect(.13, .17, r=.03), -.20, .10), shift(rect(.13, .17, r=.03), .20, .10)], .025, .005), 'emerald', front(0, cl_ / 2 - .03, cz + ch / 2)); roof(cab, cl_ + .16, .37, cz + ch, .085, 'ruby'); [cab.add(ball(.016, 10), 'gold', loc(s * .327, y, cz + ch - .02)) for s in (-1, 1) for y in (-.28, .28)]
    for s in (-1, 1): cab.add(text('24', .10, .010, .003, res=0), 'gold', Matrix(((0, 0, s, s * .327), (s, 0, 0, 0), (0, 1, 0, cz + .10), (0, 0, 0, 1)))); cab.add(lathe([(.075, 0), (.075, .008), (.068, .012), (.064, .004)], 32), 'gold', side(s * .326, 0, cz + .10, s))
    cab.add(lathe([(0, 0), (.20, 0), (.20, .05), (.18, .06), (0, .06)], 40), 'copper', along(0, .23, ZB, -1)); cab.add(plate([rect(.17, .13, r=.03)], .012, .003), 'fire', along(0, .155, ZB - .05, -1)); cab.add(plate([rect(.21, .17, r=.04), rect(.16, .12, r=.03)], .02, .005), 'gold', along(0, .158, ZB - .05, -1)); [cab.add(lathe([(.028, 0), (.028, .012), (.022, .012), (.022, .006), (0, .006)], 20), 'gold', along(x, .165, ZB + .10, -1)) for x in (-.09, 0, .09)]
    # the driver, a carved brass nutcracker
    cab.add(lathe([(.06, 0), (.065, .10), (.055, .17), (.03, .19), (0, .195)], 20), 'ruby', loc(-.17, -.10, cz + .085 + .02)); cab.add(ball(.046, 18, (-.17, -.10, cz + .085 + .245)), 'pearl'); cab.add(lathe([(.050, 0), (.050, .012), (.044, .014), (.046, .07), (.040, .076), (0, .078)], 20), 'navy', loc(-.17, -.10, cz + .085 + .268)); cab.add(hoop(.047, .006, 20), 'gold', loc(-.17, -.10, cz + .085 + .282)); cab.add(box(.012, .03, .034, .004), 'snow', loc(-.214, -.10, cz + .085 + .222)); cab.add(ball(.006, 8, (-.213, -.083, cz + .085 + .252)), 'black'); cab.add(ball(.006, 8, (-.213, -.117, cz + .085 + .252)), 'black'); cab.add(tube([(-.20, -.06, cz + .085 + .15), (-.27, .0, cz + .085 + .13), (-.31, .05, cz + .085 + .175)], .016, 8), 'ruby')
    cab.make('Cab', loc(0, cy, 0), root); g.make('EngineBody', None, root)
    # wheels
    al = lambda f, r: -(TS(f)) / r; dw = axle(RD, 12, .155, RC, pi / 2, True).mesh('driver')
    def zoff(f, y): s = TS(f); a, b_ = at(s - .34), at(s - 1.60); return float(at(s + y)[2] - (a[2] + (b_[2] - a[2]) * (-y - .34) / 1.26))
    for y in YD: o = put('Driver', dw, None, root); anim(o, lambda f, y=y: loc(0, y, RD + zoff(f, y)) @ rx(al(f, RD)), F0, F1, .5)
    for y in (-.27, -.52): o = put('Pilot', _small[0], None, root); anim(o, lambda f, y=y: loc(0, y, .09 + zoff(f, y)) @ rx(al(f, .09)), F0, F1, .5)
    # motion on both sides
    def cup(q, x, y, z): q.add(lathe([(.0055, 0), (.0055, .008), (.0105, .012), (.0110, .026), (.0080, .030), (.0030, .033), (.0030, .037), (0, .038)], 14), 'gold', loc(x, y, z))
    def fluted(q, st, t, e, s, y0=0., mat_='rodsteel'):
        """Rod with bearings at the stations st, milled hollow between them, on an oily core."""
        l = st[-1] - st[0]; Q = [(e * cos(a), e * sin(a)) for a in np.linspace(rad(40), rad(320), 18)] + [(l + e * cos(a), e * sin(a)) for a in np.linspace(rad(-140), rad(140), 18)]; W = []
        for a, b in zip(st, st[1:]): W.append([(x_ + a - st[0], y_) for x_, y_ in shift(rect(b - a - 2.9 * e, .72 * e, r=.30 * e), (b - a) / 2, 0)])
        q.add(plate([Q] + W, t, .0025), mat_, flat(0, y0, 0, s)); q.add(box(t * .45, l - e, e * .9, .001), 'rodoil', loc(s * t * .25, y0 + l / 2, 0))
        for y in st:
            y = y - st[0] + y0; q.add(lathe([(e * 1.10, 0), (e * 1.10, t + .004), (e * .98, t + .007), (e * .80, t + .007), (e * .78, t + .004), (0, t + .004)], 28), 'gold', side(0, y, 0, s)); q.add(lathe([(e * .56, 0), (e * .56, .011), (e * .46, .014), (0, .014)], 6), 'rodsteel', side(s * (t + .003), y, 0, s)); q.add(tube([(s * (t + .0125), y - e * .75, -e * .1), (s * (t + .0125), y + e * .75, e * .1)], .0022, 5), 'gold'); cup(q, s * t * .5, y, e * 1.02)
            for k in (-1, 1): q.add(lathe([(.0052, 0), (.0052, .004), (.0025, .0055), (0, .0055)], 6), 'rodsteel', side(s * t, y + k * e * 1.55, 0, s))
    def rod(l, w, t, m1='steel', e=.030): P = [(e * cos(a), e * sin(a)) for a in np.linspace(pi * .75, pi * 1.25 + .0, 8)]; Q = [(0 + e * cos(a), e * sin(a)) for a in np.linspace(rad(40), rad(320), 14)] + [(l + e * cos(a), e * sin(a)) for a in np.linspace(rad(-140), rad(140), 14)]; return plate([Q], t, .004)
    for s, ph in ((-1, 0.), (1, pi / 2)):
        th = lambda f, ph=ph: al(f, RD) + ph; X = lambda d, s=s: s * d
        q = Geo(); lr = YD[0] - YD[2]; fluted(q, [YD[2], YD[1], YD[0]], .020, .030, s, YD[2]); o = q.make('SideRod', None, root); anim(o, lambda f: loc(X(.222), RC * cos(th(f)), RD + RC * sin(th(f))), F0, F1, .5)
        Lr = .60; yh = lambda f: YD[1] + RC * cos(th(f)) + sqrt(Lr * Lr - (RC * sin(th(f))) ** 2)
        q = Geo(); fluted(q, [0., Lr], .018, .027, s, 0., 'rodsteel'); o = q.make('ConRod', None, root); anim(o, lambda f: loc(X(.256), YD[1] + RC * cos(th(f)), RD + RC * sin(th(f))) @ rx(-asin(RC * sin(th(f)) / Lr)), F0, F1, .5)
        q = Geo(); q.add(box(.05, .085, .075, .010), 'gold', loc(0, 0, 0)); q.add(tube([(0, .03, 0), (0, .30, 0)], .012, 14), 'rodsteel'); q.add(tube([(0, 0, 0), (0, -.01, -.075)], .010, 8), 'rodsteel'); cup(q, 0, 0, .060); [q.add(box(.052, .080, .010, .002), 'copper', loc(0, 0, k * .041)) for k in (-1, 1)]; [q.add(screw(.0085, .006), 'rodsteel', side(s * .025, a * .030, b * .022, s)) for a in (-1, 1) for b in (-1, 1)]; q.add(lathe([(.020, 0), (.020, .010), (.012, .013), (0, .013)], 6), 'rodsteel', side(s * .025, 0, 0, s)); o = q.make('Crosshead', None, root); anim(o, lambda f: loc(X(.290), yh(f), RD), F0, F1, .5)
        # return crank, eccentric rod, link and valve rod
        E = lambda f: (YD[1] + RC * cos(th(f)) * .35 + .045 * cos(th(f) + 1.9), RD + RC * sin(th(f)) * .35 + .045 * sin(th(f) + 1.9)); PV = (-.90, .365); Rl, Le = .085, .345
        def foot(f):
            e = E(f); d = hypot(PV[0] - e[0], PV[1] - e[1]); c = (Rl * Rl + d * d - Le * Le) / (2 * Rl * d); return atan2(e[1] - PV[1], e[0] - PV[0]) + acos(max(-1, min(1, c)))
        q = Geo(); q.add(rod(Le, .02, .012, e=.016), 'rodsteel', flat(0, 0, 0, s)); [q.add(lathe([(.017, -.004), (.017, .018), (0, .021)], 12), 'gold', side(0, y, 0, s)) for y in (0, Le)]; o = q.make('EccRod', None, root)
        def ef(f): e = E(f); a = foot(f); w = (PV[0] + Rl * cos(a), PV[1] + Rl * sin(a)); return loc(X(.318), *e) @ rx(atan2(w[1] - e[1], w[0] - e[0]))
        anim(o, ef, F0, F1, .5); q = Geo(); q.add(plate([[(.092 * cos(a), .022 * sin(a)) for a in np.linspace(0, TAU, 24, endpoint=False)], [(.060 * cos(a), .009 * sin(a)) for a in np.linspace(0, TAU, 20, endpoint=False)]], .016, .003), 'gold', flat(0, 0, 0, s)); o = q.make('Link', None, root); anim(o, lambda f: loc(X(.300), *PV) @ rx(foot(f)), F0, F1, .5)
        q = Geo(); q.add(tube([(0, 0, 0), (0, .36, -.03), (0, .52, -.03)], .008, 10), 'rodsteel'); o = q.make('ValveRod', None, root); anim(o, lambda f: loc(X(.292), PV[0] - .30 * cos(foot(f)) * .16, .385), F0, F1, .5)
        # cylinder, slide bars, steam chest
        k = Geo(); k.add(lathe([(0, 0), (.070, 0), (.082, .008), (.082, .026), (.074, .032), (.074, .218), (.082, .224), (.082, .242), (.070, .250), (.030, .256), (.026, .275), (0, .278)], 32), 'gold', along(X(.290), -.50, RD)); k.add(lathe([(.0755, .045), (.0765, .05), (.0765, .20), (.0755, .205)], 32), 'ruby', along(X(.290), -.50, RD)); [k.add(screw(.009, .007), 'steel', along(X(.290), -.252, RD) @ loc(.056 * cos(a), .056 * sin(a), 0)) for a in np.linspace(0, TAU, 8, endpoint=False)]
        k.add(lathe([(0, 0), (.036, 0), (.042, .006), (.042, .20), (.036, .206), (.015, .21), (0, .222)], 20), 'copper', along(X(.290), -.485, RD + .125)); k.add(box(.05, .16, .10, .01), 'brass', loc(X(.265), -.38, RD + .09))
        for dz in (-.054, .054): k.add(box(.034, .25, .014, .003), 'rodsteel', loc(X(.290), -.62, RD + dz)); [k.add(screw(.0075, .006), 'gold', loc(X(.290), y, RD + dz + (.007 if dz > 0 else -.007)) @ (rx(0) if dz > 0 else rx(pi))) for y in (-.515, -.535, -.705, -.725)]
        cup(k, X(.290), -.62, RD + .061); k.add(drift(*sorted((X(.262), X(.318))), -.470, -.300, RD + .158, .022, 6 + s, 5, 14), 'snow')
        for y in (-.462, -.288): k.add(tube([(X(.290), y, RD - .070), (X(.290), y, RD - .100), (X(.300), y + .012, RD - .128)], .0065, 8), 'copper'); k.add(ball(.0115, 10), 'gold', loc(X(.290), y, RD - .092)); k.add(tube([(X(.290), y, RD - .092), (X(.322), y, RD - .086)], .0030, 6), 'rodsteel')
        k.add(box(.035, .02, .24, .005), 'brass', loc(X(.290), -.745, RD + .10)); k.make('Cylinder', None, root)
    bulb((-.12, -1.08, ZB + .13), .9, (1., .62, .28), .03, 'WorksLight', root); bulb((-.05, -1.98, ZB + .02), 15., (1., .36, .08), .06, 'FireLight', root)
    [setattr(o_, 'visible_glossy', False) for o_ in D.objects if o_.type == 'LIGHT' and o_.name.startswith(('WorksLight', 'FireLight'))]
    l = D.lights.new('Headlamp', 'SPOT'); l.energy = 260; l.color = (1., .68, .36); l.spot_size = rad(48); l.spot_blend = .7; l.shadow_soft_size = .04; put('Headlamp', l, loc(0, -.10, ZB + .33) @ rx(rad(90 - 9)), root)
    return root
# ------------------------------------------------------------------ steam, letters in the wind, light
CAM = L.camera()
def chimney(te):
    s = TS(te); a, b = at(s - .34), at(s - 1.60); return np.array((loc(*((a + b) / 2)) @ LOOKM(V(a - b)) @ loc(0, .97, 0) @ V((0, -.36, ZB + .50, 1)))[:3])
def eye(f): return np.array([np.interp(f, np.arange(len(CAM)), CAM[:, k]) for k in range(3)])
GREY = 'grey=1' in sys.argv
def puffs():
    """Many thin cards that overlap, stretched along the trail, uneven in size and time. They grow and fade with age, and fade when the lens comes close.
    Two of three cards are small and short-lived and close the trail near the chimney, the third grows and makes the tail. No pixel sees more than about 9 cards: Cycles stops at 12 transparent layers and paints the rest black. Recount with work/train/layers.py after a change."""
    if GREY: return
    r = random.Random(3); me = Geo().add(disc_(.86, 24), 'steam').mesh('puff', 180); step = TAU * RD / 5
    for i in range(-10, int((TS(FS) - 4.45) / step)):
        idle = i < 1
        if i == 0: continue
        if i == 1: r = random.Random(3)
        te = 562 + (i + 10) * 3.4 if idle else arrive(4.45 + (i + r.uniform(-.35, .35)) * step); P = chimney(te); d = tan(TS(te) - .36); v0 = 0 if idle else (TS(te + 1) - TS(te)) * FPS; life = r.uniform(.8, 1.3) if idle else r.uniform(1.1, 1.6) if i % 3 == 0 else r.uniform(.34, .62)
        g = r.choice((.72, .85, 1., 1.15, 1.35)) * r.uniform(.9, 1.1) * (.55 if idle else 1); k = r.gauss(0, .55); up = r.uniform(.70, 1.30); dr = r.uniform(.28, .38); tw = r.gauss(0, .25); o = put('Puff', me)
        def where(t): m = v0 * dr * (1 - exp(-3.2 * t)) / 3.2; w = .20 * k * t; return V((P[0] + d[0] * m + d[1] * w, P[1] + d[1] * m - d[0] * w, P[2] + up * (.50 * (1 - exp(-2.0 * t)) + .20 * t)))
        def fn(f, where=where, d=d, g=g, tw=tw, idle=idle, te=te):
            t = max((f - te) / FPS, 0); p = where(t); z = (V(eye(f)) - p).normalized(); x = V((-d[0], -d[1], .16)); x = x - z * x.dot(z); c = min(x.length / .5, 1); x = x.normalized() if x.length > 1e-4 else z.orthogonal().normalized(); y = z.cross(x); q = g * (.17 + .48 * (1 - exp(-1.5 * t))); st = 1 if idle else 1 + .75 * c
            return Matrix(((x[0], y[0], z[0], p[0]), (x[1], y[1], z[1], p[1]), (x[2], y[2], z[2], p[2]), (0, 0, 0, 1))) @ rz(tw * (1 + t)) @ sc(q * st, q, q)
        f0, f1 = int(te), int(te + .84 * life * FPS) + 1; anim(o, fn, f0, f1); show(o, f0, f1); fr = np.arange(f0, f1 + 1); u = np.clip((fr - te) / FPS / life, 0, 1); near = np.array([min(max(((V(eye(f)) - where(max((f - te) / FPS, 0))).length - 1.2) / 1.8, 0), 1) for f in fr]); curves(o, 'color', fr, np.stack([np.clip(u * 14, 0, 1) * (1 - u) ** 1.7 * .86 * near, 1.5 * np.exp(-u * 13), .22 * np.exp(-u * 3), u * 0 + 1], 1)); o.visible_shadow = False
def disc_(r, n): return np.array([(0, 0, 0)] + [(r * cos(TAU * i / n), r * sin(TAU * i / n), 0) for i in range(n)]), [[0, 1 + i, 1 + (i + 1) % n] for i in range(n)]
def wisps():
    """Leaking steam: short white breaths from the drain cocks of both cylinders on every stroke, and thin rags between the wheels."""
    if GREY: return
    r = random.Random(31); me = D.meshes['puff']; k = 0
    for j in range(150):
        te = 596 + j * 1.02
        if te > FS: break
        s = -1 if j % 2 else 1; cyl = j % 4 < 2; q = TS(te) - ((.29 if j % 8 < 4 else .46) if cyl else r.uniform(.7, 1.9)); P = V(warp([(s * (.32 if cyl else .27), 0, H + (.07 if cyl else .06))], q)[0]); t = tan(q); v0 = (TS(te + 1) - TS(te)) * FPS; life = r.uniform(.26, .44); out = r.uniform(.55, 1.05) if cyl else r.uniform(.15, .4); up = r.uniform(.05, .45); al = r.uniform(.42, .62) if cyl else r.uniform(.22, .38); g = r.uniform(.7, 1.25); a0 = r.uniform(0, 6); o = put('Wisp', me)
        def where(x, P=P, t=t, s=s, v0=v0, out=out, up=up): m = v0 * .62 * (1 - exp(-3.6 * x)) / 3.6; w = s * out * (1 - exp(-4 * x)) / 4; return V((P[0] + t[0] * m + t[1] * w, P[1] + t[1] * m - t[0] * w, P[2] + up * x))
        def fn(f, where=where, t=t, te=te, g=g, a0=a0):
            x_ = max((f - te) / FPS, 0); p = where(x_); z = (V(eye(f)) - p).normalized(); x = V((-t[0], -t[1], .1)); x = x - z * x.dot(z); c = min(x.length / .5, 1); x = x.normalized() if x.length > 1e-4 else z.orthogonal().normalized(); y = z.cross(x); q = g * (.045 + .26 * (1 - exp(-3.4 * x_)))
            return Matrix(((x[0], y[0], z[0], p[0]), (x[1], y[1], z[1], p[1]), (x[2], y[2], z[2], p[2]), (0, 0, 0, 1))) @ rz(.3 * sin(a0)) @ sc(q * (1 + .6 * c), q, q)
        f0, f1 = int(te), int(te + life * FPS) + 1; anim(o, fn, f0, f1); show(o, f0, f1); fr = np.arange(f0, f1 + 1); u = np.clip((fr - te) / FPS / life, 0, 1); near = np.array([min(max(((V(eye(f)) - where(max((f - te) / FPS, 0))).length - .9) / .9, 0), 1) for f in fr]); curves(o, 'color', fr, np.stack([np.clip(u * 9, 0, 1) * (1 - u) ** 1.4 * al * near, u * 0, .30 * (1 - u), u * 0 + 1], 1)); o.visible_shadow = False
def burst(name, n, seed, lo, hi, mat_, up=.7, coarse=False):
    """n separate grains in a flat dome of radius 1. The object is scaled up to let the cloud grow."""
    r = random.Random(seed); g = Geo(); o8 = (np.array([(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)], float), [[0, 2, 4], [2, 1, 4], [1, 3, 4], [3, 0, 4], [2, 0, 5], [1, 2, 5], [3, 1, 5], [0, 3, 5]])
    for i in range(n):
        a = r.uniform(0, TAU); d = r.random() ** .6; h = up * r.random() ** 1.5 * (1 - .5 * d); q = lo * (hi / lo) ** (r.random() ** 2.6); v, f = ball(1., 7) if coarse else o8; v = np.array([V(p) * (1 + (.7 if coarse else .3) * noise.noise(V(p) * 1.7 + V((i * 9.1, seed, 0)))) for p in v]); g.add((v, f), mat_, loc(d * cos(a), d * sin(a), h) @ rz(r.uniform(0, 6)) @ rx(r.uniform(0, 6)) @ sc(q, q * r.uniform(.5, 1), q))
    return g.mesh(name)
def throw(name, me, te, P, vel, R0, life, fall=1.2, rate=4.5, a0=0., keep=.25, tail=1., floor=None):
    """A cloud of grains: grows fast, is carried along by vel, sinks, and goes out grain by grain."""
    o = put(name, me); P = np.asarray(P, float); vel = np.asarray(vel, float)
    def fn(f): x = max((f - te) / FPS, 0); m = vel * (1 - exp(-3.2 * x)) / 3.2; return loc(P[0] + m[0], P[1] + m[1], P[2] + m[2] - fall * x * x) @ rz(a0) @ sc(R0 * (.12 + .88 * (1 - exp(-rate * x))))
    f0, f1 = int(te), int(te + life * FPS) + 1; anim(o, fn, f0, f1); show(o, f0, f1); fr = np.arange(f0, f1 + 1); u = np.clip(((fr - te) / FPS / life - keep) / (1 - keep), 0, 1) ** tail; curves(o, 'color', fr, np.stack([u, u * 0, u * 0, u * 0 + 1], 1)); return o
def shaken():
    """When a pier or a roadway clicks home, loose snow jumps off its ledges and powder flies out of the joints. Real grains, no cards."""
    r = random.Random(21); dm = [burst(f'dust{k}', 190, k, .0060, .028, 'dust') for k in range(3)]; cm = [burst(f'crumb{k}', 11, 40 + k, .012, .045, 'snow', .5, True) for k in range(3)]
    for i in range(NSEG):
        q0 = QA + i * SEG; tr = click(i); tb = tr - BODY; Pz = lambda x, y, z: warp([(x, y, z)], q0)[0]
        def side_(y, sd): t = tan(q0 + y); return np.array((sd * t[1], -sd * t[0], 0.))
        for y in (.12, SEG * .5, SEG - .12): throw('Dust', dm[r.randrange(3)], tb * FPS, Pz(-.52, y, .06), side_(y, -1) * r.uniform(.5, 1.1) + (0, 0, r.uniform(.3, .7)), r.uniform(.35, .55), r.uniform(.55, .8), .8, a0=r.uniform(0, 6))
        for y, sd in ((.25, -1), (1.0, -1), (1.75, -1), (2.25, -1), (.6, 1), (1.8, 1)): throw('Dust', dm[r.randrange(3)], tr * FPS, Pz(sd * .47, y, 2.03), side_(y, sd) * r.uniform(.4, 1.) + (0, 0, r.uniform(-.1, .5)), r.uniform(.28, .46), r.uniform(.6, .95), 1.1, a0=r.uniform(0, 6))
        if i > 1:
            for y, sd in ((.4, -1), (1.3, -1), (2.0, -1), (1.2, 1)): P = Pz(sd * .47, y, 2.07); up = r.uniform(.2, .9); throw('Crumb', cm[r.randrange(3)], tr * FPS, P, side_(y, sd) * r.uniform(.5, 1.2) + (0, 0, up), r.uniform(.35, .6), min(sqrt(max(P[2], .1) / 3.6) + .08, .95), 3.6, 2.2, r.uniform(0, 6), .97)
def spray():
    """Powder that the wheels throw up from the rails."""
    r = random.Random(77); wm = [burst(f'spray{k}', 150, 60 + k, .0070, .034, 'dust', .6) for k in range(3)]
    for j in range(106):
        te = 597 + j * 1.42 + r.uniform(-.3, .3)
        if te > FS - 6: break
        s = 1 if j % 3 == 0 else -1; q = TS(te) - r.choice((.10, .27, .62, 1.05, 1.5, 2.6, 3.6)); P = warp([(s * .235, 0, H - .035)], q)[0]; t = tan(q); v0 = (TS(te + 1) - TS(te)) * FPS; out = s * r.uniform(.35, .95); m = v0 * r.uniform(.72, .98)
        throw('Spray', wm[j % 3], te, P, (t[0] * m + t[1] * out, t[1] * m - t[0] * out, r.uniform(.5, 1.3)), r.uniform(.16, .30), r.uniform(.36, .60), 1.3, 6., r.uniform(0, 6), .1)
def embers():
    """Sparks from the chimney that rise in the steam and go out."""
    r = random.Random(9); me = Geo().add(ball(1., 6), 'emberp').mesh('ember')
    for i in range(70):
        te = 594 + i * 2.15 + r.random(); P = chimney(te); d = tan(TS(te) - .36); v0 = (TS(te + 1) - TS(te)) * FPS; life = r.uniform(.5, 1.1); dr, w, up, ph, sz = r.uniform(.3, .75), r.gauss(0, .35), r.uniform(.6, 1.5), r.uniform(0, 6), r.uniform(.006, .012); o = put('Ember', me)
        def fn(f, te=te, P=P, d=d, v0=v0, life=life, dr=dr, w=w, up=up, ph=ph, sz=sz): t = max((f - te) / FPS, 0); m = v0 * dr * (1 - exp(-2. * t)) / 2.; q = w * t + .05 * sin(9 * t + ph); return loc(P[0] + d[0] * m + d[1] * q, P[1] + d[1] * m - d[0] * q, P[2] + up * t - .5 * t * t + .03 * sin(11 * t + ph)) @ sc(max(sz * (1 - t / life) ** .5 if t < life else 0, 1e-4))
        f0, f1 = int(te), int(te + life * FPS) + 1; anim(o, fn, f0, f1); show(o, f0, f1)
def loose(env):
    """Letters that the wind takes from the open wagon."""
    r = random.Random(11); me = Geo(); me.add(sheet(lambda u, v: ((u - .5) * .15, (v - .5) * .10, .020 * sin(pi * u) + .008 * sin(2 * pi * v)), 8, 5, .003), 'paper2'); me.add(lathe([(.013, 0), (.0145, .002), (.012, .005), (0, .0045)], 12), 'gemwax', loc(0, 0, .021)); me = me.mesh('letter')
    for i in range(26):
        te = 602 + i * 5.3 + r.uniform(-2, 2); big = 1.55 if te > 690 else 1.; s = TS(te) - 5.08 + r.uniform(-.4, .4); P = at(s); d = tan(s); v0 = (TS(te + 1) - TS(te)) * FPS; a, b, c, k = [r.uniform(-1, 1) for _ in range(4)]; o = put('Letter', me); ax = V((a, b, c)).normalized()
        dg = (.22, .55)[i % 2]
        def fn(f, P=P, d=d, te=te, v0=v0, k=k, ax=ax, a=a, dg=dg, big=big): t = max((f - te) / FPS, 0); k_ = big * (1 if te > 690 else max(1 - ease(f, 648, 662), 1e-3)); m = v0 * (1 - exp(-dg * t)) / dg; w = -(.25 + 1.15 * t * (.7 + .3 * k)) + .12 * sin(5 * t + a * 3); return loc(P[0] + d[0] * m + d[1] * w, P[1] + d[1] * m - d[0] * w, P[2] + .62 + 1.05 * t - .62 * t * t + .06 * sin(7 * t + k)) @ Matrix.Rotation(5.5 * t + a, 4, ax) @ sc(k_)
        f0 = int(te); f1 = int(te + 2.6 * FPS)
        if 630 < te < 690: D.objects.remove(o); continue      # there they would only be pale out-of-focus blobs beside the viaduct
        f1 = f1 if te > 690 else min(f1, 663); anim(o, fn, f0, f1); show(o, f0, f1)
def lights():
    r = follow('LightCar', 2.4, .8)
    def A(p, to, sx, sy, e, col, n, spread=180): o = area(p, to, sx, sy, e, col, n, False, spread); M = o.matrix_world.copy(); o.parent = r; o.matrix_local = loc(*p) @ (V(to) - V(p)).to_track_quat('-Z', 'Y').to_matrix().to_4x4(); return o
    A((-3.2, 4.0, 2.7), (0, .7, .55), 1.0, 2.0, 200, (1., .72, .43), 'TrainKey', 70); A((-2.2, -2.2, 3.0), (0, -1.6, .4), .5, 5.0, 110, (1., .74, .46), 'TrainStrip', 100); A((3.2, -2.6, 3.3), (0, .3, .5), .8, 6.0, 640, (.34, .58, 1.), 'TrainRim'); A((-2.6, 9.4, 2.6), (.2, 4.9, -.7), 1.0, 2.8, 230, (1., .72, .44), 'SnapKey'); A((2.6, 8.2, 2.2), (0, 4.6, -.2), .6, 2.8, 120, (.36, .60, 1.), 'SnapRim', 80); A((-4.6, 2.0, -.4), (0, .6, -1.2), 1.6, 5.0, 45, (.40, .60, 1.), 'TrainLow')
# ------------------------------------------------------------------ station and tunnel
def station():
    """Track on the ground, tunnel portal at y -0.1, platform on the left. y is the arc length."""
    g = Bend(); deck(g, QA + .02, -.02, 5); g.add(sweep([(-.33, 0), (.33, 0), (.33, 2.0), (-.33, 2.0)], .5, QA, 16), 'stone'); put('TrackStart', g.unit('trackstart', 0, np.zeros(3)))
    # slot in the ground where the wagons come up: a black opening with a gold frame, low walls and lamps
    p = Bend(); y0, y1 = -1.62, -.02; f0 = lambda x0, x1, a, b, z, m: p.add(sweep(rp(x0, x1, 0, z, .008), a, b, 8), m)
    f0(-.42, .42, y0, y1, .018, 'slot')
    for sx in (-1, 1): f0(*sorted((sx * .42, sx * .50)), y0 - .08, y1 + .25, .10, 'stone'); f0(*sorted((sx * .41, sx * .51)), y0 - .09, y1 + .26, .125, 'gold') if 0 else None; p.add(sweep(rp(*sorted((sx * .405, sx * .515)), .10, .125, .008), y0 - .09, y1 + .26, 9), 'gold'); p.add(drift(*sorted((sx * .50, sx * .72)), y0 - .1, y1 + .25, .0, .10, sx, 6, 26), 'snow')
    f0(-.50, .50, y0 - .10, y0, .10, 'stone'); p.add(sweep(rp(-.515, .515, .10, .125, .008), y0 - .11, y0 + .01, 1), 'gold')
    v = np.vstack(p.v); P = at(v[:, 1]); t = tan(v[:, 1]); p.v = [np.stack([P[:, 0] + t[:, 1] * v[:, 0], P[:, 1] - t[:, 0] * v[:, 0], v[:, 2]], 1)]; p.make('Slot')
    # platform
    b = Geo(); y0, y1 = 2.90, 4.52
    b.add(sweep(rp(-1.30, -.56, -.03, .20, .02), y0, y1, 12), 'stone'); b.add(sweep(rp(-1.32, -.53, .20, .235, .012), y0, y1, 12), 'gold'); b.add(sweep(rp(-1.27, -.62, .232, .242, .004), y0 + .04, y1 - .04, 12), 'navy_s'); b.add(sweep(rp(-.63, -.60, .238, .248, .003), y0 + .04, y1 - .04, 12), 'goldsatin'); b.add(drift(-1.30, -1.08, y0, y1, .235, .07, 2, 7, 40), 'snow')
    for y in (3.12, 3.62, 4.12):
        b.add(lathe([(.05, 0), (.05, .03), (.03, .05), (.022, .08), (.018, .50), (.026, .52), (.018, .54), (.018, .74), (.045, .78), (.05, .80), (0, .80)], 16), 'gold', loc(-.93, y, .24))
        for s in (-1, 1): b.add(tube([(-.93 + s * .02, y, .82), (-.93 + s * .12, y, .92), (-.93 + s * .24, y, 1.045)], .011, 6), 'gold'); b.add(curl(.05, 1.5, .008, s), 'gold', Matrix(((1, 0, 0, -.93 + s * .13), (0, 0, 1, y), (0, 1, 0, .90), (0, 0, 0, 1))))
    for s in (-1, 1): b.add(sweep([(p0[0], p0[1]) for p0 in ([(-.93, 1.20), (-.93, 1.225), (-1.29, 1.075), (-1.29, 1.05)] if s < 0 else [(-.93, 1.20), (-.57, 1.05), (-.57, 1.075), (-.93, 1.225)])], 2.94, 4.44, 12), 'emerald_s'); [b.add(tube([(-.93, y, 1.228), (-.93 + s * .35, y, 1.078)], .009, 6), 'gold') for y in np.linspace(2.94, 4.44, 11)]; b.add(tube([(-.93 + s * .35, y, 1.065) for y in np.linspace(2.94, 4.44, 13)], .013, 8), 'gold'); b.add(grid(lambda u, v, s=s: (-.93 + s * .34 * (u if s > 0 else 1 - u), 2.95 + 1.48 * v, 1.235 - .150 * (u if s > 0 else 1 - u) + .055 * min(1, min(v, 1 - v) * 14) * min(1, min(u, 1 - u) * 5 + (.4 if (u < .5) == (s > 0) else 0)) * (1 + .9 * noise.noise(V((u * 3 + s, v * 14, 2))))), 7, 60), 'snow'); [b.add(plate([[(-.05, 0), (.05, 0), (.03, -.05), (0, -.08), (-.03, -.05)]], .008, .002), 'gold', flat(-.93 + s * .36, y, 1.055, s)) for y in np.linspace(3.0, 4.38, 13)]
    b.add(tube([(-.93, 2.88, 1.24), (-.93, 4.5, 1.24)], .016, 8), 'gold');
    for y in (2.88, 4.5): b.add(lathe([(.02, 0), (.03, .02), (.012, .05), (.02, .08), (0, .13)], 12), 'gold', loc(-.93, y, 1.24))
    c = loc(-.74, 4.33, .24); b.add(lathe([(.07, 0), (.07, .04), (.035, .07), (.024, .12), (.020, .70), (.035, .73), (.02, .76), (.02, .82)], 18), 'gold', c)
    for s in (-1, 1): b.add(lathe([(.16, 0), (.165, .02), (.16, .04), (.145, .045), (.14, .03), (0, .03)], 40), 'gold', c @ along(0, 0, .96, s)); b.add(disc(.14, .008, .002, 40), 'pearl', c @ along(0, s * .03, .96, s)); [b.add(box(.010, .028, .006, .002), 'navy', c @ along(0, s * .04, .96, s) @ rz(TAU * i / 12) @ loc(0, .115, 0)) for i in range(12)]; b.add(box(.012, .08, .006, .002), 'bluesteel', c @ along(0, s * .045, .96, s) @ rz(.2 * s) @ loc(0, .03, 0)); b.add(box(.009, .115, .006, .002), 'bluesteel', c @ along(0, s * .049, .96, s) @ rz(-.6 * s) @ loc(0, .045, 0))
    b.add(ball(.10, 14, (-.74, 4.33, 1.365), .35), 'snow'); r = random.Random(2)
    for i in range(2): y = 3.37 + i * .50; b.add(box(.10, .34, .02, .006), 'walnut', loc(-1.10, y, .36)); b.add(box(.02, .34, .12, .006), 'walnut', loc(-1.17, y, .44) @ ry(-.15)); [b.add(curl(.04, 1.2, .008, 1), 'gold', loc(-1.08, y + k * .15, .28) @ rx(pi / 2)) for k in (-1, 1)]
    for i in range(7): sx, sy, sz = [r.uniform(.07, .12) for _ in range(3)]; M = loc(-.86 + r.uniform(-.1, .1), 3.0 + i * .085, .242 + sz / 2) @ rz(r.uniform(-.5, .5)); m1 = ('ruby_s', 'emerald_s', 'navy_s', 'walnut')[i % 4]; b.add(box(sx, sy, sz, .008), m1, M); b.add(box(sx * 1.03, .018, sz * 1.03, .003), 'gold', M); b.add(box(.018, sy * 1.03, sz * 1.03, .003), 'gold', M)
    v = np.vstack(b.v); P = at(v[:, 1]); t = tan(v[:, 1]); w = np.stack([P[:, 0] + t[:, 1] * v[:, 0], P[:, 1] - t[:, 0] * v[:, 0], v[:, 2]], 1); b.v = [w]; b.make('Platform')
    LM, LL = lantern()
    for q, x in ((-.0, -.62), (-.0, .62), (2.96, -.66), (3.86, -.66), (4.42, -1.20), (3.2, .60), (4.35, .60)): M = pose(q, x, .24 if q > 2.6 and x < 0 else 0) @ sc(1.25); put('StLamp', LM, M); put('StLight', LL, M)
    bulb(tuple(pose(3.5, -.95, .95).translation), 14, (1., .6, .28), .08, 'StationLight')
def clearance(sc_, dg=None):
    """Prints the part of the train that is closest to the lens."""
    c = sc_.camera.matrix_world.translation; best = []
    for o in D.collections['train'].objects:
        if o.type != 'MESH' or o.hide_render or o.name.startswith(('Puff', 'Wisp', 'Dust', 'Crumb', 'Spray', 'Ember')): continue
        M = np.array(o.matrix_world); bb = np.array(o.bound_box) @ M[:3, :3].T + M[:3, 3]; k = np.maximum(np.maximum(bb.min(0) - np.array(c), np.array(c) - bb.max(0)), 0)
        if np.linalg.norm(k) < 1.2: v = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', v); best.append((float(np.linalg.norm(v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3] - np.array(c), axis=1).min()), o.name))
    if best: print('CLEAR', sc_.frame_current, ' '.join(f'{n}:{q:.2f}' for q, n in sorted(best)[:4]))
def build():
    if os.environ.get('TRAINCHECK'): bpy.app.handlers.frame_change_post.append(clearance)
    materials(); viaduct(); print('TIME viaduct'); out, env = wagons(); engine(); puffs(); wisps(); shaken(); spray(); embers(); loose(env); lights(); station()
    tri = sum(len(p.vertices) - 2 for o in bpy.context.scene.objects if o.type == 'MESH' for p in ()) ; ms = {o.data.name: o.data for o in D.objects if o.type == 'MESH'}; n = sum(len(m.loops) - 2 * len(m.polygons) for m in ms.values()); print('INFO heavy', sorted(((len(m.loops) - 2 * len(m.polygons), k) for k, m in ms.items()), reverse=True)[:9]); print(f'INFO train unique triangles {n}, objects {len(D.collections["train"].objects)}')
