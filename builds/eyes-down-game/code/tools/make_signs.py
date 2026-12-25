"""LED dot-matrix screens and printed wayfinding decals (system Python with Pillow)."""
import os
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent.parent / "source_assets" / "textures"
OUT.mkdir(parents=True, exist_ok=True)
FONT = os.environ.get("SIGN_FONT", "bahnschrift.ttf")

RED = (255, 44, 20)
PITCH = 8          # output pixels per LED


def font(size):
    f = ImageFont.truetype(FONT, size)
    try:
        f.set_variation_by_name("Bold Condensed")
    except Exception:
        pass
    return f


def led(name, lines, w=128, h=48, colour=RED):
    """Draw text on a w*h grid, then blow each cell up into one round LED."""
    small = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(small)
    size = h
    while size > 6:
        f = font(size)
        boxes = [d.textbbox((0, 0), s, font=f) for s in lines]
        tw = max(b[2] - b[0] for b in boxes)
        th = sum(b[3] - b[1] for b in boxes) + 3 * (len(lines) - 1)
        if tw <= w - 6 and th <= h - 4:
            break
        size -= 1
    y = (h - th) // 2
    for s, b in zip(lines, boxes):
        d.text(((w - (b[2] - b[0])) // 2 - b[0], y - b[1]), s, font=f, fill=255)
        y += b[3] - b[1] + 3
    big = Image.new("RGB", (w * PITCH, h * PITCH), (0, 0, 0))
    bd = ImageDraw.Draw(big)
    px = small.load()
    for j in range(h):
        for i in range(w):
            on = px[i, j] / 255.0
            col = tuple(int(c * (0.045 + 0.955 * on)) for c in colour)
            bd.ellipse((i * PITCH + 1, j * PITCH + 1, i * PITCH + PITCH - 2, j * PITCH + PITCH - 2), fill=col)
    big = big.resize((1024, 384 if h == 48 else 256), Image.LANCZOS)
    big.save(OUT / f"T_led_{name}_C.png")
    print("wrote", name)


def plate(name, lines, w=1024, h=256, bg=(16, 20, 22), fg=(196, 208, 204), stripe=(176, 38, 26)):
    im = Image.new("RGB", (w, h), bg)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, w, h // 14), fill=stripe)
    size = h // len(lines)
    while size > 10:
        f = font(size)
        if max(d.textlength(s, font=f) for s in lines) <= w * 0.9 and size * len(lines) * 1.05 <= h * 0.86:
            break
        size -= 2
    y = h // 2 - int(size * len(lines) * 1.05) // 2 + h // 28
    for s in lines:
        d.text(((w - d.textlength(s, font=f)) / 2, y), s, font=f, fill=fg)
        y += int(size * 1.05)
    im.save(OUT / f"T_plate_{name}_C.png")
    print("wrote plate", name)


if __name__ == "__main__":
    led("eyesdown", ["EYES DOWN"])
    led("still", ["STAY STILL"])
    led("looked", ["ONE LOOKED", "UP"])
    led("seeyou", ["WE SEE YOU"])
    led("you", ["YOU."])
    led("release", ["LOOK", "DOWN"])
    led("curfew", ["CURFEW", "IN EFFECT"])
    led("noshot", ["REMAIN", "CALM"])
    led("transit", ["LINE 4 HALTED"], colour=(255, 150, 30))
    led("platform", ["NO SERVICE"], colour=(255, 150, 30))
    plate("metro", ["TRANSIT  LINE 4", "PLATFORM  DOWN"])
    plate("station", ["QUAY STREET"], bg=(20, 34, 38))
    plate("roof", ["ROOF ACCESS", "AUTHORISED ONLY"])
    plate("alley", ["SERVICE ALLEY 9"])
    plate("shop", ["REPAIRS  -  OPTICS"], bg=(30, 16, 14))
    plate("warning", ["DO NOT LOOK UP"], bg=(150, 30, 20), fg=(240, 232, 220), stripe=(20, 20, 20))
