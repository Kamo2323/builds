"""Lens and grade.  python src/post.py DIR [more DIRs or files]   Reads linear EXR, writes DIR/png/NNNN.png and DIR/sheet.jpg. The picture gets halation, bloom, a filmic curve, vignette, fine grain and the place names."""
import os, sys; os.environ['OPENCV_IO_ENABLE_OPENEXR'] = '1'
import cv2, numpy as np; from pathlib import Path; sys.path.insert(0, str(Path(__file__).parent)); import layout as L
from PIL import Image, ImageDraw, ImageFont
IN = np.array([[.59719, .35458, .04823], [.07600, .90834, .01566], [.02840, .13383, .83777]]); OUT = np.array([[1.60475, -.53108, -.07367], [-.10208, 1.10813, -.00605], [-.00327, -.07276, 1.07602]])
NAMES = [('THE GREAT TREE', 5.6, 8.7, 'l'), ('THE FROZEN LAKE', 13.9, 16.8, 'l'), ("SANTA'S WORKSHOP", 20.35, 22.55, 'r'), ('THE MAIL TRAIN', 27.7, 30.3, 'l'), ('MIDNIGHT', 32.4, 35.0, 'r')]
def tone(x):
    x = np.maximum(x, 0) @ IN.T.astype(np.float32); x = (x * (x + .0245786) - .000090537) / (x * (.983729 * x + .4329510) + .238081); x = np.clip(x @ OUT.T.astype(np.float32), 0, 1); return np.where(x <= .0031308, 12.92 * x, 1.055 * x ** (1 / 2.4) - .055)
