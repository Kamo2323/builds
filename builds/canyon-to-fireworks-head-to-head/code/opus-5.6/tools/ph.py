import json,sys,urllib.request,os
from concurrent.futures import ThreadPoolExecutor
H={'User-Agent':'render-tool/1.0'}
def get(u):return urllib.request.urlopen(urllib.request.Request(u,headers=H),timeout=60).read()
def one(a):
    n,res=a.split(':');d=json.loads(get('https://api.polyhaven.com/files/'+n));o=[]
    for k in d:
        if k in('Diffuse','Displacement','nor_gl','Rough','AO','arm'):
            if k in('AO','Rough') and 'arm' in d:continue
            f=d[k][res].get('jpg') or d[k][res]['png'];p=f'assets/tex/{n}_{k}.'+f['url'].split('.')[-1]
            if not os.path.exists(p):open(p,'wb').write(get(f['url']))
            o.append((k,os.path.getsize(p)//1000))
    return n,o
with ThreadPoolExecutor(5) as p:
    for r in p.map(one,sys.argv[1:]):print(r)
