"""Materials shared by all part files. UVs are in metres on everything made with core.Mesh."""
from core import *
TEX = ASSETS / 'tex'

WEAR = TEX / 'surfaces_wear.png'      # rain streaks, cloudy tone and grain in one calculated picture, made by wear.py
def wear(t, size=8.0, off=None, co=None):
    """Signs of weather, laid on from three sides so that streaks run down on every wall. Returns streak (mostly 0), cloud (mean .5) and grain (mean .55)."""
    e = t.n('TexImage', projection='BOX', projection_blend=.30); e.image = image(WEAR, True); q = (co or t.ob()).scale(1 / size); link(t.t, q.vadd(off) if off else q, e.inputs[0]); return S(t.t, e.outputs[0]).xyz()
def seen(t): return S(t.t, t.n('LightPath').outputs['Is Camera Ray'])
def dist(t): return t.node('CameraData', out='View Distance')
def lod(t, near, far, mean, reach=60.0, fade=12.0):
    """Three versions of one material: all details close to the lens, a simple one further away, and one plain colour for light that only bounces off it.
    Cycles skips the versions with weight 0, so detail costs time only where the lens can see it."""
    return t.mixs(seen(t), t.node('BsdfDiffuse', Color=mean), t.mixs(dist(t).step(reach - fade, reach), near, far))
def _clad(t, color, px, py, sub, rough, tone=.10, dirt=(.335, .310, .265), coat=0, spec=.5, streaks=1.0, gap=.011):
    """Building skin of large plates. A plate is px long in rows of py, with a dark open joint round it and fine seams every `sub` metres. Each plate has its own tone, gloss and
    a lean of up to .9 degrees, which shows where the light grazes the wall. Rain leaves streaks on walls, dust stays on top faces and round the joints."""
    x, y, _ = t.uv().xyz(); a, c, q = x / px + .5, y / py + .5, y / sub; cell = lambda f: (f.frac() - .5).abs() * -1 + .5; far = dist(t); N = t.nor(); up = N.xyz()[2]
    w = t.white(t.vec(a.floor(), c.floor(), 5), 1); r1, r2, r3 = w.xyz(); rs = t.white(t.vec(a.floor(), q.floor(), 9)); st, cl, fi = wear(t, 8.0, w)
    fade = far.step(300, 1000, 1, 0); q2 = far.step(230, 900, 1, .25)      # far away the plates run together, or their edges shimmer when the camera moves
    e = (cell(a) * px).min(cell(c) * py); hw = far * .00003 + gap; j = 1 - (1 - e.step(hw * .75, hw * 1.35)) * far.step(60, 240, 1, .30) * fade; seam = 1 - (1 - (cell(q) * sub).step(.002, .007)) * far.step(40, 110, 1, 0); side = 1 - up * up; close = far.step(10, 90, 1, 0)
    eb = (cell(a / 3) * px).min(cell(c / 3) * py) * 3; hb = far * .00011 + .016; jb = 1 - (1 - eb.step(hb * .7, hb * 1.3)) * fade; rb = t.white(t.vec((a / 3).floor(), (c / 3).floor(), 4))      # segments of three by three plates, with a wide joint that you can still see from far away
    halo = (e * -11).exp() * (cl * .9 + .1); rain = st * side * (r2 * .9 + .50) * streaks; dust = up.step(.55, .95) * (cl - .30).max(0) * .55
    d = (rain * .62 + halo * .15 + dust + (cl - .56).max(0) * .34).min(.60); k = (r1 - .5) * tone * q2 + (rb - .5) * .08 * (q2 * .5 + .5) + (rs - .5) * tone * .42 * q2 + (cl - .5) * .10 + (fi - .55) * .20 * close + 1
    col = t.mix(d, t.vec(*color).scale(k), dirt).scale((j * .80 + .20) * (seam * .22 + .78) * (jb * .52 + .48)); ro = ((r3 - .5) * .13 + (cl - .5) * .34 + d * .42 + rough).max(.12); lean = w.vsub((.5, .5, .5)).scale(.030)
    n0 = t.bump(j * .9 + seam * .16 + (fi - .55) * .10, .010, .55, N.vadd(lean).norm()); mean = tuple(v * .92 for v in color)      # no Bevel node here: it would send every hit on every wall of the city through the slow kernel
    return lod(t, t.pbr(col, ro, normal=n0, coat=coat, spec=spec), t.pbr(col, ro, normal=N.vadd(lean).norm(), coat=coat, spec=spec), mean, 42.0, 10.0)
def stone(name='Stone', color='ddd8cc', px=3.2, py=1.6, seam=1.0, rough=.42, warmth=.06):
    """Pale cast stone plates with thin joints and slight differences from plate to plate."""
    b0 = np.array(hexc(color)[:3]) * (1 - warmth) + np.array(hexc('f0d2a4')[:3]) * warmth
    return material(name, lambda t: _clad(t, tuple(float(v) * .97 for v in b0), px, py, py / 2 if seam else 50.0, rough, .17, spec=.45))
def plaster(name='White', color='eeece6', rough=.36, coat=0, px=7.2, py=1.6):
    """White ceramic panels with a satin gloss, long and narrow so that they follow a curve like the skin of a ship, with open joints, fine seams and light traces of rain and dust."""
    return material(name, lambda t: _clad(t, tuple(v * .955 for v in hexc(color)[:3]), px, py, .8, rough - .06, .14, coat=coat, streaks=.7))
def near_white(name='WhiteNear', color='e6dfd2'):
    """Cast white stone for things close to the lens: fine chips in the mix, rounded edges that catch the light, dust in the corners, joints every 2.4 m, scuffs near the floor."""
    base = np.array(hexc(color)[:3]) * .80
    def b(t):
        P = t.pos(); x, y, _ = t.uv().xyz(); a, c = x / 2.4 + .5, y / 1.5 + .5; N = t.nor(); up = N.xyz()[2]; w = t.white(t.vec(a.floor(), c.floor(), 5), 1); r1, r2, r3 = w.xyz(); st, cl, fi = wear(t, 8.0, w); _, c2, chip = wear(t, 2.6, w); far = dist(t); close = far.step(8, 60, 1, 0)
        e = (((a.frac() - .5).abs() * -1 + .5) * 2.4).min(((c.frac() - .5).abs() * -1 + .5) * 1.5); hw = far * .00012 + .0055; j = 1 - (1 - e.step(hw * .7, hw * 1.3)) * far.step(14, 56, 1, .40); h = P.xyz()[2] - L.BANK_Z; foot = (h > -.05) * h.step(.0, .26, 1, 0) * (cl * 1.1 + .15); side = 1 - up * up
        tone = (r1 - .5) * .11 + (cl - .5) * .20 + (chip - .55) * .30 * close + (fi - .55) * .10 * close + 1; base_ = lambda d: t.mix(d, t.vec(*map(float, base)).scale(tone), (.215, .195, .155)).scale(j * .72 + .28)
        soil = st * side * .55 + foot * .34 + (cl - .55).max(0) * .40 + (e * -14).exp() * .10 + up.step(.6, .95) * (c2 - .42).max(0) * .55
        ao = t.node('AmbientOcclusion', out='AO', props=dict(samples=3), Distance=.32); bv = t.node('Bevel', out='Normal', props=dict(samples=3), Radius=.022); dn = (soil + (1 - ao).step(.12, .80) * .42).min(.62); ro = (cl - .5) * .30 + (r3 - .5) * .08 + .40
        near = t.pbr(base_(dn), ro + dn * .30, normal=t.bump(j * .8 + (chip - .55) * .22, .006, .5, bv), spec=.45); fa = t.pbr(base_(soil.min(.55)), ro + .05, spec=.45); return lod(t, near, fa, tuple(float(v) * .86 for v in base), 46.0, 10.0)
    return material(name, b)
def near_stone(name='StoneNear', color='cdc6b8'):
    """Quay of pale travertine: a border of long edge stones, then large slabs laid across in broken bond, some of them turned by a quarter. Every step is one course of solid blocks .42 m high.
    Each stone is cut from another place of one travertine picture, with its own tone, pores along the layers, a damp foot and the green line above the water."""
    p = str(TEX / 'surfaces_travertine009_2k_diff.jpg'); base = (.702, .600, .450)
    def b(t):
        P = t.pos(); z = P.xyz()[2]; flat = t.nor().xyz()[2].abs() > .5; side = 1 - flat; u, v, _ = t.uv().xyz(); far = dist(t); close = far.step(14, 70, 1, 0); cell = lambda f: (f.frac() - .5).abs() * -1 + .5
        cz = (z - .49) / .42; co = (cz - flat * .5).floor(); edge = side.max(v < .5); a = u / 2.1 + t.white(t.vec(co, 3, 9)); ru = u / 1.5; rv = v - .5 + ru.floor() * .382      # the top of a step and the riser below it belong to the same block
        i, k = t.fmix(edge, ru.floor(), a.floor()), t.fmix(edge, rv.floor() + 50, co); r = t.white(t.vec(i, k, 3), 1); r1, r2, r3 = r.xyz(); rt = t.white(t.vec(i, k, 8)); rim = (v - .5).abs()
        ex = t.fmix(edge, cell(ru) * 1.5, cell(a) * 2.1); ey = t.fmix(flat, cz.frac() * .42, t.fmix(edge, rim.min(cell(rv)), rim)); hw = far * .00012 + .0055; j = 1 - (1 - ex.min(ey).step(hw * .7, hw * 1.3)) * far.step(40, 150, 1, .40)
        h = t.fmix(flat, z, v); tu = (1 - edge) * (r3 > .5); a1, a2 = t.fmix(tu, u, h), t.fmix(tu, h, u); im = t.img(p, t.vec(a1 / 2.2 + r1 * 9, a2 / 2.2 + r2 * 7, 0)); l = im.dot((.3, .55, .15)) * (1 / .615); st, cl, fi = wear(t, 8.0, r)
        pore = t.img(WEAR, t.vec(a1 * .10 + r2 * 5, a2 * .46 + r1 * 3, 0), True).xyz()[2].step(.36, .16) * close; body = t.mix(.55, base, im.vmul((.955, 1.0, 1.085))).scale((l - 1) * .34 + (rt - .5) * .34 + (cl - .5) * .16 + (fi - .55) * .14 * close + 1)
        lip = v.step(.005, .05, 1, 0) * flat * far.step(18, 50, 1.6, 0) * .10; wob = (cl - .5) * .34; tide = (z + wob).step(.12, .46, 1, 0) * side; damp = (z + wob * .8).step(.30, .66, 1, 0) * (side * .6 + .2 * (cl > .52)); foot = side * cz.frac().step(0, .34, 1, 0) * cl
        soil = (st * side * .40 + (cl - .56).max(0) * .40 + foot * .22 + (1 - j) * .74).min(.80); c = t.mix(soil, body.scale(lip + 1).scale(1 - pore * .45), (.150, .125, .095)); c = t.mix(damp * .45, c, (.140, .122, .090)); c = t.mix(tide * .86, c, t.mix(cl, (.014, .026, .011), (.052, .080, .026)))
        ro = ((cl - .5) * .34 + (fi - .55) * .2 + pore * .2 - damp * .24 + .43).max(.10); near = t.pbr(c, ro, normal=t.bump(j * .9 - pore * .5 + l * .10, .006, .55), spec=.45); fa = t.pbr(c, ro, spec=.45)
        # Light that the sunlit side of the canal throws into the shade: little on top faces, more on walls near the water, and close to the lens also the moving pattern of the water, but only on walls.
        warm = c.vmul((1, .84, .60)); low = z.step(.2, 2.9, 1, 0) * (z > .02) * side; top = flat * (z > .02) * (z < 4) * .020
        near = t.add(near, t.emit(warm, low * ((dancing(t, P, 4.6) - .55).max(0) * .06 + .055) + top)); fa = t.add(fa, t.emit(warm, low * .082 + top)); return lod(t, near, fa, (.63, .54, .405), 46.0, 10.0)
    return material(name, b)
