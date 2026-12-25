"""Materials by name: mat('gold'). Every one has scratches, smudges, dust and variation. Patterns use object coordinates, so they stick to moving parts.
Metals: gold goldsatin brass brassdark copper steel silver bluesteel iron. Enamel over engraved metal: ruby emerald teal navy ivory iceblue (suffix _r engraves rays from the object's origin, _w waves, _s scales).
Gems and glass: gemruby gememerald gemice glass frost. Soft: snow snowdrift walnut velvet paper wax. Light: warm warm2 candle ember white aqua (emission), win (window with a lit room). Paint for houses: house0..house7."""
import bpy, os, numpy as np
from math import *
from pathlib import Path as FP
D = bpy.data; ROOT = FP(__file__).resolve().parent.parent; TEX = ROOT / 'assets' / 'tex'; AO = int(os.environ.get('AO', '1'))
class S:
    """A node socket with arithmetic."""
    def __init__(s, t, k): s.t, s.k = t, k
    def _m(s, op, *a, clamp=False):
        n = s.t.nodes.new('ShaderNodeMath'); n.operation = op; n.use_clamp = clamp
        for i, x in enumerate((s, *a)): s.t.links.new(x.k, n.inputs[i]) if isinstance(x, S) else setattr(n.inputs[i], 'default_value', x)
        return S(s.t, n.outputs[0])
    def __add__(s, o): return s._m('ADD', o)
    __radd__ = __add__
    def __mul__(s, o): return s._m('MULTIPLY', o)
    __rmul__ = __mul__
    def __sub__(s, o): return s._m('SUBTRACT', o)
    def __rsub__(s, o): return (s * -1) + o
    def __truediv__(s, o): return s._m('DIVIDE', o)
    def __pow__(s, o): return s._m('POWER', o)
    def __gt__(s, o): return s._m('GREATER_THAN', o)
    def __lt__(s, o): return s._m('LESS_THAN', o)
    def sin(s): return s._m('SINE')
    def frac(s): return s._m('FRACT')
    def floor(s): return s._m('FLOOR')
    def abs(s): return s._m('ABSOLUTE')
    def clip(s): return s._m('ADD', 0., clamp=True)
    def step(s, a, b): n = s.t.nodes.new('ShaderNodeMapRange'); n.interpolation_type = 'SMOOTHSTEP'; s.t.links.new(s.k, n.inputs[0]); n.inputs[1].default_value = a; n.inputs[2].default_value = b; return S(s.t, n.outputs[0])
