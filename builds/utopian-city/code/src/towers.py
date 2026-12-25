"""Modern towers and city blocks at real sizes: 3.9 m floors, 1.5 m panes, thin slabs, fins, balconies, roof machinery and planted terraces.
They make the city under the ring believable, so that the invented things above it look huge."""
from core import *
import mats as M, arch as A
def kit(k):
    """Materials for the towers. Five kinds of glass skin and five kinds of wall."""
    from streets import roofing, pool, cloths, CLOTH
    c = M.curtain; k = dict(k)
    k.update(blue=c('CurBlue', refl=.50, tint=(.56, .76, .94), lit=.30, frame=None, vary=.55), clear=c('CurClear', bay=3.0, rooms=2, span=.55, refl=.32, tint=(.80, .92, .98), frame=(.55, .54, .52), fmet=.3, lit=.55, power=2.4), dark=c('CurDark', refl=.44, tint=(.48, .62, .76), lit=.40, frame=(.045, .046, .05), vary=.55), bronze=c('CurBronze', refl=.40, tint=(.94, .84, .70), frame=(.20, .135, .08), lit=.46), sea=c('CurSea', refl=.48, tint=(.54, .86, .88), lit=.36, frame=None, fmet=.6, vary=.55, pier=4),
             p_white=c('WallWhite', bay=3.2, fh=3.6, punch=(2.3, 2.5), lit=.4, blinds=.22, walls=((.76, .75, .73), (.74, .70, .62), (.79, .785, .77), (.66, .67, .67), (.76, .75, .73), (.70, .63, .53))), p_clay=c('WallClay', bay=2.8, fh=3.6, punch=(1.6, 2.4), lit=.45, blinds=.22, walls=((.50, .28, .18), (.58, .43, .29), (.40, .215, .15), (.62, .40, .30), (.54, .31, .20), (.66, .56, .43))), p_stone=c('WallStone', bay=3.0, fh=3.6, punch=(1.7, 2.5), lit=.42, blinds=.22, walls=((.62, .54, .42), (.70, .64, .54), (.55, .46, .35), (.66, .62, .55), (.60, .50, .38))), p_wood=c('WallWood', bay=3.6, fh=3.6, punch=(2.9, 2.6), lit=.5, streak=.08, blinds=.22, walls=((.38, .22, .115), (.30, .17, .09), (.48, .31, .18), (.62, .58, .50))), p_grey=c('WallGrey', bay=2.6, fh=3.6, punch=(1.8, 2.5), lit=.45, blinds=.22, walls=((.23, .235, .245), (.36, .37, .37), (.17, .185, .20), (.44, .43, .40), (.30, .33, .31))),
             al=M.trim(), wh=M.cladding(), dk=M.metal('DarkMetal', '3b3e42', .40), bz=M.metal('BronzeFin', '7d5a3a', .34), gy=M.metal('RoofGrey', '8c8f92', .45), rf=roofing(), pool=pool(), cloth=cloths('Cloth', CLOTH), pv=M.plain('Solar', '141c2c', .25, .8), lou=M.plain('Louvre', '4a4d50', .5, .5), tw=M.timber('Soffit'), sp=M.metal('Spandrel', '77736a', .42), gd=M.gold(), p_st=M.cladding('TowerStone', ((.68, .645, .575), (.70, .675, .62), (.62, .57, .49), (.69, .66, .60), (.63, .62, .59))), p_tc=M.cladding('TowerTerracotta', ((.66, .45, .36), (.69, .50, .41), (.63, .42, .33), (.70, .54, .45), (.64, .47, .39)))); return k
class Light_:
    """Stands in for a plant. bake() only asks it for its arrays."""
    def __init__(s, name): s.name = s.name_full = name; s.data = s
def lean(PL):
    """The plant library with light plants for buildings: every leaf, the trunk and the thickest limbs, but not the 1,500 thin branches inside each crown, which nobody can see from 100 m away. Also a palm with 250 faces."""
    import core, types
    if PL.get('tree_green_low') is None: return PL
    out = dict(PL)
    def light(nm, keep):
        L_ = []
        for o in PL[nm].objects:
            v, li, ls, uv, mi, ml = core._arrays(o); tot = np.diff(np.r_[ls, len(li)]); wood = np.isin(mi, [i for i, q in enumerate(ml) if q and q.name.startswith('Bark')]); nx = np.arange(1, len(li) + 1); nx[ls + tot - 1] = ls; e = np.minimum.reduceat(np.linalg.norm(v[li] - v[li[nx]], axis=1), ls)
            ok = ~wood | (e >= (np.sort(e[wood])[-keep] if wood.sum() > keep else 0)); lo = np.repeat(ok, tot); used, idx = np.unique(li[lo], return_inverse=True); q = Light_(o.name + '_light'); core._ma[q.name] = (v[used], idx.ravel().astype(np.int32), np.r_[0, np.cumsum(tot[ok])[:-1]].astype(np.int32), uv[lo], mi[ok], ml); L_.append(q)
        return types.SimpleNamespace(name=nm, objects=L_)
    for q, keep in [(q + e, n) for q in ('tree_green', 'tree_jaca', 'tree_olive', 'tree_orange') for e, n in (('_mid', 150), ('_low', 64))]:
        if PL.get(q) is not None: out[q] = light(q, keep)
    if PL.get('cypress_low') is not None: out['cypress_mid'] = out['cypress_low'] = light('cypress_low', 12)
    if PL.get('palm_far') is None: return out
    far_ = list(PL['palm_far'].objects[0].data.materials); bark, leaf = (next((q for q in far_ if q.name.startswith(w)), far_[-1]) for w in ('Bark', 'LeafPalm')); m = Mesh(); g = np.random.default_rng(3); m.tube([(0, 0, -.2), (.12, .05, 4.6), (.42, .2, 9.4)], [.21, .16, .13], bark, 5, cap=False)
    for i in range(15):
        a = i * 2.399; e = 1.15 - 1.55 * i / 15; d = np.array([cos(a), sin(a), 0]); q = np.array([-d[1], d[0], 0]); ln = 3.6 * g.uniform(.85, 1.1); u = np.linspace(.05, 1, 7); R = np.array([.42, .2, 9.4]) + d * (u * ln * cos(e * .8) + .1)[:, None] + np.array([0, 0, 1]) * (sin(e) * u * ln - u ** 2.1 * ln * .62)[:, None]; L_ = (np.sin(np.clip(u * 1.02 + .08, 0, 1) * pi) ** .7 * ln * .27)[:, None]; w = d * ln / 7 * .44
        for sd in (-1, 1): tip = R + q * sd * L_ * .85 + d * L_ * .45 - np.array([0, 0, .42]) * L_; m.raw(np.stack([R - w, R + w, tip + w * .3, tip - w * .3], 1).reshape(-1, 3), np.arange(28).reshape(-1, 4), leaf, np.stack([np.repeat(g.uniform(.2, .9, 7), 4), np.tile([.4, .4, 1, 1], 7)], 1).reshape(7, 4, 2))
    p = Light_('palm_light'); tot = np.concatenate(m.tot); core._ma[p.name] = (np.concatenate(m.v).astype(np.float32), np.concatenate(m.loops).astype(np.int32), np.r_[0, np.cumsum(tot)[:-1]].astype(np.int32), np.concatenate(m.uv).astype(np.float32), np.concatenate(m.mi).astype(np.int32), list(m.mats)); out['palm_mid'] = out['palm_low'] = types.SimpleNamespace(name='palm_low', objects=[p]); return out
def rr(w, d, c=2.0, q=4, s=1):
    """Rectangle with round corners. q points per corner, s pieces per side."""
    c = min(c, w / 2 - .01, d / 2 - .01); P = []
    for x, y, a in ((w / 2 - c, d / 2 - c, 0), (-w / 2 + c, d / 2 - c, pi / 2), (-w / 2 + c, -d / 2 + c, pi), (w / 2 - c, -d / 2 + c, 1.5 * pi)): t = a + np.linspace(0, pi / 2, q); P.append(np.c_[x + c * np.cos(t), y + c * np.sin(t)])
    out = []
    for i in range(4):
        out.append(P[i])
        if s > 1: a, b = P[i][-1], P[(i + 1) % 4][0]; out.append(a + (b - a) * (np.arange(1, s) / s)[:, None])
    return np.concatenate(out)
def turn(O, a, off=(0, 0)): c, s = cos(a), sin(a); return np.stack([O[:, 0] * c - O[:, 1] * s + off[0], O[:, 0] * s + O[:, 1] * c + off[1]], 1)
def grow(O, o):
    """Move an outline outward by o metres (one number, or one per point)."""
    e = np.roll(O, -1, 0) - O; e /= np.linalg.norm(e, axis=1)[:, None] + 1e-9; n = np.c_[e[:, 1], -e[:, 0]]; v = n + np.roll(n, 1, 0); v /= np.maximum(1 + (n * np.roll(n, 1, 0)).sum(1), .4)[:, None]; return O + v * np.broadcast_to(np.asarray(o, float), len(O))[:, None]
