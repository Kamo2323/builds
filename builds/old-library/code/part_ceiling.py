"""Ceiling with its beams, braces and the reading room arch.

The boards, the friezes and the oak are photographs. prep/ceiling/ holds the scripts that made the pictures in
assets_ceiling/. This file holds the shapes. build(g) makes the closed roof and, for grey previews, plain timbers.
objects(grey) makes the real timbers with numpy. pieces() needs no Blender.
"""
from math import sin, cos, pi, tau
from pathlib import Path
import numpy as np
import kit
import layout as L

FOLDER = Path(__file__).resolve().parent/'assets_ceiling'
OAKS = ('oak0', 'oak1', 'oak2', 'oak3', 'oak4')
BAYS = tuple(f'panels{i}' for i in range(9))
PALETTE = {
    **{k: ((.20, .137, .087), .36, .62) for k in OAKS},
    **{k: ((.26, .19, .14), .50, .7) for k in BAYS},
    'frieze': ((.19, .135, .075), .45, .5),
    'carved': ((.17, .115, .073), .38, .6),
    'gilt': ((.36, .23, .09), .52, .42),
    'dark': ((.035, .024, .017), .10, .85),
}
# Brightness of each finish over its photograph. Change these after a render, the pictures can stay.
LIFT = {**{k: 1.30 for k in OAKS}, **{k: 1.25 for k in BAYS}, 'frieze': 1.25, 'carved': 1.30}
# ---- The plan of the boards. prep/ceiling/plan.py paints the pictures from the same numbers.
TRUSS = tuple(round(y-.605, 3) for y in L.ROWS)
RIB, PURLIN = .11, 3.70
XS = ((-6.08, -3.80, 2), (-3.60, -.14, 3), (.14, 3.60, 3), (3.80, 6.08, 2))
EDGES = (0.,)+TRUSS+(L.LENGTH,)
SLOPE = .51/L.HALF


def fields():
    for b, (a, c) in enumerate(zip(EDGES, EDGES[1:])):
        y0, y1 = a+(RIB if b else .06), c-(RIB if c < L.LENGTH else .06)
        for x0, x1, n in XS:
            yield b, x0, x1, n, y0, y1, max(2, round((y1-y0)/1.0))


def nodes(rng, f):
    """Where the battens cross. No two are quite in line."""
    b, x0, x1, n, y0, y1, m = f
    X = np.linspace(x0, x1, n+1)[None].repeat(m+1, 0)
    Y = np.linspace(y0, y1, m+1)[:, None].repeat(n+1, 1)
    e, d = rng.normal(0, .007, (2, n+1)), rng.normal(0, .007, (2, m+1))
    e[:, [0, -1]] *= .3
    d[:, [0, -1]] *= .3
    v, u = np.linspace(0, 1, m+1)[:, None], np.linspace(0, 1, n+1)[None]
    return X+e[0][None]*(1-v)+e[1][None]*v, Y+d[0][:, None]*(1-u)+d[1][:, None]*u


def roof(x):
    return L.HEIGHT-np.abs(x)*SLOPE


# ---- Finishes
def finish(key, grey):
    if grey:
        return kit.simple(key, PALETTE[key], True)
    from shade import Shade
    s = Shade('Hall | Ceiling '+key)
    s.mat.diffuse_color = (*PALETTE[key][0], 1)
    if key == 'dark':
        return s.surface(s.principled((*PALETTE[key][0], 1), .85))
    uv = s.node('TexCoord').outputs['UV']
    wear = s.node('SeparateXYZ')
    s.plug(wear, 0, s.node('Attribute', attribute_name='Wear').outputs['Vector'])
    soot, dust = wear.outputs[0], wear.outputs[1]
    p = s.node('NewGeometry').outputs['Position']
    light = s.line(soot, -.86, 1., True)
    if key in BAYS:
        # Distemper and thin oil paint on pine. The picture already carries soot, damp and shakes.
        tint = s.tone(s.photo(FOLDER/f'bay{key[6:]}.jpg', uv, True), (LIFT[key],)*3+(1.,))
        rough = s.smooth(s.noise(p, 3.1, 4.), .3, .7, .56, .74)
        value = s.node('RGBToBW')
        s.plug(value, 0, tint)
        return s.surface(s.principled(s.tone(tint, light), rough, s.bump(value.outputs[0], .0012, .5), Specular_IOR_Level=.32))
    if key == 'gilt':
        # Oil gilding on red bole. Rubbed high places, black hollows.
        rub = s.smooth(s.noise(p, 23., 5., .66, .4), .50, .66)
        tint = s.mix((.40, .255, .095, 1.), (.155, .066, .038, 1.), rub)
        tint = s.tone(tint, s.smooth(s.noise(p, 6., 4.), .25, .75, .62, 1.15))
        tint = s.tone(tint, light)
        rough = s.add(s.line(rub, .26, .40), s.mul(soot, .3))
        return s.surface(s.principled(tint, rough, s.bump(s.noise(p, 70., 4.), .0012, .5), Metallic=s.line(rub, -.5, .5, True)))
    name = {'frieze': 'frieze', 'carved': 'carved'}.get(key, key)
    tint = s.tone(s.photo(FOLDER/f'{name}.jpg', uv, True), (LIFT[key],)*3+(1.,))
    value = s.node('RGBToBW')
    s.plug(value, 0, tint)
    tint = s.tone(tint, light)
    if key != 'frieze':
        tree = s.node('SeparateXYZ')
        s.plug(tree, 0, s.node('Attribute', attribute_name='Tree').outputs['Vector'])
        age, shine = tree.outputs[0], tree.outputs[1]
        # Age of the tree: 0 is black with smoke, .5 is the photograph, 1 is a pale piece put in later.
        old = s.mix((.36, .33, .32, 1.), (1., 1., 1., 1.), s.line(age, 2., 0., True))
        tint = s.mix(tint, s.mix(old, (1.80, 1.72, 1.52, 1.), s.line(age, 2., -1., True)), 1., 'MULTIPLY')
    if key in OAKS:
        # Pores and fibres finer than the photograph. Lengths in metres: u runs 12.6 along the grain, v 1.76 across.
        pore = s.noise(s.stretch(uv, (12.6*11., 1.76*430., 0.)), 1., 2., .55)
        fibre = s.noise(s.stretch(uv, (12.6*2.6, 1.76*120., 0.)), 1., 3., .6)
        grain = s.mul(s.smooth(pore, .30, .52, .62, 1.06), s.smooth(fibre, .3, .7, .80, 1.18))
        tint = s.tone(tint, grain)
    tint = s.mix(tint, (.30, .255, .195, 1.), s.mul(dust, .55))
    relief = s.photo(FOLDER/f'{name}_h.jpg', uv)
    if key == 'frieze':
        rough = s.line(value.outputs[0], -.45, .62)
        return s.surface(s.principled(tint, rough, s.bump(relief, .010, .7), Specular_IOR_Level=.5))
    # Oak keeps a dull shine where hands and wax have been, and none in the grey places.
    rough = s.add(s.smooth(s.noise(p, 2.3, 4., .6), .3, .7, .60, .80), s.mul(dust, .2))
    rough = s.add(rough, s.mul(shine, -.36))
    if key == 'carved':
        return s.surface(s.principled(tint, rough, s.bump(relief, .012, .75), Specular_IOR_Level=.36))
    fine = s.bump(grain, .0011, .8)
    return s.surface(s.principled(tint, rough, s.bump(relief, .0045, .75, fine), Specular_IOR_Level=.36))


# ---- Shapes in plain numpy
def ease(x, a, b):
    t = np.clip((x-a)/(b-a), 0, 1)
    return t*t*(3-2*t)


