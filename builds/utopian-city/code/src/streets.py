"""Streets and daily life under the ring: closed rows of houses round planted courtyards, squares, pavements with kerbs, marked roads, traffic that flows, and people.
Only the ground that the camera sees gets this detail (seen). Everything stands on the street plan of L.STREETS, the same one that ground() draws."""
from core import *
import core, mats as M, arch as A, towers as W2, crowd as CR
SW, SR0, SARC = L.STREETS; CY = 450.0; RD, RS = 3.6, 2.7      # half width of a ring road and of a radial street
BY, BX0, BX1 = -20.0, 176.0, 1640.0      # the boulevard under the viaduct: its middle line, where it starts and ends
def block_of(x, y):
    """Number of the ring and of the block in it."""
    x, y = np.asarray(x, float), np.asarray(y, float) - CY; R = np.hypot(x, y); k = np.floor((R - SR0) / SW); n = np.maximum(4, np.floor(((k + .5) * SW + SR0) * 2 * pi / SARC + .5)); return k.astype(int), np.floor(((np.arctan2(y, x) / (2 * pi) + 1 + (k * .618) % 1) % 1) * n).astype(int)
class Block:
    """One city block. u runs along the ring road (against the clock), v outward, both in metres from its middle."""
    def __init__(s, kb, j):
        s.id = (kb, j); s.R = SR0 + (kb + .5) * SW; s.n = int(max(4, floor(s.R * 2 * pi / SARC + .5))); s.a = ((j + .5) / s.n - (kb * .618) % 1 - 1) * 2 * pi; s.type = (kb * .7549 + j * .5698 + 40) % 1; s.c = s.at(0, 0); s.rot = s.a + pi / 2      # rot turns the x axis of a thing along the ring road
    def at(s, u, v): r = s.R + np.asarray(v, float); a = s.a + np.asarray(u, float) / r; return np.stack([r * np.cos(a), CY + r * np.sin(a)], -1)
    def hl(s, v, side): return (s.R + v) * pi / s.n - side
    def outline(s, v0, v1, side, c=4.5, q=5, e=7):
        """Rounded outline against the clock. side: metres kept from the middle of the side streets."""
        o = []
        for i, (sr, sa) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
            t = i * pi / 2 + np.linspace(0, pi / 2, q); v = (v1 - c if sr > 0 else v0 + c) + c * np.cos(t); o.append((sa * (s.hl(v, side) - c) + c * np.sin(t), v))
            if i in (1, 3): u = np.linspace(1, -1, e + 2)[1:-1] * (1 if i == 1 else -1); vv = np.full(e, v0 if i == 1 else v1); o.append((u * (s.hl(vv, side) - c), vv))
        return s.at(np.concatenate([a for a, _ in o]), np.concatenate([b for _, b in o]))
    def lots(s, r, V=28.2, side=6.0, dp=12.6):
        """Plots for houses along all four sides: four corners against the clock with the first edge on the street, and whether the plot is a corner."""
        out = []
        def cut(ln):
            k = max(1, round(ln / r.uniform(16, 23))); f = np.r_[0, np.cumsum([r.uniform(.7, 1.3) for _ in range(k)])]; return f / f[-1]
        f = cut(2 * s.hl(V, side)) * 2 - 1; g = cut(2 * s.hl(-V, side)) * 2 - 1; q = lambda t, v: s.at(t * s.hl(v, side), v)
        for a, b in zip(f, f[1:]): out.append((np.array([q(a, V), q(b, V), q(b, V - dp), q(a, V - dp)]), a == -1 or b == 1))
        for a, b in zip(g, g[1:]): out.append((np.array([q(b, -V), q(a, -V), q(a, dp - V), q(b, dp - V)]), a == -1 or b == 1))
        w = V - dp; h = cut(2 * w) * 2 * w - w; d = lambda v, e, sg: s.at(sg * (s.hl(v, side) - e), v)
        for a, b in zip(h, h[1:]): out.append((np.array([d(b, 0, 1), d(a, 0, 1), d(a, dp, 1), d(b, dp, 1)]), False)); out.append((np.array([d(a, 0, -1), d(b, 0, -1), d(b, dp, -1), d(a, dp, -1)]), False))
        return out
def seen(tall_, low, frames, z=2.0, S=12.0, box=(-1500, 3000, -2600, 2600)):
    """Marks the ground that is in the picture and not behind a building in any of these frames. tall_ and low: (x, y, radius, height). Returns a test for points."""
    X0, X1, Y0, Y1 = box; nx, ny = int((X1 - X0) / S), int((Y1 - Y0) / S); H = np.zeros((ny, nx), np.float32); X, Y = np.meshgrid(X0 + (np.arange(nx) + .5) * S, Y0 + (np.arange(ny) + .5) * S); CAM = np.load(WORK / 'cam.npy'); out = np.zeros((ny, nx), bool)
    for x, y, r, h in list(tall_) + list(low):
        i0, i1, j0, j1 = max(0, int((x - r - X0) / S)), min(nx, int((x + r - X0) / S) + 1), max(0, int((y - r - Y0) / S)), min(ny, int((y + r - Y0) / S) + 1)
        if i0 < i1 and j0 < j1: q = (X[j0:j1, i0:i1] - x)**2 + (Y[j0:j1, i0:i1] - y)**2 < r * r; H[j0:j1, i0:i1] = np.where(q, np.maximum(H[j0:j1, i0:i1], h), H[j0:j1, i0:i1])
    for f in frames:
        x, y, cz, yaw, pit, _, lens, *_r = CAM[f * 4]; a, p = radians(yaw), radians(pit); F = 1.10 * 18 / lens; w = np.array([sin(a) * cos(p), cos(a) * cos(p), sin(p)]); rt = np.array([cos(a), -sin(a), 0]); up = np.cross(rt, w); D_ = np.stack([X - x, Y - y, np.full_like(X, z - cz)], -1); c = D_ @ w; j, i = np.nonzero((c > 4) & (np.abs(D_ @ rt) < c * F) & (np.abs(D_ @ up) < c * F * .5625 + 14) & ~out); ok_ = np.ones(len(j), bool)
        for q in (np.arange(1, 90) / 90) ** 1.7: jj = ((Y[j, i] * (1 - q) + y * q - Y0) / S).astype(int).clip(0, ny - 1); ii = ((X[j, i] * (1 - q) + x * q - X0) / S).astype(int).clip(0, nx - 1); ok_ &= (H[jj, ii] < z + (cz - z) * q) | ((ii == i) & (jj == j))
        out[j[ok_], i[ok_]] = True
    g = out.copy(); g[1:] |= out[:-1]; g[:-1] |= out[1:]; g[:, 1:] |= out[:, :-1]; g[:, :-1] |= out[:, 1:]
    return lambda x, y: g[((np.asarray(y, float) - Y0) / S).astype(int).clip(0, ny - 1), ((np.asarray(x, float) - X0) / S).astype(int).clip(0, nx - 1)]
# ---------------------------------------------------------------- materials
def road(name='Asphalt'):
    """Street surface. u runs along the road, v across it from the middle. Lines, wheel tracks, patches and oil. The thin lines melt into the surface far away, so they do not shimmer."""
    def b(t):
        u, v, _ = t.uv().xyz(); P = t.pos(); n = t.noise(P, .10, 5, .65); f = t.noise(P, 1.6, 4, .7); av = v.abs(); far = t.node('CameraData', out='View Distance').step(350, 1100, 1, .35); pt = t.white(t.vec((u / 17).floor(), (v / 3.6).floor(), 3)); tr = ((av - 1.8).abs() - .75).abs().step(0, .30, 1, 0)
        c = t.vec(.074, .075, .078).scale((n - .5) * .7 + (f - .5) * .35 + 1); c = t.mix((pt > .80) * .5, c, (.050, .051, .054)); c = t.mix(tr * .22, c, (.045, .045, .047)); c = t.mix(av.step(2.6, 3.6) * .30, c, (.15, .145, .13))
        ln = ((av < .09) * ((u / 9).frac() < .45)).max((av - 3.32).abs() < .08); c = t.mix(ln * far * .85, c, (.70, .70, .67)); return t.pbr(c, .80, spec=.35)
    return material(name, b)
def zebra(name='Crossing'):
    """White bars of a crossing. u runs along the bars."""
    return material(name, lambda t: (lambda u, v, w: t.pbr(t.mix((v.frac() < .52) * (t.noise(w, 1.4, 4, .7) * .5 + .62), (.074, .075, .078), (.74, .74, .71)), .7))(*t.uv().scale(1.0).xyz()[:2], t.pos()))
def pavers(name='Pavement', a=(.365, .355, .335), b_=(.275, .268, .252), px=.9, py=.6, warm=(.50, .40, .30)):
    """Pavement: slabs, a darker kerb band, repairs, stains under the trees, trodden lines."""
    def b(t):
        P = t.pos(); x, y, _ = P.xyz(); n = t.noise(P, .05, 5, .65); g = t.noise(P, .55, 5, .7); f = t.noise(P, 3.0, 4, .7); d = t.node('CameraData', out='View Distance').step(160, 520, 1, 0); q = t.white(t.vec((x / (px * 3)).floor(), (y / (py * 3)).floor(), 2)); jx = ((x / px).frac() < .035).max((y / py).frac() < .05) * d; big = ((x * .7071 + y * .7071) / 7.2).frac() < .07
        c = t.mix(n.step(.35, .65), a, b_); c = t.mix(g.step(.56, .80) * .45, c, (.24, .225, .20)); c = t.mix((q > .82) * .35, c, warm); c = t.mix(big * .32, c, (.26, .25, .235)); c = c.scale(((q - .5) * .16 + (f - .5) * .30 + 1) * (jx * -.35 + 1)); return t.pbr(c, .72, spec=.35)
    return material(name, b)
def square_(name='SquareStone'):
    """Paving of the large squares: long bands of light and dark granite and a warm inlay. u and v are metres from the middle of the square."""
    def b(t):
        u, v, _ = t.uv().xyz(); P = t.pos(); g = t.noise(P, .45, 5, .7); f = t.noise(P, 3.2, 4, .7); r = t.vec(u, v, 0).length(); fan = ((r / 5.4).frac() < .16); a = (u._m('ARCTAN2', v) * (24 / pi)).frac() < .07; bd = ((u / 6.0).frac() < .10).max((v / 6.0).frac() < .10); q = t.white(t.vec((u / 1.5).floor(), (v / 1.5).floor(), 4))
        c = t.mix(q, (.42, .395, .355), (.335, .318, .29)); ring = r < 21; c = t.mix(bd * (1 - ring) * .7, c, (.20, .19, .18)); c = t.mix(ring * fan.max(a * (r > 3)) * .75, c, (.34, .20, .125)); c = t.mix(g.step(.54, .80) * .40, c, (.25, .23, .20)); return t.pbr(c.scale((f - .5) * .32 + 1), .55, spec=.4)
    return material(name, b)
def tiles(name='RoofTile'):
    """Clay roof tiles in rows, each a little different, with darker laps and some moss."""
    def b(t):
        u, v, _ = t.uv().xyz(); P = t.pos(); q = t.white(t.vec((u / .9).floor(), (v / .7).floor(), 1)); n = t.noise(P, .30, 5, .7); lot = t.white(t.vec((u / 200).floor(), 3, 5)); c = t.mix(q, (.36, .135, .070), (.50, .215, .115)); c = t.mix(lot * .4, c, (.46, .27, .16)); c = t.mix(n.step(.55, .80) * .5, c, (.17, .13, .085)); lap = (v / .7).frac(); return t.pbr(c.scale(lap * .40 + .72), .8, normal=t.bump(lap, .10, .7), spec=.3)
    return material(name, b)
