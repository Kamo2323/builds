"""Download CC0 assets from Poly Haven and OFL fonts from google/fonts. Re-runnable: skips files already on disk."""
import json, sys, urllib.request, concurrent.futures as cf
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
PH = ROOT / "assets" / "ph"
UA = {"User-Agent": "scene-builder/1.0"}

HDRIS = {"kloppenheim_06_puresky": "8k", "wasteland_clouds_puresky": "8k", "qwantani_night_puresky": "4k"}
TEXTURES = ["sakura_bark", "japanese_stone_wall", "japanese_cedar_planks", "hinoki_planks", "lacquered_cherry_wood",
            "japanese_wooden_wall", "white_plaster_02", "snow_02", "rock_face_03", "mossy_rock", "cobblestone_floor_08",
            "gravel_floor_02", "japanese_zelkova_bark", "grey_roof_tiles_02", "moss_wood"]
MODELS = ["wooden_lantern_01", "tea_set_01", "fern_02", "moss_01", "rock_moss_set_01", "boulder_01",
          "antique_ceramic_vase_01", "grass_medium_01"]
FONTS = {
    "YujiSyuku-Regular.ttf": "ofl/yujisyuku/YujiSyuku-Regular.ttf",
    "ShipporiMincho-ExtraBold.ttf": "ofl/shipporimincho/ShipporiMincho-ExtraBold.ttf",
    "ShipporiMincho-Regular.ttf": "ofl/shipporimincho/ShipporiMincho-Regular.ttf",
    "DelaGothicOne-Regular.ttf": "ofl/delagothicone/DelaGothicOne-Regular.ttf",
    "ZenMaruGothic-Bold.ttf": "ofl/zenmarugothic/ZenMaruGothic-Bold.ttf",
    "OFL-YujiSyuku.txt": "ofl/yujisyuku/OFL.txt",
}

def get(url, dst):
    dst = Path(dst)
    if dst.exists() and dst.stat().st_size > 0:
        return f"have {dst.name}"
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_suffix(dst.suffix + ".part")
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=600) as r, open(tmp, "wb") as f:
        while True:
            b = r.read(1 << 20)
            if not b:
                break
            f.write(b)
    tmp.replace(dst)
    return f"got {dst.name} {dst.stat().st_size>>10}KB"

def api(asset):
    req = urllib.request.Request(f"https://api.polyhaven.com/files/{asset}", headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)

jobs = []
for h, res in HDRIS.items():
    d = api(h)["hdri"][res]["hdr"]["url"]
    jobs.append((d, PH / "hdri" / f"{h}_{res}.hdr"))
for t in TEXTURES:
    try:
        d = api(t)
    except Exception as e:
        print("missing", t, e); continue
    for key, short in (("Diffuse", "diff"), ("nor_gl", "nor"), ("Rough", "rough"), ("Displacement", "disp")):
        if key in d and "2k" in d[key]:
            fmt = "jpg" if "jpg" in d[key]["2k"] else "png"
            jobs.append((d[key]["2k"][fmt]["url"], PH / "tex" / t / f"{short}.{fmt}"))
for m in MODELS:
    try:
        d = api(m)["blend"]
    except Exception as e:
        print("missing model", m, e); continue
    res = "2k" if "2k" in d else sorted(d)[0]
    blend = d[res]["blend"]
    base = PH / "models" / m
    jobs.append((blend["url"], base / f"{m}.blend"))
    for rel, inc in blend.get("include", {}).items():
        jobs.append((inc["url"], base / rel))
for name, rel in FONTS.items():
    jobs.append((f"https://raw.githubusercontent.com/google/fonts/main/{rel}", ROOT / "assets" / "fonts" / name))

print("jobs", len(jobs))
with cf.ThreadPoolExecutor(8) as ex:
    futs = {ex.submit(get, u, p): p for u, p in jobs}
    for f in cf.as_completed(futs):
        try:
            f.result()
        except Exception as e:
            print("FAIL", futs[f], e)
import os
total = sum(p.stat().st_size for p in (ROOT / "assets").rglob("*") if p.is_file())
print("assets MB", total >> 20)
