"""Download the Poly Haven files and the fonts the film uses, listed in polyhaven.json, into the assets folder beside v2.
Every file is checked against the MD5 of the copy the PC renders with, so both machines read the same textures."""
from __future__ import annotations

import concurrent.futures as cf
import hashlib
import json
import sys
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ASSETS = HERE.parents[1] / "assets"
AGENT = {"User-Agent": "fall-render/1.0"}


def md5(path):
    h = hashlib.md5()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def fetch(item):
    dst = ASSETS / item["path"]
    if dst.exists() and md5(dst) == item["md5"]:
        return "have"
    dst.parent.mkdir(parents=True, exist_ok=True)
    part = dst.with_name(dst.name + ".part")
    req = urllib.request.Request(item["url"], headers=AGENT)
    with urllib.request.urlopen(req, timeout=600) as r, open(part, "wb") as f:
        for block in iter(lambda: r.read(1 << 20), b""):
            f.write(block)
    if md5(part) != item["md5"]:
        raise RuntimeError(f"wrong checksum for {item['path']}: Poly Haven's file differs from the one on the PC")
    part.replace(dst)
    return "got"


def main():
    files = json.loads((HERE / "polyhaven.json").read_text())["files"]
    failed = []
    with cf.ThreadPoolExecutor(8) as ex:
        jobs = {ex.submit(fetch, item): item for item in files}
        done = {"have": 0, "got": 0}
        for job in cf.as_completed(jobs):
            try:
                done[job.result()] += 1
            except Exception as e:
                failed.append(f"{jobs[job]['path']}: {e}")
    print(f"Assets: {done['got']} downloaded, {done['have']} already there, {len(failed)} failed")
    if failed:
        print("\n".join(failed))
        sys.exit(1)


if __name__ == "__main__":
    main()
