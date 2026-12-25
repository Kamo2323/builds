# stage A: sculpt -> dense mesh (magnified where detail matters) for decimation.  stage C: low mesh -> projected, unwrapped, weighted.
import sys,time; from anatomy import *; import parts as PT, os
CH=xf(HX,V(0,-.02,.22)); FEET=[np.array([sx*J[4][0],.05,J[4][2]+.05]) for J in LEG.values() for sx in (1,-1)]
_T=np.arange(2001)*.001
def _tab(a,r0,r1): return np.r_[0,np.cumsum(.001*(1+a*(1-sst(r0,r1,_T[:-1]+.0005))))]
def mag(p,inv=False,K=None):
    """radial magnifiers. slope 1+a inside r0 falling to 1 at r1, a plain offset beyond: space only ever expands, never folds"""
    p=np.array(p,float); K=CENT if K is None else K
    for c,a,r0,r1 in (K[::-1] if inv else K):
        g=_tab(a,r0,r1); d=p-c; r=np.linalg.norm(d,axis=1)
        r2=np.where(r<g[-1],np.interp(r,g,_T),r-g[-1]+2.) if inv else np.where(r<2.,np.interp(r,_T,g),r-2.+g[-1]); p=c+d*(r2/np.maximum(r,1e-9))[:,None]
    return p
def chain(L):
    K=[]
    for c,*q in L: K.append((mag(c[None],K=K)[0],*q))     # each centre lives in the space made by the maps before it
    return K
LO,HI=np.array([-2.1,-1.5,-3.5]),np.array([2.1,3.4,3.1])      # sculpting box, in the magnified space
CENT=chain([(c,.35,.09,.26) for c in FEET]+[(CH,.75,.25,.80)])      # texel and triangle density
GRID=chain([(c,.55,.11,.28) for c in FEET]+[(CH,1.00,.42,.85)])     # sculpting lattice density
# ---- bones: name -> (head, tail, parent, local X axis)
def bones(R):
    B={}; X=V(1,0,0); o=['pelvis','spine_1','spine_2','spine_3','spine_4','neck_1','neck_2','head']
    B['root']=(V(0,0,0),V(0,0,.30),None,X)
    for i,k in enumerate(o): B[k]=(SPINE[k],SPINE[o[i+1]] if i<7 else xf(HX,V(0,0,.50)),'root' if i==0 else o[i-1],X)
    B['jaw']=(xf(HX,HINGE),xf(JX,V(0,-.05,.50)),'head',X)
    for i in range(6): B[f'tail_{i+1}']=(TAIL[i],TAIL[i+1],'pelvis' if i==0 else f'tail_{i}',X)
    for g,J in LEG.items():
        for side,sn in ((1,'L'),(-1,'R')):
            par=dict(F='spine_4',M='spine_2',B='pelvis')[g]; n=sn+g; M=V(side,1,1)
            # one hinge axis per leg: normal of the plane through shoulder, elbow, wrist. always points to +X so signs match left and right
            ax=nrm(np.cross(J[2]-J[1],J[3]-J[2])); ax=ax if ax[0]>0 else -ax; ax=ax*V(1,side,side)
            for i,k in enumerate(('hip','upper','lower','foot','toe')): B[f'{n}_{k}']=(J[i]*M,J[i+1]*M,par if i==0 else f"{n}_{('hip','upper','lower','foot')[i-1]}",ax if i else X)
            if g=='F': a,b=HOOK; B[f'{n}_hook']=(a*M,b*M,f'{n}_foot',X)
    for r in R:
        p=r['pts']
        if r['fin'].startswith('pec'): s=1 if r['fin'][-1]=='L' else -1; ax=nrm(np.cross(V(s*.45,.35,-.82),V(0,1,0)))   # fan normal, set per side below
        B[r['name']]=(p[0],p[-1],r['parent'],X if not r['fin'].startswith('pec') else None)
    for s in ('L','R'):
        ids=[r for r in R if r['fin']=='pec_'+s]; a=ids[1]['pts'][-1]-ids[1]['pts'][0]; b=ids[-2]['pts'][-1]-ids[-2]['pts'][0]; ax=nrm(np.cross(a,b))
        for r in ids: h,t,p,_=B[r['name']]; B[r['name']]=(h,t,p,ax)
    c,R_,d=EYE,EYE_R,EYE_DIR
    for s,sn in ((1,'L'),(-1,'R')): M=V(s,1,1); w=xf(HX,c)*M; dd=(HX[:3,:3]@d)*M; B['eye_'+sn]=(w,w+dd*.05,'head',nrm(np.cross(V(0,1,0),dd)))
    return B
