# python mix.py <dir> <number of shots> <start of each shot ...> <length> : film_a0.wav ... one after another with a short fade at the cuts, plus the music film_m.wav, to film.wav. A long video fades its last second
import sys, struct, numpy as np
d, n = sys.argv[1], int(sys.argv[2]); at = [float(x) for x in sys.argv[3:3 + n]] + [float(sys.argv[3 + n])]; R = 48000
def rd(f): b = open(f'{d}/{f}.wav', 'rb').read(); return np.frombuffer(b[44:], '<f4').reshape(-1, 2).astype(float)
N = round(at[-1] * R); out = np.zeros((N, 2)); F = round(.045 * R)
for i in range(n):
    x = rd(f'film_a{i}').copy(); a = round(at[i] * R); L = round((at[i + 1] - at[i]) * R) + (F if i < n - 1 else 0); x = x[:L]; k = np.sin(np.linspace(0, np.pi / 2, F))[:, None]
    if i: x[:F] *= k
    if i < n - 1 and len(x) == L: x[-F:] *= k[::-1]
    m = min(len(x), N - a); out[a:a + m] += x[:m]
m = rd('film_m')[:N]; out[:len(m)] += m; E = 1.1 if at[-1] > 45 else .12; out[-round(E * R):] *= np.linspace(1, 0, round(E * R))[:, None]; q = out.astype('<f4').tobytes()
open(f'{d}/film.wav', 'wb').write(b'RIFF' + struct.pack('<I', 36 + len(q)) + b'WAVEfmt ' + struct.pack('<IHHIIHH', 16, 3, 2, R, R * 8, 8, 32) + b'data' + struct.pack('<I', len(q)) + q); print('mixed', round(N / R, 2), 's, peak', round(float(np.abs(out).max()), 3), 'rms', round(float(np.sqrt((out ** 2).mean())), 3))
for i in range(0, N, R * 2): print(f'{i / R:.0f}s', round(20 * np.log10(np.sqrt((out[i:i + R * 2] ** 2).mean()) + 1e-6), 1), end='  ')
print()