def metal(name, color, rough=.25):
    """Rolled metal: soft clouds of tone and gloss, a little dust on top, fine grain close by."""
    def b(t):
        st, cl, fi = wear(t, 5.0); up = t.nor().xyz()[2]; d = (st * (1 - up * up) * .35 + up.step(.6, .95) * (cl - .35).max(0) * .5).min(.4); c = t.mix(d, t.vec(*hexc(color)[:3]).scale((cl - .5) * .28 + (fi - .55) * .25 * dist(t).step(5, 40, 1, 0) + 1), (.25, .235, .21))
        return t.mixs(seen(t) * dist(t).step(60, 80, 1, 0), t.pbr(color, rough, 1), t.pbr(c, ((cl - .5) * .40 + d * .5 + rough).max(.08), 1 - d * .9))
    return material(name, b)
def gold():
    """Brushed bronze as on a handrail: bright where hands polish it, browner patches of patina between, hair lines along the bar."""
    def b(t):
        u, v, _ = t.uv().xyz(); st, cl, fi = wear(t, 3.4); far = dist(t); close = far.step(3, 13, 1, 0); hair = (t.noise(t.vec(u * 1.6, v * 210, 2), 1.0, 2, .6) - .5) * close; pat = (cl + (fi - .55) * .18 * close).step(.36, .76)
        c = t.mix(pat * .52, (.800, .420, .118), (.415, .205, .070)).scale(hair * .26 + 1); ro = pat * .12 + hair * .10 + .20
        return t.mixs(seen(t), t.pbr('e0a860', .26, 1), t.pbr(c, ro.max(.08), 1))
    return material('Gold', b)
def steel(): return metal('Steel', 'aab4bc', .28)
def plain(name, color, rough=.6, spec=None): return material(name, lambda t: t.pbr(t.vec(*hexc(color)[:3]).scale(t.noise(t.pos(), 2.2, 4) * .3 + .85), rough, spec=spec))
QUAY_TEX = ASSETS / 'tex_canal'
def sheet(t, name, co):
    """Colour and height of a picture sheet made by quaytex.py: 'wood' (16 boards of 1.89 m by .145 m), 'granite' (3 m) or 'lime' (2.5 m)."""
    n = t.n('TexImage'); n.image = image(QUAY_TEX / f'canal_{name}_2k.png'); n.image.alpha_mode = 'CHANNEL_PACKED'; link(t.t, co, n.inputs[0]); return S(t.t, n.outputs[0]), S(t.t, n.outputs[1])
def slabs(uv=False, wet=.40):
    """Granite slabs in rows of three widths. Every slab is cut from another place of one photograph and has its own tone and polish, so the light breaks from slab to slab. Dark sanded joints, two dark bands beside the drains, a few shallow damp spots.
    uv: the rows follow the surface (u across the rows, v along them) instead of the map. From u = 100 the stone is dark, for bands."""
    def b(t):
        P = t.pos(); px, py, pz = P.xyz(); x, y, _ = t.uv().xyz() if uv else (px.abs(), py, pz); g = x / 1.8; gi = g.floor(); f = (g - gi) * 1.8; far = t.node('CameraData', out='View Distance'); row = gi * 3 + (f > .4) + (f > 1.2); ex = f.min((f - .4).abs()).min((f - 1.2).abs()).min(f * -1 + 1.8)
        r0 = t.white(t.vec(row, 3, 9)); ln = r0 * .7 + 1.1; c = y / ln + r0 * 9; k = c.floor(); ey = ((c.frac() - .5).abs() * -1 + .5) * ln
        dark = x > 100
        if not uv: cb = (((y / 8 + .125).frac() - .5).abs() * -1 + .5) * 8; bar = (cb < .2) * (pz < 10); ey = t.fmix((pz < 10), ey, ey.max(.2 - cb).min((cb - .2).abs())); k = t.fmix(bar, k, (y / 8 + .6).floor() + 9000); dark = bar.max((f < .4) * ((gi - 21).abs().min((gi - 26).abs()) < .5) * (pz < 10))
        r = t.white(t.vec(row, k, 1), 1).xyz(); e = ex.min(ey); j = 1 - (1 - e.step(.0022, .0075)) * far.step(18, 90, 1, .35); worn = e.step(.0, .045)
        im, h = sheet(t, 'granite', t.vec(x / 3 + r[0] * 7, y / 3 + r[1] * 7, 0)); n = t.noise(P, .17, 4, .60, .5); st = t.noise(P, .95, 5, .68)
        c = im.vmul(t.mix(r[1], (1.92, 2.06, 2.30), (2.22, 2.24, 2.28))).scale(((r[2] - .5) * .46 + 1) * (h * .36 + .82)); c = t.mix((r[0] > .84) * .40, c, c.vmul((.66, .64, .62)))
        c = t.mix(dark * .86, c, im.scale(.52))
        c = t.mix(st.step(.50, .80) * .34, c, c.vmul((.52, .48, .42))); c = c.scale(worn * .10 + .90); c = t.mix(1 - j, c, (.060, .052, .043))
        w = n + (h - .5) * .05 + (r[0] - .5) * .035 - (1 - j) * .02; damp = w.step(.985 - wet, 1.045 - wet); pud = w.step(1.050 - wet, 1.066 - wet); ro = t.fmix(damp, r[1] * .20 + .30 + (h - .5) * .16 + st * .06, .21 + h * .10); ro = t.fmix(pud, ro, .14)
        tilt = t.vec((r[0] - .5) * .010, (r[2] - .5) * .010, 0); nn = t.bump(j * .8 + h * .34, .005, (1 - pud) * .75 + .02).vadd(tilt.scale(1 - pud)).norm(); return t.pbr(c.scale(1 - damp * .44), ro, normal=nn, spec=.5)
    return b
def wood(name='Wood', w=.14, tint=(1.30, 1.41, 1.50)):
    """Oiled hardwood boards, each cut from another place of the photograph. u along the boards, v across. Faces without a map (roof decks) take their place in the scene instead."""
    def b(t):
        u, v, _ = t.uv().xyz(); P = t.pos().xyz(); no = (u.abs() + v.abs()) < 1e-6; u, v = t.fmix(no, u, P[0]), t.fmix(no, v, P[1]); q = v / w; k = q.floor(); y = q.frac(); r = t.white(t.vec(k, (u / 3.1 + t.white(t.vec(k, 3, 1))).floor(), 5), 1).xyz(); c, h = sheet(t, 'wood', t.vec(u / 1.9 + r[1] * 5, ((r[0] * 16).floor() + .06 + y * .88) / 16, 0)); e = ((y - .5).abs() * -1 + .5) * w
        return t.pbr(c.vmul(tint).scale(((r[2] - .5) * .34 + 1) * (h * .5 + .75) * e.step(.0010, .0040, .30, 1)), h * .22 + .34, normal=t.bump(h * .3 + e.step(0, .005), .004, .6))
    return material(name, b)
def timber(name='Timber'):
    """Curved lining glued from thin oak boards: photographed grain, one tone per board, fine joints, a satin varnish. u along the boards, v across."""
    def b(t):
        u, v, _ = t.uv().xyz(); q = v / .062; k = q.floor(); y = q.frac(); r = t.white(t.vec(k, (u / 2.7 + t.white(t.vec(k, 3, 1)) * 5).floor(), 2), 1).xyz(); c, h = sheet(t, 'wood', t.vec(u / 1.9 + r[1] * 5, ((r[0] * 16).floor() + .08 + y * .42 + r[2] * .40) / 16, 0)); e = (y - .5).abs() * -1 + .5; j = e.step(.015, .07)
        return t.pbr(c.vmul((1.74, 1.72, 1.63)).scale(((r[2] - .5) * .40 + 1) * (j * .45 + .55) * (h * .5 + .75)), h * .16 + .28, normal=t.bump(j * .6 + h * .25, .004, .5), coat=.15)
    return material(name, b)
