"""Close detail for the canal and the promenade: limestone blocks, timber deck, glued beams, steel parts and the things people use. Used by canal.py and prom.py.
UV rule for stone: u runs along the row in metres, v = 10 * row + distance across the block. The joints are the same in the mesh and in the material."""
from core import *
import mats as M, look
JO = .37; sheet = M.sheet      # JO: every row starts its joints this share of a block later
# ---------------------------------------------------------------- materials
def lime(name='QuayLime', ln=1.6, tint=(1.0, 1.06, 1.17), gain=1.42, water=True, steps=False):
    """Sawn limestone, one tone per block. Damp and dark near the water with a green line, dust on top faces, streaks on upright faces. Sunlight from the water plays on faces that look over the canal. steps: dust and leaf stains gather where a tread meets the next riser (rows 4 to 8 the seat steps, from 40 the stairs)."""
    def b(t):
        u, v, _ = t.uv().xyz(); row = (v / 10).floor(); q = v - row * 10; a = u / ln + row * JO; i = a.floor(); ex = (((a.frac() - .5).abs() * -1 + .5) * ln).min(q.abs() + .0015); r = t.white(t.vec(i, row, 3), 1).xyz(); P = t.pos(); z = P.xyz()[2]; nx, ny, nz = t.nor().xyz(); far = t.node('CameraData', out='View Distance').step(25, 90)
        c, h = sheet(t, 'lime', t.vec(u / 2.5 + r[0] * 7, q / 2.5 + r[1] * 7, 0)); g = t.noise(P, .55, 4, .62); f = t.noise(P.vmul((1.7, 1.7, .22)), 1.0, 4, .62); up = nz.step(.5, .9)
        c = c.vmul(tint).scale(((r[2] - .5) * .30 + (g - .5) * .30 + gain) * (h * .40 + .80)); c = t.mix((r[0] > .72) * .30, c, c.vmul((1.08, .96, .84)))
        c = t.mix(f.step(.50, .78) * (1 - up) * .30 + up * g.step(.52, .80) * .20, c, c.vmul((.50, .46, .40))); c = t.mix((1 - ex.step(.003, .012)) * t.fmix(far, .80, .40), c, (.075, .064, .052)); c = t.mix(ex.step(.0, .16, 1, 0) * f * .26, c, c.vmul((.66, .61, .54)))
        ro = h * .22 + .50
        if steps: k = row > 30; x = t.fmix(k, (q - .60) * (1 / .32), (q - .34) * (1 / .14)).max(0).min(1); c = t.mix(x * x * up * (g * 1.5 - .05).max(0).min(1), c, c.vmul((.40, .35, .27)))
        if water:
            w = z + (g - .5) * .30; wet = w.step(.22, .60, 1, 0) * (1 - up * .75); alg = w.step(.04, .24, 1, 0); c = t.mix(wet * .62, c, c.vmul((.42, .38, .32))); c = t.mix(alg * .86, c, t.mix(f, (.010, .020, .008), (.050, .075, .022))); ro = ro - wet * .26
        s = t.pbr(c, ro, normal=t.bump(h * .8 + ex.step(.0, .012) * .7, .006, .55), spec=.45)
        if not water: return s
        d = (M.dancing(t, P.vmul((.35, 1, 1.6)), 5.2) - .62).max(0) * z.step(.25, 3.4, 1, 0) * nx.step(-.35, -.75) * (z > .06); return t.add(s, t.emit(c.vmul((1, .84, .60)), d * .55))
    return material(name, b)
def deck(name='QuayDeck', w=.14, ln=4.2, tint=(1.26, 1.16, 1.06), gain=1.0):
    """Hardwood boards that run along the water, with dark gaps, two screws at every joist and a silver bloom where people walk less. u along the boards, v across."""
    def b(t):
        u, v, _ = t.uv().xyz(); a = v / w; k = a.floor(); r0 = t.white(t.vec(k, 5, 2)); l = u / ln + r0; j = l.floor(); r = t.white(t.vec(k, j, 7), 1).xyz(); y = a.frac(); far = t.node('CameraData', out='View Distance').step(14, 60); ey = ((y - .5).abs() * -1 + .5) * w; el = ((l.frac() - .5).abs() * -1 + .5) * ln
        c, h = sheet(t, 'wood', t.vec(u / 1.9 + r[1] * 5, ((r[0] * 16).floor() + .05 + y * .90) / 16, 0)); P = t.pos(); g = t.noise(P, .45, 4, .62); e = ey.min(el); gap = 1 - e.step(.0022, .0055)
        c = c.vmul(tint).scale(((r[2] - .5) * .60 + gain) * (h * .5 + .75)); lum = c.dot((.3, .5, .2)); c = t.mix(g.step(.44, .78) * .36, c, t.vec(lum * 1.20, lum * 1.06, lum * .90)); c = t.mix(gap * t.fmix(far, .92, .16), c, (.012, .010, .008))
        sx = ((u / .6).frac() - .5).abs() * .6; sy = ((y - .5).abs() - .28).abs() * w; sc = (sx * sx + sy * sy).sqrt().step(.0035, .006, 1, 0) * (1 - far); c = t.mix(sc * .8, c, (.10, .095, .09))
        return t.pbr(c, h * .20 + .44 + g * .10, normal=t.bump(e.step(0, .007) + h * .22, .006, .7), spec=.36)
    return material(name, b)
def glulam(name='Glulam', tint=(1.38, 1.30, 1.22), gain=1.0):
    """Beams glued from 45 mm larch boards. Each board has its own tone and grain and a finger joint every few metres. u along the beam plus 64 per beam, v = depth from the outer edge on the sides, 10 + distance across on the narrow faces."""
    def b(t):
        u, v, _ = t.uv().xyz(); bm = (u / 64).floor(); s = u - bm * 64; flat = v > 5; d = t.node('CameraData', out='View Distance'); th = t.fmix(flat, .045, .16); q = v / th; k = q.floor(); y = q.frac(); r0 = t.white(t.vec(k, bm, 4)); l = s / 4.4 + r0 * 3; j = l.floor(); r = t.white(t.vec(k, bm, j), 1).xyz(); br = t.white(t.vec(bm, 7, 1), 1).xyz()
        c, h = sheet(t, 'wood', t.vec(s / 1.9 + r[1] * 5, ((r[0] * 16).floor() + .06 + t.fmix(flat, r[2] * .56 + y * .30, y * .88)) / 16, 0)); P = t.pos(); n = t.noise(P.vmul((.6, .6, .25)), 1.0, 4, .62); e = ((y - .5).abs() * -1 + .5) * th; near = d.step(16, 70, 1, 0); el = ((l.frac() - .5).abs() * -1 + .5) * 4.4
        c = c.vmul(tint).scale(((r[2] - .5) * .42 * (near * .7 + .3) + (br[0] - .5) * .26 + gain) * (h * .5 + .75)); c = t.mix(br[1] * .30, c, c.vmul((1.08, .90, .74))); c = c.scale(1 - (1 - e.step(.0006, .0030)) * near * .46 - (1 - el.step(.001, .004)) * near * .35); c = t.mix(n.step(.50, .80) * .34, c, c.vmul((.62, .60, .62)))
        return t.pbr(c, h * .22 + .30 + n * .10, normal=t.bump(e.step(.0, .0035) * .7 + h * .4, .004, near * .55 + .05), spec=.5)
    return material(name, b)