HOOK=(LEG['F'][3]+V(-.018,-.030,.016)+V(-.030,-.016,.066),LEG['F'][3]+V(-.018,-.030,.016)+V(-.060,-.130,.170))
def segd(p,a,b):
    ab=b-a; t=np.clip(((p-a)@ab)/(ab@ab),0,1); return np.linalg.norm(p-a-t[:,None]*ab,axis=1),t
SMOOTH=14
def weights(m,v,f,B):
    """bone heat on the mesh graph with anatomical ownership from the sculpture's own groups"""
    import scipy.sparse as sp, scipy.sparse.linalg as sl
    _,lab=m.eval(v,lab=True); gn=m.gn; names=[k for k in B if not k.startswith(('crest','pec','tailfan','eye','root'))]; ix={k:i for i,k in enumerate(names)}; n=len(v)
    own=np.zeros(n,int); dist=np.full(n,.05); add=[i for i,g in enumerate(gn) if g not in ('mouth','cuts','late','cheek')]
    g=np.array(add)[np.argmin(lab[:,add],1)]; L=xf(np.linalg.inv(HX),v); side=v[:,0]>0
    ax=['pelvis','spine_1','spine_2','spine_3','spine_4','neck_1','neck_2','head']; pts=np.array([SPINE[k] for k in ax]+[xf(HX,V(0,0,.5))])
    for i,k in enumerate(gn):
        s=g==i
        if not s.any() or k in ('mouth','cuts','late','cheek'): continue
        q=v[s]
        if k in ('torso','neck','head','jaw'):
            ds=np.stack([segd(np.c_[q[:,0]*0,q[:,1:]],pts[j],pts[j+1])[0] for j in range(8)],1); 
            if k=='torso': j=np.clip(np.searchsorted(pts[:,2],q[:,2])-1,0,4)
            elif k=='neck': j=np.clip(np.argmin(ds,1),4,7)
            else: j=np.full(len(q),7)
            own[s]=[ix[ax[a]] for a in j]; dist[s]=np.clip(ds[np.arange(len(q)),j],.02,.13)
        elif k=='tail':
            nm=[f'tail_{a+1}' for a in range(6)]; ds=np.stack([segd(q,*B[a][:2])[0] for a in nm],1); j=np.argmin(ds,1); own[s]=[ix[nm[a]] for a in j]; dist[s]=np.maximum(ds.min(1),.012)
        else:
            for sd,sn in ((True,'L'),(False,'R')):
                t=s&(side==sd); q=v[t]
                if not len(q): continue
                nm=[f'{sn}{k[1]}_{a}' for a in ('hip','upper','lower','foot','toe')]; ds=np.stack([segd(q,*B[a][:2])[0]*(1.25 if a.endswith('hip') else 1) for a in nm],1); j=np.argmin(ds,1); own[t]=[ix[nm[a]] for a in j]; dist[t]=np.maximum(ds.min(1),.012)
                if k=='LF':
                    hd,ht=segd(q,LEG['F'][3]*V(1 if sd else -1,1,1)+V(-.03 if sd else .03,-.035,.05),B[sn+'F_hook'][1]); own[np.flatnonzero(t)[(hd<ds.min(1)*.95)&(hd<.034)]]=ix[sn+'F_hook']
    # loose skin modelled with the trunk but lying on a leg goes with that leg
    LG=np.stack([lab[:,gn.index(k)] for k in ('LF','LM','LB')],1); wb=(g==gn.index('torso'))&(LG.min(1)<.022)&(np.abs(v[:,0])>.155)
    for q in np.flatnonzero(wb):
        sn='L' if v[q,0]>0 else 'R'; k='FMB'[LG[q].argmin()]; nm=[f'{sn}{k}_{a}' for a in ('hip','upper','lower')]; ds=[segd(v[q:q+1],*B[a][:2])[0][0]*(1.25 if a.endswith('hip') else 1) for a in nm]; own[q]=ix[nm[int(np.argmin(ds))]]; dist[q]=max(min(ds),.03)
    # mouth: everything under the plane that halves the gape belongs to the jaw
    h=L-HINGE; ang=np.arctan2(-h[:,1],h[:,2]); hz=np.isin(g,[gn.index(k) for k in ('head','jaw')]); fr=hz&(h[:,2]>.03)&(L[:,1]<.03)
    own[fr&(ang>JAW_OPEN*.5)]=ix['jaw']; own[fr&(ang<=JAW_OPEN*.5)]=ix['head']; own[(g==gn.index('jaw'))&(h[:,2]>-.02)&(L[:,1]<-.06)&(ang>JAW_OPEN*.5)]=ix['jaw']
    jw=own==ix['jaw']; dist[jw]=.035; dist[own==ix['head']]=.045
    # collapse duplicate positions so UV seams never open
    key=np.unique(np.round(v,5),axis=0,return_inverse=True)[1].ravel(); m_=key.max()+1; t=key[f]; e=np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]); 
    P=np.zeros((m_,3)); P[key]=v; own2=np.zeros(m_,int); own2[key]=own; d2=np.zeros(m_); d2[key]=dist
    c=np.zeros(len(e))
    for a,b,o in ((0,1,2),(1,2,0),(2,0,1)):
        u=P[t[:,a]]-P[t[:,o]]; w=P[t[:,b]]-P[t[:,o]]; k=[(0,1),(1,2),(2,0)].index((a,b)); c[k*len(t):(k+1)*len(t)]=np.clip((u*w).sum(1)/np.maximum(np.linalg.norm(np.cross(u,w),axis=1),1e-10),.02,20)*.5
    W=sp.coo_matrix((c,(e[:,0],e[:,1])),(m_,m_)); W=(W+W.T).tocsr(); A=np.zeros(m_); ar=np.linalg.norm(np.cross(P[t[:,1]]-P[t[:,0]],P[t[:,2]]-P[t[:,0]]),axis=1)/6
    for i in range(3): np.add.at(A,t[:,i],ar)
    H=A*1.6/d2**2; K=sp.diags(np.asarray(W.sum(1)).ravel()+H+1e-12)-W; S=sl.splu(K.tocsc()); O=np.zeros((m_,len(names)))
    for j in range(len(names)):
        r=np.where(own2==j,H,0.)
        if r.any(): O[:,j]=S.solve(r)
    # legs let go of the trunk with distance from their own muscles, and never cross the midline
    for k in ('LF','LM','LB'):
        D_=np.zeros(m_); D_[key]=lab[:,gn.index(k)]
        for sn,sg in (('L',1),('R',-1)):
            for a in ('hip','upper','lower','foot','toe','hook'):
                b=f'{sn}{k[1]}_{a}'
                if b in ix: O[:,ix[b]]*=sst(*((.12,.0) if a=='hip' else (.090,.0)),D_)*sst(-.012,.035,sg*P[:,0])
    fix=O.sum(1)<.02; O[fix,own2[fix]]+=1.
    O/=O.sum(1,keepdims=True); tr=O[:,[ix[k] for k in ix if k.startswith('spine') or k=='pelvis']].sum(1); lg=O[:,[ix[k] for k in ix if k[:2] in ('LF','LM','LB','RF','RM','RB')]].sum(1); z=(np.minimum(tr,lg)>.03).astype(float); G_=sp.coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),(m_,m_)); G_=((G_+G_.T)>0).astype(float).tocsr(); G_=sp.diags(1/np.maximum(np.asarray(G_.sum(1)).ravel(),1))@G_
    for i in range(3): z=np.maximum(z,G_@z)
    for i in range(SMOOTH): O=O+(z*.6)[:,None]*(G_@O-O)
    O=np.maximum(np.nan_to_num(O),0); z_=O.sum(1)<1e-6; O[z_,own2[z_]]=1.; O/=O.sum(1,keepdims=True); O[O<.012]=0; top=np.argsort(-O,1)[:,:4]; w4=np.take_along_axis(O,top,1); w4/=w4.sum(1,keepdims=True)
    return names,top[key],w4[key],own
