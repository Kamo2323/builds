"""The sky of the film. A smooth clear sky for a low sun, and over it the cumulus clouds of a photograph.
The photo was taken at noon. So every cloud is first split into its own light and the blue behind it, then lit again by the sun of the film: cream on the sunny side, blue grey below, bright edges close to the sun.
python src/sky.py [width] -> assets/hdri/light_sky.exr. The sun stands in the middle of the picture. The rows go from straight up to LOW degrees below the horizon. src/look.py adds the disc of the sun."""
import os; os.environ['OPENCV_IO_ENABLE_OPENEXR'] = '1'
import cv2, numpy as np, sys
sys.path.insert(0, 'src'); import layout as L
DIR = (open('work/.main').read().strip() if os.path.exists('work/.main') else '.') + '/assets/hdri/'      # a private copy of the project uses the pictures of the main folder
PHOTO, CLEAR, OUT = DIR + 'light_kloofendal_48d_partly_cloudy_puresky_8k.hdr', DIR + 'syferfontein_18d_clear_puresky_4k.hdr', DIR + 'light_sky.exr'
LOW, SUN_U, SUN_E = 2.7, .59497, 47.9        # where the photo has its own sun
ZOOM, DOWN, SEAM = 1.3, 4.0, -72.0            # the clouds are a little larger and lower than in the photo. The seam lies in the west, where the camera never looks
v3 = lambda *q: np.array(q, np.float32); LUM = v3(.21, .72, .07)
SIDE, BACK, WARM = v3(.58, .80, 1.04), v3(.10, .08, .06), v3(1.80, 1.37, .88)      # horizon at the side, what is added away from the sun, close to the sun. The haze in src/core.py has the same colours
def st(x, a, b): q = np.clip((x - a) / (b - a), 0, 1); return q * q * (3 - 2 * q)
def angles(h, w, u=.5, bottom=-90., rows=slice(None)):
    """elevation and azimuth from the sun of every pixel, in radians"""
    return np.meshgrid(np.radians(90 - (np.arange(h, dtype=np.float32)[rows] + .5) / h * (90 - bottom)), np.radians(((np.arange(w, dtype=np.float32) + .5) / w - u) * 360), indexing='ij')
def cos_sun(e, a, se): return np.sin(e) * np.sin(se) + np.cos(e) * np.cos(se) * np.cos(a)
def terms(e, g):
    """what the brightness of a clear sky depends on: height and angle to the sun"""
    z = e / (np.pi / 2); q = g / (np.pi / 2); k = np.maximum(z, -.02); d = np.degrees(g); o = np.exp(-k * 14)
    return np.stack([np.ones_like(z), z, z * z, z**3, o, np.exp(-k * 40), q, q * q, q**3, z * q, np.exp(-d / 8), np.exp(-d / 22), o * q, o * q * q, np.exp(-d / 3.5)], -1)
def solve(X, y, w): s = np.sqrt(w)[:, None]; return np.linalg.lstsq(X * s, y * s, rcond=None)[0]
def fit_clear():
    """a formula for a photographed clear sky, without its noise and the hills on its horizon"""
    p = cv2.resize(cv2.imread(CLEAR, -1)[:, :, ::-1].astype(np.float32), (512, 256), interpolation=cv2.INTER_AREA); e, a = angles(256, 512, .60009765625); g = np.arccos(np.clip(cos_sun(e, a, np.radians(18.457)), -1, 1)); E = np.degrees(e)
    hill = (E < 8) & (np.abs(np.abs((np.degrees(a) + 180) % 360 - 180) - 105) < 20); ok = (E > .8) & (np.degrees(g) > 5.5); return solve(terms(e, g)[ok], np.log(np.maximum(p[ok], 1e-3)), np.where(hill, .05, np.cos(e))[ok])
