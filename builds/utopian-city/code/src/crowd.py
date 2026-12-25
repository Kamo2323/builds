"""Small and distant things of the city. The renderer walks over every copy in every frame, so copies are kept for what fills more than about ten pixels of the picture.
Smaller things become real faces in one mesh, distant trees stand in rows and groups that count as one copy, and distant traffic is one mesh that moves. What no frame shows is left out."""
from core import *
import core
_V = []
def views():
    """Every fifth frame that shows the city: frame, place, forward, right, up, pixels per metre one metre away (film 1920 wide)."""
    if not _V:
        c = np.load(WORK / 'cam.npy')
        for f in range(0, L.NF + 1, 5):
            if 292 < f < 398: continue      # inside the great tower
            x, y, z, yaw, pitch, _, lens = c[min(f * 4, len(c) - 1), :7]; a, b = radians(yaw), radians(pitch); F = np.array([sin(a) * cos(b), cos(a) * cos(b), sin(b)]); R = np.array([cos(a), -sin(a), 0.0]); _V.append((f, np.array([x, y, z]), F, R, np.cross(R, F), 1920 * lens / 36))
    return _V
def _px(d, F, R, U, k, reach, wide): w = d @ F; s = k / np.maximum(w, 1.0); return np.where((w > 1) & (np.abs(d @ R) * s < 960 + wide + reach * s) & (np.abs(d @ U) * s < 540 + wide + reach * s), s, 0.0)
def seen(q, reach=8.0, wide=60):
    """Pixels per metre in the frame that shows each place largest, 0 where no frame looks. reach (metres) and wide (pixels) leave a border for tall things and shadows."""
    q = np.asarray(q, float).reshape(-1, np.shape(q)[-1])[:, :3]; best = np.zeros(len(q))
    for f, p, F, R, U, k in views(): best = np.maximum(best, _px(q - p, F, R, U, k, reach, wide))
    return best
def seen_lane(q, cy):
    """The same for things on a lane, each at the place where it drives or walks in that frame."""
    s0 = np.array(q['s0'], float); best = np.zeros(len(s0))
    for f, p, F, R, U, k in views():
        s = (s0 + q['v'] * f / L.FPS) % q['ln']; a = q['a0'] + s / q['R'] if 'R' in q else 0; P = np.stack([np.cos(a) * q['R'], cy + np.sin(a) * q['R'], 0 * s], 1) if 'R' in q else np.stack([q['x'] + cos(q['h']) * s, q['y'] + sin(q['h']) * s, 0 * s], 1); best = np.maximum(best, _px(P - p, F, R, U, k, 6.0, 60))
    return best
def lanes_by_size(lanes, size, lo, hi, cy, kinds=None, r=None):
    """Splits moving things into near ones (more than hi pixels) and far ones (lo to hi). The rest is left out. kinds: number of stand-ins for the far ones, picked by r."""
    near, far = [], []
    for q in lanes:
        if not len(q['s0']): continue
        p = seen_lane(q, cy) * size
        for out, ok in ((near, p >= hi), (far, (p >= lo) & (p < hi))):
            i = np.flatnonzero(ok)
            if len(i): out.append(dict(q, s0=[q['s0'][j] for j in i], idx=[q['idx'][j] if out is near or not kinds else r.randrange(kinds) for j in i]))
    return near, far
# ---------------------------------------------------------------- one mesh from many small things
def shape(m):
    """A small mesh as arrays, sorted by material and corner count."""
    v, lo, tot, mi, uv = (np.concatenate(q) for q in (m.v, m.loops, m.tot, m.mi, m.uv)); st = np.r_[0, np.cumsum(tot)[:-1]]; out = []
    for i, c in sorted(set(zip(mi.tolist(), tot.tolist()))): f = st[(mi == i) & (tot == c)][:, None] + np.arange(c); g = lo[f]; u, j = np.unique(g, return_inverse=True); out.append((m.mats[i], v[u], j.reshape(g.shape), uv[f]))
    return out