def adjacency(f,nv):
    from scipy.sparse import csr_matrix
    e=np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),1); ek=e[:,0].astype(np.int64)*nv+e[:,1]; o=np.argsort(ek,kind='stable'); fk=np.tile(np.arange(len(f)),3)[o]; ek=ek[o]; p=np.flatnonzero(ek[1:]==ek[:-1]); return fk[p],fk[p+1]
def absorb(lb,A,B_,minsize,votes=0):
    from scipy.sparse import coo_matrix,csr_matrix; from scipy.sparse.csgraph import connected_components
    N=len(lb); G=csr_matrix((np.ones(2*len(A)),(np.r_[A,B_],np.r_[B_,A])),(N,N)); id=np.arange(N)
    for it in range(votes): u,k=np.unique(lb,return_inverse=True); O=csr_matrix((np.ones(N),(id,k)),(N,len(u))); lb=u[np.asarray((G@O+.9*O).todense()).argmax(1)]
    for it in range(25):
        s=lb[A]==lb[B_]; _,cc=connected_components(coo_matrix((np.ones(s.sum()),(A[s],B_[s])),(N,N)),False); sz=np.bincount(cc); small=sz[cc]<minsize
        if not small.any(): break
        u,k=np.unique(lb,return_inverse=True); S=np.asarray((G@csr_matrix((np.where(small,.001,1.),(id,k)),(N,len(u)))).todense()); S[id,k]*=np.where(small,0,1); lb=np.where(small&(S.max(1)>0),u[S.argmax(1)],lb)
    return lb,cc
