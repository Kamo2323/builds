"""Deletes finished frames here and on all machines, so tools/render.py makes them again. The old ones go to OUT/old.   python tools/redo.py OUT 400-600,712"""
import sys, shutil
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); import farm
out, F = sys.argv[1], sorted({f for q in sys.argv[2].split(',') for f in range(int(q.split('-')[0]), int(q.split('-')[-1]) + 1)}); D = farm.ROOT / out; (D / 'old').mkdir(parents=True, exist_ok=True)
farm.each(lambda i, n, a: farm.ssh(a, f"cd /job/{out} 2>/dev/null && rm -f {' '.join(f'{f:04d}.exr' for f in F)}; true", 60))
n = 0
for f in F:
    p = D / f'{f:04d}.exr'
    if p.exists(): shutil.move(p, D / 'old' / p.name); n += 1
print('moved', n, 'of', len(F))
