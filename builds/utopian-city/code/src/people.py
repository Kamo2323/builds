"""Animated people from Microsoft Rocketbox avatars (MIT). Writes work/people.blend.
Every collection stands on z=0, faces +Y and loops forever. Baked textures, motions and cloth are cached in work/people_*; delete those folders to rebuild."""
from core import *
import time, OpenImageIO as oiio
T0 = time.time(); PPL, ANI, TEX, CAC = ASSETS / 'people', ASSETS / 'anim', WORK / 'people_tex', WORK / 'people_cache'
for p in (TEX, CAC): p.mkdir(parents=True, exist_ok=True)
COL = dict(cream='EADFC9', white='EFECE4', sand='D2BB97', stone='B9AE9C', teal='2C8584', seafoam='9CC7B9', coral='E27F68', blush='E9BBA6', saffron='E3A238', navy='35435B', ivory='F0E4CC', linen='D3BF9B', sky='8FB2CF', lilac='B3A1D0', sage='A7B596', tan='9C7650', cocoa='5E4636')
BODY = ['Pelvis', 'Spine', 'Spine1', 'Spine2', 'Neck', 'Head'] + [f'{s} {b}' for s in 'LR' for b in ('Clavicle', 'UpperArm', 'Forearm', 'Hand', *[f'Finger{i}{j}' for i in range(5) for j in ('', '1', '2')], 'Thigh', 'Calf', 'Foot', 'Toe0')]

# ---------------------------------------------------------------- textures
def rd(p): c = oiio.ImageSpec(); c.attribute('oiio:UnassociatedAlpha', 1); b = oiio.ImageBuf(str(p), 0, 0, c); return b.get_pixels(oiio.UINT8).reshape(b.spec().height, b.spec().width, -1)
def wr(p, a):
    a = np.ascontiguousarray(np.clip(a, 0, 255).astype(np.uint8)); q = oiio.ImageSpec(a.shape[1], a.shape[0], a.shape[2], oiio.UINT8); q.attribute('oiio:UnassociatedAlpha', 1); b = oiio.ImageBuf(q); b.set_pixels(oiio.ROI(), a); b.write(str(p))
lin = lambda a: np.where(a > .04045, ((a + .055) / 1.055) ** 2.4, a / 12.92)
srgb = lambda a: np.where(a > .0031308, 1.055 * np.maximum(a, 1e-6) ** (1 / 2.4) - .055, a * 12.92)
def half(a, k=2): h, w, c = a.shape; return a.reshape(h // k, k, w // k, k, c).astype(np.float32).mean((1, 3))
def blur(a, n):
    for _ in range(n): a = (a + np.roll(a, 1, 0) + np.roll(a, -1, 0)) / 3; a = (a + np.roll(a, 1, 1) + np.roll(a, -1, 1)) / 3
    return a
def small(av, t, k=2):
    """Smaller copy of an untouched avatar texture."""
    if not (PPL / av / f'{t}.png').exists(): return None
    if k == 1: return PPL / av / f'{t}.png'
    f = TEX / f'{av}_{t}_{1024 // k}.png'
    if not f.exists(): wr(f, half(rd(PPL / av / f'{t}.png'), k) + .5)
    return f
def regions(av):
    """Which body part every texel of the body texture belongs to, from bone weights: T torso, A arm, L leg, H hand, F foot, X head."""
    f = CAC / f'reg_{av}.npy'
    if f.exists(): return np.load(f)
    me = avatar(av)['me']; N = 512; names = [g.name for g in avatar(av)['ob'].vertex_groups]
    code = np.zeros(len(names), int)
    for i, n in enumerate(names):
        n = n[6:]; code[i] = 1 + 'TALHFX'.index('X' if n == 'Head' else 'H' if 'Hand' in n or 'Finger' in n else 'F' if 'Foot' in n or 'Toe' in n else 'L' if 'Thigh' in n or 'Calf' in n else 'A' if 'Arm' in n or 'Forearm' in n else 'T' if n.startswith(('Pelvis', 'Spine', 'Neck')) or 'Clavicle' in n else 'X')
    vr = np.zeros((len(me.vertices), 7))
    for v in me.vertices:
        for g in v.groups: vr[v.index, code[g.group]] += g.weight
    uv = np.zeros(len(me.loops) * 2, np.float32); me.uv_layers[0].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2); out = np.zeros((N, N), np.uint8)
    F = [p for p in me.polygons if p.material_index == avatar(av)['slot']['body']]; root = {}                      # whole UV islands get one part, so seams stay clean
    def find(x):
        while root.setdefault(x, x) != x: root[x] = root[root[x]]; x = root[x]
        return x
    kk = lambda p: [(me.loops[l].vertex_index, *np.round(uv[l], 4)) for l in p.loop_indices]; keys = {p.index: kk(p) for p in F}
    for k in keys.values():
        for x in k[1:]: root[find(k[0])] = find(x)
    vote = {}
    for p in F: vote[find(keys[p.index][0])] = vote.get(find(keys[p.index][0]), 0) + vr[list(p.vertices)].sum(0) * p.area
    for p in F:
        l = list(p.loop_indices); q = uv[l] * N; q[:, 1] = N - q[:, 1]; r = vote[find(keys[p.index][0])].argmax()
        x0, y0 = np.floor(q.min(0)).astype(int) - 1; x1, y1 = np.ceil(q.max(0)).astype(int) + 1; x0, y0 = max(x0, 0), max(y0, 0); X, Y = np.meshgrid(np.arange(x0, min(x1, N)) + .5, np.arange(y0, min(y1, N)) + .5)
        if X.size == 0: continue
        a, b, c = q[:3]; d = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if abs(d) < 1e-9: continue
        w1 = ((X - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (Y - a[1])) / d; w2 = ((b[0] - a[0]) * (Y - a[1]) - (X - a[0]) * (b[1] - a[1])) / d
        m = (w1 > -.04) & (w2 > -.04) & (w1 + w2 < 1.04); s = out[y0:y0 + X.shape[0], x0:x0 + X.shape[1]]; s[m] = r
    for _ in range(10):
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)): n = np.roll(out, (dy, dx), (0, 1)); out = np.where(out == 0, n, out)
    np.save(f, out); return out
# Where bare skin may show besides the hands, and which pixels belong to an inner garment: (parts, test on linear luminance L, hue h in degrees, saturation s)
SKIN = {'Female_Adult_01': 'TA', 'Female_Adult_02': 'TLF', 'Female_Adult_03': 'TAF', 'Female_Adult_05': 'F', 'Female_Adult_09': 'TF', 'Female_Adult_11': 'TL', 'Female_Adult_17': 'TAF', 'Female_Party_02': 'TALF', 'Business_Female_01': 'F',
        'Medical_Female_01': 'TA', 'Male_Adult_06': 'A', 'Male_Adult_08': 'A', 'Male_Adult_15': 'F', 'Male_Adult_21': 'F', 'Female_Child_01': 'T'}
BARE = {'Medical_Female_01': 'A', 'Female_Adult_03': 'A', 'Female_Party_02': 'A', 'Female_Adult_17': 'A'}      # these parts are nothing but skin
LIGHT = lambda L, h, s: (L > .32) & (s < .3)
INNER = {'Business_Female_01': ('TAH', LIGHT), 'Business_Male_01': ('TAHX', lambda L, h, s: (L > .2) & (s < .3)), 'Female_Adult_02': ('T', lambda L, h, s: (h > 190) & (h < 250) & (s > .04) & (L > .3)), 'Female_Adult_05': ('T', lambda L, h, s: (h > 180) & (h < 260)),
         'Female_Adult_09': ('T', LIGHT), 'Male_Adult_04': ('TA', lambda L, h, s: (h > 165) & (h < 330) & (s > .35) & (L > .05)), 'Male_Adult_05': ('TA', lambda L, h, s: (h > 62) & (h < 170) & (s > .15)), 'Male_Adult_12': ('T', LIGHT),
         'Female_Child_01': ('A', lambda L, h, s: L >= 0), 'Medical_Female_01': ('T', lambda L, h, s: (h > 190) & (h < 260) & (s > .12))}
def tidy(m, n=5):
    """Remove specks and small patches from a mask, keep the shape of the large ones."""
    core = blur(m.astype(np.float32), n) > .93; return m & (blur(core.astype(np.float32), n * 2) > .004)
