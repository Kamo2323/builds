"""Downloads the free source files of the film and checks every one against its SHA-256.
python fetch_assets.py folders     makes the folders that the scripts write to
python fetch_assets.py list        what is there and what is missing. Contacts nobody
python fetch_assets.py get         downloads what is missing, one request at a time, about 945 MB. Wikimedia Commons gets a long pause
downloads.json holds the list. Its part "by_hand" is never downloaded here, see MANUAL_DOWNLOADS.md. When a site refuses, the script leaves that site alone."""
import hashlib, json, sys, time, urllib.error, urllib.parse, urllib.request, zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent; LIST=json.loads((ROOT/'downloads.json').read_text(encoding='utf-8')); AGENT={'User-Agent':'generic-asset-fetch/1.0'}
FOLDERS='''assets_books assets_cases assets_ceiling assets_floor assets_hero/pages assets_small assets_sound assets_windows downloads/wellcome out work/books work/bret work/cases work/film work/floor/paint
work/hero work/look work/skins work/sound/pic work/sound/stems work/spines work/windows prep/ceiling/bake'''.split()
def folders():
    for d in FOLDERS: (ROOT/d).mkdir(parents=True,exist_ok=True)
def good(r):
    p=ROOT/r['file']
    return p.is_file() and p.stat().st_size==r['bytes'] and hashlib.sha256(p.read_bytes()).hexdigest()==r['sha256']
def unpack():
    """ambientCG sends zip files. The scripts want the colour and opacity pictures as NAME_Color.jpg and NAME_Opacity.jpg."""
    for z in (ROOT/'downloads/windows/acg').glob('*.zip'):
        with zipfile.ZipFile(z) as f:
            for k in ('Color','Opacity'): (z.parent/f'{z.stem}_{k}.jpg').write_bytes(f.read(f'{z.stem}_1K-JPG_{k}.jpg'))
def get():
    folders(); closed=set(); wrong=[]
    for r in LIST['automatic']:
        site=urllib.parse.urlparse(r['url']).netloc
        if site in closed or good(r): continue
        p=ROOT/r['file']; p.parent.mkdir(parents=True,exist_ok=True); part=p.with_name(p.name+'.part')
        try:
            with urllib.request.urlopen(urllib.request.Request(r['url'],headers=AGENT),timeout=120) as q, part.open('wb') as o:
                while b:=q.read(1<<20): o.write(b)
        except urllib.error.HTTPError as e:
            if e.code in (403,429): closed.add(site); print('REFUSED',site,e.code,'the rest of this site is left out')
            else: wrong.append(r); print('ERROR',e.code,r['url'])
            continue
        except OSError as e: wrong.append(r); print('ERROR',e,r['url']); continue
        part.replace(p); ok=good(r); print('ok     ' if ok else 'CHANGED',r['file'],flush=True)
        if not ok: wrong.append(r)     # the site has a new version of the file. It may still work
        time.sleep(45 if 'wikimedia' in site else 1.5)
    unpack(); print(len(wrong),'files with a problem,',len(closed),'sites refused'); show()
def show():
    miss=[r['file'] for r in LIST['automatic'] if not (ROOT/r['file']).is_file()]; hand=[r['file'] for r in LIST['by_hand'] if not (ROOT/r['file']).is_file()]
    print(len(LIST['automatic'])-len(miss),'of',len(LIST['automatic']),'downloads are here'); print(len(LIST['by_hand'])-len(hand),'of',len(LIST['by_hand']),'files by hand are here')
    for f in miss+hand: print('missing',f)
if __name__=='__main__':
    do={'folders':folders,'list':show,'get':get}
    if len(sys.argv)!=2 or sys.argv[1] not in do: sys.exit(__doc__)
    do[sys.argv[1]]()
