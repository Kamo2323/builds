"""Download every sample the score uses and record it in assets/audio/sources.json. Safe to rerun: existing files are kept.
Run: python -I src/audio/fetch.py            (needs work only once; score.py reads the files from disk)"""
import io, json, re, sys, time, zipfile, hashlib, urllib.request, urllib.parse, urllib.error
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; A = ROOT / 'assets' / 'audio'; UA = {'User-Agent': 'sample-fetch/1.0 (python-urllib)'}
def get(u, h={}):
    for k in range(7):       # busy servers answer 429 or 5xx: wait longer each time
        try: return urllib.request.urlopen(urllib.request.Request(u, headers={**UA, **h}), timeout=120)
        except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError) as e:
            if k == 6 or getattr(e, 'code', 503) not in (429, 500, 502, 503, 504): raise
            time.sleep(4 * 2 ** k)
# ---- orchestra: two CC0 libraries by Versilian Studios. (library, folder, filename regex)
VSCO = [
 ('Strings/Violin Section/susVib', '.*'), ('Strings/Violin Section/Trem', '.*'), ('Strings/Violin Section/Spic', '.*'),
 ('Strings/Viola Section/susvib', '.*'), ('Strings/Viola Section/trem', '.*_v2_.*'), ('Strings/Viola Section/spic', '.*'),
 ('Strings/Cello Section/susvib', '.*'), ('Strings/Cello Section/trem', '.*_v2_.*'), ('Strings/Cello Section/spic', '.*'),
 ('Strings/Solo Contrabass/SusVib', '.*'), ('Strings/Solo Violin/Arco Vib', '.*_(f|p)$'), ('Strings/Harp', '.*'),
 ('Brass/F Horn/sus', '.*'), ('Brass/Trumpet/susvib', '.*'), ('Brass/Tenor Trombone/sus', '.*'), ('Brass/Tuba/sus', '.*'),
 ('Woodwinds/Flute/susvib', '.*'), ('Woodwinds/Oboe/Vib', '.*'), ('Woodwinds/Clarinet/susLong', '.*_v2_.*'),
 ('Percussion/Timpani', '.*'), ('Percussion/Timpani/Rolls', '.*_v[45]_.*'), ('Percussion/Glock', '.*'),
 ('VSCO 1 Percussion/drums/bass', 'bdrum_(f_1|ff_1|fff_1|fff_2|mp_1|mp_2)|bdrum3_fff_1'), ('VSCO 1 Percussion/varMetal/Gong', 'gong_hit_(fff|ff|f|mf|mp)'),
 ('VSCO 1 Percussion/varMetal/Cymbals/clash', 'crash_hit_fff.*|crash_hit_ff_loose'), ('VSCO 1 Percussion/varMetal/Cymbals/susp', 'susp_hit_softmall_roll.*|susp_FX_scrape_1'),
 ('Percussion', 'Anvil.*|BrakeDrum1.*|BellTree.*|cymbal-crash1_(ff|mf).*|susCymb1-(cresc|bow).*|LogDrum(Hi|Lo).*|Claves1_Hit_v2.*|bassdrum_rub.*|Triangle3-Hit_v1.*')]
VCSL = [
 ('Idiophones/Struck Idiophones/Tubular Bells 1', '.*'), ('Idiophones/Struck Idiophones/Tubular Bells 2', '.*_v4_.*'), ('Idiophones/Struck Idiophones/Hand Chimes', '.*'),
 ('Idiophones/Struck Idiophones/Mark Trees/Legacy', '.*'), ('Idiophones/Struck Idiophones/Glockenspiel', 'glock_soft.*'), ('Idiophones/Struck Idiophones/Vibraphone/Bowed', '.*'),
 ('Idiophones/Struck Idiophones/Brake Drum', '.*(Bowed|Susp).*'), ('Membranophones/Struck Membranophones/Bass Drum 2', 'bassdrum_(hit|cresc).*'),
 ('Aerophones/Edge-blown Aerophones/Pipe Organ/Loud', '.*'), ('Aerophones/Edge-blown Aerophones/Pipe Organ/Loud Pedal', '.*'),
 ('Aerophones/Edge-blown Aerophones/Pipe Organ/Quiet', '.*'),
 ('Chordophones/Zithers/Grand Piano, Steinway B/Sus', r'JHPiano_Sus_Close_([A-G]#?[1-6])_vl[23]_rr1')]
