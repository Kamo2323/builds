import numpy as np, sys, subprocess
from PIL import Image, ImageDraw

data = subprocess.check_output(
    [
        "ffmpeg",
        "-v",
        "error",
        "-i",
        sys.argv[1],
        "-vf",
        "scale=224:126:flags=area",
        "-pix_fmt",
        "rgb24",
        "-f",
        "rawvideo",
        "-",
    ]
)
x = np.frombuffer(data, dtype=np.uint8).reshape(-1, 126, 224, 3)
diff = np.abs(np.diff(x.astype(np.int16), axis=0)).mean(axis=(1, 2, 3))
luma = x.mean(axis=(1, 2, 3))
print(
    len(x), "black", luma.min(), luma.argmin(), "duplicates", np.nonzero(diff < 0.12)[0]
)
for i in range(0, len(x), 150):
    w = diff[i : i + 150]
    print(
        i / 30,
        round(w.mean(), 1),
        round(w.max(), 1),
        round((i + w.argmax()) / 30, 3),
        round(luma[i : i + 150].min(), 1),
        round(luma[i : i + 150].max(), 1),
    )
im = Image.new("RGB", (224 * 6, 126 * 15))
for i, j in enumerate(range(0, len(x), 20)):
    q = Image.fromarray(x[j])
    ImageDraw.Draw(q).text(
        (2, 2), str(round(j / 30, 1)), "white", stroke_width=1, stroke_fill="black"
    )
    im.paste(q, ((i % 6) * 224, i // 6 * 126))
im.save("grid.jpg", quality=92)