def at(O, z): return np.c_[O, np.full(len(O), z)]
def ledge(m, O, z, out, th, mat, inn=0.0, top=None):
    """Floor edge that stands out by `out` metres. Its top is at z."""
    a, b = grow(O, -inn), grow(O, out); m.grid(np.stack([at(a, z - th), at(b, z - th), at(b, z)], 1), mat, cu=True, smooth=False); m.grid(np.stack([at(b, z), at(a, z)], 1), top or mat, cu=True, smooth=False)
def skin(m, O, zz, mat, bay, fh, v0=0.0):
    O = np.asarray(O); n = O.shape[1]; mid = O[len(O) // 2]; per = np.linalg.norm(np.roll(mid, -1, 0) - mid, axis=1); per = max(1, round(per.sum() / bay)) * bay * np.r_[0, np.cumsum(per)] / per.sum(); P = np.concatenate([O, O[:, :1]], 1); P = np.stack([P[..., 0], P[..., 1], np.broadcast_to(np.asarray(zz)[:, None], P.shape[:2])], -1); uv = np.stack([np.broadcast_to(per, P.shape[:2]), np.broadcast_to((np.arange(len(zz)) * fh + v0)[:, None], P.shape[:2])], -1); m.grid(P.transpose(1, 0, 2), mat, uv=uv.transpose(1, 0, 2), smooth=False)
def fins(m, O, zz, mat, bay=1.5, out=.22, wd=.06):
    """Upright fins along the skin, every bay."""
    O = np.asarray(O); n = O.shape[1]; mid = O[len(O) // 2]; per = np.linalg.norm(np.roll(mid, -1, 0) - mid, axis=1); s = np.r_[0, np.cumsum(per)] / per.sum(); K = max(3, round(per.sum() / bay)); f = np.interp(np.arange(K) / K, s, np.arange(n + 1)); i = np.floor(f).astype(int) % n; q = (f - np.floor(f))[None, :, None]; P = O[:, i] * (1 - q) + O[:, (i + 1) % n] * q; t = O[:, (i + 1) % n] - O[:, i]; t /= np.linalg.norm(t, axis=2, keepdims=True) + 1e-9; d = np.stack([t[..., 1], -t[..., 0]], -1); Z = np.broadcast_to(np.asarray(zz, float)[:, None], P.shape[:2])
    V_ = np.stack([np.concatenate([P + t * a + d * b, Z[..., None]], -1) for a, b in ((-wd / 2, -.01), (-wd / 2, out), (wd / 2, out), (wd / 2, -.01))], 2); a, b, c = [w.ravel() for w in np.meshgrid(np.arange(len(zz) - 1), np.arange(K), np.arange(3), indexing='ij')]; e = (a * K + b) * 4 + c; g = e + 4 * K; m.raw(V_.reshape(-1, 3), np.stack([e, g, g + 1, e + 1], 1), mat, None, False)
def rail(m, k, O, z, h=1.05): m.grid(np.stack([at(O, z + .03), at(O, z + h)], 1), k['cg'], cu=True, smooth=False); m.grid(np.stack([at(O, z + h), at(O, z + h + .05), at(grow(O, -.05), z + h + .05)], 1), k['al'], cu=True, smooth=False)
def inside(O, r, u=.8):
    """A random point inside an outline."""
    c = O.mean(0); i = r.randrange(len(O)); f = r.random(); p = O[i] * (1 - f) + O[(i + 1) % len(O)] * f; return c + (p - c) * sqrt(r.random()) * u
def life(m, k, r, p, z, sun=.5, R=1.45):
    """A parasol with a table and two chairs, or a standing person: the small bright spots that show how big a building is."""
    x, y = p; u = 64 * r.randrange(60) + .2; a = r.random() * 6; n = 6
    if r.random() < sun: q = A.ring_xy(R, n, rot=a) + (x, y); m.raw(np.r_[np.c_[q, np.full(n, z + 2.2)], [(x, y, z + 2.75)]], [(i, (i + 1) % n, n) for i in range(n)], k['cloth'], np.full((n, 3, 2), u), False); m.box((x, y, z + 1.3), (.07, .07, 2.6), k['al']); m.box((x, y, z + .72), (.9, .9, .06), k['wh'], (0, 0, a)); [m.box((x + cos(a + e) * .85, y + sin(a + e) * .85, z + .45), (.5, .5, .75), k['tw'], (0, 0, a + e)) for e in (0, pi)]
    else: h = r.uniform(.94, 1.06); m.raw([(x + cos(e) * w, y + sin(e) * w * .8, z + q * h) for q, w in ((.82, .17), (1.42, .24), (1.50, .10)) for e in np.arange(4) * pi / 2 + a], [(i + j * 4, (i + 1) % 4 + j * 4, (i + 1) % 4 + j * 4 + 4, i + j * 4 + 4) for j in range(2) for i in range(4)], k['cloth'], np.full((8, 4, 2), u), False); m.box((x, y, z + .42 * h), (.30, .22, .84 * h), k['dk'], (0, 0, a)); m.box((x, y, z + 1.62 * h), (.19, .19, .25), k['tw'], (0, 0, a))
def along(O, inn, step, r):
    """Loose places along an outline, `inn` metres inside its edge."""
    E = grow(O, -inn); E = np.r_[E, E[:1]]; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(E, axis=0), axis=1))]; q = np.array([(i + r.random()) * step for i in range(int(s[-1] / step))]); return np.stack([np.interp(q, s, E[:, 0]), np.interp(q, s, E[:, 1])], 1) if len(q) else np.zeros((0, 2))
def tech(m, k, O, z, r, crown=0.0, big=True, pad=False, site=None):
    """Flat roof: parapet, machine rooms behind louvres, rows of cooling units with fans, pipes, solar panels, the crane for the window cleaners on its rails, sometimes a landing place. With `site` a planted border runs behind the parapet. A crown of 3 m or more is an open ring of blades with the sky between them."""
    m.ngon(at(O, z + .05), k['rf']); a, b = O, grow(O, -.35); hp = 1.3 + (crown if crown < 3 else 0); m.grid(np.stack([at(a, z), at(a, z + hp), at(b, z + hp), at(b, z)], 1), k['al'], cu=True, smooth=False); S_ = O.max(0) - O.min(0); s = min(S_); c = O.mean(0); in_ = 3.4 if site is not None else 2.6; ledge(m, grow(O, .7 - in_), z + .22, .22, .12, k['gy'])
    if crown >= 3: fins(m, [a, a], [z, z + crown + 1.5], k['al'], 1.5, .42, .16); ledge(m, a, z + crown + 1.9, .5, .5, k['al'], .3)
    if site is not None: g_ = grow(O, -2.5); m.grid(np.stack([at(b, z + .5), at(g_, z + .5), at(g_, z + .05)], 1), k['lawn'], cu=True, smooth=False, flip=True); edge_green(site, b, z + .5, r, 2.1, .16, .24, 1.1, .22, 1.15)
    busy = []
    if big:
        q = c + (s * .08, 0); m.box((*q, z + 2.2), (S_[0] * .34, S_[1] * .36, 4.4), k['lou']); m.box((*q, z + 4.5), (S_[0] * .36, S_[1] * .38, .25), k['wh']); m.box((q[0] - S_[0] * .06, q[1] + S_[1] * .04, z + 5.9), (S_[0] * .14, S_[1] * .20, 2.6), k['wh']); busy.append((q, S_[0] * .20, S_[1] * .21)); m.tube([(*(q + (S_[0] * .1, 0)), z + 4.6), (*(q + (S_[0] * .1, 0)), z + 4.6 + s * .42)], (.14, .04), k['gy'], 5)
        for i in range(3): o = A.ring_xy(s * .045, 8) + q + (S_[0] * (.02 + i * .055), -S_[1] * .10); m.ngon(at(o, z + 4.66), k['dk'])
        if pad: R = s * .30; o = A.ring_xy(R, 24) + q; m.slab(o, z + 7.6, z + 8.0, k['wh'], k['gy']); ledge(m, A.ring_xy(R * .80, 24) + q, z + 8.03, .4, .02, k['wh']); [m.box((q[0] + x, q[1] + y, z + 8.02), sz, k['wh']) for x, y, sz in ((-R * .28, 0, (.5, R * .9, .04)), (R * .28, 0, (.5, R * .9, .04)), (0, 0, (R * .5, .5, .04)))]; [m.tube([(*(q + turn(np.array([[R * .7, 0]]), a_)[0]), z), (*(q + turn(np.array([[R * .8, 0]]), a_)[0]), z + 7.7)], .22, k['gy'], 5) for a_ in np.arange(6) * pi / 3]
    I_ = grow(O, -in_); clear_ = lambda p, w: all(abs(p[0] - q[0]) > x + w or abs(p[1] - q[1]) > y + w for q, x, y in busy) and all((I_[i] - I_[i - 1]) @ np.array([[0, 1], [-1, 0]]) @ (p - I_[i]) < -w for i in range(len(O)))      # inside the rails and beside the machine rooms
    y0 = c[1] - S_[1] * .33
    for j in range(2):      # cooling units in a row, each with a fan
        for x in np.arange(c[0] - S_[0] * .36, c[0] + S_[0] * .36, 3.3):
            p = np.array([x, y0 + j * 3.0])
            if clear_(p, 1.2) and r.random() < .85: m.box((*p, z + 1.15), (2.6, 2.2, 1.7), k['gy']); m.ngon(at(A.ring_xy(.85, 8) + p, z + 2.02), k['dk'])
    for x in np.arange(c[0] - S_[0] * .38, c[0] + S_[0] * .38, 2.3):      # solar panels on the sunny side
        p = np.array([x, c[1] + S_[1] * .34])
        if clear_(p, 1.0): m.box((*p, z + .75), (2.0, S_[1] * .15, .07), k['pv'], (radians(-14), 0, 0))
    for i in range(int(3 + s * .16)):
        p = inside(O, r, .74); w = (r.uniform(1.2, 3.2), r.uniform(1.2, 2.2), r.uniform(.8, 2.0))
        if clear_(p, 1.0): m.box((*p, z + w[2] / 2 + .25), w, k[r.choice(('gy', 'lou', 'wh'))], (0, 0, r.choice((0, pi / 2))))
    m.box((c[0], y0 + 5.0, z + .5), (S_[0] * .55, .5, .4), k['al']) if clear_(np.array([c[0], y0 + 5.0]), .5) else None; p = c + (S_[0] * .36, S_[1] * .12); m.box((*p, z + 1.4), (1.8, 2.6, 2.2), k['wh']); m.tube([(*p, z + 2.4), (*p, z + 4.4), (p[0] + s * .24, p[1] + s * .1, z + 5.6)], .17, k['wh'], 5)
