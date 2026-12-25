"""Where the clouds let the sun through: python src/clouds.py -> assets/light_shade.png
A map of the ground, 16 km square, north at the top. Red belongs to the sun of the city until L.KEY_CUT, green to the sun after it. White is full sun, black the shade of a cloud.
Pools of light and wide soft shade part the city into near, middle and far. In even light every house looks the same, like a model. src/look.py puts the map on a sheet that only shadow rays can see."""
import sys, os, numpy as np, cv2; from scipy import ndimage as ndi
N, SIZE, X0, Y0 = 1024, 16000.0, 0.0, 1500.0      # size and middle stand in src/look.py as well
OUT = (open('work/.main').read().strip() if os.path.exists('work/.main') else '.') + '/assets/light_shade.png'
# x, y, radius, strength, stretch north-south. Above 0 the sun comes through, below 0 a cloud stands there. In between the clouds fall by chance.
FIRST = [(-170, 760, 330, 2.6, 1), (830, 290, 330, 2.4, 1), (130, 60, 400, 3.2, 1),                 # sun: the blocks under the first look over the edge, the quarter behind the river, the tower
         (320, 640, 230, -2.4, 1), (330, 1400, 520, -2.2, 1), (640, -650, 380, -2.0, 1), (-200, 1200, 300, -1.0, 1), (1700, 300, 500, -1.2, 1), (1300, 1050, 430, -1.8, 1),      # shade: between them and behind the tower
         (700, 3300, 1000, 1.8, .8), (2900, 200, 900, 1.2, 1), (1700, -1300, 700, 1.0, 1), (4700, -4700, 1500, 1.0, 1)]          # sun again: the islands in the bay, the far quarters, the mountain behind the tower
THEN = [(150, -250, 520, 3.4, 1), (330, -60, 450, 3.0, 1), (940, -200, 550, 1.4, 1), (-420, 500, 330, -2.0, 1), (500, 650, 330, -1.6, 1), (-100, 1000, 420, .8, 1), (900, 1500, 600, -1.0, 1), (-900, 1500, 700, -.8, 1), (200, 2300, 700, 1.2, 1)]
st = lambda x, a, b: (lambda q: q * q * (3 - 2 * q))(np.clip((x - a) / (b - a), 0, 1))
gx, gy = np.meshgrid(X0 + ((np.arange(N) + .5) / N - .5) * SIZE, Y0 + ((np.arange(N) + .5) / N - .5) * SIZE)
def noise(seed, cell=1300.0, octaves=5, gain=.55):
    rg = np.random.default_rng(seed); r = np.zeros((N, N), np.float32); a, t = 1.0, 0.0
    for _ in range(octaves):
        n = int(SIZE / cell) + 7; g = ndi.gaussian_filter(rg.normal(0, 1, (n, n)).astype(np.float32), .7); q = (np.arange(N) + .5) / N * (SIZE / cell) + 3; r += a * ndi.map_coordinates(g / g.std(), np.meshgrid(q, q, indexing='ij'), order=3); t += a * a; a *= gain; cell /= 2.1
    return r / np.sqrt(t)
def shade(seed, places, lo=-.18, hi=.30):
    return st(noise(seed) + .3 * st(np.hypot(gx, gy), 3000, 5000) + sum(s * np.exp(-(((gx - x) / r)**2 + ((gy - y) / (r * e))**2)**1.5) for x, y, r, s, e in places), lo, hi).astype(np.float32)
if __name__ == '__main__':
    a, b = shade(3, FIRST), shade(3, THEN); out = sys.argv[1] if len(sys.argv) > 1 else OUT
    if os.path.exists(out) and len(sys.argv) < 2: sys.exit(f'{out} is there already')
    cv2.imwrite(out, (np.stack([np.ones_like(a), b, a], -1)[::-1] * 255 + .5).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 9]); print(out, 'sun on', round(float(a.mean()), 2), round(float(b.mean()), 2))
