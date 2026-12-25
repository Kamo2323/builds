"""Musical time and effect times. Everything here comes from src/layout.py (dictionary T), so the sound follows when the picture moves a little."""
import os, re, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
import numpy as np
import layout as L
T = L.T; SR = 48000; DUR = float(T['end']); N = int(round(DUR * SR))
S0_ = round(T['strike0'] * L.FPS) / L.FPS
# (name, start, end, bars of 3/4). Downbeats fall on the star, the snowflake, the workshop, the train, the tower, the first stroke, the launch, the plaque and the opening of the plaque.
SECT = [('box', 0., T['star'], 8), ('star', T['star'], T['flake0'], 4), ('lake', T['flake0'], T['shop0'], 8), ('shop', T['shop0'], T['train0'], 6), ('train', T['train0'], T['tower0'], 7), ('tower', T['tower0'], S0_, 2),
        ('strike', S0_, S0_ + 1.5, 2), ('launch', T['launch'], T['plaque0'], 5), ('plaque', T['plaque0'], T['plaque1'], 1), ('map', T['plaque1'], T['iris0'], 2), ('home', T['iris0'], T['end'], 2)]
S = {n: (a, b, k) for n, a, b, k in SECT}
# The tempo glides: one smooth curve through all downbeats that open a section. Only the tower and the strokes keep a strict tempo of their own.
from scipy.interpolate import PchipInterpolator
FIRST, LAST = ('box', 'star', 'lake', 'shop', 'train'), ('launch', 'plaque', 'map', 'home'); BAR = {}
def _glide(names, before, after):
    b = [-before[1]]; t = [S[names[0]][0] - before[0]]; p = 0
    for n_ in names: BAR[n_] = p; b.append(p); t.append(S[n_][0]); p += S[n_][2]
    return PchipInterpolator(b + [p, p + after[1]], t + [S[names[-1]][1], S[names[-1]][1] + after[0]])
_len = lambda n_: (S[n_][1] - S[n_][0], S[n_][2]); G1, G2 = _glide(FIRST, _len('home'), _len('tower')), _glide(LAST, _len('launch'), _len('box'))
def at(sec, bar, beat=0.):
    """Seconds of a beat (quarters, 0 to 3) in a bar of a section. The bar may run past the section."""
    x = bar + beat / 3
    if sec in FIRST: return float(G1(BAR[sec] + x))
    if sec in LAST: return float(G2(BAR[sec] + x))
    a, b, k = S[sec]; return a + (b - a) * x / k
fr = lambda t: round(t * L.FPS) / L.FPS
home = lambda a, b: a + .72 * (b - a)      # moment at which a part moved by layout.lock() from a to b reaches its place
STRIKES = [fr(T['strike0']) + i * 3 / L.FPS for i in range(12)]      # one stroke every 3 frames, on the frames that src/midnight.py uses
# ---- cue times of the picture, with the same formulas as the scene files (tree, lake, shop, train, midnight, finale)
def text(f): return open(os.path.join(os.path.dirname(L.__file__), f), encoding='utf8').read()
def grab(f, name, default, **ns):
    """Reads one constant from a scene file, so the sound follows when a helper changes it. Those files need Blender and cannot be imported."""
    try: m = re.search(r'(?m)(?:^|; ) *' + re.escape(name) + r' = (.+?)(?:;|\s+#|$)', text(f)); return eval(m[1], dict(vars(L), os=os, L=L, T=T, **ns))
    except Exception: print('NOTE default used for', name, 'of', f); return default
def find(f, pat, default):
    """All numbers that a pattern catches in a scene file."""
    r = [tuple(map(float, m if isinstance(m, tuple) else (m,))) for m in re.findall(pat, text(f))]
    if len(r) < len(default): print('NOTE default used for', pat, 'of', f); return default
    return r
def tier_arrivals():
    Nt = L.TREE_TIERS; Z = grab('tree.py', 'Z', .92 + 3.88 * np.linspace(0, 1, Nt) ** .90); f = np.arange(int((T['trunk0'] - .3) * L.FPS), 170); h = np.array([L.trunk(k / L.FPS) for k in f]); return [float(f[np.argmax(h - .33 - .036 * (Nt - 1 - i) >= Z[i] - 1e-4)]) / L.FPS for i in range(Nt)]
