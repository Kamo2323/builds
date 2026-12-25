# Poly Haven fetcher (CC0). usage: ph.py model|tex <res> id id ...
import sys,json,os,urllib.request
from concurrent.futures import ThreadPoolExecutor
root=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','dl','ph')
UA={'User-Agent':'asset-fetch/1.0'}
def get(u,p=None):
    if p and os.path.exists(p) and os.path.getsize(p)>0: return
    d=urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=120).read()
    if p:
        os.makedirs(os.path.dirname(p),exist_ok=True); open(p,'wb').write(d)
    return d
def model(i,res):
    f=json.loads(get(f'https://api.polyhaven.com/files/{i}'))
    g=f['gltf'].get(res) or f['gltf'][sorted(f['gltf'])[0]]
    g=g['gltf']; d=os.path.join(root,i); jobs=[(g['url'],os.path.join(d,i+'.gltf'))]
    for k,v in g.get('include',{}).items(): jobs.append((v['url'],os.path.join(d,k)))
    return i,jobs,g['size']+sum(v['size'] for v in g['include'].values())
def tex(i,res):
    f=json.loads(get(f'https://api.polyhaven.com/files/{i}')); jobs=[];s=0
    for m in ('Diffuse','nor_gl','arm','Displacement','Rough','AO'):
        if m in f and res in f[m]:
            if m in('Rough','AO') and 'arm' in f: continue
            e=f[m][res].get('jpg') or f[m][res].get('png'); jobs.append((e['url'],os.path.join(root,'tex',i+'_'+m.lower()+os.path.splitext(e['url'])[1]))); s+=e['size']
    return i,jobs,s
kind,res,ids=sys.argv[1],sys.argv[2],sys.argv[3:]
with ThreadPoolExecutor(8) as ex:
    for r in [ex.submit(model if kind=='model' else tex,i,res) for i in ids]:
        try:
            i,j,s=r.result(); list(ex.map(lambda a:get(*a),j)); print(i,len(j),round(s/1e6,1),'MB')
        except Exception as e: print('FAIL',e)
