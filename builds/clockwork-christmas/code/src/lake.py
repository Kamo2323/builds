"""THE FROZEN LAKE. Teal ice with depth, a snowflake that unfolds like jewellery, an ice palace that telescopes out of an iris, clockwork skaters.
Everything hangs under one empty at L.LAKE, so all numbers here are relative to the middle of the lake."""
from core import *
import mats
from mats import S, pbr, new
C = V(L.LAKE); RH, ZH = 1.86, .17                       # hinge ring of the snowflake: radius and height
RI = 1.64                                              # radius of the iris
GAPS = [(-94.4, 5.0), (18.4, 5.0)]                     # compass angles where the gold road meets the ice
R0 = [None]; _pl = {}; _plate = plate
def plate(outlines, h, b=.012, res=1):
    """plate() with a memory: windows and arches repeat a lot, and cutting them is the slow part."""
    k = (tuple(tuple((round(x, 5), round(y, 5)) for x, y in P) for P in outlines), h, b, res)
    if k not in _pl: _pl[k] = _plate(outlines, h, b, res)
    return _pl[k]
def P_(name, data, M=None, parent=None): return put(name, data, M, parent or R0[0])
def mk(g, name, M=None, parent=None, angle=38): return P_(name, g.mesh(name, angle), M, parent)
def FM(az, d, z=0.):
    """Frame on a wall: x along the wall, y up, z outward."""
    c, s = cos(az), sin(az); return Matrix(((-s, 0, c, d * c), (c, 0, s, d * s), (0, 1, 0, z), (0, 0, 0, 1)))
def fn_(v): return noise.noise(V(v))
# ------------------------------------------------------------------ materials
def add_sh(t, a, b): n = t.n('AddShader'); t.links.new(a.outputs[0], n.inputs[0]); t.links.new(b.outputs[0], n.inputs[1]); return n
def mix_sh(t, f, a, b):
    n = t.n('MixShader'); t.links.new(f.k, n.inputs[0]) if isinstance(f, S) else setattr(n.inputs[0], 'default_value', f); t.links.new(a.outputs[0], n.inputs[1]); t.links.new(b.outputs[0], n.inputs[2]); return n
def vor2(t, v, k, feature='F1'):
    n = t.n('TexVoronoi', feature=feature, voronoi_dimensions='2D'); t.put(n, Vector=v, Scale=k); return n
def ice(t):
    """Clear lake ice. What lies in the depth is drawn on the top face, shifted along the view ray. Crack planes take a random depth per sample, so they smear into real sheets."""
    x, y, z = t.xyz(t.pos()); x, y = x - C.x, y - C.y; ge = t.n('NewGeometry'); ix, iy, iz = t.xyz(S(t.nt, ge.outputs['Incoming'])); k = (iz.abs() + .40) ** -1.; p = t.vec(x, y, 0.); r = (x * x + y * y)._m('SQRT')
    at = lambda d: t.vec(x - ix * k * d, y - iy * k * d, 0.)
    def warp(q, a=.55, b=.05):
        n = t.n('TexNoise'); t.put(n, Vector=q, Scale=.75, Detail=2.); m = t.n('TexNoise'); t.put(m, Vector=q, Scale=5., Detail=2.); u, v, _ = t.xyz(S(t.nt, n.outputs['Color'])); u2, v2, _ = t.xyz(S(t.nt, m.outputs['Color'])); qx, qy, _ = t.xyz(q); return t.vec(qx + (u - .5) * a * 2 + (u2 - .5) * b * 2, qy + (v - .5) * a * 2 + (v2 - .5) * b * 2, 0.)
    edge = lambda q, s, w: 1 - S(t.nt, vor2(t, q, s, 'DISTANCE_TO_EDGE').outputs['Distance']).step(0., w)
    wn = t.n('TexWhiteNoise', noise_dimensions='3D'); t.links.new(t.scale(p, 913.7).k, wn.inputs['Vector']); u = S(t.nt, wn.outputs['Value'])
    # cracks: sharp line on top, sheet below it, a finer net in patches
    wp = warp(p); line = edge(wp, .30, .0040); patch = t.noise(p, .42, 2).step(.46, .60); fine = edge(wp, 1.15, .0085) * patch; tn = t.n('TexNoise'); t.put(tn, Vector=p, Scale=.42, Detail=1.); ta, tb, _ = t.xyz(S(t.nt, tn.outputs['Color'])); ux, uy, _ = t.xyz(at(u * 1.15)); qd = t.vec(ux + (ta - .5) * 3.4 * u, uy + (tb - .5) * 3.4 * u, 0.); wq = warp(qd); big = edge(warp(p, .22, .03), .155, .0030); bigs = edge(warp(qd, .22, .03), .155, .013) * (1 - u)      # every crack plane leans its own way
    feather = t.noise(qd, 17., 4, .7).step(.30, .66) * .65 + .35; sheet_ = edge(wq, .30, .020) * (1 - u) * (t.noise(qd, .9, 3).step(.30, .62) * .85 + .15); sheet2 = edge(wq, 1.15, .05) * (1 - u)._m('POWER', 2.) * t.noise(qd, .42, 2).step(.46, .60)
    crack = (line * .85 + big * .9 + fine * .5 + (sheet_ * .95 + sheet2 * .50 + bigs * .9) * feather).clip()
    # bubbles: columns of frozen gas, flat white discs stacked in the depth
    bub = None
    for i, d in enumerate((.10, .26, .44, .66, .92)):
        q = at(d); n = vor2(t, q, 2.1); ds, cc = S(t.nt, n.outputs['Distance']), S(t.nt, n.outputs['Color']); a, b, c = t.xyz(cc); rad_ = (.10 + .30 * a) * (.62 + .38 * ((b * 9 + i * 2.1).sin())); cl_ = t.noise(q, .40, 2).step(.50, .60); on = (b > .25); disc_ = 1 - ds.step(.0, 1.) * 0 - (ds - rad_).step(-.035, .012); rim = (ds - rad_ * .55).step(-.02, .16); e = disc_ * (rim * .65 + .35) * on * cl_ * (.80, .62, .46, .34, .24)[i]; e = e * (t.noise(q, 52., 2, .7).step(.34, .60) * .55 + .45); bub = e if bub is None else bub._m('MAXIMUM', e)
    for d, a0 in ((.08, .7), (.30, .4)):
        n = vor2(t, at(d), 7.5); a, b, c = t.xyz(S(t.nt, n.outputs['Color'])); e = (1 - (S(t.nt, n.outputs['Distance']) - (.06 + .20 * a)).step(-.05, .02)) * (b > .55) * t.noise(at(d), .55, 2).step(.47, .57) * a0; bub = bub._m('MAXIMUM', e)
    for d, k_, a0 in ((.05, 27., .75), (.34, 15., .42)):      # small white flecks in clouds around the bubbles
        n = vor2(t, at(d), k_); a, b, c = t.xyz(S(t.nt, n.outputs['Color'])); e = (1 - (S(t.nt, n.outputs['Distance']) - (.05 + .17 * a)).step(-.05, .03)) * (b > .62) * t.noise(at(d), .75, 3, .6).step(.50, .60) * a0; bub = bub._m('MAXIMUM', e)
    # the top: skate scratches in arcs and rings, frost flowers, snow blown in from the shore
    n = vor2(t, p, .21); arc = ((S(t.nt, n.outputs['Distance']) * 31 + t.noise(p, .5, 1) * 3).frac() - .5).abs(); arc = (1 - arc.step(.0, .045)) * t.noise(p, 1.3, 2).step(.52, .60); n = vor2(t, t.vec(x + 5.3, y - 2.1, 0.), .34); a2 = ((S(t.nt, n.outputs['Distance']) * 24).frac() - .5).abs(); arc2 = (1 - a2.step(.0, .035)) * t.noise(p, 1.9, 2).step(.54, .62)
    ring_ = (1 - (((r * 23 + t.noise(p, .7, 2) * 2.2).frac() - .5).abs()).step(0., .06)) * t.noise(p, 2.6, 3).step(.50, .62) * (1 - ((r - 5.1).abs()).step(1.2, 2.2)); scr = (arc + arc2 + ring_ * .7).clip()
    gr = t.noise(p, 34, 4, .75); fbm = t.noise(p, .85, 6, .62); sh = (r + (fbm - .5) * 3.6 + (gr - .5) * .5).step(7.9, 9.5); hub = 1 - (r + (t.noise(p, 2.2, 5, .7) - .5) * 1.6).step(2.0, 3.7); film = t.noise(p, 1.6, 6, .68, .5).step(.56, .74); wa, wc = x * cos(rad(28)) + y * sin(rad(28)), y * cos(rad(28)) - x * sin(rad(28)); pw = t.noise(t.vec(wa * .30, wc * 1.55, 0.), 1.25, 6, .66, .7); swept = 1.
    for R_ in (4.1, 5.2, 6.6): swept = (r - R_).abs().step(.12, .42) * swept
    powder = (pw + gr * .20 - .10).step(.545, .70) * (gr.step(.30, .62) * .55 + .30) * swept      # snow the wind has blown over the ice, the skaters keep their tracks clean
    frost = (sh + hub * .30 * gr.step(.25, .75) + film * .13 * gr.step(.35, .65) + powder * .85).clip()
    deep = t.mix(t.noise(at(1.1), .33, 3).step(.30, .70), (.0006, .012, .030), (.002, .105, .135)); deep = t.mix((1 - r.step(1.5, 6.5)) * .5, deep, (.002, .16, .19))
    bump_ = t.bump(scr * -.5 + (line + fine + big) * -.7 + t.noise(p, 1.1, 2) * 2.0 + t.noise(p, 5.5, 2) * .30 + frost * gr * 2.6, .010, .6)
    tr = t.n('BsdfTransparent'); t.put(tr, Color=(.72, .88, .84)); df = t.n('BsdfDiffuse'); t.put(df, Color=deep); em = t.n('Emission'); t.put(em, Color=deep, Strength=.55); body = mix_sh(t, (t.noise(at(.4), .42, 4, .6).step(.34, .66) * .50 + .36), tr, add_sh(t, df, em))
    wd = t.n('BsdfDiffuse'); t.put(wd, Color=t.mix(frost, (.60, .88, .98), (.86, .94, 1.)), Normal=bump_); wt = t.n('BsdfTranslucent'); t.put(wt, Color=(.85, .85, .75)); we = t.n('Emission'); t.put(we, Color=(.10, .55, .75), Strength=.05); wh = add_sh(t, mix_sh(t, .30, wd, wt), we)
    w = (crack + bub * .95 + scr * .16)._m('MAXIMUM', frost * .92).clip(); low = mix_sh(t, w, body, wh)
    fr = t.n('Fresnel'); t.put(fr, IOR=1.36, Normal=bump_); gl = t.n('BsdfGlossy'); t.put(gl, Color=(.62, .86, .95), Roughness=(.062 + scr * .20 + frost * .50 + film * .10 + t.noise(p, .8, 3).step(.4, .8) * .05).clip(), Normal=bump_)
    # the bare lamp in the studio picture (compass 108, 15 degrees up) would leave a white blob on the ice, so it is dimmed here
    dt = t.n('VectorMath', operation='DOT_PRODUCT'); t.links.new(t.n('TexCoord').outputs['Reflection'], dt.inputs[0]); dt.inputs[1].default_value = (cos(rad(108)) * cos(rad(15)), sin(rad(108)) * cos(rad(15)), sin(rad(15))); dim = 1 - S(t.nt, dt.outputs['Value']).step(.930, .972) * .97
    lp = t.n('LightPath'); ts = t.n('BsdfTransparent'); t.put(ts, Color=(.24, .29, .28)); return mix_sh(t, S(t.nt, lp.outputs['Is Shadow Ray']), mix_sh(t, S(t.nt, fr.outputs[0]) * (1 - frost * .8) * dim, low, gl), ts)
def deepfloor(t):
    p = t.pos(); n = t.noise(p, .6, 4, .6); return pbr(t, Base_Color=t.mix(n.step(.3, .7), (.001, .010, .020), (.004, .070, .085)), Roughness=.45, Metallic=.3, Emission_Color=(.0, .10, .13), Emission_Strength=.10)
GLOW = {}
def glowval(t, key, v):
    n = t.n('Value'); n.name = key; n.outputs[0].default_value = v; return S(t.nt, n.outputs[0])
