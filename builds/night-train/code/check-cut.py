"""Looks for jumps, frozen frames and black frames in a cut. usage: python check-cut.py film.mp4 [sheet folder]
A jump is a frame whose change from the last one is far above the frames around it. Doorway times are printed with their own numbers."""
import subprocess, sys, os
import numpy as np
f = sys.argv[1]; W, H = 160, 90
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-vf', f'scale={W}:{H}:flags=area', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
v = np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3).astype(np.float32); n = len(v); print('frames', n)
d = np.abs(np.diff(v, axis=0)).mean((1, 2, 3)); lum = v.mean((1, 2, 3)); dl = np.abs(np.diff(lum))
def local(i, a, r=6): k = [j for j in range(max(0, i - r), min(len(a), i + r + 1)) if j != i]; return np.median(a[k])
print('jumps (time, change, change nearby):'); hits = [(d[i] / (local(i, d) + .4), i) for i in range(len(d))]
for s, i in sorted(hits, reverse=True)[:14]: print(f'  {(i + 1) / 30:6.3f}s  x{s:4.1f}  {d[i]:5.2f} vs {local(i, d):5.2f}')
print('brightness steps:'); hb = [(dl[i] / (local(i, dl) + .25), i) for i in range(len(dl))]
for s, i in sorted(hb, reverse=True)[:8]: print(f'  {(i + 1) / 30:6.3f}s  x{s:4.1f}  {lum[i]:5.1f} -> {lum[i + 1]:5.1f}')
for t in (6.956, 14.96, 22.46, 29.96, 37.46, 44.96):
    i = int(np.ceil(t * 30 - 1e-6)) - 1
    if i + 1 < len(d): print(f'  doorway {t}: change {d[i]:.2f}, before {d[i - 1]:.2f}, after {d[i + 1]:.2f}')
fr = [round((i + 1) / 30, 2) for i in range(len(d)) if d[i] < .02 and i < 56.9 * 30]; print('frozen:', fr or 'none'); bk = [round(i / 30, 2) for i in range(n) if lum[i] < 2.5]; print('black from', bk[0] if bk else None, 'count', len(bk)); print('clipped white, worst frame: %.1f%%' % (100 * (v.min(3) > 250).mean((1, 2)).max()))
if len(sys.argv) > 2:
    o = sys.argv[2]; os.makedirs(o, exist_ok=True)
    for k in range(6): subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(k * 10), '-t', '10', '-i', f, '-vf', 'fps=2,scale=480:-2,tile=5x4:padding=4', '-frames:v', '1', '-update', '1', f'{o}/s{k}.png'])
