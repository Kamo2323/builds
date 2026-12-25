# curtains, mouth-arms, gills and fringe: colour + alpha, normal, and occlusion / roughness / thickness. Flat painting in a 2048 atlas
from detail import *; from cloth import AT; from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates, distance_transform_edt
import sys
S=2048; C=np.zeros((S,S,3)); AL=np.zeros((S,S)); H=np.zeros((S,S)); TH=np.ones((S,S))*.5; RO=np.ones((S,S))*.45
GOLD=lin(V(1.0,.74,.26)); AMB=lin(V(.98,.50,.26)); CRIM=lin(V(.82,.09,.18)); WINE=lin(V(.34,.03,.12)); CRM=lin(V(1.0,.86,.72)); MAG=lin(V(.80,.12,.40)); ROSE=lin(V(1.0,.62,.56)); PEARL=lin(V(1.0,.90,.86))
def nz(x,y,f,o,s,m=0): return noise(np.stack([x*f,y*f,np.full(x.shape,s*3.7)],-1),1.,o,seed=s,mode=m)
def region(k): x,y,w,h=AT[k]; X,Y=np.meshgrid((np.arange(w)+.5)/w,(np.arange(h)+.5)/h); return (slice(y,y+h),slice(x,x+w)),X,Y,w,h
def ribs(X,Y,n,w,h,seed,spread=.55,split=(.22,.45,.68)):
    """rays that fork on their way down. returns soft ridge 0..1 and distance to the nearest ray in metres-like units"""
    u=(X-.5)*2; u=u+.05*nz(X*3,Y*5,1.,2,seed)*Y; k=np.full(X.shape,float(n)); r=np.zeros(X.shape); d=np.full(X.shape,9.)
    f=n; prev=None
    for i,y0 in enumerate((0,)+split): a=u*f/2+.5*(i>0)*0; dd=np.abs(a-np.round(a))/f; g=sst(y0-.04,y0+.14,Y+.05*nz(X*4,Y*1,1.,2,seed+i)); width=(.0125-.0022*i)*(1-.45*Y); rr=np.exp(-(dd/width)**2)*(g if i else 1); r=np.maximum(r,rr*(1-.18*i)); d=np.minimum(d,np.where(g>.5,dd,9)); f*=2
    return r,d
