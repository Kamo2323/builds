"""Note which downloaded sounds the soundtrack uses -> assets/audio/used.json. Clips are named in score.py; instruments are banks named in music.py."""
import json, re
from pathlib import Path
A = Path('assets/audio'); code = ''.join(p.read_text(encoding='utf8') for p in Path('src/audio').glob('*.py') if p.stem not in ('fetch', 'prep')); known = {s['file'] for s in json.loads((A / 'sources.json').read_text(encoding='utf8'))}
u = {f for f in known if f.startswith('sfx/') and (f in code or Path(f).stem in code)}; banks = [p for p in (A / 'cache').glob('*.json') if re.search(rf"['\"]{p.stem}['\"]", code)]
for p in banks: u |= {r['file'] for r in json.loads(p.read_text())}
print('instruments', sorted(p.stem for p in banks)); print('sound clips', sum(f.startswith('sfx/') for f in u), 'of', sum(f.startswith('sfx/') for f in known), 'total used', len(u), 'of', len(known), 'not in the source list:', sorted(u - known)[:5]); (A / 'used.json').write_text(json.dumps(sorted(u), indent=0))
