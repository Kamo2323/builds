# Embedded entry point. Run with --python-text render.py -- FIRST LAST
import bpy as b, sys, os, time, io, json, base64, zlib, numpy as np
from pathlib import Path
from math import *
sc=b.context.scene;rr=sc.render;cy=sc.cycles
p=b.context.preferences.addons['cycles'].preferences
p.compute_device_type='OPTIX';p.get_devices()
for d in p.devices:
    d.use=d.type=='OPTIX'
    if d.use:print('GPU',d.name,flush=True)
assert any(d.use for d in p.devices)
cy.device='GPU';cy.denoiser='OPTIX'
def unpack(filename):
    data=b.data.texts[Path(filename).name].as_string()
    return np.load(io.BytesIO(zlib.decompress(base64.b64decode(data))))
with unpack('rig.npz') as data:
    globals().update({k:data[k] for k in data.files})
links=json.loads(b.data.texts['links.json'].as_string())
for k,v in links['objects'].items():globals()[k]=b.data.objects[v]
coaches=[b.data.objects[name] for name in links['cars']]
veins=[b.data.objects[name] for name in links['veins']]
splash=b.data.materials[links['splash']];liquidFrames=links['liquidFrames']
edge=b.data.materials[links['edge']];eye=b.data.materials[links['eye']]
def resolve(s):
    if s is None:return
    tree,node,idx,output=s
    n=b.data.materials[tree].node_tree.nodes[node]
    return (n.outputs if output else n.inputs)[idx]
fog=resolve(links['fog'])
fades=[(i,resolve(a),resolve(h),resolve(l)) for i,a,h,l in links['fades']]
# FUNCTIONS
root=Path(b.data.filepath).parent
folder=root/'frames'
folder.mkdir(exist_ok=True)
args=sys.argv[sys.argv.index('--')+1:]
first,last=map(int,args[:2])
assert 0<=first<N and 0<=last<N
if len(args)>2 and args[2]=='test':
    folder=root/'tests';folder.mkdir(exist_ok=True)
    jobs=list(map(int,args[3:]))
else:
    step=1 if first<=last else -1
    jobs=range(first,last+step,step)
print('PACKED',len([i for i in b.data.images if i.packed_file]),'images',len(b.data.texts),'blocks',W if 'W' in globals() else rr.resolution_x,cy.samples,cy.denoiser,flush=True)
for f in jobs:
    output=folder/('frame_%04d.exr'%f)
    if output.exists():continue
    start=time.time()
    update(f)
    if output.exists():continue
    temp=folder/('.%04d.%d.part.exr'%(f,os.getpid()))
    rr.filepath=str(temp)
    b.ops.render.render(write_still=True)
    if not output.exists():
        try:os.link(temp,output)
        except FileExistsError:pass
        except OSError:
            if not output.exists():os.replace(temp,output)
    temp.unlink(missing_ok=True)
    elapsed=time.time()-start
    print('FINISHED',f,round(elapsed,3),flush=True)
    with (folder.parent/('times-'+folder.name+'.csv')).open('a') as log:print(time.time(),f,round(elapsed,3),sep=',',file=log)