# ---- the big panels: rayed like a fin, cells between the rays, holes and a torn fringe toward the end
s,X,Y,w,h=region('panel'); r,d=ribs(X,Y,9,w,h,1); mx,my=X*6.,Y*8.8; wo=worley(np.stack([mx*3.1+.5*nz(mx,my,1.1,2,5),my*2.1,mx*0+3],-1),1.,7,.95); cell=sst(.02,.22,wo[...,1]-wo[...,0]); w2=worley(np.stack([mx*8.5,my*6.5,mx*0+9],-1),1.,8,.95); cel2=sst(.02,.25,w2[...,1]-w2[...,0])
f1=nz(mx,my,.42,4,11); f2=nz(mx,my,1.6,3,12); g=np.clip(Y*1.02+.20*f1-.02,0,1); c=cmix(CRM,GOLD,sst(.02,.24,g)); c=cmix(c,lin(V(1.,.70,.42)),sst(.24,.44,g)); c=cmix(c,ROSE,sst(.40,.66,g)); c=cmix(c,lin(V(.93,.30,.36)),sst(.62,.90,g)); c=cmix(c,CRIM,np.maximum(sst(.86,1.04,g),sst(.86,.99,np.abs(X-.5)*2)*.8)); fk=worley(np.stack([mx*3.4,my*3.4,mx*0+1],-1),1.,21,.8); sp=(fk[...,2]<.38)*sst(.26,.12,fk[...,0]*(1.4-.5*Y))*sst(.10,.35,Y); c=cmix(c,WINE,sp*.8)
c=cmix(c,c*lin(V(1.,.62,.60)),(1-cell)*.75)*(.92+.08*cel2)[...,None]*(1+.12*f2)[...,None]; c=cmix(c,lin(V(.78,.12,.24)),r*sst(.03,.16,Y)*.62); thin=np.clip(.42+.45*cell*(.7+.3*cel2)-.75*r-.35*sp+.25*Y,0,1)*sst(-.02,.14,Y)
e=np.abs(X-.5)*2; edge=1-e-.030*(1+nz(X*0+1,Y*30,1.,3,31)); tip=1-Y-.06*(1-r)*(.6+.8*nz(X*22,Y*0+2,1.,2,32))*1.0-.012; holes=sst(.10,.19,wo[...,0]*1.0+.30*(1-sst(.52,.98,Y+.10*f1))+.10*r+.14*(wo[...,2]>.34)); a=sst(0,.010,np.minimum(edge*.5,tip))*np.where(holes>.5,1,0); a=np.minimum(gaussian_filter(a.astype(float),1.0),1)
C[s]=c; AL[s]=a; H[s]=r*1.0+.30*cell+.10*cel2; TH[s]=thin; RO[s]=.40+.10*f2
# ---- mouth-arms: thick midrib, frilled lace to both sides
s,X,Y,w,h=region('arm'); u=(X-.5)*2; e=np.abs(u); mx,my=X*1.3,Y*12; v=my*4.2+2.2*e*np.sign(1)+.25*nz(mx*3,my,1.,2,41); vr=np.exp(-((v-np.round(v))/.13)**2); mid=np.exp(-(e/.16)**2); f1=nz(mx,my,.8,3,42); c=cmix(PEARL,ROSE,sst(.1,.8,Y+.2*f1)); c=cmix(c,GOLD,mid*.6); c=cmix(c,CRIM,sst(.55,1.0,e+.15*f1)*.85); c=cmix(c,lin(V(.85,.25,.35)),vr*(1-mid)*.28); lace=.96-.12*np.abs(np.sin(my*7.3+nz(mx,my,2.,2,43)))-.16*np.maximum(nz(mx*2,my*2.2,3.,3,44),0); a=(e<lace)*1.; wo=worley(np.stack([mx*9,my*5,mx*0],-1),1.,45,.9); a=a*np.where((wo[...,0]<.17)&(e>.45)&(e<lace-.09),0,1); C[s]=c; AL[s]=gaussian_filter(a,.9); H[s]=vr*.5+mid*1.4; TH[s]=np.clip(.75-.65*mid-.4*vr,0,1); RO[s]=.36
# ---- gills: a stalk with feather branches that branch again
s,X,Y,w,h=region('gill'); u=(X-.5)*2; e=np.abs(u); env=.97*np.sin(np.pi*np.clip(Y*.93+.045,0,1))**.45; v=Y*26-e*3.4; q=v-np.round(v); br=np.abs(q)<.21*(1-.55*e/np.maximum(env,.01)); k=e*17; q2=np.abs(k-np.round(k)); tw=(np.abs(q)<.44)&(q2<.20); a=((br|tw)&(e<env))|(e<.055*(1.4-Y)); f1=nz(X*2,Y*5,1.,3,51); c=cmix(CRIM*1.1,MAG,sst(.2,.9,e)); c=cmix(c,GOLD,sst(.55,1.,e/np.maximum(env,.01))*.9); c=cmix(c,CRM,np.exp(-(e/.07)**2)*.8); C[s]=c*(1+.25*f1)[...,None]; AL[s]=gaussian_filter(a.astype(float),.8); H[s]=np.exp(-(q/.2)**2)*.6+np.exp(-(e/.08)**2); TH[s]=.85-.7*np.exp(-(e/.07)**2); RO[s]=.4
# ---- fringe and mane: rays run along x (root at the left), scalloped edge
s,X,Y,w,h=region('fringe'); mx,my=X*1.7,Y*4.4; n=my*3.2; q=n-np.round(n); ray_=np.exp(-(q/.085)**2); q2=n*2-np.round(n*2); ray2=np.exp(-(q2/.13)**2)*sst(.25,.5,X); f1=nz(mx,my,1.,3,61); g=np.clip(X+.2*f1,0,1); c=cmix(CRM,GOLD,sst(.0,.35,g)); c=cmix(c,lin(V(1.,.62,.42)),sst(.3,.65,g)); c=cmix(c,CRIM,sst(.72,1.,g)); r=np.maximum(ray_,ray2*.7); c=cmix(c,WINE*1.3,r*sst(.02,.25,X)*.65); wo=worley(np.stack([mx*4,my*4,mx*0+2],-1),1.,63,.95); cell=sst(.02,.22,wo[...,1]-wo[...,0]); c=c*(.66+.34*cell)[...,None]; lim=.965-.13*(1-np.maximum(np.exp(-(q/.22)**2),0))-.05*np.maximum(nz(mx,my,5.,2,64),0); a=(X<lim)*1.; C[s]=c; AL[s]=gaussian_filter(a,.9); H[s]=r+.25*cell; TH[s]=np.clip(.35+.55*cell-.6*r+.2*X,0,1)*sst(-.02,.2,X); RO[s]=.40
# bleed colour past the edges so blurred levels stay clean
i=distance_transform_edt(AL<.5,return_distances=False,return_indices=True); C=np.where((AL<.5)[...,None],C[i[0],i[1]],C)
gx=(np.roll(H,-1,1)-np.roll(H,1,1))*2.2; gy=(np.roll(H,-1,0)-np.roll(H,1,0))*2.2; N=nrm(np.stack([-gx,gy,np.ones_like(H)],-1))
t=TMP+'/tex_sheet_'; Image.fromarray(np.dstack([(np.clip(C,0,1)**(1/2.2)*255+.5),AL*255]).astype(np.uint8),'RGBA').save(t+'c.png',optimize=True)
half=lambda a:np.asarray(Image.fromarray(a).resize((1024,1024),Image.LANCZOS)); Image.fromarray(half(((N*.5+.5)*255+.5).astype(np.uint8))).save(t+'n.jpg',quality=90); Image.fromarray(half((np.clip(np.dstack([np.ones_like(H),RO,TH]),0,1)*255+.5).astype(np.uint8))).save(t+'o.jpg',quality=90)
bg=np.full((S,S,3),40.); cc=np.clip(C,0,1)**(1/2.2)*255; Image.fromarray((cc*AL[...,None]+bg*(1-AL[...,None])).astype(np.uint8)).resize((1400,1400)).save(t+'view.jpg')
