"""The herbal that leaves its shelf: one real binding, real printed sheets, and paper that behaves like paper.
Shapes and timing come from layout.py. Pictures come from assets_hero.
Local X runs from the spine to the fore edge, Y from the front board to the back board, Z up. Metres."""
from pathlib import Path
from math import sin, cos, pi, exp
import numpy as np
import layout as L
A=Path(__file__).resolve().parent/'assets_hero'
BIND=A     # the binding: cover, back, paste, spine, fore, head, tail. Point it at another folder with the same file names to swap the book.
NX,NY=44,30                   # faces across and up a leaf
OPENING=[L.mix(*L.OPEN,k/24) for k in range(25)]
# Everything follows L.BOOK_T, from .040 to .052. Boards are 238 mm high and end at X=.169, leaves are 231 mm high and end at .165.
K=L.BOOK_T/.04; MID=.0185*K; BOARD_X,BOARD_W,BOARD_H=.0045,.1645,.238; CORDS=(.081,.044,.007,-.031,-.070)      # MID: middle of a board, CORDS: raised bands, heights above the middle
def hinge(t):
    """Like L.cover, hinge x, hinge y and angle of the front board, for any thickness. The open board ends up closer under the left page."""
    p=L.swing(t); a=-pi/2-pi/2*p; r=2*MID; return .004+r*cos(a)+p*p*(r-.028),MID+r*sin(a),L.cover(t)[2]
def rounding(t): return .0066*(1-L.ease(L.swing(t),0,.75))
def hollow(y,t):
    """Glued and hammered round, the back of the closed block bulges and its fore edge is hollow by as much. y runs from board to board. Metres towards the spine."""
    return rounding(t)*np.clip(1-(np.asarray(y)/MID)**2,0,1)

# ------------------------------------------------------------------ paper
def before_board(XY,k,t):
    """Paper can't pass through the front board. Pushes the left half of the pages back onto the inside of the board while it opens.
    XY holds x and y, k the depth of each point in the half, 0 at the open page and 1 at the board."""
    hx,hy,a=hinge(t); nx,ny=-sin(a),cos(a); gap=(XY[...,0]-hx)*nx+(XY[...,1]-hy)*ny; want=.0027+(1-k)*L.mix(.0088,.0012,L.swing(t)); soft=L.mix(.0016,.00004,L.ease(L.swing(t),.75,1))
    push=soft*np.logaddexp(0,(want-gap)/soft); out=XY.copy(); out[...,0]+=push*nx; out[...,1]+=push*ny; return out
def cockle(q,v,left):
    """Rag paper swells unevenly. Flat near the fold, wavy along the three free edges. Metres towards the reader.
    All leaves of one side share this wave, so they never cut through each other."""
    s=1.7 if left else 0.
    rise=np.clip((q-.12)/.5,0,1); rise=rise*rise*(3-2*rise); end=np.abs(2*v-1)
    fore=q**3*(np.sin(2*pi*(2.3*v+.13)+s)+.55*np.sin(2*pi*(4.1*v+.4)-s))
    ends=rise*end**5*(np.sin(2*pi*(2.1*q+.3*(v>.5))+s)+.4*np.sin(2*pi*4.3*q+1.+s))
    belly=rise*.5*np.sin(pi*v)*sin(1.+s)
    # The upper leaves on the right never lie quite down. Their outer edge stands off, most at the foot.
    rest=0. if left else .0026*q**2.6*(1.25-.75*v)+.0085*np.sin(pi*np.clip(q,0,1)**.72)**1.5
    # On the left the leaves climb out of the fold and roll over a round shoulder, as in any thick sewn book.
    if left: rest=.0088*(1-np.exp(-q/.050))*np.exp(-(q/.80)**2)
    return .00095*fore+.0013*ends+.0008*belly+rest
