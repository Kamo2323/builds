"""Plant library. Everything grows from code with real leaf geometry, except the scanned close-up plants from Poly Haven."""
from core import *
import zlib
fresh(); rg = np.random.default_rng(7)
def seed(name):
    """Every plant has its own random numbers, so a change in one does not change the others."""
    global rg; rg = np.random.default_rng(zlib.crc32(name.encode()))
LEAF, ARGS, SMALL = {}, {}, {}
def bounced(t, full, mean):
    """Light that comes from another surface sees only the mean of a material. The renderer then skips the veins, spots and gloss, which nobody could see."""
    return t.mixs(S(t.t, t.n('LightPath').outputs['Is Diffuse Ray']), full, mean)
def thin(t, trans, c, thru): return t.mixs(trans, t.node('BsdfDiffuse', Color=c), t.node('BsdfTranslucent', Color=c.vmul(thru)))
def leafmat(name, cols, trans=.42, gloss=.34, mix=None, gain=1.0, thru=(1.62, 1.50, .42), under=.30, warm=.06, small=0):
    """cols run from shaded inner leaves to young tips. Whole plants differ in tone, some are warmer. Light shines yellow through a leaf, and its underside is paler and dull.
    small: leaves per metre for the distant versions, where one card stands for a whole spray. Each card then shows many leaves with dark gaps instead of one giant leaf."""
    LEAF[name] = dict(cols=cols, trans=trans, gloss=gloss, mix=mix or '8a7a2e', gain=gain, thru=thru, warm=warm); ARGS[name] = dict(cols=cols, trans=trans, gloss=gloss, mix=mix, gain=gain, thru=thru, under=under, warm=warm)
    def b(t):
        r, k, _ = t.uv().xyz(); q, w = r, 1
        if small: a1, a2, _ = t.voro(t.ob(), small, 'F1', out='Color').xyz(); q = r + (a2 - .5) * .34; w = a1.step(.10, .35) * .55 + a1 * .45 + .36
        o = t.rand(); o2 = t.white(t.vec(o * 91, 2, 5)); o3 = t.white(t.vec(o * 57, 8, 3)); back = t.node('NewGeometry', out='Backfacing')
        c = t.mix((r > .965) * .75, t.ramp((q * .8 + (o - .5) * .42 + .1).clamp(), [(i / (len(cols) - 1), c) for i, c in enumerate(cols)]), mix or '8a7a2e').scale((k * .46 + .74) * (o2 * .40 + .82) * gain * w)       # a few leaves turn yellow
        c = t.mix(o3.step(.70, 1.0) * warm * 2, c, c.vmul((1.55, 1.06, .72)))       # some plants lean to bronze
        f_ = t.mix(back * under, c, t.vec(c.dot((.33, .34, .33)), c.dot((.24, .52, .24)), c.dot((.25, .35, .40))).scale(1.35))
        d = t.mixs(trans, t.node('BsdfDiffuse', Color=f_), t.node('BsdfTranslucent', Color=c.vmul(thru)))
        g = t.node('BsdfGlossy', Color=(1, 1, 1), Roughness=.36); f = t.node('Fresnel', IOR=1.47); full = t.mixs((f * gloss * 1.9).min(gloss * .42) * (1 - back * .7), d, g)
        return bounced(t, full, thin(t, trans, t.ramp((r * .8 + .1).clamp(), [(i / (len(cols) - 1), c) for i, c in enumerate(cols)]).scale((k * .46 + .74) * 1.02 * gain), thru))
    return material(name, b)
def mini(mat, lod):
    """The same leaf for the cards of the far and middle versions."""
    if lod.strip('_') not in ('far', 'mid'): return mat
    if mat.name not in SMALL: SMALL[mat.name] = leafmat(mat.name + 'Small', **ARGS[mat.name], small=5.5)
    return SMALL[mat.name]
DIM = dict(tree=dict(far=(.80, .92), mid=(.64, .88), low=(.62, .84)), bush=dict(far=(.74, .95), mid=(.58, .92), low=(.72, .88)), vine=dict(far=(.86, 1), mid=(.85, 1), low=(.85, 1)))      # leaf, flower
def dim(m, kind, lod):
    """A real crown is dark between its leaves. The large cards of the distant versions leave no such gaps, so their brightness along the leaf is lowered until they look as deep as the near plant. Measured with single plants from far away."""
    if not lod: return
    leaf, fl = DIM[kind][lod.strip('_')]
    for j, (u, i) in enumerate(zip(m.uv, m.mi)):
        a = ARGS.get(m.mats[i[0]].name.replace('Small', ''))
        if a: m.uv[j] = np.stack([u[:, 0], ((u[:, 1] * .46 + .74) * (leaf if a['under'] else fl) - .74) / .46], 1)
VEIN = set()
def veined(u, x, s, rows):
    """uv for leaves near the lens: the whole number holds the tone of the leaf and a random digit, the fraction runs across the leaf, y runs along it."""
    i = np.floor(np.clip(u, 0, 1) * 99) * 10 + rg.integers(0, 10, len(u)); return np.stack([np.repeat(i, rows) + .5 + np.tile(x, len(u)) * .485, np.tile(s, len(u))], 1)
def veinmat(name, cols, trans=.42, gloss=.40, thru=(1.62, 1.50, .42), pale=.42, rows=6.5):
    """A leaf that one sees from close by: pale middle rib, side veins with raised tissue between them, a thin light edge, a few brown spots."""
    VEIN.add(name); LEAF[name] = dict(cols=cols, trans=trans, gloss=gloss, mix='8a7a2e', gain=1.0, thru=thru, warm=.10)
    def b(t):
        u, s, _ = t.uv().xyz(); i = u.floor(); x = ((u.frac() - .5) * 2.06).abs(); r = (i / 10).floor() / 99; w, o, o2 = t.white(t.vec(i, 1, 1)), t.rand(), t.white(t.vec(t.rand() * 91, 2, 5)); back = t.node('NewGeometry', out='Backfacing')
        q = ((s * rows - x * 2.2).frac() - .5).abs() * 2; rib = x.step(.02, .09, 1, 0) * s.step(1.0, .7); side = q.step(.80, .97) * x.step(.98, .55); v = rib.max(side * .55)
        c = t.ramp((r * .8 + (o - .5) * .36 + .1).clamp(), [(j / (len(cols) - 1), c) for j, c in enumerate(cols)]).scale((x * .26 + s * .22 + .74) * (o2 * .34 + .84) * (w * .24 + .88)); c = t.mix(v * pale, c, t.mix(.5, c.scale(1.7), (.20, .26, .10))); c = t.mix(x.step(.90, .99) * .35, c, c.scale(1.5)); c = t.mix((t.noise(t.vec(u * 9, s * 7, i), 1.0, 3) > .70) * (w > .6) * .7, c, '6d5a2c')
        f_ = t.mix(back * .4, c, t.vec(c.dot((.33, .34, .33)), c.dot((.24, .52, .24)), c.dot((.25, .35, .40))).scale(1.35)); n = t.bump(q * -.5 - rib * .8, .004, .55); d = t.mixs(trans, t.node('BsdfDiffuse', Color=f_, Normal=n), t.node('BsdfTranslucent', Color=c.vmul(thru).scale(1 - v * .30)))
        g = t.node('BsdfGlossy', Color=(1, 1, 1), Roughness=.32, Normal=n); f = t.node('Fresnel', IOR=1.47); full = t.mixs((f * gloss * 1.9).min(gloss * .42) * (1 - back * .7), d, g)
        return bounced(t, full, thin(t, trans, t.ramp((r * .8 + .1).clamp(), [(j / (len(cols) - 1), c) for j, c in enumerate(cols)]).scale(s * .22 + .87), thru))
    return material(name, b)
