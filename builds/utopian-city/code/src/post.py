"""Film finish: soft light compression, lens glare, sun shafts, flare, film curve, colour, grain. python src/post.py in_dir out_dir [frames]"""
import os; os.environ['OPENCV_IO_ENABLE_OPENEXR'] = '1'
import cv2, numpy as np, sys, glob, concurrent.futures as cf
from pathlib import Path
sys.path.insert(0, 'src'); import layout as L
C = np.load('work/cam.npy')
M1 = np.array([[.842479062253094, .0784335999999992, .0792237451477643], [.0423282422610123, .878468636469772, .0791661274605434], [.0423756549057051, .0784336, .879142973793104]], np.float32)
M2 = np.array([[1.19687900512017, -.0980208811401368, -.0990297440797205], [-.0528968517574562, 1.15190312990417, -.0989611768448433], [-.0529716355144438, -.0980434501171241, 1.15107367264116]], np.float32)
LUM = np.array([.2126, .7152, .0722], np.float32)
def curve(x, pivot=.44, con=1.52):
    """Camera curve: soft roll-off in the highlights (AgX base), then more contrast round the middle tone. x is linear light, the result is what the screen shows."""
    x = np.clip((np.log2(np.maximum(x @ M1.T, 1e-10)) + 12.47393) / (4.026069 + 12.47393), 0, 1); x2 = x * x; x4 = x2 * x2; y = np.clip(15.5 * x4 * x2 - 40.14 * x4 * x + 31.96 * x4 - 6.868 * x2 * x + .4298 * x2 + .1191 * x - .00232, 0, 1)
    return np.clip(np.where(y < pivot, pivot * (y / pivot)**con, 1 - (1 - pivot) * ((1 - y) / (1 - pivot))**con) @ M2.T, 0, 1)
A1 = np.array([[.4122214708, .5363325363, .0514459929], [.2119034982, .6806995451, .1073969566], [.0883024619, .2817188376, .6299787005]], np.float32); A2 = np.array([[.2104542553, .7936177850, -.0040720468], [1.9779984951, -2.4285922050, .4505937099], [.0259040371, .7827717662, -.8086757660]], np.float32); B1, B2 = (np.linalg.inv(q).astype(np.float32) for q in (A1, A2))      # screen colour to OkLab and back
# How each colour of the film is printed: hue in OkLCh (30 red, 70 orange, 100 yellow, 135 green, 195 turquoise, 250 blue, 300 violet), more or less colour, the strongest colour allowed, how much darker strong colour gets, turn of the hue.
# Strong colour on film is dense, not bright. Leaves turn a little toward yellow and go dark instead of neon, the sky turns away from violet, water and flowers get more.
HUE = np.array([(0, 1.10, .21, .12, 0), (28, 1.12, .21, .15, 2), (50, 1.16, .19, .10, 3), (72, 1.14, .155, .04, 0), (95, 1.06, .140, .10, -1), (112, 1.04, .165, .30, 1), (130, 1.08, .165, .40, -3), (150, 1.06, .150, .35, -8), (180, 1.25, .130, .20, -2), (210, 1.25, .130, .15, -4), (235, 1.12, .135, .15, -5), (255, 1.02, .140, .20, -8), (275, 1.0, .155, .15, -3), (300, 1.02, .155, .10, 0), (330, 1.08, .20, .12, 0)], float)
def colour(y, amt=1.9, sat=1.22, warm=.055):
    """Colour separation. Light gets a little warmer and shade a little cooler, only the brightest whites stay clean. Then every hue goes through the table above."""
    l = (y @ LUM)[..., None]; q = np.clip((l - .42) / .40, -1, 1) * np.clip((1.12 - l) / .30, .4, 1) * warm; q = np.where(q > 0, q * np.clip(1 - (y[..., 2:] - y[..., :1]) / .05, 0, 1), q); y = np.clip((l + (y - l) * sat) * np.concatenate([1 + q * .5, 1 + q * .08, 1 - q], -1), 0, 1)
    lab = np.cbrt(np.maximum(y**2.2 @ A1.T, 0)) @ A2.T; L0, a, b = lab[..., 0], lab[..., 1], lab[..., 2]; c = np.hypot(a, b); h = np.degrees(np.arctan2(b, a)) % 360; hh = np.r_[HUE[-1, 0] - 360, HUE[:, 0], 360]; t = np.vstack([HUE[-1:], HUE, HUE[:1]]); i = h.astype(np.int32); f = (h - i).astype(np.float32)
    k, lim, den, sh = ((lambda v: v[i] * (1 - f) + v[i + 1] * f)(np.interp(np.arange(362) % 360, hh, t[:, j]).astype(np.float32)) for j in range(1, 5)); c1 = c * (1 + (k - 1) * amt); x = c1 / lim; c2 = c1 / (1 + x**5)**.2; h = np.radians(h + sh * np.clip(c / .06, 0, 1)); L1 = L0 * (1 - den * np.clip(c2 - .02, 0, 1) * np.clip(L0 * 1.6, 0, 1))
    q = np.stack([L1, c2 * np.cos(h), c2 * np.sin(h)], -1) @ B2.T; return np.clip((q * q * q) @ B1.T, 0, 1)**(1 / 2.2)