def patches(s_,nb,fn,a3,lim,small):
    """cut a set of faces into patches whose normals stay near the patch average. returns labels 0..n"""
    left=set(s_.tolist()); old=set(left); lab={}; nx=0
    while left:
        sd=max(left,key=lambda q:a3[q]); left.discard(sd); av=fn[sd]*a3[sd]; q=[sd]; lab[sd]=nx; ref=fn[sd]
        while q:
            c_=q.pop(0)
            for b in nb[c_]:
                if b in left and fn[b]@av>lim*np.linalg.norm(av) and fn[b]@ref>lim-.35: left.discard(b); av=av+fn[b]*a3[b]; lab[b]=nx; q.append(b)
        nx+=1
    cnt=np.bincount([lab[q] for q in s_],minlength=nx)
    for it in range(8):    # tiny patches join the neighbour they share most edges with
        for q in s_:
            if cnt[lab[q]]<small:
                o=[lab[b] for b in nb[q] if b in old and lab[b]!=lab[q]]
                if o:
                    t=max(o,key=lambda z:cnt[z])
                    if cnt[t]>=cnt[lab[q]]: cnt[lab[q]]-=1; cnt[t]+=1; lab[q]=t
    return np.unique([lab[q] for q in s_],return_inverse=True)[1]
def neighbours(f,nv):
    A,B_=adjacency(f,nv); nb=[[] for _ in range(len(f))]
    for a,b in zip(A.tolist(),B_.tolist()): nb[a].append(b); nb[b].append(a)
    return nb
