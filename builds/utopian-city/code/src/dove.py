"""White doves for the inside of the tower, where they pass a few metres from the lens. doves() gives four collections with the wing beat at different moments.
tools/bl.sh src/dove.py writes work/dove.blend, which src/farm.py puts in place of the simple birds of an older film.blend."""
from core import *
import mats as M, look
def feather_mat():
    """Each feather has its own tone, a shaft, and gets darker where the row above covers it. So the wing reads as layers and not as one white sheet."""
    def f(t):
        u, v, _ = t.uv().xyz(); x, y, z = t.ob().xyz(); r = t.white(t.vec((x / .021).floor(), (z / .006).floor(), 3)); e = (v / .036 - .5).abs(); barb = t.noise(t.uv(), 260, 2) * .10 + .92
        k = barb * (r * .13 + .90) * u.step(.0, .055, .60, 1) * (1 - e.step(.0, .05, 1, 0) * .13) * (1 - e.step(.30, .55) * .10); c = t.mix(u.step(.12, .30) * .5, (.88, .86, .82), (.80, .79, .78)).scale(k)
        return t.mixs(.34, t.pbr(c, .5, spec=.3), t.node('BsdfTranslucent', Color=t.vec(.93, .87, .78).scale(k)))
    return M.material('DoveFeather', f)
def body_mat():
    def f(t): P = t.ob(); d = t.voro(P.vmul((1, .62, 1)), 62); n = t.noise(P, 14, 3); y = P.xyz()[1]; c = t.mix(n * .5 + y.step(.20, .10) * .25, (.90, .87, .83), (.78, .75, .72)); return t.pbr(c.scale(1 - d * .16), .62, normal=t.bump(d * -1, .004, .55), spec=.3)
    return M.material('DoveBody', f)
def blade(root, tip, w, up=(0, 0, 1), curl=0.0, tipw=.55, n=9):
    """One feather: a thin, slightly cupped blade with a rounded end and a raised shaft."""
    root, tip = np.asarray(root, float), np.asarray(tip, float); d = tip - root; l = np.linalg.norm(d); d /= l; s = np.cross(d, up); s /= np.linalg.norm(s); u = np.cross(s, d); t = np.linspace(0, 1, n)
    hw = w * (.45 + .55 * np.minimum(t / .35, 1)) * np.where(t > tipw, np.sqrt(np.clip(1 - ((t - tipw) / (1 - tipw + 1e-6))**2, 0, 1)), 1) + .0008
    P = []
    for k, z in ((-1, 0), (-.5, .10), (0, .16), (.5, .10), (1, 0)): P.append(root + d * (t * l)[:, None] + s * (hw * k)[:, None] + u * (z * w - curl * l * t**2)[:, None])
    return np.stack(P, 1)
def wing(sg, FE, BO):
    """Arm with covert feathers and secondaries, and a hand with the long primaries that spread at the tip. Both hang from their joint at the origin."""
    arm, hand = Mesh(), Mesh(); W = .30
    for m, L0, tw in ((arm, W, (1.0, .92)), (hand, .20, (.92, .22))):      # rounded front edge that carries the feathers
        x = np.linspace(0, 1, 8); c = np.linspace(tw[0], tw[1], 8); pr = np.array([(.030, 0), (.024, .013), (0, .018), (-.04, .013), (-.085, .003), (-.04, -.004), (0, -.007), (.022, -.006)])
        y0 = .045 * np.sin(x * pi * .5) if m is arm else .045 - .09 * x**1.6
        m.grid(np.stack([np.stack([np.full(8, sg * L0 * (a if m is arm else a * 1.07 - .07)), y + pr[:, 0] * k, pr[:, 1] * k], 1) for a, y, k in zip(x, y0, c)]), BO, cv=True, flip=sg > 0)
    for row, (ln, wd, z, nn, y1) in enumerate(((.170, .019, .000, 13, -.02), (.100, .017, .0065, 14, -.012), (.066, .015, .0125, 15, .004), (.046, .013, .0175, 16, .018))):      # secondaries, then three rows of coverts on top. The last one lies over the arm, so no slot shows between them
        for i in range(nn):
            a = (i + .3) / nn; m = arm; y = .045 * sin(a * pi * .5) + y1; z0 = z + .0012 * (i % 3); m.grid(blade((sg * W * a, y, z0), (sg * (W * a + .02 * a), y - ln * (1 + .06 * sin(i * 2.1)), z0 - .010), wd, curl=.03), FE)
    for i in range(10):      # primaries: from pointing back to pointing out
        a = i / 9; an = radians(8 + 72 * a**.9); l = .20 + .115 * sin(a * pi * .62 + .25); r0 = (sg * .19 * a, .040 - .085 * a**1.6, .0015 * i); hand.grid(blade(r0, (r0[0] + sg * l * sin(an), r0[1] - l * cos(an), r0[2] + .004), .0185 - .005 * a, curl=-.05 * a, tipw=.62), FE)
    for i in range(9):
        a = i / 8; an = radians(8 + 62 * a); l = .10 - .02 * a; r0 = (sg * .17 * a, .042 - .075 * a**1.6, .012 + .001 * (i % 2)); hand.grid(blade(r0, (r0[0] + sg * l * sin(an), r0[1] - l * cos(an), r0[2] - .006), .015, curl=.03), FE)
    for i in range(10): a = i / 9; an = radians(10 + 52 * a); l = .062 - .012 * a; r0 = (sg * .165 * a, .056 - .072 * a**1.6, .0165); hand.grid(blade(r0, (r0[0] + sg * l * sin(an), r0[1] - l * cos(an), r0[2] - .007), .0125, curl=.03), FE)
    return arm, hand, W
