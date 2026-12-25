"""Procedural bake materials. Every material ends in: base colour, roughness, metal, height (mm) -> switched to the pass being baked."""
import bpy, math, os
from hand import T
SRC = {'P': 'position'}
class N:
    """Tiny node-graph helper: floats and sockets mix freely."""
    def __init__(s, m): s.m = m; m.use_nodes = True; s.t = m.node_tree; s.t.nodes.clear(); s.c = {}
    def n(s, typ, **k):
        x = s.t.nodes.new(typ)
        for a, b in k.items(): setattr(x, a, b)
        return x
    def set(s, sock, v):
        if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, sock)
        elif isinstance(v, (tuple, list)): sock.default_value = tuple(v)+((1,) if len(v) == 3 and len(sock.default_value) == 4 else ())
        else:
            try: sock.default_value = v
            except TypeError: sock.default_value = (v,)*len(sock.default_value)
    def m_(s, op, a, b=0., c=None, clamp=False):
        x = s.n('ShaderNodeMath', operation=op, use_clamp=clamp); s.set(x.inputs[0], a); s.set(x.inputs[1], b)
        if c is not None: s.set(x.inputs[2], c)
        return x.outputs[0]
    def add(s, a, b): return s.m_('ADD', a, b)
    def sub(s, a, b): return s.m_('SUBTRACT', a, b)
    def mul(s, a, b, clamp=False): return s.m_('MULTIPLY', a, b, clamp=clamp)
    def pw(s, a, b): return s.m_('POWER', a, b)
    def mx(s, a, b): return s.m_('MAXIMUM', a, b)
    def st(s, a, b, x):
        r = s.n('ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); s.set(r.inputs[0], x); s.set(r.inputs[1], a); s.set(r.inputs[2], b); return r.outputs[0]
    def lin(s, a, b, c, d, x): r = s.n('ShaderNodeMapRange'); s.set(r.inputs[0], x); [s.set(r.inputs[i+1], v) for i, v in enumerate((a, b, c, d))]; return r.outputs[0]
    def col(s, f, a, b, mode='MIX'):
        x = s.n('ShaderNodeMix', data_type='RGBA', blend_type=mode); s.set(x.inputs[0], f); s.set(x.inputs[6], a); s.set(x.inputs[7], b); return x.outputs[2]
    def P(s):
        if 'P' not in s.c:
            g = s.n('ShaderNodeNewGeometry'); v = s.n('ShaderNodeVectorMath', operation='SCALE'); s.t.links.new(g.outputs['Position'], v.inputs[0]); v.inputs[3].default_value = 1000; s.c['P'] = v.outputs[0]; s.c['G'] = g
        return s.c['P']
    def noise(s, mm, detail=3, rough=.55, stretch=(1, 1, 1), off=0., dist=0.):
        v = s.n('ShaderNodeVectorMath', operation='MULTIPLY_ADD'); s.t.links.new(s.P(), v.inputs[0]); v.inputs[1].default_value = [k/mm for k in stretch]; v.inputs[2].default_value = (off, off*1.7, off*.6)
        x = s.n('ShaderNodeTexNoise'); s.t.links.new(v.outputs[0], x.inputs['Vector']); x.inputs['Scale'].default_value = 1; x.inputs['Detail'].default_value = detail; x.inputs['Roughness'].default_value = rough; x.inputs['Distortion'].default_value = dist; return x.outputs[0]
    def ao(s, mm, inside=False, k=12, only=False):
        x = s.n('ShaderNodeAmbientOcclusion', inside=inside, samples=k, only_local=only); x.inputs['Distance'].default_value = mm*.001; return x.outputs['AO']
    def attr(s, n): x = s.n('ShaderNodeAttribute', attribute_name=n); return x.outputs['Fac']
    def decal(s):
        if 'D' not in s.c:
            u = s.n('ShaderNodeUVMap', uv_map='decal'); im = bpy.data.images.get('decals.png') or bpy.data.images.load(T+'decals.png'); im.colorspace_settings.name = 'Non-Color'; im.alpha_mode = 'CHANNEL_PACKED'
            x = s.n('ShaderNodeTexImage', image=im, interpolation='Linear'); s.t.links.new(u.outputs[0], x.inputs[0]); c = s.n('ShaderNodeSeparateColor'); s.t.links.new(x.outputs[0], c.inputs[0])
            # (0,0) is the blank corner: height there is 128
            s.c['D'] = (c.outputs[0], c.outputs[1], s.lin(0, .502, -1, 0, c.outputs[2]), x.outputs[1])
        return s.c['D']
    def hair(s, mm, off, w=.012, stretch=(1, 1, 1), cover=.55):
        """Hairline scratches: thin iso-lines of a slow noise, broken up."""
        a = s.noise(mm, 1.2, .4, stretch, off, .6); l = s.sub(1., s.st(0., w, s.m_('ABSOLUTE', s.sub(a, .5)))); return s.mul(l, s.st(cover, cover+.1, s.noise(mm*.55, 2, .5, (1, 1, 1), off+7)))
    def out(s, base, rough, metal, h, bevel=.35, emit=None):
        """h in mm."""
        L = s.t.links.new; b = s.n('ShaderNodeBsdfPrincipled'); s.set(b.inputs['Base Color'], base); s.set(b.inputs['Roughness'], rough); s.set(b.inputs['Metallic'], metal)
        bv = s.n('ShaderNodeBevel', samples=8); bv.inputs[0].default_value = bevel*.001; nn = bv.outputs[0]
        bp = s.n('ShaderNodeBump'); bp.inputs['Distance'].default_value = .001; bp.inputs['Strength'].default_value = 1.; s.set(bp.inputs['Height'], h)
        if bevel > 0: L(nn, bp.inputs['Normal'])
        L(bp.outputs[0], b.inputs['Normal'])
        o = s.n('ShaderNodeOutputMaterial', name='OUT'); L(b.outputs[0], o.inputs[0])
        e1 = s.n('ShaderNodeEmission', name='E_BASE'); s.set(e1.inputs[0], base)
        cc = s.n('ShaderNodeCombineColor'); a1 = s.ao(60, k=16); a2 = s.ao(9, k=12); s.set(cc.inputs[0], s.mul(s.lin(0, 1, .12, 1, a1), s.lin(0, 1, .35, 1, a2))); s.set(cc.inputs[1], rough); s.set(cc.inputs[2], metal); e2 = s.n('ShaderNodeEmission', name='E_ORM'); L(cc.outputs[0], e2.inputs[0]); b.name = 'BSDF'
        s.m['done'] = 1

def set_pass(p):
    for m in bpy.data.materials:
        if m.get('done'): t = m.node_tree; t.links.new(t.nodes[{'BASE': 'E_BASE', 'ORM': 'E_ORM', 'NRM': 'BSDF', 'LOOK': 'BSDF'}[p]].outputs[0], t.nodes['OUT'].inputs[0])

INK = (.018, .020, .026); TEAL = (.0, .098, .112)
def common(g, cav=7., edg=1.3):
    cv = g.sub(1., g.ao(cav)); ed = g.sub(1., g.ao(edg, True, 14)); return cv, g.st(.18, .62, ed), ed

def ceramic(name, dec=True, white=(.80, .755, .665)):
    g = N(bpy.data.materials[name]); cv, e, e0 = common(g, 7., 2.3); big = g.noise(34, 2); med = g.noise(5.5, 4, .62); fine = g.noise(1.3, 3, .6)
    base = g.col(g.st(.35, .7, big), white, tuple(c*k for c, k in zip(white, (.93, .93, .90))))
    v = g.n('ShaderNodeTexVoronoi', feature='DISTANCE_TO_EDGE'); w = g.n('ShaderNodeVectorMath', operation='MULTIPLY_ADD'); g.t.links.new(g.P(), w.inputs[0]); w.inputs[1].default_value = (1/7.5,)*3; nv = g.n('ShaderNodeTexNoise'); nv.inputs['Scale'].default_value = 90; g.t.links.new(g.c['G'].outputs['Position'], nv.inputs['Vector']); sc = g.n('ShaderNodeVectorMath', operation='SCALE'); g.t.links.new(nv.outputs[1], sc.inputs[0]); sc.inputs[3].default_value = .55; g.t.links.new(sc.outputs[0], w.inputs[2]); g.t.links.new(w.outputs[0], v.inputs['Vector']); v.inputs['Scale'].default_value = 1
    crz = g.mul(g.sub(1., g.st(.006, .022, v.outputs[0])), g.st(.44, .66, g.noise(26, 3, .6, off=3)))          # crazing in the glaze
    base = g.col(g.mul(crz, .42), base, (.38, .30, .21))
    thin = g.mul(e, g.st(.25, .7, med)); base = g.col(g.mul(thin, .42), base, (.60, .47, .32))                  # glaze runs thin on edges
    chip = g.mul(g.st(.17, .22, g.mul(e0, g.st(.47, .66, g.noise(3.0, 4, .68, off=11)))), g.st(.47, .52, g.noise(15, 2, .5, off=5))); chip = g.mx(chip, g.st(.742, .752, g.noise(3.1, 2, .55, off=51)))
    rimc = g.sub(g.st(.10, .20, g.mul(e0, g.st(.47, .66, g.noise(3.0, 4, .68, off=11)))), chip); base = g.col(g.mul(g.mul(rimc, .35, True), g.st(.47, .52, g.noise(15, 2, .5, off=5))), base, (.42, .33, .23)); base = g.col(chip, base, g.col(fine, (.225, .175, .125), (.36, .29, .215)))
    dirt = g.mul(g.st(.12, .85, cv), g.lin(.3, .7, .45, 1., med), True); film = g.mul(g.st(.50, .72, g.noise(21, 5, .68, (1, .45, 1.4), 9)), .24)
    base = g.col(g.mx(g.mul(dirt, .95), film), base, (.135, .105, .075), 'MULTIPLY'); base = g.col(g.mul(g.st(.35, .9, cv), .72), base, (.055, .046, .036))
    scr = g.mul(g.mx(g.hair(16, 1.3, .006, (1, .3, 1)), g.hair(11, 4.1, .006, (.4, 1, 1.4))), .55); base = g.col(g.mul(scr, .28), base, (.34, .29, .23))
    r = g.lin(.3, .7, .10, .19, big); r = g.add(r, g.mul(g.st(.46, .7, g.noise(13, 4, .62, (1, .5, 1), 21)), .13)); r = g.add(r, g.mul(dirt, .34)); r = g.add(r, g.mul(scr, .2)); h = g.mul(g.noise(9, 2, .4), .05); h = g.sub(h, g.mul(chip, .22)); h = g.sub(h, g.mul(scr, .015)); h = g.sub(h, g.mul(crz, .012))
    if dec:
        k, t, eg, sm = g.decal(); wear = g.mul(g.st(.30, .36, g.noise(2.0, 4, .72, off=31)), g.lin(.3, .7, .82, 1., g.noise(.7, 2, .6, off=33))); k, t = g.mul(k, wear), g.mul(t, wear); base = g.col(g.mul(k, .94), base, INK); base = g.col(t, base, TEAL)
        base = g.col(g.mul(g.mul(eg, -1.), .8, True), base, (.12, .10, .08)); h = g.add(h, g.mul(eg, .42)); r = g.add(r, g.mul(g.mx(k, t), .22)); r = g.add(r, g.mul(sm, .34)); base = g.col(g.mul(sm, .10), base, (.45, .38, .30), 'MULTIPLY')
    r = g.m_('MAXIMUM', r, g.mul(chip, .82)); g.out(base, g.m_('MINIMUM', r, .92), 0., h, .5)

def metal(name, a, b, worn, r0, r1, rworn, brush=(1, .06, 1), pat=None, dec=False, paint=0.):
    g = N(bpy.data.materials[name]); cv, e, e0 = common(g); big = g.noise(24, 3, .6); med = g.noise(4.5, 4, .65); br = g.noise(.42, 2, .7, brush, 2.)
    base = g.col(g.st(.3, .7, big), a, b); base = g.col(g.mul(g.st(.52, .74, med), .35), base, tuple(c*.66 for c in a))
    if pat: p = g.mul(g.st(.25, .8, cv), g.st(.40, .62, g.noise(7, 4, .65, off=13)), True); base = g.col(g.mul(p, .62), base, pat)
    dirt = g.mul(g.st(.15, .9, cv), g.lin(.3, .7, .55, 1., med), True); base = g.col(g.mul(dirt, .78), base, (.055, .042, .032))
    w = g.mul(g.st(.10, .55, e), g.st(.36, .60, g.noise(6, 4, .68, off=17)), True); wf = g.mul(g.st(.18, .30, g.mul(e0, g.st(.45, .7, g.noise(2.1, 3, .7, off=23)))), 1.) ; w = g.mx(w, wf); base = g.col(w, base, worn)
    scr = g.mx(g.hair(19, 2.2, .007, (1, .25, 1)), g.mx(g.hair(9, 6.6, .007, (1.3, .8, .4)), g.hair(13, 9.4, .005, (.5, 1.2, 1)))); base = g.col(g.mul(scr, .5), base, worn)
    r = g.lin(.3, .7, r0, r1, big); r = g.add(r, g.mul(g.sub(br, .5), .16)); r = g.add(r, g.mul(g.st(.48, .72, g.noise(10, 4, .6, (1, .6, 1), 41)), .12)); r = g.add(r, g.mul(dirt, .30)); r = g.col(w, r, rworn); r = g.add(r, g.mul(scr, .08))
    h = g.mul(br, .018); h = g.sub(h, g.mul(scr, .022)); h = g.sub(h, g.mul(g.mul(wf, paint), .05)); h = g.add(h, g.mul(g.noise(.9, 2, .6), .012)); mt = 1.
    if dec:
        k, t, eg, sm = g.decal(); wear = g.st(.29, .36, g.noise(2.2, 4, .7, off=31)); ik = (.60, .58, .52) if dec == 'white' else (.02, .02, .022); k, t = g.mul(k, wear), g.mul(t, wear); base = g.col(g.mul(k, .92), base, ik); base = g.col(t, base, (.02, .34, .36) if dec == 'white' else TEAL); h = g.add(h, g.mul(eg, .5)); r = g.add(r, g.mul(sm, .20)); mt = g.sub(1., g.mul(g.mx(k, t), .9)); r = g.col(g.mx(k, t), r, .55)
        base = g.col(g.mul(g.mul(eg, -1.), .85, True), base, (.03, .025, .02))
    g.out(base, g.m_('MAXIMUM', g.m_('MINIMUM', r, .95), .08), g.sub(mt, g.mul(dirt, .55)), h, .3)

def rubber(name, c=(.020, .021, .023), grain=.75, leather=False):
    g = N(bpy.data.materials[name]); cv, e, e0 = common(g); med = g.noise(7, 4, .62); v = g.n('ShaderNodeTexVoronoi'); w = g.n('ShaderNodeVectorMath', operation='SCALE'); g.t.links.new(g.P(), w.inputs[0]); w.inputs[3].default_value = 1/grain; g.t.links.new(w.outputs[0], v.inputs['Vector']); v.inputs['Scale'].default_value = 1
    base = g.col(g.st(.3, .7, g.noise(18, 3)), c, tuple(k*1.5 for k in c)); base = g.col(g.mul(g.mx(g.st(.1, .7, e), g.st(.55, .75, med)), .45), base, tuple(k*2.6+.02 for k in c)); dust = g.mul(g.st(.2, .9, cv), g.st(.35, .65, med), True); base = g.col(g.mul(dust, .35), base, (.07, .062, .052) if not leather else tuple(k*.35 for k in c))
    h = g.mul(g.st(.15, .75, v.outputs[0]), -.055 if not leather else -.05); r = g.lin(.3, .7, .56, .78, med); r = g.sub(r, g.mul(g.st(.1, .6, e), .18))
    if leather: cr = g.hair(8, 3.3, .03, (1, 1, 1), .42); h = g.sub(h, g.mul(cr, .06)); base = g.col(g.mul(cr, .35), base, tuple(k*.4 for k in c)); r = g.sub(r, .08); h = g.add(h, g.mul(g.noise(3, 3), .10))
    g.out(base, r, 0., h, .35)

def enamel(name, dec=False):
    g = N(bpy.data.materials[name]); cv, e, e0 = common(g); med = g.noise(6, 4, .62); base = g.col(g.st(.3, .7, g.noise(28, 2)), (.0, .078, .092), (.002, .112, .125)); base = g.col(g.mul(e, .35), base, (.01, .20, .21))
    chip = g.st(.20, .28, g.mul(e0, g.st(.46, .68, g.noise(2.6, 3, .66, off=11)))); spot = g.mul(g.st(.690, .705, g.noise(5.2, 3, .6, off=19)), 1.) ; chip = g.mx(chip, spot); r = g.add(g.lin(.3, .7, .09, .20, med), g.mul(g.st(.2, .9, cv), .35)); h = g.mul(g.noise(7, 2, .4), .05); mt = g.mul(chip, .85)
    if dec: k, t, eg, sm = g.decal(); k = g.mul(k, g.st(.30, .36, g.noise(2.6, 4, .7, off=31))); base = g.col(g.mul(k, .93), base, (.74, .71, .62)); r = g.add(r, g.mul(k, .2)); r = g.add(r, g.mul(sm, .36))
    scr = g.mx(g.hair(15, 2.2, .007, (1, 1, .3)), g.hair(10, 6.6, .007, (1.3, .4, 1))); base = g.col(g.mul(scr, .30), base, (.10, .24, .25)); r = g.add(r, g.mul(scr, .15)); base = g.col(g.mul(g.st(.2, .9, cv), .7), base, (.012, .016, .015)); base = g.col(chip, base, (.42, .30, .15)); r = g.col(chip, r, .42); h = g.sub(h, g.mul(chip, .14)); g.out(base, r, mt, h, .4)

def dialm(name):
    g = N(bpy.data.materials[name]); k, t, eg, sm = g.decal(); cv = g.sub(1., g.ao(4)); base = g.col(g.st(.35, .7, g.noise(8, 4)), (.80, .765, .68), (.73, .68, .58)); base = g.col(k, base, INK); base = g.col(t, base, (.0, .15, .165)); base = g.col(g.mul(g.st(.1, .8, cv), .6), base, (.25, .19, .12), 'MULTIPLY'); g.out(base, g.add(.09, g.mul(sm, .32)), 0., 0., .1)

def flat(name, c, r, m=0.):
    g = N(bpy.data.materials[name]); g.out(c, r, m, 0., .2)

def fabric(name, c, grain=1.15, glove=False):
    """Technical cloth: twill weave in arm space. Glove version reads the panel attributes."""
    g = N(bpy.data.materials[name]); cv = g.sub(1., g.ao(6)); med = g.noise(9, 4, .62); big = g.noise(40, 3)
    sep = g.n('ShaderNodeSeparateXYZ'); a = g.n('ShaderNodeAttribute', attribute_name='wv'); g.t.links.new(a.outputs['Vector'], sep.inputs[0]); U, V = sep.outputs[0], sep.outputs[1]
    k1 = 2*math.pi/grain; tw = g.m_('SINE', g.mul(g.add(U, V), k1)); wf = g.m_('SINE', g.mul(g.sub(U, V), k1*2)); weave = g.add(g.mul(tw, .55), g.mul(wf, .35))
    base = g.col(g.st(.3, .7, big), c, tuple(k*1.28 for k in c)); base = g.col(g.mul(g.lin(-1, 1, 0, 1, weave), .30), base, tuple(k*1.9 for k in c)); base = g.col(g.mul(g.st(.46, .72, med), .32), base, (.115, .10, .085))
    h = g.mul(weave, .05); r = g.lin(.3, .7, .70, .86, med); prox = g.n('ShaderNodeNewGeometry').outputs['Pointiness']; hi = g.st(.505, .56, prox); lo = g.sub(1., g.st(.44, .495, prox))
    if glove:
        L, R, C = g.attr('leather'), g.attr('ribs'), g.attr('cap'); v = g.n('ShaderNodeTexVoronoi'); w = g.n('ShaderNodeVectorMath', operation='SCALE'); g.t.links.new(g.P(), w.inputs[0]); w.inputs[3].default_value = 1/.95; g.t.links.new(w.outputs[0], v.inputs['Vector']); v.inputs['Scale'].default_value = 1
        lc = g.col(g.st(.3, .72, g.noise(14, 4, .6, off=3)), (.052, .047, .044), (.092, .082, .074)); lc = g.col(g.mul(g.st(.52, .72, g.noise(6, 4, .65, off=8)), .5), lc, (.140, .120, .100)); lh = g.add(g.mul(g.st(.1, .8, v.outputs[0]), -.075), g.mul(g.noise(2.6, 3, .6), .10)); crk = g.hair(6, 5.5, .028, (1, 1, 1), .42); lh = g.sub(lh, g.mul(crk, .08)); lc = g.col(g.mul(crk, .5), lc, (.015, .015, .017))
        lr = g.lin(.3, .7, .40, .60, g.noise(8, 4, .6, off=6)); LL = g.mx(L, C)
        base = g.col(LL, base, lc); h = g.col(LL, h, lh); r = g.col(LL, r, lr); base = g.col(R, base, (.029, .032, .036)); h = g.col(R, h, 0.); r = g.col(R, r, .58)
        s = g.attr('st_s'); t = g.attr('st_t'); f = g.m_('WRAP', t, 2.9, 0.); on = g.mul(g.st(.0, .3, f), g.sub(1., g.st(1.8, 2.1, f))); th = g.mul(g.sub(1., g.st(.30, .52, s)), on); groove = g.sub(1., g.st(.5, 1.1, s)); base = g.col(g.mul(groove, .45), base, (.008, .009, .010)); base = g.col(th, base, g.col(med, (.56, .48, .35), (.40, .33, .235))); h = g.add(h, g.sub(g.mul(th, .42), g.mul(groove, .20))); r = g.col(th, r, .8)
    base = g.col(g.mul(hi, .42), base, tuple(min(1, k*2.6+.03) for k in c)); base = g.col(g.mul(lo, .5), base, tuple(k*.35 for k in c)); base = g.col(g.mul(g.st(.2, .9, cv), .65), base, tuple(k*.25 for k in c)); r = g.sub(r, g.mul(hi, .10)); g.out(base, r, 0., h, 0.)

def build_all():
    have = {m.name for m in bpy.data.materials}
    if 'ceramic' in have: ceramic('ceramic')
    if 'brass' in have: metal('brass', (.83, .545, .225), (.74, .455, .17), (.95, .74, .42), .21, .33, .15, pat=(.17, .15, .085))
    if 'gauge' in have: metal('gauge', (.83, .56, .24), (.76, .49, .20), (.90, .68, .36), .24, .34, .18, dec='dark')
    if 'gunmetal' in have: metal('gunmetal', (.060, .064, .072), (.082, .085, .092), (.40, .385, .36), .36, .50, .27, dec='white', paint=1.)
    if 'gunsteel' in have: metal('gunsteel', (.40, .39, .38), (.32, .315, .31), (.62, .60, .57), .26, .40, .2)
    if 'rubber' in have: rubber('rubber')
    if 'enamel' in have: enamel('enamel', True)
    for d in ('dial', 'dial2'):
        if d in have: dialm(d)
    if 'bore' in have: flat('bore', (.010, .010, .011), .7)
    if 'strap' in have: rubber('strap', (.205, .068, .026), .95, True)
    if 'cuff' in have: rubber('cuff', (.034, .030, .028), .95, True)
    if 'sleeve' in have: fabric('sleeve', (.108, .102, .088), 1.7)
    if 'glove' in have: fabric('glove', (.092, .088, .078), 1.35, True)