GREEN = leafmat('LeafGreen', ['223c0d', '396019', '548027', '86a63c'], .50); LIGHT = leafmat('LeafLight', ['354c0c', '54751a', '79982c', 'a6ba4d'], .52, .26); LINDEN = leafmat('LeafLinden', ['274212', '3f6621', '5e892f', '95b048'], .51, .30); DEEP = leafmat('LeafDeep', ['1d380f', '315a1b', '4d7b2a', '7da043'], .48, .32)
OLIVE = leafmat('LeafOlive', ['38452b', '55663f', '78875e', 'a6ae8a'], .30, .36, under=.6); DARK = leafmat('LeafDark', ['16291a', '274327', '3c5a33', '58754a'], .28, .22)
PURPLE = leafmat('Jacaranda', ['7d589f', 'a582c8', 'c9ace2', 'e9daf6'], .50, .08, '5a7030', thru=(1.36, 1.04, .93), under=0, warm=.08); MAGENTA = leafmat('Magenta', ['a3157a', 'cc3498', 'e45fb2', 'f29fd0'], .52, .08, '4a6424', thru=(1.48, .98, .84), under=0, warm=.10); CORAL = leafmat('CoralFl', ['c4482a', 'e46a3c', 'f0905c', 'f6bb94'], .46, .08, '4a6424', thru=(1.30, 1.10, .80), under=0, warm=.10)
BLUSH = leafmat('BlushFl', ['c4486e', 'e8829f', 'f6b8c6', 'fde8e8'], .50, .08, '6f8a3a', thru=(1.25, 1.0, 1.0), under=0, warm=.10); WHITEF = leafmat('WhiteFl', ['b9b29c', 'd8d1be', 'ebe6da', 'f6f3ea'], .40, .08, 'c8b070', thru=(1.10, 1.06, .90), under=0, warm=.10); LAV = leafmat('Lavender', ['4a3c80', '6857a2', '8a7abf', 'b2a4d8'], .40, .06, '5a7030', thru=(1.32, 1.02, .92), under=0); GOLDF = leafmat('GoldFl', ['b56c08', 'd6951a', 'e6b43c', 'f0d27a'], .46, .08, '5a7030', thru=(1.2, 1.1, .6), under=0)
BRANCH = veinmat('LeafBranch', ['213610', '395c1d', '59812c', '8eaa46'], .50, .42)
PALM = leafmat('LeafPalm', ['20340f', '35521c', '50702b', '7c9143'], .36, .30)
def bark(t):
    """Grey brown bark: long furrows, pale flakes, moss and lichen on some sides."""
    P = t.ob(); f = t.noise(P.vmul((1, 1, .14)), 15, 5, .72, .4); n = t.noise(P, 2.2, 5, .65); c = t.mix(f.step(.30, .68), (.050, .038, .029), (.270, .222, .172)); c = t.mix(n.step(.55, .72) * .45, c, (.36, .34, .29)); c = t.mix(t.noise(P, 1.1, 4).step(.56, .70) * f * .8, c, (.10, .125, .045)); return bounced(t, t.pbr(c, .88, normal=t.bump(f, .035, .9), spec=.25), t.node('BsdfDiffuse', Color=(.158, .133, .098)))
BARK = material('Bark', bark)
FRUIT = material('Orange', lambda t: t.pbr('f2861a', .42, normal=t.bump(t.noise(t.ob(), 60, 2), .002, .4)))
def leaves(m, C, nrm, size, mat, width=.42, curl=.18, rnd=None, fine=True, jit=.72):
    """Leaves facing roughly along nrm. fine: six-corner leaf folded on its middle line, 'round': broad cupped petal, otherwise one bent quad."""
    n = len(C); nrm = nrm + rg.normal(0, jit, (n, 3)); nrm /= np.linalg.norm(nrm, axis=1)[:, None]; a = np.cross(nrm, rg.normal(0, 1, (n, 3))); a /= np.linalg.norm(a, axis=1)[:, None]; b = np.cross(nrm, a)
    s = (size * rg.uniform(.7, 1.25, n))[:, None]; w = s * width; base = C - a * s * .5; tip = C + a * s * .5 - nrm * s * curl; u = rg.uniform(0, 1, n) if rnd is None else rnd
    if fine == 'round':
        side = lambda t, h, up: [C + a * s * t + b * w * h * q + nrm * (w * up - s * curl * max(t, 0) * 1.6) for q in (-1, 1)]; (r1, l1), (r2, l2) = side(-.24, .60, .24), side(.28, .82, .34); mid = C - nrm * s * .05; tip = C + a * s * .44 - nrm * s * curl * .62
        v = np.stack([base, r1, r2, tip, l2, l1, mid], 1).reshape(-1, 3); i = np.arange(n)[:, None] * 7; f = np.concatenate([i + [0, 1, 6, 5], i + [1, 2, 3, 6], i + [5, 6, 3, 4]], 1).reshape(-1, 4); uv = np.stack([np.repeat(u, 7), np.tile([.05, .55, .95, 1, .95, .55, .40], n)], 1)
    elif fine:
        l1, l2 = C - a * s * .22 + b * w * .82 + nrm * w * .3, C + a * s * .22 + b * w * .78 + nrm * (w * .28 - s * curl * .35); r1, r2 = C - a * s * .22 - b * w * .82 + nrm * w * .3, C + a * s * .22 - b * w * .78 + nrm * (w * .28 - s * curl * .35)
        v = np.stack([base, r1, r2, tip, l2, l1], 1).reshape(-1, 3); i = np.arange(n)[:, None] * 6; f = np.concatenate([i + [0, 1, 2, 3], i + [0, 3, 4, 5]], 1).reshape(-1, 4); uv = np.stack([np.repeat(u, 6), np.tile([.15, .55, .85, 1, .85, .55], n)], 1)
    else:
        l = C + b * w + nrm * w * .22; r = C - b * w + nrm * w * .22; v = np.stack([base, r, tip, l], 1).reshape(-1, 3); f = np.arange(n * 4).reshape(-1, 4); uv = np.stack([np.repeat(u, 4), np.tile([.2, .7, 1, .7], n)], 1)
    m.raw(v, f, mat, uv, True)
def branch(m, p0, d, ln, r0, r1, bend, n=7, sides=6, up=.0):
    p = [np.array(p0, float)]; d = np.array(d, float) / np.linalg.norm(d)
    for i in range(n): d = d + rg.normal(0, bend, 3) + np.array([0, 0, up]); d /= np.linalg.norm(d); p.append(p[-1] + d * ln / n)
    p = np.array(p); m.tube(p, np.linspace(r0, r1, n + 1), BARK, sides, cap=False); return p
SK = np.load(WORK / 'skeletons.npz')
def skeleton(key, girth):
    """A grown skeleton with believable thickness: girth is the radius at the foot, twigs stay thin."""
    N, par, r, kids = (SK[f'{key}_{q}'].astype(q2) for q, q2 in (('n', float), ('p', int), ('r', float), ('k', int))); t, b = r.min(), r.max(); return N, par, r * (girth / b) ** np.clip(np.log(r / t) / np.log(b / t), 0, 1), kids
def wood(m, N, par, r, kids, rmin, sides=(9, 5, 3)):
    """Bark tubes along every branch that is thicker than rmin."""
    big = np.full(len(N), -1); 
    for j in range(len(N)):
        q = par[j]
        if q >= 0 and (big[q] < 0 or r[j] > r[big[q]]): big[q] = j
    for j in range(len(N)):
        q = par[j]
        if (q >= 0 and big[q] == j) or r[j] < rmin: continue
        c = [q] if q >= 0 else []; k = j
        while k >= 0 and r[k] >= rmin * .6: c.append(k); k = big[k]
        if len(c) < 2: continue
        rr = r[c].copy(); rr[0] = min(rr[0], rr[1] * 1.25) if q >= 0 else rr[0] * 1.45; m.tube(N[c], rr, BARK, sides[0] if rr[1] > .05 else sides[1] if rr[1] > .016 else sides[2], cap=False)
def sky_seen(N, size=36, k=.17):
    """How much open sky each twig sees through the twigs above and beside it, 0 to 1. Real crowns drop the leaves that stand in the dark."""
    lo = N.min(0) - .01; h = (N.max(0) - lo).max() / size; g = np.zeros((size + 2,) * 3); i = ((N - lo) / h).astype(int); np.add.at(g, tuple(i.T), 1.0); g /= g[g > 0].mean(); s = np.zeros(len(N)); D_ = [(0, 0, 1)] + [(c * .62, d * .62, .78) for c, d in ((1, 0), (-1, 0), (0, 1), (0, -1))] + [(c * .68, d * .68, .25) for c, d in ((1, 1), (-1, 1), (1, -1), (-1, -1))]
    for d in D_:
        q = i + .5; t = np.zeros(len(N))
        for _ in range(size):
            q = q + d; j = q.astype(int); ok = ((j < size + 2) & (q >= 0)).all(1)
            if not ok.any(): break
            t[ok] += g[tuple(j[ok].T)]
        s += np.exp(-k * t)
    return s / len(D_)