class Tree:
    """Small helper for writing node materials."""
    def __init__(s, nt): s.nt = nt; s.nodes = nt.nodes; s.links = nt.links
    def n(s, kind, **k):
        n = s.nodes.new('ShaderNode' + kind)
        for a, v in k.items(): setattr(n, a, v)
        return n
    def put(s, n, **k):
        for a, v in k.items():
            i = n.inputs[a.replace('_', ' ')]
            if isinstance(v, S): s.links.new(v.k, i)
            elif isinstance(v, (tuple, list)) and len(v) == 3 and i.type == 'RGBA': i.default_value = (*v, 1)
            else: i.default_value = v
        return n
    def out(s, n, i=0): return S(s.nt, n.outputs[i])
    def P(s):
        """Object coordinates, shifted for every object so copies do not look the same."""
        a = s.n('TexCoord'); r = s.n('ObjectInfo'); v = s.n('VectorMath', operation='SCALE'); v.inputs[0].default_value = (17.3, 31.7, 11.9); s.links.new(r.outputs['Random'], v.inputs['Scale']); w = s.n('VectorMath'); s.links.new(a.outputs['Object'], w.inputs[0]); s.links.new(v.outputs[0], w.inputs[1]); return S(s.nt, w.outputs[0])
    def obj(s): return S(s.nt, s.n('TexCoord').outputs['Object'])
    def pos(s): return S(s.nt, s.n('NewGeometry').outputs['Position'])
    def rnd(s): return S(s.nt, s.n('ObjectInfo').outputs['Random'])
    def scale(s, v, k): n = s.n('VectorMath', operation='MULTIPLY'); s.links.new(v.k, n.inputs[0]); n.inputs[1].default_value = (k,) * 3 if np.isscalar(k) else k; return S(s.nt, n.outputs[0])
    def xyz(s, v): n = s.n('SeparateXYZ'); s.links.new(v.k, n.inputs[0]); return [S(s.nt, q) for q in n.outputs]
    def nt_add(s, a, b, k):
        """a + b * k for colours."""
        n = s.n('VectorMath', operation='SCALE'); s.links.new(b.k, n.inputs[0]); s.links.new(k.k, n.inputs['Scale']); m = s.n('VectorMath', operation='ADD'); s.links.new(a.k, m.inputs[0]); s.links.new(n.outputs[0], m.inputs[1]); return S(s.nt, m.outputs[0])
    def vec(s, *a):
        n = s.n('CombineXYZ')
        for i, x in enumerate(a): s.links.new(x.k, n.inputs[i]) if isinstance(x, S) else setattr(n.inputs[i], 'default_value', x)
        return S(s.nt, n.outputs[0])
    def noise(s, v, k=1., d=3., r=.55, dist=0.): n = s.n('TexNoise'); s.put(n, Vector=v, Scale=k, Detail=d, Roughness=r, Distortion=dist); return S(s.nt, n.outputs[0])
    def voro(s, v, k=1., feature='F1', out='Distance'): n = s.n('TexVoronoi', feature=feature); s.put(n, Vector=v, Scale=k); return S(s.nt, n.outputs[out])
    def mix(s, f, a, b):
        n = s.n('Mix', data_type='RGBA')
        for i, x in ((0, f), (6, a), (7, b)):
            if isinstance(x, S): s.links.new(x.k, n.inputs[i])
            else: n.inputs[i].default_value = x if np.isscalar(x) else (*x, 1)[:4]
        return S(s.nt, n.outputs[2])
    def bump(s, h, dist, strength=1., normal=None): n = s.n('Bump'); s.put(n, Height=h, Distance=dist, Strength=strength); s.links.new(normal.k, n.inputs['Normal']) if normal else None; return S(s.nt, n.outputs[0])
    def tex(s, file, v, k=1., color=False):
        """Photographed map, projected from all sides."""
        n = s.n('TexImage', projection='BOX', projection_blend=.3); im = D.images.get(file) or D.images.load(str(TEX / file)); im.colorspace_settings.name = 'sRGB' if color else 'Non-Color'; n.image = im; s.links.new(s.scale(v, k).k, n.inputs[0]); return S(s.nt, n.outputs[0])
    def ao(s, d=.06): n = s.n('AmbientOcclusion', samples=3, only_local=True); n.inputs['Distance'].default_value = d; return S(s.nt, n.outputs['AO'])
    def facing(s, b=.5): n = s.n('LayerWeight'); n.inputs[0].default_value = b; return S(s.nt, n.outputs['Facing'])
AIR = [None]
def air():
    """Night haze between the camera and far things. look.py drives its two distances."""
    g = D.node_groups.get('Air')
    if g: return g
    g = D.node_groups.new('Air', 'ShaderNodeTree'); g.interface.new_socket('Shader', in_out='INPUT', socket_type='NodeSocketShader'); g.interface.new_socket('Shader', in_out='OUTPUT', socket_type='NodeSocketShader'); t = Tree(g); i, o = g.nodes.new('NodeGroupInput'), g.nodes.new('NodeGroupOutput')
    a, b = t.n('Value'), t.n('Value'); a.name, b.name = 'Start', 'Depth'; a.outputs[0].default_value, b.outputs[0].default_value = 9, 34; d = S(g, t.n('CameraData').outputs['View Distance']); x = ((d - S(g, a.outputs[0]))._m('MAXIMUM', 0.) / S(g, b.outputs[0])) * -1; f = (1 - x._m('EXPONENT')) * S(g, t.n('LightPath').outputs['Is Camera Ray'])
    z = t.xyz(t.pos())[2]; e = t.n('Emission'); t.put(e, Color=t.mix(z.step(0., 9.), (.010, .026, .052), (.0035, .010, .030)), Strength=1.); m = t.n('MixShader'); g.links.new(f.k, m.inputs[0]); g.links.new(i.outputs[0], m.inputs[1]); g.links.new(e.outputs[0], m.inputs[2]); g.links.new(m.outputs[0], o.inputs[0]); return g
