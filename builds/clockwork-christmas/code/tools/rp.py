"""Small Runpod helper for the final render. The key is read from a private file outside this project and is never printed.
python tools/rp.py info | types | schema NAME | pods | end POD_ID | end-all"""
import os, sys, json, urllib.request, urllib.error
from pathlib import Path
KEY = Path((Path(__file__).resolve().parent.parent / 'work/rp_key_path.txt').read_text().strip())      # untracked note of where the private file is
def clean(x): k = KEY.read_text().strip(); return str(x).replace(k, '[key]')
def gql(q, **v):
    r = urllib.request.Request('https://api.runpod.io/graphql', json.dumps({'query': q, 'variables': v}).encode(), {'Content-Type': 'application/json', 'Authorization': 'Bearer ' + KEY.read_text().strip(), 'User-Agent': 'render-helper/1.0'})
    try: d = json.loads(urllib.request.urlopen(r, timeout=40).read())
    except urllib.error.HTTPError as e: raise SystemExit(clean(f'HTTP {e.code} ' + e.read().decode(errors='ignore')[:600])) from None
    except Exception as e: raise SystemExit(clean(e)) from None
    if d.get('errors'): raise SystemExit(clean(json.dumps(d['errors'])[:900]))
    return d['data']
def info(): return gql('{ myself { clientBalance currentSpendPerHr spendLimit pods { id name desiredStatus costPerHr } networkVolumes { id name size } } }')['myself']
def pods(): return gql('{ myself { pods { id name desiredStatus costPerHr machine { gpuDisplayName dataCenterId } runtime { uptimeInSeconds ports { ip isIpPublic privatePort publicPort type } } } } }')['myself']['pods']
def end(i): return gql('mutation($i: PodTerminateInput!) { podTerminate(input: $i) }', i={'podId': i})
def schema(n): return gql('query($n: String!) { __type(name: $n) { name inputFields { name description type { name kind ofType { name } } } fields { name type { name kind ofType { name } } } } }', n=n)['__type']
def types(ids=('NVIDIA GeForce RTX 4090', 'NVIDIA GeForce RTX 5090', 'NVIDIA L40S', 'NVIDIA RTX 6000 Ada Generation', 'NVIDIA RTX PRO 6000 Blackwell Server Edition', 'NVIDIA GeForce RTX 3090', 'NVIDIA RTX PRO 4500 Blackwell', 'NVIDIA GeForce RTX 5080', 'NVIDIA GeForce RTX 4080 SUPER')):
    q = '{ gpuTypes { id displayName memoryInGb securePrice communityPrice a: lowestPrice(input: {gpuCount: 1, secureCloud: true}) { stockStatus uninterruptablePrice } b: lowestPrice(input: {gpuCount: 1, secureCloud: false}) { stockStatus uninterruptablePrice } } }'
    return gql(q)['gpuTypes']
if __name__ == '__main__':
    c = sys.argv[1] if len(sys.argv) > 1 else 'info'
    if c == 'types':
        for g in sorted(types(), key=lambda g: g['securePrice'] or 99):
            if (g['a'] or {}).get('stockStatus') or (g['b'] or {}).get('stockStatus'): print(f"{g['id'][:48]:48s} {g['memoryInGb']:4d} GB  own {g['securePrice']} {(g['a'] or {}).get('stockStatus')}   outside {g['communityPrice']} {(g['b'] or {}).get('stockStatus')}")
    elif c == 'schema':
        s = schema(sys.argv[2])
        for f in (s and (s['inputFields'] or s['fields'])) or []: print(f['name'], (f['type'].get('name') or (f['type'].get('ofType') or {}).get('name')), '|', (f.get('description') or '')[:160].replace('\n', ' '))
    elif c == 'end': print(end(sys.argv[2]))
    elif c == 'end-all': print([(p['id'], end(p['id'])) for p in info()['pods'] if p['name'].startswith('film-')])
    else: print(json.dumps(globals()[c](), indent=1))
