import sys,time; sys.path.insert(0,'tools'); import farm
from pathlib import Path
have={int(p.name[1:5]) for d in ('work/final2/all','work/final2/pc') for p in Path(d).glob('f*.exr')}
def f(i,n,p,a):
  try: return [int(x[1:5]) for x in farm.ssh(a,'ls /job/out/final',25).stdout.decode().split() if x.startswith('f') and x.endswith('.exr')]
  except Exception as e: return None
r=farm.each(f)
for x in r:
  l=x[-1] if isinstance(x,tuple) else x
  if l: have|=set(l)
m=[k for k in range(900) if k not in have]; out=[]; s=None
for k in m:
  if s is None: s=p=k
  elif k>p+3: out.append((s,p)); s=k
  p=k
if s is not None: out.append((s,p))
print(time.strftime('%H:%M:%S'),'missing',len(m),[(a,b,sum(a<=k<=b for k in m)) for a,b in out])