def blur(x, s):      # wide blur through a small picture
    k = max(int(s / 4), 1); h, w = x.shape[:2]; y = cv2.resize(x, (max(w // k, 8), max(h // k, 8)), interpolation=cv2.INTER_AREA); y = cv2.GaussianBlur(y, (0, 0), s / k); return cv2.resize(y, (w, h), interpolation=cv2.INTER_CUBIC)
def lens(x, ev=0.):
    """Linear picture, blue last (RGB)."""
    h, w = x.shape[:2]; u = w / 1920; x = np.nan_to_num(np.maximum(x, 0), posinf=50) * 2 ** ev; hi = np.minimum(np.maximum(x - .8, 0), 14); b1, b2, b3 = blur(hi, 5 * u), blur(hi, 22 * u), blur(hi, 80 * u)
    x = x * .55 + cv2.GaussianBlur(x, (0, 0), .85 * u) * .45 if u > .6 else x      # a lens is never as sharp as a renderer
    x = x + b1 * [.10, .07, .05] + b2 * [.100, .046, .026] + b3 * [.055, .034, .028]; yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); r = np.hypot((xx - w / 2) / (w / 2), (yy - h / 2) / (h / 2) * .8); x = x * (1 - .30 * np.clip(r - .35, 0, 1) ** 1.6)[..., None]; return x.astype(np.float32)
def grade(x, f):
    y = tone(x * 1.05); l = y @ np.array([.2126, .7152, .0722], np.float32); y = l[..., None] + (y - l[..., None]) * 1.10; sh = np.clip(1 - l / .35, 0, 1)[..., None]; y = y + sh * np.array([-.004, .003, .012]) * (1 - sh * .3); y = np.clip(y, 0, 1); y = y * .94 + (y * y * (3 - 2 * y)) * .06
    rng = np.random.default_rng(f + 5); h, w = l.shape; g = cv2.GaussianBlur(rng.normal(0, 1, (h, w)).astype(np.float32), (0, 0), .65) * 1.6; return np.clip(y + g[..., None] * .0105 * (1 - .5 * l[..., None]), 0, 1)
def name(y, f):
    """Small engraved place name with a thin ornament line, fading in and out."""
    h, w = y.shape[:2]; t = f / L.FPS
    for s, a, b, side in NAMES:
        k = L.ease(t, a, a + .6) * (1 - L.ease(t, b - .5, b))
        if k <= 0: continue
        q = 2; W, H = w * q, h * q; m = Image.new('L', (W, H), 0); d = ImageDraw.Draw(m); F = ImageFont.truetype('C:/Windows/Fonts/constanb.ttf', int(H * .045)); sp = H * .0076; ws = [d.textlength(c, font=F) for c in s]; tw = sum(ws) + sp * (len(s) - 1); cx = W * (.195 if side == 'l' else .805); x = cx - tw / 2; y0 = H * (.115 if s[0] != 'S' else .082)
        for c, cw in zip(s, ws): d.text((x, y0), c, fill=255, font=F, anchor='ls'); x += cw + sp
        yl = y0 + H * .026; lw = tw * .36 * L.ease(t, a + .2, a + 1.); d.line([(cx - lw, yl), (cx - H * .012, yl)], fill=210, width=max(int(H * .0014), 1)); d.line([(cx + H * .012, yl), (cx + lw, yl)], fill=210, width=max(int(H * .0014), 1)); r = H * .0055; d.polygon([(cx, yl - r), (cx + r, yl), (cx, yl + r), (cx - r, yl)], fill=255)
        for sx in (-1, 1): r2 = H * .0022; X = cx + sx * lw; d.ellipse([X - r2, yl - r2, X + r2, yl + r2], fill=230)
        m = np.asarray(m.resize((w, h), Image.LANCZOS), np.float32) / 255; sh = np.clip(cv2.GaussianBlur(m, (0, 0), h * .010) * 1.5, 0, 1); y = y * (1 - .62 * k * sh[..., None]); yy = np.linspace(0, 1, h)[:, None]; e = np.clip(m - np.roll(m, (1, 1), (0, 1)), 0, 1); col = np.array([.98, .87, .66]) + np.clip((.1 - yy) * 4, -.25, .1)[..., None]; y = y * (1 - m[..., None] * k) + np.clip(col + e[..., None] * .25, 0, 1) * m[..., None] * k
    return y
def read(p):
    import OpenEXR
    with OpenEXR.File(str(p)) as e: c = e.channels(); return np.asarray(c['RGB'].pixels if 'RGB' in c else np.stack([c[k].pixels for k in 'RGB'], -1), np.float32)
# Places switch on and off while the camera does not see them, but their lamps still reach the picture. These frames were rendered a second time in DIR/alt with the lamps of the next stretch, and the two pictures are mixed in linear light.
BLEND = [(827, 840), (1049, 1064)]
def mixed(p, f):
    x = read(p); q = Path(p).parent / 'alt' / Path(p).name
    for a, b in BLEND:
        if a < f < b and q.exists(): k = float(L.ease(f, a, b)); return x * (1 - k) + read(q) * k
    return x
def ride(f): return .064 * float(1 - L.ease(f, 330, 356)) if 330 <= f < 356 else 0.      # the lamps of the tree go off at 330, which made the lake 2 percent darker in one step
def one(p, out, ev=0., names=True):
    f = int(''.join(c for c in Path(p).stem if c.isdigit()) or 0); x = mixed(p, f); y = grade(lens(x, ev + ride(f)), f); y = name(y, f) if names else y; cv2.imwrite(str(out), (np.clip(y, 0, 1)[..., ::-1] * 255 + .5).astype(np.uint8)); return y
if __name__ == '__main__':
    ev = float(os.environ.get('EV', '0'))
    for d in sys.argv[1:]:
        d = Path(d); fs = sorted(q for q in d.glob('*.exr') if q.stem.isdigit()) if d.is_dir() else [d]; o = (d if d.is_dir() else d.parent) / 'png'; o.mkdir(exist_ok=True); ims = []
        for q in fs:
            p = o / (q.stem + '.png')
            if not p.exists() or p.stat().st_mtime < q.stat().st_mtime or os.environ.get('RE'): one(q, p, ev)
            ims.append(p)
        if len(ims) > 1: T = [cv2.resize(cv2.imread(str(p)), (640, 360), interpolation=cv2.INTER_AREA) for p in ims[:24]]; n = 2 if len(T) < 5 else 3 if len(T) < 13 else 4; T += [np.zeros_like(T[0])] * (-len(T) % n); cv2.imwrite(str(d / 'sheet.jpg'), np.vstack([np.hstack(T[i:i + n]) for i in range(0, len(T), n)]), [1, 88])
