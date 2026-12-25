"""Turns a posed hand into a layered explorer glove. High mesh carries the detail, low mesh is the game mesh."""
import numpy as np, math, bpy
from mathutils import Vector, Matrix
from mathutils.kdtree import KDTree
from hand import J, NAIL, nrm, V, WR
import rlib

def noise3(p, seed=0):
    """Smooth value noise, p in cells."""
    p = np.asarray(p, float); i = np.floor(p).astype(np.int64); f = p-i; f = f*f*f*(f*(f*6-15)+10); out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                h = (i[:, 0]+dx)*374761393+(i[:, 1]+dy)*668265263+(i[:, 2]+dz)*2147483647+seed*1274126177; h = (h ^ (h >> 13))*1274126177; h = (h ^ (h >> 16)) & 0xffffff
                out = out+(h/0xffffff*2-1)*np.where(dx, f[:, 0], 1-f[:, 0])*np.where(dy, f[:, 1], 1-f[:, 1])*np.where(dz, f[:, 2], 1-f[:, 2])
    return out
sst = lambda a, b, x: (lambda t: t*t*(3-2*t))(np.clip((x-a)/(b-a), 0, 1))
G_ = lambda x, s: np.exp(-(x/s)**2)

def normals(co, F):
    n = np.zeros_like(co); a, b, c, d = (co[F[:, k]] for k in range(4)); f = np.cross(c-a, d-b)
    for k in range(4): np.add.at(n, F[:, k], f)
    return n/np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)

def smooth(co, F, it, lam=.5, keep=None):
    E = np.unique(np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 3]], F[:, [3, 0]]]), 1), axis=0)
    deg = np.bincount(E.ravel(), minlength=len(co))[:, None].astype(float); co = co.copy()
    for k in range(it):
        for l in (lam, -lam*1.04):       # Taubin, keeps volume
            s = np.zeros_like(co); np.add.at(s, E[:, 0], co[E[:, 1]]); np.add.at(s, E[:, 1], co[E[:, 0]])
            d = s/np.maximum(deg, 1)-co
            co += l*d if keep is None else l*d*keep[:, None]
    return co

def subdiv(cos, F, levels):
    """Catmull-Clark on several coordinate sets that share topology."""
    out = []
    for co in cos:
        me = bpy.data.meshes.new('s'); me.from_pydata(co.tolist(), [], F.tolist()); o = bpy.data.objects.new('s', me); bpy.context.scene.collection.objects.link(o)
        m = o.modifiers.new('s', 'SUBSURF'); m.levels = levels; m.render_levels = levels; m.use_limit_surface = False
        dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg).to_mesh()
        a = np.empty(len(e.vertices)*3); e.vertices.foreach_get('co', a); out.append(a.reshape(-1, 3))
        f = np.empty(len(e.loops), int); e.loops.foreach_get('vertex_index', f); Fo = f.reshape(-1, 4)
        o.evaluated_get(dg).to_mesh_clear(); bpy.data.objects.remove(o); bpy.data.meshes.remove(me)
    return out, Fo

LEN = {}
def chart(rest, nr):
    """Per vertex: finger id (-1 palm), t (mm along finger from the knuckle), theta (0 = back), radius, palmar field s (mm, >0 leather side)."""
    n = len(rest); best = np.full(n, 1e9); fid = np.full(n, -1); T = np.zeros(n); TH = np.zeros(n); RR = np.zeros(n)
    for k, f in enumerate('imrpt'):
        P = [J[f+str(i)][1] for i in range(1, 5)]; P[3] = P[2]+(P[3]-P[2])*1.25; acc = 0.; L = [0]
        for a, b in zip(P[:-1], P[1:]):
            d = b-a; l = np.linalg.norm(d); d /= l; q = rest-a; t = q@d; tc = np.clip(t, -.02 if acc == 0 else 0, l); r = q-tc[:, None]*d; dist = np.linalg.norm(r, axis=1)
            up = NAIL[f]; up = nrm(up-d*up.dot(d)); sd = np.cross(d, up); th = np.arctan2(r@sd, r@up)
            m = dist < best; best[m] = dist[m]; fid[m] = k; T[m] = (acc+t[m])*1000; TH[m] = th[m]; RR[m] = dist[m]*1000; acc += l; L.append(acc*1000)
        LEN[f] = L
    web = np.array([17., 15., 16., 14., 14.])          # skin web, mm past the knuckle
    pal = T < web[fid]
    return fid, T, TH, RR, pal

