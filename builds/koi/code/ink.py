"""Ink engine for "Last save". Pure Python: Skia paths, numpy shading, no image model.
Every pixel stores a tone id. COLOR and MONO map the same ids, so both versions share one drawing."""
import numpy as np, skia
from scipy import ndimage as ndi
from PIL import Image

W, H, SS = 1920, 1080, 1.5
BLACK, DARK, MID, LIGHT, PAPER, EMBER, RED, ORANGE, AMBER, HOT, NAVY, BLUE, ICE = range(13)
COLOR = np.array([(9,10,13),(30,32,40),(88,92,104),(166,170,178),(240,239,232),
                  (92,18,8),(206,48,10),(255,112,16),(255,182,52),(255,246,214),
                  (10,40,92),(30,118,206),(158,224,246)], np.float32)
MONO = np.array([(10,)*3,(25,)*3,(56,)*3,(112,)*3,(236,)*3,
                 (38,)*3,(98,)*3,(186,)*3,(232,)*3,(252,)*3,
                 (36,)*3,(112,)*3,(214,)*3], np.float32)

def spline(pts, n=16, closed=False):
    p = np.asarray(pts, float)
    if len(p) < 3 and not closed:
        t = np.linspace(0, 1, n)[:, None]; return p[0]*(1-t)+p[-1]*t
    q = np.vstack([p[-1], p, p[0], p[1]]) if closed else np.vstack([2*p[0]-p[1], p, 2*p[-1]-p[-2]])
    out = []
    for i in range(1, len(q)-2):
        a, b, c, d = q[i-1], q[i], q[i+1], q[i+2]
        t = np.linspace(0, 1, n, endpoint=False)[:, None]
        out.append(.5*((2*b)+(c-a)*t+(2*a-5*b+4*c-d)*t**2+(3*b-a-3*c+d)*t**3))
    if not closed: out.append(p[-1:])
    return np.vstack(out)