def trimmed(P,i):
    """Every leaf has its own width and a slightly rough edge."""
    r=np.random.default_rng(500+i); n=P.shape[0]; t=P[:,-1]-P[:,-2]; t/=np.linalg.norm(t,axis=1)[:,None]+1e-9
    P[...,2]+=(np.arange(P.shape[1])/P.shape[1])[None]*r.normal(0,.0005)      # hardly any leaf is folded quite square
    P[:,-1]+=t*(r.uniform(-.0015,.0008)+.00022*r.standard_normal(n))[:,None]
    P[0,:,2]+=r.uniform(-.0006,.0010)+.00012*r.standard_normal(P.shape[1]); P[-1,:,2]+=r.uniform(-.0010,.0006)+.00012*r.standard_normal(P.shape[1]); return P
def same_length(P,flat):
    """A leaf that bends more reaches less far. Moves the points along each line until the paper has its true length again."""
    step=lambda X: np.concatenate((np.zeros((len(X),1)),np.cumsum(np.linalg.norm(np.diff(X,axis=1),axis=2),1)),1); a,b=step(P),step(flat)
    for j in range(len(P)): P[j]=np.stack([np.interp(b[j],a[j],P[j,:,k]) for k in range(3)],-1)
    return P
LIFT={8:.0008,9:.0021,10:.0052}     # the last leaves to turn stay a little open
def leaf_points(i,progress,settled=1.,t=None):
    P=np.array(list(L.paper_vertices(i,progress,NX,NY,settled))).reshape(NY+1,NX+1,3); P[...,0]-=0. if t is None else hollow(.004,t); flat=P.copy(); v,q=np.mgrid[0:NY+1,0:NX+1]; q=q/NX; v=v/NY
    p=L.ease(progress,0,1); P[...,1]-=settled*((1-p)*cockle(q,v,False)+p*(cockle(q,v,True)+LIFT.get(i,0.)*q**2.2*(.45+.55*v))); return trimmed(same_length(P,flat),i)
def left_points(t):
    """The page that lies on the left before the first leaf turns."""
    flat=np.array([p for p,_ in zip(L.block_vertices(-1,t,NX,1),range(NX+1))]); v,q=np.mgrid[0:NY+1,0:NX+1]; P=np.empty((NY+1,NX+1,3)); P[...,:2]=flat[None]; P[...,0]-=hollow(.0056,t); P[...,2]=(v/NY-.5)*L.PAGE_H
    P[...,:2]=before_board(P[...,:2],0.,t); base=P.copy(); P[...,1]-=.0001*L.swing(t)+L.ease(L.swing(t),.7,1)*cockle(q/NX,v/NY,True); return trimmed(same_length(P,base),90)

# ------------------------------------------------------------------ leaves bound in the two halves
LAYERS,NE=14,30
def thicker(F,side,t):
    """Room for a book thicker than 40 mm, and the round back. Row 0 is the open page, the last row lies on the board."""
    k=np.arange(LAYERS+1)/LAYERS; k=k*k*(3-2*k)*.35+k*.65; more=(K-1)*.0185*k; p=L.swing(t); F=F.copy(); at=-.003+(MID-.003+.003)*k if side>0 else .0056+(MID-.0041-.0056)*k
    if side>0: F[...,1]+=more[:,None]
    else: F[...,0]-=(more*sin(pi*p))[:,None]; F[...,1]-=(more*cos(pi*p))[:,None]
    F[...,0]-=hollow(at,t)[:,None]; return F