# exposure over the film in stops, as a camera operator would ride it: opens up inside the tower, then is briefly too bright on the way out
EXPO = np.array([(0, -.12), (3, -.08), (4.5, 0), (9.2, 0), (10.0, .12), (10.4, .32), (11.0, .95), (11.6, 1.05), (12.8, 1.2), (13.4, .7), (14.2, .27), (16.5, .18), (18, -.10), (19.2, -.24), (21, -.2), (23, -.08), (26, -.08), (29, -.14), (30, -.14)], float)
LIFT = np.array([(0, .10), (3.4, .10), (4.6, .25), (8.6, .25), (9.3, .10), (15.8, .10), (17, .6), (19.6, .6), (20.8, .10), (30, .10)], float)      # how far deep shade opens. More over the city, whose lower third lies in blue shade, and along the canal, where the trees under the railway were nearly black
SAT = np.array([(0, 1.22), (3.4, 1.22), (4.6, 1.60), (8.6, 1.60), (9.3, 1.22), (30, 1.22)], float)      # strength of all colours. More over the city, which is mostly pale walls
WARM = np.array([(0, .0), (3.0, .0), (4.2, .24), (8.6, .24), (9.3, 0), (30, 0)], float)      # warmth in the shade between the towers
def sun_xy(f, w, h):
    x, y, z, yaw, pit, roll, lens, *_ = C[f * 4]; a, p, r = np.radians([yaw, pit, roll]); d = np.array(L.SUN)
    fw = np.array([np.sin(a) * np.cos(p), np.cos(a) * np.cos(p), np.sin(p)]); rt = np.array([np.cos(a), -np.sin(a), 0]); up = np.cross(rt, fw); c = d @ fw
    if c < .05: return None
    u, v = d @ rt / c, d @ up / c; u, v = u * np.cos(r) - v * np.sin(r), u * np.sin(r) + v * np.cos(r); F = lens / 36 * w; return w / 2 + u * F, h / 2 - v * F
