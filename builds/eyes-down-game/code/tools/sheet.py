"""Combine a folder of screenshots into one labelled sheet: python tools/sheet.py <folder> [name ...]."""
import os
import sys

from PIL import Image, ImageDraw

folder = sys.argv[1]
names = sys.argv[2:] or sorted(f[:-4] for f in os.listdir(folder) if f.endswith(".png"))
W, H, COLS = 640, 360, 3
sheet = Image.new("RGB", (W * COLS, H * ((len(names) + COLS - 1) // COLS)), "black")
for i, name in enumerate(names):
    image = Image.open(f"{folder}/{name}.png").convert("RGB").resize((W, H), Image.LANCZOS)
    ImageDraw.Draw(image).text((8, 6), name, fill=(0, 255, 255))
    sheet.paste(image, ((i % COLS) * W, (i // COLS) * H))
sheet.save(f"{folder}/sheet.jpg", quality=90)
print(f"{len(names)} images -> {folder}/sheet.jpg")
