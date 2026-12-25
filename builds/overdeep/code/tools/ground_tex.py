# Packs the scanned ground materials into recoloured layers. a: albedo rgb + height, b: normal xy, roughness, ao
import numpy as np, os, colorsys
from PIL import Image
r=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'); T=os.path.join(r,'dl','ph','tex'); out=os.path.join(r,'app','public','assets','world'); S=1024
def L(n,k):
    for e in('.jpg','.png'):
        p=os.path.join(T,f'{n}_{k}{e}')
        if os.path.exists(p):
            im=Image.open(p); im=im.convert('RGB') if im.mode not in('I;16','I') else im
            a=np.asarray(im.resize((S,S),Image.LANCZOS) if im.mode=='RGB' else Image.fromarray((np.asarray(im)/257).astype(np.uint8)).convert('RGB').resize((S,S),Image.LANCZOS),float)/255
            return a
def hsv(a):
    mx=a.max(-1);mn=a.min(-1);d=mx-mn+1e-9;r_,g,b=a[...,0],a[...,1],a[...,2]
    h=np.where(mx==r_,((g-b)/d)%6,np.where(mx==g,(b-r_)/d+2,(r_-g)/d+4))/6; return h,d/(mx+1e-9),mx
def rgb(h,s,v):
    i=np.floor(h*6)%6;f=h*6-np.floor(h*6);p=v*(1-s);q=v*(1-f*s);t=v*(1-(1-f)*s)
    o=np.zeros(h.shape+(3,)); 
    for k,c in enumerate([(v,t,p),(q,v,p),(p,v,t),(p,q,v),(t,p,v),(v,p,q)]): 
        m=i==k
        for j in range(3): o[...,j][m]=c[j][m]
    return o
lum=lambda a:(a*[.3,.6,.1]).sum(-1)
def litter(a):  # fallen crimson, magenta and gold leaves on dark soil
    h,s,v=hsv(a); k=np.clip((s-.18)/.4,0,1); hue=np.interp(h,[0,.05,.09,.13,.2,1],[.955,.975,1.0,1.035,1.075,.97])%1
    c=rgb(hue,np.clip(s*1.05+.12,0,.82),np.clip(v**1.1*.95,0,1)); d=a*[.75,.6,.72]; return c*k[...,None]+d*(1-k[...,None])
def moss(a):
    l=lum(a); l=np.clip((l-.05)*1.5,0,1); lo=np.array([.03,.10,.09]);mi=np.array([.13,.34,.22]);hi=np.array([.72,.70,.26]); t=l[...,None]; return np.where(t<.5,lo+(mi-lo)*t*2,mi+(hi-mi)*(t*2-1))
def tint(lo,hi,g=1.):
    lo,hi=np.array(lo),np.array(hi)
    def f(a): l=lum(a); l=np.clip((l-np.percentile(l,1))/(np.percentile(l,99)-np.percentile(l,1)),0,1)**g; c=lo+(hi-lo)*l[...,None]; return c*.8+a*.2
    return f
layers=[('leaves_forest_ground',litter),('forest_ground_04',moss),('coral_mud_01',tint([.045,.03,.045],[.30,.20,.22],1.1)),('cliff_side',tint([.07,.07,.10],[.62,.55,.56],1.0)),('coral_gravel',tint([.20,.11,.10],[.90,.70,.60],1.0)),('marble_cliff_03',tint([.10,.12,.15],[.80,.74,.72],1.0))]
A=[];B=[]
for n,f in layers:
    a=np.clip(f(L(n,'diffuse')),0,1); hgt=L(n,'displacement'); hgt=hgt[...,0] if hgt is not None else lum(a); hgt=(hgt-hgt.min())/(np.ptp(hgt)+1e-6); nn=L(n,'nor_gl'); arm=L(n,'arm')
    A.append(np.dstack([a,hgt])); B.append(np.dstack([nn[...,0],nn[...,1],arm[...,1],arm[...,0]])); print(n,a.mean((0,1)).round(2),'rough',arm[...,1].mean().round(2))
sv=lambda x,n:Image.fromarray((np.concatenate(x,0)*255).round().astype(np.uint8),'RGBA').save(os.path.join(out,n))
sv(A,'ground_a.png');sv(B,'ground_b.png')
Image.fromarray((np.concatenate([x[::4,::4,:3] for x in A],1)*255).astype(np.uint8)).save(os.path.join(r,'temp','ground_layers.png'))
# terrain normal + ambient occlusion from the height field
import json; j=json.load(open(os.path.join(out,'world.json'))); g=np.fromfile(os.path.join(out,'ground.bin'),'<u2').reshape(j['h'],j['w'])/65535*(j['ymax']-j['ymin'])+j['ymin']
from scipy.ndimage import gaussian_filter
gy,gx=np.gradient(g,j['res']); n=np.stack([-gx,np.ones_like(g),gy],-1); n/=np.linalg.norm(n,axis=-1,keepdims=True)
ao=np.ones_like(g)
for s,w in((3,.05),(10,.03),(28,.014)): ao*=np.clip(1-np.clip(gaussian_filter(g,s)-g,0,None)*w*2.2,.25,1)
np.dstack([n[...,0]*.5+.5,n[...,2]*.5+.5,ao,np.ones_like(g)]).__mul__(255).round().astype(np.uint8).tofile(os.path.join(out,'norm.bin'))
