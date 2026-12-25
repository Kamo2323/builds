"""Santa's Workshop. A flat inlaid tray opens like a jewellery box: five wall panels swing up one after another, each pulls its upper storey and its roof behind it, the machine room rises as a lift, turrets telescope, shutters fly open and the windows light.
Everything is built in coordinates around L.SHOP (root). Wall panels are drawn lying down: x right, y up the wall, z out of the front."""
from core import *
from core import look as aim
import look, mats
from mats import S
HG, HU, TH, HD = 1.75, .80, .15, 1.225          # height of ground floor and upper floor, thickness of the walls, half depth of the roof
PITCH = rad(46); RL = HD / cos(PITCH); YH, ZH = -1.6, .28; ZE = ZH + HG + HU; YB = YH + TH      # roof slope, hinge line of the walls, height of the eaves
BAYS = [(-6.5, -4.1), (-4.1, -1.7), (-1.7, 1.7), (1.7, 4.1), (4.1, 6.5)]; T0 = [19.2 + .15 * i for i in (0, 1, 2, 3, 4)]
MH, MP = 1.64, atan2(1.64, 1.7)                 # height of the middle gable and pitch of its roof
A0, A1 = 456, 540                               # frames in which things unfold
ROOMLIT = [509, 512, 515, 518, 521]; sec = lambda f: f / FPS
BEAT = .611; beat = lambda f, ph=0.: (sec(f) - 19.2) / BEAT + ph      # one workshop beat of the music. A blow lands whenever this is a whole number
REMAP = dict(gold='shop_gold', goldsatin='shop_goldsatin', walnut='shop_walnut', ruby_w='shop_ruby_w', ruby_s='shop_ruby_s', emerald_w='shop_emerald_w', emerald_s='shop_emerald_s', navy_s='shop_navy_s', ivory='shop_ivory')
class Geo(Geo):
    def add(s, g, mat, M=None, flat=False): return super().add(g, REMAP.get(mat, mat), M, flat)
def one(g, mat, name='o', M=None, parent=None, angle=38): return Geo().add(g, mat).make(name, M, parent, angle)
def basis(X, Y, Z, p): m = Matrix((X, Y, Z)).transposed().to_4x4(); m.translation = V(p); return m
def flash(f, f0):
    x = f - f0
    return 0. if x < 0 else ease(x, 0, 2.5) * (1 + 1.3 * exp(-max(x - 2, 0) / 4.5))
# ------------------------------------------------------------------ materials
def materials():
    def time(t): n = t.n('Value'); n.name = 'Time'; return S(t.nt, n.outputs[0])
    def lit(t, soft=3.):      # frame at which this object lights = its pass index
        x = time(t) - S(t.nt, t.n('ObjectInfo').outputs['Object Index']); on = x.step(0., soft); return on * (1 + 1.3 * (((x - 2)._m('MAXIMUM', 0.)) * -.22)._m('EXPONENT'))
    def glassm(t, clear=True):
        g = S(t.nt, t.n('TexCoord').outputs['Generated']); x, y, z = t.xyz(g); p = t.pos(); e = (x._m('MINIMUM', 1 - x))._m('MINIMUM', y._m('MINIMUM', 1 - y)); n = t.noise(p, 9., 5, .7); fr = (1 - (e + (n - .5) * .22).step(.0, .075)) * (.35 + .65 * t.noise(p, 45., 3, .7).step(.35, .7))
        a = t.n('BsdfTransparent'); t.put(a, Color=(.97, .985, 1.)); b = t.n('BsdfGlossy'); t.put(b, Color=(1, 1, 1), Roughness=.03, Normal=t.bump(t.noise(p, 2.2, 2), .02, .35)); c = t.n('BsdfPrincipled'); t.put(c, Base_Color=(.80, .92, 1.), Roughness=.45, Emission_Color=(.5, .75, 1.), Emission_Strength=.05)
        if clear:
            ez = t.xyz(S(t.nt, t.n('TexCoord').outputs['Reflection']))[2]; b = t.n('Emission'); t.put(b, Color=t.mix(ez.step(-.42, .10), (.30, .115, .035), (.030, .070, .170)), Strength=(t.noise(p, 1.3, 2).step(.25, .8) * .7 + .5))
        m = t.n('MixShader'); t.links.new((t.facing(.25) * .5 + .035).k, m.inputs[0]); t.links.new(a.outputs[0], m.inputs[1]); t.links.new(b.outputs[0], m.inputs[2]); m2 = t.n('MixShader'); t.links.new((fr * .6).k, m2.inputs[0]); t.links.new(m.outputs[0], m2.inputs[1]); t.links.new(c.outputs[0], m2.inputs[2])
        s = t.n('MixShader'); t.links.new(t.n('LightPath').outputs['Is Shadow Ray'], s.inputs[0]); t.links.new(m2.outputs[0], s.inputs[1]); t.links.new(a.outputs[0], s.inputs[2]); return s
    def lampglass(t):      # lantern glass: real reflections, and a warm bloom where frost and soot catch the light of the flame
        g = glassm(t, False); p = t.pos(); n = t.noise(p, 34., 4, .65); e = t.n('Emission'); t.put(e, Color=t.mix(t.facing(.35), (1., .50, .16), (1., .34, .07)), Strength=lit(t) * (.55 + n.step(.35, .75) * .75)); a = t.n('AddShader'); t.links.new(g.outputs[0], a.inputs[0]); t.links.new(e.outputs[0], a.inputs[1]); m = t.n('MixShader'); t.links.new(t.n('LightPath').outputs['Is Shadow Ray'], m.inputs[0]); t.links.new(a.outputs[0], m.inputs[1]); t.links.new(g.outputs[0], m.inputs[2]); return m
    def icem(t):
        p = t.pos(); n = t.noise(p, 26., 4, .6); rp = t.noise(t.scale(p, (1, 1, 3.)), 22., 2); fr = n.step(.50, .72) * .55; b = t.n('BsdfPrincipled'); t.put(b, Base_Color=t.mix(fr, (.86, .95, 1.), (.80, .90, 1.)), Transmission_Weight=1 - fr * .8, Roughness=(fr * .5 + .03).clip(), IOR=1.31, Coat_Weight=.6, Coat_Roughness=.04, Normal=t.bump(rp * .8 + n * .3, .012, .7), Emission_Color=(.30, .60, 1.), Emission_Strength=.035)
        a = t.n('BsdfTransparent'); t.put(a, Color=(.86, .94, 1.)); m = t.n('MixShader'); t.links.new(t.n('LightPath').outputs['Is Shadow Ray'], m.inputs[0]); t.links.new(b.outputs[0], m.inputs[1]); t.links.new(a.outputs[0], m.inputs[2]); return m
    def card(t):      # wall of a small lit room behind an upper window
        x, y, z = t.xyz(S(t.nt, t.n('TexCoord').outputs['Generated'])); r = t.rnd(); d = ((x - .5) * (x - .5) * 2.2 + (y - .62) * (y - .62))._m('SQRT'); g = 1 - d.step(.05, .85); n = t.noise(t.P(), 9., 3); wall = ((x * 9).frac() - .5).abs().step(.40, .5) * .25
        c = t.mix(g, (.88, .11, .015), (1., .40, .08)); return pbr_e(t, c, lit(t) * (g * g * 2.3 + .28) * (1 - wall) * (.75 + n * .5) * (.8 + r * .45))
    def pbr_e(t, c, e): return mats.pbr(t, Base_Color=(.12, .05, .02), Roughness=.6, Emission_Color=c, Emission_Strength=e)
    def lamp(t): f = t.facing(.4); return pbr_e(t, t.mix(f, (1., .70, .32), (1., .40, .09)), lit(t) * (16. - f * 9.) + .02)
    def fairy(t): r = t.rnd(); x, y, z = t.xyz(t.pos()); tw = ((x * 37 + y * 53 + z * 41).sin() * 3 + time(t) * .21).sin() * .3 + .8; return pbr_e(t, (1., .60, .22), lit(t, 8.) * tw * 15.)
    def fir(t): p = t.P(); n = t.noise(p, 12, 3); return mats.pbr(t, Base_Color=t.mix(n.step(.3, .7), (.006, .05, .018), (.03, .16, .05)), Roughness=.5, Coat_Weight=.3, Coat_Roughness=.2)
    def cobble(t):
        p = t.pos(); r = t.noise(p, 1.7, 1); n = t.noise(p, 22, 5, .7); nz = t.xyz(S(t.nt, t.n('NewGeometry').outputs['Normal']))[2]; sn = (nz * .8 + n * .9 - .55 + (t.noise(p, 2.1, 3) - .5) * 1.1).step(.62, .80); c = t.mix(r.step(.35, .65), (.055, .06, .075), (.13, .10, .085)); return mats.pbr(t, Base_Color=t.mix(sn, t.mix(n.step(.3, .7), c, (.03, .03, .04)), (.85, .91, 1.)), Roughness=.42, Coat_Weight=.35, Coat_Roughness=.18, Normal=t.bump(n, .02, .7))
    def birch(t): p = t.P(); n = t.noise(t.scale(p, (22, 22, 3)), 1., 4, .6); return mats.pbr(t, Base_Color=t.mix(n.step(.3, .7), (.50, .26, .10), (.68, .40, .17)), Roughness=.38, Coat_Weight=.5, Coat_Roughness=.12, Normal=t.bump(n, .003, .6))
    def flame(t):      # candle flame: blue at the foot, dark round the wick, white gold body, orange tip, soft edge
        z = t.xyz(S(t.nt, t.n('TexCoord').outputs['Generated']))[2]; fc = t.facing(.5); c = t.mix(z.step(.10, .30), (.05, .16, 1.), t.mix(z.step(.45, 1.), (1., .60, .20), (1., .26, .035))); st = (.5 + z.step(.12, .42) * 10.5) * (1 - z.step(.62, 1.) * .62) * (1 - (z.step(.08, .16) * (1 - z.step(.2, .36))) * .4)
        e = t.n('Emission'); t.put(e, Color=c, Strength=lit(t, 5.) * st); a = t.n('BsdfTransparent'); m = t.n('MixShader'); t.links.new((lit(t, 5.).clip() * (1 - fc.step(.35, .97) * .92) * (.35 + z.step(.0, .35) * .65)).k, m.inputs[0]); t.links.new(a.outputs[0], m.inputs[1]); t.links.new(e.outputs[0], m.inputs[2]); return m
    def wire(t): x = time(t); r = t.rnd(); return pbr_e(t, (1., .46, .13), lit(t) * (26. + (x * .9 + r * 40).sin() * 1.5) + .02)
    def waxm(t): z = t.xyz(S(t.nt, t.n('TexCoord').outputs['Generated']))[2]; return mats.pbr(t, Base_Color=(.86, .74, .52), Roughness=.42, Coat_Weight=.3, Emission_Color=(1., .40, .10), Emission_Strength=lit(t) * z.step(.25, 1.) * 1.3)
    def shade(t): x, y, z = t.xyz(S(t.nt, t.n('TexCoord').outputs['Object'])); fc = t.facing(.4); n = t.noise(t.P(), 60, 2); return pbr_e(t, S(t.nt, t.n('ObjectInfo').outputs['Color']), lit(t) * (2.3 - fc * 1.5) * (.85 + n * .3))
    def mul(t, a, b): n = t.n('VectorMath', operation='MULTIPLY'); t.links.new(a.k, n.inputs[0]); t.links.new(b.k, n.inputs[1]); return S(t.nt, n.outputs[0])
    def room(c1, c2, pat='', thin=0., rough=.55):
        """Surfaces of the small rooms upstairs. The object's origin is the lamp of the room: brightness falls off from there and turns with the angle of the surface. The object colour is the colour of the lamp."""
        def f(t):
            p = t.obj(); x, y, z = t.xyz(p); dt = t.n('VectorMath', operation='DOT_PRODUCT'); t.links.new(p.k, dt.inputs[0]); t.links.new(t.n('TexCoord').outputs['Normal'], dt.inputs[1]); d2 = x * x + y * y + z * z + 1e-4; nd = S(t.nt, dt.outputs['Value']) / d2._m('SQRT') * -1; nd = nd._m('MAXIMUM', 0.) + (nd * -1)._m('MAXIMUM', 0.) * thin; n = t.noise(t.scale(p, (1, 1, 1)), 14, 4)
            if pat == 'stripe': q = ((x + z) * 15).frac(); k = q.step(.46, .54) * (1 - q.step(.90, .98)); c = t.mix(k, c1, c2)
            elif pat == 'leaf': u = (x + z) * 13; w = y * 13; r_ = (w.floor() * .5 + u).frac() - .5; h = w.frac() - .5; k = 1 - (r_ * r_ * 2.2 + h * h * .9)._m('SQRT').step(.22, .32); c = t.mix(k, c1, c2)
            elif pat == 'wood': q = ((x + z) * 11).frac(); k = q.step(0., .07) * (1 - q.step(.93, 1.)); g = t.noise(t.scale(p, (60, 5, 60)), 1., 3); c = t.mix(k, tuple(v * .12 for v in c2), t.mix(g.step(.3, .7), c2, c1))
            else: c = t.mix(n.step(.3, .7), c1, c2)
            if mats.AO: c = t.mix(t.ao(.07).step(.1, .95), tuple(v * .10 for v in c2), c)
            tm = time(t); r = t.rnd(); fl = 1 + (tm * .83 + r * 50).sin() * (tm * .31 + r * 23).sin() * .09; e = lit(t) * (nd * .92 + .07) / (d2 * 21 + .13) * fl * (.7 + n * .5) * 3.0
            return mats.pbr(t, Base_Color=c, Roughness=rough, Emission_Color=mul(t, c, S(t.nt, t.n('ObjectInfo').outputs['Color'])), Emission_Strength=e)
        return f
    def boards(t):      # back wall of the machine room: old boards, soot at the ceiling and behind the benches, light dust
        p = t.obj(); x, y, z = t.xyz(p); q = (x + y) * 7.4; i = q.floor(); r = t.noise(t.vec(i * 3.7, 1.3, 7.), 1.7, 0); fr = q.frac(); gap = fr.step(0., .05) * (1 - fr.step(.95, 1.)); g = t.noise(t.scale(p, (55, 40, 3.2)), 1., 4, .65); st = t.noise(p, 2.3, 4, .6); c = t.mix(g.step(.25, .75) * .7 + r * .3, (.24, .11, .042), (.62, .35, .15)); c = t.mix(st.step(.35, .75) * .5, c, (.09, .045, .02)); c = t.mix(z.step(1.35, 1.75) * .6, c, (.05, .03, .02))
        if mats.AO: c = t.mix(t.ao(.10).step(.1, .95), (.02, .010, .005), c)
        c = t.mix(gap, (.012, .006, .003), c); return mats.pbr(t, Base_Color=c, Roughness=(.45 + g * .25), Coat_Weight=.15, Coat_Roughness=.3, Normal=t.bump(g * .4 + gap * 1.2, .012, .8))
    def hotbulb(t): f = t.facing(.45); cam = S(t.nt, t.n('LightPath').outputs['Is Camera Ray']); return pbr_e(t, t.mix(f * cam, (1., .60, .24), (1., .36, .08)), lit(t) * (cam * (11. - f * 7.) + (1 - cam) * 4200.) + .0)
    def dust(t, k=1.):      # fine dust and frost that lies only on what looks up
        nz_ = t.xyz(S(t.nt, t.n('NewGeometry').outputs['Normal']))[2]; n = t.noise(t.pos(), 31., 4, .7); return nz_.step(.45, .95) * n.step(.38, .66) * k
    def edge(t, d=.013): n = t.n('AmbientOcclusion', samples=3, only_local=True, inside=True); n.inputs['Distance'].default_value = d; return 1 - S(t.nt, n.outputs['AO']).step(.45, .92)
    def metal2(col, col2, rough):
        def f(t):
            p = t.P(); r, h = mats.wear(t, p, rough, 1.1); a = t.noise(t.scale(p, (4., 170., 170.)), 1., 2, .6); b = t.noise(t.scale(p, (170., 4., 120.)), 1., 2, .6); k = t.noise(p, 3.1, 1).step(.44, .56); br = a * (1 - k) + b * k; tn = t.noise(p, 5.5, 4, .6); c = t.mix(tn.step(.3, .72), col, col2); c = t.mix(br.step(.62, .82) * .10, c, tuple(q * .55 for q in col2))
            if mats.AO: q = t.ao(.050); c = t.mix(q.step(.12, .72), (.07, .026, .006), c); r = r + (1 - q.step(.1, .7)) * .30
            u = dust(t, .26); return mats.pbr(t, Base_Color=t.mix(u, c, (.62, .60, .60)), Metallic=1 - u * .9, Roughness=(r * .82 + br * .05 + u * .5).clip(), Anisotropic=.4, Normal=t.bump(h + br * .30, .0014, .7))
        return f
    def enam(col, deep, kind, k):
        def f(t):
            p = t.P(); r, h = mats.wear(t, p, .03, 1.2); e = mats.pattern(t, kind, k); n = t.noise(p, 3.4, 3); c = t.mix(e * .60 + n.step(.3, .75) * .40, deep, col); w = edge(t) * t.noise(p, 17., 4, .7).step(.34, .58)
            if mats.AO: c = t.mix(t.ao(.055).step(.12, .85), tuple(q * .10 for q in deep), c)
            u = dust(t, .20); c = t.mix(u, t.mix(w, c, (1., .60, .22)), (.55, .55, .58)); return mats.pbr(t, Base_Color=c, Metallic=.92 - u * .8, Roughness=(.27 - w * .06 + u * .4).clip(), Normal=t.bump(e, .0052 / k, .9), Coat_Weight=1 - w * .9, Coat_IOR=1.55, Coat_Roughness=(r * .8 + u * .4).clip(), Coat_Normal=t.bump(h, .0014, .5))
        return f
    def wood2(t):
        p = t.P(); c = t.tex('black_walnut_veneer_01_diff.jpg', p, .55, True); r = t.tex('black_walnut_veneer_01_rough.jpg', p, .55); g = t.noise(t.scale(p, (70., 5., 70.)), 1., 4, .65); c = t.mix(.60, c, t.mix(g.step(.3, .7), (.085, .026, .008), (.34, .125, .040))); w = edge(t, .016) * t.noise(p, 13., 4, .7).step(.40, .60)
        if mats.AO: c = t.mix(t.ao(.06).step(.15, .9), (.010, .004, .002), c)
        u = dust(t, .45); return mats.pbr(t, Base_Color=t.mix(u, t.mix(w, c, (.42, .20, .08)), (.50, .50, .53)), Roughness=(r * .45 + .10 + w * .15 + u * .5).clip(), Coat_Weight=.30 - u * .3, Coat_Roughness=.24, Normal=t.bump(r * .5 + g * .6, .0045, .6))
    def ivory2(t):
        p = t.P(); r, h = mats.wear(t, p, .16, 1.2); n = t.noise(p, 4., 4, .6); cr = 1 - t.voro(p, 26., 'DISTANCE_TO_EDGE').step(0., .018); c = t.mix(n.step(.3, .7), (.80, .69, .50), (.62, .49, .31)); c = t.mix(cr * .5 * n.step(.45, .6), c, (.20, .11, .05))
        if mats.AO: c = t.mix(t.ao(.05).step(.15, .9), (.10, .05, .02), c)
        u = dust(t, .35); return mats.pbr(t, Base_Color=t.mix(u, c, (.8, .82, .86)), Roughness=(r + .12).clip(), Coat_Weight=.7, Coat_Roughness=.10, Subsurface_Weight=.0, Normal=t.bump(h * .5 - cr * .4, .0016, .6))
    RU, EM, NA = ((.76, .012, .018), (.20, .0, .007)), ((.012, .44, .14), (.0, .085, .032)), ((.018, .08, .34), (.004, .013, .075))
    def bark(t):      # split birch and fir: ridges along the log, frost in the furrows
        p = t.P(); n = t.noise(t.scale(p, (34., 5., 34.)), 1., 5, .7); m = t.noise(p, 9., 3); h = n * .8 + m * .3; c = t.mix(n.step(.35, .65), (.035, .018, .010), (.20, .115, .065)); c = t.mix(m.step(.55, .72) * .5, c, (.26, .22, .17))
        if mats.AO: c = t.mix(t.ao(.05).step(.1, .9), (.012, .007, .004), c)
        u = dust(t, .6); return mats.pbr(t, Base_Color=t.mix(u, c, (.72, .78, .88)), Roughness=.78, Normal=t.bump(h, .020, .9))
    def grain(t):      # sawn end of a log with rings and drying cracks
        p = t.obj(); x, y, z = t.xyz(p); w = t.noise(t.P(), 20., 3); r = (x * x + z * z)._m('SQRT') + (w - .5) * .010; a = z._m('ARCTAN2', x); rg = (r * 560.).sin() * .5 + .5; ck = (1 - ((a * 2.5 + w * 3.).sin()).abs().step(.0, .05)) * r.step(.006, .02); c = t.mix(rg * .55 + w * .3, (.66, .40, .19), (.36, .18, .075)); c = t.mix(ck, t.mix(r.step(.036, .041), c, (.05, .025, .012)), (.06, .03, .015)); return mats.pbr(t, Base_Color=c, Roughness=.65, Normal=t.bump(rg * .3 - ck, .004, .7))
    def foil(t):      # gold wrapping paper: creases and soft shine
        p = t.P(); v = t.voro(p, 16., 'DISTANCE_TO_EDGE'); n = t.noise(p, 11., 3); c = t.mix(n.step(.3, .7), (.95, .60, .20), (.80, .42, .11))
        if mats.AO: c = t.mix(t.ao(.04).step(.15, .85), (.08, .03, .008), c)
        return mats.pbr(t, Base_Color=c, Metallic=.95, Roughness=(n * .22 + .16), Normal=t.bump(n * .9 + v * .35, .012, .6))
    for n, f in (('shop_bark', bark), ('shop_grain', grain), ('shop_foil', foil), ('shop_ruby', enam(*RU, 'r', 1.6)), ('shop_emerald', enam(*EM, 'r', 1.6)), ('shop_post', enam((.010, .10, .045), (.002, .022, .012), 'n', 1.)), ('shop_gold', metal2((1., .68, .27), (.95, .55, .18), .10)), ('shop_goldsatin', metal2((1., .64, .26), (.82, .42, .13), .33)), ('shop_walnut', wood2), ('shop_ivory', ivory2), ('shop_ruby_w', enam(*RU, 's', 1.5)), ('shop_ruby_s', enam(*RU, 's', 1.35)), ('shop_emerald_w', enam(*EM, 's', 1.5)), ('shop_emerald_s', enam(*EM, 's', 1.35)), ('shop_navy_s', enam(*NA, 's', 1.35))): mats.new(n, f, True)
    def hot2(t): return pbr_e(t, (1., .42, .12), lit(t) * 26.)
    def stain(t):      # leaded fan over the door
        x, y, z = t.xyz(S(t.nt, t.n('TexCoord').outputs['Generated'])); a = (y + .05)._m('ARCTAN2', (x - .5) * 1.0) * (8 / pi); k = (a.floor() * .5).frac() * 2; n = t.noise(t.P(), 26, 3); r2 = (x - .5) * (x - .5) * 2.4 + y * y; c = t.mix(k, (1., .30, .03), (.75, .012, .02)); return mats.pbr(t, Base_Color=(.05, .02, .01), Roughness=.08, Coat_Weight=1., Normal=t.bump(n, .02, .5), Emission_Color=c, Emission_Strength=lit(t) * (1.25 - r2.step(.0, 1.1) * .95) * (.55 + n * .9))
    for nm, c1, c2, pat, th in (('cream', (.86, .68, .44), (.70, .50, .28), 'stripe', 0.), ('green', (.30, .30, .15), (.52, .44, .22), 'leaf', 0.), ('red', (.50, .20, .11), (.72, .42, .22), 'leaf', 0.), ('blue', (.24, .29, .36), (.52, .48, .42), 'stripe', 0.), ('wood', (.46, .22, .085), (.24, .10, .035), 'wood', 0.), ('white', (.92, .86, .74), (.78, .68, .52), '', 0.), ('r', (.80, .05, .04), (.55, .02, .02), '', 0.), ('g', (.05, .36, .12), (.02, .20, .06), '', 0.), ('b', (.06, .14, .50), (.03, .07, .28), '', 0.), ('gold', (.95, .58, .18), (.70, .36, .08), '', 0.), ('curtr', (.62, .04, .035), (.40, .015, .015), '', .30), ('curtg', (.05, .30, .11), (.02, .17, .06), '', .30), ('curtw', (.88, .74, .52), (.74, .56, .34), '', .42)):
        mats.new('room_' + nm, room(c1, c2, pat, th)); D.materials['room_' + nm].cycles.emission_sampling = 'NONE'
    for n, f, h in (('shop_flame', flame, True), ('shop_wire', wire, True), ('shop_wax', waxm, True), ('shop_shade', shade, True), ('shop_boards', boards, True), ('shop_hot', hotbulb, True), ('shop_stain', stain, True), ('shop_hot2', hot2, True)): mats.new(n, f, h)
    for n, f, h in (('shop_glass', glassm, False), ('shop_lampglass', lampglass, False), ('shop_ice', icem, True), ('shop_card', card, True), ('shop_lamp', lamp, True), ('shop_fairy', fairy, True), ('shop_fir', fir, True), ('shop_cobble', cobble, True), ('shop_birch', birch, True)): mats.new(n, f, h)
    for m in D.materials:
        if m.name.startswith(('shop_', 'room_')):
            for q in m.node_tree.nodes:
                if q.name.startswith('Time'): curves(m.node_tree, f'nodes["{q.name}"].outputs[0].default_value', np.array([0, NF]), [0, NF])
    for n in ('shop_fairy', 'shop_ice', 'shop_glass', 'shop_lampglass'): D.materials[n].cycles.emission_sampling = 'NONE'