def new(name, fn, haze=True):
    """fn(t) returns a shader node. Adds the haze and the output."""
    m = D.materials.new(name); m.use_nodes = True; m.node_tree.nodes.clear(); t = Tree(m.node_tree); sh = fn(t); o = t.n('OutputMaterial')
    if haze: g = t.nodes.new('ShaderNodeGroup'); g.node_tree = air(); t.links.new(sh.outputs[0], g.inputs[0]); sh = g
    t.links.new(sh.outputs[0], o.inputs['Surface']); return m
def pbr(t, **k): return t.put(t.n('BsdfPrincipled'), **k)
def wear(t, p, rough, k=1.):
    """Roughness and height of a handled surface: smudges, fingerprints, hair scratches."""
    sm = t.noise(p, 1.7, 4, .6).step(.35, .75); fp = t.tex('fingerprints.jpg', p, .55 * k); sr = t.tex('scratches.jpg', p, .8 * k); fine = t.noise(t.scale(p, (90 * k, 9 * k, 14 * k)), 1., 2, .7)
    r = (rough + sm * .10 + fp * .16 + sr * .22 + (fine - .5) * .10).clip(); return r, fine * .35 - sr * 1.0 + sm * .1
def metal(col, col2, rough=.2, k=1., bump=.0016, dirt=.75):
    def f(t):
        p = t.P(); r, h = wear(t, p, rough, k); c = t.mix(t.noise(p, 2.3 * k, 3).step(.3, .7), col, col2)
        if AO: c = t.mix(t.ao(.05).step(.25, .95), tuple(q * (1 - dirt) * .45 for q in col2), c); r = r + (1 - t.ao(.05).step(.2, .9)) * .3
        return pbr(t, Base_Color=c, Metallic=1., Roughness=r, Normal=t.bump(h, bump, .8))
    return f
def pattern(t, kind, k):
    """Height of an engraved guilloche pattern, 0 to 1."""
    p = t.obj(); x, y, z = t.xyz(p); r = (x * x + y * y)._m('SQRT'); a = y._m('ARCTAN2', x)
    if kind == 'r': return ((a * (24 * k) + (r * 22 * k).sin() * .9).sin() * .5 + .5)
    if kind == 'w': return (((x + y * .02) * 60 * k + ((y * 34 * k).sin() + (z * 34 * k).sin()) * 1.2).sin() * .5 + .5)
    if kind == 's': u = y * 13 * k; row = u.floor(); q = ((x * 13 * k + row * .5).frac() - .5); w = u.frac(); return ((q * q * 4 + (w - 1) * (w - 1))._m('SQRT') * 14).sin() * .5 + .5
    return t.noise(p, 40 * k, 2)
def enamel(col, deep, kind='r', k=1., rough=.28, depth=.006):
    """Clear glass enamel over engraved metal: the engraving moves the light below, the coat above stays smooth and carries its own scratches."""
    def f(t):
        p = t.P(); r, h = wear(t, p, .025, k); e = pattern(t, kind, k); c = t.mix(e * .55 + t.noise(p, 3 * k, 3).step(.3, .75) * .45, deep, col)
        if AO: c = t.mix(t.ao(.05).step(.15, .8), tuple(q * .25 for q in deep), c)
        return pbr(t, Base_Color=c, Metallic=.92, Roughness=rough, Normal=t.bump(e, depth / k, .9), Coat_Weight=1., Coat_IOR=1.55, Coat_Roughness=(r * .8).clip(), Coat_Normal=t.bump(h, .0012, .5))
    return f
def gem(col, ior=1.7, glowc=.10, rough=.0):
    def f(t): return pbr(t, Base_Color=col, Transmission_Weight=1., Roughness=rough, IOR=ior, Emission_Color=col, Emission_Strength=glowc, Coat_Weight=.4, Coat_Roughness=.02)
    return f