def bake(av, key, c, k=1):
    """Dye the clothes: keep skin and the drawn folds, replace the cloth colour. Alpha: 1 cloth, 0.5 leather, 0 skin."""
    f = TEX / f'{key}_body.png'; tag = CAC / f'{key}.tag'; sig = repr((av, sorted(c.items()), k, [COL[v] for v in c.values() if v in COL], 11))
    if f.exists() and tag.exists() and tag.read_text() == sig: return f
    im = lin(rd(PPL / av / 'body_color.png')[..., :3].astype(np.float32) / 255); reg = np.kron(regions(av), np.ones((2, 2), np.uint8)); part = lambda s: np.isin(reg, [1 + 'TALHFX'.index(x) for x in s])
    g = srgb(im); mx, mn = g.max(-1), g.min(-1); s = (mx - mn) / np.maximum(mx, 1e-3); d = np.maximum(mx - mn, 1e-4); r, gr, b = g[..., 0], g[..., 1], g[..., 2]
    h = np.where(mx == r, ((gr - b) / d) % 6, np.where(mx == gr, (b - r) / d + 2, (r - gr) / d + 4)) * 60; L = im @ np.array([.2126, .7152, .0722], np.float32)
    lc = np.stack([np.log(np.maximum(blur(im[..., i], 1), 1e-4)) for i in range(3)], -1); hand = part('H') & (L > .03); ref = np.median(lc[hand & (s > .15)], 0); a = lc - ref; da = a[..., 0] - a[..., 1]; db = a[..., 1] - a[..., 2]
    skin = (np.hypot(da, db) < .34) & (np.abs(a.mean(-1)) < 1.5) & part('H' + SKIN.get(av, '')); skin |= part('H') & (s > .22) & (h < 45); skin = blur(skin.astype(np.float32), 2) > .5; skin = tidy(skin, 3); own = part('H' + SKIN.get(av, '')); skin = own & ~tidy(own & ~skin, 7); skin |= part(BARE.get(av, 'H')) & (L > .02) & (part('A') | skin)
    out = im.copy(); alpha = np.zeros_like(L); done = skin | (reg == 0)
    def dye(m, col, leather=False, g=.6):
        m = m & ~done
        if m.sum() < 50: return
        l = blur(L, 5) if np.median(L[m]) < .03 else L; med = np.median(l[m]) + .004; q = np.clip((l + .004) / med, .12, 3.2) ** g; q = np.clip(q, .35, 1.22); o = np.array(hexc(COL.get(col, col))[:3], np.float32)
        out[m] = (o * q[..., None])[m]; alpha[m] = .5 if leather else 1; done[m] = True
    if av in INNER: p, t = INNER[av]; w = np.arange(1024)[:, None] > (420 if av == 'Female_Adult_09' else -1); dye(tidy(part(p) & t(L, h, s) & w, 6) | (part('H') & t(L, h, s) if 'H' in p else False), c.get('inner', 'white'))
    if av == 'Business_Male_01': dye((s > .45) & ((h < 20) | (h > 340)) & part('TX'), c.get('tie', 'sand'))
    dye(part('F'), c.get('shoes', 'tan'), True); dye(part('X'), c.get('scarf', c['top']))
    if av == 'Female_Adult_11': dye(part('L') & (s > .3) & (L < .05) & (np.arange(1024)[:, None] > 840), c.get('shoes', 'tan'), True)
    if av == 'Male_Adult_13':
        m = part('T') & ~done; w = np.clip((L - .02) / .35, 0, 1)[..., None]; o = [np.array(hexc(COL[c[k]])[:3], np.float32) for k in ('top', 'inner')]; out[m] = (o[0] * (1 - w) + o[1] * w)[m]; alpha[m] = 1; done |= m
    dye(part('TAH'), c['top'], g=c.get('g', .6)); dye(part('L'), c['bottom'], g=min(.45, c.get('g', 1)))
    res = np.concatenate([srgb(out), blur(alpha, 1)[..., None]], -1) * 255 + .5
    wr(f, res if k == 1 else half(res, k)); tag.write_text(sig); return f

# ---------------------------------------------------------------- materials
def tex(t, path, uv, data=False):
    n = t.n('TexImage'); n.image = image(path, data); n.image.alpha_mode = 'CHANNEL_PACKED'; link(t.t, uv, n.inputs[0]); return S(t.t, n.outputs[0]), S(t.t, n.outputs[1])
def nm(t, path, uv, k): n = t.n('NormalMap'); link(t.t, tex(t, path, uv, True)[0], n.inputs['Color']); link(t.t, k, n.inputs['Strength']); return S(t.t, n.outputs[0])
def surf(t, color, cloth, normal=None, rough=None):
    """One shader for skin (cloth 0), leather (0.5) and fabric (1)."""
    fab = cloth.step(.6, .95); skin = 1 - cloth.step(.05, .4); b = t.n('BsdfPrincipled'); b.subsurface_method = 'BURLEY'
    for k, v in (('Base Color', color), ('Roughness', rough if rough is not None else t.fmix(fab, .47, .86)), ('Specular IOR Level', t.fmix(fab, .38, .22)), ('Sheen Weight', fab * .22), ('Sheen Roughness', .45), ('Subsurface Weight', skin * .16), ('Subsurface Scale', .008), ('Normal', normal)):
        if v is not None: link(t.t, v, b.inputs[k])
    b.inputs['Subsurface Radius'].default_value = (1, .36, .2); return S(t.t, b.outputs[0])
def m_body(key, av, c, hi):
    def b(t): uv = t.uv(); col, a = tex(t, bake(av, key, c), uv); return surf(t, col, a, nm(t, small(av, 'body_normal', 1 if hi else 2), uv, 1.0))
    return material(f'P_{key}_body', b)
def m_head(av, hi):
    def b(t):
        uv = t.uv(); col, _ = tex(t, small(av, 'head_color', 1 if hi else 2), uv); lum = col.dot((.3, .6, .1)); hair = 1 - lum.step(.03, .12)
        return surf(t, t.mix(hair, col, col.vadd((.012, .007, .004)).scale(1.25)), hair * .75, nm(t, small(av, 'head_normal', 2 if hi else 4), uv, .8), t.fmix(hair, .5, .85))
    return material(f'P_{av}_head{"_hi" * hi}', b)
def m_hair(av, hi):
    """Hair cards and lashes. Returns (shader, cover, tint) so core.material hazes only the hair, not the gaps."""
    def b(t): col, a = tex(t, small(av, 'opacity_color', 1 if hi else 2), t.uv()); return surf(t, col.vadd((.012, .007, .004)).scale(1.25), t.val(.75), None, .85), a > .4, None
    return material(f'P_{av}_hair{"_hi" * hi}', b)

def m_cloth(key, col, thin=.25):
    """Woven fabric for simulated garments. Low sun shines through a little."""
    def b(t):
        uv = t.uv(); n = t.noise(uv.vmul((60, 400, 1)), 1, 2) + t.noise(uv.vmul((400, 60, 1)), 1, 2); c = t.mix(.5, col, col).scale(t.noise(uv, 5, 3) * .10 + n * .07 + .85)
        s = surf(t, c, t.val(1), t.bump(n, .0006, .5)); return t.mixs(thin, s, t.node('BsdfTranslucent', Color=c)) if thin else s
    return material(f'P_{key}_cloth', b)

# ---------------------------------------------------------------- avatars and motions
RZ = Matrix.Rotation(pi, 4, 'Z'); _av = {}
def fbx(p): o = set(D.objects); bpy.ops.wm.fbx_import(filepath=str(p)); return [x for x in D.objects if x not in o]
def avatar(n):
    """Avatar in metres, facing +Y, all transforms applied."""
    if n in _av: return _av[n]
    new = fbx(PPL / n / f'{n}.fbx'); arm = next(o for o in new if o.type == 'ARMATURE'); ob = next(o for o in new if o.type == 'MESH'); bpy.context.view_layer.update()
    ob.data.transform(RZ @ ob.matrix_world); arm.data.transform(RZ @ arm.matrix_world)
    for b in arm.data.bones: b.name = 'Bip01 ' + b.name[6:]
    for g in ob.vertex_groups: g.name = 'Bip01 ' + g.name[6:]
    _av[n] = dict(me=ob.data, arm=arm.data, ob=ob, slot={k: i for i, m in enumerate(ob.data.materials) for k in ('body', 'head', 'opacity', 'keffiyeh') if k in m.name.lower()}); print('INFO slots', n, [m.name for m in ob.data.materials])
    for o in new:
        if o is not ob: D.objects.remove(o)
    ob.parent = None; ob.modifiers.clear(); bpy.context.scene.collection.objects.unlink(ob); return _av[n]