def foliage(m, N, par, r, kids, nl, ls, mat, thr, fine=True, width=.42, spread=.9, droop=.22, ctr=None, dark=1.3, spray=.52):
    """Leaves in sprays along the twigs. Most of them grow where the crown is open to the sky. All leaves of one spray turn the same way, so the light catches whole sprays."""
    tw = np.flatnonzero((par >= 0) & (r < thr)); lit = sky_seen(N)[tw]; lit = np.clip((lit - np.quantile(lit, .04)) / (np.quantile(lit, .96) - np.quantile(lit, .04) + 1e-9), 0, 1); w = np.where(kids[tw] == 0, 2.4, 1.0) * np.linalg.norm(N[tw] - N[par[tw]], axis=1) * (lit + .06) ** dark * rg.lognormal(0, .45, len(tw)); c = rg.choice(len(tw), nl, p=w / w.sum()); i = tw[c]; q = lit[c]; d = N[i] - N[par[i]]; d /= np.linalg.norm(d, axis=1)[:, None] + 1e-9
    p = rg.normal(0, 1, (nl, 3)); p -= d * (p * d).sum(1)[:, None]; p /= np.linalg.norm(p, axis=1)[:, None]; B = N[par[i]] + (N[i] - N[par[i]]) * rg.uniform(0, 1.25, nl)[:, None]; ctr = N.mean(0) if ctr is None else ctr; o = B - ctr; o /= np.linalg.norm(o, axis=1)[:, None] + 1e-6; g = np.maximum(par[np.maximum(par[np.maximum(par[i], 0)], 0)], 0); turn = rg.normal(0, spray, (len(N), 3))[g]; tone = rg.normal(0, .09, len(N))[g]
    a = d * .55 + p * spread + o * .25 + (0, 0, -droop) + rg.normal(0, .12, (nl, 3)); a /= np.linalg.norm(a, axis=1)[:, None]; n = np.array([0, 0, .85]) + o * .45 + turn + rg.normal(0, .26, (nl, 3)); n -= a * (n * a).sum(1)[:, None]; n /= np.linalg.norm(n, axis=1)[:, None]; b = np.cross(n, a); u = np.clip(.02 + .56 * q + tone + rg.uniform(-.10, .36, nl), 0, 1)
    s_ = (ls * rg.uniform(.60, 1.20, nl))[:, None]; W_ = s_ * width; base = B + p * .02; tip = base + a * s_ - n * s_ * .20
    if fine == 'hi':      # smooth oval leaf with a bent middle rib, for leaves near the lens
        st = np.array([0, .14, .34, .56, .78, 1.0]); hw = np.array([.02, .30, .50, .46, .27, .01]); V_ = []
        for t_, h_ in zip(st, hw): c_ = base + a * s_ * t_ - n * s_ * (.26 * t_**2) + n * s_ * .02 * np.sin(t_ * 9 + u[:, None] * 9); V_ += [c_ - b * W_ * h_ + n * W_ * h_ * .45, c_, c_ + b * W_ * h_ + n * W_ * h_ * .45]
        v = np.stack(V_, 1).reshape(-1, 3); k = np.arange(nl)[:, None] * 18; f = np.concatenate([k + [3 * q + e, 3 * q + e + 1, 3 * q + e + 4, 3 * q + e + 3] for q in range(5) for e in (0, 1)], 0); uv = veined(u, np.tile([-1, 0, 1], 6), np.repeat(st, 3), 18) if mat.name in VEIN else np.stack([np.repeat(u, 18), np.tile(np.repeat(st, 3) * .5 + np.tile([.40, .10, .40], 6), nl)], 1)
    elif fine == 'mid':      # rounded outline with a bent middle rib, for shrubs a few metres away
        P = lambda t, h: base + a * s_ * t + b * W_ * h - n * s_ * .24 * t**2 + n * W_ * abs(h) * .44; T_ = ((0, 0), (.46, 0), (1, 0), (.14, .29), (.42, .50), (.75, .34), (.14, -.29), (.42, -.50), (.75, -.34)); v = np.stack([P(*q) for q in T_], 1).reshape(-1, 3); k = np.arange(nl)[:, None] * 9
        f = np.concatenate([k + q for q in ([0, 1, 4, 3], [1, 2, 5, 4], [0, 6, 7, 1], [1, 7, 8, 2])]); uv = np.stack([np.repeat(u, 9), np.tile([.15, .30, .95, .50, .80, .95, .50, .80, .95], nl)], 1)
    elif fine:
        q1, q2 = base + a * s_ * .30, base + a * s_ * .70 - n * s_ * .06; up = n * W_ * .22; v = np.stack([base, q1 - b * W_ * .50 + up, q2 - b * W_ * .42 + up, tip, q2 + b * W_ * .42 + up, q1 + b * W_ * .50 + up], 1).reshape(-1, 3); k = np.arange(nl)[:, None] * 6; f = np.concatenate([k + [0, 1, 2, 3], k + [0, 3, 4, 5]], 1).reshape(-1, 4); uv = np.stack([np.repeat(u, 6), np.tile([.15, .55, .85, 1, .85, .55], nl)], 1)
    else:      # one bent, uneven quad stands for a small spray
        e1, e2, w1, w2 = (rg.uniform(x, y, nl)[:, None] for x, y in ((.30, .62), (.30, .62), (.40, .82), (.40, .82))); v = np.stack([base, base + a * s_ * e1 - b * W_ * w1 + n * W_ * .16, tip, base + a * s_ * e2 + b * W_ * w2 + n * W_ * .16], 1).reshape(-1, 3); f = np.arange(nl * 4).reshape(-1, 4); uv = np.stack([np.repeat(u, 4), np.tile([.2, .7, 1, .7], nl)], 1)
    m.raw(v, f, mat, uv, True); return B