def snow(t, drift=False):
    """Fine grains on soft shapes, blue light under the surface and in the hollows, single crystals that flash. Close grains fade out with distance."""
    p = t.obj() if not drift else t.pos(); dist = S(t.nt, t.n('CameraData').outputs['View Distance']); near = 1 - dist.step(3., 16.); soft_ = t.noise(p, 3.2, 3, .5); g = t.noise(p, 70, 4, .7); v = t.voro(p, 230); h = g * .55 + v * .5 * near
    nb = t.bump(h, .012, .55, t.bump(soft_, .05, .45)); col = t.mix(soft_.step(.3, .7), (.80, .88, .98), (.95, .97, 1.)); col = t.mix(g.step(.30, .55), (.70, .82, .98), col)
    b = pbr(t, Base_Color=col, Roughness=.58, Subsurface_Weight=.55, Subsurface_Radius=(.035, .075, .15), Subsurface_Scale=1., Specular_IOR_Level=.30, Normal=nb, Sheen_Weight=.10); b.subsurface_method = 'BURLEY'
    if AO: hol = 1 - t.ao(.16).step(.25, 1.); b.inputs['Emission Color'].default_value = (.05, .20, .62, 1); t.links.new((hol * .11).k, b.inputs['Emission Strength'])      # hollows glow blue, as in real snow
    out = b
    for sc_, lim, amt in ((260., .955, .75), (105., .982, .6)):      # crystals in two sizes, each with its own direction
        vc = t.n('TexVoronoi'); t.put(vc, Vector=p, Scale=sc_); cc = S(t.nt, vc.outputs['Color']); hx, hy, hz = t.xyz(cc); core = 1 - S(t.nt, vc.outputs['Distance']).step(.18, .42); add = t.n('VectorMath', operation='MULTIPLY_ADD'); t.links.new(cc.k, add.inputs[0]); add.inputs[1].default_value = (2., 2., 2.); add.inputs[2].default_value = (-1., -1., -1.); sm = t.n('VectorMath'); t.links.new(add.outputs[0], sm.inputs[0]); t.links.new(nb.k, sm.inputs[1]); nn = t.n('VectorMath', operation='NORMALIZE'); t.links.new(sm.outputs[0], nn.inputs[0])
        gl = t.n('BsdfGlossy'); t.put(gl, Color=(1, 1, 1), Roughness=.10, Normal=S(t.nt, nn.outputs[0])); m = t.n('MixShader'); t.links.new(((hx > lim) * core * amt * (1 - dist.step(3., 13.))).k, m.inputs[0]); t.links.new(out.outputs[0], m.inputs[1]); t.links.new(gl.outputs[0], m.inputs[2]); out = m
    return out
def light(col, e, var=0.):
    def f(t):
        x = t.n('Emission'); s = e if not var else (1 - t.rnd() * var) * e; t.put(x, Color=col, Strength=s); return x
    return f
def window(t):
    """Lit room behind a pane: bright low in the middle, darker to the edges, a curtain and a few windows dark. Uses generated coordinates of the pane's own object, so it also works on thousands of houses."""
    p = t.P(); r = t.rnd(); n = t.noise(p, 7., 2); q = t.noise(p, 2.1, 1); c = t.mix(n.step(.35, .7), (1., .30, .055), (1., .62, .22)); e = (n.step(.25, .75) * 1.0 + .35) * (q.step(.34, .42) * .97 + .03) * (3.2 + r * 5.); b = pbr(t, Base_Color=(.02, .02, .025), Roughness=.08, Emission_Color=c, Emission_Strength=e, Specular_IOR_Level=.6); return b
def globe(t):
    """Frosted glass lamp: a hot filament in the middle, amber towards the rim. No plain white ball."""
    f = t.facing(.5); x = t.n('Emission'); r = t.rnd(); t.put(x, Color=t.mix(f.step(.15, .85), (1., .60, .24), (1., .27, .035)), Strength=(1 - f.step(.05, .8)) * 9.5 + 1.5 + r * 1.); return x