def motion(n, step=1, trim=None):
    """World rotations and root path of a motion, turned to face +Y."""
    f = CAC / f'{n}_{step}.npz'
    if not f.exists():
        new = fbx(ANI / f'{n}.fbx'); arm = next(o for o in new if o.type == 'ARMATURE'); a, b = arm.animation_data.action.frame_range; fr = np.linspace(a, b, int(round((b - a) / step)) + 1); P, W = [], []; pb = [arm.pose.bones['Bip01 ' + x] for x in BODY]
        for x in fr: bpy.context.scene.frame_set(int(x), subframe=float(x % 1)); m = np.array(RZ @ arm.matrix_world); P.append(m @ np.array([p.matrix for p in pb])); W.append(m[:3, 3])
        P = np.array(P)[..., :3, :3]; h = lambda x: arm.data.bones['Bip01 ' + x].head_local; leg = ((h('L Calf') - h('L Thigh')).length + (h('L Foot') - h('L Calf')).length) * .01
        np.savez(f, R=(P / np.linalg.norm(P, axis=-2, keepdims=True)).astype(np.float32), W=np.array(W, np.float32), fr=fr - a, leg=leg)
        for o in new: D.objects.remove(o)
        bpy.context.scene.frame_set(0)
    z = np.load(f); k = len(z['fr']) if trim is None else int(trim / step) + 1; return dict(R=z['R'][:k].astype(float), W=z['W'][:k].astype(float), fr=z['fr'][:k].astype(float), leg=float(z['leg']))
class Rig:
    """Forward kinematics of one avatar on motion data. R[:, i] is the world rotation of bone i."""
    def __init__(s, arm, mo, k=1.0):
        s.rest = np.array([arm.bones['Bip01 ' + b].matrix_local for b in BODY]); s.par = [BODY.index(arm.bones['Bip01 ' + b].parent.name[6:]) if arm.bones['Bip01 ' + b].parent else -1 for b in BODY]
        s.rel = np.array([np.linalg.inv(s.rest[p]) @ r if p >= 0 else r for p, r in zip(s.par, s.rest)]); q = s.rest[:, :3, 3]; i = BODY.index
        s.k = (np.linalg.norm(q[i('L Calf')] - q[i('L Thigh')]) + np.linalg.norm(q[i('L Foot')] - q[i('L Calf')])) / mo['leg']; s.R = mo['R'].copy(); s.fr = mo['fr']; W = mo['W'] * s.k; n = len(W); u = (np.arange(n) / (n - 1))[:, None]
        s.v = (W[-1] - W[0]) / (s.fr[-1] / L.FPS); W = W - (W[-1] - W[0]) * u; W[:, :2] -= W[:, :2].mean(0); s.W = W; s.fk()
    def fk(s):
        s.P = np.zeros((len(s.W), len(BODY), 3)); s.P[:, 0] = s.W
        for i, p in enumerate(s.par):
            if p >= 0: s.P[:, i] = s.P[:, p] + s.R[:, p] @ s.rel[i][:3, 3]
    def ik(s, a, b, c, target, pole, w=1):
        """Two bone IK: bring joint c to target, bending toward pole."""
        a, b, c = map(BODY.index, (a, b, c)); A, B, C = s.P[:, a], s.P[:, b], s.P[:, c]; tg = C + (np.asarray(target) - C) * w; l1, l2 = np.linalg.norm(B - A, axis=1), np.linalg.norm(C - B, axis=1); d = tg - A; r = np.linalg.norm(d, axis=1); n = d / r[:, None]; r = np.minimum(r, (l1 + l2) * .9995)
        ca = np.clip((l1**2 + r**2 - l2**2) / (2 * l1 * r), -1, 1); p = np.broadcast_to(np.asarray(pole, float), n.shape); p = p - (p * n).sum(1)[:, None] * n; p = p / np.linalg.norm(p, axis=1)[:, None]
        B2 = A + l1[:, None] * (ca[:, None] * n + np.sqrt(1 - ca**2)[:, None] * p); C2 = A + r[:, None] * n
        s.R[:, a] = arc(B - A, B2 - A) @ s.R[:, a]; s.R[:, b] = arc(C - B, C2 - B2) @ s.R[:, b]; s.fk()
    def spin(s, names, M):
        """Turn bones by a world rotation, one matrix or one per frame."""
        for n in names: i = BODY.index(n); s.R[:, i] = M @ s.R[:, i]
        s.fk()
    def grip(s, side, wrist, along, palm, curl=(25, 35, 30), pole=(0, -.5, -.8)):
        """Put a hand somewhere: wrist position, finger direction and palm direction, then curl the fingers."""
        n = lambda x: BODY.index(f'{side} {x}'); s.ik(f'{side} UpperArm', f'{side} Forearm', f'{side} Hand', wrist, pole); u = lambda v: v / np.linalg.norm(v, axis=-1, keepdims=True)
        f = u(s.P[:, n('Finger2')] - s.P[:, n('Hand')]); a = s.P[:, n('Finger1')] - s.P[:, n('Finger4')]; p = u(np.cross(f, a) * (1 if side == 'L' else -1)); fr = np.stack([f, p, np.cross(f, p)], -1)
        f1 = u(np.array(along, float)); p1 = np.array(palm, float); p1 = u(p1 - f1 * (p1 @ f1)); M = np.stack([f1, p1, np.cross(f1, p1)], -1)[None] @ np.swapaxes(fr, 1, 2); fing = [f'{side} Finger{i}{j}' for i in range(5) for j in ('', '1', '2')]; s.spin([f'{side} Hand'] + fing, M)
        ax = np.cross(f1, p1)
        for i in range(1, 5):
            for j, k in enumerate(('', '1', '2')): s.spin([f'{side} Finger{i}{q}' for q in ('', '1', '2')[j:]], rotm(ax, curl[j]))
    def basis(s):
        """Local bone quaternions, closed into a perfect loop."""
        q = np.zeros((len(s.W), len(BODY), 4))
        for i, p in enumerate(s.par): B = np.swapaxes((s.R[:, p] if p >= 0 else np.eye(3)[None]) @ s.rel[i][:3, :3], -1, -2) @ s.R[:, i]; q[:, i] = quat(B)
        for f in range(1, len(q)): q[f] *= np.where((q[f] * q[f - 1]).sum(-1) < 0, -1, 1)[:, None]
        e = q[-1] * np.where((q[0] * q[-1]).sum(-1) < 0, -1, 1)[:, None]
        if np.allclose(e, q[-1]): q = q + (np.arange(len(q)) / (len(q) - 1))[:, None, None] * (q[0] - q[-1])
        return q / np.linalg.norm(q, axis=-1, keepdims=True), (s.W - s.rest[0][:3, 3]) @ s.rest[0][:3, :3]
def arc(a, b):
    a = a / np.linalg.norm(a, axis=1)[:, None]; b = b / np.linalg.norm(b, axis=1)[:, None]; v = np.cross(a, b); c = (a * b).sum(1); K = np.zeros((len(a), 3, 3))
    K[:, 0, 1], K[:, 0, 2], K[:, 1, 2] = -v[:, 2], v[:, 1], -v[:, 0]; K -= np.swapaxes(K, 1, 2); return np.eye(3) + K + K @ K / (1 + c)[:, None, None]