def merge(m, shp, P, rot=0.0, sc=1.0, du=0.0, dv=0.0):
    """Puts copies of a shape into the mesh m as real faces. du, dv move the texture place of each copy, which gives it its own colour. Returns the number of faces."""
    P = np.asarray(P, float).reshape(-1, 3); n = len(P); one = lambda q: np.broadcast_to(np.asarray(q, float), (n,))[:, None]
    if not n or not shp: return 0
    c, s, k = np.cos(one(rot)), np.sin(one(rot)), one(sc); sh = np.concatenate([one(du), one(dv)], 1)[:, None, None]
    for mt, v, f, uv in shp: w = np.stack([(v[None, :, 0] * c - v[None, :, 1] * s) * k, (v[None, :, 0] * s + v[None, :, 1] * c) * k, v[None, :, 2] * k], -1) + P[:, None]; m.raw(w.reshape(-1, 3), (f[None] + np.arange(n)[:, None, None] * len(v)).reshape(-1, f.shape[1]), mt, (uv[None] + sh).reshape(-1, f.shape[1], 2), False)
    return n * sum(len(q[2]) for q in shp)
def open_box(m, c, s, side, top=None):
    """A box without its underside. c: middle of the floor."""
    x, y, h = s[0] / 2, s[1] / 2, s[2]; p = np.array([(-x, -y), (x, -y), (x, y), (-x, y)]) + c[:2]; m.raw(np.r_[np.c_[p, np.full(4, c[2])], np.c_[p, np.full(4, c[2] + h)]], [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], side, None, False); m.raw(np.c_[p, np.full(4, c[2] + h)], [(0, 1, 2, 3)], top or side, None, False)
def light_things(k):
    """Stand-ins for things between 3 and 10 pixels: only the faces that such a small picture can still show."""
    S_ = {}; al, wh, wd, gy = k['al'], k['wh'], k['wd'], k['gy']; tile = lambda x, y, a, b, z: [(x - a, y - b, z), (x + a, y - b, z), (x + a, y + b, z), (x - a, y + b, z)]
    for i, (w, h) in enumerate(((1.75, 2.55), (2.1, 2.8), (1.6, 2.4))): m = Mesh(); a = np.arange(6) * pi / 3 + .26; m.raw(np.r_[np.c_[np.cos(a) * w * 1.08, np.sin(a) * w * 1.08, np.full(6, h)], [(0, 0, h + .62)]], [(j, (j + 1) % 6, 6) for j in range(6)], k['cloth'], np.array([[(j * .6 + 1, 0), (j * .6 + 1.6, 0), (j * .6 + 1.3, 1)] for j in range(6)]), False); open_box(m, (0, 0, .35), (1.5, 1.5, .42), wd); S_[f'parasol{i}'] = m
    for i in range(2): m = Mesh(); open_box(m, (0, 0, 0), (3.2, 1.3, .95), wd, k[('rub', 'cloth')[i]]); m.raw([(-1.8, -1.3, 2.25), (1.8, -1.3, 2.25), (1.8, .9, 2.95), (-1.8, .9, 2.95), (-1.8, -1.32, 1.95), (1.8, -1.32, 1.95)], [(0, 1, 2, 3), (4, 5, 1, 0)], k['cloth'], np.array([[(1, 0), (4.6, 0), (4.6, 2), (1, 2)]] * 2), False); S_[f'stall{i}'] = m
    m = Mesh(); m.raw(tile(0, 0, 1.1, .25, .46) + [(-1.1, .26, .5), (1.1, .26, .5), (1.1, .30, .9), (-1.1, .30, .9)], [(0, 1, 2, 3), (4, 5, 6, 7)], wd, None, False); S_['bench'] = m
    m = Mesh(); open_box(m, (0, 0, 0), (2.6, 1.3, .56), wh, k['lawn']); S_['planter'] = m
    m = Mesh(); m.raw(tile(0, -.2, .31, .52, .38) + [(-.31, .30, .38), (.31, .30, .38), (.31, .72, .80), (-.31, .72, .80)], [(0, 1, 2, 3), (4, 5, 6, 7)], wh, None, False); S_['lounger'] = m
    for i, s_ in enumerate(((2.6, 1.5, 1.5), (1.4, 1.4, 1.9), (3.6, 1.2, 1.1))): m = Mesh(); open_box(m, (0, 0, .1), (s_[0], s_[1], s_[2] + .1), k[('al', 'gy', 'lou')[i]]); [m.raw(tile(x, 0, .36, .36, s_[2] + .23), [(0, 1, 2, 3)], k['dk'], None, False) for x in np.arange(-s_[0] / 2 + .65, s_[0] / 2 - .3, 1.1)]; S_[f'cooler{i}'] = m
    m = Mesh(); [(open_box(m, (x, 0, .15), (1.5, 2.1, .5), wh), m.raw(tile(x, 0, .67, .97, .70), [(0, 1, 2, 3)], k['cg2'], None, False)) for x in (-1.9, 0, 1.9)]; S_['skylight'] = m
    m = Mesh(); [m.raw([(x - .52, -.95, .35), (x + .52, -.95, .35), (x + .52, .95, 1.05), (x - .52, .95, 1.05)], [(0, 1, 2, 3)], k['pv'], None, False) for x in np.arange(-2.2, 2.3, 1.1)]; S_['solar'] = m
    for i, sit in enumerate((0, 1)): S_[('folk', 'folk_sit')[i]] = light_folk(k, sit)
    return S_
