"""Real water surface: calculated wave spectra turned into looping slope maps, so the reflections break up the way they do on real water.
python src/waves.py [first last] -> assets/water_v2/{a,b}_NNN.exr   (R,G = slope, B = height). Tile a is 37 m wide: gentle swell and wind waves of .5 to 7 m. Tile b is 6.1 m wide: ripples of 5 to 80 cm. 240 pictures, then it repeats after 8 s.
The crests are pushed together as in life (sharp crests, wide flat troughs). Few, clear wavelengths: a wide spectrum looks like noise."""
import sys, numpy as np; from pathlib import Path; import cv2, OpenEXR
R = Path(__file__).resolve().parent.parent; R = Path((R / 'work/.main').read_text().strip()) if (R / 'work/.main').exists() else R; OUT = R / 'assets' / ('water_v2' if (R / 'src/mats.py').exists() else 'water')      # a render machine gets only this script and caustic.py from src/pack.py and looks for its pictures in assets/water
N = 1024; T = 8.0; NF = 240; G = 9.81; f4 = np.float32
def spectrum(L, parts, seed, depth=3.0):
    """parts: (peak wavelength, how fast it falls off beyond, slope, direction in degrees, spread, wavelengths longer than this are cut)"""
    r = np.random.default_rng(seed); k = np.fft.fftfreq(N, L / N) * 2 * np.pi; kx, ky = np.meshgrid(k, k); K = np.hypot(kx, ky); K[0, 0] = 1e-6; w = np.sqrt((G * K + 7.4e-5 * K**3) * np.tanh(K * depth)); w = np.round(w * T / (2 * np.pi)) * 2 * np.pi / T        # whole turns per loop
    H = np.zeros((N, N), complex)
    for lam, fall, slope, deg, spread, cut in parts:
        kp = 2 * np.pi / lam; c = (kx * np.cos(np.radians(deg)) + ky * np.sin(np.radians(deg))) / K; S = np.exp(-1.25 * (kp / K)**4) * (kp / K)**fall / K**2 * (.10 + .90 * np.clip(c, 0, 1)**spread) * np.exp(-(K * L / N * .42)**4) * (K > 2 * np.pi / cut); S[0, 0] = 0
        h = (r.normal(size=(N, N)) + 1j * r.normal(size=(N, N))) * np.sqrt(S); H += h * slope * N * N / np.sqrt((np.abs(h)**2 * K**2).sum() / 2) * np.sqrt(2)      # slope: root mean square of the steepness
    return kx, ky, K, H, w
def field(S, t, px, sharp):
    """Slopes and height at time t. sharp: how far the water moves sideways toward the crests, 1 is the natural amount."""
    kx, ky, K, H, w = S; h = H * np.exp(-1j * w * t); q = np.fft.ifft2(np.stack([h, 1j * kx / K * h, 1j * ky / K * h])).real * 1.0; z, dx, dy = q; g = np.arange(N); X, Y = np.meshgrid(g, g); sx = sy = 0
    m = lambda a, u, v: cv2.remap(np.pad(a.astype(f4), 2, mode='wrap'), (u % N + 2).astype(f4), (v % N + 2).astype(f4), cv2.INTER_CUBIC)
    u, v = X, Y
    for _ in range(3): u, v = X - sharp * m(dx, u, v) / px, Y - sharp * m(dy, u, v) / px
    z = m(z, u, v); gx = (np.roll(z, -1, 1) - np.roll(z, 1, 1)) / (2 * px); gy = (np.roll(z, -1, 0) - np.roll(z, 1, 0)) / (2 * px); return gx, gy, z
def write(p, a): OpenEXR.File({'compression': OpenEXR.ZIP_COMPRESSION, 'type': OpenEXR.scanlineimage}, {'RGB': np.ascontiguousarray(a.astype(np.float16))}).write(str(p))
def coarse(a, bits=7):
    """Drop digits nobody can see, so that a file has a third of the size."""
    m, e = np.frexp(a); return np.ldexp(np.round(m * 2**bits) / 2**bits, e)
TILES = dict(a=(37.0, spectrum(37.0, ((1.5, 4.8, .080, 18, 5.0, 9), (4.4, 6.0, .040, -14, 9.0, 12), (.62, 4.6, .030, 62, 2.0, 2)), 3), 1.0), b=(6.1, spectrum(6.1, ((.34, 5.0, .072, 0, 3.0, 1.2), (.17, 5.0, .040, 58, 2.0, .6), (.07, 4.4, .020, -30, 1.0, .3)), 8), .9))
if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True); i0, i1 = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (0, NF - 1)
    for i in range(i0, i1 + 1):
        for n, (L, S, sharp) in TILES.items():
            x, y, h = field(S, i / NF * T, L / N, sharp); q = coarse(np.stack([x, y, h], -1)); write(OUT / f'{n}_{i:03d}.exr', q)
            if i == i0: print(n, 'slope', x.std().round(3), y.std().round(3), 'steepest', np.hypot(x, y).max().round(2), 'height', h.std().round(4), h.min().round(3), h.max().round(3), flush=True)
