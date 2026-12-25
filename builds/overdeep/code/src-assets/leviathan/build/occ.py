# Baked occlusion for every vertex, in the rest pose. Adds <part><lod>_o to mesh.npz. Run after mesh.py
from shape import *; import time
T0=time.time(); f=TMP+'/mesh.npz'; z=dict(np.load(f)); K=('head','body','fins','harness')
for lod in (0,1):
    tri=np.concatenate([z[f'{k}{lod}_p'][z[f'{k}{lod}_i'].reshape(-1)].reshape(-1,9) for k in K]).astype(F)
    for k in K:
        p=z[f'{k}{lod}_p'].astype(F); n=z[f'{k}{lod}_n'].astype(F); o=occl(tri,p+n*.05,n,64,16.)
        if k=='fins': o=.5*(o+occl(tri,p-n*.05,-n,64,16.)); s=100-p[:,2]; m=s<49; o[m]=.5+.5*o[m]      # thin things are seen from both sides. The mouth is closed in this pose and open in the film
        z[f'{k}{lod}_o']=np.clip(o,0,1).astype(F); print(lod,k,len(p),'mean',round(float(o.mean()),2),'low',round(float(np.percentile(o,5)),2),round(time.time()-T0,1),'s',flush=True)
np.savez(f,**z)