def rotm(axis, deg): return np.array(Matrix.Rotation(radians(deg), 3, axis))
def quat(R):
    w = np.sqrt(np.maximum(0, 1 + R[:, 0, 0] + R[:, 1, 1] + R[:, 2, 2])) / 2; x = np.sqrt(np.maximum(0, 1 + R[:, 0, 0] - R[:, 1, 1] - R[:, 2, 2])) / 2; y = np.sqrt(np.maximum(0, 1 - R[:, 0, 0] + R[:, 1, 1] - R[:, 2, 2])) / 2; z = np.sqrt(np.maximum(0, 1 - R[:, 0, 0] - R[:, 1, 1] + R[:, 2, 2])) / 2
    return np.stack([w, np.copysign(x, R[:, 2, 1] - R[:, 1, 2]), np.copysign(y, R[:, 0, 2] - R[:, 2, 0]), np.copysign(z, R[:, 1, 0] - R[:, 0, 1])], -1)
def curves(idb, kind, name, tracks, fr):
    """tracks: {(path, index): values}. Every curve repeats forever in both directions."""
    ad = idb.animation_data_create(); act = D.actions.new(name); ad.action = act; sl = act.slots.new(kind, idb.name[:60]); ad.action_slot = sl; bag = act.layers.new('L').strips.new(type='KEYFRAME').channelbag(sl, ensure=True)
    for (path, i), v in tracks.items():
        v = np.asarray(v, float); x, y = (fr, v) if np.ptp(v) > (.012 if 'Finger' in path else 1e-5) else (fr[:1], v[:1]); c = bag.fcurves.new(path, index=i); c.keyframe_points.add(len(x)); c.keyframe_points.foreach_set('co', np.stack([x, y], 1).astype(np.float32).ravel()); c.keyframe_points.foreach_set('interpolation', np.ones(len(x), np.int32)); c.update()
        if len(x) > 1: c.modifiers.new('CYCLES')

HAIR = {'Business_Male_01': dict(size=.030, color='2c1c10'), 'Male_Adult_02': dict(size=.030, wave=.006, color='2a1a10', puff=.4), 'Male_Adult_06': dict(size=.032, wave=.007, color='3b2614', puff=.4), 'Male_Adult_04': dict(n=3400, size=.034, wave=.009, color='1e1510', puff=.8),
        'Male_Adult_08': dict(size=.012, color='3a281a', puff=.5), 'Male_Adult_05': dict(size=.018, color='3a332c', puff=.4), 'Female_Party_02': dict(n=3800, size=.045, wave=.010, color='261910', puff=.8), 'Male_Child_01': dict(size=.026, color='34210f', puff=.25),
        'Female_Adult_02': dict(style='comb', size=.06, color='2c1b11'), 'Female_Adult_03': dict(style='comb', size=.06, color='17100c'), 'Female_Adult_05': dict(style='comb', size=.06, color='21140d'), 'Business_Female_01': dict(style='comb', size=.05, color='1b120d'),
        'Medical_Female_01': dict(style='bun', size=.05, color='1f140d'), 'Female_Adult_09': dict(style='bun', size=.05, color='3d2718')}
# ---------------------------------------------------------------- one person
def person(c, key, av, mo, cols, phase=0, step=1, size=1, tweak=None, hi=False, shift=(0, 0), turn=0, wear=None, trim=None, hair=None):
    sc = bpy.context.scene.collection.children; sc.link(c); a = avatar(av); me = a['me'].copy(); arm = a['arm'].copy(); X = Matrix.Scale(size, 4); me.transform(X); arm.transform(X); me.name = arm.name = key
    rig = Rig(arm, motion(mo, step, trim)); tweak and tweak(rig); rig.fk()
    for k, i in a['slot'].items(): me.materials[i] = m_body(key, av, cols, hi) if k == 'body' else m_head(av, hi) if k == 'head' else m_cloth(key + 'scarf', COL[cols['scarf']], .15) if k == 'keffiyeh' else m_hair(av, hi)
    ao = put(key + '_rig', arm, c, (*shift, 0), (0, 0, turn)); o = put(key, me, c); o.parent = ao; ao.hide_render = True
    for g in a['ob'].vertex_groups: o.vertex_groups.new(name=g.name)
    o.modifiers.new('Rig', 'ARMATURE').object = ao; bpy.context.view_layer.update()
    q, loc = rig.basis(); tr = {}
    for i, b in enumerate(BODY):
        ao.pose.bones['Bip01 ' + b].rotation_mode = 'QUATERNION'
        for j in range(4): tr[f'pose.bones["Bip01 {b}"].rotation_quaternion', j] = q[:, i, j]
    for j in range(3): tr['pose.bones["Bip01 Pelvis"].location', j] = loc[:, j]
    curves(ao, 'OBJECT', key, tr, rig.fr - phase); ground(ao, o, rig, .2 if 'run' in mo else .5)
    if hair or av in HAIR:
        h = hair or HAIR[av]; strands(c, key, av, ao, o, a, **h); k = a['slot'].get('opacity', -1); ey = [arm.bones[f'Bip01 {x}Eye'].head_local for x in 'LR']; import bmesh; b = bmesh.new(); b.from_mesh(me)      # hair cards under the strands go, lashes and the front hairline stay
        bmesh.ops.delete(b, geom=[f for f in b.faces if f.material_index == k and min((f.calc_center_median() - e).length for e in ey) > .04 and (h.get('style', 'short') == 'short' or f.calc_center_median().y < ey[0].y - .06)], context='FACES'); b.to_mesh(me); b.free()
    if wear: garment(c, key, ao, o, rig, q, loc, phase, **wear)
    sc.unlink(c); return ao, o, rig
def deformed(o):
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); m = e.to_mesh(); v = np.zeros(len(m.vertices) * 3, np.float32); m.vertices.foreach_get('co', v); e.to_mesh_clear(); w = np.array(o.matrix_world); return v.reshape(-1, 3) @ w[:3, :3].T + w[:3, 3]
def ground(ao, o, rig, part=.5):
    """Lift the figure so the lowest shoe point rests on z=0."""
    sc = bpy.context.scene; z = []
    for f in np.linspace(0, rig.fr[-1], 9)[:-1]: sc.frame_set(int(f)); z.append(deformed(o)[:, 2].min())
    ao.location.z -= float(np.quantile(z, part)); sc.frame_set(0)      # a run is in the air part of the time, so it uses the lower heights

# ---------------------------------------------------------------- long skirts, coats, robes and a sash
def coords(me): v = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get('co', v); return v.reshape(-1, 3)
def mainbone(o): gn = [g.name[6:] for g in o.vertex_groups]; return np.array([gn[max(v.groups, key=lambda g: g.weight).group] if len(v.groups) else 'Pelvis' for v in o.data.vertices])
def sheet(c, name, pts, nv, closed, mats, split=0):
    """Mesh from rows of points. Rows up to `split` use the second material."""
    m = len(pts) // nv; I = np.arange(nv * m).reshape(nv, m); J = np.concatenate([I, I[:, :1]], 1) if closed else I; me = D.meshes.new(name); f = np.stack([J[:-1, :-1], J[:-1, 1:], J[1:, 1:], J[1:, :-1]], -1).reshape(-1, 4)
    U = np.stack(np.meshgrid(np.arange(J.shape[1]) * .02, np.arange(nv) * .03, indexing='xy'), -1); uv = np.stack([U[:-1, :-1], U[:-1, 1:], U[1:, 1:], U[1:, :-1]], 2).reshape(-1, 2)
    me.from_pydata(np.asarray(pts, float).tolist(), [], f.tolist()); me.uv_layers.new(name='UV').data.foreach_set('uv', uv.astype(np.float32).ravel()); me.polygons.foreach_set('use_smooth', np.ones(len(f), bool))
    for x in mats: me.materials.append(x)
    if split: me.polygons.foreach_set('material_index', (np.arange(len(f)) < split * (J.shape[1] - 1)).astype(np.int32))
    me.update(); return put(name, me, c), I