# ------------------------------------------------------------------ small shapes
def arch(w, hs, kind='round', e=0., cx=0., cy=0., n=16):
    """Outline of an arched opening: width w, straight sides up to hs, grown by e."""
    a = w / 2 + e
    if kind == 'point': q = [(-a + 2 * a * cos(t), hs + 2 * a * sin(t) * .92) for t in np.linspace(0, pi / 3, n // 2 + 1)]; top = q + [(-x, y) for x, y in q[-2::-1]]
    elif kind == 'seg': top = [(a * cos(t), hs + (w * .20 + e) * sin(t)) for t in np.linspace(0, pi, n + 1)]
    elif kind == 'flat': top = [(a, hs + e), (-a, hs + e)]
    else: top = [(a * cos(t), hs + a * sin(t)) for t in np.linspace(0, pi, n + 1)]
    return [(x + cx, y + cy) for x, y in [(-a, -e), (a, -e)] + top]
def rect(x0, y0, x1, y1): return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
def bar(p, q, t=.02, d=.03, z=0.):
    p, q = np.array(p, float), np.array(q, float); l = np.linalg.norm(q - p); m = (p + q) / 2; return move(box(l, t, d, min(t, d) * .3), loc(m[0], m[1], z) @ rz(atan2(q[1] - p[1], q[0] - p[0])))
def inside(P, x, y):
    c = False
    for (a, b), (d, e) in zip(P, P[1:] + P[:1]):
        if (b > y) != (e > y) and x < (d - a) * (y - b) / (e - b) + a: c = not c
    return c
def clipbars(P, segs, t=.018, d=.03):
    out = []
    for p, q in segs:
        p, q = np.array(p, float), np.array(q, float); run = None
        for k in range(61):
            x = p + (q - p) * k / 60; ok = inside(P, *x)
            if ok and run is None: run = x
            if (not ok or k == 60) and run is not None:
                if np.linalg.norm(x - run) > .05: out.append(bar(run, x, t, d))
                run = None
    return out
def mullions(w, hs, kind, style):
    """The bars of a window, a different design for every style."""
    P = arch(w, hs, kind); a = w / 2; H = max(y for x, y in P); s = style % 6; out = []
    if s == 0: seg = [((0, 0), (0, hs)), ((-a, hs), (a, hs)), ((-a, hs * .5), (a, hs * .5))] + [((0, hs), (a * 1.2 * cos(t), hs + a * 1.2 * sin(t))) for t in (pi / 4, pi / 2, 3 * pi / 4)]; out.append(tube(ring_pts(a * .42, 16, 0, 0, pi) and [(x, y + hs, 0) for x, y, z in ring_pts(a * .42, 16, 0, 0, pi)], .010, 6))
    elif s == 1: k = .19; seg = [((x, 0), (x + H / 1.25, H)) for x in np.arange(-a - H, a, k)] + [((x, 0), (x - H / 1.25, H)) for x in np.arange(-a, a + H, k)]
    elif s == 2: seg = [((-a * .36, 0), (-a * .36, H)), ((a * .36, 0), (a * .36, H)), ((-a, hs * .72), (a, hs * .72)), ((-a, hs * .30), (a, hs * .30))]
    elif s == 3: seg = [((0, 0), (0, hs * .92)), ((-a, hs * .34), (a, hs * .34)), ((-a, hs * .67), (a, hs * .67))]; out += [move(plate([star(5, a * .46, a * .2)], .02, .004), loc(0, hs + a * .32, -.01))]
    elif s == 4: seg = [((0, 0), (0, H)), ((-a, hs * .62), (a, hs * .62))]; out += [tube([(x, y + hs * .62 + a * .5, 0) for x, y, z in ring_pts(a * .34, 20)], .011, 6, True)]
    else: seg = [((x, 0), (x, H)) for x in (-a * .5, 0, a * .5)] + [((-a, y), (a, y)) for y in (hs * .25, hs * .5, hs * .75, hs)]
    return out + clipbars(P, seg, .020 if s != 1 else .013)
def star(n, r, q, a0=pi / 2): return [((r if k % 2 == 0 else q) * cos(a0 + pi * k / n), (r if k % 2 == 0 else q) * sin(a0 + pi * k / n)) for k in range(2 * n)]
def snowbar(l, d, h, seed=0, n=None):
    """Lump of snow on a ledge: length l along x, depth d along y from the wall outward (centre 0), up z. Its front (-y) hangs over the edge in soft tongues, its ends are round."""
    n = n or max(int(l / .032), 8); m = 12; U = np.linspace(0, 1, n + 1); U = .5 - .5 * np.sign(.5 - U) * np.abs(1 - 2 * U) ** .8; X, V_ = np.meshgrid(U, np.linspace(0, 1, m + 1)); x = (X - .5) * l; e = np.minimum(X, 1 - X) * l; R = min(.13, l * .3); q = np.clip(e / R, 0, 1); end = np.sqrt(np.clip(1 - (1 - q) ** 2, 0, 1)); a = pi * (1 - V_[::-1]); c = np.cos(a); sn = np.clip(np.sin(a), 0, 1)
    k = nz(x * 1.7 + seed * 7.7, x * 0 + seed * 3.3); k2 = nz(x * 5.3 + seed, c * d * 5, seed + 2.); k3 = nz(x * 15, c * d * 14, seed + 5.); th = h * (1 + .50 * k + .22 * k2 + .07 * k3) * end ** .85; w = d / 2 * (1 + .14 * nz(x * 4.1 + seed, x * 0 + 3.)) * (.45 + .55 * end); f_ = np.clip((-c - .55) / .45, 0, 1); f_ = f_ * f_ * (3 - 2 * f_)
    y = w * np.sign(c) * np.abs(c) ** .86 - f_ * end * (.012 + .05 * d); z = th * sn ** .72 - f_ * end * h * (.22 + .42 * np.clip(nz(x * 6.1 + seed * 3, x * 0, 4.) + .15, 0, 1)) * (d < .5); v = np.stack([x, y, z], -1).reshape(-1, 3); w_ = n + 1; return v, [[j * w_ + i, j * w_ + i + 1, (j + 1) * w_ + i + 1, (j + 1) * w_ + i] for j in range(m) for i in range(n)]
LEDGE = rx(rad(-90))      # snow on a ledge of a wall panel
def nz(x, y, s=0.):
    """Smooth noise for arrays, about -1 to 1."""
    out = 0.
    for k, a in ((1., .68), (2.13, .32)):
        u, v = np.asarray(x, float) * k + s * 17.13 + 500.3, np.asarray(y, float) * k + s * 9.71 + 500.7; u, v = u * .8 - v * .6 + 700, u * .6 + v * .8; i, j = np.floor(u), np.floor(v); u, v = u - i, v - j; u = u * u * (3 - 2 * u); v = v * v * (3 - 2 * v); h = lambda a_, b_: np.mod(np.abs(np.sin(a_ * 127.1 + b_ * 311.7) * 43758.5453), 1.)
        out = out + a * (((h(i, j) * (1 - u) + h(i + 1, j) * u) * (1 - v) + (h(i, j + 1) * (1 - u) + h(i + 1, j + 1) * u) * v) * 2 - 1)
    return out * 1.35
def smax(a, b, k=.12): return .5 * (a + b + np.sqrt((a - b) ** 2 + k * k))
def snowfield(w, l, field, height, step=.022, r=.10, lip=.05, y0=0., band=None, skirt=True):
    """Thick snow on a slope with a soft round edge. field(X, Y) = distance to the edge (inside positive), height(X, Y) = thickness. Border points are pulled onto the edge, so the outline is smooth, and on the downhill side the edge bulges out over the tiles. band = keep only a strip of that width along the edge."""
    nx, ny = int(ceil(w / step)), int(ceil((l - y0) / step)); xs = np.linspace(-w / 2, w / 2, nx + 1); ys = np.linspace(y0, l, ny + 1); X, Y = np.meshgrid(xs, ys); F = field(X, Y); gy, gx = np.gradient(F, ys, xs); gn = np.hypot(gx, gy) + 1e-6; F = F / np.clip(gn, .6, 4.); gx, gy = gx / gn, gy / gn
    t = np.clip(F / r, 0, 1); dn = np.clip(gy, 0, 1); Z = height(X, Y) * np.sin(t * pi / 2) ** (.95 - .33 * dn) * (.55 + .45 * np.maximum(dn, t)); mv = lip * (.2 + .8 * dn) * np.clip(t / .12, 0, 1) * (1 - t) ** 1.5 + np.where(F <= 0, np.clip(F, -1.7 * step, 0) - .012, 0)
    Px = np.clip(X - gx * mv, -w / 2, w / 2); Px[:, 0] = -w / 2; Px[:, -1] = w / 2; v = np.stack([Px, Y - gy * mv, np.where(F <= 0, -.004, Z)], -1).reshape(-1, 3); q = nx + 1; m = F > 0; c = m[:-1, :-1] | m[1:, :-1] | m[:-1, 1:] | m[1:, 1:]
    if band: c &= F[:-1, :-1] < band
    J, I = np.nonzero(c); a = J * q + I; f = np.stack([a, a + 1, a + q + 1, a + q], 1).tolist()
    if skirt and not band:
        for i in (0, nx):
            n = len(v); v = np.vstack([v, v.reshape(-1, 3)[[j * q + i for j in range(ny + 1)]] * [1, 1, 0]])
            for j in range(ny):
                if m[j, i] and m[j + 1, i]: e = [j * q + i, (j + 1) * q + i, n + j + 1, n + j]; f.append(e if i == 0 else e[::-1])
    used = np.unique(np.concatenate([np.array(p) for p in f])) if f else np.zeros(0, int); mp = np.zeros(len(v), int); mp[used] = np.arange(len(used)); return v[used], [[int(mp[i]) for i in p] for p in f]
SLID = {0: [(-.62, .27, .66), (.74, .13, .30)], 1: [(-.35, .10, .86), (.62, .24, .50)], 3: [(-.70, .15, .34), (.78, .30, .78)], 4: [(.35, .15, .86), (-.60, .25, .46)]}      # places where the snow has slid off: x, half width, how far up
def roofsnow(i, w, ch):
    """Snow of one roof slope: main sheet, a plug that closes the slot of the chimney when it stands, thin ice along the edges, crumbs on the tiles."""
    xc = (BAYS[i][0] + BAYS[i][1]) / 2; end = {0: -1, 1: 1, 3: -1, 4: 1}[i]; LL = RL + .085
    def base(X, Y): x = X + xc; d = np.minimum(Y - (.125 + .05 * nz(x * 2.1, 0 * x, 3) + .022 * nz(x * 6.3, 0 * x, 5)), (LL - Y) * 1.0); return np.minimum(d, w / 2 - X * end - (.035 if i in (1, 3) else -.03))
    def main(X, Y):
        x = X + xc; d = base(X, Y)
        for k, (cx, hw, top) in enumerate(SLID[i]): d = np.minimum(d, smax(np.abs(X - cx - .06 * nz(Y * 2.6, Y * 0, i * 3 + k)) - hw * (1.12 - .42 * np.clip(Y / top, 0, 1) ** 1.6 + .24 * nz(Y * 4.6, X * .5, i * 5 + k)), Y - top - .07 * nz(x * 3.6, Y * 0, 9 + k), .16))
        if ch is not None: d = np.minimum(d, smax(np.abs(X - ch) - .222 - .014 * nz(Y * 5, 0 * Y, i), .72 + .05 * nz(x * 5, 0 * x, i) - Y, .06))
        return d
    def plug(X, Y): return np.minimum(np.minimum(-smax(np.abs(X - ch) - .335 - .02 * nz(Y * 6, 0 * Y, 3), 1.25 + .03 * nz(X * 7, 0 * X, 4) - Y, .05), smax(np.abs(X - ch) - .160, Y - 1.385, .02) - .008), base(X, Y))
    def high(X, Y):
        x = X + xc; h = .135 * (1 + .30 * nz(x * 1.25, Y * 1.0, 2) + .15 * nz(x * 3.2, Y * 2.4, 4) + .035 * nz(x * 10, Y * 8, 6)) * (1 - .055 * np.cos(TAU * x / .40) * (.75 + .9 * nz(x * .9, Y * 1.4, 8))) * (1 + .34 * np.exp(-((Y - .24) / .17) ** 2)) * (1 - .30 * np.clip((Y - RL + .30) / .30, 0, 1) ** 2) + .010
        if ch is not None: h = h + .05 * np.exp(-((np.abs(X - ch) - .30) / .10) ** 2) * np.exp(-((Y - 1.12) / .34) ** 2) + .085 * np.exp(-((X - ch) / .22) ** 2 - ((Y - 1.46) / .11) ** 2)
        return h
    g = Geo(); g.add(snowfield(w, LL, main, high, .021), 'snow'); g.add(snowfield(w, LL - .12, lambda X, Y: main(X, Y) + .040 + .028 * nz(X * 9, Y * 7, i + 40), lambda X, Y: .013 + .005 * nz(X * 12, Y * 12, 3), .024, .02, 0., .02, .075), 'shop_ice'); R = random.Random(i + 70); n = 0
    while n < 26:      # crumbs that stayed behind on the tiles
        x, y = (R.random() - .5) * (w - .1), R.uniform(.05, 1.5); d = float(main(np.array(x), np.array(y)))
        if -.25 < d < -.02 and (ch is None or y < .68): q = .007 + .026 * R.random() ** 3; v, f = ball(1., 8); v = v * (1 + .3 * np.sin(v @ [5, 3 + n, 7]))[:, None]; g.add((v * [q * 1.2, q, q * .8], f), 'snow', loc(x, y, q * .4) @ rz(R.random() * 6)); n += 1
    return g, (Geo().add(snowfield(w * 1., LL, plug, high, .021, .085, .02, 1.16), 'snow') if ch is not None else None)
def snowsheet(w, l, th, seed, low=.42, holes=()):
    """Thick broken snow on a roof slope: x across, y up the slope, z out."""
    nx, ny = int(w / .034), int(l / .036); X = (np.arange(nx + 1) / nx - .5) * w; Y = np.arange(ny + 1) / ny * l; H = np.zeros((ny + 1, nx + 1))
    for j, y in enumerate(Y):
        for i, x in enumerate(X):
            n = noise.noise(V((x * 1.5 + seed * 5.1, seed, 0))) * .30 + noise.noise(V((x * 4.7, y * 2.2, seed + 3.))) * .16; d = y - (low * l * .5 + n * 1.1); d = min(d, (w / 2 - abs(x)) * 2 + .03)
            for hx, hy, r in holes: d = min(d, hypot(x - hx, (y - hy) * .8) - r)
            H[j, i] = -.012 if d <= 0 else th * min(d / .10, 1) ** .5 * (1 + .30 * noise.noise(V((x * 3.3, y * 3.3, seed))) + .13 * noise.noise(V((x * 12, y * 12, seed)))) * (1 + .5 * exp(-((d - .07) / .06) ** 2))
    v = np.stack([np.tile(X, ny + 1), np.repeat(Y, nx + 1), H.ravel()], 1); q = nx + 1; f = [[j * q + i, j * q + i + 1, (j + 1) * q + i + 1, (j + 1) * q + i] for j in range(ny) for i in range(nx) if max(H[j, i], H[j, i + 1], H[j + 1, i], H[j + 1, i + 1]) > 0]; return v, f
def icicles(l, seed, dens=16):
    """Row of icicles hanging toward -y, along x."""
    R = random.Random(seed); out = []; cl_ = [(R.random() - .5) * l for _ in range(max(int(l * 3), 2))]
    for i in range(int(l * dens)):
        x = cl_[i % len(cl_)] + R.gauss(0, .09) if i % 3 else (R.random() - .5) * l; x = max(-l / 2 + .02, min(l / 2 - .02, x)); h = .035 + .23 * R.random() ** 2.8; r = .0075 + h * .062; z = (R.random() - .5) * .03; lean = R.uniform(-.05, .05); ph = R.random() * 6; U = np.linspace(0, 1, 9); out.append(tube([(x + lean * h * u * u, .012 - (h + .012) * u, z) for u in U], [max(r * (1 - u) ** .85 * (1 + .13 * sin(u * 17 + ph)) + .0007, .0008) for u in U], 8))
    return join(*out)
def shingles(w, l, th=.016, k=.125, y0=0.):
    """Rows of fish-scale tiles in three metals."""
    R = random.Random(3); t = plate([[(-.055, .16), (-.058, .05), (-.045, .015), (-.02, -.002), (0, -.006), (.02, -.002), (.045, .015), (.058, .05), (.055, .16)][::-1]], th, .004, 0); G = {}
    for r in range(int(l / k)):
        n = int(w / k) + 1
        for i in range(n):
            x = (i + .5 * (r % 2) - (n - .5) / 2) * k
            if abs(x) > w / 2 - .03: continue
            G.setdefault(R.choices(['copper', 'teal', 'brassdark', 'ruby'], [5, 2, 3, 1.4])[0], []).append(move(t, loc(x, y0 + r * k, .012) @ rx(rad(-6)) @ rz(R.uniform(-.03, .03))))
    return G
def swag(a, b, sag, seed, r=.045, berries=True):
    """Fir garland between two points of a wall, returns needles, gold balls, ruby balls, lights."""
    R = random.Random(seed); a, b = np.array(a, float), np.array(b, float); l = np.linalg.norm(b - a) + sag; n = int(l / .013); nd = []; gd = []; rb = []; lt = []
    for i in range(n):
        u = i / (n - 1); p = a * (1 - u) + b * u + np.array([0, -4 * sag * u * (1 - u), 0]); d = V((R.gauss(0, 1), R.gauss(0, 1), abs(R.gauss(0, 1)) * .8)).normalized(); s = r * R.uniform(.8, 1.5); nd.append(move(CONE, loc(*p) @ look3(d) @ sc(1, 1, s / .1)));
        d = V((R.gauss(0, 1), R.gauss(0, 1), abs(R.gauss(0, 1)))).normalized(); nd.append(move(CONE, loc(*p) @ look3(d) @ sc(1, 1, s / .1)))
        if berries and i % 9 == 4: (rb if R.random() < .6 else gd).append(move(BALL, loc(*(p + np.array([R.uniform(-.02, .02), R.uniform(-.03, .02), r * .95]))) @ sc(R.uniform(.016, .026))))
        if i % 5 == 2: lt.append(move(DOT, loc(*(p + np.array([R.uniform(-.03, .03), R.uniform(-.03, .03), r * 1.05]))) @ sc(.0095)))
    return nd, gd, rb, lt
def look3(d): return V((0, 0, 1)).rotation_difference(V(d)).to_matrix().to_4x4()
CONE = lathe([(0, 0), (.0085, .02), (.006, .07), (0, .1)], 4); BALL = ball(1., 14); DOT = ball(1., 6)
def column(g, x, h, r=.062, z=.075, m='gold', m2=None):
    """Fluted column on a wall panel, up along y."""
    M = loc(x, 0, z) @ rx(rad(-90)); m2 = m2 or m
    g.add(lathe([(0, 0), (r * 1.7, 0), (r * 1.75, .03), (r * 1.5, .05), (r * 1.55, .08), (r * 1.15, .11), (r * 1.2, .13), (r, .15)], 24), 'gold', M); g.add(lathe([(r * .98, .15), (r * .98, h * .36), (r * 1.12, h * .365), (r * 1.12, h * .39), (r * .92, h * .395), (r * .86, h - .17)], 24), m, M)
    for i in range(9): a = pi * (i + .5) / 9 + pi; g.add(tube([(r * .97 * cos(a), r * .97 * sin(a), h * .41), (r * .87 * cos(a), r * .87 * sin(a), h - .19)], r * .13, 5), m2, M)
    g.add(lathe([(r * .86, h - .17), (r * 1.15, h - .16), (r * .95, h - .13), (r * 1.3, h - .07), (r * 1.7, h - .04), (r * 1.75, h - .005), (0, h)], 24), 'gold', M)
def studs(g, P, r=.018, m='gold', z=0.):
    for p in P: g.add(DOME, m, loc(p[0], p[1], z) @ sc(r))
DOME = lathe([(1, 0), (.95, .35), (.7, .72), (.35, .93), (0, 1)], 14)
def gemstud(g, x, y, z, r, m): g.add(lathe([(1.35, 0), (1.4, .2), (1.2, .45), (1.02, .45), (1., .2)], 18), 'gold', loc(x, y, z) @ sc(r)); g.add(lathe([(1, .2), (.98, .4), (.6, .8), (0, .86)], 8), m, loc(x, y, z) @ sc(r), True)
def moulding(g, P, Q, h, m='gold', z=0.): g.add(plate([P, Q], h, .008), m, loc(0, 0, z))
def cornice(g, w, y, d=.17, seed=0, snow=.075, ice=True, h=.15):
    """Ledge with dentils, moulding, snow and icicles. y is the top."""
    g.add(box(w, h * .34, d, .012, (0, y - h * .17, d / 2)), 'gold'); g.add(box(w, h * .2, d * .72, .008, (0, y - h * .45, d * .36)), 'ruby' if seed % 2 else 'emerald'); g.add(box(w, h * .14, d * .5, .006, (0, y - h * .93, d * .25)), 'gold'); n = int(w / .062)
    dent = box(.034, h * .3, d * .5, .005); [g.add(dent, 'goldsatin', loc((i + .5) / n * w - w / 2, y - h * .70, d * .27)) for i in range(n)]
    if snow: g.add(snowbar(w * .985, d * 1.06, snow, seed), 'snow', loc(0, y - .004, d * .52) @ LEDGE)
    if ice: g.add(icicles(w * .96, seed + 50), 'shop_ice', loc(0, y - h * .3, d * .93))
def glazing(g, w, hs, kind, style, cx, cy, z=-.06, m='gold'):
    for q in mullions(w, hs, kind, style): g.add(q, m, loc(cx, cy, z + .02))
def frame(g, w, hs, kind, cx, cy, m2='ivory', big=1.):
    """Stepped surround of a window with keystone and sill."""
    M = loc(cx, cy, 0); b = big; g.add(plate([arch(w, hs, kind, .085 * b), arch(w, hs, kind, .052 * b)], .05, .01), 'gold', M); g.add(plate([arch(w, hs, kind, .056 * b), arch(w, hs, kind, .020 * b)], .034, .006), m2, M); g.add(plate([arch(w, hs, kind, .024 * b), arch(w, hs, kind, -.006)], .062, .01), 'gold', M @ loc(0, 0, -.02)); H = max(y for x, y in arch(w, hs, kind)); g.add(box(.07 * b, .13 * b, .085, .012, (0, H + .045 * b, .045)), 'gold', M); r_ = w / 2 + .038 * b
    for x, y in [(q * r_, z_) for q in (-1, 1) for z_ in (.03, hs * .5, hs * .98)]: g.add(screw(.0125 * b, .010), 'brass', M @ loc(x, y, .034) @ rz(x * 9 + y * 5))
def present(s, ma, mb, seed=0):
    """Wrapped box with ribbon and bow, standing on z 0. s = (sx, sy, sz)."""
    g = Geo(); x, y, z = s; g.add(box(x, y, z * .80, .008, (0, 0, z * .40)), ma); g.add(box(x * 1.05, y * 1.05, z * .24, .008, (0, 0, z * .88)), ma); t = min(x, y) * .17
    for a, b in ((t, y), (x, t)): g.add(box(a if a == t else a * 1.012, b if b == t else b * 1.012, z * .8, .004, (0, 0, z * .40)), mb); g.add(box(a if a == t else a * 1.062, b if b == t else b * 1.062, z * .255, .004, (0, 0, z * .885)), mb)
    r = min(x, y) * .30
    for k in range(4 if seed % 2 else 2):
        a = seed + k * (pi / 2 if seed % 2 else pi); P = [(r * (1 - cos(u)) * .62, r * .52 * sin(u) * .0, r * .62 * sin(u) + r * .12 + r * .25 * (1 - cos(u)) * .5) for u in np.linspace(0, TAU, 15)]; g.add(sheet(lambda u, v: (lambda p: (p[0], (v - .5) * r * .55, p[2]))([np.interp(u * 14, range(15), [q[i] for q in P]) for i in range(3)]), 14, 2, .004), mb, loc(0, 0, z * 1.0) @ rz(a))
    g.add(ball(r * .22, 10, (0, 0, z + r * .16)), mb); return g
def train(P, th0=0.):
    """Meshing gears. P = [(x, y, teeth)], every gear drives the next one. Returns (x, y, r, teeth, angle at 0, factor) for a module of 1 tooth = .01 radius."""
    out = []; m = P[0][3] if len(P[0]) > 3 else .01; th, w = th0, 1.
    for i, p in enumerate(P):
        x, y, n = p[:3]
        if i: a = atan2(y - y0, x - x0); th = a + pi - (pi - (a - th) * n0) / n; w = -w * n0 / n
        out.append((x, y, n * m, n, th, w)); x0, y0, n0 = x, y, n
    return out
# ------------------------------------------------------------------ the wall panels
GW = {0: [(-.56, .84, .72, 'round', 0), (.56, .84, .72, 'round', 1)], 1: [(-.56, .86, .66, 'point', 2), (.56, .86, .72, 'round', 3)], 2: [(-1.02, .70, .80, 'round', 3), (0, .86, 1.10, 'round', 0), (1.02, .70, .80, 'round', 4)], 3: [(-.72, .60, .84, 'round', 4), (0, .60, .84, 'round', 2), (.72, .60, .84, 'round', 3)], 4: [(-.56, .88, .72, 'round', 5), (.56, .84, .64, 'point', 0)]}
def sill(i, k): return 0.02 if i == 2 and k == 1 else .40
def ground(i, W, root):
    x0, x1 = BAYS[i]; w = x1 - x0 - .008; g = Geo(); a = w / 2; op = GW[i]; ma, mb = (('ruby_s', 'emerald_w'), ('emerald_s', 'ruby_w'), ('navy_s', 'ruby_w'), ('emerald_s', 'ruby_w'), ('ruby_s', 'emerald_w'))[i]; holes = [arch(q[1], q[2], q[3], 0, q[0], sill(i, k)) for k, q in enumerate(op)]
    g.add(plate([rect(-a, 0, a, HG)] + holes, TH, .008), 'walnut', loc(0, 0, -TH)); y0, y1 = .345, HG - .19; big = [arch(q[1], q[2], q[3], .10, q[0], sill(i, k)) for k, q in enumerate(op)]
    if i != 2: g.add(plate([rect(-a + .15, y0, a - .15, y1)] + big, .024, .006), ma); moulding(g, rect(-a + .13, y0 - .02, a - .13, y1 + .02), rect(-a + .16, y0 + .01, a - .16, y1 - .01), .045)
    else:
        for s in (-1, 1): X = sorted((s * .56, s * (a - .15))); g.add(plate([rect(X[0], y0, X[1], y1), big[0 if s < 0 else 2]], .024, .006), ma); moulding(g, rect(X[0] - .02, y0 - .02, X[1] + .02, y1 + .02), rect(X[0] + .01, y0 + .01, X[1] - .01, y1 - .01), .045)
    # dado with small raised enamel panels and gems
    gaps = [(-.56, .56)] if i == 2 else []; n = 6 if i != 2 else 8; cw = (w - .26) / n
    for k in range(n):
        x = -a + .13 + cw * (k + .5)
        if gaps and abs(x) < .60: continue
        P = rect(x - cw / 2 + .012, .05, x + cw / 2 - .012, .29); g.add(plate([P], .022, .006), mb); moulding(g, P, rect(x - cw / 2 + .035, .073, x + cw / 2 - .035, .267), .036); g.add(plate([[(x - .07, .17), (x, .10), (x + .07, .17), (x, .24)]], .040, .008), 'gold'); gemstud(g, x, .17, .036, .020, 'gemruby' if mb[0] == 'e' else 'gememerald')
    for x in (-a + .065, a - .065): column(g, x, HG - .15, .046, .07, 'gold')
    if i in (0, 4): x = a if i else -a; g.add(tube([(x, .02, -.03), (x, HG, -.03)], .034, 12), 'gold'); [g.add(ball(.05, 14, (x, y, -.03)), 'gold') for y in (.05, HG * .5, HG - .06)]
    for k, (cx, ww, hs, kind, st) in enumerate(op):
        cy = sill(i, k); isd = i == 2 and k == 1; frame(g, ww, hs, kind, cx, cy, 'ivory', 1.25 if isd else 1.)
        if not isd:
            glazing(g, ww, hs, kind, st, cx, cy); g.add(box(ww + .20, .045, .13, .01, (cx, cy - .035, .055)), 'gold'); g.add(snowbar(ww + .17, .11, .05, i * 7 + k), 'snow', loc(cx, cy - .014, .065) @ LEDGE)
            for s in (-1, 1): g.add(tube([(cx + s * ww * .42, cy - .055, .02), (cx + s * ww * .42, cy - .075, .08), (cx + s * ww * .42, cy - .14, .05), (cx + s * ww * .42, cy - .16, .015)], [.018, .022, .014, .012], 8), 'gold')
    # spandrel rosettes
    mids = [(p[0] + q[0]) / 2 for p, q in zip(op, op[1:])] if i != 2 else []
    for x in mids + ([-a + .21, a - .21] if i != 2 else [-1.42, 1.42, -.62, .62]): g.add(plate([star(8, .062, .036)], .042, .008), 'gold', loc(x, 1.44, .01)); gemstud(g, x, 1.44, .045, .022, 'gemruby' if ma[0] == 'e' else 'gememerald')
    for x in mids: column(g, x, HG - .24, .030, .045, 'gold') if i == 3 else [g.add(tube([(x, .40, .035), (x, .9, .035), (x, 1.32, .035)], [.014, .020, .014], 8), 'gold'), g.add(ball(.034, 12, (x, .9, .04)), 'gold')]
    studs(g, [(x, y) for x in np.arange(-a + .2, a - .15, .1) for y in (.318, HG - .172) if not (i == 2 and abs(x) < .58 and y < 1)], .010, 'gold', .0)
    cornice(g, w, HG, .19, 3 + i, .07); o = g.make(f'Wall{i}', None, root)
    for k, (cx, ww, hs, kind, st) in enumerate(op):
        cy = sill(i, k)
        if not (i == 2 and k == 1): one(plate([arch(ww, hs, kind, .012)], .010, .002), 'shop_glass', f'Pane{i}{k}', loc(cx, cy, -.075), o)
    if i == 2: door(o)
    # garland over the windows, with lights
    N = Geo(); K = Geo(); pts = [-a + .13] + ([q for q in mids] if i != 2 else [-.56, .56]) + [a - .13]
    for k, (p, q) in enumerate(zip(pts, pts[1:])):
        nd, gd, rb, lt = swag((p, HG - .15, .16), (q, HG - .15, .16), .13 if i != 2 or k != 1 else .05, i * 11 + k)
        for L_, m in ((nd, 'shop_fir'), (gd, 'gold'), (rb, 'gemruby' if False else 'ruby')): N.add(join(*L_), m) if L_ else 0
        K.add(join(*lt), 'shop_fairy')
    for p in pts: bow(N, p, HG - .15, .20, .10)
    N.make(f'Garland{i}', None, o); q = K.make(f'Lights{i}', None, o); q.pass_index = ROOMLIT[i] + 3; return o
def bow(g, x, y, z, s, m='ruby_w'):
    M = loc(x, y, z) @ sc(s)
    for k in (-1, 1): g.add(tube([(0, 0, 0), (k * .35, .28, .08), (k * .75, .30, .05), (k * .80, -.02, .02), (k * .4, -.10, .05), (0, 0, 0)], [.05, .14, .15, .15, .13, .05], 8), m, M); g.add(tube([(0, 0, 0), (k * .22, -.45, .05), (k * .34, -.95, .0)], [.05, .11, .13], 6), m, M)
    g.add(ball(.16, 10, (0, 0, .06)), 'gold', M)
def door(o):
    """Two carved leaves with glass, strap hinges, and a wreath on each side."""
    g = Geo(); w, hs = .86, 1.10; z = -.09
    for s in (-1, 1):
        P = [(0.004, 0)] + [(.42, 0), (.42, hs)] + [(.42 * cos(t), hs + .42 * sin(t)) for t in np.linspace(.1, pi / 2 - .012, 10)]; H = arch(.23, .40, 'round', 0, .215, .60); g.add(plate([P, H], .05, .008), 'walnut', loc(0, .01, z) @ (sc(s, 1, 1))); g.add(plate([arch(.23, .40, 'round', .03, .215, .60), H], .03, .006), 'gold', loc(0, .01, z + .042) @ sc(s, 1, 1))
        for y in (.16, .36): g.add(plate([rect(.08, y - .08, .35, y + .08)], .016, .008), 'ruby_w', loc(0, .01, z + .046) @ sc(s, 1, 1)); g.add(plate([rect(.07, y - .09, .36, y + .09), rect(.095, y - .065, .335, y + .065)], .026, .006), 'gold', loc(0, .01, z + .046) @ sc(s, 1, 1))
        for y in (.07, .54, 1.12): g.add(plate([[(.42, y - .022), (.42, y + .022), (.16, y + .014), (.10, y + .03), (.06, y), (.10, y - .03), (.16, y - .014)]], .014, .004), 'gold', loc(0, .01, z + .062) @ sc(s, 1, 1))
        for q in clipbars([(x, y) for x, y in H], [((.215, .6), (.215, 1.2)), ((.1, .75), (.33, .75)), ((.1, .92), (.33, .92))], .014, .02): g.add(q, 'gold', loc(0, .01, z + .03) @ sc(s, 1, 1))
        g.add(ball(.022, 12, (s * .045, .62, z + .085)), 'gold')
    f_ = [(.33 * cos(t), 1.17 + .29 * sin(t)) for t in np.linspace(0, pi, 20)]; g.add(plate([[(x * 1.12, 1.17 + (y - 1.17) * 1.12 - .018) for x, y in f_], f_], .034, .008), 'gold', loc(0, 0, z + .052))
    for t in np.linspace(.3, pi - .3, 7): g.add(bar((.10 * cos(t), 1.17 + .09 * sin(t)), (.325 * cos(t), 1.17 + .285 * sin(t)), .013, .022, z + .068), 'gold')
    g.add(DOME, 'gemruby', loc(0, 1.185, z + .062) @ sc(.045)); g.add(tube([(.10 * cos(t), 1.175 + .09 * sin(t), z + .07) for t in np.linspace(0, pi, 14)], .010, 6), 'gold'); c = one(plate([f_], .006, .001), 'shop_stain', 'Fanlight', loc(0, 0, z + .052), o); c.pass_index = ROOMLIT[2] + 3
    g.make('Door', None, o); one(plate([rect(-.36, .55, .36, 1.25)], .006, .002), 'shop_glass', 'DoorGlass', loc(0, 0, z + .01), o)
    N = Geo(); K = Geo(); wreath(N, K, 0, .86, .03, .20); N.make('Wreath', None, o); q = K.make('WreathLights', None, o); q.pass_index = ROOMLIT[2] + 2
def wreath(N, K, x, y, z, r):
    R = random.Random(5); nd = []
    for i in range(520): a = TAU * i / 520 * 3; d = V((cos(a) * R.gauss(.2, .8), sin(a) * R.gauss(.2, .8), abs(R.gauss(.3, .8)))).normalized(); nd.append(move(CONE, loc(x + r * cos(a) + R.uniform(-.02, .02), y + r * sin(a) + R.uniform(-.02, .02), z) @ look3(d) @ sc(1, 1, R.uniform(.5, .8))))
    N.add(join(*nd), 'shop_fir')
    for i in range(14): a = TAU * i / 14; N.add(BALL, ('ruby', 'gold')[i % 2], loc(x + r * cos(a), y + r * sin(a), z + .05) @ sc(.022))
    K.add(join(*[move(DOT, loc(x + (r + .03 * sin(i * 5.)) * cos(TAU * i / 22 + .1), y + (r + .03 * sin(i * 5.)) * sin(TAU * i / 22 + .1), z + .06) @ sc(.0095)) for i in range(22)]), 'shop_fairy'); bow(N, x, y - r, z + .06, .16)
ORD = [510, 514, 512, 517, 511, 518, 516, 520, 519, 521, 520, 522, 524, 523, 526]      # frames in which the upper windows light
def upper(i, par):
    x0, x1 = BAYS[i]; w = x1 - x0 - .008; a = w / 2; g = Geo(); ma = ('emerald_w', 'ruby_w', 'emerald_s', 'ruby_w', 'emerald_w')[i]; X = [-.76, 0, .76] if i != 2 else [-1.08, 0, 1.08]; op = []
    for k, x in enumerate(X): op.append((x, (.36, .40, .34)[(k + i) % 3] if i != 2 or k != 1 else .50, (.27, .30, .24)[(k * 2 + i) % 3], ('round', 'point', 'seg')[(k + i) % 3] if i != 2 else 'round', i * 3 + k))
    H = [arch(q[1], q[2], q[3], 0, q[0], .13) for q in op]; g.add(plate([rect(-a, 0, a, HU)] + H, TH, .008), 'walnut', loc(0, 0, -TH)); g.add(plate([rect(-a + .05, .07, a - .05, HU - .17)] + [arch(q[1], q[2], q[3], .055, q[0], .13) for q in op], .016, .005), ma)
    ys = (.075, HU - .185); [g.add(bar((-a + .02, y), (a - .02, y), .05, .03, .015), 'walnut') for y in ys]; xs = [-a + .035, a - .035] + [(p + q) / 2 + s for p, q in zip(X, X[1:]) for s in ((0,) if i != 2 else (-.1, .1))]
    for x in xs: g.add(bar((x, .08), (x, HU - .19), .05, .034, .017), 'walnut'); studs(g, [(x, y) for y in ys], .015, 'gold', .032)
    for p, q in zip(X, X[1:]):
        if i == 2: g.add(bar(((p + q) / 2 - .1, .10), ((p + q) / 2 + .1, HU - .21), .035, .03, .015), 'gold'); g.add(bar(((p + q) / 2 + .1, .10), ((p + q) / 2 - .1, HU - .21), .035, .026, .013), 'gold'); gemstud(g, (p + q) / 2, .345, .025, .028, 'gemruby')
    for k, (cx, ww, hs, kind, st) in enumerate(op): frame(g, ww, hs, kind, cx, .13, 'ivory', .55); glazing(g, ww, hs, kind, st + 1, cx, .13, -.055); g.add(box(ww + .12, .03, .10, .008, (cx, .105, .045)), 'gold'); g.add(snowbar(ww + .10, .085, .035, i * 5 + k + 90), 'snow', loc(cx, .118, .05) @ LEDGE)
    for s_ in (-1, 1):      # hinge of this storey: barrel, pin, strap and four screws
        x = s_ * (a - .125); g.add(tube([(x - .075, .045, .045), (x + .075, .045, .045)], .026, 14), 'brass'); [g.add(tube([(x + q * .05 - .004, .045, .045), (x + q * .05 + .004, .045, .045)], .029, 14), 'brassdark') for q in (-1, 0, 1)]; [g.add(ball(.017, 10, (x + q * .082, .045, .045)), 'gold') for q in (-1, 1)]; g.add(plate([[(x - .05, .05), (x + .05, .05), (x + .036, .20), (x, .25), (x - .036, .20)]], .022, .005), 'goldsatin', loc(0, 0, .012)); [g.add(screw(.012, .008), 'steel', loc(x + u, v, .034) @ rz(u * 30 + v * 9)) for u, v in ((-.024, .11), (.024, .11), (0, .165), (0, .212))]
    cornice(g, w, HU, .24, 11 + i, .10, True, .17); o = g.make(f'Upper{i}', loc(0, 0, TH), par)
    for k, (cx, ww, hs, kind, st) in enumerate(op):
        t0 = ORD[i * 3 + k]; one(plate([arch(ww, hs, kind, .01)], .006, .001), 'shop_glass', 'UPane', loc(cx, .13, -.055), o); cosy(i, k, cx, ww, hs, t0, o)
        for s in (-1, 1):      # shutters, closed over the window, they fly open when the light comes on
            if k == 1 and i in (1, 2, 4): continue      # these three open onto a balcony
            sw, sh = ww / 2 - .002, hs + ww * .10; G = shutter(round(sw, 3), round(sh, 3), ('ruby', 'emerald', 'navy')[(i + 1) % 3 if ma[0] != 'e' else 0 if i % 2 == 0 else 2]); b = put('Shutter', G, None, o); hx = cx + s * (ww / 2 + .012); wmax = 138
            fn = lambda f, s=s, hx=hx, t0=t0, wm=wmax: loc(hx, .14, .060) @ ry(s * rad(wm) * lock(sec(f), sec(t0 - 4), sec(t0 + 7), n=.16)) @ sc(-s, 1, 1); anim(b, fn, t0 - 6, t0 + 9)
    return o
_sh = {}
FLAME = lathe([(0, 0), (.0040, .0015), (.0082, .010), (.0098, .021), (.0085, .035), (.0056, .050), (.0025, .064), (0, .076)], 14); _fl = {}
def burn(M, par, idx, s=1., seed=0, f1=690):
    """A small live flame on its wick: it leans, stretches and shivers. M is the place of the wick with z up."""
    if 'm' not in _fl: _fl['m'] = one(FLAME, 'shop_flame', 'x').data; D.objects.remove(D.objects['x']); _fl['w'] = one(tube([(0, 0, -.012), (0, 0, .004), (.002, 0, .012)], .0016, 5), 'black', 'x').data; D.objects.remove(D.objects['x'])
    put('Wick', _fl['w'], M @ sc(s), par); o = put('Flame', _fl['m'], None, par); o.pass_index = idx; k = seed * 7.3 + idx; w = lambda t, a: .5 * sin(t * 5.1 + a) + .3 * sin(t * 11.7 + a * 2.1) + .2 * sin(t * 19.3 + a * 3.7)
    anim(o, lambda f: M @ rx(.10 * w(sec(f), k)) @ ry(.12 * w(sec(f), k + 9)) @ sc(s * (1 - .07 * w(sec(f), k + 4)), s * (1 - .07 * w(sec(f), k + 4)), s * (1 + .13 * w(sec(f), k + 4))), max(idx - 2, 480), f1, 2); return o
UPR = rx(rad(-90))      # things that stand upright (z up, looking toward -y) inside a wall panel
ELF = []
def cosy(i, k, cx, ww, hs, t0, par):
    """A small furnished room behind an upper window, half a unit deep. The origin of the object is its lamp and the material works out the light from there. It is put there while the shutters are still closed."""
    q = i * 3 + k; R = random.Random(q * 7 + 1); W, H, dp = ww + .32, HU - .17, .50; kind = (0, 2, 1, 3, 4, 0, 1, 4, 2, 1, 0, 3, 2, 4, 1)[q]; g = Geo(); wall = ('green', 'cream', 'red', 'wood', 'blue')[kind]
    lx, ly, lz, col, pw = ((-ww * .30, .335, -.30, (1., .50, .17), 1.), (0., .43, -.24, (1., .60, .26), 1.25), (ww * .26, .29, -.20, (1., .55, .20), 1.05), (.02, .225, -.035, (1., .38, .09), .42), (-.02, .45, -.26, (1., .52, .22), .72))[kind]; col = tuple(c * pw for c in col); C = loc(-lx, -ly, -lz)
    b = lambda sx, sy, sz, x, y, z, m, e=.004: g.add(box(sx, sy, sz, e, (x, y, z)), m, C)
    b(W, H, .02, 0, H / 2 + .02, -dp, 'room_' + wall); [b(.02, H, dp, s * W / 2, H / 2 + .02, -dp / 2, 'room_' + wall) for s in (-1, 1)]; b(W, .02, dp, 0, .02, -dp / 2, 'room_wood'); b(W, .02, dp, 0, H + .02, -dp / 2, 'room_white'); [b(.03, .035, dp, x, H - .005, -dp / 2, 'room_wood') for x in (-W * .3, 0, W * .3)]
    if kind != 3: b(W, .20, .014, 0, .12, -dp + .016, 'room_wood'); b(W, .014, .026, 0, .225, -dp + .02, 'room_gold')
    for x, y, a, c in ((W * .27, .40, .10, 'room_b'), (-W * .02, .43, .075, 'room_r')) if kind in (0, 1) else ((-W * .30, .42, .08, 'room_g'),): b(a, a * 1.2, .012, x, y, -dp + .016, 'room_gold'); b(a * .74, a * .92, .014, x, y, -dp + .018, c)
    up = lambda x, y, z, a=0., s=1.: C @ loc(x, y, z) @ UPR @ rz(a) @ sc(s)
    def shelf(y, n, sd, w=W * .9, x0=0.):
        b(w, .014, .075, x0, y, -dp + .045, 'room_wood'); x = x0 - w / 2 + .02; Q = random.Random(sd)
        while x < x0 + w / 2 - .03:
            if n == 'books': a = Q.uniform(.012, .022); h = Q.uniform(.055, .085); b(a, h, .05, x + a / 2, y + .007 + h / 2, -dp + .045, 'room_' + Q.choice(['r', 'g', 'b', 'gold', 'white', 'r']), .002); x += a + .002 + (.03 if Q.random() < .1 else 0)
            else: v = Q.randrange(3); a = Q.uniform(.02, .028); m = 'room_' + Q.choice(['r', 'g', 'b', 'gold', 'white']); g.add(ball(a, 10), m, C @ loc(x + .03, y + .007 + a, -dp + .05)) if v == 0 else g.add(lathe([(a, 0), (a * .4, a * 1.2), (a * .7, a * 1.6), (0, a * 3)], 10), m, up(x + .03, y + .007, -dp + .05)) if v == 1 else b(a * 1.7, a * 1.7, a * 1.7, x + .03, y + .007 + a * .85, -dp + .05, m); x += .068
    # curtains: heavy folds on a gold rod, gathered at the side
    cm = 'room_' + ('curtr', 'curtg', 'curtw', 'curtr', 'curtg')[(q * 2 + i) % 5]; top = .13 + hs + ww * .30
    for s in (-1, 1): g.add(sheet(lambda u, v, s=s: (s * (ww / 2 + .035 - u * ww * (.40 - .22 * sin(pi * min(max(1.25 * (1 - v), 0), 1)) ** 1.5)), .075 + v * (top - .075), .013 * sin(u * 27 + s) * (.6 + .4 * v)), 22, 10, .003), cm, C @ loc(0, 0, -.02)); g.add(tube([(s * (ww / 2 + .03), .245, .004), (s * (ww / 2 - ww * .10), .235, .018), (s * (ww / 2 - ww * .19), .25, .0)], .006, 6), 'room_gold', C)
    g.add(tube([(-W / 2, top, -.02), (W / 2, top, -.02)], .007, 8), 'room_gold', C); b(ww * 1.1, .035, .004, 0, top + .0, .0, cm)
    K = None; live = []
    if kind == 0:      # fir with lights, table lamp
        [g.add(lathe([(.105 - c * .022, c * .062), (.045 - c * .008, .075 + c * .062), (0, .10 + c * .062)], 16), 'room_g', up(ww * .20, .13, -.30)) for c in range(4)]; g.add(lathe([(.045, .03), (.055, .10), (0, .10)], 12), 'room_r', up(ww * .20, .03, -.30)); g.add(plate([star(5, .035, .015)], .01, .002), 'room_gold', C @ loc(ww * .20, .435, -.30)); K = [(ww * .20 + (.10 - .30 * h) * cos(a), .145 + h, -.30 + (.10 - .30 * h) * sin(a)) for h, a in ((j / 26 * .27, j * 2.4) for j in range(26))]; b(.17, .012, .14, lx, .20, lz, 'room_wood'); b(.012, .18, .012, lx, .11, lz, 'room_wood')
    if kind == 1: shelf(.30, 'toys', q); shelf(.185, 'toys', q + 5); b(ww * .9, .02, .16, 0, .15, -.36, 'room_wood')
    if kind == 2: [shelf(y, 'books', q + int(y * 90), W * .62, -W * .17) for y in (.06, .165, .27, .375, .48)]; b(.014, .56, .09, W * .15, .30, -dp + .05, 'room_wood'); b(ww * .55, .016, .15, ww * .24, .175, -.20, 'room_wood'); [b(.014, .15, .014, ww * .24 + s * ww * .25, .10, -.15, 'room_wood') for s in (-1, 1)]; [b(.07, .012, .05, ww * .16, .19 + j * .012, -.17, 'room_' + 'rgb'[j]) for j in range(3)]
    if kind == 3: shelf(.33, 'toys', q); b(ww * .8, .13, .12, 0, .09, -.40, 'room_wood')
    if kind == 4: b(ww * .75, .10, .20, ww * .12, .08, -.38, 'room_wood'); b(ww * .73, .035, .19, ww * .12, .145, -.38, 'room_r'); b(.10, .05, .13, ww * .36, .175, -.38, 'room_white'); [b(.02, .26, .02, ww * .12 + s * ww * .37, .16, -.30, 'room_gold') for s in (-1, 1)]
    o = g.make('Room', loc(cx + lx, ly, -TH + lz), par); o.color = (*col, 1); o.pass_index = t0; f0 = t0 - 7; live.append(o); T3 = loc(cx, 0, -TH)
    if K: z_ = one(join(*[move(DOT, loc(*p) @ sc(.0065)) for p in K]), 'shop_fairy', 'RoomLights', T3, par); z_.pass_index = t0 + 3; live.append(z_)
    # the visible lamp of the room
    at = T3 @ loc(lx, ly, lz) @ UPR
    if kind == 0: G = Geo().add(lathe([(.028, .045), (.062, -.035), (.060, -.036), (.026, .044)], 20), 'shop_shade').add(lathe([(0, -.13), (.032, -.13), (.03, -.12), (.008, -.10), (.018, -.07), (.006, -.045), (.004, .05), (0, .055)], 14), 'gold').add(ball(.014, 10), 'shop_lamp')
    elif kind == 1: G = Geo().add(lathe([(.012, .06), (.03, .045), (.075, -.004), (.078, -.004), (.034, .052), (.014, .07), (0, .07)], 20), 'emerald').add(tube([(0, 0, .06), (0, 0, H - ly)], .004, 6), 'gold').add(ball(.022, 14, (0, 0, .004)), 'shop_lamp')
    elif kind == 2: G = Geo().add(lathe([(0, -.105), (.034, -.105), (.036, -.095), (.012, -.085), (.034, -.065), (.036, -.05), (.016, -.036), (.02, -.028), (0, -.028)], 16), 'gold').add(lathe([(.017, -.03), (.027, .0), (.014, .035), (.013, .065), (.0145, .065), (.0155, .035), (.0285, .0), (.0185, -.03)], 16), 'glass')
    elif kind == 4: G = Geo().add(ball(.040, 18), 'shop_shade').add(tube([(0, 0, .04), (0, 0, H - ly)], .004, 6), 'gold').add(lathe([(.016, .036), (.018, .046), (0, .05)], 12), 'gold').add(lathe([(.014, -.045), (.016, -.036), (0, -.034)], 12), 'gold')
    else:
        G = Geo().add(tube([(.10 * cos(t), 0, -.062 + .0 * sin(t)) for t in np.linspace(0, pi, 12)], .006, 6), 'gold').add(lathe([(0, -.085), (.04, -.085), (.03, -.07), (.008, -.06), (0, -.06)], 14), 'gold')
        for c_ in (-.10, -.03, .055): z0 = -.055 + .02 * sin(c_ * 60); w = one(tube([(0, 0, -.058), (0, 0, z0 + .045)], .0085, 10), 'shop_wax', 'RoomCandle', at @ loc(c_, 0, 0), par); w.pass_index = t0; live.append(w); live.append(burn(at @ loc(c_, 0, z0 + .052), par, t0 + int(c_ * 30), .62, q + int(c_ * 90)))
    G = G.make('RoomLamp', at, par); G.color = (*[c * 1.1 for c in col], 1); G.pass_index = t0; live.append(G)
    if kind == 2: live.append(burn(at @ loc(0, 0, -.018), par, t0, .62, q))
    # somebody or something moves in most of the rooms
    fa, fb = t0 - 6, 690; ph = q * 1.9
    if kind in (1, 3) or q in (8, 5):
        if not ELF: ELF.extend([elf('ruby', 'emerald'), elf('emerald', 'ruby'), elf('navy', 'ruby', 'crank')])
        B, A = ELF[q % 3]; e = put('Elf', B, None, par); a = put('ElfArm', A, None, e); x0, amp = (cx - ww * .12, ww * .20) if kind != 2 else (cx - ww * .20, .02); live += [e, a]
        def walk(f, x0=x0, amp=amp, ph=ph): u = sec(f) * .9 + ph; d = cos(u); return loc(x0 + amp * sin(u), .035 + .006 * abs(sin(u * 5)), -TH - (.15 if kind != 3 else .19)) @ UPR @ rz(rad(64) * max(-1, min(1, d * 2.2))) @ ry(rad(3) * sin(u * 5)) @ sc(.56)
        anim(e, walk, fa, fb, 2); anim(a, lambda f: loc(.078, 0, .372) @ rx(rad(-25) + rad(34) * sin(sec(f) * 2.7 + ph)), fa, fb, 2)
    if kind == 4:      # mobile of stars and moons that turns
        m = Geo(); m.add(tube([(-.10, 0, 0), (.10, 0, 0)], .003, 5), 'gold').add(tube([(0, 0, -.10), (0, 0, .10)], .003, 5), 'gold')
        for j, (x, z) in enumerate(((-.10, 0), (.10, 0), (0, -.10), (0, .10))): l = .05 + .03 * (j % 2); m.add(tube([(x, 0, z), (x, -l, z)], .0015, 4), 'gold'); m.add(plate([star(5, .026, .011)], .006, .001), 'gold' if j % 2 else 'ruby', loc(x, -l - .02, z - .003))
        m = m.make('Mobile', None, par); live.append(m); anim(m, lambda f: loc(cx - ww * .08, .50, -TH - .14) @ ry(sec(f) * .8 + ph), fa, fb, 4)
    for z_ in live: show(z_, f0)
def shutter(w, h, m):
    if (w, h, m) in _sh: return _sh[w, h, m]
    g = Geo(); g.add(plate([rect(0, 0, w, h), rect(.02, .03, w - .02, h * .48), rect(.02, h * .54, w - .02, h - .03)], .016, .003), m); [g.add(move(box(w - .04, .020, .005, .001), loc(w / 2, y, .008) @ rx(rad(35))), m) for y in np.arange(.045, h - .03, .021) if abs(y - h * .51) > .03]; [g.add(tube([(-.002, y - .015, .008), (-.002, y + .015, .008)], .008, 8), 'gold') for y in (.05, h - .05)]; g.add(plate([star(5, .018, .008)], .006, .001), 'gold', loc(w / 2, h * .51, .015)); _sh[w, h, m] = g.mesh('Shutter'); return _sh[w, h, m]
def balcony(par, x, y, w, z, t0, idx):
    """Floor flap and railing, folded flat against the wall, swing down like a drawbridge."""
    d, h = .34, .25; g = Geo(); g.add(box(w, d, .03, .006, (0, d / 2, -.015)), 'walnut'); g.add(plate([rect(-w / 2 - .01, -.0, w / 2 + .01, d + .01), rect(-w / 2 + .03, .04, w / 2 - .03, d - .03)], .02, .005), 'gold', loc(0, 0, -.006)); [g.add(tube([(k, .02, .02), (k, .12, .05), (k, .27, .02)], [.022, .026, .010], 8), 'gold') for k in np.linspace(-w / 2 + .08, w / 2 - .08, max(int(w / .35), 2))]; F = g.make('Balcony', None, par); g.add(tube([(-w / 2, 0, 0), (w / 2, 0, 0)], .012, 8), 'gold')
    def rail(l):
        r = Geo(); r.add(box(l, .022, .03, .006, (0, h, 0)), 'gold'); r.add(box(l, .016, .02, .004, (0, .03, 0)), 'gold'); n = max(int(l / .075), 2)
        for k in range(n): u = (k + .5) / n * l - l / 2; r.add(lathe([(.006, .03), (.013, .07), (.007, .11), (.012, .15), (.006, h - .01)], 8), 'gold', loc(u, 0, 0) @ rx(rad(-90)))
        for u in (-l / 2 + .012, l / 2 - .012): r.add(box(.026, h + .02, .026, .005, (u, h / 2 + .01, 0)), 'gold'); r.add(BALL, 'gold', loc(u, h + .035, 0) @ sc(.02))
        return r
    r = rail(w); r.add(snowbar(w * .96, .035, .03, idx), 'snow', loc(0, h + .010, 0) @ LEDGE); N, G_, B_, T_ = swag((-w / 2 + .03, h - .02, .035), (0, h - .02, .035), .10, idx, .03); n2, g2, b2, t2 = swag((0, h - .02, .035), (w / 2 - .03, h - .02, .035), .10, idx + 1, .03); r.add(join(*N, *n2), 'shop_fir'); r.add(join(*B_, *b2, *G_, *g2), 'ruby'); R_ = r.make('Rail', None, F); K = one(join(*T_, *t2), 'shop_fairy', 'RailLights', None, R_); K.pass_index = idx; sm = rail(d - .02).mesh('RailSide')
    u = lambda f, a, b: lock(sec(f), t0 + a, t0 + b); f0, f1 = int(t0 * 24) - 1, int(t0 * 24) + 30
    anim(F, lambda f: loc(x, y, z) @ rx(rad(90) * u(f, 0, .5)), f0, f1); anim(R_, lambda f: loc(0, d, 0) @ rx(rad(-178 + 88 * u(f, .25, .75))), f0, f1)
    for s in (-1, 1):
        q = put('RailSide', sm, None, R_); anim(q, lambda f, s=s: loc(s * (w / 2 - .012), 0, -.028) @ ry(rad((180 if s > 0 else 0) - s * 90 * u(f, .55, 1.))) @ loc((d - .02) / 2 + .01, 0, 0), f0, f1)
def rosette(par):
    """The big gear rosette in the middle gable: a sun wheel, four planets and a toothed ring that really mesh."""
    M = loc(0, .64, .03); g = Geo(); g.add(disc(.56, .03, .01, 72), 'navy', M); g.add(plate([ring2(.56), ring2(.465)], .07, .014), 'gold', M); g.add(plate([ring2(.535), ring2(.49)], .084, .006), 'ruby_w', M)
    for k in range(12): a = TAU * k / 12; g.add(plate([[(-.013, -.02), (.013, -.02), (.008, .02), (-.008, .02)]], .02, .003), 'gold', M @ loc(.512 * cos(a), .512 * sin(a), .08) @ rz(a - pi / 2)); gemstud(g, .512 * cos(a + pi / 12), .64 + .512 * sin(a + pi / 12), .11, .015, 'gememerald' if k % 2 else 'gemice')
    g.make('Rosette', None, par); mm = .01; n1, n2, n3 = 20, 10, 40; k = .2 / 20; w = .10
    P = ring2(.462, 80); d = TAU * k * .36; I = []
    for i in range(n3):
        for u, q in ((-.27, 1), (-.17, -.45), (-.09, -1), (.09, -1), (.17, -.45), (.27, 1)): a = TAU * (i + u) / n3; I.append(((.4 + d * q * .95) * cos(a), (.4 + d * q * .95) * sin(a)))
    ringo = one(plate([P, I], .04, .006), 'brass', 'RoseRing', None, par); sun = Geo().add(gear(.2, 20, .05, 5), 'gold').add(plate([star(8, .11, .045)], .03, .006), 'ruby', loc(0, 0, .045)).add(DOME, 'gold', loc(0, 0, .07) @ sc(.04)).make('RoseSun', None, par); pm = Geo().add(gear(.1, 10, .05, 4, .3, .74), 'copper').add(DOME, 'gold', loc(0, 0, .045) @ sc(.022)).mesh('RosePlanet')
    f0, f1 = 470, 680; W_ = lambda f: TAU * w * tick(sec(f), .25, .5); anim(sun, lambda f: M @ loc(0, 0, .035) @ rz(W_(f)), f0, f1); anim(ringo, lambda f: M @ loc(0, 0, .035) @ rz(pi / 40 * 0 - W_(f) * 20 / 40), f0, f1)
    for j in range(4):
        a = TAU * j / 4 + pi / 4; b = put('RosePlanet', pm, None, par); anim(b, lambda f, a=a: M @ loc(.3 * cos(a), .3 * sin(a), .038) @ rz(a + pi - (pi - (a - W_(f)) * 20) / 10), f0, f1)
def ring2(r, n=64): return [(r * cos(TAU * i / n), r * sin(TAU * i / n)) for i in range(n)]
def gable(par):
    a = 1.7; g = Geo(); tri = lambda e: [(-a + e * 2.3, e), (a - e * 2.3, e), (0, MH - e * 1.45)]; g.add(plate([tri(0)], TH, .008), 'walnut', loc(0, 0, -TH)); g.add(plate([tri(.075)], .022, .005), 'ruby_s'); moulding(g, tri(.055), tri(.095), .05); s = MH / a; l = hypot(a, MH); th = atan2(MH, a)
    for k in (-1, 1):
        M = loc(k * a / 2, MH / 2, 0) @ rz(-k * th) @ loc(0, .035, 0); g.add(box(l - .10, .10, .10, .014, (0, .01, .03)), 'gold', M); g.add(box(l - .08, .05, .14, .01, (k * -.03, .055, .05)), 'emerald', M); g.add(box(l - .06, .03, .17, .008, (k * -.05, .09, .06)), 'gold', M); n = 22
        for i in range(n): g.add(disc(.036, .03, .006, 14), 'goldsatin', M @ loc((i + .5) / n * l - l / 2, -.045, .055))
        g.add(snowbar(l - .20, .20, .085, 31 + k), 'snow', M @ loc(k * -.05, .10, .06) @ LEDGE); g.add(icicles(l * .95, 33 + k, 10), 'shop_ice', M @ loc(0, -.05, .12))
        for x, y, r in ((.86, .20, .085), (1.16, .16, .05)): g.add(plate([star(6, r, r * .42)], .03, .006), 'gold', loc(k * x, y, .02)); gemstud(g, k * x, y, .045, r * .28, 'gememerald')
        P = [(k * (1.40 - .62 * t), .10 + .34 * t + .10 * sin(t * pi * 2), .035) for t in np.linspace(0, 1, 14)]; g.add(tube(P, np.linspace(.016, .006, 14), 6), 'gold')
    M = loc(0, MH + .02, .02) @ rx(rad(-90)); g.add(lathe([(0, 0), (.07, 0), (.075, .04), (.04, .07), (.03, .12), (.06, .16), (.065, .20), (.03, .25), (.014, .29), (.010, .40), (0, .42)], 20), 'gold', M); g.add(plate([star(8, .13, .05)], .03, .008), 'gold', loc(0, MH + .36, .005)); g.add(DOME, 'gemruby', loc(0, MH + .36, .033) @ sc(.03)); o = g.make('Gable', loc(0, 0, TH), par); rosette(o); return o
# ------------------------------------------------------------------ roofs, sides, chimneys, turrets
def roofs(i, par, t0):
    """Front slope on the wall, back slope folded under it."""
    x0, x1 = BAYS[i]; w = x1 - x0 - .008; g = Geo(); k = .06; g.add(box(w, RL, .05, .008, (0, RL / 2, k + .025)), 'walnut'); ch = {1: -.35, 3: .30, 4: .35}.get(i)
    for m, L_ in shingles(w, RL - .08, .016, .125, .05).items(): g.add(join(*L_), m, loc(0, 0, k + .05))
    g.add(tube([(-w / 2, RL, k + .0), (w / 2, RL, k + .0)], .045, 12), 'gold'); [g.add(tube([(x, RL, k), (x + .05, RL, k)], .056, 12), 'brass') for x in np.arange(-w / 2 + .1, w / 2 - .1, .3)]
    for x in np.arange(-w / 2 + .2, w / 2, .4): g.add(lathe([(.03, 0), (.034, .02), (.012, .05), (.022, .09), (0, .13)], 10), 'gold', loc(x, RL, k + .04) @ rx(rad(-46)))
    if i in (0, 4): s = -1 if i == 0 else 1; g.add(box(.05, RL + .08, .16, .01, (s * (w / 2 + .03), RL / 2, k + .06)), 'gold'); g.add(box(.03, RL + .04, .10, .008, (s * (w / 2 + .065), RL / 2, k + .05)), 'ruby'); g.add(snowbar(RL, .09, .06, i), 'snow', loc(s * (w / 2 + .03), RL / 2, k + .135) @ rz(rad(90)))
    for x in (-.80, -.05, .70):      # strap hinges at the eaves, seen where the snow has slid
        g.add(tube([(x - .09, .015, k + .075), (x + .09, .015, k + .075)], .030, 12), 'brass'); g.add(plate([[(x - .035, .02), (x + .035, .02), (x + .022, .34), (x, .40), (x - .022, .34)]], .018, .004), 'goldsatin', loc(0, 0, k + .068)); [g.add(screw(.012, .008), 'steel', loc(x, v, k + .086)) for v in (.12, .22, .32)]
    o = g.make(f'Roof{i}', None, par); sn, pl = roofsnow(i, x1 - x0 - .004, ch); sn.make(f'RoofSnow{i}', loc(0, 0, k + .068), o, 60)
    if pl: pl = pl.make(f'SnowPlug{i}', None, o, 60); anim(pl, lambda f: loc(0, 0, k + .066 - .060 * (1 - lin(sec(f), t0 + 1.45, t0 + 1.75))) @ sc(1, 1, .02 + .98 * lin(sec(f), t0 + 1.45, t0 + 1.95)), A0, A1); show(pl, int((t0 + 1.45) * FPS))
    b = Geo(); b.add(box(w - .02, RL - .02, .018, .004, (0, RL / 2, .009)), 'walnut'); [b.add(join(*[(v * [1, 1, .6], f) for v, f in L_]), m, loc(0, RL, .012) @ rz(pi) @ loc(0, .06, 0)) for m, L_ in shingles(w - .04, RL - .12, .012, .125, .03).items()]; b.add(snowsheet(w * .97, RL - .06, .032, i + 21, .3), 'snow', loc(0, RL - .02, .020) @ rz(pi)); B = b.make(f'RoofBack{i}', None, o)
    ex = {0: 1, 4: -1}.get(i, 0); anim(B, lambda f: loc(ex * .10, RL, .057) @ rx(rad(-180 + 88 * lock(sec(f), t0 + 1.02, t0 + 1.5))) @ sc(1 - abs(ex) * .08, 1, 1), A0, A1)
    if ch is not None: chimney(o, ch, .98, k + .09, t0 + 1.25, i)
    else: vane(o, .25, RL, k + .34, t0 + 1.3); one(box(.05, .05, .31, .012, (.25, RL - .01, k + .185)), 'gold', 'VaneFoot', None, o)
    return o
def vane(par, x, y, z, t0):
    """Weather vane on the ridge: lies on the snow, swings up on its pin and turns in the wind."""
    g = Geo(); g.add(tube([(0, 0, 0), (0, .62, 0)], .011, 8), 'gold'); g.add(BALL, 'gold', loc(0, .14, 0) @ sc(.034)); g.add(BALL, 'gemruby', loc(0, .60, 0) @ sc(.026)); [g.add(tube([(0, .25, 0), (.12 * cos(a), .25, .12 * sin(a))], .006, 6), 'gold') for a in np.arange(4) * TAU / 4]; [g.add(BALL, 'gold', loc(.125 * cos(a), .25, .125 * sin(a)) @ sc(.015)) for a in np.arange(4) * TAU / 4]; o = g.make('VanePole', None, par)
    a = Geo(); a.add(plate([[(-.26, -.045), (-.20, 0), (-.26, .045), (-.17, .045), (-.12, .010), (.14, .010), (.14, .045), (.25, 0), (.14, -.045), (.14, -.010), (-.12, -.010), (-.17, -.045)]], .012, .003), 'gold', loc(0, .42, -.006)); a.add(plate([star(5, .085, .036)], .018, .004), 'ruby', loc(0, .50, -.009)); a.add(tube([(0, .37, 0), (0, .47, 0)], .018, 10), 'brass'); a = a.make('Vane', None, o)
    anim(o, lambda f: loc(x, y, z) @ rx(rad(176 - 132 * lock(sec(f), t0, t0 + .5))), A0, A1); anim(a, lambda f: ry(ease(sec(f), t0 + .35, t0 + 1.1) * (.5 + .9 * sin(sec(f) * 1.3) + .3 * sin(sec(f) * 3.1))), A0, 690)
def chimney(par, x, y, z, t0, sd):
    """Brick stack that lies on the roof and swings up on a pin, then its pots slide out."""
    a, b, h = .30, .26, .62; w = rad(44); g = Geo(); q = [(0, 0), (-b * sin(w), b * cos(w)), (-b / tan(w) - .02, -.0)]; g.add(move(plate([[(p[0], p[1]) for p in q]], a, .006), Matrix(((0, 0, 1, -a / 2), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))), 'copper', loc(x, y, z)); g.add(tube([(x - a / 2 - .03, y, z + .01), (x + a / 2 + .03, y, z + .01)], .02, 10), 'gold'); g.make('Saddle', None, par); R = random.Random(sd); c = Geo(); c.add(box(a - .02, h, b - .02, .004, (0, h / 2, b / 2)), 'brassdark')
    for r in range(int(h / .055)):
        for s in range(4):
            for u in range(3):
                p = ((u + (.5 if r % 2 else 0)) / 3 - .42) * (a if s < 2 else b); ln = .088 if s < 2 else .078
                if abs(p) > (a if s < 2 else b) / 2 - .03: continue
                y_ = r * .055 + .03; M = loc(p, y_, 0 if s == 0 else b) if s < 2 else loc((-1 if s == 2 else 1) * a / 2, y_, b / 2 + p) @ ry(rad(90)); c.add(BRICK, R.choice(['house0', 'house5', 'house7']), M)
    for y_, e, t in ((h - .03, .05, .05), (h + .02, .085, .035), (.05, .035, .05)): c.add(box(a + e, t, b + e * .5, .01, (0, y_, b / 2 + e * .25)), 'gold')
    c.add(snowbar(a + .06, b + .06, .07, sd), 'snow', loc(0, h + .035, b / 2 + .035) @ LEDGE); C = c.make('Chimney', None, par); anim(C, lambda f: loc(x, y, z) @ rx(w * lock(sec(f), t0, t0 + .5)), A0, 556)
    for s in (-1, 1): p = one(lathe([(.03, -.12), (.045, -.12), (.045, .10), (.058, .12), (.058, .15), (.035, .15), (.03, -.12)], 16), 'copper', 'Pot', None, C); anim(p, lambda f, s=s: loc(s * .07, h - .02 + .12 * lock(sec(f), t0 + .4, t0 + .75), b / 2) @ rx(rad(-90)), A0, 560)
BRICK = box(.085, .046, .022, .005)
def side(s, root):
    """End wall: lies outside on the tray, swings up, then its gable slides up out of it."""
    W2, H = 1.15, ZE - .26; g = Geo(); op = [(-.52, .52, .62, 'round', 1), (.52, .52, .62, 'point', 0)]; ou = [(-.52, .34, .24, 'round', 2), (.52, .34, .24, 'round', 3)]; holes = [arch(q[1], q[2], q[3], 0, q[0], .52) for q in op] + [arch(q[1], q[2], q[3], 0, q[0], HG + .10) for q in ou]
    g.add(plate([rect(-W2, 0, W2, H)] + holes, .07, .008), 'walnut', loc(0, 0, -.07)); g.add(plate([rect(-W2 + .1, .1, W2 - .1, HG - .12)] + [arch(q[1], q[2], q[3], .07, q[0], .52) for q in op], .014, .004), 'emerald_s'); g.add(plate([rect(-W2 + .1, HG + .0, W2 - .1, H - .1)] + [arch(q[1], q[2], q[3], .05, q[0], HG + .10) for q in ou], .014, .004), 'ruby_w')
    for q, y in [(q, .52) for q in op] + [(q, HG + .10) for q in ou]: M = loc(q[0], y, 0); g.add(plate([arch(q[1], q[2], q[3], .06), arch(q[1], q[2], q[3], 0)], .04, .008), 'gold', M); glazing(g, *q[1:5], q[0], y, -.05); g.add(box(q[1] + .14, .035, .045, .006, (0, -.03, .022)), 'gold', M)
    for y in (.05, HG - .06, H - .05): g.add(box(W2 * 2, .07, .045, .01, (0, y, .02)), 'gold')
    for x in (-W2 + .05, 0, W2 - .05): g.add(box(.08, H, .042, .01, (x, H / 2, .02)), 'walnut'); studs(g, [(x, y) for y in np.arange(.2, H, .28)], .014, 'gold', .04)
    for x in (-.56, .56):      # inlay of the inner side, seen while the wall lies on the tray
        g.add(plate([ring2(.42), ring2(.385)], .012, .003), 'gold', loc(x, .95, -.083)); g.add(gear(.34, 26, .012, 6, b=.003), 'brass', loc(x, .95, -.082)); g.add(plate([star(8, .14, .055)], .014, .003), 'ruby', loc(x, .95, -.084)); g.add(plate([rect(x - .42, 1.72, x + .42, 2.36), rect(x - .39, 1.75, x + .39, 2.33)], .012, .003), 'gold', loc(0, 0, -.083)); g.add(plate([star(6, .20, .08)], .013, .003), 'emerald', loc(x, 2.04, -.083))
    moulding(g, rect(-W2 + .06, .06, W2 - .06, H - .06), rect(-W2 + .14, .14, W2 - .14, H - .14), .085, 'gold', -.085); o = g.make('Side', None, root); f0 = 19.5 + (.0 if s < 0 else .55)
    for k, (q, y) in enumerate([(q, .52) for q in op] + [(q, HG + .10) for q in ou]): c = one(plate([arch(q[1], q[2], q[3], .012)], .004, .001), 'shop_card', 'Card', loc(q[0], y, -.066), o); c.pass_index = 510 + k * 11; one(plate([arch(q[1], q[2], q[3], .01)], .004, .001), 'shop_glass', 'SPane', loc(q[0], y, -.045), o)
    X = V((0, s, 0)); O = V((s * 6.566, YB + .05 + W2, .26))
    def pose(f): a = rad(90) * lock(sec(f), f0, f0 + .6); c, n = cos(a), sin(a); return basis(X, V((s * c, 0, n)), V((s * n, 0, -c)), O) @ loc(0, 0, .085)
    anim(o, pose, A0, A1); t = Geo(); h = HD * tan(PITCH) - .03; tr = lambda e: [(-W2 + e * 2.3, e), (W2 - e * 2.3, e), (0, h - e * 1.45)]; t.add(plate([tri_ for tri_ in (tr(0),)], .05, .008), 'walnut', loc(0, 0, -.05)); t.add(plate([tr(.07)], .012, .004), 'navy_s'); t.add(plate([tr(.03), tr(.075)], .03, .006), 'gold'); t.add(plate([star(8, .20, .09)], .03, .006), 'gold', loc(0, .42, .005)); gemstud(t, 0, .42, .004, .032, 'gemruby'); q = t.make('SideGable', None, o); anim(q, lambda f: loc(0, H + .004 - (h + .03) * (1 - lock(sec(f), f0 + 1.55, f0 + 1.95, n=0.)), -.126), A0, A1)
    # telescoping brace on the front edge
    A = V((s * 9.0, -1.50, .19)); one(lathe([(.05, -.05), (.055, -.04), (.055, .04), (.05, .05), (0, .05)], 16), 'gold', 'BraceFoot', loc(*A) @ rx(rad(90)), root); L1 = 1.36
    cy = Geo().add(tube([(0, 0, 0), (0, L1, 0)], .034, 12), 'gold').add(tube([(0, L1 - .08, 0), (0, L1, 0)], .046, 12), 'brass').make('BraceTube', None, root); rd = Geo().add(tube([(0, -L1 + .06, 0), (0, 0, 0)], .020, 10), 'steel').add(ball(.045, 14), 'gold').make('BraceRod', None, root)
    end = lambda f: pose(f) @ V((-s * 0 - (W2 + .05) if s > 0 else (W2 + .05), 1.05, -.03))
    anim(cy, lambda f: loc(*A) @ aim(end(f) - A), A0, A1); anim(rd, lambda f: loc(*end(f)) @ aim(end(f) - A), A0, A1)
def turret(x, y, t0, root):
    """Twisted candy column in four tubes. Folded it is a flat gold lid in the tray; it rises tube by tube, then the lantern lights and a stepped spire climbs out of the lid."""
    R0 = [(.195, .168, .95), (.150, .126, .95), (.110, .090, .92)]; acc = 0.; tot = []
    def go(o, rise, k): anim(o, lambda f: loc(x, y, .135 + rise * lock(sec(f), t0 + .05 * (4 - k), t0 + .60 + .08 * (4 - k), n=.02)), A0, 560)
    for k, (ro, ri, h) in enumerate(R0):
        g = Geo(); g.add(lathe([(ri, -h), (ro - .012, -h), (ro - .012, -.004), (ri, -.004), (ri, -h)], 36), 'ivory'); tw = 1.1 + .25 * k
        for j in range(3):
            for m, w, da in (('ruby', .024 - .004 * k, 0), ('gold', .008, .40), ('gold', .008, -.40)): P = [((ro - .016) * cos(a_), (ro - .016) * sin(a_), z_) for u in np.linspace(0, 1, 44) for a_, z_ in ((TAU * (tw * u + j / 3) + da, -h + .03 + (h - .06) * u),)]; g.add(tube(P, w, 7), m)
        for z_, e, hh in ((-.03, .010, .04), (-h, .006, .05), (-.075, .003, .015)): g.add(lathe([(ri + .001, z_), (ro + e - .004, z_), (ro + e, z_ + hh * .3), (ro + e, z_ + hh * .7), (ro + e - .004, z_ + hh), (ri + .001, z_ + hh)], 36), 'gold')
        acc += h - (.06 if k else -.0); o = g.make(f'Turret{k}', None, root); go(o, acc, k)
    r, h = .082, .34; g = Geo(); [g.add(tube([(r * cos(a), r * sin(a), -h), (r * cos(a), r * sin(a), 0)], .008, 6), 'gold') for a in np.arange(6) * TAU / 6]; g.add(lathe([(0, -h), (.086, -h), (.086, -h + .03), (0, -h + .03)], 24), 'gold'); acc += h - .02; o = g.make('TurretLantern', None, root); go(o, acc, 3); c = Geo().add(tube([((.024 + .010 * sin(pi * u)) * cos(TAU * 11 * u), (.024 + .010 * sin(pi * u)) * sin(TAU * 11 * u), -h + .055 + (h - .095) * u) for u in np.linspace(0, 1, 200)], .0042, 6), 'shop_wire').make('TurretLamp', None, o); c.pass_index = 512 if x < 0 else 521; grow = lambda f: loc(0, 0, -h + .035) @ sc(1, 1, max(ease(sec(f), t0 + .84, t0 + 1.08), .02)) @ loc(0, 0, h - .035); anim(c, grow, A0, 560)      # the filament rises when the spire has left the lantern
    c = Geo().add(tube([(0, 0, -h + .03), (0, 0, -.02)], .006, 8), 'shop_wax').add(lathe([(0, -h + .03), (.040, -h + .03), (.036, -h + .05), (0, -h + .05)], 18), 'gold').add(lathe([(0, -.035), (.036, -.035), (.040, -.012), (0, -.012)], 18), 'gold').make('TurretRod', None, o); c.pass_index = 512 if x < 0 else 521; anim(c, grow, A0, 560); one(lathe([(.050, -h + .045), (.056, -h * .5), (.050, -.03), (.047, -.03), (.053, -h * .5), (.047, -h + .045), (.050, -h + .045)], 24), 'shop_lampglass', 'TurretGlass', None, o).pass_index = 512 if x < 0 else 521
    g = Geo(); g.add(lathe([(.060, 0), (.20, 0), (.215, .008), (.212, .022), (.15, .040), (.066, .052), (.060, .052), (.060, 0)], 40), 'gold'); g.add(lathe([(.205, .020), (.150, .046), (.068, .060)], 40), 'emerald_s'); [g.add(move(plate([[(-.03, 0), (.03, 0), (.018, -.05), (0, -.065), (-.018, -.05)]], .008, .002), loc(.205 * cos(a), .205 * sin(a), .004) @ rz(a + pi / 2) @ rx(rad(90))), 'gold') for a in np.arange(0)]; [gemstud(g, .175 * cos(a), .175 * sin(a), .030, .011, 'gemruby') for a in np.arange(12) * TAU / 12]
    v, f = snowbar(.34, .34, .035, 7, 12); g.add((v[:], f), 'snow', loc(0, .0, .030)) if False else 0; lid = g.make('TurretLid', None, root); go(lid, acc, 4); q = 0
    for k, (r1, r2, hh, m) in enumerate(((.058, .046, .20, 'emerald_s'), (.044, .032, .20, 'ruby_s'), (.030, .020, .20, 'emerald_s'), (.018, .006, .20, 'gold'))):
        g = Geo(); g.add(lathe([(r2 - .004, -hh), (r1, -hh), (r2, 0), (r2 - .004, 0), (r2 - .004, -hh)] if k < 3 else [(0, -hh), (r1, -hh), (r2, 0), (0, .01)], 24), m); g.add(lathe([(r2 - .003, -.012), (r2 + .006, -.010), (r2 + .006, .002), (r2 - .003, .004)], 24), 'gold'); q += hh - .02
        if k == 3: g.add(BALL, 'gemruby', loc(0, 0, .03) @ sc(.030)); g.add(lathe([(.026, .0), (.033, .008), (.026, .016)], 16), 'gold')
        o = g.make(f'Spire{k}', None, lid); anim(o, lambda f, k=k, q=q: loc(0, 0, .052 - (.045 if k == 3 else 0) + (q + (.045 if k == 3 else 0)) * lock(sec(f), t0 + .50 + .05 * k, t0 + .85 + .06 * k, n=.05)), A0, 560)
# ------------------------------------------------------------------ the machine room
def elf(coat='ruby', cap='emerald', tool='hammer'):
    """Carved clockwork elf in brass and birch, looks toward -y. Returns body mesh and arm mesh."""
    g = Geo()
    for s in (-1, 1): g.add(ball(.045, 14, (s * .05, -.02, .035), .8), 'walnut'); g.add(tube([(s * .05, -.05, .035), (s * .05, -.09, .045), (s * .05, -.10, .075)], [.03, .018, .008], 8), 'walnut'); g.add(tube([(s * .05, 0, .04), (s * .045, 0, .16)], .026, 10), 'ivory')
    g.add(lathe([(0, .11), (.13, .11), (.135, .13), (.115, .20), (.095, .27), (.085, .34), (.06, .40), (.03, .42), (0, .42)], 24), coat); g.add(lathe([(.131, .105), (.142, .115), (.142, .145), (.128, .15)], 24), 'pearl'); g.add(lathe([(.100, .235), (.112, .24), (.108, .268), (.095, .27)], 24), 'gold'); [g.add(DOME, 'gold', loc(0, -.085 + k * .009, .30 + k * .035) @ rx(rad(80)) @ sc(.011)) for k in range(3)]
    g.add(ball(.078, 22, (0, 0, .485), 1.05), 'shop_birch'); g.add(ball(.017, 10, (0, -.082, .485)), 'copper'); [g.add(ball(.0105, 10, (s * .028, -.071, .508)), 'black') for s in (-1, 1)]; [g.add(ball(.014, 10, (s * .048, -.058, .478), .7), 'ruby') for s in (-1, 1)]; [g.add(lathe([(.02, 0), (.018, .02), (0, .07)], 8), 'shop_birch', loc(s * .072, 0, .49) @ look3((s, .15, .45))) for s in (-1, 1)]
    g.add(sheet(lambda u, v: (sin((u - .5) * 2.2) * .078 * (1 - v * .75), -cos((u - .5) * 2.2) * .078 - .012 * sin(v * pi), .465 - v * .11), 12, 6, .012), 'pearl'); g.add(lathe([(.082, .52), (.092, .53), (.092, .555), (.078, .56)], 22), 'pearl'); P = [(0, 0, .545), (0, .005, .60), (.01, .015, .66), (.035, .02, .715), (.075, .02, .74)]; g.add(tube(P, [.082, .066, .046, .028, .010], 14), cap); g.add(BALL, 'gold', loc(.085, .02, .735) @ sc(.018))
    g.add(tube([(-.075, 0, .37), (-.125, -.03, .30), (-.10, -.10, .27)], [.028, .026, .022], 10), coat); g.add(ball(.026, 10, (-.095, -.115, .27)), 'pearl'); a = Geo(); a.add(ball(.032, 12), 'gold'); a.add(tube([(0, 0, 0), (.03, -.05, -.05), (.02, -.115, -.015)], [.028, .026, .022], 10), coat); a.add(ball(.026, 10, (.02, -.125, -.01)), 'pearl')
    if tool == 'hammer': a.add(tube([(.02, -.125, -.03), (.02, -.17, .11)], .008, 8), 'walnut'); a.add(move(box(.035, .09, .035, .006), loc(.02, -.172, .12) @ rx(rad(-18))), 'steel')
    return g.mesh('Elf'), a.mesh('ElfArm')
def toys():
    out = []; R = random.Random(2); g = Geo(); g.add(BALL, 'ruby', loc(0, 0, .055) @ sc(.055)); g.add(lathe([(.056, .046), (.058, .055), (.056, .064)], 20), 'gold'); out.append(g)
    g = Geo(); [g.add(box(.06, .06, .06, .005, p), m) for p, m in (((-.035, 0, .03), 'emerald'), ((.035, 0, .03), 'ruby'), ((0, 0, .09), 'gold'))]; out.append(g)
    g = Geo(); [g.add(lathe([(.075 - k * .017, .02 + k * .05), (0, .10 + k * .05)], 14), 'emerald') for k in range(4)]; g.add(tube([(0, 0, 0), (0, 0, .04)], .012, 6), 'walnut'); g.add(plate([star(5, .025, .01)], .01, .002), 'gold', loc(0, .005, .265) @ rx(rad(90))); out.append(g)
    g = Geo(); g.add(lathe([(0, 0), (.06, 0), (.06, .08), (0, .08)], 20), 'ruby'); [g.add(lathe([(.058, z), (.066, z), (.066, z + .012), (.058, z + .012)], 20), 'gold') for z in (0, .07)]; [g.add(bar((-.06, 0), (.06, .1), .008, .012), 'gold', loc(0, 0, .13) @ rx(rad(80 + s))) for s in (0, 25)]; out.append(g)
    g = Geo(); g.add(box(.10, .07, .08, .004, (0, 0, .04)), 'house1'); [g.add(box(.012, .09, .075, .003), 'ruby', loc(s * .026, 0, .103) @ ry(rad(s * 48))) for s in (-1, 1)]; g.add(box(.025, .01, .04, .002, (0, -.036, .03)), 'emerald'); out.append(g)
    g = Geo(); g.add(ball(.04, 14, (0, 0, .085), .8), 'shop_birch'); g.add(tube([(.025, 0, .095), (.05, 0, .14), (.075, 0, .135)], [.022, .018, .013], 8), 'shop_birch'); [g.add(tube([(x, y, .08), (x * 1.3, y, .02)], .008, 6), 'shop_birch') for x in (-.025, .025) for y in (-.014, .014)]; g.add(tube([(-.075, 0, .03), (-.04, 0, .015), (0, 0, .01), (.04, 0, .015), (.075, 0, .03)], .009, 6), 'ruby'); g.add(box(.035, .062, .012, .003, (0, 0, .115)), 'gold'); out.append(g)
    g = Geo(); g.add(lathe([(0, 0), (.03, 0), (.028, .06), (.034, .065), (.032, .13), (.018, .14), (.024, .15), (.024, .185), (.027, .187), (.027, .235), (0, .24)], 14), 'ruby'); g.add(lathe([(.025, .15), (.0255, .185), (.02, .186)], 14), 'shop_birch'); g.add(lathe([(.029, .185), (.030, .195), (.028, .20)], 14), 'gold'); [g.add(tube([(s * .034, 0, .125), (s * .044, 0, .07)], .010, 6), 'navy') for s in (-1, 1)]; out.append(g)
    g = Geo(); g.add(lathe([(0, 0), (.006, .01), (.055, .07), (.055, .085), (.012, .10), (.010, .14), (0, .145)], 20), 'navy'); g.add(lathe([(.056, .068), (.059, .078), (.056, .088)], 20), 'gold'); out.append(g); return [q.mesh('Toy') for q in out]
SPEED, GAP, BZ, BY = .36, .52, .715, -1.02      # belt: units per second, distance between presents, height, line
def rooms(root):
    """The whole machine room is one lift: floor, benches, belt and ceiling rise together."""
    lift = put('Lift', None, None, root); off = lambda f: loc(0, 0, -1.87 * (1 - lock(sec(f), 20.28, 20.95, n=.02))); anim(lift, off, A0, A1); F0, F1 = 500, 690; R = random.Random(11); g = Geo(); y0, y1 = -1.42, .16; X0, X1 = -6.39, 6.39
    g.add(box(X1 - X0, 2.38, .05, .01, (0, -.22, .135)), 'walnut'); [g.add(box(X1 - X0, .012, .006, .002, (0, y, .162)), 'brassdark') for y in np.arange(-1.3, .1, .17)]; WELL = (-5.86, -2.34, 2.90, 5.86); WZ, WR = 1.31, .36; g.add(plate([rect(X0, .15, X1, 1.75)] + [ring2(WR, 40) and [(x + WR * cos(TAU * j / 40), WZ + WR * sin(TAU * j / 40)) for j in range(40)] for x in WELL], .05, .004), 'shop_boards', loc(0, y1 + .045, 0) @ rx(rad(90))); g.add(box(X1 - X0, .04, 1.72, .01, (0, .97, 1.05)), 'walnut')
    for x0, x1 in ((X0, -1.70), (1.70, X1)):      # ceiling of the wings, its top is the inlaid floor of the open tray
        c, w = (x0 + x1) / 2, x1 - x0; g.add(box(w, 2.38, .20, .01, (c, -.22, 1.87)), 'walnut'); g.add(plate([rect(-w / 2 + .05, -1.14, w / 2 - .05, 1.14), rect(-w / 2 + .10, -1.09, w / 2 - .10, 1.09)], .012, .003), 'gold', loc(c, -.22, 1.965))
        for k in range(8): x = x0 + w * (k + .5) / 8; g.add(plate([ring2(.24, 40), ring2(.21, 40)], .010, .003), 'gold', loc(x, -.22, 1.965)); g.add(plate([star(8, .19, .08)], .010, .003), ('emerald', 'ruby')[k % 2], loc(x, -.22, 1.965)); g.add(plate([rect(-.2, -.3, .2, .3), rect(-.17, -.27, .17, .27)], .010, .003), 'brass', loc(x, .55, 1.965)); g.add(plate([rect(-.2, -.3, .2, .3), rect(-.17, -.27, .17, .27)], .010, .003), 'brass', loc(x, -.98, 1.965))
    g.add(box(3.36, 2.38, .05, .01, (0, -.22, 1.73)), 'walnut'); [g.add(box(.07, 1.5, .09, .01, (x, -.62, 1.70)), 'walnut') for x in np.arange(X0 + .35, X1, .52)]
    H = rect(-1.22, .60, -.76, 1.18)      # hole for the belt in the partitions
    for x in (X0, -4.1, -1.7, 1.7, 4.1, X1 - .05): g.add(plate([rect(y0, .16, y1, 1.75), H], .05, .006), 'shop_boards', Matrix(((0, 0, 1, x), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))); g.add(plate([rect(-1.25, .57, -.73, 1.21), H], .07, .008), 'gold', Matrix(((0, 0, 1, x - .01), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))))
    # cabinets with drawers, shelves
    g.add(box(X1 - X0 - .1, .62, .62, .01, (0, -.16, .47)), 'walnut'); g.add(box(X1 - X0 - .1, .68, .035, .01, (0, -.17, .795)), 'shop_birch'); [(g.add(box(.36, .02, .15, .008, (x, -.48, z)), ('emerald', 'ruby', 'navy')[(k + j) % 3]), g.add(BALL, 'gold', loc(x, -.50, z) @ sc(.016))) for k, x in enumerate(np.arange(X0 + .3, X1 - .2, .40)) for j, z in enumerate((.33, .53, .70))]
    cut = [X0 + .05] + [q for x in WELL for q in (x - WR - .08, x + WR + .08)] + [X1 - .05]; SEG = [(a, b) for a, b in zip(cut[::2], cut[1::2]) if b - a > .12]
    for a, b in SEG:
        for z in (1.17, 1.44):
            g.add(box(b - a, .17, .022, .005, ((a + b) / 2, .06, z)), 'walnut'); g.add(box(b - a, .010, .034, .003, ((a + b) / 2, -.028, z - .004)), 'brassdark')
            for x in np.arange(a + .08, b, max((b - a - .16) / max(round((b - a) / .6), 1), .2)): g.add(plate([[(0, 0), (-.13, 0), (-.12, -.02), (-.02, -.11), (0, -.12)]], .016, .003), 'brass', Matrix(((0, 0, 1, x - .008), (1, 0, 0, y1 - .01), (0, 1, 0, z - .011), (0, 0, 0, 1))))
        for z, h in ((.98, .045), (1.62, .06)): g.add(box(b - a, .03, h, .005, ((a + b) / 2, y1 - .02, z)), 'walnut')
    for x in WELL: g.add(plate([[(x + r * cos(TAU * j / 48), WZ + r * sin(TAU * j / 48)) for j in range(48)] for r in (WR + .055, WR - .008)], .07, .010), 'goldsatin', loc(0, y1 + .01, 0) @ rx(rad(90))); [g.add(DOME, 'steel', loc(x + (WR + .026) * cos(a), y1 - .058, WZ + (WR + .026) * sin(a)) @ rx(rad(90)) @ sc(.013)) for a in np.arange(12) * TAU / 12 + .13]
    for x in (-5.22, -4.86, -3.7, -3.2, -1.36, .0, 1.36, 2.12, 3.72, 4.42, 5.14): g.add(box(.075, .055, 1.60, .008, (x, y1 - .02, .95)), 'walnut'); g.add(plate([[(-.035, -.19), (.0, -.19), (.19, .0), (.19, .035), (.15, .035), (-.035, -.15)]], .04, .005), 'walnut', loc(x, y1 - .03, 1.62) @ rx(rad(90)))
    g.add(box(X1 - X0, .40, .022, .006, (0, BY, BZ - .125)), 'brassdark')      # belt bed
    for y in (BY - .19, BY + .19): g.add(tube([(X0, y, BZ - .07), (X1, y, BZ - .07)], .022, 8), 'gold')
    [g.add(tube([(x, y, .16), (x, y, BZ - .1)], [.022, .016], 8), 'gold') for x in np.arange(X0 + .3, X1, .8) for y in (BY - .17, BY + .17)]; g.add(box(X1 - X0 - .02, .30, .018, .004, (0, BY, BZ - .012)), 'leather'); [g.add(tube([(X0 + .02, y, BZ - .002), (X1 - .02, y, BZ - .002)], .004, 5), 'gold') for y in (BY - .13, BY + .13)]
    g.add(tube([(X0, -.30, 1.60), (X1, -.30, 1.60)], .020, 10), 'steel'); g.make('Shell', None, lift); T_ = toys(); Ms = []; pk = []
    for x in np.arange(X0 + .2, X1 - .1, .165):
        for z in (1.182, 1.452):
            if min(abs(x - q) for q in (-4.1, -1.7, 1.7, 4.1)) < .10 or min(abs(x - q) for q in WELL) < WR + .15 or R.random() < .16 or (z < 1.3 and min(abs(x - q) for q in (-4.72, -3.62, -1.28, -.78, .74, 1.24, 2.20, 3.56, 4.66, 5.18)) < .13): continue
            Ms.append(loc(x + R.uniform(-.02, .02), .055, z) @ rz(R.uniform(-.5, .5)) @ sc(R.uniform(.8, 1.05))); pk.append(R.randrange(len(T_)))
    for m, k in zip(Ms, pk): put('Toy', T_[k], m, lift)
    # tools on hooks under the lower shelf: real gaps, real shadows on the boards
    tl = []; W_ = 'walnut'
    q = Geo(); q.add(tube([(0, 0, -.16), (0, 0, 0)], .009, 8), W_); q.add(box(.075, .022, .028, .004, (0, 0, .0)), 'steel'); tl.append(q)
    q = Geo(); q.add(plate([[(-.012, 0), (.012, 0), (.030, -.15), (-.030, -.15)]], .003, .0008), 'steel', rx(rad(90))); q.add(box(.05, .018, .035, .006, (0, 0, .012)), W_); tl.append(q)
    q = Geo(); [q.add(tube([(s_ * .004, 0, 0), (s_ * .016, 0, -.03), (s_ * .020, 0, -.10)], [.005, .006, .006], 6), 'ruby') for s_ in (-1, 1)]; q.add(tube([(0, 0, 0), (0, 0, .035)], [.012, .004], 8), 'steel'); tl.append(q)
    q = Geo(); q.add(plate([ring2(.022, 16), ring2(.012, 12)], .006, .001), 'steel', loc(0, 0, 0) @ rx(rad(90))); q.add(box(.014, .006, .11, .002, (0, -.003, -.075)), 'steel'); q.add(plate([ring2(.017, 6), ring2(.009, 12)], .006, .001), 'steel', loc(0, 0, -.14) @ rx(rad(90))); tl.append(q)
    q = Geo(); q.add(lathe([(0, -.15), (.006, -.15), (.005, -.05), (.012, -.045), (.014, 0), (.008, .02), (0, .02)], 10), 'steel'); q.add(lathe([(.0125, -.045), (.015, -.02), (.013, .012), (0, .022)], 10), 'emerald'); tl.append(q)
    q = Geo(); q.add(tube([(.036 * cos(a), .004 * a / TAU, -.045 + .036 * sin(a)) for a in np.linspace(0, TAU * 3, 40)], .0055, 6), 'leather'); q.add(tube([(0, 0, 0), (0, 0, -.02)], .006, 6), 'brass'); tl.append(q)
    q = Geo(); q.add(plate([[(-.055, -.11), (.055, -.11), (.055, -.09), (.02, -.09), (.008, 0), (-.008, 0), (-.02, -.09), (-.055, -.09)]], .010, .002), 'brass', rx(rad(90))); tl.append(q)
    tl = [q.mesh('Tool') for q in tl]; hk = Geo().add(tube([(0, 0, 0), (0, -.022, -.004), (0, -.026, .010)], .003, 5), 'brass').mesh('Hook'); x = X0 + .16
    while x < X1 - .1:
        if min(abs(x - q) for q in (-4.1, -1.7, 1.7, 4.1)) > .08 and min(abs(x - q) for q in WELL) > WR + .10: z = R.uniform(1.085, 1.12); put('Hook', hk, loc(x, y1 - .005, z + .006), lift); put('Tool', tl[R.randrange(7)], loc(x, y1 - .028, z) @ ry(rad(R.uniform(-4, 4))) @ sc(R.uniform(.9, 1.15)), lift)
        x += R.uniform(.085, .125)
    for xf, d in ((X1 - .052, -1), (X0 + .052, 1), (4.098, -1), (1.698, -1), (-1.648, 1)):      # and on the partitions, with two rails
        one(join(*[box(.022, 1.26, .045, .004, (xf + d * .011, -.60, z)) for z in (1.56, 1.36)]), 'walnut', 'ToolRail', None, lift); y = -1.14
        while y < .0:
            z = 1.555 if R.random() < .6 else 1.355
            if not (z < 1.4 and -1.26 < y < -.72): put('Hook', hk, loc(xf + d * .022, y, z + .006) @ rz(rad(90 * d)), lift); put('Tool', tl[R.randrange(7)], loc(xf + d * .045, y, z) @ rz(rad(90 * d)) @ sc(R.uniform(.95, 1.2)), lift)
            y += R.uniform(.09, .14)
    # wells: two layers of slow gears in a warm shaft behind the wall
    gb = Geo().add(gear(.40, 40, .05, 6, .20, .82), 'brass').add(plate([ring2(.30, 48), ring2(.285, 48)], .058, .003), 'ruby').add(DOME, 'gold', loc(0, 0, .05) @ sc(.055)).mesh('WellGear'); gs = Geo().add(gear(.16, 16, .05, 4), 'steel').add(DOME, 'gold', loc(0, 0, .05) @ sc(.028)).mesh('WellPinion'); gf = Geo().add(gear(.62, 62, .05, 8, .14, .88), 'copper').mesh('WellWheel')
    for j, x in enumerate(WELL):
        d = 1 if j % 2 else -1; a0 = .55 if d > 0 else pi - .55; w_ = .055 * d; ph0 = lambda f, w_=w_: TAU * w_ * sec(f); X1_ = x - d * .10; Z1 = WZ - .10; px, pz = X1_ + .56 * cos(a0), Z1 + .56 * sin(a0)
        for m, xx, zz, yy, fn in ((gb, X1_, Z1, .36, ph0), (gs, px, pz, .36, lambda f, a0=a0, ph0=ph0: a0 + pi - (pi - (a0 - ph0(f)) * 40) / 16), (gf, x + d * .30, WZ + .22, .56, lambda f, w_=w_: -TAU * w_ * .6 * sec(f))): o = put('WellGear', m, None, lift); anim(o, lambda f, xx=xx, zz=zz, yy=yy, fn=fn: loc(xx, yy, zz) @ rx(rad(90)) @ rz(fn(f)), F0, F1)
        one(tube([(X1_, .20, Z1), (X1_, .70, Z1)], .026, 10), 'steel', 'WellShaft', None, lift); q = one(tube([(x + (WR + .035) * cos(a), .235, WZ + (WR + .035) * sin(a)) for a in np.linspace(.15, pi - .15, 30)], .010, 6), 'shop_hot2', 'WellLight', None, lift); q.pass_index = ROOMLIT[(0, 1, 3, 4)[j]] + 2
    for x in WELL: one(box(1.1, .03, 1.5, .01, (x, .78, 1.0)), 'shop_boards', 'WellBack', None, lift)
    # candles on the lower shelf: small pools of light between the toys
    ch_ = Geo().add(lathe([(0, 0), (.040, 0), (.043, .006), (.034, .010), (.012, .014), (.012, .024), (.022, .028), (.022, .032), (0, .032)], 18), 'gold').mesh('CandleDish'); cw = Geo().add(tube([(0, 0, .03), (0, 0, .095)], .0115, 12), 'shop_wax').mesh('ShelfCandle'); cb = Geo().add(ball(.0075, 8), 'shop_hot').mesh('ShelfGlow')
    for j, x in enumerate((-4.72, -3.62, -1.28, -.78, .74, 1.24, 2.20, 3.56, 4.66, 5.18)):
        M = loc(x, .005, 1.182); i = max(k for k, (a, b) in enumerate(BAYS) if a <= x); put('CandleDish', ch_, M, lift)
        for nm, m, z in (('ShelfCandle', cw, 0), ('ShelfGlow', cb, .125)): q = put(nm, m, M @ loc(0, 0, z), lift); q.pass_index = ROOMLIT[i] + 1 + j % 3
        burn(M @ loc(0, 0, .104), lift, ROOMLIT[i] + 1 + j % 3, .72, j)
    # hanging lamps
    lm = Geo().add(lathe([(.012, .10), (.03, .085), (.10, .0), (.104, .0), (.034, .095), (.014, .12), (.0, .12)], 24), 'emerald').add(tube([(0, 0, .11), (0, 0, .30)], .005, 6), 'gold').add(lathe([(.098, -.004), (.108, -.004), (.108, .008), (.098, .008)], 24), 'gold').mesh('Shade'); bm = Geo().add(ball(.030, 14, (0, 0, .010)), 'shop_hot').mesh('Bulb')
    for i, (a, b) in enumerate(BAYS):
        for x in ((-5.9, -4.7), (-3.42, -2.66), (-.92, .92), (2.3, 3.5), (4.42, 6.18))[i]: put('Shade', lm, loc(x, -.62, 1.40), lift); q = put('Bulb', bm, loc(x, -.62, 1.40), lift); q.pass_index = ROOMLIT[i]
    # rollers of the belt, presents
    rm = Geo().add(tube([(0, 0, -.16), (0, 0, .16)], .05, 14), 'brass').add(gear(.062, 14, .02, 0), 'gold', loc(0, 0, -.19)).mesh('Roller')
    for x in np.arange(X0 + .3, X1, .8): o = put('Roller', rm, None, lift); anim(o, lambda f, x=x: loc(x, BY, BZ - .075) @ rx(rad(90)) @ rz(-SPEED / .06 * sec(f)), F0, F1)
    P = [present(s, a, b, k).mesh('Gift') for k, (s, a, b) in enumerate((((.24, .22, .17), 'ruby_s', 'gold'), ((.18, .18, .24), 'emerald_w', 'gold'), ((.28, .20, .13), 'navy_s', 'gold'), ((.20, .20, .19), 'shop_foil', 'ruby'), ((.17, .20, .27), 'ruby', 'emerald'), ((.25, .22, .15), 'ivory', 'ruby')))]; cl_ = one(box(.03, .29, .012, .003), 'gold', 'x').data; D.objects.remove(D.objects['x']); span = 12.48; n = 24; gap = span / n
    for k in range(n):
        o = put('Gift', P[(k * 5) % 6 if k % 4 else 0], None, lift); a = R.uniform(-.3, .3); X_ = lambda f, k=k: (k * gap + SPEED * sec(f)) % span - span / 2; ks = [f for f in range(F0, F1) if X_(f + 1) < X_(f)]; anim(o, lambda f, X_=X_, a=a: loc(X_(f), BY, BZ) @ rz(a), F0, F1)
        q = put('Cleat', cl_, loc(-.17, 0, .004) @ rz(0), o)
        if ks: show(o, 0, ks[0]) if False else 0
    # trip hammers with cams
    base = Geo(); base.add(lathe([(0, 0), (.075, 0), (.08, .02), (.05, .05), (.045, .10), (.075, .14), (.08, .20), (.07, .21), (0, .21)], 18), 'steel'); base.add(lathe([(.082, .15), (.088, .16), (.082, .175)], 18), 'gold'); base = base.mesh('Anvil'); hm = Geo(); hm.add(tube([(0, .10, 0), (0, -.40, 0)], .017, 8), 'walnut'); hm.add(lathe([(0, -.10), (.050, -.10), (.055, -.09), (.055, .06), (.04, .08), (0, .09)], 16), 'bluesteel', loc(0, -.40, 0)); hm.add(lathe([(.056, -.05), (.062, -.04), (.056, -.03)], 16), 'gold', loc(0, -.40, 0)); hm.add(tube([(-.045, 0, 0), (.045, 0, 0)], .026, 10), 'gold'); hm = hm.mesh('Hammer'); yk = Geo(); [yk.add(plate([[(-.05, 0), (.05, 0), (.02, .33), (-.02, .33)]], .018, .004), 'gold', loc(s * .055 - .009, 0, 0) @ Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))) for s in (-1, 1)]; yk = yk.mesh('Yoke'); cam_ = Geo().add(plate([[(.045 * (1 + .75 * max(0, cos(t)) ** 3) * cos(t), .045 * (1 + .75 * max(0, cos(t)) ** 3) * sin(t)) for t in np.linspace(0, TAU, 28, endpoint=False)]], .03, .004), 'copper').mesh('Cam')
    sp = Geo(); [sp.add(DOT, 'ember' if k % 3 else 'candle', loc(R.gauss(0, .05), R.gauss(-.02, .05), abs(R.gauss(.02, .05))) @ sc(R.uniform(.003, .0062))) for k in range(26)]; sp = sp.mesh('Sparks'); PV = 1.115; hot = Geo().add(box(.07, .05, .02, .005, (0, 0, .01)), 'ember').mesh('Hot')
    def hammers(xs):
        for j, x in enumerate(xs):
            put('Anvil', base, loc(x, -.47, .812) @ sc(1.15, 1.15, .9), lift); put('Yoke', yk, loc(x, -.04, .812), lift); o = put('Hammer', hm, None, lift); ph = (j % 4) / 4; q = lambda f, ph=ph: beat(f, ph) % 1
            up = lambda f, q=q: (ease(q(f), .12, .72) if q(f) < .80 else 1 - ((q(f) - .80) / .20) ** 2) if q(f) > .12 else .10 * sin(q(f) / .12 * pi); anim(o, lambda f, x=x, up=up: loc(x, -.04, PV + .012) @ rx(-rad(36 * up(f))) @ sc(1.25, 1.06, 1.2) , F0, F1, .5); c = put('Cam', cam_, None, lift); anim(c, lambda f, x=x, q=q: loc(x - .015, .10, PV + .05) @ Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))) @ rz(-TAU * q(f)), F0, F1)
            put('Hot', hot, loc(x, -.47, 1.0), lift); s = put('Sparks', sp, None, lift); anim(s, lambda f, x=x, q=q, j=j: loc(x, -.48, 1.02 + .05 * q(f) * 4) @ rz(j * 1.3 + floor(beat(f, (j % 4) / 4))) @ sc((.35 + 5.5 * q(f)) * 1.25 if q(f) < .24 else .0001), F0, F1, .5)
        one(tube([(xs[0] - .2, .10, PV + .05), (xs[-1] + .2, .10, PV + .05)], .014, 8), 'steel', 'Camshaft', None, lift)
    hammers(np.linspace(1.98, 3.82, 6)); hammers(np.linspace(-6.05, -4.45, 5))
    # wheels on the wall, driven from the line shaft
    def wheels(P, y, w, mt=('shop_ruby', 'bluesteel', 'shop_emerald', 'copper')):
        for j, (x, z, r, n, th, k) in enumerate(train(P)): o = Geo().add(gear(r, n, .045, 5 if n > 16 else 4), mt[j % 4]).add(DOME, 'gold', loc(0, 0, .04) @ sc(r * .16)).make('Wheel', None, lift); anim(o, lambda f, x=x, z=z, th=th, k=k, y=y - .0 * j: loc(x, y, z) @ rx(rad(90)) @ rz(th + TAU * w * k * sec(f)), F0, F1)
    wheels([(-1.10, 1.20, 34), (-.64, 1.20 + .0, 12), (-.36, 1.36, 20.0 and 20), (.08, 1.36 - .0, 24), (.52, 1.36, 20), (1.02, 1.20, 32)][:1], -.52, .22); wheels([(1.05, 1.20, 34), (1.05 - .4794, 1.20 + .06, 14.0 and 14)], -.52, -.20); wheels([(-.02, 1.26, 26), (-.02 + .40, 1.26 + .0, 14)], -.46, .3)
    wheels([(-3.05, 1.24, 32), (-3.05 + .4327, 1.24 + .2498, 18), (-3.05 - .46, 1.24, 14)], -.40, .25); wheels([(5.30, 1.27, 30), (5.30 + .3897, 1.27 + .225, 15), (5.30 - .42, 1.27, 12)], -.10, .25)
    # flat belts from the line shaft to the machines, pulleys that turn
    pu = Geo().add(lathe([(.02, -.035), (.10, -.035), (.108, -.03), (.10, 0), (.108, .03), (.10, .035), (.02, .035)], 26), 'copper').add(box(.17, .018, .05, .004), 'gold').mesh('Pulley')
    for x in (-5.25, -3.35, -1.92, -.55, .55, 1.86, 3.95, 4.4, 5.9):
        o = put('Pulley', pu, None, lift); anim(o, lambda f, x=x: loc(x, -.30, 1.60) @ ry(rad(90)) @ rz(TAU * .8 * sec(f)), F0, F1); b = Geo()
        for s in (-1, 1): b.add(box(.045, .006, .66, .002), 'leather', loc(x, -.30 + s * .102, 1.27))
        b.make('Band', None, lift)
    # elves
    E = [elf('ruby', 'emerald'), elf('emerald', 'ruby'), elf('navy', 'ruby', 'crank')]
    def put_elf(k, x, y, z, rot, mode, sz=1.):
        B, A = E[k]; o = put('Elf', B, None, lift); arm = put('ElfArm', A, None, o); anim(o, lambda f: loc(x, y, z) @ rz(rot + rad(4) * sin(TAU * sec(f) * .5)) @ rx(rad(3) * sin(TAU * beat(f, .5 * (k % 2)))) @ sc(sz), F0, F1)
        if mode == 'hammer': anim(arm, lambda f: loc(.078, 0, .372) @ rx(rad(-20) - rad(62) * (lambda q: ease(q, .1, .7) if q < .8 else 1 - ((q - .8) / .2) ** 2)(beat(f, .5 * (k % 2)) % 1)), F0, F1)
        else: anim(arm, lambda f: loc(.078, 0, .372) @ rx(rad(-15) + rad(22) * cos(TAU * sec(f))) @ rz(rad(14) * sin(TAU * sec(f))), F0, F1)
    b = Geo(); b.add(box(.34, .20, .15, .012, (0, 0, .075)), 'ruby_w'); b.add(box(.37, .23, .025, .008, (0, 0, .16)), 'gold'); bench = b.mesh('MiniBench')
    for k, x, md, sz in ((0, 4.72, 'hammer', 1.05), (1, 5.95, 'hammer', 1.05), (2, -2.35, 'crank', 1.05), (1, -.02 - .0, 'crank', .0), (0, -3.87, 'hammer', 1.0)):
        if sz: put_elf(k, x, -.245, .812, rad(8 if k else -10), md, sz * 1.13); put('MiniBench', bench, loc(x + .02, -.47, .812) @ sc(.85, .7, .9), lift); put('Toy', T_[(k * 2 + 4) % 8], loc(x + .05, -.47, .97) @ sc(.9), lift)
    for x, k in ((5.02, 2), (6.2, 6), (4.32, 6), (-1.95, 4), (-3.3, 0), (5.62, 5), (.56, 6), (-.62, 2)): put('Toy', T_[k], loc(x, -.42, .812) @ sc(1.15), lift)
    return lift