def build_hand(d, side):
    """Returns dict with high/low arrays and attributes (metres, gun space)."""
    rest0, co0, F = d['rest'], d['co'], d['F']
    z = rest0[:, 2]
    keep = sst(.076, .06, z)
    co1 = smooth(co0, F, 5, .5, keep); rs1 = smooth(rest0, F, 5, .5, keep)
    (ch, rh), FH = subdiv([co1, rs1], F, 2)
    nh = normals(ch, FH)
    Fr = FH if side == 'R' else FH[:, ::-1]; nr = normals(rh, Fr)
    fid, T, TH, R, pal = chart(rh, nr); A = {}
    seam = math.radians(82); th = np.abs(TH)
    s_f = (th-seam)*R                                  # finger palmar field, mm
    x, y, zz = (rh*1000).T
    ymid = np.interp(zz, [-110, -60, -20, 20, 80], [3, 5, 5, 0, -4]); s_p = y-ymid
    # leather also covers the thumb web on the back
    wd = np.linalg.norm(rh-V(.050, .004, -.082), axis=1)*1000; s_p = np.maximum(s_p, 13-wd)
    bl = sst(-2, 6, T-np.array([17., 15., 16., 14., 10.])[fid]); s = s_p*(1-bl)+s_f*bl
    leather = sst(-.35, .35, s)
    wrist = sst(8, 22, zz)                             # above here it is cuff
    ze = zz-3.5-1.2*noise3(rh*1000/40, 77); leather = leather*(1-sst(-.3, .3, ze))
    h = np.full(len(ch), 1.25)                         # glove thickness, mm
    h += .45*leather
    # welted seam between the panels
    sm = (1-sst(0, 4, zz)); h += sm*(.55*G_(s+.6, .55)-.55*G_(s-.15, .4))
    stS, stT = np.full(len(ch), 9.), np.zeros(len(ch))
    along = np.where(bl > .5, T, zz)                    # stitch coordinate
    def stitch(dist, coord, mask):
        m = mask & (np.abs(dist) < np.abs(stS)); stS[m] = dist[m]; stT[m] = coord[m]
    stitch(s-1.7, along, zz < 0)
    # quilted pad on the ball of the thumb, and a saddle seam round the thumb root
    pc, pu, pv = V(33, 27, -44), nrm(V(.60, .10, -.79)), nrm(V(.79, -.15, .60)); pp = rh*1000-pc; pu_, pv_ = pp@pu, pp@pv
    e = ((np.abs(pu_)/31)**2.6+(np.abs(pv_)/19)**2.6)**(1/2.6); pd = (1-e)*20; pm = (s > 3) & (fid == 4) | ((s > 3) & (np.abs(pp@np.cross(pu, pv)) < 26))
    pad = sst(-.3, .3, pd)*pm; quilt = np.abs(np.sin(math.pi*(pv_+2.2*np.sin(pu_/17))/7.4))**.55
    h += pad*(.55+1.15*quilt*sst(0, 3.5, pd))-.4*G_(pd+.4, .45)*pm; stitch(pd-1.5, np.arctan2(pv_, pu_)*24, pm)
    td = T-(LEN['t'][1]-15+3*np.cos(TH-1.9)); tm = (fid == 4) & (s > -1); h += tm*(.45*G_(td-.7, .6)-.55*G_(td+.1, .4)); stitch(td-2.4, TH*R, tm)
    h += -.5*G_(ze, .45)*(s > 0); stitch(ze+1.7, x*1.0+y, s > 0)
    # finger caps
    L3 = np.array([LEN[f][2] for f in 'imrpt']); L2 = np.array([LEN[f][1] for f in 'imrpt']); Ltip = np.array([LEN[f][3] for f in 'imrpt'])
    f_on = (bl > .3)
    tc = T-(L3[fid]+5+2.2*np.cos(TH)); cap = sst(-.3, .3, tc)*f_on; h += .5*cap-.35*G_(tc+.35, .4)*f_on; stitch(tc-1.5, TH*R, f_on)
    # ribbed flex zones on the back of the joints
    ribs = np.zeros(len(ch))
    for Lj, w_, pitch in ((L2, 8.0, 3.1), (L3, 4.6, 2.8)):
        u = T-Lj[fid]; isT = fid == 4
        m = sst(w_+.5, w_-.5, np.abs(u))*sst(-1.5, -3.0, s_f)*f_on*(1-cap); rib = np.sqrt(np.abs(np.cos(math.pi*u/pitch))); ribs = np.maximum(ribs, m); h += m*(1.15*rib-.35)
    # knuckle row ribs on the palm-side of the big joints
    for i, f in enumerate('imrp'):
        c = J[f+'1'][1]; u = np.linalg.norm((rh-c)[:, [0, 2]]*V(1, 1.15), axis=1)*1000; m = sst(10.5, 9.5, u)*(nr[:, 1] < -.2); rib = np.sqrt(np.abs(np.cos(math.pi*(zz-c[2]*1000)/3.1))); h += m*(.9*rib-.3); ribs = np.maximum(ribs, m)
    # flexion creases on the palm side, with rolled leather beside them
    for Lj, a in ((L2, 1.5), (L3, 1.1)):
        u = T-Lj[fid]+.9*noise3(np.c_[TH*2, fid*3., T*0], 3); m = sst(2, 7, s_f)*f_on
        h += m*a*(-1.0*G_(u, .9)-.55*G_(u-4.2, .8)-.5*G_(u+4.0, .8)+.42*(G_(u-2.1, 1.3)+G_(u+2.1, 1.3)))
    u = T-np.array([18., 16., 17., 15., 0.])[fid]; m = sst(3, 8, s_f)*(fid < 4); h += m*(-1.2*G_(u, 1.0)+.4*(G_(u-2.3, 1.3)+G_(u+2.3, 1.3)))
    # soft drag wrinkles: fine folds with random phase, strongest at web, thenar and wrist
    p = rh*1000; q = np.c_[noise3(p/15, 1), noise3(p/15, 2), noise3(p/15, 5)]*5
    def fold(dirv, wl, seed, sharp=2.2):
        dirv = nrm(V(*dirv)); a = (p+q)@dirv/wl+1.4*noise3(p/22, seed); w = np.abs(np.sin(math.pi*a)); return (w**(1/sharp))-.72, sst(-.15, .5, noise3(p/11, seed+9))
    f1, m1 = fold((.55, .1, .8), 5.6, 11); f2, m2 = fold((-.6, .2, .75), 6.4, 17); f3, m3 = fold((0, .12, 1), 7.2, 23)
    web_ = np.exp(-(np.linalg.norm(p-V(46, 8, -70), axis=1)/26)**2); then = np.exp(-(np.linalg.norm(p-V(34, 24, -45), axis=1)/24)**2); wr = np.exp(-((zz-4)/15)**2)
    free = (1-ribs)*(1-cap)*(1-.85*pad)
    h += free*(1.15*web_*f1*m1+.8*then*f2*m2+1.9*wr*f3*(.35+.65*m3)+.45*(1-wr)*f2*m1*.6+.35*noise3(p/9, 31))
    h += .10*noise3(p/2.2, 40)*leather
    hi = ch+nh*(h[:, None]*.001)
    # keep the glove out of the gun a little: nothing to do, the pose solver left a gap
    wv = np.stack([np.where(bl > .5, T, zz), np.where(bl > .5, TH*R, x), 0*T], 1); A = dict(wv=wv, pad=pad, leather=leather, ribs=ribs, cap=cap, st_s=np.abs(stS), st_t=stT, palm=s)
    return dict(hi=hi, F=FH, rest=rh, attr=A, fid=fid, T=T, TH=TH, R=R, nr=nr, co=ch, n=nh, h=h)

