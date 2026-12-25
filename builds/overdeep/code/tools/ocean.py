# Sea seen from below: choppy wind waves (normal + height) and sharp caustic nets. Output: world/ocean.png, world/caustics.png (r, g nets; b foam noise)
import numpy as np, os, sys
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates
root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); out = os.path.join(root, 'app', 'public', 'assets', 'world'); N = 1024
k = np.fft.fftfreq(N, 1 / N); KX, KY = np.meshgrid(k, k); K = np.hypot(KX, KY); K[0, 0] = 1; ANG = np.arctan2(KY, KX)
def spectrum(seed, S):
    r = np.random.default_rng(seed); return (r.normal(size=(N, N)) + 1j * r.normal(size=(N, N))) * np.sqrt(S)
def ocean():
    wind = .55; d = np.cos(ANG - wind); S = np.zeros((N, N))
    for kp, amp, sp, w in ((7, 1.0, 14, 0), (12, .42, 8, .42), (19, .30, 5, -.5)):  # main wind sea, a crossing sea, short chop
        c = np.cos(ANG - wind - w); S += amp * np.exp(-1.25 * (kp / K) ** 4) * (kp ** 1.0) / K ** 4.1 * np.where(c > 0, c, .15 * -c) ** sp
    S *= np.exp(-(K / 330) ** 2); H = spectrum(3, S); h = np.fft.ifft2(H).real; s = h.std(); H /= s; h /= s
    low = H * np.exp(-(K / 48) ** 2); dx = np.fft.ifft2(1j * KX / K * low).real; dy = np.fft.ifft2(1j * KY / K * low).real
    lam = 11.0; yy, xx = np.mgrid[0:N, 0:N].astype(float); u, v = xx.copy(), yy.copy()  # sharpen crests: every point slides toward the nearest crest
    for _ in range(14): u = .5 * u + .5 * (xx - lam * map_coordinates(dx, [v, u], order=1, mode='grid-wrap')); v = .5 * v + .5 * (yy - lam * map_coordinates(dy, [v, u], order=1, mode='grid-wrap'))
    h = map_coordinates(h, [v, u], order=3, mode='grid-wrap'); h -= h.mean(); h /= h.std()
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2; gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / 2; s = .85 / np.percentile(np.hypot(gx, gy), 98)
    n = np.stack([-gx * s, -gy * s, np.ones_like(h)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True); a = np.clip(h / 7.5 + .45, 0, 1)
    Image.fromarray(np.dstack([(n * .5 + .5) * 255, a * 255]).round().astype(np.uint8), 'RGBA').save(os.path.join(out, 'ocean.png'))
    L = np.array([.5, -.4, .77]); lit = np.clip((n * L).sum(-1), 0, 1); return np.hstack([a, lit])
def net(seed):
    S = np.exp(-((K - 7) / 3) ** 2) + .02 * np.exp(-((K - 15) / 5) ** 2); h = np.fft.ifft2(spectrum(seed, S)).real; h /= h.std()
    gx = np.fft.ifft2(1j * KX * np.fft.fft2(h)).real; gy = np.fft.ifft2(1j * KY * np.fft.fft2(h)).real; g = np.hypot(gx, gy).std(); acc = np.zeros(N * N); r = np.random.default_rng(seed + 5); yy, xx = np.mgrid[0:N, 0:N]
    for i in range(24):
        px, py = xx + r.random((N, N)), yy + r.random((N, N)); a = map_coordinates(gx, [py, px], order=1, mode='grid-wrap') / g; b = map_coordinates(gy, [py, px], order=1, mode='grid-wrap') / g; f = 14 + r.normal() * .5
        tx, ty = px + a * f, py + b * f; acc += np.bincount((ty.astype(int) % N * N + tx.astype(int) % N).ravel(), minlength=N * N)
    acc = acc.reshape(N, N) / acc.mean(); return gaussian_filter(acc, .7, mode='wrap')
if __name__ == '__main__':
    a = ocean(); c, d = net(5), net(12); print('net percentiles', np.percentile(c, [5, 50, 90, 99]).round(2)); old = np.asarray(Image.open(os.path.join(out, 'caustics.png')))[..., 2]
    e = lambda c: np.clip(np.sqrt(c / 9), 0, 1) * 255
    Image.fromarray(np.dstack([e(c), e(d), old]).round().astype(np.uint8)).save(os.path.join(out, 'caustics.png'))
    Image.fromarray((np.hstack([a, np.clip(np.minimum(c, np.roll(d, 77, 1)) / 3, 0, 1)]) * 255).astype(np.uint8)).resize((1800, 600), Image.LANCZOS).save(os.path.join(root, 'temp', 'ocean.jpg'))
