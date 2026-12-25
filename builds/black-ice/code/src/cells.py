import numpy as np
from scipy.spatial import Voronoi
import json
rng=np.random.default_rng(2026)
pts=np.vstack([rng.uniform([-24,-6],[24,42],(1460,2)),rng.normal((0,18),(6,5),(970,2))])
pts=pts[(abs(pts[:,0])<24)&(pts[:,1]>-6)&(pts[:,1]<42)]
pts=np.concatenate([pts,pts*[1,-1]+[0,-12],pts*[1,-1]+[0,84],pts*[-1,1]+[48,0],pts*[-1,1]-[48,0]])
v=Voronoi(pts)
P=[]
for i in range(len(pts)//5):
    q=v.vertices[v.regions[v.point_region[i]]]
    c=q.mean(0)
    a=np.arctan2(*(q-c).T[::-1])
    P.append(q[np.argsort(a)].tolist())
json.dump(P,open('work/cells.json','w'))