def mannequin(c, ao, J3, k, top, ctr, w, hip, wide):
    """Plain hip form and leg tubes. Cloth falls on this, so loose tunics and pockets cannot snag it."""
    bv, bf, bw = [], [], []; n = 16; t = np.linspace(0, 2 * pi, n, endpoint=False); hz = J3['L Thigh'][2]; hc = J3['Pelvis'][:2] + [0, -.012]
    def tube(pts, rad, wts):
        b0 = sum(map(len, bv))
        for p, r0, w in zip(pts, rad, wts): bv.append(np.stack([p[0] + np.cos(t) * r0[0], p[1] + np.sin(t) * r0[1], np.full(n, p[2])], 1)); bw.extend([w] * n)
        for i in range(len(pts) - 1): bf.extend([(b0 + i * n + j, b0 + (i + 1) * n + j, b0 + (i + 1) * n + (j + 1) % n, b0 + i * n + (j + 1) % n) for j in range(n)])
    zs = np.linspace(top - .01, hz - .10 * k, 12); e = [smoother(np.clip((top - z) / (top - hz + .03), 0, 1)) for z in zs]; end = [1 - .25 * max(0, (hz - .02 - z) / .1) ** 2 for z in zs]
    tube([(*(ctr * (1 - q) + hc * q), z) for z, q in zip(zs, e)], [((w[0] * (1 - q) + hip[0] * q) * g, (w[1] * (1 - q) + hip[1] * q) * g) for q, g in zip(e, end)], [{'Pelvis': 1.}] * 12)
    for S_ in 'LR':
        A, B, C = J3[f'{S_} Thigh'], J3[f'{S_} Calf'], J3[f'{S_} Foot']; pts = [A + (B - A) * x for x in np.linspace(.05, 1, 8)] + [B + (C - B) * x for x in np.linspace(.12, 1.05, 8)]
        tube(pts, [(x * k * (wide[0] + (wide[1] - wide[0]) * i / 15),) * 2 for i, x in enumerate((.084, .083, .081, .077, .072, .067, .062, .060, .061, .063, .062, .058, .052, .046, .042, .040))], [{f'{S_} Thigh': 1.}] * 6 + [{f'{S_} Thigh': .75, f'{S_} Calf': .25}, {f'{S_} Thigh': .5, f'{S_} Calf': .5}, {f'{S_} Thigh': .2, f'{S_} Calf': .8}] + [{f'{S_} Calf': 1.}] * 7)
    mb = D.meshes.new('body'); mb.from_pydata(np.concatenate(bv).tolist(), [], bf); bod = put('body', mb, c); bod.parent = ao
    for i, x in enumerate(bw):
        for g, y in x.items(): (bod.vertex_groups.get('Bip01 ' + g) or bod.vertex_groups.new(name='Bip01 ' + g)).add([i], y, 'REPLACE')
    bod.modifiers.new('Rig', 'ARMATURE').object = ao; return bod
def drape(key, sig, c, ao, rig, q, loc, make, wind, keep, seed, mass=.22, bend=.35):
    """Simulate cloth on the moving figure and return one seamless loop of point positions. make() builds (cloth, colliders). Cached."""
    f = CAC / f'{key}_cloth.npz'; T = int(rig.fr[-1]); sig = repr((sig, wind, keep, seed, mass, bend, T, len(q), round(float(np.abs(q).sum()), 3), 8))
    if f.exists() and str(np.load(f)['sig']) == sig: return np.load(f)['X'], T
    if time.time() - T0 > 45: print('INFO out of time before cloth of', key, '- run people.py again'); sys.exit(0)
    t1 = time.time(); sc = bpy.context.scene; sk, hit = make(); cl = sk.modifiers.new('Cloth', 'CLOTH'); st = cl.settings; st.vertex_group_mass = 'pin'; st.quality = 6; st.mass = mass; st.air_damping = 1.2; st.tension_stiffness = st.compression_stiffness = 18; st.shear_stiffness = 6; st.bending_stiffness = bend; st.tension_damping = st.compression_damping = 8; st.bending_damping = .6
    cl.collision_settings.distance_min = .008; cl.collision_settings.collision_quality = 3; cl.collision_settings.use_self_collision = False
    for h in hit: h.modifiers.new('Hit', 'COLLISION'); h.collision.thickness_outer = .008; h.collision.cloth_friction = 4
    wo = put('wind', None, c, (0, 0, 1), V(wind).to_track_quat('Z', 'Y').to_euler()); bpy.context.view_layer.objects.active = wo; wo.select_set(True); bpy.ops.object.forcefield_toggle(); wo.field.type = 'WIND'; wo.field.strength = V(wind).length * 60; wo.field.noise = 1.5; wo.field.seed = seed; wo.field.flow = .4
    old, slot = ao.animation_data.action, ao.animation_data.action_slot; pre = 24; N = pre + (T + 50 if T > 120 else 3 * T); x = np.arange(N + 1); xs = (np.maximum(x, pre) - N) % T; w = smoother(np.clip(x / pre, 0, 1))[:, None, None]
    Q = np.stack([np.stack([np.interp(xs, rig.fr, q[:, i, j]) for j in range(4)], -1) for i in range(len(BODY))], 1); e0 = np.zeros_like(Q); e0[..., 0] = np.where(Q[..., 0] < 0, -1, 1); Q = e0 * (1 - w) + Q * w; Q /= np.linalg.norm(Q, axis=-1, keepdims=True); Lc = np.stack([np.interp(xs, rig.fr, loc[:, j]) for j in range(3)], 1) * w[:, 0]
    tr = {(f'pose.bones["Bip01 {b}"].rotation_quaternion', j): Q[:, i, j] for i, b in enumerate(BODY) for j in range(4)}; tr.update({('pose.bones["Bip01 Pelvis"].location', j): Lc[:, j] for j in range(3)}); curves(ao, 'OBJECT', 'simact', tr, x.astype(float)); act = ao.animation_data.action
    for h in hit:                                                             # an already baked skirt follows the same clock
        if h.data.shape_keys: ka = h.data.shape_keys; ka['old'] = 1; fc = ka.animation_data.action.layers[0].strips[0].channelbags[0].fcurves[0]; k0 = [p.co[0] for p in fc.keyframe_points]; [setattr(p, 'co', (N - T + i * T, p.co[1])) for i, p in enumerate(fc.keyframe_points)]; fc.update()
    sc.frame_start, sc.frame_end = 0, N; cl.point_cache.frame_start, cl.point_cache.frame_end = 0, N; X = []; b = T if T <= 120 else 30
    for fr in range(N + 1):
        sc.frame_set(fr); v = deformed(sk)
        if fr >= N - T - b: X.append(v)
    X = np.array(X, np.float32); cur = X[-(T + 1):].copy()
    for i in range(b + 1): u = i / b; cur[T - b + i] = cur[T - b + i] * (1 - u) + X[i] * u       # the end of the loop melts into its start
    for h in hit:
        if h.data.shape_keys: fc = h.data.shape_keys.animation_data.action.layers[0].strips[0].channelbags[0].fcurves[0]; [setattr(p, 'co', (x0, p.co[1])) for x0, p in zip(k0, fc.keyframe_points)]; fc.update(); h.modifiers.clear()
        else: D.objects.remove(h)
    ao.animation_data.action = old; ao.animation_data.action_slot = slot; D.actions.remove(act); D.objects.remove(sk); D.objects.remove(wo); sc.frame_set(0); sc.frame_start, sc.frame_end = 0, L.NF - 1
    cur = cur[::keep] if T % keep == 0 else cur; np.savez(f, X=cur, sig=sig); print('INFO cloth', key, N, 'frames', round(time.time() - t1, 1), 's', flush=True); return cur, T
def loop_keys(ob, X, T, phase, name):
    """Store the loop as absolute shape keys driven by one repeating curve."""
    ob.shape_key_add(name='0', from_mix=False)
    for i, v in enumerate(X[1:]): ob.shape_key_add(name=str(i + 1), from_mix=False).data.foreach_set('co', v.ravel())
    ks = ob.data.shape_keys; [setattr(b, 'interpolation', 'KEY_LINEAR') for b in ks.key_blocks]; ks.use_relative = False; F = [b.frame for b in ks.key_blocks]; curves(ks, 'KEY', name, {('eval_time', 0): [F[0], F[-1]]}, np.array([0., T]) - phase)