def mesh_obj(name, co, F, attrs=None, m='glove'):
    me = bpy.data.meshes.new(name); me.from_pydata(co.tolist(), [], F.tolist()); me.materials.append(rlib.mat(m))
    for k, v in (attrs or {}).items():
        v = np.asarray(v, np.float32); vec = v.ndim == 2; a = me.attributes.new(k, 'FLOAT_VECTOR' if vec else 'FLOAT', 'POINT'); a.data.foreach_set('vector' if vec else 'value', v.ravel())
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o

# ---------------------------------------------------------------- plates
class Surf:
    """Smooth map (u,v) mm -> posed glove surface, fitted on a small region."""
    def __init__(s, H, mask, u, v):
        ids = np.where(mask)[0]; s.u, s.v, s.p, s.n = u[ids], v[ids], H['hi'][ids]*1000, H['n'][ids]
    def fit(s, u0, u1, v0, v1, order=(2, 4), pad=3.):
        m = (s.u > u0-pad) & (s.u < u1+pad) & (s.v > v0-pad) & (s.v < v1+pad); u, v = s.u[m], s.v[m]; s.c = ((u0+u1)/2, (v0+v1)/2); s.sc = ((u1-u0)/2, (v1-v0)/2)
        s.pw = [(i, j) for i in range(order[0]+1) for j in range(order[1]+1) if i/order[0]+j/order[1] <= 1.35]
        B = s.basis(u, v); s.co = np.linalg.lstsq(B, s.p[m], rcond=None)[0]; s.sg = np.sign(np.einsum('ij,ij->', s.nrm_(u, v), s.n[m])); return s
    def basis(s, u, v, du=0, dv=0):
        a, b = (np.asarray(u)-s.c[0])/s.sc[0], (np.asarray(v)-s.c[1])/s.sc[1]; pw = lambda x, k, d: (x**k if not d else (k*x**(k-1) if k > 0 else 0*x))
        return np.stack([pw(a, i, du)*pw(b, j, dv) for i, j in s.pw], -1)
    def nrm_(s, u, v):
        n = np.cross(s.basis(u, v, 1, 0)@s.co/s.sc[0], s.basis(u, v, 0, 1)@s.co/s.sc[1]); return n/np.linalg.norm(n, axis=-1, keepdims=True)
    def at(s, u, v, h):
        return s.basis(u, v)@s.co+s.nrm_(u, v)*s.sg*np.asarray(h)[..., None]