# ------------------------------------------------------------------ middle roof, tray, yard
def crown(lift, root):
    """Upper storey of the middle: four telescoping posts lift a slab, end gables stand up, two roof leaves swing over and lock."""
    up = lambda f: lock(sec(f), 20.9, 21.25, n=.02); s = Geo(); s.add(box(3.30, 2.36, .04, .008), 'walnut'); s.add(plate([rect(-1.6, -1.14, 1.6, 1.14), rect(-1.5, -1.04, 1.5, 1.04)], .01, .002), 'gold', loc(0, 0, .018)); S_ = s.make('Slab', None, lift); base = 1.785; top = ZE - .06; anim(S_, lambda f: loc(0, -.235, base + (top - base) * up(f)), A0, 540)
    for x in (-1.5, 1.5):
        for y in (-1.25, .8):
            for k in (0, 1): q = one(tube([(0, 0, -.62), (0, 0, 0)], .05 - k * .016, 12), ('gold', 'steel')[k], 'Post', None, lift); anim(q, lambda f, k=k, x=x, y=y: loc(x, y, base - .02 + (top - base) * up(f) * (1, .52)[1 - k]), A0, 540)
    for s in (-1, 1):
        h = HD * tan(PITCH) + .10; w2 = 1.17; P = [(-w2, 0), (w2, 0), (w2, .05), (0, h), (-w2, .05)]; g = Geo(); g.add(plate([P], .05, .008), 'ruby_s'); g.add(plate([[(-w2 - .02, .03), (w2 + .02, .03), (w2 + .02, .06), (0, h + .04), (-w2 - .02, .06)], [(-w2 + .12, .06), (w2 - .12, .06), (0, h - .10)]], .055, .008), 'gold', loc(0, 0, -.002)); o = g.make('Parapet', None, S_); hg = lambda f: rad(90) * lock(sec(f), 21.1, 21.4, n=0.)
        anim(o, lambda f, s=s: basis(V((0, s, 0)), V((-s * cos(hg(f)), 0, sin(hg(f)))), V((s * sin(hg(f)), 0, cos(hg(f)))), (s * 1.63, 0, .152)), A0, 540)
        ll = 1.575 / cos(MP); g = Geo(); g.add(box(2.34, ll - .01, .018, .004, (0, ll / 2, .009)), 'walnut')
        for m, L_ in shingles(2.32, ll - .1, .012, .125, .03).items(): g.add(join(*[(v * [1, 1, .7], f) for v, f in L_]), m, loc(0, 0, .012))
        g.add(snowsheet(2.30, ll - .02, .034, 40 + s, .3), 'snow', loc(0, 0, .022)); g.add(tube([(-1.16, 0, .01), (1.16, 0, .01)], .02, 8), 'gold'); o = g.make('Leaf', None, S_); mp = degrees(MP)
        ang = (lambda f: rad((mp + 18) * lock(sec(f), 21.3, 21.62, n=.02) - 18 * lock(sec(f), 21.72, 21.88))) if s < 0 else (lambda f: rad(mp) * lock(sec(f), 21.38, 21.74, n=.0)); zz = .096 if s < 0 else .024
        anim(o, lambda f, s=s, ang=ang, zz=zz: basis(V((0, s, 0)), V((-s * cos(ang(f)), 0, sin(ang(f)))), V((s * sin(ang(f)), 0, cos(ang(f)))), (s * 1.575, 0, zz)), A0, 540)
