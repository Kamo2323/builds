# grows the markings on the bare sculpt and stores them on the chart grids
from detail import *
import time; t0=time.time(); d={}
for p in ('low','legs','neck','body'): d.update({k:v for k,v in np.load(TMP+f'/form_{p}.npz').items()})
o={}; L={'legF':(d['legF'][::2,::3],9000),'legB':(d['legB'][::2,::3],9000),'neck':(d['neck'][::3,::6],8000),'body':(d['body'][::3,::6],15000)}
P=[];N=[];K=[]
for i,(k,(g,n)) in enumerate(L.items()): p,nn,_,_=scatter(g,n,i); P.append(p);N.append(nn);K.append(np.full(n,i))
P,N,K=map(np.concatenate,(P,N,K)); y=P[:,1]
bias=np.where(K<2,mix(-1.75,-1.05,sst(9,30,y))-.35*sst(33,36,y),0); bias=np.where(K==2,mix(-.55,-1.25,sst(38,50,y))+.5*np.where(N[:,2]<0,.6,-.6),bias); bias=np.where(K==3,np.where(N[:,1]>0,-.75,-1.4),bias); bias=bias+.55*noise(P,.35,2,seed=3)
x=turing(P,N,.62,bias,1); print('high',len(P),time.time()-t0)
for i,k in enumerate(L): g=d[k][::2,::2] if k[0]=="l" else d[k][::2,::3]; o[k]=spread(P,x,g,10,.085)
low=d['low']; p,n,_,_=scatter(low[::3,::4],26000,9); b=mix(-1.55,-.95,sst(2,7,p[:,1]))+.8*noise(p,.8,2,seed=4); x=turing(p,n,.20,b,2); o['low']=spread(p,x,low[::2,::2],10,.028); print('low',time.time()-t0)
np.savez(TMP+'/marks.npz',**o); print({k:(v.shape,round(float((v>0).mean()),2)) for k,v in o.items()})
from PIL import Image
W=np.zeros((900,1200)); xx=0
for k,v in o.items(): h,w=v.shape; W[:min(h,900),xx:xx+w]=(v[:900]*.5+.5); xx+=w+8
Image.fromarray((np.clip(W[:, :xx],0,1)*255).astype(np.uint8)).save(TMP+'/marks.png')