def plate(sf, outline, H=2.0, crown=.5, m='ceramic', skirt=-1.6, r=.9, rings=1, dec=None):
    """Thin shell cap that follows the fitted surface, rounded rim."""
    o = np.array(outline); c = o.mean(0); R = []; HH = []
    for ins, h in ((0, skirt), (0, H-r), (r*.3, H-r*.3), (r, H)):
        q = np.array(rlib.inset([tuple(p) for p in o], ins)) if ins else o; R.append(q); HH.append(np.full(len(o), h))
    base = R[-1]
    for k in range(1, rings+1):
        f = 1-k/(rings+1); R.append(c+(base-c)*f); HH.append(None)
    ext = np.abs(base-c).max(0); HH = [h if h is not None else H+crown*(1-.5*(((q-c)/ext)**2).sum(1)) for q, h in zip(R, HH)]; HH[3] = H+crown*np.maximum(0, 1-.5*(((base-c)/ext)**2).sum(1)); HH[2] = HH[3]-r*.3; HH[1] = HH[3]-r
    n = len(o); P = np.concatenate([sf.at(q[:, 0], q[:, 1], h) for q, h in zip(R, HH)]+[sf.at(c[:1], c[1:], np.array([H+crown]))])
    Fc = [(k*n+i, k*n+(i+1) % n, (k+1)*n+(i+1) % n, (k+1)*n+i) for k in range(len(R)-1) for i in range(n)]+[((len(R)-1)*n+i, (len(R)-1)*n+(i+1) % n, len(P)-1) for i in range(n)]
    ob = rlib.obj_from(P, Fc, m, 'plate')
    # orientation: outward = away from the glove
    cen = P[-1]-sf.at(c[:1], c[1:], np.array([0.]))[0]; pf = ob.data.polygons[-1].normal
    if Vector(cen).dot(pf) < 0: ob.data.flip_normals()
    if dec:
        import uvs
        Q = np.concatenate(R+[c[None]]); L = ob.data.uv_layers.new(name='decal')
        for l in ob.data.loops: L.data[l.index].uv = uvs.to_uv(dec[0], *dec[1](*Q[l.vertex_index]))
    return ob