def doves(n=4):
    FE = feather_mat(); BO = body_mat(); BK = M.plain('DoveBeak', 'c9958a', .4); EY = M.plain('DoveEye', '1c0f0c', .08); out = []
    for v in range(n):
        c = hidden(f'dove{v}'); m = Mesh()
        P = [(-.235, .012, .004), (-.19, .010, .026), (-.13, .002, .046), (-.05, -.010, .066), (.03, -.014, .074), (.10, -.006, .066), (.155, .012, .050), (.195, .027, .038), (.232, .037, .036), (.262, .038, .031), (.283, .034, .020), (.293, .031, .010)]
        a = np.linspace(0, 2 * pi, 18, endpoint=False); y = np.array([p[0] for p in P]); yy = np.interp(np.linspace(0, len(P) - 1, 34), np.arange(len(P)), y); z = np.interp(yy, y, [p[1] for p in P]); r = np.interp(yy, y, [p[2] for p in P]); k = np.array([1, 2, 3, 2, 1]) / 9
        sm = lambda q: np.convolve(np.pad(q, 2, mode='edge'), k, 'valid'); z, r = sm(z), sm(r); m.grid(np.stack([np.stack([rr * .94 * np.cos(a), np.full(18, q), zz + rr * np.sin(a) * 1.02], 1) for q, zz, rr in zip(yy, z, r)]), BO, cv=True, flip=True)
        m.tube([(0, .286, .033), (0, .303, .030), (0, .316, .024)], [.0095, .0065, .0015], BK, 8)
        for sg in (-1, 1): m.ball((sg * .0275, .262, .044), .0062, EY, 10)
        for sg in (-1, 1):      # feet folded back under the tail
            m.tube([(sg * .020, -.055, -.034), (sg * .021, -.100, -.034), (sg * .020, -.128, -.026)], [.0042, .0034, .003], BK, 6); [m.tube([(sg * .020, -.126, -.027), (sg * .020 + q, -.160, -.020)], [.0030, .0012], BK, 5) for q in (-.011, 0, .011)]
        for i in range(12):      # tail fan, light and shade between feathers through small steps in height
            q = (i - 5.5) / 5.5; an = radians(27 * q); l = .20 - .018 * q * q; m.grid(blade((.022 * q, -.185, .012 + .0016 * (6 - abs(i - 5.5))), (.022 * q + l * sin(an), -.185 - l * cos(an), .006 + .0016 * (6 - abs(i - 5.5)) - .010 * abs(q)), .0165, curl=.03, tipw=.72), FE)
        m.make(f'dove{v}_body', c)
        f = np.arange(0, 900, 1.0); ph = f / 30 * 2 * pi * 3.0 + v * 1.7; gl = np.clip((.5 + .5 * np.sin(f / 30 * 1.1 + v * 2)) * 1.6, .35, 1)
        up = .16 + .72 * np.sin(ph) * gl; bend = -.10 - .50 * np.clip(np.cos(ph + .35), 0, 1) * gl + .16 * np.clip(-np.cos(ph + .35), 0, 1) * gl; sw = .10 + .30 * np.clip(np.cos(ph + .2), 0, 1) * gl      # the hand trails the arm: it folds on the way up and spreads on the way down
        for sg in (-1, 1):
            A_, H_, W = wing(sg, FE, BO); oa = A_.make(f'dove{v}_arm', c, (sg * .038, .055, .036)); oh = H_.make(f'dove{v}_hand', c, (sg * W, 0, .001)); oh.parent = oa
            look.curves(oa, 'rotation_euler', f, np.stack([.10 * np.cos(ph) * gl, -sg * up, 0 * f + sg * .06], 1)); look.curves(oh, 'rotation_euler', f, np.stack([0 * f, -sg * bend, -sg * sw], 1))
        out.append(c)
    return out
if __name__ == '__main__':
    s = fresh(); B = doves()
    if '--' in sys.argv and 'look' in sys.argv:
        from mathutils import Matrix
        for i, b in enumerate(B): inst(b, ((i % 2) * 1.15 - .57, 0, -(i // 2) * .8), (radians(-55 if i < 2 else 60), radians(20), radians(35 + 60 * i)), 1.0)
        cam_ = D.cameras.new('c'); co = put('c', cam_, None, (0, -3.2, -.4), (radians(90), 0, 0)); s.camera = co; cam_.lens = 45; l = D.lights.new('k', 'SUN'); l.energy = 3; l.angle = .05; put('k', l, None, (0, 0, 5), (radians(40), radians(-30), 0)); w = D.worlds.new('w'); s.world = w; w.color = (.35, .30, .24)
        look.settings(s, 1400, 96); s.render.resolution_y = 900; s.frame_set(int(sys.argv[-1])); s.render.filepath = str(ROOT / 'work/t/dove'); bpy.ops.render.render(write_still=True); print('RENDER dove')
    else:
        D.libraries.write(str(WORK / 'dove.blend'), set(B), fake_user=True, compress=True); print('SAVED', WORK / 'dove.blend', [len(b.objects) for b in B])