def split(photo):
    """photo = m * white + t * clear sky. m is the light of the cloud, t how much of the blue behind it is seen. Works like a blue screen."""
    H, W = photo.shape[:2]; h, w = H // 8, W // 8; small = np.nan_to_num(cv2.resize(np.minimum(photo[::2, ::2], 60).astype(np.float32), (w, h), interpolation=cv2.INTER_AREA), posinf=60); e, a = angles(h, w, SUN_U, 90 - H / W * 360); g = np.arccos(np.clip(cos_sun(e, a, np.radians(SUN_E)), -1, 1)); E = np.degrees(e)
    X = terms(e, g)[..., :12].reshape(-1, 12); Y = np.log(np.maximum(small, 1e-3)).reshape(-1, 3); ok = ((E > -1.5) & (E < 75) & (np.degrees(g) > 6)).ravel(); wt = ok * np.clip((Y[:, 2] - Y[:, 0] - .35) / .5, 0, 1)**2 + 1e-6 * ok
    for _ in range(14): B = solve(X, Y, wt); r = Y - X @ B; d = r[:, 0] * .6 + r[:, 1] * .4; wt = ok * np.where(d > 0, np.exp(-(d / .10)**2), np.exp(-(d / .30)**2)) + 1e-7 * ok      # blue pixels show the clear sky, clouds drop out step by step
    S = np.exp((X @ B).reshape(h, w, 3)).astype(np.float32); l = small @ LUM; z = (E > 8) & (E < 35) & (np.degrees(g) > 40); c = z & (l > np.percentile(l[z], 97)); white = np.median(small[c] / small[c].mean(1, keepdims=True), 0); white = (white / (white @ LUM)).astype(np.float32)
    S = cv2.resize(S, (W, h), interpolation=cv2.INTER_LINEAR); out = np.zeros((H, W, 2), np.float16); aa = white @ white
    for y0 in range(0, H, 164):
        y1 = min(H, y0 + 164); p = np.nan_to_num(np.minimum(photo[y0:y1].astype(np.float32), 60), posinf=60); y = (np.arange(y0, y1) + .5) / H * h - .5; i = np.clip(y.astype(int), 0, h - 2); f = np.clip(y - i, 0, 1)[:, None, None].astype(np.float32); s = S[i] * (1 - f) + S[i + 1] * f
        b, c, d, k = s @ white, (s * s).sum(-1), p @ white, (p * s).sum(-1); D = np.maximum(aa * c - b * b, 1e-6); m, t = (d * c - b * k) / D, (aa * k - b * d) / D; m = np.where(t > 1, np.maximum((p - s) @ white / aa, 0), np.where(t < 0, d / aa, m)); out[y0:y1, :, 0] = np.maximum(m, 0); out[y0:y1, :, 1] = np.clip(t, 0, 1)
    return out
def horizon(c):
    """colour of the air far away. c is the cosine of the angle to the sun"""
    q = SIDE + BACK * st(-c, -.35, .75)[..., None]; return q + (WARM - q) * (np.maximum(c, 0)[..., None]**8 * .9)
def clear_sky(e, g, c, B):
    """The fitted sky with richer blue, brighter toward the horizon and away from the sun, and with a small white zone round the sun."""
    x = np.exp(terms(np.maximum(e, np.radians(.9)), np.maximum(g, np.radians(4))) @ B).astype(np.float32); l = (x @ v3(.2, .7, .1))[..., None]; x = np.maximum(l + (x - l) * 1.35, .004); z = np.maximum(np.sin(e), 0)[..., None]; d = np.degrees(g)[..., None]
    x = x * (1 + st(-c, -.35, .75)[..., None] * v3(.75, .66, .58) * np.exp(-z * 2.2)) * (1 + (1 - np.exp(-(d / 45)**2)) * .85 * np.exp(-z / .17) * v3(.95, 1.05, 1.10)); x = x * (1 - .56 * np.exp(-(np.maximum(d - 3, 0) / 24)**2) * st(d, .8, 4.5)); k = np.exp(-z * 13) * .80
    return np.minimum(x * (1 - k) + horizon(c) * k, 8).astype(np.float32)