_BANK = {}
class Frame:
    def __init__(s, seed=1, ss=SS, angle=-12):
        s.ss = ss; s.w, s.h = int(W*ss), int(H*ss)
        s.rng = np.random.default_rng(seed); s.angle = angle
        s.ids = np.zeros((s.h, s.w), np.uint8)
        s._n = {}; s.warm = None; s.cool = (-.5, -.7, .5); s.seed = seed; s.camera()
    def camera(s, cx=W/2, cy=H/2, zoom=1., roll=0., shake=(0, 0)):
        """Look at world point (cx, cy). Everything drawn after this goes through it."""
        r = np.deg2rad(roll); s.z = zoom; s.roll = roll
        s.R = np.array([[np.cos(r), -np.sin(r)], [np.sin(r), np.cos(r)]])*zoom
        s.t = np.array([W/2+shake[0], H/2+shake[1]])-s.R@np.array([cx, cy])
    def world(s):
        yy, xx = np.mgrid[0:s.h, 0:s.w].astype(np.float32)/s.ss; I = np.linalg.inv(s.R).astype(np.float32); xx = xx-np.float32(s.t[0]); yy = yy-np.float32(s.t[1])
        return I[0, 0]*xx+I[0, 1]*yy, I[1, 0]*xx+I[1, 1]*yy
    def tex(s, x, y, scale, seed=0):
        """Noise pinned to world or object coordinates, so it travels with the thing it is painted on."""
        k = ('t', seed % 7)
        if k not in _BANK: _BANK[k] = ndi.zoom(np.random.default_rng(seed % 7+50).standard_normal((128, 128)), 2, order=1, mode='grid-wrap', grid_mode=True).astype(np.float32)
        g = _BANK[k]; out = 0; amp = 1.
        for o in range(3):
            q = 2*2**o/scale; out = out+amp*ndi.map_coordinates(g, [y*q+seed*17.3, x*q+seed*5.1], order=1, mode='grid-wrap'); amp *= .55
        return out*1.1
    # ---------- noise ----------
    def streak(s, angle=None, length=70, thick=1.3):
        """Brush-bristle noise, uniform 0..1, running along `angle` degrees."""
        angle = s.angle if angle is None else angle+s.roll
        k = (int(round(angle/6)*6) % 180, length, thick, s.ss)
        if k not in _BANK:
            r = np.random.default_rng([k[0], int(k[1]*10), int(k[2]*10)]); hh, ww = s.h+int(150*s.ss), s.w+int(260*s.ss); n = int(np.hypot(ww, hh)/2)+8
            a = r.standard_normal((n, n)).astype(np.float32)
            a = ndi.gaussian_filter1d(a, length*s.ss/4, axis=1); a = ndi.gaussian_filter1d(a, thick*s.ss/2, axis=0)
            th = np.deg2rad(k[0]); c, si = np.cos(th), np.sin(th); m = np.array([[c, -si], [si, c]])/2; ctr = np.array([hh, ww])/2
            a = ndi.affine_transform(a, m, offset=np.array([n, n])/2-m@ctr, output_shape=(hh, ww), order=1, mode='reflect')
            a = (a-a.mean())/a.std(); _BANK[k] = np.clip(255*.5*(1+np.tanh(a*.85)), 0, 255).astype(np.uint8)
        if k not in s._n:
            r = np.random.default_rng(s.seed*31+k[0]); b = _BANK[k]   # a new offset per drawing makes the line boil
            if r.random() < .5: b = b[::-1, ::-1]
            oy, ox = int(r.integers(0, b.shape[0]-s.h+1)), int(r.integers(0, b.shape[1]-s.w+1)); s._n[k] = b[oy:oy+s.h, ox:ox+s.w].astype(np.float32)/255
        return s._n[k]
    def cloud(s, scale=60, seed=0):
        k = ('c', scale, seed)
        if k not in s._n:
            r = np.random.default_rng(seed+991); out = np.zeros((s.h, s.w), np.float32); amp = 1
            for o in range(4):
                c = max(2, scale*s.ss/2**o); g = r.standard_normal((int(s.h/c)+4, int(s.w/c)+4)).astype(np.float32)
                yy, xx = np.mgrid[0:s.h, 0:s.w].astype(np.float32)/c
                out += amp*ndi.map_coordinates(g, [yy+1, xx+1], order=1); amp *= .55
            s._n[k] = (out-out.mean())/out.std()
        return s._n[k]
    # ---------- masks ----------
    def _mask(s, draw):
        surf = skia.Surface(s.w, s.h); c = surf.getCanvas(); c.clear(0xFF000000); c.scale(s.ss, s.ss)
        c.concat(skia.Matrix.MakeAll(float(s.R[0, 0]), float(s.R[0, 1]), float(s.t[0]), float(s.R[1, 0]), float(s.R[1, 1]), float(s.t[1]), 0, 0, 1))
        draw(c, skia.Paint(Color=0xFFFFFFFF, AntiAlias=True)); return surf.toarray()[:, :, 0] > 127
    def poly(s, pts, smooth=False, wob=0):
        p = spline(pts, closed=True) if smooth else np.asarray(pts, float)
        if wob: p = p+s.rng.normal(0, wob, p.shape)
        path = skia.Path(); path.addPoly([skia.Point(*map(float, q)) for q in p], True)
        return s._mask(lambda c, pt: c.drawPath(path, pt))
    def blob(s, pts, wob=0): return s.poly(pts, True, wob)
    def oval(s, cx, cy, rx, ry, rot=0):
        def d(c, p): c.save(); c.translate(cx, cy); c.rotate(rot); c.drawOval(skia.Rect(-rx, -ry, rx, ry), p); c.restore()
        return s._mask(d)
    def limb(s, pts, radii):
        p = spline(pts, 40); r = np.interp(np.linspace(0, 1, len(p)), np.linspace(0, 1, len(radii)), radii)
        def d(c, pt):
            for i in range(len(p)-1):
                k = max(1, int(np.hypot(*(p[i+1]-p[i]))/max(1.0, r[i]*.12)))
                for j in range(k):
                    u = j/k; q = p[i]*(1-u)+p[i+1]*u; c.drawCircle(float(q[0]), float(q[1]), float(max(.3, r[i]*(1-u)+r[i+1]*u)), pt)
            c.drawCircle(float(p[-1][0]), float(p[-1][1]), float(max(.3, r[-1])), pt)
        return s._mask(d)
    # ---------- paint ----------
    def put(s, m, tone): s.ids[m] = tone
    def grow(s, m, px):
        """Dilate by px world units, working only inside the shape's own box."""
        ys, xs = np.where(m); o = np.zeros_like(m)
        if not len(ys): return o
        k = max(1, int(round(px*s.ss*s.z))); sl = (slice(max(0, ys.min()-k-1), ys.max()+k+2), slice(max(0, xs.min()-k-1), xs.max()+k+2))
        o[sl] = ndi.distance_transform_edt(~m[sl]) <= k; return o
    def normals(s, m, inflate):
        ys, xs = np.where(m)
        if not len(ys): return None
        p = 6; y0, y1, x0, x1 = max(0, ys.min()-p), min(s.h, ys.max()+p), max(0, xs.min()-p), min(s.w, xs.max()+p)
        sl = (slice(y0, y1), slice(x0, x1)); d = ndi.distance_transform_edt(m[sl])
        R = max(2, min(inflate*s.ss*s.z, d.max())); d = ndi.gaussian_filter(d, max(1, R*.07))
        gy, gx = np.gradient(d); g = np.hypot(gx, gy)+1e-5; u = 1-np.clip(d/R, 0, 1)
        return sl, -gx/g*u, -gy/g*u, np.sqrt(1-u*u)
    def form(s, m, ramp=(BLACK, DARK, MID, LIGHT, PAPER), cuts=(.3, .52, .72, .9), inflate=60, warm=1., cool=.62,
             rough=.13, angle=None, outline=3.5, warm_cut=(.2, .36, .56, .8), warm_ramp=(EMBER, RED, ORANGE, AMBER), gain=1., flat=0):
        """Inflate a flat mask into a rounded form, light it, and break it into torn flat tones."""
        if outline: s.put(s.grow(m, outline) & ~m, BLACK)
        r = s.normals(m, inflate)
        if r is None: return
        sl, nx, ny, nz = r; mm = m[sl]; st = ((s.streak(angle)[sl]-.5)*2*(.45+.55*np.clip(s.cloud(90)[sl]+.4, 0, 1.6))+s.cloud(26, 3)[sl]*.22)*rough
        c = np.array(s.cool, float); c /= np.linalg.norm(c); c[:2] = s.R@c[:2]/s.z
        v = np.clip(nx*c[0]+ny*c[1]+nz*c[2], 0, 1)*cool+flat+st*.8
        out = np.full(mm.shape, ramp[0], np.uint8)
        for t, k in zip(cuts, ramp[1:]): out[v > t] = k
        if s.warm is not None and warm:
            lx, ly = s.R@np.array(s.warm[:2], float)+s.t; lz = s.warm[2]*s.z; yy, xx = np.mgrid[sl[0], sl[1]]/s.ss
            dx, dy = lx-xx, ly-yy; n = np.sqrt(dx*dx+dy*dy+lz*lz)
            w = np.clip((nx*dx+ny*dy+nz*lz)/n, 0, 1)*warm*gain+st*.8
            for t, k in zip(warm_cut, warm_ramp): out[w > t] = k
        s.ids[sl][mm] = out[mm]
    def stroke(s, pts, w=4, tone=PAPER, dry=.35, taper=(0, 1, .9, 0), clip=None):
        m = s.limb(pts, [max(.35, w*t/2) for t in taper])
        if dry:
            a, b = np.asarray(pts[0], float), np.asarray(pts[-1], float); ang = -np.degrees(np.arctan2(*(b-a)[::-1]))
            m &= s.streak(-ang, 60, 1.0) > dry*.75
        if clip is not None: m &= clip
        s.put(m, tone)
    def drops(s, n, box, size=(1, 7), tone=PAPER, angle=0, stretch=3., spread=14):
        x0, y0, x1, y1 = box; r = s.rng; surf = skia.Surface(s.w, s.h); c = surf.getCanvas(); c.clear(0xFF000000); c.scale(s.ss, s.ss)
        c.concat(skia.Matrix.MakeAll(float(s.R[0, 0]), float(s.R[0, 1]), float(s.t[0]), float(s.R[1, 0]), float(s.R[1, 1]), float(s.t[1]), 0, 0, 1)); pt = skia.Paint(Color=0xFFFFFFFF, AntiAlias=True)
        for _ in range(n):
            x, y = r.uniform(x0, x1), r.uniform(y0, y1); a = size[0]+(size[1]-size[0])*r.random()**4; t = np.deg2rad(angle+r.normal(0, spread)); L = a*stretch*r.uniform(.8, 2.6)
            p = skia.Path(); d = np.array([np.cos(t), np.sin(t)]); q = np.array([-d[1], d[0]]); h = np.array([x, y])
            p.addPoly([skia.Point(*map(float, v)) for v in (h-d*L, h-d*a*.6+q*a*.8, h+d*a*.7+q*a*.3, h+d*a*.5-q*a*.5, h-d*a*.5-q*a*.7)], True); c.drawPath(p, pt)
        s.ids[surf.toarray()[:, :, 0] > 127] = tone
    def render(s, pal=COLOR):
        im = pal[s.ids]; g = np.random.default_rng(5).normal(0, 1, s.ids.shape).astype(np.float32); g = ndi.gaussian_filter(g, .8)
        lum = pal[s.ids].mean(-1)
        im = im+(g*(2.2+lum*.018))[..., None]+((s.streak(s.angle, 160, 2.2)-.5)*np.where(lum < 45, 9, 5))[..., None]
        return Image.fromarray(np.clip(im, 0, 255).astype(np.uint8)).resize((W, H), Image.LANCZOS)
    def save(s, path):
        s.render(COLOR).save(f"{path}-color.png"); s.render(MONO).save(f"{path}-bw.png")
