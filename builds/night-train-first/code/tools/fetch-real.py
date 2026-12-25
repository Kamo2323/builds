"""python3 -I tools/fetch-real.py : fetches the chosen public domain and CC0 recordings from Wikimedia Commons and records title, author and licence"""
import json,time,urllib.request,urllib.parse,pathlib,re,hashlib
out=pathlib.Path(__file__).resolve().parent.parent/'audio/real';UA={'User-Agent':'sound-search/1.0 (python-urllib)'}
W={'steam-engine':'Steam engine.ogg','garratt':'South Australian Railways Garratt 406 starts off.ogg','parovoz':'Parovoz sound.ogg','cogwheel':'Cogwheel loco Rigi vsb.ogg','whistle':'Steam Whistle at Georgia Tech.ogg','whale2':'Humpbackwhale2.ogg','whale-moo':'Humpback whale moo.ogg','whale-blow':'Humpback whale wheezeblow.ogg','door-slide':'Sliding door of veranda opening.ogg','glass':'Binging glass.ogg','clock':'Clock ticking.ogg','tick2':'Tick2.ogg','latch':'Rusty metal door clasp.ogg'}
log=json.loads((out/'sources.json').read_text()) if (out/'sources.json').exists() else {}
def get(u):
    with urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=60) as f:return f.read()
for k,t in W.items():
    if k in log:continue
    q=urllib.parse.urlencode(dict(action='query',format='json',titles='File:'+t,prop='imageinfo',iiprop='url|extmetadata'))
    try:
        i=next(iter(json.loads(get('https://commons.wikimedia.org/w/api.php?'+q))['query']['pages'].values()))['imageinfo'][0];m=i['extmetadata'];time.sleep(3);b=get(i['url']);(out/(k+'.ogg')).write_bytes(b)
        c=lambda n:re.sub('<[^>]+>','',m.get(n,{}).get('value','')).strip()[:160];log[k]=dict(title=t,page=i['descriptionurl'],licence=c('LicenseShortName'),author=c('Artist'),about=c('ImageDescription'),sha256=hashlib.sha256(b).hexdigest());print(k,len(b)//1024,'K',log[k]['licence'],'|',log[k]['author'],'|',log[k]['about'][:90])
    except Exception as e:print(k,'failed',repr(e)[:120])
    (out/'sources.json').write_text(json.dumps(log,indent=1));time.sleep(5)