def tray(root):
    """The jewel-box lid in the snow: enamel ground, gold rims, inlaid wheels, and the hinge rail."""
    g = Geo(); cross = lambda e: [(-6.72 - e, -1.78 - e), (6.72 + e, -1.78 - e), (6.72 + e, -1.60 - e), (9.28 + e, -1.60 - e), (9.28 + e, 1.16 + e), (6.72 + e, 1.16 + e), (6.72 + e, 2.92 + e), (-6.72 - e, 2.92 + e), (-6.72 - e, 1.16 + e), (-9.28 - e, 1.16 + e), (-9.28 - e, -1.60 - e), (-6.72 - e, -1.60 - e)]
    g.add(plate([cross(0), rect(-6.42, -1.44, 6.42, 1.0)], .10, .01), 'navy_s'); g.add(plate([cross(.10), cross(-.03)], .15, .02), 'gold'); g.add(plate([cross(-.07), cross(-.095)], .11, .004), 'gold'); g.add(plate([rect(-6.47, -1.49, 6.47, 1.05), rect(-6.42, -1.44, 6.42, 1.0)], .118, .004), 'gold')
    for s in (-1, 1):
        for k, y in enumerate((-.85, .40)): c = loc(s * 8.0, y, 0); g.add(plate([ring2(.52), ring2(.47)], .112, .004), 'gold', c); g.add(gear(.40, 28, .112, 6), ('brass', 'copper')[k], c); g.add(plate([star(8, .17, .07)], .122, .004), 'ruby', c)
        g.add(plate([rect(6.85, -1.45, 9.12, 1.0), rect(6.89, -1.41, 9.08, .96)], .112, .004), 'gold', sc(s, 1, 1))
    for k in range(9): x = (k - 4) * 1.42; g.add(gear(.42 if k % 2 == 0 else .30, 28 if k % 2 == 0 else 20, .114, 6 if k % 2 == 0 else 4), ('brass', 'copper', 'gold')[k % 3], loc(x, 1.95, 0)); g.add(plate([ring2(.56 if k % 2 == 0 else .44), ring2(.53 if k % 2 == 0 else .41)], .110, .004), 'gold', loc(x, 1.95, 0)); g.add(plate([star(6, .15, .06)], .120, .004), ('ruby', 'emerald')[k % 2], loc(x, 1.95, 0))
    g.make('Tray', None, root); q = one(join(*[tube([(-6.38, y, z), (6.38, y, z)], .008, 6) for y, z in ((-1.468, .118), (1.022, .124))], *[tube([(s_ * 6.445, -1.4, .118), (s_ * 6.445, .98, .118)], .008, 6) for s_ in (-1, 1)]), 'shop_lamp', 'SeamLight', None, root); q.pass_index = 455; g = Geo(); g.add(box(13.2, .12, .24, .015, (0, -1.68, .12)), 'gold'); g.add(box(13.22, .13, .05, .012, (0, -1.68, .045)), 'emerald'); [g.add(box(.05, .02, .10, .005, (x, -1.745, .14)), 'ivory') for x in np.arange(-6.5, 6.55, .1)]
    for i, (a, b) in enumerate(BAYS):
        for x in np.linspace(a + .22, b - .22, 4 if i != 2 else 6): g.add(tube([(x - .09, YH - .005, ZH - .012), (x + .09, YH - .005, ZH - .012)], .030, 12), 'gold'); [g.add(tube([(x + k * .06 - .004, YH - .005, ZH - .012), (x + k * .06 + .004, YH - .005, ZH - .012)], .034, 12), 'brassdark') for k in (-1, 0, 1)]; [g.add(ball(.022, 10, (x + s * .10, YH - .005, ZH - .012)), 'gold') for s in (-1, 1)]
    for x in (-6.534, 6.534): g.add(box(.052, 2.28, .13, .01, (x, -.25, .165)), 'gold'); [g.add(tube([(x, y, .238), (x, y + .16, .238)], .026, 10), 'brass') for y in np.arange(-1.3, .8, .32)]
    for x in (-1.74, 1.74): g.add(lathe([(.21, .0), (.21, .128), (.30, .128), (.315, .115), (.33, .0)], 40), 'gold', loc(x, -2.06, 0)); [gemstud(g, x + .262 * cos(a), -2.06 + .262 * sin(a), .124, .013, 'gemruby') for a in np.arange(12) * TAU / 12]
    # two steps at the door
    g.add(box(1.15, .30, .16, .02, (0, -1.90, .08)), 'ivory'); g.add(box(1.45, .28, .08, .02, (0, -2.16, .04)), 'ivory'); g.add(box(1.17, .03, .03, .008, (0, -2.045, .155)), 'gold'); g.add(box(1.47, .03, .025, .008, (0, -2.295, .075)), 'gold'); g.add(snowbar(.5, .2, .05, 4), 'snow', loc(-.36, -1.92, .155)); g.make('HingeRail', None, root)