def block_points(side,t):
    """First the sheet ends at tail and head, then the fore edge with enough rows to follow the wavy leaves."""
    F=np.array(list(L.block_vertices(side,t,NX,LAYERS))).reshape(LAYERS+1,NX+1,2); k=np.arange(LAYERS+1)/LAYERS; F=thicker(F,side,t); F=before_board(F,k[:,None],t) if side<0 else F; wavy=(L.bulge(t) if side>0 else L.ease(L.swing(t),.7,1)); q=np.arange(NX+1)/NX; v=np.linspace(0,1,NE+1); r=np.random.default_rng(71+side); out=[]
    # Every layer bends like the leaf on top of it and keeps its length, so its edge stays under that leaf.
    G=np.empty((LAYERS+1,NE+1,NX+1,3)); G[...,:2]=F[:,None]; G[...,2]=((v-.5)*.229)[None,:,None]; vq=np.broadcast_to(v[:,None],(NE+1,NX+1)); qq=np.broadcast_to(q[None],(NE+1,NX+1)); C=cockle(qq,vq,side<0)
    for n in range(LAYERS+1):
        if wavy>0 and n<LAYERS: flat=G[n].copy(); G[n,...,1]-=wavy*(1-k[n])**1.5*C; same_length(G[n],flat)
    for j in (0,NE): out.append(G[:,j].reshape(-1,3).copy())
    E=G[:,:,-1].copy(); out_=F[:,-1]-F[:,-2]; out_/=np.linalg.norm(out_,axis=1)[:,None]; E[1:-1,:,:2]+=(out_[1:-1,None]*(r.normal(0,.00028,(LAYERS-1,1,1))+r.normal(0,.00012,(LAYERS-1,NE+1,1))))
    out.append(E.reshape(-1,3)); return np.concatenate(out)
def quads(m,n,start=0,flip=False):
    i=np.arange((m+1)*(n+1)).reshape(m+1,n+1)+start; q=np.stack((i[:-1,:-1],i[:-1,1:],i[1:,1:],i[1:,:-1]),-1).reshape(-1,4); return q[:,::-1] if flip else q
def block_mesh(side):
    n=(LAYERS+1)*(NX+1); f=[quads(LAYERS,NX,0,side<0),quads(LAYERS,NX,n,side>0),quads(LAYERS,NE,2*n,side<0)]; q,k=np.meshgrid(np.arange(NX+1)/NX,np.arange(LAYERS+1)/LAYERS)
    # The photographed edges are as thick as the whole book. Each half shows its own part.
    k=k*k*(3-2*k)*.35+k*.65; h=(.5-.47*k) if side>0 else (.5+.47*k); v,m=np.meshgrid(np.linspace(0,1,NE+1),k[:,0]); g=(.5-.47*m) if side>0 else (.5+.47*m)
    uv=np.concatenate([np.stack((q,h),-1).reshape(-1,2),np.stack((1-q,h),-1).reshape(-1,2),np.stack((v,g),-1).reshape(-1,2)]); return np.concatenate(f),uv,np.concatenate([np.full(len(a),j) for j,a in enumerate(f)])

# ------------------------------------------------------------------ boards
def board(w=BOARD_W,h=BOARD_H,t=.0042,outer=-1):
    """Pasteboard under leather: rounded worn corners, soft edges and a slight bow. Hinge at x=0, middle at z=0.
    Along the hinge the leather dips 2 mm into the joint, 9 mm wide, and comes up again to meet the round back.
    outer is the direction of the leather side. Returns points, faces, uv and slots (0 leather, 1 inside)."""
    mm=.001; edge=np.array([0,.25,.6,1.1,1.8,2.8,4.2,6,8,11])*mm; X=np.r_[np.arange(0,11.5,.55)*mm,np.linspace(.0135,w-.016,18),w-edge[::-1]]; Z=np.r_[edge,np.linspace(.016,h-.016,24),h-edge[::-1]]-h/2; x,z=np.meshgrid(X,Z); R=3.6*mm
    dx=np.maximum(x-(w-R),0); dz=np.maximum(np.abs(z)-(h/2-R),0)*np.sign(z); far=np.hypot(dx,dz)+1e-12; big=np.maximum(np.abs(dx),np.abs(dz)); sx,sz=dx*big/far,dz*big/far
    e=np.where((dx!=0)&(dz!=0),R-np.hypot(sx,sz),np.minimum(w-x,h/2-np.abs(z))); px,pz=x-dx+sx,z-dz+sz
    r=1.7*mm; round_=np.sqrt(np.maximum(0,1-(1-np.clip(e/r,0,1))**2))*t/2; bow=outer*(-.0007*(2*z/h)**2*(x/w)-.0004*np.sin(5*x/w+3*z/h)*(x/w)); lump=.00013*np.sin(230*x+1.)*np.sin(170*z+2.)+.00010*np.sin(410*x+90*z)
    joint=.0021*np.exp(-np.abs((x-.0043)/.0027)**2.6); n=x.shape; V=[];F=[];U=[];S=[]; thin=1-.55*np.exp(-(x/.0065)**4)
    for k,(sgn,y) in enumerate(((outer,outer*(round_-joint*np.clip(e/r,.35,1)+lump*np.clip(e/r,0,1))+bow),(-outer,-outer*round_*thin+bow))):
        V.append(np.stack((px,y,pz),-1).reshape(-1,3)); seen_from_front=sgn<0; u=1-px/w if k or outer>0 else px/w; U.append(np.stack((.003+.994*u,.003+.994*(pz/h+.5)),-1).reshape(-1,2)); f=quads(n[0]-1,n[1]-1,k*x.size,not seen_from_front); F.append(f); S.append(np.full(len(f),k))
    return np.concatenate(V),np.concatenate(F),np.concatenate(U),np.concatenate(S)