def roofing(name='FlatRoof'):
    """Flat roofs: pale gravel, white membrane, sand coloured slabs or grey felt from house to house, with seams, puddle stains and dust along the edges. u carries the number of the house."""
    def b(t):
        u, v, _ = t.uv().xyz(); P = t.pos(); r = t.white(t.vec((u / 256).floor() + M._own(t) * 3.1, 2, 9)); n = t.noise(P, .16, 5, .66); f = t.noise(P, 2.6, 4, .72); sm = ((u / 2.4).frac() < .05); x = (r > .30); c = t.mix(x, (.43, .42, .395), (.56, .555, .54)); c = t.mix(r > .50, c, (.41, .35, .28)); c = t.mix(r > .78, c, (.20, .205, .21))
        c = t.mix(sm * .30, c, (.18, .18, .18)); c = t.mix(n.step(.48, .72) * .42, c, (.22, .205, .18)); return t.pbr(c.scale((f - .5) * .34 + 1), .8, spec=.3)
    return material(name, b)
def pool(name='PoolWater', a=(.020, .240, .300), b_=(.060, .440, .470)):
    """Pool water: a bright bed seen through small waves, with sky on top."""
    def b(t):
        P = t.pos(); w = t.time(); n = t.noise(P.vadd(t.vec(w * .5, w * .3, w * .4)), .9, 3, .6); s = t.noise(P.vadd(t.vec(w * -.4, w * .6, 0)), 2.4, 2, .6); c = t.mix(n.step(.35, .70), a, b_); g = t.node('BsdfGlossy', Color=(1, 1, 1), Roughness=.05, Normal=t.bump(s, .05, .5)); fr = t.node('Fresnel', IOR=1.33); return t.mixs((fr * 1.2 + .02).min(1), t.add(t.node('BsdfDiffuse', Color=c), t.emit(c, .14)), g)
    return material(name, b)
def cloths(name, cols, sss=.35):
    """Awnings, parasols and sails. Every one takes a colour from the list, with light shining through and pale stripes on some."""
    def b(t):
        u, v, _ = t.uv().xyz(); r = t.white(t.vec((u / 64).floor(), 7, t.rand() * 37)); n = len(cols); c = t.ramp(r, [(i / n, q) for i, q in enumerate(cols)]); c.k.node.color_ramp.interpolation = 'CONSTANT'; st = ((u / .9).frac() < .5) * (t.white(t.vec((u / 64).floor(), 8, t.rand() * 11)) > .55); c = t.mix(st * .85, c, (.80, .78, .73)); return t.mixs(sss, t.pbr(c, .8, spec=.2), t.node('BsdfTranslucent', Color=c))
    return material(name, b)
CLOTH = ['f1ebdd', 'e7dcc6', 'f1ebdd', 'd9653f', 'f0ede6', '2f8c93', 'e9b04a', 'f1ebdd', 'c9473f', 'e2d3b6']
def folkskin(name='CityFolk'):
    """Clothes, skin and hair of the small figures: u says which part, every figure has its own colours."""
    def b(t):
        u, v, _ = t.uv().xyz(); r = t.rand(); q = [t.white(t.vec(r * 97, i, v.floor() + 3)) for i in range(3)]; rp = lambda x, cols: (lambda c: (setattr(c.k.node.color_ramp, 'interpolation', 'CONSTANT'), c)[1])(t.ramp(x, [(i / len(cols), c) for i, c in enumerate(cols)]))
        top = rp(q[0], ['f2efe8', 'd8d2c4', '2b4a6e', 'c8432f', 'f2efe8', 'e0a63a', '3d7f78', '262a30', 'b98a9a', '7d99b8']); leg = rp(q[1], ['23303f', '3a3a3c', 'cfc4ae', '5b6e84', '1c1e22', 'ece6da']); skin = rp(q[2], ['c99a78', '8a5a3c', 'e0b596', '5a3a28']); c = t.mix(u > .5, skin, top); c = t.mix(u > 1.5, c, leg); c = t.mix(u > 2.5, c, (.03, .022, .018)); return t.pbr(c, .75, spec=.3)
    return material(name, b)
def kit(k):
    """Everything the houses and streets are made of. k: the materials of the towers."""
    k = dict(k); k.update(road=road(), zebra=zebra(), pav=pavers(), sq=square_(), tile=tiles(), roof=roofing(), pool=pool(), cloth=cloths('Cloth', CLOTH), folk=folkskin(), rub=cloths('PlayGround', ['c8583a', '2f7f8c', 'e0a63a', '6f9a4a', '3c6ea0'], 0), white=M.plain('LineWhite', 'e9e7e0', .7), deck=k['wd'],
        town=M.curtain('TownWall', bay=2.9, fh=3.4, punch=(1.55, 2.25), wall=(.70, .68, .64), lit=.42, blinds=.26, lots=64, ivy=.40, walls=((.72, .705, .67), (.70, .64, .52), (.71, .69, .62), (.69, .55, .35), (.62, .36, .26), (.72, .705, .67), (.70, .50, .41), (.70, .66, .58), (.48, .58, .44), (.68, .43, .32), (.70, .685, .64), (.45, .57, .66), (.70, .62, .42), (.74, .73, .70), (.70, .685, .65), (.70, .53, .49), (.39, .54, .53)))); return k
# ---------------------------------------------------------------- small things, placed many times
class Life:
    """Collects small things by kind and places them all at the end: large ones as copies, smaller ones as a few faces each in one mesh."""
    FIXED = ('solar', 'skylight', 'cooler', 'planter', 'bench', 'lounger')      # these stand on roofs and pavements in hundreds, so even the large ones are merged
    def __init__(s, k): s.k = k; s.kinds = {}; s.C = D.collections.new('street_things'); s.p = []; s.size = {}; s.mesh = {}; s.light = CR.light_things(k)
    def kind(s, name, m): c = hidden(name); v = np.concatenate(m.v); e = np.ptp(v, axis=0); s.mesh[name] = m; m.make(name, c); s.take(name, c, max(e[2], .55 * max(e[0], e[1])))
    def take(s, name, c, size, light=None):
        s.C.children.link(c); s.kinds[name] = c.name; s.size[name] = size
        if light: s.light[name] = light
    def add(s, name, x, y, z=0, rot=0, sc=1.0): s.p.append((x, y, z, rot, sc, name))
    def flush(s, col, name='street_life'):
        p = np.array([q[:5] for q in s.p]); kd = np.array([q[5] for q in s.p]); px = CR.seen(p) * p[:, 4] * np.array([s.size[q] for q in kd]); one = np.zeros(len(p), bool); m = Mesh(); nf = ns = 0; r = np.random.default_rng(6)
        for q in sorted(s.kinds):
            i = kd == q; b = q.rstrip('0123456789'); fx, fo = b in s.FIXED, b.startswith('folk'); L_ = s.light.get(q) or (s.light['folk_sit' if b == 'folk_sit' else 'folk'] if fo else None); lo, hi = (3.0, 9.0) if fo else (3.0, 10.0) if L_ else (5.0, 5.0); big, few = i & (px >= hi), i & (px >= lo) & (px < hi); ns += few.sum()
            if fx: nf += CR.merge(m, CR.shape(s.mesh[q]), p[big, :3], p[big, 3], p[big, 4])
            else: one |= big
            if L_ and few.any(): n = int(few.sum()); nf += CR.merge(m, CR.shape(L_), p[few, :3], p[few, 3], p[few, 4], 0 if fo else 64.0 * r.integers(0, 160, n), r.integers(0, 200, n) if fo else 0)      # for people u says which part of the body it is, so only v may move
        m.make('street_small', col); nr = {c: i for i, c in enumerate(sorted(s.kinds.values()))}; p, kd = p[one], kd[one]; scatter(name, p[:, :3], s.C, p[:, 4], p[:, 3], np.array([nr[s.kinds[q]] for q in kd]), col); print('INFO street things', len(p), 'copies', ns, 'merged with', nf, 'faces', flush=True); return len(p)      # Blender numbers the kinds by name
def figure(k, r, stride=0.0, sit=False):
    """A person of about 60 faces, 1.7 m tall."""
    m = Mesh(); F = k['folk']; h = r.uniform(.94, 1.06); part = lambda u: np.array([[u, 0]]); dress = r.random() < .22
    def tube(p, rr, u, n=5): a = Mesh(); a.tube(np.array(p, float) * h, rr, F, n); m.raw(np.concatenate(a.v), np.concatenate([q.reshape(-1, 4) for q, c in zip(a.loops, a.tot) if c[0] == 4]), F, np.broadcast_to(part(u)[None], (sum(len(c) for c in a.tot if c[0] == 4), 4, 2)))
    hip = .46 if sit else .90
    for sg in (-1, 1):
        s_ = sg * stride
        if sit: tube([(sg * .09, 0, hip), (sg * .11, .42, hip + .02), (sg * .11, .44, .04)], [.085, .07, .05], 2)
        else: tube([(sg * .09, 0, hip), (sg * .10, s_ * .5 + .02, .48), (sg * .10, s_, .03)], [.09, .065, .05], 2)
        tube([(sg * .20, 0, hip + .52), (sg * .25, -s_ * .4, hip + .26), (sg * .24, -s_ * .8 + .08, hip + .02)], [.055, .045, .035], 1 if r.random() < .5 else 0, 4)
    if dress and not sit: tube([(0, 0, .42), (0, 0, .95)], [.24, .15], 1, 7)
    tube([(0, 0, hip - .06), (0, .01, hip + .28), (0, 0, hip + .54), (0, 0, hip + .62)], [.15, .15, .19, .07], 1, 7); tube([(0, 0, hip + .58), (0, .01, hip + .70), (0, .01, hip + .80), (0, .01, hip + .86)], [.05, .09, .095, .03], 0, 6); tube([(0, -.02, hip + .72), (0, -.02, hip + .82), (0, -.01, hip + .885)], [.098, .108, .04], 3, 6); return m