def glow(name='Glow', color=(1, .74, .44), strength=1.9, off=.04, waved=True, base='aca69b'):
    """Light line behind an opal cover. Dark until the wave arrives, flares, then settles. Lengths of 2.4 m with a fine joint, a little uneven, brighter in the middle than at the edges."""
    def b(t):
        if waved:
            w = t.wave(); d = t.pos().vsub((0, 0, L.JOINT_Z)).length(); x = (t.time() - L.T_LOCK) * L.WAVE_V - d
            k = (w * (1 + (x > 0) * x.step(0, 190, 4.5, 0)) + off) * strength
        else: k = strength
        a = t.uv().xyz()[0] / 2.4 + .5; e = ((a.frac() - .5).abs() * -1 + .5) * 2.4; near = dist(t).step(8, 26, 1, 0); body = (t.inc().dot(t.nor()).abs() * .44 + .70) * (t.white(t.vec(a.floor(), 2, 6)) * .14 + .93) * (1 - (1 - e.step(.003, .009)) * near * .8)
        return t.add(t.pbr(base, .4), t.emit(color, body * k))
    return material(name, b)
def tower_glass(name='TowerGlass', px=4.0, refl=.30):
    """Coated clear glass in large panes: the sky lies on it, the lit floors shine through. Each pane leans a little."""
    def b(t):
        uv = t.uv(); x, y, _ = uv.xyz(); r = t.white(t.vec((x / 3.0).floor(), (y / px).floor(), 4), 1).vsub((.5, .5, .5)); n = t.nor().vadd(r.scale(.008)).vadd(t.noise(t.pos(), .16, 3, out=1).vsub((.5, .5, .5)).scale(.012)).norm(); f = (1 - n.dot(t.inc()).abs()).max(0) ** 4.4
        return t.node('BsdfGlossy', Color=t.mix(f, (.84, .93, 1), (1, 1, 1)), Roughness=.004, Normal=n), (f * (1 - refl) + refl).min(1), (.90, .96, .95)
    return material(name, b)
def glass(name='Glass', tint='d8ecec', clear=.8, rough=.0, refl=(1, 1, 1)):
    """Thin clear glass without refraction, in panes 2.4 m wide. Close to the lens you see the gaps between the panes, their pale green polished edges and a breath of dust near the foot.
    Shadow rays, bounces and far panes use the simple version, so the detail costs next to nothing."""
    def b(t):
        fog = lambda q: t.group(fog_group(), Shader=q); hole = lambda q: t.node('BsdfTransparent', Color=q); far = dist(t); cov = (t.node('Fresnel', IOR=1.5) * 1.15 + (1 - clear) * .35).min(1); simple = t.mixs(cov, hole(hexc(tint)), fog(t.node('BsdfGlossy', Color=refl, Roughness=rough)))
        u, v, _ = t.uv().xyz(); a = u / 2.4; e = ((a.frac() - .5).abs() * -1 + .5) * 2.4; close = far.step(14, 40, 1, 0); r = t.white(t.vec(a.floor(), 3, 7), 1); st, cl, fi = wear(t, 3.0, r)
        gap = (e < .006) * close; edge = e.step(.006, .008) * e.step(.013, .017, 1, 0) * close; milk = (((v * -7).exp() * .16 + st * .05 + (cl - .5).max(0) * .07) * close).max(edge * .62); k = (cov + milk).min(1)
        g = t.node('BsdfGlossy', Color=refl, Roughness=rough, Normal=t.nor().vadd(r.vsub((.5, .5, .5)).scale(.010)).norm()); d = t.node('BsdfDiffuse', Color=t.mix(edge, (.62, .60, .55), (.38, .66, .58)))
        near = t.mixs(k * (1 - gap), hole(t.mix(gap, hexc(tint), (1, 1, 1))), fog(t.mixs((milk / k.max(.001)).min(1), g, d))); return t.mixs(seen(t) * far.step(34, 42, 1, 0), simple, near)
    return material(name, b, fog=False)
def facade(name='Facade', bay=3.0, fh=4.0, depth=6.5, band=.30, mull=.045, frame='ece6da', tint=(.70, .82, .92), lit=.62, power=2.2, warm=(1, .70, .38), refl=.26, vstripe=0, vary=1):
    """Curtain wall: large clean panes with a mirror coating that shows the sky, and lit rooms behind it. Every window has its own box-shaped room with daylight,
    lamps and sometimes a curtain. Panes lean by a fraction of a degree, so the reflection breaks from pane to pane as it does on real towers."""
    def b(t):
        uv = t.uv(); u, v, _ = uv.xyz(); sd = t.objloc().dot((.37, .71, .13)); r0 = t.white(t.vec(sd, 1.7, 3.1), 1).xyz(); a, c = u / bay, v / fh; cu, cv = a.floor(), c.floor(); px, py = a.frac() * bay, c.frac() * fh
        dist = t.node('CameraData', out='View Distance'); far = dist.step(160, 900); id_ = t.vec((cu * .5).floor(), cv, sd); r1 = t.white(id_); id1 = t.vec(cu, cv, sd + 3.3); rc = [t.fmix(far * .75, q, .5) for q in t.white(id1, 1).xyz()]; rr = t.white(id_, 1).xyz(); rf = t.white(t.vec(cv, sd, 7.7))
        N = t.nor(); Tn = t.n('Tangent', direction_type='UV_MAP'); Tn = S(t.t, Tn.outputs[0]); B = N.cross(Tn); I = t.inc()
        dx = -I.dot(Tn); dy = -I.dot(B); dz = I.dot(N).max(.04)
        fx = (dx > 0); fy = (dy > 0); sg = lambda q: q.abs().max(1e-4)
        sx = (fx * bay - px).abs() / sg(dx); sy = (fy * fh - py).abs() / sg(dy); dp = depth * (rr[0] * .7 + .5); sz = dp / dz
        s = sx.min(sy).min(sz); hz = s * dz; hx = px + dx * s; hy = py + dy * s
        ceil = (sy < sx.min(sz) + 1e-3) * fy; floor = (sy < sx.min(sz) + 1e-3) * (1 - fy); back = (sz < sx.min(sy) + 1e-3)
        wall = t.mix(t.fmix(far * .8, rr[1], .4), (.62, .55, .46), (.42, .49, .53)); furn = t.white(t.vec((hx * 1.3).floor(), (hy * 1.1).floor(), cu + cv * 13)); low = hy.step(1.1, 1.3, 1, 0)
        col = t.mix(back * low * (furn > .40) * .8, wall, t.mix(furn, (.16, .10, .06), (.08, .16, .11))); col = t.mix(floor, col, (.26, .18, .12)); col = t.mix(ceil, col, (.74, .72, .68))
        day = (hz * -.34).exp() * (floor * .55 + .30) * .30 + .018
        lamp = ceil * ((hz / 1.7).frac() < .13) * 10 + (hz * -.10).exp() * .75; on = t.fmix(far * .65, ((r1 * .6 + rf * .4) < lit) * (rr[2] * .7 + .4), lit * .75); w = t.wave() * .85 + .15
        room = col.scale(day).vadd(col.scale(lamp * on * w * power * .62).vmul(warm))
        lip = (py * -1 + fh).step(0, .8, .5, 1); drop = (rc[0] * 1.25 - .05) * fh * (rc[1] > .84); curt = (py > fh - drop) * ((r0[2] * .5 + .5)); fold = (u * 21 + (u * 5).sin() * 1.5).sin() * .16 + .84
        cloth = t.mix(rc[2], (.70, .67, .61), (.50, .51, .52)).scale(fold * lip)
        # reflection of the sky and the city
        wob = t.noise(t.pos().vmul((1, 1, .5)), .22, 3, out=1).vsub((.5, .5, .5)).scale(.009); nj = N.vadd(Tn.scale((rc[0] - .5) * .0034)).vadd(B.scale((rc[1] - .5) * .0030)).vadd(wob).norm()
        fz = (1 - nj.dot(I).abs()).max(0) ** 4.2; k = (fz * (1 - refl) + refl).min(1); tn = t.mix((r0[1] > .72), t.mix(r0[1], (.60, .76, .90), tint), (.95, .82, .64)) if vary else tint
        g = t.node('BsdfGlossy', Color=t.mix(fz, tn, (1, 1, 1)), Roughness=.006, Normal=nj); behind = t.mixs(curt, t.emit(room.scale(lip).vmul(t.mix(.35, (1, 1, 1), tn)), 1), t.add(t.node('BsdfDiffuse', Color=cloth.scale(.62)), t.emit(cloth, .05))); gl = t.mixs(k, behind, g)
        m = (((px < mull) + (px > bay - mull)) * (1 - dist.step(700, 3000) * .7)).min(1); slab = (py < band)
        if vstripe: slab = slab.max((a / vstripe).frac() < .5 / vstripe)
        gr = t.noise(t.pos(), 1.3, 4, .6); base = t.vec(*hexc(frame)[:3]); bc = t.mix((r0[0] > .55) * (r0[0] < .75) * .8, base, (.80, .66, .48)); bc = t.mix((r0[0] > .90) * .8, bc, (.42, .43, .45)) if vary else base
        wl = t.pbr((bc if vary else base).scale((gr - .5) * .12 + 1), gr * .16 + .26, spec=.5); mt = t.pbr(t.mix(r0[2], (.20, .20, .205), (.62, .56, .47)), .28, .85)
        return t.mixs(slab, t.mixs(m, gl, mt), wl)
    return material(name, b)
