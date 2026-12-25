# Grows the planet's own flora: mantle trees, kelp, sea fans, tube sponges, maze coral, lantern stalks. Output: flora/reef.bin + reef.json + textures
import numpy as np, os, json, sys
from PIL import Image
from scipy.ndimage import gaussian_filter, label, binary_opening, binary_dilation
r=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'); out=os.path.join(r,'app','public','assets','flora'); q=lambda x:(np.clip(x,0,1)*255).round().astype(np.uint8)
buf=[];meta={};off=0
def put(a):
    global off
    b=a.tobytes(); o=off; buf.append(b); off+=len(b); return o
class M:
    def __init__(s): s.p=[];s.n=[];s.t=[];s.c=[];s.i=[];s.k=0
    def add(s,p,n,t,c,i): s.p.append(p);s.n.append(n);s.t.append(t);s.c.append(np.broadcast_to(c,(len(p),4)));s.i.append(np.asarray(i,np.uint32).ravel()+s.k);s.k+=len(p)
    def out(s):
        p,n,t,c,i=[np.concatenate(x) for x in(s.p,s.n,s.t,s.c,s.i)]; n=n/(np.linalg.norm(n,axis=1,keepdims=True)+1e-9)
        v=np.zeros(len(p),np.dtype([('f','<f4',8),('c','u1',4)])); v['f']=np.concatenate([p,n,t],1); v['c']=q(c); return dict(v=put(v),nv=len(p),i=put(i.astype('<u4')),ni=len(i))
def grid(nu,nv,wrap=False):
    a=np.arange(nu*nv).reshape(nu,nv); b=np.roll(a,-1,1) if wrap else None
    if wrap: A,B,C,D=a[:-1],b[:-1],a[1:],b[1:]
    else: A,B,C,D=a[:-1,:-1],a[:-1,1:],a[1:,:-1],a[1:,1:]
    return np.stack([A,C,B,B,C,D],-1).reshape(-1)
def frames(P):
    T=np.gradient(P,axis=0); T/=np.linalg.norm(T,axis=1,keepdims=True)+1e-9; u=np.cross(T[0],[0.3,0,1.]); u/=np.linalg.norm(u); U=[]
    for t in T: u=u-t*u.dot(t); u/=np.linalg.norm(u)+1e-9; U.append(u)
    U=np.array(U); return T,U,np.cross(T,U)
def outward(X,N,I): # wind every triangle so that its front faces along the normals
    X=X.reshape(-1,3);N=N.reshape(-1,3);T=I.reshape(-1,3); f=np.cross(X[T[:,1]]-X[T[:,0]],X[T[:,2]]-X[T[:,0]]); return (T if (f*N[T[:,0]]).sum()>0 else T[:,::-1]).ravel()
def tube(m,P,R,seg,uvs,col,rad=None):
    T,U,V=frames(P); a=np.linspace(0,2*np.pi,seg+1); L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]
    d=U[:,None]*np.cos(a)[None,:,None]+V[:,None]*np.sin(a)[None,:,None]; RR=R[:,None]*(np.ones((1,seg+1)) if rad is None else rad(L[:,None],a[None]))
    X=P[:,None]+d*RR[...,None]; du=np.gradient(X,axis=1); dv=np.gradient(X,axis=0); n=np.cross(dv,du); n*=np.sign((n*d).sum(-1,keepdims=True)+1e-9)
    uv=np.stack([np.broadcast_to(a/(2*np.pi)*max(1,round(R.max()*2*np.pi/uvs)),RR.shape),np.broadcast_to(L[:,None]/uvs,RR.shape)],-1)
    c=np.asarray(col)*np.ones((len(P),4)) if np.ndim(col)<2 else col; I=outward(X,n,grid(len(P),seg+1)); m.add(X.reshape(-1,3),n.reshape(-1,3),uv.reshape(-1,2),np.repeat(c,seg+1,0),I)
def bez(a,b,c,d,n): t=np.linspace(0,1,n)[:,None]; return a*(1-t)**3+3*b*t*(1-t)**2+3*c*t*t*(1-t)+d*t**3
# ---------- canopy cluster atlas from the scanned leaves
def sprites(n,boxes,th=.35):
    a=np.asarray(Image.open(os.path.join(out,n+'_a.png')),np.float32)/255; b=np.asarray(Image.open(os.path.join(out,n+'_b.png')),np.float32)/255; o=[]
    for (x0,y0,x1,y1,ang) in boxes:
        s=slice(int(y0*1024),int(y1*1024)),slice(int(x0*1024),int(x1*1024)); c=a[s].copy(); lb,k=label(binary_dilation(c[...,3]>.5,iterations=2)); big=binary_dilation(lb==1+np.argmax(np.bincount(lb.ravel())[1:]),iterations=4); c[...,3]*=big; ys,xs=np.where(big); t=slice(ys.min(),ys.max()+1),slice(xs.min(),xs.max()+1); o.append((c[t],b[s][t],ang))
    return o