def things(k):
    """The kinds: people, parasols with tables, stalls, benches, planters, bikes, loungers, cooling units, skylights and more."""
    LF = Life(k); r = random.Random(8); al, wh, wd, gy = k['al'], k['wh'], k['wd'], k['gy']
    for i in range(8): LF.kind(f'folk_walk{i}', figure(k, r, r.uniform(.14, .26)))
    for i in range(5): LF.kind(f'folk_stand{i}', figure(k, r, r.uniform(0, .05)))
    for i in range(3): LF.kind(f'folk_sit{i}', figure(k, r, 0, True))
    for i, (w, h) in enumerate(((1.75, 2.55), (2.1, 2.8), (1.6, 2.4))):      # parasol, table, chairs
        m = Mesh(); a = A.ring_xy(w, 8, sq=2.0 if i != 1 else 5.0); q = np.r_[a, a[:1]]; m.raw(np.r_[np.c_[q, np.full(9, h)], [(0, 0, h + .62)] * 9], [(j, j + 1, j + 10, j + 9) for j in range(8)], k['cloth'], np.array([[(j * .45, 0), (j * .45 + .45, 0), (j * .45 + .45, 1), (j * .45, 1)] for j in range(8)]), False); m.tube([(0, 0, 0), (0, 0, h + .55)], .035, al, 4); m.revolve([(.02, .74), (.48, .74), (.48, .70), (.02, .70)], wh, n=8)
        for j in range(4): e = j * pi / 2 + .5; m.box((cos(e) * .82, sin(e) * .82, .44), (.44, .44, .06), wd, (0, 0, e)); m.box((cos(e) * 1.02, sin(e) * 1.02, .68), (.05, .42, .44), wd, (0, 0, e))
        LF.kind(f'parasol{i}', m)
    for i in range(2):      # market stall with an awning
        m = Mesh(); m.box((0, 0, .5), (3.2, 1.3, .9), wd); m.raw([(-1.8, -1.3, 2.25), (1.8, -1.3, 2.25), (1.8, .9, 2.95), (-1.8, .9, 2.95)], [(0, 1, 2, 3)], k['cloth'], np.array([[(i * 64, 0), (i * 64 + 3.6, 0), (i * 64 + 3.6, 2), (i * 64, 2)]]), False); m.raw([(-1.8, -1.3, 2.25), (1.8, -1.3, 2.25), (1.8, -1.3, 1.95), (-1.8, -1.3, 1.95)], [(0, 1, 2, 3)], k['cloth'], np.array([[(i * 64, 0), (i * 64 + 3.6, 0), (i * 64 + 3.6, 1), (i * 64, 1)]]), False)
        for x in (-1.7, 1.7):
            for y, h in ((-1.2, 2.25), (.85, 2.9)): m.tube([(x, y, 0), (x, y, h)], .04, al, 4)
        for j in range(6): m.box((-1.3 + j * .52, -.1, 1.03), (.42, .8, .16), k[('rub', 'cloth', 'lawn')[j % 3]]);
        LF.kind(f'stall{i}', m)
    m = Mesh(); m.box((0, 0, .42), (2.2, .5, .08), wd); m.box((0, .24, .72), (2.2, .06, .38), wd); [m.box((x, 0, .2), (.10, .44, .40), gy) for x in (-.85, .85)]; LF.kind('bench', m)
    m = Mesh(); m.box((0, 0, .27), (2.6, 1.3, .54), wh); m.box((0, 0, .56), (2.4, 1.1, .06), k['lawn']); LF.kind('planter', m)
    m = Mesh(); m.box((0, 0, .33), (.62, 1.45, .10), wh); m.box((0, .72, .56), (.62, .50, .08), wh, (radians(48), 0, 0)); LF.kind('lounger', m)
    m = Mesh()
    for j in range(5):
        for y in (-.5, .5): m.tube(np.c_[A.ring_xy(.33, 8)[:, 0] * 0 + j * .62, A.ring_xy(.33, 8)[:, 0] + y, A.ring_xy(.33, 8)[:, 1] + .34], .03, k['dk'], 3, closed=True)
        m.tube([(j * .62, -.5, .36), (j * .62, -.12, .86), (j * .62, .48, .86)], .035, k[('cloth', 'al', 'rub')[j % 3]], 3)
    LF.kind('bikes', m)
    for i, s_ in enumerate(((2.6, 1.5, 1.5), (1.4, 1.4, 1.9), (3.6, 1.2, 1.1))):      # cooling units with a fan opening
        m = Mesh(); m.box((0, 0, s_[2] / 2 + .2), s_, k[('al', 'gy', 'lou')[i]]); [m.revolve([(.02, 0), (.42, 0), (.46, .10)], k['dk'], (x, 0, s_[2] + .21), 8) for x in np.arange(-s_[0] / 2 + .65, s_[0] / 2 - .3, 1.1)]; LF.kind(f'cooler{i}', m)
    m = Mesh(); [m.box((x, 0, .42), (1.5, 2.1, .5), wh) or m.box((x, 0, .70), (1.34, 1.94, .10), k['cg2']) for x in (-1.9, 0, 1.9)]; LF.kind('skylight', m)
    m = Mesh(); [m.raw([(x - .52, -.95, .35), (x + .52, -.95, .35), (x + .52, .95, 1.05), (x - .52, .95, 1.05)], [(0, 1, 2, 3)], k['pv'], None, False) for x in np.arange(-2.2, 2.3, 1.1)]; [m.box((x, .6, .4), (.05, .05, .8), k['al']) for x in (-2.2, 0, 2.2)]; LF.kind('solar', m)
    for i, n_ in enumerate((9, 14)):      # sails of cloth between masts
        m = Mesh(); u = np.linspace(-1, 1, 9); U, V_ = np.meshgrid(u, u, indexing='ij'); s_ = n_ / 2; z = 5.2 + U * V_ * 1.5 - (1 - U**2) * .5 - (1 - V_**2) * .5; m.grid(np.stack([U * s_ * (1 - .14 * (1 - V_**2) * abs(U)), V_ * s_ * (1 - .14 * (1 - U**2) * abs(V_)), z], -1), k['sail']); [m.tube([(a * s_ * 1.10, b * s_ * 1.10, 0), (a * s_ * 1.01, b * s_ * 1.01, 5.3 + a * b * 1.5 + .3)], (.11, .07), wh, 6) for a in (-1, 1) for b in (-1, 1)]; LF.kind(f'sail{i}', m)
    m = Mesh(); q = A.ring_xy(3.2, 20); m.revolve([(3.5, 0), (3.5, .5), (3.15, .5), (3.15, .28)], k['st'], n=20); m.ngon(np.c_[q, np.full(20, .36)], k['pool']); m.revolve([(.5, .3), (.35, .9), (1.2, 1.35), (1.25, 1.42), (.02, 1.36)], k['st'], n=14); LF.kind('fountain', m)
    m = Mesh(); O = A.ring_xy(3.6, 18); W2.skin(m, np.array([O, O]), [0, 3.1], k['clear'], 3.0, 3.9); m.revolve([(.02, 3.7), (4.6, 3.35), (4.7, 3.2), (4.6, 3.05), (.02, 3.05)], wd, n=18); LF.kind('kiosk', m)
    m = Mesh(); m.tube([(0, 0, 0), (0, 0, 2.6)], .05, al, 5); m.raw([(.05, 0, 2.6), (.05, 0, 1.9), (.95, 0, 1.9), (.95, 0, 2.6)], [(0, 1, 2, 3)], k['cloth']); LF.kind('flag', m)
    m = Mesh()      # a climbing frame, slide and swing
    for x, y in ((-2, -1), (-2, 1), (0, -1), (0, 1)): m.tube([(x, y, 0), (x, y, 3.2)], .07, k['rub'], 5)
    m.box((-1, 0, 1.7), (2.1, 2.1, .12), wd); m.raw([(-2.2, -1.2, 3.1), (.2, -1.2, 3.1), (-1, 0, 4.1), (-1, 0, 4.1)], [(0, 1, 2, 3)], k['cloth'], None, False); m.raw([(.2, 1.2, 3.1), (-2.2, 1.2, 3.1), (-1, 0, 4.1), (-1, 0, 4.1)], [(0, 1, 2, 3)], k['cloth'], None, False); m.raw([(0, -.45, 1.72), (0, .45, 1.72), (3.0, .45, .15), (3.0, -.45, .15)], [(3, 2, 1, 0)], k['rub'], None, False); [m.tube([(3.4, y, 0), (4.2, y, 2.6), (5.0, y, 0)], .06, k['rub'], 5) for y in (-1.8, 1.8)]; m.tube([(4.2, -1.8, 2.6), (4.2, 1.8, 2.6)], .06, k['rub'], 5); LF.kind('play', m); return LF
def cars(k):
    """Electric pods, vans and taxis. The nose points along y."""
    VC, VF, VL = D.collections.new('pods'), D.collections.new('pods_far'), []; gl = M.plain('PodGlass', '10161c', .08, 1.0); ty = M.plain('Tyre', '101010', .8); lp = M.plain('PodLamp', 'f4f1e8', .3); rl = M.plain('PodTail', 'a01c14', .3)
    for i, (col_, ln, wd, hg, bx) in enumerate((('e9e6df', 4.4, 1.84, 1.60, 0), ('cfd3d6', 4.5, 1.86, 1.52, 0), ('2c3036', 4.6, 1.88, 1.48, 0), ('e9e6df', 5.6, 2.02, 2.25, 1), ('c8472f', 4.3, 1.82, 1.58, 0), ('e8b23c', 4.5, 1.86, 1.62, 0), ('3f7f8a', 4.4, 1.84, 1.56, 0), ('b9c0c4', 4.4, 1.84, 1.60, 0))):
        c = hidden(f'pod{i}'); m = Mesh(); body = M.plain(f'PodPaint{i}', col_, .22, .8); Y = np.array([-.5, -.485, -.40, -.18, .10, .30, .44, .495, .5]) * ln; T_ = np.array([.62, .80, .98 * hg, hg, hg * .985, (.90 if bx else .66) * hg, (.72 if bx else .55) * hg, .56, .46]); Wd = np.array([.78, .90, .97, 1, 1, .98, .93, .84, .74]) * wd / 2; tp = np.array([.80, .84, .78, .76, .76, .80, .86, .88, .86]); lo = .24
        P = np.stack([np.stack([-Wd * .92, Y, 0 * Y + lo], 1), np.stack([-Wd, Y, 0 * Y + .50], 1), np.stack([-Wd * .97, Y, np.minimum(T_, .88)], 1), np.stack([-Wd * tp, Y, T_], 1), np.stack([Wd * tp, Y, T_], 1), np.stack([Wd * .97, Y, np.minimum(T_, .88)], 1), np.stack([Wd, Y, 0 * Y + .50], 1), np.stack([Wd * .92, Y, 0 * Y + lo], 1)], 1); m.grid(P, body, smooth=True, flip=True); m.ngon(P[0], body); m.ngon(P[-1][::-1], body)
        for sg in (-1, 1):      # side windows, front and rear window
            w = [(sg * (Wd[j] * .97 + .012), Y[j], .92) for j in (2, 5)]; q = [(sg * (np.interp(y, Y, Wd * tp) + .02), y, np.interp(y, Y, T_) - .09) for y in (Y[2] + .15, Y[4] + .1)]; m.raw([w[0], w[1], q[1], q[0]] if sg > 0 else [w[1], w[0], q[0], q[1]], [(0, 1, 2, 3)], gl, None, False)
        for a, b_ in ((5, 4), (1, 2)): x0, x1 = Wd[a] * tp[a] * .96, Wd[b_] * tp[b_] * .94; z0, z1 = max(T_[a], .86) + .015, T_[b_] - .03 + .012; m.raw([(-x0, Y[a], z0), (x0, Y[a], z0), (x1, Y[b_], z1), (-x1, Y[b_], z1)], [(0, 1, 2, 3) if a == 1 else (3, 2, 1, 0)], gl, None, False)
        [m.revolve([(.02, -.12), (.33, -.12), (.33, .12), (.02, .12)], ty, (sx * (wd / 2 - .10), sy * ln * .31, .33), 10, (0, pi / 2, 0)) for sx in (-1, 1) for sy in (-1, 1)]; [m.box((sx * wd * .33, Y[-1] - .06, .62), (.40, .10, .12), lp) for sx in (-1, 1)]; [m.box((sx * wd * .36, Y[0] + .06, .74), (.34, .10, .12), rl) for sx in (-1, 1)]; m.make('pod', c); VC.children.link(c); c = hidden(f'podfar{i}'); m = CR.light_pod(ln, wd, hg, bx, body, gl); VL.append(m); m.make('podfar', c); VF.children.link(c)
    TC = D.collections.new('trams'); c = hidden('tram'); m = Mesh(); wh = M.plain('TramWhite', 'efece4', .25, .6); ac = M.plain('TramStripe', '1f8f94', .3, .5)      # a low tram of five joined cars, 33 m
    for j in range(5):
        y0 = -16.4 + j * 6.6; m.box((0, y0 + 3.2, .85), (2.6, 6.3, 1.0), wh, bevel=.12); m.box((0, y0 + 3.2, 2.05), (2.5, 6.2, 1.5), gl); m.box((0, y0 + 3.2, 3.0), (2.6, 6.3, .45), wh, bevel=.12); m.box((0, y0 + 3.2, .45), (2.62, 6.3, .16), ac); m.box((0, y0 + 3.0, 3.42), (1.7, 3.6, .42), k['gy']); [m.box((sx * 1.27, y0 + yy, 1.95), (.06, .12, 1.7), wh) for sx in (-1, 1) for yy in (.4, 2.1, 4.3, 6.0)]
        if j < 4: m.box((0, y0 + 6.5, 1.8), (2.2, .5, 2.4), k['dk'])
    m.make('tram', c); TC.children.link(c); return VC, TC, VF, VL