def curtain(name, bay=1.5, fh=3.9, span=.95, rooms=3, mull=.06, tint=(.66, .78, .88), refl=.34, frame=(.10, .105, .11), fmet=.85, lit=.42, power=2.0, warm=(1, .72, .42), punch=None, wall=(.70, .68, .64), wrough=.55, depth=7.0, streak=.18, vary=.35, blinds=.16, lots=0, walls=(), pier=0, ivy=0):
    """Modern building skin at real sizes: panes 1.5 m wide, thin frames, a darker band that hides each floor, blinds, desks and lamps in rooms behind the glass.
    punch=(width, height) makes windows cut into a solid wall. Every pane leans by a fraction of a degree and bulges a little, so the sky breaks up from pane to pane.
    walls: colours to choose from, one per building, or one per house when lots says how many bays a house is long (the number of the house comes with u). pier: wider upright every so many bays. ivy: share of the houses with climbing plants.
    Close by one looks into the rooms. Beyond 700 m only the mirror, the blinds and the lit windows are left, which is what the eye sees there and costs much less."""
    def b(t):
        uv = t.uv(); u, v, _ = uv.xyz(); P = t.pos(); sd = t.objloc().dot((.37, .71, .13)); sd = sd + (u / (bay * lots)).floor() * 1.37 if lots else sd; r0 = t.white(t.vec(sd, 1.7, 3.1), 1).xyz(); q0 = t.white(t.vec(sd, 5.9, 2.3), 1).xyz(); a, c = u / bay, v / fh; cu, cv = a.floor(), c.floor(); px, py = a.frac() * bay, c.frac() * fh
        W = bay * rooms; e = u / W; ru, rx = e.floor(), e.frac() * W; dist = t.node('CameraData', out='View Distance'); far = dist.step(300, 1600); off = dist.step(140, 700); rid = t.vec(ru, cv, sd); pid = t.vec(cu, cv, sd + 3.3); rr = t.white(rid, 1).xyz(); rp = t.white(pid, 1).xyz(); r1 = t.white(rid); rf = t.white(t.vec(cv, sd, 7.7)); rb = t.white(t.vec(ru, cv, sd + 9.1), 1).xyz()
        N = t.nor(); Tn = S(t.t, t.n('Tangent', direction_type='UV_MAP').outputs[0]); B = N.cross(Tn); I = t.inc(); dx = -I.dot(Tn); dy = -I.dot(B); dz = I.dot(N).max(.04); fx = (dx > 0); fy = (dy > 0); sg = lambda q: q.abs().max(1e-4)
        sx = (fx * W - rx).abs() / sg(dx); sy = (fy * fh - py).abs() / sg(dy); dp = depth * (rr[0] * .7 + .5); sz = dp / dz; s = sx.min(sy).min(sz); hz = s * dz; hx = rx + dx * s; hy = py + dy * s
        ceil = (sy < sx.min(sz) + 1e-3) * fy; floor = (sy < sx.min(sz) + 1e-3) * (1 - fy); back = (sz < sx.min(sy) + 1e-3); furn = t.white(t.vec((hx * 1.1).floor(), (hy * .9).floor(), ru + cv * 13)); low = hy.step(1.2, 1.5, 1, 0)
        col = t.mix(rr[1], (.62, .60, .57), (.46, .53, .58)); col = t.mix(back * low * (furn > .35) * .8, col, t.mix(furn, (.14, .09, .055), (.07, .13, .09))); col = t.mix(floor, col, (.24, .20, .16)); col = t.mix(ceil, col, (.72, .72, .70))
        day = (hz * -.42).exp() * (floor * .55 + .30) * .30 + .016; lamp_on = ((r1 * .55 + rf * .45) < (r0[2] * .3 + .85) * lit * .66) * (rr[2] * .7 + .4); on = t.fmix(dist.step(110, 620) * .82, lamp_on, lit * .30)      # by day a lit room far away hardly shows
        lamp = ceil * (((hz / 1.8).frac() < .12) * 9) + (hz * -.10).exp() * .7; w = t.wave() * .85 + .15
        room = col.scale(day).vadd(col.scale(lamp * on * w * power * .42).vmul(warm))
        # blinds: whole rooms at a time and mostly at one height, a few single ones
        dr = (rb[0] * 1.2 - .1).max(0) * (rb[1] > 1 - blinds) + (rp[0] * 1.2 - .1).max(0) * (rp[1] > 1 - blinds * .30); bl = (py > fh - dr.min(1) * (fh - span)); cloth = t.mix((rb[2] > .30) * .85, (.27, .285, .30), (.50, .49, .465)).scale(((py * 9).frac() > .25) * .16 * (1 - off) + .78)
        bul = ((rp[2] - .35) * .009 * (1 - off * .6)); wob = t.noise(P.vmul((1, 1, .4)), .16, 2, out=1).vsub((.5, .5, .5)).scale(.009); nj = N.vadd(Tn.scale((rp[0] - .5) * .0036 + (px / bay - .5) * bul)).vadd(B.scale((rp[1] - .5) * .0032 + (py / fh - .5) * bul)).vadd(wob).norm(); fz = (1 - nj.dot(I).abs()).max(0) ** 4.4; k = (fz * (1 - refl) + refl).min(1)
        # every building has its own coating: neutral, warm, sea green or deep blue
        tn = t.mix((r0[0] - .5) * 2 * vary * (r0[0] > .5), t.vec(*tint), (.93, .84, .70)); tn = t.mix((.5 - r0[0] * 1.0).max(0) * 2 * vary * .8, tn, (.50, .74, .86)); g = t.node('BsdfGlossy', Color=t.mix(fz, tn, (1, 1, 1)), Roughness=off * .17 + .008, Normal=nj); sp = (py < span)
        near_ = t.mixs(bl, t.emit(room.vmul(t.mix(.30, (1, 1, 1), tn)), 1), t.add(t.node('BsdfDiffuse', Color=cloth.scale(.55)), t.emit(cloth, .03))); near_ = t.mixs(sp, near_, t.node('BsdfDiffuse', Color=t.vec(.070, .088, .105).scale(rf * .5 + .7)))
        deep = tn.vmul((.125, .155, .185)).scale((rr[1] * .9 + .45) * (r0[1] * .95 + .50) * (t.white(t.vec((cv / 5).floor(), sd, 4.4)) * .7 + .65) * (1 - sp * .45)); far_ = t.add(t.node('BsdfDiffuse', Color=t.mix(bl * (1 - sp) * .85, deep, cloth.scale(.62))), t.emit(t.vec(*warm).scale(lamp_on * (1 - sp) * w * power * .10), 1)); behind = t.mixs(off, near_, far_)
        k = t.fmix(off, k, (k * 1.04 + .03).min(1)); gl = t.mixs(k * (1 - sp * .34), behind, g)
        fr_ = t.pbr(t.vec(*frame).scale(r0[1] * .5 + .75) if frame else pick(t, t.white(t.vec(_own(t), 11.3, 4.7)), TRIM), .34, fmet); thin = 1 - far * .6
        if punch:
            ww, wh = punch; ww, wh = ((q0[1] * .55 * ww + ww * .72).min(bay - .30), q0[2] * .32 * wh + wh * .76) if walls else (t.val(ww), t.val(wh)); x0, y0 = (ww * -1 + bay) * .5, (wh * -1 + fh) * .42; hole = (px > x0) * (px < x0 * -1 + bay) * (py > y0) * (py < y0 + wh); ed = ((px - x0).min(x0 * -1 + bay - px) < .07).max((py - y0).min(y0 + wh - py) < .07).max((px - bay * .5).abs() < (.035 if walls else -1))
            sh = (y0 + wh - py).step(.0, .55, .30, 1) * (px - x0).step(0, .30, .55, 1); gl = t.mixs(sh * -1 + 1, gl, t.node('BsdfDiffuse', Color=(.012, .012, .013))); wc = t.vec(*wall)
            if walls: wc = t.ramp(q0[0], [(i / len(walls), q) for i, q in enumerate(walls)]); wc.k.node.color_ramp.interpolation = 'CONSTANT'
            wc = wc.scale((r0[1] - .5) * .24 + 1); n1 = t.noise(P, .35, 4, .62); n2 = t.noise(P, 5, 3, .65); st = t.noise(P.vmul((1.2, 1.2, .05)), 1.0, 4, .65).step(.45, .80); jt = 1 - ((py < .035).max((px < .02))) * .35 * (1 - far); sill = (py > y0 - .10) * (py < y0) * (px > x0 - .10) * (px < x0 * -1 + bay + .10) * (1 if walls else 0)
            wn = t.mix(st * streak, wc.scale((n1 - .5) * .20 + (n2 - .5) * .14 + 1).scale(jt), (.17, .155, .135)); wn = t.mix(sill * .7, wn, (.72, .71, .68)); wl = t.mixs(dist.step(420, 900), t.pbr(wn, wrough + n2 * .15 - .07, normal=t.bump(n2 * .4 + jt, .01, .4), spec=.4), t.node('BsdfDiffuse', Color=t.mix(sill * .5, wc, (.72, .71, .68)).scale(rf * .10 + .92)))
            if ivy:      # leaves climb up from the first floor and leave the windows free, some of them carry blossoms
                lf = t.noise(P, 1.7, 4, .75); gw = (t.white(t.vec(sd, 8.1, 6.2)) < ivy) * ((t.noise(P, .075, 4, .6) - .5) * 2.4 + (lf - .5) * 1.1 + .44 - v * .022).step(0, .08); lc = t.mix(lf.step(.32, .68), (.020, .048, .011), (.095, .185, .038)); lc = t.mix((t.white(t.vec(sd, 2.9, 4.4)) < .25) * n2.step(.47, .56) * .85, lc, (.52, .050, .25)); wl = t.mixs(gw, wl, t.pbr(lc, .75, normal=t.bump(lf, .30, .9), spec=.25))
            hole = t.fmix(dist.step(900, 2000) * .7, hole, .35)      # windows far away are smaller than a pixel, so they melt into the wall and do not crawl
            return t.mixs(hole, wl, t.mixs(ed * thin, gl, fr_))
        m = ((px < mull * .5) + (px > bay - mull * .5)).min(1).max(((py - span).abs() < .035).max(py < .04)) * thin
        if pier: pw = (a / pier).frac() * bay * pier; m = m.max(((pw < .17).max(pw > bay * pier - .17)) * (1 - far * .35))
        return t.mixs(m, gl, fr_)
    return material(name, b)