def wave(rng, s, size):
    """Smooth random curve along s, about -1 to 1, with bumps of the given size in metres."""
    s = np.asarray(s, float)
    n = int(np.ptp(s)/size)+4
    k = rng.uniform(-1, 1, n)
    q = (s-s.min())/size
    i = q.astype(int)
    t = q-i
    t = t*t*(3-2*t)
    return k[i]*(1-t)+k[i+1]*t


def scallop(rng, s, g, a, b):
    """Shallow facets, a long and b wide, as an adze leaves them. Rows are shifted against each other."""
    j = np.floor(g/b).astype(int)
    off = rng.uniform(0, a, j.max()-j.min()+3)[j-j.min()]
    q = (s[:, None]+off[None])/a
    i = np.floor(q).astype(int)
    tilt = rng.uniform(-1, 1, (i.max()-i.min()+2, j.max()-j.min()+2))
    u, v = q-i-.5, (g/b-j-.5)[None]
    return (u*u*4-.33)*.7+(v*v*4-.33)*.45+tilt[i-i.min(), (j-j.min())[None]]*u*1.3


def section(points, step=.052, arris=.0032):
    """Closed outline in (side, up), counterclockwise. Square corners get a narrow flat arris.
    Returns the points, how far each one turns (sine, for the bruises) and whether the shading breaks there."""
    p = np.array(points, float)
    out, corner, sharp = [], [], []
    n = len(p)
    d = np.roll(p, -1, 0)-p
    size = np.hypot(*d.T)
    d = d/size[:, None]
    angle = [np.arctan2(d[i-1, 0]*d[i, 1]-d[i-1, 1]*d[i, 0], d[i-1]@d[i]) for i in range(n)]
    cut = [arris if abs(angle[i]) > .75 and min(size[i-1], size[i]) > .016 else 0. for i in range(n)]
    for i in range(n):
        j = (i+1) % n
        a, b = p[i]+d[i]*cut[i], p[j]-d[i]*cut[j]
        turn = float(np.sin(angle[i]))
        if cut[i]:
            out.append(p[i]-d[i-1]*cut[i])
            corner.append(turn)
            sharp.append(True)
        out.append(a)
        corner.append(turn)
        sharp.append(abs(angle[i]) > .56)
        if size[i] > .035:
            e = np.hypot(*(b-a))
            m = max(1, int(np.ceil((e-.024)/step)))
            for q in [.012/e]+[(.012+(e-.024)*k/m)/e for k in range(1, m)]+[1-.012/e]:
                out.append(a+(b-a)*q)
                corner.append(0.)
                sharp.append(False)
    return np.array(out), np.array(corner), np.array(sharp)


def beam_section(w, h, small=False):
    """A moulded timber: hollow and roll on both lower edges, a flat band under the middle."""
    k = 1. if not small else .72
    half = [(w/2, h/2), (w/2, -h/2+.125*k), (w/2-.014*k, -h/2+.122*k)]
    cx, cy, r = w/2-.014*k, -h/2+.062*k, .056*k
    half += [(cx-r*sin(a), cy+r*cos(a)) for a in np.linspace(.12, pi/2, 7)]                      # the hollow
    half += [(cx-r*.98, cy-.012*k)]
    bx, by, q = cx-r-.004*k, cy-.036*k, .025*k
    half += [(bx+q*cos(a), by+q*sin(a)) for a in np.linspace(.9, -2.0, 9)]                        # the roll
    x = max(.012, bx-.034*k)
    half += [(x, by-.004*k), (x, -h/2)]
    return [(x, y) for x, y in reversed(half)]+[(-x, y) for x, y in half]


NEW, BLACK = (.95, .0), (.06, .95)           # age and shine: a pale piece put in later, a timber black with smoke
# Repairs and odd trees that the film shows: truss or bay, piece, side.
WOODS = {(2, 'tie'): (.40, .45), (6, 'tie'): (.42, .3), (3, 'tie'): (.55, .15), (2, 'brace', 1): (.56, .30), (2, 'post', 1): (.44, .20), (3, 'brace', 1): NEW, (3, 'brace', -1): BLACK, (4, 'tie'): BLACK, (5, 'tie'): (.62, .10),
         (2, 'purlin', -1): BLACK, (2, 'purlin', 0): (.52, .35), (2, 'purlin', 1): (.60, .10), (3, 'purlin', 0): NEW, (4, 'purlin', 1): NEW, (4, 'brace', -1): (.64, .0)}
SCARF = {2: (-6.24, -2.75), 6: (3.1, 6.24)}      # rotten beam ends that were cut off and replaced, with iron plates over the joint


def frame(path, up):
    t = np.gradient(path, axis=0)
    t /= np.linalg.norm(t, axis=1)[:, None]
    up = up-(up*t).sum(1)[:, None]*t
    up /= np.linalg.norm(up, axis=1)[:, None]
    return t, up, np.cross(t, up)