# ---------------------------------------------------------------- movement
def stream(name, lanes, variants, col, z=.05, real=False):
    """Traffic that never stops: every point drives along its lane and comes back at the start. lanes: dicts with either R, a0 (arc round the lake) or x, y, h (straight, heading), and ln, v, s0 (list of places), idx.
    Things shrink to nothing at both ends of a lane, so nobody sees them appear. The movement is worked out from the scene time, without keyframes. real: one mesh in place of copies, for distant traffic."""
    if not lanes: return None
    at_ = {n: [] for n in ('org', 'arc', 'run', 'idx')}
    for q in lanes:
        for s0, i in zip(q['s0'], q['idx']): at_['org'].append((q.get('x', 0), q.get('y', CY), q.get('z', z))); at_['arc'].append((q.get('R', 1.0), q.get('a0', q.get('h', 0)), 1.0 if 'R' in q else 0.0)); at_['run'].append((q['ln'], q['v'], s0)); at_['idx'].append(i)
    n = len(at_['idx']); me = D.meshes.new(name); me.vertices.add(n); me.vertices.foreach_set('co', np.array(at_['org'], np.float32).ravel())
    for a in ('org', 'arc', 'run'): me.attributes.new(a, 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', np.array(at_[a], np.float32).ravel())
    me.attributes.new('idx', 'INT', 'POINT').data.foreach_set('value', np.array(at_['idx'], np.int32)); o = put(name, me, col); g = D.node_groups.new('Stream ' + name, 'GeometryNodeTree'); g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry'); N, K = g.nodes, g.links; t = T(g)
    def attr(nm, ty): a = N.new('GeometryNodeInputNamedAttribute'); a.data_type = ty; a.inputs['Name'].default_value = nm; return S(g, next(s for s in a.outputs if s.enabled and s.name == 'Attribute'))
    R, a0, arc = attr('arc', 'FLOAT_VECTOR').xyz(); ln, v, s0 = attr('run', 'FLOAT_VECTOR').xyz(); tm = S(g, next(s for s in N.new('GeometryNodeInputSceneTime').outputs if s.name == 'Seconds')); s_ = ((s0 + v * tm) / ln)._m('FLOORED_MODULO', 1.0) * ln; an = a0 + s_ / R; co = lambda x: x._m('COSINE')
    line = t.vec(co(a0) * s_, a0.sin() * s_, 0); ring = t.vec(co(an) * R, an.sin() * R, 0); mix = N.new('ShaderNodeMix'); mix.data_type = 'VECTOR'; link(g, arc, mix.inputs[0]); link(g, line, mix.inputs[4]); link(g, ring, mix.inputs[5]); pos = attr('org', 'FLOAT_VECTOR').vadd(S(g, mix.outputs[1]))
    head = t.vec(0, 0, (a0 - pi / 2) * (1 - arc) + an * arc + (v < 0) * pi); big = s_.min(ln - s_).step(.5, 4.0); gi, go = N.new('NodeGroupInput'), N.new('NodeGroupOutput'); sp = N.new('GeometryNodeSetPosition'); ip = N.new('GeometryNodeInstanceOnPoints'); ci = N.new('GeometryNodeCollectionInfo'); ci.inputs['Collection'].default_value = variants; ci.inputs['Separate Children'].default_value = True; ci.inputs['Reset Children'].default_value = True; ip.inputs['Pick Instance'].default_value = True
    K.new(gi.outputs[0], sp.inputs['Geometry']); link(g, pos, sp.inputs['Position']); K.new(sp.outputs[0], ip.inputs['Points']); K.new(ci.outputs[0], ip.inputs['Instance']); link(g, attr('idx', 'INT'), ip.inputs['Instance Index']); link(g, head, ip.inputs['Rotation']); link(g, big, ip.inputs['Scale']); rz = N.new('GeometryNodeRealizeInstances') if real else None; rz and K.new(ip.outputs[0], rz.inputs[0]); K.new((rz or ip).outputs[0], go.inputs[0]); o.modifiers.new('Stream', 'NODES').node_group = g; return o
# ---------------------------------------------------------------- houses
class Plot:
    """Four corners against the clock with the first edge on the street. x runs along the street, y toward the courtyard."""
    def __init__(s, O): s.O = np.asarray(O, float); e = s.O[1] - s.O[0]; s.w = hypot(*e); s.e = e / s.w; s.n = np.array([-s.e[1], s.e[0]]); s.d = min((s.O[2] - s.O[1]) @ s.n, (s.O[3] - s.O[0]) @ s.n); s.rot = atan2(s.e[1], s.e[0])
    def p(s, x, y): return s.O[0] + s.e * x + s.n * y
    def box(s, m, x, y, z, size, mat, tilt=0): m.box((*s.p(x, y), z), size, mat, (tilt, 0, s.rot))
FH, G0, BAY = 3.4, 4.5, 2.9
def wall(m, a, b, z0, z1, lot, side, mat):
    """One wall with whole windows. The number of the house travels in u, so every house has its own colour and rooms."""
    ln = hypot(*(b - a)); u0 = (lot * 64 + side * 16) * BAY; u1 = u0 + max(1, round(ln / BAY)) * BAY; m.raw([(*a, z0), (*b, z0), (*b, z1), (*a, z1)], [(0, 1, 2, 3)], mat, np.array([[(u0, 0), (u1, 0), (u1, z1 - z0), (u0, z1 - z0)]]), False)
def flat(m, O, z, mat, lot=0):
    """Level surface whose UV carries the number of the house."""
    O = np.asarray(O, float); q = O - O.mean(0); m.raw(np.c_[O, np.full(len(O), z)], np.arange(len(O))[None], mat, np.array([np.c_[q[:, 0] + 128 + lot * 256, q[:, 1] + 64]]), False)
def house(m, k, S1, LF, O, nf, r, lot, corner=False, fine=2):
    """A town house: shop floor with awnings, windows cut into the wall, balconies, sometimes a set back top floor, and a roof that people use.
    fine: 2 with everything, 1 with simple balconies, 0 far away, only walls and what stands on the roof."""
    q = Plot(O); O = q.O; w, d = q.w, q.d; z1 = G0 + (nf - 1) * FH; kind = r.choices(('garden', 'solar', 'tech', 'terrace', 'tile', 'pool'), (8, 1.6, .7, 2.8, 1.3, .6 if fine else 0))[0]; pent = kind != 'tile' and nf > 3 and w > 13 and r.random() < .5; wh = k['wh']
    for i in range(4): a, b = O[i], O[(i + 1) % 4]; wall(m, a, b, G0, z1, lot, i, k['town']); shop = i == 0 or (corner and i in (1, 3)); (m.raw([(*a, 0), (*b, 0), (*b, G0), (*a, G0)], [(0, 1, 2, 3)], k['clear'], np.array([[(0, 0), (round(hypot(*(b - a)) / 3) * 3, 0), (round(hypot(*(b - a)) / 3) * 3, 3.9), (0, 3.9)]]), False) if shop else wall(m, a, b, G0 - FH * 1.32, G0, lot, i, k['town']))
    if fine: W2.ledge(m, O, G0 + .18, .30, .34, wh)
    def cap(P, z, h=.95): a, b, c = W2.grow(P, .16), W2.grow(P, -.30), P; m.grid(np.stack([W2.at(c, z - .30), W2.at(a, z - .16), W2.at(a, z + h), W2.at(b, z + h), W2.at(b, z)][0 if fine else 1:], 1), wh, cu=True, smooth=False)
    top, zt = O, z1
    if pent:      # a set back top floor behind a terrace
        cap(O, z1); flat(m, W2.grow(O, -.3), z1 + .10, k['deck'] if r.random() < .5 else k['roof'], lot); f0, f1 = r.choice(((2.6, 1.2), (2.6, 1.2), (3.4, 2.4))); top = np.array([q.p(.02, f0), q.p(w - .02, f0), q.p(w - .02, d - f1), q.p(.02, d - f1)]); zt = z1 + FH
        for i in range(4): wall(m, top[i], top[(i + 1) % 4], z1, zt, lot, i, k['town'] if r.random() < .5 else k['clear'])
        for i in range(int(w / 3.4)): x = 1.4 + i * 3.4 + r.uniform(-.5, .5); y = r.random(); S1.add(r.choice(('bush', 'bush', 'bush_white', 'bush_coral', 'tree_olive')), (*q.p(x, .75), z1 + .1), r.uniform(.5, .85)) if y < (.62 if fine else .25) else LF.add(f'parasol{r.randrange(3)}', *q.p(x, 1.4), z1 + .1, r.random() * 6, .85) if y < .86 and fine else None
    if kind == 'tile':      # hipped roof of clay tiles
        E = W2.grow(O, .55); g = Plot(E); h = g.d * .5 * tan(radians(25)); i0 = min(g.d * .5, g.w * .34); a, b = np.r_[g.p(i0, g.d / 2), zt + h], np.r_[g.p(g.w - i0, g.d / 2), zt + h]; c = [np.r_[p, zt - .12] for p in E]; u = lot * 200.0; sl = hypot(g.d / 2, h)
        if fine: W2.ledge(m, O, zt, .55, .16, wh)
        m.raw([c[0], c[1], b, a], [(0, 1, 2, 3)], k['tile'], np.array([[(u, 0), (u + g.w, 0), (u + g.w - i0, sl), (u + i0, sl)]]), False); m.raw([c[2], c[3], a, b], [(0, 1, 2, 3)], k['tile'], np.array([[(u + 60, 0), (u + 60 + g.w, 0), (u + 60 + g.w - i0, sl), (u + 60 + i0, sl)]]), False)
        for p0, p1, p2, o in ((c[1], c[2], b, 100), (c[3], c[0], a, 130)): m.raw([p0, p1, p2], [(0, 1, 2)], k['tile'], np.array([[(u + o, 0), (u + o + g.d, 0), (u + o + g.d / 2, sl)]]), False)
        for i in range(r.randint(1, 3)): x = g.w * r.uniform(.25, .75); g.box(m, x, g.d * .5 + r.choice((-1, 1)) * g.d * .16, zt + h * .82, (.9, .7, 1.5), wh)
        if r.random() < .6: g.box(m, (g.w) * .5, g.d * .26, zt + h * .52 + .10, (g.w - 2 * i0 - 1.2, 1.7, .10), k['pv'], radians(25)) if g.w - 2 * i0 > 3 else None
    else:
        T_ = Plot(top); cap(top, zt); I = W2.grow(top, -.3); green = kind == 'garden'; flat(m, I, zt + .10, k['lawn'] if green else k['deck'] if kind in ('terrace', 'pool') and r.random() < .45 else k['roof'], lot); x0 = T_.w * r.uniform(.12, .85); hx = min(max(x0, 2.2), T_.w - 2.2); hut(m, T_, hx, T_.d * .56, zt, 3.3, 2.7, 2.9, wh); free_ = lambda x: abs(x - hx) > 2.6
        if kind == 'solar':
            for x in np.arange(3.2, T_.w - 2.4, 5.2):
                for y in np.arange(1.9, T_.d - 1.2, 2.6): LF.add('solar', *T_.p(x, y), zt + .1, T_.rot, 1) if free_(x) or y > T_.d * .8 else None
        elif kind == 'tech':
            for i in range(int(w / 4) + 1): x = r.uniform(1.8, T_.w - 1.8); LF.add(r.choice(('cooler0', 'cooler1', 'cooler2', 'skylight')), *T_.p(x, T_.d * r.uniform(.2, .8)), zt + .1, T_.rot + r.choice((0, pi / 2))) if free_(x) else None
            if fine: T_.box(m, T_.w * .5, T_.d * .24, zt + .55, (T_.w * .62, .55, .45), k['al'])
        elif kind == 'garden':
            for i in range(int(T_.w * T_.d / (15 if fine else 34))): x, y = r.uniform(.9, T_.w - .9), r.uniform(.9, T_.d - .9); S1.add(r.choices(('bush', 'tree_olive', 'tree_green', 'bush_coral', 'bush_magenta', 'bush_white'), (6, 1.5, .8, .5, .5, .5) if fine else (2, 2, 1.4, .3, .3, .3))[0], (*T_.p(x, y), zt + .1), r.uniform(.40, .85)) if free_(x) else None
            if fine: x = T_.w * (.70 if hx < T_.w / 2 else .28); T_.box(m, x, T_.d * .5, zt + .18, (min(6, T_.w * .36), T_.d * .52, .14), k['deck']); LF.add(f'parasol{r.randrange(3)}', *T_.p(x, T_.d * .5), zt + .25, r.random() * 6); LF.add(f'folk_stand{r.randrange(5)}', *T_.p(x + 1.8, T_.d * .4), zt + .25, r.random() * 6)
        elif fine:
            if kind == 'pool': x = T_.w * (.68 if hx < T_.w / 2 else .30); pw = min(9.0, T_.w * .46); T_.box(m, x, T_.d * .42, zt + .30, (pw + 1.0, 4.4, .5), wh); T_.box(m, x, T_.d * .42, zt + .54, (pw, 3.4, .06), k['pool']); [LF.add('lounger', *T_.p(x - pw / 2 + .8 + i * 1.5, T_.d * .80), zt + .12, T_.rot + pi, 1) for i in range(int(pw / 1.5))]
            else: x = T_.w * (.70 if hx < T_.w / 2 else .30); [T_.box(m, x - 2.6 + i * 1.04, T_.d * .5, zt + 2.7, (.12, T_.d * .56, .20), k['tw']) for i in range(6)]; [T_.box(m, x, T_.d * .5 + b * T_.d * .25, zt + 1.35, (5.3, .12, 2.6) if b > 0 else (.14, .14, 2.6), k['al' if b < 0 else 'deck']) for b in (-1, 1)]
            for i in range(int(T_.w / 3)): x = r.uniform(1.2, T_.w - 1.2); y = r.choice((.09, .91)) * T_.d; S1.add(r.choice(('bush', 'bush', 'bush_white', 'bush_magenta', 'cypress')), (*T_.p(x, y), zt + .1), r.uniform(.45, .8)) if free_(x) else None
            for i in range(int(T_.w / 6)): x = r.uniform(1.8, T_.w - 1.8); LF.add(r.choice(('parasol0', 'parasol1', 'folk_stand1', 'folk_stand3', 'folk_sit0')), *T_.p(x, T_.d * r.uniform(.25, .75)), zt + .1, r.random() * 6) if free_(x) and kind != 'pool' else None
    if fine:
        up = np.array([0, 0, 1.0]); vis = [s_ for s_ in (0, 2)]
        for side, p in ((0, .66), (2, .60)):      # balconies in columns, on the street and on the courtyard: floor plate with a front edge, then the railing
            if r.random() > p: continue
            E = Plot(np.roll(O, -side, 0)); n = max(1, int(E.w / r.uniform(5.2, 7.5))); bw = min(r.choice((2.7, 3.2, 4.4)), E.w / n - .8); solid = r.random() < .45 or fine < 2; gm = k[r.choice(('wh', 'wh', 'dk'))] if solid else k[r.choice(('cg', 'cg', 'cg', 'dk'))]; full = r.random() < (.30 if fine > 1 else .45); dp = r.choice((1.2, 1.5, 1.7))
            if bw < 1.8: continue
            for f in range(1, nf):
                z = G0 + (f - 1) * FH + .12
                for i in range(1 if full else n):
                    x, b_ = (E.w / 2, E.w - .8) if full else ((i + .5) * E.w / n, bw); a, b, c, e = [np.r_[E.p(x + sx * b_ / 2, -y), z] for sx, y in ((-1, 0), (-1, dp), (1, dp), (1, 0))]
                    if solid: m.raw([a, b, c, e, a + up, b + up, c + up, e + up], [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 2, 1, 0)] if fine > 1 else [(1, 2, 6, 5), (3, 2, 1, 0)], gm, None, False)
                    else: t_ = up * .22; m.raw([a, b, c, e, a - t_, b - t_, c - t_, e - t_], [(0, 3, 2, 1), (4, 5, 6, 7), (5, 1, 2, 6)], wh, None, False); m.raw([a, b, c, e, a + up, b + up, c + up, e + up], [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6)], gm, None, False)
                    if fine > 1 and r.random() < .40: S1.add(r.choice(('bush', 'bush', 'bush', 'bush_white', 'bush_magenta', 'bush_coral')), (*E.p(x + r.uniform(-.35, .35) * b_, -dp * .72), z + .1), r.uniform(.35, .65))
        for side in ((0, 1, 3) if corner else (0,)):      # awnings over the shops
            E = Plot(np.roll(O, -side, 0)); n = max(1, int(E.w / 4.6)); al_ = r.random() < .55; id_ = r.randrange(40)
            for i in range(n):
                if r.random() < (.18 if al_ else .72): continue
                x = (i + .5) * E.w / n; h = E.w / n * .43; a, b = np.r_[E.p(x - h, 0), 3.55], np.r_[E.p(x + h, 0), 3.55]; c, e = np.r_[E.p(x + h, -1.7), 2.85], np.r_[E.p(x - h, -1.7), 2.85]; dn = np.array([0, 0, -.28]); u = id_ * 64 + 10; m.raw([a, b, c, e, c + dn, e + dn], [(3, 2, 1, 0), (5, 4, 2, 3)], k['cloth'], np.array([[(u, 0), (u + 2 * h, 0), (u + 2 * h, 2), (u, 2)]] * 2), False)