def frosted(t):
    """Carved ice: milky, light inside, bright edges, frost needles, wet clear skin."""
    p = t.obj(); g = t.noise(p, 11, 5, .7); v = t.voro(p, 9, 'DISTANCE_TO_EDGE').step(0., .07); f = t.facing(.45); lit = glowval(t, 'Lit', 1.); vein = t.noise(t.scale(p, (7., 7., 1.1)), 1.6, 4, .6, .8); crk = 1 - (vein - .5).abs().step(.0, .022)      # long pale veins inside the block
    c = t.mix(g.step(.36, .72), (.015, .16, .40), (.26, .66, .95)); c = t.mix(crk * .7, c, (.80, .95, 1.)); e = t.mix((f + vein * .6 - .3).clip(), (.012, .20, .66), (.24, .78, 1.))
    b = pbr(t, Base_Color=c, Roughness=(g * .42 - .04).clip(), Coat_Weight=1., Coat_Roughness=.03, Coat_IOR=1.35, Normal=t.bump(g * .6 + v * .5 + vein * .8, .012, .7), Emission_Color=e, Emission_Strength=(f * .85 + .30 + vein * .55 + crk * .5) * (lit * 1.95 + .10)); tl = t.n('BsdfTranslucent'); t.put(tl, Color=(.50, .78, 1.)); tr = t.n('BsdfTransparent'); t.put(tr, Color=(.55, .88, 1.)); return mix_sh(t, (1 - f) * (.42 - crk * .3), mix_sh(t, .24, b, tl), tr)
def petal_(t):
    """White frosted glass of the snowflake: bright milk in the middle, blue where it is thin."""
    p = t.obj(); g = t.noise(p, 16, 5, .7); f = t.facing(.5); b = pbr(t, Base_Color=t.mix(g.step(.3, .7), (.42, .74, .95), (.92, .98, 1.)), Roughness=(g * .5 - .03).clip(), Coat_Weight=1., Coat_Roughness=.03, Normal=t.bump(g, .008, .6), Emission_Color=(.22, .66, 1.), Emission_Strength=g * .30 + .04); tr = t.n('BsdfTransparent'); t.put(tr, Color=(.75, .95, 1.)); return mix_sh(t, (1 - g.step(.35, .65)) * .30, b, tr)
def vma(t, a, k, b):
    """b + a * k for vectors, k a number socket."""
    n = t.n('VectorMath', operation='SCALE'); t.links.new(a.k, n.inputs[0]); t.links.new(k.k, n.inputs['Scale']); m = t.n('VectorMath'); t.links.new(n.outputs[0], m.inputs[0]); t.links.new(b.k, m.inputs[1]); return S(t.nt, m.outputs[0])
def passlight(t, sh, col=(.80, .92, 1.)):
    """Shadow and diffuse rays go straight through, so lamps inside the ice reach the outside without caustics."""
    lp = t.n('LightPath'); tr = t.n('BsdfTransparent'); t.put(tr, Color=col); return mix_sh(t, S(t.nt, lp.outputs['Is Shadow Ray'])._m('MAXIMUM', S(t.nt, lp.outputs['Is Diffuse Ray'])), sh, tr)
def realice(clear=1., depth=.12, k=1., glow=1., seams=True, milk=0.):
    """Cut ice, IOR 1.31. The skin is melted and wavy. Cracks and bubbles sit inside: every sample looks them up at a random depth along the bent ray, so they are real sheets and beads. Low parts are frosted, high parts polished."""
    def f(t):
        p = t.obj(); x, y, z = t.xyz(p); ge = t.n('NewGeometry'); N, I = S(t.nt, ge.outputs['Normal']), S(t.nt, ge.outputs['Incoming']); wn = t.n('TexWhiteNoise', noise_dimensions='3D'); t.links.new(t.scale(p, 1913.7).k, wn.inputs['Vector']); u = S(t.nt, wn.outputs['Value']); front = 1 - S(t.nt, ge.outputs['Backfacing'])
        q = vma(t, N, u * (-.30 * depth), vma(t, I, u * -depth, p)); wq = t.n('TexNoise'); t.put(wq, Vector=q, Scale=3.2 * k, Detail=2.); w = t.n('VectorMath', operation='MULTIPLY_ADD'); t.links.new(wq.outputs['Color'], w.inputs[0]); w.inputs[1].default_value = (.30 / k,) * 3; t.links.new(q.k, w.inputs[2]); w = S(t.nt, w.outputs[0])
        zone = t.noise(q, 1.7 * k, 3, .6); veil = (1 - t.voro(w, 2.6 * k, 'DISTANCE_TO_EDGE').step(0., .045)) * zone.step(.44, .60); fine = (1 - t.voro(w, 7.5 * k, 'DISTANCE_TO_EDGE').step(0., .07)) * t.noise(q, 2.9 * k, 2).step(.54, .66)
        bz = t.scale(q, (1., 1., .42)); vn = t.n('TexVoronoi', feature='F1'); t.put(vn, Vector=bz, Scale=20. * k); a, b, c = t.xyz(S(t.nt, vn.outputs['Color'])); bub = (1 - (S(t.nt, vn.outputs['Distance']) - (.10 + .24 * a)).step(-.06, .03)) * (b > .45) * t.noise(q, 2.3 * k, 2).step(.46, .60); cloud = t.noise(t.scale(q, (1., 1., .5)), 4.5 * k, 5, .68).step(.52, .82)
        gr = t.noise(p, 46, 4, .75); n5 = t.noise(p, 4.2, 5, .66); high = z.step(.2, 2.2); fr = (n5 + gr * .26 - .13 - high * .17 - (clear - 1) * .25).step(.60, .72) * .8
        if seams: zz = z * 5.9 + (n5 - .5) * .10; sm = 1 - ((zz.frac() - .5).abs() * -1 + .5).step(.0, .028); fr = fr._m('MAXIMUM', sm * (n5.step(.35, .60) * .6 + .12))
        W = (veil * .80 + fine * .40 + bub * .70 + cloud * (.13 - .10 * (clear - 1))) * front; W = (W._m('MAXIMUM', fr * .50) + (milk * (n5.step(.32, .66) * .55 + .16 + t.noise(t.scale(q, (2.2, 24., 24.)), 1.6, 4, .65).step(.50, .64) * .75 + t.noise(q, 30., 3, .7).step(.58, .68) * .5) if milk else 0.)).clip(); fc = t.facing(.42); lit = glowval(t, 'Lit', 1.)
        nb = t.bump(t.noise(p, 7.5, 2, .5) * 1.0 + t.noise(p, 21., 2) * .16 + fr * gr * .8, .022, .60); g = pbr(t, Base_Color=t.mix(fc, (.66, .88, 1.), (.26, .62, 1.)), Transmission_Weight=1., IOR=1.31, Roughness=(.012 + fr * .42 + cloud * .04).clip(), Normal=nb, Specular_IOR_Level=.62)
        warm = (1 - z.step(.5, 1.7)) * (1 - fc.step(.05, .40)) * .35; ec = t.mix(warm, t.mix(fc, (.10, .44, 1.), (.42, .82, 1.)), (1., .46, .13)); wh = pbr(t, Base_Color=(.26, .55, .90), Roughness=.42, Normal=nb, Coat_Weight=.6, Coat_Roughness=.06, Emission_Color=ec, Emission_Strength=(lit * .62 + .05) * glow); tl = t.n('BsdfTranslucent'); t.put(tl, Color=(.80, .92, 1.)); wh = mix_sh(t, .35, wh, tl)
        return passlight(t, mix_sh(t, W, g, wh))
    return f
def cutedge(t):
    """Sawn and chipped edge of an ice block: white, it catches every light."""
    p = t.obj(); z = t.xyz(p)[2]; g = t.noise(p, 38, 4, .7); lit = glowval(t, 'Lit', 1.); return passlight(t, pbr(t, Base_Color=(.58, .82, 1.), Roughness=(g * .5 + .05).clip(), Coat_Weight=.8, Coat_Roughness=.05, Normal=t.bump(g, .010, .8), Emission_Color=t.mix(z.step(.1, .6), (.62, .74, .90), (.24, .66, 1.)), Emission_Strength=(g * .9 + .10) * (lit * .42 + .05)))
def edge_(t):
    """Bright sawn rim of the snowflake."""
    p = t.obj(); g = t.noise(p, 44, 3, .7); return passlight(t, pbr(t, Base_Color=(.88, .96, 1.), Roughness=(g * .5 + .02).clip(), Coat_Weight=1., Coat_Roughness=.04, Normal=t.bump(g, .006, .7), Emission_Color=(.42, .82, 1.), Emission_Strength=g * .35 + .16))
def well_(t):
    """Light bands in the shaft: cold white while it opens, gold when the palace stands."""
    w, l = glowval(t, 'Warm', 1.), glowval(t, 'Lit', 1.); e = t.n('Emission'); t.put(e, Color=t.mix(w, (.42, .76, 1.), (1., .48, .14)), Strength=l * (w * 8.5 + 5.5)); return e
def seam_(t): e = t.n('Emission'); t.put(e, Color=(.40, .76, 1.), Strength=glowval(t, 'Lit', 1.) * 7. + .02); return e
def deep_(t):
    """Cold light that wells up from below: white in the middle, deep blue at the wall, with slow streaks."""
    p = t.obj(); x, y, _ = t.xyz(p); r = (x * x + y * y)._m('SQRT'); l = glowval(t, 'Lit', 1.); n = t.noise(t.scale(p, (1., 1., 0.)), 2.6, 4, .6); k = (r + (n - .5) * .7).step(.1, 1.6); ck = (1 - t.voro(p, 2.3, 'DISTANCE_TO_EDGE').step(0., .045)) * .9 + (1 - t.voro(p, 6.5, 'DISTANCE_TO_EDGE').step(0., .09)) * n.step(.42, .62) * .5; ck = ck.clip(); e = t.n('Emission'); t.put(e, Color=t.mix(ck, t.mix(k, (.07, .42, .95), (.010, .085, .34)), (.62, .92, 1.)), Strength=l * ((1 - k * .55) * (n * 1.1 + .35) + ck * (1 - k * .5) * 1.1)); return e
def dust_(t):
    """Loose snow in the air. The object's own number `fade` lets the flakes go out one after the other."""
    a = t.n('Attribute', attribute_type='OBJECT', attribute_name='fade'); n = t.n('NewGeometry'); b = pbr(t, Base_Color=(.90, .95, 1.), Roughness=.6, Emission_Color=(.55, .82, 1.), Emission_Strength=.22); tr = t.n('BsdfTransparent'); return mix_sh(t, S(t.nt, a.outputs['Fac']) > S(t.nt, n.outputs['Random Per Island']), tr, b)
def core_(t):
    """Milky heart of an ice column with the light in it: gold low down, ice blue high up."""
    p = t.obj(); z = t.xyz(p)[2]; n = t.noise(t.scale(p, (1., 1., .45)), 9, 4, .65); lit = glowval(t, 'Lit', 1.); fc = t.facing(.5); e = t.n('Emission'); t.put(e, Color=t.mix((z + (n - .5) * .7).step(.35, 1.15), t.mix(n.step(.35, .65), (1., .33, .06), (1., .62, .24)), t.mix(n.step(.3, .7), (.03, .26, .95), (.20, .70, 1.))), Strength=(n.step(.28, .72) * 2.2 + .30) * (1 - fc * .75) * (lit + .02)); return e
def winpane(kind):
    """Window with a lit room behind frosted glass. Uses the pane's own coordinates: brightest low in the middle, frost flowers grow in from the frame."""
    def f(t):
        uv = S(t.nt, t.n('UVMap').outputs[0]); x, y, _ = t.xyz(uv); p = t.obj(); n = t.noise(p, 34, 4, .7); n2 = t.noise(p, 9, 2); d = x * x * .50 + (y - .22) * (y - .22) * 1.7; hot = (d * -2.2)._m('EXPONENT') * (n2.step(.25, .70) * .55 + .45); ed = (x.abs()._m('MAXIMUM', y * 1.1 - .12) + (n - .5) * .9).step(.55, 1.05); lit = glowval(t, 'Lit', 1.)
        a, b, c, st = dict(blue=((.012, .13, .52), (.07, .54, 1.), (.42, .88, 1.), 2.5), warm=((.014, .13, .50), (.12, .52, .95), (.98, .72, .42), 2.4), heart=((.42, .06, .006), (1., .27, .045), (1., .60, .20), 4.6))[kind]
        col = t.mix(hot.step(.45, 1.), t.mix(hot.step(.04, .50), a, b), c); col = t.mix(ed * .55, col, t.mix(.5, b, (.75, .92, 1.)) if kind != 'heart' else (1., .55, .28)); e = pbr(t, Base_Color=t.mix(ed, (.02, .05, .09), (.62, .78, .90)), Roughness=(n * .5 + .02).clip(), Coat_Weight=1., Coat_Roughness=.04, Normal=t.bump(n, .006, .5), Emission_Color=col, Emission_Strength=(hot * .9 + .16 + n2 * .22) * st * (lit + .012)); return e
    return f
def pane(col, col2, s):
    def f(t): p = t.obj(); n = t.noise(p, 6., 3); lit = glowval(t, 'Lit', 1.); e = t.n('Emission'); t.put(e, Color=t.mix(n.step(.3, .7), col, col2), Strength=(n * 1.2 + .4) * s * (lit + .015)); return e
    return f