def lantern(sz=1.):
    g = Geo(); g.add(lathe([(0, 0), (.05, 0), (.075, .02), (.08, .04), (.06, .05), (.06, .055)], 6), 'gold'); [g.add(tube([(.062 * cos(a), .062 * sin(a), .045), (.085 * cos(a), .085 * sin(a), .22)], .006, 6), 'gold') for a in np.arange(6) * TAU / 6]; g.add(lathe([(.09, .215), (.105, .22), (.10, .24), (.05, .29), (.03, .30), (.035, .32), (0, .345)], 6), 'gold'); g.add(snowbar(.13, .13, .04, 2, 8), 'snow', loc(0, 0, .262)); return g
def yard(root):
    R = random.Random(8); m = Geo(); lm = lantern().mesh('Lantern'); core = Geo().add(tube([(0, 0, .05), (0, 0, .102)], .019, 14), 'shop_wax').mesh('LanternCandle'); gl = Geo().add(lathe([(.063, .052), (.083, .212), (.080, .212), (.060, .052), (.063, .052)], 6), 'shop_lampglass', None, True).mesh('LanternGlass')
    def lamp(M, par, idx): o = put('Lantern', lm, M, par); c = put('LanternCandle', core, None, o); c.pass_index = idx; q = put('LanternGlass', gl, None, o); q.pass_index = idx; burn(loc(0, 0, .108), o, idx, 1.32, idx); return o
    post = Geo(); post.add(lathe([(0, 0), (.12, 0), (.125, .04), (.08, .07), (.075, .16), (.05, .19), (.035, .24), (.03, .60), (.042, .62), (.042, .65), (.026, .67), (.022, 1.18), (.045, 1.20), (.05, 1.24), (0, 1.26)], 20), 'shop_post'); [post.add(lathe([(r, z), (r + .008, z + .01), (r, z + .02)], 20), 'gold') for r, z in ((.077, .12), (.034, .30), (.043, .625), (.047, 1.215))]; [post.add(tube([(0, 0, 1.05), (s * .10, 0, 1.12), (s * .17, 0, 1.08), (s * .15, 0, 1.02)], .008, 6), 'gold') for s in (-1, 1)]; post.add(snowbar(.28, .28, .07, 9, 9), 'snow', loc(0, 0, .03)); post = post.mesh('LampPost')
    for k, (x, y) in enumerate(((-1.25, -2.92), (2.55, -2.72), (-4.55, -2.95))):
        o = put('LampPost', post, loc(x, y, 0), root); lamp(loc(0, 0, 1.24) @ sc(1.15), o, 506 + k * 6); n, a, b, t = swag((-.16, 0, 0), (.16, 0, 0), .05, k, .03); G = Geo(); G.add(join(*n), 'shop_fir'); bow(G, 0, 0, .04, .09); G.make('PostGarland', loc(0, -.02, 1.02) @ rx(rad(90)), o)
    # stacked presents
    pr = [present(s, a, b, k).mesh('BigGift') for k, (s, a, b) in enumerate((((.42, .36, .30), 'ruby_s', 'gold'), ((.34, .34, .38), 'emerald_w', 'gold'), ((.46, .32, .22), 'navy_s', 'gold'), ((.28, .28, .24), 'shop_foil', 'ruby'), ((.24, .24, .32), 'ivory', 'ruby'), ((.30, .26, .20), 'emerald_s', 'ruby')))]; hs = (.30, .38, .22, .24, .32, .20)
    for x, y, L_ in ((2.95, -2.18, [(0, 0, 0, 0, .2), (3, .02, .0, .30, -.3), (1, .42, .06, 0, -.15), (5, .44, .05, .38, .3), (4, -.36, -.12, 0, .5)]), (-2.75, -2.62, [(2, 0, 0, 0, .15), (1, .02, .02, .22, -.2), (3, .02, .0, .60, .4), (0, -.48, .05, 0, -.2), (4, -.46, .04, .30, .2), (5, .42, -.1, 0, .6)]), (.98, -2.62, [(5, 0, 0, 0, .3), (3, .28, .10, 0, -.2)]), (-6.7, -2.6, [(0, 0, 0, 0, .3), (2, .1, .05, .30, -.2), (1, .5, .1, 0, .1)])):
        for k, dx, dy, z, a in L_: put('BigGift', pr[k], loc(x + dx, y + dy, z) @ rz(a), root)
    # barrels, firewood, sledge
    b = Geo()
    for k in range(16): a = TAU * k / 16; b.add(sheet(lambda u, v: ((.17 + .035 * sin(pi * v)) * cos((u - .5) * TAU / 16.6), (.17 + .035 * sin(pi * v)) * sin((u - .5) * TAU / 16.6), v * .48), 2, 8, .02), 'walnut', rz(a))
    [b.add(lathe([(r, z), (r + .008, z), (r + .008, z + .035), (r, z + .035)], 32), 'gold') for r, z in ((.182, .05), (.203, .16), (.203, .29), (.182, .40))]; b.add(disc(.17, .02, .004, 24), 'walnut', loc(0, 0, .44)); b.add(snowbar(.32, .32, .10, 5, 10), 'snow', loc(0, 0, .455)); b = b.mesh('Barrel')
    for x, y, a in ((-5.75, -2.12, 0), (-5.3, -2.24, 1), (3.62, -1.98 + -.02, 2)): put('Barrel', b, loc(x, y, 0) @ rz(a) @ sc(.9), root)
    lg = Geo(); lg.add(tube([(0, -.16, 0), (0, .16, 0)], .045, 12, False, False), 'shop_bark'); [lg.add(move(disc(.0452, .006, .001, 14), loc(0, s * .16, 0) @ rx(rad(90 * -s))), 'shop_grain') for s in (-1, 1)]; lg = lg.mesh('Log')
    for x0, y, n in ((-3.75, -2.02, 7), (5.05, -1.98, 7)):
        for r in range(5):
            for k in range(n - r): put('Log', lg, loc(x0 + (k + r / 2) * .092, y + R.uniform(-.02, .02), .045 + r * .08) @ rz(R.uniform(-.05, .05)) @ ry(R.random() * 6), root)
        q = Geo(); q.add(snowbar(.33, .30, .085, n + int(x0)), 'snow', loc(x0 + .276, y, .392)); [q.add(snowbar(.115, .27, .034, r * 3 + s_), 'snow', loc(x0 + (r / 2 if s_ < 0 else n - 1 - r / 2) * .092 + s_ * .012, y, .072 + r * .08) @ ry(rad(16 * s_))) for r in range(4) for s_ in (-1, 1)]; q.make('LogSnow', None, root)
    s = Geo()
    for k in (-1, 1): s.add(tube([(-.42, k * .16, .02), (.30, k * .16, .02), (.46, k * .16, .07), (.54, k * .16, .18), (.48, k * .16, .26), (.42, k * .16, .22)], .016, 8), 'gold'); [s.add(tube([(x, k * .16, .02), (x, k * .14, .16)], .012, 8), 'gold') for x in (-.3, 0, .26)]
    [s.add(box(.74, .065, .022, .005, (-.02, y, .17)), 'ruby') for y in np.linspace(-.15, .15, 5)]; s.make('Sledge', loc(-3.95, -2.72, 0) @ rz(.35), root); [put('BigGift', pr[k], loc(-3.95, -2.72, .182) @ rz(.35) @ loc(dx, 0, z) @ rz(a) @ sc(.72), root) for k, dx, z, a in ((1, -.18, 0, .1), (2, .14, 0, 1.5), (3, .12, .16, .3))]
    # cobbles, drifts
    st = [];
    for k in range(4): v, f = ball(1., 10); v = v * [.062, .052, .034] * (1 + .12 * np.sin(v @ [3 + k, 5, 2]))[:, None]; st.append(one((v, f), 'shop_cobble', 'x').data); D.objects.remove(D.objects['x'])
    Ms = []; O = L.SHOP
    for j, y in enumerate(np.arange(-3.18, -1.92, .098)):
        for x in np.arange(-6.6, 6.9, .118):
            x_, y_ = x + .059 * (j % 2) + R.uniform(-.01, .01), y + R.uniform(-.01, .01); path = abs(x_) < .75 + .15 * sin(y_ * 5); nn = noise.noise(V((x_ * .9, y_ * 1.3, 4.)))
            if (nn < -.05 and not path) or L.road_dist(np.array(x_ + O[0]), np.array(y_ + O[1])) < .56: continue
            if min(hypot(x_ - q, y_ + 2.06) for q in (-1.74, 1.74)) < .40 or (abs(x_) < .78 and y_ > -2.34): continue
            Ms.append(loc(x_, y_, .004 - (0 if path else .012 * (nn < .1))) @ rz(R.uniform(-.3, .3) + (pi if R.random() < .5 else 0)) @ sc(R.uniform(.88, 1.05)))
    for o in scatter('Cobble', st, Ms): o.parent = root
    def drift(x0, x1, y, h, sd):
        n = int((x1 - x0) / .05)
        def f(u, v):
            x = x0 + (x1 - x0) * u; e = min(u, 1 - u) * (x1 - x0); k = 1 + .5 * noise.noise(V((x * 1.3 + sd, 2., sd))) + .15 * noise.noise(V((x * 6, v * 4, sd))); w = .42 * (1 + .55 * noise.noise(V((x * 1.1, sd, 7.)))); p = (1 - v) ** 1.7 * (1 if v > .04 else 0); return (x, y - v * w * 1.3, h * k * min(1, e / .3) ** .6 * p - .006)
        one(grid(lambda u, v: f(u, 1 - v), n, 14), 'snowdrift', 'Drift', None, root)
    for x0, x1, h, sd in ((-6.7, -2.15, .20, 1), (-1.36, -.62, .17, 2), (.62, 1.36, .15, 3), (2.12, 6.7, .19, 4)): drift(x0, x1, -1.885, h, sd)
    for s in (-1, 1):
        for x in (BAYS[1][0], BAYS[4][0]) if s < 0 else (): pass