def sail(name='SailLeaf', ribs=7.0, sweep=.30, base=(.90, .85, .72), thru=(1.0, .80, .48), tip=None, lines=None, glow=0.0):
    """Thin cloth over ribs: the sun behind it glows through, the double cloth over each rib and at the hem stays darker. UV: across -1 to 1, along. tip: colour of the light at the far end. glow: sunlight that wanders inside the cloth and leaves it on the shaded side."""
    def b(t):
        q, a, _ = t.uv().xyz(); aq = q.abs(); n = t.noise(t.vec(q * 2.4, a * 5, t.rand() * 30), 1.0, 4, .60); rd = t.rand(); r = (q * lines) if lines else (a - aq * aq.sqrt() * sweep) * ribs; e = ((r.frac() - .5).abs() * -1 + .5); rib = e.step(.030, .075, 1, 0); hem = aq.step(.93, .97); k = rib.max(hem); mid = aq.step(.0, .5, 1, 0)
        c = t.vec(*base).scale((n - .5) * .22 + (rd - .5) * .10 + 1); tr = t.vec(*thru) if tip is None else t.mix(a.step(.05, .85), t.vec(*thru), t.vec(*tip)); tr = t.mix(mid * .35, tr, tr.vmul((1, .84, .62))).scale((1 - k * .62) * ((n - .5) * .40 + 1)); fr = t.node('Fresnel', IOR=1.35)
        if tip is not None: c = t.mix(a.step(.0, .55, .60, 0), c, tr)
        b_ = t.mixs(.58, t.pbr(c.scale(1 - k * .20), .42, normal=t.bump(k + n * .15, .008, .5), spec=.4), t.node('BsdfTranslucent', Color=tr)); return t.add(b_, t.emit(tr, glow)) if glow else b_
    return material(name, b)
def ripple(t, P):
    """Sunlight thrown up by the canal onto an underside: two nets of soft bright lines that drift through each other."""
    x, y, _ = P.xyz(); w = t.time(); q = [((t.noise(t.vec(x * a + w * b + o, y * a * .8 + w * .08, w * c), 1.0, 2, .45) - .5).abs() * -16 + 1).max(0) for a, b, c, o in ((.70, .30, .22, 3), (.92, -.26, .27, 41))]; return q[0] * q[0] + q[1] * q[1]
def slats(name='BridgeSlats', tint=(1.36, 1.25, 1.08), gain=1.12, water=True):
    """Oiled battens, one per whole number in v, u along them. water: sunlight thrown up from the moving canal plays on the underside."""
    def b(t):
        u, v, _ = t.uv().xyz(); k = v.floor(); y = v.frac(); r = t.white(t.vec(k, t.rand() * 90, 2), 1).xyz(); c, h = sheet(t, 'wood', t.vec(u / 1.9 + r[1] * 5, ((r[0] * 16).floor() + .06 + y * .88) / 16, 0)); c = c.vmul(tint).scale(((r[2] - .5) * .34 + gain) * (h * .5 + .75)); P = t.pos()
        b_ = t.pbr(c, h * .2 + .34, normal=t.bump(h, .003, .5), spec=.5)
        if not water: return b_
        return t.add(b_, t.emit(c.vmul((.90, 1, 1.06)), (ripple(t, P) * .34 + .32) * t.nor().xyz()[2].step(-.1, -.7)))
    return material(name, b)
def tactile(name='Tactile', color=(.56, .43, .25)):
    """Warning field with raised studs."""
    def b(t):
        u, v, _ = t.uv().xyz(); a, c = ((u / .06).frac() - .5) * .06, ((v / .06).frac() - .5) * .06; s = (a * a + c * c).sqrt().step(.010, .015, 1, 0); n = t.noise(t.pos(), 3, 4, .65); return t.pbr(t.vec(*color).scale(n * .5 + .62 + s * .20), .55, normal=t.bump(s, .005, .9))
    return material(name, b)
def grate(name='Grate'):
    """Steel drain cover with narrow slots across it. u along, v across from 0 to .12."""
    def b(t):
        u, v, _ = t.uv().xyz(); far = t.node('CameraData', out='View Distance').step(8, 26); s = ((u / .024).frac() - .5).abs().step(.20, .30, 1, 0) * (v > .018) * (v < .102); s = t.fmix(far, s, .34); return t.pbr(t.mix(s * .9, (.30, .27, .23), (.012, .012, .012)), .46, (1 - s) * .55)
    return material(name, b)
def stripes(name, a, b_, n=6.0):
    """Awning cloth with broad stripes that lets some sun through. One stripe per whole number in u."""
    def b(t): u, v, _ = t.uv().xyz(); c = t.mix((u.frac() > .5), t.vec(*hexc(a)[:3]), t.vec(*hexc(b_)[:3])); w = t.noise(t.pos(), 1.8, 4, .6); return t.mixs(.36, t.pbr(c.scale(w * .24 + .86), .75), t.node('BsdfTranslucent', Color=c.vmul((1.0, .92, .80))))
    return material(name, b)
def spiral(name, a, b_='f3ede0'):
    """Mooring pole painted in a spiral."""
    def b(t):
        x, y, z = t.ob().xyz(); g = y._m('ARCTAN2', x) * (.5 / pi) + z * 1.15; w = t.noise(t.pos(), 2.0, 4, .7); zz = t.pos().xyz()[2]; c = t.mix((g.frac() > .5), a, b_).scale(w * .30 + .82); return t.pbr(t.mix(zz.step(.10, .55, 1, 0) * .85, c, (.030, .042, .016)), w * .2 + .30, spec=.5)
    return material(name, b)
def inlay(name='GlowInlay', day=.30, night=2.3, color=(1, .74, .44)):
    """Light line behind frosted glass. A faint warm shine by day, full light when the wave has passed at the end of the film."""
    def b(t): d = t.pos().vsub((0, 0, L.JOINT_Z)).length(); x = (t.time() - L.T_LOCK) * L.WAVE_V - d; w = ((t.wave() - .7) * (1 / .3)).max(0); return t.add(t.pbr('a89c88', .35), t.emit(color, w * (1 + (x > 0) * x.step(0, 190, 3.4, 0)) * night + day))
    return material(name, b)
def marble(name, color):
    """Honed inlay stone, a little worn where people walk. Every whole number in u and v is a new piece with its own tone and veins, with a fine joint around it."""
    def b(t):
        P = t.pos(); x, y, _ = P.xyz(); u, v, _ = t.uv().xyz(); r = t.white(t.vec(u.floor(), v.floor(), len(name)), 1).xyz(); c, h = sheet(t, 'lime', t.vec(x / 1.7 + r[1] * 3, y / 1.7 + r[2] * 3, 0)); l = c.dot((.3, .6, .1)); n = t.noise(P, .7, 4, .62); e = ((u.frac() - .5).abs() * -1 + .5).min((v.frac() - .5).abs() * -1 + .5).step(.0015, .006)
        return t.pbr(t.vec(*hexc(color)[:3]).scale((l * 1.3 + .30) * (n * .44 + .78) * ((r[0] - .5) * .42 + 1) * (e * .55 + .45)), n * .24 + .22, normal=t.bump(h * .3 + e, .003, .5), spec=.5)
    return material(name, b)
def soil(name='Soil'): return material(name, lambda t: t.pbr(t.mix(t.noise(t.pos(), 9, 4, .7), (.018, .012, .008), (.085, .055, .034)), .9, normal=t.bump(t.noise(t.pos(), 22, 4, .7), .02, .9)))
def paint(name, color, rough=.35): return material(name, lambda t: t.pbr(t.vec(*hexc(color)[:3]).scale(t.noise(t.pos(), 1.7, 3) * .24 + .88), rough, spec=.5))
def cloth(name, color): return material(name, lambda t: t.pbr(t.vec(*hexc(color)[:3]).scale(t.noise(t.pos(), 5, 4, .7) * .4 + .80), .85, spec=.3))
CUSH = (('Coral', 'e5604a'), ('Saffron', 'eda531'), ('Teal', '1f8f8b'), ('Ivory', 'efe6d2'), ('Rose', 'd9668c'))
def kit():
    """Everything the canal and the promenade share: stone, wood, metal, cloth."""
    return dict(LI=lime(), LS=lime('QuayStep', steps=True), DK=deck(), SO=soil(), BZ=M.metal('Bronze', '7a5c3e', .38), GV=M.metal('Galvanised', 'a9adae', .40), DS=M.metal('DarkSteel', '3a3c40', .42), OR=paint('BuoyOrange', 'e8501e'), WP=paint('BuoyWhite', 'efece4'), IR=paint('Iron', '23282a', .45),
                GI=inlay(), GR=grate(), TC=tactile(), CU=[cloth('Cushion' + a, b) for a, b in CUSH])
