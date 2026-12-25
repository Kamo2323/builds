"""Unpack finished Colab chunks from Downloads into the graded frame folder.

  python -I scripts/ingest.py
Only entries named like f00421.png are taken, and only into renders/final/graded.
"""
import glob
import os
import re
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GRADED = os.path.join(ROOT, "renders", "final", "graded")
PATTERN = os.path.join(os.path.expanduser("~"), "Downloads", "colab_S*.zip")


def ingest():
    """Return the number of frames newly unpacked. A half-downloaded zip is left for next time."""
    os.makedirs(GRADED, exist_ok=True)
    added = 0
    for path in glob.glob(PATTERN):
        try:
            with zipfile.ZipFile(path) as z:
                for name in z.namelist():
                    target = os.path.join(GRADED, name)
                    if not re.fullmatch(r"f\d{5}\.png", name) or os.path.exists(target):
                        continue
                    data = z.read(name)
                    with open(target + ".part", "wb") as fh:
                        fh.write(data)
                    os.replace(target + ".part", target)
                    added += 1
        except (zipfile.BadZipFile, OSError):
            continue
    return added


def delivered(frame):
    return os.path.exists(os.path.join(GRADED, f"f{frame:05d}.png"))


if __name__ == "__main__":
    print("unpacked", ingest(), "frames")
