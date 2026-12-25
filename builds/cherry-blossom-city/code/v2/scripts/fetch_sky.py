"""Day skies from Poly Haven (CC0). Skips files already on disk."""
import json, urllib.request
from pathlib import Path
HDRI = Path(__file__).resolve().parents[2] / "assets" / "ph" / "hdri"
UA = {"User-Agent": "scene-builder/1.0"}
for name in ("kloofendal_48d_partly_cloudy_puresky", "kloofendal_43d_clear_puresky"):
    dst = HDRI / f"{name}_8k.hdr"
    if dst.exists():
        print("have", dst.name)
        continue
    with urllib.request.urlopen(urllib.request.Request(f"https://api.polyhaven.com/files/{name}", headers=UA), timeout=60) as r:
        url = json.load(r)["hdri"]["8k"]["hdr"]["url"]
    tmp = dst.with_suffix(".part")
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=600) as r, open(tmp, "wb") as f:
        while chunk := r.read(1 << 20):
            f.write(chunk)
    tmp.replace(dst)
    print("got", dst.name, dst.stat().st_size >> 20, "MB")