def cluster(sp,seed,count,scale,twig):
    S=1024; g=np.random.default_rng(seed); C=np.zeros((S,S,3),np.float32); A=np.zeros((S,S),np.float32); N=np.zeros((S,S,2),np.float32)+.5; Rr=np.full((S,S),.6,np.float32); D=np.zeros((S,S),np.float32)
    tips=[]
    for k in range(count): # leaves arranged around branching twigs, outer ones drawn first
        a=g.random()*2*np.pi; d=.43*np.sqrt(g.random())*(1 if k<count*.75 else .55); tips.append((d,a))
    tips.sort(key=lambda x:-x[0]+g.random()*.12)
    for j,(d,a) in enumerate(tips):
        cx,cy=.5+d*np.cos(a),.5+d*np.sin(a); ca,cb,ba=sp[g.integers(len(sp))]; sc=scale*(.75+.5*g.random()); ang=np.degrees(a)+90+ba+g.normal()*24
        im=Image.fromarray(q(ca),'RGBA'); w=max(8,int(im.width*sc)); h=max(8,int(im.height*sc)); im=im.resize((w,h),Image.LANCZOS).rotate(-ang,expand=True,resample=Image.BICUBIC); nb=Image.fromarray(q(cb),'RGBA').resize((w,h),Image.LANCZOS).rotate(-ang,expand=True,resample=Image.BICUBIC)
        W,H=im.size; x=int(cx*S-W/2);y=int(cy*S-H/2); x0,y0,x1,y1=max(x,0),max(y,0),min(x+W,S),min(y+H,S)
        if x1<=x0 or y1<=y0: continue
        s=slice(y0,y1),slice(x0,x1); t=slice(y0-y,y1-y),slice(x0-x,x1-x); f=np.asarray(im,np.float32)[t]/255; nn=np.asarray(nb,np.float32)[t]/255; al=np.clip((f[...,3]-.4)*4,0,1)
        sh=gaussian_filter(al,7)*.5; C[s]*=(1-sh[...,None]*(1-al[...,None])) # contact shadow on the leaves below
        tone=(.62+.5*j/len(tips))*(.85+.3*g.random()); C[s]=C[s]*(1-al[...,None])+f[...,:3]*tone*al[...,None]
        th=np.radians(-ang); nx,ny=nn[...,0]*2-1,nn[...,1]*2-1; tilt=g.normal(size=2)*.28; nx,ny=nx*np.cos(th)-ny*np.sin(th)+tilt[0],nx*np.sin(th)+ny*np.cos(th)+tilt[1]
        N[s]=N[s]*(1-al[...,None])+np.stack([nx,ny],-1)*.5*al[...,None]+.5*al[...,None]; Rr[s]=Rr[s]*(1-al)+nn[...,2]*al; A[s]=np.maximum(A[s],al); D[s]=D[s]*(1-al)+(.45+.55*j/len(tips))*al
    if (A<.5).any():
        from scipy.ndimage import distance_transform_edt; ix=distance_transform_edt(A<.5,return_distances=False,return_indices=True); C=C[ix[0],ix[1]]
    return np.dstack([C,A]),np.dstack([N,Rr,np.maximum(D,.02)])
def atlas():
    pa=sprites('pachira_aquatica_01_leaves',[(.03,.03,.42,.51,0),(.48,.03,.92,.50,0),(.03,.47,.42,.97,0),(.50,.42,.90,.95,0)])
    ne=sprites('anthurium_botany_01',[(.04,.03,.46,.23,90),(.47,.0,1,.25,90),(.21,.32,.64,.52,90),(.75,.42,.96,.96,0),(.0,.47,.68,.74,90),(.1,.72,.72,.96,90)])
    for c_,_,_ in ne: c_[...,1]=np.clip(c_[...,1]*1.35+c_[...,0]*.14,0,1); c_[...,2]*=.75
    go=sprites('shrub_02',[(.16,.28,.32,.80,0),(.47,.36,.68,.80,0),(.74,.01,.84,.40,0),(.70,.36,.82,.74,0),(.85,.37,1,.77,0)])
    ma=sprites('shrub_03',[(.04,.03,.24,.30,0),(.27,.11,.48,.36,0),(.02,.31,.28,.62,0),(.45,.36,.62,.56,0),(.43,.58,.76,.93,0),(.03,.68,.22,.94,0)])
    cs=[cluster(pa,1,72,.42,0),cluster(ne,2,110,.42,0),cluster(go,3,210,.40,0),cluster(ma,4,105,.55,0)]
    A=np.concatenate([np.concatenate([cs[0][0],cs[1][0]],1),np.concatenate([cs[2][0],cs[3][0]],1)],0);B=np.concatenate([np.concatenate([cs[0][1],cs[1][1]],1),np.concatenate([cs[2][1],cs[3][1]],1)],0)
    Image.fromarray(q(A),'RGBA').save(os.path.join(out,'canopy_a.png')); Image.fromarray(q(B),'RGBA').save(os.path.join(out,'canopy_b.png')); return A