def park(m, k, site, O, z, r, dens=1.0, trees=('tree_green', 'tree_olive', 'tree_green', 'palm'), flow=.12, pool=False):
    """Roof garden: soil, a paved part, a pergola, trees, bushes and flowers."""
    b = grow(O, -.4); m.ngon(at(b, z + .35), k['lawn']); m.grid(np.stack([at(O, z), at(O, z + .95), at(b, z + .95), at(b, z + .3)], 1), k['wh'], cu=True, smooth=False); S_ = O.max(0) - O.min(0); c = O.mean(0); w = np.array([S_[0] * .34, S_[1] * .30]); q = c + (S_[0] * .12, -S_[1] * .08); m.box((*q, z + .42), (*w, .16), k['tw']); area = S_[0] * S_[1]
    for j in range(int(w[0] / 1.2)): m.box((q[0] - w[0] / 2 + .6 + j * 1.2, q[1], z + 3.3), (.12, w[1], .22), k['tw'])
    p2, w2 = c - (S_[0] * .26, S_[1] * .06), np.array([S_[0] * .24, S_[1] * .34])
    if pool: m.box((*p2, z + .46), (*(w2 + 1.6), .24), k['tw']); m.box((*p2, z + .60), (*w2, .06), k['pool'])
    m.box((c[0] + S_[0] * .36, c[1] + S_[1] * .30, z + 1.7), (3.6, 3.0, 3.0), k['wh'])
    for sx in (-1, 1):
        for sy in (-1, 1): m.box((q[0] + sx * w[0] * .46, q[1] + sy * w[1] * .44, z + 1.8), (.16, .16, 3.0), k['al'])
    for i in range(min(16, int(4 + area / 75))):
        p = inside(O, r, .86); on = abs(p[0] - q[0]) < w[0] / 2 + 1 and abs(p[1] - q[1]) < w[1] / 2 + 1 or (pool and abs(p[0] - p2[0]) < w2[0] / 2 + .5 and abs(p[1] - p2[1]) < w2[1] / 2 + .5)
        if not on: life(m, k, r, p, z + .35, .45)
    for i in range(int(area / 26 * dens)):
        p = inside(O, r, .93); y = r.random(); on = (abs(p[0] - q[0]) < w[0] / 2 and abs(p[1] - q[1]) < w[1] / 2) or (pool and abs(p[0] - p2[0]) < w2[0] / 2 + .8 and abs(p[1] - p2[1]) < w2[1] / 2 + .8)
        if on: continue
        if y < .26: site.add(r.choice(trees), (*p, z + .3), r.uniform(.45, .85))
        else: site.add('bush' if r.random() > flow else r.choice(('bush_white', 'bush_magenta', 'bush_purple', 'bush_coral')), (*p, z + .3), r.uniform(.8, 1.6))
def edge_green(site, O, z, r, step, flow=.1, tree=.12, inn=.5, vine=.5, sc=1.0):
    """Planting along the edge of a balcony or terrace."""
    E = grow(O, -inn); L_ = np.linalg.norm(np.roll(E, -1, 0) - E, axis=1); s = np.r_[0, np.cumsum(L_)]; E2 = np.r_[E, E[:1]]; c = O.mean(0)
    for i in range(int(s[-1] / step)):
        q = (i + r.random()) * step; x, y = np.interp(q, s, E2[:, 0]), np.interp(q, s, E2[:, 1]); a = r.random()
        if a < tree: site.add(r.choice(('tree_olive', 'tree_green', 'cypress')), (x, y, z), r.uniform(.34, .60) * sc)
        elif a < .74: site.add('bush' if r.random() > flow else r.choice(('bush_white', 'bush_magenta', 'bush_purple', 'bush_gold')), (x, y, z), r.uniform(.6, 1.15) * sc)
        if r.random() < vine: d = np.array([x, y]) - c; site.add('vine', (x + d[0] / hypot(*d) * inn, y + d[1] / hypot(*d) * inn, z + .1), r.uniform(.45, 1.1) * sc, atan2(d[1], d[0]) - pi / 2)
def garden(m, k, site, r, A_, B_, z0, z1, det):
    """A garden two floors high cut into a tower: open to the air, planted along the edge, slim columns, a glass hall behind."""
    I_ = [q.mean(0) + (q - q.mean(0)) * (1 - 3.4 / (np.ptp(q, 0) / 2)) for q in (A_, B_)]; skin(m, np.array(I_), [z0, z1], k['clear'], 3.0, z1 - z0); m.ngon(at(grow(A_, .3), z0 + .06), k['lawn']); m.ngon(at(grow(B_, .3), z1 - .3), k['tw'], up=False); ledge(m, A_, z0 + .40, .55, .80, k['wh'], .3); ledge(m, B_, z1 + .30, .55, .80, k['wh'], .3); E = grow(A_, -.6); E = np.r_[E, E[:1]]; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(E, axis=0), axis=1))]; n = max(4, round(s[-1] / 7.5))
    for q in (np.arange(n) + .5) / n * s[-1]: m.box((np.interp(q, s, E[:, 0]), np.interp(q, s, E[:, 1]), (z0 + z1) / 2), (.42, .42, z1 - z0), k['wh'])
    edge_green(site, A_, z0 + .3, r, 1.7 if det else 2.9, .22, .42, 1.3, .5, 1.25)
def sail(m, k, O, z, lo, hi, az, gl):
    """The glass skin runs on above the roof as a screen that is cut at a slant."""
    q = O @ (cos(az), sin(az)); h = lo + (hi - lo) * ((q - q.min()) / np.ptp(q)) ** 1.25; I_ = grow(O, -.6); P = np.r_[O, O[:1]]; H_ = np.r_[h, h[:1]]; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; s0 = s; s = s * max(1, round(s[-1] / 1.5)) * 1.5 / s[-1]
    m.grid(np.stack([np.c_[P, 0 * H_ + z], np.c_[P, z + H_]], 1), k[gl], uv=np.stack([np.c_[s, 0 * s], np.c_[s, H_]], 1), smooth=False); m.grid(np.stack([np.c_[I_, z + h - .3], np.c_[I_, 0 * h + z]], 1), k['al'], cu=True, smooth=False)
    a, b = grow(O, .5), grow(O, -.9); m.grid(np.stack([np.c_[a, z + h - .5], np.c_[a, z + h + .3], np.c_[b, z + h + .3], np.c_[b, z + h - .5]], 1), k['wh'], cu=True, smooth=False)
    for x in np.arange(0, s0[-1] - 1, 3.0): i = min(int(np.searchsorted(s0, x, 'right')) - 1, len(O) - 1); e = P[i + 1] - P[i]; y = float(np.interp(x, s0, H_)); m.box((np.interp(x, s0, P[:, 0]), np.interp(x, s0, P[:, 1]), z + y / 2), (.12, .9, y), k['wh'], (0, 0, atan2(e[1], e[0])))
    o = grow(O, .5); o = np.r_[o, o[:1]]
    for j in range(1, int(hi / 3.9) + 1):       # the floor lines of the tower go on as far as the screen reaches
        y = z + j * 3.9; g = np.flatnonzero((H_[:-1] > j * 3.9 + .4) & (H_[1:] > j * 3.9 + .4)); V = np.stack([np.stack([np.c_[P[g], 0 * g + y - .16], np.c_[P[g + 1], 0 * g + y - .16], np.c_[o[g + 1], 0 * g + y - .16], np.c_[o[g], 0 * g + y - .16]], 1)[:, ::-1], np.stack([np.c_[o[g], 0 * g + y - .16], np.c_[o[g + 1], 0 * g + y - .16], np.c_[o[g + 1], 0 * g + y], np.c_[o[g], 0 * g + y]], 1), np.stack([np.c_[o[g], 0 * g + y], np.c_[o[g + 1], 0 * g + y], np.c_[P[g + 1], 0 * g + y], np.c_[P[g], 0 * g + y]], 1)]).reshape(-1, 3)
        if len(g): m.raw(V, np.arange(len(V)).reshape(-1, 4), k['wh'], None, False)