# ---------------------------------------------------------------- stone rows made of separate blocks
def cells(m, P, uv, mat, smooth=False, flip=False):
    """Many separate patches of the same size. P: (n, a, b, 3), uv: (n, a, b, 2)."""
    n, a, b = P.shape[:3]; i, j = np.meshgrid(np.arange(a - 1), np.arange(b - 1), indexing='ij'); q = (i * b + j).ravel(); f = np.stack([q, q + b, q + b + 1, q + 1], 1); f = f[:, ::-1] if flip else f; m.raw(P.reshape(-1, 3), (f[None] + (np.arange(n) * a * b)[:, None, None]).reshape(-1, 4), mat, uv.reshape(-1, 2), smooth)
def inset(sec, gap):
    """Direction in which the end of a block steps back, for the shadow in the joint."""
    t = np.diff(sec, axis=0); t /= np.linalg.norm(t, axis=1)[:, None] + 1e-9; t = np.concatenate([t[:1], t[:-1] + t[1:], t[-1:]]); t /= np.linalg.norm(t, axis=1)[:, None] + 1e-9; return np.stack([t[:, 1], -t[:, 0]], 1) * gap
def cuts(y0, y1, n, ln):
    o = n * JO; k = np.arange(np.ceil(y0 / ln + o), np.floor(y1 / ln + o) + 1); e = np.r_[y0, (k - o) * ln]; e = e[np.r_[True, np.diff(e) > .12]]; return np.r_[e, y1] if y1 - e[-1] > .12 else np.r_[e[:-1], y1]
def row(m, sg, sec, y0, y1, n, mat, ln=1.6, sh=.005, gap=.007, c=.012, seed=0, caps=False):
    """One row of blocks along the canal. sec: open outline (x, z) that runs from the foot of the front over the edge to the back. y1 may be a function of x, for the curved end at the basin.
    Every block sits a few millimetres off, and its ends are cut at an angle so that each joint throws a small shadow."""
    r = np.random.default_rng(seed + n * 7 + (sg > 0)); sec = np.asarray(sec, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(sec, axis=0), axis=1))]; ye = y1 if callable(y1) else (lambda x: 0 * np.asarray(x) + y1); e = cuts(y0, float(ye(sec[0, 0])), n, ln); a, b = e[:-1], e[1:]; N, K = len(a), len(sec); inn = inset(sec, gap)
    X = np.repeat(sec[None], N, 0) + r.uniform(-sh, sh, (N, 1, 2)); P = np.zeros((N, 4, K, 3))
    for q, (yy, ins) in enumerate(((a + gap / 2, 1), (a + gap / 2 + c, 0), (b - gap / 2 - c, 0), (b - gap / 2, 1))): P[:, q, :, 0] = X[:, :, 0] + inn[:, 0] * ins; P[:, q, :, 2] = X[:, :, 1] + inn[:, 1] * ins; P[:, q, :, 1] = yy[:, None]
    P[-1, 2, :, 1] = ye(sec[:, 0]) - c; P[-1, 3, :, 1] = ye(sec[:, 0]); uv = np.stack([P[..., 1], np.broadcast_to(10. * n + s, P.shape[:3])], -1); P[..., 0] *= sg; cells(m, P, uv, mat, flip=sg < 0)
    if caps: [m.ngon(np.concatenate([P[i, j], P[i, j, -1:] * (1, 1, 0) + (0, 0, sec[0, 1])]), mat, up=(sg > 0) == (j == 0)) for i, j in ((0, 0), (-1, 3))]
def arc(m, path, sec, n, mat, ln=1.6, sh=.004, gap=.007, c=.012, seed=0, out=1, closed=False, plain=False):
    """The same along any line. path: (N, 3), sec: outline (d, h) with d toward the back, on the left side of the line, or on the right with out=-1. plain: blocks without open joints, for a distance."""
    r = np.random.default_rng(seed + n * 13); p = np.asarray(path, float); p = np.concatenate([p, p[:1]]) if closed else p; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; at = lambda q: np.stack([np.interp(q, s, p[:, i]) for i in range(3)], -1); sec = np.asarray(sec, float); w = np.r_[0, np.cumsum(np.linalg.norm(np.diff(sec, axis=0), axis=1))]
    if closed: ln = s[-1] / round(s[-1] / ln); e = np.arange(round(s[-1] / ln) + 1) * ln
    else: e = cuts(0, s[-1], n, ln)
    a, b = e[:-1], e[1:]; N, K = len(a), len(sec); inn = inset(sec, gap); A_, B_ = at(a), at(b); t = B_ - A_; l = np.linalg.norm(t, axis=1)[:, None]; t = t / l; sd = np.stack([-t[:, 1], t[:, 0], 0 * t[:, 0]], 1) * out; sd /= np.linalg.norm(sd, axis=1)[:, None]; X = np.repeat(sec[None], N, 0) + r.uniform(-sh, sh, (N, 1, 2)); st = ((0, 0), (l[:, 0], 0)) if plain else ((gap / 2, 1), (gap / 2 + c, 0), (l[:, 0] - gap / 2 - c, 0), (l[:, 0] - gap / 2, 1)); P = np.zeros((N, len(st), K, 3)); U = np.zeros((N, len(st), K))
    for q, (f, ins) in enumerate(st):
        f = np.broadcast_to(f, (N,)); P[:, q] = (A_ + t * f[:, None])[:, None] + sd[:, None] * (X[:, :, 0] + inn[:, 0] * ins)[..., None]; P[:, q, :, 2] += X[:, :, 1] + inn[:, 1] * ins; U[:, q] = (a + f * (b - a) / l[:, 0])[:, None]
    cells(m, P, np.stack([U, np.broadcast_to(10. * n + w, U.shape)], -1), mat, flip=out > 0)
def nose(x, z0, z1, x1, r=.024, lip=0.0, th=.09):
    """Front, rounded edge and top of a stone step. lip: the tread stands out over the front, so it throws a line of shadow."""
    f = [(x + lip, z0), (x + lip, z1 - th), (x, z1 - th + .004)] if lip else [(x, z0)]; return f + [(x, z1 - r), (x + r * .3, z1 - r * .3), (x + r, z1), (x1, z1)]