pad = lambda x: cv2.copyMakeBorder(x.astype(np.float32), 0, 0, 4, 4, cv2.BORDER_WRAP)
def clouds(im, e, a):
    """light and cover of the photographed clouds in these directions. im is padded"""
    w = im.shape[1] - 8; E = (np.degrees(e) + DOWN) / ZOOM; A = (np.degrees(a) - SEAM) % 360; u = (A + SEAM) / ZOOM / 360 + SUN_U; q = cv2.remap(im, ((u % 1) * w + 3.5).astype(np.float32), ((90 - E) / 360 * w - .5).astype(np.float32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    k = st(np.degrees(e), .6, 2.6) * (1 - st(E, 38, 52)) * st(E, .3, 2.0) * st(np.minimum(A, 360 - A), 1, 26); c = 1 - np.clip(q[..., 1], 0, 1); m = np.clip(q[..., 0], 0, 3); return np.minimum(m / np.maximum(c, .2), 3), c * st(q[..., 2], .05, .17) * k
def wblur(x, sx, sy): p = int(sx * 3) + 1; return cv2.GaussianBlur(cv2.copyMakeBorder(x.astype(np.float32), 0, 0, p, p, cv2.BORDER_WRAP), (0, 0), sigmaX=sx, sigmaY=sy, borderType=cv2.BORDER_REPLICATE)[:, p:-p]
def shrink(x, k): return cv2.resize(x.astype(np.float32), (x.shape[1] // k, x.shape[0] // k), interpolation=cv2.INTER_AREA) if k > 1 else x.astype(np.float32)
def build(W, mt, B):
    """Every cloud gets the same range from its shaded base (0) to its sunny top (1), measured in its neighbourhood. Then the light of the film goes on it."""
    fr = (90 + LOW) / 180; H = int(round(W / 2 * fr)); w = 1024; h = int(round(w / 2 * fr)); se = np.radians(L.SUN_EL); s = (11 * w / 360, 4 * w / 360); layers = lambda k: (lambda m, t: pad(np.stack([m, t, wblur(1 - t, 3.5 / k, 3.5 / k)], -1)))(shrink(mt[..., 0], k), shrink(mt[..., 1], k))      # light, share of the sky, and a soft copy of the cover that tells thin cloud from noise
    b, c = clouds(layers(mt.shape[1] // w), *angles(h, w, .5, -LOW)); wt = (c > .55) * c + 1e-4; n = wblur(wt, *s) + 2e-3; mu = (wblur(b * wt, *s) + 1e-3) / n; sd = np.sqrt(np.maximum((wblur(b * b * wt, *s) + 5.4e-4) / n - mu * mu, 1e-5)); stat = cv2.resize(np.stack([mu, sd], -1).astype(np.float32), (W, h), interpolation=cv2.INTER_LINEAR)
    src = layers(max(1, int(mt.shape[1] / W / ZOOM + .5))); out = np.zeros((H, W, 3), np.float16)
    for y in range(0, H, 256):
        i = slice(y, min(H, y + 256)); e, a = angles(H, W, .5, -LOW, i); q = np.clip((np.arange(i.start, i.stop) + .5) / H * h - .5, 0, h - 1.001); j = q.astype(int); mu, sd = np.moveaxis(stat[j] + (stat[j + 1] - stat[j]) * (q - j).astype(np.float32)[:, None, None], -1, 0)
        c0 = cos_sun(e, a, se); g = np.arccos(np.clip(c0, -1, 1)); base = clear_sky(e, g, c0, B); b, c = clouds(src, e, a); r = (np.clip(.45 + (b - mu) / (sd * 3 + .03), 0, 1.25)**1.15)[..., None]
        back = st(-c0, -.45, .7)[..., None]; near = np.exp(-(np.degrees(g) / 24)**2)[..., None]; lit = 1.45 * v3(1.10, 1, .86) * (1 - back) + 1.95 * v3(1.03, 1, .94) * back; shade = .52 * v3(.80, .93, 1.12) * (1 - back) + .80 * v3(.86, .95, 1.10) * back
        lit = lit * (1 - near) + v3(3.0, 2.55, 1.85) * near; shade = shade * (1 - near) + v3(.95, .86, .74) * near; far = np.exp(-np.maximum(np.sin(e), 0) * 10)[..., None] * .72; cloud = (shade + (lit - shade) * r) * (1 - far) + base * (1 + .22 * r) * far; c = c[..., None]; out[i] = base * (1 - c) + cloud * c
    return out
if __name__ == '__main__':
    import exr; W = int(sys.argv[1]) if len(sys.argv) > 1 else 8192; photo = np.minimum(cv2.imread(PHOTO, -1)[:2132, :, ::-1], 1e4).astype(np.float16); mt = split(photo); del photo; s = build(W, mt, fit_clear()); out = sys.argv[2] if len(sys.argv) > 2 else OUT
    if os.path.exists(out) and len(sys.argv) < 3: sys.exit(f'{out} is there already')
    exr.write(out, s); print(out, s.shape, 'highest', float(s.max()))