def hut(m, T_, x, y, z, w, d, h, mat):
    """Lift and stair house on a roof: four walls and a lid that stands over."""
    a = [np.r_[T_.p(x + sx * w / 2, y + sy * d / 2), z] for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; b = [np.r_[T_.p(x + sx * (w / 2 + .2), y + sy * (d / 2 + .2)), z + h] for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; up = np.array([0, 0, 1.0]); m.raw(a + [p + up * h for p in a] + b + [p + up * .16 for p in b], [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (8, 9, 13, 12), (9, 10, 14, 13), (10, 11, 15, 14), (11, 8, 12, 15), (12, 13, 14, 15)], mat, None, False)
def split(m, names):
    """Take the faces with these materials out into a second mesh. Meshes that need no picture coordinates cost half the memory on the card."""
    a, b = Mesh(), Mesh(); o = 0
    for v, lo, tot, uv, mi, sm in zip(m.v, m.loops, m.tot, m.uv, m.mi, m.sm):
        q = a if m.mats[mi[0]] in names else b; q.v.append(v); q.loops.append(lo - o + q.nv); q.nv += len(v); o += len(v); q.tot.append(tot); q.uv.append(uv if q is a else uv * 0); q.mi.append(np.full(len(mi), q.mat(m.mats[mi[0]]))); q.sm.append(sm)
    return a, b
def garden_(m, k, S1, LF, B, r, busy, dry):
    """The open ground round the towers of a block: raised beds with trees and flowers, water basins, decks with parasols, and paths between them."""
    hw = B.hl(0, 5.4) - 5; nu = max(2, round(2 * hw / 11.5)); nv = 5; du, dv = 2 * hw / nu, 54.0 / nv; w = []
    for i in range(nu):
        for j in range(nv):
            u, v = -hw + (i + .5) * du, -27 + (j + .5) * dv; c = B.at(u, v); rot = B.rot + u / B.R; w_, h_ = du - 3.0, dv - 3.0; q = hypot(w_, h_) * .5
            if not dry(c) or not dry(B.at(u, v + h_ / 2)) or not dry(B.at(u, v - h_ / 2)) or any(hypot(c[0] - x, c[1] - y) < z + q * .92 for x, y, z in busy):
                for a in range(3):      # what is left beside a wall gets single trees, benches and people
                    p = B.at(u + r.uniform(-.45, .45) * du, v + r.uniform(-.45, .45) * dv)
                    if dry(p) and all(hypot(p[0] - x, p[1] - y) > z + 1.6 for x, y, z in busy): y = r.random(); S1.add(r.choice(('tree_green', 'tree_jaca', 'tree_olive')), (*p, .15), r.uniform(.45, .75)) if y < .5 else LF.add('planter', *p, .15, rot) if y < .62 else LF.add(f'folk_walk{r.randrange(8)}', *p, .15, r.random() * 6) if y < .9 else LF.add('bench', *p, .15, rot)
                continue
            L_ = lambda x, y: c + np.array([cos(rot) * x - sin(rot) * y, sin(rot) * x + cos(rot) * y]); O = W2.turn(W2.rr(w_, h_, r.choice((1.2, 2.6, 3.4)), 4), rot, c); y = r.random()
            if y < .13: W2.ledge(m, O, .55, .5, .45, k['st']); m.ngon(W2.at(O, .46), k['pool']); LF.add('bench', *L_(0, -h_ * .5 - 1.2), .15, rot + pi)
            elif y < .27: m.slab(O, .1, .30, k['wh'], k['deck']); [LF.add(f'parasol{r.randrange(3)}', *L_(x * w_, y_ * h_), .30, r.random() * 6) for x, y_ in ((-.28, -.22), (.05, .2), (.30, -.2))]; [LF.add(f'folk_stand{r.randrange(5)}', *L_(r.uniform(-.4, .4) * w_, r.uniform(-.4, .4) * h_), .30, r.random() * 6) for _ in range(3)]
            else:
                m.slab(O, .1, .50, k['wh'], k['lawn']); [S1.add(r.choices(('tree_green', 'tree_jaca', 'tree_olive', 'palm', 'cypress'), (5, 2, 1.5, .6, .8))[0], (*L_(x * w_, y_ * h_), .45), r.uniform(.62, 1.0)) for x, y_ in ((-.24, r.uniform(-.2, .2)), (.24, r.uniform(-.2, .2)))[:r.choice((1, 2, 2))]]; f = r.choice(('bush', 'bush_white', 'bush_magenta', 'bush_coral', 'lavender', 'bush_purple'))
                [S1.add(f if r.random() < .6 else 'bush', (*L_((r.random() - .5) * w_ * .84, sg * h_ * .40), .45), r.uniform(.6, 1.0)) for sg in (-1, 1) for _ in range(3)]
    def free_():
        for _ in range(30):
            p = B.at(-hw + r.randrange(nu + 1) * du + r.uniform(-1, 1), r.uniform(-26, 26))
            if dry(p) and all(hypot(p[0] - x, p[1] - y) > z + 1 for x, y, z in busy): break
        return p
    crowd(LF, r, 14, free_)
def yard(m, k, S1, LF, B, v0, v1, side, r, hole=()):
    """Planted courtyard: lawns with stone edges, crossing paths, trees, hedges, benches, sometimes a pool or a place to play."""
    hw = B.hl(0, side); dv = v1 - v0
    if dv < 8 or hw < 8: return
    nq = 2 if hw < 26 else 3; gap = 3.2; u0 = np.linspace(-hw, hw, nq + 1); lay = r.random(); inn = lambda p, pad: all(hypot(p[0] - a, p[1] - b) > c + pad for a, b, c in hole); vs = [(v0, v1)] if lay < .4 else [(v0, (v0 + v1) / 2 - gap / 2), ((v0 + v1) / 2 + gap / 2, v1)]; spec = r.randrange(nq * len(vs)) if r.random() < .75 else -1; what = r.choice(('pool', 'play', 'play', 'pool', 'beds'))
    for i in range(nq):
        for j, (a, b) in enumerate(vs):
            x0, x1 = u0[i] + (gap / 2 if i else 0), u0[i + 1] - (gap / 2 if i < nq - 1 else 0); c = B.at((x0 + x1) / 2, (a + b) / 2); w, h = x1 - x0, b - a
            if w < 5 or h < 4 or not inn(c, min(w, h) * .45): continue
            rot = B.rot + ((x0 + x1) / 2) / B.R; O = W2.turn(W2.rr(w, h, 1.6, 4), rot, c); hit = i * len(vs) + j == spec; L_ = lambda x, y: c + np.array([cos(rot) * x - sin(rot) * y, sin(rot) * x + cos(rot) * y])
            if hit and what == 'pool': m.slab(O, .1, .34, wh_ := k['wh'], k['deck']); P = W2.turn(W2.rr(w * .62, min(h * .5, 6.5), .9, 4), rot, L_(-w * .08, 0)); m.ngon(W2.at(P, .37), k['pool']); W2.ledge(m, P, .40, .35, .1, wh_); [LF.add('lounger', *L_(x, h * .36), .34, rot + pi) for x in np.arange(-w * .36, w * .36, 1.7)]; [LF.add(f'parasol{r.randrange(3)}', *L_(x, h * .40), .34, r.random()) for x in np.arange(-w * .30, w * .36, 4.2)]; [LF.add(f'folk_stand{r.randrange(5)}', *L_(r.uniform(-.4, .4) * w, -h * .34), .34, r.random() * 6) for _ in range(3)]; continue
            if hit and what == 'play': m.slab(O, .1, .26, k['wh'], k['rub']); LF.add('play', *L_(-w * .12, 0), .26, rot + r.random()); [LF.add(f'folk_stand{r.randrange(5)}', *L_(r.uniform(-.4, .4) * w, r.uniform(-.4, .4) * h), .26, r.random() * 6, r.choice((.62, .7, 1))) for _ in range(6)]; [S1.add('tree_green', (*L_(sx * w * .40, sy * h * .38), .2), r.uniform(.6, .9)) for sx, sy in ((-1, 1), (1, -1), (1, 1))]; continue
            m.slab(O, .1, .42, k['wh'], k['lawn']); n = int(w * h / 46) + 1
            for _ in range(n): p = L_(r.uniform(-.40, .40) * w, r.uniform(-.38, .38) * h); S1.add(r.choices(('tree_green', 'tree_jaca', 'tree_olive', 'cypress', 'palm'), (5, 1.6, 1.8, .8, .5))[0], (*p, .4), r.uniform(.55, 1.05)) if inn(p, 3) else None
            for _ in range(int(w * h / 24)): e = r.choice((-1, 1)); p = L_(*((r.uniform(-.46, .46) * w, e * h * .44) if r.random() < .6 else (e * w * .46, r.uniform(-.44, .44) * h))); S1.add(r.choices(('bush', 'bush_white', 'bush_magenta', 'bush_coral', 'bush_purple', 'lavender'), (6, 1, 1, 1, .6, 1.2))[0], (*p, .4), r.uniform(.6, 1.15))
            if r.random() < .6: LF.add('bench', *L_(0, -h * .5 - .5), .15, rot + pi)
    for _ in range(r.randint(2, 6)): p = B.at(r.uniform(-hw, hw), (v0 + v1) / 2 + r.uniform(-1, 1)); LF.add(f'folk_stand{r.randrange(5)}', *p, .15, r.random() * 6) if inn(p, 1) else None
# ---------------------------------------------------------------- squares and parks
def crowd(LF, r, n, pt, z=.15, sit=.1):
    """Little groups of people. pt() gives a random place."""
    while n > 0:
        c = pt(); g = r.choice((1, 1, 2, 2, 3, 4)); a = r.random() * 6
        for i in range(g): b = a + i * 2 * pi / g; LF.add(f'folk_stand{r.randrange(5)}' if g > 1 else f'folk_walk{r.randrange(8)}', c[0] + cos(b) * .55 * (g > 1), c[1] + sin(b) * .55 * (g > 1), z, b + pi / 2, r.uniform(.94, 1.05))
        n -= g
def square(m, k, S1, LF, B, r, kind, hole=()):
    """A public square: rows of trees along the edges and a market, sails, a fountain field or courts for sport in the middle."""
    hw, hv = B.hl(0, 3.6) - 4, 27.0; inn = lambda p, pad: all(hypot(p[0] - a, p[1] - b) > c + pad for a, b, c in hole); put_ = lambda n, u, v, rot=0, sc=1, z=.15: LF.add(n, *B.at(u, v), z, B.rot + u / B.R + rot, sc) if inn(B.at(u, v), 1.5) else None
    O = B.outline(-32.3, 32.3, 2.9); uv = np.c_[[((atan2(y - CY, x) - B.a + pi) % (2 * pi) - pi) * B.R for x, y in O], np.hypot(O[:, 0], O[:, 1] - CY) - B.R]; m.raw(np.c_[O, np.full(len(O), .165)], np.arange(len(O))[None], k['sq'], uv[None], False)
    for u in np.arange(-hw + 3, hw - 2, 8.4):      # two rows of trees along the long sides, one along the ends
        for v in (-hv + 1.5, -hv + 9.0, hv - 9.0, hv - 1.5):
            if abs(v) < 20 and (r.random() < .25 or kind in ('sport', 'sails')): continue
            p = B.at(u + r.uniform(-.3, .3), v); S1.add('tree_green' if abs(v) > 20 else 'tree_jaca', (*p, .15), r.uniform(.72, .98)) if inn(p, 3) else None
            if r.random() < .4: put_('bench', u + 4.2, v, 0 if v < 0 else pi)
    if kind == 'market':
        put_('fountain', 0, 0, 0, 1.5)
        for sg in (-1, 1):
            for v in (-11.5, -4.2, 4.2, 11.5):
                for u in np.arange(11, hw - 6, 4.6):
                    if r.random() < .88: put_(f'stall{r.randrange(2)}', sg * u, v, 0 if v > 0 else pi, 1.05)
        for i in range(26): put_(f'parasol{r.randrange(3)}', r.uniform(-hw + 6, hw - 6), r.choice((-1, 1)) * r.uniform(14.5, 18), r.random())
        crowd(LF, r, 95, lambda: B.at(r.uniform(-hw + 3, hw - 3), r.choice((r.uniform(-9.5, -6.5), r.uniform(6.5, 9.5), r.uniform(-2, 2), r.uniform(-18, 18)))))
    elif kind == 'sails':
        for i, (u, v) in enumerate(((-24, 6), (-10, -7), (4, 7), (18, -6), (31, 7))): put_(f'sail{i % 2}', u * hw / 40, v, r.uniform(-.3, .3), 1.15)
        for i in range(24): put_(f'parasol{r.randrange(3)}', r.uniform(-hw + 8, hw - 8), r.uniform(-15, 15), r.random())
        for i in range(9): put_('planter', -hw + 10 + i * (2 * hw - 20) / 8, r.choice((-16.5, 16.5)), 0, 1.4); p = B.at(-hw + 10 + i * (2 * hw - 20) / 8, 16.5); S1.add('bush_coral', (*p, .8), .9)
        crowd(LF, r, 80, lambda: B.at(r.uniform(-hw + 3, hw - 3), r.uniform(-17, 17)))
    elif kind == 'fountain':
        P = B.at(np.r_[np.linspace(-hw * .60, hw * .60, 9), np.linspace(hw * .60, -hw * .60, 9)], np.r_[np.full(9, -6.5), np.full(9, 6.5)])[::-1]; flat_ = lambda Q, z, mt: m.raw(np.c_[Q, np.full(len(Q), z)], np.arange(len(Q))[None], mt, None, False); area = .5 * np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1]); P = P if area > 0 else P[::-1]; W2.ledge(m, P, .50, .7, .5, k['st']); flat_(P, .40, k['pool'])
        for u in np.linspace(-.5, .5, 7): [m.tube(bez(np.r_[B.at(u * hw, sg * 5.6), .4], np.r_[B.at(u * hw, sg * 2.2), 5.2], np.r_[B.at(u * hw, -sg * 1.2), .4], n=9), .07, k['jet'], 4, cap=False) for sg in (-1, 1)] if k.get('jet') else None
        for i in range(22): put_(f'parasol{r.randrange(3)}', r.uniform(-hw + 6, hw - 6), r.choice((-1, 1)) * r.uniform(11, 17), r.random())
        crowd(LF, r, 75, lambda: B.at(r.uniform(-hw + 3, hw - 3), r.choice((-1, 1)) * r.uniform(8.5, 18)))
    elif kind == 'sport': court(m, k, LF, B, r, (-hw * .50, 0), 30, 17.5, 0, '2f6f8f'); court(m, k, LF, B, r, (hw * .36, -8.6), 25, 13.5, 0, 'b5553a'); court(m, k, LF, B, r, (hw * .36, 8.6), 25, 13.5, 0, '4a7f55'); crowd(LF, r, 34, lambda: B.at(r.uniform(-hw + 3, hw - 3), r.choice((-1, 1)) * r.uniform(17, 19)))