def rock(t):
    p = t.P(); n = t.noise(p, 4, 6, .7); return pbr(t, Base_Color=t.mix(n.step(.35, .7), (.018, .024, .034), (.10, .12, .15)), Roughness=.55, Normal=t.bump(n, .03, .9), Coat_Weight=.4, Coat_Roughness=.2)
def materials():
    new('lk_ice', ice); new('lk_floor', deepfloor); new('lk_frost', frosted); new('lk_pane', winpane('blue')); new('lk_panew', winpane('warm')); new('lk_heart', winpane('heart')); new('lk_icewall', realice(.75, .10)); new('lk_iceclear', realice(1.35, .14)); new('lk_icicle', realice(1.5, .03, 3., .8, False)); new('lk_cut', cutedge); new('lk_core', core_); new('lk_rock', rock)
    new('lk_arm', realice(1.15, .06, 3.4, .50, False, .50)); new('lk_edge', edge_);  new('lk_dust', dust_); new('lk_gem', mats.gem((.16, .55, 1.), 1.75, .35)); new('lk_clear', mats.gem((.60, .88, 1.), 1.31, .13, .05)); new('lk_well', well_); new('lk_deep', deep_); new('lk_wall', mats.metal((.16, .27, .42), (.05, .09, .17), .34)); new('lk_seam', seam_); new('lk_halo', mats.light((.10, .58, 1.), 2.6)); new('lk_lamp', mats.light((1., .50, .15), 190.)); new('lk_star', mats.light((.75, .92, 1.), 40.)); new('lk_petal', petal_); new('lk_gear', mats.metal((.90, .52, .16), (.36, .17, .045), .27, 1., .003))
    for n in ('lk_pane', 'lk_panew', 'lk_heart', 'lk_frost', 'lk_icewall', 'lk_iceclear', 'lk_icicle', 'lk_cut', 'lk_core', 'lk_gem', 'lk_clear', 'lk_ice', 'lk_floor', 'lk_arm', 'lk_edge', 'lk_dust'): D.materials[n].cycles.emission_sampling = 'NONE'
def light_up(names, keys):
    """Brightness of the lit materials over time."""
    fr = np.arange(200, 420)
    for n in names: curves(D.materials[n].node_tree, 'nodes["Lit"].outputs[0].default_value', fr, [keys(f / FPS) for f in fr])
# ------------------------------------------------------------------ small shapes
def crystal(st, k=.27, k2=None):
    """Long ridged crystal along x. st is [(x, width), ...], pointed where the width is 0. k is height over width, so every facet has the same tilt and flashes together."""
    k2 = k if k2 is None else k2; v = []; f = []; rows = []
    for x, w in st:
        if w < 1e-6: rows.append([len(v)]); v.append((x, 0, 0))
        else: rows.append([len(v) + i for i in range(4)]); v += [(x, -w / 2, 0), (x, 0, -w * k2), (x, w / 2, 0), (x, 0, w * k)]
    for a, b in zip(rows, rows[1:]):
        for i in range(4):
            j = (i + 1) % 4
            if len(a) == 1 and len(b) == 1: break
            f.append([a[0], b[j], b[i]][::-1] if len(a) == 1 else [a[i], a[j], b[0]][::-1] if len(b) == 1 else [a[i], a[j], b[j], b[i]][::-1])
    if len(rows[0]) == 4: f.append(rows[0])
    if len(rows[-1]) == 4: f.append(rows[-1][::-1])
    return np.array(v, float), f
def jewel(r, n=8): return lathe([(0, -r * .5), (r, 0), (r * .92, r * .12), (r * .55, r * .42), (0, r * .42)], n)
def setjewel(g, r, M, mat='lk_gem', rim='gold'):
    """Cut stone in a claw ring."""
    g.add(lathe([(r * 1.02, -r * .5), (r * 1.28, -r * .3), (r * 1.25, r * .08), (r * 1.05, r * .16), (r * .96, r * .05)], 14), rim, M); g.add(jewel(r), mat, M, True)
def arch(w, h, n=7):
    """Pointed arch standing on y 0."""
    s = h - w * .866; L_ = [(-w / 2, 0)] + [(w / 2 - w * cos(a), s + w * sin(a)) for a in np.linspace(0, pi / 3, n)]; return L_ + [(-x, y) for x, y in L_[::-1][1:]]
def shift(P, x, y): return [(a + x, b + y) for a, b in P]
def circ(r, x=0, y=0, n=14, lobes=0): return [(x + r * (1 + (.28 * abs(cos(lobes / 2 * a)) - .14 if lobes else 0)) * cos(a), y + r * (1 + (.28 * abs(cos(lobes / 2 * a)) - .14 if lobes else 0)) * sin(a)) for a in np.linspace(0, TAU, n if not lobes else 24, endpoint=False)]
def face3(P, z=0.): return np.array([(x, y, z) for x, y in P], float), [list(range(len(P)))[::-1] if False else list(range(len(P)))]
def cw(P): return P[::-1]
# ------------------------------------------------------------------ ice, inlays, shore, gears below
def groove(g, R, w=.052):
    for s in (-1, 1): e = R + s * w; g.add(lathe([(e + q, z) for q, z in ((.036, -.02), (.036, .008), (.024, .018), (.004, .018), (-.004, .008), (-.004, -.02))][::1 if s > 0 else -1] if s > 0 else [(e - q, z) for q, z in ((.036, -.02), (.036, .008), (.024, .018), (.004, .018), (-.004, .008), (-.004, -.02))], 220), 'gold')
    g.add(lathe([(R + w, -.015), (R + w - .01, -.05), (R + .008, -.055), (R, -.045), (R - .008, -.055), (R - w + .01, -.05), (R - w, -.015)], 220), 'bluesteel')
PR, PN = .11, 14                                       # pinion of a skater: pitch radius and teeth. Its rack lies .17 outside the track
def rackn(R): return round(TAU * (R + .17) / (TAU * PR / PN))
def rack(g, R):
    """Toothed gold ring beside a skater's track."""
    n = rackn(R); d = TAU * PR / PN * .36; P = [(TAU * (i + u) / n, R + .17 + d * q) for i in range(n) for u, q in ((-.27, -1.), (-.12, 1.), (.12, 1.), (.27, -1.))]; m = len(P)
    v = [(R + .122, z) for z in (.0,)]; V_ = []; 
    for a, r in P: c, s_ = cos(a), sin(a); V_ += [((R + .122) * c, (R + .122) * s_, -.01), ((R + .122) * c, (R + .122) * s_, .034), (r * c, r * s_, .034), (r * c, r * s_, -.01)]
    F = [[4 * i + j, 4 * ((i + 1) % m) + j, 4 * ((i + 1) % m) + j + 1, 4 * i + j + 1][::-1] for i in range(m) for j in range(3)]; g.add((np.array(V_), F), 'gold')
    for i in range(72): g.add(screw(.012, .006), 'steel', rz(TAU * (i + .5) / 72) @ loc(R + .138, 0, .033))