def powder(root):
    """Powder that falls from a ledge: three layers of fine grains with different speeds, slowed by the air."""
    ms = []
    for k in range(3):
        R = random.Random(k + 60); g = Geo()
        for j in range(120): q = .0022 + .0075 * R.random() ** 4; x = R.uniform(-1.1, 1.1); g.add(ball(1., 6), 'snow', loc(x, R.gauss(0, .06), R.gauss(0, .11) + .10 * sin(x * 5 + k * 2) + .06 * sin(x * 13 + k)) @ sc(q * R.uniform(.8, 1.2), q, q * .9))
        ms.append(g.mesh('Powder'))
    ev = [(i, t, z, y) for i in range(5) for t, z, y in ((T0[i] + .47, ZH + HG, YH - .22), (T0[i] + .80, ZE, YH - .26), (T0[i] + 1.08, ZE + .04, YH - .20))] + [(1, 22.55, ZE, YH - .26), (2, 22.95, ZH + HG, YH - .22), (3, 23.55, ZH + HG, YH - .22), (4, 24.05, ZH + HG, YH - .22), (3, 24.35, ZE, YH - .26)]
    for n, (i, t, z, y) in enumerate(ev):
        c = (BAYS[i][0] + BAYS[i][1]) / 2; q = (BAYS[i][1] - BAYS[i][0]) / 2.4
        for k in range(3):
            if n >= 15 and k == 1: continue
            v = (1.5, 2.5, 3.7)[k]; f0 = int(t * FPS) + k; f1 = f0 + int((z / v + .22) * FPS) + 2; o = put('Powder', ms[(k + n) % 3], None, root); u = lambda f, f0=f0: max(f - f0, 0) / FPS
            anim(o, lambda f, c=c, q=q, v=v, z=z, y=y, u=u, n=n, k=k: loc(c + .10 * sin(n + u(f) * 2.2), y - .30 * (1 - exp(-3.2 * u(f))) * (1 - .25 * k), z - v * (u(f) - (1 - exp(-7 * u(f))) / 7)) @ rz(pi * (n % 2)) @ sc(q * .97, .7 + .9 * min(u(f), .8), .75 + .8 * min(u(f), .8)), f0, f1); show(o, f0, f1)