def court(m, k, LF, B, r, c, w, h, rot, col):
    """A court for ball games with painted lines, a fence and players."""
    c0 = B.at(*c); a = B.rot + c[0] / B.R + rot; L_ = lambda x, y: c0 + np.array([cos(a) * x - sin(a) * y, sin(a) * x + cos(a) * y]); q = lambda x0, x1, y0, y1, z, mt: m.raw([(*L_(x, y), z) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))], [(0, 1, 2, 3)], mt, None, False); q(-w / 2, w / 2, -h / 2, h / 2, .20, M.plain('Court' + col, col, .75)); iw, ih = w * .84, h * .76; q(-iw / 2, iw / 2, -ih / 2, ih / 2, .215, M.plain('CourtIn' + col, {'2f6f8f': '3f8fae', 'b5553a': 'cf7550', '4a7f55': '5f9a68'}[col], .75)); ln = .16
    for x in (-iw / 2, 0, iw / 2, -iw * .27, iw * .27): q(x - ln / 2, x + ln / 2, -ih / 2, ih / 2, .225, k['white'])
    for y in (-ih / 2, ih / 2, *((0,) if h < 15 else ())): q(-iw / 2, iw / 2, y - ln / 2, y + ln / 2, .225, k['white'])
    for i in range(r.randint(4, 8)): LF.add(f'folk_walk{r.randrange(8)}', *L_(r.uniform(-.4, .4) * w, r.uniform(-.36, .36) * h), .22, r.random() * 6)
    [m.tube([(*L_(sx * w * .47, 0), .2), (*L_(sx * w * .47, 0), 3.4), (*L_(sx * w * .42, 0), 3.4)], .08, k['al'], 4) for sx in (-1, 1)]
def pond(m, k, S1, LF, c, R, r):
    """A garden pond with a stone rim, reeds and a deck."""
    a = np.linspace(0, 2 * pi, 36, endpoint=False); q = R * (1 + .20 * np.sin(a * 2 + r.random() * 6) + .10 * np.sin(a * 3 + r.random() * 6)); O = np.stack([c[0] + np.cos(a) * q, c[1] + np.sin(a) * q * .8], 1); m.ngon(W2.at(O, .10), k['lake']); W2.ledge(m, O, .22, .8, .25, k['st'])
    for i in range(int(R * 2.6)): j = r.randrange(36); p = O[j] + (O[j] - c) * r.uniform(.05, .16); S1.add(r.choices(('grass', 'bush', 'bush_white', 'lavender', 'tree_olive'), (4, 3, .7, 1, .5))[0], (*p, .1), r.uniform(.8, 1.4))
    j = r.randrange(36); p = O[j] * .8 + np.asarray(c) * .2; m.box((*p, .42), (6, 3.6, .16), k['deck'], (0, 0, a[j])); [LF.add(f'folk_sit{r.randrange(3)}', p[0] + r.uniform(-1.6, 1.6), p[1] + r.uniform(-1, 1), .1, r.random() * 6) for _ in range(3)]
def park_life(m, k, S1, LF, B, r):
    """What people find in a park block: a pond, a playground, a court, a pavilion, beds of flowers, picnics and walkers. The lawn and the paths come from ground()."""
    hw = B.hl(0, 9) - 4; u = r.uniform(-.35, .35) * hw; v = r.uniform(-6, 6); w = r.choice(('pond', 'pond', 'play', 'court', 'kiosk', 'beds', 'none'))
    if w == 'pond': pond(m, k, S1, LF, B.at(u, v), r.uniform(9, 14), r)
    elif w == 'play': O = W2.turn(A.ring_xy(9.5, 26, .75, lobes=3, amp=.10, ph=r.random() * 6), B.rot, B.at(u, v)); m.slab(O, 0, .14, k['wh'], k['rub']); [LF.add('play', *B.at(u + x, v + y), .14, r.random() * 6) for x, y in ((-3.6, 0), (4, 2))]; crowd(LF, r, 12, lambda: B.at(u + r.uniform(-7, 7), v + r.uniform(-5, 5)))
    elif w == 'court': court(m, k, LF, B, r, (u, v), 27, 14.5, r.uniform(-.2, .2), r.choice(('2f6f8f', 'b5553a', '4a7f55')))
    elif w == 'kiosk': LF.add('kiosk', *B.at(u, v), .02, r.random() * 6, 1.15); [LF.add(f'parasol{r.randrange(3)}', *(B.at(u, v) + np.array([cos(a), sin(a)]) * r.uniform(7, 10)), .02, r.random() * 6) for a in np.arange(0, 6.2, .7)]; crowd(LF, r, 14, lambda: B.at(u, v) + np.array([r.uniform(-9, 9), r.uniform(-9, 9)]), .02)
    elif w == 'beds':
        for i in range(5): c = B.at(u + (i - 2) * 7.5, v); f = r.choice(('bush_coral', 'bush_magenta', 'bush_white', 'lavender', 'bush_gold')); [S1.add(f, (*(c + np.array([cos(a), sin(a)]) * q), 0), r.uniform(.6, .95)) for q in (1.2, 2.4) for a in np.arange(r.random(), 6.2, 1.9 / q)]
    crowd(LF, r, 14, lambda: B.at(r.uniform(-hw, hw), r.uniform(-24, 24)), .02)
    for i in range(3): LF.add('bench', *B.at(r.uniform(-hw, hw), r.uniform(-20, 20)), .02, r.random() * 6)