LIB = {'vsco': ('sgossner/VSCO-2-CE', VSCO, 'VSCO 2 Community Edition', 'Sam Gossner, Simon Dalzell (Versilian Studios)'), 'vcsl': ('sgossner/VCSL', VCSL, 'Versilian Community Sample Library', 'Versilian Studios and contributors')}
def jobs_orch():
    for k, (repo, want, title, who) in LIB.items():
        tree = json.load(get(f'https://api.github.com/repos/{repo}/git/trees/master?recursive=1'))['tree']
        for f in tree:
            p = f['path']
            if f['type'] != 'blob' or not p.lower().endswith('.wav'): continue
            d, n = p.rsplit('/', 1)
            if any(d == dd and re.fullmatch(rx, n[:-4]) for dd, rx in want):
                yield dict(file=f'{k}/{p}', url=f'https://raw.githubusercontent.com/{repo}/master/' + urllib.parse.quote(p), page=f'https://github.com/{repo}', title=title, author=who, licence='CC0-1.0', size=f['size'])
# ---- choir: single notes by 20 professional singers, read out of the zip with HTTP range requests
VZ = 'https://zenodo.org/api/records/1193957/files/VocalSet.zip/content'
class Remote(io.RawIOBase):
    def __init__(s, u): r = get(u, {'Range': 'bytes=0-0'}); s.u = r.geturl(); s.n = int(r.headers['Content-Range'].split('/')[1]); s.p = 0
    def seekable(s): return True
    def readable(s): return True
    def seek(s, o, w=0): s.p = [0, s.p, s.n][w] + o; return s.p
    def tell(s): return s.p
    def readinto(s, b):
        n = min(len(b), s.n - s.p)
        if n <= 0: return 0
        d = get(s.u, {'Range': f'bytes={s.p}-{s.p+n-1}'}).read(); b[:len(d)] = d; s.p += len(d); return len(d)
def fetch_vocals(rx):
    z = zipfile.ZipFile(io.BufferedReader(Remote(VZ), 1 << 20)); out = []
    for i in z.infolist():
        m = re.fullmatch(rx, i.filename)
        if not m: continue
        dst = A / 'vocalset' / Path(i.filename).name
        if not dst.exists() or dst.stat().st_size != i.file_size: dst.parent.mkdir(parents=True, exist_ok=True); dst.write_bytes(z.read(i))
        out.append(dict(file=f'vocalset/{dst.name}', url=VZ + '#' + i.filename, page='https://zenodo.org/records/1193957', title='VocalSet: A Singing Voice Dataset', author='Julia Wilkins, Prem Seetharaman, Alison Wahl, Bryan Pardo', licence='CC-BY-4.0'))
    return out
