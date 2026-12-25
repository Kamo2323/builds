import json,os,subprocess
from pathlib import Path
EAR=os.environ.get('EARSHOT','earshot')
sounds='wind/mountain wind/open step/powder step/snow step/tile cloth/rustle train/pass train/horn ice/crack floor/creak thunder/roll thunder/crack boom/heavy splash/big splash/plunge water/plop water/drop rumble/quake whoosh/heavy glass/break break/glass bear/growl bubble/rise boom/deep'.split()
spec=dict(format='wav',sounds=[dict(name=s.replace('/','_'),sound=s,seed=220+i) for i,s in enumerate(sounds)])
Path('work/foley.json').write_text(json.dumps(spec))
subprocess.run([EAR,'make','--spec','work/foley.json','-o','sfx'],check=True)

