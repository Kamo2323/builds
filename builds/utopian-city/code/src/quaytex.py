"""Picture sheets for the canal and the promenade. Run once with system Python: python src/quaytex.py   Writes assets/tex_canal/canal_*.png (colour, and height in the alpha channel).
Sources, all CC0 from Poly Haven: hinoki_planks (boards), marble_01 (limestone), granite_tile_04 (granite). Joints in the photographs are cut out, so the materials can lay their own stones and boards."""
import cv2, numpy as np, sys
from pathlib import Path
R = Path(__file__).resolve().parent.parent; M = Path((R / 'work/.main').read_text().strip()) if (R / 'work/.main').exists() else R; T, O = M / 'assets/tex', M / 'assets/tex_canal'; S = 4096      # the sheets are made at 4096 and saved at 2048
rd = lambda p: cv2.imread(str(p), cv2.IMREAD_UNCHANGED).astype(np.float32) / 255; gray = lambda a: a if a.ndim == 2 else a[..., :3].mean(2)
low = lambda a, s: cv2.resize(cv2.GaussianBlur(cv2.resize(a, None, fx=.125, fy=.125, interpolation=cv2.INTER_AREA), (0, 0), s / 8), (a.shape[1], a.shape[0]), interpolation=cv2.INTER_LINEAR)
def save(name, c, h, gain=1.0):
    c, h = (cv2.resize(q, (2048, 2048), interpolation=cv2.INTER_AREA) for q in (c, h)); h = h - low(h, 60); h = np.clip(.5 + h / (h.std() * 7) * gain, 0, 1); cv2.imwrite(str(O / name), (np.clip(np.dstack([c, h]), 0, 1) * 255 + .5).astype(np.uint8)); print(name, c.mean((0, 1))[::-1].round(3), h.std().round(3))
def quilt(col, hgt, rects, step=512, over=128, even=.75, seed=1):
    """Seamless sheet from pieces without joints. The overlaps keep the full contrast of the grain."""
    r = np.random.default_rng(seed); p = step + over; x = np.dstack([col, hgt]); mean = np.concatenate([x[y0:y1, x0:x1].reshape(-1, 4) for x0, y0, x1, y1 in rects]).mean(0); out = np.zeros((S, S, 4), np.float32); w2 = np.zeros((S, S, 1), np.float32); lo_ = np.zeros((S, S, 4), np.float32); w1 = np.zeros((S, S, 1), np.float32)
    e = np.clip(np.minimum(np.arange(p) + .5, p - np.arange(p) - .5) / over, 0, 1); e = e * e * (3 - 2 * e); w = (e[:, None] * e[None])[..., None].astype(np.float32); area = np.array([(x1 - x0 - p) * (y1 - y0 - p) for x0, y0, x1, y1 in rects], float); area = np.maximum(area, 1)
    for i in range(S // step):
        for j in range(S // step):
            x0, y0, x1, y1 = rects[r.choice(len(rects), p=area / area.sum())]; a, b = r.integers(x0, max(x1 - p, x0) + 1), r.integers(y0, max(y1 - p, y0) + 1); q = x[b:b + p, a:a + p]; q = q[::r.choice((-1, 1)), ::r.choice((-1, 1))]; m = q.mean((0, 1)); iy, ix = np.ix_((np.arange(p) + i * step) % S, (np.arange(p) + j * step) % S)
            out[iy, ix] += w * (q - m); w2[iy, ix] += w * w; lo_[iy, ix] += w * (m - mean) * (1 - even); w1[iy, ix] += w
    y = mean + lo_ / w1 + out / np.sqrt(w2); return y[..., :3], y[..., 3]
def boards():
    c, h = rd(O / 'hinoki_planks_diff_4k.jpg'), gray(rd(O / 'hinoki_planks_disp_4k.jpg')); n = 13; q = 4096 / n; m = np.stack([c[int(i * q) + 14:int((i + 1) * q) - 14].mean((0, 1)) for i in range(n)]); C, H = [], []
    for k in range(16):      # 16 boards, 128 pixels each. Three of them are turned copies
        i = k % n; a, b = int(i * q) + 13, int((i + 1) * q) - 13; x = np.dstack([c[a:b] * (m.mean(0) / m[i]) ** .6, h[a:b]]); x = x if k < n else x[::-1, ::-1]; x = cv2.resize(x, (S, 256), interpolation=cv2.INTER_AREA); C.append(x[..., :3]); H.append(x[..., 3] - x[..., 3].mean() + (x[..., :3].mean(2) - x[..., :3].mean()) * .25)
    save('canal_wood_2k.png', np.concatenate(C), np.concatenate(H))
def granite():
    """Speckled flamed granite, 3 m wide."""
    c, h = rd(T / 'granite_tile_04_4k_diff.jpg'), gray(rd(T / 'granite_tile_04_4k_disp.jpg')); X, Y = (391, 1211, 2026, 2848, 3667), (0, 818, 1636, 2456, 3277, 4094); save('canal_granite_2k.png', *quilt(c, h, [(X[i] + 26, Y[j] + 26, X[i + 1] - 26, Y[j + 1] - 26) for i in range(4) for j in range(5)], seed=3))
def limestone():
    """Pale limestone with veins and small holes, 2.5 m wide."""
    c, h = rd(T / 'marble_01_4k_diff.jpg'), gray(rd(T / 'marble_01_4k_disp.jpg')); rows = (((2, 210), (20, 350, 662, 1023)), ((214, 453), (62, 476, 710, 1023)), ((458, 695), (0, 314, 605, 937)), ((701, 1017), (67, 321, 579, 837, 1023)))
    save('canal_lime_2k.png', *quilt(c, h, [(a * 4 + 22, y0 * 4 + 14, b * 4 - 22, y1 * 4 - 14) for (y0, y1), xs in rows for a, b in zip(xs[:-1], xs[1:])], seed=5))
if __name__ == '__main__': boards(); granite(); limestone()