def light_folk(k, sit=0, v=.5):
    """A person of 14 faces. v picks the clothes."""
    m = Mesh(); d = .44 * sit; sq = lambda w, t, z, y=0: [(-w, y - t, z), (w, y - t, z), (w, y + t, z), (-w, y + t, z)]
    for z0, z1, a, b, u, up in ((0, .87 - d, (.15, .11), (.16, .13), 2, None), (.87 - d, 1.48 - d, (.17, .13), (.24, .15), 1, 1), (1.48 - d, 1.77 - d, (.09, .10), (.095, .10), 0, 3)):
        m.raw(sq(*a, z0) + sq(*b, z1), [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], k['folk'], np.full((4, 4, 2), (u, v), float), False)
        if up is not None: m.raw(sq(*b, z1), [(0, 1, 2, 3)], k['folk'], np.full((1, 4, 2), (up, v), float), False)
    return m
def light_pod(ln, wd, hg, bx, paint, glass):
    """A car of 10 faces: body, bonnet, four windows and the roof."""
    m = Mesh(); a, b, w = ln / 2 * .97, .88, wd / 2 * .97; m.raw([(-w * .92, -a, .22), (w * .92, -a, .22), (w * .92, a, .22), (-w * .92, a, .22), (-w, -a, .80), (w, -a, .80), (w, a, .70), (-w, a, .70)], [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)], paint, None, False)
    y = [q * ln for q in ((-.47, .40, -.44, .28) if bx else (-.42, .27, -.27, .10))]; c, e = w * .93, w * .76; P = [(-c, y[0], .77), (c, y[0], .77), (c, y[1], .72), (-c, y[1], .72), (-e, y[2], hg), (e, y[2], hg), (e, y[3], hg), (-e, y[3], hg)]; m.raw(P, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], glass, None, False); m.raw(P[4:], [(0, 1, 2, 3)], paint, None, False); return m