def flame(t):
    """Candle flame about .1 high in object space: blue foot, dark wick zone, bright yellow body, orange tip, soft rim."""
    x, y, z = t.xyz(t.obj()); u = z * 9.8; f = t.facing(.5); e = t.n('Emission'); c = t.mix(u.step(.35, .95), (1., .60, .20), (1., .30, .03)); c = t.mix(u.step(.06, .26), (.05, .20, 1.), c); k = u.step(.10, .42) * 13. + .9; t.put(e, Color=c, Strength=k); tr = t.n('BsdfTransparent'); m = t.n('MixShader'); t.links.new((f.step(.35, .95) * .85 + (1 - u.step(.0, .22)) * .10).clip().k, m.inputs[0]); t.links.new(e.outputs[0], m.inputs[1]); t.links.new(tr.outputs[0], m.inputs[2]); return m
def room(t):
    """A real room behind the pane, calculated from the view direction: back wall with shelves, floor, a lamp, curtains, sometimes a figure. The pane needs the attributes wu (place on the pane x, z and a random number), wt (its direction along the wall) and ws (half width, half height)."""
    at = lambda n: (lambda q: S(t.nt, q.outputs['Vector']))(t.n('Attribute', attribute_name=n)); u, v, rid = t.xyz(at('wu')); T_ = at('wt'); tx, ty, _ = t.xyz(T_); hw, hh, _ = t.xyz(at('ws')); r = ((rid * 7.13 + t.rnd() * 13.7).frac()); r2 = (r * 57.3).frac(); r3 = (r * 91.7).frac(); r4 = (r * 33.1).frac(); r5 = (r * 17.9).frac()
    vt = t.n('VectorTransform', vector_type='VECTOR', convert_from='WORLD', convert_to='OBJECT'); t.links.new(t.n('NewGeometry').outputs['Incoming'], vt.inputs[0]); ix, iy, iz = t.xyz(S(t.nt, vt.outputs[0])); dx = (ix * tx + iy * ty) * -1 + 1e-5; dn = (ix * ty - iy * tx)._m('MAXIMUM', .03); dz = iz * -1 + 1e-5
    A, Zt, Zb, DP = .15, .10, -.11, .20; tb = dn._m('POWER', -1.) * DP; tw = (dx._m('SIGN') * A - u) / dx; tz = ((dz > 0) * (Zt - Zb) + Zb - v) / dz; k = tb._m('MINIMUM', tw)._m('MINIMUM', tz); hx, hz, hn = u + dx * k, v + dz * k, dn * k; back = 1 - (tb - k > 1e-4)
    lx, lz, ln = (r2 - .5) * .13, .045, .11; q = lambda a, b_: (a - b_) * (a - b_); d2 = q(hx, lx) + q(hz, lz) + q(hn, ln); lit = (d2 + .0035)._m('POWER', -1.) * .010
    wall = t.mix(r3.step(.3, .34), t.mix(r3.step(.62, .66), (.85, .42, .20), (.50, .13, .08)), (.30, .42, .26)); vo = t.n('TexVoronoi'); t.put(vo, Vector=t.vec(hx * 30 + r * 40, (hz * 21).floor(), r * 9), Scale=1.); fz = (hz * 21).frac(); fx = (hx * 30 + r * 40).frac(); obj_ = back * (fz > .10) * (fz < S(t.nt, vo.outputs['Distance']) * .4 + .52) * (fx > .12); board = back * (fz < .10)
    c = t.mix(obj_, wall, S(t.nt, vo.outputs['Color'])); c = t.mix(board, c, (.10, .04, .02)); c = t.mix((1 - back) * (dz < 0) * (tz - k < 1e-4), c, (.30, .13, .05))
    e = lit * 1.; L2 = dx * dx + dn * dn + dz * dz; tl = ((lx - u) * dx + (dz * lz - v * dz) + dn * ln) / L2; m2 = q(u + dx * tl, lx) + q(v + dz * tl, lz) + q(dn * tl, ln); core = (m2 * -9000.)._m('EXPONENT') * 2.6 + (m2 * -900.)._m('EXPONENT') * .5
    s_ = dn._m('POWER', -1.) * .05; px, pz = u + dx * s_, v + dz * s_; sx = (r4 - .5) * .05; fig = ((q(px, sx) * 4600. + q(pz, -.045) * 420. < 1) + (q(px, sx) + q(pz, .012) < .00016)).clip() * (r5 > .68)
    e = e * (1 - fig * .90); core = core * (1 - fig * .9); un = (u / hw).abs(); cut = r4 * .5 + .42 + (v / hh) * (v / hh) * .16; cur = (un > cut) * (r2 > .25); fold = (u * 520. + (v * 60).sin() * .4).sin() * .32 + .68; cc = t.mix(r5.step(.45, .5), (.62, .05, .04), (.85, .62, .36))
    on = (r3 > .16); br = r5 * 1.1 + .55; warm_ = t.mix(r2, (1., .47, .15), (1., .60, .27)); col = t.n('MixRGB', blend_type='MULTIPLY'); col.inputs[0].default_value = 1.; t.links.new(c.k, col.inputs[1]); t.links.new(warm_.k, col.inputs[2]); inside = S(t.nt, col.outputs[0]); inside = t.nt_add(t.scale(inside, 0.), inside, e); lampc = t.mix(.0, (1., .66, .30), (1., .66, .30)); inside = t.nt_add(inside, lampc, core)
    cf = t.n('MixRGB', blend_type='MULTIPLY'); cf.inputs[0].default_value = 1.; t.links.new(cc.k, cf.inputs[1]); t.links.new(warm_.k, cf.inputs[2]); curt = t.nt_add(t.scale(S(t.nt, cf.outputs[0]), 0.), S(t.nt, cf.outputs[0]), fold * .55); full = t.mix(cur, inside, curt)
    rim = ((u / hw).abs()._m('MAXIMUM', (v / hh).abs()) + t.noise(t.obj(), 60, 3) * .35).step(.98, 1.22); st = on * br * 3.4 * (1 - rim * .75) + .02; bo = t.n('Value'); bo.name = 'Streets'; bo.outputs[0].default_value = 1.
    return pbr(t, Base_Color=t.mix(rim, (.015, .017, .022), (.70, .80, .92)), Roughness=rim * .5 + .05, Emission_Color=full, Emission_Strength=st * S(t.nt, bo.outputs[0]), Specular_IOR_Level=.6)
