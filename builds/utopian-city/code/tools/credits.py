"""Write CREDITS.md from the two download lists. Only files the film uses are listed: python tools/credits.py"""
import json, re, collections
from pathlib import Path
v = json.loads(Path('assets/sources.json').read_text(encoding='utf8')); a = json.loads(Path('assets/audio/sources.json').read_text(encoding='utf8')); used = Path('assets/audio/used.json'); u = set(json.loads(used.read_text(encoding='utf8'))) if used.exists() else None
src = ''.join(p.read_text(encoding='utf8') for p in Path('src').glob('*.py')); out = ['# Credits', '', 'Everything below was downloaded. All other models, materials, animation, camera work and music were written as code for this film by Claude (Opus 5.6).', '']
G = collections.defaultdict(list)
for s in v: G[(s['page'], s['licence'])].append(s)
ph = [(p, l, q) for (p, l), q in G.items() if 'polyhaven' in p]; rb = [(p, l, q) for (p, l), q in G.items() if 'polyhaven' not in p]; name = lambda p: p.rstrip('/').rsplit('/', 1)[-1]
yes = [x for x in ph if name(x[0]) in src or re.sub(r'_4k.*|_puresky', '', name(x[0])) in src]; no = [x for x in ph if x not in yes]
out += ['## Models, textures and sky: Poly Haven, CC0', '', '| Asset | Page |', '| --- | --- |'] + [f'| {name(p)} | {p} |' for p, l, q in sorted(yes)] + ['']
if no: out += ['Downloaded but not used in the film: ' + ', '.join(name(p) for p, l, q in sorted(no)) + '.', '']
if 'DEM = ' in src: out += ['## Mountains: real terrain, public domain', '', 'Elevation of Kauai and West Maui by the U.S. Geological Survey (3D Elevation Program), public domain. Downloaded with `tools/getdem.py` from the open Terrain Tiles data set, https://registry.opendata.aws/terrain-tiles/. Turned, scaled and reshaped for the film.', '']
out += ['## People: Microsoft Rocketbox, MIT licence', '']
for p, l, q in rb: out += [f'{p} ({l})', '', 'Copyright (c) Microsoft Corporation. 3D people and motion capture clips. Clothes were recoloured, and some skirts, robes and hair were added in code.', '', '- Characters: ' + ', '.join(sorted({s["file"].split('/')[1] for s in q if s['file'].startswith('people/')})), '- Motion clips: ' + ', '.join(sorted({Path(s['file']).stem for s in q if s['file'].startswith('anim/')})), '']
S = [s for s in a if u is None or s['file'] in u]; G = collections.defaultdict(list)
for s in S: G[s['licence']].append(s)
out += ['## Sound', '', f'{len(S)} recorded sounds and instrument samples.' + ('' if u is not None else ' This list still includes every downloaded sample.'), '']
for l, q in sorted(G.items()):
    out += [f'### {l}', '']
    if any(s.get('author') for s in q) and len(q) < 200: out += ['| Sound | Author | Link |', '| --- | --- | --- |'] + [f"| {s.get('title', Path(s['file']).stem).strip()} | {s.get('author', '')} | {s['url']} |" for s in q] + ['']
    else: out += [f'- {k}: {n} files' for k, n in collections.Counter((s.get('page') or s['url']) for s in q).items()] + ['']
Path('CREDITS.md').write_text('\n'.join(out), encoding='utf8'); print(len(yes), 'used models,', len(no), 'unused,', len(S), 'sounds')
