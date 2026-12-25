"""Spectrogram and loudness of a mix with the picture's beats drawn over it."""
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config as C
import walk

SR = 48000
path = Path(sys.argv[1])
out = Path(sys.argv[2])
x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                                 capture_output=True).stdout, np.float32)
W, HS, HL = 1500, 420, 150
n = 4096
hop = max(1, (len(x) - n) // W)
spec = []
for i in range(W):
    seg = x[i * hop: i * hop + n]
    seg = np.pad(seg, (0, n - len(seg))) * np.hanning(n)
    spec.append(np.abs(np.fft.rfft(seg)))
spec = 20 * np.log10(np.array(spec).T + 1e-6)
freqs = np.fft.rfftfreq(n, 1 / SR)
rows = np.geomspace(30, 16000, HS)[::-1]
img = np.array([np.interp(rows, freqs, spec[:, i]) for i in range(W)]).T
img = np.clip((img + 20) / 70, 0, 1)
rgb = np.stack([np.clip(img * 1.8, 0, 1), np.clip(img * 1.6 - 0.45, 0, 1), np.clip(np.sin(img * 3.1) * 0.8, 0, 1)], 2)
sheet = Image.new("RGB", (W, HS + HL), (14, 14, 16))
sheet.paste(Image.fromarray((rgb * 255).astype(np.uint8)), (0, 0))
d = ImageDraw.Draw(sheet)
step = SR // 40
db = [10 * np.log10(np.mean(x[i:i + step] ** 2) + 1e-10) for i in range(0, len(x) - step, step)]
d.line([(int(i * step / len(x) * W), HS + HL - 8 - int(np.clip((v + 50) / 50, 0, 1) * (HL - 16))) for i, v in enumerate(db)],
       fill=(120, 230, 190), width=2)
beats = [("ship", C.SHIP_OVERHEAD), ("canopy", C.DUMP_START), ("blackout", C.BLACKOUT), ("lids shut", C.LIDS_SHUT),
         ("lids open", C.LIDS_OPEN), ("freeze", C.FREEZE_START), ("slam", C.SLAM), ("heads", C.HEADS_TURN), ("release", C.RELEASE)]
for k, (name, t) in enumerate(beats):
    px = int(t / C.DURATION * W)
    d.line([(px, 0), (px, HS + HL)], fill=(255, 255, 255), width=1)
    d.text((px + 3, 6 + 13 * (k % 3)), name, fill=(255, 255, 255))
for t, *_ in walk.footfalls():
    if t >= 0:
        px = int(t / C.DURATION * W)
        d.line([(px, HS - 14), (px, HS)], fill=(120, 255, 255), width=2)
for s in range(16):
    d.text((int(s / 15 * W) + 2, HS + HL - 12), str(s), fill=(160, 160, 160))
sheet.save(out)