# ---------------------------------------------------------------- the plan
def shore(x):
    """Where the beach meets the sea: y for a given x, the same line that the ground material draws."""
    x = np.asarray(x, float); return L.COAST + 170 * np.sin(x * .0021 + 1) + 90 * np.sin(x * .0057)
def sea(x, v):
    """The place v metres out to sea from the waterline at x. Negative v lies on land."""
    x, v = np.broadcast_arrays(np.asarray(x, float), np.asarray(v, float)); s = .357 * np.cos(x * .0021 + 1) + .513 * np.cos(x * .0057); n = 1 / np.sqrt(1 + s * s); return np.stack([x - s * n * v, shore(x) + n * v], -1)
def clip(O, a, b, c):
    """The part of an outline where a*x + b*y >= c."""
    out = []; s = O[:, 0] * a + O[:, 1] * b - c
    for i in range(len(O)):
        j = (i + 1) % len(O); p, q, u, v = O[i], O[j], s[i], s[j]
        if u >= 0: out.append(p)
        if (u >= 0) != (v >= 0): out.append(p + (q - p) * (u / (u - v)))
    return np.array(out) if len(out) > 2 else np.zeros((0, 2))
def runs(ok_):
    """Start and end of every unbroken stretch of True."""
    d = np.diff(np.r_[0, np.asarray(ok_, int), 0]); return list(zip(np.flatnonzero(d == 1), np.flatnonzero(d == -1)))