# ---- sound effects: single clips out of the split zip of FSD50K, also with range requests
FZ = 'https://zenodo.org/api/records/4060432/files/'
def fetch_fsd():
    import struct, zlib
    sys.path.insert(0, str(Path(__file__).parent)); from sfx_list import FSD
    ids = {str(i): k for k, v in FSD.items() for i in v}; meta = zipfile.ZipFile(io.BytesIO(get(FZ + 'FSD50K.metadata.zip/content').read()))
    info = json.loads(meta.read('FSD50K.metadata/dev_clips_info_FSD50K.json')); parts = [FZ + f'FSD50K.dev_audio.z0{k}/content' for k in range(1, 6)] + [FZ + 'FSD50K.dev_audio.zip/content']
    r = Remote(parts[-1]); tail = get(r.u, {'Range': f'bytes={r.n-65536}-{r.n-1}'}).read(); e = tail.rindex(b'PK\x05\x06'); cn, cs, co = struct.unpack('<HII', tail[e+10:e+20])
    if co == 0xffffffff or cn == 0xffff or cs == 0xffffffff:
        q = tail.rindex(b'PK\x06\x06'); cs, co = struct.unpack('<QQ', tail[q+40:q+56])
    cd = get(r.u, {'Range': f'bytes={co}-{co+cs-1}'}).read(); p = 0; at = {}
    while cd[p:p+4] == b'PK\x01\x02':
        comp, = struct.unpack('<H', cd[p+10:p+12]); csz, usz, nl, xl, cl, disk = struct.unpack('<IIHHHH', cd[p+20:p+36])
        off = struct.unpack('<I', cd[p+42:p+46])[0]; name = cd[p+46:p+46+nl].decode(); k = Path(name).stem
        if k in ids: at[k] = (comp, csz, usz, disk, off)
        p += 46 + nl + xl + cl
    out = []
    def one(k):
        comp, csz, usz, disk, off = at[k]; m = info[k]; lic = m['license']; assert 'zero' in lic or '/by/' in lic, (k, lic)
        dst = A / 'sfx' / f'{ids[k]}_{k}.wav'
        if not dst.exists() or dst.stat().st_size != usz:
            dst.parent.mkdir(parents=True, exist_ok=True); need = csz + 30 + 600; raw = get(parts[disk], {'Range': f'bytes={off}-{off+need-1}'}).read()
            if len(raw) < need and disk + 1 < len(parts): raw += get(parts[disk+1], {'Range': f'bytes=0-{need-len(raw)-1}'}).read()
            assert raw[:4] == b'PK\x03\x04', k; nl, xl = struct.unpack('<HH', raw[26:30]); d = raw[30+nl+xl:30+nl+xl+csz]; d = zlib.decompress(d, -15) if comp == 8 else d
            assert len(d) == usz, k; dst.write_bytes(d)
        return dict(file=f'sfx/{dst.name}', url=f'https://freesound.org/s/{k}/', page='https://zenodo.org/records/4060432 (FSD50K, clip ' + k + ')', title=m['title'], author=m['uploader'], licence='CC0-1.0' if 'zero' in lic else 'CC-BY (' + lic + ')')
    with ThreadPoolExecutor(3) as ex: return list(ex.map(one, sorted(at)))
def pull(j):
    dst = A / j['file']; size = j.pop('size', None)
    if not (dst.exists() and (size is None or dst.stat().st_size == size)):
        dst.parent.mkdir(parents=True, exist_ok=True)
        for k in range(4):
            try: dst.write_bytes(get(j['url']).read()); break
            except Exception as e:
                if k == 3: print('FAILED', j['url'], e); return None
    return j
def main(what):
    src = A / 'sources.json'; have = {s['file']: s for s in json.loads(src.read_text('utf-8'))} if src.exists() else {}
    new = []
    if 'orch' in what:
        with ThreadPoolExecutor(8) as ex: new += [j for j in ex.map(pull, list(jobs_orch())) if j]
    if 'voice' in what: new += fetch_vocals(r'FULL/(fe)?male\d+/(long_tones/(forte|straight)/.*_a|(scales|arpeggios)/slow_forte/.*_f_s?l?ow_forte_a)\.wav')
    if 'sfx' in what: new += fetch_fsd()
    for j in new: j['bytes'] = (A / j['file']).stat().st_size; j['md5'] = hashlib.md5((A / j['file']).read_bytes()).hexdigest(); have[j['file']] = j
    src.write_text(json.dumps(sorted(have.values(), key=lambda s: s['file']), indent=1, ensure_ascii=False), 'utf-8'); print(len(new), 'files checked,', len(have), 'in sources.json,', round(sum(s['bytes'] for s in have.values()) / 1e6), 'MB')
if __name__ == '__main__': main(sys.argv[1:] or ['orch', 'voice', 'sfx'])