SPINE_V=np.unique(np.concatenate([np.linspace(0,1,81)]+[.5+c/BOARD_H+np.linspace(-.0058,.0058,17)/BOARD_H for c in CORDS]+[np.linspace(0,.018,9),1-np.linspace(0,.018,9)]).round(6)); SPINE_U=30
def back_line(t,u):
    """The line of the back from the back board to the front board: points, outward direction and height of the arch."""
    hx,hy,ang=hinge(t); p=L.swing(t); o=.00195; b=np.array([BOARD_X,MID+o]); f=np.array([hx+o*sin(ang),hy-o*cos(ang)]); d=f-b; span=np.hypot(*d); d=d/span
    return b+d*((1-np.cos(pi*u))/2*span)[:,None],np.array([d[1],-d[0]]),np.sin(pi*u)**.86*L.mix(.0108,.0085,p)
BAND_N,BAND_K=44,8
def band_points(t,end):
    """Headband and tailband: silk sewn round a cord, between the leather and the folds of the leaves. end is 1 at the head and -1 at the tail."""
    u=np.linspace(.13,.87,BAND_N+1); P,n,rise=back_line(t,u); mid=P+n*(rise-.0032)[:,None]; a=np.arange(BAND_K+1)*2*pi/BAND_K; out=np.empty((BAND_N+1,BAND_K+1,3)); out[...,:2]=mid[:,None]+n*(.00145*np.cos(a))[None,:,None]; out[...,2]=end*(.1177+.0017*np.sin(a))[None]; return out.reshape(-1,3)
def band_mesh():
    u,v=np.meshgrid(np.arange(BAND_K+1)/BAND_K,np.arange(BAND_N+1)/BAND_N); return quads(BAND_N,BAND_K),np.stack((v,u),-1).reshape(-1,2)
def silk():
    """Faded red and cream threads, wound at a slant."""
    from shade import Shade
    s=Shade('Headband silk'); q=s.node('SeparateXYZ'); s.plug(q,0,s.node('TexCoord').outputs['UV']); x,y,_=q.outputs; w=s.op('FRACT',s.add(s.mul(x,13.),s.mul(y,.6))); c=s.mix((.150,.030,.022,1),(.430,.340,.210,1),s.smooth(w,.44,.56)); return s.surface(s.principled(c,.62,Specular_IOR_Level=.3))