def garment(c, key, ao, o, rig, q, loc, phase, col='cream', top=1.05, hem=.12, flare=16, gap=0, nu=96, nv=34, wind=(0, -1.2, 0), belt=None, keep=2, thin=.25, back=0, seed=1, full=False, pinch=1, sash=None):
    """Cloth from the waist down. gap: opening at the front in degrees (coats). back: extra length behind. full: the avatar's own clothes reach the floor and are removed. pinch: take in the waist."""
    me = o.data; co = coords(me); k = co[:, 2].max() / 1.75; top *= k; hem *= k; main = mainbone(o); armv = np.array([any(x in m for x in ('Arm', 'arm', 'Hand', 'Finger', 'Clav')) for m in main]) & (co[:, 2] < 5); foot = np.array(['Foot' in m or 'Toe' in m for m in main]); ctr = co[~armv & (np.abs(co[:, 2] - top) < .04)][:, :2].mean(0)
    if pinch != 1: u = np.exp(-((co[:, 2] - top) / (.10 * k)) ** 2) * ~armv; co[:, :2] = ctr + (co[:, :2] - ctr) * (1 - (1 - pinch) * u)[:, None]; me.vertices.foreach_set('co', co.ravel()); me.update()
    B = co[~armv]; th = radians(gap) / 2 + (2 * pi - radians(gap)) * np.arange(nu + bool(gap)) / nu + pi / 2; dirs = np.stack([np.cos(th), np.sin(th)], 1); m = len(th)
    def prof(z, h=.035): p = B[np.abs(B[:, 2] - z) < h][:, :2] - ctr; r = np.array([max([.02] + list((p @ d)[np.abs(p @ [-d[1], d[0]]) < .035])) for d in dirs]); return np.convolve(np.r_[r[-4:], r, r[:4]] if not gap else np.pad(r, 4, 'edge'), np.ones(9) / 9, 'valid')      # outline of the body at one height
    shell = (co.copy(), [list(p.vertices) for p in me.polygons if not armv[list(p.vertices)].all()]) if sash else None
    J3 = {b: np.array(ao.data.bones['Bip01 ' + b].head_local) for b in BODY}; hz = J3['L Thigh'][2]; w0 = prof(top); wx, wy = w0[np.abs(dirs[:, 0]).argmax()], w0[np.abs(dirs[:, 1]).argmax()]; hx = max(abs(J3['L Thigh'][0]) + .088 * k, wx * .90); hy = max(.118 * k, wy * .90)
    def hips(z): u = smoother(np.clip((top - z) / (top - hz + .03), 0, 1)); e = 1 / np.sqrt((dirs[:, 0] / hx) ** 2 + (dirs[:, 1] / hy) ** 2); return w0 * (1 - u) + e * u
    a = radians(flare); Lg = (top - hem) * np.linspace(0, 1, nv - 3); P = np.zeros((nv, m, 3)); lng = 1 + back * np.clip(-dirs[:, 1], 0, 1) ** 2; bod = w0
    for j in range(nv):
        if j < 3: z = np.full(m, top + (.026, .022, .004)[j] * k); rr = w0 + (-.012, .013, .016)[j]
        else: d = Lg[j - 3] * lng; z = top - .012 * k - d * cos(a); bod = np.maximum(bod, hips(z.mean()) + .016 if z.mean() > hz - .05 else 0); rr = np.maximum(w0 + .017 + d * sin(a), bod)
        P[j, :, :2] = ctr + dirs * rr[:, None]; P[j, :, 2] = z
    def make():
        sk, I = sheet(c, 'sim', P.reshape(-1, 3), nv, not gap, []); pin = sk.vertex_groups.new(name='pin'); [sk.vertex_groups.new(name=g.name) for g in o.vertex_groups]; bi = np.where(~armv)[0]
        for i in range(m):
            for g in me.vertices[int(bi[np.argmin(((B - P[0, i]) ** 2).sum(1))])].groups: sk.vertex_groups[g.group + 1].add([int(x) for x in I[:, i]], g.weight, 'REPLACE')
        for j, w in enumerate((1, 1, 1, 1, .4)): pin.add([int(x) for x in I[j]], w, 'REPLACE')
        sk.parent = ao; sk.modifiers.new('Rig', 'ARMATURE').object = ao; return sk, [mannequin(c, ao, J3, k, top, ctr, (wx * .9, wy * .9), (hx * (1.07 if gap else 1), hy * (1.12 if gap else 1)), (1.3, 2.2) if gap else (1, 1))]
    X, T = drape(key, (round(float(P.sum()), 4), P.shape, 4 if gap else 3), c, ao, rig, q, loc, make, wind, keep, seed); so, _ = sheet(c, key + '_cloth', X[0], nv, not gap, [m_cloth(key, COL[col], thin), m_cloth(key + 'belt', COL[belt or col], 0)], 3 if belt else 0); loop_keys(so, X, T, phase, key + '_cloth')
    import bmesh; b = bmesh.new(); b.from_mesh(me); b.verts.ensure_lookup_table(); ang = np.abs(np.degrees(np.arctan2(co[:, 0] - ctr[0], co[:, 1] - ctr[1]))); low = hz - .16 * k if gap else 0 if full else hem + .30 * k      # drop hidden body faces so nothing pokes through
    dead = ~armv & (co[:, 2] > low) & (co[:, 2] < top - .015) & ~foot & (ang > gap / 2 + 8 if gap else True)
    for i in np.where(~armv & (co[:, 2] > top - .14 * k) & (co[:, 2] < top - .004) & (ang > gap / 2 + 8 if gap else True))[0]: b.verts[i].co.xy = ctr + (co[i, :2] - ctr) * .84
    bmesh.ops.delete(b, geom=[fa for fa in b.faces if all(dead[v.index] for v in fa.verts)], context='FACES')
    b.to_mesh(me); b.free()
    if sash: scarf(c, key, ao, o, shell, top, k, ctr, **sash)
    return so
def scarf(c, key, ao, o, body, top, k, ctr, col='ivory', side=-1, w0=.125, w1=.085, nu=40, nv=44):
    """A pleated drape that lies on the body: from the front of one shoulder over the back to the waistband on the other side."""
    from mathutils.bvhtree import BVHTree
    co, faces = body; sh = np.array(ao.data.bones['Bip01 L UpperArm' if side < 0 else 'Bip01 R UpperArm'].head_local); tr = BVHTree.FromPolygons(co.tolist(), [f for f in faces if co[f, 2].max() < sh[2] + .075 * k]); P = np.zeros((nv, nu, 3)); a = np.linspace(-.5, .5, nu); pl = np.abs(np.sin((a + .5) * pi * 7)) ** .7; cx = sh[0] * .60; ov = 12
    for j in range(nv):
        if j < ov: y = sh[1] + (.075 - .115 * j / (ov - 1)) * k; pts = [((cx + q * w0 * k * .8, y, 3), (0, 0, -1)) for q in a]                                                                              # over the shoulder, seen from above
        else: t = (j - ov + 1) / (nv - ov); z0 = sh[2] - .02 * k; cz = z0 + (top + .004 - z0) * t; x = cx + (ctr[0] - side * .085 * k - cx) * t ** 1.05; w = (w0 * .8 + (w1 - w0 * .8) * smoother(t)) * k; e = min(1, t * 3) * .55; pts = [((x + q * w * cos(e), -2, cz + q * w * sin(e) * -side * -1), (0, 1, 0)) for q in a]      # down the back, seen from behind
        ax = 2 if j < ov else 1; H = [tr.ray_cast(q0, d)[0] for q0, d in pts]; hit = np.array([h is not None and (ax == 1 or h[2] > sh[2] - .06 * k) for h in H])
        if not hit.any(): P[j] = P[j-1]; continue
        v = np.array([h[ax] if h else 0 for h in H]); v = np.interp(np.arange(nu), np.where(hit)[0], v[hit])       # points that miss take the depth of their neighbours
        P[j] = [q0 for q0, d in pts]; P[j, :, ax] = v + (1 if ax == 2 else -1) * (.006 + .007 * pl)
    keep = np.r_[True, np.abs(np.diff(P, axis=0)).max((1, 2)) > 1e-6]; ii = np.linspace(0, keep.sum() - 1, nv); Q = P[keep]; P = Q[np.floor(ii).astype(int)] * (1 - ii % 1)[:, None, None] + Q[np.minimum(np.floor(ii).astype(int) + 1, len(Q) - 1)] * (ii % 1)[:, None, None]
    for _ in range(3): P[1:-1] = (P[:-2] + P[1:-1] * 2 + P[2:]) / 4
    for it in range(3):                                                       # lift every point just outside the body, then even it out
        for j in range(nv):
            for i in range(nu):
                h, n, _, _ = tr.find_nearest(P[j, i].tolist()); n = np.array(n); n = n if n @ (np.array(h) - [ctr[0], ctr[1], h[2] - .05]) > 0 else -n; P[j, i] = np.array(h) + n * (.008 + .008 * pl[i])
        if it < 2: P[1:-1] = (P[:-2] + P[1:-1] * 2 + P[2:]) / 4
    print('INFO drape height', np.round(P[..., 2].min(), 2), np.round(P[..., 2].max(), 2), 'largest step', np.round(np.linalg.norm(np.diff(P, axis=0), axis=2).max(), 3))
    so, I = sheet(c, key + '_sash', P.reshape(-1, 3), nv, False, [m_cloth(key + 'sash', COL[col], .12)]); so.parent = ao; [so.vertex_groups.new(name=g.name) for g in o.vertex_groups]; tb = coords(o.data); ok = np.where((tb[:, 2] > top - .02) & (tb[:, 2] < sh[2] + .06))[0]
    for i, p in enumerate(P.reshape(-1, 3)):
        near = ok[np.argsort(((tb[ok] - p) ** 2).sum(1))[:4]]
        for v in near:
            for g in o.data.vertices[int(v)].groups: so.vertex_groups[g.group].add([i], g.weight / 4, 'ADD')
    so.modifiers.new('Rig', 'ARMATURE').object = ao