def _own(t, lots=0): return t.objloc().dot((.37, .71, .13))      # one number per building
def pick(t, x, cols):
    """One colour out of a list, chosen by x between 0 and 1."""
    c = t.ramp(x, [(i / len(cols), q) for i, q in enumerate(cols)]); c.k.node.color_ramp.interpolation = 'CONSTANT'; return c
TRIM = ((.60, .62, .64), (.76, .75, .72), (.105, .11, .118), (.60, .62, .64), (.36, .25, .155), (.76, .75, .72), (.62, .52, .39), (.20, .215, .225))
def trim(name='TowerTrim'):
    """Floor edges, fins and frames of the glass towers: bright or white metal, graphite, bronze or champagne. Each building has one."""
    return material(name, lambda t: t.pbr(pick(t, t.white(t.vec(_own(t), 11.3, 4.7)), TRIM), .34, .75))
def cladding(name='TowerClad', cols=((.69, .68, .65), (.73, .725, .705), (.66, .62, .545), (.71, .695, .66), (.58, .585, .575), (.73, .725, .705), (.63, .565, .48), (.69, .68, .65))):
    """White and pale stone panels of the towers, one tone for each building, with faint rain streaks. Within 450 m single panels of 1.5 by 1.2 m differ a little in tone, with thin open joints between them."""
    def b(t):
        P = t.pos(); u, v, _ = t.uv().xyz(); a, c = u / 1.5, v / 1.2; n = t.noise(P.vmul((1, 1, .14)), .42, 3, .62); near = t.node('CameraData', out='View Distance').step(140, 450, 1, 0); pan = t.white(t.vec(a.floor(), c.floor(), _own(t)))
        jt = ((a.frac() - .5).abs() < .017).max((c.frac() - .5).abs() < .017) * near; return t.pbr(pick(t, t.white(t.vec(_own(t), 6.1, 8.4)), cols).scale((n - .5) * .24 + 1).scale(((pan - .5) * .11 * near + 1) * (1 - jt * .42)), .46, spec=.4)
    return material(name, b)
WTR = ASSETS / 'water_v2'
def seq(t, n, co, frames=240):
    """One of the looping water maps, picture by picture with the film."""
    e = t.n('TexImage', interpolation='Cubic'); p = str(WTR / f'{n}_000.exr'); im = next((i for i in D.images if i.filepath == p), None) or D.images.load(p); im.source = 'SEQUENCE'; im.colorspace_settings.name = 'Non-Color'; e.image = im; q = e.image_user; q.frame_duration = frames; q.frame_start = 0; q.frame_offset = -1; q.use_cyclic = True; q.use_auto_refresh = True; link(t.t, co, e.inputs[0]); return S(t.t, e.outputs[0])
def slopes(t, P, big=1.0, small=1.0, tiny=.7):
    """Slope of the water at P, summed from three turned and scaled copies of the wave maps."""
    x, y, _ = P.xyz(); sx, sy = t.val(0), t.val(0)
    for n, tile, deg, amp in (('a', 37.0, 24, big), ('a', 61.0, -41, big * .7), ('b', 6.1, 12, small), ('b', 2.3, -33, tiny)):
        c_, s_ = cos(radians(deg)), sin(radians(deg)); q = seq(t, n, t.vec((x * c_ + y * s_) / tile, (y * c_ - x * s_) / tile, 0)); a, b, _ = q.xyz(); sx = sx + (a * c_ - b * s_) * amp; sy = sy + (a * s_ + b * c_) * amp
    return sx, sy
def gusts(t, P, size=.018, lo=.30, hi=1.15):
    """Patches where the wind ruffles the water, and smooth ones between them. They drift."""
    tm = t.time(); return t.noise(P.vmul((1, .45, 1)).vadd(t.vec(tm * .9, tm * .5, 0)), size, 4, .6, w=tm * .05).step(.34, .68, lo, hi)
def nets(t, P, size=9.0, deg=31):
    """Sunlight gathered by the waves into moving nets of thin lines, as a colour with mean value 1. size: metres until the pattern repeats."""
    x, y, z = P.xyz(); c_, s_ = cos(radians(deg)), sin(radians(deg)); return seq(t, 'c', t.vec((x * c_ + y * s_) / size, (y * c_ - x * s_) / size + z * .13, 0))._v('MINIMUM', (7, 7, 7))
CALM, CANAL_TINT = 1.0, (.85, (1, .885, 1.07))      # CALM 1 suits a grade that gives turquoise much more colour (table HUE in src/post.py). With the grade from before the swarm, 0 is right. CANAL_TINT: strength and tint of the canal
def pale(t, c, keep, tint=(1, 1, 1)):
    """Water colour with less strength: keep 1 leaves it as it is, 0 makes it grey."""
    l = c.dot((.2126, .7152, .0722)); return t.mix(CALM, c, t.mix(keep, t.vec(l, l, l), c).vmul(tint))
def fresnel(n, I): return ((1 - n.dot(I).max(0)).max(0) ** 5 * .975 + .022).min(1)
def under(I, n):
    """Direction of the line of sight below the surface."""
    e = 1 / 1.333; ci = n.dot(I).max(.02); return n.scale(ci * e - (1 - (1 - ci * ci) * (e * e)).max(0).sqrt()).vsub(I.scale(e))
def water(name='Water', deep=(.0035, .050, .058), shallow=(.012, .150, .150), chop=1.0, clear=False):
    """Canal, sea and river. The slopes come from a calculated sea, so the sky and the buildings break up in the water as they do in life.
    clear: you see through it to the bed, which does the colour itself. Its first UV value is the depth of the water in metres."""
    def b(t):
        P = t.pos(); tm = t.time(); I = t.inc(); wind = gusts(t, P); lp = t.n('LightPath'); dep = t.uv().xyz()[0] if clear else None; edge = dep.step(0, .55, .30, 1) if clear else 1; calm = 1 if clear else P.vsub((0, 60, 0)).vmul((1, 1, 0)).length().step(700, 1300, .17, 1); sx, sy = slopes(t, P, edge * calm * .80 * chop, wind * edge * calm * chop, wind * edge * calm * .75 * chop)      # sheltered between the quays, livelier out at sea
        n = t.vec(sx * -1, sy * -1, 1).norm(); f = fresnel(n, I); g = t.node('BsdfGlossy', Color=(1, 1, 1), Roughness=.018, Normal=n)
        if clear:
            body = t.node('BsdfRefraction', Color=(.97, 1, 1), Roughness=0, IOR=t.fmix(t.node('NewGeometry', out='Backfacing'), 1.33, .752), Normal=n); w = t.mixs(f, body, g)
            lace = foam(t, P, dep + t.noise(P, 1.3, 4, .6) * .06 - .03, .055); w = t.mixs(lace, w, t.node('BsdfDiffuse', Color=(.84, .87, .86), Normal=(0, 0, 1)))
            return t.mixs(S(t.t, lp.outputs['Is Shadow Ray']).max(S(t.t, lp.outputs['Is Diffuse Ray'])), w, t.node('BsdfTransparent', Color=(.86, .96, .97)))
        k = t.noise(P, .03, 4, .6).step(.35, .7); col = t.mix(k, deep, shallow); body = t.add(t.node('BsdfDiffuse', Color=col, Normal=n), t.emit(col, .30))
        return t.mixs(S(t.t, lp.outputs['Is Diffuse Ray']), t.mixs(f, body, g), t.node('BsdfDiffuse', Color=(.17, .21, .22)))      # what the water throws up onto walls and bridges is mostly sky
    return material(name, b)
def lap(t, P):
    """Height of the thin film that runs up the sand and back, in metres, and the highest it gets. Every stretch of shore has its own moment."""
    tm = t.time(); ph = t.noise(P, .10, 3, .5) * 22; h = t.noise(P, .75, 5, .6) * .110 - .012; return h + (tm * 1.45 + ph).sin() * .022 + (tm * 2.3 + ph * 1.7).sin() * .010, h + .032
def foam(t, P, e, w):
    """Lace of small bubbles along the line e = 0, w metres deep. It is torn into pieces and drifts a little."""
    tm = t.time(); q = P.vadd(t.vec((tm * .7).sin() * .10, (tm * .6 + 1).sin() * .10, 0)); cell = t.voro(q.vadd(t.noise(q, 2.1, 3, out=1).scale(.35)), 5.5, 'DISTANCE_TO_EDGE'); gap = t.noise(q, .55, 4, .65).step(.44, .62); return (e / w).abs().step(.25, 1, 1, 0) * (cell.step(.03, .16, 1, .12)) * gap * .85
def dancing(t, P, sizes=6.1):
    """Sunlight thrown up from moving water: use as light on walls and undersides just above it. Mean value 1, and 0 on faces that look up, which it cannot reach."""
    x, y, z = P.xyz(); s_ = sizes * 1.475; return t.nor().xyz()[2].step(.35, .75, 1, 0) * (seq(t, 'c', t.vec(x / s_, y / s_ + z * .13, 0)).xyz()[1].min(2) * .20 + seq(t, 'c', t.vec(y / (s_ * 1.63), x / (s_ * 1.63) + z * .09 + .3, 0)).xyz()[1].min(2) * .17 + .62)      # it came back from the waves over some metres of air, so the lines are softer than those on the bed
SPRAY = ASSETS / 'water_drops'; CELLS = dict(jet=(2, 8, 48, 1536, 480), fall=(8, 4, 96, 320, 1024))      # cells across and down, moments, size of a cell. Made by src/spray.py
def spray(t, kind, u, v, moment, step=0.0, wide=1.0, high=1.0):
    """Thrown or falling water at u, v (0 to 1 over the picture), one calculated moment for every picture of the film. moment moves the start, so neighbours differ.
    Returns how much it hides, and how much sunlight the strands in front leave over: the cover is looked up a second time, step metres nearer to the sun. wide, high: size of the picture in metres."""
    nx_, ny_, n, w, h = CELLS[kind]; m = (t.time() * L.FPS + moment + .02).floor()._m('MODULO', n); cell = (m / 3 + .001).floor(); ch = m - cell * 3; cx = cell._m('MODULO', nx_); cy = (cell / nx_ + .001).floor()
    def at(u, v): r, g, b = t.img(SPRAY / f'{kind}.png', t.vec((u.max(1 / w).min(1 - 1 / w) + cx) / nx_, 1 - (cy + 1 - v.max(1 / h).min(1 - 1 / h)) / ny_, 0), True).xyz(); q = r * (ch < .5) + g * ((ch - 1).abs() < .5) + b * (ch > 1.5); return q * q * (u > 0) * (u < 1) * (v > 0) * (v < 1)
    side = t.node('Tangent', props=dict(direction_type='UV_MAP')).dot(L.KEY); return at(u, v), 1 - at(u + side * (step / wide), v + L.KEY[2] * step / high) * .64
