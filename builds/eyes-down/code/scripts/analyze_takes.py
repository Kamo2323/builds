"""Loudness-over-time plot for every score take, with the film's beats marked."""
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
SR = 22050
rows = []
for path in sorted((ROOT / "takes").glob("take*.mp3")):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True).stdout
    x = np.frombuffer(raw, np.float32)
    hop = SR // 20
    rms = np.array([np.sqrt(np.mean(x[i:i + hop] ** 2) + 1e-12) for i in range(0, len(x) - hop, hop)])
    db = 20 * np.log10(rms + 1e-9)
    rows.append((path.stem, db))

W, H, secs = 1500, 120, 72
img = Image.new("RGB", (W, H * len(rows)), (18, 18, 20))
d = ImageDraw.Draw(img)
for r, (name, db) in enumerate(rows):
    y0 = r * H
    for beat, color in ((8.5, (90, 90, 220)), (11.4, (220, 70, 60)), (14.5, (220, 170, 60)), (15.0, (120, 120, 120))):
        x = int(beat / secs * W)
        d.line([(x, y0), (x, y0 + H)], fill=color, width=1)
    for s in range(0, secs, 5):
        d.text((int(s / secs * W) + 2, y0 + H - 12), str(s), fill=(110, 110, 110))
    pts = [(int(i * 0.05 / secs * W), y0 + H - 6 - int(np.clip((v + 48) / 48, 0, 1) * (H - 24))) for i, v in enumerate(db)]
    d.line(pts, fill=(130, 220, 190), width=1)
    d.text((W - 250, y0 + 4), name, fill=(240, 240, 240))
    d.line([(0, y0), (W, y0)], fill=(60, 60, 60))
img.save(ROOT / "takes" / "envelopes.png")
print("\n".join(n for n, _ in rows))