class Work:
    """Collects quads by object name and material."""
    def __init__(self, detail=1.):
        self.detail, self.parts = detail, {}
        self.tree, self.woods, self.same = (.5, .3), np.random.default_rng(1604), None

    def pick(self, wish=None):
        """Choose the tree for the next pieces. Most are alike, a few were put in later, a few are black with smoke."""
        q = self.woods.random()
        self.tree = self.same or wish or (NEW if q < .09 else BLACK if q < .20 else (self.woods.uniform(.30, .66), self.woods.uniform(.05, .55)))

    def add(self, label, key, V, F, UV, wear=None):
        V = np.asarray(V, float).reshape(-1, 3)
        F = np.asarray(F, int).reshape(-1, 4)
        UV = np.asarray(UV, float).reshape(-1, 2)
        if wear is None:
            wear = np.zeros((len(V), 2))
        w = np.asarray(wear, float).reshape(-1, 2).copy()
        if key not in BAYS:
            w[:, 0] = 1-(1-np.clip(w[:, 0], 0, .95))*(1-soot(V))
        tree = np.repeat(np.array([self.tree], float), len(V), 0)
        self.parts.setdefault((label, key), []).append((V, F, UV, np.clip(w, 0, 1), tree))

    def merged(self):
        for (label, key), got in self.parts.items():
            n = np.cumsum([0]+[len(g[0]) for g in got])
            yield (label, key, np.concatenate([g[0] for g in got]), np.concatenate([g[1]+k for g, k in zip(got, n)]),
                   *(np.concatenate([g[i] for g in got]) for i in (2, 3, 4)))

    def grid(self, label, key, P, UV, wear=None, inside=None):
        """A sheet of (n, m) points. inside is a point behind the sheet, so all faces look away from it."""
        n, m = P.shape[:2]
        i = np.arange(n*m).reshape(n, m)
        F = np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)
        if inside is not None:
            q = P.reshape(-1, 3)[F]
            nrm = np.cross(q[:, 2]-q[:, 0], q[:, 3]-q[:, 1])
            if (nrm*(q.mean(1)-np.asarray(inside))).sum() < 0:
                F = F[:, ::-1]
        self.add(label, key, P, F, UV, wear)

    def timber(self, label, key, path, up, outline, rng, adze=.0016, wander=.006, rub=.006, dust=0., start=None, ends=False, tree=None, skew=(0., 0.)):
        """Sweep an outline along a path. Edges waver, faces keep the marks of the adze, arrises are bruised."""
        self.pick(tree)
        path, up = np.asarray(path, float), np.asarray(up, float)
        if up.ndim == 1:
            up = np.repeat(up[None], len(path), 0)
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))])
        t, u, side = frame(path, up)
        o, corner, sharp = section(outline, .052/self.detail)
        o = np.concatenate([o, o[:1]])
        corner = np.concatenate([corner, corner[:1]])
        g = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(o, axis=0).T))])
        d = np.gradient(o, axis=0)
        d[0] = d[-1] = o[1]-o[-2]
        nrm = np.stack([d[:, 1], -d[:, 0]], 1)
        nrm /= np.hypot(*nrm.T)[:, None]+1e-9
        size = np.ptp(o, axis=0)
        flat = np.clip((np.minimum(np.abs(np.gradient(g)), .05)-.012)/.03, .12, 1)
        push = adze*flat[None]*scallop(rng, s, g, .115, .075)
        push += .45*adze*np.stack([wave(rng, s, .6) for _ in range(4)], 1)[:, (np.arange(len(o))*4//len(o))]
        worn = np.clip(.25+.9*wave(rng, s, .35)+.6*wave(rng, s, .09), .12, 1.6)
        push -= rub*.5*worn[:, None]*np.clip(corner, 0, 1)[None]
        push[:, -1] = push[:, 0]
        a = o[None, :, 0]*(1+.012*wave(rng, s, 1.1))[:, None]+wander*wave(rng, s, 1.7)[:, None]+push*nrm[None, :, 0]
        b = o[None, :, 1]*(1+.010*wave(rng, s, 1.3))[:, None]+wander*.8*wave(rng, s, 2.1)[:, None]+push*nrm[None, :, 1]
        P = path[:, None]+a[..., None]*side[:, None]+b[..., None]*u[:, None]
        for k, far in zip(skew, (s, s[-1]-s)):                                 # a slanting cut at the first or last end
            P += (k*np.clip(1-far/1.1, 0, 1))[:, None, None]*b[..., None]*t[:, None]
        begin = rng.uniform(0, 12.6) if start is None else start
        UV = np.stack([np.repeat(((s+begin)/12.6)[:, None], len(o), 1), np.repeat((g/1.76+rng.integers(4)*.25)[None], len(s), 0)], -1)
        deep = np.full(len(o), rng.uniform(0, .10))
        hull = np.maximum(np.abs(o[:, 0])/(size[0]/2), np.abs(o[:, 1])/(size[1]/2))
        deep += .75*ease(1-hull, .04, .30)
        # Dust lies on every upper side.
        top = dust*np.clip(nrm[:, 1], 0, 1)
        wear = np.stack([np.repeat(deep[None], len(s), 0), np.repeat(top[None], len(s), 0)], -1)
        # Two rows of points along every arris, one for each side, so that the light breaks there.
        cols = np.repeat(np.arange(len(o)), 1+np.r_[False, sharp[1:], False])
        i = np.arange(len(s)*len(cols)).reshape(len(s), len(cols))[:, :]
        keep = np.nonzero(np.diff(cols))[0]
        F = np.stack([i[:-1][:, keep], i[1:][:, keep], i[1:][:, keep+1], i[:-1][:, keep+1]], -1)
        q = P[:, cols].reshape(-1, 3)[F]
        mid = (path[:-1]+path[1:])[:, None]/2
        if (np.cross(q[:, :, 2]-q[:, :, 0], q[:, :, 3]-q[:, :, 1])*(q.mean(2)-mid)).sum() < 0:
            F = F[..., ::-1]
        self.add(label, key, P[:, cols], F, UV[:, cols], wear[:, cols])
        if ends:
            for k in (0, -1):
                c = P[k].mean(0)
                m = len(o)-1
                ring = np.concatenate([P[k][:-1], (P[k][:-1]+c)/2])
                i = np.arange(m)
                F = np.stack([i, (i+1) % m, m+(i+1) % m, m+i], 1)
                j = np.arange(0, m-1, 2)
                fan = np.stack([m+j, m+j+1, m+(j+2) % m, np.full(len(j), 2*m)], 1)
                F = np.concatenate([F, fan])
                self.add(label, key, np.concatenate([ring, c[None]]), F if k else F[:, ::-1],
                         np.concatenate([ring, c[None]])@np.array([[.08, .0], [.0, .3], [.05, .3]]))

    def box(self, label, key, c, size, rng, turn=0., chip=.0015, wear=(0., 0.)):
        """A small squared piece. Every corner is a little off."""
        x, y, z = np.asarray(size)/2
        q = np.array([(i, j, k) for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)], float)*(x, y, z)+rng.normal(0, chip, (8, 3))
        q = np.stack([q[:, 0]*cos(turn)-q[:, 1]*sin(turn), q[:, 0]*sin(turn)+q[:, 1]*cos(turn), q[:, 2]], 1)+np.asarray(c)
        f = np.array([(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
        V = q[f].reshape(-1, 3)
        uv = np.array([(0, 0), (1, 0), (1, 1), (0, 1)], float)
        UV = np.concatenate([uv*(max(size)/12.6, .05)+rng.uniform(0, 1, 2) for _ in f])
        self.add(label, key, V, np.arange(24).reshape(6, 4), UV, np.repeat([wear], 24, 0))


def soot(V):
    """Smoke climbs the walls, gathers above the windows and stays under the roof."""
    x, y, z = V[:, 0], V[:, 1], V[:, 2]
    wall = np.clip(6.2-np.abs(x), 0, 9)
    up = np.max([np.exp(-((y-(r-1.6))/.75)**2) for r in L.ROWS], axis=0)
    a = (.20+.25*up)*np.exp(-wall/.55)*ease(z, 4.7, 5.8)
    b = .17*ease(z, 5.55, 6.15)
    c = .10*(sin_mix(x*1.3+y*.7, z*2.1)+sin_mix(y*1.9, x*.8+z))
    return np.clip(a+b+c, 0, .7)


def sin_mix(a, b):
    return .5*(np.sin(a*1.7+1.3*np.sin(b*1.1))+np.sin(b*2.3+a*.6))


def rosette(w, label, key, c, out, right, radius, height, petals, rng, rings=2, detail=1., dirt=.72):
    """A carved flower: petals with a rib and curled tips round a knob. out is the way it looks."""
    n, m = max(16, int(petals*8*detail)), 9
    r = np.linspace(0, 1, m)[:, None]
    a = np.linspace(0, tau, n+1)[None]
    off = rng.uniform(0, tau)
    lobe = np.abs(cos(1.)*0+np.cos(petals*(a+off)/2))
    rim = 1-.20*(1-lobe)**1.5+.03*np.sin(a*3+off*2)
    h = .55*np.exp(-(r/.20)**4)+.62*np.sin(np.clip((r-.2)/.8, 0, 1)*pi)**.8*(.35+.65*lobe**.6)
    if rings > 1:
        inner = np.abs(np.cos(petals*(a+off+pi/petals)/2))
        h = np.maximum(h, .85*np.exp(-((r-.38)/.15)**2)*(.35+.65*inner))
    h -= .13*np.exp(-((lobe-1)/.10)**2)*ease(r, .3, .6)*ease(1-r, .02, .2)
    h = np.where(r > .995, -.15, h)*(1+.10*rng.normal(size=(1, 1)))
    out, right = np.asarray(out, float), np.asarray(right, float)
    out /= np.linalg.norm(out)
    up = np.cross(out, right)
    P = np.asarray(c)+(r*rim*radius)[..., None]*(np.cos(a)[..., None]*right+np.sin(a)[..., None]*up)+(h*height)[..., None]*out
    wear = np.stack([np.clip(dirt-1.0*h, 0, .8), np.zeros_like(h)], -1)
    UV = np.stack([(np.cos(a)*r*rim*radius+c[0]+c[1]*.37)/12.6, (np.sin(a)*r*rim*radius+c[1])/1.76], -1)
    w.grid(label, key, P, UV, wear, np.asarray(c)-out*radius)


def line(a, b, step):
    n = max(2, int(np.linalg.norm(np.subtract(b, a))/step)+1)
    return np.asarray(a, float)+(np.asarray(b, float)-np.asarray(a, float))*np.linspace(0, 1, n)[:, None]


# ---- The ceiling
def boards(w):
    """Panels of two boards, their battens and the knobs on the crossings. All take their colour from above, straight down."""
    lay, rng = np.random.default_rng(77), np.random.default_rng(12)
    for f in fields():
        X, Y = nodes(lay, f)
        b, n, m = f[0], f[3], f[6]
        label, key = f'Painted boards {b}', BAYS[b]
        a, c = EDGES[b], EDGES[b+1]

        def put(P, wear=None):
            UV = np.stack([(P[..., 0]+6.2)/12.4, (P[..., 1]-a)/(c-a)], -1)
            w.grid(label, key, P, UV, wear, P.reshape(-1, 3).mean(0)+(0, 0, 1.))
        for j in range(m):
            for i in range(n):
                q = np.array([(X[j, i], Y[j, i]), (X[j, i+1], Y[j, i+1]), (X[j+1, i+1], Y[j+1, i+1]), (X[j+1, i], Y[j+1, i])])
                for lo, hi in ((0., .497), (.503, 1.)):
                    u, v = np.meshgrid(np.linspace(0, 1, 9), np.linspace(lo, hi, 6))
                    u, v = u.T, v.T
                    xy = ((1-u)*(1-v))[..., None]*q[0]+(u*(1-v))[..., None]*q[1]+(u*v)[..., None]*q[2]+((1-u)*v)[..., None]*q[3]
                    k = (v-lo)/(hi-lo)*2-1
                    # Boards cup, twist and sag. One stands a few millimetres below the other.
                    dip = rng.uniform(0, .005)+rng.uniform(-.002, .006)*(k*k-.4)+rng.normal(0, .0022)*k*(2*u-1)+.004*np.sin(pi*u)*rng.uniform(-.3, 1)
                    put(np.concatenate([xy, (roof(xy[..., 0])-.004-dip)[..., None]], -1))
        prof = np.array([(-.047, .002), (-.040, .012), (-.027, .017), (-.024, .027), (-.014, .031), (0, .033), (.014, .031), (.024, .027), (.027, .017), (.040, .012), (.047, .002)])

        def batten(p, q, drop):
            path = line(p, q, .16)
            s = np.linspace(0, 1, len(path))*np.linalg.norm(np.subtract(q, p))
            d = (np.subtract(q, p))/np.linalg.norm(np.subtract(q, p))
            o = np.array([-d[1], d[0]])
            side = prof[None, :, 0]+(.0025*wave(rng, s, .5))[:, None]
            xy = path[:, None]+side[..., None]*o
            z = roof(xy[..., 0])-prof[None, :, 1]-drop-.0022*(1+wave(rng, s, .4))[:, None]
            put(np.concatenate([xy, z[..., None]], -1))
        for i in range(n+1):
            for j in range(m):
                batten((X[j, i], Y[j, i]), (X[j+1, i], Y[j+1, i]), 0.)
        for j in range(m+1):
            batten((X[j, 0], Y[j, 0]), (X[j, n], Y[j, n]), .0015)
        for x, y in zip(X.ravel(), Y.ravel()):
            if rng.random() < .05:
                continue            # a few knobs have dropped off
            r, h = rng.uniform(.023, .028), rng.uniform(.016, .023)
            e, t = np.meshgrid(np.linspace(0, pi/2, 5), np.linspace(0, tau, 11))
            P = np.stack([x+r*np.cos(e)*np.cos(t), y+r*np.cos(e)*np.sin(t), roof(np.full_like(e, x))-.033-h*np.sin(e)], -1)
            w.grid(f'Knobs {b}', 'gilt', P, np.zeros((*e.shape, 2)), np.stack([.45*np.cos(e), 0*e], -1), (x, y, roof(x)))


def roof_timbers(w):
    """Ridge, side purlins and the moulded ribs over the trusses, each piece from another tree."""
    rng = np.random.default_rng(21)
    for b, (a, c) in enumerate(zip(EDGES, EDGES[1:])):
        for x, wd, h in ((0., .27, .225), (-PURLIN, .205, .175), (PURLIN, .205, .175)):
            y0, y1 = a+(.10 if b else -.02), c-(.10 if c < L.LENGTH else -.02)
            e = rng.normal(0, .006, 2)
            path = line((x+e[0], y0, roof(x)-h/2+.012), (x+e[1], y1, roof(x)-h/2+.012), .05/w.detail)
            path[:, 2] -= .010*np.sin(np.linspace(0, pi, len(path)))
            w.timber(f'Purlins {b}', OAKS[rng.integers(5)], path, (0, 0, 1), beam_section(wd, h, True), rng, wander=.004, tree=WOODS.get((b, 'purlin', int(np.sign(x)))))
    for y in TRUSS:
        for s in (-1, 1):
            path = line((s*.02, y, roof(.02)-.060), (s*6.22, y, roof(6.22)-.060), .05/w.detail)
            w.timber('Ribs', OAKS[rng.integers(5)], path, (0, 0, 1), beam_section(.225, .15, True), rng, wander=.004)
        for x in (-PURLIN, 0., PURLIN):
            rosette(w, 'Roof bosses', 'gilt', (x, y, roof(x)-(.17 if x else .235)), (0, 0, -1), (1, 0, 0), .150 if x else .19, .06, 6 if x else 8, rng, detail=w.detail)
    for y, d in ((.045, 1), (L.LENGTH-.045, -1)):
        for s in (-1, 1):
            path = line((s*.02, y, roof(.02)-.075), (s*6.22, y, roof(6.22)-.075), .06/w.detail)
            w.timber('Ribs', OAKS[rng.integers(5)], path, (0, 0, 1), beam_section(.16, .17, True), rng, wander=.004)


SOFFIT, CAMBER = 5.465, .10


def soffit(x):
    return SOFFIT+CAMBER*(1-(np.abs(x)/6.2)**2)


FOOT, CROWN, SPRING = 6.00, 1.55, 4.06       # the braces: wall end, middle of the ellipse, height of the foot
TENON = 1.16                                 # they run up into the tie beam at this angle, so no end is ever seen


def brace_line(n):
    """From the wall post up to the tie beam, as naturally bent oak grows."""
    a = np.linspace(-.02, TENON, n)
    b = (float(soffit(3.4))+.125-SPRING)/sin(TENON)
    x = CROWN+(FOOT-CROWN)*np.cos(a)
    z = SPRING+b*np.sin(a)
    q = np.gradient(np.stack([x, z], 1), axis=0)
    q /= np.hypot(*q.T)[:, None]
    return x, z, np.stack([-q[:, 1]*-1, q[:, 0]*-1], 1)      # x, z and the direction towards the wall and the roof


def trusses(w):
    relief = np.load(FOLDER/'carved.npy').astype(float)/255
    for k, y in enumerate(TRUSS):
        rng = np.random.default_rng(300+k)
        label = f'Truss {k}'
        oak = OAKS[(k*2+1) % 5]
        # Tie beam, a little arched, with a hollow full of small flowers.
        x = np.linspace(-6.24, 6.24, int(12.48/.045*w.detail)+1)
        h, wd = .37, .33
        sag = .020*wave(rng, x, 3.)
        path = np.stack([x, y+.010*wave(rng, x, 4.), soffit(x)+h/2+sag], 1)
        lo, hi = SCARF.get(k, (9., 9.))
        cuts = [(-9., 9., oak, (0., 0.))] if lo == 9. else [(-9., hi, OAKS[3], (0., 1.7)), (hi, 9., oak, (1.7, 0.))] if lo < -6 else [(-9., lo, oak, (0., 1.7)), (lo, 9., OAKS[3], (1.7, 0.))]
        woods = []
        for x0, x1, skin, skew in cuts:
            new = lo < 9. and (x0+x1)/2*(1 if lo > 0 else -1) > 0
            part = (x >= x0) & (x <= x1)
            w.timber(label, skin, path[part], (0, 0, 1), beam_section(wd, h), rng, adze=.0016, wander=.004, rub=.008, dust=.8, tree=NEW if new else WOODS.get((k, 'tie')), skew=skew)
            woods.append((x0, x1, w.tree))
        if lo < 9.:
            c = hi if lo < -6 else lo
            for e in (-.42, .40):
                z = float(soffit(c+e))+float(np.interp(c+e, x, sag))
                yy = float(np.interp(c+e, x, path[:, 1]))
                w.box(label+' iron', 'dark', (c+e, yy, z-.006), (.052, wd+.028, .010), rng, chip=.0012)
                for t in (-1, 1):
                    w.box(label+' iron', 'dark', (c+e, yy+t*(wd/2+.009), z+.186), (.050, .010, .392), rng, chip=.0014)
                    for v in (.165, .305):
                        peg(w, label+' iron', (c+e, yy+t*(wd/2+.014), z+v), (0, t, 0), rng, 'dark', 1.2)
        for s in (-1, 1):
            q = -5.75+rng.uniform(0, .1)
            gap = rng.uniform(-5, 5, 2)                 # two places where a run of flowers and teeth broke away
            while q < 5.8:
                if rng.random() > .06 and np.abs(q-gap).min() > .30:
                    z = float(soffit(q))+.078+float(np.interp(q, x, sag))
                    w.tree = next(g for x0, x1, g in woods if x0 <= q <= x1)
                    rosette(w, label+' flowers', oak, (q, y+s*(wd/2-.052), z), (0, s*1., -.75), (1, 0, 0), .047, .034, 4, rng, 1, w.detail*.7)
                q += rng.normal(.395, .010)
            # Battlements along the upper edge. A few are gone.
            q = -5.9
            while q < 5.92:
                if rng.random() > .04 and np.abs(q-gap*[-1, .6]).min() > .26:
                    z = float(soffit(q))+h+float(np.interp(q, x, sag))
                    w.box(label+' cresting', OAKS[(k+2) % 5], (q, y+s*(wd/2-.026), z+.022), (.066+rng.normal(0, .003), .036, .062), rng, chip=.002)
                q += .112
            w.timber(label+' cresting', OAKS[(k+2) % 5], np.stack([x, np.full_like(x, y+s*(wd/2-.024)), soffit(x)+h+sag-.012], 1)[::2], (0, 0, 1),
                     [(.026, .012), (-.026, .012), (-.026, -.012), (.026, -.012)], rng, adze=.0008, wander=.002, rub=.004)
        rosette(w, label+' boss', 'gilt', (0, y, float(soffit(0))+.012), (0, 0, -1), (1, 0, 0), .175, .10, 8, rng, 2, w.detail)
        # King post and its two bent struts. Short posts under the side purlins.
        top = float(soffit(0))+h
        w.timber(label, OAKS[(k+3) % 5], line((0, y, top-.02), (0, y, roof(0)-.19), .03/w.detail), (0, 1, 0), [(.10, -.115), (.115, -.10), (.115, .10), (.10, .115), (-.10, .115), (-.115, .10), (-.115, -.10), (-.10, -.115)], rng)
        for z, r in ((top+.03, .30), (roof(0)-.245, .31)):
            w.box(label, OAKS[(k+3) % 5], (0, y, z), (r, r, .05), rng, chip=.003)
        for s in (-1, 1):
            t = np.linspace(0, 1, int(26*w.detail)+3)
            path = np.stack([s*(.09+1.30*t), np.full_like(t, y), top+.10+(roof(1.39)-.10-top-.10)*(1-(1-t)**2.1)], 1)
            w.timber(label, OAKS[(k+4) % 5], path, (-s*.4, 0, 1), [(.055, .07), (-.055, .07), (-.055, -.05), (-.035, -.07), (.035, -.07), (.055, -.05)], rng, wander=.003)
            z = float(soffit(PURLIN))+h
            w.timber(label, OAKS[(k+3) % 5], line((s*PURLIN, y, z-.03), (s*PURLIN, y, roof(PURLIN)-.10), .03/w.detail), (0, 1, 0), [(.08, -.09), (.08, .09), (-.08, .09), (-.08, -.09)], rng)
        for s in (-1, 1):
            timber = OAKS[(k*3+(s > 0)+2) % 5]
            bx, bz, bn = brace_line(int(80*w.detail)+4)
            path = np.stack([s*bx, y+.006*wave(rng, bx, 1.5), bz], 1)
            w.timber(label, timber, path, np.stack([s*bn[:, 0], 0*bx, bn[:, 1]], 1), beam_section(.235, .235), rng, adze=.0010, wander=.005, rub=.006, dust=.7, tree=WOODS.get((k, 'brace', s)))
            w.tree = (float(w.woods.uniform(.36, .6)), .25)
            spandrel(w, label+' spandrels', relief, s, y, rng)
            # Wall post on a carved corbel.
            post = OAKS[(k*3+(s < 0)+1) % 5]
            path = line((s*6.095, y, 4.03), (s*6.095, y, float(soffit(6.1))+.02), .045/w.detail)
            w.timber(label, post, path, (-s, 0, 0), [(.125, -.12), (.125, .070), (.098, .092), (.060, .092), (.050, .080), (-.050, .080), (-.060, .092), (-.098, .092), (-.125, .070), (-.125, -.12)], rng, adze=.0012, wander=.003, rub=.006, tree=WOODS.get((k, 'post', s)))
            corbel(w, label+' corbels', post, relief, s, y, rng)
            for z in (SPRING-.03, SPRING+.13):
                for t in (-1, 1):
                    peg(w, label+' pegs', (s*(6.04+rng.normal(0, .008)), y+t*.119, z+rng.normal(0, .01)), (0, t, 0), rng)
            for q in (3.62, 3.86, 4.12, 5.98, 6.05):
                for t in (-1, 1):
                    peg(w, label+' pegs', (s*(q+rng.normal(0, .015)), y+t*(wd/2-.001), float(soffit(q))+.185+rng.normal(0, .03)), (0, t, 0), rng)


def peg(w, label, c, out, rng, key=None, size=1.):
    out = np.asarray(out, float)
    a = np.linspace(0, tau, 8)[None]
    r = np.array([1., .96, .8, .0])[:, None]*rng.uniform(.013, .017)*size
    h = np.array([-.01, .006, .009, .010])[:, None]*rng.uniform(.4, 1.6)
    right = np.array([1., 0, 0])
    up = np.cross(out, right)
    P = np.asarray(c)+(r*np.cos(a))[..., None]*right+(r*np.sin(a))[..., None]*up+(h+0*a)[..., None]*out
    w.grid(label, key or OAKS[3], P, np.stack([r*np.cos(a)+c[0], r*np.sin(a)+c[1]], -1)*.3, np.full((*(r*a).shape, 2), (.35, 0.)), np.asarray(c)-out)


def carve(relief, band, along, down, flip=False):
    """Height and picture place of a carved band. along and down count in band heights."""
    U = (along % 11.3)/11.3
    if flip:
        U = 1-U
    row = np.floor(np.maximum(down, 0))
    V = ((band+row) % 3+np.clip(down-row, .012, .985))/3
    h, w = relief.shape
    a, b = V*h-.5, np.clip(U*w-.5, 0, w-1.001)
    i, j = np.clip(a.astype(int), 0, h-2), b.astype(int)
    p, q = a-i, b-j
    H = relief[i, j]*(1-p)*(1-q)+relief[i+1, j]*p*(1-q)+relief[i, j+1]*(1-p)*q+relief[i+1, j+1]*p*q
    return H, np.stack([U, 1-V], -1), np.stack([.30*(1-H), 0*H], -1)


def fitted(x, tall, least):
    """How far along a band each x is, when the leaves shrink with the height of the field, as a carver lays them out."""
    rate = 1/np.maximum(tall, least)
    return np.concatenate([[0], np.cumsum((rate[1:]+rate[:-1])/2*np.abs(np.diff(x)))])


def spandrel(w, label, relief, s, y, rng):
    """The carved board that fills the corner between brace, post and tie beam. Leaves and beasts stand 22 mm proud."""
    m = int(190*w.detail)+4
    bx, bz, _ = brace_line(400)
    x = np.linspace(3.55, 6.04, m)
    low = np.interp(x, bx[::-1], bz[::-1])+.02
    high = soffit(x)+.05
    n = int(80*w.detail)+4
    X = np.repeat(x[:, None], n, 1)
    Z = high[:, None]+(low-high)[:, None]*np.linspace(0, 1, n)[None]
    # Only stretches of the bands with leaves. At this size a beast reads as a lump.
    band, start, flip = ((0, 0., False), (0, 7.2, False), (1, 0., False), (0, 0., True), (0, 7.2, True))[int(rng.integers(5))]
    start += rng.uniform(-.1, .1)+11.3
    H, UV, wear = carve(relief, band, start+(X-3.5)/.57, (soffit(X)-Z)/.57+.02, flip)
    for t in (-1, 1):
        P = np.stack([s*X, y+t*(.030+.022*H), Z], -1)
        w.grid(label, 'carved', P, UV, wear, (s*4.8, y, 5.2))


def corbel_profile():
    """Depth below the top, reach from the wall, half width. Slab, quarter round, carved band, roll, hollow, pendant."""
    p = [(0., .385, .180), (.040, .385, .180), (.046, .379, .174), (.046, .354, .160), (.060, .354, .160)]
    p += [(.060+.050*sin(a), .350-.052*(1-cos(a)), .157-.026*(1-cos(a))) for a in np.linspace(0, pi/2, 8)]
    p += [(.110, .288, .126), (.121, .288, .126), (.121, .262, .113), (.276, .218, .096)]
    p += [(.296+.020*sin(a), .222+.024*cos(a), .098+.017*cos(a)) for a in np.linspace(-pi/2, pi/2, 10)]
    p += [(.316, .212, .092), (.325, .212, .092)]
    p += [(.325+.100*u, .200-.094*sin(u*pi/2)**.8, .086-.046*sin(u*pi/2)**.8) for u in np.linspace(0, 1, 10)]
    p += [(.425, .120, .053), (.436, .120, .053)]
    p += [(.436+.092*u, .074+.046*sin(pi*min(1, .12+u*.95))-.050*u**5, .024+.034*sin(pi*min(1, .12+u*.95))-.020*u**5) for u in np.linspace(0, 1, 11)]
    return np.array(p)


def corbel(w, label, key, relief, s, y, rng):
    """Half an octagon, cut from one block, that carries wall post and brace together. Every edge is a real edge."""
    p = corbel_profile()
    d = np.diff(p[:, :2], axis=0)
    d = d/(np.hypot(*d.T)[:, None]+1e-9)
    turn = np.arccos(np.clip((d[:-1]*d[1:]).sum(1), -1, 1))
    rows = np.repeat(np.arange(len(p)), 1+np.r_[False, turn > .5, False])
    keep = np.nonzero(np.diff(rows))[0]
    q = p[rows]
    off, n = rng.uniform(0, 1), 7

    def corners(reach, half):
        c = .56*half
        z = 0*reach
        return np.stack([np.stack([z, -half], -1), np.stack([reach-c, -half], -1), np.stack([reach, c-half], -1),
                         np.stack([reach, half-c], -1), np.stack([reach-c, half], -1), np.stack([z, half], -1)], -2)
    C = corners(q[:, 1], q[:, 2])
    hollow = np.clip(1-(q[:, 1]-.05)/(np.maximum.accumulate(q[::-1, 1])[::-1]+.03), 0, 1)
    band = corners(np.array([.262, .218]), np.array([.113, .096]))
    along = rng.uniform(0, 9)
    pick = int(rng.integers(3))
    for f in range(5):
        t = np.linspace(0, 1, n)[None, :, None]
        G = C[:, f][:, None]*(1-t)+C[:, f+1][:, None]*t
        chip = .0016*np.abs(rng.normal(size=(len(p), 2)))[rows]
        G[:, 0, 0] -= chip[:, 0]
        G[:, -1, 0] -= chip[:, 1]
        P = np.stack([s*(6.205-G[..., 0]), y+G[..., 1], 4.045-np.repeat(q[:, :1], n, 1)], -1)
        i = np.arange(P.shape[0]*n).reshape(-1, n)
        F = np.stack([i[keep][:, :-1], i[keep+1][:, :-1], i[keep+1][:, 1:], i[keep][:, 1:]], -1).reshape(-1, 4)
        Q = P.reshape(-1, 3)[F]
        nrm = np.cross(Q[:, 2]-Q[:, 0], Q[:, 3]-Q[:, 1])
        if (nrm*(Q.mean(1)-(s*6.2, y, 3.85))).sum() < 0:
            F = F[:, ::-1]
        UV = np.stack([np.repeat(off+q[:, :1]/12.6, n, 1), (f*.13+G[..., 1]+G[..., 0]*.6)/1.76], -1)
        w.add(label, key, P, F, UV, np.stack([np.repeat(.55*hollow[:, None], n, 1), np.zeros((len(q), n))], -1))
        # Leaves on the band, standing 15 mm proud, cut back at the edges of each face.
        wide = float(np.hypot(*(band[0, f+1]-band[0, f])))
        nu, nv = max(6, int(wide/.0042*w.detail)), max(6, int(.155/.0042*w.detail))
        u, v = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv), indexing='ij')
        H, UV, wear = carve(relief, pick, along+u*wide/.150, .02+.96*v)
        along += wide/.150
        base = ((1-u)*(1-v))[..., None]*band[0, f]+(u*(1-v))[..., None]*band[0, f+1]+(u*v)[..., None]*band[1, f+1]+((1-u)*v)[..., None]*band[1, f]
        e = band[0, f+1]-band[0, f]
        out = np.array([abs(e[1]), 0.])+np.array([0., 1.])*(-1 if f < 2 else 1)*abs(e[0])
        out /= np.hypot(*out)
        fade = ease(np.minimum(u, 1-u)*wide, 0, .012)*ease(np.minimum(v, 1-v)*.155, 0, .008)
        base = base+out*(.001+.015*H*fade)[..., None]
        w.grid(label+' leaves', 'carved', np.stack([s*(6.205-base[..., 0]), y+base[..., 1], 4.045-.121-.155*v], -1), UV, wear, (s*6.2, y, 3.85))
    top = corners(np.array([.385]), np.array([.180]))[0]
    lid = np.stack([np.stack([np.zeros(6), top[:, 1]], -1), top])
    w.grid(label, key, np.stack([s*(6.205-lid[..., 0]), y+lid[..., 1], np.full((2, 6), 4.045)], -1), np.zeros((2, 6, 2)), None, (s*6., y, 3.9))


def cornice(w):
    """Carved and gilded friezes between the wall posts, under a moulding that follows the ceiling."""
    rng = np.random.default_rng(51)
    relief = np.load(FOLDER/'frieze.npy').astype(float)/255
    last = -1
    for s in (-1, 1):
        for b, (a, c) in enumerate(zip(EDGES, EDGES[1:])):
            y0, y1 = a+(.122 if b else -.01), c-(.122 if c < L.LENGTH else -.01)
            row = int(rng.choice([r for r in range(4) if r != last]))
            last = row
            ln = y1-y0
            n, m = int(ln/.011*w.detail)+2, int(36*w.detail)+3
            y = np.linspace(y0, y1, n)[:, None]
            v = np.linspace(0, 1, m)[None]
            off = rng.uniform(0, max(.001, 3.4-ln))
            u = (y-y0+off)/3.4
            if rng.random() < .5:
                u = 1-u
            hh, ww = relief.shape
            i, j = np.clip(((row+v*.994+.003)/4*hh).astype(int), 0, hh-1), np.clip((u*ww).astype(int), 0, ww-1)
            H = relief[i, j]
            z = 5.80-.345*v+.004*wave(rng, y[:, 0], 1.2)[:, None]
            x = 6.125-.012-.018*(1-v)-.024*H
            P = np.stack([s*(x+0*y), y+0*v, z], -1)
            U = np.stack([u+0*v, 1-(row+v*.994+.003)/4+0*u], -1)
            wear = np.stack([.45*(1-H), .25*ease(1-v, .85, 1)+0*H], -1)
            w.grid(f'Frieze {"west" if s < 0 else "east"}', 'frieze', P, U, wear, (s*6.4, (y0+y1)/2, 5.6))
            oak = OAKS[rng.integers(5)]
            step = .06/w.detail
            for z, x, prof in ((5.868, 6.10, [(.10, .075), (-.125, .075), (-.125, .045), (-.110, .040), (-.095, .012), (-.066, -.012), (-.060, -.030), (-.048, -.036), (-.040, -.066), (.10, -.066)]),
                               (5.437, 6.155, [(.05, .028), (-.062, .028), (-.070, .012), (-.064, -.006), (-.040, -.012), (-.022, -.034), (.05, -.034)])):
                path = line((s*x, y0, z), (s*x, y1, z), step)
                w.timber('Cornice', oak, path, (0, 0, 1), [(p*s, q) for p, q in (prof if s > 0 else prof[::-1])], rng, adze=.0007, wander=.003, rub=.005, dust=.6)


# ---- The arch into the reading room
def arch(w):
    rng = np.random.default_rng(88)
    w.same = w.tree = (.50, .45)                # joiner's work of one date
    y0 = L.ROWS[4]
    r = L.AISLE+.247
    relief = np.load(FOLDER/'carved.npy').astype(float)/255
    fr = np.load(FOLDER/'frieze.npy').astype(float)/255
    A, B, D = 'Reading room arch', OAKS[1], OAKS[3]
    dep = .37

    def across(z, half, d, prof, key):
        """A moulding that runs along the front, returns round both ends and runs along the back."""
        for t in (-1, 1):
            path = line((-half, y0+t*d, z), (half, y0+t*d, z), .06/w.detail)
            w.timber(A, key, path, (0, 0, 1), [(p*-t, q) for p, q in (prof if t < 0 else prof[::-1])], rng, adze=.0007, wander=.002, rub=.004, dust=.6)
            path = line((t*half, y0-d, z), (t*half, y0+d, z), .05/w.detail)
            w.timber(A, key, path, (0, 0, 1), [(p*t, q) for p, q in (prof if t > 0 else prof[::-1])], rng, adze=.0007, wander=.001, rub=.004, dust=.6)
    CYMA = [(-.10, .035), (-.10, -.035), (.004, -.035), (.010, -.020), (.030, -.010), (.036, .008), (.052, .014), (.056, .035)]
    for s in (-1, 1):
        x = s*(r+.10)
        # Pilaster with a sunk carved field on both faces.
        w.timber(A, B, line((x, y0, 2.236), (x, y0, 3.10), .04/w.detail), (0, 1, 0), [(.135, -dep/2), (.135, dep/2), (-.135, dep/2), (-.135, -dep/2)], rng, adze=.0008, wander=.0015, rub=.006)
        for z, h, k in ((2.275, .080, .045), (2.36, .028, .022), (3.075, .035, .024), (3.135, .070, .050)):
            w.box(A, D, (x, y0, z), (.27+2*k, dep+2*k, h), rng, chip=.0015)
        for t in (-1, 1):
            u, v = np.meshgrid(np.linspace(0, 1, int(18*w.detail)+3), np.linspace(0, 1, int(60*w.detail)+3), indexing='ij')
            H, C, dark = carve(relief, 1, 1.3+3.9*(s > 0)+1.9*(t > 0)+v*3.76, u, s > 0)
            P = np.stack([x+(u-.5)*.17, y0+t*(dep/2+.004+.014*H), 3.03-.64*v], -1)
            w.grid(A+' carving', 'carved', P, C, dark, (x, y0, 2.7))
            for e in (-1, 1):
                w.box(A, D, (x+e*.098, y0+t*(dep/2+.008), 2.71), (.022, .022, .68), rng, chip=.0008)
    # The arch itself: a moulded ring on both faces and a boarded underside.
    a = np.linspace(0, pi, int(90*w.detail)+5)
    ring = np.stack([r*np.cos(a), 0*a, 3.17+.60*np.sin(a)], 1)
    nrm = np.stack([np.cos(a)/r, 0*a, np.sin(a)/.60], 1)
    nrm /= np.linalg.norm(nrm, axis=1)[:, None]
    for t in (-1, 1):
        w.timber(A, D, ring+np.array([0, y0+t*(dep/2-.01), 0])+nrm*.045, nrm, [(p*t, q) for p, q in ([(.05, -.05), (.05, .02), (.034, .028), (.034, .05), (-.05, .05), (-.05, -.05)][::t])], rng, adze=.0006, wander=.002, rub=.005)
    P = ring[:, None]+np.stack([np.zeros(7), y0+np.linspace(-dep/2, dep/2, 7), np.zeros(7)], 1)[None]
    w.grid(A, B, P, np.stack([np.repeat((a*1.5/12.6)[:, None], 7, 1), np.repeat(np.linspace(0, .21, 7)[None], len(a), 0)], -1), np.full((len(a), 7, 2), (.15, 0)), (0, y0, 4.6))
    for t in (-1, 1):
        # Carved boards above the ring.
        m, n = int(200*w.detail)+5, int(34*w.detail)+4
        x = np.linspace(-(r+.235), r+.235, m)[:, None]
        v = np.linspace(0, 1, n)[None]
        low = np.where(np.abs(x) < r, 3.17+.60*np.sqrt(np.clip(1-(x/r)**2, 0, 1))+.03, 3.17)
        z = 3.905+(low-3.905)*v
        far = np.argsort(-np.abs(x[:, 0]), kind='stable')
        H, C, dark = np.zeros_like(z), np.zeros((*z.shape, 2)), np.zeros((*z.shape, 2))
        for side, band, start, flip in ((-1, 1, 5.9, False), (1, 0, 6.9 if t < 0 else 10.4, t < 0)):
            i = far[np.sign(x[far, 0]+1e-9) == side]
            along = fitted(np.abs(x[i, 0]), 3.905-low[i, 0], .20)
            H[i], C[i], dark[i] = carve(relief, band, start+along[:, None]+0*v, .02+.96*v+0*z[i], flip)
        P = np.stack([x+0*v, y0+t*(dep/2-.035+.026*H), z], -1)
        w.grid(A+' carving', 'carved', P, C, dark, (0, y0, 3.9))
        # A gilded frieze between two mouldings.
        half = r+.235
        m = int(380*w.detail)+5
        x, v = np.linspace(-half, half, m)[:, None], np.linspace(0, 1, int(26*w.detail)+3)[None]
        q = (x+half)/(2*half)*(2*half/1.21/3.4*1.62)
        row = 1 if t < 0 else 3
        yy = (row+.27+.45*v)/4
        H = fr[(yy*fr.shape[0]).astype(int), (np.clip(q, 0, .999)*fr.shape[1]).astype(int)]
        P = np.stack([x+0*v, y0+t*(dep/2+.012+.018*H), 4.145-.185*v+0*x], -1)
        w.grid(A+' frieze', 'frieze', P, np.stack([q+0*v, 1-yy+0*q], -1), np.stack([.5*(1-H), 0*H], -1), (0, y0, 4.05))
    w.box(A, D, (0, y0, 4.05), (2*r+.47, dep, .30), rng)
    across(3.925, r+.235, dep/2, CYMA, D)
    across(4.185, r+.25, dep/2+.02, CYMA, B)
    for t in (-1, 1):
        x = -(r+.24)
        while x < r+.25:
            if rng.random() > .02:
                w.box(A+' dentils', D, (x, y0+t*(dep/2+.040), 4.166), (.034, .045, .036), rng, chip=.0015)
            x += .062
    across(4.232, r+.30, dep/2+.055, [(-.12, .030), (-.12, -.03), (.0, -.03), (.022, -.020), (.030, .0), (.046, .012), (.050, .030)], D)
    # A low gable with a carved field, and three turned knobs.
    base, top = 4.262, 4.72
    m = int(130*w.detail)+5
    x, v = np.linspace(-(r+.18), r+.18, m)[:, None], np.linspace(0, 1, int(36*w.detail)+4)[None]
    z = base+(top-.05-base)*(1-np.abs(x)/(r+.19))*(1-v)
    H, C, dark = np.zeros_like(z), np.zeros((*z.shape, 2)), np.zeros((*z.shape, 2))
    for side, band, start in ((-1, 1, 0.), (1, 0, .1)):
        i = np.nonzero(np.sign(x[:, 0]+1e-9) == side)[0]
        i = i[np.argsort(np.abs(x[i, 0]))]
        along = fitted(np.abs(x[i, 0]), (top-.05-base)*(1-np.abs(x[i, 0])/(r+.19)), .11)
        H[i], C[i], dark[i] = carve(relief, band, start+along[:, None]+0*v, .02+.96*v+0*z[i])
    for t in (-1, 1):
        rosette(w, A+' rose', D, (0, y0+t*.128, base+.175), (0, t*1., 0), (1, 0, 0), .150, .070, 6, rng, 2, w.detail*1.6, .42)
        w.grid(A+' carving', 'carved', np.stack([x+0*v, y0+t*(.10+.026*H), z], -1), C, dark, (0, y0, 4.2))
        path = line((t*-.03, y0, top+.006), (t*(r+.36), y0, base+.016), .05/w.detail)
        k = (top-base)/(r+.33)
        w.timber(A, D if t < 0 else B, path, (t*k, 0, 1), [(.215, .035), (-.215, .035), (-.215, .012), (-.190, .004), (-.175, -.020), (-.140, -.032), (.140, -.032), (.175, -.020), (.190, .004), (.215, .012)], rng, adze=.0008, wander=.002, rub=.006, dust=.7)
    for x, z in ((0, top+.02), (-(r+.27), base+.05), (r+.27, base+.05)):
        w.box(A, B, (x, y0, z+.04), (.13, .13, .10), rng)
        h = np.linspace(0, 1, int(26*w.detail)+4)[:, None]
        a = np.linspace(0, tau, int(18*w.detail)+4)[None]
        rad = np.interp(h, [0, .06, .12, .2, .3, .5, .66, .76, .82, .9, 1.], [.055, .058, .03, .028, .062, .078, .058, .026, .034, .028, .002])
        w.grid(A, B, np.stack([x+rad*np.cos(a), y0+rad*np.sin(a), z+.09+.26*h+0*a], -1), np.stack([.26*h/12.6+0*a, a*.07/1.76+0*h], -1), None, (x, y0, z+.15))


def pieces(detail=1.):
    w = Work(detail)
    boards(w)
    roof_timbers(w)
    trusses(w)
    cornice(w)
    arch(w)
    return w.merged()


# ---- What the hall asks for
def build(g):
    g.space()
    g.chunk('Closed roof')
    # Nothing shines through the boards. This slab stands just above them.
    for s in (-1, 1):
        x1, x2 = sorted((0, s*L.HALF))
        a, b = float(roof(x1))+.012, float(roof(x2))+.012
        g.face('dark', [(x1, a), (x2, b), (x2, b+.07), (x1, a+.07)], L.LENGTH/2, L.LENGTH)
    if not g.grey:
        return
    # Plain timbers for the movement previews.
    g.chunk('Plain ceiling')
    for f in fields():
        b, x0, x1, n, y0, y1, m = f
        for i in range(n):
            for j in range(m):
                xa, xb = x0+(x1-x0)*(i+.04)/n, x0+(x1-x0)*(i+.96)/n
                d = (y1-y0)/m
                za, zb = float(roof(xa))-.02, float(roof(xb))-.02
                g.face(BAYS[b], [(xa, za-.01), (xb, zb-.01), (xb, zb), (xa, za)], y0+d*(j+.5), d*.92)
    for x, w, h in ((0, .27, .225), (-PURLIN, .205, .175), (PURLIN, .205, .175)):
        g.box('oak0', x, L.LENGTH/2, float(roof(x))-h/2, w, L.LENGTH, h)
    for y in TRUSS:
        g.box('oak1', 0, y, float(soffit(3.))+.185, 2*L.HALF, .33, .37)
        bx, bz, _ = brace_line(13)
        for s in (-1, 1):
            g.box('oak2', s*6.095, y, 4.57, .19, .25, 1.82)
            for i in range(12):
                g.bar('oak2', s*bx[i], bz[i], s*bx[i+1], bz[i+1], y, .235, .235)
    y, r = L.ROWS[4], L.AISLE+.247
    for s in (-1, 1):
        g.box('oak3', s*(r+.10), y, 2.70, .27, .37, .93)
    for i in range(16):
        a, b = pi*i/16, pi*(i+1)/16
        g.bar('oak3', r*cos(a), 3.17+.6*sin(a), r*cos(b), 3.17+.6*sin(b), y, .1, .37)
    g.box('oak3', 0, y, 4.05, 2*r+.6, .44, .40)


def objects(grey):
    if grey:
        return
    import bpy
    made = {}
    for label, key, V, F, UV, wear, tree in pieces():
        if key not in made:
            made[key] = finish(key, grey)
        mesh = bpy.data.meshes.new(label)
        mesh.from_pydata(V.tolist(), [], F.tolist())
        mesh.materials.append(made[key])
        mesh.polygons.foreach_set('use_smooth', [True]*len(F))
        for name, values in (('UVMap', UV), ('Wear', wear), ('Tree', tree)):
            data = mesh.uv_layers.new(name=name).data
            flat = values[F.ravel()]
            if hasattr(data, 'foreach_set'):
                data.foreach_set('uv', flat.astype(np.float32).ravel())
            else:
                for d, q in zip(data, flat.tolist()):
                    d.uv = q
        mesh.update()
        bpy.context.scene.collection.objects.link(bpy.data.objects.new('Hall | '+label+' '+key, mesh))