def build(C, k, PL, towers_, sdf, domes, tall, near_, roofs_, off=lambda x, y: np.zeros(np.shape(x), bool), jet=None):
    """Everything between the towers, in the blocks that the film shows. towers_: (x, y, radius, height). near_ and roofs_ say whether a place is seen at street level and at roof level. off: places that something else fills. Returns the numbers of the blocks that are filled, and a test that keeps other trees off."""
    sdf0 = sdf; sdf = lambda x, y: np.minimum(sdf0(x, y), shore(x) - np.asarray(y, float) - 32)      # streets and houses end behind the beach
    r = random.Random(31); k = kit(k); k['jet'] = jet or M.plain('Spray', 'f3f8fa', .35); k['lake'] = pool('PondWater', (.012, .060, .058), (.030, .125, .110)); k['cg2'] = M.glass('SkyLight', 'cfe6ea', .55); k['sail'] = cloths('SailCloth', ['f3eee2', 'f3eee2', 'e8dcc4', 'f3eee2'], .5); LF = things(k); VC, TC, VF, VL = cars(k); S1 = A.Site(); AL = CR.Alley(); m = Mesh(); g = Mesh(); W_ = np.array([(a, b, c) for a, b, c, _ in towers_]); DM = np.array(domes, float); full = {}; lanes, walkers, trams = [], [], []; lot = 0
    CP = np.load(WORK / 'cam.npy')[[f * 4 for f in (*range(88, 300, 7), *range(400, 640, 24), *range(652, 900, 16))], :3]; dist = lambda c: np.sqrt(((CP - (c[0], c[1], 12))**2).sum(1)).min(); lod = lambda c: 2 if dist(c) < 620 else 1 if dist(c) < 1080 else 0; corridor = lambda x, y: (np.abs(x) < 128) & (np.asarray(y) < 62) | off(x, y); bul = lambda x, y, w=22.2: (np.abs(np.asarray(y) - BY) < w) & (np.asarray(x) > BX0 - 30) & (np.asarray(x) < BX1); hit = lambda p, w: len(W_) and ((W_[:, 0] - p[0])**2 + (W_[:, 1] - p[1])**2 < (W_[:, 2] + w)**2).any()
    def slab(O, side=None):
        """Pavement of a block with its kerb, cut where water or the boulevard passes."""
        P = [O]
        if (abs(O[:, 0]) < 37).any() and O[:, 1].max() > 60: P = [clip(O, 1, 0, 37), clip(O, -1, 0, 37)]
        if bul(O[:, 0], O[:, 1], 24).any(): P = [q for o in P if len(o) for q in (clip(o, 0, 1, BY + 22), clip(o, 0, -1, -BY + 22))]
        if (shore(O[:, 0]) - O[:, 1] < 42).any(): a, b = sea(O[:, 0].mean(), -42.0), sea(O[:, 0].mean(), -43.0); P = [clip(o, *(b - a), (b - a) @ a) for o in P if len(o)]      # the seafront starts here
        for o in P:
            if len(o) > 2: g.ngon(W2.at(o, .15), k['pav']); g.grid(np.stack([W2.at(o, -.05), W2.at(o, .15)], 1), k['st'], cu=True, smooth=False)
    # blocks
    for kb in range(-4, 27):
        n = Block(kb, 0).n
        for j in range(n):
            B = Block(kb, j); hw = B.hl(0, 4); T_ = np.array([B.at(u, v) for u in (-hw * .8, 0, hw * .8) for v in (-24, 0, 24)])
            if shore(B.c[0]) - B.c[1] < 40 or not (near_(*T_.T).any() or roofs_(*T_.T).any()): continue
            sd = sdf(*T_.T); mine = [t for t in towers_ if hypot(t[0] - B.c[0], t[1] - B.c[1]) < 62 and block_of(t[0], t[1])[0] == kb and block_of(t[0], t[1])[1] == j]; dm = [q for q in domes if hypot(q[0] - B.c[0], q[1] - B.c[1]) < q[2] + 34]
            if (sd < 4).sum() > 4 or kb == -1 or corridor(*B.c) or (dm and B.type > .40):      # mostly water: the land that is left becomes a garden on the bank
                if not corridor(*B.c) and (near_(*T_.T).any() or roofs_(*T_.T).any()) and (sd > 4).any() and not off(*T_.T).any():
                    if kb == -1: [slab(B.outline(v0, v1, 2.7)) for v0, v1 in ((-32.4, -21.5), (22.5, 32.4))]      # the ring canal runs through the middle of these blocks, between two quays
                    garden_(m, k, S1, LF, B, random.Random(kb * 100 + j), [(x, y, q * .92 + 1.5) for x, y, q, h in mine] + [(*q[:2], q[2] + 3) for q in dm], lambda p: sdf(p[0], p[1]) > 7.5 and not bul(p[0], p[1], 24) and not corridor(p[0], p[1]) and not hit(p, 1.5)); full[B.id] = 'shore'
                continue
            wet = (sd < 9).any(); hub = tall(*B.c); near_here = near_(*T_.T).any()
            if dm or (B.type <= .40 and not mine):      # parks keep their lawn. They get a pavement and things to do
                a, b_ = B.outline(-32.4, 32.4, 2.7, 4.5), B.outline(-29.0, 29.0, 5.4, 3.0); bad = (sdf(*a.T) < 7.5) | bul(*a.T, 23) | corridor(*a.T); i = np.arange(len(a)); e = (i + 1) % len(a); f = i[~(bad | bad[e])]
                if len(f): q = len(a); g.raw(np.r_[W2.at(a, .15), W2.at(b_, .15), W2.at(a, -.05), W2.at(b_, -.05)], np.r_[np.stack([f, e[f], e[f] + q, f + q], 1), np.stack([f + 2 * q, e[f] + 2 * q, e[f], f], 1), np.stack([e[f] + 3 * q, f + 3 * q, f + q, e[f] + q], 1)], k['pav'], None, False)
                if near_here and not wet and not dm and not bul(*T_.T, 26).any() and not off(*T_.T).any(): park_life(m, k, S1, LF, B, r)
                full[B.id] = 'park'; continue
            hole = [(x, y, q * .90 + 2.5) for x, y, q, h in mine]; slab(B.outline(-32.4, 32.4, 2.7)); full[B.id] = 'houses'
            road_ = [(x, BY, 24) for x in np.arange(BX0 - 30, BX1, 14)] if bul(*T_.T, 34).any() else []
            if B.type > .86 and not any(t[2] > 26 for t in mine) and len(mine) < 2 and near_here and not wet and not road_ and not off(*T_.T).any():
                kind = 'sails' if mine else ('market', 'sails', 'fountain', 'sport')[(kb * 3 + j) % 4]; square(m, k, S1, LF, B, r, kind, hole); full[B.id] = 'square'; continue
            base = 3.6 + 4.6 * min(1, hub * 1.25); busy = [(x, y, q * .92 + 1.5) for x, y, q, h in mine]; V = 28.4; near2 = lod(B.c) > 0; LT = B.lots(r); nb = len(busy)
            for O, corner in LT:
                c = O.mean(0); q = max(np.linalg.norm(O - c, axis=1)) * .80
                if r.random() < .07 or any(hypot(c[0] - x, c[1] - y) < z + q for x, y, z in hole) or hit(c, q * .55) or (sdf(*O.T) < 9.5).any() or bul(*O.T, 23).any() or (DM[:, 2] + q + 2 > np.hypot(DM[:, 0] - c[0], DM[:, 1] - c[1])).any() or (corridor(*O.T)).any(): continue
                lot += 1; busy.append((*c, q * 1.02)); house(m, k, S1, LF, O, max(3, min(10, round(base + r.choice((-1.6, -.8, 0, 0, .8, 1.6, 2.6)) + .8 * corner))), r, lot % 900, corner, lod(c))
            if (near_here or roofs_(*B.c)) and near2: garden_(m, k, S1, LF, B, r, busy + road_, lambda p: sdf(p[0], p[1]) > 9.5 and not off(p[0], p[1])) if mine or wet or road_ or off(*T_.T).any() or len(busy) - nb < .7 * len(LT) else yard(m, k, S1, LF, B, -14.2, 14.2, 20.4, r, hole)
    n_blocks = {q: list(full.values()).count(q) for q in ('houses', 'square', 'park', 'shore')}
    # side streets with crossings, and small trees
    for kb, j in full:
        B = Block(kb, j); a = B.a + pi / B.n; r0, r1 = B.R - 32.4, B.R + 32.4; rr = np.linspace(r0, r1, 12); ca, sa = np.cos(a), np.sin(a); L_ = lambda q, s: np.stack([q * ca - s * sa, CY + q * sa + s * ca], -1); mid = L_(rr, 0); bad = (sdf(*mid.T) < 7) | bul(*mid.T, 15.2) | corridor(*mid.T)
        for i0, i1 in runs(~bad):
            if i1 - i0 < 3: continue
            q = rr[i0:i1]; g.grid(np.stack([np.c_[L_(q, -2.72), np.full(len(q), .035)], np.c_[L_(q, 2.72), np.full(len(q), .035)]], 1), k['road'], uv=np.stack([np.stack([q, 0 * q - 2.72], -1), np.stack([q, 0 * q + 2.72], -1)], 1), smooth=False, flip=False)
            for z0, z1 in ((r0 + .8, r0 + 3.6), (r1 - 3.6, r1 - .8)):
                if q[0] - .1 <= z0 and z1 <= q[-1] + .1: P = [L_(z0, -2.6), L_(z1, -2.6), L_(z1, 2.6), L_(z0, 2.6)]; g.raw([(*p, .05) for p in P], [(0, 1, 2, 3)], k['zebra'], np.array([[(0, .1), (2.8, .1), (2.8, 5.3), (0, 5.3)]]), False)
            for i, q_ in enumerate(np.arange(q[0] + 9, q[-1] - 8, 8.6)):
                for sg in (-1, 1): p = L_(q_ + r.uniform(-.5, .5), sg * 4.15); AL.add((0, kb, j, i0, sg), i, 'tree_green' if (kb + j) % 3 else 'tree_olive', p, .15, r.uniform(.60, .84)) if near_(*p) and r.random() < .86 and not hit(p, 1.0) else None
    # ring roads: surface, crossings, trees with parked pods between them, lanes for traffic and walkers
    done = set()
    for kb in range(-3, 27):
        R = SR0 + kb * SW; N = int(2 * pi * R / 3); a = np.arange(N + 1) * 2 * pi / N; x, y = R * np.cos(a), CY + R * np.sin(a); b0, b1 = block_of((R - 9) * np.cos(a), CY + (R - 9) * np.sin(a)), block_of((R + 9) * np.cos(a), CY + (R + 9) * np.sin(a)); use = np.array([(p, q) in full or (u, v) in full for p, q, u, v in zip(*b0, *b1)]) & (sdf(x, y) > 7) & ~corridor(x, y)
        for i0, i1 in runs(use):
            if i1 - i0 < 8: continue
            q = a[i0:i1]; ed = lambda s: np.stack([(R + s) * np.cos(q), CY + (R + s) * np.sin(q), np.full(len(q), .045)], -1); g.grid(np.stack([ed(-RD - .02), ed(RD + .02)], 1), k['road'], uv=np.stack([np.stack([q * R, 0 * q - RD], -1), np.stack([q * R, 0 * q + RD], -1)], 1), smooth=False, flip=True); ln = (q[-1] - q[0]) * R; cut = [q[0], q[-1]]
            for sg in (-1, 1):
                if ln > 70: s0 = []; s_ = r.uniform(0, 20); [s0.append(s_) or None for _ in range(400) if (s_ := s_ + r.choice((11, 14, 19, 26, 38, 55))) < ln]; lanes.append(dict(R=R + sg * 1.75, a0=q[0], ln=ln, v=sg * r.uniform(7.5, 10.5), s0=s0, idx=[r.choice((0, 0, 1, 1, 2, 3, 4, 5, 6, 7)) for _ in s0], z=.05))
                s0 = [r.uniform(0, ln) for _ in range(int(ln / 17))]; walkers.extend([dict(R=R + sg * r.uniform(6.2, 7.3), a0=q[0], ln=ln, v=r.choice((-1, 1)) * r.uniform(1.1, 1.5), s0=s0[i::3], idx=[r.randrange(8) for _ in s0[i::3]], z=.15) for i in range(3)])
                sp = 9.6 + (kb % 3) * .8; kind = (('tree_green', 'tree_olive'), ('tree_jaca', 'tree_jaca'), ('tree_green', 'tree_green'), ('tree_olive', 'tree_green'), ('tree_green', 'tree_green'))[kb % 5][sg > 0]      # every fifth ring road is an avenue in purple bloom
                for i in range(int(ln / sp)):
                    aa = q[0] + (i + .5) * sp / R; p = np.array([(R + sg * 4.95) * cos(aa), CY + (R + sg * 4.95) * sin(aa)])
                    if not near_(*p) and not roofs_(*p): continue
                    B = Block(*[int(z) for z in block_of((R + sg * 9) * cos(aa), CY + (R + sg * 9) * sin(aa))]); e = B.hl(-sg * 31, 0) - abs(((aa - B.a + pi) % (2 * pi) - pi) * R)      # metres to the next side street
                    if e < 5.5 or bul(*p, 24) or sdf(*p) < 9 or hit(p, .5): continue
                    if r.random() < .90: AL.add((1, kb, i0, sg), i, kind if r.random() < .9 else 'tree_green', p, .15, r.uniform(.84, 1.16))
                    ab = aa + sp * .5 / R; w = r.random(); p = np.array([(R + sg * 4.75) * cos(ab), CY + (R + sg * 4.75) * sin(ab)])
                    if e < 10 or not near_(*p): continue
                    if w < .46: LF.add('car%d' % r.choice((0, 0, 1, 1, 2, 3, 4, 5, 6, 7)), *p, .15, ab + (0 if sg > 0 else pi))
                    elif w < .60: [S1.add(r.choice(('bush', 'bush_white', 'bush_coral', 'bush_magenta')), (p[0] - sin(ab) * f, p[1] + cos(ab) * f, .15), r.uniform(.55, .85)) for f in (-1.8, 0, 1.8)]
                    elif w < .70: LF.add('bikes', *p, .15, ab + pi / 2)
                    elif w < .84: [LF.add(f'parasol{r.randrange(3)}', p[0] - sin(ab) * f, p[1] + cos(ab) * f, .15, r.random() * 6, .95) for f in (-1.7, 1.7)]; LF.add(f'folk_sit{r.randrange(3)}', *p, .15, r.random() * 6)
    # the boulevard under the viaduct: a green middle with the piers, tram tracks in grass, two lanes on each side, trees, wide pavements and closed rows of houses
    X = np.arange(BX0 - 26, BX1, 4.0); Rk = lambda x, y: np.abs(((np.hypot(x, np.asarray(y) - CY) - SR0) / SW + .5) % 1 - .5) * SW; piers = np.array([(47 + 110 + 8 + 34 * i - 630 - 110 * pi / 2, BY) for i in range(18, 80)])      # viaduct piers, from the track in traffic.py
    band = lambda v0, v1, z, mat, ok_=None, wall_=None: [(g.grid(np.stack([np.c_[X[a:b], np.full(b - a, BY + v0), np.full(b - a, z)], np.c_[X[a:b], np.full(b - a, BY + v1), np.full(b - a, z)]], 1), mat, uv=np.stack([np.stack([X[a:b], np.full(b - a, (v0 - v1) / 2)], -1), np.stack([X[a:b], np.full(b - a, (v1 - v0) / 2)], -1)], 1), smooth=False)) for a, b in runs(np.ones(len(X), bool) if ok_ is None else ok_) if b - a > 1]
    for sg in (-1, 1):
        lo, hi = (lambda a, b: (min(a * sg, b * sg), max(a * sg, b * sg))), None; band(*lo(8.9, 15.2), .06, k['road']); mid = Rk(X, BY + sg * 3.0) > 8.5; band(*lo(0, 5.6), .20, k['lawn'], mid); band(*lo(5.5, 5.9), .24, k['st'], mid); band(*lo(5.8, 8.9), .13, k['lawn'], mid); band(*lo(5.8, 8.9), .062, k['pav'], ~mid); band(*lo(0, 5.8), .062, k['pav'], ~mid); [band(*lo(6.55 + e, 6.70 + e), .165, k['dk']) for e in (0, 1.45)]; side_ = Rk(X, BY + sg * 18.5) > 7.2; band(*lo(15.2, 22.3), .15, k['pav'], side_); band(*lo(15.05, 15.3), .17, k['st'], side_)
        L0 = X[-1] - X[0]
        for v, sp in ((10.5, 13.5), (13.6, 11.0)): s0 = []; s_ = 0; [s0.append(s_) for _ in range(500) if (s_ := s_ + r.choice((10, 13, 17, 24, 34, 48))) < L0]; lanes.append(dict(x=X[0], y=BY + sg * v, h=0.0, ln=L0, v=-sg * sp, s0=s0, idx=[r.choice((0, 0, 1, 1, 2, 3, 3, 4, 5, 6, 7)) for _ in s0], z=.07))      # right hand traffic: eastward on the south side
        trams.append(dict(x=X[0], y=BY + sg * 7.35, h=0.0, ln=L0, v=-sg * 12.0, s0=[90 + 60 * (sg > 0) + i * 330 for i in range(4)], idx=[0] * 4, z=.10)); s0 = [r.uniform(0, L0) for _ in range(int(L0 / 5.5))]; walkers += [dict(x=X[0], y=BY + sg * r.uniform(18.6, 21.4), h=0.0, ln=L0, v=r.choice((-1, 1)) * r.uniform(1.0, 1.5), s0=s0[i::6], idx=[r.randrange(8) for _ in s0[i::6]], z=.15) for i in range(6)]
        for i, x in enumerate(np.arange(X[0] + 4, BX1, 9.4)):
            p = np.array([x, BY + sg * 16.6]); e = Rk(*p)
            if e > 9 and (near_(*p) or roofs_(*p)): S1.add('tree_green', (*p, .15), r.uniform(.86, 1.12)); w = r.random(); q = p + (4.7, 0); (LF.add('car%d' % r.randrange(8), *(q + (0, -sg * .5)), .15, -sg * pi / 2) if w < .42 else [LF.add(f'parasol{r.randrange(3)}', q[0] + f, q[1] + sg * 1.4, .15, r.random() * 6) for f in (-1.6, 1.6)] if w < .62 else LF.add('bikes', *q, .15, 0) if w < .72 else LF.add('planter', *q, .15, 0) if w < .85 else None) if Rk(*q) > 9 else None
            p = np.array([x + 2, BY + sg * 3.9])
            if Rk(*p) > 11 and np.abs(piers[:, 0] - p[0]).min() > 3 and (near_(*p) or roofs_(*p)): S1.add(('tree_jaca', 'tree_olive', 'tree_jaca')[i % 3], (*p, .2), r.uniform(.46, .60)); [S1.add(('bush_coral', 'bush_white', 'bush_magenta', 'lavender', 'bush')[(i // 4) % 5], (p[0] + f, BY + sg * (4.9 - .3 * (f % 2)), .2), r.uniform(.55, .85)) for f in (1.6, 3.2, 4.8, 6.4)]
        for x in X:      # crossings where the ring roads pass
            if Rk(x, BY + sg * 12) < 2.0: g.raw([(x + a, BY + sg * b_, .075) for a, b_ in (((5.2, 8.95), (8.2, 8.95), (8.2, 15.1), (5.2, 15.1)) if sg > 0 else ((5.2, 15.1), (8.2, 15.1), (8.2, 8.95), (5.2, 8.95)))], [(0, 1, 2, 3)], k['zebra'], np.array([[(0, 0), (3, 0), (3, 6.2), (0, 6.2)]]), False)
        x = BX0 - 4
        while x < 1150:      # the rows of houses
            w = r.uniform(17, 25); O = np.array([(x, BY + sg * 22.4), (x + w, BY + sg * 22.4), (x + w, BY + sg * 35.4), (x, BY + sg * 35.4)]); O = O if sg > 0 else O[[1, 0, 3, 2]]; c = O.mean(0); gap = min(Rk(O[0, 0], c[1]), Rk(O[1, 0], c[1]), Rk(c[0], c[1])); inside_ = any(q == 'square' and hypot(*(Block(*i).c - c)) < 46 for i, q in full.items())
            if gap > 8.2 and not hit(c, 8.5) and not inside_ and not (DM[:, 2] + 14 > np.hypot(DM[:, 0] - c[0], DM[:, 1] - c[1])).any() and r.random() > .05: lot += 1; house(m, k, S1, LF, O, r.choice((5, 6, 6, 7, 7, 8)), r, lot % 900, False, lod(c))
            x += w + (.0 if gap > 8.2 else 3)
    mw, mt = split(m, [k[q] for q in ('town', 'clear', 'cloth', 'sq', 'tile', 'roof')]); o = [mw.make('town', C), mt.make('town_trim', C), g.make('streets', C)]; nf = sum(len(q.data.polygons) for q in o)
    [LF.take(f'car{i}', c, 2.5, VL[i]) for i, c in enumerate(VC.children)]; n = LF.flush(C); WK, WF = D.collections.new('walkers'), D.collections.new('walkers_far'); [WK.children.link(c) for c in list(LF.C.children) if c.name.startswith('folk_walk')]
    for i in range(24): c = hidden(f'folkfar{i:02d}'); CR.light_folk(k, 0, i + .5).make('folkfar', c); WF.children.link(c)
    cars_, carf = CR.lanes_by_size(lanes, 2.5, 2.2, 9.0, CY); wk, wf = CR.lanes_by_size(walkers, 1.75, 3.0, 9.0, CY, 24, r); stream('traffic_ring', cars_, VC, C); stream('traffic_far', carf, VF, C, real=True); stream('trams', trams, TC, C, .1); stream('walkers', wk, WK, C); stream('walkers_far', wf, WF, C, real=True)
    G = []; CR.rows(AL, S1, G); num = lambda a: sum(len(q['s0']) for q in a); print('INFO streets', n_blocks, 'houses', lot, 'faces', nf, 'things', n, 'driving', num(cars_), num(carf), 'walking', num(wk), num(wf), 'tree rows', len(G)); return full, S1, G