def heal(m,P,t,rounds=16):
    """triangles that folded over during decimation: relax their corners along the surface until they face outwards"""
    import scipy.sparse as sp
    e=np.unique(np.sort(np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]),1),axis=0); G=sp.coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),(len(P),)*2); G=(G+G.T).tocsr(); G=sp.diags(1/np.maximum(np.asarray(G.sum(1)).ravel(),1))@G; P=P.copy(); P0=P.copy()
    def bad(P): g=np.cross(P[t[:,1]]-P[t[:,0]],P[t[:,2]]-P[t[:,0]]); a=np.linalg.norm(g,axis=1); _,n=m.project(P[t].mean(1),h=.0022,steps=1,maxd=.003); return ((g/np.maximum(a,1e-12)[:,None])*n).sum(1)<.15,a
    from mask_models import gillcut
    free=(gillcut(INFO).eval(P)>.030)&(P[:,2]<.86)&(P[:,1]>.12)      # gill, mouth and toe walls are thin on purpose, leave them alone
    ok_=free[t].all(1); bad_=bad; bad=lambda P:(lambda b,a:(b&ok_,a))(*bad_(P))
    b,a=bad(P); print('folded triangles',b.sum(),'area cm2 %.1f'%(a[b].sum()*5e3))
    for it in range(rounds):
        mv=np.zeros(len(P),bool); mv[t[b].ravel()]=True; q=P[mv]*.35+(G@P)[mv]*.65; q,_=m.project(q,h=.0012,steps=3,maxd=.008); ok=(np.abs(m.eval(q))<.0015)&(np.linalg.norm(q-P0[mv],axis=1)<.012); P[np.flatnonzero(mv)[ok]]=q[ok]; b,a=bad(P)
    print('after healing',b.sum(),'area cm2 %.1f'%(a[b].sum()*5e3),'largest move mm %.1f'%(np.linalg.norm(P-P0,axis=1).max()*1e3)); return P