def plates(H, side):
    """All ceramic plates + rivets for one hand (mm)."""
    out = []; fid, T, TH, R = H['fid'], H['T'], H['TH'], H['R']; x, y, z = (H['rest']*1000).T; back = H['nr'][:, 1] < -.15
    def riv(sf, u, v, r=1.25, h=2.0):
        p = sf.at(np.array([u]), np.array([v]), np.array([h]))[0]; n = (sf.nrm_(np.array([u]), np.array([v]))*sf.sg)[0]; out.append(rlib.lathe([(-.4, r), (.35, r), (.75, r*.72), (.85, 0)], p, n, 14, 'brass'))
    for k, f in enumerate('imrpt'):
        rm = {'i': 8.6, 'm': 8.8, 'r': 8.4, 'p': 7.6, 't': 10.2}[f]; sf0 = lambda: Surf(H, (fid == k) & (np.abs(TH) < 1.9), T, TH*rm); L = LEN[f]; w = rm*.86
        if f == 't':
            segs = [(L[1]-26, L[1]-8.5, w*1.05, w*.92), (L[1]+9.0, L[2]-5.5, w*.96, w*.88)]
        else:
            segs = [(17.5, L[1]-9.0, w*.92, w*.98), (L[1]+9.0, L[2]-5.4, w*.92, w*.86)]
        for i, (a, b, wa, wb) in enumerate(segs):
            if b-a < 5: continue
            sf = sf0().fit(a, b, -w, w); q = rlib.rpoly([(a, -wa*.8, 2.2), (a+(b-a)*.25, -wa, 3), (b-1.5, -wb, 2.6), (b, -wb*.55, 2.6), (b, wb*.55, 2.6), (b-1.5, wb, 2.6), (a+(b-a)*.25, wa, 3), (a, wa*.8, 2.2)], 2)
            out.append(plate(sf, q, 1.9, .55)); 
            if i < 2 and b-a > 12:
                riv(sf, a+3.0, 0, 1.15, 2.05)
    # knuckle caps and back plate in the (x,z) chart of the back of the hand
    sfb = lambda: Surf(H, back & (z > -122) & (z < 0) & (x < 46), x, z)
    for f, r in (('i', 8.6), ('m', 8.8), ('r', 8.4), ('p', 7.6)):
        cx, _, cz = J[f+'1'][1]*1000; sf = sfb().fit(cx-r, cx+r, cz-r*1.1, cz+r*1.1, (3, 3)); q = [(cx+r*.90*math.copysign(abs(math.cos(t))**.8, math.cos(t)), cz+r*1.02*math.copysign(abs(math.sin(t))**.8, math.sin(t))) for t in np.linspace(0, 2*math.pi, 20, endpoint=False)]
        out.append(plate(sf, q, 2.6, 2.0, rings=2))
    sf = sfb().fit(-32, 34, -86, -22, (3, 4)); q = rlib.rpoly([(-27, -80, 7), (-9, -85.5, 6), (12, -86.5, 6), (30, -82, 7), (28.5, -58, 14), (21, -27, 8), (-15, -24, 8), (-25.5, -52, 14)], 3)
    out.append(plate(sf, q, 2.7, 1.2, rings=1)); q2 = rlib.rpoly([(-17, -74, 5), (3, -78, 5), (21, -75, 5), (19.5, -58, 9), (14, -35, 6), (-9, -33, 6), (-16.5, -52, 9)], 3)
    out.append(plate(sf, q2, 4.0, 1.0, 'ceramic', 2.0, .8, 3, ('back', lambda u, v: ((3.-u if side == 'R' else u), -110-v))))
    for u, v in ((-21.5, -76), (24.5, -78), (15, -29.5), (-10.5, -27)): riv(sf, u, v, 1.7, 3.0)
    out.append(plate(sf, rlib.rpoly([(-7, -58, 1.6), (10, -58, 1.6), (10, -54.6, 1.6), (-7, -54.6, 1.6)], 3), 5.7, .1, 'enamel', 3.5, .3, 1))
    return out

# ---------------------------------------------------------------- forearm
class Fore:
    """Right-handed frame at the wrist: z toward the elbow, y toward the palm side. Millimetres."""
    def __init__(s, d, H, side, cam):
        W = d['M'][:3, :3]@d['G']['fore'][:3, :3]; s.side = side; z = nrm(W@V(0, 0, 1)); y = nrm(W@V(0, 1, 0)); y = nrm(y-z*y.dot(z)); x = np.cross(y, z)
        o = d['joints']['fore']*1000; s.M = Matrix.Translation(o)@Matrix(np.stack([x, y, z], 1).tolist()).to_4x4(); s.thumb = 0. if side == 'R' else math.pi
        q = (H['hi']*1000-o)@np.stack([x, y, z], 1); m = (H['rest'][:, 2] > -.012); q = q[m]; s.sk = q
        c = (np.array(cam)*1000-o)@np.stack([x, y, z], 1); s.cam = math.atan2(c[1], c[0])
        s.S = np.arange(4, 68, 6.); s.P = np.linspace(-math.pi, math.pi, 73); ph = np.arctan2(q[:, 1], q[:, 0]); r = np.hypot(q[:, 0], q[:, 1]); s.R = np.zeros((len(s.S), 73))
        for i, a in enumerate(s.S):
            k = np.abs(q[:, 2]-a) < 4
            for j, b in enumerate(s.P):
                dd = np.abs((ph[k]-b+math.pi) % (2*math.pi)-math.pi) < .09; s.R[i, j] = r[k][dd].max() if dd.any() else np.nan
        for i in range(len(s.S)): g = np.isfinite(s.R[i]); s.R[i] = np.interp(s.P, s.P[g], s.R[i][g]) if g.any() else s.R[i-1]
        for _ in range(3): b = s.R[:, :-1]; b = (np.roll(b, 1, 1)+2*b+np.roll(b, -1, 1))/4; s.R = np.c_[b, b[:, 0]]
    def skin(s, z, p):
        p = (p+math.pi) % (2*math.pi)-math.pi; i = np.clip((z-s.S[0])/6., 0, len(s.S)-1.001); k = int(i); f = i-k; return (1-f)*np.interp(p, s.P, s.R[k])+f*np.interp(p, s.P, s.R[k+1])

def wrap(rf, prof, m, p0=0., p1=2*math.pi, n=56, closed=True, name='wrap'):
    """Sweep a closed profile [(z, off)] round the arm. rf(z, phi) = base radius."""
    k = len(prof); N = n if closed else n+1; P = []
    for i in range(N):
        a = p0+(p1-p0)*i/n
        for z, o in prof: r = rf(z, a)+o; P.append((r*math.cos(a), r*math.sin(a), z))
    F = [(i*k+j, i*k+(j+1) % k, ((i+1) % N)*k+(j+1) % k, ((i+1) % N)*k+j) for i in range(n) for j in range(k)]
    if not closed: F += [tuple(range(k)), tuple((N-1)*k+j for j in range(k-1, -1, -1))]
    return rlib.obj_from(P, F, m, name)