def blur(x, s): 
    k = max(1, int(s / 4)); 
    if k == 1: return cv2.GaussianBlur(x, (0, 0), s)
    h, w = x.shape[:2]; return cv2.resize(cv2.GaussianBlur(cv2.resize(x, (max(2, w // k), max(2, h // k)), interpolation=cv2.INTER_AREA), (0, 0), s / k), (w, h), interpolation=cv2.INTER_LINEAR)
def shafts(x, sx, sy, n=5, reach=.55):
    """Radial smear toward the sun of everything brighter than the sky."""
    h, w = x.shape[:2]; k = 4; s = cv2.resize(x, (w // k, h // k), interpolation=cv2.INTER_AREA); cx, cy = sx / k, sy / k; yy, xx = np.mgrid[0:h // k, 0:w // k].astype(np.float32)
    for i in range(n): 
        z = 1 - reach * .5**i; m = cv2.remap(s, ((xx - cx) * (1 + z) / 2 + cx).astype(np.float32), ((yy - cy) * (1 + z) / 2 + cy).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE); s = (s + m) * .5
    return cv2.resize(s, (w, h), interpolation=cv2.INTER_LINEAR)
def red(x):      # strong red petals keep their folds instead of running into full red
    r = x[..., :1]; s = (r - x[..., 1:].max(-1, keepdims=True)) / np.maximum(r, 1e-4)
    return x * (1 - .38 * np.clip((s - .65) / .2, 0, 1) * np.clip((r - .25) / .6, 0, 1))


def relight(x, k, hi=.30, knee=.7, lift=.10, det=1.05, warm=0.0):
    """Dodge and burn as in a darkroom: the picture is split into broad light and fine detail with an edge-keeping filter. Only very bright broad light, such as the sky round the sun, is held back, and deep shade opens a little. Fine detail gets a little stronger. Sunny walls keep their full light."""
    l = np.log2(np.maximum(x @ LUM, 1e-3)); q = 4 if k > .4 else 2; h, w = l.shape; s = cv2.resize(l, (w // q, h // q), interpolation=cv2.INTER_AREA); r = (int(70 * k / q) * 2 + 1,) * 2; bx = lambda a: cv2.blur(a, r, borderType=cv2.BORDER_REPLICATE)
    m = bx(s); v = bx(s * s) - m * m; a = v / (v + .55); b = m - a * m; a, b = (cv2.resize(cv2.GaussianBlur(bx(c), (0, 0), 6 * k), (w, h), interpolation=cv2.INTER_LINEAR) for c in (a, b)); base = a * l + b; soft = lambda z, w_: np.logaddexp(0, z / w_) * w_
    if warm > 0: g = np.clip((-1.6 - base) / 1.6, 0, 1)[..., None] * warm; x = x * (1 + g * np.array([1.0, .22, -.75], np.float32))      # shade is lit by the blue sky alone. A little warmth there, as light that comes back from sunny walls gives it, brings back the colour of leaves and houses
    return x * (2.0**np.clip(-hi * soft(base - knee, .35) + lift * soft(-2.2 - base, .5) + (l - base) * (det - 1), -2.2, 1.6))[..., None].astype(np.float32)
def glare(x, k):
    """What a lens with a light diffusion filter does: a few percent of all light spreads out, near and far. Bright things also get a thin red rim, as light does that bounces off the back of the film."""
    c = np.minimum(x, 14); out = x + blur(np.maximum(x - 1.5, 0).clip(0, 8), 9 * k) * np.array([.075, .020, .006], np.float32); hi = np.minimum(np.maximum(x - 2.2, 0), 14)
    for s, a in ((2.2, .028), (7, .022), (22, .016), (70, .012), (210, .010)): out += (blur(c, s * k) - c) * a
    return out + (blur(hi, 60 * k) * .05 + blur(hi, 200 * k) * .04) * np.array([1, .88, .70], np.float32)
def grade(x, f, ev=.0):
    h, w = x.shape[:2]; k = w / 1920; x = relight(np.nan_to_num(np.minimum(x, 60)).astype(np.float32), k, lift=float(np.interp(f / 30, *LIFT.T)), warm=float(np.interp(f / 30, *WARM.T))); s = None if os.environ.get('NOSUN') else sun_xy(f, w, h); x = glare(x, k); xx, yy = np.arange(w, dtype=np.float32)[None], np.arange(h, dtype=np.float32)[:, None]
    if s:
        sx, sy = s; off = max(0, -sx, sx - w, -sy, sy - h) / w; vis = max(0, 1 - off / .35)
        if vis > 0:
            d = np.hypot(xx - sx, yy - sy) / w; r = shafts(np.clip(x.max(2) - 1.2, 0, 4) * np.exp(-(d / .30)**2), sx, sy, 6, .75); x = x + (r * np.exp(-d / .50) * .36 * vis)[..., None] * np.array([1.0, .82, .56], np.float32)
            ix, iy = int(np.clip(sx, 0, w - 1)), int(np.clip(sy, 0, h - 1)); q = int(7 * k) + 1; seen = float(np.clip(x[max(0, iy-q):iy+q, max(0, ix-q):ix+q].mean() / 12, 0, 1)) * (off == 0)
            if seen > .02:      # flare only while the sun is not covered
                x = x + (np.exp(-np.abs(yy - sy) / (2.2 * k)) * np.exp(-np.abs(xx - sx) / (200 * k)) * .10 * seen)[..., None] * np.array([1.0, .82, .6], np.float32)
                for q, rad, c, a in ((-.35, 34, (.5, .8, 1), .05), (-.62, 90, (1, .6, .3), .028), (.42, 20, (.4, 1, .8), .05), (-1.15, 150, (.4, .6, 1), .02)):
                    gx, gy, r = w / 2 + (sx - w / 2) * q, h / 2 + (sy - h / 2) * q, rad * k; i, j = (slice(int(np.clip(v - r - 1, 0, n)), int(np.clip(v + r + 2, 0, n))) for v, n in ((gy, h), (gx, w))); e = np.hypot(xx[:, j] - gx, yy[i] - gy) / r
                    x[i, j] += (np.clip((1 - e) * 6, 0, 1) * (.5 + .5 * np.clip(e, 0, 1)**4) * a * .45 * seen)[..., None] * np.array(c, np.float32)
    for i, z in ((0, 1.0002), (2, .9998)): x[..., i] = cv2.warpAffine(x[..., i], np.float32([[z, 0, (1 - z) * w / 2], [0, z, (1 - z) * h / 2]]), (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)      # a real lens draws red a touch larger than blue, half a pixel at the edge
    x = x * (1 - .17 * np.clip((xx * 2 / w - 1)**2 * .8 + (yy * 2 / h - 1)**2 * .5, 0, 1.3)**1.5)[..., None]; y = colour(curve(red(x * 2.0**(ev + float(np.interp(f / 30, EXPO[:, 0], EXPO[:, 1]))))), sat=float(np.interp(f / 30, *SAT.T)))
    y = y + (y - cv2.GaussianBlur(y, (0, 0), 1.1 * max(k, .6))) * .28; g = np.random.default_rng(f).normal(0, 1, (h, w, 1)).astype(np.float32); g = cv2.GaussianBlur(g, (0, 0), .55 * max(k, .5))[..., None] if k > .4 else g
    return (np.clip(y + g * .0065 * (1 - np.abs(y.mean(2, keepdims=True) * 2 - 1) * .6), 0, 1) * 255 + .5).astype(np.uint8)
def load(p):
    import OpenEXR
    c = OpenEXR.File(str(p)).channels(); k = [n for n in c if n in ('RGB', 'RGBA') or n.endswith('.RGB') or n.endswith('.RGBA')]
    return np.asarray(c[k[0]].pixels, np.float32)[:, :, :3] if k else np.stack([np.asarray(next(v for n, v in c.items() if n.split('.')[-1] == q).pixels, np.float32) for q in 'RGB'], -1)
def one(a):
    i, o = a; f = int(''.join(c for c in Path(i).stem if c.isdigit())[-4:]); y = grade(load(i), f, EV); cv2.imwrite(o, y[:, :, ::-1], [cv2.IMWRITE_PNG_COMPRESSION, 1] if o.endswith('png') else [cv2.IMWRITE_JPEG_QUALITY, 95]); return o
EV = float(os.environ.get('EV', '-0.08'))
if __name__ == '__main__':
    i, o = sys.argv[1:3]; ext = sys.argv[3] if len(sys.argv) > 3 else 'png'; Path(o).mkdir(parents=True, exist_ok=True); J = [(p, str(Path(o) / (Path(p).stem + '.' + ext))) for p in sorted(glob.glob(i + '/*.exr'))]
    if len(sys.argv) > 4: J = [j for j in J if int(Path(j[0]).stem[1:]) in set(map(int, sys.argv[4].split(',')))]
    new = max(Path(q).stat().st_mtime for q in ('src/post.py', 'src/layout.py', 'work/cam.npy'))       # pictures that are newer than their frame and this code are kept
    J = [j for j in J if not (Path(j[1]).exists() and Path(j[1]).stat().st_mtime > max(new, Path(j[0]).stat().st_mtime))]
    with cf.ThreadPoolExecutor(int(os.environ.get('JOBS', 3))) as ex: print(len(list(ex.map(one, J))), 'graded')