def lights(root):
    # night: one low warm light rakes along the front from the left, blue light from behind and above draws the roofs. Windows and lamps stay the brightest things.
    c = V(L.SHOP); area(c + V((-11.5, -5.4, 1.9)), c + V((1.5, -1.6, 1.7)), 1.0, 3.2, 430, (1., .60, .28), 'Key'); area(c + V((8.5, 10.5, 7.5)), c + V((0, 0, 3.2)), 3., 12., 820, (.20, .40, 1.), 'Rim'); area(c + V((-3., 3.5, 13.)), c + V((0, 0, 2.)), 9., 6., 170, (.16, .32, 1.), 'Top')
    for i, (a, b) in enumerate(BAYS): o = bulb(((a + b) / 2, -1.12, 1.52), 0, (1., .58, .24), .07, f'Room{i}', root); glow(o, lambda f, i=i: 300 * flash(f, ROOMLIT[i]), 500, 575); o.visible_camera = o.visible_transmission = False
    sp = area((0, -1.72, 1.55), (0, -2.9, 0), 11.5, .5, 0, (1., .50, .17), 'Spill'); sp.parent = root; glow(sp, lambda f: 150 * ease(f, 508, 534), 500, 560)
    for x, y, e, f0 in ((-1.25, -2.92, 9, 506), (2.55, -2.72, 9, 512)): o = bulb((x, y, 1.42), 0, (1., .56, .20), .05, 'PostLight', root); o.visible_transmission = o.visible_camera = False; glow(o, lambda f, e=e, f0=f0: e * flash(f, f0), 500, 560)