def white_water(t, al, light, key=None, sun=(1.98, 1.71, 1.37), shade=(1.06, 1.08, 1.12)):
    """Thrown drops scatter light to all sides, so their brightness only depends on how much sun reaches them. It is given off as light of its own: that way every ray sees the exact cover and no noise eats the drops.
    key: direction of the lamp to test for shadow, None for always in the sun. The direction is shaken a little, so the edge of the shadow is soft."""
    c = t.vec(*sun)
    if key: r = t.n('Raycast'); link(t.t, t.pos(), r.inputs[0]); link(t.t, t.white(t.pos().scale(91.7), 1).vsub((.5, .5, .5)).scale(.05).vadd(tuple(key)), r.inputs[1]); link(t.t, 380.0, r.inputs[2]); c = t.mix(S(t.t, r.outputs[0]), sun, shade)
    return t.emit(c, (al * .48 + .61) * light)
def jet_spray(name='JetSpray'):
    """A thrown jet. The object's colour carries the second it starts, its moment and its length compared with the calculated one."""
    def b(t):
        u, v, _ = t.uv().xyz(); t0, mo, k_ = t.node('ObjectInfo', out='Color').xyz(); front = (((t.time() - t0) * 36 * k_ - (u * 56 - 1) * k_) / 3).clamp(); al, light = spray(t, 'jet', u, v, mo, .4, 56, 17.5); d_ = t.node('CameraData', out='View Distance'); run = u * 56 - t.time() * 36 * k_; torn = t.noise(t.vec(run * .55, v * 17.5 * 3.2, mo), 1.0, 5, .72).step(.40, .66); near = d_.step(60, 170, 1, 0)
        return white_water(t, al, light, L.KEY), al * front * d_.step(24, 80) * (1 - near * .92 * (1 - torn)) * .97, None      # a jet close to the lens is blown up into a solid white tube, so it fades in while the camera moves away, and close by it is torn into strands and drops that travel with the water
    return material(name, b)
def fall_spray(name='FallSpray'):
    """A tall fall on two crossed pictures. The one that faces the camera shows, the other fades out."""
    def b(t):
        u, v, _ = t.uv().xyz(); mo = t.node('ObjectInfo', out='Color').xyz()[0]; h = t.inc().vmul((1, 1, 0)).norm(); face = t.node('NewGeometry', out='True Normal').vmul((1, 1, 0)).norm().dot(h).abs().step(.38, .80); al, light = spray(t, 'fall', u, v, mo, 1.4, 48, 338)
        return white_water(t, al, light, None, (1.67, 1.66, 1.60)), al * face * .95, None
    return material(name, b)
def jet_foam(name='JetFoam'):
    """Churned white water where a jet comes down, torn into lace further out."""
    def b(t):
        x, y, _ = t.ob().xyz(); t0, mo, _ = t.node('ObjectInfo', out='Color').xyz(); r = t.vec(x, y, 0).length(); tm = t.time() + mo; age = t.time() - t0; q = t.vec(x, y, 0).scale(1 / (r * .16 + .75)); n = t.noise(q, 2.2, 5, .72, w=tm * 1.7); cell = t.voro(q.vadd(t.noise(q, 1.6, 3, w=tm * .8, out=1).scale(.7)), 2.6, 'DISTANCE_TO_EDGE').step(.02, .20, 1, .08)
        core_ = (r * r * -.42).exp() * n.step(.30, .55); lace = cell * n.step(.40, .62) * r.step(1.0, 5.2, .75, 0); return t.node('BsdfDiffuse', Color=(.84, .88, .90)), (core_ + lace).min(1) * .92 * age.step(0, .5) * r.step(age * 3.2 - .5, age * 3.2 + .5, 1, 0), None
    return material(name, b)
def wake_water(name='Wake'):
    """Waves and foam behind a boat, calculated in src/spray.py. The waves stand still against the boat, the foam stays where it is in the water."""
    def b(t):
        u, v, _ = t.uv().xyz(); P = t.pos(); I = t.inc(); tm = t.time(); n1 = t.noise(P, 1.5, 5, .70, w=tm * .45); n2 = t.noise(P, 5.5, 4, .7, w=tm * .9); q, gx, gy = t.img(SPRAY / 'wake.png', t.vec(u + (n1 - .5) * .030, v + (n2 - .5) * .024, 0), True).xyz(); gx, gy = gx - .502, gy - .502; n = t.node('VectorTransform', props=dict(vector_type='VECTOR', convert_from='OBJECT', convert_to='WORLD'), Vector=t.vec(gx * -1, gy, 1)).norm(); f = fresnel(n, I); c = pale(t, t.vec(.013, .181, .203), *CANAL_TINT)
        lace = (n1 * .6 + n2 * .4 + q * .22).step(.50, .62) * (q * 2.6).min(1); w = t.mixs(f, t.add(t.node('BsdfDiffuse', Color=c), t.emit(c.vmul((1.2, .32, .128)))), t.node('BsdfGlossy', Color=(1, 1, 1), Roughness=.03, Normal=n)); return t.mixs(lace, w, t.node('BsdfDiffuse', Color=(.82, .87, .89))), ((gx * gx + gy * gy).sqrt() * 9 - .08).clamp().max(lace) * .94, None
    return material(name, b)
def open_water(name='CanalWater', drop=0.0, city=False):
    """Canal and basin, and with city=True also the round canal and the sea. The bed is seen through the water: red goes first, then green, so shallow water is turquoise and deep water blue. Sheltered canals lie calm, the sea shows wind patches and swell.
    drop: how far the water lies below the city floor, in metres. Then the far quay wall shows, and only the water covers what lies below. The basin lies level with the canal in front of the tower, so there it is 0."""
    def b(t):
        P0 = t.pos(); I = t.inc(); P = P0.vsub(I.scale(P0.vmul((1, 1, 0)).length().step(100, 150) * drop / I.xyz()[2].abs().max(.04))) if drop else P0; tm = t.time(); lp = t.n('LightPath')
        teal = (1.2, .32, .128)
        if city:
            def shore(p):
                x, y, _ = p.xyz(); a = x.abs() - 30; b_ = (t.vec(x - L.RCANAL[0], y - L.RCANAL[1], 0).length() - L.RCANAL[2]).abs() - L.RCANAL[3]; c = p.vmul((1, 1, 0)).length() - 96; return a.min(b_).min(c), (x * .0021 + 1).sin() * 170 + (x * .0057).sin() * 90 + L.COAST - y
            q0, s0 = shore(P0); q1, s1 = shore(P); wob = t.noise(P0, .02, 4) * 40 - 20; s0, s1 = s0 + wob, s1 + wob; sea = (s1 < 0); x, y, _ = P.xyz(); off = s1 * -1
            for ix, iy, _, ir, *_r in L.FAR_RINGS: off = off.min(t.vec(x - ix, y - iy, 0).length() - 980 * ir / 450)
            off = off.max(0); size = sea * -.0068 + .0085; wind = gusts(t, P, size, .28, 1.2); amp = sea * .50 + .24; Q = P.scale(1 - sea * .915); dep = (1 - sea) * (P.vmul((1, 1, 0)).length().step(96, 240) * (3.6 - q1.step(-16, 0) * 2.8) + 3.3) + sea * (off * .026 + .6 + (t.noise(P, .0045, 4, .6) - .5) * 9 * (off * -.004).exp()).max(.4); own = t.mix(sea, teal, (.32, .32, .32)); keep, tint = sea * -.05 + .85, t.mix(sea, (1, .55, .58), (1, .97, 1.02)); near = P.vmul((1, 1, 0)).length().step(100, 150, 1, 0); keep, tint = t.fmix(near, keep, CANAL_TINT[0]), t.mix(near, tint, CANAL_TINT[1])      # the outer basin has the same tint as the inner one
        else: wind = gusts(t, P, .0085, .25, 1.2); amp, Q, dep, own = .24, P, t.val(3.3), teal; keep, tint = CANAL_TINT
        sx, sy = slopes(t, Q, amp, wind * amp * 1.1, wind * amp * .8); n = t.vec(sx * -1, sy * -1, 1).norm(); f = fresnel(n, I); T_ = under(I, n); bed = P.vadd(T_.scale(dep.min(5) / T_.xyz()[2].abs().max(.3))); way = dep * 2.35; e = lambda a: (way * -a).exp()
        g1 = t.noise(bed, .22, 5, .65); g2 = t.noise(bed, 1.6, 4, .7); sand = t.mix(g1.step(.28, .74), (.17, .185, .15), (.43, .395, .33)).scale(g2 * .5 + .70); c = sand.vmul(t.vec(e(.42), e(.076), e(.054))).vadd(t.vec(.003, .042, .080).scale(1 - e(.14))); c = pale(t, c, keep, tint); a_ = t.node('CameraData', out='View Distance').step(60, 260, .50, 0)
        body = t.add(t.node('BsdfDiffuse', Color=c.scale((1 - a_) * .88)), t.add(t.node('BsdfDiffuse', Color=c.vmul(nets(t, bed, 8.2)).scale(a_ * .36), Normal=t.vec(*L.KEY)), t.emit(c.vmul(own)))); g = t.node('BsdfGlossy', Color=(1, 1, 1), Roughness=.018, Normal=n)      # own: a little light of its own. The banks and trees round a canal throw greener light in than the blue sky, and without it the water in the shade is a flat blue
        w = t.mixs(f, body, g)
        if city: surf = sea * (s1 + t.noise(P, .05, 4, .6) * 16 - 4).step(-13, -2) * t.fmix(t.node('CameraData', out='View Distance').step(250, 800), t.noise(P.vadd(t.vec(tm * .8, tm * .5, 0)), .35, 5, .7).step(.40, .58), .40); w = t.mixs(surf * .5, w, t.node('BsdfDiffuse', Color=(.80, .84, .84)))
        if drop: wall = (q1.min(s1) > 0) * (s1 > 25); w = t.mixs(wall, w, t.node('BsdfDiffuse', Color=t.vec(.34, .31, .27).scale(t.noise(P0, .4, 4, .6) * .5 + .7)))
        w = t.mixs(S(t.t, lp.outputs['Is Diffuse Ray']), w, t.node('BsdfDiffuse', Color=(.17, .21, .22))); return (w, q0.min(s0) < 0, None) if city else w      # what the water throws up onto walls and bridges is mostly sky
    return material(name, b)