def halo(m, k, site, c, R, z, r, up, det):
    """A planted white ring that floats over a round roof on slim columns."""
    c = np.array(c, float); z += up; m.revolve([(R * .72, z), (R * 1.16, z + .15), (R * 1.20, z + .55), (R * 1.16, z + .95), (R * .72, z + 1.0), (R * .72, z)], k['wh'], (*c, 0), 40, smooth=False); m.revolve([(R * 1.12, z + 1.03), (R * .76, z + 1.03)], k['lawn'], (*c, 0), 40, smooth=False)
    for i in range(10): d = np.array([cos(i * pi / 5), sin(i * pi / 5)]); m.tube([(*(c + d * R * .92), z - up), (*(c + d * R * .99), z + .3)], .17, k['wh'], 5)
    edge_green(site, A.ring_xy(R * 1.12, 24) + c, z + 1.0, r, 1.5 if det else 2.8, .22, .16, .9, .4, 1.0)
def body(m, k, F, z0, z1, gl, fh=3.9, bay=1.5, edge=(.08, .14, 'al'), fin=None, det=1, mech=(), step=1, green=(), site=None, r=None):
    """Glass skin through the outlines F(z), with a thin line at each floor and optional fins. green: floors where a garden two floors high is cut into the tower. Returns floor heights and outlines."""
    nf = max(1, round((z1 - z0) / fh)); zz = np.linspace(z0, z1, nf + 1); O = np.array([F(z) for z in zz]); a = 0; runs = []
    for g in (*green, None): runs.append((a, nf if g is None else g)); a = g + 2 if g is not None else 0
    for a, b in runs: skin(m, O[a:b + 1], zz[a:b + 1], k[gl], bay, fh, a * fh)
    if edge:
        for i in range(1, nf + 1, step if det else max(2, step)):
            if i - 1 not in green: ledge(m, O[i], zz[i] + .02, *((edge[0], edge[1]) if det else (edge[0] + .10, edge[1] * 1.9)), k[edge[2]])
    if fin and det: [fins(m, O[a:b + 1], zz[a:b + 1], k[fin[3]], fin[0], fin[1], fin[2]) for a, b in runs]
    for g in green: garden(m, k, site, r, O[g], O[g + 2], zz[g], zz[g + 2], det)
    for i in mech:      # a floor for machines, behind louvres
        if i < nf: skin(m, np.array([grow(O[i], .05), grow(O[i + 1], .05)]), [zz[i], zz[i + 1]], k['lou'], 1.5, 3.9); fins(m, [grow(O[i], .05), grow(O[i + 1], .05)], [zz[i], zz[i + 1]], k['gy'], .5, .12, .05) if det else None
    return zz, O