# ---------------------------------------------------------------- real hair strands for people seen close
def strands(c, key, av, ao, o, a, n=2600, size=.032, wave=.004, color='2b1a10', style='short', rad=.00065, K_=5, lift=.0025, puff=.35):
    """style: short (men, curls when wave is high), comb (falls down along the hair shape), bun (combed toward the knot)."""
    from mathutils.bvhtree import BVHTree
    me = o.data; rng = np.random.default_rng(3); tx = lin(rd(PPL / av / 'head_color.png')[..., :3] / 255.) @ [.21, .72, .07]; uv = me.uv_layers[0].data; F = [p for p in me.polygons if p.material_index == a['slot']['head']]; vs = np.array([v.co for v in me.vertices]); vn = np.array([v.normal for v in me.vertices])
    tri = np.array([p.vertices[:3] for p in F]); tu = np.array([[uv[l].uv for l in p.loop_indices[:3]] for p in F]); ar = np.array([p.area for p in F]); i = rng.choice(len(F), n * 6, p=ar / ar.sum()); w = rng.dirichlet((1, 1, 1), n * 6)
    p = (vs[tri[i]] * w[..., None]).sum(1); nn = (vn[tri[i]] * w[..., None]).sum(1); nn /= np.linalg.norm(nn, axis=1)[:, None]; q = (tu[i] * w[..., None]).sum(1); L_ = tx[np.clip(((1 - q[:, 1]) * 1024).astype(int), 0, 1023), np.clip((q[:, 0] * 1024).astype(int), 0, 1023)]
    eye = np.array(ao.data.bones['Bip01 REye'].head_local); mid = np.array([0, eye[1] - .075, eye[2] + .03]); ok = (L_ < .055) & ~((p[:, 1] > mid[1] + .035) & (p[:, 2] < eye[2] + .045)) & (p[:, 2] > eye[2] - (.075 if style == 'short' else .4)) & (((p - mid) * nn).sum(1) > 0) & (p[:, 1] < eye[1] + .02); p, nn = p[ok][:n], nn[ok][:n]; m = len(p)
    bvh = BVHTree.FromPolygons(vs.tolist(), [list(f.vertices) for f in F]); X = np.zeros((m, K_, 3)); X[:, 0] = p; ln = size * rng.uniform(.6, 1.25, m); ph = rng.uniform(0, 2 * pi, (m, 2)); rnd = rng.normal(0, 1, (m, 3))
    if style != 'short':
        knot = np.median(p[p[:, 1] < np.quantile(p[:, 1], .06)], 0); 
        for j in range(1, K_):
            to = knot - X[:, j-1] if style == 'bun' else np.tile([0, -.25, -1.], (m, 1)); near = np.linalg.norm(to, axis=1) < .05; sw = np.cross(to, [0, 1, 0]); to = np.where(near[:, None], sw, to); to /= np.linalg.norm(to, axis=1)[:, None] + 1e-6; Y = X[:, j-1] + (to + rnd * .10) * (ln / (K_ - 1))[:, None]
            for x in range(m):
                h, hn, _, _ = bvh.find_nearest(Y[x].tolist())
                if h: Y[x] = np.array(h) + np.array(hn) * (.0012 + lift * abs(rnd[x, 0]) * j / K_)
            X[:, j] = Y
    else:
        crown = mid + [0, -.03, .11]; fl = p - crown; fl -= (fl * nn).sum(1)[:, None] * nn; fl /= np.linalg.norm(fl, axis=1)[:, None] + 1e-6; cl = np.round(p / .018); cr = np.stack([np.sin(cl @ [12.9, 78.2, 37.7] + f) for f in (0, 2, 4)], 1); d = nn * puff + fl * .85 + rnd * .10 + cr * puff * .7; d /= np.linalg.norm(d, axis=1)[:, None]; s1 = np.cross(d, nn); s1 /= np.linalg.norm(s1, axis=1)[:, None] + 1e-6; s2 = np.cross(d, s1)
        phc = (cl @ [3.1, 7.7, 5.3]) % (2 * pi) + ph[:, 0] * .12
        for j in range(1, K_): t = j / (K_ - 1); X[:, j] = p + d * (ln * t)[:, None] + (s1 * np.sin(phc + t * 6.5)[:, None] + s2 * np.cos(phc + t * 6.5)[:, None]) * wave * t ** .6 + np.array([0, 0, -1]) * (ln * .42 * t * t)[:, None] + fl * (ln * .25 * t * t)[:, None]
    cu = D.hair_curves.new(key + '_hair'); cu.add_curves([K_] * m); cu.position_data.foreach_set('vector', X.astype(np.float32).ravel()); (cu.attributes.get('radius') or cu.attributes.new('radius', 'FLOAT', 'POINT')).data.foreach_set('value', np.tile(rad * np.interp(np.arange(K_), [0, (K_ - 1) * .7, K_ - 1], [1, .95, .3]), m).astype(np.float32))
    cu.materials.append(material(f'P_{key}_strands', lambda t: t.node('BsdfHairPrincipled', Color=t.mix(.5, color, color).scale(S(t.t, t.n('HairInfo').outputs['Random']) * .9 + .6), Roughness=.34, Radial_Roughness=.4)))
    h = put(key + '_hair', cu, c); b = ao.data.bones['Bip01 Head']; h.parent = ao; h.parent_type = 'BONE'; h.parent_bone = b.name; h.matrix_parent_inverse = (b.matrix_local @ Matrix.Translation((0, b.length, 0))).inverted(); print('INFO strands', key, m); return h

# ---------------------------------------------------------------- cast
K = lambda top, bottom, shoes='tan', **k: dict(top=top, bottom=bottom, shoes=shoes, **k)
WALK = [  # avatar, motion, colours, phase, size
 ('Female_Adult_17', 'f_walk_stroll_01', K('cream', 'sand', 'sand'), 0, 1.0),
 ('Male_Adult_08', 'm_walk_neutral_01', K('white', 'navy', 'tan'), 11, 1.02),
 ('Business_Female_01', 'f_walk_self-assured', K('saffron', 'cream', 'sand', inner='white'), 21, 1.0),
 ('Male_Adult_15', 'm_walk_slow_01', K('cream', 'cream', 'tan'), 30, 1.0),
 ('Female_Adult_02', 'f_walk_neutral_01', K('white', 'teal', 'sand', inner='white'), 7, .99, dict(col='teal', top=1.07, hem=.20, flare=15, pinch=.88)),
 ('Male_Adult_12', 'm_walk_cool_01', K('sand', 'white', 'white', inner='white', g=.22), 17, 1.03),
 ('Female_Adult_09', 'f_walk_neutral_03', K('teal', 'cream', 'tan', inner='white'), 26, 1.01),
 ('Male_Adult_02', 'm_walk_stroll_01', K('blush', 'stone', 'tan'), 36, .99),
 ('Female_Party_02', 'f_walk_cool_01', K('coral', 'cream', 'sand'), 14, 1.0, dict(col='cream', top=1.05, hem=.15, flare=17, belt='tan', pinch=.95)),
 ('Business_Male_01', 'm_walk_neutral_02', K('navy', 'navy', 'tan', inner='white', tie='navy'), 5, 1.01),
 ('Female_Adult_05', 'f_walk_neutral_02', K('lilac', 'white', 'sand', inner='white'), 31, .98),
 ('Male_Adult_04', 'm_walk_neutral_03', K('teal', 'sand', 'white', inner='saffron'), 23, 1.0),
 ('Female_Adult_03', 'f_walk_slow_01', K('saffron', 'cream', 'tan'), 9, 1.0),
 ('Male_Adult_06', 'm_walk_neutral_01', K('coral', 'sand', 'white'), 28, 1.0)]
