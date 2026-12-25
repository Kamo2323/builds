"""Fetch only the published CC0 maps used by the scene."""
from pathlib import Path
import subprocess as sp,json,hashlib,os
from concurrent.futures import ThreadPoolExecutor
root=Path('assets')
def curl(url,path):
 sp.run(['curl.exe' if os.name=='nt' else 'curl','--retry','3','-fsSL',url,'-o',str(path)],check=True)
def get(name):
 info=Path('work',name+'.json')
 if not info.exists():curl('https://api.polyhaven.com/files/'+name,info)
 maps=json.loads(info.read_bytes())
 size='2k' if name in ['sakura_bark','japanese_stone_wall','wood_planks'] else '1k'
 jobs=[maps[k][size]['jpg'] for k in ('Diffuse','Rough','Displacement','nor_gl')] if 'hdri' not in maps else [maps['hdri']['4k']['hdr']]
 files=[]
 for f in jobs:
  p=root/f['url'].split('/')[-1]
  if not p.exists() or p.stat().st_size!=f['size']:curl(f['url'],p)
  assert hashlib.md5(p.read_bytes()).hexdigest()==f['md5']
  files.append(f)
 print(name,len(files),flush=True)
 return name,files
items=['kloofendal_48d_partly_cloudy_puresky','sakura_bark','japanese_stone_wall','wood_planks','mossy_rock','white_plaster_02','rock_wall_08']
with ThreadPoolExecutor(max_workers=4) as pool:
 (root/'sources.json').write_text(json.dumps(dict(pool.map(get,items)),indent=2))