def build():
    materials(); root = put('Shop', None, loc(*L.SHOP)); tray(root); lift = rooms(root); crown(lift, root); ang = {}
    for i, (x0, x1) in enumerate(BAYS):
        t0 = T0[i]; aG = lambda f, t0=t0: rad(90) * lock(sec(f), t0, t0 + .60); aU = lambda f, t0=t0: rad(90) * lock(sec(f), t0 + .36, t0 + .92); aR = lambda f, t0=t0: PITCH * lock(sec(f), t0 + .70, t0 + 1.18); c = (x0 + x1) / 2
        G = ground(i, None, root); anim(G, lambda f, aG=aG, c=c: loc(c, YH, ZH) @ rx(aG(f)), A0, A1); H = put(f'HingeU{i}', None, None, G); anim(H, lambda f, aG=aG, aU=aU: loc(0, HG, -TH) @ rx(aU(f) - aG(f)), A0, A1); U = upper(i, H); J = put(f'HingeR{i}', None, None, H)
        if i == 2: aT = lambda f, t0=t0: rad(90) * lock(sec(f), t0 + .72, t0 + 1.25); anim(J, lambda f, aU=aU, aT=aT: loc(0, HU, 0) @ rx(aT(f) - aU(f)), A0, A1); gable(J); balcony(U, 0, .105, 1.15, .12, 21.45, 532)
        else: anim(J, lambda f, aU=aU, aR=aR: loc(0, HU, 0) @ rx(aR(f) - aU(f)), A0, A1); roofs(i, J, t0)
        if i in (1, 4): balcony(U, 0, .105, .56, .12, 21.35 + i * .06, 520 + i * 5)
    for s in (-1, 1): side(s, root)
    turret(-1.74, -2.06, 20.55, root); turret(1.74, -2.06, 20.75, root); yard(root); powder(root); lights(root)
