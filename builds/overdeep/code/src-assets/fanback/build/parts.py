# separate real geometry: teeth, claws, eyes, spines, membranes, barbels
from anatomy import *
def sweep(pts,rn,rb,up,sides,cap=True,phase=0.):
    pts=np.asarray(pts,float); m=len(pts); T=nrm(np.gradient(pts,axis=0)); up=np.broadcast_to(np.asarray(up,float),(m,3)); N=nrm(up-T*(up*T).sum(1,keepdims=True)); Bn=np.cross(T,N)
    a=np.linspace(0,2*np.pi,sides+1)+phase; ca,sa=np.cos(a),np.sin(a); rn=np.broadcast_to(rn,(m,)); rb=np.broadcast_to(rb,(m,))
    v=pts[:,None]+N[:,None]*(rn[:,None]*ca)[...,None]+Bn[:,None]*(rb[:,None]*sa)[...,None]; w=sides+1   # seam column duplicated for UVs
    i,j=np.meshgrid(np.arange(m-1),np.arange(sides),indexing='ij'); q=np.stack([i*w+j,i*w+j+1,(i+1)*w+j+1,(i+1)*w+j],-1).reshape(-1,4)
    uv=np.stack(np.broadcast_arrays(np.linspace(0,1,w)[None],np.linspace(0,1,m)[:,None]),-1).reshape(-1,2)
    nn=(N[:,None]*(ca/np.maximum(rn[:,None],1e-5))[...,None]+Bn[:,None]*(sa/np.maximum(rb[:,None],1e-5))[...,None]).reshape(-1,3)
    return v.reshape(-1,3),q,uv,nrm(nn)
def join(L):
    o=0; V_,F_,U_,N_=[],[],[],[]
    for v,f,u,n in L: V_.append(v);F_.append(f+o);U_.append(u);N_.append(n);o+=len(v)
    return np.concatenate(V_),np.concatenate(F_),np.concatenate(U_),np.concatenate(N_)
def bent(base,d,L,bend,bd,n):
    """curved spine: start, direction, length, total bend (rad) towards bd"""
    d=nrm(d); bd=nrm(np.asarray(bd,float)-d*(np.asarray(bd,float)@d)); t=np.linspace(0,1,n); a=bend*t; dirs=d*np.cos(a)[:,None]+bd*np.sin(a)[:,None]
    return base+np.r_[np.zeros((1,3)),np.cumsum((dirs[1:]+dirs[:-1])/2*(L/(n-1)),axis=0)]
def teeth_geo(info,sides=6,rings=5,minlen=0):
    out=[];own=[]
    for t in info['teeth']:
        if t['len']<minlen: continue
        M=HX if t['jaw']==0 else JX; b=xf(M,t['base']-t['dir']*.003); d=t['dir']@M[:3,:3].T; inn=t['inn']@M[:3,:3].T
        L=t['len']+.003; n=rings if L>.02 else rings-1; p=bent(b,d,L*(.55 if t['broken'] else 1),.42,inn,n); s=np.linspace(0,1,n); r=t['r']*(1-s**1.35)**.8+.00012
        if t['broken']: r=t['r']*(1-.45*s); r[-1]*=.3
        out.append(sweep(p,r,r*.86,inn,sides)); own.append((t['jaw'],len(out[-1][0])))
    return out,own
def claw(base,d,r,L=.052,up=V(0,1,0),bend=-.95,rr=.0096,n=8,sides=8,blunt=.0011):
    p=bent(base-nrm(d)*.016,d,L*r+.016,bend,up,n); s=np.linspace(0,1,n); w=rr*r*(1-s**1.7*.93); w[-1]=blunt; return sweep(p,w*1.12,w*.72,up,sides)
def claws_geo(info,n=8,sides=8):
    out=[];own=[]; rg=np.random.default_rng(12)
    for g,cl in info['claws'].items():
        for side in (1,-1):
            for b,d,r in cl:
                s=V(side,1,1); q=rg.uniform(.82,1.08); 
                for bd in np.linspace(-.75,.60,28):     # curl down as far as the ground allows, so the tip rests on y = 0
                    c_=claw(b*s,d*s,r,L=.056*q,n=n,sides=sides,up=V(0,1,0),bend=bd)
                    if c_[0][:,1].min()>.0008: break
                out.append(c_)
                own.append((('L' if side>0 else 'R')+g[1]+'_toe',len(out[-1][0])))
    b,c=info['hook']
    for side in (1,-1):
        s=V(side,1,1); d=nrm(c-b+V(0,-.012,.010)); p=bent((c-nrm(c-b)*.006)*s,d*s,.150*(1 if side>0 else .93),1.25,V(0,0,-1)*s,n+4); t=np.linspace(0,1,n+4); w=.0168*(1-t**1.5*.94); w[-1]=.0009
        out.append(sweep(p,w*1.25,w*.66,nrm(V(.05*side,.3,1)),sides)); own.append((('L' if side>0 else 'R')+'F_hook',len(out[-1][0])))
    return out,own