def spine_points(t):
    """A round back with five raised bands. It grows out of the outside of both boards, so nothing gapes at the joints. Outer skin first, then the inner one."""
    hx,hy,ang=hinge(t); p=L.swing(t); o=.00195; b=np.array([BOARD_X,MID+o]); f=np.array([hx+o*sin(ang),hy-o*cos(ang)]); d=f-b; span=np.hypot(*d); d=d/span; n=np.array([d[1],-d[0]]); u=np.arange(SPINE_U+1)/SPINE_U; z=(SPINE_V-.5)*BOARD_H
    along=(1-np.cos(pi*u))/2*span; rise=np.sin(pi*u)**.86*L.mix(.0108,.0085,p); s=np.min(np.abs(z[:,None]-np.array(CORDS)[None]),1); cord=.0024*np.where(s<.0027,(1-np.minimum(s/.0027,1)**2.4)**.7,0)-.00035*np.exp(-((s-.0036)/.0008)**2)
    e=BOARD_H/2-np.abs(z); cap=-.0016*np.clip(1-e/.0016,0,1)**2+.0005*np.exp(-((e-.0030)/.0014)**2); full=np.sin(pi*u)**.45; out=[]
    for skin in (0.,.0015):
        r=rise[None]+(cord+cap)[:,None]*full[None]-skin; out.append(np.stack((b[0]+d[0]*along[None]+n[0]*r,b[1]+d[1]*along[None]+n[1]*r,np.repeat(z[:,None],len(u),1)),-1).reshape(-1,3))
    return np.concatenate(out)
def spine_mesh():
    nz,na=len(SPINE_V)-1,SPINE_U; n=(nz+1)*(na+1); u,v=np.meshgrid(np.arange(na+1)/na,SPINE_V); uv=np.stack((.005+.99*u,.003+.994*v),-1).reshape(-1,2); f=[quads(nz,na),quads(nz,na,n,True)]
    for j in (0,nz): a=np.arange(na)+j*(na+1); q=np.stack((a,a+n,a+n+1,a+1),-1); f.append(q if j==0 else q[:,::-1])
    return np.concatenate(f),np.concatenate((uv,uv)),spine_points

def weight(t):
    """The cover falls open and the book gives way under it, then steadies. Metres down and degrees of nod."""
    s=max(0.,t-20.22); w=exp(-2.7*s)*sin(2*pi*.74*s); return -.0135*w,-1.5*w

# ------------------------------------------------------------------ surfaces
def flat(name,rgb,rough=.7):
    from forms import mat
    return mat(name,rgb,rough)
def calf(name,relief=.00055):
    """Smooth dark red calf. NAME_d.png holds height, roughness and gold. Calf has a soft sheen. More gloss than this and the cover mirrors the window and turns grey, as in bay pictures 31 and 40."""
    from shade import Shade
    s=Shade('Oxblood calf '+name); uv=s.node('TexCoord').outputs['UV']; c=s.photo(BIND/f'{name}.jpg',uv,True); q=s.node('SeparateXYZ'); s.plug(q,0,s.photo(BIND/f'{name}_d.png',uv)); h,rough,gold=q.outputs; p=s.node('TexCoord').outputs['Object']
    n=s.bump(s.noise(p,1500.,2.,.6),.00004,.5,s.bump(h,relief,1.)); gilt=s.mul(gold,.35)      # old gold is dull, so it still shows in the shade
    return s.surface(s.principled(c,s.add(s.line(rough,.70,.33),s.line(s.noise(p,30.,3.,.6),.12,-.06)),n,Metallic=gilt,Specular_IOR_Level=.17))
def inside():
    from shade import Shade
    s=Shade('Pastedown'); uv=s.node('TexCoord').outputs['UV']; c=s.photo(BIND/'paste.jpg',uv,True); return s.surface(s.principled(c,.8,s.bump(c,.0003,.6),Specular_IOR_Level=.3))
def edges(name):
    from shade import Shade
    s=Shade('Page edges '+name); uv=s.node('TexCoord').outputs['UV']; c=s.photo(BIND/f'{name}.jpg',uv,True); return s.surface(s.principled(c,.9,s.bump(c,.0009,1.),Specular_IOR_Level=.2))