def board(m, p0, p1, w, h, mat, up=(0, 0, 1), k=0):
    """One plank between two points. Its picture runs along it."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float); d = p1 - p0; l = np.linalg.norm(d); d /= l; s = np.cross(d, up); s /= np.linalg.norm(s); u = np.cross(s, d); b = min(.006, h * .3); pr = [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2 - b), (w / 2 - b, h / 2), (-w / 2 + b, h / 2), (-w / 2, h / 2 - b)]; P = np.array([[p0 + d * l * q + s * a + u * c for a, c in pr] for q in (0, 1)]); a = np.array([0, w, w + h, w + h + .01, 2 * w + h, 2 * w + h + .01, 2 * w + 2 * h]); uv = np.stack([np.stack([np.full(7, k * 1.37 + l * q), a + k * .61], 1) for q in (0, 1)])
    m.grid(P, mat, cv=True, uv=uv, smooth=False, flip=True); m.ngon(P[0], mat); m.ngon(P[1], mat, up=False)
def grids(m, F, uv, mat, smooth=True):
    """Strips that share no edges, so every arris stays crisp. F, uv: lists of (N, 2, 3) and (N, 2, 2)."""
    for P, q in zip(F, uv): m.grid(P, mat, uv=q, smooth=smooth)
def wall(m, a, b, z0, z1, mat, n=60, h=.42, cap=None, out=1, seed=0):
    """Courses of blocks between two points in plan, with a coping of height cap that stands out 4 cm."""
    p = np.array([(*a, 0), (*b, 0)], float); e = z1 - (cap or 0); c = max(1, round((e - z0) / h)); z = np.linspace(z0, e, c + 1); [arc(m, p, [(.008, z[i] + .004), (0, z[i] + .012), (0, z[i + 1] - .008), (.008, z[i + 1])], n + i, mat, seed=seed + i, out=out) for i in range(c)]
    if cap: arc(m, p, [(.0, e), (-.04, e + .006), (-.04, z1 - .024), (-.033, z1 - .007), (-.016, z1), (.5, z1)], n + c, mat, seed=seed + 9, out=out)
def pillar(m, c, w, z0, z1, k, rot=0.0):
    """Short stone pier with a cap."""
    d = np.array([[cos(rot), sin(rot)], [-sin(rot), cos(rot)]]); q = lambda s: [np.array(c) + (np.array(v) * s) @ d for v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; o = q(w / 2); [wall(m, o[i], o[(i + 1) % 4], z0, z1 - .11, k['LI'], n=70 + i, h=.45) for i in range(4)]; m.box((*c, z1 - .055), (w + .12, w + .12, .11), k['LI'], (0, 0, rot), bevel=.014)
# ---------------------------------------------------------------- the quay: seat steps, stairs, planting pockets, things to sit on
SX, RS, TR = 31.6, .42, .5       # first riser, rise and depth of the five seat steps
def flight(m, sg, y, k, w=2.4):
    """Walking stairs between the seat steps: a half step on every tread and a handrail on both sides."""
    for j in range(5): row(m, sg, nose(SX + TR * j - .25, .5 + RS * j, .71 + RS * j, SX + TR * j + .03, lip=.012, th=.06), y - w / 2, y + w / 2, 40 + j, k['LS'], ln=1.2, sh=.002, caps=True)
    for s in (-1, 1):
        yy = y + s * (w / 2 - .07); m.tube([(sg * a, yy, z) for a, z in ((31.12, .5), (31.12, 1.34), (31.15, 1.42), (31.23, 1.49), (33.66, 3.47), (33.76, 3.53), (33.88, 3.55), (34.24, 3.55), (34.32, 3.51), (34.35, 3.42), (34.35, 2.6))], .021, k['BZ'], 8); m.tube([(sg * 32.45, yy, .92), (sg * 32.45, yy, 2.47)], .016, k['BZ'], 6)
def runs(mask, y):
    """Start and end of every stretch in which mask holds."""
    d = np.diff(np.r_[0, mask.astype(int), 0]); return [(y[a], y[b - 1]) for a, b in zip(np.flatnonzero(d == 1), np.flatnonzero(d == -1))]
def pocket(m, sg, j, y0, y1, k):
    """Bed on a seat step: a thin bronze edge and soil behind it."""
    x, z = SX + TR * j, .5 + RS * (j + 1); m.box((sg * (x + .05), (y0 + y1) / 2, z + .075), (.012, y1 - y0, .17), k['BZ']); [m.box((sg * (x + .27), v, z + .075), (.45, .012, .17), k['BZ']) for v in (y0, y1)]; n = max(2, int((y1 - y0) / .5)); yy = np.linspace(y0, y1, n + 1); q = np.array([[(sg * (x + a), v, z + .10 + .03 * sin(v * 3.1 + a * 9)) for a in (.055, .28, .5)] for v in yy]); m.grid(q, k['SO'], flip=sg < 0)
def seat(m, sg, j, y, k, rn, ln=2.4, cushions=True):
    """Timber top on a seat step, with a few cushions that people left lying."""
    x, z = SX + TR * j, .5 + RS * (j + 1); [board(m, (sg * (x + .085 + i * .142), y - ln / 2, z + .042), (sg * (x + .085 + i * .142), y + ln / 2, z + .042), .132, .042, k['DK'], k=int(y * 7) % 90 + i) for i in range(3)]; [m.box((sg * (x + .23), y + v, z + .01), (.40, .06, .022), k['DS']) for v in (-ln / 2 + .25, 0, ln / 2 - .25)]
    if cushions:
        for i in range(rn.choice((1, 2, 2, 3))): cushion(m, (sg * (x + .25 + rn.uniform(-.03, .03)), y + rn.uniform(-ln / 2 + .3, ln / 2 - .3), z + .065), rn.choice(k['CU']), rn.uniform(-.3, .3), rn, n=9 if sg < 0 and y > -200 else 5)
def cushion(m, c, mat, rot, rn, w=.42, t=.11, n=9):
    """Soft square cushion with a seam."""
    a = np.linspace(-1, 1, n); x, y = np.meshgrid(a, a, indexing='ij'); e = np.clip((1 - np.abs(x)**4) * (1 - np.abs(y)**4), 0, 1)**.42; q = 1 - .10 * (np.abs(x * y))**1.5; cs, sn = cos(rot), sin(rot); X, Y_ = x * q * w / 2 * 1.02, y * q * w / 2 * 1.02
    for s in (1, -1): m.grid(np.stack([c[0] + X * cs - Y_ * sn, c[1] + X * sn + Y_ * cs, c[2] + t / 2 + s * e * t / 2], -1), mat, flip=s < 0)
def ladder(k):
    """Steel boat ladder that hooks over the coping. Origin: top edge of the quay, water toward -x."""
    c = hidden('quay_ladder'); m = Mesh(); a = np.linspace(pi, 0, 9)
    for s in (-.23, .23): m.tube(np.concatenate([[(-.09, s, -1.6), (-.09, s, .62)], np.stack([.13 + np.cos(a[1:-1]) * .22, 0 * a[1:-1] + s, .62 + np.sin(a[1:-1]) * .20], 1), [(.35, s, .62), (.35, s, 0)]]), .021, k['GV'], 8); m.revolve([(0, .012), (.055, .012), (.06, 0)], k['GV'], (.35, s, 0), 10)
    for z in np.arange(-1.4, -.05, .28): m.box((-.09, 0, z), (.05, .44, .022), k['GV'])
    m.make('ladder', c); return c
def bollard(k):
    c = hidden('quay_bollard'); m = Mesh(); m.revolve([(.19, 0), (.19, .03), (.125, .05), (.10, .11), (.095, .24), (.13, .285), (.165, .315), (.165, .355), (.11, .40), (0, .415)], k['IR'], n=20); m.make('bollard', c); return c
def buoy(k):
    """Life ring on its stand. The ring hangs on the side of -x."""
    c = hidden('quay_buoy'); m = Mesh(); m.tube([(.06, 0, 0), (.06, 0, 1.72)], .035, k['GV'], 10); m.revolve([(0, .02), (.10, .02), (.11, 0)], k['GV'], (.06, 0, 0), 12); m.box((.02, 0, 1.25), (.03, .80, .86), k['WP'], bevel=.01); m.box((-.04, 0, 1.72), (.30, .90, .025), k['OR'], (0, -.22, 0), bevel=.008); a = np.linspace(0, 2 * pi, 33); R, r = .29, .062
    for i in range(8): q = a[i * 4:i * 4 + 5]; m.tube(np.stack([0 * q - .055, np.cos(q) * R, 1.22 + np.sin(q) * R], 1), r if i % 2 else r * 1.03, k['OR'] if i % 2 else k['WP'], 10, cap=False)
    m.make('buoy', c); return c
def pole(name, color, k, h=3.1):
    """Striped mooring pole with a gilded cap."""
    c = hidden(name); m = Mesh(); s = spiral('Pole' + name, color); m.revolve([(.115, -2.2), (.105, h - .30), (.105, h - .24)], s, n=16); m.revolve([(.125, h - .26), (.125, h - .16), (.08, h - .12), (.07, h - .06), (.10, h), (.085, h + .07), (0, h + .12)], k['gd'], n=16); m.make(name, c); return c
def lamp(k):
    """Street lamp: cast foot, tapered mast, a joint ring, and a flat round head with a lit disc under it."""
    c = hidden('quay_lamp'); m = Mesh(); m.revolve([(.19, 0), (.19, .035), (.13, .06), (.105, .12), (.088, .55), (.094, .57), (.094, .62), (.07, .65)], k['DS'], n=20); p = bez((0, 0, .6), (0, 0, 3.6), (0, 0, 4.7), (.62, 0, 4.86), n=22); m.tube(p, np.linspace(.062, .032, 22), k['WP'], 12); m.revolve([(.066, 0), (.072, .02), (.072, .07), (.064, .09)], k['BZ'], (0, 0, 2.62), 14)
    m.revolve([(0, .075), (.12, .07), (.34, .03), (.40, .0), (.40, -.02), (.37, -.03)], k['WP'], (.86, 0, 4.84), 32); m.revolve([(.37, -.03), (.35, -.024), (0, -.024)], k['lt'], (.86, 0, 4.84), 32); m.tube([p[-1], (.50 + .3, 0, 4.90)], .032, k['WP'], 8); m.make('lamp', c); return c
def bench(k):
    """Bench of ash slats on cast feet, 2.4 m long, seat toward +x."""
    c = hidden('quay_bench'); m = Mesh()
    for i in range(5): board(m, (-.18 + i * .105, -1.2, .44 - .010 * abs(i - 2)), (-.18 + i * .105, 1.2, .44 - .010 * abs(i - 2)), .092, .034, k['DK'], k=i * 3)
    for i in range(3): board(m, (-.27 - i * .035, -1.2, .56 + i * .115), (-.27 - i * .035, 1.2, .56 + i * .115), .092, .030, k['DK'], up=(1, 0, .3), k=20 + i)
    for s in (-.95, 0, .95): m.sweep([(.26, s, .41), (0, s, .39), (-.22, s, .42), (-.33, s, .84)], [(-.025, -.018), (.025, -.018), (.025, .018), (-.025, .018)], k['IR'], up=(0, 1, 0)); m.tube([(.20, s, .40), (.24, s, .02)], .022, k['IR'], 8); m.tube([(-.20, s, .40), (-.27, s, .02)], .022, k['IR'], 8)
    m.make('bench', c); return c
def bin_(k):
    c = hidden('quay_bin'); m = Mesh(); m.revolve([(0, .05), (.24, .05), (.24, .86), (.20, .86), (.20, .5)], k['DS'], n=24); [board(m, (.262 * cos(a), .262 * sin(a), .07), (.262 * cos(a), .262 * sin(a), .84), .056, .018, k['DK'], up=(cos(a), sin(a), 0), k=i) for i, a in enumerate(np.linspace(0, 2 * pi, 25)[:-1])]; m.revolve([(.29, .90), (.30, .915), (.26, .96), (.13, .985), (.13, .93)], k['BZ'], n=24); [m.tube([(.24 * cos(a), .24 * sin(a), .84), (.24 * cos(a), .24 * sin(a), .92)], .012, k['DS'], 6) for a in (.5, 2.6, 4.7)]; m.make('bin', c); return c
def drops(name, C, P, rn, size=.034):
    """Fallen petals on the ground: a small bent leaf at each point."""
    mats_ = [M.fabric('PetalPink', 'f06aa8'), M.fabric('PetalRose', 'f7b3c8'), M.fabric('PetalGold', 'f3a63c')]; m = Mesh(); P = np.asarray(P, float); g = rn.integers(0, 3, len(P))
    for i, mt in enumerate(mats_):
        q = P[g == i]; n = len(q)
        if not n: continue
        a = rn.uniform(0, 2 * pi, n); s = size * rn.uniform(.6, 1.3, n)[:, None]; e = np.stack([np.cos(a), np.sin(a), rn.uniform(-.1, .35, n)], 1); f = np.stack([-np.sin(a), np.cos(a), rn.uniform(-.2, .3, n)], 1); m.raw(np.stack([q - e * s, q + f * s * .6, q + e * s + (0, 0, .006), q - f * s * .6], 1).reshape(-1, 3) + (0, 0, .008), np.arange(n * 4).reshape(-1, 4), mt, np.tile([[.3, .5], [.6, .6], [.7, 1], [.5, .8]], (n, 1, 1)))
    return m.make(name, C)
# ---------------------------------------------------------------- the glued timber roof
def frame(p):
    """Length, direction and outward direction along an arch that stands across the walk."""
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; t = np.gradient(p, axis=0); t[:, 1] = 0; t /= np.linalg.norm(t, axis=1)[:, None]; return s, t, np.stack([-t[:, 2], 0 * t[:, 0], t[:, 0]], 1)
def beam(m, p, n, dp, th, sh, mat, bid=0, r=.016, s=None, grow=0.0):
    """One glued member. p: middle line, n: outward direction, dp and th: depth and thickness along it, sh: how far it stands to the side."""
    s = frame(p)[0] if s is None else s; d, t = dp / 2 + grow, th / 2 + grow; pt = lambda a, b: p + np.stack([0 * d, sh + a, 0 * d], 1) + n * b[:, None]; u = bid * 64 + s; F, U = [], []
    for (a0, b0), (a1, b1), v0, v1 in (((t, d - r), (t, r - d), 0 * d, 2 * d), ((-t, r - d), (-t, d - r), 2 * d, 0 * d), ((r - t, d), (t - r, d), 0 * d + 10, 10 + 2 * t), ((t - r, -d), (r - t, -d), 0 * d + 10.32, 10.32 + 2 * t), ((t - r, d), (t, d - r), 0 * d + .001, 0 * d + .02), ((-t, d - r), (r - t, d), 0 * d + .02, 0 * d + .001), ((t, r - d), (t - r, -d), 2 * d - .02, 2 * d), ((r - t, -d), (-t, r - d), 2 * d, 2 * d - .02)): F.append(np.stack([pt(a0, b0), pt(a1, b1)], 1)); U.append(np.stack([np.stack([u, v0], 1), np.stack([u, v1], 1)], 1))
    grids(m, F, U, mat); 
    for i, up in ((0, True), (-1, False)): m.ngon([pt(a, b)[i] for a, b in ((t, d), (t, -d), (-t, -d), (-t, d))], mat, up=up)
def twin(m, p, k, GL, u, bid):
    """Two glued members with a gap, a bronze cap over both, spacer blocks with bolts, a steel shoe and end caps."""
    s, t, n = frame(p); th, gp, dp = (np.interp(u, (0, .12, .5, 1), v) for v in ((.26, .24, .21, .11), (.46, .28, .20, .10), (1.62, 1.04, .78, .27))); sh = (gp + th) / 2
    for i, g in enumerate((-1, 1)): beam(m, p, n, dp, th, sh * g, GL, bid * 2 + i, s=s)
    w = gp / 2 + th + .018; e = lambda a, b: p + np.stack([0 * w, a, 0 * w], 1) + n * b[:, None]; o = dp / 2 + .012; grids(m, [np.stack([e(-w, o - .055), e(-w, o)], 1), np.stack([e(-w, o), e(w, o)], 1), np.stack([e(w, o), e(w, o - .055)], 1)], [np.zeros((len(p), 2, 2))] * 3, k['BZ'])
    q = lambda v, x: np.interp(v, s, x); m.grid(np.stack([e(-gp / 2, -dp * .30), e(gp / 2, -dp * .30)], 1), k['GI'])
    for v in np.arange(3.4, s[-1] - .8, 2.7):
        c = np.array([q(v, p[:, i]) for i in range(3)]); b = -atan2(q(v, t[:, 2]), q(v, t[:, 0])); d_, g_, t_ = q(v, dp), q(v, gp), q(v, th); m.box(c, (.30, g_, d_ * .74), GL, (0, b, 0)); nn = np.array([q(v, n[:, i]) for i in range(3)]); tt = np.array([q(v, t[:, i]) for i in range(3)])
        for g in (-1, 1): [bolt(m, c + nn * d_ * a + tt * z + (0, g * (g_ / 2 + t_), 0), g, k['DS']) for a, z in ((.24, .07), (-.24, -.07))]
    i = s < 2.9; [beam(m, p[i], n[i], dp[i], th[i], (sh * g)[i], k['DS'], s=s[i], grow=.012) for g in (-1, 1)]; i = s > s[-1] - .34; [beam(m, p[i], n[i], dp[i], th[i], (sh * g)[i], k['BZ'], s=s[i], grow=.008) for g in (-1, 1)]
    return dp, th, gp
def bolt(m, c, g, mat, r=.034):
    """Bolt head with a washer on a side face of a beam."""
    m.revolve([(r * 1.35, 0), (r * 1.35, .006), (r * .72, .008), (r * .66, .024), (0, .028)], mat, c, 8, (-g * pi / 2, 0, 0), smooth=False)
def disc(m, c, g, mat, r=.13, h=.05, n=16): m.revolve([(r, 0), (r, h * .7), (r * .86, h), (0, h)], mat, c, n, (-g * pi / 2, 0, 0))
def leaf(name, w, ln, SAIL, k, ribs=7.0, sweep=.30):
    """Leaf of the roof: cloth stretched over curved ribs, a spine that ends in two pivots, a thin hem."""
    c = hidden(name); m = Mesh(); a = np.linspace(-1, 1, 71)[:, None]; q = np.linspace(-1, 1, 19)[None]; wd = w * (1 - np.abs(a)**2.6)**.75 + .012; aq = np.abs(q); r = (a - sweep * aq**1.5) * ribs; f = r - np.floor(r); sag = .055 * np.sin(pi * f)**2 * np.sin(pi * np.clip(aq, 0, 1)**.8) * (wd / w); Z = lambda q_, a_, w_: .30 * (1 - q_**2) * w_ + .10 * np.cos(a_ * 1.5)
    P = np.stack([q * wd, a * ln + 0 * q, Z(q, a, wd / w) - sag], -1); m.grid(P, SAIL, uv=np.stack(np.broadcast_arrays(q, a), -1))
    for e in (0, -1): m.tube(P[:, e], .020, k['WP'], 6)
    m.tube(np.concatenate([[(0, -4.0, 0), (0, -ln - .02, .0)], P[1:-1, 9] - (0, 0, .035), [(0, ln + .02, .0), (0, 4.0, 0)]]), np.r_[.034, .034, np.interp(np.abs(a[1:-1, 0]), (0, 1), (.058, .034)), .034, .034], k['BZ'], 8)
    for i in range(-int(ribs) + 1, int(ribs)):
        for g in (-1, 1):
            v = np.linspace(0, 1, 9); y = i / ribs + sweep * v**1.5; ok = y < .985; v, y = v[ok], y[ok]
            if len(v) < 3: continue
            ww = w * (1 - np.abs(y)**2.6)**.75 + .012; m.tube(np.stack([g * v * ww, y * ln, Z(v, y, ww / w) - .012], 1), np.linspace(.019, .009, len(v)), k['WP'], 5)
    m.make(name, c); return c
# ---------------------------------------------------------------- the cafe and the market
def parasol(name, mat, k, R=1.5, z0=2.26, z1=2.86):
    """Cafe parasol: eight panels that sag between the ribs, a vent, a short valance."""
    c = hidden(name); m = Mesh(); n = 8; a = np.linspace(0, 2 * pi, n * 6 + 1); f = np.abs((a * n / (2 * pi)) % 1 - .5) * 2; s = np.linspace(.13, 1, 9)[:, None]; Rr = R * (1 - .055 * (1 - f**2)); X = lambda q, z: np.stack([np.cos(a) * Rr * q, np.sin(a) * Rr * q, z + 0 * a], -1); z = z1 - (z1 - z0) * s**1.12 - .05 * np.sin(pi * s) * (1 - f**2) + .012 * (1 - f**2); P = np.stack([np.cos(a) * Rr * s, np.sin(a) * Rr * s, z], -1); u = np.broadcast_to(a * n / (4 * pi), P.shape[:2]); m.grid(P, mat, uv=np.stack([u, np.broadcast_to(s, P.shape[:2])], -1))
    V_ = np.stack([P[-1], P[-1] * (1.01, 1.01, 1) - np.stack([0 * a, 0 * a, .10 + .045 * (1 - f**2)], -1)]); m.grid(V_, mat, uv=np.stack([u[:2], np.broadcast_to([[0.], [.1]], u[:2].shape)], -1)); Q_ = np.stack([X(.03, z1 + .10), X(.10, z1 + .07), X(.20, z1 + .005)]); m.grid(Q_, mat, uv=np.stack([u[:3], np.broadcast_to([[0.], [.1], [.2]], u[:3].shape)], -1))
    for i in range(n): q = i * 2 * pi / n; m.tube([(R * .06 * cos(q), R * .06 * sin(q), z1 - .03), (R * .99 * cos(q), R * .99 * sin(q), z0 + .0)], .008, k['WP'], 4); m.tube([(.03 * cos(q), .03 * sin(q), z0 - .12), (R * .52 * cos(q), R * .52 * sin(q), z0 + .32)], .006, k['WP'], 4)
    m.tube([(0, 0, .05), (0, 0, z1 + .10)], .024, k['wd'], 10); m.ball((0, 0, z1 + .13), .035, k['BZ'], 10); m.revolve([(.30, 0), (.30, .05), (.26, .08), (.05, .09), (.04, .22), (0, .22)], k['DS'], n=24); m.make(name, c); return c
def stall(name, awn, k, w=2.7, d=1.0):
    """Market stall: timber counter with a slatted front, sloping crates, four posts and a striped awning with a scalloped edge. Customers stand toward +x."""
    c = hidden(name); m = Mesh(); [board(m, (d / 2 + .015, -w / 2 + .02, .10 + i * .115), (d / 2 + .015, w / 2 - .02, .10 + i * .115), .100, .024, k['DK'], up=(1, 0, 0), k=i * 5) for i in range(7)]; m.box((0, 0, .45), (d, w - .04, .82), k['DS']); m.box((.02, 0, .90), (d + .16, w + .10, .045), k['DK'], bevel=.008)
    for i in range(4):      # crates that lean toward the customer
        y = (i - 1.5) * w / 4.15; R_ = (0, .34, 0); [m.box((.06 + dx * cos(.34), y + dy, 1.05 - dx * sin(.34) + dz), sz, k['wd'], R_) for dx, dy, dz, sz in ((0, 0, -.06, (.62, .56, .016)), (.31, 0, 0, (.016, .58, .13)), (-.31, 0, 0, (.016, .58, .13)), (0, .28, 0, (.62, .016, .13)), (0, -.28, 0, (.62, .016, .13)))]
    H0, H1 = 2.95, 2.30; [m.tube([(x, y, 0), (x, y, z)], .024, k['WP'], 8) for x, z in ((-d / 2 - .1, H0 - .02), (d / 2 + .35, 2.46)) for y in (-w / 2, w / 2)]; [m.tube([(-d / 2 - .1, y, H0 - .02), (d / 2 + .62, y, H1 + .06)], .018, k['WP'], 6) for y in (-w / 2, w / 2)]; ny = 40; y = np.linspace(-w / 2 - .12, w / 2 + .12, ny + 1); x = np.linspace(-d / 2 - .28, d / 2 + .72, 9); u = (y + w) / .52; f = np.abs(u % .5 - .25) * 4; z = np.interp(x, (x[0], x[-1]), (H0 + .06, H1)); P = np.stack([np.broadcast_to(x[:, None], (9, ny + 1)), np.broadcast_to(y, (9, ny + 1)), z[:, None] - .06 * np.sin(np.linspace(0, pi, 9))[:, None] * np.ones(ny + 1)], -1); m.grid(P, awn, uv=np.stack([np.broadcast_to(u, P.shape[:2]), np.broadcast_to(x[:, None], P.shape[:2])], -1))
    dr = .15 + .055 * (1 - np.clip(f, 0, 1)**2); [m.grid(np.stack([P[e], P[e] - np.stack([0 * y - .01, 0 * y, dr], 1)]), awn, uv=np.stack([np.broadcast_to(u, (2, ny + 1)), np.zeros((2, ny + 1))], -1)) for e in (-1,)]; [m.ball((.35, v, 2.32), .045, k['lt'], 10) for v in (-w * .3, 0, w * .3)]; m.tube([(.35, -w / 2, 2.42), (.35, w / 2, 2.42)], .006, k['DS'], 4); m.make(name, c); return c
def rose(m, c, z, rot, k, R=5.6):
    """Round stone inlay in the floor: twelve long and twelve short petals between bronze lines."""
    IV_, RD, HO, TL, GN = marble('MarbleIvory', 'ddd2ba'), marble('MarbleRosso', 'a05a44'), marble('MarbleHoney', 'c9a262'), marble('MarbleVerde', '4d8274'), marble('MarbleDeep', '35605a'); a = np.linspace(0, 2 * pi, 97); f = R / 5.6; pol = lambda r, h: np.stack([c[0] + np.cos(a) * r * f, c[1] + np.sin(a) * r * f, 0 * a + z + h], -1)
    for r0, r1, h, mt in ((.0, 5.60, .0, IV_), (5.12, 5.50, .002, GN), (5.50, 5.56, .003, k['BZ']), (5.06, 5.12, .003, k['BZ']), (0, .80, .008, HO), (.80, .86, .009, k['BZ'])): m.grid(np.stack([pol(r0, h), pol(r1, h)]), mt, uv=np.stack([np.stack([a / (2 * pi) * 24, 0 * a + v_], -1) for v_ in (.3, .7)]), smooth=False, flip=True)
    s = np.linspace(0, 1, 19)
    for n, (r0, r1, w, h, mt) in enumerate(((.95, 4.92, .86, .002, (RD, HO)), (.84, 3.05, .44, .005, (TL, TL)))):
        for i in range(12):
            q = rot + (i + .5 * n) * pi / 6; d, e = np.array([cos(q), sin(q)]), np.array([-sin(q), cos(q)]); wd = w * np.sin(pi * s**.86)**.92; r = (r0 + (r1 - r0) * s)[:, None]; T_ = lambda g, u: np.c_[np.asarray(c)[:2] + (d * r + e * (g * (wd + u))[:, None]) * f, 0 * s + z + h]; m.grid(np.stack([T_(-1, 0), T_(1, 0)], 1), mt[i % 2], uv=np.stack([np.stack([0 * s + i + n * 20 + x_, s * (3 - n) * .98 + .01], -1) for x_ in (.1, .9)], 1), smooth=False, flip=True)
            for g in (-1, 1): m.grid(np.stack([T_(g, -.004) + (0, 0, .001), T_(g, .042) + (0, 0, .001)], 1), k['BZ'], smooth=False, flip=g > 0)
def kiosk(m, c, rot, awn, k, R=2.72):
    """Round stand: a slatted counter on a dark foot, a bent timber top, three posts, and a round roof of twelve cloth panels with a scalloped edge and a row of small lamps. Customers stand on the side of rot."""
    x, y, z = c; P = lambda q, r, h: (x + cos(q) * r, y + sin(q) * r, z + h); a = np.linspace(rot - 2, rot + 2, 61); g = lambda r, h: np.stack([x + np.cos(a) * r, y + np.sin(a) * r, 0 * a + z + h], 1); m.grid(np.stack([g(1.84, 0), g(1.84, .09), g(1.70, .095), g(1.70, .98), g(1.20, .98)], 1), k['DS'], smooth=False)
    for i, q in enumerate(np.linspace(rot - 1.985, rot + 1.985, 64)): board(m, P(q, 1.768, .11), P(q, 1.768, .965), .092, .024, k['DK'], up=(cos(q), sin(q), 0), k=i % 13)
    e = np.array([(1.18, .98), (1.93, .98), (1.952, .995), (1.952, 1.035), (1.93, 1.05), (1.18, 1.05), (1.18, .98)]); T = np.stack([g(r, h) for r, h in e], 1); w = np.r_[0, np.cumsum(np.linalg.norm(np.diff(e, axis=0), axis=1))]; m.grid(T, k['DK'], uv=np.stack(np.broadcast_arrays((a - rot)[:, None] * 1.7, w[None]), -1), smooth=False); m.tube(g(1.82, .968), .012, k['GI'], 5)
    n = 12; z0, z1 = 2.84, 3.56; h_ = lambda s: z1 - (z1 - z0) * s**1.4; b = np.linspace(0, 2 * pi, n * 6 + 1); f = np.abs((b * n / (2 * pi)) % 1 - .5) * 2; s = np.linspace(.15, 1, 11)[:, None]; Rr = R * (1 - .035 * (1 - f**2)); ring = lambda r, h: np.stack([x + np.cos(b) * r, y + np.sin(b) * r, z + h + 0 * b], -1); u = b * n / (4 * pi); uv = lambda A_, v: np.stack(np.broadcast_arrays(u, np.asarray(v)[:, None]), -1)
    S_ = np.stack([ring(Rr * q, h_(q) - .06 * sin(pi * q) * (1 - f**2)) for q in s[:, 0]]); m.grid(S_, awn, uv=uv(S_, s[:, 0])); m.grid(np.stack([S_[-1], S_[-1] - np.stack([0 * b, 0 * b, .15 + .07 * (1 - f**2)], -1)]), awn, uv=uv(0, [0, .1])); m.grid(np.stack([ring(.05, z1 + .17), ring(.24, z1 + .12), ring(.56, z1 + .015)]), awn, uv=uv(0, [0, .1, .2]))
    for i in range(n): q = i * 2 * pi / n; m.tube([P(q, R * v * .985, h_(v) - .03) for v in np.linspace(.03, 1, 9)], np.linspace(.026, .016, 9), k['wd'], 6)
    m.tube(ring(1.70, h_(.625) - .120)[:-1], .026, k['BZ'], 8, closed=True); m.tube([P(0, 0, z1 - .10), P(0, 0, z1 + .24)], .03, k['BZ'], 8); m.ball(P(0, 0, z1 + .27), .06, k['BZ'], 12)
    for q in (rot + 2.2, rot + pi, rot - 2.2): m.tube([P(q, 1.5, .02), P(q, 1.70, h_(.625) - .11)], .056, k['wd'], 12); m.revolve([(.12, 0), (.12, .018), (.085, .03), (.076, .17), (.06, .18)], k['DS'], P(q, 1.5, 0), 16); m.revolve([(.062, 0), (.07, .02), (.07, .09), (.05, .12)], k['BZ'], P(q, 1.688, h_(.625) - .20), 14)
    for i in range(9): q = rot + (i - 4) * .46; m.ball(P(q, 2.42, 2.80), .042, k['lt'], 10); m.tube([P(q, 2.42, 2.84), P(q, 2.42, h_(.885) - .05)], .005, k['DS'], 4)
def basket(m, c, d, site, k, rn, kinds=('bush_magenta', 'bush_coral', 'bush_white', 'bloom')):
    """Hanging flower basket on a bracket at a lamp mast. c: point on the mast, d: direction of the bracket."""
    c = np.asarray(c, float); d = np.array([*d, 0.0]); e = c + d * .50; m.tube([c, c + d * .20 + (0, 0, .10), c + d * .42 + (0, 0, .10), e + (0, 0, .02)], .012, k['BZ'], 6); m.revolve([(0, -.60), (.13, -.585), (.235, -.50), (.275, -.38), (.285, -.37), (.27, -.36), (0, -.38)], k['BZ'], tuple(e), 20)
    for i in range(3): q = i * 2 * pi / 3 + .5; m.tube([e + (0, 0, .02), e + (.275 * cos(q), .275 * sin(q), -.37)], .004, k['BZ'], 4)
    kd = rn.choice(kinds)
    for i in range(6): q = i * 1.05 + rn.uniform(0, .4); r = .17 if i else 0; site.add(kd if i % 3 else rn.choice(kinds), (e[0] + r * cos(q), e[1] + r * sin(q), e[2] - (.40 if i else .34)), rn.uniform(.36, .50), rn.uniform(0, 6.28))
def goods(x, y, z, rot, w=2.7):
    """Middle, two directions along the crate and the lean of the four crates of a stall placed at x, y, z."""
    o = []
    for i in range(4): v = (i - 1.5) * w / 4.15; o.append(lambda a, b, h=0, v=v: (x + (.06 + a * cos(.34)) * cos(rot) - (v + b) * sin(rot), y + (.06 + a * cos(.34)) * sin(rot) + (v + b) * cos(rot), z + 1.05 - a * sin(.34) + h))
    return o
def bike(name, mat, k):
    """City bicycle on its stand, front wheel toward +y, with a basket."""
    c = hidden(name); m = Mesh(); a = np.linspace(0, 2 * pi, 29)[:-1]; T_, G_, S_ = k['IR'], mat, k['GV']; R, yb, yf = .335, -.53, .54
    for y in (yb, yf):
        m.tube(np.stack([0 * a, y + np.cos(a) * R, R + .02 + np.sin(a) * R], 1), .018, T_, 6, closed=True); m.tube(np.stack([0 * a, y + np.cos(a) * (R - .025), R + .02 + np.sin(a) * (R - .025)], 1), .011, S_, 5, closed=True); [m.tube([(.0, y + .02 * cos(q), R + .02 + .02 * sin(q)), (0, y + cos(q) * (R - .03), R + .02 + sin(q) * (R - .03))], .0022, S_, 3, cap=False) for q in np.linspace(0, 2 * pi, 17)[:-1]]; m.tube([(-.05, y, R + .02), (.05, y, R + .02)], .018, S_, 8); q = np.linspace(.35, 2.75, 14); m.grid(np.stack([np.stack([0 * q + s, y + np.cos(q) * (R + .035), R + .02 + np.sin(q) * (R + .035)], 1) for s in (-.028, 0, .028)], 1), G_)
    J = dict(bb=(0, -.10, .30), st=(0, -.24, .80), ht=(0, .33, .86), hb=(0, .37, .70)); pr = lambda p, q, r, mt=G_: m.tube([p, q], r, mt, 8); pr(J['bb'], J['st'], .016); pr(J['bb'], J['hb'], .018); pr((0, -.20, .66), J['ht'], .016); pr(J['hb'], (0, .33, .98), .018); [pr((s * .012, -.10, .30), (s * .045, yb, .355), .010) or pr((s * .012, -.235, .77), (s * .045, yb, .355), .008) or pr((s * .02, .375, .68), (s * .045, yf, .355), .012) for s in (-1, 1)]
    pr(J['st'], (0, -.262, .90), .012, S_); m.sweep([(0, -.40, .935), (0, -.28, .93), (0, -.12, .925)], [(-1, -.35), (1, -.35), (.8, .5), (-.8, .5)], k['IR'], scale=[(.085, .05), (.07, .05), (.025, .035)]); m.tube([(-.29, .16, 1.04), (-.27, .26, 1.05), (-.10, .33, 1.03), (.10, .33, 1.03), (.27, .26, 1.05), (.29, .16, 1.04)], .011, S_, 6); [m.tube([(s * .29, .16, 1.04), (s * .29, .06, 1.035)], .016, k['IR'], 6) for s in (-1, 1)]; m.revolve([(.0, -.006), (.09, -.006), (.09, .006), (0, .006)], S_, (.045, -.10, .30), 18, (0, pi / 2, 0)); m.tube([(-.13, -.10, .30), (-.05, -.10, .30), (.05, -.10, .30)], .008, S_, 5); m.tube([(-.03, -.06, .28), (-.15, .06, .02)], .009, S_, 5)
    q = lambda s, z: [(-.17 * s, .42 - .02, z), (.17 * s, .42 - .02, z), (.17 * s, .42 + .24 * s, z), (-.17 * s, .42 + .24 * s, z)]; B = np.stack([np.array(q(.84, .80)), np.array(q(1, 1.02))], 1); m.grid(B, k['wd'], cu=True, smooth=False); m.ngon(q(.84, .80), k['wd']); m.make(name, c); return c
def sign(k):
    """Chalk board that stands open like an A."""
    c = hidden('menu_board'); m = Mesh(); b = paint('Chalk', '1d2422', .8); w_ = paint('ChalkWhite', 'e9e4d6', .9)
    for s in (-1, 1):
        R_ = (0, s * -.20, 0); at = lambda u, v, h: (s * (.13 - (v - .5) * sin(.20) * 1.0 + h * cos(.2)), u, .52 + (v - .5) * cos(.20) + h * sin(.2) * 0); m.box(at(0, .5, 0), (.02, .56, .92), b, R_); [m.box(at(u, .5, .004), (.03, .04, .98), k['wd'], R_) for u in (-.28, .28)]; [m.box(at(0, v, .004), (.03, .60, .04), k['wd'], R_) for v in (.02, .98)]; [m.box(at(rn_, .80 - i * .10, .012), (.004, l_, .018), w_, R_) for i, (rn_, l_) in enumerate(((0, .30), (-.06, .34), (-.03, .40), (-.09, .28), (-.02, .42), (-.07, .32)))]
    m.make('menu', c); return c
def bed(m, K, site, x0, x1, y0, y1, z, h=.55, kinds=None, dens=.9, sc=(.7, 1.15), lav=.35, seat=0, rn=None, plain=False):
    """Planted bed with a rim of stone blocks, soil, and a light line at its foot. The plants are drawn exactly as in arch.planter. seat: -1 or 1 puts a timber bench on that side. plain: a simpler rim for beds that are never close."""
    import arch; C4 = [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]; kinds = kinds or arch.FLOWERS
    for i in range(4): arc(m, np.array([C4[i], C4[(i + 1) % 4]], float), [(.02, 0), (.02, h - .11), (-.012, h - .11), (-.012, h), (.165, h), (.165, h - .16)] if plain else [(.02, 0), (.02, h - .115), (-.012, h - .11), (-.012, h - .02), (-.004, h - .004), (.012, h), (.155, h), (.165, h - .01), (.165, h - .16)], 140 + i, K['LI'], ln=1.4, plain=plain)
    m.ngon([(x0 + .15, y0 + .15, z + h - .09), (x1 - .15, y0 + .15, z + h - .09), (x1 - .15, y1 - .15, z + h - .09), (x0 + .15, y1 - .15, z + h - .09)], K['SO']); o = .016; q = lambda zz: [(x0 + o, y0 + o, z + zz), (x1 - o, y0 + o, z + zz), (x1 - o, y1 - o, z + zz), (x0 + o, y1 - o, z + zz)]; m.grid(np.stack([q(.05), q(.085)], 1), K['GI'], cu=True, smooth=False)
    if seat:
        xe = x0 if seat < 0 else x1; a, b = y0 + .9, y1 - .9; [board(m, (xe - seat * (.02 + i * .128) + seat * .05, a, z + h + .035), (xe - seat * (.02 + i * .128) + seat * .05, b, z + h + .035), .118, .040, K['DK'], k=int(-y0) % 60 + i) for i in range(3)]; [m.box((xe - seat * .10, v, z + h + .008), (.34, .05, .016), K['DS']) for v in np.arange(a + .3, b, 1.2)]
        for _ in range(int((b - a) * .45)): cushion(m, (xe - seat * .10, (rn or random).uniform(a + .3, b - .3), z + h + .058), (rn or random).choice(K['CU']), (rn or random).uniform(-.25, .25), rn, w=.36)
    for i in range(int((x1 - x0) * (y1 - y0) * dens)): r = random.random(); site.add('lavender' if r < lav else 'grass' if r < lav + .12 else random.choice(kinds), (random.uniform(x0 + .3, x1 - .3), random.uniform(y0 + .3, y1 - .3), z + h - .1), random.uniform(*sc))
def tub(m, c, K, r=1.5, h=.48):
    """Round tree bed with a slatted bench on its rim."""
    m.revolve([(r - .06, 0), (r - .06, h - .09), (r - .03, h - .085), (r - .03, h - .02), (r - .05, h), (r - .45, h), (r - .45, h - .10)], K['LI'], c, 48, smooth=False); m.revolve([(r - .055, .05), (r - .055, .085)], K['GI'], c, 48); m.revolve([(r - .44, h - .10), (.3, h - .07), (0, h - .06)], K['SO'], c, 24); n = 66; w = 2 * pi * r / n * .78
    for i in range(n): a = i * 2 * pi / n; d = np.array([cos(a), sin(a), 0]); board(m, np.array(c) + d * (r - .43) + (0, 0, h + .034), np.array(c) + d * (r + .015) + (0, 0, h + .034), w, .036, K['DK'], k=i % 9)
    m.revolve([(r - .30, h), (r - .30, h + .017), (r - .26, h + .017), (r - .26, h)], K['DS'], c, 48)