def string_light(col, k=6.5):
    """Tiny bulb on a string. The Streets value makes it stronger when the camera is high above the map."""
    def f(t): bo = t.n('Value'); bo.name = 'Streets'; bo.outputs[0].default_value = 1.; x = t.n('Emission'); t.put(x, Color=col, Strength=((1 - t.facing(.5).step(.1, .9)) * k + k * .25) * S(t.nt, bo.outputs[0])); return x
    return f
def paint(c1, c2):
    def f(t):
        p = t.P(); r, h = wear(t, p, .38, 1.); n = t.noise(p, 5., 4, .65); c = t.mix(n.step(.35, .7), c1, c2); c = t.mix((t.ao(.08).step(.2, .9) if AO else 1.), tuple(q * .25 for q in c2), c); return pbr(t, Base_Color=c, Roughness=r, Coat_Weight=.35, Coat_Roughness=.15, Normal=t.bump(t.noise(p, 26., 4) * .6 + h * .3, .006, .6))
    return f
def card(t):
    """Black card beside the camera. It hides a studio lamp of the HDRI from the glass bauble."""
    x = t.n('Emission'); t.put(x, Color=(.35, .45, .80), Strength=.018); return x
def walnut(t): p = t.P(); q = t.scale(p, (.35, .35, .35)); c = t.tex('black_walnut_veneer_01_diff.jpg', p, .22, True); r = t.tex('black_walnut_veneer_01_rough.jpg', p, .22); return pbr(t, Base_Color=t.mix(.35, t.mix(.6, c, (.03, .008, .003)), (.035, .010, .004)), Roughness=(r * .5 + .08).clip(), Coat_Weight=.6, Coat_Roughness=.12, Normal=t.bump(r, .004, .5))
def frost(t): p = t.obj(); n = t.noise(p, 9, 5, .7); v = t.voro(p, 14, 'DISTANCE_TO_EDGE').step(0., .06); return pbr(t, Base_Color=t.mix(n.step(.3, .7), (.45, .78, .95), (.88, .97, 1.)), Transmission_Weight=.75, Roughness=(n * .45 + .02).clip(), IOR=1.31, Normal=t.bump(n * .6 + v * .5, .012, .7), Emission_Color=(.25, .62, 1.), Emission_Strength=.05, Coat_Weight=.5, Coat_Roughness=.05)
def soft(col, rough=.6, sss=0., sheen=0.):
    def f(t): p = t.P(); n = t.noise(p, 22, 4, .6); return pbr(t, Base_Color=t.mix(n, tuple(q * .72 for q in col), col), Roughness=rough, Subsurface_Weight=sss, Subsurface_Radius=(.05, .03, .02), Subsurface_Scale=1., Sheen_Weight=sheen, Normal=t.bump(n, .006, .6))
    return f