def rband(z0, z1, o0, o1, b=.7):
    return [(z0, o0), (z0, o1-b), (z0+b, o1), (z1-b, o1), (z1, o1-b), (z1, o0)]

def buckle(rf, z, a, w, ob):
    """Brass frame buckle with a pin, on a strap centred at z."""
    r = rf(z, a)+ob; B = []; hw, hh = w/2+2.6, 7.2
    fr = rlib.fillet([(-hh, -hw, 0), (hh, -hw, 0, 2.4), (hh, hw, 0, 2.4), (-hh, hw, 0, 2.4), (-hh, -hw, 0, 2.4), (-hh+3, -hw, 0)], 2.4, 4)[:-1]
    B.append(rlib.sweep(fr, rlib.circle(1.35, 8), 'brass')); B.append(rlib.tube([(-hh, 0, .3), (hh+.8, 0, 1.3)], .9, 'brass', 8)); o = rlib.join(B)
    F = Matrix(((-math.sin(a), 0, math.cos(a)), (math.cos(a), 0, math.sin(a)), (0, 1, 0))).to_4x4()   # local x tangent, y along arm, z out
    return rlib.xf(o, M=Matrix.Translation((r*math.cos(a), r*math.sin(a), z))@F)

def onarm(o, z, a, r):
    F = Matrix(((-math.sin(a), 0, math.cos(a)), (math.cos(a), 0, math.sin(a)), (0, 1, 0))).to_4x4(); return rlib.xf(o, M=Matrix.Translation((r*math.cos(a), r*math.sin(a), z))@F)

SLV0, SLV1 = 78., 540.
def rsleeve(z): return np.interp(z, [70, 84, 110, 170, 300, 540], [38, 39.5, 43.5, 47, 52, 56])
STRAPS = (128., 190.)
def cinch(z, r):
    for c in STRAPS: r = r-(r-(rsleeve(c)-1.2))*np.exp(-np.abs((z-c)/8.5)**3)
    return r