if __name__=='__main__':
    st=sys.argv[1]; t0=time.time(); m,info=build(); INFO=info
    if st=='dense':
        vx=float(sys.argv[2]); set_mag([[*c,a,r0,r1] for c,a,r0,r1 in GRID]); v,f=m.mesh(vx,lo=LO,hi=HI)
        room=np.r_[v.min(0)-LO,HI-v.max(0)]; print('room to the box walls',room.round(3)); assert room.min()>.02,'the sculpting box cuts the animal'
        v=mag(v,inv=True,K=GRID)
        # drop loose bits
        from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
        e=np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,3]]]); _,c=connected_components(coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),(len(v),)*2),False); k=np.bincount(c); keep=c==k.argmax(); print('components',len(k),np.sort(k)[-6:])
        r=np.cumsum(keep)-1; f=r[f[keep[f].all(1)]]; v=v[keep]; ed=np.sort(np.concatenate([f[:,[i,(i+1)%4]] for i in range(4)]),1); _,cn=np.unique(ed[:,0].astype(np.int64)*len(v)+ed[:,1],return_counts=True); print('open edges',int((cn==1).sum()),'z range',v[:,2].min().round(3),v[:,2].max().round(3)); e_=np.abs(m.eval(v)); np.savez(TMP+'/dense.npz',v=mag(v),f=f); print('dense',v.shape,'worst distance to sculpture mm',e_.max()*1e3,time.time()-t0)
    if st=='charts':
        d=np.load(TMP+'/dec0.npz'); v=mag(d['v'],inv=True); f=d['f']; v,n=m.project(v,h=.0022,steps=3,maxd=.006); v,_=m.project(v,h=.0008,steps=1,maxd=.002); v=heal(m,v,f)
        BN=bones(PT.spines(m)); names,wi,ww,own=weights(m,v,f,BN); c=v[f].mean(1); fn=nrm(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])); L=xf(np.linalg.inv(HX),c); sx=(c[:,0]>0).astype(int)
        nm=np.array(names)[np.where(own[f[:,0]]==own[f[:,1]],own[f[:,0]],own[f[:,2]])]; lb=np.full(len(f),-1); 
        for k in ('pelvis','spine_1','spine_2','spine_3','spine_4'): lb[nm==k]=0+sx[nm==k]
        for k in ('neck_1','neck_2','head'): lb[nm==k]=2+sx[nm==k]
        lb[nm=='jaw']=4+sx[nm=='jaw']; t=np.char.startswith(nm,'tail'); lb[t]=6+sx[t]
        for a,sn in enumerate('LR'):
            for b,g in enumerate('FMB'):
                for q,ks in enumerate((('hip','upper'),('lower',),('foot','toe'),('hook',))):
                    for k in ks:
                        w=f'{sn}{g}_{k}'; 
                        if w not in BN: continue
                        s_=nm==w; h,tl,_,ax=BN[w]
                        if k in ('foot','toe'):
                            h,tl=BN[f'{sn}{g}_foot'][:2]; dr=V(0,.55,1) ; side=np.where(c[s_][:,1]>.10,((c[s_]-h-segd(c[s_],h,tl)[1][:,None]*(tl-h))@V(0,0,1))>0,fn[s_][:,1]>-.05)
                        elif k in ('hip','upper'): side=c[s_][:,0]*(1 if sn=='L' else -1)>np.interp(c[s_][:,1],[.80,1.0,1.10,1.2],[0,0,0,0])+np.abs(h+segd(c[s_],h,tl)[1][:,None]*(tl-h))[:,0]-(.0 if k=='upper' else .06)
                        else: side=((c[s_]-h-segd(c[s_],h,tl)[1][:,None]*(tl-h))@V(1 if sn=='L' else -1,0,.35 if k!='hook' else 0))>0
                        lb[s_]=10+a*24+b*8+q*2+side.astype(int)
        # inside of the mouth, eye cups, gill slots get their own islands
        ipl=np.linalg.inv(JX); J_=xf(ipl,c); zl=L[:,2]; hz=(zl>.0)&np.isin(nm,('jaw','head')); xi=np.interp(zl,UPLIP[:,2],UPLIP[:,0]); xj=np.interp(J_[:,2],LOLIP[:,2],LOLIP[:,0]); nl=fn@HX[:3,:3]; nj=fn@JX[:3,:3]
        up=(nm=='head')&(zl>-.06)&(np.abs(L[:,0])<xi-.0035)&(L[:,1]<np.interp(zl,UPLIP[:,2],UPLIP[:,1])+.035)&(nl[:,1]<.45); lb[up]=70
        lo=(nm=='jaw')&(J_[:,2]>-.06)&(np.abs(J_[:,0])<xj-.0035)&(J_[:,1]>np.interp(J_[:,2],LOLIP[:,2],LOLIP[:,1])-.045)&(nj[:,1]>-.45); lb[lo]=71
        for i,(e,R_) in enumerate([(EYE,EYE_R)]+[(a,b) for a,b,_ in EYES2]):
            for s_ in (0,1): q=np.linalg.norm(L-e*V(1 if s_ else -1,1,1),axis=1)<R_+.0012; lb[q]=80+i*2+s_
        import mask_models as MM; gc=MM.gillcut(info).eval(c); q=gc<.0006; lb[q]=90+sx[q]
        # clean up: majority vote over neighbours, then absorb crumbs
        A,B_=adjacency(f,len(v)); lb,cc=absorb(lb,A,B_,60,10); sz=np.bincount(cc)
        print('charts',cc.max()+1,np.sort(sz)[:8],time.time()-t0); np.savez(TMP+'/charts.npz',v=v,f=f,n=n,cc=cc,lb=lb,mv=mag(v),names=names,wi=wi,ww=ww,own=own)
    if st=='refine':   # split charts that came out folded or badly stretched, then unwrap again
        d=dict(np.load(TMP+'/charts.npz')); u=np.load(TMP+'/uv.npz')['uv'].astype(np.float64).reshape(-1,3,2); cc=d['cc'].copy(); f=d['f']; P=d['mv'][f]; a3=np.linalg.norm(np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]),axis=1)/2
        nb=neighbours(f,len(d['v'])); W3=d['v'][f]; fn3=np.cross(W3[:,1]-W3[:,0],W3[:,2]-W3[:,0]); a3w=np.linalg.norm(fn3,axis=1); fn3=nrm(fn3); ar=((u[:,1,0]-u[:,0,0])*(u[:,2,1]-u[:,0,1])-(u[:,1,1]-u[:,0,1])*(u[:,2,0]-u[:,0,0]))/2; nx=cc.max()+1; bad=0; c=P.mean(1); fn=nrm(np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]))
        for i in range(nx):
            s_=np.flatnonzero(cc==i)
            if len(s_)<24: continue
            w=ar[s_]*np.sign(ar[s_].sum()); k=w/np.maximum(a3[s_],1e-12); k=k/max(np.abs(w).sum()/max(a3[s_].sum(),1e-12),1e-12); fl=a3[s_][k<=0].sum()/a3[s_].sum(); st_=a3[s_][(k>3.5)|(k<.22)].sum()/a3[s_].sum()
            if fl>.006 or st_>.06:
                bad+=1; l_=patches(s_,nb,fn3,a3w,[.30,.50,.62][min(int(sys.argv[2]),2)],[60,30,14][min(int(sys.argv[2]),2)]); cc[s_]=np.where(l_==0,i,nx+l_-1); nx+=l_.max()
        A,B_=adjacency(f,len(d['v'])); _,cc=absorb(cc,A,B_,12,2 if bad else 0); d['cc']=cc; np.savez(TMP+'/charts.npz',**d); print('split',bad,'charts now',nx)
    if st=='low':
        from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components
        d=np.load(TMP+'/charts.npz'); u=np.load(TMP+'/uv.npz')['uv'].astype(np.float64); f=d['f']; c=f.ravel(); N=len(f)
        weld=lambda u:np.unique(np.c_[c,np.round(u*1048576).astype(np.int64)],axis=0,return_index=True,return_inverse=True)
        k=weld(u); nf=k[2].reshape(-1,3); _,cv=connected_components(coo_matrix((np.ones(2*N),(np.r_[nf[:,0],nf[:,1]],np.r_[nf[:,1],nf[:,2]])),(nf.max()+1,)*2),False); isl=cv[nf[:,0]]; sz=np.bincount(isl)
        P=d['mv'][f]; a3=np.linalg.norm(np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]),axis=1)/2; U=u.reshape(-1,3,2); ar=lambda q:((q[:,1,0]-q[:,0,0])*(q[:,2,1]-q[:,0,1])-(q[:,1,1]-q[:,0,1])*(q[:,2,0]-q[:,0,0]))/2
        # any island that is still folded or stretched is cut into nearly flat patches and projected
        nb=neighbours(f,len(d['v'])); fn=nrm(np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0])); nx=isl.max()+1; redo=0
        for i in range(isl.max()+1):
            s_=np.flatnonzero(isl==i); w=ar(U[s_]); w=w*np.sign(w.sum()); k=w/np.maximum(a3[s_],1e-12)/max(np.abs(w).sum()/a3[s_].sum(),1e-12); bad=a3[s_][(k<.03)|(k>7)].sum()/a3[s_].sum()
            if len(s_)<8 or bad>.012:
                redo+=1; lb_=patches(s_,nb,fn,a3,.60,6)+nx; nx=lb_.max()+1
                for l_ in np.unique(lb_): r=s_[lb_==l_]; nn=nrm((fn[r]*a3[r][:,None]).sum(0)+1e-15); t1=nrm(np.cross(nn,[.31,.82,.48])); p=P[r]; U[r]=np.stack([p@t1,p@np.cross(nn,t1)],-1); isl[r]=l_
        # faces that lie under another face of their own island, or upside down, move out into flat patches of their own
        for rnd in range(4):
            out=np.zeros(N,bool)
            for i in np.unique(isl):
                s_=np.flatnonzero(isl==i)
                if len(s_)<8: continue
                q=U[s_]; w=ar(q); w=w*np.sign(w.sum()); q=(q-q.reshape(-1,2).min(0)); sc=min(np.sqrt(160/max(np.median(np.abs(w)),1e-15)),2600/q.max()); q=q*sc; W_,H_=(q.reshape(-1,2).max(0)+3).astype(int)
                id_,_=raster(q.reshape(-1,2)/[W_,H_],np.arange(len(s_)*3).reshape(-1,3),int(W_),int(H_),0.); c_=np.clip(q.mean(1).astype(int),0,[W_-1,H_-1]); h=id_[c_[:,1]*W_+c_[:,0]]; big_=np.abs(w)*sc*sc>12
                far_=~(f[s_][:,:,None]==f[s_][np.maximum(h,0)][:,None,:]).any((1,2)); out[s_[((h>=0)&far_&big_)|(w<-1e-12)]]=True
            if not out.any(): break
            s_=np.flatnonzero(out); lb_=patches(s_,nb,fn,a3,.60,1); lb_=lb_+isl.max()+1; print('round',rnd,'faces moved out',len(s_),'cm2 %.0f'%(a3[s_].sum()*1e4))
            for l_ in np.unique(lb_): r=s_[lb_==l_]; nn=nrm((fn[r]*a3[r][:,None]).sum(0)+1e-15); t1=nrm(np.cross(nn,[.31,.82,.48])); p=P[r]; U[r]=np.stack([p@t1,p@np.cross(nn,t1)],-1); isl[r]=l_
        isl=np.unique(isl,return_inverse=True)[1]; sz=np.bincount(isl); print('patched islands',redo)
        for i in range(len(sz)):   # one texel density everywhere, crumbs become a dot
            s_=isl==i; q=U[s_]; w=ar(q)
            U[s_]=(q-q.reshape(-1,2).min(0))*np.sqrt(a3[s_].sum()/max(np.abs(w).sum(),1e-12))*(np.array([1,1]) if w.sum()>0 else np.array([-1,1]))
            if w.sum()<0: U[s_]-=np.array([U[s_][...,0].min(),0])
        S=ar(U)/np.maximum(a3,1e-12); big=sz[isl]>=8; print('islands',len(sz),'crumbs',(~big).sum(),'stretch p1/p50/p99',np.percentile(S[big],[1,50,99]).round(2),'flipped',(S[big]<0).sum())
        U=pack(U,isl,a3); k=weld(U.reshape(-1,2)); src=c[k[1]]; nf=k[2].reshape(-1,3).astype(np.int32); uv=U.reshape(-1,2)[k[1]]
        np.savez(TMP+'/low0.npz',v=d['v'][src],f=nf,uv=uv,n=d['n'][src],wi=d['wi'][src],ww=d['ww'][src],names=d['names'],own=d['own'][src],cc=isl)
        t=raster(np.c_[uv[:,0],1-uv[:,1]],nf,1024,1024,0)[0]; print('low verts',len(src),'tris',len(nf),'covered',(t>=0).mean().round(3),'density texel/m at 4096',round(4096*np.sqrt(np.abs(ar(uv[nf])).sum()/a3.sum())),time.time()-t0)
    if st=='weights':   # only the skin weights again, on the finished low mesh
        d=dict(np.load(TMP+'/low0.npz')); BN=bones(PT.spines(m)); nm,d['wi'],d['ww'],_=weights(m,d['v'],d['f'],BN); assert list(nm)==[str(q) for q in d['names']]; np.savez(TMP+'/low0.npz',**d); print('weights',time.time()-t0)
