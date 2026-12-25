"""LED dot-matrix sign textures (drawn here, not generated), for the screens that react to the story."""
import os
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

TEX = Path(__file__).resolve().parent.parent / "textures"
FONT = os.environ.get("SIGN_FONT", "bahnschrift.ttf")  # Bahnschrift comes with Windows and is not included
W_DOTS, H_DOTS, PITCH = 128, 48, 8


def led(lines, color, name):
    mask = Image.new("L", (W_DOTS, H_DOTS), 0)
    d = ImageDraw.Draw(mask)
    size = 40 if len(lines) == 1 else 23
    while True:
        font = ImageFont.truetype(FONT, size)
        try:
            font.set_variation_by_name("Bold Condensed")
        except Exception:
            pass
        widest = max(d.textlength(t, font=font) for t in lines)
        if widest <= W_DOTS - 8:
            break
        size -= 1
    total = len(lines) * (size * 0.98)
    y = (H_DOTS - total) / 2
    for text in lines:
        w = d.textlength(text, font=font)
        d.text(((W_DOTS - w) / 2, y - size * 0.08), text, fill=255, font=font)
        y += size * 0.98
    on = np.asarray(mask, dtype=np.float32) / 255.0
    on = np.clip((on - 0.25) / 0.45, 0, 1)
    yy, xx = np.mgrid[0:H_DOTS * PITCH, 0:W_DOTS * PITCH]
    cx = (xx % PITCH) - PITCH / 2 + 0.5
    cy = (yy % PITCH) - PITCH / 2 + 0.5
    dot = np.clip(1.25 - np.hypot(cx, cy) / (PITCH * 0.36), 0, 1)
    lit = on[yy // PITCH, xx // PITCH]
    rgb = np.array(color, dtype=np.float32)
    img = dot[..., None] * (lit[..., None] * rgb + (1 - lit[..., None]) * rgb * 0.045)
    Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).save(TEX / name)


if __name__ == "__main__":
    led(["EYES DOWN"], (1.0, 0.16, 0.08), "led_eyesdown.png")
    led(["ONE LOOKED", "UP"], (1.0, 0.07, 0.03), "led_looked.png")
    led(["STAY STILL"], (1.0, 0.16, 0.08), "led_still.png")
    print("signs written")