def eyes_geo(info,seg=28,rings=16):
    """cornea bulges out of the ball. uv is a polar map looking down the eye axis"""
    out=[]
    for k,(c,R,d,s,u) in enumerate([info['eye']]+info['eyes2']):
        for side in (1,-1):
            sg,rn=(seg,rings) if k==0 else (seg//2,rings//2); th=np.linspace(0,np.pi*.72,rn+1)[1:]; ph=np.linspace(0,2*np.pi,sg+1)
            M=V(side,1,1); C_=xf(HX,c); dd,ss,uu=[(q@HX[:3,:3].T) for q in (d,s,u)]
            r=R*(1+.055*np.exp(-(th/.42)**4)); x=np.sin(th)[:,None]*np.cos(ph); y=np.sin(th)[:,None]*np.sin(ph); zz=np.cos(th)[:,None]*np.ones_like(ph)
            nn=(ss*x[...,None]+uu*y[...,None]+dd*zz[...,None]); v=C_+nn*r[:,None,None]; w=sg+1
            i,j=np.meshgrid(np.arange(rn-1),np.arange(sg),indexing='ij'); q=np.stack([i*w+j,(i+1)*w+j,(i+1)*w+j+1,i*w+j+1],-1).reshape(-1,4)
            rr=(th/(np.pi*.72))**.6*.5; uv=np.stack([.5+rr[:,None]*np.cos(ph),.5+rr[:,None]*np.sin(ph)],-1).reshape(-1,2)
            v=v.reshape(-1,3); nv=nn.reshape(-1,3); a=len(v); v=np.r_[v,[C_+dd*R*1.055]]; nv=np.r_[nv,[dd]]; uv=np.r_[uv,[[.5,.5]]]
            q=np.r_[q,np.stack([np.full(sg,a),np.arange(sg),np.arange(sg)+1,np.full(sg,a)],-1)]
            if side<0: q=q[:,::-1]
            out.append((k,side,(v*M,q,uv*np.array([.5 if False else 1,1]),nv*M),C_*M,dd*M,R))
    return out
# ---------------------------------------------------------------- fins
NC,NP,NT=14,9,7
CREST_L=np.array([.46,.62,.76,.86,.90,.90,.86,.80,.72,.64,.55,.46,.38,.30])
CREST_TILT=np.radians([44,34,24,14,5,-4,-12,-20,-27,-34,-41,-48,-54,-60])       # forward lean from vertical
CREST_LEAN=np.radians([3,-5,5,-4,6,-6,4,-5,6,-4,5,-5,3,-4])                       # sideways zigzag, like a lionfish
BROKEN={4:.80,9:.62}                                                              # crest spines with snapped tips
def spines(m):
    """rest shape of every fin ray: dict(name,pts,r,parent,base,dir,axis,len)"""
    R=[]
    zc=np.linspace(.735,-.43,NC); par=np.array([.40,.55])
    ys=[]
    for z in zc:   # find the skin on the midline from above
        y=np.linspace(1.62,1.0,400); d=m.eval(np.stack([y*0,y,y*0+z],1)); ys.append(y[np.argmax(d<0)])
    for i in range(NC):
        a,l=CREST_TILT[i],CREST_LEAN[i]; d=nrm(V(np.sin(l),np.cos(a)*np.cos(l),np.sin(a)*np.cos(l))); b=V(0,ys[i]-.022,zc[i]); L=CREST_L[i]+.022
        p=bent(b,d,L,.30+.02*i,V(np.sin(l)*.4,-.15,-1),15); 
        if i in BROKEN: n=int(15*BROKEN[i]); p=curve(p[:n],np.linspace(0,1,15))
        s=np.linspace(0,1,15); r=.0088*(CREST_L[i]/.9)**.5*(1-s**1.2*.90); r[0]*=1.15; r[1]*=1.1
        if i in BROKEN: r=.0088*(1-s*.45); r[-1]*=.55
        z=zc[i]; parent=min(((abs(z-(SPINE[k][2]+dz)),k) for k,dz in (('head',.1),('neck_2',.08),('neck_1',.08),('spine_4',.10),('spine_3',.10),('spine_2',.11),('spine_1',.11),('pelvis',.05))))[1]
        R.append(dict(name=f'crest_{i+1:02d}',pts=p,r=r,parent=parent,L=np.linalg.norm(p[-1]-p[0]),fin='crest',i=i))
    for side,sn in ((1,'L'),(-1,'R')):
        rg=np.random.default_rng(21 if side>0 else 22)
        for i in range(NP):
            u=i/(NP-1); th=np.radians(np.interp(u,[0,.5,1],[98,30,-44])); b=curve([[.118,1.335,.150],[.178,1.230,.118],[.205,1.120,.128]],u)
            back=np.interp(u,[0,.4,1],[-.30,-.62,-.80]); d=nrm(V(np.cos(th)*.86,np.sin(th),0)+V(0,0,back)); L=np.interp(u,[0,.25,.5,.8,1],[.56,.70,.68,.52,.38])*rg.uniform(.95,1.05)
            p=bent(b,d,L,.42+.1*u,V(.1,-.35,-1),13); s=np.linspace(0,1,13); r=.0066*(1-s**1.1*.9); M=V(side,1,1)
            if side<0 and i==3: p=curve(p[:9],np.linspace(0,1,13)); r=.0062*(1-s*.5)
            R.append(dict(name=f'pec_{sn}_{i+1}',pts=p*M,r=r,parent='spine_3',L=np.linalg.norm(p[-1]-p[0]),fin='pec_'+sn,i=i))
    tip=TAIL[-1]; td=nrm(TAIL[-1]-TAIL[-2])
    for i in range(NT):
        u=i/(NT-1)*2-1; th=u*1.02; d=nrm(td*np.cos(th)+np.cross(V(1,0,0),td)*-np.sin(th)*-1); L=.30+.07*abs(u)-.10*(abs(u)<.2)
        b=tip-td*(.030+.028*abs(u))+np.cross(V(1,0,0),td)*np.sin(th)*.010; p=bent(b,d,L,.22*u,-np.cross(V(1,0,0),td),11); s=np.linspace(0,1,11)
        R.append(dict(name=f'tailfan_{i+1}',pts=p,r=.0050*(1-s*.88),parent='tail_6',L=L,fin='tail',i=i))
    return R
# atlas rows in pixels of the 2048 fin sheet: (y0,height,x step)
ATLAS=dict(crest=(0,900,156),pec_L=(904,560,128),pec_R=(904,560,128),tail=(1468,300,340)); STRIP=(1772,276)
def panels(R,na=9,nl=16):
    """membrane between neighbouring rays. returns per panel verts, quads, uv, (ray a, ray b), s, t"""
    P=[]
    fins={}
    for k,r in enumerate(R): fins.setdefault(r['fin'],[]).append(k)
    rg=np.random.default_rng(4)
    for fin,ids in fins.items():
        y0,h,step=ATLAS[fin]; reach=.99 if fin!='tail' else .98
        for q in range(len(ids)-1):
            a,b=R[ids[q]],R[ids[q+1]]; n_=nl if fin=='crest' else nl-3; t=np.linspace(0,1,n_)
            fa=1/BROKEN[a['i']]*.9 if (fin=='crest' and a['i'] in BROKEN) else 1; fb=1/BROKEN[b['i']]*.9 if (fin=='crest' and b['i'] in BROKEN) else 1
            A=curve(a['pts'],np.minimum(t*reach*min(fa,1),1)); Bp=curve(b['pts'],np.minimum(t*reach*min(fb,1),1)); s=np.linspace(0,1,na)
            G=A[:,None]*(1-s)[None,:,None]+Bp[:,None]*s[None,:,None]
            nn=np.cross(Bp-A,np.gradient(A,axis=0)); nn=nrm(nn); w=np.linalg.norm(Bp-A,axis=1)
            sg=rg.choice([-1,1]); bil=np.sin(np.pi*s)[None]*(w*.16*np.sin(np.pi*np.clip(t*.9+.05,0,1)))[:,None]*sg+(np.sin(2*np.pi*s+q)[None]*(w*.05)[:,None])*np.sin(t*9+q)[:,None]
            G=G+nn[:,None]*bil[...,None]
            x0=(q+(8 if fin=='pec_R' else 0))*step+3; uu=(x0+s*(step-6))/2048; vv=(y0+h-3-t*(h-6))/2048   # v down the image, root at the bottom of the cell
            uv=np.stack(np.broadcast_arrays(uu[None],1-vv[:,None]),-1)
            i,j=np.meshgrid(np.arange(n_-1),np.arange(na-1),indexing='ij'); f=np.stack([i*na+j,i*na+j+1,(i+1)*na+j+1,(i+1)*na+j],-1).reshape(-1,4)
            P.append(dict(v=G.reshape(-1,3),f=f,uv=uv.reshape(-1,2),a=ids[q],b=ids[q+1],s=np.tile(s,n_),t=np.repeat(t,na),fin=fin,q=q))
    return P
def spine_geo(R,sides=6,every=1):
    out=[]
    for k,r in enumerate(R):
        p,rr=r['pts'][::every],r['r'][::every]; up=nrm(np.cross(p[-1]-p[0],V(1,0,0) if r['fin']!='tail' else V(1,0,0))+1e-6)
        v,f,uv,n=sweep(p,rr,rr*.82,up,sides); y0,h=STRIP; c,l=(k%21)//11,(k%21)%11; hh=h/11
        U=(c*1024+4+uv[:,1]*1016)/2048; Vv=1-(y0+l*hh+1+uv[:,0]*(hh-2))/2048; out.append((v,f,np.stack([U,Vv],1),n))
    return out
def barbels(sides=6,n=8):
    """soft feelers under the jaw. closed jaw space -> world"""
    out=[]; rg=np.random.default_rng(9)
    for x,z,L in ((.012,.500,.085),(.034,.445,.125),(.046,.375,.095),(.052,.300,.060)):
        for side in (1,-1):
            q=rg.uniform(.8,1.15); b=V(side*x,-.098 if z<.48 else -.082,z); p=bent(b,V(side*.25,-1,-.15),L*q,.9+rg.uniform(-.3,.4),V(side*.2,0,-1),n); s=np.linspace(0,1,n)
            r=.0052*(1-s*.72)+.0012*np.exp(-((s-1)/.12)**2); r[-1]*=.35; v,f,uv,nn=sweep(xf(JX,p),r,r,V(1,0,0),sides); y0,h=STRIP; hh=h/11; out.append((v,f,np.stack([(1024+4+uv[:,1]*1016)/2048,1-(y0+10*hh+1+uv[:,0]*(hh-2))/2048],1),nn))
    return out

def export(m,info,lod):
    """all separate parts with uv, normal, bone names and weights. materials: 1 fin, 2 eye, 3 teeth"""
    R=spines(m); L=[]   # (v,f,uv,n,mat,[(bone,w)...] per vertex as names/weights)
    add=lambda g,mat,b,w: L.append((*g,mat,b,w))
    one=lambda g,mat,b: add(g,mat,np.array([[b,b]]*len(g[0])),np.array([[1.,0.]]*len(g[0])))
    for r,g in zip(R,spine_geo(R,sides=[5,3][lod],every=[1,3][lod])): one(g,1,r['name'])
    for p in panels(R,*[(9,15),(5,7)][lod]):
        v,f=p['v'],p['f']; t=np.concatenate([f[:,[0,1,2]],f[:,[0,2,3]]]); n=vnormals(v,t); add((v,f,p['uv'],n),1,np.array([[R[p['a']]['name'],R[p['b']]['name']]]*len(v)),np.stack([1-p['s'],p['s']],1))
    for g in barbels(*[(5,8),(3,4)][lod]): one(g,1,'jaw')
    for k,side,g,_,_,_ in eyes_geo(info,*[(28,14),(14,8)][lod]): one(g,2,('eye_L' if side>0 else 'eye_R') if k==0 else 'head')
    half=lambda g,o: (g[0],g[1],g[2]*np.array([.46,.98])+np.array([.02+o*.5,.01]),g[3])
    tg,own=teeth_geo(info,*[(5,5,0),(3,3,.024)][lod])
    for g,(j,_) in zip(tg,own): one(half(g,0),3,'jaw' if j else 'head')
    cg,own=claws_geo(info,*[(7,7),(4,4)][lod])
    for g,(b,_) in zip(cg,own): one(half(g,1),3,b)
    return L,R
