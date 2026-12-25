# small plants that ride on the feet: four hand drawn fronds side by side in a 1024 sheet (root at the bottom)
from detail import *; from PIL import Image, ImageDraw; from scipy.ndimage import gaussian_filter, distance_transform_edt
S=2048; rg=np.random.default_rng(4); C=np.zeros((S,S,3)); AL=np.zeros((S,S)); H=np.zeros((S,S)); W=S//4
def layer(shapes):
    """shapes: (polygon, height value, tint)"""
    m=Image.new('L',(W,S),0); h=Image.new('F',(W,S),0); t=Image.new('F',(W,S),0); dm,dh,dt=ImageDraw.Draw(m),ImageDraw.Draw(h),ImageDraw.Draw(t)
    for p,a,b in shapes: q=[tuple(x) for x in p]; dm.polygon(q,fill=255); dh.polygon(q,fill=float(a)); dt.polygon(q,fill=float(b))
    return np.asarray(m)/255.,np.asarray(h),np.asarray(t)
def blade(x0,y0,x1,y1,w,bend=0.,n=18,tip=.0,shape=.7):
    s=np.linspace(0,1,n); a=np.array([x0,y0],float); b=np.array([x1,y1],float); d=b-a; nn=np.array([-d[1],d[0]])/max(np.hypot(*d),1e-6); c=a+d*s[:,None]+nn*(np.sin(s*np.pi/1.6)*bend)[:,None]; t=np.gradient(c,axis=0); t/=np.linalg.norm(t,axis=1,keepdims=True); m=np.stack([-t[:,1],t[:,0]],1); ww=w*np.sin(np.pi*np.clip(s*.93+.07,0,1))**shape+tip*(1-s); return np.r_[c+m*ww[:,None],(c-m*ww[:,None])[::-1]]
def fan(x,y,a,l,w,d,o):
    x1,y1=x+np.sin(a)*l,y-np.cos(a)*l; q=np.array([[np.cos(a),np.sin(a)]]); o.append((np.r_[[[x,y]]-q*w,[[x1,y1]]-q*w*.8,[[x1,y1]]+q*w*.8,[[x,y]]+q*w],.5+.05*d,rg.random()))
    if d==0: o.append((blade(x1,y1,x1+np.sin(a)*l*.5,y1-np.cos(a)*l*.5,w*2.3,shape=.5),.9,rg.random())); return
    for s in (-1,1): fan(x1,y1,a+s*(.30+.16*rg.random())*(1 if d<5 else .8),l*(.80+.1*rg.random()),w*.80,d-1,o)
def put(i,sh,ramp,vein=None):
    m,h,t=layer(sh); Y=np.linspace(1,0,S)[:,None]*np.ones((1,W)); X=np.linspace(-1,1,W)[None]*np.ones((S,1)); n=noise(np.stack([X*3,Y*10,X*0+i],-1),1.,4,seed=9+i); q=np.clip(Y+.25*n+.25*(t-.5),0,1); k=np.linspace(0,1,len(ramp)); r=np.array([lin(np.array(c)) for c in ramp]); c=np.stack([np.interp(q,k,r[:,j]) for j in range(3)],-1)*(.75+.5*t+.3*n)[...,None]; s=(slice(None),slice(i*W,(i+1)*W)); C[s]=c; AL[s]=m; H[s]=h+gaussian_filter(m,5)*.8
o=[]; fan(W/2,S-6,0,330,15,6,o); o=[(np.array(p)*V(.62,1)+V(W*.19,0),a,b) for p,a,b in o]; put(0,o,[(.45,.10,.22),(.88,.20,.28),(1,.55,.45)])
o=[]
for k in range(17): a=(k/16-.5)*1.5+rg.normal(0,.05); l=S*(.95-.42*abs(a))*rg.uniform(.75,1); o.append((blade(W/2+a*30,S-4,W/2+np.sin(a)*l*.27,S-l,rg.uniform(13,21),rg.uniform(-40,40),shape=.45,tip=4),rg.random()*.4+.4,rg.random()))
put(1,o,[(.05,.25,.27),(.10,.55,.52),(.62,.88,.66)])
o=[]
for st in (-.22,.05,.27):
    n=9
    for k in range(n): h=(k+1)/n; x=W/2+st*W*h*1.1+18*np.sin(h*6+st*9); y=S-h*S*(.9-.5*abs(st)); s=1 if k%2 else -1; l=(150-60*h); o.append((blade(x,y,x+s*l*.62,y-l*.8,42*(1.1-.4*h),shape=.42),.4+.5*rg.random(),rg.random()))
    p=[(W/2+st*W*h*1.1+18*np.sin(h*6+st*9),S-h*S*(.9-.5*abs(st))) for h in np.linspace(0,1,30)]; p=np.array(p); o.append((np.r_[p-[6,0],(p+[6,0])[::-1]],1.,.2))
put(2,o,[(.30,.28,.08),(.85,.60,.12),(1,.84,.35)])
o=[]; n=26
for k in range(n):
    h=(k+1.)/n; x=W/2+26*np.sin(h*2.6); y=S-h*S*.96; l=W*.46*np.sin(np.pi*np.clip(h*.86+.12,0,1))**.8
    for s in (-1,1): o.append((blade(x,y,x+s*l,y-l*.55,19,s*14,shape=.4),.4+.4*rg.random(),rg.random()))
p=np.array([(W/2+26*np.sin(h*2.6),S-h*S*.96) for h in np.linspace(0,1,40)]); o.append((np.r_[p-[7,0],(p+[7,0])[::-1]],1.,.1)); put(3,o,[(.08,.22,.14),(.22,.50,.20),(.72,.80,.35)])
i=distance_transform_edt(AL<.5,return_distances=False,return_indices=True); C=np.where((AL<.5)[...,None],C[i[0],i[1]],C); H=gaussian_filter(H,2.5); gx=(np.roll(H,-1,1)-np.roll(H,1,1))*5; gy=(np.roll(H,-1,0)-np.roll(H,1,0))*5; N=nrm(np.stack([-gx,gy,np.ones_like(H)],-1))
b=lambda a:np.asarray(Image.fromarray(a).resize((1024,1024),Image.LANCZOS)); c=b((np.clip(C,0,1)**(1/2.2)*255).astype(np.uint8)); a=b((AL*255).astype(np.uint8)); t=TMP+'/tex_plant_'; Image.fromarray(np.dstack([c,a]),'RGBA').save(t+'c.png',optimize=True); Image.fromarray(b(((N*.5+.5)*255).astype(np.uint8))).save(t+'n.jpg',quality=90); Image.fromarray(b(np.dstack([np.full((S,S),235),np.full((S,S),150),np.full((S,S),190)]).astype(np.uint8))).resize((256,256)).save(t+'o.jpg',quality=90)
bg=40; Image.fromarray((c*(a[...,None]/255.)+bg*(1-a[...,None]/255.)).astype(np.uint8)).save(t+'view.jpg')