def trunk_stages(): f = np.arange(int((T['trunk0'] - .3) * L.FPS), 166); h = np.array([L.trunk(k / L.FPS) for k in f]); return [float(f[np.argmax(h - 1.29 >= .02 + k * .98)]) / L.FPS for k in range(4)]
PETALS = [[.03 + .13 * (2 - k) + .10 * ((i * 3) % n_) / n_ + .72 * 2.1 for i in range(n_)] for k, n_ in enumerate((6, 8, 8))]      # outer, middle and inner ring reach their place
def _train():
    """Runs the first lines of train.py, which only need layout.py: speed of the engine and the click of every arch. Returns [(second of the pier, second of the roadway)]."""
    try:
        s = text('train.py'); a = s.index('H, QA, NSEG'); ns = dict(vars(L), os=os, L=L, T=T); exec(s[a:s.index('# ----', s.index('def arrive'))], ns); return [(ns['click'](i) - ns['BODY'], ns['click'](i)) for i in range(ns['NSEG'])]
    except Exception as e:
        print('NOTE default used for the arches:', e); f = np.arange(560, 800, .25); s = np.array([L.train_s(k) for k in f]); seg = (L.RAIL.len - 4.6) / 21; c = [float(np.interp(4.6 + i * seg, s, f)) / L.FPS - .07 for i in range(21)]; return [(t - .17, t) for t in c]
ARCH = _train(); arches = lambda: [r for _, r in ARCH]
PANELS = [(t_, d) for t_ in grab('shop.py', 'T0', [T['shop0'] + .15 * i for i in range(5)]) for d in (.43, .76, 1.05)]      # ground floor, upper floor and roof of each bay click home
MIDDLE = sorted({round(home(a, b), 3) for a, b in find('shop.py', r'lock\(sec\(f\), (2\d\.\d+), (2\d\.\d+)', [(20.28, 20.95), (20.9, 21.25), (21.1, 21.4), (21.3, 21.62), (21.38, 21.74)])})      # balcony, storey, gables and roof leaves of the middle bay
BLOW = grab('shop.py', 'BEAT', .611)      # seconds between two blows of one hammer
WINDOWS = sorted(k / L.FPS for k in grab('shop.py', 'ORD', (510, 514, 512, 517, 511, 518, 516, 520, 519, 521, 520, 522, 524, 523, 526))); ROOMS = [k / L.FPS for k in grab('shop.py', 'ROOMLIT', (509, 512, 515, 518, 521))]
STAGES = [T['tower0'] + v[0] for v in grab('midnight.py', 'LOCKED', dict(a=(.56,), b=(.93,), c=(1.20,), d=(1.44,), e=(1.63,), f=(1.80,))).values()]
_pa, _pb = find('lake.py', r'b = min\(t0 \+ ([\d.]+) \+ dl \* ([\d.]+), t1\)', [(1.5, .68)])[0]; _pd = [d[0] for d in find('lake.py', r'tiers\.append\(\(g, [\d.]+, ([\d.]+)\)\)', [(d,) for d in (0., .10, .55, .22, .75, .62, .92, 1.18)])]
PALACE = [min(T['palace0'] + .10 + _pa + d * _pb, T['palace1']) for d in _pd]
SKATE = [grab('lake.py', 'beats', [12.55 + .24 * i, 14.1 + .2 * i, 15.2 + .17 * i], i=i) for i in range(6)]      # start of each turn of a skater, .85 s long
LEAVES = [home(T['plaque0'] + .018 * i, T['plaque1'] + .018 * i - .1) for i in range(8)]
def letters():
    """The second at which every letter of the plaque locks, with the width of the real glyphs, as in finale.py. Returns [(second, place from -1 to 1, line)]."""
    try:
        from matplotlib.textpath import TextPath; from matplotlib.font_manager import FontProperties; fp = FontProperties(fname='C:/Windows/Fonts/constanb.ttf'); wd = lambda c, z: TextPath((0, 0), c, size=z, prop=fp).get_extents().width
    except Exception: wd = lambda c, z: z * .62
    out = []
    for line, (word, z) in enumerate((('MERRY', 14.8), ('CHRISTMAS', 11.5))):
        W = [wd(c, z) for c in word]; x = -(sum(W) + z * .135 * (len(W) - 1)) / 2
        for w in W: cx = x + w / 2; x += w + z * .135; q0 = T['letters0'] + (T['letters1'] - T['letters0'] - .35) * (cx + 36) / 72; out.append((home(q0, q0 + .35), cx / 36, line))
    return sorted(out)
LETTERS = letters()
RIM0, RIM1 = (k / L.FPS for k in find('finale.py', r'ease\(f, (\d+), (\d+)\)\)\), 9', [(908, 940)])[0])      # the gold rim rises round the map
if __name__ == '__main__':
    for n, a, b, k in SECT: print(f'{n:7s} {a:6.2f} {b:6.2f}  bars:', ' '.join(f'{at(n, i + 1) - at(n, i):.3f}' for i in range(k)))
    print('tiers', np.round(tier_arrivals(), 2), '\narches', np.round(arches(), 2), '\nwindows', np.round(WINDOWS, 2), 'rooms', np.round(ROOMS, 2), 'middle', np.round(MIDDLE, 2), '\ntower', np.round(STAGES, 2), 'palace', np.round(PALACE, 2), 'letters', np.round([a for a, _, _ in LETTERS], 2), 'rim', round(RIM0, 2), round(RIM1, 2), 'blow', BLOW, '\nskaters', np.round(SKATE, 2).tolist())