def forearm(A, sleeve, lod=1.):
    """Hard and soft parts of one forearm in the local frame (mm). Returns (parts, sleeve_hi object)."""
    rl = rlib; import uvs; n_ = lambda k: int(k*lod/4)*4; wrp = lambda q, *a: (q-a[0]+math.pi) % (2*math.pi)-math.pi; out = []; sk = A.skin; add = out.append; ca = A.cam
    # wrist strap with keeper and buckle
    add(wrap(sk, rband(11, 27, -1.5, 2.1), 'strap', n=n_(48))); ab = ca+.35
    add(buckle(sk, 19, ab, 16, 3.0)); add(wrap(sk, rband(11.4, 26.6, 1.8, 3.9), 'strap', ab-.85, ab-.02, 14, False)); add(wrap(sk, rband(10.2, 27.8, 1.5, 4.6, .5), 'strap', ab-.52, ab-.40, 3, False))
    # glove gauntlet: flared padded cuff with a rolled hem
    def rg(z, a):
        t = np.clip((z-30)/26, 0, 1); b = sk(min(z, 44), a); return b*(1-t)+38.2*t
    pr = [(z, 1.2+1.5*abs(math.sin(math.pi*(z-30)/6.6))**.6) for z in np.arange(30, 57, 1.65)]+[(58, 2.6), (58.6, 0), (57, -3), (30, -2.5)]
    add(wrap(rg, pr, 'cuff', n=n_(48))); add(rl.torus((0, 0, 29.6), (0, 0, 1), 1, .01, 'cuff', 3, 3)); bpy.data.objects.remove(out.pop())
    # lock ring: brass, ceramic, brass with index marks
    add(rl.lathe([(0, 37), (0, 41.4), (1, 42.8), (4.2, 42.8), (5.2, 41.8), (5.2, 37)], (0, 0, 57.5), (0, 0, 1), n_(64), 'brass', knurl=(.9, 4.3, n_(64), .7), closed=True))
    cr = rl.lathe([(0, 37), (0, 42.2), (.5, 43.6), (1.6, 44.4), (6, 44.9), (10.4, 44.4), (11.5, 43.6), (12, 42.2), (12, 37)], (0, 0, 63.4), (0, 0, 1), n_(64), 'ceramic', closed=True); uvs.decal_uv(cr, lambda m, p, ref=ca: ('ring', lambda v, r0=math.atan2(p.center.y, p.center.x): (-44.6*(wrp(r0, ca)+wrp(math.atan2(v.y, v.x), r0)), 138-v.z))); add(cr)
    add(rl.lathe([(0, 37), (0, 42), (.8, 43), (3.0, 43), (3.8, 42), (3.8, 37)], (0, 0, 75.8), (0, 0, 1), n_(64), 'brass', closed=True))
    for k in range(8 if lod > .9 else 4):
        a = ca+math.pi/8+k*(math.pi/4 if lod > .9 else math.pi/2)
        add(rl.screw((44.7*math.cos(a), 44.7*math.sin(a), 69.4), (math.cos(a), math.sin(a), 0), 1.9, 'brass', 'hex', .9, ang=k))
    # latch tabs
    for da in (-.72, .72):
        a = ca+da; t = rl.extrude(rl.rpoly([(-6, -8.5, 2), (6, -8.5, 2), (5, 9.5, 2.4), (-5, 9.5, 2.4)], 3), 'z', -1.5, 2.6, 'brass', .8, 2); add(onarm(t, 69, a, 44.2))
        add(onarm(rl.extrude(rl.rpoly([(-3, -5, 1.2), (3, -5, 1.2), (2.6, 2.4, 1.2), (-2.6, 2.4, 1.2)], 2), 'z', 2.4, 3.3, 'enamel', .3, 1), 69, a, 44.2)); add(onarm(rl.screw((0, 6, 2.6), (0, 0, 1), 1.6, 'gunsteel', 'slot', .8), 69, a, 44.2))
    full = lod > .9
    # gauge, tilted so the player can read it
    g = [rl.lathe([(-6, 0), (-6, 9), (0, 11), (1, 13.2), (7, 13.6), (7.8, 14.2), (9.6, 14.2), (10.6, 13.4), (10.6, 11.8), (8.6, 11.4)], (0, 0, 0), (0, 0, 1), 48, 'brass'), rl.lathe([(8.75, 0), (8.75, 11.2), (8.4, 11.7), (6, 11.7)], (0, 0, 0), (0, 0, 1), 40, 'dial2'),
         rl.lathe([(7, 0), (7, 3.6), (8, 4.4), (12.5, 4.4), (13.4, 3.4), (13.4, 0)], (0, 0, 4.2), (1, 0, 0), 24, 'brass', knurl=(7.9, 12.6, 24, .5))]
    uvs.decal_uv(g[1], lambda m, p: ('dial2', lambda v: (-v.x, -v.y)) if p.normal.z > .5 else None); g[2] = rl.xf(g[2], t=(6.4, 0, 0)); nd = rl.extrude([(-2.4, -.7), (1, -.65), (8.8, -.18), (8.8, .18), (1, .65), (-2.4, .7)], 'z', 9.2, 9.6, 'gunsteel', .1, 1); g += [rl.xf(nd, r=('Z', 52)), rl.cyl((0, 0, 8.8), (0, 0, 1), 1.5, 1.3, 'brass', 16, .3)]
    g = rl.join(g); rl.xf(g, r=('X', 26)); g = onarm(g, 69, ca, 46.5); (add(g) if full else bpy.data.objects.remove(g))
    # sleeve
    p = sleeve['p'].copy(); zz = p[:, 2]; r = np.hypot(p[:, 0], p[:, 1]); ph = np.arctan2(p[:, 1], p[:, 0])+ca; r2 = cinch(zz, r); q = np.stack([r2*np.cos(ph), r2*np.sin(ph), zz], 1)
    lim = rsleeve(np.clip(zz, 110, 205))+np.interp(zz, [110, 150, 205], [3.2, 3.6, 4.0])-2.6; dv = np.abs(((ph-ca+math.pi) % (2*math.pi)-math.pi)*50); w = np.clip((34-dv)/8, 0, 1)*np.clip((zz-101)/7, 0, 1)*np.clip((216-zz)/7, 0, 1); r2 = np.where(r2 > lim, r2+(lim-r2)*w, r2); q = np.stack([r2*np.cos(ph), r2*np.sin(ph), zz], 1)
    na = int(sleeve['NA']); wv = np.stack([np.tile(np.arange(na)/na, len(q)//na)*2*math.pi*48, zz, 0*zz], 1); sl = mesh_obj('sleeve', q, sleeve['F'], dict(wv=wv), 'sleeve')
    # bracer: ceramic shell on two leather straps
    rs = lambda z, a: rsleeve(z)
    for c in STRAPS:
        rc = lambda z, a, c=c: rsleeve(c)
        add(wrap(rc, rband(c-8, c+8, -1.5, 1.9), 'strap', n=n_(48))); add(buckle(rc, c, ca+1.32, 16, 2.9)); add(wrap(rc, rband(c-7.6, c+7.6, 1.7, 3.7), 'strap', ca+1.34, ca+2.0, 12, False))
    a0, a1 = 0.86, 0.80; Nz, Na = 15, 21; V_, F_ = [], []
    def rb(z): return np.interp(z, [110, 150, 205], [rsleeve(128)+3.6, rsleeve(155)+4.0, rsleeve(190)+4.4])
    def dens(o, d=4.2):
        o = np.array(o); L = np.r_[0, np.cumsum(np.linalg.norm(np.roll(o, -1, 0)-o, axis=1))]; n = int(L[-1]/d); t = np.linspace(0, L[-1], n, endpoint=False); q = np.r_[o, o[:1]]; return np.stack([np.interp(t, L, q[:, 0]), np.interp(t, L, q[:, 1])], 1)
    # outline in (z, arc mm), mapped to the cylinder
    R0 = 50.; oc = rl.rpoly([(114, -15, 7), (109.5, 0, 30), (114, 15, 7), (136, 24, 14), (180, 22.5, 16), (203, 14.5, 7), (208, 0, 30), (203, -14.5, 7), (180, -22.5, 16), (136, -24, 14)], 5); o = dens(oc)
    def mapc(uv, h): z, v = uv[:, 0], uv[:, 1]; a = ca+v/R0; r = rb(z)+h; return np.stack([r*np.cos(a), r*np.sin(a), z], 1)
    def shell(o, H, m, rr=1.0, rings=3, low=-2.2, crown=.8):
        c = (np.max(o, 0)+np.min(o, 0))/2; L = []; b = np.array(o)
        for ins, h in ((1.2, low), (0, low), (0, H-rr), (rr*.3, H-rr*.3), (rr, H)): L.append((np.array(rl.inset(o, ins)) if ins else b, h))
        base = L[-1][0]
        for k in range(1, rings+1): L.append((c+(base-c)*(1-k/(rings+1)), H))
        ext = np.abs(b-c).max(0); P = np.concatenate([mapc(q, h+(crown*(1-.5*(((q-c)/ext)**2).sum(1)) if h > low else 0)) for q, h in L]+[mapc(c[None], H+crown)]); n = len(o)
        F = [(k*n+i, k*n+(i+1) % n, (k+1)*n+(i+1) % n, (k+1)*n+i) for k in range(len(L)-1) for i in range(n)]+[((len(L)-1)*n+i, (len(L)-1)*n+(i+1) % n, len(P)-1) for i in range(n)]
        ob = rl.obj_from(P, F, m, 'bracer'); f = ob.data.polygons[-1]
        if Vector((math.cos(ca), math.sin(ca), 0)).dot(f.normal) < 0: ob.data.flip_normals()
        return ob
    add(shell(rl.inset([tuple(p) for p in o], -1.6), 1.3, 'gunmetal', .8, 2)); bz = shell(o, 3.0, 'ceramic', 1.2, 5); uvs.decal_uv(bz, lambda m, p: ('bracer', lambda v: (-wrp(math.atan2(v.y, v.x), ca)*R0, 158-v.z))); add(bz); add(shell(dens(rl.rpoly([(187.5, -12, 2), (191.5, -11.6, 2), (191.5, 11.6, 2), (187.5, 12, 2)], 3), 2.6), 4.1, 'enamel', .4, 2, 2.4, .8))
    for z, v in ((117, -10.5), (117, 10.5), (200, -10.5), (200, 10.5)):
        a = ca+v/R0; h = rb(z)+3.35; add(rl.screw((h*math.cos(a), h*math.sin(a), z), (math.cos(a), math.sin(a), 0), 2.2, 'brass', 'hex', ang=z))
    # small brass valve block beside the bracer, fed from the lock ring
    a = ca-.62; q = rl.box((0, 0, 1.5), (9, 15, 7), 'brass', 1.0, 2, 2); q = rl.join([q, rl.cyl((0, -4, 4.6), (0, 0, 1), 3.4, 2.6, 'gunsteel', 20), rl.screw((0, 3.6, 5), (0, 0, 1), 2.0, 'gunsteel', 'slot')]); add(onarm(q, 97, a, rsleeve(97)+1.5))
    r1 = 45.2; r2 = rsleeve(97)+3
    if not full: bpy.data.objects.remove(out.pop())
    else: add(rl.tube([(r2*math.cos(a), r2*math.sin(a), 90), (r1*math.cos(a), r1*math.sin(a), 80), (r1*math.cos(a), r1*math.sin(a), 76)], 2.0, 'brass', 10, 6))
    for x in out: rl.xf(x, M=A.M)
    rl.xf(sl, M=A.M); return out, sl