ROBE = [
 ('Male_Adult_21', 'm_walk_slow_01', K('cream', 'cream', 'tan', scarf='sand'), 12, 1.02, dict(col='cream', top=1.06, hem=.09, flare=19, thin=.2, full=True, wind=(0, -.7, 0))),
 ('Business_Female_01', 'f_walk_stroll_01', K('lilac', 'white', 'sand', inner='white'), 25, 1.02, dict(col='lilac', top=1.08, hem=.32, flare=15, gap=50, thin=.07, wind=(0, -1.8, 0)))]
STILL = [  # name, avatar, motion, colours, key step
 ('talk_00', 'Female_Adult_01', 'f_gestic_talk_neutral_01', K('sky', 'cream', 'tan'), 3),
 ('talk_01', 'Male_Adult_13', 'm_gestic_talk_neutral_01', K('teal', 'sand', 'tan', inner='cream'), 3),
 ('talk_02', 'Medical_Female_01', 'f_gestic_talk_relaxed_01', K('blush', 'white', 'white', inner='coral'), 3),
 ('talk_03', 'Male_Adult_05', 'm_gestic_talk_relaxed_01', K('sand', 'navy', 'tan', inner='white'), 3),
 ('idle_00', 'Female_Adult_05', 'f_idle_neutral_01', K('coral', 'cream', 'tan', inner='white'), 4),
 ('idle_01', 'Male_Adult_08', 'm_idle_neutral_01', K('sage', 'cream', 'tan'), 4),
 ('idle_02', 'Female_Adult_17', 'f_idle_look_around_01', K('lilac', 'white', 'sand'), 3),
 ('idle_03', 'Male_Adult_12', 'm_idle_look_around_01', K('cream', 'navy', 'white', inner='white', g=.22), 3),
 ('sit_00', 'Female_Adult_09', 'f_sit_table_idle_look_around', K('blush', 'sand', 'tan', inner='white'), 3),
 ('sit_01', 'Male_Adult_06', 'm_sit_table_gestic_thoughtful', K('white', 'navy', 'white'), 4),
 ('sit_02', 'Business_Female_01', 'f_sit_table_idle_relaxed_01', K('white', 'cream', 'sand', inner='seafoam'), 4),
 ('sit_03', 'Male_Adult_04', 'm_sit_table_idle_relaxed_01', K('saffron', 'stone', 'white', inner='white'), 4)]
RAIL = (.40, 1.08)                                                         # y and top height of the railing in pair_view
def pair(c):
    """Man and woman at a railing, seen from behind. Her right hand and his left hand rest on the rail."""
    ry, rz = RAIL; c['rail_y'], c['rail_z'] = RAIL
    def look(r, yaw, pit):                                                     # turn chest a little and head more; positive yaw is to the left
        for n, f in (('Spine2', .15), ('Neck', .35), ('Head', .5)):
            kids = BODY[BODY.index(n):6] + ([] if n != 'Spine2' else [b for b in BODY[6:] if not any(x in b for x in ('Thigh', 'Calf', 'Foot', 'Toe'))]); r.spin(kids, rotm((0, 0, 1), yaw * f) @ rotm((1, 0, 0), pit * f))
    def man(r): r.fk(); look(r, -13, 7); r.grip('L', (-.40, ry - .10, rz + .045), (-.12, .95, -.22), (0, -.15, -1), (18, 34, 30), (-.35, -.6, -.8))
    def woman(r): r.fk(); look(r, 9, 9); r.grip('R', (.45, ry - .085, rz + .042), (.25, .93, -.22), (0, -.15, -1), (16, 32, 28), (.3, -.6, -.9))
    person(c, 'pair_man', 'Business_Male_01', 'm_idle_neutral_01', K('linen', 'linen', 'tan', inner='white', tie='white', g=.42), 40, 3, 1.03, man, True, (-.31, 0), 0, None, 240, dict(n=13000, size=.029, wave=.0055, color='33200f', rad=.00028, K_=8, puff=.42))
    person(c, 'pair_woman', 'Medical_Female_01', 'f_idle_neutral_01', K('ivory', 'ivory', 'sand', inner='ivory', g=.7), 120, 3, 1.0, woman, True, (.31, .02), 0, dict(col='ivory', top=1.08, hem=.05, flare=16, nu=120, nv=42, wind=(-.8, -.9, 0), keep=3, thin=.34, belt='linen', back=.05, pinch=.86, sash=dict(col='ivory')), 240, dict(n=13000, size=.05, color='25170e', style='bun', rad=.00026, K_=8, lift=.004))
def main():
    fresh(); info = {}
    def new(n): c = hidden(n); c.use_fake_user = True; return c
    def seat(c, ao, o, rig):
        bpy.context.scene.collection.children.link(c); bpy.context.scene.frame_set(0); v = deformed(o); bpy.context.scene.collection.children.unlink(c); p = rig.P[0, BODY.index('Pelvis')]
        c['seat'] = round(float(v[np.hypot(v[:, 0] - p[0], v[:, 1] - p[1]) < .13][:, 2].min()), 3); c['seat_xy'] = [round(float(x), 3) for x in p[:2]]
    for i, (av, mo, cols, ph, size, *wear) in enumerate(WALK + ROBE):
        n = f'walk_{i:02d}' if i < len(WALK) else f'robe_{i - len(WALK):02d}'; c = new(n); ao, o, rig = person(c, n, av, mo, cols, ph, size=size, wear=wear[0] if wear else None); c['speed'] = float(rig.v[1]); c['period'] = float(rig.fr[-1])
    for n, av, mo, cols, st in STILL:
        c = new(n); ao, o, rig = person(c, n, av, mo, cols, 0, st)
        if n.startswith('sit'): seat(c, ao, o, rig)
    for n, av, mo, cols, ph in (('kid_run_00', 'Female_Child_01', 'f_run_slow_01', K('saffron', 'white', 'coral', inner='white'), 0), ('kid_walk_00', 'Male_Child_01', 'm_walk_neutral_02', K('seafoam', 'sand', 'white'), 9)):
        c = new(n); ao, o, rig = person(c, n, av, mo, cols, ph); c['speed'] = float(rig.v[1]); c['period'] = float(rig.fr[-1])
    pair(new('pair_view'))
    for a in _av.values(): D.objects.remove(a['ob']); D.meshes.remove(a['me']); D.armatures.remove(a['arm'])
    for c in D.collections: print('INFO', c.name, {k: (round(v, 3) if isinstance(v, float) else list(v) if hasattr(v, '__len__') else v) for k, v in c.items()}, [len(o.data.polygons) for o in c.objects if o.type == 'MESH'])
    bad = {m.name for o in D.objects if o.type in ('MESH', 'CURVES') for m in o.data.materials if m and not any(n.type == 'GROUP' and n.node_tree.name == 'Haze' for n in m.node_tree.nodes)}; print('WARN materials without haze:', bad) if bad else print('INFO every material has haze')
    D.orphans_purge(do_recursive=True); im = [i for i in D.images if i.size[0]]; print('INFO images', len(im), 'texture memory MB', round(sum(i.size[0] * i.size[1] * 4 for i in im) / 1e6, 1), '| hair strands', sum(len(h.curves) for h in D.hair_curves), '| missing images', [i.name for i in D.images if not i.size[0]])
    save('people'); print('TIME', round(time.time() - T0, 1))
if __name__ == '__main__': main()