# ---------------------------------------------------------------- plants
TALL = dict(tree_green=10.5, tree_jaca=8.5, tree_olive=6.0, tree_orange=5.0, cypress=13.0, palm=11.0, lavender=.7, grass=.8)      # height in metres at scale 1. Everything else is a bush of 1.7 m
def few_leaves(PL, nm, n):
    """A bush with about n larger leaves, as shapes for merge(). None while the plants are not there."""
    c = PL.get(nm) if hasattr(PL, 'get') else None
    if c is None or not len(c.objects) or getattr(c.objects[0], 'data', None) is None: return None
    v, li, ls, uv, mi, ml = core._arrays(c.objects[0]); tot = np.diff(np.r_[ls, len(li)]); m = Mesh(); f_ = len(ls)
    for i in np.unique(mi):
        a = np.flatnonzero(mi == i); a = a[np.linspace(0, len(a) - 1, max(1, round(n * len(a) / f_))).round().astype(int)] if len(a) > n * len(a) / f_ else a; k = min(2.6, sqrt((mi == i).sum() / len(a))) * .94
        for j in a: q = li[ls[j]:ls[j] + tot[j]]; p = v[q]; o = p.mean(0); m.raw(o * (.96, .96, .96) + (p - o) * k, [range(len(q))], ml[i], uv[ls[j]:ls[j] + tot[j]][None], True)
    return shape(m)
class Alley:
    """Collects street trees in the order of their rows, so that distant ones can stand as rows that count as one copy."""
    def __init__(s): s.r = {}
    def add(s, key, i, kind, p, z, sc): s.r.setdefault(key, []).append((i, kind, *p, z, sc))
def rows(al, site, G, lim=15.0):
    """Trees taller than lim pixels go to `site` one by one. The others become rows of up to six: G collects (row kind, x, y, z, stretch along the row, size, heading)."""
    for a in al.r.values():
        P = np.array([q[2:] for q in a], float); K_ = [q[1] for q in a]; I_ = [q[0] for q in a]; px = seen(P) * P[:, 3] * [TALL.get(q, 6.0) for q in K_]; i = 0
        while i < len(a):
            if px[i] >= lim: site.add(K_[i], tuple(P[i, :3]), P[i, 3]); i += 1; continue
            n = 1
            while n < 6 and i + n < len(a) and px[i + n] < lim and I_[i + n] == I_[i] + n and abs(P[i + n, 2] - P[i, 2]) < .5: n += 1
            j = slice(i, i + n); i += n
            if px[j].max() < 2.5: continue
            c = P[j].mean(0); d = P[j][-1] - P[j][0]; ks = K_[j]; kind = max(sorted(set(ks)), key=ks.count); G.append((f'{kind}_{n}', *c[:3], hypot(*d[:2]) / (n - 1) / ROW if n > 1 else c[3], c[3], atan2(d[1], d[0]) if n > 1 else (c[0] * 7.3) % 6.28))