def blossom(m, N, par, kids, n, size, mat, rad, fine=True, patch=0.0, width=.72, each=18, long=1.0):
    """Flowers in heads at the ends of the twigs: every head is a small dome of florets, darker inside. long stretches the head into a panicle. patch leaves whole parts of the plant without flowers."""
    tp = np.flatnonzero((kids == 0) & (par >= 0)); lit = sky_seen(N)[tp]; q = N[tp]; g = lit * 5 + rg.normal(0, .5, len(q))
    if patch: ph = rg.uniform(0, 6, 3); f = 4.2 / (np.ptp(N, axis=0).max() + 1e-6); g = g + np.sin(q[:, 0] * f * 2 + ph[0]) + np.sin(q[:, 1] * f * 2 + ph[1]) + np.sin(q[:, 2] * f * 2 + ph[2])
    tp = tp[g > np.quantile(g, max(patch, .12))]; h = max(1, n // each); i = rg.choice(tp, h, replace=h > len(tp)); n = h * each; d = N[i] - N[par[i]]; d /= np.linalg.norm(d, axis=1)[:, None] + 1e-9; o = N[i] - N.mean(0); o /= np.linalg.norm(o, axis=1)[:, None] + 1e-9; ax = d * .5 + o * .7 + (0, 0, .55) + rg.normal(0, .22, (h, 3)); ax /= np.linalg.norm(ax, axis=1)[:, None]; R = rad * rg.uniform(.65, 1.25, h); tone = rg.uniform(.05, .72, h)
    w = rg.normal(0, 1, (n, 3)); w /= np.linalg.norm(w, axis=1)[:, None]; A_ = np.repeat(ax, each, 0); z = (w * A_).sum(1)[:, None]; w = w + A_ * (np.abs(z) - z) * .86; w /= np.linalg.norm(w, axis=1)[:, None]; z = (w * A_).sum(1); e = rg.uniform(.62, 1.0, n) ** .6; C = np.repeat(N[i], each, 0) + w * (np.repeat(R, each) * e)[:, None] + A_ * (np.repeat(R, each) * (long - 1) * rg.uniform(0, 1.6, n))[:, None] + rg.normal(0, .06, (n, 3)) * rad
    leaves(m, C, w * 1.5 + A_ * .35, size, mat, width, .28, fine=fine, rnd=np.clip(np.repeat(tone, each) + (z - .5) * .22 + (e - .85) * .5 + rg.uniform(-.10, .16, n), 0, 1), jit=.42)
def crown_tree(name, sk, girth, nl, ls, mat, lod='', extra=None, fruit=0, width=.42):
    """A grown tree. The distant versions have fewer and larger sprays, and only the wood that one can see."""
    seed(name[:-2] + sk); m = Mesh(); K = skeleton(sk, girth); N, par, r, kids = K; near = not lod; mat = mini(mat, lod if lod == '_mid' else ''); extra = extra and (mini(extra[0], lod if lod == '_mid' else ''), *extra[1:]); ctr = N[len(N) // 3:].mean(0) - (0, 0, np.ptp(N[:, 2]) * .12); wood(m, *K, {'': .0042, '_far': .030, '_mid': .052, '_low': .085}[lod], (10, 6, 3) if near else (5, 3, 3)); thr = girth * .16; nf = int(nl * extra[1]) if extra else 0
    B = foliage(m, *K, nl - nf, ls, mat, thr, near, width, ctr=ctr)
    if extra: blossom(m, N, par, kids, nf, ls * extra[2], extra[0], (.17 if near else .20) * (1 if lod != '_low' else 1.6), near, .10, each=26 if near else 5 if lod == '_far' else 2, long=1.55)
    for i in rg.integers(0, len(B), fruit): m.tube([B[i], B[i] - (0, 0, .05)], .003, BARK, 3, cap=False); m.ball(B[i] - (0, 0, .085), .040, FRUIT, 10)
    dim(m, 'tree', lod); return m.make(name, new(name))
def new(n): c = hidden(n); return c
LIB = {}
def group(n, objs):
    c = D.collections.new(n); [c.objects.link(o) for o in objs]; LIB[n] = c; return c
def trees(nm, sk, k, girth, nl, ls, mats_, extra=None, fruit=0, width=.42, mid=(1200, 5.5)):
    """Four versions of a tree: near, far (hundreds of metres), and two light ones that are baked into buildings."""
    for sfx, n, big, w in (('', int(nl * .80), 1.11, width), ('_far', int(nl / 9.6), 2.65, .60), ('_mid', *mid, .60), ('_low', 560, 7.4, .62)): group(nm + sfx, [crown_tree(f'{nm}{sfx}_{i}', f'{sk}{i}', girth, n, ls * big, mats_[i % len(mats_)], sfx, extra and (extra[0], extra[1], extra[2] * (.8 if sfx else 1)), 0 if sfx else fruit, w) for i in range(k)])
trees('tree_green', 'green', 4, .21, 62000, .135, (GREEN, LIGHT, LINDEN, DEEP))
trees('tree_jaca', 'jaca', 3, .20, 72000, .095, (LIGHT, GREEN, LINDEN), (PURPLE, .72, .82))
trees('tree_olive', 'olive', 3, .13, 40000, .080, (OLIVE,), width=.26, mid=(820, 6.2))
trees('tree_orange', 'orange', 3, .085, 26000, .088, (DEEP, GREEN), fruit=46, mid=(820, 5.6))
def palm(name, H, nf, lf, seg):
    """Feather palm: a ringed trunk that swells at the foot, young fronds upright in the middle, old ones hanging, leaflets that stand in a V along the rib and droop at the tips."""
    seed(name); m = Mesh(); s = rg.uniform(-.5, .5, 2); k = 46 if seg > 20 else 12; t = np.linspace(0, 1, k); p = bez((0, 0, -.2), (s[0], s[1], H * .5), (s[0] * 2.4, s[1] * 2.4, H), n=k); m.tube(p, np.interp(t, [0, .06, .3, .9, 1], [.27, .20, .155, .135, .19]) + .013 * (np.arange(k) % 2), BARK, 9 if seg > 20 else 6, cap=False); top = p[-1]
    for i in range(nf):
        q_ = i / nf; a = i * 2.39996 + rg.normal(0, .12); e = 1.38 - 1.95 * q_ ** .85 + rg.normal(0, .06); d = np.array([cos(a), sin(a)]); ln = lf * rg.uniform(.80, 1.08) * (.72 + .38 * np.sin(min(q_ * 1.5 + .25, 1) * pi / 2)); t = np.linspace(0, 1, seg); dr = .30 + .55 * q_; x = ln * (t * cos(e * .85) + .16 * t ** 2 * np.sin(max(e, 0))) + .10; z = np.sin(e) * t * ln - (t ** 2.2) * ln * dr; R = np.c_[top[0] + d[0] * x, top[1] + d[1] * x, top[2] + z]; old = q_ > .90; m.tube(R, np.linspace(.030, .005, seg), PALM, 3, cap=False); tone = rg.uniform(.15, .75) * (1 - .3 * q_)
        for sd in (-1, 1):
            q = np.array([-d[1], d[0], 0]) * sd; L_ = np.sin(np.clip(t * .98 + .06, 0, 1) * pi) ** .62 * ln * .25 * rg.uniform(.85, 1.1, seg); up = np.gradient(R, axis=0); up /= np.linalg.norm(up, axis=1)[:, None] + 1e-9; nrm = np.cross(q, up) * sd; nrm = nrm * np.sign(nrm[:, 2:3] + 1e-6); tip = R + q * L_[:, None] * .82 + up * L_[:, None] * .50 + nrm * L_[:, None] * (.26 - .1 * q_) - np.array([0, 0, 1]) * (L_ * rg.uniform(.22, .50, seg))[:, None]; mid = (R + tip) / 2 + nrm * L_[:, None] * .10; w = up * (ln / seg * .40)
            v = np.stack([R - w, R + w, mid + w * .75, mid - w * .75, tip + w * .10, tip - w * .10], 1).reshape(-1, 3); f = np.arange(seg)[:, None] * 6; u = np.repeat(np.clip(tone + rg.uniform(-.12, .16, seg) + .15 * t, 0, .96) if not old else np.full(seg, .99), 6); m.raw(v, np.concatenate([f + [0, 1, 2, 3], f + [3, 2, 4, 5]]), PALM, np.stack([u, np.tile([.3, .3, .7, .7, 1, 1], seg)], 1), True)
    return m.make(name, new(name))
group('palm', [palm('palm_0', 8.5, 40, 3.5, 40), palm('palm_1', 11, 38, 3.6, 40)]); group('palm_far', [palm('palm_far_0', 9.5, 26, 3.7, 16)])
def bush(name, sk, nl, ls, mat, fl=None, amt=0, lod=''):
    """A shrub that is leafy down to the soil. Flowers sit in small domed heads of very different size, thick in some places and missing in others."""
    seed(name[:-2] + sk); m = Mesh(); near = not lod; mat, fl = mini(mat, lod), fl and mini(fl, lod); K = skeleton(sk, .012); N, par, r, kids = K; big = {'': 1, '_far': 2.1, '_mid': 3.4, '_low': 5.2}[lod]
    if near: wood(m, *K, .0034, (5, 4, 3))
    foliage(m, *K, nl, ls, mat, .016, 'mid' if near else False, .46 if near else .66, ctr=np.array([0, 0, .10]), dark=.72, spray=.62)
    if near: k = nl // 7; q = rg.uniform(0, 6.283, k); w = np.sqrt(rg.uniform(.05, 1, k)) * np.ptp(N[:, :2], axis=0).mean() * .33; o = np.stack([np.cos(q), np.sin(q), 0 * q], 1); leaves(m, o * w[:, None] + np.c_[np.zeros((k, 2)), rg.uniform(.02, .30, k)], o * .8 + (0, 0, .6), ls, mat, .46, .4)
    if fl: e = {'': 11, '_far': 5, '_mid': 2, '_low': 1}[lod]; blossom(m, N, par, kids, int(nl * amt), ls * (.70 if near else .68 if lod == '_far' else .74), fl, .040 if near else .062 if lod == '_far' else .08, 'round' if near else False, .22 if near else .06, each=e)
    dim(m, 'bush', lod); return m.make(name, new(name))
for nm, mt, fl, amt in (('bush', GREEN, None, 0), ('bush_magenta', DEEP, MAGENTA, 2.4), ('bush_coral', GREEN, CORAL, 2.2), ('bush_white', DEEP, WHITEF, 1.9), ('bush_purple', LINDEN, PURPLE, 2.3), ('bush_gold', GREEN, GOLDF, 1.8)):
    group(nm, [bush(f'{nm}_{i}', f'bush{i}', 4200, .062, mt if fl or i else LINDEN, fl, amt * .85) for i in range(3)])
    for sfx, n, l_ in (('_far', 420, .19), ('_mid', 135, .37), ('_low', 46, .62)): group(nm + sfx, [bush(f'{nm}{sfx}_0', 'bush1', n, l_, mt, fl, amt * .85, sfx)])
HEART = ((-.12, .30), (.20, .54), (.62, .34)); IVY = ((.02, .34), (.34, .62), (.52, .20)); OVAL = ((.10, .20), (.40, .46), (.72, .34))
def blades(m, B, a, n, size, mat, u, shape=HEART, bend=.22, fold=.16):
    """Broad leaves with a middle rib: four faces each, with a heart, ivy or oval outline. B is the foot, a the direction, n the side that faces the light."""
    N_ = len(B); a = a / np.linalg.norm(a, axis=1)[:, None]; n = n - a * (n * a).sum(1)[:, None]; n /= np.linalg.norm(n, axis=1)[:, None] + 1e-9; b = np.cross(n, a); s = np.broadcast_to(size, N_)[:, None]; P = lambda t, w: B + a * s * t + b * s * w + n * s * (abs(w) * fold * 2 - bend * max(t, 0) ** 2)
    (t0, w0), (t1, w1), (t2, w2) = shape; V_ = [P(0, 0), P(.46, 0), P(1, 0), P(t0, w0), P(t1, w1), P(t2, w2), P(t0, -w0), P(t1, -w1), P(t2, -w2)]; i = np.arange(N_)[:, None] * 9; f = np.concatenate([i + q for q in ([0, 1, 4, 3], [1, 2, 5, 4], [0, 6, 7, 1], [1, 7, 8, 2])]); m.raw(np.stack(V_, 1).reshape(-1, 3), f, mat, veined(u, [0, 0, 0, 1, 1, 1, -1, -1, -1], [0, .46, 1, t0, t1, t2, t0, t1, t2], 9) if mat.name in VEIN else np.stack([np.repeat(np.clip(u, 0, 1), 9), np.tile([0, 0, .3, .55, .75, .95, .55, .75, .95], N_)], 1), True)
def cards(m, B, a, n, size, mat, u, width=.62):
    """One bent, uneven quad per leaf or small spray."""
    N_ = len(B); a = a / np.linalg.norm(a, axis=1)[:, None]; n = n - a * (n * a).sum(1)[:, None]; n /= np.linalg.norm(n, axis=1)[:, None] + 1e-9; b = np.cross(n, a); s = np.broadcast_to(size, N_)[:, None]; e1, e2, w1, w2 = (rg.uniform(x, y, N_)[:, None] for x, y in ((.28, .55), (.28, .55), (.36, .60), (.36, .60)))
    m.raw(np.stack([B, B + a * s * e1 - b * s * width * w1 + n * s * .08, B + a * s - n * s * .16, B + a * s * e2 + b * s * width * w2 + n * s * .08], 1).reshape(-1, 3), np.arange(N_ * 4).reshape(-1, 4), mat, np.stack([np.repeat(np.clip(u, 0, 1), 4), np.tile([.2, .7, 1, .7], N_)], 1), True)
def cypress(name, H, nl, ls, far=False):
    """Hundreds of upright sprays laid over one another like roof tiles, so the outline is feathery, single tips stand out and the sides have dark gaps."""
    seed(name); m = Mesh(); m.tube([(0, 0, -.2), (0, 0, H * .12)], [.18, .15], BARK, 5, cap=False); shape = lambda z: H * .080 * np.sin(np.clip(z, 0, 1) ** .58 * pi * .95 + .10).clip(.02) ** .80 * (1 + .05 * np.sin(z * 23)); p_ = rg.uniform(0, 6.283, 4); lobe = lambda a, z: 1 + .13 * np.sin(a * 2 + z * 7 + p_[0]) + .10 * np.sin(a * 3 - z * 15 + p_[1]) + .07 * np.sin(a + z * 29 + p_[2])
    c_ = np.linspace(.04, .90, 5 if nl < 999 else 9); b_ = np.linspace(0, 2 * pi, 6); core = np.stack([np.stack([np.cos(b_) * R, np.sin(b_) * R, 0 * b_ + z_ * H + .3], 1) for z_, R in zip(c_, shape(c_) * (.66 if far else .54))]); m.grid(core, DARK, uv=np.full((*core.shape[:2], 2), .02))      # dark inside, so no light shines through the gaps
    k = 220 if far else 1150; zc = rg.uniform(.0, .94, k) ** .90; ac = np.arange(k) * 2.39996 + rg.normal(0, .5, k); out_ = rg.random(k) < .10; rc = shape(zc) * rg.uniform(.70, 1.02, k) * np.where(out_, 1.14, 1) * lobe(ac, zc); ln = rg.uniform(.050, .105, k) * (1.2 - zc * .55) * np.where(out_, 1.25, 1); q = rg.integers(0, k, nl); w = rg.uniform(0, 1, nl) ** .85; wid = .21 * np.sin(np.clip(w * .86 + .10, 0, 1) * pi) ** .7 * (1 - .45 * zc[q]) * (2.0 if far else 1)
    z = zc[q] + w * ln[q]; r = np.minimum(rc[q] * (1 - .16 * w), shape(np.minimum(z, .985)) * 1.16 * lobe(ac[q], z) + .05) + w * .07 + rg.normal(0, .035, nl); a = ac[q] + rg.normal(0, .55, nl) * wid / np.maximum(r, .22); o = np.stack([np.cos(a), np.sin(a), 0 * a], 1); P = o * r[:, None]; P[:, 2] = z * H + .3
    cards(m, P, o * rg.uniform(.05, .55, nl)[:, None] + np.stack([-np.sin(a), np.cos(a), 0 * a], 1) * rg.normal(0, .30, nl)[:, None] + (0, 0, 1.0), o + (0, 0, .25) + rg.normal(0, .38, (nl, 3)), ls * rg.uniform(.65, 1.25, nl), DARK, .08 + .52 * w + rg.normal(0, .17, k)[q] + rg.uniform(-.1, .14, nl) + .9 * (lobe(ac[q], z) - 1), .42 if far else .36); return m.make(name, new(name))
group('cypress', [cypress('cypress_0', 13, 62000, .19)]); group('cypress_far', [cypress('cypress_far_0', 13, 2700, .62, True)]); group('cypress_low', [cypress('cypress_low_0', 13, 260, 1.55, True)])
def strands(ln, w, k, tight=.30, sway=.10):
    """Stems that rise from the soil, bend over the rim and hang. Many are short, a few are long, and they lie in several layers. Returns points (k, 24, 3), lengths and layer depth 0 to 1."""
    x = np.sort(rg.uniform(-w / 2, w / 2, k)); q = rg.uniform(0, 1, k); lump = .5 + .5 * np.sin(x * 5.1 / w + rg.uniform(0, 6)) * np.sin(x * 11.3 / w + rg.uniform(0, 6)); l = ln * (tight + (1 - tight) * q ** 1.1 * (.60 + .40 * lump)) * (1 - .22 * (2 * np.abs(x) / w) ** 2); d = np.clip(.60 * rg.uniform(0, 1, k) + .40 * lump, 0, 1); t = np.linspace(0, 1, 24)[None] ** 1.35; g = t * l[:, None]
    y = .06 + (.08 + .48 * d)[:, None] * np.sin(np.minimum(g / .42, 1) * pi / 2) - .10 * t * d[:, None]; z = (.07 + .13 * rg.random(k))[:, None] * np.sin(np.minimum(g / .30, 1) * pi) - np.maximum(g - .24, 0) * 1.0; ph = rg.uniform(0, 6.28, (k, 1)); X = x[:, None] + sway * np.sin(g * 1.7 + ph) * np.minimum(g, 1.2) * .6 + rg.normal(0, .10, (k, 1)) * np.minimum(g, 1.6); y = y + .05 * np.sin(g * 2.3 + ph * 2) * np.minimum(g, 1); return np.stack([X, y, z], -1), l, d
def along(P, l, n, power=1.0, knot=0):
    """n places on the strands, shared out by length. With knot (metres) they gather in tufts, each tuft a little apart from the next. Returns point, direction, strand number, position 0 to 1 and place in the tuft, 0 on top and 1 below."""
    w = l ** power; i = rg.choice(len(P), n, p=w / w.sum()); t = rg.uniform(0, 1, n); f_ = np.full(n, .5)
    if knot: K = np.maximum(l / knot * rg.uniform(.8, 1.25, len(P)), 1)[i]; h = rg.uniform(0, 1, len(P))[i]; c = np.floor(t * K + h); f_ = rg.beta(1.5, 1.9, n); t = np.clip((c + .10 + f_ * .80 - h) / K, 0, 1)
    f = t ** (1 / 1.35) * 22.999; j = f.astype(int); e = (f - j)[:, None]; A_, B_ = P[i, j], P[i, j + 1]; d = B_ - A_; return A_ * (1 - e) + B_ * e, d / (np.linalg.norm(d, axis=1)[:, None] + 1e-9), i, t, f_
def drape(m, P, l, d, n, size, mat, shape=None, side=.75, width=.62, tips=.33, top=.16, tone=0.0, knot=0, hang=.60, reach=0.0, depth=(.10, .34)):
    """Leaves on hanging strands. They stand off to both sides, hang like roof tiles and turn outward to the light. A cushion covers the soil, young pale leaves sit at the tips, and here and there between the others. reach: each leaf stands on a stalk of up to this length, so the strands stay open and show single leaves."""
    B, dr, i, t, f_ = along(P, l, n, 1.0, knot); k = int(n * top); f_[:k] = .5; B[:k] = P[i[:k], rg.integers(0, 7, k)] + rg.normal(0, .07, (k, 3)) * (1.6, 1, .6); t[:k] = 0; sg = np.where(rg.random(n) < .5, -1, 1)[:, None]; out = np.array([0, 1.0, 0]); cap = (np.arange(n) < k)[:, None]
    a = dr * hang + np.array([1.0, 0, 0]) * sg * side * rg.uniform(.5, 1.3, (n, 1)) + out * rg.uniform(.25, .95, (n, 1)) + rg.normal(0, .22, (n, 3)); a = np.where(cap, np.c_[rg.normal(0, .8, n), rg.uniform(-.2, 1, n), rg.uniform(-.2, .3, n)], a); nn = out * .80 + (0, 0, .62) + np.array([.35, 0, 0]) * sg + rg.normal(0, .34, (n, 3)); nn = np.where(cap, (0, .35, 1) + rg.normal(0, .3, (n, 3)), nn)
    if reach: e = reach * rg.uniform(.15, 1, (n, 1)); B = B + np.array([1.0, 0, 0]) * sg * e + out * e * rg.uniform(-.3, .9, (n, 1)) + rg.normal(0, .012, (n, 3))
    s = size * rg.uniform(.68, 1.22, n) * (1.12 - .38 * t); tw = rg.normal(0, .13, len(P))[i]; u = depth[0] + depth[1] * d[i] + tips * t ** 2.2 + rg.uniform(-.12, .16, n) + np.where(rg.random(n) < .11, rg.uniform(.14, .40, n), 0) + tw + tone + .14 * cap[:, 0] + (.42 * (.5 - f_) if knot else 0); u = np.where(rg.random(n) < .022, .99, np.minimum(u, .95)) if reach else u; (blades(m, B, a, nn, s, mat, u, shape) if shape else cards(m, B, a, nn, s, mat, u, width)); return B
def stems(m, P, l, r=.0045, every=3, mat=None):
    for q, k in zip(P, l): m.tube(q[::every], np.linspace(r, r * .45, len(q[::every])), mat or BARK, 3, cap=False)
IVYM = veinmat('VineIvyNear', ['1f3914', '355c20', '557f31', '92ae56'], .44, .44, thru=(1.56, 1.50, .42), pale=.60, rows=4.0); IVYF = leafmat('VineIvy', ['1f3914', '355c20', '557f31', '92ae56'], .44, .42, thru=(1.56, 1.50, .42), under=.45); CREEP = leafmat('VineCreeper', ['1f3a13', '385f21', '588131', '8eab4d'], .45, .34, thru=(1.54, 1.48, .44), under=.4); LIME = veinmat('VineLimeNear', ['34541c', '51782a', '76983d', 'aabf63'], .46, .38, thru=(1.52, 1.46, .44)); LIMEF = leafmat('VineLime', ['34541c', '51782a', '76983d', 'aabf63'], .46, .36, thru=(1.52, 1.46, .44)); SILVER = leafmat('VineSilver', ['344a21', '536c31', '768f49', 'a4b96c'], .38, .26, under=.15); FERNG = leafmat('VineFern', ['24401a', '3f6726', '5f8c38', '93b058'], .48, .24); LEAFY = LINDEN; WIST = leafmat('WisteriaFl', ['6248a6', '8467cc', 'ab95e6', 'd6cbf6'], .48, .08, '5a7030', thru=(1.32, 1.03, .98), under=0, warm=.06); WLEAF = leafmat('VineFresh', ['3a5a1c', '5a7f2a', '83a040', 'b7c26c'], .48, .28)
def racemes(m, P, l, n, long, r, florets, size, mat, fine=True):
    """Wisteria: flower clusters that hang free and taper. The florets open from the top, so the tone runs from pale lilac down to deep violet buds."""
    B, dr, i, t, _ = along(P, l, n, 1.1); B = B + np.stack([rg.normal(0, .05, n), rg.uniform(.02, .14, n), rg.uniform(-.06, .03, n)], 1); L_ = long * rg.uniform(.60, 1.25, n); q = np.tile((np.arange(florets) + .5) / florets, n); q = np.clip(q + rg.normal(0, .02, len(q)), 0, 1); j = np.repeat(np.arange(n), florets); a = np.arange(len(q)) * 2.39996 + j; R = r * (1 - q) ** .62 * (.55 + .45 * np.minimum(q / .10, 1)) * rg.uniform(.55, 1.1, len(q)) + .006; C = B[j] + np.stack([np.cos(a) * R, np.sin(a) * R, -q * L_[j]], 1) + np.stack([.03 * np.sin(q * 3 + j), .02 * q, 0 * q], 1)
    o = np.stack([np.cos(a), np.sin(a), np.full(len(q), .25)], 1); ax = np.stack([np.cos(a) * .8, np.sin(a) * .8, np.full(len(q), -.55)], 1) + rg.normal(0, .25, (len(q), 3)); s = size * (1.15 - .62 * q) * rg.uniform(.8, 1.2, len(q)); u = np.clip(.86 - .80 * q + rg.normal(0, .10, n)[j] + rg.uniform(-.10, .10, len(q)), 0, 1)
    (blades(m, C, ax, o + rg.normal(0, .3, o.shape), s, mat, u, HEART, .30, .22) if fine == 'hi' else cards(m, C, ax, o + rg.normal(0, .3, o.shape), s * 1.15, mat, u, .95))
def bracts(m, P, l, n, rad, each, size, mat, fine=True):
    """Bougainvillea: loose bunches of papery bracts on short side shoots, some sun bleached, some deep."""
    B, dr, i, t, _ = along(P, l, n, 1.0, .34); o = np.stack([rg.normal(0, .55, n), rg.uniform(.35, 1, n), rg.normal(.15, .45, n)], 1); o /= np.linalg.norm(o, axis=1)[:, None]; B = B + o * rg.uniform(.04, .16, n)[:, None]; j = np.repeat(np.arange(n), each); w = rg.normal(0, 1, (n * each, 3)); w /= np.linalg.norm(w, axis=1)[:, None]; w = w + o[j] * .55; w /= np.linalg.norm(w, axis=1)[:, None]; R = rad * rg.uniform(.5, 1.25, n)[j] * rg.uniform(.45, 1, n * each)
    u = np.clip(rg.uniform(.05, .70, n)[j] + (w * o[j]).sum(1) * .16 + rg.uniform(-.10, .14, n * each), 0, 1); s = size * rg.uniform(.7, 1.2, n * each); ax = np.cross(w, rg.normal(0, 1, w.shape)) + w * .35; C = B[j] + w * R[:, None]
    (blades(m, C, ax, w + rg.normal(0, .35, w.shape), s, mat, u, HEART, .25, .20) if fine == 'hi' else cards(m, C, ax, w + rg.normal(0, .35, w.shape), s, mat, u, .85))
def fronds(m, w, k, ln, pairs, mat):
    """Sword fern on the rim: long arching fronds that lean out and hang, with small leaflets on both sides."""
    for x in rg.uniform(-w / 2, w / 2, k):
        L_ = ln * rg.uniform(.55, 1.15); a = rg.normal(pi / 2, .62); o = np.array([cos(a), sin(a), 0]); t = np.linspace(0, 1, pairs)[:, None]; r = np.array([x, rg.uniform(-.02, .16), .02]) + o * L_ * (t - .28 * t ** 2) * .72 * rg.uniform(.7, 1.2) + np.array([0, 0, 1.0]) * L_ * (rg.uniform(.35, .75) * t - rg.uniform(1.05, 1.35) * t ** 2); d = np.gradient(r, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; sd = np.cross(d, (0, 0, 1.0)); sd /= np.linalg.norm(sd, axis=1)[:, None] + 1e-6; m.tube(r[::4], np.linspace(.0035, .0015, len(r[::4])), mat, 3, cap=False); tone = rg.uniform(.05, .55); s_ = .085 * ln * np.sin(np.clip(t[:, 0] * .93 + .05, 0, 1) * pi) ** .55 * rg.uniform(.85, 1.15, pairs)
        for q in (-1, 1): cards(m, r, sd * q + d * .30 + (0, 0, -.12) + rg.normal(0, .07, r.shape), np.cross(sd, d) + (0, .25, .35) + rg.normal(0, .14, r.shape), s_, mat, tone + .35 * t[:, 0] + rg.uniform(-.06, .10, pairs), .30)
def vine(name, ln, w, kind, k, nl, ls, lod=''):
    """Hangs down from the origin. +Y faces away from the wall. kind: ivy, creeper, lime, silver, fern, bougain (magenta), blush (pink to white) or wisteria."""
    seed(name); m = Mesh(); near = not lod; mm = lambda q: mini(q, lod)
    if kind == 'fern': fronds(m, w, k, ln, nl, FERNG)
    elif kind in ('ivy', 'creeper', 'lime', 'silver'):
        P, l, d = strands(ln, w, k, dict(ivy=.46, creeper=.54, lime=.42, silver=.46)[kind] if near else dict(ivy=.48, creeper=.60, lime=.48, silver=.56)[kind], dict(ivy=.12, creeper=.05, lime=.12, silver=.03)[kind]); mat = dict(ivy=IVYM if near else IVYF, creeper=CREEP, lime=LIME if near else LIMEF, silver=SILVER)[kind]; mat = mm(mat); big_leaf = near and kind != 'creeper'
        if near: stems(m, P, l, .0045 if kind in ('ivy', 'lime') else .0028)
        drape(m, P, l, d, nl, ls, mat, (IVY if kind == 'ivy' else HEART) if big_leaf else None, np.where(np.arange(nl) % 3 == 0, .85, .42)[:, None] if not near else .95 if kind == 'lime' else .8 if big_leaf else .60, .74 if not near else .68, knot=0 if kind in ('ivy', 'lime') and near else .17 if near else dict(far=.42, mid=.65, low=1.0)[lod], hang=.60 if near else 1.0, **(dict(reach=dict(ivy=.075, creeper=.030, lime=.105, silver=.035)[kind], depth=(.02, .48)) if near else {}))
    else:
        P, l, d = strands(ln, w, k, .36 if near else .46, .14); big = 1 if near else ls / .10
        if near: stems(m, P, l, .006)
        if kind == 'wisteria': drape(m, P, l, d, int(nl * (.28 if near else .30)), ls, mm(WLEAF), OVAL if near else None, .9, tips=.3, top=.42); n = int(nl * .080) + 3 if near else int(nl * .125) + 2; racemes(m, P, l, int(n * 1.12) if near else n, .52 if near else .90, .080 if near else .090, 40 if near else dict(far=11, mid=6, low=4)[lod], .050 if near else .094 * big ** .62, mm(WIST), 'hi' if near else False)
        else:
            fl, sh, c = (MAGENTA, GREEN, .180) if kind == 'bougain' else (BLUSH, LEAFY, .165); drape(m, P, l, d, int(nl * (.40 if near else .44)), ls * .85, mm(sh), OVAL if near else None, .85, tips=.3, top=.30)
            bracts(m, P, l, int(nl * c * (1 if near else .9)) + 3, .095 if near else .16, 19 if near else dict(far=6, mid=5, low=4)[lod], .055 if near else .088 * big ** .72, mm(fl), 'hi' if near else False)
    dim(m, 'vine', lod); return m.make(name, new(name))
group('vine', [vine('vine_0', 3.9, 2.2, 'ivy', 42, 3100, .140), vine('vine_1', 5.5, 2.0, 'creeper', 52, 9000, .136), vine('vine_2', 2.8, 2.4, 'lime', 32, 1800, .148), vine('vine_3', 4.7, 1.9, 'silver', 42, 5200, .086), vine('vine_4', 1.3, 2.3, 'fern', 52, 34, 0), vine('vine_5', 5.0, 2.4, 'ivy', 42, 4100, .140), vine('vine_6', 5.2, 2.4, 'creeper', 60, 9400, .128)]); group('vine_flower', [vine('vinef_0', 3.3, 2.2, 'bougain', 40, 3400, .10), vine('vinef_1', 4.2, 2.0, 'wisteria', 34, 4400, .11), vine('vinef_2', 3.4, 2.1, 'blush', 38, 3400, .10), vine('vinef_3', 3.7, 2.3, 'wisteria', 36, 4200, .11)])
group('vine_far', [vine('vine_far_0', 4.5, 2.4, 'ivy', 25, 2300, .255, 'far'), vine('vine_far_1', 7.5, 2.4, 'creeper', 24, 2800, .255, 'far'), vine('vine_far_2', 3.5, 2.5, 'lime', 24, 1700, .255, 'far')]); group('vine_flower_far', [vine('vinef_far_0', 4, 2.4, 'bougain', 22, 1200, .225, 'far'), vine('vinef_far_1', 4.5, 2.2, 'wisteria', 22, 1150, .235, 'far'), vine('vinef_far_2', 4, 2.4, 'blush', 22, 1100, .225, 'far'), vine('vinef_far_3', 4.0, 2.4, 'wisteria', 22, 1150, .235, 'far')])
group('vine_mid', [vine('vine_mid_0', 4.5, 2.4, 'ivy', 13, 300, .47, 'mid'), vine('vine_mid_1', 7.5, 2.4, 'creeper', 14, 410, .48, 'mid')]); group('vine_flower_mid', [vine('vinef_mid_0', 4, 2.4, 'bougain', 20, 380, .36, 'mid'), vine('vinef_mid_1', 4.5, 2.2, 'wisteria', 18, 380, .36, 'mid')])
group('vine_low', [vine('vine_low_0', 4.5, 2.4, 'ivy', 12, 110, .66, 'low'), vine('vine_low_1', 7.5, 2.4, 'creeper', 14, 150, .68, 'low')]); group('vine_flower_low', [vine('vinef_low_0', 4, 2.4, 'bougain', 12, 110, .62, 'low'), vine('vinef_low_1', 4.5, 2.2, 'wisteria', 10, 110, .62, 'low')])
STRAW = leafmat('Straw', ['7a6a3c', 'a5925a', 'cbb983', 'e8dcb4'], .55, .12, thru=(1.25, 1.12, .82), under=0, warm=.10); BLADE = leafmat('LeafBlade', ['3b521c', '587329', '7f9443', 'b3b56c'], .48, .26, 'b59b52', under=0)
def ribbons(m, B, H, lean, w, mat, u, k=4, arch=.55):
    """Grass blades: narrow ribbons that rise, bend over by their own weight and end in a point. B foot, H length, lean direction in the plane."""
    n = len(B); t = np.linspace(0, 1, k + 1)[None, :, None]; H = H[:, None, None]; arch = np.broadcast_to(arch, n)[:, None, None]; d = np.c_[lean, np.zeros(n)][:, None]; P = B[:, None] + H * (d * (t * .30 + t ** 2.2 * arch * 1.1) + np.array([0, 0, 1.0]) * (t * .95 - t ** 3 * arch * .62)); s = np.c_[-lean[:, 1], lean[:, 0], np.zeros(n)]; s = s / (np.linalg.norm(s, axis=1)[:, None] + 1e-9) + rg.normal(0, .45, (n, 3)) * (1, 1, .2); s = (s * np.broadcast_to(w, n)[:, None])[:, None] * (1 - t ** 1.6 * .92)
    v = np.stack([P - s, P + s], 2).reshape(-1, 3); q = np.arange(k)[None] * 2 + np.arange(n)[:, None] * (k + 1) * 2; q = q.ravel()[:, None]; m.raw(v, q + [0, 1, 3, 2], mat, np.stack([np.repeat(np.clip(u, 0, 1), (k + 1) * 2), np.tile(np.repeat(np.linspace(.15, 1, k + 1), 2), n)], 1), True); return P[:, -1], P[:, -1] - P[:, -2]
def tuft(name, n, h, plumes=0, r=.11, w=.0068):
    """Ornamental grass: upright blades in the middle, arching ones around them, short ones at the foot, straw among the green, and slim feathery plumes that catch the light."""
    seed(name); m = Mesh(); a = rg.uniform(0, 2 * pi, n); c = rg.random(n); up, low = c < .38, c > .80; q = np.sqrt(rg.uniform(0, 1, n)); o = np.stack([np.cos(a), np.sin(a)], 1); H = h * np.where(up, rg.uniform(.75, 1.15, n), np.where(low, rg.uniform(.25, .5, n), rg.uniform(.6, 1.1, n))); lean = o * np.where(up, .04 + .16 * q, np.where(low, .35 + .5 * q, .16 + .42 * q))[:, None] + rg.normal(0, .07, (n, 2)); arch = np.where(up, .22, .62) * rg.uniform(.6, 1.35, n); B = np.c_[o * (q * r)[:, None], np.zeros(n)]; dry = rg.random(n) < np.where(low, .34, .12)
    for w_, mt in ((~dry, BLADE), (dry, STRAW)): ribbons(m, B[w_], H[w_], lean[w_], w * rg.uniform(.6, 1.2, w_.sum()), mt, rg.uniform(.05, .85, w_.sum()), 5, arch[w_])
    if plumes:
        a = rg.uniform(0, 2 * pi, plumes); q = np.sqrt(rg.uniform(0, 1, plumes)); o = np.stack([np.cos(a), np.sin(a)], 1); tp, d = ribbons(m, np.c_[o * (q * r * .6)[:, None], np.zeros(plumes)], h * rg.uniform(1.0, 1.55, plumes), o * (q * .40 + .04)[:, None], .0026, STRAW, rg.uniform(.2, .6, plumes), 6, rg.uniform(.15, .6, plumes)); d /= np.linalg.norm(d, axis=1)[:, None]; e = 54; i = np.repeat(np.arange(plumes), e); t = np.tile(np.linspace(0, 1, e), plumes); L_ = h * .42 * rg.uniform(.7, 1.25, plumes)[i]
        C = tp[i] + d[i] * ((t - .6) * L_)[:, None] - np.c_[np.zeros((len(t), 2)), (t * .9) ** 2 * L_ * .30]; w_ = rg.normal(0, 1, (len(t), 3)); w_ -= d[i] * (w_ * d[i]).sum(1)[:, None]; w_ /= np.linalg.norm(w_, axis=1)[:, None]; cards(m, C, d[i] * 1.0 + w_ * .42, w_ + rg.normal(0, .4, w_.shape), .046 * h / .75 * (.35 + np.sin(t * pi * .92 + .12) * .75), STRAW, rg.uniform(.35, 1, len(t)), .16)
    return m.make(name, new(name))
def lavender(name, n, h, nh=26, r=.17, lod=''):
    """A round cushion of narrow silver leaves with many upright flower spikes, each made of whorls of small florets."""
    seed(name); m = Mesh(); near = not lod; k = int(n * (5 if near else 2)); a = rg.uniform(0, 2 * pi, k); q = np.sqrt(rg.uniform(0, 1, k)); o = np.stack([np.cos(a), np.sin(a)], 1); ribbons(m, np.c_[o * (q * r)[:, None], np.zeros(k)], h * rg.uniform(.35, .62, k), o * (q * .8 + .05)[:, None] + rg.normal(0, .2, (k, 2)), .0048 if near else .02, OLIVE, rg.uniform(.05, .9, k), 2, .4)
    a = rg.uniform(0, 2 * pi, n); q = np.sqrt(rg.uniform(0, 1, n)); o = np.stack([np.cos(a), np.sin(a)], 1); tp, d = ribbons(m, np.c_[o * (q * r * .8)[:, None], np.zeros(n)], h * rg.uniform(.78, 1.12, n) * (1.06 - .22 * q), o * (q * .55 + .03)[:, None] + rg.normal(0, .06, (n, 2)), .0022 if near else .006, OLIVE, rg.uniform(.3, .8, n), 3, .22); d /= np.linalg.norm(d, axis=1)[:, None]; i = np.repeat(np.arange(n), nh); t = np.tile(np.linspace(0, 1, nh), n); L_ = h * .30 * rg.uniform(.7, 1.2, n)[i]; w_ = rg.normal(0, 1, (len(t), 3)); w_ -= d[i] * (w_ * d[i]).sum(1)[:, None]; w_ /= np.linalg.norm(w_, axis=1)[:, None]
    C = tp[i] + d[i] * (np.floor(t * 7.99) / 7.99 * L_ - L_ * .62)[:, None] + w_ * .006; cards(m, C, w_ * .75 + d[i] * .8, w_ + d[i] * .3, (.026 if near else .085) * (1.15 - .5 * t) * rg.uniform(.75, 1.2, len(t)), LAV, np.clip(.25 + .5 * t + rg.uniform(-.2, .25, len(t)), 0, 1), .72); return m.make(name, new(name))
group('lavender', [lavender(f'lav_{i}', 84, .62) for i in range(3)]); group('grass', [tuft('grass_0', 520, .72, 24), tuft('grass_1', 620, .80, 0), tuft('grass_2', 420, .62, 38)]); group('lavender_far', [lavender('lav_far', 24, .66, 7, .22, 'far')])
def petalmat(name, dark, mid, pale):
    """Petal: deep at the throat, paler toward the edge, a fan of fine veins, light through the tissue. Whole flowers differ: fresh ones are deep, old ones are bleached."""
    def b(t):
        u, s, _ = t.uv().xyz(); i = u.floor(); x = (u.frac() - .5) * 2; r = t.white(t.vec(i, 1, 1)); r2 = t.white(t.vec(i, 7, 3)); o = t.rand(); v = ((x * (s * -.45 + 1) * 13 + r * 6).sin().abs()).step(0, .30, 1, 0) * s.step(.05, .35) * s.step(1.02, .60); n = t.noise(t.vec(u * 5, s * 4, r * 9), 1.6, 4)
        c = t.mix(s.step(0, .50), dark, mid); c = t.mix((s * .62 + x.abs() * .32 + n * .3 - .47 + r2 * r2 * .50).max(0).min(1), c, pale); c = c.scale((1 - v * .24) * (r * .28 + .87) * (o * .22 + .90))
        d = t.mixs(.52, t.node('BsdfDiffuse', Color=c, Normal=t.bump(v * .6 + n * .5, .002, .5)), t.node('BsdfTranslucent', Color=c.vmul((1.30, 1.06, 1.10)))); f = t.node('Fresnel', IOR=1.4); return bounced(t, t.mixs(f * .16, d, t.node('BsdfGlossy', Color=(1, 1, 1), Roughness=.45)), thin(t, .52, t.mix(s.step(0, .50), dark, t.mix(.30, mid, pale)).scale(.92), (1.30, 1.06, 1.10)))
    return material(name, b)
PET = {'Magenta': petalmat('PetalM', '7d0a4e', 'd42a92', 'f590cc'), 'CoralFl': petalmat('PetalC', 'a82008', 'f2501f', 'fc8e58')}
def bloom(name, mat, centre, n=7, r=.055, stem=.5):
    """Hibiscus style flowers with five real curved petals each, for the first frame."""
    seed(name); m = Mesh(); bz = []
    for i in range(n):
        c = np.array([rg.normal(0, .16), rg.normal(0, .16), stem * rg.uniform(.75, 1.2)]); d = np.array([rg.normal(0, .5), rg.normal(-.3, .5), rg.uniform(.35, .9)]); d /= np.linalg.norm(d); u = np.cross(d, (0, 0, 1)) + 1e-3; u /= np.linalg.norm(u); w = np.cross(d, u); R = r * rg.uniform(.8, 1.2); m.tube(bez((c[0] * .2, c[1] * .2, 0), c * (.6, .6, .7), c, n=8), .004, GREEN, 5, cap=False); ph = rg.uniform(0, 6)
        for k in range(5):
            a = ph + k * 2 * pi / 5; s = np.linspace(0, 1, 12)[:, None]; q = np.linspace(-1, 1, 11)[None]; an = a + q * .62 * np.sin(np.clip(s * 1.15, 0, 1) * pi * .62 + .12); rr = R * (s * (1 + .08 * np.cos(q * 6))); up = R * (.55 * s - .62 * s ** 2.2 + .05 * np.sin(q * 5) * s)
            P = c + (np.cos(an) * rr)[..., None] * u + (np.sin(an) * rr)[..., None] * w + up[..., None] * d; m.grid(P, PET.get(mat.name, mat), uv=np.stack([np.broadcast_to(int(rg.uniform(0, 900)) + q * .49 + .5, (12, 11)), np.broadcast_to(s, (12, 11))], -1) if mat.name in PET else np.stack([np.full((12, 11), rg.uniform(.2, .8)), np.broadcast_to(s * .8 + .2, (12, 11))], -1))
        m.tube([c, c + d * R * .75], [.0035, .002], centre, 5); [m.ball(c + d * R * (.55 + .05 * j) + rg.normal(0, .003, 3), .0028, centre, 6) for j in range(6)]
    P = np.c_[rg.normal(0, .20, (120, 2)), rg.uniform(.02, stem * .95, 120)]; P[:, :2] *= np.minimum(1, .24 / np.maximum(np.hypot(P[:, 0], P[:, 1]), 1e-6))[:, None]; leaves(m, P, np.tile([0, -.3, 1.], (120, 1)), .095, GREEN, .34); return m.make(name, new(name))
group('bloom', [bloom('bloom_m0', MAGENTA, GOLDF), bloom('bloom_m1', MAGENTA, GOLDF), bloom('bloom_m2', MAGENTA, WHITEF, 9), bloom('bloom_c0', CORAL, GOLDF), bloom('bloom_c1', CORAL, WHITEF, 6), bloom('bloom_w0', WHITEF, GOLDF, 6)])
def flowers(m, C, ax, R, mat, seg=(5, 4)):
    """Many whole flowers at once: five curved, slightly ruffled petals round each centre."""
    n = len(C); ax = ax / np.linalg.norm(ax, axis=1)[:, None]; u = np.cross(ax, rg.normal(0, 1, (n, 3))); u /= np.linalg.norm(u, axis=1)[:, None]; w = np.cross(ax, u); a, b = seg; s = np.linspace(0, 1, a)[None, :, None]; q = np.linspace(-1, 1, b)[None, None]; R = (R * rg.uniform(.75, 1.2, n))[:, None, None]; op = rg.uniform(.35, 1.0, n)[:, None, None]
    fi = (np.arange(a - 1)[:, None] * b + np.arange(b - 1)[None]).ravel(); quad = np.stack([fi, fi + 1, fi + b + 1, fi + b], 1)
    for k in range(5):
        ph = (k * 2 * pi / 5 + rg.normal(0, .10, n))[:, None, None]; rf = rg.uniform(0, 6, n)[:, None, None]; an = ph + q * .64 * np.sin(np.clip(s * 1.15, 0, 1) * pi * .62 + .12); rr = R * s * (1 + .07 * np.cos(q * 6)) * (.55 + .45 * op); up = R * ((1.0 - .5 * op) * s - .60 * op * s**2.3 + .07 * np.sin(q * 5 + rf) * s + .08 * q**2 * s)
        P = C[:, None, None] + (np.cos(an) * rr)[..., None] * u[:, None, None] + (np.sin(an) * rr)[..., None] * w[:, None, None] + up[..., None] * ax[:, None, None]; uv = np.stack([np.broadcast_to((rg.integers(0, 900, n))[:, None, None] + q * .49 + .5, P.shape[:3]), np.broadcast_to(s, P.shape[:3])], -1)
        m.raw(P.reshape(-1, 3), (np.arange(n)[:, None, None] * a * b + quad[None]).reshape(-1, 4), mat, uv.reshape(-1, 2), True)
    k = np.repeat(np.arange(n), 4); l = R[k, 0, 0]; a_ = ax[k] + rg.normal(0, .24, (n * 4, 3)); w_ = np.cross(a_, rg.normal(0, 1, (n * 4, 3))); w_ *= (.036 * l / np.linalg.norm(w_, axis=1))[:, None]; e = C[k] + a_ * (l * rg.uniform(.42, .70, n * 4))[:, None]; m.raw(np.stack([C[k] - w_, C[k] + w_, e + w_ * 1.7, e - w_ * 1.7], 1).reshape(-1, 3), np.arange(n * 16).reshape(-1, 4), GOLDF, np.tile([[.2, .2], [.2, .2], [.9, 1], [.9, 1]], (n * 4, 1)))      # stamens
def bougain(name, sk, nf, mat, nl=3800):
    """Flowering shrub for close to the lens."""
    seed(name); m = Mesh(); K = skeleton(sk, .012); N, par, r, kids = K; wood(m, *K, .0034, (6, 5, 4)); foliage(m, *K, nl, .066, GREEN, .014, 'mid', .46, ctr=np.array([0, 0, .10]), dark=.8); tp = np.flatnonzero(kids == 0); q = N[tp]; ph = rg.uniform(0, 6, 3); f = 4.2 / np.ptp(N, axis=0).max(); g = np.sin(q[:, 0] * f * 2 + ph[0]) + np.sin(q[:, 1] * f * 2 + ph[1]) + np.sin(q[:, 2] * f * 2 + ph[2]) + rg.normal(0, .5, len(q)); tp = tp[g > np.quantile(g, .30)]
    i = rg.choice(tp, nf); o = rg.normal(0, 1, (nf, 3)); o /= np.linalg.norm(o, axis=1)[:, None]; o[:, 2] = np.abs(o[:, 2]) * .8; out = N[i] - np.array([0, 0, .2]); out /= np.linalg.norm(out, axis=1)[:, None]; flowers(m, N[i] + o * .055 * rg.uniform(.3, 1, nf)[:, None], o * .8 + out + (0, 0, .2), .040 * np.where(rg.random(nf) < .22, .62, 1.0), mat); return m.make(name, new(name))
group('bougain', [bougain(f'bougain_{i}', f'bush{i}', 1650, PET['Magenta']) for i in range(3)]); group('bougain_coral', [bougain(f'bougain_c{i}', f'bush{i}', 1700, PET['CoralFl']) for i in range(2)])
def limb(name, sk):      # overhanging leafy branch for the top corner of the last shot
    seed(name); m = Mesh(); K = skeleton(sk, .030); wood(m, *K, .0028, (12, 8, 5)); foliage(m, *K, 1900, .120, BRANCH, .008, 'hi', .50, .75, .34, ctr=np.array([1.5, 0, -.3])); return m.make(name, new(name))
group('limb', [limb(f'limb_{i}', f'limb{i}') for i in range(3)])
group('fern', scan('fern_02', ['fern_02_a', 'fern_02_b', 'fern_02_c', 'fern_02_d'], 'fern')); group('broad', scan('calathea_orbifolia_01', [f'calathea_orbifolia_01_{k}' for k in 'abc'], 'broad') + scan('anthurium_botany_01', [f'anthurium_botany_01_{k}' for k in 'abc'], 'broad'))
root = coll('plants'); root.hide_render = False
for c in LIB.values(): root.children.link(c); c.hide_viewport = False
D.collections['plants'].hide_render = True
print('INFO', {k: sum(len(o.data.polygons) for o in c.objects) for k, c in LIB.items()}); save('plants')
