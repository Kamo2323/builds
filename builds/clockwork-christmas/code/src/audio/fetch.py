"""Downloads the CC0 samples that the score uses into work/audio/samples. Run once: python src/audio/fetch.py
Both libraries are by Versilian Studios, licence CC0 1.0 (LICENSE file in each repository):
https://github.com/sgossner/VSCO-2-CE and https://github.com/sgossner/VCSL . The commits are pinned."""
import json, os, re, sys, urllib.request, urllib.parse
from concurrent.futures import ThreadPoolExecutor
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')); OUT = os.path.join(ROOT, 'work', 'audio', 'samples')
REPO = {'vsco': ('VSCO-2-CE', '440300901dfe9275fd84e0b7763af1f8443ae62e'), 'vcsl': ('VCSL', 'c1ea7bcc3c7309650ab0da9d15c9cd1fbc4a4c7e')}
WANT = [      # local folder, library, folder in the library, file name pattern
    ('cello', 'vsco', 'Strings/Cello Section/susvib', '_1\\.wav$'),
    ('viola', 'vsco', 'Strings/Viola Section/susvib', '.'),
    ('violin', 'vsco', 'Strings/Violin Section/susVib', '.'),
    ('bass', 'vsco', 'Strings/Solo Contrabass/SusVib', '.'),
    ('cello_sp', 'vsco', 'Strings/Cello Section/spic', '.'),
    ('viola_sp', 'vsco', 'Strings/Viola Section/spic', '.'),
    ('violin_sp', 'vsco', 'Strings/Violin Section/Spic', '.'),
    ('violin_tr', 'vsco', 'Strings/Violin Section/Trem', 'v1'),
    ('cello_pz', 'vsco', 'Strings/Cello Section/pizzT', '.'),
    ('viola_pz', 'vsco', 'Strings/Viola Section/pizz', '.'),
    ('violin_pz', 'vsco', 'Strings/Violin Section/Pizz', '.'),
    ('bass_pz', 'vsco', 'Strings/Solo Contrabass/Pizz', 'v1'),
    ('horn', 'vsco', 'Brass/F Horn/sus', 'v[12]_'),
    ('trombone', 'vsco', 'Brass/Tenor Trombone/sus', 'v[12]_'),
    ('tuba', 'vsco', 'Brass/Tuba/sus', 'v[12]_'),
    ('timpani', 'vsco', 'Percussion/Timpani', 'Hit_v[134]'),
    ('timp_roll', 'vsco', 'Percussion/Timpani/Rolls', 'v3'),
    ('harp', 'vcsl', 'Chordophones/Composite Chordophones/Concert Harp', '_mf'),
    ('glock', 'vcsl', 'Idiophones/Struck Idiophones/Glockenspiel', 'soft|medium'),
    ('sleigh', 'vcsl', 'Idiophones/Struck Idiophones/Sleigh Bells', '.'),
    ('tub', 'vcsl', 'Idiophones/Struck Idiophones/Tubular Bells 2', '.'),
    ('anvil', 'vcsl', 'Idiophones/Struck Idiophones/Anvil', '.'),
    ('marktree', 'vcsl', 'Idiophones/Struck Idiophones/Mark Trees/Legacy', '.'),
    ('handchime', 'vcsl', 'Idiophones/Struck Idiophones/Hand Chimes', '.'),
    ('suscym', 'vcsl', 'Idiophones/Struck Idiophones/Suspended Cymbal 1', 'cresc|hit_(pp|mp|f1)|bow'),
    ('woodblock', 'vcsl', 'Idiophones/Struck Idiophones/Woodblock', '.'),
    ('vibes_bow', 'vcsl', 'Idiophones/Struck Idiophones/Vibraphone/Bowed', '.'),
    ('bassdrum', 'vcsl', 'Membranophones/Struck Membranophones/Bass Drum 1', '.'),
    ('bassdrum2', 'vcsl', 'Membranophones/Struck Membranophones/Bass Drum 2', 'hit|cresc'),
    ]
def main():
    jobs = []
    for lib, (repo, sha) in REPO.items():
        f = os.path.join(OUT, f'{repo}.tree.json')
        if not os.path.exists(f): urllib.request.urlretrieve(f'https://api.github.com/repos/sgossner/{repo}/git/trees/{sha}?recursive=1', f)
        tree = [t['path'] for t in json.load(open(f))['tree'] if t['path'].endswith('.wav')]
        for name, l, folder, pat in WANT:
            if l != lib: continue
            hit = [p for p in tree if p.startswith(folder + '/') and re.search(pat, p[len(folder) + 1:])]
            if not hit: print('nothing for', name)
            for p in hit: jobs.append((f'https://raw.githubusercontent.com/sgossner/{repo}/{sha}/' + urllib.parse.quote(p), os.path.join(OUT, name, p[len(folder) + 1:].replace('/', '_'))))
    def get(j):
        u, f = j
        if os.path.exists(f): return 0
        os.makedirs(os.path.dirname(f), exist_ok=True)
        for k in range(4):
            try: urllib.request.urlretrieve(u, f + '.part'); os.replace(f + '.part', f); return 1
            except Exception as e: err = e
        print('FAILED', u, err); return 0
    with ThreadPoolExecutor(12) as ex: n = sum(ex.map(get, jobs))
    print(len(jobs), 'files,', n, 'new,', round(sum(os.path.getsize(j[1]) for j in jobs if os.path.exists(j[1])) / 1e6), 'MB')
if __name__ == '__main__': os.makedirs(OUT, exist_ok=True); main()
