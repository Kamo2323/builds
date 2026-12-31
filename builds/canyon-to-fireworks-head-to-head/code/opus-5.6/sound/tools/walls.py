# free distance from the jet to the rock on its left and right, from the film's own canyon volume: walls.py <sdf> <curves.json>
import sys,json,numpy as np
d=np.fromfile(sys.argv[1],'<f2').reshape(108,512,352); c=json.load(open(sys.argv[2])); C={k:np.array(v) for k,v in c.items()}
def sd(x,y,z):
    i=np.clip((x+704)/4,0,351).astype(int); j=np.clip((y+24)/4,0,107).astype(int); k=np.clip((z+1408)/4,0,511).astype(int); v=d[j,k,i].astype('f4'); return np.where((z<-1406)|(abs(x)>702)|(y>406),120,v)
out={}
for nm,s,ox,oz,oy in (('L',-1,'jx','jz','alt'),('R',1,'jx','jz','alt'),('cL',-1,'cx','cz','cy'),('cR',1,'cx','cz','cy')):
    vx,vz=np.gradient(C['jx']),np.gradient(C['jz']); n=np.hypot(vx,vz); dx,dz=-s*vz/n,s*vx/n; best=np.full(len(n),400.)
    for up in (4,15,30):
        t=np.zeros(len(n))+2; hit=np.full(len(n),400.); done=np.zeros(len(n),bool)
        for _ in range(60):
            v=sd(C[ox]+dx*t,C[oy]+up*.25+t*up/60,C[oz]+dz*t); h=(v<2)&~done; hit[h]=t[h]; done|=h; t=np.where(done,t,t+np.clip(v,2,40))
        best=np.minimum(best,hit)
    out[nm]=best
json.dump({k:[round(float(x),1) for x in v] for k,v in out.items()},open(sys.argv[2].replace('curves','walls'),'w'))
for t in np.arange(0,6.2,.2):
    i=int(t*120); print(f'{t:4.1f} L {out["L"][i]:4.0f} R {out["R"][i]:4.0f} | camera L {out["cL"][i]:4.0f} R {out["cR"][i]:4.0f} | tail {C["tail"][i]:4.0f} x {C["x"][i]:5.2f} g {C["g"][i]:4.1f} rr {C["rr"][i]:5.0f} vr {C["vr"][i]:5.1f}')
for t in np.arange(5.5,20.1,.5):
    i=int(t*120); print(f'{t:4.1f} tail {C["tail"][i]:4.0f} x {C["x"][i]:5.2f} g {C["g"][i]:4.1f} rr {C["rr"][i]:5.0f} vr {C["vr"][i]:5.1f} dist {C["dist"][i]:4.0f}')