NAMES = ('m_wave', 'm_forest', 'm_glass', 'm_twist', 'm_shift', 'm_bridge', 'm_lattice', 'm_step', 'm_tubes', 'm_gate', 'm_blockA', 'm_blockB', 'm_taper', 'm_fold')
R_ = dict(m_wave=24, m_forest=22, m_glass=25, m_twist=22, m_shift=26, m_bridge=32, m_lattice=22, m_step=38, m_tubes=25, m_gate=26, m_blockA=33, m_blockB=30, m_taper=22, m_fold=27)
H = dict(m_wave=205, m_forest=120, m_glass=244, m_twist=262, m_shift=186, m_bridge=160, m_lattice=222, m_step=74, m_tubes=232, m_gate=286, m_blockA=46, m_blockB=58, m_taper=300, m_fold=172)
NEW = ('n_slab', 'n_grid', 'n_pier', 'n_fin', 'n_brick', 'n_curve', 'n_leaf', 'n_wing', 'n_loft', 'n_sky'); FINE = ('m_forest', 'm_step', 'm_wave', 'm_shift', 'n_leaf')      # these come within 230 m of the lens
H_NEW, R_NEW = dict(n_slab=92, n_grid=139, n_pier=172, n_fin=214, n_brick=78, n_curve=60, n_leaf=151, n_wing=111, n_loft=100, n_sky=284), dict(n_slab=25, n_grid=24, n_pier=25, n_fin=20, n_brick=20, n_curve=33, n_leaf=24, n_wing=22, n_loft=18, n_sky=23)
LIKE = dict(n_slab=.5, n_grid=.6, n_pier=.5, n_fin=1.3, n_brick=.6, n_curve=.5, n_leaf=.8, n_wing=1.0, n_loft=.9, n_sky=1.5, m_lattice=1.0, g_leaf=.001, g_blade=.001, g_spiral=.35, m_tubes=.9, m_gate=.22, m_twist=1.3, m_step=2.5, m_forest=2.2, m_wave=2.0, g_stack=.2)
def towers(k, det=1):
    """Fourteen buildings. Base at z=0."""
    out = []; sfx = '' if det else '_far'; I = np.interp
    def start(seed): return Mesh(), A.Site(), random.Random(seed)
    def end(nm, m, site): c = hidden(nm + sfx); m.make(nm, c); site.flush(c, k['plants'], nm + sfx, bake_='mid' if det and nm in FINE else 'low'); out.append(c); print('INFO', nm + sfx, sum(len(o.data.polygons) for o in c.objects if o.type == 'MESH'))
    def podium(m, site, r, O, h, gl='clear', gr=5.0):
        """Tall glass entrance floors with a planted roof."""
        G = grow(O, gr); zz, _ = body(m, k, lambda z: G, 0, h, gl, 5.6, 3.0, (1.2, .35, 'wh'), None, det); m.ngon(at(grow(G, 1.0), h + .04), k['lawn']); edge_green(site, grow(G, .6), h, r, 2.2 if det else 5, .25, .22, 1.4, .3, 1.2)
    # 1. white floor slabs that swell and shrink like water
    m, site, r = start(1); B = rr(34, 28, 5, 5, 9 if det else 5); podium(m, site, r, B, 11.2); an = np.arctan2(B[:, 1], B[:, 0]); nf = 50; zz = 11.2 + np.arange(nf + 1) * 3.9; F = lambda z: B; body(m, k, F, 11.2, zz[-1], 'clear', 3.9, 3.0, None, None, det, (24,))
    for i in range(1, nf + 1):
        z = zz[i]; o = 1.5 + 1.25 * np.sin(an * 2 + z * .045 + 1.3) * np.sin(z * .031 + an) + .65 * np.sin(an * 5 - z * .09); o = np.clip(o, .35, 3.6); G = grow(B, o); ledge(m, B, z, o, .24, k['wh'])
        if det: rail(m, k, grow(B, o - .12), z)
        if r.random() < .5: edge_green(site, G, z, r, 11 if det else 26, .1, .05, .7, .3, .8)
    tech(m, k, B, zz[-1], r, site=site); end(NAMES[0], m, site)
    # 2. forest tower: deep balconies in a changing rhythm, full of trees
    m, site, r = start(2); B = rr(27, 22, 1.2, 3); podium(m, site, r, B, 9); zz, O = body(m, k, lambda z: B, 9, 9 + 28 * 3.9, 'dark', 3.9, 1.5, (.12, .3, 'wh'), None, det)
    for i in range(1, 28):
        for sd in range(4):
            for q in range(3):
                if r.random() < .30: continue
                w, d = (27, 22) if sd % 2 == 0 else (22, 27); ln = r.uniform(5.5, 9.5); c = (q - 1) * w / 3 + r.uniform(-1.4, 1.4); c = min(max(c, -w / 2 + ln / 2 - 1.2), w / 2 - ln / 2 + 1.2); dp = r.uniform(2.2, 3.3); a = sd * pi / 2; pt = lambda x, y: (x * cos(a) + y * sin(a), x * sin(a) - y * cos(a)); y0 = d / 2 + dp / 2; z = zz[i]
                m.box((*pt(c, y0), z - .1), (ln, dp, .26), k['wh'], (0, 0, a)); m.box((*pt(c, y0 + dp / 2 - .1), z + .5), (ln, .14, 1.0), k['wh'], (0, 0, a)); [m.box((*pt(c + s_ * (ln / 2 - .07), y0), z + .5), (.14, dp, 1.0), k['wh'], (0, 0, a)) for s_ in (-1, 1)]
                for j in range(int(ln / (1.5 if det else 3))): p = pt(c + r.uniform(-ln / 2 + .4, ln / 2 - .4), y0 + dp / 2 - r.uniform(.4, .9)); y = r.random(); site.add(r.choice(('tree_green', 'tree_olive', 'tree_green', 'cypress')) if y < .34 else 'bush' if y < .9 else 'bush_white', (*p, z + .7), r.uniform(.34, .52) if y < .34 else r.uniform(.7, 1.3))
                if det and r.random() < .34: life(m, k, r, pt(c + r.uniform(-ln / 2 + 1.3, ln / 2 - 1.3), y0 - .1), z + .02, .5, 1.1)
                if r.random() < .45: p = pt(c + r.uniform(-ln / 2 + .5, ln / 2 - .5), y0 + dp / 2); site.add('vine', (*p, z + 1.0), r.uniform(.5, 1.0), a - pi)
    park(m, k, site, B, zz[-1], r, 1.6); end(NAMES[1], m, site)
    # 3. tall glass tower with cut corners and steel fins
    m, site, r = start(3); f3 = lambda z: grow(rr(40, 27, 5.5, 2, 1), -1.8 * (z / 236) ** 2 * 1.6); podium(m, site, r, f3(0), 11.2, 'clear', 4); zz, O = body(m, k, f3, 11.2, 11.2 + 58 * 3.9, 'blue', 3.9, 1.5, (.05, .10, 'al'), (1.5, .24, .055, 'al'), det, (57,), green=(18, 38), site=site, r=r); tech(m, k, O[-1], zz[-1], r, 4.0, pad=True, site=site); end(NAMES[2], m, site)
    # 4. a tower that turns as it climbs
    m, site, r = start(4); f4 = lambda z: turn(rr(30 - z * .018, 30 - z * .018, 6, 5, 4), z / 250 * 1.45); podium(m, site, r, f4(0), 9, 'clear', 6); zz, O = body(m, k, f4, 9, 9 + 64 * 3.9, 'sea', 3.9, 1.5, (.55, .16, 'wh'), (3.0, .5, .10, 'wh'), det, (63,), green=(20, 42), site=site, r=r); tech(m, k, O[-1], zz[-1], r, site=site); sail(m, k, O[-1], zz[-1], 3.2, 25, .9, 'sea'); end(NAMES[3], m, site)
    # 5. stacked blocks that slide past each other, with gardens on the steps
    m, site, r = start(5); z = 0
    for i, (w, d, h, x, y, g, fn) in enumerate(((40, 34, 10, 0, 0, 'bronze', 'bz'), (34, 30, 10, 3, -2, 'bronze', 'bz'), (36, 24, 12, -3, 3, 'clear', 'wh'), (28, 28, 13, 2, 0, 'bronze', 'bz'))):
        B = turn(rr(w, d, .8, 2), 0, (x, y)); i and m.ngon(at(B, z + .02), k['tw'], up=False); zz, O = body(m, k, lambda z: B, z, z + h * 3.9, g, 3.9, 1.5 if g == 'bronze' else 3.0, (.14, .22, fn), (1.5 if g == 'bronze' else 3.0, .42, .09, fn), det); z = zz[-1]
        if i < 3: m.ngon(at(B, z + .1), k['lawn']); edge_green(site, B, z + .1, r, 1.3 if det else 3, .15, .22, 1.3, .55, 1.1); rail(m, k, grow(B, -.25), z + .1) if det else None; C_ = turn(rr(w - 14, d - 14, .8, 2), 0, (x, y)); skin(m, np.array([C_, C_]), [z, z + 5.2], k['clear'], 3.0, 3.9); [life(m, k, r, p, z + .1, .5) for p in along(B, 3.2, 8, r)]; z += 5.2; ledge(m, B, z + .3, .3, .6, k['wh'], 12)
    tech(m, k, B, z, r, site=site); end(NAMES[4], m, site)
    # 6. two slabs joined by garden bridges
    m, site, r = start(6)
    for x, h, g in ((-15, 40, 'p_white'), (15, 35, 'blue')):
        B = turn(rr(13, 48, 1.0, 2), 0, (x, 4 if x < 0 else -4)); f_ = 3.6 if g[0] == 'p' else 3.9; zz, O = body(m, k, lambda z: B, 0, h * f_, g, f_, 3.2 if g[0] == 'p' else 1.5, (.10, .16, 'wh') if g[0] != 'p' else None, (1.5, .2, .06, 'al') if g[0] != 'p' else None, det); park(m, k, site, B, zz[-1], r, 1.3)
        if g[0] == 'p' and det:
            for i in range(2, h, 1):
                for sd in (-1, 1):
                    if r.random() < .55: y = r.uniform(-17, 25) + (0 if x < 0 else -8); m.box((x + sd * 7.4, y, i * f_ + .05), (1.8, 6, .22), k['wh']); m.box((x + sd * 8.2, y, i * f_ + .65), (.05, 6, 1.0), k['cg'])
    for z, y in ((39, -6), (82, 8), (121, -2)): B = turn(rr(20, 11, .5, 2), 0, (0, y)); body(m, k, lambda q: B, z, z + 7.8, 'clear', 3.9, 3.0, (.3, .4, 'wh'), None, det); m.ngon(at(B, z), k['tw'], up=False); m.ngon(at(B, z + 7.85), k['lawn']); edge_green(site, B, z + 7.9, r, 1.4, .3, .25, 1.0, .6)
    end(NAMES[5], m, site)
    # 7. white lattice round clear glass, cut at a slant
    m, site, r = start(7); f7 = lambda z: A.ring_xy(I(z, [0, 110, 216], [16.5, 19.0, 13.0]), 48, .86); podium(m, site, r, f7(0), 9); zz, O = body(m, k, f7, 9, 9 + 54 * 3.9, 'clear', 3.9, 3.0, (.12, .16, 'al'), None, det, (53,), green=(17, 35), site=site, r=r); T_ = 10
    for sg in (-1, 1):
        for j in range(T_):
            u = np.linspace(0, 1, 60 if det else 26); z = 2 + u * 226; a = j * 2 * pi / T_ + sg * u * 3.0; R = np.array([I(q, [0, 110, 216, 230], [16.5, 19.0, 13.0, 12.0]) for q in z]) + .55; m.tube(np.stack([R * np.cos(a), R * np.sin(a) * .86, z], 1), .42 - u * .14, k['wh'], 6 if det else 4)
    tech(m, k, O[-1], zz[-1], r, site=site); end(NAMES[6], m, site)
    # 8. stepped mid-rise with gardens on every step
    m, site, r = start(8); z = 0
    for i, (w, d, y) in enumerate(((66, 44, 0), (62, 38, 2), (56, 32, 4), (48, 27, 5.5), (40, 22, 7), (30, 18, 8))):
        B = turn(rr(w, d, 5, 5), 0, (i * 1.5, y)); g = 'clear' if i % 2 == 0 else 'blue'; zz, O = body(m, k, lambda q: B, z, z + 11.7, g, 3.9, 3.0 if i % 2 == 0 else 1.5, (.9, .26, 'wh'), None, det); z = zz[-1]
        if det: [rail(m, k, grow(B, .8), q) for q in zz[1:]]
        if i < 5: [life(m, k, r, p, z + .12, .5) for p in along(B, 1.5, 6.5 if det else 13, r)]; m.ngon(at(grow(B, .7), z + .12), k['lawn']); [edge_green(site, grow(B, o), z + .1, r, 1.5 if det else 4, .22, .24, .8, .6 * (o == 0), 1.2) for o in (0, -2.2)]
    park(m, k, site, B, z, r, 1.5); end(NAMES[7], m, site)
    # 9. three round towers grown together
    m, site, r = start(9); podium(m, site, r, rr(40, 36, 12, 8), 11.2, 'clear', 1)
    for x, y, R, nf, g in ((-9, -4, 11.5, 40, 'blue'), (9, -5, 10.5, 49, 'dark'), (0, 9, 12, 56, 'blue')): B = A.ring_xy(R, 36) + (x, y); zz, O = body(m, k, lambda z: B, 11.2, 11.2 + nf * 3.9, g, 3.9, 1.5, (.06, .12, 'al'), (1.5, .5, .10, 'wh'), det, green=(nf // 2,), site=site, r=r); tech(m, k, B, zz[-1], r, 0, False, site=site); halo(m, k, site, (x, y), R, zz[-1], r, 7.0, det)
    end(NAMES[8], m, site)
    # 10. slim tapering tower with an opening near the top
    m, site, r = start(10); W10 = lambda z: 42 - 14 * (z / 286); D10 = lambda z: 26 - 13 * (z / 286) ** 1.3; f10 = lambda z: rr(W10(z), D10(z), 2.4, 3); podium(m, site, r, f10(0), 11.2, 'clear', 4); zz, O = body(m, k, f10, 11.2, 238, 'blue', 3.9, 1.5, (.05, .10, 'al'), (1.5, .2, .06, 'al'), det, green=(18, 38), site=site, r=r); z = 238
    m.ngon(at(f10(238), 238.1), k['wh'])
    for sd in (-1, 1): G10 = lambda z: turn(rr(W10(z) * .24, D10(z), 1.2, 3), 0, (sd * W10(z) * .38, 0)); body(m, k, G10, 238, 266, 'blue', 3.9, 1.5, (.05, .10, 'al'), None, det)
    m.ngon(at(f10(266), 265.9), k['wh'], up=False); zz, O = body(m, k, f10, 266, 281.6, 'blue', 3.9, 1.5, (.05, .10, 'al'), None, det); tech(m, k, O[-1], zz[-1], r, 3, site=site); end(NAMES[9], m, site)
    # 11 and 12. city blocks round a courtyard
    for nm, seed, w, d, t_, hs, gs in ((NAMES[10], 11, 58, 50, 13, (11, 9, 12, 7), ('p_stone', 'p_clay', 'p_white', 'p_wood')), (NAMES[11], 12, 52, 44, 13, (15, 9, 11, 13), ('p_clay', 'p_grey', 'p_wood', 'p_white'))):
        m, site, r = start(seed)
        for i, (cx, cy, sx, sy) in enumerate(((0, -d / 2 + t_ / 2, w, t_), (w / 2 - t_ / 2, 0, t_, d - 2 * t_), (0, d / 2 - t_ / 2, w, t_), (-w / 2 + t_ / 2, 0, t_, d - 2 * t_))):
            B = turn(rr(sx, sy, .3, 2), 0, (cx, cy)); g = gs[i]; bay = {'p_white': 3.2, 'p_clay': 2.8, 'p_stone': 3.0, 'p_wood': 3.6, 'p_grey': 2.6}[g]; zz, O = body(m, k, lambda z: B, 0, hs[i] * 3.6, g, 3.6, bay, None, None, det)
            (park(m, k, site, B, zz[-1], r, 1.6) if i % 3 != 1 else tech(m, k, B, zz[-1], r, 0, False, site=site)); ledge(m, B, 4.2, .5, .3, k['wh'])
            for f in range(2, hs[i]):
                for sd in range(4):
                    if r.random() < .5: continue
                    a, b = B[(sd * 2 + 1) % 8], B[(sd * 2 + 2) % 8]; ln = hypot(*(b - a)); e = (b - a) / ln; n_ = np.array([e[1], -e[0]]); q = r.uniform(.2, .8) * ln; bw = min(r.choice((3.2, 5.6, 7.2)), ln * .5); p = a + e * q + n_ * .8; m.box((*p, f * 3.6 + .05), (bw, 1.6, .2), k['wh'], (0, 0, atan2(e[1], e[0]))); p2 = a + e * q + n_ * 1.55
                    m.box((*p2, f * 3.6 + .65), (bw, .05, 1.0), k['cg' if r.random() < .6 else 'dk'], (0, 0, atan2(e[1], e[0])))
                    if r.random() < .5: site.add(r.choice(('bush', 'bush', 'bush_white')), (*(p2 - n_ * .4), f * 3.6 + .15), r.uniform(.4, .8))
        C_ = rr(w - 2 * t_, d - 2 * t_, 1, 2); m.ngon(at(C_, .2), k['lawn']); [site.add(r.choice(('tree_green', 'tree_green', 'tree_jaca', 'bush', 'bush')), (*inside(C_, r, .85), .2), r.uniform(.7, 1.1)) for i in range(16)]; end(nm, m, site)
    # 13. needle: eight sided glass that narrows to a lantern
    m, site, r = start(13); f13 = lambda z: rr(I(z, [0, 60, 292], [34, 33, 12]), I(z, [0, 60, 292], [34, 33, 12]), I(z, [0, 292], [4, 3.5]), 2, 1); podium(m, site, r, f13(0), 11.2, 'clear', 5); zz, O = body(m, k, f13, 11.2, 11.2 + 70 * 3.9, 'sea', 3.9, 1.5, (.05, .10, 'al'), (1.5, .22, .06, 'al'), det, green=(22, 45), site=site, r=r); tech(m, k, O[-1], zz[-1], r, 9, site=site); m.tube([(0, 0, 284), (0, 0, 322)], (.45, .08), k['al'], 6); end(NAMES[12], m, site)
    # 14. folded slab with loggias and hanging gardens
    m, site, r = start(14); B = np.array([(-23, -9), (-8, -13), (8, -9), (23, -13), (23, 9), (8, 13), (-8, 9), (-23, 13)], float); podium(m, site, r, B, 9, 'clear', 3); zz, O = body(m, k, lambda z: B, 9, 9 + 41 * 3.9, 'blue', 3.9, 1.5, None, None, det, (20,))
    for i in range(1, 42):
        z = zz[i]; o = 1.7 if i % 7 else 3.2; ledge(m, B, z, o, .28, k['wh'], 0, k['wh'])
        if det: rail(m, k, grow(B, o - .12), z)
        if i % 7 == 0: edge_green(site, grow(B, o), z, r, 1.2 if det else 3, .2, .20, .8, .7, 1.1); [life(m, k, r, p, z, .5, 1.1) for p in (along(grow(B, o), 1.7, 7, r) if det else ())]
        elif r.random() < .5: edge_green(site, grow(B, o), z, r, 9 if det else 20, .1, .02, .5, .4, .8)
    if det: fins(m, [grow(B, 1.72)] * 2, [9, zz[-1]], k['wh'], 6.0, .12, .35)
    park(m, k, site, B, zz[-1], r, 1.6); end(NAMES[13], m, site)
    more(k, det, start, end, podium); return out
def more(k, det, start, end, podium):
    """Calm buildings that fill the city between the special ones: flats, offices, a stone tower, and the leaf tower that stands by the canal."""
    up = lambda a, b, c, e, h: ([*a, h], [*b, h], [*c, h], [*e, h])
    def balc(m, site, r, a, b, z, dp, solid, green):
        """Balcony between two points on the facade."""
        e = (b - a) / hypot(*(b - a)); n = np.array([e[1], -e[0]]); q = [a, a + n * dp, b + n * dp, b]; lo = [(*p, z) for p in q]; hi = [(*p, z + (1.05 if solid else .20)) for p in q]; m.raw(lo + hi, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 2, 1, 0), (4, 5, 6, 7)] if not solid else [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 2, 1, 0)], k['wh'], None, False)
        if not solid: m.raw([(*p, z + .2) for p in q] + [(*p, z + 1.25) for p in q], [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6)] if det else [(1, 2, 6, 5)], k['cg'], None, False)
        for _ in range(green): p = a + (b - a) * r.uniform(.08, .92) + n * dp * .62; site.add(r.choice(('bush', 'bush', 'bush', 'tree_olive', 'bush_white', 'bush_coral')), (*p, z + .25), r.uniform(.45, .8))
    # flats: a long white slab, balconies that wander from floor to floor, walls between the flats, end walls with a glazed stair and a hanging garden
    for nm, seed, wall, bay, nb, nf in ((NEW[0], 21, 'p_white', 3.2, 5, 23), (NEW[7], 28, 'p_stone', 3.0, 4, 28)):
        m, site, r = start(seed); ln = nb * 8.32 + 4.4; B = rr(ln, 15, .4, 2); podium(m, site, r, B, 6.0, 'clear', 3.0); fh = 3.6; z0 = 6.0; z1 = z0 + nf * fh; body(m, k, lambda z: B, z0, z1, wall, fh, bay, None, None, det)
        for sd in (-1, 1):
            for x in (np.arange(nb + 1) - nb / 2) * 8.32: m.box((x, sd * 8.35, (z0 + z1) / 2), (.26, 1.75, z1 - z0), k['wh'])
            X = sd * ln / 2; m.box((X + sd * .2, 0, (z0 + z1) / 2 + .6), (.40, 15.4, z1 - z0 + 1.2), k['wh']); q = [(X + sd * .46, y) for y in ((-3.9, -.9) if sd > 0 else (-.9, -3.9))]; m.raw([(*q[0], z0), (*q[1], z0), (*q[1], z1), (*q[0], z1)], [(0, 1, 2, 3)], k['clear'], np.array([[(0, 0), (3, 0), (3, z1 - z0), (0, z1 - z0)]]), False); [m.box((X + sd * .5, y, (z0 + z1) / 2), (.34, .22, z1 - z0), k['wh']) for y in (-4.0, -.8)]
            m.box((X + sd * .45, 3.4, (z0 + z1) / 2 + 1), (.14, 4.0, z1 - z0 - 4), k['lawn']); [site.add('vine', (X + sd * .5, 3.4 + r.uniform(-1.1, 1.1), z), r.uniform(.9, 1.35), -sd * pi / 2) for z in np.arange(z0 + 7, z1 + 1, 2.6 if det else 5.0)]
            for f in range(nf):
                for i in range(nb):
                    x0 = (i - nb / 2) * 8.32 + .2; w = ((7.9, 4.6, 7.9, 3.4) if nb == 5 else (7.9, 7.9, 5.4, 7.9))[(f // 2 + i * 3 + (sd > 0)) % 4]; x = x0 + (0 if (f // 3 + i) % 2 else 7.9 - w); a, b = np.array([x, -7.5 * 1.0]), np.array([x + w, -7.5]); (a, b) = (a, b) if sd < 0 else (np.array([x + w, 7.5]), np.array([x, 7.5])); balc(m, site, r, a, b, z0 + f * fh - .08, 1.6, (f + i * 2) % 5 < 2, (r.random() < .8) + (r.random() < .4) if det else r.random() < .5)
        park(m, k, site, B, z1, r, 1.2, pool=True); end(nm, m, site)
    # offices: a deep white grid two floors high in front of dark glass, with gardens in some of the openings. The grid ends in an open frame round a roof garden
    m, site, r = start(22); w = 34.0; B = rr(w, w, .3, 2); I_ = rr(w - 2.6, w - 2.6, .3, 2); podium(m, site, r, B, 8.4, 'clear', 2.0); nf = 32; z0 = 8.4; z1 = z0 + nf * 3.9; body(m, k, lambda z: I_, z0, z1, 'dark', 3.9, 1.5, (.05, .10, 'al'), None, det, green=(14,), site=site, r=r); n = 8; st_ = w / n
    for sd in range(4):
        P = lambda x, y: (x * cos(sd * pi / 2) - y * sin(sd * pi / 2), x * sin(sd * pi / 2) + y * cos(sd * pi / 2))
        for i in range(n + 1): m.box((*P(-w / 2 + i * st_, -w / 2 + .55), (z0 + z1) / 2 + 2.4), (.62 if i % n else .9, 1.25, z1 - z0 + 4.8), k['wh'], (0, 0, sd * pi / 2)) if i < n else None
        for q in (*(z0 + np.arange(nf // 2 + 1) * 7.8), z1 + 4.9): m.box((*P(0, -w / 2 + .62), q), (w, 1.25, .62), k['wh'], (0, 0, sd * pi / 2))
        for i in range(n):
            for j in range(nf // 2):
                if r.random() < .13 or ((i + j * 2 + sd * 3) % 11 == 0 and j > 1): x = -w / 2 + (i + .5) * st_; [site.add(t_, (*P(x + q, -w / 2 + .75), z0 + j * 7.8 + .3), sc) for t_, q, sc in ((r.choice(('tree_olive', 'tree_green')), r.uniform(-.8, .8), r.uniform(.50, .66)), ('bush', -1.2, .9), (r.choice(('bush', 'bush_white', 'bush_coral')), 1.2, .8))[:3 if det else 1]]
    park(m, k, site, grow(B, -1.3), z1 + .3, r, 1.7, pool=True); end(NEW[1], m, site)
    # a terracotta tower that steps back three times: close uprights, strong and slim ones in turn, metal panels between the windows, a garden on each step, a light crown
    m, site, r = start(23); z = 0; tiers = ((42, 33, 46), (36, 28, 58), (29, 22, 38), (21, 16, 20))
    for i, (w, d, h) in enumerate(tiers):
        B = rr(w, d, .5, 2); nf = round(h / 3.8); zz = z + np.arange(nf + 1) * 3.8; I_ = grow(B, -.75); skin(m, np.array([I_] * (nf + 1)), zz, k['dark'], 1.5, 3.9); z1 = zz[-1]; [ledge(m, I_, q + .30, .26, 1.25, k['sp']) for q in zz[1:]]
        for sd, (a_, l_, o_) in enumerate(((0, w, d), (pi / 2, d, w), (pi, w, d), (1.5 * pi, d, w))):
            K = max(4, round(l_ / 3.3)); xs = np.linspace(-l_ / 2 + .45, l_ / 2 - .45, 2 * K + 1)
            for j, q in enumerate(xs): b_ = j % 2 == 0; up_ = (1.6 if i < 3 else 5.4) if b_ else (.7 if i < 3 else 4.2); p = turn(np.array([[q, -o_ / 2 + (.45 if b_ else .58)]]), a_)[0]; m.box((*p, (z + z1 + up_) / 2), ((.86, 1.05) if b_ else (.34, .66)) + (z1 - z + up_,), k['p_tc'], (0, 0, a_))
        ledge(m, grow(B, -.2), z1 + .9, .42, .9, k['p_tc'], 1.6)
        if i == 3: ledge(m, grow(B, -.45), z1 + 6.1, .55, 1.1, k['p_tc'], .75)      # the uprights of the crown carry a ring
        if i < 3: m.ngon(at(grow(B, -.6), z1 + .1), k['lawn']); edge_green(site, grow(B, -1.0), z1 + .1, r, 1.25 if det else 2.4, .16, .36, .8, .5, 1.35)
        z = z1
    tech(m, k, grow(B, -1.2), z, r, 0, True); m.tube([(0, 0, z + 6), (0, 0, z + 21)], (.35, .06), k['al'], 6); end(NEW[2], m, site)
    # slim oval tower: white blades from top to bottom that grow and shrink in slow waves, and stand round a garden on the roof
    m, site, r = start(24); f4 = lambda z: A.ring_xy(I_n(z, [0, 90, 214], [16.5, 17.2, 13.6]), 48 if det else 28, .70); I_n = np.interp; podium(m, site, r, f4(0), 11.2, 'clear', 4.5); nf = 51; zz, O = body(m, k, f4, 11.2, 11.2 + nf * 3.9, 'sea', 3.9, 1.5, (.06, .10, 'al'), None, det, green=(17, 34), site=site, r=r); K = 46 if det else 30; Z = np.linspace(11.2, zz[-1] + 8, 40 if det else 14)
    for i in range(K):
        a = i * 2 * pi / K; R = np.array([I_n(q, [0, 90, 214], [16.5, 17.2, 13.6]) for q in Z]); out_ = .40 + .62 * (.5 + .5 * np.sin(a * 3 + Z * .040)) ** 1.5; n_ = np.array([cos(a) * .70, sin(a)]); n_ /= hypot(*n_); t_ = np.array([-n_[1], n_[0]]); p = np.stack([R * cos(a), R * sin(a) * .70], 1); V_ = [np.c_[p + t_ * sx * .11 + n_ * np.c_[o_], Z] for sx, o_ in ((-1, 0 * out_), (-1, out_), (1, out_), (1, 0 * out_))]; m.grid(np.stack(V_, 1), k['wh'], smooth=False)
    park(m, k, site, grow(O[-1], -.3), zz[-1], r, 1.5); end(NEW[3], m, site)
    # brick flats: open corners with plants, white lines every third floor, a garden on the roof
    for nm, seed, wall, bay, w, c_, nf in ((NEW[4], 25, 'p_clay', 2.8, 25.0, 4.4, 20), (NEW[8], 29, 'p_white', 3.2, 22.0, 5.2, 25)):
        m, site, r = start(seed); h_ = w / 2; B = np.array([(h_ - c_, -h_), (h_ - c_, -h_ + c_), (h_, -h_ + c_), (h_, h_ - c_), (h_ - c_, h_ - c_), (h_ - c_, h_), (-h_ + c_, h_), (-h_ + c_, h_ - c_), (-h_, h_ - c_), (-h_, -h_ + c_), (-h_ + c_, -h_ + c_), (-h_ + c_, -h_)], float); podium(m, site, r, rr(w, w, 1, 2), 5.6, 'clear', 2.2); z0 = 5.6; z1 = z0 + nf * 3.6; body(m, k, lambda z: B, z0, z1, wall, 3.6, bay, None, None, det)
        for f in range(nf):
            z = z0 + f * 3.6
            for sx, sy in ((1, 1), (1, -1), (-1, -1), (-1, 1)):
                q = np.array([(h_ - c_, h_ - c_), (h_ + .3, h_ - c_), (h_ + .3, h_ + .3), (h_ - c_, h_ + .3)]) * (sx, sy); q = q if sx * sy > 0 else q[::-1]; m.ngon(at(q, z + .1), k['wh']); m.ngon(at(q, z - .12), k['wh'], up=False); e = [q[i] for i in range(4)]; o_ = [(i, (i + 1) % 4) for i in range(4) if max(abs(q[i] + q[(i + 1) % 4])) > w + .2]; [m.raw([(*q[a], z - .12), (*q[b], z - .12), (*q[b], z + .1), (*q[a], z + .1)], [(0, 1, 2, 3)], k['wh'], None, False) or m.raw([(*q[a], z + .1), (*q[b], z + .1), (*q[b], z + 1.15), (*q[a], z + 1.15)], [(0, 1, 2, 3)], k['cg'], None, False) for a, b in o_]
                if r.random() < (.85 if det else .55): site.add(r.choice(('tree_olive', 'bush', 'bush', 'bush_magenta', 'tree_green')), (sx * (h_ - .7), sy * (h_ - .7), z + .15), r.uniform(.42, .62))
            if f % 3 == 0 and f: ledge(m, B, z + .15, .12, .3, k['wh'])
        m.ngon(at(rr(w + .6, w + .6, .3, 2), z1 - .1), k['wh'], up=False); park(m, k, site, rr(w + .6, w + .6, .3, 2), z1, r, 1.5); end(nm, m, site)
    # a crescent of flats with planted galleries round a small garden
    m, site, r = start(26); n = 26 if det else 14; a = np.linspace(-1.12, 1.12, n); Ro, Ri = 40.0, 26.5; cx = np.array([-31.0, 0]); B = np.r_[np.stack([Ro * np.cos(a), Ro * np.sin(a)], 1), np.stack([Ri * np.cos(a[::-1]), Ri * np.sin(a[::-1])], 1)] + cx; nf = 15; zz, O = body(m, k, lambda z: B, 0, nf * 3.7, 'clear', 3.7, 3.0, None, None, det)
    for i in range(1, nf + 1):
        z = zz[i]; o = 1.9 if i % 5 else 2.6; ledge(m, B, z, o, .30, k['wh'])
        if det: rail(m, k, grow(B, o - .12), z)
        edge_green(site, grow(B, o), z, r, 5.5 if det else 13, .14, .05, .5, .35, .85); [life(m, k, r, p, z, .45, .95) for p in (along(grow(B, o), 1.0, 17, r) if det and i < nf else ())]
    for q in range(5): p = B[int((q + .5) / 5 * n)] - cx; p = p / hypot(*p); m.box((*(cx + p * (Ro + Ri) / 2), zz[-1] / 2 + 1.0), (Ro - Ri + 3.4, .35, zz[-1] + 2.0), k['wh'], (0, 0, atan2(p[1], p[0])))
    z = zz[-1]; E = grow(B, 1.7); m.ngon(at(grow(E, -.35), z + .35), k['lawn']); m.grid(np.stack([at(E, z), at(E, z + 1.0), at(grow(E, -.35), z + 1.0), at(grow(E, -.35), z + .3)], 1), k['wh'], cu=True, smooth=False); a2 = np.linspace(-1.02, 1.02, n); m.grid(np.stack([np.c_[cx + np.stack([q * np.cos(a2), q * np.sin(a2)], 1), np.full(n, z + .42)] for q in (31.6, 34.4)], 1), k['tw'], smooth=False, flip=True)      # a wooden walk through the roof garden
    for q in np.linspace(-.98, .98, 30 if det else 16):
        for R_g in (28.2, 38.2): p = cx + np.array([cos(q), sin(q)]) * (R_g + r.uniform(-.8, .8)); site.add(r.choice(('tree_green', 'tree_olive', 'bush', 'bush', 'bush_white', 'bush_magenta', 'palm')), (*p, z + .35), r.uniform(.5, .9))
    for q in (-.55, .5): p = cx + np.array([cos(q), sin(q)]) * 36.6; m.box((*p, z + 1.8), (3.2, 4.6, 3.2), k['wh'], (0, 0, q))
    g_ = A.ring_xy(15, 24) + (-8, 0); m.ngon(at(g_, .12), k['lawn']); [site.add(r.choice(('tree_green', 'tree_jaca', 'bush', 'bush_white')), (*inside(g_, r, .85), .12), r.uniform(.6, 1.0)) for _ in range(12)]; end(NEW[5], m, site)
    # leaf tower: an oval glass body between two petals. Each petal is a screen of white ribs with a golden middle rib, open in the middle and closed by panels towards its edge
    m, site, r = start(27); e_ = .80; Rz = lambda z: I_n(z, [0, 24, 84, 128, 142], [15.6, 17.0, 14.8, 10.4, 7.6]); f6 = lambda z: A.ring_xy(Rz(z), 48 if det else 26, e_); podium(m, site, r, f6(0), 7.8, 'clear', 4.0); zz, O = body(m, k, f6, 7.8, 7.8 + 33 * 3.9, 'clear', 3.9, 3.0, (.50, .22, 'wh'), None, det, green=(9, 21), site=site, r=r); K = 17 if det else 9; U = np.linspace(0, 1, 46 if det else 20); lv = np.linspace(-1, 1, K); hw = lambda u: .92 * np.sin(pi * np.minimum(1, .20 + .78 * u)) ** .8 + .012
    for c in (.3, .3 + pi):
        def pt(u, v, o=0.0):
            """Point on the petal: u from the ground to the tip, v across, o metres outside of it."""
            u, v = np.broadcast_arrays(np.asarray(u, float), np.asarray(v, float)); z = -1 + 152 * u; a = c + .85 * u + v * hw(u); R = np.interp(z, [0, 24, 84, 128, 142, 151], [15.6, 17.0, 14.8, 10.4, 7.6, 5.2]) + 5.5 * (1 - u) ** 4 + 1.0 + 1.9 * (1 - v ** 2) * np.minimum(1, hw(u) * 2.2) + o; return np.stack([R * np.cos(a), R * np.sin(a) * e_, z], -1)
        for i, v in enumerate(lv):      # ribs: strong ones along the edge, a golden one in the middle
            ed, md = abs(v) > .99, abs(v) < .01; w = (1.1 if ed else .60 if md else .40) * (.30 + .70 * hw(U) / .93); dp = 1.5 if ed else 1.2 if md else .95; P, Q = pt(U, v), pt(U, v, dp); T = np.gradient(P, axis=0); N_ = np.stack([np.cos(c + .85 * U + v * hw(U)) * e_, np.sin(c + .85 * U + v * hw(U)), 0 * U], 1); S_ = np.cross(T, N_); S_ /= np.linalg.norm(S_, axis=1)[:, None]; S_ = S_ * (w / 2)[:, None]; m.grid(np.stack([P + S_, Q + S_, Q - S_, P - S_], 1), k['gd' if md else 'wh'], smooth=False)
            if ed: m.grid(np.stack([P - S_, P + S_], 1), k['wh'], smooth=False)
        nz = 38 if det else 19; uz = (np.arange(nz + 1) * 3.9 * 38 / nz + 1) / 152; uz = uz[uz <= .985]
        for j in range(len(uz) - 1):
            for i in range(K - 1):
                v0, v1 = lv[i], lv[i + 1]; vm = abs(v0 + v1) / 2; um = (uz[j] + uz[j + 1]) / 2; u0, u1 = uz[j] + .004, uz[j + 1] - .004
                q = min(1, max(0, 1.22 * vm ** 1.7 - .10) + max(0, um - .78) * 3.4 + max(0, .10 - um) * 5)      # how far this field is closed: a parapet that grows into a full panel towards the edge
                if q > .10: u1 = u0 + (u1 - u0) * q; m.raw(pt([u0, u0, u1, u1], [v0, v1, v1, v0], .34), [(0, 1, 2, 3)], k['wh'], None, False); m.raw(pt([u0, u0, u1, u1], [v0, v1, v1, v0], .14), [(3, 2, 1, 0)], k['wh'], None, False) if um > .85 else None
                if q > .75: continue
                if r.random() < (.26 if det else .20): p = pt(uz[j] + .003, (v0 + v1) / 2, .1); site.add(r.choice(('bush', 'bush', 'vine', 'bush_white')), p, r.uniform(.7, 1.1), atan2(p[1], p[0]) - pi / 2)
    park(m, k, site, O[-1], zz[-1], r, 1.8); end(NEW[6], m, site)
    # tall calm tower: four rounded glass bodies with a planted slot between them, white uprights and floor edges, three garden floors. On top the four bodies step up one after the other like a spiral stair, each with a roof garden
    m, site, r = start(30); w9 = lambda z: 39 - 6.5 * (z / 276) ** 2
    def f9(z, c=8.5, n=2.6, d=2.4):
        """Rounded square with a slot in the middle of each side."""
        w = w9(z) / 2; a = np.linspace(0, pi / 2, 7); q = np.r_[np.c_[w - c + c * np.cos(a), w - c + c * np.sin(a)], [(n, w), (n, w - d), (-n, w - d), (-n, w)]]; return np.concatenate([turn(q, i * pi / 2) for i in range(4)])
    podium(m, site, r, rr(40, 40, 9, 7), 11.2, 'clear', 4.5); zz, O = body(m, k, f9, 11.2, 11.2 + 58 * 3.9, 'sea', 3.9, 1.5, (.24, .22, 'wh'), (3.0, .55, .16, 'wh'), det, green=(14, 30, 46), site=site, r=r)
    for i in range(4):      # plants on small bridges in the slots
        for j in range(3, 57, 3 if det else 6):
            if any(g - 1 <= j <= g + 2 for g in (14, 30, 46)): continue
            p = turn(np.array([[0, w9(zz[j]) / 2 - 1.3]]), i * pi / 2)[0]; m.box((*p, zz[j] + .05), ((5.2, 2.6) if i % 2 == 0 else (2.6, 5.2)) + (.35,), k['wh']); site.add(r.choice(('tree_green', 'tree_olive', 'bush', 'bush', 'bush_white')), (*p, zz[j] + .2), r.uniform(.42, .6)); site.add('vine', (*turn(np.array([[r.uniform(-1, 1), w9(zz[j]) / 2 + .1]]), i * pi / 2)[0], zz[j]), r.uniform(.7, 1.2), i * pi / 2)
    z, w, a = zz[-1], w9(zz[-1]) / 2, np.linspace(0, pi / 2, 7); Q = np.r_[[(w, 2.6)], np.c_[w - 8.5 + 8.5 * np.cos(a), w - 8.5 + 8.5 * np.sin(a)], [(2.6, w), (2.6, 2.6)]]; m.ngon(at(rr(2 * w, 2 * w, 8.5, 7), z + .05), k['lawn'])
    for i, e in enumerate((2, 5, 8, 12)): B = turn(Q, i * pi / 2); q = z + np.arange(e + 1) * 3.9; skin(m, np.array([B] * (e + 1)), q, k['sea'], 1.5, 3.9); [ledge(m, B, y + .02, *((.24, .22) if det else (.34, .42)), k['wh']) for y in q[1:]]; fins(m, np.array([B, B]), [z, q[-1]], k['wh'], 3.0, .55, .16) if det else None; park(m, k, site, B, q[-1], r, 1.7, flow=.2)
    [site.add(r.choice(('tree_green', 'tree_olive')), (*turn(np.array([[0, y]]), i * pi / 2)[0], z), r.uniform(.5, .8)) for i in range(4) for y in (4.5, 8.5, 12.5)]; end(NEW[9], m, site)