ROW = 9.0      # metres between the trees of a row before it is stretched
def clumps(site, G, lim=15.0, cell=17.0):
    """The same for trees that stand freely: distant ones of a kind that share a square of 17 m become one group."""
    for k in [k for k in site.p if k in TALL and TALL[k] > 4]:
        a = np.array(site.p[k], float); px = seen(a) * a[:, 3] * TALL[k]; site.p[k] = [tuple(q) for q in a[px >= lim]]; b = a[(px < lim) & (px >= 2.5)]; cells = {}
        for q in b: cells.setdefault((int(q[0] // cell), int(q[1] // cell), round(q[2] / 1.5)), []).append(q)
        for c in cells.values():
            c = sorted(c, key=lambda q: q[0] + q[1])
            for i in range(0, len(c), 4): q = np.array(c[i:i + 4]); o = q.mean(0); n = len(q); G.append((f'{k}_{n}' if n == 1 else f'{k}_c{n}', *o[:3], o[3], o[3], (o[0] * 7.3) % 6.28))
        if not site.p[k]: del site.p[k]
def stand(G, PB, col, name='tree_groups'):
    """Places the rows and groups. Every kind of row is one mesh of light trees, built once."""
    if not G: return 0
    C_ = D.collections.new(name); r = np.random.default_rng(12); kinds = sorted({g[0] for g in G})
    for q in kinds:
        k, _, n = q.rpartition('_'); lib_ = PB.get(k + '_low') or PB.get(k + '_far') or PB[k]; c = hidden('group_' + q); n_ = int(n[-1])
        if n[0] == 'c': a = np.arange(n_) * 2.4 + 1; p = np.c_[np.cos(a) * 5.2, np.sin(a) * 5.2, 0 * a]; s_ = r.uniform(.82, 1.15, n_)
        else: p = np.c_[(np.arange(n_) - (n_ - 1) / 2) * ROW, r.uniform(-.4, .4, n_) * (n_ > 1), np.zeros(n_)]; s_ = r.uniform(.90, 1.08, n_)
        bake('group_' + q, [(lib_, p, s_, r.uniform(0, 6.28, n_))], c, n_); C_.children.link(c)
    num = {q: i for i, q in enumerate(kinds)}; a = np.array([g[1:] for g in G], float); s3 = np.clip(np.c_[a[:, 3], a[:, 4], a[:, 4]], .3, 1.6); line = np.array([g[0][-2] == '_' and g[0][-1] != '1' for g in G]); s3[line, 0] = np.clip(a[line, 3], .7, 1.4)      # a row is stretched to the distance of its trees
    scatter3(name, a[:, :3], C_, s3, a[:, 5], [num[g[0]] for g in G], col); return len(G)
def scatter3(name, pts, variants, sc3, rot, idx, col):
    """Copies with their own size along each axis."""
    o = scatter(name, pts, variants, 1.0, rot, idx, col)
    if getattr(o, 'modifiers', None) is None: o.scl, o.sc3 = np.asarray(sc3)[:, 2], np.asarray(sc3); return o      # dry run
    o.data.attributes.new('sc3', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', np.asarray(sc3, np.float32).ravel()); g = o.modifiers[0].node_group; a = next(q for q in g.nodes if q.bl_idname == 'GeometryNodeInputNamedAttribute' and q.inputs['Name'].default_value == 'scl'); a.data_type = 'FLOAT_VECTOR'; a.inputs['Name'].default_value = 'sc3'
    g.links.new(next(q for q in a.outputs if q.enabled and q.name == 'Attribute'), next(q for q in g.nodes if q.bl_idname == 'GeometryNodeInstanceOnPoints').inputs['Scale']); return o
def plant(site, PL, PB, col, name, G=None):
    """Places the plants of a site by their size in the picture. Trees: whole ones from 28 pixels, lighter ones below, groups under 15. Bushes: copies from 10 pixels, a few leaves each in one mesh under that, nothing below 2.5."""
    G = [] if G is None else G; clumps(site, G); m = Mesh(); nf = 0; r = np.random.default_rng(5)
    for k in list(site.p):
        a = np.array(site.p[k], float); px = seen(a) * a[:, 3] * TALL.get(k, 1.7); tree = TALL.get(k, 0) > 4; pick = lambda *q: next((PL[k + e] for e in q if k + e in PL), PL[k])
        if tree:
            for e, ok, lib_ in (('far', px >= 28, pick('_far')), ('mid', px < 28, pick('_mid', '_far'))): b = a[ok]; len(b) and scatter(f'{name}_{k}_{e}', b[:, :3], lib_, b[:, 3], b[:, 4], col=col, seed=len(b))
            continue
        b = a[px >= 10]; len(b) and scatter(f'{name}_{k}', b[:, :3], pick('_far'), b[:, 3], b[:, 4], col=col, seed=len(b)); b = a[(px >= 2.5) & (px < 10)]; shp = few_leaves(PL, next(k + e for e in ('_low', '_far', '') if k + e in PL or not e), 14)
        if len(b): nf += merge(m, shp, b[:, :3], b[:, 4], b[:, 3], r.uniform(-.17, .17, len(b))) if shp else 0
    if nf: m.make(name + '_small', col)
    n = stand(G, PB, col, name + '_groups'); print('INFO', name, 'single', {k: len(v) for k, v in site.p.items()}, 'groups', n, 'faces of small plants', nf, flush=True); return n