def paving(name='Paving', wet=.36):
    """The stone floor of the canal, the promenade and the terraces, laid out by its place on the map."""
    b = slabs(False, wet * .8)
    return material(name, b)
def fabric(name, color):
    """Thin petal or cloth: pale at the foot and at the rim, a fan of fine veins, tone changes from piece to piece, sunlight shines through."""
    c0 = tuple(hexc(color)[:3])
    def b(t):
        u, s, _ = t.uv().xyz(); r = t.white(t.vec(u.floor(), 1, 1)); x = (u.frac() - .5) * 2; vein = ((x * (s * -.45 + 1) * 13 + r * 6).sin().abs()).step(0, .30, 1, 0) * s.step(.05, .35) * s.step(1.02, .60)
        c = t.mix((s.step(0, .45, .55, 0) + s.step(.55, 1.0) * .34 + x * x * .16).min(.8), c0, (.90, .62, .70)).scale((1 - vein * .22) * (r * .40 + .78)); return t.mixs(.50, t.pbr(c, .55, spec=.3), t.node('BsdfTranslucent', Color=c.vmul((1.25, .95, 1.05))))
    return material(name, b)
def lawn(name='Lawn', a='293f1f', c='486535'):
    """Living roofs and the ground in planting beds: cushions of low plants in drifts of several kinds, moss green, grey green, gold and russet, with carpets of small flowers. Far away the cushions fade to their mean."""
    def b(t):
        P = t.pos(); Q = P.vmul((1, 1, .4)); far = S(t.t, t.n('CameraData').outputs['View Distance']).step(120, 520, 1, 0); n = t.noise(P, .09, 6, .65); m = t.noise(P, .27, 5, .62); e = t.noise(P.vadd((31, 7, 0)), .33, 4, .6); f = t.noise(Q, 19, 3, .7); r, r2, r3 = t.voro(Q, 2.7, 'F1', out='Color').xyz(); r, r2 = (r - .5) * far + .5, (r2 - .5) * far + .5; dome = t.voro(Q, 2.7).step(.12, .72, 1, 0) * far + (1 - far) * .5
        g = t.mix(n.step(.3, .7), a, c); g = t.mix(m.step(.55, .66) * .75, g, '6d7038'); g = t.mix(e.step(.56, .66) * .75, g, '74503a'); g = t.mix(e.step(.42, .33) * .7, g, '435a40'); g = t.mix(m.step(.42, .30) * .6, g, '223814')
        bl = t.mix(n > .5, t.mix(r3 > .5, 'b9b39c', 'b08d38'), t.mix(r3 > .5, 'a84c7c', '7a60a8')); g = t.mix((r2 > .58) * ((n - .5).abs() * 3 + m * .8).step(.70, .82) * .7, g, bl); g = g.scale((r * .5 + .76) * (dome * .55 + .70) * (f * .7 + .65))
        return t.mixs(S(t.t, t.n('LightPath').outputs['Is Diffuse Ray']), t.pbr(g, .85, normal=t.bump(dome * .8 + f * .5, .07, .8), spec=.25), t.node('BsdfDiffuse', Color=(.066, .088, .034)))      # bounced light needs only the mean colour
    return material(name, b)
def city_floor(t, P, n, f, m, hf, R, W, k, j, cnt, ft, fr_, th, dr, ds, tp, inland):
    """Everything between the canals, drawn in metres from the middle of each block: streets with verges, bicycle lanes and crossings, squares with patterned stone, beds and basins,
    courtyards with communal gardens, parks with mown, wild and shaded parts. Gives the colour, the relief and the share of wet, shiny stone."""
    x, y, _ = P.xyz(); u, v = (ft - .5) / cnt * R * (2 * pi), (fr_ - .5) * W; h1, h2 = (tp * 7.13 + .21).frac(), (tp * 17.71 + .37).frac(); far = S(t.t, t.n('CameraData').outputs['View Distance']).step(500, 1700, 1, 0)
    def rect(a, b, hx, hy, r): a, b = a.abs() - (hx - r), b.abs() - (hy - r); return (a.max(0) ** 2 + b.max(0) ** 2).sqrt() + a.max(b).min(0) - r      # distance to a rounded rectangle, negative inside
    cl = t.voro(P, 1.7, 'F1', out='Color'); a1, a2, a3 = cl.xyz(); a1, a2 = (a1 - .5) * far + .5, (a2 - .5) * far + .5; dome = t.voro(P, 1.7).step(.15, .75, 1, 0); lift = dome * far + (1 - far) * .5
    # planting seen from above: leafy cushions, dark between them, with drifts of flowers
    leafy = t.mix(a1, (.017, .040, .012), (.062, .108, .030)).scale(lift * .9 + .35); hue = (n * 3.1 + h1 * 1.7 + (a3 - .5) * .22).frac(); bloom = t.ramp(hue, [(0, 'a01f63'), (.22, 'd9583f'), (.40, 'efe4d2'), (.58, '7a57b8'), (.78, 'c2347f'), (1, 'e3a838')]).scale(a2 * .5 + .62)
    drift = (m + (f - .5) * .5).step(.47, .60); bed = t.mix((a2 > .36) * drift * .92, leafy, bloom)
    # grass: tone patches, clover, dry spots, mowing stripes
    lawn = t.mix(n.step(.32, .68), (.027, .062, .017), (.062, .112, .034)); lawn = t.mix(m.step(.56, .80) * .55, lawn, (.150, .135, .060)); lawn = t.mix(m.step(.42, .20) * .7, lawn, (.018, .042, .012)).scale(f * .7 + .65)
    # stone: slabs that differ a little, joints, stains and worn lines
    slab = t.white(t.vec((u / 1.2).floor(), (v / 1.2).floor(), tp * 97)); wear = (n - .5) * .55 + (f - .5) * .45 + 1; tone = t.mix(h2, (.375, .370, .355), (.305, .315, .325)); stone = tone.scale(((slab - .5) * .22 * far + 1) * wear); dark = t.mix(h1, (.115, .118, .122), (.200, .135, .098)).scale(wear)
    # parks: paths that wind between cells, each cell mown in its own direction or left wild, shade plants under the woods, beds along the paths
    q = P.vadd(t.noise(P, .012, 3, out=1).scale(46)).vmul((1, 1, 0)); e1 = t.voro(q, .021, 'DISTANCE_TO_EDGE'); c1, c2, c3 = t.voro(q, .021, 'F1', out='Color').xyz(); wood_ = (x * .021 + 2).sin() * (y * .019).sin() + (x * .05).sin() * (y * .043 + 1).sin() * .6
    mow = ((t.fmix(c2 > .5, x * .80 + y * .60, y * .83 - x * .55) / 5.2).frac() > .5) * 2 - 1; mown = lawn.scale(mow * .11 * far + 1); wild = t.mix((m * .7 + f * .5).step(.42, .74), (.036, .066, .018), (.128, .136, .054)).scale(f * .8 + .55); wild = t.mix((a3 > .90) * (n > .47) * .8, wild, bloom)
    g = t.mix(c1 > .60, mown, wild); g = t.mix(wood_.step(-.05, .30) * .85, g, t.mix(a1, (.016, .030, .010), (.040, .066, .020)).scale(lift * .7 + .45)); e2 = e1 + (f - .5) * .012; side = (c3 > .42) * (e1 > .036) * (e2 < .078); g = t.mix(side, g, bed); g = t.mix(e2.step(.052, .030) * (1 - side) * .6, g, (.155, .130, .080)); path = e1 < .031; gravel = t.vec(.345, .318, .270).scale(hf * .3 + .85); park = t.mix(path, g, gravel); soft = ((c1 > .60) * .6).max(wood_.step(-.05, .30) * .85).max(side) * (1 - path) * (tp < .40)      # only wild grass, undergrowth and beds have cushions
    # courtyards: two lawns inside a hedge on the axis, small house gardens on both sides of it, green strips at the short ends
    s1 = rect(u.abs() - 17.5, v, 15.0, 8.6, 4); inside = lawn.scale(((u + v) / 4.4).frac().step(.46, .54) * .14 * far + .93); uw = u + (v > 0) * 5; plot = t.white(t.vec((uw / 12.6).floor(), (v / 13.0).floor(), tp * 53)); s5 = rect(((uw / 12.6).frac() - .5) * 12.6, ((v.abs() - 10.6) / 13.0).frac() * 13 - 6.5, 5.7, 6.0, 1.6)
    yard = t.mix((s5 > -1.0) * (plot < .72), t.mix(plot > .34, wild, inside.scale(plot * .5 + .72)), bed); yard = t.mix(plot > .80, yard, stone); yard = t.mix(s5 > 0, yard, stone); axis = t.mix(s1 < 0, stone, bed); axis = t.mix(s1 < -1.2, axis, inside); axis = t.mix((s1 < -4.4) * (s1 > -5.5), axis, gravel); court = t.mix(v.abs() > 10.6, axis, yard); s6 = rect(ds - 11.4, v, 4.2, 26, 2.4); court = t.mix(s6 < .4, court, stone); court = t.mix(s6 < 0, court, bed); court = t.mix(s6 < -1.4, court, inside)
    # squares: rings round a basin, rows of flower beds, or long waves of dark and light stone
    rho = (u * u + v * v).sqrt(); ang = v._m('ARCTAN2', u) / (2 * pi) + .5; arc = (((ang * 8).frac() - .5).abs() - .36) * rho * (2 * pi / 8); r_ = ((rho - 17.5).abs() - 4.2).max(arc); ringed = ((rho / 8).frac() < .13).max(((ang * 32).frac() < .05) * (rho > 24)); A_ = t.mix(ringed, stone, dark); A_ = t.mix(r_ < 0, A_, bed); A_ = t.mix(r_ < -1.1, A_, inside); pool = rho < 8.4; A_ = t.mix(rho < 9.3, A_, (.44, .43, .41)); A_ = t.mix(pool, A_, (.010, .070, .085))
    cu_, cv_ = ((u + 60) / 12).frac() * 12 - 6, ((v + 40) / 10).frac() * 10 - 5; s2 = rect(cu_, cv_, 4.75, 3.55, 1.5); keep = dr.min(ds) > 11; B_ = t.mix(((cu_.abs() - 6).abs() < .34).max((cv_.abs() - 5).abs() < .34), stone, dark); B_ = t.mix((s2 < .35) * keep, B_, (.43, .42, .40)); B_ = t.mix((s2 < 0) * keep, B_, bed); B_ = t.mix((s2 < -1.0) * keep * (t.white(t.vec(((u + 60) / 12).floor(), ((v + 40) / 10).floor(), tp * 31)) > .30), B_, inside)
    w_ = v + (u * .085 + h1 * 9).sin() * 5.5 + (u * .033).sin() * 6; lane = (w_ / 8.4).floor(); C_ = t.mix((w_ / 8.4).frac() < .30, stone, dark); s4 = rect(((u + lane * 7 + 90) / 23).frac() * 23 - 11.5, (w_ / 8.4).frac() * 8.4 - 5.3, 10.2, 2.55, 2.3); C_ = t.mix((s4 < .35) * keep, C_, (.43, .42, .40)); C_ = t.mix((s4 < 0) * keep, C_, bed); C_ = t.mix((s4 < -.9) * keep * ((lane * .5).frac() > .2), C_, inside)
    square = t.mix(h2 > .36, A_, B_); square = t.mix(h2 > .70, square, C_)
    land = t.mix(tp > .40, park, court); land = t.mix(tp > .86, land, square)
    # streets: wheel tracks, patches, lane lines, red bicycle lanes, crossings, verges with trees and flowers, pavers
    walk = (dr < 7.0).max(ds < 5.4) * inland; road = (dr < 3.6).max(ds < 2.7) * inland; asphalt = t.vec(.098, .099, .102).scale((n - .5) * .5 + (f - .5) * .35 + (hf - .5) * .15 + 1); asphalt = asphalt.scale(((dr - 1.8).abs() - .78).abs().step(.0, .42, 1.13, 1)); asphalt = t.mix((dr > 2.55) * (dr < 3.45) * (ds > 6), asphalt, t.vec(.150, .098, .080).scale(f * .5 + .72))
    asphalt = t.mix(((dr < .09) * ((th * 40).frac() < .5) * (ds > 9)).max((dr - 2.50).abs() < .07).max((ds < .08) * (dr > 9) * ((R / 6).frac() < .5)) * .8, asphalt, (.62, .62, .59)); zebra = ((ds - 4.4).abs() < 1.5) * (dr < 3.3) * ((dr / 1.1 + .25).frac() < .5); zebra = zebra.max(((dr - 5.6).abs() < 1.3) * (ds < 2.5) * ((ds / 1.0 + .25).frac() < .5)); asphalt = t.mix(zebra * .85, asphalt, (.62, .62, .59))
    pav = t.vec(.330, .330, .325).scale(((slab - .5) * .16 * far + 1) * wear); verge = ((dr - 5.45).abs() < .80) * (ds > 8.5) * (((u + 200) / 21).frac() < .84); verge = verge.max(((ds - 4.35).abs() < .55) * (dr > 10) * (((v + 200) / 17).frac() < .80)); pav = t.mix(verge, pav, t.mix(.65, bed, leafy)); pav = t.mix(((dr - 3.72).abs() < .13).max((ds - 2.80).abs() < .11), pav, (.44, .43, .41)); land = t.mix(walk, land, pav); land = t.mix(road, land, asphalt)
    green = (1 - road) * t.fmix(walk, soft, verge); return land, dome * far * green * 1.2, (tp > .86) * (h2 < .36) * pool * (1 - walk)