def printed(front,back,thin=.09):
    """Rag paper with a print on each side. Light from behind brings both prints through."""
    from shade import Shade
    s=Shade(f'Sheet {front} {back}'); uv=s.node('TexCoord').outputs['UV']; turn=s.shift(s.stretch(uv,(-1.,1.,1.)),(1.,0.,0.))
    a=s.photo(A/'pages'/f'{front}.jpg',uv,True); b=s.photo(A/'pages'/f'{back}.jpg',turn,True); c=s.mix(a,b,s.node('NewGeometry').outputs['Backfacing'])
    p=s.node('TexCoord').outputs['Object']; n=s.bump(s.noise(p,900.,3.,.65),.00009,.8,s.bump(s.noise(p,46.,3.,.55),.0011,.55))
    skin=s.principled(c,.88,n,Specular_IOR_Level=.22); glow=s.node('BsdfTranslucent'); s.plug(glow,0,s.mix(s.mix(a,b,1.,'MULTIPLY'),(1.,.80,.52,1),.25)); m=s.node('MixShader'); s.plug(m,0,thin); s.plug(m,1,skin); s.plug(m,2,glow.outputs[0]); return s.surface(m.outputs[0])

# ------------------------------------------------------------------ Blender objects
def solid(name,v,f,mats,root,uv=None,slot=None):
    import bpy
    from forms import put
    f=np.asarray(f,np.int32); me=bpy.data.meshes.new(name); me.from_pydata(np.asarray(v,float).tolist(),[],f.tolist()); me.update(); o=put(name,me,root)
    for m in mats: me.materials.append(m)
    me.polygons.foreach_set('use_smooth',np.ones(len(f),bool))
    if slot is not None: me.polygons.foreach_set('material_index',np.asarray(slot,np.int32))
    if uv is not None:
        for loop,q in zip(me.uv_layers.new(name='UVMap').data,np.asarray(uv,float)[f.ravel()].tolist()): loop.uv=q
    return o
NEXT,NEXT_T,NEXT_H,NEXT_D='73394321',.0418,.254,.168      # limp pale vellum from the shelf photos, a little taller than the herbal. Metres.
START=L.BOOK_T/2+.0021                                   # its left foot, seen from the middle of the herbal
TIP=float(np.degrees(np.arcsin((L.BOOK_T+.0015)/NEXT_H)))   # it falls until its head meets the book beyond the gap
def dark_paper():
    """The neighbour has a vellum back and boards covered with nearly black paper. We look past the back onto its left board, and a pale board would fill the gap with light."""
    from shade import Shade
    s=Shade('Dark paper boards'); p=s.node('TexCoord').outputs['Object']; n=s.noise(p,60.,4.,.6); return s.surface(s.principled(s.mix((.0085,.0065,.0055,1),(.020,.0145,.0110,1),s.smooth(n,.35,.70)),.86,s.bump(s.noise(p,900.,3.,.6),.00008,.7),Specular_IOR_Level=.15))
def neighbour(lean,grey):
    """The pale book that tips into the dark gap is one of the photographed bindings of the shelf, scaled to its place."""
    if grey:
        from forms import box
        return box('Loose book',(NEXT_T/2+.0007,NEXT_D/2,NEXT_H/2),(NEXT_T,NEXT_D,NEXT_H),flat('Vellum',(.48,)*3),lean,.0035)
    import folio
    from mathutils import Matrix
    b,g=folio.shape(NEXT,fine=.8); size=(NEXT_T/(b['T']*.001),NEXT_D/(b['D']*.001),NEXT_H/(b['H']*.001)); mats=[folio.skin(NEXT,b['kind']),dark_paper(),folio.pages('43074415')]
    from forms import put
    o=put('Loose book',folio.to_mesh('Loose book',g,mats),lean); o.matrix_local=Matrix.Translation((NEXT_T/2+.0007,0,0))@Matrix.Rotation(pi,4,'Z'); o.scale=size; o.color=(0.66,0.64,0.584,1.); return o      # the tint makes the yellowed photo the pale vellum