def lake_ice():
    g = Geo(); e = .09; ed = [2.03, 4.1 - e, 4.1 + e, 5.2 - e, 5.2 + e, 6.6 - e, 6.6 + e, 8.09, 8.51, 9.75]
    for a, b in zip(ed[::2], ed[1::2]): g.add(lathe([(b, 0), (a, 0)], 180), 'lk_ice')
    o = mk(g, 'LakeIce'); g = Geo().add(lathe([(9.8, -.82), (1.80, -.82)], 90), 'lk_floor').add(lathe([(9.8, -.82), (9.8, -.02)], 90), 'lk_floor'); mk(g, 'LakeFloor')
    g = Geo()
    for R in (4.1, 5.2, 6.6): groove(g, R)
    for R in (4.1, 5.2): rack(g, R)
    # gold ticks beside the bauble's track, stitched wire, hour ring
    for i in range(180):
        a = TAU * i / 180; big = i % 5 == 0; ln = .17 if big else .08
        if i % 15: g.add(box(ln, .016 if not big else .03, .02, .004, (6.80 + ln / 2, 0, .004)), 'gold', rz(a))
        else: setjewel(g, .055, rz(a) @ loc(6.9, 0, .02), 'gemruby' if i % 45 == 0 else 'lk_gem')
    th = np.linspace(0, TAU, 720, endpoint=False)
    for s, m in ((1, 'gold'), (-1, 'silver')): r = 7.52 + s * .15 * np.sin(24 * th); g.add(tube(np.c_[r * np.cos(th), r * np.sin(th), .008 + .012 * s * np.cos(12 * th) ** 2], .013, 5, True), m)
    for R in (7.27, 7.77): g.add(lathe([(R - .02, -.01), (R - .014, .012), (R + .014, .012), (R + .02, -.01)], 200), 'gold')
    for i in range(48): a = TAU * (i + .5) / 48; setjewel(g, .036, rz(a) @ loc(7.52, 0, .012), 'lk_gem' if i % 4 else 'gemruby')
    g.add(lathe([(8.46, -.02), (8.46, .006), (8.14, .006), (8.14, -.02)], 200), 'navy_w')
    for R in (8.12, 8.48): g.add(lathe([(R + .035, -.02), (R + .03, .022), (R + .01, .034), (R - .01, .034), (R - .03, .022), (R - .035, -.02)], 200), 'gold')
    for i in range(60):
        a = TAU * i / 60
        if i % 5: g.add(box(.13, .022, .02, .005, (8.30, 0, .012)), 'gold', rz(a)); g.add(ball(.018, 8, (8.40, 0, .014)), 'gold', rz(a))
    for i, s in enumerate(('XII', 'I', 'II', 'III', 'IIII', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI')): a = pi / 2 - TAU * i / 12; g.add(text(s, .27, .03, .004, res=1), 'gold', rz(a) @ loc(8.30, 0, .006) @ rz(-pi / 2))
    mk(g, 'LakeInlay')
    # hub ring around the iris with beads, screws, twelve hinge blocks, and the drum below it
    g = Geo(); g.add(lathe([(2.05, -.06), (2.05, .02), (2.02, .045), (1.985, .05), (1.965, .03), (1.93, .03), (1.91, .075), (1.80, .085), (1.775, .06), (1.745, .06), (1.73, .08), (1.69, .085), (1.665, .06), (1.655, -.06)], 160), 'silver'); g.add(lathe([(2.075, -.05), (2.075, .015), (2.055, .02), (2.05, -.05)], 160), 'gold'); g.add(lathe([(1.80, -.82), (1.80, -.07), (2.04, -.05), (2.04, -.12), (1.855, -.16), (1.855, -.82)], 90), 'brassdark')
    for i in range(96): g.add(ball(.017, 8, (1.948, 0, .036)), 'gold', rz(TAU * i / 96))
    for i in range(36): g.add(screw(.022, .012), 'gold', rz(TAU * (i + .5) / 36) @ loc(1.712, 0, .083) @ rz(i * 1.7))
    for i in range(12):
        M = rz(TAU * i / 12) @ loc(RH, 0, 0); wd = .17 if i % 2 else .14
        for s in (-1, 1): g.add(box(.09, .045, .16, .012, (0, s * wd, .115)), 'gold', M); g.add(screw(.026, .014), 'steel', M @ loc(0, s * (wd + .022), ZH) @ rx(-s * pi / 2))
        g.add(tube([(0, -wd, ZH), (0, wd, ZH)], .017, 8), 'steel', M)
    shaftwall(g)
    g.add(lathe([(2.105, .0), (2.10, .022), (2.085, .022), (2.08, .0)], 160), 'lk_halo'); mk(g, 'LakeHub')
def shaftwall(g):
    """The well under the iris: steel wall with brass rails and light bands, a turning toothed ring, and a cold light far below."""
    g.add(lathe([(1.795, -7), (1.795, -.07)], 60), 'lk_wall')
    for z in (-.55, -1.50, -2.45, -3.40): g.add(lathe([(1.794, z - .045), (1.781, z - .030), (1.781, z + .030), (1.794, z + .045)], 60), 'lk_well'); [g.add(lathe([(1.7945, q - .03), (1.784 if q > -1.8 else 1.768, q - .022), (1.784 if q > -1.8 else 1.768, q + .022), (1.7945, q + .03)], 60), 'brass') for q in (z - .10, z + .10)]
    for i in range(12):
        M = rz(TAU * (i + .5) / 12); g.add(box(.010, .060, 1.70, .003, (1.790, 0, -1.00)), 'brass', M); g.add(box(.050, .085, 2.9, .008, (1.772, 0, -3.30)), 'brass', M); [g.add(screw(.018, .010), 'steel', M @ loc(1.746, 0, -2.35 - .30 * k) @ ry(-pi / 2)) for k in range(5)]
    mk(Geo().add(lathe([(1.79, -.86), (0, -.86)], 60), 'lk_deep'), 'LakePit')      # the snowy ground of the map lies at -.90, so the light starts just above it
    n = 72; V_ = []      # brass toothed ring that turns in the mouth of the shaft
    for i in range(n):
        for u, r in ((-.30, 1.676), (-.14, 1.654), (.14, 1.654), (.30, 1.676)): c, s_ = cos(TAU * (i + u) / n), sin(TAU * (i + u) / n); V_ += [(1.698 * c, 1.698 * s_, .084), (1.695 * c, 1.695 * s_, .106), (r * c, r * s_, .106), (r * c, r * s_, .064)]
    m = 4 * n; q = Geo().add((np.array(V_), [[4 * i + j, 4 * ((i + 1) % m) + j, 4 * ((i + 1) % m) + j + 1, 4 * i + j + 1] for i in range(m) for j in range(3)]), 'gold'); o = P_('LkShaftRing', q.mesh('LkShaftRing', 30)); anim(o, lambda f: rz(.35 * (f / FPS - 11.)), 262, 420)
def lake_gears():
    md = .1; G = [((0., 0.), 2.6, 52, 1)]; ph = [0.]; mesh_ = {}
    def add(p, r, n, d, j):
        q, rj, nj, dj = G[j]; al = atan2(p[1] - q[1], p[0] - q[0]); uA = (al - ph[j]) * nj / TAU; G.append((p, r, n, d)); ph.append(al + pi - TAU / n * (.5 - uA))
    for i in range(4): a = rad(45 + 90 * i); add((4.9 * cos(a), 4.9 * sin(a)), 2.3, 46, -1, 0)
    for i in range(4): a = rad(90 + 90 * i); add((4.9 * cos(a), 4.9 * sin(a)), 1.45, 29, 1, 1 + i)
    for i in range(4): a = rad(90 + 90 * i); add((7.25 * cos(a), 7.25 * sin(a)), .9, 18, -1, 5 + i)
    for i in range(4): a = rad(45 + 90 * i); add((8.0 * cos(a), 8.0 * sin(a)), .8, 16, 1, 1 + i)
    for (p, r, n, d), f0 in zip(G, ph):
        if r not in mesh_:
            g = Geo(); g.add(gear(r, n, .10, {2.6: 0, 2.3: 7, 1.45: 6}.get(r, 5), .24 if r < 2.6 else .7, .84, hole=.05 if r < 2.6 else .745, b=.018), 'lk_gear'); 
            if r < 2.6:
                g.add(lathe([(r * .235, .10), (r * .22, .15), (r * .12, .17), (r * .10, .24), (0, .25)], 28), 'gold'); g.add(lathe([(r * .80, .095), (r * .79, .12), (r * .745, .12), (r * .735, .095)], 80), 'copper')
                for i in range(7 if r > 2 else 6): g.add(screw(.05 * r ** .5, .03), 'steel', rz(TAU * i / (7 if r > 2 else 6)) @ loc(r * .17, 0, .15))
                g.add(jewel(.05 * r ** .5, 10), 'gemruby', loc(0, 0, .25), True)
            mesh_[r] = g.mesh(f'LkGear{r}')
        o = P_('LkGear', mesh_[r], loc(p[0], p[1], -.64)); w = .16 / r * d; anim(o, lambda f, p=p, f0=f0, w=w: loc(p[0], p[1], -.64) @ rz(f0 + TAU * w * f / FPS), 200, 1000, 4)
def gapdist(a): return min(abs((degrees(a) - q + 180) % 360 - 180) / w for q, w in GAPS)
def shore():
    na, nr = 540, 34; v = []
    for j in range(nr + 1):
        u = j / nr
        for i in range(na):
            a = TAU * i / na; c, s = cos(a), sin(a); g = 1 - exp(-(gapdist(a) / 1.5) ** 4); ri = 8.98 + .42 * fn_((c * 2.2, s * 2.2, 3)) + .16 * fn_((c * 9, s * 9, 1)); r = ri + (11.6 - ri) * u ** 1.35; am = (.40 + .42 * fn_((c * 3, s * 3, 7)) + .20 * fn_((c * 8, s * 8, 5))); x, y = r * c, r * s
            z = am * ease(u, 0, .34) * (1 - ease(u, .42, 1.)) + (.10 * noise.fractal(V((x * 1.6, y * 1.6, 0)), 1, 2, 4) + .05 * abs(fn_((x * 5, y * 5, 2)))) * min(u * 9, 1) * (1 - u) ; v.append((x, y, z * g + .035 * min(u * 14, 1) - .008 - .10 * max(0, u - .85) / .15))
    f = [[j * na + i, (j + 1) * na + i, (j + 1) * na + (i + 1) % na, j * na + (i + 1) % na] for j in range(nr) for i in range(na)]; g = Geo().add((np.array(v), f), 'snowdrift'); mk(g, 'LakeShore', angle=180); bank = np.array(v).reshape(nr + 1, na, 3)
    def ground(a, r): i = int((a % TAU) / TAU * na) % na; c = bank[:, i]; return float(np.interp(r, np.hypot(c[:, 0], c[:, 1]), c[:, 2], left=0.))
    # clods of snow, stones with caps, reeds
    cl_ = [one_mesh(lump(i * 7.1), 'snow') for i in range(4)]; Ms = []; pk = []; R = random.Random(4)
    while len(Ms) < 1700:
        a = R.random() * TAU; r = 8.95 + R.gauss(0, .38) + .42 * fn_((cos(a) * 2.2, sin(a) * 2.2, 3))
        if r < 8.0 or gapdist(a) < 1.: continue
        s = .012 + .05 * R.random() ** 3; Ms.append(loc(r * cos(a), r * sin(a), max(ground(a, r), 0) + s * .3) @ rz(R.random() * 6) @ sc(s)); pk.append(R.randrange(4))
    scat('LkClods', cl_, Ms, pk)
    st = []; cp = []
    for i in range(5): vv, ff = lump(i * 3.3 + 20, 18, .75, .62); st.append(one_mesh((vv, ff), 'lk_rock')); m = vv.copy(); hi = m[:, 2]; m = m * (1.05 + .05 * np.clip(hi, 0, 1))[:, None]; m[:, 2] += .05; keep = [q for q in ff if min(vv[w][2] + .16 * fn_(vv[w] * 3 + i) for w in q) > .20]; cp.append(one_mesh((m, keep), 'snowdrift'))
    Ms = []; pk = []
    for i in range(26):
        while True:
            a0 = R.random() * TAU
            if gapdist(a0) > 2: break
        for j in range(R.choice((1, 2, 3, 4))): a = a0 + R.gauss(0, .035); r = 9.0 + R.random() * .75; s = R.choice((.10, .14, .2, .3)) * (.8 + .5 * R.random()); Ms.append(loc(r * cos(a), r * sin(a), max(ground(a, r), 0) + s * .15) @ rz(R.random() * 6) @ sc(s, s * .85, s)); pk.append(R.randrange(5))
    scat('LkStone', st, Ms, pk); scat('LkCap', cp, Ms, pk); rd = []
    for k in range(4):
        g = Geo(); Q = random.Random(k)
        for i in range(9):
            a = Q.random() * TAU; h = .45 + .5 * Q.random(); q = .05 + .10 * Q.random(); b = .10 + .16 * Q.random(); f = lambda u: (cos(a) * (q + b * u * u), sin(a) * (q + b * u * u), h * u - .05)
            if i < 5:
                g.add(tube([f(u) for u in np.linspace(0, 1, 7)], np.linspace(.009, .005, 7), 6), 'brass'); d = V(f(1)) - V(f(.9)); g.add(lathe([(0, -.075), (.018, -.07), (.022, -.05), (.022, .05), (.016, .066), (.004, .072), (.003, .13), (0, .135)], 10), 'copper', loc(*f(.93)) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()); g.add(ball(.02, 8, squash=.7), 'snow', loc(*(V(f(.93)) + d.normalized() * .07)))
            else: n = V((-sin(a), cos(a), 0)); g.add(sheet(lambda u, w: V(f(u)) + V((cos(a), sin(a), -.5)) * .22 * u ** 3 + n * (w - .5) * .035 * (1 - u) ** .6, 8, 2, .004), 'goldsatin' if i % 2 else 'brass')
        rd.append(g.mesh(f'LkReed{k}'))
    Ms = []; pk = []
    for i in range(13):
        while True:
            a0 = R.random() * TAU
            if gapdist(a0) > 2.4: break
        for j in range(3): a = a0 + R.gauss(0, .045); r = 9.02 + R.random() * .6; Ms.append(loc(r * cos(a), r * sin(a), max(ground(a, r), 0)) @ rz(R.random() * 6) @ sc(.8 + .5 * R.random())); pk.append(R.randrange(4))
    scat('LkReeds', rd, Ms, pk)
    # little gold lanterns around the shore, two at each end of the road
    g = Geo(); g.add(lathe([(.075, 0), (.07, .03), (.045, .045), (.03, .09), (.016, .13), (.013, .52), (.022, .54), (.022, .56), (.05, .585), (.052, .60)], 14), 'gold'); g.add(lathe([(.030, .605), (.042, .63), (.042, .70), (.030, .725)], 6), 'lk_lamp')
    for i in range(6): a = TAU * i / 6; g.add(tube([(.056 * cos(a), .056 * sin(a), .60), (.056 * cos(a), .056 * sin(a), .735)], .005, 5), 'gold')
    g.add(lathe([(.074, .73), (.07, .745), (.03, .80), (.012, .81), (.012, .84), (0, .85)], 6), 'gold'); g.add(lathe([(.068, .752), (.066, .775), (.035, .825), (0, .845)], 12), 'snow'); lm = g.mesh('LkLamp'); A = [rad(30 * i) for i in range(12) if i != 9] + [rad(q + s * 8.6) for q, _ in GAPS for s in (-1, 1)]
    scat('LkLamps', [lm], [loc(8.78 * cos(a), 8.78 * sin(a), max(ground(a, 8.78), 0) - .01) @ rz(a) @ sc(1.05) for a in A])
def one_mesh(g, m, angle=60): return Geo().add(g, m).mesh('LkM', angle)
def scat(name, ms, Ms, pk=None):
    for o in scatter(name, ms, Ms, pk): o.parent = R0[0]
# ------------------------------------------------------------------ iris
def iris():
    n = 12; tw = rad(34); th = TAU / n
    def seam(k, m=9): return [(r * cos(a), r * sin(a)) for r, a in ((q * RI * .985, k * th / 2 + tw * (1 - q) ** 1.0) for q in np.linspace(.02, 1, m))]
    A, B = seam(-1), seam(1); rim = [(RI * .985 * cos(a), RI * .985 * sin(a)) for a in np.linspace(-th / 2, th / 2, 6)[1:-1]]; out = np.array(A + rim + B[::-1]); c = np.array([RI * .66 * cos(tw * .3), RI * .66 * sin(tw * .3)])
    def inset(e): d = np.array(out); m = len(d); r = []; t = np.roll(d, -1, 0) - np.roll(d, 1, 0); t /= np.linalg.norm(t, axis=1)[:, None]; return [tuple(q) for q in d + np.c_[-t[:, 1], t[:, 0]] * e]
    g = Geo(); g.add(plate([inset(.004)], .035, .006), 'silver'); q = np.array(inset(.035)); q = q[np.hypot(q[:, 0], q[:, 1]) > .30]; g.add(plate([[tuple(w) for w in q]], .012, .004), 'iceblue_w', loc(0, 0, .034)); setjewel(g, .05, loc(RI * .80 * cos(tw * .2), RI * .80 * sin(tw * .2), .05)); setjewel(g, .03, loc(RI * .58 * cos(tw * .42), RI * .58 * sin(tw * .42), .05)); g.add(crystal([(.02, 0), (.10, .055), (.30, .03), (.42, 0)]), 'gold', rz(tw * .8) @ loc(0, 0, .045)); g.add(tube([(RI * .985, -.12, .018), (RI * .985, .12, .018)], .02, 8), 'gold')
    sl = [(x * .999 + c_ * .013, y * .999 + s__ * .013, .0345) for (x, y), (c_, s__) in zip(A, [(-sin(atan2(y, x) - .25), cos(atan2(y, x) - .25)) for x, y in A])][1:-1]; g.add(tube(sl, .0065, 6), 'lk_seam')      # light leaks along the seams while the shaft below comes on
    me = g.mesh('LkBlade'); t0 = T['palace0'] - .20; drop = lambda e: loc(.085 * ease(e, .35, 1.), 0, -.13 * ease(e, 0, .5)) @ hinge((RI, 0, .0), (0, 1, 0), -rad(90) * e) @ loc(0, 0, .02)
    for i in range(n): o = P_('LkBlade', me); M = rz(TAU * i / n); anim(o, lambda f, M=M, i=i: M @ drop(ease(f / FPS, t0 + (i % 2) * .05, t0 + .34 + (i % 2) * .05)), 300, 340)
# ------------------------------------------------------------------ snowflake
def blade_(g, st, k, edge=.0075, M=None, rib=.35):
    """One clear blade of the snowflake: ice body, white sawn rim on both sides, a fine white ridge on top."""
    M = M or Matrix(); g.add(crystal(st, k, k * .35), 'lk_arm', M, True); q = [(x, w) for x, w in st]
    for s in (-1, 1): g.add(tube([(x, s * w / 2, 0) for x, w in q], [edge * (.5 if w < 1e-6 else 1.) for _, w in q], 6), 'lk_edge', M)
    g.add(tube([(x, 0, w * k + .001) for x, w in q], [edge * .6 * (.5 if w < 1e-6 else 1.) for _, w in q], 5), 'lk_edge', M)
def tilt(az, lo, hi):
    """Parts in front lie almost flat so the camera looks onto them, parts behind the palace stand up towards it. az in radians."""
    return lo + (hi - lo) * (1 - cos(az - rad(-54))) / 2
def flake():
    L1 = 1.62
    g = Geo(); g.add(tube([(0, -.11, 0), (0, .11, 0)], .035, 10), 'gold'); g.add(box(.10, .16, .035, .01, (.05, 0, 0)), 'gold')
    blade_(g, [(.05, .15), (.17, .34), (.36, .24), (.56, .19), (.78, .27), (1.0, .17), (1.13, .23), (1.33, .13), (1.47, .28), (L1 + .10, 0)], .36, .0056); g.add(tube([(.06, 0, -.03), (1.40, 0, -.02)], .012, 6), 'silver')
    hx = lambda r: [(r * cos(a), r * sin(a)) for a in np.linspace(0, TAU, 6, endpoint=False)]; hp = plate([hx(.115), cw(hx(.085))], .018, .005); hq = plate([hx(.088)], .008, .002)
    for s in (1, -1): M = loc(.59, 0, .056 if s > 0 else -.030) @ (rx(pi) if s < 0 else rz(0)); g.add(hp, 'silver', M); g.add(hq, 'lk_petal', M)
    for x, r in ((.17, .055), (.59, .036), (1.46, .040)): setjewel(g, r, loc(x, 0, .112 if x < .5 else .072 if x < 1 else .092), rim='silver')
    for s, l in ((.40, .06), (.78, .055), (1.12, .05)): g.add(box(.05, .20 if l > .05 else .16, .03, .008, (s, 0, 0)), 'gold')
    arm = g.mesh('LkArm', 25); br = []
    for ln, w in ((.97, .094), (.76, .084), (.46, .068)):
        g = Geo(); blade_(g, [(.03, w * .9), (.14, w * 1.9), (ln * .5, w * 1.5), (ln * .74, w * 1.0), (ln * .86, w * 2.2), (ln * 1.05, 0)], .44, .0046); g.add(lathe([(.030, -.035), (.034, -.02), (.034, .02), (.030, .035), (.018, .040), (.016, .05), (0, .052)], 12), 'gold'); br.append((g.mesh('LkBranch', 25), ln))
    tw_ = []
    for ln in (.25, .19):
        g = Geo(); blade_(g, [(.0, .026), (.04, .050), (ln * .60, .038), (ln * .78, .080), (ln, 0)], .46, .0034); g.add(lathe([(.014, -.016), (.017, 0), (.014, .018), (.006, .024), (0, .024)], 8), 'gold'); tw_.append(g.mesh('LkTwig', 25))
    # frosted leaves between the arms
    g = Geo(); W = lambda u: .30 * sin(pi * min(u, 1) ** .62) ** .9 * (1 - .15 * u); LP = 1.10; out = [(LP * u, -W(u)) for u in np.linspace(.02, 1, 16)] + [(LP * u, W(u)) for u in np.linspace(1, .02, 16)[1:]]; inn = [(.05 + (x - .02) * .90, y * .80) for x, y in out]
    g.add(plate([out, cw(inn)], .035, .009), 'silver', loc(0, 0, -.018)); g.add(plate([inn], .020, .004), 'lk_arm', loc(0, 0, -.010)); g.add(tube([(x, y, .004) for x, y in inn], .0055, 6, True), 'lk_edge'); g.add(crystal([(.04, .05), (.12, .07), (.7, .03), (LP + .03, 0)], .4), 'gold', loc(0, 0, .006)); g.add(tube([(0, -.13, 0), (0, .13, 0)], .035, 10), 'gold'); g.add(box(.09, .15, .035, .01, (.045, 0, 0)), 'gold')
    for u in (.22, .38, .54, .70):
        for s in (-1, 1): g.add(tube([(LP * u, 0, .012), (LP * (u + .06), s * W(u) * .45, .014), (LP * (u + .13), s * W(u + .13) * .84, .012)], .0042, 5), 'lk_edge')
    setjewel(g, .045, loc(.30, 0, .035)); setjewel(g, .03, loc(.56, 0, .03)); setjewel(g, .022, loc(.76, 0, .028)); setjewel(g, .045, loc(.30, 0, -.02) @ rx(pi)); leaf = g.mesh('LkLeaf', 25)
    t0 = T['flake0']
    for k in range(6):
        az = rad(-90 + 60 * k); ts = t0 + .085 * k; A = P_('LkArm', arm); base = rz(az) @ loc(RH, 0, ZH); anim(A, lambda f, base=base, ts=ts, tz=tilt(az, 4., 27.): base @ ry(-rad(154 - (154 - tz) * lock(f / FPS, ts, ts + 1.0, n=.03))), 262, 326)
        for bi, ((bm, ln), s0, lz) in enumerate(zip(br, (.40, .78, 1.12), (-.012, .0, .012))):
            for s in (-1, 1):
                tb = ts + .52 + .13 * bi; B = P_('LkBranch', bm, None, A); anim(B, lambda f, s0=s0, s=s, lz=lz, tb=tb: loc(s0, s * .055, lz) @ rz(s * rad(5 + 55 * lock(f / FPS, tb, tb + .55, n=.08))), 270, 330)
                for wi, (q, m) in enumerate((((.34, 0), (.60, 1)), ((.36, 1),), ())[bi]):
                    for z in (-1, 1): X = P_('LkTwig', tw_[m], None, B); tx = tb + .26 + .08 * wi; anim(X, lambda f, q=q, z=z, tx=tx: loc(q, z * .012, .006 * z) @ rz(z * rad(3 + 57 * lock(f / FPS, tx, tx + .4, n=.10))), 275, 335)
        az = rad(-60 + 60 * k); tl = t0 + .5 + .07 * k; F = P_('LkLeaf', leaf); base = rz(az) @ loc(RH, 0, ZH); anim(F, lambda f, base=base, tl=tl, tz=tilt(az, 7., 36.): base @ ry(-rad(173 - (173 - tz) * lock(f / FPS, tl, tl + .85, n=.03))), 262, 330)
# ------------------------------------------------------------------ cut ice, snow on ledges, icicles
def lump(sd, n=10, k=.35, sq=.8): v, f = ball(1., n, squash=sq); return np.array([q * (1 + k * fn_(q * 1.6 + sd)) for q in v]), f
def cut(g, prof, n, M=None, mat='lk_icewall', ch=.10, phase=0., closed=False):
    """Block of ice with n flat sides along a profile of (radius, z). Each corner is sawn off and white. closed joins the last ring to the first, for hollow walls with an inner face."""
    A = []; K = []; h = pi / n; dl = h * ch
    for i in range(n): c = 2 * h * (i + .5) + phase; A += [c - dl, c + dl]
    k = cos(h) / cos(h - dl); m = 2 * n; v = []; rows = []
    for r, z in prof:
        if r < 1e-6: rows.append([len(v)] * m); v.append((0, 0, z))
        else: rows.append(list(range(len(v), len(v) + m))); v += [(r * k * cos(a), r * k * sin(a), z) for a in A]
    wide = []; thin = []
    for p, q in list(zip(rows, rows[1:])) + ([(rows[-1], rows[0])] if closed else []):
        for i in range(m):
            j = (i + 1) % m; f = [p[i], p[j], q[j], q[i]]; f = [w for w_i, w in enumerate(f) if w not in f[:w_i]]
            if len(f) > 2: (thin if i % 2 == 0 else wide).append(f)
    v = np.array(v, float); g.add((v, wide), mat, M, True); g.add((v, thin), 'lk_cut', M, True)
def snowring(g, r, z, w, h, sd=0., cover=.55, n=72, M=None):
    """Snow that lies on a round ledge: lumpy, with gaps."""
    v = []; f = []; m = 6; amt = [cl(fn_((cos(TAU * i / n) * 2.1 + sd, sin(TAU * i / n) * 2.1, sd * 1.7)) * 1.5 + .35 * fn_((cos(TAU * i / n) * 8 + sd, sin(TAU * i / n) * 8, 3)) + cover) for i in range(n)]
    for i, q in enumerate(amt):
        a = TAU * i / n
        for j in range(m): b = pi * j / (m - 1); R_ = r - cos(b) * w * .5 * (.55 + .45 * q) ; v.append((R_ * cos(a), R_ * sin(a), z - .004 + h * q * sin(b) ** .7 * (1 + .25 * fn_((i * .9, j, sd)))))
    for i in range(n):
        k = (i + 1) % n
        if amt[i] > .02 or amt[k] > .02: f += [[i * m + j, i * m + j + 1, k * m + j + 1, k * m + j][::-1] for j in range(m - 1)]
    if f: g.add((np.array(v), f), 'snow', M)
def snowline(g, P, r, sd=0., M=None, sq=.7):
    """Snow along the top of a rail or gable."""
    P = np.array(P, float); t_ = np.linspace(0, 1, max(len(P) * 3, 14)); c = np.linspace(0, 1, len(P)); Q = np.c_[[np.interp(t_, c, P[:, k]) for k in range(3)]].T; rr = np.array([r * (.35 + .9 * abs(fn_((u * 7 + sd, sd, 1))) + .55 * sin(pi * u) ** .5) for u in t_]); rr[0] = rr[-1] = r * .2; v, f = tube(Q, rr, 7); g.add((v, f), 'snow', M)
def snowcone(g, prof, sd, wind=rad(120), cover=.35, th=.016, M=None, n=40, m=14, v1=.55):
    """Snow that sticks to the weather side of a spire, ragged at its lower and upper edge."""
    Z = [z for _, z in prof]; Rr = [r for r, _ in prof]; z0, z1 = Z[0], Z[0] + (Z[-1] - Z[0]) * v1; v = []; amt = []
    for j in range(m + 1):
        z = z0 + (z1 - z0) * j / m; r = np.interp(z, Z, Rr)
        for i in range(n): a = TAU * i / n; q = cl((.55 * cos(a - wind) + cover - .75 * (j / m) ** 1.2 + 1.1 * fn_((cos(a) * 1.8 + sd, sin(a) * 1.8, z * 6)) + .4 * fn_((cos(a) * 6, sin(a) * 6 + sd, z * 19))) * 2.2); amt.append(q); rr = r + (th * q ** .6 if q > 0 else -.0005); v.append((rr * cos(a), rr * sin(a), z + th * q * .4))
    f = [[j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i] for j in range(m) for i in range(n)]; f = [q for q in f if sum(amt[w] > .02 for w in q) >= 2]
    if f: g.add((np.array(v), f), 'snow', M)
_ice = {}
def icicle(l, r, sd):
    k = (round(l, 2), round(r, 3), sd % 5)
    if k not in _ice: _ice[k] = lathe([(0, -l)] + [(r * u ** .75 * (1 + .16 * sin(u * 17 + sd)) + .0012, -l * (1 - u)) for u in np.linspace(.08, 1, 9)] + [(0, .004)], 7)
    return _ice[k]
def icicles(g, r, z, n, l, sd=0, M=None, a0=0., a1=TAU, rr=.011):
    """Icicles in groups under a round ledge."""
    R = random.Random(sd)
    for i in range(n):
        a = a0 + (a1 - a0) * (i + R.random() * .8) / n; q = max(fn_((cos(a) * 3 + sd, sin(a) * 3, 2)) + .45, 0) * (.4 + .9 * R.random())
        if q > .12: g.add(icicle(l * q, rr * (.55 + .7 * q), i), 'lk_icicle', (M or Matrix()) @ loc(r * cos(a), r * sin(a), z) @ sc(1, 1, 1))
def uvpanes(m):
    """Each window pane gets its own coordinates: x -1 to 1, y 0 to 1."""
    ids = [i for i, q in enumerate(m.materials) if q.name in ('lk_pane', 'lk_panew', 'lk_heart')]; uv = m.uv_layers.new(name='UVMap')
    for p in m.polygons:
        if p.material_index in ids and p.loop_total > 6:
            c = [m.vertices[i].co for i in p.vertices]; o = (c[0] + c[-1]) / 2; X = c[-1] - c[0]; w = X.length / 2; X = X.normalized(); top_ = max(c, key=lambda q: (q - o).length); Y = top_ - o; Y -= X * Y.dot(X); h = Y.length; Y = Y.normalized()
            for li, q in zip(p.loop_indices, c): uv.data[li].uv = ((q - o).dot(X) / w, (q - o).dot(Y) / h)
    return m
# ------------------------------------------------------------------ palace
def finial(g, M, s=1.):
    g.add(lathe([(.030, 0), (.034, .012), (.014, .03), (.012, .05), (.030, .07), (.034, .085), (.028, .105), (.009, .12), (.007, .20), (.013, .21), (.005, .225), (.002, .34), (0, .35)], 10), 'gold', M @ sc(s))
def spire(g, M, r, h, n=8, big=False, sd=0.):
    """Solid spire of clear ice with sawn white edges, a milky core that carries the light, gold crockets, snow on the weather side."""
    pr = [(r * 1.22, -.03 * h), (r * 1.18, 0), (r * .86, .07 * h), (r * .60, .22 * h), (r * .38, .45 * h), (r * .20, .72 * h), (r * .07, h)]; cut(g, [(0, -.03 * h)] + pr + [(0, h)], n, M, 'lk_iceclear', .16, pi / n); q = max(r * .035, .0045)
    g.add(lathe([(0, .0)] + [(r * k * (1 + .2 * sin(i * 2.4 + sd)), z * h) for i, (k, z) in enumerate(((.34, .01), (.30, .10), (.20, .22), (.15, .36), (.10, .50), (.05, .64)))] + [(0, .74 * h)], 10), 'lk_core', M)
    for i in range(n):
        a = TAU * i / n
        for u in np.linspace(.12, .86, 7 if big else 5): p = np.interp(u * h, [z for _, z in pr], [p for p, _ in pr]) + q * 1.6; g.add(ball(q * 1.7, 6, (p * cos(a), p * sin(a), u * h)), 'gold', M)
    for u in (.10, .33, .55): p = np.interp(u * h, [z for _, z in pr], [p for p, _ in pr]) * 1.02; g.add(lathe([(p, -q), (p + q * 1.6, 0), (p, q)], n), 'silver', M @ loc(0, 0, u * h))
    snowcone(g, [(p * 1.0, z) for p, z in pr], sd, M=M, cover=.30, th=r * .13, n=28, m=16); finial(g, M @ loc(0, 0, h - .01), max(r * 2.6, .45))
def lancet(g, F, w, h, pane='lk_pane', tr=True):
    """Window: gold-rimmed pointed frame, glowing pane set back, silver tracery."""
    o = arch(w, h, 6); i = shift(arch(w * .82, h * .90, 6), 0, h * .035); g.add(plate([o, cw(i)], .022, .005), 'silver', F @ loc(0, 0, -.004)); g.add(face3(i), pane, F @ loc(0, 0, .003))
    if tr: g.add(plate([arch(w * 1.26, h * 1.10, 6), cw(shift(arch(w * 1.10, h * 1.01, 6), 0, .001))], .030, .005), 'gold', F @ loc(0, 0, -.006)); g.add(ball(w * .10, 8, (0, h * 1.13, .012)), 'gold', F)
    if tr: g.add(box(w * .07, h * .70, .012, .003, (0, h * .37, .008)), 'silver', F); g.add(plate([circ(w * .20, 0, h * .74, 10), cw(circ(w * .13, 0, h * .74, 10))], .012, .003), 'silver', F @ loc(0, 0, .002))
def mould(g, r, z, s=1., n=24, mat='silver', beads=0): g.add(lathe([(r, -.03 * s), (r + .022 * s, -.02 * s), (r + .018 * s, -.004 * s), (r + .042 * s, .010 * s), (r + .042 * s, .022 * s), (r + .01 * s, .032 * s), (r, .036 * s)], n), mat, loc(0, 0, z)); [g.add(ball(.010 * s, 6, ((r + .034 * s) * cos(TAU * i / beads), (r + .034 * s) * sin(TAU * i / beads), z - .010 * s)), 'gold') for i in range(beads)]
def crown(g, r, z, n, w, h):
    """Open gallery of small pointed arches with pinnacles."""
    e = Geo(); pl = plate([[(-w / 2, 0)] + [(w / 2, 0), (w / 2, h * .72), (0, h), (-w / 2, h * .72)], cw(shift(arch(w * .66, h * .66, 5), 0, .012))], .014, .003)
    for i in range(n): a = TAU * i / n; g.add(pl, 'silver', FM(a, r * cos(pi / n), z)); b = a + pi / n; g.add(lathe([(.010, 0), (.010, h * .85), (.016, h * .9), (.003, h * 1.35), (0, h * 1.4)], 6), 'gold', loc(r * cos(b), r * sin(b), z))
    snowring(g, r * .93, z + .004, r * .16 + .02, .030 + r * .03, r * 11 + z, .60, 60)
def shaft(g, r, z0, z1, n=8, rows=2, ww=None, pane='lk_pane', taper=.94, phase=0., deep=0., beads=True):
    """Tower shaft with corner ribs, mouldings and rows of windows. deep is how far it runs on inside the tier below."""
    M = rz(phase); th = max(r * .16, .016); zb_ = z0 - deep; sd = r * 37 + z0; cut(g, [(r, zb_), (r, z0), (r * taper, z1), (r * taper - th, z1), (r - th, z0), (r - th, zb_)] if deep else [(r, z0), (r * taper, z1), (r * taper - th, z1), (r - th, z0)], n, M, 'lk_icewall' if z0 < 2.2 else 'lk_iceclear', .10, 0., True)
    if pane != 'lk_heart': g.add(lathe([(0, z0 + .02)] + [(r * .46 * (1 + .16 * sin(u * 9 + sd)), z0 + .02 + (z1 - z0 - .06) * u) for u in np.linspace(0, 1, 9)] + [(0, z1 - .04)], 14), 'lk_core', M)
    H = (z1 - z0) / rows; side = 2 * r * sin(pi / n); ww = ww or side * .52
    for j in range(rows):
        zb = z0 + H * j; rr = r * (1 + (taper - 1) * (j + .1) / rows); mould(g, rr * .99, zb + .012, .55 if r < .3 else 1., n * 3, 'silver' if j else 'gold', (n * 3 if beads and r > .3 else 0))
        for i in range(n): lancet(g, M @ FM(TAU * i / n, rr * cos(pi / n) - .003, zb + H * .16) @ rx(-atan(r * (1 - taper) / (z1 - z0))), ww, H * .70, 'lk_panew' if pane == 'lk_pane' and zb < 1.35 and j < 2 else pane, r > .2)
        if j or r > .3: snowring(g, rr * 1.03, zb + .012 + .030 * (.55 if r < .3 else 1.), .040 + r * .05, .022 + r * .02, sd + j, .42, 48 if r < .3 else 96); icicles(g, rr * 1.045, zb - .002, int(9 + r * 60), .05 + r * .16, int(sd * 7 + j), rr=.006 + r * .008)
    mould(g, r * taper, z1, .7 if r < .3 else 1.1, n * 3, 'gold'); icicles(g, r * taper + .026 * (.7 if r < .3 else 1.1), z1 - .006, int(10 + r * 70), .07 + r * .20, int(sd * 5 + 3), rr=.007 + r * .008)
def palace():
    """Tiers from outside to inside. Each is built at its final height and slides up out of the well, the inner ones last."""
    tiers = []; g = Geo()          # ---- 0 terrace with six stairs
    Z0 = .40; g.add(lathe([(0, -.3), (1.60, -.3), (1.60, .06), (1.585, .075), (1.50, .075)], 72), 'silver'); g.add(lathe([(1.27, .07), (1.25, .08), (1.235, Z0 - .05), (1.26, Z0 - .035), (1.26, Z0 - .012), (1.24, Z0), (0, Z0)], 72), 'lk_icewall'); mould(g, 1.24, Z0 - .02, .8, 72, 'gold')
    for i in range(6):
        M = rz(rad(-90 + 60 * i)) @ loc(1.20, 0, 0); q = Geo(); q.add(lathe([(.30, .06), (.30, .10), (.275, .12), (.262, Z0 - .06), (.285, Z0 - .04), (.285, Z0 - .012), (.27, Z0), (0, Z0)], 32), 'lk_icewall', M); g.add(lathe([(.268, Z0 - .055), (.300, Z0 - .035), (.300, Z0 - .010), (.275, Z0 + .004)], 32), 'gold', M); g.add(lathe([(.300, .07), (.312, .085), (.300, .105)], 32), 'silver', M); g.add((np.vstack(q.v), q.f), 'lk_icewall')
        for j in range(-3, 4): lancet(g, M @ FM(rad(28 * j), .262, .11), .085, .20, 'lk_pane', False)
    for i in range(6):
        a = rad(-60 + 60 * i); n = 7
        for k in range(n): h = Z0 * (n - k) / n; d = 1.27 + .050 * k; g.add(box(.050, .50, h, .007, (d, 0, h / 2)), 'lk_icewall', rz(a)); g.add(box(.010, .50, .010, .003, (d + .022, 0, h - .003)), 'lk_cut', rz(a))
        for s in (-1, 1):
            g.add(tube([(1.20, s * .26, Z0 + .10), (1.30, s * .26, Z0 + .04), (1.56, s * .26, .17), (1.585, s * .26, .19)], .013, 6), 'gold', rz(a)); g.add(lathe([(.03, .06), (.03, .10), (.018, .12), (.018, .20), (.03, .22), (.02, .24)], 10), 'silver', rz(a) @ loc(1.565, s * .26, 0)); g.add(ball(.026, 10, (1.565, s * .26, .262)), 'lk_pane', rz(a))
            for k in range(4): x = 1.26 + .075 * k; g.add(tube([(x, s * .26, .10), (x, s * .26, Z0 + .055 - .47 * (x - 1.28))], .006, 5), 'silver', rz(a))
    for i in range(48):
        a = TAU * i / 48; 
        if abs(((degrees(a) + 60 + 30) % 60) - 30) > 11.5: g.add(lathe([(.012, 0), (.007, .02), (.013, .05), (.007, .08), (.012, .10)], 6), 'silver', rz(a) @ loc(1.225, 0, Z0))
    # curtain walls with great arches and rose tracery between the turrets
    RW = 1.13; wd = .74; hw = .92
    ar = arch(.52, .80, 9); wall = plate([[(-wd / 2, 0), (wd / 2, 0), (wd / 2, hw * .86), (.16, hw * .92), (0, hw * 1.22), (-.16, hw * .92), (-wd / 2, hw * .86)], cw(shift(ar, 0, .0)), cw(circ(.055, 0, hw * .985, 14, 4))], .085, .011); fr = plate([arch(.56, .835, 9), cw(shift(arch(.49, .775, 9), 0, 0))], .03, .008)
    tra = plate([arch(.50, .785, 9), cw(shift(arch(.19, .46, 6), -.115, .0)), cw(shift(arch(.19, .46, 6), .115, .0)), cw(circ(.088, 0, .565, 24, 6)), cw(circ(.026, -.15, .505, 8)), cw(circ(.026, .15, .505, 8))], .022, .005)
    for i in range(6):
        F = FM(rad(-60 + 60 * i), RW * cos(rad(0)) - .04, Z0); g.add(wall, 'lk_icewall', F @ loc(0, 0, -.025)); g.add(fr, 'gold', F @ loc(0, 0, .05)); snowline(g, [(-wd / 2 - .01, hw * .87, .02), (-.16, hw * .945, .02), (-.03, hw * 1.20, .02)], .026, i, F); snowline(g, [(wd / 2 + .01, hw * .87, .02), (.16, hw * .945, .02), (.03, hw * 1.20, .02)], .026, i + 9, F); [g.add(icicle(.05 + .10 * abs(fn_((i, x_ * 9, 1))), .010, int(x_ * 90)), 'lk_icicle', F @ loc(x_, .80 - abs(x_) * 1.02, .062) @ rx(-pi / 2)) for x_ in (-.17, -.12, -.075, .06, .10, .155)]; g.add(tra, 'lk_cut', F @ loc(0, 0, .022)); g.add(tube([(-wd / 2, hw * .86, .035), (-.16, hw * .93, .035), (0, hw * 1.24, .035), (.16, hw * .93, .035), (wd / 2, hw * .86, .035)], .014, 6), 'silver', F); finial(g, F @ loc(0, hw * 1.22, .03) @ rx(-pi / 2), .62)
        for s in (-1, 1):
            g.add(crystal([(0, .045), (.06, .055), (.12, .028), (.34, 0)], .5, .5), 'lk_iceclear', F @ loc(s * .30, hw * .87, .035) @ rz(pi / 2), True); g.add(tube([(s * .305, .02, .058), (s * .305, hw * .84, .058)], .012, 6), 'silver', F)
            for k in range(4): g.add(plate([circ(.032, 0, 0, 24, 4), cw(circ(.017, 0, 0, 10))], .012, .003), 'silver', F @ loc(s * (.265 - .012 * k * k), hw * (.60 + .085 * k), .056)); g.add(jewel(.014, 8), 'lk_gem', F @ loc(s * (.265 - .012 * k * k), hw * (.60 + .085 * k), .062), True)
            for k in range(5): u = k / 5 + .1; y = hw * (.93 + (1.24 - .93) * u); g.add(ball(.014, 6, (s * .16 * (1 - u), y + .012, .035)), 'gold', F)
    snowring(g, 1.17, Z0 - .002, .16, .045, 1.3, .30, 160); snowring(g, 1.555, .070, .085, .050, 4.1, .45, 200)
    for i in range(6):
        a = rad(-60 + 60 * i); snowring(g, .283, Z0 + .002, .05, .034, i * 2.3, .5, 60, rz(a + rad(30)) @ loc(1.20, 0, 0)); icicles(g, .298, Z0 - .034, 26, .15, i, rz(a + rad(30)) @ loc(1.20, 0, 0), -1.7, 1.7, .012)
        for s in (-1, 1): snowline(g, [(1.22, s * .262, Z0 + .108), (1.30, s * .262, Z0 + .052), (1.55, s * .262, .182)], .020, i * 3 + s, rz(a))
        for k in range(7):
            for s in (-1, 1): h = Z0 * (7 - k) / 7; g.add(move(lump(i * 7 + k * 3 + s, 10, .5, .5), loc(1.272 + .050 * k, s * (.215 - .02 * abs(fn_((i, k, s)))), h + .002) @ sc(.022, .045, .020)), 'snow', rz(a))
    tiers.append((g, 1.65, 0.))
    g = Geo()          # ---- 1 six outer turrets
    H1 = [1.62, 1.34]
    for i in range(6):
        a = rad(-90 + 60 * i); h = H1[i % 2]; q = Geo(); shaft(q, .155, 0, h, 8, 3, beads=False); crown(q, .185, h + .02, 8, .13, .13); M = loc(1.20 * cos(a), 1.20 * sin(a), Z0) @ rz(a)
        for v_, m_ in ((q, M),):
            f_ = 0; vv = np.vstack(q.v); 
            for mi, nm in enumerate(q.names): idx = [f for f, m in zip(q.f, q.m) if m == mi]; fl = [x for x, m in zip(q.flat, q.m) if m == mi]; g.add((vv, idx), nm, M); g.flat[-len(idx):] = fl
        # flying buttress to the keep
        d = lambda u: 1.06 - .40 * u; zc = lambda u: 1.22 + .62 * sin(u * pi / 2); g.add(tube([(d(u), 0, Z0 + zc(u)) for u in np.linspace(0, 1, 9)], .022, 8), 'silver', rz(a)); g.add(tube([(d(u), 0, Z0 + zc(u) + .13 + .10 * u) for u in np.linspace(0, 1, 9)], .014, 6), 'gold', rz(a))
        for u in np.linspace(.08, .92, 7): g.add(tube([(d(u), 0, Z0 + zc(u)), (d(u), 0, Z0 + zc(u) + .13 + .10 * u)], .007, 5), 'silver', rz(a))
        snowline(g, [(d(u), 0, Z0 + zc(u) + .146 + .10 * u) for u in np.linspace(0, 1, 7)], .019, i * 1.7, rz(a)); [g.add(icicle(.05 + .10 * abs(fn_((i, u * 9, 4))), .009, int(u * 50)), 'lk_icicle', rz(a) @ loc(d(u), 0, Z0 + zc(u) - .018)) for u in np.linspace(.12, .9, 9)]
    tiers.append((g, 2.6, .10)); g = Geo()          # ---- 2 spires of the turrets
    for i in range(6): a = rad(-90 + 60 * i); h = H1[i % 2]; spire(g, loc(1.20 * cos(a), 1.20 * sin(a), Z0 + h + .03) @ rz(a), .135, 1.34 if i % 2 == 0 else 1.12, 8, False, i * 3.1)
    tiers.append((g, 3.6, .55)); g = Geo()          # ---- 3 keep, with a warm hall at its foot
    shaft(g, .62, Z0, 1.24, 12, 1, .24, 'lk_heart', 1., deep=.4); shaft(g, .612, 1.24, 2.26, 12, 2, .16, 'lk_pane', .94, deep=.1); crown(g, .64, 2.29, 24, .16, .19); g.add(lathe([(.62, 2.24), (.63, 2.285), (.30, 2.30)], 36), 'silver')
    for i in range(12): a = TAU * (i + .5) / 12; g.add(crystal([(0, .05), (.10, .062), (.16, .03), (.42, 0)], .5, .5), 'lk_iceclear', loc(.655 * cos(a), .655 * sin(a), 2.32) @ ry(-pi / 2), True); g.add(lathe([(.034, 0), (.040, .02), (.030, .04)], 8), 'gold', loc(.655 * cos(a), .655 * sin(a), 2.30))
    tiers.append((g, 2.85, .22)); g = Geo()          # ---- 4 ring of slim turrets on the keep
    for i in range(6): a = rad(-60 + 60 * i); M = loc(.47 * cos(a), .47 * sin(a), 0); q = Geo(); shaft(q, .078, 2.25, 2.80, 6, 2, beads=False, deep=.4); spire(q, loc(0, 0, 2.82), .072, .86, 6); vv = np.vstack(q.v); [g.add((vv, [f for f, m in zip(q.f, q.m) if m == mi]), nm, M @ rz(a), nm in ('lk_iceclear', 'lk_icewall', 'lk_cut')) for mi, nm in enumerate(q.names)]
    tiers.append((g, 3.9, .75)); g = Geo()          # ---- 5 middle tower
    shaft(g, .31, 2.25, 3.30, 8, 2, .13, 'lk_pane', .88, deep=.6); crown(g, .305, 3.33, 16, .115, .15); g.add(lathe([(.29, 3.28), (.30, 3.325), (.1, 3.33)], 24), 'silver')
    for i in range(8): a = TAU * (i + .5) / 8; g.add(tube([(.36 * cos(a), .36 * sin(a), 2.32), (.33 * cos(a), .33 * sin(a), 2.6), (.29 * cos(a), .29 * sin(a), 2.75)], .012, 6), 'silver')
    tiers.append((g, 3.6, .62)); g = Geo()          # ---- 6 upper tower
    shaft(g, .175, 3.28, 3.92, 8, 1, .09, 'lk_pane', .92, deep=.7); crown(g, .18, 3.94, 8, .125, .13)
    for i in range(8): a = TAU * (i + .5) / 8; g.add(tube([(.27 * cos(a), .27 * sin(a), 3.34), (.255 * cos(a), .255 * sin(a), 3.52), (.172 * cos(a), .172 * sin(a), 3.62)], .008, 6), 'silver')
    tiers.append((g, 4.2, .92)); g = Geo()          # ---- 7 great spire and star
    spire(g, loc(0, 0, 3.94), .16, 1.40, 8, True, 5.5); tiers.append((g, 5.75, 1.18)); me = [uvpanes(q.mesh(f'LkPal{i}')) for i, (q, _, _) in enumerate(tiers)]; t0, t1 = T['palace0'] + .10, T['palace1']
    for i, (m, (_, top, dl)) in enumerate(zip(me, tiers)):
        o = P_(f'LkPalace{i}', m); a = t0 - .04 + dl * .06; b = min(t0 + 1.50 + dl * .68, t1); drop = top + (.68 if i == 7 else .90); e1 = ease(b, a, b + .30) ** .55; am = (.020, .024, .016, .024, .016, .018, .014, .012)[i]
        def mv(f, a=a, b=b, drop=drop, e1=e1, am=am, i=i):
            t = f / FPS; q = t - b
            if q <= 0: return loc(0, 0, -drop * (1 - ease(t, a, b + .30) ** .55 / e1))
            k = exp(-6.5 * q); return loc(0, 0, am * k * sin(q * 36)) @ rz(rad(.35) * k * sin(q * 31) * (1 if i % 2 else -1)) @ rx(rad(.22) * k * sin(q * 34)) if q < .8 else Matrix()
        anim(o, mv, 305, int(t1 * FPS) + 22); dustfall(i, b)
        if i == 7: star(o)
LEDGES = {0: [(1.27, .40, 200)], 1: [(-.185, 1.95, 60), (-.17, 1.16, 40)], 2: [(-.13, 2.30, 40)], 3: [(.68, 2.30, 260), (.66, 1.26, 180)], 4: [(.56, 2.82, 90)], 5: [(.34, 3.34, 170), (.33, 2.80, 90)], 6: [(.21, 3.95, 130)], 7: [(.15, 4.10, 110), (.09, 4.60, 50)]}
def dustfall(i, b):
    """Snow shaken off the ledges of tier i when it locks at second b. Four clouds that sink at different speeds."""
    R = random.Random(i * 7 + 1); oc = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]; of = [(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5)]
    for c in range(4):
        v = []; f = []
        for r, z, n in LEDGES[i]:
            for j in range(int(n * 2.6)):
                h = j % 6; ar = R.random() * TAU; rr = abs(r) + .012 + .075 * R.random() ** 1.6; x, y = rr * cos(ar), rr * sin(ar)
                if r < 0: x += 1.20 * cos(rad(-90 + 60 * h)); y += 1.20 * sin(rad(-90 + 60 * h))
                q = .0021 + .0058 * R.random() ** 3.; k = len(v); v += [(x + q * u[0], y + q * u[1], z + .05 * R.random() * 0 + q * u[2] + .075 * ((j * 7919) % 97) / 97) for u in oc]; f += [[k + w for w in t] for t in of]
        o = P_(f'LkDust{i}{c}', one_mesh((np.array(v), f), 'lk_dust')); vt = .55 + .42 * c; life = 1.15 + .12 * c; o['fade'] = 0.
        def mv(fr, vt=vt, c=c, life=life):
            q = fr / FPS - b
            if q < -.045 or q > life + .05: return sc(.001)
            q = max(q, 0); fall = vt * (q - (1 - exp(-4.5 * q)) / 4.5) - .035 * (4 - c) / 4 * sin(min(q * 9, pi)); w = 1 + (.10 + .05 * (3 - c)) * (1 - exp(-2.2 * q)); return loc(.05 * q, .03 * q, -fall) @ rz(rad(3 * q)) @ sc(w, w, 1.)
        f0, f1 = int(b * FPS) - 2, int((b + life) * FPS) + 3; anim(o, mv, f0, f1); fr_ = np.arange(f0, f1 + 1); curves(o, '["fade"]', fr_, [cl(lin(x / FPS, b + .03, b + .11) * (1 - lin(x / FPS, b + life * .35, b + life))) for x in fr_])
# ------------------------------------------------------------------ small snowflake on top
def star(par):
    """Small snowflake star on the top spire, it turns and catches the light."""
    g = Geo()
    for i in range(6): g.add(crystal([(0, .03), (.05, .045), (.09, .022), (.17, 0)], .4), 'gold', rz(TAU * i / 6)); g.add(crystal([(.02, .02), (.06, .034), (.11, 0)], .4), 'silver', rz(TAU * (i + .5) / 6))
    g.add(ball(.026, 12), 'lk_star'); o = P_('LkStar', g.mesh('LkStar', 25), None, par); anim(o, lambda f: loc(0, 0, 5.42 + .20 * ease(f / FPS, T['palace1'] - .35, T['palace1'])) @ rz(f / FPS * .9) @ rx(pi / 2) @ sc(1.05 * ease(f / FPS, T['palace1'] - .35, T['palace1']) + .01), 300, 1000, 3)
# ------------------------------------------------------------------ skaters
def figure(kind, body, trim, scarfm, d=1, s_=1.):
    """Parts of one skater, height 1, moving toward +x. Returns meshes for base, body, arm, scarf."""
    b = Geo(); O = [(.21 * cos(a) * (1 + .25 * (cos(a) > .8)), .075 * sin(a) * abs(cos(a / 2 if 0 else a * .5)) ** .0) for a in np.linspace(0, TAU, 28, endpoint=False)]; b.add(plate([O], .035, .010), 'gold', loc(0, 0, .02)); b.add(plate([[(x * .8, y * .7) for x, y in O]], .012, .004), body, loc(0, 0, .053)); b.add(lathe([(.016, -.085), (.022, -.075), (.022, .02)], 10), 'steel'); b.add(tube([(.19, 0, .035), (.27, 0, .04), (.29, 0, .085)], .012, 6), 'gold')
    for s in (-1, 1): b.add(screw(.014, .010), 'steel', loc(s * .15, 0, .054))
    o_ = .28 / s_; b.add(box(.045, o_, .016, .004, (0, -d * o_ / 2, .070)), 'gold'); b.add(lathe([(.030, .050), (.034, .060), (.034, .080), (.020, .086), (.018, .096), (0, .098)], 16), 'gold', loc(0, -d * o_, 0)); b.add(ball(.013, 8, (0, -d * o_, .098)), 'gemruby')
    g = Geo(); Q = lambda P, r, m, n=8: g.add(tube(P, r, n), m)
    Q([(0, 0, .06), (.02, 0, .22), (0, 0, .44)], [.017, .026, .036], 'gold'); g.add(box(.15, .014, .03, .005, (.01, 0, .062)), 'silver'); g.add(ball(.026, 10, (.01, 0, .09)), 'gold')
    if kind == 'w':
        def sk(u, v): a = TAU * u; r = .052 + (.235 - .052) * (1 - v) ** 1.35; r *= 1 + .085 * (1 - v) * cos(9 * a); return (r * cos(a) - .05 * (1 - v) ** 2, r * sin(a), .19 + .37 * v + .012 * cos(9 * a) * (1 - v))
        g.add(sheet(sk, 72, 12, .008), body); hem = [sk(u, 0) for u in np.linspace(0, 1, 72, endpoint=False)]; g.add(tube(hem, .009, 6, True), 'gold'); g.add(tube([sk(u, .16) for u in np.linspace(0, 1, 72, endpoint=False)], .005, 5, True), trim)
        def sk2(u, v): a = TAU * u; r = (.045 + .11 * (1 - v)) * (1 + .06 * (1 - v) * cos(7 * a)); return (r * cos(a) - .01, r * sin(a), .40 + .16 * v)
        g.add(sheet(sk2, 56, 5, .006), trim); g.add(tube([sk2(u, 0) for u in np.linspace(0, 1, 56, endpoint=False)], .005, 5, True), 'gold')
        g.add(lathe([(.048, .55), (.050, .565), (.046, .58), (.060, .64), (.078, .69), (.072, .73), (.045, .765), (.026, .785), (.024, .83)], 24), body); Q([(-.03, 0, .40), (-.18, .02, .33), (-.34, .03, .36)], [.034, .026, .016], 'gold'); g.add(box(.13, .012, .028, .004, (-.39, .03, .35)), 'silver', None)
    else:
        def ct(u, v): a = .35 + (TAU - .7) * u; r = .062 + (.165 - .062) * (1 - v) ** 1.2; return (r * cos(a) - .07 * (1 - v) ** 2, r * sin(a) * .92, .20 + .36 * v)
        g.add(sheet(ct, 48, 10, .010), body); g.add(tube([ct(u, 0) for u in np.linspace(0, 1, 48)], .008, 6), 'gold'); [g.add(tube([ct(e, v) for v in np.linspace(0, 1, 10)], .007, 6), 'gold') for e in (0, 1)]
        g.add(lathe([(.062, .55), (.066, .565), (.064, .58), (.076, .65), (.090, .70), (.080, .74), (.048, .77), (.028, .785), (.025, .83)], 24), body); Q([(-.02, .02, .42), (-.13, .03, .25), (-.30, .03, .22)], [.036, .028, .018], 'steel'); g.add(box(.13, .012, .028, .004, (-.34, .03, .205)), 'silver')
        [g.add(ball(.0085, 8, (.079 + .008 * k * (k < 3), 0, .60 + .035 * k)), 'gold') for k in range(4)]
    g.add(lathe([(.052, .555), (.066 if kind == 'm' else .054, .565), (.052, .578)], 24), 'gold'); g.add(tube([(.050 * cos(a), .056 * sin(a), .775 + .012 * cos(a)) for a in np.linspace(0, TAU, 24, endpoint=False)], .019, 8, True), 'pearl'); g.add(ball(.064, 24, (0, 0, .885), 1.12), 'ivory' if kind == 'w' else 'gold')
    if kind == 'w': g.add(ball(.032, 14, (-.052, 0, .935)), 'gold'); g.add(tube([(.066 * cos(a), .066 * sin(a), .905 + .012 * cos(a)) for a in np.linspace(0, TAU, 28, endpoint=False)], .007, 6, True), 'gold'); setjewel(g, .012, loc(.068, 0, .92) @ ry(pi / 2), 'gemruby')
    else: g.add(lathe([(.088, .925), (.092, .932), (.060, .938), (.055, .99), (.060, 1.045), (.055, 1.05), (0, 1.052)], 28), body); g.add(lathe([(.059, .94), (.064, .95), (.060, .965)], 28), 'gold')
    a = Geo(); a.add(ball(.026, 12), 'gold'); a.add(tube([(0, 0, 0), (.02, .06, -.02), (.05, .125, -.05)], [.026, .023, .020], 10), body); a.add(ball(.021, 12, (.052, .13, -.052)), 'gold'); a.add(tube([(.052, .13, -.052), (.10, .19, -.045), (.14, .245, -.02)], [.019, .017, .013], 10), body); a.add(lathe([(.017, -.01), (.022, 0), (.017, .012)], 12), 'pearl', loc(.135, .24, -.024) @ V((.04, .06, .02)).to_track_quat('Z', 'Y').to_matrix().to_4x4()); a.add(ball(.017, 10, (.152, .262, -.012)), 'gold')
    s = Geo(); s.add(sheet(lambda u, v: (-.05 - .42 * u, .03 + .05 * sin(u * 8) * u + (v - .5) * .02, .775 + .05 * sin(u * 7 + 1) * u - .02 * u + (v - .5) * .055), 26, 2, .007), scarfm); s.add(sheet(lambda u, v: (-.05 - .30 * u, -.03 - .05 * sin(u * 7) * u, .765 + .045 * sin(u * 6 + 2.4) * u - .07 * u + (v - .5) * .05), 22, 2, .007), scarfm)
    return b.mesh('LkSkBase'), g.mesh('LkSkBody', 32), a.mesh('LkSkArm'), s.mesh('LkSkScarf')
def skaters():
    # kind, body, trim, scarf, track, direction, angle from the camera's compass angle at frame 340 (-74), scale. Nobody stands before the palace door from 340 to 400.
    K = [('w', 'ruby', 'ivory', 'gold', 4.1, 1, -61, .98), ('w', 'iceblue', 'ivory', 'ruby', 4.1, 1, 40, .98), ('m', 'navy', 'gold', 'gold', 4.1, 1, 150, .98), ('m', 'emerald', 'gold', 'ruby', 5.2, -1, 108, 1.22), ('w', 'emerald', 'ivory', 'gold', 5.2, -1, -172, 1.22), ('w', 'ivory', 'iceblue', 'ruby', 5.2, -1, -75, 1.22)]; pin = {}
    for i, (kd, bd, tr, sf, R, d, ph, s) in enumerate(K):
        mb, mg, ma, ms = figure(kd, bd, tr, sf, d, s); w = (.50, .30)[R > 4.5]; a0 = -74 + ph - d * degrees(w * (340 / FPS - 13.)); up = 11.45 + .13 * i
        ang = lambda f, d=d, a0=a0, w=w: rad(a0) + d * (w * (f / FPS - 13.) + .07 * sin(f / FPS * 2.6 + a0))
        def root(f, R=R, d=d, s=s, ang=ang): a = ang(f); return loc(R * cos(a), R * sin(a), 0) @ rz(a + d * pi / 2) @ sc(s)
        o = P_('LkSkater', mb); anim(o, root, 200, 1000, 2); b = P_('LkBody', mg, None, o); beats = [12.55 + .24 * i, 14.1 + .2 * i, 15.2 + .17 * i]
        if not pin: q_ = Geo(); q_.add(gear(PR, PN, .032, 4, .30, .74, hole=.02, b=.004), 'gold'); pin['m'] = q_.mesh('LkPinion')
        G_ = P_('LkPinion', pin['m'], None, o); anim(G_, lambda f, d=d, s=s, R=R, ang=ang: loc(0, -d * .28 / s, .008 / s) @ sc(1 / s) @ rz(pi - d * pi / 2 - pi / PN + ang(f) * (R + .17) / PR), 200, 1000, 1)
        def body(f, d=d, up=up, beats=beats, i=i): t = f / FPS; tn = sum(ease(t, q, q + .85) for q in beats); k = lock(t, up, up + .6, n=.05); return hinge((0, 0, .055), (0, 1, 0), -rad(88) * (1 - k)) @ rx(-d * rad(9 + 2 * sin(t * 2.6 + i)) * k) @ rz(d * TAU * tn)
        anim(b, body, 262, 420)
        for sd in (-1, 1): X = P_('LkArm_', ma, None, b); m = sc(1, sd, 1); anim(X, lambda f, sd=sd, m=m, i=i, up=up: loc(0, sd * .078, .725) @ rx(sd * rad(12 + 16 * sin(f / FPS * 2.6 + i + (sd > 0) * 1.3) + 25 * sin(pi * lin(f / FPS, 14.1 + .2 * i, 14.95 + .2 * i)))) @ rz(rad(-14 * sin(f / FPS * 1.9 + i * 2))) @ m, 262, 1000, 2)
        z = P_('LkScarf', ms, None, b); anim(z, lambda f, i=i: hinge((-.05, 0, .775), (0, 0, 1), rad(9 * sin(f / FPS * 5 + i))) @ hinge((-.05, 0, .775), (0, 1, 0), rad(6 * sin(f / FPS * 3.7 + i))), 262, 1000, 2)
# ------------------------------------------------------------------ light
def unlink(l, o):
    """Light l does not touch object o. Keeps the wide rim light from washing out the ice."""
    c = D.collections.new('lk_nolight'); c.objects.link(o); l.light_linking.receiver_collection = c; c.collection_objects[0].light_linking.link_state = 'EXCLUDE'
def lights():
    c = C; pol = lambda az, d, z: c + V((cos(rad(az)) * d, sin(rad(az)) * d, z)); lit = lambda t: ease(t, 14.0, 15.5)
    k = area(pol(-128, 11.5, 9.5), c + V((0, 0, .8)), 3., 10., 1050, (1., .68, .38), 'LkKey'); r = area(pol(60, 12.5, 8.), c + V((0, 0, 1.2)), 2.4, 11., 900, (.34, .60, 1.), 'LkRim'); k2 = area(pol(12, 11., 9.), c + V((0, 0, 1.4)), 2., 7., 420, (.45, .85, 1.), 'LkSide')
    fl = area(pol(-80, 7., 9.5), c, 2.5, 5., 560, (.80, .92, 1.), 'LkFlake'); unlink(r, D.objects['LakeIce']); s = area(pol(150, 18., 5.2), c + V((0, 0, 2.)), .8, 10., 260, (.40, .80, 1.), 'LkStrip'); s.visible_diffuse = False; unlink(s, D.objects['LakeIce'])
    u = area(c + V((0, 0, -.075)), c + V((0, 0, -1)), 12., 12., 340, (1., .58, .20), 'LkUnder')
    for i, a in enumerate((-60, 60, 180)): b = bulb(pol(a, .88, .95), 0, (1., .36, .075), .06, 'LkHeart'); b.visible_camera = False; b.visible_glossy = False; glow(b, lambda f: 80 * lit(f / FPS) + 62 * ease(f / FPS, 12.75, 13.15) * (1 - ease(f / FPS, 13.55, 13.95)), 300, 400); fr = np.arange(300, 341); curves(b.data, 'color', fr, [(.46, .76, 1.) if f < 336 else (1., .36, .075) for f in fr]); anim(b, lambda f, a=a: Matrix.Translation(pol(a, .86, -.42) if f < 336 else pol(a, .88, .95)), 300, 341)
    for a in (-60, 0, -120): b = area(pol(a, 1.14, .80), c + V((cos(rad(a)) * 3.4, sin(rad(a)) * 3.4, 0)), .34, .55, 0, (1., .42, .10), 'LkPool'); glow(b, lambda f: 46 * lit(f / FPS), 300, 400)
    shaftlight(); light_up(('lk_pane', 'lk_panew', 'lk_heart', 'lk_frost', 'lk_icewall', 'lk_iceclear', 'lk_icicle', 'lk_cut', 'lk_core'), lambda t: .62 * ease(t, 12.7, 13.1) + .38 * ease(t, 13.3, 15.6))
def shaftlight():
    fr = np.arange(290, 361); up = lambda f: ease(f / FPS, 12.7, 13.1); wm = lambda f: ease(f / FPS, 13.6, 14.3)
    curves(D.materials['lk_well'].node_tree, 'nodes["Warm"].outputs[0].default_value', fr, [wm(f) for f in fr]); curves(D.materials['lk_well'].node_tree, 'nodes["Lit"].outputs[0].default_value', fr, [.12 + .88 * up(f) for f in fr]); curves(D.materials['lk_seam'].node_tree, 'nodes["Lit"].outputs[0].default_value', np.arange(270, 361), [ease(f / FPS, 11.7, 12.95) * (1 - .85 * ease(f / FPS, 13.6, 14.3)) for f in range(270, 361)]); curves(D.materials['lk_deep'].node_tree, 'nodes["Lit"].outputs[0].default_value', fr, [up(f) * (1 - ease(f / FPS, 13.9, 14.6)) + .002 for f in fr])
def build():
    import time; R0[0] = put('LakeRoot', None, loc(*C)); materials(); t = time.time()
    for fn in (lake_ice, lake_gears, shore, iris, flake, palace, skaters, lights): fn(); print(f'TIME lake {fn.__name__} {time.time() - t:.1f}'); t = time.time()
    n = sum(sum(len(p.vertices) - 2 for p in m.polygons) for m in D.meshes if m.users); print(f'INFO lake unique triangles {n}, root children {len(R0[0].children_recursive)}')
