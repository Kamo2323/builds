"""Capture the final cut: picture frames + typography overlay -> out/forno_final_x.mp4.

  python scripts/fable_render.py            full render
  python scripts/fable_render.py stills 0 120 300   save single composited frames to qa/final_XXXX.jpg

Needs assets/interp/final/ (python scripts/fable_build.py all) and network access for Google Fonts.
"""
import json
import os
import pathlib
import subprocess
import sys

import cv2
import numpy as np
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
FINAL = ROOT / "assets" / "interp" / "final"
PAGE = ROOT / "final" / "index.html"
OUT = ROOT / "out" / os.environ.get("FORNO_OUT", "forno_final_x.mp4")

# Screen zones whose text flips to cream when the picture behind them is dark (x0, y0, x1, y1).
ZONES = {"navL": (40, 20, 640, 90), "navR": (1740, 20, 1880, 90), "num": (40, 900, 330, 1060), "navC": (820, 24, 1100, 80)}


def write_timeline():
    tl = json.loads((FINAL / "timeline.json").read_text())
    flags = {z: [] for z in ZONES}
    for n in range(tl["count"]):
        g = cv2.cvtColor(cv2.imread(str(FINAL / f"f_{n:04d}.jpg"), cv2.IMREAD_REDUCED_COLOR_2), cv2.COLOR_BGR2GRAY)
        for z, (x0, y0, x1, y1) in ZONES.items():
            flags[z].append("1" if float(np.mean(g[y0 // 2:y1 // 2, x0 // 2:x1 // 2])) < 118 else "0")
    tl["ui"] = {z: "".join(v) for z, v in flags.items()}
    (ROOT / "final" / "timeline.js").write_text("window.TL = " + json.dumps(tl) + ";\n")
    return tl


def main():
    tl = write_timeline()
    stills = [int(a) for a in sys.argv[2:]] if len(sys.argv) > 1 and sys.argv[1] == "stills" else None
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1920, "height": 1080}, device_scale_factor=1)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        page.goto(PAGE.as_uri(), wait_until="networkidle")
        page.evaluate("window.ready")
        fonts = page.evaluate("[document.fonts.check('900 100px \"Bodoni Moda\"'), document.fonts.check('500 15px \"DM Mono\"'), document.fonts.check('400 20px \"DM Sans\"')]")
        print("fonts loaded", fonts)
        if not all(fonts):
            raise SystemExit("fonts did not load")
        if stills is not None:
            (ROOT / "qa").mkdir(exist_ok=True)
            for n in stills:
                page.evaluate("n => window.renderFrame(n)", n)
                page.screenshot(path=str(ROOT / "qa" / f"final_{n:04d}.jpg"), type="jpeg", quality=92)
            print("stills", stills, "errors", errors)
            browser.close()
            return
        OUT.parent.mkdir(exist_ok=True)
        ff = subprocess.Popen(
            ["ffmpeg", "-v", "error", "-y", "-f", "image2pipe", "-framerate", "60", "-c:v", "png", "-i", "-",
             "-c:v", "libx264", "-preset", "slow", "-crf", "15", "-maxrate", "24M", "-bufsize", "48M",
             "-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-color_range", "tv",
             "-vf", "scale=in_range=full:out_range=tv:out_color_matrix=bt709", "-movflags", "+faststart", "-an", str(OUT)],
            stdin=subprocess.PIPE)
        for n in range(tl["count"]):
            page.evaluate("n => window.renderFrame(n)", n)
            ff.stdin.write(page.screenshot(type="png"))
            if n % 100 == 0:
                print("captured", n, "/", tl["count"], flush=True)
        ff.stdin.close()
        ff.wait()
        browser.close()
        print("page errors:", len(errors), errors[:5])
        print("wrote", OUT, os.path.getsize(OUT), "bytes")


if __name__ == "__main__":
    main()
