"""Download Poly Haven models (CC0) with their textures: python tools/getph.py 2k name name ... Adds every file to assets/sources.json."""
import sys, json, hashlib, urllib.request as U, concurrent.futures as cf
from pathlib import Path
res, *names = sys.argv[1:]; A = Path('assets'); H = {'User-Agent': 'asset-downloader/1.0'}; J = json.loads((A / 'sources.json').read_text())
def get(u): return U.urlopen(U.Request(u, headers=H), timeout=120).read()
def one(a):
    n, rel, q = a; p = A / 'ph' / n / rel; p.parent.mkdir(parents=True, exist_ok=True)
    if not p.exists(): b = get(q['url']); assert hashlib.md5(b).hexdigest() == q['md5'], rel; p.write_bytes(b)
    return dict(file=p.relative_to(A).as_posix(), url=q['url'], licence='CC0', page=f'https://polyhaven.com/a/{n}', bytes=p.stat().st_size, md5=q['md5'])
T = []
for n in names: f = json.loads(get(f'https://api.polyhaven.com/files/{n}'))['blend'][res]['blend']; T += [(n, f'{n}.blend', f)] + [(n, k, v) for k, v in f['include'].items()]
with cf.ThreadPoolExecutor(6) as ex: R = list(ex.map(one, T))
have = {j['file'] for j in J}; J += [r for r in R if r['file'] not in have]; (A / 'sources.json').write_text(json.dumps(J, indent=0)); print(len(R), 'files', round(sum(r['bytes'] for r in R) / 1e6), 'MB')
