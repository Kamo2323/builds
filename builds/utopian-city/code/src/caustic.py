"""Nets of light on the river bed: sunlight followed through a calculated water surface, red, green and blue on their own, because water bends them a little differently.
python src/caustic.py [first last], or a longer list of pictures -> assets/water_v2/c_NNN.exr   (mean value 1, tile 9 m, 240 pictures, then it repeats after 8 s)"""
import sys, numpy as np, cv2; sys.path.insert(0, 'src'); import waves as W; N, TILE, f4 = W.N, 9.0, np.float32; cv2.setNumThreads(1)
S = W.spectrum(TILE, ((1.05, 6.0, .075, 0, 1.0, 2.4), (.52, 6.0, .055, 70, 1.0, 1.2)), 12); DEPTH = 2.0
def net(t, k=2):
    """k x k rays a pixel. Each ray lands DEPTH below the surface and shares its light between the four pixels round it."""
    px = TILE / N; kx, ky, K, H, w = S; h = H * np.exp(-1j * w * t); g = np.fft.ifft2(np.stack([1j * kx * h, 1j * ky * h])).real; g = [np.pad(q.astype(f4), 2, mode='wrap') for q in g]; q = (np.arange(N * k, dtype=f4) + .5) / k; X, Y = np.meshgrid(q, q); a, b = (cv2.remap(v, X + 1.5, Y + 1.5, cv2.INTER_LINEAR) for v in g); out = []
    for bend in (.2460, .2500, .2555):
        x, y = X - a * bend * DEPTH / px - .5, Y - b * bend * DEPTH / px - .5; i, j = np.floor(x).astype(np.int32), np.floor(y).astype(np.int32); fx, fy = (x - i).ravel(), (y - j).ravel(); acc = np.zeros(N * N, f4)
        for dx, dy, c in ((0, 0, (1 - fx) * (1 - fy)), (1, 0, fx * (1 - fy)), (0, 1, (1 - fx) * fy), (1, 1, fx * fy)): acc += np.bincount((((j + dy) % N) * N + (i + dx) % N).ravel(), c, minlength=N * N).astype(f4)
        out.append(acc.reshape(N, N) / k**2)
    o = cv2.GaussianBlur(np.pad(np.dstack(out), ((8, 8), (8, 8), (0, 0)), mode='wrap'), (0, 0), .8)[8:-8, 8:-8]; return o
if __name__ == '__main__':
    W.OUT.mkdir(parents=True, exist_ok=True); a = [int(q) for q in sys.argv[1:]] or [0, W.NF - 1]; F = range(a[0], a[1] + 1) if len(a) == 2 else a
    for i in F:
        c = net(i / W.NF * W.T); W.write(W.OUT / f'c_{i:03d}.exr', W.coarse(c, 6))
        if i == F[0]: print('c mean', c.mean().round(3), 'deviation', c.std().round(3), 'largest', c.max().round(1), flush=True)