CELL=[(0,0),(1,0),(0,1),(1,1)]
def card(m,c,ax,ay,size,cell,col,cen,bend=.18):
    n=3; u=np.linspace(-1,1,n); U,V=np.meshgrid(u,u); nz=np.cross(ax,ay); P=c+(U[...,None]*ax+V[...,None]*ay)*size/2-(U**2+V**2)[...,None]*nz*size*bend*.5
    out_=P-cen; out_=out_/(np.linalg.norm(out_,axis=-1,keepdims=True)+1e-6); nn=nz*.62+out_*.55+np.array([0,.35,0]); x,y=CELL[cell]; e=.008
    uv=np.stack([(x+e+(U*.5+.5)*(1-2*e))*.5,(y+e+(V*.5+.5)*(1-2*e))*.5],-1); m.add(P.reshape(-1,3),nn.reshape(-1,3),uv.reshape(-1,2),col,grid(n,n))
def mantle(seed,H,R,cell,tiers,spread):
    """A trunk with twisting buttress fins and wide flat crowns, like table coral grown to forty metres."""
    g=np.random.default_rng(seed); K=g.integers(6,9); ph=np.sort(g.random(K)*2*np.pi); am=.7+.8*g.random(K); tw=g.normal()*.10; lean=g.normal(size=2)*H*.035; res=[]
    bend=lambda t:np.stack([lean[0]*t**2+np.sin(t*3.1+seed)*.35,t*H,lean[1]*t**2+np.cos(t*2.7+seed)*.35],-1)
    limbs=[] # shared between detail levels
    for ti,(h,rad,nl) in enumerate(tiers):
        a0=g.random()*6.28
        for k in range(nl):
            a=a0+k/nl*6.283+g.normal()*.18; L=rad*spread*(.78+.35*g.random()); d=np.array([np.cos(a),0,np.sin(a)]); s=bend(np.array([h-.07-.03*g.random()]))[0]; e=np.array([s[0],h*H,s[2]])+d*L+np.array([0,g.normal()*.7+ .8,0]); side=np.array([-d[2],0,d[0]])*g.normal()*L*.14
            P=bez(s,s+d*L*.22+np.array([0,H*.075,0]),e-d*L*.45+side+np.array([0,.6,0]),e,10); limbs.append((P,R*.30*(rad/12)**.5*(1-.1*ti),ti,L,a))
    subs=[]
    for P,rr,ti,L,a in limbs:
        nb=g.integers(5,8)
        for b in range(nb):
            t=.30+.68*(b+.5)/nb; i=int(t*9); s=P[i]; f=P[min(i+1,9)]-P[max(i-1,0)]; f/=np.linalg.norm(f); sd=(-1)**b; dirn=f*.62+np.cross(f,[0,1,0])*sd*(.75+.3*g.random())+np.array([0,.12+.12*g.random(),0]); dirn/=np.linalg.norm(dirn); l=L*(.46-.22*t)*(.8+.5*g.random())
            e=s+dirn*l; subs.append((bez(s,s+dirn*l*.35+np.array([0,.25,0]),e-dirn*l*.3,e,5),rr*.34*(1.1-t*.6),ti))
        subs.append((P[7:],rr*.35,ti))
    tips=[]
    for P,rr,ti in subs:
        for s in (.35,.62,.86,1.): i=s*(len(P)-1); k=int(min(i,len(P)-2)); tips.append((P[k]+(P[k+1]-P[k])*(i-k),ti))
    for lod in range(3):
        bark,leaf=M(),M(); ns=[44,18,8][lod]; nh=[40,14,5][lod]; t=np.linspace(-.03,1,nh)**1.0; t=np.sign(t)*np.abs(t)**1.35; P=bend(t); P[:,1]=t*H
        def rad(Lh,a):
            h=np.maximum(Lh+t[0]*H,0); x=np.ones(np.broadcast_shapes(Lh.shape,a.shape))
            for p_,A_ in zip(ph,am): c=np.cos(a-p_-tw*h); x=x+A_*np.exp(-h/(3.1*R/1.4))*np.clip(c,0,1)**9*2.1+.10*A_*np.exp(-h/16)*np.clip(c,0,1)**4
            return x+.045*np.sin(5*a+h*.35+seed)*np.exp(-h/40)+.02*np.sin(11*a-h*.6)
        ta=np.linspace(0,1,nh); base=R*(1-.62*np.clip(t,0,1)**.8); col=np.ones((nh,4)); col[:,0]=.55+.45*np.clip(t*7,0,1); col[:,1]=np.clip(t,0,1)*.08; col[:,2]=g.random() if 0 else .5; tube(bark,P,base,ns,2.6,col,rad)
        for LP,rr,ti,L,a in limbs:
            n=len(LP); LP2=LP if lod==0 else LP[::3] if lod==1 else LP[[0,5,9]]; k=np.linspace(0,1,len(LP2)); tube(bark,LP2,rr*(1.25-.95*k),[9,6,3][lod],1.3,np.stack([.75+.0*k,.06+.10*k,.5+0*k,1+0*k],-1))
        if lod<2:
            for SP,rr,ti in subs: SP2=SP if lod==0 else SP[[0,-1]]; k=np.linspace(0,1,len(SP2)); tube(bark,SP2,np.maximum(rr*(1-.8*k),.02),[5,3][lod],.9,np.stack([.8+0*k,.12+.12*k,.5+0*k,1+0*k],-1))
        g2=np.random.default_rng(seed+50)
        step=[1,3,9][lod]; sz=[2.25,3.7,6.6][lod]*(spread**.5)
        for j,(c,ti) in enumerate(tips):
            for w in range(2 if lod==0 else 1):
                x=g2.random(6); 
                if j%step: continue
                cen=np.array([0,tiers[ti][0]*H-6,0]); up=np.array([(x[0]-.5)*.85,1.0,(x[1]-.5)*.85]); up/=np.linalg.norm(up); a=x[2]*6.283; ax=np.array([np.cos(a),0,np.sin(a)]); ax-=up*ax.dot(up); ax/=np.linalg.norm(ax); ay=np.cross(up,ax)
                p=c+np.array([(x[3]-.5)*1.5,(x[4]-.35)*.9+w*.45,(x[5]-.5)*1.5]); d=np.hypot(p[0],p[2])/(tiers[ti][1]*spread); ao=.52+.48*np.clip(d*.8+w*.25+(.2 if ti==len(tiers)-1 else 0),0,1); card(leaf,p,ax,-ay,sz*(.8+.45*x[3]),cell,(ao,.35+.4*np.clip(d,0,1),x[0],1),cen)
        res.append((bark.out(),leaf.out()))
    tri=[(a['ni']//3,b['ni']//3) for a,b in res]; return dict(size=[tiers[0][1]*2*spread,H,tiers[0][1]*2*spread],R=float(R),parts=[dict(m='bark',lods=[a for a,_ in res]),dict(m='canopy',lods=[b for _,b in res])]),tri
# ---------- procedural leaf textures: kelp blade and banded sea fan
def tex_kelp():
    H,W=1024,256; y,x=np.mgrid[0:H,0:W]/np.array([H,W])[:,None,None]; g=np.random.default_rng(2); nz=gaussian_filter(g.normal(size=(H,W)),(26,9),mode='wrap'); nz/=nz.std(); e=.44*np.sin(np.pi*np.clip(y*.96+.02,0,1))**.62*(1+.045*np.sin(y*52+nz)+.03*np.sin(y*131)+.03*nz); d=np.abs(x-.5); al=np.clip((e-d)*60,0,1)
    vein=np.exp(-(d/.018)**2)+.35*np.clip(np.sin((y*70-d*46)*2*np.pi*.5)-.72,0,1)*2.4; spot=np.clip(gaussian_filter(g.normal(size=(H,W)),5)*12-.9,0,1); t=np.clip(.55+.18*nz-d*.7+.25*y,0,1)[...,None]
    c=np.array([.055,.060,.018])*(1-t)+np.array([.62,.33,.06])*t; c=c*(1-.35*vein[...,None].clip(0,1))+np.array([.95,.80,.36])*vein[...,None].clip(0,1)*.3; c=c*(1-spot[...,None]*.5); c=np.clip(c,0,1)**(1/2.2)
    hh=nz*.35+vein*2.2; gy,gx=np.gradient(gaussian_filter(hh,1.2)); Image.fromarray(q(np.dstack([c,al])),'RGBA').save(os.path.join(out,'kelp_a.png')); Image.fromarray(q(np.dstack([.5-gx*1.6,.5+gy*1.6,.28+.12*np.clip(nz*.5+.5,0,1),np.full((H,W),.9)])),'RGBA').save(os.path.join(out,'kelp_b.png'))
def tex_fan():
    # spines radiate from the bottom centre, a banded membrane hangs between them, edges are torn
    S=1024; y,x=np.mgrid[0:S,0:S]/S; g=np.random.default_rng(8); X=(x-.5)*2; Y=1.02-y; R=np.hypot(X,Y); a=np.arctan2(X,Y); n=15; am=1.18; k=(a/am*.5+.5)*n; f=np.abs(k-np.floor(k)-.5)*2 # 1 at spine
    nz=gaussian_filter(g.normal(size=(S,S)),14); nz/=nz.std(); nf=gaussian_filter(g.normal(size=(S,S)),2.5); nf/=nf.std(); ln=.80+.16*np.sin(np.arange(n+2)*2.3)+.08*g.normal(size=n+2); L=ln[np.clip(np.round(k).astype(int),0,n)]*(1-.28*np.abs(a/am)**2)
    mem=L*(.95-.17*(1-f)**1.7)+.018*nz+.008*nf; spine=np.clip((f-(1-.05/np.maximum(R,.06)*.32))*30,0,1)*(R<L+.05); inside=np.clip((mem-R)*70,0,1)*(np.abs(a)<am); hole=np.clip((nz-1.9)*3,0,1)*(R>.35); al=np.maximum(inside*(1-hole),spine*(np.abs(a)<am*1.02)); al*=(R>.02)
    b=np.sin(R*R*46+R*22+nz*.38+np.sin(k*1.1)*.5)+.35*np.clip(R*1.5-.4,0,1); band=1/(1+np.exp(-b*4)); cr=np.array([.42,.008,.02]);cm=np.array([.88,.36,.17])*(1-R[...,None])+np.array([.95,.62,.42])*R[...,None];wine=np.array([.13,.004,.02]); c=cr*band[...,None]+cm*(1-band[...,None]); edge=np.clip(1-np.abs(b)*3.2,0,1)[...,None]; c=c*(1-edge*.75)+wine*edge*.75
    ve=np.clip(np.sin(k*2*np.pi*3+nz*1.1)*np.sin(R*90+k*9)-.55,0,1)[...,None]; c=c*(1-ve*.5); c=c*(.75+.35*np.clip(nf*.3+.5,0,1)[...,None])*(1.15-.45*(1-f)[...,None]*0); c=c*(1-spine[...,None])+(np.array([.40,.02,.03])*band[...,None]+np.array([.9,.72,.55])*(1-band[...,None]))*spine[...,None]
    c=np.clip(c*(.55+.6*np.clip(R*1.6,0,1)[...,None]),0,1)**(1/2.2); h=spine*3+.4*nf*.3+f*1.2; gy,gx=np.gradient(gaussian_filter(h,1.5))
    Image.fromarray(q(np.dstack([c,al])),'RGBA').save(os.path.join(out,'fan_a.png')); Image.fromarray(q(np.dstack([.5-gx*2.2,.5+gy*2.2,np.full((S,S),.36),np.clip(.55+.45*inside,0.02,1)])),'RGBA').save(os.path.join(out,'fan_b.png')); return c*al[...,None]
def maze(): # labyrinth coral skin by reaction diffusion
    n=512; g=np.random.default_rng(4); U=np.ones((n,n),np.float32);V=(g.random((n,n))<.12).astype(np.float32)*.6; V=gaussian_filter(V,1.5,mode='wrap'); lap=lambda a:np.roll(a,1,0)+np.roll(a,-1,0)+np.roll(a,1,1)+np.roll(a,-1,1)-4*a
    for i in range(3600): uv=U*V*V; U+=.16*lap(U)-uv+.0370*(1-U); V+=.08*lap(V)+uv-(.0370+.0600)*V
    v=V/V.max(); v=np.asarray(Image.fromarray(q(np.clip(v*1.5,0,1))).resize((1024,1024),Image.BICUBIC),np.float32)/255; g2=gaussian_filter(np.random.default_rng(1).normal(size=(1024,1024)),1.3,mode='wrap'); g2/=g2.std(); h=v*7+g2*.35; gy,gx=np.gradient(gaussian_filter(h,1.2,mode='wrap')); t=v[...,None]
    c=np.array([.035,.10,.14])*(1-t)+np.array([.70,.36,.42])*t; c=np.clip(c*(1+.12*g2[...,None]),0,1)**(1/2.2); Image.fromarray(q(np.dstack([c,.02+.98*v])),'RGBA').save(os.path.join(out,'maze_a.png')); Image.fromarray(q(np.dstack([.5-gx*.9,.5+gy*.9,.75-.35*v,.45+.55*v])),'RGBA').save(os.path.join(out,'maze_b.png'))
def ribbon(m,P,w,side,twist,col,seg=1):
    n=len(P); t=np.linspace(0,1,n); T,U,V=frames(P); a=side+twist*t; W=U*np.cos(a)[:,None]+V*np.sin(a)[:,None]; N=np.cross(T,W); u=np.array([-1,0,1.]); X=P[:,None]+W[:,None]*(u[None,:,None]*w/2)+N[:,None]*(np.abs(u)[None,:,None]*w*.16)
    nn=N[:,None]*np.ones((1,3,1))-W[:,None]*u[None,:,None]*.3; uv=np.stack(np.broadcast_arrays(u[None]*.5+.5,1-t[:,None]),-1); c=np.asarray(col(t)); m.add(X.reshape(-1,3),nn.reshape(-1,3),uv.reshape(-1,2),np.repeat(c,3,0),grid(n,3))
def kelp(seed):
    g=np.random.default_rng(seed); H=7+7*g.random(); L=[]
    for lod in range(2):
        g=np.random.default_rng(seed+3); st,bl=M(),M(); n=[12,6][lod]
        for s in range(3+seed%3):
            b=np.array([g.normal()*.35,0,g.normal()*.35]); h=H*(.6+.5*g.random()); w=g.normal(size=4)*.5; t=np.linspace(0,1,n)[:,None]; P=b+np.concatenate([w[0]*t*t*1.6+np.sin(t*4+w[1])*.25,t*h-.15,w[2]*t*t*1.6+np.cos(t*3.6+w[3])*.25],1); k=t[:,0]; tube(st,P,.035*(1.2-.8*k),[5,3][lod],.4,np.stack([.5+.5*k,k,.5+0*k,1+0*k],-1))
            nb=[int(h*3.2),int(h*1.5)][lod]
            for j in range(nb):
                u=(j+.6)/nb; i=u*(n-1); i0=int(min(i,n-2)); c=P[i0]+(P[i0+1]-P[i0])*(i-i0); a=j*2.4+g.random()*.6; l=(1.1+1.2*g.random())*(1.15-.5*u)*[1,1.35][lod]; d=np.array([np.cos(a),.55+u*.9,np.sin(a)]); d/=np.linalg.norm(d); e=c+d*l+np.array([0,l*.42,0]); Q=bez(c,c+d*l*.35,e-np.array([0,l*.45,0]),e,[5,3][lod]); ribbon(bl,Q,.17*l**.8*[1,1.3][lod],g.random()*6,g.normal()*1.1,lambda t,u=u,x=g.random():np.stack([.55+.45*u+0*t,np.clip(u*.8+t*.3,0,1),x+0*t,1+0*t],-1))
        L.append((st.out(),bl.out()))
    return dict(size=[2,H,2],parts=[dict(m='stem',lods=[a for a,_ in L]),dict(m='kelp',lods=[b for _,b in L])]),[(a['ni']//3,b['ni']//3) for a,b in L]
def seafan(seed):
    g=np.random.default_rng(seed); n=1+seed%4; o=[]
    S=[(1.1+1.6*g.random(),g.random()*6.28,g.normal(size=2)*.45) for _ in range(n+1)]
    for lod in range(2):
        m=M(); k=[14,5][lod]
        for sz,a,b in S:
            u=np.linspace(-1,1,k);v=np.linspace(0,1,k); U,V=np.meshgrid(u,v); cup=(U**2)*sz*.32+V**2*sz*.22+np.sin(U*7+V*3)*.03*sz; X=U*sz*.95; Y=V*sz*1.02-.04; Z=-cup; ca,sa=np.cos(a),np.sin(a); P=np.stack([X*ca-Z*sa+b[0],Y,X*sa+Z*ca+b[1]],-1); dx=np.gradient(P,axis=1);dy=np.gradient(P,axis=0); N=np.cross(dx,dy); uv=np.stack([U*.5+.5,1-V],-1); col=np.stack([.45+.55*V,V**1.5*.5,np.full_like(V,g.random()),np.ones_like(V)],-1); m.add(P.reshape(-1,3),N.reshape(-1,3),uv.reshape(-1,2),col.reshape(-1,4),grid(k,k))
        o.append(m.out())
    return dict(size=[3,2.5,3],parts=[dict(m='fan',lods=o)]),[a['ni']//3 for a in o]
def tubes(seed):
    """Vase sponges: fluted trumpets with a thick rolled lip and a hollow that glows."""
    g=np.random.default_rng(seed); T=[]
    for i in range(8): r_=.10+.12*g.random(); a=g.random()*6.283; d=.12+.52*np.sqrt(g.random()); T.append((np.array([np.cos(a),np.sin(a)])*d,(.5+1.5*g.random()**1.4)*(1.15-d*.6),r_,np.array([np.cos(a),np.sin(a)])*(.18+.35*g.random()),g.integers(7,12),g.random()*6.28,g.random()))
    o=[]
    for lod in range(2):
        m=M(); sg=[30,10][lod]; n=[18,7][lod]; ni=[8,3][lod]; a=np.linspace(0,2*np.pi,sg+1)
        for b,h,rr,l,fl,ph,hu in T:
            t=np.linspace(0,1,n); prof=rr*(.62+.30*t+.16*np.sin(t*7+ph)*(1-t)+.62*np.clip((t-.72)/.28,0,1)**2.2); ti=np.linspace(0,1,ni+1)[1:]; lip=prof[-1]; inn=np.r_[lip*(1-.05*np.sin(ti[:1]*3)),lip*(.80-.38*ti[1:]**.6)] if ni>1 else np.array([lip*.7])
            y=np.r_[t*h-.10,h-.10+.045*rr/.16*(1 if ni>1 else 0)-np.r_[0,ti[1:]**1.3*h*.62]]; R=np.r_[prof,inn]; k=np.r_[t,np.ones(ni)]; fluting=1+.10*np.cos(a[None]*fl+ph+k[:,None]*1.8)*np.clip(k[:,None]*1.4,.25,1)+.05*np.sin(a[None]*3+ph); wob=1+.05*np.sin(y[:,None]*9+a[None]*2+ph)
            cx=b[0]+l[0]*k**1.6*h*.5; cz=b[1]+l[1]*k**1.6*h*.5; X=np.stack([cx[:,None]+R[:,None]*fluting*wob*np.cos(a)[None],np.broadcast_to(y[:,None]+.03*np.sin(a[None]*fl+ph)*np.clip(k[:,None]-.6,0,1),(len(y),sg+1)),cz[:,None]+R[:,None]*fluting*wob*np.sin(a)[None]],-1)
            dv=np.gradient(X,axis=0); du=np.gradient(X,axis=1); du[:,0]=du[:,-1]=(X[:,1]-X[:,-2])/2; N=np.cross(dv,du); N/=np.linalg.norm(N,axis=-1,keepdims=True)+1e-9
            if (N[2]*np.stack([np.cos(a),0*a,np.sin(a)],-1)).sum()<0: N=-N
            I=grid(len(y),sg+1).reshape(-1,3); fn=np.cross(X.reshape(-1,3)[I[0,1]]-X.reshape(-1,3)[I[0,0]],X.reshape(-1,3)[I[0,2]]-X.reshape(-1,3)[I[0,0]]); I=I if fn@N.reshape(-1,3)[I[0,0]]>0 else I[:,::-1]
            inner=np.r_[0*t,np.linspace(.15,1,ni)]; ao=np.r_[.42+.58*np.clip(t*1.6,0,1),1-.80*np.linspace(0,1,ni)]; c=np.stack([ao,0*ao,np.full(len(y),hu),inner],-1); uv=np.stack([np.broadcast_to(a/(2*np.pi)*2,X.shape[:2]),np.broadcast_to((y/.8)[:,None],X.shape[:2])],-1); m.add(X.reshape(-1,3),N.reshape(-1,3),uv.reshape(-1,2),np.repeat(c,sg+1,0),I.ravel())
        o.append(m.out())
    return dict(size=[1.8,2,1.8],parts=[dict(m='tube',lods=o)]),[a['ni']//3 for a in o]
def dome(seed):
    g=np.random.default_rng(seed); W=[g.normal(size=3) for _ in range(6)]; A=1+.5*g.random(3); o=[]
    for lod in range(2):
        m=M(); nu,nv=[(26,40),(9,14)][lod]; th=np.linspace(0,1.75,nu);ph=np.linspace(0,2*np.pi,nv+1); T,Ph=np.meshgrid(th,ph,indexing='ij'); D=np.stack([np.sin(T)*np.cos(Ph),np.cos(T),np.sin(T)*np.sin(Ph)],-1); rr=1+sum(.09*np.sin((D@w)*2.3+i) for i,w in enumerate(W)); P=D*rr[...,None]*np.array([A[0],.72*A[1],A[2]]); dx=np.gradient(P,axis=1);dy=np.gradient(P,axis=0); N=np.cross(dx,dy); N=np.where((N*D).sum(-1,keepdims=True)<0,-N,N); N[0]=[0,1,0]; uv=np.stack([Ph/(2*np.pi)*4,T/1.75*1.4],-1); c=np.stack([.4+.6*np.clip(D[...,1]*1.5+.3,0,1),0*T,np.full_like(T,g.random()),np.ones_like(T)],-1); I=outward(P,N,grid(nu,nv+1)); m.add(P.reshape(-1,3),N.reshape(-1,3),uv.reshape(-1,2),c.reshape(-1,4),I); o.append(m.out())
    return dict(size=[2,1.4,2],parts=[dict(m='maze',lods=o)]),[a['ni']//3 for a in o]
def lantern(seed):
    g=np.random.default_rng(seed); H=1.1+2.2*g.random(); o=[]
    for lod in range(2):
        g=np.random.default_rng(seed+9); st,b=M(),M()
        for s in range(2+seed%3):
            h=H*(.55+.55*g.random()); a=g.random()*6.28; l=np.array([np.cos(a),0,np.sin(a)])*h*(.25+.3*g.random()); P=bez(np.zeros(3),np.array([0,h*.6,0]),l*.6+np.array([0,h*1.05,0]),l+np.array([0,h,0]),[10,5][lod]); k=np.linspace(0,1,len(P)); tube(st,P,.030*(1.3-.7*k),[6,3][lod],.3,np.stack([.4+.6*k,k*.7,.5+0*k,k**6],-1))
            c=P[-1]; rr=.10+.10*g.random(); n=[9,5][lod]; t=np.linspace(0,np.pi,n); Q=np.stack([c[0]+0*t,c[1]-np.cos(t)*rr*1.35+rr*.9,c[2]+0*t],-1); Q=Q+np.array([1e-4,0,0])*np.arange(n)[:,None]; tube(b,Q,np.maximum(np.sin(t)*rr*(1-.25*np.cos(t)),.004),[14,7][lod],.4,np.stack([1+0*t,.7+0*t,np.full(n,g.random()),1+0*t],-1))
        o.append((st.out(),b.out()))
    return dict(size=[1,H,1],parts=[dict(m='stem',lods=[a for a,_ in o]),dict(m='bulb',lods=[b for _,b in o])]),[(a['ni']//3,b['ni']//3) for a,b in o]
if __name__=='__main__':
    # textures and meshes are separate so each can be rebuilt alone: reef.py tex:atlas | tex:fan | tex:kelp | tex:maze | mesh
    w=sys.argv[1] if len(sys.argv)>1 else 'mesh'
    if w.startswith('tex:'):
        z=dict(atlas=atlas,fan=tex_fan,kelp=tex_kelp,maze=maze)[w[4:]]()
        if z is not None: Image.fromarray(q(z[...,:3]*z[...,3:] if z.shape[2]==4 else z)).resize((1024,1024)).save(os.path.join(r,'temp','tex_'+w[4:]+'.jpg'))
        sys.exit()
    T=[mantle(11,31,1.5,0,[(.62,11,5),(.82,10,6),(1.0,8,6)],1.0),mantle(23,38,1.9,0,[(.55,10,4),(.74,13,6),(.93,11,6),(1.05,6,4)],1.05),mantle(37,25,1.25,3,[(.68,9,5),(.95,10,7)],1.05),mantle(41,29,1.4,2,[(.60,8,4),(.80,11,6),(1.0,8,5)],1.0),mantle(59,18,.9,1,[(.62,6,4),(.95,7,6)],1.0)]
    meta['mantle']=dict(v=[a for a,_ in T]); print('mantle',[b for _,b in T])
    for n,f,c in(('kelp',kelp,5),('seafan',seafan,6),('tubes',tubes,4),('dome',dome,4),('lantern',lantern,5)): X=[f(i*7+3) for i in range(c)]; meta[n]=dict(v=[a for a,_ in X]); print(n,[b for _,b in X][:3])
    open(os.path.join(out,'reef.bin'),'wb').write(b''.join(buf)); json.dump(meta,open(os.path.join(out,'reef.json'),'w')); print(round(off/1e6,1),'MB')
