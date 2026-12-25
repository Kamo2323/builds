"""Keeps the key in memory, watches audio/queue for jobs and calls lyria-4. At most 10 requests. Never prints the key."""
import sys,json,time,base64,threading,urllib.request,urllib.error,pathlib
root=pathlib.Path(__file__).resolve().parent.parent;Q=root/'audio/queue';OUT=root/'audio/lyria';KEY=pathlib.Path(sys.argv[1]).read_text().strip();CAP=10
B='https://generativelanguage.googleapis.com/v1beta/';lock=threading.Lock();used=0
def say(*a):print(time.strftime('%H:%M:%S'),*[str(x).replace(KEY,'[key]') for x in a],flush=True)
def call(path,body=None,timeout=420):
    r=urllib.request.Request(B+path,data=json.dumps(body).encode() if body else None,headers={'x-goog-api-key':KEY,'Content-Type':'application/json','Api-Revision':'2026-05-20'})
    with urllib.request.urlopen(r,timeout=timeout) as f:return json.load(f)
def job(p):
    global used
    j=json.loads(p.read_text());n=j['name']
    with lock:
        if used>=CAP:say(n,'refused, request cap reached');return
        used+=1;k=used
    body={'model':'lyria-4','input':j['prompt'],'response_format':{'type':'audio','mime_type':'audio/wav'}}
    if j.get('previous'):body['previous_interaction_id']=json.loads((OUT/(j['previous']+'.json')).read_text())['id']
    say('request',k,'of',CAP,n);t=time.time()
    try:
        d=call('interactions',body);au=None;tx=[]
        for s in d.get('steps',[]):
            for c in s.get('content') or []:
                if c.get('type')=='audio' and c.get('data'):au=c
                if c.get('type')=='text':tx.append(c.get('text',''))
        (OUT/(n+'.json')).write_text(json.dumps({'id':d.get('id'),'model':d.get('model'),'status':d.get('status'),'prompt':j['prompt'],'previous':j.get('previous'),'plan':'\n'.join(tx),'mime':au and au.get('mime_type')},indent=1))
        if au:(OUT/(n+('.wav' if 'wav' in (au.get('mime_type') or 'wav') else '.mp3'))).write_bytes(base64.b64decode(au['data']));say('done',n,round(time.time()-t),'s')
        else:say('no audio',n,json.dumps(d)[:500])
    except urllib.error.HTTPError as e:say('HTTP',e.code,n,e.read().decode(errors='ignore')[:500])
    except Exception as e:say('failed',n,repr(e)[:300])
try:
    ids=[m['name'] for m in call('models?pageSize=1000',timeout=40).get('models',[]) if 'lyria' in m['name']];say('key works. lyria models:',ids)
except urllib.error.HTTPError as e:say('key check HTTP',e.code,e.read().decode(errors='ignore')[:300]);sys.exit(1)
seen=set()
while not (Q/'STOP').exists():
    for p in sorted(Q.glob('*.json')):
        if p.name not in seen:seen.add(p.name);threading.Thread(target=job,args=(p,),daemon=True).start()
    time.sleep(1)
say('stopped, requests used',used)