LIB = dict(
    gold=metal((1., .66, .26), (.93, .50, .15), .15), goldsatin=metal((1., .64, .26), (.88, .47, .15), .34), brass=metal((.80, .50, .17), (.62, .33, .09), .24), brassdark=metal((.42, .24, .08), (.22, .11, .035), .34), copper=metal((.93, .40, .20), (.72, .24, .10), .22), steel=metal((.60, .63, .67), (.42, .45, .50), .22), silver=metal((.93, .94, .96), (.76, .80, .86), .14), bluesteel=metal((.035, .10, .42), (.05, .05, .24), .18), iron=metal((.11, .12, .14), (.05, .055, .07), .38),
    ruby=enamel((.74, .012, .018), (.24, .0, .008)), ruby_w=enamel((.74, .012, .018), (.24, .0, .008), 'w'), ruby_s=enamel((.74, .012, .018), (.24, .0, .008), 's'), emerald=enamel((.012, .42, .14), (.0, .10, .04)), emerald_w=enamel((.012, .42, .14), (.0, .10, .04), 'w'), emerald_s=enamel((.012, .42, .14), (.0, .10, .04), 's'),
    teal=enamel((.01, .30, .36), (.0, .06, .10)), teal_w=enamel((.01, .30, .36), (.0, .06, .10), 'w'), navy=enamel((.018, .07, .30), (.004, .014, .075)), navy_w=enamel((.018, .07, .30), (.004, .014, .075), 'w'), navy_s=enamel((.018, .07, .30), (.004, .014, .075), 's'), ivory=enamel((.90, .84, .70), (.70, .60, .44), 'n', 1., .35, .001), iceblue=enamel((.40, .72, .92), (.12, .34, .60)), iceblue_w=enamel((.40, .72, .92), (.12, .34, .60), 'w'),
    gemruby=gem((.92, .01, .03)), gememerald=gem((.01, .75, .22)), gemice=gem((.62, .88, 1.), 1.45, .04), glass=gem((1, 1, 1), 1.45, 0.), frost=frost,
    card=card, snow=snow, snowdrift=lambda t: snow(t, True), walnut=walnut, velvet=soft((.05, .004, .012), .9, 0, 1.), paper=soft((.86, .78, .62), .7, .1), wax=soft((.95, .86, .70), .45, .6), pearl=soft((.95, .90, .86), .16, .4), leather=soft((.22, .05, .02), .5), black=soft((.012, .012, .016), .35),
    warm=light((1., .50, .15), 9., .4), warm2=globe, candle=flame, room=room, eave0=string_light((1., .45, .11)), eave1=string_light((1., .06, .03)), eave2=string_light((.08, 1., .25)), eave3=string_light((.12, .45, 1.)), ember=light((1., .22, .03), 12.), white=light((1., .93, .82), 14.), aqua=light((.20, .75, 1.), 5.), roadglow=light((1., .52, .14), 2.6), win=window)
for i, (a, b) in enumerate((((.60, .10, .06), (.42, .05, .03)), ((.80, .62, .38), (.62, .42, .22)), ((.10, .26, .34), (.05, .15, .22)), ((.86, .80, .70), (.66, .58, .48)), ((.14, .30, .16), (.07, .17, .09)), ((.72, .34, .12), (.52, .20, .06)), ((.20, .20, .42), (.10, .10, .26)), ((.55, .30, .24), (.36, .16, .12)))): LIB[f'house{i}'] = paint(a, b)
NOHAZE = ('glass',)
def mat(name):
    m = D.materials.get(name)
    if m: return m
    return new(name, LIB[name], name not in NOHAZE)