def ground():
    """City floor on one flat sheet. Ring roads and radial streets round the lake under the ring, blocks between them (parks, plazas, courtyards),
    quays along the canals, beaches, and all waterways. The same street plan is in city.py, so buildings and trees stand in the right places."""
    def ground(t):
        P = t.pos(); x, y, _ = P.xyz(); a = x.abs() - 30; qx, qy = x - L.RCANAL[0], y - L.RCANAL[1]; R = t.vec(qx, qy, 0).length(); b = (R - L.RCANAL[2]).abs() - L.RCANAL[3]; c = P.vmul((1, 1, 0)).length() - 96
        coast = (x * .0021 + 1).sin() * 170 + (x * .0057).sin() * 90 + L.COAST - y; d = a.min(b).min(c).min(coast + t.noise(P, .02, 4) * 40 - 20)
        n = t.noise(P, .035, 6, .65); f = t.noise(P, .5, 5, .65); m = t.noise(P, .16, 5, .65); hf = t.noise(P, 2.4, 4, .7)
        W, A0, ARC = L.STREETS; k = ((R - A0) / W); fr_ = k.frac(); k = k.floor(); cnt = (((k + .5) * W + A0) * (2 * pi / ARC) + .5).floor().max(4); off = (k * .618).frac(); th = (qy._m('ARCTAN2', qx) * (.5 / pi) + 1 + off).frac() * cnt; ft = th.frac(); j = th.floor()
        dr = ((fr_ - .5).abs() * -1 + .5) * W; ds = ((ft - .5).abs() * -1 + .5) / cnt * R * (2 * pi); tp = (k * .7549 + j * .5698 + 40).frac(); inland = R.step(2300, 2900, 1, 0)
        land, relief, wet = city_floor(t, P, n, f, m, hf, R, W, k, j, cnt, ft, fr_, th, dr, ds, tp, inland)
        quay = t.vec(.350, .345, .330).scale(((d / 1.5).floor() * .37).frac() * .16 + (n - .5) * .4 + (f - .5) * .3 + .92); quay = t.mix((d > 1.3) * (d < 3.7), quay, t.vec(.240, .150, .088).scale(((d / .30).floor() * .618).frac() * .4 + f * .4 + .55)); quay = t.mix(d < .55, quay, (.46, .45, .43)); land = t.mix(d.step(6.5, 7.5, 1, 0) * (coast > 25), land, quay); land = t.mix(coast.step(20, 45, 1, 0), land, t.vec(.50, .42, .29).scale(f * .3 + .82))
        wild = t.mix(n.step(.35, .65), (.030, .055, .016), (.095, .115, .042)).scale(f * .7 + .65); land = t.mix(y.step(2300, 2700), land, wild); f = f + relief
        ld = t.pbr(land, .85, normal=t.bump(f + hf * .3, .3, .5), spec=.3); tm = t.time(); I = t.inc(); wind = t.noise(P.vmul((1, .45, 1)).vadd(t.vec(tm * .9, tm * .5, 0)), .0085, 5, .62, w=tm * .04).step(.34, .68, .30, 1.2); calm = d.step(-90, -260, .20, 1); sx, sy = slopes(t, P, calm * .85, wind * calm, wind * calm * .7)      # sheltered canals lie almost still, the open sea does not
        ld = t.mixs(wet, ld, t.pbr(land, .06, spec=.5))      # basins on the squares
        ld = t.mixs(S(t.t, t.n('LightPath').outputs['Is Diffuse Ray']), ld, t.node('BsdfDiffuse', Color=(.170, .175, .130)))      # bounced light needs only the mean colour, so the renderer skips the whole pattern
        wn = t.vec(sx * -1, sy * -1, 1).norm()
        deep = d.step(-26, -1); wc = t.mix(deep, (.004, .042, .054), (.016, .108, .112)); wc = t.mix(d.step(-400, -120), (.002, .040, .072), wc); shal = t.val(0) if hasattr(t, 'val') else d * 0
        for ix, iy, _, ir, *_r in L.FAR_RINGS: di = t.vec(x - ix, y - iy, 0).length() - 980 * ir / 450; shal = shal.max((di.max(0) * -.0062).exp())
        shal = shal.max((((coast * -1).max(0)) * -.0075).exp() * (coast < 0)); wc = t.mix(shal * (d < -60) * .85, wc, (.012, .150, .160)); wc = wc.scale((dancing(t, P) - 1) * d.step(-60, -30, 0, .42) + 1); fr = (1 - wn.dot(I).max(0)).max(0) ** 5 * .975 + .022
        foam = t.noise(P.vadd(t.vec(tm * .3, tm * .2, 0)), 1.6, 5, .7).step(.50, .66) * d.step(-1.5, -.1) * .55; wt = t.mixs(fr.min(1), t.add(t.node('BsdfDiffuse', Color=wc), t.emit(wc, d.step(-60, -300, .12, .34))), t.node('BsdfGlossy', Color=(1, 1, 1), Roughness=.018, Normal=wn)); wt = t.mixs(foam, wt, t.node('BsdfDiffuse', Color=(.75, .80, .80))); wt = t.mixs(S(t.t, t.n('LightPath').outputs['Is Diffuse Ray']), wt, t.node('BsdfDiffuse', Color=(.17, .21, .22))); return t.mixs(d < 0, ld, wt)
    return material('Ground', ground)
