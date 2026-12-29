"""python -B prep/cases/make_cuts.py [name ...]   Cuts the drawn carvings (assets_cases/carve_NAME.npy) the way a gouge does and saves assets_cases/cut_NAME.npy.
Same size, same channels: height in mm, polished high place, dirt. Flat tops, steep walls, one flat hollow per stroke with a ridge to the next, V-cuts, uneven ground."""
import sys; sys.path[:0]=['.']
import numpy as np,cv2
cv2.setNumThreads(1)
import by_hand as old
G=lambda a,s: cv2.GaussianBlur(a.astype(np.float32),(0,0),s)
step=lambda x,a,b: (lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def noise(g,shape,mm):
    n=g.standard_normal((int(shape[0]/mm)+4,int(shape[1]/mm)+4)).astype(np.float32); return cv2.resize(n,(shape[1],shape[0]),interpolation=cv2.INTER_CUBIC)
def strokes(z,where,angle,wide,long,hollow,g,keep,sway=.16):
    """Cover the area with overlapping strokes. Each pixel belongs to the nearest stroke, measured along and across it. A stroke is a plane with a shallow hollow."""
    h,w=z.shape; s=max(4.,(wide*long)**.5*.8); rows,cols=int(h/s)+4,int(w/s)+4
    cy=((np.arange(rows)[:,None]-1.5+g.uniform(0,1,(rows,cols)))*s).ravel(); cx=((np.arange(cols)[None]-1.5+g.uniform(0,1,(rows,cols)))*s).ravel()
    iy,ix=np.clip(cy,0,h-1).astype(int),np.clip(cx,0,w-1).astype(int); a=angle[iy,ix]+g.normal(0,sway,len(cy)); W=wide*g.uniform(.75,1.35,len(cy)); Lg=long*g.uniform(.7,1.4,len(cy)); deep=hollow*g.uniform(.5,1.5,len(cy))
    y,x=np.mgrid[0:h,0:w].astype(np.float32); by,bx=(y/s+1.5).astype(int),(x/s+1.5).astype(int); best=np.full(z.shape,1e9,np.float32); who=np.zeros(z.shape,np.int32); across=np.zeros(z.shape,np.float32)
    reach=int(np.ceil(long/s))+1; reach=min(reach,4)
    for i in range(-reach,reach+1):
        for j in range(-reach,reach+1):
            k=np.clip(by+i,0,rows-1)*cols+np.clip(bx+j,0,cols-1); dx,dy=x-cx[k],y-cy[k]; c,q=np.cos(a[k]),np.sin(a[k]); u,v=(dx*c+dy*q)/Lg[k],(-dx*q+dy*c)/W[k]
            d=u*u+v*v; m=d<best; best[m]=d[m]; who[m]=k[m]; across[m]=v[m]
    lab=np.where(where,who,0); n=len(cy); f=where.ravel(); l=who.ravel()[f]; X=(x-cx[who]).ravel()[f].astype(np.float64); Y=(y-cy[who]).ravel()[f].astype(np.float64); Z=z.ravel()[f].astype(np.float64); B=lambda v: np.bincount(l,v,n)
    M=np.stack([np.stack([B(X*0+1),B(X),B(Y)],-1),np.stack([B(X),B(X*X)+30,B(X*Y)],-1),np.stack([B(Y),B(X*Y),B(Y*Y)+30],-1)],-2); M[:,0,0]+=1e-3; P=np.linalg.solve(M,np.stack([B(Z),B(X*Z),B(Y*Z)],-1)[...,None])[...,0]
    p=P[who]; flat=p[...,0]+p[...,1]*(x-cx[who])+p[...,2]*(y-cy[who])+g.normal(0,.30*hollow,n)[who]+deep[who]*(np.clip(across*2,-1,1)**2-.45)
    return np.where(where,z+(flat-z)*keep,z).astype(np.float32),who
def cut(name):
    H=np.array(np.load(f'assets_cases/carve_{name}.npy'),np.float32); H=old.by_hand(H,name); z=H[...,0]; h,w=z.shape; g=np.random.default_rng(len(name)*31+h)
    linen=name.startswith('linen'); small=h<100; k=.62 if small else 1.
    if linen:
        a=np.full(z.shape,np.pi/2,np.float32); z=z+np.clip(1.3*(z-G(z,3.)),-1.6,1.6); z,_=strokes(z,np.ones(z.shape,bool),a,6,70,.45,g,.42,.012); z+=.45*noise(g,z.shape,60)+.8*noise(g,(h,w),130); up=z>3; d=cv2.distanceTransform(up.astype(np.uint8),cv2.DIST_L2,5); out=np.zeros_like(z)
    else:
        up=G(z,.6)>(1.5 if small else 1.7); d=cv2.distanceTransform(up.astype(np.uint8),cv2.DIST_L2,5); o=cv2.distanceTransform((~up).astype(np.uint8),cv2.DIST_L2,5)
        # Take the round shoulder off: the drawing falls to the edge like 1-exp(-d/2.6). A chisel leaves the top flat right up to the wall.
        full=np.minimum(z/(1-np.exp(-(d+.6)/2.4)),cv2.dilate(z,np.ones((9,9),np.uint8))); top=np.where(up,full,0)
        # Strokes shape the broad surface. Veins, flutes and petals are cut into it afterwards, so they stay straight and sharp.
        e=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(int((33 if name=='roundel' else 17)*k)|1,)*2); env=np.where(up,cv2.morphologyEx(np.where(up,full,cv2.dilate(top,e)).astype(np.float32),cv2.MORPH_CLOSE,e),0)
        groove=np.where(up,env-full,0); groove=np.clip(groove-.25,0,4)*1.25
        body=np.where(up,env*.5+.5*np.quantile(top[up],.80),0)*(1+.15*noise(g,z.shape,70)+.05*noise(g,z.shape,20))
        gy,gx=np.gradient(G(np.minimum(d,14),2.)); ang=np.arctan2(gy,gx); broad=G(d,6)
        thin=broad<3.2*k; ang=np.where(thin,ang+np.pi/2,ang+.40); wide_=step(broad,3.*k,5.*k)
        # A leaf falls from its rib to its edge, and each stroke leaves a hollow in it.
        body,_=strokes(body-1.6*np.clip(1-d/(11*k),0,1)*wide_,up,ang,11*k,26*k,(.7 if name=='roundel' else 1.05)*k,g,.94)
        body=body-groove
        ground=-.9*np.exp(-o/3.5)+.75*noise(g,z.shape,48)+.25*noise(g,z.shape,17)
        ground,_=strokes(ground,~up,np.full(z.shape,np.pi/2 if h>w*.6 else 0.,np.float32)+.13*noise(g,z.shape,90),17*k,46*k,.75*k,g,.93)
        # A stop cut round the pattern went too deep here and there.
        ground-=.9*np.exp(-((o-1.2)/.9)**2)*step(noise(g,z.shape,26),.1,.9)
        z=np.where(up,np.maximum(body,np.where(groove>1.5,.9,1.8)),ground)
    # Corners that broke off along the grain, long ago.
    tall=np.argwhere(up&(d<3)); chip=np.zeros(z.shape,np.float32); y,x=np.mgrid[0:h,0:w]; grain=h>w*.6
    for cy,cx in tall[g.integers(0,len(tall),max(2,z.size//38000))]:
        r,l=g.uniform(4,8)*k**.5,g.uniform(1.4,2.8); u,v=((x-cx)/r,(y-cy)/(r*l)) if grain else ((x-cx)/(r*l),(y-cy)/r); m=(np.hypot(u,v)<1)&(z>1.5); face=z[cy,cx]*.35+.10*((x-cx)*g.uniform(-1,1)+(y-cy)*g.uniform(-1,1)); m&=z>face; z=np.where(m,face,z); chip=np.maximum(chip,m)
    z=z.astype(np.float32)
    # Polish: only ridges and corners of the top that stand out, and only where hands get to. Dirt: the ground, the foot of each wall, the bottom of each cut.
    ridge=np.clip((z-G(z,3.5*k)-.15)/.9,0,1); hand=step(noise(g,z.shape,85)+.35*noise(g,z.shape,30),-.25,.75)
    if h>800: hand=np.maximum(hand*.75,step(y/h,.35,.85)*step(noise(g,z.shape,60),-1.,.6))
    wear=np.clip(ridge*(.15+.85*hand)*up+.10*up*hand,0,1)*(1-chip)+.25*chip
    hole=np.clip((G(z,5*k)-z-.2)/1.8,0,1); foot=np.zeros_like(z) if linen else np.exp(-o/4.)*(~up); patch=.5+.5*step(noise(g,z.shape,40),-.8,.9)
    dirt=np.clip(np.maximum(hole*(.55+.45*patch),0 if linen else (~up)*(.40+.25*patch)+foot*.55),0,1)*(1-.6*chip)
    out=np.stack([z,wear,dirt],-1); np.save(f'assets_cases/cut_{name}.npy',out.astype(np.float16)); print(name,out.shape,'height %.1f to %.1f mm, raised %.0f%%, polish mean %.2f, dirt mean %.2f'%(z.min(),z.max(),100*up.mean(),wear.mean(),dirt.mean()),flush=True)
if __name__=='__main__':
    for n in sys.argv[1:] or ('arch','lozenge','scrolls','strap','roundel','linen','linen_low','guilloche','lunette','vine'): cut(n)
