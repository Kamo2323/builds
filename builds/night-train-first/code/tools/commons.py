"""python3 -I tools/commons.py "query" ... : lists public domain and CC0 sound files on Wikimedia Commons"""
import sys,json,time,urllib.request,urllib.parse,re
def api(**k):
    k.update(format='json',action='query');r=urllib.request.Request('https://commons.wikimedia.org/w/api.php?'+urllib.parse.urlencode(k),headers={'User-Agent':'sound-search/1.0 (python-urllib)'})
    with urllib.request.urlopen(r,timeout=30) as f:return json.load(f)
for q in sys.argv[1:]:
    d=api(generator='search',gsrsearch=q+' filetype:audio',gsrnamespace=6,gsrlimit=40,prop='imageinfo',iiprop='url|size|extmetadata|mime');print('##',q)
    for p in sorted(d.get('query',{}).get('pages',{}).values(),key=lambda p:p['index']):
        i=p['imageinfo'][0];m=i.get('extmetadata',{});l=m.get('LicenseShortName',{}).get('value','?')
        if re.search(r'public domain|cc0|^pd',l,re.I):print(f"{l[:14]:14s} {i.get('duration',0):6.1f}s {i['size']//1024:6d}K {p['title'][5:]}")
    time.sleep(9)
